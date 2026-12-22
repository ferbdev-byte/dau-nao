# -*- coding: utf-8 -*-
"""B65: giao việc thông minh (quy tắc ở thienkhu/giao_nguoi.py). Người quyền cao nhất thả đoạn chữ (kèm file trong Drive của mình) vào
Bàn Việc; máy chủ đọc hiểu, đề xuất người nhận theo sơ đồ người và bảng năng lực, ghi việc, làm trọng tài khi nhiều người bấm cùng lúc.

Bàn nói chuyện qua kênh bàn (B44), tin `giao_*` (docs/GIAO-THUC.md mục 23): giao_doc (đọc hiểu + đề xuất), giao_gui (giao, hay gộp vào việc
trùng), giao_ds (việc người này được thấy), giao_bam (một bấm trên thẻ việc), giao_ql (B70: bảng tổng quan của màn Quản lý). Mọi tin xét dưới một khoá, theo thứ tự tới máy chủ.
Đọc: so-do-nguoi.json (cạnh cau-hinh.json, chưa có thì chép từ so-do-nguoi.mau.json), danh sách file Drive của bàn, sổ phiên bản.
Ghi: so-do-nguoi.json (lệnh của phòng Giao Việc, học "khách X do Y phụ trách"), sổ Nhat-ky\\giao-viec.json. Không ghi Drive, không đổi
quyền chia sẻ, không chép file sang bàn khác: người nhận xem trước từ bản máy chủ đã kéo, mở file trên Drive bằng quyền của chính họ.
Tính năng tắt tới khi sơ đồ có ít nhất hai người có bàn thật.
"""
import hashlib

from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402
from thienkhu import giao_nguoi as gn, phien_ban, sep_day as sd_quy, bang_quan_ly as bql, duyet as dv_quy, so_lay  # noqa: E402

GN_SO_DO = os.path.join(KHO, '_DAU-NAO', 'so-do-nguoi.json')
GN_MAU = os.path.join(HERE, 'so-do-nguoi.mau.json')
GN_FILE = os.path.join(LOG_DIR, 'giao-viec.json')
MA_PHONG = 'giao-viec'


def _so_conf(k, env, mac):
    try:
        return max(1, int(conf(k, env, mac)))
    except (TypeError, ValueError):
        return mac


GN_TU_GIAO = str(conf('tu_giao', 'DAUNAO_TU_GIAO', '0')) == '1'     # bật thì Bàn Việc giao luôn người được đề xuất chắc chắn, không chờ bấm
GN_NHAC = _so_conf('giao_nhac_phut', 'DAUNAO_GIAO_NHAC_PHUT', 30)    # chưa ai nhận sau chừng này phút giờ làm thì nhắc
GN_VANG = _so_conf('giao_vang_gio', 'DAUNAO_GIAO_VANG_GIO', 4)       # người giữ việc không mở Bàn Việc chừng này giờ làm thì báo người giao
GN_CHUYEN = _so_conf('giao_chuyen_gio', 'DAUNAO_GIAO_CHUYEN_GIO', 4)  # người được chuyển không trả lời chừng này giờ làm thì việc ở lại
GN_GIO = tuple(h + m / 60 for h, m in (hhmm('gio_lam_tu', '07:30'), hhmm('gio_lam_den', '17:30')))   # B70: giờ làm (thứ hai tới thứ bảy) để tính và gửi nhắc
GN_DUYET = _so_conf('nhac_duyet_gio', 'DAUNAO_NHAC_DUYET_GIO', 4)    # B70: file chờ duyệt quá chừng này giờ làm thì nhắc người duyệt, mỗi ngày một lần
GN_TOM_TAT_GIO = hhmm('tom_tat_cuoi_ngay', '17:00')                 # B70: giờ lập tóm tắt cuối ngày cho người quyền cao nhất
GN_TOM_TAT = os.path.join(LOG_DIR, 'tom-tat-cuoi-ngay.json')
gn_lock = threading.RLock()
QL_CHO = {'luc': 0, 'ds': []}  # B70: hàng chờ duyệt đọc lại từ sổ phiên bản nhiều nhất mỗi phút một lần
CLAUDE_DOC = {}              # mã băm đoạn chữ -> {'tt': 'dang'|'xong'|'loi', 'kq', 'luc'}: Claude máy chủ đọc hiểu, chạy nền


