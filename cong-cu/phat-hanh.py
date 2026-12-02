# -*- coding: utf-8 -*-
"""Phát hành một bản Bàn Việc bằng một lệnh, chạy trên máy chủ từ nhánh main đã kéo về:

    python cong-cu/phat-hanh.py [--dat-ngay Cuong] [--khong-thu]

1. So bản: số bản trong tram/tram.py phải lớn hơn bản đang phát hành trong Chung\\Claude\\tram.
2. Dựng app\\build\\BanViec.exe bằng tram/dong_goi.py (không tự đặt vào thư mục Chung).
3. Thử một lần cập nhật từ bản đang phát hành lên bản mới (cong-cu/thu_cap_nhat.py). Bước nào trượt thì dừng, không phát hành.
4. Phát hành: gỡ phiếu cũ, chép Tram.exe, ghi phiếu phien-ban.json; Syncthing đưa về mọi máy, Bàn Việc tự thay mình.
   --dat-ngay <bàn>: đặt luôn bản mới vào hộp thư cập nhật của các bàn này (máy chưa thấy thư mục Chung vẫn nhận được);
   các bàn khác máy chủ tự đặt khi thấy chạy bản cũ quá lâu.
5. Làm lại tệp cài cho máy mới app\\Cai-Ban-Viec.exe (một tệp, tram/dong_goi.py --tep-cai): BanViec.exe vừa thử, Syncthing ghim mã
   (tải về app\\syncthing lần đầu), may-chu.txt (app\\may-chu.txt, hay lấy từ gói zip cũ), giấy phép Syncthing. Kèm sổ app\\Cai-Ban-Viec.json.
   Tất cả nằm ngoài git và ngoài sao lưu.
   --tu-dong --chi-tep-cai: máy chủ gọi khi tệp cài thiếu hay lệch bản đang phát hành; chỉ đọc phiếu và Tram.exe, chỉ làm lại tệp cài.
6. Phát hành thử theo bàn (specs/026-b26-phat-hanh-thu-theo-ban/contracts/phat-hanh-thu.md mục 1), chỉ máy chủ gọi, cùng --tu-dong:
   --giu-thu: dựng, thử như bước 2-3 rồi chép bản vừa dựng vào chỗ giữ <kho>\\_DAU-NAO\\app\\build\\ban-thu kèm phiếu, không đụng Chung (mã 18).
   --mo-ban-thu: không dựng, không thử; chỉ ĐỌC sổ lượt thử (không ghi gì vào sổ đó); đủ năm điều kiện thì đặt bản giữ vào Chung (mã 19).
   phat() ghi sổ riêng bản đang phát hành <kho>\\_DAU-NAO\\Nhat-ky\\ban-dang-phat.json sau khi ghi phiếu Chung."""
import argparse
import glob
import hashlib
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
from thienkhu import ghi_an_toan as gat  # noqa: E402  (ghi an toàn của máy chủ: tạm, fsync, thay một bước)
ZIP_CU = 'BanViec-*.zip'   # gói zip cũ (cách cài trước tệp cài): dò bằng mẫu để mã không viết tên công ty; chỉ còn để lấy may-chu.txt và báo trạng thái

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


def zip_cu():
    """Đường gói zip cũ trong app\\ nếu còn, không thì None."""
    ds = sorted(glob.glob(os.path.join(REPO, 'app', ZIP_CU)))
    return ds[0] if ds else None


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
    z = gat.ten_tam(os.path.join(d, ST_ZIP))
    tam_exe, tam_gp = gat.ten_tam(exe), gat.ten_tam(gp)
    tam = ((ST_MUC_EXE, tam_exe), (ST_MUC_GIAY_PHEP, tam_gp))
    try:
        tai(ST_URL, z, ST_TAI_HAN, ST_TAI_TOI_DA)
        if bam(z) != ST_SHA_ZIP:
            raise SystemExit('Zip Syncthing tải về lệch mã ghim: không dựng tệp cài.')
        with zipfile.ZipFile(z) as zf:
            for muc, dich in tam:
                with zf.open(muc) as r, open(dich, 'wb') as w:
                    shutil.copyfileobj(r, w)
        if bam(tam_exe) != ST_SHA_EXE:
            raise SystemExit('syncthing.exe trong zip lệch mã ghim: không dựng tệp cài.')
        gat.thay_tam(tam_gp, gp)
        gat.thay_tam(tam_exe, exe)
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


