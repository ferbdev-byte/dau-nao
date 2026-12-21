# -*- coding: utf-8 -*-
"""Tự phát hành Bàn Việc sau lượt tự cập nhật: máy chủ đã khởi động bằng đúng commit có dấu kiểm đạt, bản Bàn Việc trong mã lớn hơn
bản đang phát hành, thì chạy cong-cu/phat-hanh.py --tu-dong (dựng, thử, đặt, làm gói) rồi tự băm lại Tram.exe đã đặt để xác minh.
Thứ tự xét và mã kết quả: specs/015-tu-phat-hanh/plan.md mục A2, data-model.md mục 2, contracts/phat-hanh-tu-dong.md.
Quy tắc thuần nằm trong mien (xet_tu_phat_hanh, ket_qua_phat_hanh, tu_phat_hanh_can_de_y); ở đây chỉ đụng đĩa, git và tiến trình con.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, notify, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (git, khoá updating, dấu kiểm của mc.cap_nhat; sao lưu đang chạy của mc.sao_luu)
from thienkhu import so_phat_hanh as sph  # noqa: E402  (B26: sổ lượt thử, sổ riêng, chỗ giữ bản đang thử)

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
# Tệp cài cho máy mới, sổ của nó, gói zip cũ (specs/020-b12-mot-tep-cai: contracts/hang-so.md mục 2, 7, 9). Mọi chỗ đọc chỉ qua ba hằng này.
TEP_CAI = os.path.join(mc.cap_nhat.REPO, 'app', 'Cai-Ban-Viec.exe')
SO_TEP_CAI = os.path.join(mc.cap_nhat.REPO, 'app', 'Cai-Ban-Viec.json')
# B48: tệp cài của bản đang thử (phat-hanh.py --giu-thu làm), chỉ để gửi link cho bàn thử cài lần đầu
TEP_CAI_THU = os.path.join(mc.cap_nhat.REPO, 'app', 'Cai-Ban-Viec-thu.exe')
SO_TEP_CAI_THU = os.path.join(mc.cap_nhat.REPO, 'app', 'Cai-Ban-Viec-thu.json')
ZIP_CU = os.path.join(mc.cap_nhat.REPO, 'app', 'BanViec-*.zip')       # mẫu glob: không viết tên công ty vào mã
SO_TEP_CAI_TOI_DA = 4096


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
    """Đọc Nhat-ky\\tu-phat-hanh.json vào TPH và snap['tu_phat_hanh'] (tệp hỏng hay vắng thì rỗng) qua doc_json, sổ hỏng thì lấy .bak.
    server.py gọi sau bước phục hồi; nạp mô-đun không đọc sổ: bản máy chủ thứ hai không giữ được cổng thì không mở tệp nào của Nhat-ky."""
    p = os.path.join(LOG_DIR, TT_TEP)
    try:
        d, _ = gat.doc_json(p, mac_dinh={})
    except OSError:
        d = {}
    d = d if isinstance(d, dict) else {}
    TPH['luot'], TPH['phat'] = _sach(d.get('luot')), _sach(d.get('phat'))
    _dang_len()


def _luu():
    _dang_len()
    p = os.path.join(LOG_DIR, TT_TEP)
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        gat.ghi_json(p, {'luot': TPH['luot'], 'phat': TPH['phat']}, bak=True, ma_hoa='utf-8', ensure_ascii=False)
    except OSError:
        logerr()



CAU_HINH_TOI_DA = 256 * 1024
_CAU_HINH = ((lambda: CONF_KHO, 'cau-hinh.json trong kho'), (lambda: os.path.join(CONF_DIR, 'cau-hinh.json'), 'cau-hinh.json trong %APPDATA%\\TrungTam'))


def _doc_cau_hinh(p):
    """Một tệp cấu hình: {} khi vắng; None khi có mà không đọc được thành đối tượng JSON (viết sai, quá cỡ, không mở được).
    Không dùng load_conf ở đây: load_conf coi tệp hỏng như không có, khoá tắt của chủ sẽ mất tác dụng (review cuối vòng 1, N1)."""
    if not os.path.exists(p):
        return {}
    try:
        with open(p, 'rb') as f:
            b = f.read(CAU_HINH_TOI_DA + 1)
        c = json.loads(b.decode('utf-8-sig')) if len(b) <= CAU_HINH_TOI_DA else None
        return c if isinstance(c, dict) else None
    except (OSError, ValueError):
        return None


def ly_do_tat():
    """Lý do tự phát hành đang tắt ở lượt này ('' khi bật). Khoá tu_phat_hanh_ban_viec đọc lại mỗi lượt; "0", 0, false là tắt, mặc định bật.
    Tệp cấu hình có mà viết sai thì coi là tắt: chủ có thể đã ghi khoá tắt vào đó."""
    if not mc.cap_nhat.AUTO_UPDATE:
        return 'tự cập nhật đang tắt'
    gop = {}
    for duong, ten in _CAU_HINH:
        c = _doc_cau_hinh(duong())
        if c is None:
            return '%s viết sai, không đọc được; sửa tệp rồi máy chủ tự xét lại' % ten
        gop.update(c)
    if str(gop.get('tu_phat_hanh_ban_viec', True)).strip().lower() in ('0', 'false'):
        return 'khoá tu_phat_hanh_ban_viec tắt'
    return ''


def tu_phat_hanh_bat():
    """Bật khi tự cập nhật bật, các tệp cấu hình đọc được, và khoá tu_phat_hanh_ban_viec không phải "0", 0, false."""
    return not ly_do_tat()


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


def _bam_tep(duong):
    """SHA-256 hex thường của một tệp; None khi không đọc được (một hàm băm chung với bộ chuyển sổ phát hành)."""
    return sph.bam_tep(duong)


def _bam_khop(ph):
    """True khi SHA-256 của Tram.exe ở chỗ phát hành trùng phiếu; False khi lệch; None khi không băm được."""
    h = _bam_tep(os.path.join(PH_DIR, 'Tram.exe'))
    try:
        return None if h is None else h == ph['sha256']
    except (KeyError, TypeError):
        return None


def _chu(d):
    """Lời nhật ký cho một kết quả: lời Cần để ý của kết quả đó nếu có, không thì câu riêng."""
    kq, ban = d['kq'], ('Bàn Việc %s' % mien.ban_chu(d['ma'])) if d.get('ma') else 'Bàn Việc'
    c = (' (commit %s)' % d['commit']) if d.get('commit') else ''
    if kq == 'da-phat-hanh':
        return 'Máy chủ đã tự phát hành %s%s: Tram.exe đã đặt trùng mã băm trong phiếu, máy nhân sự tự lên bản này.' % (ban, c)
    if kq == 'tat':
        return 'Tự phát hành Bàn Việc đang tắt: %s.' % (d.get('buoc') or 'khoá tu_phat_hanh_ban_viec hay tự cập nhật đang tắt')
    if kq == 'da-khop':
        return '%s ở chỗ phát hành đã khớp mã băm với phiếu trở lại.' % ban
    if kq == 'tep-cai-dat':
        return 'Máy chủ đã làm lại tệp cài cho máy mới từ %s%s đang phát hành.' % (ban, c)
    if kq == 'giu-xong':                # buoc của kết quả này là tên bàn thử
        return '%s đã dựng và thử, đang đưa tới bàn thử %s trước; đủ 24 giờ ổn mới tới mọi bàn.' % (ban, d.get('buoc') or '?')
    W = mien.tu_phat_hanh_can_de_y({'luot': d, 'phat': d})
    return W[0]['text'] if W else '%s%s: %s.' % (ban, c, kq)


def _ket_thuc(kq, commit, ma, dang, lan=0, buoc='', bai=()):
    """Ghi kết quả lượt (và lần phát hành nếu thuộc nhóm phát hành), lưu tệp, báo khi (commit, bản, kết quả) đổi (U1)."""
    d = _sach({'commit': commit, 'ma': ma, 'dang': dang, 'kq': kq, 'lan': lan, 'luc': time.time(), 'buoc': buoc, 'bai': list(bai)})
    cu = TPH['luot']
    doi = (cu.get('commit'), cu.get('ma'), cu.get('kq')) != (d['commit'], d['ma'], d['kq']) or (kq == 'tat' and cu.get('buoc') != d['buoc'])
    TPH['luot'] = d
    if kq in mien.TPH_PHAT:
        TPH['phat'] = dict(d)
    _luu()
    if doi and kq != 'khong-can':
        emit('update', _chu(d))
        if kq not in ('tat', 'tep-cai-dat'):                            # tep-cai-dat: chỉ một dòng nhật ký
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


def _doc_so_tep_cai(thu=False):
    """(sổ tệp cài đã đọc hay None, cỡ thật của TEP_CAI hay None khi không có). Đọc sổ tối đa SO_TEP_CAI_TOI_DA byte.
    thu: tệp cài và sổ của bản đang thử (TEP_CAI_THU, SO_TEP_CAI_THU)."""
    tep, so_p = (TEP_CAI_THU, SO_TEP_CAI_THU) if thu else (TEP_CAI, SO_TEP_CAI)
    try:
        with open(so_p, 'rb') as f:
            b = f.read(SO_TEP_CAI_TOI_DA + 1)
        so = json.loads(b.decode('utf-8')) if len(b) <= SO_TEP_CAI_TOI_DA else None
    except (OSError, ValueError, RecursionError):      # JSON lồng quá sâu ra RecursionError, không phải ValueError: coi là sổ hỏng
        so = None
    try:
        co_that = os.path.getsize(tep) if os.path.isfile(tep) else None
    except OSError:
        co_that = None
    return so, co_that


def _tep_cai_lech(ph):
    """True khi tệp cài cho máy mới vắng hay lệch sổ, lệch phiếu ph (data-model mục 6).
    Hết lý do rẻ thì băm TEP_CAI và so với sha256 của sổ: cùng cỡ không đủ, không băm được là lệch (contracts mục 7 bản 5)."""
    so, co_that = _doc_so_tep_cai()
    return mien.tep_cai_lech(so, co_that is not None, co_that, ph.get('sha256'), lambda: _bam_tep(TEP_CAI))


def _buoc_tep_cai(ma_thoat, qua_gio, nguon_khop=True, ly=''):
    """'tep-cai:<trạng thái>; <lý do>' theo tệp có thật sau lượt (contracts mục 9), tối đa 80 ký tự: lý do không mất (U16).
    Chỉ gọi trên đường hỏng; có tệp thì 'co' chỉ khi tệp nguyên theo mã băm sổ, không thì 'chua-xac-minh' (bản 6)."""
    so, co_that = _doc_so_tep_cai()
    tt = mien.trang_thai_tep_cai(co_that is not None, bool(glob.glob(ZIP_CU)),
                                 mien.tep_cai_nguyen(so, co_that, lambda: _bam_tep(TEP_CAI)))
    ly = ly or (('quá %d giây' % HAN_PHAT_HANH) if qua_gio else 'mã trên máy chủ đổi trong lúc làm' if not nguon_khop
                else 'không chạy được' if ma_thoat is None else 'tệp cài vẫn lệch sổ sau khi làm' if ma_thoat == 0
                else 'mã thoát %s' % ma_thoat)
    return ('tep-cai:%s; %s' % (tt, ly))[:80]


def _bam_ban():
    """Mã băm phiếu và Tram.exe ở chỗ phát hành (None cho tệp không đọc được): lượt chỉ làm lại tệp cài chỉ được đọc hai tệp này (U2)."""
    return tuple(_bam_tep(os.path.join(PH_DIR, t)) for t in ('phien-ban.json', 'Tram.exe'))


_VIEC = {'--chi-tep-cai': 'Làm lại tệp cài cho máy mới', '--giu-thu': 'Dựng bản Bàn Việc để đưa tới bàn thử',
         '--mo-ban-thu': 'Mở bản đang thử cho mọi bàn'}


def _chay_phat_hanh(co=()):
    """Chạy phat-hanh.py --tu-dong kèm đúng một cờ của _VIEC hay không cờ nào (--chi-tep-cai: contracts mục 8 của B12; --giu-thu,
    --mo-ban-thu: B26); trả về (mã thoát hay None, quá giờ). Đầu ra vào Nhat-ky\\tu-phat-hanh.log, che bí mật."""
    py = os.path.join(os.path.dirname(sys.executable), 'python.exe')
    py = py if os.path.exists(py) else sys.executable
    goc = mc.cap_nhat.REPO
    co = [c for c in co if c in _VIEC][:1]
    cmd = [py, os.path.join(goc, 'cong-cu', 'phat-hanh.py'), '--kho', KHO, '--tu-dong'] + co   # không bao giờ --dat-ngay, --khong-thu
    so = None
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        so = open(os.path.join(LOG_DIR, SO_LOG), 'wb')
        so.write(('%s lúc %s\n' % (_VIEC[co[0]] if co else 'Tự phát hành Bàn Việc',
                                    time.strftime('%d/%m/%Y %H:%M:%S'))).encode('utf-8'))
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


def _bao_mot_lan(khoa, chu):
    """Lời nhật ký cho một lý do bỏ lượt: mỗi khoá chỉ báo một lần mỗi lần máy chủ chạy."""
    if khoa not in _HEAD_DA_BAO:
        _HEAD_DA_BAO.add(khoa)
        emit('update', chu)


def _nguon_lech():
    """'' khi HEAD trên đĩa vẫn là BOOT_HEAD và cây làm việc sạch (không tính tệp chưa theo dõi); không thì lời ngắn nói lệch gì."""
    try:
        c, head = mc.cap_nhat.git('rev-parse', 'HEAD')
        if c != 0 or head != BOOT_HEAD:
            return 'đổi sang commit khác'
        c, ban = mc.cap_nhat.git('status', '--porcelain', '--untracked-files=no')
        if c != 0 or ban:
            return 'có sửa đổi chưa lưu vào git'
        return ''
    except Exception:
        logerr()
        return 'không đọc được trạng thái git'


# ---------- B26: phát hành thử theo bàn (specs/026-b26-phat-hanh-thu-theo-ban/contracts/phat-hanh-thu.md mục 1-2) ----------
DANH_THUC = []                                       # hàm đánh thức phòng phát hành thử (may_chu/phong.py gắn) khi lượt thử đổi
_NEN = lambda f: threading.Thread(target=f, daemon=True).start()     # noqa: E731  (bài kiểm thay bằng chạy ngay)
_BAN = 'Máy chủ đang cập nhật, phát hành hay sao lưu; thử lại sau ít phút.'


def _danh_thuc():
    for f in list(DANH_THUC):
        try:
            f()
        except Exception:
            logerr()


def thu_truoc_bat():
    """B67: khoá thu_truoc_khi_phat (mặc định tắt: phát thẳng tới mọi bàn, không qua bàn thử)."""
    return mien.thu_truoc_bat(dict(load_conf(CONF_KHO), **load_conf()).get('thu_truoc_khi_phat'))


def chon_ban_thu():
    """(tên bàn thử hay None, lời cảnh báo): khoá ban_thu_phat_hanh, không thì bàn thí điểm đầu tiên của drive_chi_ban (mien.chon_ban_thu).
    Khoá thu_truoc_khi_phat tắt (mặc định, B67): không có bàn thử, không cảnh báo."""
    c = dict(load_conf(CONF_KHO), **load_conf())
    if not mien.thu_truoc_bat(c.get('thu_truoc_khi_phat')):
        return None, ''
    with lock:
        ds = [u.get('name') for u in snap.get('staff_base') or []]
    return mien.chon_ban_thu(c.get('ban_thu_phat_hanh'), c.get('drive_chi_ban'), ds, mc.doi_may.DOI_NGUOI)


def _thay_luot(ma, thu_truoc=True):
    """Lượt thử của bản cũ hơn bản trong mã, chưa kết thúc (không đang mở): kết thúc thay-bang-ban-moi, một dòng nhật ký, đánh thức phòng.
    thu_truoc False (B67): kết thúc mọi lượt chưa xong (ly_do phat-thang) để lượt này phát thẳng bản trong mã tới mọi bàn."""
    def sua(d):
        if (d.get('tt') in mien.LT_CHUA_XONG and d.get('tt') != 'dang-mo' and type(d.get('ban')) is int
                and (d['ban'] < ma or not thu_truoc)):
            return dict(d, tt='thay-bang-ban-moi', ly_do='ban-moi-hon' if thu_truoc else 'phat-thang', xong_luc=time.time())
        return None
    moi, _ = sph.sua_luot(KHO, sua)
    if moi and moi.get('tt') == 'thay-bang-ban-moi' and moi.get('ly_do') in ('ban-moi-hon', 'phat-thang'):
        emit('update', ('Lượt thử Bàn Việc %s kết thúc: mã trên máy chủ đã có %s mới hơn.' % (mien.ban_chu(moi['ban']), mien.ban_chu(ma)))
             if moi['ly_do'] == 'ban-moi-hon' else
             'Lượt thử Bàn Việc %s kết thúc: máy chủ thôi thử trước, phát thẳng %s tới mọi bàn.' % (mien.ban_chu(moi['ban']), mien.ban_chu(ma)))
        _danh_thuc()


def dat_lai(ban=None):
    """Đặt bản đang thử ở chỗ giữ vào hộp thư bàn thử (hay bàn ban: B55 ban_thu_them) rồi băm bản vừa đặt (CHK009): 'vua-dat', 'da-dung'
    (đã có đúng bản), 'lech' (chỗ giữ hay bản vừa đặt lệch mã băm sổ), 'loi' (không có lượt, không ghi được)."""
    luot, _ = sph.doc_luot_may_chu(KHO)
    if not luot or luot.get('tt') not in mien.LT_CHUA_XONG:
        return 'loi'
    ban = ban or luot['ban_thu']
    pg, giu = sph.doc_giu(KHO), os.path.join(sph.cho_giu(KHO), 'Tram.exe')
    if not pg or pg['phien_ban'] != luot['ban'] or pg['sha256'] != luot['sha256'] or _bam_tep(giu) != luot['sha256']:
        return 'lech'
    try:
        moi = hop_thu.dat_ban_moi(KHO, ban, sph.cho_giu(KHO), pg)
    except OSError:
        logerr()
        return 'loi'
    if hop_thu.bam_cap_nhat(KHO, ban) != luot['sha256']:
        return 'lech'
    return 'vua-dat' if moi else 'da-dung'


def _sau_giu(ma_thoat, qua_gio, nguon_khop, commit, ma, dang, lan, ban_thu):
    """Sau phat-hanh.py --giu-thu: xác minh chỗ giữ, ghi kết quả lượt; giu-xong thì tạo lượt thử, đặt cho bàn thử, đánh thức phòng."""
    pg = sph.doc_giu(KHO)
    h = _bam_tep(os.path.join(sph.cho_giu(KHO), 'Tram.exe'))
    kq = mien.ket_qua_giu(ma_thoat, qua_gio, bool(pg and pg['phien_ban'] == ma and h == pg['sha256']), nguon_khop)
    if kq == 'giu-xong':
        moi = mien.luot_thu_moi(ma, commit, h, pg['size'], ban_thu, time.time())
        sph.sua_luot(KHO, lambda d: moi)
        buoc = ban_thu                  # lời giu-xong của _chu đọc tên bàn thử ở đây
    else:
        buoc = ('quá %d giây' % HAN_PHAT_HANH) if qua_gio else ('bước giữ bản để thử, mã thoát %s' % ma_thoat if ma_thoat else '')
    d = _ket_thuc(kq, commit, ma, dang, lan if kq in mien.TPH_HONG_DA_CHAY else 0, buoc)
    if kq == 'giu-xong':
        kq_dat = dat_lai()
        sph.sua_luot(KHO, lambda l: mien.luot_thu_dat(l, kq_dat, time.time()) if l.get('ban') == ma else None)
        _danh_thuc()
    return d


def mo_ban_thu(ban, g, ly_do):
    """Mở bản đang thử cho mọi bàn (lệnh "Mở cho mọi bàn ngay" hay tự mở). Dưới khoá sổ: mã lượt (ban, g) phải trùng sổ, lượt chưa kết thúc,
    bản trong mã đúng bằng ban (analyze I1); rồi đặt dang-mo và chạy phat-hanh.py --mo-ban-thu ở luồng nền, giữ khoá cập nhật tới khi xong.
    Máy chủ tự băm Chung rồi mới ghi da-mo (hay dung-bam)."""
    if mc.sao_luu.THU_KHO.ban() or not mc.cap_nhat.updating.acquire(blocking=False):
        return {'error': _BAN}
    ra = {}

    def sua(d):
        if not d or d.get('ban') != ban or int(d.get('giu_luc') or 0) != g or d.get('tt') not in mien.LT_CHUA_XONG or d.get('tt') == 'dang-mo':
            ra['loi'] = 'Lượt thử %s không còn (sổ đang ở %s); xem thẻ mới.' % (
                mien.ban_chu(ban), ('%s, %s' % (mien.ban_chu(d.get('ban')), d.get('tt'))) if d else 'không có lượt thử')
            return None
        m = _ban_trong_ma()
        if m != ban:
            if type(m) is int and m > ban:
                ra['loi'] = ('Mã trên máy chủ đã là %s: %s không mở được; lượt thử %s bắt đầu ở lượt tự phát hành kế (khi tự phát '
                             'hành đang bật; đang tắt thì chưa có lượt mới tới khi bật lại).' % (mien.ban_chu(m), mien.ban_chu(ban), mien.ban_chu(m)))
                return dict(d, tt='thay-bang-ban-moi', ly_do='ban-moi-hon', xong_luc=time.time())
            ra['loi'] = 'Bản trong mã trên máy chủ không đọc được hay cũ hơn %s: chưa mở, lượt thử dừng chờ người xem.' % mien.ban_chu(ban)
            return dict(d, tt='dung-bam', ly_do='mo-hong')
        sph._MO['tai_cho'] = True
        ra['luot'] = dict(d, tt='dang-mo', ly_do=ly_do)
        return ra['luot']
    try:
        _, nguon = sph.sua_luot(KHO, sua)
        if nguon == 'hong':
            ra['loi'] = 'Sổ lượt thử hỏng: không mở được; xem mục Cần để ý.'
    except Exception:
        sph._MO['tai_cho'] = False
        mc.cap_nhat.updating.release()
        raise
    if 'loi' in ra:
        sph._MO['tai_cho'] = False
        mc.cap_nhat.updating.release()
        emit('update', 'Lệnh mở Bàn Việc %s cho mọi bàn không làm: %s' % (mien.ban_chu(ban), ra['loi']))
        return {'error': ra['loi'], 'hoi_ngay': True}
    _NEN(lambda: _mo_nen(ra['luot']))
    return {'msg': 'Đang mở Bàn Việc %s cho mọi bàn; thẻ phòng đổi khi xong.' % mien.ban_chu(ban), 'hoi_ngay': True}


def _mo_nen(luot):
    """Luồng nền của mo_ban_thu: chạy --mo-ban-thu, tự băm Chung so sổ, ghi da-mo (mã 16: da-mo, tệp cài chưa làm lại) hay dung-bam."""
    ok, ma_thoat = False, None
    try:
        ma_thoat, qua_gio = _chay_phat_hanh(['--mo-ban-thu'])
        p = hop_thu.ban_phat_hanh(PH_DIR)
        ok = (ma_thoat in (0, 16) and not qua_gio and p is not None and p['phien_ban'] == luot['ban'] and p['sha256'] == luot['sha256']
              and _bam_tep(os.path.join(PH_DIR, 'Tram.exe')) == luot['sha256'])

        def sua(d):
            if d.get('tt') != 'dang-mo' or d.get('ban') != luot['ban'] or d.get('giu_luc') != luot['giu_luc']:
                return None
            if ok:
                return dict(d, tt='da-mo', ly_do='mo-tep-cai-hong' if ma_thoat == 16 else d['ly_do'], xong_luc=time.time())
            return dict(d, tt='dung-bam', ly_do='mo-hong')
        sph.sua_luot(KHO, sua)
    except Exception:
        logerr()
    finally:
        sph._MO['tai_cho'] = False
        mc.cap_nhat.updating.release()
    emit('update', ('Máy chủ đã mở Bàn Việc %s cho mọi bàn.' % mien.ban_chu(luot['ban'])) if ok else
         'Mở Bàn Việc %s cho mọi bàn chưa được (mã thoát %s): bản đang phát hành giữ nguyên chỗ cũ, lượt thử dừng chờ người xem.'
         % (mien.ban_chu(luot['ban']), ma_thoat))
    _danh_thuc()


def quan_sat(now):
    """Một lần quan sát bàn thử của lượt chưa kết thúc (data-model mục 3), hay None khi không có lượt. Chỉ đọc; chỗ giữ chỉ băm khi sắp mở."""
    luot, _ = sph.doc_luot_may_chu(KHO)
    if not luot or luot.get('tt') not in mien.LT_CHUA_XONG:
        return None
    base = os.path.join(KHO, 'Nhan-vien', luot['ban_thu'], hop_thu.TEN)
    m = hop_thu.may_nay(base, now)
    so, _ = sph.doc_so(KHO)
    ch, pg, hd = hop_thu.ban_phat_hanh(PH_DIR), sph.doc_giu(KHO), hop_thu.phieu_cap_nhat(KHO, luot['ban_thu'])
    giu_khop = bool(pg and pg['phien_ban'] == luot['ban'] and pg['sha256'] == luot['sha256'])
    if giu_khop and luot['tt'] == 'dang-thu' and luot['on'] + mien.QS_TOI_DA >= mien.THU_GIAY:
        giu_khop = _bam_tep(os.path.join(sph.cho_giu(KHO), 'Tram.exe')) == luot['sha256']
    qv = hop_thu.may_nay_quay_ve(base, now) if m else None                  # cách còn mới, chỉ khi bàn thử sống (B27, FR-021)
    return {'song': m is not None, 'luc': m['luc'] if m else None, 'ban': m['ban'] if m else 0, 'quay_ve_tu': qv['tu'] if qv else None,
            'van_de': [x['ma'] for x in m['van_de']] if m else [], 'cu': hop_thu.may_nay(base, now, cho_cu=True),
            'chung': ch['phien_ban'] if ch else None, 'so_rieng': (so['phien_ban'], so['nguon'], so['luc']) if so else None,
            'giu_khop': giu_khop, 'hop_thu_dung': bool(hd and hd['phien_ban'] == luot['ban'] and hd['sha256'] == luot['sha256']),
            'cho_mo': bool(m) and hop_thu.may_nay_cho_mo(base, now)}


def kiem_so():
    """Sổ riêng so với phiếu và Tram.exe của Chung (mien.so_rieng_xet); sổ vắng mà Chung khớp phiếu thì nhận lần đầu."""
    kq = _nhan_lan_dau()
    return sph.kiem_chung(KHO)[0] if kq == 'khop' else kq


def _nhan_lan_dau():
    """sph.nhan_lan_dau, và một dòng nhật ký khi vừa tạo sổ riêng (FR-021: cả đường phòng lẫn đường lượt tự phát hành)."""
    kq = sph.nhan_lan_dau(KHO)
    if kq == 'nhan-lan-dau':
        p = hop_thu.ban_phat_hanh(PH_DIR)
        emit('update', 'Máy chủ nhận %s đang có trong thư mục Chung vào sổ riêng (lần đầu, chưa đối chiếu được với lần phát trước).'
             % (mien.ban_chu(p['phien_ban']) if p else 'bản ?'))
    return kq


def tep_cai_lech_chung():
    """Tệp cài cho máy mới lệch bản đang phát hành ở Chung (đường B19 sẵn có); không có phiếu thì không xét."""
    ph = hop_thu.ban_phat_hanh(PH_DIR)
    return bool(ph) and _tep_cai_lech(ph)


def can_thu_lai():
    """B138c: lượt gần nhất hỏng (kiểm hỏng, dựng hỏng...) trên một commit khác commit máy chủ đang chạy: có mã mới, nên xét lại ngay."""
    l = TPH['luot']
    return bool(BOOT_HEAD) and l.get('kq') in mien.TPH_HONG_DA_CHAY and l.get('commit') != BOOT_HEAD[:7]


def tu_phat_hanh(u):
    """Một lượt xét tự phát hành Bàn Việc, gọi từ mc.cap_nhat.update_tick khi không có bản mới trên main. u: kết quả update_check.
    Lượt bị bỏ (git chưa sạch, sao lưu đang chạy, khoá bận, đủ lượt) thì không ghi gì, không báo."""
    tat = ly_do_tat()
    if tat:
        return _ket_thuc('tat', (BOOT_HEAD or '')[:7], None, None, buoc=tat)
    if not (u.get('ok') and u.get('branch') == 'main' and not u.get('dirty') and not u.get('behind')) or not BOOT_HEAD:
        return None
    c, head = mc.cap_nhat.git('rev-parse', 'HEAD')
    if c != 0 or head != BOOT_HEAD:
        if c == 0 and head:
            _bao_mot_lan(head, 'Mã trên đĩa đã đổi sau khi máy chủ khởi động; chờ khởi động lại mới tự phát hành Bàn Việc.')
        return None
    c, goc = mc.cap_nhat.git('rev-parse', 'origin/main')
    if c != 0 or goc != BOOT_HEAD:     # N3: commit chỉ có trên máy host (chưa qua PR, CI) không bao giờ tới máy nhân sự
        _bao_mot_lan('goc:' + BOOT_HEAD, 'Commit máy chủ đang chạy không trùng origin/main (có commit tạo tại chỗ trên máy host): '
                     'không tự phát hành Bàn Việc từ mã chưa qua PR.')
        return None
    commit = BOOT_HEAD[:7]
    _xet_da_khop()                      # N1: trước bước 3, không phụ thuộc kết quả của nó
    ma = _ban_trong_ma()
    co, ph = _phieu()
    dang = (ph['phien_ban'] if ph else None) if co else 0
    # B26: lượt thử đang chạy quyết trước (sổ hỏng: không đặt gì vào Chung, không tạo lượt mới; đang thử hay đã thôi đúng bản này: bỏ lượt)
    luot, nguon_luot = sph.doc_luot_may_chu(KHO)
    thu = thu_truoc_bat()
    x = mien.xet_luot_thu(ma, luot, nguon_luot, thu)
    if x in ('bo-qua', 'so-hong'):
        return None
    if x == 'thay':
        _thay_luot(ma, thu)
    ban_thu = chon_ban_thu()[0]
    kq = mien.xet_tu_phat_hanh(ma, dang)
    # Bản đã phát hành mà tệp cài cho máy mới vắng hay lệch: lượt chỉ làm lại tệp cài, qua đúng các rào của lượt thường (R16, U4).
    # Không vào khi Tram.exe lệch phiếu hay lần phát hành gần nhất cần người xem (phat-do, bam-lech, nguon-lech, và cả tep-cai-cham-ban:
    # mục CAO đó không tính lượt, không tự hết, nên vào lại sẽ chạy mỗi lượt); _tep_cai_lech xét trước _bam_khop (tệp cài khớp
    # thì không băm Tram.exe); nó chỉ băm tệp cài khi hết lý do rẻ.
    chi_tep_cai = (kq == 'khong-can' and ma == dang and ph is not None
                   and TPH['phat'].get('kq') not in ('phat-do', 'bam-lech', 'nguon-lech', 'tep-cai-cham-ban')
                   and _tep_cai_lech(ph) and _bam_khop(ph) is True)
    if (kq == 'khong-can' and not chi_tep_cai and ph is not None and ma == dang and TPH['phat'].get('kq') == 'goi-hong'
            and TPH['phat'].get('ma') == ma and not _tep_cai_lech(ph)):
        TPH['phat'] = dict(TPH['phat'], kq='da-phat-hanh', luc=time.time())   # S3: tệp cài đã khớp phiếu bằng đường khác, mục goi-hong hết
    if kq != 'di-tiep' and not chi_tep_cai:
        return _ket_thuc(kq, commit, ma, dang)
    cu = TPH['luot']
    # Nhánh tệp cài tính cả lượt đạt: đạt rồi lại lệch (tệp bị cách ly, sổ hỏng) thì một commit cũng chỉ dựng tối đa 3 lần (N1).
    dem = mien.TPH_HONG_DA_CHAY + (('tep-cai-dat',) if chi_tep_cai else ())
    # S1: nhánh chỉ đếm lượt của chính nó (luôn ghi dang == ma), không đếm lượt phát hành thường đã hỏng của cùng bản (dang < ma).
    cung = cu.get('commit') == commit and cu.get('ma') == ma and cu.get('kq') in dem and (not chi_tep_cai or cu.get('dang') == ma)
    if cung and cu.get('lan', 0) >= mien.TPH_LAN_TOI_DA:
        if cu.get('kq') == 'tep-cai-dat':   # hết lượt sau những lần đạt mà vẫn lệch lại: thôi và báo một lần
            return _ket_thuc('tep-cai-hong', commit, ma, dang, cu['lan'],
                             _buoc_tep_cai(0, False, ly='tệp cài lại lệch sau %d lần làm' % mien.TPH_LAN_TOI_DA))
        return None
    lan = (cu.get('lan', 0) if cung else 0) + 1
    if mc.sao_luu.THU_KHO.ban():
        return None
    if not mc.cap_nhat.updating.acquire(blocking=False):
        return None
    try:
        co_dau = mc.cap_nhat.doc_dau_kiem() == BOOT_HEAD
        if not co_dau:
            # ca mồi: commit đang chạy chưa có dấu kiểm đạt (lượt cập nhật của bản cũ, tự về main, git pull tay): chạy lại đúng ba bước kiểm.
            # Hỏng thì không phát hành và không kéo lùi mã; đạt thì ghi dấu rồi đi tiếp.
            ok, ly_do, bai = mc.cap_nhat.chay_buoc_kiem(commit, commit)
            if not ok:
                return _ket_thuc('kiem-hong', commit, ma, dang, lan, ly_do, bai)
        lech = _nguon_lech()            # C2: mã trên đĩa đổi trong lúc kiểm hay lúc chờ thì bỏ lượt: không ghi dấu, không gọi tiến trình con
        if lech:
            _bao_mot_lan('nguon:%s:%s' % (BOOT_HEAD, lech), 'Mã trên máy chủ %s trong lúc chuẩn bị tự phát hành Bàn Việc: bỏ lượt này, '
                         'chưa ghi dấu kiểm, chưa phát hành.' % lech)
            return None
        if not co_dau:
            mc.cap_nhat.ghi_dau_kiem(BOOT_HEAD)
        if not chi_tep_cai:
            _nhan_lan_dau()             # sổ riêng vắng mà Chung khớp phiếu: nhận trước khi thử từ bản đó
        ban_truoc = _bam_ban() if chi_tep_cai else None
        ma_thoat, qua_gio = _chay_phat_hanh(['--chi-tep-cai'] if chi_tep_cai else ['--giu-thu'] if ban_thu else [])
        nguon_khop = not _nguon_lech()  # xét lại sau khi tiến trình con dừng: lệch thì bản đã đặt chưa xác minh được nguồn
    finally:
        mc.cap_nhat.updating.release()
    if ban_thu and not chi_tep_cai:
        return _sau_giu(ma_thoat, qua_gio, nguon_khop, commit, ma, dang, lan, ban_thu)
    if chi_tep_cai:
        kq = mien.ket_qua_tep_cai(ma_thoat, qua_gio, nguon_khop, _bam_ban() != ban_truoc, _tep_cai_lech(ph))
        if kq == 'tep-cai-dat':
            if TPH['phat'].get('kq') == 'goi-hong':     # như _xet_da_khop: lần phát hành nay đủ cả tệp cài, Cần để ý tự hết
                TPH['phat'] = dict(TPH['phat'], kq='da-phat-hanh', luc=time.time())
            return _ket_thuc(kq, commit, ma, dang, lan)
        return _ket_thuc(kq, commit, ma, dang, lan if kq in mien.TPH_HONG_DA_CHAY else 0, _buoc_tep_cai(ma_thoat, qua_gio, nguon_khop))
    co, ph = _phieu()
    phieu_sau = (ph['phien_ban'] if ph else -1) if co else None
    bam_khop = _bam_khop(ph) if ph and phieu_sau == ma else None
    kq = mien.ket_qua_phat_hanh(ma_thoat, qua_gio, ma, phieu_sau, bam_khop, nguon_khop)
    if kq == 'goi-hong':
        buoc = _buoc_tep_cai(ma_thoat, qua_gio)
    else:
        buoc = ('quá %d giây' % HAN_PHAT_HANH) if qua_gio else ('bước phát hành, mã thoát %s' % ma_thoat if ma_thoat else '')
    return _ket_thuc(kq, commit, ma, dang, lan if kq in mien.TPH_HONG_DA_CHAY else 0, buoc)
