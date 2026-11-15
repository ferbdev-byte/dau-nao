# -*- coding: utf-8 -*-
"""Sổ sách kế toán: kế toán làm số liệu bằng công cụ quen dùng, cuối ngày bỏ file vào một thư mục, máy tự đồng bộ về máy chủ.

Thư mục đó là Ke-toan trong thư mục làm việc của bàn có tài khoản kế toán. Syncthing đồng bộ cả thư mục làm việc, nên file để vào là tự về
máy chủ; không có bước gửi nào. Bàn Việc chỉ giúp ba việc: mở đúng thư mục, nhận file thả vào (xếp theo ngày), và kể lại hôm nay đã bỏ vào gì.
Bàn Việc không đọc nội dung file, không tính toán gì trên số liệu. Trợ lý không ghi được vào thư mục này.
"""
import datetime
import os
import time

THU_MUC = 'Ke-toan'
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
            if f.startswith(_BO) or f.lower() in ('desktop.ini', 'thumbs.db') or f.endswith('.tmp'):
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
