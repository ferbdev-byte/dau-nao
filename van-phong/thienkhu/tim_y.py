# -*- coding: utf-8 -*-
"""B265a-3: tìm tài liệu theo ý người hỏi qua tin nhắn ("công văn mới nhất", "biên bản nghiệm thu", "giấy phép môi trường", "có hd mua bán ... ko").

Phần `hieu` là quy tắc thuần: bỏ chữ đệm ("có", "gửi", "giúp", "ạ", "ko"...), nhận ra LOẠI giấy tờ (Công văn, Biên bản, Giấy tờ pháp lý,
Hợp đồng, Báo giá, Hoá đơn...), ý "mới nhất", và các KHOÁ còn lại (mỗi khoá có vài cách viết: "giấy phép môi trường" ~ GPMT).
Phần `tim` tìm trong sổ mục lục (tai_lieu.mo): khoá khớp ở TÊN (tên file, tên đã đặt) hơn ở TIÊU ĐỀ (đầu nội dung) hơn ở nội dung đã đọc;
không dấu; mới nhất theo NGÀY CỦA GIẤY TỜ (tên, rồi ngày ghi trong nội dung; không có thì ngày sửa tệp). Không gọi mạng, không gọi mô hình.

Luật nhận kết quả (không vơ tệp lạ): mọi khoá HIẾM (ít tài liệu có) phải khớp; khoá thường gặp (mua, bán, cấp, số...) chỉ cộng điểm.
Không có khoá hiếm mà có loại thì trả các tài liệu của loại đó, mới nhất trước."""
import datetime
import math
import re
import sqlite3

from . import tai_lieu as tl

# chữ đệm bỏ ở mọi chỗ: lời xin, từ hỏi cuối câu, lời lịch sự. Đã bỏ dấu (mới/môi cùng là "moi" nên "moi" KHÔNG ở đây).
DEM = frozenset('co khong ko k hong hok ha nha nhe nhi oi giup gium dum voi gui goi lay xin cho tim kiem coi xem muon cua la gi nao duoc '
                'nhung cac file tep tap tin vui ak ah a'.split())
# chữ đệm chỉ bỏ ở đầu và cuối câu: đứng giữa có thể là tên người hay tên giấy tờ (Minh Châu, Thanh Chi)
DEM_BIEN = frozenset('anh em chi minh toi cai ban di can'.split())
# cụm nhiều chữ: (các chữ đã bỏ dấu) -> (các cách viết, loại hay ''). Cụm dài đứng trước.
CUM = (
    (('giay', 'phep', 'moi', 'truong'), ('giay phep moi truong', 'gpmt'), 'Giấy tờ pháp lý'),
    (('dang', 'ky', 'moi', 'truong'), ('dang ky moi truong', 'dkmt'), 'Giấy tờ pháp lý'),
    (('ho', 'so', 'nang', 'luc'), ('ho so nang luc', 'hsnl'), ''),
    (('ho', 'so', 'nhan', 'su'), (), 'Hồ sơ nhân sự'),
    (('giay', 'to', 'phap', 'ly'), (), 'Giấy tờ pháp lý'),
    (('giay', 'phep'), ('giay phep',), 'Giấy tờ pháp lý'),
    (('cong', 'van'), (), 'Công văn'),
    (('bien', 'ban'), (), 'Biên bản'),
    (('hop', 'dong'), (), 'Hợp đồng'),
    (('bao', 'gia'), (), 'Báo giá'),
    (('hoa', 'don'), (), 'Hoá đơn'),
    (('phieu', 'can'), (), 'Phiếu cân'),
    (('cong', 'no'), (), 'Công nợ'),
    (('nghiem', 'thu'), ('nghiem thu',), ''),
    (('thanh', 'ly'), ('thanh ly',), ''),
    (('phe', 'lieu'), ('phe lieu',), ''),
    (('moi', 'truong'), ('moi truong',), ''),
    (('hd',), (), 'Hợp đồng'),
    (('bg',), (), 'Báo giá'),
)
MOI = re.compile(r'\b(moi nhat|gan nhat|gan day|vua roi|vua gui|moi gui|moi ve|moi nhan|moi cap nhat|cuoi cung)\b')
MOI_DAU = re.compile(r'\bmới\b')            # có dấu: "mới", không phải "môi"
NGAY = re.compile(r'\b(thang|ngay)\b|\d{1,2}\s*[/\-.]\s*\d{1,2}')   # câu có tháng, ngày: luật riêng của tim_tep lo
TOI_DA_UNG = 400          # số tài liệu tối đa xét điểm sau khi khoá đã khớp
DAU_TIEU_DE = 400         # số chữ đầu nội dung coi là tiêu đề
SUA_MOI = 7               # ngày: tệp sửa trong chừng này ngày gần đây thì ngày sửa tính là ngày của giấy tờ
DAU_NGAY = 4000          # số chữ đầu nội dung tìm ngày của giấy tờ ("ngày 17 tháng 9 năm 2026")