# ---------- đọc, ghi ----------
def so_do():
    """Sơ đồ người đã lọc. Chưa có tệp thì chép từ tệp mẫu trong kho mã (6 người văn phòng, ô chưa biết để trống)."""
    if not os.path.exists(GN_SO_DO):
        try:
            with open(GN_MAU, encoding='utf-8') as f:
                ghi_so_do(gn.doc_so_do(json.load(f)))
        except (OSError, ValueError):
            logerr()
    try:
        j, _ = gat.doc_json(GN_SO_DO)
    except OSError:
        j = None
    return gn.doc_so_do(j)


def ghi_so_do(sd):
    gat.ghi_json(GN_SO_DO, sd, bak=True, ma_hoa='utf-8', ensure_ascii=False, indent=1)


def _doc():
    try:
        j, _ = gat.doc_json(GN_FILE)
    except OSError:
        j = None
    return gn.doc_so(j)


def _ghi(so):
    gat.ghi_json(GN_FILE, so, ma_hoa='utf-8', ensure_ascii=False)


def cac_ban():
    return mc.sep_day._cac_ban()


def luc_ban():
    """{bàn: lần cuối bàn nói với máy chủ}: Bàn Việc kể máy (may-nay.json) hay nói qua kênh bàn."""
    with lock:
        ra = {u['name']: int(u.get('may_nay_luc') or 0) for u in snap.get('staff_base', [])}
    for b, t in mc.kenh_ban.KB['ban'].items():
        ra[b] = max(ra.get(b, 0), int(t or 0))
    return ra


def _tep_cua(p, cn, ma='', ten=''):
    """File trong Drive của người p (mọi bàn của họ, bàn phụ theo bàn chính) mà máy chủ đã thấy: {'ma', 'ten'} hay None."""
    if not (ma or ten):
        return None
    ngan = mc.duyet._ngan(time.time())
    for b in p['ban'] + [cn[b] for b in p['ban'] if b in cn]:
        t = sd_quy.tim_tep((ngan.get(b) or {}).get('tep'), {'tep': ma, 'ten': ten})
        if t:
            return t
    return None


def _xem():
    return mc.sep_day._xem_truoc(phien_ban.doc(KHO))


# ---------- Claude máy chủ đọc hiểu (khi có; không có thì quy tắc tự đủ) ----------
def co_claude():
    return bool(mc.ky_nang_tt.KN_BAT and os.path.exists(CLAUDE))


def _claude_doc(chu, sd, now):
    """Chạy nền một lượt Claude không công cụ đọc đoạn chữ; kết quả kiểm lại bằng gn.kiem_claude (không nhận gì không có trong đoạn chữ)."""
    k = hashlib.sha256(chu.encode('utf-8')).hexdigest()[:24]
    x = CLAUDE_DOC.get(k)
    if x:
        return x
    for cu in [c for c, y in list(CLAUDE_DOC.items()) if now - y['luc'] > 3600]:
        CLAUDE_DOC.pop(cu, None)
    x = CLAUDE_DOC[k] = {'tt': 'dang', 'kq': {}, 'luc': now}

    def chay():
        try:
            out, loi = mc.tro_ly.dau_nao_nghi(gn.loi_claude(sd, chu, now), doc_kho=False, het_gio=120)
            x.update(tt='loi' if loi else 'xong', kq={} if loi else gn.kiem_claude(sd, chu, out, now))
        except Exception:
            x['tt'] = 'loi'
            logerr()
    threading.Thread(target=chay, daemon=True).start()
    return x


# ---------- tin kênh bàn ----------
def _ten_viec(v):
    return v['tieu_de'] or (v['noi_dung'].split('\n')[0][:60] if v['noi_dung'] else v['ten_tep'])


def la_quan_ly(sd, p, ban, cn):
    """B70: bàn có màn Quản lý: người quyền cao nhất trong sơ đồ, hay bàn người duyệt (nguoi_duyet; bàn phụ theo bàn chính)."""
    return bool(p and p['quyen'] == 'cao-nhat') or bool({dv_quy.khoa(b) for b in (ban, cn.get(ban)) if b} & mc.duyet.dv_quyen())


