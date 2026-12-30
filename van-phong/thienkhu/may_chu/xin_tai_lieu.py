# -*- coding: utf-8 -*-
"""B80: xin xem tài liệu thuộc tầm người khác, phần lắp ráp của máy chủ (quy tắc ở thienkhu/bo_phan.py, đặc tả ở mục 26 của docs/GIAO-THUC.md).

File chỉ đi qua Google Drive và người giữ tự bấm Chia sẻ. Máy chủ không chép file, không gọi Drive, không đổi quyền chia sẻ: nó tìm trong sổ
mục lục (file Drive các bàn đã có), giữ sổ yêu cầu, quyết ai duyệt được, rồi báo từng bàn.

Hai đường vào, cùng một hàm kenh() (như nhắn tin B73):
- kênh bàn trong mạng nội bộ: tin xin_ds, xin_tim, xin_gui, xin_bam (kenh_ban.tin);
- hộp thư đồng bộ (mạng nào cũng chạy): bàn ghi phiếu _hop-thu\\xin-tl-gui\\<mili giây>-<mã>.json = {v, loai, d, luc}. Phiếu nằm trong thư mục
  của chính bàn nên bàn đó là người gửi. Một đường ra: _hop-thu\\xin-tl.json = {v, ds, tra, luc}; tra là {tên phiếu: câu trả lời}.
Ghi: bo-phan.json (cạnh so-do-nguoi.json, người điều hành sửa bằng lệnh của phòng Giao Việc), Nhat-ky\\xin-tai-lieu.json (sổ yêu cầu: ai xin,
ai duyệt, lúc nào), Nhat-ky\\xin-tai-lieu-hop.json (phiếu đã xét). Luồng sự kiện của trang điều hành không có tên hồ sơ."""
import hashlib
import secrets
import sqlite3

from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402
from thienkhu import bo_phan as bp_quy, giao_nguoi as gn, phien_ban, tai_lieu  # noqa: E402

XL_CF = os.path.join(KHO, '_DAU-NAO', 'bo-phan.json')
XL_SO = os.path.join(LOG_DIR, 'xin-tai-lieu.json')
XL_HOP_SO = os.path.join(LOG_DIR, 'xin-tai-lieu-hop.json')
XL_GUI, XL_NHAN = 'xin-tl-gui', 'xin-tl.json'
LOAI = ('xin_ds', 'xin_tim', 'xin_gui', 'xin_bam')
PHIEU_CO, PHIEU_TUOI, PHIEU_LUOT = 4096, 2 * 86400, 20
KQ_TOI_DA = 20
GIU_SO = 180 * 86400            # yêu cầu đã xong cũ hơn chừng này thì bỏ khỏi sổ
XL_NHIP = 10
xl_lock = threading.RLock()


def xl_moi():
    return {'day': 0, 'doi': False}


XL = xl_moi()


# ---------- đọc, ghi ----------
def cau_hinh():
    try:
        j, _ = gat.doc_json(XL_CF)
    except OSError:
        j = None
    return bp_quy.doc(j)


def _doc():
    try:
        j, _ = gat.doc_json(XL_SO)
    except OSError:
        j = None
    return bp_quy.doc_so(j)


def _ghi(so):
    gat.ghi_json(XL_SO, so, ma_hoa='utf-8', ensure_ascii=False)


def _khoa(tep):
    """Khoá đưa cho bàn thay mã Drive (băm một chiều): bàn chưa được duyệt không biết mã file, máy chủ dò lại được."""
    return hashlib.sha256(('b80:' + tep).encode('utf-8')).hexdigest()[:24]


def _tep_theo_khoa(sop, k):
    return next((m for m in sop['tep'] if _khoa(m) == k), '') if isinstance(k, str) and len(k) == 24 else ''


def gmail_cua(ban):
    """Gmail Drive của một bàn (để người giữ dán vào hộp Chia sẻ), cùng nguồn với ban-nay.json của bàn đó; chưa có thì ''."""
    nguon = mc.ban.cung_nguoi().get(ban, ban)
    try:
        g = mc.ban.gmail_ban(nguon)
        if g.get('tt') == 'co' and g.get('gmail'):
            return g['gmail']
        return mc.ban.gmail_ngoai_le(nguon) or (mc.ban.gdk_so().get(nguon) or {}).get('gmail', '')
    except Exception:
        logerr()
        return ''


def _cua_nguoi(sd, ban, cn):
    p = gn.nguoi_cua_ban(sd, ban, cn)
    return {gn._n(b) for b in (p['ban'] if p else [])} | {gn._n(ban)}


