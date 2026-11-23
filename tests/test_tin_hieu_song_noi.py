# -*- coding: utf-8 -*-
"""Bài nối hai phía của tín hiệu sống: tệp tình trạng do lính canh thật (van-phong/canh-gac.pyw) ghi, đọc qua bộ đọc thật của máy chủ
(nen.doc_tin_hieu_song) và lên /api/state của máy chủ tạm. Hợp đồng: specs/002-tin-hieu-song/contracts/tep-trang-thai.md và api-state.md.

Lính canh nạp như một mô-đun tên khác __main__ (khối __main__, khoá cổng 8764 không chạy). Lính canh hỏi /api/ping của máy chủ tạm thật;
đích giả nằm trên 127.0.0.1 cổng 0. Không gọi mạng thật, không đụng %APPDATA% thật, không đụng tệp thật trong van-phong.
Chạy riêng: python van-phong/test_server.py test_tin_hieu_song_noi"""
import copy
import importlib.machinery
import importlib.util

from khung import *  # noqa: F401,F403

_DUONG = os.path.join(HERE, 'canh-gac.pyw')
_nap = importlib.machinery.SourceFileLoader('canh_gac_noi', _DUONG)
cg = importlib.util.module_from_spec(importlib.util.spec_from_loader('canh_gac_noi', _nap))
_nap.exec_module(cg)
TSH_GOC = copy.deepcopy(cg.TSH)


def _lay(path):
    try:
        with urllib.request.urlopen(BASE + path, timeout=30) as r:
            return r.status, r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'replace')


class TinHieuSongNoi(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(dir=TMP)
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.ma_dich = 200
        self.duong_nhan = []
        tc = self

        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                tc.duong_nhan.append(self.path)
                self.send_response(tc.ma_dich)
                self.send_header('Content-Length', '2')
                self.end_headers()
                self.wfile.write(b'OK')

            def log_message(self, *a):
                pass

        may = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
        may.daemon_threads = True
        threading.Thread(target=may.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True).start()
        self.addCleanup(may.server_close)
        self.addCleanup(may.shutdown)
        self.cong_dich = may.server_address[1]

        # lính canh: hỏi máy chủ tạm thật, ghi tệp tình trạng vào đúng chỗ máy chủ tạm đọc (srv.TIN_HIEU_SONG, nằm trong TMP)
        self.assertTrue(os.path.abspath(srv.TIN_HIEU_SONG).startswith(os.path.abspath(TMP)))
        self.dat('PORT', PORT)
        self.dat('TRANG_THAI', srv.TIN_HIEU_SONG)
        self.addCleanup(self._xoa, srv.TIN_HIEU_SONG)
        self.dat('BEAT', os.path.join(self.tmp, 'canh-gac.beat'))
        self.dat('LOG', os.path.join(self.tmp, 'canh-gac.log'))
        self.dat('CONF_KHO', os.path.join(self.tmp, 'kho-cau-hinh.json'))
        self.dat('TSH', copy.deepcopy(TSH_GOC))
        cu = os.environ.get('APPDATA')
        os.environ['APPDATA'] = os.path.join(self.tmp, 'appdata')
        self.addCleanup(os.environ.__setitem__, 'APPDATA', cu)
        rieng = os.path.join(self.tmp, 'appdata', 'TrungTam')
        os.makedirs(rieng)
        self.url = 'http://127.0.0.1:%d/ma-bi-mat-789' % self.cong_dich
        viet(os.path.join(rieng, 'cau-hinh.json'), json.dumps({'tin_hieu_song_url': self.url}))
        # máy chủ: lính canh đang chạy (tệp nhịp mới)
        viet(srv.BEAT, str(time.time()))
        self.addCleanup(self._xoa, srv.BEAT)
        self.addCleanup(self.cho)   # chạy trước khi trả các tên: luồng gửi còn lại không ghi vào bài sau

    def _xoa(self, p):
        try:
            os.remove(p)
        except OSError:
            pass

    def dat(self, ten, gia_tri):
        cu = getattr(cg, ten)
        setattr(cg, ten, gia_tri)
        self.addCleanup(setattr, cg, ten, cu)

    def cho(self, han=5):
        t = cg.TSH.get('luong')
        if t is not None:
            t.join(han)

    def nhip(self, now):
        ok = cg.alive()
        cg.nhip_tin_hieu_song(ok, now)
        self.cho()
        return ok

    def tep(self):
        with open(srv.TIN_HIEU_SONG, encoding='utf-8') as f:
            return f.read()

    def state(self):
        code, than = _lay('/api/state')
        self.assertEqual(code, 200)
        return than, json.loads(than)['tin_hieu_song']

    def khong_lo(self, *chu):
        dia = '127.0.0.1:%d' % self.cong_dich
        for c in chu:
            self.assertNotIn('ma-bi-mat-789', c)
            self.assertNotIn(dia, c)

    def test_linh_canh_ghi_may_chu_doc(self):
        t0 = int(time.time())
        cg.bat_dau_tin_hieu_song(t0)
        # lần 1: máy chủ tạm trả lời đúng, đích giả trả 200
        self.assertTrue(self.nhip(t0))
        self.assertEqual(self.duong_nhan, ['/ma-bi-mat-789'])
        doc = srv.doc_tin_hieu_song()
        self.assertIsInstance(doc, dict)
        self.assertEqual((doc['bat'], doc['lan_cuoi']['ket_qua'], doc['lan_duoc']), (True, 'duoc', t0))
        than, tsh = self.state()
        self.assertEqual(tsh['tt'], 'bat')
        self.assertIsNone(tsh['ly_do'])
        self.assertEqual(tsh['lan_cuoi'], {'luc': t0, 'loai': 'song', 'duoc': doc['lan_cuoi']['ket_qua'] == 'duoc', 'loi': None})
        self.assertEqual(tsh['lan_duoc'], doc['lan_duoc'])
        self.khong_lo(than, self.tep())

        # lần 2 (sau 300 giây): đích giả trả 500 -> lỗi; lan_duoc vẫn là lần được trước
        self.ma_dich = 500
        self.assertTrue(self.nhip(t0 + 300))
        self.assertEqual(self.duong_nhan, ['/ma-bi-mat-789', '/ma-bi-mat-789'])
        doc = srv.doc_tin_hieu_song()
        self.assertEqual((doc['lan_cuoi']['ket_qua'], doc['lan_cuoi']['loi'], doc['lan_cuoi']['ma'], doc['lan_duoc']),
                         ('loi', 'ma-tra-ve', 500, t0))
        than, tsh = self.state()
        self.assertEqual(tsh['tt'], 'bat')
        self.assertEqual(tsh['lan_cuoi'], {'luc': t0 + 300, 'loai': 'song', 'duoc': doc['lan_cuoi']['ket_qua'] == 'duoc',
                                           'loi': 'dịch vụ trả mã 500'})
        self.assertFalse(tsh['lan_cuoi']['duoc'])
        self.assertEqual(tsh['lan_duoc'], doc['lan_duoc'])

        # địa chỉ không ra khỏi lính canh: không ở /api/state, tệp tình trạng, nhật ký lính canh
        with open(cg.LOG, encoding='utf-8') as f:
            nhat_ky = f.read()
        self.khong_lo(than, self.tep(), nhat_ky)
