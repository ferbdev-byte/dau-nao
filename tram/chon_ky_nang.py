"""Hộp chọn kỹ năng của chính Windows (B86). Ô chọn thư mục của trình duyệt (input webkitdirectory) bật hộp xám "Tải một tệp lên trang web này?"
mà trang không sửa được, làm người dùng sợ. Nút Chọn thư mục, Chọn tệp .zip của màn Kỹ năng gọi cổng /api/chon-ky-nang: Bàn Việc mở hộp chọn
gốc của Windows (IFileOpenDialog, chọn được nhiều thư mục hay nhiều tệp .zip, chỉ ctypes của thư viện chuẩn), đọc tệp chữ ngay trên máy rồi trả
cho trang; trang rà và gửi như khi thả thư mục (POST /api/ky-nang-them). Không gửi gì đi đâu ở bước này.
tkinter (khoi_dong.chon_thu_muc) chỉ chọn được một thư mục nên không dùng ở đây.

chon(kieu, cha) trả {ok, muc, tep: [[đường dẫn, chữ]], bo: [[đường dẫn, vì sao bỏ qua]]}, {ok, thoi: true} khi người dùng đóng hộp, hay {loi}.
Đường dẫn giống ô chọn của trình duyệt: tên thư mục đã chọn rồi tới đường trong đó; tệp .zip bung thành thư mục cùng tên (bỏ đuôi .zip)."""
import os
import threading
import zipfile

DUOI = ('.md', '.txt', '.csv')
TRAN = 300 * 1024                  # một tệp chữ, như TRAN của màn Kỹ năng
TRAN_ZIP = 20 * 1024 * 1024
TRAN_TEP = 60000                   # tệp chữ một lần chọn (TRAN_DOC của trang)
TRAN_TONG = 64 * 1024 * 1024       # tổng chữ một lần chọn
TRAN_DUYET = 200000                # tệp đi qua khi duyệt cây: lỡ chọn cả ổ đĩa thì dừng
_KHOA = threading.Lock()


def hop_windows(kieu, cha=None):
    """Mở hộp chọn của Windows, chờ người dùng chọn. kieu 'muc': chọn thư mục, 'zip': chọn tệp .zip; được chọn nhiều. cha: cửa sổ Bàn Việc
    (hộp nằm trên nó). Trả danh sách đường dẫn đầy đủ, [] khi người dùng bấm Huỷ hay đóng hộp."""
    import ctypes
    from ctypes import wintypes as w

    class GUID(ctypes.Structure):
        _fields_ = [('a', ctypes.c_ulong), ('b', ctypes.c_ushort), ('c', ctypes.c_ushort), ('d', ctypes.c_ubyte * 8)]

    class LOC(ctypes.Structure):    # COMDLG_FILTERSPEC
        _fields_ = [('ten', ctypes.c_wchar_p), ('mau', ctypes.c_wchar_p)]

    ole = ctypes.windll.ole32
    ole.CoTaskMemFree.argtypes = [ctypes.c_void_p]

    def guid(s):
        g = GUID()
        if ole.CLSIDFromString(ctypes.c_wchar_p(s), ctypes.byref(g)) < 0:
            raise OSError('guid')
        return g

    def goi(p, i, kieu_ts, *ts, bo_loi=False):      # gọi hàm thứ i trong bảng hàm của một đối tượng COM
        f = ctypes.cast(p, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0][i]
        hr = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *kieu_ts)(f)(p, *ts)
        if hr < 0 and not bo_loi:
            raise OSError(hr & 0xFFFFFFFF)
        return hr

    def tha(p):
        if p:
            goi(p, 2, (), bo_loi=True)                  # Release

    hr0 = ole.CoInitializeEx(None, 0x2)                 # COINIT_APARTMENTTHREADED, mỗi lượt hỏi một luồng riêng
    hop, mang, ra = ctypes.c_void_p(), ctypes.c_void_p(), []
    try:
        if ole.CoCreateInstance(ctypes.byref(guid('{DC1C5A9C-E88A-4DDE-A5A1-60F82A20AEF7}')), None, 1,
                                ctypes.byref(guid('{D57C7288-D4AD-4768-BE02-9D969532D960}')), ctypes.byref(hop)) < 0:
            raise OSError('CoCreateInstance')
        cu = ctypes.c_uint()
        goi(hop, 10, (ctypes.POINTER(ctypes.c_uint),), ctypes.byref(cu))                                    # GetOptions
        # FOS_NOCHANGEDIR, FOS_FORCEFILESYSTEM, FOS_ALLOWMULTISELECT, FOS_PATHMUSTEXIST, FOS_FILEMUSTEXIST; thư mục thêm FOS_PICKFOLDERS
        goi(hop, 9, (ctypes.c_uint,), cu.value | 0x8 | 0x40 | 0x200 | 0x800 | 0x1000 | (0x20 if kieu == 'muc' else 0))   # SetOptions
        if kieu == 'zip':
            loc = (LOC * 1)(LOC('Tệp .zip', '*.zip'))
            goi(hop, 4, (ctypes.c_uint, ctypes.c_void_p), 1, loc)                                           # SetFileTypes
        goi(hop, 17, (ctypes.c_wchar_p,), 'Chọn thư mục kỹ năng' if kieu == 'muc' else 'Chọn tệp .zip của kỹ năng')   # SetTitle
        goi(hop, 18, (ctypes.c_wchar_p,), 'Chọn')                                                            # SetOkButtonLabel
        hr = goi(hop, 3, (w.HWND,), cha or None, bo_loi=True)                                                # Show: chờ tới khi đóng hộp
        if hr & 0xFFFFFFFF == 0x800704C7:                                                                    # ERROR_CANCELLED
            return []
        if hr < 0:
            raise OSError(hr & 0xFFFFFFFF)
        goi(hop, 27, (ctypes.POINTER(ctypes.c_void_p),), ctypes.byref(mang))                                # GetResults
        n = ctypes.c_uint()
        goi(mang, 7, (ctypes.POINTER(ctypes.c_uint),), ctypes.byref(n))                                     # IShellItemArray.GetCount
        for i in range(n.value):
            muc, chu = ctypes.c_void_p(), ctypes.c_void_p()
            goi(mang, 8, (ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p)), i, ctypes.byref(muc))           # GetItemAt
            try:
                if goi(muc, 5, (ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p)), 0x80058000, ctypes.byref(chu), bo_loi=True) >= 0 and chu.value:
                    ra.append(ctypes.wstring_at(chu.value))                                                  # GetDisplayName(SIGDN_FILESYSPATH)
                    ole.CoTaskMemFree(chu)
            finally:
                tha(muc)
        return ra
    finally:
        tha(mang)
        tha(hop)
        if hr0 >= 0:
            ole.CoUninitialize()


