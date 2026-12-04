# -*- coding: utf-8 -*-
"""Bàn Việc trên máy quanh trang (B24-7 T080, sửa lại ở B45 khi trang được viết lại): không còn đường nào về giao diện cũ.

- Ca dòng M24 (W-006, W-007, H-036, H-037) và M25 (W-001, W-004, W-005, W-021, H-030 đến H-033): chạy ngoài trình duyệt, hỏi thẳng Bàn Việc
  dựng trong tiến trình. Lớp B24DuongVeCu có một ca cho mỗi chỗ của bảng "Đường về giao diện cũ": web #1 đến #15, hộp thoại #1 đến #12.
- B24BanViecMay: các bài ngoài trang chép từ những tệp bài của màn cũ đã xoá ở B45 (tên vai, lời báo của /api, gửi tới, tự thay ngầm).
- B24KhungTrinhDuyet: khung.TrinhDuyet chờ lời /api/state rồi mới cho đọc. B24TrangKhoa: trang thật lúc chưa đăng nhập.
Khung "bấm qua mọi dòng bảng kê" (sáu lần mở trình duyệt, đọc DOM của trang cũ) đã bỏ cùng trang cũ; bài của trang mới ở test_ban_viec_moi.py.
"""
import contextlib
import glob
import html
import inspect
import io
import re
import types

from khung import *  # noqa: F401,F403
import khung as K


# ---------- B24-7 (T080): không còn đường về giao diện cũ; mọi ca KHÔNG bật cờ ----------
DAU_MOI = '<meta name="ban-viec-giao-dien"'     # dấu trang mới (build_b24)
DAU_LOI = '<meta name="ban-viec-loi"'           # dấu màn lỗi kiểu mới M24 (tram/giao_dien.py)
TRANG = ('/', '/index.html')                    # hai đường của trang (contracts/trang-va-may-chu-ban-viec.md)
HOST_LA = '192.168.1.20:8766'                   # Host lạ: gõ địa chỉ máy, hay trang lạ đổi tên miền sang máy này (DNS rebinding)
KHONG_PHEP = {'loi': 'Không được phép.'}
X_TRAM = {'X-Tram': '1', 'Content-Type': 'application/json'}
ICO = os.path.join(HERE, 'vendor', 'ban-viec.ico')
_KHONG = object()


class Don:
    """Chỗ dọn cho Bàn Việc thử khi không có TestCase (ca của khung, tiến trình con): addCleanup như unittest, xong() chạy ngược thứ tự."""

    def __init__(self):
        self.ds = []

    def addCleanup(self, f, *a):
        self.ds.append((f, a))

    def xong(self):
        while self.ds:
            f, a = self.ds.pop()
            f(*a)


@contextlib.contextmanager
def ban_thu(**k):
    """Bàn Việc thử (khung.ban_viec_thu) cho một ca; trả địa chỉ gốc, dọn khi xong (trả lại cả giao_dien.S và TRAM_WEB)."""
    d = Don()
    try:
        yield K.ban_viec_thu(d, **k)
    finally:
        d.xong()


@contextlib.contextmanager
def doi(obj, **kv):
    """Thay thuộc tính trong tiến trình rồi trả lại (chưa có thì xoá khi xong)."""
    cu = {k: getattr(obj, k, _KHONG) for k in kv}
    for k, v in kv.items():
        setattr(obj, k, v)
    try:
        yield
    finally:
        for k, v in cu.items():
            if v is _KHONG:
                delattr(obj, k)
            else:
                setattr(obj, k, v)


@contextlib.contextmanager
def doi_env(**kv):
    """Thay biến môi trường rồi trả lại; None là bỏ biến."""
    cu = {k: os.environ.get(k) for k in kv}

    def dat(d):
        for k, v in d.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    dat(kv)
    try:
        yield
    finally:
        dat(cu)


@contextlib.contextmanager
def ghi_log():
    """Các dòng Bàn Việc ghi vào tram.log (hop._log) trong lúc ca chạy; không ghi tệp thật."""
    import hop
    ds = []
    with doi(hop, _log=ds.append):
        yield ds


def con_co():
    """Ca hộp thoại: còn cờ thì đường cũ (Tk, messagebox, input) còn chạy được khi cờ tắt. Hỏng ngay, không chạy mã cũ."""
    if os.path.exists(os.path.join(GOC, 'tram', 'kieu_moi.py')):
        raise AssertionError('còn cờ tram/kieu_moi.py: cờ tắt thì Bàn Việc vẫn hiện hộp, cửa sổ kiểu cũ (FR-007)')


def lay(url, host=None, phuong='GET', than=None, dau=None):
    """(mã, đầu, thân) của một yêu cầu tới Bàn Việc thử; lỗi HTTP cũng trả về, không ném."""
    h = dict(dau or {})
    if host:
        h['Host'] = host
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=than, headers=h, method=phuong), timeout=10) as r:
            return r.status, r.headers, r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read().decode('utf-8', 'replace')


def chu_man(b):
    """Chữ người dùng thấy trên một trang trả về (bỏ thẻ, kiểu, mã)."""
    b = re.sub(r'(?is)<(script|style)\b.*?</\1\s*>', ' ', b)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', b))).strip()


def no_store(dau, duong):
    if 'no-store' not in (dau.get('Cache-Control') or ''):
        raise AssertionError('%s: tệp giao diện thiếu Cache-Control: no-store (FR-005)' % duong)


def trang_moi(goc, duong):
    """GET một đường trang: phải là trang mới (dấu ban-viec-giao-dien), HTML, no-store. Trả thân trang."""
    ma, dau, b = lay(goc.rstrip('/') + duong)
    if ma != 200 or DAU_MOI not in b or not (dau.get('Content-Type') or '').startswith('text/html'):
        raise AssertionError('GET %s phải ra trang mới (dấu ban-viec-giao-dien); được mã %s, %s: %r' % (duong, ma, dau.get('Content-Type'), b[:120]))
    no_store(dau, duong)
    return b


