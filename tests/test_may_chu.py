# -*- coding: utf-8 -*-
"""Máy chủ: quét kho, quyền hỏi kho, báo cáo, trang và đường /api, quy tắc cần để ý, nhật ký, cập nhật, gọi AI, bảng và biểu đồ,
phiếu mở cổng, vòng lặp nền, máy mới xin nối, đổi máy chủ, và cửa MCP cho MausBot.

Chạy cùng mọi kiểm thử khác: python van-phong/test_server.py (hay chỉ file này: python van-phong/test_server.py test_may_chu)."""
from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
import subprocess  # noqa: E402  (chạy cửa MCP như MausBot chạy)
import types  # noqa: E402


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

    def test_phien_hoi_dap_khong_thay_connector_hay_cai_dat_rieng_cua_may(self):
        # không có hai cờ này, phiên hỏi đáp trên máy host nhìn thấy mọi connector của chủ máy: Gmail, cơ sở dữ liệu, điều khiển máy
        self.assertEqual(srv.ASK_RAO, ('--tools', 'Read,Glob', '--restricted', '--strict-mcp-config'))
        self.assertEqual(srv.ASK_MODEL, ('--model', srv.AI_MODEL))                 # moi lan goi Claude deu ghim model, khong theo mac dinh cua tai khoan
        self.assertEqual(srv.AI_MODEL_MAC_DINH, 'claude-opus-5-5')

    def test_phien_chi_nghi_tren_chu_khong_co_cong_cu_nao(self):
        # quản lý xem lại việc của một bàn chỉ cần lời giao và kết quả đưa vào; phiên đó không mở được file nào trong kho
        self.assertEqual(srv.KHONG_CONG_CU, ('--tools', '', '--restricted', '--strict-mcp-config'))
        goi = []

        class Xong:
            stdout, stderr, returncode = 'được'.encode('utf-8'), b'', 0
        import subprocess
        cu = subprocess.run
        subprocess.run = lambda lenh, **k: goi.append((lenh, k)) or Xong()
        try:
            self.assertEqual(srv.dau_nao_nghi('thử', doc_kho=False), ('được', ''))
            self.assertEqual(srv.dau_nao_nghi('thử'), ('được', ''))
        finally:
            subprocess.run = cu
        (khong, k), (co, _k) = goi
        self.assertEqual(khong[1:6], ['-p'] + list(srv.KHONG_CONG_CU))
        self.assertNotIn('--allowedTools', khong)
        self.assertEqual(co[2:6], list(srv.ASK_RAO))
        self.assertIn('--allowedTools', co)
        self.assertEqual(k['input'], 'thử'.encode('utf-8'))                      # lời dặn đi qua stdin, không nằm trên dòng lệnh
        self.assertNotIn('thử', khong + co)


class ClaudeDungVoiMaLoi(unittest.TestCase):
    """Claude dừng với mã lỗi (hết lượt, mất mạng...) mà vẫn in chữ ra: máy chủ coi là hỏng, như Bàn Việc, không coi chữ đó là câu trả lời."""

    def test_ma_loi_la_hong(self):
        class Loi:
            stdout, stderr, returncode = 'Claude AI usage limit reached'.encode('utf-8'), b'', 1
        import subprocess
        cu, cu_claude, cu_ai, cu_dem = subprocess.run, srv.CLAUDE, srv.AI_FILE, dict(srv.AI)
        subprocess.run, srv.CLAUDE = (lambda lenh, **k: Loi()), __file__
        srv.AI_FILE = os.path.join(tempfile.mkdtemp(dir=TMP), 'goi-ai.json')      # sổ đếm lượt gọi AI riêng cho bài này
        try:
            out, hong = srv.dau_nao_nghi('thử')
            hoi = srv.ask('Hôm nay có gì mới?')
        finally:
            subprocess.run, srv.CLAUDE, srv.AI_FILE = cu, cu_claude, cu_ai
            srv.AI.clear()
            srv.AI.update(cu_dem)
        self.assertEqual(out, '')
        self.assertEqual(hong, 'Claude trên máy chủ dừng giữa chừng (mã 1). Claude AI usage limit reached')
        self.assertNotIn('answer', hoi)
        self.assertIn('usage limit', hoi['error'])


class QuetKho(unittest.TestCase):
    def test_dem_file_theo_nguoi(self):
        s = srv.snapshot(0)
        an = [u for u in s['staff'] if u['name'] == 'An'][0]
        self.assertEqual(an['files'], 2)
        self.assertEqual(s['cookie']['count'], 1)
        self.assertEqual(s['kho']['files'], 2)

    def test_sua_ma_cua_trung_tam_khong_vao_nhat_ky(self):
        ghi, cu = [], srv.emit
        srv.emit = lambda kind, text, **kw: ghi.append((kind, text))
        try:
            srv.diff({}, {os.path.join('_DAU-NAO', 'KIEN-TRUC.md'): (1.0, 10), os.path.join('_DAU-NAO', 'app', 'x.py'): (1.0, 10),
                          os.path.join('_DAU-NAO', 'Bao-cao', 'Bao-cao-2026-11-13-0735.md'): (1.0, 10),
                          os.path.join('Nhan-vien', 'An', 'Bao gia 02.docx'): (1.0, 10)})
        finally:
            srv.emit = cu
        self.assertEqual(sorted(k for k, _ in ghi), ['file_add', 'report'])
        self.assertFalse(any('KIEN-TRUC' in t or 'x.py' in t for _, t in ghi))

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
        self.assertTrue(t.startswith('# Báo cáo Công Ty Bảo Long Scrap · '))
        self.assertIn('Hop dong 01.docx', t)
        self.assertNotIn('Mật khẩu ngân hàng', t)
        self.assertIn('## Cần để ý', t)
        self.assertIn('Binh chưa gửi file nào', t)
        self.assertIn('Lính canh không chạy', t)


class Http(unittest.TestCase):
    def test_trang_va_trang_thai(self):
        with urllib.request.urlopen(BASE + '/api/ping', timeout=10) as r:
            p = json.loads(r.read().decode('utf-8'))
        self.assertEqual(p['app'], 'thien-khu')  # mã kỹ thuật: lính canh và ứng dụng dựa vào đúng chuỗi này
        self.assertEqual(p['org'], 'Công Ty Bảo Long Scrap')
        with urllib.request.urlopen(BASE + '/api/state', timeout=10) as r:
            s = json.loads(r.read().decode('utf-8'))
        for k in ('kho', 'staff', 'sync', 'backup', 'models', 'ver', 'guard', 'notify'):
            self.assertIn(k, s)
        self.assertFalse(s['notify'])
        self.assertEqual((s['org'], s['name']), ('Công Ty Bảo Long Scrap', 'Bảo Long Scrap'))
        with open(os.path.join(HERE, 'src', 'dau.html'), encoding='utf-8') as f:  # tên mặc định trong mã và tiêu đề tĩnh của trang phải khớp
            self.assertIn('<title>%s</title>' % srv.TEN_CONG_TY_MD, f.read())

    def test_ban_thu_3d_la_trang_dung_rieng(self):
        # sân khấu 3D có địa chỉ riêng (cũng là khung nhúng ở Tổng quan); chỉ dùng thư viện có sẵn và chỉ đọc /api/state
        r = urllib.request.urlopen(BASE + '/thu-3d', timeout=10)
        self.assertEqual(r.status, 200)
        t = r.read().decode('utf-8')
        self.assertIn('<script src="three.min.js"></script>', t)
        self.assertIn("fetch('/api/state?since='", t)
        self.assertNotIn('/api/act', t)                           # trang thử không gửi lệnh nào lên máy chủ
        self.assertIn('Chạy thử (mô phỏng)', t)                   # phần chạy thử ghi rõ là mô phỏng
        self.assertIn("f.src='thu-3d?nhung=1'", urllib.request.urlopen(BASE + '/', timeout=10).read().decode('utf-8'))   # Tổng quan của trang chính nhúng chính trang này làm sân khấu

    def test_khong_phuc_vu_file_ngoai_danh_sach(self):
        for p in ('/server.py', '/../server.py', '/src/js/du-lieu.js', '/vendor/three.min.js', '/canh-gac.pyw'):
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


