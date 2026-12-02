# -*- coding: utf-8 -*-
"""Máy này đang gặp chuyện gì: Bàn Việc tự kiểm mỗi phút, nói cho người dùng bằng lời thường kèm việc cần làm,
và kể mã vấn đề về máy chủ (may-nay.json) để người điều hành biết trước khi người dùng phải gọi.

Về máy chủ chỉ đi mã và số đếm, không đi tên file hay đường dẫn (tên file có thể là giấy tờ riêng).
"""
import datetime
import os
import re
import shutil
import time
import urllib.parse

O_DAY = 2 * 1024 ** 3          # ổ chứa thư mục làm việc còn dưới chừng này thì báo
CHO_LAU = 30 * 60              # file của máy này chưa lên máy chủ quá chừng này giây thì báo

LOI = {   # mã -> (lời cho người dùng, việc cần làm)
    'mat-may-chu': ('Bàn Việc chưa thấy máy chủ.', 'Kiểm mạng của máy. File trong Gửi lên máy chủ vẫn nằm chờ, không mất; có mạng lại là gửi. Lâu không được thì báo người điều hành.'),
    'dong-bo-tat': ('Bộ đồng bộ (Syncthing) trên máy này không chạy, nên file không lên được máy chủ.', 'Khởi động lại máy. Vẫn vậy thì báo người điều hành.'),
    'o-day': ('Ổ đĩa của máy sắp đầy.', 'Dọn bớt file không cần (thùng rác, Tải về). Ổ đầy thì file mới không lưu và không gửi được.'),
    'gui-ket': ('Có file trong Gửi lên máy chủ chưa gửi được.', 'Thường do file đang mở (Excel, Word). Đóng file rồi bấm Gửi ngay.'),
    'dong-bo-loi': ('Có file trong thư mục làm việc không đồng bộ được.', 'Thường do tên file có ký tự lạ hay đường dẫn quá dài. Đổi tên file ngắn lại, bỏ ký tự lạ.'),
    'cho-lau': ('File của máy này chưa lên máy chủ hơn 30 phút.', 'Để máy bật và nối mạng. Lâu không được thì báo người điều hành.'),
    'dong-bo-ngoai': ('Thư mục làm việc đang nằm trong OneDrive, Google Drive hay Dropbox cá nhân: giấy tờ công ty bị đồng bộ ra ngoài.',
                      'Báo người điều hành ngay. Người điều hành sẽ dời thư mục làm việc ra chỗ khác (ví dụ C:\\BanViec).'),
    'trung-sua': ('Có file bị sửa cùng lúc ở hai nơi, nên có hai bản (tên có chữ sync-conflict).', 'Mở cả hai bản, giữ bản đúng, bỏ bản kia vào thùng rác.'),
    'bo-thang': ('Có file mới xuất hiện thẳng trong thư mục làm việc (bạn bỏ vào, hay trợ lý tạo ra): những file này lên máy chủ ngay, không kịp rút lại.',
                 'Lần sau bỏ vào Gửi lên máy chủ (lối tắt trên Desktop) để còn xem lại trước khi gửi. Gửi nhầm thì báo người điều hành.'),
    # bản 63: Bàn Việc tự lo Google Drive (lo_drive.py); về máy chủ chỉ đi mã và số đếm
    'drive-can-quan-tri': ('Chưa cài được Google Drive: máy cần người có quyền quản trị bấm Có.',
                           'Nhờ người quản trị máy ngồi cạnh, bấm Thử lại ở thẻ Chuẩn bị máy làm việc.'),
    'drive-tai-hong': ('Chưa tải được bộ cài Google Drive.', 'Kiểm mạng của máy rồi bấm Thử lại.'),
    'drive-bo-cai-hong': ('Bộ cài Google Drive tải về không đúng của Google hay cài bị lỗi.', 'Bấm Thử lại. Vẫn vậy thì báo người điều hành.'),
    'drive-chua-thay-ban': ('Google Drive trên máy chưa có thư mục bàn của bạn.',
                            'Bấm Mở trang thư mục bàn và thêm lối tắt; kiểm Google Drive trên máy đang dùng Gmail công ty cấp.'),
    'drive-loi-tat-lap': ('Thư mục bàn có một lối tắt đặt nhầm bên trong, làm thư mục lặp vòng.',
                          'Đừng xoá trên máy; báo người điều hành gỡ. Nếu là tệp hay thư mục bạn tự chép vào thì đổi tên nó.'),
    # B24 (research R-13): phần riêng của bàn (_hop-thu/ban-nay.json) có mà không đọc được; chỉ phát khi kieu_moi.BAT
    'ban-nay-hong': ('Bàn Việc chưa đọc được phần riêng của bàn từ máy chủ.', 'Nhắn người điều hành: phần riêng của bàn bị hỏng.'),
}
CHI_MAY = {'bo-thang', 'ban-nay-hong'}         # chỉ nhắc trên máy này, không kể về máy chủ
DONG_BO_NGOAI = ('onedrive', 'google drive', 'googledrive', 'my drive', 'dropbox', 'icloud drive', 'iclouddrive', 'box sync')
BO_QUA = {'_hop-thu', '_thien-khu', '_ky-nang', '_so-quy', '.stfolder', '.stversions', '.claude', 'Gui-len', 'Tai-lieu-nhan', 'Google-Drive',
          'Ngoai-thu-muc', 'Ke-toan', 'node_modules', '__pycache__'}
