# -*- coding: utf-8 -*-
"""B70: bảng tổng quan cho màn Quản lý của người quyền cao nhất (và người duyệt). Quy tắc thuần: không đụng đĩa, không gọi mạng.
Chỉ dùng dữ liệu đã có: sổ giao việc B65, sơ đồ người, hàng chờ duyệt B59, lần cuối mỗi bàn nói với máy chủ, chẩn đoán Drive, lời kêu giúp.
Lắp ráp ở may_chu/giao_nguoi.py (tin giao_ql, GIAO-THUC mục 23).
"""
import datetime

from thienkhu import giao_nguoi as gn

NAC6 = ('cai', 'chay', 'tai-khoan', 'chia-se', 'thu-muc', 'thu-bo')  # sáu nấc Drive của một máy (B69 thêm chia-se: công ty đã chia sẻ thư mục bàn)
NAC = tuple(x for x in NAC6 if x != 'chia-se')                       # năm nấc của B70: nghĩa của khoá nac giữ nguyên cho Bàn Việc cũ
GIU_NGAY = 30                                            # việc đã đóng còn hiện trong danh sách lọc chừng này ngày
TOI_DA = 300


ngay_lam_toi = gn.ngay_lam_toi


def han_tt(v, now):
    """'tre' (quá hạn), 'sap' (hạn hôm nay hay ngày làm việc kế tiếp), '' cho việc còn mở có hạn; việc đã đóng hay không hạn thì ''."""
    if v['tt'] not in gn.MO_HET or not gn.han_hop_le(v.get('han')):
        return ''
    homnay, h = datetime.date.fromtimestamp(now), datetime.date.fromisoformat(v['han'])
    return 'tre' if h < homnay else 'sap' if h <= ngay_lam_toi(homnay) else ''


def drive_nac(cd, chia_se=None):
    """Nấc Drive từ chan-doan-drive.json đã đọc (dict hay None): {'nac': số nấc đã qua 0-5 (B70, năm nấc), 'nac6': số nấc đã qua 0-6 (B69, sáu nấc),
    'ket': mã nấc đang kẹt trong NAC6 hay '', 'luc': lúc máy ghi tệp (0 khi không có)}. chia_se: B69, máy chủ biết thư mục bàn đã chia sẻ cho
    Gmail của bàn chưa (False: chưa; None: chưa biết, không chặn).
    Máy không chạy luồng Drive (kế toán, chưa giao diện mới) hay chưa có tệp thì None (trang ghi "chưa rõ")."""
    if not isinstance(cd, dict) or cd.get('luong') == 'khong-chay' or 'drive_cai' not in cd:
        return None
    tk = cd.get('tai_khoan') if isinstance(cd.get('tai_khoan'), list) else []
    qua = (cd.get('drive_cai') is True, cd.get('drive_chay') is True, any(isinstance(x, dict) and x.get('khop') is True for x in tk),
           chia_se is not False and cd.get('buoc') != 'chua-chia-se', cd.get('thay_ban') is True, cd.get('buoc') == 'san-sang')
    n6 = next((i for i, x in enumerate(qua) if not x), len(NAC6))
    n = next((i for i, x in enumerate(qua[:3] + qua[4:]) if not x), len(NAC))
    luc = cd.get('luc')
    return {'nac': n, 'nac6': n6, 'ket': NAC6[n6] if n6 < len(NAC6) else '',
            'luc': int(luc) if isinstance(luc, (int, float)) and not isinstance(luc, bool) else 0}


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
                      'drive': max(dr, key=lambda x: x['nac']) if dr else None,
                      # B73, ngăn người: bản Bàn Việc mới nhất trong các máy của người này (0: chưa rõ), mảng phụ trách và loại việc làm được
                      'ban': max([x.get('ban') or 0 for x in m] + [0]), 'phu_trach': p['phu_trach'],
                      'lam_duoc': [x['ten'] for x in sd['loai_viec'] if gn._n(p['ten']) in {gn._n(t) for t in x['nguoi']}]})
    return {'can': can, 'chay': chay, 'nguoi': nguoi, 'viec': viec, 'luc': int(now)}


# ---------- nhắc người duyệt ----------
def nhac_duyet(cho_duyet, da, now, gio_n=4, gio=(7.5, 17.5)):
    """File chờ duyệt quá gio_n giờ làm mà chưa ai xét: nhắc người duyệt, mỗi file nhiều nhất một lần mỗi ngày, chỉ trong giờ làm.
    da: {'bàn/tên': 'YYYY-MM-DD' lần nhắc cuối} (sổ giao việc, khoá 'nhac_duyet'), sửa tại chỗ; dấu cũ hơn 7 ngày tự bỏ.
    Trả [(bàn, tên, lúc vào Chờ duyệt)] mới nhắc lượt này."""
    homnay = datetime.date.fromtimestamp(now)
    for k in [k for k, d in da.items() if not isinstance(d, str) or d < (homnay - datetime.timedelta(days=7)).isoformat()]:
        da.pop(k)
    if not gn.trong_gio_lam(now, gio):
        return []
    ra = []
    for b, ten, tu in cho_duyet:
        k = '%s/%s' % (b, ten)
        if da.get(k) != homnay.isoformat() and gn.giay_gio_lam(tu, now, gio) >= gio_n * 3600:
            da[k] = homnay.isoformat()
            ra.append((b, ten, tu))
    return ra


