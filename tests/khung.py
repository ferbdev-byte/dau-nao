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
os.environ.update(DAUNAO_KHO=KHO, DAUNAO_PORT=str(PORT), APPDATA=TMP, LOCALAPPDATA=TMP, TRAM_LOG_KIEM=TMP)   # LOCALAPPDATA: máy chủ thử không thấy Syncthing thật của máy host; TRAM_LOG_KIEM: tram.log của bài vào chỗ tạm (B152)
os.environ.update(DAUNAO_TRO_LY_ZALO=os.path.join(TMP, 'zalo-ca-nhan'), DAUNAO_HAN_MUC_API=os.path.join(TMP, 'zalo-ca-nhan', 'han-muc-api.json'))   # B265b: máy chủ thử không đọc thư mục thật của trợ lý Zalo trên máy host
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


# ---------- B24: cờ giao diện mới, sổ ca, trang thử, đường thử, trình duyệt qua DevTools (research R-05) ----------
# Mọi lớp kiểm thử B24 đặt tên bắt đầu bằng "B24" và mỗi tệp test_b24_*.py gọi bat_dau_b24() trong setUpModule: bộ kiểm chạy lớp theo thứ tự
# tên, nên khối B24 chạy liền nhau. (Bài đo thời gian cả khối, test_b24_zz_thoi_gian.py, đã bỏ ở B45 cùng khung sáu lần mở trình duyệt.)
import re  # noqa: E402
import subprocess  # noqa: E402
import urllib.parse  # noqa: E402

CHE_DO = ('thuong', 'khong-webgl', 'giam')          # chế độ của một lần mở trình duyệt
CO = ('1366x768', '1366x690', '1280x720', 'phong-200')
BO = ('du-man', 'da-len-drive', 'chua-chuyen')      # bộ dữ liệu: đủ màn (bàn chưa chuyển, có kế toán, An Giang); đã lên Drive; chưa chuyển, không kế toán
B24 = {'bat_dau': None, 'lan_mo': 0}
MK_MAU = 'mat-khau-mau-cua-lan'                      # mật khẩu mẫu trong tests/mau-hop-thu/_hop-thu/mat-khau, chỉ dùng trong kiểm thử


def bat_dau_b24():
    if B24['bat_dau'] is None:
        B24['bat_dau'] = time.time()


# Sổ ca: bài nào giữ dòng nào của bảng kê B24 (test_b24_diem_tot, test_b24_bieu_tuong, test_b24_tai_lieu tra ở đây). Khung "không roll back" bấm
# qua mọi dòng đã bỏ ở B45 cùng trang cũ; từ đó không ai gọi hàm ca qua sổ nữa. Mỗi ca đăng ký theo ID dòng bảng kê ('W-131') hay dải ('W-224..W-227').
# Hàm ca nhận một đối tượng có che_do, co, lan (tham số của lần mở, khung đặt; analyze-4 C15) và các thao tác tinh(js), phim(tên),
# man(tên màn), bo(tên bộ). Ca màn web gây AssertionError khi hỏng; ca ngoài trình duyệt (phục vụ trang, hộp, khay, dòng lệnh, biểu tượng,
# tài liệu) trả về chữ nó đọc được để khung tìm dấu cũ. Tên hàm ca chứa ID dòng hay dải ID (test_W_131_..., test_W_224_W_227_...).
CA = []


def dang_ky_ca(ma, ham, bo='du-man', che_do=CHE_DO):
    if not re.match(r'^[A-Z][A-Z0-9]*-\d+(\.\.[A-Z][A-Z0-9]*-\d+)?$', ma) or bo not in BO or not che_do or not set(che_do) <= set(CHE_DO):
        raise ValueError('ca sai dạng: %r %r %r' % (ma, bo, che_do))
    CA.append({'ma': ma, 'ham': ham, 'bo': bo, 'che_do': tuple(che_do)})


