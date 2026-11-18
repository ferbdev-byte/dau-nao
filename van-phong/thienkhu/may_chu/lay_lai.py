# -*- coding: utf-8 -*-
"""Lấy lại file xoá nhầm: báo đúng bàn đã xoá, chép lại bản cũ khi bàn đó xin, báo động khi một bàn xoá hàng loạt.

Quy tắc thuần nằm trong thienkhu/lay_lai.py; ở đây nối nó với lần quét kho (quet.diff gọi ll_xoa), hộp thư của từng bàn và mục cần để ý.
Phiếu xin của bàn là dữ liệu: máy chủ chỉ làm theo sổ của chính nó, tức là chỉ chép lại được file máy chủ đã ghi là bàn đó mất,
về đúng thư mục của bàn đó, và không đè file nào.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (phần khác của máy chủ gọi theo tên phần: mc.dong_bo.st_day)
from thienkhu import lay_lai  # noqa: E402

LL_FILE = os.path.join(LOG_DIR, 'lay-lai.json')
# tb: mã phiếu báo -> {ban, luc, ds: [[đường dẫn trong thư mục bàn, bản cũ tính từ thư mục bàn, cỡ]], lay: {đường dẫn: file đã ghi lại}}
# phieu: mã phiếu xin đã trả lời -> lúc. canh: bàn -> {tu, den, so}: đợt xoá hàng loạt gần nhất của bàn đó
LL = {'tb': {}, 'phieu': {}, 'canh': {}}
LL_DEM = {}        # bàn -> lúc mất của từng file trong mười phút qua (chỉ trong bộ nhớ)
LL_CON = {}        # bàn -> (lúc đếm, số file của đợt hàng loạt chưa có lại): đếm lại mỗi phút, không đếm mỗi lần vẽ trang
ll_lock = threading.Lock()


def _xuoi(p):
    return p.replace(os.sep, '/')


def ll_nap():
    try:
        with open(LL_FILE, encoding='utf-8') as f:
            j = json.load(f)
    except (OSError, ValueError):
        return
    if isinstance(j, dict):
        with ll_lock:
            for k in LL:
                if isinstance(j.get(k), dict):
                    LL[k] = j[k]


def ll_luu():
    """Ghi sổ ra đĩa, bỏ phần đã quá hạn. Gọi khi đang giữ ll_lock."""
    now = time.time()
    for k in [k for k, v in LL['tb'].items() if now - v.get('luc', 0) > lay_lai.GIU + 86400]:
        del LL['tb'][k]
    for k in [k for k, v in LL['phieu'].items() if now - v > 7 * 86400]:
        del LL['phieu'][k]
    for k in [k for k, v in LL['canh'].items() if now - v.get('den', 0) > 86400]:
        del LL['canh'][k]
    try:
        os.makedirs(os.path.dirname(LL_FILE), exist_ok=True)
        with open(LL_FILE + '.tam', 'w', encoding='utf-8') as f:
            json.dump(LL, f, ensure_ascii=False)
        os.replace(LL_FILE + '.tam', LL_FILE)
    except OSError:
        logerr()


def _con_lai(cur, ban):
    """File của một bàn còn trong kho: {(tên thường, cỡ)} và cỡ -> [giờ sửa]. Để nhận ra file chỉ dời chỗ hay đổi tên, không bị xoá."""
    dau = os.path.join('nhan-vien', ban.lower(), '')
    ten, gio = set(), {}
    for rel, (mt, co) in cur.items():
        if rel.lower().startswith(dau):
            ten.add((os.path.basename(rel).lower(), co))
            gio.setdefault(co, []).append(mt)
    return ten, gio


def ll_xoa(dels, cur, now=None):
    """Lần quét kho vừa thấy file mất. dels: [(đường dẫn trong kho, (giờ sửa, cỡ) ở lần quét trước)]; cur: kho lúc này.
    File của một bàn mà máy chủ còn giữ đúng bản của lần xoá đó thì vào một phiếu báo cho bàn. File chỉ dời chỗ hay đổi tên trong thư mục bàn
    (còn file cùng tên cùng cỡ, hay cùng cỡ cùng giờ sửa) thì không phải bị xoá. File máy chủ tự dời không có bản cũ nên không vào phiếu."""
    now = time.time() if now is None else now
    theo = {}
    for rel, (mt, co) in dels:
        p = rel.split(os.sep)
        if len(p) >= 4 and p[0].lower() == 'nhan-vien' and p[2] == 'Ngoai-thu-muc':
            continue                # bản Bàn Việc tự chép từ ngoài thư mục làm việc rồi tự bỏ (trùng, nhạy cảm, người dùng bấm Không lấy): gốc vẫn ở chỗ cũ
        if len(p) >= 3 and p[0].lower() == 'nhan-vien':
            theo.setdefault(p[1], []).append((os.path.join(*p[2:]), mt, co))
    for ban, ds in theo.items():
        thu_muc = os.path.join(KHO, 'Nhan-vien', ban)
        ten, gio = _con_lai(cur, ban)
        mat, goc, nho = [], {}, {}       # gốc và mục lục bản cũ của từng thư mục: xoá cả nghìn file thì mỗi thư mục chỉ đọc một lần
        for r, mt, co in ds:
            if (os.path.basename(r).lower(), co) in ten or any(abs(m - mt) <= 2 for m in gio.get(co, ())):
                continue
            d = os.path.dirname(r)
            if d not in goc:
                goc[d] = lay_lai.goc_ban(thu_muc, r)[0]
            g = goc[d]
            rg = os.path.relpath(os.path.join(thu_muc, r), g) if g else None
            b = lay_lai.tim_ban(g, rg, mt, co, now, nho=nho) if g else None
            if b:
                mat.append((r, os.path.relpath(b[1], thu_muc), b[3], lay_lai.cac_ban_ke(lay_lai.cac_ban(g, rg, nho))))
        if mat:
            ll_bao(ban, mat, now)


def ll_bao(ban, mat, now):
    """Ghi phiếu báo xoá vào hộp thư của bàn, vào sổ, và đếm cho báo động xoá hàng loạt."""
    ma = lay_lai.ma_moi(now)
    try:
        lay_lai.ghi_moi(os.path.join(KHO, 'Nhan-vien', ban, hop_thu.TEN, lay_lai.DA_XOA), ma + '.json', lay_lai.phieu_bao(ma, [(m[0], m[2], m[3]) for m in mat], now))
    except OSError:
        logerr()
        return
    with ll_lock:
        LL['tb'][ma] = {'ban': ban, 'luc': now, 'ds': [list(m[:3]) for m in mat], 'lay': {}}
        dem = LL_DEM[ban] = [t for t in LL_DEM.get(ban, []) if now - t <= lay_lai.CUA_SO] + [now] * len(mat)
        c, moi = LL['canh'].get(ban), False
        if c and now - c['den'] <= lay_lai.CUA_SO:      # đợt đang xoá tiếp: dồn vào cùng một báo động
            c['den'], c['so'] = now, c['so'] + len(mat)
        elif len(dem) >= lay_lai.NHIEU:
            c = LL['canh'][ban] = {'tu': min(dem), 'den': now, 'so': len(dem)}
            moi = True
        LL_CON.pop(ban, None)
        ll_luu()
    if moi:
        emit('xoa_nhieu', '%s vừa xoá %d file trong mười phút. Máy chủ còn giữ bản cũ; bàn đó lấy lại được cả loạt trong Bàn Việc' % (ban, c['so']), owner=ban)
    mc.dong_bo.st_day(ban, (hop_thu.TEN,))


def ll_lam(ban, j, now):
    """Làm một phiếu xin lấy lại. Trả về (câu trả lời, các thư mục con vừa có file mới để bảo Syncthing đưa đi ngay).
    Mỗi dòng phiếu: {"bao": mã phiếu báo, "duong": file} lấy một file; {"bao": mã} lấy cả phiếu, trừ file đã có lại ở chỗ cũ."""
    ds = j.get('ds') if isinstance(j, dict) else None
    if not isinstance(ds, list) or not ds:
        return {'tt': 'khong-duoc', 'so': 0, 'loi': 'Phiếu xin lấy lại không đọc được.', 'ds': [], 'loi_ds': []}, set()
    thu_muc = os.path.join(KHO, 'Nhan-vien', ban)
    xong, hong, con, viec, thay = [], [], set(), [], set()
    with ll_lock:
        for x in ds[:3000]:
            if not isinstance(x, dict):
                continue
            ma, duong = str(x.get('bao', ''))[:40], x.get('duong')
            tb = LL['tb'].get(ma)
            if not tb or tb.get('ban') != ban:
                hong.append({'bao': ma, 'duong': str(duong or '')[:300], 'loi': 'Máy chủ không có phiếu báo xoá này.'})
                continue
            d = None if duong is None else str(duong).replace('/', os.sep)
            chon = x.get('ban') if d is not None and isinstance(x.get('ban'), int) and not isinstance(x.get('ban'), bool) else None
            cac = [m for m in tb['ds'] if d is None or m[0] == d]
            if not cac:
                hong.append({'bao': ma, 'duong': str(duong)[:300], 'loi': 'File này không có trong phiếu báo xoá.'})
            for m in cac:
                if (ma, m[0], chon) not in thay:
                    thay.add((ma, m[0], chon))
                    viec.append((ma, tb, m, d is None, chon))
    goc = os.path.join(os.path.normcase(os.path.normpath(thu_muc)), '')
    for ma, tb, m, ca_phieu, chon in viec:
        r = m[0]
        khoa = r if chon is None else '%s@%d' % (r, chon)   # mỗi bản lấy lại một lần
        dich = os.path.normpath(os.path.join(thu_muc, r))
        if not os.path.normcase(dich).startswith(goc):      # sổ của chính máy chủ, nhưng vẫn giữ chốt: không ghi ra ngoài thư mục bàn
            continue
        if khoa in tb['lay']:
            xong.append(dict({'bao': ma, 'duong': _xuoi(r), 'file': _xuoi(tb['lay'][khoa])}, **({} if chon is None else {'ban': chon})))
            continue
        if ca_phieu and os.path.exists(dich):            # lấy cả phiếu: file đã có lại ở chỗ cũ thì không chép thêm một bản trùng
            continue
        if chon is not None:                              # người dùng chọn một bản cũ hơn bản lúc xoá
            g, rg = lay_lai.goc_ban(thu_muc, r)
            b = next((b for b in (lay_lai.cac_ban(g, rg) if g else []) if int(b[0]) == chon), None)
            if not b:
                hong.append({'bao': ma, 'duong': _xuoi(r), 'ban': chon, 'loi': 'Bản này không còn trên máy chủ (Syncthing đã tỉa bớt). Chọn bản khác.'})
                continue
            ban_p = b[1]
        else:
            ban_p = os.path.join(thu_muc, m[1])
            if not os.path.isfile(ban_p):                 # bản của đúng lần xoá đã bị Syncthing tỉa: lấy bản cất ngay trước đó
                g, rg = lay_lai.goc_ban(thu_muc, r)
                b = lay_lai.ban_truoc(g, rg, tb['luc']) if g else None
                ban_p = b[1] if b else None
        if not ban_p:
            hong.append({'bao': ma, 'duong': _xuoi(r), 'loi': 'Máy chủ không còn giữ bản cũ của file này.'})
            continue
        try:
            p = lay_lai.chep_lai(ban_p, dich)
        except OSError:
            logerr()
            hong.append({'bao': ma, 'duong': _xuoi(r), 'loi': 'Máy chủ không chép lại được file này.'})
            continue
        moi = os.path.relpath(p, thu_muc)
        with ll_lock:
            tb['lay'][khoa] = moi
        xong.append(dict({'bao': ma, 'duong': _xuoi(r), 'file': _xuoi(moi)}, **({} if chon is None else {'ban': chon})))
        con.add(_xuoi(os.path.dirname(moi)))
    tt = ('da-lay' if not hong else 'mot-phan') if xong else ('khong-duoc' if hong else 'da-lay')
    return {'tt': tt, 'so': len(xong), 'ds': xong[:lay_lai.TOI_DA], 'loi_ds': hong[:200], 'loi': hong[0]['loi'] if hong else ''}, con


def _chan_xoa(ban):
    """Bàn này đã bật chặn xoá chưa (Bàn Việc 42 trở lên báo trong may-nay.json): chưa thì máy chủ không xoá gì trong thư mục bàn đó."""
    try:
        with open(os.path.join(KHO, 'Nhan-vien', ban, hop_thu.TEN, 'may-nay.json'), encoding='utf-8') as f:
            return json.load(f).get('chan_xoa') is True
    except (OSError, ValueError, AttributeError):
        return False


def ll_rut(ban, j, now):
    """Rút lại file gửi nhầm: bỏ bản trên máy chủ, mọi bản cũ máy chủ giữ, và dòng trong sổ tìm kiếm. Chỉ file trong Gui-len của chính bàn đó.
    Bàn chưa bật chặn xoá thì không làm (xoá trên máy chủ sẽ lan xuống máy nhân viên). File trên máy nhân viên Bàn Việc tự cất, không xoá."""
    ds = j.get('ds') if isinstance(j, dict) else None
    if not isinstance(ds, list) or not ds:
        return {'tt': 'khong-duoc', 'ds': [], 'loi': 'Phiếu rút lại không đọc được.'}
    if not _chan_xoa(ban):
        return {'tt': 'khong-duoc', 'ds': [], 'loi': 'Bàn Việc trên máy này chưa bật chặn xoá nên máy chủ chưa rút lại được. Cập nhật Bàn Việc rồi thử lại.'}
    thu_muc = os.path.join(KHO, 'Nhan-vien', ban)
    goc = os.path.join(os.path.normcase(os.path.normpath(os.path.join(thu_muc, 'Gui-len'))), '')
    xong, hong = [], []
    for x in ds[:200]:
        r = str(x or '').replace('/', os.sep).strip(os.sep)
        p = os.path.normpath(os.path.join(thu_muc, 'Gui-len', r))
        if not r or not os.path.normcase(p).startswith(goc):
            hong.append({'duong': str(x)[:300], 'loi': 'Chỉ rút lại được file trong Gui-len của chính bàn này.'})
            continue
        rel = os.path.relpath(p, thu_muc)
        try:
            if os.path.isfile(p):
                os.remove(p)                      # bản trên máy chủ; máy nhân viên đã chặn xoá nên bản của họ còn nguyên
        except OSError:
            logerr()
            hong.append({'duong': _xuoi(r), 'loi': 'Máy chủ chưa bỏ được bản này, thử lại sau.'})
            continue
        n = lay_lai.xoa_moi_ban(thu_muc, rel)
        try:
            if os.path.isfile(mc.tai_lieu.TL_DB):
                tai_lieu.bo_khoi_so(mc.tai_lieu.TL_DB, os.path.join('Nhan-vien', ban, rel))
        except Exception:
            logerr()
        with ll_lock:
            for tb in LL['tb'].values():
                if tb.get('ban') == ban:
                    tb['ds'] = [m for m in tb['ds'] if m[0] != rel]
        xong.append({'duong': _xuoi(r), 'ban_cu': n})
    with ll_lock:
        ll_luu()
    if xong:
        emit('lay_lai', '%s rút lại %d file gửi nhầm; máy chủ đã bỏ cả bản cũ' % (ban, len(xong)), owner=ban)
    return {'tt': 'da-rut' if not hong else ('mot-phan' if xong else 'khong-duoc'), 'ds': xong, 'loi_ds': hong[:50], 'loi': hong[0]['loi'] if hong else ''}


def ll_tick(now=None):
    """Trả lời phiếu xin lấy lại của mọi bàn. Mỗi phiếu làm đúng một lần (sổ phieu), kể cả khi bàn đã dọn câu trả lời."""
    now = time.time() if now is None else now
    nv = os.path.join(KHO, 'Nhan-vien')
    try:
        cac_ban = sorted(d for d in os.listdir(nv) if os.path.isdir(os.path.join(nv, d)))
    except OSError:
        return
    for ban in cac_ban:
        hop = os.path.join(nv, ban, hop_thu.TEN)
        try:
            rut = sorted(f for f in os.listdir(os.path.join(hop, lay_lai.RUT)) if f.endswith('.json') and lay_lai.la_ma(f[:-5]))
        except OSError:
            rut = []
        for f in rut[:20]:
            ma, luc = f[:-5], lay_lai.luc_ma(f[:-5])
            with ll_lock:
                da = ('rut:' + ma) in LL['phieu']
            if da or luc is None or now - luc > lay_lai.GIU_PHIEU or os.path.exists(os.path.join(hop, lay_lai.RUT_TRA, f)):
                continue
            tra = ll_rut(ban, lay_lai.doc(os.path.join(hop, lay_lai.RUT, f), 200000), now)
            try:
                lay_lai.ghi_moi(os.path.join(hop, lay_lai.RUT_TRA), f, dict(tra, v=1, ma=ma, luc=int(now)))
            except OSError:
                logerr()
            with ll_lock:
                LL['phieu']['rut:' + ma] = now
                ll_luu()
            mc.dong_bo.st_day(ban, (hop_thu.TEN,))
        try:
            ten = sorted(f for f in os.listdir(os.path.join(hop, lay_lai.XIN)) if f.endswith('.json') and lay_lai.la_ma(f[:-5]))
        except OSError:
            continue
        for f in ten[:20]:
            ma, luc = f[:-5], lay_lai.luc_ma(f[:-5])
            with ll_lock:
                da = ma in LL['phieu']
            if da or luc is None or now - luc > lay_lai.GIU_PHIEU or os.path.exists(os.path.join(hop, lay_lai.TRA, f)):
                continue
            tra, con = ll_lam(ban, lay_lai.doc(os.path.join(hop, lay_lai.XIN, f), 200000), now)
            try:
                lay_lai.ghi_moi(os.path.join(hop, lay_lai.TRA), f, dict(tra, v=1, ma=ma, luc=int(now)))
            except OSError:
                logerr()
            with ll_lock:
                LL['phieu'][ma] = now
                LL_CON.pop(ban, None)
                ll_luu()
            if tra['so']:
                ten_file = tra['ds'][0]['duong'].split('/')[-1] if tra['ds'] else ''
                emit('lay_lai', '%s lấy lại %s' % (ban, '“%s”' % ten_file if tra['so'] == 1 else '%d file đã xoá' % tra['so']), owner=ban)
            mc.dong_bo.st_day(ban, (hop_thu.TEN,) + tuple(sorted(c for c in con if c)))


def ll_loop():
    while True:
        try:
            ll_tick()
        except Exception:
            logerr()
        time.sleep(2)      # người bấm Lấy lại đang chờ: xem hộp thư dày


def ll_can_de_y(now=None):
    """Bàn vừa xoá hàng loạt: một điều cần để ý mức cao trong một ngày, tới khi mọi file của đợt đó có lại."""
    now = time.time() if now is None else now
    ra = []
    with ll_lock:
        canh = sorted((b, dict(c)) for b, c in LL['canh'].items() if now - c['den'] <= 86400)
    for ban, c in canh:
        dem = LL_CON.get(ban)
        if not dem or now - dem[0] > 60:
            with ll_lock:
                cac = [(m[0], any(k == m[0] or k.startswith(m[0] + '@') for k in t['lay'])) for t in LL['tb'].values() if t['ban'] == ban and c['tu'] - 1 <= t['luc'] <= c['den'] + 1 for m in t['ds']]
            thu_muc = os.path.join(KHO, 'Nhan-vien', ban)
            dem = LL_CON[ban] = (now, sum(1 for r, da in cac if not da and not os.path.exists(os.path.join(thu_muc, r))))
        if dem[1] <= 0:
            continue
        ra.append({'muc': 'cao', 'ma': 'xoa-nhieu-%s-%d' % (ban, c['tu']),
                   'text': '%s xoá %d file trong vòng mười phút, lúc %s. Còn %d file chưa có lại.' % (ban, c['so'], time.strftime('%H:%M ngày %d/%m', time.localtime(c['tu'])), dem[1]),
                   'goi_y': 'Hỏi %s có cố ý xoá không. Xoá nhầm thì người đó mở Bàn Việc, trang Giấy tờ, mục File đã xoá, bấm Lấy lại cả loạt. '
                            'Máy chủ giữ bản cũ 90 ngày.' % ban, 'ai': ''})
    return ra