# ---------- các tin ----------
def _tim(sd, cf, cn, ban, d, now):
    q = bp_quy.mot_dong(d.get('q'), 120)
    loc = d.get('bp') if isinstance(d.get('bp'), str) else ''
    if len(tai_lieu.tu_khoa(q)) < 1:
        return {'error': 'Gõ tên tài liệu cần tìm.', 'tu_choi': True}
    ket = {}
    ds, _ = tai_lieu.tim(mc.tai_lieu.TL_DB, q, 60, khu='drive', ket=ket)
    sop, toi = phien_ban.doc(KHO), _cua_nguoi(sd, ban, cn)
    idx = phien_ban.theo_kho(sop)
    p = gn.nguoi_cua_ban(sd, ban, cn)
    ra, co = [], set()
    for x in ds:
        tep = idx.get(os.path.normcase(x['duong']))
        if not x['chu'] or gn._n(x['chu']) in toi or not tep or tep in co:
            continue
        b = bp_quy.bp_ho_so(cf, sd, x, cn)
        if loc and b != loc:
            continue
        thay = bp_quy.thay_ten(cf, sd, ban, x, b, cn)
        if not thay and ket.get('bac') == 'dong-nghia':
            continue                                        # B72: từ cùng nghĩa người khác dạy không làm lộ là có hồ sơ kín
        co.add(tep)
        giu = gn.nguoi_cua_ban(sd, x['chu'], cn)
        ra.append(dict({'k': _khoa(tep), 'bp': b, 'bp_ten': bp_quy.ten_bp(cf, b) or 'Chưa có bộ phận', 'an': not thay,
                        'duyet': bp_quy.nguoi_duyet(cf, sd, b, p['ten'] if p else '')},
                       **({'ten': x['ten'], 'giu': giu['ten'] if giu else x['chu'], 'loai': x.get('loai') or ''} if thay else {})))
        if len(ra) >= KQ_TOI_DA:
            break
    return {'q': q, 'kq': ra}


def _gui(sd, cf, cn, ban, d, now):
    p = gn.nguoi_cua_ban(sd, ban, cn)
    if not p:
        return {'error': 'Máy này chưa gắn với ai trong danh sách người của công ty: nhờ người điều hành thêm.', 'tu_choi': True}
    ly = bp_quy.mot_dong(d.get('ly'))
    if len(ly) < 3:
        return {'error': 'Ghi lý do xin xem (một dòng, ít nhất 3 chữ).', 'tu_choi': True}
    sop = phien_ban.doc(KHO)
    tep = _tep_theo_khoa(sop, d.get('k'))
    t = sop['tep'].get(tep) or {}
    x = tai_lieu.lay_duong(mc.tai_lieu.TL_DB, t['ban'][-1]['o'][-1]['kho']) if tep and t.get('ban') and not t.get('mat') else None
    if not x or not x['chu']:
        return {'error': 'Tài liệu này không còn trên Drive của công ty. Tìm lại giúp.', 'tu_choi': True}
    if gn._n(x['chu']) in _cua_nguoi(sd, ban, cn):
        return {'error': 'Tài liệu này là của bạn: mở thẳng trên Drive.', 'tu_choi': True}
    so = _doc()
    cu = bp_quy.trung(so, p['ten'], tep, now)
    if cu:
        return {'ma': cu['ma'], 'tt': cu['tt'], 'gop': True}
    ngay = time.strftime('%Y-%m-%d', time.localtime(now))
    if sum(1 for v in so['yc'].values() if gn._n(v['nguoi']) == gn._n(p['ten'])
           and time.strftime('%Y-%m-%d', time.localtime(v['luc'])) == ngay) >= bp_quy.XIN_NGAY:
        return {'error': 'Hôm nay bạn đã xin %d lần. Mai xin tiếp nhé.' % bp_quy.XIN_NGAY, 'tu_choi': True}
    b = bp_quy.bp_ho_so(cf, sd, x, cn)
    giu = gn.nguoi_cua_ban(sd, x['chu'], cn)
    ma = 'xn-%s-%s' % (time.strftime('%Y%m%d%H%M%S', time.localtime(now)), secrets.token_hex(3))
    v = so['yc'][ma] = {'ma': ma, 'tu': ban, 'nguoi': p['ten'], 'tep': tep, 'ten': x['ten'], 'bp': b, 'chu': x['chu'], 'giu': giu['ten'] if giu else x['chu'],
                        'an': not bp_quy.thay_ten(cf, sd, ban, x, b, cn), 'ly': ly, 'luc': int(now), 'tt': 'cho'}
    sep = tai_lieu.la_sep(ban)
    if sep:         # B199 (chủ 22/12): nhóm không cần xin (lay_file_khong_xin) lấy file không cần xin: đồng ý ngay, người giữ chỉ còn bước chia sẻ trên Drive
        v.update(tt='dong-y', ai=p['ten'], ai_ban=ban, luc_xet=int(now), han=int(now + bp_quy.HAN))
    _ghi(so)
    XL['doi'] = True
    emit('phong', '%s %s một hồ sơ của bộ phận %s' % (p['ten'], 'lấy' if sep else 'xin xem', bp_quy.ten_bp(cf, b) or 'chưa gán'), phong=mc.giao_nguoi.MA_PHONG)
    return {'ma': ma, 'tt': v['tt'], 'gop': False}


