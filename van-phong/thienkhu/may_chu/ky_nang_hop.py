# -*- coding: utf-8 -*-
"""B78: luật và kỹ năng (GIAO-THUC mục 21) qua hộp thư đồng bộ, cho bàn không nối được kênh bàn (mạng nội bộ). Cùng cách B71 làm cho giao việc:
kênh bàn chỉ là đường nhanh, hộp thư (Syncthing, chỉ tin nhắn .json) là đường luôn có.

Đọc: phiếu _hop-thu\\kn-hoi\\<mili giây>-<mã>.json ({v, loai, d, luc}) của mọi bàn có thật (sep_day._cac_ban). Phiếu nằm trong thư mục của chính
bàn nên bàn đó là người gửi. Mỗi phiếu xử lý một lần bằng đúng ky_nang_tt.kenh; trả lời ghi vào sổ Nhat-ky\\kn-hop.json.
Ghi (tệp của máy chủ trong hộp thư, như giao-ds.json): kn-ds.json ({v, ds, tra, luc}: câu trả lời ky_nang_ds của bàn đó và trả lời các phiếu gần
đây) và kn-muc\\<n>.json ({v, muc: {khoá: {phien_ban, sha, cung, tep}}, luc}: chữ các mục bàn được nhận, chia nhiều tệp cho vừa cỡ). Bàn kiểm lại
mã băm từng mục trước khi dùng. Tệp kn-muc thừa (thư viện nhỏ đi) ghi đè bản rỗng, không xoá. Không sửa, không xoá tệp nào của bàn.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402
from thienkhu import giao_nguoi as gn, kho_ky_nang as kkn  # noqa: E402

KH_HOI, KH_DS, KH_MUC = 'kn-hoi', 'kn-ds.json', 'kn-muc'
KH_SO = os.path.join(LOG_DIR, 'kn-hop.json')       # {"<bàn>/<tên phiếu>": [lúc xử lý, trả lời]}
KH_LOAI = ('ky_nang_ds', 'ky_nang_de_xuat', 'ky_nang_xin_xem', 'phan_hoi', 'ho_so', 'ky_nang_de_xuat_lo', 'ky_nang_quyet', 'ky_nang_doi_tang', 'tu_tao_bam', 'ky_nang_he_thong', 'ky_nang_go_kho')   # ky_nang_lay không đi phiếu: máy chủ đẩy sẵn kn-muc
KH_GIU = 3 * 86400                                 # giữ dấu phiếu đã xử lý lâu hơn tuổi tối đa của phiếu: không làm lại
KH_PHIEU = 1024 * 1024                             # byte tối đa một phiếu (một kỹ năng tới 400 KB chữ)
KH_MUC_CO = 1024 * 1024                            # byte tối đa một tệp kn-muc
KH_MOI_LUOT = 20                                   # phiếu mỗi bàn mỗi lượt
KH_NHIP = 60                                       # giây giữa hai lần đẩy thư viện cho mọi bàn
KH_TRA = ('ma', 'msg', 'error', 'quet', 'goi_y', 'tt', 'kq', 'lo')   # phần trả lời phiếu ghi vào kn-ds.json; tt: duyet, cho, chan (đề xuất)
KH_GHI = {}                                        # (bàn, tệp) -> (khoá nội dung, lúc) của lần ghi gần nhất
KH = {'luc': 0}
kn_hop_lock = threading.Lock()


def _hop(ban):
    return os.path.join(KHO, 'Nhan-vien', ban, hop_thu.TEN)


def _doc_so():
    try:
        j, _ = gat.doc_json(KH_SO)
    except OSError:
        j = None
    return {k: v for k, v in j.items() if isinstance(v, list) and len(v) == 2} if isinstance(j, dict) else {}


def _ghi(ban, ten, nd, now):
    """Ghi một tệp của máy chủ vào hộp thư bàn khi nội dung đổi (hay mười phút một lần)."""
    khoa = json.dumps(nd, sort_keys=True, ensure_ascii=False)
    cu = KH_GHI.get((ban, ten))
    p = os.path.join(_hop(ban), *ten.split('/'))
    if cu and cu[0] == khoa and now - cu[1] < 600 and os.path.exists(p):
        return
    gat.ghi_json(p, dict(nd, v=1, luc=int(now)), ma_hoa='utf-8', ensure_ascii=False)
    KH_GHI[(ban, ten)] = (khoa, now)


def doc_phieu(j, now):
    """Phiếu bàn ghi (dữ liệu từ máy nhân viên): (loai, d) hay câu lỗi cho người đọc."""
    if not isinstance(j, dict) or j.get('loai') not in KH_LOAI or not isinstance(j.get('d'), dict):
        return 'Phiếu không đúng dạng.'
    luc = j.get('luc')
    if not isinstance(luc, (int, float)) or isinstance(luc, bool) or not 0 <= luc < 1e11 or now - luc > gn.PHIEU_TUOI:     # NaN, vô cực, số quá lớn: không nhận (B160)
        return 'Phiếu này ghi đã quá hai ngày nên công ty không làm. Bấm lại nếu vẫn cần.'
    return j['loai'], j['d']


def _xu_ly(so, cac, now):
    """Xét phiếu mới của mọi bàn, theo thứ tự tên (lúc bàn ghi). Trả các bàn có phiếu vừa xử lý."""
    moi = set()
    for ban in cac:
        d = os.path.join(_hop(ban), KH_HOI)
        try:
            ten = sorted(f for f in os.listdir(d) if gn.ten_phieu(f) and ban + '/' + f[:-5] not in so)
        except OSError:
            continue
        for f in ten[:KH_MOI_LUOT]:
            try:
                with open(os.path.join(d, f), 'rb') as fh:
                    b = fh.read(KH_PHIEU + 1)
                j = json.loads(b.decode('utf-8-sig')) if len(b) <= KH_PHIEU else None
            except (OSError, ValueError, RecursionError):
                j = None
            p = doc_phieu(j, now)
            if isinstance(p, str):
                tra = {'error': p}
            else:
                r = mc.ky_nang_tt.kenh(ban, p[0], p[1])
                mc.kenh_ban.bao_tin(ban, p[0], r)       # trang máy chủ thấy tin đi hộp thư như tin đi mạng nội bộ
                tra ={k: r[k] for k in KH_TRA if k in r} if isinstance(r, dict) else {'error': 'Máy chủ không trả lời được.'}
            so[ban + '/' + f[:-5]] = [int(now), tra]
            moi.add(ban)
    return moi


def _goi_muc(ds, vai):
    """Chữ các mục trong ds, chia thành nhiều gói, mỗi gói không quá KH_MUC_CO byte."""
    goi, cur, co = [], {}, 0
    for x in ds:
        m = kkn.lay_cho_ban(mc.ky_nang_tt.KN_GOC, vai, x['khoa'])
        if not m:
            continue
        n = len(json.dumps(m['tep'], ensure_ascii=False).encode('utf-8')) + 200
        if cur and co + n > KH_MUC_CO:
            goi.append(cur)
            cur, co = {}, 0
        cur[m['khoa']] = {k: m[k] for k in ('phien_ban', 'sha', 'cung', 'tep')}
        co += n
    return goi + [cur] if cur else goi


def _day(so, ban, now):
    """kn-ds.json và các tệp kn-muc cho một bàn. Chữ các mục chỉ dựng lại khi bộ luật và kỹ năng của bàn đổi (phien_ban_luat)."""
    k = ban + '/'
    try:      # B78: giữ trả lời của mọi phiếu bàn chưa bỏ (bàn đọc xong mới bỏ phiếu), để một lần thả 1.000 mục (40 lô) không rơi trả lời nào
        con = {f[:-5] for f in os.listdir(os.path.join(_hop(ban), KH_HOI)) if f.endswith('.json')}
    except OSError:
        con = set()
    tra = dict(sorted(((x[len(k):], v[1]) for x, v in so.items() if x.startswith(k)), reverse=True)[:30])
    tra.update(sorted(((x[len(k):], v[1]) for x, v in so.items() if x.startswith(k) and x[len(k):] in con), reverse=True)[:500])
    r = mc.ky_nang_tt.kenh(ban, 'ky_nang_ds', {})
    ds = None if 'error' in r else r
    if ds is not None and KH_GHI.get((ban, 'muc'), (None,))[0] != ds['phien_ban_luat']:
        goi = _goi_muc(ds['ds'], ds['vai'])
        try:
            cu = len([f for f in os.listdir(os.path.join(_hop(ban), KH_MUC)) if re.fullmatch(r'\d+\.json', f)])
        except OSError:
            cu = 0
        for i in range(max(len(goi), cu)):
            _ghi(ban, '%s/%d.json' % (KH_MUC, i), {'muc': goi[i] if i < len(goi) else {}}, now)
        KH_GHI[(ban, 'muc')] = (ds['phien_ban_luat'], now)
    _ghi(ban, KH_DS, dict({'ds': ds, 'tra': tra}, **({'loi': str(r['error'])[:300]} if ds is None else {})), now)    # lập danh sách hỏng: bàn ghi rõ lý do, không im lặng


def kn_hop_tick(now=None):
    """Xử lý phiếu mới; đẩy thư viện cho các bàn vừa có phiếu, và cho mọi bàn mỗi KH_NHIP giây (người điều hành vừa duyệt, gán vai, hay đổi
    sơ đồ người thì bàn nhận ở lượt kế)."""
    now = time.time() if now is None else now
    cac = mc.sep_day._cac_ban()
    with kn_hop_lock:
        so = _doc_so()
        moi = _xu_ly(so, cac, now)
        cu = [k for k, v in so.items() if not isinstance(v[0], (int, float)) or now - v[0] > KH_GIU]
        for k in cu:
            so.pop(k)
        if moi or cu:
            gat.ghi_json(KH_SO, so, ma_hoa='utf-8', ensure_ascii=False)
        tat_ca = now - KH['luc'] >= KH_NHIP or now < KH['luc']
        if tat_ca:
            KH['luc'] = now
        for ban in cac:
            if tat_ca or ban in moi:
                try:
                    _day(so, ban, now)
                except OSError:
                    logerr()


def kn_hop_loop():
    time.sleep(25)
    while True:
        try:
            kn_hop_tick()
        except Exception:
            logerr()
        time.sleep(5)
