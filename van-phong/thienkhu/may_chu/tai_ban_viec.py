# -*- coding: utf-8 -*-
"""Link tải Bàn Việc cố định: sau mỗi lượt của vòng cập nhật, tệp cài cho máy mới (app\\Cai-Ban-Viec.exe) đã khớp bản đang phát hành cho mọi bàn
mà chưa có trên Drive thì chép đè lên MỘT tệp cố định <remote>:Tai-Ban-Viec/Cai-Ban-Viec.exe. rclone copyto thay nội dung tệp đã có nên mã tệp
Drive giữ nguyên và link không đổi. Chép xong thì đọc lại mã băm SHA-256 Drive tính, so với sổ tệp cài; khớp mới mở quyền "ai có link đều
tải" (rclone link) và ghi sổ Nhat-ky\\tai-ban-viec.json. Từ lần chép thứ hai tệp đã công khai sẵn (quyền gắn theo mã tệp) nên nội dung
mới công khai ngay khi copyto xong: mọi lỗi từ bước copyto trở đi đặt cờ "ngo" (ghi cả vào sổ) và link bị ẩn (trang không hiện, đường ngắn
trả 404) cho tới khi một lượt sau chép và kiểm mã băm đạt. Đường ngắn /tai-ban-viec (web.py) chuyển tới link đó.
Tệp cài không chứa bí mật (Bàn Việc, Syncthing, mã thiết bị Syncthing của máy chủ); vào Bàn Việc vẫn phải được duyệt máy và đăng nhập.
Remote mặc định là remote riêng "tai-ban-viec" (tài khoản mẹ, quyền drive.file: chỉ thấy tệp do máy chủ tạo), tách khỏi remote sao lưu;
không bao giờ là remote mã hoá hay remote chỉ đọc.
B48: thêm ô thứ hai cho bản đang thử: tệp cài app\\Cai-Ban-Viec-thu.exe (phat-hanh.py --giu-thu làm) lên tệp cố định Cai-Ban-Viec-thu.exe,
cùng cách chép, kiểm mã băm, mở quyền; link chỉ hiện khi lượt thử còn chạy và tệp cài mang đúng bản đang thử. Link này chỉ gửi cho bàn thử
(cài lần đầu khi chưa có kênh); mọi bàn khác dùng link bản đang phát.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, notify, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (mc.phat_hanh: tệp cài và phiếu; mc.sao_luu: rclone)
from thienkhu import so_phat_hanh as sph  # noqa: E402  (sổ lượt thử: bản đang thử, bàn thử)

THU_MUC, TEN, TEN_THU = 'Tai-Ban-Viec', 'Cai-Ban-Viec.exe', 'Cai-Ban-Viec-thu.exe'
DUONG_NGAN, DUONG_NGAN_THU = '/tai-ban-viec', '/tai-ban-viec-thu'
TBV_MAC_DINH = 'tai-ban-viec'   # remote riêng (tài khoản mẹ, quyền drive.file), tách khỏi remote sao lưu đang chờ anh Cường bật
REMOTE_TBV = str(conf('remote_tai_ban_viec', 'THIENKHU_REMOTE_TBV', TBV_MAC_DINH))
REMOTE_TBV = REMOTE_TBV if re.fullmatch(r'[A-Za-z0-9_\-]{1,40}', REMOTE_TBV) and REMOTE_TBV not in (REMOTE_MA, REMOTE_TL) else TBV_MAC_DINH
SO, SO_THU = 'tai-ban-viec.json', 'tai-ban-viec-thu.json'  # trong Nhat-ky: mã tệp Drive, mã băm và bản của lần chép đạt gần nhất
HAN_CHEP = 900
TBV = {'ma': '', 'sha': '', 'phien_ban': 0, 'luc': 0.0, 'loi': '', 'ngo': False}
# con: lượt thử còn chạy và đúng bản đã chép (xét lại mỗi lượt, không ghi sổ); ban_thu: tên bàn thử, chỉ để trang nói gửi link cho ai
TBV_THU = dict(TBV, con=False, ban_thu='')
_HEX64 = re.compile(r'[0-9a-f]{64}')


def _chay(lenh, het_gio):
    return mc.sao_luu._chay_rclone(lenh, het_gio)


def _chay_ra(lenh, het_gio):
    return mc.sao_luu._chay_rclone_ra(lenh, het_gio)


def tbv_link():
    """Link tải, hay '' khi chưa có hay nội dung trên Drive chưa xác minh (cờ ngo)."""
    return '' if TBV['ngo'] else mien.link_tai_drive(TBV['ma'])


def tbv_thu_link():
    """Link tải bản đang thử, hay '' khi chưa có, chưa xác minh, hay lượt thử đã xong (bản đó không còn là bản đang thử)."""
    return '' if TBV_THU['ngo'] or not TBV_THU['con'] else mien.link_tai_drive(TBV_THU['ma'])


def _so(t):
    return SO_THU if t is TBV_THU else SO


def _ghi_so(t=TBV):
    """Không .bak: sổ mất thì lượt sau chép lại, mã tệp trên Drive giữ nguyên nên link không đổi."""
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        gat.ghi_json(os.path.join(LOG_DIR, _so(t)), {k: t[k] for k in ('ma', 'sha', 'phien_ban', 'luc', 'ngo')}, ma_hoa='utf-8')
    except OSError:
        logerr()


def _tbv_len():
    with lock:
        snap['tai_ban_viec'] = {'link': tbv_link(), 'ngan': DUONG_NGAN if tbv_link() else '', 'phien_ban': TBV['phien_ban'], 'luc': TBV['luc'], 'loi': TBV['loi'],
                                'thu': {'link': tbv_thu_link(), 'ngan': DUONG_NGAN_THU if tbv_thu_link() else '', 'phien_ban': TBV_THU['phien_ban'],
                                        'ban_thu': TBV_THU['ban_thu'], 'loi': TBV_THU['loi']}}


def _nap_mot(t):
    try:
        d, _ = gat.doc_json(os.path.join(LOG_DIR, _so(t)), mac_dinh={})
    except OSError:
        d = {}
    d = d if isinstance(d, dict) else {}
    ma, sha, pb, luc = d.get('ma'), d.get('sha'), d.get('phien_ban'), d.get('luc')
    t.update(ma=ma if mien.link_tai_drive(ma) else '', sha=sha if isinstance(sha, str) and _HEX64.fullmatch(sha) else '',
             phien_ban=pb if type(pb) is int and pb > 0 else 0, luc=float(luc) if type(luc) in (int, float) else 0.0, loi='',
             ngo=bool(ma) and d.get('ngo') is not False)       # khoá lạ hay thiếu thì coi là chưa xác minh: lượt sau chép lại


def tbv_nap():
    """Đọc hai sổ vào TBV, TBV_THU (sổ hỏng hay vắng thì rỗng: lượt sau chép lại, tệp trên Drive giữ mã nên link không đổi).
    Link bản đang thử ẩn tới lượt đầu (con False): lượt đó đọc sổ lượt thử."""
    _nap_mot(TBV)
    _nap_mot(TBV_THU)
    _tbv_len()


def _loi(chu, ngo=True, nhan=True, t=TBV):
    """Ghi lỗi của lượt; lỗi mới (khác lỗi trước) thì báo một lần. t['sha'] giữ bản cũ nên lượt sau (30 phút) thử lại.
    ngo: lỗi từ bước copyto trở đi, nội dung trên Drive chưa xác minh: ẩn link và ghi cờ vào sổ.
    nhan: False cho lỗi "chưa nối Drive" (lặp lại sau mỗi lần máy chủ khởi động lại): chỉ ghi nhật ký, không nhắn tin."""
    cu, t['loi'] = t['loi'], chu
    if ngo and t['ma'] and not t['ngo']:
        t['ngo'] = True
        _ghi_so(t)
    _tbv_len()
    if chu != cu:
        chu = 'Chưa đưa được tệp cài Bàn Việc%s lên link tải: %s.' % (' bản đang thử' if t is TBV_THU else '', chu)
        emit('update', chu)
        if nhan:
            notify(chu)
    return False


def _chep(t, tep, ten, sha, phien_ban):
    """Chép tep lên tệp cố định ten trên Drive, đọc lại mã băm Drive tính, khớp sha thì mở quyền ai có link và ghi sổ của ô t."""
    rc = mc.sao_luu.find_rclone()
    if not rc or mc.sao_luu.ds_remote(rc).get(REMOTE_TBV) != 'drive':
        # lần đăng nhập làm từ một ứng dụng đóng gói (như ứng dụng Claude) bị cất vào vùng ảo hoá của nó: máy chủ không thấy (B32c 02/12)
        lac = rc and any(x.get('loai') == 'msix' for x in mc.sao_luu.cau_hinh_lac(rc))
        return _loi('máy chủ chưa nối Google Drive (remote %s)%s' % (REMOTE_TBV, '. Có một tệp cấu hình rclone nằm lạc trong vùng ảo hoá của '
                    'một ứng dụng đóng gói (như ứng dụng Claude): lần đăng nhập làm từ đó máy chủ không thấy, phải đăng nhập lại từ cửa sổ '
                    'cmd thường' if lac else ''), ngo=False, nhan=False, t=t)
    dich = '%s:%s/%s' % (REMOTE_TBV, THU_MUC, ten)
    try:
        if _chay([rc, 'copyto', tep, dich], HAN_CHEP) != 0:
            return _loi('rclone chép lên Drive không được', t=t)
        ma_ra, ra = _chay_ra([rc, 'lsjson', '--stat', '--hash', '--hash-type', 'sha256', dich], 120)
        ma, sha_drive = mien.tep_drive(ra) if ma_ra == 0 else (None, None)
        if not ma:
            return _loi('không đọc được mã tệp trên Drive', t=t)
        if sha_drive != sha:
            return _loi('mã băm tệp trên Drive (%s) khác tệp cài trên máy chủ (%s)' % ((sha_drive or 'không có')[:12], sha[:12]), t=t)
        if _chay([rc, 'link', dich], 120) != 0:
            return _loi('chưa mở được quyền "ai có link đều tải" cho tệp trên Drive', t=t)
    except Exception:                                  # quá giờ, không chạy được rclone
        logerr()
        return _loi('rclone dừng giữa chừng (xem server.log)', t=t)
    doi = bool(t['ma']) and ma != t['ma']
    t.update(ma=ma, sha=sha, phien_ban=phien_ban if type(phien_ban) is int else 0, luc=time.time(), loi='', ngo=False)
    if t is TBV_THU:
        t['con'] = True
    _tbv_len()
    _ghi_so(t)
    chu = 'Đã đưa tệp cài Bàn Việc bản %s%s lên link tải, mã băm khớp.' % (t['phien_ban'] or '?', ' (bản đang thử)' if t is TBV_THU else '')
    if doi:      # tệp cũ trên Drive bị xoá hay chuyển nên Drive cấp mã mới
        chu = 'Link tải Bàn Việc%s ĐÃ ĐỔI (tệp cũ trên Drive không còn): gửi link mới trên trang cho người cần cài. ' % (
            ' bản đang thử' if t is TBV_THU else '') + chu
        notify(chu)
    emit('update', chu)
    return True


def tbv_tick():
    """Một lượt, gọi từ mc.cap_nhat.update_tick sau bước tự phát hành. True khi vừa chép đạt; None khi không có gì phải làm."""
    so, _ = mc.phat_hanh._doc_so_tep_cai()
    sha = so.get('sha256') if isinstance(so, dict) else None
    if not (isinstance(sha, str) and _HEX64.fullmatch(sha)) or (sha == TBV['sha'] and TBV['ma']) or mc.sao_luu.THU_KHO.ban():
        return None
    _co, ph = mc.phat_hanh._phieu()
    if not ph or mc.phat_hanh._tep_cai_lech(ph):       # tệp cài chưa đúng bản đang phát hành cho mọi bàn (hay đang được làm lại): chờ
        return None
    return _chep(TBV, mc.phat_hanh.TEP_CAI, TEN, sha, so.get('phien_ban'))


def tbv_thu_tick():
    """Một lượt cho bản đang thử, gọi ngay sau tbv_tick. Lượt thử còn chạy (mien.LT_CHUA_XONG) và tệp cài bản thử khớp sổ của nó, sổ mang
    đúng bản và mã băm BanViec.exe của lượt thử, thì chép lên tệp cố định thứ hai. True khi vừa chép đạt; None khi không có gì phải làm."""
    luot, _ = sph.doc_luot_may_chu(KHO)
    con = bool(luot) and luot.get('tt') in mien.LT_CHUA_XONG
    TBV_THU['ban_thu'] = luot['ban_thu'] if con else ''
    TBV_THU['con'] = con and TBV_THU['phien_ban'] == luot['ban']
    so, co_that = mc.phat_hanh._doc_so_tep_cai(thu=True)
    sha = so.get('sha256') if isinstance(so, dict) else None
    if (not con or not (isinstance(sha, str) and _HEX64.fullmatch(sha)) or so.get('phien_ban') != luot['ban']
            or (sha == TBV_THU['sha'] and TBV_THU['ma'] and TBV_THU['con']) or mc.sao_luu.THU_KHO.ban()
            or mien.tep_cai_lech(so, co_that is not None, co_that, luot['sha256'], lambda: mc.phat_hanh._bam_tep(mc.phat_hanh.TEP_CAI_THU))):
        _tbv_len()
        return None
    return _chep(TBV_THU, mc.phat_hanh.TEP_CAI_THU, TEN_THU, sha, luot['ban'])
