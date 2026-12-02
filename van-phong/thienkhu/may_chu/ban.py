# -*- coding: utf-8 -*-
"""Các bàn: tài khoản Bàn Việc, góp ý, máy xin nối, bàn chạy Bàn Việc cũ, bản trạng thái gửi về máy nhân viên (trang-thai.json).
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (phần khác của máy chủ gọi theo tên phần: mc.ke_hoach.kh_tick)
from thienkhu import so_phat_hanh  # noqa: E402  (B26: sổ riêng bản đang phát hành, sổ lượt thử)


def tk_act(do, b):
    """Tai khoan Ban Viec cua tung ban: cap mat khau tam ngau nhien, khoa hoac mo khoa, doi quyen. May chu chi ghi muoi va ma bam vao thu muc cua dung ban do;
    mat khau tam chi nam trong cau tra loi cua dung lan cap do, khong duoc luu va khong vao nhat ky."""
    nguoi = str(b.get('staff', ''))
    with lock:
        names = [u['name'] for u in snap['staff_base']]
    if nguoi not in names:
        return {'error': 'Không có nhân viên đó trong kho.'}
    if nguoi == mc.doi_may.DOI_NGUOI:
        return {'error': 'Đội máy chủ làm ngay trên máy host, không dùng Bàn Việc nên không cần tài khoản.'}
    now = time.time()
    quyen = ['ke-toan'] if b.get('ke_toan') else []
    try:
        if do == 'tk_cap':
            mk = tai_khoan.sinh_mat_khau()
            tai_khoan.ghi(KHO, nguoi, tai_khoan.soan(nguoi, mk, quyen, now))
            emit('hub', 'Người điều hành cấp mật khẩu tạm Bàn Việc cho %s, tài khoản %s' % (nguoi, 'kế toán' if quyen else 'văn phòng'), owner=nguoi)
            # mat khau tam di rieng mot khoa, khong nam trong 'msg': 'msg' duoc ghi vao nhat ky, khoa nay thi khong
            return {'msg': 'Đã cấp mật khẩu tạm cho bàn %s, tài khoản %s. Đưa cho người dùng bàn đó; lần đầu mở Bàn Việc họ phải đặt tên và mật khẩu mới.' % (nguoi, 'kế toán' if quyen else 'văn phòng'), 'mat_khau_tam': mk}
        cu = tai_khoan.moi_nhat(KHO, nguoi)
        if not cu:
            return {'error': '%s chưa có tài khoản. Cấp mật khẩu tạm trước.' % nguoi}
        if do == 'tk_khoa':
            khoa = not cu.get('khoa')
            tai_khoan.doi(KHO, nguoi, now, khoa=khoa)
            emit('hub', 'Người điều hành %s tài khoản Bàn Việc của %s' % ('khoá' if khoa else 'mở khoá', nguoi), owner=nguoi)
            return {'msg': ('Đã khoá tài khoản của %s. Bàn Việc trên máy đó không vào được nữa sau khi đồng bộ.' if khoa else 'Đã mở khoá tài khoản của %s. Mật khẩu vẫn như cũ.') % nguoi}
        tai_khoan.doi(KHO, nguoi, now, quyen=quyen)
        emit('hub', 'Người điều hành đổi tài khoản Bàn Việc của %s thành tài khoản %s' % (nguoi, 'kế toán' if quyen else 'văn phòng'), owner=nguoi)
        return {'msg': ('Bàn %s giờ là tài khoản kế toán: Bàn Việc mở ra màn hình bỏ sổ sách cuối ngày.' if quyen else 'Bàn %s giờ là tài khoản văn phòng: Bàn Việc mở ra bàn làm việc.') % nguoi + ' Đang mở Bàn Việc thì phải đăng nhập lại.'}
    except OSError:
        logerr()
        return {'error': 'Không ghi được file tài khoản, xem server.log.'}


# ---------- Gop y cua cac ban: nguoi dieu hanh doc va dap tren trang. Noi dung gop y la du lieu, khong bao gio dua cho dau nao hay quan ly ----------
GY = {'luc': 0.0, 'ds': [], 'da_bao': None}
GY_BAO_FILE = os.path.join(LOG_DIR, 'gop-y-da-bao.json')


def gy_ds(moi=False):
    """Gop y cua moi ban, doc lai nhieu nhat hai muoi giay mot lan. Gop y moi toi thi ghi mot dong nhat ky (khong kem noi dung)."""
    now = time.time()
    if moi or now - GY['luc'] > 20:
        with lock:
            names = [u['name'] for u in snap.get('staff_base', []) if u['name'] != mc.doi_may.DOI_NGUOI]
        ds = gop_y.doc(KHO, names)
        if GY['da_bao'] is None:
            try:
                GY['da_bao'] = set(gat.doc_json(GY_BAO_FILE, mac_dinh=[], kiem=lambda j: isinstance(j, list))[0] or [])
            except (OSError, TypeError):
                GY['da_bao'] = set()
        la = [g for g in ds if g['ban'] + '/' + g['ma'] not in GY['da_bao']]
        for g in la:
            emit('doc', 'Bàn %s gửi một góp ý (%s)' % (g['ban'], g['loai']), owner=g['ban'])
        if la:
            GY['da_bao'] = {g['ban'] + '/' + g['ma'] for g in ds}
            try:
                os.makedirs(LOG_DIR, exist_ok=True)
                gat.ghi_json(GY_BAO_FILE, sorted(GY['da_bao']), bak=True, ma_hoa='utf-8')
            except OSError:
                logerr()
        GY.update(luc=now, ds=ds)
    return GY['ds']


def gy_can_de_y():
    return [{'muc': 'thap', 'ma': 'gy-%s-%s' % (g['ban'], g['ma']), 'text': 'Bàn %s góp ý (%s): %s' % (g['ban'], g['loai'], g['nd']),
             'goi_y': 'Người gửi: %s%s. Viết vài chữ trả lời rồi bấm nút; để trống cũng được. Người gửi thấy ngay trong Bàn Việc của họ.' % (g['nguoi'] or g['ban'], (', máy ' + g['may']) if g['may'] else ''),
             'do': {'do': 'gy_xem', 'ban': g['ban'], 'ma': g['ma']}, 'nut': 'Đã xem', 'nhap': '', 'nhap_ten': 'Trả lời', 'nhap_dai': gop_y.DAI_TRA, 'ai': ''}
            for g in gy_ds() if not g['xem']][:8]


# ---------- May moi xin noi vao kho: chu duyet bang mot nut tren trang, khong ai phai mo Syncthing ----------
# Tram tren may moi tu them may chu vao Syncthing cua no. Syncthing o day thay mot may la xin noi; trung tam hien len Can de y.
# Chu dat ten nhan vien va bam Duyet: trung tam them may do, tao thu muc rieng, chia se thu muc do va Chung. Khong tu nhan may nao.
MAY = {'cho': [], 'luc': 0}
_TEN_NV = mien.TEN_BAN


def may_quet():
    ds = mc.dong_bo.st_goi('/rest/cluster/pending/devices') or {}
    MAY['cho'] = [{'id': i, 'ten': str(v.get('name') or '')[:60], 'dia_chi': str(v.get('address') or '')[:60]} for i, v in sorted(ds.items())][:10]
    MAY['luc'] = time.time()


def may_goi_y(ten):
    t = re.sub(r'[^A-Za-z0-9]+', '-', tai_lieu.chuan(ten)).strip('-')
    return (t[:1].upper() + t[1:30]) if t else 'Nhan-vien-moi'


def may_can_de_y():
    return [{'muc': 'vua', 'ma': 'may-' + m['id'][:7], 'text': 'Máy “%s” xin nối vào kho.' % (m['ten'] or m['id'][:7]),
             'goi_y': 'Chỉ duyệt khi biết chắc đây là máy của ai. Đặt tên nhân viên (chữ không dấu, số, gạch ngang) rồi bấm Duyệt: máy chủ tự tạo thư mục riêng và chia sẻ thư mục Chung cho máy này.',
             'do': {'do': 'dev_ok', 'id': m['id']}, 'nut': 'Duyệt máy này', 'nhap': may_goi_y(m['ten']), 'ai': ''} for m in MAY['cho']]


def may_act(do, b):
    mid = str(b.get('id', ''))
    m = next((x for x in MAY['cho'] if x['id'] == mid), None)
    if not m:
        return {'error': 'Máy này không còn trong danh sách xin nối.'}
    if do == 'dev_no':
        mc.dong_bo.st_goi('/rest/cluster/pending/devices?device=' + urllib.parse.quote(mid), method='DELETE')
        may_quet()
        emit('device', 'Người điều hành từ chối máy “%s” xin nối vào kho' % (m['ten'] or mid[:7]))
        return {'msg': 'Đã từ chối.'}
    ten = str(b.get('ten', '')).strip()
    if not _TEN_NV.match(ten):
        return {'error': 'Tên nhân viên chỉ gồm chữ không dấu, số và gạch ngang, từ 2 đến 30 ký tự. Ví dụ: NhanvienD, Hung-ke-toan.'}
    nha = os.path.join(KHO, 'Nhan-vien', ten)
    folders = mc.dong_bo.st_goi('/rest/config/folders')
    if os.path.isdir(nha) or any(os.path.normcase(f['path'].rstrip('\\/')) == os.path.normcase(nha) for f in folders):
        return {'error': 'Đã có nhân viên tên %s. Chọn tên khác.' % ten}
    toi = mc.dong_bo.st_goi('/rest/system/status')['myID']
    may = mc.dong_bo.st_goi('/rest/config/defaults/device')
    may.update(deviceID=mid, name='%s (%s)' % (ten, m['ten'] or mid[:7]))
    mc.dong_bo.st_goi('/rest/config/devices', may)
    os.makedirs(nha)
    f = mc.dong_bo.st_goi('/rest/config/defaults/folder')
    f.update(id='nv-' + ten.lower(), label=ten, path=nha, type='sendreceive', devices=[{'deviceID': toi}, {'deviceID': mid}])
    mc.dong_bo.st_goi('/rest/config/folders', f)
    chung = next((x for x in folders if os.path.normcase(x['path'].rstrip('\\/')) == os.path.normcase(os.path.join(KHO, 'Chung'))), None)
    if chung and not any(d['deviceID'] == mid for d in chung['devices']):
        chung['devices'].append({'deviceID': mid})
        mc.dong_bo.st_goi('/rest/config/folders/' + urllib.parse.quote(chung['id']), chung, 'PUT')
    may_quet()
    emit('device', 'Người điều hành duyệt máy “%s” vào kho với tên nhân viên %s' % (m['ten'] or mid[:7], ten), owner=ten)
    return {'msg': 'Đã thêm %s. Thư mục riêng và thư mục Chung sẽ tự về máy đó; Bàn Việc bên đó tự chạy tiếp.' % ten + ('' if chung else ' Thư mục Chung chưa có trong Syncthing nên chưa chia sẻ được.')}


def ban_viec_bu(now=None):
    """Ban nao dang truc ma con chay Ban Viec cu hon ban dang phat hanh qua thu muc Chung, sau khi da cho du lau: dat ban moi vao hop thu cua chinh ban do
    (thu muc lam viec cua ban luon dong bo duoc, ke ca khi may do chua thay thu muc Chung). Tra ve ten cac ban vua duoc dat."""
    now = now or time.time()
    nguon = os.path.join(KHO, 'Chung', 'Claude', 'tram')
    if so_phat_hanh.kiem_chung(KHO, bam=False)[0] not in ('khop', 'nhan-lan-dau'):     # B26: phiếu Chung lệch sổ riêng hay sổ hỏng: không chép
        return []
    luot, _ = so_phat_hanh.doc_luot_may_chu(KHO)
    ban_thu = (luot or {}).get('ban_thu') if (luot or {}).get('tt') in mien.LT_CHUA_XONG else None     # bàn thử nhận bản đang thử, không bản này
    ph = hop_thu.ban_phat_hanh(nguon)
    with lock:
        ds = [(u['name'], list(u.get('agents') or []), (u.get('may_nay') or {}).get('thay'), (u.get('may_nay') or {}).get('ban')) for u in snap.get('staff_base', [])]
    ra = []
    for ten, agents, thay, ban_ke in ds:
        if ten in (mc.doi_may.DOI_NGUOI, ban_thu) or not hop_thu.can_bu(agents, ph, now, thay, ban_ke or 0):
            continue
        try:
            if hop_thu.dat_ban_moi(KHO, ten, nguon, ph):
                ra.append(ten)
                emit('sys', 'Bàn %s còn chạy Bàn Việc bản cũ và chưa tự cập nhật được qua thư mục Chung: máy chủ đặt bản %d vào hộp thư của bàn đó' % (ten, ph['phien_ban']))
        except OSError:
            logerr()
    return ra


def ban_viec_bu_loop():
    time.sleep(50)
    while True:
        try:
            ban_viec_bu()
        except Exception:
            logerr()
        time.sleep(60)


def may_loop():
    while True:
        try:
            may_quet()
        except Exception:
            MAY['cho'] = []
        time.sleep(20)


# ---------- Ban trang thai cho Tram: nhan vien thay van phong tren may minh ----------
# May chu chi nghe o 127.0.0.1, nen Tram khong goi thang duoc. Thay vao do may chu ghi hai thu:
# - ban chung Chung\Claude\trang-thai.json (dong bo ve moi may): ban 59 dung moi tu dau, chi chep tung truong trong danh sach duoc phep
#   cong khai (TT_CONG_KHAI), khong lay ca ban trang thai roi giau bot. Moi ban chi biet: ai dang ket noi, ban nao dang hoat dong,
#   bao nhieu tro ly dang lam viec, lan lien lac cuoi. Khong co so file, so viec, ten may, viec cua nguoi khac, An Giang, quyen, nhat ky.
# - phan rieng cua tung ban Nhan-vien\<ban>\_hop-thu\ban-nay.json (chi may cua ban do nhan): ten ban tren may chu, thu muc cua ban, cac may
#   cua ban (ten, dang noi, lan lien lac cuoi), tro ly va viec cua chinh ban do.
TT_FILE = os.path.join(KHO, 'Chung', 'Claude', 'trang-thai.json')
TT = {'khoa': '', 'luc': 0}
TT_RIENG = {}       # ban -> (khoa, luc) cua lan ghi ban-nay.json gan nhat
TT_CONG_KHAI = {'': ('v', 'cong_khai', 'luc', 'name', 'org', 'ver', 'conf', 'phong', 'staff'), 'conf': ('nhac_viec',),
                'phong': ('ma', 'ten', 'mau', 'noi'), 'staff': ('name', 'online', 'hoat_dong', 'tro_ly', 'lien_lac')}
TT_HOAT_DONG = 300  # Ban Viec bao may-nay.json moi phut: trong nam phut qua co bao thi ban do dang hoat dong
# Khung trong cho Ban Viec 58 trong luc cac ban tu len 59: dung khung "van phong trong" cua Ban Viec 58 (tram/giao_dien.py van_phong_trong), toan hang so,
# khong co du lieu that. Ban 58 thieu cac khoa nay thi loi trang. Ban Viec 59 bo qua chung. Ban 60 bo khung nay.
TT_CU = {'kho': {'files': 0, 'bytes': 0, 'today': 0, 'free': 0}, 'hourly': [0] * 24, 'sync': {'running': False, 'devices': [], 'folders': [], 'syncing': 0},
         'brain': {'cli': False, 'active': False, 'busy': False, 'last': 0}, 'backup': {'installed': False, 'last': None},
         'report': {'last': None, 'last_t': 0, 'today': False}, 'cookie': {'count': 0}, 'models': [],
         'ao': {'installed': False, 'ok': False, 'project': '', 'projects': []}, 'skills': [], 'vai': [], 'guard': False}
TT_CU_BAN = {'files': 0, 'bytes': 0, 'today': 0, 'last': 0, 'devices': [], 'agents': [], 'inbox': 0, 'doing': 0, 'done': 0, 'skills': []}


def _tt_hoat_dong(ban, now):
    try:
        return now - os.path.getmtime(os.path.join(KHO, 'Nhan-vien', ban, hop_thu.TEN, 'may-nay.json')) <= TT_HOAT_DONG
    except OSError:
        return False


def tt_cong_khai(s=None, now=None):
    """Ban trang thai chung cho moi ban, muc toi thieu: dung moi, chi cac truong trong TT_CONG_KHAI, cong khung trong hang so TT_CU cho Ban Viec 58."""
    s = mc.web.snapshot(0) if s is None else s
    now = time.time() if now is None else now
    staff = []
    for u in s.get('staff') or []:
        dv = [d for d in u.get('devices') or [] if isinstance(d, dict)]
        staff.append({**json.loads(json.dumps(TT_CU_BAN)), 'name': str(u.get('name') or '')[:80], 'online': any(bool(d.get('connected')) for d in dv), 'hoat_dong': _tt_hoat_dong(str(u.get('name') or ''), now),
                      'tro_ly': sum(1 for a in u.get('agents') or [] if isinstance(a, dict) and a.get('active')),
                      'lien_lac': int(max([d.get('lien_lac') or 0 for d in dv] or [0]))})
    return {**json.loads(json.dumps(TT_CU)),
            'v': 2, 'cong_khai': True, 'luc': int(now), 'name': str(s.get('name') or ''), 'org': str(s.get('org') or ''), 'ver': s.get('ver') or 0,
            'conf': {'nhac_viec': str((s.get('conf') or {}).get('nhac_viec') or '')},
            'phong': [{'ma': str(d.get('ma') or ''), 'ten': str(d.get('ten') or ''), 'mau': str(d.get('mau') or ''), 'noi': str(d.get('noi') or '')}
                      for d in s.get('phong') or [] if isinstance(d, dict)],
            'staff': staff}


def tt_rieng(u, now):
    """Phan rieng cua mot ban (ban-nay.json trong hop thu cua chinh ban do): khong co gi cua ban khac."""
    return {'v': 1, 'ten': str(u.get('name') or ''), 'luc': int(now), 'files': u.get('files') or 0, 'bytes': u.get('bytes') or 0, 'today': u.get('today') or 0,
            'last': u.get('last') or 0, 'inbox': u.get('inbox') or 0, 'doing': u.get('doing') or 0, 'done': u.get('done') or 0,
            'devices': [{'name': str(d.get('name') or ''), 'connected': bool(d.get('connected')), 'lien_lac': int(d.get('lien_lac') or 0)}
                        for d in u.get('devices') or [] if isinstance(d, dict)],
            'agents': [a for a in u.get('agents') or [] if isinstance(a, dict)], 'skills': [k for k in u.get('skills') or [] if isinstance(k, dict)]}


# ---------- Ban 60: ba ngan va ke da duyet cua tung ban, gui qua ban-nay.json ----------
# May chu chi doc: bang ma Drive cua luot keo gan nhat (_ma.json do phong Tai Lieu Drive ghi) va so moc thoi gian cua rieng phan nay (_nhac.json).
# Khong di chuyen, doi ten hay xoa file nao. Tinh lai khi co luot keo moi, va moi gio mot lan (loi nhac "cho duyet qua 3 ngay" doi theo thoi gian).
NGAN = {'mt': None, 'luc': 0, 'ban': {}, 'ke': []}


def ngan_xem(now):
    """({ban: {'tep', 'nhac'}}, ke da duyet) theo luot keo Drive gan nhat. Chua keo lan nao thi rong."""
    from thienkhu import drive_nhac
    goc = os.path.join(KHO, tai_lieu.LUU_TRU, tai_lieu.DRIVE_GOC)
    try:
        mt = os.path.getmtime(os.path.join(goc, '_ma.json'))
    except OSError:
        NGAN.update(mt=None, luc=now, ban={}, ke=[])
        return NGAN['ban'], NGAN['ke']
    if mt == NGAN['mt'] and now - NGAN['luc'] < 3600:
        return NGAN['ban'], NGAN['ke']
    try:
        with open(os.path.join(goc, '_ma.json'), encoding='utf-8') as f:
            j = json.load(f)
        ma = {k: v for k, v in ((j.get('ma') if isinstance(j, dict) else None) or {}).items()
              if isinstance(k, str) and isinstance(v, list) and len(v) == 2 and all(isinstance(x, str) for x in v)}
    except (OSError, ValueError):
        return NGAN['ban'], NGAN['ke']               # dang ghi do hay hong: giu ket qua lan truoc, lan sau doc lai
    try:
        with open(os.path.join(goc, '_nhac.json'), encoding='utf-8') as f:
            cu = json.load(f)
        cu = cu if isinstance(cu, dict) else {}
    except (OSError, ValueError):
        cu = {}
    so, vd = drive_nhac.quet(ma, cu, int(now))
    if so != cu:
        try:
            _tt_viet(os.path.join(goc, '_nhac.json'), so)
        except OSError:
            logerr()
    ban, ke = drive_nhac.cua_ban(ma, so, vd, tai_lieu.chu_drive(KHO), tai_lieu.drive_chung, int(now))
    NGAN.update(mt=mt, luc=now, ban=ban, ke=ke)
    return ban, ke


def _phong_drive():
    return next((x for x in mc.phong.PHONG if isinstance(x, TaiLieuDrive)), None)


def _tran_drive():
    """Tran drive_chi_ban hien hanh, doc dung luat cua phong Drive (_chi_ban_cau_hinh): [] khong gioi han, None hong hay chua co phong Drive."""
    tl = _phong_drive()
    return tl._chi_ban_cau_hinh() if tl else None


# ---------- B36: ban co may da duyet (thu muc ban trong Nhan-vien dang chia se voi may da duyet), doc tep cau hinh Syncthing tren dia ----------
BDD = {'mt': None, 'ds': None}      # gio sua cua tep o lan doc duoc gan nhat; danh sach ban cua lan do


def ban_da_duyet():
    """Ten cac ban co may da duyet (mien.ban_co_may). Doc tep cau hinh Syncthing (khong can Syncthing dang chay), chi khi tep doi;
    tep vang, hong hay dang duoc ghi lai thi dung lan doc duoc gan nhat; chua doc duoc lan nao thi rong (khong them ban nao vao tran)."""
    try:
        mt = os.stat(ST_CFG).st_mtime_ns
        if mt != BDD['mt']:
            tm = [(os.path.expanduser(f.get('path', '')), len({d.get('id') for d in f.findall('device') if d.get('id')}))
                  for f in ET.parse(ST_CFG).getroot().findall('folder')]
            BDD.update(mt=mt, ds=mien.ban_co_may(tm, os.path.join(KHO, 'Nhan-vien'), (mc.doi_may.DOI_NGUOI,)))
    except (OSError, ET.ParseError):
        pass
    return list(BDD['ds'] or [])


# ---------- B36: ban da duyet may, may da gui ho ten, bang nhan su chua co dong cua ban: nguoi duyet mo trang xac nhan cua tai khoan me ----------
# May chu khong ghi gi len Google: chi mo trang (ung dung web Apps Script "chi minh toi") tren trinh duyet cua chinh no; nguoi duyet bam Ghi o do.
# Ho ten la du lieu khong tin: doc lai tu hop thu cua dung ban moi lan can, khong giu trong so, nhat ky hay chu cua muc (contracts/can-de-y-drive-dk.md).
DK = {'luc': 0.0, 'ds': []}


def _dk_cho(now):
    """({ban: (ho ten, Gmail chuan rut gon)}, {ban: 'bang' | [ban trung]}) cac ban cho ghi len bang nhan su (data-model muc 5) va cac ban khong
    duoc nut vi Gmail chuan trung mot dong co san ('bang') hay trung ban cho khac. Bang chua doc duoc lan nao thi khong ban nao (chieu dong)."""
    from thienkhu import drive_nhac
    ph = _phong_drive()
    dong = ph.bang_dong() if ph else None
    if dong is None:
        return {}, {}
    cho = {}
    for b in ban_da_duyet():
        if b.lower() == mc.doi_may.DOI_NGUOI.lower() or tai_lieu._gon_ten(b) in dong['ban']:
            continue
        h = hop_thu.may_nay_ho_ten(os.path.join(KHO, 'Nhan-vien', b, hop_thu.TEN), now)
        if h:
            cho[b] = (h, drive_nhac.gmail_rut_gon(drive_nhac.gmail_chuan(h)))
    trung = {}
    for b, (_h, g) in cho.items():
        khac = sorted(x for x, (_y, g2) in cho.items() if x != b and g2 == g)
        if g in dong['gmail']:
            trung[b] = 'bang'
        elif khac:
            trung[b] = khac
    return cho, trung


def _dk_trang():
    """Dia chi trang xac nhan (drive_bang_nhan_su.trang_ghi da kiem mau); '' khi chua co."""
    ph = _phong_drive()
    cf = ph.cau_hinh_bang() if ph else None
    return cf.get('trang_ghi') or '' if isinstance(cf, dict) else ''


def _dk_muc(now):
    cho, trung = _dk_cho(now)
    tg, ds = _dk_trang(), []
    for b in sorted(cho)[:8]:
        m = {'muc': 'vua', 'ma': 'drive-dk-' + b, 'text': 'Bàn %s đã gửi họ và tên để tạo thư mục Drive.' % b, 'ai': ''}
        t = trung.get(b)
        if t == 'bang':
            m['goi_y'] = ('Họ và tên bàn này ra cùng Gmail công ty với một dòng đã có trên bảng nhân sự, nên máy chủ không mở trang ghi. '
                          'Hỏi người dùng bàn này họ và tên đầy đủ rồi tự gõ dòng của bàn trên bảng nhân sự.')
        elif t:
            m['goi_y'] = ('Họ và tên bàn này ra cùng Gmail công ty với bàn %s, nên máy chủ chưa mở trang ghi cho bàn nào trong đó. '
                          'Hỏi người dùng các bàn đó họ và tên đầy đủ rồi tự gõ dòng của từng bàn trên bảng nhân sự.' % ', '.join(t))
        elif not tg:
            m['goi_y'] = ('Chưa có trang ghi bảng nhân sự. Việc của chủ (một lần): đưa Apps Script bản 7 lên tài khoản mẹ, triển khai thành ứng dụng web '
                          'chỉ mình tôi mở được, chép địa chỉ /exec vào cau-hinh.json ở khoá drive_bang_nhan_su.trang_ghi, rồi khởi động lại máy chủ.')
        else:
            m.update(goi_y='Bấm nút: máy chủ mở trang xác nhận của bảng nhân sự trên trình duyệt máy này. Xem đúng tên bàn và họ tên rồi bấm Ghi; '
                           'script tự tạo thư mục bàn và chia sẻ cho Gmail công ty của bàn.',
                     do={'do': 'drive_dk', 'ban': b}, nut='Mở trang ghi bảng')
        ds.append(m)
    return ds


def dk_can_de_y():
    """Muc Can de y "drive-dk", tinh lai nhieu nhat hai muoi giay mot lan (nhu gop y)."""
    now = time.time()
    if now - DK['luc'] > 20:
        try:
            DK['ds'] = _dk_muc(now)
        except Exception:
            logerr()
            DK['ds'] = []
        DK['luc'] = now
    return DK['ds']


def dk_act(b):
    """Lenh drive_dk: chi nhan ten ban; tinh lai dieu kien, doc lai ho ten tu hop thu cua dung ban do, mo trang xac nhan tren may chu."""
    ban = b.get('ban')
    if not isinstance(ban, str) or not mien.TEN_BAN.fullmatch(ban):
        return {'error': 'Không có bàn đó.'}
    cho, trung = _dk_cho(time.time())
    DK['luc'] = 0
    if ban not in cho or ban in trung:
        return {'error': 'Bàn %s không còn chờ ghi lên bảng nhân sự (bảng đã có dòng của bàn, họ tên vừa đổi hay trùng, hoặc máy chưa gửi họ tên). '
                         'Trang tự cập nhật sau ít giây.' % ban}
    tg = _dk_trang()
    if not tg:
        return {'error': 'Chưa có trang ghi bảng nhân sự (khoá drive_bang_nhan_su.trang_ghi trong cau-hinh.json).'}
    try:
        mc.so_sach.mo_trang(tg + '?' + urllib.parse.urlencode({'ban': ban, 'ho_ten': cho[ban][0]}))
    except Exception:
        logerr()
        return {'error': 'Máy chủ không mở được trình duyệt. Mở trình duyệt trên máy chủ rồi bấm lại.'}
    return {'msg': 'Đã mở trang xác nhận trên trình duyệt máy chủ. Xem đúng bàn %s và họ tên rồi bấm Ghi; lượt sau của script tự tạo thư mục và chia sẻ.' % ban}


def giao_dien_moi():
    """Cac ban duoc dung giao dien moi cua Ban Viec 60 (ten NFC): giao_dien_moi cua cau-hinh.json (danh sach ten la bat, nhu cu; hay doi tuong
    {ban: true | false}), cong cac ban co ten ro trong tran drive_chi_ban, tru ban ke toan va ban ghi ro tat (drive_nhac.giao_dien_moi_cho).
    Khong biet duoc ban ke toan thi khong bat ban nao nho tran. Ban khong co co van dung giao dien cu."""
    from thienkhu import drive_nhac
    v = dict(load_conf(CONF_KHO), **load_conf()).get('giao_dien_moi')
    try:
        kt = set(mc.so_sach.ban_ke_toan())
    except Exception:
        logerr()
        kt = None
    return drive_nhac.giao_dien_moi_cho(v, _tran_drive(), kt)


TMD = {'so': None, 'ban': {}}      # so cua phong Drive o lan doc duoc gan nhat (thu_muc_drive); ket qua thu_muc_drive cua luot tt_ghi gan nhat


def gmail_ban(ten_ban):
    """Spec 018: {'tt', 'ho_ten', 'gmail'} Gmail chuan cua mot ban, tu ho ten tren bang nhan su cua thu muc ban do (data-model muc 6).
    tt: 'co' | 'khong-chuan' (ho ten khong tao duoc Gmail chuan) | 'thieu-ho-ten' | 'chua-co-thu-muc'. Khong ghi so, khong ghi nhat ky."""
    from thienkhu import drive_nhac
    tm = (TMD.get('ban') or {}).get(ten_ban)
    if not tm:
        return {'tt': 'chua-co-thu-muc', 'ho_ten': '', 'gmail': ''}
    ph = next((x for x in mc.phong.PHONG if getattr(x, 'ma', '') == 'drive'), None)
    try:
        bang, trung = ph.ho_ten_va_trung() if ph else ({}, set())
        h = bang.get(tm['ten'])
    except Exception:
        logerr()
        h = None
    if not h:
        return {'tt': 'thieu-ho-ten', 'ho_ten': '', 'gmail': ''}
    if trung is None or ('ban', tm['ten']) in trung:      # spec 019: trung Gmail chuan voi dong khac (None: chua so duoc) thi khong gui Gmail
        return {'tt': 'khong-chuan', 'ho_ten': h, 'gmail': ''}
    g = drive_nhac.gmail_chuan(h)
    return {'tt': 'co' if g else 'khong-chuan', 'ho_ten': h, 'gmail': g}


def thu_muc_drive():
    """Ban 63: {ban: {'ma', 'ten'}} thu muc ban tren Drive cua tung ban, gui rieng cho dung ban do (khoa thu_muc_drive cua ban-nay.json).
    Chi doc so cua phong Drive (Luu-tru\\_Drive\\_so.json), khong doc Drive them, khong co Gmail. Tran drive_chi_ban doc dung luat cua phong Drive
    (_chi_ban_cau_hinh). Chua co so thi rong; so khong mo duoc (phong Drive dang thay so bang os.replace) thi dung lan doc duoc gan nhat, nhu
    ngan_xem; so mo duoc ma khong phai JSON thi rong va ghi loi ro chu (doc_json con bao so chua lay lai duoc)."""
    from thienkhu import drive_nhac
    p = os.path.join(KHO, tai_lieu.LUU_TRU, tai_lieu.DRIVE_GOC, tai_lieu.DRIVE_SO)
    if not os.path.isfile(p):
        TMD['so'] = None
        return {}
    try:
        so, nguon = gat.doc_json(p)              # so nho (cac nguon, ten ghim), doc lai moi luot ghi; hong ma co .bak thi lay .bak
        if nguon == 'hong':                      # mở được mà không phải JSON, không có .bak: bỏ khoá, ghi chữ rõ vào server.log
            try:                                 # (logerr chỉ ghi lỗi đang xử lý; không có ngoại lệ thì dòng ghi là "lỗi không rõ")
                raise ValueError('sổ %s hỏng, không có bản dự phòng: bỏ khoá thư mục Drive của các bàn' % tai_lieu.DRIVE_SO)
            except ValueError:
                logerr()
            TMD['so'] = None
            return {}
        TMD['so'] = so
    except OSError:
        pass                                     # dang bi thay: giu lan doc truoc, luot sau doc lai
    so = TMD['so']
    if so is None:
        return {}
    tran = _tran_drive()
    try:
        ban = [n for n in os.listdir(os.path.join(KHO, 'Nhan-vien')) if os.path.isdir(os.path.join(KHO, 'Nhan-vien', n))]
    except OSError:
        ban = []
    try:
        tay = tai_lieu.DRIVE_BAN() if tai_lieu.DRIVE_BAN else {}
    except Exception:
        tay = {}
    return drive_nhac.thu_muc_ban(so, ban, tay, tran)


def _tt_viet(p, j):
    gat.ghi_json(p, j, ma_hoa='utf-8', ensure_ascii=False)


def tt_ghi():
    snap = mc.web.snapshot(0)
    now = time.time()
    s = tt_cong_khai(snap, now)
    try:
        ngan, ke = ngan_xem(now)
        gd = giao_dien_moi()
    except Exception:
        logerr()
        ngan, ke, gd = {}, [], set()
    try:
        tmd = thu_muc_drive()
    except Exception:
        logerr()
        tmd = {}
    TMD['ban'] = tmd
    for u in snap.get('staff') or []:         # phan rieng: chi ghi vao hop thu da co cua ban do, doi gi thi ghi, khong thi hai phut mot lan
        hop = os.path.join(KHO, 'Nhan-vien', str(u.get('name') or ''), hop_thu.TEN)
        if not u.get('name') or not os.path.isdir(hop):
            continue
        r = tt_rieng(u, now)
        r['drive'] = dict(ngan.get(u['name']) or {'tep': [], 'nhac': []}, ke=ke)     # ban 60: file cua ban nay trong ba ngan, loi nhac, ke da duyet
        if unicodedata.normalize('NFC', u['name']) in gd:
            r['giao_dien'] = 'moi'
        try:
            if mc.claude_cap.cc_co(u['name']):
                r['claude_da_cap'] = True                 # spec 025: chỉ bàn người điều hành đã đánh dấu, không có dấu thì không có khoá
        except Exception:                                 # lỗi bất ngờ của sổ dấu: bàn này không có dấu, các khoá khác vẫn ghi
            logerr()
        if u['name'] in tmd:
            r['thu_muc_drive'] = dict(tmd[u['name']])      # ban 63: chi ma va ten thu muc cua chinh ban nay, khong co thi khong co khoa
            g = gmail_ban(u['name'])
            if g['tt'] in ('co', 'khong-chuan'):            # spec 018: ho ten va Gmail chuan cua chinh ban nay, khong co thi khong co khoa
                r['tai_khoan_google'] = {'ho_ten': g['ho_ten'], 'gmail': g['gmail']}
        k = re.sub(r'"(last|luc|lien_lac)": [0-9.e+]+', '', json.dumps(r, sort_keys=True, ensure_ascii=False))
        cu = TT_RIENG.get(u['name'])
        if cu and cu[0] == k and now - cu[1] < 120:
            continue
        try:
            _tt_viet(os.path.join(hop, 'ban-nay.json'), r)
            TT_RIENG[u['name']] = (k, now)
        except OSError:
            logerr()
    khoa = json.dumps({k: v for k, v in s.items() if k != 'luc'}, sort_keys=True, ensure_ascii=False)
    khoa = re.sub(r'"(lien_lac)": [0-9.e+]+', '', khoa)
    if khoa == TT['khoa'] and now - TT['luc'] < 120:   # khong doi gi thi hai phut moi ghi mot lan, de Tram biet may chu con song
        return False
    if not os.path.isdir(os.path.dirname(TT_FILE)):
        return False
    _tt_viet(TT_FILE, s)
    TT.update(khoa=khoa, luc=now)
    return True


def tt_loop():
    time.sleep(8)
    while True:
        try:
            tt_ghi()
        except Exception:
            logerr()
        time.sleep(20)
