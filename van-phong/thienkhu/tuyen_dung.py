# -*- coding: utf-8 -*-
"""Tự đăng tin tuyển dụng vào nhóm việc làm (B126, luật chủ 18/12/2026: mọi bài đăng đều tự động): quy tắc thuần, không đụng đĩa, mạng hay trình duyệt.

- Tối đa 4 nhóm một ngày, hai bài cách nhau ít nhất 15 phút, chỉ từ 7:30 tới 10:30 giờ máy. Mỗi nhóm một lần mỗi 7 ngày: tính cả bài thấy trên
  Facebook (mục Nội dung của bạn trong nhóm) mà sổ không có, như bài người khác đăng tay bằng cùng tài khoản.
- Nhóm còn bài cũ đang chờ duyệt thì bỏ qua nhóm đó hôm nay. Bốn câu mở xoay vòng, phần thân giữ nguyên, kèm ảnh poster.
- Facebook báo spam, chặn hay hết hạn mức thì dừng cả ngày và báo chủ.
Sổ nằm trong sổ nhóm (khoá 'td'): {'tat', 'nhom': [{id, ten}], 'nhom_luc', 'dang': [lượt, mới trước], 'mo_cuoi', 'dung_ngay', 'dung_ly'}."""
import re
import time

from .duyet_nhom import khong_dau

TOI_DA_NGAY, CACH, LAP = 4, 15 * 60, 7 * 86400
GIO_DAU, GIO_CUOI = 7 * 60 + 30, 10 * 60 + 30           # phút trong ngày
XEM_MOI_LUOT = 3                                         # số nhóm xem tối đa một lượt (nhóm bỏ qua thì xem nhóm kế)
TIM_LAI = 86400                                          # đọc lại danh sách nhóm đã tham gia mỗi ngày
GIU = 300
TEN_MO = 'ABCD'
DA = ('ok', 'thay')                                      # nhóm đã có bài: máy chủ đăng, hay thấy trên Facebook
TU_VIEC = re.compile(r'\b(viec lam|tim viec|tuyen dung|tuyen nguoi|tuyen gap|can tuyen|tim nguoi)\b')
CHAN = ('spam', 'tạm thời bị chặn', 'bị chặn', 'bị hạn chế', 'giới hạn số lần', 'giới hạn tần suất', 'đạt giới hạn', 'hết hạn mức', 'tiêu chuẩn cộng đồng',
        "you're temporarily blocked", 'temporarily blocked', 'we limit how often', 'restricted', 'community standards', 'try again later', 'thử lại sau')


def ngay(now):
    return time.strftime('%Y-%m-%d', time.localtime(now))


def trong_khung(now):
    t = time.localtime(now)
    return GIO_DAU <= t.tm_hour * 60 + t.tm_min <= GIO_CUOI


def la_nhom_viec(ten):
    return bool(TU_VIEC.search(khong_dau(ten)))


def bi_chan(chu):
    """Chữ Facebook hiện (hộp thoại, thông báo) có dấu hiệu chặn, spam hay hết hạn mức: trả cụm chữ gặp, không thì rỗng."""
    n = re.sub(r'\s+', ' ', str(chu or '')).lower().replace('’', "'")
    return next((c for c in CHAN if c in n), '')


THANG = ('january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december')


def gan_day(gio, now, ngay_toi_da=7):
    """Chữ giờ đăng Facebook hiện ('2 giờ', 'Hôm qua', '3 ngày', '17 tháng 12', 'December 17, 2025') là trong ngay_toi_da ngày gần đây.
    Không đọc được thì coi là gần đây: thà bỏ một nhóm còn hơn đăng trùng."""
    g = khong_dau(gio)
    m = re.match(r'(\d{1,2}) thang (\d{1,2})(?:,? (\d{4}))?', g) or re.match(r'(%s) (\d{1,2})(?:, (\d{4}))?' % '|'.join(THANG), g)
    if not m:                                   # "17 tháng 12" là ngày, không phải 17 tháng trước: xét ngày trước
        m = re.match(r'(\d+)\s*(giay|phut|gio|ngay|tuan|thang|nam|s|m|h|d|w|min|mins|hr|hrs)(?![a-z])', g)
        if m:
            n, dv = int(m.group(1)), m.group(2)
            so_ngay = 0 if dv in ('giay', 'phut', 'gio', 's', 'm', 'h', 'min', 'mins', 'hr', 'hrs') else n if dv in ('ngay', 'd') else n * 7 if dv in ('tuan', 'w') else 10 ** 4
            return so_ngay < ngay_toi_da
        return True                             # "vừa xong", "hôm qua", hay chữ lạ
    a, b, nam = m.groups()
    d, th = (int(a), int(b)) if a.isdigit() else (int(b), THANG.index(a) + 1)
    hom = time.localtime(now)
    y = int(nam) if nam else hom.tm_year - (1 if (th, d) > (hom.tm_mon, hom.tm_mday) else 0)
    try:
        luc = time.mktime((y, th, d, 12, 0, 0, 0, 0, -1))
    except (OverflowError, ValueError):
        return True
    return now - luc < ngay_toi_da * 86400


