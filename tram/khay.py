# -*- coding: utf-8 -*-
"""Biểu tượng Bàn Việc ở khay hệ thống (cạnh đồng hồ Windows): Bàn Việc chạy ngầm vẫn thấy nó đang chạy, bấm một lần là mở cửa sổ.

Bấm trái hay bấm đúp: mở cửa sổ Bàn Việc. Bàn Việc thoát (dừng hay tự thay bản mới) thì gỡ biểu tượng trước (tat), không để lại biểu tượng ma. Bấm phải: menu Mở Bàn Việc, Thoát Bàn Việc (hỏi lại một lần rồi mới thoát). Windows hay giấu biểu tượng mới vào khay phụ (mũi tên ^ cạnh đồng hồ);
người dùng kéo nó ra thanh tác vụ để luôn thấy. Explorer khởi động lại thì biểu tượng tự gắn lại. Chỉ thư viện chuẩn (ctypes), chỉ chạy trên Windows.
"""
import ctypes
import os
import sys
import threading

WM_APP, WM_DESTROY, WM_COMMAND = 0x8000, 0x0002, 0x0111
WM_LBUTTONUP, WM_LBUTTONDBLCLK, WM_RBUTTONUP = 0x0202, 0x0203, 0x0205
NIM_ADD, NIM_MODIFY, NIM_DELETE, NIF_MESSAGE, NIF_ICON, NIF_TIP, NIF_INFO = 0, 1, 2, 1, 2, 4, 0x10
TPM_RIGHTBUTTON, MF_STRING, MF_SEPARATOR, LAN_MO, LAN_THOAT = 0x0002, 0, 0x0800, 1, 2
NIN_BALLOONUSERCLICK = 0x0405
_GIU = []      # giữ hàm gọi lại và lớp cửa sổ sống suốt đời Bàn Việc
_GO = []       # hàm gỡ biểu tượng, đặt khi đã gắn
_WIN = {}      # hàm Windows thật theo loại chữ (goi_y, menu, bong, hoi), đặt khi đã gắn
_MAN = ['']    # màn của bong bóng đang hiện: bấm bong bóng thì mở /#man=<màn> (B24 FR-030)
# B54: biểu tượng theo trạng thái (cong-cu/bieu-tuong.py dựng, tram/dong_goi.py đóng vào exe). Chữ gợi ý nói cùng điều: không chỉ báo bằng màu.
BIEU_TUONG = {'thuong': 'ban-viec.ico', 'lam': 'khay-lam.ico', 'mat': 'khay-mat.ico', 'moi': 'khay-moi.ico'}
TT_CHU = {'lam': 'trợ lý đang làm việc', 'mat': 'đang mất kết nối', 'moi': 'có việc mới'}
_BT = {'ten': '', 'hien': ('thuong', 'thuong'), 'nhip': 0}     # tên trên chữ gợi ý; (trạng thái, khung) đang hiện; số nhịp đã qua


def _ve(loai, chu):
    """Bộ chuyển duy nhất đưa chữ khay ra Windows (research R-03): goi_y (chữ gợi ý), menu (danh sách dòng, '' là gạch ngăn), bong (tiêu đề, lời).
    Khay chưa gắn hay không phải Windows thì thôi. Bài kiểm thay hàm này trong tiến trình."""
    f = _WIN.get(loai)
    return f(chu) if f else None


def goi_y(ten):
    return _ve('goi_y', (ten or 'Bàn Việc')[:120])


def menu(co_thoat):
    return _ve('menu', ['Mở Bàn Việc'] + (['', 'Thoát Bàn Việc'] if co_thoat else []))


def tep_bieu_tuong(khung):
    """Tệp .ico của một khung: trong exe (thư mục web/vendor) hay van-phong/vendor của mã nguồn."""
    goc = os.path.join(sys._MEIPASS, 'web') if getattr(sys, 'frozen', False) else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'van-phong')
    return os.path.join(goc, 'vendor', BIEU_TUONG[khung])


def trang_thai(noi, lam, moi):
    """Biểu tượng nói gì lúc này: mất kết nối đứng trước (xám), rồi trợ lý đang làm (nhấp nhẹ), rồi có việc mới (chấm); không thì bình thường."""
    return 'mat' if not noi else 'lam' if lam else 'moi' if moi else 'thuong'


