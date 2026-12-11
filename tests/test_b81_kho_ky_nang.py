# -*- coding: utf-8 -*-
"""B81 (chủ 11/12 15:38): kho kỹ năng công ty và kỹ năng riêng của sếp.

- Sếp thả kỹ năng, chọn "Chỉ máy tôi": kỹ năng bật trên máy sếp, không có trong thư nào gửi máy chủ (phiếu kn-hoi), máy chủ không lưu nội dung.
  Sau đó "Đưa vào kho" (lệnh dua-kho, chọn nhiều) mới gửi. "Gỡ khỏi kho" (chỉ sếp) ẩn mục khỏi kho; máy đã kéo về vẫn giữ.
- Hệ thống soạn: bộ khởi đầu theo 6 vai và việc mua phế liệu, cộng bản nháp B79 trùng kiểu việc của từ hai người, vào kho ở trạng thái chờ sếp
  xem. Sếp Giữ, Sửa hay Bỏ trên Bàn Việc; chỉ mục sếp Giữ mới hiện cho bàn khác."""
import time

from khung import *  # noqa: F401,F403
import luat_ky_nang as lkn
from thienkhu import kho_ky_nang as kkn, ky_nang_khoi_dau as kd, thoi_quen as tq
from test_b78_nhieu_ky_nang import _NenB78Lo, ky
import test_b78_hop_thu_ky_nang as b78

TV = 'ky-nang/thu-vien/'


class _Nen(_NenB78Lo):
    def setUp(self):
        _NenB78Lo.setUp(self)
        self.sep('An')
        self.binh = lkn.LuatKyNang(self.nha('Binh'), goc=os.path.join(self.tmp, 'Binh-cong-ty'), kenh=b78.mat_mang)
        self.thu = []

    def gom(self):
        """Chép chữ mọi phiếu kn-hoi còn chờ của hai bàn (trước khi máy chủ nhận và bỏ phiếu)."""
        for ban in ('An', 'Binh'):
            d = os.path.join(self.kho, 'Nhan-vien', ban, hop_thu.TEN, 'kn-hoi')
            for f in os.listdir(d) if os.path.isdir(d) else []:
                self.thu.append(open(os.path.join(d, f), encoding='utf-8').read())

    def vong(self, n=2):
        for _ in range(n):
            self.an.dong_bo()
            self.binh.dong_bo()
            self.gom()
            self.tick()

    def ds(self, ban, d=None):
        return mc.ky_nang_tt.kenh(ban, 'ky_nang_ds', d or {})

    def tv(self, ban):
        return {x['khoa']: x for x in self.ds(ban)['thu_vien']}

    def toi(self, ban='an'):
        return {x['ten']: x for x in getattr(self, ban).trang_thai()['dang'] if x['nguon'] == 'toi'}


