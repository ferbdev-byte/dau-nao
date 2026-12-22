# -*- coding: utf-8 -*-
"""B63 phần B: kỹ năng của riêng bàn bị quét chặn có đường đi tiếp.

(1) Bàn gửi người điều hành xem (tin ky_nang_xin_xem) -> hàng chờ phòng Kỹ Năng kèm từng cảnh báo và đúng dòng chữ -> Duyệt (bật cho riêng bàn
đó và bàn cùng người, cung_nguoi) hay Từ chối kèm lý do -> bàn thấy kết quả qua ky_nang_ds. (2) Không có đường nào ở bàn tự bỏ qua cảnh báo.
(3) Lời báo dẫn từng bước bằng lời thường. (4) Bộ đọc phần đầu chung đọc đúng `description: >` nhiều dòng.
Bàn nói chuyện thẳng với hàm kênh thật của máy chủ (may_chu/ky_nang_tt.kenh), không qua mạng."""
from khung import *  # noqa: F401,F403
from unittest import mock

import luat_ky_nang as lkn
import tram
from thienkhu import de_xuat as dx, mien

CHAN = {'SKILL.md': '---\nname: than-so-hoc\ndescription: >\n  Tính thần số học\n  theo ngày sinh.\n---\n\n'
                    'Đọc dữ liệu ở D:\\Data\\ngay-sinh.csv\nGhi kết quả ra E:\\Ket-qua\nDọn file tạm: Remove-Item tam.txt\n'}
SACH = {'SKILL.md': '---\nname: bao-gia\ndescription: Soạn báo giá\n---\n\nGhi rõ loại hàng, khối lượng, đơn giá.\n'}


class DocDau(unittest.TestCase):
    def test_khoi_nhieu_dong(self):
        meta, than = lkn.doc_dau('---\nname: a\ndescription: >\n  Dòng một\n  dòng hai.\n\n  Đoạn sau.\nvai: kho\n---\nThân\n')
        self.assertEqual((meta['description'], meta['vai'], than), ('Dòng một dòng hai.\nĐoạn sau.', 'kho', 'Thân'))
        self.assertEqual(lkn.doc_dau('---\nd: |\n  một\n  hai\n---\n')[0]['d'], 'một\nhai')               # literal giữ xuống dòng
        self.assertEqual(lkn.doc_dau('---\nd: >-\n  một\n  hai\nx: 1\n---\n')[0], {'d': 'một hai', 'x': '1'})
        self.assertEqual(lkn.doc_dau('---\nd: |-\n  một\n    hai\n---\n')[0]['d'], 'một\nhai')
        self.assertEqual(lkn.doc_dau('---\ncha:\n  con: 1\n---\n')[0], {'cha': ''})                        # dòng thụt vào không phải khoá
        self.assertEqual(lkn.doc_dau('\ufeff---\r\nname: x\r\n---\r\nthân'), ({'name': 'x'}, 'thân'))
        self.assertEqual(lkn.doc_dau('---\nname: x\nkhông đóng'), ({}, '---\nname: x\nkhông đóng'))        # hỏng: cả tệp là thân

    def test_mo_ta_khong_con_dau_lon_hon(self):
        self.assertEqual(lkn.mo_ta(CHAN['SKILL.md']), 'Tính thần số học theo ngày sinh.')
        self.assertEqual(lkn.mo_ta('---\ndescription: "Có ngoặc"\n---\n'), 'Có ngoặc')
        self.assertEqual(tram.tach(CHAN['SKILL.md'])[0]['description'], 'Tính thần số học theo ngày sinh.')     # tram dùng chung bộ đọc
        d = tempfile.mkdtemp(dir=TMP)
        os.makedirs(os.path.join(d, 'than-so-hoc'))
        with open(os.path.join(d, 'than-so-hoc', 'SKILL.md'), 'w', encoding='utf-8') as f:
            f.write(CHAN['SKILL.md'])
        self.assertEqual(tram.doc_ky_nang(d), [('than-so-hoc', 'Tính thần số học theo ngày sinh.')])


