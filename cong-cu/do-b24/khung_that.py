# -*- coding: utf-8 -*-
"""Khung "không lùi" (tests/test_b24_khong_lui.py) một lượt trên cửa sổ Edge thật của Host (T090; spec FR-005 Kiểm (2), analyze-2 E29).

Lần mở 1 của khung (thuong: mọi dòng W được bấm, đủ hai nửa) và các ca ngoài trình duyệt (dòng H), trong một cửa sổ --app thật (mặc định
1366x728), không giả cỡ khung nhìn: trang chạy ở khung nhìn thật của cửa sổ, in ra cùng kết quả. Bàn Việc dựng trong tiến trình như bài kiểm.
Bài Host: giữ khoá bộ kiểm C:\\Orca\\BaoLong\\khoa-bo-kiem.txt, một trình duyệt một lúc. Không nằm trong test_server.py.

    python cong-cu/do-b24/khung_that.py [--co 1366x728] [--ra <tệp.json>]

In một dòng JSON: số dòng đã bấm, số lần thấy dấu cũ (phải 0), các lỗi khác của ca, khung nhìn thật, số lần mở trình duyệt.
"""
import json
import os
import sys
import time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(GOC, 'tests'))
import khung as K  # noqa: E402
import test_b24_khong_lui as kl  # noqa: E402

A = sys.argv[1:]
CO = A[A.index('--co') + 1] if '--co' in A else '1366x728'
RA = A[A.index('--ra') + 1] if '--ra' in A else ''
KHUNG_NHIN = []


class CuaSoThat(K.TrinhDuyet):
    """TrinhDuyet của khung, đổi đúng hai chỗ: bỏ --headless, mở trang bằng --app ở cỡ cửa sổ CO; không giả cỡ khung nhìn."""

    def __init__(self, che_do, co):
        goc = K.subprocess.Popen

        def mo(lenh, *a, **k):
            lenh = [x for x in lenh if x != '--headless=new' and not x.startswith('--window-size=')]
            return goc(lenh[:-1] + ['--window-size=' + CO.replace('x', ','), '--app=' + lenh[-1]], *a, **k)
        K.subprocess.Popen = mo
        try:
            super().__init__(che_do, co)
        finally:
            K.subprocess.Popen = goc

    def gui(self, phuong, cho=None, **tham):
        if phuong == 'Emulation.setDeviceMetricsOverride':
            return {}
        return super().gui(phuong, cho, **tham)

    def den(self, url):
        kq = super().den(url)
        KHUNG_NHIN.append(self.tinh("innerWidth+'x'+innerHeight+' dpr '+devicePixelRatio"))
        return kq


def main():
    tc = kl.Don()
    t0 = time.time()
    try:
        dong, dau, url, lt = kl.chuan_bi(tc)
        kq = kl.chay_khung(dong, K.ca_cua, dau, CuaSoThat, url, lt, phan=[(1, 0, 2), (1, 1, 2)], ngoai=True)
    finally:
        tc.xong()
        K.don()
    dau_cu = [x for x in kq['loi'] if 'dấu cũ' in x]
    ra = {'luc': time.strftime('%d/%m/%Y %H:%M:%S'), 'cua_so': '--app, --window-size=' + CO, 'khung_nhin_that': sorted(set(KHUNG_NHIN)),
          'dong_da_bam': len(kq['da_bam']), 'dau_cu': len(dau_cu), 'loi_dau_cu': dau_cu, 'loi_khac': [x for x in kq['loi'] if x not in dau_cu],
          'lan_mo': kq['lan_mo'], 'giay': round(time.time() - t0, 1)}
    if RA:
        with open(RA, 'w', encoding='utf-8') as f:
            json.dump(ra, f, ensure_ascii=False, indent=1)
    print(json.dumps(ra, ensure_ascii=False))
    return 1 if dau_cu else 0


if __name__ == '__main__':
    sys.exit(main())