class Mien(unittest.TestCase):
    """Quy tắc thuần tuý: không cần đĩa, không cần máy chủ."""

    def test_soan_roi_doc_lai_mot_viec(self):
        now = datetime.datetime(2026, 11, 13, 9, 30, 0)
        ma = mien.ma_viec(now, 'Soạn báo giá cho công ty A')
        self.assertTrue(ma.startswith('20261113-093000-'))
        v = mien.doc_viec(ma + '.md', mien.soan_viec(ma, 'NhanvienD', 'Soạn báo giá cho công ty A\nHạn: thứ Sáu', now))
        self.assertEqual((v['id'], v['v'], v['cho'], v['tu'], v['title']), (ma, 1, 'NhanvienD', 'trung-tam', 'Soạn báo giá cho công ty A'))
        self.assertEqual(v['created'], now.timestamp())
        self.assertEqual(v['ket_qua'], '')

    def test_doc_ket_qua_va_file_kieu_cu(self):
        cu = '# Việc từ Thiên Khu\n\nGiao cho: An\nGiao lúc: 13/11/2026 08:00\n\nRà hợp đồng B\n\n## Kết quả\nĐã rà, file ở Hop-dong\\B-da-ra.docx\n'
        v = mien.doc_viec('20261113-080000.md', cu)
        self.assertEqual((v['id'], v['v'], v['cho'], v['title']), ('20261113-080000', 0, 'An', 'Rà hợp đồng B'))
        self.assertIn('Đã rà', v['ket_qua'])
        self.assertEqual(mien.doc_viec('x.md', '')['title'], 'Việc không có tiêu đề')

    def test_noi_dung_la_khong_lam_hong_viec_doc(self):
        for text in ('---\nkhông đóng phần đầu\n' * 50, '---\n---\n', '\x00\x01', '---\nthien-khu: abc\nid:\n---\n# \n'):
            v = mien.doc_viec('a.md', text)
            self.assertEqual(v['id'], 'a')
            self.assertEqual(v['v'], 0)

    def test_ten_goi_gon_bo_chu_cong_ty(self):
        for day_du, gon in (('Công Ty Bảo Long Scrap', 'Bảo Long Scrap'), ('CÔNG TY TNHH An Phát', 'TNHH An Phát'),
                            ('cong ty  X', 'X'), ('Bảo Long', 'Bảo Long'), ('Công ty', 'Công ty')):
            self.assertEqual(mien.ten_ngan(day_du), gon)

    def test_chuyen_trang_thai(self):
        a = [{'id': '1', 'state': 'cho'}, {'id': '2', 'state': 'dang-lam'}, {'id': '3', 'state': 'cho'}]
        b = [{'id': '1', 'state': 'dang-lam'}, {'id': '2', 'state': 'xong'}, {'id': '3', 'state': 'cho'}, {'id': '4', 'state': 'cho'}]
        self.assertEqual([(t['id'], cu) for t, cu in mien.chuyen_trang_thai(a, b)], [('1', 'cho'), ('2', 'dang-lam')])

    def goc(self, **doi):
        return trang_goc(**doi)

    def test_khong_co_gi_bat_thuong_thi_danh_sach_rong(self):
        self.assertEqual(mien.can_de_y(self.goc(), 1000.0, lambda t: 0, True, (50, 100)), [])

    def test_viec_nang_dung_truoc_va_co_nut_xu_ly(self):
        s = self.goc(sync={'running': True, 'unsafe': ['Kho']}, report={'today': False},
                     backup={'installed': True, 'cloud': True, 'ext': None, 'last': 1000.0 - 30 * 3600},
                     update={'ok': True, 'branch': 'main', 'behind': 2, 'dirty': False})
        W = mien.can_de_y(s, 1000.0, lambda t: 0, False, (5, 100))
        self.assertEqual([w['muc'] for w in W], sorted((w['muc'] for w in W), key=['cao', 'vua', 'thap'].index))
        ma = {w['ma']: w for w in W}
        self.assertEqual(set(ma), {'chia-se-nham', 'o-day', 'sao-luu-cu', 'linh-canh', 'co-ban-moi', 'chua-bao-cao'})
        self.assertEqual(ma['sao-luu-cu']['do'], {'do': 'backup'})
        self.assertEqual(ma['co-ban-moi']['do'], {'do': 'update'})
        self.assertEqual(ma['chua-bao-cao']['do'], {'do': 'report'})
        self.assertIsNone(ma['chia-se-nham']['do'])

    def test_viec_ket_trong_hop_thu_duoc_bao_theo_nguoi(self):
        s = self.goc(staff_base=[{'name': 'An', 'last': 990.0, 'inbox_old': 1000.0 - 2 * 86400, 'doing_old': 1000.0 - 3 * 86400}])
        W = mien.can_de_y(s, 1000.0, lambda t: 2, True, None)
        self.assertEqual([(w['ma'], w['ai']) for w in W], [('viec-cho-lau', 'An'), ('viec-ket', 'An')])


class NhatKyVaCauHinh(unittest.TestCase):
    def test_su_kien_duoc_ghi_ben_va_doc_lai_duoc(self):
        srv.emit('thu', 'Sự kiện thử cho nhật ký bền')
        d = os.path.join(KHO, '_DAU-NAO', 'Nhat-ky')
        fs = [f for f in os.listdir(d) if f.startswith('su-kien-')]      # Nhat-ky còn có dấu chạy may-chu.dau (B22)
        self.assertEqual(len(fs), 1, fs)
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

    def test_cau_hinh_trong_kho_duoc_doc_va_file_ngoai_kho_thang(self):
        self.assertEqual(srv.CONF_KHO, os.path.join(KHO, '_DAU-NAO', 'cau-hinh.json'))
        p = os.path.join(TMP, 'ch.json')
        viet(p, '{"ke_toan_web": "https://a.example.vn", "gio_bao_cao": "06:00"}')
        self.assertEqual(dict(srv.load_conf(p), **{'gio_bao_cao': '08:00'}), {'ke_toan_web': 'https://a.example.vn', 'gio_bao_cao': '08:00'})
        viet(p, 'không phải json')
        self.assertEqual(srv.load_conf(p), {})                      # file hỏng thì coi như không có, máy chủ vẫn lên
        self.assertEqual(srv.load_conf(os.path.join(TMP, 'khong-co.json')), {})

    def test_cau_hinh_mac_dinh_va_gio(self):
        c = srv.snapshot(0)['conf']
        self.assertEqual((c['bao_cao'], c['sao_luu'], c['nhac_viec']), ('07:35', '22:00', '17:00'))
        self.assertEqual(srv.hhmm('khong-co', '06:05'), (6, 5))
        self.assertEqual(c['ten_cong_ty'], 'Công Ty Bảo Long Scrap')


