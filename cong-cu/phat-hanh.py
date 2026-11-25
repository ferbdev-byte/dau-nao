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
GOC_ZIP = 'BanViec-Bao-Long-Scrap/'   # gói zip cũ: chỉ còn dùng để lấy may-chu.txt khi app\may-chu.txt chưa có

# Syncthing đi kèm tệp cài: bản chính thức, ghim mã (specs/020-b12-mot-tep-cai/contracts/hang-so.md mục 1). Đổi bản là đổi cả khối này.
ST_BAN = '2.1.7'
ST_ZIP = 'syncthing-windows-amd64-v2.1.7.zip'
ST_URL = 'https://github.com/syncthing/syncthing/releases/download/v2.1.7/syncthing-windows-amd64-v2.1.7.zip'
ST_SHA_ZIP = '3ce7da770f546a8d02b65b2e7ee31f2a3b8b7c3f990ede045590cca4172ecfe1'
ST_MUC_EXE = 'syncthing-windows-amd64-v2.1.7/syncthing.exe'
ST_SHA_EXE = 'cd9aea20afda2b9bdba5aff2e6ac964ed5c2e741ed4ceb48ad9e1be096ca7891'
ST_MUC_GIAY_PHEP = 'syncthing-windows-amd64-v2.1.7/LICENSE.txt'
ST_NGUON = 'https://github.com/syncthing/syncthing/releases/tag/v2.1.7'
ST_TAI_HAN, ST_TAI_TOI_DA = 180, 64 * 1024 * 1024
TEN_TEP_CAI = 'Cai-Ban-Viec.exe'


