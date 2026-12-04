# -*- coding: utf-8 -*-
"""Hồ sơ của một bàn (bản 60): mỗi hồ sơ có mã riêng do người dùng mở, file chỉ vào hồ sơ khi người dùng gắn.

Bàn Việc không tự gộp file theo tên đối tác. Nó chỉ GỢI Ý một file có tên gần giống; người dùng bấm Gắn hay Không phải.
Sổ nằm trong hộp thư của thư mục làm việc (_hop-thu\\ho-so.json) nên đi theo vị trí bàn, không theo máy.

Trạng thái của từng file không nằm trong sổ: nó lấy từ phần `drive` máy chủ ghi trong ban-nay.json (file của bàn trong ba ngăn, và kệ đã duyệt).
Bàn Việc không sửa gì trên Drive. Bản đã duyệt là file trong kệ đã duyệt mà người dùng gắn vào hồ sơ; sổ chỉ ghi ngày, không kết luận
bản nào đang có hiệu lực. Mỗi lần xem, sổ ghi thêm một dòng vào dòng đời khi thấy file đã sang ngăn khác.
"""
import functools
import json
import os
import re
import threading
import time

import ghi_an_toan as gat

HOP_THU, TEN_SO = '_hop-thu', 'ho-so.json'
KIEU = ('duyet', 'viec')                 # tài liệu có duyệt (đi qua ba ngăn, có kệ đã duyệt) | việc thường (không có quy trình duyệt)
TOI_DA_HS, TOI_DA_TEP, TOI_DA_DOI = 500, 200, 60
TEN_NGAN = {'lam': '1_DangLam', 'cho': '2_ChoDuyet', 'xong': '3_DaXong'}
_MA_TEP = re.compile(r'^[A-Za-z0-9_\-]{10,100}$')
_MA_HS = re.compile(r'^HS-\d{4,6}$')
_BAN_SAO = re.compile(r'^(bản sao của|ban sao cua|copy of)\s+', re.I)
_KHOA = threading.Lock()


def _so_trong():
    return {'v': 1, 'ke': 0, 'ho': {}}


def _doc(thu_muc):
    p = os.path.join(thu_muc, HOP_THU, TEN_SO)
    try:
        if os.path.getsize(p) > 4000000:
            return _so_trong()
        with open(p, encoding='utf-8') as f:
            j = json.load(f)
    except (OSError, ValueError):
        return _so_trong()
    if not isinstance(j, dict) or not isinstance(j.get('ho'), dict):
        return _so_trong()
    ho = {}
    for ma, h in j['ho'].items():
        if not (isinstance(ma, str) and _MA_HS.match(ma) and isinstance(h, dict) and isinstance(h.get('ten'), str)):
            continue
        tep = [t for t in h.get('tep') or [] if isinstance(t, dict) and _MA_TEP.match(str(t.get('ma') or '')) and isinstance(t.get('ten'), str)]
        ho[ma] = {'ten': h['ten'][:120], 'kieu': h.get('kieu') if h.get('kieu') in KIEU else 'viec', 'mo': int(h.get('mo') or 0),
                  'tep': [{'ma': t['ma'], 'ten': t['ten'][:200], 'o': str(t.get('o') or '')[:8]} for t in tep][:TOI_DA_TEP],
                  'bo': [m for m in h.get('bo') or [] if isinstance(m, str) and _MA_TEP.match(m)][:TOI_DA_TEP],
                  'doi': [[int(d[0]), str(d[1])[:300]] for d in h.get('doi') or [] if isinstance(d, list) and len(d) == 2 and isinstance(d[0], (int, float))][-TOI_DA_DOI:]}
    return {'v': 1, 'ke': max(int(j.get('ke') or 0), 0), 'ho': ho}


def _ghi(thu_muc, so):
    d = os.path.join(thu_muc, HOP_THU)
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, TEN_SO)
    gat.ghi_json(p, so, ma_hoa='utf-8', ensure_ascii=False)     # thư mục đồng bộ: không .bak, thay một bước là đủ


def _bang(drive):
    """{mã Drive: (chỗ, mục)}: chỗ là 'lam' | 'cho' | 'xong' | '' (file của bàn, '' khi nằm ngoài ba ngăn) hay 'ke' (kệ đã duyệt)."""
    b = {}
    d = drive if isinstance(drive, dict) else {}
    for t in d.get('ke') or []:
        if isinstance(t, dict) and _MA_TEP.match(str(t.get('ma') or '')):
            b[t['ma']] = ('ke', t)
    for t in d.get('tep') or []:
        if isinstance(t, dict) and _MA_TEP.match(str(t.get('ma') or '')):
            b[t['ma']] = (t.get('ngan') if t.get('ngan') in TEN_NGAN else '', t)
    return b


