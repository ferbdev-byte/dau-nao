# -*- coding: utf-8 -*-
"""Đối chiếu bản khôi phục với kho, trước khi người điều hành đưa nó vào thư mục đồng bộ. Chỉ đọc.

    python cong-cu\\doi-chieu-khoi-phuc.py D:\\KhoiPhuc [--kho C:\\Kho] [--ra D:\\bang.csv]

Dùng sau "khoa-sao-luu.py kiem --khoi-phuc", khi máy host và máy nhân sự của một bàn cùng mất (docs/PHUC-HOI-HOST.md, bước 7): bản khôi
phục nằm cách ly ngoài kho và ngoài mọi thư mục Syncthing, và chỉ vào kho sau khi người điều hành xem bảng này. Lệnh không chép, không sửa,
không xoá gì ở cả hai bên. Nó in bảng theo khu (Nhan-vien\\<bàn>, Chung, các thư mục khác) và ghi bảng từng tệp ra một tệp CSV mới (mặc định
cạnh thư mục khôi phục; không bao giờ trong kho, trong thư mục khôi phục hay trong thư mục Syncthing). Trạng thái từng tệp:
    chua-co        có trong bản khôi phục, chưa có trong kho
    trung          hai bên cùng mã băm SHA-256
    khac           hai bên khác nội dung (ghi bên nào sửa sau)
    chi-trong-kho  kho có, bản khôi phục không có (chỉ xét Nhan-vien\\<bàn> và Chung: phần đồng bộ với máy nhân viên)
Khu nào trong kho đang là thư mục Syncthing (có .stfolder) thì bảng ghi rõ: chép vào đó là Syncthing đưa ra máy nhân viên của bàn đó.
"""
import argparse
import csv
import datetime
import hashlib
import os
import sys

KHU_DONG_BO = ('nhan-vien', 'chung')            # phần kho đồng bộ với máy nhân viên
BO_THU_MUC = ('.stfolder', '.stversions')       # thư mục riêng của Syncthing: không phải tài liệu


def noi(*a):
    print(*a, flush=True)


