# -*- coding: utf-8 -*-
"""Mật khẩu của trang điều hành trên máy host: quy tắc thuần, không đọc ghi đĩa, không gọi mạng.

Máy chủ chỉ nghe ở 127.0.0.1, nên ai ngồi trước máy host cũng mở được trang. Khi người điều hành đã đặt mật khẩu, trang điều hành
và mọi lệnh đổi trạng thái (/api/act, /api/ask, /api/skill) cần một phiên đăng nhập. Bản trạng thái chỉ đọc (/api/state) và
/api/ping vẫn mở: lính canh, ứng dụng mở trang và các kỹ năng kiểm tra sức khoẻ của Claude trên máy host đọc chúng mà không giữ bí mật nào.

Bản mật khẩu (trang.khoa trong %APPDATA%\\TrungTam, máy chủ ghi khi người điều hành đặt) chỉ có muối, mã băm PBKDF2 và một bí mật
ngẫu nhiên để ký phiên. Mật khẩu không được lưu hay ghi vào nhật ký ở đâu cả.

Phiên là chuỗi tự ký "hạn.ngẫu nhiên.chữ ký" (HMAC-SHA256 bằng bí mật trong bản mật khẩu), nằm trong cookie HttpOnly, SameSite=Strict.
Máy chủ khởi động lại (tự cập nhật, lính canh bật lại) thì phiên vẫn dùng được tới hạn; đổi mật khẩu thì bí mật đổi theo, mọi phiên
cũ hết hiệu lực. Cookie không có Max-Age (trình duyệt không cất lâu dài); hạn thật của phiên do chữ ký giữ.

Khoá máy (may.khoa) là chuỗi ngẫu nhiên máy chủ sinh khi có mật khẩu, cho cửa MCP chạy trên máy host (cong-cu/mcp-may-chu.py).
Nó chỉ mở được đúng lệnh giao việc lớn (plan), lệnh vẫn đi qua quản lý duyệt theo điều lệ.
"""
import hashlib
import hmac
import re
import secrets
import unicodedata

from thienkhu import mien, tai_khoan

KIEU = 'pbkdf2-sha256'
PHIEN_GIAY = 12 * 3600            # một phiên dùng được mười hai giờ
SAI_TOI_DA = 5                    # sai năm lần liền thì khoá đăng nhập
KHOA_DAU, KHOA_TOI_DA = 60, 900   # khoá một phút; mỗi lần sai thêm thì gấp đôi, tối đa mười lăm phút
TEN_PHIEN = 'phien_dieu_hanh'     # tên cookie; cookie không tách theo cổng nên đặt tên riêng, không trùng cookie banviec của Bàn Việc
_PHIEN = re.compile(r'([0-9]{1,12})\.([0-9a-f]{32})\.([0-9a-f]{64})')
_HEX = re.compile(r'[0-9a-f]+')


def chuan(mat_khau):
    """Cùng một mật khẩu gõ bằng bộ gõ khác nhau (dấu dựng sẵn hay dấu tổ hợp) vẫn ra cùng một chuỗi."""
    return unicodedata.normalize('NFC', mat_khau)


def _ma_hoa_duoc(mat_khau):
    try:
        mat_khau.encode('utf-8')
        return True
    except UnicodeEncodeError:      # nửa cặp ký tự (\ud800) gửi qua JSON: không băm được, cũng không để lỗi mang một phần mật khẩu vào nhật ký
        return False


def loi_mat_khau(mat_khau):
    """Lời báo khi mật khẩu mới không dùng được, hoặc chuỗi rỗng khi được. Cùng luật với mật khẩu Bàn Việc."""
    if isinstance(mat_khau, str) and not _ma_hoa_duoc(mat_khau):
        return 'Mật khẩu có ký tự không gõ được bằng bàn phím. Gõ lại.'
    return tai_khoan.loi_mat_khau(chuan(mat_khau) if isinstance(mat_khau, str) else mat_khau)


def soan(mat_khau, now):
    """Bản mật khẩu mới: muối, mã băm và bí mật ký phiên mới. Gọi sau khi loi_mat_khau() đã cho qua."""
    muoi, vong = secrets.token_hex(16), tai_khoan.VONG
    return {'v': 1, 'kieu': KIEU, 'vong': vong, 'muoi': muoi, 'bam': tai_khoan.bam(chuan(mat_khau), muoi, vong),
            'bi_mat': secrets.token_hex(32), 'luc': int(now)}


