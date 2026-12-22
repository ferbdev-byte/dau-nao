# -*- coding: utf-8 -*-
"""Các bàn: tài khoản Bàn Việc, góp ý, máy xin nối, bàn chạy Bàn Việc cũ, bản trạng thái gửi về máy nhân viên (trang-thai.json).
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (phần khác của máy chủ gọi theo tên phần: mc.ke_hoach.kh_tick)
from thienkhu import so_phat_hanh  # noqa: E402  (B26: sổ riêng bản đang phát hành, sổ lượt thử)
import hmac, secrets  # noqa: E402  (B36: so mã xác minh, sinh mã)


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
            tdk_dat_quyen(nguoi, quyen)                  # sổ trước tệp: sổ hỏng thì chưa ghi gì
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
        tdk_dat_quyen(nguoi, quyen)
        tai_khoan.doi(KHO, nguoi, now, quyen=quyen)
        emit('hub', 'Người điều hành đổi tài khoản Bàn Việc của %s thành tài khoản %s' % (nguoi, 'kế toán' if quyen else 'văn phòng'), owner=nguoi)
        return {'msg': ('Bàn %s giờ là tài khoản kế toán: Bàn Việc mở ra màn hình bỏ sổ sách cuối ngày.' if quyen else 'Bàn %s giờ là tài khoản văn phòng: Bàn Việc mở ra bàn làm việc.') % nguoi + ' Đang mở Bàn Việc thì phải đăng nhập lại.'}
    except OSError:
        logerr()
        return {'error': 'Không ghi được file tài khoản, xem server.log.'}
    except ValueError:
        logerr()
        return {'error': 'Sổ tự đăng ký của máy chủ hỏng nên chưa đổi tài khoản nào. Xem server.log.'}


def tk_xem(ten):
    """Phan tai khoan cua mot ban cho trang va may chu (tai_khoan.xem), voi quyen may chu tin. Moi cho doc quyen di qua day (B36 F1): ban tu dang ky
    chi co quyen nguoi dieu hanh cap tren trang (ghi trong so tu dang ky), khong tin khoa quyen trong tep tai khoan vi may do tu ghi duoc tep.
    So tu dang ky hong thi khong ban nao co quyen (chieu dong)."""
    tk = tai_khoan.xem(KHO, ten)
    try:
        r = tdk_so()['ban'].get(ten)
    except Exception:
        logerr()
        return dict(tk, quyen=[])
    if r is not None:
        tk['quyen'] = list(r.get('quyen') or []) if r.get('tt') == 'xong' else []
    return tk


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


BV_LEN = {}         # B137: số bản Bàn Việc mỗi bàn tự kể ở lượt trước
BV_LEN_FILE = os.path.join(LOG_DIR, 'ban-viec-len.json')    # B215: giữ BV_LEN qua lần khởi động lại; bàn tắt máy lúc máy chủ khởi động lại vẫn được ghi "đã lên"


def _bv_len_nap():
    if BV_LEN:
        return
    try:
        j = gat.doc_json(BV_LEN_FILE, mac_dinh={}, kiem=lambda j: isinstance(j, dict))[0] or {}
    except (OSError, TypeError):
        j = {}
    BV_LEN.update({k: v for k, v in j.items() if isinstance(k, str) and type(v) is int and 0 < v < 100000})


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
    ra, chan = [], tdk_chan()          # B36 F5: ban chua xac minh khong nhan tep lon (vuot co la tu khoa ban); xac minh xong thi cap nhat qua Chung
    them = mien.ban_thu_them(dict(load_conf(CONF_KHO), **load_conf()).get('ban_thu_them'), [d[0] for d in ds], mc.doi_may.DOI_NGUOI,
                             ban_thu) if ban_thu else []
    for ten in them:                   # B55: bàn thêm nhận ngay bản đang thử như bàn thử (cùng chỗ giữ, cùng kiểm mã băm), không chờ 24 giờ
        if ten in chan or luot.get('tt') == 'dang-mo' or (hop_thu.phieu_cap_nhat(KHO, ten) or {}).get('sha256') == luot.get('sha256'):
            continue
        if mc.phat_hanh.dat_lai(ten) == 'vua-dat':
            ra.append(ten)
            emit('sys', 'Bàn %s nhận Bàn Việc đang thử (%s) cùng bàn thử %s (ban_thu_them)' % (ten, mien.ban_chu(luot['ban']), ban_thu))
    for ten, agents, thay, ban_ke in ds:
        if ten in (mc.doi_may.DOI_NGUOI, ban_thu) or ten in them or ten in chan or not hop_thu.can_bu(agents, ph, now, thay, ban_ke or 0):
            continue
        try:
            if hop_thu.dat_ban_moi(KHO, ten, nguon, ph):
                ra.append(ten)
                emit('sys', 'Máy chủ đặt Bàn Việc %s vào hộp thư của bàn %s (đang chạy %s) để bàn đó tự lên bản mới' % (mien.ban_chu(ph['phien_ban']), ten, mien.ban_chu(ban_ke) if ban_ke else 'bản cũ'))
        except OSError:
            logerr()
    _bv_len_nap()
    truoc = dict(BV_LEN)
    for ten, agents, _, ban_ke in ds:  # B137: bàn vừa lên bản mới: một dòng nhật ký có số phút từ lúc phát hành, để biết bàn tự lên nhanh hay chậm
        if ten == mc.doi_may.DOI_NGUOI:      # đội máy chủ không dùng Bàn Việc
            continue
        cu = BV_LEN.get(ten)
        # B215b: may-nay đã cũ (máy tắt) thì lấy mốc từ nhịp trợ lý cuối, chỉ cho tăng: Bàn Việc thay bản ngay lúc khởi động (B83), trước khi kể bản cũ
        BV_LEN[ten] = ban_ke if isinstance(ban_ke, int) and ban_ke > 0 else max([cu or 0] + [a['tram'] for a in agents if type(a.get('tram')) is int and 0 < a['tram'] < 100000]) or cu
        if cu and BV_LEN[ten] and BV_LEN[ten] > cu:
            phut = int((now - ph['luc']) // 60) if ph and ph.get('phien_ban') == BV_LEN[ten] and isinstance(ph.get('luc'), (int, float)) else None
            emit('sys', 'Bàn %s đã lên Bàn Việc %s%s' % (ten, mien.ban_chu(BV_LEN[ten]), ', %d phút sau khi phát hành' % phut if phut is not None and phut >= 0 else ''))
    if BV_LEN != truoc:
        try:
            os.makedirs(os.path.dirname(BV_LEN_FILE), exist_ok=True)
            gat.ghi_json(BV_LEN_FILE, {k: v for k, v in BV_LEN.items() if v}, ma_hoa='utf-8')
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
        try:
            mc.video_dau.vd_dat_tat_ca()      # B138: video đi theo hộp thư như Tram.exe
        except Exception:
            logerr()
        time.sleep(60)


def may_loop():
    """B43: khong con Syncthing nen khong con may xin noi; vong nay chi xet so tu dang ky (ma xac minh, han) cua cac ban da co."""
    while True:
        try:
            tu_dang_ky()
        except Exception:
            logerr()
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


def dat_tim(drive, sach):
    """B57: file máy chủ thấy trước lượt mục lục sạch gần nhất (sach) thì trợ lý tìm được: thêm cờ tim cho Bàn Việc báo chặng "Tìm được"."""
    return dict(drive, tep=[dict(t, tim=1) if 0 < t.get('tu', 0) <= sach else t for t in drive.get('tep') or []])


def ngan_xem(now):
    """({ban: {'tep', 'nhac'}}, ke da duyet) theo luot keo Drive gan nhat. Chua keo lan nao thi rong."""
    from thienkhu import drive_nhac
    goc = os.path.join(KHO, tai_lieu.LUU_TRU, tai_lieu.DRIVE_GOC)
    try:
        mt = os.path.getmtime(os.path.join(goc, '_ma.json'))
    except OSError:
        NGAN.update(mt=None, luc=now, ban={}, ke=[], ma={}, thay={})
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
    chu = tai_lieu.chu_drive(KHO)
    ban, ke = drive_nhac.cua_ban(ma, so, vd, chu, tai_lieu.drive_chung, int(now))
    try:
        mc.nhat_ky_nhan.ghi_drive(ma, so, chu, now)         # B87: tệp máy chủ vừa thấy vào Nhật ký nhận
    except Exception:
        logerr()
    NGAN.update(mt=mt, luc=now, ban=ban, ke=ke, ma=ma, thay=so.get('thay') or {})     # B87: mã -> chỗ, để theo dõi từng tệp
    return ban, ke


def _phong_drive():
    return next((x for x in mc.phong.PHONG if isinstance(x, TaiLieuDrive)), None)


def _tran_drive():
    """Tran drive_chi_ban hien hanh, doc dung luat cua phong Drive (_chi_ban_cau_hinh): [] khong gioi han, None hong hay chua co phong Drive."""
    tl = _phong_drive()
    return tl._chi_ban_cau_hinh() if tl else None


# ---------- B36: ban co may da duyet ----------
def ban_da_duyet():
    """Ten cac ban co thu muc trong Nhan-vien (chi doc ten thu muc), sap theo ten. B43: khong con Syncthing nen may nhan vien khong tu tao
    thu muc o day duoc; thu muc ban chi do may chu hay chu tao. Bang nhan su (dong DU dung ma) van la cua chan thu hai cua tran Drive."""
    nv = os.path.join(KHO, 'Nhan-vien')
    try:
        ds = os.listdir(nv)
    except OSError:
        return []
    bo = mc.doi_may.DOI_NGUOI.lower()
    return sorted(n for n in ds if mien.TEN_BAN.fullmatch(n) and n.lower() != bo and os.path.isdir(os.path.join(nv, n)))


# ---------- B36: may nhan vien tu dang ky bang Gmail bls.<ten> (plan.md QD-10..15) ----------
# B43: may xin noi qua Syncthing da bo; ban moi se vao qua kenh moi (B44). Phan duoi chi xet cac ban da co trong so:
# ban chua xac minh chi co hop thu toi khi may doc duoc ma xac minh
# trong thu muc ban tren Drive (Apps Script tai khoan me chi chia se thu muc do cho dung Gmail). So chi giu ma bam; ma tho chi di qua
# dia chi trang ghi mo tren trinh duyet may chu, khong vao so, nhat ky hay trang. Ban chua xac minh nam trong tdk_chan(): khong vao muc luc,
# kho tri thuc, bao cao, hoi dap, keo Drive, so sach. Ghi so: chep, sua ban chep, thay mot lan (nguoi doc khong can khoa).
TDK_FILE = os.path.join(LOG_DIR, 'tu-dang-ky.json')
TDK = {'so': None}     # so cua lan doc/ghi gan nhat
TDK_KHOA = threading.RLock()                  # chi cho nguoi ghi (vong may_loop, lenh tren trang)
# Ma tho cua lan mo trang ghi gan nhat moi ban: chi trong bo nho tien trinh (khong vao so, nhat ky, trang), de mo lai trang ghi dung ma do (C7):
# trang ghi khong thay ma dang cho chua het han (C4). May chu khoi dong lai thi mat, lan mo sau sinh ma moi.
TDK_MA = {}


def tdk_so():
    """So tu dang ky {'v', 'ban': {ten: ...}, 'lich': [luc noi]} (plan.md QD-12). Tep hong khong co ban du phong thi bao loi (dung lai, khong coi la rong)."""
    if TDK['so'] is None:
        so, nguon = gat.doc_json(TDK_FILE, mac_dinh={'v': 1, 'ban': {}, 'lich': []},
                                 kiem=lambda j: isinstance(j, dict) and isinstance(j.get('ban'), dict) and isinstance(j.get('lich'), list))
        if nguon == 'hong':
            raise ValueError('sổ tự đăng ký hỏng, không có bản dự phòng: máy chủ ngừng tự nối')
        TDK['so'] = so
    return TDK['so']


def _tdk_luu(so):
    TDK['so'] = so
    os.makedirs(LOG_DIR, exist_ok=True)
    gat.ghi_json(TDK_FILE, so, bak=True, ma_hoa='utf-8')


def tdk_chan():
    """Ten cac ban tu dang ky chua xac minh (dang cho, bi khoa, cho dang ky lai)."""
    return {b for b, r in tdk_so()['ban'].items() if r.get('tt') != 'xong'}


def tdk_thu_muc():
    """{ban: {'ma', 'ten'}} thu muc tren Drive cua ban dang cho xac minh, lay tu bang nhan su (nguon cua cong ty), de Ban Viec tim ma xac minh."""
    ph = _phong_drive()
    ma = ph.ma_ban() if ph else {}
    return {b: {'ma': ma[b], 'ten': b} for b, r in tdk_so()['ban'].items() if r.get('tt') == 'cho' and isinstance(ma.get(b), str)}


def tdk_giao_dien():
    """Ban dang cho xac minh dung giao dien moi (lo Drive cua Ban Viec chi chay o giao dien moi)."""
    return {unicodedata.normalize('NFC', b) for b, r in tdk_so()['ban'].items() if r.get('tt') == 'cho'}


def _tdk_trang():
    ph = _phong_drive()
    cf = ph.cau_hinh_bang() if ph else None
    return (cf.get('trang_ghi') or '') if isinstance(cf, dict) else ''


def _tdk_mo_trang(u, r, now):
    """Sinh ma moi, mo trang ghi bang nhan su tren trinh duyet may chu (Apps Script ghi dong ban, cat ma, chia se thu muc cho Gmail)."""
    tg = _tdk_trang()
    if not tg or mc.nen.phien_nen():     # phien nen (session 0): cua so trinh duyet khong hien o dau, khong coi la da mo; Can de y bao
        return
    k = TDK_MA.get(u)
    if not k or (r.get('bam') and hashlib.sha256(k.encode()).hexdigest() != r['bam']):
        k = secrets.token_hex(16)
    try:
        mc.so_sach.mo_trang(tg + '?' + urllib.parse.urlencode({'ban': u, 'gmail': r['gmail'], 'ma': k}))
    except Exception as e:
        loai = type(e).__name__
        try:                # loi cua os.startfile mang ca dia chi (co ma): ghi loi khac, khong kem dia chi, de ma khong vao server.log hay Can de y
            raise RuntimeError('Không mở được trang ghi bảng nhân sự trên trình duyệt máy chủ (%s).' % loai) from None
        except RuntimeError:
            logerr()
        return
    TDK_MA[u] = k
    r.update(bam=hashlib.sha256(k.encode()).hexdigest(), mo=now, lan_mo=r.get('lan_mo', 0) + 1)


def _tdk_dong(u, r):
    """C7: bang nhan su doc SAU lan mo trang ghi gan nhat da co dong cua ban hay Gmail nay chua: True, False, None (chua doc lai, chua biet)."""
    from thienkhu import drive_nhac
    ph = _phong_drive()
    d = ph.bang_dong() if ph else None
    if not d or (d.get('luc') or 0) <= r.get('mo', 0):
        return None
    return tai_lieu._gon_ten(u) in d['ban'] or drive_nhac.gmail_rut_gon(r.get('gmail', '')) in d['gmail']


def _tdk_go(u, r, ly_do, now):
    """Khoa ban (khong tu dang ky lai duoc khi chua mo khoa). B43: may chu khong con Syncthing nen khong co may nao phai go. Khong xoa tep nao."""
    if r.get('tt') != 'khoa':
        r['truoc'] = r.get('tt')
    r.update(tt='khoa', ly_do=ly_do, luc_khoa=now, bam='')
    vi = {'nguoi': 'người điều hành khoá', 'sai': 'máy gửi sai mã xác minh %d lần' % mien.TDK_SAI,
          'het-han': 'quá %d ngày chưa xác minh được Gmail' % (mien.TDK_HAN // 86400), 'qua-co': 'thư mục bàn nhận quá cỡ cho phép khi chưa xác minh'}[ly_do]
    emit('device', 'Khoá bàn tự đăng ký %s (Gmail %s, máy “%s”): %s. Bàn không tự đăng ký lại được tới khi người điều hành mở khoá.'
         % (u, r['gmail'], r['may'][:7], vi), owner=u)


def _tdk_xong(u, r, now):
    r.update(tt='xong', bam='', luc_xong=now)
    TDK_MA.pop(u, None)
    emit('device', 'Bàn %s đã xác minh Gmail %s: máy “%s” thành bàn thường.' % (u, r['gmail'], r['may'][:7]), owner=u)


def _tdk_luot(so, now):
    ds = so['ban']
    for u, r in sorted(ds.items()):
        r.pop('go', None)                            # co 'con phai go khoi Syncthing' cua so truoc B43
        if r.get('tt') != 'cho':
            continue
        nha = os.path.join(KHO, 'Nhan-vien', u)
        if now - r['luc'] > mien.TDK_HAN:
            _tdk_go(u, r, 'het-han', now)
            continue
        x = hop_thu.may_nay_xac_minh(os.path.join(nha, hop_thu.TEN), now)
        h = hashlib.sha256(x.encode()).hexdigest() if x else ''
        if h and r.get('bam') and hmac.compare_digest(h, r['bam']):
            _tdk_xong(u, r, now)
            continue
        if h and h != r.get('sai_cuoi'):            # cung mot ma sai doc lai thi khong tinh them
            r.update(sai=r.get('sai', 0) + 1, sai_cuoi=h)
            if r['sai'] >= mien.TDK_SAI:
                _tdk_go(u, r, 'sai', now)
                continue
        if not r.get('bam') or (now - r.get('mo', 0) >= mien.TDK_XAC_NHAN and r.get('lan_mo', 1) < mien.TDK_MO_LAI and _tdk_dong(u, r) is False):
            _tdk_mo_trang(u, r, now)                 # C7: trang ghi da mo ma bang van chua co dong: mo lai dung ma do, co tran
    so['lich'] = [t for t in so['lich'] if 0 <= now - t < 86400]     # B43: khong con may xin noi qua Syncthing nen khong tu noi ban moi


def tu_dang_ky(now=None):
    """Mot luot (vong may_loop): ban dang cho xac minh (ma, han, so lan sai)."""
    now = now or time.time()
    with TDK_KHOA:
        so = json.loads(json.dumps(tdk_so()))
        try:
            _tdk_luot(so, now)
        finally:
            if so != TDK['so']:
                _tdk_luu(so)


def tdk_can_de_y(now=None):
    """Muc Can de y: ban dang cho xac minh, ban da xac minh (luon co nut khoa), ban bi khoa.
    Khong bao gio co ma hay ma bam."""
    now = time.time() if now is None else now
    try:
        ds = tdk_so()['ban']
    except Exception:
        logerr()
        return [{'muc': 'cao', 'ma': 'tdk-so', 'text': 'Sổ tự đăng ký của máy chủ hỏng: máy chủ ngừng tự nối máy mới.', 'ai': '',
                 'goi_y': 'Xem server.log.'}]
    ra = []
    tg = _tdk_trang()
    for u, r in sorted(ds.items()):
        tt, may = r.get('tt'), str(r.get('may', ''))[:7]
        if tt == 'cho':
            m = {'muc': 'vua', 'ma': 'tdk-' + u, 'ai': '', 'do': {'do': 'tdk_khoa', 'ban': u}, 'nut': 'Khoá bàn',
                 'text': 'Bàn %s tự đăng ký bằng Gmail %s từ máy “%s”, đang chờ xác minh Gmail.' % (u, r.get('gmail', ''), may),
                 'goi_y': 'Bàn chỉ nhận hộp thư, chưa vào phạm vi kéo Drive. Không phải người của công ty thì bấm Khoá bàn.'}
            co_dong = _tdk_dong(u, r) if r.get('bam') else None
            if co_dong and now - r.get('mo', 0) >= 2 * 3600:     # C6: script không đặt mã thì ghi lý do ở C3; máy chủ chỉ tới đó
                m['goi_y'] = ('Bảng nhân sự đã có dòng của bàn nhưng máy chưa gửi được mã xác minh. Xem ô C3 trang Cài đặt của bảng: script ghi lý do '
                              'chưa đặt mã (Gmail chưa tạo hay chưa có quyền, người khác thấy được thư mục bàn, chia sẻ bằng đường liên kết...). '
                              'Không phải người của công ty thì bấm Khoá bàn.')
            if r.get('bam') and r.get('lan_mo', 1) >= mien.TDK_MO_LAI and now - r.get('mo', 0) >= mien.TDK_XAC_NHAN and co_dong is False:
                m.update(muc='cao', text='Máy chủ đã mở trang ghi %d lần mà bảng nhân sự vẫn chưa có dòng của bàn %s (Gmail %s).' % (r['lan_mo'], u, r.get('gmail', '')),
                         goi_y='Trang ghi không chạy. Kiểm: trình duyệt mặc định của máy chủ đang đăng nhập tài khoản mẹ; Apps Script bản 7 đã duyệt (Cài đặt!B3) '
                               'và đang bật tự động; máy chủ không chạy nền lúc khởi động Windows. Sửa xong thì bấm Khoá bàn rồi Mở khoá để máy đăng ký lại.')
            if not r.get('bam'):
                m['goi_y'] = ('Chưa có trang ghi bảng nhân sự (khoá drive_bang_nhan_su.trang_ghi trong cau-hinh.json) nên chưa tạo được thư mục Drive của bàn. '
                              'Việc của chủ: đưa Apps Script bản 7 lên tài khoản mẹ, triển khai ứng dụng web, chép địa chỉ /exec vào khoá đó rồi khởi động lại máy chủ.'
                              if not tg else 'Máy chủ đang chạy nền (tự khởi động cùng Windows) nên không mở được trang ghi bảng nhân sự trên màn hình nào. '
                              'Đăng nhập Windows trên máy host rồi khởi động lại máy chủ trong phiên đó.' if mc.nen.phien_nen()
                              else 'Máy chủ chưa mở được trang ghi bảng nhân sự trên trình duyệt; lượt sau thử lại. Xem server.log.')
            ra.append(m)
        elif tt == 'xong':                           # F3: luon con cho go va khoa ban tu dang ky; qua bay ngay dau thi o muc nhe
            ra.append({'muc': 'vua' if now - r.get('luc_xong', 0) < mien.TDK_HAN else 'thap', 'ma': 'tdk-' + u, 'ai': '', 'do': {'do': 'tdk_khoa', 'ban': u},
                       'nut': 'Khoá bàn', 'text': 'Bàn %s tự đăng ký bằng Gmail %s (máy “%s”), đã xác minh Gmail: bàn thường.' % (u, r.get('gmail', ''), may),
                       'goi_y': 'Không phải người của công ty thì bấm Khoá bàn. Không xoá tệp nào.'})
        elif tt == 'khoa':
            ra.append({'muc': 'vua', 'ma': 'tdk-' + u, 'ai': '', 'do': {'do': 'tdk_mo', 'ban': u}, 'nut': 'Mở khoá',
                       'text': 'Bàn tự đăng ký %s (Gmail %s, máy “%s”) đang bị khoá.' % (u, r.get('gmail', ''), may),
                       'goi_y': 'Mở khoá: bàn đã xác minh thì thành bàn thường như trước; bàn chưa xác minh thì chờ máy báo lại rồi xác minh lại.'})
    return ra


def tdk_act(do, b):
    """Lenh tdk_khoa / tdk_mo tren trang: chi nhan ten mot ban da co trong so tu dang ky."""
    ban = b.get('ban')
    with TDK_KHOA:
        so = json.loads(json.dumps(tdk_so()))
        r = so['ban'].get(ban) if isinstance(ban, str) else None
        if not r:
            return {'error': 'Không có bàn tự đăng ký đó.'}
        now = time.time()
        try:
            if do == 'tdk_khoa':
                if r['tt'] == 'khoa':
                    return {'error': 'Bàn %s đang khoá rồi.' % ban}
                _tdk_go(ban, r, 'nguoi', now)
                msg = 'Đã khoá bàn %s. Máy đó không tự đăng ký lại được tới khi mở khoá.' % ban
            else:
                if r['tt'] != 'khoa':
                    return {'error': 'Bàn %s không bị khoá.' % ban}
                if r.get('truoc') == 'xong':
                    r['tt'] = 'xong'
                    msg = 'Đã mở khoá bàn %s.' % ban
                else:
                    r.update(tt='lai', sai=0)
                    msg = 'Đã mở khoá bàn %s. Máy đăng ký lại khi có kênh nối máy mới.' % ban
                r.pop('go', None)
                emit('device', 'Người điều hành mở khoá bàn tự đăng ký %s (Gmail %s)' % (ban, r['gmail']), owner=ban)
        except Exception:
            logerr()
            return {'error': 'Máy chủ không làm được việc này. Xem server.log.'}
        finally:
            if so != TDK['so']:
                _tdk_luu(so)
    return {'msg': msg}


def tdk_dat_quyen(ten, quyen):
    """Nguoi dieu hanh cap hay doi quyen tren trang (tk_cap, tk_quyen): ban tu dang ky giu quyen nay trong so cua may chu (tk_xem doc o day)."""
    with TDK_KHOA:
        so = json.loads(json.dumps(tdk_so()))
        if ten in so['ban'] and so['ban'][ten].get('quyen', []) != list(quyen):
            so['ban'][ten]['quyen'] = list(quyen)
            _tdk_luu(so)


# Gmail Drive ghi lan dau: ban chua co Gmail theo bang nhan su thi Gmail cong ty dau tien Ban Viec ke trong chan-doan-drive.json thanh Gmail
# dang ky cua ban (tai_khoan_google.gmail cua ban-nay.json); tu do ban chi nhan dung Gmail do. Khong bao gio thay Gmail da ghi; nguoi dieu hanh
# xac nhan tren trang. So: {ban: {'gmail', 'luc', 'xn'}}.
GDK_FILE = os.path.join(LOG_DIR, 'gmail-drive-ban.json')
GDK = {'so': None}
GDK_KHOA = threading.RLock()


def gdk_so():
    if GDK['so'] is None:
        so, nguon = gat.doc_json(GDK_FILE, mac_dinh={}, kiem=lambda j: isinstance(j, dict))
        if nguon == 'hong':
            raise ValueError('sổ Gmail Drive của bàn hỏng, không có bản dự phòng: máy chủ ngừng ghi Gmail lần đầu')
        GDK['so'] = so
    return GDK['so']


def _gdk_luu(so):
    os.makedirs(LOG_DIR, exist_ok=True)
    gat.ghi_json(GDK_FILE, so, bak=True, ma_hoa='utf-8')
    GDK['so'] = so


def gdk_gmail(ban, hop, now):
    """Gmail Drive đã ghi cho bàn; chưa ghi mà chẩn đoán Drive của bàn kể đúng một Gmail công ty hợp lệ thì ghi (chờ xác nhận) rồi trả; không thì ''."""
    with GDK_KHOA:
        r = gdk_so().get(ban)
        if r:
            return r['gmail']
        ds = hop_thu.gmail_drive(hop)
        if len(ds) != 1:                    # chưa thấy hay thấy hai Gmail công ty cùng lúc: không đoán
            return ''
        g = ds.pop()
        _gdk_luu(dict(gdk_so(), **{ban: {'gmail': g, 'luc': int(now), 'xn': False}}))
    emit('device', 'Bàn %s đăng nhập Google Drive bằng Gmail công ty: máy chủ ghi đây là Gmail của bàn, chờ người điều hành xác nhận' % ban, owner=ban)   # Gmail không vào nhật ký sự kiện (/api/state): chỉ ở Cần để ý
    return g


# ---------- B69: thư mục bàn trên Drive đã chia sẻ cho Gmail đăng ký của bàn chưa ----------
# Phòng Drive đọc quyền của các thư mục bàn cùng lượt đọc bảng nhân sự (chỉ đọc, chỉ trong bộ nhớ). Mỗi lượt ghi ban-nay.json máy chủ so Gmail
# đăng ký của bàn (theo bảng, ngoại lệ B55, Gmail Drive ghi lần đầu; bàn phụ theo bàn chính) với quyền đó. Thiếu thì lên Cần để ý màu đỏ.
CHIA_SE = {}     # {bàn chính: {'gmail', 'thu_muc', 'dong'}} các bàn đang thiếu quyền, của lượt ghi gần nhất


def chia_se(nguon, thu_muc, gmail):
    """True / False: Gmail có quyền sửa thư mục bàn không; None khi chưa biết (chưa có Gmail, thư mục hay lần đọc quyền)."""
    from thienkhu import drive_nhac
    ph = _phong_drive()
    q = ph.quyen_ban(thu_muc) if ph and thu_muc and gmail else None
    if q is None:
        CHIA_SE.pop(nguon, None)
        return None
    co = drive_nhac.gmail_rut_gon(gmail) in q
    if co:
        CHIA_SE.pop(nguon, None)
    else:
        d = ph.bang_dong()
        CHIA_SE[nguon] = {'gmail': gmail, 'thu_muc': thu_muc, 'dong': None if d is None else drive_nhac.gmail_rut_gon(gmail) in d['gmail']}
    return co


def drive_ban(ban):
    """Sáu nấc Drive của một bàn (bang_quan_ly.drive_nac) kèm biết của máy chủ về việc chia sẻ thư mục; bàn phụ theo bàn chính."""
    from thienkhu import bang_quan_ly
    nguon = cung_nguoi().get(ban, ban)
    return bang_quan_ly.drive_nac(hop_thu.chan_doan(os.path.join(KHO, 'Nhan-vien', ban, hop_thu.TEN)), False if nguon in CHIA_SE else None)


def cs_can_de_y():
    ra = []
    for b, r in sorted(CHIA_SE.items()):
        bang = 'Bảng nhân sự đã có Gmail này nhưng script chưa cấp quyền: xem cột Trạng thái của dòng %s.' % b if r['dong'] else (
            'Mở bảng nhân sự, điền Gmail này vào dòng %s; script sẽ chia sẻ thư mục.' % b)
        ra.append({'muc': 'cao', 'ma': 'chia-se-' + b, 'ai': '', 'do': {'do': 'mo_bang_ns'}, 'nut': 'Mở bảng nhân sự',
                   'text': 'Thư mục bàn %s trên Drive chưa chia sẻ cho %s, nên máy của bàn không thấy thư mục.' % (r['thu_muc'], r['gmail']),
                   'goi_y': bang + ' Bàn Việc đang báo người dùng chờ, không bảo họ thêm lối tắt.'})
    return ra


def mo_bang_ns():
    """Lệnh mo_bang_ns: mở bảng nhân sự (mã trong drive_bang_nhan_su) trên trình duyệt máy chủ."""
    ph = _phong_drive()
    cf = ph.cau_hinh_bang() if ph else None
    if not cf:
        return {'error': 'Chưa có bảng nhân sự trong cau-hinh.json (drive_bang_nhan_su).'}
    try:
        mc.so_sach.mo_trang('https://docs.google.com/spreadsheets/d/%s/edit' % cf['bang'])
    except Exception:
        logerr()
        return {'error': 'Không mở được trình duyệt trên máy chủ. Xem server.log.'}
    return {'msg': 'Đã mở bảng nhân sự trên máy chủ.'}


def gdk_can_de_y():
    try:
        so = gdk_so()
    except Exception:
        logerr()
        return [{'muc': 'cao', 'ma': 'gdk-so', 'text': 'Sổ Gmail Drive của bàn trên máy chủ hỏng: máy chủ ngừng ghi Gmail lần đầu.', 'ai': '', 'goi_y': 'Xem server.log.'}]
    return [{'muc': 'vua', 'ma': 'gdk-' + b, 'ai': '', 'do': {'do': 'gdk_ok', 'ban': b}, 'nut': 'Xác nhận',
             'text': 'Bàn %s đăng nhập Google Drive bằng %s. Máy chủ đã ghi đây là Gmail của bàn: từ nay bàn chỉ nhận đúng Gmail này.' % (b, r['gmail']),
             'goi_y': 'Đúng người ngồi bàn thì bấm Xác nhận. Sai thì ghi họ và tên đúng của người đó vào bảng nhân sự: Gmail theo bảng được dùng thay.'}
            for b, r in sorted(so.items()) if not r.get('xn')]


def cg_can_de_y(now=None):
    """B63: bàn nào bấm Gọi người điều hành ở màn Chuẩn bị máy (_hop-thu/can-giup.json, đọc qua hop_thu.can_giup) thì lên Cần để ý, kèm câu
    máy đang hiện và câu Bàn Việc đang thấy. Chữ từ máy nhân viên là dữ liệu: đã lọc, cắt ngắn."""
    now = time.time() if now is None else now
    nv = os.path.join(KHO, 'Nhan-vien')
    try:
        ds = sorted(n for n in os.listdir(nv) if mien.TEN_BAN.fullmatch(n))
    except OSError:
        return []
    ra = []
    for b in ds:
        j = hop_thu.can_giup(os.path.join(nv, b, hop_thu.TEN), now)
        if not j:
            continue
        thieu = {'drive': 'Google Drive', 'claude': 'trợ lý', 'thu-bo': 'bỏ thử một file', 'phien': 'đăng nhập'}
        ra.append({'muc': 'vua', 'ma': 'can-giup-' + b, 'ai': '',
                   'text': 'Bàn %s cần giúp ở màn Chuẩn bị máy (%s).%s%s' % (b, ', '.join(thieu[x] for x in j['thieu']) or 'chưa rõ bước',
                                                                         (' Máy báo: ' + j['cau']) if j['cau'] else '', (' ' + j['thay']) if j['thay'] else ''),
                   'goi_y': 'Xem chẩn đoán đầy đủ trong Nhan-vien\\%s\\_hop-thu\\chan-doan-drive.json (gốc Drive đã thử, lý do loại).' % b})
    return ra


def gdk_act(b):
    """Lenh gdk_ok tren trang: chi nhan ten mot ban da co trong so Gmail Drive."""
    ban = b.get('ban')
    with GDK_KHOA:
        so = json.loads(json.dumps(gdk_so()))
        r = so.get(ban) if isinstance(ban, str) else None
        if not r:
            return {'error': 'Không có bàn đó trong sổ Gmail Drive.'}
        if r.get('xn'):
            return {'error': 'Gmail của bàn %s đã xác nhận rồi.' % ban}
        r['xn'] = True
        _gdk_luu(so)
    emit('device', 'Người điều hành xác nhận Gmail Drive của bàn %s' % ban, owner=ban)
    from thienkhu import drive_nhac
    ph = _phong_drive()
    d = ph.bang_dong() if ph else None
    them = ' Bảng nhân sự chưa có Gmail này: điền vào dòng %s để công ty chia sẻ thư mục bàn.' % ban \
        if d is not None and drive_nhac.gmail_rut_gon(r['gmail']) not in d['gmail'] else ''     # B69: không im lặng khi bảng chưa có Gmail
    return {'msg': 'Đã xác nhận Gmail %s của bàn %s.%s' % (r['gmail'], ban, them)}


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


def gmail_ngoai_le(ten_ban):
    """B55: Gmail ngoại lệ luật bls. của bàn này theo drive_ngoai_le trong cau-hinh.json (đọc lại mỗi lần), hay ''."""
    from thienkhu import drive_nhac
    return drive_nhac.gmail_ngoai_le(dict(load_conf(CONF_KHO), **load_conf()).get('drive_ngoai_le'), ten_ban)


def cung_nguoi():
    """B63: {bàn phụ: bàn chính} theo khoá cung_nguoi của cau-hinh.json (đọc lại mỗi lần, đã lọc ở mien.cung_nguoi)."""
    try:
        return mien.cung_nguoi(dict(load_conf(CONF_KHO), **load_conf()).get('cung_nguoi'))
    except Exception:
        logerr()
        return {}


def gmail_ban(ten_ban):
    """Spec 018: {'tt', 'ho_ten', 'gmail'} Gmail chuan cua mot ban, tu ho ten tren bang nhan su cua thu muc ban do (data-model muc 6).
    tt: 'co' | 'khong-chuan' (ho ten khong tao duoc Gmail chuan) | 'thieu-ho-ten' | 'chua-co-thu-muc'. Khong ghi so, khong ghi nhat ky.
    B55: ban co Gmail ngoai le (drive_ngoai_le) thi Gmail do thay Gmail chuan, tt 'co'."""
    g, ng = _gmail_bang(ten_ban), gmail_ngoai_le(ten_ban)
    return dict(g, tt='co', gmail=ng) if ng else g


def _gmail_bang(ten_ban):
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
    try:                                       # B36: ban tu dang ky dang cho xac minh: thu muc tu bang nhan su, giao dien moi; khong ke da duyet
        chan = tdk_chan()
        gd = gd | tdk_giao_dien()
        tmd = dict(tmd, **tdk_thu_muc())
    except Exception:
        logerr()
        chan = None
    TMD['ban'] = tmd
    try:
        so_pb = mc.duyet.phien_ban.doc(KHO)        # B35: kết quả duyệt của từng tệp và danh sách chờ duyệt đọc từ sổ phiên bản
    except Exception:
        logerr()
        so_pb = {'v': 1, 'tep': {}}
    cung = cung_nguoi()
    for u in snap.get('staff') or []:         # phan rieng: chi ghi vao hop thu da co cua ban do, doi gi thi ghi, khong thi hai phut mot lan
        hop = os.path.join(KHO, 'Nhan-vien', str(u.get('name') or ''), hop_thu.TEN)
        if not u.get('name') or not os.path.isdir(hop):
            continue
        r = tt_rieng(u, now)
        nguon = cung.get(u['name'], u['name'])        # B63: bàn phụ dùng chung thư mục Drive, file, hàng chờ duyệt, Gmail của bàn chính
        if nguon != u['name']:
            r['cung_nguoi'] = nguon
        r['drive'] = dict(ngan.get(nguon) or {'tep': [], 'nhac': []}, ke=[] if chan is None or u['name'] in chan or nguon in chan else ke)     # ban 60: file cua ban nay trong ba ngan, loi nhac, ke da duyet
        try:
            r['drive'] = mc.duyet.dv_kq(r['drive'], so_pb)            # B35: kq = quyết định cuối của bản mới nhất (đã duyệt / trả lại + lý do)
            r['drive'] = dat_tim(r['drive'], mc.tai_lieu.TL_VONG['sach'])
            if chan is not None and nguon not in chan and u['name'] not in chan:     # B36: bàn chưa xác minh không bao giờ nhận danh sách chờ duyệt
                mc.duyet.dv_ghi_rieng(u['name'], now, ngan, so_pb, nguon)    # B35: duyet.json chỉ cho bàn có quyền
        except Exception:
            logerr()
        if {unicodedata.normalize('NFC', u['name']), unicodedata.normalize('NFC', nguon)} & gd:
            r['giao_dien'] = 'moi'     # B68: bàn phụ (cung_nguoi) dùng thư mục Drive của bàn chính thì cũng chạy luồng Drive như bàn chính
        try:
            if mc.claude_cap.cc_co(u['name']):
                r['claude_da_cap'] = True                 # spec 025: chỉ bàn người điều hành đã đánh dấu, không có dấu thì không có khoá
        except Exception:                                 # lỗi bất ngờ của sổ dấu: bàn này không có dấu, các khoá khác vẫn ghi
            logerr()
        if nguon in tmd:
            r['thu_muc_drive'] = dict(tmd[nguon])      # ban 63: chi ma va ten thu muc cua chinh ban nay (B63: ban phu: cua ban chinh)
            g = gmail_ban(nguon)
            if g['tt'] in ('co', 'khong-chuan'):            # spec 018: ho ten va Gmail chuan cua chinh ban nay, khong co thi khong co khoa
                r['tai_khoan_google'] = {'ho_ten': g['ho_ten'], 'gmail': g['gmail']}
        tg = r.get('tai_khoan_google') or {}
        if not tg.get('gmail'):                             # chưa có Gmail theo bảng: Gmail ngoại lệ (B55), không thì Gmail Drive ghi lần đầu (gdk_gmail)
            try:
                gm = gmail_ngoai_le(nguon) or gdk_gmail(nguon, os.path.join(KHO, 'Nhan-vien', nguon, hop_thu.TEN), now)
                if gm:
                    r['tai_khoan_google'] = {'ho_ten': tg.get('ho_ten', ''), 'gmail': gm}
            except Exception:
                logerr()
        try:
            dg = mc.phong.SEO_MAP.danh_gia()
            if dg:
                r['danh_gia'] = dg                         # B146: link viết đánh giá Google và lời nhắn mẫu, nhân viên tự chép gửi khách
        except Exception:
            logerr()
        try:
            cs = chia_se(nguon, (r.get('thu_muc_drive') or {}).get('ten'), (r.get('tai_khoan_google') or {}).get('gmail'))
            if cs is not None:
                r['thu_muc_drive']['chia_se'] = cs          # B69: False là Gmail đăng ký của bàn chưa có quyền sửa thư mục bàn trên Drive
        except Exception:
            logerr()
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
