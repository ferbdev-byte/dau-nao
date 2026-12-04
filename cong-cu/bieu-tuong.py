# -*- coding: utf-8 -*-
"""Dựng bộ biểu tượng Bàn Việc (B54; trước là B24-7, FR-042) từ token màu của van-phong/src/css/dna.css. Chỉ thư viện chuẩn.

    python cong-cu/bieu-tuong.py                    ghi lại mọi tệp dưới đây
    python cong-cu/bieu-tuong.py --check            chỉ so với tệp đang có (mã thoát 1 khi khác)
    python cong-cu/bieu-tuong.py --xem <thư mục>    ghi b54-xem-truoc.png: mọi cỡ và mọi trạng thái khay trên nền sáng và nền tối
    python cong-cu/bieu-tuong.py --kiem-exe <exe>   exe có mang đủ ảnh của ban-viec.ico không (đọc bảng tài nguyên của exe)

Hình (một danh sách hình cho cả ảnh điểm lẫn SVG, hàm hinh): ô vuông bo góc nền thẻ tối (--dna-the), lõi sáng ở giữa (trắng, vàng ấm, cam
--dna-p2 mờ dần, cùng dải màu với lõi .hm-dau của trang), ba chấm trên một quỹ đạo: cam (--dna-p2), xanh dương (--dna-p6), xanh lá (--dna-ok).
Cỡ 16 tới 24 vẽ bản gọn riêng: bỏ viền và vòng quỹ đạo, lõi và chấm to hơn. Trạng thái ở khay: 'lam' lõi dịu đi (xen với bản thường thành
nhịp nhấp nhẹ), 'mat' toàn màu xám, 'moi' thêm một chấm trắng (--dna-chu) ở góc trên phải.

Tệp dựng ra:
    van-phong/vendor/ban-viec.ico        cỡ 16, 20, 24, 32, 40, 48, 64, 128 (ảnh bitmap 32 bit) và 256 (PNG): BanViec.exe, Cai-Ban-Viec.exe (--icon),
                                         lối tắt lấy từ exe; cũng là biểu tượng khay lúc bình thường
    van-phong/vendor/khay-{lam,mat,moi}.ico   biểu tượng khay theo trạng thái (tram/khay.py), cỡ 16 tới 32
    van-phong/vendor/ban-viec-512.png    ảnh 512 cho thẻ Link tải Bàn Việc
    van-phong/src/anh/ban-viec.svg, ban-viec-nho.svg   bản vẽ véc-tơ; bản gọn là favicon và logo của trang Bàn Việc (src/build.py nhúng)
"""
import math
import os
import re
import struct
import sys
import zlib

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DNA = os.path.join(GOC, 'van-phong', 'src', 'css', 'dna.css')
VENDOR = os.path.join(GOC, 'van-phong', 'vendor')
ANH = os.path.join(GOC, 'van-phong', 'src', 'anh')
RA = os.path.join(VENDOR, 'ban-viec.ico')
CO = (16, 20, 24, 32, 40, 48, 64, 128, 256)
CO_KHAY = (16, 20, 24, 32)       # shortcut: khay ở màn 250% trở lên (cỡ 40, 48) dùng ảnh 32 phóng lên; thêm cỡ khi có máy như vậy
KHAY = ('lam', 'mat', 'moi')
NHO = 24                         # tới cỡ này vẽ bản gọn
MAU_LAY = ('the', 'chu', 'chu2', 'mo', 'tat', 'ok', 'p2', 'p6')
SANG = (0xff, 0xd9, 0xa8)        # vàng ấm của lõi, như .hm-dau (van-phong/src/host-moi/vo.css)
MOC = ((0, 0, 1), (.12, 0, 1), (.3, 1, 1), (.55, 2, .35), (.72, 2, 0))    # dải màu của lõi: (vị trí, màu thứ mấy, độ đậm)


def doc_mau():
    """Mã màu của các token cần dùng, đọc thẳng từ dna.css (đổi token thì dựng lại biểu tượng)."""
    with open(DNA, encoding='utf-8') as f:
        s = f.read()
    ra = {}
    for k in MAU_LAY:
        m = re.search(r'--dna-%s:#([0-9a-fA-F]{6})' % k, s)
        if not m:
            raise SystemExit('dna.css thiếu token --dna-%s' % k)
        ra[k] = tuple(int(m.group(1)[i:i + 2], 16) for i in (0, 2, 4))
    m = re.search(r'--dna-vien2:rgba\(255,255,255,(\.\d+)\)', s)
    ra['a_vien'] = float(m.group(1)) if m else .16
    ra['vien'] = tuple(round(255 * ra['a_vien'] + c * (1 - ra['a_vien'])) for c in ra['the'])     # viền trắng mờ trên nền thẻ, trộn sẵn
    return ra