def hop_le(ban):
    """Bản mật khẩu đọc từ đĩa có đủ và đúng kiểu không. Bản hỏng thì máy chủ đóng trang, không mở."""
    if not isinstance(ban, dict) or ban.get('kieu') != KIEU:
        return False
    vong = ban.get('vong')
    if not isinstance(vong, int) or isinstance(vong, bool) or not 1000 <= vong <= 10 ** 7:
        return False
    for k, n in (('muoi', 32), ('bam', 64), ('bi_mat', 64)):
        v = ban.get(k)
        if not isinstance(v, str) or len(v) != n or not _HEX.fullmatch(v):
            return False
    return True


def dung(ban, mat_khau):
    """Mật khẩu gõ vào có khớp bản mật khẩu không. So bằng hmac.compare_digest để không lộ qua thời gian so."""
    if not hop_le(ban) or not isinstance(mat_khau, str) or not mat_khau or len(mat_khau) > tai_khoan.DAI_NHAT or not _ma_hoa_duoc(mat_khau):
        return False
    return hmac.compare_digest(tai_khoan.bam(chuan(mat_khau), ban['muoi'], ban['vong']), ban['bam'])


def _ky(ban, het_han, ngau_nhien):
    return hmac.new(bytes.fromhex(ban['bi_mat']), ('%d.%s' % (het_han, ngau_nhien)).encode('ascii'), hashlib.sha256).hexdigest()


def phien_moi(ban, now):
    """Chuỗi phiên mới, dùng được PHIEN_GIAY giây kể từ now."""
    het_han, nn = int(now) + PHIEN_GIAY, secrets.token_hex(16)
    return '%d.%s.%s' % (het_han, nn, _ky(ban, het_han, nn))


def doc_phien(ban, chuoi, now):
    """Mã ngẫu nhiên của phiên nếu chuỗi là phiên còn hạn do đúng bản mật khẩu này ký, ngược lại None."""
    if not hop_le(ban) or not isinstance(chuoi, str):
        return None
    m = _PHIEN.fullmatch(chuoi)
    if not m:
        return None
    het_han = int(m.group(1))
    if not now < het_han <= now + PHIEN_GIAY + 60:     # hạn xa hơn mức máy chủ cấp thì không phải phiên của nó
        return None
    return m.group(2) if hmac.compare_digest(_ky(ban, het_han, m.group(2)), m.group(3)) else None


def lay_phien(cookie):
    """Chuỗi phiên trong header Cookie của trình duyệt, hoặc chuỗi rỗng."""
    for phan in str(cookie or '').split(';'):
        k, _, v = phan.strip().partition('=')
        if k == TEN_PHIEN:
            return v.strip()
    return ''


def cookie(chuoi):
    """Giá trị Set-Cookie cho một phiên. Không có Secure vì trang chạy http trên 127.0.0.1, không rời máy host;
    không có Max-Age để trình duyệt không cất lâu dài; hạn mười hai giờ nằm trong chữ ký."""
    return '%s=%s; Path=/; HttpOnly; SameSite=Strict' % (TEN_PHIEN, chuoi)


def cookie_xoa():
    return '%s=; Path=/; Max-Age=0; HttpOnly; SameSite=Strict' % TEN_PHIEN


def giay_khoa(so_sai):
    """Số giây phải chờ sau so_sai lần sai liền: dưới SAI_TOI_DA thì 0, rồi một phút, gấp đôi mỗi lần sai thêm, tối đa mười lăm phút."""
    if so_sai < SAI_TOI_DA:
        return 0
    return min(KHOA_DAU * 2 ** min(so_sai - SAI_TOI_DA, 10), KHOA_TOI_DA)


def khoa_may_moi():
    return secrets.token_hex(32)


def dung_khoa_may(that, gui):
    """Khoá máy gửi kèm lệnh có đúng khoá máy chủ đang giữ không. Máy chủ chưa có khoá thì không khoá nào đúng."""
    if not isinstance(that, str) or len(that) != 64 or not isinstance(gui, str) or not gui:
        return False
    return hmac.compare_digest(that.encode('ascii', 'replace'), gui.encode('utf-8', 'replace'))


def can_de_y(co_mat_khau):
    """Điều cần để ý về trang điều hành: chưa có mật khẩu thì ai ngồi trước máy host cũng điều hành được."""
    if co_mat_khau:
        return []
    return [{'muc': mien.CAO, 'ma': 'trang-chua-khoa',
             'text': 'Trang điều hành chưa có mật khẩu: ai ngồi trước máy host cũng duyệt, giao việc và đổi cài đặt được.',
             'goi_y': 'Bấm vào hình người ở góc trên bên phải, chọn Mật khẩu và đăng xuất để đặt mật khẩu.',
             'do': None, 'nut': '', 'ai': ''}]
