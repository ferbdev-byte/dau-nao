# -*- coding: utf-8 -*-
"""Search Console (B98): bộ chuyển nối và đọc số liệu tìm kiếm của website công ty.

- Nối bằng ứng dụng Google sẵn có của công ty (google-oauth-tai-lieu.json, loại Desktop app), không tạo client, project hay khoá nào.
  Luồng loopback: máy chủ mở một cổng tạm 127.0.0.1:<cổng tự chọn> chờ đúng một lần trả về, kèm state và PKCE; quá 10 phút thì đóng.
- Phạm vi chỉ https://www.googleapis.com/auth/webmasters.readonly. Mã làm mới bọc DPAPI trong search-console.khoa (%APPDATA%\\TrungTam).
  Mã chỉ đi trong thân yêu cầu hay header Authorization, không bao giờ vào trạng thái, trang hay nhật ký.
- Không xác minh site, không ghi gì lên Search Console. Mỗi ngày kéo bốn lượt searchAnalytics (từ khoá và trang, 7 và 28 ngày).
Quy tắc thuần (chọn site, gộp số liệu) nằm trong seo.py."""
import base64
import hashlib
import http.server
import json
import re
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from . import ghi_an_toan as gat
from . import seo

PHAM_VI = 'https://www.googleapis.com/auth/webmasters.readonly'
AUTH = 'https://accounts.google.com/o/oauth2/v2/auth'
TOKEN = 'https://oauth2.googleapis.com/token'
API = 'https://www.googleapis.com/webmasters/v3'
CHO = 600               # chờ chủ bấm đồng ý trên Chrome tối đa chừng ấy giây
THU_LAI = 3600          # kéo hỏng thì chừng ấy giây sau mới thử lại
TRE = 2                 # số liệu Search Console trễ chừng hai ngày: lấy tới hôm kia
TRANG_XONG = ('<!doctype html><meta charset="utf-8"><title>Search Console</title>'
              '<p style="font:16px sans-serif;margin:40px">%s Đóng thẻ này và quay lại trang điều hành.</p>')
UNG_DUNG_LOI = {'thieu': 'chưa có tệp', 'sai-loai': 'không phải loại Desktop app', 'trung': 'đang là ứng dụng của phần sao lưu'}


def so_du_an(client_id):
    """Số project Google đứng đầu client_id (dạng 123456-abc.apps.googleusercontent.com): để dẫn đúng trang Cloud Console."""
    m = re.match(r'(\d{4,20})-', client_id or '')
    return m.group(1) if m else ''


def link_api(so):
    return 'https://console.cloud.google.com/apis/library/searchconsole.googleapis.com' + ('?project=' + so if so else '')


def link_nguoi_thu(so):
    return 'https://console.cloud.google.com/auth/audience' + ('?project=' + so if so else '')


def goi(phuong, url, than=None, ma=None, form=False, het_gio=30):
    """Một lời gọi HTTPS tới Google: (mã HTTP, JSON hay None); mã None khi không gọi được."""
    dau = {'Accept': 'application/json'}
    du_lieu = None
    if ma:
        dau['Authorization'] = 'Bearer ' + ma
    if than is not None:
        du_lieu = urllib.parse.urlencode(than).encode() if form else json.dumps(than).encode()
        dau['Content-Type'] = 'application/x-www-form-urlencoded' if form else 'application/json'
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=du_lieu, headers=dau, method=phuong), timeout=het_gio) as r:
            code, chu = r.status, r.read(4 * 1024 * 1024)
    except urllib.error.HTTPError as e:
        code, chu = e.code, e.read(64 * 1024)
    except Exception:
        return None, None
    try:
        return code, json.loads(chu.decode('utf-8'))
    except ValueError:
        return code, None


def ly_do(code, j):
    """Mã lỗi gọn từ câu trả lời của Google: 'chua-bat-api' (project chưa bật Search Console API), 'het-quyen' (mã bị thu hồi), 'khac'."""
    e = j.get('error') if isinstance(j, dict) else None
    chu = json.dumps(e, ensure_ascii=False) if e is not None else ''
    if code == 403 and re.search(r'SERVICE_DISABLED|accessNotConfigured|has not been used|is disabled', chu):
        return 'chua-bat-api'
    if code in (400, 401) and re.search(r'invalid_grant|unauthorized_client|UNAUTHENTICATED|invalid_token', chu):
        return 'het-quyen'
    return 'khac'