def _chung(sd, p, now, ql=False):
    """Phần chung của mọi câu trả lời. B73: người quyền cao nhất (người giao việc) nhận thêm ở mỗi người: máy đang mở Bàn Việc hay không,
    mảng phụ trách, loại việc làm được, để màn Giao việc nói rõ giao cho ai trước khi gõ."""
    cb, cao = cac_ban(), bool(p and p['quyen'] == 'cao-nhat')
    mo = mc.nhan_tin._dang_mo(sd, now) if cao else ()

    def nguoi(q):
        r = {'ten': q['ten'], 'co_ban': bool(gn.co_ban(q, cb)), 'vai_tro': q['vai_tro']}
        if cao:
            r.update(mo=any(b in mo for b in gn.co_ban(q, cb)), phu_trach=q['phu_trach'],
                     lam_duoc=[x['ten'] for x in sd['loai_viec'] if gn._n(q['ten']) in {gn._n(t) for t in x['nguoi']}])
        return r
    return {'bat': gn.bat(sd, cb), 'ten': p['ten'] if p else '', 'cao_nhat': cao, 'quan_ly': ql, 'tu_giao': GN_TU_GIAO,
            'claude': co_claude(), 'loai_viec': [{'ma': x['ma'], 'ten': x['ten'], 'buoc': [{'ma': b['ma'], 'ten': b['ten']} for b in x['buoc']],
                                                   'nguoi': x['nguoi']} for x in sd['loai_viec']],
            'nguoi': [nguoi(q) for q in sd['nguoi']], 'luc': int(now)}


# B140: phần thêm cho bảng Quản lý, phần khác của máy chủ đăng ký (may_chu/phong.py): khoá -> (xem(bàn) -> dữ liệu hay None, bam(bàn, d) -> dict)
QL_THEM = {}


def kenh(ban, loai, d, now=None):
    """Một tin `giao_*` của bàn `ban` (đã xác thực ở kênh). Trả dict JSON; lỗi thì {'error': câu cho người đọc}."""
    now = time.time() if now is None else now
    d = d if isinstance(d, dict) else {}
    try:
        with gn_lock:
            sd, cn = so_do(), mc.ban.cung_nguoi()
            p = gn.nguoi_cua_ban(sd, ban, cn)
            ql = la_quan_ly(sd, p, ban, cn)
            if loai == 'giao_ql':           # B70: bàn thường không được hỏi bảng tổng quan
                if not ql:
                    return {'error': 'Chỉ người quản lý xem được bảng này.'}
                r = _ql(sd, now, bool(p and p['quyen'] == 'cao-nhat'))
                for k, (xem, _) in QL_THEM.items():      # B140: phần thêm của một bàn (xem trả None với bàn khác)
                    x = xem(ban)
                    if x is not None:
                        r[k] = x
                return r
            if loai == 'giao_bam' and ql and d.get('them') in QL_THEM:     # B140: nút của phần thêm; phần đó tự xét bàn
                return QL_THEM[d['them']][1](ban, d)
            if not p:                       # bàn ngoài sơ đồ: không thấy tên người, bảng năng lực hay việc nào
                if loai == 'giao_ds':
                    return dict({'bat': False, 'ten': '', 'cao_nhat': False}, **({'quan_ly': True} if ql else {}))
                return {'error': 'Bàn này chưa có trong sơ đồ người: nhờ người điều hành thêm.'}
            chung = _chung(sd, p, now, ql)
            if loai == 'giao_ds':
                return dict(chung, **gn.cho_nguoi(_doc(), sd, p['ten'], _xem(), now))
            if loai not in ('giao_doc', 'giao_gui', 'giao_bam'):
                return {'error': 'Loại tin không hợp lệ.'}
            if not chung['bat']:
                return dict(chung, error='Giao việc chưa bật: sơ đồ người cần ít nhất hai người có bàn. Nhờ người điều hành điền bàn.')
            ra = {'giao_doc': _doc_hieu, 'giao_gui': _gui, 'giao_bam': _bam}[loai](sd, p, ban, cn, d, now)
            return dict(chung, **ra)
    except OSError:
        logerr()
        return {'error': 'Công ty chưa ghi được lúc này. Thử lại sau ít phút.'}


