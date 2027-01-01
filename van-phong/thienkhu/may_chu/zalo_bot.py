# -*- coding: utf-8 -*-
"""B265a: cổng /api/zalo cho bot Zalo chạy trên cùng máy host (C:\\Orca\\zalo-ca-nhan). Quy tắc thuần ở thienkhu/zalo_bot.py.

Cổng chỉ nghe 127.0.0.1 như mọi /api; mỗi lời gọi kèm khoá bí mật (X-Khoa-Zalo) đọc từ tệp ngoài git (zalo_khoa_tep). Thiếu tệp khoá thì
cổng từ chối mọi lời gọi. Máy chủ không gọi ra Zalo: việc cần gửi (tệp đã được duyệt) nằm trong hàng 'viec', bot tự lấy.
Ghi: Nhat-ky\\zalo-bot-YYYY-MM.jsonl (mỗi lần gửi, từ chối, xin, duyệt, gỡ chặn: lúc, uid, người, tệp, lý do), Nhat-ky\\zalo-xin.json (yêu cầu
xin tệp của người chỉ được xin, người duyệt bấm trên Bàn Việc, màn Xin tài liệu), sổ lấy tài liệu chung (so_lay, cách 'zalo').
"""
import hmac
import secrets
import sqlite3

from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402
from thienkhu import tai_lieu, tim_y, zalo_bot as zb  # noqa: E402

ZB_NGUOI = str(conf('zalo_nguoi', None, os.path.join(KHO, '_DAU-NAO', 'zalo-nguoi.json')))
ZB_KHOA = str(conf('zalo_khoa_tep', 'DAUNAO_ZALO_KHOA', r'C:\Orca\bi-mat\host-zalo.khoa'))
ZB_ANH = os.path.normcase(os.path.abspath(str(conf('zalo_anh', 'DAUNAO_ZALO_ANH', r'C:\Orca\zalo-ca-nhan\anh'))))
ZB_BO = tuple(zb.kd(x) for x in (conf('zalo_bo_thu_muc', None, None) or ['02_BaoCao_DaDuyet']) if str(x).strip())   # chủ 30/12: không mở thư mục này
ZB_XIN = os.path.join(LOG_DIR, 'zalo-xin.json')
ZB_DUOI_ANH = ('.jpg', '.jpeg', '.png', '.webp')     # thư mục ảnh còn có chỉ mục (toạ độ thật): chỉ tệp ảnh được rời máy
ZB_DOAN = 1500                  # số chữ mỗi tài liệu đưa cho Claude của bot khi hỏi nội dung
ZB_HOI_TOI_DA = 4
zb_lock = threading.RLock()
ZB = {'so': None, 'chon': {}}


def _tep_so(luc):
    return os.path.join(LOG_DIR, time.strftime('zalo-bot-%Y-%m.jsonl', time.localtime(luc)))


def so(now=None):
    """Các dòng sổ của tháng này (giới hạn ngày chỉ cần hôm nay). Nạp một lần rồi giữ trong bộ nhớ."""
    now = time.time() if now is None else now
    with zb_lock:
        if ZB['so'] is None or ZB['so'][0] != _tep_so(now):
            ds = []
            for d in gat.doc_dong(_tep_so(now), toi_da_byte=4 * 1024 * 1024):
                try:
                    j = json.loads(d)
                except ValueError:
                    continue
                if isinstance(j, dict) and isinstance(j.get('luc'), (int, float)):
                    ds.append(j)
            ZB['so'] = (_tep_so(now), ds)
        return ZB['so'][1]


def ghi(viec, p, now, tep='', ly='', uid=''):
    d = {'luc': int(now), 'uid': p['uid'] if p else str(uid)[:30], 'nguoi': p['ten'] if p else '', 'viec': viec, 'tep': str(tep)[:200], 'ly': str(ly)[:80]}
    with zb_lock:
        so(now)
        try:
            os.makedirs(LOG_DIR, exist_ok=True)
            gat.noi_dong(_tep_so(now), json.dumps(d, ensure_ascii=False), ma_hoa='utf-8')
        except OSError:
            logerr()
        ZB['so'][1].append(d)
    if viec in zb.GIAO:
        mc.duyet.sl_ghi(p['ban'] or p['ten'], tep, 'zalo', now)       # sổ lấy tài liệu chung: người, tệp, lúc, cách "Qua Zalo"
    return d


