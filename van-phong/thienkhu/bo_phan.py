# -*- coding: utf-8 -*-
"""B80: bộ phận và xin xem tài liệu thuộc tầm người khác, quy tắc thuần (không đụng đĩa, mạng). Lắp ráp ở may_chu/xin_tai_lieu.py,
đặc tả ở mục 26 của docs/GIAO-THUC.md.

File chỉ đi qua Google Drive: người giữ tự bấm Chia sẻ trên Drive của chính họ. Máy chủ không chép file hộ ai, không gọi Drive; nó chỉ
giữ sổ yêu cầu, quyết ai được duyệt, ai thấy tên gì.

Bộ phận: mỗi loại giấy tờ (tai_lieu.LOAI) thuộc một bộ phận, mỗi người (bàn) thuộc một bộ phận. Mặc định suy từ sơ đồ người: người quyền
cao nhất thuộc Ban giám đốc; người khác thuộc bộ phận có nhiều mã loại việc (bảng năng lực) của họ nhất. Người điều hành gán lại trên trang.
Quyền duyệt (chủ chốt 11/12 13:02): hồ sơ thuộc bộ phận X chỉ người thuộc X hay sếp (quyền cao nhất) duyệt; người xin không tự duyệt."""
import re
import unicodedata

from thienkhu import giao_nguoi as gn, tai_lieu

GIAM_DOC = 'giam-doc'
MAC_DINH = (
    {'ma': 'ke-toan', 'ten': 'Kế toán', 'loai': ['Hoá đơn', 'Phiếu thu chi', 'Công nợ', 'Báo cáo'], 'vai': ['hoa-don', 'cong-no', 'ke-toan']},
    {'ma': 'kinh-doanh', 'ten': 'Kinh doanh / Mua hàng', 'loai': ['Hợp đồng', 'Báo giá', 'Phiếu cân', 'Biên bản'], 'vai': ['hop-dong']},
    {'ma': 'hanh-chinh', 'ten': 'Hành chính - Nhân sự', 'loai': ['Công văn', 'Danh sách', 'Giấy tờ pháp lý', 'Chấm công', 'Bảng lương', 'Hồ sơ nhân sự'],
     'vai': ['giay-to']},
    {'ma': GIAM_DOC, 'ten': 'Ban giám đốc', 'loai': ['Khác'], 'vai': []},
)
KIN_THEM = ('Công nợ',)            # ngoài tai_lieu.la_kin và LOAI_RIENG: công nợ cũng chỉ báo "có hồ sơ", không kể tên cho bàn ngoài bộ phận
TOI_DA_BP = 12
HAN = 7 * 86400                    # hạn xem mặc định sau khi được đồng ý
LY_DAI = 200
XIN_NGAY = 30                      # mỗi người xin tối đa chừng này lần mỗi ngày
TT = ('cho', 'dong-y', 'tu-choi', 'het-han', 'huy')
BAM = ('dong-y', 'tu-choi', 'da-chia', 'da-go', 'huy')
_MA = re.compile(r'^[a-z][a-z0-9\-]{1,23}$')
_DK = re.compile(r'[\x00-\x1f\x7f]')


def mot_dong(s, n=LY_DAI):
    """Chữ một dòng (lý do xin, lý do từ chối): bỏ ký tự điều khiển, gọn khoảng trắng, cắt n ký tự. Không phải chữ thì ''."""
    return ' '.join(_DK.sub(' ', unicodedata.normalize('NFC', s)).split())[:n] if isinstance(s, str) else ''


# ---------- cấu hình bộ phận (bo-phan.json, người điều hành sửa trên trang) ----------
def doc(j):
    """{'bo_phan': [{ma, ten, loai, vai}], 'gan': {tên người hay bàn: mã}}. Sai dạng hay thiếu thì theo MAC_DINH; mỗi loại chỉ thuộc một bộ phận."""
    j = j if isinstance(j, dict) else {}
    ds, co, loai_co = [], set(), set()
    for x in (j.get('bo_phan') if isinstance(j.get('bo_phan'), list) and j.get('bo_phan') else MAC_DINH)[:TOI_DA_BP]:
        if not isinstance(x, dict) or not isinstance(x.get('ma'), str) or not _MA.match(x['ma']) or x['ma'] in co:
            continue
        co.add(x['ma'])
        loai = [l for l in (x.get('loai') if isinstance(x.get('loai'), list) else []) if l in tai_lieu.LOAI and l not in loai_co]
        loai_co.update(loai)
        ds.append({'ma': x['ma'], 'ten': mot_dong(x.get('ten'), 40) or x['ma'], 'loai': loai,
                   'vai': [v for v in (x.get('vai') if isinstance(x.get('vai'), list) else []) if isinstance(v, str)][:20]})
    if GIAM_DOC not in co:
        co.add(GIAM_DOC)
        ds.append({'ma': GIAM_DOC, 'ten': 'Ban giám đốc', 'loai': [], 'vai': []})
    gan = {mot_dong(k, 60): v for k, v in (j.get('gan') if isinstance(j.get('gan'), dict) else {}).items() if isinstance(k, str) and v in co}
    return {'v': 1, 'bo_phan': ds, 'gan': {k: v for k, v in gan.items() if k}}


