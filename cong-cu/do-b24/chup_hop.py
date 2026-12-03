# -*- coding: utf-8 -*-
"""Chụp các hộp của Bàn Việc ở bản mã trong --goc (T090, FR-037: "trước" là bản main chép tạm, "sau" là nhánh): bài Host, Windows.

    python cong-cu/do-b24/chup_hop.py --goc <thư mục mã> --ra <thư mục ảnh> --ten truoc|sau

Gọi đúng hàm hộp của tram/khoi_dong.py bản đó: bao, hoi_co, chon_mot, xin_noi (cửa sổ nối máy), cho_dong_bo (cửa sổ chờ). Mọi hàm chạm
đồng bộ hay máy chủ (st_*, ma_may_chu, thu_muc_syncthing, dat_ten_may) được thay bằng hàm giả trong tiến trình; hàm giả ném lỗi với mọi
đường ghi. Một luồng chờ cửa sổ hiện, chụp bằng PrintWindow, ghi PNG (zlib, struct), rồi đóng cửa sổ (WM_CLOSE, hay nút Không/OK).
Mở cửa sổ thật vài giây mỗi hộp: giữ khoá bộ kiểm. In một dòng JSON.
"""
import ctypes
import ctypes.wintypes as W
import json
import os
import struct
import sys
import threading
import time
import zlib

A = sys.argv[1:]
GOC, RA, TEN = (A[A.index(k) + 1] for k in ('--goc', '--ra', '--ten'))
assert 'c:\\kho' not in os.path.normcase(os.path.abspath(RA)), 'không ghi ảnh vào kho'
sys.path.insert(0, os.path.join(GOC, 'tram'))
import khoi_dong as kd  # noqa: E402

u, g = ctypes.windll.user32, ctypes.windll.gdi32
u.GetWindowDC.restype, u.GetWindowDC.argtypes = W.HDC, [W.HWND]
g.CreateCompatibleDC.restype, g.CreateCompatibleDC.argtypes = W.HDC, [W.HDC]
g.CreateCompatibleBitmap.restype, g.CreateCompatibleBitmap.argtypes = W.HBITMAP, [W.HDC, ctypes.c_int, ctypes.c_int]
g.SelectObject.restype, g.SelectObject.argtypes = W.HGDIOBJ, [W.HDC, W.HGDIOBJ]
g.GetDIBits.argtypes = [W.HDC, W.HBITMAP, W.UINT, W.UINT, ctypes.c_void_p, ctypes.c_void_p, W.UINT]
g.DeleteObject.argtypes, g.DeleteDC.argtypes, u.ReleaseDC.argtypes = [W.HGDIOBJ], [W.HDC], [W.HWND, W.HDC]
u.PrintWindow.argtypes, u.PostMessageW.argtypes = [W.HWND, W.HDC, W.UINT], [W.HWND, W.UINT, W.WPARAM, W.LPARAM]
u.GetWindowRect.argtypes, u.IsWindowVisible.argtypes = [W.HWND, ctypes.POINTER(W.RECT)], [W.HWND]


class BIH(ctypes.Structure):
    _fields_ = [('biSize', W.DWORD), ('biWidth', W.LONG), ('biHeight', W.LONG), ('biPlanes', W.WORD), ('biBitCount', W.WORD),
                ('biCompression', W.DWORD), ('biSizeImage', W.DWORD), ('biXPelsPerMeter', W.LONG), ('biYPelsPerMeter', W.LONG),
                ('biClrUsed', W.DWORD), ('biClrImportant', W.DWORD)]


def cua_so():
    """Các cửa sổ đang hiện của chính tiến trình này."""
    ra, pid = [], os.getpid()

    @ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
    def moi(h, _):
        p = W.DWORD()
        u.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid and u.IsWindowVisible(h):
            ra.append(h)
        return True
    u.EnumWindows(moi, 0)
    return ra


def png(w, c, bgra):
    rgb = bytearray(w * c * 3)
    rgb[0::3], rgb[1::3], rgb[2::3] = bgra[2::4], bgra[1::4], bgra[0::4]
    tho = b''.join(b'\x00' + bytes(rgb[y * w * 3:(y + 1) * w * 3]) for y in range(c))

    def khuc(loai, du):
        return struct.pack('>I', len(du)) + loai + du + struct.pack('>I', zlib.crc32(loai + du) & 0xffffffff)
    return b'\x89PNG\r\n\x1a\n' + khuc(b'IHDR', struct.pack('>IIBBBBB', w, c, 8, 2, 0, 0, 0)) + khuc(b'IDAT', zlib.compress(tho, 9)) + khuc(b'IEND', b'')