def man_loi(goc, duong, ma_mong, host=None):
    """GET một đường trang phải ra màn lỗi kiểu mới M24 với mã ma_mong: HTML có dấu ban-viec-loi, no-store, tiêu đề bắt đầu "Bàn Việc"
    (H-032: bấm đúp lần nữa vẫn tìm thấy cửa sổ đang hiện màn này). Trả chữ của màn."""
    ma, dau, b = lay(goc.rstrip('/') + duong, host)
    if ma != ma_mong or DAU_LOI not in b or not (dau.get('Content-Type') or '').startswith('text/html'):
        raise AssertionError('GET %s phải ra màn lỗi kiểu mới M24 mã %d; được mã %s, %s: %r' % (duong, ma_mong, ma, dau.get('Content-Type'), b[:120]))
    no_store(dau, duong)
    if not re.search(r'<title>\s*Bàn Việc', b):
        raise AssertionError('GET %s: tiêu đề màn lỗi phải bắt đầu bằng "Bàn Việc" (H-032)' % duong)
    return chu_man(b)


def loi_json(goc, duong, ma_mong, mong=None, **k):
    """Đường /api: lời lỗi vẫn là JSON, mã như main (FR-002). mong: thân JSON phải đúng bằng."""
    ma, dau, b = lay(goc.rstrip('/') + duong, **k)
    try:
        j = json.loads(b)
    except ValueError:
        j = None
    if ma != ma_mong or not (dau.get('Content-Type') or '').startswith('application/json') or j is None or (mong is not None and j != mong):
        raise AssertionError('%s %s: /api phải trả JSON mã %d %r như main; được mã %s, %s: %r'
                             % (k.get('phuong', 'GET'), duong, ma_mong, mong, ma, dau.get('Content-Type'), b[:120]))
    return j


def khong_duong_cu(b, ten):
    """Trang không có lệnh nào dẫn về đường cũ: liên kết hay chuyển trang sang /cu, /moi, index.html; sessionStorage gd-moi; nút đổi giao diện."""
    m = re.search(r"""['"]/cu['"?#]|location\.(replace|assign)\(\s*['"]/(cu|moi|index\.html)|href\s*=\s*['"]/(cu|moi|index\.html)|gd-moi|"""
                  r"""Về giao diện mới|\(giao diện cũ\)""", b)
    if m:
        raise AssertionError('%s: trang còn đường về giao diện cũ: %r' % (ten, b[max(0, m.start() - 60):m.end() + 60]))


def dat_giao_dien(gd):
    """Đặt cờ giao_dien máy chủ ghi trong phần riêng của bàn (_hop-thu/ban-nay.json) của Bàn Việc thử đang chạy; '' là bỏ cờ."""
    p = os.path.join(giao_dien.S['thu_muc'], '_hop-thu', 'ban-nay.json')
    with open(p, encoding='utf-8') as f:
        j = json.load(f)
    j.pop('giao_dien', None)
    j.update({'giao_dien': gd} if gd else {})
    viet(p, json.dumps(j, ensure_ascii=False))


def kiem_dong_goi():
    """Lệnh dựng tram/dong_goi.py: không đóng trang điều hành hay thư viện chỉ trang cũ dùng; BanViec.exe và Cai-Ban-Viec.exe cùng có --icon
    van-phong/vendor/ban-viec.ico (FR-042, E13), tệp đó là ICO thật."""
    with open(os.path.join(GOC, 'tram', 'dong_goi.py'), encoding='utf-8') as f:
        s = f.read()
    for t in ('index.html', 'gsap.min.js', 'lenis.min.js', 'three.min.js', 'OrbitControls.js', 'ban-viec-b24.html'):
        if t in s:
            raise AssertionError('tram/dong_goi.py còn nhắc %s: gói BanViec.exe không mang tệp của giao diện cũ (FR-007)' % t)
    if len(re.findall(r"""['"]--icon['"]""", s)) != 2 or 'ban-viec.ico' not in s:
        raise AssertionError('tram/dong_goi.py: BanViec.exe và Cai-Ban-Viec.exe phải cùng dựng với --icon van-phong/vendor/ban-viec.ico (FR-042)')
    if not os.path.isfile(ICO):
        raise AssertionError('thiếu van-phong/vendor/ban-viec.ico')
    with open(ICO, 'rb') as f:
        dau = f.read(6)
    if dau[:4] != b'\x00\x00\x01\x00' or int.from_bytes(dau[4:6], 'little') < 1:
        raise AssertionError('van-phong/vendor/ban-viec.ico không phải tệp ICO')


def test_W_001_moi_ca_mot_trang_moi(t=None):
    """W-001, M25 (chỗ web #1, #13): GET / và /index.html ra trang mới cho mọi ca: bàn kế toán, bàn không kế toán, chưa đăng nhập; phần riêng
    của bàn không có cờ, cờ mới hay cờ cũ (máy chủ không còn chọn được trang cũ)."""
    b = ''
    for bo, dn in (('du-man', True), ('chua-chuyen', True), ('chua-chuyen', False)):
        with ban_thu(bo=bo, dang_nhap=dn) as goc:
            for gd in ('', 'moi', 'cu'):
                dat_giao_dien(gd)
                for d in TRANG:
                    b = trang_moi(goc, d)
    return chu_man(b)


def test_W_004_thu_vien_cuc_bo(t=None):
    """W-004, M25: tệp trang cần (danh sách xã An Giang) phục vụ từ máy này, no-store; thư viện chỉ trang cũ dùng không còn đường (ra M24,
    gói cũng không mang): GSAP, Lenis, và từ B45 cả three.js, OrbitControls (trang viết lại không còn cảnh 3D)."""
    with ban_thu() as goc:
        for d in ('/an-giang.json',):
            ma, dau, _ = lay(goc + d[1:])
            if ma != 200:
                raise AssertionError('W-004: GET %s phải 200, được %s' % (d, ma))
            no_store(dau, d)
        return '\n'.join(man_loi(goc, d, 404) for d in ('/gsap.min.js', '/lenis.min.js', '/three.min.js', '/OrbitControls.js'))


