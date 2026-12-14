# -*- coding: utf-8 -*-
"""Nạp một đợt cơ sở y tế vào màn Khách y tế (B102), theo lịch tuần ở thienkhu/khach_y_te.py (LICH_KHU).

    python cong-cu/nap-khach-y-te.py <tệp danh sách> --khu "Long Xuyên" [--thu]

Tệp danh sách: UTF-8, mỗi dòng một cơ sở "Tên | Loại | Địa chỉ | SĐT | Đường dẫn nguồn"; dòng trống và dòng bắt đầu bằng # bỏ qua.
Chỉ chép thông tin chính cơ sở đã đăng (Google Maps, website, trang Facebook của cơ sở), đường dẫn nguồn https. Không tên hay số riêng của bác sĩ,
nhân viên. Đi qua đúng luồng thêm tay của máy chủ: lọc trùng, tối đa 50 cơ sở mỗi đợt, trạng thái Chưa liên hệ. --thu: chỉ kiểm tệp, không ghi."""
import argparse
import os
import sys
import time

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, 'van-phong'))
from thienkhu import khach_y_te as ky  # noqa: E402
from thienkhu.phong import khach_y_te as pky  # noqa: E402


def main(argv=None):
    p = argparse.ArgumentParser(description='Nạp một đợt cơ sở y tế vào màn Khách y tế.')
    p.add_argument('tep')
    p.add_argument('--khu', required=True, choices=(ky.KHU_DAU,) + ky.LICH_KHU)
    p.add_argument('--so', default=os.path.join(os.environ.get('DAUNAO_KHO') or r'C:\Kho', '_DAU-NAO', 'Nhat-ky', 'khach-y-te.json'))
    p.add_argument('--thu', action='store_true')
    a = p.parse_args(argv)
    with open(a.tep, encoding='utf-8-sig') as f:
        chu = f.read()
    now = time.time()
    if a.thu:
        ds, loi = ky.tu_nap(chu, now)
        n = len(ds)
    else:
        n, loi = pky.KhachYTe(a.so).nap(chu, a.khu, now)
    for i, ly in loi:
        print('Dòng %d không nhận: %s' % (i, ly))
    print(('Tệp đúng %d dòng.' if a.thu else 'Đã thêm %d cơ sở mới vào màn Khách y tế.') % n)
    return 1 if loi else 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())
