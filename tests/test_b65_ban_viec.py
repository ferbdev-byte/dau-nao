# -*- coding: utf-8 -*-
"""B65 phần Bàn Việc: tram/giao_viec.py chở tin giao_* qua kênh bàn; mất mạng thì xếp hàng (tình huống 14: gửi lại, không nhận đôi, "đang chờ
gửi"); cổng /api/giao-viec của trang; chỉ mở được file có trong việc bàn này thấy. Bài cuối nối thẳng Bàn Việc với máy chủ thử (không mạng)."""
from khung import *  # noqa: F401,F403
from unittest import mock

import ghi_an_toan as gat
import giao_viec
import test_b65_giao_viec as t65


class KenhGia:
    """Kênh giả: song=False thì như mất mạng (ném lỗi); máy chủ giả nhớ id đã làm như máy chủ thật."""
    def __init__(self):
        self.song, self.nhan, self.da = True, [], set()

    def __call__(self, loai, d):
        if not self.song:
            raise OSError('mất mạng')
        self.nhan.append((loai, dict(d)))
        if d.get('id') in self.da:
            return {'msg': 'đã làm', 'cua_toi': []}
        self.da.add(d.get('id'))
        if d.get('lenh') == 'nhan' and d.get('ma') == 'thua':
            return {'error': 'Nhân viên B đã nhận trước lúc 09:00.'}
        return {'msg': 'ok', 'ma': 'gv-1', 'cua_toi': [{'ma': 'gv-1', 'tep': 'MaDriveViec0001', 'ket': {'tep': 'MaDriveKetQua01'}, 'phan': {}}]}


