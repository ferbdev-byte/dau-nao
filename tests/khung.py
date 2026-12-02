# -*- coding: utf-8 -*-
"""Khung chung của mọi kiểm thử: một kho tạm, một máy chủ tạm ở cổng khác, các mô-đun của máy chủ và của Bàn Việc đã nạp sẵn.

Không đụng tới kho thật hay máy chủ đang chạy. Mỗi file test_*.py lấy mọi thứ ở đây bằng `from khung import *`.
srv là cửa vào máy chủ như khi nó còn là một file: đọc srv.X lấy X ở phần đang giữ nó trong thienkhu/may_chu, gán srv.X = ... thì thay
X ở mọi phần đang có nó (dat). Muốn chạm thẳng một phần thì dùng mc.<phần>.
Chạy mọi kiểm thử: python van-phong/test_server.py. Kho tạm và máy chủ tạm được dọn khi chạy xong.
"""
import ast, atexit, contextlib, datetime, hashlib, http.server, importlib.util, io, json, os, shutil, socket, sys, tempfile, threading, time, unittest, urllib.error, urllib.request, zipfile  # noqa: F401,E401
import webbrowser  # noqa: E402
# kiểm thử không bao giờ được bật cửa sổ thật (Explorer, trình duyệt) trên máy đang chạy bộ kiểm: máy host chạy nó mỗi lần tự cập nhật
if hasattr(os, 'startfile'):
    os.startfile = lambda *a, **k: None
webbrowser.open = webbrowser.open_new = webbrowser.open_new_tab = lambda *a, **k: True

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # gốc repo
HERE = os.path.join(GOC, 'van-phong')                               # mã của máy chủ
if HERE not in sys.path:
    sys.path.insert(0, HERE)
TMP = tempfile.mkdtemp(prefix='thienkhu-test-')
KHO = os.path.join(TMP, 'Kho')
for d in ('Nhan-vien/An', 'Nhan-vien/Binh', 'Chung/Ke-toan', '_DAU-NAO/Bao-cao'):
    os.makedirs(os.path.join(KHO, d))
with open(os.path.join(KHO, 'Nhan-vien', 'An', 'Hop dong 01.docx'), 'w') as f:
    f.write('x' * 2000)
with open(os.path.join(KHO, 'Nhan-vien', 'An', 'Mật khẩu ngân hàng.txt'), 'w', encoding='utf-8') as f:
    f.write('bi mat')
_s = socket.socket(); _s.bind(('127.0.0.1', 0)); PORT = _s.getsockname()[1]; _s.close()  # noqa: E702
os.environ.update(DAUNAO_KHO=KHO, DAUNAO_PORT=str(PORT), APPDATA=TMP, LOCALAPPDATA=TMP)   # LOCALAPPDATA: máy chủ thử không thấy Syncthing thật của máy host
spec = importlib.util.spec_from_file_location('server', os.path.join(HERE, 'server.py'))
_server = importlib.util.module_from_spec(spec); spec.loader.exec_module(_server)  # noqa: E702
from thienkhu import may_chu as mc  # noqa: E402  (các phần của máy chủ)
FIND_RCLONE_THAT = mc.sao_luu.find_rclone   # hàm thật cho test_tim_rclone; máy chủ thử không bao giờ thấy rclone thật trên PATH của máy host
mc.sao_luu.find_rclone = lambda: None
mc.nen.LOG = os.path.join(TMP, 'server.log')   # lỗi giả của bộ kiểm vào nhật ký thử, không vào van-phong/server.log của thư mục mã


def trong_luot_cap_nhat(env=None):
    """Đúng khi bộ kiểm thử đang chạy làm bước kiểm của lượt máy host tự cập nhật: cap_nhat.py (bản nào cũng vậy, kể cả bản cũ đang chạy
    kiểm bản mới) đặt cả THIENKHU_AUTO_UPDATE=0 lẫn KIEM_GIAO_DIEN=0; CI chỉ đặt THIENKHU_AUTO_UPDATE. Trong lượt đó các bài rclone thật bỏ qua
    để bước kiểm vừa hạn của bản đang chạy; chúng vẫn chạy khi gọi riêng: python van-phong/test_server.py test_sao_luu_that."""
    e = os.environ if env is None else env
    return e.get('THIENKHU_AUTO_UPDATE') == '0' and e.get('KIEM_GIAO_DIEN') == '0'


