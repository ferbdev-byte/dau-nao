# -*- coding: utf-8 -*-
"""Người duyệt xét tài liệu trong 2_ChoDuyet (B35). Host không ghi Drive: quyết định nằm trong sổ phiên bản (phien_ban.ghi_duyet).

Quyền: khoá nguoi_duyet của cau-hinh.json, danh sách tên bàn. Thiếu hay sai kiểu là không bàn nào có quyền.
Phiếu của bàn duyệt là dữ liệu: người duyệt là bàn của thư mục chứa phiếu, không lấy tên từ phiếu; mã băm trong phiếu phải đúng bản mới nhất.
Chỉ đọc bản chép của chính máy chủ (Luu-tru\\_Drive-ban) để xem trước và so khác biệt.
"""
import difflib
import os
import re
import unicodedata

from . import phien_ban

XEM, KHAC, TOI_DA, DAI = 30, 40, 50, 200      # dòng xem trước, dòng khác biệt, số tệp, ký tự mỗi dòng
_MA_PHIEU = re.compile(r'^[0-9a-z\-]{6,40}$')
_SHA = re.compile(r'^[0-9a-f]{64}$')
_NHO = {}                                      # (sha bản trước, sha bản này) -> (xem, khác): không đọc lại tài liệu mỗi lượt ghi


def _n(s):
    return unicodedata.normalize('NFC', s)


def khoa(s):
    """Khoá so tên bàn: NFC, không phân biệt hoa thường (thư mục trên Windows cũng không phân biệt)."""
    return _n(s).casefold()


def quyen(v):
    """Tập khoá tên bàn (khoa) có quyền duyệt và xem sổ lấy tài liệu; giá trị không phải danh sách chuỗi thì rỗng."""
    if not isinstance(v, list):
        return set()
    return {khoa(x.strip()) for x in v if isinstance(x, str) and 0 < len(x.strip()) <= 80}


def _dong(kho, v):
    try:
        return phien_ban.doc_dong(os.path.join(kho, v.get('tep') or ''))
    except (OSError, ValueError):
        return []


def xem_khac(kho, truoc, nay):
    """(tối đa XEM dòng đầu của bản này, tối đa KHAC dòng +/- so với bản trước). Không có bản trước thì không có khác biệt."""
    k = ((truoc or {}).get('sha', ''), nay['sha'])
    if k not in _NHO:
        if len(_NHO) > 500:
            _NHO.clear()
        moi = _dong(kho, nay)
        khac = []
        if truoc:
            for d in difflib.unified_diff(_dong(kho, truoc), moi, lineterm='', n=0):
                if d[:1] in '+-' and not d.startswith(('+++', '---')):
                    khac.append(d[:DAI])
        _NHO[k] = ([d[:DAI] for d in moi[:XEM]], khac[:KHAC])
    return _NHO[k]


def cho_duyet(kho, so, ngan, nguoi, toi_da=TOI_DA, kin=lambda dr: False):
    """Tệp trong 2_ChoDuyet của mọi bàn khác bàn nguoi, đã có trong sổ phiên bản, mới nhất trước.
    ngan: {bàn: {'tep': [{'ma', 'ten', 'ngan', 'tu', ...}]}} như drive_nhac.cua_ban trả về.
    kin(đường Drive) đúng thì không đưa chữ xem trước hay khác biệt (tài liệu kín chỉ người điều hành xem trên máy chủ)."""
    ds = []
    for b, x in (ngan or {}).items():
        if _n(b) == _n(nguoi):
            continue
        for t in (x or {}).get('tep') or []:
            s = so['tep'].get(t.get('ma'))
            if t.get('ngan') != 'cho' or not s or not s.get('ban') or s.get('mat'):
                continue
            nay = s['ban'][-1]
            dr = ((nay.get('o') or [{}])[-1].get('drive') or '')
            xem, khac = ([], []) if kin(dr) else xem_khac(kho, s['ban'][-2] if len(s['ban']) > 1 else None, nay)
            ds.append({'tep': t['ma'], 'ban': b, 'ten': str(t.get('ten') or nay.get('ten') or '')[:200], 'n': nay['n'], 'sha': nay['sha'],
                       'tu': int(t.get('tu') or 0), 'xem': xem, 'khac': khac, 'kq': phien_ban.ket_qua(s)})
    return sorted(ds, key=lambda d: (-d['tu'], d['ten']))[:toi_da]


