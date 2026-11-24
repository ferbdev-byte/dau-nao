# -*- coding: utf-8 -*-
"""Tự phát hành Bàn Việc sau lượt tự cập nhật: máy chủ đã khởi động bằng đúng commit có dấu kiểm đạt, bản Bàn Việc trong mã lớn hơn
bản đang phát hành, thì chạy cong-cu/phat-hanh.py --tu-dong (dựng, thử, đặt, làm gói) rồi tự băm lại Tram.exe đã đặt để xác minh.
Thứ tự xét và mã kết quả: specs/015-tu-phat-hanh/plan.md mục A2, data-model.md mục 2, contracts/phat-hanh-tu-dong.md.
Quy tắc thuần nằm trong mien (xet_tu_phat_hanh, ket_qua_phat_hanh, tu_phat_hanh_can_de_y); ở đây chỉ đụng đĩa, git và tiến trình con.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, notify, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (git, khoá updating, dấu kiểm của mc.cap_nhat; sao lưu đang chạy của mc.sao_luu)

HAN_PHAT_HANH = 900                                                  # giây cho cả tiến trình phat-hanh.py --tu-dong; quá thì dừng cả cây
TRAM_PY = os.path.join(os.path.dirname(HERE), 'tram', 'tram.py')     # số bản Bàn Việc trong mã trên đĩa
TRAM_TOI_DA = 2 * 1024 * 1024
PH_DIR = os.path.join(KHO, 'Chung', 'Claude', 'tram')                # chỗ phát hành: Tram.exe và phiếu phien-ban.json
TT_TEP = 'tu-phat-hanh.json'                                         # trong Nhat-ky: trạng thái lượt gần nhất và lần phát hành gần nhất
SO_LOG, SO_HONG = 'tu-phat-hanh.log', 'tu-phat-hanh-hong.log'        # trong Nhat-ky: đầu ra tiến trình con đã che bí mật; bản giữ lại của lượt hỏng
TPH = {'luot': {}, 'phat': {}}
_HEAD_DA_BAO = set()                                                 # HEAD khác BOOT_HEAD: mỗi giá trị chỉ báo một lần (L6)
_HEX = re.compile(r'[0-9a-f]{7,12}')
_TEN_BAI = re.compile(r'[\w.]+')


def _head():
    """Sha đầy đủ của HEAD lúc máy chủ khởi động; lỗi thì None (không bao giờ tự phát hành tới lần khởi động sau)."""
    try:
        c, h = mc.cap_nhat.git('rev-parse', 'HEAD')
        return h if c == 0 and re.fullmatch(r'[0-9a-f]{40}', h or '') else None
    except Exception:
        return None


BOOT_HEAD = _head()


def _so_tph(v, khong=False):
    """Số nguyên (không phải bool); khong: nhận cả 0."""
    return v if isinstance(v, int) and not isinstance(v, bool) and (v > 0 or (khong and v == 0)) else None


def _sach(d):
    """Chỉ giữ các trường của data-model mục 2, đúng kiểu: không đường dẫn, không đầu ra lệnh, không mã băm."""
    if not isinstance(d, dict) or not d.get('kq'):
        return {}
    c = d.get('commit')
    buoc = d.get('buoc') if isinstance(d.get('buoc'), str) else ''
    bai = d.get('bai') if isinstance(d.get('bai'), list) else []
    return {'commit': c if isinstance(c, str) and _HEX.fullmatch(c) else '', 'ma': _so_tph(d.get('ma')), 'dang': _so_tph(d.get('dang'), True),
            'kq': str(d.get('kq'))[:20], 'lan': _so_tph(d.get('lan'), True) or 0, 'luc': float(d['luc']) if isinstance(d.get('luc'), (int, float)) else 0.0,
            'buoc': buoc[:80], 'bai': [b for b in bai if isinstance(b, str) and len(b) <= 120 and _TEN_BAI.fullmatch(b)][:10]}


def _dang_len():
    with lock:
        snap['tu_phat_hanh'] = {'luot': dict(TPH['luot']), 'phat': dict(TPH['phat'])}


def nap():
    """Đọc Nhat-ky\\tu-phat-hanh.json vào TPH và snap['tu_phat_hanh'] (lúc nạp mô-đun; tệp hỏng hay vắng thì rỗng)."""
    try:
        with open(os.path.join(LOG_DIR, TT_TEP), encoding='utf-8') as f:
            d = json.load(f)
    except (OSError, ValueError):
        d = {}
    d = d if isinstance(d, dict) else {}
    TPH['luot'], TPH['phat'] = _sach(d.get('luot')), _sach(d.get('phat'))
    _dang_len()


def _luu():
    _dang_len()
    p = os.path.join(LOG_DIR, TT_TEP)
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        with open(p + '.tam', 'w', encoding='utf-8') as f:
            json.dump({'luot': TPH['luot'], 'phat': TPH['phat']}, f, ensure_ascii=False)
        os.replace(p + '.tam', p)
    except OSError:
        logerr()


nap()


def tu_phat_hanh_bat():
    """Bật khi tự cập nhật bật và khoá tu_phat_hanh_ban_viec (đọc lại mỗi lượt) không phải "0", 0, false. Mặc định bật."""
    if not mc.cap_nhat.AUTO_UPDATE:
        return False
    v = dict(load_conf(CONF_KHO), **load_conf()).get('tu_phat_hanh_ban_viec', True)
    return str(v).strip().lower() not in ('0', 'false')


def _ban_trong_ma():
    try:
        with open(TRAM_PY, 'rb') as f:
            b = f.read(TRAM_TOI_DA + 1)
        return mien.phien_ban_trong_ma(b.decode('utf-8')) if len(b) <= TRAM_TOI_DA else None
    except (OSError, UnicodeDecodeError):
        return None


def _phieu():
    """(có phiếu không, phiếu đã đọc qua hop_thu.ban_phat_hanh hay None khi hỏng/cỡ không khớp)."""
    co = os.path.exists(os.path.join(PH_DIR, 'phien-ban.json'))
    return co, (hop_thu.ban_phat_hanh(PH_DIR) if co else None)


def _bam_khop(ph):
    """True khi SHA-256 của Tram.exe ở chỗ phát hành trùng phiếu; False khi lệch; None khi không băm được."""
    try:
        h = hashlib.sha256()
        with open(os.path.join(PH_DIR, 'Tram.exe'), 'rb') as f:
            for k in iter(lambda: f.read(1 << 20), b''):
                h.update(k)
        return h.hexdigest() == ph['sha256']
    except (OSError, KeyError, TypeError):
        return None


def _chu(d):
    """Lời nhật ký cho một kết quả: lời Cần để ý của kết quả đó nếu có, không thì câu riêng."""
    kq, ban = d['kq'], ('Bàn Việc bản %d' % d['ma']) if d.get('ma') else 'Bàn Việc'
    c = (' (commit %s)' % d['commit']) if d.get('commit') else ''
    if kq == 'da-phat-hanh':
        return 'Máy chủ đã tự phát hành %s%s: Tram.exe đã đặt trùng mã băm trong phiếu, máy nhân sự tự lên bản này.' % (ban, c)
    if kq == 'tat':
        return 'Tự phát hành Bàn Việc đang tắt (khoá tu_phat_hanh_ban_viec hay tự cập nhật đang tắt).'
    if kq == 'da-khop':
        return '%s ở chỗ phát hành đã khớp mã băm với phiếu trở lại.' % ban
    W = mien.tu_phat_hanh_can_de_y({'luot': d, 'phat': d})
    return W[0]['text'] if W else '%s%s: %s.' % (ban, c, kq)


def _ket_thuc(kq, commit, ma, dang, lan=0, buoc='', bai=()):
    """Ghi kết quả lượt (và lần phát hành nếu thuộc nhóm phát hành), lưu tệp, báo khi (commit, bản, kết quả) đổi (U1)."""
    d = _sach({'commit': commit, 'ma': ma, 'dang': dang, 'kq': kq, 'lan': lan, 'luc': time.time(), 'buoc': buoc, 'bai': list(bai)})
    cu = TPH['luot']
    doi = (cu.get('commit'), cu.get('ma'), cu.get('kq')) != (d['commit'], d['ma'], d['kq'])
    TPH['luot'] = d
    if kq in mien.TPH_PHAT:
        TPH['phat'] = dict(d)
    _luu()
    if doi and kq != 'khong-can':
        emit('update', _chu(d))
        if kq != 'tat':
            notify(_chu(d))
    return d


def _xet_da_khop():
    """F3: lần phát hành gần nhất là phat-do hay bam-lech mà phiếu và Tram.exe đã khớp mã băm trở lại thì thành da-khop (báo một lần)."""
    if TPH['phat'].get('kq') not in ('phat-do', 'bam-lech'):
        return
    _co, ph = _phieu()
    if ph and _bam_khop(ph) is True:
        TPH['phat'] = dict(TPH['phat'], kq='da-khop', luc=time.time(), ma=ph['phien_ban'])
        _luu()
        emit('update', _chu(TPH['phat']))


def _chay_phat_hanh():
    """Chạy phat-hanh.py --tu-dong; trả về (mã thoát hay None, quá giờ). Đầu ra vào Nhat-ky\\tu-phat-hanh.log, che bí mật."""
    py = os.path.join(os.path.dirname(sys.executable), 'python.exe')
    py = py if os.path.exists(py) else sys.executable
    goc = mc.cap_nhat.REPO
    cmd = [py, os.path.join(goc, 'cong-cu', 'phat-hanh.py'), '--kho', KHO, '--tu-dong']    # không bao giờ --dat-ngay, --khong-thu
    so = None
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        so = open(os.path.join(LOG_DIR, SO_LOG), 'wb')
        so.write(('Tự phát hành Bàn Việc lúc %s\n' % time.strftime('%d/%m/%Y %H:%M:%S')).encode('utf-8'))
        so.flush()
    except OSError:
        so = None
    ma_thoat, qua_gio = None, False
    try:
        p = subprocess.Popen(cmd, cwd=goc, stdin=subprocess.DEVNULL, stdout=so or subprocess.DEVNULL, stderr=subprocess.STDOUT,
                             creationflags=NOWIN, env=dict(os.environ, PYTHONIOENCODING='utf-8'))
        try:
            ma_thoat = p.wait(timeout=HAN_PHAT_HANH)
        except subprocess.TimeoutExpired:
            qua_gio = True
            try:
                subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, timeout=60, creationflags=NOWIN)
            except Exception:
                logerr()
            try:
                p.kill()
                p.wait(timeout=60)
            except Exception:
                pass
    except Exception:
        logerr()
    mc.cap_nhat._xong_so_kiem(so, ma_thoat == 0 and not qua_gio, hong=SO_HONG)
    return ma_thoat, qua_gio


def tu_phat_hanh(u):
    """Một lượt xét tự phát hành Bàn Việc, gọi từ mc.cap_nhat.update_tick khi không có bản mới trên main. u: kết quả update_check.
    Lượt bị bỏ (git chưa sạch, sao lưu đang chạy, khoá bận, đủ lượt) thì không ghi gì, không báo."""
    if not tu_phat_hanh_bat():
        return _ket_thuc('tat', (BOOT_HEAD or '')[:7], None, None)
    if not (u.get('ok') and u.get('branch') == 'main' and not u.get('dirty') and not u.get('behind')) or not BOOT_HEAD:
        return None
    c, head = mc.cap_nhat.git('rev-parse', 'HEAD')
    if c != 0 or head != BOOT_HEAD:
        if c == 0 and head and head not in _HEAD_DA_BAO:
            _HEAD_DA_BAO.add(head)
            emit('update', 'Mã trên đĩa đã đổi sau khi máy chủ khởi động; chờ khởi động lại mới tự phát hành Bàn Việc.')
        return None
    commit = BOOT_HEAD[:7]
    _xet_da_khop()                      # N1: trước bước 3, không phụ thuộc kết quả của nó
    ma = _ban_trong_ma()
    co, ph = _phieu()
    dang = (ph['phien_ban'] if ph else None) if co else 0
    kq = mien.xet_tu_phat_hanh(ma, dang)
    if kq != 'di-tiep':
        return _ket_thuc(kq, commit, ma, dang)
    cu = TPH['luot']
    cung = cu.get('commit') == commit and cu.get('ma') == ma and cu.get('kq') in mien.TPH_HONG_DA_CHAY
    if cung and cu.get('lan', 0) >= mien.TPH_LAN_TOI_DA:
        return None
    lan = (cu.get('lan', 0) if cung else 0) + 1
    if mc.sao_luu.THU_KHO.ban():
        return None
    if not mc.cap_nhat.updating.acquire(blocking=False):
        return None
    try:
        if mc.cap_nhat.doc_dau_kiem() != BOOT_HEAD:
            # ca mồi: commit đang chạy chưa có dấu kiểm đạt (lượt cập nhật của bản cũ, tự về main, git pull tay): chạy lại đúng ba bước kiểm.
            # Hỏng thì không phát hành và không kéo lùi mã; đạt thì ghi dấu rồi đi tiếp.
            ok, ly_do, bai = mc.cap_nhat.chay_buoc_kiem(commit, commit)
            if not ok:
                return _ket_thuc('kiem-hong', commit, ma, dang, lan, ly_do, bai)
            mc.cap_nhat.ghi_dau_kiem(BOOT_HEAD)
        ma_thoat, qua_gio = _chay_phat_hanh()
    finally:
        mc.cap_nhat.updating.release()
    co, ph = _phieu()
    phieu_sau = (ph['phien_ban'] if ph else -1) if co else None
    bam_khop = _bam_khop(ph) if ph and phieu_sau == ma else None
    kq = mien.ket_qua_phat_hanh(ma_thoat, qua_gio, ma, phieu_sau, bam_khop)
    buoc = ('quá %d giây' % HAN_PHAT_HANH) if qua_gio else ('bước phát hành, mã thoát %s' % ma_thoat if ma_thoat else '')
    return _ket_thuc(kq, commit, ma, dang, lan if kq in mien.TPH_HONG_DA_CHAY else 0, buoc)