def ca_thieu_tep(ma_dong):
    """Thư mục web thiếu tệp giao diện: GET đường trang ra M24 (404), tram.log có đúng một dòng; /api vẫn chạy."""
    with ban_thu() as goc, doi_env(TRAM_WEB=tempfile.mkdtemp(dir=TMP)), ghi_log() as log, doi(giao_dien, _DA_GHI_THIEU=set()):   # mỗi tiến trình ghi một lần: ca riêng sổ riêng
        c = man_loi(goc, '/', 404)
        man_loi(goc, '/index.html', 404)
        loi_json(goc, '/api/ping', 200)
    if len([x for x in log if 'thiếu tệp giao diện' in x]) != 1:
        raise AssertionError('%s: thiếu tệp giao diện thì tram.log ghi đúng một dòng (lỗi hiện ở M24 và tram.log); được %r' % (ma_dong, log))
    return c


def test_W_005_thieu_tep_giao_dien(t=None):
    """W-005, M25 loại (c): thiếu tệp giao diện không còn là JSON thô 404 mà là màn lỗi kiểu mới, lời thường (FR-022)."""
    return ca_thieu_tep('W-005')


def test_H_036_thieu_tep_ra_m24(t=None):
    """H-036, M24 loại (c): cửa sổ Bàn Việc không còn trang trắng chữ JSON thô khi thiếu tệp trang."""
    return ca_thieu_tep('H-036')


def ca_host_la(ma_dong):
    """Host lạ: GET đường trang ra M24 (403); /api vẫn JSON 403 như main; POST thiếu X-Tram vẫn JSON 403."""
    with ban_thu() as goc:
        c = man_loi(goc, '/', 403, host=HOST_LA)
        for d in ('/index.html', '/khong-co'):
            man_loi(goc, d, 403, host=HOST_LA)
        for d in ('/api/state', '/api/ping'):
            loi_json(goc, d, 403, KHONG_PHEP, host=HOST_LA)
        loi_json(goc, '/api/dang-xuat', 403, KHONG_PHEP, phuong='POST', than=b'{}', dau={'Content-Type': 'application/json'})
    return c


def test_W_006_khong_duoc_phep(t=None):
    """W-006, M24: "Không được phép." ở đường trang là màn lỗi kiểu mới; ở /api giữ JSON như main (FR-002)."""
    return ca_host_la('W-006')


def test_H_037_host_la_ra_m24(t=None):
    """H-037, M24 loại (c): mở bằng địa chỉ khác không còn trang chữ JSON thô."""
    return ca_host_la('H-037')


def test_W_007_khong_co_trang(t=None):
    """W-007, M24 (chỗ web #2): đường không có, /cu, /moi ra màn "không có trang này" kiểu mới (404); /api không có vẫn JSON 404."""
    with ban_thu() as goc:
        c = man_loi(goc, '/khong-co-trang-nay', 404)
        for d in ('/cu', '/cu?gd=1', '/moi', '/thu-3d', '/ban-viec.html', '/ban-viec-b24.html'):
            man_loi(goc, d, 404)
        loi_json(goc, '/api/khong-co', 404, {'loi': 'Không có trang này.'})
    return c


def test_W_021_ban_nay_hong_van_trang_moi(t=None):
    """W-021, M25 loại (c) (chỗ web #3): phần riêng của bàn quá 500.000 byte, JSON hỏng hay thiếu tên: vẫn trang mới, và Bàn Việc báo phần
    riêng hỏng (phần Drive báo rõ, FR-006)."""
    import suc_khoe
    with ban_thu() as goc:
        tm = giao_dien.S['thu_muc']
        for ten, noi in (('quá 500.000 byte', json.dumps({'ten': 'NhanvienD', 'giao_dien': 'moi', 'dem': 'x' * 500001})), ('JSON hỏng', '{"ten": "NhanvienD",'),
                         ('thiếu tên', json.dumps({'giao_dien': 'moi'}))):
            viet(os.path.join(tm, '_hop-thu', 'ban-nay.json'), noi)
            for d in TRANG:
                b = trang_moi(goc, d)
            if not suc_khoe.ban_nay_hong(tm):
                raise AssertionError('W-021: phần riêng của bàn %s mà Bàn Việc không báo hỏng (FR-006)' % ten)
    return chu_man(b)


def test_H_030_cua_so_rieng_vua_man_hinh(t=None):
    """H-030, M25 (P10): cửa sổ ứng dụng riêng của Edge hay Chrome, không thanh địa chỉ, cỡ min(1360x900, vùng làm việc), mở đường / (trang mới)."""
    if not hasattr(giao_dien, 'vung_lam_viec'):
        raise AssertionError('H-030, P10: giao_dien chưa có vung_lam_viec(): cửa sổ luôn 1360x900, máy màn nhỏ bị tràn')
    g = tempfile.mkdtemp(dir=TMP)
    exe = os.path.join(g, r'Microsoft\Edge\Application\msedge.exe')
    viet(exe, '')
    goi = []
    sp = types.SimpleNamespace(Popen=lambda lenh, **k: goi.append(lenh))
    for vung, mong in (((1280, 680), '1280,680'), ((1920, 1040), '1360,900'), ((1366, 1040), '1360,900'), (None, '1360,900')):
        del goi[:]
        with doi_env(**{'ProgramFiles(x86)': g, 'ProgramFiles': None, 'LOCALAPPDATA': None}), doi(giao_dien, vung_lam_viec=lambda: vung, subprocess=sp):
            ok = giao_dien._mo_url('http://127.0.0.1:8766/')
        if not ok or len(goi) != 1 or goi[0][0] != exe or '--app=http://127.0.0.1:8766/' not in goi[0] or '--window-size=' + mong not in goi[0]:
            raise AssertionError('H-030: vùng làm việc %r phải mở cửa sổ ứng dụng cỡ %s; lệnh %r' % (vung, mong, goi))
    with ban_thu() as goc:
        return chu_man(trang_moi(goc, '/'))


