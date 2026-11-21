# -*- coding: utf-8 -*-
"""Khoá mã hoá của bản sao lưu Google Drive: tạo trên máy host, và kiểm (hay khôi phục) từ bất kỳ máy nào chỉ với khoá đã cất.

    python cong-cu\\khoa-sao-luu.py tao
        Trên máy host, SAU khi đã nối Google Drive ở toà Cloud. Người điều hành tự chạy trong cửa sổ cmd thường
        (không chạy trong ứng dụng Claude, không nhờ ai chạy hộ). Máy sinh một khoá ngẫu nhiên, hiện ra một lần để chép ra giấy và vào
        trình quản lý mật khẩu, bắt gõ lại để chắc đã chép đúng, rồi tạo remote mã hoá saoluu-ma (loại crypt, bọc saoluu:BaoLong-MaHoa)
        trong cấu hình rclone của máy chủ. Khoá không được ghi vào tệp nào khác, không vào nhật ký nào. Drive đã có bản sao lưu mã hoá
        thì không tạo (máy dựng lại dùng nhap): khoá mới viết vào cùng thư mục sẽ lẫn với bản của khoá cũ.

    python cong-cu\\khoa-sao-luu.py nhap
        Trên máy host DỰNG LẠI (máy cũ hỏng), sau khi đã nối lại Google Drive ở toà Cloud bằng đúng tài khoản sao lưu: gõ khoá đã cất,
        máy thử giải mã bản sao lưu đang có trên Drive, mở được thì mới tạo lại remote mã hoá saoluu-ma với đúng khoá đó. Không sinh khoá mới.

    python cong-cu\\khoa-sao-luu.py kiem --ung-dung D:\\google-oauth.json [--khoi-phuc D:\\KhoiPhuc]
        Trên bất kỳ máy nào có Python và rclone (máy host mới, máy khác). Không dùng cấu hình rclone sẵn có của máy: tạo một cấu hình tạm,
        đăng nhập Google bằng tài khoản sao lưu (ứng dụng Google của công ty: tệp google-oauth.json đã cất riêng), hỏi khoá (gõ từ giấy),
        giải mã tệp kiểm tra và so SHA-256 với mã băm đi cùng nó. --khoi-phuc: chép toàn bộ bản mới nhất về một thư mục trống ngoài kho
        (không trong thư mục Syncthing nào) rồi so từng tệp với bản trên Drive. Xong thì xoá cấu hình tạm (lần đăng nhập của lần kiểm này).

Khoá: 32 ký tự lấy ngẫu nhiên (160 bit) trong bảng chữ không dễ nhầm (không có I, L, O, U), chia nhóm 4 bằng dấu gạch. Gõ lại thì chữ thường,
thiếu gạch, gõ O thay 0 hay I, L thay 1 đều được. Mật khẩu của remote crypt là đúng chuỗi in ra (chữ hoa, có gạch); không dùng muối riêng
(password2), để chỉ một chuỗi là đủ khôi phục. Tên tệp và tên thư mục cũng được mã hoá.

Cờ cho kiểm thử và diễn tập (không dùng khi làm thật): --config <tệp> (tao: cấu hình rclone khác), --goc <thư mục> (kiem: một thư mục
thay cho Google Drive), --khoa-stdin (đọc khoá từ một dòng đầu vào thay vì gõ ẩn).
"""
import argparse
import getpass
import glob
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import time

CHU = '0123456789ABCDEFGHJKMNPQRSTVWXYZ'       # base32 Crockford: không có I, L, O, U
DAI = 32
THU_MUC_MA = 'BaoLong-MaHoa'
MAU = '_DAU-NAO/Nhat-ky/kiem-sao-luu.txt'
MAU_BAM = '_DAU-NAO/Nhat-ky/kiem-sao-luu.sha256'
NOWIN = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


def noi(*a):
    print(*a, flush=True)


def sinh_khoa():
    k = ''.join(secrets.choice(CHU) for _ in range(DAI))
    return '-'.join(k[i:i + 4] for i in range(0, DAI, 4))


