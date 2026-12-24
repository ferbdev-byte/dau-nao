# -*- coding: utf-8 -*-
"""Máy chủ sẵn sàng nhanh (B22, FR-033, SC-002): chạy server.py thật (bản chép mã trong thư mục tạm) trên một kho mẫu cần phục hồi;
/api/ping phải trả lời dưới 120 giây, đo thẳng từ lúc chạy tới lúc nhận trả lời. MayChuThat dùng chung với test_giet_may_chu.

Cách ly (research.md R15): bản chép van-phong/server.py và van-phong/thienkhu đặt ở <kho mẫu>/_DAU-NAO/van-phong như trên Host (tệp máy chủ
sinh cạnh mã nằm trong phạm vi git status của kho mẫu); môi trường con dựng từ đầu (env_gon): chỉ vài biến hệ thống cần để Python chạy,
không kế thừa biến nào khác của máy đang chạy bài (proxy chữ thường, THIENKHU_*, DAUNAO_*, RCLONE_*...); DAUNAO_KHO, DAUNAO_PORT (cổng
trống, không bao giờ 8765), APPDATA, LOCALAPPDATA, USERPROFILE, HOME, TEMP trỏ vào thư mục tạm; THIENKHU_AUTO_UPDATE=0; proxy (cả chữ hoa
lẫn chữ thường) trỏ vào cổng đóng để không lời gọi nào ra ngoài. Tiến trình con luôn bị dừng theo đúng số tiến trình của nó (Popen.kill),
không bao giờ theo tên: máy chủ thật có thể đang chạy trên cùng máy.
Các vòng nền đã đọc lại (không gọi ra ngoài trong bài này): brain chỉ đọc tệp Claude dưới HOME tạm; models chạy AO dưới LOCALAPPDATA tạm (không
có); update tắt (kho mẫu là repo git không có origin: lần fetch chỉ đọc và hỏng); kế toán, ngân hàng không có địa chỉ; Telegram không có
thong-bao.json trong APPDATA tạm; Syncthing không có config.xml trong LOCALAPPDATA tạm; rclone không có cấu hình trong APPDATA tạm, lịch sao
lưu 22 giờ. Chạy riêng: python van-phong/test_server.py test_san_sang"""
import subprocess

from khung import *  # noqa: F401,F403

HAN_SAN_SANG = 120
# biến hệ thống duy nhất được chép sang tiến trình con: Python, socket và tiến trình con trên Windows cần chúng; không biến nào trỏ vào dữ liệu
_HE_THONG = ('SYSTEMROOT', 'SYSTEMDRIVE', 'WINDIR', 'COMSPEC', 'PATHEXT', 'NUMBER_OF_PROCESSORS', 'PROCESSOR_ARCHITECTURE', 'OS', 'LANG', 'LC_ALL')
_CHAN = 'http://127.0.0.1:9'


def env_gon(nha, **them):
    """Môi trường con dựng từ đầu cho một máy chủ chạy trong thư mục tạm nha: biến hệ thống tối thiểu, PATH chỉ thư mục hệ thống và thư mục
    của Python đang chạy, mọi thư mục người dùng và tạm trỏ vào nha, proxy chữ hoa lẫn chữ thường trỏ vào cổng đóng; them ghi đè cuối."""
    e = {k: os.environ[k] for k in os.environ if k.upper() in _HE_THONG}
    duong = [os.path.dirname(sys.executable)]
    if os.name == 'nt':
        goc = os.environ.get('SYSTEMROOT', r'C:\Windows')
        duong += [os.path.join(goc, 'System32'), goc]
    else:
        duong += ['/usr/bin', '/bin']
    tam = os.path.join(nha, 'Temp')
    for d in ('AppData/Roaming', 'AppData/Local', 'Home', 'Temp'):
        os.makedirs(os.path.join(nha, *d.split('/')), exist_ok=True)
    e.update(PATH=os.pathsep.join(duong), APPDATA=os.path.join(nha, 'AppData', 'Roaming'), LOCALAPPDATA=os.path.join(nha, 'AppData', 'Local'),
             USERPROFILE=os.path.join(nha, 'Home'), HOME=os.path.join(nha, 'Home'), TEMP=tam, TMP=tam, TMPDIR=tam,
             HTTP_PROXY=_CHAN, HTTPS_PROXY=_CHAN, ALL_PROXY=_CHAN, http_proxy=_CHAN, https_proxy=_CHAN, all_proxy=_CHAN,
             NO_PROXY='127.0.0.1,localhost', no_proxy='127.0.0.1,localhost', PYTHONDONTWRITEBYTECODE='1', PYTHONIOENCODING='utf-8')
    e.update(them)
    return e