class ChiMayToi(_Nen):
    def test_chi_may_toi_khong_roi_may_roi_dua_vao_kho(self):
        ten = ['rieng-%d' % i for i in range(3)]
        for t in ten:
            r = self.an.them(t, ky(t), gui=False, rieng=True)
            self.assertEqual((r['ok'], r['bat'], r['dx']), (True, True, None), r)
        self.assertEqual(self.an.lenh('de-xuat-lo', '')['xep'], 0)
        self.assertEqual(self.an.lenh('de-xuat-het', '')['xep'], 0)                     # "Đề xuất tất cả" không kéo theo mục chỉ máy tôi
        self.assertTrue(self.an.ho_so({'phong': 'Kế toán'})['ok'])
        self.vong()
        x = self.toi()['rieng-0']
        self.assertEqual((x['rieng'], x['bat'], x['dx'], x['cho_gui']), (True, True, None, False))
        self.assertIn('rieng-0', self.an.ky_nang_cc())                                   # trợ lý trên máy sếp vẫn dùng
        dau = [ky(t)['SKILL.md'].split('Làm từng bước ')[1].split()[0] for t in ten]
        thu = '\n'.join(self.thu)
        self.assertTrue(self.thu)                                                        # có phiếu đi (danh sách, hồ sơ) mà không mang mục riêng
        for t, d in zip(ten, dau):
            self.assertNotIn(t, thu)
            self.assertNotIn(d, thu)
        tren_host = ''.join(open(os.path.join(r, f), encoding='utf-8', errors='replace').read() for g in (self.kn, self.nk)
                            for r, _, fs in os.walk(g) for f in fs)
        for t, d in zip(ten, dau):
            self.assertNotIn(t, tren_host)
            self.assertNotIn(d, tren_host)
        r = self.an.lenh('dua-kho', '', ds=['toi/rieng-0', 'toi/rieng-1', 'toi/khong-co'])
        self.assertEqual((r['ok'], r['xep']), (True, 2), r)
        self.vong()
        self.assertEqual(set(self.tv('Binh')) & {TV + t for t in ten}, {TV + 'rieng-0', TV + 'rieng-1'})
        x = self.toi()
        self.assertEqual((x['rieng-0']['rieng'], x['rieng-0']['dx']['tt'], x['rieng-2']['rieng']), (False, 'duyet', True))

    def test_ban_thuong_khong_co_chi_may_toi_mac_dinh(self):
        r = self.binh.them('mau-tin', ky('mau-tin'), gui=False)
        self.assertEqual(r['dx'], None)
        self.assertFalse(self.toi('binh')['mau-tin']['rieng'])
        self.assertEqual(self.binh.lenh('de-xuat-lo', '')['xep'], 1)

    def test_go_khoi_kho_khong_xoa_o_may_da_keo(self):
        self.an.them('doi-chieu', ky('doi-chieu'), gui=False, rieng=True)
        self.an.lenh('dua-kho', '', ds=['toi/doi-chieu'])
        self.vong()
        self.assertIn(TV + 'doi-chieu', self.tv('Binh'))
        self.assertTrue(self.binh.lenh('cai', TV + 'doi-chieu')['ok'])
        self.vong()
        self.assertIn('doi-chieu', self.binh.ky_nang_cc())
        self.assertIn('error', mc.ky_nang_tt.kenh('Binh', 'ky_nang_go_kho', {'khoa': TV + 'doi-chieu'}))      # bàn thường không gỡ được
        r = self.an.lenh('go-kho', 'toi/doi-chieu')
        self.assertTrue(r.get('ok'), r)
        self.vong()
        self.assertNotIn(TV + 'doi-chieu', self.tv('Binh'))                             # khỏi kho
        self.assertNotIn(TV + 'doi-chieu', self.tv('An'))
        self.assertIn('doi-chieu', self.binh.ky_nang_cc())                              # máy đã kéo về vẫn giữ
        self.assertIn(TV + 'doi-chieu', [x['khoa'] for x in self.ds('Binh')['ds']])
        x = self.toi()['doi-chieu']
        self.assertEqual((x['rieng'], x['dx'], x['bat']), (True, None, True))           # về lại Chỉ máy tôi trên máy sếp
        self.an.lenh('dua-kho', '', ds=['toi/doi-chieu'])                              # đưa lại vào kho thì hiện lại
        self.vong()
        self.assertIn(TV + 'doi-chieu', self.tv('Binh'))

    def test_go_kho_tu_the_kho(self):
        mc.ky_nang_tt.kenh('An', 'ky_nang_de_xuat', {'ten': 'so-quy', 'tang': 'cong-ty', 'tep': ky('so-quy')})
        self.vong()
        self.assertTrue(self.an.lenh('go-kho', TV + 'so-quy').get('ok'))
        self.tick()                                                                     # máy chủ nhận phiếu của bàn
        self.assertNotIn(TV + 'so-quy', self.tv('An'))
        self.assertIn('error', mc.ky_nang_tt.kenh('An', 'ky_nang_go_kho', {'khoa': TV + 'so-quy'}))        # gỡ rồi thì không gỡ lại
        self.assertIn('error', mc.ky_nang_tt.kenh('An', 'ky_nang_go_kho', {'khoa': 'ky-nang/cong-ty/bao-gia'}))   # chỉ mục trong kho
        self.assertEqual(self.binh.lenh('go-kho', TV + 'so-quy').get('loi'), 'Chỉ sếp mới gỡ được kỹ năng khỏi kho.')