LY_DO_CAP_NHAT = 'lượt tự cập nhật trên máy host: bài rclone thật chạy riêng (test_sao_luu_that)'


@contextlib.contextmanager
def kieu_windows():
    """Dùng làm decorator hay with cho bài dựa vào cách Windows đối xử với tệp chỉ đọc. Trên Windows không giả lập gì: bài chạy với hệ thật
    (máy chủ chỉ chạy Windows). Hệ khác (CI Ubuntu) giả lập đúng ba điều đó: xoá tệp chỉ đọc (os.remove, os.unlink) và thay vào đích chỉ đọc
    (os.replace) ném PermissionError; chmod chỉ bật tắt quyền ghi của tệp như cờ chỉ đọc, thư mục giữ nguyên quyền ghi và quyền vào."""
    if os.name == 'nt':
        yield
        return
    import stat
    from unittest import mock
    lstat, stat_, unlink, replace, chmod = os.lstat, os.stat, os.unlink, os.replace, os.chmod

    def chi_doc(p, dir_fd=None):
        try:
            m = lstat(p, dir_fd=dir_fd).st_mode
        except OSError:
            return False
        return not stat.S_ISDIR(m) and not m & stat.S_IWRITE

    def xoa(p, *, dir_fd=None):
        if chi_doc(p, dir_fd):
            raise PermissionError(13, 'tệp chỉ đọc (giả lập Windows)', p)
        unlink(p, dir_fd=dir_fd)

    def thay(a, b, *, src_dir_fd=None, dst_dir_fd=None):
        if chi_doc(b, dst_dir_fd):
            raise PermissionError(13, 'đích chỉ đọc (giả lập Windows)', b)
        replace(a, b, src_dir_fd=src_dir_fd, dst_dir_fd=dst_dir_fd)

    def doi_co(p, mode, **k):
        m = stat_(p, **k).st_mode
        ghi = mode & stat.S_IWRITE or stat.S_ISDIR(m)       # cờ chỉ đọc của thư mục Windows không chặn tạo hay xoá tệp bên trong
        chmod(p, stat.S_IMODE(m) | stat.S_IWRITE if ghi else stat.S_IMODE(m) & ~0o222, **k)
    with mock.patch('os.remove', xoa), mock.patch('os.unlink', xoa), mock.patch('os.replace', thay), mock.patch('os.chmod', doi_co):
        yield


def dat(ten, gia_tri):
    """Thay một tên của máy chủ trong lúc kiểm thử, ở mọi phần đang giữ tên đó: phần đặt ra nó, và các phần chép tên của nen lúc nạp."""
    co = [m for m in (sys.modules['thienkhu.may_chu.' + p] for p in mc.PHAN) if ten in vars(m)]
    if not co:
        raise AttributeError('máy chủ không có tên %s' % ten)
    for m in co:
        setattr(m, ten, gia_tri)


class _CuaVao:
    """srv của kiểm thử, như khi máy chủ còn là một file: đọc srv.X lấy X ở phần đang giữ nó; gán srv.X = ... thì thay ở mọi phần (dat)."""

    def __getattr__(self, ten):
        return getattr(_server, ten)

    def __setattr__(self, ten, gia_tri):
        dat(ten, gia_tri)