def _bam(sd, cf, cn, ban, d, now):
    so = _doc()
    q = d.get('q')
    v, loi = bp_quy.bam(so, cf, sd, ban, d.get('ma'), q, d.get('ly'), now, cn)
    if loi:
        return {'error': loi, 'tu_choi': True}
    _ghi(so)
    XL['doi'] = True
    ten_bp = bp_quy.ten_bp(cf, v['bp']) or 'chưa gán'
    if q in ('dong-y', 'tu-choi'):
        emit('phong', '%s %s cho %s xem một hồ sơ của bộ phận %s' % (v['ai'], 'đồng ý' if q == 'dong-y' else 'không đồng ý', v['nguoi'], ten_bp),
             phong=mc.giao_nguoi.MA_PHONG)
    elif q == 'da-chia':
        emit('phong', '%s đã chia sẻ hồ sơ cho %s trên Drive' % (v['giu'], v['nguoi']), phong=mc.giao_nguoi.MA_PHONG)
    elif q == 'da-go':
        emit('phong', '%s đã gỡ chia sẻ hồ sơ hết hạn của %s' % (v['giu'], v['nguoi']), phong=mc.giao_nguoi.MA_PHONG)
    return {'ma': v['ma'], 'tt': v['tt']}


def _gon(v, cf, ten=True):
    """Một yêu cầu cho Bàn Việc. ten: được thấy tên hồ sơ và người giữ."""
    ra = {k: v.get(k) for k in ('ma', 'nguoi', 'giu', 'bp', 'ly', 'luc', 'tt', 'ai', 'luc_xet', 'ly_tc', 'han', 'chia', 'go') if v.get(k) not in (None, '')}
    ra['bp_ten'] = bp_quy.ten_bp(cf, v['bp']) or 'Chưa có bộ phận'
    if ten:
        ra['ten'] = v['ten']
    else:
        ra.pop('giu', None)
    return ra


def _ds(sd, cf, cn, ban, now):
    p = gn.nguoi_cua_ban(sd, ban, cn)
    if not p:
        return {'ten': '', 'bo_phan': []}
    toi, sep = gn._n(p['ten']), p['quyen'] == 'cao-nhat'
    so = _doc()
    tv, chua = bp_quy.thanh_vien(cf, sd)
    yc = sorted(so['yc'].values(), key=lambda v: -v['luc'])
    cua = [dict(_gon(v, cf, not v.get('an') or v['tt'] in ('dong-y', 'het-han')), **({'tep': v['tep']} if v['tt'] == 'dong-y' else {}))
           for v in yc if gn._n(v['nguoi']) == toi][:50]
    duyet = [_gon(v, cf) for v in yc if bp_quy.duoc_duyet(cf, sd, ban, v['bp'], v['nguoi'], cn)
             and (v['tt'] == 'cho' or now - v.get('luc_xet', 0) < 7 * 86400)][:50]
    duyet = mc.zalo_bot.can_duyet(p) + duyet          # B265a: yêu cầu xin tệp qua Zalo, chỉ người duyệt trong bảng nối Zalo thấy
    giu = [v for v in yc if v.get('chu') and gn._n(v['chu']) in _cua_nguoi(sd, ban, cn)]
    chia = [dict(_gon(v, cf), tep=v['tep'], gmail=gmail_cua(v['tu'])) for v in giu if v['tt'] == 'dong-y' and not v.get('chia')][:30]
    go = [dict(_gon(v, cf), tep=v['tep'], gmail=gmail_cua(v['tu'])) for v in giu if v['tt'] == 'het-han' and not v.get('go') and v.get('chia')][:30]
    ra = {'ten': p['ten'], 'sep': sep, 'bp': bp_quy.bp_nguoi(cf, sd, p), 'han_ngay': bp_quy.HAN // 86400,
          'bo_phan': [{'ma': x['ma'], 'ten': x['ten'], 'loai': x['loai'], 'nguoi': tv.get(x['ma'], []),
                       'duyet': bp_quy.nguoi_duyet(cf, sd, x['ma'], '')} for x in cf['bo_phan']],
          'cua_toi': cua, 'can_duyet': duyet, 'can_chia': chia, 'can_go': go}
    if sep:
        ra['nhat_ky'] = [_gon(v, cf) for v in yc[:200]]
        ra['chua_bp'] = chua
    return ra


