# -*- coding: utf-8 -*-
"""B24-7 (T086): M32 biểu tượng mới (FR-042). BanViec.exe và Cai-Ban-Viec.exe đóng kèm van-phong/vendor/ban-viec.ico (dựng từ token màu
của dna.css bằng cong-cu/bieu-tuong.py); lối tắt Desktop "Bàn Việc" và biểu tượng ở khay lấy biểu tượng từ exe. Hai lối tắt mở thư mục
("Gửi lên máy chủ", "Thư mục của tôi") giữ biểu tượng thư mục của Windows, tên, đích, chỗ (analyze-2 F28).

Ca của các dòng H-010, H-011, H-038, H-062, H-063 đăng ký vào khung.CA (mỗi ID một ca), chạy ngoài trình duyệt, trả chữ đọc được.
Bài không dựng exe (cần PyInstaller): đọc lệnh dựng trong tram/dong_goi.py và chạy các hàm viết lối tắt với bộ ghi thay trong tiến trình.
"""
import contextlib
import importlib.util
import re
import struct
import types

from khung import *  # noqa: F401,F403
import khung as K

ICO = os.path.join(HERE, 'vendor', 'ban-viec.ico')
CONG_CU = os.path.join(GOC, 'cong-cu', 'bieu-tuong.py')
CO_CAN = {16, 32, 48, 256}


def setUpModule():
    getattr(K, 'bat_dau_b24', lambda: None)()


def bieu_tuong():
    sp = importlib.util.spec_from_file_location('bieu_tuong', CONG_CU)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def doc_ico(p=ICO):
    """[(cỡ, kiểu 'png' hay 'dib', bpp)] của các ảnh trong tệp .ico; sai dạng thì AssertionError."""
    with open(p, 'rb') as f:
        d = f.read()
    if d[:4] != b'\x00\x00\x01\x00':
        raise AssertionError('ban-viec.ico không phải tệp biểu tượng')
    n = struct.unpack('<H', d[4:6])[0]
    ra = []
    for i in range(n):
        w, h, _, _, _, bpp, size, off = struct.unpack('<BBBBHHII', d[6 + 16 * i:22 + 16 * i])
        anh = d[off:off + size]
        if len(anh) != size:
            raise AssertionError('ảnh %d của ban-viec.ico bị cắt' % i)
        ra.append((w or 256, 'png' if anh[:4] == b'\x89PNG' else 'dib' if anh[:4] == b'(\x00\x00\x00' else '?', bpp))
    return ra


def nguon(tep):
    with open(os.path.join(GOC, 'tram', tep), encoding='utf-8') as f:
        return f.read()


def lenh_dung():
    """Hai lệnh dựng của tram/dong_goi.py: (lệnh dựng Cai-Ban-Viec.exe, lệnh dựng BanViec.exe), mỗi lệnh là chữ nguồn của lời gọi PyInstaller."""
    s = nguon('dong_goi.py')
    ds = re.findall(r"subprocess\.call\(\[sys\.executable, '-m', 'PyInstaller'.*?\]\)", s, re.S)
    if len(ds) != 2:
        raise AssertionError('tram/dong_goi.py phải có đúng hai lệnh dựng PyInstaller, thấy %d' % len(ds))
    cai = [x for x in ds if "'Cai-Ban-Viec'" in x]
    ban = [x for x in ds if "'BanViec'" in x]
    if len(cai) != 1 or len(ban) != 1:
        raise AssertionError('không nhận ra lệnh dựng Cai-Ban-Viec.exe và BanViec.exe')
    if not re.search(r"^ICO = os\.path\.join\(VP, 'vendor', 'ban-viec\.ico'\)", s, re.M):
        raise AssertionError('tram/dong_goi.py: ICO phải trỏ van-phong/vendor/ban-viec.ico')
    return cai[0], ban[0]


def co_icon(lenh, ten):
    if "'--icon', ICO" not in lenh:
        raise AssertionError('%s dựng không có biểu tượng mới (--icon ban-viec.ico, FR-042)' % ten)
    co = [n for n, kieu, bpp in doc_ico()]
    if not CO_CAN <= set(co):
        raise AssertionError('ban-viec.ico thiếu cỡ %s' % sorted(CO_CAN - set(co)))