def ten_bp(cf, ma):
    return next((x['ten'] for x in cf['bo_phan'] if x['ma'] == ma), '')


def _tim_bp(cf, chu):
    """Mã bộ phận từ chữ người điều hành gõ: mã hay tên, không dấu cũng được."""
    k = gn._kd(chu)
    dung = [x['ma'] for x in cf['bo_phan'] if k in (x['ma'], gn._kd(x['ten']))]
    dau = [x['ma'] for x in cf['bo_phan'] if k and gn._kd(x['ten']).startswith(k)]      # "Kinh doanh" cho "Kinh doanh / Mua hàng"
    return dung[0] if dung else dau[0] if len(dau) == 1 else ''


def bp_nguoi(cf, sd, p):
    """Bộ phận của một người trong sơ đồ: gán tay (theo tên người, hay một bàn của họ), không thì quyền cao nhất là Ban giám đốc, không thì bộ
    phận chứa nhiều mã loại việc của họ nhất. Không đoán được thì ''."""
    g = {gn._n(k): v for k, v in cf['gan'].items()}
    for k in [p['ten']] + p['ban']:
        if gn._n(k) in g:
            return g[gn._n(k)]
    if p['quyen'] == 'cao-nhat':
        return GIAM_DOC
    cua = {x['ma'] for x in sd['loai_viec'] if gn._n(p['ten']) in {gn._n(t) for t in x['nguoi']}}
    diem = [(sum(1 for v in x['vai'] if v in cua), -i, x['ma']) for i, x in enumerate(cf['bo_phan'])]
    best = max(diem) if diem else (0, 0, '')
    return best[2] if best[0] else ''


def bp_ban(cf, sd, ban, cn=None):
    """Bộ phận của một bàn: theo người ngồi bàn đó (bàn phụ theo bàn chính); bàn ngoài sơ đồ thì theo gán tay theo tên bàn."""
    p = gn.nguoi_cua_ban(sd, ban, cn)
    if p:
        return bp_nguoi(cf, sd, p)
    return {gn._n(k): v for k, v in cf['gan'].items()}.get(gn._n(ban), '')


def bp_loai(cf, loai):
    return next((x['ma'] for x in cf['bo_phan'] if loai in x['loai']), '')


def bp_ho_so(cf, sd, d, cn=None):
    """Bộ phận giữ một hồ sơ (dòng sổ mục lục): theo loại giấy tờ; loại chưa gán bộ phận nào thì theo bàn đang giữ."""
    return bp_loai(cf, d.get('loai') or '') or bp_ban(cf, sd, d.get('chu') or '', cn)


def kin(d, bp):
    """Hồ sơ chỉ báo "có hồ sơ thuộc bộ phận X", không kể tên, với người ngoài X: lương, nhân sự, pháp lý, công nợ, kế toán, thư mục mật,
    tên giống bí mật, mục giữ riêng (LOAI_RIENG) và hồ sơ riêng của Ban giám đốc."""
    return (bp == GIAM_DOC or (d.get('loai') or '') in tai_lieu.LOAI_RIENG + KIN_THEM or tai_lieu.la_kin(d)
            or bool(tai_lieu.BI_MAT.search(d.get('ten') or '')))


def la_sep(sd, ban, cn=None):
    p = gn.nguoi_cua_ban(sd, ban, cn)
    return bool(p and p['quyen'] == 'cao-nhat')


def thay_ten(cf, sd, ban, d, bp, cn=None):
    """Bàn này được thấy tên hồ sơ: hồ sơ không kín, hay bàn thuộc chính bộ phận đó, hay là sếp."""
    return not kin(d, bp) or la_sep(sd, ban, cn) or (bool(bp) and bp_ban(cf, sd, ban, cn) == bp)