class CapNhat(unittest.TestCase):
    def gia(self, branch='main', dirty='', behind='0', merged=False):
        calls, o = [], {'branch': branch}

        def git(*a, timeout=90):
            calls.append(a)
            if a[:2] == ('rev-parse', '--abbrev-ref'):
                return 0, o['branch']
            if a[0] == 'merge-base':
                return (0 if merged else 1), ''
            if a[0] == 'checkout':
                o['branch'] = a[-1]
                return 0, ''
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

    def tu_cap_nhat(self, bat):  # bộ kiểm thử cũng chạy trong lúc cập nhật với THIENKHU_AUTO_UPDATE=0, nên đặt rõ ở đây
        cu, srv.AUTO_UPDATE = srv.AUTO_UPDATE, bat
        self.addCleanup(setattr, srv, 'AUTO_UPDATE', cu)

    def test_nhanh_da_gop_thi_tu_ve_main(self):
        self.tu_cap_nhat(True)
        calls = self.gia(branch='doi-ten', merged=True)
        u = srv.ve_main(srv.update_check())
        self.assertIn(('checkout', '-q', 'main'), calls)
        self.assertEqual(u['branch'], 'main')
        self.assertIn('msg', srv.update_apply())  # đã ở main và không có gì mới

    def test_nhanh_chua_gop_hoac_dang_sua_do_thi_o_yen(self):
        self.tu_cap_nhat(True)
        for kw in ({'merged': False}, {'merged': True, 'dirty': ' M van-phong/server.py'}):
            calls = self.gia(branch='doi-ten', **kw)
            self.assertEqual(srv.ve_main(srv.update_check())['branch'], 'doi-ten')
            self.assertFalse(any(c[0] == 'checkout' for c in calls))
        self.tu_cap_nhat(False)  # tắt tự cập nhật thì không tự chuyển nhánh
        calls = self.gia(branch='doi-ten', merged=True)
        self.assertEqual(srv.ve_main(srv.update_check())['branch'], 'doi-ten')
        self.assertFalse(any(c[0] == 'checkout' for c in calls))

    def test_da_moi_nhat_thi_khong_lam_gi(self):
        calls = self.gia()
        self.assertIn('msg', srv.update_apply())
        self.assertFalse(any(c[0] in ('merge', 'reset') for c in calls))
        self.assertEqual(srv.snapshot(0)['update']['head'], 'abc1234')

    def kiem_gia(self, ma_thoat=(0, 0, 0), qua_gio=None, ra=b''):
        """Ba lệnh kiểm giả của phần cập nhật: mã thoát cho trước, lệnh thứ qua_gio thì quá giờ; lệnh kiểm thử ghi `ra` vào đầu ra nó nhận.
        Bản mới qua kiểm thì không thoát tiến trình kiểm thử. Xoá sổ kiểm của bài trước."""
        that, goi = mc.cap_nhat.subprocess, []

        def run(cmd, **k):
            i = len(goi)
            goi.append((cmd, k))
            if i == 2 and k.get('stdout') is not that.DEVNULL:
                k['stdout'].write(ra)
                k['stdout'].flush()
            if qua_gio == i:
                raise that.TimeoutExpired(cmd, 180)
            return that.CompletedProcess(cmd, ma_thoat[i])
        mc.cap_nhat.subprocess = types.SimpleNamespace(run=run, DEVNULL=that.DEVNULL, TimeoutExpired=that.TimeoutExpired)
        hen, mc.cap_nhat.threading = mc.cap_nhat.threading, types.SimpleNamespace(Timer=lambda *a, **k: types.SimpleNamespace(start=lambda: None))
        self.addCleanup(lambda: (setattr(mc.cap_nhat, 'subprocess', that), setattr(mc.cap_nhat, 'threading', hen)))
        self.log, self.hong = (os.path.join(srv.LOG_DIR, t) for t in (mc.cap_nhat.KIEM_LOG, mc.cap_nhat.KIEM_HONG))

        def xoa():                                  # nhật ký thử chỉ có sổ sự kiện (NhatKyVaCauHinh đếm tệp trong đó)
            for p in (self.log, self.hong):
                if os.path.exists(p):
                    os.remove(p)
        xoa()
        self.addCleanup(xoa)
        return goi

    def su_cap_nhat(self):
        return [e['text'] for e in srv.events if e['kind'] == 'update'][-1]

    def test_kiem_hong_thi_ghi_buoc_bai_hong_vao_nhat_ky_va_quay_ve(self):
        calls = self.gia(behind='1')
        self.kiem_gia(ma_thoat=(0, 0, 1), ra=b'..F\n=====\nFAIL: test_a (test_x.Lop.test_a)\n-----\nAssertionError: token=abc123def456 sai\n\nFAILED (failures=1)\n')
        kq = srv.update_apply()
        self.assertIn('bước kiểm thử, mã thoát 1', kq['error'])
        self.assertIn(('reset', '--hard', 'abc1234'), calls)                    # vẫn quay về bản cũ như trước
        self.assertIn('Bài hỏng: test_x.Lop.test_a', self.su_cap_nhat())
        self.assertIn('bước kiểm thử, mã thoát 1', self.su_cap_nhat())
        with open(self.hong, encoding='utf-8') as f:
            hong = f.read()
        self.assertIn('FAIL: test_a (test_x.Lop.test_a)', hong)
        self.assertIn('===== kiểm thử: test_server.py', hong)
        self.assertNotIn('abc123def456', hong)                                  # dạng bí mật bị che trước khi ghi

    def test_buoc_dau_hong_thi_dung_o_do(self):
        calls = self.gia(behind='1')
        goi = self.kiem_gia(ma_thoat=(1, 0, 0))
        self.assertIn('bước biên dịch, mã thoát 1', srv.update_apply()['error'])
        self.assertEqual(len(goi), 1)
        self.assertIn(('reset', '--hard', 'abc1234'), calls)

    def test_qua_gio_thi_ghi_ly_do(self):
        calls = self.gia(behind='1')
        self.kiem_gia(qua_gio=2, ra=b'....')
        self.assertIn('bước kiểm thử quá 600 giây', srv.update_apply()['error'])
        self.assertIn(('reset', '--hard', 'abc1234'), calls)
        self.assertTrue(os.path.exists(self.hong))

    def test_buoc_dau_qua_gio_thi_ghi_han_cua_buoc_do(self):
        self.gia(behind='1')
        self.kiem_gia(qua_gio=0)
        self.assertIn('bước biên dịch quá 180 giây', srv.update_apply()['error'])

    def test_han_kiem_thu_doi_duoc_va_khong_duoi_han_buoc(self):
        cu = os.environ.pop('THIENKHU_KIEM_THU_TOI_DA', None)
        self.addCleanup(lambda: os.environ.__setitem__('THIENKHU_KIEM_THU_TOI_DA', cu) if cu is not None else os.environ.pop('THIENKHU_KIEM_THU_TOI_DA', None))
        self.assertEqual(mc.cap_nhat.han_kiem_thu(), 600)
        for dat_vao, ra in (('900', 900), ('60', 180), ('0', 600), ('-5', 600), ('abc', 600), (' 1200 ', 1200)):
            os.environ['THIENKHU_KIEM_THU_TOI_DA'] = dat_vao
            self.assertEqual(mc.cap_nhat.han_kiem_thu(), ra, dat_vao)
        os.environ['THIENKHU_KIEM_THU_TOI_DA'] = '900'
        self.gia(behind='1')
        goi = self.kiem_gia(ra=b'OK\n')
        self.assertIn('msg', srv.update_apply())
        self.assertEqual([k['timeout'] for _c, k in goi], [180, 180, 900])

    def test_luot_cap_nhat_bo_bai_rclone_that_ma_ci_va_chay_rieng_thi_khong(self):
        self.assertTrue(trong_luot_cap_nhat({'THIENKHU_AUTO_UPDATE': '0', 'KIEM_GIAO_DIEN': '0'}))    # môi trường cap_nhat.py đặt (bản cũ lẫn bản mới)
        self.assertFalse(trong_luot_cap_nhat({'THIENKHU_AUTO_UPDATE': '0'}))                          # CI
        self.assertFalse(trong_luot_cap_nhat({}))                                                     # chạy riêng trên máy host
        self.assertFalse(trong_luot_cap_nhat({'KIEM_GIAO_DIEN': '0'}))
        calls = self.gia(behind='1')
        goi = self.kiem_gia(ra=b'OK\n')
        srv.update_apply()
        self.assertTrue(all(trong_luot_cap_nhat(k['env']) for _c, k in goi))
        self.assertFalse(any(c[0] == 'reset' for c in calls))

    def test_kiem_dat_thi_cap_nhat_nhu_cu(self):
        calls = self.gia(behind='1')
        goi = self.kiem_gia(ra=b'....\nOK\n')
        self.assertIn('msg', srv.update_apply())
        self.assertFalse(any(c[0] == 'reset' for c in calls))
        self.assertEqual([os.path.basename(c[-1]) for c, _k in goi], ['canh-gac.pyw', '--check', 'test_server.py'])   # cùng ba lệnh
        self.assertEqual([(k['timeout'], k['env']['THIENKHU_AUTO_UPDATE'], k['env']['KIEM_GIAO_DIEN']) for _c, k in goi],
                         [(180, '0', '0'), (180, '0', '0'), (600, '0', '0')])            # bước kiểm thử có hạn riêng
        self.assertIn('cập nhật từ', self.su_cap_nhat())
        self.assertFalse(os.path.exists(self.hong))
        with open(self.log, encoding='utf-8') as f:
            self.assertIn('OK', f.read())

    def test_khong_mo_duoc_so_kiem_thi_kiem_nhu_truoc(self):
        calls = self.gia(behind='1')
        goi = self.kiem_gia(ma_thoat=(0, 0, 1))
        cu, mc.cap_nhat._so_kiem = mc.cap_nhat._so_kiem, lambda *a: None
        self.addCleanup(setattr, mc.cap_nhat, '_so_kiem', cu)
        self.assertIn('bước kiểm thử, mã thoát 1', srv.update_apply()['error'])
        self.assertTrue(all(k['stdout'] is subprocess.DEVNULL for _c, k in goi))
        self.assertIn(('reset', '--hard', 'abc1234'), calls)