def ca_cua(ma):
    """Các ca phủ một ID dòng (đúng ID, hay dải cùng loại chứa nó)."""
    def phu(mau):
        a, _, b = mau.partition('..')
        if not b:
            return a == ma
        (la, sa), (lb, sb), (lm, sm) = (x.rsplit('-', 1) for x in (a, b, ma))
        return la == lb == lm and int(sa) <= int(sm) <= int(sb)
    return [c for c in CA if phu(c['ma'])]


def mot_lan(ham):
    """Khung chạy lại ca cho từng dòng trong dải (và cho mỗi dải đăng ký cùng hàm): bọc hàm ca để nó chỉ chạy một lần mỗi lần mở trình
    duyệt, các dòng sau vẫn được tính là đã bấm và vẫn qua phép tìm dấu cũ (giữ tổng thời gian B24 dưới trần). Ca ngoài trình duyệt chạy đủ."""
    def chay(t):
        da = t.__dict__.setdefault('_da_chay', set())
        if t.td is not None and ham in da:
            return
        da.add(ham)
        return ham(t)
    chay.__name__, chay.__doc__, chay.__wrapped__ = ham.__name__, ham.__doc__, ham   # __wrapped__: khung chia ca theo hàm gốc (chay_khung)
    return chay


def trang_thu(html):
    """Trang thử: chèn móc window.__bvThu vào đầu <head>, trước mọi mã của trang (research R-05; analyze-3 C13). Trang thật chỉ đọc biến này."""
    return html.replace('<head>', '<head><script>window.__bvThu={boQuaPhanMem:true}</script>', 1)


class LoDriveThu:
    """Luồng Chuẩn bị máy làm việc đã xong, cho bộ "đã lên Drive": dạng như tram/lo_drive.LoDrive.trang_thai ở bước san-sang."""
    def __init__(self, noi):
        self.noi = noi

    def trang_thai(self, tk):
        dong = [{'ten': t, 'tt': 'xong', 'cau': c} for t, c in (('Google Drive', ''), ('Thư mục bàn', ''), ('Sẵn sàng', 'Sẵn sàng làm việc.'))]
        return {'tt': 'san-sang', 'buoc': 'san-sang', 'dang_chay': False, 'dong': dong, 'nut': {'lenh': 'mo-thu-muc', 'nhan': 'Mở thư mục của tôi'},
                'nut_phu': None, 'thu_lai': False, 'ten_ban': 'NhanvienD', 'noi_lam': self.noi, 'theo': 'ma', 'ho_ten': '', 'gmail': '', 'gmail_loi': False,
                'thieu_ho_ten': True}

    def co_the_bat_dau(self, tk, luon=False):
        pass

    def xong(self, tk):
        return True

    def thu_muc_lam(self, tk):          # B49-2: thư mục bàn trên "Drive" giả, cổng /api/up-drive chép vào đây
        os.makedirs(self.noi, exist_ok=True)
        return self.noi

    def van_de(self):
        return []

    def lenh(self, lenh, tk):
        return {'loi': 'Bàn mẫu không chạy lệnh.'}


_WEB_THU = {}