def bam(p):
    with open(p, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def lay_syncthing(tai=None):
    """Thư mục app\\syncthing\\v<bản> có syncthing.exe đúng mã ghim và LICENSE.txt. Có đủ thì dùng lại; không thì tải zip (chỉ HTTPS,
    có hạn giờ và cỡ) vào .tam, so mã zip, chỉ lấy hai mục cố định (không bung cả zip), so mã exe. Lệch hay hỏng: xoá tạm, SystemExit."""
    d = os.path.join(REPO, 'app', 'syncthing')
    v = os.path.join(d, 'v' + ST_BAN)
    exe, gp = os.path.join(v, 'syncthing.exe'), os.path.join(v, 'LICENSE.txt')
    if os.path.isfile(exe) and os.path.isfile(gp) and bam(exe) == ST_SHA_EXE:
        return v
    if tai is None:
        import lo_drive
        tai = lo_drive.tai_https
    os.makedirs(v, exist_ok=True)
    z = os.path.join(d, ST_ZIP + '.tam')
    tam = ((ST_MUC_EXE, exe + '.tam'), (ST_MUC_GIAY_PHEP, gp + '.tam'))
    try:
        tai(ST_URL, z, ST_TAI_HAN, ST_TAI_TOI_DA)
        if bam(z) != ST_SHA_ZIP:
            raise SystemExit('Zip Syncthing tải về lệch mã ghim: không dựng tệp cài.')
        with zipfile.ZipFile(z) as zf:
            for muc, dich in tam:
                with zf.open(muc) as r, open(dich, 'wb') as w:
                    shutil.copyfileobj(r, w)
        if bam(exe + '.tam') != ST_SHA_EXE:
            raise SystemExit('syncthing.exe trong zip lệch mã ghim: không dựng tệp cài.')
        os.replace(gp + '.tam', gp)
        os.replace(exe + '.tam', exe)
    except SystemExit:
        raise
    except Exception as e:
        raise SystemExit('Lấy Syncthing %s không được (%s: %s): không dựng tệp cài.' % (ST_BAN, type(e).__name__, e))
    finally:
        for p in (z,) + tuple(t for _, t in tam):
            _xoa(p)
    return v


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


class ChuaGoPhieu(Exception):
    """phat() dừng trước khi gỡ phiếu cũ (chép tạm hỏng, hay bản chép tạm lệch mã băm): bản đang phát hành còn nguyên."""


def _xoa(p):
    try:
        os.remove(p)
    except OSError:
        pass


def phat(exe, kho, dat_ngay):
    """Đặt bản vừa thử vào Chung\\Claude\\tram, dùng cho cả đường tay lẫn đường tự động:
    chép tạm và so mã băm trước khi gỡ phiếu cũ; đặt bằng đổi tên (không được thì chép đè); so mã băm bản đã đặt rồi mới ghi phiếu."""
    import tram
    from thienkhu import hop_thu
    d = os.path.join(kho, 'Chung', 'Claude', 'tram')
    phieu, dich = os.path.join(d, 'phien-ban.json'), os.path.join(d, 'Tram.exe')   # tên cũ: máy cài từ trước khi đổi tên tìm đúng tên Tram.exe
    tam = os.path.join(REPO, 'app', 'build', 'Tram.exe.tam')   # trên máy chủ repo nằm trong kho: cùng ổ với chỗ phát hành
    try:
        goc = bam(exe)
        os.makedirs(d, exist_ok=True)
        os.makedirs(os.path.dirname(tam), exist_ok=True)
        shutil.copyfile(exe, tam)
        if bam(tam) != goc:
            raise ChuaGoPhieu('bản chép tạm lệch mã băm với bản vừa dựng')
    except ChuaGoPhieu:
        _xoa(tam)
        raise
    except OSError as e:
        _xoa(tam)
        raise ChuaGoPhieu('chép tạm không được (%s)' % type(e).__name__) from e
    try:
        os.remove(phieu)   # gỡ phiếu cũ trước khi đụng Tram.exe, để không máy nào nhận nhầm một file exe mới về dở
    except FileNotFoundError:
        pass
    except OSError as e:
        _xoa(tam)
        raise ChuaGoPhieu('không gỡ được phiếu cũ (%s)' % type(e).__name__) from e
    try:
        os.replace(tam, dich)
    except OSError:                     # tệp đích đang bị mở (đồng bộ, diệt virus) hay khác ổ: chép đè, thử 3 lần cách 2 giây
        for lan in range(3):
            try:
                shutil.copyfile(tam, dich)
                break
            except OSError:
                if lan == 2:
                    _xoa(tam)
                    raise
                time.sleep(2)
        _xoa(tam)
    if bam(dich) != goc:
        raise RuntimeError('Tram.exe đã đặt lệch mã băm với bản vừa dựng: không ghi phiếu')
    with open(phieu + '.tam', 'w', encoding='utf-8') as f:
        json.dump({'sha256': goc, 'size': os.path.getsize(exe), 'luc': time.time(), 'phien_ban': tram.PHIEN_BAN, 'thay_doi': tram.thay_doi_gan()}, f, ensure_ascii=False)
    os.replace(phieu + '.tam', phieu)
    print('phát hành: bản', tram.PHIEN_BAN, goc[:12])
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
    tam = z + '.tam'
    with zipfile.ZipFile(tam, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for n in sorted(tep):
            zf.writestr(n, tep[n])
    try:                                # kiểm gói tạm trước khi thay: gói hỏng thì gói cũ còn nguyên, máy mới vẫn cài được
        with zipfile.ZipFile(tam) as zf:
            hong = zf.testzip()
            trong = hashlib.sha256(zf.read(GOC_ZIP + 'BanViec.exe')).hexdigest()
    except (OSError, zipfile.BadZipFile, KeyError) as e:
        hong, trong = 'không đọc lại được gói (%s)' % type(e).__name__, ''
    if hong or trong != bam(exe):
        _xoa(tam)
        raise SystemExit('Gói zip hỏng: %s' % (hong or 'file exe trong gói khác file vừa thử'))
    os.replace(tam, z)
    print('gói tải về:', os.path.getsize(z), 'byte |', sorted(n[len(GOC_ZIP):] for n in tep), '| mã', bam(z)[:12])
    return z, bam(z)


def main():
    a = argparse.ArgumentParser(description='Phát hành một bản Bàn Việc')
    a.add_argument('--kho', default=r'C:\Kho')
    a.add_argument('--dat-ngay', action='append', default=[], help='tên bàn nhận bản mới vào hộp thư ngay (lặp lại được)')
    a.add_argument('--khong-thu', action='store_true', help='bỏ bước thử cập nhật (chỉ khi biết rõ vì sao)')
    a.add_argument('--tu-dong', action='store_true', help='chỉ máy chủ dùng, khi tự phát hành sau lượt tự cập nhật: không bao giờ bỏ bước thử, '
                   'không đặt vào hộp thư bàn nào, mỗi chỗ dừng một mã thoát riêng (specs/015-tu-phat-hanh/contracts/phat-hanh-tu-dong.md)')
    o = a.parse_args()
    td = o.tu_dong
    if td and (o.dat_ngay or o.khong_thu):
        print('--tu-dong không đi cùng --dat-ngay hay --khong-thu: không làm gì.')
        return 2
    import tram
    try:
        with open(os.path.join(o.kho, 'Chung', 'Claude', 'tram', 'phien-ban.json'), encoding='utf-8') as f:
            dang = json.load(f).get('phien_ban', 0)
    except (OSError, ValueError):
        dang = 0
    print('bản trong mã', tram.PHIEN_BAN, '| bản đang phát hành', dang)
    if tram.PHIEN_BAN <= dang:
        print('Bản trong mã chưa lớn hơn bản đang phát hành: tăng PHIEN_BAN và ghi THAY_DOI trong tram/tram.py trước.')
        return 10 if td else 1
    if td and not dang:
        print('Kho này chưa có bản Bàn Việc nào đang phát hành: máy chủ không tự phát hành bản đầu tiên (không có bản cũ để thử cập nhật). '
              'Chạy tay một lần: python cong-cu/phat-hanh.py')
        return 11
    if not os.path.isfile(os.path.join(REPO, 'app', 'may-chu.txt')) and not os.path.isfile(os.path.join(REPO, 'app', 'BanViec-Bao-Long-Scrap.zip')):
        print('Chưa có app\\may-chu.txt (mã thiết bị Syncthing của máy chủ, đi trong gói cài cho máy mới). Mở Syncthing của máy chủ, '
              'Actions > Show ID, chép mã đó vào app\\may-chu.txt rồi chạy lại. Chưa phát hành gì.')
        return 12 if td else 1
    exe = dung()
    if not exe:
        print('Dựng BanViec.exe không được (lỗi ở trên), không phát hành.')
        return 13 if td else 1
    print('đã dựng', exe, bam(exe)[:12])
    if not dang and not o.khong_thu:
        print('Kho này chưa có bản Bàn Việc nào đang phát hành (máy chủ mới hay vừa dựng lại): không có bản cũ để thử cập nhật, bỏ bước thử.')
    elif not o.khong_thu:
        import thu_cap_nhat
        if td:                          # dọn Bàn Việc thử mồ côi của một lượt trước bị dừng giữa chừng (chỉ BanViec.exe chạy từ thư mục thử)
            g = os.path.join(REPO, 'Cho-xoa', 'thu-cap-nhat')
            try:
                thu_cap_nhat._diet(g)
                time.sleep(3)           # bản thử có thể tự mở lại: dọn hai lần như thu()
                thu_cap_nhat._diet(g)
            except Exception as e:
                print('Dọn bản thử cũ không được (%s), vẫn thử.' % type(e).__name__)
        dat, tong = thu_cap_nhat.thu(exe, o.kho)
        if dat != tong:
            print('Thử cập nhật chưa đạt (%d/%d): không phát hành.' % (dat, tong))
            return 14 if td else 1
    if not td:
        phat(exe, o.kho, o.dat_ngay)
        goi_tai_ve(exe)
        return 0
    try:
        phat(exe, o.kho, [])            # đường tự động không bao giờ đặt vào hộp thư bàn nào
    except ChuaGoPhieu as e:
        print('Chưa đặt được bản mới (%s): bản đang phát hành còn nguyên.' % e)
        return 17
    except Exception as e:
        print('Đặt bản mới hỏng sau khi gỡ phiếu cũ (%s: %s): phát hành dở.' % (type(e).__name__, e))
        return 15
    try:
        goi_tai_ve(exe)
    except (Exception, SystemExit) as e:
        print('Đã phát hành nhưng gói tải về chưa làm lại được (%s: %s): gói cũ còn nguyên.' % (type(e).__name__, e))
        return 16
    return 0


if __name__ == '__main__':
    sys.exit(main())
