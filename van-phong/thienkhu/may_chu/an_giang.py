# -*- coding: utf-8 -*-
"""An Giang trên máy chủ: giữ sổ trạng thái 105 xã (Nhat-ky\\an-giang.json), nhận phiếu sửa của các bàn, gửi bản trạng thái cho các bàn được xem.

Bàn Việc ghi phiếu sửa vào _hop-thu\\an-giang\\<mã>.json = {"v": 1, "ma", "luc", "xa": mã xã, "thay": {trường: giá trị}}; máy chủ ghi vào sổ
(người sửa là tên bàn: lấy theo thư mục, không theo phiếu) rồi đặt _hop-thu\\an-giang-tt.json = {"v": 1, "duoc": true, "luc", "tt", "ls", "da": [mã phiếu đã nhận]}
cho mọi bàn được xem. Mặc định không bàn nào được (bản 56): người điều hành cho từng bàn "xem" hay "sua" ở mục Bàn được dùng An Giang trên trang
máy chủ (lệnh ag_quyen); phan_quyen có ghi rõ mục "An Giang" trong cau-hinh.json cũng là "sua" ("*" chỉ là xem mọi giấy tờ, không tính). Bàn không được xem thì nhận {"duoc": false};
phiếu của bàn chỉ được xem hay không được xem bị bỏ qua. Người điều hành sửa thẳng trên trang máy chủ (lệnh ag_sua). Phiếu là dữ liệu: chỉ đọc mã xã và các trường đã biết.

Máy chủ tự phân loại và đề xuất (thienkhu/an_giang.phan_loai, de_xuat): đề xuất vào mục Cần để ý kèm nút giao thành việc cho bàn phụ trách
(lệnh ag_giao), vào báo cáo sáng, và lên trang An Giang của máy chủ lẫn các bàn. Nhat-ky\\an-giang-cu.json (dấu của app cũ có ngày) nếu có
thì được nhập một lần lúc máy chủ bật rồi đổi tên thành an-giang-cu.da-nhap.json.

App cũ (angiang-checker) vẫn dùng song song. Người điều hành gõ email, mật khẩu tài khoản đang dùng app cũ một lần ở ô Nối app cũ trên trang
An Giang (lệnh ag_cu_noi): máy chủ đăng nhập rồi chỉ giữ mã gia hạn (refresh token) trong %APPDATA%\\TrungTam\\an-giang.khoa, không giữ mật khẩu.
(Tự ghi file đó bằng tay với email, mat_khau cũng được.) Có khoá thì mỗi AG_CU_NHIP giây máy chủ đăng nhập Supabase của app cũ, đọc bảng commune_states, ghi vào sổ trường nào bên đó mới hơn và đẩy lên
trường nào sổ mới hơn (thienkhu/an_giang.doi_chieu). Máy chủ không ghi, không in khoá và mã đăng nhập; mã chỉ nằm trong bộ nhớ.
File hợp đồng của từng xã tìm trong mục lục tài liệu (muc-luc.db) mười phút một lần: chỉ máy chủ thấy tên file, các bàn chỉ thấy số file.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (phần khác của máy chủ gọi theo tên phần: mc.dong_bo.st_day)
from thienkhu import an_giang, lay_lai  # noqa: E402

AG_FILE = os.path.join(LOG_DIR, 'an-giang.json')
AG = {'tt': {}, 'ls': [], 'phieu': {}, 'giao': {}, 'quyen': {}}   # giao: mã đề xuất -> {'luc', 'ban', 'viec'}; quyen: bàn -> 'xem' | 'sua'
AG_MUC_QUYEN = {'': 'không dùng', 'xem': 'chỉ xem', 'sua': 'xem và sửa'}
AG_CU = os.path.join(LOG_DIR, 'an-giang-cu.json')
AG_GIAO_LAI = 3 * 86400  # đề xuất đã giao cho một bàn thì chừng này giây sau mới nêu lại trong Cần để ý
AG_KHOA = os.path.join(CONF_DIR, 'an-giang.khoa')        # {"email", "lam_moi"} (ô Nối app cũ ghi) hay {"email", "mat_khau"} (ghi tay); ngoài kho, ngoài git
AG_CU_TRANG = 'https://angiang-checker.vercel.app/api/config'   # app cũ tự công khai địa chỉ Supabase và khoá công khai (anon) ở đây
AG_CU_NHIP = 30
AG_SB = {'bat': False, 'luc': 0, 'loi': '', 'loi_tu': 0, 'keo': 0, 'day': 0}   # trạng thái đồng bộ app cũ cho trang (không có khoá hay mã nào)
_AG_PHIEN = {}           # địa chỉ, khoá công khai, mã đăng nhập của app cũ: chỉ trong bộ nhớ, không ghi ra đâu
_ag_cu_lock = threading.Lock()   # một lần đồng bộ hay một lần nối tại một lúc: mã gia hạn dùng một lần, hai luồng dùng chung là mất
AG_HD = {'luc': 0, 'ds': None}   # {mã xã: [{'id', 'ten'}]} file hợp đồng trong mục lục; None khi chưa có mục lục
AG_HD_NHIP = 600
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
                      phieu=j.get('phieu') if isinstance(j.get('phieu'), dict) else {}, giao=j.get('giao') if isinstance(j.get('giao'), dict) else {},
                      quyen=j.get('quyen') if isinstance(j.get('quyen'), dict) else {})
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


def _ag_cau_hinh(ban):
    """phan_quyen trong cau-hinh.json ghi rõ mục An Giang cho bàn này. "*" (xem mọi giấy tờ) không cho sửa An Giang."""
    d = tai_lieu.muc_duoc(ban)
    return isinstance(d, set) and an_giang.MUC in d


def ag_quyen(ban):
    """'' (không thấy trang), 'xem' (chỉ xem) hay 'sua' (xem và sửa). Chưa ai cho thì ''."""
    if _ag_cau_hinh(ban):
        return 'sua'
    q = (AG.get('quyen') or {}).get(ban, '')
    return q if q in ('xem', 'sua') else ''


def ag_duoc(ban):
    """Bàn này có được xem trang An Giang không."""
    return bool(ag_quyen(ban))


def ag_dat_quyen(ban, muc):
    """Người điều hành cho một bàn dùng trang An Giang: '' (không), 'xem', 'sua'. Bàn đó nhận bản trạng thái mới ngay lượt sau."""
    ban, muc = str(ban or ''), str(muc or '')
    if ban not in _ag_ban() or ban == mc.doi_may.DOI_NGUOI:
        return {'error': 'Không có bàn đó.'}
    if muc not in AG_MUC_QUYEN:
        return {'error': 'Quyền không hợp lệ.'}
    if _ag_cau_hinh(ban):
        return {'error': 'Bàn %s được sửa An Giang theo phan_quyen trong cau-hinh.json: đổi ở đó.' % ban}
    with ag_lock:
        q = AG.setdefault('quyen', {})
        if q.get(ban, '') == muc:
            return {'msg': 'Không có gì thay đổi.'}
        if muc:
            q[ban] = muc
        else:
            q.pop(ban, None)
        ag_luu()
    AG_DANG.pop(ban, None)
    emit('an_giang', 'Người điều hành cho bàn %s %s trang An Giang.' % (ban, AG_MUC_QUYEN[muc]), owner=ban)
    return {'msg': 'Bàn %s giờ %s trang An Giang.' % (ban, AG_MUC_QUYEN[muc])}


def ag_sua(ma, thay, ai, now=None):
    """Một lần sửa (của bàn hay người điều hành). Trả về các trường đã đổi; ném ValueError khi sai."""
    now = time.time() if now is None else now
    with ag_lock:
        doi = an_giang.sua(AG, ma, thay, ai, now)
        ag_luu()
    if doi:
        x = an_giang.danh_sach().get(ma, {})
        viec = [{'gui': 'đã gửi email' if doi.get('gui') else 'bỏ đánh dấu đã gửi email', 'hop_dong': 'đã chốt hợp đồng' if doi.get('hop_dong') else 'huỷ chốt hợp đồng',
                 'dt': 'số điện thoại', 'email': 'email', 'ghi': 'ghi chú', 'lien_he': 'liên hệ ' + str(doi.get('lien_he') or ''),
                 'hen': ('hẹn ' + doi['hen']) if doi.get('hen') else 'bỏ hẹn', 'tu_choi': 'xã từ chối' if doi.get('tu_choi') else 'bỏ dấu từ chối'}.get(k, k) for k in doi]
        emit('an_giang', '%s: %s %s' % (ai, x.get('ten', ma), ', '.join(viec)), owner=ai if ai in _ag_ban() else '')
    return doi


def _ag_ban():
    try:
        nv = os.path.join(KHO, 'Nhan-vien')
        return sorted(d for d in os.listdir(nv) if os.path.isdir(os.path.join(nv, d)))
    except OSError:
        return []


def ag_ban_lam():
    """Bàn phụ trách An Giang để giao việc một chạm: trong các bàn được xem và sửa, bàn sửa An Giang gần nhất;
    chưa bàn nào sửa mà chỉ một bàn được sửa thì bàn đó. Không rõ thì None."""
    chon = [b for b in _ag_ban() if b != mc.doi_may.DOI_NGUOI and ag_quyen(b) == 'sua']
    with ag_lock:
        for x in reversed(AG['ls']):
            if x.get('ai') in chon:
                return x['ai']
    return chon[0] if len(chon) == 1 else None


def ag_can_de_y(now=None):
    """Đề xuất An Giang cho mục Cần để ý, kèm nút giao cho bàn phụ trách. Đề xuất vừa giao thì thôi nêu trong AG_GIAO_LAI.
    Thêm một dòng khi chưa nối app cũ, hay nối mà hỏng quá mười phút."""
    now = time.time() if now is None else now
    with ag_lock:
        dx, giao = an_giang.de_xuat(AG, now, hd=AG_HD['ds']), dict(AG.get('giao') or {})
    ban, W = ag_ban_lam(), []
    if not AG_SB['bat']:
        W.append({'muc': 'thap', 'ma': 'ag-cu-chua-noi', 'text': 'An Giang chưa đồng bộ với app cũ: ai đánh dấu trên angiang-checker thì máy chủ không thấy, và ngược lại.',
                  'goi_y': 'Mở trang An Giang, ô Nối app cũ, gõ email và mật khẩu tài khoản đang dùng app cũ một lần. Máy chủ không giữ mật khẩu.', 'do': None, 'nut': '', 'ai': ''})
    elif AG_SB['loi'] and now - (AG_SB['loi_tu'] or now) > 600:
        W.append({'muc': 'vua', 'ma': 'ag-cu-loi', 'text': 'An Giang không đồng bộ được với app cũ: ' + AG_SB['loi'],
                  'goi_y': 'Hai bên đang lệch nhau. Nối lại ở ô Nối app cũ trên trang An Giang, hay kiểm mạng của máy host.', 'do': None, 'nut': '', 'ai': ''})
    for d in dx:
        if now - (giao.get(d['ma']) or {}).get('luc', 0) < AG_GIAO_LAI:
            continue
        W.append({'muc': d['muc'], 'ma': 'ag-' + d['ma'], 'text': 'An Giang: ' + d['text'],
                  'goi_y': d['goi_y'] + ('' if ban else ' Muốn giao một chạm: cho bàn phụ trách quyền Xem và sửa ở mục Bàn được dùng An Giang, cuối trang An Giang.'),
                  'do': {'do': 'ag_giao', 'loai': d['ma']} if ban else None, 'nut': ('Giao cho ' + ban) if ban else '', 'ai': ban or ''})
    return W


def ag_giao(loai, now=None):
    """Giao một đề xuất thành việc trong hộp thư của bàn phụ trách (lệnh ag_giao trên trang máy chủ)."""
    now = time.time() if now is None else now
    with ag_lock:
        d = next((x for x in an_giang.de_xuat(AG, now, hd=AG_HD['ds']) if x['ma'] == str(loai)), None)
        text = an_giang.loi_giao(AG, d, now, hd=AG_HD['ds']) if d else ''
    if not d:
        return {'error': 'Đề xuất này không còn nữa: trang An Giang vừa đổi.'}
    ban = ag_ban_lam()
    if not ban:
        return {'error': 'Chưa rõ bàn nào phụ trách An Giang. Cho bàn đó quyền Xem và sửa ở mục Bàn được dùng An Giang, cuối trang An Giang.'}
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
        return an_giang.bao_cao(AG, time.time() if now is None else now, hd=AG_HD['ds'])


def _ag_ban_tt(now):
    """Phần chung của bản trạng thái gửi các bàn và trang máy chủ: sổ gọn, lịch sử, phân loại, đề xuất. Gọi khi đang giữ ag_lock."""
    pl = an_giang.phan_loai(AG, now, hd=AG_HD['ds'])
    dx = [{k: x[k] for k in ('ma', 'muc', 'so', 'tieu', 'goi_y', 'xa')} for x in an_giang.de_xuat(AG, now, pl=pl, hd=AG_HD['ds'])]
    return {'tt': an_giang.gon(AG), 'pl': {m: {k: r[k] for k in ('nhom', 'ten', 'loi', 'ngay', 'gan', 'hd')} for m, r in pl.items()}, 'dx': dx}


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
        duoc = ag_quyen(ban) == 'sua'           # chỉ bàn được sửa mới ghi được vào sổ; phiếu của bàn khác bị bỏ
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
        q = ag_quyen(ban)
        j = dict(chung, v=1, duoc=True, sua=q == 'sua', ls=ls, da=da.get(ban, [])[-200:]) if q else {'v': 1, 'duoc': False, 'da': da.get(ban, [])[-200:]}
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
        return dict(_ag_ban_tt(now), ls=list(AG['ls'][-40:])[::-1], dem=an_giang.dem(AG), ban=ban or '', giao=dict(AG.get('giao') or {}),
                    hd={m: v[:5] for m, v in (AG_HD['ds'] or {}).items()}, cu=dict(AG_SB),
                    quyen=[{'ban': b, 'muc': ag_quyen(b), 'cau_hinh': _ag_cau_hinh(b)} for b in _ag_ban() if b != mc.doi_may.DOI_NGUOI])


def ag_loop():
    while True:
        try:
            ag_hd_moi()
            ag_tick()
        except Exception:
            logerr()
        time.sleep(5)


def ag_hd_moi(now=None):
    """Dựng lại danh sách file hợp đồng của từng xã từ mục lục tài liệu, AG_HD_NHIP giây một lần. Bỏ qua kho mật."""
    now = time.time() if now is None else now
    if AG_HD['luc'] and now - AG_HD['luc'] < AG_HD_NHIP:
        return
    AG_HD['luc'] = now
    if not os.path.isfile(mc.tai_lieu.TL_DB):
        AG_HD['ds'] = None
        return
    c = tai_lieu.mo(mc.tai_lieu.TL_DB)
    try:
        rs = c.execute('SELECT id, duong, ten, nhan, loai, khu FROM tl').fetchall()
    finally:
        c.close()
    hd = tai_lieu.LOAI[0]
    hang = [r[:4] for r in rs if r[5] != 'mat' and (r[4] == hd or (not r[4] and tai_lieu.loai_ten_duong(r[1]) == hd))]
    AG_HD['ds'] = an_giang.tim_hd(an_giang.danh_sach(), hang)


# ---------- đồng bộ với app cũ ----------
def _ag_goi(url, du_lieu=None, dau=None, cach=None, het=20):
    req = urllib.request.Request(url, data=None if du_lieu is None else json.dumps(du_lieu).encode('utf-8'), headers=dict(dau or {}), method=cach)
    req.add_header('User-Agent', 'TrungTam-AnGiang')
    if du_lieu is not None:
        req.add_header('Content-Type', 'application/json')
    with urllib.request.urlopen(req, timeout=het) as r:
        b = r.read(5000000)
    return json.loads(b.decode('utf-8')) if b.strip() else None


def _ag_trang(url):
    """Chữ của một trang (trang cấu hình công khai của app cũ)."""
    req = urllib.request.Request(url, headers={'User-Agent': 'TrungTam-AnGiang'})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read(20000).decode('utf-8', 'replace')


def _ag_khoa():
    try:
        with open(AG_KHOA, encoding='utf-8-sig') as f:
            j = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(j, dict):
        return None
    if isinstance(j.get('lam_moi'), str) and j['lam_moi']:
        return j
    return j if isinstance(j.get('email'), str) and isinstance(j.get('mat_khau'), str) and j['email'] and j['mat_khau'] else None


def _ag_ghi_khoa(email, lam_moi):
    """Ghi khoá kiểu mã gia hạn (không có mật khẩu). Supabase đổi mã gia hạn mỗi lần dùng nên mỗi lần đổi lại ghi."""
    os.makedirs(os.path.dirname(AG_KHOA), exist_ok=True)
    with open(AG_KHOA + '.tam', 'w', encoding='utf-8') as f:
        json.dump({'email': str(email)[:200], 'lam_moi': lam_moi}, f)
    os.replace(AG_KHOA + '.tam', AG_KHOA)


def _ag_phien(k, now):
    """Địa chỉ Supabase, khoá công khai và mã đăng nhập còn hạn của app cũ (đăng nhập lại khi hết hạn)."""
    P = _AG_PHIEN
    if not P.get('url'):
        if str(k.get('url', '')).startswith('https://') and k.get('anon'):
            P.update(url=k['url'].rstrip('/'), anon=k['anon'])
        else:
            t = _ag_trang(AG_CU_TRANG)
            m = re.search(r'=\s*(\{.*\})\s*;?\s*$', t, re.S)
            c = json.loads(m.group(1)) if m else {}
            if not (str(c.get('url', '')).startswith('https://') and c.get('anonKey')):
                raise ValueError('App cũ không cho biết địa chỉ Supabase.')
            P.update(url=c['url'].rstrip('/'), anon=c['anonKey'])
    if P.get('tok') and now < P.get('het', 0) - 120:
        return P
    j, dau = None, {'apikey': P['anon']}
    lam_moi = P.get('lam_moi') or (k.get('lam_moi') if not k.get('mat_khau') else '')
    if lam_moi:
        try:
            j = _ag_goi(P['url'] + '/auth/v1/token?grant_type=refresh_token', {'refresh_token': lam_moi}, dau, 'POST')
        except (OSError, ValueError):
            j = None
    if not j and not k.get('mat_khau'):
        P.pop('lam_moi', None)
        raise ValueError('mã đăng nhập đã hết hạn: nối lại ở ô Nối app cũ trên trang An Giang.')
    if not j:
        try:
            j = _ag_goi(P['url'] + '/auth/v1/token?grant_type=password', {'email': k['email'], 'password': k['mat_khau']}, dau, 'POST')
        except urllib.error.HTTPError as e:
            if e.code in (400, 401, 422):
                raise ValueError('đăng nhập không được: sai email hay mật khẩu trong an-giang.khoa.')
            raise
    P.update(tok=j['access_token'], lam_moi=j.get('refresh_token'), het=now + float(j.get('expires_in') or 3600), uid=(j.get('user') or {}).get('id') or '')
    if not k.get('mat_khau') and P['lam_moi'] and P['lam_moi'] != k.get('lam_moi'):
        _ag_ghi_khoa(k.get('email', ''), P['lam_moi'])
    return P


def ag_cu_noi(email, mat_khau, now=None):
    """Ô Nối app cũ trên trang máy chủ: đăng nhập Supabase của app cũ một lần, giữ mã gia hạn, bỏ mật khẩu, rồi đồng bộ ngay."""
    now = time.time() if now is None else now
    email, mat_khau = str(email or '').strip()[:200], str(mat_khau or '')[:200]
    if '@' not in email or not mat_khau:
        return {'error': 'Gõ email và mật khẩu tài khoản đang dùng app cũ.'}
    with _ag_cu_lock:
        return _ag_cu_noi(email, mat_khau, now)


def _ag_cu_noi(email, mat_khau, now):
    for x in ('tok', 'lam_moi', 'het', 'uid'):          # giữ địa chỉ và khoá công khai đã biết
        _AG_PHIEN.pop(x, None)
    try:
        P = _ag_phien({'email': email, 'mat_khau': mat_khau}, now)
    except urllib.error.HTTPError as e:
        return {'error': 'Supabase của app cũ trả lỗi %d.' % e.code}
    except ValueError as e:
        return {'error': 'Không nối được: ' + str(e)[:200]}
    except (OSError, KeyError, TypeError):
        return {'error': 'Không nối được Supabase của app cũ (mạng của máy host?).'}
    if not P.get('lam_moi'):
        return {'error': 'Supabase không trả mã gia hạn: chưa nối được.'}
    try:
        _ag_ghi_khoa(email, P['lam_moi'])
    except OSError:
        logerr()
        return {'error': 'Máy host không ghi được file khoá.'}
    _ag_cu_tick(now)
    emit('an_giang', 'Đã nối An Giang với app cũ bằng tài khoản %s.' % email)
    return {'msg': 'Đã nối với app cũ. Hai bên tự khớp mỗi nửa phút.' if not AG_SB['loi'] else 'Đã đăng nhập, nhưng lần đồng bộ đầu lỗi: ' + AG_SB['loi']}


def ag_cu_tick(now=None):
    """Một lần đồng bộ với app cũ: đọc mọi dòng, ghi vào sổ bên mới hơn, đẩy lên các xã sổ mới hơn."""
    with _ag_cu_lock:
        _ag_cu_tick(time.time() if now is None else now)


def _ag_cu_tick(now):
    k = _ag_khoa()
    if not k:
        _AG_PHIEN.clear()
        AG_SB.update(bat=False, loi='', loi_tu=0)
        return
    AG_SB['bat'] = True
    try:
        P = _ag_phien(k, now)
        dau = {'apikey': P['anon'], 'Authorization': 'Bearer ' + P['tok']}
        dong = _ag_goi(P['url'] + '/rest/v1/commune_states?select=commune_key,commune_name,email_sent,contracted,phone,note,updated_at', None, dau)
        with ag_lock:
            keo, day = an_giang.doi_chieu(AG, dong)
        for m, thay, luc in keo:
            try:
                ag_sua(m, thay, an_giang.NGUOI_CU, min(luc, now))
            except ValueError:
                pass
        if day:
            iso = datetime.datetime.fromtimestamp(now, datetime.timezone.utc).isoformat()
            with ag_lock:
                hang = [dict(an_giang.dong_cu(AG, m, d), updated_at=iso, updated_by=P['uid'] or None) for m, d in day.items()]
            _ag_goi(P['url'] + '/rest/v1/commune_states?on_conflict=commune_key', hang, dict(dau, Prefer='resolution=merge-duplicates,return=minimal'), 'POST')
        AG_SB.update(luc=now, loi='', loi_tu=0, keo=AG_SB['keo'] + len(keo), day=AG_SB['day'] + len(day))
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            _AG_PHIEN.pop('tok', None)
        AG_SB.update(loi='Supabase của app cũ trả lỗi %d.' % e.code, loi_tu=AG_SB['loi_tu'] or now)
    except (OSError, ValueError, KeyError, TypeError) as e:
        AG_SB.update(loi=str(e)[:200] if isinstance(e, ValueError) else 'không nối được Supabase của app cũ (mạng của máy host?).', loi_tu=AG_SB['loi_tu'] or now)


def ag_cu_loop():
    while True:
        try:
            ag_cu_tick()
        except Exception:
            logerr()
        time.sleep(AG_CU_NHIP)
