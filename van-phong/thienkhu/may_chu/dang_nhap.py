# -*- coding: utf-8 -*-
"""Đăng nhập trang điều hành: đọc ghi bản mật khẩu và khoá máy, đếm lần sai, giữ các phiên đã đăng xuất, trả lời /api/dang-nhap.

Quy tắc nằm trong thienkhu/khoa_trang.py. Chưa có trang.khoa thì trang mở như trước và Cần để ý nhắc đặt mật khẩu; có rồi thì trang
điều hành và lệnh đổi trạng thái cần phiên đăng nhập. File có mà không đọc được thì đóng hết chứ không mở: người điều hành xoá file
đó trên máy host rồi đặt lại (docs/SO-TAY-SU-CO.md, mục Quên mật khẩu trang điều hành).

Đếm sai và danh sách phiên đã đăng xuất chỉ nằm trong bộ nhớ: máy chủ khởi động lại thì về không. Mỗi lần thử mật khẩu đi lần lượt
(một khoá), nên không ai thử song song được; sai năm lần liền thì khoá đăng nhập và báo người điều hành qua Telegram.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import khoa_trang  # noqa: E402

TRANG_KHOA = os.path.join(CONF_DIR, 'trang.khoa')   # {"v","kieu","vong","muoi","bam","bi_mat","luc"}: không có mật khẩu; ngoài kho, ngoài git
MAY_KHOA = os.path.join(CONF_DIR, 'may.khoa')       # {"v","khoa"}: khoá máy cho cửa MCP trên máy host; ngoài kho, ngoài git
TRANG_CAN_PHIEN = ('/', '/index.html', '/thu-3d')   # trang điều hành; thư viện vẽ và trang đăng nhập thì mở
LENH_CAN_PHIEN = ('/api/act', '/api/ask', '/api/skill', '/api/tai-lieu')
DUONG_DN = ('/api/dang-nhap', '/api/dat-mat-khau', '/api/dang-xuat')
DN = {'sai': 0, 'den': 0.0, 'huy': {}}               # sai liền mấy lần, khoá đăng nhập tới lúc nào, phiên đã đăng xuất (mã ngẫu nhiên → lúc bỏ khỏi sổ)
_so = threading.Lock()                               # giữ DN
_thu = threading.Lock()                              # mỗi lần thử mật khẩu đi lần lượt


def doc_ban():
    """(bản mật khẩu, hỏng). Chưa đặt mật khẩu: (None, False). File có mà không đọc được hay sai dạng: (None, True)."""
    try:
        with open(TRANG_KHOA, encoding='utf-8-sig') as f:
            b = json.load(f)
    except FileNotFoundError:
        return None, False
    except (OSError, ValueError):
        return None, True
    return (b, False) if khoa_trang.hop_le(b) else (None, True)


def _ghi(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tam', 'w', encoding='utf-8') as f:
        json.dump(obj, f)
    os.replace(path + '.tam', path)


def khoa_may():
    try:
        with open(MAY_KHOA, encoding='utf-8-sig') as f:
            k = json.load(f).get('khoa')
    except (OSError, ValueError, AttributeError):
        return ''
    return k if isinstance(k, str) and len(k) == 64 else ''


def _co_khoa_may():
    """Có mật khẩu thì phải có khoá máy cho cửa MCP; mất thì sinh lại (cửa đọc file mỗi lần gọi nên không cần khởi động lại)."""
    if not khoa_may():
        _ghi(MAY_KHOA, {'v': 1, 'khoa': khoa_trang.khoa_may_moi()})


def _phien(cookie, b, now):
    nn = khoa_trang.doc_phien(b, khoa_trang.lay_phien(cookie), now)
    if not nn:
        return None
    with _so:
        return None if nn in DN['huy'] else nn


def duoc_vao(cookie, now=None):
    """Có được mở trang điều hành không: chưa đặt mật khẩu thì được, file hỏng thì không, còn lại cần phiên còn hạn."""
    b, hong = doc_ban()
    if b is None:
        return not hong
    return bool(_phien(cookie, b, time.time() if now is None else now))


def duoc_lenh(duong, cookie, khoa_gui, body, now=None):
    """Lệnh đổi trạng thái có được làm không. Khoá máy chỉ mở đúng lệnh giao việc lớn (plan) qua /api/act."""
    b, hong = doc_ban()
    if b is None:
        return not hong
    if _phien(cookie, b, time.time() if now is None else now):
        return True
    return duong == '/api/act' and str(body.get('do', '')) == 'plan' and khoa_trang.dung_khoa_may(khoa_may(), khoa_gui)


def duoc_quan_tri(cookie, now=None):
    """AI khai thác tài liệu (Hỏi tài liệu Drive, /api/tai-lieu) chỉ dành cho quản trị viên đã đăng nhập, xét ở máy chủ: trang điều hành phải có
    mật khẩu (file đọc được) và yêu cầu phải mang phiên còn hạn. Khác duoc_lenh: chưa đặt mật khẩu thì KHÔNG mở, khoá máy của cửa MCP không mở,
    và không có gì trong thân yêu cầu chọn được người hỏi hay quyền. Trả về (được, lời báo)."""
    b, hong = doc_ban()
    if hong:
        return False, 'Không đọc được file mật khẩu của trang điều hành nên AI tài liệu đang đóng. Xem docs\\SO-TAY-SU-CO.md, mục Quên mật khẩu trang điều hành.'
    if b is None:
        return False, ('AI tài liệu chỉ dành cho quản trị viên đã đăng nhập. Trang điều hành chưa có mật khẩu: đặt mật khẩu (Tuỳ chọn, Mật khẩu và '
                       'đăng xuất) rồi đăng nhập.')
    if not _phien(cookie, b, time.time() if now is None else now):
        return False, 'Phiên quản trị đã hết hạn hay đã đăng xuất: đăng nhập lại để dùng AI tài liệu.'
    return True, ''


def tinh_trang(cookie, now=None):
    """Cho trang đăng nhập biết nên hiện gì: chưa có mật khẩu, đã vào, hay phải chờ hết khoá. Không có bí mật nào trong đây."""
    now = time.time() if now is None else now
    b, hong = doc_ban()
    with _so:
        cho = max(0, int(DN['den'] - now + .999))
    return {'co_mat_khau': b is not None or hong, 'hong': hong, 'da_vao': b is not None and bool(_phien(cookie, b, now)), 'cho': cho}


def can_de_y():
    b, hong = doc_ban()
    return khoa_trang.can_de_y(b is not None or hong)


def _sai(now):
    """Ghi một lần sai; đủ SAI_TOI_DA lần liền thì khoá đăng nhập. Trả về lời báo."""
    with _so:
        DN['sai'] += 1
        n, cho = DN['sai'], khoa_trang.giay_khoa(DN['sai'])
        if cho:
            DN['den'] = now + cho
    emit('sys', 'Có người gõ sai mật khẩu trang điều hành (lần %d liền)' % n)
    if n == khoa_trang.SAI_TOI_DA:   # báo ra ngoài một lần khi bắt đầu khoá; gửi tin chạy riêng để không giữ trang chờ
        threading.Thread(target=notify, daemon=True,
                         args=('Có người gõ sai mật khẩu trang điều hành %d lần liền trên máy host. Trang khoá đăng nhập %d giây.' % (n, cho),)).start()
    if cho:
        return 429, {'error': 'Sai mật khẩu quá nhiều lần. Thử lại sau %d giây.' % cho, 'cho': cho}
    return 401, {'error': 'Sai mật khẩu.'}


def _dang_khoa(now):
    with _so:
        cho = int(DN['den'] - now + .999)
    if cho > 0:
        return 429, {'error': 'Sai mật khẩu quá nhiều lần. Thử lại sau %d giây.' % cho, 'cho': cho}
    return None


def _dung(now):
    with _so:
        DN['sai'], DN['den'] = 0, 0.0


def dang_nhap(body, now=None):
    """(mã HTTP, kết quả, Set-Cookie hay None)."""
    now = time.time() if now is None else now
    with _thu:
        b, hong = doc_ban()
        if hong:
            return 409, {'error': 'Không đọc được file mật khẩu của trang điều hành. Xem docs\\SO-TAY-SU-CO.md, mục Quên mật khẩu trang điều hành.'}, None
        if b is None:
            return 409, {'error': 'Trang điều hành chưa có mật khẩu. Đặt mật khẩu trước.'}, None
        khoa = _dang_khoa(now)
        if khoa:
            return khoa + (None,)
        if not khoa_trang.dung(b, body.get('mat_khau')):
            return _sai(now) + (None,)
        _dung(now)
        _co_khoa_may()
    emit('sys', 'Người điều hành đăng nhập trang điều hành')
    return 200, {'msg': 'Đã đăng nhập.'}, khoa_trang.cookie(khoa_trang.phien_moi(b, now))


def dat_mat_khau(body, now=None):
    """Đặt mật khẩu lần đầu (chưa có thì không cần gì thêm), hoặc đổi mật khẩu (phải gõ đúng mật khẩu hiện tại).
    Đổi xong thì mọi phiên cũ hết hiệu lực, người vừa đổi nhận phiên mới. (mã HTTP, kết quả, Set-Cookie hay None)."""
    now = time.time() if now is None else now
    moi, lai = body.get('moi'), body.get('nhap_lai')
    loi = khoa_trang.loi_mat_khau(moi)
    if loi:
        return 400, {'error': loi}, None
    if not isinstance(lai, str) or khoa_trang.chuan(moi) != khoa_trang.chuan(lai):
        return 400, {'error': 'Hai lần gõ mật khẩu mới không giống nhau.'}, None
    with _thu:
        b, hong = doc_ban()
        if hong:
            return 409, {'error': 'Không đọc được file mật khẩu của trang điều hành. Xem docs\\SO-TAY-SU-CO.md, mục Quên mật khẩu trang điều hành.'}, None
        if b is not None:
            khoa = _dang_khoa(now)
            if khoa:
                return khoa + (None,)
            if not khoa_trang.dung(b, body.get('cu')):
                code, res = _sai(now)
                if code == 401:
                    res = {'error': 'Mật khẩu hiện tại không đúng.'}
                return code, res, None
            if khoa_trang.dung(b, moi):
                return 400, {'error': 'Mật khẩu mới phải khác mật khẩu hiện tại.'}, None
        nb = khoa_trang.soan(moi, now)
        try:
            _ghi(TRANG_KHOA, nb)
            _co_khoa_may()
        except OSError:
            logerr()
            return 500, {'error': 'Máy host không ghi được file mật khẩu.'}, None
        _dung(now)
        with _so:
            DN['huy'].clear()      # bí mật ký phiên đã đổi: mọi phiên cũ tự hết hiệu lực
    emit('sys', 'Người điều hành %s mật khẩu trang điều hành' % ('đổi' if b is not None else 'đặt'))
    return 200, {'msg': 'Đã đổi mật khẩu.' if b is not None else 'Đã đặt mật khẩu. Từ giờ trang điều hành cần đăng nhập.'}, \
        khoa_trang.cookie(khoa_trang.phien_moi(nb, now))


def dang_xuat(cookie, now=None):
    """Bỏ phiên đang dùng: trình duyệt xoá cookie, máy chủ ghi mã phiên vào sổ đã đăng xuất tới khi phiên đó tự hết hạn."""
    now = time.time() if now is None else now
    b, _ = doc_ban()
    nn = khoa_trang.doc_phien(b, khoa_trang.lay_phien(cookie), now) if b else None
    if nn:
        with _so:
            DN['huy'] = {k: v for k, v in DN['huy'].items() if v > now}
            DN['huy'][nn] = now + khoa_trang.PHIEN_GIAY + 60
        emit('sys', 'Người điều hành đăng xuất khỏi trang điều hành')
    return 200, {'msg': 'Đã đăng xuất.'}, khoa_trang.cookie_xoa()


def xu_ly(duong, body, cookie):
    if duong == '/api/dang-nhap':
        return dang_nhap(body)
    if duong == '/api/dat-mat-khau':
        return dat_mat_khau(body)
    return dang_xuat(cookie)
