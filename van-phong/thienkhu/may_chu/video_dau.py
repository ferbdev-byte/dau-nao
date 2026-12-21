# -*- coding: utf-8 -*-
"""B133: video hướng dẫn bắt buộc xem lần đầu mở Bàn Việc, phần máy chủ.

- Hai tệp video nằm ngoài git, cạnh tệp cài: app\\video\\huong-dan-ban-viec.mp4 (bản đầy đủ, cho bàn của người quyền cao nhất) và
  app\\video\\huong-dan-ban-viec-nhan-vien.mp4 (cho các bàn khác). Bàn thí điểm (drive_chi_ban[0], bàn người điều hành) không bị khoá nhưng vẫn tải để xem lại (B135); khoá
  video_bo_qua (danh sách tên bàn) thay danh sách bỏ qua khi có.
- Bàn hỏi qua kênh bàn: tin video_tt -> {can, loai, sha, co, xong}; POST /ban/video -> tệp video của đúng bàn đó; tin video_xong {sha}, video_loi {loi}.
- Sổ Nhat-ky\\video-dau.json: {bàn: {xong: lúc, sha, loi, loi_luc}}. Thẻ bàn trên trang Host đọc qua dong().
Đặc tả ở docs/GIAO-THUC.md mục 22 (kênh bàn)."""
import hashlib

from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402
from thienkhu import giao_nguoi as gn  # noqa: E402

VD_DIR = os.path.join(mc.cap_nhat.REPO, 'app', 'video')
VD_TEP = {'day-du': 'huong-dan-ban-viec.mp4', 'nhan-vien': 'huong-dan-ban-viec-nhan-vien.mp4'}
VD_SO = os.path.join(LOG_DIR, 'video-dau.json')
_lk = threading.Lock()
_SHA = {}          # đường tệp -> (giờ sửa, cỡ, sha256): băm 40 MB một lần, không băm lại mỗi lượt hỏi


def _bo_qua():
    c = dict(load_conf(CONF_KHO), **load_conf())
    bq = c.get('video_bo_qua')
    if isinstance(bq, list):
        return {x for x in bq if isinstance(x, str)}
    dau = c.get('drive_chi_ban')
    return {dau[0]} if isinstance(dau, list) and dau and isinstance(dau[0], str) else set()


def bat_buoc(ban):
    """Bàn phải xem hết một lần mới vào được. Bàn bỏ qua (người điều hành) vẫn tải và xem lại được video, chỉ không bị khoá (B135)."""
    return bool(loai_cua(ban)) and ban not in _bo_qua()


def loai_cua(ban):
    """'' (bàn đội máy chủ), 'day-du' (bàn của người quyền cao nhất) hay 'nhan-vien'."""
    if ban == mc.doi_may.DOI_NGUOI:      # bàn của đội máy chủ không có người xem
        return ''
    try:
        # chỉ đọc: so_do() chép tệp mẫu vào kho khi chưa có, mà dong() chạy mỗi lần dựng trạng thái
        sd = mc.giao_nguoi.so_do() if os.path.exists(mc.giao_nguoi.GN_SO_DO) else None
        p = gn.nguoi_cua_ban(sd, ban, mc.ban.cung_nguoi()) if sd else None
    except Exception:
        logerr()
        p = None
    return 'day-du' if p and p.get('quyen') == 'cao-nhat' else 'nhan-vien'


def _sha(p):
    try:
        st = os.stat(p)
    except OSError:
        return ''
    k = (st.st_mtime, st.st_size)
    if _SHA.get(p, (None,))[:2] != k:
        h = hashlib.sha256()
        with open(p, 'rb') as f:
            for b in iter(lambda: f.read(1 << 20), b''):
                h.update(b)
        _SHA[p] = k + (h.hexdigest(),)
    return _SHA[p][2]


def tep_cua(ban, loai=None):
    """Đường tệp video của bàn khi có, không thì None. loai: bàn bỏ qua (người điều hành, B136) xin được cả hai video để xem thử."""
    l = loai if loai in VD_TEP and ban in _bo_qua() and loai_cua(ban) else loai_cua(ban)
    p = os.path.join(VD_DIR, VD_TEP[l]) if l else None
    return p if p and os.path.isfile(p) else None


def _doc():
    try:
        with open(VD_SO, encoding='utf-8') as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _ghi(ban, **k):
    with _lk:
        d = _doc()
        d[ban] = dict(d.get(ban) if isinstance(d.get(ban), dict) else {}, **k)
        gat.ghi_json(VD_SO, d, ma_hoa='utf-8', ensure_ascii=False)


def _thu(ban):
    """B136: bàn người điều hành xem thử như sếp, như nhân viên: {loại: {sha, co}} của các tệp đang có. Bàn khác: {}."""
    if ban not in _bo_qua() or not loai_cua(ban):
        return {}
    ra = {}
    for l in VD_TEP:
        p = tep_cua(ban, l)
        if p:
            ra[l] = {'sha': _sha(p), 'co': os.path.getsize(p)}
    return ra


