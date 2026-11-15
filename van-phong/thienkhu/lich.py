# -*- coding: utf-8 -*-
"""Việc định kỳ: chủ đặt một lần, trung tâm tự giao đúng giờ mỗi ngày, mỗi tuần hay mỗi tháng.
Ở đây chỉ có luật (hợp lệ, đến hạn, lần tới); đọc ghi file và giao việc do server làm."""
import datetime
import json
import os
import re

TOI_DA = 30
NHIP = {'ngay': 'mỗi ngày', 'ngay-lam': 'thứ Hai đến thứ Bảy', 'tuan': 'mỗi tuần', 'thang': 'mỗi tháng', 'tai-lieu': 'khi có tài liệu mới'}
TAI_LIEU = 'tai-lieu'           # không theo giờ: chạy khi một tài liệu của nhân viên vừa được đặt tên và xếp đúng mục
TRAN_NGAY = 20                  # số việc một quy tắc "khi có tài liệu mới" được tự giao trong một ngày
KIEU = ('viec', 'lon')          # viec: giao thẳng cho một người; lon: đưa đầu não lập kế hoạch
THU = ('thứ Hai', 'thứ Ba', 'thứ Tư', 'thứ Năm', 'thứ Sáu', 'thứ Bảy', 'Chủ nhật')
_GIO = re.compile(r'^([01]?\d|2[0-3]):([0-5]\d)$')


def _so(v, lo, hi, md):
    try:
        v = int(v)
    except (TypeError, ValueError):
        return md
    return v if lo <= v <= hi else md


def hop_le(b, nguoi_ds, vai_ds, now, muc_ds=()):
    """Trả về (lịch, lỗi). `now` là datetime lúc tạo: giờ hôm nay đã qua thì lần đầu chạy vào kỳ sau."""
    ten = ' '.join(str(b.get('ten', '')).split())[:60]
    viec = str(b.get('viec', '')).strip()[:1500]
    kieu = str(b.get('kieu', 'viec'))
    nhip = str(b.get('nhip', 'ngay'))
    muc = str(b.get('muc', '') or '').strip()
    m = _GIO.match('00:00' if nhip == TAI_LIEU else str(b.get('gio', '')).strip())
    nguoi = str(b.get('nguoi', ''))
    vai = str(b.get('vai', '') or '').strip().lower()
    if len(ten) < 3:
        return None, 'Đặt tên cho việc định kỳ, ít nhất 3 ký tự.'
    if len(viec) < 15:
        return None, 'Viết rõ việc cần làm mỗi kỳ, ít nhất 15 ký tự.'
    if kieu not in KIEU or nhip not in NHIP:
        return None, 'Kiểu việc hoặc nhịp lặp không hợp lệ.'
    if not m:
        return None, 'Giờ chạy viết dạng 08:30.'
    if nhip == TAI_LIEU and kieu != 'viec':
        return None, 'Việc khi có tài liệu mới phải giao thẳng cho một người, không qua đầu não lập kế hoạch.'
    if nhip == TAI_LIEU and muc not in muc_ds:
        return None, 'Chọn mục tài liệu: ' + ', '.join(muc_ds) + '.'
    if kieu == 'viec' and nguoi not in nguoi_ds:
        return None, 'Chọn người nhận việc có trong kho.'
    if vai and vai not in vai_ds:
        return None, 'Không có vai đó trong Chung\\Claude\\vai.'
    l = {'id': 'lich-' + now.strftime('%Y%m%d-%H%M%S'), 'ten': ten, 'viec': viec, 'kieu': kieu, 'nhip': nhip,
         'gio': '%02d:%02d' % (int(m.group(1)), int(m.group(2))), 'thu': _so(b.get('thu'), 0, 6, 0), 'ngay': _so(b.get('ngay'), 1, 28, 1),
         'nguoi': nguoi if kieu == 'viec' else '', 'vai': vai if kieu == 'viec' else '', 'bat': True, 'lan_cuoi': '', 'so_lan': 0, 'loi': '', 'tao': now.timestamp()}
    if nhip == TAI_LIEU:
        l.update(muc=muc, moc=now.timestamp(), ngay_dem='', dem=0)   # mốc: chỉ tài liệu được đặt tên sau lúc này mới tính
    elif _trung_ngay(l, now.date()) and (now.hour, now.minute) >= _hm(l):
        l['lan_cuoi'] = now.date().isoformat()      # không chạy bù ngay lúc vừa tạo
    return l, ''


def _hm(l):
    h, m = l['gio'].split(':')
    return int(h), int(m)