def kenh(ban, loai, d, now=None):
    """Một tin `xin_*` của bàn `ban` (đã xác thực ở kênh bàn, hay là chủ thư mục của phiếu). Trả dict JSON; lỗi thì {'error': câu cho người đọc}.
    Lỗi kèm tu_choi là máy chủ từ chối hẳn; không kèm là lỗi tạm, bàn gửi lại sau."""
    now = time.time() if now is None else now
    d = d if isinstance(d, dict) else {}
    if loai not in LOAI:
        return {'error': 'Loại tin không hợp lệ.', 'tu_choi': True}
    try:
        with xl_lock:
            sd, cf, cn = mc.giao_nguoi.so_do(), cau_hinh(), mc.ban.cung_nguoi()
            if loai == 'xin_tim':
                return _tim(sd, cf, cn, ban, d, now)
            if loai == 'xin_bam' and str(d.get('ma') or '').startswith('zl-'):      # B265a: yêu cầu xin qua Zalo có sổ riêng
                them = mc.zalo_bot.bam(gn.nguoi_cua_ban(sd, ban, cn), d, now)
                return them if 'error' in them else dict(_ds(sd, cf, cn, ban, now), **them)
            them = _gui(sd, cf, cn, ban, d, now) if loai == 'xin_gui' else _bam(sd, cf, cn, ban, d, now) if loai == 'xin_bam' else {}
            if 'error' in them:
                return them
            return dict(_ds(sd, cf, cn, ban, now), **them)
    except (OSError, ValueError, sqlite3.Error):
        logerr()
        return {'error': 'Công ty chưa ghi được lúc này. Thử lại sau ít phút.'}


# ---------- hộp thư đồng bộ ----------
def _doc_hop():
    try:
        j, _ = gat.doc_json(XL_HOP_SO)
    except OSError:
        j = None
    return {k: v for k, v in j.items() if isinstance(v, list) and len(v) == 2} if isinstance(j, dict) else {}


def _xu_ly(hs, cac, now):
    """Xét phiếu mới của mọi bàn theo thứ tự ghi, mỗi bàn nhiều nhất PHIEU_LUOT phiếu một lượt. Trả các bàn vừa có phiếu."""
    moi = set()
    for ban in cac:
        dd = os.path.join(mc.giao_hop._hop(ban), XL_GUI)
        try:
            ten = sorted(f for f in os.listdir(dd) if gn.ten_phieu(f) and ban + '/' + f[:-5] not in hs)
        except OSError:
            continue
        for f in ten[:PHIEU_LUOT]:
            try:
                with open(os.path.join(dd, f), 'rb') as fh:
                    b = fh.read(PHIEU_CO + 1)
                j = json.loads(b.decode('utf-8-sig')) if len(b) <= PHIEU_CO else None
            except (OSError, ValueError, RecursionError):
                j = None
            luc = j.get('luc') if isinstance(j, dict) else None
            if not isinstance(j, dict) or j.get('loai') not in LOAI or not isinstance(j.get('d'), dict):
                tra = {'error': 'Phiếu không đúng dạng.'}
            elif not isinstance(luc, (int, float)) or isinstance(luc, bool) or not 0 <= luc < 1e11 or now - luc > PHIEU_TUOI:     # NaN, vô cực, số quá lớn (B160)
                tra = {'error': 'Yêu cầu này ghi đã quá hai ngày nên công ty không xét. Gửi lại nếu vẫn cần.'}
            else:
                r = kenh(ban, j['loai'], j['d'], now)
                if 'error' in r and not r.get('tu_choi'):
                    break                                   # lỗi tạm: để phiếu cho lượt sau
                tra = {k: r[k] for k in ('error', 'ma', 'tt', 'gop', 'q', 'kq') if k in r}
            hs[ban + '/' + f[:-5]] = [int(now), tra]
            moi.add(ban)
    return moi


