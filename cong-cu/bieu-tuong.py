# -*- coding: utf-8 -*-
"""Dựng biểu tượng Bàn Việc van-phong/vendor/ban-viec.ico (B24-7, FR-042) từ token màu của van-phong/src/css/dna.css. Chỉ thư viện chuẩn.

    python cong-cu/bieu-tuong.py           ghi lại van-phong/vendor/ban-viec.ico
    python cong-cu/bieu-tuong.py --check   chỉ so với tệp đang có (mã thoát 1 khi khác)

Hình: ô vuông bo góc nền thẻ tối (--dna-the, viền --dna-vien2), một tờ giấy màu chữ trắng (--dna-chu) có ba dòng chữ (--dna-tat), chấm xanh
"đang chạy" (--dna-ok) ở góc dưới phải. Cỡ 16, 20, 24, 32, 40, 48, 64 (ảnh bitmap 32 bit) và 256 (PNG). tram/dong_goi.py gắn tệp này vào
BanViec.exe và Cai-Ban-Viec.exe (--icon); lối tắt Desktop "Bàn Việc" và biểu tượng ở khay lấy biểu tượng từ exe.
"""
import os
import re
import struct
import sys
import zlib

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DNA = os.path.join(GOC, 'van-phong', 'src', 'css', 'dna.css')
RA = os.path.join(GOC, 'van-phong', 'vendor', 'ban-viec.ico')
CO = (16, 20, 24, 32, 40, 48, 64, 256)
MAU_LAY = ('the', 'chu', 'tat', 'ok')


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
    a = float(m.group(1)) if m else .16
    ra['vien'] = tuple(round(255 * a + c * (1 - a)) for c in ra['the'])     # viền trắng mờ trên nền thẻ, trộn sẵn
    return ra


def _hop_bo(x, y, x0, y0, x1, y1, r):
    if not (x0 <= x <= x1 and y0 <= y <= y1):
        return False
    cx = min(max(x, x0 + r), x1 - r)
    cy = min(max(y, y0 + r), y1 - r)
    return (x - cx) ** 2 + (y - cy) ** 2 <= r * r


def _vach(x, y, x0, x1, yy, day):
    cx = min(max(x, x0), x1)
    return (x - cx) ** 2 + (y - yy) ** 2 <= (day / 2) ** 2


def mau_diem(x, y, m):
    """Màu (r, g, b, a) tại điểm (x, y) trên khung 256 x 256: vẽ từ dưới lên, lớp sau đè lớp trước."""
    c = None
    if _hop_bo(x, y, 12, 12, 244, 244, 52):
        c = m['vien']
        if _hop_bo(x, y, 20, 20, 236, 236, 44):
            c = m['the']
    if _hop_bo(x, y, 70, 50, 186, 206, 16):
        c = m['chu']
        for yy, x1 in ((96, 166), (126, 166), (156, 136)):
            if _vach(x, y, 92, x1, yy, 14):
                c = m['tat']
    d2 = (x - 186) ** 2 + (y - 200) ** 2
    if d2 <= 44 ** 2:
        c = m['the']                     # vòng nền tách chấm khỏi tờ giấy
    if d2 <= 32 ** 2:
        c = m['ok']
    return None if c is None else c + (255,)


def ve(n, m, mau=4):
    """Ảnh n x n RGBA (hàng trên trước), khử răng cưa bằng mau x mau điểm mỗi ô."""
    hang = []
    k = 256.0 / n
    for j in range(n):
        dong = bytearray()
        for i in range(n):
            r = g = b = a = 0
            for sj in range(mau):
                for si in range(mau):
                    c = mau_diem((i + (si + .5) / mau) * k, (j + (sj + .5) / mau) * k, m)
                    if c:
                        r, g, b, a = r + c[0] * c[3], g + c[1] * c[3], b + c[2] * c[3], a + c[3]
            if a:
                dong += bytes((round(r / a), round(g / a), round(b / a), round(a / (mau * mau))))
            else:
                dong += b'\0\0\0\0'
        hang.append(bytes(dong))
    return hang


def png(n, hang):
    def khuc(loai, du):
        return struct.pack('>I', len(du)) + loai + du + struct.pack('>I', zlib.crc32(loai + du) & 0xffffffff)
    tho = b''.join(b'\0' + h for h in hang)
    return (b'\x89PNG\r\n\x1a\n' + khuc(b'IHDR', struct.pack('>IIBBBBB', n, n, 8, 6, 0, 0, 0)) + khuc(b'IDAT', zlib.compress(tho, 9))
            + khuc(b'IEND', b''))


def dib(n, hang):
    """Ảnh bitmap 32 bit trong .ico: đầu BITMAPINFOHEADER (cao gấp đôi), điểm BGRA từ hàng dưới lên, mặt nạ AND toàn 0 (dùng kênh alpha)."""
    mat_na = ((n + 31) // 32) * 4 * n
    dau = struct.pack('<IiiHHIIiiII', 40, n, n * 2, 1, 32, 0, n * n * 4 + mat_na, 0, 0, 0, 0)
    diem = b''.join(bytes(b for i in range(0, len(h), 4) for b in (h[i + 2], h[i + 1], h[i], h[i + 3])) for h in reversed(hang))
    return dau + diem + b'\0' * mat_na


def ico():
    m = doc_mau()
    anh = [(n, png(n, ve(n, m, 2)) if n == 256 else dib(n, ve(n, m))) for n in CO]
    dau = struct.pack('<HHH', 0, 1, len(anh))
    vi_tri = 6 + 16 * len(anh)
    muc = b''
    for n, du in anh:
        muc += struct.pack('<BBBBHHII', n % 256, n % 256, 0, 0, 1, 32, len(du), vi_tri)
        vi_tri += len(du)
    return dau + muc + b''.join(du for _, du in anh)


def main():
    du = ico()
    if '--check' in sys.argv:
        with open(RA, 'rb') as f:
            khop = f.read() == du
        print('KHỚP' if khop else 'KHÁC: chạy python cong-cu/bieu-tuong.py để dựng lại')
        sys.exit(0 if khop else 1)
    with open(RA, 'wb') as f:
        f.write(du)
    print('Đã dựng %s (%d byte, cỡ %s)' % (RA, len(du), ', '.join(map(str, CO))))


if __name__ == '__main__':
    main()
