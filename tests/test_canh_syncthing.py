# -*- coding: utf-8 -*-
"""B236 mục 4: máy chủ canh Syncthing của chính nó (chỉ GET tới 127.0.0.1, năm phút một lần).

- Syncthing không trả lời, hay có máy đã ghép mà không nối được máy nào, liên tục quá 15 phút thì lên Cần để ý; sống lại thì hết.
- Máy chủ mới chạy, chưa đủ số đo, thì không báo oan.
- Bộ chuyển chỉ GET, chỉ 127.0.0.1; khoá API đọc lúc chạy, không vào trạng thái. Bài này chỉ dùng máy chủ giả và khoá mẫu.

Chạy: python van-phong/test_server.py test_canh_syncthing"""
from khung import *  # noqa: F401,F403
from thienkhu import mien, syncthing_tai_cho as stc  # noqa: E402

PHUT = 60
T0 = 1_800_000_000
KHOA_MAU = 'khoa-mau-khong-that'
CHET = None
TOT = {'co_may': 2, 'noi': 1}
MAT_NOI = {'co_may': 2, 'noi': 0}


def chay(ds, t0=T0, nhip=5 * PHUT):
    """Cho từng số đo vào quy tắc, cách nhau `nhip` giây. Trả (trạng thái, lúc đo cuối)."""
    tt, now = None, t0
    for i, do in enumerate(ds):
        now = t0 + i * nhip
        tt = mien.syncthing_do_moi(tt, do, now)
    return tt, now


class QuyTacCanhSyncthing(unittest.TestCase):
    def test_14_phut_chua_bao_16_phut_bao(self):
        tt, _ = chay([CHET, CHET, CHET, CHET])           # đo ở phút 0, 5, 10, 15
        self.assertEqual(mien.syncthing_can_de_y(tt, T0 + 14 * PHUT), [])
        w = mien.syncthing_can_de_y(tt, T0 + 16 * PHUT)
        self.assertEqual(len(w), 1)
        self.assertEqual(w[0]['ma'], 'syncthing')
        self.assertEqual(w[0]['muc'], mien.VUA)
        self.assertIn(mien._gio_ngan(T0), w[0]['text'])   # nói rõ từ lúc nào
        self.assertIn('Mở lại Syncthing', w[0]['goi_y'])
        for cau in (w[0]['text'] + ' ' + w[0]['goi_y']).split('.'):
            self.assertLess(len(cau.split()), 20, cau)
        self.assertNotIn('—', w[0]['text'] + w[0]['goi_y'])

    def test_mat_noi_cung_bao_sau_15_phut(self):
        tt, _ = chay([MAT_NOI] * 4)
        w = mien.syncthing_can_de_y(tt, T0 + 16 * PHUT)
        self.assertEqual(len(w), 1)
        self.assertIn('không nối được', w[0]['text'])
        self.assertEqual(mien.syncthing_can_de_y(tt, T0 + 14 * PHUT), [])

    def test_mat_noi_ngoai_gio_lam_thi_khong_bao_con_chet_thi_van_bao(self):
        dem = T0 + 12 * 3600          # T0 là 15:20 thứ Sáu (giờ Việt Nam), 08:00 theo UTC: 12 giờ sau đều ngoài 7-18 giờ
        tt, _ = chay([MAT_NOI] * 4, t0=dem)
        self.assertEqual(mien.syncthing_can_de_y(tt, dem + 16 * PHUT), [])
        tt, _ = chay([CHET] * 4, t0=dem)
        self.assertEqual(len(mien.syncthing_can_de_y(tt, dem + 16 * PHUT)), 1)

    def test_doi_tu_chet_sang_mat_noi_van_tinh_tu_luc_dau(self):
        tt, _ = chay([CHET, CHET, MAT_NOI, MAT_NOI])
        w = mien.syncthing_can_de_y(tt, T0 + 16 * PHUT)
        self.assertEqual(len(w), 1)
        self.assertIn(mien._gio_ngan(T0), w[0]['text'])

    def test_song_lai_thi_het(self):
        tt, now = chay([CHET, CHET, CHET, CHET, TOT])
        self.assertEqual(mien.syncthing_can_de_y(tt, now + PHUT), [])
        tt, now = chay([CHET, CHET, CHET, TOT, CHET])      # vừa xấu lại thì tính lại từ đầu
        self.assertEqual(mien.syncthing_can_de_y(tt, now + 10 * PHUT), [])

    def test_khoi_dong_chua_du_so_do_khong_bao_oan(self):
        self.assertEqual(mien.syncthing_can_de_y(None, T0), [])
        self.assertEqual(mien.syncthing_can_de_y(mien.syncthing_do_moi(None, CHET, T0), T0 + 30 * PHUT), [])   # một số đo xấu thôi

    def test_chua_ghep_may_nao_hay_khong_ro_ket_noi_thi_khong_bao(self):
        for do in ({'co_may': 0, 'noi': 0}, {'co_may': None, 'noi': None}):
            tt, _ = chay([do] * 6)
            self.assertEqual(mien.syncthing_can_de_y(tt, T0 + 40 * PHUT), [], do)

    def test_trang_thai_la_json_khong_co_khoa(self):
        tt, _ = chay([CHET, TOT, MAT_NOI])
        self.assertNotIn(KHOA_MAU, json.dumps(tt))