def _kq(t):
    """Kết quả duyệt máy chủ ghi cho bản mới nhất của tệp (B35, khoá kq trong drive.tep): {'q': 'duyet'|'tra'|'sua', 'ai', 'luc', 'ly', 'n'} hay None.
    B59 'sua': bản mới nhất chưa ai xét nhưng một bản trước đã được duyệt (sửa sau khi duyệt, chưa duyệt lại); ai, luc là của lần duyệt đó."""
    k = (t or {}).get('kq')
    if not isinstance(k, dict) or k.get('q') not in ('duyet', 'tra', 'sua'):
        return None
    return {'q': k['q'], 'ai': str(k.get('ai') or '')[:80], 'luc': int(k.get('luc') or 0) if isinstance(k.get('luc'), (int, float)) else 0,
            'ly': str(k.get('ly') or '')[:300], 'n': int(k.get('n') or 0) if isinstance(k.get('n'), int) else 0}


# ---------- B35: người duyệt (chỉ bàn máy chủ ghi duyet.json có quyen true) ----------
DUYET, GUI_DUYET, TRA_DUYET = 'duyet.json', 'duyet-gui', 'duyet-tra'
_SHA = re.compile(r'^[0-9a-f]{64}$')
_SO_PHIEU = [0]


def doc_duyet(thu_muc):
    """Phần duyệt máy chủ ghi cho bàn này: {'ds', 'so_lay', 'luc'}, hay None khi bàn không có quyền (máy chủ kiểm quyền; ở đây chỉ đọc)."""
    p = os.path.join(thu_muc, HOP_THU, DUYET)
    try:
        if os.path.getsize(p) > 3000000:
            return None
        with open(p, encoding='utf-8') as f:
            j = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(j, dict) or j.get('quyen') is not True:
        return None
    ds = [d for d in j.get('ds') or [] if isinstance(d, dict) and _MA_TEP.match(str(d.get('tep') or '')) and _SHA.match(str(d.get('sha') or ''))]
    sl = [d for d in j.get('so_lay') or [] if isinstance(d, dict)]
    return {'ds': ds[:100], 'so_lay': sl[:500], 'luc': int(j.get('luc') or 0) if isinstance(j.get('luc'), (int, float)) else 0}


def gui_duyet(thu_muc, tep, sha, q, ly, now):
    """Ghi một phiếu duyệt hay trả lại vào hộp thư của bàn này. Chỉ tệp và đúng mã băm máy chủ vừa đưa. Sai thì ValueError kèm lời."""
    d = doc_duyet(thu_muc)
    if not d:
        raise ValueError('Bàn này không có quyền duyệt.')
    if not any(x['tep'] == tep and x['sha'] == sha for x in d['ds']):
        raise ValueError('Tệp này không còn chờ duyệt, hay đã có bản mới. Chờ danh sách mới rồi xem lại.')
    if q not in ('duyet', 'tra'):
        raise ValueError('Lệnh không hợp lệ.')
    ly = ' '.join(str(ly or '').split())
    if q == 'tra' and not 3 <= len(ly) <= 300:
        raise ValueError('Ghi lý do trả lại (từ 3 tới 300 ký tự).')
    g = os.path.join(thu_muc, HOP_THU, GUI_DUYET)
    os.makedirs(g, exist_ok=True)
    while True:                       # mã trùng phiếu cũ (cùng giây, sau khi chạy lại) thì lấy số kế: không đè phiếu chưa xét
        _SO_PHIEU[0] += 1
        ma = 'dv-%s-%03d' % (time.strftime('%Y%m%d-%H%M%S', time.localtime(now)), _SO_PHIEU[0] % 1000)
        p = os.path.join(g, ma + '.json')
        if not os.path.exists(p):
            break
    gat.ghi_json(p, {'ma': ma, 'tep': tep, 'sha': sha, 'q': q, 'ly': ly if q == 'tra' else ''}, ma_hoa='utf-8', ensure_ascii=False)
    return ma


def tra_duyet(thu_muc, n=20):
    """Các câu trả lời gần nhất của máy chủ cho phiếu duyệt: [{'ma', 'tt': 'nhan'|'khong', 'loi'}], mới nhất trước."""
    d = os.path.join(thu_muc, HOP_THU, TRA_DUYET)
    try:
        ten = sorted((f for f in os.listdir(d) if f.endswith('.json')), reverse=True)[:n]
    except OSError:
        return []
    ra = []
    for f in ten:
        try:
            with open(os.path.join(d, f), encoding='utf-8') as fh:
                j = json.loads(fh.read(4000))
        except (OSError, ValueError):
            continue
        if isinstance(j, dict) and j.get('tt') in ('nhan', 'khong'):
            ra.append({'ma': str(j.get('ma') or '')[:40], 'tt': j['tt'], 'loi': str(j.get('loi') or '')[:300]})
    return ra