def chuan_khoa(s):
    """Chuỗi gõ vào thành khoá chuẩn (chữ hoa, nhóm 4, có gạch), hoặc None nếu không phải một khoá hợp lệ."""
    s = re.sub(r'[\s\-_.]', '', str(s or '')).upper().translate(str.maketrans('OIL', '011'))
    if len(s) != DAI or any(c not in CHU for c in s):
        return None
    return '-'.join(s[i:i + 4] for i in range(0, DAI, 4))


def tim_rclone():
    la = os.environ.get('LOCALAPPDATA', '')
    for p in (r'C:\rclone\rclone.exe', os.path.join(la, 'Microsoft', 'WinGet', 'Links', 'rclone.exe')):
        if os.path.exists(p):
            return p
    g = glob.glob(os.path.join(la, 'Microsoft', 'WinGet', 'Packages', 'Rclone.Rclone*', '*', 'rclone.exe')) if la else []
    return g[0] if g else shutil.which('rclone')


def cau_hinh_mac_dinh():
    return os.path.join(os.environ.get('APPDATA', os.path.expanduser('~')), 'rclone', 'rclone.conf')


def cung_tep(a, b):
    try:
        return os.path.exists(a) and os.path.exists(b) and os.path.samefile(a, b)
    except OSError:
        return False


def ao_hoa(conf):
    """Tệp cấu hình nhìn từ tiến trình này có phải là bản trong vùng ảo hoá của một ứng dụng đóng gói không (chạy từ trong ứng dụng Claude)."""
    la = os.environ.get('LOCALAPPDATA', '')
    return bool(la) and any(cung_tep(conf, p) for p in glob.glob(os.path.join(la, 'Packages', '*', 'LocalCache', 'Roaming', 'rclone', 'rclone.conf')))


def chay(rc, lenh, env, nhap=None, ra=False, timeout=600):
    p = subprocess.run([rc] + lenh, input=nhap, stdout=subprocess.PIPE if ra else subprocess.DEVNULL, stderr=subprocess.PIPE,
                       env=env, timeout=timeout, creationflags=NOWIN)
    return p.returncode, (p.stdout or b'').decode('utf-8', 'replace'), (p.stderr or b'').decode('utf-8', 'replace')


def che(rc, khoa, env):
    """Khoá thành dạng rclone cất trong cấu hình (rclone obscure, đọc khoá từ đầu vào: khoá không nằm trên dòng lệnh)."""
    ma, ra, loi = chay(rc, ['obscure', '-'], env, nhap=khoa.encode('utf-8'), ra=True, timeout=60)
    if ma != 0 or not ra.strip():
        raise SystemExit('rclone không che được khoá: ' + loi.strip()[-200:])
    return ra.strip()


def ds_remote(rc, env):
    ma, ra, _ = chay(rc, ['listremotes', '--long'], env, ra=True, timeout=60)
    ds = {}
    for dong in ra.splitlines():
        ten, co, loai = dong.partition(':')
        if co and ten.strip():
            ds[ten.strip()] = loai.strip()
    return ds


def hoi_khoa(a, loi_moi):
    if a.khoa_stdin:
        return sys.stdin.readline().strip()
    return getpass.getpass(loi_moi)


