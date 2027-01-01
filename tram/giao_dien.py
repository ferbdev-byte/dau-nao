# -*- coding: utf-8 -*-
"""Giao diện của Bàn Việc: trang Bàn Việc (ban-viec.html, giao diện mới B24) chạy trên máy này và mở trong cửa sổ riêng. Không còn cửa sổ lệnh.
Một trang cho mọi ca (B24-7): không còn trang cũ, đường /cu, /moi; đường trang lạ, Host lạ hay thiếu tệp ra màn lỗi kiểu mới (M24).

Bàn làm việc của nhân viên: lấy tài liệu, tài liệu đã lấy, việc được giao, và văn phòng của công ty như trên máy chủ.
Máy chủ chỉ nghe ở 127.0.0.1 nên Bàn Việc không gọi thẳng được: nó đọc bản trạng thái máy chủ ghi vào file trang-thai.json trong thư mục Chung/Claude
(đồng bộ về qua Syncthing), rồi thêm phần của riêng máy này. Bàn Việc chỉ xem được văn phòng; mọi lệnh điều hành đều bị từ chối.

Phải đăng nhập mới vào được (khoa.py): chưa đăng nhập thì trang chỉ nhận được một văn phòng trống và ô mật khẩu, mọi lệnh đều bị từ chối.

Trang chỉ nghe ở 127.0.0.1. Lệnh ghi (xin tài liệu, mở file, dừng Bàn Việc) phải có đầu X-Tram, nên trang web lạ trong trình duyệt
không gọi được. Mở file chỉ mở được file nằm trong Tai-lieu-nhan của thư mục làm việc.
"""
import collections
import http.server
import json
import os
import re
import secrets
import socketserver
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import webbrowser

import an_giang
import bo_file
import chon_ky_nang
import ghi_an_toan as gat
import giao_viec
import ke_toan
import gop_y
import gui_duyet
import ho_so
import hop_gui
import hop
import kenh
import khoa
import noi_xa
import lo_claude
import lay_lai
import thu_muc_chung
import ngan_hang
import tram
import tro_ly_zalo

CONG = 8766
COOKIE = 'banviec'
KHONG_KT = {'loi': 'Việc này chỉ dành cho tài khoản kế toán.'}
CHUA_VAO = {'loi': 'Chưa đăng nhập. Mở lại cửa sổ Bàn Việc rồi gõ mật khẩu.', 'khoa': True}
GUI_LEN = 'Gui-len'                       # file người dùng thả vào Bàn Việc nằm ở đây, trong thư mục làm việc
GUI_TOI_DA = 300 * 1024 * 1024
# B43 (luật của chủ): chỉ người dùng tự đẩy file lên Drive; hệ thống không tự lấy file nào. Các đường đưa file qua hộp thư đã bỏ.
DA_BO_GUI_FILE = ('/api/gui', '/api/ke-toan/gui', '/api/hop-gui', '/api/drive', '/api/xin', '/api/lay-chung', '/api/lay-lai')
KHONG_LAY_FILE = {'loi': 'Hệ thống không tự lấy file của bạn. Bấm Mở Drive rồi tự đưa file lên thư mục Drive của bạn.', 'mo_drive': True}
URL_DRIVE = 'https://drive.google.com/drive/my-drive'
URL_THUNG_RAC = 'https://drive.google.com/drive/trash'     # B53: file lỡ xoá khỏi Drive nằm ở đây 30 ngày; viết cứng, không nhận địa chỉ từ trang
# B49-2: người dùng tự chọn file trong trang; Bàn Việc chép thẳng vào thư mục bàn trên Drive của chính họ (lo_drive.thu_muc_lam), không chỗ nào khác
UP_DRIVE = collections.deque(maxlen=20)   # các lượt gần nhất {ma, ten, tt}: trang khớp theo ma (README của ban-viec, mục api.up)
CHUA_DRIVE = 'Chưa thấy thư mục Drive của bạn trên máy này. Làm xong màn Chuẩn bị máy, hay bấm "Mở Drive của tôi" rồi kéo file vào đó.'
CHUA_GAN = 'Máy này chưa được gắn thư mục Drive của bạn, nên chưa bỏ file được. Báo người điều hành gắn thư mục Drive cho bàn này.'


CHO_GIU = 'Đã giữ file trên máy này. Google Drive sẵn sàng là Bàn Việc tự bỏ vào và báo bạn.'
CHO_TOI_DA = 200                          # B68 phần 2: số file giữ tối đa trong hàng chờ trên máy
CHO_TONG = 2 * 1024 ** 3                  # và tổng dung lượng tối đa (2 GB): hàng chờ không làm đầy ổ máy người dùng
_CHO_KHOA = threading.Lock()
_CHO_LOI = set()                          # tên file trong hàng chờ đã ghi lỗi một lần (không ghi lại mỗi vòng)


def cho_drive(ld):
    """B68 phần 2: hàng chờ tạm trên máy người dùng (%LOCALAPPDATA%\\BanViec\\cho-drive, không phải Drive, không phải thư mục bàn):
    file người dùng thả vào khi Drive chưa sẵn sàng. lam\\<mã>\\ vào ngăn làm việc, duyet\\<mã>\\ vào ngăn Chờ duyệt; mỗi file một thư mục
    mã để giữ đúng tên gốc (hai file cùng tên không thành "(2)" trước khi tới Drive)."""
    return os.path.join(ld.goc, 'cho-drive')


def ds_cho(ld):
    """[(loại, đường dẫn)] các file đủ trong hàng chờ, cũ trước; bỏ qua tệp tạm đang ghi dở."""
    ra = []
    for loai in ('lam', 'duyet'):
        d = os.path.join(cho_drive(ld), loai)
        try:
            ds = [(m, t) for m in os.listdir(d) if os.path.isdir(os.path.join(d, m)) for t in os.listdir(os.path.join(d, m))]
        except OSError:
            continue
        for ma, ten in ds:
            p = os.path.join(d, ma, ten)
            if os.path.isfile(p) and not gat.MAU_TAM.match(ten):
                ra.append((loai, p))
    return sorted(ra, key=lambda x: os.path.getmtime(x[1]))


def day_cho(ld, tk):
    """B68 phần 2: Drive vừa sẵn sàng thì chép từng file đang giữ vào Drive (luu_gui, không đè), xoá bản giữ, báo như một lượt bỏ file.
    Trả số file đã bỏ. File không chép được thì giữ nguyên và ghi một lần vào nhật ký."""
    lam = ld.thu_muc_lam(tk) if ld else None
    if not lam or not os.path.isdir(lam):
        return 0
    n = 0
    with _CHO_KHOA:
        for loai, p in ds_cho(ld):
            ten = os.path.basename(p)
            try:
                dich = gui_duyet.ngan_cho(os.path.dirname(lam)) if loai == 'duyet' else lam
                with open(p, 'rb') as f:
                    moi = luu_gui(dich, ten, f.read, os.path.getsize(p), con='')
            except (ValueError, OSError) as e:
                if p not in _CHO_LOI:
                    _CHO_LOI.add(p)
                    ghi('tram', 'Chưa bỏ được file %s vào Drive: %s' % (ten, e if isinstance(e, ValueError) else 'không chép được'))
                continue
            try:
                os.remove(p)
                os.rmdir(os.path.dirname(p))
            except OSError:
                pass
            r = {'ma': secrets.token_hex(6), 'ten': moi, 'tt': 'xong', 'luc': int(time.time())}
            UP_DRIVE.append(r)
            bo_file.bao(S['thu_muc'], moi, r['luc'])
            ghi('tram', 'Drive đã sẵn sàng: đã bỏ file %s vào Drive' % moi)
            n += 1
    return n


GOI_GUONG = 86400                         # B68 phần 3: tự báo người điều hành khi Drive gương chưa thấy thư mục bàn, một lần mỗi ngày


def tu_goi_guong(ld, tk, now=None):
    """B68 phần 3: Drive trên máy ở chế độ Gương, đang chạy, có gốc Drive mà chưa thấy thư mục bàn: tự ghi can-giup.json như khi người dùng
    bấm Gọi người điều hành (Cần để ý trên trang điều hành), không chờ ai bấm. Đã báo trong GOI_GUONG giây thì thôi. Trả True khi vừa báo."""
    x = getattr(ld, 'thay_cuoi', None) or {}
    if not tk or not ld.du(tk) or x.get('ban') or x.get('che_do') != 'guong' or not (x.get('chay') and x.get('goc')):
        return False
    now = time.time() if now is None else now
    try:
        with open(os.path.join(S['thu_muc'], tram.HOP_THU, TEP_CAN_GIUP), encoding='utf-8') as f:
            if now - float(json.load(f).get('luc') or 0) < GOI_GUONG:
                return False
    except (OSError, ValueError, AttributeError, TypeError):
        pass
    goi_dieu_hanh(tk)
    return True


def vong_cho(ld, phien, ngu=time.sleep, mot_lan=False):
    """Vòng nền: có file đang giữ thì 5 giây một lần thử bỏ vào Drive; hàng chờ trống thì không làm gì."""
    while True:
        try:
            tu_goi_guong(ld, phien())
            if ds_cho(ld):
                ld.cho_trang()          # lượt kiểm nhanh, tự bật Drive (B68) như khi trang đang chờ
                day_cho(ld, phien())
        except Exception:
            pass
        if mot_lan:
            return
        ngu(5)


def bo_file_san(lam, ld, giu=False, cho=0):
    """B63: ô Bỏ file biết trước có bỏ được không, cùng một điều kiện với cổng /api/up-drive (lam = lo_drive.thu_muc_lam).
    Chưa được thì kèm câu vì sao (dòng chưa xong của màn Chuẩn bị máy) và nút sửa đúng của bước đó; ld: khoá lo_drive của /api/state."""
    if lam and os.path.isdir(lam):
        return {'san': True, 'cho': cho} if cho else {'san': True}
    if not isinstance(ld, dict):
        return {'san': False, 'cau': CHUA_GAN, 'nut': None, 'nut_phu': None, 'thu_lai': False}
    them = {'giu': bool(giu), 'cho': cho}     # B68 phần 2: giu đúng thì cổng /api/up-drive vẫn nhận file, giữ trên máy chờ Drive
    if ld.get('ly_do'):           # B68: câu nói đúng vì sao (Drive chưa cài, chưa chạy và đang tự bật, sai tài khoản, ...), kèm đúng nút của trường hợp đó
        return dict(them, san=False, cau='Chưa bỏ file vào Drive được. ' + ld['ly_do'], nut=ld.get('ly_nut'), nut_phu=ld.get('ly_nut_phu'),
                    thu_lai=bool(ld.get('thu_lai')))
    ly = next((d.get('cau') for d in ld.get('dong') or [] if isinstance(d, dict) and d.get('tt') in ('loi', 'cho', 'dang') and d.get('cau')), '')
    return dict(them, san=False, cau='Chưa bỏ file vào Drive được: chưa thấy thư mục Drive của bạn trên máy này.' + (' ' + ly if ly else ''),
                nut=ld.get('nut'), nut_phu=ld.get('nut_phu'), thu_lai=bool(ld.get('thu_lai')))


KHONG_CHEP = 'Không chép được file vào Drive. Bấm "Mở Drive của tôi" rồi kéo file vào đó.'
QUA_LON = 'File lớn hơn %d MB. Bấm "Mở Drive của tôi" rồi kéo file vào đó.'      # % số MB của GUI_TOI_DA lúc gửi
NHAT = collections.deque(maxlen=120)      # nhật ký của Bàn Việc: (giờ, ai, lời)
VIEC = {}                                 # tác nhân -> lời gần nhất
DA_KE = set()                             # file máy chủ vừa lấy lại đã ghi vào nhật ký
S = {'thu_muc': '', 'chung': '', 'tac_nhan': [], 'luong': [], 'bat_dau': time.time(), 'cong': CONG}
TRANG = 'ban-viec.html'                   # trang duy nhất của Bàn Việc (B24-7): giao diện mới cho mọi ca, không đường về trang cũ
TEP = {'/': (TRANG, 'text/html; charset=utf-8'), '/index.html': (TRANG, 'text/html; charset=utf-8'),
       '/an-giang.json': ('vendor/an-giang.json', 'application/json; charset=utf-8'),   # danh sách xã nằm trong thư mục vendor cạnh trang; trang không còn cảnh 3D (B45)
       '/huong-dan-ky-nang.mp4': ('vendor/huong-dan-ky-nang.mp4', 'video/mp4')}        # B81: video quay màn Kỹ năng thật, màn xem-video/ky-nang phát; video bỏ file B74 đã bỏ (B134)
DAU_TRANG = b'name="ban-viec-giao-dien"'   # dấu build_b24 đặt trong <head> của trang mới (P4)


def khoang_tep(dau_de, dai):
    """B74: đầu đề Range dạng 'bytes=a-b' (thẻ video tua trong tệp) thành (đầu, cuối) trong tệp dài `dai` byte. Không có, sai dạng, nhiều khoảng
    hay ngoài tệp thì None: gửi cả tệp."""
    m = re.fullmatch(r'bytes=(\d{0,12})-(\d{0,12})', (dau_de or '').strip())
    if not m or not (m.group(1) or m.group(2)):
        return None
    if m.group(1):
        a, b = int(m.group(1)), (min(int(m.group(2)), dai - 1) if m.group(2) else dai - 1)
    else:
        a, b = max(0, dai - int(m.group(2))), dai - 1
    return (a, b) if 0 <= a <= b < dai else None


def thu_muc_web():
    """Nơi để trang Bàn Việc: thư mục TRAM_WEB khi có đặt (chỉ thư mục đó), trong BanViec.exe (thư mục web), hay thư mục van-phong của mã nguồn
    khi chạy bằng Python. Chỉ nhận thư mục có ban-viec.html mang dấu ban-viec-giao-dien (P4): thư mục chỉ có trang cũ coi như thiếu tệp (M24)."""
    goc = os.path.dirname(os.path.abspath(__file__))
    ds = [os.environ['TRAM_WEB']] if os.environ.get('TRAM_WEB') else [os.path.join(getattr(sys, '_MEIPASS', goc), 'web'), os.path.join(goc, '..', 'van-phong')]
    for d in ds:
        try:
            with open(os.path.join(d, TRANG), 'rb') as f:
                if DAU_TRANG in f.read(4096):
                    return d
        except OSError:
            pass
    return ''


# Màn lỗi kiểu mới M24 cho GET đường trang (B24-7): thay chữ JSON thô. /api/* vẫn trả JSON như cũ (FR-002).
MAN_LOI = {'khong-co': ('Không có trang này', 'Bàn Việc không có trang ở địa chỉ này.', 'Về bàn làm việc'),
           'host': ('Không mở được trang này', 'Trang của Bàn Việc chỉ mở được trong cửa sổ Bàn Việc trên chính máy này. '
                    'Bấm đúp lối tắt Bàn Việc trên Desktop để mở.', ''),
           'thieu': ('Bàn Việc thiếu tệp giao diện', 'Chưa mở được bàn vì thiếu tệp giao diện. File của bạn vẫn an toàn trên máy này. '
                     'Nhờ người điều hành gửi lại tệp cài, bấm đúp để cài lại.', 'Thử lại')}
_DA_GHI_THIEU = set()                     # tệp thiếu đã ghi vào tram.log: mỗi tệp một dòng
API = '/api/'                             # tiền tố tách đường /api (trả JSON) với đường trang (màn M24); không phải một đường


