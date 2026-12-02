# -*- coding: utf-8 -*-
"""Thử một lần cập nhật Bàn Việc trên Windows thật, trước khi phát hành: python cong-cu/thu_cap_nhat.py [BanViec.exe mới] [--kho <kho>]

Bản đang phát hành (Chung\\Claude\\tram\\Tram.exe) được chép ra thư mục thử TRƯỚC, rồi bản chép đó được băm và so với sổ riêng của máy
chủ (Nhat-ky\\ban-dang-phat.json, chỉ đọc): lệch, sổ vắng hay sổ hỏng thì không chạy gì. Chỉ bản chép đã khớp sổ mới chạy, ở một thư mục tạm, như một máy mà Syncthing ghi thư mục Chung bằng
đường dẫn tương đối nên không thấy thư mục Chung thật; bản mới về hộp thư của nó; gọi cập nhật một lần; bản mới phải chạy lên,
biết người dùng chưa được báo bản này có gì mới, bấm Đã hiểu thì ghi lại và thôi báo.
Chạy ngầm, chỉ nghe 127.0.0.1, không đụng Syncthing của máy này (mã máy chủ là mã giả), dọn sạch thư mục tạm ở cuối.
Mã thoát 0 khi mọi bước đạt.

Gọi thẳng công cụ (không qua phat-hanh.py) thì chạy thêm năm ca đường lui của bản mới (thu_duong_lui): bản mới không lên (ba kiểu
hỏng dựng bằng PyInstaller), nhảy từ bản cũ (--ban-cu <tệp>), thay tệp hết lượt, lượt mồ côi, bản trước lệch mã. Trước khi chạy:
%LOCALAPPDATA%\\BanViec không được có rclone.conf hay drive.json (chỉ xem tên). Trước và sau: mã băm và giờ sửa của phiếu và
Tram.exe đang phát hành trong thư mục Chung thật (chỉ đọc) phải giữ nguyên. Công cụ không gọi tram/dong_goi.py; dựng BanViec.exe
thì đặt TRAM_CHUNG=<repo>\\app\\build\\khong-dat như phat-hanh.py.
  python cong-cu/thu_cap_nhat.py [BanViec.exe mới] [--ban-cu <BanViec.exe cũ>] [--kho C:\\Kho]"""
import argparse
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import time
import urllib.error
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GIA = 'AAAAAAA-BBBBBBB-CCCCCCC-DDDDDDD-EEEEEEE-FFFFFFF-GGGGGGG-HHHHHHH'   # mã máy chủ giả: không thư mục thật nào của máy này được coi là của bản thử
NGAM = 0x08000000 | 0x00000008