def kenh(ban, loai, d, now=None):
    """Tin video_* của bàn (dữ liệu từ máy nhân viên: chỉ nhận sha và câu lỗi, cắt ngắn)."""
    now = now or time.time()
    d = d if isinstance(d, dict) else {}
    if loai == 'video_tt':
        l, p = loai_cua(ban), tep_cua(ban)
        # can: video bàn phải xem (rỗng: không khoá); loai: video bàn tải về để xem lại (B135: cả bàn bỏ qua cũng tải)
        return {'can': l if bat_buoc(ban) else '', 'loai': l, 'sha': _sha(p) if p else '', 'co': os.path.getsize(p) if p else 0,
                'xong': bool((_doc().get(ban) or {}).get('xong')), 'thu': _thu(ban)}
    if loai == 'video_xong':
        _ghi(ban, xong=int(now), sha=''.join(c for c in str(d.get('sha') or '') if c in '0123456789abcdef')[:64], loi='', loi_luc=0)
        mc.su_kien_tram.phat('tram-gui', ban, 'video', 'Bàn đã xem hết video hướng dẫn')
        return {'ok': True}
    if loai == 'video_loi':
        loi = ' '.join(str(d.get('loi') or 'Không phát được video.').split())[:200]
        _ghi(ban, loi=loi, loi_luc=int(now))
        emit('sys', 'Bàn %s không xem được video hướng dẫn: %s' % (ban, loi))
        return {'ok': True}
    return {'error': 'Không rõ tin.'}


def dong(ban):
    """Một dòng cho thẻ bàn trên trang Host: đã xem lúc nào, video lỗi, hay chưa xem. Bàn bỏ qua thì ''."""
    if not bat_buoc(ban):
        return ''
    r = _doc().get(ban) or {}
    if r.get('xong'):
        return 'Đã xem hết video hướng dẫn lúc ' + time.strftime('%H:%M %d/%m/%Y', time.localtime(r['xong']))
    if r.get('loi'):
        return 'Video hướng dẫn lỗi lúc %s: %s' % (time.strftime('%H:%M %d/%m', time.localtime(r.get('loi_luc') or 0)), r['loi'])
    return 'Chưa xem video hướng dẫn'


# ---- B138: video đi theo hộp thư của bàn (cùng đường với Tram.exe, Syncthing chở được cả khi máy ở ngoài mạng công ty); kênh HTTP chỉ là đường phụ ----
VD_HOP = 'video'          # _hop-thu\video\<loại>.mp4 và phiếu video.json (tệp ghi trước, phiếu ghi sau cùng)


def _vd_phieu(ban):
    l = loai_cua(ban)
    p = tep_cua(ban)
    if not l or not p:
        return None
    return {'v': 1, 'can': l if bat_buoc(ban) else '', 'loai': l, 'sha': _sha(p), 'co': os.path.getsize(p),
            'xong': bool((_doc().get(ban) or {}).get('xong')), 'thu': _thu(ban)}


def vd_dat_hop(ban):
    """Đặt video của bàn (bàn người điều hành: cả hai bản xem thử) vào _hop-thu\video của bàn đó, rồi phiếu. Trả True khi vừa chép tệp."""
    ph = _vd_phieu(ban)
    if not ph:
        return False
    d = os.path.join(KHO, 'Nhan-vien', ban, '_hop-thu', VD_HOP)
    can = {ph['loai']: ph} if not ph['thu'] else ph['thu']
    chep = False
    for l, x in can.items():
        nguon, dich = os.path.join(VD_DIR, VD_TEP[l]), os.path.join(d, l + '.mp4')
        try:
            st = os.stat(dich)
            # shortcut: cùng cỡ và mới hơn tệp nguồn thì coi là cùng tệp, không băm lại 40 MB mỗi phút; bàn vẫn băm trước khi dùng
            if st.st_size == x['co'] and st.st_mtime >= os.stat(nguon).st_mtime:
                continue
        except OSError:
            pass
        os.makedirs(d, exist_ok=True)
        gat.chep(nguon, dich)
        chep = True
    p = os.path.join(d, 'video.json')
    if chep or gat.doc_json(p, {})[0] != ph:
        os.makedirs(d, exist_ok=True)
        gat.ghi_json(p, ph, ma_hoa='utf-8', ensure_ascii=False)
    return chep


def vd_dat_tat_ca():
    with lock:
        ds = [u['name'] for u in snap.get('staff_base', [])]
    for ban in ds:
        try:
            if vd_dat_hop(ban):
                emit('sys', 'Máy chủ đặt video hướng dẫn vào hộp thư của bàn %s' % ban)
        except OSError:
            logerr()