def _tu(s):
    return re.findall(r'[0-9a-z]+', tl.chuan(s))


def hieu(hoi):
    """{'loai', 'moi', 'khoa': [[cách viết,...],...], 'sach'} hay None khi câu có tháng, ngày (tim_tep lo) hay không còn gì để tìm.
    sach: câu đã bỏ chữ đệm, đưa cho đường tìm cũ khi cần."""
    goc = ' '.join(str(hoi or '').split())[:300]
    chu = tl.chuan(goc)
    if NGAY.search(chu):
        return None
    moi = bool(MOI.search(chu) or MOI_DAU.search(goc.lower()))
    chu = MOI.sub(' ', chu)
    tu = [t for t in _tu(chu) if t not in DEM]
    while tu and tu[0] in DEM_BIEN:
        tu.pop(0)
    while tu and tu[-1] in DEM_BIEN:
        tu.pop()
    loai, khoa, i = '', [], 0
    while i < len(tu):
        for cum, alts, lo in CUM:
            if tuple(tu[i:i + len(cum)]) == cum:
                loai = loai or lo
                if alts:
                    khoa.append(list(alts))
                i += len(cum)
                break
        else:
            t = tu[i]
            if t == 'moi' and len(tu) <= 2 and loai:      # "công văn mới": chỉ có chữ "mới" đi kèm loại
                moi = True
            elif t != 'nam' or not (i + 1 < len(tu) and re.fullmatch(r'20\d\d', tu[i + 1])):
                khoa.append([t])
            i += 1
    if not khoa and not loai and not moi:
        return None
    return {'loai': loai, 'moi': moi, 'khoa': khoa, 'sach': ' '.join(tu)}


def _fts(alts):
    ra = []
    for a in alts:
        t = a.split()
        ra.append('"%s"' % ' '.join(t) if len(t) > 1 else '"%s"*' % t[0] if len(t[0]) >= 4 else '"%s"' % t[0])
    return ra[0] if len(ra) == 1 else '(%s)' % ' OR '.join(ra)


def _ngay_hop_le(y, m, d, today):
    try:
        x = datetime.date(int(y), int(m), int(d or 1))
    except ValueError:
        return None
    return x if 2000 <= x.year and x <= today + datetime.timedelta(days=1) else None


_N_TEN = (
    (re.compile(r'(?<!\d)(20\d\d)[-_.](\d{1,2})[-_.](\d{1,2})(?!\d)'), lambda g: (g[0], g[1], g[2])),
    (re.compile(r'(?<!\d)(\d{1,2})[-_.](\d{1,2})[-_.](20\d\d)(?!\d)'), lambda g: (g[2], g[1], g[0])),
    (re.compile(r'(?<!\d)(20\d\d)(\d{2})(\d{2})(?!\d)'), lambda g: (g[0], g[1], g[2])),
    (re.compile(r'(?<!\d)(\d{1,2})[-_.](20\d\d)(?!\d)'), lambda g: (g[1], g[0], 1)),
)
_N_CHU = (
    re.compile(r'ngay\s*(\d{1,2})\s*(?:thang|[/.\-])\s*(\d{1,2})\s*(?:nam|[/.\-])\s*(20\d\d)'),
    re.compile(r'(?<!\d)(\d{1,2})\s*[/.\-]\s*(\d{1,2})\s*[/.\-]\s*(20\d\d)(?!\d)'),
)


