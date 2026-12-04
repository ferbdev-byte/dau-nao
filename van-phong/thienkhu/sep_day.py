# -*- coding: utf-8 -*-
"""B59 phần 2: người duyệt (sếp) bỏ file lên Drive của chính mình rồi chọn: chỉ mình tôi (không phiếu nào), đã duyệt đưa vào kho công ty,
hay gửi cho một hay nhiều bàn kèm việc cần làm và hạn. Quy tắc thuần: không đụng đĩa, không gọi mạng. Lắp ráp ở may_chu/sep_day.py.

Phiếu do Bàn Việc ghi (_hop-thu\\sep-day\\<mã>.json) là dữ liệu: người gửi phiếu là bàn của thư mục chứa phiếu, không lấy tên từ phiếu.
Không đổi quyền Drive, không chép file sang bàn khác: bàn nhận chỉ thấy tên, việc, hạn và đoạn đầu bản chép trên máy chủ.
Sổ (Nhat-ky\\sep-day.json): {"v": 1, "phieu": {"<bàn>/<mã>": [lúc, tt, lời]},
  "gui": {"<mã>": {"tep", "ten", "tu", "den": [bàn], "viec", "han", "luc", "thu": lúc thu hồi hay 0, "tt": {"<bàn>": {"xem", "lam", "nho"}}}},
  "kho": {"<mã>": {"tep", "ten", "tu", "luc", "thu"}}}
"""
import datetime
import re
import unicodedata

_MA = re.compile(r'^sd-[0-9]{8}-[0-9]{6}-[0-9]{3}$')
_TEP = re.compile(r'^[A-Za-z0-9_\-]{10,100}$')
_HAN = re.compile(r'^\d{4}-\d{2}-\d{2}$')
LENH_SEP = ('kho', 'gui', 'thu')            # chỉ bàn người duyệt
LENH_NHAN = ('xem', 'lam', 'nho')           # bàn được gửi: đã xem, đã làm xong, nhờ sếp chia sẻ thư mục
CHO_TOI_DA = 86400                          # phiếu chờ file về máy chủ tối đa chừng này giây, quá thì trả lời không làm được
GIU_PHIEU = 30 * 86400
TOI_DA_DEN = 20


def _n(s):
    return unicodedata.normalize('NFC', s).casefold()


def so_moi():
    return {'v': 1, 'phieu': {}, 'gui': {}, 'kho': {}}


def doc_so(j):
    """Sổ đọc từ đĩa, hay sổ rỗng khi sai dạng."""
    if not isinstance(j, dict) or not all(isinstance(j.get(k), dict) for k in ('phieu', 'gui', 'kho')):
        return so_moi()
    return j


def ma_tu_ten(ten):
    """Mã phiếu lấy từ tên tệp, hay None khi tên sai dạng."""
    return ten[:-5] if ten.endswith('.json') and _MA.match(ten[:-5]) else None


def doc_phieu(j, ma):
    """Phiếu đã kiểm dạng {'lenh', 'tep', 'ten', 'den', 'viec', 'han', 'goc'}, hay câu lỗi (str). ma: mã lấy từ tên tệp."""
    if not isinstance(j, dict) or j.get('ma') != ma:
        return 'Phiếu không đọc được, hay tên tệp khác mã phiếu.'
    lenh = j.get('lenh')
    if lenh not in LENH_SEP + LENH_NHAN:
        return 'Lệnh không hợp lệ.'
    p = {'lenh': lenh, 'tep': '', 'ten': '', 'den': [], 'viec': '', 'han': '', 'goc': ''}
    if lenh in ('kho', 'gui'):
        tep, ten = j.get('tep') or '', j.get('ten') or ''
        if not (isinstance(tep, str) and (not tep or _TEP.match(tep))) or not isinstance(ten, str) or not (tep or ten.strip()) \
                or len(ten) > 255 or any(c in ten for c in '\\/:*?"<>|'):
            return 'Phiếu sai dạng: thiếu file.'
        p['tep'], p['ten'] = tep, ten.strip()
    if lenh == 'gui':
        den, viec, han = j.get('den'), j.get('viec') or '', j.get('han') or ''
        if not isinstance(den, list) or not den or len(den) > TOI_DA_DEN or not all(isinstance(x, str) and 0 < len(x.strip()) <= 80 for x in den):
            return 'Chọn từ một tới %d bàn để gửi.' % TOI_DA_DEN
        if not isinstance(viec, str) or not isinstance(han, str):
            return 'Phiếu sai dạng.'
        viec = ' '.join(viec.split())
        if len(viec) > 500:
            return 'Việc cần làm dài quá 500 ký tự.'
        if han:
            try:
                if not _HAN.match(han):
                    raise ValueError
                datetime.date.fromisoformat(han)
            except ValueError:
                return 'Hạn không đúng dạng năm-tháng-ngày.'
        p['den'], p['viec'], p['han'] = list(dict.fromkeys(x.strip() for x in den)), viec, han
    if lenh in ('thu',) + LENH_NHAN:
        goc = j.get('goc')
        if not (isinstance(goc, str) and _MA.match(goc)):
            return 'Phiếu sai dạng: thiếu mã phiếu gốc.'
        p['goc'] = goc
    return p


