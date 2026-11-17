# -*- coding: utf-8 -*-
"""Mục Google Drive nhiều bàn cùng được chia sẻ: chia cho đúng một bàn kéo về, để máy chủ không giữ hai bản.

Người nghỉ việc share cho cả B và C; cả hai nối Google Drive trên Bàn Việc thì cả hai cùng thấy mục đó trong Được chia sẻ với tôi.
Bàn Việc gửi danh sách mã Drive của các mục đó vào _hop-thu\\drive-chung; ở đây trả lời trong _hop-thu\\drive-chung-tra: mục nào bàn đó giữ
(cua_ban), mục nào bàn khác đã giữ (ban_khac). Mã nào bàn nào báo trước thì bàn đó giữ; bàn giữ mà bảy ngày không báo lại mục đó
(đã ngắt Drive, máy hỏng, người nghỉ) thì giao cho bàn báo kế tiếp. Phiếu là dữ liệu: chỉ đọc mã và tên, không làm gì khác.
Hợp đồng: docs/GIAO-THUC.md mục 17.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (phần khác của máy chủ gọi theo tên phần: mc.dong_bo.st_day)

CS_FILE = os.path.join(LOG_DIR, 'drive-chia-se.json')
CS = {'muc': {}, 'phieu': {}}      # muc: mã Drive -> {ban, ten, thay}; phieu: mã phiếu đã trả lời -> lúc
CS_GIU = 7 * 86400
_CS_ID = re.compile(r'^[\w-]{10,120}$')
_CS_MA = re.compile(r'^\d{8}-\d{6}-[0-9a-f]{4}$')
cs_lock = threading.Lock()


def cs_nap():
    try:
        with open(CS_FILE, encoding='utf-8') as f:
            j = json.load(f)
        if isinstance(j, dict):
            for k in CS:
                if isinstance(j.get(k), dict):
                    CS[k] = j[k]
    except (OSError, ValueError):
        pass


def cs_luu():
    now = time.time()
    for k in [k for k, v in CS['phieu'].items() if now - v > 7 * 86400]:
        del CS['phieu'][k]
    try:
        os.makedirs(os.path.dirname(CS_FILE), exist_ok=True)
        with open(CS_FILE + '.tam', 'w', encoding='utf-8') as f:
            json.dump(CS, f, ensure_ascii=False)
        os.replace(CS_FILE + '.tam', CS_FILE)
    except OSError:
        logerr()


def cs_chia(ban, ds, now):
    """Chia các mục một bàn vừa báo. Trả về câu trả lời {cua_ban: [mã], ban_khac: [{id, ten, ban}]}."""
    cua, khac = [], []
    with cs_lock:
        for x in ds[:2000]:
            if not isinstance(x, dict) or not _CS_ID.match(str(x.get('id', ''))):
                continue
            ma, ten = str(x['id']), ' '.join(str(x.get('ten', '')).split())[:200]
            e = CS['muc'].get(ma)
            if not e or (e['ban'] != ban and now - e['thay'] > CS_GIU):
                e = CS['muc'][ma] = {'ban': ban, 'ten': ten, 'thay': now}
            elif e['ban'] == ban:
                e.update(thay=now, ten=ten)
            if e['ban'] == ban:
                cua.append(ma)
            else:
                khac.append({'id': ma, 'ten': e['ten'], 'ban': e['ban']})
    return {'cua_ban': cua, 'ban_khac': khac}


def cs_tick(now=None):
    now = time.time() if now is None else now
    nv = os.path.join(KHO, 'Nhan-vien')
    try:
        cac_ban = sorted(d for d in os.listdir(nv) if os.path.isdir(os.path.join(nv, d)))
    except OSError:
        return
    for ban in cac_ban:
        hop = os.path.join(nv, ban, hop_thu.TEN)
        try:
            ten = sorted(f for f in os.listdir(os.path.join(hop, 'drive-chung')) if f.endswith('.json') and _CS_MA.match(f[:-5]))
        except OSError:
            continue
        for f in ten[-5:]:
            ma = f[:-5]
            if ma in CS['phieu'] or os.path.exists(os.path.join(hop, 'drive-chung-tra', f)):
                continue
            try:
                if os.path.getsize(os.path.join(hop, 'drive-chung', f)) > 600000:
                    raise ValueError
                with open(os.path.join(hop, 'drive-chung', f), encoding='utf-8-sig') as fh:
                    j = json.load(fh)
                ds = j.get('ds') if isinstance(j, dict) and isinstance(j.get('ds'), list) else []
            except (OSError, ValueError):
                ds = []
            tra = dict(cs_chia(ban, ds, now), v=1, ma=ma, luc=int(now))
            try:
                d = os.path.join(hop, 'drive-chung-tra')
                os.makedirs(d, exist_ok=True)
                with open(os.path.join(d, f + '.tam'), 'w', encoding='utf-8') as fh:
                    json.dump(tra, fh, ensure_ascii=False)
                os.replace(os.path.join(d, f + '.tam'), os.path.join(d, f))
            except OSError:
                logerr()
            with cs_lock:
                CS['phieu'][ma] = now
                cs_luu()
            mc.dong_bo.st_day(ban, (hop_thu.TEN,))


def cs_loop():
    while True:
        try:
            cs_tick()
        except Exception:
            logerr()
        time.sleep(5)