def test_H_031_khong_edge_chrome(t=None):
    """H-031, M25: máy không có Edge hay Chrome: trình duyệt mặc định mở đường / của Bàn Việc, và đường đó là trang mới (không trang cũ)."""
    g, mo = tempfile.mkdtemp(dir=TMP), []
    with doi_env(**{'ProgramFiles(x86)': g, 'ProgramFiles': g, 'LOCALAPPDATA': g}), \
            doi(giao_dien, webbrowser=types.SimpleNamespace(open=lambda u, *a, **k: mo.append(u) or True)):
        ok = giao_dien._mo_url('http://127.0.0.1:8766/')
    if not ok or mo != ['http://127.0.0.1:8766/']:
        raise AssertionError('H-031: không có Edge hay Chrome thì mở trình duyệt mặc định ở đường /: %r' % mo)
    with ban_thu() as goc:
        return chu_man(trang_moi(goc, '/'))


def giu_khoa(nen):
    """khoi_dong._main_giu_khoa khi Bàn Việc đang trực ở cổng đầu (bấm đúp lần nữa, hay tự chạy lúc bật máy): trả (mã, các lần nhờ mở cửa sổ)."""
    import khoi_dong
    nho = []
    with doi(khoi_dong, doc_ket_qua_luot=lambda: None, tiep_quan=lambda nen: False), doi(khoi_dong.gat, xoa_tam=lambda *a, **k: None), \
            doi(giao_dien, dang_chay=lambda cong=giao_dien.CONG: cong == giao_dien.CONG, mo_cua_so=lambda cong=giao_dien.CONG, man='': nho.append(cong)):
        return khoi_dong._main_giu_khoa(nen), nho


def test_H_032_bam_lan_nua_dua_cua_so_len(t=None):
    """H-032, M25 (điểm tốt FR-004, cần FR-036): bấm đúp lần nữa khi Bàn Việc đang chạy thì chỉ đưa cửa sổ đang mở lên, không mở cửa sổ thứ hai,
    không chạy Bàn Việc thứ hai. Trang mới mở với tiêu đề bắt đầu "Bàn Việc" để tìm thấy cửa sổ."""
    kq, nho = giu_khoa(False)
    if kq != 0 or nho != [giao_dien.CONG]:
        raise AssertionError('H-032: Bàn Việc đang trực thì tiến trình mới chỉ nhờ mở cửa sổ một lần rồi thoát: %r %r' % (kq, nho))
    len_, mo = [], []
    with doi(giao_dien, tim_cua_so=lambda: 4242, dua_len=len_.append, _mo_url=lambda u: mo.append(u) or True):
        giao_dien.mo_cua_so(giao_dien.CONG)
    if len_ != [4242] or mo:
        raise AssertionError('H-032: cửa sổ đang mở phải được đưa lên, không mở thêm: đưa lên %r, mở %r' % (len_, mo))
    with ban_thu() as goc:
        b = trang_moi(goc, '/')
    if not re.search(r'<title>\s*Bàn Việc', b):
        raise AssertionError('H-032: trang mới phải mở với tiêu đề bắt đầu bằng "Bàn Việc" (tim_cua_so tìm theo tiêu đề)')
    return chu_man(b)


def test_H_033_tu_chay_khong_mo_cua_so(t=None):
    """H-033, M25 (FR-030): tự chạy lúc bật máy (--nen) không mở cửa sổ; chỉ khay."""
    kq, nho = giu_khoa(True)
    if kq != 0 or nho:
        raise AssertionError('H-033: chạy nền thì không mở cửa sổ: %r %r' % (kq, nho))
    return 'Bàn Việc chạy nền, không mở cửa sổ.'


CA_DUONG = (('W-001', test_W_001_moi_ca_mot_trang_moi), ('W-004', test_W_004_thu_vien_cuc_bo), ('W-005', test_W_005_thieu_tep_giao_dien),
            ('W-006', test_W_006_khong_duoc_phep), ('W-007', test_W_007_khong_co_trang), ('W-021', test_W_021_ban_nay_hong_van_trang_moi),
            ('H-030', test_H_030_cua_so_rieng_vua_man_hinh), ('H-031', test_H_031_khong_edge_chrome), ('H-032', test_H_032_bam_lan_nua_dua_cua_so_len),
            ('H-033', test_H_033_tu_chay_khong_mo_cua_so), ('H-036', test_H_036_thieu_tep_ra_m24), ('H-037', test_H_037_host_la_ra_m24))
for _ma, _ham in CA_DUONG:
    K.dang_ky_ca(_ma, K.mot_lan(_ham))