_GIT = shutil.which('git') or 'git'                # lấy đường dẫn một lần từ PATH của máy; môi trường của lệnh git thì dựng từ đầu
_NHA_GIT = os.path.join(TMP, 'nha-git')            # HOME và thư mục hook rỗng của git trong bài
_KHONG_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # máy khách của bài gọi thẳng 127.0.0.1, không theo proxy nào


def git_mau(cwd, *a):
    """git của bài (không phải của máy chủ), cách ly khỏi máy chạy bài (Codex 2b mục 1): môi trường env_gon (không biến GIT_* nào của máy:
    GIT_DIR, GIT_WORK_TREE, GIT_INDEX_FILE... không lái được sang repo khác), không đọc cấu hình hệ thống hay của người dùng, hook trỏ vào
    thư mục rỗng, không tìm repo ở trên thư mục cha của cwd; tên người ghi giả, không đổi xuống dòng."""
    rong = os.path.join(_NHA_GIT, 'hook-rong')
    os.makedirs(rong, exist_ok=True)
    e = env_gon(_NHA_GIT, GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT='0',
                GIT_CEILING_DIRECTORIES=os.path.dirname(os.path.abspath(cwd)))
    return subprocess.run([_GIT, '-c', 'core.hooksPath=' + rong, '-c', 'core.fsmonitor=false', '-c', 'user.name=kiem-thu',
                           '-c', 'user.email=kiem-thu@example.invalid', '-c', 'core.autocrlf=false', *a],
                          cwd=cwd, env=e, capture_output=True, text=True, encoding='utf-8', errors='replace')


def _cung_cho(a, b):
    return os.path.normcase(os.path.realpath(a)) == os.path.normcase(os.path.realpath(b))


