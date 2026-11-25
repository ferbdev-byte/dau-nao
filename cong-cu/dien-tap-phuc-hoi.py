# -*- coding: utf-8 -*-
"""Diễn tập mất toàn bộ máy host, trên dữ liệu mẫu, trong một thư mục riêng: không đụng kho thật, máy chủ đang chạy, Syncthing đang chạy,
cấu hình rclone của máy hay Google.

    python cong-cu\\dien-tap-phuc-hoi.py [--thu-muc D:\\DienTap] [--nguon <repo git>] [--nhanh main] [--bo-phat-hanh] [--bo-syncthing]

Máy cũ: kho mẫu có đủ các loại tệp như máy host thật; máy chủ thật (mã của nhánh đã chọn) chạy ở một cổng riêng để đặt mật khẩu trang và cấp
tài khoản Bàn Việc; một bàn đặt mật khẩu riêng như trên máy nhân viên; người điều hành tự xếp một tài liệu; khoá tạo bằng khoa-sao-luu.py tao;
phòng Sao Lưu thật chép lên "Google Drive" (một thư mục, mã hoá) và "ổ ngoài" (một thư mục), thử khôi phục, chép lượt hai sau khi sửa một tệp.
Rồi máy cũ mất hết. Chỉ còn: Drive, ổ ngoài, "trình quản lý mật khẩu" (khoá, google-oauth.json, trang.khoa) và mã trên git.
Máy mới làm đúng các bước của docs/PHUC-HOI-HOST.md và kiểm: dữ liệu (SHA-256 từng tệp), máy chủ chạy, đăng nhập trang, các bàn và hộp thư,
sổ tài liệu (kể cả việc người điều hành tự xếp), nối lại khoá cũ (tao bị chặn, nhap đạt), thử khôi phục, chép tiếp vào đúng thư mục cũ,
bản cũ trước sự cố vẫn mở được, dựng lại Bàn Việc và rclone cho các bàn (phat-hanh.py, chỉ trên Windows có PyInstaller); dựng từ ổ ngoài
thì Bàn Việc đăng nhập bằng mật khẩu cũ. Có syncthing thì thêm hai Syncthing riêng (máy chủ, máy nhân viên) để so hai thứ tự dựng lại.
In ĐẠT/KHÔNG ĐẠT từng bước, ghi ket-qua.json vào thư mục diễn tập. Mã thoát 0 khi mọi bước đạt."""
import argparse
import glob
import hashlib
import http.cookies
import json
import os
import re
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

DAY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # repo chứa tệp này (nguồn mặc định khi không có --nguon)
MK_TRANG = 'Dien-tap-trang-2026'          # mật khẩu mẫu: chỉ có trong diễn tập
MK_AN = 'Dien-tap-ban-An-2026'
GIA_ST = 'AAAAAAA-BBBBBBB-CCCCCCC-DDDDDDD-EEEEEEE-FFFFFFF-GGGGGGG-HHHHHHH'
DAU = 'MAU-DIEN-TAP-'                     # mọi tệp mẫu chứa chuỗi này: bản trên Drive không được chứa nó
KQ = []


def buoc(ten, dat, chi_tiet=''):
    KQ.append({'buoc': ten, 'dat': bool(dat), 'chi_tiet': chi_tiet})
    print(('ĐẠT       ' if dat else 'KHÔNG ĐẠT ') + ten + (('  | ' + str(chi_tiet)[:400]) if chi_tiet != '' else ''), flush=True)
    return bool(dat)