def bam(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for k in iter(lambda: f.read(1 << 20), b''):
            h.update(k)
    return h.hexdigest()


def trong_dong_bo(duong, kho):
    """Đường dẫn (hay thư mục cha của nó) là thư mục Syncthing, hay nằm trong kho: trả về mô tả, không thì ''."""
    d = os.path.abspath(duong)
    k = os.path.normcase(os.path.abspath(kho))
    while True:
        if os.path.normcase(d) == k:
            return 'kho ' + d
        if os.path.isdir(os.path.join(d, '.stfolder')):
            return 'thư mục đồng bộ Syncthing ' + d
        cha = os.path.dirname(d)
        if cha == d:
            return ''
        d = cha


def ds_tep(goc):
    """{đường dẫn a/b/c: đường dẫn thật} mọi tệp dưới goc, bỏ thư mục riêng của Syncthing. Không theo lối tắt."""
    ra = {}
    if not os.path.isdir(goc):
        return ra
    for r, ds, fs in os.walk(goc):
        ds[:] = [d for d in ds if d.lower() not in BO_THU_MUC and not os.path.islink(os.path.join(r, d))]
        for f in fs:
            p = os.path.join(r, f)
            ra[os.path.relpath(p, goc).replace(os.sep, '/')] = p
    return ra


def khu(rel):
    p = rel.split('/')
    if p[0].lower() == 'nhan-vien' and len(p) > 2:
        return p[0] + '/' + p[1]
    return p[0] if len(p) > 1 else '(gốc kho)'


def luc(p):
    return datetime.datetime.fromtimestamp(os.path.getmtime(p)).strftime('%Y-%m-%d %H:%M:%S')


def doi_chieu(khoi_phuc, kho):
    """Danh sách dòng của bảng, mỗi tệp một dòng (dict). Chỉ đọc."""
    kp = ds_tep(khoi_phuc)
    dong, khu_kp = [], {}
    for rel in sorted(kp):
        k = khu(rel)
        khu_kp.setdefault(k, set()).add(rel)
        pk = os.path.join(kho, *rel.split('/'))
        d = {'khu': k, 'tep': rel, 'co_khoi_phuc': os.path.getsize(kp[rel]), 'sua_khoi_phuc': luc(kp[rel]), 'sha256_khoi_phuc': bam(kp[rel]),
             'co_kho': '', 'sua_kho': '', 'sha256_kho': '', 'ghi_chu': ''}
        if os.path.isfile(pk):
            d.update(co_kho=os.path.getsize(pk), sua_kho=luc(pk), sha256_kho=bam(pk))
            if d['sha256_kho'] == d['sha256_khoi_phuc']:
                d['trang_thai'] = 'trung'
            else:
                d['trang_thai'] = 'khac'
                d['ghi_chu'] = 'kho sửa sau' if os.path.getmtime(pk) > os.path.getmtime(kp[rel]) else 'bản khôi phục sửa sau'
        else:
            d['trang_thai'] = 'chua-co'
        dong.append(d)
    for k in sorted(khu_kp):                    # kho có mà bản khôi phục không: chỉ phần đồng bộ với máy nhân viên
        if k.split('/')[0].lower() not in KHU_DONG_BO:
            continue
        for rel, p in sorted(ds_tep(os.path.join(kho, *k.split('/'))).items()):
            rel = k + '/' + rel
            if rel not in khu_kp[k]:
                dong.append({'khu': k, 'tep': rel, 'trang_thai': 'chi-trong-kho', 'co_khoi_phuc': '', 'sua_khoi_phuc': '', 'sha256_khoi_phuc': '',
                             'co_kho': os.path.getsize(p), 'sua_kho': luc(p), 'sha256_kho': bam(p), 'ghi_chu': ''})
    return dong


COT = ('khu', 'tep', 'trang_thai', 'co_khoi_phuc', 'sua_khoi_phuc', 'co_kho', 'sua_kho', 'sha256_khoi_phuc', 'sha256_kho', 'ghi_chu')
TRANG_THAI = ('chua-co', 'trung', 'khac', 'chi-trong-kho')


def main(argv=None):
    for dong in (sys.stdout, sys.stderr):
        if not dong.isatty():
            dong.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description='Đối chiếu bản khôi phục với kho, chỉ đọc (xem đầu tệp).')
    ap.add_argument('khoi_phuc', help='thư mục khôi phục (khoa-sao-luu.py kiem --khoi-phuc)')
    ap.add_argument('--kho', default=os.environ.get('DAUNAO_KHO') or r'C:\Kho')
    ap.add_argument('--ra', help='tệp CSV ghi bảng từng tệp (mặc định: cạnh thư mục khôi phục)')
    a = ap.parse_args(argv)
    kp, kho = os.path.abspath(a.khoi_phuc), os.path.abspath(a.kho)
    if not os.path.isdir(kp) or not os.listdir(kp):
        raise SystemExit('Không thấy bản khôi phục ở %s (thư mục trống hay không có).' % kp)
    if trong_dong_bo(kp, kho):
        raise SystemExit('Bản khôi phục %s nằm trong %s: nó phải nằm cách ly ngoài kho và ngoài mọi thư mục Syncthing.' % (kp, trong_dong_bo(kp, kho)))
    ra = os.path.abspath(a.ra) if a.ra else kp.rstrip('\\/') + '-doi-chieu-%s.csv' % datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    if os.path.exists(ra):
        raise SystemExit('Đã có tệp %s: không ghi đè. Chọn tên khác bằng --ra.' % ra)
    if trong_dong_bo(ra, kho) or trong_dong_bo(ra, kp):
        raise SystemExit('Không ghi bảng vào %s: bảng phải nằm ngoài kho, ngoài bản khôi phục và ngoài mọi thư mục Syncthing.' % ra)
    dong = doi_chieu(kp, kho)
    with open(ra, 'x', encoding='utf-8-sig', newline='') as f:        # utf-8-sig: Excel mở đúng chữ tiếng Việt
        w = csv.DictWriter(f, fieldnames=COT, extrasaction='ignore')
        w.writeheader()
        w.writerows(dong)
    noi('Đối chiếu bản khôi phục %s với kho %s (chỉ đọc, không chép gì):' % (kp, kho))
    noi()
    noi('%-28s %6s %10s  %-19s  %8s %6s %5s %13s  %s' % ('Khu', 'Tệp', 'Cỡ (KB)', 'Sửa gần nhất', 'chưa có', 'trùng', 'khác', 'chỉ trong kho', ''))
    for k in sorted({d['khu'] for d in dong}):
        ds = [d for d in dong if d['khu'] == k]
        kp_ds = [d for d in ds if d['trang_thai'] != 'chi-trong-kho']
        dem = {t: sum(1 for d in ds if d['trang_thai'] == t) for t in TRANG_THAI}
        thu_muc = os.path.join(kho, *k.split('/')) if k != '(gốc kho)' else kho
        st = 'thư mục Syncthing: chép vào là ra máy nhân viên' if os.path.isdir(os.path.join(thu_muc, '.stfolder')) else ''
        noi('%-28s %6d %10.1f  %-19s  %8d %6d %5d %13d  %s' % (k, len(kp_ds), sum(d['co_khoi_phuc'] for d in kp_ds) / 1024,
                                                             max((d['sua_khoi_phuc'] for d in kp_ds), default=''), dem['chua-co'], dem['trung'],
                                                             dem['khac'], dem['chi-trong-kho'], st))
    noi()
    noi('Bảng từng tệp (SHA-256 hai bên): %s' % ra)
    noi('Bản khôi phục chỉ có tài liệu tới lượt sao lưu cuối. Xem bảng rồi mới chép khu đã duyệt vào kho, theo docs\\PHUC-HOI-HOST.md bước 7;')
    noi('thư mục bàn đang chia sẻ trong Syncthing thì tạm dừng (Pause) nó trước khi chép.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