def bai(mo, than):
    return str(mo).strip() + '\n\n' + str(than).strip()


def mo_ke(td, so_mo):
    """Chỉ số câu mở kế tiếp, xoay vòng."""
    return (int(td.get('mo_cuoi', -1)) + 1) % so_mo if so_mo else 0


def hom_nay_gio(gio, now):
    """Chữ giờ đăng là hôm nay ('vừa xong', '20 phút', '3 giờ' khi bây giờ đã quá 3 giờ sáng)."""
    g = khong_dau(gio)
    if re.match(r'(vua xong|just now)', g):
        return True
    m = re.match(r'(\d+)\s*(giay|phut|gio|s|m|h|min|mins|hr|hrs)(?![a-z])', g)
    return bool(m) and (m.group(2) not in ('gio', 'h', 'hr', 'hrs') or int(m.group(1)) <= time.localtime(now).tm_hour)


def da_dang_hom_nay(td, now):
    """Số nhóm đã có bài của tài khoản hôm nay: máy chủ đăng, hay thấy trên Facebook (người khác đăng tay) với giờ đăng hôm nay."""
    d = ngay(now)
    return sum(1 for x in td.get('dang') or [] if ngay(x.get('luc') or 0) == d and (x.get('kq') == 'ok' or (x.get('kq') == 'thay' and x.get('hom_nay'))))


def duoc_dang(td, now):
    """Lý do chưa được đăng lúc này (rỗng khi được): Facebook chặn hôm nay, ngoài giờ, đủ 4 nhóm, chưa đủ 15 phút."""
    if td.get('dung_ngay') == ngay(now):
        return 'Facebook đã báo chặn hay hết hạn mức hôm nay: %s' % (td.get('dung_ly') or '')
    if not trong_khung(now):
        return 'ngoài giờ đăng (7:30 tới 10:30)'
    if da_dang_hom_nay(td, now) >= TOI_DA_NGAY:
        return 'hôm nay đã đăng đủ %d nhóm' % TOI_DA_NGAY
    cuoi = max((x.get('luc') or 0 for x in td.get('dang') or [] if x.get('kq') in ('ok', 'loi', 'chan')), default=0)
    if now - cuoi < CACH:
        return 'chưa đủ %d phút từ lần đăng trước' % (CACH // 60)
    return ''


def chon(ds, td, now):
    """(nhóm kế cần đăng hay None, lý do khi None). ds: [{id, ten}] theo thứ tự ưu tiên."""
    ly = duoc_dang(td, now)
    if ly:
        return None, ly
    dang = td.get('dang') or []
    d = ngay(now)
    gan = {}
    for x in dang:
        n = x.get('nhom')
        if (x.get('kq') in DA and now - (x.get('luc') or 0) < LAP) or (x.get('kq') in ('cho', 'loi') and ngay(x.get('luc') or 0) == d):
            gan[n] = True
    lan = {}
    for x in dang:
        if x.get('kq') in DA:
            lan[x.get('nhom')] = max(lan.get(x.get('nhom'), 0), x.get('luc') or 0)
    con = [g for g in ds if g.get('id') and g['id'] not in gan]
    if not con:
        return None, 'mọi nhóm đã có bài trong 7 ngày hay đã xem hôm nay'
    return min(con, key=lambda g: lan.get(g['id'], 0)), ''      # nhóm lâu chưa đăng nhất trước; min giữ thứ tự ds khi bằng nhau


def ghi(td, **x):
    """Thêm một dòng nhật ký (mới trước)."""
    td['dang'] = ([x] + list(td.get('dang') or []))[:GIU]
    return x
