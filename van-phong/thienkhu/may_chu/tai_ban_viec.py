# -*- coding: utf-8 -*-
"""Link tải Bàn Việc cho máy mới cài lần đầu: tải thẳng từ máy chủ trong mạng nội bộ (B51). Máy chủ không đặt tệp nào lên Google Drive
(luật chủ 04/12/2026: chỉ người dùng đẩy file lên Drive). Tệp cài đi qua kênh bàn (B44, kenh_ban.py: cổng riêng, chỉ địa chỉ nội bộ,
HTTPS chứng chỉ tự ký, giới hạn tần suất), không cần đăng nhập: tệp cài không chứa bí mật, vào Bàn Việc vẫn phải được duyệt máy và đăng nhập.
- GET /tai-ban-viec: app\\Cai-Ban-Viec.exe khi tệp khớp sổ và mang bản đang phát cho mọi bàn.
- GET /tai-ban-viec-thu (B48): app\\Cai-Ban-Viec-thu.exe khi lượt thử còn chạy và tệp cài mang đúng bản, đúng mã băm BanViec.exe của lượt;
  chỉ gửi cho bàn thử.
Điều kiện xét lại mỗi lần tải (tệp có thể vừa được làm lại). Kênh bàn tắt thì không có link. Trang hiện mã SHA-256 để người cài đối chiếu.
Tệp máy chủ đã đặt lên Drive trước B51: cong-cu/don-tep-cai-tren-drive.py dọn theo mã tệp ghi trong Nhat-ky\\tai-ban-viec*.json.
"""
import socket

from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (mc.phat_hanh: tệp cài và phiếu; mc.kenh_ban: cổng, bật hay tắt)
from thienkhu import so_phat_hanh as sph  # noqa: E402  (sổ lượt thử: bản đang thử, bàn thử)

TEN, TEN_THU = 'Cai-Ban-Viec.exe', 'Cai-Ban-Viec-thu.exe'
DUONG_NGAN, DUONG_NGAN_THU = '/tai-ban-viec', '/tai-ban-viec-thu'
_HEX64 = re.compile(r'[0-9a-f]{64}')


def _sha(so):
    sha = so.get('sha256') if isinstance(so, dict) else None
    return sha if isinstance(sha, str) and _HEX64.fullmatch(sha) else None


def _chinh():
    """(tệp, bản, sha256, '') của tệp cài cho mọi bàn khi tải được, không thì None."""
    so, _ = mc.phat_hanh._doc_so_tep_cai()
    sha = _sha(so)
    _co, ph = mc.phat_hanh._phieu()
    if not sha or not ph or mc.phat_hanh._tep_cai_lech(ph):    # tệp cài vắng, lệch sổ, hay chưa mang bản đang phát cho mọi bàn
        return None
    return mc.phat_hanh.TEP_CAI, so.get('phien_ban'), sha, ''


def _thu():
    """(tệp, bản, sha256, bàn thử) của tệp cài bản đang thử khi lượt thử còn chạy và tệp khớp lượt, không thì None."""
    luot, _ = sph.doc_luot_may_chu(KHO)
    if not (luot and luot.get('tt') in mien.LT_CHUA_XONG):
        return None
    so, co_that = mc.phat_hanh._doc_so_tep_cai(thu=True)
    sha = _sha(so)
    if (not sha or so.get('phien_ban') != luot['ban']
            or mien.tep_cai_lech(so, co_that is not None, co_that, luot['sha256'], lambda: mc.phat_hanh._bam_tep(mc.phat_hanh.TEP_CAI_THU))):
        return None
    return mc.phat_hanh.TEP_CAI_THU, luot['ban'], sha, luot['ban_thu']


_XET = {DUONG_NGAN: _chinh, DUONG_NGAN_THU: _thu}


def tep_tai(duong):
    """Tệp cài kênh bàn trả cho GET duong, hay None (đường lạ, chưa có tệp, tệp lệch)."""
    x = _XET.get(duong)
    t = x() if x else None
    return t[0] if t else None


def _link(duong):
    """Link trong mạng nội bộ theo tên máy chủ; '' khi kênh bàn tắt hay không mở được.
    shortcut: chỉ tên máy (Bàn Việc cũng dò theo tên máy trước); máy nào không phân giải được tên thì thêm địa chỉ IP."""
    kb = mc.kenh_ban
    return 'https://%s:%d%s' % (socket.gethostname(), kb.KB_CONG, duong) if kb.KB_BAT and not kb.tinh_trang()['loi'] else ''


def tbv_tick():
    """Xét lại hai ô (bản cho mọi bàn, bản đang thử) và đưa lên trang. Gọi lúc máy chủ khởi động và sau mỗi lượt của vòng cập nhật."""
    kb = mc.kenh_ban
    tat = '' if kb.KB_BAT else 'kênh bàn đang tắt (đặt "kenh_ban": "1" trong cau-hinh.json, khởi động lại máy chủ, mở tường lửa cổng %d)' % kb.KB_CONG
    o = {}
    for k, duong, xet in (('chinh', DUONG_NGAN, _chinh), ('thu', DUONG_NGAN_THU, _thu)):
        t = xet()
        o[k] = {'link': _link(duong) if t else '', 'phien_ban': (t[1] if t and type(t[1]) is int else 0), 'sha': t[2] if t else '',
                'ban_thu': t[3] if t else '', 'loi': (tat or kb.tinh_trang()['loi']) if t else 'chưa có tệp cài khớp bản đang phát'}
    with lock:
        snap['tai_ban_viec'] = dict(o['chinh'], thu=o['thu'])