@contextlib.contextmanager
def doi_ham(obj, ten, ham):
    cu = getattr(obj, ten)
    setattr(obj, ten, ham)
    try:
        yield
    finally:
        setattr(obj, ten, cu)


# ---------------- ca theo dòng bảng kê (khung.CA): ca ngoài trình duyệt, trả chữ đọc được ----------------
def test_H_010_ban_viec_exe(t=None):
    """H-010: BanViec.exe dựng với biểu tượng mới; lối tắt Desktop "Bàn Việc" giữ tên, chỗ (Desktop), trỏ exe và lấy biểu tượng số 0 của exe."""
    _, ban = lenh_dung()
    co_icon(ban, 'BanViec.exe')
    import may_cai                      # B43: syncthing_kem đổi tên thành may_cai
    if may_cai.TEN_LOI_TAT != 'Bàn Việc.lnk':
        raise AssertionError('lối tắt Desktop phải giữ tên "Bàn Việc" (FR-042): %r' % may_cai.TEN_LOI_TAT)
    cai = nguon('cai_mot_tep.py')
    if 'loi_tat = os.path.join(desk, sk.TEN_LOI_TAT)' not in cai or 'may.viet_loi_tat(loi_tat, exe)' not in cai:
        raise AssertionError('tệp cài phải đặt lối tắt "Bàn Việc" trên Desktop, trỏ BanViec.exe')
    import hop_gui
    import lo_drive
    goi = []
    with doi_ham(hop_gui, 'lnk', lambda p, dich, doi_so='': goi.append((p, dich, doi_so))):
        lo_drive.MayWindows.viet_loi_tat(None, 'Bàn Việc.lnk', 'BanViec.exe')
    if goi != [('Bàn Việc.lnk', 'BanViec.exe', '')]:
        raise AssertionError('lối tắt "Bàn Việc" viết qua hop_gui.lnk(p, exe): %r' % goi)
    if not re.search(r'goi\(sl, 17, dich, 0,', nguon('hop_gui.py')):
        raise AssertionError('hop_gui.lnk phải đặt biểu tượng của lối tắt là biểu tượng số 0 của đích (SetIconLocation)')
    return 'BanViec.exe: biểu tượng mới. Lối tắt Desktop "Bàn Việc" giữ tên, chỗ; biểu tượng lấy từ exe.'


def test_H_011_tep_cai(t=None):
    """H-011: tệp cài Cai-Ban-Viec.exe dựng với biểu tượng mới."""
    cai, _ = lenh_dung()
    co_icon(cai, 'Cai-Ban-Viec.exe')
    return 'Tệp cài: biểu tượng mới.'


def test_H_038_khay(t=None):
    """H-038: biểu tượng ở khay là biểu tượng mới: tệp ban-viec.ico đóng kèm exe, lấy đúng cỡ nhỏ của máy (B54); tệp vắng thì lấy
    biểu tượng số 0 của chính exe đang chạy (ExtractIconW)."""
    s = nguon('khay.py')
    if "'thuong': 'ban-viec.ico'" not in s or 'LoadImageW(None, tep_bieu_tuong(k), 1, co, co, 0x10)' not in s:
        raise AssertionError('khay phải nạp ban-viec.ico đóng kèm exe ở cỡ biểu tượng nhỏ của máy')
    if not re.search(r"bt\['thuong'\] or \(s32\.ExtractIconW\(hinst, sys\.executable, 0\) if getattr\(sys, 'frozen', False\)", s):
        raise AssertionError('tệp biểu tượng vắng thì khay phải lấy biểu tượng số 0 của exe đang chạy')
    return 'Khay: biểu tượng mới đóng kèm exe; tệp vắng thì lấy từ exe.'


