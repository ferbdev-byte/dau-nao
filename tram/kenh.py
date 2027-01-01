# -*- coding: utf-8 -*-
"""Kênh tới máy chủ qua mạng nội bộ (B44): thay Syncthing chở hộp thư, thư mục Chung\\Claude và Tai-lieu-nhan.

Bàn Việc không dùng chung mã với máy chủ; hai bên gặp nhau qua docs/GIAO-THUC.md mục 22. Bảng bên được ghi dưới đây phải khớp
van-phong/thienkhu/mien.py (kiểm thử giữ).

- Tìm máy chủ: tên máy đã lưu, rồi địa chỉ lần trước, rồi hỏi UDP broadcast trong mạng nội bộ. Không cần người dùng gõ địa chỉ.
- HTTPS, ghim mã băm chứng chỉ của máy chủ: lần đầu nhận từ câu trả lời dò tìm, giữ mãi; khác thì không nói chuyện.
- Vào bằng mật khẩu Bàn Việc một lần, nhận thẻ máy (giữ bằng DPAPI), sau đó vào bằng thẻ; mỗi phiên ngắn.
- Mỗi lượt: gửi các tệp bàn ghi trong hộp thư (bàn còn giữ trên đĩa nên mất mạng thì lượt sau gửi lại), rồi nhận các tệp máy chủ ghi.
- Không bao giờ gửi file người dùng: chỉ các mục của bàn trong hộp thư, chỉ .json và .md.
"""
import base64
import hashlib
import http.client
import json
import os
import socket
import ssl
import threading
import time

import ghi_an_toan as gat

CONG = 8770
HOI = b'TIM-MAY-CHU 1'
NHIP = 15                    # giây giữa hai lượt khi thông
NGHI_TOI_DA = 120            # giây nghỉ tối đa khi không thông
HOI_LAI = 20                 # B155: thông lâu thì cứ chừng ấy lượt (5 phút) hỏi dừng Syncthing đi kèm lần nữa (lúc mở có thể bật nó sau lượt đầu)
GOC = ('hop', 'chung', 'nhan')
HOP_H = ('viec-moi', 'huy', 'ban-nay.json', 'tai-khoan', 'cap-nhat', 'video', 'gop-y-tra', 'ngan-hang', 'quy-trinh', 'duyet.json', 'duyet-tra',
         'an-giang-tt.json', 'tra', 'sep-day.json', 'giao-ds.json', 'giao-ql.json', 'tin-nhan.json', 'kn-ds.json', 'kn-muc', 'xin-tl.json', 'theo-doi.json', 'tro-ly-zalo.json')
HOP_B = ('dang-lam', 'viec-xong', 'trang-thai', 'may-nay.json', 'mat-khau', 'gop-y', 'giai-trinh', 'duyet-gui', 'an-giang', 'xin', 'bo-file', 'sep-day', 'giao-hoi', 'kn-hoi',
         'tin-gui', 'tim', 'xin-tl-gui', 'keo-ngay')
HOP_HAI = ('viec-moi',)
HOP_BO = ('viec-moi', 'tra')
TEP_B = 512 * 1024
SO = 'kenh.json'             # trong _hop-thu, chỉ ở máy này: máy chủ đã biết, thẻ máy (DPAPI), tệp đã nhận
_TEN_CAM = {'CON', 'PRN', 'AUX', 'NUL'} | {'COM%d' % i for i in range(1, 10)} | {'LPT%d' % i for i in range(1, 10)}
KT = {'noi': False, 'luc': 0, 'loi': '', 'may_chu': '', 'ma_cc': '', 'ban_moi': 0}      # cho giao diện; ban_moi: bản mới nhất máy chủ kể (B83)
_DANH = threading.Event()
_lk = threading.Lock()


class LoiKenh(Exception):
    pass


# ---------- quy tắc (bản chép của mien.kenh_duong) ----------
def phan_ok(p):
    return (isinstance(p, str) and 0 < len(p) <= 120 and p == p.strip() and not p.startswith(('.', '~$')) and not p.endswith('.')
            and not any(c in p for c in '\\/:*?"<>|') and all(ord(c) >= 32 for c in p) and p.split('.')[0].upper() not in _TEN_CAM)


def duong(goc, d, ben):
    if goc not in GOC or not isinstance(d, str) or len(d) > 400:
        return None
    ps = d.split('/')
    if not 1 <= len(ps) <= 8 or not all(phan_ok(p) for p in ps):
        return None
    if goc != 'hop':
        return ps if ben == 'H' else None
    if len(ps) > 4:
        return None
    if ben == 'H':
        return ps if ps[0] in HOP_H else None
    if ps[0] not in HOP_B + HOP_HAI or not ps[-1].lower().endswith(('.json', '.md')):
        return None
    return ps