def _phieu_giu(kho):
    """Bản phiếu cũ giữ bền trên đĩa trong lúc thay Tram.exe: ở Nhat-ky của máy chủ, không ở thư mục Chung đồng bộ tới mọi máy."""
    return os.path.join(kho, '_DAU-NAO', 'Nhat-ky', 'phat-hanh-phieu-cu.json')


def tra_phieu_cu(kho):
    """Lượt trước dừng hẳn (sập, bị giết) sau khi gỡ phiếu mà trước khi thay được Tram.exe: Tram.exe còn đúng bản của phiếu đã giữ thì trả phiếu
    đó (chỉ tạo, không đè). Phiếu đang có thì bản giữ đã cũ, bỏ. Tram.exe khác bản đó thì không trả: máy nhân viên sẽ nhận nhầm."""
    d = os.path.join(kho, 'Chung', 'Claude', 'tram')
    phieu, dich, giu = os.path.join(d, 'phien-ban.json'), os.path.join(d, 'Tram.exe'), _phieu_giu(kho)
    try:
        with open(giu, 'rb') as f:
            b = f.read()
    except FileNotFoundError:
        return
    if os.path.lexists(phieu):
        _xoa(giu)
        return
    try:
        khop = os.path.isfile(dich) and bam(dich) == json.loads(b)['sha256']
    except (ValueError, KeyError, TypeError, OSError):
        khop = False
    if not khop:
        print('Có bản phiếu cũ của một lượt phát hành bị dừng giữa chừng, nhưng Tram.exe không còn đúng bản đó: không trả phiếu.')
        return
    try:
        gat.tao_moi(phieu, b)
    except OSError as e:
        print('Trả phiếu cũ không được (%s).' % type(e).__name__)
        return
    _xoa(giu)
    print('Đã trả phiếu phát hành của lượt trước bị dừng giữa chừng (Tram.exe còn nguyên bản đó).')


