# -*- coding: utf-8 -*-
"""Kênh bàn qua mạng nội bộ (B44): thay Syncthing chở hộp thư, Chung\\Claude và Tai-lieu-nhan giữa máy chủ và Bàn Việc.

- Cổng riêng (mặc định 8770, không bao giờ là cổng điều hành), HTTPS với chứng chỉ tự ký máy chủ tạo lần đầu; Bàn Việc ghim mã băm.
- Tắt mặc định: chỉ chạy khi người điều hành đặt "kenh_ban": "1" trong cau-hinh.json (và tự mở tường lửa cho cổng này).
- Chỉ địa chỉ nội bộ (mien.ip_noi_bo), kiểm trước khi bắt tay TLS; giới hạn tần suất mỗi địa chỉ; vào sai nhiều thì chặn một lúc.
- Bàn vào bằng mật khẩu Bàn Việc (tai_khoan.kiem) hay thẻ máy đã cấp; được một phiên ngắn (mien.KENH_PHIEN).
- Chỉ chở tin JSON và tệp hệ thống theo bảng bên được ghi (mien.kenh_duong): bàn không gửi được file người dùng, không ghi ra ngoài hộp thư.
- UDP cùng cổng: bàn hỏi "TIM-MAY-CHU 1", máy chủ trả tên máy, cổng và mã băm chứng chỉ.
- B51: GET /tai-ban-viec, /tai-ban-viec-thu trả tệp cài cho máy mới cài lần đầu (tai_ban_viec.tep_tai), không cần đăng nhập: thay link Drive.
Đặc tả ở docs/GIAO-THUC.md mục 22.
"""
import base64
import hashlib
import http.server
import secrets
import socket
import socketserver
import ssl

from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402
from thienkhu import chung_chi, kenh_tep, tai_khoan  # noqa: E402

KB_BAT = str(conf('kenh_ban', 'DAUNAO_KENH_BAN', '0')) == '1'
try:
    KB_CONG = int(conf('kenh_ban_cong', 'DAUNAO_KENH_BAN_CONG', mien.KENH_CONG))
except (TypeError, ValueError):
    KB_CONG = mien.KENH_CONG
KB_KHOA = os.path.join(CONF_DIR, 'kenh-ban.khoa')        # khoá riêng TLS: máy chủ tự tạo, ngoài kho, ngoài git
KB_CC = os.path.join(CONF_DIR, 'kenh-ban.crt')
KB_THE = os.path.join(LOG_DIR, 'kenh-the.json')          # mã băm thẻ máy của từng bàn (không có thẻ)
KB_HOI = b'TIM-MAY-CHU 1'
KB = {'chay': False, 'ma_cc': '', 'loi': '', 'ban': {}}   # ban: tên -> lần cuối nói chuyện
_PHIEN, _TOC, _SAI = {}, {}, {}
_lk = threading.Lock()
TOI_DA_THAN = {'/ban/gui': 8 * 1024 * 1024}             # các đường khác: 64 KB


def tinh_trang():
    """Phần cho /api/state: bật chưa, cổng, mã băm chứng chỉ để đối chiếu với bàn, bàn nào vừa nói chuyện. Không có khoá hay thẻ."""
    with _lk:
        return {'bat': KB_BAT, 'chay': KB['chay'], 'cong': KB_CONG, 'ma_cc': KB['ma_cc'], 'loi': KB['loi'], 'ban': dict(KB['ban'])}


def chung_chi_dung():
    """(đường chứng chỉ, đường khoá, mã băm). Chưa có thì tạo một lần và giữ mãi: đổi chứng chỉ là mọi bàn phải ghim lại."""
    if not (os.path.isfile(KB_CC) and os.path.isfile(KB_KHOA)):
        khoa, cc, _ = chung_chi.tao('kenh-ban')
        os.makedirs(CONF_DIR, exist_ok=True)
        gat.tao_moi(KB_KHOA, khoa, ma_hoa='ascii')
        gat.ghi_de(KB_CC, cc, ma_hoa='ascii')
    with open(KB_CC, encoding='ascii') as f:
        return KB_CC, KB_KHOA, chung_chi.ma_bam(chung_chi.der(f.read()))