def ke_hoach_nhan(goc, may, so, tai_cho):
    """may: {đường: [sha, giờ, cỡ]} máy chủ có; so: {đường: sha} đã nhận; tai_cho: {đường: sha} trên máy này.
    Trả (lấy, xoá ở máy này, báo máy chủ bỏ, sổ mới). Tệp đã nhận mà máy này không còn: hộp thư thì bàn đã dùng (nhận việc, đọc câu trả lời)
    nên báo bỏ hay để yên; Chung thì lấy lại; Tai-lieu-nhan thì người dùng đã dời đi, để yên. Máy chủ bỏ tệp thì máy này chỉ xoá bản chưa ai sửa."""
    lay, xoa, bo, so_moi = [], [], [], {}
    for d, x in may.items():
        sha = x[0]
        if tai_cho.get(d) == sha:
            so_moi[d] = sha
        elif so.get(d) == sha and d not in tai_cho:
            dau = d.split('/')[0]
            if goc == 'chung' or (goc == 'hop' and dau not in HOP_BO):
                lay.append(d)
            else:
                so_moi[d] = sha
                if goc == 'hop':
                    bo.append(d)
        else:
            lay.append(d)
    for d, sha in so.items():
        if d not in may and tai_cho.get(d) == sha:
            xoa.append(d)
    return sorted(lay), sorted(xoa), sorted(bo), so_moi