srv = _CuaVao()
from thienkhu import hop_thu, ke_hoach, ke_toan, kinh_nghiem, ky_nang, lay_lai, mien, ngan_hang, phong, quan_ly, so_quy, tai_khoan, tai_lieu  # noqa: E402,F401
from thienkhu import ocr as _ocr  # noqa: E402
_ocr.co = lambda: False      # kiểm thử không nạp mô hình OCR thật, kể cả trên máy đã cài; kiểm thử nào cần thì tự thay
srv.SO_TAY, srv.TIEN_LE = os.path.join(TMP, 'SO-TAY.md'), os.path.join(TMP, 'tien-le.jsonl')   # sổ tay và tiền lệ thử nằm ngoài kho thử
srv.QL_FILE, srv.HOC_FILE = os.path.join(TMP, 'quan-ly-hoi-chu.json'), os.path.join(TMP, 'hoc-tung-ban.json')   # sổ việc đã chuyển lên chủ, mốc tự học của từng bàn
srv.DL_FILE, srv.BT_FILE = os.path.join(TMP, 'dieu-le-de-xuat.json'), os.path.join(TMP, 'bao-thieu.json')   # điều lệ soạn sẵn chờ chủ duyệt, sổ báo thiếu
srv.LL_FILE, srv.CS_FILE = os.path.join(TMP, 'lay-lai.json'), os.path.join(TMP, 'drive-chia-se.json')   # sổ file đã xoá của các bàn nằm ngoài kho thử: nhật ký thử chỉ có sự kiện
from thienkhu.phong.ke_toan import KeToan as PhongKeToan  # noqa: E402,F401
from thienkhu.phong.tay_may import TayMay as PhongTayMay  # noqa: E402,F401
from thienkhu.phong.marketing import Marketing as PhongMarketing  # noqa: E402,F401
from thienkhu.phong.tin_nhan import TinNhan as PhongTinNhan  # noqa: E402,F401
sys.path.insert(0, os.path.join(GOC, 'tram'))   # trước khi nạp tram.py: nó nạp mô-đun cạnh nó (ghi_an_toan), như khi chạy thật
_spec = importlib.util.spec_from_file_location('tram', os.path.join(GOC, 'tram', 'tram.py'))
tram = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(tram)  # noqa: E702  (trạm chạy trên máy nhân viên)
sys.modules['tram'] = tram
import khoa, giao_dien  # noqa: E402,E401,F401  (khoá và máy chủ giao diện của Bàn Việc)
import ke_toan as so_sach_bv  # noqa: E402,F401  (thư mục sổ sách kế toán trên Bàn Việc; ke_toan ở trên là mô-đun nối hệ thống kế toán ngoài của máy chủ)
from thienkhu.phong.so_sach import SoSach as PhongSoSach  # noqa: E402,F401
from thienkhu.phong.ngan_hang import NganHang as PhongNganHang  # noqa: E402,F401
from thienkhu.phong import drive as phong_drive  # noqa: E402,F401
import gop_y as gy_bv  # noqa: E402,F401  (góp ý trên Bàn Việc)
import drive_ban  # noqa: E402,F401  (Google Drive của người dùng trên Bàn Việc)
import giu_tam  # noqa: E402,F401
import ngoai  # noqa: E402,F401  (file nằm ngoài thư mục làm việc)
import hop_gui  # noqa: E402,F401  (thư mục Gửi lên máy chủ)
import thu_muc_chung  # noqa: E402,F401  (thư mục được chia sẻ trên Bàn Việc)  (giữ tạm file trên máy nhân viên)
import lay_lai as ll_bv  # noqa: E402,F401  (file đã xoá trên Bàn Việc; lay_lai ở trên là quy tắc của máy chủ)
from thienkhu import gop_y  # noqa: E402,F401
import ngan_hang as nh_bv  # noqa: E402,F401  (tiền ngân hàng chờ giải trình trên Bàn Việc; ngan_hang ở trên là mô-đun của máy chủ)
tai_khoan.VONG = 100000   # kiểm thử băm ít vòng cho nhanh; bản thật dùng 600.000 vòng
srv.AO = os.path.join(TMP, 'khong-co-ao.exe')  # không bao giờ gọi Agent Orchestrator thật
srv.KN_BAT = False     # sổ kinh nghiệm tắt trong các kiểm thử khác, để lời giao việc của chúng không đổi; lớp KinhNghiem tự bật
srv.BEAT = os.path.join(TMP, 'canh-gac.beat')
srv.TIN_HIEU_SONG = os.path.join(TMP, 'tin-hieu-song.json')   # tình trạng tín hiệu sống thử nằm trong thư mục tạm, không đọc tệp thật trong van-phong
srv.backup_targets = lambda: (None, False, None)  # không bao giờ chạy sao lưu thật trong lúc kiểm thử
mc.sao_luu.THU_KHO.nhat_ky = os.path.join(TMP, 'rclone', 'backup.log')            # nhật ký và dấu lượt đang chạy của kiểm thử nằm trong thư mục tạm,
mc.sao_luu.THU_KHO.tep_chay = os.path.join(TMP, 'rclone', 'sao-luu.dang-chay')     # không đụng tới lượt sao lưu thật đang chạy trên máy host
srv.notify_cfg = lambda: None  # không bao giờ gửi tin thật
cur = srv.walk(); srv.stats(cur); srv.last_cur.update(cur)  # noqa: E702
httpd = srv.S(('127.0.0.1', PORT), srv.H)
threading.Thread(target=httpd.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:%d' % PORT
CA_CHOT_THAT = srv.ca_chot
srv.ca_chot = lambda now=None: None      # kiểm thử chạy giờ nào cũng như nhau: mặc định không ở trong ca chốt ngày (sau 19 giờ máy làm tám file một lượt)


PHIEN = {}     # Cookie phiên quản trị post() gửi kèm khi kiểm thử đã đăng nhập (dang_nhap_quan_tri)


def dang_nhap_quan_tri(tc, mk='Thép vụn 2026 quản trị'):
    """Đặt mật khẩu trang điều hành và đăng nhập cho kiểm thử tc: các post() sau mang phiên quản trị (AI tài liệu chỉ dành cho quản trị viên có
    phiên). Dọn file mật khẩu, khoá máy và phiên khi kiểm thử xong, để kiểm thử khác vẫn chạy với trang mở. Trả về cookie phiên."""
    code, res, ck = mc.dang_nhap.dat_mat_khau({'moi': mk, 'nhap_lai': mk})
    assert code == 200, res
    PHIEN['Cookie'] = ck.split(';', 1)[0]

    def don_phien():
        PHIEN.clear()
        for p in (mc.dang_nhap.TRANG_KHOA, mc.dang_nhap.MAY_KHOA):
            try:
                os.remove(p)
            except OSError:
                pass
        mc.dang_nhap.DN.update(sai=0, den=0.0, huy={})
    tc.addCleanup(don_phien)
    return PHIEN['Cookie']


def post(path, body, headers=None):
    h = dict({'Content-Type': 'application/json', 'X-DauNao': '1'}, **PHIEN) if headers is None else headers
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode('utf-8'), headers=h, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        e.read()
        return e.code, None


def luc_an_toan(du=300):
    """Giờ lúc này; khi sắp sang ngày mới thì lùi lại vài phút, để các mốc "vài chục giây sau" trong một kiểm thử không rơi sang hôm sau."""
    now, mai = time.time(), time.mktime((datetime.date.today() + datetime.timedelta(days=1)).timetuple())
    return now if mai - now > du else mai - du - 1


def viet(p, text):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(text)


def trang_goc(**doi):
    """Bản trạng thái mẫu cho các quy tắc cần để ý: mọi thứ bình thường. Khoá nào truyền vào thì thay khoá đó."""
    s = {'sync': {'running': True, 'unsafe': []}, 'cookie': {'count': 0}, 'report': {'today': True}, 'ao': {'ok': True},
         'backup': {'installed': True, 'cloud': True, 'ext': None, 'last': 1000.0},
         'update': {'ok': True, 'branch': 'main', 'behind': 0, 'dirty': False},
         'staff_base': [{'name': 'An', 'last': 990.0, 'inbox_old': None, 'doing_old': None}]}
    s.update(doi)
    return s


_DA_DON = []


def don():
    """Tắt máy chủ tạm và xoá kho tạm. Gọi nhiều lần cũng được; chạy kiểu nào thì lúc thoát cũng tự gọi."""
    if _DA_DON:
        return
    _DA_DON.append(1)
    httpd.shutdown()
    httpd.server_close()
    shutil.rmtree(TMP, ignore_errors=True)


atexit.register(don)
