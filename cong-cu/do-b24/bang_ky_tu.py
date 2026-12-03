# -*- coding: utf-8 -*-
"""Bảng ký tự của phông hệ thống mà trang Bàn Việc dùng (spec FR-035 CHK026, research R-07): bài Host, chỉ đọc tệp phông, thư viện chuẩn.

    python cong-cu/do-b24/bang_ky_tu.py [--phong C:\\Windows\\Fonts]

Đọc bảng cmap (dạng 4 và 12) của segoeui.ttf và consola.ttf, so với bộ chữ tiếng Việt (12 nguyên âm × 6 thanh × hoa, thường, cùng đ, Đ,
chữ Latin và số): thiếu một chữ là hỏng (mã thoát 1). Ghi thêm, để biết: ký tự khác ASCII trong van-phong/ban-viec.html mà phông không có
(trình duyệt lấy phông khác của Windows cho ký tự đó). In một dòng JSON.
"""
import json
import os
import string
import struct
import sys
import unicodedata

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DAU = ('', '\u0300', '\u0301', '\u0309', '\u0303', '\u0323')     # không dấu, huyền, sắc, hỏi, ngã, nặng


def bo_tieng_viet():
    nguyen_am = 'aăâeêioôơuưy'
    ra = {unicodedata.normalize('NFC', v + d) for v in nguyen_am + nguyen_am.upper() for d in DAU} | set('đĐ')
    return ra | set(string.ascii_letters + string.digits)


def cmap(p):
    """Mọi mã ký tự có hình trong bảng cmap của một tệp TrueType/OpenType (dạng 4 và 12)."""
    with open(p, 'rb') as f:
        d = f.read()
    n = struct.unpack('>H', d[4:6])[0]
    bang = {d[12 + 16 * i:16 + 16 * i]: struct.unpack('>I', d[20 + 16 * i:24 + 16 * i])[0] for i in range(n)}
    off = bang[b'cmap']
    ma = set()
    for j in range(struct.unpack('>H', d[off + 2:off + 4])[0]):
        t = off + struct.unpack('>I', d[off + 8 + 8 * j:off + 12 + 8 * j])[0]
        dang = struct.unpack('>H', d[t:t + 2])[0]
        if dang == 4:
            hai = struct.unpack('>H', d[t + 6:t + 8])[0]
            so = hai // 2
            cuoi = struct.unpack('>%dH' % so, d[t + 14:t + 14 + hai])
            dau = struct.unpack('>%dH' % so, d[t + 16 + hai:t + 16 + 2 * hai])
            lech = struct.unpack('>%dh' % so, d[t + 16 + 2 * hai:t + 16 + 3 * hai])
            ro = t + 16 + 3 * hai
            vt = struct.unpack('>%dH' % so, d[ro:ro + hai])
            for k in range(so):
                for c in range(dau[k], cuoi[k] + 1):
                    if c == 0xFFFF:
                        continue
                    if vt[k] == 0:
                        g = (c + lech[k]) & 0xFFFF
                    else:
                        a = ro + 2 * k + vt[k] + 2 * (c - dau[k])
                        g = struct.unpack('>H', d[a:a + 2])[0]
                        g = (g + lech[k]) & 0xFFFF if g else 0
                    if g:
                        ma.add(c)
        elif dang == 12:
            for k in range(struct.unpack('>I', d[t + 12:t + 16])[0]):
                s, e, _ = struct.unpack('>III', d[t + 16 + 12 * k:t + 28 + 12 * k])
                ma.update(range(s, e + 1))
    return ma


def main(argv):
    thu = argv[argv.index('--phong') + 1] if '--phong' in argv else os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
    vn = bo_tieng_viet()
    # tự kiểm bộ chữ: 144 nguyên âm có thanh, đ, Đ, cùng 62 Latin và số, trừ 12 nguyên âm không dấu có ở cả hai bên
    assert len(vn) == 146 + 62 - 12 and 'ỷ' in vn and 'Ự' in vn and 'ỹ' in vn, len(vn)
    with open(os.path.join(GOC, 'van-phong', 'ban-viec.html'), encoding='utf-8') as f:
        trang = {c for c in f.read() if ord(c) > 127 and not unicodedata.category(c).startswith(('C', 'Z', 'M'))}
    ra, hong = {'bo_tieng_viet': len(vn), 'ky_tu_khac_ascii_cua_trang': len(trang), 'phong': {}}, False
    for ten in ('segoeui.ttf', 'consola.ttf'):
        co = cmap(os.path.join(thu, ten))
        thieu = sorted(c for c in vn if ord(c) not in co)
        hong |= bool(thieu)
        ra['phong'][ten] = {'so_ma': len(co), 'thieu_tieng_viet': thieu,
                            'trang_khong_co (để biết)': sorted('%s U+%04X' % (c, ord(c)) for c in trang if ord(c) not in co)}
    print(json.dumps(ra, ensure_ascii=False))
    return 1 if hong else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
