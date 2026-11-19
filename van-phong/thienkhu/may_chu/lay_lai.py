# -*- coding: utf-8 -*-
"""Lấy lại file xoá nhầm: báo đúng bàn đã xoá, chép lại bản cũ khi bàn đó xin, báo động khi một bàn xoá hàng loạt.

Quy tắc thuần nằm trong thienkhu/lay_lai.py; ở đây nối nó với lần quét kho (quet.diff gọi ll_xoa), hộp thư của từng bàn và mục cần để ý.
Phiếu xin của bàn là dữ liệu: máy chủ chỉ làm theo sổ của chính nó, tức là chỉ chép lại được file máy chủ đã ghi là bàn đó mất,
về đúng thư mục của bàn đó, và không đè file nào.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (phần khác của máy chủ gọi theo tên phần: mc.dong_bo.st_day)
from thienkhu import lay_lai  # noqa: E402
from thienkhu import giao_dich  # noqa: E402  (bản 59: gửi lên và rút lại theo mã giao dịch)

LL_FILE = os.path.join(LOG_DIR, 'lay-lai.json')
# tb: mã phiếu báo -> {ban, luc, ds: [[đường dẫn trong thư mục bàn, bản cũ tính từ thư mục bàn, cỡ]], lay: {đường dẫn: file đã ghi lại}}
# phieu: mã phiếu xin đã trả lời -> lúc. canh: bàn -> {tu, den, so}: đợt xoá hàng loạt gần nhất của bàn đó
LL = {'tb': {}, 'phieu': {}, 'canh': {}}
LL_DEM = {}        # bàn -> lúc mất của từng file trong mười phút qua (chỉ trong bộ nhớ)
LL_CON = {}        # bàn -> (lúc đếm, số file của đợt hàng loạt chưa có lại): đếm lại mỗi phút, không đếm mỗi lần vẽ trang
ll_lock = threading.Lock()

# Bản 59: sổ giao dịch gửi lên và lệnh rút lại (thienkhu/giao_dich.py).
# gd: '<bàn>/<mã giao dịch>' -> {ban, ma, duong (trong Gui-len, viết xuôi), sha256, size (-1: chưa biết), luc (giờ máy bàn lúc gửi), thay (máy chủ thấy
#     phiếu lúc), bn ('' | 'nhan' | 'khac': biên nhận đã ghi), nhan (lúc máy chủ thấy đúng file), rut (khoá lệnh rút lại đã nhận giao dịch này)}
# rut: '<bàn>/<mã giao dịch>' (phiếu bàn 59) hay '<bàn>/v1/<đường dẫn>' (Bàn Việc cũ) -> {ban, v, ma (phiếu rút mới nhất), duong, gd, sha256 (nội
#     dung phải tìm thấy mới được báo xong), luc (giờ máy bàn lúc xin, 0 với bàn cũ), thay, bam [sha256 của chuỗi], sha1 [sha1 đã gặp], dau (lúc máy chủ
#     thấy bản đầu của chuỗi, 0), tt cho|xong, xong (lúc), co (đã cách ly đúng nội dung sha256), so {gui, ban_cu, luu}, ket [đường dẫn trong kho chưa dời được]}
GD_FILE = os.path.join(LOG_DIR, 'giao-dich.json')
GD = {'gd': {}, 'rut': {}}
GD_XEM = {}        # bàn -> tên phiếu gửi đã đọc (bộ nhớ)
GD_BAM = {}        # đường dẫn đủ -> ((giờ sửa, cỡ), (sha256, sha1)): file không đổi thì không băm lại (bộ nhớ)
GD_LUC = {'phieu': 0, 'nhan': 0, 'canh': 0, 'don': 0}
GD_GIU = 35 * 86400        # giao dịch nhớ ba mươi lăm ngày (Bàn Việc cho rút lại file gửi trong ba mươi ngày)
GD_KHAC = 600              # chừng này giây sau phiếu gửi mà chỗ đó vẫn là nội dung khác thì ghi biên nhận "khác"
gd_lock = threading.RLock()
# Khu cách ly: ngoài kho (C:\Kho-cach-ly), nên sổ tìm kiếm không quét, đầu não (chỉ đọc trong kho) không mở được, Syncthing không đưa đi đâu.
CACH_LY = os.path.normpath(str(conf('cach_ly', 'DAUNAO_CACH_LY', '') or os.path.normpath(KHO) + '-cach-ly'))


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
        if tai_lieu.THU_HOI and os.path.normcase(rel) in tai_lieu.THU_HOI:
            continue                # file rút lại máy chủ vừa dời vào khu cách ly (bản 59): bàn không xoá gì, không báo lấy lại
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


def _gui_len(ban, r):
    """File r (đường dẫn trong Gui-len, viết xuôi) của bàn: (đường dẫn đủ, đường dẫn trong kho như sổ tìm kiếm ghi)."""
    rel = os.path.join('Nhan-vien', ban, 'Gui-len', *r.split('/'))
    return os.path.join(KHO, rel), rel


def _co(p):
    try:
        return os.path.getsize(p)
    except OSError:
        return -1


def _bam(p):
    """(sha256, sha1, giờ sửa, cỡ) của file p, hay None khi không có hay không đọc được. File không đổi thì không băm lại."""
    try:
        if not os.path.isfile(p):
            return None
        st = os.stat(p)
        k = (st.st_mtime, st.st_size)
        c = GD_BAM.get(p)
        if not c or c[0] != k:
            if len(GD_BAM) > 20000:
                GD_BAM.clear()
            c = GD_BAM[p] = (k, giao_dich.bam_hai(p))
    except OSError:
        return None
    return c[1] + c[0]


def _ban_cu(ban, r):
    """Bản cũ Syncthing giữ của file r trong Gui-len của bàn: [(lúc cất, đường dẫn đủ, thư mục .stversions)], mới cất nhất trước."""
    g, rg = lay_lai.goc_ban(os.path.join(KHO, 'Nhan-vien', ban), os.path.join('Gui-len', *r.split('/')))
    return [(b[0], b[1], os.path.join(g, lay_lai.BAN)) for b in lay_lai.cac_ban(g, rg)] if g else []


def gd_nap():
    try:
        with open(GD_FILE, encoding='utf-8') as f:
            j = json.load(f)
    except (OSError, ValueError):
        return
    if isinstance(j, dict):
        with gd_lock:
            for k in GD:
                if isinstance(j.get(k), dict):
                    GD[k] = j[k]
            _gd_thu_hoi(time.time())


def gd_luu(now=None):
    """Ghi sổ giao dịch ra đĩa, bỏ phần đã quá hạn. Gọi khi đang giữ gd_lock."""
    now = time.time() if now is None else now
    for k in [k for k, v in GD['rut'].items() if now - (v.get('xong') or v.get('thay', 0)) > giao_dich.GIU_CHO]:
        del GD['rut'][k]
    con = {v['ban'] + '/' + v['gd'] for v in GD['rut'].values() if v.get('gd')}
    for k in [k for k, v in GD['gd'].items() if now - v.get('thay', 0) > GD_GIU and k not in con]:
        del GD['gd'][k]
    try:
        giao_dich.ghi_json(os.path.dirname(GD_FILE), os.path.basename(GD_FILE), GD)
    except OSError:
        logerr()


def gd_phieu(now):
    """Đọc phiếu gửi mới của mọi bàn (_hop-thu\\gui-len\\<mã>.json) vào sổ giao dịch. Phiếu là dữ liệu: chỉ ghi lại, không làm gì theo nó."""
    nv = os.path.join(KHO, 'Nhan-vien')
    try:
        cac_ban = sorted(d for d in os.listdir(nv) if os.path.isdir(os.path.join(nv, d)))
    except OSError:
        return
    moi, doc = False, 0
    for ban in cac_ban:
        thu = os.path.join(nv, ban, hop_thu.TEN, giao_dich.GUI)
        try:
            ten = [f for f in os.listdir(thu) if f.endswith('.json')]
        except OSError:
            continue
        cu = GD_XEM.get(ban, set())
        xem = GD_XEM[ban] = {f for f in ten if f in cu}
        for f in sorted(ten):
            if f in xem or doc >= 500:
                continue
            xem.add(f)
            doc += 1
            j = giao_dich.doc_phieu_gui(os.path.join(thu, f))
            if not j or now - j['luc'] > GD_GIU:
                continue
            with gd_lock:
                g = GD['gd'].get(ban + '/' + j['ma'])
                if g is None:
                    GD['gd'][ban + '/' + j['ma']] = dict(j, ban=ban, thay=now, bn='', nhan=0, rut='')
                    moi = True
                elif g.get('size', -1) < 0 and g['duong'] == j['duong'] and g['sha256'] == j['sha256']:
                    g['size'] = j['size']         # lập từ phiếu rút lại trước khi phiếu gửi tới
                    moi = True
    if moi:
        with gd_lock:
            gd_luu(now)


def gd_nhan(now):
    """Biên nhận cho từng giao dịch: file tới máy chủ đủ cỡ, đúng mã băm (kể cả khi bàn đã sửa đè, bản đúng còn trong .stversions).
    Đã quá GD_KHAC giây mà chỗ đó vẫn là nội dung khác thì biên nhận "khác": máy chủ không giữ bản đã gửi. Chưa thấy gì thì chưa ký gì."""
    with gd_lock:
        cho = [(k, dict(v)) for k, v in GD['gd'].items() if not v.get('bn') and not v.get('rut')]
    viet = set()
    for k, g in cho[:500]:
        p, _rel = _gui_len(g['ban'], g['duong'])
        b = _bam(p) if g['size'] < 0 or _co(p) == g['size'] else None
        tt = 'nhan' if b and b[0] == g['sha256'] else ''
        if not tt:
            for _l, pb, _g in _ban_cu(g['ban'], g['duong']):
                bb = _bam(pb) if g['size'] < 0 or _co(pb) == g['size'] else None
                if bb and bb[0] == g['sha256']:
                    tt, b = 'nhan', bb
                    break
        if not tt and os.path.isfile(p) and now - g['thay'] > GD_KHAC:
            with gd_lock:
                moi_hon = any(v['ban'] == g['ban'] and v['duong'] == g['duong'] and v.get('luc', 0) > g.get('luc', 0) for v in GD['gd'].values())
            tt = '' if moi_hon else 'khac'
        if not tt:
            continue
        try:
            giao_dich.ghi_json(os.path.join(KHO, 'Nhan-vien', g['ban'], hop_thu.TEN, giao_dich.BIEN_NHAN), g['ma'] + '.json',
                               {'v': 1, 'ma': g['ma'], 'tt': tt, 'luc': int(now)})
        except OSError:
            logerr()
            continue
        with gd_lock:
            x = GD['gd'].get(k)
            if x:
                x.update(bn=tt, nhan=now if tt == 'nhan' else 0, sha1=b[1] if tt == 'nhan' else '')
        viet.add(g['ban'])
    if viet:
        with gd_lock:
            gd_luu(now)
        for ban in sorted(viet):
            mc.dong_bo.st_day(ban, (hop_thu.TEN,))


def _bat(R, b, now):
    """Nội dung b (sha256, sha1, giờ sửa, cỡ) đang nằm ở chỗ của lần rút R có phải thu hồi không: nội dung của chuỗi, hay (bàn 59) bản bàn sửa
    sau lúc xin rút, trong lúc chờ và một ngày sau khi xong. Bàn gửi lại đúng chỗ đó sau lúc xin rút mà phiếu gửi mới nhận nội dung này thì để yên."""
    if b[0] not in R['bam'] and not (R['v'] == 2 and b[2] >= R['luc'] - 2 and (R['tt'] == 'cho' or now - R['xong'] < 86400)):
        return False
    return not any(g['ban'] == R['ban'] and g['duong'] == R['duong'] and g['sha256'] == b[0] and g.get('luc', 0) > R['luc'] and not g.get('rut')
                   for g in GD['gd'].values())


def _doi(R, loai, p, rel, now, sha):
    """Dời một bản vào khu cách ly của lần rút R (ngăn loai, giữ đường dẫn rel), ghi vào sổ của khu cách ly. Trả về True khi đã dời."""
    try:
        d = giao_dich.cach_ly(CACH_LY, R['ban'], R['thu'], loai, p, rel)
    except OSError:
        logerr()
        return False
    GD_BAM.pop(p, None)
    try:
        giao_dich.ghi_so_cach_ly(CACH_LY, R['ban'], R['thu'], {'ban': R['ban'], 'duong': R['duong'], 'gd': R['gd'], 'sha256': R['sha256'], 'v': R['v']},
                                 [{'loai': loai, 'tu': p, 'toi': d, 'sha256': sha, 'phieu': R['ma'], 'luc': int(now)}])
    except OSError:
        logerr()
    return True


def _them_sha1(R, s):
    if s and s not in R['sha1']:
        R['sha1'].append(s)


def _lam(R, now):
    """Thu hồi những gì máy chủ đang có của lần rút R: file ở chỗ đó trong Gui-len, bản cũ trong .stversions, bản chép trong Luu-tru, dòng trong
    sổ tìm kiếm. Gọi khi đang giữ gd_lock. Trả về số bản vừa dời. Bản không dời được (đang mở) ghi vào ket, lượt sau thử lại."""
    ban, so, ket, n = R['ban'], R['so'], [], 0
    p, rel = _gui_len(ban, R['duong'])
    db = mc.tai_lieu.TL_DB
    co_db = os.path.isfile(db)
    het = R['xong'] or now

    def dem(loai, sha, b2):
        so[loai] += 1
        _them_sha1(R, b2)
        if sha == R['sha256'] or loai == 'gui' and R['v'] == 2 and b[2] >= R['luc'] + 1:     # đúng nội dung xin rút, hay bản bàn sửa sau lúc xin
            R['co'] = True
    b = _bam(p)
    if b and _bat(R, b, now):
        _them_sha1(R, b[1])
        if co_db and R['lan'] < 3:               # bản Luu-tru chép trước bản 59: cần dòng của chính file này trong sổ, nên xét trước khi bỏ dòng
            try:
                for dich in tai_lieu.ban_chep_cu(db, rel):
                    pl = os.path.join(KHO, dich)
                    bl = _bam(pl)
                    if bl and bl[0] in R['bam']:
                        if _doi(R, 'luu-tru', pl, dich, now, bl[0]):
                            n += 1
                            dem('luu', bl[0], bl[1])
                            tai_lieu.bo_khoi_so(db, dich)
                        else:
                            ket.append(dich)
            except Exception:
                logerr()
        if _chan_xoa(ban) and _doi(R, 'gui-len', p, R['duong'], now, b[0]):
            n += 1
            dem('gui', b[0], b[1])
        else:
            ket.append(rel)
    for luc_cat, pb, bc in _ban_cu(ban, R['duong']):
        bb = _bam(pb)
        if bb and (bb[0] in R['bam'] or (R['dau'] and R['dau'] < luc_cat <= het + 1)):
            if _doi(R, 'ban-cu', pb, os.path.relpath(pb, bc), now, bb[0]):
                n += 1
                dem('ban_cu', bb[0], bb[1])
            else:
                ket.append(os.path.relpath(pb, KHO))
    if co_db and (R['lan'] < 3 or n or any(x.startswith(tai_lieu.LUU_TRU + os.sep) for x in R['ket'])):
        try:
            for dich, _b1, luc, khoa in tai_lieu.ban_chep(db, rel):
                pl = os.path.join(KHO, dich)
                bl = _bam(pl)
                if bl and (bl[0] in R['bam'] or (R['dau'] and R['dau'] - 1 <= luc <= het + 1)):
                    if _doi(R, 'luu-tru', pl, dich, now, bl[0]):
                        n += 1
                        dem('luu', bl[0], bl[1])
                        tai_lieu.bo_khoi_so(db, dich)
                        tai_lieu.bo_nguon(db, khoa)
                    else:
                        ket.append(dich)
            if not os.path.exists(p):
                tai_lieu.bo_khoi_so(db, rel)
            if n:
                tai_lieu.bo_mau_mo_coi(db, R['sha1'])
        except Exception:
            logerr()
    R['ket'], R['lan'] = ket, R['lan'] + 1
    return n


def _xong(R, now):
    """Lần rút R đã xong chưa: đã cách ly đúng nội dung bàn xin rút, không còn bản nào chưa dời, chỗ đó không còn nội dung phải thu hồi."""
    b = _bam(_gui_len(R['ban'], R['duong'])[0])
    return R['co'] and not R['ket'] and not (b and _bat(R, b, now))


def _tra_rut(R):
    if R['tt'] == 'xong':
        return {'v': 2, 'gd': R['gd'], 'tt': 'da-rut', 'loi': '',
                'ds': [{'duong': R['duong'], 'gd': R['gd'], 'gui': R['so']['gui'], 'ban_cu': R['so']['ban_cu'], 'luu': R['so']['luu']}]}
    return {'v': 2, 'gd': R['gd'], 'tt': 'cho', 'ds': [], 'loi': '',
            'cho': 'Máy chủ chưa nhận xong file này (đang đồng bộ). Lệnh thu hồi đã ghi: file tới là vào khu cách ly ngay.'}


def _bo_bao_xoa(ban, r):
    """File đã rút lại không còn nằm trong phiếu báo xoá nào của bàn: không ai được mời lấy lại nó."""
    rel = os.path.join('Gui-len', *r.split('/'))
    with ll_lock:
        for tb in LL['tb'].values():
            if tb.get('ban') == ban:
                tb['ds'] = [m for m in tb['ds'] if m[0] != rel]
        ll_luu()


def _bao_xong(R):
    phan = [('%d bản trong Gui-len' % R['so']['gui']) if R['so']['gui'] else '', ('%d bản cũ' % R['so']['ban_cu']) if R['so']['ban_cu'] else '',
            ('%d bản trong Lưu trữ' % R['so']['luu']) if R['so']['luu'] else '']
    emit('lay_lai', '%s rút lại “%s”: máy chủ đã cất %s vào khu cách ly' % (R['ban'], R['duong'].split('/')[-1], ', '.join(x for x in phan if x) or 'bản của nó'),
         owner=R['ban'])
    _bo_bao_xoa(R['ban'], R['duong'])
    try:
        con = tai_lieu.luu_cung_bam(mc.tai_lieu.TL_DB, R['sha1'][0]) if R['sha1'] and os.path.isfile(mc.tai_lieu.TL_DB) else []
    except Exception:
        con = []
    if con:
        emit('lay_lai', 'Còn %d bản giống hệt “%s” trong Lưu trữ, chép trước bản 59 và có người khác gửi cùng nội dung nên chưa rõ của lần gửi nào: '
             'máy chủ để nguyên. Người điều hành xem tay nếu cần: %s' % (len(con), R['duong'].split('/')[-1], '; '.join(con[:3])), owner=R['ban'])


def _ghi_tra(R, now):
    try:
        giao_dich.ghi_json(os.path.join(KHO, 'Nhan-vien', R['ban'], hop_thu.TEN, lay_lai.RUT_TRA), R['ma'] + '.json', dict(_tra_rut(R), ma=R['ma'], luc=int(now)))
    except OSError:
        logerr()
    mc.dong_bo.st_day(R['ban'], (hop_thu.TEN,))


def _gd_thu_hoi(now):
    """Những gì sổ tìm kiếm không được quét, Lưu trữ không được chép (tai_lieu.THU_HOI): chỗ của mọi lần rút còn canh, trừ chỗ đã có lại một file
    không phải thu hồi; và các bản chưa dời được. Gọi khi đang giữ gd_lock."""
    s = set()
    for R in GD['rut'].values():
        p, rel = _gui_len(R['ban'], R['duong'])
        b = _bam(p)
        if not b or _bat(R, b, now):
            s.add(os.path.normcase(rel))
        s.update(os.path.normcase(x) for x in R['ket'])
    tai_lieu.THU_HOI = frozenset(s)


def _rut_v2(ban, x, now):
    k = ban + '/' + x['gd']
    with gd_lock:
        R = GD['rut'].get(k)
        if R is None:
            g = GD['gd'].get(k)
            if g is None:
                g = GD['gd'][k] = {'ma': x['gd'], 'ban': ban, 'duong': x['duong'], 'sha256': x['sha256'], 'size': -1, 'luc': x['luc_gui'], 'thay': now,
                                   'bn': '', 'nhan': 0, 'rut': ''}
            elif g['duong'] != x['duong'] or g['sha256'] != x['sha256']:
                return {'v': 2, 'gd': x['gd'], 'tt': 'khong-duoc', 'ds': [], 'loi': 'Phiếu rút lại không khớp lần gửi máy chủ đã ghi. Báo người điều hành.'}
            ke = {c['gd'] for c in x['cu']} | {x['gd']}            # giao dịch bàn kể kèm, và giao dịch cũ hơn cùng chỗ (giờ máy bàn)
            chuoi = [v for v in GD['gd'].values() if v['ban'] == ban and v['duong'] == x['duong'] and not v.get('rut')
                     and (v['ma'] in ke or v.get('luc', 0) <= g.get('luc', 0) + 1)]
            R = GD['rut'][k] = {'ban': ban, 'v': 2, 'ma': x['ma'], 'duong': x['duong'], 'gd': x['gd'], 'sha256': x['sha256'], 'luc': x['luc'], 'thay': now,
                                'bam': sorted({x['sha256']} | {c['sha256'] for c in x['cu']} | {v['sha256'] for v in chuoi}),
                                'sha1': sorted({v['sha1'] for v in chuoi if v.get('sha1')}), 'dau': min([v['nhan'] for v in chuoi if v.get('nhan')] or [0]),
                                'tt': 'cho', 'xong': 0, 'co': False, 'so': {'gui': 0, 'ban_cu': 0, 'luu': 0}, 'ket': [], 'lan': 0, 'thu': x['gd']}
            for v in chuoi:
                v['rut'] = k
        else:                                    # bấm Rút lại lần nữa: trả lời vào phiếu mới
            R['ma'] = x['ma']
            R['bam'] = sorted(set(R['bam']) | {c['sha256'] for c in x['cu']})
        _gd_thu_hoi(now)                         # chỗ đó ra khỏi sổ tìm kiếm trước khi đụng tới file
        _lam(R, now)
        if R['tt'] == 'cho' and _xong(R, now):
            R['tt'], R['xong'] = 'xong', now
            _bao_xong(R)
        _gd_thu_hoi(now)
        gd_luu(now)
        return _tra_rut(R)


def _rut_v1(ban, ds, now, ma):
    """Phiếu của Bàn Việc trước bản 59: chỉ có đường dẫn. Nội dung đang nằm ở chỗ đó là bản phải thu hồi (bản cũ cùng nội dung, bản Luu-tru chép từ
    đúng chỗ đó cùng nội dung). Máy chủ chưa có file thì báo chưa rút được, không báo xong."""
    xong, hong = [], []
    for x in ds[:200]:
        r = giao_dich.duong_sach(x)
        if not r:
            hong.append({'duong': str(x)[:300], 'loi': 'Chỉ rút lại được file trong Gui-len của chính bàn này.'})
            continue
        k = ban + '/v1/' + r
        with gd_lock:
            R = GD['rut'].get(k)
            b = _bam(_gui_len(ban, r)[0])
            if b is None:
                if R and R['tt'] == 'xong':
                    xong.append({'duong': r, 'ban_cu': R['so']['ban_cu']})
                else:
                    hong.append({'duong': r, 'loi': 'Máy chủ chưa có file này (có thể đang đồng bộ dở). Đợi vài phút rồi bấm Rút lại lần nữa.'})
                continue
            if R is None or b[0] not in R['bam']:
                R = GD['rut'][k] = {'ban': ban, 'v': 1, 'ma': ma, 'duong': r, 'gd': '', 'sha256': b[0], 'luc': 0, 'thay': now,
                                    'bam': sorted(set(R['bam'] if R else []) | {b[0]}), 'sha1': [b[1]], 'dau': 0, 'tt': 'cho', 'xong': 0, 'co': False,
                                    'so': {'gui': 0, 'ban_cu': 0, 'luu': 0}, 'ket': [], 'lan': 0, 'thu': 'v1-' + ma}
            _gd_thu_hoi(now)
            _lam(R, now)
            if R['tt'] == 'cho' and _xong(R, now):
                R['tt'], R['xong'] = 'xong', now
                _bao_xong(R)
            if R['tt'] == 'xong':
                xong.append({'duong': r, 'ban_cu': R['so']['ban_cu']})
            else:
                hong.append({'duong': r, 'loi': 'Máy chủ chưa dời được file này (có thể đang mở), thử lại sau ít phút.'})
            _gd_thu_hoi(now)
            gd_luu(now)
    return {'v': 1, 'tt': 'da-rut' if not hong else ('mot-phan' if xong else 'khong-duoc'), 'ds': xong, 'loi_ds': hong[:50], 'loi': hong[0]['loi'] if hong else ''}


def ll_rut(ban, j, now, ma=''):
    """Rút lại file gửi nhầm. Bàn Việc 59: theo mã giao dịch, chỉ thu hồi bản của đúng lần gửi đó (thienkhu/giao_dich.py); bàn cũ: theo đường dẫn.
    Không xoá gì: bản thu hồi vào khu cách ly ngoài kho. Chỉ báo xong khi đã thấy và dời đúng file; file chưa tới thì trả lời "chờ" và canh tiếp.
    Bàn chưa bật chặn xoá thì không làm (dời file trên máy chủ sẽ lan xuống máy nhân viên). File trên máy nhân viên Bàn Việc tự cất, không xoá."""
    v2 = isinstance(j, dict) and j.get('v') == 2
    x = giao_dich.doc_phieu_rut(j) if v2 else None
    ds = j.get('ds') if isinstance(j, dict) else None
    if (v2 and not x) or (not v2 and (not isinstance(ds, list) or not ds)):
        return {'v': 2 if v2 else 1, 'tt': 'khong-duoc', 'ds': [], 'loi': 'Phiếu rút lại không đọc được.'}
    if not _chan_xoa(ban):
        return {'v': 2 if v2 else 1, 'tt': 'khong-duoc', 'ds': [], 'loi': 'Bàn Việc trên máy này chưa bật chặn xoá nên máy chủ chưa rút lại được. Cập nhật Bàn Việc rồi thử lại.'}
    ma = ma if lay_lai.la_ma(ma) else (x['ma'] if x and lay_lai.la_ma(x['ma']) else lay_lai.ma_moi(now))   # tên câu trả lời: chỉ mã đúng dạng
    if v2:
        return _rut_v2(ban, dict(x, ma=ma), now)
    return _rut_v1(ban, ds, now, ma)


def gd_canh(now):
    """Canh mọi lần rút còn hiệu lực: file tới muộn (đồng bộ dở) hay tới lại thì cách ly ngay; lần rút đang chờ mà nay đã đủ thì ghi lại câu trả lời
    là đã rút. Chỗ đã rút ra khỏi sổ tìm kiếm suốt thời gian canh (giao_dich.GIU_CHO)."""
    with gd_lock:
        if not GD['rut']:
            if tai_lieu.THU_HOI:
                tai_lieu.THU_HOI = frozenset()
            return
        doi = False
        for R in list(GD['rut'].values()):
            truoc = R['tt']
            n = _lam(R, now)
            if truoc == 'cho' and _xong(R, now):
                R['tt'], R['xong'] = 'xong', now
                _bao_xong(R)
                if R['v'] == 2:
                    _ghi_tra(R, now)
            elif n and truoc == 'xong':
                emit('lay_lai', '“%s” %s đã rút lại vừa tới lại máy chủ (đồng bộ muộn): đã cất vào khu cách ly' % (R['duong'].split('/')[-1], R['ban']), owner=R['ban'])
            doi = doi or bool(n) or R['tt'] != truoc
        _gd_thu_hoi(now)
        if doi:
            gd_luu(now)


def gd_tick(now=None):
    """Phiếu gửi mười giây đọc một lần; biên nhận và canh lần rút năm giây một lần; sổ dọn phần quá hạn mỗi giờ."""
    now = time.time() if now is None else now

    def don(t):
        with gd_lock:
            gd_luu(t)
            _gd_thu_hoi(t)
    for ten, cach, ham in (('phieu', 10, gd_phieu), ('nhan', 5, gd_nhan), ('canh', 5, gd_canh), ('don', 3600, don)):
        if now - GD_LUC[ten] >= cach or now < GD_LUC[ten]:
            GD_LUC[ten] = now
            try:
                ham(now)
            except Exception:
                logerr()


def ll_tick(now=None):
    """Trả lời phiếu xin lấy lại và phiếu rút lại của mọi bàn. Mỗi phiếu làm đúng một lần (sổ phieu), kể cả khi bàn đã dọn câu trả lời.
    Lần rút còn chờ (file đang đồng bộ dở) thì gd_tick canh tiếp và ghi lại câu trả lời khi xong."""
    now = time.time() if now is None else now
    gd_tick(now)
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
            tra = ll_rut(ban, lay_lai.doc(os.path.join(hop, lay_lai.RUT, f), 200000), now, ma)
            try:
                giao_dich.ghi_json(os.path.join(hop, lay_lai.RUT_TRA), f, dict(tra, ma=ma, luc=int(now)))   # "chờ" thì gd_canh ghi lại khi xong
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
