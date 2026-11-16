# -*- coding: utf-8 -*-
"""Phòng ban mô-đun (thienkhu/phong): danh sách phòng, trạng thái mới nhất của từng phòng, vòng của mỗi phòng.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (phần khác của máy chủ gọi theo tên phần: mc.ke_hoach.kh_tick)

# ---------- Phong ban la mo-dun: them mot phong moi la them mot lop trong thienkhu/phong va ghi ten vao day ----------
PHONG = phong.hop_le([
    KeToan(KT_WEB, KT_API, KT_TRANG, KT_NHIP, doc_khoa=lambda: mc.so_sach.kt_khoa(), mo_trang=lambda u: mc.so_sach.mo_trang(u)),
    TayMay(AD_GOI_DS, AD_NHA),
    Marketing([os.path.join(KHO, 'Nhan-vien', mc.doi_may.DOI_NGUOI, ky_nang.TEN), KN_CHUNG], doc_vai=lambda: ky_nang.doc_vai(VAI_CHUNG), doi=lambda: mc.doi_may.doi_may_xem()),
    mc.so_sach.SO_SACH_PHONG,
    NganHang(KHO, doc_khoa=lambda: mc.so_sach.sepay_khoa(), ban=lambda: mc.so_sach.ban_ke_toan(), mo=lambda p: mc.so_sach.mo_thu_muc(p), mo_khoa=lambda: mc.so_sach.nh_mo_khoa(), goc=NH_GOC, tu=NH_TU,
             ten_cong_ty=lambda: TEN_CONG_TY),
    TaiLieuDrive(KHO, rclone=lambda: mc.sao_luu.find_rclone(), co_remote=lambda: mc.sao_luu.rclone_co(REMOTE_TL), remote=REMOTE_TL, chay=lambda lenh, het_gio: mc.sao_luu._chay_rclone(lenh, het_gio),
                 chay_noi=lambda lenh, het_gio, thay_link: mc.sao_luu._chay_noi(lenh, het_gio, thay_link), chay_ra=lambda lenh, het_gio: mc.sao_luu._chay_rclone_ra(lenh, het_gio),
                 gio=DRIVE_AT, lap=DRIVE_LAP, gio_lam=DRIVE_GIO_LAM, mo=lambda p: mc.so_sach.mo_thu_muc(p),
                 nhat_ky=os.path.join(os.path.dirname(RCLONE_LOG), 'drive.log'), bao_loi=lambda: logerr()),
])
phong_tt = {p.ma: p.dau() for p in PHONG}             # trang thai moi nhat cua tung phong, do vong lap cua phong do ghi
phong_goi = {p.ma: threading.Event() for p in PHONG}  # danh thuc som mot phong ("hoi lai ngay")
phong_loi_luc = {}


def phong_bao_loi(ma):
    """Ham ghi loi cho mot phong: mot phong hong lien tuc chi duoc ghi nhat ky muoi phut mot lan, khong lam day o dia."""
    def bao():
        now = time.time()
        if now - phong_loi_luc.get(ma, 0) > 600:
            phong_loi_luc[ma] = now
            logerr()
    return bao


def phong_xem():
    with lock:
        return dict(phong_tt)


def phong_loop(p):
    time.sleep(4)
    truoc = None
    while True:
        phong_goi[p.ma].clear()
        try:
            now = time.time()
            tt = p.kiem(truoc, now)
            for text in p.su_kien(truoc, tt, now):
                emit('phong', text, phong=p.ma)
            with lock:
                phong_tt[p.ma] = tt
            truoc = tt
        except Exception:
            phong_bao_loi(p.ma)()
        phong_goi[p.ma].wait(max(3, min(3600, p.nghi(truoc if truoc is not None else p.dau()))))
