# -*- coding: utf-8 -*-
"""Máy chủ sẵn sàng nhanh (B22, FR-033, SC-002): chạy server.py thật (bản chép mã trong thư mục tạm) trên một kho mẫu cần phục hồi;
/api/ping phải trả lời dưới 120 giây. MayChuThat dùng chung với test_giet_may_chu.

Cách ly (research.md R15): bản chép van-phong/server.py và van-phong/thienkhu trong thư mục tạm; DAUNAO_KHO, DAUNAO_PORT (cổng trống, không
bao giờ 8765), APPDATA, LOCALAPPDATA, USERPROFILE, HOME trỏ vào thư mục tạm; THIENKHU_AUTO_UPDATE=0; mọi biến THIENKHU_*, DAUNAO_*, RCLONE_*
của máy đang chạy bài bị bỏ; HTTP(S)_PROXY trỏ vào cổng đóng để không lời gọi nào ra ngoài. Tiến trình con luôn bị dừng theo đúng số tiến
trình của nó (Popen.kill), không bao giờ theo tên: máy chủ thật có thể đang chạy trên cùng máy.
Các vòng nền đã đọc lại (không gọi ra ngoài trong bài này): brain chỉ đọc tệp Claude dưới HOME tạm; models chạy AO dưới LOCALAPPDATA tạm (không
có); update tắt và bản chép không có .git; kế toán, ngân hàng không có địa chỉ; Telegram không có thong-bao.json trong APPDATA tạm; Syncthing
không có config.xml trong LOCALAPPDATA tạm; rclone không có cấu hình trong APPDATA tạm, lịch sao lưu 22 giờ.
Chạy riêng: python van-phong/test_server.py test_san_sang"""
import subprocess

from khung import *  # noqa: F401,F403

HAN_SAN_SANG = 120


class MayChuThat:
    """Một bản chép mã máy chủ và một kho mẫu trong thư mục tạm; bat() chạy server.py, giet() dừng đúng tiến trình đó."""

    def __init__(self, goc=None):
        self.goc = goc or tempfile.mkdtemp(prefix='may-chu-that-', dir=TMP)
        self.ma = os.path.join(self.goc, 'van-phong')
        shutil.copytree(os.path.join(HERE, 'thienkhu'), os.path.join(self.ma, 'thienkhu'), ignore=shutil.ignore_patterns('__pycache__'))
        shutil.copy2(os.path.join(HERE, 'server.py'), self.ma)
        self.kho = os.path.join(self.goc, 'Kho')
        self.dn = os.path.join(self.kho, '_DAU-NAO')
        self.nk = os.path.join(self.dn, 'Nhat-ky')
        self.tam = os.path.join(self.dn, '.dang-ghi')
        for d in ('Nhan-vien/An', 'Chung/Claude', 'Luu-tru', '_DAU-NAO/Nhat-ky', '_DAU-NAO/Bao-cao'):
            os.makedirs(os.path.join(self.kho, *d.split('/')), exist_ok=True)
        self.nha = os.path.join(self.goc, 'nha')
        for d in ('AppData/Roaming', 'AppData/Local', 'Home'):
            os.makedirs(os.path.join(self.nha, *d.split('/')), exist_ok=True)
        self.con = None

    def env(self):
        e = {k: v for k, v in os.environ.items() if not k.upper().startswith(('THIENKHU_', 'DAUNAO_', 'RCLONE_', 'KIEM_GIAO_DIEN'))}
        s = socket.socket()
        s.bind(('127.0.0.1', 0))
        self.cong = s.getsockname()[1]
        s.close()
        assert self.cong != 8765
        nha = self.nha
        e.update(DAUNAO_KHO=self.kho, DAUNAO_PORT=str(self.cong), APPDATA=os.path.join(nha, 'AppData', 'Roaming'),
                 LOCALAPPDATA=os.path.join(nha, 'AppData', 'Local'), USERPROFILE=os.path.join(nha, 'Home'), HOME=os.path.join(nha, 'Home'),
                 THIENKHU_AUTO_UPDATE='0', RCLONE_CONFIG=os.path.join(nha, 'khong-co-rclone.conf'),
                 THIENKHU_RCLONE_LOG=os.path.join(nha, 'rclone.log'),
                 HTTP_PROXY='http://127.0.0.1:9', HTTPS_PROXY='http://127.0.0.1:9', NO_PROXY='127.0.0.1,localhost', PYTHONDONTWRITEBYTECODE='1')
        return e

    def bat(self):
        """Chạy server.py của bản chép; trả về time.monotonic() lúc bắt đầu."""
        self.loi = open(os.path.join(self.goc, 'may-chu.err'), 'ab')
        t = time.monotonic()
        self.con = subprocess.Popen([sys.executable, os.path.join(self.ma, 'server.py')], env=self.env(), cwd=self.goc,
                                    stdout=subprocess.DEVNULL, stderr=self.loi)
        return t

    def ping(self, timeout=1):
        with urllib.request.urlopen('http://127.0.0.1:%d/api/ping' % self.cong, timeout=timeout) as r:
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
        viet(os.path.join(m.tam, 'lich.json.4242.1.dang-ghi.tmp'), '[')
        t = m.bat()
        r = m.cho_ping(HAN_SAN_SANG)
        giay = time.monotonic() - t
        print('\n  sẵn sàng: /api/ping trả lời sau %.2f giây (phuc_hoi=%s)' % (giay, r and r.get('phuc_hoi')), file=sys.stderr)
        self.assertIsNotNone(r, 'quá %d giây không trả lời' % HAN_SAN_SANG)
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
        self.assertFalse(os.path.exists(os.path.join(m.tam, 'lich.json.4242.1.dang-ghi.tmp')))
