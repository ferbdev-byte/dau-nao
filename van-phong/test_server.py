# -*- coding: utf-8 -*-
"""Kiểm thử cho server.py. Chạy: python van-phong/test_server.py

Dựng một kho tạm và một máy chủ tạm ở cổng khác, không đụng tới kho thật hay máy chủ đang chạy.
"""
import datetime, importlib.util, json, os, shutil, socket, sys, tempfile, threading, time, unittest, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = tempfile.mkdtemp(prefix='thienkhu-test-')
KHO = os.path.join(TMP, 'Kho')
for d in ('Nhan-vien/An', 'Nhan-vien/Binh', 'Chung/Ke-toan', '_DAU-NAO/Bao-cao'):
    os.makedirs(os.path.join(KHO, d))
with open(os.path.join(KHO, 'Nhan-vien', 'An', 'Hop dong 01.docx'), 'w') as f:
    f.write('x' * 2000)
with open(os.path.join(KHO, 'Nhan-vien', 'An', 'Mật khẩu ngân hàng.txt'), 'w', encoding='utf-8') as f:
    f.write('bi mat')
_s = socket.socket(); _s.bind(('127.0.0.1', 0)); PORT = _s.getsockname()[1]; _s.close()
os.environ.update(DAUNAO_KHO=KHO, DAUNAO_PORT=str(PORT), APPDATA=TMP)
spec = importlib.util.spec_from_file_location('server', os.path.join(HERE, 'server.py'))
srv = importlib.util.module_from_spec(spec); spec.loader.exec_module(srv)
srv.AO = os.path.join(TMP, 'khong-co-ao.exe')  # không bao giờ gọi Agent Orchestrator thật
srv.BEAT = os.path.join(TMP, 'canh-gac.beat')
srv.backup_targets = lambda: (None, False, None)  # không bao giờ chạy sao lưu thật trong lúc kiểm thử
srv.notify_cfg = lambda: None  # không bao giờ gửi tin thật
cur = srv.walk(); srv.stats(cur); srv.last_cur.update(cur)
httpd = srv.S(('127.0.0.1', PORT), srv.H)
threading.Thread(target=httpd.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:%d' % PORT


def post(path, body, headers=None):
    h = {'Content-Type': 'application/json', 'X-DauNao': '1'} if headers is None else headers
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode('utf-8'), headers=h, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        e.read()
        return e.code, None


class TenNhayCam(unittest.TestCase):
    def test_bat_ten_co_dau_va_khong_dau(self):
        for n in ('Mật khẩu ngân hàng.txt', 'MAT-KHAU.txt', 'cookie_fb.json', 'Cookies.sqlite', 'api-token.txt', '.env', 'id_rsa', 'khoa.pem'):
            self.assertTrue(srv.sensitive(n), n)

    def test_khong_bat_nham_ten_thuong(self):
        for n in ('Hợp đồng 12.docx', 'Bảng kê tháng 11.xlsx', 'laptop.xlsx', 'Biên bản họp.pdf'):
            self.assertFalse(srv.sensitive(n), n)


class QuyenHoiKho(unittest.TestCase):
    def test_chi_doc_trong_kho_va_khong_co_grep_bash(self):
        self.assertTrue(srv.ASK_ALLOW.startswith('Read(//'))
        self.assertIn('/**)', srv.ASK_ALLOW)
        for t in ('Grep', 'Bash', 'Write', 'Edit'):
            self.assertNotIn(t, srv.ASK_ALLOW)
        self.assertIn('*cookie*', srv.ASK_DENY)


class QuetKho(unittest.TestCase):
    def test_dem_file_theo_nguoi(self):
        s = srv.snapshot(0)
        an = [u for u in s['staff'] if u['name'] == 'An'][0]
        self.assertEqual(an['files'], 2)
        self.assertEqual(s['cookie']['count'], 1)
        self.assertEqual(s['kho']['files'], 2)

    def test_mo_ta_duong_dan(self):
        self.assertEqual(srv.describe(os.path.join('Nhan-vien', 'An', 'a.docx'))[0], 'An')
        self.assertIsNone(srv.describe(os.path.join('Chung', 'Ke-toan', 'a.xlsx'))[0])

    def test_ngay_lam_viec(self):
        self.assertEqual(srv.workdays_since(time.time()), 0)
        self.assertGreaterEqual(srv.workdays_since(time.time() - 10 * 86400), 6)


class BaoCao(unittest.TestCase):
    def test_bao_cao_khong_lo_ten_nhay_cam_va_co_muc_can_de_y(self):
        name = srv.make_report()
        with open(os.path.join(KHO, '_DAU-NAO', 'Bao-cao', name), encoding='utf-8') as f:
            t = f.read()
        self.assertIn('Hop dong 01.docx', t)
        self.assertNotIn('Mật khẩu ngân hàng', t)
        self.assertIn('## Cần để ý', t)
        self.assertIn('Binh chưa gửi file nào', t)
        self.assertIn('Lính canh không chạy', t)


class Http(unittest.TestCase):
    def test_trang_va_trang_thai(self):
        with urllib.request.urlopen(BASE + '/api/ping', timeout=10) as r:
            self.assertEqual(json.loads(r.read())['app'], 'thien-khu')
        with urllib.request.urlopen(BASE + '/api/state', timeout=10) as r:
            s = json.loads(r.read().decode('utf-8'))
        for k in ('kho', 'staff', 'sync', 'backup', 'models', 'ver', 'guard', 'notify'):
            self.assertIn(k, s)
        self.assertFalse(s['notify'])

    def test_khong_phuc_vu_file_ngoai_danh_sach(self):
        for p in ('/server.py', '/../server.py', '/src/s1.js', '/canh-gac.pyw'):
            with self.assertRaises(urllib.error.HTTPError) as c:
                urllib.request.urlopen(BASE + p, timeout=10)
            self.assertEqual(c.exception.code, 404)

    def test_post_thieu_header_hoac_sai_origin_bi_chan(self):
        self.assertEqual(post('/api/act', {'do': 'report'}, {'Content-Type': 'application/json'})[0], 403)
        self.assertEqual(post('/api/act', {'do': 'report'}, {'Content-Type': 'text/plain', 'X-DauNao': '1'})[0], 403)
        self.assertEqual(post('/api/act', {'do': 'report'}, {'Content-Type': 'application/json', 'X-DauNao': '1', 'Origin': 'http://evil.example'})[0], 403)
        self.assertEqual(post('/api/khac', {})[0], 403)

    def test_sai_host_bi_chan(self):
        req = urllib.request.Request(BASE + '/api/state', headers={'Host': 'evil.example'})
        with self.assertRaises(urllib.error.HTTPError) as c:
            urllib.request.urlopen(req, timeout=10)
        self.assertEqual(c.exception.code, 403)

    def test_viec_la_va_thu_muc_la_bi_tu_choi(self):
        self.assertIn('error', post('/api/act', {'do': 'xoa-het'})[1])
        self.assertIn('error', post('/api/act', {'do': 'open', 'target': 'staff:..'})[1])
        self.assertIn('error', post('/api/act', {'do': 'open', 'target': 'C:\\Windows'})[1])
        self.assertIn('error', post('/api/act', {'do': 'open', 'target': 'staff:Khong-co'})[1])

    def test_giao_viec_bi_tu_choi_khi_model_chua_san_sang(self):
        self.assertIn('error', post('/api/act', {'do': 'task', 'model': 'claude-code', 'text': 'viec thu nghiem dai'})[1])

    def test_thong_bao_va_sao_luu_bao_ro_khi_chua_cau_hinh(self):
        self.assertIn('error', post('/api/act', {'do': 'notify_test'})[1])
        self.assertFalse(srv.notify('thu'))
        r = post('/api/act', {'do': 'backup'})[1]
        self.assertIn('error', r)

    def test_lap_bao_cao_qua_http(self):
        code, j = post('/api/act', {'do': 'report'})
        self.assertEqual(code, 200)
        self.assertIn('msg', j)


class HopThu(unittest.TestCase):
    def test_giao_viec_cho_nguoi_va_doc_trang_thai_claude(self):
        code, j = post('/api/act', {'do': 'assign', 'staff': 'An', 'text': 'Soạn báo giá cho công ty A'})
        self.assertIn('msg', j)
        hub = os.path.join(KHO, 'Nhan-vien', 'An', '_thien-khu')
        self.assertEqual(len(os.listdir(os.path.join(hub, 'viec-moi'))), 1)
        with open(os.path.join(hub, 'trang-thai', 'claude-1.json'), 'w', encoding='utf-8') as f:
            json.dump({'viec': 'Đang soạn báo giá'}, f)
        with open(os.path.join(hub, 'trang-thai', 'hong.json'), 'w') as f:
            f.write('khong phai json')
        h = srv.staff_hub('An')
        self.assertEqual((h['inbox'], h['doing'], h['done']), (1, 0, 0))
        self.assertEqual([a['name'] for a in h['agents']], ['claude-1'])
        self.assertTrue(h['agents'][0]['active'])

    def test_hop_thu_khong_bi_dem_la_ho_so(self):
        post('/api/act', {'do': 'assign', 'staff': 'Binh', 'text': 'Một việc thử nghiệm'})
        self.assertFalse(any('_thien-khu' in rel for rel in srv.walk()))

    def test_khong_giao_cho_nguoi_la_hoac_viec_qua_ngan(self):
        self.assertIn('error', post('/api/act', {'do': 'assign', 'staff': '..', 'text': 'Một việc thử nghiệm'})[1])
        self.assertIn('error', post('/api/act', {'do': 'assign', 'staff': 'An', 'text': 'ngắn'})[1])


class NhatKyVaCauHinh(unittest.TestCase):
    def test_su_kien_duoc_ghi_ben_va_doc_lai_duoc(self):
        srv.emit('thu', 'Sự kiện thử cho nhật ký bền')
        d = os.path.join(KHO, '_DAU-NAO', 'Nhat-ky')
        fs = os.listdir(d)
        self.assertEqual(len(fs), 1)
        with open(os.path.join(d, fs[0]), encoding='utf-8') as f:
            last = json.loads(f.readlines()[-1])
        self.assertEqual(last['text'], 'Sự kiện thử cho nhật ký bền')
        n = srv._ev
        srv.events.clear()
        srv.restore_events()
        self.assertTrue(any(e['text'] == 'Sự kiện thử cho nhật ký bền' for e in srv.events))
        self.assertEqual(srv._ev, n)

    def test_nhat_ky_khong_bi_dem_la_ho_so_va_lenh_duoc_ghi_lai(self):
        post('/api/act', {'do': 'rescan'})
        self.assertFalse(any('Nhat-ky' in rel for rel in srv.walk()))
        self.assertTrue(any(e.get('kind') == 'act' and e.get('do') == 'rescan' for e in srv.events))

    def test_cau_hinh_mac_dinh_va_gio(self):
        c = srv.snapshot(0)['conf']
        self.assertEqual((c['bao_cao'], c['sao_luu'], c['nhac_viec']), ('07:35', '22:00', '17:00'))
        self.assertEqual(srv.hhmm('khong-co', '06:05'), (6, 5))


class CapNhat(unittest.TestCase):
    def gia(self, branch='main', dirty='', behind='0'):
        calls = []

        def git(*a, timeout=90):
            calls.append(a)
            if a[:2] == ('rev-parse', '--abbrev-ref'):
                return 0, branch
            if a[0] == 'rev-list':
                return 0, behind
            if a[0] == 'status':
                return 0, dirty
            return 0, 'abc1234'
        srv.git = git
        return calls

    def test_khong_cap_nhat_khi_khong_o_main(self):
        calls = self.gia(branch='thu-nghiem', behind='3')
        self.assertIn('error', srv.update_apply())
        self.assertFalse(any(c[0] in ('merge', 'reset') for c in calls))

    def test_khong_cap_nhat_khi_co_sua_doi_chua_luu(self):
        calls = self.gia(dirty=' M van-phong/server.py', behind='3')
        self.assertIn('error', srv.update_apply())
        self.assertFalse(any(c[0] in ('merge', 'reset') for c in calls))

    def test_da_moi_nhat_thi_khong_lam_gi(self):
        calls = self.gia()
        self.assertIn('msg', srv.update_apply())
        self.assertFalse(any(c[0] in ('merge', 'reset') for c in calls))
        self.assertEqual(srv.snapshot(0)['update']['head'], 'abc1234')


if __name__ == '__main__':
    ok = False
    try:
        ok = unittest.main(verbosity=1, exit=False).result.wasSuccessful()
    finally:
        httpd.shutdown()
        shutil.rmtree(TMP, ignore_errors=True)
    sys.exit(0 if ok else 1)