def _day(hs, cac, now):
    """xin-tl.json cho mọi bàn có người trong sơ đồ (bàn ngoài sơ đồ chỉ có tệp khi có phiếu cần trả lời)."""
    sd, cf, cn = mc.giao_nguoi.so_do(), cau_hinh(), mc.ban.cung_nguoi()
    for ban in cac:
        try:
            k = ban + '/'
            tra = dict(sorted(((x[len(k):], v[1]) for x, v in hs.items() if x.startswith(k)), reverse=True)[:20])
            with xl_lock:
                ds = _ds(sd, cf, cn, ban, now)
            if not (ds.get('ten') or tra):
                continue
            mc.giao_hop._ghi(ban, XL_NHAN, {'ds': ds if ds.get('ten') else None, 'tra': tra}, now)
        except OSError:
            logerr()


def xl_tick(now=None):
    """Xét phiếu mới, chuyển đồng ý quá hạn sang hết hạn, rồi đẩy xin-tl.json khi có gì mới và mỗi XL_NHIP giây."""
    now = time.time() if now is None else now
    cac = mc.sep_day._cac_ban()
    with xl_lock:
        so = _doc()
        het = bp_quy.het_han(so, now)
        cu = [k for k, v in so['yc'].items() if v['tt'] != 'cho' and now - max(v.get('luc_xet', 0), v.get('luc_het', 0), v['luc']) > GIU_SO
              and not (v['tt'] == 'het-han' and v.get('chia') and not v.get('go'))]
        for k in cu:
            so['yc'].pop(k)
        if het or cu:
            _ghi(so)
        for v in het:
            emit('phong', 'Hết hạn xem: nhắc %s gỡ chia sẻ hồ sơ đã cho %s xem' % (v['giu'], v['nguoi']), phong=mc.giao_nguoi.MA_PHONG)
        hs = _doc_hop()
        moi = _xu_ly(hs, cac, now)
        bo = [k for k, v in hs.items() if not isinstance(v[0], (int, float)) or now - v[0] > 3 * 86400]
        for k in bo:
            hs.pop(k)
        if moi or bo:
            gat.ghi_json(XL_HOP_SO, hs, ma_hoa='utf-8', ensure_ascii=False)
        day = bool(moi or het or XL['doi']) or not 0 <= now - XL['day'] < XL_NHIP
        if day:
            XL['doi'], XL['day'] = False, now
    if day:
        _day(hs, cac, now)


def xl_loop():
    time.sleep(30)
    while True:
        try:
            xl_tick()
        except Exception:
            logerr()
        time.sleep(3)


# ---------- phòng Giao Việc trên trang điều hành ----------
def tom_tat(now=None):
    """Bảng bộ phận và nhật ký xin xem cho thẻ phòng Giao Việc. Không có tên hồ sơ."""
    sd, cf = mc.giao_nguoi.so_do(), cau_hinh()
    tv, chua = bp_quy.thanh_vien(cf, sd)
    with xl_lock:
        yc = sorted(_doc()['yc'].values(), key=lambda v: -v['luc'])
    chu = {'cho': 'Đang chờ', 'dong-y': 'Đồng ý', 'tu-choi': 'Từ chối', 'het-han': 'Hết hạn', 'huy': 'Người xin huỷ'}
    return {'bo_phan': [[x['ten'], ', '.join(tv.get(x['ma'], [])) or 'Chưa có ai: chỉ sếp duyệt', ', '.join(x['loai']) or '-'] for x in cf['bo_phan']],
            'chua_bp': chua, 'trong': [x['ten'] for x in cf['bo_phan'] if x['ma'] != bp_quy.GIAM_DOC and not tv.get(x['ma'])],
            'xin': [[time.strftime('%d/%m %H:%M', time.localtime(v['luc'])), v['nguoi'], bp_quy.ten_bp(cf, v['bp']) or '-', chu[v['tt']], v.get('ai') or '-']
                    for v in yc[:40]],
            'xin_cho': sum(1 for v in yc if v['tt'] == 'cho')}


def xl_sua(lenh, gia_tri):
    """Lệnh bộ phận của phòng Giao Việc (người điều hành gõ trên trang). Có hiệu lực ngay ở lần tìm và lần bấm kế tiếp."""
    with xl_lock:
        cf, loi = bp_quy.sua(cau_hinh(), mc.giao_nguoi.so_do(), lenh, gia_tri, mc.giao_nguoi.cac_ban())
        if cf is None:
            return {'error': loi}
        gat.ghi_json(XL_CF, cf, bak=True, ma_hoa='utf-8', ensure_ascii=False, indent=1)
        XL['doi'] = True
    emit('phong', 'Người điều hành sửa bộ phận: ' + loi, phong=mc.giao_nguoi.MA_PHONG)
    return {'msg': loi, 'hoi_ngay': True}