def _ten_ban():
    return mc.ky_nang_tt.ten_ban()


def _goc_dir(ban, goc):
    if goc == 'hop':
        return os.path.join(KHO, 'Nhan-vien', ban, '_hop-thu')
    if goc == 'nhan':
        return os.path.join(KHO, 'Nhan-vien', ban, 'Tai-lieu-nhan')
    return os.path.join(KHO, 'Chung', 'Claude')


# ---------- thẻ máy và phiên ----------
def _doc_the():
    d = gat.doc_json(KB_THE, {'v': 1, 'ban': {}})[0]
    return d if isinstance(d, dict) and isinstance(d.get('ban'), dict) else {'v': 1, 'ban': {}}


def cap_the(ban, cap, now):
    """Thẻ máy mới cho bàn (chỉ trả về một lần); giữ mã băm, gắn với lần cấp tài khoản đang dùng. Mỗi bàn giữ tối đa 3 thẻ."""
    the = secrets.token_urlsafe(32)
    with _lk:
        d = _doc_the()
        ds = [x for x in d['ban'].get(ban, []) if isinstance(x, dict)][-2:]
        d['ban'][ban] = ds + [{'bam': hashlib.sha256(the.encode()).hexdigest(), 'cap': cap, 'luc': now}]
        gat.ghi_json(KB_THE, d, ma_hoa='utf-8', ensure_ascii=False)
    return the


def the_dung(ban, the, tk):
    """Thẻ còn dùng được: đúng bàn, đúng lần cấp tài khoản đang dùng (cấp lại mật khẩu là thẻ cũ hết hiệu lực)."""
    if not isinstance(the, str) or not 20 <= len(the) <= 100 or not tk or tk.get('khoa'):
        return False
    b = hashlib.sha256(the.encode()).hexdigest()
    return any(secrets.compare_digest(str(x.get('bam')), b) and x.get('cap') == tk.get('cap') for x in _doc_the()['ban'].get(ban, []) if isinstance(x, dict))


def mo_phien(ban, now):
    ma = secrets.token_urlsafe(32)
    with _lk:
        for k in [k for k, (_b, het) in _PHIEN.items() if het < now]:
            del _PHIEN[k]
        _PHIEN[ma] = (ban, now + mien.KENH_PHIEN)
    return ma


def ban_cua(ma, now):
    with _lk:
        x = _PHIEN.get(ma or '')
    return x[0] if x and x[1] >= now else None


# ---------- các việc ----------
def vao(ip, d, now):
    """Bàn vào: {ban, mat_khau, xin_the?} hay {ban, the}. Trả (mã HTTP, câu trả lời)."""
    ban = str(d.get('ban') or '')
    with _lk:
        bi_chan = not mien.cho_qua(dict(_SAI), ip, now, *mien.KENH_SAI)     # chép ra để chỉ xem, chưa tính lần này
    if bi_chan:
        return 429, {'error': 'Vào sai nhiều lần. Chờ vài phút rồi thử lại.'}
    tk = tai_khoan.moi_nhat(KHO, ban) if ban in _ten_ban() else None
    dung = tk and ((d.get('mat_khau') is not None and tai_khoan.kiem(KHO, ban, d.get('mat_khau'))) or the_dung(ban, d.get('the'), tk))
    if not dung:
        with _lk:
            mien.cho_qua(_SAI, ip, now, 10 ** 6, mien.KENH_SAI[1])
        return 403, {'error': 'Tên bàn, mật khẩu hay thẻ máy không đúng, hoặc tài khoản đang bị khoá.'}
    ra = {'phien': mo_phien(ban, now), 'het': int(now + mien.KENH_PHIEN)}
    if d.get('mat_khau') is not None and d.get('xin_the'):
        ra['the'] = cap_the(ban, tk.get('cap'), now)
    return 200, ra


def ke(ban, d):
    """Bản kê phía máy chủ của một gốc: tệp máy chủ ghi mà bàn cần nhận."""
    goc = d.get('goc')
    if goc not in mien.KENH_GOC:
        return 400, {'error': 'Gốc không hợp lệ.'}
    return 200, {'tep': kenh_tep.ke(_goc_dir(ban, goc), goc, 'H', mien.KENH_HOP_H if goc == 'hop' else None)}