class HangChoGiao(unittest.TestCase):
    def setUp(self):
        self.nha = tempfile.mkdtemp(prefix='b65bv-', dir=TMP)
        self.k = KenhGia()
        self.gv = giao_viec.GiaoViec(self.nha, gui=self.k, gio=lambda: 1000)

    def test_mat_mang_xep_hang_gui_lai_dung_thu_tu_khong_doi(self):
        r = self.gv.hoi('giao_bam', {'ma': 'gv-1', 'lenh': 'nhan'})
        self.assertNotIn('cho_gui', r)
        self.k.song = False
        r = self.gv.hoi('giao_bam', {'ma': 'gv-1', 'lenh': 'xong', 'ghi_chu': 'a'})
        self.assertTrue(r['cho_gui'])                                    # B71: thành phiếu trong hộp thư, đang gửi
        self.assertEqual(r['msg'], giao_viec.DANG_GUI)
        self.assertTrue(self.gv.hoi('giao_doc', {'chu': 'x'})['cho_hop'])  # đọc hiểu cũng đi phiếu, trang hỏi lại
        self.k.song = True
        r = self.gv.hoi('giao_gui', {'noi_dung': 'việc mới'})
        self.assertTrue(r['cho_gui'])                                    # còn lệnh chờ: lệnh mới xếp sau, giữ thứ tự
        x = self.gv.xem()
        self.assertEqual([(c['loai'], c['lenh']) for c in x['cho_gui']], [('giao_bam', 'xong'), ('giao_gui', '')])
        self.assertEqual(self.gv.gui_lai(), 2)                           # kênh nối lại: gửi phiếu theo thứ tự qua kênh
        self.assertEqual([d.get('lenh', 'giao') for _, d in self.k.nhan], ['nhan', 'xong', 'giao'])
        self.assertEqual(self.gv.xem()['cho_gui'], [])
        id_xong = self.k.nhan[1][1]['id']
        self.gv._viet('giao_bam', self.k.nhan[1][1], id_xong)          # máy tắt giữa chừng: gửi lại lệnh đã tới máy chủ
        self.gv.gui_lai()
        self.assertEqual([d['id'] for _, d in self.k.nhan].count(id_xong), 2)
        self.assertEqual(len(self.k.da), 3)                                        # máy chủ chỉ làm một lần

    def test_cau_tra_cua_lenh_gui_lai_giu_cho_trang(self):
        self.k.song = False
        self.gv.hoi('giao_bam', {'ma': 'thua', 'lenh': 'nhan'})
        self.k.song = True
        self.gv.lam_moi()
        self.assertEqual(self.gv.xem()['tra'], [{'luc': 1000, 'loi': 'Nhân viên B đã nhận trước lúc 09:00.'}])
        self.assertEqual(self.k.nhan[-1][0], 'giao_ds')

    def test_loai_la_va_tep_duoc_mo(self):
        self.assertEqual(self.gv.hoi('xoa_het', {}), {'error': 'Lệnh không hợp lệ.'})
        self.assertFalse(self.gv.tep_duoc_mo('MaDriveViec0001'))                   # chưa có danh sách
        self.gv.lam_moi()
        self.assertTrue(self.gv.tep_duoc_mo('MaDriveViec0001'))
        self.assertTrue(self.gv.tep_duoc_mo('MaDriveKetQua01'))
        self.assertFalse(self.gv.tep_duoc_mo('MaDriveKhac00001'))
        self.assertFalse(self.gv.tep_duoc_mo('../../x'))

    def test_phieu_nam_trong_hop_thu_va_hang_cu_chuyen_thanh_phieu(self):
        self.k.song = False
        self.gv.hoi('giao_gui', {'noi_dung': 'x'})
        f = os.listdir(os.path.join(self.nha, '_hop-thu', giao_viec.HOI))
        self.assertEqual(len(f), 1)
        self.assertIsNotNone(mien.kenh_duong('hop', giao_viec.HOI + '/' + f[0], 'B'))      # B71: kênh bàn và Syncthing đều chở phiếu
        gat.ghi_json(os.path.join(self.nha, '_hop-thu', giao_viec.TEP), [{'loai': 'giao_bam', 'd': {'ma': 'gv-1', 'lenh': 'nhan', 'id': 'cu1'}, 'luc': 1}], ma_hoa='utf-8')
        self.gv.gui_lai()                                                          # hàng chờ của bản 118 thành phiếu, xếp sau
        self.assertFalse(os.path.exists(os.path.join(self.nha, '_hop-thu', giao_viec.TEP)))
        self.assertEqual([c['d'].get('id') for c in self.gv.cho()][1:], ['cu1'])


class CongGiaoViec(unittest.TestCase):
    def test_cong_giao_viec(self):
        nha = tempfile.mkdtemp(prefix='b65bv-', dir=TMP)
        k = KenhGia()
        gv = giao_viec.GiaoViec(nha, gui=k)
        gv.lam_moi()
        cu = (dict(giao_dien.S), giao_dien.H._tk, giao_dien.webbrowser.open)
        mo = []
        giao_dien.S.update(thu_muc=nha, chung='', tac_nhan=[], luong=[], ten='An', giao_viec=gv)
        giao_dien.H._tk = lambda self: {'quyen': []}
        giao_dien.webbrowser.open = lambda u: mo.append(u) or True
        sv = giao_dien.Sv(('127.0.0.1', 0), giao_dien.H)
        threading.Thread(target=sv.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (sv.shutdown(), sv.server_close(), giao_dien.S.clear(), giao_dien.S.update(cu[0]), setattr(giao_dien.H, '_tk', cu[1]),
                                 setattr(giao_dien.webbrowser, 'open', cu[2])))

        def gui(than):
            req = urllib.request.Request('http://127.0.0.1:%d/api/giao-viec' % sv.server_address[1], data=json.dumps(than).encode('utf-8'),
                                         headers={'Content-Type': 'application/json', 'X-Tram': '1'}, method='POST')
            with urllib.request.urlopen(req, timeout=10) as r:
                return json.loads(r.read().decode('utf-8'))
        r = gui({'loai': 'giao_bam', 'd': {'ma': 'gv-1', 'lenh': 'nhan'}})
        self.assertTrue(r['ok'])
        self.assertTrue(k.nhan[-1][1]['id'])                                       # bàn gắn mã riêng cho lệnh
        self.assertEqual(gui({'loai': 'giao_bam', 'd': {'ma': 'thua', 'lenh': 'nhan'}})['loi'], 'Nhân viên B đã nhận trước lúc 09:00.')
        self.assertEqual(gui({'loai': 'mo', 'tep': 'MaDriveKhac00001'})['loi'], 'File này không có trong việc của bạn.')
        self.assertTrue(gui({'loai': 'mo', 'tep': 'MaDriveKetQua01'})['ok'])
        self.assertEqual(mo, ['https://drive.google.com/file/d/MaDriveKetQua01/view'])
        r = gui({'loai': 'giao_doc', 'd': {'chu': 'ơ' * 2000}})                     # đoạn chữ dài (chữ có dấu thoát JSON) vẫn qua cổng
        self.assertTrue(r['ok'])
        self.assertEqual(len(k.nhan[-1][1]['chu']), 2000)