def _doc_hieu(sd, p, ban, cn, d, now):
    """Đọc hiểu đoạn chữ (quy tắc; Claude máy chủ nếu có và quy tắc chưa chắc), rồi đề xuất người nhận. Người giao sửa ô nào trên thẻ xác
    nhận (khách, số, loại, bước, hạn) thì gửi lại kèm ô đó: máy chủ xếp lại theo ô đã sửa."""
    if p['quyen'] != 'cao-nhat':
        return {'error': 'Chỉ người quyền cao nhất mới giao việc được.'}
    so = _doc()
    chu = gn.doan_van(d.get('chu'))
    tep = None
    if isinstance(d.get('tep'), str) and d['tep']:
        tep = _tep_cua(p, cn, ma=d['tep'])
        if not tep:
            return {'error': 'Công ty chưa thấy file này trong Drive của bạn. Chờ một lát rồi thử lại.'}
    doc = gn.doc_hieu(sd, so, chu + ('\n' + str(tep.get('ten') or '') if tep else ''), now)
    claude = ''
    if not doc['ro'] and chu and co_claude():
        c = _claude_doc(chu, sd, now)
        claude = c['tt']
        if c['tt'] == 'xong':
            doc = gn.gop_claude(sd, doc, c['kq'])
    for f in ('khach', 'sdt', 'loai', 'buoc', 'han'):              # ô người giao vừa sửa trên thẻ xác nhận
        if isinstance(d.get(f), str):
            doc = gn.sua_o(sd, so, doc, f, d[f], now)
    return {'doc': doc, 'de_xuat': gn.chon(sd, so, doc['khach'], doc['loai'], p['ten'], luc_ban(), now, goi_ten=doc.get('goi_ten', ''), chac=doc['ro']),
            'trung': gn.trung(so, doc['khach'], doc['loai']), 'claude_doc': claude,
            'tep': {'ma': tep['ma'], 'ten': tep.get('ten') or ''} if tep else None}


def _gui(sd, p, ban, cn, d, now):
    so = _doc()
    mid = d.get('id') if isinstance(d.get('id'), str) and 0 < len(d.get('id')) <= 40 else ''
    if isinstance(d.get('gop'), str) and d['gop']:          # gộp vào việc trùng đang mở thay vì giao thêm việc mới
        v, loi, doi = gn.tra_loi(so, sd, ban, cn, d['gop'], 'gop', {'chu': d.get('noi_dung'), 'id': mid}, now)
        if loi or not v:
            return {'error': loi or 'Không thấy việc này.'}
        if doi:
            _ghi(so)
            emit('phong', '%s gộp thêm vào việc “%s” của %s' % (p['ten'], _ten_viec(v), v['den'] or v['tu']), phong=MA_PHONG)
        return {'msg': 'Đã gộp vào việc đang có của %s.' % (v['den'] or v['tu']), 'ma': d['gop']}
    if mid:
        cu = next((m for m, v in so['viec'].items() if mid in v.get('ids', [])), None)
        if cu:
            return {'msg': 'Việc này đã giao rồi.', 'ma': cu}
    x = dict(d)
    if isinstance(d.get('tep'), str) and d['tep']:
        t = _tep_cua(p, cn, ma=d['tep'])
        if not t:
            return {'error': 'Công ty chưa thấy file này trong Drive của bạn. Chờ một lát rồi giao lại.'}
        x['ten_tep'] = t.get('ten') or ''
    doc = gn.doc_hieu(sd, so, gn.doan_van(d.get('noi_dung')), now)
    ma = 'gv-%s-%03d' % (time.strftime('%Y%m%d-%H%M%S', time.localtime(now)), int(now * 1000) % 1000)
    while ma in so['viec']:
        ma += 'a'
    v, loi = gn.giao(so, sd, ban, cn, x, ma, now)
    if loi:
        return {'error': loi}
    if mid:
        v['ids'] = [mid]
    gn.hoc_tu(so, v['noi_dung'], v['loai'], doc)
    h = gn.hoc_ghi(so, v, now)
    _ghi(so)
    _tu_hoc(sd, h)
    emit('phong', '%s giao việc “%s” cho %s%s' % (v['tu'], _ten_viec(v), v['den'] or ('ai nhận trước trong ' + ', '.join(v['ung'])),
                                               (' (đổi người %d lần)' % v['doi']) if v['doi'] else ''), phong=MA_PHONG)
    cb = cac_ban()
    chua = [t for t in ([v['den']] if v['den'] else v['ung']) if not gn.co_ban(gn.tim(sd, t) or {'ban': []}, cb)]
    if chua:                           # B73: không giao âm thầm cho người chưa nhận được việc trên máy
        return {'msg': 'Đã giao. %s chưa có Bàn Việc nên việc chờ tới khi người đó cài Bàn Việc.' % ', '.join(chua), 'ma': ma}
    return {'msg': 'Đã giao cho %s. Chờ người nhận bấm Nhận.' % (v['den'] or ' hay '.join(v['ung'])), 'ma': ma}