def ban_viec_thu(tc, bo='du-man', dang_nhap=True, trang=True):
    """Bàn Việc dựng trong tiến trình kiểm thử, thư mục làm việc tạm mang hộp thư mẫu (tests/mau-hop-thu). Trả về địa chỉ gốc.
    trang: phục vụ trang thử (có window.__bvThu) từ một thư mục web tạm (TRAM_WEB); không thì phục vụ đúng van-phong như khi chạy từ mã nguồn.
    Có đường thử /__thu/bo?ten=<bộ> đổi bộ dữ liệu, chỉ ở máy chủ thử này, không ở tram/giao_dien.py (contracts/trang-va-may-chu-ban-viec.md)."""
    kho = tempfile.mkdtemp(dir=TMP)
    nha = os.path.join(kho, 'Nhan-vien', 'NhanvienD')
    shutil.copytree(os.path.join(GOC, 'tests', 'mau-hop-thu', '_hop-thu'), os.path.join(nha, '_hop-thu'), copy_function=shutil.copyfile,
                    ignore=shutil.ignore_patterns('cap-nhat'))
    # B125: báo cáo file đã xoá mẫu ghi giờ cố định (17/11/2026); Bàn Việc chỉ giữ báo cáo 30 ngày (lay_lai.GIU_BAO), nên quá hạn thì danh sách
    # lấy lại trống và bài so dạng /api trượt theo ngày (chặn cả lượt tự cập nhật của máy host). Dời báo cáo về một tiếng trước: cả giờ ghi
    # trong tệp lẫn giờ trong tên (lay_lai.don dọn theo tên), giữ đuôi mã.
    xoa, luc = os.path.join(nha, '_hop-thu', ll_bv.DA_XOA), int(time.time()) - 3600
    for f in os.listdir(xoa) if os.path.isdir(xoa) else []:
        with open(os.path.join(xoa, f), encoding='utf-8') as g:
            j = json.load(g)
        j['ma'], j['luc'] = time.strftime('%Y%m%d-%H%M%S', time.localtime(luc)) + f[15:-5], luc
        os.remove(os.path.join(xoa, f))
        viet(os.path.join(xoa, j['ma'] + '.json'), json.dumps(j, ensure_ascii=False))
    for rel in ('Tai-lieu-nhan/Hop-dong-mua-ban-Nguyen-Van-A.docx', 'Tai-lieu-nhan/Bien-ban-giao-hang-0457.pdf', 'Gui-len/Phieu-can-0457.pdf',
                'Ke-toan/%s/So-quy-thang-11.xlsx' % time.strftime('%Y-%m-%d'), 'Ke-toan/Cong-no-thang-11.xlsx'):
        viet(os.path.join(nha, *rel.split('/')), 'x' * 3000)
    chung = os.path.join(kho, 'Chung', 'Claude')
    shutil.copytree(os.path.join(HERE, 'quy-trinh', 'so-quy'), os.path.join(chung, 'ky-nang', 'so-quy'))
    vp = giao_dien.van_phong_trong()
    vp.pop('_tuoi', None)
    viet(os.path.join(chung, 'trang-thai.json'), json.dumps(vp, ensure_ascii=False))
    cu = dict(giao_dien.S)
    tc.addCleanup(lambda: (giao_dien.S.clear(), giao_dien.S.update(cu)))
    giao_dien.S.update(thu_muc=nha, chung=chung, tac_nhan=[{'ten': 'claude-1', 'vai': '', 'nguon': 'claude'}], luong=[], ten='NhanvienD', ban_moi=False,
                       bat_dau=time.time())
    if trang:
        web = _WEB_THU.get('web')
        if not web:     # một thư mục trang thử cho cả tiến trình (không ca nào ghi vào): mỗi ca chép mới thì lần đọc đầu tệp mới chậm chừng nửa giây trên Windows
            web = _WEB_THU['web'] = tempfile.mkdtemp(dir=TMP)
            for t in ('index.html', 'ban-viec.html'):     # index.html chép theo để bài thấy nó không bao giờ được phục vụ
                if not os.path.isfile(os.path.join(HERE, t)):
                    continue
                with open(os.path.join(HERE, t), encoding='utf-8') as f:
                    s = f.read()
                with open(os.path.join(web, t), 'w', encoding='utf-8', newline='\n') as f:
                    f.write(s if t == 'index.html' else trang_thu(s))
            os.makedirs(os.path.join(web, 'vendor'))
            for t in ('three.min.js', 'OrbitControls.js', 'an-giang.json'):
                shutil.copyfile(os.path.join(HERE, 'vendor', t), os.path.join(web, 'vendor', t))
        cu_web = os.environ.get('TRAM_WEB')
        os.environ['TRAM_WEB'] = web
        tc.addCleanup(lambda: os.environ.pop('TRAM_WEB', None) if cu_web is None else os.environ.__setitem__('TRAM_WEB', cu_web))
    thu = {'ma': '', 'dang_nhap': dang_nhap}

    def dat_bo(ten):
        from thienkhu import an_giang as ag_mc
        p = os.path.join(nha, '_hop-thu', 'an-giang-tt.json')
        if ten == 'du-man':
            so = {}
            ag_mc.sua(so, 'xa-an-phu', {'gui': True}, 'Binh', time.time() - 3600)
            viet(p, json.dumps({'v': 1, 'duoc': True, 'sua': True, 'tt': ag_mc.gon(so), 'ls': so['ls'], 'da': [], 'luc': int(time.time()),
                                'pl': ag_mc.phan_loai(so, time.time()), 'dx': ag_mc.de_xuat(so, time.time())}, ensure_ascii=False))
        elif os.path.exists(p):
            os.remove(p)
        giao_dien.S['lo_drive'] = LoDriveThu(os.path.join(kho, 'Drive', 'NhanvienD')) if ten == 'da-len-drive' else None
        if thu['dang_nhap']:
            tai_khoan.doi(kho, 'NhanvienD', time.time(), quyen=['ke-toan'] if ten == 'du-man' else [])
            ma, loi = khoa.dang_nhap(nha, MK_MAU)
            if loi:
                raise AssertionError('bàn mẫu không đăng nhập được: ' + loi)
            thu['ma'] = ma
        thu['bo'] = ten

    class HThu(giao_dien.H):
        def _ma_phien(self):         # trình duyệt thử không mang cookie: coi mọi yêu cầu là của phiên mẫu
            return thu['ma'] or super()._ma_phien()

        def do_GET(self):
            if self.path.split('?')[0] == '/__thu/bo':
                ten = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get('ten', [''])[0]
                if ten not in BO:
                    return self._json(400, {'loi': 'bộ lạ'})
                with doi_bo:
                    dat_bo(ten)
                return self._json(200, {'ok': True, 'bo': ten})
            if self.path.split('?')[0] == '/api/state':
                # dat_bo đổi tài khoản rồi mới đăng nhập lại: trang hỏi giữa hai bước thì thấy khoá, tự tải lại giữa lúc khung đang gọi
                # /__thu/bo ('Inspected target navigated or closed'). Không cho đọc trạng thái giữa chừng một lần đổi bộ.
                with doi_bo:
                    return super().do_GET()
            return super().do_GET()
    doi_bo = threading.Lock()
    dat_bo(bo)
    sv = giao_dien.Sv(('127.0.0.1', 0), HThu)
    threading.Thread(target=sv.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True).start()   # dọn nhanh: mặc định chờ 0,5 s mỗi bàn
    tc.addCleanup(lambda: (sv.shutdown(), sv.server_close()))
    return 'http://127.0.0.1:%d/' % sv.server_address[1]


