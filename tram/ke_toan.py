# -*- coding: utf-8 -*-
"""Sổ sách kế toán: kế toán làm số liệu bằng công cụ quen dùng, cuối ngày bỏ file vào một thư mục, máy tự đồng bộ về máy chủ.

Thư mục đó là Ke-toan trong thư mục làm việc của bàn có tài khoản kế toán. Syncthing đồng bộ cả thư mục làm việc, nên file để vào là tự về
máy chủ; không có bước gửi nào. Bàn Việc chỉ giúp ba việc: mở đúng thư mục, nhận file thả vào (xếp theo ngày), và kể lại hôm nay đã bỏ vào gì.
Bàn Việc không đọc nội dung file, không tính toán gì trên số liệu. Trợ lý không ghi được vào thư mục này.

Quy trình của công ty. Cách làm từng việc không nằm trong đầu người đang ngồi bàn này mà nằm ở công ty: mỗi việc là một kỹ năng chung trong
Chung\\Claude\\ky-nang, gồm tờ hướng dẫn SKILL.md (phần đầu ghi `ban: ke-toan`) và file mẫu mau-*.csv hoặc mau-*.xlsx. Bàn Việc bày các việc đó
ra màn hình kế toán: tạo sổ tháng này từ mẫu, mở sổ, xem tờ hướng dẫn. Người mới ngồi vào bàn là có đủ để làm tiếp.
"""
import datetime
import json
import os
import re
import time

import ghi_an_toan as gat

THU_MUC = 'Ke-toan'
KY_NANG = 'ky-nang'                       # trong thư mục Chung\Claude đã đồng bộ về máy này
HOP_THU, QUY_TRINH = '_hop-thu', 'quy-trinh'   # bản các quy trình của bàn kế toán do máy chủ đặt vào hộp thư của chính bàn này
_TEN = re.compile(r'[a-z0-9][a-z0-9\-]{0,39}$')
MAU_TOI_DA = 5000000
_BO = ('~$', '.', '~syncthing~')          # file tạm của Office, file ẩn, file Syncthing đang chép dở


def _luc(st):
    """Lúc file vào thư mục hoặc được sửa lần cuối, lấy cái muộn hơn: chép một file cũ vào hôm nay thì vẫn tính là hôm nay."""
    return max(st.st_mtime, st.st_ctime)


def liet_ke(goc):
    """Mọi file trong một thư mục sổ sách: [(đường dẫn tương đối, số byte, lúc vào)]. Bỏ file tạm và file ẩn."""
    ra = []
    for d, con, tep in os.walk(goc):
        con[:] = [c for c in con if not c.startswith('.')]
        for f in tep:
            if f.startswith(_BO) or f.lower() in ('desktop.ini', 'thumbs.db') or f.endswith('.tmp') or gat.MAU_TAM.match(f):
                continue
            p = os.path.join(d, f)
            try:
                st = os.stat(p)
            except OSError:
                continue
            ra.append((os.path.relpath(p, goc), st.st_size, _luc(st)))
    return ra