def _tu_hoc(sd, h):
    """Đủ hoc_tu_nhan lần cùng người cho một khách thì tự ghi vào sơ đồ, không chờ người điều hành duyệt (0: luôn chờ duyệt)."""
    if not h or not sd['hoc_tu_nhan']:
        return
    ten, n = max(h['nguoi'].items(), key=lambda kv: kv[1])
    if n >= sd['hoc_tu_nhan'] and gn.hoc_ap(sd, h['ten'], ten):
        ghi_so_do(sd)


CAU = {'nhan': '%(ai)s đã nhận việc “%(viec)s” của %(tu)s', 'tra': '%(ai)s trả việc “%(viec)s” về %(tu)s: %(ly)s',
       'chuyen': '%(ai)s chuyển việc “%(viec)s” cho %(cho)s: %(ly)s', 'xong': '%(ai)s nộp kết quả việc “%(viec)s”',
       'nop_phan': '%(ai)s nộp phần của mình trong việc “%(viec)s”', 'duyet': '%(ai)s duyệt xong việc “%(viec)s”',
       'tra_lai': '%(ai)s trả lại việc “%(viec)s” cho %(den)s: %(ly)s', 'sua': '%(ai)s sửa việc “%(viec)s”',
       'huy': '%(ai)s huỷ việc “%(viec)s”', 'giao_lai': '%(ai)s thu hồi và giao lại việc “%(viec)s” cho %(den)s',
       'uu_tien': '%(ai)s đổi mức ưu tiên việc “%(viec)s”', 'nhac': '%(ai)s nhắc %(den)s làm việc “%(viec)s”'}


def _bam(sd, p, ban, cn, d, now):
    so = _doc()
    ma, lenh = d.get('ma'), d.get('lenh')
    x = dict(d)
    if lenh in ('xong', 'nop_phan') and (d.get('tep') or d.get('ten_tep')):
        dich = gn.tim(sd, ((so['viec'].get(ma) or {}).get('den') if isinstance(ma, str) else '') or '') or p
        t = _tep_cua(dich if lenh == 'xong' else p, cn, ma=d.get('tep') if isinstance(d.get('tep'), str) else '',
                     ten=d.get('ten_tep') if isinstance(d.get('ten_tep'), str) else '')
        x['co_tep'] = bool(t)
        if t:
            x['tep'], x['ten_tep'] = t['ma'], t.get('ten') or d.get('ten_tep') or ''
    v, loi, doi = gn.tra_loi(so, sd, ban, cn, ma, lenh, x, now)
    if not v:
        return {'error': loi}
    if doi:
        if lenh == 'nhan' and v['kieu'] == 'ai_truoc' and gn._n(v['den']) == gn._n(p['ten']) and len(v['nhan']) == 1:
            gn.hoc_ghi(so, v, now)          # gửi kiểu ai nhận trước: lúc có người nhận mới biết khách do ai làm
        _ghi(so)
        if lenh in CAU and not (lenh == 'xong' and v['tt'] == 'nop'):
            emit('phong', CAU[lenh] % {'ai': p['ten'], 'viec': _ten_viec(v), 'tu': v['tu'], 'den': v['den'], 'ly': v['ly_do'] or gn.dong(d.get('ly_do'), 300),
                                       'cho': (v['chuyen'] or {}).get('cho', '')}, phong=MA_PHONG)
    ra = dict(gn.cho_nguoi(so, sd, p['ten'], _xem(), now))
    if loi:
        ra['error'] = loi
    elif lenh == 'xong' and v['tt'] == 'nop':
        ra['msg'] = 'Đã nộp. Công ty đang chờ file về từ Drive; có file rồi mới báo người giao.'
    else:
        ra['msg'] = 'Đã ghi.'
    return ra