def trang_loi(loai):
    """HTML của màn lỗi M24: một tệp, không mã, không tải gì thêm; màu DNA chung (hop.MAU). Tiêu đề bắt đầu "Bàn Việc" (H-032)."""
    tieu, chu, nut = MAN_LOI[loai]
    m = hop.MAU
    return ('<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta name="ban-viec-loi" content="1"><meta name="color-scheme" content="dark"><title>Bàn Việc · %s</title><style>'
            'body{margin:0;min-height:100vh;display:grid;place-items:center;background:%s;color:%s;font:15px/1.55 "Segoe UI",system-ui,sans-serif}'
            'main{max-width:30rem;margin:24px;padding:28px 32px;background:%s;border:1px solid %s;border-radius:12px}'
            'h1{margin:0 0 10px;font-size:20px;font-weight:600}p{margin:0;color:%s}'
            'a{display:inline-block;margin-top:20px;padding:8px 16px;border-radius:8px;background:%s;color:%s;text-decoration:none}'
            'a:focus-visible{outline:2px solid %s;outline-offset:2px}</style></head><body><main role="alert"><h1>%s</h1><p>%s</p>%s</main></body></html>'
            % (tieu, m['nen'], m['chu'], m['the'], m['tat'], m['chu2'], m['the2'], m['chu'], m['chu'], tieu, chu,
               '<a href="/">%s</a>' % nut if nut else '')).encode('utf-8')


def may_chu():
    """Bản trạng thái máy chủ ghi cho Bàn Việc, hoặc một văn phòng tối thiểu khi chưa đồng bộ được thư mục Chung."""
    p = os.path.join(S['chung'], 'trang-thai.json') if S['chung'] else ''
    try:
        cu = not p or time.time() - os.path.getmtime(p) > 900
    except OSError:
        cu = True
    if cu and callable(S.get('tim_chung')) and time.time() - S.get('tim_luc', 0) > 20:
        # thư mục Chung về sau lúc Bàn Việc mở, hoặc chỗ đang ghi trong cấu hình không còn đồng bộ: tìm lại, khỏi phải mở lại hay cài lại
        S['tim_luc'] = time.time()
        try:
            S['chung'] = S['tim_chung']() or S['chung']
        except Exception:
            pass
        p = os.path.join(S['chung'], 'trang-thai.json') if S['chung'] else ''
    try:
        with open(p, encoding='utf-8') as f:
            s = json.load(f)
        if isinstance(s, dict) and isinstance(s.get('staff'), list):
            s['_tuoi'] = max(0, time.time() - os.path.getmtime(p))
            return s
    except (OSError, ValueError):
        pass
    return van_phong_trong()


def xem_may_chu():
    """Máy này có thấy máy chủ không: (thư mục Chung đang dùng, tuổi bản trạng thái hoặc None, lý do khi không thấy)."""
    s = may_chu()
    p = S['chung'] or ''
    if s.get('_tuoi') is not None:
        return p, s['_tuoi'], ''
    if not p:
        return '', None, 'chua-tim-thay-thu-muc-chung'
    f = os.path.join(p, 'trang-thai.json')
    if not os.path.exists(f):
        return p, None, 'thu-muc-khong-co-ban-trang-thai'
    try:
        with open(f, encoding='utf-8') as fh:
            json.load(fh)
        return p, None, 'ban-trang-thai-khong-dung-dang'
    except Exception as e:
        return p, None, 'khong-doc-duoc-ban-trang-thai: ' + type(e).__name__


def van_phong_trong():
    """Một văn phòng tối thiểu, không có gì của công ty: dùng khi chưa đồng bộ được thư mục Chung, và khi chưa đăng nhập."""
    now, ten = time.time(), S.get('ten') or os.path.basename(S['thu_muc'].rstrip('\\/')) or 'Tôi'
    return {'kho': {'files': 0, 'bytes': 0, 'today': 0, 'free': 0}, 'hourly': [0] * 24, 'sync': {'running': False, 'devices': [], 'folders': [], 'syncing': 0},
            'brain': {'cli': False, 'active': False, 'busy': False, 'last': 0}, 'backup': {'installed': False, 'last': None}, 'report': {'last': None, 'last_t': 0, 'today': False},
            'cookie': {'count': 0}, 'models': [], 'ao': {'installed': False, 'ok': False, 'project': '', 'projects': []}, 'phong': [], 'skills': [], 'vai': [],
            'staff': [{'name': ten, 'files': 0, 'bytes': 0, 'today': 0, 'last': now, 'devices': [], 'agents': [], 'inbox': 0, 'doing': 0, 'done': 0, 'skills': []}],
            'started': now, 'ver': 1, 'guard': False, 'name': 'Bảo Long Scrap', 'org': 'Công Ty Bảo Long Scrap', '_tuoi': None}


def doc_ban_nay(thu_muc):
    """Phần riêng máy chủ ghi cho bàn này (_hop-thu\\ban-nay.json, bản 59): tên bàn trên máy chủ, thư mục, các máy, trợ lý của chính bàn này."""
    p = os.path.join(thu_muc, tram.HOP_THU, 'ban-nay.json')
    try:
        if os.path.getsize(p) > 500000:
            return None
        with open(p, encoding='utf-8') as f:
            j = json.load(f)
    except (OSError, ValueError):
        return None
    return j if isinstance(j, dict) and isinstance(j.get('ten'), str) and j['ten'] else None


def giao_dien_moi(bn=None):
    """Máy chủ có bật giao diện mới (bản 60) cho bàn này không: cờ giao_dien trong ban-nay.json. Người dùng không tự bật được.
    bn: ban-nay.json đã đọc trong cùng lượt (tệp tới 500 KB, B24 T046); None thì đọc lại."""
    return (bn or doc_ban_nay(S['thu_muc']) or {}).get('giao_dien') == 'moi'


def drive_cua_ban(bn=None):
    """Phần Drive máy chủ ghi cho bàn này (bản 60): file của bàn trong ba ngăn, lời nhắc, kệ đã duyệt. None khi máy chủ chưa ghi."""
    d = (bn or doc_ban_nay(S['thu_muc']) or {}).get('drive')
    return d if isinstance(d, dict) else None


def mo_cong_khai(s, rieng):
    """Bản chung bản 59 (cong_khai) chỉ có vài trường được phép công khai. Dựng lại khung trang cần: chỗ máy chủ không chia sẻ thì để trống và
    đánh dấu, trang ghi là không chia sẻ. Bàn của chính máy này lấy đủ phần riêng (ban-nay.json); bàn khác chỉ có kết nối, hoạt động, số trợ lý."""
    v = van_phong_trong()
    ten = rieng['ten'] if rieng else ''
    staff = []
    for u in s.get('staff') or []:
        if not isinstance(u, dict) or not isinstance(u.get('name'), str) or not u['name']:
            continue
        n = u.get('tro_ly') if isinstance(u.get('tro_ly'), int) and not isinstance(u.get('tro_ly'), bool) else 0
        x = {'name': u['name'], 'an': True, 'online': u.get('online') is True, 'hoat_dong': u.get('hoat_dong') is True,
             'lien_lac': u['lien_lac'] if isinstance(u.get('lien_lac'), (int, float)) else 0, 'files': 0, 'bytes': 0, 'today': 0, 'last': 0, 'devices': [],
             'agents': [{'name': '', 'active': True} for _ in range(max(0, min(n, 12)))], 'inbox': 0, 'doing': 0, 'done': 0, 'skills': []}
        if u['name'] == ten:
            for k in ('files', 'bytes', 'today', 'last', 'devices', 'agents', 'inbox', 'doing', 'done', 'skills'):
                y = rieng.get(k)
                if isinstance(y, list) if isinstance(x[k], list) else isinstance(y, (int, float)) and not isinstance(y, bool):
                    x[k] = y
            x['an'] = False
        staff.append(x)
    conf = s.get('conf') if isinstance(s.get('conf'), dict) else {}
    v.update(cong_khai=True, staff=staff or v['staff'], name=str(s.get('name') or v['name']), org=str(s.get('org') or v['org']), ver=s.get('ver') or 0,
             luc=s.get('luc') or 0, conf={'nhac_viec': str(conf.get('nhac_viec') or '')}, _tuoi=s.get('_tuoi'),
             phong=[{'ma': str(d.get('ma') or ''), 'ten': str(d.get('ten') or ''), 'mau': str(d.get('mau') or ''), 'noi': str(d.get('noi') or ''), 'st': 'an'}
                    for d in s.get('phong') or [] if isinstance(d, dict)])
    return v


def _claude(tk):
    """Khoá claude của /api/state (contracts/ban-viec-api-claude.md): chan tính lại ở mỗi lần hỏi; null khi máy không tự lo Claude."""
    lc = S.get('lo_claude')
    try:
        return lc.trang_thai(tk) if lc is not None else None
    except Exception:
        return None


CLAUDE_XONG = ('san-sang', 'tro-ly-nghi', 'chua-kiem-duoc', 'khong-ho-tro')   # như trang (man/cai-dat.js): người dùng không tự sửa được thì không chặn
CHUA_CHUAN_BI = 'Làm xong bước Chuẩn bị máy (Google Drive đúng tài khoản công ty và đăng nhập trợ lý) trước đã.'
CHUA_CHUAN_BI_KN = 'Bạn vẫn thêm được kỹ năng của mình. Kỹ năng của công ty sẽ về sau khi xong bước Chuẩn bị máy.'


def chuan_bi(tk):
    """B46 phần B: màn Chuẩn bị máy xong chưa. {'du', 'thieu': ['drive', 'claude']}. Chưa có phiên thì chưa đủ. Bước nào máy không có
    (bàn kế toán, máy không tự lo Claude) thì không chặn vì bước đó. Luật và kỹ năng công ty chỉ nạp khi đủ."""
    if not tk:
        return {'du': False, 'thieu': ['phien']}
    thieu = []
    ld = S.get('lo_drive')
    try:
        x = ld.xong(tk) if ld is not None else None
        if x is False:
            thieu.append('drive')
        elif x is True and not thu_bo(tk)['xong']:      # B63: Drive xong mà chưa bỏ thử được một file tới công ty thì chưa mở trang chính
            thieu.append('thu-bo')
    except Exception:
        thieu.append('drive')
    c = _claude(tk)
    if c and c.get('buoc') and c['buoc'] not in CLAUDE_XONG:
        thieu.append('claude')
    return {'du': not thieu, 'thieu': thieu}


TEP_THU = 'Tep-thu-Ban-Viec.txt'
CHU_TEP_THU = 'Tệp thử của Bàn Việc: kiểm tra bỏ file vào Google Drive tới công ty. Bạn xoá tệp này lúc nào cũng được.\r\n'
TT_THU_BO = ('nhan', 'tim')


def thu_bo(tk, bn=None):
    """B63: bước 3 của màn Chuẩn bị máy, "Thử bỏ 1 file": {xong, cau, nut, chang}. Xong khi công ty đã nhận một file của bàn này từ thư mục
    Drive hiện tại: danh sách file máy chủ ghi cho bàn có file, hay một lượt bỏ trên máy tới chặng "Công ty đã nhận". Xong rồi thì nhớ theo mã
    thư mục (lo-drive.json), không bắt làm lại. Bàn không có bước Drive thì xong (không chặn vì bước máy không có)."""
    ld = S.get('lo_drive')
    x = ld.xong(tk) if ld is not None else None
    if x is None or not hasattr(ld, 'thu_bo_xong'):      # luồng Drive không có bước này (bản cũ, máy giả): không chặn vì bước máy không có
        return {'xong': True, 'cau': '', 'nut': None, 'chang': ''}
    if ld.thu_bo_xong():
        return {'xong': True, 'cau': 'Công ty đã nhận file bạn bỏ vào Drive.', 'nut': None, 'chang': 'nhan'}
    if not x:
        return {'xong': False, 'cau': 'Làm xong bước Google Drive trước, rồi bỏ thử một file.', 'nut': None, 'chang': ''}
    d = drive_cua_ban(bn)
    vua = bo_file.chang(list(UP_DRIVE), d, time.time())
    if (d and d.get('tep')) or any(v.get('chang') in TT_THU_BO for v in vua):
        ld.dat_thu_bo()
        return {'xong': True, 'cau': 'Công ty đã nhận file bạn bỏ vào Drive.', 'nut': None, 'chang': 'nhan'}
    cho = next((v for v in reversed(vua) if v.get('chang') == 'drive'), None)
    if cho:
        return {'xong': False, 'cau': 'Đã lên Drive: %s. %s' % (cho['ten'], cho.get('cau') or ''), 'nut': None, 'chang': 'drive'}
    return {'xong': False, 'cau': ('Bấm Bỏ tệp thử: Bàn Việc tạo một tệp chữ nhỏ (%s) và bỏ vào Drive của bạn. Công ty nhận được tệp là xong, '
                                   'thường dưới %d phút.') % (TEP_THU, bo_file.CHO_PHUT),
            'nut': {'lenh': 'tep-thu', 'nhan': 'Bỏ tệp thử'}, 'chang': ''}


def bo_tep_thu(tk):
    """B63: lệnh tep-thu: chép tệp thử vào ngăn làm việc của thư mục bàn trên Drive như một lượt bỏ file (UP_DRIVE, báo máy chủ kéo ngay)."""
    ld = S.get('lo_drive')
    lam = ld.thu_muc_lam(tk) if ld else None
    if not lam or not os.path.isdir(lam):
        return {'loi': CHUA_DRIVE}
    b = CHU_TEP_THU.encode('utf-8')
    doc = __import__('io').BytesIO(b).read
    ten = luu_gui(lam, TEP_THU, doc, len(b), con='')
    r = {'ma': secrets.token_hex(6), 'ten': ten, 'tt': 'xong', 'luc': int(time.time())}
    UP_DRIVE.append(r)
    bo_file.bao(S['thu_muc'], ten, r['luc'])
    ghi('tram', 'Bỏ tệp thử vào Drive: ' + ten)
    return {'ok': True, 'ten': ten}


TEP_CAN_GIUP = 'can-giup.json'


def goi_dieu_hanh(tk):
    """B63: người dùng kẹt ở màn Chuẩn bị máy bấm Gọi người điều hành: ghi _hop-thu/can-giup.json (bước còn thiếu, câu đang hiện, câu Bàn Việc
    đang thấy); chẩn đoán đầy đủ đã nằm ở chan-doan-drive.json. Không đường dẫn, không email ngoài câu đã hiện cho chính người dùng."""
    t = {'v': 1, 'luc': int(time.time()), 'thieu': chuan_bi(tk)['thieu'][:4]}
    try:
        ld = S['lo_drive'].trang_thai(tk) if S.get('lo_drive') else None
    except Exception:
        ld = None
    if ld:
        t['drive'] = ld.get('buoc', '')
        t['cau'] = (ld.get('ly_do') or ' '.join(d.get('cau', '') for d in ld.get('dong') or [] if d.get('tt') in ('loi', 'cho', 'dang')))[:400]  # B68: lý do đúng trước
        t['thay'] = str(ld.get('thay') or '')[:300]
    gat.ghi_json(os.path.join(S['thu_muc'], tram.HOP_THU, TEP_CAN_GIUP), t, ma_hoa='utf-8', ensure_ascii=False)
    ghi('tram', 'Gọi người điều hành giúp màn Chuẩn bị máy')
    return {'ok': True}


