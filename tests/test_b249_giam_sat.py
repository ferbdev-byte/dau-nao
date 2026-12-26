# -*- coding: utf-8 -*-
"""B249: giám sát hệ thống, gom lỗi app, bản tin sáng. Quy tắc thuần, bộ chuyển với một hệ thống giả trên máy này, và các lượt của vòng.

Chạy riêng: python van-phong/test_server.py test_b249_giam_sat"""
from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
import calendar, http.server, json, os, tempfile, threading, time, unittest  # noqa: E401
from unittest import mock
from thienkhu import giam_sat as gs, ke_toan

KHOA = 'khoa-doc-thu-nghiem-0123456789-abcdef'
T0 = time.mktime((2026, 12, 26, 7, 0, 0, 0, 0, -1))      # 07:00 giờ máy


def nhom(ma='auto-0123456789ab', nguoi=1, bao=1, **k):
    return dict({'id': ma, 'kind': ma.split('-')[0], 'screen': 'Chấm công', 'error': 'TypeError: x is undefined', 'reports': bao,
                 'users': nguoi, 'first': T0, 'last': T0, 'versions': ['1.0.8']}, **k)


class B249QuyTac(unittest.TestCase):
    def test_hong_ba_lan_moi_bao_mot_tin_chay_lai_bao_mot_tin(self):
        tt, tins = {}, []
        for i, ok in enumerate([False, False, None, False, False, True, True]):
            tt, tin = gs.buoc(tt, {'api': ok}, T0 + 300 * i)
            tins.append(tin)
        self.assertEqual([bool(t) for t in tins], [False, False, False, True, False, True, False], 'không đo được thì không tính, không báo lặp')
        self.assertTrue(tins[3].startswith('Đang hỏng: máy chủ API từ 07:00 (3 lần đo liền)'), tins[3])
        self.assertEqual(tins[5], 'Đã chạy lại: máy chủ API sau 25 phút')
        self.assertEqual((tt['bao'], tt['hong'], len(tt['qua'])), ([], {}, 1))

    def test_loi_moi_va_du_ba_nguoi(self):
        da, v = gs.loi_moi({}, [nhom(), nhom('user-FEEDBACK'), nhom('user-BUG')], T0, '2026-12-26')
        self.assertEqual([(g['id'], l) for g, l in v], [('auto-0123456789ab', 'moi'), ('user-BUG', 'moi')], 'góp ý không thành việc sửa')
        da, v = gs.loi_moi(da, [nhom(nguoi=2, bao=2)], T0 + 600, '2026-12-26')
        self.assertEqual(v, [])
        da, v = gs.loi_moi(da, [nhom(nguoi=3, bao=4)], T0 + 1200, '2026-12-26')
        self.assertEqual([l for _, l in v], ['nguoi'])
        da, v = gs.loi_moi(da, [nhom(nguoi=5, bao=9), nhom('user-BUG')], T0 + 1800, '2026-12-27')
        self.assertEqual([(g['id'], l) for g, l in v], [('user-BUG', 'moi')], 'ngày mới: báo người dùng là nhóm mới; lỗi màn đã giao thì thôi')
        da, v = gs.loi_moi(da, [nhom()], T0 + 1800 + 8 * 86400, '2027-01-04')
        self.assertEqual([l for _, l in v], ['moi'], 'quá 7 ngày không gặp thì là lỗi mới')

    def test_dong_so_buoc(self):
        d = gs.dong_so_buoc(nhom(error='Lỗi “đặc biệt” … ' + 'x' * 400), 'moi', T0, r'C:\Kho\_DAU-NAO\Nhat-ky\loi-app\2026-12-26.md')
        self.assertTrue(d.startswith('- 26/12 07:00 CAN SUA LOI APP man Cham cong: Loi dac biet ... xxx'), d)
        self.assertTrue(d.endswith(r'(loi moi; 1 bao, 1 nguoi, ban 1.0.8). B249 tu dong, so loi C:\Kho\_DAU-NAO\Nhat-ky\loi-app\2026-12-26.md'), d)
        self.assertTrue(len(d) <= 300 and d.isascii() and '\n' not in d)
        self.assertIn('Toi > Ho tro & bao loi (tu 3 nguoi gap; 3 bao, 3 nguoi', gs.dong_so_buoc(nhom('user-BUG', 3, 3), 'nguoi', T0, 'x.md'))

    def test_so_ngay(self):
        s = gs.so_ngay([nhom(nguoi=2, bao=3), nhom('user-BUG')], '2026-12-26', T0)
        self.assertIn('# Lỗi app ngày 26/12/2026', s)
        self.assertIn('| Màn tự gửi | Chấm công | TypeError: x is undefined | 3 | 2 | 1.0.8 | 07:00 | 07:00 |', s)
        self.assertIn('| Người dùng báo | Lỗi |  | 1 | 1 | 1.0.8 | 07:00 | 07:00 |', s)
        self.assertIn('Chưa có báo lỗi nào trong ngày.', gs.so_ngay([], '2026-12-26', T0))

    def test_ban_tin_sang(self):
        luc = (7, 30)
        self.assertFalse(gs.den_gio({}, T0 + 29 * 60, luc))
        self.assertTrue(gs.den_gio({}, T0 + 31 * 60, luc))
        self.assertFalse(gs.den_gio({'ngay_tin': '2026-12-26'}, T0 + 31 * 60, luc), 'mỗi ngày một lần')
        self.assertFalse(gs.den_gio({}, T0 + 4 * 3600, luc), 'máy chủ bật lúc 11:00 thì không gửi bản tin sáng')
        self.assertEqual(gs.ban_tin({}, T0), 'Bản tin sáng: hệ thống ổn. Lỗi app cần sửa từ bản tin trước: 0.')
        self.assertEqual(gs.ban_tin({'bao': ['api'], 'qua': [['site', T0 - 3600, T0 - 1800]], 'loi_moi': 2}, T0),
                         'Bản tin sáng: đang hỏng máy chủ API; đã qua: website hỏng 06:00-06:30. Lỗi app cần sửa từ bản tin trước: 2 (xem Nhat-ky/loi-app).')