def trinh_duyet():
    """Đường dẫn Chrome, Chromium hay Edge của máy (như tests/test_giao_dien.py), hoặc None."""
    from test_giao_dien import tim_trinh_duyet
    return tim_trinh_duyet()


class _Ws:
    """Một kết nối WebSocket tối thiểu (RFC 6455, khung chữ) tới DevTools của trình duyệt trên 127.0.0.1: thư viện chuẩn, không gói ngoài."""

    def __init__(self, url):
        import base64
        u = urllib.parse.urlsplit(url)
        self.s = socket.create_connection((u.hostname, u.port), timeout=60)
        self.s.sendall(('GET %s HTTP/1.1\r\nHost: %s:%d\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: %s\r\n'
                        'Sec-WebSocket-Version: 13\r\n\r\n' % (u.path, u.hostname, u.port, base64.b64encode(os.urandom(16)).decode())).encode())
        dau = b''
        while b'\r\n\r\n' not in dau:
            c = self.s.recv(4096)
            if not c:
                raise OSError('DevTools đóng kết nối')
            dau += c
        if b' 101 ' not in dau.split(b'\r\n', 1)[0]:
            raise OSError('DevTools không nhận WebSocket: %r' % dau[:80])
        self.du = dau.split(b'\r\n\r\n', 1)[1]

    def _doc(self, n):
        while len(self.du) < n:
            c = self.s.recv(65536)
            if not c:
                raise OSError('DevTools đóng kết nối')
            self.du += c
        r, self.du = self.du[:n], self.du[n:]
        return r

    def gui(self, chu):
        b = chu.encode('utf-8')
        n = len(b)
        dai = bytes([0x80 | n]) if n < 126 else bytes([0x80 | 126]) + n.to_bytes(2, 'big') if n < 65536 else bytes([0x80 | 127]) + n.to_bytes(8, 'big')
        m = os.urandom(4)
        self.s.sendall(bytes([0x81]) + dai + m + bytes(x ^ m[i % 4] for i, x in enumerate(b)))

    def nhan(self):
        ra = b''
        while True:
            a, b = self._doc(2)
            n = b & 0x7f
            n = int.from_bytes(self._doc(2), 'big') if n == 126 else int.from_bytes(self._doc(8), 'big') if n == 127 else n
            tai = self._doc(n)
            if a & 0x0f == 8:
                raise OSError('DevTools đóng kết nối')
            if a & 0x0f in (0, 1, 2):
                ra += tai
                if a & 0x80:
                    return ra.decode('utf-8')

    def dong(self):
        try:
            self.s.close()
        except OSError:
            pass


