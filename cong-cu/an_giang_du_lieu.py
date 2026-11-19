# -*- coding: utf-8 -*-
"""Dựng van-phong/vendor/an-giang.json (danh sách 105 xã, phường, đặc khu của tỉnh An Giang mới, email, và bản đồ đã rút gọn)
từ dữ liệu của repo angiang-checker: file Excel 105 xã và angiang34.geojson.

    python cong-cu/an_giang_du_lieu.py <file excel> <file geojson> [file ra]

Bản đồ chiếu phẳng sẵn (kinh độ nhân cos vĩ độ giữa), làm tròn số nguyên trên khung rộng RONG, rút gọn bằng Douglas-Peucker,
để trang chỉ việc vẽ đường SVG. Khoảng cách tới Rạch Giá tính sẵn (đường chim bay, km). Chỗ đặt tên xã trên bản đồ (nhan) là điểm
nằm trong hình, xa biên nhất, để tên không rơi ra ngoài xã có hình cong.

    python cong-cu/an_giang_du_lieu.py --them-nhan [file an-giang.json]     # chỉ thêm chỗ đặt tên vào file đã dựng
"""
import json
import math
import os
import re
import sys
import unicodedata

RONG = 2000
DUNG_SAI = 1.2                       # đơn vị khung: sai số cho phép khi rút gọn đường biên
RACH_GIA = (105.0809, 10.0159)       # kinh độ, vĩ độ trung tâm Rạch Giá


def chuan(s):
    s = unicodedata.normalize('NFD', str(s or '').lower().replace('đ', 'd'))
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    return ' '.join(re.findall(r'[a-z0-9]+', s))


def bo_loai(s):
    return re.sub(r'^(xa|phuong|dac khu) ', '', chuan(s))


def rdp(ds, e):
    if len(ds) < 3:
        return ds
    (x1, y1), (x2, y2) = ds[0], ds[-1]
    dx, dy = x2 - x1, y2 - y1
    n = math.hypot(dx, dy) or 1e-9
    dmax, im = 0, 0
    for i in range(1, len(ds) - 1):
        x, y = ds[i]
        d = abs(dy * x - dx * y + x2 * y1 - y2 * x1) / n if (dx or dy) else math.hypot(x - x1, y - y1)
        if d > dmax:
            dmax, im = d, i
    if dmax > e:
        return rdp(ds[:im + 1], e)[:-1] + rdp(ds[im:], e)
    return [ds[0], ds[-1]]