def _ky_nang(cb):
    """Khoá tram.ky_nang (hợp đồng B45); chưa xong Chuẩn bị máy thì danh sách trống kèm câu vì sao."""
    lk = S.get('luat_ky_nang')
    if lk is None:
        return None
    try:
        t = lk.trang_thai()
    except Exception:
        return None
    if not cb['du']:     # B68 phần 2: kỹ năng của tôi không chờ bước Drive; kỹ năng công ty về sau khi xong Chuẩn bị máy
        t.update(dang=[d for d in t.get('dang') or [] if d.get('nguon') == 'toi'], kho=[], luat=[], cau=CHUA_CHUAN_BI_KN)
    return t


def _ten_chuan():
    """Khoá tram.ten_chuan (B52): bảng tên chuẩn máy chủ phát; None khi chưa có."""
    lk = S.get('luat_ky_nang')
    try:
        return lk.ten_chuan() if lk is not None else None
    except Exception:
        return None


# Lệnh POST vẫn qua khi đang ở màn chờ cài hay màn Đăng nhập Claude (Q3: thẻ Chuẩn bị máy làm việc và Google Drive)
MIEN_CHAN = ('/api/claude', '/api/cap-nhat', '/api/dang-nhap', '/api/doi-mat-khau', '/api/dang-xuat', '/api/dung', '/api/da-hieu',
             '/api/lo-drive', '/api/drive', '/api/mo-drive')


def _dang_chan():
    lc = S.get('lo_claude')
    try:
        return bool(lc is not None and lc.chan())
    except Exception:
        return False


CAP_TAI_KHOA, CAP_HONG_TOI_DA = 600, 3      # B83: khoá trang khi bản mới đang tải tối đa 10 phút; thay hỏng 3 lần thì thôi khoá


def cap_xem(S, now):
    """B83: phần cập nhật của trạng thái trang: {'khoa', 'so', 'buoc', 'cho', 'hong'}. khoa: trang che hết bằng màn Đang cập nhật,
    không bấm gì được tới khi xong (bản mới lên thì trang tự tải lại). Đã hỏng CAP_HONG_TOI_DA lần thì không khoá nữa, cho dùng tiếp."""
    dc, hong, tai = S.get('dang_cap'), S.get('hong', 0), S.get('dang_tai') or 0
    if isinstance(dc, dict):
        return {'khoa': hong < CAP_HONG_TOI_DA, 'so': dc.get('so') or 0, 'buoc': dc.get('buoc') or 'cho', 'cho': str(dc.get('cho') or '')[:120], 'hong': hong}
    if tai:
        return {'khoa': hong < CAP_HONG_TOI_DA and now - (S.get('tai_tu') or now) < CAP_TAI_KHOA, 'so': tai, 'buoc': 'tai', 'cho': '', 'hong': hong}
    return {'khoa': False, 'so': 0, 'buoc': '', 'cho': '', 'hong': hong}


def trang_thai_chung(tk=None, doi=False):
    """Trạng thái cho trang: văn phòng của máy chủ, cộng phần riêng của máy này trong khoá 'tram'.

    tk: tài khoản của phiên đã vào hẳn. Không có thì chỉ trả về một văn phòng trống và lời báo đang khoá: không việc, không file, không nhật ký.
    doi: phiên đã gõ đúng mật khẩu tạm nhưng chưa đặt tên và mật khẩu mới; vẫn là đang khoá, trang bày ô đặt tên và mật khẩu."""
    s = may_chu() if tk else van_phong_trong()
    rieng = doc_ban_nay(S['thu_muc']) if tk else None
    if s.get('cong_khai'):
        s = mo_cong_khai(s, rieng)
    for k in ('tasks', 'watch', 'ke_hoach', 'events'):
        s[k] = []
    s.update(last_event=0, now=time.time(), update={})
    if tk:
        t = trang_thai()
        t['khoa'] = {'can': False, 'quyen': [q for q in (tk.get('quyen') or []) if isinstance(q, str)][:8]}
        t['nguoi_dung'] = khoa.tinh_trang(S['thu_muc'])['ten']       # tên người dùng tự đặt lần đầu đăng nhập; 'ten' vẫn là tên bàn
        t['claude'] = _claude(tk)
        try:      # bản 63: thẻ Chuẩn bị máy làm việc; chỉ phiên đã vào hẳn mới có khoá này, null khi luồng không chạy được ở bàn này
            t['lo_drive'] = S['lo_drive'].trang_thai(tk) if S.get('lo_drive') else None
        except Exception:
            t['lo_drive'] = None
        t['chuan_bi'] = chuan_bi(tk)
        try:
            t['thu_bo'] = thu_bo(tk, rieng)               # B63: bước 3 của màn Chuẩn bị máy
        except Exception:
            t['thu_bo'] = None                     # B46 phần B: khoá màn chính tới khi Drive đúng tài khoản và Claude đã đăng nhập
        t['ky_nang'] = _ky_nang(t['chuan_bi'])
        try:
            lam = S['lo_drive'].thu_muc_lam(tk) if S.get('lo_drive') else None
        except Exception:
            lam = None
        ld = S.get('lo_drive')
        try:
            giu, cho = bool(ld and ld.du(tk)), len(ds_cho(ld)) if ld else 0
        except Exception:
            giu, cho = False, 0
        t['bo_file'] = bo_file_san(lam, t['lo_drive'], giu, cho)
        t['up_drive'] = bo_file.chang(list(UP_DRIVE), drive_cua_ban(rieng), time.time(),       # B57: chặng của từng file vừa bỏ
                                      (lambda ten: any(os.path.exists(os.path.join(d, ten)) for d in (lam, os.path.join(os.path.dirname(lam), gui_duyet.CHO))))
                                      if lam and os.path.isdir(lam) else None)      # B59: file gửi duyệt luôn nằm ở Chờ duyệt, không phải đã mất
        t['ten_chuan'] = _ten_chuan()
        t['theo_doi'] = S['theo_doi'].xem() if S.get('theo_doi') else None     # B87: tệp của bàn này máy chủ đã nhận, tới bước nào
        try:      # B265b: màn Trợ lý Zalo; chỉ bàn máy chủ gửi tệp và ghi duoc mới có khoá này, bàn khác không có khoá nên không có màn
            tz = tro_ly_zalo.xem(S['thu_muc'], t['now'])
        except Exception:
            tz = None
        if tz:
            t['tro_ly_zalo'] = tz
        for ten in gui_duyet.da_sua():          # B59: file bị trả lại vừa được sửa và lưu: báo máy chủ kéo ngay để người duyệt thấy bản mới
            bo_file.bao(S['thu_muc'], ten)
    else:
        rong = {'so': 0, 'ds': []}
        t = {'thu_muc': '', 'ten': S.get('ten') or os.path.basename(S['thu_muc'].rstrip('\\/')), 'phien_ban': tram.PHIEN_BAN, 'now': time.time(), 'bat_dau': S['bat_dau'],
             'song': sum(1 for th in S['luong'] if th.is_alive()), 'ban_moi': bool(S.get('ban_moi')), 'bat_buoc': bool(S.get('bat_buoc')), 'ban_moi_gi': list(S.get('ban_moi_gi') or []), 'ban_moi_so': S.get('ban_moi_so') or 0, 'thay_doi': tram.thay_doi_gan(), 'ban_da_xem': S.get('ban_da_xem') or tram.PHIEN_BAN, 'tac_nhan': [], 'viec': {'cho': rong, 'lam': rong, 'xong': rong},
             'nhan': [], 'so_nhan': 0, 'gui': [], 'so_gui': 0, 'nhat_ky': [], 'may': os.environ.get('COMPUTERNAME', '')[:40], 'khoa': dict(khoa.tinh_trang(S['thu_muc']), can=True, doi=bool(doi)),
             'claude': _claude(None), 'noi_xa': noi_xa.xem()}     # màn khoá: chỉ tiến trình cài và thanh nhắc (bản rút gọn, không nút); B264: mã máy để xin duyệt
        if t['noi_xa'].get('ten') and not S.get('ten'):
            t['ten'] = t['noi_xa']['ten']                 # B264: tên bàn máy chủ đặt khi duyệt (nhãn thư mục bàn), thay tên thư mục trên máy
    may = os.environ.get('COMPUTERNAME', '').lower()   # tên nhân viên là tên máy chủ đặt cho thư mục của máy này, không phải tên thư mục trên máy
    if rieng:
        t['ten'] = rieng['ten']                           # bản 59: máy chủ ghi thẳng vào hộp thư riêng, bản chung không còn tên máy
    else:
        for u in s.get('staff') or []:
            if may and any(str(d.get('name', '')).lower() == may for d in (u.get('devices') or []) if isinstance(d, dict)):
                t['ten'] = str(u.get('name') or t['ten'])
                break
    t['tuoi'] = s.pop('_tuoi', None)
    dem = S.get('dem_tu') or 0                            # B60: dải bản mới của trang: đã bấm Để sau chưa, còn mấy giây thì tự cập nhật
    t.update(ban_de_sau=bool(S.get('de_sau_luc')), tu_sau=max(1, int(dem + 60 - time.time())) if dem else 0)
    t['cap'] = cap_xem(S, time.time())                    # B83: màn Đang cập nhật chặn thao tác (đang thay, hay bản mới đang tải về)
    t['trang'] = 'moi'                                    # B34: trang đầu của bàn; B24-7 chỉ còn một trang (giữ trường cho /api, FR-002)
    kt = dict(kenh.KT)                                    # B44: máy này nối máy chủ không: hỏi kênh mạng nội bộ, không đoán theo tuổi bản chung
    t['noi'] = dict(S.get('noi') or {}) or {'tt': 'noi' if kt['noi'] else ('mat' if kt['luc'] else ''), 'lien_lac': kt['luc'] or None}
    # máy chủ tạm vắng (đang khởi động lại): chỉ theo dõi đổi khi đã vào hẳn, lúc khoá không có bản trạng thái nên luôn là lối cũ
    t['vang'] = theo_doi_vang(t['tuoi'], t['noi'].get('tt'), time.time()) if tk else tinh_vang(None, None, time.time())
    try:
        t['ver'] = int(os.path.getmtime(os.path.join(thu_muc_web(), TRANG)))   # C7: giờ sửa trang mới; trang tự tải lại khi đổi
    except OSError:
        t['ver'] = 0
    s['ver'] = '%s-%s' % (s.get('ver', 0), t['ver'])
    s['tram'] = t
    return s



def phien_hop_le(now=None):
    """Tài khoản của một phiên đang mở đã vào hẳn (không còn phải đổi mật khẩu), hoặc None. Chỉ đọc: vòng nền dùng hàm này, nên không
    gia hạn phiên nào (khoa.phien thì gia hạn mỗi lần gọi)."""
    now = time.time() if now is None else now
    ds = [dict(p) for p in list(khoa.PHIEN.values()) if isinstance(p, dict)]
    ds = [p for p in ds if not p.get('doi') and khoa.con_han(p, now)]
    if not ds:
        return None
    tk = khoa.doc(S['thu_muc'])
    if not tk or tk.get('khoa') or not any(p.get('tk') == tk.get('luc') for p in ds):
        return None
    return tk


def _lo_drive_bat(tk):
    """Một trong các đường tự bắt đầu của thẻ Chuẩn bị máy làm việc (contracts/tram-api-lo-drive.md mục 5). Không bao giờ làm hỏng câu trả lời."""
    ld = S.get('lo_drive')
    if ld and tk:
        try:
            ld.co_the_bat_dau(tk)
            if ld.xong(tk) is False:             # B53: cửa sổ đang chờ ở màn Chuẩn bị máy: tự kiểm lại vài giây một lần (không cài, không mở cửa sổ)
                ld.cho_trang()
        except Exception:
            pass


def tinh_vang(tuoi, noi_tt, now):
    """Máy chủ tạm vắng nhìn từ máy này (data-model §5). tuoi: tuổi bản trạng thái của máy chủ (giây) hay None; noi_tt: Syncthing trên máy
    này nói 'noi', 'mat' hay không rõ. Trong 720 giây đầu, hai ô trang cũ báo lỗi (Mất kết nối; Không rõ sau năm phút) thành 'tam':
    "Máy chủ đang khởi động lại", tự nối lại. Syncthing nói đang nối thì luôn 'cu' (máy chủ vẫn chạy). Quá 720 giây: lối cũ."""
    tam = tuoi is not None and tuoi <= 720 and (noi_tt == 'mat' or (noi_tt != 'noi' and tuoi > 300))
    return {'tt': 'tam' if tam else 'cu', 'tu': now - tuoi if tam else None}


def _da_ket_noi(tuoi, noi_tt):
    """Ô mà trang hiện "Đã kết nối" không kèm lời báo (mayChuTt, st 'ok')."""
    return tuoi is not None and noi_tt != 'mat' and tuoi <= (600 if noi_tt == 'noi' else 300)


_VANG = {'ket_noi': None, 'tu': 0.0}       # lần đọc trước có "Đã kết nối" không (None: chưa đọc), và máy chủ vắng từ lúc nào
_VANG_KHOA = threading.Lock()


def theo_doi_vang(tuoi, noi_tt, now):
    """tinh_vang, cộng một dòng nhật ký mỗi lần đổi giữa "Đã kết nối" và vắng (contracts/ban-viec-tam-vang.md); không ghi lặp mỗi lần đọc."""
    kn = _da_ket_noi(tuoi, noi_tt)
    with _VANG_KHOA:
        truoc, _VANG['ket_noi'] = _VANG['ket_noi'], kn
        if not kn and truoc is not False:
            _VANG['tu'] = now - tuoi if tuoi is not None else now
            if truoc:
                ghi('tram', 'Máy chủ vắng từ %s; Bàn Việc tự nối lại khi máy chủ lên.' % time.strftime('%H:%M', time.localtime(_VANG['tu'])))
        elif kn and truoc is False:
            ghi('tram', 'Đã nối lại máy chủ sau %d phút.' % max(1, round((now - _VANG['tu']) / 60)))
    return tinh_vang(tuoi, noi_tt, now)


def ghi(ai, loi):
    loi = str(loi).strip()
    if loi:
        NHAT.append((time.strftime('%H:%M'), ai, loi))
        if ai != 'tram':
            VIEC[ai] = loi


def _liet_ke(thu):
    try:
        with os.scandir(thu) as it:
            return list(it)
    except OSError:
        return []


