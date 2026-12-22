# -*- coding: utf-8 -*-
"""Tài liệu: mục lục, phiếu xin tài liệu qua hộp thư, đặt tên và xếp tài liệu, chốt ngày, xin theo link Drive; các vòng tài liệu.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (phần khác của máy chủ gọi theo tên phần: mc.ke_hoach.kh_tick)

# ---------- Quay lay tai lieu: nhan vien noi mot cau, may chu dua dung file ve thu muc cua ho ----------
# Trung tam ghi them hai thu vao thu muc nhan vien: cau tra loi trong _hop-thu\tra, va ban chep tai lieu trong Tai-lieu-nhan.
# Tai lieu chung va cua chinh nguoi xin thi dua thang; cua nguoi khac thi cho chu duyet tren trang. Moi lan lay deu vao so cai.
TL_DB = os.path.join(LOG_DIR, 'muc-luc.db')
from thienkhu import ocr as _ocr  # noqa: E402
# Chữ OCR nhớ trên đĩa theo nội dung tệp (thienkhu/ocr.py): bản scan chỉ OCR một lần dù nằm ở kho, ở sổ phiên bản hay được hỏi lại nhiều lần.
_ocr.NHO = os.path.join(KHO, tai_lieu.LUU_TRU, '_Drive-ban', 'ocr-nho')
_ocr.NHO_KIN = TL_DB + '-ocr'                  # chữ OCR của tài liệu sao lưu không chép (kho mật, tên giống bí mật): khớp luật bỏ muc-luc.db*, không nơi nào chép
_ocr.KIN = lambda p: mc.sao_luu.kin_ocr(p)     # tệp nào thuộc loại đó: cùng luật với bản chụp sổ mục lục (may_chu/sao_luu.py)


def tl_phan_quyen():
    """phan_quyen trong cau-hinh.json, đọc lại mỗi lần (sửa là có hiệu lực): {"<bàn>": "*" | ["Hợp đồng", "Chứng từ", ...]}."""
    v = dict(load_conf(CONF_KHO), **load_conf()).get('phan_quyen')
    return v if isinstance(v, dict) else {}


tai_lieu.PHAN_QUYEN = tl_phan_quyen
_SEP = {'luc': 0, 'ban': frozenset(), 'cn': {}}


def tl_khong_xin(sd, n):
    """B199 (chủ chốt 22/12 09:39): bàn lấy file người khác không cần xin. Khoá lay_file_khong_xin của cau-hinh.json: danh sách tên bàn
    hay họ tên trong sơ đồ người (họ tên thì gồm mọi bàn của người đó, kể cả bàn gắn sau). Chưa đặt khoá thì là người quyền cao nhất."""
    ds = dict(load_conf(CONF_KHO), **load_conf()).get('lay_file_khong_xin')
    if not isinstance(ds, list):
        return frozenset(n(b) for p in sd['nguoi'] if p['quyen'] == 'cao-nhat' for b in p['ban'])
    ten = {n(x) for x in ds if isinstance(x, str) and x.strip()}
    return frozenset(ten | {n(b) for p in sd['nguoi'] if n(p['ten']) in ten for b in p['ban']})


def _sep_nap():
    """Sơ đồ người, cung_nguoi và nhóm không cần xin nhớ 30 giây: quyen() hỏi mỗi dòng sổ. Đọc hỏng thì giữ bản cũ tới lần sau."""
    from thienkhu import giao_nguoi as _gn
    now = time.time()
    if now - _SEP['luc'] > 30:
        _SEP['luc'] = now
        try:
            try:        # chỉ đọc: giao_nguoi.so_do() chép sơ đồ mẫu vào kho khi chưa có, xét quyền không được tạo tệp
                j, _ = gat.doc_json(mc.giao_nguoi.GN_SO_DO)
            except OSError:
                j = None
            _SEP.update(cn=mc.ban.cung_nguoi(), ban=tl_khong_xin(_gn.doc_so_do(j), _gn._n))
        except Exception:
            logerr()
    return _gn._n


def tl_sep(ban):
    """B199: bàn thuộc nhóm lấy file không cần xin (tl_khong_xin; bàn phụ theo bàn chính)."""
    n = _sep_nap()
    return bool(({n(ban), n(_SEP['cn'].get(ban, ''))} - {''}) & _SEP['ban'])


def tl_chinh(ban):
    """B199: bàn chính của người ngồi bàn này (cung_nguoi), không có thì chính nó."""
    _sep_nap()
    return _SEP['cn'].get(ban, ban)


tai_lieu.SEP, tai_lieu.CHINH = tl_sep, tl_chinh
tai_lieu.DRIVE_BAN = lambda: dict(load_conf(CONF_KHO), **load_conf()).get('drive_ban') or {}     # thư mục con trên Drive -> bàn, khi tên khác tên bàn
tai_lieu.DRIVE_CHUNG = lambda: dict(load_conf(CONF_KHO), **load_conf()).get('drive_chung') or []  # thư mục con chung của công ty: mọi bàn thấy
_TC = [None, {}]
from thienkhu import nhat_ky_nhan as _nkn  # noqa: E402  (B122: một chữ lý do cho cả trang và nhật ký)
from thienkhu import su_dung, so_lay  # noqa: E402  (B124: nhật ký sử dụng Bàn Việc)
TD_FILE = os.path.join(LOG_DIR, 'tu-duyet.jsonl')     # B122: mỗi tệp máy tự duyệt một dòng (mã sổ, bàn, mục; không có tên giấy tờ)


def tl_tu_duyet_ban():
    """B122: bàn trong khoá tu_duyet_ban của cau-hinh.json (bàn sếp), cộng bàn phụ và bàn chính cùng người (cung_nguoi). Không đặt: rỗng."""
    v = dict(load_conf(CONF_KHO), **load_conf()).get('tu_duyet_ban')
    ds = {x for x in v if isinstance(x, str) and x} if isinstance(v, list) else set()
    cn = mc.ban.cung_nguoi()
    return ds | {p for p, c in cn.items() if c in ds} | {cn[b] for b in ds if b in cn}


def tl_tu_duyet(now=None):
    """B122 (luật chủ 17/12): giấy tờ nhạy cảm bàn sếp đẩy lên Drive không vào Chờ duyệt; mỗi tệp một dòng nhật ký, sự kiện chỉ có số đếm."""
    now = time.time() if now is None else now
    ra = tai_lieu.tu_duyet(TL_DB, tl_tu_duyet_ban(), now)
    for i, ban, loai in ra:
        try:
            gat.noi_dong(TD_FILE, json.dumps({'luc': int(now), 'id': i, 'ban': ban, 'muc': loai, 'ly': _nkn.TU_DUYET}, ensure_ascii=False), ma_hoa='utf-8')
        except OSError:
            logerr()
    if ra:
        TL.update(tai_lieu.thong_ke(TL_DB))
    for ban in sorted({b for _i, b, _l in ra}):
        emit('doc', '%s: %d giấy tờ nhạy cảm của bàn %s' % (_nkn.TU_DUYET, sum(1 for _i, b, _l in ra if b == ban), ban), owner=ban)
    return len(ra)


def tl_danh_muc():
    """B41: mã loại -> tên đầy đủ, từ bảng tên chuẩn B52 (một nguồn, kho_ky_nang.doc_ten_chuan); chỉ đọc lại khi tệp đổi, vì mỗi file quét đều hỏi."""
    from thienkhu import kho_ky_nang as kkn
    goc = mc.ky_nang_tt.KN_GOC
    try:
        moc = os.stat(os.path.join(goc, kkn.TEN_CHUAN)).st_mtime_ns
    except OSError:
        moc = 0
    if _TC[0] != moc:
        _TC[:] = [moc, {x['ma']: x['ten'] for x in kkn.doc_ten_chuan(goc)['loai']}]
    return _TC[1]


tai_lieu.DANH_MUC = tl_danh_muc


def tl_drive_ghim():
    """Bảng tên ghim theo mã thư mục Drive của phòng Tài Liệu Drive (None khi phòng chưa chạy): chủ của file Drive tính theo tên ghim."""
    ph = next((x for x in mc.phong.PHONG if x.ma == 'drive'), None)
    return ph.ghim() if ph else None


tai_lieu.DRIVE_GHIM = tl_drive_ghim

# ---------- B72: ô tìm tự học từ cách dùng (thienkhu/hoc_tim.py) ----------
from thienkhu import hoc_tim  # noqa: E402
TL_HOC = TL_DB + '-hoc'       # sổ học: nhật ký tìm, từ cùng nghĩa. Tên khớp luật bỏ muc-luc.db* của sao lưu (như _ocr.NHO_KIN): câu tìm không rời máy chủ
HOC_BAT = str(conf('hoc_tim', 'DAUNAO_HOC_TIM', '1')) != '0'   # tắt thì tìm như trước B72: không nhật ký, không từ cùng nghĩa, không xếp theo mức dùng
HOC_NHO = {'luc': 0.0, 'kq': {}}


def hoc_lan():
    """Một ứng viên từ cùng nghĩa phải lặp bao nhiêu lần mới được dùng: hoc_tim_lan trong cau-hinh.json, đọc lại mỗi lần; không đặt thì hoc_tim.LAN."""
    return dict(load_conf(CONF_KHO), **load_conf()).get('hoc_tim_lan') or hoc_tim.LAN


tai_lieu.HOC = hoc_tim.So(TL_HOC, lan=hoc_lan, bao=logerr) if HOC_BAT else None     # tạo đối tượng không đụng đĩa; sổ chỉ mở khi có người tìm


def hoc_xem(now=None):
    """Cho màn Tài liệu (/api/state hoc_tim, chỉ gửi cho người đã vào trang điều hành): các cặp từ cùng nghĩa ('tu': ứng viên chờ duyệt trước),
    câu tìm không ra nhiều nhất trong 7 và 30 ngày ('khong_ra'), ngưỡng số lần ('nguong'). Tắt phần học thì {}. Nhớ 20 giây; lệnh trên trang làm mới ngay."""
    h, now = tai_lieu.HOC, time.time() if now is None else now
    if not h:
        return {}
    if now - HOC_NHO['luc'] > 20:
        HOC_NHO.update(luc=now, kq={'tu': h.cap(), 'khong_ra': {'7': h.khong_ra(7), '30': h.khong_ra(30)}, 'nguong': hoc_lan()})
    return HOC_NHO['kq']


SD_NHO = {'luc': 0.0, 'kq': {}}


def tl_su_dung(now=None):
    """B124: thẻ Sử dụng Bàn Việc hôm nay (/api/state su_dung, chỉ gửi cho người đã vào trang điều hành): theo bàn, số lần tìm, tìm không ra,
    tìm ra mà không mở, tệp mở hay được giao nhiều nhất, màn đã mở. Gộp sổ sử dụng (ô Tìm, màn), sổ học (Xin tài liệu, trợ lý) và sổ lấy. Nhớ 30 giây."""
    now = time.time() if now is None else now
    if now - SD_NHO['luc'] <= 30 and now >= SD_NHO['luc']:
        return SD_NHO['kq']
    dau = time.mktime(time.localtime(now)[:3] + (0, 0, 0, 0, 0, -1))
    nk = tai_lieu.HOC.nk_khoang(dau, now, ('ban', 'hoi')) if tai_lieu.HOC else []
    giao = [x for x in mc.duyet.sl_ds() if dau <= x.get('luc', 0) <= now]
    kq = dict(su_dung.tong_hop(su_dung.doc(LOG_DIR, dau, now), nk, giao, che=lambda t: so_lay.che(t, mc.duyet._nhay)), luc=int(now))
    SD_NHO.update(luc=now, kq=kq)
    return kq


def hoc_tim_trang(q, bac, ds, chac):
    """Người điều hành tìm trên trang: xếp theo mức dùng (kết quả chắc giữ nguyên) và ghi nhật ký. Trả về ds."""
    h = tai_lieu.HOC
    if h:
        ds = ds if chac else h.xep(q, ds)
        h.ghi('', 'trang', q, bac, [d['id'] for d in ds])
        HOC_NHO['luc'] = 0.0
    return ds


def hoc_act(do, b):
    """Lệnh của bảng từ cùng nghĩa trên trang điều hành: dn_them (thêm một cặp), dn_duyet (duyệt một ứng viên), dn_xoa (bỏ một cặp)."""
    h = tai_lieu.HOC
    if not h:
        return {'error': 'Phần tự học của ô tìm đang tắt trên máy chủ.'}
    a, b2 = str(b.get('a', ''))[:80], str(b.get('b', ''))[:80]
    HOC_NHO['luc'] = 0.0
    if do == 'dn_them':
        try:
            ok = h.them(a, b2)
        except ValueError as e:
            return {'error': str(e)}
        return {'msg': 'Đã thêm. Từ giờ gõ cách gọi nào máy cũng tìm cả hai.'} if ok else {'error': 'Máy chủ chưa ghi được. Bấm lại sau ít phút.'}
    if do == 'dn_duyet':
        return {'msg': 'Đã duyệt. Từ giờ gõ cách gọi nào máy cũng tìm cả hai.'} if h.duyet(a, b2) else {'error': 'Không còn cặp từ đó.'}
    return {'msg': 'Đã xoá. Máy sẽ không tự học lại cặp này.'} if h.xoa(a, b2) else {'error': 'Không còn cặp từ đó.'}


def hoc_dong_bao_cao(now):
    """Dòng cho báo cáo sáng: số lần tìm tài liệu không ra trong 24 giờ qua; không có lần nào (hay phần học tắt) thì chuỗi rỗng."""
    n = tai_lieu.HOC.dem_khong_ra(now - 86400, now) if tai_lieu.HOC else 0
    return 'Trong 24 giờ qua có %d lần tìm tài liệu không ra kết quả. Xem ở màn Tài liệu, thẻ Tìm không ra và từ cùng nghĩa.' % n if n else ''


TL_CHO_FILE = os.path.join(LOG_DIR, 'xin-tai-lieu.json')
tl_lock = threading.Lock()
TL_CHO = {}
TL = {'tong': 0, 'quet': 0}
CHOT_AT = hhmm('gio_chot_ngay', '19:00')       # sau gio nay cua mot ngay lam viec: xu ly het file cua ngay roi chot
TL_CHOT_FILE = os.path.join(LOG_DIR, 'chot-ngay.json')
TL_CHOT = {}                     # nạp trong tl_nap (sau khi máy chủ giữ cổng): nạp mô-đun không đọc, không ghi gì
TL_HONG = {}
TL_DEM, TL_BAO = {}, {}          # nguoi -> cac lan lay trong mot gio gan day; lan bao chu gan nhat
TL_GAN = str(conf('dat_ten_tai_lieu', 'DAUNAO_DAT_TEN', '1')) != '0'   # tat thi so van tim duoc theo ten file va chu ben trong
TL_XEP = str(conf('xep_tai_lieu', 'DAUNAO_XEP_TAI_LIEU', '1')) != '0'   # chep ban sao tai lieu da co ten vao Luu-tru theo muc


def tl_luu():
    try:
        gat.ghi_json(TL_CHO_FILE, TL_CHO, bak=True, ma_hoa='utf-8', ensure_ascii=False, indent=1)
    except OSError:
        logerr()


def tl_nap():
    try:
        j, _ = gat.doc_json(TL_CHO_FILE)
        if isinstance(j, dict):
            TL_CHO.update({k: v for k, v in j.items() if isinstance(v, dict)})
    except OSError:
        pass
    try:
        j, _ = gat.doc_json(TL_CHOT_FILE)
        if isinstance(j, dict):
            TL_CHOT.update(j)
    except OSError:
        pass


def tl_quet(han=None):
    thay, mat, tong, cho = tai_lieu.quet(KHO, TL_DB, han, mc.ban.tdk_chan())     # B36: bàn tự đăng ký chưa xác minh không vào mục lục
    TL.update(tong=tong, quet=time.time())
    TL_VONG['cho_doc'] = cho
    return thay, mat, tong


TL_HAN, TL_NGHI = 20, 60    # giây đọc tối đa mỗi lượt sổ mục lục (phiếu xin không phải chờ lâu); giây nghỉ giữa hai lượt khi không còn file chờ đọc
TL_VONG = {'cho_doc': 0, 'tri': 0.0, 'sach': 0.0}   # số file lượt quét vừa rồi để lại vì hết giờ đọc; lần cuối cập nhật chỉ mục tri thức và báo cáo điều hành


def tl_luot(now=None):
    """Một lượt sổ mục lục, khi tới lượt: lượt trước còn file chờ đọc thì chạy liền (vẫn tối đa TL_HAN giây đọc), không thì cách TL_NGHI giây.
    Lần đầu kéo cả Drive công ty về có thể có hàng chục nghìn file: nghỉ 60 giây giữa các lượt thì 100.000 file mất cả chục giờ (B33a).
    Chỉ mục tri thức và báo cáo điều hành giữ nhịp TL_NGHI dù sổ chạy liền: mỗi lần chúng đọc lại cả sổ phiên bản. Trả về True khi vừa chạy."""
    now = time.time() if now is None else now
    lien = bool(TL_VONG['cho_doc'])
    if not lien and now - TL['quet'] <= TL_NGHI:
        return False
    moc = TL_VONG['sach'] or TL_VONG.setdefault('dau', now)     # B72: lượt gần nhất đọc hết hàng; máy chủ vừa chạy thì tính từ lượt đầu
    tl_quet(TL_HAN)
    if not TL_VONG['cho_doc']:
        TL_VONG['sach'] = now            # B57: file có trên đĩa trước lúc lượt này bắt đầu đã vào mục lục (Bàn Việc báo chặng "Tìm được")
    TL.update(tai_lieu.thong_ke(TL_DB))
    TL['tre'] = round(now - moc)         # B72: file vào kho ngay sau mốc đó đã chờ từng này giây mới tìm được (số đo thật, lên trang)
    if mc.tro_ly.tri_thuc_bat() and (not lien or now - TL_VONG['tri'] > TL_NGHI):     # chi muc tri thuc: phien ban Drive moi hay doi cua luot keo vua roi, moi luot toi da vai giay
        TL_VONG['tri'] = now
        mc.tro_ly.chi_muc.cap_nhat(KHO)
        mc.tro_ly.dieu_hanh.cap_nhat(KHO, TL_DB, mc.tro_ly.BO)   # bao cao dieu hanh: chi lap lai khi du lieu doi
    return True


TL_LINK = {}          # ma phieu -> luc may chu thay lan dau mot phieu xin theo link Drive con dang cho lay file ve
LINK_CHO = 150        # Ban Viec cho cau tra loi toi ba phut: qua ngan nay giay ma Drive chua tra file thi bao nguoi xin


def drive_phong():
    return next((p for p in mc.phong.PHONG if p.ma == 'drive'), None)


def tl_link(ma, phieu, now):
    """Phieu xin co duong link Google Docs, Sheets, Slides hay Drive. Tra ve None (khong phai link: xu ly nhu moi phieu), 'cho' (may chu dang lay
    file ve tu Drive, chua tra loi), mot cau tra loi de ghi ngay, hoac phieu {'chon': id} de giao file theo luat thuong (file luong, nhan su cho duyet)."""
    loai, fid = tai_lieu.link_drive(phieu.get('hoi'))
    if not loai:
        return None
    if loai == 'thu-muc':
        return {'tt': 'khong-thay', 'loi': 'Đây là link của cả một thư mục. Mở thư mục đó, bấm chuột phải vào đúng file cần lấy, chọn Chia sẻ rồi Sao chép đường liên kết, và dán link của file.'}
    if loai != 'tep':
        return {'tt': 'khong-thay', 'loi': 'Link này không trỏ tới một file trên Google Drive. Mở file, bấm Chia sẻ rồi Sao chép đường liên kết, và dán lại link đó.'}
    ph = drive_phong()
    tt, rel = ph.theo_link(fid, now) if ph else ('chua', None)
    if tt == 'cho':
        if now - TL_LINK.setdefault(ma, now) < LINK_CHO:
            return 'cho'
        return {'tt': 'khong-thay', 'loi': 'Google Drive trả file về chậm. Máy chủ vẫn đang lấy; vài phút nữa dán lại link này.'}
    if tt == 'chua':
        return {'tt': 'khong-thay', 'loi': 'Máy chủ chưa nối Google Drive của công ty nên chưa lấy được file theo link. Báo người điều hành.'}
    if (tt != 'co' or not rel) and mc.chia_se.drive_xong():
        return {'tt': 'khong-thay', 'loi': 'Tài liệu công ty đã chuyển hết từ Drive lên máy chủ, máy chủ không lấy từ Drive nữa, và file trong link này không có trên máy chủ. '
                                           'Gõ tên hay nội dung tài liệu để tìm; cần file này thì tải về rồi bỏ vào thư mục Gửi lên máy chủ.'}
    if tt != 'co' or not rel:
        return {'tt': 'khong-thay', 'loi': 'File trong link này không nằm trong thư mục Drive của công ty nên máy chủ không lấy. Nhờ người tạo file chuyển nó vào thư mục chung '
                                           'của công ty trên Drive, hoặc mở file, chọn Tệp rồi Tải xuống, và thả file vừa tải vào Bàn Việc.'}
    d = tai_lieu.quet_mot(KHO, TL_DB, rel)
    if not d:
        return {'tt': 'khong-thay', 'loi': 'Máy chủ đã lấy file này về nhưng không đưa ra được (file rỗng, hoặc tên giống mật khẩu). Báo người điều hành.'}
    return {'chon': d['id']}


BF = {}                                     # B57: bàn -> {'luc': tin mới nhất đã thấy, 'lan': số lần đã xin kéo, 'ke': lúc được xin lần kế}
BF_LUI = (0, 90, 240, 600, 1200, 2400, 3600, 7200, 14400)   # giây sau tin: xin kéo lại khi file chưa về (Drive trên máy bàn chưa đẩy xong, mất mạng); hết lượt thì chờ nhịp thường


def tl_bo_file(n, now):
    """B57: bàn vừa bỏ file qua Bàn Việc (hop_thu.bo_file) thì xin phòng Tài Liệu Drive kéo ngay, kể cả ngoài giờ. Lượt kéo xong mà file
    chưa có trong danh sách file của bàn thì xin lại theo BF_LUI; mỗi bàn nhiều nhất một lần mỗi phút, nên bàn gửi tin liên tục không kéo liên tục."""
    ds = hop_thu.bo_file(KHO, n, now)
    if not ds:
        return
    x = BF.setdefault(n, {'luc': 0, 'lan': 0, 'ke': 0, 'xin': 0})
    if ds[0]['luc'] > x['luc']:
        x.update(luc=ds[0]['luc'], lan=0, ke=max(now, x['xin'] + 60))
    if x['lan'] >= len(BF_LUI) or now < x['ke']:
        return
    co = {t.get('ten') for t in (mc.ban.ngan_xem(now)[0].get(n) or {}).get('tep') or [] if t.get('ngan') in ('lam', 'cho') and t.get('tu', 0) >= x['luc'] - 3600}   # B59: gửi duyệt là vào Chờ duyệt
    ph = drive_phong()
    if not ph or all(t['ten'] in co for t in ds if t['luc'] >= x['luc'] - 3600):
        x['lan'] = len(BF_LUI)            # file đã về (hay máy chủ không có phòng Drive): thôi xin
        return
    ph.xin_keo()
    x['lan'] += 1
    x['xin'] = now
    x['ke'] = max(now + 60, x['luc'] + BF_LUI[min(x['lan'], len(BF_LUI) - 1)])


BT = {}         # B72: bàn -> mã tin báo tìm mới nhất máy chủ đã xét (GIAO-THUC mục 25)


def tl_bao_tim(n, now):
    """B72: ô Tìm trên Bàn Việc dò tên file ngay trên máy bàn. Bàn Việc báo câu đã gõ và file đã mở qua _hop-thu\\tim, máy chủ ghi vào sổ học
    như mọi lần tìm khác. Lượt đầu sau khi máy chủ chạy chỉ đặt mốc: tin có sẵn có thể đã ghi trước lúc khởi động lại."""
    moc = BT.get(n)
    ds = hop_thu.bao_tim(KHO, n, now, sau=moc or '')
    BT[n] = max([x['ma'] for x in ds] + [moc or ''])
    if moc is None:
        return
    try:      # B124: nhật ký sử dụng Bàn Việc cho người điều hành, chạy cả khi tắt phần học; hỏng thì phần học vẫn chạy
        su_dung.ghi(LOG_DIR, [d for x in ds for d in su_dung.dong_tu_tin(n, x, x.get('luc') or now)], now)
        SD_NHO['luc'] = 0
    except OSError:
        logerr()
    if not tai_lieu.HOC:
        return
    for x in ds:
        ma = tai_lieu.ma_theo_ten(TL_DB, n, x['ten'] + [x['lay']])
        if x['cau'] and (not x['ten'] or any(t in ma for t in x['ten'])):      # bàn thấy file mà sổ chưa biết file nào: không ghi thành "không ra"
            tai_lieu.HOC.ghi(n, 'ban-viec', x['cau'], 'ten', [ma[t] for t in x['ten'] if t in ma])
        if x['lay'] in ma:
            tai_lieu.HOC.lay(n, ma[x['lay']])


def tl_tick():
    with lock:
        names = [u['name'] for u in snap['staff_base']]
    now = time.time()
    for m in [m for m, t in TL_LINK.items() if now - t > 3600]:      # phieu xin theo link da bi don khoi hop thu
        TL_LINK.pop(m, None)
    with tl_lock:   # nguoi xin khong con thu muc (nghi viec, thu muc thu nghiem da don): phieu cho duyet cua ho het nghia
        mat = [m for m, x in TL_CHO.items() if not os.path.isdir(os.path.join(KHO, 'Nhan-vien', str(x.get('nguoi', '')) or '?'))]
        for m in mat:
            del TL_CHO[m]
        if mat:
            tl_luu()
    chan = mc.ban.tdk_chan()      # B36: ban tu dang ky chua xac minh khong xin tai lieu
    for n in [x for x in names if x not in chan]:
        try:
            tl_bo_file(n, now)
            tl_bao_tim(n, now)
        except Exception:
            logerr()
    for n in [x for x in names if x not in chan]:
        for ma, phieu in tai_lieu.phieu_cho(KHO, n, hop_thu.TEN):
            gan = [t for t in TL_DEM.get(n, []) if now - t < 3600]
            TL_DEM[n] = gan
            if len(gan) >= tai_lieu.GIOI_HAN_GIO:   # mot may lay hang loat: dung lai va bao chu
                tai_lieu.tra_loi(KHO, n, ma, {'tt': 'tu-choi', 'loi': 'Bạn đã lấy %d tài liệu trong một giờ nên máy chủ tạm dừng. Cần lấy thêm thì báo người điều hành.' % len(gan)}, hop_thu.TEN)
                if now - TL_BAO.get(n, 0) > 3600:
                    TL_BAO[n] = now
                    emit('doc', '%s lấy %d tài liệu trong một giờ, máy chủ tạm dừng đưa tài liệu cho người này' % (n, len(gan)), owner=n)
                continue
            try:
                kq = tl_link(ma, phieu, now)
            except Exception:
                logerr()
                kq = {'tt': 'khong-thay', 'loi': 'Máy chủ gặp lỗi khi lấy file theo link này. Báo người điều hành.'}
            if kq == 'cho':
                continue                           # dang lay file tu Drive ve: luot sau tra loi
            TL_LINK.pop(ma, None)
            if isinstance(kq, dict) and 'tt' in kq:
                tai_lieu.tra_loi(KHO, n, ma, kq, hop_thu.TEN)
                continue
            cach = 'link' if kq else 'tu-dong'        # B35: cách lấy ghi vào sổ ai lấy tài liệu nào
            if kq:
                phieu = kq
            elif now - TL.get('quet', 0) > 15:     # file nguoi nay vua tha vao co the chua kip vao so: quet lai truoc khi tra, de "vua gui xong tim khong thay" khong xay ra
                try:
                    tl_quet(3)
                except Exception:
                    logerr()
            tra, cho, giao = tai_lieu.xu_ly(KHO, TL_DB, n, phieu)     # B72: xu_ly tự ghi nhật ký tìm và lần lấy vào sổ học (tai_lieu.HOC)
            tl_uu(tra.get('ds'))
            if tra.get('tt') == 'khong-thay' and phieu.get('hoi'):
                tra = tl_doan(n, phieu, tra)
            tai_lieu.tra_loi(KHO, n, ma, tra, hop_thu.TEN)
            if giao:
                TL_DEM[n].append(now)
                mc.duyet.sl_ghi(n, giao['ten'], cach, now)
            if cho:
                with tl_lock:
                    TL_CHO[ma] = {'nguoi': n, 'id': cho['id'], 'ten': cho['ten'], 'chu': tai_lieu.noi_o(cho), 'luc': time.time()}
                    tl_luu()
                emit('doc', '%s xin tài liệu “%s” trong %s, chờ duyệt' % (n, cho['ten'], tai_lieu.noi_o(cho)), owner=n)
            elif giao:
                emit('doc', '%s lấy tài liệu “%s” từ %s' % (n, giao['ten'], tai_lieu.thu_muc_xem(giao)), owner=n)


def tl_doan(n, phieu, tra):
    """Gõ chữ không khớp file nào: nhờ đầu não đoán theo ý trên tên, mục và tóm tắt các tài liệu người này được xem (phân quyền giữ nguyên).
    Chỉ đưa danh sách để người đó chọn, không tự giao. Đầu não không chạy được thì trả lời không thấy như cũ."""
    if not os.path.exists(CLAUDE):
        return tra
    ds = tai_lieu.ung_vien(TL_DB, n)
    if not ds:
        return tra
    hoi = ' '.join(str(phieu.get('hoi') or '').split())[:tai_lieu.TOI_DA_HOI]
    out, _hong = mc.tro_ly.dau_nao_nghi(tai_lieu.loi_doan(hoi, ds), 'so', doc_kho=False, het_gio=100)   # Bàn Việc chờ tối đa 180 giây
    chon = tai_lieu.doc_doan(out, ds)
    if not chon:
        return tra
    return {'tt': 'chon', 'ds': [tai_lieu._gon(d, n) for d in chon],
            'loi': 'Không có file nào đúng chữ bạn gõ. Đây là các file có nội dung gần ý bạn nhất, bạn chọn file cần lấy.'}


def ca_chot(now=None):
    """Dang trong ca chot ngay khong: tu gio chot (mac dinh 19:00) toi 6 gio sang hom sau, cua mot ngay lam viec (thu hai den thu bay).
    Tra ve ngay duoc chot (datetime.date) hoac None."""
    now = now or datetime.datetime.now()
    if (now.hour, now.minute) >= CHOT_AT:
        ngay = now.date()
    elif now.hour < 6:
        ngay = now.date() - datetime.timedelta(days=1)
    else:
        return None
    return ngay if ngay.weekday() != 6 else None


TL_UU = {}     # mã tài liệu chưa có tên vừa ra trong một lần tìm (bàn xin, người điều hành tìm trên trang) -> lúc: đặt tên trước
TL_DOT = {'xong': 0, 'giay': 0.0, 'loi': 0, 'hong': ''}   # đợt đặt tên đang chạy: số tệp đã xong, tổng giây các lần gọi đầu não; số lần hỏng liền nhau và vì sao ('tran', 'loi')


def tl_uu(ds):
    """Ghi các tài liệu vừa ra trong kết quả tìm để vòng đặt tên làm trước; giữ 200 mã gần nhất."""
    now = time.time()
    for d in ds or []:
        if isinstance(d, dict) and isinstance(d.get('id'), int):
            TL_UU[d['id']] = now
    for k in sorted(TL_UU, key=TL_UU.get)[:-200]:
        TL_UU.pop(k, None)


def tl_gan():
    """Nho dau nao dat ten va xep muc cho mot lo tai lieu chua co ten (tai lieu vua duoc tim truoc, roi moi truoc). Dau nao chi doc; ma kiem ket qua
    roi moi ghi vao so. Tai lieu giong mot mau nguoi dieu hanh da tu tay xep thi duoc dan kem mau do."""
    ds = tai_lieu.can_gan(TL_DB, tai_lieu.GAN_MOI_LAN, uu=sorted(TL_UU, key=TL_UU.get, reverse=True), kho=KHO)
    if not ds:
        TL_DOT.update(xong=0, giay=0.0)            # hàng chờ hết: đợt sau đếm lại từ đầu
    if not ds or not os.path.exists(CLAUDE) or mc.suc_khoe.cho(time.time()):     # B85: Claude đang hỏng liền thì giãn lượt gọi lại
        return 0
    mau = {i: tai_lieu.mau_giong(TL_DB, chu) for i, _d, _t, chu in ds}
    ds, loi = tai_lieu.lo_gan(ds, mau)
    bd = time.monotonic()
    out, hong = mc.tro_ly.dau_nao_nghi(loi, 'ten', doc_kho=False)   # chỉ nghĩ trên chữ đưa vào, không đọc được file nào trong kho
    if not mien.mang_json(out):
        # khong co gi ghi duoc: de nguyen hang cho, nghi roi thu lai. Het quy, Claude qua gio, khong chay duoc, dung voi ma loi, khong tra loi (hong co loi bao)
        # la loi cua Claude, khong phai cua lo tai lieu: khong bao gio danh dau "khong doc duoc". Chi khi Claude tra loi ma khong doc duoc ba lan lien cho cung mot lo
        # thi moi coi lo do la khong doc duoc, de khong ket mai
        if not hong:
            TL_HONG.update(lo=ds[0][0], so=TL_HONG.get('so', 0) + 1 if TL_HONG.get('lo') == ds[0][0] else 1)
        if hong or TL_HONG['so'] < 3:
            TL_DOT.update(loi=TL_DOT['loi'] + 1, hong='tran' if 'chạm trần' in hong else 'loi')
            return 0
    TL_HONG.clear()
    TL_DOT.update(xong=TL_DOT['xong'] + len(ds), giay=TL_DOT['giay'] + time.monotonic() - bd, loi=0, hong='')
    n = tai_lieu.ghi_gan(TL_DB, ds, out, time.time())
    for i, _d, _t, _c in ds:
        TL_UU.pop(i, None)
    TL.update(tai_lieu.thong_ke(TL_DB))
    if n:
        emit('doc', 'Đầu não đặt tên và xếp mục cho %d tài liệu mới' % n)
    return len(ds)


def tl_tien_do():
    """Tiến độ đặt tên cho trang (/api/state muc_luc.dat_ten), chỉ số đo thật: {'xong', 'tong', 'con_phut', 'nghi'} hay None khi không có gì chờ.
    nghi: '' đang chạy; 'tat' việc đặt tên tắt hay máy chưa có Claude; 'tran' lần gọi vừa rồi bị từ chối vì hết quỹ hôm nay; 'loi' lần gọi vừa rồi
    hỏng (Claude hết lượt, mất mạng, trả lời không đọc được), đang nghỉ chờ thử lại."""
    r = tai_lieu.tien_do_gan(TL_DOT['xong'], TL.get('cho_ten', 0), TL_DOT['giay'])
    if r:
        r['nghi'] = 'tat' if not TL_GAN or not os.path.exists(CLAUDE) else TL_DOT['hong'] if TL_DOT['loi'] else ''
    return r


def _ngay_khoang(ngay):
    t = datetime.datetime.combine(ngay, datetime.time()).timestamp()
    return t, t + 86400


def tl_chot():
    """Chot ngay: sau gio chot cua mot ngay lam viec, khi hang cho dat ten da het (hoac quy goi AI cua viec nay da can), ghi lai mot lan
    hom nay moi ban day len bao nhieu file, xep vao dau, file nao khong doc duoc."""
    ngay = ca_chot()
    if not ngay or TL_CHOT.get('ngay') == ngay.isoformat():
        return None
    con = tai_lieu.thong_ke(TL_DB).get('cho_ten', 0)
    if con and TL_GAN and os.path.exists(CLAUDE) and mc.tro_ly.ten_con() and TL_DOT['hong'] != 'tran':
        return None      # con dang lam: chot khi xong. Quy con it hon mot lo (lan goi vua roi bi tu choi vi het quy) thi chot luon
    ck = tai_lieu.chot_ngay(TL_DB, *_ngay_khoang(ngay))
    TL_CHOT.clear()
    TL_CHOT.update(ngay=ngay.isoformat(), luc=time.time(), tong=ck['tong'], co_ten=ck['co_ten'], cho=ck['cho'], khong_doc=ck['khong_doc'], so_ban=len(ck['ban']))
    try:
        gat.ghi_json(TL_CHOT_FILE, TL_CHOT, bak=True, ma_hoa='utf-8')
    except OSError:
        logerr()
    if ck['tong']:
        emit('doc', 'Chốt ngày %s: nhận %d file từ %d bàn, đã đặt tên và xếp mục %d%s%s' % (ngay.strftime('%d/%m'), ck['tong'], len(ck['ban']), ck['co_ten'],
             (', %d file không đọc được' % ck['khong_doc']) if ck['khong_doc'] else '', (', %d file còn chờ sang mai' % ck['cho']) if ck['cho'] else ''))
    return ck


def tl_xep():
    """Chep ban sao tai lieu cong viec da co ten vao Luu-tru theo muc. File goc cua nhan vien khong bi dung toi."""
    tai_lieu.ke_thua(TL_DB)
    ra = tai_lieu.xep(KHO, TL_DB, bo_chu=(mc.doi_may.DOI_NGUOI,))
    if ra:
        tl_quet()
        tai_lieu.ke_thua(TL_DB)
        TL.update(tai_lieu.thong_ke(TL_DB))
        emit('doc', 'Xếp %d tài liệu vào kho lưu trữ: %s' % (len(ra), '; '.join('%s (của %s)' % (os.path.basename(d), c) for d, c in ra[:3]) + ('...' if len(ra) > 3 else '')))
    return len(ra)


def tl_gan_loop():
    time.sleep(30)
    while True:
        try:
            lam = tl_gan() if TL_GAN else 0
            tl_tu_duyet()
            if TL_XEP:
                tl_xep()
            tl_chot()
        except Exception:
            logerr()
            lam = 0
        time.sleep(tai_lieu.nghi_gan(lam, TL_DOT['loi']))


def tl_loop():
    while True:
        try:
            tl_luot()
            tl_tick()
        except Exception:
            logerr()
        time.sleep(1.5)      # nguoi xin tai lieu dang ngoi cho: xem hop thu day hon


def tl_act(do, b):
    ma = str(b.get('ma', ''))
    with tl_lock:
        x = TL_CHO.get(ma)
        if not x:
            return {'error': 'Phiếu xin này không còn chờ duyệt.'}
        if do == 'doc_no':
            del TL_CHO[ma]
            tl_luu()
    if do == 'doc_no':
        tai_lieu.tra_loi(KHO, x['nguoi'], ma, {'tt': 'tu-choi', 'loi': 'Người điều hành không duyệt cho lấy tài liệu “%s”.' % x['ten']}, hop_thu.TEN)
        emit('doc', 'Người điều hành không duyệt cho %s lấy “%s”' % (x['nguoi'], x['ten']), owner=x['nguoi'])
        return {'msg': 'Đã từ chối.'}
    d = tai_lieu.lay(TL_DB, x['id'])
    if not d or not os.path.isfile(os.path.join(KHO, d['duong'])):
        return {'error': 'Tài liệu đó không còn trong kho.'}
    try:
        f = tai_lieu.giao(KHO, x['nguoi'], d)
    except OSError:
        logerr()
        return {'error': 'Không chép được tài liệu.'}
    tai_lieu.tra_loi(KHO, x['nguoi'], ma, {'tt': 'da-giao', 'ds': [tai_lieu._gon(d, x['nguoi'])], 'file': f}, hop_thu.TEN)
    mc.duyet.sl_ghi(x['nguoi'], d['ten'], 'duoc-duyet')
    if tai_lieu.HOC:
        tai_lieu.HOC.lay(x['nguoi'], d['id'])      # B72: duyệt xong tài liệu tới tay người xin, tính như họ đã lấy từ lần tìm đó
    with tl_lock:
        TL_CHO.pop(ma, None)
        tl_luu()
    emit('doc', 'Người điều hành duyệt: %s nhận tài liệu “%s” từ %s' % (x['nguoi'], d['ten'], tai_lieu.noi_o(d)), owner=x['nguoi'])
    return {'msg': 'Đã giao “%s” cho %s.' % (d['ten'], x['nguoi'])}


def tl_canh_suc():
    """B72: sổ mục lục vượt mức đã đo thử (mien.SO_NGUONG) thì báo ở màn Tài liệu và mục Cần để ý. Chỉ dùng số đo thật trong TL."""
    n, cham = mien.SO_NGUONG, lambda x: format(int(round(x)), ',').replace(',', '.')
    lon = 'Tìm vẫn chạy nhưng có thể chậm dần. Cách đo lại và hướng xử lý ghi trong docs/SUC-CHIU-TAI-KHO.md.'
    cau = {'tong': lambda: ('Sổ mục lục có %s tài liệu, nhiều hơn mức đã đo thử là %s.' % (cham(TL['tong']), cham(n['tong'])), lon),
           'so_mb': lambda: ('Sổ mục lục nặng %s MB, hơn mức đã đo thử là %s MB.' % (cham(TL['so_mb']), cham(n['so_mb'])), lon),
           'tre': lambda: ('File mới vào kho đang phải chờ khoảng %d phút mới tìm được.' % round(TL['tre'] / 60)
                           + (' Máy chủ còn %d file chờ đọc.' % TL_VONG['cho_doc'] if TL_VONG['cho_doc'] else ''),
                           'Thường gặp khi nhiều file về cùng lúc, máy chủ tự đọc dần. Qua một ngày chưa hết thì xem docs/SUC-CHIU-TAI-KHO.md.')}
    return [dict(zip(('text', 'goi_y'), cau[k]()), muc='thap', ma='tl-suc-' + k, ai='') for k in mien.so_qua_nguong(TL)]


def tl_can_de_y():
    with tl_lock:
        ds = sorted(TL_CHO.items(), key=lambda kv: kv[1].get('luc', 0))
    now = time.time()
    qua = [{'muc': 'cao', 'ma': 'tl-nhieu-' + n, 'text': '%s đã lấy %d tài liệu trong một giờ. Máy chủ tạm dừng đưa tài liệu cho người này.' % (n, len([t for t in ts if now - t < 3600])),
            'goi_y': 'Nếu không phải việc đã giao: xoá thiết bị của người này trong Syncthing trên máy chủ. Giới hạn tự mở lại sau một giờ.', 'ai': ''}
           for n, ts in TL_DEM.items() if len([t for t in ts if now - t < 3600]) >= tai_lieu.GIOI_HAN_GIO]
    if TL_CHOT.get('khong_doc') and now - TL_CHOT.get('luc', 0) < 86400:
        qua.append({'muc': 'thap', 'ma': 'chot-khong-doc-' + str(TL_CHOT.get('ngay')), 'text': 'Chốt ngày %s: %d file các bàn đẩy lên không đọc được nên chưa có tên và mục.' % (TL_CHOT.get('ngay'), TL_CHOT['khong_doc']),
                    'goi_y': 'Mở thẻ Tài liệu, chọn "Chưa đặt tên", rồi bấm Xếp lại ở từng file để tự đặt mục và tên. Tên file có trong báo cáo sáng.', 'ai': ''})
    qua += tl_canh_suc()
    return qua + [{'muc': 'vua', 'ma': 'tl-' + ma, 'text': '%s xin tài liệu “%s” trong %s.' % (x['nguoi'], x['ten'], x['chu'] if str(x['chu']).startswith(('kho', 'thư mục', 'Drive')) else 'thư mục của %s' % x['chu']),
             'goi_y': 'Duyệt thì tài liệu tự về thư mục Tai-lieu-nhan của %s.' % x['nguoi'], 'do': {'do': 'doc_ok', 'ma': ma}, 'nut': 'Duyệt và giao', 'ai': ''}
            for ma, x in ds[:10]]