class MayChuThat:
    """Một kho mẫu trong thư mục tạm, bản chép mã máy chủ ở <kho>/_DAU-NAO/van-phong; bat() chạy server.py, giet() dừng đúng tiến trình đó."""

    def __init__(self, goc=None):
        self.goc = goc or tempfile.mkdtemp(prefix='may-chu-that-', dir=TMP)
        self.kho = os.path.join(self.goc, 'Kho')
        self.dn = os.path.join(self.kho, '_DAU-NAO')
        self.nk = os.path.join(self.dn, 'Nhat-ky')
        self.tam = os.path.join(self.dn, '.dang-ghi')
        self.ma = os.path.join(self.dn, 'van-phong')            # như Host: mã nằm trong repo _DAU-NAO, cạnh Nhat-ky và .dang-ghi
        shutil.copytree(os.path.join(HERE, 'thienkhu'), os.path.join(self.ma, 'thienkhu'), ignore=shutil.ignore_patterns('__pycache__'))
        shutil.copy2(os.path.join(HERE, 'server.py'), self.ma)
        for d in ('Nhan-vien/An', 'Chung/Claude', 'Luu-tru', '_DAU-NAO/Nhat-ky', '_DAU-NAO/Bao-cao'):
            os.makedirs(os.path.join(self.kho, *d.split('/')), exist_ok=True)
        self.nha = os.path.join(self.goc, 'nha')
        self.con = None
        self.luc_bat = None

    def lam_repo(self):
        """_DAU-NAO của kho mẫu thành repo git như trên Host (mã đã commit, .gitignore của repo); git hỏng ở bước nào thì bài hỏng.
        init không dùng thư mục mẫu (không hook mẫu); gốc repo được kiểm trước khi add, commit."""
        shutil.copy2(os.path.join(GOC, '.gitignore'), self.dn)
        for a in (('init', '-q', '--template='), ('add', '-A'), ('commit', '-q', '-m', 'mau')):
            if a[0] != 'init':
                self.kiem_goc()
            r = git_mau(self.dn, *a)
            if r.returncode != 0:
                raise AssertionError('git %s hỏng trong kho mẫu: %s' % (a[0], r.stderr[-500:]))

    def kiem_goc(self):
        """git trong _DAU-NAO của kho mẫu phải thấy đúng repo mẫu (gốc cây làm việc và thư mục .git); không thì bài hỏng trước khi ghi."""
        r = git_mau(self.dn, 'rev-parse', '--show-toplevel', '--absolute-git-dir')
        d = r.stdout.splitlines()
        if r.returncode != 0 or len(d) != 2 or not _cung_cho(d[0], self.dn) or not _cung_cho(d[1], os.path.join(self.dn, '.git')):
            raise AssertionError('git không trỏ đúng repo mẫu %s: %s %s' % (self.dn, d, r.stderr[-300:]))

    def cay_ban(self):
        """Các dòng git status của kho mẫu (rỗng là sạch); git status hỏng hay không trỏ đúng repo mẫu thì bài hỏng."""
        self.kiem_goc()
        r = git_mau(self.dn, 'status', '--porcelain', '--untracked-files=all')
        if r.returncode != 0:
            raise AssertionError('git status hỏng trong kho mẫu: %s' % r.stderr[-500:])
        return r.stdout.strip()

    def env(self):
        s = socket.socket()
        s.bind(('127.0.0.1', 0))
        self.cong = s.getsockname()[1]
        s.close()
        assert self.cong != 8765
        nha = self.nha
        return env_gon(nha, DAUNAO_KHO=self.kho, DAUNAO_PORT=str(self.cong), THIENKHU_AUTO_UPDATE='0',
                       RCLONE_CONFIG=os.path.join(nha, 'khong-co-rclone.conf'), THIENKHU_RCLONE_LOG=os.path.join(nha, 'rclone.log'),
                       GIT_CEILING_DIRECTORIES=self.goc)   # git của máy chủ không bao giờ tìm repo ở ngoài thư mục mẫu

    def bat(self):
        """Chạy server.py của bản chép; trả về time.monotonic() lúc bắt đầu; self.luc_bat là giờ đồng hồ (time.time()) ngay trước lúc chạy."""
        self.loi = open(os.path.join(self.goc, 'may-chu.err'), 'ab')
        e = self.env()
        self.luc_bat = time.time()
        t = time.monotonic()
        self.con = subprocess.Popen([sys.executable, os.path.join(self.ma, 'server.py')], env=e, cwd=self.goc,
                                    stdout=subprocess.DEVNULL, stderr=self.loi)
        return t

    def ping(self, timeout=1):
        with _KHONG_PROXY.open('http://127.0.0.1:%d/api/ping' % self.cong, timeout=timeout) as r:
            return json.loads(r.read())

    def cho_ping(self, han):
        het = time.monotonic() + han
        while time.monotonic() < het:
            if self.con.poll() is not None:
                raise AssertionError('server.py thoát với mã %s' % self.con.returncode)
            try:
                return self.ping()
            except OSError:
                time.sleep(0.05)
        return None

    def giet(self):
        """Dừng đúng tiến trình con (TerminateProcess trên Windows: như sập), chờ nó thoát hẳn."""
        if self.con is not None:
            if self.con.poll() is None:
                self.con.kill()
            self.con.wait(30)
            self.con = None
        if getattr(self, 'loi', None):
            self.loi.close()
            self.loi = None