def nguoi():
    try:
        j, _ = gat.doc_json(ZB_NGUOI)
    except OSError:
        j = None
    return zb.doc_nguoi(j)


def khoa_dung(gui):
    """So khoá gửi kèm với tệp khoá bằng phép so không lộ thời gian. Thiếu hay hỏng tệp khoá thì không ai qua."""
    try:
        with open(ZB_KHOA, encoding='utf-8-sig') as f:
            k = f.read(400).strip()
    except OSError:
        return False
    return len(k) >= 32 and isinstance(gui, str) and hmac.compare_digest(k.encode('utf-8'), gui.strip().encode('utf-8'))


# ---------- tìm tệp ----------
def _ban(p):
    """Bàn dùng để xét quyền xem của một người: bàn ghi trong bảng nối, không thì bàn đầu tiên của người đó trong sơ đồ người."""
    if p['ban']:
        return p['ban']
    q = next((x for x in mc.giao_nguoi.so_do()['nguoi'] if zb._n(x['ten']) == zb._n(p['ten'])), None)
    return q['ban'][0] if q and q['ban'] else ''


def _duoc(d, ban, kin_duoc=True):
    """Tệp máy chủ đang giữ mà người ngồi bàn này lấy thẳng được (tai_lieu.quyen 'thang'): không kho mật, không thư mục chủ chặn, tệp có thật."""
    if d['khu'] == 'mat' or any(b in zb.kd(d['duong']) for b in ZB_BO):
        return False
    if not kin_duoc and tai_lieu.la_kin(d):
        return False
    if tai_lieu.quyen(ban, d) != 'thang':
        return False
    return os.path.isfile(os.path.join(KHO, d['duong']))


def _ten_hien(d):
    goc, duoi = os.path.splitext(d['ten'])
    return (d.get('nhan') or goc) + duoi


def _tim(q, ban, kin_duoc=True, xin_tep=False):
    """(tệp được lấy, chắc): chắc khi sổ ra nguyên tên hay số hiệu một tệp, hay khi mọi từ của câu đều khớp (bậc 'du-tu').
    Bậc nới (bỏ từ, có từ nào hay từ đó) thì không chắc: trợ lý chỉ đưa danh sách cho chọn, không gửi tệp khác thay.
    B265a-3: nguyên tên hay số hiệu một tệp thì đường cũ lo (chắc). Còn lại hiểu câu kiểu người dùng (tim_y): loại giấy tờ, "mới nhất", chữ đệm
    ("có", "gửi", "ko"), khoá theo tên, tiêu đề, nội dung. Câu có nêu loại hay "mới nhất" thì tim_y quyết, không ra thì nói không có (đường cũ hay
    đưa tệp lạc đề); câu chỉ có khoá mà tim_y không ra gì thì đường cũ thử."""
    ket = {}
    ds, chac = (tai_lieu.tim_tep if xin_tep else tai_lieu.tim)(mc.tai_lieu.TL_DB, q, 30, ket=ket)       # xin_tep: số tháng viết kiểu nào cũng ra, năm không tệp nào có thì không có tệp
    if ket.get('la') and ket.get('bac') not in ('du-tu', 'like', 'dong-nghia'):
        ds = []         # câu có từ không tài liệu nào có (xyz, 2030) mà kết quả chỉ ra nhờ bỏ từ đó: người xin hỏi thứ không có, đừng đưa tệp không liên quan
    chac_that = bool(ds) and chac                  # nguyên tên hay số hiệu một tệp: giữ. 'du-tu' chỉ là đủ từ, còn có thể lạc đề
    chac = chac_that or (bool(ds) and ket.get('bac') == 'du-tu')
    y = None if chac_that else tim_y.hieu(q)
    if y:
        ds2, chac2 = tim_y.tim(mc.tai_lieu.TL_DB, y, 30)
        if ds2 or ((y['loai'] or y['moi']) and (xin_tep or len(y['sach'].split()) <= 8)):       # câu hỏi dài hỏi về nội dung: tim_y không ra thì giữ đường cũ
            ds, chac = ds2, chac2
    ds = [dict(d, ten_hien=_ten_hien(d)) for d in ds if not tim_y.la_tep_thu(d['ten']) and _duoc(d, ban, kin_duoc)]
    return ds, bool(ds) and chac