DUOI_GIAY_TO = ('.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', '.pdf', '.csv', '.odt', '.ods', '.rtf', '.jpg', '.jpeg', '.png', '.heic', '.zip', '.rar', '.7z')
QUET_LAI = 600                 # đi một vòng thư mục làm việc mười phút một lần


def trong_dong_bo_ngoai(thu_muc):
    """Thư mục làm việc có nằm trong thư mục đồng bộ cá nhân (OneDrive, Google Drive, Dropbox...) không."""
    p = os.path.normcase(os.path.abspath(thu_muc))
    for k in ('OneDrive', 'OneDriveCommercial', 'OneDriveConsumer'):
        g = os.environ.get(k)
        if g and (p + os.sep).startswith(os.path.normcase(os.path.abspath(g)) + os.sep):
            return True
    phan = [x.lower() for x in p.replace('\\', '/').split('/')]
    return any(x == d or x.startswith(d + ' -') for x in phan for d in DONG_BO_NGOAI)


def _di(thu_muc, now, toi_da=20000):
    """Một vòng thư mục làm việc: (file trùng do sửa cùng lúc, file giấy tờ bỏ thẳng vào trong 24 giờ qua)."""
    trung, thang, dem = [], [], 0
    for goc, ds, fs in os.walk(thu_muc):
        ds[:] = [d for d in ds if d not in BO_QUA and not d.startswith('.')]
        for f in fs:
            dem += 1
            if dem > toi_da:
                return trung, thang
            if '.sync-conflict-' in f:
                trung.append(f)
                continue
            if f.lower().endswith(DUOI_GIAY_TO) and not f.startswith(('~$', '.')):
                try:
                    st = os.stat(os.path.join(goc, f))
                except OSError:
                    continue
                if now - st.st_ctime < 86400:      # mới xuất hiện trong ngày (chép vào thì giờ tạo là lúc chép)
                    thang.append(f)
    return trung, thang


def ban_nay_hong(thu_muc):
    """Máy chủ đã ghi phần riêng của bàn mà doc_ban_nay() không đọc được (quá lớn, JSON hỏng, thiếu tên). Bàn mới chưa có tệp thì không phải hỏng."""
    import kieu_moi
    if not kieu_moi.BAT or not os.path.isfile(os.path.join(thu_muc, '_hop-thu', 'ban-nay.json')):
        return False
    import giao_dien                # nạp muộn: giao_dien nạp suc_khoe
    return giao_dien.doc_ban_nay(thu_muc) is None


