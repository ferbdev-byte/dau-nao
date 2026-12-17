# -*- coding: utf-8 -*-
"""B127: Sức khoẻ Facebook mỗi ngày 06:00: mã robot (debug_token), ứng dụng, quyền đọc page, phiên Chrome nhóm, hạn mức; tự sửa cái sửa được,
việc cần người báo chủ một lần qua kênh thông báo (B118). Graph và Chrome giả: không gọi mạng, không mở Chrome thật.
Chạy riêng: python van-phong/test_server.py test_b127_suc_khoe_fb"""
import io
from unittest import mock

from khung import *  # noqa: F401,F403
from thienkhu.phong import facebook as fbm  # noqa: E402
from thienkhu.phong import suc_khoe_fb as sk  # noqa: E402
from thienkhu.phong import nhom_fb as nf  # noqa: E402
from thienkhu.phong import website as ws  # noqa: E402

MA = 'EA' + 'r' * 60            # mã robot giả
MA_PAGE = 'EA' + 'p' * 60
PAGE = '106204665577354'
NOW = 1797566400                # một ngày bất kỳ
TOT = {'is_valid': True, 'expires_at': 0, 'app_id': '42', 'scopes': list(sk.QUYEN) + ['public_profile'],
       'granular_scopes': [{'scope': 'pages_manage_posts', 'target_ids': [PAGE]}, {'scope': 'pages_show_list'}]}


class GraphGia:
    def __init__(self):
        self.goi_ds, self.loi, self.dung = [], {}, 12

    def goi(self, ma, duong, tham=None, phuong='GET', truong=None, tep=None):
        self.goi_ds.append((ma, duong, phuong, dict(truong or {})))
        l = self.loi.get(duong)
        if l:
            if isinstance(l, list):
                e = l.pop(0)
                if not l:
                    del self.loi[duong]
            else:
                e = l
            raise e
        if duong == '/debug_token':
            return {'data': dict(TOT)}
        if duong == '/app':
            return {'id': '42', 'name': 'Ung dung cong ty'}
        if duong.endswith('/published_posts'):
            return {'data': [{'id': PAGE + '_9'}]}
        return {'id': PAGE, 'name': 'Page cong ty'}


class FbGia:
    def __init__(self, g, ma=MA):
        self.g, self.page_id, self._ma, self.noi_ep = g, PAGE, ma, []

    def doc_ma(self):
        return (self._ma, 1.0)

    def noi(self, ep=False):
        self.noi_ep.append(ep)
        return {'id': PAGE, 'ten': 'Page', 'ma': MA_PAGE}, ''


class NhomGia:
    nhom = 'nhom-cong-ty'

    def __init__(self, *kq):
        self.kq = list(kq)

    def kiem_phien(self):
        return self.kq.pop(0) if len(self.kq) > 1 else self.kq[0]


def moi(g=None, nhom=None, bao=None, ma=MA):
    d = tempfile.mkdtemp(dir=TMP)
    g = g or GraphGia()
    da_bao = []
    k = sk.SucKhoeFB(os.path.join(d, 'suc-khoe-fb.json'), FbGia(g, ma), nhom=nhom or NhomGia('xong'), app_id='42',
                     bao=bao or (lambda chu: da_bao.append(chu) or True))
    return k, g, da_bao


class XetMa(unittest.TestCase):
    def test_ma_tot_va_cac_loi(self):
        self.assertEqual(sk.xet_ma(TOT, NOW, PAGE, '42')[0::2], (True, False))
        self.assertIn('không hết hạn', sk.xet_ma(TOT, NOW, PAGE, '42')[1])
        self.assertEqual(sk.xet_ma(dict(TOT, is_valid=False), NOW)[2], True)
        sap = sk.xet_ma(dict(TOT, expires_at=NOW + 3 * 86400), NOW)
        self.assertEqual((sap[0], sap[2]), (False, True))
        self.assertIn('3 ngày', sap[1])
        thieu = sk.xet_ma(dict(TOT, scopes=['pages_show_list']), NOW)
        self.assertEqual((thieu[0], thieu[2]), (False, True))
        self.assertIn('read_insights', thieu[1])
        self.assertFalse(sk.xet_ma(TOT, NOW, PAGE, '99')[0])                    # mã của ứng dụng khác
        self.assertFalse(sk.xet_ma(TOT, NOW, '555', '42')[0])                   # quyền đăng bài không gồm page đã ghim
        self.assertTrue(sk.xet_ma(dict(TOT, expires_at=NOW + 60 * 86400), NOW)[0])