def _gui(p, d, toi_da_mb, now):
    """Một tệp cho người được lấy thẳng: kiểm giới hạn ngày và cỡ tệp rồi trả việc gửi cho bot."""
    if not zb.con_luot(so(now), p['uid'], now, p['khong_gioi_han']):
        ghi('tu_choi', p, now, d['ten_hien'], 'qua_han_muc')
        return {'chu': 'Hôm nay đã gửi đủ %d tệp. Em ngừng gửi tệp tới 0h, cần gấp thì nhờ người điều hành gỡ chặn trên máy chủ.' % zb.TRAN_NGAY}
    co =os.path.getsize(os.path.join(KHO, d['duong']))
    if isinstance(toi_da_mb, (int, float)) and not isinstance(toi_da_mb, bool) and 0 < toi_da_mb and co > toi_da_mb * 1024 * 1024:
        ghi('tu_choi', p, now, d['ten_hien'], 'qua_lon')
        return {'chu': 'Tệp "%s" nặng %.1f MB, quá giới hạn %g MB của Zalo nên em không gửi được. Lấy trên máy tính công ty giúp.'
                % (d['ten_hien'], co / 1048576, toi_da_mb)}
    ma = 'zg-%s' % secrets.token_hex(4)
    ghi('gui_tep', p, now, d['ten_hien'])
    return {'chu': 'Gửi tệp "%s" (%s).' % (d['ten_hien'], d.get('ngay') or ''), 'gui': [{'ma': ma, 'duong': os.path.join(KHO, d['duong']), 'ten': d['ten_hien']}]}


def _xin(p, d, now):
    """Người chỉ được xin: ghi yêu cầu cho người duyệt (bảng nối, "duyet"), không gửi tệp."""
    with zb_lock:
        xs = _doc_xin()
        cu = next((v for v in xs.values() if v['uid'] == p['uid'] and v['duong'] == [d['duong']] and v['tt'] in ('cho', 'dong-y')), None)
        if cu:
            return {'chu': 'Đã gửi yêu cầu cho người duyệt rồi, đang chờ duyệt.'}
        ma = 'zl-%s-%s' % (time.strftime('%Y%m%d%H%M%S', time.localtime(now)), secrets.token_hex(3))
        xs[ma] = {'ma': ma, 'uid': p['uid'], 'nguoi': p['ten'], 'loai': 'tep', 'ten': d['ten_hien'] if not tai_lieu.la_kin(d) else 'Tài liệu kín',
                  'ten_that': d['ten_hien'], 'duong': [d['duong']], 'luc': int(now), 'tt': 'cho'}
        _ghi_xin(xs)
    ghi('xin', p, now, d['ten_hien'])
    return {'chu': 'Đã gửi yêu cầu cho người duyệt.'}


def _ket(p, ds, q, toi_da_mb, now, chac=True):
    """Sau khi tìm: một tệp khớp rõ thì gửi (hay xin), nhiều tệp hay khớp không rõ thì danh sách để chọn, không có thì nói không có."""
    if not ds:
        ghi('khong_co', p, now, q)
        return {'chu': 'Máy chủ không có tệp nào khớp "%s". Em không gửi tệp khác thay.' % q}
    if len(ds) == 1 and chac:
        return _gui(p, ds[0], toi_da_mb, now) if p['lay_tep'] else _xin(p, ds[0], now)
    ds = ds[:zb.CHON_TOI_DA]
    with zb_lock:
        ZB['chon'][p['uid']] = {'luc': now, 'ds': ds}
    if not p['lay_tep']:
        ds = [dict(d, ten_hien='Tài liệu kín' if tai_lieu.la_kin(d) else d['ten_hien']) for d in ds]
    return {'chu': zb.chu_chon(ds, q)}