def duoc_duyet(cf, sd, ban, bp, nguoi_xin, cn=None):
    """Bàn này duyệt được yêu cầu xin hồ sơ thuộc bộ phận bp: người ngồi bàn là sếp, hay thuộc bp; không bao giờ chính người xin."""
    p = gn.nguoi_cua_ban(sd, ban, cn)
    if not p or gn._n(p['ten']) == gn._n(nguoi_xin):
        return False
    return p['quyen'] == 'cao-nhat' or (bool(bp) and bp_nguoi(cf, sd, p) == bp)


def nguoi_duyet(cf, sd, bp, nguoi_xin):
    """Tên những người duyệt được (người thuộc bp, rồi sếp), trừ người xin. Bộ phận chưa có ai thì chỉ còn sếp."""
    ra = [p['ten'] for p in sd['nguoi'] if gn._n(p['ten']) != gn._n(nguoi_xin) and p['quyen'] != 'cao-nhat' and bp and bp_nguoi(cf, sd, p) == bp]
    return ra + [p['ten'] for p in sd['nguoi'] if p['quyen'] == 'cao-nhat' and gn._n(p['ten']) != gn._n(nguoi_xin)]


def thanh_vien(cf, sd):
    """({mã bộ phận: [tên người]}, [tên người chưa có bộ phận])."""
    ra, chua = {x['ma']: [] for x in cf['bo_phan']}, []
    for p in sd['nguoi']:
        bp = bp_nguoi(cf, sd, p)
        (ra[bp] if bp in ra else chua).append(p['ten'])
    return ra, chua


# ---------- lệnh người điều hành gõ trên trang (phòng Giao Việc) ----------
def _cat(chu):
    m = re.match(r'^\s*([^=:]+?)\s*[=:]\s*(.*?)\s*$', chu if isinstance(chu, str) else '')
    return (mot_dong(m.group(1), 60), mot_dong(m.group(2), 60)) if m else ('', '')


def sua(cf, sd, lenh, chu, cac_ban=()):
    """(cấu hình mới, câu báo) hay (None, câu lỗi). bp_gan: "Nhân viên D = Kế toán" (trống sau dấu bằng: về mặc định). bp_loai: "Báo cáo = Ban giám đốc".
    bp_them: "kho-bai: Kho bãi" thêm hay đổi tên một bộ phận; "kho-bai:" bỏ bộ phận đó (người và loại của nó về mặc định)."""
    cf = {'v': 1, 'bo_phan': [dict(x, loai=list(x['loai'])) for x in cf['bo_phan']], 'gan': dict(cf['gan'])}
    trai, phai = _cat(chu)
    if not trai:
        return None, 'Gõ theo mẫu: tên = bộ phận.'
    if lenh == 'bp_gan':
        p = gn.tim(sd, trai) or gn.nguoi_cua_ban(sd, trai)
        k = p['ten'] if p else next((b for b in cac_ban if gn._n(b) == gn._n(trai)), '')
        if not k:
            return None, 'Không thấy người hay bàn "%s" trong sơ đồ người.' % trai
        for x in [x for x in cf['gan'] if gn._n(x) == gn._n(k)]:
            cf['gan'].pop(x)
        if not phai:
            return cf, 'Đã bỏ gán tay của %s: theo mặc định.' % k
        bp = _tim_bp(cf, phai)
        if not bp:
            return None, 'Không có bộ phận "%s".' % phai
        cf['gan'][k] = bp
        return cf, 'Đã gán %s vào bộ phận %s.' % (k, ten_bp(cf, bp))
    if lenh == 'bp_loai':
        loai = next((l for l in tai_lieu.LOAI if gn._kd(l) == gn._kd(trai)), '')
        bp = _tim_bp(cf, phai)
        if not loai or not bp:
            return None, 'Gõ một loại giấy tờ có sẵn (%s) và một bộ phận có sẵn.' % ', '.join(tai_lieu.LOAI)
        for x in cf['bo_phan']:
            x['loai'] = [l for l in x['loai'] if l != loai] + ([loai] if x['ma'] == bp else [])
        return cf, 'Đã đưa loại %s về bộ phận %s.' % (loai, ten_bp(cf, bp))
    if lenh == 'bp_them':
        ma = gn._kd(trai).replace(' ', '-')
        if not _MA.match(ma):
            return None, 'Mã bộ phận chỉ gồm chữ thường không dấu, số và gạch ngang (ví dụ: kho-bai).'
        x = next((x for x in cf['bo_phan'] if x['ma'] == ma), None)
        if not phai:
            if not x or ma == GIAM_DOC:
                return None, 'Không bỏ được bộ phận này.'
            cf['bo_phan'].remove(x)
            cf['gan'] = {k: v for k, v in cf['gan'].items() if v != ma}
            return cf, 'Đã bỏ bộ phận %s.' % x['ten']
        if x:
            x['ten'] = phai[:40]
            return cf, 'Đã đổi tên bộ phận %s.' % ma
        if len(cf['bo_phan']) >= TOI_DA_BP:
            return None, 'Đã đủ %d bộ phận.' % TOI_DA_BP
        cf['bo_phan'].insert(len(cf['bo_phan']) - 1, {'ma': ma, 'ten': phai[:40], 'loai': [], 'vai': []})
        return cf, 'Đã thêm bộ phận %s.' % phai[:40]
    return None, 'Lệnh không hợp lệ.'