class GiaiThich(unittest.TestCase):
    def test_noi_ro_o_va_lenh(self):
        g = lkn.giai_thich(lkn.quet(CHAN))
        self.assertEqual(g['vi_sao'], 'Kỹ năng này muốn đọc hay ghi vào ổ D:, E: (ngoài Drive) và xoá file (Remove-Item).')
        self.assertIn('Mở tệp SKILL.md bằng Notepad', g['sua'])
        self.assertIn('chỉ dùng thư mục làm việc', g['sua'])
        self.assertIn('bỏ lệnh xoá file', g['sua'])
        self.assertEqual(g['chan'], 'Kỹ năng này bị chặn vì đụng vào ổ máy ngoài Drive và có lệnh xoá file trên máy. Bàn Việc chặn để bảo vệ dữ liệu của bạn.')
        for cam in ('Remove-Item', 'D:', 'thư mục làm việc'):          # B86: câu đầu không có chữ kỹ thuật
            self.assertNotIn(cam, g['chan'])
        self.assertEqual(lkn.giai_thich(['a.exe: file chạy được'])['chan'], 'Kỹ năng này bị chặn vì có tệp chương trình chạy được. Bàn Việc chặn để bảo vệ dữ liệu của bạn.')
        self.assertEqual(lkn.giai_thich([]), {'vi_sao': '', 'chan': '', 'sua': ''})
        self.assertIn('qua mạng (curl)', lkn.giai_thich(lkn.quet({'SKILL.md': 'Tải bằng curl'}))['vi_sao'])


class QuetKhopMayChu(unittest.TestCase):
    """B156 (luồng B84 "Có lệnh xoá file"): Bàn Việc chép riêng luật quét của máy chủ; hai bản lệch thì bàn bật thứ máy chủ chặn, hay ngược lại."""
    def test_cung_luat_cung_ket_qua(self):
        from thienkhu import kho_ky_nang as kkn, ky_nang
        self.assertEqual([(a, m.pattern, m.flags) for a, m in lkn._QUET], [(a, m.pattern, m.flags) for a, m in kkn._QUET])
        self.assertEqual(lkn.CHAY, ky_nang.CHAY)
        tep = {'SKILL.md': 'Dọn: del /s /q tam\nrd /s C:\\Tam\nxóa hết file cũ\ncurl http://x', 'chay.ps1': 'x'}
        self.assertEqual(lkn.quet(tep), kkn.quet(tep))
        self.assertIn('SKILL.md dòng 1: lệnh shell nguy hiểm (del /s)', lkn.quet(tep))


class _NenB63(unittest.TestCase):
    def setUp(self):
        self.goc = tempfile.mkdtemp(prefix='b63-', dir=TMP)
        self.hang = os.path.join(mc.ky_nang_tt.LOG_DIR, dx.HANG)
        self.addCleanup(lambda: os.path.exists(self.hang) and os.remove(self.hang))
        self.cn = {'cung_nguoi': {'Phu': 'An', 'Sai': 'Sai'}}
        for p in (mock.patch.object(mc.ky_nang_tt, 'ten_ban', return_value=['An', 'Phu', 'Binh']),
                  mock.patch.object(mc.ban, 'load_conf', side_effect=lambda *a: self.cn),
                  mock.patch.object(mc.phong, 'hoi_ngay')):
            p.start()
            self.addCleanup(p.stop)

    def ban(self, ten):
        nha = os.path.join(self.goc, ten)
        os.makedirs(nha, exist_ok=True)
        return lkn.LuatKyNang(nha, goc=os.path.join(self.goc, ten + '-cong-ty'),
                              kenh=lambda loai, d: mc.ky_nang_tt.kenh(ten, loai, json.loads(json.dumps(d))))

    def host(self, lenh, gia_tri=''):
        kn = mc.ky_nang_tt.KY_NANG
        return kn.lam(lenh, kn.kiem({}, time.time()), gia_tri)


