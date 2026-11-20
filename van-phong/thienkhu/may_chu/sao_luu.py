# -*- coding: utf-8 -*-
"""Sao lưu: tìm rclone, ổ ngoài và nơi sao lưu, chạy rclone, đăng nhập Drive, nhận ra lượt chép còn chạy từ trước khi máy chủ khởi động lại.

Quy tắc nằm ở phòng Sao Lưu (thienkhu/phong/thu_kho.py). Phần này chỉ nối phòng với đĩa, tiến trình và cấu hình.
rclone dùng file cấu hình mặc định của tài khoản Windows chạy máy chủ (%APPDATA%\\rclone\\rclone.conf). Máy chủ không đọc file đó.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (phần khác của máy chủ gọi theo tên phần: mc.ke_hoach.kh_tick)


def find_rclone():
    la = os.environ.get('LOCALAPPDATA', '')
    for p in (r'C:\rclone\rclone.exe', os.path.join(la, 'Microsoft', 'WinGet', 'Links', 'rclone.exe')):
        if os.path.exists(p):
            return p
    g = glob.glob(os.path.join(la, 'Microsoft', 'WinGet', 'Packages', 'Rclone.Rclone*', '*', 'rclone.exe'))
    return g[0] if g else None


def ext_drive():
    """O cung ngoai danh cho sao luu: o khac o chua kho, nhan o co chu SAOLUU hoac BACKUP."""
    try:
        k = ctypes.windll.kernel32
        mask = k.GetLogicalDrives()
        for i in range(26):
            root = chr(65 + i) + ':\\'
            if not mask >> i & 1 or root[0].upper() == KHO[0].upper() or k.GetDriveTypeW(root) not in (2, 3):
                continue
            buf = ctypes.create_unicode_buffer(261)
            if k.GetVolumeInformationW(root, buf, 261, None, None, None, None, 0) and any(x in buf.value.lower() for x in EXT_LABELS):
                return root, buf.value
    except Exception:
        pass
    return None


def backup_targets():
    rc, cloud = find_rclone(), False
    if rc:
        try:
            out = subprocess.run([rc, 'listremotes'], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                 timeout=30, creationflags=NOWIN).stdout.decode('utf-8', 'replace')
            cloud = (REMOTE + ':') in out.split()
        except Exception:
            pass
    return rc, cloud, ext_drive()


def rclone_co(remote):
    """May chu da co lan dang nhap rclone mang ten nay chua. Chi hoi ten cac remote, khong doc file cau hinh cua rclone."""
    rc = find_rclone()
    if not rc:
        return False
    try:
        out = subprocess.run([rc, 'listremotes'], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=30, creationflags=NOWIN).stdout.decode('utf-8', 'replace')
        return (remote + ':') in out.split()
    except Exception:
        return False


GOOGLE_OAUTH = os.path.join(CONF_DIR, 'google-oauth.json')   # ứng dụng Google riêng của công ty (loại Desktop app), người điều hành tải từ Google Cloud; ngoài kho, ngoài git
SL_SO = os.path.join(LOG_DIR, 'sao-luu.json')                 # sổ từng lượt sao lưu và thử khôi phục: không có bí mật, nằm trong kho để được sao lưu cùng


def google_oauth():
    """(client_id, client_secret) của ứng dụng Google riêng, đọc từ tệp Google cho tải về (khoá "installed"), hoặc None.
    Chỉ đưa cho rclone lúc nối; không ghi vào nhật ký, không lên trang."""
    try:
        with open(GOOGLE_OAUTH, encoding='utf-8-sig') as f:
            j = json.load(f)
        j = j.get('installed', j) if isinstance(j, dict) else {}
        ma, bi_mat = j.get('client_id'), j.get('client_secret')
    except (OSError, ValueError, AttributeError):
        return None
    if isinstance(ma, str) and isinstance(bi_mat, str) and re.fullmatch(r'[0-9A-Za-z\-]{1,120}\.apps\.googleusercontent\.com', ma) \
            and re.fullmatch(r'[0-9A-Za-z_\-]{8,120}', bi_mat):
        return ma, bi_mat
    return None


def _con_song(pid):
    """Tiến trình pid còn chạy và đúng là rclone không (Windows). Máy khác hay lỗi thì coi như không."""
    try:
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, int(pid))          # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        try:
            ma = ctypes.c_ulong()
            if not k.GetExitCodeProcess(h, ctypes.byref(ma)) or ma.value != 259:   # STILL_ACTIVE
                return False
            buf, n = ctypes.create_unicode_buffer(1024), ctypes.c_ulong(1024)
            return bool(k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n))) and buf.value.lower().endswith('rclone.exe')
        finally:
            k.CloseHandle(h)
    except Exception:
        return False


def _chay_chep(lenh, het_gio, khi_chay=None):
    """Chạy một lượt chép của rclone, báo pid ngay khi nó chạy (phòng ghi dấu lượt đang chạy). Quá giờ thì dừng nó rồi ném TimeoutExpired."""
    p = subprocess.Popen(lenh, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NOWIN)
    if khi_chay:
        khi_chay(p.pid)
    try:
        return p.wait(timeout=het_gio)
    except subprocess.TimeoutExpired:
        p.kill()
        try:
            p.wait(timeout=30)
        except subprocess.TimeoutExpired:
            pass
        raise


def _chay_rclone(lenh, het_gio):
    return subprocess.run(lenh, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=het_gio, creationflags=NOWIN).returncode


def _chay_rclone_ra(lenh, het_gio):
    """Chay rclone va lay chu no in ra (danh sach file kem ma Drive, danh sach Drive dung chung). Chi dung cho lenh liet ke: khong lenh nao in ma truy cap."""
    p = subprocess.run(lenh, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=het_gio, creationflags=NOWIN)
    return p.returncode, p.stdout


_LINK_DN = re.compile(r'http://127\.0\.0\.1:53682/auth\?state=[A-Za-z0-9_\-]+')


def _chay_noi(lenh, het_gio, thay_link):
    """Chay rclone noi cloud va cho nguoi dieu hanh dang nhap xong. rclone tu mo trinh duyet; dong no in ra co duong link dang nhap
    (chi mo duoc tren chinh may nay), dua link do len trang de mo lai khi trinh duyet khong tu bat. Khong ghi dong nao cua rclone vao nhat ky,
    va khong doc dau ra chinh cua no: do la noi rclone in muc cau hinh vua tao."""
    p = subprocess.Popen(lenh, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, creationflags=NOWIN)

    def doc():
        for dong in iter(p.stderr.readline, b''):
            m = _LINK_DN.search(dong.decode('utf-8', 'replace'))
            if m:
                thay_link(m.group(0))
    threading.Thread(target=doc, daemon=True).start()
    try:
        return p.wait(timeout=het_gio)
    except subprocess.TimeoutExpired:
        p.kill()
        raise


# Sao Luu la mot phong ban mo-dun (thienkhu/phong/thu_kho.py), mot toa co san: vong lap chung chay no, sao luu dem la lich hen gio cua no
THU_KHO = ThuKho(KHO, dich=lambda: backup_targets(), nhat_ky=RCLONE_LOG, remote=REMOTE, bo_qua=BK_LOC, bo_qua_cloud=BK_LOC_CLOUD,
                 chay=lambda lenh, het_gio: _chay_rclone(lenh, het_gio), chay_chep=lambda lenh, het_gio, khi_chay=None: _chay_chep(lenh, het_gio, khi_chay),
                 con_song=lambda pid: _con_song(pid), bao=lambda loai, chu: emit(loai, chu), nhan=lambda chu: notify(chu), bao_loi=lambda: logerr(),
                 chay_noi=lambda lenh, het_gio, thay: _chay_noi(lenh, het_gio, thay), gio=BACKUP_AT, so=SL_SO,
                 noi_thu=os.path.join(KHO, '_DAU-NAO', 'Cho-xoa', 'thu-khoi-phuc'), remote_ma=REMOTE_MA, co_remote=lambda ten: rclone_co(ten),
                 oauth=lambda: google_oauth(), ten_cong_ty=TEN_CONG_TY)
backing = THU_KHO.khoa


def backup_run(auto=False):
    return THU_KHO.sao_luu(auto)