def test_H_062_loi_tat_gui_len(t=None):
    """H-062: lối tắt "Gửi lên máy chủ" giữ tên, chỗ (Desktop), đích (thư mục Gửi lên máy chủ) và biểu tượng thư mục của Windows (tệp .url
    không ghi IconFile)."""
    import hop_gui
    if hop_gui.LOI_TAT != 'Gửi lên máy chủ.url':
        raise AssertionError('lối tắt "Gửi lên máy chủ" phải giữ tên: %r' % hop_gui.LOI_TAT)
    desk, hop = tempfile.mkdtemp(dir=TMP), tempfile.mkdtemp(dir=TMP)
    hop_gui.HopGui.loi_tat(types.SimpleNamespace(hop=hop), desk)
    with open(os.path.join(desk, hop_gui.LOI_TAT), encoding='utf-8') as f:
        co = f.read()
    if co != '[InternetShortcut]\nURL=file:///%s\n' % os.path.abspath(hop).replace('\\', '/'):
        raise AssertionError('lối tắt "Gửi lên máy chủ" phải mở thẳng thư mục, không biểu tượng riêng: %r' % co)
    return 'Lối tắt "Gửi lên máy chủ": giữ tên, chỗ, đích và biểu tượng thư mục của Windows.'


def test_H_063_loi_tat_thu_muc(t=None):
    """H-063: lối tắt "Thư mục của tôi" giữ tên, đích (ngăn 1_DangLam) và biểu tượng thư mục của Windows: hop_gui.lnk đặt biểu tượng là của
    chính thư mục đích, không trỏ exe hay ban-viec.ico."""
    import hop_gui
    import lo_drive
    if lo_drive.LOI_TAT != 'Thư mục của tôi.lnk':
        raise AssertionError('lối tắt "Thư mục của tôi" phải giữ tên: %r' % lo_drive.LOI_TAT)
    goi = []
    with doi_ham(hop_gui, 'lnk', lambda p, dich, doi_so='': goi.append((p, dich, doi_so))):
        lo_drive.MayWindows.viet_loi_tat(None, 'Thư mục của tôi.lnk', r'G:\Drive\NhanvienD\1_DangLam')
    if goi != [('Thư mục của tôi.lnk', r'G:\Drive\NhanvienD\1_DangLam', '')]:
        raise AssertionError('lối tắt "Thư mục của tôi" viết qua hop_gui.lnk(p, thư mục): %r' % goi)
    if 'ban-viec.ico' in nguon('hop_gui.py') + nguon('lo_drive.py'):
        raise AssertionError('lối tắt mở thư mục không lấy biểu tượng Bàn Việc')
    return 'Lối tắt "Thư mục của tôi": giữ tên, đích và biểu tượng thư mục của Windows.'


CA_M32 = (('H-010', test_H_010_ban_viec_exe), ('H-011', test_H_011_tep_cai), ('H-038', test_H_038_khay),
          ('H-062', test_H_062_loi_tat_gui_len), ('H-063', test_H_063_loi_tat_thu_muc))
for _ma, _ham in CA_M32:
    K.dang_ky_ca(_ma, K.mot_lan(_ham))


class B24BieuTuong(unittest.TestCase):

    def test_ca_m32(self):
        for ma, ham in CA_M32:
            with self.subTest(ma=ma):
                ham()

    def test_moi_dong_m32_co_ca(self):
        for ma, _ in CA_M32:
            self.assertTrue(K.ca_cua(ma), ma)

    def test_ico_hop_le(self):
        ds = doc_ico()
        self.assertTrue(CO_CAN <= {n for n, _, _ in ds}, ds)
        self.assertTrue(all(bpp == 32 and kieu == ('png' if n == 256 else 'dib') for n, kieu, bpp in ds), ds)

    def test_ico_dung_token_dna(self):
        """Bộ dựng đọc màu từ token của dna.css. Tệp trong kho mã có đúng là bản dựng lại không: tests/test_b54_bieu_tuong.py (hình mới B54)."""
        self.assertEqual(bieu_tuong().doc_mau()['ok'], (0x3d, 0xdc, 0x97))

    def test_tu_kiem_bat_thieu_icon(self):
        with self.assertRaises(AssertionError):
            co_icon("['--name', 'BanViec', '--add-data', x]", 'BanViec.exe')
