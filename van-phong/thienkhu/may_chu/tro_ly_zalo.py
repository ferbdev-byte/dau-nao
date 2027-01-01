# -*- coding: utf-8 -*-
"""B265b: màn Trợ lý Zalo của Bàn Việc, bản thật (GIAO-THUC mục 32).

Máy chủ chỉ ĐỌC các tệp trợ lý Zalo và phần canh của nó ghi trong thư mục zalo-ca-nhan (tình trạng đăng nhập, sổ tiền API, sổ nghi sót, sổ báo sai,
nhật ký) và sổ sự kiện Windows, tính bằng quy tắc thuần mien.tlz_*, rồi ghi _hop-thu\\tro-ly-zalo.json cho bàn của người quyền cao nhất
(tai_lieu.la_sep, bàn phụ theo bàn chính) và cho bàn của chủ dù sơ đồ người không ghi chủ là quyền cao nhất. Bàn khác không có tệp; bàn vừa mất quyền thì tệp bị đè bằng {duoc: false}.
Luật chủ 01/01/2027: số tiền API (han_muc) chỉ có trong tệp của bàn của chủ, là bàn ghi ở dòng có chu: true trong bảng nối zalo-nguoi.json;
bàn quyền cao nhất khác nhận tệp không có han_muc, và máy chủ không có cổng nào trả số tiền này.
Không đọc khoá API, không gọi mạng, không gọi Zalo, không ghi gì vào thư mục của trợ lý. Câu hỏi, câu trả lời, tên người và uid trong các sổ
không đi ra khỏi lượt đọc: mien.tlz_chat_luong chỉ lấy điều kiện đã tách, loại lỗi, mã mục và giờ."""
import json

from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, conf, mien, gat, hop_thu, tai_lieu, lock, snap, logerr)
from thienkhu import may_chu as mc  # noqa: E402
from thienkhu import may_tinh  # noqa: E402

TLZ_THU_MUC = str(conf('tro_ly_zalo_thu_muc', 'DAUNAO_TRO_LY_ZALO', r'C:\Orca\zalo-ca-nhan'))
TLZ_NHIP, TLZ_GIU = 60, 300              # giây giữa hai lượt xét; không có gì đổi vẫn ghi lại sau chừng này, để bàn biết số liệu còn mới
TLZ_JSON, TLZ_SO, TLZ_LOG = 64 * 1024, 4 * 1024 * 1024, 1024 * 1024      # trần đọc: một tệp json; đuôi một sổ jsonl; đuôi nhật ký
TLZ_SK_NHIP = 3600                       # hỏi sổ sự kiện Windows mỗi giờ: máy sập thì máy chủ cũng chạy lại và hỏi lại ngay
TLZ_SK_HOI = ("*[System[((Provider[@Name='Microsoft-Windows-Kernel-Power'] and (EventID=41)) or (Provider[@Name='EventLog'] and (EventID=6008)))"
              " and TimeCreated[timediff(@SystemTime) <= %d]]]" % (8 * 86400 * 1000))
TLZ = {'ghi': {}, 'sk': (0, None), 'khoa': (None, None)}      # bàn -> (khoá nội dung, lúc ghi), hay 0 khi đã đè {duoc: false}; sổ sự kiện; số theo khoá


def _json(ten):
    """Một tệp json nhỏ do trợ lý ghi; thiếu, hỏng, quá to hay không phải dict thì None."""
    try:
        with open(os.path.join(TLZ_THU_MUC, ten), 'rb') as f:
            b = f.read(TLZ_JSON + 1)
        j = json.loads(b.decode('utf-8-sig')) if len(b) <= TLZ_JSON else None
    except (OSError, ValueError):
        return None
    return j if isinstance(j, dict) else None


def _jsonl(ten):
    """Các dòng (dict) ở đuôi một sổ jsonl của trợ lý. Sổ chưa có thì không có dòng nào; dòng hỏng hay bị cắt thì bỏ."""
    for d in gat.doc_dong(os.path.join(TLZ_THU_MUC, ten), TLZ_SO):
        try:
            o = json.loads(d)
        except ValueError:
            continue
        if isinstance(o, dict):
            yield o


