# -*- coding: utf-8 -*-
"""Dọn tệp cài Bàn Việc mà máy chủ đã tự đặt lên Google Drive trước B51 (link tải cũ). Chạy một lần.

    python cong-cu\\don-tep-cai-tren-drive.py           # chỉ in danh sách tệp sẽ xoá, không xoá gì
    python cong-cu\\don-tep-cai-tren-drive.py --that    # xoá thật đúng các tệp trong danh sách

Chỉ xoá tệp máy chủ đã tạo: mã tệp Drive lấy từ sổ Nhat-ky\\tai-ban-viec.json (bản cho mọi bàn) và tai-ban-viec-thu.json (bản thử, B48).
Mỗi tệp được đọc lại ở đúng chỗ máy chủ đã đặt (<remote>:Tai-Ban-Viec/Cai-Ban-Viec.exe, ...-thu.exe) bằng đúng remote đã tạo nó; mã tệp ở đó
khớp mã trong sổ thì mới vào danh sách. Không có sổ, mã sai dạng, tệp không còn hay mang mã khác thì bỏ qua, không đụng. Xoá bằng
`rclone deletefile` (Drive chuyển tệp vào Thùng rác), rồi đọc lại để chắc tệp đã đi. Không xoá thư mục, không đụng tệp nào khác.

Chạy trong cửa sổ cmd thường trên máy host (không chạy trong ứng dụng Claude: ứng dụng đó đọc một rclone.conf khác).
Cờ: --nhat-ky <thư mục> (mặc định <kho>\\_DAU-NAO\\Nhat-ky, kho lấy từ cau-hinh.json), --remote <tên> (mặc định remote_tai_ban_viec
trong cau-hinh.json, không có thì tai-ban-viec), --rclone <đường rclone.exe>.
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THU_MUC = 'Tai-Ban-Viec'
SO = (('tai-ban-viec.json', 'Cai-Ban-Viec.exe'), ('tai-ban-viec-thu.json', 'Cai-Ban-Viec-thu.exe'))
MA_DRIVE = re.compile(r'[A-Za-z0-9_\-]{10,100}')
TEN_REMOTE = re.compile(r'[A-Za-z0-9_\-]{1,40}')
NOWIN = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


def noi(*a):
    print(*a, flush=True)


def tim_rclone():
    la = os.environ.get('LOCALAPPDATA', '')
    for p in (r'C:\rclone\rclone.exe', os.path.join(la, 'Microsoft', 'WinGet', 'Links', 'rclone.exe')):
        if os.path.exists(p):
            return p
    g = glob.glob(os.path.join(la, 'Microsoft', 'WinGet', 'Packages', 'Rclone.Rclone*', '*', 'rclone.exe')) if la else []
    return g[0] if g else shutil.which('rclone')


def cau_hinh():
    try:
        with open(os.path.join(GOC, 'cau-hinh.json'), encoding='utf-8-sig') as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def chay_rclone(lenh):
    """(mã thoát, stdout) của một lệnh rclone."""
    try:
        r = subprocess.run(lenh, capture_output=True, timeout=300, creationflags=NOWIN)
        return r.returncode, r.stdout
    except (OSError, subprocess.TimeoutExpired):
        return -1, b''


def ma_tren_drive(chay, rc, dich):
    """Mã tệp Drive ở đúng đường dich, hay None khi không có tệp (hay không đọc được)."""
    ma, ra = chay([rc, 'lsjson', '--stat', dich])
    if ma != 0:
        return None
    try:
        d = json.loads(ra.decode('utf-8'))
    except (ValueError, UnicodeDecodeError, RecursionError):
        return None
    return d.get('ID') if isinstance(d, dict) and not d.get('IsDir') and isinstance(d.get('ID'), str) else None


def danh_sach(chay, rc, nhat_ky, remote):
    """[(đường trên Drive, mã tệp)] của các tệp máy chủ đã tạo mà vẫn còn đúng chỗ, đúng mã."""
    ds = []
    for so, ten in SO:
        p = os.path.join(nhat_ky, so)
        try:
            with open(p, encoding='utf-8') as f:
                ma = json.load(f).get('ma')
        except (OSError, ValueError, AttributeError):
            noi('- %s: không có sổ, bỏ qua.' % so)
            continue
        if not (isinstance(ma, str) and MA_DRIVE.fullmatch(ma)):
            noi('- %s: sổ không có mã tệp Drive, bỏ qua.' % so)
            continue
        dich = '%s:%s/%s' % (remote, THU_MUC, ten)
        tren = ma_tren_drive(chay, rc, dich)
        if tren != ma:
            noi('- %s: %s, bỏ qua (không đụng).' % (dich, 'không còn tệp ở đó' if tren is None else 'tệp ở đó mang mã khác sổ (%s)' % tren))
            continue
        ds.append((dich, ma))
    return ds


def main(argv=None, chay=chay_rclone):
    ap = argparse.ArgumentParser(description='Dọn tệp cài Bàn Việc máy chủ đã tự đặt lên Google Drive (B51).')
    ap.add_argument('--that', action='store_true', help='xoá thật (không có cờ này thì chỉ in danh sách)')
    ap.add_argument('--nhat-ky')
    ap.add_argument('--remote')
    ap.add_argument('--rclone')
    a = ap.parse_args(argv)
    ch = cau_hinh()
    nhat_ky = a.nhat_ky or os.path.join(str(ch.get('kho') or r'C:\Kho'), '_DAU-NAO', 'Nhat-ky')
    remote = a.remote or str(ch.get('remote_tai_ban_viec') or 'tai-ban-viec')
    if not TEN_REMOTE.fullmatch(remote):
        noi('Tên remote không hợp lệ: %s' % remote)
        return 2
    rc = a.rclone or tim_rclone()
    if not rc:
        noi('Không tìm thấy rclone.')
        return 2
    noi('Sổ: %s; remote: %s' % (nhat_ky, remote))
    ds = danh_sach(chay, rc, nhat_ky, remote)
    if not ds:
        noi('Không có tệp nào của máy chủ còn trên Drive. Không xoá gì.')
        return 0
    noi('Tệp máy chủ đã tạo, sẽ xoá:')
    for dich, ma in ds:
        noi('  %s  (mã %s)' % (dich, ma))
    if not a.that:
        noi('Chưa xoá gì. Chạy lại với --that để xoá đúng các tệp trên.')
        return 0
    hong = 0
    for dich, ma in ds:
        if ma_tren_drive(chay, rc, dich) != ma:       # đọc lại ngay trước khi xoá: tệp đổi thì thôi
            noi('Bỏ qua %s: tệp vừa đổi.' % dich)
            hong += 1
            continue
        if chay([rc, 'deletefile', dich])[0] != 0 or ma_tren_drive(chay, rc, dich) is not None:
            noi('Không xoá được %s.' % dich)
            hong += 1
            continue
        noi('Đã xoá %s (vào Thùng rác Drive).' % dich)
    return 1 if hong else 0


if __name__ == '__main__':
    sys.exit(main())
