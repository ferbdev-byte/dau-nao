# -*- coding: utf-8 -*-
"""B264 (chủ chốt 29/12/2026): nối máy từ xa bằng mã máy, người điều hành duyệt. Máy ở đâu cũng được: không cần cùng Wi-Fi với máy chủ,
không Tailscale, không mở cổng.

Kênh bàn (kenh.py, B44) chỉ dò máy chủ trong mạng nội bộ, nên máy ở chỗ khác (hay Wi-Fi cách ly thiết bị) không bao giờ nối được lần đầu.
Syncthing đi kèm (may_cai, B49) đi được qua mạng Internet (discovery và relay toàn cầu), và từ B155 nó chở hộp thư khi kênh bàn không thông.
Ở đây chỉ thêm bước nối lần đầu:
1. Tệp cài mang mã Syncthing của máy chủ (may-chu.txt, dựng lúc đóng gói, ngoài git). Bàn chưa có tài khoản thì thêm máy chủ vào Syncthing
   đi kèm (không tự nhận thư mục nào): máy chủ thấy máy này ở danh sách chờ duyệt.
2. Màn khoá hiện mã máy (7 ký tự đầu mã Syncthing của máy này) để người dùng gửi cho người điều hành.
3. Người điều hành duyệt trên trang điều hành (van-phong/thienkhu/may_chu/noi_xa.py): máy chủ chia thư mục bàn và thư mục Chung, cấp tài
   khoản kiểu tự đặt.
4. Bàn Việc nhận đúng hai thư mục đó từ máy chủ: thư mục bàn vào thư mục làm việc (.stignore danh sách trắng của may_cai đặt trước, nên
   chỉ _hop-thu đi), Chung vào cạnh thư mục làm việc, chỉ nhận. Thư mục khác máy chủ chia thì không nhận. Tài khoản về theo hộp thư.
Chỉ gọi Syncthing đi kèm ở 127.0.0.1; khoá API đọc từ cấu hình của chính nó lúc gọi, không in hay ghi ra đâu. Syncthing người dùng tự cài
thì không đụng. Bàn đã có tài khoản thì không làm gì (bàn nối qua kênh bàn không bị đưa vào danh sách chờ).
"""
import json
import os
import re
import ssl
import sys
import threading
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

_MA = re.compile(r'\b([A-Z2-7]{7}(?:-[A-Z2-7]{7}){7})\b')
TEP_MAY_CHU = 'may-chu.txt'
TIEN_TO_BAN = ('nv-', 'kho-')       # mã thư mục bàn máy chủ đặt (B264 'nv-<tên>', bàn cũ 'kho-<tên>')
MA_CHUNG = 'chung'
NHIP, NHIP_XONG = 5, 30             # giây giữa hai lượt: lúc chờ duyệt, và lúc đã nhận thư mục bàn nhưng chưa có tài khoản hay Chung
NX = {'ma': '', 'tt': '', 'ten': ''}   # cho màn khoá: mã máy, trạng thái (khong, cho_st, cho_duyet, da_duyet), tên bàn máy chủ đặt


def ma_may_chu(cho=None):
    """Mã Syncthing của máy chủ trong may-chu.txt đi cùng BanViec.exe (bản đóng gói: thư mục giải nén). Không có thì ''."""
    for d in cho or [getattr(sys, '_MEIPASS', ''), os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else '',
                     os.path.dirname(os.path.abspath(__file__))]:
        if not d:
            continue
        try:
            with open(os.path.join(d, TEP_MAY_CHU), encoding='utf-8-sig') as f:
                m = _MA.search(f.read(2000).upper())
            if m:
                return m.group(1)
        except OSError:
            continue
    return ''


class St:
    """Syncthing đi kèm của máy này, qua REST ở 127.0.0.1 (cổng và khoá đọc từ config.xml của nó mỗi lần gọi)."""

    def __init__(self, tep):
        self.tep = tep

    def goi(self, duong, body=None, method=None, het_gio=6):
        gui = ET.parse(self.tep).getroot().find('gui')
        cong = (gui.findtext('address') or '').strip().rsplit(':', 1)[-1]
        if not cong.isdigit():
            raise OSError('phần đồng bộ đi kèm chưa có cổng giao diện')
        goc = ('https' if gui.get('tls') == 'true' else 'http') + '://127.0.0.1:' + cong
        q = urllib.request.Request(goc + duong, data=json.dumps(body).encode('utf-8') if body is not None else None,
                                   headers={'X-API-Key': (gui.findtext('apikey') or '').strip(), 'Content-Type': 'application/json'},
                                   method=method or ('POST' if body is not None else 'GET'))
        ctx = ssl._create_unverified_context() if goc.startswith('https') else None    # chứng chỉ tự ký của Syncthing, chỉ ở 127.0.0.1
        with urllib.request.urlopen(q, timeout=het_gio, context=ctx) as r:
            t = r.read().decode('utf-8')
        return json.loads(t) if t.strip() else None


def _cung(a, b):
    return os.path.normcase(os.path.normpath(str(a or '').rstrip('\\/'))) == os.path.normcase(os.path.normpath(str(b or '').rstrip('\\/')))