def mo(thu_muc, ten, kieu, now):
    """Mở một hồ sơ mới. Trả về mã hồ sơ. Sai thì ValueError kèm lời cho người dùng."""
    ten = ' '.join(str(ten or '').split())[:120]
    if len(ten) < 2:
        raise ValueError('Đặt tên cho hồ sơ, ví dụ: Hợp đồng Tân Á.')
    if kieu not in KIEU:
        raise ValueError('Chọn loại hồ sơ: tài liệu có duyệt hay việc thường.')
    with _KHOA:
        so = _doc(thu_muc)
        if len(so['ho']) >= TOI_DA_HS:
            raise ValueError('Bàn này đã có %d hồ sơ. Báo người điều hành để dọn bớt.' % TOI_DA_HS)
        so['ke'] += 1
        ma = 'HS-%04d' % so['ke']
        while ma in so['ho']:
            so['ke'] += 1
            ma = 'HS-%04d' % so['ke']
        so['ho'][ma] = {'ten': ten, 'kieu': kieu, 'mo': int(now), 'tep': [], 'bo': [], 'doi': [[int(now), 'Bạn mở hồ sơ %s.' % ma]]}
        _ghi(thu_muc, so)
    return ma


def gan(thu_muc, ma_hs, ma_tep, drive, now):
    """Gắn một file (của bàn, hay một bản trong kệ đã duyệt) vào hồ sơ. Tên file lấy từ bản máy chủ gửi, không lấy từ trang."""
    bang = _bang(drive)
    if ma_tep not in bang:
        raise ValueError('Không thấy file này trong lượt lấy Drive gần nhất. Chờ lượt kế rồi thử lại.')
    cho, t = bang[ma_tep]
    with _KHOA:
        so = _doc(thu_muc)
        h = so['ho'].get(ma_hs)
        if not h:
            raise ValueError('Không có hồ sơ %s.' % ma_hs)
        for k, x in so['ho'].items():
            if any(e['ma'] == ma_tep for e in x['tep']):
                raise ValueError('File này đã nằm trong hồ sơ %s.' % k if k != ma_hs else 'File này đã nằm trong hồ sơ rồi.')
        if h['kieu'] != 'duyet' and cho == 'ke':
            raise ValueError('Hồ sơ việc thường không có bản đã duyệt.')
        if len(h['tep']) >= TOI_DA_TEP:
            raise ValueError('Hồ sơ đã đủ %d file.' % TOI_DA_TEP)
        h['tep'].append({'ma': ma_tep, 'ten': str(t.get('ten') or '')[:200], 'o': cho})
        h['bo'] = [m for m in h['bo'] if m != ma_tep]
        h['doi'] = (h['doi'] + [[int(now), 'Bạn gắn %s%s vào hồ sơ.' % ('bản đã duyệt ' if cho == 'ke' else '', t.get('ten') or '')]])[-TOI_DA_DOI:]
        _ghi(thu_muc, so)


def go(thu_muc, ma_hs, ma_tep, now):
    """Gỡ một file khỏi hồ sơ. File trên Drive không đổi gì."""
    with _KHOA:
        so = _doc(thu_muc)
        h = so['ho'].get(ma_hs)
        if not h:
            raise ValueError('Không có hồ sơ %s.' % ma_hs)
        t = next((e for e in h['tep'] if e['ma'] == ma_tep), None)
        if not t:
            raise ValueError('File này không nằm trong hồ sơ.')
        h['tep'] = [e for e in h['tep'] if e['ma'] != ma_tep]
        h['doi'] = (h['doi'] + [[int(now), 'Bạn gỡ %s khỏi hồ sơ.' % t['ten']]])[-TOI_DA_DOI:]
        _ghi(thu_muc, so)


def bo_goi(thu_muc, ma_hs, ma_tep):
    """Người dùng bấm Không phải: thôi gợi ý file này cho hồ sơ này."""
    if not _MA_TEP.match(str(ma_tep or '')):
        raise ValueError('Mã file không hợp lệ.')
    with _KHOA:
        so = _doc(thu_muc)
        h = so['ho'].get(ma_hs)
        if not h:
            raise ValueError('Không có hồ sơ %s.' % ma_hs)
        if ma_tep not in h['bo']:
            h['bo'] = (h['bo'] + [ma_tep])[-TOI_DA_TEP:]
            _ghi(thu_muc, so)


def _tu_khoa(ten):
    """Các chữ đáng so trong một tên file (tên đối tác, tên việc): bỏ phần mở rộng, bỏ ngày, bỏ mã loại ngắn như HD, BG, PL01, T11.
    Chỉ dùng để gợi ý; không bao giờ dùng để tự gắn."""
    ten = str(ten)
    return _chu(ten) if len(ten) <= 255 else _chu.__wrapped__(ten)     # tên dài bất thường từ ban-nay.json không nằm lại trong bộ nhớ