class MayMoiXinNoi(unittest.TestCase):
    """Máy mới chỉ vào kho khi chủ bấm duyệt; duyệt thì máy chủ tự thêm máy, tạo thư mục riêng, chia sẻ Chung."""
    MAY = 'ABCDEFG-1111111-2222222-3333333-4444444-5555555-6666666-7777777'

    def setUp(self):
        self.cu = srv.st_goi
        self.goi = []
        self.folders = [{'id': 'chung', 'label': 'Chung', 'path': os.path.join(KHO, 'Chung'), 'type': 'sendonly', 'devices': [{'deviceID': 'TOI'}]}]
        self.cho = {self.MAY: {'name': 'Máy NhanvienD kế toán', 'address': '10.0.0.5:22000'}}

        def gia(path, body=None, method=None):
            self.goi.append((method or ('POST' if body is not None else 'GET'), path, body))
            if path == '/rest/cluster/pending/devices':
                return dict(self.cho)
            if path.startswith('/rest/cluster/pending/devices?device='):
                self.cho.clear()
                return None
            if path == '/rest/config/folders' and body is None:
                return json.loads(json.dumps(self.folders))
            if path == '/rest/config/folders':
                self.folders.append(body)
                return None
            if path == '/rest/system/status':
                return {'myID': 'TOI'}
            if path == '/rest/config/defaults/device':
                return {'deviceID': '', 'name': '', 'autoAcceptFolders': False}
            if path == '/rest/config/defaults/folder':
                return {'id': '', 'label': '', 'path': '', 'type': 'sendreceive', 'devices': []}
            if path == '/rest/config/devices':
                self.cho.clear()
                return None
            if path.startswith('/rest/config/folders/'):
                self.folders[0] = body
                return None
            raise AssertionError(path)
        srv.st_goi = gia
        srv.may_quet()

    def tearDown(self):
        srv.st_goi = self.cu
        srv.MAY['cho'] = []
        shutil.rmtree(os.path.join(KHO, 'Nhan-vien', 'NhanvienD'), ignore_errors=True)

    def test_may_xin_noi_hien_can_de_y_va_khong_tu_vao(self):
        W = srv.may_can_de_y()
        self.assertEqual((len(W), W[0]['nhap'], W[0]['do']), (1, 'May-lan-ke-toan', {'do': 'dev_ok', 'id': self.MAY}))
        self.assertFalse(any(g[0] == 'POST' for g in self.goi))                  # chỉ đọc, chưa thêm gì
        code, r = post('/api/act', {'do': 'dev_ok', 'id': self.MAY, 'ten': 'NhanvienD kế toán'})
        self.assertIn('chữ không dấu', r['error'])
        code, r = post('/api/act', {'do': 'dev_ok', 'id': self.MAY, 'ten': 'An'})
        self.assertIn('Đã có nhân viên tên An', r['error'])
        code, r = post('/api/act', {'do': 'dev_ok', 'id': 'KHONG-CO', 'ten': 'NhanvienD'})
        self.assertIn('không còn trong danh sách', r['error'])

    def test_duyet_thi_them_may_tao_thu_muc_rieng_va_chia_se_chung(self):
        code, r = post('/api/act', {'do': 'dev_ok', 'id': self.MAY, 'ten': 'NhanvienD'})
        self.assertIn('Đã thêm NhanvienD', r['msg'])
        self.assertTrue(os.path.isdir(os.path.join(KHO, 'Nhan-vien', 'NhanvienD')))
        may = next(b for m, p, b in self.goi if p == '/rest/config/devices')
        self.assertEqual(may['deviceID'], self.MAY)
        moi = self.folders[-1]
        self.assertEqual((moi['label'], moi['type'], [d['deviceID'] for d in moi['devices']]), ('NhanvienD', 'sendreceive', ['TOI', self.MAY]))
        self.assertEqual([d['deviceID'] for d in self.folders[0]['devices']], ['TOI', self.MAY])   # Chung được chia sẻ thêm cho máy này
        self.assertEqual(self.folders[0]['type'], 'sendonly')
        self.assertEqual(srv.may_can_de_y(), [])

    def test_tu_choi_thi_khong_them_gi(self):
        code, r = post('/api/act', {'do': 'dev_no', 'id': self.MAY})
        self.assertIn('Đã từ chối', r['msg'])
        self.assertFalse(any(p == '/rest/config/devices' for m, p, b in self.goi))
        self.assertEqual(len(self.folders), 1)


