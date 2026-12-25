# -*- coding: utf-8 -*-
"""Phòng ban mô-đun (thienkhu/phong): danh sách phòng, trạng thái mới nhất của từng phòng, vòng của mỗi phòng.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (phần khác của máy chủ gọi theo tên phần: mc.ke_hoach.kh_tick)
from thienkhu import so_phat_hanh as sph  # noqa: E402
from thienkhu.phong.ban_thu import BanThu  # noqa: E402
from thienkhu.phong.giao_nguoi import GiaoViec  # noqa: E402
from thienkhu.phong.website import Website  # noqa: E402
from thienkhu.phong import facebook  # noqa: E402
from thienkhu.phong import nhom_fb  # noqa: E402
from thienkhu.phong import suc_khoe_fb  # noqa: E402
from thienkhu.phong import seo_map  # noqa: E402
from thienkhu.phong import repo_hot  # noqa: E402
from thienkhu import seo_plugin  # noqa: E402
from thienkhu.phong import khach_y_te  # noqa: E402
from thienkhu.phong import khach_hoi  # noqa: E402
from thienkhu.phong import hop_thu_khach  # noqa: E402
from thienkhu.phong import website as phong_web  # noqa: E402
from thienkhu import chrome_nhom  # noqa: E402
from thienkhu import reels  # noqa: E402
from thienkhu import search_console  # noqa: E402
import tempfile  # noqa: E402

# B94: website công khai của công ty (chỉ đọc trang công khai). Địa chỉ là cấu hình, không viết trong mã; trống thì phòng Website & SEO tắt.
WEB_URL = ke_toan.dia_chi(conf('website_url', 'THIENKHU_WEBSITE_URL', ''))


def _khoa_fb(ten, mau):
    """Khoá chủ tự lưu (facebook-key.txt, gemini-key.txt, muse-key.txt) trong %APPDATA%\\TrungTam hay bản trong vùng riêng của ứng dụng Claude."""
    return facebook.doc_khoa(ten, facebook.thu_muc_khoa(CONF_DIR), mau)


def _ban_do_seo():
    """B119: cụm từ khoá của bản đồ SEO (seo-ban-do.json, phòng Website ghi mỗi ngày); chưa có bản đồ thì bộ từ khoá chính.
    B214: chỉ từ khoá chính làm nội dung được; từ khoá phụ phế liệu, cụm chỉ theo dõi và cụm của bản đồ cũ không làm video."""
    try:
        with open(os.path.join(LOG_DIR, 'seo-ban-do.json'), encoding='utf-8') as f:
            cum = (json.load(f) or {}).get('cum')
    except (OSError, ValueError, AttributeError):
        cum = None
    from thienkhu import seo
    chinh = [c for c in seo.bo_tu_khoa(phu=False) if not c['theo_doi']]       # cụm chỉ theo dõi (có chữ "xử lý") không làm video
    cum = [c for c in cum if isinstance(c, dict) and c.get('cum') in {x['cum'] for x in chinh}] if isinstance(cum, list) else []
    return cum or chinh


# B95: Truyền thông Facebook, chạy trong phòng Website & SEO. Chân bài và linh vật lấy từ cau-hinh.json, mặc định theo page hiện có (chủ 13/12/2026);
# tên người nghe hotline chỉ có trong cau-hinh.json (facebook_lien_he, B232: mã không mang tên người thật), thiếu khoá thì chân bài chỉ có số.
TRUYEN_THONG = facebook.TruyenThong(
    os.path.join(LOG_DIR, 'truyen-thong.json'), os.path.join(LOG_DIR, 'truyen-thong'), os.path.join(CONF_DIR, facebook.TEP_PAGE),
    doc_ma=lambda: _khoa_fb(facebook.TEP_MA, facebook.MA_NGUOI), graph=facebook.Graph(str(conf('facebook_graph', None, facebook.GRAPH))),
    nghi=lambda loi: mc.tro_ly.dau_nao_nghi(loi, doc_kho=False, het_gio=600, viec='facebook'),      # mỗi bài, mỗi lượt trả lời: một lượt Claude không công cụ
    nguon_anh=(facebook.Gemini(lambda: _khoa_fb(facebook.TEP_GEMINI, facebook.MA_GEMINI)[0]),       # thứ tự là thứ tự thử: Gemini, Claude vẽ, rồi thẻ đồ họa
               facebook.ClaudeVe(lambda loi: mc.tro_ly.dau_nao_nghi(loi, doc_kho=False, het_gio=600, viec='facebook-anh')),
               facebook.Muse(lambda: _khoa_fb(facebook.TEP_MUSE, facebook.MA_MUSE)[0])),
    chup=lambda html, kho=None: facebook.chup(html, os.path.join(tempfile.gettempdir(), 'may-chu-dung-anh'), kho=kho),     # hồ sơ trình duyệt ẩn nằm ngoài kho: không vào bản sao lưu
    page_id=str(conf('facebook_page_id', None, '')), lien_he=str(conf('facebook_lien_he', None, '')), hotline=str(conf('facebook_hotline', None, '')),
    linh_vat=str(conf('facebook_linh_vat', None, 'Scrapoo')), nhom=conf('facebook_nhom', None, []) or [], blog=lambda: WEBSITE.blog(), web=WEB_URL,
    mau=str(conf('facebook_mau', None, '#0b6b4f')),
    # B101 (chủ 14/12/2026): bài page là video Reel; 'anh' để quay về bài ảnh. Dựng bằng node + Chrome ẩn + ffmpeg trong luồng nền.
    media=str(conf('facebook_media', None, 'video')), nhat_ky_reel=os.path.join(LOG_DIR, 'reels-nhat-ky.json'), chrome=chrome_nhom.tim_chrome,
    # B243: dựng bằng engine explainer-video + giọng VieNeu; đường dẫn công cụ, ảnh linh vật ở cau-hinh.json (reels_cong_cu), ngoài git
    dung_video=lambda *a, **k: reels.dung(*a, cong_cu=conf('reels_cong_cu', None, {}) or {}, **k),
    # B105: hồ sơ page (nhật ký sửa trước/sau), câu khách y tế cho bài hỏi đáp tuần, lời dặn chỉnh mẫu trả lời từ lượt kiểm hằng ngày
    nhat_ky_hs=os.path.join(LOG_DIR, 'facebook-ho-so.json'), cau_hoi=lambda: KHACH_Y_TE.ds(), dan_tl=lambda: KHACH_HOI.loi_dan(),
    tu_khoa=lambda: _ban_do_seo())      # B119: video kiến thức mỗi tuần theo một cụm từ khoá SEO
# B96: duyệt bài chờ nhóm Facebook qua một Chrome riêng (chủ tự đăng nhập tài khoản quản trị viên). Hồ sơ Chrome nằm ngoài kho: cookie đăng nhập
# không vào bản sao lưu. Mỗi bài một lượt Claude chỉ có công cụ Read trong thư mục ảnh của bài đó.
NHOM_FB = nhom_fb.DuyetNhom(
    os.path.join(LOG_DIR, 'nhom-fb.json'), os.path.join(LOG_DIR, 'nhom-fb'), nhom=str(conf('facebook_nhom_duyet', None, '')),
    chrome=lambda: chrome_nhom.Chrome(chrome_nhom.tim_chrome(), os.path.join(os.environ.get('LOCALAPPDATA') or tempfile.gettempdir(), 'may-chu-chrome-nhom')),
    nghi=lambda loi, thu: mc.tro_ly.dau_nao_nghi(loi, doc_kho=False, het_gio=300, viec='nhom-fb', anh=thu), tai_anh=chrome_nhom.tai_fbcdn,
    reel=TRUYEN_THONG.reel_da_dang,      # B104: video Reel đã lên page được chia sẻ vào chính nhóm này, tối đa một lần mỗi ngày
    # B126: tin tuyển dụng vào nhóm việc làm. Câu mở, phần thân, ảnh poster chủ đặt trong thư mục tuyen-dung cạnh mã (ngoài git, có trong bản sao lưu kho)
    tuyen_dung=lambda: nhom_fb.doc_tuyen_dung(str(conf('tuyen_dung_thu_muc', None, '') or os.path.join(KHO, '_DAU-NAO', 'tuyen-dung'))),
    nhom_them=conf('facebook_nhom_viec', None, []) or [])
# B127: Sức khoẻ Facebook mỗi ngày 06:00 (mã robot, ứng dụng, quyền đọc page, phiên Chrome nhóm, hạn mức); việc cần người báo một lần qua kênh thông báo (B118)
SUC_KHOE_FB = suc_khoe_fb.SucKhoeFB(os.path.join(LOG_DIR, 'suc-khoe-fb.json'), TRUYEN_THONG, nhom=NHOM_FB, app_id=str(conf('facebook_app_id', None, '') or ''),
                                    bao=lambda chu: notify(chu))


def _ban_repo_hot():
    """B140: bàn người duyệt Repo hot (khoá repo_hot_ban, mặc định bàn Cuong): nhận bản tin, duy nhất có nút Đưa cho worker."""
    return str(conf('repo_hot_ban', None, 'Cuong') or '')


def _hop_repo_hot():
    d = os.path.join(KHO, 'Nhan-vien', _ban_repo_hot(), '_hop-thu')
    return d if _ban_repo_hot() and os.path.isdir(d) else ''


def _hop_canh_seo():
    """B143: _hop-thu của bàn nhận cảnh báo SEO (khoá canh_bao_seo_ban, mặc định bàn Cuong); bàn chưa có thì ''."""
    ban = str(conf('canh_bao_seo_ban', None, 'Cuong') or '')
    d = os.path.join(KHO, 'Nhan-vien', ban, '_hop-thu')
    return d if ban and os.path.isdir(d) else ''


# B140: Repo hot hằng tuần, Chủ nhật 20:17: chỉ GET GitHub API và README, không clone, không cài; một lượt Claude không công cụ cho 5 repo cuối
REPO_HOT = repo_hot.RepoHot(os.path.join(LOG_DIR, 'repo-hot.json'), ban=_ban_repo_hot, hop=_hop_repo_hot,
                            thu_de_xuat=str(conf('repo_hot_de_xuat', None, '') or os.path.join(LOG_DIR, 'repo-hot-de-xuat')),
                            nghi=lambda loi: mc.tro_ly.dau_nao_nghi(loi, doc_kho=False, het_gio=300, viec='repo-hot'))
mc.giao_nguoi.QL_THEM['repo_hot'] = (REPO_HOT.xem_ban, REPO_HOT.bam_ban)     # thẻ Repo hot tuần ở màn Quản lý của bàn người duyệt
def _bao_maps(chu, ten='canh-bao-maps', tieu='Google Maps'):
    """B146: báo vào bàn Cường: một tệp .md trong _hop-thu/canh-bao-seo của bàn nhận cảnh báo SEO (mục 29 GIAO-THUC), và tin qua kênh thông báo (B118).
    True khi ít nhất một đường tới. ten, tieu: đầu tên tệp và tiêu đề thư (B181 chính sách Google dùng chung đường này)."""
    hop, ok = _hop_canh_seo(), False
    if hop:
        try:
            p = os.path.join(hop, 'canh-bao-seo')
            os.makedirs(p, exist_ok=True)
            gat.ghi_de(os.path.join(p, '%s-%s.md' % (ten, time.strftime('%Y-%m-%d-%H%M%S'))), '# ' + tieu + '\n\n' + chu + '\n', ma_hoa='utf-8')
            ok = True
        except OSError:
            logerr()
    return notify(chu) or ok


# B146: giữ hạng Google Maps mỗi ngày 07:00 (6 cụm từ khoá, đối chiếu tên, địa chỉ, số điện thoại, giờ; bài hồ sơ Google mỗi tuần soạn sẵn).
# Chrome headless hồ sơ riêng ngoài kho, không đăng nhập: thấy Maps như khách lạ. Tên tìm trên Maps: maps_ten trong cau-hinh.json, mặc định tên công ty.
SEO_MAP = seo_map.SeoMap(
    os.path.join(LOG_DIR, 'seo-map.json'),
    maps=lambda: seo_map.MapsChrome(lambda: chrome_nhom.Chrome(chrome_nhom.tim_chrome(), os.path.join(os.environ.get('LOCALAPPDATA') or tempfile.gettempdir(), 'may-chu-chrome-maps'),
                                                              ngu=lambda a, b: time.sleep(a), them_co=['--headless=new', '--window-size=1280,900', '--lang=vi'])),
    ten=lambda: str(conf('maps_ten', None, '') or TEN_CONG_TY), web=lambda: (phong_tt.get('website') or {}).get('gbp') or [],
    fb=lambda: (phong_tt.get('website') or {}).get('fb') or {}, blog=lambda: WEBSITE.blog(), goc=lambda: WEB_URL, lay=phong_web.lay_trang,
    nghi=lambda loi: mc.tro_ly.dau_nao_nghi(mc.chinh_sach_google.luat_seo() + loi, doc_kho=False, het_gio=300, viec='seo-map'), bao=_bao_maps,
    ten_cho=lambda: str(conf('maps_ten_cho', None, '') or ''), link=lambda: str(conf('maps_link_danh_gia', None, '') or ''))     # tên chờ Google duyệt; link đánh giá chép từ hồ sơ


def _blog_ghi(phuong, duong, than=None):
    """B97: cổng ghi bài blog của hệ thống quản trị (ke_toan.bai_blog). Khoá chủ đặt trong hub-write-key.txt; chưa có tệp thì mã 0, không gọi ra ngoài."""
    khoa = _khoa_fb(phong_web.TEP_KHOA_GHI, phong_web.MA_KHOA_GHI)[0]
    return ke_toan.bai_blog(KT_API, khoa, phuong, duong, than) if khoa else (0, None)


def _ung_dung_gsc():
    """B98: ứng dụng Google sẵn có của công ty cho phần đọc tài liệu (google-oauth-tai-lieu.json), ở %APPDATA%\\TrungTam hay vùng riêng của ứng dụng Claude:
    tệp sửa sau cùng. Search Console dùng chung ứng dụng này, chỉ xin thêm phạm vi webmasters.readonly; máy chủ không tạo ứng dụng nào."""
    co = [p for p in (os.path.join(d, os.path.basename(mc.sao_luu.GOOGLE_OAUTH_TL)) for d in facebook.thu_muc_khoa(CONF_DIR)) if os.path.isfile(p)]
    return mc.sao_luu.google_oauth_tt(max(co, key=os.path.getmtime) if co else mc.sao_luu.GOOGLE_OAUTH_TL)


def _mo_chrome(url):
    """Mở trang đồng ý của Google trong Chrome thường của máy host (hồ sơ chủ đang đăng nhập), không có Chrome thì trình duyệt mặc định."""
    c = chrome_nhom.tim_chrome()
    subprocess.Popen([c, url]) if c else os.startfile(url)


GSC = search_console.SearchConsole(os.path.join(LOG_DIR, 'search-console.json'), os.path.join(CONF_DIR, 'search-console.khoa'), _ung_dung_gsc, _mo_chrome,
                                   goc=lambda: WEB_URL, bao_ve=facebook.bao_ve, mo_bao_ve=facebook.mo_bao_ve)
# B100: Khách y tế: yêu cầu form Nhận báo giá lấy qua cổng của hệ thống quản trị (cùng khoá cổng ghi bài blog), mỗi 5 phút một lần (B102).
# B102: mỗi khách mới một lượt Claude không công cụ soạn câu trả lời; bảng giá chỉ lấy từ khoá bang_gia_y_te chủ tự ghi trong cau-hinh.json.
KHACH_Y_TE = khach_y_te.KhachYTe(os.path.join(LOG_DIR, 'khach-y-te.json'), leads=(lambda moc: _blog_ghi('GET', '/leads?since=' + moc)) if KT_API else None,
                                 nghi=lambda loi: mc.tro_ly.dau_nao_nghi(loi, doc_kho=False, het_gio=300, viec='khach-y-te'),
                                 bang_gia=lambda: str(conf('bang_gia_y_te', None, '') or ''), dan=lambda: KHACH_HOI.loi_dan())
# B105: Khách hỏi hôm nay, và mỗi ngày một lượt Claude không công cụ chấm các câu trả lời đã gửi, đề xuất lời dặn chỉnh mẫu.
KHACH_HOI = khach_hoi.KhachHoi(os.path.join(LOG_DIR, 'khach-hoi.json'), bl=TRUYEN_THONG.binh_luan, ky=KHACH_Y_TE.ds,
                               nghi=lambda loi: mc.tro_ly.dau_nao_nghi(loi, doc_kho=False, het_gio=300, viec='khach-hoi'))
# B107: hộp thư khách chung: đọc sổ bình luận page, khách form báo giá, bài đã duyệt trong nhóm; đổi trạng thái khách form báo giá thì ghi sang Khách y tế
HOP_THU_KHACH = hop_thu_khach.HopThuKhach(os.path.join(LOG_DIR, 'hop-thu-khach.json'), bl=TRUYEN_THONG.binh_luan, ky=KHACH_Y_TE.ds, nhom=NHOM_FB.ds,
                                          link_nhom=lambda: NHOM_FB.link_nhom, doi_ky=lambda ma, tt: KHACH_Y_TE.lam('ky_tt', {}, ma + ':' + tt))
WEBSITE = Website(os.path.join(LOG_DIR, 'website-seo.json'), goc=lambda: WEB_URL, ten_cong_ty=lambda: TEN_CONG_TY,     # B94: mỗi bài một lượt Claude không công cụ
                  nghi=lambda loi: mc.tro_ly.dau_nao_nghi(mc.chinh_sach_google.luat_seo() + loi, doc_kho=False, het_gio=600, viec='seo-blog'),   # B181: luật SEO chung đứng đầu
                  quan_tri=lambda: KT_WEB + '/website' if KT_WEB else '', fb=TRUYEN_THONG, nhom=NHOM_FB,     # bài viết của site nằm trong trang quản trị của hệ thống tracking
                  ghi=_blog_ghi if KT_API else None, gsc=GSC, ky=KHACH_Y_TE, hd=KHACH_HOI, ht=HOP_THU_KHACH, sk=SUC_KHOE_FB, rh=REPO_HOT, sm=SEO_MAP,
                  hop=_hop_canh_seo, chay_kiem=seo_plugin.chay)     # B144: kiểm nhỏ hằng ngày bằng plugin claude-seo; B97: tự đăng blog qua cổng ghi riêng của hệ thống đó


def ban_thu_moi(**doi):
    """Phòng phát hành thử với các hàm tiêm của máy chủ (contracts/phat-hanh-thu.md mục 2); bài kiểm thay từng hàm qua doi."""
    ph = mc.phat_hanh
    tiem = dict(quan_sat=ph.quan_sat, doc_luot_may_chu=lambda: sph.doc_luot_may_chu(KHO), sua_luot=lambda fn: sph.sua_luot(KHO, fn),
                tep_cai_lech=ph.tep_cai_lech_chung, dat_lai=ph.dat_lai, mo=ph.mo_ban_thu, tu_mo_bat=ph.tu_phat_hanh_bat, chon=ph.chon_ban_thu,
                thu_truoc=ph.thu_truoc_bat, kiem_so=ph.kiem_so, nhan=lambda chu: ph.notify(chu), doi_chieu=lambda: sph.doi_chieu_dang_mo(KHO))
    tiem.update(doi)
    return BanThu(**tiem)


# ---------- Phong ban la mo-dun: them mot phong moi la them mot lop trong thienkhu/phong va ghi ten vao day ----------
PHONG = phong.hop_le([
    KeToan(KT_WEB, KT_API, KT_TRANG, KT_NHIP, doc_khoa=lambda: mc.so_sach.kt_khoa(), mo_trang=lambda u: mc.so_sach.mo_trang(u),
           so=os.path.join(LOG_DIR, 'web-quan-ly.jsonl')),     # B92: so do suc khoe 7 ngay
    TayMay(AD_GOI_DS, AD_NHA),
    Marketing([os.path.join(KHO, 'Nhan-vien', mc.doi_may.DOI_NGUOI, ky_nang.TEN), KN_CHUNG], doc_vai=lambda: ky_nang.doc_vai(VAI_CHUNG), doi=lambda: mc.doi_may.doi_may_xem()),
    NganHang(KHO, doc_khoa=lambda: mc.so_sach.sepay_khoa(), ban=lambda: mc.so_sach.ban_ke_toan(), mo=lambda p: mc.so_sach.mo_thu_muc(p), mo_khoa=lambda: mc.so_sach.nh_mo_khoa(), goc=NH_GOC, tu=NH_TU,
             ten_cong_ty=lambda: TEN_CONG_TY),
    TaiLieuDrive(KHO, rclone=lambda: mc.sao_luu.find_rclone(), co_remote=lambda: mc.sao_luu.rclone_co(REMOTE_TL), remote=REMOTE_TL, chay=lambda lenh, het_gio: mc.sao_luu._chay_rclone(lenh, het_gio),
                 chay_noi=lambda lenh, het_gio, thay_link: mc.sao_luu._chay_noi(lenh, het_gio, thay_link), chay_ra=lambda lenh, het_gio: mc.sao_luu._chay_rclone_ra(lenh, het_gio),
                 gio=DRIVE_AT, lap=DRIVE_LAP, gio_lam=DRIVE_GIO_LAM, lap_ngoai=DRIVE_LAP_NGOAI, mo=lambda p: mc.so_sach.mo_thu_muc(p),
                 nhat_ky=os.path.join(os.path.dirname(RCLONE_LOG), 'drive.log'), bao_loi=lambda: logerr(),     # Drive công ty là chỗ làm việc hằng ngày: không thôi kéo khi drive_xong
                 oauth=lambda: mc.sao_luu.google_oauth_tl_tt(), thu_muc_sao_luu=THU_MUC_MA,     # ứng dụng Google riêng cho phần đọc tài liệu; không nhận tài khoản sao lưu
                 sau_keo=lambda: mc.tai_lieu.TL.update(quet=0),       # kéo xong thì sổ mục lục quét lại ngay (vòng tl_loop), kho tri thức không tìm theo sổ cũ
                 chi_ban=lambda: dict(load_conf(CONF_KHO), **load_conf()).get('drive_chi_ban') or [],      # thí điểm: chỉ kéo các thư mục bàn này
                 bang_nhan_su=lambda: dict(load_conf(CONF_KHO), **load_conf()).get('drive_bang_nhan_su'),      # thư mục bàn theo bảng điều khiển nhân sự
                 da_duyet=lambda: mc.ban.ban_da_duyet(),
                 chan=lambda: mc.ban.tdk_chan(), cung_nguoi=lambda: mc.ban.cung_nguoi()),     # B36: bàn tự đăng ký chưa xác minh không vào phạm vi kéo, kể cả khi trần không giới hạn     # B36: bàn đã duyệt máy có dòng ĐỦ trên bảng thì vào trần, không sửa cau-hinh.json
    ban_thu_moi(),
    mc.ky_nang_tt.KY_NANG,     # B46: thư viện quy tắc, kỹ năng và hàng chờ duyệt của trợ lý máy chủ
    GiaoViec(mc.giao_nguoi.tinh_trang, mc.giao_nguoi.sua),     # B65: sơ đồ người, bảng năng lực, giao việc thông minh
    WEBSITE,     # B94 Website & SEO, B95 kèm Truyền thông Facebook
])
phong_tt = {p.ma: p.dau() for p in PHONG}             # trang thai moi nhat cua tung phong, do vong lap cua phong do ghi
phong_goi = {p.ma: threading.Event() for p in PHONG}  # danh thuc som mot phong ("hoi lai ngay")
phong_loi_luc = {}
phong_kiem_loi = {}     # B231: mã phòng -> [lúc bắt đầu lỗi liên tục, số lượt lỗi]; lượt chạy được thì xoá (bao_cao.attention báo lên Cần để ý)


def phong_bao_loi(ma):
    """Ham ghi loi cho mot phong: mot phong hong lien tuc chi duoc ghi nhat ky muoi phut mot lan, khong lam day o dia."""
    def bao():
        now = time.time()
        if now - phong_loi_luc.get(ma, 0) > 600:
            phong_loi_luc[ma] = now
            logerr()
    return bao


def co_san():
    """Hai toà có sẵn trên trang, cũng là phòng ban theo khuôn chung: Sao Lưu, Báo Cáo (B43 bỏ toà Đồng Bộ cùng Syncthing). Gọi lúc chạy, khi mọi phần đã nạp
    (Báo Cáo nằm trong phần bao_cao, nạp sau phần này)."""
    return [mc.sao_luu.THU_KHO, mc.bao_cao.THU_KY]


def phong_xem():
    with lock:
        return dict(phong_tt)


def hoi_ngay(ma):
    """Đánh thức vòng của một phòng để nó hỏi thăm lại ngay (vừa lập báo cáo, vừa bấm sao lưu...)."""
    ev = phong_goi.get(ma)
    if ev:
        ev.set()


mc.phat_hanh.DANH_THUC.append(lambda: hoi_ngay(BanThu.ma))     # lượt tự phát hành tạo hay thay lượt thử thì phòng hỏi thăm ngay (CHK016)


def phong_luot(p, truoc):
    """Một lượt của một phòng: hỏi thăm, ghi sự kiện, cất trạng thái, rồi làm các việc đến giờ. Trả về trạng thái mới.
    Sự kiện là chữ (ghi loại 'phong'), hoặc cặp (loại, chữ) khi toà có sẵn cần đúng loại trang vẫn dùng (máy vừa nối, vừa ngắt).
    Cặp ('khan', chữ) là việc gấp: ghi như sự kiện của phòng và đẩy ngay qua kênh thông báo (B118)."""
    now = time.time()
    tt = p.kiem(truoc, now)
    for x in p.su_kien(truoc, tt, now):
        if isinstance(x, tuple) and x[0] == 'khan':
            emit('phong', x[1], phong=p.ma)
            notify(x[1])
        elif isinstance(x, tuple):
            emit(x[0], x[1])
        else:
            emit('phong', x, phong=p.ma)
    with lock:
        phong_tt[p.ma] = tt
        if p.co_san:
            snap[p.ma] = tt                 # trang, báo cáo sáng và mục Cần để ý vẫn đọc trạng thái toà có sẵn dưới khoá mã của nó
    for lenh in p.hen(tt, now):
        p.lam(lenh, tt)
    return tt


def phong_loop(p):
    time.sleep(0 if p.co_san else 4)        # toà có sẵn hỏi thăm ngay khi máy chủ lên, như vòng riêng của nó trước đây: trang không thấy trạng thái giả
    goi = phong_goi.setdefault(p.ma, threading.Event())
    truoc = None
    while True:
        goi.clear()
        try:
            truoc = phong_luot(p, truoc)
            phong_kiem_loi.pop(p.ma, None)
        except Exception:
            phong_kiem_loi.setdefault(p.ma, [time.time(), 0])[1] += 1
            phong_bao_loi(p.ma)()
        goi.wait(max(3, min(3600, p.nghi(truoc if truoc is not None else p.dau()))))