def phat(exe, kho, dat_ngay, nguon='phat-tay'):
    """Đặt bản vừa thử vào Chung\\Claude\\tram, dùng cho cả đường tay lẫn đường tự động:
    chép tạm và so mã băm trước khi gỡ phiếu cũ; giữ bản phiếu cũ bền trên đĩa (tra_phieu_cu trả lại nếu lượt này dừng hẳn giữa chừng);
    đặt bằng đổi tên một bước (Tram.exe bị giữ thì thử lại, rồi giữ bản cũ và phiếu cũ); so mã băm bản đã đặt rồi mới ghi phiếu,
    rồi ghi sổ riêng của máy chủ (nguon: phat-tay, tu-dong, mo)."""
    import tram
    from thienkhu import hop_thu, so_phat_hanh
    d = os.path.join(kho, 'Chung', 'Claude', 'tram')
    phieu, dich = os.path.join(d, 'phien-ban.json'), os.path.join(d, 'Tram.exe')   # tên cũ: máy cài từ trước khi đổi tên tìm đúng tên Tram.exe
    tam = gat.ten_tam(dich)          # tạm của ghi an toàn: .dang-ghi của kho (main đặt chỗ), cùng ổ với chỗ phát hành
    try:
        goc = bam(exe)
        os.makedirs(d, exist_ok=True)
        shutil.copyfile(exe, tam)
        if bam(tam) != goc:
            raise ChuaGoPhieu('bản chép tạm lệch mã băm với bản vừa dựng')
        with open(tam, 'r+b') as f:   # bản chép đã xuống đĩa trước khi gỡ phiếu cũ và thay Tram.exe
            os.fsync(f.fileno())
    except ChuaGoPhieu:
        _xoa(tam)
        raise
    except OSError as e:
        _xoa(tam)
        raise ChuaGoPhieu('chép tạm không được (%s)' % type(e).__name__) from e
    try:
        with open(phieu, 'rb') as f:
            phieu_cu = f.read()
    except FileNotFoundError:
        phieu_cu = None
    except OSError as e:
        _xoa(tam)
        raise ChuaGoPhieu('không đọc được phiếu cũ (%s)' % type(e).__name__) from e
    giu = _phieu_giu(kho)
    if phieu_cu is not None:
        try:
            gat.ghi_de(giu, phieu_cu)    # bền trên đĩa trước khi gỡ: dừng hẳn trước khi thay được Tram.exe thì lượt sau trả lại
        except OSError as e:
            _xoa(tam)
            raise ChuaGoPhieu('không giữ được bản phiếu cũ (%s)' % type(e).__name__) from e
    try:
        os.remove(phieu)   # gỡ phiếu cũ trước khi đụng Tram.exe, để không máy nào nhận nhầm một file exe mới về dở
    except FileNotFoundError:
        pass
    except OSError as e:
        _xoa(tam)
        raise ChuaGoPhieu('không gỡ được phiếu cũ (%s)' % type(e).__name__) from e
    for lan in range(3):                # tệp đích đang bị mở (đồng bộ, diệt virus): thử lại đổi tên; không bao giờ chép đè lên Tram.exe
        try:
            os.replace(tam, dich)
            break
        except OSError as e:
            if lan < 2:
                time.sleep(2)
                continue
            _xoa(tam)                   # Tram.exe cũ còn nguyên byte: trả phiếu cũ, bản đang phát hành dùng tiếp, lượt sau thử lại
            if phieu_cu is not None:
                try:
                    gat.ghi_de(phieu, phieu_cu)
                except OSError as e2:
                    raise RuntimeError('Tram.exe đang bị giữ và không trả được phiếu cũ (%s): bản cũ còn nguyên nhưng chưa có phiếu' % type(e2).__name__) from e
            _xoa(giu)
            raise ChuaGoPhieu('Tram.exe đang bị giữ (%s): giữ bản đang phát hành, thử lại lượt sau' % type(e).__name__) from e
    if bam(dich) != goc:
        raise RuntimeError('Tram.exe đã đặt lệch mã băm với bản vừa dựng: không ghi phiếu')
    gat.ghi_json(phieu, {'sha256': goc, 'size': os.path.getsize(exe), 'luc': time.time(), 'phien_ban': tram.PHIEN_BAN, 'thay_doi': tram.thay_doi_gan()},
                 ma_hoa='utf-8', ensure_ascii=False)
    _xoa(giu)
    try:                                # sổ riêng sau phiếu: hỏng thì máy chủ thấy Chung lệch sổ và không chạy, không chép bản đó
        so_phat_hanh.ghi_so(kho, {'phien_ban': tram.PHIEN_BAN, 'sha256': goc, 'size': os.path.getsize(dich)}, nguon)
    except OSError as e:
        print('Ghi sổ riêng của máy chủ không được (%s): máy chủ sẽ báo bản trong Chung lệch sổ.' % type(e).__name__)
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
        gat.chep(rc, p)
    gat.ghi_json(j, {'sha256': bam(p), 'size': os.path.getsize(p)}, ma_hoa='utf-8')
    print('rclone: đã đặt vào', d, bam(p)[:12])


def doc_tep_cai(p, ten):
    """Byte của goi/<ten> trong tệp cài vừa dựng, đọc bằng bộ đọc của chính PyInstaller (chỉ máy dựng có; không có thì ImportError)."""
    from PyInstaller.archive.readers import CArchiveReader
    a = CArchiveReader(p)
    for k in a.toc:
        if k.replace('\\', '/') == 'goi/' + ten:
            return a.extract(k)
    raise KeyError(ten)


LOI_TEP_CAI = {'co': 'tệp cài cũ còn nguyên và còn dùng được: máy mới cài bằng nó rồi tự lên bản mới.',
               'chi-zip': 'chưa có tệp cài nào; máy mới tạm cài bằng gói zip cũ (cách cũ: cài Syncthing tay, giải nén) rồi tự lên bản mới.',
               'khong': 'chưa có tệp cài nào và không còn gói cũ: chưa cài được máy mới.'}


