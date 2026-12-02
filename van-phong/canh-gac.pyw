# -*- coding: utf-8 -*-
"""Linh canh cua trung tam: giu cho server.py song 24/24.

Moi 30 giay goi /api/ping. Hai lan lien tiep khong tra loi thi khoi dong lai server.py.
Neu cong van bi mot ban server.py treo giu thi dung ban do roi khoi dong ban moi.
Chi chay mot ban (khoa bang cong 127.0.0.1:8764). Ghi nhip vao canh-gac.beat, nhat ky vao canh-gac.log.
Tin hieu song: khi chu may dat khoa tin_hieu_song_url trong %APPDATA%\\TrungTam\\cau-hinh.json, cu 300 giay gui mot GET
"con song" (hay <dia chi>/fail khi may chu hong lien tuc tu 300 giay) trong luong phu; tinh trang ghi ra tin-hieu-song.json,
khong bao gio co dia chi. Chi thu vien chuan, khong nap thienkhu.
"""
import json, os, socket, subprocess, sys, threading, time, urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get('DAUNAO_PORT', '8765'))
SERVER = os.path.join(HERE, 'server.py')
BEAT = os.path.join(HERE, 'canh-gac.beat')
LOG = os.path.join(HERE, 'canh-gac.log')
NOWIN = getattr(subprocess, 'CREATE_NO_WINDOW', 0)

# Tin hieu song: khoa tin_hieu_song_url chi doc trong cau-hinh.json cua thu muc rieng (%APPDATA%\TrungTam).
# Tinh trang (khong bao gio co dia chi) ghi ra TRANG_THAI de may chu doc.
TRANG_THAI = os.path.join(HERE, 'tin-hieu-song.json')
CONF_KHO = os.path.join(os.path.dirname(HERE), 'cau-hinh.json')   # cau hinh cua kho: di theo sao luu, khong nhan khoa o day
NHAN_KHOA_KHO = False   # False: khoa chi co trong CONF_KHO thi tat, ly do 'sai-cho'
TSH_CHU_KY = 300        # giay giua hai lan gui
TSH_HONG = 300          # may chu hong lien tuc tu chung nay giay moi gui /fail
TSH_HAN = 10            # han moi lan gui