class XinXem(_NenB63):
    def test_khong_co_duong_bo_qua_canh_bao(self):
        lk = self.ban('An')
        r = lk.them('Thần số học', CHAN)
        self.assertEqual((r['bat'], r['giai_thich'], lk.ky_nang_cc()), (False, lkn.giai_thich(r['quet']), {}))
        for _ in range(3):                                         # bấm Bật mấy lần cũng không bật; đề xuất cho công ty cũng không
            for lenh in ('bat', 'de-xuat'):
                self.assertEqual(lk.lenh(lenh, 'toi/than-so-hoc')['loi'], lkn.CAU['quet'])
        self.assertEqual(lk.ky_nang_cc(), {})
        # không có lệnh bỏ qua. B78: gửi theo lô (de-xuat-lo, gui-lai, de-xuat-het) chỉ gửi mục sạch; duyet, khong-duyet là sếp quyết kỹ năng bàn khác gửi
        self.assertEqual(set(lkn.LENH), {'cai', 'bat', 'tat', 'xoa', 'de-xuat', 'xin-xem', 'de-xuat-lo', 'gui-lai', 'de-xuat-het', 'duyet', 'khong-duyet', 'keo', 'bo-keo', 'doi-tang', 'bo-goi-y', 'dua-kho', 'go-kho', 'he-thong'})
        lk.so['toi']['than-so-hoc']['xem'] = {'tt': 'duyet', 'sha': 'x' * 64}                # sổ trên máy bị sửa tay: mã băm không khớp
        self.assertEqual(lk.lenh('bat', 'toi/than-so-hoc')['loi'], lkn.CAU['quet'])
        self.assertEqual(lk.ky_nang_cc(), {})
        self.assertEqual(lk.lenh('xin-xem', 'toi/khong-co'), {'loi': lkn.CAU['khong-co']})
        lk.them('Báo giá', SACH)
        self.assertIn('loi', lk.lenh('xin-xem', 'toi/bao-gia'))                               # không bị chặn thì không cần xin

    def test_gui_xem_tu_choi_roi_duyet(self):
        lk = self.ban('An')
        lk.them('Thần số học', CHAN)
        self.assertEqual(lk.lenh('xin-xem', 'toi/than-so-hoc'), {'ok': True, 'msg': lkn.CAU['cho-xem']})
        x = [y for y in dx.cho_duyet(dx.doc_hang(self.hang)) if y['loai'] == 'xem-ky-nang']
        self.assertEqual(len(x), 1)
        self.assertIn('Remove-Item tam.txt', x[0]['chi_tiet'])                                 # kèm đúng dòng chữ bị cảnh báo
        self.assertIn('D:\\Data\\ngay-sinh.csv', x[0]['chi_tiet'])
        self.assertNotIn('tep', x[0])                                                          # không giữ cả tệp
        self.assertIn('loi', lk.lenh('xin-xem', 'toi/than-so-hoc'))                           # gửi lại cùng bản: không nhận hai lần
        lk.dong_bo()
        self.assertEqual(lk.trang_thai()['dang'][0]['xem'], {'tt': 'cho', 'ly_do': ''})
        tt = mc.ky_nang_tt.KY_NANG.kiem({}, time.time())
        self.assertIn('tu_choi', [l[0] for l in mc.ky_nang_tt.KY_NANG.lenh(tt)])
        self.assertIn('Remove-Item', mc.ky_nang_tt.KY_NANG.the(tt, time.time())['detail'])
        self.assertIn('bật kỹ năng này cho riêng bàn', mc.ky_nang_tt.KY_NANG.can_de_y(tt, time.time())[0]['goi_y'])
        self.assertIn('msg', self.host('tu_choi', '%s:  Không cho\n xoá file trên máy ' % x[0]['ma']))
        lk.dong_bo()
        t = lk.trang_thai()['dang'][0]
        self.assertEqual((t['xem'], t['bat'], t['duyet']), ({'tt': 'tu-choi', 'ly_do': 'Không cho xoá file trên máy'}, False, False))
        self.assertEqual(lk.ky_nang_cc(), {})
        # người dùng sửa (vẫn còn ổ D:) rồi thêm lại, gửi lại; lần này người điều hành Duyệt
        sua = {'SKILL.md': CHAN['SKILL.md'].replace('Dọn file tạm: Remove-Item tam.txt\n', '')}
        lk.them('Thần số học', sua)
        self.assertIsNone(lk.trang_thai()['dang'][0]['xem'])
        lk.lenh('xin-xem', 'toi/than-so-hoc')
        ma = [y for y in dx.cho_duyet(dx.doc_hang(self.hang)) if y['loai'] == 'xem-ky-nang'][0]['ma']
        self.assertIn('Đã cho bàn An bật', self.host('duyet', ma)['msg'])
        self.assertFalse(mc.ky_nang_tt.kkn.tinh_trang(mc.ky_nang_tt.KN_GOC))                  # không phát gì cho công ty
        lk.dong_bo()
        t = lk.trang_thai()['dang'][0]
        self.assertEqual((t['xem']['tt'], t['bat'], t['duyet']), ('duyet', True, True))
        self.assertIn('than-so-hoc', lk.ky_nang_cc())
        with open(os.path.join(lk._thu('toi', 'than-so-hoc'), 'SKILL.md'), 'a', encoding='utf-8') as f:
            f.write('Thêm: E:\\khac\n')                                                         # sửa sau khi duyệt: phải xin lại
        self.assertEqual((lk.ky_nang_cc(), lk.lenh('bat', 'toi/than-so-hoc')['loi']), ({}, lkn.CAU['quet']))

    def test_ban_cung_nguoi_cung_bat(self):
        an, phu, binh = self.ban('An'), self.ban('Phu'), self.ban('Binh')
        for b in (an, phu, binh):
            b.them('Thần số học', CHAN)
        an.lenh('xin-xem', 'toi/than-so-hoc')
        ma = dx.cho_duyet(dx.doc_hang(self.hang))[0]['ma']
        self.host('duyet', ma)
        for b in (an, phu, binh):
            b.dong_bo()
        self.assertEqual([('than-so-hoc' in b.ky_nang_cc()) for b in (an, phu, binh)], [True, True, False])
        self.assertEqual(mc.ban.cung_nguoi(), {'Phu': 'An'})                                    # dòng tự trỏ về mình bị bỏ
        self.assertEqual(mien.nhom_nguoi('Phu', {'Phu': 'An', 'Phu2': 'An'}), {'An', 'Phu', 'Phu2'})

    def test_may_chu_khong_nhan_ky_nang_sach_va_tu_choi_chi_cho_xem(self):
        k = mc.ky_nang_tt.kenh
        self.assertIn('error', k('An', 'ky_nang_xin_xem', {'ten': 'bao-gia', 'tep': SACH}))
        self.assertIn('error', k('An', 'ky_nang_xin_xem', {'ten': '../x', 'tep': CHAN}))
        self.assertIn('error', k('An', 'ky_nang_xin_xem', {'ten': 'x', 'tep': {'SKILL.md': 'D:\\', 'a.exe': ''}}))
        self.assertEqual(k('An', 'ky_nang_ds', {})['xem'], [])
        dx.sua_hang(self.hang, lambda h: dx.them(h, 'tom-tat', 'Tóm tắt', 'x', time.time()))
        ma = dx.cho_duyet(dx.doc_hang(self.hang))[0]['ma']
        self.assertIn('error', self.host('tu_choi', ma + ': lý do'))


if __name__ == '__main__':
    unittest.main()
