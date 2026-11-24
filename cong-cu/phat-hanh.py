# -*- coding: utf-8 -*-
"""Phát hành một bản Bàn Việc bằng một lệnh, chạy trên máy chủ từ nhánh main đã kéo về:

    python cong-cu/phat-hanh.py [--dat-ngay Cuong] [--khong-thu]

1. So bản: số bản trong tram/tram.py phải lớn hơn bản đang phát hành trong Chung\\Claude\\tram.
2. Dựng app\\build\\BanViec.exe bằng tram/dong_goi.py (không tự đặt vào thư mục Chung).
3. Thử một lần cập nhật từ bản đang phát hành lên bản mới (cong-cu/thu_cap_nhat.py). Bước nào trượt thì dừng, không phát hành.
4. Phát hành: gỡ phiếu cũ, chép Tram.exe, ghi phiếu phien-ban.json; Syncthing đưa về mọi máy, Bàn Việc tự thay mình.
   --dat-ngay <bàn>: đặt luôn bản mới vào hộp thư cập nhật của các bàn này (máy chưa thấy thư mục Chung vẫn nhận được);
   các bàn khác máy chủ tự đặt khi thấy chạy bản cũ quá lâu.
5. Làm lại gói tải về app\\BanViec-Bao-Long-Scrap.zip từ tram/goi (tờ hướng dẫn, PDF), docs/DUNG-HANG-NGAY.md, file exe vừa thử,
   và may-chu.txt (app\\may-chu.txt, hay lấy từ gói cũ). Gói này và may-chu.txt nằm ngoài git."""
