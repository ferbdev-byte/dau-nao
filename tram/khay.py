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
MB_YESNO, MB_ICONQUESTION, MB_TOPMOST, MB_SETFOREGROUND, IDYES = 0x4, 0x20, 0x40000, 0x10000, 6
_GIU = []      # giữ hàm gọi lại và lớp cửa sổ sống suốt đời Bàn Việc
_GO = []       # hàm gỡ biểu tượng, đặt khi đã gắn
_BAO = []      # hàm hiện một dòng nhắc ở biểu tượng, đặt khi đã gắn


def bao(tieu_de, loi):
    """Hiện một dòng nhắc cạnh biểu tượng (B34: lần đầu bấm X). Khay chưa gắn hay không phải Windows thì thôi, không lỗi."""
    for f in _BAO:
        try:
            f(tieu_de, loi)
        except Exception:
            pass


def bat(ten, mo, bao_nen=False, thoat=None):
    """Gắn biểu tượng vào khay trong một luồng riêng. mo(): mở cửa sổ. thoat(): thoát hẳn Bàn Việc (menu bấm phải). bao_nen: Bàn Việc vừa tự chạy ngầm lúc bật máy, báo một dòng cho người dùng biết."""
    if os.name != 'nt':
        return False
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
    u32.MessageBoxW.argtypes = (w.HWND, w.LPCWSTR, w.LPCWSTR, w.UINT)
    u32.CreatePopupMenu.restype = w.HMENU
    u32.LoadIconW.argtypes = (w.HINSTANCE, w.LPVOID)
    u32.LoadIconW.restype = w.HICON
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

    def proc(hwnd, msg, wp, lp):
        if msg == WM_APP + 1:
            if lp in (WM_LBUTTONUP, WM_LBUTTONDBLCLK):
                threading.Thread(target=mo, daemon=True).start()
            elif lp == WM_RBUTTONUP:
                m = u32.CreatePopupMenu()
                u32.AppendMenuW(m, MF_STRING, LAN_MO, 'Mở Bàn Việc')
                if callable(thoat):
                    u32.AppendMenuW(m, MF_SEPARATOR, 0, None)
                    u32.AppendMenuW(m, MF_STRING, LAN_THOAT, 'Thoát Bàn Việc')
                d = w.POINT()
                u32.GetCursorPos(ctypes.byref(d))
                u32.SetForegroundWindow(hwnd)
                u32.TrackPopupMenu(m, TPM_RIGHTBUTTON, d.x, d.y, 0, hwnd, None)
                u32.DestroyMenu(m)
            return 0
        if msg == WM_COMMAND and (wp & 0xFFFF) == LAN_MO:
            threading.Thread(target=mo, daemon=True).start()
            return 0
        if msg == WM_COMMAND and (wp & 0xFFFF) == LAN_THOAT and callable(thoat):
            threading.Thread(target=hoi_thoat, daemon=True).start()
            return 0
        if msg == tao_lai:                       # Explorer vừa chạy lại: khay mới trống, gắn lại biểu tượng
            gan()
            return 0
        return u32.DefWindowProcW(hwnd, msg, wp, lp)

    def hoi_thoat():
        if u32.MessageBoxW(None, 'Thoát Bàn Việc? Máy này sẽ thôi giữ tạm file, thôi lấy Google Drive và trợ lý thôi nhận việc cho tới khi mở lại BanViec.exe. '
                             'File đã lưu vẫn đồng bộ về máy chủ như thường.', 'Bàn Việc', MB_YESNO | MB_ICONQUESTION | MB_TOPMOST | MB_SETFOREGROUND) == IDYES:
            thoat()

    goi = WNDPROC(proc)
    lop = WNDCLASSEXW(cbSize=ctypes.sizeof(WNDCLASSEXW), lpfnWndProc=goi, hInstance=hinst, lpszClassName='BanViecKhay')
    _GIU.extend([goi, lop])
    if not u32.RegisterClassExW(ctypes.byref(lop)):
        raise OSError('RegisterClassExW %d' % ctypes.get_last_error())
    hwnd = u32.CreateWindowExW(0, 'BanViecKhay', ten, 0, 0, 0, 0, 0, None, None, hinst, None)   # cửa sổ ẩn chỉ để nhận thư của khay
    if not hwnd:
        raise OSError('CreateWindowExW %d' % ctypes.get_last_error())
    icon = s32.ExtractIconW(hinst, sys.executable, 0) if getattr(sys, 'frozen', False) else None
    if not icon or icon == 1:
        icon = u32.LoadIconW(None, ctypes.c_void_p(32512))       # biểu tượng ứng dụng mặc định của Windows
    nid.cbSize, nid.hWnd, nid.uID, nid.uCallbackMessage, nid.hIcon = ctypes.sizeof(NOTIFYICONDATAW), hwnd, 1, WM_APP + 1, icon
    nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP
    nid.szTip = (ten or 'Bàn Việc')[:120]
    if bao_nen:     # tự chạy lúc bật máy: báo một lần chỗ tìm Bàn Việc
        nid.uFlags |= NIF_INFO
        nid.szInfoTitle = 'Bàn Việc đang chạy'
        nid.szInfo = 'Bấm vào biểu tượng này để mở Bàn Việc. Không thấy thì bấm mũi tên ^ cạnh đồng hồ.'
    if not gan():
        raise OSError('Shell_NotifyIconW')
    _GO.append(lambda: s32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid)))

    def hien(tieu_de, loi):
        nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP | NIF_INFO
        nid.szInfoTitle, nid.szInfo = tieu_de[:63], loi[:255]
        s32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(nid))
        nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP          # Explorer chạy lại thì gắn lại không kèm dòng nhắc cũ
    _BAO.append(hien)
    msg = w.MSG()
    while u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        u32.TranslateMessage(ctypes.byref(msg))
        u32.DispatchMessageW(ctypes.byref(msg))