class TranGoiAI(unittest.TestCase):
    def setUp(self):
        self.cu = (srv.AI_TRAN, srv.AI_FILE, dict(srv.AI))
        srv.AI_TRAN, srv.AI_FILE = 3, os.path.join(tempfile.mkdtemp(dir=TMP), 'goi-ai.json')
        srv.AI.update(ngay='', so=0, bao='')

    def tearDown(self):
        srv.AI_TRAN, srv.AI_FILE = self.cu[0], self.cu[1]
        srv.AI.update(self.cu[2])

    def test_cham_tran_thi_dau_nao_nghi_toi_ngay_mai(self):
        self.assertEqual([srv.ai_xin() for _ in range(5)], [True, True, True, False, False])
        self.assertEqual(srv.ai_xem(), {'so': 3, 'tran': 3, 'ten': 0, 'tran_ten': srv.TL_TRAN, 'ten_tok': 0, 'tran_ten_tok': srv.TL_TRAN_TOKEN})
        out, hong = srv.dau_nao_nghi('thử')
        self.assertEqual(out, '')
        self.assertIn('chạm trần', hong)
        self.assertTrue(any(w['ma'] == 'tran-ai' for w in srv.snapshot(0)['watch']))
        srv.AI['ngay'] = '2000-01-01'                       # sang ngày khác: đếm lại từ đầu
        self.assertTrue(srv.ai_xin())
        self.assertEqual(srv.ai_xem()['so'], 1)

    def test_dat_ten_tinh_theo_luong_chu_khong_theo_so_lan(self):
        """Quỹ đặt tên tài liệu tính theo chữ đưa cho Claude (ước token = ký tự/4): lô lớn không bị tính như nhiều lần gọi; vượt quỹ thì
        không gọi Claude, báo chạm trần (vòng đặt tên để nguyên hàng chờ); quỹ hỏi đáp không bị ăn vào."""
        cu = (srv.TL_TRAN, srv.TL_TRAN_TOKEN, srv.CLAUDE)
        self.addCleanup(lambda: (setattr(srv, 'TL_TRAN', cu[0]), setattr(srv, 'TL_TRAN_TOKEN', cu[1]), setattr(srv, 'CLAUDE', cu[2])))
        srv.TL_TRAN, srv.TL_TRAN_TOKEN, srv.CLAUDE = 0, 1000, os.path.join(TMP, 'khong-co-claude.exe')
        self.assertEqual([srv.ai_xin('ten', 2000) for _ in range(3)], [True, True, False])     # 500 + 500 token, lần ba vượt 1.000
        self.assertEqual((srv.ai_xem()['ten'], srv.ai_xem()['ten_tok'], srv.ai_xem()['so']), (2, 1000, 0))
        self.assertFalse(srv.ten_con())
        out, hong = srv.dau_nao_nghi('x' * 40, 'ten', doc_kho=False)                       # vượt quỹ: không chạy Claude (Claude giả ở đây không có)
        self.assertEqual(out, '')
        self.assertIn('chạm trần (khoảng 1000 token)', hong)
        self.assertTrue(srv.ai_xin())                                                      # quỹ hỏi đáp vẫn còn
        srv.TL_TRAN_TOKEN = 0                                                              # 0: không đặt trần
        self.assertTrue(srv.ai_xin('ten', 10 ** 7) and srv.ten_con())
        srv.AI['ngay'] = '2000-01-01'
        self.assertEqual((srv.ai_xin('ten', 3), srv.ai_xem()['ten_tok']), (True, 1))       # sang ngày khác: đếm lại; 3 ký tự vẫn tính một token


class BangVaBieuDo(unittest.TestCase):
    """Trợ lý ghi bảng, biểu đồ thành khối chữ trong kết quả; máy chủ kiểm rồi đưa dữ liệu lên trang, không đưa mã."""
    KQ = ('Đã đối chiếu xong, 2 khách còn nợ.\n\n```bang\nTiêu đề: Công nợ tháng 10\nKhách | Còn nợ | Hạn\n---|---|---\nMinh Long | 120.000.000 | 30/11\n'
          '<script>alert(1)</script> | 45.500.000 |\n```\n\n```bieu-do\nTuần 1 | 12,5 tấn\nTuần 2 | 1.200\nTuần 3 | không rõ\nTuần 4 | -3\n```\nHết.')

    def test_doc_khoi_bang_va_bieu_do(self):
        h = mien.trinh_bay(self.KQ)
        self.assertEqual((h[0]['kieu'], h[0]['ten'], h[0]['cot']), ('bang', 'Công nợ tháng 10', ['Khách', 'Còn nợ', 'Hạn']))
        self.assertEqual(h[0]['dong'], [['Minh Long', '120.000.000', '30/11'], ['<script>alert(1)</script>', '45.500.000', '']])   # chữ thô; trang tự thoát ký tự
        self.assertEqual((h[1]['kieu'], h[1]['nhan'], h[1]['so']), ('cot', ['Tuần 1', 'Tuần 2', 'Tuần 4'], [12.5, 1200.0, -3.0]))
        self.assertEqual(mien.bo_khoi(self.KQ).split(), 'Đã đối chiếu xong, 2 khách còn nợ. Hết.'.split())
        self.assertEqual([mien.doc_so(x) for x in ('1.200,5', '1,200.5', '12,5', '3.000', '0.75', 'abc')], [1200.5, 1200.5, 12.5, 3000.0, 0.75, None])
        self.assertEqual(mien.trinh_bay('```bang\nchỉ một hàng\n```\n```python\nprint(1)\n```'), [])
        to = '```bang\n' + '\n'.join(' | '.join('o%d' % c for c in range(12)) for _ in range(60)) + '\n```'
        b = mien.trinh_bay(to)[0]
        self.assertEqual((len(b['cot']), len(b['dong'])), (8, 40))

    def test_viec_xong_co_bang_thi_len_trang(self):
        r = post('/api/act', {'do': 'assign', 'staff': 'Binh', 'text': 'Đối chiếu công nợ tháng 10 rồi lập bảng'})[1]
        ma = r['msg'].split()[3]
        hub = os.path.join(KHO, 'Nhan-vien', 'Binh', '_hop-thu')
        os.makedirs(os.path.join(hub, 'viec-xong'), exist_ok=True)
        with open(os.path.join(hub, 'viec-moi', ma + '.md'), encoding='utf-8') as f:
            goc = f.read()
        os.remove(os.path.join(hub, 'viec-moi', ma + '.md'))
        with open(os.path.join(hub, 'viec-xong', ma + '.md'), 'w', encoding='utf-8') as f:
            f.write(goc + '\n\n## Kết quả\n' + self.KQ + '\n')
        t = next(x for x in hop_thu.doc(KHO, 'Binh', time.time())['tasks'] if x['id'] == ma)
        self.assertEqual([h['kieu'] for h in t['hien']], ['bang', 'cot'])
        self.assertNotIn('```', t['ket_qua'])
        self.assertEqual(hop_thu.tim_viec(KHO, 'Binh', ma)['hien'][0]['ten'], 'Công nợ tháng 10')


from thienkhu import ghi_an_toan as gat  # noqa: E402


