# -*- coding: utf-8 -*-
"""B78 phần 2 (chủ 12:26): gợi ý kỹ năng thư viện hợp việc của một người. Quy tắc thuần: không đụng đĩa, không gọi AI, không dịch vụ ngoài.

So theo cụm hai tiếng (bỏ dấu, chữ thường): tên kỹ năng 'doi-chieu-cong-no' cho các cụm 'doi chieu', 'chieu cong', 'cong no'. Một kỹ năng hợp khi
cụm trong tên hay mô tả của nó trùng cụm trong (a) tên và từ khoá các loại việc người đó làm, (b) chữ các việc gần đây của người đó, (c) các câu
người đó tìm tài liệu. Cụm có trong quá nhiều kỹ năng của thư viện ('khach hang') không tính. Lý do ghi bằng chữ của chính người đó."""
import collections
import re
import unicodedata

DEM = frozenset('cua cho va la cac nhung mot trong voi de khi thi nay do ban toi duoc co khong nhu theo tu ra vao len xuong nao gi ai sau truoc '
                'moi hay se da dang roi cung lai giup minh anh chi em ong ba'.split())
TOI_DA = 20


def _tu(s):
    """[(khoá không dấu, chữ gốc viết thường)] các tiếng của một đoạn; gạch nối trong tên kỹ năng là dấu cách."""
    ra = []
    for w in re.findall(r'\w+', unicodedata.normalize('NFC', str(s or '').replace('-', ' ')).lower()):
        k = ''.join(c for c in unicodedata.normalize('NFD', w.replace('đ', 'd')) if unicodedata.category(c) != 'Mn')
        if k.isascii() and k.isalnum():
            ra.append((k, w))
    return ra


def cum(s):
    """{cụm hai tiếng không dấu: chữ gốc}; bỏ cụm chỉ gồm tiếng đệm hay có số."""
    t, ra = _tu(s), {}
    for (a, x), (b, y) in zip(t, t[1:]):
        if not (a in DEM and b in DEM) and not (a.isdigit() or b.isdigit()):
            ra.setdefault(a + ' ' + b, x + ' ' + y)
    return ra


def _thuong(s):
    s = ' '.join(str(s or '').split())
    return s[:1].lower() + s[1:]


def goi_y(thu_vien, loai=(), viec=(), tim=(), bo=(), toi_da=TOI_DA):
    """thu_vien [{'khoa', 'ten', 'mo_ta'}]; loai [(tên loại việc, [từ khoá])]; viec, tim [chữ]; bo: khoá không gợi ý (đã kéo về).
    -> [{'khoa', 'diem', 'ly_do'}] điểm cao trước, tối đa `toi_da`."""
    kn = [(x['khoa'], dict(cum(x.get('ten')), **cum(x.get('mo_ta')))) for x in thu_vien if x.get('khoa') not in bo]     # mô tả có dấu: lý do viết theo nó
    df = collections.Counter(c for x in thu_vien for c in set(cum(x.get('ten'))) | set(cum(x.get('mo_ta'))))
    chung = {c for c, n in df.items() if n > max(3, len(thu_vien) // 4)}
    L = [(ten, set().union(*(cum(t) for t in [ten] + list(tu))) - chung) for ten, tu in loai]
    V, T = [cum(x) for x in viec], [cum(x) for x in tim]
    ra = []
    for khoa, Sd in kn:
        S = set(Sd) - chung
        if not S:
            continue
        ly = []                                     # (điểm, câu)
        for ten, c in L:
            if c & S:
                ly.append((5, 'Vì bạn làm %s.' % _thuong(ten)))
        for ds, w, cau in ((V, 2, lambda n, x: 'Vì %d việc gần đây nhắc %s.' % (n, x)),
                           (T, 1, lambda n, x: ('Vì bạn hay tìm “%s”.' if n > 1 else 'Vì bạn từng tìm “%s”.') % x)):
            trung = [c for c in ds if c.keys() & S]
            if trung:
                k, _ = collections.Counter(k for c in trung for k in c.keys() & S).most_common(1)[0]
                goc = next(c[k] for c in trung if k in c)          # sổ tìm chỉ giữ câu đã bỏ dấu: lấy chữ có dấu của kỹ năng khi có
                ly.append((min(w * len(trung), 5 * w), cau(len(trung), Sd[k] if Sd[k] != k else goc)))
        if ly:
            ly.sort(key=lambda x: -x[0])
            ra.append({'khoa': khoa, 'diem': sum(d for d, _ in ly), 'ly_do': ly[0][1]})
    ra.sort(key=lambda x: (-x['diem'], x['khoa']))
    return ra[:toi_da]
