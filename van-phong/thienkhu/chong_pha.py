# -*- coding: utf-8 -*-
"""Chống phá (B35): một bàn sửa, đổi tên, chuyển hay xoá quá nhiều tệp trong một khoảng ngắn là một đợt hàng loạt cần báo khẩn.

Quy tắc thuần: đếm từ sổ phiên bản Drive (phien_ban) và từ các mốc thay đổi của lần quét kho mà phần lắp ráp đưa vào. Không xoá, không sửa gì:
bản cũ vẫn nằm nguyên trong sổ phiên bản và kho bản cũ (bất biến 23).
"""
NGUONG, CUA_SO, GIU = 30, 15 * 60, 86400


def nguong(v):
    """Ngưỡng từ cấu hình chong_pha_nguong: số nguyên 5-10000, sai thì mặc định."""
    return v if isinstance(v, int) and not isinstance(v, bool) and 5 <= v <= 10000 else NGUONG


def dem_so(so, chu, tu, den):
    """{bàn: số thay đổi trên Drive trong [tu, den]}: bản mới của tệp đã có (sửa), chỗ mới (đổi tên, chuyển ngăn, chuyển thư mục), tệp mất hay vắng (xoá, hay không còn thấy trên Drive).
    chu(đường dẫn "<thư mục ở kho>/<đường dẫn Drive>") -> bàn chủ, '' khi không của bàn nào."""
    dem = {}

    def cong(duong):
        b = chu(duong) if duong else ''
        if b:
            dem[b] = dem.get(b, 0) + 1
    for t in (so or {}).get('tep', {}).values():
        ban = t.get('ban') or []
        for v in ban:
            o = v.get('o') or []
            if v.get('n', 1) > 1 and tu <= (v.get('thay') or 0) <= den and o:
                cong(o[0].get('drive'))
            for x in o[1:]:
                if tu <= (x.get('tu') or 0) <= den:
                    cong(x.get('drive'))
        if ban and tu <= (t.get('mat') or t.get('vang') or 0) <= den:     # vang: mất nhiều bất thường, sổ chưa ghi là mất
            cong((ban[-1].get('o') or [{}])[-1].get('drive'))
    return dem


def them(moc, ban, n, now, cua_so=CUA_SO):
    """Ghi n thay đổi của bàn trong kho lúc now vào moc {bàn: [lúc]}; bỏ mốc ngoài cửa sổ."""
    moc[ban] = [t for t in moc.get(ban, []) if now - t <= cua_so] + [now] * n


def dem_moc(moc, now, cua_so=CUA_SO):
    return {b: n for b, n in ((b, sum(1 for t in ds if now - t <= cua_so)) for b, ds in moc.items()) if n}


def xet(dot, dem, now, nguong_=NGUONG, cua_so=CUA_SO):
    """Cập nhật các đợt {bàn: {tu, den, so, bao}} theo số đếm trong cửa sổ; trả về các bàn vừa mở đợt mới (chưa báo khẩn).
    Đợt đang diễn ra (lần vượt trước cách chưa quá cửa sổ) thì dồn vào, không mở đợt mới. Đợt cũ quá một ngày thì bỏ."""
    for b in [b for b, d in dot.items() if now - d.get('den', 0) > GIU]:
        del dot[b]
    moi = []
    for b, n in sorted(dem.items()):
        if n <= nguong_:
            continue
        d = dot.get(b)
        if d and now - d['den'] <= cua_so:
            d['den'], d['so'] = now, max(d['so'], n)
        else:
            dot[b] = {'tu': now, 'den': now, 'so': n, 'bao': False}
        if not dot[b]['bao']:
            moi.append(b)
    return moi
