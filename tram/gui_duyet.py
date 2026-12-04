# -*- coding: utf-8 -*-
"""B59: người dùng tự bấm "Gửi sếp duyệt" trên một file của chính họ: Bàn Việc chuyển file đó sang ngăn 2_ChoDuyet trong thư mục bàn trên ổ Drive
của máy này; Google Drive for desktop tự đẩy lên, máy chủ kéo về ngay (tin bo-file của B57) và đưa vào hàng chờ của người duyệt.

Chuyển (đổi chỗ trong cùng ổ Drive), không chép: Drive giữ nguyên mã file, nên sổ phiên bản ở máy chủ vẫn là một lịch sử và người duyệt so được
với bản trước. Chỉ file máy chủ đã kể cho bàn (drive.tep của ban-nay.json, theo mã Drive): trang không đưa được đường dẫn nào. Không đè file
nào: trùng tên thì thêm " (2)". Không tạo thư mục nào trên Drive.

"Sửa và gửi lại" (file bị trả lại): mở file ngay trong ngăn Chờ duyệt để sửa; Bàn Việc nhớ giờ sửa của file, thấy file đã lưu lại thì báo máy chủ
kéo ngay. Bản mới tự vào lại hàng chờ của người duyệt (người duyệt chỉ xét bản mới nhất).
"""
import os
import threading
import time

CHO = '2_ChoDuyet'
NGAN_DUOC = ('lam', 'xong', '')          # ngăn file được gửi đi duyệt: Đang làm, Đã xong, hay nằm ngoài ba ngăn
THEO_GIU = 86400                         # nhớ file đang sửa chừng này giây
THEO = {}                                # đường dẫn file đang sửa -> (giờ sửa lúc mở, lúc mở)
_KHOA = threading.Lock()


def _tep(drive, ma):
    return next((t for t in (drive or {}).get('tep') or [] if isinstance(t, dict) and t.get('ma') == ma), None)


def duong(ban, drive, ma):
    """(đường dẫn trên máy, mục drive.tep) của file mã ma trong thư mục bàn ban. Sai thì ValueError kèm lời cho người dùng."""
    t = _tep(drive, ma) if isinstance(ma, str) and ma else None
    if not t:
        raise ValueError('Không thấy file này trong danh sách công ty vừa gửi về. Chờ ít phút rồi bấm lại.')
    phan = [p for p in str(t.get('duong') or '').replace('\\', '/').split('/') if p]
    if not phan or any(p in ('.', '..') or ':' in p for p in phan):
        raise ValueError('Không tìm ra chỗ để file này trên Drive của bạn.')
    goc = os.path.realpath(ban)
    p = os.path.join(goc, *phan)
    try:
        ngoai = os.path.commonpath([goc, os.path.realpath(p)]) != goc       # dữ liệu từ máy chủ: không cho ra ngoài thư mục bàn
    except ValueError:                                                      # khác ổ đĩa
        ngoai = True
    if ngoai:
        raise ValueError('Không tìm ra chỗ để file này trên Drive của bạn.')
    if not os.path.isfile(p):
        raise ValueError('File không còn ở chỗ cũ trên Drive của bạn (đã đổi tên hay chuyển đi). Chờ ít phút rồi bấm lại.')
    return p, t


def ngan_cho(ban):
    """Ngăn Chờ duyệt của thư mục bàn trên máy, hay ValueError khi chưa có (không tạo thư mục trên Drive)."""
    cho = os.path.join(ban, CHO)
    if not os.path.isdir(cho):
        raise ValueError('Chưa thấy thư mục Chờ duyệt trong Drive của bạn. Báo người điều hành.')
    return cho


def chuyen(ban, drive, ma):
    """Chuyển file mã ma sang 2_ChoDuyet. Trả về tên file ở chỗ mới."""
    p, t = duong(ban, drive, ma)
    if t.get('ngan') == 'cho':
        raise ValueError('File này đã nằm trong Chờ duyệt rồi.')
    if t.get('ngan') not in NGAN_DUOC:
        raise ValueError('File này không gửi đi duyệt được.')
    cho = ngan_cho(ban)
    ten = os.path.basename(p)
    goc, duoi = os.path.splitext(ten)
    with _KHOA:
        i = 1
        while os.path.exists(os.path.join(cho, ten)):
            i += 1
            ten = '%s (%d)%s' % (goc, i, duoi)
        os.rename(p, os.path.join(cho, ten))         # Windows: rename không đè file đang có
    return ten


def mo_sua(ban, drive, ma, now=None):
    """Đường dẫn file bị trả lại (đang ở Chờ duyệt) để mở ra sửa; bắt đầu canh giờ sửa của nó."""
    p, t = duong(ban, drive, ma)
    if t.get('ngan') != 'cho':
        raise ValueError('File này không còn ở Chờ duyệt. Bấm Gửi sếp duyệt để gửi lại.')
    now = time.time() if now is None else now
    with _KHOA:
        THEO[p] = (os.path.getmtime(p), now)
    return p


def da_sua(now=None):
    """Tên các file đang canh vừa được lưu lại (mỗi file một lần), để báo máy chủ kéo ngay. Dọn file đã quá hạn canh hay không còn."""
    now = time.time() if now is None else now
    ra = []
    with _KHOA:
        for p, (m, luc) in list(THEO.items()):
            try:
                moi = os.path.getmtime(p)
            except OSError:
                moi = None
            if moi is not None and moi != m:
                ra.append(os.path.basename(p))
            if moi is None or moi != m or now - luc > THEO_GIU:
                del THEO[p]
    return ra
