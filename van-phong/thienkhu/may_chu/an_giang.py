# -*- coding: utf-8 -*-
"""An Giang trên máy chủ: giữ sổ trạng thái 105 xã (Nhat-ky\\an-giang.json), nhận phiếu sửa của các bàn, gửi bản trạng thái cho các bàn được xem.

Bàn Việc ghi phiếu sửa vào _hop-thu\\an-giang\\<mã>.json = {"v": 1, "ma", "luc", "xa": mã xã, "thay": {trường: giá trị}}; máy chủ ghi vào sổ
(người sửa là tên bàn: lấy theo thư mục, không theo phiếu) rồi đặt _hop-thu\\an-giang-tt.json = {"v": 1, "duoc": true, "luc", "tt", "ls", "da": [mã phiếu đã nhận]}
cho mọi bàn được xem (phan_quyen "*" hay có mục "An Giang"; chưa đặt phan_quyen thì mọi bàn). Bàn không được xem thì nhận {"duoc": false} và phiếu
của bàn đó bị bỏ qua. Người điều hành sửa thẳng trên trang máy chủ (lệnh ag_sua). Phiếu là dữ liệu: chỉ đọc mã xã và các trường đã biết.

Máy chủ tự phân loại và đề xuất (thienkhu/an_giang.phan_loai, de_xuat): đề xuất vào mục Cần để ý kèm nút giao thành việc cho bàn phụ trách
(lệnh ag_giao), vào báo cáo sáng, và lên trang An Giang của máy chủ lẫn các bàn. Nhat-ky\\an-giang-cu.json (dấu của app cũ có ngày) nếu có
thì được nhập một lần lúc máy chủ bật rồi đổi tên thành an-giang-cu.da-nhap.json.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (phần khác của máy chủ gọi theo tên phần: mc.dong_bo.st_day)
from thienkhu import an_giang, lay_lai  # noqa: E402

AG_FILE = os.path.join(LOG_DIR, 'an-giang.json')
AG = {'tt': {}, 'ls': [], 'phieu': {}, 'giao': {}}       # giao: mã đề xuất -> {'luc', 'ban', 'viec'} lần giao gần nhất
AG_CU = os.path.join(LOG_DIR, 'an-giang-cu.json')
AG_GIAO_LAI = 3 * 86400  # đề xuất đã giao cho một bàn thì chừng này giây sau mới nêu lại trong Cần để ý
AG_DANG = {}                 # bàn -> mã băm bản trạng thái đã gửi (chỉ trong bộ nhớ: máy chủ chạy lại thì gửi lại một lần)
AG_PHIEU, AG_TT = 'an-giang', 'an-giang-tt.json'
AG_GIU = 2000             # số mã phiếu đã nhận giữ lại để không làm một phiếu hai lần
ag_lock = threading.Lock()


def ag_nap():
    try:
        with open(AG_FILE, encoding='utf-8') as f:
            j = json.load(f)
    except (OSError, ValueError):
        j = None
    if isinstance(j, dict):
        with ag_lock:
            AG.update(tt=j.get('tt') if isinstance(j.get('tt'), dict) else {}, ls=j.get('ls') if isinstance(j.get('ls'), list) else [],
                      phieu=j.get('phieu') if isinstance(j.get('phieu'), dict) else {}, giao=j.get('giao') if isinstance(j.get('giao'), dict) else {})
    ag_nhap_cu()


def ag_nhap_cu():
    """Nhập một lần dấu của app cũ (có ngày đánh dấu) rồi đổi tên file để lần bật sau không nhập lại."""
    if not os.path.isfile(AG_CU):
        return
    try:
        with open(AG_CU, encoding='utf-8') as f:
            j = json.load(f)
    except (OSError, ValueError):
        j = None
    if isinstance(j, dict):
        with ag_lock:
            n = an_giang.nhap_cu(AG, j.get('hang'), str(j.get('ai') or an_giang.NGUOI_CU))
            ag_luu()
        emit('an_giang', 'Đã nhập dấu của app cũ cho %d xã, giữ ngày đánh dấu bên đó.' % n)
    try:
        os.replace(AG_CU, AG_CU[:-len('.json')] + '.da-nhap.json')
    except OSError:
        logerr()


def ag_luu():
    """Gọi khi đang giữ ag_lock."""
    if len(AG['phieu']) > AG_GIU:
        for k in sorted(AG['phieu'], key=AG['phieu'].get)[:len(AG['phieu']) - AG_GIU]:
            del AG['phieu'][k]
    try:
        os.makedirs(os.path.dirname(AG_FILE), exist_ok=True)
        with open(AG_FILE + '.tam', 'w', encoding='utf-8') as f:
            json.dump(AG, f, ensure_ascii=False)
        os.replace(AG_FILE + '.tam', AG_FILE)
    except OSError:
        logerr()


def ag_duoc(ban):
    """Bàn này có được xem và sửa trang An Giang không."""
    d = tai_lieu.muc_duoc(ban)
    return d is None or d == '*' or an_giang.MUC in d


def ag_sua(ma, thay, ai, now=None):
    """Một lần sửa (của bàn hay người điều hành). Trả về các trường đã đổi; ném ValueError khi sai."""
    now = time.time() if now is None else now
    with ag_lock:
        doi = an_giang.sua(AG, ma, thay, ai, now)
        ag_luu()
    if doi:
        x = an_giang.danh_sach().get(ma, {})
        viec = [{'gui': 'đã gửi email' if doi.get('gui') else 'bỏ đánh dấu đã gửi email', 'hop_dong': 'đã chốt hợp đồng' if doi.get('hop_dong') else 'huỷ chốt hợp đồng',
                 'dt': 'số điện thoại', 'email': 'email', 'ghi': 'ghi chú'}[k] for k in doi]
        emit('an_giang', '%s: %s %s' % (ai, x.get('ten', ma), ', '.join(viec)), owner=ai if ai in _ag_ban() else '')
    return doi


def _ag_ban():
    try:
        nv = os.path.join(KHO, 'Nhan-vien')
        return sorted(d for d in os.listdir(nv) if os.path.isdir(os.path.join(nv, d)))
    except OSError:
        return []


def ag_ban_lam():
    """Bàn phụ trách An Giang để giao việc một chạm: trong các bàn có mục An Giang trong phân quyền (chưa đặt phân quyền thì mọi bàn),
    bàn sửa An Giang gần nhất; chưa bàn nào sửa mà chỉ một bàn có mục An Giang thì bàn đó. Không rõ thì None."""
    ban = [b for b in _ag_ban() if b != mc.doi_may.DOI_NGUOI]
    ro = [b for b in ban if isinstance(tai_lieu.muc_duoc(b), set) and an_giang.MUC in tai_lieu.muc_duoc(b)]
    chon = ro or (ban if tai_lieu.muc_duoc(None) is None else [])
    with ag_lock:
        for x in reversed(AG['ls']):
            if x.get('ai') in chon:
                return x['ai']
    return ro[0] if len(ro) == 1 else None


def ag_can_de_y(now=None):
    """Đề xuất An Giang cho mục Cần để ý, kèm nút giao cho bàn phụ trách. Đề xuất vừa giao thì thôi nêu trong AG_GIAO_LAI."""
    now = time.time() if now is None else now
    with ag_lock:
        dx, giao = an_giang.de_xuat(AG, now), dict(AG.get('giao') or {})
    ban, W = ag_ban_lam(), []
    for d in dx:
        if now - (giao.get(d['ma']) or {}).get('luc', 0) < AG_GIAO_LAI:
            continue
        W.append({'muc': d['muc'], 'ma': 'ag-' + d['ma'], 'text': 'An Giang: ' + d['text'],
                  'goi_y': d['goi_y'] + ('' if ban else ' Muốn giao một chạm: thêm mục An Giang cho bàn phụ trách trong phân quyền.'),
                  'do': {'do': 'ag_giao', 'loai': d['ma']} if ban else None, 'nut': ('Giao cho ' + ban) if ban else '', 'ai': ban or ''})
    return W


def ag_giao(loai, now=None):
    """Giao một đề xuất thành việc trong hộp thư của bàn phụ trách (lệnh ag_giao trên trang máy chủ)."""
    now = time.time() if now is None else now
    with ag_lock:
        d = next((x for x in an_giang.de_xuat(AG, now) if x['ma'] == str(loai)), None)
        text = an_giang.loi_giao(AG, d, now) if d else ''
    if not d:
        return {'error': 'Đề xuất này không còn nữa: trang An Giang vừa đổi.'}
    ban = ag_ban_lam()
    if not ban:
        return {'error': 'Chưa rõ bàn nào phụ trách An Giang. Thêm mục An Giang cho bàn đó trong phân quyền.'}
    try:
        ma = mc.tro_ly.giao_viec(ban, text, datetime.datetime.fromtimestamp(now))
    except FileExistsError:
        return {'error': 'Việc này vừa được giao rồi.'}
    with ag_lock:
        AG.setdefault('giao', {})[d['ma']] = {'luc': int(now), 'ban': ban, 'viec': ma}
        ag_luu()
    emit('an_giang', 'Giao %s cho %s: %s' % (ma, ban, d['tieu']), owner=ban)
    return {'msg': 'Đã giao việc %s cho %s: %s. Bàn đó làm xong xã nào thì đánh dấu trên thẻ An Giang.' % (ma, ban, d['tieu'])}


def ag_bao_cao(now=None):
    """Mục An Giang của báo cáo sáng."""
    with ag_lock:
        return an_giang.bao_cao(AG, time.time() if now is None else now)


def _ag_ban_tt(now):
    """Phần chung của bản trạng thái gửi các bàn và trang máy chủ: sổ gọn, lịch sử, phân loại, đề xuất. Gọi khi đang giữ ag_lock."""
    pl = an_giang.phan_loai(AG, now)
    dx = [{k: x[k] for k in ('ma', 'muc', 'so', 'tieu', 'goi_y', 'xa')} for x in an_giang.de_xuat(AG, now, pl=pl)]
    return {'tt': an_giang.gon(AG), 'pl': {m: {k: r[k] for k in ('nhom', 'ten', 'loi', 'ngay', 'gan')} for m, r in pl.items()}, 'dx': dx}


def ag_tick(now=None):
    """Nhận phiếu sửa của mọi bàn, rồi gửi bản trạng thái mới cho bàn nào chưa có bản mới nhất."""
    now = time.time() if now is None else now
    da = {}
    for ban in _ag_ban():
        d = os.path.join(KHO, 'Nhan-vien', ban, hop_thu.TEN, AG_PHIEU)
        try:
            ten = sorted(f for f in os.listdir(d) if f.endswith('.json') and lay_lai.la_ma(f[:-5]))
        except OSError:
            continue
        duoc = ag_duoc(ban)
        for f in ten[-200:]:
            ma = f[:-5]
            k = ban + ':' + ma
            with ag_lock:
                if k in AG['phieu']:
                    da.setdefault(ban, []).append(ma)
                    continue
            j = lay_lai.doc(os.path.join(d, f), 20000) if duoc else None
            if isinstance(j, dict):
                try:
                    ag_sua(str(j.get('xa', '')), j.get('thay'), ban, min(float(j.get('luc') or now), now))
                except (ValueError, TypeError):
                    pass
            with ag_lock:
                AG['phieu'][k] = now
                ag_luu()
            da.setdefault(ban, []).append(ma)
    with ag_lock:
        chung, ls = _ag_ban_tt(now), list(AG['ls'][-30:])
    for ban in _ag_ban():
        j = (dict(chung, v=1, duoc=True, ls=ls, da=da.get(ban, [])[-200:]) if ag_duoc(ban) else {'v': 1, 'duoc': False})
        bam = hashlib.sha256(json.dumps(j, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()
        if AG_DANG.get(ban) == bam:
            continue
        p = os.path.join(KHO, 'Nhan-vien', ban, hop_thu.TEN)
        try:
            os.makedirs(p, exist_ok=True)
            with open(os.path.join(p, AG_TT + '.tam'), 'w', encoding='utf-8') as fh:
                json.dump(dict(j, luc=int(now)), fh, ensure_ascii=False)
            os.replace(os.path.join(p, AG_TT + '.tam'), os.path.join(p, AG_TT))
        except OSError:
            logerr()
            continue
        AG_DANG[ban] = bam
        mc.dong_bo.st_day(ban, (hop_thu.TEN,))


def ag_xem(now=None):
    """Phần An Giang trong bản trạng thái của trang máy chủ: thêm bàn phụ trách và lần giao gần nhất của từng đề xuất."""
    now = time.time() if now is None else now
    ban = ag_ban_lam()
    with ag_lock:
        return dict(_ag_ban_tt(now), ls=list(AG['ls'][-40:])[::-1], dem=an_giang.dem(AG), ban=ban or '', giao=dict(AG.get('giao') or {}))


def ag_loop():
    while True:
        try:
            ag_tick()
        except Exception:
            logerr()
        time.sleep(5)