def _viec(d, trang_thai, n=6):
    """Việc trong một ngăn hộp thư, mới nhất trước: (số phiếu, [{ten, luc, ket_qua}]).
    Giờ sửa lấy lúc liệt kê thư mục; chỉ mở n phiếu sẽ trả (B24 T046: trước đây mỗi lần trang hỏi đọc lại cả 5.000 phiếu)."""
    goc, tep = _liet_ke(d), []
    cho = [(d, goc)]
    for x in goc:
        try:
            if x.is_dir():
                cho.append((x.path, _liet_ke(x.path)))
        except OSError:
            pass
    for thu, ds in cho:
        for x in ds:
            try:
                if x.name.endswith('.md') and x.is_file():
                    tep.append((x.stat().st_mtime, x.path, thu))
            except OSError:
                pass
    tep.sort(key=lambda x: -x[0])
    so, ds = len(tep), []      # tên việc tới 300 ký tự (bản 59: Máy này có nút Xem cả việc; phiếu trên trang Việc được giao chỉ hiện ba dòng)
    for mt, p, thu in tep:
        if len(ds) >= n:
            break
        try:
            with open(p, encoding='utf-8-sig', errors='replace') as fh:
                text = fh.read(6000)
        except OSError:
            so -= 1              # phiếu vừa chuyển ngăn sau lúc liệt kê: như trước, không tính
            continue
        _meta, than = tram.tach(text)
        kq = ''
        if '## Kết quả' in than:
            than, kq = than.split('## Kết quả', 1)
        goi = []
        if trang_thai == 'xong' and tram.CONG_TY is not None:     # B78: thư viện có kỹ năng hợp việc này mà bàn chưa kéo về (màn nhắc, không tự kéo)
            try:
                goi = tram.CONG_TY.goi_y_viec(than)
            except Exception:     # noqa: BLE001  lời nhắc không được làm hỏng danh sách việc
                goi = []
        ds.append({'ten': tram.tieu_de(than, 300), 'luc': mt, 'ket_qua': ' '.join(kq.split())[:200], 'tt': trang_thai,
                   'ai': os.path.basename(thu) if thu != d else ''})
        if goi:                  # chỉ thêm khoá khi có gợi ý: khuôn danh sách việc cũ giữ nguyên
            ds[-1]['goi_y_kn'] = goi
    return so, ds


