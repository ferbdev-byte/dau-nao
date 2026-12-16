# -*- coding: utf-8 -*-
"""B118: mã Facebook hỏng thì máy chủ báo người điều hành ngay, một lần mỗi lần hỏng (khởi động lại không báo lại), qua dòng sự kiện
của trang và kênh đẩy thông báo. Graph API giả như B95: không gọi mạng thật."""
from unittest import mock

from khung import *  # noqa: F401,F403
from thienkhu.phong import facebook as fbm
import test_b95_truyen_thong as b95

CAU = 'Facebook mất kết nối, page ngưng đăng. Làm 3 bước trên màn Truyền thông.'


def khan(p, truoc, tt):
    return [x for x in p.su_kien(truoc, tt, time.time()) if isinstance(x, tuple) and x[0] == 'khan']


class BaoMatKetNoi(unittest.TestCase):
    def test_hong_bao_mot_lan_khoi_dong_lai_khong_bao_noi_lai_hong_nua_bao_lai(self):
        g = b95.GraphGia()
        g.loi[('GET', '/me/accounts')] = fbm.LoiFB('hết hạn', 190, het_han=True)
        p, _, _, _ = b95.tt_moi(graph=g)
        now = time.time()
        tt = p.kiem(None, now)
        self.assertTrue(tt['can_noi'])
        self.assertEqual(khan(p, None, tt), [('khan', CAU)])                    # đúng câu chủ đặt
        tt2 = p.kiem(tt, now + 60)
        self.assertEqual(khan(p, tt, tt2), [])                                  # vẫn hỏng: không báo lại
        q = fbm.TruyenThong(p.tep, p.thu_muc, p.khoa_page, doc_ma=lambda: (b95.MA_NGUOI, 1.0), graph=g, mo_bao_ve=b95.BoBoc.mo, bao_ve=b95.BoBoc.bao)
        tt3 = q.kiem(None, now + 120)
        self.assertTrue(tt3['can_noi'])
        self.assertEqual(khan(q, None, tt3), [])                                # khởi động lại, sổ nhớ đã báo
        del g.loi[('GET', '/me/accounts')]
        tt4 = q.kiem(tt3, now + 180)
        self.assertEqual((tt4['noi'], tt4['can_noi'], khan(q, tt3, tt4)), (True, False, []))
        with open(p.tep, encoding='utf-8') as f:
            self.assertNotIn('hong_bao', json.load(f))                          # nối lại được thật: xoá dấu đã báo
        g.loi[('GET', '/' + b95.PAGE)] = fbm.LoiFB('hết hạn', 190, het_han=True)
        tt5 = q.kiem(tt4, now + 7 * 3600)                                       # lượt đọc lại hồ sơ page gặp mã hỏng
        self.assertTrue(tt5['can_noi'])
        self.assertEqual(khan(q, tt4, tt5), [('khan', CAU)])                    # lần hỏng mới: báo lại một lần
        self.assertNotIn(b95.MA_PAGE, json.dumps(tt5))

    def test_chua_noi_thi_khong_bao(self):
        p, _, _, _ = b95.tt_moi(doc_ma=lambda: ('', 0))
        tt = p.kiem(None, time.time())
        self.assertEqual((tt['can_noi'], khan(p, None, tt)), (False, []))

    def test_luot_khong_goi_facebook_khong_xoa_dau_da_bao(self):
        g = b95.GraphGia()
        p, _, _, _ = b95.tt_moi(graph=g)
        now = time.time()
        tt = p.kiem(None, now)
        g.loi[('GET', '/' + b95.PAGE)] = fbm.LoiFB('hết hạn', 190, het_han=True)
        tt = p.kiem(tt, now + 7 * 3600)
        self.assertEqual(khan(p, None, tt), [('khan', CAU)])
        with open(p.tep, encoding='utf-8') as f:
            so = json.load(f)
        so['nghi_toi'], so['ho_so_luc'] = now + 10 ** 6, now + 7 * 3600         # lượt sau máy chủ nghỉ phần đọc, hồ sơ còn mới: không gọi Facebook
        with open(p.tep, 'w', encoding='utf-8') as f:
            json.dump(so, f)
        n = len(g.goi_ds)
        tt2 = p.kiem(tt, now + 7 * 3600 + 60)
        self.assertEqual((len(g.goi_ds), tt2['can_noi']), (n, False))
        with open(p.tep, encoding='utf-8') as f:
            so = json.load(f)
        self.assertIn('hong_bao', so)                                           # không có bằng chứng nối lại: giữ dấu
        so['nghi_toi'], so['ho_so_luc'] = 0, 0
        with open(p.tep, 'w', encoding='utf-8') as f:
            json.dump(so, f)
        tt3 = p.kiem(tt2, now + 7 * 3600 + 120)                                 # gọi lại, mã vẫn hỏng: không báo lần hai
        self.assertEqual((tt3['can_noi'], khan(p, tt2, tt3)), (True, []))

    def test_vong_phong_ghi_su_kien_va_day_thong_bao(self):
        class ThuKhan(phong.Phong):
            ma, ten = 'thu-khan', 'Thử khẩn'

            def kiem(self, truoc, now):
                return {}

            def su_kien(self, truoc, tt, now):
                return [('khan', 'Chữ khẩn thử B118'), 'Dòng thường thử B118']

            def hen(self, tt, now):
                return []
        tin = []
        self.addCleanup(lambda: srv.phong_tt.pop('thu-khan', None))
        with mock.patch.object(mc.phong, 'notify', lambda t, *a, **k: tin.append(t) or True):
            srv.phong_luot(ThuKhan(), None)
        self.assertEqual(tin, ['Chữ khẩn thử B118'])                            # chỉ việc khẩn mới đẩy ra ngoài
        ev = [(e['kind'], e.get('phong'), e['text']) for e in srv.snapshot(0)['events'] if 'thử B118' in e['text']]
        self.assertEqual(ev[-2:], [('phong', 'thu-khan', 'Chữ khẩn thử B118'), ('phong', 'thu-khan', 'Dòng thường thử B118')])


if __name__ == '__main__':
    unittest.main()