class _GiaSyncthing(http.server.BaseHTTPRequestHandler):
    tra = {}            # đường dẫn -> (mã, thân)
    nhan = []           # (phương thức, đường, khoá)

    def log_message(self, *a):
        pass

    def _lam(self):
        type(self).nhan.append((self.command, self.path, self.headers.get('X-API-Key')))
        ma, than = type(self).tra.get(self.path, (404, {}))
        b = json.dumps(than).encode('utf-8')
        self.send_response(ma)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    do_GET = do_POST = do_PUT = do_DELETE = _lam


class BoChuyenSyncthing(unittest.TestCase):
    def mo(self, tra):
        _GiaSyncthing.tra, _GiaSyncthing.nhan = tra, []
        sv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), _GiaSyncthing)
        threading.Thread(target=sv.serve_forever, daemon=True).start()
        self.addCleanup(sv.server_close)
        self.addCleanup(sv.shutdown)
        return 'http://127.0.0.1:%d' % sv.server_address[1]

    TOT_TRA = {'/rest/noauth/health': (200, {'status': 'OK'}),
               '/rest/system/status': (200, {'myID': 'MAY-CHU'}),
               '/rest/system/connections': (200, {'connections': {'MAY-CHU': {'connected': False}, 'BAN-A': {'connected': True},
                                                                  'BAN-B': {'connected': False}}})}

    def test_tra_loi_tot(self):
        goc = self.mo(self.TOT_TRA)
        self.assertEqual(stc.do(goc, KHOA_MAU), {'co_may': 2, 'noi': 1})
        self.assertTrue(_GiaSyncthing.nhan)
        self.assertEqual({m for m, _p, _k in _GiaSyncthing.nhan}, {'GET'})
        self.assertIn(('GET', '/rest/system/connections', KHOA_MAU), _GiaSyncthing.nhan)

    def test_tra_loi_loi(self):
        goc = self.mo({'/rest/noauth/health': (500, {})})
        self.assertIsNone(stc.do(goc, KHOA_MAU))

    def test_song_ma_khoa_sai_thi_khong_ro_ket_noi(self):
        goc = self.mo({'/rest/noauth/health': (200, {'status': 'OK'}), '/rest/system/status': (403, {}), '/rest/system/connections': (403, {})})
        self.assertEqual(stc.do(goc, 'khoa-sai'), {'co_may': None, 'noi': None})

    def test_khong_nghe(self):
        s = socket.socket()
        s.bind(('127.0.0.1', 0))
        cong = s.getsockname()[1]
        s.close()
        self.assertIsNone(stc.do('http://127.0.0.1:%d' % cong, KHOA_MAU))

    def test_chi_hoi_127_0_0_1(self):
        with self.assertRaises(ValueError):
            stc.do('http://192.168.1.5:8384', KHOA_MAU)

    def test_dia_chi_doc_tu_tep_cau_hinh_mau(self):
        d = tempfile.mkdtemp(dir=TMP)
        p = os.path.join(d, 'config.xml')
        with open(p, 'w', encoding='utf-8') as f:
            f.write('<configuration><gui tls="true"><address>0.0.0.0:9999</address><apikey>%s</apikey></gui></configuration>' % KHOA_MAU)
        self.assertEqual(stc.dia_chi(p), ('https://127.0.0.1:9999', KHOA_MAU))
        self.assertEqual(stc.dia_chi(os.path.join(d, 'khong-co.xml')), ('http://127.0.0.1:8384', ''))

    def test_ma_bo_chuyen_chi_get(self):
        with open(stc.__file__, encoding='utf-8') as f:
            ma = f.read()
        self.assertNotRegex(ma, r"method\s*=|data\s*=|'(POST|PUT|PATCH|DELETE)'")


class LapRapCanhSyncthing(unittest.TestCase):
    def test_luot_ghi_trang_thai_va_len_can_de_y(self):
        cs = mc.canh_syncthing
        cu = dict(cs.STC)
        self.addCleanup(lambda: (cs.STC.clear(), cs.STC.update(cu)))
        now = time.time()
        for i in range(4):
            cs.stc_luot(now - (20 - 5 * i) * PHUT, do=lambda: None)
        with mc.nen.lock:
            s0 = json.loads(json.dumps(mc.nen.snap))
        self.assertIn('syncthing', [w['ma'] for w in mc.bao_cao.attention(s0)])
        cs.stc_luot(now, do=lambda: dict(TOT))
        self.assertNotIn('syncthing', [w['ma'] for w in mc.bao_cao.attention(s0)])


if __name__ == '__main__':
    unittest.main()