class B249BoChuyenVaVong(unittest.TestCase):
    """Hệ thống giả trên máy này, không bao giờ gọi hệ thống thật."""

    @classmethod
    def setUpClass(cls):
        cls.tt = tt = {'health': (200, {'status': 'ok'}), 'web': 200, 'goi': []}
        luc = {'first': '2026-12-26T01:00:00.000Z', 'last': '2026-12-26T02:00:00.000Z'}

        class Gia(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                tt['goi'].append(self.path)
                code, body = 404, {}
                if self.path == '/health':
                    code, body = tt['health']
                elif self.path in ('/login', '/'):
                    code = tt['web']
                elif self.path.startswith('/api/v1/hub/accounting/app-errors?since='):
                    if self.headers.get('Authorization') != 'Bearer ' + KHOA:
                        code = 401
                    else:
                        code, body = 200, {'v': 1, 'groups': [
                            dict(luc, id='auto-0123456789ab', kind='auto', screen='Chấm\ncông', error='a | b `c` <img src=x>', reports=3, users=2,
                                 versions=['1.0.8', '<b>'], message='Nguyễn Văn Bí Mật', userIds=['u1']),
                            dict(luc, id='user-BUG', kind='user', category='BUG', reports=1, users=1, versions='x'),
                            dict(luc, id='user-FEEDBACK', kind='user', reports=2, users=1),
                            dict(luc, id='user-ABC', reports=1, users=1),
                            dict(id='auto-0123456789ac', reports=1, users=1, first='x', last='y'),
                            dict(luc, id='auto-0123456789ad', reports=1, users=5), 'rác']}
                raw = json.dumps(body).encode('utf-8')
                self.send_response(code)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
        cls.gia = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Gia)
        threading.Thread(target=cls.gia.serve_forever, daemon=True).start()
        cls.url = 'http://127.0.0.1:%d' % cls.gia.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.gia.shutdown()
        cls.gia.server_close()

    def setUp(self):
        self.tt['health'] = (200, {'status': 'ok'})

    def test_suc_khoe(self):
        for tra, mong in (((200, {'status': 'ok'}), {'api': True, 'db': True}),
                          ((503, {'status': 'error', 'message': 'Database unavailable'}), {'api': True, 'db': False}),
                          ((503, {}), {'api': False, 'db': None})):
            self.tt['health'] = tra
            self.assertEqual(ke_toan.suc_khoe(self.url), mong, tra)

    def test_loi_app_chi_giu_truong_cho_phep(self):
        n = len(self.tt['goi'])
        self.assertFalse(ke_toan.loi_app(self.url, KHOA, '2026-12-26 00:00')['ok'])
        self.assertEqual(len(self.tt['goi']), n, 'since lạ thì không gọi')
        self.assertEqual(ke_toan.loi_app(self.url, 'sai', '2026-12-25T17:00:00Z')['code'], 401)
        kq = ke_toan.loi_app(self.url, KHOA, '2026-12-25T17:00:00Z')
        self.assertTrue(kq['ok'])
        self.assertEqual([g['id'] for g in kq['groups']], ['auto-0123456789ab', 'user-BUG', 'user-FEEDBACK'], 'mã lạ, giờ lạ, số người hơn số báo thì bỏ')
        a = kq['groups'][0]
        self.assertEqual((a['screen'], a['error'], a['versions'], a['first']), ('Chấm công', "a / b 'c' ‹img src=x›", ['1.0.8'], calendar.timegm((2026, 12, 26, 1, 0, 0))))
        self.assertEqual(sorted(a), ['error', 'first', 'id', 'kind', 'last', 'reports', 'screen', 'users', 'versions'])
        self.assertEqual(kq['groups'][1]['versions'], [])
        self.assertNotIn('Bí Mật', json.dumps(kq, ensure_ascii=False))

    def test_tat_san(self):
        self.assertFalse(mc.giam_sat.GS_BAT, 'chưa bật trong cau-hinh.json thì vòng không chạy')
        with mock.patch.object(mc.giam_sat, 'gs_luot', side_effect=AssertionError('vòng tắt không được đo')):
            self.assertIsNone(mc.giam_sat.gs_loop())
        self.assertIn('giam_sat', mc.PHAN)
        with open(os.path.join(HERE, 'server.py'), encoding='utf-8') as f:
            self.assertIn("vong.chay('giam_sat', mc.giam_sat.gs_loop)", f.read())

    def test_vong(self):
        g, tam, tins, gui = mc.giam_sat, tempfile.mkdtemp(), [], {'ok': True}
        so_buoc = os.path.join(tam, 'SO-BUOC.md')
        with open(so_buoc, 'wb') as f:
            f.write(b'- dong cu\r\n')

        def gia_notify(t):
            if gui['ok']:
                tins.append(t)
            return gui['ok']
        self.tt['health'] = (503, {})
        with mock.patch.multiple(g, KT_API=self.url, KT_WEB=self.url, GS_SITE=self.url, GS_SO_BUOC=so_buoc, GS_LOI=os.path.join(tam, 'loi-app'),
                                 notify=gia_notify, notify_cfg=lambda: ('1:a', '1')), mock.patch.object(mc.so_sach, 'kt_khoa', lambda: KHOA):
            tt = g.gs_luot({}, T0)                  # 07:00 hỏng lần 1; sổ lỗi ngày và hai việc cần sửa
            tt = g.gs_luot(tt, T0 + 300)            # 07:05 hỏng lần 2
            gui['ok'] = False
            tt = g.gs_luot(tt, T0 + 600)            # 07:10 hỏng lần 3 mà kênh gửi hỏng: chưa coi là đã báo
            self.assertEqual((tins, tt.get('bao')), ([], []))
            gui['ok'] = True
            tt = g.gs_luot(tt, T0 + 900)            # 07:15 gửi được
            tt = g.gs_luot(tt, T0 + 1200)           # 07:20 vẫn hỏng: không báo lặp
            self.tt['health'] = (200, {'status': 'ok'})
            tt = g.gs_luot(tt, T0 + 2100)           # 07:35 chạy lại, và tới giờ bản tin sáng
            tt = g.gs_luot(tt, T0 + 2400)           # 07:40 không còn gì để báo
        self.assertEqual(len(tins), 3, tins)
        self.assertTrue(tins[0].startswith('Đang hỏng: máy chủ API từ 07:00'), tins[0])
        self.assertEqual(tins[1], 'Đã chạy lại: máy chủ API sau 35 phút')
        self.assertEqual(tins[2], 'Bản tin sáng: hệ thống ổn; đã qua: máy chủ API hỏng 07:00-07:35. Lỗi app cần sửa từ bản tin trước: 2 (xem Nhat-ky/loi-app).')
        with open(so_buoc, 'rb') as f:
            sb = f.read()
        moi = [d for d in sb[len(b'- dong cu\r\n'):].split(b'\r\n') if d]
        self.assertTrue(sb.startswith(b'- dong cu\r\n') and sb.endswith(b'\r\n'))
        self.assertNotIn(b'\n', sb.replace(b'\r\n', b''), 'giữ kiểu xuống dòng CRLF của sổ')
        self.assertEqual(len(moi), 2, sb)
        self.assertTrue(all(b'CAN SUA LOI APP' in d and d.isascii() and len(d) <= 300 for d in moi), moi)
        with open(os.path.join(tam, 'loi-app', '2026-12-26.md'), encoding='utf-8') as f:
            so = f.read()
        self.assertIn('| Màn tự gửi | Chấm công |', so)
        self.assertIn('| Người dùng báo | Góp ý |', so)
        self.assertNotIn('Bí Mật', so + sb.decode('ascii'))
        self.assertEqual((tt['loi_moi'], tt['ngay_tin']), (0, '2026-12-26'))


if __name__ == '__main__':
    unittest.main()