def duyet_hom_nay(cho_duyet, da, now):
    """File đã nhắc người duyệt hôm nay mà vẫn còn chờ: [{'ban', 'ten', 'tu'}] cho Bàn Việc của người quản lý."""
    hn = datetime.date.fromtimestamp(now).isoformat()
    return [{'ban': b, 'ten': ten, 'tu': int(tu)} for b, ten, tu in cho_duyet if da.get('%s/%s' % (b, ten)) == hn]


# ---------- tóm tắt cuối ngày ----------
TOM_TAT_NGAY = 14            # Bàn Việc xem lại được chừng này ngày tóm tắt


def _ngay(han):
    return '%s/%s' % (han[8:10], han[5:7])


def _ke(ds, n=3):
    ten = ['“%s”' % x for x in ds[:n]]
    return ', '.join(ten) + (' và %d việc khác' % (len(ds) - n) if len(ds) > n else '')


def tom_tat_ngay(so, sd, may, cho_duyet, now):
    """Tóm tắt cuối ngày theo quy tắc, chỉ từ sổ giao việc, sơ đồ người, lời kêu giúp và hàng chờ duyệt (không đọc nội dung file):
    {'ngay', 'luc', 'so': {xong, moi, mo, tre, giup, duyet}, 'dong': [câu], 'ngan': ''}. 'ngan' để trống cho bản ngắn Claude viết sau."""
    homnay = datetime.date.fromtimestamp(now)
    dau = datetime.datetime.combine(homnay, datetime.time()).timestamp()
    vs = list(so['viec'].values())
    xong = [_ten(v) for v in vs if v['tt'] == 'xong' and any(l[0] >= dau and l[2] == 'duyet' for l in v['lich'])]
    moi = [_ten(v) for v in vs if v['luc'] >= dau]
    mo = [v for v in vs if v['tt'] in gn.MO_HET]
    tre = sorted((v for v in mo if han_tt(v, now) == 'tre'), key=lambda v: v['han'])
    ai_ban = {gn._n(b): p['ten'] for p in sd['nguoi'] for b in p['ban']}
    giup = sorted({ai_ban.get(gn._n(b)) or b for b, m in may.items() if m.get('giup')})
    tre_ai = {}
    for v in tre:
        tre_ai[gn.chiu(v)] = tre_ai.get(gn.chiu(v), 0) + 1
    dong_ = ['Xong hôm nay: %s.' % ('%d việc (%s)' % (len(xong), _ke(xong)) if xong else 'chưa có việc nào'),
             'Giao mới hôm nay: %s.' % ('%d việc' % len(moi) if moi else 'không có'),
             'Còn mở: %d việc%s.' % (len(mo), ', trong đó %d việc trễ hạn' % len(tre) if tre else '')]
    dong_ += ['Trễ hạn: “%s”, %s giữ, hạn %s.' % (_ten(v), gn.chiu(v), _ngay(v['han'])) for v in tre[:5]]
    if len(tre) > 5:
        dong_.append('Còn %d việc trễ hạn khác.' % (len(tre) - 5))
    if cho_duyet:
        dong_.append('File chờ duyệt: %d file.' % len(cho_duyet))
    can = ['%s (máy cần giúp)' % t for t in giup] + ['%s (%d việc trễ)' % (t, n) for t, n in sorted(tre_ai.items()) if t not in giup]
    dong_.append('Cần giúp: %s.' % (', '.join(can) if can else 'không ai'))
    return {'ngay': homnay.isoformat(), 'luc': int(now), 'dong': dong_, 'ngan': '',
            'so': {'xong': len(xong), 'moi': len(moi), 'mo': len(mo), 'tre': len(tre), 'giup': len(can), 'duyet': len(cho_duyet)}}


def loi_tom_tat(tt):
    """Lời giao Claude viết bản ngắn: chỉ đưa các câu quy tắc đã tính, không thêm dữ liệu nào khác."""
    return ('Viết lại bản tóm tắt cuối ngày dưới đây thành 2 tới 3 câu ngắn bằng tiếng Việt, lời thường, cho giám đốc đọc trên điện thoại. '
            'Chỉ dùng đúng các số và tên có trong bản này, không thêm gì, không chào hỏi, không định dạng.\n\n' + '\n'.join(tt['dong']))


def giu_tom_tat(ds, moi, now):
    """Sổ tóm tắt [{...}] mới nhất trước: thay bản cùng ngày, chỉ giữ TOM_TAT_NGAY ngày gần nhất."""
    han = (datetime.date.fromtimestamp(now) - datetime.timedelta(days=TOM_TAT_NGAY - 1)).isoformat()
    ds = [x for x in ds if isinstance(x, dict) and isinstance(x.get('ngay'), str) and x['ngay'] != moi['ngay'] and x['ngay'] >= han]
    return sorted(ds + [moi], key=lambda x: x['ngay'], reverse=True)
