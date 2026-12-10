# -*- coding: utf-8 -*-
"""B70: bảng tổng quan cho màn Quản lý của người quyền cao nhất (và người duyệt). Quy tắc thuần: không đụng đĩa, không gọi mạng.
Chỉ dùng dữ liệu đã có: sổ giao việc B65, sơ đồ người, hàng chờ duyệt B59, lần cuối mỗi bàn nói với máy chủ, chẩn đoán Drive, lời kêu giúp.
Lắp ráp ở may_chu/giao_nguoi.py (tin giao_ql, GIAO-THUC mục 23).
"""
import datetime

from thienkhu import giao_nguoi as gn

NAC = ('cai', 'chay', 'tai-khoan', 'thu-muc', 'thu-bo')   # năm nấc Drive của một máy, theo thứ tự của màn Chuẩn bị máy
GIU_NGAY = 30                                            # việc đã đóng còn hiện trong danh sách lọc chừng này ngày
TOI_DA = 300


def ngay_lam_toi(d):
    """Ngày làm việc kế tiếp sau d (thứ hai tới thứ bảy, như gn.giay_gio_lam)."""
    d += datetime.timedelta(days=1)
    return d + datetime.timedelta(days=1) if d.weekday() == 6 else d


def han_tt(v, now):
    """'tre' (quá hạn), 'sap' (hạn hôm nay hay ngày làm việc kế tiếp), '' cho việc còn mở có hạn; việc đã đóng hay không hạn thì ''."""
    if v['tt'] not in gn.MO_HET or not gn.han_hop_le(v.get('han')):
        return ''
    homnay, h = datetime.date.fromtimestamp(now), datetime.date.fromisoformat(v['han'])
    return 'tre' if h < homnay else 'sap' if h <= ngay_lam_toi(homnay) else ''


def drive_nac(cd):
    """Năm nấc Drive từ chan-doan-drive.json đã đọc (dict hay None): {'nac': số nấc đã qua 0-5, 'ket': mã nấc đang kẹt hay ''}.
    Máy không chạy luồng Drive (kế toán, chưa giao diện mới) hay chưa có tệp thì None (trang ghi "chưa rõ")."""
    if not isinstance(cd, dict) or cd.get('luong') == 'khong-chay' or 'drive_cai' not in cd:
        return None
    tk = cd.get('tai_khoan') if isinstance(cd.get('tai_khoan'), list) else []
    qua = (cd.get('drive_cai') is True, cd.get('drive_chay') is True, any(isinstance(x, dict) and x.get('khop') is True for x in tk),
           cd.get('thay_ban') is True, cd.get('buoc') == 'san-sang')
    n = next((i for i, x in enumerate(qua) if not x), len(NAC))
    return {'nac': n, 'ket': NAC[n] if n < len(NAC) else ''}


def _ten(v):
    return v.get('tieu_de') or (v['noi_dung'].split('\n')[0][:80] if v.get('noi_dung') else v.get('ten_tep') or '')


def dong(ma, v, sd, now):
    """Một dòng việc gọn cho bảng và bộ lọc: không có nội dung dài, file hay lịch sử (mở thẻ đủ ở màn Giao việc)."""
    lv = gn.loai_cua(sd, v.get('loai') or '')
    return {'ma': ma, 'ten': _ten(v), 'tu': v['tu'], 'den': v['den'], 'phu': v['phu'], 'ung': v['ung'], 'chiu': gn.chiu(v),
            'khach': v['khach'], 'loai': lv['ten'] if lv else '', 'tt': v['tt'], 'han': v['han'], 'luc': v['luc'], 'han_tt': han_tt(v, now),
            'uu_tien': v.get('uu_tien') or '', 'so_chuyen': v['so_chuyen'], 'ly_do': v['ly_do'], 'nhac_tay': v.get('nhac_tay'),
            'cuoi': v['lich'][-1][0] if v['lich'] else v['luc']}


def tong_quan(so, sd, may, cho_duyet, now):
    """Bảng một màn hình. may: {bàn: {'luc': lần cuối hoạt động, 'mo': cửa sổ Bàn Việc đang mở, 'drive': drive_nac(...), 'giup': lời kêu giúp
    (hop_thu.can_giup) hay None}}. cho_duyet: [(bàn, tên file, lúc vào Chờ duyệt)] chưa ai xét (duyet.qua_han với 0 ngày).
    Trả {'can': {...}, 'chay': {...}, 'nguoi': [...], 'viec': [...], 'luc'}: các phần chỉ mang mã việc, dòng việc nằm trong 'viec'."""
    ds = sorted(so['viec'].items(), key=lambda kv: -kv[1]['luc'])
    viec = [dong(ma, v, sd, now) for ma, v in ds if v['tt'] in gn.MO_HET or now - v['luc'] < GIU_NGAY * 86400][:TOI_DA]
    mo = [x for x in viec if x['tt'] in gn.MO_HET]
    ai_ban = {gn._n(b): p['ten'] for p in sd['nguoi'] for b in p['ban']}
    giup = [{'nguoi': ai_ban.get(gn._n(b), ''), 'ban': b, 'luc': m['giup']['luc'], 'cau': m['giup']['cau'] or m['giup']['thay']}
            for b, m in sorted(may.items()) if m.get('giup')]
    can = {'duyet': [{'ban': b, 'nguoi': ai_ban.get(gn._n(b), ''), 'ten': ten, 'tu': int(tu)} for b, ten, tu in cho_duyet],
           'cho_nhan': [x['ma'] for x in mo if x['tt'] == 'cho'],
           'tra': [x['ma'] for x in viec if x['tt'] == 'tra'],
           'chuyen_nhieu': [x['ma'] for x in mo if x['so_chuyen'] >= 2],
           'giup': sorted(giup, key=lambda x: -x['luc'])}
    chay = {'tong': len(mo), 'sap_han': [x['ma'] for x in mo if x['han_tt'] == 'sap'], 'tre_han': [x['ma'] for x in mo if x['han_tt'] == 'tre']}
    nguoi = []
    for p in sd['nguoi']:
        giu = sorted((x for x in mo if gn._n(x['den']) == gn._n(p['ten'])),
                     key=lambda x: (x['uu_tien'] != 'gap', x['han'] or '9999', x['luc']))
        m = [may[b] for b in p['ban'] if b in may]
        dr = [x['drive'] for x in m if x.get('drive')]
        nguoi.append({'ten': p['ten'], 'vai_tro': p['vai_tro'], 'co_ban': bool(m), 'giu': len(giu),
                      'gap': {'ma': giu[0]['ma'], 'ten': giu[0]['ten'], 'han': giu[0]['han'], 'uu_tien': giu[0]['uu_tien']} if giu else None,
                      'cuoi': max([x.get('luc') or 0 for x in m] + [0]), 'mo': any(x.get('mo') for x in m),
                      'drive': max(dr, key=lambda x: x['nac']) if dr else None})
    return {'can': can, 'chay': chay, 'nguoi': nguoi, 'viec': viec, 'luc': int(now)}