# ---------- B70: bảng tổng quan của màn Quản lý ----------
def _cho_duyet(now):
    """File chờ duyệt chưa ai xét [(bàn, tên đã che chữ giống bí mật, lúc vào Chờ duyệt)], đọc lại nhiều nhất mỗi phút một lần."""
    if now - QL_CHO['luc'] >= 60 or now < QL_CHO['luc']:
        ds = dv_quy.qua_han(phien_ban.doc(KHO), mc.duyet._ngan(now), now, 0)
        QL_CHO.update(luc=now, ds=[(b, so_lay.che(ten, mc.duyet._nhay), tu) for b, ten, tu in ds])
    return QL_CHO['ds']


def _may(sd, now):
    """Mỗi bàn có thật của sơ đồ: lần cuối hoạt động, cửa sổ Bàn Việc đang mở (kênh bàn hỏi trong 90 giây, hay may-nay.json kể mở trong
    3 phút), nấc Drive, lời kêu giúp."""
    lb, kb, ra = luc_ban(), mc.kenh_ban.KB['ban'], {}
    for p in sd['nguoi']:
        for b in gn.co_ban(p, cac_ban()):
            hop = os.path.join(KHO, 'Nhan-vien', b, hop_thu.TEN)
            mn = hop_thu.may_nay(hop, now, cho_cu=True) or {}   # B71: không có kênh bàn thì Bàn Việc kể cửa sổ đang mở qua may-nay.json (B73: nhận cả tệp cũ để máy đang tắt vẫn biết bản; "mở" vẫn xét tuổi ở dưới)
            mo = now - (kb.get(b) or 0) < 90 or bool((mn.get('giao') or {}).get('mo') and now - (mn.get('luc') or 0) < 180)
            ra[b] = {'luc': lb.get(b, 0), 'mo': mo, 'drive': mc.ban.drive_ban(b), 'ban': mn.get('ban') or 0,   # B73: bản Bàn Việc máy tự kể
                     'giup': hop_thu.can_giup(hop, now), 'ke': mn.get('luc') or 0}
    return ra


def _ql(sd, now, cao_nhat=False):
    """Bảng tổng quan, kèm file đã nhắc người duyệt hôm nay; tóm tắt cuối ngày chỉ cho người quyền cao nhất."""
    so, cd, may = _doc(), _cho_duyet(now), _may(sd, now)
    ra = bql.tong_quan(so, sd, may, cd, now)
    ph = hop_thu.ban_phat_hanh(mc.phat_hanh.PH_DIR) or {}       # B171: bàn đang mở máy mà chạy bản cũ quá 24 giờ, cho thẻ Cần bạn quyết
    ra['can']['ban_cu'] = mien.ban_cu_lau({b: m['ban'] for b, m in may.items() if mien.loi_ke_con_moi(m['ke'], now)}, ph.get('phien_ban'), ph.get('luc'), now)
    ra['nhac_duyet'] = bql.duyet_hom_nay(cd, so.get('nhac_duyet') or {}, now)
    ra['cuoi_ngay'] = tt_doc() if cao_nhat else []
    return ra


# ---------- B70: tóm tắt cuối ngày (Nhat-ky\tom-tat-cuoi-ngay.json, 14 ngày) ----------
def tt_doc():
    try:
        j, _ = gat.doc_json(GN_TOM_TAT)
    except OSError:
        j = None
    return j if isinstance(j, list) else []


