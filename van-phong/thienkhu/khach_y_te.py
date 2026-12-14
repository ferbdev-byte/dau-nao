# -*- coding: utf-8 -*-
"""Quy tắc thuần của phần Khách y tế (B100): danh sách cơ sở y tế trong tỉnh để chào hợp đồng thu gom chất thải y tế.
Không đụng đĩa, không đụng mạng: phần đó ở phong/khach_y_te.py.

- Chỉ giữ thông tin của CƠ SỞ (tên, loại, địa chỉ, số điện thoại công khai, nguồn), không bao giờ thông tin riêng của bác sĩ hay nhân viên.
- Nguồn tự động: dữ liệu bản đồ mở OpenStreetMap (thẻ công khai của địa điểm), mỗi đợt một lần hỏi, tối đa DOT cơ sở mới. Nguồn tay: người trong
  công ty chép từ Google Maps, website hay trang Facebook của chính cơ sở, kèm đường dẫn nguồn.
- Khách tự gửi form Nhận báo giá trên website: vào danh sách với trạng thái Mới, khách tự liên hệ.
- Không gửi tin nào: chỉ soạn sẵn mẫu tin để người trong công ty tự gửi."""
import re
from urllib.parse import urlsplit

DOT = 50                    # tối đa chừng ấy cơ sở mới mỗi đợt
CACH_DOT = 24 * 3600        # hai đợt tìm cách nhau ít nhất chừng ấy (chạy chậm)
GIU = 2000
TT = {'moi': 'Mới, khách tự liên hệ', 'chua': 'Chưa liên hệ', 'da-lh': 'Đã liên hệ', 'bao-gia': 'Đã báo giá', 'ky': 'Đã ký', 'khong': 'Không quan tâm'}
LOAI = ('Phòng khám', 'Nha khoa', 'Bệnh viện, trạm y tế', 'Nhà thuốc có tiêm chích', 'Spa, thẩm mỹ viện', 'Phòng xét nghiệm', 'Khác')
# vùng tìm: tỉnh An Giang mới, gồm Kiên Giang cũ (bản đồ có thể còn ranh giới cũ, nên hỏi cả hai tên)
OVERPASS = 'https://overpass-api.de/api/interpreter'
HOI_OSM = ('[out:json][timeout:90];area["admin_level"="4"]["name"~"An Giang|Kiên Giang"]->.a;('
           'nwr["amenity"~"^(clinic|dentist|hospital|doctors)$"](area.a);nwr["healthcare"~"^(clinic|dentist|hospital|doctor|laboratory)$"](area.a);'
           'nwr["shop"="beauty"]["name"~"[Tt]hẩm [Mm]ỹ"](area.a););out center tags 400;')
SDT = re.compile(r'(?:\+?84|0)\d{8,10}')
# lịch nạp theo tuần (B102): đợt đầu Rạch Giá, rồi từ thứ Hai 21/12/2026 (giờ Việt Nam) mỗi tuần một khu, 30 tới 50 cơ sở do chính cơ sở đăng.
# Hết vòng thì quay lại khu đầu: lọc trùng giữ danh sách không lặp, đợt sau chỉ thêm cơ sở mới mở.
KHU_DAU = 'Rạch Giá'
LICH_KHU = ('Long Xuyên', 'Châu Đốc', 'Hà Tiên', 'Phú Quốc', 'Tân Hiệp, Châu Thành', 'Hòn Đất, Kiên Lương', 'Tân Châu, An Phú',
            'Tịnh Biên, Tri Tôn', 'Thoại Sơn, Châu Phú', 'Chợ Mới, Phú Tân', 'Giồng Riềng, Gò Quao', 'An Biên, An Minh, U Minh Thượng, Vĩnh Thuận')
TUAN_DAU = 1797786000       # 00:00 thứ Hai 21/12/2026, giờ Việt Nam
TUAN = 7 * 86400