def trang_thai():
    hop = os.path.join(S['thu_muc'], tram.HOP_THU)
    viec = {}
    for k, tt in (('viec-moi', 'cho'), ('dang-lam', 'lam'), ('viec-xong', 'xong')):
        so, ds = _viec(os.path.join(hop, k), tt)
        viec[tt] = {'so': so, 'ds': ds}
    nhan = []
    d = os.path.join(S['thu_muc'], tram.NHAN)
    try:
        for f in os.listdir(d):
            p = os.path.join(d, f)
            if os.path.isfile(p):
                nhan.append({'ten': f, 'kb': max(1, os.path.getsize(p) // 1024), 'luc': os.path.getmtime(p)})
            elif os.path.isdir(p) and not f.startswith('.'):        # lấy cả thư mục từ máy chủ: một mục trên kệ
                nhan.append({'ten': f, 'kb': 0, 'luc': os.path.getmtime(p), 'muc': True})
    except OSError:
        pass
    nhan.sort(key=lambda x: -x['luc'])
    gui = []
    try:
        for f in os.listdir(os.path.join(S['thu_muc'], GUI_LEN)):
            p = os.path.join(S['thu_muc'], GUI_LEN, f)
            if os.path.isfile(p) and not f.startswith('.') and not gat.MAU_TAM.match(f):     # tệp tạm của luu_gui đang ghi hay sót
                gui.append({'ten': f, 'kb': max(1, os.path.getsize(p) // 1024), 'luc': os.path.getmtime(p)})
    except OSError:
        pass
    gui.sort(key=lambda x: -x['luc'])
    if S.get('hop_gui'):
        for x in gui[:5]:                # bản 59: máy chủ đã ký biên nhận file này chưa (chưa thì không nói là máy chủ đã nhận)
            x['tt'] = S['hop_gui'].tt_tep(x['ten'])
    song = sum(1 for th in S['luong'] if th.is_alive())
    try:
        ll = lay_lai.xem(S['thu_muc'], may=S['giu_tam'].xem() if S.get('giu_tam') else None)
    except OSError:
        ll = {'ds': [], 'so': 0, 'hom_nay': 0, 'loat': [], 'vua': []}
    for v in ll['vua']:              # máy chủ vừa chép lại file: ghi một dòng vào nhật ký của máy này, mỗi file một lần (lấy trên máy này thì đã ghi lúc bấm)
        if not v['ma'].startswith('may:') and (v['ma'], v['cho'], v['ten']) not in DA_KE:
            DA_KE.add((v['ma'], v['cho'], v['ten']))
            ghi('tram', 'Đã lấy lại file đã xoá: ' + '/'.join(x for x in (v['cho'], v['ten']) if x))
    bn = doc_ban_nay(S['thu_muc'])
    return {'thu_muc': S['thu_muc'], 'ten': S.get('ten') or os.path.basename(S['thu_muc'].rstrip('\\/')), 'phien_ban': tram.PHIEN_BAN, 'now': time.time(),
            'bat_dau': S['bat_dau'], 'song': song, 'gop_y': gop_y.xem(S['thu_muc']), 'an_giang': an_giang.xem(S['thu_muc']), 'lay_lai': ll, 'drive': S['drive'].xem() if S.get('drive') else None, 'hop_gui': S['hop_gui'].xem() if S.get('hop_gui') else None, 'van_de': S.get('van_de') or [], 'chung': thu_muc_chung.tom(S['thu_muc']), 'tro_ly': S.get('tro_ly') is not False, 'ban_moi': bool(S.get('ban_moi')), 'bat_buoc': bool(S.get('bat_buoc')),
            'ban_moi_gi': list(S.get('ban_moi_gi') or []), 'ban_moi_so': S.get('ban_moi_so') or 0, 'thay_doi': tram.thay_doi_gan(), 'ban_da_xem': S.get('ban_da_xem') or tram.PHIEN_BAN,
            'tac_nhan': [dict(t, viec=VIEC.get(t['ten'], 'Đang chờ việc'), vai_ten=ten_vai(S['chung'], t.get('vai')))
                         for t in S['tac_nhan']],
            'ho_so': ho_so.xem(S['thu_muc'], drive_cua_ban(bn), time.time()), 'giao_dien': 'moi' if giao_dien_moi(bn) else '',
            'duyet': _duyet_xem(), 'sep_day': ho_so.doc_sep_day(S['thu_muc']), 'giao': S['giao_viec'].xem() if S.get('giao_viec') else None,
            'xin': S['xin_tl'].tom() if S.get('xin_tl') else None,     # B80: số yêu cầu xin xem chờ mình; chi tiết đi cổng /api/xin-tai-lieu
            'tin': S['tin_nhan'].tom() if S.get('tin_nhan') else None,     # B73: chỉ số tin chưa đọc và tên người gửi tin mới nhất; chữ của tin đi cổng /api/tin-nhan
            'video_dau': S['video_dau'].xem() if S.get('video_dau') else None,     # B133: video lần đầu mở Bàn Việc: cần không, tệp có chưa, đã xem hết chưa
            'may_chu_luc': int((bn or {}).get('luc') or 0),
            'danh_gia': danh_gia(bn),
            'viec': viec, 'nhan': nhan[:12], 'so_nhan': len(nhan), 'gui': gui[:5], 'so_gui': len(gui),
            'nhat_ky': [{'luc': a, 'ai': b, 'loi': c} for a, b, c in list(NHAT)[-40:]][::-1]}


def danh_gia(bn):
    """B146: thẻ Nhờ khách đánh giá: link viết đánh giá Google và lời nhắn mẫu máy chủ gửi trong ban-nay.json (khoá danh_gia).
    Chỉ nhận link https của Google; sai dạng thì None (thẻ ẩn). Bàn Việc không tự gửi gì: người dùng tự chép rồi dán cho khách."""
    d = (bn or {}).get('danh_gia')
    if not isinstance(d, dict) or not isinstance(d.get('link'), str) or not isinstance(d.get('loi'), str):
        return None
    l = urllib.parse.urlsplit(d['link'])
    if l.scheme != 'https' or l.netloc not in ('www.google.com', 'g.page', 'search.google.com') or len(d['link']) > 500 or len(d['loi']) > 800 or d['link'] not in d['loi']:
        return None
    return {'link': d['link'], 'loi': d['loi']}


def ten_vai(chung, vai):
    """B24 P18: tên vai cho người đọc là tiêu đề đầu của Chung\\Claude\\vai\\<vai>\\VAI.md khi tiêu đề có dấu; không thì '' (trang ghi mã vai như
    trước). Chỉ đọc 4 KB đầu; tên vai sai dạng hay thiếu tệp thì ''. Chữ này là dữ liệu do công ty soạn, trang chỉ đặt qua textContent."""
    if not chung or not isinstance(vai, str) or not tram._TEN_KN.match(vai):
        return ''
    try:
        with open(os.path.join(chung, tram.VAI, vai, 'VAI.md'), encoding='utf-8-sig', errors='replace') as f:
            _, than = tram.tach(f.read(4096))
    except OSError:
        return ''
    for d in than.splitlines():
        m = re.match(r'#{1,6}\s+(.*\S)', d.strip())
        if m:
            ten = ' '.join(m.group(1).split())[:60]
            return ten if any(ord(c) > 127 for c in ten) else ''
    return ''


def _duyet_xem():
    """Bản 70: phần duyệt máy chủ ghi riêng cho bàn có quyền (danh sách chờ duyệt, sổ ai lấy tài liệu), kèm trả lời cho phiếu đã gửi. Bàn thường: None."""
    d = ho_so.doc_duyet(S['thu_muc'])
    return dict(d, tra=ho_so.tra_duyet(S['thu_muc'])) if d else None


# chương trình và kịch bản chạy được (như thienkhu/tai_lieu.CHAY): file nhận về mà là loại này thì không mở bằng một cú bấm
CHAY = re.compile(r'\.(exe|com|scr|pif|bat|cmd|ps1|psm1|psd1|vbs|vbe|js|jse|wsf|wsh|hta|msi|msp|mst|cpl|jar|reg|scf|inf|dll|sys|appref-ms|'
                  r'application|gadget|msc|chm|iso|img|vhd|vhdx|xll|library-ms|settingcontent-ms)$', re.I)


def _mo(p):
    try:
        os.startfile(p)
        return True
    except Exception:
        return False


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, code, obj, dau=()):
        b = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(b)))
        self.send_header('Cache-Control', 'no-store')
        for k, v in dau:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(b)

    def _ma_phien(self):
        for doan in (self.headers.get('Cookie') or '').split(';'):
            k, _, v = doan.strip().partition('=')
            if k == COOKIE:
                return v[:100]
        return ''

    def _tk(self):
        """Tài khoản của phiên đang đăng nhập, hoặc None."""
        return khoa.phien(S['thu_muc'], self._ma_phien())

    def _man_loi(self, code, loai):
        """Màn lỗi kiểu mới M24 cho GET đường trang (không phải /api)."""
        b = trang_loi(loai)
        self.send_response(code)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(b)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(b)

    def _thieu(self, web, ten):
        """Thiếu tệp giao diện: màn M24 trên cửa sổ, một dòng tram.log cho người gỡ lỗi (mỗi tệp một lần)."""
        k = (web, ten)
        if k not in _DA_GHI_THIEU:
            _DA_GHI_THIEU.add(k)
            hop._log('giao-dien: thiếu tệp giao diện %s (thư mục web: %s)' % (ten, web or 'không có thư mục nào mang trang mới'))
        return self._man_loi(404, 'thieu')

    def do_GET(self):
        duong = self.path.split('?', 1)[0]
        if self.headers.get('Host', '').split(':')[0] not in ('127.0.0.1', 'localhost'):     # trang lạ đổi tên miền của nó sang 127.0.0.1 (DNS rebinding) không đọc được gì
            if duong.startswith(API):
                return self._json(403, {'loi': 'Không được phép.'})
            return self._man_loi(403, 'host')
        if duong == '/' and '?' in self.path:     # B34: cửa sổ do chính Bàn Việc mở mang mã vào dùng một lần: đổi lấy phiên nhớ rồi về /
            vao = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get('vao', [''])[0][:100]
            ma = khoa.doi_ma_vao(S['thu_muc'], vao) if vao else ''
            if ma:
                self.send_response(303)
                self.send_header('Location', '/')
                self.send_header('Set-Cookie', '%s=%s; Path=/; HttpOnly; SameSite=Strict' % (COOKIE, ma))
                self.send_header('Cache-Control', 'no-store')
                self.send_header('Content-Length', '0')
                self.end_headers()
                return None
        if duong == '/huong-dan-ban-viec.mp4':      # B133: video lần đầu, tệp máy chủ gửi qua kênh bàn (video_dau.py), đọc từng khúc theo Range
            vd = S.get('video_dau')
            thu = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get('loai', [''])[0]      # B136: ?loai=day-du|nhan-vien, bản xem thử của người điều hành
            p = (vd.tep_thu(thu) if thu else vd.tep()) if vd else None
            if not p:
                return self._json(404, {'loi': 'Chưa có video.'})
            n = os.path.getsize(p)
            kh = khoang_tep(self.headers.get('Range'), n)
            dau, cuoi = kh or (0, n - 1)
            self.send_response(206 if kh else 200)
            self.send_header('Content-Type', 'video/mp4')
            self.send_header('Accept-Ranges', 'bytes')
            if kh:
                self.send_header('Content-Range', 'bytes %d-%d/%d' % (dau, cuoi, n))
            self.send_header('Content-Length', str(cuoi - dau + 1))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            try:
                with open(p, 'rb') as f:
                    f.seek(dau)
                    con = cuoi - dau + 1
                    while con > 0:
                        b = f.read(min(con, 1 << 20))
                        if not b:
                            break
                        self.wfile.write(b)
                        con -= len(b)
            except (ConnectionError, OSError):      # người xem tua: trình duyệt bỏ ngang lượt tải, không phải lỗi
                pass
            return None
        if duong in TEP:
            ten, kieu = TEP[duong]                  # B24-7: mọi ca một trang mới (chưa đăng nhập, bàn kế toán, phần riêng hỏng đều vậy)
            web = thu_muc_web()
            try:
                if not web:
                    raise OSError(ten)
                with open(os.path.join(web, ten), 'rb') as f:
                    b = f.read()
            except OSError:
                return self._thieu(web, ten)
            kh = khoang_tep(self.headers.get('Range'), len(b)) if kieu == 'video/mp4' else None
            self.send_response(206 if kh else 200)
            self.send_header('Content-Type', kieu)
            if kieu == 'video/mp4':                 # B74: không nhận Range thì trình duyệt không tua được video
                self.send_header('Accept-Ranges', 'bytes')
            if kh:
                self.send_header('Content-Range', 'bytes %d-%d/%d' % (kh[0], kh[1], len(b)))
                b = b[kh[0]:kh[1] + 1]
            self.send_header('Content-Length', str(len(b)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            try:
                self.wfile.write(b)
            except ConnectionError:                 # thẻ video bỏ ngang một lượt tải khi người xem tua: không phải lỗi
                pass
        elif not duong.startswith(API):             # /cu, /moi và mọi đường trang khác: màn "không có trang này" kiểu mới (M24)
            self._man_loi(404, 'khong-co')
        elif duong == '/api/state':
            now = time.time()
            if now - S.get('xem_luc', 0) > 30:            # B83: cửa sổ vừa mở: vòng chính xét bản mới ngay, không chờ lượt mỗi phút
                S.update(mo_luc=now, xet_ngay=True)
            S['xem_luc'] = now                            # có cửa sổ đang mở: bản mới tới khi đang mở thì đếm ngược 60 giây rồi mới thay
            r = self.headers.get('X-Ranh') or ''          # B60: trang kể bao lâu rồi không ai bấm phím, chuột (giây); trang cũ không kể: coi như vừa có người
            S['thao_tac_luc'] = max(S.get('thao_tac_luc', 0), now - int(r)) if r.isdigit() and len(r) < 8 else now
            if self.headers.get('X-Ban') == '1':          # đang bỏ file, có ô nhập hay hộp hỏi chưa gửi: không tự cập nhật
                S['ban_luc'] = now
            tk = self._tk()
            _lo_drive_bat(tk)                            # bản 63: phiên hợp lệ (cả phiên giữ lại qua tự cập nhật) tự bắt đầu chuẩn bị máy, một lần mỗi mã
            self._json(200, trang_thai_chung(tk, khoa.phai_doi(S['thu_muc'], self._ma_phien())))
        elif self.path == '/api/ping':
            self._json(200, {'tram': True, 'phien_ban': tram.PHIEN_BAN})
        elif not self._tk():
            self._json(401, CHUA_VAO)
        elif duong == '/api/ke-toan':
            if 'ke-toan' not in (self._tk().get('quyen') or []):
                return self._json(403, KHONG_KT)
            self._json(200, dict(ke_toan.xem(S['thu_muc']), quy_trinh=ke_toan.quy_trinh(S['chung'], S['thu_muc']), co_chung=bool(S['chung']), ngan_hang=ngan_hang.xem(S['thu_muc'])))
        elif duong == '/api/ke-toan/huong-dan':  # tờ hướng dẫn của công ty cho một việc của bàn kế toán
            if 'ke-toan' not in (self._tk().get('quyen') or []):
                return self._json(403, KHONG_KT)
            ma = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query).get('ma', [''])[0][:40]
            self._json(200, ke_toan.huong_dan(S['chung'], ma, S['thu_muc']) or {'loi': 'Công ty chưa có tờ hướng dẫn cho việc này.'})
        elif duong == '/api/thu-muc-chung':         # danh mục đủ của thư mục được chia sẻ: chỉ khi người dùng mở mục đó
            self._json(200, {'muc': thu_muc_chung.danh_muc(S['thu_muc'])})
        elif self.path.startswith('/api/tra-chung?ma='):
            ma = self.path.split('=', 1)[1][:40]
            self._json(200, (thu_muc_chung.tra(S['thu_muc'], ma) if all(c.isalnum() or c == '-' for c in ma) else None) or {})
        elif self.path == '/api/tt':
            self._json(200, trang_thai())
        elif self.path.startswith('/api/tra?ma='):
            ma = self.path.split('=', 1)[1][:60]
            j = tram.doc_tra(S['thu_muc'], ma) if all(c.isalnum() or c == '-' for c in ma) else None
            if j:
                chinh, ds = tram.noi_tra(j)
                j = dict(j, chinh=chinh)
            self._json(200, j or {})
        else:
            self._json(404, {'loi': 'Không có trang này.'})

    def _gui(self, con=GUI_LEN, loi_ghi='Gửi lên máy chủ: '):
        hg = S.get('hop_gui') if con == GUI_LEN else None
        try:
            ten = luu_gui(S['thu_muc'], urllib.parse.unquote(self.headers.get('X-Ten', '')), self.rfile.read, int(self.headers.get('Content-Length') or 0), con,
                          urllib.parse.unquote(self.headers.get('X-Duong', ''))[:600], cam=hg.cam if hg else None)
            if hg:                       # bản 59: mỗi file một giao dịch, máy chủ ký biên nhận khi nhận đủ, đúng mã băm
                p = os.path.join(S['thu_muc'], GUI_LEN, *ten.split('/'))
                hg.dang_ky(ten, hop_gui.sha256_tep(p), os.path.getsize(p))
            day_gom(con.split('/')[0].split('\\')[0], *((hop_gui.HOP_THU,) if hg else ()))
        except ValueError as e:
            return self._json(200, {'loi': str(e)})
        except OSError as e:
            return self._json(200, {'loi': 'Không lưu được file: %s' % e})
        ghi('tram', loi_ghi + ten)
        return self._json(200, {'ok': True, 'ten': ten})

    def _up_drive(self):
        """B49-2: một file người dùng tự chọn trong trang vào thẳng ngăn làm việc của thư mục bàn trên Drive của chính họ, Google Drive for
        desktop tự đẩy lên. Ghi tệp tạm cạnh đích rồi đổi tên, không đè (luu_gui). Luôn mã 200: {ok, ma, ten, tt} hay {loi}."""
        try:
            dai = int(self.headers.get('Content-Length') or 0)
        except ValueError:
            dai = 0
        da = [0]

        def doc(n):
            b = self.rfile.read(n)
            da[0] += len(b)
            return b
        ld = S.get('lo_drive')
        try:
            lam = ld.thu_muc_lam(self._tk()) if ld else None
            duyet = self.headers.get('X-Gui-Duyet') == '1'
            if (not lam or not os.path.isdir(lam)) and ld and ld.du(self._tk()):
                # B68 phần 2: Drive chưa sẵn sàng: giữ file trong hàng chờ trên máy này, tự bật Drive (lượt kiểm nhanh), sẵn sàng thì day_cho bỏ vào
                if dai > GUI_TOI_DA:
                    raise ValueError(QUA_LON % (GUI_TOI_DA // 1024 // 1024))
                dang = ds_cho(ld)
                if len(dang) >= CHO_TOI_DA or sum(os.path.getsize(p) for _l, p in dang) + dai > CHO_TONG:
                    raise ValueError('Đã giữ %d file trên máy chờ Drive. Chờ Drive sẵn sàng rồi bỏ tiếp.' % len(dang))
                ten = luu_gui(os.path.join(cho_drive(ld), 'duyet' if duyet else 'lam'), urllib.parse.unquote(self.headers.get('X-Ten', '')), doc, dai,
                              con=secrets.token_hex(6))
                ld.cho_trang()
                ghi('tram', 'Giữ file trên máy chờ Drive: ' + ten)
                return self._json(200, {'ok': True, 'ten': ten, 'tt': 'cho-drive', 'cau': CHO_GIU})
            if not lam or not os.path.isdir(lam):          # không tạo thư mục nào trên Drive: chỉ chép vào chỗ lượt kiểm đã thấy
                self._bo_than(dai, 4 * GUI_TOI_DA)
                return self._json(200, {'loi': CHUA_DRIVE, 'cho': True})     # B63: trang giữ file lại "chờ bỏ", sửa xong tự bỏ tiếp
            if duyet:                                      # B59: người dùng chọn "Bỏ vào và gửi duyệt luôn": file vào thẳng ngăn Chờ duyệt
                lam = gui_duyet.ngan_cho(os.path.dirname(lam))
            if dai > GUI_TOI_DA:
                raise ValueError(QUA_LON % (GUI_TOI_DA // 1024 // 1024))
            ten = luu_gui(lam, urllib.parse.unquote(self.headers.get('X-Ten', '')), doc, dai, con='')
        except (ValueError, OSError) as e:
            self._bo_than(max(0, dai - da[0]), 4 * GUI_TOI_DA)     # file người dùng chọn thường hơn 2 MB: đọc bỏ để câu lỗi tới được trang
            if isinstance(e, OSError):
                hop._log('up-drive: %s' % type(e).__name__)      # không ghi đường dẫn hay tên file vào tram.log
            return self._json(200, {'loi': str(e) if isinstance(e, ValueError) else KHONG_CHEP})
        # shortcut: Drive for desktop không báo đã đẩy xong; "xong" = file đã nằm đủ trong thư mục Drive của bạn, Drive tự đẩy khi có mạng.
        # Chặng sau (công ty đã nhận, tìm được) lấy từ danh sách file máy chủ ghi cho bàn (bo_file.chang); B57: báo máy chủ kéo ngay
        r = {'ma': secrets.token_hex(6), 'ten': ten, 'tt': 'xong', 'luc': int(time.time())}
        UP_DRIVE.append(r)
        bo_file.bao(S['thu_muc'], ten, r['luc'])
        ghi('tram', 'Bỏ file vào Drive: ' + ten)
        return self._json(200, dict(r, ok=True))

    def _bo_than(self, con=None, tran=2000000):
        """Đọc bỏ thân yêu cầu trước khi từ chối. Trả lời rồi đóng khi thân còn nằm trong ống thì Windows cắt kết nối, bên gọi nhận lỗi mạng thay cho câu từ chối.
        con: số byte thân còn lại khi đã đọc dở một phần (mặc định cả Content-Length). Thân lớn hơn tran thì chỉ đóng kết nối."""
        try:
            con = int(self.headers.get('Content-Length') or 0) if con is None else con
        except ValueError:
            con = 0
        if con > tran:
            self.close_connection = True
            return
        while con > 0:
            d = self.rfile.read(min(con, 65536))
            if not d:
                break
            con -= len(d)

    def do_POST(self):
        if self.headers.get('Host', '').split(':')[0] not in ('127.0.0.1', 'localhost') or not (self.headers.get('X-Tram') == '1' or self.headers.get('X-DauNao') == '1'):
            self._bo_than()
            return self._json(403, {'loi': 'Không được phép.'})
        if self.path not in ('/api/dang-nhap', '/api/doi-mat-khau', '/api/dang-xuat', '/api/cap-nhat', '/api/da-hieu', '/api/mo-cua-so') and not self._tk():
            self._bo_than()
            return self._json(401, CHUA_VAO)
        if self.path not in MIEN_CHAN and _dang_chan():
            self._bo_than()                                # công ty đã cấp Claude mà bàn chưa đăng nhập (hay đang cài lần đầu): chốt sau màn chặn
            return self._json(423, {'loi': lo_claude.CAU['can-dang-nhap'], 'dang_nhap_claude': True})
        if self.path in DA_BO_GUI_FILE:                    # B43: không đường nào đưa file người dùng lên máy chủ hay kéo file về qua hộp thư
            self._bo_than()
            return self._json(200, KHONG_LAY_FILE)
        if self.path == '/api/mo-drive':                   # B43: người dùng tự đưa file lên thư mục Drive của mình
            self._bo_than()
            return self._json(200, {'ok': True} if mo_drive(self._tk()) else {'loi': 'Không mở được Drive. Bấm lại sau ít phút.'})
        if self.path == '/api/mo-thung-rac':               # B53: người dùng tự lấy lại file lỡ xoá trong Thùng rác Drive của chính họ
            self._bo_than()
            try:
                return self._json(200, {'ok': True} if webbrowser.open(URL_THUNG_RAC) else {'loi': 'Không mở được Thùng rác của Drive. Bấm lại sau ít phút.'})
            except Exception:
                return self._json(200, {'loi': 'Không mở được Thùng rác của Drive. Bấm lại sau ít phút.'})
        if self.path == '/api/up-drive':                   # B49-2: thân là chính file người dùng tự chọn, không phải JSON
            return self._up_drive()
        if self.path == '/api/gui':
            return self._gui()
        if self.path == '/api/ke-toan/gui':     # kế toán thả file sổ sách: vào Ke-toan\<ngày hôm nay>, Syncthing tự đưa về máy chủ
            if 'ke-toan' not in (self._tk().get('quyen') or []):
                self._bo_than()
                return self._json(403, KHONG_KT)
            return self._gui(os.path.join(ke_toan.THU_MUC, time.strftime('%Y-%m-%d')), 'Bỏ vào sổ sách kế toán: ')
        tran = {'/api/ky-nang-them': 1200000, '/api/ky-nang': 1200000, '/api/giao-viec': 60000, '/api/tin-nhan': 16000, '/api/xin-tai-lieu': 4000}.get(self.path, 4000)    # kỹ năng: chữ tới 400 KB; giao việc: đoạn chữ tới 2000 ký tự, JSON thoát chữ có dấu
        try:
            if int(self.headers.get('Content-Length') or 0) > tran > 4000:
                self._bo_than()
                return self._json(413, {'loi': 'Kỹ năng quá lớn.' if self.path in ('/api/ky-nang-them', '/api/ky-nang') else 'Đoạn chữ quá dài.'})
            b = json.loads(self.rfile.read(min(int(self.headers.get('Content-Length') or 0), tran)).decode('utf-8') or '{}')
        except ValueError:
            return self._json(400, {'loi': 'Yêu cầu không đọc được.'})
        if not isinstance(b, dict):
            return self._json(400, {'loi': 'Yêu cầu không đọc được.'})
        if self.path == '/api/mo-cua-so':        # B34: BanViec.exe bấm đúp lần nữa nhờ tiến trình này mở (hay đưa lên) cửa sổ của nó. Chỉ mở cửa sổ, không trả gì
            threading.Thread(target=_mo_o_day, daemon=True).start()     # B37: trả lời ngay, lượt mở xếp hàng ở _MO_KHOA
            return self._json(200, {'ok': True})
        if self.path == '/api/dang-nhap':
            ma, loi = khoa.dang_nhap(S['thu_muc'], b.get('mat_khau'))
            if not ma:
                return self._json(200, {'loi': loi})
            kenh.nho_mat_khau(b.get('mat_khau'))     # B44: lần đầu nối kênh mạng nội bộ thì xin thẻ máy bằng chính mật khẩu này (chỉ trong bộ nhớ)
            doi = khoa.phai_doi(S['thu_muc'], ma)
            if not doi:
                ghi('tram', 'Đăng nhập vào Bàn Việc')
                _lo_drive_bat(khoa.phien(S['thu_muc'], ma))
            return self._json(200, {'ok': True, 'doi': doi}, [('Set-Cookie', '%s=%s; Path=/; HttpOnly; SameSite=Strict' % (COOKIE, ma))])
        if self.path == '/api/doi-mat-khau':     # lần đầu: đặt tên và mật khẩu mới thì mới vào được
            try:
                loi = khoa.doi_mat_khau(S['thu_muc'], self._ma_phien(), b.get('ten'), b.get('mat_khau'))
            except OSError as e:
                loi = 'Không lưu được mật khẩu mới: %s' % e
            if not loi:
                ghi('tram', 'Đặt tên và mật khẩu mới cho Bàn Việc')
                _lo_drive_bat(self._tk())
            return self._json(200, {'loi': loi} if loi else {'ok': True})
        if self.path == '/api/claude':           # ba lệnh cố định của Claude (lo_claude.LENH); trường khác bỏ qua
            lc, lenh = S.get('lo_claude'), b.get('lenh')
            if lc is None or lenh not in lo_claude.LENH:
                return self._json(200, {'loi': 'Lệnh không đúng.'})
            try:
                r = lc.lenh(lenh, khoa.tinh_trang(S['thu_muc']).get('ten') or S.get('ten') or '', os.environ.get('COMPUTERNAME', '')[:40])
            except Exception:
                r = {'loi': 'Chưa làm được. Bấm lại sau ít phút.'}
            if lenh == 'nhan-dieu-hanh' and r.get('ok'):
                ghi('tram', 'Đã nhắn người điều hành: bàn này chưa có tài khoản Claude')
                day_ngay(tram.HOP_THU)
            return self._json(200, r)
        if self.path == '/api/lo-drive':         # bản 63: các lệnh cố định của thẻ Chuẩn bị máy làm việc (lo_drive.LENH, có tao-gmail); trường khác bỏ qua
            ld, lenh = S.get('lo_drive'), b.get('lenh')
            if not ld:
                return self._json(200, {'loi': 'Bàn này chưa được chuẩn bị máy làm việc.'})
            if lenh in ('tep-thu', 'goi-dieu-hanh'):     # B63: bỏ tệp thử (bước 3), gọi người điều hành khi kẹt
                try:
                    return self._json(200, (bo_tep_thu if lenh == 'tep-thu' else goi_dieu_hanh)(self._tk()))
                except (OSError, ValueError):
                    return self._json(200, {'loi': 'Chưa làm được. Bấm lại sau ít phút.'})
            try:
                r = ld.lenh(lenh, self._tk())
            except Exception:
                r = {'loi': 'Chưa làm được. Bấm lại sau ít phút.'}
            if r.get('ok'):
                ghi('tram', ld.ghi_lenh(lenh))
                return self._json(200, {'ok': True})
            return self._json(200, {'loi': str(r.get('loi') or 'Chưa làm được.')})
        if self.path == '/api/chon-ky-nang':     # B86: hộp chọn của Windows thay ô chọn thư mục của trình duyệt (hộp xám "Tải lên trang web này?")
            if S.get('luat_ky_nang') is None:
                return self._json(200, {'loi': 'Máy này chưa có phần kỹ năng của trợ lý.'})
            return self._json(200, chon_ky_nang.chon(b.get('kieu'), tim_cua_so()))
        if self.path in ('/api/ky-nang', '/api/ky-nang-them', '/api/ho-so-tram', '/api/phan-hoi'):    # B46 phần B: kỹ năng, hồ sơ trạm, phản hồi "Chưa đúng" (B53); chỉ khi đủ Chuẩn bị máy
            lk = S.get('luat_ky_nang')
            if lk is None:
                return self._json(200, {'loi': 'Máy này chưa có phần kỹ năng của trợ lý.'})
            # B68 phần 2: thêm, bật, tắt, xoá, gửi người điều hành xem kỹ năng của tôi chỉ cần phiên và kênh máy chủ, không chờ bước Drive
            rieng = self.path == '/api/ky-nang-them' or (self.path == '/api/ky-nang' and b.get('lenh') != 'cai')
            if not rieng and not chuan_bi(self._tk())['du']:
                return self._json(200, {'loi': CHUA_CHUAN_BI})
            try:
                l = str(b.get('lenh') or '')
                r = (lk.tu_tao(l[len('tro-ly-'):], b.get('ma'), b.get('chu')) if self.path == '/api/ky-nang' and l.startswith('tro-ly-') else   # B79: đề xuất của trợ lý
                     lk.video(b.get('vi_tri'), b.get('het') is True) if self.path == '/api/ky-nang' and l == 'video' else      # B81: video bắt buộc màn Kỹ năng
                     lk.lenh(l, b.get('ma'), b.get('tang'), b.get('ly_do'), b.get('ds'), b.get('hanh'), b.get('chu')) if self.path == '/api/ky-nang' else
                     lk.them(b.get('ten'), b.get('tep'), gui=b.get('gui') is not False, rieng=b.get('rieng') is True) if self.path == '/api/ky-nang-them' else
                     lk.phan_hoi(b.get('viec'), b.get('cau_sua')) if self.path == '/api/phan-hoi' else lk.ho_so(b.get('tra_loi')))
            except Exception:
                r = {'loi': 'Chưa làm được. Bấm lại sau ít phút.'}
            if r.get('ok'):
                ghi('tram', {'/api/ky-nang': 'Kỹ năng của trợ lý: %s' % b.get('lenh'), '/api/ky-nang-them': 'Thêm kỹ năng của tôi',
                             '/api/ho-so-tram': 'Gửi hồ sơ trạm cho máy chủ', '/api/phan-hoi': 'Báo công ty một chỗ trợ lý làm chưa đúng'}[self.path])
            return self._json(200, r)
        if self.path == '/api/dang-xuat':
            khoa.dang_xuat(self._ma_phien())
            ghi('tram', 'Đăng xuất khỏi Bàn Việc')
            return self._json(200, {'ok': True}, [('Set-Cookie', '%s=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0' % COOKIE)])
        if self.path in ('/api/act', '/api/ask', '/api/skill'):   # trang văn phòng trên Bàn Việc chỉ để xem
            return self._json(200, {'error': 'Việc này chỉ làm được trên máy chủ. Bàn Việc chỉ xem được văn phòng.', 'answer': 'Hỏi Toà Điều hành chỉ dùng được trên máy chủ.'})
        if self.path == '/api/xin':
            try:
                if 'chon' in b:
                    ma = tram.xin_tai_lieu(S['thu_muc'], chon=int(b['chon']))
                    day_ngay(tram.HOP_THU)
                else:
                    hoi = ' '.join(str(b.get('hoi', '')).split())
                    if len(hoi) < 2:
                        return self._json(200, {'loi': 'Viết tên khách, số hợp đồng hoặc địa chỉ của tài liệu cần lấy.'})
                    ma = tram.xin_tai_lieu(S['thu_muc'], hoi=hoi)
                    ghi('tram', 'Xin tài liệu: ' + hoi[:80])
                    day_ngay(tram.HOP_THU)
            except (OSError, ValueError) as e:
                return self._json(200, {'loi': 'Không ghi được phiếu xin: %s' % e})
            return self._json(200, {'ma': ma})
        if self.path == '/api/ho-so':            # bản 60: mở hồ sơ, gắn và gỡ file, thôi gợi ý, mở file trên Drive, xin bản đã duyệt về máy
            lenh, hs, tep, now = b.get('lenh'), str(b.get('hs') or '')[:12], str(b.get('tep') or '')[:100], time.time()
            try:
                if lenh == 'mo':
                    ma = ho_so.mo(S['thu_muc'], b.get('ten'), b.get('kieu'), now)
                    ghi('tram', 'Mở hồ sơ %s' % ma)
                    day_ngay(tram.HOP_THU)
                    return self._json(200, {'ok': True, 'ma': ma})
                if lenh == 'gan':
                    ho_so.gan(S['thu_muc'], hs, tep, drive_cua_ban(), now)
                elif lenh == 'go':
                    ho_so.go(S['thu_muc'], hs, tep, now)
                elif lenh == 'bo-goi':
                    ho_so.bo_goi(S['thu_muc'], hs, tep)
                elif lenh in ('mo-drive', 'lay'):
                    if tep not in ho_so._bang(drive_cua_ban()):        # chỉ file máy chủ đã kể cho bàn này; trang không đưa được địa chỉ tự do
                        return self._json(200, {'loi': 'Không thấy file này trong lượt lấy Drive gần nhất.'})
                    link = 'https://drive.google.com/file/d/%s/view' % tep
                    if lenh == 'mo-drive':
                        webbrowser.open(link)
                        return self._json(200, {'ok': True})
                    ma = tram.xin_tai_lieu(S['thu_muc'], hoi=link)
                    ghi('tram', 'Xin một bản đã duyệt về máy')
                    day_ngay(tram.HOP_THU)
                    return self._json(200, {'ok': True, 'ma': ma})
                elif lenh == 'bao-tim':           # B72: ô Tìm báo câu vừa gõ và file mở từ kết quả (GIAO-THUC mục 25); tin đi theo lượt gửi thường
                    bo_file.bao_tim(S['thu_muc'], b.get('cau'), b.get('ten'), b.get('lay'), man=b.get('man'))
                    return self._json(200, {'ok': True})
                else:
                    return self._json(200, {'loi': 'Lệnh không hợp lệ.'})
            except ValueError as e:
                return self._json(200, {'loi': str(e)})
            except OSError as e:
                return self._json(200, {'loi': 'Không ghi được sổ hồ sơ: %s' % e})
            day_ngay(tram.HOP_THU)
            return self._json(200, {'ok': True})
        if self.path == '/api/duyet':            # bản 70: bàn có quyền duyệt hay trả lại một tài liệu chờ duyệt; máy chủ xét lại quyền và mã băm
            try:
                ma = ho_so.gui_duyet(S['thu_muc'], str(b.get('tep') or '')[:100], str(b.get('sha') or '')[:64],
                                     {'duyet': 'duyet', 'tra': 'tra'}.get(b.get('lenh')), b.get('ly'), time.time())
            except ValueError as e:
                return self._json(200, {'loi': str(e)})
            except OSError as e:
                return self._json(200, {'loi': 'Không ghi được phiếu duyệt: %s' % e})
            ghi('tram', 'Gửi phiếu %s một tài liệu' % ('duyệt' if b.get('lenh') == 'duyet' else 'trả lại'))
            day_ngay(tram.HOP_THU)
            return self._json(200, {'ok': True, 'ma': ma})
        if self.path == '/api/giao-viec':        # B65: tin giao_* chở nguyên tới máy chủ qua kênh bàn; 'mo' mở một file có trong việc bàn này thấy
            gv = S.get('giao_viec')
            if not gv:
                return self._json(200, {'loi': 'Phần giao việc chưa chạy trên máy này. Mở lại Bàn Việc giúp em.'})
            if b.get('loai') == 'mo':
                if not gv.tep_duoc_mo(b.get('tep')):
                    return self._json(200, {'loi': 'File này không có trong việc của bạn.'})
                webbrowser.open('https://drive.google.com/file/d/%s/view' % b['tep'])
                return self._json(200, {'ok': True})
            r = gv.hoi(b.get('loai'), b.get('d'))
            if r.get('error'):
                return self._json(200, dict(r, loi=str(r['error'])[:300]))
            if b.get('loai') in giao_viec.GHI and not r.get('cho_gui') and not giao_viec.im(b['loai'], b.get('d')):
                ghi('tram', {'giao_gui': 'Giao một việc', 'giao_bam': 'Bấm trên một thẻ việc được giao'}[b['loai']])
            return self._json(200, dict(r, ok=True))
        if self.path == '/api/tin-nhan':         # B73: nhắn tin giữa các bàn; bàn chỉ chở, máy chủ quyết ai đọc được gì
            tn = S.get('tin_nhan')
            if not tn:
                return self._json(200, {'loi': 'Phần nhắn tin chưa chạy trên máy này. Mở lại Bàn Việc giúp em.'})
            r = tn.hoi(b.get('loai'), b.get('d'))
            try:
                return self._json(200, {'loi': str(r['error'])[:300]} if r.get('error') else dict(r, ok=True))
            except ConnectionError:              # trang hỏi 3 giây một lần: người dùng rời màn giữa lượt thì trình duyệt bỏ ngang, không phải lỗi
                return
        if self.path == '/api/video-dau':        # B133: giây đang xem, đã xem hết, hay video lỗi (báo máy chủ, không khoá trang)
            vd = S.get('video_dau')
            if not vd:
                return self._json(200, {'loi': 'Phần video hướng dẫn chưa chạy trên máy này.'})
            return self._json(200, vd.ghi(b.get('vi_tri'), b.get('het') is True, b.get('loi') if isinstance(b.get('loi'), str) else None))
        if self.path == '/api/keo-ngay':         # B87: nhờ máy chủ kéo Drive ngay, hai phút một lần
            td = S.get('theo_doi')
            if not td:
                return self._json(200, {'loi': 'Phần theo dõi tài liệu chưa chạy trên máy này. Mở lại Bàn Việc giúp em.'})
            r = td.keo(time.time())
            if r.get('ok'):
                ghi('tram', 'Nhờ máy chủ kéo Drive ngay')
            return self._json(200, r)
        if self.path == '/api/xin-tai-lieu':     # B80: xin xem tài liệu thuộc bộ phận khác; bàn chỉ chở, máy chủ quyết ai duyệt, ai thấy tên gì
            xt = S.get('xin_tl')
            if not xt:
                return self._json(200, {'loi': 'Phần xin tài liệu chưa chạy trên máy này. Mở lại Bàn Việc giúp em.'})
            r = xt.hoi(b.get('lenh'), b)
            if r.get('error'):
                return self._json(200, {'loi': str(r['error'])[:300]})
            if b.get('lenh') in ('gui', 'bam'):
                ghi('tram', {'gui': 'Xin xem một tài liệu', 'bam': 'Xét một yêu cầu xin xem tài liệu'}[b['lenh']])
            try:
                return self._json(200, dict(xt.xem(), **dict(r, ok=True)))
            except ConnectionError:
                return
        if self.path == '/api/sep-day':          # B59 phần 2: sếp đưa file vào kho công ty, gửi cho bàn khác, thu hồi; bàn nhận báo đã xem, đã làm, nhờ chia sẻ
            lenh = b.get('lenh')
            try:
                if lenh == 'mo':                 # mở file được gửi trên Drive: chỉ mã Drive máy chủ đã ghi cho bàn này, rồi báo đã xem
                    x = next((x for x in (ho_so.doc_sep_day(S['thu_muc']) or {}).get('nhan') or [] if x['ma'] == b.get('goc') and x['tep']), None)
                    if not x:
                        return self._json(200, {'loi': 'File này không còn được gửi cho bạn.'})
                    webbrowser.open('https://drive.google.com/file/d/%s/view' % x['tep'])
                    if not x['da_xem']:
                        ho_so.gui_sep_day(S['thu_muc'], {'lenh': 'xem', 'goc': x['ma']}, time.time())
                else:
                    ho_so.gui_sep_day(S['thu_muc'], b, time.time())
            except ValueError as e:
                return self._json(200, {'loi': str(e)})
            except OSError as e:
                return self._json(200, {'loi': 'Không ghi được phiếu: %s' % e})
            if lenh in ('kho', 'gui', 'thu', 'lam', 'nho'):
                ghi('tram', {'kho': 'Đưa một file vào kho công ty', 'gui': 'Gửi một file cho người khác', 'thu': 'Thu hồi một file đã gửi',
                             'lam': 'Báo đã làm xong việc kèm file được gửi', 'nho': 'Nhờ sếp chia sẻ thư mục'}[lenh])
            day_ngay(tram.HOP_THU)
            return self._json(200, {'ok': True})
        if self.path == '/api/gui-duyet':        # B59: người dùng bấm Gửi sếp duyệt (chuyển file sang Chờ duyệt) hay Sửa và gửi lại (mở file bị trả lại)
            lenh, tep, now = b.get('lenh'), str(b.get('tep') or '')[:100], time.time()
            ld = S.get('lo_drive')
            try:
                lam = ld.thu_muc_lam(self._tk()) if ld else None
                if not lam or not os.path.isdir(lam):
                    raise ValueError(CHUA_DRIVE)
                if lenh == 'gui':
                    ten = gui_duyet.chuyen(os.path.dirname(lam), drive_cua_ban(), tep)
                    bo_file.bao(S['thu_muc'], ten, now)     # máy chủ kéo ngay (B57), người duyệt thấy sau chừng một phút
                    ghi('tram', 'Gửi duyệt: ' + ten)
                    return self._json(200, {'ok': True, 'ten': ten})
                if lenh == 'sua':
                    p = gui_duyet.mo_sua(os.path.dirname(lam), drive_cua_ban(), tep, now)
                    if CHAY.search(p) or not _mo(p):
                        return self._json(200, {'loi': 'Không mở được file này trên máy. Bấm Mở để sửa trên Drive.'})
                    ghi('tram', 'Mở file bị trả lại để sửa: ' + os.path.basename(p))
                    return self._json(200, {'ok': True})
                return self._json(200, {'loi': 'Lệnh không hợp lệ.'})
            except ValueError as e:
                return self._json(200, {'loi': str(e)})
            except OSError:
                hop._log('gui-duyet: loi chuyen file')          # không ghi đường dẫn hay tên file vào tram.log
                return self._json(200, {'loi': 'Không chuyển được file. File đang mở ở chương trình khác thì đóng lại rồi bấm lại.'})
        if self.path == '/api/gop-y':            # góp ý cho người điều hành: một file nhỏ trong hộp thư, tự đồng bộ về máy chủ
            try:
                ma = gop_y.gui(S['thu_muc'], b.get('loai'), b.get('noi_dung'), khoa.tinh_trang(S['thu_muc']).get('ten') or S.get('ten') or '', os.environ.get('COMPUTERNAME', ''))
            except ValueError as e:
                return self._json(200, {'loi': str(e)})
            except OSError as e:
                return self._json(200, {'loi': 'Không ghi được góp ý: %s' % e})
            ghi('tram', 'Đã gửi một góp ý cho người điều hành')
            day_ngay(tram.HOP_THU)
            return self._json(200, {'ok': True, 'ma': ma})
        if self.path == '/api/lay-lai':          # lấy lại file đã xoá: một file (hay một bản cũ của nó), một loạt xoá hàng loạt, hay tất cả
            gt = S.get('giu_tam')
            try:
                ban = b.get('ban') if isinstance(b.get('ban'), int) and not isinstance(b.get('ban'), bool) else None
                if b.get('bao') is not None:
                    ma, so, tai_may = lay_lai.xin(S['thu_muc'], bao=str(b.get('bao'))[:40], duong=str(b.get('duong', ''))[:400], nguon='may' if b.get('may') else 'chu',
                                                  ban=ban, may=gt.xem() if gt else None)
                else:
                    ma, so, tai_may = lay_lai.xin(S['thu_muc'], loat=str(b['loat'])[:60] if b.get('loat') else None, tat_ca=b.get('tat_ca') is True, may=gt.xem() if gt else None)
            except ValueError as e:
                return self._json(200, {'loi': str(e)})
            except OSError as e:
                return self._json(200, {'loi': 'Không ghi được phiếu xin lấy lại: %s' % e})
            ve, hong = [], ''
            for dot, duong in tai_may if gt else []:     # có bản tạm trên máy này: lấy ngay, không chờ máy chủ
                try:
                    ve.append(gt.lay(dot, duong))
                except (ValueError, OSError) as e:
                    hong = str(e)
            if so:
                ghi('tram', 'Xin máy chủ lấy lại %s đã xoá' % ('1 file' if so == 1 else '%d file' % so))
                day_ngay(tram.HOP_THU)
            if ve:
                ghi('tram', 'Đã lấy lại ngay trên máy này: ' + (ve[0] if len(ve) == 1 else '%d file' % len(ve)))
                day_ngay(*sorted({v.split('/')[0] if '/' in v else '' for v in ve}))
            if not so and not ve:
                return self._json(200, {'loi': hong or 'Không lấy lại được.'})
            return self._json(200, {'ok': True, 'ma': ma, 'so': so + len(ve), 'ngay': len(ve), 'canh': hong})
        if self.path == '/api/lay-chung':        # lấy một file của thư mục được chia sẻ: máy chủ chép vào Tai-lieu-nhan
            try:
                ma = thu_muc_chung.xin(S['thu_muc'], str(b.get('id', ''))[:120], str(b.get('duong', ''))[:500],
                                       thu=str(b['thu_muc'])[:500] if isinstance(b.get('thu_muc'), str) else None)
            except ValueError as e:
                return self._json(200, {'loi': str(e)})
            except OSError as e:
                return self._json(200, {'loi': 'Không ghi được phiếu xin: %s' % e})
            ghi('tram', 'Xin lấy “%s” từ thư mục được chia sẻ' % (str(b.get('duong') or b.get('thu_muc') or 'cả mục').split('/')[-1][:80]))
            day_ngay(tram.HOP_THU)
            return self._json(200, {'ok': True, 'ma': ma})
        if self.path == '/api/hop-gui':          # thư mục Gửi lên máy chủ: gửi ngay, bật tắt tự gửi, mở thư mục
            hg, lam = S.get('hop_gui'), str(b.get('lam', ''))
            if not hg or lam not in ('gui', 'tu_gui', 'mo', 'rut'):
                return self._json(200, {'loi': 'Bàn Việc này chưa có thư mục Gửi lên máy chủ.'})
            if lam == 'mo':
                return self._json(200, {'ok': True} if _mo(hg.hop) else {'loi': 'Không mở được. Thư mục: ' + hg.hop})
            if lam == 'tu_gui':
                hg.dat(b.get('bat') is True)
                ghi('tram', 'Tự gửi lúc %s: %s' % (hg.xem()['gio'], 'bật' if b.get('bat') is True else 'tắt, chỉ gửi khi bấm'))
                return self._json(200, {'ok': True})
            if lam == 'rut':                     # rút lại file gửi nhầm: máy chủ bỏ bản của nó và mọi bản cũ, file trên máy này cất về _Đã rút lại
                try:
                    hg.rut(str(b.get('ten', ''))[:500])
                except ValueError as e:
                    return self._json(200, {'loi': str(e)})
                ghi('tram', 'Rút lại file đã gửi: %s' % str(b.get('ten', ''))[:120])
                day_ngay(hop_gui.HOP_THU)
                return self._json(200, {'ok': True})
            n = hg.gui()
            if n:
                ghi('tram', 'Gửi ngay: đã đưa %d file trong thư mục Gửi lên máy chủ vào %s' % (n, GUI_LEN))
                day_ngay(GUI_LEN)
            return self._json(200, {'ok': True, 'so': n})
        if self.path == '/api/drive':            # Google Drive của người dùng: nối (đăng nhập Google trên máy này), lấy về ngay, ngắt
            dv, lam = S.get('drive'), str(b.get('lam', ''))
            if not dv or lam not in ('noi', 'keo', 'ngat', 'chon', 'link'):
                return self._json(200, {'loi': 'Bàn Việc này chưa lấy được Google Drive.'})
            try:
                if lam == 'chon':        # chọn lấy (thôi lấy) các mục do một tài khoản chia sẻ cho bàn này
                    dv.chon(str(b.get('chu', ''))[:200], b.get('lay') is not False)
                elif lam == 'link':      # lấy (thôi lấy) đúng một thư mục theo link
                    b['ma'] = dv.chon_link(str(b.get('url', ''))[:500], b.get('lay') is not False)
                else:
                    getattr(dv, lam)()
            except ValueError as e:
                return self._json(200, {'loi': str(e)})
            ghi('tram', {'noi': 'Mở trang đăng nhập Google Drive', 'keo': 'Lấy Google Drive về', 'ngat': 'Ngắt Google Drive khỏi máy này',
                         'chon': '%s các mục do %s chia sẻ' % ('Chọn lấy' if b.get('lay') is not False else 'Thôi lấy', str(b.get('chu', ''))[:80]),
                         'link': '%s thư mục Drive theo link (mã …%s)' % ('Chọn lấy' if b.get('lay') is not False else 'Thôi lấy', str(b.get('ma', ''))[-6:])}[lam])
            return self._json(200, {'ok': True})
        if self.path == '/api/chon-chung':       # Bàn Việc chưa tự tìm ra thư mục Chung: người dùng dán đường dẫn lấy trong Syncthing của máy này
            if not callable(S.get('luu_chung')):
                return self._json(200, {'loi': 'Bàn Việc này chưa nhận được việc chỉ chỗ thư mục Chung.'})
            try:
                S['chung'] = S['luu_chung'](str(b.get('duong', ''))[:400])
            except ValueError as e:
                return self._json(200, {'loi': str(e)})
            S['tim_luc'] = 0
            ghi('tram', 'Người dùng chỉ chỗ thư mục Chung của công ty trên máy này')
            return self._json(200, {'ok': True})
        if self.path == '/api/ke-toan/giai-trinh':   # kế toán nói một khoản tiền qua ngân hàng là khoản gì; lời giải trình tự đồng bộ về máy chủ
            if 'ke-toan' not in (self._tk().get('quyen') or []):
                return self._json(403, KHONG_KT)
            try:
                bd = ngan_hang.giai_trinh(S['thu_muc'], str(b.get('id', ''))[:64], b.get('loai'), str(b.get('ghi_chu') or '')[:2000], khoa.tinh_trang(S['thu_muc'])['ten'] or S.get('ten') or '')
            except ValueError as e:
                return self._json(200, {'loi': str(e)})
            except OSError as e:
                return self._json(200, {'loi': 'Không ghi được lời giải trình: %s' % e})
            ghi('tram', 'Giải trình một khoản tiền %s ngân hàng: %s' % ('vào' if bd['chieu'] == 'vao' else 'ra', bd['loai']))
            return self._json(200, {'ok': True})
        if self.path == '/api/ke-toan/so':       # sổ tháng này của một việc: chưa có thì tạo từ file mẫu của công ty, rồi mở bằng Excel
            if 'ke-toan' not in (self._tk().get('quyen') or []):
                return self._json(403, KHONG_KT)
            try:
                p, moi = ke_toan.lay_so(S['chung'], S['thu_muc'], str(b.get('ma', ''))[:40])
            except ValueError as e:
                return self._json(200, {'loi': str(e)})
            except OSError as e:
                return self._json(200, {'loi': 'Không tạo được sổ từ file mẫu: %s' % e})
            if moi:
                ghi('tram', 'Tạo sổ tháng này từ mẫu của công ty: ' + os.path.basename(p))
            return self._json(200, {'ok': True, 'ten': os.path.basename(p), 'moi': moi, 'mo': _mo(p)})
        if self.path == '/api/an-giang/sua':      # sửa trạng thái một xã của trang An Giang: ghi phiếu cho máy chủ, trang hiện ngay
            if not an_giang.xem(S['thu_muc']).get('sua'):
                return self._json(403, {'loi': 'Bàn này chưa được sửa trang An Giang. Nhờ người điều hành cho phép.'})
            try:
                an_giang.sua(S['thu_muc'], b.get('ma'), b.get('thay'))
            except ValueError as e:
                return self._json(200, {'loi': str(e)})
            except OSError as e:
                return self._json(200, {'loi': 'Không ghi được: %s' % e})
            ghi('tram', 'An Giang: lưu thay đổi cho %s' % str(b.get('ten') or b.get('ma') or '')[:80])
            return self._json(200, {'ok': True})
        if self.path == '/api/mo':
            goc = os.path.join(S['thu_muc'], tram.NHAN)
            os.makedirs(goc, exist_ok=True)
            ten = os.path.basename(str(b.get('ten', '')))
            p = os.path.join(goc, ten) if ten else goc
            if ten and CHAY.search(ten) and not b.get('noi'):
                return self._json(200, {'loi': 'File “%s” là chương trình hay kịch bản chạy được, không phải giấy tờ, nên Bàn Việc không mở nó. '
                                                'Đừng bấm đúp vào nó; hỏi người điều hành trước.' % ten})
            if b.get('noi') == 'lam':
                p = S['thu_muc']
            elif b.get('noi') == 'ke-toan':
                if 'ke-toan' not in (self._tk().get('quyen') or []):
                    return self._json(403, KHONG_KT)
                p = os.path.join(S['thu_muc'], ke_toan.THU_MUC)
                os.makedirs(p, exist_ok=True)
            ok = os.path.exists(p) and _mo(p)
            return self._json(200, {'ok': ok} if ok else {'loi': 'Không mở được. Thư mục: ' + goc})
        if self.path == '/api/cap-nhat' and b.get('lenh') == 'de-sau':      # B60: Để sau, hay Huỷ lần tự cập nhật: nửa giờ không đếm ngược lại
            now = time.time()
            if S.get('bat_buoc'):                   # B83: bản mới bắt buộc không có Để sau
                return self._json(200, {'loi': 'Bản này phải cập nhật. Bàn Việc tự cập nhật khi đếm xong.'})
            S.update(de_sau_luc=S.get('de_sau_luc') or now, hoan_toi=now + 1800, dem_tu=0)
            return self._json(200, {'ok': True})
        if self.path == '/api/cap-nhat':           # một lần bấm: Bàn Việc tự thay bản mới rồi chạy lại, trang tự tải lại. Không cần đăng nhập: nó chỉ chạy bản đã kiểm mã băm
            f = S.get('cap_nhat')
            if f and f():
                return self._json(200, {'ok': True})
            S.update(ban_moi=False, ban_moi_tu=time.time() + (1800 if not S.get('bat_buoc') else 60))   # không thay được (file bị giữ, thư mục không cho ghi): mở lại cho dùng tiếp; bản bắt buộc thử lại sau 1 phút (B83)
            return self._json(200, {'loi': 'Chưa cập nhật được: bản mới chưa về trọn, hoặc Bàn Việc không ghi được vào thư mục của nó. Bạn dùng tiếp được; %s nữa Bàn Việc thử lại.' % ('một phút' if S.get('bat_buoc') else 'nửa giờ')})
        if self.path == '/api/da-hieu':          # người dùng đã đọc bảng "bản mới có gì": từ giờ không nhắc lại bản này nữa
            if callable(S.get('da_hieu')):
                S['da_hieu']()
            else:
                S['ban_da_xem'] = tram.PHIEN_BAN
            return self._json(200, {'ok': True})
        if self.path == '/api/dung':
            self._json(200, {'ok': True})
            threading.Timer(0.4, lambda: (S['tat_khay']() if callable(S.get('tat_khay')) else None, os._exit(0))).start()
            return None
        return self._json(404, {'loi': 'Không có lệnh này.'})


# File Google Docs, Sheets, Slides trong ổ Google Drive trên máy (Google Drive for desktop) chỉ là lối tắt vài trăm byte trỏ lên mạng: không có nội dung.
# Nhận im thì máy chủ giữ một file rỗng ruột mà người gửi tưởng đã nộp xong.
LOI_TAT_GOOGLE = ('.gdoc', '.gsheet', '.gslides', '.gdraw', '.gform', '.gmap', '.gsite', '.gjam', '.gscript', '.gtable', '.gnote')
LOI_TAT_WINDOWS = ('.lnk', '.url')
LOI_GOOGLE = ('Đây là lối tắt tới Google Docs, không có nội dung bên trong. File nằm trong thư mục Drive của công ty thì không cần gửi: máy chủ tự lấy về; '
              'cần lấy thì dán link của nó vào ô Cần lấy giấy gì. File ở Drive riêng của bạn thì mở drive.google.com, chuột phải vào file, chọn Tải xuống rồi gửi file vừa tải.')


def day_ngay(*con):
    """Vừa ghi xong một phiếu hay một file vào thư mục làm việc: bảo Syncthing đưa đi liền, không chờ nó tự thấy."""
    kenh.day()               # B44: kênh mạng nội bộ chở ngay lượt sau
    f = S.get('quet_ngay')
    if callable(f):
        try:
            f(*con)
        except Exception:
            pass


_GOM = {'con': set(), 'hen': None}
_GOM_KHOA = threading.Lock()


def day_gom(*con):
    """Như day_ngay, nhưng gom: thả hàng nghìn file thì Syncthing quét mỗi giây một lần, không quét một lần cho mỗi file."""
    with _GOM_KHOA:
        _GOM['con'].update(con)
        if _GOM['hen']:
            return

        def chay():
            with _GOM_KHOA:
                c, _GOM['con'], _GOM['hen'] = tuple(sorted(_GOM['con'])), set(), None
            day_ngay(*c)
        _GOM['hen'] = threading.Timer(1.0, chay)
        _GOM['hen'].daemon = True
        _GOM['hen'].start()


TEN_RIENG = {'CON', 'PRN', 'AUX', 'NUL'} | {'%s%s' % (a, i) for a in ('COM', 'LPT') for i in '123456789¹²³'}   # ¹²³: Windows 10 cũng dành riêng
_TEN_KHOA = threading.Lock()      # nhiều file gửi cùng lúc: chọn tên và đặt file vào chỗ từng file một, không hai file giành một tên


def _sach(phan):
    phan = ''.join(c for c in str(phan) if c not in '<>:"/\\|?*' and ord(c) >= 32).strip().strip('.').strip()
    return phan[:100]


def luu_gui(thu_muc, ten, doc, dai, con=GUI_LEN, duong='', cam=None):
    """Lưu một file người dùng thả vào Bàn Việc vào một thư mục con của thư mục làm việc (mặc định Gui-len). Không đè file đang có. Trả về tên đã lưu.
    duong: thư mục con bên trong (thả cả thư mục thì giữ nguyên cây thư mục, hai file cùng tên ở hai thư mục không thành "(2)").
    cam(tên tính từ con): tên vừa rút lại, máy chủ còn canh chỗ đó (bản 59): không dùng, thêm (2)."""
    phan = [x for x in (_sach(p) for p in str(duong or '').replace('\\', '/').split('/')) if x and x not in ('.', '..')][:8]
    d = os.path.join(thu_muc, con, *phan)
    ten = os.path.basename(str(ten).replace('\\', '/')).strip().strip('.')
    ten = ''.join(c for c in ten if c not in '<>:"/\\|?*' and ord(c) >= 32)
    goc, duoi = os.path.splitext(ten)
    duoi = duoi[:20]
    toi_da = min(150, 230 - len(os.path.abspath(d))) if os.name == 'nt' else 150     # Windows: cả đường, kèm " (2)" và đuôi tạm, dưới 260 ký tự
    ten = (goc[:max(1, toi_da - len(duoi))] + duoi).rstrip(' .')     # tên dài: cắt phần tên, giữ đuôi file
    if not ten or ten.split('.', 1)[0].rstrip(' ').upper() in TEN_RIENG:     # CON, NUL, COM1...: Windows hiểu là thiết bị, không phải file
        raise ValueError('Tên file không dùng được. Đổi tên file rồi gửi lại.')
    if dai <= 0:
        raise ValueError('File rỗng (0 byte), không có gì để gửi.')
    if gat.MAU_TAM.match(ten):
        raise ValueError('Tên file giống file tạm của Bàn Việc. Đổi tên file rồi gửi lại.')
    if ten.lower().endswith(LOI_TAT_GOOGLE):
        raise ValueError(LOI_GOOGLE)
    if ten.lower().endswith(LOI_TAT_WINDOWS):
        raise ValueError('Đây là lối tắt, không phải tài liệu. Mở lối tắt ra, tìm file thật rồi gửi file đó.')
    if dai > GUI_TOI_DA:
        raise ValueError('File lớn hơn %d MB. Lưu thẳng file vào thư mục làm việc, máy tự đưa về máy chủ.' % (GUI_TOI_DA // 1024 // 1024))
    os.makedirs(d, exist_ok=True)
    tam = gat.ten_tam(os.path.join(d, ten))
    con = dai
    try:
        with open(tam, 'xb') as f:
            while con > 0:
                b = doc(min(con, 1024 * 1024))
                if not b:
                    break
                f.write(b)
                con -= len(b)
    except BaseException:
        gat.xoa_tam(tam)
        raise
    if con:
        gat.xoa_tam(tam)
        raise ValueError('File gửi dở chừng, thử lại.')
    goc, duoi = os.path.splitext(ten)
    with _TEN_KHOA:
        i = 1
        while os.path.exists(os.path.join(d, ten)) or (cam and cam('/'.join(phan + [ten]))):
            i += 1
            ten = '%s (%d)%s' % (goc, i, duoi)
        gat.thay_tam(tam, os.path.join(d, ten), khong_de=True)
    return '/'.join(phan + [ten])


class Sv(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = False


def dang_chay(cong=CONG):
    """Bàn Việc đã chạy sẵn trên máy này chưa. Bấm đúp BanViec.exe lần nữa thì chỉ mở lại cửa sổ, không chạy Bàn Việc thứ hai."""
    try:
        j = json.loads(urllib.request.urlopen('http://127.0.0.1:%d/api/ping' % cong, timeout=1.5).read().decode('utf-8'))
        return bool(j.get('tram'))
    except Exception:
        return False


_DANG_TAI = ('127.0.0.1:', 'http://127.0.0.1:', 'localhost:', 'http://localhost:')   # B37: cửa sổ ứng dụng vừa mở, trang chưa đặt tiêu đề
CHO_CUA_SO = 15         # B37: giây; vừa mở cửa sổ thì trong chừng này bấm lại chỉ chờ cửa sổ đó lên, không mở thêm
_MO = {'luc': 0.0}      # lúc tiến trình này vừa gọi Edge/Chrome mở cửa sổ
_MO_KHOA = threading.Lock()


def la_cua_so_ban_viec(lop, tieu_de):
    """Cửa sổ ứng dụng của Edge/Chrome là của Bàn Việc: tiêu đề "Bàn Việc…", hay (B37) còn là địa chỉ 127.0.0.1 khi trang đang tải.
    Cửa sổ trình duyệt thường có đuôi tên trình duyệt: không tính."""
    t = (tieu_de or '').strip()
    return lop == 'Chrome_WidgetWin_1' and t.startswith(('Bàn Việc',) + _DANG_TAI) and not t.endswith(('Edge', 'Chrome', 'Cốc Cốc'))


def tim_cua_so():
    """Cửa sổ Bàn Việc đang mở trên máy này (cửa sổ ứng dụng của Edge hay Chrome, tiêu đề bắt đầu bằng "Bàn Việc"), hay None.
    Cửa sổ trình duyệt thường có đuôi "- Microsoft Edge", "- Google Chrome": không tính, đó là một thẻ trong trình duyệt."""
    if os.name != 'nt':
        return None
    try:
        import ctypes
        from ctypes import wintypes as w
        u32 = ctypes.WinDLL('user32')
        ra = []

        def xem(h, _l):
            n = u32.GetWindowTextLengthW(h)
            if n <= 0 or not u32.IsWindowVisible(h):
                return True
            b = ctypes.create_unicode_buffer(n + 1)
            u32.GetWindowTextW(h, b, n + 1)
            c = ctypes.create_unicode_buffer(64)
            u32.GetClassNameW(h, c, 64)
            if la_cua_so_ban_viec(c.value, b.value):
                ra.append(h)
                return False
            return True
        u32.EnumWindows(ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)(xem), 0)
        return ra[0] if ra else None
    except Exception:
        return None


def dua_len(h):
    """Đưa một cửa sổ đã mở lên trước (đang thu nhỏ thì mở ra). Windows chặn chương trình chạy nền giành tiêu điểm: nhấn nhả phím Alt một lần
    (không gõ gì) là cách thường dùng để được phép. Trả về True khi cửa sổ đã ở trước."""
    try:
        import ctypes
        u32 = ctypes.WinDLL('user32')
        u32.ShowWindow(h, 9 if u32.IsIconic(h) else 5)          # SW_RESTORE, SW_SHOW
        if not u32.SetForegroundWindow(h):
            u32.keybd_event(0x12, 0, 0, 0)                       # Alt xuống
            u32.keybd_event(0x12, 0, 2, 0)                       # Alt lên
            u32.SetForegroundWindow(h)
        u32.BringWindowToTop(h)
        return u32.GetForegroundWindow() == h
    except Exception:
        return False


def mo_cua_so(cong=CONG, man=''):
    """Mở giao diện trong cửa sổ riêng của Edge hoặc Chrome (không thanh địa chỉ); không có thì mở bằng trình duyệt mặc định.
    Cửa sổ Bàn Việc đã mở rồi thì đưa cửa sổ đó lên trước, không mở thêm một cửa sổ nữa.
    B34: tiến trình khác (bấm đúp lần nữa, tệp cài) nhờ Bàn Việc đang chạy tự mở cửa sổ của nó, vì chỉ nó giữ phiên nhớ.
    B37: bấm 2-3 lần liền khi cửa sổ chưa kịp hiện (máy chậm, Edge mất vài giây) chỉ ra một cửa sổ: các lượt mở xếp hàng qua _MO_KHOA,
    lượt đến trong CHO_CUA_SO giây sau lần mở trước thì chờ cửa sổ đó lên rồi đưa lên, không gọi Edge/Chrome thêm lần nữa.
    man: màn mở khi bấm thông báo khay (B24 FR-030), chỉ một trong MAN_KHAY; cửa sổ đã mở thì chỉ đưa lên."""
    h = tim_cua_so()
    if h:
        dua_len(h)
        return True
    if S.get('sv'):
        return _mo_o_day(man)
    try:
        req = urllib.request.Request('http://127.0.0.1:%d/api/mo-cua-so' % cong, data=b'{}', method='POST',
                                     headers={'X-Tram': '1', 'Content-Type': 'application/json'})
        if json.loads(urllib.request.urlopen(req, timeout=3).read().decode('utf-8')).get('ok'):
            return True
    except Exception:
        if dang_chay(cong):     # B37: Bàn Việc kia còn sống, chỉ trả lời chậm: nó tự mở cửa sổ, ở đây không mở cửa sổ thứ hai
            return True
    return _mo_url('http://127.0.0.1:%d/' % cong)


def _mo_o_day(man=''):
    """B37: tiến trình đang phục vụ mở (hay đưa lên) cửa sổ của nó. Các lượt xếp hàng; lượt đến trong CHO_CUA_SO giây sau lần mở trước
    thì chờ cửa sổ đó hiện rồi đưa lên, không gọi Edge/Chrome thêm lần nữa. Quá CHO_CUA_SO mà cửa sổ vẫn chưa có thì lượt sau mở lại."""
    with _MO_KHOA:
        con = CHO_CUA_SO - (time.time() - _MO['luc'])
        h = cho_cua_so(con) if 0 < con <= CHO_CUA_SO else tim_cua_so()
        if h:
            dua_len(h)
            return True
        if 0 < con <= CHO_CUA_SO:
            return True
        return mo_tai_day(man)


def cho_cua_so(giay, buoc=0.25):
    """B37: chờ tối đa giay giây cho cửa sổ Bàn Việc hiện ra; trả cửa sổ hay None."""
    het = time.time() + max(0.0, giay)
    while True:
        h = tim_cua_so()
        if h or time.time() >= het:
            return h
        time.sleep(buoc)


MAN_KHAY = ('may-nay', 'viec-giao')     # màn thông báo khay được mở (contracts/trang-va-may-chu-ban-viec.md); tên khác thì mở trang đầu


def mo_tai_day(man=''):
    """Tiến trình đang phục vụ mở cửa sổ của nó: kèm mã vào dùng một lần khi máy có phiên nhớ, để cửa sổ vào thẳng không hỏi mật khẩu.
    man: mở thẳng màn đó (#man=, trang mới đọc khi tải), chỉ khi nằm trong MAN_KHAY."""
    vao = khoa.ma_vao()
    ok = _mo_url('http://127.0.0.1:%d/%s%s' % (S['cong'], '?vao=' + vao if vao else '', '#man=' + man if man in MAN_KHAY else ''))
    if ok:
        _MO['luc'] = time.time()
    return ok


BAO_KHAY = ('Bàn Việc vẫn chạy ở đây',
            'Cửa sổ đã đóng nhưng Bàn Việc vẫn trực: file vẫn gửi về máy chủ, trợ lý vẫn nhận việc. '
            'Bấm biểu tượng này để mở lại. Muốn tắt hẳn: bấm phải, chọn Thoát Bàn Việc.')


def canh_cua_so(co, bao):
    """B34: bấm X chỉ đóng cửa sổ trình duyệt, Bàn Việc vẫn chạy ở khay. Lần đầu trên máy cửa sổ đóng thì gọi bao() một lần (dòng nhắc ở khay);
    cờ S['co_khay'] trong thư mục dữ liệu giữ qua khởi động lại. co: lượt này còn thấy cửa sổ. Hai lượt vắng liền mới tính là đã đóng
    (tải lại trang hay đổi tiêu đề tạm vắng một lượt). Chưa từng thấy cửa sổ (chạy ngầm lúc bật máy) thì không nhắc. Trả về True khi vừa nhắc."""
    if co:
        S.update(co_cua_so=True, vang=0)
        return False
    if not S.get('co_cua_so'):
        return False
    S['vang'] = S.get('vang', 0) + 1
    if S['vang'] < 2:
        return False
    S['co_cua_so'] = False
    tep = S.get('co_khay') or ''
    if S.get('da_bao_khay') or (tep and os.path.exists(tep)):
        return False
    S['da_bao_khay'] = True                      # ghi cờ hỏng thì vẫn chỉ nhắc một lần trong tiến trình này
    try:
        gat.ghi_de(tep, '1', ma_hoa='utf-8')
    except OSError:
        pass
    bao()
    return True


def vung_lam_viec():
    """(rộng, cao) vùng làm việc của màn hình chính (trừ thanh tác vụ), hay None khi không hỏi được. Bàn Việc không khai DPI nên Windows trả
    theo điểm logic, cùng đơn vị với --window-size của Edge, Chrome."""
    if os.name != 'nt':
        return None
    try:
        import ctypes
        from ctypes import wintypes as w
        r = w.RECT()
        if ctypes.WinDLL('user32').SystemParametersInfoW(0x30, 0, ctypes.byref(r), 0):     # SPI_GETWORKAREA
            return r.right - r.left, r.bottom - r.top
    except Exception:
        pass
    return None


def mo_drive(tk):
    """B43: mở đúng thư mục Drive của bàn (lo_drive biết mã thư mục máy chủ cấp), không thì trang Drive. Địa chỉ viết cứng, không nhận từ trang."""
    ld = S.get('lo_drive')
    try:
        if ld and ld.lenh('mo-trang-ban', tk).get('ok'):
            return True
    except Exception:
        pass
    try:
        return bool(webbrowser.open(URL_DRIVE))
    except Exception:
        return False


def _mo_url(url):
    v = vung_lam_viec()
    co = '%d,%d' % ((min(1360, v[0]), min(900, v[1])) if v and v[0] > 0 and v[1] > 0 else (1360, 900))   # P10: không tràn màn nhỏ
    for goc in (os.environ.get('ProgramFiles(x86)', ''), os.environ.get('ProgramFiles', ''), os.environ.get('LOCALAPPDATA', '')):
        for duoi in (r'Microsoft\Edge\Application\msedge.exe', r'Google\Chrome\Application\chrome.exe'):
            p = os.path.join(goc, duoi)
            if goc and os.path.isfile(p):
                try:
                    subprocess.Popen([p, '--app=' + url, '--window-size=' + co], close_fds=True)
                    return True
                except OSError:
                    continue
    try:
        return bool(webbrowser.open(url))
    except Exception:
        return False


def bat(thu_muc, tac_nhan, luong, chung=''):
    """Bật máy chủ giao diện. Trả về cổng, hoặc 0 nếu không mở được cổng nào."""
    S.update(thu_muc=thu_muc, chung=chung or '', tac_nhan=tac_nhan, luong=luong, bat_dau=time.time())
    for cong in (CONG, CONG + 1, CONG + 2):
        try:
            sv = Sv(('127.0.0.1', cong), H)
        except OSError:
            continue
        S.update(cong=cong, sv=True)            # sv: tiến trình này phục vụ cửa sổ (mo_cua_so mở thẳng, kèm mã vào)
        threading.Thread(target=sv.serve_forever, daemon=True).start()
        return cong
    return 0
