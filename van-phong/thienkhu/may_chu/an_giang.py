# -*- coding: utf-8 -*-
"""An Giang trên máy chủ: giữ sổ trạng thái 105 xã (Nhat-ky\\an-giang.json), nhận phiếu sửa của các bàn, gửi bản trạng thái cho các bàn được xem.

Bàn Việc ghi phiếu sửa vào _hop-thu\\an-giang\\<mã>.json = {"v": 1, "ma", "luc", "xa": mã xã, "thay": {trường: giá trị}}; máy chủ ghi vào sổ
(người sửa là tên bàn: lấy theo thư mục, không theo phiếu) rồi đặt _hop-thu\\an-giang-tt.json = {"v": 1, "duoc": true, "luc", "tt", "ls", "da": [mã phiếu đã nhận]}
cho mọi bàn được xem (phan_quyen "*" hay có mục "An Giang"; chưa đặt phan_quyen thì mọi bàn). Bàn không được xem thì nhận {"duoc": false} và phiếu
của bàn đó bị bỏ qua. Người điều hành sửa thẳng trên trang máy chủ (lệnh ag_sua). Phiếu là dữ liệu: chỉ đọc mã xã và các trường đã biết.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (phần khác của máy chủ gọi theo tên phần: mc.dong_bo.st_day)
from thienkhu import an_giang, lay_lai  # noqa: E402

AG_FILE = os.path.join(LOG_DIR, 'an-giang.json')
AG = {'tt': {}, 'ls': [], 'phieu': {}}
AG_DANG = {}                 # bàn -> mã băm bản trạng thái đã gửi (chỉ trong bộ nhớ: máy chủ chạy lại thì gửi lại một lần)
AG_PHIEU, AG_TT = 'an-giang', 'an-giang-tt.json'
AG_GIU = 2000             # số mã phiếu đã nhận giữ lại để không làm một phiếu hai lần
ag_lock = threading.Lock()


def ag_nap():
    try:
        with open(AG_FILE, encoding='utf-8') as f:
            j = json.load(f)
    except (OSError, ValueError):
        return
    if isinstance(j, dict):
        with ag_lock:
            AG.update(tt=j.get('tt') if isinstance(j.get('tt'), dict) else {}, ls=j.get('ls') if isinstance(j.get('ls'), list) else [],
                      phieu=j.get('phieu') if isinstance(j.get('phieu'), dict) else {})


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
        tt, ls = an_giang.gon(AG), list(AG['ls'][-30:])
    for ban in _ag_ban():
        j = ({'v': 1, 'duoc': True, 'tt': tt, 'ls': ls, 'da': da.get(ban, [])[-200:]} if ag_duoc(ban) else {'v': 1, 'duoc': False})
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


def ag_xem():
    """Phần An Giang trong bản trạng thái của trang máy chủ."""
    with ag_lock:
        return {'tt': an_giang.gon(AG), 'ls': list(AG['ls'][-40:])[::-1], 'dem': an_giang.dem(AG)}


def ag_loop():
    while True:
        try:
            ag_tick()
        except Exception:
            logerr()
        time.sleep(5)