class GiaoQuaHaiBan(unittest.TestCase):
    """Bàn Việc của Nhân viên A giao, Bàn Việc của Nhân viên D nhận, qua đúng hàm kênh của máy chủ thử (máy chủ thật làm trọng tài)."""
    def setUp(self):
        t65.QuaKenh.setUp(self)
        t65.QuaKenh.dien_ban(self)

    def test_giao_nhan_qua_hai_ban(self):
        g = mc.giao_nguoi.kenh
        sep = giao_viec.GiaoViec(tempfile.mkdtemp(dir=TMP), gui=lambda l, d: g('Admin', l, d))
        lan = giao_viec.GiaoViec(tempfile.mkdtemp(dir=TMP), gui=lambda l, d: g('Nhân viên D', l, d))
        r = sep.hoi('giao_doc', {'chu': t65.CAU2})
        self.assertEqual(r['doc']['tieu_de'], 'Soạn hợp đồng abc')
        ma = sep.hoi('giao_gui', {'noi_dung': t65.CAU2, 'den': 'Nhân viên D', 'loai': 'hop-dong', 'buoc': 'soan', 'tieu_de': 'Soạn hợp đồng abc'})['ma']
        lan.lam_moi()
        self.assertEqual([v['ma'] for v in lan.xem()['ds']['cua_toi']], [ma])
        lan.hoi('giao_bam', {'ma': ma, 'lenh': 'nhan'})
        sep.lam_moi()
        self.assertEqual(sep.xem()['ds']['da_giao'][0]['tt'], 'nhan')


class HuongDanGiaoViec(unittest.TestCase):
    """Phần giao việc của Hướng dẫn (B66 chia theo người đọc: mục giao-viec cho người giao, mục nhan-viec cho người làm): hai bảng "Khi có chuyện
    phát sinh" gộp lại đủ 18 tình huống chủ chốt, và mọi chữ in đậm (tên nút, tên khối) có thật trên màn hình."""
    def test_du_tinh_huong_va_ten_nut_co_that(self):
        md = ''.join(open(os.path.join(GOC, 'docs', 'huong-dan-ban-viec', t), encoding='utf-8').read() for t in ('03-giao-viec.md', '08-nhan-viec.md'))
        self.assertEqual(len(re.findall(r'^\| (?!Tình huống)[^|]+\|[^|]+\|[^|]+\|$', md, re.M)), 18)      # dòng bảng ba cột, trừ dòng tiêu đề
        man = ''.join(open(os.path.join(GOC, 'van-phong', 'src', 'ban-viec', *p), encoding='utf-8').read()
                      for p in (('man', 'giao.js'), ('man', 'viec.js'), ('man', 'chinh.js'), ('vo.js',)))
        for ten in set(re.findall(r'\*\*([^*]+)\*\*', md)):
            self.assertIn(ten, man, ten)


if __name__ == '__main__':
    unittest.main()