HOP = hop_windows      # bài kiểm thay bằng hộp giả


def _chu(du):
    return du.decode('utf-8-sig', 'replace')            # như File.text() của trình duyệt: bỏ BOM, byte hỏng thành dấu thay


def _bung(duong, ten, ra, bo, dem):
    """Một tệp .zip thành các tệp chữ dưới thư mục cùng tên (bỏ .zip), như bungZip của trang. dem['tong']: chữ đã đọc cả lần chọn;
    zip nén mạnh bung ra hàng GB thì dừng ở TRAN_TONG."""
    goc = ten[:-4]
    try:
        if os.path.getsize(duong) > TRAN_ZIP:
            return bo.append([ten, 'tệp zip lớn quá 20 MB'])
        with zipfile.ZipFile(duong) as z:
            for i in z.infolist():
                if len(ra) >= TRAN_TEP or dem['tong'] > TRAN_TONG:
                    break
                if i.is_dir() or not i.filename.lower().endswith(DUOI) or i.file_size > TRAN:
                    continue
                try:
                    with z.open(i, 'r') as f:
                        du = f.read(TRAN + 1)   # khai kích thước giả thì cũng không đọc quá TRAN
                except Exception:
                    continue
                if len(du) <= TRAN:
                    ra.append([goc + '/' + i.filename.replace('\\', '/').lstrip('/'), _chu(du)])
                    dem['tong'] += len(du)
    except Exception:
        bo.append([ten, 'không đọc được tệp zip này'])


def doc(ds):
    """Đọc các thư mục và tệp .zip đã chọn: chỉ tệp chữ (.md .txt .csv) tới TRAN; .zip trong thư mục cũng bung, như khi thả vào trang."""
    ra, bo, dem = [], [], {'tep': 0, 'tong': 0}
    for d in ds:
        d = os.path.normpath(str(d))
        ten = os.path.basename(d) or d.rstrip('\\/:')
        if os.path.isfile(d) and d.lower().endswith('.zip'):
            _bung(d, ten, ra, bo, dem)
            continue
        if not os.path.isdir(d):
            continue
        for goc, thu, tep in os.walk(d):            # không theo lối tắt thư mục: không vòng lặp
            thu.sort()
            for t in sorted(tep):
                dem['tep'] += 1
                if dem['tep'] > TRAN_DUYET or len(ra) >= TRAN_TEP or dem['tong'] > TRAN_TONG:
                    bo.append([ten, 'thư mục quá lớn, Bàn Việc chỉ đọc một phần. Chọn thư mục nhỏ hơn'])
                    return {'muc': len(ds), 'tep': ra, 'bo': bo}
                p = os.path.join(goc, t)
                tg = ten + '/' + os.path.relpath(p, d).replace('\\', '/')
                if t.lower().endswith('.zip'):
                    _bung(p, tg, ra, bo, dem)
                    continue
                if not t.lower().endswith(DUOI):
                    continue
                try:
                    if os.path.getsize(p) > TRAN:
                        continue
                    with open(p, 'rb') as f:
                        du = f.read(TRAN + 1)
                except OSError:
                    continue
                if len(du) <= TRAN:
                    ra.append([tg, _chu(du)])
                    dem['tong'] += len(du)
    return {'muc': len(ds), 'tep': ra, 'bo': bo}


def chon(kieu, cha=None):
    """Cổng /api/chon-ky-nang: mở hộp chọn, đọc những gì người dùng chọn. Một hộp mỗi lúc."""
    if kieu not in ('muc', 'zip'):
        return {'loi': 'Yêu cầu không đọc được.'}
    if not _KHOA.acquire(blocking=False):
        return {'loi': 'Hộp chọn của Windows đang mở. Tìm nó trên thanh dưới màn hình.'}
    try:
        ds = HOP(kieu, cha)
    except Exception:
        return {'loi': 'Chưa mở được hộp chọn của Windows. Kéo thư mục thả vào ô giúp em.'}
    finally:
        _KHOA.release()
    if not ds:
        return {'ok': True, 'thoi': True}
    r = doc([x for x in ds if kieu == 'muc' or str(x).lower().endswith('.zip')])
    r['ok'] = True
    return r