class _KhongChuyenHuong(urllib.request.HTTPRedirectHandler):
    """Khong di theo chuyen huong: 3xx thanh HTTPError, gui() ghi 'ma-tra-ve' kem ma."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


urlopen = urllib.request.build_opener(_KhongChuyenHuong).open   # loi goi ra mang duy nhat cua tin hieu song (kiem thu thay duoc)


def thu_muc_rieng():
    """Thu muc cau hinh rieng cua chu may, tinh lai moi lan goi: TrungTam neu co, khong thi ThienKhu neu co, khong thi TrungTam."""
    goc = os.environ.get('APPDATA', os.path.expanduser('~'))
    d = os.path.join(goc, 'TrungTam')
    if not os.path.isdir(d) and os.path.isdir(os.path.join(goc, 'ThienKhu')):
        return os.path.join(goc, 'ThienKhu')
    return d


def _doc_cau_hinh(p):
    """cau-hinh.json thanh dict; tep thieu, hong hay khong phai object thi {}."""
    try:
        with open(p, encoding='utf-8-sig') as f:
            c = json.load(f)
        return c if isinstance(c, dict) else {}
    except Exception:
        return {}


def _khoa(c):
    """Gia tri khoa da strip(); khong phai chuoi hay chi khoang trang thi ''."""
    v = c.get('tin_hieu_song_url')
    return v.strip() if isinstance(v, str) else ''


def khoa_trong_kho():
    """Khoa dat trong cau hinh cua kho (CONF_KHO), '' neu khong co."""
    return _khoa(_doc_cau_hinh(CONF_KHO))


def hop_le(url):
    """https co ten may, hoac http toi 127.0.0.1/localhost; khong co phan hoi (?) hay phan neo (#),
    khong co dau gach nguoc, khong co phan tai khoan (@) o phan may, cong (neu co) phai la so."""
    try:
        if not isinstance(url, str) or '?' in url or '#' in url or '\\' in url:
            return False
        p = urllib.parse.urlsplit(url.strip())
        if p.query or p.fragment or '@' in p.netloc:
            return False
        p.port   # cong khong phai so thi nem ValueError
        if p.scheme == 'https':
            return bool(p.hostname)
        return p.scheme == 'http' and p.hostname in ('127.0.0.1', 'localhost')
    except Exception:
        return False


def doc_khoa():
    """(url, None) khi bat; (None, ly_do) khi tat: 'khong-hop-le', 'sai-cho', 'chua-dat'."""
    url = _khoa(_doc_cau_hinh(os.path.join(thu_muc_rieng(), 'cau-hinh.json')))
    if not url:
        kho = khoa_trong_kho()
        if not kho:
            return None, 'chua-dat'
        if not NHAN_KHOA_KHO:
            return None, 'sai-cho'
        url = kho
    return (url, None) if hop_le(url) else (None, 'khong-hop-le')


# Bo nho tin hieu song cua tien trinh nay (data-model.md muc 2). Khong bao gio giu dia chi o day.
TSH = {'bat': False, 'ly_do': None, 'bat_dau': None, 'bat_tu': None, 'lan_cuoi': None, 'lan_duoc': None,
       'hong_tu': None, 'lan_gui': None, 'luong': None, 'can_ghi': False, 'kq_truoc': None}
_KHOA_GHI = threading.Lock()   # luong chinh va luong gui deu ghi TRANG_THAI


def _giay(v):
    return int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def ghi_trang_thai():
    """Ghi TRANG_THAI dung contracts/tep-trang-thai.md (tep tam roi os.replace). Loi thi danh dau can_ghi, ghi lai o nhip ke."""
    with _KHOA_GHI:
        try:
            lc = TSH['lan_cuoi']
            nd = {'phien_ban': 1, 'bat': bool(TSH['bat']), 'ly_do': TSH['ly_do'], 'bat_dau': _giay(TSH['bat_dau']),
                  'bat_tu': _giay(TSH['bat_tu']), 'cap_nhat': int(time.time()),
                  'lan_cuoi': {k: lc[k] for k in ('luc', 'loai', 'ket_qua', 'loi', 'ma')} if lc else None,
                  'lan_duoc': _giay(TSH['lan_duoc'])}
            tam = TRANG_THAI + '.tmp'     # tên cố định: chỉ một lính canh chạy (khoá cổng), sập giữa chừng thì lần ghi sau đè đúng tệp này
            with open(tam, 'w', encoding='utf-8') as f:
                json.dump(nd, f)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tam, TRANG_THAI)
            TSH['can_ghi'] = False
            return True
        except Exception:
            TSH['can_ghi'] = True
            return False


def _loai_loi(e):
    """Ma loi co dinh (research.md R7). Khong bao gio dung chu cua loi: no co the chua ten may hay dia chi."""
    if isinstance(e, urllib.error.URLError) and not isinstance(e, urllib.error.HTTPError):
        e = e.reason
    if isinstance(e, ConnectionRefusedError):
        return 'tu-choi'
    if isinstance(e, (socket.timeout, TimeoutError)):
        return 'qua-gio'
    if isinstance(e, socket.gaierror):
        return 'ten-mien'
    return 'khac'


def _ket_qua(luc, loai, kq, loi, ma):
    """Ghi lan gui vao TSH; nhat ky chi khi (ket_qua, loi) doi so voi lan truoc."""
    TSH['lan_cuoi'] = {'luc': int(luc), 'loai': loai, 'ket_qua': kq, 'loi': loi, 'ma': ma}
    if kq == 'duoc':
        TSH['lan_duoc'] = int(luc)
    if (kq, loi) != TSH['kq_truoc']:
        TSH['kq_truoc'] = (kq, loi)
        log('Tin hieu song: gui duoc' if kq == 'duoc' else 'Tin hieu song: gui loi (%s)' % loi)


def gui(dich, loai, luc):
    """Than luong gui: mot GET khong than, han TSH_HAN giay, doc toi da 1 KB. Ma 2xx la 'duoc'.
    Khong di theo chuyen huong (3xx la ma-tra-ve)."""
    try:
        kq, loi, ma = 'loi', 'khac', None
        try:
            with urlopen(dich, timeout=TSH_HAN) as r:
                r.read(1024)
                code = r.status
            if 200 <= code < 300:
                kq, loi = 'duoc', None
            else:
                loi, ma = 'ma-tra-ve', code if 100 <= code <= 599 else None
        except urllib.error.HTTPError as e:
            loi, ma = 'ma-tra-ve', e.code if isinstance(e.code, int) and 100 <= e.code <= 599 else None
            try:
                e.close()
            except Exception:
                pass
        except Exception as e:
            loi = _loai_loi(e)
        _ket_qua(luc, loai, kq, loi, ma)
        ghi_trang_thai()
    except Exception:
        log('Tin hieu song: loi trong luong gui')


def _theo_khoa(url, ly_do, now):
    """Bat hay tat theo khoa vua doc; chi ghi nhat ky va danh dau ghi tep khi (bat, ly_do) doi. ly_do la ma co dinh."""
    bat = url is not None
    if (bat, ly_do) == (TSH['bat'], TSH['ly_do']):
        return
    vua_bat = bat and not TSH['bat']
    TSH['bat'], TSH['ly_do'] = bat, ly_do
    if not bat:
        TSH['bat_tu'] = None
    elif vua_bat:
        TSH['bat_tu'], TSH['lan_gui'] = now, None
    log('Tin hieu song: bat' if bat else 'Tin hieu song: tat (%s)' % ly_do)
    TSH['can_ghi'] = True


def nhip_tin_hieu_song(ok, now):
    """Phan tin hieu song cua mot nhip (data-model.md muc 4). Khong bao gio cho luong gui; khong bao gio nem loi ra ngoai."""
    try:
        if TSH['bat_dau'] is None:
            TSH['bat_dau'] = now
        if ok:
            TSH['hong_tu'] = None
        elif TSH['hong_tu'] is None:
            TSH['hong_tu'] = now
        url, ly_do = doc_khoa()   # doc lai moi nhip: bat, tat, doi dia chi khong can chay lai linh canh
        _theo_khoa(url, ly_do, now)
        if TSH['bat'] and (TSH['lan_gui'] is None or now - TSH['lan_gui'] >= TSH_CHU_KY):
            loai = 'song' if ok else ('hong' if now - TSH['hong_tu'] >= TSH_HONG else None)
            if loai:
                luong = TSH['luong']
                if luong is not None and luong.is_alive():   # lan gui truoc con treo (DNS...): khong mo luong thu hai
                    TSH['lan_gui'] = now
                    _ket_qua(now, loai, 'loi', 'chua-xong', None)
                    TSH['can_ghi'] = True
                else:
                    TSH['lan_gui'] = now
                    dich = url if loai == 'song' else url.rstrip('/') + '/fail'
                    TSH['luong'] = threading.Thread(target=gui, args=(dich, loai, now), daemon=True)
                    TSH['luong'].start()
        if TSH['can_ghi']:
            ghi_trang_thai()
    except Exception:
        log('Tin hieu song: loi trong nhip')


def bat_dau_tin_hieu_song(now):
    """Luc linh canh bat dau: doc khoa, dat bat/ly_do/bat_tu, ghi tep lan dau. Khong gui gi; lan gui dau do nhip dau lam."""
    TSH['bat_dau'] = now
    url, ly_do = doc_khoa()
    _theo_khoa(url, ly_do, now)
    ghi_trang_thai()


def log(msg):
    try:
        if os.path.exists(LOG) and os.path.getsize(LOG) > 200000:
            os.replace(LOG, LOG + '.1')
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(time.strftime('%Y-%m-%d %H:%M:%S ') + msg + '\n')
    except OSError:
        pass


def alive():
    try:
        with urllib.request.urlopen('http://127.0.0.1:%d/api/ping' % PORT, timeout=6) as r:
            return r.status == 200 and json.loads(r.read().decode('utf-8')).get('app') == 'thien-khu'
    except Exception:
        return False


def port_busy():
    s = socket.socket()
    s.settimeout(2)
    try:
        return s.connect_ex(('127.0.0.1', PORT)) == 0
    finally:
        s.close()


def stuck_pid():
    """PID cua ban server.py dang giu cong ma khong tra loi; None neu khong chac."""
    try:
        out = subprocess.run(['netstat', '-ano', '-p', 'TCP'], stdout=subprocess.PIPE, timeout=15,
                             creationflags=NOWIN).stdout.decode('ascii', 'replace')
        pid = None
        for line in out.splitlines():
            p = line.split()
            if len(p) >= 5 and p[1] == '127.0.0.1:%d' % PORT and p[3] == 'LISTENING':
                pid = int(p[4])
        if not pid:
            return None
        cmd = subprocess.run(['powershell', '-NoProfile', '-Command',
                              "(Get-CimInstance Win32_Process -Filter 'ProcessId=%d').CommandLine" % pid],
                             stdout=subprocess.PIPE, timeout=30, creationflags=NOWIN).stdout.decode('utf-8', 'replace')
        return pid if 'server.py' in cmd else None
    except Exception:
        return None


def start():
    exe = sys.executable
    w = os.path.join(os.path.dirname(exe), 'pythonw.exe')
    subprocess.Popen([w if os.path.exists(w) else exe, SERVER], cwd=HERE, close_fds=True,
                     creationflags=NOWIN | getattr(subprocess, 'DETACHED_PROCESS', 0)
                     | getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0))


def mot_nhip(tt):
    """Mot nhip canh gac (tt giu 'fails'); tra so giay nghi truoc nhip sau. Phan tin hieu song loi khong lam hong viec giu may chu."""
    try:
        with open(BEAT, 'w') as f:
            f.write(str(int(time.time())))
    except OSError:
        pass
    ok = alive()
    try:
        nhip_tin_hieu_song(ok, time.time())
    except Exception:
        log('Tin hieu song: loi trong nhip')
    if ok:
        tt['fails'] = 0
        return 30
    tt['fails'] += 1
    if tt['fails'] >= 2:
        if port_busy():
            pid = stuck_pid() if tt['fails'] >= 4 else None
            if pid:
                log('May chu treo (PID %d), dung va khoi dong lai' % pid)
                subprocess.run(['taskkill', '/PID', str(pid), '/F'], stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, creationflags=NOWIN)
                time.sleep(2)
                start()
                tt['fails'] = 0
        else:
            log('May chu khong chay, khoi dong lai')
            start()
            tt['fails'] = 0
            return 45   # nhu ma cu: nghi 15 giay roi 30 giay
    return 30


if __name__ == '__main__':
    lock = socket.socket()
    try:
        lock.bind(('127.0.0.1', 8764))
        lock.listen(1)
    except OSError:
        sys.exit(0)  # da co linh canh khac
    log('Linh canh bat dau truc')
    try:
        bat_dau_tin_hieu_song(time.time())
    except Exception:
        pass
    tt = {'fails': 0}
    while True:
        time.sleep(mot_nhip(tt))
