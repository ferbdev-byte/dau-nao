# -*- coding: utf-8 -*-
"""B85: màn Sức khoẻ của trang điều hành Host. Chỉ ở trang điều hành: không gửi gì xuống Bàn Việc, không qua kênh bàn hay hộp thư.

- Claude của máy chủ: mỗi lượt máy chủ gọi Claude (tro_ly) báo vào sk_ghi_goi(): được hay hỏng (loại lỗi theo mien.loai_loi_claude, không giữ
  nguyên văn), % gói 5 giờ và tuần cùng giờ làm mới đọc từ chính đầu trả lời của lượt đó (stream-json, không tốn lượt), lúc phiên đăng nhập
  hết hạn. Sổ: Nhat-ky\\claude-host.json. Hỏng ba lần liền: mục đỏ ở Cần để ý (sk_can_de_y, chỉ /api/state) và lượt tự động giãn ra (cho()).
- Máy host: vòng sk_loop mỗi phút đọc CPU, GPU, nhiệt độ, RAM (thienkhu.may_tinh) và số lượt Claude trong phút đó, ghi một dòng vào
  Nhat-ky\\suc-khoe-mau.jsonl ([lúc, CPU %, RAM %, lượt]); giữ 7 ngày. Mười phút một lần: sổ sự kiện Windows, lính canh, đăng nhập Claude;
  ba mươi phút một lần: CI GitHub. Mọi thứ chỉ đọc, không cần quyền quản trị, không gọi Claude.
- api(): số cho màn Sức khoẻ (GET /api/suc-khoe, cần vào được trang điều hành). Không có khoá, mã hay mật khẩu nào trong đó.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402,F401
from thienkhu import de_xuat as dx, may_tinh, tri_thuc  # noqa: E402

CH_FILE = os.path.join(LOG_DIR, 'claude-host.json')
MAU_FILE = os.path.join(LOG_DIR, 'suc-khoe-mau.jsonl')
SK_NHIP, SK_CHAM, SK_CI, SK_GIU = 60, 600, 1800, 7 * 86400
CH = {'lien_hong': 0, 'hong_luc': 0.0, 'loi': '', 'ok_luc': 0.0, 'gioi_han': {}, 'het_han': '', 'nguon_khoa': ''}
SK = {'pc': {}, 'ram': None, 'internet': None, 'su_kien': None, 'canh': None, 'dang_nhap': None, 'ci': None, 'cham': 0, 'ci_luc': 0, 'cat': 0}
ch_lock = threading.Lock()


def ch_nap():
    """Đọc sổ Claude của máy chủ (sau bước phục hồi): giữ được số hỏng liền và % đã đọc qua lần khởi động lại."""
    d = gat.doc_json(CH_FILE, mac_dinh={}, kiem=lambda d: isinstance(d, dict))[0] or {}
    with ch_lock:
        for k, v in CH.items():
            x = d.get(k)
            if type(x) is type(v) or (type(v) is float and type(x) is int):     # sổ sửa tay sai kiểu thì giữ mặc định
                CH[k] = x


def sk_ghi_goi(ok, loi, tt, now):
    """Một lượt máy chủ gọi Claude vừa xong. loi: mã loại lỗi khi hỏng; tt: thông tin mien.doc_sj đọc được từ lượt đó."""
    with ch_lock:
        if ok:
            CH.update(lien_hong=0, ok_luc=now, loi='')
        else:
            CH.update(lien_hong=CH['lien_hong'] + 1, hong_luc=now, loi=loi or 'khac')
        if tt.get('gioi_han'):
            CH['gioi_han'] = mien.gop_gioi_han(CH['gioi_han'], tt['gioi_han'], now)
        for k in ('het_han', 'nguon_khoa'):
            if tt.get(k):
                CH[k] = tt[k]
        moi = dict(CH)
    try:
        gat.ghi_json(CH_FILE, moi, ma_hoa='utf-8')
    except OSError:
        logerr()


def _thu_lai():
    return CH['hong_luc'] + mien.gian_goi_lai(CH['lien_hong'])


def cho(now):
    """Giây các lượt Claude tự động (phòng Kỹ Năng, đặt tên tài liệu) còn phải chờ vì Claude đang hỏng liền; 0 là gọi được."""
    with ch_lock:
        return max(0.0, _thu_lai() - now) if CH['lien_hong'] >= 3 else 0.0


def sk_can_de_y():
    """Mục đỏ khi Claude trên máy chủ hỏng từ ba lần liền (chỉ cho /api/state của trang điều hành)."""
    with ch_lock:
        return mien.can_de_y_claude_host(CH['lien_hong'], CH['loi'], _thu_lai())


def _luot():
    """Các dòng nhật ký lượt Claude (400 KB cuối tệp, đủ hơn 7 ngày)."""
    try:
        with open(os.path.join(LOG_DIR, dx.LUOT), 'rb') as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 400000))
            dong = f.read().decode('utf-8', 'replace').split('\n')
    except OSError:
        return []
    ra = []
    for d in dong:
        try:
            ra.append(json.loads(d))
        except ValueError:
            pass
    return ra


def _mau(tu=0):
    """Các mẫu từ lúc tu: [lúc, CPU %, RAM %, lượt Claude]."""
    try:
        with open(MAU_FILE, encoding='utf-8', errors='replace') as f:
            dong = f.read().splitlines()
    except OSError:
        return []
    ra = []
    for d in dong:
        try:
            x = json.loads(d)
        except ValueError:
            continue
        if isinstance(x, list) and len(x) == 4 and type(x[0]) in (int, float) and x[0] >= tu:
            ra.append(x)
    return ra


def mot_luot(pdh, truoc, now):
    """Một phút của vòng: đọc số máy, ghi một mẫu; đến nhịp thì đọc thêm các số chậm."""
    pc, r = pdh.doc(), may_tinh.ram()
    luot = sum(1 for d in _luot() if isinstance(d, dict) and type(d.get('luc')) in (int, float) and truoc <= d['luc'] < now)
    SK.update(pc=pc, ram=r, internet=may_tinh.internet())
    os.makedirs(LOG_DIR, exist_ok=True)
    gat.noi_dong(MAU_FILE, json.dumps([int(now), pc.get('cpu'), round(r[0] * 100.0 / r[1], 1) if r and r[1] else None, luot]), dong_bo=False, ma_hoa='utf-8')
    if now - SK['cat'] >= 3600:                  # mỗi giờ: bỏ mẫu cũ hơn 7 ngày
        SK['cat'] = now
        gat.ghi_de(MAU_FILE, ''.join(json.dumps(x) + '\n' for x in _mau(now - SK_GIU)), ma_hoa='utf-8')
    if now - SK['cham'] >= SK_CHAM:
        SK['cham'] = now
        SK['su_kien'] = may_tinh.su_kien()
        canh = []
        for p in (os.path.join(HERE, 'canh-gac.log.1'), os.path.join(HERE, 'canh-gac.log')):
            try:
                with open(p, encoding='utf-8', errors='replace') as f:
                    canh += f.read().splitlines()
            except OSError:
                pass
        SK['canh'] = mien.canh_bat_lai(canh)
        SK['dang_nhap'] = may_tinh.dang_nhap_claude(CLAUDE)
    if now - SK['ci_luc'] >= SK_CI:
        SK['ci_luc'] = now
        SK['ci'] = may_tinh.ci(os.path.dirname(HERE))


def sk_loop():
    pdh = may_tinh.Pdh()
    truoc = time.time()
    time.sleep(5)                                # mẫu đầu sau 5 giây để màn có số ngay sau khi máy chủ lên
    while True:
        now = time.time()
        try:
            mot_luot(pdh, truoc, now)
        except Exception:
            logerr()
        truoc = now
        time.sleep(SK_NHIP)


def _mtime(ten):
    try:
        return os.path.getmtime(os.path.join(LOG_DIR, ten))
    except OSError:
        return 0


def api():
    """Số cho màn Sức khoẻ."""
    now = time.time()
    with ch_lock:
        ch = dict(CH, thu_lai=_thu_lai() if CH['lien_hong'] >= 3 else 0)
    ch.update(loi_chu=mien.LOI_CLAUDE.get(ch['loi'], '') if ch['lien_hong'] else '', dang_nhap=SK['dang_nhap'],
              ma_dai_han='CLAUDE_CODE_OAUTH_TOKEN' in os.environ,          # chỉ biết có hay không, không đọc mã
              luot=mien.thong_ke_luot(_luot(), now, datetime.date.today().isoformat()), goi_ai=mc.tro_ly.ai_xem())
    mau = _mau(now - 86400)
    gan = [x[1] for x in mau if x[0] >= now - 300 and type(x[1]) in (int, float)]
    sk, chay = SK['su_kien'], may_tinh.chay_giay()
    loi = sorted((x for x in list(vong.LOI.values()) if x['vong'] in ('scan', 'tl', 'tl_gan') and x['gan']), key=lambda x: x['gan'][-1])
    kiem, kiem_hong = _mtime(mc.cap_nhat.KIEM_LOG), _mtime(mc.cap_nhat.KIEM_HONG)
    return {'luc': now, 'claude': ch,
            'may': dict(SK['pc'] or {}, cpu5=round(sum(gan) / len(gan), 1) if gan else None, ram=SK['ram'], chay=chay, bat_luc=now - chay if chay else None,
                        o=list({o['o'].upper(): o for o in (may_tinh.o_dia('C:\\'), may_tinh.o_dia(KHO)) if o}.values())),   # kho nằm trên C: thì một ô
            'su_kien': {'xanh': mien.dem_moc(sk[0], now), 'sap': mien.dem_moc(sk[1], now)} if sk else None,
            'canh': mien.dem_moc(SK['canh'], now) if SK['canh'] is not None else None,
            'internet': SK['internet'], 'mau': mau,
            'he_thong': {'drive': tri_thuc.du_lieu(KHO), 'quet_loi': {'chu': loi[-1]['chu'][:200], 'luc': loi[-1]['gan'][-1]} if loi else None,
                         'kiem': {'luc': kiem, 'hong': bool(kiem_hong and kiem_hong >= kiem - 5), 'hong_luc': kiem_hong}, 'ci': SK['ci']}}