def lay(ban, d):
    """Một tệp máy chủ ghi: trả (mã, đường tệp hay câu trả lời lỗi)."""
    goc = d.get('goc')
    ps = mien.kenh_duong(goc, d.get('duong'), 'H')
    p = kenh_tep.mo(_goc_dir(ban, goc), ps) if ps else None
    return (200, p) if p else (404, {'error': 'Không có tệp đó.'})


def gui(ban, d, now):
    """Bàn gửi các tệp bàn ghi trong hộp thư. {co: {đường: sha}, gui: {đường: [base64, giờ sửa]}, bo: [đường]}.
    Trả {can: [đường]}: các tệp máy chủ còn thiếu hay khác, bàn gửi ở lượt sau."""
    goc_dir = _goc_dir(ban, 'hop')
    co, gui_ds, bo = d.get('co'), d.get('gui') or {}, d.get('bo') or []
    if not isinstance(gui_ds, dict) or not isinstance(bo, list) or (co is not None and not isinstance(co, dict)):
        return 400, {'error': 'Dữ liệu không hợp lệ.'}
    moi = set()
    for duong, x in list(gui_ds.items())[:500]:
        ps = mien.kenh_duong('hop', duong, 'B')
        try:
            du_lieu, gio = base64.b64decode(x[0], validate=True), float(x[1])
        except (TypeError, ValueError, IndexError, KeyError):
            continue
        if not ps or len(du_lieu) > mien.KENH_TEP_B or not 0 < gio < 4e9:      # giờ sửa NaN, âm hay quá xa: bỏ
            continue
        co_roi = kenh_tep.mo(goc_dir, ps)
        if ps[0] in mien.KENH_HOP_HAI and co_roi:
            continue                       # việc trả về viec-moi: máy chủ còn bản của mình thì giữ bản đó
        if not co_roi:
            moi.add(ps[0])
        kenh_tep.ghi(goc_dir, ps, du_lieu, min(gio, now))
    for duong in bo[:500]:
        ps = mien.kenh_duong('hop', duong, 'H')
        if ps and ps[0] in mien.KENH_HOP_BO:
            kenh_tep.bo(goc_dir, ps)
    can = []
    if co is not None:
        ban_co = {k: str(v) for k, v in list(co.items())[:5000] if mien.kenh_duong('hop', k, 'B')}
        may = {k: v[0] for k, v in kenh_tep.ke(goc_dir, 'hop', 'B', mien.KENH_HOP_B + mien.KENH_HOP_HAI).items()}
        can, bo_ds = mien.kenh_gui_len(may, ban_co)
        for duong in bo_ds:
            kenh_tep.bo(goc_dir, mien.kenh_duong('hop', duong, 'B'))
    if 'xin' in moi:
        mc.su_kien_tram.phat('tram-gui', ban, 'tim', 'Bàn xin một tài liệu')
    if 'gop-y' in moi:
        mc.su_kien_tram.phat('tram-gui', ban, 'phan-hoi', 'Bàn gửi một góp ý')
    # B83: kể bản Bàn Việc mới nhất đang phát, để bàn biết bản mới đang trên đường về (khoá trang "Đang tải bản mới") mà không chờ tệp về trọn
    return 200, {'can': can, 'ban_moi': (hop_thu.ban_phat_hanh(mc.phat_hanh.PH_DIR) or {}).get('phien_ban', 0)}


SU_KIEN_TIN = {'phan_hoi': ('tram-gui', 'phan-hoi', 'Bàn báo một câu trả lời chưa đúng'), 'ky_nang_lay': ('host-gui', 'ky-nang', 'Máy chủ gửi một kỹ năng'),
               'ky_nang_de_xuat': ('tram-gui', 'ky-nang', 'Bàn đề xuất một kỹ năng'),
               'ky_nang_xin_xem': ('tram-gui', 'ky-nang', 'Bàn xin xem một kỹ năng bị chặn')}


