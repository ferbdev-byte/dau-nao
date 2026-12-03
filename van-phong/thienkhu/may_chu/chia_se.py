# -*- coding: utf-8 -*-
"""Mục Google Drive nhiều bàn cùng được chia sẻ: chia cho đúng một bàn kéo về, để máy chủ không giữ hai bản.

Người nghỉ việc share cho cả B và C; cả hai nối Google Drive trên Bàn Việc thì cả hai cùng thấy mục đó trong Được chia sẻ với tôi.
Chỉ lấy mục mà chủ sở hữu là tài khoản được chọn: người dùng tự chọn trên Bàn Việc (bấm Lấy cạnh tài khoản người giao lại tài liệu),
hay người điều hành chọn cho cả công ty (cau-hinh.json: drive_chu); mục người khác chia sẻ cho bàn thì bỏ qua.
Bàn Việc gửi danh sách mã Drive của các mục đó vào _hop-thu\\drive-chung; ở đây trả lời trong _hop-thu\\drive-chung-tra: mục nào bàn đó giữ
(cua_ban), mục nào bàn khác đã giữ (ban_khac). Mã nào bàn nào báo trước thì bàn đó giữ; bàn giữ mà bảy ngày không báo lại mục đó
(đã ngắt Drive, máy hỏng, người nghỉ) thì giao cho bàn báo kế tiếp. Phiếu là dữ liệu: chỉ đọc mã và tên, không làm gì khác.

Thư mục trong Drive của tôi: bàn nào kéo Drive của mình thì báo kèm mã mọi thư mục trong đó. Đồng nghiệp được chia sẻ chính thư mục ấy
(hay một thư mục con) thì không kéo thêm bản nữa mà xem bản của người sở hữu; người sở hữu được ưu tiên giữ bản.

Xem chung: mọi bàn từng báo một mục (tức là đã được chia sẻ mục đó trên Drive) được xem toàn bộ bản trên máy chủ, kể cả khi tài khoản Drive
của người chia sẻ đã đóng. Mỗi bàn nhận một danh mục (_hop-thu\\thu-muc-chung): tên, thư mục, cỡ, ngày của từng file; bấm Lấy về thì
gửi phiếu xin (_hop-thu\\xin-chung), máy chủ chép file vào Tai-lieu-nhan của bàn đó (không đè). Chỉ bàn được chia sẻ mới lấy được; đường dẫn
trong phiếu phải nằm trong bản của đúng mục đó.

Chỉ bàn được bật (từ 19/11/2026). Nhân sự làm thẳng trên Drive công ty và máy chủ tự kéo (phòng Tài Liệu Drive), nên lối này chỉ còn cho việc
bàn giao tài liệu của người nghỉ việc. Bàn nào có tên trong cau-hinh.json drive_ban_giao mới dùng được: máy chủ ghi _hop-thu\\drive-ban-giao.json
{"duoc": true/false} cho mọi bàn (Bàn Việc ẩn khối Google Drive và thôi kéo khi false), và phiếu của bàn không được bật thì trả lời rỗng,
không ghi gì vào sổ (Bàn Việc bản cũ cũng không kéo gì). Mục là của Drive công ty (mã thư mục đã chọn, thư mục con, file máy chủ đã kéo) thì
không bao giờ lấy qua lối này: không có bản thứ hai, tài liệu đã rút không quay lại. Tên miền Gmail công cộng (@gmail.com) trong drive_chu
bị bỏ qua vì sẽ khớp mọi tài khoản.
Hợp đồng: docs/GIAO-THUC.md mục 17.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (phần khác của máy chủ gọi theo tên phần: mc.dong_bo.st_day)
from thienkhu import lay_lai  # noqa: E402  (ghi_moi, doc: tạo file mới trong hộp thư, đọc phiếu)
from thienkhu.phong.drive import _so_ten, ma_hoa_ten  # noqa: E402  (cách rclone đổi tên Drive khi ghi xuống ổ Windows)

CS_FILE = os.path.join(LOG_DIR, 'drive-chia-se.json')
CS = {'muc': {}, 'phieu': {}, 'chon': {}, 'sach': {}, 'xong': {}}   # muc: mã Drive -> {ban, ten, thay}; phieu: mã phiếu đã trả lời -> lúc;
# sach: mã Drive -> lúc bàn giữ báo đã kéo trọn; xong: {'luc', 'so'} khi mọi mục đã kéo trọn về máy chủ (từ đó thôi lấy từ Drive)
CS_GIU = 7 * 86400
_CS_ID = re.compile(r'^[\w-]{10,120}$')
_CS_MA = re.compile(r'^\d{8}-\d{6}-[0-9a-f]{4}$')
cs_lock = threading.Lock()


def _ten(ten):
    t = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', ten).strip(' .')       # như Bàn Việc đặt tên thư mục (tram/drive_ban._ten)
    return t[:120] or 'khong-ten'


def cs_nap():
    try:
        j, _ = gat.doc_json(CS_FILE)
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
        gat.ghi_json(CS_FILE, CS, bak=True, ma_hoa='utf-8', ensure_ascii=False)
    except OSError:
        logerr()


CS_MIEN_CONG = ('@gmail.com', '@googlemail.com')     # tên miền Gmail công cộng: "@gmail.com" trong drive_chu sẽ khớp mọi tài khoản


def cs_cau_hinh():
    """Lấy gì từ Drive của các bàn: đọc lại cau-hinh.json mỗi lần (sửa là có hiệu lực, không phải chạy lại máy chủ).
    drive_chu: email tài khoản được lấy (chuỗi ngăn bằng dấu phẩy, hay danh sách), "@ten-mien" là mọi tài khoản của tên miền đó (trừ tên miền
    Gmail công cộng). drive_cua_toi: true là mọi bàn, hay danh sách tên bàn, được lấy cả Drive của tôi của chính bàn đó. Mặc định: không."""
    c = dict(load_conf(CONF_KHO), **load_conf())
    chu = c.get('drive_chu') or []
    chu = chu.split(',') if isinstance(chu, str) else chu if isinstance(chu, list) else []
    ct = c.get('drive_cua_toi')
    return ({str(x).strip().lower() for x in chu if str(x).strip() and str(x).strip().lower() not in CS_MIEN_CONG},
            True if ct is True else {str(x).strip() for x in ct} if isinstance(ct, list) else set())


def cs_ban_giao():
    """Các bàn được dùng Google Drive trên Bàn Việc (bàn giao tài liệu người nghỉ việc): cau-hinh.json drive_ban_giao, danh sách tên bàn
    (hay một tên). Mặc định không bàn nào. Đọc lại mỗi lần."""
    v = dict(load_conf(CONF_KHO), **load_conf()).get('drive_ban_giao')
    v = [v] if isinstance(v, str) else v if isinstance(v, list) else []
    return {str(x).strip() for x in v if str(x).strip()}


def cs_ma_cty():
    """Mã Drive của mọi thứ phòng Tài Liệu Drive kéo về kho công ty (thư mục đã chọn, thư mục con, file): không lấy lại qua Bàn Việc."""
    try:
        ph = mc.tai_lieu.drive_phong()
        return ph.ma_cong_ty() if ph else set()
    except Exception:
        logerr()
        return set()


CS_QUYEN = 'drive-ban-giao.json'      # _hop-thu\drive-ban-giao.json: {"v": 1, "duoc": true/false} cho Bàn Việc biết có hiện khối Google Drive không


def cs_quyen_tick():
    """Ghi cho mọi bàn biết có được dùng Google Drive trên Bàn Việc không. Chỉ ghi khi đổi, rồi đẩy hộp thư đi ngay."""
    duoc = cs_ban_giao()
    nv = os.path.join(KHO, 'Nhan-vien')
    try:
        cac_ban = sorted(d for d in os.listdir(nv) if os.path.isdir(os.path.join(nv, d, hop_thu.TEN)))
    except OSError:
        return
    for ban in cac_ban:
        p = os.path.join(nv, ban, hop_thu.TEN, CS_QUYEN)
        moi = {'v': 1, 'duoc': ban in duoc}
        try:
            with open(p, encoding='utf-8-sig') as f:
                if json.load(f) == moi:
                    continue
        except (OSError, ValueError):
            pass
        try:
            gat.ghi_json(p, moi, ma_hoa='utf-8')
        except OSError:
            logerr()
            continue
        mc.dong_bo.st_day(ban, (hop_thu.TEN,))


def drive_xong():
    """Đã chuyển trọn Drive lên máy chủ chưa: từ đó máy chủ là nơi giữ tài liệu, không lấy gì từ Drive nữa (các bàn thôi kéo, máy chủ thôi kéo,
    dán link Drive thì chỉ giao bản đã có). cau-hinh.json drive_xong: true là chốt tay, false là cứ lấy tiếp; không đặt thì máy tự chốt
    khi mọi mục được giao lại đã có bàn báo kéo trọn."""
    v = dict(load_conf(CONF_KHO), **load_conf()).get('drive_xong')
    if isinstance(v, bool):
        return v
    return bool((CS.get('xong') or {}).get('luc'))


def _cs_chot(now):
    """Mọi mục Drive được giao lại (không tính Drive của tôi) đều đã có bàn giữ báo kéo trọn: chốt, báo người điều hành. Gọi khi đang giữ cs_lock."""
    if (CS.get('xong') or {}).get('luc'):
        return False
    muc = [k for k, e in CS['muc'].items() if e.get('goc') != 'cua-toi']
    if not muc or any(k not in CS['sach'] for k in muc):
        return False
    CS['xong'] = {'luc': now, 'so': len(muc)}
    return True


def _duoc_lay(chu, duoc):
    chu = str(chu or '').strip().lower()
    return bool(chu) and (chu in duoc or any(d.startswith('@') and chu.endswith(d) for d in duoc))


def cs_link():
    """Thư mục, file Drive công ty chọn lấy theo link (cau-hinh.json drive_link: một link hay danh sách link). Trả về tập mã."""
    v = dict(load_conf(CONF_KHO), **load_conf()).get('drive_link') or []
    v = [v] if isinstance(v, str) else v if isinstance(v, list) else []
    return {m for m in (tai_lieu.link_drive(x)[1] or (str(x).strip() if _CS_ID.match(str(x).strip()) else None) for x in v) if m}


def cs_chia(ban, ds, now, cua_toi=(), chon=(), sach=(), chon_link=()):
    """Chia các mục một bàn vừa báo. Trả về câu trả lời {cua_ban: [mã], ban_khac: [{id, ten, ban}], thu_muc: {mã: tên thư mục}}.
    cua_toi: mọi thư mục trong Drive của tôi của bàn đó [{id, duong}]: bàn đó đã kéo cả Drive của mình, nên thư mục nào trong đó mà bàn khác
    được chia sẻ thì xem bản của bàn này, không kéo thêm. Người sở hữu được ưu tiên giữ bản."""
    cua, khac, moi_xem, bo_qua = [], [], [], []
    bg = cs_ban_giao()
    if bg is not True and ban not in bg:          # bàn chưa được bật: không kéo gì, không được xem gì, không ghi gì vào sổ
        return {'cua_ban': [], 'ban_khac': [], 'thu_muc': {}, 'chu_duoc': [], 'chu_cty': [], 'cua_toi': False, 'bo_qua': [], 'duoc': False}
    cty, ct = cs_cau_hinh()
    ma_cty = cs_ma_cty()
    # tài khoản người dùng bàn này tự chọn lấy (người giao lại tài liệu): phải là một email, không nhận cả tên miền
    chon = {str(x).strip().lower()[:200] for x in list(chon)[:20] if '@' in str(x) and not str(x).strip().startswith('@')}
    duoc = cty | chon
    link = cs_link() | {str(x) for x in list(chon_link)[:20] if _CS_ID.match(str(x))}   # có chọn theo link: chỉ lấy đúng các mã đó, không xét chủ sở hữu
    ct = (ct is True or ban in ct) and not link
    if not ct:
        cua_toi = ()                  # Drive của tôi của bàn này không lấy: không nhận làm bản của người sở hữu
    with cs_lock:
        bao = set()
        for x in list(cua_toi)[:20000]:
            if not isinstance(x, dict) or not _CS_ID.match(str(x.get('id', ''))):
                continue
            ma, duong = str(x['id']), str(x.get('duong', ''))[:1000]
            if not duong or any(p in ('', '.', '..') for p in duong.split('/')) or ma in ma_cty:
                continue
            bao.add(ma)
            e = CS['muc'].get(ma)
            if e and e['ban'] != ban:
                moi_xem.append((ma, e['ten'], 'chu'))
            xem = dict(e.get('xem') or {}) if e else {}
            xem.pop(ban, None)                 # thư mục của chính mình: không bày ở mục Thư mục được chia sẻ của mình
            CS['muc'][ma] = {'ban': ban, 'ten': duong.split('/')[-1][:200], 'thay': now, 'muc': True, 'goc': 'cua-toi', 'duong': duong, 'xem': xem}
        if bao:      # thư mục bàn này không còn trong Drive của mình (xoá, chuyển đi) mà chưa ai xem: bỏ khỏi sổ
            for ma in [k for k, e in CS['muc'].items() if e.get('goc') == 'cua-toi' and e['ban'] == ban and k not in bao and not e.get('xem')]:
                del CS['muc'][ma]
        for x in ds[:2000]:
            if not isinstance(x, dict) or not _CS_ID.match(str(x.get('id', ''))):
                continue
            ma, ten = str(x['id']), ' '.join(str(x.get('ten', '')).split())[:200]
            if ma in ma_cty or ((ma not in link) if link else not _duoc_lay(x.get('chu'), duoc)):   # Drive công ty: máy chủ đã tự kéo   # ngoài link đã chọn, hay chủ sở hữu không phải tài khoản được giao lại: không lấy, không cho xem
                bo_qua.append({'ten': ten, 'chu': str(x.get('chu') or '')[:200]})
                continue
            e = CS['muc'].get(ma)
            xem = dict(e.get('xem') or {}) if e else {}
            if e and e.get('goc') == 'cua-toi' and e['ban'] == ban:
                continue                          # thư mục kiểu cũ "thêm vào Drive của tôi": đã kéo về cùng Drive của tôi, không kéo lần nữa
            if e and e.get('goc') == 'cua-toi' and e['ban'] != ban and now - e['thay'] <= CS_GIU:
                pass                              # nằm trong Drive của người sở hữu, bàn đó đã kéo về: bàn này chỉ xem
            elif not e or e.get('goc') == 'cua-toi' and e['ban'] != ban:
                e = CS['muc'][ma] = {'ban': ban, 'ten': ten, 'thay': now, 'muc': bool(x.get('muc')), 'thu_muc': _ten('%s (%s)' % (ten, ma[-6:]))}
            elif e['ban'] != ban and now - e['thay'] > CS_GIU:     # bàn giữ cũ bảy ngày không báo lại: giao bàn này, giữ nguyên tên thư mục
                e.update(ban=ban, thay=now)
                moi_xem.append((ma, e['ten'], 'giu'))
            elif e['ban'] == ban:
                e['thay'] = now                    # tên trên Drive có đổi thì tên thư mục vẫn giữ: không sinh thêm một bản
            if e.get('goc') != 'cua-toi':
                e.setdefault('thu_muc', _ten('%s (%s)' % (e['ten'], ma[-6:])))
            if ban not in xem and (xem or e['ban'] != ban):    # ai được xem thêm bản người khác giữ: ghi sổ
                moi_xem.append((ma, e['ten'], 'xem'))
            xem[ban] = now                    # bàn này được chia sẻ mục này trên Drive: được xem bản trên máy chủ, mãi về sau
            e['xem'] = xem
            if e['ban'] == ban:
                cua.append(ma)
            else:
                khac.append({'id': ma, 'ten': e['ten'], 'ban': e['ban']})
        tm = {ma: CS['muc'][ma]['thu_muc'] for ma in cua if CS['muc'][ma].get('thu_muc')}
        for ma in sach:                       # bàn giữ báo đã kéo trọn các mục này ở lượt kéo vừa rồi (không lỗi)
            if isinstance(ma, str) and ma in cua:
                CS['sach'][ma] = now
        chot = _cs_chot(now)
    if chot:
        emit('drive_chia', 'Đã kéo trọn %d mục Drive được giao lại về máy chủ. Từ nay máy chủ giữ tài liệu, không lấy từ Drive nữa' % CS['xong']['so'])
    with cs_lock:
        cu = set(CS.setdefault('chon', {}).get(ban) or [])
        if chon != cu:
            CS['chon'][ban] = sorted(chon)
    for c in sorted(chon - cu):         # người điều hành thấy bàn nào chọn lấy tài khoản nào
        emit('drive_chia', '%s chọn lấy các mục do %s chia sẻ' % (ban, c), owner=ban)
    for c in sorted(cu - chon):
        emit('drive_chia', '%s thôi lấy các mục do %s chia sẻ' % (ban, c), owner=ban)
    for ma, ten, loai in moi_xem:       # sổ để người điều hành soát: ai được xem thêm, ai nhận giữ thay
        emit('drive_chia', {'xem': '%s được xem mục chia sẻ “%s” trên máy chủ', 'giu': '%s nhận giữ mục chia sẻ “%s” (bàn giữ cũ bảy ngày không báo)',
                            'chu': '%s là người sở hữu “%s”: máy chủ giữ bản của %s từ nay'}[loai] % ((ban, ten, ban) if loai == 'chu' else (ban, ten)), owner=ban)
    if drive_xong():                    # đã chuyển trọn lên máy chủ: bàn thôi kéo (bản đã kéo vẫn giữ, vẫn xem được trên máy chủ)
        return {'cua_ban': [], 'ban_khac': khac, 'thu_muc': {}, 'chu_duoc': sorted(duoc), 'chu_cty': sorted(cty), 'cua_toi': False, 'bo_qua': bo_qua[:50], 'xong': True}
    return {'cua_ban': cua, 'ban_khac': khac, 'thu_muc': tm, 'chu_duoc': sorted(duoc), 'chu_cty': sorted(cty), 'cua_toi': ct, 'bo_qua': bo_qua[:50], 'theo_link': bool(link)}


def cs_tick(now=None):
    now = time.time() if now is None else now
    nv = os.path.join(KHO, 'Nhan-vien')
    try:
        cac_ban = sorted(d for d in os.listdir(nv) if os.path.isdir(os.path.join(nv, d)))
    except OSError:
        return
    chan = mc.ban.tdk_chan()          # B36: ban tu dang ky chua xac minh khong dua file len Drive chung
    for ban in [b for b in cac_ban if b not in chan]:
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
                if os.path.getsize(os.path.join(hop, 'drive-chung', f)) > 8 * 2 ** 20:
                    raise ValueError
                with open(os.path.join(hop, 'drive-chung', f), encoding='utf-8-sig') as fh:
                    j = json.load(fh)
                ds = j.get('ds') if isinstance(j, dict) and isinstance(j.get('ds'), list) else []
                cua_toi = j.get('cua_toi') if isinstance(j, dict) and isinstance(j.get('cua_toi'), list) else []
                chon = j.get('chon_chu') if isinstance(j, dict) and isinstance(j.get('chon_chu'), list) else []
                sach = j.get('sach') if isinstance(j, dict) and isinstance(j.get('sach'), list) else []
                lk = j.get('chon_link') if isinstance(j, dict) and isinstance(j.get('chon_link'), list) else []
            except (OSError, ValueError):
                ds, cua_toi, chon, sach, lk = [], [], [], [], []
            tra = dict(cs_chia(ban, ds, now, cua_toi, chon, sach[:2000], lk[:20]), v=1, ma=ma, luc=int(now))
            try:
                d = os.path.join(hop, 'drive-chung-tra')
                os.makedirs(d, exist_ok=True)
                gat.ghi_json(os.path.join(d, f), tra, ma_hoa='utf-8', ensure_ascii=False)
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
                cs_quyen_tick()
                cs_giu_ban()
                cs_dang()
        except Exception:
            logerr()
        lan += 1
        time.sleep(5)


# ---------- xem chung: danh mục file của các mục được chia sẻ, và lấy một file về Tai-lieu-nhan ----------
CS_DANG = {}                # bàn -> (mã băm danh mục đã gửi, lúc gửi)
CS_TOI_DA = 50000           # số file nhiều nhất của một mục trong danh mục (kho chia sẻ có thể tới hàng chục nghìn file)
CS_KHO = '_Drive-chung'      # Luu-tru\\_Drive-chung: bản máy chủ tự giữ của mọi mục được chia sẻ


def _tim_thu_muc(goc, duong):
    """Thư mục thật trên ổ của một đường dẫn kiểu Drive (rclone đổi ký tự Windows không nhận khi ghi xuống), hoặc None."""
    p = goc
    for phan in [x for x in str(duong).split('/') if x]:
        if phan in ('.', '..'):
            return None
        try:
            ten = [x for x in os.listdir(p) if os.path.isdir(os.path.join(p, x))]
        except OSError:
            return None
        khop = [x for x in ten if x == ma_hoa_ten(phan)] or [x for x in ten if _so_ten(x) == _so_ten(phan)]
        if not khop:
            return None
        p = os.path.join(p, khop[0])
    return p if p != goc else None


def cs_duoc(nguoi, duong):
    """File (đường dẫn trong kho) có nằm trong bản máy chủ giữ của một mục Drive mà người này được chia sẻ không. Được chia sẻ thì lấy thẳng,
    không ai phải duyệt: mọi người được chia sẻ ngang nhau."""
    p = [x for x in str(duong).replace('\\', '/').split('/') if x]
    if '..' in p or '.' in p:
        return False
    if len(p) >= 4 and p[0] == tai_lieu.LUU_TRU and p[1] == CS_KHO:          # bản máy chủ tự giữ
        with cs_lock:
            return any(_ten_kho(k, e) == p[2] and nguoi in (e.get('xem') or {}) for k, e in CS['muc'].items())
    if len(p) < 6 or p[0] != 'Nhan-vien' or p[2] != 'Google-Drive':
        return False
    with cs_lock:
        cac = [e for e in CS['muc'].values() if e.get('ban') == p[1] and nguoi in (e.get('xem') or {})]
    for e in cac:
        if e.get('goc') == 'cua-toi':
            k = [_so_ten(x) for x in str(e.get('duong', '')).split('/') if x]
            if p[3] == 'Cua-toi' and k and [_so_ten(x) for x in p[4:4 + len(k)]] == k and len(p) > 4 + len(k):
                return True
        elif p[3] == 'Duoc-chia-se' and p[4] == (e.get('thu_muc') or _ten(e['ten'])):
            return True
    return False


tai_lieu.CHUNG = cs_duoc      # phiếu xin giấy tờ: file của mục được chia sẻ thì người được chia sẻ lấy thẳng


def _nguon(e):
    """Thư mục bản kéo về của một mục, trong thư mục của bàn kéo (đồng bộ hai chiều với máy bàn đó), hay None."""
    if e.get('goc') == 'cua-toi':
        return _tim_thu_muc(os.path.join(KHO, 'Nhan-vien', e['ban'], 'Google-Drive', 'Cua-toi'), e['duong'])
    return os.path.join(KHO, 'Nhan-vien', e['ban'], 'Google-Drive', 'Duoc-chia-se', e.get('thu_muc') or _ten('%s' % e['ten']))


def _ten_kho(ma, e):
    return e.get('thu_muc') or _ten('%s (%s)' % (e['ten'], str(ma)[-6:]))


def _kho(ma, e):
    """Bản máy chủ tự giữ của một mục: Luu-tru\\_Drive-chung\\<tên>. Chỉ nằm trên máy chủ, không đồng bộ đi đâu, không bao giờ bị xoá theo máy nhân viên."""
    return os.path.join(KHO, tai_lieu.LUU_TRU, CS_KHO, _ten_kho(ma, e))


def _tam(f):
    return f.startswith(('~$', '.')) or f.endswith(('.tmp', '.tam', '.partial', '.tam-giu'))


def _tam_cua(nguon, dich):
    """Tạm mới cho dich: liên kết cứng tới nguon, ổ không cho liên kết thì bản chép copy2. Không bao giờ chép vào một tên đã có (tạm sót trùng
    tên có thể là liên kết cứng tới tệp nhân viên: copy2 sẽ ghi xuyên qua nó); tên vừa bị chiếm thì chọn tên khác."""
    for _ in range(100):
        tam = gat.ten_tam(dich, giu=False)
        try:
            os.link(nguon, tam)          # tạo liên kết là phép chỉ tạo: tên đã có thì FileExistsError
            return tam
        except FileExistsError:
            continue
        except OSError:
            tam = gat.ten_tam(dich)      # ổ không cho liên kết cứng: chép vào chỗ vừa giữ (của riêng lượt này)
            try:
                shutil.copy2(nguon, tam)
            except BaseException:
                gat._xoa(tam)
                raise
            return tam
    raise FileExistsError(dich)


def cs_giu_ban(now=None):
    """Máy chủ là chủ bản: mọi file của mục được chia sẻ có mặt trong Luu-tru\\_Drive-chung, kể cả khi người giữ xoá trên máy mình hay trên Drive.
    Bản của máy chủ là liên kết cứng tới file Syncthing đưa về (cùng ổ, không tốn thêm chỗ); Syncthing thay hay xoá file bên thư mục nhân viên
    thì bản của máy chủ vẫn còn nguyên. File sửa thì máy chủ nhận bản mới. Chỉ thêm, không bao giờ xoá. Trả về số file vừa giữ."""
    with cs_lock:
        cac = [(k, dict(e)) for k, e in CS['muc'].items() if e.get('xem')]
    so = 0
    for ma, e in cac:
        g = _nguon(e)
        if not g or not os.path.isdir(g):
            continue
        kho = _kho(ma, e)
        for goc, ds, fs in os.walk(g):
            ds[:] = [d for d in ds if not d.startswith('.')]
            for f in fs:
                if _tam(f):
                    continue
                nguon = os.path.join(goc, f)
                dich = os.path.join(kho, os.path.relpath(nguon, g))
                try:
                    a = os.stat(nguon)
                    try:
                        b = os.stat(dich)
                        if (b.st_size, int(b.st_mtime)) == (a.st_size, int(a.st_mtime)):
                            continue
                    except FileNotFoundError:
                        pass
                    os.makedirs(os.path.dirname(dich), exist_ok=True)
                    gat.thay_tam(_tam_cua(nguon, dich), dich)
                    so += 1
                except OSError:
                    continue
    return so


def cs_goc(e, ma=None):
    """Bản trên máy chủ của một mục: (thư mục, [đường dẫn tương đối của các file]) hay (None, []). Đọc bản máy chủ tự giữ; chưa có thì bản kéo về."""
    g = _kho(ma, e) if ma else None
    if not g or not os.path.isdir(g):
        g = _nguon(e)
    if not g or not os.path.isdir(g):
        return None, []
    ds = []
    for goc, _c, fs in os.walk(g):
        for f in fs:
            if not _tam(f) and not tai_lieu.CHAY.search(f):        # chương trình chạy được không phải giấy tờ: không bày, không giao
                ds.append(os.path.relpath(os.path.join(goc, f), g).replace(os.sep, '/'))
                if len(ds) >= CS_TOI_DA:
                    return g, sorted(ds)
    return g, sorted(ds)


def cs_danh_muc(ban, nho=None):
    """Danh mục các mục bàn này được xem: [{id, ten, ban, ds: [{duong, kb, luc}]}]. nho: chỗ giữ danh sách file của từng mục trong một lượt."""
    with cs_lock:
        cac = [(k, dict(e)) for k, e in CS['muc'].items() if ban in (e.get('xem') or {})]
    ra, tong = [], 0
    for k, e in sorted(cac, key=lambda x: x[1]['ten'].lower()):
        if nho is not None and k in nho:
            g, ds = nho[k]
        else:
            g, ds = cs_goc(e, k)
            if nho is not None:
                nho[k] = (g, ds)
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
    nho = {}
    for ban in cac_ban:
        if not os.path.isdir(os.path.join(KHO, 'Nhan-vien', ban)):
            continue
        dm = cs_danh_muc(ban, nho)
        bam = hashlib.sha256(json.dumps(dm, sort_keys=True).encode('utf-8')).hexdigest()
        bo = hashlib.sha256(json.dumps([[m['id'], [x['duong'] for x in m['ds']]] for m in dm]).encode('utf-8')).hexdigest()   # chỉ tên file và thư mục
        cu = CS_DANG.get(ban)
        if cu and (cu[0] == bam or (cu[2] == bo and now - cu[1] < 600)):    # chỉ giờ sửa, cỡ đổi: mười phút gửi một lần, khỏi đẩy danh mục liên tục
            continue
        ma = '%s-%s' % (time.strftime('%Y%m%d-%H%M%S', time.localtime(now)), bam[:4])
        try:
            lay_lai.ghi_moi(os.path.join(KHO, 'Nhan-vien', ban, hop_thu.TEN, 'thu-muc-chung'), ma + '.json', {'v': 1, 'ma': ma, 'luc': int(now), 'muc': dm})
        except FileExistsError:
            pass
        except OSError:
            logerr()
            continue
        CS_DANG[ban] = (bam, now, bo)
        mc.dong_bo.st_day(ban, (hop_thu.TEN,))


def _giao(ban, nguon, rel):
    """Đưa một file của bản máy chủ vào Tai-lieu-nhan\\<rel> của bàn: liên kết cứng (cùng ổ: tức thì, không tốn chỗ; Syncthing thay hay xoá bên bàn
    thì bản máy chủ vẫn nguyên), không được thì chép. Không đè: trùng tên thì thêm số. Trả về đường dẫn trong thư mục của bàn."""
    nha = os.path.join(KHO, 'Nhan-vien', ban)
    dich = os.path.join(nha, tai_lieu.NHAN, *rel.split('/'))
    os.makedirs(os.path.dirname(dich), exist_ok=True)
    goc, duoi = os.path.splitext(dich)
    i = 1
    while os.path.lexists(dich):
        i += 1
        dich = '%s (%d)%s' % (goc, i, duoi)
    gat.thay_tam(_tam_cua(nguon, dich), dich, khong_de=True)
    return os.path.relpath(dich, nha).replace(os.sep, '/')


def _can_duyet(ban, nguon):
    """File này của mục chia sẻ có phải đi đường xin tài liệu (người điều hành duyệt) không: giấy tờ nhạy cảm mà bàn này không được giao mục đó.
    Bàn tự báo mình được chia sẻ mục nào, nên lương, nhân sự, kế toán, pháp lý trong mục đó không đưa thẳng."""
    if tai_lieu.muc_duoc(ban) == '*':
        return False
    rel = os.path.relpath(nguon, KHO)
    d = None
    try:
        if os.path.isfile(mc.tai_lieu.TL_DB):
            d = tai_lieu.lay_duong(mc.tai_lieu.TL_DB, rel)
    except Exception:
        logerr()
    if d:
        return tai_lieu.quyen(ban, d) != 'thang'
    return bool(tai_lieu.nhay_cam(rel))


DUYET_CHIA = ('File này thuộc loại phải có người điều hành duyệt (lương, chấm công, nhân sự, kế toán, giấy tờ pháp lý). '
              'Gõ tên file vào ô Xin tài liệu để gửi yêu cầu; duyệt xong nó tự về.')


def cs_lay(ban, j, now):
    """Một phiếu xin lấy một file, hay cả một thư mục ('thu_muc': đường dẫn trong mục, '' là cả mục), của mục chia sẻ. Trả về câu trả lời."""
    j = j if isinstance(j, dict) else {}
    ma = str(j.get('id', ''))
    with cs_lock:
        e = dict(CS['muc'].get(ma) or {})
    if not e or ban not in (e.get('xem') or {}):
        return {'tt': 'khong-duoc', 'loi': 'Bàn này không được chia sẻ mục đó.'}
    g, ds = cs_goc(e, ma)
    if not g:
        return {'tt': 'khong-duoc', 'loi': 'Không còn mục này trên máy chủ.'}
    goc_g = os.path.join(os.path.normcase(os.path.normpath(g)), '')
    if isinstance(j.get('thu_muc'), str):            # cả thư mục: một phiếu, máy chủ đưa cả cây vào Tai-lieu-nhan\\<tên thư mục>
        thu = j['thu_muc'].strip('/')
        if '..' in thu.split('/'):
            return {'tt': 'khong-duoc', 'loi': 'Không rõ thư mục nào.'}
        tien = thu + '/' if thu else ''
        chon = [r for r in ds if r.startswith(tien)]
        if not chon:
            return {'tt': 'khong-duoc', 'loi': 'Thư mục này không còn file nào trên máy chủ.'}
        ten = _ten(thu.split('/')[-1] if thu else e['ten'])
        cho, i = ten, 1
        while os.path.lexists(os.path.join(KHO, 'Nhan-vien', ban, tai_lieu.NHAN, cho)):
            i += 1
            cho = '%s (%d)' % (ten, i)
        n, duyet = 0, 0
        for r in chon:
            nguon = os.path.normpath(os.path.join(g, *r.split('/')))
            if not os.path.normcase(nguon).startswith(goc_g) or not os.path.isfile(nguon):
                continue
            if _can_duyet(ban, nguon):
                duyet += 1
                continue
            try:
                _giao(ban, nguon, cho + '/' + r[len(tien):])
                n += 1
            except OSError:
                logerr()
        if not n:
            return {'tt': 'khong-duoc', 'loi': DUYET_CHIA if duyet else 'Máy chủ không đưa được file nào của thư mục này.'}
        emit('doc', '%s lấy cả thư mục “%s” (%d file) từ mục chia sẻ “%s”' % (ban, thu or e['ten'], n, e['ten']), owner=ban)
        tra = {'tt': 'da-giao', 'file': tai_lieu.NHAN + '/' + cho, 'so': n}
        if duyet:
            tra['loi'] = '%d file nhạy cảm (lương, nhân sự, kế toán, pháp lý) không đưa thẳng: gõ tên file vào ô Xin tài liệu để người điều hành duyệt.' % duyet
        return tra
    duong = str(j.get('duong', ''))
    if duong not in ds:
        return {'tt': 'khong-duoc', 'loi': 'Không còn file này trên máy chủ.'}
    nguon = os.path.normpath(os.path.join(g, *duong.split('/')))
    if not os.path.normcase(nguon).startswith(goc_g) or not os.path.isfile(nguon):
        return {'tt': 'khong-duoc', 'loi': 'Không còn file này trên máy chủ.'}
    if _can_duyet(ban, nguon):
        return {'tt': 'khong-duoc', 'loi': DUYET_CHIA}
    try:
        f = _giao(ban, nguon, os.path.basename(nguon))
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
    chan = mc.ban.tdk_chan()          # B36: ban tu dang ky chua xac minh khong xin file Drive chung
    for ban in [b for b in cac_ban if b not in chan]:
        hop = os.path.join(nv, ban, hop_thu.TEN)
        try:
            ten = sorted(f for f in os.listdir(os.path.join(hop, 'xin-chung')) if f.endswith('.json') and _CS_MA.match(f[:-5]))
        except OSError:
            continue
        lam, t0 = 0, time.time()
        for f in ten:                # mọi phiếu chưa trả lời, cũ trước (không bỏ sót phiếu khi người dùng bấm nhiều); mỗi lượt không quá ba mươi giây
            ma = f[:-5]
            if ma in CS['phieu'] or os.path.exists(os.path.join(hop, 'xin-chung-tra', f)):
                continue
            if time.time() - t0 > 30:
                break
            tra = dict(cs_lay(ban, lay_lai.doc(os.path.join(hop, 'xin-chung', f), 4000), now), v=1, ma=ma, luc=int(now))
            try:
                lay_lai.ghi_moi(os.path.join(hop, 'xin-chung-tra'), f, tra)
            except OSError:
                logerr()
            with cs_lock:
                CS['phieu'][ma] = now
            lam += 1
        if lam:                      # cả loạt: lưu sổ và bảo Syncthing đưa đi một lần
            with cs_lock:
                cs_luu()
            mc.dong_bo.st_day(ban)
