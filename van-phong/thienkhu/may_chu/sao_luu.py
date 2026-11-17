# -*- coding: utf-8 -*-
"""Sao lưu: tìm rclone, ổ ngoài và nơi sao lưu, chạy rclone, đăng nhập Drive.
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
THU_KHO = ThuKho(KHO, dich=lambda: backup_targets(), nhat_ky=RCLONE_LOG, remote=REMOTE, bo_qua=BK_EXCL, chay=lambda lenh, het_gio: _chay_rclone(lenh, het_gio),
                 bao=lambda loai, chu: emit(loai, chu), nhan=lambda chu: notify(chu), bao_loi=lambda: logerr(),
                 chay_noi=lambda lenh, het_gio, thay: _chay_noi(lenh, het_gio, thay), gio=BACKUP_AT)
backing = THU_KHO.khoa


def backup_run(auto=False):
    return THU_KHO.sao_luu(auto)