def bao_tin(ban, loai, ra):
    """Sự kiện trạm cho một tin kỹ năng máy chủ đã nhận, đi mạng nội bộ hay hộp thư (B78, ky_nang_hop) đều như nhau."""
    if loai in SU_KIEN_TIN and isinstance(ra, dict) and not ra.get('error'):
        mc.su_kien_tram.phat(SU_KIEN_TIN[loai][0], ban, *SU_KIEN_TIN[loai][1:])
    try:
        mc.nhat_ky_nhan.ghi_kn(ban, loai, ra)         # B87: lần gửi kỹ năng vào Nhật ký nhận (chỉ số đếm)
    except Exception:
        logerr()


def tin(ban, d):
    """Một tin JSON cho kho quy tắc và kỹ năng (B46, mục 21), hay cho giao việc (B65, mục 23)."""
    loai = str(d.get('loai') or '')
    if loai.startswith('giao_'):          # B65: giao việc thông minh (mục 23)
        return 200, mc.giao_nguoi.kenh(ban, loai, d.get('d'))
    if loai.startswith('tin_'):           # B73: nhắn tin giữa các bàn (mục 24)
        return 200, mc.nhan_tin.kenh(ban, loai, d.get('d'))
    if loai.startswith('xin_'):           # B80: xin xem tài liệu của bộ phận khác (mục 26)
        return 200, mc.xin_tai_lieu.kenh(ban, loai, d.get('d'))
    if loai.startswith('video_'):         # B133: video hướng dẫn lần đầu mở Bàn Việc
        return 200, mc.video_dau.kenh(ban, loai, d.get('d'))
    ra = mc.ky_nang_tt.kenh(ban, loai, d.get('d'))
    bao_tin(ban, loai, ra)
    return 200, ra


# ---------- máy chủ HTTPS ----------
class _H(http.server.BaseHTTPRequestHandler):
    server_version = 'KenhBan/1'
    timeout = 30

    def log_message(self, *a):
        pass

    def _tra(self, code, obj=None, tep=None, ten=None):
        if tep:
            with open(tep, 'rb') as f:
                n = os.fstat(f.fileno()).st_size
                self.send_response(code)
                self.send_header('Content-Type', 'application/octet-stream')
                self.send_header('Content-Length', str(n))
                if ten:
                    self.send_header('Content-Disposition', 'attachment; filename="%s"' % ten)
                self.end_headers()
                while True:
                    b = f.read(1 << 20)
                    if not b:
                        break
                    self.wfile.write(b)
            return
        b = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def _qua(self, now):
        with _lk:
            qua = mien.cho_qua(_TOC, self.client_address[0], now, *mien.KENH_TOC)
            if len(_TOC) > 2000:
                _TOC.clear()
        return qua

    def do_GET(self):
        """Chỉ tệp cài cho máy mới (B51); mọi đường khác 404."""
        if not self._qua(time.time()):
            return self._tra(429, {'error': 'Gửi quá nhanh.'})
        try:
            tep = mc.tai_ban_viec.tep_tai(self.path)
            if tep:
                return self._tra(200, tep=tep, ten=os.path.basename(tep))
        except Exception:
            logerr()
            return self._tra(500, {'error': 'Máy chủ gặp lỗi. Thử lại sau.'})
        return self._tra(404, {'error': 'Không có.'})

    def do_POST(self):
        now, ip = time.time(), self.client_address[0]
        if not self._qua(now):
            return self._tra(429, {'error': 'Gửi quá nhanh.'})
        try:
            n = int(self.headers.get('Content-Length', '0'))
        except ValueError:
            n = -1
        if not 0 <= n <= TOI_DA_THAN.get(self.path, 65536) or 'application/json' not in self.headers.get('Content-Type', ''):
            return self._tra(400, {'error': 'Yêu cầu không hợp lệ.'})
        try:
            d = json.loads(self.rfile.read(n).decode('utf-8') or '{}')
            if not isinstance(d, dict):
                raise ValueError
        except (ValueError, UnicodeDecodeError):
            return self._tra(400, {'error': 'Yêu cầu không hợp lệ.'})
        try:
            if self.path == '/ban/vao':
                return self._tra(*vao(ip, d, now))
            ban = ban_cua(self.headers.get('X-Phien'), now)
            if not ban or ban not in _ten_ban():
                return self._tra(401, {'error': 'Phiên đã hết. Vào lại.'})
            with _lk:
                KB['ban'][ban] = int(now)
            if self.path == '/ban/ke':
                return self._tra(*ke(ban, d))
            if self.path == '/ban/lay':
                code, x = lay(ban, d)
                return self._tra(code, tep=x) if code == 200 else self._tra(code, x)
            if self.path == '/ban/gui':
                return self._tra(*gui(ban, d, now))
            if self.path == '/ban/tin':
                return self._tra(*tin(ban, d))
            if self.path == '/ban/video':      # B133: tệp video của đúng bàn này (máy chủ chọn theo sơ đồ người)
                tep = mc.video_dau.tep_cua(ban, d.get('loai') if isinstance(d.get('loai'), str) else None)      # B136: loai chỉ có tác dụng với bàn người điều hành
                return self._tra(200, tep=tep) if tep else self._tra(404, {'error': 'Chưa có video cho bàn này.'})
            return self._tra(404, {'error': 'Không có.'})
        except Exception:
            logerr()
            return self._tra(500, {'error': 'Máy chủ gặp lỗi. Thử lại sau.'})