def tim_tep(p, b, now):
    q = zb.cau_tim(b.get('q'))
    if len(tai_lieu.tu_khoa(q)) < 1:
        return {'chu': 'Gõ tên tệp cần lấy, ví dụ "gửi hợp đồng Tuấn Phát".'}
    ds, chac = _tim(q, _ban(p) if p['lay_tep'] else _ban_duyet(), p['lay_tep'], xin_tep=True)
    return _ket(p, ds, q, b.get('toi_da_mb'), now, chac)


def chon(p, b, now):
    with zb_lock:
        c = ZB['chon'].get(p['uid'])
    i = zb.so_chon(b.get('q'))
    if not c or now - c['luc'] > zb.CHON_SONG or i is None:
        return {'chu': ''}                      # không phải câu chọn: bot xử lý như câu hỏi thường
    if not 1 <= i <= len(c['ds']):
        return {'chu': 'Chọn số từ 1 tới %d.' % len(c['ds'])}
    with zb_lock:
        ZB['chon'].pop(p['uid'], None)
    d = c['ds'][i - 1]
    if not os.path.isfile(os.path.join(KHO, d['duong'])):
        return {'chu': 'Tệp đó không còn trên máy chủ.'}
    return _gui(p, d, b.get('toi_da_mb'), now) if p['lay_tep'] else _xin(p, d, now)


def _ban_duyet():
    """Bàn của người duyệt: người chỉ được xin tìm trong số tệp người duyệt lấy thẳng được."""
    nd = next((x for x in nguoi() if x['duyet']), None)
    return _ban(nd) if nd else ''


# ---------- hỏi nội dung ----------
def hoi_tai_lieu(p, b, now):
    """Đoạn chữ của vài tài liệu khớp câu hỏi, cho Claude của bot trả lời có nguồn. Chỉ tài liệu người hỏi xem được, không giấy tờ nhạy cảm."""
    if not p['xem_tai_lieu']:
        return {'ds': []}
    q = ' '.join(str(b.get('q') or '').split())[:300]
    if not tai_lieu.tu_khoa(q):
        return {'ds': []}
    ds, _ = _tim(q, _ban(p), kin_duoc=False)
    ra = []
    for d in ds[:ZB_HOI_TOI_DA]:
        if tai_lieu.nhay_cam(d['duong'], d['khu']):
            continue
        try:
            chu = tai_lieu.doc_chu(os.path.join(KHO, d['duong'])) or ''
        except Exception:
            chu = ''
        if tai_lieu.nhay_cam(d['duong'], d['khu'], chu):
            continue
        ra.append({'ten': d['ten_hien'], 'ngay': d.get('ngay') or '', 'doan': ' '.join(chu.split())[:ZB_DOAN]})
    return {'ds': ra}


# ---------- ảnh ----------
def gui_anh(p, b, now):
    """Bot đã tìm được ảnh trong kho ảnh nhóm (B265a-2): máy chủ quyết có gửi không (quyền, giới hạn ngày) và ghi sổ.
    Ảnh chỉ nhận trong thư mục ảnh của bot; mỗi lần xin ảnh tính là một lần gửi, bao nhiêu ảnh cũng vậy.
    Gửi ĐỦ ảnh hợp lệ (tới ANH_TOI_DA_LAN), chia đợt ANH_MOT_DOT ảnh kèm giây nghỉ giữa đợt; tin đầu nêu tổng số và số đợt.
    Ảnh nào không gửi (quá mức một lần, không còn trong kho) thì nói trong tin, không bớt im."""
    xin = [os.path.abspath(str(x)) for x in (b.get('ds') if isinstance(b.get('ds'), list) else [])]
    ds = [x for x in xin if os.path.normcase(x).startswith(ZB_ANH + os.sep) and os.path.splitext(x)[1].lower() in ZB_DUOI_ANH and os.path.isfile(x)]
    bo_qua, con = len(xin) - len(ds), max(0, len(ds) - zb.ANH_TOI_DA_LAN)
    ds = ds[:zb.ANH_TOI_DA_LAN]
    mo_ta = ' '.join(str(b.get('mo_ta') or '').split())[:120] or 'ảnh nhóm'
    if not ds:
        return {'chu': 'Không có ảnh nào để gửi.'}
    if not p['lay_tep']:
        with zb_lock:
            xs = _doc_xin()
            ma = 'zl-%s-%s' % (time.strftime('%Y%m%d%H%M%S', time.localtime(now)), secrets.token_hex(3))
            xs[ma] = {'ma': ma, 'uid': p['uid'], 'nguoi': p['ten'], 'loai': 'anh', 'ten': '%d ảnh: %s' % (len(ds), mo_ta), 'ten_that': mo_ta,
                      'duong': ds, 'luc': int(now), 'tt': 'cho'}
            _ghi_xin(xs)
        ghi('xin', p, now, mo_ta)
        return {'chu': ('Đã gửi yêu cầu cho người duyệt. ' + zb.chu_dot(len(ds), bo_qua, con)).strip()}
    if not zb.con_luot(so(now), p['uid'], now, p['khong_gioi_han']):
        ghi('tu_choi', p, now, mo_ta, 'qua_han_muc')
        return {'chu': 'Hôm nay đã gửi đủ %d lần. Em ngừng gửi tới 0h, cần gấp thì nhờ người điều hành gỡ chặn trên máy chủ.' % zb.TRAN_NGAY}
    ghi('gui_anh', p, now, '%d ảnh: %s' % (len(ds), mo_ta))
    return {'chu': zb.chu_dot(len(ds), bo_qua, con),
            'gui': zb.xep_dot([{'ma': 'zg-%s' % secrets.token_hex(4), 'duong': x, 'ten': os.path.basename(x)} for x in ds])}


