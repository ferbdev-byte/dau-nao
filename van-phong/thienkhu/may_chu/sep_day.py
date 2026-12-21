# -*- coding: utf-8 -*-
"""B59 phần 2: sếp bỏ file rồi chọn đưa vào kho công ty hay gửi cho bàn khác (quy tắc ở thienkhu/sep_day.py).

Đọc phiếu trong _hop-thu\\sep-day của mọi bàn; phiếu của bàn không có quyền duyệt chỉ được báo đã xem, đã làm, nhờ chia sẻ.
Ghi: sổ Nhat-ky\\sep-day.json, quyết định duyệt và thu hồi vào sổ phiên bản (phien_ban.ghi_duyet, thu_duyet), và tệp của máy chủ
_hop-thu\\sep-day.json cho từng bàn. Không ghi Drive, không đổi quyền chia sẻ, không chép file nào sang bàn khác.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402
from thienkhu import sep_day as sd_quy, duyet as dv_quy, phien_ban  # noqa: E402

SD_FILE = os.path.join(LOG_DIR, 'sep-day.json')
SD_PHIEU, SD_TEP = 'sep-day', 'sep-day.json'
SD_GHI = {}                  # bàn -> (khoá nội dung, lúc) của lần ghi sep-day.json gần nhất
sd_lock = threading.Lock()


def _doc():
    try:
        j, _ = gat.doc_json(SD_FILE)
    except OSError:
        j = None
    return sd_quy.doc_so(j)


def _cac_ban():
    """Tên thư mục bàn có thật (có hộp thư), trừ bàn tự đăng ký chưa xác minh."""
    chan = mc.ban.tdk_chan()
    try:
        ds = os.listdir(os.path.join(KHO, 'Nhan-vien'))
    except OSError:
        return []
    return sorted(b for b in ds if b not in chan and os.path.isdir(os.path.join(KHO, 'Nhan-vien', b, hop_thu.TEN)))


def _xem_truoc(sop):
    def xem(tep):
        s = sop['tep'].get(tep)
        if not s or not s.get('ban') or s.get('mat'):
            return []
        nay = s['ban'][-1]
        return [] if mc.duyet._kin((nay.get('o') or [{}])[-1].get('drive') or '') else dv_quy.xem_khac(KHO, None, nay)[0]
    return xem


def _xet(so, ai, ma, j, la_sep, cac_ban, nap, now):
    """Một phiếu của bàn ai: ('cho'|'nhan'|'khong', lời cho người dùng). nap() -> (ngăn file Drive theo bàn, sổ phiên bản)."""
    p = sd_quy.doc_phieu(j, ma)
    if isinstance(p, str):
        return 'khong', p
    if p['lenh'] in sd_quy.LENH_SEP and not la_sep:
        return 'khong', 'Chỉ người duyệt mới đưa file vào kho công ty hay gửi file cho bàn khác.'
    if p['lenh'] in ('kho', 'gui'):
        if ma in so['gui'] or ma in so['kho']:
            return 'nhan', 'Máy chủ đã làm phiếu này.'
        ngan, sop = nap()
        t = sd_quy.tim_tep((ngan.get(ai) or {}).get('tep'), p)
        s = sop['tep'].get(t['ma']) if t else None
        if not s or not s.get('ban') or s.get('mat'):
            return 'cho', 'Máy chủ đang chờ file về.'
        if p['lenh'] == 'gui':
            loi = sd_quy.gui(so, ma, ai, t, p, cac_ban, now)
            if loi:
                return 'khong', loi
            x = so['gui'][ma]
            emit('duyet', '%s gửi “%s” cho %s%s' % (ai, x['ten'], ', '.join(x['den']), (': ' + x['viec']) if x['viec'] else ''), owner=ai)
            return 'nhan', 'Đã gửi cho ' + ', '.join(x['den']) + '.'
        loi = phien_ban.ghi_duyet(KHO, t['ma'], s['ban'][-1]['sha'], 'duyet', ai, now, '', ma)
        if loi:
            return 'khong', loi
        sd_quy.kho(so, ma, ai, t, now)
        mc.duyet.DV_NHO['luc'] = 0
        emit('duyet', '%s đưa “%s” vào kho công ty (đã duyệt)' % (ai, so['kho'][ma]['ten']), owner=ai)
        return 'nhan', 'Đã đưa vào kho công ty.'
    if p['lenh'] == 'thu':
        loai, x = sd_quy.thu(so, ai, p['goc'], now)
        if not loai:
            return 'khong', x
        if loai == 'kho':
            loi = phien_ban.thu_duyet(KHO, x['tep'], p['goc'], ai, now, ma)
            if loi:
                x['thu'] = 0
                return 'khong', loi
            mc.duyet.DV_NHO['luc'] = 0
        emit('duyet', '%s %s “%s”' % (ai, 'bỏ khỏi kho công ty' if loai == 'kho' else 'thu hồi file đã gửi', x['ten']), owner=ai)
        return 'nhan', 'Đã bỏ khỏi kho công ty.' if loai == 'kho' else 'Đã thu hồi.'
    loi = sd_quy.danh_dau(so, ai, p['goc'], p['lenh'], now)
    if loi:
        return 'khong', loi
    x = so['gui'][p['goc']]
    if p['lenh'] != 'xem':
        emit('duyet', '%s %s “%s”' % (ai, 'đã làm xong việc kèm' if p['lenh'] == 'lam' else 'nhờ chia sẻ thư mục để mở', x['ten']), owner=ai)
    return 'nhan', ''


def _ghi_ban(so, ban, la_sep, cac_ban, xem, now):
    """Ghi sep-day.json cho một bàn khi nội dung đổi (hay mười phút một lần). Bàn không có gì và chưa có tệp thì không ghi."""
    p = os.path.join(KHO, 'Nhan-vien', ban, hop_thu.TEN, SD_TEP)
    k = ban + '/'
    tra = {x[len(k):]: {'tt': v[1], 'loi': v[2]} for x, v in sorted(so['phieu'].items(), key=lambda kv: -kv[1][0]) if x.startswith(k)}
    nd = dict(sd_quy.cho_ban(so, ban, la_sep, cac_ban, xem), tra=dict(list(tra.items())[:50]))
    if not (nd['nhan'] or la_sep or nd['tra']) and not os.path.exists(p):
        return
    khoa = json.dumps(nd, sort_keys=True, ensure_ascii=False)
    cu = SD_GHI.get(ban)
    if cu and cu[0] == khoa and now - cu[1] < 600:
        return
    gat.ghi_json(p, dict(nd, luc=int(now)), ma_hoa='utf-8', ensure_ascii=False)
    SD_GHI[ban] = (khoa, now)


def sd_tick(now=None):
    """Xét phiếu mới (phiếu chờ file về thì xét lại lượt sau, tối đa một ngày), rồi ghi sep-day.json cho các bàn."""
    now = time.time() if now is None else now
    cac, q = _cac_ban(), mc.duyet.dv_quyen()
    nho = {}

    def nap():
        if not nho:
            nho['ngan'], nho['sop'] = mc.duyet._ngan(now), phien_ban.doc(KHO)
        return nho['ngan'], nho['sop']
    with sd_lock:
        so, doi = _doc(), False
        for ai in cac:
            d = os.path.join(KHO, 'Nhan-vien', ai, hop_thu.TEN, SD_PHIEU)
            try:
                ten = sorted(os.listdir(d))
            except OSError:
                continue
            for f in [f for f in ten if sd_quy.ma_tu_ten(f) and (so['phieu'].get(ai + '/' + f[:-5]) or [0, 'cho'])[1] == 'cho'][:50]:
                ma, k = f[:-5], ai + '/' + f[:-5]
                try:
                    with open(os.path.join(d, f), encoding='utf-8-sig') as fh:
                        j = json.loads(fh.read(4000))
                except (OSError, ValueError, RecursionError):       # RecursionError: JSON lồng quá sâu (B160)
                    j = None
                tt, loi = _xet(so, ai, ma, j, dv_quy.khoa(ai) in q, cac, nap, now)
                dau = (so['phieu'].get(k) or [int(now)])[0]
                if tt == 'cho' and now - dau > sd_quy.CHO_TOI_DA:
                    tt, loi = 'khong', 'Sau một ngày máy chủ vẫn chưa thấy file này trên Drive. Bỏ file lại rồi chọn lại.'
                if so['phieu'].get(k) != [dau, tt, loi]:
                    so['phieu'][k], doi = [dau if tt == 'cho' else int(now), tt, loi], True
        sd_quy.don(so, now)
        if doi:
            gat.ghi_json(SD_FILE, so, ma_hoa='utf-8', ensure_ascii=False)
        xem = None
        for b in cac:
            if xem is None and any(not x['thu'] for x in so['gui'].values()):
                xem = _xem_truoc(nap()[1])
            try:
                _ghi_ban(so, b, dv_quy.khoa(b) in q, cac, xem or (lambda tep: []), now)
            except OSError:
                logerr()


def sd_loop():
    time.sleep(25)
    while True:
        try:
            sd_tick()
        except Exception:
            logerr()
        time.sleep(10)