class MayKenh(socketserver.ThreadingMixIn, http.server.HTTPServer):
    """HTTPS của kênh bàn. Địa chỉ ngoài mạng nội bộ bị đóng trước khi bắt tay TLS; bắt tay chạy trong luồng của từng kết nối."""
    daemon_threads = True
    allow_reuse_address = False

    def __init__(self, dia_chi, ngu_canh):
        self.ngu_canh = ngu_canh
        super().__init__(dia_chi, _H)

    def finish_request(self, request, client_address):
        if not mien.ip_noi_bo(client_address[0]):
            return
        request.settimeout(30)
        try:
            tls = self.ngu_canh.wrap_socket(request, server_side=True)
        except (ssl.SSLError, OSError):
            return
        try:
            self.RequestHandlerClass(tls, client_address, self)
        finally:
            try:
                tls.close()
            except OSError:
                pass


def ngu_canh_tls(cc, khoa):
    nc = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    nc.minimum_version = ssl.TLSVersion.TLSv1_2
    nc.load_cert_chain(cc, khoa)
    return nc


def tra_loi_tim(sock, ma_cc, stop=None):
    """Trả lời bàn dò máy chủ bằng UDP broadcast trong mạng nội bộ."""
    so = {}
    while not (stop and stop.is_set()):
        try:
            d, (ip, cong) = sock.recvfrom(256)[:2]
        except socket.timeout:
            continue
        except (OSError, ValueError):
            return
        if d.strip() == KB_HOI and mien.ip_noi_bo(ip) and mien.cho_qua(so, ip, time.time(), 20, 60):
            try:
                sock.sendto(json.dumps({'v': 1, 'ten': socket.gethostname(), 'cong': KB_CONG, 'ma_cc': ma_cc}).encode(), (ip, cong))
            except OSError:
                pass
        if len(so) > 2000:
            so.clear()


def kb_loop():
    """Vòng của kênh bàn: tắt thì không làm gì. Bật thì tạo chứng chỉ lần đầu, mở UDP dò tìm và HTTPS ở cổng riêng."""
    if not KB_BAT:
        return
    if KB_CONG == PORT:
        with _lk:
            KB['loi'] = 'Cổng kênh bàn trùng cổng điều hành: không mở.'
        return
    cc, khoa, ma = chung_chi_dung()
    u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    u.bind(('0.0.0.0', KB_CONG))
    u.settimeout(2)
    threading.Thread(target=tra_loi_tim, args=(u, ma), daemon=True, name='kenh_ban_tim').start()
    srv = MayKenh(('0.0.0.0', KB_CONG), ngu_canh_tls(cc, khoa))
    with _lk:
        KB.update(chay=True, ma_cc=ma, loi='')
    emit('kenh_ban', 'Kênh bàn mở ở cổng %d (mã chứng chỉ %s)' % (KB_CONG, ma[:16]))
    try:
        srv.serve_forever()
    finally:
        with _lk:
            KB['chay'] = False