def nhip(tt):
    """Gọi mỗi giây với trạng thái lúc này. Đổi biểu tượng và chữ gợi ý khi cần; 'lam' thì xen bản thường với bản lõi dịu, mỗi giây một bản.
    Khay chưa gắn hay thiếu tệp biểu tượng thì giữ nguyên, nhịp sau thử lại."""
    _BT['nhip'] += 1
    hien = (tt, ('lam', 'thuong')[_BT['nhip'] % 2] if tt == 'lam' else tt)
    if hien == _BT['hien']:
        return
    goi_y(_BT['ten'] + (' · ' + TT_CHU[tt] if tt in TT_CHU else ''))
    if _ve('bieu_tuong', hien[1]):
        _BT['hien'] = hien


def bao_bat_nen():
    """Tự chạy lúc bật máy: báo một lần chỗ tìm Bàn Việc."""
    return _ve('bong', ('Bàn Việc đang chạy', 'Bấm vào biểu tượng này để mở Bàn Việc. Không thấy thì bấm mũi tên ^ cạnh đồng hồ.'))


def bao(tieu_de, loi, man=''):
    """Hiện một dòng nhắc cạnh biểu tượng (B34: lần đầu bấm X; B24: thông báo FR-030). man: màn mở khi bấm vào dòng nhắc.
    Khay chưa gắn hay không phải Windows thì thôi, không lỗi."""
    _MAN[0] = man
    try:
        _ve('bong', (tieu_de, loi))
    except Exception:
        pass


def bam(mo):
    """Bấm trái, bấm đúp biểu tượng, hay chọn Mở Bàn Việc: mở cửa sổ ở màn mặc định."""
    mo()


def bam_bong(mo):
    """Bấm vào dòng nhắc: mở cửa sổ ở màn của thông báo đó."""
    man, _MAN[0] = _MAN[0], ''
    mo(man)


def hoi_thoat(thoat):
    """Menu Thoát Bàn Việc (chạy trong luồng riêng): hộp hỏi tự vẽ, cùng lời với nút Thoát trên trang (W-161); hộp hỏng thì không thoát,
    báo bằng dòng nhắc cách thoát khác."""
    import hop
    if hop.hoi(('Máy này sẽ thôi giữ tạm file, thôi lấy Google Drive và trợ lý thôi nhận việc, cho tới khi mở lại Bàn Việc. '
                'File đã lưu vẫn an toàn và vẫn đồng bộ về máy chủ như thường.'), dam='Thoát Bàn Việc?'):
        thoat()
    elif hop.vua_hong():
        bao(hop.tieu_de(), 'Không mở được hộp hỏi. Thoát bằng nút Thoát Bàn Việc ở thẻ Máy này.')


def bat(ten, mo, bao_nen=False, thoat=None):
    """Gắn biểu tượng vào khay trong một luồng riêng. mo(): mở cửa sổ. thoat(): thoát hẳn Bàn Việc (menu bấm phải). bao_nen: Bàn Việc vừa tự chạy ngầm lúc bật máy, báo một dòng cho người dùng biết."""
    if os.name != 'nt':
        return False
    _BT['ten'] = ten
    threading.Thread(target=_chay, args=(ten, mo, bao_nen, thoat), daemon=True).start()
    return True


def tat():
    """Gỡ biểu tượng trước khi Bàn Việc thoát (dừng, hay tự thay bản mới). Không gỡ thì Windows để lại một biểu tượng ma tới khi rê chuột qua,
    và mỗi lần cập nhật lại thêm một cái."""
    for f in _GO:
        try:
            f()
        except Exception:
            pass


def _chay(ten, mo, bao_nen, thoat=None):
    try:
        _vong(ten, mo, bao_nen, thoat)
    except Exception as e:        # khay hỏng thì Bàn Việc vẫn chạy như cũ
        print('Không gắn được biểu tượng ở khay: %s' % e, flush=True)