def km(a, b):
    r = 6371.0
    p1, p2 = math.radians(a[1]), math.radians(b[1])
    dp, dl = p2 - p1, math.radians(b[0] - a[0])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def main(excel, geo, ra):
    import openpyxl
    wb = openpyxl.load_workbook(excel, read_only=True)
    dong = [r for r in wb.worksheets[0].iter_rows(values_only=True)][1:]
    g = json.load(open(geo, encoding='utf-8'))
    hinh = {bo_loai(f['properties']['ten_xa']): f for f in g['features']}
    tat = [(x, y) for f in g['features'] for poly in f['geometry']['coordinates'] for ring in poly for x, y in ring]
    lat0 = math.radians(sum(y for _, y in tat) / len(tat))
    k = math.cos(lat0)
    x0, x1 = min(x for x, _ in tat) * k, max(x for x, _ in tat) * k
    y0, y1 = min(y for _, y in tat), max(y for _, y in tat)
    tl = RONG / (x1 - x0)
    cao = int(math.ceil((y1 - y0) * tl))

    def chieu(x, y):
        return ((x * k - x0) * tl, (y1 - y) * tl)
    phep_chieu = {'k': k, 'x0': x0, 'y1': y1, 'tl': tl}      # để trang đổi ngược ra kinh độ, vĩ độ khi đặt nền bản đồ
    xa = []
    for r in dong:
        if not r or not r[1]:
            continue
        ten = ' '.join(str(r[1]).split())
        email = [e for e in re.split(r'[\s,;]+', str(r[4] or '').strip()) if '@' in e]
        x = {'ma': '-'.join(chuan(ten).split()), 'ten': ten, 'loai': ' '.join(str(r[2] or '').split()),
             'sap_nhap': ' '.join(str(r[3] or '').split()), 'email': email}
        f = hinh.get(bo_loai(ten))
        if f:
            p = f['properties']
            duong, tam = [], []
            for poly in f['geometry']['coordinates']:
                for ring in poly:
                    pts = rdp([chieu(a, b) for a, b in ring], DUNG_SAI)
                    pts = [(round(a), round(b)) for a, b in pts]
                    pts = [q for i, q in enumerate(pts) if i == 0 or q != pts[i - 1]]
                    if len(pts) >= 3:
                        duong.append('M' + 'L'.join('%d %d' % q for q in pts) + 'Z')
                tam += poly[0]
            cx, cy = sum(a for a, _ in tam) / len(tam), sum(b for _, b in tam) / len(tam)
            x.update(d=''.join(duong), tam=[round(v) for v in chieu(cx, cy)], km=round(km(RACH_GIA, (cx, cy)), 1),
                     ma_xa=str(p.get('ma_xa') or ''), dtich=p.get('dtich_km2'), dan_so=p.get('dan_so'))
        xa.append(x)
    j = them_nhan({'v': 1, 'nguon': 'angiang-checker: 105 xã, phường, đặc khu (Excel) và angiang34.geojson', 'khung': [RONG, cao],
                   'rach_gia': [round(v) for v in chieu(*RACH_GIA)], 'chieu': phep_chieu, 'xa': xa})
    with open(ra, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(j, f, ensure_ascii=False, separators=(',', ':'))
    print('%d xã, %d có bản đồ, %d byte' % (len(xa), sum(1 for x in xa if x.get('d')), os.path.getsize(ra)))


def _vong(d):
    """Các vòng đỉnh của một đường SVG chỉ có M, L, Z và số nguyên."""
    ra = []
    for phan in re.findall(r'M([^Z]*)Z', d or ''):
        so = [int(v) for v in re.findall(r'-?\d+', phan)]
        ra.append(list(zip(so[0::2], so[1::2])))
    return [v for v in ra if len(v) >= 3]


def _trong(p, vong):
    x, y, ra = p[0], p[1], False
    for v in vong:
        for i in range(len(v)):
            (x1, y1), (x2, y2) = v[i], v[i - 1]
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                ra = not ra
    return ra


def _cach_bien(p, vong):
    best = float('inf')
    for v in vong:
        for i in range(len(v)):
            (x1, y1), (x2, y2) = v[i], v[i - 1]
            dx, dy = x2 - x1, y2 - y1
            t = max(0.0, min(1.0, ((p[0] - x1) * dx + (p[1] - y1) * dy) / (dx * dx + dy * dy))) if dx or dy else 0.0
            best = min(best, math.hypot(p[0] - x1 - t * dx, p[1] - y1 - t * dy))
    return best


def diem_nhan(d):
    """Chỗ đặt tên: điểm trong hình xa biên nhất (lưới thô rồi mịn dần quanh điểm tốt nhất), trong vòng lớn nhất."""
    vong = _vong(d)
    if not vong:
        return None
    lon = max(vong, key=lambda v: abs(sum(v[i - 1][0] * v[i][1] - v[i][0] * v[i - 1][1] for i in range(len(v)))))
    xs, ys = [a for a, _ in lon], [b for _, b in lon]
    buoc = max(max(xs) - min(xs), max(ys) - min(ys)) / 24 or 1
    tot, tot_k = (sum(xs) / len(xs), sum(ys) / len(ys)), -1.0
    tam = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
    for _lan in range(4):
        cx, cy = tam
        for i in range(-12, 13):
            for k in range(-12, 13):
                p = (cx + i * buoc, cy + k * buoc)
                if _trong(p, vong):
                    c = _cach_bien(p, vong)
                    if c > tot_k:
                        tot, tot_k = p, c
        tam, buoc = tot, buoc / 4
    return [round(tot[0]), round(tot[1])]


def them_nhan(j):
    for x in j.get('xa') or []:
        n = diem_nhan(x.get('d'))
        if n:
            x['nhan'] = n
    return j


if __name__ == '__main__':
    goc = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'van-phong', 'vendor', 'an-giang.json')
    if sys.argv[1:2] == ['--them-nhan']:
        p = sys.argv[2] if len(sys.argv) > 2 else goc
        with open(p, encoding='utf-8') as f:
            j = them_nhan(json.load(f))
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(j, f, ensure_ascii=False, separators=(',', ':'))
        print('%d xã có chỗ đặt tên, %d byte' % (sum(1 for x in j['xa'] if x.get('nhan')), os.path.getsize(p)))
    else:
        main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else goc)