def bam(p):
    with open(p, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def ping():
    for cong in (8766, 8767, 8768):
        try:
            return cong, json.loads(urllib.request.urlopen('http://127.0.0.1:%d/api/ping' % cong, timeout=1.5).read().decode('utf-8'))
        except Exception:
            continue
    return None


def cho(dk, giay, buoc=1.0):
    t0 = time.time()
    while time.time() - t0 < giay:
        r = dk()
        if r:
            return r, time.time() - t0
        time.sleep(buoc)
    return None, giay


def _tien_trinh():
    out = subprocess.run(['powershell', '-NoProfile', '-Command', "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-CimInstance Win32_Process -Filter \"Name='BanViec.exe' or Name='BanViec.truoc.exe'\" | ForEach-Object { $_.ProcessId.ToString() + '|' + $_.ExecutablePath }"],
                         capture_output=True, timeout=40).stdout.decode('utf-8', 'replace')
    return [(int(a), b) for a, _, b in (ln.strip().partition('|') for ln in out.splitlines()) if a.isdigit()]


def _diet(g):
    """Chỉ tắt các BanViec.exe (và người canh BanViec.truoc.exe) chạy từ thư mục thử."""
    for pid, p in _tien_trinh():
        if p and os.path.normcase(p).startswith(os.path.normcase(g)):
            subprocess.run(['taskkill', '/F', '/PID', str(pid)], capture_output=True)


_TU_CHOI = {'lech': 'Tram.exe trong Chung lệch mã băm với sổ của máy chủ: không chạy',
            'so-hong': 'sổ riêng của máy chủ hỏng: không chạy (xem docs\\SO-TAY-SU-CO.md, mục Phát hành thử theo bàn)',
            'khong-co-ban': 'không đọc được phiếu bản đang phát hành trong Chung: không chạy'}


def thu(moi, kho=r'C:\Kho'):
    """Trả về (số bước đạt, tổng số bước). In từng bước."""
    sys.path.insert(0, os.path.join(REPO, 'tram'))
    sys.path.insert(0, os.path.join(REPO, 'van-phong'))
    import tram
    from thienkhu import so_phat_hanh
    g = os.path.join(REPO, 'Cho-xoa', 'thu-cap-nhat')
    cu, lam, cu_chung = (os.path.join(g, x) for x in ('cu', 'lam', 'chung-cu'))
    ok, da_chay = [], False

    def ghi(ten, dat, them=''):
        ok.append(bool(dat))
        print(('DAT   ' if dat else 'TRUOT ') + ten + ((' | ' + str(them)) if them != '' else ''), flush=True)

    if ping():
        print('Đang có một Bàn Việc chạy trên máy này (cổng 8766-8768), không thử.')
        return 0, 1
    try:
        shutil.rmtree(g, ignore_errors=True)
        os.makedirs(cu)
        os.makedirs(lam)
        os.makedirs(os.path.join(cu_chung, 'Claude'))
        with open(os.path.join(cu_chung, 'Claude', 'trang-thai.json'), 'w', encoding='utf-8') as f:
            json.dump({'staff': [], 'phong': []}, f)
        with open(os.path.join(cu, 'tram.json'), 'w', encoding='utf-8') as f:
            json.dump({'thu_muc': lam, 'chung': os.path.join(cu_chung, 'Claude'), 'tac_nhan': [{'ten': 'claude-1'}], 'tu_chay': False}, f)
        with open(os.path.join(cu, 'may-chu.txt'), 'w') as f:
            f.write(GIA)
        pb = os.path.join(kho, 'Chung', 'Claude', 'tram')
        ban_chep = os.path.join(cu, 'BanViec.exe')
        shutil.copyfile(os.path.join(pb, 'Tram.exe'), ban_chep)    # chép trước rồi băm bản chép: tệp được chạy đúng là tệp đã so sổ (CHK007)
        kq, _so = so_phat_hanh.kiem_chung(kho, tep=ban_chep, chi_doc=True)
        if kq != 'khop':
            vang = not os.path.lexists(so_phat_hanh.duong_so(kho))
            ghi('chưa có sổ riêng của máy chủ: không chạy (để máy chủ chạy vài phút cho phòng Phát hành thử nhận bản đang có, rồi thử lại)'
                if vang else _TU_CHOI.get(kq, 'Tram.exe trong Chung chưa xác minh được với sổ của máy chủ: không chạy'), False, kq)
            print('KẾT QUẢ: %d/%d đạt' % (sum(ok), len(ok)))
            return sum(ok), len(ok)
        with open(os.path.join(pb, 'phien-ban.json'), encoding='utf-8') as f:
            so_cu = json.load(f)['phien_ban']
        so_moi = tram.PHIEN_BAN
        print('bản đang phát hành', so_cu, '| bản mới', so_moi, bam(moi)[:12], flush=True)
        mt = {k: v for k, v in os.environ.items() if not k.upper().startswith(('_MEI', '_PYI'))}
        mt.update(PYINSTALLER_RESET_ENVIRONMENT='1')
        da_chay = True
        subprocess.Popen([os.path.join(cu, 'BanViec.exe'), '--nen'], cwd=cu, env=mt, creationflags=NGAM, close_fds=True)
        r, t = cho(ping, 90)
        ghi('bản đang phát hành chạy lên', r and r[1].get('phien_ban') == so_cu, r)
        cong = (r or (8766,))[0]

        def tt():
            try:
                return json.loads(urllib.request.urlopen('http://127.0.0.1:%d/api/state' % (ping() or (cong,))[0], timeout=5).read().decode('utf-8'))['tram']
            except Exception:
                return {}

        d = os.path.join(lam, '_hop-thu', 'cap-nhat')
        os.makedirs(d, exist_ok=True)
        shutil.copyfile(moi, os.path.join(d, 'Tram.exe'))
        with open(os.path.join(d, 'phien-ban.json'), 'w', encoding='utf-8') as f:
            json.dump({'sha256': bam(moi), 'size': os.path.getsize(moi), 'luc': time.time(), 'phien_ban': so_moi, 'thay_doi': tram.thay_doi_gan()}, f, ensure_ascii=False)
        r, t = cho(lambda: tt().get('ban_moi'), 150, 2.0)
        ghi('báo có bản mới', r, 'sau %.0fs' % t)
        gi = tt().get('ban_moi_gi') or []
        ghi('màn hình cập nhật kể bản mới có gì', gi and gi == tram.thay_doi_sach(tram.thay_doi_gan(), so_cu), len(gi))

        def goi(duong):
            rq = urllib.request.Request('http://127.0.0.1:%d%s' % ((ping() or (cong,))[0], duong), data=b'{}', headers={'X-Tram': '1', 'Content-Type': 'application/json'})
            try:
                with urllib.request.urlopen(rq, timeout=10) as x:
                    return x.status, json.loads(x.read().decode('utf-8'))
            except urllib.error.HTTPError as e:
                return e.code, e.read().decode('utf-8', 'replace')[:200]

        ghi('một lần gọi cập nhật', goi('/api/cap-nhat') == (200, {'ok': True}))
        r, t = cho(lambda: (lambda p: p if p and p[1].get('phien_ban') == so_moi else None)(ping()), 150)
        ghi('bản mới chạy lên', r, 'sau %.0fs' % t)
        s = tt()
        # người dùng máy này chưa bấm Đã hiểu cho bản mới: bản người đó đã xem phải nhỏ hơn bản mới, và có lời kể cho bản mới
        ghi('bản mới biết người dùng chưa được báo', (s.get('ban_da_xem') or so_moi) < so_moi and str(so_moi) in (s.get('thay_doi') or {}),
            {'ban_da_xem': s.get('ban_da_xem'), 'co_loi_cho_ban_moi': str(so_moi) in (s.get('thay_doi') or {})})
        ghi('bấm Đã hiểu', goi('/api/da-hieu') == (200, {'ok': True}))
        f = os.path.join(cu, 'ban-da-xem.json')
        da = os.path.isfile(f) and json.load(open(f, encoding='utf-8')).get('ban') == so_moi
        ghi('ghi lại và thôi báo', tt().get('ban_da_xem') == so_moi and da)
    finally:
        if da_chay:                     # chưa chạy gì thì không có Bàn Việc thử nào để tắt
            _diet(g)
            time.sleep(3)
            _diet(g)
        shutil.rmtree(g, ignore_errors=True)
        print('dọn xong | thư mục thử còn:', os.path.exists(g), '| cổng 8766 còn:', bool(ping()))
    print('KẾT QUẢ: %d/%d đạt' % (sum(ok), len(ok)))
    return sum(ok), len(ok)


# ---------- B27: năm ca đường lui (FR-029, SC-008). Chỉ chạy khi gọi thẳng công cụ, không chạy trong bước thử của phat-hanh.py ----------
KIEU_HONG = (('thoat-ngay', 'raise SystemExit(3)\n'),
             ('treo', "__import__('time').sleep(10 ** 6)\n"),                         # treo, không mở cổng
             ('nem-loi', "raise RuntimeError('ban thu co y hong luc mo')\n"))          # bản --windowed hiện hộp báo lỗi; người canh vẫn dừng ở giây 120


def _moc(kho):
    """K1: mã băm và giờ sửa của phiếu và Tram.exe đang phát hành trong thư mục Chung thật (chỉ đọc)."""
    pb, ra = os.path.join(kho, 'Chung', 'Claude', 'tram'), {}
    for t in ('phien-ban.json', 'Tram.exe'):
        try:
            ra[t] = (bam(os.path.join(pb, t)), os.path.getmtime(os.path.join(pb, t)))
        except OSError:
            ra[t] = None
    return ra


def _drive_that():
    """C6: %LOCALAPPDATA%\\BanViec của người chạy bài có rclone.conf hay drive.json không. Chỉ xem tên tệp, không mở."""
    d = os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'), 'BanViec')
    return [t for t in ('rclone.conf', 'drive.json') if os.path.exists(os.path.join(d, t))]


def _doc_json(p):
    try:
        with open(p, encoding='utf-8') as f:
            j = json.load(f)
        return j if isinstance(j, dict) else {}
    except (OSError, ValueError):
        return {}


def dung_hong(tam, kieu, dong):
    """U4, C5: bản cố ý hỏng dựng bằng PyInstaller từ một tệp Python một dòng công cụ tự viết; không dùng dong_goi.py, không dùng tệp hệ thống."""
    d = os.path.join(tam, 'hong-' + kieu)
    os.makedirs(d, exist_ok=True)
    py = os.path.join(d, 'hong.py')
    with open(py, 'w', encoding='utf-8') as f:
        f.write(dong)
    r = subprocess.run([sys.executable, '-m', 'PyInstaller', '--onefile', '--windowed', '--name', 'BanViec', '--noconfirm', '--log-level', 'WARN',
                        '--distpath', os.path.join(d, 'dist'), '--workpath', os.path.join(d, 'build'), '--specpath', d, py],
                       cwd=d, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    exe = os.path.join(d, 'dist', 'BanViec.exe')
    if r.returncode or not os.path.isfile(exe):
        print('Dựng bản hỏng %s không được: %s' % (kieu, r.stdout.decode('utf-8', 'replace')[-500:]), flush=True)
        return None
    return exe


def _ban(g, ten, exe):
    """Một bàn thử trong g\\ten: cu (chỗ cài; tu_chay False nên không ghi Startup thật), lam (thư mục làm việc có một tệp người dùng), Chung giả."""
    cu, lam, ch = (os.path.join(g, ten, x) for x in ('cu', 'lam', 'chung'))
    for d in (cu, os.path.join(lam, 'Giay-to'), os.path.join(ch, 'Claude')):
        os.makedirs(d)
    with open(os.path.join(ch, 'Claude', 'trang-thai.json'), 'w', encoding='utf-8') as f:
        json.dump({'staff': [], 'phong': []}, f)
    with open(os.path.join(cu, 'tram.json'), 'w', encoding='utf-8') as f:
        json.dump({'thu_muc': lam, 'chung': os.path.join(ch, 'Claude'), 'tac_nhan': [{'ten': 'claude-1'}], 'tu_chay': False}, f)
    with open(os.path.join(cu, 'may-chu.txt'), 'w') as f:
        f.write(GIA)
    with open(os.path.join(lam, 'Giay-to', 'hop-dong.txt'), 'w', encoding='utf-8') as f:
        f.write('giấy tờ của người dùng\n')
    shutil.copyfile(exe, os.path.join(cu, 'BanViec.exe'))
    return cu, lam


def _mo(exe, *them):
    mt = {k: v for k, v in os.environ.items() if not k.upper().startswith(('_MEI', '_PYI'))}
    mt.update(PYINSTALLER_RESET_ENVIRONMENT='1')
    subprocess.Popen([exe] + list(them), cwd=os.path.dirname(exe), env=mt, creationflags=NGAM, close_fds=True)


def _len(so, giay):
    """Chờ một Bàn Việc số so trả /api/ping; trả True hay None."""
    return cho(lambda: (lambda p: p if p and p[1].get('phien_ban') == so else None)(ping()), giay)[0] and True


def _tt():
    p = ping()
    try:
        return json.loads(urllib.request.urlopen('http://127.0.0.1:%d/api/state' % p[0], timeout=5).read().decode('utf-8'))['tram'] if p else {}
    except Exception:
        return {}


def _bam_cap_nhat(lam, exe, so):
    """Bản exe vào hộp thư bàn thử (phiếu số so, mã băm của chính tệp đó; research R3); chờ bàn thấy bản mới (hỏi /api/state hai giây một lần
    nên bàn không tự cập nhật sau lưng), rồi bấm Cập nhật một lần. Lời đáp giữ tới khi bước dừng và bắt tay người canh xong."""
    d = os.path.join(lam, '_hop-thu', 'cap-nhat')
    os.makedirs(d, exist_ok=True)
    shutil.copyfile(exe, os.path.join(d, 'Tram.exe'))
    with open(os.path.join(d, 'phien-ban.json'), 'w', encoding='utf-8') as f:
        json.dump({'sha256': bam(exe), 'size': os.path.getsize(exe), 'luc': time.time(), 'phien_ban': so, 'thay_doi': []}, f)
    if not cho(lambda: _tt().get('ban_moi'), 150, 2.0)[0]:
        return 'không thấy bản mới'
    rq = urllib.request.Request('http://127.0.0.1:%d/api/cap-nhat' % (ping() or (8766,))[0], data=b'{}', headers={'X-Tram': '1', 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(rq, timeout=180) as x:
            return x.status, json.loads(x.read().decode('utf-8'))
    except Exception as e:
        return type(e).__name__, str(e)[:200]


def _anh(cu, lam):
    """tram.json và thư mục làm việc (trừ _hop-thu, nơi Bàn Việc tự ghi trạng thái): đường dẫn → mã băm."""
    ra = {'tram.json': bam(os.path.join(cu, 'tram.json'))}
    for goc, ds, ts in os.walk(lam):
        ds[:] = [d for d in ds if d != '_hop-thu']
        for t in ts:
            ra[os.path.relpath(os.path.join(goc, t), lam)] = bam(os.path.join(goc, t))
    return ra


def _nhat_ky(cu, chu):
    try:
        with open(os.path.join(cu, 'tram.log'), encoding='utf-8', errors='replace') as f:
            return [ln.strip() for ln in f if chu in ln]
    except OSError:
        return []


def _ghi_luot(cu, so, truoc, moi, bam_truoc=None):
    """Tệp lượt như bản trước để lại khi chết giữa lượt (data-model mục 0): tệp chờ đã chép, chưa đổi tệp."""
    with open(os.path.join(cu, 'luot-thay.json'), 'w', encoding='utf-8') as f:
        json.dump({'v': 1, 'luc': int(time.time()), 'nen': True, 'doi': False, 'moi': {'ban': so + 1, 'bam': bam(moi)},
                   'truoc': {'ban': so, 'bam': bam_truoc or bam(truoc)}}, f)


def _xong_ban(g):
    _diet(g)
    time.sleep(2)
    _diet(g)
    cho(lambda: not ping(), 30)


def _don(g):
    def mo_khoa(f, p, _e):          # tệp chính để chỉ đọc trong ca hết lượt
        os.chmod(p, stat.S_IREAD | stat.S_IWRITE)
        f(p)
    if os.path.exists(g):
        shutil.rmtree(g, onerror=mo_khoa)


def thu_duong_lui(moi, ban_cu=None):
    """Năm ca đường lui của bản mới moi (bản B27 trở đi). Trả (số bước đạt, tổng số bước, các ca bỏ qua)."""
    sys.path.insert(0, os.path.join(REPO, 'tram'))
    import tram
    so, g, ok, bo = tram.PHIEN_BAN, os.path.join(REPO, 'Cho-xoa', 'thu-duong-lui'), [], []

    def ghi(ten, dat, them=''):
        ok.append(bool(dat))
        print(('DAT   ' if dat else 'TRUOT ') + ten + ((' | ' + str(them)) if them != '' else ''), flush=True)

    if ping():
        print('Đang có một Bàn Việc chạy trên máy này (cổng 8766-8768), không thử đường lui.')
        return 0, 1, bo
    try:
        _don(g)
        os.makedirs(g)
        hong = {k: dung_hong(os.path.join(g, 'dung'), k, d) for k, d in KIEU_HONG}
        ghi('dựng ba bản cố ý hỏng', all(hong.values()), {k: bam(v)[:12] for k, v in hong.items() if v})
        if not all(hong.values()):
            return sum(ok), len(ok), bo
        for kieu, _d in KIEU_HONG:          # ca 1: bản mới không lên thì bản B27 trả lời lại trong 3 phút
            cu, lam = _ban(g, 'khong-len-' + kieu, moi)
            _mo(os.path.join(cu, 'BanViec.exe'), '--nen')
            if not _len(so, 90):
                ghi('khong-len %s: bản B27 chạy lên' % kieu, False)
                _xong_ban(g)
                continue
            truoc, bd = _anh(cu, lam), time.time()
            kq = _bam_cap_nhat(lam, hong[kieu], so + 1)
            ghi('khong-len %s: bấm Cập nhật' % kieu, kq == (200, {'ok': True}), kq)
            di = cho(lambda: not ping(), 30)[0]
            lai = di and _len(so, max(1, 180 - (time.time() - bd)))
            ghi('khong-len %s: bản B27 trả /api/ping lại trong 3 phút' % kieu, lai, 'sau %.0f giây từ lúc bấm' % (time.time() - bd))
            ghi('khong-len %s: tram.json và thư mục làm việc trùng byte' % kieu, _anh(cu, lam) == truoc)
            q = cho(lambda: _doc_json(os.path.join(lam, '_hop-thu', 'may-nay.json')).get('quay_ve'), 90, 2.0)[0]
            ghi('khong-len %s: may-nay.json có quay_ve' % kieu, q and q.get('tu') == so + 1 and q.get('ve') == so, q)
            print('       bắt tay người canh (U3):', _nhat_ky(cu, 'người canh báo sống') or '(không thấy)', '| người canh:', _nhat_ky(cu, 'canh:')[-2:], flush=True)
            _xong_ban(g)
        if not ban_cu:                      # ca 2: nhảy từ bản cũ
            bo.append('nhảy từ bản cũ')
            print('BO QUA nhảy từ bản cũ: không có --ban-cu <tệp>', flush=True)
        else:
            cu, lam = _ban(g, 'ban-cu', ban_cu)
            _mo(os.path.join(cu, 'BanViec.exe'), '--nen')
            r = cho(ping, 90)[0]
            so_cu = r[1].get('phien_ban') if r else None
            ghi('ban-cu: bản cũ chạy lên', isinstance(so_cu, int) and so_cu < so, so_cu)
            bd = time.time()
            kq = _bam_cap_nhat(lam, moi, so)
            ghi('ban-cu: bấm Cập nhật', kq == (200, {'ok': True}), kq)
            ghi('ban-cu: nhảy từ bản %s lên bản B27' % so_cu, _len(so, 180), 'sau %.0f giây' % (time.time() - bd))
            ghi('ban-cu: bản B27 ghi dấu đã lên', cho(lambda: _doc_json(os.path.join(cu, 'da-len.json')).get('ban') == so, 30)[0])
            _xong_ban(g)
        cu, lam = _ban(g, 'het-luot', moi)  # ca 3: thay tệp hết lượt (tệp chính chỉ đọc)
        exe, h = os.path.join(cu, 'BanViec.exe'), hong['thoat-ngay']
        _mo(exe, '--nen')
        if _len(so, 90):
            os.chmod(exe, stat.S_IREAD)
            try:
                bd = time.time()
                kq = _bam_cap_nhat(lam, h, so + 1)
                ghi('het-luot: bấm Cập nhật', kq == (200, {'ok': True}), kq)
                di = cho(lambda: not ping(), 30)[0]
                ghi('het-luot: bản B27 chạy lại', di and _len(so, 240), 'sau %.0f giây' % (time.time() - bd))
                hl = _doc_json(os.path.join(cu, 'so-ban.json')).get('het_luot') or []
                ghi('het-luot: sổ bản ghi hết lượt, tệp chính vẫn là bản B27', bam(h) in [x.get('bam') for x in hl] and bam(exe) == bam(moi), hl)
            finally:
                os.chmod(exe, stat.S_IREAD | stat.S_IWRITE)
        else:
            ghi('het-luot: bản B27 chạy lên', False)
        _xong_ban(g)
        for ten, sai in (('mo-coi', None), ('lech-ma', '0' * 64)):   # ca 4, 5: lượt mồ côi; bản trước lệch mã lúc quay về
            cu, lam = _ban(g, ten, moi)
            exe, truoc = os.path.join(cu, 'BanViec.exe'), os.path.join(cu, 'BanViec.truoc.exe')
            shutil.copyfile(moi, truoc)
            shutil.copyfile(h, os.path.join(cu, 'BanViec.moi.exe'))
            _ghi_luot(cu, so, moi, h, sai)
            bd = time.time()
            _mo(truoc, '--canh', '--nen')       # như lối tự chạy gọi khi còn tệp lượt
            if not sai:
                lai = _len(so, 180)
                hg = _doc_json(os.path.join(cu, 'so-ban.json')).get('hong') or []
                ghi('mo-coi: người canh tự chạy, bản mới không lên thì quay về bản B27', lai and bam(exe) == bam(moi) and bam(h) in [x.get('bam') for x in hg],
                    'sau %.0f giây' % (time.time() - bd))
            else:
                kl = cho(lambda: os.path.exists(os.path.join(cu, 'luot-khong-lui.json')), 120)[0]
                ghi('lech-ma: bản trước lệch mã thì không quay về, không dừng bản mới', kl and bam(exe) == bam(h) and bam(truoc) == bam(moi),
                    'sau %.0f giây' % (time.time() - bd))
                ghi('lech-ma: tram.log ghi lý do', _nhat_ky(cu, 'lệch mã'))
            _xong_ban(g)
    finally:
        _xong_ban(g)
        _don(g)
        print('dọn xong | thư mục thử đường lui còn:', os.path.exists(g), '| cổng 8766 còn:', bool(ping()))
    print('KẾT QUẢ ĐƯỜNG LUI: %d/%d đạt%s' % (sum(ok), len(ok), (', bỏ qua: ' + ', '.join(bo)) if bo else ''))
    return sum(ok), len(ok), bo


def main(argv=None):
    ap = argparse.ArgumentParser(description='Thử cập nhật Bàn Việc và đường lui của bản mới.')
    ap.add_argument('moi', nargs='?', default=os.path.join(REPO, 'app', 'build', 'BanViec.exe'), help='BanViec.exe mới')
    ap.add_argument('--ban-cu', default=None, help='BanViec.exe một bản cũ hơn, cho ca nhảy từ bản cũ')
    ap.add_argument('--kho', default=r'C:\Kho', help='kho có Chung\\Claude\\tram và _DAU-NAO\\Nhat-ky (mặc định C:\\Kho); chỉ đọc')
    o = ap.parse_args(argv)
    co = _drive_that()
    if co:
        print('Không chạy: %%LOCALAPPDATA%%\\BanViec của người chạy bài có %s. Báo điều phối.' % ', '.join(co))
        return 2
    moc = _moc(o.kho)
    print('K1 trước:', {k: (v[0][:12], v[1]) if v else None for k, v in moc.items()}, flush=True)
    dat, tong = thu(o.moi, o.kho)
    if dat == tong:
        d2, t2, _bo = thu_duong_lui(o.moi, o.ban_cu)
    else:                               # lượt thường chưa đạt (kể cả sổ riêng vắng, lệch: B26 không chạy gì): không thử đường lui
        d2, t2 = 0, 0
        print('BO QUA đường lui: thử cập nhật thường chưa đạt', flush=True)
    sau = _moc(o.kho)
    print('K1 sau:', {k: (v[0][:12], v[1]) if v else None for k, v in sau.items()}, flush=True)
    k1 = sau == moc
    print(('DAT   ' if k1 else 'TRUOT ') + 'K1: phiếu và Tram.exe trong thư mục Chung thật không đổi', flush=True)
    return 0 if dat == tong and d2 == t2 and k1 else 1


if __name__ == '__main__':
    sys.exit(main())