def _co_may(f, mc):
    return any(d.get('deviceID') == mc for d in f.get('devices') or [])


def dat_loc(thu_muc):
    """Đặt .stignore danh sách trắng của may_cai (chỉ tin nhắn trong _hop-thu) rồi đọc lại cho chắc. Không đúng thì OSError."""
    import may_cai
    may_cai.dat_stignore(thu_muc)
    with open(os.path.join(thu_muc, '.stignore'), encoding='utf-8-sig') as f:
        if f.read() != may_cai.STIGNORE:
            raise OSError('.stignore của thư mục làm việc chưa đúng')


def _them_thu_muc(st, ma, nhan, duong, loai, mc):
    f = st.goi('/rest/config/defaults/folder') or {}
    f.update(id=ma, label=nhan or ma, path=duong, type=loai, devices=[{'deviceID': mc}], paused=False)
    st.goi('/rest/config/folders', f)


def buoc(thu_muc, st, mc):
    """Một lượt. Trả trạng thái: 'cho_duyet' (đã gọi máy chủ, chưa được chia thư mục bàn) hay 'da_duyet' (thư mục bàn đã vào thư mục làm việc).
    Lỗi gọi Syncthing thì ném (OSError, ValueError...)."""
    toi = (st.goi('/rest/system/status') or {}).get('myID') or ''
    if _MA.fullmatch(toi):
        NX['ma'] = toi[:7]
    if toi == mc:
        raise ValueError('máy này chính là máy chủ')
    if not any(d.get('deviceID') == mc for d in st.goi('/rest/config/devices') or []):
        d = st.goi('/rest/config/defaults/device') or {}
        d.update(deviceID=mc, name='May chu', addresses=['dynamic'], introducer=False, autoAcceptFolders=False, paused=False)
        st.goi('/rest/config/devices', d)
    ds = st.goi('/rest/config/folders') or []
    ban = next((f for f in ds if _cung(f.get('path'), thu_muc) and _co_may(f, mc)), None)
    co_chung = any(f.get('id') == MA_CHUNG for f in ds)
    cho = st.goi('/rest/cluster/pending/folders?device=' + urllib.parse.quote(mc, safe='')) or {}
    for ma, v in sorted(cho.items()):
        moi = ((v or {}).get('offeredBy') or {}).get(mc)
        if not isinstance(moi, dict) or any(f.get('id') == ma for f in ds):
            continue
        nhan = ' '.join(str(moi.get('label') or '').split())[:40]
        if ban is None and ma.lower().startswith(TIEN_TO_BAN) and not any(_cung(f.get('path'), thu_muc) for f in ds):
            os.makedirs(thu_muc, exist_ok=True)
            dat_loc(thu_muc)            # .stignore danh sách trắng có trước khi thư mục làm việc vào Syncthing; hỏng thì ném, không nhận
            _them_thu_muc(st, ma, nhan, thu_muc, 'sendreceive', mc)
            ban = {'id': ma, 'label': nhan}
        elif ma == MA_CHUNG and not co_chung:
            chung = os.path.join(os.path.dirname(os.path.normpath(thu_muc)), 'Chung')
            if not os.path.exists(chung) or (os.path.isdir(chung) and not os.listdir(chung)):
                _them_thu_muc(st, ma, nhan or 'Chung', chung, 'receiveonly', mc)
                co_chung = True
    if ban is not None:
        NX['ten'] = ' '.join(str(ban.get('label') or '').split())[:40]
        return 'da_duyet'
    return 'cho_duyet'


def xem():
    """Cho màn khoá: {'ma', 'tt', 'ten'}."""
    return dict(NX)


def vong(thu_muc, co_tai_khoan, st=None, mc=None, dung=None, ngu=time.sleep, ghi=None):
    """Chạy nền trên máy cài bằng tệp cài (không phải máy chủ). co_tai_khoan(): bàn đã có tài khoản chưa. Có tài khoản thì thôi,
    trừ khi lượt này vừa nhận thư mục bàn mà Chung chưa về: còn thử nhận Chung thêm mười phút."""
    mc = ma_may_chu() if mc is None else mc
    if not mc:
        NX['tt'] = 'khong'
        return
    if st is None:
        import may_cai
        st = St(may_cai.cau_hinh_kem())
    dung = dung or threading.Event()
    cu, het = '', None
    while not dung.is_set():
        co = False
        try:
            co = bool(co_tai_khoan())
        except Exception:
            pass
        if co and het is None:
            return
        if het is not None and time.time() > het:
            return
        try:
            NX['tt'] = tt = buoc(thu_muc, st, mc)
        except Exception as e:
            NX['tt'] = tt = 'cho_st'
            if ghi and cu != 'loi-' + type(e).__name__:
                ghi('noi-xa: chua goi duoc phan dong bo di kem (%s)' % type(e).__name__)
                cu = 'loi-' + type(e).__name__
        else:
            if tt != cu and ghi:
                ghi('noi-xa: %s' % tt)
            cu = tt
            if tt == 'da_duyet' and het is None:
                het = time.time() + 600
        ngu(NHIP_XONG if tt == 'da_duyet' else NHIP)