def ngay_giay_to(ten, dau_chu, mtime, today=None):
    """(ngày, nguồn) của giấy tờ: 'ten' (ngày trong tên tệp), 'chu' (ngày ghi ở đầu nội dung), hay 'sua' (ngày sửa tệp, chỉ khi hai nơi kia không có)."""
    today = today or datetime.date.today()
    t = tl.chuan(ten)
    for mau, lay in _N_TEN:
        for m in mau.finditer(t):
            y, mo, d = lay(m.groups())
            x = _ngay_hop_le(y, mo, d, today)
            if x:
                return x, 'ten'
    dau = tl.chuan(dau_chu or '')
    for mau in _N_CHU:
        for m in mau.finditer(dau):
            d, mo, y = m.groups()
            x = _ngay_hop_le(y, mo, d, today)
            if x:
                return x, 'chu'
    return datetime.date.fromtimestamp(mtime or 0), 'sua'


def _ids(c, q, cot=''):
    try:
        return {r[0] for r in c.execute('SELECT rowid FROM tim WHERE tim MATCH ?', ((('{%s} : ' % cot) if cot else '') + q,))}
    except sqlite3.Error:
        return set()


def _co(text, alts):
    return any(re.search(r'(?<![0-9a-z])%s' % re.escape(a), text) for a in alts)