class MotLuot(unittest.TestCase):
    def test_moi_muc_on_chi_ghi_nhat_ky_khong_bao_so_khong_co_ma(self):
        k, g, bao = moi()
        muc = k.chay(NOW)
        self.assertEqual([m['ma'] for m in muc], ['ma', 'app', 'quyen', 'chrome', 'han_muc'])
        self.assertTrue(all(m['ok'] and not m['can'] for m in muc), muc)
        self.assertEqual(bao, [])
        with open(k.tep, encoding='utf-8') as f:
            chu = f.read()
        self.assertNotIn(MA, chu)
        self.assertNotIn(MA_PAGE, chu)
        dt = next(x for x in g.goi_ds if x[1] == '/debug_token')
        self.assertEqual((dt[2], dt[3]), ('POST', {'input_token': MA, 'method': 'GET'}))      # mã cần kiểm đi trong thân, không trong địa chỉ
        self.assertIn('/' + PAGE + '_9/comments', [x[1] for x in g.goi_ds])
        tt = k.kiem(None, NOW + 5)
        self.assertEqual((tt['luc'], tt['can']), (NOW, 0))
        self.assertEqual(k.can_de_y(tt, NOW), [])
        self.assertEqual(k.su_kien({'luc': 1}, tt, NOW), ['Sức khoẻ Facebook: 5/5 mục ổn.'])

    def test_graph_that_ma_khong_nam_trong_dia_chi(self):
        thay = []

        class Tra(io.BytesIO):
            headers = {}

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False
        g = fbm.Graph(mo=lambda req, timeout=0: thay.append(req) or Tra(b'{"data": {"is_valid": true}}'))
        g.goi(MA, '/debug_token', phuong='POST', truong={'input_token': MA, 'method': 'GET'})
        self.assertNotIn(MA, thay[0].full_url)
        self.assertIn(MA.encode(), thay[0].data)

    def test_ma_page_hong_tu_lay_lai_tu_ma_robot(self):
        g = GraphGia()
        g.loi['/' + PAGE] = [fbm.LoiFB('hỏng', 190, het_han=True)]
        k, _, bao = moi(g)
        q = next(m for m in k.chay(NOW) if m['ma'] == 'quyen')
        self.assertTrue(q['ok'])
        self.assertIn('tự lấy lại', q['sua'])
        self.assertEqual(k.fb.noi_ep, [False, True])
        self.assertEqual(bao, [])

    def test_han_muc_cao_khong_can_nguoi(self):
        g = GraphGia()
        g.dung = 91
        k, _, bao = moi(g)
        h = k.chay(NOW)[-1]
        self.assertEqual((h['ok'], h['can']), (False, False))
        self.assertEqual(bao, [])

    def test_ung_dung_bi_chan(self):
        g = GraphGia()
        g.loi['/app'] = fbm.LoiFB('chặn', 368)
        k, _, bao = moi(g)
        a = k.chay(NOW)[1]
        self.assertEqual((a['ok'], a['can']), (False, True))
        self.assertIn('developers.facebook.com', bao[0])

    def test_chua_co_ma(self):
        k, _, bao = moi(ma='')
        m = k.chay(NOW)
        self.assertEqual((m[0]['ok'], m[0]['can']), (False, True))
        self.assertEqual(len(bao), 1)


class BaoMotLan(unittest.TestCase):
    def test_checkpoint_bao_mot_lan_het_loi_roi_loi_lai_bao_lai(self):
        nhom = NhomGia('dang-nhap')
        k, _, bao = moi(nhom=nhom)
        c = k.chay(NOW)[3]
        self.assertEqual((c['ok'], c['can']), (False, True))
        self.assertEqual(len(bao), 1)
        self.assertIn('Đăng nhập Facebook', bao[0])                             # kèm một câu phải làm gì
        k.chay(NOW + 86400)
        self.assertEqual(len(bao), 1)                                           # cùng lỗi ngày sau: không báo lại
        tt = k.kiem(None, NOW + 86400)
        self.assertEqual(k.can_de_y(tt, NOW)[0]['ma'], 'suc-khoe-fb')
        nhom.kq = ['xong']
        k.chay(NOW + 2 * 86400)
        nhom.kq = ['dang-nhap']
        k.chay(NOW + 3 * 86400)
        self.assertEqual(len(bao), 2)

    def test_gui_khong_duoc_thi_thu_lai_o_luot_hoi_tham(self):
        gui = []
        ok = [False]
        k, _, _ = moi(nhom=NhomGia('dang-nhap'), bao=lambda chu: gui.append(chu) or ok[0])
        k.chay(NOW)
        ok[0] = True
        k.kiem(None, NOW + 60)
        k.kiem(None, NOW + 120)
        self.assertEqual(len(gui), 2)                                           # lần đầu lỗi, lần hỏi thăm đầu gửi được, sau đó thôi

    def test_chrome_loi_thu_lai_mot_lan(self):
        k, _, _ = moi(nhom=NhomGia('loi:Chrome không mở cổng điều khiển sau 40 giây.', 'xong'))
        c = k.chay(NOW)[3]
        self.assertTrue(c['ok'])
        self.assertIn('thử lại', c['sua'])