def _khoa_hom_nay(now):
    """Số lần gọi và tiền hôm nay theo từng khoá, từ sổ ai-chi-phi.jsonl. Nhớ theo cỡ, giờ sửa của sổ và giờ hiện tại: sổ không đổi thì không đọc lại
    (ngày mới theo giờ Việt Nam bắt đầu đúng đầu giờ). Sổ chưa có thì None.
    shortcut: chỉ đọc TLZ_SO byte cuối sổ (chừng 25 nghìn lần gọi); một ngày gọi nhiều hơn thì số lần bị thiếu, lúc đó đổi sang đọc nối theo vị trí."""
    try:
        st = os.stat(os.path.join(TLZ_THU_MUC, 'ai-chi-phi.jsonl'))
    except OSError:
        return None
    khoa = (st.st_size, st.st_mtime_ns, int(now // 3600))
    if TLZ['khoa'][0] != khoa:
        TLZ['khoa'] = (khoa, mien.tlz_khoa_hom_nay(_jsonl('ai-chi-phi.jsonl'), now))
    return TLZ['khoa'][1]


def _han_muc(now):
    """Thẻ Hạn mức API của bàn: các số của han-muc-api.json mà màn vẽ, thêm số lần gọi và tiền hôm nay theo từng khoá."""
    h = mc.han_muc_api.hm_api()
    if not h.get('co'):
        return {'co': False}
    ra = {k: h.get(k) for k in ('co', 'con_lai', 'so_du_moc', 'muc', 'bao_duoi', 'ngung_duoi', 'hom_nay', 'hom_nay_viec', 'du_bao_het_sau_ngay', 'het_han', 'luc')}
    kt = h.get('khoa_thu')
    return dict(ra, khoa_thu={'con_lai': kt.get('con_lai'), 'muc': kt.get('muc')} if kt else None, hom_nay_khoa=_khoa_hom_nay(now))


def _so(ten):
    """Các dòng một sổ jsonl của trợ lý, hay None khi trợ lý chưa tạo sổ đó: chưa có sổ thì không có số đếm lấy từ nó, không ghi là 0."""
    return _jsonl(ten) if os.path.exists(os.path.join(TLZ_THU_MUC, ten)) else None


def _su_kien(now):
    """Các sự kiện 41 (Kernel-Power) và 6008 (EventLog) của 8 ngày qua, Windows ghi lúc máy bật lại sau một lần tắt không sạch:
    [(mốc giây, giây máy còn chạy lần cuối hay None)]. Không phải Windows hay không hỏi được sổ sự kiện thì None."""
    if now - TLZ['sk'][0] >= TLZ_SK_NHIP:
        chu = may_tinh._lenh(['wevtutil', 'qe', 'System', '/q:' + TLZ_SK_HOI, '/f:xml', '/c:200']) if may_tinh.WIN else None
        TLZ['sk'] = (now, None if chu is None else mien.tlz_su_kien(chu))
    return TLZ['sk'][1]


def _chat_luong(now):
    """shortcut: chỉ đọc TLZ_LOG byte cuối nhật ký; nhật ký 7 ngày dài hơn thế thì lần sập cũ không có số phút, lúc đó tăng trần."""
    moc = _su_kien(now)
    sap = None if moc is None else mien.tlz_sap(moc, gat.doc_dong(os.path.join(TLZ_THU_MUC, 'nhat-ky.log'), TLZ_LOG), now)
    return mien.tlz_chat_luong(_so('nghi-sot.jsonl'), _so('bao-sai.jsonl'), sap, now)


def noi_dung(now):
    """Nội dung tro-ly-zalo.json (chưa có v, luc). Phần nào đọc lỗi thì phần đó vắng, không làm hỏng phần khác.
    Máy này không có thư mục của trợ lý thì None: không bàn nào nhận tệp."""
    if not os.path.isdir(TLZ_THU_MUC):
        return None
    nd = {'duoc': True}
    for ten, ham in (('', lambda: mien.tlz_tinh_trang(_json('trang-thai-dang-nhap.json'), now)), ('han_muc', lambda: _han_muc(now)),
                     ('chat_luong', lambda: _chat_luong(now))):
        try:
            nd.update(ham() if not ten else {ten: ham()})
        except Exception:
            logerr()
    return nd


def _chinh(ban):
    """Tên để so của một bàn: bàn chính của người ngồi bàn đó (một người dùng hai máy, cung_nguoi), không tính chữ hoa thường."""
    return tai_lieu.CHINH(ban.strip()).strip().casefold()


def _ban_chu():
    """Luật chủ 01/01/2027: số tiền API chỉ tới bàn của chủ. Chủ là dòng có chu: true trong bảng nối zalo-nguoi.json (theo uid Zalo đã xác minh, cùng cờ
    trợ lý dùng; đọc lại mỗi lượt: sửa là có hiệu lực). Bàn của chủ là bàn ghi ở dòng đó, kể cả máy thứ hai của chính người đó. Không có dòng chu
    hay dòng chu không ghi bàn thì không bàn nào nhận. Không suy bàn từ họ tên hay từ quyền."""
    return {_chinh(p['ban']) for p in mc.zalo_bot.nguoi() if p['chu'] and p['ban']}


def tlz_ghi(now=None, names=None):
    """Mỗi lượt: bàn được xem thì ghi tro-ly-zalo.json khi nội dung đổi hay đã quá TLZ_GIU giây (giờ kiểm của phần canh đổi mỗi phút, không tính là đổi);
    bàn không được xem mà đang có tệp thì đè {duoc: false} một lần. Bàn không phải của chủ nhận bản không có han_muc."""
    now = time.time() if now is None else now
    if names is None:
        with lock:
            names = [u['name'] for u in snap['staff_base']]
    nd = noi_dung(now)
    tien = _ban_chu()
    ban_nd = {True: nd or {}, False: {k: v for k, v in (nd or {}).items() if k != 'han_muc'}}      # bàn được xem chi phí; bàn khác: không có số tiền nào
    khoa = {c: json.dumps({k: v for k, v in x.items() if k != 'kiem'}, sort_keys=True, ensure_ascii=False) for c, x in ban_nd.items()}
    for n in names:
        hop = os.path.join(KHO, 'Nhan-vien', n, hop_thu.TEN)
        p = os.path.join(hop, mien.TLZ_TEN)
        try:
            if not os.path.isdir(hop):
                continue
            cu = TLZ['ghi'].get(n)
            c = _chinh(n) in tien
            if nd is None or not (c or tai_lieu.la_sep(n)):      # bàn của chủ luôn được xem: thẻ Hạn mức API chỉ ở đó
                if cu != 0 and os.path.exists(p):
                    gat.ghi_json(p, {'v': 1, 'luc': int(now), 'duoc': False}, ma_hoa='utf-8')
                    TLZ['ghi'][n] = 0
                continue
            if cu and cu[0] == khoa[c] and now - cu[1] < TLZ_GIU and os.path.exists(p):
                continue
            gat.ghi_json(p, dict(ban_nd[c], v=1, luc=int(now)), ma_hoa='utf-8', ensure_ascii=False)
            TLZ['ghi'][n] = (khoa[c], now)
        except Exception:
            logerr()


def tlz_loop():
    time.sleep(20)
    while True:
        try:
            tlz_ghi()
        except Exception:
            logerr()
        time.sleep(TLZ_NHIP)
