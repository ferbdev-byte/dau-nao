# -*- coding: utf-8 -*-
"""B265a: quy tắc thuần của cầu nối máy chủ với bot Zalo (bot chạy trên cùng máy, gọi /api/zalo). Không đụng đĩa, mạng.

Người dùng bot nhận theo Zalo uid, không theo tên Zalo (tên đổi được). Bảng nối uid -> người nằm ngoài git (zalo-nguoi.json cạnh
so-do-nguoi.json): {"nguoi": [{"uid": "<số>", "ten": "<tên trong sơ đồ người>", "ban": "<bàn, có thể trống>", "lay_tep": true,
"xem_tai_lieu": true, "duyet": false, "khong_gioi_han": false}]}. lay_tep: được bot gửi tệp ngay; không thì chỉ xin, người có "duyet" duyệt trên Bàn Việc.
khong_gioi_han: true thì người đó không bị giới hạn TRAN_NGAY lần mỗi ngày (chủ đặt cho người điều hành; ai không có cờ vẫn giữ giới hạn).
Quyền do mã này quyết, không do Claude: chữ trong tin nhắn hay trong tài liệu chỉ là chữ để tìm.
"""
import re
import time
import unicodedata

TRAN_NGAY = 20                   # mỗi người tối đa chừng này lần gửi (tệp, hay một lần xin ảnh) mỗi ngày; vượt thì ngừng tới 0h hôm sau
CHON_TOI_DA = 5                  # danh sách 1-2-3 cho chọn khi nhiều tệp gần giống
CHON_SONG = 30 * 60              # giây danh sách chọn còn dùng được
GIAO = ('gui_tep', 'gui_anh')    # dòng sổ tính vào giới hạn ngày
_UID = re.compile(r'\d{5,25}')
_DEM = ('anh', 'em', 'chi', 'cho', 'xin', 'gui', 'lay', 'tim', 'giup', 'gium', 'voi', 'minh', 'toi', 'cai', 'file', 'tep', 'tap tin',
        'ban', 'di', 'nhe', 'nha', 'a', 'coi', 'xem', 'giao', 'mot', 'cai')


def _n(s):
    return ' '.join(unicodedata.normalize('NFC', str(s or '')).casefold().split())


def kd(s):
    """Chữ thường bỏ dấu."""
    s = unicodedata.normalize('NFD', _n(s)).replace('đ', 'd')
    return ''.join(c for c in s if unicodedata.category(c) != 'Mn')


def uid_hop_le(u):
    return isinstance(u, str) and bool(_UID.fullmatch(u))


def bo_zca(u):
    u = str(u or '').strip()
    return u[4:] if u.startswith('zca:') else u


def doc_nguoi(j):
    """Bảng nối đã lọc: uid phải là số, mỗi uid một dòng (trùng thì bỏ cả hai cho chắc), tên không trống."""
    ds = j.get('nguoi') if isinstance(j, dict) else None
    ra, dem = [], {}
    for x in ds if isinstance(ds, list) else []:
        if not isinstance(x, dict):
            continue
        uid = bo_zca(x.get('uid'))
        ten = ' '.join(str(x.get('ten') or '').split())[:80]
        if not uid_hop_le(uid) or not ten:
            continue
        dem[uid] = dem.get(uid, 0) + 1
        ra.append({'uid': uid, 'ten': ten, 'ban': ' '.join(str(x.get('ban') or '').split())[:80],
                   'lay_tep': x.get('lay_tep') is True, 'xem_tai_lieu': x.get('xem_tai_lieu') is True, 'duyet': x.get('duyet') is True,
                   'khong_gioi_han': x.get('khong_gioi_han') is True})
    return [x for x in ra if dem[x['uid']] == 1]


def tim(ds, uid):
    uid = bo_zca(uid)
    return next((x for x in ds if x['uid'] == uid), None) if uid_hop_le(uid) else None


def la_nguoi_duyet(ds, ten):
    return bool(ten) and any(x['duyet'] and _n(x['ten']) == _n(ten) for x in ds)


def nua_dem(now):
    t = time.localtime(now)
    return time.mktime((t.tm_year, t.tm_mon, t.tm_mday, 0, 0, 0, 0, 0, -1))


def dem_hom_nay(so, uid, now):
    """Số lần gửi hôm nay (giờ máy chủ) của một uid, tính từ lần gỡ chặn gần nhất hôm nay."""
    dau = nua_dem(now)
    n = 0
    for d in sorted((d for d in so if d.get('uid') == uid and dau <= d.get('luc', 0) <= now), key=lambda d: d['luc']):
        if d.get('viec') == 'mo_chan':
            n = 0
        elif d.get('viec') in GIAO:
            n += 1
    return n


def con_luot(so, uid, now, khong_gioi_han=False):
    """khong_gioi_han: người có cờ này trong bảng nối (chủ duyệt) không bị giới hạn ngày; sổ vẫn ghi từng lần gửi."""
    return khong_gioi_han or dem_hom_nay(so, uid, now) < TRAN_NGAY


def bi_chan(so, now, khong_han=()):
    """uid -> số lần đã gửi hôm nay, cho người đã chạm giới hạn và đã bị từ chối vì thế (người vừa chạm mà chưa xin thêm thì không báo).
    khong_han: các uid không bị giới hạn (không bao giờ là người bị chặn, kể cả khi sổ còn dòng từ chối cũ)."""
    dau = nua_dem(now)
    ra = {}
    for d in so:
        uid = d.get('uid')
        if d.get('viec') == 'tu_choi' and d.get('ly') == 'qua_han_muc' and dau <= d.get('luc', 0) <= now and uid not in khong_han and not con_luot(so, uid, now):
            ra[uid] = dem_hom_nay(so, uid, now)
    return ra


def cau_tim(q):
    """Phần tên tệp trong câu xin: bỏ chữ đệm ở đầu và cuối ("gửi anh file ...", "... giúp em nhé")."""
    tu = ' '.join(str(q or '').split())[:200].strip(' .!?').split(' ')
    while tu and kd(tu[0]) in _DEM:
        tu.pop(0)
    while tu and kd(tu[-1]) in _DEM:
        tu.pop()
    return ' '.join(tu)


def so_chon(chu):
    """Tin "2", "số 2", "chọn 2", "lấy số 2": số thứ tự trong danh sách vừa gửi; không phải thì None."""
    m = re.fullmatch(r'(?:(?:chon|lay|gui|so|file|tep)\s+)*(\d{1,2})', kd(chu).strip(' .!'))
    return int(m.group(1)) if m else None


def dong_chon(i, d):
    noi = 'Drive công ty' if d.get('khu') == 'drive' else 'kho lưu trữ'
    return '%d. %s · %s · %s' % (i, d['ten_hien'], d.get('ngay') or '', noi)


def chu_chon(ds, q):
    dau = 'Có %d tệp gần giống "%s"' % (len(ds), q) if len(ds) > 1 else 'Không có tệp khớp đủ "%s". Tệp gần nhất' % q
    return (dau + '. Nhắn số để chọn:\n' + '\n'.join(dong_chon(i + 1, d) for i, d in enumerate(ds))
            + '\nKhông có tệp cần tìm thì gõ tên rõ hơn.')
