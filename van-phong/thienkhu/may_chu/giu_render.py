# -*- coding: utf-8 -*-
"""B274: giữ máy chủ API kế toán (Render, gói miễn phí) không ngủ. Gói đó ngủ sau 15 phút không ai gọi, lần gọi đầu sau giấc ngủ chờ gần một phút.
Mỗi GR_NHIP giây máy host gửi MỘT lệnh GET /health tới ke_toan_api (chỉ GET, qua ke_toan.song, không khoá, không đọc nội dung), ghi một dòng vào
Nhat-ky\\giu-render.jsonl. Lỗi GR_TAT_SAU lượt liền (đứt mạng, dịch vụ bị khoá hay hết giờ miễn phí) thì tự tắt vòng này và ghi một dòng cuối;
máy chủ chạy lại thì vòng bắt đầu lại. Tắt hẳn bằng cấu hình giu_render = "0". Vòng giám sát của phòng kế toán (phong/ke_toan.py) không đổi."""
import json

from thienkhu.may_chu.nen import *  # noqa: F401,F403  (conf, KT_API, LOG_DIR, logerr, gat)
from thienkhu import ke_toan as _kt  # noqa: E402

GR_NHIP = 600            # giây giữa hai lượt: dưới mốc ngủ 15 phút
GR_TAT_SAU = 6           # lỗi liền chừng này lượt (một giờ) thì tự tắt
GR_HET_GIO = 90          # lượt đầu sau giấc ngủ mất gần một phút
GR_SO = 'giu-render.jsonl'
GR_GIU = 300             # giữ chừng này dòng cuối (khoảng hai ngày)
GR_CO = 64 * 1024


def gr_ghi(d, thu_muc=None):
    """Một dòng vào sổ; sổ quá GR_CO thì giữ GR_GIU dòng cuối (đọc xong đóng tệp rồi mới thay: Windows không thay tệp còn mở). Lỗi ghi không dừng vòng."""
    p = os.path.join(thu_muc or LOG_DIR, GR_SO)
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if os.path.exists(p) and os.path.getsize(p) > GR_CO:
            with open(p, encoding='utf-8', errors='replace') as f:
                cuoi = ''.join(f.readlines()[-GR_GIU:])
            gat.ghi_de(p, cuoi, ma_hoa='utf-8', xuong_dong='')
        with open(p, 'a', encoding='utf-8') as f:
            f.write(json.dumps(dict({'luc': int(time.time()), 'gio': time.strftime('%d/%m/%Y %H:%M:%S')}, **d), ensure_ascii=False) + '\n')
    except OSError:
        logerr()


def gr_mot_luot(api, so_loi, thu_muc=None):
    """Một lượt. Trả số lỗi liền sau lượt này (0 khi thành công)."""
    kq = _kt.song(api + '/health', GR_HET_GIO)
    so_loi = 0 if kq['ok'] else so_loi + 1
    gr_ghi({'ok': kq['ok'], 'ms': kq['ms'], 'ma': kq['code'], 'loi_lien': so_loi}, thu_muc)
    return so_loi


def gr_loop(api=None, nhip=None):
    api = KT_API if api is None else api
    if not api or str(conf('giu_render', 'DAUNAO_GIU_RENDER', '1')) == '0':
        return
    nhip, so_loi = GR_NHIP if nhip is None else nhip, 0
    time.sleep(60)                       # để các vòng khác lên trước
    while so_loi < GR_TAT_SAU:
        try:
            so_loi = gr_mot_luot(api, so_loi)
        except Exception:
            logerr()
            so_loi += 1
        if so_loi < GR_TAT_SAU:
            time.sleep(nhip)
    gr_ghi({'tu_tat': True, 'ly': 'lỗi %d lượt liền, vòng giữ Render tự tắt tới lần khởi động máy chủ sau' % so_loi})