def tim(db, y, n=30, khu=None, ket=None, now=None):
    """(danh sách, chắc) cho ý `y` (kết quả của hieu). Mỗi tài liệu kèm 'ngay' = ngày của giấy tờ, 'nguon_ngay'. ket['bac'] ghi cách ra."""
    ket = {} if ket is None else ket
    ket['bac'] = 'khong-ra'
    today = datetime.date.fromtimestamp(now) if now else datetime.date.today()
    c = tl.mo(db)
    try:
        loc, them = (' AND tl.khu = ?', (khu,)) if khu else ('', ())
        tong = c.execute('SELECT count(*) FROM tl WHERE 1=1' + loc.replace('tl.', ''), them).fetchone()[0] or 1
        tran = max(3, tong // 20)
        kh = []       # mỗi khoá: (cách viết, tập id khớp ở tên, tập id khớp ở bất cứ đâu, có hiếm không, trọng số)
        for alts in y['khoa']:
            q = _fts(alts)
            ten, moi_ = _ids(c, q, 'ten nhan'), _ids(c, q)
            kh.append((alts, ten, moi_ | ten, len(moi_ | ten) <= tran, 1 + math.log((tong + 1) / (len(moi_ | ten) + 1))))
        hiem = [k for k in kh if k[3]]
        if kh and not hiem and not y['loai']:
            return [], False            # chỉ toàn chữ thường gặp, không có loại: không đủ để chọn tài liệu
        ids_loai = None
        if y['loai']:
            ids_loai = {r[0] for r in c.execute('SELECT id FROM tl WHERE gan = 1 AND loai = ?' + loc.replace('tl.', ''), (y['loai'],) + them)}
        qua = []          # (nhóm, id) theo từng lượt: có loại thì lượt 1 trong loại, lượt 2 ở mọi loại (khi có khoá hiếm)
        luot = [ids_loai, None] if ids_loai is not None and hiem else [ids_loai]
        for pool in luot:
            if not kh:
                ung = set(pool or ())
            else:
                ung = set().union(*(k[2] for k in kh))
                if pool is not None:
                    ung &= pool
            if not ung:
                continue
            ung = sorted(ung)[:TOI_DA_UNG * 5]
            dau = {}
            for i in range(0, len(ung), 400):
                cum = ung[i:i + 400]
                for r in c.execute('SELECT rowid, substr(chu, 1, %d) FROM tim WHERE rowid IN (%s)' % (DAU_NGAY, ','.join('?' * len(cum))), cum):
                    dau[r[0]] = r[1] or ''
            diem = {}
            for rid in ung:
                muc, ok, ten_hiem = 0.0, True, False
                rong = pool is None and bool(y['loai'])      # lượt rộng (mọi loại) khi người hỏi nêu loại: phải khớp ở tên hay tiêu đề, nhắc trong nội dung không đủ
                for alts, ten, moi_, h, w in kh:
                    m = 2 if rid in ten else 1 if rid in moi_ and _co(dau.get(rid, '')[:DAU_TIEU_DE], alts) else 0.5 if rid in moi_ else 0
                    if h and (m < 1 if rong else not m):
                        ok = False
                        break
                    muc += w * m
                    ten_hiem = ten_hiem or (h and m == 2)
                if ok and (ten_hiem or not rong):            # lượt rộng: ít nhất một khoá hiếm khớp ở TÊN (tên tệp, tên đã đặt)
                    diem[rid] = muc
            if diem:
                qua = sorted(diem, key=lambda r: -diem[r])[:TOI_DA_UNG]
                ket['bac'] = 'y-loai' if pool is not None else 'y-khoa'
                break
        if not qua:
            return [], False
        ds = []
        for i in range(0, len(qua), 400):
            cum = qua[i:i + 400]
            ds += [tl._dong(r) for r in c.execute('SELECT ' + tl.COT + ' FROM tl WHERE tl.id IN (%s)' % ','.join('?' * len(cum)), cum)]
        ds = tl.bo_trung(sorted(ds, key=lambda d: qua.index(d['id'])))
        ds = [d for d in ds if not la_tep_thu(d['ten'])]        # lọc trước khi tính "chắc": tệp thử mà đứng đầu thì "chắc" sai
        if not ds:
            return [], False
        for d in ds:
            dau_chu = dau.get(d['id'], '')
            x, nguon = ngay_giay_to(d['ten'], dau_chu, _mtime(c, d['id']), today)
            d['ngay'], d['nguon_ngay'] = x.strftime('%d/%m/%Y'), nguon
            # ngày sửa tệp trên máy chủ thường là lúc kéo từ Drive về, không phải ngày của giấy tờ: chỉ tin khi tệp mới về (tệp vừa được đưa lên)
            d['_x'] = x if nguon != 'sua' or (today - x).days <= SUA_MOI else datetime.date.min
        # điểm cao trước; "mới nhất" hay cùng điểm thì ngày của giấy tờ mới trước
        if y['moi']:
            ds.sort(key=lambda d: (d['_x'], -qua.index(d['id'])), reverse=True)
        else:
            ds.sort(key=lambda d: (-round(_diem(kh, d['id']), 6), -d['_x'].toordinal()))
        chac = _chac(y, kh, ds)
        for d in ds:
            d.pop('_x', None)
        return ds[:n], chac
    finally:
        c.close()


TEP_THU = re.compile(r'^(thu_|thunghiem\.|(finalcheck|recheck\d*)-\d+\.png$)')


def la_tep_thu(ten):
    """Tệp thử của người làm (THU_*, thunghiem, ảnh finalcheck/recheck) nằm lẫn trong Drive: không phải giấy tờ thật, trợ lý không đưa ra.
    Tệp vẫn ở nguyên trên Drive và trong sổ; chỉ bỏ khỏi câu trả lời của trợ lý."""
    return bool(TEP_THU.match(tl.chuan(ten).replace(' ', '')))


def _mtime(c, rid):
    r = c.execute('SELECT mtime FROM tl WHERE id = ?', (rid,)).fetchone()
    return r[0] if r else 0


def _diem(kh, rid):
    return sum(w * (2 if rid in ten else 1 if rid in moi_ else 0) for _a, ten, moi_, _h, w in kh)


def _chac(y, kh, ds):
    """Chắc (máy gửi ngay) khi chỉ một tài liệu đủ điều kiện và mọi khoá hiếm khớp ngay ở tên; hay hỏi 'mới nhất' mà ngày của giấy tờ
    (không phải ngày sửa tệp) của tài liệu đầu mới hơn hẳn tài liệu thứ hai."""
    if not ds:
        return False
    if y['moi']:
        if ds[0]['_x'] == datetime.date.min:
            return False
        return len(ds) == 1 or ds[0]['_x'] > ds[1]['_x']
    if y['loai'] and ds and ds[0]['loai'] not in (y['loai'], 'Khác', ''):
        return False                # nêu "hoá đơn" mà tệp đủ khoá là hợp đồng: đưa để chọn, không gửi ngay
    return len(ds) == 1 and any(k[3] and ds[0]['id'] in k[1] for k in kh)