def _tom_tat(so, sd, now):
    """Đến giờ tóm tắt của một ngày làm việc mà chưa có bản hôm nay: lập bản quy tắc, ghi sổ; có Claude thì chạy nền viết bản ngắn
    chỉ từ các câu quy tắc đó (phiên không công cụ), xong thì ghi thêm vào cùng bản."""
    t = datetime.datetime.fromtimestamp(now)
    if t.weekday() == 6 or (t.hour, t.minute) < GN_TOM_TAT_GIO:
        return None
    ds = tt_doc()
    if any(x.get('ngay') == t.date().isoformat() for x in ds if isinstance(x, dict)):
        return None
    tt = bql.tom_tat_ngay(so, sd, _may(sd, now), _cho_duyet(now), now)
    gat.ghi_json(GN_TOM_TAT, bql.giu_tom_tat(ds, tt, now), ma_hoa='utf-8', ensure_ascii=False)
    if co_claude():
        def chay():
            try:
                out, loi = mc.tro_ly.dau_nao_nghi(bql.loi_tom_tat(tt), doc_kho=False, het_gio=120)
                if not loi and out.strip():
                    with gn_lock:
                        ds2 = tt_doc()
                        for x in ds2:
                            if isinstance(x, dict) and x.get('ngay') == tt['ngay']:
                                x['ngan'] = gn.dong(out, 600)
                        gat.ghi_json(GN_TOM_TAT, ds2, ma_hoa='utf-8', ensure_ascii=False)
            except Exception:
                logerr()
        threading.Thread(target=chay, daemon=True).start()
    return tt


# ---------- việc đến giờ ----------
def gn_tick(now=None):
    """Người rời sơ đồ, quyết định duyệt của B59 trên file kết quả, file nộp đã về chưa, các lời nhắc. Ghi sổ khi có đổi."""
    now = time.time() if now is None else now
    with gn_lock:
        sd, so = so_do(), _doc()
        doi = _nhac_ql(so, sd, now)
        if doi:
            _ghi(so)
            for c in doi:
                emit('phong', c, phong=MA_PHONG)
        if not so['viec']:
            return
        cn, doi = mc.ban.cung_nguoi(), []
        for ma, v, ten in gn.ra_khoi_so_do(so, sd, now):
            doi.append('Việc “%s” quay về %s: %s không còn trong sơ đồ người' % (_ten_viec(v), v['tu'], ten))
        sop = phien_ban.doc(KHO)
        for ma, v, lenh in gn.theo_duyet(so, lambda tep: phien_ban.ket_qua(sop['tep'].get(tep)), now):
            doi.append((CAU[lenh] % {'ai': v['tu'], 'viec': _ten_viec(v), 'den': v['den'], 'ly': v['ly_do']}) + ' (qua hàng chờ duyệt)')

        def co_tep(v):
            p = gn.tim(sd, v['den'])
            t = _tep_cua(p, cn, ma=v['ket']['tep'], ten=v['ket']['ten_tep']) if p else None
            s = sop['tep'].get(t['ma']) if t else None
            return t['ma'] if s and s.get('ban') and not s.get('mat') else ''
        for ma, v, kq in gn.cho_file(so, co_tep, now):
            doi.append('%s nộp kết quả việc “%s”' % (v['den'], _ten_viec(v)) if kq == 've' else
                       'File kết quả việc “%s” chưa về máy chủ sau một ngày: báo %s nộp lại' % (_ten_viec(v), v['den']))
        for ma, v, loai, goi in gn.nhac(so, sd, luc_ban(), now, GN_NHAC, GN_VANG, GN_CHUYEN, GN_GIO):
            doi.append({'cho': 'Chưa ai nhận việc “%s” của %s sau %d phút giờ làm' % (_ten_viec(v), v['tu'], GN_NHAC),
                        'sap_han': 'Việc “%s” (%s làm) sắp tới hạn mà chưa nộp' % (_ten_viec(v), v['den']),
                        'qua_han': 'Việc “%s” (%s làm) quá hạn mà chưa nộp' % (_ten_viec(v), v['den']),
                        'vang': '%s đang giữ việc “%s” nhưng %d giờ làm nay không mở Bàn Việc%s' % (
                            v['den'], _ten_viec(v), GN_VANG, ('; có thể giao lại cho ' + goi) if goi else ''),
                        'chuyen': '%s không trả lời việc “%s” được chuyển: việc ở lại %s' % (goi, _ten_viec(v), v['den'])}[loai])
        if doi:
            _ghi(so)
        for c in doi:
            emit('phong', c, phong=MA_PHONG)


