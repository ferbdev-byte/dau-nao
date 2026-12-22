# -*- coding: utf-8 -*-
"""Quy tắc thuần của việc giữ hạng Google Maps (B146): các cụm từ khoá theo dõi mỗi ngày (B214: từ khoá chính trước, từ khoá phụ sau), xét tụt hạng, đối chiếu tên, địa chỉ, số điện thoại,
giờ mở cửa giữa Maps, website và page Facebook, chọn bài web cho bài đăng hồ sơ Google mỗi tuần, lời dặn soạn bài và soạn câu trả lời đánh giá.
Không đụng đĩa, không đụng mạng: phần đó ở phong/seo_map.py.

Chỉ cách hợp lệ của Google: không đổi tên doanh nghiệp, không đánh giá giả, không mua đánh giá, không báo cáo đối thủ, không tự đổi giờ."""
import re
import urllib.parse

from . import seo

CHINH = tuple(c['cum'] for c in seo.bo_tu_khoa(phu=False))      # B214: cùng bộ từ khoá với Search Console
PHU = tuple(c['cum'] for c in seo.bo_tu_khoa() if c['phu'])     # chỉ để biết trang phế liệu còn đứng đầu Maps không
CUM = CHINH + PHU
TAM = '@10.0125,105.0809,13z'       # tâm Rạch Giá: cùng một chỗ nhìn mỗi ngày thì hạng so được với nhau
TOI_DA = 20                          # đọc chừng ấy kết quả đầu; ngoài đó ghi 0 (không thấy)
BAI_TOI_DA = 1500                    # giới hạn chữ một bài cập nhật hồ sơ Google
TL_TOI_DA = 600                      # câu trả lời đánh giá ngắn
GIONG_TOI_DA = 0.6                   # hai câu trả lời chung quá chừng này phần chữ là lặp
GIA = re.compile(r'\d[\d.,]*\s*(?:đ\b|đồng|vnđ|vnd|k\b|nghìn|ngàn|triệu|tr\b)|giá\s*(?:chỉ|từ|tốt nhất|cao nhất|rẻ nhất)', re.I)


def url_tim(cum):
    return 'https://www.google.com/maps/search/%s/%s?hl=vi&gl=vn' % (urllib.parse.quote(cum), TAM)


def _ten(s):
    return ' '.join(seo.bo_dau(s).split())


def hang(ds, ten):
    """Vị trí (từ 1) của doanh nghiệp trong danh sách tên kết quả; 0 khi không có trong TOI_DA kết quả đầu.
    Khớp khi mọi từ của tên cấu hình có trong tên trên Maps ('Công Ty Bảo Long Scrap' khớp 'Công Ty TNHH Bảo Long Scrap')."""
    t = set(_ten(ten).split())
    for i, x in enumerate(ds[:TOI_DA]):
        if t and t <= set(_ten(x).split()):
            return i + 1
    return 0


def tut(cu, moi):
    """[(cụm, hạng cũ, hạng mới)] cho cụm tụt hạng hay rơi khỏi danh sách so với lượt trước. Lượt trước không thấy (0) thì không tính là tụt."""
    ra = []
    for c in CUM:
        a, b = int((cu or {}).get(c) or 0), int((moi or {}).get(c) or 0)
        if a and (not b or b > a):
            ra.append((c, a, b))
    return ra


def sdt(s):
    d = re.sub(r'\D', '', str(s or ''))
    return '0' + d[2:] if d.startswith('84') and len(d) > 10 else d


def gio_maps(ds):
    """Nhãn giờ trên Maps ('Thứ Hai,Mở cửa cả ngày, Sao chép giờ mở cửa') -> 'ca-ngay' khi mở 24 giờ, không thì nhãn có giờ đầu tiên."""
    for x in ds or []:
        if 'cả ngày' in str(x) or '24 giờ' in str(x):
            return 'ca-ngay'
    return next((str(x) for x in ds or [] if re.search(r'\d{1,2}[:h]\d{0,2}', str(x))), '')


def _khac(a, b):
    a, b = set(_ten(a).split()), set(_ten(b).split())
    return bool(a and b and not a <= b and not b <= a)