class SearchConsole:
    """Trạng thái nối và số liệu Search Console của phòng Website & SEO. Sổ (không có mã) trong tep, mã làm mới bọc DPAPI trong khoa.
    ung_dung() -> (tình trạng tệp ứng dụng Google, (client_id, client_secret) hay None); mo(url) mở trang trên Chrome của máy host."""

    def __init__(self, tep, khoa, ung_dung, mo, goc, bao_ve, mo_bao_ve, bo=seo.bo_tu_khoa, goi=goi):
        self.tep, self.khoa, self.ung_dung, self.mo, self.goc, self.bo, self.g = tep, khoa, ung_dung, mo, goc, bo, goi
        self.bao_ve, self.mo_bao_ve = bao_ve, mo_bao_ve
        self._k = threading.Lock()
        self._cho = False       # đang có một cổng loopback chờ Google trả về

    # ---------- sổ và mã ----------
    def _doc(self):
        so = gat.doc_json(self.tep, mac_dinh={})[0]
        return so if isinstance(so, dict) else {}

    def _ghi(self, so):
        gat.ghi_json(self.tep, so, bak=True, ma_hoa='utf-8', xuong_dong='\n', ensure_ascii=False)

    def _ma_lam_moi(self):
        try:
            k = gat.doc_json(self.khoa, mac_dinh=None)[0]
            return self.mo_bao_ve(base64.b64decode(k['ma'])).decode('utf-8') if isinstance(k, dict) and k.get('ma') else ''
        except (OSError, ValueError, TypeError, KeyError):
            return ''

    @staticmethod
    def _loi(so, ma, chu, link='', nut=''):
        so.update(tt='loi', ma_loi=ma, ly=chu, link=link, nut_link=nut, luc_thu=time.time())

    def _sua(self, fn):
        with self._k:
            so = self._doc()
            fn(so)
            self._ghi(so)
            return so

    # ---------- nối ----------
    def noi(self):
        """Mở cổng loopback và trang đồng ý của Google trên Chrome của máy host. Chủ chỉ chọn tài khoản và bấm Cho phép."""
        tt, cap = self.ung_dung()
        if not cap:
            return {'error': 'Máy host chưa có ứng dụng Google của công ty dùng được (google-oauth-tai-lieu.json %s).' % UNG_DUNG_LOI.get(tt, 'hỏng')}
        with self._k:
            if self._cho:
                return {'error': 'Đang chờ Google trả về. Làm tiếp trên Chrome của máy host, hay chờ 10 phút rồi bấm lại.'}
            self._cho = True
        state, kiem = secrets.token_urlsafe(24), secrets.token_urlsafe(64)
        thach = base64.urlsafe_b64encode(hashlib.sha256(kiem.encode()).digest()).rstrip(b'=').decode()
        cha = self

        class Tra(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):          # địa chỉ trả về mang mã: không ghi ra đâu cả
                pass

            def do_GET(self):
                u = urllib.parse.urlsplit(self.path)
                q = dict(urllib.parse.parse_qsl(u.query))
                if u.path != '/' or not secrets.compare_digest(q.get('state', ''), state):
                    self.send_response(404)
                    self.end_headers()
                    return
                b = (TRANG_XONG % cha._nhan(q, cap, kiem, self.server.dia_chi)).encode('utf-8')
                self.send_response(200)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.send_header('Content-Length', str(len(b)))
                self.end_headers()
                self.wfile.write(b)
                self.server.xong = True

        try:
            may = http.server.HTTPServer(('127.0.0.1', 0), Tra)
        except OSError:
            self._cho = False
            return {'error': 'Không mở được cổng tạm trên máy host để nhận trả lời của Google.'}
        may.timeout, may.xong, may.dia_chi = 1, False, 'http://127.0.0.1:%d/' % may.server_port
        het = time.time() + CHO
        # link đồng ý: không có bí mật của ứng dụng; state và PKCE chỉ dùng được một lần trong 10 phút. Lưu để người hay điều phối mở trong tab của mình
        dong_y = AUTH + '?' + urllib.parse.urlencode({
            'client_id': cap[0], 'redirect_uri': may.dia_chi, 'response_type': 'code', 'scope': PHAM_VI, 'state': state,
            'code_challenge': thach, 'code_challenge_method': 'S256', 'access_type': 'offline', 'prompt': 'consent'})
        self._sua(lambda so: so.update(tt='dang-cho', ma_loi='', ly='', link=dong_y, nut_link='Mở trang đồng ý'))

        def chay():
            try:
                while not may.xong and time.time() < het:
                    may.handle_request()
            finally:
                may.server_close()
                self._cho = False
                self._sua(lambda so: so.get('tt') == 'dang-cho' and self._loi(so, 'het-gio', 'Quá 10 phút chưa thấy Google trả về. Nếu Google báo quyền truy cập '
                                                                                'bị chặn, thêm tài khoản vào danh sách người dùng thử rồi bấm Nối Search Console.',
                                                                                link_nguoi_thu(so_du_an(cap[0])), 'Mở danh sách người dùng thử'))
        threading.Thread(target=chay, daemon=True, name='gsc-noi').start()
        try:
            self.mo(dong_y)
        except OSError:
            pass            # không mở được Chrome: vẫn còn nút Mở trang đồng ý trên thẻ
        return {'msg': 'Đã mở trang của Google trên Chrome của máy host. Không thấy trang đó thì bấm Mở trang đồng ý trên thẻ. '
                       'Chọn tài khoản công ty rồi bấm Cho phép, trong 10 phút.', 'hoi_ngay': True}

    def _nhan(self, q, cap, kiem, dia_chi):
        """Google trả về cổng loopback: đổi mã một lần lấy mã làm mới, cất DPAPI, rồi kéo số liệu ngay. Trả câu hiện trong Chrome."""
        sd = so_du_an(cap[0])
        if q.get('error') or not q.get('code'):
            self._sua(lambda so: self._loi(so, 'tu-choi', 'Google không cho phép nối. Nếu Google báo quyền truy cập bị chặn, ứng dụng đang ở chế độ thử '
                                                         'và tài khoản chưa có trong danh sách người dùng thử. Thêm tài khoản vào Test users rồi nối lại.',
                                           link_nguoi_thu(sd), 'Mở danh sách người dùng thử'))
            return 'Chưa nối được: Google không cho phép.'
        code, j = self.g('POST', TOKEN, {'code': q['code'], 'client_id': cap[0], 'client_secret': cap[1], 'redirect_uri': dia_chi,
                                         'grant_type': 'authorization_code', 'code_verifier': kiem}, form=True)
        ma = j.get('refresh_token') if code == 200 and isinstance(j, dict) else None
        if not ma:
            self._sua(lambda so: self._loi(so, 'doi-ma', 'Google không đổi được mã đăng nhập (mã %s). Bấm Nối Search Console để thử lại.' % (code or 'không gọi được')))
            return 'Chưa nối được.'
        try:
            gat.ghi_json(self.khoa, {'ma': base64.b64encode(self.bao_ve(ma.encode('utf-8'))).decode()}, ma_hoa='utf-8')
        except OSError:
            self._sua(lambda so: self._loi(so, 'cat-ma', 'Không cất được mã đăng nhập trên máy host (cần Windows).'))
            return 'Chưa nối được.'
        self._sua(lambda so: so.update(tt='ok', ma_loi='', ly='', link='', nut_link='', luc_noi=time.time(), ngay='', luc_thu=time.time()))     # luồng dưới kéo ngay; kiem không kéo thêm lượt thứ hai
        threading.Thread(target=self.keo, daemon=True, name='gsc-keo').start()
        return 'Đã nối Search Console.'

    # ---------- kéo số liệu ----------
    def _hong(self, ma, chu, link='', nut=''):
        self._sua(lambda so: self._loi(so, ma, chu, link, nut))
        return {'error': chu}

    def keo(self, now=None):
        """Một lượt kéo: mã truy cập từ mã làm mới, danh sách site, bốn lượt searchAnalytics. Kết quả ghi vào sổ; trả câu cho trang."""
        now = now or time.time()
        ma, cap = self._ma_lam_moi(), self.ung_dung()[1]
        if not ma or not cap:
            self._sua(lambda so: so.update(tt='chua-noi', luc_thu=now))
            return {'error': 'Chưa nối Search Console. Bấm Nối Search Console.'}
        code, j = self.g('POST', TOKEN, {'refresh_token': ma, 'client_id': cap[0], 'client_secret': cap[1], 'grant_type': 'refresh_token'}, form=True)
        truy = j.get('access_token') if code == 200 and isinstance(j, dict) else None
        if not truy:
            if ly_do(code, j) == 'het-quyen':
                return self._hong('het-quyen', 'Google đã thu hồi quyền đọc Search Console (đổi mật khẩu hay gỡ quyền). Bấm Nối Search Console để nối lại.')
            return self._hong('mat-mang', 'Không gọi được Google (mã %s). Máy chủ thử lại sau một giờ.' % (code or 'không nối được'))
        code, j = self.g('GET', API + '/sites', ma=truy)
        if code != 200:
            if ly_do(code, j) == 'chua-bat-api':
                return self._hong('chua-bat-api', 'Project của ứng dụng Google chưa bật Search Console API. Mở trang bên dưới, bấm Bật (Enable), '
                                                  'chờ vài phút rồi bấm Lấy số liệu ngay.', link_api(so_du_an(cap[0])), 'Mở trang bật Search Console API')
            return self._hong('mat-mang', 'Search Console chưa trả danh sách website (mã %s). Máy chủ thử lại sau một giờ.' % (code or 'không nối được'))
        site, xac_minh = seo.chon_site((j or {}).get('siteEntry'), self.goc())
        if not xac_minh:
            self._sua(lambda so: so.update(site=site or ''))
            return self._hong('chua-xac-minh', 'Website chưa xác minh với tài khoản Google vừa nối. Máy chủ không tự xác minh. Chủ website thêm và xác minh '
                                               '%s trong Search Console bằng tài khoản này, rồi bấm Lấy số liệu ngay.' % (self.goc() or 'website'),
                              'https://search.google.com/search-console', 'Mở Search Console')
        den = time.mktime(time.localtime(now - TRE * 86400))
        ngay = lambda lui: time.strftime('%Y-%m-%d', time.localtime(den - lui * 86400))      # noqa: E731
        duong = API + '/sites/%s/searchAnalytics/query' % urllib.parse.quote(site, safe='')
        kq = []
        for chieu in ('query', 'page'):
            for lui in (6, 27):
                code, j = self.g('POST', duong, {'startDate': ngay(lui), 'endDate': ngay(0), 'dimensions': [chieu], 'rowLimit': 1000}, ma=truy)
                if code != 200:
                    return self._hong('mat-mang', 'Search Console chưa trả số liệu (mã %s). Máy chủ thử lại sau một giờ.' % (code or 'không nối được'))
                kq.append((j or {}).get('rows') or [])
        bang = seo.bang_gsc(kq[0], kq[1], kq[2], kq[3], self.bo(), self.goc())
        self._sua(lambda so: so.update(tt='ok', ma_loi='', ly='', link='', nut_link='', site=site, bang=bang, luc_keo=now, luc_thu=now,
                                       ngay=time.strftime('%Y-%m-%d', time.localtime(now)), tu=ngay(27), den=ngay(0)))
        return {'msg': 'Đã lấy số liệu Search Console: %d lượt hiển thị, %d lượt nhấp trong 28 ngày.' % (bang['hien'], bang['nhap']), 'hoi_ngay': True}

    def kiem(self, now):
        """Trạng thái cho phòng (không có mã). Đã nối mà hôm nay chưa kéo thì kéo một lượt; lượt hỏng thì một giờ sau mới thử lại,
        mã bị thu hồi thì thôi kéo tới khi nối lại."""
        so, ma = self._doc(), self._ma_lam_moi()
        if ma and not self._cho and so.get('ngay') != time.strftime('%Y-%m-%d', time.localtime(now)) and now - so.get('luc_thu', 0) >= THU_LAI \
                and so.get('ma_loi') != 'het-quyen':
            self.keo(now)
            so = self._doc()
        tt = so.get('tt') or 'chua-noi'
        if tt == 'dang-cho' and not self._cho:          # máy chủ khởi động lại giữa lượt nối
            tt = 'ok' if ma else 'chua-noi'
        if tt == 'ok' and not ma:
            tt = 'chua-noi'
        cap = self.ung_dung()[1]
        return {'tt': tt, 'ma_loi': so.get('ma_loi', '') if tt == 'loi' else '', 'ly': so.get('ly', '') if tt == 'loi' else '',
                'link': so.get('link', '') if tt in ('loi', 'dang-cho') else '', 'nut_link': so.get('nut_link', '') if tt in ('loi', 'dang-cho') else '',
                'site': so.get('site', ''), 'luc_keo': so.get('luc_keo', 0), 'tu': so.get('tu', ''), 'den': so.get('den', ''), 'bang': so.get('bang') or {},
                'ung_dung': bool(cap), 'co_ma': bool(ma), 'nguoi_thu': link_nguoi_thu(so_du_an(cap[0])) if cap else ''}