def _nhac_ql(so, sd, now):
    """B70, chạy cả khi chưa có việc nào: nhắc người duyệt file chờ lâu (sổ giao việc giữ dấu mỗi ngày), lập tóm tắt cuối ngày.
    Trả các câu cho dòng sự kiện; có câu nhắc duyệt thì sổ đã đổi."""
    if not (mc.duyet.dv_quyen() or any(p['quyen'] == 'cao-nhat' for p in sd['nguoi'])):     # không có ai để nhắc
        return []
    da = so.setdefault('nhac_duyet', {})
    ra = ['File “%s” của %s chờ duyệt quá %d giờ làm: nhắc người duyệt' % (ten, b, GN_DUYET)
          for b, ten, tu in bql.nhac_duyet(_cho_duyet(now) if gn.trong_gio_lam(now, GN_GIO) else [], da, now, GN_DUYET, GN_GIO)]
    try:
        if any(p['quyen'] == 'cao-nhat' for p in sd['nguoi']) and _tom_tat(so, sd, now):
            emit('phong', 'Đã lập tóm tắt cuối ngày cho người quyền cao nhất', phong=MA_PHONG)
    except OSError:
        logerr()
    return ra


def gn_loop():
    time.sleep(30)
    while True:
        try:
            gn_tick()
        except Exception:
            logerr()
        time.sleep(30)


# ---------- phòng Giao Việc trên trang điều hành ----------
def tinh_trang(now=None):
    """Trạng thái cho thẻ phòng: tóm tắt sơ đồ, số việc, đề xuất học chờ duyệt. Không có nội dung việc."""
    now = time.time() if now is None else now
    with gn_lock:
        sd, so, cb = so_do(), _doc(), cac_ban()
    mo = [v for v in so['viec'].values() if v['tt'] in gn.MO_HET]
    return {'bat': gn.bat(sd, cb), 'so_nguoi': len(sd['nguoi']), 'co_ban': sum(1 for p in sd['nguoi'] if gn.co_ban(p, cb)),
            'dong': gn.tom_tat(sd, cb), 'loai': ['%s (%s): %s' % (x['ten'], x['ma'], ', '.join(x['nguoi']) or 'chưa ai') for x in sd['loai_viec']],
            'mo': len(mo), 'cho_nhan': sum(1 for v in mo if v['tt'] == 'cho'), 'cho_xem': sum(1 for v in mo if v['tt'] == 'xem'),
            'hoc': gn.hoc_de_xuat(so, sd)[:10], 'hoc_tu_nhan': sd['hoc_tu_nhan'], 'tin': mc.nhan_tin.thong_ke(now), 'xin': mc.xin_tai_lieu.tom_tat(now),
            'luc': int(now)}


def sua(lenh, gia_tri):
    """Lệnh của phòng Giao Việc (người điều hành gõ trên trang): sửa người, bỏ người, sửa bảng năng lực, duyệt hay bỏ một đề xuất học."""
    if lenh in ('bp_gan', 'bp_loai', 'bp_them'):      # B80: bộ phận (gán người, gán loại giấy tờ, thêm bộ phận)
        return mc.xin_tai_lieu.xl_sua(lenh, gia_tri)
    with gn_lock:
        sd, so = so_do(), _doc()
        if lenh == 'sua_nguoi':
            moi, loi = gn.sua_nguoi(sd, gia_tri)
        elif lenh == 'bo_nguoi':
            moi, loi = gn.bo_nguoi(sd, gia_tri)
        elif lenh == 'sua_loai':
            moi, loi = gn.sua_loai(sd, gia_tri)
        elif lenh in ('hoc_ok', 'hoc_bo'):
            x = next((x for x in gn.hoc_de_xuat(so, sd) if gn._kd(x['khach']) == gn._kd(gia_tri)), None)
            if not x:
                return {'error': 'Không có đề xuất học cho khách đó (gõ đúng tên khách trên thẻ).'}
            if lenh == 'hoc_bo':
                so['hoc'][gn._kd(x['khach'])]['bo'] = x['nguoi']
                _ghi(so)
                return {'msg': 'Đã bỏ đề xuất khách %s do %s phụ trách.' % (x['khach'], x['nguoi']), 'hoi_ngay': True}
            gn.hoc_ap(sd, x['khach'], x['nguoi'])
            moi, loi = sd, 'Đã ghi: khách %s do %s phụ trách.' % (x['khach'], x['nguoi'])
        else:
            return {'error': 'Phòng này không nhận lệnh đó.'}
        if moi is None:
            return {'error': loi}
        ghi_so_do(moi)
    emit('phong', 'Người điều hành sửa sơ đồ người: ' + loi, phong=MA_PHONG)
    return {'msg': loi, 'hoi_ngay': True}
