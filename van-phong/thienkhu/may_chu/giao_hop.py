# -*- coding: utf-8 -*-
"""B71: giao việc qua hộp thư đồng bộ, cho bàn không nối được kênh bàn (mạng nội bộ). Mạng nào cũng phải nói chuyện được: kênh bàn chỉ là
đường nhanh, hộp thư (Syncthing, chỉ tin nhắn .json) là đường luôn có.

Đọc: phiếu _hop-thu\\giao-hoi\\<mili giây>-<mã>.json của mọi bàn có thật (sep_day._cac_ban: trừ bàn tự đăng ký chưa xác minh). Phiếu nằm
trong thư mục của chính bàn nên bàn đó là người gửi, như phiếu duyệt hay phiếu sep-day. Mỗi phiếu xử lý một lần bằng đúng
giao_nguoi.kenh (một khoá; ai nhận trước là theo thứ tự máy chủ xử lý), trả lời ghi vào sổ Nhat-ky\\giao-hop.json.
Ghi (tệp của máy chủ trong hộp thư, như sep-day.json): giao-ds.json ({v, ds, tra, luc}: danh sách việc người này được thấy và trả lời các
phiếu gần đây của bàn này) cho mọi bàn; giao-ql.json ({v, ql, luc}) chỉ cho bàn người quản lý, bàn khác còn tệp cũ thì ghi đè bản rỗng.
Ghi khi nội dung đổi, hay mười phút một lần. Không sửa, không xoá tệp nào của bàn; bàn tự bỏ phiếu đã có trả lời.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402
from thienkhu import giao_nguoi as gn  # noqa: E402

GH_HOI, GH_DS, GH_QL = 'giao-hoi', 'giao-ds.json', 'giao-ql.json'
GH_SO = os.path.join(LOG_DIR, 'giao-hop.json')     # {"<bàn>/<tên phiếu>": [lúc xử lý, trả lời]}
GH_GIU = 3 * 86400                                 # giữ dấu phiếu đã xử lý lâu hơn tuổi tối đa của phiếu: không làm lại
GH_TOI_DA = 3000000                                # byte: tệp đẩy cho bàn lớn hơn thì không ghi (bàn bỏ tệp quá cỡ này)
GH_NHIP = 20                                       # giây giữa hai lần đẩy danh sách việc cho mọi bàn
GH_GHI = {}                                        # (bàn, tệp) -> (khoá nội dung, lúc) của lần ghi gần nhất
GH = {'luc': 0}
gh_lock = threading.Lock()


def _doc_so():
    try:
        j, _ = gat.doc_json(GH_SO)
    except OSError:
        j = None
    return {k: v for k, v in j.items() if isinstance(v, list) and len(v) == 2} if isinstance(j, dict) else {}


def _hop(ban):
    return os.path.join(KHO, 'Nhan-vien', ban, hop_thu.TEN)


def _ghi(ban, ten, nd, now):
    """Ghi một tệp của máy chủ vào hộp thư bàn khi nội dung đổi (hay mười phút một lần). Quá cỡ thì không ghi."""
    khoa = json.dumps(nd, sort_keys=True, ensure_ascii=False)
    cu = GH_GHI.get((ban, ten))
    if cu and cu[0] == khoa and now - cu[1] < 600 and os.path.exists(os.path.join(_hop(ban), ten)):
        return
    if len(khoa.encode('utf-8')) > GH_TOI_DA:
        logerr()
        return
    gat.ghi_json(os.path.join(_hop(ban), ten), dict(nd, v=1, luc=int(now)), ma_hoa='utf-8', ensure_ascii=False)
    GH_GHI[(ban, ten)] = (khoa, now)


def _xu_ly(so, cac, now):
    """Xét phiếu mới của mọi bàn, theo thứ tự tên (lúc bàn ghi). Trả các bàn có phiếu vừa xử lý."""
    moi = set()
    for ban in cac:
        d = os.path.join(_hop(ban), GH_HOI)
        try:
            ten = sorted(f for f in os.listdir(d) if gn.ten_phieu(f) and ban + '/' + f[:-5] not in so)
        except OSError:
            continue
        for f in ten[:20]:
            try:
                with open(os.path.join(d, f), 'rb') as fh:
                    b = fh.read(gn.PHIEU_CO + 1)
                j = json.loads(b.decode('utf-8-sig')) if len(b) <= gn.PHIEU_CO else None
            except (OSError, ValueError, RecursionError):
                j = None
            p = gn.doc_phieu(j, now)
            tra = {'error': p} if isinstance(p, str) else gn.tra_phieu(mc.giao_nguoi.kenh(ban, p[0], p[1], now))
            so[ban + '/' + f[:-5]] = [int(now), tra]
            moi.add(ban)
    return moi


def _day(so, cac, now):
    """giao-ds.json cho mọi bàn, giao-ql.json cho bàn người quản lý."""
    for ban in cac:
        try:
            k = ban + '/'
            tra = dict(sorted(((x[len(k):], v[1]) for x, v in so.items() if x.startswith(k)), reverse=True)[:30])
            ds = mc.giao_nguoi.kenh(ban, 'giao_ds', {}, now)
            if 'error' in ds and not tra:
                continue
            _ghi(ban, GH_DS, {'ds': ds if 'error' not in ds else None, 'tra': tra}, now)
            if ds.get('quan_ly'):
                _ghi(ban, GH_QL, {'ql': mc.giao_nguoi.kenh(ban, 'giao_ql', {}, now)}, now)
            elif os.path.exists(os.path.join(_hop(ban), GH_QL)):
                _ghi(ban, GH_QL, {'ql': None}, now)
        except OSError:
            logerr()


def gh_tick(now=None):
    """Xử lý phiếu mới; đẩy danh sách việc cho các bàn vừa có phiếu, và cho mọi bàn mỗi GH_NHIP giây (việc đổi qua kênh bàn hay qua
    phiếu của bàn khác cũng tới nơi)."""
    now = time.time() if now is None else now
    cac = mc.sep_day._cac_ban()
    with gh_lock:
        so = _doc_so()
        moi = _xu_ly(so, cac, now)
        cu = [k for k, v in so.items() if not isinstance(v[0], (int, float)) or now - v[0] > GH_GIU]
        for k in cu:
            so.pop(k)
        if moi or cu:
            gat.ghi_json(GH_SO, so, ma_hoa='utf-8', ensure_ascii=False)
        if moi or now - GH['luc'] >= GH_NHIP or now < GH['luc']:
            GH['luc'] = now
            _day(so, cac, now)


def gh_loop():
    time.sleep(20)
    while True:
        try:
            gh_tick()
        except Exception:
            logerr()
        time.sleep(5)