# ---------- sổ yêu cầu xin xem ----------
def so_moi():
    return {'v': 1, 'yc': {}}


def doc_so(j):
    j = j if isinstance(j, dict) else {}
    yc = {k: v for k, v in (j.get('yc') if isinstance(j.get('yc'), dict) else {}).items()
          if isinstance(v, dict) and v.get('tt') in TT and isinstance(v.get('tep'), str) and isinstance(v.get('tu'), str) and isinstance(v.get('nguoi'), str)}
    return {'v': 1, 'yc': yc}


def trung(so, nguoi, tep, now):
    """Yêu cầu còn hiệu lực của cùng người xin cùng hồ sơ (đang chờ, hay đã đồng ý chưa hết hạn): xin lại thì gộp vào đó."""
    k = gn._n(nguoi)
    return next((v for v in so['yc'].values() if gn._n(v['nguoi']) == k and v['tep'] == tep
                 and (v['tt'] == 'cho' or (v['tt'] == 'dong-y' and now < v.get('han', 0)))), None)


def het_han(so, now):
    """Đồng ý quá hạn thành het-han (người giữ được nhắc gỡ chia sẻ; máy chủ không tự gỡ). Trả các yêu cầu vừa hết hạn."""
    ra = []
    for v in so['yc'].values():
        if v['tt'] == 'dong-y' and now >= v.get('han', 0):
            v['tt'], v['luc_het'] = 'het-han', int(now)
            ra.append(v)
    return ra


def bam(so, cf, sd, ban, ma, q, ly, now, cn=None):
    """Một bấm trên Bàn Việc: (yêu cầu, '') hay (None, câu lỗi cho người bấm). Máy chủ xét dưới một khoá, nên hai người bấm cùng lúc thì
    người tới sau nhận câu "Đã được ... đồng ý" hay "... từ chối"."""
    v = so['yc'].get(ma) if isinstance(ma, str) else None
    p = gn.nguoi_cua_ban(sd, ban, cn)
    if not v or q not in BAM or not p:
        return None, 'Không thấy yêu cầu này.'
    if q in ('dong-y', 'tu-choi'):
        if not duoc_duyet(cf, sd, ban, v['bp'], v['nguoi'], cn):
            return None, 'Chỉ người thuộc bộ phận %s hay sếp mới duyệt được yêu cầu này.' % (ten_bp(cf, v['bp']) or 'giữ tài liệu')
        if v['tt'] != 'cho':
            return None, 'Đã được %s %s.' % (v.get('ai') or 'người khác', 'đồng ý' if v['tt'] in ('dong-y', 'het-han') else 'từ chối' if v['tt'] == 'tu-choi' else 'huỷ')
        ly = mot_dong(ly)
        if q == 'tu-choi' and len(ly) < 3:
            return None, 'Ghi lý do từ chối (ít nhất 3 chữ).'
        v.update(tt=q, ai=p['ten'], ai_ban=ban, luc_xet=int(now), ly_tc=ly if q == 'tu-choi' else '')
        if q == 'dong-y':
            v['han'] = int(now + HAN)
        return v, ''
    if q == 'huy':
        if gn._n(v['nguoi']) != gn._n(p['ten']):
            return None, 'Chỉ người xin mới huỷ được yêu cầu.'
        if v['tt'] != 'cho':
            return None, 'Yêu cầu đã được xét, không huỷ được nữa.'
        v.update(tt='huy', luc_xet=int(now))
        return v, ''
    giu = gn.nguoi_cua_ban(sd, v['chu'], cn)
    if not giu or gn._n(giu['ten']) != gn._n(p['ten']):
        return None, 'Chỉ người giữ tài liệu mới chia sẻ hay gỡ chia sẻ được.'
    if q == 'da-chia' and v['tt'] == 'dong-y':
        v.setdefault('chia', int(now))
    elif q == 'da-go' and v['tt'] == 'het-han':
        v.setdefault('go', int(now))
    else:
        return None, 'Yêu cầu không ở bước này.'
    return v, ''