def bam(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for k in iter(lambda: f.read(1 << 20), b''):
            h.update(k)
    return h.hexdigest()


def ds_tep(goc, bo=('.stfolder',)):
    ra = {}
    for r, ds, fs in os.walk(goc):
        ds[:] = [d for d in ds if d not in bo]
        for f in fs:
            p = os.path.join(r, f)
            ra[os.path.relpath(p, goc).replace(os.sep, '/')] = bam(p)
    return ra


def viet(p, chu, luc=None):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(chu)
    if luc:
        os.utime(p, (luc, luc))


def xoa_cay(p):
    """Xoá một cây thư mục do diễn tập tạo, kể cả tệp chỉ đọc (gói của git trên Windows)."""
    def sua(fn, duong, _loi):
        os.chmod(duong, stat.S_IWRITE)
        fn(duong)
    if sys.version_info >= (3, 12):
        shutil.rmtree(p, onexc=sua)
    else:
        shutil.rmtree(p, onerror=sua)


def cong_trong():
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    c = s.getsockname()[1]
    s.close()
    return c


def tim_rclone():
    la = os.environ.get('LOCALAPPDATA', '')
    g = glob.glob(os.path.join(la, 'Microsoft', 'WinGet', 'Packages', 'Rclone.Rclone*', '*', 'rclone.exe')) if la else []
    return next((p for p in [r'C:\rclone\rclone.exe'] + g if os.path.exists(p)), None) or shutil.which('rclone')


def tim_syncthing():
    la = os.environ.get('LOCALAPPDATA', '')
    p = os.path.join(la, 'Programs', 'Syncthing', 'syncthing.exe') if la else ''
    return p if p and os.path.exists(p) else shutil.which('syncthing')


def trong_kho(d):
    d = os.path.abspath(d)
    while True:
        if os.path.isdir(os.path.join(d, '.stfolder')) or os.path.isdir(os.path.join(d, '_DAU-NAO')):
            return d
        cha = os.path.dirname(d)
        if cha == d:
            return ''
        d = cha


# ---------------------------------------------------------------- một máy (cũ hay mới): thư mục, biến môi trường
class May:
    def __init__(self, goc, rc):
        self.goc = goc
        self.kho = os.path.join(goc, 'Kho')
        self.repo = os.path.join(self.kho, '_DAU-NAO')
        self.appdata, self.local, self.home = (os.path.join(goc, x) for x in ('AppData-Roaming', 'AppData-Local', 'home'))
        self.trung_tam = os.path.join(self.appdata, 'TrungTam')
        self.conf = os.path.join(goc, 'rclone.conf')     # ngoài chỗ mặc định: công cụ khoá coi là cấu hình thử (không đòi cửa sổ cmd thật)
        self.log = os.path.join(goc, 'rclone-log', 'backup.log')
        self.cong = cong_trong()
        for d in (self.appdata, self.local, self.home, self.trung_tam):
            os.makedirs(d, exist_ok=True)
        # máy chủ tìm rclone ở chỗ winget cài, trong %LOCALAPPDATA% của máy này: đặt một bản ở đúng chỗ đó
        d = os.path.join(self.local, 'Microsoft', 'WinGet', 'Packages', 'Rclone.Rclone_dien-tap', 'rclone-dien-tap')
        os.makedirs(d, exist_ok=True)
        self.rc = os.path.join(d, 'rclone.exe')
        shutil.copyfile(rc, self.rc)
        os.chmod(self.rc, 0o755)

    def env(self):
        e = {k: v for k, v in os.environ.items() if not k.upper().startswith(('THIENKHU_', 'DAUNAO_', 'RCLONE_', 'STHOME', 'STCONF', 'STDATA'))}
        duong = [p for p in os.environ.get('PATH', '').split(os.pathsep)
                 if p and not any(os.path.exists(os.path.join(p, x)) for x in ('claude', 'claude.exe', 'claude.cmd'))]   # không bao giờ gọi Claude thật
        e.update(APPDATA=self.appdata, LOCALAPPDATA=self.local, USERPROFILE=self.home, HOME=self.home, DAUNAO_KHO=self.kho, DAUNAO_PORT=str(self.cong),
                 THIENKHU_RCLONE_LOG=self.log, THIENKHU_AUTO_UPDATE='0', PYTHONIOENCODING='utf-8', PATH=os.pathsep.join(duong), RCLONE_CONFIG=self.conf)
        return e


def lay_ma(nguon, nhanh, dich):
    r = subprocess.run(['git', 'clone', '-q', '--depth', '1', '--branch', nhanh, nguon, dich], capture_output=True, timeout=600)
    return r.returncode == 0, r.stderr.decode('utf-8', 'replace').strip()[-300:]


# ---------------------------------------------------------------- máy chủ thật chạy ở cổng riêng
class MayChu:
    def __init__(self, may):
        self.may, self.cookie = may, ''
        self.p = subprocess.Popen([sys.executable, '-X', 'utf8', os.path.join(may.repo, 'van-phong', 'server.py')], cwd=may.repo, env=may.env(),
                                  stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.goc = 'http://127.0.0.1:%d' % may.cong

    def cho(self, giay=90):
        t = time.time()
        while time.time() - t < giay:
            if self.p.poll() is not None:
                return False
            try:
                if urllib.request.urlopen(self.goc + '/api/ping', timeout=3).status == 200:
                    return True
            except Exception:
                time.sleep(0.5)
        return False

    def get(self, duong):
        """(mã HTTP, nội dung), không đi theo chuyển hướng: trang cần đăng nhập trả 303 về /dang-nhap."""
        class KhongDi(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *a, **k):
                return None
        rq = urllib.request.Request(self.goc + duong, headers={'Cookie': self.cookie} if self.cookie else {})
        try:
            with urllib.request.build_opener(KhongDi).open(rq, timeout=30) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def post(self, duong, body):
        rq = urllib.request.Request(self.goc + duong, data=json.dumps(body).encode('utf-8'),
                                    headers={'Content-Type': 'application/json', 'X-DauNao': '1', 'Origin': self.goc, 'Cookie': self.cookie})
        try:
            with urllib.request.urlopen(rq, timeout=60) as r:
                c = r.headers.get('Set-Cookie')
                if c:
                    self.cookie = '; '.join('%s=%s' % (k, v.value) for k, v in http.cookies.SimpleCookie(c).items())
                return r.status, json.loads(r.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode('utf-8', 'replace')[:300]

    def tat(self):
        self.p.terminate()
        try:
            self.p.wait(30)
        except subprocess.TimeoutExpired:
            self.p.kill()


# ---------------------------------------------------------------- thao tác bằng mã máy chủ trong một tiến trình riêng (biến môi trường của máy đó)
def thao_tac(may, viec, **tham):
    r = subprocess.run([sys.executable, '-X', 'utf8', os.path.abspath(__file__), '_thao-tac', may.repo, viec, json.dumps(tham)], env=may.env(),
                       cwd=may.goc, capture_output=True, timeout=1800)
    ra = r.stdout.decode('utf-8', 'replace')
    m = re.search(r'^KET-QUA (.*)$', ra, re.M)
    if not m:
        raise RuntimeError('thao tác %s hỏng: %s' % (viec, (ra + r.stderr.decode('utf-8', 'replace'))[-1500:]))
    return json.loads(m.group(1))


def _con(repo, viec, tham):
    """Trong tiến trình con: nạp máy chủ của repo đó như kiểm thử nạp (không chạy vòng lặp nào), làm một việc, in KET-QUA <json>."""
    import importlib.util
    sys.path.insert(0, os.path.join(repo, 'van-phong'))
    spec = importlib.util.spec_from_file_location('server', os.path.join(repo, 'van-phong', 'server.py'))
    srv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(srv)
    from thienkhu import may_chu as mc, tai_lieu
    nen = mc.nen
    db = os.path.join(nen.LOG_DIR, 'muc-luc.db')
    ra = {}
    if viec == 'xep':
        tai_lieu.quet(nen.KHO, db)
        c = tai_lieu.mo(db)
        hd = c.execute('SELECT id FROM tl WHERE duong=?', (os.path.join('Nhan-vien', 'An', 'Hop dong 01.txt'),)).fetchone()[0]
        mat = c.execute("SELECT id FROM tl WHERE khu='mat'").fetchone()[0]
        c.close()
        ra['hd'] = tai_lieu.sua(nen.KHO, db, hd, 'Hợp đồng', 'Hợp đồng mua phế liệu Tân Tiến', time.time())['loai']
        ra['mat'] = tai_lieu.sua(nen.KHO, db, mat, 'Bảng lương', 'Bảng lương tháng mười', time.time())['kin']
        c = tai_lieu.mo(db)
        ra['dong'] = c.execute('SELECT COUNT(*) FROM tl').fetchone()[0]
        c.close()
        print('KET-QUA ' + json.dumps(ra, ensure_ascii=False))
        return
    tk = mc.sao_luu.THU_KHO
    ext = tham.get('ext')
    tk.dich = lambda: (tham['rc'], True, (ext.rstrip('\\/') + os.sep, 'SAOLUU') if ext else None)   # chỗ duy nhất khác máy chủ thật: Drive và ổ ngoài giả

    def cho(n_lan, n_thu):
        for _ in range(3000):
            if len(tk.so['lan']) >= n_lan and len(tk.so['thu']) >= n_thu and not tk.khoa.locked():
                return
            time.sleep(0.1)
        raise RuntimeError('phòng Sao Lưu không làm xong')

    def chep():
        n = len(tk.so['lan'])
        x = tk.sao_luu()
        ra.setdefault('chep', []).append(x.get('msg') or x.get('error'))
        cho(n + (2 if ext else 1), len(tk.so['thu']))
        return tk.so['lan'][-(2 if ext else 1):]

    def thu():
        n = len(tk.so['thu'])
        x = tk.thu_khoi_phuc()
        ra.setdefault('thu_msg', []).append(x.get('msg') or x.get('error'))
        cho(len(tk.so['lan']), n + 1)
        return tk.so['thu'][-1]

    if viec == 'sao-luu-may-cu':
        lan = chep()
        ra['lan1'] = [{'dich': x['dich'], 'dat': x['dat'], 'chep': x.get('chep'), 'giu_lai': x.get('giu_lai'), 'truoc': x.get('truoc')} for x in lan]
        t1 = thu()
        t2 = thu() if ext else None
        ra['thu'] = [{'dich': t['dich'], 'dat': t['dat'], 'ly_do': t.get('ly_do'), 'toan_bo': t.get('toan_bo'), 'dem': t.get('dem')}
                     for t in ((t1, t2) if ext else (t1,))]
        ra['tu_dong'] = tk.dat_tu_dong(True)
        hd = os.path.join(nen.KHO, 'Nhan-vien', 'An', 'Bao gia thep.txt')
        ra['cu_sha'] = hashlib.sha256(open(hd, 'rb').read()).hexdigest()
        with open(hd, 'a', encoding='utf-8') as f:
            f.write('sửa lần hai\n')
        time.sleep(1.2)
        lan = chep()
        ra['lan2'] = [{'dich': x['dich'], 'dat': x['dat'], 'cu': x.get('cu'), 'bat_dau': x.get('bat_dau')} for x in lan]
        ra['bat_dau_cuoi'] = min(x['bat_dau'] for x in lan)
    elif viec == 'noi-lai':
        ra['thu_dat_truoc_noi'] = tk.thu_dat('cloud')
        ra['tu_dong_khoi_phuc'] = bool(tk.so.get('tu_dong'))
        tk.so.update(noi_voi='rieng', noi_luc=time.time(), truy_cap_ok=time.time(), noi_kiem={})     # đúng những gì Đăng nhập Google Drive ghi khi xong
        tk._ghi_so()
        tt = tk.kiem(None, time.time())
        ra['sau_noi'] = {'thu_dat': tk.thu_dat('cloud'), 'lich_cloud': tt['dich'].get('cloud', {}).get('lich'), 'cloud': tt.get('cloud'), 'ma_tt': tt.get('ma_tt')}
        t = thu()
        ra['thu'] = {'dich': t['dich'], 'dat': t['dat'], 'ly_do': t.get('ly_do'), 'tep': [(x['ten'], x['khop'], x['ghi']) for x in t.get('tep') or []],
                     'toan_bo': t.get('toan_bo'), 'dem': t.get('dem')}
        ra['thu_dat_sau'] = tk.thu_dat('cloud')
        lan = chep()
        ra['lan'] = [{'dich': x['dich'], 'dat': x['dat'], 'chep': x.get('chep')} for x in lan]
    print('KET-QUA ' + json.dumps(ra, ensure_ascii=False, default=str))


# ---------------------------------------------------------------- kho mẫu
def lam_kho_mau(kho, tram_ban):
    cu = time.time() - 3600
    t = lambda p, chu='': viet(os.path.join(kho, *p.split('/')), DAU + p + '\n' + chu, cu)   # noqa: E731
    for p in ('Nhan-vien/An/Hop dong 01.txt', 'Nhan-vien/An/Ke-toan/so-quy-11.csv', 'Nhan-vien/An/Gui-len/Báo giá thép tháng 11.txt',
              'Nhan-vien/An/_ky-nang/bao-gia/SKILL.md', 'Nhan-vien/Binh/Cong no thang 10.csv', 'Nhan-vien/Doi-may-chu/ghi-chu.md',
              'Chung/Kien-thuc/quy-trinh.md', 'Chung/Claude/ky-nang/so-quy/SKILL.md', 'Chung/Claude/vai/thu-ky/VAI.md', 'Chung/Claude/CLAUDE.md',
              'Luu-tru/_Drive/Cong ty/HĐ mua bán phế liệu.txt', 'Luu-tru/_Ke-toan/An/so.csv', 'DIEU-LE.md', 'SO-TAY.md', '_MausBot/CLAUDE.md',
              '_DAU-NAO/Bao-cao/Bao-cao-2026-11-20.md', '_DAU-NAO/doi-hinh.md'):
        t(p, 'nội dung mẫu, không nhạy cảm\n')
    t('Nhan-vien/An/Bao gia thep.txt', 'Báo giá thép CHUOITHUONG330\n')
    t('Luu-tru/Mat/Bang luong 10.txt', 'Lương tháng mười CHUOIKHOMAT771\n')                  # kho mật
    t('Nhan-vien/An/Mật khẩu ngân hàng.txt', 'tài khoản VCB CHUOIMATKHAU552\n')                # tên giống bí mật
    t('Nhan-vien/An/Mật Khẩu/gmail.txt', 'CHUOIMATKHAU553\n')
    viet(os.path.join(kho, '_DAU-NAO', 'cau-hinh.json'), json.dumps({'ten_cong_ty': 'Công ty diễn tập'}, ensure_ascii=False), cu)
    rao = json.dumps({'permissions': {'deny': ['Bash', 'Read(//c/Kho/Luu-tru/Mat/**)']}})
    viet(os.path.join(kho, '.claude', 'settings.json'), rao, cu)                               # hàng rào quyền của Claude trong kho: được chép
    viet(os.path.join(kho, 'Nhan-vien', 'An', '.claude', 'settings.local.json'), '{"permissions": {}}', cu)   # cấu hình riêng của máy: không chép
    shutil.copytree(os.path.join(kho, 'Nhan-vien', 'An', '_ky-nang', 'bao-gia'), os.path.join(kho, 'Nhan-vien', 'An', '.claude', 'skills', 'bao-gia'))
    shutil.copytree(os.path.join(DAY, 'tests', 'mau-hop-thu', '_hop-thu'), os.path.join(kho, 'Nhan-vien', 'An', '_hop-thu'), dirs_exist_ok=True)
    for p in ('Chung/Claude/cong-cu/rclone.exe', 'Nhan-vien/An/_hop-thu/cap-nhat/Tram.exe', 'Nhan-vien/An/~$Hop dong 01.txt',
              'Nhan-vien/An/.stversions/a~20261120.txt', 'Chung/.stfolder/dau', '_DAU-NAO/Cho-xoa/a.txt', '_DAU-NAO/app/ocr-vi/x.py'):
        t(p)
    t('Chung/Claude/tram/Tram.exe')
    viet(os.path.join(kho, 'Chung', 'Claude', 'tram', 'phien-ban.json'), json.dumps({'phien_ban': tram_ban, 'sha256': '0' * 64}), cu)


def loai_bo(p):
    """Tệp có trên máy cũ mà bản khôi phục từ Drive không có: thuộc loại nào trong docs/PHUC-HOI-HOST.md (B, C, D, chỉ ổ ngoài), '' nếu không rõ."""
    a = p.split('/')
    if a[0] == '_DAU-NAO' and len(a) > 1 and a[1] not in ('Nhat-ky', 'Bao-cao') and len(a) > 2:
        return 'B: mã và thứ dựng lại (git, app, Cho-xoa)'
    if p == '_DAU-NAO/Nhat-ky/muc-luc.db':
        return 'B: sổ đang mở (dựng từ bản chụp)'
    if '.claude' in a or a[:3] in (['Chung', 'Claude', 'tram'], ['Chung', 'Claude', 'cong-cu']) or '/_hop-thu/cap-nhat/' in '/' + p:
        return 'B: dựng lại được'
    if '.stversions' in a or '.stfolder' in a or a[-1].startswith('~$') or a[0] == '_DAU-NAO' and 'Cho-xoa' in a:
        return 'D: tạm'
    if p.startswith('Luu-tru/Mat/') or '/_hop-thu/tai-khoan/' in p or '/_hop-thu/mat-khau/' in p:
        return 'chỉ ổ ngoài'
    if 'Mật' in p or 'mat-khau' in p.lower():
        return 'C: tên giống bí mật'
    return ''


# ---------------------------------------------------------------- Syncthing riêng (máy chủ / máy nhân viên)
class St:
    def __init__(self, exe, home, ten):
        self.exe, self.home, self.ten, self.p = exe, home, ten, None
        self.gui, self.nghe = cong_trong(), cong_trong()
        subprocess.run([exe, 'generate', '--home=' + home], capture_output=True, timeout=120, env=self.env())
        x = ET.parse(os.path.join(home, 'config.xml'))
        r = x.getroot()
        self.id = r.find('device').get('id')
        g = r.find('gui')
        g.set('tls', 'false')
        g.find('address').text = '127.0.0.1:%d' % self.gui
        self.key = g.find('apikey').text
        o = r.find('options')
        for la in o.findall('listenAddress'):
            o.remove(la)
        ET.SubElement(o, 'listenAddress').text = 'tcp://127.0.0.1:%d' % self.nghe
        for k, v in (('globalAnnounceEnabled', 'false'), ('localAnnounceEnabled', 'false'), ('relaysEnabled', 'false'), ('natEnabled', 'false'),
                     ('urAccepted', '-1'), ('crashReportingEnabled', 'false'), ('startBrowser', 'false'), ('autoUpgradeIntervalH', '0')):
            e = o.find(k)
            if e is None:
                e = ET.SubElement(o, k)
            e.text = v
        for f in r.findall('folder'):
            r.remove(f)
        x.write(os.path.join(home, 'config.xml'))

    def env(self):
        e = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STHOME', 'STCONF', 'STDATA', 'STGUI'))}
        e.update(STNODEFAULTFOLDER='1', STNOUPGRADE='1')
        return e

    def chay(self):
        self.p = subprocess.Popen([self.exe, 'serve', '--home=' + self.home, '--no-browser', '--no-restart', '--no-upgrade'], env=self.env(),
                                  stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(120):
            try:
                self.goi('/rest/system/ping')
                return True
            except Exception:
                time.sleep(0.5)
        return False

    def goi(self, duong, body=None, cach=None):
        rq = urllib.request.Request('http://127.0.0.1:%d%s' % (self.gui, duong), data=None if body is None else json.dumps(body).encode(),
                                    headers={'X-API-Key': self.key, 'Content-Type': 'application/json'}, method=cach)
        with urllib.request.urlopen(rq, timeout=20) as r:
            t = r.read()
            return json.loads(t) if t.strip() else None

    def tat(self):
        try:
            self.goi('/rest/system/shutdown', {}, 'POST')
        except Exception:
            pass
        try:
            self.p.wait(60)
        except Exception:
            self.p.kill()

    def nghe_ban(self, ban):
        self.goi('/rest/config/devices/' + ban.id, {'deviceID': ban.id, 'name': ban.ten, 'addresses': ['tcp://127.0.0.1:%d' % ban.nghe]}, 'PUT')

    def thu_muc(self, duong, ban, bo_xoa=False):
        self.goi('/rest/config/folders/nv-an', {'id': 'nv-an', 'label': 'An', 'path': duong, 'type': 'sendreceive', 'rescanIntervalS': 3,
                                                'fsWatcherEnabled': False, 'ignoreDelete': bo_xoa,
                                                'devices': [{'deviceID': self.id}, {'deviceID': ban.id}]}, 'PUT')

    def trang_thai(self):
        try:
            return self.goi('/rest/db/status?folder=nv-an')
        except Exception as e:
            return {'state': 'loi-goi', 'error': str(e)}


def cho_dong_bo(a, b, da, db_, giay=120):
    t = time.time()
    while time.time() - t < giay:
        sa, sb = a.trang_thai(), b.trang_thai()
        if sa.get('state') == 'idle' and sb.get('state') == 'idle' and not sa.get('needTotalItems') and not sb.get('needTotalItems') \
                and ds_tep(da, ('.stfolder', '.stversions')) == ds_tep(db_, ('.stfolder', '.stversions')):
            return True
        for s in (a, b):
            try:
                s.goi('/rest/db/scan?folder=nv-an', {}, 'POST')
            except Exception:
                pass
        time.sleep(2)
    return False


def kich_ban_syncthing(exe, goc, thu_tu, tram_khoa):
    """Một lượt: máy chủ H và máy nhân viên N (Bàn Việc bật ignoreDelete) đồng bộ thư mục bàn An; sao lưu; sau đó nhân viên còn làm việc;
    máy chủ mất (mất cơ sở dữ liệu và thư mục, giữ danh tính); dựng lại theo thu_tu ('chep-truoc' hay 'dong-bo-truoc'). Trả về điều quan sát được."""
    H, N = St(exe, os.path.join(goc, 'H'), 'may-chu'), St(exe, os.path.join(goc, 'N'), 'An')
    dh, dn = os.path.join(goc, 'H-Kho', 'Nhan-vien', 'An'), os.path.join(goc, 'N-An')
    os.makedirs(dh)
    os.makedirs(dn)
    cu = time.time() - 7200
    for p in ('Hop dong 01.txt', 'Xoa sau.txt', 'Bao gia.txt'):
        viet(os.path.join(dn, p), DAU + 'nhân viên ' + p + '\n', cu)
    viet(os.path.join(dh, '_hop-thu', 'viec-moi', '20261121-0900-aaaa.md'), DAU + 'việc máy chủ giao, bản 1\n', cu)
    ra = {}
    try:
        H.chay(), N.chay()
        H.nghe_ban(N), N.nghe_ban(H)
        H.thu_muc(dh, N), N.thu_muc(dn, H, bo_xoa=True)
        ra['dong_bo_dau'] = cho_dong_bo(H, N, dh, dn)
        sys.path.insert(0, os.path.dirname(tram_khoa))
        import tai_khoan as tkh                     # máy chủ cấp tài khoản, Bàn Việc đặt mật khẩu riêng: đúng định dạng thật
        import khoa as kb
        tkh.VONG = kb.VONG = 100000             # ít vòng cho nhanh, vẫn trong khoảng Bàn Việc nhận (100.000 trở lên)
        tam = tkh.sinh_mat_khau()
        tkh.ghi(os.path.join(goc, 'H-Kho'), 'An', tkh.soan('An', tam, [], time.time()))
        ra['tk_ve_may_nv'] = cho_dong_bo(H, N, dh, dn)
        ma, _ = kb.dang_nhap(dn, tam)
        ra['dat_mk_rieng'] = kb.doi_mat_khau(dn, ma, 'An Nguyễn', MK_AN) == ''
        ra['dong_bo_mk'] = cho_dong_bo(H, N, dh, dn)
        sao = os.path.join(goc, 'ban-sao-luu')       # bản sao lưu cloud của thư mục bàn: không .stfolder, không tài khoản và mật khẩu Bàn Việc
        shutil.copytree(dh, sao, ignore=shutil.ignore_patterns('.stfolder', '.stversions', 'tai-khoan', 'mat-khau'))
        # sau lượt sao lưu: nhân viên sửa một tệp, xoá một tệp, thêm một tệp; máy chủ giao việc mới
        time.sleep(1.5)
        viet(os.path.join(dn, 'Hop dong 01.txt'), DAU + 'nhân viên sửa sau lượt sao lưu\n')
        os.remove(os.path.join(dn, 'Xoa sau.txt'))
        viet(os.path.join(dn, 'Moi sau sao luu.txt'), DAU + 'tệp mới của nhân viên\n')
        viet(os.path.join(dh, '_hop-thu', 'viec-moi', '20261121-0900-aaaa.md'), DAU + 'việc máy chủ giao, bản 2\n')
        ra['dong_bo_sau'] = cho_dong_bo(H, N, dh, dn)
        truoc = ds_tep(dn, ('.stfolder', '.stversions'))
        # máy chủ mất: tắt, xoá cơ sở dữ liệu và thư mục; danh tính (cert.pem, key.pem, config.xml) lấy lại từ trình quản lý mật khẩu
        H.tat()
        giu = {f: open(os.path.join(H.home, f), 'rb').read() for f in ('cert.pem', 'key.pem', 'config.xml')}
        xoa_cay(H.home)
        xoa_cay(os.path.join(goc, 'H-Kho'))
        os.makedirs(H.home)
        for f, b in giu.items():
            with open(os.path.join(H.home, f), 'wb') as g:
                g.write(b)
        if thu_tu == 'chep-truoc':                   # cách cũ: chép bản sao lưu vào kho rồi mới mở Syncthing
            shutil.copytree(sao, dh)
        else:                                         # cách mới: thư mục bàn trống, chỉ có dấu .stfolder; mở Syncthing, máy nhân viên đưa về
            os.makedirs(os.path.join(dh, '.stfolder'))
        H.chay()
        time.sleep(8)
        st = H.trang_thai()
        ra['trang_thai_luc_mo'] = {'state': st.get('state'), 'error': (st.get('error') or '')[:160]}
        if not os.path.isdir(os.path.join(dh, '.stfolder')):
            os.makedirs(os.path.join(dh, '.stfolder'))       # người điều hành thấy báo thiếu dấu thư mục thì tạo, rồi mở lại thư mục
            H.goi('/rest/config/folders/nv-an', {'paused': True}, 'PATCH')
            time.sleep(1)
            H.goi('/rest/config/folders/nv-an', {'paused': False}, 'PATCH')
        ra['dong_bo_lai'] = cho_dong_bo(H, N, dh, dn, 180)
        sau = ds_tep(dn, ('.stfolder', '.stversions'))
        ra['nv_doi'] = sorted(p for p in set(truoc) | set(sau) if truoc.get(p) != sau.get(p))
        ra['nv_hop_dong_con_ban_moi'] = open(os.path.join(dn, 'Hop dong 01.txt'), encoding='utf-8').read().endswith('sau lượt sao lưu\n')
        ra['nv_tep_xoa_hien_lai'] = os.path.exists(os.path.join(dn, 'Xoa sau.txt'))
        ra['nv_viec_moi'] = open(os.path.join(dn, '_hop-thu', 'viec-moi', '20261121-0900-aaaa.md'), encoding='utf-8').read().strip()[-6:]
        ra['tk_ve_lai_may_chu'] = os.path.isdir(os.path.join(dh, '_hop-thu', 'mat-khau')) and os.path.isdir(os.path.join(dh, '_hop-thu', 'tai-khoan'))
        ra['dang_nhap_tu_ban_may_chu'] = bool(kb.dang_nhap(dh, MK_AN)[0])
    finally:
        for s in (H, N):
            if s.p and s.p.poll() is None:
                s.tat()
    return ra


# ---------------------------------------------------------------- diễn tập
def main(argv=None):
    if argv is None and len(sys.argv) > 1 and sys.argv[1] == '_thao-tac':
        return _con(sys.argv[2], sys.argv[3], json.loads(sys.argv[4]))
    for dong in (sys.stdout, sys.stderr):
        if not dong.isatty():
            dong.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description='Diễn tập mất toàn bộ máy host trên dữ liệu mẫu (xem đầu tệp).')
    ap.add_argument('--thu-muc', help='thư mục diễn tập (mặc định: một thư mục tạm mới)')
    ap.add_argument('--nguon', default=DAY, help='repo git lấy mã cho máy cũ và máy mới (mặc định: repo chứa tệp này)')
    ap.add_argument('--nhanh', default=None, help='nhánh (mặc định: nhánh đang mở của repo chứa tệp này)')
    ap.add_argument('--bo-phat-hanh', action='store_true')
    ap.add_argument('--bo-syncthing', action='store_true')
    a = ap.parse_args(argv)
    nhanh = a.nhanh
    if not nhanh:
        try:
            nhanh = subprocess.run(['git', '-C', DAY, 'rev-parse', '--abbrev-ref', 'HEAD'], capture_output=True).stdout.decode().strip()
        except OSError:
            nhanh = ''
        if nhanh in ('', 'HEAD'):    # git clone --branch không nhận mã commit: dừng trước khi tạo thư mục nào
            raise SystemExit('Repo %s đang ở HEAD rời (không ở nhánh nào) nên không biết lấy mã của nhánh nào. Chạy lại với '
                             '--nhanh <tên nhánh>, ví dụ --nhanh main: git clone --branch không nhận mã commit.' % DAY)
    R = os.path.abspath(a.thu_muc or tempfile.mkdtemp(prefix='dien-tap-phuc-hoi-'))
    if trong_kho(R):
        raise SystemExit('Thư mục diễn tập %s nằm trong một kho hay thư mục Syncthing (%s): chọn chỗ khác.' % (R, trong_kho(R)))
    os.makedirs(R, exist_ok=True)
    if os.listdir(R):
        raise SystemExit('Thư mục diễn tập %s không trống.' % R)
    rc = tim_rclone()
    if not rc:
        raise SystemExit('Chưa có rclone.')
    print('Thư mục diễn tập:', R, '| mã:', a.nguon, nhanh, '| rclone:', rc, flush=True)
    drive, ngoai, ket = (os.path.join(R, x) for x in ('Google-Drive', 'O-ngoai-SAOLUU', 'Trinh-quan-ly-mat-khau'))
    for d in (drive, ngoai, ket):
        os.makedirs(d)
    tool = lambda may, *x: [sys.executable, '-I', os.path.join(may.repo, 'cong-cu', 'khoa-sao-luu.py')] + list(x)   # noqa: E731

    # ============ MÁY CŨ ============
    A = May(os.path.join(R, 'may-cu'), rc)
    ok, loi = lay_ma(a.nguon, nhanh, A.repo)
    if not buoc('Máy cũ: lấy mã từ git', ok, loi):
        return 1
    sys.path.insert(0, os.path.join(A.repo, 'tram'))
    import tram
    lam_kho_mau(A.kho, tram.PHIEN_BAN)
    s = MayChu(A)
    try:
        buoc('Máy cũ: máy chủ thật chạy ở cổng riêng', s.cho(), s.goc)
        buoc('Máy cũ: đặt mật khẩu trang điều hành', s.post('/api/dat-mat-khau', {'moi': MK_TRANG, 'nhap_lai': MK_TRANG})[0] == 200)
        tam = {}
        for ban in ('An', 'Binh'):
            c, r = s.post('/api/act', {'do': 'tk_cap', 'staff': ban})
            tam[ban] = r.get('mat_khau_tam') if isinstance(r, dict) else None
        buoc('Máy cũ: cấp tài khoản Bàn Việc cho An, Binh', all(tam.values()))
    finally:
        s.tat()
    import khoa as kb                                 # Bàn Việc trên máy An: đăng nhập bằng mật khẩu tạm, đặt tên và mật khẩu riêng
    ma, _ = kb.dang_nhap(os.path.join(A.kho, 'Nhan-vien', 'An'), tam['An'])
    buoc('Máy An: đặt mật khẩu Bàn Việc riêng', ma and kb.doi_mat_khau(os.path.join(A.kho, 'Nhan-vien', 'An'), ma, 'An Nguyễn', MK_AN) == '')
    r = thao_tac(A, 'xep')
    buoc('Máy cũ: sổ tài liệu, người điều hành tự xếp hai tài liệu', r['hd'] == 'Hợp đồng' and r['mat'], r)
    viet(A.conf, '[saoluu]\ntype = alias\nremote = %s\n' % drive)          # "Đăng nhập Google Drive": Drive ở đây là một thư mục
    p = subprocess.Popen(tool(A, 'tao', '--config', A.conf, '--khoa-stdin'), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=A.env())
    khoa = None
    for dong in iter(p.stdout.readline, b''):
        m = re.search(r'\b([0-9A-Z]{4}(?:-[0-9A-Z]{4}){7})\b', dong.decode('utf-8', 'replace'))
        if m and not khoa:
            khoa = m.group(1)
            p.stdin.write((khoa + '\n').encode())
            p.stdin.flush()
    p.wait(120)
    buoc('Máy cũ: tạo khoá bằng khoa-sao-luu.py tao, cất vào trình quản lý mật khẩu', p.returncode == 0 and khoa)
    viet(os.path.join(ket, 'khoa-sao-luu.txt'), khoa + '\n')
    viet(os.path.join(A.trung_tam, 'google-oauth.json'), json.dumps({'installed': {'client_id': '123-dien-tap.apps.googleusercontent.com',
                                                                                     'client_secret': 'GOCSPX-dien-tap-1234'}}))
    for f in ('google-oauth.json', 'trang.khoa'):
        shutil.copyfile(os.path.join(A.trung_tam, f), os.path.join(ket, f))
    dung_ngoai = os.name == 'nt'                      # đường dẫn ổ ngoài của phòng Sao Lưu là đường dẫn Windows
    r = thao_tac(A, 'sao-luu-may-cu', rc=rc, ext=ngoai if dung_ngoai else None)
    buoc('Máy cũ: sao lưu lên Drive (mã hoá) và ổ ngoài', all(x['dat'] for x in r['lan1']), r['lan1'])
    buoc('Máy cũ: thử khôi phục %s đạt' % ('Drive và ổ ngoài' if dung_ngoai else 'Drive'), all(t['dat'] for t in r['thu']), r['thu'])
    buoc('Máy cũ: sửa một tệp, chép lượt hai', all(x['dat'] for x in r['lan2']), r['lan2'])
    cu_sha, bat_dau_cuoi = r['cu_sha'], r['bat_dau_cuoi']
    cu_dir = next(x['cu'] for x in r['lan2'] if x['dich'] == 'cloud').split(':', 1)[1]
    ten_ro = [x for x in ('Nhan-vien', 'Hop dong', 'Kho-cu', 'Luu-tru', 'DIEU-LE')]
    lo = [os.path.join(rr, f) for rr, ds, fs in os.walk(drive) for f in ds + fs if any(t.lower() in f.lower() for t in ten_ro)]
    lo += [os.path.join(rr, f) for rr, ds, fs in os.walk(drive) for f in fs if DAU.encode() in open('\\\\?\\' + os.path.abspath(os.path.join(rr, f)) if os.name == 'nt'
                                                                                                    else os.path.join(rr, f), 'rb').read()]
    buoc('Drive chỉ có dữ liệu mã hoá: không tên, không nội dung nào đọc được', os.listdir(drive) == ['BaoLong-MaHoa'] and not lo, lo[:3])
    truoc = ds_tep(A.kho, ())
    moc = {p: os.path.getmtime(os.path.join(A.kho, *p.split('/'))) for p in truoc}

    # ============ MẤT MÁY CŨ ============
    xoa_cay(A.goc)
    buoc('Máy cũ mất hết: chỉ còn Drive, ổ ngoài, trình quản lý mật khẩu, git', not os.path.exists(A.goc), sorted(os.listdir(R)))

    # ============ MÁY MỚI (chỉ có Drive) ============
    B = May(os.path.join(R, 'may-moi'), rc)
    ok, loi = lay_ma(a.nguon, nhanh, B.repo)
    buoc('Máy mới, bước 2: lấy mã từ git', ok, loi)
    for f in ('google-oauth.json', 'trang.khoa'):
        shutil.copyfile(os.path.join(ket, f), os.path.join(B.trung_tam, f))
    kp = os.path.join(R, 'KhoiPhuc')
    p = subprocess.run(tool(B, 'kiem', '--goc', drive, '--khoa-stdin', '--khoi-phuc', kp), input=(khoa + '\n').encode(), capture_output=True,
                       env=B.env(), timeout=3600)
    ra = p.stdout.decode('utf-8', 'replace')
    buoc('Máy mới, bước 4: khôi phục toàn bộ bằng khoá (khoa-sao-luu.py kiem --khoi-phuc)', p.returncode == 0 and 'ĐẠT: đã khôi phục' in ra,
         re.findall(r'So từng tệp.*', ra))
    ve = ds_tep(kp)
    lech = sorted(x for x in ve if truoc.get(x) != ve[x] and moc.get(x, 0) < bat_dau_cuoi)
    buoc('Dữ liệu: từng tệp khôi phục đúng SHA-256 của máy cũ (trừ tệp sửa sau lúc lượt cuối bắt đầu)', not lech and len(ve) > 30,
         '%d tệp khớp, lệch: %s' % (len(ve) - len(lech), lech[:5]))
    thieu = sorted(x for x in truoc if x not in ve)
    loai = {}
    for x in thieu:
        loai.setdefault(loai_bo(x), []).append(x)
    buoc('Dữ liệu: mọi tệp không có trong bản Drive đều thuộc loại đã kê (dựng lại được, bí mật, tạm, chỉ ổ ngoài)', '' not in loai,
         {k or 'KHÔNG RÕ': (len(v), v[:3]) for k, v in loai.items()})
    buoc('Bí mật, kho mật, tài khoản Bàn Việc không có trong bản Drive', not any('Mật' in x or x.startswith('Luu-tru/Mat') or '/tai-khoan/' in x for x in ve))
    for rr, ds, fs in os.walk(kp):
        rel = os.path.relpath(rr, kp)
        for f in fs:
            d = os.path.join(B.kho, rel, f)
            os.makedirs(os.path.dirname(d), exist_ok=True)
            shutil.copy2(os.path.join(rr, f), d)
    g = subprocess.run(['git', '-C', B.repo, 'checkout', '--', '.'], capture_output=True)
    g2 = subprocess.run(['git', '-C', B.repo, 'status', '--porcelain', '--untracked-files=no'], capture_output=True)
    buoc('Máy mới, bước 5: tệp của git về đúng bản trên git', g.returncode == 0 and not g2.stdout.strip(), g2.stdout.decode()[:200])
    s = MayChu(B)
    try:
        buoc('Máy mới, bước 6: máy chủ chạy trên kho khôi phục', s.cho(), s.goc)
        c, _ = s.get('/')
        buoc('Trang điều hành cần đăng nhập (mật khẩu cũ đã đặt lại từ trình quản lý mật khẩu)', c == 303, c)
        c, r2 = s.post('/api/dang-nhap', {'mat_khau': 'sai-mat-khau-1'})
        sai = c
        c, r2 = s.post('/api/dang-nhap', {'mat_khau': MK_TRANG})
        c2, _ = s.get('/')
        buoc('Đăng nhập trang bằng mật khẩu cũ (sai thì không vào)', sai == 401 and c == 200 and c2 == 200, (sai, c, c2))
        st = {}
        for _ in range(40):                           # thẻ phòng Sao Lưu có sau vòng đầu của phòng
            c, st = s.get('/api/state')
            st = json.loads(st.decode('utf-8')) if c == 200 else {}
            if (st.get('backup') or {}).get('ung_dung'):
                break
            time.sleep(1)
        ten = sorted(u.get('name') for u in st.get('staff') or [])
        buoc('Các bàn có đủ (An, Binh, Doi-may-chu)', {'An', 'Binh', 'Doi-may-chu'} <= set(ten), ten)
        sl = st.get('backup') or {}
        buoc('Toà Cloud thấy ứng dụng Google riêng (google-oauth.json từ trình quản lý mật khẩu)', sl.get('ung_dung') == 'dung', sl.get('ung_dung'))
        c, r2 = s.post('/api/act', {'do': 'tk_cap', 'staff': 'Binh'})
        mk_binh = r2.get('mat_khau_tam') if isinstance(r2, dict) else None
        buoc('Chỉ có Drive: cấp lại mật khẩu tạm cho một bàn trên trang', bool(mk_binh), c)
    finally:
        s.tat()
    an = os.path.join(B.kho, 'Nhan-vien', 'An')
    buoc('Chỉ có Drive: Bàn Việc An chưa có tài khoản cho tới khi Syncthing đưa về từ máy An (hay cấp lại)', 'chưa có tài khoản' in kb.dang_nhap(an, MK_AN)[1])
    buoc('Bàn Binh đăng nhập bằng mật khẩu tạm vừa cấp', bool(kb.dang_nhap(os.path.join(B.kho, 'Nhan-vien', 'Binh'), mk_binh)[0]))
    sys.path.insert(0, os.path.join(B.repo, 'van-phong'))
    from thienkhu import tai_lieu
    c = tai_lieu.mo(os.path.join(B.kho, '_DAU-NAO', 'Nhat-ky', 'muc-luc.db'))
    hd = c.execute('SELECT loai, sua FROM tl WHERE duong=?', (os.path.join('Nhan-vien', 'An', 'Hop dong 01.txt'),)).fetchone()
    mat = c.execute("SELECT COUNT(*) FROM tl WHERE khu='mat' OR duong LIKE '%Mật%'").fetchone()[0]
    tim = c.execute("SELECT COUNT(*) FROM tim WHERE tim MATCH 'chuoithuong330'").fetchone()[0]
    c.close()
    buoc('Sổ tài liệu dựng từ bản chụp: còn việc người điều hành tự xếp, không có dòng kho mật hay tên bí mật', hd == ('Hợp đồng', 1) and mat == 0 and tim == 1,
         (hd, mat, tim))
    # bước 7: nối lại Drive rồi nhập khoá cũ; lỡ chạy tao thì bị chặn
    viet(B.conf, '[saoluu]\ntype = alias\nremote = %s\n' % drive)
    p = subprocess.run(tool(B, 'tao', '--config', B.conf, '--khoa-stdin'), input=b'', capture_output=True, env=B.env(), timeout=300)
    ra = (p.stdout + p.stderr).decode('utf-8', 'replace')
    buoc('Máy mới: lỡ chạy tao thì bị chặn, không sinh khoá mới', p.returncode != 0 and 'Drive đã có bản sao lưu mã hoá' in ra
         and not re.search(r'\b[0-9A-Z]{4}(?:-[0-9A-Z]{4}){7}\b', ra), ra.strip()[-160:])
    sai = khoa[:-1] + ('0' if khoa[-1] != '0' else '1')
    p = subprocess.run(tool(B, 'nhap', '--config', B.conf, '--khoa-stdin'), input=(sai + '\n').encode(), capture_output=True, env=B.env(), timeout=300)
    p2 = subprocess.run(tool(B, 'nhap', '--config', B.conf, '--khoa-stdin'), input=(khoa + '\n').encode(), capture_output=True, env=B.env(), timeout=300)
    buoc('Máy mới, bước 7: nhap khoá sai thì không tạo gì, khoá đã cất thì đạt', p.returncode != 0 and 'KHÔNG tạo gì' in (p.stdout + p.stderr).decode('utf-8', 'replace')
         and p2.returncode == 0, p2.stdout.decode('utf-8', 'replace').strip()[-120:])
    r = thao_tac(B, 'noi-lai', rc=rc)
    buoc('Sổ khôi phục có lần thử đạt cũ, nhưng nối lại thì phải thử lại mới tự động chép', r['thu_dat_truoc_noi'] and not r['sau_noi']['thu_dat']
         and not r['sau_noi']['lich_cloud'], r['sau_noi'])
    buoc('Máy mới: thử khôi phục từ Drive đạt bằng khoá cũ (sổ khôi phục chậm một lượt so với Drive)', r['thu']['dat'] and r['thu_dat_sau'], r['thu'])
    buoc('Máy mới: chép tiếp vào đúng thư mục mã hoá cũ', all(x['dat'] for x in r['lan']) and os.listdir(drive) == ['BaoLong-MaHoa'], r['lan'])
    e = dict(B.env(), RCLONE_CONFIG=os.path.join(R, 'khong-co.conf'), RCLONE_CONFIG_DT_TYPE='crypt', RCLONE_CONFIG_DT_REMOTE=os.path.join(drive, 'BaoLong-MaHoa'),
             RCLONE_CONFIG_DT_PASSWORD=subprocess.run([rc, 'obscure', '-'], input=khoa.encode(), capture_output=True).stdout.decode().strip())
    ve = os.path.join(R, 'ban-cu.txt')
    subprocess.run([rc, 'copyto', 'dt:%s/Nhan-vien/An/Bao gia thep.txt' % cu_dir, ve], env=e, capture_output=True)
    buoc('Bản cũ (Kho-cu) từ trước sự cố vẫn mở được bằng khoá, đúng SHA-256 của bản trước khi sửa', os.path.isfile(ve) and bam(ve) == cu_sha, cu_dir)

    # bước 9: dựng lại Bàn Việc và rclone cho các bàn
    if a.bo_phat_hanh or os.name != 'nt':
        buoc('Dựng lại Bàn Việc (phat-hanh.py): bỏ qua ở đây', True, 'cần Windows và PyInstaller' if os.name != 'nt' else '--bo-phat-hanh')
    else:
        e = B.env()                                   # %LOCALAPPDATA% của máy mới: rclone ở chỗ winget cài (đã đặt sẵn), bộ nhớ đệm PyInstaller
        e['APPDATA'] = os.environ.get('APPDATA', e['APPDATA'])   # PyInstaller cài kiểu --user nằm theo %APPDATA% của người dùng: chỉ đọc
        p = subprocess.run([sys.executable, os.path.join(B.repo, 'cong-cu', 'phat-hanh.py'), '--kho', B.kho], capture_output=True, env=e, timeout=1800)
        buoc('phat-hanh.py trên máy mới chưa có app\\may-chu.txt: dừng trước khi dựng, chưa phát hành gì', p.returncode == 1
             and not os.path.exists(os.path.join(B.kho, 'Chung', 'Claude', 'tram', 'Tram.exe')), p.stdout.decode('utf-8', 'replace')[-200:])
        viet(os.path.join(B.repo, 'app', 'may-chu.txt'), GIA_ST)
        st = os.path.join(DAY, 'app', 'syncthing')    # Syncthing đã tải và so mã ở repo đang chạy: chép sẵn để khỏi tải mạng; phat-hanh.py vẫn so mã lại
        if os.path.isdir(st):
            shutil.copytree(st, os.path.join(B.repo, 'app', 'syncthing'), ignore=shutil.ignore_patterns('*.tam'), dirs_exist_ok=True)
        p = subprocess.run([sys.executable, os.path.join(B.repo, 'cong-cu', 'phat-hanh.py'), '--kho', B.kho], capture_output=True, env=e, timeout=1800)
        tr = os.path.join(B.kho, 'Chung', 'Claude', 'tram')
        try:
            pb = json.load(open(os.path.join(tr, 'phien-ban.json'), encoding='utf-8'))
        except (OSError, ValueError):
            pb = {}
        ok = p.returncode == 0 and pb.get('phien_ban') == tram.PHIEN_BAN and bam(os.path.join(tr, 'Tram.exe')) == bam(os.path.join(B.repo, 'app', 'build', 'BanViec.exe')) \
            and bam(os.path.join(B.kho, 'Chung', 'Claude', 'cong-cu', 'rclone.exe')) == bam(rc) and os.path.isfile(os.path.join(B.repo, 'app', 'Cai-Ban-Viec.exe'))
        buoc('Máy mới, bước 9: dựng lại Bàn Việc, rclone cho các bàn, tệp cài (phat-hanh.py)', ok, p.stdout.decode('utf-8', 'replace')[-300:])

    # ============ MÁY MỚI THỨ HAI: còn ổ ngoài ============
    if not dung_ngoai:
        buoc('Dựng từ ổ ngoài: bỏ qua ở đây', True, 'đường dẫn ổ ngoài là đường dẫn Windows')
    else:
        dung_o_ngoai(R, a, nhanh, rc, ngoai, kb, tam)
    kich_ban_st(a, R, B)
    with open(os.path.join(R, 'ket-qua.json'), 'w', encoding='utf-8') as f:
        json.dump(KQ, f, ensure_ascii=False, indent=1)
    dat = sum(x['dat'] for x in KQ)
    print('\n%d/%d bước đạt. Kết quả: %s' % (dat, len(KQ), os.path.join(R, 'ket-qua.json')), flush=True)
    return 0 if dat == len(KQ) else 1


def dung_o_ngoai(R, a, nhanh, rc, ngoai, kb, tam):
    C = May(os.path.join(R, 'may-moi-o-ngoai'), rc)
    lay_ma(a.nguon, nhanh, C.repo)
    nguon = os.path.join(ngoai, 'SaoLuu', 'Kho')                  # ổ ngoài: <gốc ổ>\SaoLuu\Kho
    for rr, ds, fs in os.walk(nguon):
        for f in fs:
            d = os.path.join(C.kho, os.path.relpath(rr, nguon), f)
            os.makedirs(os.path.dirname(d), exist_ok=True)
            shutil.copy2(os.path.join(rr, f), d)
    subprocess.run(['git', '-C', C.repo, 'checkout', '--', '.'], capture_output=True)
    an = os.path.join(C.kho, 'Nhan-vien', 'An')
    buoc('Dựng từ ổ ngoài: Bàn Việc An đăng nhập bằng mật khẩu cũ, Binh bằng mật khẩu tạm cũ, kho mật còn đủ',
         bool(kb.dang_nhap(an, MK_AN)[0]) and bool(kb.dang_nhap(os.path.join(C.kho, 'Nhan-vien', 'Binh'), tam['Binh'])[0])
         and os.path.isfile(os.path.join(C.kho, 'Luu-tru', 'Mat', 'Bảng lương', 'Bảng lương tháng mười.txt')))



def kich_ban_st(a, R, B):
    """Syncthing: thứ tự dựng lại không đụng tệp của nhân viên."""
    exe = None if a.bo_syncthing else tim_syncthing()
    if not exe:
        buoc('Syncthing: bỏ qua', True, 'không thấy syncthing' if not a.bo_syncthing else '--bo-syncthing')
    else:
        v = subprocess.run([exe, '--version'], capture_output=True).stdout.decode('utf-8', 'replace').split('"')[0].strip()
        tk_dir = os.path.join(B.repo, 'van-phong', 'thienkhu', 'tai_khoan.py')
        for thu_tu in ('chep-truoc', 'dong-bo-truoc'):
            g = os.path.join(R, 'syncthing-' + thu_tu)
            os.makedirs(g)
            try:
                kq = kich_ban_syncthing(exe, g, thu_tu, tk_dir.replace('tai_khoan.py', ''))
            except Exception as ex:
                kq = {'loi': repr(ex)[:300]}
            sach = kq.get('dong_bo_lai') and not kq.get('nv_doi') and kq.get('nv_hop_dong_con_ban_moi') and kq.get('tk_ve_lai_may_chu')
            if thu_tu == 'chep-truoc':
                buoc('Syncthing %s, cách cũ (chép bản sao lưu vào kho rồi mới mở Syncthing): ghi lại điều xảy ra' % v, True, kq)
            else:
                buoc('Syncthing %s, cách mới (thư mục bàn trống, máy nhân viên đưa về): máy nhân viên không đổi gì, tài khoản Bàn Việc về lại máy chủ' % v,
                     sach and kq.get('dang_nhap_tu_ban_may_chu'), kq)



if __name__ == '__main__':
    sys.exit(main())