class B24DuongVeCu(unittest.TestCase):
    """Mỗi chỗ trong bảng "Đường về giao diện cũ" ở gốc PR có một ca, tên ca mang số chỗ (T080)."""

    # ---- phần web ----
    def test_duong_ve_web_01_chon_trang(self):
        test_W_001_moi_ca_mot_trang_moi()

    def test_duong_ve_web_02_cu(self):
        with ban_thu() as goc:
            for d in ('/cu', '/cu?x=1', '/cu/'):
                man_loi(goc, d, 404)

    def test_duong_ve_web_03_ban_nay_hong(self):
        test_W_021_ban_nay_hong_van_trang_moi()

    def test_duong_ve_web_04_05_06_khoa_cap_nhat(self):
        """/api/state, /api/ho-so báo khoá hay có bản mới: lời /api như main, trang tự lo trong cùng trang, không lệnh nào sang đường cũ."""
        with ban_thu(dang_nhap=False) as goc:
            khong_duong_cu(trang_moi(goc, '/'), 'chưa đăng nhập')
            self.assertTrue(loi_json(goc, '/api/state', 200)['tram']['khoa']['can'])
            loi_json(goc, '/api/ho-so', 401, giao_dien.CHUA_VAO, phuong='POST', than=b'{}', dau=X_TRAM)
        with ban_thu() as goc:
            giao_dien.S['ban_moi'] = True                # ban_thu trả lại giao_dien.S khi xong
            for d in TRANG:
                khong_duong_cu(trang_moi(goc, d), 'có bản mới')
            self.assertTrue(loi_json(goc, '/api/state', 200)['tram']['ban_moi'])
            self.assertNotEqual(lay(goc.rstrip('/') + '/api/ho-so', phuong='POST', than=b'{}', dau=X_TRAM)[0], 409)   # B60: có bản mới không chặn lệnh

    def test_duong_ve_web_07_xem_viec(self):
        with ban_thu() as goc:
            b = trang_moi(goc, '/')
        khong_duong_cu(b, 'ô trợ lý')
        self.assertIn('id="bv-hoi-o"', b, 'ô Hỏi trợ lý nằm ngay trong trang (B45), không mở trang hay cửa sổ khác')

    def test_duong_ve_web_08_so_do_van_phong(self):
        with ban_thu() as goc:
            b = trang_moi(goc, '/')
        khong_duong_cu(b, 'trang chính')              # B45: màn Sơ đồ văn phòng đã bỏ theo lệnh chủ; trang không còn lối nào sang trang điều hành
        self.assertNotIn('giao diện cũ', chu_man(b))
        self.assertNotIn('<script src', b, 'trang là một tệp, không nạp cảnh 3D hay thư viện nào')

    def test_duong_ve_web_09_dang_xuat(self):
        with ban_thu() as goc:
            trang_moi(goc, '/')
            loi_json(goc, '/api/dang-xuat', 200, phuong='POST', than=b'{}', dau=X_TRAM)
            khong_duong_cu(trang_moi(goc, '/'), 'sau đăng xuất')
            self.assertTrue(loi_json(goc, '/api/state', 200)['tram']['khoa']['can'], 'đăng xuất xong là màn khoá của trang mới')

    def test_duong_ve_web_10_khoa_mat_khau_cap_nhat(self):
        with ban_thu(dang_nhap=False) as goc:
            b = trang_moi(goc, '/')
        for c in ("ten:'khoa'", "'doi-mat-khau'", 'id="bv-moi"', 'ban_moi'):       # B45: màn khoá, đặt mật khẩu; B60: dải bản mới thay màn chặn cập nhật
            self.assertIn(c, b, 'màn khoá, đặt mật khẩu, dải cập nhật nằm trong trang mới')

    def test_duong_ve_web_11_ver_tu_trang_moi(self):
        """Khoá đổi hay ver đổi thì trang tải lại ở đường đang mở (/, trang mới); ver lấy giờ sửa ban-viec.html (C7)."""
        web = tempfile.mkdtemp(dir=TMP)
        for t, luc in (('ban-viec.html', 1500000000), ('index.html', 1000000000)):
            shutil.copyfile(os.path.join(HERE, t), os.path.join(web, t))
            os.utime(os.path.join(web, t), (luc, luc))
        with ban_thu() as goc, doi_env(TRAM_WEB=web):
            self.assertEqual(loi_json(goc, '/api/state', 200)['tram']['ver'], 1500000000, 'ver phải lấy từ ban-viec.html')

    def test_duong_ve_web_12_gd_moi(self):
        with ban_thu() as goc:
            b = trang_moi(goc, '/')
        self.assertNotIn('gd-moi', b)
        khong_duong_cu(b, 'trang mới')

    def test_duong_ve_web_13_ban_ke_toan(self):
        with ban_thu(bo='du-man') as goc:
            for d in TRANG:
                trang_moi(goc, d)
            loi_json(goc, '/api/ke-toan', 200)
        with ban_thu(bo='chua-chuyen') as goc:
            loi_json(goc, '/api/ke-toan', 403, giao_dien.KHONG_KT)

    def test_duong_ve_web_14_mo_tu_khay_hay_exe(self):
        mo, luc = [], giao_dien._MO['luc']
        try:
            with doi(khoa, ma_vao=lambda: 'ma-thu'), doi(giao_dien, _mo_url=lambda u: mo.append(u) or True):
                giao_dien.mo_tai_day('')
                giao_dien.mo_tai_day('may-nay')
        finally:
            giao_dien._MO['luc'] = luc
        self.assertEqual([urllib.parse.urlsplit(u).path for u in mo], ['/', '/'])
        with ban_thu() as goc:
            trang_moi(goc, '/?vao=ma-khong-dung')
        test_H_030_cua_so_rieng_vua_man_hinh()
        test_H_032_bam_lan_nua_dua_cua_so_len()
        test_H_033_tu_chay_khong_mo_cua_so()

    def test_duong_ve_web_15_thieu_tep(self):
        test_W_005_thieu_tep_giao_dien()

    # ---- phần hộp thoại (mọi ca hỏi con_co() trước: còn cờ thì hỏng ngay, không chạy Tk hay messagebox cũ) ----
    def test_duong_ve_hop_01_bao(self):
        con_co()
        import hop
        import khoi_dong
        import test_b24_hop as th
        ve = th.Ve()
        with doi(hop, _ve=ve, _mb=lambda c: None, _log=lambda c: None):
            khoi_dong.bao('Lời thử.')
        self.assertEqual(ve.loai(), ['bao'])

    def test_duong_ve_hop_02_hoi_co(self):
        con_co()
        import builtins
        import hop
        import khoi_dong
        import test_b24_hop as th
        ve = th.Ve(tra=0)
        with doi(hop, _ve=ve, _mb=lambda c: None, _log=lambda c: None):
            self.assertTrue(khoi_dong.hoi_co('Hỏi thử?'))
        self.assertEqual(ve.loai(), ['hoi'])
        with doi(hop, _ve=th.Ve(loi=True), _mb=lambda c: None, _log=lambda c: None), doi(builtins, input=self.khong_hoi):
            self.assertFalse(khoi_dong.hoi_co('Hỏi thử?'), 'Tk hỏng thì là Không, không hỏi ở dòng lệnh')

    def test_duong_ve_hop_03_chon_mot(self):
        con_co()
        import hop
        import khoi_dong
        import test_b24_hop as th
        ve = th.Ve(tra=1)
        with doi(hop, _ve=ve, _mb=lambda c: None, _log=lambda c: None):
            self.assertEqual(khoi_dong.chon_mot('Chọn thư mục', ['a', 'b']), 'b')
        self.assertEqual(ve.loai(), ['chon'])

    def test_duong_ve_hop_04_xin_noi(self):
        """B43: cửa sổ nối máy (M30) và cửa sổ chờ đồng bộ gỡ cùng Syncthing; cai_dat không còn đường nào tới chúng."""
        con_co()
        import khoi_dong
        self.assertEqual([t for t in ('xin_noi', 'cho_dong_bo', 'thu_muc_syncthing') if hasattr(khoi_dong, t)], [])

    def test_duong_ve_hop_05_chon_thu_muc(self):
        """Hộp chọn thư mục của Windows giữ (loại b); Tk hỏng thì báo bằng hộp tự vẽ rồi trả rỗng, không hỏi ở dòng lệnh."""
        con_co()
        import builtins
        import hop
        import khoi_dong
        import test_b24_hop as th
        ve = th.Ve()
        with doi(hop, _ve=ve, _mb=lambda c: None, _log=lambda c: None), doi(khoi_dong, _tk=lambda: (None, None, None)), \
                doi(builtins, input=self.khong_hoi):
            self.assertEqual(khoi_dong.chon_thu_muc('Chọn thư mục làm việc'), '')
        self.assertEqual(ve.loai(), ['bao'])
        self.assertIn(th.CHON_LOI, th.chu_hop(ve.ds[0][1]))

    def test_duong_ve_hop_06_khay_hoi_thoat(self):
        con_co()
        import test_b24_khay as tk
        tk.test_H_043_H_044_H_091_hoi_thoat()

    def test_duong_ve_hop_07_khay_chu(self):
        con_co()
        import test_b24_khay as tk
        tk.test_H_039_H_040_H_041_H_042_H_047_H_094_chu_khay()

    def test_duong_ve_hop_08_khong_hoi_o_dong_lenh(self):
        """BanViec.exe đóng gói --windowed không có dòng lệnh: không còn input() nào trong tram/ (H-025)."""
        ra = []
        for p in sorted(glob.glob(os.path.join(GOC, 'tram', '*.py'))):
            with open(p, encoding='utf-8') as f:
                for n in ast.walk(ast.parse(f.read())):
                    if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'input':
                        ra.append('%s:%d' % (os.path.basename(p), n.lineno))
        self.assertEqual(ra, [])

    def test_duong_ve_hop_09_trang_json_tho(self):
        con_co()
        test_H_036_thieu_tep_ra_m24()
        test_H_037_host_la_ra_m24()

    def test_duong_ve_hop_10_the_trinh_duyet(self):
        con_co()
        test_H_031_khong_edge_chrome()

    def test_duong_ve_hop_11_bieu_tuong(self):
        con_co()
        kiem_dong_goi()

    def test_duong_ve_hop_12_python_chon_trang_cu(self):
        con_co()
        self.assertEqual([d for d, (t, _) in giao_dien.TEP.items() if t != 'ban-viec.html' and t.endswith('.html')], [],
                         'không đường nào phục vụ trang khác trang mới')
        self.assertEqual(sorted(d for d, (t, _) in giao_dien.TEP.items() if t == 'ban-viec.html'), ['/', '/index.html'])
        self.assertFalse(hasattr(giao_dien, 'trang_dau'), 'không còn hàm chọn trang theo đăng nhập, quyền')

    @staticmethod
    def khong_hoi(*a):
        raise AssertionError('Bàn Việc hỏi ở dòng lệnh (input): BanViec.exe không có dòng lệnh')

    # ---- các ca thêm của T080 ----
    def test_them_loi_api_van_la_json(self):
        with ban_thu() as goc:
            loi_json(goc, '/api/khong-co', 404, {'loi': 'Không có trang này.'})
            loi_json(goc, '/api/state', 403, KHONG_PHEP, host=HOST_LA)
            loi_json(goc, '/api/xin', 403, KHONG_PHEP, phuong='POST', than=b'{}', dau={'Content-Type': 'application/json'})
        with ban_thu(bo='chua-chuyen') as goc:
            loi_json(goc, '/api/ke-toan', 403, giao_dien.KHONG_KT)
        with ban_thu(dang_nhap=False) as goc:
            loi_json(goc, '/api/tt', 401, giao_dien.CHUA_VAO)
            loi_json(goc, '/api/khong-co', 401, giao_dien.CHUA_VAO)

    def test_them_moi_khong_co_host_la_ra_m24(self):
        test_W_007_khong_co_trang()
        test_W_006_khong_duoc_phep()

    def test_them_tram_web_chi_trang_cu(self):
        web = tempfile.mkdtemp(dir=TMP)
        shutil.copyfile(os.path.join(HERE, 'index.html'), os.path.join(web, 'index.html'))
        viet(os.path.join(web, 'ban-viec.html'), '<!doctype html><html><head><meta charset="utf-8"><title>Bàn Việc</title></head><body>cũ</body></html>')
        with ban_thu() as goc, doi_env(TRAM_WEB=web), ghi_log():
            for d in TRANG:
                man_loi(goc, d, 404)

    def test_them_chay_tu_ma_nguon(self):
        """Chạy từ mã nguồn, thư mục web là van-phong (cạnh trang điều hành): / và /index.html là trang mới, /cu là M24 (FR-007; E25)."""
        with doi_env(TRAM_WEB=None), ban_thu(trang=False) as goc:
            self.assertEqual(os.path.normcase(os.path.abspath(giao_dien.thu_muc_web())), os.path.normcase(HERE))
            for d in TRANG:
                trang_moi(goc, d)
            man_loi(goc, '/cu', 404)

    def test_them_tep_giao_dien_no_store(self):
        test_W_004_thu_vien_cuc_bo()

    def test_them_dong_goi(self):
        kiem_dong_goi()