# ---------- yêu cầu xin, người duyệt bấm trên Bàn Việc ----------
def _doc_xin():
    try:
        j, _ = gat.doc_json(ZB_XIN)
    except OSError:
        j = None
    return {k: v for k, v in (j if isinstance(j, dict) else {}).items()
            if isinstance(v, dict) and zb.uid_hop_le(v.get('uid')) and isinstance(v.get('duong'), list) and v.get('tt') in ('cho', 'dong-y', 'tu-choi', 'da-gui', 'loi')}


def _ghi_xin(xs):
    cu = sorted(xs, key=lambda k: -xs[k]['luc'])[300:]       # giữ 300 yêu cầu mới nhất
    for k in cu:
        if xs[k]['tt'] != 'cho':
            xs.pop(k)
    gat.ghi_json(ZB_XIN, xs, ma_hoa='utf-8', ensure_ascii=False)


def can_duyet(p_ban):
    """Yêu cầu xin qua Zalo cho thẻ "Cần tôi duyệt" của Bàn Việc: chỉ người có "duyet" trong bảng nối thấy, dạng dòng của xin_tai_lieu._gon."""
    if not p_ban or not zb.la_nguoi_duyet(nguoi(), p_ban['ten']):
        return []
    with zb_lock:
        xs = sorted(_doc_xin().values(), key=lambda v: -v['luc'])
    return [{k: v for k, v in {'ma': v['ma'], 'nguoi': v['nguoi'], 'ten': v['ten_that'], 'bp': 'zalo', 'bp_ten': 'Qua Zalo', 'ly': 'Xin qua tin nhắn Zalo',
                               'luc': v['luc'], 'tt': 'cho' if v['tt'] == 'cho' else 'tu-choi' if v['tt'] == 'tu-choi' else 'dong-y',
                               'ai': v.get('ai'), 'luc_xet': v.get('luc_xet'), 'ly_tc': v.get('ly_tc')}.items() if v not in (None, '')}
            for v in xs if v['tt'] == 'cho' or time.time() - v.get('luc_xet', 0) < 7 * 86400][:50]