def nap(maps, web, fb):
    """Đối chiếu NAP. maps: {ten, dia_chi, sdt, gio} đọc trên Maps; web: tt['gbp'] của phòng Website (mục ten, dia_chi, sdt, gio);
    fb: {page, sdt} của phần Truyền thông. Trả [câu lệch]; bên nào thiếu dữ liệu thì không so mục đó. Chỉ báo, không tự sửa."""
    m, f = maps or {}, fb or {}
    w = {x.get('ma'): x.get('chu') for x in web or [] if isinstance(x, dict)}
    ra = []
    if _khac(m.get('ten'), w.get('ten')):
        ra.append('Tên trên Maps (%s) khác website (%s). Không đổi tên trên Maps khi chưa hỏi anh Cường.' % (m['ten'], w['ten']))
    if _khac(m.get('ten'), f.get('page')):
        ra.append('Tên page Facebook (%s) khác tên trên Maps (%s).' % (f['page'], m['ten']))
    so = [(k, sdt(v)) for k, v in (('Maps', m.get('sdt')), ('website', w.get('sdt')), ('Facebook', f.get('sdt'))) if sdt(v)]
    if len({v for _, v in so}) > 1:
        ra.append('Số điện thoại không giống nhau: ' + ', '.join('%s %s' % kv for kv in so) + '.')
    if m.get('dia_chi') and w.get('dia_chi'):
        dau = w['dia_chi'].split(',')[0].strip()       # phần số nhà, tên đường của website phải có trên Maps
        if _ten(dau) not in _ten(m['dia_chi']):
            ra.append('Địa chỉ trên Maps (%s) không có phần "%s" của website.' % (m['dia_chi'], dau))
    g = ' '.join(str(w.get('gio') or '').split())
    if m.get('gio') == 'ca-ngay' and g and '00:00' not in g:
        ra.append('Giờ trên Maps là Mở cửa cả ngày, website ghi %s. Anh Cường chọn giờ đúng rồi sửa bên sai; máy chủ không tự đổi giờ.' % g)
    elif m.get('gio') and m['gio'] != 'ca-ngay' and g and not set(re.findall(r'\d{1,2}', g)) & set(re.findall(r'\d{1,2}', m['gio'])):
        ra.append('Giờ trên Maps (%s) khác website (%s). Máy chủ không tự đổi giờ.' % (m['gio'], g))
    return ra


FTID = re.compile(r'!1s(0x[0-9a-f]{6,20}:0x[0-9a-f]{6,20})')
CHO_TEN = 86400         # tên mới gửi Google duyệt: quá chừng này chưa lên Maps thì báo


def ftid(url):
    """Mã nơi trong địa chỉ trang Maps ('!1s0x31a0...:0xbd4d...'); '' khi không có."""
    m = FTID.search(url or '')
    return m.group(1) if m else ''


def link_danh_gia(ten, ma):
    """Link mở thẳng ô viết đánh giá của hồ sơ trên Google (#lrd=<mã nơi>,3). '' khi chưa có mã nơi."""
    return 'https://www.google.com/search?q=%s#lrd=%s,3,,,,' % (urllib.parse.quote_plus(ten or ''), ma) if ma and ten else ''


def loi_nhan(ten, link):
    """Lời nhắn mẫu nhân viên chép gửi khách qua Zalo sau lần thu mua: chỉ xin đánh giá thật, không tặng quà, không xin số sao."""
    return ('Cảm ơn anh/chị đã giao dịch với %s. Nếu anh/chị thấy hài lòng, xin dành một phút viết vài dòng nhận xét về chúng tôi trên Google tại đây: %s'
            % (ten, link)) if link else ''


def _gon(s):
    return re.sub(r'[^a-z0-9]', '', seo.bo_dau(s))


def xet_ten(cho, hien, tu, now):
    """Tên chờ Google duyệt so với tên đang hiện trên Maps: 'len' khi đã lên, 'qua_han' khi quá CHO_TEN chưa lên, 'cho' khi còn chờ, '' khi không chờ gì."""
    if not cho:
        return ''
    if hien and _gon(cho) == _gon(hien):
        return 'len'
    return 'qua_han' if tu and now - tu >= CHO_TEN else 'cho'


def chon_bai(blog, da_dung):
    """Bài web cho bài đăng hồ sơ Google tuần này: bài blog đầu tiên (danh sách xếp mới trước) chưa dùng. None khi hết bài mới."""
    dung = set(da_dung or [])
    return next((u for u in blog or [] if u not in dung), None)


def meta(trang):
    """og:title, og:description, og:image của một trang web -> dict; thiếu thì chuỗi rỗng."""
    ra = {}
    for k in ('title', 'description', 'image'):
        m = re.search(r'<meta[^>]+property=["\']og:%s["\'][^>]+content=["\']([^"\']*)' % k, trang or '', re.I) \
            or re.search(r'<meta[^>]+content=["\']([^"\']*)["\'][^>]+property=["\']og:%s["\']' % k, trang or '', re.I)
        ra[k] = ' '.join((m.group(1) if m else '').split())
    return ra