import argparse
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import time
import zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'tram'))
sys.path.insert(0, os.path.join(REPO, 'van-phong'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
GOC_ZIP = 'BanViec-Bao-Long-Scrap/'
TEN_PDF = 'Huong-dan-cai-dat-Ban-Viec-Bao-Long-Scrap.pdf'


def bam(p):
    with open(p, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def dung():
    """Dựng BanViec.exe. TRAM_CHUNG trỏ vào chỗ không có, để dong_goi.py không tự đặt bản chưa thử vào thư mục Chung."""
    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        # gặp 24/11 trên máy host: PyInstaller cài --user từ trong gói MSIX của Claude desktop nằm ở thư mục ảo của gói, PowerShell thường không thấy
        print('Python này (%s) chưa có PyInstaller. Cài: "%s" -m pip install --user pyinstaller' % (sys.executable, sys.executable))
        return None
    env = dict(os.environ, TRAM_CHUNG=os.path.join(REPO, 'app', 'build', 'khong-dat'), PYTHONIOENCODING='utf-8')
    p = subprocess.run([sys.executable, os.path.join(REPO, 'tram', 'dong_goi.py')], cwd=REPO, env=env,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    exe = os.path.join(REPO, 'app', 'build', 'BanViec.exe')
    if p.returncode == 0 and os.path.isfile(exe):
        return exe
    dong = p.stdout.decode('utf-8', 'replace').splitlines()
    print('\n'.join(['Dựng BanViec.exe hỏng (mã %s), các dòng cuối của bước dựng:' % p.returncode] + dong[-15:]))
    return None


def phat(exe, kho, dat_ngay):
    import tram
    from thienkhu import hop_thu
    d = os.path.join(kho, 'Chung', 'Claude', 'tram')
    os.makedirs(d, exist_ok=True)
    try:
        os.remove(os.path.join(d, 'phien-ban.json'))   # gỡ phiếu cũ trước, để không máy nào nhận nhầm một file exe mới về dở
    except OSError:
        pass
    shutil.copyfile(exe, os.path.join(d, 'Tram.exe'))   # tên cũ: máy cài từ trước khi đổi tên tìm đúng tên này
    with open(os.path.join(d, 'phien-ban.json'), 'w', encoding='utf-8') as f:
        json.dump({'sha256': bam(exe), 'size': os.path.getsize(exe), 'luc': time.time(), 'phien_ban': tram.PHIEN_BAN, 'thay_doi': tram.thay_doi_gan()}, f, ensure_ascii=False)
    print('phát hành: bản', tram.PHIEN_BAN, bam(exe)[:12])
    dat_rclone(kho)
    ph = hop_thu.ban_phat_hanh(d)
    for ban in dat_ngay:
        print('đặt vào hộp thư bàn', ban + ':', hop_thu.dat_ban_moi(kho, ban, d, ph))


def dat_rclone(kho):
    """Đặt rclone của máy chủ vào Chung\\Claude\\cong-cu kèm mã băm, để Bàn Việc nối Google Drive của người dùng mà máy nhân viên không phải tự cài."""
    import glob
    la = os.environ.get('LOCALAPPDATA', '')      # cùng chỗ tìm như máy chủ (may_chu/sao_luu.find_rclone)
    rc = next((p for p in (r'C:\rclone\rclone.exe', os.path.join(la, 'Microsoft', 'WinGet', 'Links', 'rclone.exe')) if os.path.exists(p)), None) \
        or next(iter(glob.glob(os.path.join(la, 'Microsoft', 'WinGet', 'Packages', 'Rclone.Rclone*', '*', 'rclone.exe'))), None)
    if not rc:
        print('rclone: máy chủ chưa có, Bàn Việc chưa nối Google Drive được')
        return
    d = os.path.join(kho, 'Chung', 'Claude', 'cong-cu')
    os.makedirs(d, exist_ok=True)
    p, j = os.path.join(d, 'rclone.exe'), os.path.join(d, 'rclone.json')
    if not os.path.isfile(p) or bam(p) != bam(rc):
        try:
            os.remove(j)              # gỡ mã băm cũ trước: không máy nào dùng một file chép dở
        except OSError:
            pass
        shutil.copyfile(rc, p)
    with open(j, 'w', encoding='utf-8') as f:
        json.dump({'sha256': bam(p), 'size': os.path.getsize(p)}, f)
    print('rclone: đã đặt vào', d, bam(p)[:12])


def goi_tai_ve(exe):
    """Gói zip cho máy mới cài. Trả về (đường dẫn, mã băm)."""
    z = os.path.join(REPO, 'app', 'BanViec-Bao-Long-Scrap.zip')
    may_chu = os.path.join(REPO, 'app', 'may-chu.txt')
    if os.path.isfile(may_chu):
        mc = open(may_chu, 'rb').read()
    else:
        with zipfile.ZipFile(z) as cu:
            mc = cu.read(GOC_ZIP + 'may-chu.txt')
        with open(may_chu, 'wb') as f:   # lần sau khỏi phải lấy từ gói cũ
            f.write(mc)
    hd = open(os.path.join(REPO, 'tram', 'goi', 'HUONG-DAN.txt'), encoding='utf-8').read().replace('\r\n', '\n').replace('\n', '\r\n')
    tep = {GOC_ZIP + 'HUONG-DAN.txt': hd.encode('utf-8'), GOC_ZIP + 'may-chu.txt': mc, GOC_ZIP + 'BanViec.exe': open(exe, 'rb').read(),
           GOC_ZIP + 'DUNG-HANG-NGAY.txt': open(os.path.join(REPO, 'docs', 'DUNG-HANG-NGAY.md'), 'rb').read(),
           GOC_ZIP + TEN_PDF: open(os.path.join(REPO, 'tram', 'goi', TEN_PDF), 'rb').read()}
    with zipfile.ZipFile(z + '.tam', 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for n in sorted(tep):
            zf.writestr(n, tep[n])
    os.replace(z + '.tam', z)
    with zipfile.ZipFile(z) as zf:
        hong = zf.testzip()
        trong = hashlib.sha256(zf.read(GOC_ZIP + 'BanViec.exe')).hexdigest()
    if hong or trong != bam(exe):
        raise SystemExit('Gói zip hỏng: %s' % (hong or 'file exe trong gói khác file vừa thử'))
    print('gói tải về:', os.path.getsize(z), 'byte |', sorted(n[len(GOC_ZIP):] for n in tep), '| mã', bam(z)[:12])
    return z, bam(z)


def main():
    a = argparse.ArgumentParser(description='Phát hành một bản Bàn Việc')
    a.add_argument('--kho', default=r'C:\Kho')
    a.add_argument('--dat-ngay', action='append', default=[], help='tên bàn nhận bản mới vào hộp thư ngay (lặp lại được)')
    a.add_argument('--khong-thu', action='store_true', help='bỏ bước thử cập nhật (chỉ khi biết rõ vì sao)')
    o = a.parse_args()
    import tram
    try:
        with open(os.path.join(o.kho, 'Chung', 'Claude', 'tram', 'phien-ban.json'), encoding='utf-8') as f:
            dang = json.load(f).get('phien_ban', 0)
    except (OSError, ValueError):
        dang = 0
    print('bản trong mã', tram.PHIEN_BAN, '| bản đang phát hành', dang)
    if tram.PHIEN_BAN <= dang:
        print('Bản trong mã chưa lớn hơn bản đang phát hành: tăng PHIEN_BAN và ghi THAY_DOI trong tram/tram.py trước.')
        return 1
    if not os.path.isfile(os.path.join(REPO, 'app', 'may-chu.txt')) and not os.path.isfile(os.path.join(REPO, 'app', 'BanViec-Bao-Long-Scrap.zip')):
        print('Chưa có app\\may-chu.txt (mã thiết bị Syncthing của máy chủ, đi trong gói cài cho máy mới). Mở Syncthing của máy chủ, '
              'Actions > Show ID, chép mã đó vào app\\may-chu.txt rồi chạy lại. Chưa phát hành gì.')
        return 1
    exe = dung()
    if not exe:
        print('Dựng BanViec.exe không được (lỗi ở trên), không phát hành.')
        return 1
    print('đã dựng', exe, bam(exe)[:12])
    if not dang and not o.khong_thu:
        print('Kho này chưa có bản Bàn Việc nào đang phát hành (máy chủ mới hay vừa dựng lại): không có bản cũ để thử cập nhật, bỏ bước thử.')
    elif not o.khong_thu:
        import thu_cap_nhat
        dat, tong = thu_cap_nhat.thu(exe, o.kho)
        if dat != tong:
            print('Thử cập nhật chưa đạt (%d/%d): không phát hành.' % (dat, tong))
            return 1
    phat(exe, o.kho, o.dat_ngay)
    goi_tai_ve(exe)
    return 0


if __name__ == '__main__':
    sys.exit(main())