def bam(p_ban, d, now):
    """Đồng ý hay từ chối một yêu cầu xin qua Zalo (mã zl-...). Chỉ người duyệt trong bảng nối, không bao giờ chính người xin."""
    q, ma = d.get('q'), d.get('ma')
    if not p_ban or not zb.la_nguoi_duyet(nguoi(), p_ban['ten']) or q not in ('dong-y', 'tu-choi'):
        return {'error': 'Chỉ người được giao duyệt tệp qua Zalo mới duyệt được yêu cầu này.', 'tu_choi': True}
    with zb_lock:
        xs = _doc_xin()
        v = xs.get(ma)
        if not v:
            return {'error': 'Không thấy yêu cầu này.', 'tu_choi': True}
        if zb._n(v['nguoi']) == zb._n(p_ban['ten']):
            return {'error': 'Không tự duyệt yêu cầu của mình.', 'tu_choi': True}
        if v['tt'] != 'cho':
            return {'error': 'Yêu cầu này đã được xét.', 'tu_choi': True}
        ly = ' '.join(str(d.get('ly') or '').split())[:200]
        if q == 'tu-choi' and len(ly) < 3:
            return {'error': 'Ghi lý do từ chối (ít nhất 3 chữ).', 'tu_choi': True}
        v.update(tt=q, ai=p_ban['ten'], luc_xet=int(now), ly_tc=ly if q == 'tu-choi' else '', bao='')
        _ghi_xin(xs)
    ghi('duyet' if q == 'dong-y' else 'khong_duyet', zb.tim(nguoi(), v['uid']), now, v['ten_that'], uid=v['uid'])
    return {'ma': ma, 'tt': q}


def viec(now):
    """Hàng việc cho bot: yêu cầu vừa được đồng ý (gửi tệp vào tin riêng của người xin) hay vừa bị từ chối (báo một dòng). Mỗi việc ra một lần."""
    ra = []
    with zb_lock:
        xs = _doc_xin()
        ds = nguoi()
        doi = False
        for v in sorted(xs.values(), key=lambda v: v['luc']):
            if v['tt'] == 'tu-choi' and not v.get('bao'):
                v['bao'] = int(now)
                doi = True
                ra.append({'uid': v['uid'], 'chu': 'Yêu cầu "%s" không được duyệt: %s' % (v['ten'], v.get('ly_tc') or ''), 'gui': []})
            elif v['tt'] == 'dong-y':
                p = zb.tim(ds, v['uid'])
                doi = True
                if not p:
                    v.update(tt='loi', ly='khong_con_trong_bang')
                    continue
                if not zb.con_luot(so(now), p['uid'], now, p['khong_gioi_han']):
                    v.update(tt='loi', ly='qua_han_muc')
                    ghi('tu_choi', p, now, v['ten_that'], 'qua_han_muc')
                    ra.append({'uid': p['uid'], 'chu': 'Hôm nay đã gửi đủ %d lần, yêu cầu "%s" dừng lại. Mai xin lại giúp.' % (zb.TRAN_NGAY, v['ten']), 'gui': []})
                    continue
                cac = [x if os.path.isabs(x) else os.path.join(KHO, x) for x in v['duong']]
                cac = [x for x in cac if os.path.isfile(x)]
                if not cac:
                    v.update(tt='loi', ly='khong_con_tep')
                    ra.append({'uid': p['uid'], 'chu': 'Yêu cầu "%s" đã được duyệt nhưng tệp không còn trên máy chủ.' % v['ten'], 'gui': []})
                    continue
                v.update(tt='da-gui', luc_gui=int(now))
                la_anh = v.get('loai') == 'anh'
                ghi('gui_anh' if la_anh else 'gui_tep', p, now, v['ten_that'])
                gui = [{'ma': v['ma'], 'duong': x, 'ten': os.path.basename(x) if la_anh else v['ten_that']} for x in cac]
                ra.append({'uid': p['uid'], 'chu': ('Yêu cầu "%s" đã được duyệt. ' % v['ten'] + (zb.chu_dot(len(cac), len(v['duong']) - len(cac)) if la_anh else '')).strip(),
                           'gui': zb.xep_dot(gui) if la_anh else gui})
        if doi:
            _ghi_xin(xs)
    return {'ds': ra}