def hinh(m, kieu='thuong', nho=False):
    """Danh sách hình trên khung 256 x 256, vẽ từ dưới lên: ('hop', x0, y0, x1, y1, bo, màu), ('tron', x, y, r, màu),
    ('vong', x, y, r, dày, màu, độ đậm), ('loi', x, y, r, ba màu, độ đậm). kieu: 'thuong', 'lam', 'mat', 'moi'. nho: bản gọn cho cỡ nhỏ."""
    xam = kieu == 'mat'
    qd, rc = (84, 26) if nho else (86, 17)
    ds = ([('hop', 2, 2, 254, 254, 60, m['the'])] if nho else
          [('hop', 12, 12, 244, 244, 52, m['vien']), ('hop', 20, 20, 236, 236, 44, m['the']), ('vong', 128, 128, qd, 3, (255, 255, 255), m['a_vien'])])
    ds.append(('loi', 128, 128, 120 if nho else 100, (m['chu2'], m['mo'], m['tat']) if xam else ((255, 255, 255), SANG, m['p2']), .5 if kieu == 'lam' else 1))
    for goc, mau in zip((270, 30, 150), (m['p2'], m['p6'], m['ok'])):
        x, y = (round(128 + qd * f(math.radians(goc)), 1) for f in (math.cos, math.sin))
        ds += ([] if nho else [('tron', x, y, rc + 7, m['the'])]) + [('tron', x, y, rc, m['mo'] if xam else mau)]
    if kieu == 'moi':
        ds += [('tron', 200, 56, 54, m['the']), ('tron', 200, 56, 40, m['chu'])]
    return ds


def _phu(kc, k):
    """Phần của một điểm ảnh rộng k nằm trong hình, theo khoảng cách có dấu kc từ tâm điểm tới mép hình (khử răng cưa)."""
    return min(1.0, max(0.0, .5 - kc / k))


def _dai(t, mau):
    for (t0, i0, a0), (t1, i1, a1) in zip(MOC, MOC[1:]):
        if t <= t1:
            f = (t - t0) / (t1 - t0)
            return [mau[i0][j] + (mau[i1][j] - mau[i0][j]) * f for j in range(3)], a0 + (a1 - a0) * f
    return mau[2], 0.0


def ve(n, ds):
    """Ảnh n x n RGBA (hàng trên trước) của danh sách hình ds."""
    k, hang = 256.0 / n, []
    for j in range(n):
        dong, y = bytearray(), (j + .5) * k
        for i in range(n):
            x, r, g, b, a = (i + .5) * k, 0.0, 0.0, 0.0, 0.0
            for h in ds:
                if h[0] == 'hop':
                    x0, y0, x1, y1, bo, mau = h[1:]
                    qx, qy = abs(x - (x0 + x1) / 2) - (x1 - x0) / 2 + bo, abs(y - (y0 + y1) / 2) - (y1 - y0) / 2 + bo
                    sa = _phu(math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - bo, k)
                else:
                    d = math.hypot(x - h[1], y - h[2])
                    if h[0] == 'tron':
                        sa, mau = _phu(d - h[3], k), h[4]
                    elif h[0] == 'vong':
                        sa, mau = _phu(abs(d - h[3]) - h[4] / 2, k) * h[6], h[5]
                    else:
                        mau, sa = _dai(d / h[3], h[4])
                        sa *= h[5]
                if sa > 0:      # lớp sau đè lớp trước; màu giữ ở dạng đã nhân độ đậm
                    r, g, b, a = r * (1 - sa) + mau[0] * sa, g * (1 - sa) + mau[1] * sa, b * (1 - sa) + mau[2] * sa, a * (1 - sa) + sa
            dong += bytes((round(r / a), round(g / a), round(b / a), round(a * 255))) if a > 0 else b'\0\0\0\0'
        hang.append(bytes(dong))
    return hang