@functools.lru_cache(maxsize=16384)     # B24 T046: mỗi lần trang hỏi, mọi hồ sơ tách chữ lại cùng các tên file
def _chu(ten):
    goc = _BAN_SAO.sub('', os.path.splitext(ten)[0].strip()).lower()
    return frozenset(x for x in re.split(r'[_\s]+', goc) if len(x) >= 4 and not re.match(r'^\d{4}-\d{2}-\d{2}', x) and not re.match(r'^[a-z]{1,3}\d*$', x))


def _goi_y(h, ung, da_gan):
    """Một file chưa nằm trong hồ sơ nào mà tên có chung một chữ đáng so với một file của hồ sơ này. Chỉ là gợi ý: người dùng quyết.
    ung: bảng Drive (_bang) đã xếp mới trước, xếp một lần cho mọi hồ sơ."""
    cua = set()
    for e in h['tep']:
        cua |= _tu_khoa(e['ten'])
    if not cua:
        return None
    for ma, (cho, t) in ung:
        if ma in da_gan or ma in h['bo'] or (cho == 'ke' and h['kieu'] != 'duyet'):
            continue
        if _tu_khoa(t.get('ten') or '') & cua:
            return {'ma': ma, 'ten': str(t.get('ten') or ''), 'o': cho}
    return None


def xem(thu_muc, drive, now):
    """Bản cho trang: các hồ sơ (mới động tới trước), file của bàn chưa vào hồ sơ nào, và kệ đã duyệt.
    Mỗi file trong hồ sơ: {'ma', 'ten', 'o': 'lam'|'cho'|'xong'|''|'ke'|'mat', 'tu'}; 'mat' là lượt lấy Drive gần nhất không còn thấy file."""
    bang = _bang(drive)
    ung = sorted(bang.items(), key=lambda x: (-int(x[1][1].get('tu') or 0), x[0]))
    with _KHOA:
        so = _doc(thu_muc)
        doi_so = False
        da_gan = {e['ma'] for h in so['ho'].values() for e in h['tep']}
        ds = []
        for ma, h in so['ho'].items():
            tep, duyet = [], []
            for e in h['tep']:
                cho, t = bang.get(e['ma'], ('mat', None))
                if t and (cho != e['o'] or (t.get('ten') and t['ten'] != e['ten'])):
                    if cho != e['o'] and cho in TEN_NGAN and e['o'] != 'ke':        # file sang ngăn khác trên Drive: ghi một dòng vào dòng đời
                        h['doi'] = (h['doi'] + [[int(t.get('tu') or now), '%s sang ngăn %s.' % (t.get('ten') or e['ten'], TEN_NGAN[cho])]])[-TOI_DA_DOI:]
                    e['o'], e['ten'] = cho, str(t.get('ten') or e['ten'])[:200]
                    doi_so = True
                x = {'ma': e['ma'], 'ten': e['ten'], 'o': cho, 'tu': int(t.get('tu') or 0) if t else 0, 'kq': _kq(t)}
                if cho == 'ke':
                    duyet.append(dict(x, nhom=str(t.get('nhom') or '')))
                else:
                    tep.append(x)
            duyet.sort(key=lambda x: -x['tu'])
            ds.append({'ma': ma, 'ten': h['ten'], 'kieu': h['kieu'], 'mo': h['mo'], 'tep': tep, 'duyet': duyet, 'doi': h['doi'][::-1][:30],
                       'goi': _goi_y(h, ung, da_gan), 'moi': max([h['mo']] + [d[0] for d in h['doi'][-1:]])})
        if doi_so:
            try:
                _ghi(thu_muc, so)
            except OSError:
                pass
    ds.sort(key=lambda x: (-x['moi'], x['ma']))
    le = [dict(ma=m, ten=str(t.get('ten') or ''), o=cho, tu=int(t.get('tu') or 0), kq=_kq(t)) for m, (cho, t) in bang.items() if cho != 'ke' and m not in da_gan]
    ke = [dict(ma=m, ten=str(t.get('ten') or ''), nhom=str(t.get('nhom') or ''), tu=int(t.get('tu') or 0)) for m, (cho, t) in bang.items() if cho == 'ke']
    le.sort(key=lambda x: (-x['tu'], x['ten']))
    ke.sort(key=lambda x: (-x['tu'], x['ten']))
    d = drive if isinstance(drive, dict) else {}
    return {'ho': ds, 'le': le, 'ke': ke, 'nhac': [n for n in d.get('nhac') or [] if isinstance(n, dict)][:50], 'co_drive': isinstance(drive, dict)}