# ---------- chặn, gỡ chặn ----------
def zb_can_de_y(now=None):
    """Mục Cần để ý của trang máy chủ: người đã chạm giới hạn ngày và bị từ chối. Nút gỡ chặn cho người điều hành."""
    now = time.time() if now is None else now
    ds = nguoi()
    ra = []
    for uid, n in sorted(zb.bi_chan(so(now), now, {x['uid'] for x in ds if x['khong_gioi_han']}).items()):
        p = zb.tim(ds, uid)
        ten = p['ten'] if p else 'một người'
        ra.append({'muc': mien.VUA, 'ma': 'zalo-chan-' + uid, 'text': 'Trợ lý Zalo ngừng gửi tệp cho %s tới 0h: hôm nay đã gửi %d lần.' % (ten, n),
                   'goi_y': 'Mỗi người lấy tối đa %d lần một ngày. Bấm Gỡ chặn nếu người đó cần lấy thêm hôm nay.' % zb.TRAN_NGAY,
                   'do': {'do': 'zalo_mo', 'uid': uid}, 'nut': 'Gỡ chặn', 'ai': ''})
    return ra


def mo_chan(uid, now=None):
    now = time.time() if now is None else now
    p = zb.tim(nguoi(), uid)
    if not p:
        return {'error': 'Không có người này trong bảng nối Zalo.'}
    ghi('mo_chan', p, now)
    return {'msg': 'Đã gỡ chặn: trợ lý gửi tiếp tệp cho %s, thêm tối đa %d lần hôm nay.' % (p['ten'], zb.TRAN_NGAY)}


# ---------- cổng ----------
ZB_LOAI = ('ai', 'tim_tep', 'chon', 'hoi_tai_lieu', 'gui_anh', 'viec', 'xong', 'host_tom_tat')
ZB_LOAI_HOI = ('tim_tep', 'chon', 'hoi_tai_lieu', 'gui_anh')       # lời gọi mang câu của người dùng: câu hỏi chi phí chỉ chủ được hỏi (zb.la_hoi_chi_phi)


def zb_api(khoa, b, now=None):
    """(mã HTTP, dict) cho một lời gọi /api/zalo. Khoá sai: 401, không làm gì. uid không có trong bảng nối: từ chối và ghi sổ."""
    now = time.time() if now is None else now
    if not khoa_dung(khoa):
        return 401, {'error': 'khoa_sai'}
    loai = b.get('loai')
    if loai not in ZB_LOAI:
        return 400, {'error': 'loai'}
    try:
        if loai == 'viec':
            return 200, viec(now)
        uid = zb.bo_zca(b.get('uid'))
        p = zb.tim(nguoi(), uid)
        if not p:
            if (loai != 'ai' or b.get('q')) and zb.uid_hop_le(uid):         # 'ai' kèm câu xin: người lạ xin tệp, ghi sổ từ chối
                ghi('tu_choi', None, now, str(b.get('q') or '')[:120], 'khong_trong_bang', uid=uid)
            return 200, {'khong_quyen': True}
        if loai == 'ai':
            return 200, {'ten': p['ten'], 'lay_tep': p['lay_tep'], 'xem_tai_lieu': p['xem_tai_lieu'], 'la_chu': p['chu']}
        if not p['chu'] and loai in ZB_LOAI_HOI and zb.la_hoi_chi_phi(' '.join(str(b.get(k) or '') for k in ('q', 'mo_ta'))):
            ghi('tu_choi', p, now, '', 'chi_phi')       # không ghi câu hỏi vào sổ, chỉ ghi lý do
            return 200, {'chu': zb.CHI_PHI_TRA_LOI, 'ds': []}
        if loai == 'host_tom_tat':              # chỉ đọc; mức xem do trường xem_host của người này quyết, không có thì từ chối như người lạ
            if not p['xem_host']:
                ghi('tu_choi', p, now, 'host_tom_tat', 'khong_duoc_xem_host', uid=uid)
                return 200, {'khong_quyen': True}
            return 200, {'host': zb.host_theo_quyen(mc.host_tom_tat.ht_tom_tat(now), p['xem_host'])}
        if loai == 'xong':
            if b.get('ok') is not True:
                ghi('gui_loi', p, now, str(b.get('ten') or '')[:200], str(b.get('ly') or 'loi')[:80])
            return 200, {'ok': True}
        return 200, {'tim_tep': tim_tep, 'chon': chon, 'hoi_tai_lieu': hoi_tai_lieu, 'gui_anh': gui_anh}[loai](p, b, now)
    except (OSError, ValueError, sqlite3.Error):
        logerr()
        return 200, {'chu': 'Máy chủ công ty đang bận, thử lại sau ít phút.', 'ban': True}
