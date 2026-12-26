# -*- coding: utf-8 -*-
"""Giám sát hệ thống (B249): đo mỗi 5 phút, gom lỗi app mỗi 10 phút, bản tin sáng. Tắt sẵn; bật bằng "giam_sat_he_thong": "1" trong
cau-hinh.json rồi khởi động lại máy chủ. Quy tắc ở thienkhu/giam_sat.py; lời gọi sang hệ thống kế toán qua thienkhu/ke_toan.py, chỉ GET.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (phần khác của máy chủ gọi theo tên phần: mc.so_sach.kt_khoa)
from thienkhu import giam_sat as gs  # noqa: E402

GS_BAT = str(conf('giam_sat_he_thong', 'THIENKHU_GIAM_SAT', '0')).strip().lower() in ('1', 'true', 'bat')
GS_SITE = ke_toan.dia_chi(conf('website_url', None, ''))
GS_SO_BUOC = str(conf('so_buoc_tep', None, '') or '').strip()     # sổ bước của người điều phối; trống thì việc cần sửa chỉ nằm trong sổ lỗi
GS_TIN_LUC = hhmm('gio_ban_tin', '07:30')
GS_TEP = os.path.join(LOG_DIR, 'giam-sat.json')
GS_LOI = os.path.join(LOG_DIR, 'loi-app')
GS_NHIP, GS_NHIP_LOI = 300, 600


def gs_gui(tin):
    """Gửi một tin qua kênh thông báo. True khi đã gửi, hay khi chưa nối kênh (tin chỉ vào nhật ký bến); False khi kênh có mà gửi hỏng."""
    if notify(tin) or not notify_cfg():
        emit('sys', tin)        # loại Hệ thống sẵn có trong nhật ký trang
        return True
    return False


def gs_noi(p, dong):
    """Nối các dòng vào sổ bước, giữ kiểu xuống dòng của sổ (CRLF hay LF)."""
    try:
        with open(p, 'rb') as f:
            f.seek(max(0, os.path.getsize(p) - 2))
            crlf = f.read() == b'\r\n'
    except OSError:
        crlf = False
    gat.noi_dong(p, '\n'.join(dong), ma_hoa='utf-8', xuong_dong='\r\n' if crlf else None)


def gs_luot(tt, now):
    """Một lượt của vòng giám sát; trả về trạng thái mới. Kiểm thử gọi thẳng hàm này với thời điểm tự chọn."""
    tt = dict(tt)
    if now - tt.get('do_luc', 0) >= GS_NHIP:
        tt['do_luc'] = now
        do = dict(ke_toan.suc_khoe(KT_API) if KT_API else {},
                  web=ke_toan.song(KT_WEB + '/login', 60)['ok'] if KT_WEB else None,
                  site=ke_toan.song(GS_SITE, 60)['ok'] if GS_SITE else None)
        moi, tin = gs.buoc(tt, do, now)
        if not tin or gs_gui(tin):
            tt = moi        # kênh có mà gửi hỏng: giữ trạng thái cũ, lượt sau đo và gửi lại
    if KT_API and now - tt.get('loi_luc', 0) >= GS_NHIP_LOI:
        tt['loi_luc'] = now
        khoa = mc.so_sach.kt_khoa()
        ngay = time.strftime('%Y-%m-%d', time.localtime(now))
        # shortcut: hỏi từ nửa đêm nên báo gửi trong 10 phút cuối ngày có thể không vào sổ ngày đó; cần đủ thì hỏi thêm một lượt cho ngày cũ
        tu = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(time.mktime(time.strptime(ngay, '%Y-%m-%d'))))
        kq = ke_toan.loi_app(KT_API, khoa, tu) if khoa else {'ok': False}
        if kq['ok']:
            tep = os.path.join(GS_LOI, ngay + '.md')
            os.makedirs(GS_LOI, exist_ok=True)
            gat.ghi_de(tep, gs.so_ngay(kq['groups'], ngay, now), ma_hoa='utf-8')
            da, viec = gs.loi_moi(tt.get('da_thay'), kq['groups'], now, ngay)
            try:
                if viec and GS_SO_BUOC:
                    gs_noi(GS_SO_BUOC, [gs.dong_so_buoc(g, ly_do, now, tep) for g, ly_do in viec])
                tt.update(da_thay=da, loi_moi=int(tt.get('loi_moi') or 0) + len(viec))
            except OSError:
                logerr()        # sổ bước đang bị khoá hay mất: giữ bản nhớ cũ, lượt sau ghi lại
    if gs.den_gio(tt, now, GS_TIN_LUC) and gs_gui(gs.ban_tin(tt, now)):
        tt.update(ngay_tin=time.strftime('%Y-%m-%d', time.localtime(now)), loi_moi=0, qua=[])
    return tt


def gs_loop():
    """Vòng giám sát (B249). Chưa bật thì trả về ngay: không đo, không ghi, không gửi."""
    if not GS_BAT:
        return
    tt = gat.doc_json(GS_TEP, {})[0]
    tt, cu = (tt if isinstance(tt, dict) else {}), None
    while True:
        tt = gs_luot(tt, time.time())
        moi = json.dumps(tt, ensure_ascii=False, sort_keys=True)
        if moi != cu:
            gat.ghi_de(GS_TEP, moi, ma_hoa='utf-8')
            cu = moi
        time.sleep(30)