def bam(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for k in iter(lambda: f.read(1 << 20), b''):
            h.update(k)
    return h.hexdigest()


# ---------------------------------------------------------------- tạo
def chuan_bi(a, rc, viec):
    """Điều kiện chung của tao và nhap: cửa sổ do người điều hành tự mở, không trong vùng ảo hoá, đã nối Drive, chưa có remote mã hoá."""
    conf = os.path.abspath(a.config) if a.config else cau_hinh_mac_dinh()
    that = not a.config or cung_tep(conf, cau_hinh_mac_dinh())
    if that and not (sys.stdin.isatty() and sys.stdout.isatty()):
        raise SystemExit('Lệnh %s chỉ chạy trong một cửa sổ cmd do người điều hành tự mở, để khoá chỉ hiện trên màn hình đó. '
                         'Không chạy qua trợ lý, kịch bản hay đường ống.' % viec)
    if ao_hoa(conf):
        raise SystemExit('Cửa sổ này đang chạy bên trong một ứng dụng đóng gói (như ứng dụng Claude): cấu hình sẽ bị cất lạc chỗ, máy chủ không thấy. '
                         'Mở cmd bằng Win+R, gõ cmd, rồi chạy lại.')
    env = dict(os.environ, RCLONE_CONFIG=conf)
    ds = ds_remote(rc, env)
    if ds.get(a.remote) != 'drive' and (that or a.remote not in ds):        # làm thật: phải là Google Drive; kiểm thử (--config riêng) chỉ cần có
        raise SystemExit('Chưa có remote Google Drive "%s" trong cấu hình rclone (%s). Nối Google Drive ở toà Cloud trước, rồi chạy lại.' % (a.remote, conf))
    if a.remote_ma in ds:
        raise SystemExit('Đã có remote "%s" (%s). Không tạo khoá mới đè lên: các bản đã chép chỉ mở được bằng khoá cũ. '
                         'Xem docs\\HUONG-DAN-SAO-LUU.md, mục Đổi khoá.' % (a.remote_ma, ds[a.remote_ma]))
    return env


def tao_remote(a, rc, env, khoa):
    ma, _, loi = chay(rc, ['config', 'create', a.remote_ma, 'crypt', 'remote=%s:%s' % (a.remote, THU_MUC_MA), 'password=' + che(rc, khoa, env),
                           'filename_encryption=standard', 'directory_name_encryption=true', '--no-obscure', '--non-interactive'], env, timeout=60)
    if ma != 0 or ds_remote(rc, env).get(a.remote_ma) != 'crypt':
        raise SystemExit('rclone không tạo được remote mã hoá: ' + loi.strip()[-300:])


def da_co_ban_ma(a, rc, env):
    """Thư mục mã hoá trên Drive đã có gì chưa. Có rồi mà tạo khoá mới thì bản mới và bản cũ (khoá cũ) lẫn trong một thư mục."""
    ma, ra, loi = chay(rc, ['lsf', '%s:%s' % (a.remote, THU_MUC_MA), '--max-depth', '1'], env, ra=True, timeout=300)
    if ma == 0:
        return bool(ra.strip())
    if ma == 3 or 'directory not found' in loi.lower():           # chưa có thư mục: Drive chưa có bản nào
        return False
    raise SystemExit('KHÔNG tạo gì: chưa xem được thư mục %s:%s trên Drive. rclone báo: %s'
                     % (a.remote, THU_MUC_MA, (loi.strip().splitlines() or [''])[-1][:200]))


def tao(a, rc):
    env = chuan_bi(a, rc, 'tao')
    if da_co_ban_ma(a, rc, env):
        raise SystemExit('KHÔNG tạo gì: Drive đã có bản sao lưu mã hoá trong %s:%s, mở được bằng khoá cũ. Máy host dựng lại thì chạy '
                         '"python cong-cu\\khoa-sao-luu.py nhap" và gõ khoá đã cất. Muốn đổi khoá: docs\\HUONG-DAN-SAO-LUU.md, mục Đổi khoá.'
                         % (a.remote, THU_MUC_MA))
    khoa = sinh_khoa()
    noi()
    noi('=' * 72)
    noi('KHOÁ MÃ HOÁ BẢN SAO LƯU GOOGLE DRIVE - Công Ty Bảo Long Scrap')
    noi()
    noi('    ' + khoa)
    noi()
    noi('Chép ra giấy (cất két) VÀ vào trình quản lý mật khẩu. Không chụp ảnh, không gửi qua chat hay email.')
    noi('Mất khoá là mất mọi bản sao lưu trên Drive: không ai, kể cả Google, mở lại được.')
    noi('Ghi kèm: remote %s, thư mục %s:%s, tài khoản Google sao lưu, ngày %s.' % (a.remote_ma, a.remote, THU_MUC_MA, time.strftime('%d/%m/%Y')))
    noi('=' * 72)
    for lan in range(3):
        go = chuan_khoa(hoi_khoa(a, 'Gõ lại khoá vừa chép (không hiện trên màn hình), rồi Enter: '))
        if go == khoa:
            break
        noi('Chưa khớp. Đọc lại tờ giấy, gõ lại (%d lần nữa).' % (2 - lan))
    else:
        raise SystemExit('Gõ lại ba lần chưa khớp: KHÔNG tạo gì. Chạy lại lệnh tao để lấy khoá mới.')
    tao_remote(a, rc, env, khoa)
    noi()
    noi('Đã tạo remote mã hoá "%s" bọc %s:%s.' % (a.remote_ma, a.remote, THU_MUC_MA))
    noi('Việc tiếp theo: trên trang điều hành, toà Cloud, bấm Sao lưu ngay; xong thì Thử khôi phục.')
    noi('Rồi kiểm khoá đã cất từ một máy khác: python cong-cu\\khoa-sao-luu.py kiem --ung-dung <tệp google-oauth.json đã cất>')
    if not a.khoa_stdin and sys.stdin.isatty():
        input('Bấm Enter để xoá màn hình (khoá sẽ biến khỏi cửa sổ này)...')
        os.system('cls' if os.name == 'nt' else 'clear')
    return 0


def nhap(a, rc):
    env = chuan_bi(a, rc, 'nhap')
    khoa = chuan_khoa(hoi_khoa(a, 'Gõ khoá sao lưu đã cất (không hiện trên màn hình): '))
    if not khoa:
        raise SystemExit('Khoá gõ vào không đúng dạng: 32 ký tự, nhóm 4. Đọc lại tờ giấy.')
    thu = dict(env, RCLONE_CONFIG_THUKHOA_TYPE='crypt', RCLONE_CONFIG_THUKHOA_REMOTE='%s:%s' % (a.remote, THU_MUC_MA),
               RCLONE_CONFIG_THUKHOA_PASSWORD=che(rc, khoa, env), RCLONE_CONFIG_THUKHOA_FILENAME_ENCRYPTION='standard',
               RCLONE_CONFIG_THUKHOA_DIRECTORY_NAME_ENCRYPTION='true')
    ma, ra, loi = chay(rc, ['lsf', 'thukhoa:', '--max-depth', '1', '--dirs-only'], thu, ra=True, timeout=300)
    if ma != 0 or 'Kho/' not in ra.split():
        raise SystemExit('KHÔNG tạo gì: khoá này không mở được bản sao lưu trên Drive (khoá sai, nhầm tài khoản Google, hay Drive chưa có bản nào). '
                         'rclone báo: ' + (loi.strip().splitlines() or [''])[-1][:200])
    tao_remote(a, rc, env, khoa)
    noi('ĐẠT: khoá mở được bản sao lưu đang có; đã tạo lại remote mã hoá "%s" bọc %s:%s.' % (a.remote_ma, a.remote, THU_MUC_MA))
    noi('Việc tiếp theo: toà Cloud, bấm Thử khôi phục; đạt thì Bật sao lưu tự động.')
    return 0


# ---------------------------------------------------------------- kiểm và khôi phục
def trong_kho(dich):
    """Thư mục đích (hay một thư mục cha của nó) là thư mục Syncthing hay một kho đang chạy (có _DAU-NAO) thì trả về mô tả, không thì ''."""
    d = os.path.abspath(dich)
    while True:
        if os.path.isdir(os.path.join(d, '.stfolder')):
            return 'thư mục đồng bộ Syncthing ' + d
        if os.path.isdir(os.path.join(d, '_DAU-NAO')) and os.path.normcase(d) != os.path.normcase(os.path.abspath(dich)):
            return 'kho ' + d
        cha = os.path.dirname(d)
        if cha == d:
            return ''
        d = cha


def doc_ung_dung(p):
    try:
        with open(p, encoding='utf-8-sig') as f:
            j = json.load(f)
        j = j['installed']
        ma, bi = j['client_id'], j['client_secret']
    except (OSError, ValueError, KeyError, TypeError):
        raise SystemExit('Không đọc được %s: cần tệp JSON của ứng dụng Google loại Desktop app (khoá "installed").' % p)
    if not re.fullmatch(r'[0-9A-Za-z\-]{1,120}\.apps\.googleusercontent\.com', str(ma)) or not re.fullmatch(r'[0-9A-Za-z_\-]{8,120}', str(bi)):
        raise SystemExit('Tệp %s thiếu client_id hay client_secret đúng dạng.' % p)
    return ma, bi


def kiem(a, rc):
    dich = os.path.abspath(a.khoi_phuc) if a.khoi_phuc else None
    if dich and os.path.exists(dich) and os.listdir(dich):
        raise SystemExit('Thư mục %s không trống: khôi phục chỉ ra thư mục trống, không bao giờ ghi đè.' % dich)
    if dich and trong_kho(dich):
        raise SystemExit('Thư mục %s nằm trong %s. Khôi phục ra một thư mục ngoài kho (ví dụ D:\\KhoiPhuc): chép vào thư mục đồng bộ thì '
                         'Syncthing đưa toàn bộ bản sao lưu về máy nhân viên, chép vào kho thì sổ tài liệu nhận cả.' % (dich, trong_kho(dich)))
    tam = tempfile.mkdtemp(prefix='kiem-khoa-')
    try:
        conf = os.path.join(tam, 'rclone.conf')
        env = dict(os.environ, RCLONE_CONFIG=conf)
        if a.goc:
            goc = os.path.abspath(os.path.join(a.goc, THU_MUC_MA))
        else:
            if not a.ung_dung:
                raise SystemExit('Cần --ung-dung <tệp google-oauth.json>: bản sao lưu chỉ thấy được qua đúng ứng dụng Google của công ty.')
            cid, cbi = doc_ung_dung(a.ung_dung)
            noi('Trình duyệt sẽ mở trang đăng nhập của Google: chọn TÀI KHOẢN SAO LƯU, bấm cho phép.')
            p = subprocess.run([rc, 'config', 'create', 'tam', 'drive', 'scope=drive.file', 'client_id=' + cid, 'client_secret=' + cbi], env=env)
            if p.returncode != 0:
                raise SystemExit('Không đăng nhập được Google Drive.')
            goc = 'tam:' + THU_MUC_MA
        khoa = chuan_khoa(hoi_khoa(a, 'Gõ khoá sao lưu (từ tờ giấy hay trình quản lý mật khẩu; không hiện trên màn hình): '))
        if not khoa:
            raise SystemExit('Khoá gõ vào không đúng dạng: 32 ký tự, nhóm 4. Đọc lại tờ giấy.')
        env.update(RCLONE_CONFIG_KHOIPHUC_TYPE='crypt', RCLONE_CONFIG_KHOIPHUC_REMOTE=goc, RCLONE_CONFIG_KHOIPHUC_PASSWORD=che(rc, khoa, env),
                   RCLONE_CONFIG_KHOIPHUC_FILENAME_ENCRYPTION='standard', RCLONE_CONFIG_KHOIPHUC_DIRECTORY_NAME_ENCRYPTION='true')
        ma, ra, loi = chay(rc, ['lsf', 'khoiphuc:', '--max-depth', '1', '--dirs-only'], env, ra=True, timeout=300)
        if ma != 0 or 'Kho/' not in ra.split():
            noi('KHÔNG ĐẠT: không giải mã được bản sao lưu. Hoặc khoá sai (gõ nhầm, nhầm tờ), hoặc đăng nhập nhầm tài khoản Google,')
            noi('hoặc chưa có lượt sao lưu nào. rclone báo: ' + (loi.strip().splitlines() or [''])[-1][:200])
            return 2
        thu = os.path.join(tam, 'tep')
        os.makedirs(thu)
        ve = {}
        for rel in (MAU, MAU_BAM):
            p = os.path.join(thu, rel.rsplit('/', 1)[-1])
            ma, _, loi = chay(rc, ['copyto', 'khoiphuc:Kho/' + rel, p], env, timeout=300)
            ve[rel] = p if ma == 0 and os.path.isfile(p) else None
        if not all(ve.values()):
            noi('KHÔNG ĐẠT: giải mã được tên thư mục nhưng không tải được tệp kiểm tra. rclone báo: ' + loi.strip()[-200:])
            return 2
        h = bam(ve[MAU])
        mong = open(ve[MAU_BAM], encoding='utf-8').read().split()[0].lower()
        noi('Tệp kiểm tra: ' + open(ve[MAU], encoding='utf-8').read().strip())
        noi('SHA-256 giải mã ra : ' + h)
        noi('SHA-256 lúc sao lưu: ' + mong)
        if h != mong:
            noi('KHÔNG ĐẠT: tệp kiểm tra giải mã ra khác lúc sao lưu.')
            return 3
        noi('ĐẠT: khoá đúng, giải mã được, mã băm SHA-256 khớp.')
        if a.khoi_phuc:
            noi('Đang chép toàn bộ bản mới nhất về %s ...' % dich)
            ma, _, loi = chay(rc, ['copy', 'khoiphuc:Kho', dich], env, timeout=6 * 3600)
            if ma != 0:
                noi('KHÔNG ĐẠT: chép về có lỗi. rclone báo: ' + loi.strip()[-300:])
                return 4
            ma, ra, loi = chay(rc, ['check', 'khoiphuc:Kho', dich, '--download', '--one-way'], env, ra=True, timeout=6 * 3600)
            khop = re.findall(r'(\d+) matching files', loi)
            lech = re.findall(r'(\d+) differences found', loi)
            noi('So từng tệp với bản trên Drive: %s tệp khớp, %s tệp lệch.' % (khop[-1] if khop else 0, lech[-1] if lech else 0))
            if ma != 0:
                noi('KHÔNG ĐẠT: có tệp khôi phục về khác bản trên Drive.')
                return 5
            noi('ĐẠT: đã khôi phục về %s. Chép từ đây vào kho theo docs\\PHUC-HOI-HOST.md; không chép đè lên kho đang chạy.' % dich)
        return 0
    finally:
        shutil.rmtree(tam, ignore_errors=True)       # cấu hình tạm và tệp kiểm tra: thư mục do chính lệnh này tạo


def main(argv=None):
    for dong in (sys.stdout, sys.stderr):           # chạy qua đường ống (kiểm thử): in UTF-8, kể cả lời báo lỗi
        if not dong.isatty():
            dong.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description='Khoá mã hoá bản sao lưu Google Drive (xem đầu tệp).')
    ap.add_argument('viec', choices=('tao', 'nhap', 'kiem'))
    ap.add_argument('--remote', default='saoluu')
    ap.add_argument('--remote-ma', default='saoluu-ma')
    ap.add_argument('--ung-dung', help='tệp google-oauth.json của ứng dụng Google công ty (kiem)')
    ap.add_argument('--khoi-phuc', help='thư mục trống để chép toàn bộ bản mới nhất về (kiem)')
    ap.add_argument('--config', help=argparse.SUPPRESS)
    ap.add_argument('--goc', help=argparse.SUPPRESS)
    ap.add_argument('--khoa-stdin', action='store_true', help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    rc = tim_rclone()
    if not rc:
        raise SystemExit('Chưa có rclone: cài bằng winget install Rclone.Rclone rồi mở cửa sổ cmd mới.')
    return {'tao': tao, 'nhap': nhap, 'kiem': kiem}[a.viec](a, rc)


if __name__ == '__main__':
    sys.exit(main())