# ---------- đĩa ----------
def bam(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def thu_muc_goc(thu_muc, goc):
    if goc == 'hop':
        return os.path.join(thu_muc, '_hop-thu')
    if goc == 'nhan':
        return os.path.join(thu_muc, 'Tai-lieu-nhan')
    return os.path.join(os.path.dirname(os.path.normpath(thu_muc)), 'Chung', 'Claude')    # cạnh thư mục làm việc: khoi_dong.chung_gan tìm thấy


def ke_tai_cho(goc_dir, goc, ben, chon=None):
    """{đường: sha} các tệp hợp lệ trên máy này."""
    ra = {}
    for root, ds, fs in os.walk(goc_dir):
        rel = os.path.relpath(root, goc_dir)
        dau = '' if rel == '.' else rel.replace(os.sep, '/') + '/'
        ds[:] = [d for d in ds if phan_ok(d) and not os.path.islink(os.path.join(root, d)) and (dau or chon is None or d in chon)]
        for f in fs:
            d = dau + f
            if (chon is not None and d.split('/')[0] not in chon) or duong(goc, d, ben) is None:
                continue
            p = os.path.join(root, f)
            try:
                if os.path.isfile(p) and not os.path.islink(p):
                    ra[d] = bam(p)
            except OSError:
                continue
    return ra


def doc_so(thu_muc):
    try:
        with open(os.path.join(thu_muc, '_hop-thu', SO), encoding='utf-8') as f:
            s = json.load(f)
        if isinstance(s, dict):
            s.setdefault('so', {})
            s.setdefault('bo', [])
            return s
    except (OSError, ValueError):
        pass
    return {'v': 1, 'so': {}, 'bo': []}


def ghi_so(thu_muc, s):
    p = os.path.join(thu_muc, '_hop-thu', SO)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    gat.ghi_json(p, s, ma_hoa='utf-8', ensure_ascii=False)


# ---------- mạng ----------
def _ngu_canh():
    nc = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    nc.check_hostname = False
    nc.verify_mode = ssl.CERT_NONE          # không tin theo tên: ghim mã băm ngay sau bắt tay, trước khi gửi gì
    nc.minimum_version = ssl.TLSVersion.TLSv1_2
    return nc


def goi(dia_chi, cong, ma_cc, duong_api, than, phien=None, ra_tep=None, het_gio=30):
    """Một yêu cầu tới máy chủ. Chứng chỉ khác mã ghim thì ném LoiKenh trước khi gửi gì. ra_tep: ghi thân trả về vào tệp đó."""
    c = http.client.HTTPSConnection(dia_chi, cong, context=_ngu_canh(), timeout=het_gio)
    try:
        c.connect()
        if not ma_cc or hashlib.sha256(c.sock.getpeercert(binary_form=True)).hexdigest() != ma_cc:
            raise LoiKenh('Mã chứng chỉ của máy chủ không khớp.')
        b = json.dumps(than, ensure_ascii=False).encode('utf-8')
        h = {'Content-Type': 'application/json'}
        if phien:
            h['X-Phien'] = phien
        c.request('POST', duong_api, b, h)
        r = c.getresponse()
        if ra_tep and r.status == 200:
            with open(ra_tep, 'wb') as f:
                while True:
                    k = r.read(1 << 20)
                    if not k:
                        break
                    f.write(k)
            return r.status, None
        d = r.read(4 * 1024 * 1024)
        try:
            return r.status, json.loads(d.decode('utf-8') or '{}')
        except (ValueError, UnicodeDecodeError):
            return r.status, {}
    finally:
        c.close()


def do_tim(het_gio=2.0, cong=CONG):
    """Hỏi UDP broadcast trong mạng nội bộ. Trả danh sách (địa chỉ, câu trả lời) của các máy chủ trả lời."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    ra = []
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        s.settimeout(0.3)
        for dich in ('255.255.255.255', '127.0.0.1'):
            try:
                s.sendto(HOI, (dich, cong))
            except OSError:
                pass
        het = time.time() + het_gio
        while time.time() < het:
            try:
                d, (ip, _c) = s.recvfrom(2048)[:2]
                j = json.loads(d.decode('utf-8'))
                if isinstance(j, dict) and isinstance(j.get('ma_cc'), str) and len(j['ma_cc']) == 64:
                    ra.append((ip, j))
            except socket.timeout:
                continue
            except (OSError, ValueError, UnicodeDecodeError):
                break
    finally:
        s.close()
    return ra


class Kenh:
    """Một kênh của một thư mục làm việc. bao_ve / mo_bao_ve: giữ thẻ máy (DPAPI trên Windows); tim: hàm dò tìm."""

    def __init__(self, thu_muc, bao_ve=None, mo_bao_ve=None, tim=do_tim, cong=CONG):
        self.thu_muc, self.cong, self.tim = thu_muc, cong, tim
        if bao_ve is None:
            import khoa
            bao_ve, mo_bao_ve = khoa.bao_ve, khoa.mo_bao_ve
        self.bao_ve, self.mo_bao_ve = bao_ve, mo_bao_ve
        self.s = doc_so(thu_muc)
        self.phien, self.dia_chi = '', ''

    # ----- tìm và vào -----
    def _ung_vien(self):
        return list(dict.fromkeys(x for x in (self.s.get('ten'), self.s.get('ip')) if x))

    def _thu(self, dia_chi, cong, ma_cc):
        try:
            c = http.client.HTTPSConnection(dia_chi, cong, context=_ngu_canh(), timeout=5)
            c.connect()
            ok = hashlib.sha256(c.sock.getpeercert(binary_form=True)).hexdigest() == ma_cc
            c.close()
            return ok
        except (OSError, ssl.SSLError):
            return False

    def tim_may_chu(self):
        """Đặt self.dia_chi tới máy chủ đúng mã ghim. Chưa ghim thì nhận mã của máy chủ trả lời dò tìm đầu tiên (rồi giữ mãi)."""
        ma = self.s.get('ma_cc')
        cong = int(self.s.get('cong') or self.cong)
        if ma:
            for d in self._ung_vien():
                if self._thu(d, cong, ma):
                    self.dia_chi = d
                    return
        for ip, j in self.tim():
            if ma and j['ma_cc'] != ma:
                continue
            c = int(j.get('cong') or self.cong)
            if self._thu(ip, c, j['ma_cc']):
                self.s.update(ma_cc=j['ma_cc'], ip=ip, cong=c, ten=str(j.get('ten') or '')[:63])
                self.dia_chi = ip
                ghi_so(self.thu_muc, self.s)
                return
        raise LoiKenh('Không tìm thấy máy chủ trong mạng nội bộ.' if not ma else 'Không tìm thấy máy chủ có đúng mã chứng chỉ đã ghim.')

    def _goi(self, duong_api, than, **k):
        return goi(self.dia_chi, int(self.s.get('cong') or self.cong), self.s.get('ma_cc'), duong_api, than, phien=self.phien, **k)

    def vao(self, ban=None, mat_khau=None):
        """Mở phiên: bằng mật khẩu (lần đầu, xin thẻ máy) hay bằng thẻ đã giữ."""
        ban = ban or self.s.get('ban')
        if not ban:
            raise LoiKenh('Bàn này chưa biết tên bàn của mình trên máy chủ.')
        if mat_khau is not None:
            than = {'ban': ban, 'mat_khau': mat_khau, 'xin_the': True}
        else:
            try:
                the = self.mo_bao_ve(base64.b64decode(self.s.get('the') or '')).decode('utf-8')
            except (OSError, ValueError, TypeError):
                raise LoiKenh('Chưa có thẻ máy: đăng nhập Bàn Việc một lần để nối với máy chủ.')
            than = {'ban': ban, 'the': the}
        self.phien = ''
        code, d = self._goi('/ban/vao', than)
        if code != 200 or not d.get('phien'):
            raise LoiKenh(str(d.get('error') or 'Máy chủ không cho vào.'))
        self.phien = d['phien']
        if d.get('the'):
            try:
                self.s['the'] = base64.b64encode(self.bao_ve(d['the'].encode('utf-8'))).decode()
            except OSError:
                pass             # không giữ được thẻ thì lần sau vào lại bằng mật khẩu
        if self.s.get('ban') != ban or d.get('the'):
            self.s['ban'] = ban
            ghi_so(self.thu_muc, self.s)

    # ----- một lượt -----
    def gui_len(self):
        hop = thu_muc_goc(self.thu_muc, 'hop')
        tai_cho = ke_tai_cho(hop, 'hop', 'B', HOP_B + HOP_HAI)
        da_nhan = self.s['so'].get('hop', {})
        co = {d: s for d, s in tai_cho.items() if d.split('/')[0] in HOP_B or d not in da_nhan}     # việc trả về viec-moi (không do máy chủ gửi)
        code, d = self._goi('/ban/gui', {'co': co, 'bo': self.s.get('bo', [])})
        if code != 200:
            raise LoiKenh(str(d.get('error') or 'Máy chủ không nhận.'))
        bm = d.get('ban_moi')          # B83: bản Bàn Việc mới nhất máy chủ đang phát; về tới máy chưa thì khoi_dong.dang_tai xét
        KT['ban_moi'] = bm if type(bm) is int and 0 < bm < 100000 else 0
        self.s['bo'] = []
        goi_ds, co_goi = {}, 0
        for dd in d.get('can', []):
            if dd not in co:
                continue
            p = os.path.join(hop, *dd.split('/'))
            try:
                if os.path.getsize(p) > TEP_B:
                    continue
                with open(p, 'rb') as f:
                    b = f.read()
                goi_ds[dd] = [base64.b64encode(b).decode(), os.path.getmtime(p)]
                co_goi += len(b)
            except OSError:
                continue
            if co_goi > 4 * 1024 * 1024:
                break
        if goi_ds:
            code, d = self._goi('/ban/gui', {'gui': goi_ds})
            if code != 200:
                raise LoiKenh(str(d.get('error') or 'Máy chủ không nhận.'))
        return len(goi_ds)

    def nhan_ve(self, goc):
        goc_dir = thu_muc_goc(self.thu_muc, goc)
        code, d = self._goi('/ban/ke', {'goc': goc})
        if code != 200:
            raise LoiKenh(str(d.get('error') or 'Máy chủ không trả bản kê.'))
        may = {k: v for k, v in (d.get('tep') or {}).items() if duong(goc, k, 'H') and isinstance(v, list) and len(v) == 3}
        tai_cho = ke_tai_cho(goc_dir, goc, 'H', HOP_H if goc == 'hop' else None)
        lay, xoa, bo, so_moi = ke_hoach_nhan(goc, may, self.s['so'].get(goc, {}), tai_cho)
        for dd in lay:
            p = os.path.join(goc_dir, *dd.split('/'))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            tam = gat.ten_tam(p)
            try:
                code, _ = self._goi('/ban/lay', {'goc': goc, 'duong': dd}, ra_tep=tam, het_gio=300)
                if code == 200 and bam(tam) == may[dd][0]:
                    gat.thay_tam(tam, p)
                    os.utime(p, (may[dd][1], may[dd][1]))
                    so_moi[dd] = may[dd][0]
            finally:
                if os.path.exists(tam):
                    os.remove(tam)
        for dd in xoa:
            try:
                os.remove(os.path.join(goc_dir, *dd.split('/')))
            except OSError:
                pass
        self.s['so'][goc] = so_moi
        self.s['bo'] = sorted(set(self.s.get('bo', [])) | set(bo))
        ghi_so(self.thu_muc, self.s)
        return len(lay)

    def luot(self):
        """Một lượt đầy đủ: tìm máy chủ nếu cần, vào nếu cần, gửi rồi nhận."""
        if not self.dia_chi:
            self.tim_may_chu()
        if not self.phien:
            self.vao()
        try:
            self.gui_len()
        except LoiKenh:
            self.phien = ''              # phiên hết hạn: vào lại một lần
            self.vao()
            self.gui_len()
        for g in GOC:
            self.nhan_ve(g)


def bao(noi, loi='', k=None):
    with _lk:
        KT.update(noi=noi, loi=loi, **({'luc': int(time.time())} if noi else {}))
        if k is not None:
            KT.update(may_chu=k.dia_chi or KT['may_chu'], ma_cc=(k.s.get('ma_cc') or '')[:16])


def day():
    """Có việc mới cần chở (bàn vừa ghi hộp thư): lượt sau chạy ngay."""
    _DANH.set()


_K = {}            # kênh đang chạy (chay), cho gui()


def gui(loai, du_lieu):
    """Một tin JSON mục 21 (B46: luật, kỹ năng, phản hồi, hồ sơ) qua kênh đang chạy; trả dict máy chủ trả (lỗi: {"error"}).
    Chưa nối được máy chủ thì ném LoiKenh: luat_ky_nang bắt và thử lại lượt sau."""
    k = _K.get('k')
    if k is None or not k.dia_chi or not k.phien:
        raise LoiKenh('Chưa kết nối được máy chủ.')
    code, d = k._goi('/ban/tin', {'loai': loai, 'd': du_lieu})
    if code == 401:
        raise LoiKenh('Phiên hết hạn, chờ lượt sau.')
    return d if isinstance(d, dict) else {'error': 'Máy chủ không nhận.'}


MAT_KHAU = {}      # mật khẩu người dùng vừa gõ, chỉ trong bộ nhớ, chỉ tới khi nhận được thẻ máy


def nho_mat_khau(mat_khau):
    """Người dùng vừa đăng nhập Bàn Việc: dùng mật khẩu đó để nhận thẻ máy nếu chưa có. Không ghi ra đĩa."""
    with _lk:
        MAT_KHAU['mk'] = mat_khau
    day()


def chay(thu_muc, dung=None, ghi=None, k=None, doi_duong=None):
    """Vòng của kênh: một lượt mỗi NHIP giây khi thông; không thông thì nghỉ lâu dần. Tệp chờ gửi nằm yên trên đĩa tới lượt thông sau.
    doi_duong(noi) (B155): chọn một đường chở hộp thư. Vừa thông thì gọi True (dừng Syncthing đi kèm); không thông thì gọi False mỗi lượt
    (bật lại Syncthing, việc đó tự bỏ qua khi đang chạy). Hai đường cùng chở thì một tệp có thể về hai lần."""
    k, nghi = k or Kenh(thu_muc), NHIP
    _K['k'] = k
    truoc, kq_truoc, dem = None, None, 0
    while not (dung and dung.is_set()):
        try:
            with _lk:
                mk = MAT_KHAU.pop('mk', None)
            if mk is not None and not k.s.get('the'):
                if not k.dia_chi:
                    k.tim_may_chu()
                if not k.s.get('ban'):
                    import khoa
                    k.s['ban'] = str((khoa.doc(thu_muc) or {}).get('nguoi') or '')
                k.vao(mat_khau=mk)
            k.luot()
            bao(True, '', k)
            nghi = NHIP
        except Exception as e:      # B91: lỗi lạ (dạng trả về lạ, lỗi mã) không được giết luồng: bàn mất kênh khác mạng tới khi mở lại
            la = not isinstance(e, (LoiKenh, OSError, ssl.SSLError, http.client.HTTPException, ValueError))
            chu = ('%s: %s' % (type(e).__name__, e) if la else str(e))[:200]
            k.dia_chi, k.phien = '', ''
            bao(False, type(e).__name__[:60] if la else chu, k)     # B151: lỗi lạ chỉ đưa tên loại lên trạng thái; chi tiết chỉ vào nhật ký máy
            if ghi:
                ghi('kenh: %s' % chu)
            nghi = min(NGHI_TOI_DA, nghi * 2)
        noi = KT['noi']
        dem += 1
        if doi_duong and (noi != truoc or not noi or dem >= HOI_LAI):
            dem = 0
            try:
                kq = 'duong-%s: %s' % ('lan' if noi else 'syncthing', doi_duong(noi))
            except Exception as e:      # không chọn được đường thì kênh vẫn chạy; lượt hỏng sau thử lại
                kq = 'duong-%s: %s' % ('lan' if noi else 'syncthing', type(e).__name__)
            if ghi and kq != kq_truoc:
                ghi(kq)
            truoc, kq_truoc = noi, kq
        _DANH.wait(nghi)
        _DANH.clear()