def svg(ds):
    """Bản SVG của danh sách hình ds, một dòng (không xuống dòng để git trên Windows không đổi byte)."""
    hx = lambda c: '#%02x%02x%02x' % tuple(c)  # noqa: E731
    ra = []
    for h in ds:
        if h[0] == 'hop':
            ra.append('<rect x="%g" y="%g" width="%g" height="%g" rx="%g" fill="%s"/>' % (h[1], h[2], h[3] - h[1], h[4] - h[2], h[5], hx(h[6])))
        elif h[0] == 'tron':
            ra.append('<circle cx="%g" cy="%g" r="%g" fill="%s"/>' % (h[1], h[2], h[3], hx(h[4])))
        elif h[0] == 'vong':
            ra.append('<circle cx="%g" cy="%g" r="%g" fill="none" stroke="%s" stroke-opacity="%g" stroke-width="%g"/>' % (h[1], h[2], h[3], hx(h[5]), h[6], h[4]))
        else:
            moc = ''.join('<stop offset="%g" stop-color="%s" stop-opacity="%g"/>' % (t, hx(h[4][i]), a * h[5]) for t, i, a in MOC)
            ra.append('<defs><radialGradient id="loi" gradientUnits="userSpaceOnUse" cx="%g" cy="%g" r="%g">%s</radialGradient></defs>'
                      '<circle cx="%g" cy="%g" r="%g" fill="url(#loi)"/>' % (h[1], h[2], h[3], moc, h[1], h[2], h[3] * MOC[-1][0]))
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">%s</svg>' % ''.join(ra)


def png(n, hang, cao=None):
    def khuc(loai, du):
        return struct.pack('>I', len(du)) + loai + du + struct.pack('>I', zlib.crc32(loai + du) & 0xffffffff)
    tho = b''.join(b'\0' + h for h in hang)
    return (b'\x89PNG\r\n\x1a\n' + khuc(b'IHDR', struct.pack('>IIBBBBB', n, cao or n, 8, 6, 0, 0, 0)) + khuc(b'IDAT', zlib.compress(tho, 9))
            + khuc(b'IEND', b''))