class SoMayChuGhiAnToan(unittest.TestCase):
    """Sổ quan trọng của máy chủ trong Nhat-ky (B22 T004): ghi có .bak qua ghi an toàn, bước nạp đọc qua doc_json nên sổ hỏng lấy lại .bak thay vì
    nạp rỗng rồi ghi đè; quét kho không đếm .bak, .hong-* là hồ sơ."""

    def test_quet_bo_qua_ban_du_phong_va_ban_hong(self):
        """Quét kho chỉ bỏ .bak/.hong-* của sổ tay ở gốc kho (máy chủ ghi). Tệp trong Nhan-vien không bao giờ bị bỏ theo đuôi .bak/.hong-*:
        token.json.bak của nhân viên vẫn là hồ sơ, vẫn vào bộ đếm Bảo Mật và có cảnh báo như trước B22 (review M v2 PHẢI SỬA 2)."""
        self.assertTrue(srv.skip_file('x.json.12.3.dang-ghi.tmp'))
        for t in ('Hop dong.docx', 'hong-20261126.docx', 'bao-gia.pdf', 'Hop dong.docx.bak', 'mat-khau.txt.bak', 'token.json.bak', 'so.json.bak',
                  'lich.json.hong-20261126-010203', 'SO-TAY.md.bak'):
            self.assertFalse(srv.skip_file(t), t)
        an = os.path.join(KHO, 'Nhan-vien', 'An')
        nv = ('token.json.bak', 'credentials.json.bak', 'lich.json.hong-20261126-010203', 'SO-TAY.md.bak')
        goc = ('SO-TAY.md.bak', 'SO-TAY.md.hong-20261126-010203', 'SO-TAY.md.hong-20261126-010203-2')
        truoc = srv.walk()
        srv.stats(truoc)
        dem = srv.snap['cookie']['count']
        for p in [os.path.join(an, t) for t in nv] + [os.path.join(KHO, t) for t in goc]:
            viet(p, 'x')
            self.addCleanup(os.remove, p)
        cur = srv.walk()
        self.assertEqual(sorted(set(cur) - set(truoc)), sorted(os.path.join('Nhan-vien', 'An', t) for t in nv))
        moc = max((e['id'] for e in srv.events), default=0)
        srv.diff(truoc, cur)
        self.assertEqual(sorted(e['name'] for e in srv.events if e['id'] > moc and e['kind'] == 'cookie'), ['credentials.json.bak', 'token.json.bak'])
        srv.stats(cur)
        self.assertEqual(srv.snap['cookie']['count'], dem + 2)

    def test_bo_qua_dung_mau_tam_ban_viec(self):
        """Tạm của Bàn Việc <tên>.<pid>[.<n>].tram (máy nhân viên sập giữa lúc ghi): mục lục, đếm Bảo Mật và Sổ Sách không nhận là tài liệu;
        tên .tram khác mẫu thì vẫn là tệp thường (không rộng hơn mẫu)."""
        from thienkhu.phong import so_sach as ss
        for t in ('Hop dong.docx.4242.tram', 'so quy.xlsx.4242.3.tram', 'mat-khau.txt.17.2.tram',
                  'CLAUDE.md.tram', 'AGENTS.md.tram', 'gemini.md.tram'):    # tên tạm của Bàn Việc bản cũ, chưa có số tiến trình (review M v2 NÊN SỬA 3)
            self.assertTrue(srv.skip_file(t), t)
        for t in ('ghi-chu.tram', 'bao-gia.12a.tram', 'x.4242..tram'):
            self.assertFalse(srv.skip_file(t), t)
        d = tempfile.mkdtemp(prefix='ss-tram-', dir=TMP)
        for t in ('So quy 11.xlsx', 'So quy 11.xlsx.4242.3.tram', 'ghi-chu.tram'):
            viet(os.path.join(d, t), 'x')
        self.assertEqual(sorted(r for r, *_ in ss.liet_ke(d)), ['So quy 11.xlsx', 'ghi-chu.tram'])

    def test_so_hong_nap_lai_tu_bak(self):
        d = tempfile.mkdtemp(prefix='so-mc-', dir=TMP)
        cu = (set(srv.QL['da_hoi']), dict(srv.LL['phieu']), dict(srv.CS['phieu']), srv.DOI_MAY['bat'])

        def tra():
            srv.QL['da_hoi'].clear()
            srv.QL['da_hoi'].update(cu[0])
            srv.LL['phieu'].clear()
            srv.LL['phieu'].update(cu[1])
            srv.CS['phieu'].clear()
            srv.CS['phieu'].update(cu[2])
            srv.DOI_MAY['bat'] = cu[3]
        self.addCleanup(tra)

        def ql_ghi():
            with mc.quan_ly.ql_hoi_lock:
                srv.QL['da_hoi'].add('ma-1')
                srv.ql_ghi_hoi()

        def ll_ghi():
            with mc.lay_lai.ll_lock:
                srv.LL['phieu']['p1'] = time.time()
                srv.ll_luu()

        def dm_ghi():
            mc.doi_may.DOI_MAY['bat'] = True
            gat.ghi_json(srv.DOI_MAY_FILE, {'bat': True}, bak=True, ma_hoa='utf-8')

        ca = [  # (tên đường dẫn trong máy chủ, hàm ghi, xoá trong bộ nhớ, hàm nạp, kiểm sau khi nạp)
            ('QL_FILE', ql_ghi, lambda: srv.QL['da_hoi'].discard('ma-1'), srv.ql_nap, lambda: 'ma-1' in srv.QL['da_hoi']),
            ('LL_FILE', ll_ghi, lambda: srv.LL['phieu'].pop('p1', None), srv.ll_nap, lambda: 'p1' in srv.LL['phieu']),
            ('CS_FILE', lambda: (srv.CS['phieu'].update({'c1': time.time()}), srv.cs_luu()), lambda: srv.CS['phieu'].pop('c1', None), srv.cs_nap,
             lambda: 'c1' in srv.CS['phieu']),
            ('DOI_MAY_FILE', dm_ghi, lambda: srv.DOI_MAY.update(bat=False), srv.doi_may_nap, lambda: srv.DOI_MAY['bat'] is True),
        ]
        for ten, ghi, xoa, nap, dung in ca:
            p = os.path.join(d, ten.lower() + '.json')
            self.addCleanup(dat, ten, getattr(srv, ten))
            dat(ten, p)
            ghi()
            ghi()
            self.assertTrue(os.path.isfile(p + '.bak'), ten)
            with open(p, 'wb') as f:
                f.write(b'{"phieu": {"d')                                       # ghi dở mang tên thật (mất điện trước B22)
            xoa()
            nap()
            self.assertTrue(dung(), ten)
            self.assertEqual(len([t for t in os.listdir(d) if t.startswith(os.path.basename(p) + '.hong-')]), 1, ten)
        self.assertEqual([t for t in os.listdir(d) if t.endswith(('.tam', '.tmp'))], [])


class DoiMayChu(unittest.TestCase):
    """Đội máy chủ: mỗi vai một Bàn Việc chạy trên máy chủ; chết thì mở lại, tắt đội hay xoá vai thì dừng."""

    class Gia:
        def __init__(self):
            self.song, self.ten = True, ''

        def poll(self):
            return None if self.song else 0

        def terminate(self):
            self.song = False

    def setUp(self):
        d = tempfile.mkdtemp(dir=TMP)
        self.cu = (srv.VAI_CHUNG, srv.DOI_MAY_FILE, srv.doi_may_mo, srv.CLAUDE, srv.DOI_FILE, srv.LICH_FILE)
        self.kn_cu = srv.KN_CHUNG
        srv.KN_CHUNG = os.path.join(d, 'kn')
        os.makedirs(os.path.join(srv.KN_CHUNG, 'viet-ro'))
        open(os.path.join(srv.KN_CHUNG, 'viet-ro', 'SKILL.md'), 'w').close()
        srv.VAI_CHUNG, srv.DOI_MAY_FILE, srv.DOI_FILE, srv.LICH_FILE = os.path.join(d, 'vai'), os.path.join(d, 'doi.json'), os.path.join(d, 'doi-hinh.md'), os.path.join(d, 'lich.json')
        srv.CLAUDE = __file__
        self.mo = []
        srv.doi_may_mo = lambda vai, ten: (self.mo.append((vai, ten)) or self.Gia())
        srv.DOI_MAY.update(bat=False, p={})
        with srv.lock:
            self.vai_cu = srv.snap.get('vai')

    def tearDown(self):
        srv.DOI_MAY.update(bat=False, p={})
        srv.KN_CHUNG = self.kn_cu
        srv.VAI_CHUNG, srv.DOI_MAY_FILE, srv.doi_may_mo, srv.CLAUDE, srv.DOI_FILE, srv.LICH_FILE = self.cu
        with srv.lock:
            srv.snap['vai'] = self.vai_cu

    def test_bat_doi_moi_vai_mot_tro_ly(self):
        self.assertIn('error', post('/api/act', {'do': 'doi_may_bat'})[1])                 # chưa có vai thì chưa bật được
        post('/api/act', {'do': 'doi_mau'})
        r = post('/api/act', {'do': 'doi_may_bat'})[1]
        self.assertIn('4 trợ lý', r['msg'])
        self.assertEqual(sorted(self.mo), [('bao-gia', 'claude-1'), ('cong-no', 'claude-2'), ('hop-dong', 'claude-3'), ('thu-ky', 'claude-4')])
        self.assertEqual(srv.snapshot(0)['doi_may'], {'bat': True, 'vai': ['bao-gia', 'cong-no', 'hop-dong', 'thu-ky'], 'nguoi': 'Doi-may-chu', 'thieu': []})
        self.assertEqual(srv.doi_may_tick(), 4)
        self.assertEqual(len(self.mo), 4)                                                   # đang chạy thì không mở thêm
        srv.DOI_MAY['p']['cong-no'].song = False                                            # một trợ lý chết
        srv.doi_may_tick()
        self.assertEqual(self.mo[-1], ('cong-no', 'claude-2'))                              # được mở lại, đúng tên cũ
        shutil.rmtree(os.path.join(srv.VAI_CHUNG, 'thu-ky'))                                # chủ xoá một vai
        tho = srv.DOI_MAY['p']['thu-ky']
        self.assertEqual(srv.doi_may_tick(), 3)
        self.assertFalse(tho.song)
        with open(os.path.join(srv.VAI_CHUNG, 'bao-gia', 'VAI.md'), 'w', encoding='utf-8') as f:   # vai mất dòng kỹ năng: Bàn Việc sẽ không cho vào ca
            f.write('---\nmo-ta: x\nky-nang: \n---\n\nx\n')
        self.assertEqual(srv.doi_may_tick(), 2)
        self.assertEqual(srv.snapshot(0)['doi_may']['thieu'], ['bao-gia'])
        con = list(srv.DOI_MAY['p'].values())
        self.assertIn('đã tắt', post('/api/act', {'do': 'doi_may_tat'})[1]['msg'])
        self.assertTrue(all(not p.song for p in con))
        self.assertEqual(srv.snapshot(0)['doi_may']['vai'], [])
        with open(srv.DOI_MAY_FILE, encoding='utf-8') as f:
            self.assertEqual(json.load(f), {'bat': False})                                  # lựa chọn bật tắt sống qua khởi động lại