class LoiLa(unittest.TestCase):
    def test_loi_la_van_ghi_luot_khong_lap_lai(self):
        class NhomHong(NhomGia):
            def kiem_phien(self):
                raise RuntimeError('lạ')
        k, _, _ = moi(nhom=NhomHong('xong'))
        c = k.chay(NOW)[3]
        self.assertEqual((c['ma'], c['ok']), ('chrome', False))
        self.assertEqual(k.kiem(None, NOW)['luc'], NOW)
        k2, _, _ = moi()
        k2.chay = lambda now: (_ for _ in ()).throw(RuntimeError('lạ'))
        with mock.patch('threading.excepthook', lambda a: None):              # luồng nền ném lỗi: không in ra bài kiểm
            self.assertIn('msg', k2.lam('sk_chay', {}))
            het = time.time() + 5
            while k2._chay.locked() and time.time() < het:
                time.sleep(0.02)
        tt = k2.kiem(None, time.time())
        self.assertTrue(tt['luc'])                                              # vẫn ghi lượt
        self.assertFalse(k2.den_gio(tt, time.time()))                           # lịch không chạy lại ngay


    def test_kiem_phien_chrome_oserror(self):
        d = tempfile.mkdtemp(dir=TMP)

        class C:
            def mo(s, u):
                raise ConnectionResetError('mất')

            def dong(s):
                pass
        n = nf.DuyetNhom(os.path.join(d, 'n.json'), d, nhom='123', chrome=lambda: C())
        self.assertTrue(n.kiem_phien().startswith('loi:'))
        self.assertTrue(n._chay.acquire(blocking=False))
        n._chay.release()


class GioKiem(unittest.TestCase):
    def test_moi_ngay_06h(self):
        k, _, _ = moi()
        t = time.localtime(NOW)

        def h(gio, ngay=0):
            return time.mktime((t.tm_year, t.tm_mon, t.tm_mday + ngay, gio, 1, 0, 0, 0, -1))
        self.assertTrue(k.den_gio({'luc': 0}, h(3)))                            # chưa kiểm lần nào: kiểm ngay
        self.assertFalse(k.den_gio({'luc': h(7, -1)}, h(5)))
        self.assertTrue(k.den_gio({'luc': h(7, -1)}, h(6)))
        self.assertFalse(k.den_gio({'luc': h(6)}, h(9)))
        self.assertTrue(k.den_gio({'luc': h(3)}, h(6)))                         # kiểm lúc 3h (vừa cài) vẫn kiểm lại lúc 6h
        self.assertEqual(k.hen({'luc': h(7, -1), 'dang': True}, h(6)), [])


class PhienChrome(unittest.TestCase):
    def chrome(self, url, c_user):
        class C:
            def mo(s, u):
                s.di = [u]

            def den(s, u):
                s.di.append(u)

            def jj(s, js):
                return {'url': url, 'duong': '/', 'mk': False}

            def co_phien(s, u):
                return c_user

            def dong(s):
                pass
        return C()

    def test_kiem_phien(self):
        d = tempfile.mkdtemp(dir=TMP)
        n = nf.DuyetNhom(os.path.join(d, 'n.json'), d, nhom='123', chrome=lambda: self.chrome('https://www.facebook.com/', True))
        self.assertEqual(n.kiem_phien(), 'xong')
        n.chrome = lambda: self.chrome('https://www.facebook.com/checkpoint/1501092823525282/', True)
        self.assertEqual(n.kiem_phien(), 'dang-nhap')
        n.chrome = lambda: self.chrome('https://www.facebook.com/', False)
        self.assertEqual(n.kiem_phien(), 'dang-nhap')                           # không có cookie c_user: đã đăng xuất
        self.assertTrue(n._chay.acquire(blocking=False))                        # khoá lượt đã trả
        self.assertEqual(n.kiem_phien(), 'ban')
        n._chay.release()


class GanVaoPhongWebsite(unittest.TestCase):
    def test_lich_lenh_va_the(self):
        k, _, _ = moi()
        w = ws.Website(os.path.join(tempfile.mkdtemp(dir=TMP), 'w.json'), sk=k)
        tt = w.kiem(None, NOW)
        self.assertIn('sk', tt)
        self.assertIn('sk_chay', w.hen(tt, NOW))
        self.assertIn(('sk_chay', 'Kiểm sức khoẻ Facebook ngay'), w.lenh(tt))
        k._chay.acquire()
        self.assertIn('error', w.lam('sk_chay', tt))                            # đang kiểm: không chạy chồng
        k._chay.release()
        with open(os.path.join(GOC, 'van-phong', 'src', 'host-moi', 'man', 'truyen-thong.js'), encoding='utf-8') as f:
            js = f.read()
        self.assertIn("tieu:'Sức khoẻ Facebook'", js)
        self.assertIn("lenh='sk_chay'", js)
        with open(os.path.join(GOC, 'van-phong', 'thienkhu', 'may_chu', 'phong.py'), encoding='utf-8') as f:
            self.assertIn('sk=SUC_KHOE_FB', f.read())


if __name__ == '__main__':
    unittest.main()