def chup(h, tep):
    r, k = W.RECT(), W.RECT()
    u.GetWindowRect(h, ctypes.byref(r))
    if ctypes.windll.dwmapi.DwmGetWindowAttribute(W.HWND(h), 9, ctypes.byref(k), ctypes.sizeof(k)):     # DWMWA_EXTENDED_FRAME_BOUNDS
        k = r
    w, c = r.right - r.left, r.bottom - r.top
    dc = u.GetWindowDC(h)
    mdc = g.CreateCompatibleDC(dc)
    bm = g.CreateCompatibleBitmap(dc, w, c)
    g.SelectObject(mdc, bm)
    u.PrintWindow(h, mdc, 2)                      # PW_RENDERFULLCONTENT
    buf = ctypes.create_string_buffer(w * c * 4)
    g.GetDIBits(mdc, bm, 0, c, buf, ctypes.byref(BIH(ctypes.sizeof(BIH), w, -c, 1, 32, 0, 0, 0, 0, 0, 0)), 0)
    g.DeleteObject(bm)
    g.DeleteDC(mdc)
    u.ReleaseDC(h, dc)
    x0, y0, x1, y1 = k.left - r.left, k.top - r.top, k.right - r.left, k.bottom - r.top   # bỏ viền trong suốt của Windows 10/11
    raw = buf.raw
    cat = b''.join(raw[(y * w + x0) * 4:(y * w + x1) * 4] for y in range(y0, y1))
    with open(tep, 'wb') as f:
        f.write(png(x1 - x0, y1 - y0, cat))
    return '%dx%d' % (x1 - x0, y1 - y0)


def canh(tep, kq):
    """Chờ cửa sổ cũ tắt, chờ cửa sổ của hộp hiện, chụp, rồi đóng (WM_CLOSE; hộp Windows Có/Không thì nút Không, rồi OK)."""
    t = time.time()
    while cua_so() and time.time() - t < 10:
        time.sleep(0.1)
    while not cua_so() and time.time() - t < 20:
        time.sleep(0.1)
    ds = cua_so()
    if not ds:
        kq[os.path.basename(tep)] = 'không thấy cửa sổ'
        return
    time.sleep(1.0)
    h = cua_so()[0]
    kq[os.path.basename(tep)] = chup(h, tep)
    for thong_diep, tham in ((0x0010, 0), (0x0111, 7), (0x0111, 1)):     # WM_CLOSE; WM_COMMAND IDNO; WM_COMMAND IDOK
        u.PostMessageW(h, thong_diep, tham, 0)
        time.sleep(0.8)
        if h not in cua_so():
            return


CHE = {'cho': False}
MAY = 'MAUMAY1-AAAAAAA-BBBBBBB-CCCCCCC'


def st_gia(duong, *a, **k):
    if duong == '/rest/system/status' and not a:
        return {'myID': MAY}
    if duong == '/rest/config/devices' and not a and not CHE['cho']:
        return [{'deviceID': 'MAYCHU1', 'autoAcceptFolders': True}]
    raise RuntimeError('bài chụp không gọi đồng bộ: %s' % duong)


for ten, ham in (('ma_may_chu', lambda: 'MAYCHU1'), ('st_cho_thu_muc_moi', lambda: None), ('st_may_nay', st_gia),
                 ('thu_muc_syncthing', lambda: ([], '')), ('dat_ten_may', lambda g_: False)):
    if hasattr(kd, ten):           # B43 bỏ Syncthing: bản sau không còn các hàm này, cũng không còn hai hộp nối máy và chờ đồng bộ
        setattr(kd, ten, ham)

CA = [('bao', lambda: kd.bao('Không tìm thấy thư mục làm việc nào đang đồng bộ về máy chủ.\n\nNếu máy đã đồng bộ, chọn thư mục làm việc ở cửa sổ '
                             'tiếp theo. Nếu chưa, bấm đúp tệp cài Bàn Việc người điều hành gửi: nó cài sẵn mọi thứ.')),
      ('hoi', lambda: kd.hoi_co('Cho Bàn Việc tự chạy mỗi khi bật máy?\n\nNên chọn Có: như vậy việc người điều hành giao luôn có người nhận.')),
      ('chon', lambda: kd.chon_mot('Máy này đồng bộ nhiều thư mục. Chọn thư mục làm việc của bạn:',
                                   ['C:\\Users\\Mau\\Kho-Mau', 'D:\\Dong-bo\\Kho-Mau-2'], 'C:\\Users\\Mau\\Kho-Mau')),
      ('noi-may', getattr(kd, 'xin_noi', None)),
      ('cho', (lambda: (CHE.update(cho=True), kd.cho_dong_bo())) if hasattr(kd, 'cho_dong_bo') else None)]
CA = [(loai, goi) for loai, goi in CA if goi]

os.makedirs(RA, exist_ok=True)
kq = {}
for loai, goi in CA:
    tep = os.path.join(RA, '%s-hop-%s.png' % (TEN, loai))
    th = threading.Thread(target=canh, args=(tep, kq), daemon=True)
    th.start()
    goi()
    th.join(30)
print(json.dumps({'goc': GOC, 'ten': TEN, 'anh': kq}, ensure_ascii=False))
sys.exit(0 if len(kq) == len(CA) and all('x' in v for v in kq.values()) else 1)
