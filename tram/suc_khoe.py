# -*- coding: utf-8 -*-
"""Máy này đang gặp chuyện gì: Bàn Việc tự kiểm mỗi phút, nói cho người dùng bằng lời thường kèm việc cần làm,
và kể mã vấn đề về máy chủ (may-nay.json) để người điều hành biết trước khi người dùng phải gọi.

Về máy chủ chỉ đi mã và số đếm, không đi tên file hay đường dẫn (tên file có thể là giấy tờ riêng).
"""
import os
import shutil
import time

O_DAY = 2 * 1024 ** 3          # ổ chứa thư mục làm việc còn dưới chừng này thì báo

LOI = {   # mã -> (lời cho người dùng, việc cần làm)
    'mat-may-chu': ('Bàn Việc chưa thấy máy chủ.', 'Kiểm mạng của máy. File trong Gửi lên máy chủ vẫn nằm chờ, không mất; có mạng lại là gửi. Lâu không được thì báo người điều hành.'),
    'dong-bo-tat': ('Bộ đồng bộ trên máy này không chạy, nên file không lên được máy chủ.', 'Khởi động lại máy. Vẫn vậy thì báo người điều hành.'),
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
    'drive-can-quan-tri': ('Chưa cài được Google Drive: Windows cần người giữ mật khẩu quản lý máy bấm Có.',
                           'Nhờ người đó ngồi cạnh, rồi bấm Thử lại ở màn Chuẩn bị máy.'),
    'drive-tai-hong': ('Chưa tải được bộ cài Google Drive.', 'Kiểm mạng của máy rồi bấm Thử lại.'),
    'drive-bo-cai-hong': ('Tệp cài Google Drive vừa tải không phải của Google, hoặc cài bị lỗi.', 'Bấm Thử lại. Vẫn vậy thì báo người điều hành.'),
    'drive-chua-thay-ban': ('Google Drive trên máy chưa có thư mục bàn của bạn.',
                            'Bấm Mở trang thư mục bàn và thêm lối tắt; kiểm Google Drive trên máy đang dùng Gmail công ty cấp.'),
    'drive-loi-tat-lap': ('Thư mục bàn có một lối tắt đặt nhầm bên trong, làm thư mục lặp vòng.',
                          'Đừng xoá trên máy; báo người điều hành gỡ. Nếu là tệp hay thư mục bạn tự chép vào thì đổi tên nó.'),
    # B46 phần B: luật bls. của chủ và tệp luật công ty được quản lý
    'drive-sai-tai-khoan': ('Google Drive trên máy không đăng nhập bằng tài khoản bls. của bạn.',
                            'Đăng xuất tài khoản khác trong Google Drive, đăng nhập tài khoản bls.<tên> của công ty rồi bấm Kiểm tra lại.'),
    'quy-tac-bi-sua': ('Tệp luật công ty trên máy bị sửa hay xoá; Bàn Việc đã ghi lại bản của máy chủ.', 'Đừng sửa tệp luật công ty. Cần luật riêng thì viết vào LUAT-CUA-TOI.md.'),
    # B24 (research R-13): phần riêng của bàn (_hop-thu/ban-nay.json) có mà không đọc được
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
    if not os.path.isfile(os.path.join(thu_muc, '_hop-thu', 'ban-nay.json')):
        return False
    import giao_dien                # nạp muộn: giao_dien nạp suc_khoe
    return giao_dien.doc_ban_nay(thu_muc) is None


def kiem(thu_muc, hg=None, thay=True, now=None, nho=None):
    """Danh sách vấn đề: [{'ma', 'text', 'lam', 'so', 'ten'}]; 'ten' (tên file kẹt) chỉ để hiện trên máy này.
    nho: chỗ nhớ giữa các lần kiểm. B43: không còn hỏi đường đồng bộ."""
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
    return ra


def ma_gui(ds):
    """Phần kể về máy chủ: chỉ mã và số đếm."""
    return [{'ma': x['ma'], 'so': x['so']} for x in ds if x.get('ma') in LOI and x['ma'] not in CHI_MAY][:10]