def loi_tep_cai():
    """Lời theo trạng thái thật của thứ cài cho máy mới (contracts/hang-so.md mục 9), kèm câu máy chủ tự làm lại."""
    app = os.path.join(REPO, 'app')
    tt = 'co' if os.path.isfile(os.path.join(app, TEN_TEP_CAI)) else 'chi-zip' if zip_cu() else 'khong'
    return LOI_TEP_CAI[tt] + ' Máy chủ tự làm lại tệp cài ở các lượt tự phát hành sau (tối đa 3 lượt cho mỗi commit; có commit mới thì máy chủ thử lại).'


def goi_tai_ve(exe, tai=None, doc_lai=None):
    """Tệp cài một tệp cho máy mới app\\Cai-Ban-Viec.exe. Trả về (đường dẫn, mã băm). Hỏng thì SystemExit có lời; tệp cài và sổ cũ còn nguyên.
    Lập hàng sáu tệp (contracts mục 3), dựng bằng dong_goi.py --tep-cai (TRAM_CHUNG trỏ chỗ không có, như dung()), đọc lại ba tệp trong
    tệp vừa dựng, .tam rồi os.replace, rồi mới ghi sổ app\\Cai-Ban-Viec.json (mục 7)."""
    import tram
    app = os.path.join(REPO, 'app')
    may_chu = os.path.join(app, 'may-chu.txt')
    if os.path.isfile(may_chu):
        mc = open(may_chu, 'rb').read()
    else:
        z = zip_cu()
        if not z:
            raise SystemExit('Chưa có app\\may-chu.txt và không còn gói zip cũ để lấy mã máy chủ: không dựng tệp cài.')
        with zipfile.ZipFile(z) as cu:                   # trong gói cũ mọi tệp nằm dưới thư mục cùng tên với gói
            mc = cu.read(os.path.splitext(os.path.basename(z))[0] + '/may-chu.txt')
        gat.ghi_de(may_chu, mc)          # lần sau khỏi phải lấy từ gói cũ
    st = lay_syncthing(tai)
    sha_bv = bam(exe)
    hang = os.path.join(app, 'build', 'tep-cai')
    shutil.rmtree(hang, ignore_errors=True)
    os.makedirs(hang)
    gat.chep(exe, os.path.join(hang, 'BanViec.exe'))
    gat.chep(os.path.join(st, 'syncthing.exe'), os.path.join(hang, 'syncthing.exe'))
    gat.chep(os.path.join(st, 'LICENSE.txt'), os.path.join(hang, 'LICENSE-syncthing.txt'))
    gat.ghi_de(os.path.join(hang, 'may-chu.txt'), mc)
    gat.ghi_de(os.path.join(hang, 'NGUON-syncthing.txt'),
               'Syncthing %s, giấy phép MPL-2.0 (xem LICENSE-syncthing.txt). Mã nguồn của đúng bản này: %s\n' % (ST_BAN, ST_NGUON), ma_hoa='utf-8')
    gat.ghi_json(os.path.join(hang, 'ghim.json'),
                 {'v': 1, 'syncthing_ban': ST_BAN, 'syncthing_sha256': ST_SHA_EXE, 'ban_viec_sha256': sha_bv, 'phien_ban': tram.PHIEN_BAN}, ma_hoa='utf-8')
    if bam(os.path.join(hang, 'BanViec.exe')) != sha_bv or bam(os.path.join(hang, 'syncthing.exe')) != ST_SHA_EXE:
        raise SystemExit('Hàng của tệp cài chép lệch mã băm: không dựng.')
    ra = os.path.join(app, 'build', TEN_TEP_CAI)
    _xoa(ra)
    env = dict(os.environ, TRAM_CHUNG=os.path.join(REPO, 'app', 'build', 'khong-dat'), PYTHONIOENCODING='utf-8')
    p = subprocess.run([sys.executable, os.path.join(REPO, 'tram', 'dong_goi.py'), '--tep-cai', hang], cwd=REPO, env=env,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if p.returncode != 0 or not os.path.isfile(ra):
        dong = (p.stdout or b'').decode('utf-8', 'replace').splitlines()
        raise SystemExit('\n'.join(['Dựng tệp cài hỏng (mã %s), các dòng cuối của bước dựng:' % p.returncode] + dong[-15:]))
    doc = doc_lai or doc_tep_cai
    try:                                # đọc lại trước khi thay: không đọc được hay lệch thì tệp cài cũ còn nguyên (chiều đóng)
        lech = [t for t, ma in (('BanViec.exe', sha_bv), ('syncthing.exe', ST_SHA_EXE)) if hashlib.sha256(doc(ra, t)).hexdigest() != ma]
        if doc(ra, 'may-chu.txt') != mc:
            lech.append('may-chu.txt')
    except Exception as e:
        lech = ['không đọc lại được (%s: %s)' % (type(e).__name__, e)]
    if lech:
        _xoa(ra)
        raise SystemExit('Tệp cài vừa dựng hỏng: %s. Không thay tệp cài cũ.' % ', '.join(lech))
    dich = os.path.join(app, TEN_TEP_CAI)
    sha = bam(ra)
    tam = gat.ten_tam(dich)
    try:                                # chép dở (ổ đầy), lệch mã hay tệp cài đang bị giữ: tệp cũ còn nguyên, không sót bản tạm
        shutil.copyfile(ra, tam)
        if bam(tam) != sha:
            raise SystemExit('Tệp cài chép tạm lệch mã băm: không thay tệp cài cũ.')
        gat.thay_tam(tam, dich)
    except (OSError, SystemExit):
        _xoa(tam)
        raise
    so = os.path.join(app, 'Cai-Ban-Viec.json')         # sổ chỉ ghi sau khi tệp cài đã thay xong (contracts mục 7)
    # ghi sổ hỏng: ghi an toàn không sót sổ tạm, sổ cũ nguyên; sổ vắng hay lệch thì máy chủ coi tệp cài là lệch và làm lại
    gat.ghi_json(so, {'v': 1, 'ban_viec_sha256': sha_bv, 'phien_ban': tram.PHIEN_BAN, 'sha256': sha, 'co': os.path.getsize(dich), 'luc': time.time()},
                 ma_hoa='utf-8')
    print('tệp cài cho máy mới:', os.path.getsize(dich), 'byte | Syncthing', ST_BAN, '| mã', sha[:12])
    return dich, sha


def chi_tep_cai(kho):
    """--tu-dong --chi-tep-cai (specs/020-b12-mot-tep-cai/contracts/hang-so.md mục 8): làm lại tệp cài từ chính byte Tram.exe đang phát
    hành. Chỉ đọc phiếu và Tram.exe trong Chung; không dựng BanViec.exe, không thử cập nhật, không ghi gì vào Chung. Mã 0, 10, 16."""
    import tram
    d = os.path.join(kho, 'Chung', 'Claude', 'tram')
    ban = os.path.join(REPO, 'app', 'build', 'Tram-chi-tep-cai.exe')    # bản chép của Tram.exe: so mã băm trên chính byte sẽ đóng vào tệp cài
    try:                                # chỉ đọc trong Chung: lỗi ở đây là phiếu hay Tram.exe không dùng được, mã 10
        with open(os.path.join(d, 'phien-ban.json'), encoding='utf-8') as f:
            p = json.load(f)
        ok = isinstance(p, dict) and p.get('phien_ban') == tram.PHIEN_BAN
        if ok:
            with open(os.path.join(d, 'Tram.exe'), 'rb') as f:
                b = f.read()
            ok = hashlib.sha256(b).hexdigest() == p.get('sha256')
    except (OSError, ValueError):
        ok = False
    if not ok:
        print('Phiếu phát hành vắng hay hỏng, khác bản %s trong mã, hay Tram.exe vắng hay khác mã băm phiếu: không làm lại tệp cài.' % tram.PHIEN_BAN)
        return 10
    try:                                # ghi ở máy dựng (ổ đầy, tệp bị giữ): dựng tệp cài hỏng, mã 16
        os.makedirs(os.path.dirname(ban), exist_ok=True)
        gat.ghi_de(ban, b)
        if bam(ban) != p['sha256']:
            raise OSError('bản chép lệch mã băm')
    except OSError as e:
        _xoa(ban)
        print('Chép Tram.exe vào app\\build không được (%s: %s): tệp cài cho máy mới chưa làm lại được: %s' % (type(e).__name__, e, loi_tep_cai()))
        return 16
    try:
        goi_tai_ve(ban)
    except (Exception, SystemExit) as e:
        print('Tệp cài cho máy mới chưa làm lại được (%s: %s): %s' % (type(e).__name__, e, loi_tep_cai()))
        return 16
    finally:
        _xoa(ban)
    print('đã làm lại tệp cài cho máy mới từ Tram.exe bản', tram.PHIEN_BAN)
    return 0


def giu_thu(kho, exe):
    """--tu-dong --giu-thu, sau khi dựng và thử đạt: chép bản vừa dựng vào chỗ giữ kèm phiếu cùng dạng phiếu Chung, so mã băm. Mã 0, 18."""
    import tram
    from thienkhu import so_phat_hanh
    ph = {'sha256': bam(exe), 'size': os.path.getsize(exe), 'luc': time.time(), 'phien_ban': tram.PHIEN_BAN, 'thay_doi': tram.thay_doi_gan()}
    try:
        so_phat_hanh.giu(kho, exe, ph)
    except (OSError, ValueError) as e:
        print('Giữ bản vừa dựng để thử không được (%s): thư mục Chung không đổi.' % type(e).__name__)
        return 18
    print('đã giữ bản', tram.PHIEN_BAN, 'để đưa tới bàn thử', ph['sha256'][:12])
    return 0


def mo_ban_thu(kho):
    """--tu-dong --mo-ban-thu: đặt bản đang thử ở chỗ giữ vào Chung cho mọi bàn. Chỉ ĐỌC sổ lượt thử (doc_luot: bản chính, không .bak,
    không ghi); kiểm đủ năm điều trước khi đụng Chung (sổ đọc được và đang mở, bản trong mã, phiếu chỗ giữ, mã băm chỗ giữ). Mã 0, 15-17, 19.
    Máy chủ tự băm Chung rồi mới ghi sổ lượt thử."""
    import tram
    from thienkhu import so_phat_hanh as sph
    luot, nguon = sph.doc_luot(kho)
    giu = os.path.join(sph.cho_giu(kho), 'Tram.exe')
    ph = sph.doc_giu(kho)
    if nguon != 'chinh' or not luot:
        loi = 'sổ lượt thử không đọc được hay không có lượt thử'
    elif luot['tt'] != 'dang-mo':
        loi = 'lượt thử không ở trạng thái đang mở'
    elif tram.PHIEN_BAN != luot['ban']:
        loi = 'bản trong mã (%s) khác bản đang thử (%d)' % (tram.PHIEN_BAN, luot['ban'])
    elif not ph or ph['phien_ban'] != luot['ban']:
        loi = 'chỗ giữ vắng hay phiếu chỗ giữ khác bản đang thử'
    elif sph.bam_tep(giu) != luot['sha256']:
        loi = 'bản ở chỗ giữ lệch mã băm với sổ lượt thử'
    else:
        loi = ''
    if loi:
        print('Không mở bản đang thử cho mọi bàn: %s. Thư mục Chung không đổi.' % loi)
        return 19
    try:
        phat(giu, kho, [], nguon='mo')
    except ChuaGoPhieu as e:
        print('Chưa đặt được bản đang thử (%s): bản đang phát hành còn nguyên.' % e)
        return 17
    except Exception as e:
        print('Đặt bản đang thử hỏng sau khi gỡ phiếu cũ (%s: %s): phát hành dở.' % (type(e).__name__, e))
        return 15
    try:
        goi_tai_ve(giu)
    except (Exception, SystemExit) as e:
        print('Đã mở cho mọi bàn nhưng tệp cài cho máy mới chưa làm lại được (%s: %s): %s' % (type(e).__name__, e, loi_tep_cai()))
        return 16
    return 0


def main():
    a = argparse.ArgumentParser(description='Phát hành một bản Bàn Việc')
    a.add_argument('--kho', default=r'C:\Kho')
    a.add_argument('--dat-ngay', action='append', default=[], help='tên bàn nhận bản mới vào hộp thư ngay (lặp lại được)')
    a.add_argument('--khong-thu', action='store_true', help='bỏ bước thử cập nhật (chỉ khi biết rõ vì sao)')
    a.add_argument('--tu-dong', action='store_true', help='chỉ máy chủ dùng, khi tự phát hành sau lượt tự cập nhật: không bao giờ bỏ bước thử, '
                   'không đặt vào hộp thư bàn nào, mỗi chỗ dừng một mã thoát riêng (specs/015-tu-phat-hanh/contracts/phat-hanh-tu-dong.md)')
    a.add_argument('--chi-tep-cai', action='store_true', help='chỉ máy chủ dùng, cùng --tu-dong: chỉ làm lại tệp cài cho máy mới từ Tram.exe '
                   'đang phát hành, không đụng thư mục Chung (specs/020-b12-mot-tep-cai/contracts/hang-so.md mục 8)')
    a.add_argument('--giu-thu', action='store_true', help='chỉ máy chủ dùng, cùng --tu-dong: dựng, thử rồi giữ bản mới để đưa tới bàn thử, '
                   'không đụng thư mục Chung')
    a.add_argument('--mo-ban-thu', action='store_true', help='chỉ máy chủ dùng, cùng --tu-dong: đặt bản đang thử vào thư mục Chung cho mọi bàn')
    o = a.parse_args()
    td = o.tu_dong
    if (o.giu_thu or o.mo_ban_thu) and (not td or (o.giu_thu and o.mo_ban_thu) or o.chi_tep_cai or o.dat_ngay or o.khong_thu):
        print('--giu-thu, --mo-ban-thu chỉ đi cùng --tu-dong, không đi cùng nhau, không cùng --chi-tep-cai, --dat-ngay, --khong-thu: không làm gì.')
        return 2
    if o.chi_tep_cai and (not td or o.dat_ngay or o.khong_thu):
        print('--chi-tep-cai chỉ đi cùng --tu-dong, không đi cùng --dat-ngay hay --khong-thu: không làm gì.')
        return 2
    if td and (o.dat_ngay or o.khong_thu):
        print('--tu-dong không đi cùng --dat-ngay hay --khong-thu: không làm gì.')
        return 2
    if os.path.isdir(o.kho):            # --kho sai thì không dựng cây <kho>\_DAU-NAO\.dang-ghi
        try:                            # tạm của mọi lần ghi vào kho: ngoài vùng sao lưu chép, máy chủ dọn
            gat.dat_cho_tam(o.kho, os.path.join(o.kho, '_DAU-NAO', '.dang-ghi'))
        except OSError as e:            # như máy chủ: không đặt được thì tạm nằm cạnh tệp đích, công cụ đi tiếp
            print('Không đặt được chỗ tạm _DAU-NAO\\.dang-ghi (%s): tệp tạm nằm cạnh tệp đích.' % type(e).__name__)
    if o.chi_tep_cai:
        return chi_tep_cai(o.kho)
    import tram
    tra_phieu_cu(o.kho)
    if o.mo_ban_thu:
        return mo_ban_thu(o.kho)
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
    if not os.path.isfile(os.path.join(REPO, 'app', 'may-chu.txt')) and not zip_cu():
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
    if o.giu_thu:
        return giu_thu(o.kho, exe)
    if not td:
        phat(exe, o.kho, o.dat_ngay)
        try:
            goi_tai_ve(exe)
        except (Exception, SystemExit) as e:
            print('Đã phát hành nhưng tệp cài cho máy mới chưa làm lại được (%s: %s): %s' % (type(e).__name__, e, loi_tep_cai()))
            return 1
        return 0
    try:
        phat(exe, o.kho, [], nguon='tu-dong')     # đường tự động không bao giờ đặt vào hộp thư bàn nào
    except ChuaGoPhieu as e:
        print('Chưa đặt được bản mới (%s): bản đang phát hành còn nguyên.' % e)
        return 17
    except Exception as e:
        print('Đặt bản mới hỏng sau khi gỡ phiếu cũ (%s: %s): phát hành dở.' % (type(e).__name__, e))
        return 15
    try:
        goi_tai_ve(exe)
    except (Exception, SystemExit) as e:
        print('Đã phát hành nhưng tệp cài cho máy mới chưa làm lại được (%s: %s): %s' % (type(e).__name__, e, loi_tep_cai()))
        return 16
    return 0


if __name__ == '__main__':
    sys.exit(main())