def doc_phieu(j):
    """Phiếu duyệt đã kiểm dạng: {'ma', 'tep', 'sha', 'q', 'ly'}, hay câu lỗi (str)."""
    if not isinstance(j, dict):
        return 'Phiếu không đọc được.'
    ma, tep, sha, q, ly = j.get('ma'), j.get('tep'), j.get('sha'), j.get('q'), j.get('ly', '')
    if not (isinstance(ma, str) and _MA_PHIEU.match(ma)) or not (isinstance(tep, str) and phien_ban._MA.match(tep)) \
            or not (isinstance(sha, str) and _SHA.match(sha)) or q not in ('duyet', 'tra') or not isinstance(ly, str):
        return 'Phiếu sai dạng.'
    ly = ' '.join(ly.split())
    if q == 'tra' and not 3 <= len(ly) <= 300:
        return 'Trả lại thì ghi lý do từ 3 tới 300 ký tự.'
    return {'ma': ma, 'tep': tep, 'sha': sha, 'q': q, 'ly': ly if q == 'tra' else ''}


def xet(ai, p, ds_quyen, ngan):
    """Kiểm quyền và chỗ của tệp cho một phiếu đã đọc. Trả về '' khi được ghi, hay câu lỗi. Mã băm và phiếu trùng do phien_ban.ghi_duyet kiểm."""
    if khoa(ai) not in ds_quyen:
        return 'Bàn này không có quyền duyệt.'
    chu = [b for b, x in (ngan or {}).items() for t in (x or {}).get('tep') or [] if t.get('ma') == p['tep']]
    if not chu:
        return 'Tệp không còn trên Drive của bàn nào.'
    if khoa(chu[0]) == khoa(ai):
        return 'Không tự duyệt tài liệu của chính bàn mình.'
    if not any(t.get('ma') == p['tep'] and t.get('ngan') == 'cho' for t in ngan[chu[0]].get('tep') or []):
        return 'Tệp không còn ở ngăn 2_ChoDuyet.'
    return ''


def kq_cho_ban(tep, so):
    """Thêm kết quả duyệt của bản mới nhất vào từng tệp của một bàn (bản sao, không đổi danh sách gốc).
    B59: bản mới nhất chưa ai xét mà có bản trước đã duyệt thì q 'sua' (sửa sau khi duyệt, chưa duyệt lại), kèm ai và lúc của lần duyệt đó."""
    ra = []
    for t in tep or []:
        s = so['tep'].get(t.get('ma'))
        k = phien_ban.ket_qua(s)
        xet = [v['duyet'][-1] for v in (s or {}).get('ban') or [] if v.get('duyet')]
        if not k and xet and xet[-1].get('q') == 'duyet':      # lần xét gần nhất là duyệt (bị trả lại rồi sửa thì chỉ là chờ duyệt)
            k = {'q': 'sua', 'ai': xet[-1].get('ai', ''), 'luc': xet[-1].get('luc', 0), 'n': s['ban'][-1]['n']}
        ra.append(dict(t, kq={'q': k['q'], 'ai': k['ai'], 'luc': k['luc'], 'ly': k.get('ly', ''), 'n': k['n']}) if k else t)
    return ra


def nhat_ky(so, chu, che, toi_da=200):
    """Nhật ký duyệt cho trang điều hành: mọi quyết định trong sổ phiên bản, mới nhất trước.
    [{'ten', 'ban' (bàn chủ tệp), 'ai', 'q', 'ly', 'luc', 'n'}]. chu(đường Drive) -> bàn chủ; che(tên) -> tên đã che khi giống bí mật."""
    ra = []
    for t in (so or {}).get('tep', {}).values():
        for v in t.get('ban') or []:
            for d in v.get('duyet') or []:
                dr = ((v.get('o') or [{}])[-1].get('drive') or '')
                ra.append({'ten': che(str(v.get('ten') or dr.rsplit('/', 1)[-1])[:200]), 'ban': chu(dr) if dr else '', 'ai': str(d.get('ai') or ''),
                           'q': d.get('q'), 'ly': str(d.get('ly') or '')[:300], 'luc': int(d.get('luc') or 0), 'n': v.get('n', 0)})
    return sorted(ra, key=lambda x: -x['luc'])[:toi_da]


def qua_han(so, ngan, now, ngay):
    """Tệp ở 2_ChoDuyet mà bản mới nhất chưa ai xét quá ngay ngày (tính từ lúc vào ngăn): [(bàn, tên, lúc vào ngăn)], lâu nhất trước."""
    ra = []
    for b, x in (ngan or {}).items():
        for t in (x or {}).get('tep') or []:
            s = so['tep'].get(t.get('ma'))
            if t.get('ngan') == 'cho' and s and s.get('ban') and not s.get('mat') and not phien_ban.ket_qua(s) and now - int(t.get('tu') or now) > ngay * 86400:
                ra.append((b, str(t.get('ten') or ''), int(t['tu'])))
    return sorted(ra, key=lambda x: x[2])