def dib(n, hang):
    """Ảnh bitmap 32 bit trong .ico: đầu BITMAPINFOHEADER (cao gấp đôi), điểm BGRA từ hàng dưới lên, mặt nạ AND toàn 0 (dùng kênh alpha)."""
    mat_na = ((n + 31) // 32) * 4 * n
    dau = struct.pack('<IiiHHIIiiII', 40, n, n * 2, 1, 32, 0, n * n * 4 + mat_na, 0, 0, 0, 0)
    diem = b''.join(bytes(b for i in range(0, len(h), 4) for b in (h[i + 2], h[i + 1], h[i], h[i + 3])) for h in reversed(hang))
    return dau + diem + b'\0' * mat_na


def ico(m, kieu='thuong', co=CO):
    anh = [(n, (png if n == 256 else dib)(n, ve(n, hinh(m, kieu, n <= NHO)))) for n in co]
    dau = struct.pack('<HHH', 0, 1, len(anh))
    vi_tri = 6 + 16 * len(anh)
    muc = b''
    for n, du in anh:
        muc += struct.pack('<BBBBHHII', n % 256, n % 256, 0, 0, 1, 32, len(du), vi_tri)
        vi_tri += len(du)
    return dau + muc + b''.join(du for _, du in anh)


def tat_ca():
    """{đường dẫn: byte} của mọi tệp bộ dựng này ghi ra."""
    m = doc_mau()
    ra = {RA: ico(m), os.path.join(VENDOR, 'ban-viec-512.png'): png(512, ve(512, hinh(m))),
          os.path.join(ANH, 'ban-viec.svg'): svg(hinh(m)).encode(), os.path.join(ANH, 'ban-viec-nho.svg'): svg(hinh(m, nho=True)).encode()}
    ra.update((os.path.join(VENDOR, 'khay-%s.ico' % k), ico(m, k, CO_KHAY)) for k in KHAY)
    return ra


def anh_trong_ico(du):
    """Byte của từng ảnh trong một tệp .ico."""
    return [du[o:o + c] for c, o in (struct.unpack_from('<II', du, 14 + 16 * i) for i in range(struct.unpack_from('<H', du, 4)[0]))]


def anh_trong_exe(p):
    """Byte của từng ảnh trong nhóm biểu tượng đầu tiên của một tệp exe (biểu tượng Windows bày cho exe và lối tắt). Đọc thẳng bảng tài
    nguyên của tệp nên chạy được trên mọi hệ; exe không có biểu tượng thì trả []."""
    with open(p, 'rb') as f:
        d = f.read()
    pe = struct.unpack_from('<I', d, 0x3c)[0]
    khuc = pe + 24 + struct.unpack_from('<H', d, pe + 20)[0]
    for i in range(struct.unpack_from('<H', d, pe + 6)[0]):
        ten, _, ao, _, tho = struct.unpack_from('<8sIIII', d, khuc + 40 * i)
        if ten.rstrip(b'\0') == b'.rsrc':
            break
    else:
        return []

    def con(o):      # {mã: chỗ} của một thư mục tài nguyên, theo thứ tự trong tệp
        return dict(struct.unpack_from('<II', d, tho + o + 16 + 8 * j) for j in range(sum(struct.unpack_from('<HH', d, tho + o + 12))))

    def la(o):       # dữ liệu của lá đầu tiên dưới một mục (đi qua tầng ngôn ngữ)
        for _ in range(3):      # cây tài nguyên chỉ có ba tầng: tệp hỏng tự trỏ vòng cũng không lặp mãi
            if o & 0x80000000:
                o = next(iter(con(o & 0x7fffffff).values()))
        cho, co = struct.unpack_from('<II', d, tho + o)
        return d[tho + cho - ao:tho + cho - ao + co]

    goc = con(0)
    if 3 not in goc or 14 not in goc:       # RT_ICON, RT_GROUP_ICON
        return []
    nhom, anh = la(next(iter(con(goc[14] & 0x7fffffff).values()))), con(goc[3] & 0x7fffffff)
    return [la(anh[struct.unpack_from('<H', nhom, 18 + 14 * i)[0]]) for i in range(struct.unpack_from('<H', nhom, 4)[0])]


def phong(hang, z):
    return [b''.join(h[i:i + 4] * z for i in range(0, len(h), 4)) for h in hang for _ in range(z)]


def xem(thu_muc):
    """Ảnh xem trước: mỗi nền (sáng, tối) một dải gồm mọi cỡ của biểu tượng, rồi bốn trạng thái khay ở cỡ 16, 24, 32 kèm bản phóng 4 lần."""
    m = doc_mau()
    hang_1 = [ve(n, hinh(m, 'thuong', n <= NHO)) for n in CO]
    hang_2 = [phong(ve(n, hinh(m, k, n <= NHO)), z) for k in ('thuong',) + KHAY for n, z in ((16, 1), (24, 1), (32, 1), (16, 4), (24, 4))]
    rong, cao = 16 + max(sum(len(a) + 16 for a in ds) for ds in (hang_1, hang_2)), 16 + 256 + 16 + 96 + 16
    tam = []
    for nen in ((0xf3, 0xf2, 0xef), (0x0b, 0x0b, 0x0e)):
        o = [bytearray(bytes(nen + (255,)) * rong) for _ in range(cao)]
        for ds, y0, day in ((hang_1, 16, 256), (hang_2, 16 + 256 + 16, 96)):
            x0 = 16
            for a in ds:
                for j, h in enumerate(a):
                    dong = o[y0 + day - len(a) + j]          # các ảnh trong một dải đứng chung chân
                    for i in range(len(a)):
                        al = h[4 * i + 3] / 255
                        for c in range(3):
                            dong[4 * (x0 + i) + c] = round(h[4 * i + c] * al + dong[4 * (x0 + i) + c] * (1 - al))
                x0 += len(a) + (16 if ds is hang_1 else 8)
        tam += [bytes(h) for h in o]
    p = os.path.join(thu_muc, 'b54-xem-truoc.png')
    with open(p, 'wb') as f:
        f.write(png(rong, tam, len(tam)))
    return p


def main():
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')      # bảng mã mặc định của Windows không in được tiếng Việt
    except Exception:
        pass
    if '--xem' in sys.argv:
        print('Đã ghi', xem(sys.argv[sys.argv.index('--xem') + 1]))
        return
    if '--kiem-exe' in sys.argv:
        exe = sys.argv[sys.argv.index('--kiem-exe') + 1]
        with open(RA, 'rb') as f:
            thieu = len(set(anh_trong_ico(f.read())) - set(anh_trong_exe(exe)))
        print('%s: %s' % (exe, 'thiếu %d ảnh của ban-viec.ico' % thieu if thieu else 'mang đủ ảnh của ban-viec.ico'))
        sys.exit(1 if thieu else 0)
    khac = []
    for p, du in tat_ca().items():
        if '--check' in sys.argv:
            with open(p, 'rb') as f:
                khac += [] if f.read() == du else [os.path.basename(p)]
        else:
            with open(p, 'wb') as f:
                f.write(du)
            print('Đã dựng %s (%d byte)' % (p, len(du)))
    if '--check' in sys.argv:
        print('KHÁC (%s): chạy python cong-cu/bieu-tuong.py để dựng lại' % ', '.join(khac) if khac else 'KHỚP')
        sys.exit(1 if khac else 0)


if __name__ == '__main__':
    main()
