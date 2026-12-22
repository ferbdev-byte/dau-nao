# -*- coding: utf-8 -*-
"""B35: người duyệt xét tài liệu trong Bàn Việc, chống phá (sửa xoá hàng loạt, hàng chờ tệp lớn), sổ ai lấy tài liệu nào.

Quy tắc nằm trong thienkhu/duyet.py, chong_pha.py, so_lay.py và phien_ban.py; ở đây nối chúng với hộp thư của bàn, cấu hình, vòng nền, Cần để ý.
Ghi vào hộp thư: chỉ tệp của máy chủ (duyet.json, duyet-tra\\<mã>.json), như ban-nay.json; không sửa, không xoá tệp nào của bàn.
Không ghi Drive. Không xoá bản cũ nào.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402
from thienkhu import duyet as dv_quy, chong_pha, so_lay, phien_ban  # noqa: E402

DV_GUI, DV_TRA, DV_TEP = 'duyet-gui', 'duyet-tra', 'duyet.json'
DV_GHI = {}                  # bàn -> (khoá nội dung, lúc) của lần ghi duyet.json gần nhất
SL_XEM = 300                 # số dòng sổ lấy gửi cho bàn có quyền
CP_FILE = os.path.join(LOG_DIR, 'chong-pha.json')
CP = {'dot': {}}             # đợt hàng loạt: bàn -> {tu, den, so, bao}; nhớ qua khởi động lại để không báo khẩn lại
CP_KHO = {}                  # bàn -> mốc thay đổi trong kho (lần quét), chỉ trong bộ nhớ
CP_HANG = {'lon': 0, 'nhieu': 0}
SL = {'ds': None}            # sổ lấy đã đọc (mới nhất trước); None: chưa đọc từ đĩa
dv_lock = threading.Lock()


def _conf(k):
    return dict(load_conf(CONF_KHO), **load_conf()).get(k)


def dv_quyen():
    """Bàn có quyền duyệt và xem sổ lấy tài liệu: nguoi_duyet trong cau-hinh.json, đọc lại mỗi lần. Thiếu hay sai: không bàn nào."""
    return dv_quy.quyen(_conf('nguoi_duyet'))


def _nhay(ten):
    return sensitive_path([ten])


def _kin(dr):
    """Tài liệu kín (lương, chấm công, nhân sự, pháp lý, kế toán, thư mục mật) hay tên giống bí mật: không gửi chữ bên trong sang bàn duyệt."""
    return tai_lieu.drive_kin(dr) or sensitive_path(dr.split('/'))


# ---------- sổ ai lấy tài liệu nào ----------
def sl_ds():
    with dv_lock:
        if SL['ds'] is None:
            try:
                SL['ds'] = so_lay.doc(LOG_DIR, time.time())
            except OSError:
                SL['ds'] = []
        return list(SL['ds'])


def sl_ghi(ban, ten, cach, now=None):
    """Ghi một lần máy chủ giao tài liệu. Lỗi ghi sổ không làm hỏng việc giao."""
    now = time.time() if now is None else now
    sl_ds()                      # nạp sổ cũ trước khi ghi, để dòng vừa ghi không vào hai lần
    try:
        d = so_lay.ghi(LOG_DIR, ban, so_lay.che(ten, _nhay), cach, now)     # tên giống bí mật che ngay khi ghi: sổ nằm trong Nhat-ky, đi theo bản sao lưu
    except OSError:
        logerr()
        return
    with dv_lock:
        SL['ds'] = ([d] + SL['ds'])[:5000]


def sl_xem(toi_da=500):
    """Sổ đã che tên nhạy cảm, cho trang điều hành."""
    return so_lay.xem(sl_ds()[:toi_da], _nhay)


# ---------- người duyệt ----------
def _ngan(now):
    return mc.ban.ngan_xem(now)[0]


def dv_noi_dung(ban, now, ngan=None, so=None):
    """Nội dung duyet.json của một bàn: đủ khi bàn có quyền, {"v":1,"quyen":false} khi không."""
    if dv_quy.khoa(ban) not in dv_quyen():
        return {'v': 1, 'quyen': False}
    ngan = _ngan(now) if ngan is None else ngan
    so = phien_ban.doc(KHO) if so is None else so
    return {'v': 1, 'quyen': True, 'luc': int(now), 'ds': dv_quy.cho_duyet(KHO, so, ngan, ban, kin=_kin),'so_lay': so_lay.xem(sl_ds()[:SL_XEM], _nhay)}


def dv_ghi_rieng(ban, now, ngan=None, so=None, nguon=None):
    """Ghi duyet.json vào hộp thư của bàn có quyền; bàn không quyền mà còn tệp cũ thì ghi đè bằng bản rỗng. Bàn khác không có tệp này.
    B63: nguon là bàn chính khi ban là bàn phụ của cùng một người: nội dung (quyền, hàng chờ duyệt) theo bàn chính, ghi vào hộp thư của ban."""
    hop = os.path.join(KHO, 'Nhan-vien', ban, hop_thu.TEN)
    p = os.path.join(hop, DV_TEP)
    nd = dv_noi_dung(nguon or ban, now, ngan, so)
    if not nd['quyen'] and not os.path.exists(p):
        return
    k = json.dumps({x: y for x, y in nd.items() if x != 'luc'}, sort_keys=True, ensure_ascii=False)
    cu = DV_GHI.get(ban)
    if cu and cu[0] == k and now - cu[1] < 600:
        return
    gat.ghi_json(p, nd, ma_hoa='utf-8', ensure_ascii=False)
    DV_GHI[ban] = (k, now)


def dv_kq(drive, so):
    """Phần drive của ban-nay.json kèm kết quả duyệt của từng tệp (bản sao)."""
    return dict(drive, tep=dv_quy.kq_cho_ban(drive.get('tep'), so))


DV_HAN = 2                   # ngày: tệp chờ duyệt quá ngần này mà chưa ai xét thì lên Cần để ý (cấu hình han_cho_duyet_ngay)
DV_NHO = {'luc': 0, 'nk': [], 'cdy': []}     # /api/state hỏi luôn: sổ phiên bản đọc lại nhiều nhất mỗi phút một lần


def _dv_nho(now):
    if now - DV_NHO['luc'] >= 60 or now < DV_NHO['luc']:
        so = phien_ban.doc(KHO)
        DV_NHO.update(luc=now, nk=dv_quy.nhat_ky(so, tai_lieu.chu_drive(KHO), lambda ten: so_lay.che(ten, _nhay)), cdy=_cdy(so, now))
    return DV_NHO


def dv_nk(now=None):
    """B59: nhật ký duyệt cho trang điều hành (ai duyệt hay trả lại tệp nào, lúc nào), lấy từ sổ phiên bản; tên giống bí mật đã che."""
    return list(_dv_nho(time.time() if now is None else now)['nk'])


def dv_can_de_y(now=None):
    """B59: hàng chờ duyệt có tệp quá hạn thì một mục Cần để ý."""
    return list(_dv_nho(time.time() if now is None else now)['cdy'])


def _cdy(so, now):
    """Không có người duyệt nào trong cấu hình thì mức cao và nói rõ, vì tệp sẽ chờ mãi."""
    ngay = _conf('han_cho_duyet_ngay')
    ngay = ngay if isinstance(ngay, (int, float)) and not isinstance(ngay, bool) and 0 < ngay <= 60 else DV_HAN
    ds = dv_quy.qua_han(so, _ngan(now), now, ngay)
    if not ds:
        return []
    b, ten, tu = ds[0]
    ai = sorted(dv_quyen())
    return [{'muc': 'vua' if ai else 'cao', 'ma': 'cho-duyet-qua-han', 'ai': '',
             'text': '%d tệp chờ duyệt quá %s ngày chưa ai xét. Lâu nhất: “%s” của %s, chờ từ %s.' % (
                 len(ds), ('%g' % ngay).replace('.', ','), so_lay.che(ten, _nhay), b, time.strftime('%d/%m', time.localtime(tu))),
             'goi_y': 'Nhắc người duyệt mở màn Duyệt tài liệu trong Bàn Việc.' if ai else
                      'Chưa có ai được giao duyệt: ghi tên bàn người duyệt vào khoá nguoi_duyet trong cau-hinh.json.'}]


def dv_tra(ban, ma, tt, loi):
    d = os.path.join(KHO, 'Nhan-vien', ban, hop_thu.TEN, DV_TRA)
    os.makedirs(d, exist_ok=True)
    gat.ghi_json(os.path.join(d, ma + '.json'), {'ma': ma, 'tt': tt, 'loi': loi}, ma_hoa='utf-8', ensure_ascii=False)


def dv_xet(ai, j, now, ngan=None):
    """Xét một phiếu của bàn ai. Trả về (mã phiếu hay None, '' khi đã ghi sổ hay câu lỗi)."""
    p = dv_quy.doc_phieu(j)
    if isinstance(p, str):
        return None, p
    ngan = _ngan(now) if ngan is None else ngan
    loi = dv_quy.xet(ai, p, dv_quyen(), ngan) or phien_ban.ghi_duyet(KHO, p['tep'], p['sha'], p['q'], ai, now, p['ly'], p['ma'])
    if not loi:
        DV_NHO['luc'] = 0                   # nhật ký duyệt trên trang điều hành hiện ngay quyết định này
        ten = next((t.get('ten') for x in ngan.values() for t in x.get('tep') or [] if t.get('ma') == p['tep']), p['tep'])
        emit('duyet', '%s %s “%s”%s' % (ai, 'duyệt' if p['q'] == 'duyet' else 'trả lại', ten, (': ' + p['ly']) if p['ly'] else ''), owner=ai)
    return p['ma'], loi


def dv_tick(now=None):
    """Đọc phiếu mới của các bàn có quyền (phiếu đã có trả lời thì bỏ qua), ghi trả lời. Bàn không quyền: không đọc phiếu nào."""
    now = time.time() if now is None else now
    ngan = None
    q = dv_quyen()
    try:
        ban = os.listdir(os.path.join(KHO, 'Nhan-vien'))
    except OSError:
        ban = []
    chan = mc.ban.tdk_chan()                                         # B36: bàn tự đăng ký chưa xác minh không gửi phiếu duyệt được
    for ai in sorted(b for b in ban if dv_quy.khoa(b) in q and b not in chan):      # tên thư mục bàn có thật, không phải chữ gõ trong cấu hình
        hop = os.path.join(KHO, 'Nhan-vien', ai, hop_thu.TEN)
        try:
            gui = os.listdir(os.path.join(hop, DV_GUI))
        except OSError:
            continue
        try:
            da = set(os.listdir(os.path.join(hop, DV_TRA)))
        except OSError:
            da = set()
        for f in sorted(f for f in gui if f.endswith('.json') and f not in da)[:50]:     # bỏ phiếu đã trả lời trước khi cắt, để phiếu mới luôn tới lượt
            try:
                with open(os.path.join(hop, DV_GUI, f), encoding='utf-8-sig') as fh:
                    j = json.loads(fh.read(4000))
            except (OSError, ValueError, RecursionError):       # RecursionError: JSON lồng quá sâu (B160)
                j = None
            if not isinstance(j, dict) or str(j.get('ma')) + '.json' != f:
                loi = 'Phiếu không đọc được, hay tên tệp khác mã phiếu.'      # không xét; vẫn trả lời theo tên tệp để không đọc lại mãi
            else:
                ngan = _ngan(now) if ngan is None else ngan
                loi = dv_xet(ai, j, now, ngan)[1]
            try:
                dv_tra(ai, f[:-5], 'khong' if loi else 'nhan', loi or 'Máy chủ đã ghi quyết định vào sổ phiên bản.')
            except OSError:
                logerr()
            DV_GHI.pop(ai, None)            # danh sách của bàn duyệt đổi: ghi lại ngay lượt sau


def dv_loop():
    time.sleep(20)
    while True:
        try:
            dv_tick()
        except Exception:
            logerr()
        time.sleep(5)


# ---------- chống phá ----------
def cp_nap():
    try:
        j, _ = gat.doc_json(CP_FILE)
    except OSError:
        return
    if isinstance(j, dict) and isinstance(j.get('dot'), dict):
        with dv_lock:
            CP['dot'] = {b: d for b, d in j['dot'].items() if isinstance(d, dict) and {'tu', 'den', 'so', 'bao'} <= set(d)}


def cp_kho(changes, now=None):
    """Lần quét kho vừa thấy thay đổi: đếm file_mod và file_del theo bàn (xoá và đổi tên đều hiện là file_del)."""
    now = time.time() if now is None else now
    dem = {}
    for kind, rel, _s in changes:
        p = rel.split(os.sep)
        if kind in ('file_mod', 'file_del') and len(p) >= 3 and p[0].lower() == 'nhan-vien':
            dem[p[1]] = dem.get(p[1], 0) + 1
    with dv_lock:
        for b, n in dem.items():
            chong_pha.them(CP_KHO, b, n, now)


def cp_tick(now=None, bao=None):
    """Đếm thay đổi theo bàn trong mười lăm phút qua (Drive qua sổ phiên bản, kho qua lần quét); đợt mới thì sự kiện và một tin khẩn."""
    now = time.time() if now is None else now
    bao = notify if bao is None else bao
    so = phien_ban.doc(KHO)
    CP_HANG.update(phien_ban.so_hang(so))
    dem = chong_pha.dem_so(so, tai_lieu.chu_drive(KHO), now - chong_pha.CUA_SO, now)
    with dv_lock:
        for b, n in chong_pha.dem_moc(CP_KHO, now).items():
            dem[b] = dem.get(b, 0) + n
        moi = chong_pha.xet(CP['dot'], dem, now, chong_pha.nguong(_conf('chong_pha_nguong')))
        dot = {b: dict(CP['dot'][b]) for b in moi}
    for b in moi:
        cau = '%s vừa sửa, đổi tên hay xoá %d tệp trong mười lăm phút (tính cả tệp không còn thấy trên Drive). Máy chủ vẫn giữ mọi bản cũ.' % (b, dot[b]['so'])
        emit('chong_pha', cau, owner=b)
        bao('KHẨN: ' + cau + ' Hỏi người đó ngay; xem mục Cần để ý.')
        with dv_lock:
            CP['dot'][b]['bao'] = True
    if moi:
        try:
            with dv_lock:
                gat.ghi_json(CP_FILE, CP, ma_hoa='utf-8', ensure_ascii=False)
        except OSError:
            logerr()
    return moi


def cp_loop():
    time.sleep(30)
    while True:
        try:
            cp_tick()
        except Exception:
            logerr()
        time.sleep(60)


def hang_loop():
    """Hàng chờ sổ phiên bản: tệp lớn và đợt tệp mới quá nhiều, làm dần ngoài lượt kéo Drive."""
    time.sleep(45)
    while True:
        try:
            n = phien_ban.ghi_hang(KHO, time.time())
        except Exception:
            logerr()
            n = 0
        time.sleep(5 if n else 30)


def cp_can_de_y(now=None):
    now = time.time() if now is None else now
    with dv_lock:
        dot = sorted((b, dict(d)) for b, d in CP['dot'].items() if now - d['den'] <= chong_pha.GIU)
    ra = [{'muc': 'cao', 'ma': 'chong-pha-%s-%d' % (b, d['tu']),
           'text': '%s sửa, đổi tên hay xoá %d tệp trong mười lăm phút (tính cả tệp không còn thấy trên Drive), lúc %s.' % (b, d['so'], time.strftime('%H:%M ngày %d/%m', time.localtime(d['tu']))),
           'goi_y': 'Hỏi %s có cố ý không. Máy chủ vẫn giữ mọi bản cũ: tệp Drive xem ở sổ phiên bản, tệp trong kho lấy lại ở Bàn Việc, mục File đã xoá.' % b,
           'ai': ''} for b, d in dot]
    if CP_HANG['lon'] or CP_HANG['nhieu']:
        ra.append({'muc': 'vua', 'ma': 'hang-cho-ban', 'text': 'Sổ phiên bản Drive đang xếp hàng %d tệp lớn hơn 200 MB và %d tệp mới vượt 2.000 tệp một ngày của một bàn.'
                   % (CP_HANG['lon'], CP_HANG['nhieu']), 'goi_y': 'Máy chủ tự làm dần, lượt kéo Drive không bị chậm. Nhiều tệp mới bất thường thì hỏi bàn đó.', 'ai': ''})
    return ra
