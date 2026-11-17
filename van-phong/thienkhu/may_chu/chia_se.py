# -*- coding: utf-8 -*-
"""Mục Google Drive nhiều bàn cùng được chia sẻ: chia cho đúng một bàn kéo về, để máy chủ không giữ hai bản.

Người nghỉ việc share cho cả B và C; cả hai nối Google Drive trên Bàn Việc thì cả hai cùng thấy mục đó trong Được chia sẻ với tôi.
Bàn Việc gửi danh sách mã Drive của các mục đó vào _hop-thu\\drive-chung; ở đây trả lời trong _hop-thu\\drive-chung-tra: mục nào bàn đó giữ
(cua_ban), mục nào bàn khác đã giữ (ban_khac). Mã nào bàn nào báo trước thì bàn đó giữ; bàn giữ mà bảy ngày không báo lại mục đó
(đã ngắt Drive, máy hỏng, người nghỉ) thì giao cho bàn báo kế tiếp. Phiếu là dữ liệu: chỉ đọc mã và tên, không làm gì khác.

Xem chung: mọi bàn từng báo một mục (tức là đã được chia sẻ mục đó trên Drive) được xem toàn bộ bản trên máy chủ, kể cả khi tài khoản Drive
của người chia sẻ đã đóng. Mỗi bàn nhận một danh mục (_hop-thu\\thu-muc-chung): tên, thư mục, cỡ, ngày của từng file; bấm Lấy về thì
gửi phiếu xin (_hop-thu\\xin-chung), máy chủ chép file vào Tai-lieu-nhan của bàn đó (không đè). Chỉ bàn được chia sẻ mới lấy được; đường dẫn
trong phiếu phải nằm trong bản của đúng mục đó.
Hợp đồng: docs/GIAO-THUC.md mục 17.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (phần khác của máy chủ gọi theo tên phần: mc.dong_bo.st_day)
from thienkhu import lay_lai  # noqa: E402  (ghi_moi, doc: tạo file mới trong hộp thư, đọc phiếu)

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
            xem = dict(e.get('xem') or {}) if e else {}
            if not e or (e['ban'] != ban and now - e['thay'] > CS_GIU):
                e = CS['muc'][ma] = {'ban': ban, 'ten': ten, 'thay': now, 'muc': bool(x.get('muc'))}
            elif e['ban'] == ban:
                e.update(thay=now, ten=ten)
            xem[ban] = now                    # bàn này được chia sẻ mục này trên Drive: được xem bản trên máy chủ, mãi về sau
            e['xem'] = xem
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
    lan = 0
    while True:
        try:
            cs_tick()
            cs_tick_lay()
            if lan % 12 == 0:
                cs_dang()
        except Exception:
            logerr()
        lan += 1
        time.sleep(5)


# ---------- xem chung: danh mục file của các mục được chia sẻ, và lấy một file về Tai-lieu-nhan ----------
CS_DANG = {}                # bàn -> (mã băm danh mục đã gửi, lúc gửi)
CS_TOI_DA = 10000


def _ten(ten):
    t = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', ten).strip(' .')       # như Bàn Việc đặt tên thư mục (tram/drive_ban._ten)
    return t[:120] or 'khong-ten'


def cs_goc(e):
    """Bản trên máy chủ của một mục: (thư mục gốc, [đường dẫn tương đối của các file]) hay (None, [])."""
    d = os.path.join(KHO, 'Nhan-vien', e['ban'], 'Google-Drive', 'Duoc-chia-se')
    if e.get('muc'):
        g = os.path.join(d, _ten(e['ten']))
        ds = []
        for goc, _c, fs in os.walk(g):
            for f in fs:
                if not f.startswith(('~$', '.')) and not f.endswith(('.tmp', '.tam')):
                    ds.append(os.path.relpath(os.path.join(goc, f), g).replace(os.sep, '/'))
                    if len(ds) >= CS_TOI_DA:
                        return g, ds
        return (g, sorted(ds)) if os.path.isdir(g) else (None, [])
    try:
        ten = os.listdir(d)
    except OSError:
        return None, []
    goc_ten = os.path.splitext(e['ten'])[0].lower()
    hop = [f for f in ten if f == e['ten'] or f.lower() in (e['ten'].lower() + '.docx', e['ten'].lower() + '.xlsx', e['ten'].lower() + '.pptx')
           or (os.path.splitext(f)[0].lower() == goc_ten and os.path.isfile(os.path.join(d, f)))]
    return (d, hop[:1]) if hop else (None, [])


def cs_danh_muc(ban):
    """Danh mục các mục bàn này được xem: [{id, ten, ban, ds: [{duong, kb, luc}]}]."""
    with cs_lock:
        cac = [(k, dict(e)) for k, e in CS['muc'].items() if ban in (e.get('xem') or {})]
    ra, tong = [], 0
    for k, e in sorted(cac, key=lambda x: x[1]['ten'].lower()):
        g, ds = cs_goc(e)
        tep = []
        for r in ds[:max(0, CS_TOI_DA - tong)]:
            try:
                st = os.stat(os.path.join(g, *r.split('/')))
            except OSError:
                continue
            tep.append({'duong': r, 'kb': (st.st_size + 1023) // 1024, 'luc': int(st.st_mtime)})
        tong += len(tep)
        ra.append({'id': k, 'ten': e['ten'], 'ban': e['ban'], 'ds': tep})
    return ra


def cs_dang(now=None):
    """Gửi mỗi bàn danh mục mới khi danh mục đổi (xem lại mỗi phút). Chỉ tạo file mới; Bàn Việc dùng bản mới nhất và dọn bản cũ."""
    now = time.time() if now is None else now
    with cs_lock:
        cac_ban = sorted({b for e in CS['muc'].values() for b in (e.get('xem') or {})})
    for ban in cac_ban:
        if not os.path.isdir(os.path.join(KHO, 'Nhan-vien', ban)):
            continue
        dm = cs_danh_muc(ban)
        bam = hashlib.sha256(json.dumps(dm, sort_keys=True).encode('utf-8')).hexdigest()
        cu = CS_DANG.get(ban)
        if cu and cu[0] == bam:
            continue
        ma = '%s-%s' % (time.strftime('%Y%m%d-%H%M%S', time.localtime(now)), bam[:4])
        try:
            lay_lai.ghi_moi(os.path.join(KHO, 'Nhan-vien', ban, hop_thu.TEN, 'thu-muc-chung'), ma + '.json', {'v': 1, 'ma': ma, 'luc': int(now), 'muc': dm})
        except FileExistsError:
            pass
        except OSError:
            logerr()
            continue
        CS_DANG[ban] = (bam, now)
        mc.dong_bo.st_day(ban, (hop_thu.TEN,))


def cs_lay(ban, j, now):
    """Một phiếu xin lấy một file của mục chia sẻ. Trả về câu trả lời."""
    ma, duong = str((j or {}).get('id', '')), str((j or {}).get('duong', ''))
    with cs_lock:
        e = dict(CS['muc'].get(ma) or {})
    if not e or ban not in (e.get('xem') or {}):
        return {'tt': 'khong-duoc', 'loi': 'Bàn này không được chia sẻ mục đó.'}
    g, ds = cs_goc(e)
    if not g or duong not in ds:
        return {'tt': 'khong-duoc', 'loi': 'Không còn file này trên máy chủ.'}
    nguon = os.path.normpath(os.path.join(g, *duong.split('/')))
    if not os.path.normcase(nguon).startswith(os.path.join(os.path.normcase(os.path.normpath(g)), '')) or not os.path.isfile(nguon):
        return {'tt': 'khong-duoc', 'loi': 'Không còn file này trên máy chủ.'}
    try:
        f = tai_lieu.giao(KHO, ban, {'duong': os.path.relpath(nguon, KHO), 'ten': os.path.basename(nguon)})
    except OSError:
        logerr()
        return {'tt': 'khong-duoc', 'loi': 'Máy chủ không chép được file này.'}
    emit('doc', '%s lấy “%s” từ mục chia sẻ “%s”' % (ban, os.path.basename(nguon), e['ten']), owner=ban)
    return {'tt': 'da-giao', 'file': f}


def cs_tick_lay(now=None):
    now = time.time() if now is None else now
    nv = os.path.join(KHO, 'Nhan-vien')
    try:
        cac_ban = sorted(d for d in os.listdir(nv) if os.path.isdir(os.path.join(nv, d)))
    except OSError:
        return
    for ban in cac_ban:
        hop = os.path.join(nv, ban, hop_thu.TEN)
        try:
            ten = sorted(f for f in os.listdir(os.path.join(hop, 'xin-chung')) if f.endswith('.json') and _CS_MA.match(f[:-5]))
        except OSError:
            continue
        for f in ten[-20:]:
            ma = f[:-5]
            if ma in CS['phieu'] or os.path.exists(os.path.join(hop, 'xin-chung-tra', f)):
                continue
            tra = dict(cs_lay(ban, lay_lai.doc(os.path.join(hop, 'xin-chung', f), 4000), now), v=1, ma=ma, luc=int(now))
            try:
                lay_lai.ghi_moi(os.path.join(hop, 'xin-chung-tra'), f, tra)
            except OSError:
                logerr()
            with cs_lock:
                CS['phieu'][ma] = now
                cs_luu()
            mc.dong_bo.st_day(ban)