def anh_trang(trang, goc):
    """Ảnh có thật trên một trang của site: <img> và og:image cùng tên miền, gỡ lớp /_next/image?url=, bỏ logo. Giữ thứ tự, bỏ trùng."""
    ra = []
    for x in re.findall(r'<img[^>]+src=["\']([^"\']+)', trang or '', re.I) + [meta(trang)['image']]:
        x = x.replace('&amp;', '&')
        if x.startswith('/_next/image'):
            x = urllib.parse.parse_qs(urllib.parse.urlsplit(x).query).get('url', [''])[0]
        x = urllib.parse.urljoin((goc or '').rstrip('/') + '/', x) if x else ''
        if x and 'logo' not in x.lower() and anh_that(x, goc) and x not in ra:
            ra.append(x)
    return ra


def chon_anh(cua_bai, chung, da_dung):
    """Ảnh của bài đăng: ảnh riêng của bài web; bài không có ảnh riêng thì ảnh thật khác của site, ảnh chưa dùng trước. '' khi site không có ảnh nào."""
    if cua_bai:
        return cua_bai[0]
    dung = list(da_dung or [])          # mới dùng trước: ảnh đã dùng thì lấy ảnh dùng lâu nhất
    return min(chung or [''], key=lambda x: (x in dung, -dung.index(x) if x in dung else 0))


def anh_that(url, goc):
    """Ảnh của bài phải nằm trên site của công ty (cùng tên miền, hay kho ảnh của site): không lấy ảnh ngoài, không vẽ ảnh."""
    mien = lambda u: urllib.parse.urlsplit(u or '').netloc.split(':')[0].lower().removeprefix('www.')      # noqa: E731
    a, b = mien(url), mien(goc)
    return bool(b and urllib.parse.urlsplit(url or '').scheme in ('http', 'https') and (a == b or a.endswith('.' + b)))


def loi_bai(m, url, ten, so):
    return ('Viết một bài cập nhật cho hồ sơ Google Maps của %s, tiếng Việt, 600 đến 1200 ký tự, giọng tự nhiên của doanh nghiệp địa phương ở Rạch Giá, An Giang.\n'
            'Chỉ dùng dữ kiện trong bài web dưới đây. Không nêu giá, không hứa giá, không bịa số liệu, không hashtag, không biểu tượng cảm xúc.\n'
            'Kết bằng một câu mời gọi %s.\nChỉ trả về đúng phần chữ của bài.\n\nTiêu đề bài web: %s\nTóm tắt: %s\nĐịa chỉ bài: %s'
            % (ten or 'công ty', ('số ' + so) if so else 'qua số trên hồ sơ', m.get('title', ''), m.get('description', ''), url))


def kiem_bai(chu):
    """Lỗi của bài soạn ra; rỗng khi dùng được."""
    chu = (chu or '').strip()
    if len(chu) < 200:
        return 'Bài quá ngắn.'
    if len(chu) > BAI_TOI_DA:
        return 'Bài dài quá %d ký tự.' % BAI_TOI_DA
    if GIA.search(chu):
        return 'Bài có nêu giá.'
    return ''


def loi_tra_loi(sao, noi_dung, dich_vu, cu):
    """Lời dặn soạn câu trả lời một đánh giá. cu: các câu trả lời đã dùng, để không lặp."""
    return ('Viết câu trả lời của chủ doanh nghiệp cho một đánh giá trên Google Maps, tiếng Việt, lịch sự, 2 đến 4 câu, dưới %d ký tự.\n'
            'Cảm ơn đúng điều khách nói. Nhắc tự nhiên một dịch vụ hợp với đánh giá trong danh sách và nhắc Rạch Giá một lần, không nhồi từ khoá.\n'
            'Đánh giá thấp thì xin lỗi, mời khách gọi lại để xử lý, không cãi. Không nêu giá, không hứa giảm giá, không xin khách sửa đánh giá.\n'
            'Viết khác hẳn các câu đã dùng dưới đây. Chỉ trả về câu trả lời.\n\nDịch vụ: %s\nSố sao: %s\nĐánh giá: %s\n\nCâu đã dùng:\n%s'
            % (TL_TOI_DA, ', '.join(dich_vu), sao or '?', (noi_dung or '(khách chỉ chấm sao, không viết chữ)')[:1500],
               '\n'.join('- ' + x[:300] for x in (cu or [])[-8:]) or '(chưa có)'))


def giong(a, b):
    """Tỉ lệ từ chung của hai câu (Jaccard trên chữ không dấu)."""
    x, y = set(_ten(a).split()), set(_ten(b).split())
    return len(x & y) / len(x | y) if x and y else 0.0


def kiem_tl(chu, cu):
    """Lỗi của câu trả lời soạn ra; rỗng khi dùng được."""
    chu = (chu or '').strip()
    if not chu or len(chu) > TL_TOI_DA:
        return 'Câu trả lời rỗng hay dài quá %d ký tự.' % TL_TOI_DA
    if GIA.search(chu):
        return 'Câu trả lời có nêu giá.'
    if any(giong(chu, x) > GIONG_TOI_DA for x in cu or []):
        return 'Câu trả lời giống một câu đã dùng.'
    return ''