class SanSangMayChuThat(unittest.TestCase):
    def test_moi_truong_con_khong_ke_thua_may_dang_chay(self):
        """Biến lạ, proxy chữ thường và biến THIENKHU_* của máy chạy bài không sang tiến trình con (review Codex gói 2 mục 4)."""
        m = MayChuThat()
        cu = {k: os.environ.get(k) for k in ('http_proxy', 'https_proxy', 'THIENKHU_SEPAY_API', 'BIEN_LA_CUA_MAY')}
        os.environ.update(http_proxy='http://proxy-that.invalid:1', https_proxy='http://proxy-that.invalid:1',
                          THIENKHU_SEPAY_API='https://ngan-hang.invalid', BIEN_LA_CUA_MAY='x')
        try:
            e = m.env()
        finally:
            for k, v in cu.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
        # chỉ in tên biến, không bao giờ in giá trị: môi trường của máy chạy bài có thể chứa mã phiên, khoá
        self.assertFalse('BIEN_LA_CUA_MAY' in e, 'BIEN_LA_CUA_MAY sang tiến trình con')
        self.assertFalse('THIENKHU_SEPAY_API' in e, 'THIENKHU_SEPAY_API sang tiến trình con')
        for k in ('http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY'):
            self.assertTrue(e.get(k) == _CHAN, '%s không trỏ vào cổng đóng' % k)
        dat = ('PATH', 'APPDATA', 'LOCALAPPDATA', 'USERPROFILE', 'HOME', 'TEMP', 'TMP', 'TMPDIR', 'HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY',
               'http_proxy', 'https_proxy', 'all_proxy', 'NO_PROXY', 'no_proxy', 'PYTHONDONTWRITEBYTECODE', 'PYTHONIOENCODING', 'DAUNAO_KHO',
               'DAUNAO_PORT', 'THIENKHU_AUTO_UPDATE', 'RCLONE_CONFIG', 'THIENKHU_RCLONE_LOG', 'GIT_CEILING_DIRECTORIES')
        self.assertEqual(sorted(k for k in e if k.upper() not in _HE_THONG and k not in dat), [], 'biến ngoài danh sách được phép')
        for k in ('APPDATA', 'LOCALAPPDATA', 'USERPROFILE', 'HOME', 'TEMP', 'DAUNAO_KHO'):
            self.assertTrue(os.path.abspath(e[k]).startswith(os.path.abspath(m.goc) + os.sep), '%s ngoài thư mục tạm' % k)

    def test_git_cua_bai_khong_theo_moi_truong_may(self):
        """Biến GIT_DIR/GIT_WORK_TREE/GIT_INDEX_FILE và cấu hình hook của máy chạy bài không lái được git của bài sang repo khác hay chạy hook;
        _DAU-NAO chưa là repo thì kiem_goc hỏng trước khi ghi (Codex 2b mục 1)."""
        d = tempfile.mkdtemp(dir=TMP)
        khac, hook, dau = os.path.join(d, 'repo-khac'), os.path.join(d, 'hook'), os.path.join(d, 'hook-da-chay')
        os.makedirs(khac)
        os.makedirs(hook)
        p = os.path.join(hook, 'pre-commit')
        with open(p, 'w', newline='\n') as f:
            f.write('#!/bin/sh\necho x > "%s"\n' % dau.replace('\\', '/'))
        os.chmod(p, 0o755)
        cau_hinh = os.path.join(d, 'gitconfig')
        with open(cau_hinh, 'w', newline='\n') as f:
            f.write('[core]\n\thooksPath = %s\n' % hook.replace('\\', '/'))
        for bien in ({'GIT_DIR': os.path.join(khac, '.git'), 'GIT_WORK_TREE': khac, 'GIT_INDEX_FILE': os.path.join(khac, 'chi-muc')},
                     {'GIT_CONFIG_GLOBAL': cau_hinh}):
            m = MayChuThat()
            cu = {k: os.environ.get(k) for k in bien}
            os.environ.update(bien)
            try:
                m.lam_repo()
                ban = m.cay_ban()
            finally:
                for k, v in cu.items():
                    if v is None:
                        os.environ.pop(k, None)
                    else:
                        os.environ[k] = v
            self.assertEqual(ban, '', sorted(bien))
            self.assertEqual(os.listdir(khac), [], 'git của bài ghi vào repo khác (%s)' % sorted(bien))
            self.assertFalse(os.path.exists(dau), 'hook của máy chạy trong git của bài')
            self.assertTrue(os.path.isdir(os.path.join(m.dn, '.git')))
        with self.assertRaises(AssertionError):
            MayChuThat().cay_ban()                                                                # chưa lam_repo: không có repo mẫu

    def test_may_khach_goi_thang_127_khong_qua_proxy(self):
        """Proxy trong môi trường của tiến trình mẹ (chạy bài) không chen vào lời hỏi /api/ping của bài (Codex 2b mục 1)."""
        class Tra(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                b = b'{"app": "thu"}'
                self.send_response(200)
                self.send_header('Content-Length', str(len(b)))
                self.end_headers()
                self.wfile.write(b)

            def log_message(self, *a):
                pass
        sv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Tra)
        threading.Thread(target=sv.serve_forever, daemon=True).start()
        self.addCleanup(sv.server_close)
        self.addCleanup(sv.shutdown)
        m = MayChuThat.__new__(MayChuThat)                                                        # chỉ cần cổng, không chép mã
        m.cong = sv.server_address[1]
        bien = {'HTTP_PROXY': _CHAN, 'http_proxy': _CHAN, 'NO_PROXY': '', 'no_proxy': ''}
        cu = {k: os.environ.get(k) for k in bien}
        os.environ.update(bien)
        try:
            r = m.ping(timeout=5)
        finally:
            for k, v in cu.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
        self.assertEqual(r, {'app': 'thu'})

    def test_ping_duoi_120_giay_khi_can_phuc_hoi(self):
        m = MayChuThat()
        self.addCleanup(m.giet)
        viet(os.path.join(m.nk, 'may-chu.dau'), '{"v": 1, "trang": "dang-chay", "pid": 1, "luc_bat": 1, "nhip": 1}')   # lần trước sập
        tot = json.dumps({'v': 1, 'ds': [{'id': 'k%d' % i, 'ban': 'An', 'chu': 'Báo giá ghi rõ đơn vị %d' % i} for i in range(20000)]},
                         ensure_ascii=False, indent=1).encode('utf-8')
        with open(os.path.join(m.nk, 'kinh-nghiem.json.bak'), 'wb') as f:
            f.write(tot)
        with open(os.path.join(m.nk, 'kinh-nghiem.json'), 'wb') as f:
            f.write(tot[:len(tot) // 2])                                                          # sổ lớn ghi dở
        os.makedirs(m.tam)
        viet(os.path.join(m.tam, 'lich.json.70000001.1.dang-ghi.tmp'), '[')
        m.lam_repo()
        t = m.bat()
        r = m.cho_ping(HAN_SAN_SANG)
        giay = time.monotonic() - t
        print('\n  sẵn sàng: /api/ping trả lời sau %.2f giây (phuc_hoi=%s)' % (giay, r and r.get('phuc_hoi')), file=sys.stderr)
        self.assertIsNotNone(r, 'quá %d giây không trả lời' % HAN_SAN_SANG)
        self.assertLess(giay, HAN_SAN_SANG, 'trả lời sau hạn: %.1f giây' % giay)   # lần hỏi cuối bắt đầu trước hạn vẫn có thể xong sau hạn
        self.assertEqual(r['app'], 'thien-khu')
        with open(os.path.join(m.nk, 'kinh-nghiem.json'), 'rb') as f:
            self.assertEqual(f.read(), tot)                                                       # đã lấy lại trước khi trả lời
        het = time.monotonic() + 30
        while not os.path.exists(os.path.join(m.nk, 'phuc-hoi.json')) and time.monotonic() < het:
            time.sleep(0.05)
        with open(os.path.join(m.nk, 'phuc-hoi.json'), encoding='utf-8') as f:
            kq = json.load(f)
        self.assertEqual(kq['truoc'], 'khong-sach')
        self.assertIsInstance(kq['giay_san_sang'], float)
        self.assertFalse(os.path.exists(os.path.join(m.tam, 'lich.json.70000001.1.dang-ghi.tmp')))
        self.assertEqual(m.cay_ban(), '', 'sau phục hồi, cây làm việc của kho mẫu không sạch')