def _vong(ten, mo, bao_nen, thoat=None):
    from ctypes import wintypes as w
    u32, s32, k32 = ctypes.WinDLL('user32', use_last_error=True), ctypes.WinDLL('shell32'), ctypes.WinDLL('kernel32')
    LRESULT = ctypes.c_ssize_t
    WNDPROC = ctypes.WINFUNCTYPE(LRESULT, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
    u32.DefWindowProcW.argtypes = (w.HWND, w.UINT, w.WPARAM, w.LPARAM)
    u32.DefWindowProcW.restype = LRESULT
    u32.CreateWindowExW.argtypes = (w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID)
    u32.CreateWindowExW.restype = w.HWND
    u32.RegisterWindowMessageW.argtypes = (w.LPCWSTR,)
    u32.TrackPopupMenu.argtypes = (w.HMENU, w.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, w.HWND, w.LPVOID)
    u32.AppendMenuW.argtypes = (w.HMENU, w.UINT, ctypes.c_size_t, w.LPCWSTR)
    u32.CreatePopupMenu.restype = w.HMENU
    u32.LoadIconW.argtypes = (w.HINSTANCE, w.LPVOID)
    u32.LoadIconW.restype = w.HICON
    u32.LoadImageW.argtypes = (w.HINSTANCE, w.LPCWSTR, w.UINT, ctypes.c_int, ctypes.c_int, w.UINT)
    u32.LoadImageW.restype = w.HANDLE
    s32.ExtractIconW.argtypes = (w.HINSTANCE, w.LPCWSTR, w.UINT)
    s32.ExtractIconW.restype = w.HICON
    k32.GetModuleHandleW.argtypes = (w.LPCWSTR,)
    k32.GetModuleHandleW.restype = w.HMODULE

    class WNDCLASSEXW(ctypes.Structure):
        _fields_ = [('cbSize', w.UINT), ('style', w.UINT), ('lpfnWndProc', WNDPROC), ('cbClsExtra', ctypes.c_int), ('cbWndExtra', ctypes.c_int),
                    ('hInstance', w.HINSTANCE), ('hIcon', w.HICON), ('hCursor', w.HANDLE), ('hbrBackground', w.HANDLE), ('lpszMenuName', w.LPCWSTR),
                    ('lpszClassName', w.LPCWSTR), ('hIconSm', w.HICON)]

    class NOTIFYICONDATAW(ctypes.Structure):
        _fields_ = [('cbSize', w.DWORD), ('hWnd', w.HWND), ('uID', w.UINT), ('uFlags', w.UINT), ('uCallbackMessage', w.UINT), ('hIcon', w.HICON),
                    ('szTip', ctypes.c_wchar * 128), ('dwState', w.DWORD), ('dwStateMask', w.DWORD), ('szInfo', ctypes.c_wchar * 256),
                    ('uVersion', w.UINT), ('szInfoTitle', ctypes.c_wchar * 64), ('dwInfoFlags', w.DWORD), ('guidItem', ctypes.c_byte * 16), ('hBalloonIcon', w.HICON)]

    s32.Shell_NotifyIconW.argtypes = (w.DWORD, ctypes.POINTER(NOTIFYICONDATAW))
    hinst = k32.GetModuleHandleW(None)
    tao_lai = u32.RegisterWindowMessageW('TaskbarCreated')
    nid = NOTIFYICONDATAW()

    def gan():
        return s32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid))

    def ve_menu(ds):
        m = u32.CreatePopupMenu()
        for i, chu in enumerate(ds):
            if chu:
                u32.AppendMenuW(m, MF_STRING, LAN_MO if i == 0 else LAN_THOAT, chu)
            else:
                u32.AppendMenuW(m, MF_SEPARATOR, 0, None)
        d = w.POINT()
        u32.GetCursorPos(ctypes.byref(d))
        u32.SetForegroundWindow(hwnd)
        u32.TrackPopupMenu(m, TPM_RIGHTBUTTON, d.x, d.y, 0, hwnd, None)
        u32.DestroyMenu(m)

    def proc(hwnd, msg, wp, lp):
        if msg == WM_APP + 1:
            if lp in (WM_LBUTTONUP, WM_LBUTTONDBLCLK):
                threading.Thread(target=bam, args=(mo,), daemon=True).start()
            elif lp == WM_RBUTTONUP:
                menu(callable(thoat))
            elif lp == NIN_BALLOONUSERCLICK:
                threading.Thread(target=bam_bong, args=(mo,), daemon=True).start()
            return 0
        if msg == WM_COMMAND and (wp & 0xFFFF) == LAN_MO:
            threading.Thread(target=bam, args=(mo,), daemon=True).start()
            return 0
        if msg == WM_COMMAND and (wp & 0xFFFF) == LAN_THOAT and callable(thoat):
            threading.Thread(target=hoi_thoat, args=(thoat,), daemon=True).start()
            return 0
        if msg == tao_lai:                       # Explorer vừa chạy lại: khay mới trống, gắn lại biểu tượng
            gan()
            return 0
        return u32.DefWindowProcW(hwnd, msg, wp, lp)

    goi = WNDPROC(proc)
    lop = WNDCLASSEXW(cbSize=ctypes.sizeof(WNDCLASSEXW), lpfnWndProc=goi, hInstance=hinst, lpszClassName='BanViecKhay')
    _GIU.extend([goi, lop])
    if not u32.RegisterClassExW(ctypes.byref(lop)):
        raise OSError('RegisterClassExW %d' % ctypes.get_last_error())
    hwnd = u32.CreateWindowExW(0, 'BanViecKhay', ten, 0, 0, 0, 0, 0, None, None, hinst, None)   # cửa sổ ẩn chỉ để nhận thư của khay
    if not hwnd:
        raise OSError('CreateWindowExW %d' % ctypes.get_last_error())
    try:        # exe không khai DPI nên Windows luôn báo 16 rồi tự kéo ảnh ra cho mờ: hỏi trong ngữ cảnh theo DPI của máy để lấy ảnh 20, 24 vẽ riêng
        dpi = u32.SetThreadDpiAwarenessContext
        dpi.argtypes, dpi.restype = [ctypes.c_void_p], ctypes.c_void_p
        cu = dpi(-2)                                        # DPI_AWARENESS_CONTEXT_SYSTEM_AWARE, chỉ cho luồng khay, chỉ quanh câu hỏi này
        co = u32.GetSystemMetrics(49) or 16                 # SM_CXSMICON: cỡ biểu tượng nhỏ của máy này (16 ở 100%, 20 ở 125%, 24 ở 150%)
        dpi(cu)
    except Exception:                                       # Windows trước 10 (1607) không có hàm này
        co = u32.GetSystemMetrics(49) or 16
    bt ={k: u32.LoadImageW(None, tep_bieu_tuong(k), 1, co, co, 0x10) for k in BIEU_TUONG}      # IMAGE_ICON, LR_LOADFROMFILE: lấy đúng ảnh cỡ nhỏ vẽ riêng
    icon = bt['thuong'] or (s32.ExtractIconW(hinst, sys.executable, 0) if getattr(sys, 'frozen', False) else None)     # tệp vắng: biểu tượng của exe
    if not icon or icon == 1:
        icon = u32.LoadIconW(None, ctypes.c_void_p(32512))       # biểu tượng ứng dụng mặc định của Windows
    bt['thuong'] = icon                                     # tệp thường vắng thì hết "đang làm", "mất kết nối" vẫn về được biểu tượng đã chọn
    khoa = threading.Lock()                                 # bong bóng (luồng báo) và đổi biểu tượng (luồng chính) cùng sửa nid
    nid.cbSize, nid.hWnd, nid.uID, nid.uCallbackMessage, nid.hIcon = ctypes.sizeof(NOTIFYICONDATAW), hwnd, 1, WM_APP + 1, icon
    nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP

    def dat_goi_y(chu):
        nid.szTip = chu

    def hien(tl):
        tieu_de, loi = tl
        with khoa:
            nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP | NIF_INFO
            nid.szInfoTitle, nid.szInfo = tieu_de[:63], loi[:255]
            s32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(nid))
            nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP      # Explorer chạy lại thì gắn lại không kèm dòng nhắc cũ

    _WIN.update(goi_y=dat_goi_y, menu=ve_menu)
    goi_y(ten)
    if not gan():
        raise OSError('Shell_NotifyIconW')
    _GO.append(lambda: s32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid)))

    def dat_bt(khung):
        if not bt.get(khung):
            return False
        with khoa:
            nid.hIcon = bt[khung]
            return bool(s32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(nid)))

    _WIN.update(bong=hien, bieu_tuong=dat_bt)
    if bao_nen:     # tự chạy lúc bật máy: báo một lần chỗ tìm Bàn Việc
        bao_bat_nen()
    msg = w.MSG()
    while u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        u32.TranslateMessage(ctypes.byref(msg))
        u32.DispatchMessageW(ctypes.byref(msg))