class PhieuMoCoi(unittest.TestCase):
    def test_phieu_cua_nguoi_khong_con_thu_muc_tu_het(self):
        with srv.tl_lock:
            srv.TL_CHO['tl-ma-coi'] = {'nguoi': 'Khong-con-ai', 'ten': 'x.txt', 'id': 1}
        srv.tl_tick()
        with srv.tl_lock:
            self.assertNotIn('tl-ma-coi', srv.TL_CHO)


class VongLapNen(unittest.TestCase):
    """Vòng lặp nền: lỗi trùng ghi một lần mỗi giờ, log xoay vòng, vòng văng lỗi được chạy lại, ứng dụng điều phối tắt không ghi traceback."""
    def setUp(self):
        from thienkhu import vong
        self.v = vong
        self.cu = (vong.LOG_TOI_DA, vong.LOG_GIU, vong.CHO_DAU, vong.CHO_TOI_DA, dict(vong.LOI), dict(vong.VONG))
        vong.LOI.clear(); vong.VONG.clear()
        self.d = tempfile.mkdtemp(prefix='vong-', dir=TMP)
        self.log = os.path.join(self.d, 'server.log')

    def tearDown(self):
        v = self.v
        v.LOG_TOI_DA, v.LOG_GIU, v.CHO_DAU, v.CHO_TOI_DA = self.cu[:4]
        v.LOI.clear(); v.LOI.update(self.cu[4]); v.VONG.clear(); v.VONG.update(self.cu[5])

    def _loi(self, t, ten='thu'):
        try:
            {}['khong-co']
        except KeyError:
            return self.v.ghi_loi(self.log, ten, t)

    def test_loi_trung_chi_ghi_mot_lan_moi_gio(self):
        t0 = 1_800_000_000
        self.assertTrue(self._loi(t0))
        for i in range(1, 50):
            self.assertFalse(self._loi(t0 + i * 6))
        self.assertTrue(self._loi(t0 + 3601))
        with open(self.log, encoding='utf-8') as f:
            chu = f.read()
        self.assertEqual(chu.count('KeyError'), 2)
        self.assertIn('[thu] (lặp lại 49 lần từ lần ghi trước)', chu)

    def test_vong_khac_hay_dong_khac_la_loi_khac(self):
        self.assertTrue(self._loi(100, 'a'))
        self.assertTrue(self._loi(100, 'b'))
        self.assertEqual(len(self.v.LOI), 2)

    def test_ten_luong_bo_so_thu_tu(self):
        self.assertEqual(self.v.ten_vong('Thread-12 (process_request_thread)'), 'process_request_thread')
        self.assertEqual(self.v.ten_vong('Thread-3'), 'luong')
        self.assertEqual(self.v.ten_vong('models'), 'models')

    def test_log_xoay_vong_giu_dung_so_file(self):
        self.v.LOG_TOI_DA, self.v.LOG_GIU = 300, 3
        for i in range(30):
            try:
                raise ValueError('loi %d' % i)
            except ValueError:
                self.v.ghi_loi(self.log, 'v%d' % i, 1000 + i)
        tep = sorted(f for f in os.listdir(self.d) if f.startswith('server.log'))
        self.assertEqual(tep, ['server.log', 'server.log.1', 'server.log.2'])
        self.assertTrue(all(os.path.getsize(os.path.join(self.d, f)) < 300 + 2000 for f in tep))

    def test_loi_lien_tuc_len_can_de_y(self):
        t0 = 2_000_000_000
        for i in range(self.v.NGUONG):
            self._loi(t0 + i * 6, 'models')
        w = self.v.can_de_y(t0 + 200)
        self.assertEqual([x['ma'] for x in w], ['vong-models'])
        self.assertEqual(w[0]['muc'], 'thap')
        self.assertIn('KeyError', w[0]['text'])
        self.assertEqual(self.v.can_de_y(t0 + 3 * 3600), [])

    def test_vong_van_loi_thi_chay_lai(self):
        self.v.CHO_DAU, self.v.CHO_TOI_DA = 0.01, 0.02
        self.v.dat_log(self.log)
        lan, xong = [], threading.Event()
        def ham(x):
            lan.append(x)
            if len(lan) < 3:
                raise RuntimeError('hong')
            xong.set()
        self.v.chay('thu-chay-lai', ham, 7)
        self.assertTrue(xong.wait(5))
        self.assertEqual(lan, [7, 7, 7])
        self.assertEqual(self.v.VONG['thu-chay-lai']['chay_lai'], 2)
        self.assertIn('Vòng “thu-chay-lai” của máy chủ bị dừng', self.v.can_de_y()[0]['text'])

    def test_ung_dung_dieu_phoi_tat_khong_phai_traceback(self):
        goc = srv.ao_run
        try:
            srv.ao_run = lambda a, t: (1, '', 'AO daemon is not running (stale run-file) - start it with `ao start`\n')
            with self.assertRaises(srv.AoTat) as e:
                srv.ao_json(['agent', 'ls', '--json'], 5)
            self.assertIn('AO daemon is not running', str(e.exception))
            srv.ao_run = lambda a, t: (0, '', '')
            with self.assertRaises(srv.AoTat):
                srv.ao_json(['session', 'ls'], 5)
            srv.ao_run = lambda a, t: (0, '{"data": []}', '')
            self.assertEqual(srv.ao_json(['session', 'ls'], 5), {'data': []})
        finally:
            srv.ao_run = goc