def khu_tuan(now):
    """Khu đến lượt nạp trong tuần chứa now."""
    i = int((now - TUAN_DAU) // TUAN)
    return LICH_KHU[i % len(LICH_KHU)] if i >= 0 else KHU_DAU


def lich(now, so_tuan=6):
    """Các tuần tới: [{khu, tu}] với tu là đầu tuần (giây)."""
    dau = TUAN_DAU + max(0, int((now - TUAN_DAU) // TUAN)) * TUAN if now >= TUAN_DAU else TUAN_DAU
    ra = [{'khu': KHU_DAU, 'tu': TUAN_DAU - TUAN}] if now < TUAN_DAU else []
    return ra + [{'khu': khu_tuan(dau + i * TUAN), 'tu': dau + i * TUAN} for i in range(so_tuan - len(ra))]


def _mot(s, dai):
    return re.sub(r'\s+', ' ', str(s or '')).strip()[:dai]


def so_dt(s):
    """Số điện thoại công khai về dạng 0xxxxxxxxx; không đúng dạng thì rỗng. Nhiều số thì lấy số đầu."""
    d = re.sub(r'[\s.\-()]', '', str(s or '').split(';')[0].split(',')[0])
    if not SDT.fullmatch(d):
        return ''
    return '0' + d[3:] if d.startswith('+84') else '0' + d[2:] if d.startswith('84') else d


def loai_osm(t):
    a, h, s = t.get('amenity', ''), t.get('healthcare', ''), t.get('shop', '')
    if a == 'dentist' or h == 'dentist':
        return 'Nha khoa'
    if a == 'hospital' or h == 'hospital':
        return 'Bệnh viện, trạm y tế'
    if h == 'laboratory':
        return 'Phòng xét nghiệm'
    if s == 'beauty':
        return 'Spa, thẩm mỹ viện'
    return 'Phòng khám'


def tu_osm(j):
    """Các cơ sở trong câu trả lời Overpass: [{ma, ten, loai, dia_chi, sdt, web, nguon, link}]. Chỉ thẻ của địa điểm; bỏ chỗ không có tên."""
    ra = []
    for e in (j or {}).get('elements') or []:
        t = e.get('tags') if isinstance(e, dict) and isinstance(e.get('tags'), dict) else {}
        ten = _mot(t.get('name'), 160)
        if not ten or e.get('type') not in ('node', 'way', 'relation') or not str(e.get('id', '')).isdigit():
            continue
        dc = _mot(t.get('addr:full'), 300) or ', '.join(x for x in (_mot(t.get(k), 120) for k in (
            'addr:housenumber', 'addr:street', 'addr:subdistrict', 'addr:quarter', 'addr:district', 'addr:city', 'addr:province')) if x)
        web = next((_mot(t.get(k), 300) for k in ('website', 'contact:website', 'contact:facebook', 'facebook') if str(t.get(k, '')).startswith('https://')), '')
        ra.append({'ma': 'osm-%s-%s' % (e['type'][0], e['id']), 'ten': ten, 'loai': loai_osm(t), 'dia_chi': dc,
                   'sdt': so_dt(t.get('phone') or t.get('contact:phone')), 'web': web, 'nguon': 'OpenStreetMap',
                   'link': 'https://www.openstreetmap.org/%s/%s' % (e['type'], e['id'])})
    return ra


def _khoa(c):
    return (re.sub(r'\W+', '', c.get('ten', '').lower()), c.get('sdt') or c.get('dia_chi', '').lower()[:40])


def them_dot(ds, moi, now, toi_da=DOT):
    """Thêm tối đa toi_da cơ sở chưa có (trùng mã, hay trùng tên cùng số điện thoại hoặc địa chỉ). Trả số đã thêm."""
    co = {c['ma'] for c in ds} | {_khoa(c) for c in ds}
    n = 0
    for c in moi:
        if n >= toi_da:
            break
        if c['ma'] in co or _khoa(c) in co:
            continue
        ds.append(dict(c, tt=c.get('tt') or 'chua', luc=now, luc_tt=now))
        co |= {c['ma'], _khoa(c)}
        n += 1
    return n


def _dong(chu, nhan):
    m = re.search(r'(?im)^%s:\s*(.+)$' % re.escape(nhan), chu or '')
    return _mot(m.group(1), 300) if m else ''


def tu_khach(l):
    """Một yêu cầu form Nhận báo giá của website (hub /leads) thành một dòng Mới, khách tự liên hệ. Form đó ghi tên CƠ SỞ vào ô tên.
    None nếu thiếu mã, tên, hay không phải form Nhận báo giá (form liên hệ chung ghi tên người: để trong trang quản trị, không chép sang)."""
    if not isinstance(l, dict) or not re.fullmatch(r'[0-9a-fA-F\-]{36}', str(l.get('id', ''))) or not _mot(l.get('name'), 160):
        return None
    tin = str(l.get('message') or '')
    m = re.search(r'Gửi từ form Nhận báo giá, trang (/[a-z0-9\-/]{0,80})', tin)
    if not m:
        return None
    return {'ma': 'web-' + str(l['id']).lower(), 'ten': _mot(l.get('name'), 160), 'loai': _dong(tin, 'Loại hình')[:60] or 'Khác',
            'dia_chi': _dong(tin, 'Địa chỉ'), 'sdt': so_dt(l.get('phone')), 'web': '', 'nguon': 'Form Nhận báo giá (%s)' % m.group(1), 'link': '',
            'dich_vu': _mot(l.get('service'), 80), 'khoi_luong': _dong(tin, 'Khối lượng ước tính')[:100], 'tt': 'moi'}


def tu_tay(chu, now):
    """Một cơ sở người trong công ty thêm tay: "Tên | Loại | Địa chỉ | SĐT | Đường dẫn nguồn". Trả (dòng, '') hay (None, lý do)."""
    p = [x.strip() for x in str(chu or '').split('|')]
    if len(p) != 5:
        return None, 'Ghi đúng năm phần, cách nhau bằng dấu |: Tên | Loại | Địa chỉ | SĐT | Đường dẫn nguồn.'
    ten, loai, dc, sdt, link = p
    if not 2 <= len(ten) <= 160:
        return None, 'Tên cơ sở chưa đúng.'
    u = urlsplit(link)
    if u.scheme != 'https' or not u.hostname or len(link) > 500:
        return None, 'Đường dẫn nguồn phải là trang https của cơ sở trên Google Maps, Facebook hay website của cơ sở.'
    if sdt and not so_dt(sdt):
        return None, 'Số điện thoại chưa đúng.'
    h = u.hostname
    nguon = 'Google Maps' if re.search(r'(^|\.)(google\.[a-z.]+|goo\.gl)$', h) else 'Facebook' if re.search(r'(^|\.)(facebook\.com|fb\.com)$', h) else \
        'Zalo' if re.search(r'(^|\.)zalo\.me$', h) else 'Website của cơ sở'
    return {'ma': 'tay-%d' % int(now * 1000), 'ten': _mot(ten, 160), 'loai': loai if loai in LOAI else 'Khác', 'dia_chi': _mot(dc, 300),
            'sdt': so_dt(sdt), 'web': '', 'nguon': nguon, 'link': link}, ''


def tu_nap(chu, now):
    """Một đợt nạp (B102): mỗi dòng một cơ sở như tu_tay; dòng trống và dòng bắt đầu bằng # bỏ qua. Trả ([dòng], [(số dòng, lý do)])."""
    ra, loi = [], []
    for i, d in enumerate(str(chu or '').splitlines(), 1):
        if not d.strip() or d.lstrip().startswith('#'):
            continue
        c, ly = tu_tay(d, now + len(ra) / 1000)        # mã tay-<mili giây> khác nhau cho từng dòng
        if c:
            ra.append(c)
        else:
            loi.append((i, ly))
    return ra, loi


def mau_tin(c, cong_ty, sdt, trang):
    """Ba mẫu tin Zalo (chào, nhắc sau một tuần, sau báo giá; đọc được khi gọi) và một thư soạn sẵn cho một cơ sở.
    Người trong công ty tự gửi; không giá, không giấy phép, không dọa thanh tra."""
    ten, ct = c.get('ten') or 'anh chị', cong_ty or 'công ty chúng tôi'
    loi = ('Chào %s. Bên em là %s, thu gom chất thải y tế theo hợp đồng cho phòng khám, nha khoa, nhà thuốc, spa ở An Giang và vùng Kiên Giang cũ. '
           'Lịch thu gom định kỳ, mỗi lần có biên bản bàn giao, báo giá theo khối lượng.' % (ten, ct))
    goi = ' Nếu cơ sở mình cần, anh chị nhắn lại hoặc gọi %s.' % sdt if sdt else ' Nếu cơ sở mình cần, anh chị nhắn lại giúp em.'
    them = ' Thông tin thêm: %s' % trang if trang else ''
    return {'zalo': loi + goi + them,
            'nhac': ('Chào %s. Tuần trước bên em (%s) có nhắn về việc thu gom chất thải y tế theo hợp đồng. Em hỏi lại xem cơ sở mình đã có đơn vị '
                     'thu gom chưa. Nếu cần, bên em ghé xem lượng chất thải rồi gửi báo giá theo khối lượng.' % (ten, ct)) + goi,
            'sau_bao_gia': ('Chào %s. Bên em (%s) đã gửi báo giá thu gom chất thải y tế cho cơ sở mình. Anh chị cần hỏi thêm gì, hay muốn đổi lịch '
                            'thu gom cho hợp, cứ nhắn em. Khi cơ sở thấy được, bên em gửi hợp đồng để anh chị xem trước.' % (ten, ct)) + goi,
            'thu_tieu_de': 'Thu gom chất thải y tế theo hợp đồng cho %s' % (c.get('ten') or 'cơ sở'),
            'thu': 'Kính gửi %s,\n\n%s%s\n\n%sTrân trọng,\n%s' % (c.get('ten') or 'Quý cơ sở', loi, goi, ('Thông tin dịch vụ: %s\n\n' % trang) if trang else '', cong_ty or '')}


def dem(ds):
    return {k: sum(1 for c in ds if c.get('tt') == k) for k in TT}