def _trung_ngay(l, d):
    if l['nhip'] == 'ngay':
        return True
    if l['nhip'] == 'ngay-lam':
        return d.weekday() < 6
    if l['nhip'] == 'tuan':
        return d.weekday() == l['thu']
    return d.day == l['ngay']


def den_han(l, now):
    """Đến giờ của kỳ hôm nay và hôm nay chưa chạy. Máy chủ tắt lúc đến giờ thì bật lại trong ngày vẫn chạy."""
    if l.get('nhip') == TAI_LIEU:
        return False
    return bool(l.get('bat')) and l.get('lan_cuoi') != now.date().isoformat() and _trung_ngay(l, now.date()) and (now.hour, now.minute) >= _hm(l)


def lan_toi(l, now):
    """Ngày giờ chạy lần tới, dạng chữ; rỗng khi lịch đang tắt."""
    if not l.get('bat'):
        return ''
    if l.get('nhip') == TAI_LIEU:
        return 'khi có tài liệu mới'
    for i in range(0, 40):
        d = now.date() + datetime.timedelta(days=i)
        if not _trung_ngay(l, d) or l.get('lan_cuoi') == d.isoformat():
            continue
        if i == 0 and (now.hour, now.minute) >= _hm(l):
            return 'trong phút tới'
        return '%s %s %02d/%02d' % (l['gio'], 'hôm nay' if i == 0 else 'ngày mai' if i == 1 else THU[d.weekday()], d.day, d.month)
    return ''


def mo_ta(l):
    if l.get('nhip') == TAI_LIEU:
        return 'khi có tài liệu mới thuộc mục ' + str(l.get('muc', ''))
    n = NHIP[l['nhip']] + (' vào ' + THU[l['thu']] if l['nhip'] == 'tuan' else ' ngày %d' % l['ngay'] if l['nhip'] == 'thang' else '')
    return '%s lúc %s' % (n, l['gio'])


def khop(l, tl, hom_nay):
    """Quy tắc "khi có tài liệu mới" có nhận tài liệu này không. tl là một dòng của sổ tài liệu kèm gan_luc (lúc được đặt tên).

    Nhận khi: quy tắc đang bật, đúng mục, tài liệu được đặt tên sau mốc của quy tắc, không phải của chính người nhận việc
    (kết quả người đó làm ra không được quay lại thành việc mới), và hôm nay quy tắc chưa chạm trần."""
    return (l.get('nhip') == TAI_LIEU and bool(l.get('bat')) and bool(tl.get('loai')) and tl.get('loai') == l.get('muc')
            and tl.get('gan_luc', 0) > l.get('moc', 0) and bool(tl.get('chu')) and tl.get('chu') != l.get('nguoi')
            and (l.get('ngay_dem') != hom_nay or l.get('dem', 0) < TRAN_NGAY))


def qua(l, tl):
    """Đưa mốc của quy tắc qua một tài liệu, dù có giao việc hay bỏ qua, để tài liệu đó không được xét lại."""
    l['moc'] = max(l.get('moc', 0), tl.get('gan_luc', 0))


def da_giao(l, tl, hom_nay, loi=''):
    """Ghi nhận một lần quy tắc "khi có tài liệu mới" đã thử giao việc cho một tài liệu."""
    qua(l, tl)
    l['dem'] = (l.get('dem', 0) if l.get('ngay_dem') == hom_nay else 0) + 1
    l.update(ngay_dem=hom_nay, lan_cuoi=hom_nay, loi=loi)
    if not loi:
        l['so_lan'] = l.get('so_lan', 0) + 1


def loi_viec(l, tl, ban):
    """Lời giao việc cho một tài liệu mới. ban là đường dẫn bản chép trong thư mục làm việc của người nhận."""
    return ('[Việc tự động “%s”: có tài liệu mới] %s\n\nTài liệu: “%s” (mục %s), của %s. Bản chép để đọc nằm ở %s trong thư mục làm việc. '
            'Không sửa bản chép; kết quả ghi thành file mới.' % (l['ten'], l['viec'], tl.get('nhan') or tl.get('ten'), tl.get('loai'), tl.get('chu'), ban))


def doc(path):
    try:
        with open(path, encoding='utf-8') as f:
            ds = json.load(f)
    except (OSError, ValueError):
        return []
    return [l for l in ds if isinstance(l, dict) and l.get('id') and l.get('nhip') in NHIP and l.get('kieu') in KIEU and _GIO.match(str(l.get('gio', '')))
            and (l.get('nhip') != TAI_LIEU or l.get('muc'))][:TOI_DA]


def ghi(path, ds):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tam = path + '.tam'
    with open(tam, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(ds, f, ensure_ascii=False, indent=1)
    os.replace(tam, path)