def kiem(thu_muc, hg=None, st=None, ma_thu_muc=None, ma_may_chu=None, thay=True, now=None, nho=None):
    """Danh sách vấn đề: [{'ma', 'text', 'lam', 'so', 'ten'}]; 'ten' (tên file kẹt) chỉ để hiện trên máy này.
    st: hàm gọi Syncthing trên máy này (st(đường dẫn) -> json). nho: chỗ nhớ giữa các lần kiểm (lúc bắt đầu chờ)."""
    now = time.time() if now is None else now
    nho = {} if nho is None else nho
    ra = []

    def them(ma, so=1, ten=()):
        t, lam = LOI[ma]
        ra.append({'ma': ma, 'text': t, 'lam': lam, 'so': int(so), 'ten': [str(x)[:200] for x in list(ten)[:10]]})

    if not thay:
        them('mat-may-chu')
    if ban_nay_hong(thu_muc):
        them('ban-nay-hong')
    if trong_dong_bo_ngoai(thu_muc):
        them('dong-bo-ngoai')
    if now - nho.get('di_luc', 0) >= QUET_LAI:
        nho['di_luc'], nho['di'] = now, _di(thu_muc, now)
    trung, thang = nho.get('di') or ([], [])
    if trung:
        them('trung-sua', len(trung), trung)
    if thang:
        them('bo-thang', len(thang), thang)
    try:
        if shutil.disk_usage(thu_muc).free < O_DAY:
            them('o-day')
    except OSError:
        pass
    if hg is not None:
        ket = list(getattr(hg, 'so', {}).get('ket') or [])
        if ket:
            them('gui-ket', len(ket), ket)
    if st is None:
        return ra
    try:
        st('/rest/system/ping')
    except Exception:
        them('dong-bo-tat')
        return ra
    if not ma_thu_muc:
        return ra
    q = urllib.parse.quote(ma_thu_muc, safe='')
    try:
        loi = (st('/rest/folder/errors?folder=' + q) or {}).get('errors') or []
        if loi:
            them('dong-bo-loi', len(loi), [os.path.basename(str(x.get('path', ''))) for x in loi if isinstance(x, dict)])
    except Exception:
        pass
    if ma_may_chu and thay:
        try:
            c = st('/rest/db/completion?folder=%s&device=%s' % (q, urllib.parse.quote(ma_may_chu, safe=''))) or {}
            con = int(c.get('needItems') or 0) + int(c.get('needDeletes') or 0)
        except Exception:
            con = 0
        if con:
            nho.setdefault('cho_tu', now)
            if now - nho['cho_tu'] > CHO_LAU:
                them('cho-lau', con)
        else:
            nho.pop('cho_tu', None)
    return ra


_GIO = re.compile(r'(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.\d+)?(Z|[+-]\d\d:\d\d)?$')


def doc_gio(s):
    """Giờ kiểu Syncthing (2026-11-19T10:31:22.123456789+07:00) ra giây; 0 khi không có hay là năm 1970 (chưa thấy bao giờ)."""
    m = _GIO.match(str(s or ''))
    if not m:
        return 0
    try:
        t = datetime.datetime.fromisoformat(m.group(1) + ('+00:00' if m.group(2) in (None, 'Z') else m.group(2))).timestamp()
    except ValueError:
        return 0
    return int(t) if t > 365 * 86400 else 0


def noi_may_chu(st, ma_may_chu, now=None):
    """Máy này đang nối với máy chủ không: hỏi thẳng Syncthing trên máy này, không đoán theo tuổi bản trạng thái chung (bản 59).
    {'tt': 'noi' | 'mat' | '' (không hỏi được: Syncthing tắt, chưa biết mã máy chủ), 'lien_lac': lần cuối thấy máy chủ, 'luc': lúc hỏi}."""
    now = time.time() if now is None else now
    if st is None or not ma_may_chu:
        return {'tt': '', 'lien_lac': 0, 'luc': int(now)}
    try:
        c = ((st('/rest/system/connections') or {}).get('connections') or {}).get(ma_may_chu) or {}
    except Exception:
        return {'tt': '', 'lien_lac': 0, 'luc': int(now)}
    if c.get('connected'):
        return {'tt': 'noi', 'lien_lac': int(now), 'luc': int(now)}
    try:
        lan = doc_gio(((st('/rest/stats/device') or {}).get(ma_may_chu) or {}).get('lastSeen'))
    except Exception:
        lan = 0
    return {'tt': 'mat', 'lien_lac': lan, 'luc': int(now)}


def ma_gui(ds):
    """Phần kể về máy chủ: chỉ mã và số đếm."""
    return [{'ma': x['ma'], 'so': x['so']} for x in ds if x.get('ma') in LOI and x['ma'] not in CHI_MAY][:10]