class CacPhanMayChu(unittest.TestCase):
    """Máy chủ chia thành các phần trong thienkhu/may_chu. Mỗi phần chép tên của nen lúc nạp (from ... nen import *),
    nên không phần nào được gán lại một tên của nen: gán ở một phần thì các phần khác vẫn giữ giá trị cũ."""

    def cay(self, p):
        with open(os.path.join(HERE, 'thienkhu', 'may_chu', p + '.py'), encoding='utf-8') as f:
            return ast.parse(f.read())

    def test_moi_phan_co_loi_dau_va_nap_dung_thu_tu(self):
        self.assertEqual(sorted(f[:-3] for f in os.listdir(os.path.join(HERE, 'thienkhu', 'may_chu')) if f.endswith('.py') and f != '__init__.py'), sorted(mc.PHAN))
        for p in mc.PHAN:
            self.assertTrue(ast.get_docstring(self.cay(p)), p)
            self.assertIn('thienkhu.may_chu.' + p, sys.modules)
        self.assertEqual(mc.PHAN[0], 'nen')

    def test_khong_phan_nao_gan_lai_ten_cua_nen(self):
        nen = {n for n in vars(mc.nen) if not n.startswith('_')}
        for p in mc.PHAN[1:]:
            for x in ast.walk(self.cay(p)):
                if isinstance(x, ast.Global):
                    self.assertFalse(set(x.names) & nen, (p, x.names))
            for n in self.cay(p).body:
                if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
                    self.assertNotIn(n.name, nen, p)
                elif not isinstance(n, (ast.Import, ast.ImportFrom)):
                    ten = {x.id for x in ast.walk(n) if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store)}
                    self.assertFalse(ten & nen, (p, ten & nen))


class CuaMcp(unittest.TestCase):
    """Cửa MCP cho MausBot (cong-cu/mcp-may-chu.py): nói chuyện với máy chủ ở 127.0.0.1, chỉ ba công cụ, việc lớn đi qua quản lý."""

    def chay(self, *tin):
        dau = ('\n'.join(json.dumps(t, ensure_ascii=False) for t in tin) + '\n').encode('utf-8')
        r = subprocess.run([sys.executable, '-I', os.path.join(GOC, 'cong-cu', 'mcp-may-chu.py')], input=dau, capture_output=True, timeout=60,
                           env=dict(os.environ, DAUNAO_PORT=str(PORT)))
        self.assertEqual(r.returncode, 0, r.stderr.decode('utf-8', 'replace'))
        return {x.get('id'): x for x in (json.loads(d) for d in r.stdout.decode('utf-8').splitlines() if d.strip())}

    def goi(self, ma, ten, a=None):
        return {'jsonrpc': '2.0', 'id': ma, 'method': 'tools/call', 'params': {'name': ten, 'arguments': a or {}}}

    def test_ba_cong_cu_va_khuon_kho(self):
        ra = self.chay({'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {'protocolVersion': '2025-06-18', 'capabilities': {}, 'clientInfo': {'name': 'thu', 'version': '0'}}},
                       {'jsonrpc': '2.0', 'method': 'notifications/initialized'},
                       {'jsonrpc': '2.0', 'id': 2, 'method': 'tools/list'},
                       self.goi(3, 'tinh_hinh'),
                       self.goi(4, 'giao_viec_lon', {'muc_tieu': 'ngắn'}),
                       self.goi(5, 'xem_ke_hoach', {'ma': 'kh-khong-co'}),
                       self.goi(6, 'giao_thang_cho_ban', {'ban': 'An'}),
                       {'jsonrpc': '2.0', 'id': 7, 'method': 'resources/list'},
                       {'jsonrpc': '2.0', 'id': 8, 'method': 'ping'})
        self.assertEqual(sorted(ra), [1, 2, 3, 4, 5, 6, 7, 8])                    # thông báo không được trả lời
        self.assertEqual((ra[1]['result']['protocolVersion'], ra[1]['result']['serverInfo']['name']), ('2025-06-18', 'bao-long-may-chu'))
        self.assertEqual([c['name'] for c in ra[2]['result']['tools']], ['tinh_hinh', 'giao_viec_lon', 'xem_ke_hoach'])   # không có công cụ giao thẳng, duyệt máy hay cấp mật khẩu
        th = ra[3]['result']
        self.assertFalse(th['isError'])
        for can in ('Các bàn:', '- An:', '- Binh:', 'Quản lý:'):
            self.assertIn(can, th['content'][0]['text'])
        self.assertTrue(ra[4]['result']['isError'])
        self.assertIn('Viết rõ mục tiêu', ra[4]['result']['content'][0]['text'])     # việc lớn đi qua đúng lệnh của trang
        self.assertTrue(ra[5]['result']['isError'])
        self.assertTrue(ra[6]['result']['isError'])
        self.assertEqual(ra[7]['error']['code'], -32601)
        self.assertEqual(ra[8]['result'], {})

    def test_ke_hoach_bi_bo_thi_mausbot_thay_ly_do(self):
        kh = ke_hoach.moi('Đếm file trong thư mục của An để thử vòng giao việc', datetime.datetime.now())
        kh.update(tt=ke_hoach.BO, quan_ly={'nghia': 'không duyệt, bỏ kế hoạch này', 'ly_do': 'Điều lệ chỉ duyệt việc giấy tờ.', 'luc': time.time()})
        srv.KE_HOACH[kh['id']] = kh
        self.addCleanup(srv.KE_HOACH.pop, kh['id'], None)
        ra = self.chay(self.goi(1, 'xem_ke_hoach', {'ma': kh['id']}), self.goi(2, 'tinh_hinh'))
        self.assertIn('Quản lý quyết gần nhất', ra[1]['result']['content'][0]['text'])
        self.assertIn('không duyệt, bỏ kế hoạch này. Lý do: Điều lệ chỉ duyệt việc giấy tờ.', ra[1]['result']['content'][0]['text'])
        self.assertIn('Lý do quản lý bỏ: Điều lệ chỉ duyệt việc giấy tờ.', ra[2]['result']['content'][0]['text'])

    def test_doi_may_chu_khong_bi_bao_la_may_chua_noi(self):
        spec = importlib.util.spec_from_file_location('cua_mcp_thu', os.path.join(GOC, 'cong-cu', 'mcp-may-chu.py'))
        cua = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cua)
        cua.goi = lambda duong, body=None: {'org': 'Công ty thử', 'now': time.time(), 'doi_may': {'nguoi': 'Doi-may-chu', 'bat': True},
                                           'staff': [{'name': 'Doi-may-chu', 'devices': [], 'agents': [{'name': 'claude-1', 'active': True}]},
                                                     {'name': 'An', 'devices': [{'connected': False}], 'agents': []}]}
        chu, loi = cua.tinh_hinh({})
        self.assertFalse(loi)
        self.assertIn('- Doi-may-chu: đội chạy ngay trên máy chủ, trợ lý đang chạy: claude-1', chu)
        self.assertIn('- An: máy chưa nối', chu)

    def test_may_chu_khong_chay_thi_bao_ro(self):
        s = socket.socket()
        s.bind(('127.0.0.1', 0))
        cong = s.getsockname()[1]
        s.close()
        r = subprocess.run([sys.executable, '-I', os.path.join(GOC, 'cong-cu', 'mcp-may-chu.py')], input=(json.dumps(self.goi(1, 'tinh_hinh')) + '\n').encode('utf-8'),
                           capture_output=True, timeout=60, env=dict(os.environ, DAUNAO_PORT=str(cong)))
        kq = json.loads(r.stdout.decode('utf-8'))['result']
        self.assertTrue(kq['isError'])
        self.assertIn('Máy chủ không trả lời', kq['content'][0]['text'])