class TrinhDuyet:
    """Một lần mở trình duyệt không giao diện cho khung B24, điều khiển qua DevTools: tinh(js), den(url), tai_lai(), phim(tên), dong().
    Hồ sơ tạm, không ra mạng ngoài (mọi tên miền trừ 127.0.0.1 không phân giải). Mỗi lần mở cộng B24['lan_mo']."""
    CO_PX = {'1366x768': (1366, 768, 1), '1366x690': (1366, 690, 1), '1280x720': (1280, 720, 1), 'phong-200': (683, 384, 2)}
    CO_CO = {'thuong': [], 'khong-webgl': ['--disable-3d-apis'], 'giam': ['--force-prefers-reduced-motion']}
    PHIM = {'Tab': 9, 'Enter': 13, 'Escape': 27, 'Home': 36, 'ArrowDown': 40, 'ArrowUp': 38}

    def __init__(self, che_do, co):
        w, h, ty = self.CO_PX[co]
        self.ho_so, self.loi, self.id, self.ws = tempfile.mkdtemp(dir=TMP), [], 0, None
        lenh = [trinh_duyet(), '--headless=new', '--remote-debugging-port=0', '--user-data-dir=' + self.ho_so, '--no-first-run',
                '--no-default-browser-check', '--no-proxy-server', '--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1',
                '--disable-background-networking', '--disable-component-update', '--disable-sync', '--disable-extensions', '--disable-default-apps',
                '--no-pings', '--mute-audio', '--enable-unsafe-swiftshader', '--window-size=%d,%d' % (w, h)] + self.CO_CO[che_do]
        if ty != 1:
            lenh.append('--force-device-scale-factor=%d' % ty)
        if sys.platform.startswith('linux'):
            lenh.insert(1, '--no-sandbox')
        self.tt = subprocess.Popen(lenh + ['about:blank'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        B24['lan_mo'] += 1
        try:
            p, het, trang, cong = os.path.join(self.ho_so, 'DevToolsActivePort'), time.time() + 30, None, None
            loi = ''
            while not cong:
                try:      # Windows khoá DevToolsActivePort trong lúc trình duyệt còn ghi: đọc hỏng thì đọc lại, không coi là lỗi
                    with open(p) as f:
                        cong = int((f.read().split() or [0])[0])
                except (OSError, ValueError) as e:
                    loi = repr(e)
                if not cong:
                    if time.time() > het or self.tt.poll() is not None:
                        raise OSError('trình duyệt không mở cổng DevTools sau 30 giây (lỗi cuối khi đọc %s: %s)' % (p, loi or 'chưa có tệp'))
                    time.sleep(0.05)
            while not trang:
                try:      # cổng vừa mở có thể chưa nhận kết nối: thử lại tới hạn
                    with urllib.request.urlopen('http://127.0.0.1:%d/json/list' % cong, timeout=10) as r:
                        trang = next((t for t in json.loads(r.read()) if t.get('type') == 'page'), None)
                except (OSError, ValueError) as e:
                    loi = repr(e)
                if not trang:
                    if time.time() > het or self.tt.poll() is not None:
                        raise OSError('trình duyệt không cho trang qua /json/list sau 30 giây (lỗi cuối: %s)' % (loi or 'chưa có trang'))
                    time.sleep(0.05)
            self.ws = _Ws(trang['webSocketDebuggerUrl'])
            self.state_cho, self.state_xong, self.tai = {}, 0, None   # lời hỏi /api/state đang chờ {id: loaderId}, số lời đã về, tài liệu đang mở
            self.gui('Page.enable')
            self.gui('Runtime.enable')
            self.gui('Network.enable')
            self.gui('Emulation.setDeviceMetricsOverride', width=w, height=h, deviceScaleFactor=ty, mobile=False)
        except Exception:
            self.dong()
            raise

    def gui(self, phuong, cho=None, **tham):
        """Gửi một lệnh DevTools, đợi lời trả của nó. cho: tên sự kiện phải thấy (trước hay sau lời trả) mới về."""
        self.id += 1
        n, thay, kq = self.id, cho is None, None
        self.ws.gui(json.dumps({'id': n, 'method': phuong, 'params': tham}))
        while kq is None or not thay:
            m = json.loads(self.ws.nhan())
            self._su_kien(m)
            if cho and m.get('method') == cho:
                thay = True
            elif m.get('id') == n:
                if 'error' in m:
                    raise AssertionError('DevTools %s: %s' % (phuong, m['error']))
                kq = m.get('result', {})
        return kq

    def _su_kien(self, m):
        p, ph = m.get('method'), m.get('params') or {}
        if p == 'Runtime.exceptionThrown':
            d = ph['exceptionDetails']
            self.loi.append((d.get('exception') or {}).get('description') or d.get('text', ''))
        elif p == 'Runtime.consoleAPICalled' and ph.get('type') == 'error':
            self.loi.append(' '.join(str(a.get('value', a.get('description', ''))) for a in ph.get('args', [])))
        elif p == 'Network.requestWillBeSent' and urllib.parse.urlsplit(ph['request']['url']).path == '/api/state':
            if self.tai is None or ph.get('loaderId') == self.tai:
                self.state_cho[ph['requestId']] = ph.get('loaderId')
        elif p in ('Network.loadingFinished', 'Network.loadingFailed') and ph.get('requestId') in self.state_cho:
            del self.state_cho[ph['requestId']]
            self.state_xong += 1
        elif p == 'Page.frameNavigated' and not ph['frame'].get('parentId'):
            # lời hỏi trang cũ gửi đúng lúc tải lại không bao giờ có loadingFinished/Failed: bỏ, chỉ chờ lời của tài liệu mới
            self.tai, self.state_xong = ph['frame'].get('loaderId'), 0
            self.state_cho = {i: l for i, l in self.state_cho.items() if l == self.tai}

    def cho_ve(self, han=15, cho_hoi=0.7):
        """Sau một lần tải: chờ mọi lời hỏi /api/state đã gửi trả lời xong (trang chưa hỏi thì chờ tối đa cho_hoi giây xem nó có hỏi không),
        rồi hai khung vẽ, để ca không đọc chữ có sẵn trong HTML trước khi trang vẽ dữ liệu thật (review B24-1b PHẢI SỬA 1)."""
        import select
        het, hoi = time.time() + han, time.time() + cho_hoi
        while self.state_cho or (not self.state_xong and time.time() < hoi):
            if time.time() > het:
                raise AssertionError('trang chưa nhận xong /api/state sau %d giây' % han)
            if self.ws.du or select.select([self.ws.s], [], [], 0.05)[0]:
                self._su_kien(json.loads(self.ws.nhan()))
        self.tinh("new Promise(function(r){requestAnimationFrame(function(){requestAnimationFrame(function(){setTimeout(r,0)})})})")

    def tinh(self, js):
        r = self.gui('Runtime.evaluate', expression=js, awaitPromise=True, returnByValue=True)
        if r.get('exceptionDetails'):
            d = r['exceptionDetails']
            raise AssertionError('JS: ' + ((d.get('exception') or {}).get('description') or d.get('text', '')))
        return r.get('result', {}).get('value')

    def den(self, url):
        self.state_cho, self.state_xong = {}, 0
        self.gui('Page.navigate', cho='Page.loadEventFired', url=url)
        self.cho_ve()

    def tai_lai(self):
        self.state_cho, self.state_xong = {}, 0
        self.gui('Page.reload', cho='Page.loadEventFired')
        self.cho_ve()

    def doi_co(self, co):
        """Đổi cỡ màn trong cùng lần mở (khung chạy vài cỡ 'thuong' trên một trình duyệt); gọi den() sau đó để trang dựng lại ở cỡ mới."""
        w, h, ty = self.CO_PX[co]
        self.gui('Emulation.setDeviceMetricsOverride', width=w, height=h, deviceScaleFactor=ty, mobile=False)

    def phim(self, ten):
        ma = self.PHIM[ten]
        for loai in ('rawKeyDown', 'keyUp'):
            self.gui('Input.dispatchKeyEvent', type=loai, key=ten, code=ten, windowsVirtualKeyCode=ma, nativeVirtualKeyCode=ma)

    def dong(self):
        # chờ lời trả của Browser.close rồi mới đóng kết nối: đóng ngay thì trình duyệt có lúc không nhận lệnh, treo tới hết 10 giây rồi bị giết
        try:
            if self.ws:
                self.ws.s.settimeout(5)
                self.gui('Browser.close')
        except Exception:
            pass
        if self.ws:
            self.ws.dong()
        try:
            self.tt.wait(10)
        except Exception:
            self.tt.kill()
            self.tt.wait(10)
        shutil.rmtree(self.ho_so, ignore_errors=True)


def chon_ky_nang_gia(tc, T, ds, kieu='zip', nhan='nhan', cho=30):
    """B86: bấm Chọn tệp .zip (kieu 'zip') hay Chọn thư mục ('muc') của màn Kỹ năng với hộp chọn của Windows giả: chon_ky_nang.HOP trả ds
    (đường dẫn trên máy) thay vì mở hộp thật. nhan: nút bấm trong hộp của Bàn Việc khi hộp hiện ('nhan', 'thoi'; 'rieng' hay 'kho' thì chọn ô
    đó trước rồi bấm Nhận); None thì để hộp mở cho bài tự xem."""
    import chon_ky_nang
    cu, goi = chon_ky_nang.HOP, []
    chon_ky_nang.HOP = lambda k, cha=None: goi.append(k) or list(ds)
    tc.addCleanup(setattr, chon_ky_nang, 'HOP', cu)
    T("document.querySelector('#kn-tha [data-kieu=%s]').click()" % kieu)
    het = time.time() + cho
    while not goi:
        tc.assertLess(time.time(), het, 'nút chọn chưa gọi Bàn Việc trên máy')
        time.sleep(0.05)
    tc.assertEqual(goi, [kieu])
    if nhan is None:
        return
    while not T("!!document.querySelector('dialog.m-kn-hoi[open]')"):
        tc.assertLess(time.time(), het, 'chưa có hộp Nhận của Bàn Việc: ' + str(T("document.getElementById('kn-kq').innerText")))
        time.sleep(0.05)
    if nhan in ('rieng', 'kho'):
        T("document.querySelector('dialog.m-kn-hoi [name=kn-noi][value=%s]').click()" % nhan)
    T("document.querySelector('dialog.m-kn-hoi [value=\"%s\"]').click()" % ('' if nhan == 'thoi' else 'nhan'))


def viet_zip(thu_muc, ten, tep):
    """Viết một tệp .zip {đường trong zip: chữ} vào thu_muc; trả đường dẫn."""
    os.makedirs(thu_muc, exist_ok=True)
    p = os.path.join(thu_muc, ten)
    with zipfile.ZipFile(p, 'w', zipfile.ZIP_DEFLATED) as z:
        for k, v in tep.items():
            z.writestr(k, v)
    return p