def tim_tep(ds, p):
    """File của phiếu trong danh sách file Drive của bàn người gửi (drive_nhac.cua_ban: [{'ma', 'ten', 'ngan', 'tu'}]): theo mã Drive,
    hay theo tên (file vừa bỏ, Bàn Việc chưa biết mã: lấy file cùng tên vào gần nhất). None khi máy chủ chưa thấy."""
    ds = [t for t in ds or [] if isinstance(t, dict) and t.get('ma')]
    if p['tep']:
        return next((t for t in ds if t['ma'] == p['tep']), None)
    cung = [t for t in ds if _n(str(t.get('ten') or '')) == _n(p['ten'])]
    return max(cung, key=lambda t: int(t.get('tu') or 0)) if cung else None


def gui(so, ma, ai, t, p, cac_ban, now):
    """Ghi một lần gửi. cac_ban: tên thư mục bàn có thật. Trả về '' hay câu lỗi."""
    goc = {_n(b): b for b in cac_ban}
    den = [goc[_n(b)] for b in p['den'] if _n(b) in goc and _n(b) != _n(ai)]
    if not den:
        return 'Không có bàn nào trong danh sách gửi (bàn không còn, hay chỉ có bàn của bạn).'
    so['gui'][ma] = {'tep': t['ma'], 'ten': str(t.get('ten') or p['ten'])[:255], 'tu': ai, 'den': den, 'viec': p['viec'], 'han': p['han'],
                     'luc': int(now), 'thu': 0, 'tt': {b: {} for b in den}}
    return ''


def kho(so, ma, ai, t, now):
    so['kho'][ma] = {'tep': t['ma'], 'ten': str(t.get('ten') or '')[:255], 'tu': ai, 'luc': int(now), 'thu': 0}


def thu(so, ai, goc, now):
    """Thu hồi một lần gửi hay bỏ một file khỏi kho công ty, chỉ của chính bàn ai. Trả về ('gui'|'kho', mục) hay ('', câu lỗi)."""
    for loai in ('gui', 'kho'):
        x = so[loai].get(goc)
        if x is None:
            continue
        if _n(x['tu']) != _n(ai):
            return '', 'Chỉ người gửi mới thu hồi được.'
        if x['thu']:
            return '', 'Đã thu hồi rồi.'
        x['thu'] = int(now)
        return loai, x
    return '', 'Không thấy lần gửi này.'


def danh_dau(so, ai, goc, q, now):
    """Bàn ai báo đã xem, đã làm xong, hay nhờ sếp chia sẻ thư mục. Trả về '' hay câu lỗi."""
    x = so['gui'].get(goc)
    b = next((b for b in (x or {}).get('den') or [] if _n(b) == _n(ai)), None)
    if not x or not b or x['thu']:
        return 'Lần gửi này không còn dành cho bàn bạn.'
    x['tt'].setdefault(b, {}).setdefault(q, int(now))      # giữ lần đầu
    return ''


def cho_ban(so, ban, la_sep, cac_ban, xem_truoc, toi_da=50):
    """Nội dung sep-day.json cho một bàn (chưa kèm trả lời phiếu): 'nhan' là file được gửi tới bàn này (còn hiệu lực), 'gui' và 'kho' là
    những gì bàn này đã gửi (chỉ bàn người duyệt), 'ban' là các bàn gửi được. xem_truoc(mã Drive) -> các dòng đầu (rỗng khi tài liệu kín)."""
    k = _n(ban)
    nhan = []
    for ma, x in so['gui'].items():
        b = next((b for b in x['den'] if _n(b) == k), None)
        if b and not x['thu']:
            tt = x['tt'].get(b) or {}
            nhan.append({'ma': ma, 'tep': x['tep'], 'ten': x['ten'], 'tu': x['tu'], 'viec': x['viec'], 'han': x['han'], 'luc': x['luc'],
                         'xem': xem_truoc(x['tep']), 'da_xem': tt.get('xem', 0), 'da_lam': tt.get('lam', 0), 'nho': tt.get('nho', 0)})
    ra = {'v': 1, 'sep': bool(la_sep), 'nhan': sorted(nhan, key=lambda d: -d['luc'])[:toi_da]}
    if la_sep:
        ra['gui'] = sorted(({'ma': ma, 'ten': x['ten'], 'den': x['den'], 'viec': x['viec'], 'han': x['han'], 'luc': x['luc'], 'thu': x['thu'],
                             'tt': [{'ban': b, 'xem': (x['tt'].get(b) or {}).get('xem', 0), 'lam': (x['tt'].get(b) or {}).get('lam', 0),
                                     'nho': (x['tt'].get(b) or {}).get('nho', 0)} for b in x['den']]}
                            for ma, x in so['gui'].items() if _n(x['tu']) == k), key=lambda d: -d['luc'])[:toi_da]
        ra['kho'] = sorted(({'ma': ma, 'ten': x['ten'], 'luc': x['luc'], 'thu': x['thu']} for ma, x in so['kho'].items() if _n(x['tu']) == k),
                           key=lambda d: -d['luc'])[:toi_da]
        ra['ban'] = sorted(b for b in cac_ban if _n(b) != k)
    return ra


def don(so, now):
    """Bỏ dấu phiếu đã trả lời quá GIU_PHIEU (tệp phiếu của bàn đã cũ)."""
    for k in [k for k, v in so['phieu'].items() if now - v[0] > GIU_PHIEU]:
        del so['phieu'][k]