def xem(thu_muc, now=None):
    """Cho màn hình của kế toán: hôm nay đã bỏ vào những file nào, mấy ngày gần đây mỗi ngày bao nhiêu file."""
    now = time.time() if now is None else now
    goc = os.path.join(thu_muc, THU_MUC)
    ds = liet_ke(goc)
    ngay = lambda t: datetime.date.fromtimestamp(t).isoformat()     # noqa: E731
    nay = ngay(now)
    hom_nay = sorted((x for x in ds if ngay(x[2]) == nay), key=lambda x: -x[2])
    dem = {}
    for _ten, _kb, luc in ds:
        if ngay(luc) != nay:
            dem[ngay(luc)] = dem.get(ngay(luc), 0) + 1
    return {'thu_muc': goc, 'ngay': nay, 'so_hom_nay': len(hom_nay), 'tong': len(ds),
            'hom_nay': [{'ten': t.replace('\\', '/'), 'kb': max(1, kb // 1024), 'luc': luc} for t, kb, luc in hom_nay[:60]],
            'gan_day': [{'ngay': k, 'so': dem[k]} for k in sorted(dem, reverse=True)[:7]]}


def _to(p):
    """Một tờ hướng dẫn: (phần đầu dạng dict, tên việc, phần thân)."""
    with open(p, encoding='utf-8-sig', errors='replace') as f:
        chu = f.read(40000).replace('\r\n', '\n')
    meta, than = {}, chu
    if chu.startswith('---\n'):
        cuoi = chu.find('\n---', 4)
        if cuoi > 0:
            for ln in chu[4:cuoi].split('\n'):
                k, s, v = ln.partition(':')
                if s and ln[:1] not in (' ', '\t'):
                    meta[k.strip().lower()] = ' '.join(v.strip().strip('"\'').split())
            than = chu[cuoi + 4:].lstrip('\n')
    m = re.search(r'^# (.+)$', than, re.M)
    return meta, (m.group(1).strip() if m else ''), than


def _mau(goc):
    """Tên file mẫu của một quy trình: mau-*.xlsx trước (file Excel thật của công ty), không có thì mau-*.csv (Bàn Việc dựng thành Excel)."""
    try:
        ten = sorted(os.listdir(goc))
    except OSError:
        return ''
    for duoi in ('.xlsx', '.csv'):
        for f in ten:
            if f.lower().startswith('mau-') and f.lower().endswith(duoi) and not f.startswith('~$') and os.path.isfile(os.path.join(goc, f)):
                return f
    return ''


def _ten_so(mau, now):
    """Tên sổ của tháng này, từ tên file mẫu: mau-so-quy.csv thành So-quy-2026-11.xlsx."""
    goc = os.path.splitext(mau)[0][4:] or 'so'
    return '%s-%s.xlsx' % (goc[:1].upper() + goc[1:], time.strftime('%Y-%m', time.localtime(now)))


def noi_lay(chung, thu_muc):
    """Nơi lấy quy trình: (thư mục chứa các quy trình, tập mã được dùng hoặc None nếu dùng hết).

    Máy này thấy thư mục Chung của công ty thì lấy thẳng ở đó. Không thấy (Syncthing đặt thư mục Chung ở chỗ Bàn Việc không tìm ra, hay chưa chia sẻ)
    thì lấy bản máy chủ đặt trong hộp thư của bàn: thư mục làm việc luôn đồng bộ được, nên bàn kế toán không bao giờ mất mẫu và tờ hướng dẫn."""
    g = os.path.join(chung, KY_NANG) if chung else ''
    if g and os.path.isdir(g):
        return g, None
    h = os.path.join(thu_muc, HOP_THU, QUY_TRINH) if thu_muc else ''
    try:
        with open(os.path.join(h, 'danh-sach.json'), encoding='utf-8-sig') as f:
            ds = json.load(f).get('ds')
        return h, {m for m in ds if isinstance(m, str)}
    except (OSError, ValueError, AttributeError, TypeError):
        return '', None


def quy_trinh(chung, thu_muc, now=None):
    """Các việc công ty đã soạn quy trình cho bàn kế toán: [{'ma', 'ten', 'mo_ta', 'so': tên sổ tháng này, 'co': sổ đó đã có chưa}]."""
    now = time.time() if now is None else now
    (goc, duoc), ra = noi_lay(chung, thu_muc), []
    try:
        ten_ds = sorted(os.listdir(goc)) if goc else []
    except OSError:
        ten_ds = []
    for ma in ten_ds:
        p = os.path.join(goc, ma, 'SKILL.md')
        if not _TEN.match(ma) or not os.path.isfile(p) or (duoc is not None and ma not in duoc):
            continue
        try:
            meta, ten, _than = _to(p)
        except OSError:
            continue
        if meta.get('ban') != 'ke-toan':
            continue
        mau = _mau(os.path.join(goc, ma))
        so = _ten_so(mau, now) if mau else ''
        ra.append({'ma': ma, 'ten': (ten or ma)[:80], 'mo_ta': meta.get('description', '')[:300], 'so': so, 'co': bool(so) and os.path.isfile(os.path.join(thu_muc, THU_MUC, so))})
    return ra[:12]


def huong_dan(chung, ma, thu_muc=''):
    """Tờ hướng dẫn của một việc: {'ten', 'chu'}, hoặc None khi không có việc đó."""
    goc, duoc = noi_lay(chung, thu_muc)
    if not goc or not _TEN.match(str(ma or '')) or (duoc is not None and ma not in duoc):
        return None
    try:
        meta, ten, than = _to(os.path.join(goc, ma, 'SKILL.md'))
    except OSError:
        return None
    return {'ten': (ten or ma)[:80], 'chu': than[:20000]} if meta.get('ban') == 'ke-toan' else None


def lay_so(chung, thu_muc, ma, now=None):
    """Sổ tháng này của một việc: chưa có thì tạo từ file mẫu của công ty, có rồi thì giữ nguyên, không bao giờ ghi đè. Trả về (đường dẫn, vừa tạo hay không).
    Ném ValueError khi việc đó không có hoặc chưa có file mẫu."""
    now = time.time() if now is None else now
    if not _TEN.match(str(ma or '')) or not huong_dan(chung, ma, thu_muc):
        raise ValueError('Công ty chưa có quy trình này.')
    goc = os.path.join(noi_lay(chung, thu_muc)[0], ma)
    mau = _mau(goc)
    if not mau:
        raise ValueError('Quy trình này chưa có file mẫu.')
    nguon = os.path.join(goc, mau)
    if os.path.getsize(nguon) > MAU_TOI_DA:
        raise ValueError('File mẫu lớn quá mức cho phép.')
    dich = os.path.join(thu_muc, THU_MUC, _ten_so(mau, now))
    if os.path.exists(dich):
        return dich, False
    os.makedirs(os.path.dirname(dich), exist_ok=True)
    if mau.lower().endswith('.xlsx'):
        with open(nguon, 'rb') as f:
            data = f.read()
    else:
        import tram                               # dựng Excel từ CSV là việc của tram.py; nhập ở đây để ke_toan.py tự đứng được khi không cần
        with open(nguon, encoding='utf-8-sig', errors='replace') as f:
            data = tram.csv_sang_xlsx(f.read())
    try:
        gat.tao_moi(dich, data)                   # không bao giờ đè lên sổ đã có
    except FileExistsError:
        return dich, False
    return dich, True