class HeThongSoan(_Nen):
    def soan(self):
        return mc.ky_nang_tt.KY_NANG._he_thong(time.time())

    def test_bo_khoi_dau_sach_va_dung_luat(self):
        self.assertEqual(sorted(kd.VAI), ['bao-cao', 'cong-no', 'giay-to', 'hoa-don', 'hop-dong', 'ke-toan'])
        bo = kd.bo()
        self.assertEqual(len(bo), 7)
        self.assertIn('mua-phe-lieu', ' '.join(t for t, _ in bo))
        for t, tep in bo:
            self.assertEqual((kkn.kiem_tep(tep), kkn.quet(tep), kd.cam(tep)), ('', [], ''), t)
            self.assertIn('[CẦN CUNG CẤP', tep['SKILL.md'], t)
        self.assertTrue(kd.cam({'SKILL.md': 'Tính lương tháng cho nhân viên.'}))
        self.assertTrue(kd.cam({'SKILL.md': 'Xoá file cũ trong thư mục.'}))
        self.assertTrue(kd.cam({'SKILL.md': 'Soạn hợp đồng lao động.'}))

    def test_cho_sep_xem_roi_giu_sua_bo(self):
        self.assertEqual(self.soan(), 7)
        self.assertEqual(self.soan(), 0)                                                # soạn một lần
        tvb, tva = self.tv('Binh'), self.tv('An')
        self.assertFalse([k for k in tvb if tvb[k].get('he_thong')])                    # chưa Giữ thì bàn khác không thấy
        cho = sorted(k for k in tva if tva[k].get('he_thong') == 'cho')
        self.assertEqual(len(cho), 7)
        self.assertIn('[CẦN CUNG CẤP', tva[cho[0]]['skill'])
        k0, k1, k2 = cho[:3]
        self.assertIn('error', mc.ky_nang_tt.kenh('Binh', 'ky_nang_lay', {'khoa': k0}))     # kéo thẳng cũng không được
        self.assertNotIn(k0, [x['khoa'] for x in self.ds('Binh', {'keo': [k0]})['ds']])
        self.assertIn('error', mc.ky_nang_tt.kenh('Binh', 'ky_nang_he_thong', {'khoa': k0, 'lenh': 'giu'}))
        self.vong()
        kho = {x['ma']: x for x in self.an.trang_thai()['kho']}
        self.assertEqual((kho[k0]['he_thong'], kho[k0]['cho_sep']), (True, True))
        self.assertTrue(self.an.lenh('he-thong', k0, hanh='giu').get('ok'))
        moi = kho[k1]['skill'].replace('[CẦN CUNG CẤP', 'Theo mẫu công ty. [CẦN CUNG CẤP', 1)
        self.assertTrue(self.an.lenh('he-thong', k1, hanh='sua', chu=moi).get('ok'))
        self.assertTrue(self.an.lenh('he-thong', k2, hanh='bo').get('ok'))
        self.tick()
        self.assertIn('error', mc.ky_nang_tt.kenh('An', 'ky_nang_he_thong', {'khoa': k0, 'lenh': 'bo'}))     # Giữ rồi thì không còn chờ
        tvb = self.tv('Binh')
        self.assertEqual((tvb[k0]['he_thong'], tvb[k1]['he_thong']), ('giu', 'giu'))
        self.assertNotIn(k2, tvb)
        self.assertNotIn('skill', tvb[k0])
        self.assertEqual(mc.ky_nang_tt.kenh('Binh', 'ky_nang_lay', {'khoa': k1})['tep']['SKILL.md'], moi)
        self.assertEqual(self.soan(), 0)                                                # bỏ rồi không soạn lại
        r = mc.ky_nang_tt.kenh('An', 'ky_nang_he_thong', {'khoa': cho[3], 'lenh': 'sua', 'chu': 'Xoá file cũ.\n'})
        self.assertIn('error', r)

    def test_ban_nhap_b79_cua_hai_nguoi_vao_kho(self):
        tep = {'SKILL.md': '---\nname: doi-chieu-phieu-can\ndescription: Đối chiếu phiếu cân với phiếu mua.\n---\n\nLàm từng bước. [CẦN CUNG CẤP: mẫu phiếu]\n'}
        mot = {'SKILL.md': tep['SKILL.md'].replace('doi-chieu-phieu-can', 'tom-tat-ngay').replace('Đối chiếu phiếu cân với phiếu mua', 'Tóm tắt ngày')}

        def dat(d):
            for ban, core, t, tp in (('An', ['can', 'phieu'], 'doi-chieu-phieu-can', tep), ('Binh', ['can', 'phieu'], 'doi-chieu-phieu-can', tep),
                                     ('Binh', ['ngay', 'tom'], 'tom-tat-ngay', mot)):
                d['ds'].append({'ma': ban + t[:4], 'ban': ban, 'core': core, 'viec': t, 'n': 4, 'luc': 1, 'tt': 'moi', 'ten': t, 'mo_ta': '', 'tep': tp})
        mc.ky_nang_tt.KY_NANG.sua_tu_tao(dat)
        self.assertEqual(tq.chung(mc.ky_nang_tt.KY_NANG._so_tu_tao()), [('doi-chieu-phieu-can', tep)])
        self.soan()
        tva = self.tv('An')
        self.assertEqual(tva[TV + 'doi-chieu-phieu-can']['he_thong'], 'cho')
        self.assertNotIn(TV + 'tom-tat-ngay', tva)                                       # việc của một người: vẫn riêng người đó


if __name__ == '__main__':
    unittest.main()
