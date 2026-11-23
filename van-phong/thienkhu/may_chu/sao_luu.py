# -*- coding: utf-8 -*-
"""Sao lưu: tìm rclone, ổ ngoài và nơi sao lưu, chạy rclone, đăng nhập Drive, nhận ra lượt chép còn chạy từ trước khi máy chủ khởi động lại.

Quy tắc nằm ở phòng Sao Lưu (thienkhu/phong/thu_kho.py). Phần này chỉ nối phòng với đĩa, tiến trình và cấu hình.
rclone dùng file cấu hình mặc định của tài khoản Windows chạy máy chủ (%APPDATA%\\rclone\\rclone.conf), ghim bằng RCLONE_CONFIG cho mọi lần
chạy để rclone không lấy nhầm một rclone.conf nằm cạnh rclone.exe. Máy chủ không đọc file đó: chỉ hỏi rclone tên và loại các remote.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (phần khác của máy chủ gọi theo tên phần: mc.ke_hoach.kh_tick)
from thienkhu import ocr, phien_ban  # noqa: E402  (chữ OCR đã nhớ và sổ phiên bản Drive: phân loại chữ nhớ trước lượt chép)


RCLONE_CONF = os.path.join(os.environ.get('APPDATA', HOME), 'rclone', 'rclone.conf')


def _env():
    """Môi trường cho mọi lần chạy rclone của máy chủ: ghim tệp cấu hình ở chỗ mặc định (trừ khi người điều hành đã tự đặt RCLONE_CONFIG)."""
    e = dict(os.environ)
    if not e.get('RCLONE_CONFIG'):
        e['RCLONE_CONFIG'] = RCLONE_CONF
    return e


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


def ds_remote(rc=None):
    """{tên: loại} các remote trong cấu hình rclone của máy chủ, ví dụ {'saoluu': 'drive', 'saoluu-ma': 'crypt'}.
    Chỉ hỏi rclone tên và loại (listremotes --long); không đọc file cấu hình, không thấy mã truy cập hay khoá."""
    rc = rc or find_rclone()
    if not rc:
        return {}
    try:
        out = subprocess.run([rc, 'listremotes', '--long'], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             timeout=30, creationflags=NOWIN, env=_env()).stdout.decode('utf-8', 'replace')
    except Exception:
        return {}
    ds = {}
    for dong in out.splitlines():
        ten, co, loai = dong.partition(':')
        if co and ten.strip():
            ds[ten.strip()] = loai.strip()
    return ds


def backup_targets():
    """(rclone, đã nối remote Google Drive sao lưu chưa, ổ ngoài). Remote sao lưu phải là loại drive."""
    rc = find_rclone()
    return rc, bool(rc) and ds_remote(rc).get(REMOTE) == 'drive', ext_drive()


def rclone_co(remote):
    """May chu da co lan dang nhap rclone mang ten nay chua. Chi hoi ten cac remote, khong doc file cau hinh cua rclone."""
    return remote in ds_remote()


def cau_hinh_lac(rc=None):
    """Tệp cấu hình rclone nằm ngoài chỗ máy chủ dùng: có thể giữ mã truy cập Google mà không ai trông. Chỉ xét có hay không, không đọc.
    [{'duong', 'loai'}]; loai: 'msix' (vùng ảo hoá của một ứng dụng đóng gói, như ứng dụng Claude: rclone chạy từ đó ghi vào đây),
    'ao-hoa' (chính máy chủ đang đọc tệp trong vùng đó: máy chủ bị mở từ bên trong ứng dụng ấy), 'canh-rclone' (cạnh rclone.exe: rclone sẽ ưu tiên
    nó nếu không ghim RCLONE_CONFIG), 'nha' (thư mục nhà, chỗ rclone trên máy khác hay dùng)."""
    ds, la = [], os.environ.get('LOCALAPPDATA', '')

    def cung(a, b):
        try:
            return os.path.exists(a) and os.path.exists(b) and os.path.samefile(a, b)
        except OSError:
            return False
    if la:
        for p in sorted(glob.glob(os.path.join(la, 'Packages', '*', 'LocalCache', 'Roaming', 'rclone', 'rclone.conf'))):
            ds.append({'duong': p, 'loai': 'ao-hoa' if cung(RCLONE_CONF, p) else 'msix'})
    rc = rc or find_rclone()
    if rc and os.path.isfile(os.path.join(os.path.dirname(rc), 'rclone.conf')):
        ds.append({'duong': os.path.join(os.path.dirname(rc), 'rclone.conf'), 'loai': 'canh-rclone'})
    for p in (os.path.join(HOME, '.config', 'rclone', 'rclone.conf'), os.path.join(HOME, '.rclone.conf')):
        if os.path.isfile(p) and not cung(p, RCLONE_CONF):
            ds.append({'duong': p, 'loai': 'nha'})
    return ds


def khong_vao_anh(duong, khu=''):
    """Tài liệu không được nằm trong bản chụp sổ mục lục: kho mật (cloud không nhận tệp đó) và tên giống bí mật (sao lưu không chép tệp đó).
    Sổ giữ cả chữ đọc được trong tệp, nên để sót một dòng là đưa nội dung tệp đi theo bản chụp, kể cả lên cloud."""
    p = [x for x in re.split(r'[\\/]+', str(duong or '')) if x]
    return khu == 'mat' or (len(p) > 1 and p[0].lower() == 'luu-tru' and p[1].lower() == 'mat') or sensitive_path(p)


_BAN_CHEP = re.compile(r'([0-9a-f]{64})(\.[a-z0-9]{1,9})?')     # tên bản chép của sổ phiên bản Drive: <SHA-256><đuôi> (thienkhu/phien_ban.py)


def _cho_trong_so(so):
    """(SHA-256, được chép?) cho mỗi chỗ trong kho của mỗi phiên bản trong sổ phiên bản Drive. Chỗ ghi hỏng (không có đường dẫn trong kho) tính
    là không được chép: không chắc thì không để chữ đi theo sao lưu."""
    for t in so['tep'].values():
        for v in (t.get('ban') if isinstance(t, dict) else None) or []:
            sha = str(v.get('sha') or '').lower() if isinstance(v, dict) else ''
            if not sha:
                continue
            o = v.get('o')
            for x in (o if isinstance(o, list) else [None]):
                k = x.get('kho') if isinstance(x, dict) else None
                yield sha, isinstance(k, str) and bool(k) and not khong_vao_anh(k)


def kin_ocr(duong):
    """Chữ OCR đọc từ tệp này thuộc loại sao lưu không chép không (thienkhu/ocr.py giữ chữ đó ở ngăn kín). Cùng luật với bản chụp sổ mục lục:
    - tệp trong kho: khong_vao_anh(đường dẫn trong kho);
    - bản chép của sổ phiên bản Drive (Luu-tru\\_Drive-ban\\<2 ký tự>\\<SHA-256><đuôi>): thường chỉ khi sổ có nội dung đó và mọi chỗ trong kho
      từng có nội dung đó đều được chép;
    - tệp ngoài kho (khác ổ đĩa cũng là ngoài): chỉ xét tên.
    So với gốc kho không phân biệt hoa thường. Không chắc (lỗi, không tính được đường dẫn trong kho): kín."""
    try:
        p, goc = os.path.abspath(str(duong)), os.path.abspath(KHO)
        try:
            trong = os.path.commonpath([os.path.normcase(p), os.path.normcase(goc)]) == os.path.normcase(goc)
        except ValueError:                                     # khác ổ đĩa
            trong = False
        if not trong:
            return bool(khong_vao_anh(p))
        rel = os.path.relpath(p, goc)
        thap = [x.lower() for x in re.split(r'[\\/]+', rel) if x]
        m = len(thap) == 4 and thap[:2] == [tai_lieu.LUU_TRU.lower(), phien_ban.GOC_BAN.lower()] and re.fullmatch(r'[0-9a-f]{2}', thap[2]) \
            and _BAN_CHEP.fullmatch(thap[3])
        if not m:
            return bool(khong_vao_anh(rel, ''))
        ds = [ok for sha, ok in _cho_trong_so(phien_ban.doc(KHO)) if sha == m.group(1)]
        return not ds or not all(ds)
    except Exception:
        return True


def truoc_chep():
    """Việc làm ngay trước mỗi lượt chép: chụp sổ mục lục (SQLite) thành một bản nhất quán để sao lưu chép bản chụp, không chép tệp đang mở.
    Bản chụp không có tài liệu nào của kho mật hay tên giống bí mật (khong_vao_anh)."""
    n = tai_lieu.chup(os.path.join(LOG_DIR, 'muc-luc.db'), bo=khong_vao_anh)
    return 'chưa có sổ mục lục' if n is None else 'đã chụp sổ mục lục (%d tài liệu)' % n


GOOGLE_OAUTH = os.path.join(CONF_DIR, 'google-oauth.json')   # ứng dụng Google riêng của công ty (loại Desktop app), người điều hành tải từ Google Cloud; ngoài kho, ngoài git
GOOGLE_OAUTH_TL = os.path.join(CONF_DIR, 'google-oauth-tai-lieu.json')   # ứng dụng Google riêng cho phần ĐỌC tài liệu (phòng Tài Liệu Drive): project khác, tài khoản khác
SL_SO = os.path.join(LOG_DIR, 'sao-luu.json')                 # sổ từng lượt sao lưu và thử khôi phục: không có bí mật, nằm trong kho để được sao lưu cùng


def google_oauth_tt(p=None):
    """Tình trạng tệp ứng dụng Google riêng của công ty (mặc định tệp của phần sao lưu), và (client_id, client_secret) khi dùng được:
    ('dung', cặp mã), ('thieu', None) chưa có tệp, ('sai-loai', None) tệp của loại khác Desktop app (Web application, tài khoản dịch vụ),
    ('hong', None) đọc không được hay thiếu trường. Cặp mã chỉ đưa cho rclone lúc nối; không ghi vào nhật ký, không lên trang."""
    try:
        with open(p or GOOGLE_OAUTH, encoding='utf-8-sig') as f:
            j = json.load(f)
    except FileNotFoundError:
        return 'thieu', None
    except (OSError, ValueError):
        return 'hong', None
    if not isinstance(j, dict):
        return 'hong', None
    if not isinstance(j.get('installed'), dict):
        return ('sai-loai', None) if ('web' in j or j.get('type') == 'service_account') else ('hong', None)
    ma, bi_mat = j['installed'].get('client_id'), j['installed'].get('client_secret')
    if isinstance(ma, str) and isinstance(bi_mat, str) and re.fullmatch(r'[0-9A-Za-z\-]{1,120}\.apps\.googleusercontent\.com', ma) \
            and re.fullmatch(r'[0-9A-Za-z_\-]{8,120}', bi_mat):
        return 'dung', (ma, bi_mat)
    return 'hong', None


def google_oauth():
    """(client_id, client_secret) của ứng dụng Google riêng khi tệp dùng được, không thì None."""
    return google_oauth_tt()[1]


def google_oauth_tl_tt():
    """Tình trạng ứng dụng Google riêng cho phần đọc tài liệu, như google_oauth_tt; thêm ('trung', None) khi tệp này mang cùng client_id với ứng dụng
    sao lưu: hai phần phải là hai ứng dụng khác nhau (ứng dụng sao lưu chỉ có quyền drive.file, tài khoản sao lưu không dùng để đọc tài liệu)."""
    tt, cap = google_oauth_tt(GOOGLE_OAUTH_TL)
    sl = google_oauth_tt()[1]
    return ('trung', None) if cap and sl and cap[0] == sl[0] else (tt, cap)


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
    p = subprocess.Popen(lenh, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NOWIN, env=_env())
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
    return subprocess.run(lenh, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=het_gio, creationflags=NOWIN,
                          env=_env()).returncode


def _chay_rclone_ra(lenh, het_gio):
    """Chay rclone va lay chu no in ra (danh sach file kem ma Drive, danh sach Drive dung chung). Chi dung cho lenh liet ke: khong lenh nao in ma truy cap."""
    p = subprocess.run(lenh, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=het_gio, creationflags=NOWIN, env=_env())
    return p.returncode, p.stdout


_LINK_DN = re.compile(r'http://127\.0\.0\.1:53682/auth\?state=[A-Za-z0-9_\-]+')


def _chay_noi(lenh, het_gio, thay_link):
    """Chay rclone noi cloud va cho nguoi dieu hanh dang nhap xong. rclone tu mo trinh duyet; dong no in ra co duong link dang nhap
    (chi mo duoc tren chinh may nay), dua link do len trang de mo lai khi trinh duyet khong tu bat. Khong ghi dong nao cua rclone vao nhat ky,
    va khong doc dau ra chinh cua no: do la noi rclone in muc cau hinh vua tao."""
    p = subprocess.Popen(lenh, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, creationflags=NOWIN, env=_env())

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
                 noi_thu=os.path.join(KHO, '_DAU-NAO', 'Cho-xoa', 'thu-khoi-phuc'), remote_ma=REMOTE_MA, ds_remote=lambda: ds_remote(),
                 oauth=lambda: google_oauth_tt(), ten_cong_ty=TEN_CONG_TY, chay_ra=lambda lenh, het_gio: _chay_rclone_ra(lenh, het_gio),
                 nhay_cam=lambda ten: sensitive(ten), he_thong=SENS_HE_THONG, truoc=lambda: truoc_chep(), lac=lambda: cau_hinh_lac(),
                 remote_khac=(REMOTE_TL,), thu_muc_ma=THU_MUC_MA,
                 tu_chuan_bi=True)       # Drive đã nối và có khoá thì tự chép lượt đầu, thử khôi phục, đạt mới bật tự động (không đụng ổ ngoài)
backing = THU_KHO.khoa


def backup_run(auto=False):
    return THU_KHO.sao_luu(auto)