class B24BanViecMay(unittest.TestCase):
    """Phần ngoài trang của các màn cũ (tệp test_b24_man_*.py đã xoá ở B45): Bàn Việc trên máy vẫn làm đúng như trước."""

    def test_ten_vai_p18(self):
        """P18: tên vai lấy từ dòng tiêu đề đầu của vai/<mã>/VAI.md; trùng mã, thiếu tệp hay mã lạ thì rỗng; không quá 60 ký tự."""
        with tempfile.TemporaryDirectory() as d:
            for ma, chu_vai in (('ke-toan', '# Kế toán\n\nLàm sổ.'), ('kho', '# kho\n'), ('rong', ''), ('dai', '# ' + 'Ế' * 200)):
                viet(os.path.join(d, 'vai', ma, 'VAI.md'), chu_vai)
            self.assertEqual(giao_dien.ten_vai(d, 'ke-toan'), 'Kế toán')
            self.assertEqual(giao_dien.ten_vai(d, 'kho'), '')
            self.assertEqual(giao_dien.ten_vai(d, 'rong'), '')
            self.assertLessEqual(len(giao_dien.ten_vai(d, 'dai')), 60)
            for sai in ('../x', 'khong-co', ''):
                self.assertEqual(giao_dien.ten_vai(d, sai), '')
            self.assertEqual(giao_dien.ten_vai('', 'ke-toan'), '')

    def test_H_090_chi_cho_chung_khong_syncthing(self):
        """Chỉ thư mục chung sai: lời báo bằng lời thường, không nhắc tên phần mềm đồng bộ hay tên tệp trạng thái."""
        import khoi_dong
        with tempfile.TemporaryDirectory() as d:
            loi = []
            for duong in (os.path.join(d, 'khong-co'), d):
                with self.assertRaises(ValueError) as e:
                    khoi_dong.nhan_chung(duong)
                loi.append(str(e.exception))
            self.assertFalse([x for x in loi if 'Syncthing' in x or 'trang-thai.json' in x], loi)
            self.assertTrue(loi[0].startswith('Không thấy thư mục đó trên máy này.'), loi)

    def test_H_059_gui_toi_giu_nguyen(self):
        """Mục "Gửi tới" của Windows vẫn có: hộp gửi và lối vào từ menu chuột phải."""
        import hop_gui
        import khoi_dong
        self.assertTrue(callable(getattr(hop_gui.HopGui, 'menu_gui_toi', None)) and callable(getattr(khoi_dong, 'gui_len_tu_menu', None)))

    def test_H_053_H_055_tu_thay_ngam(self):
        """Bàn Việc tự thay bản mới khi người dùng không ngồi máy và không có việc đang làm; thay không được thì báo bằng lời thường, không thoát."""
        import khoi_dong
        d = tempfile.mkdtemp(dir=TMP)
        self.assertFalse(khoi_dong.dang_lam_viec(d))
        viet(os.path.join(d, tram.HOP_THU, 'dang-lam', 'claude-1', 'viec.md'), 'x')
        self.assertTrue(khoi_dong.dang_lam_viec(d))
        nguon = inspect.getsource(khoi_dong)
        tu = inspect.getsource(khoi_dong.tu_cap_nhat)
        self.assertTrue('da_ranh(thu_muc)' in tu and re.search(r"if now - S\.get\('xem_luc', 0\) > 30:", tu), 'H-053: chỉ thay ngầm khi bàn rảnh; cửa sổ mở thì theo B60')
        self.assertIn('dang_lam_viec(thu_muc) is False', inspect.getsource(khoi_dong.da_ranh))
        self.assertTrue(re.search(r"if p and cap_nhat\(p, nen\):", nguon), 'H-054')
        ra = io.StringIO()
        with contextlib.redirect_stdout(ra):
            self.assertFalse(khoi_dong.cap_nhat(os.path.join(d, 'khong-co-ban-moi.exe'), True))
        self.assertIn("print('Không cập nhật được Bàn Việc: %s' % e)", inspect.getsource(khoi_dong.cap_nhat))

    def test_loi_api_bang_loi_thuong(self):
        """H-074, H-078, W-017, W-018: lời báo của /api là lời thường. Đường dẫn hệ thống kèm theo do trang cắt (HM.loiDoc; bài ở B24TrangKhoa)."""
        def loi(goc, duong, than):
            return json.loads(lay(goc.rstrip('/') + duong, phuong='POST', than=json.dumps(than).encode('utf-8'), dau=X_TRAM)[2]).get('loi', '')
        with ban_thu(bo='du-man') as goc:
            self.assertIn('là chương trình hay kịch bản chạy được', loi(goc, '/api/mo', {'ten': 'chay-thu.exe'}))
            x = loi(goc, '/api/mo', {'ten': 'khong-co-file-nay.pdf'})
            self.assertTrue(x.startswith('Không mở được.'), x)
            self.assertEqual(loi(goc, '/api/khong-co-lenh-nay', {}), 'Không có lệnh này.')
            self.assertEqual(loi(goc, '/api/mo', []), 'Yêu cầu không đọc được.')


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
class B24KhungTrinhDuyet(unittest.TestCase):

    def test_tai_xong_cho_api_state_ve_roi_moi_doc(self):
        """Review B24-1b PHẢI SỬA 1: trang vẽ trạng thái sau khi /api/state trả lời, tức sau sự kiện load. Khung (den, tai_lai) phải chờ lời trả đó
        rồi mới cho ca đọc, kể cả khi máy chủ trả chậm; không thì ca đọc chữ có sẵn trong HTML."""
        self.assertTrue(K.trinh_duyet(), 'CI thiếu Chrome hay Edge: bài trình duyệt B24 HỎNG, chỉ bỏ qua khi KIEM_GIAO_DIEN=0')

        class Cham(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                if self.path == '/api/state':
                    time.sleep(1.5)
                    b = json.dumps({'chu': 'đã về'}).encode('utf-8')
                    kieu = 'application/json'
                else:
                    b = ("<!doctype html><html><head><meta charset='utf-8'></head><body><p id='x'>chưa rõ</p><script>"
                         "fetch('/api/state').then(function(r){return r.json()}).then(function(j){document.getElementById('x').textContent=j.chu})"
                         "</script></body></html>").encode('utf-8')
                    kieu = 'text/html; charset=utf-8'
                self.send_response(200)
                self.send_header('Content-Type', kieu)
                self.send_header('Content-Length', str(len(b)))
                self.end_headers()
                self.wfile.write(b)
        sv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Cham)
        threading.Thread(target=sv.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True).start()
        self.addCleanup(lambda: (sv.shutdown(), sv.server_close()))
        td = K.TrinhDuyet('thuong', '1366x768')
        try:
            td.den('http://127.0.0.1:%d/' % sv.server_address[1])
            self.assertEqual(td.tinh("document.getElementById('x').textContent"), 'đã về', 'den() về trước khi trang vẽ lời /api/state')
            td.tai_lai()
            self.assertEqual(td.tinh("document.getElementById('x').textContent"), 'đã về', 'tai_lai() về trước khi trang vẽ lời /api/state')
        finally:
            td.dong()


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
class B24TrangKhoa(unittest.TestCase):

    def test_trang_that_chua_dang_nhap(self):
        """Trang thật (không móc thử) lúc chưa đăng nhập: chỉ có màn khoá, ô Hỏi trợ lý và nút Thêm ẩn, không mở được màn nào khác; /api từ chối
        bằng lời thường; mật khẩu sai thì có lời dặn và ô được xoá; mật khẩu đúng thì trang tải lại vào trang chính. Vào rồi: lời báo của Bàn Việc
        trên máy có kèm đường dẫn thì trang cắt đường dẫn trước khi hiện."""
        self.assertTrue(K.trinh_duyet(), 'CI thiếu Chrome hay Edge: bài trình duyệt B24 HỎNG, chỉ bỏ qua khi KIEM_GIAO_DIEN=0')
        goc = K.ban_viec_thu(self, bo='du-man', dang_nhap=False, trang=False)
        ma, _, b = lay(goc)
        self.assertEqual(ma, 200)
        self.assertNotIn('__bvThu', b, 'trang thật không mang móc thử')
        self.assertEqual(json.loads(lay(goc.rstrip('/') + '/api/mo', phuong='POST', than=b'{"ten":"a.pdf"}', dau=X_TRAM)[2]),
                         {'loi': 'Chưa đăng nhập. Mở lại cửa sổ Bàn Việc rồi gõ mật khẩu.', 'khoa': True})
        td = K.TrinhDuyet('thuong', '1366x768')
        self.addCleanup(td.dong)

        def cho(js, han=8):
            het = time.time() + han
            while not td.tinh('!!(' + js + ')'):
                self.assertLess(time.time(), het, 'chờ quá %d giây: %s' % (han, js))
                time.sleep(0.05)
        td.den(goc)
        cho("document.querySelector('#hm-chinh .m-khoa #k-mk')")
        self.assertTrue(td.tinh("document.getElementById('bv-hoi').hidden&&document.getElementById('bv-them-o').hidden&&document.getElementById('hm-man').hidden"))
        self.assertEqual(td.tinh("[].map.call(document.querySelectorAll('#hm-chinh button[type=submit]'),function(b){return b.textContent}).join('|')"), 'Đăng nhập')
        self.assertTrue(td.tinh("document.title.indexOf('Bàn Việc')===0"), td.tinh('document.title'))
        td.tinh("location.hash='#/man/viec'")                      # đang khoá thì không mở được màn nào khác
        self.assertTrue(td.tinh("new Promise(function(r){setTimeout(function(){r(document.getElementById('hm-man').hidden)},150)})"))
        td.tinh("document.getElementById('k-mk').value='sai-mat-khau-1';document.querySelector('#k-f [type=submit]').click()")
        cho("!document.getElementById('k-loi').hidden")
        self.assertIn('Mật khẩu không đúng', td.tinh("document.getElementById('k-loi').textContent"))
        self.assertEqual(td.tinh("document.getElementById('k-mk').value"), '')
        td.tinh("document.getElementById('k-mk').value=%s;document.querySelector('#k-f [type=submit]').click()" % json.dumps(K.MK_MAU))
        cho("document.querySelector('#hm-chinh .m-chinh')&&!document.getElementById('bv-hoi').hidden", 15)
        x = td.tinh("HM.api.lam('mo',{ten:'khong-co-file-nay.pdf'}).then(function(j){return HM.loiDoc(j.loi)})")      # H-078 (FR-022): trang cắt đường dẫn hệ thống khỏi lời báo
        self.assertTrue(x.startswith('Không mở được.') and not re.search(r'[A-Za-z]:[\\/]|Tai-lieu-nhan|/tmp/|\\\\', x), x)
        giao_dien.S['ban_moi'] = True                              # H-051 (B60): có bản mới thì dải nhẹ trên cùng, trang chính vẫn dùng được, không đòi mật khẩu
        td.tinh("HM.api.hoiNgay().then(function(){return 1})")     # ban_viec_thu trả lại giao_dien.S khi xong
        cho("!document.getElementById('bv-moi').hidden")
        self.assertEqual(td.tinh("[].map.call(document.querySelectorAll('#bv-moi button'),function(b){return b.textContent}).join('|')"), 'Cập nhật ngay|Để sau')
        self.assertTrue(td.tinh("!!document.querySelector('#hm-chinh .m-chinh')&&!document.getElementById('bv-hoi').hidden"), 'dải không che trang chính')
        td.tinh("document.querySelector('#bv-moi [data-lam=de-sau]').click()")
        cho("document.getElementById('bv-moi').hidden")
        self.assertEqual(td.loi, [])


# Sổ ca khung.CA: điểm tốt FR-004 có bài ở tệp này (tests/mau-giao-dien/diem-tot.txt, test_b24_diem_tot)
for _ma, _ham in (('H-051', B24TrangKhoa.test_trang_that_chua_dang_nhap), ('H-053', B24BanViecMay.test_H_053_H_055_tu_thay_ngam),
                  ('H-074', B24BanViecMay.test_loi_api_bang_loi_thuong)):
    K.dang_ky_ca(_ma, _ham)


if __name__ == '__main__':
    unittest.main()
