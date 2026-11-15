# -*- coding: utf-8 -*-
"""Biến động ngân hàng: máy chủ tự ghi mọi khoản tiền vào, ra của tài khoản công ty; kế toán chỉ giải trình từng khoản.

Vì sao có phần này. Sổ do người ghi thì người ghi quên được, ghi thiếu được, và nghỉ việc thì mang theo cách ghi. Tiền qua ngân hàng thì khác:
ngân hàng đã ghi sẵn từng khoản. Máy chủ hỏi cổng SePay (dịch vụ đọc biến động số dư, chỉ đọc) vài phút một lần và chép từng khoản vào kho
của công ty, Luu-tru\\_Ke-toan\\_ngan-hang. Kho đó chỉ thêm, không sửa, không xoá: không ai giấu được một khoản đã qua tài khoản.

Phần của người. Máy biết tiền đi lúc nào, bao nhiêu, nội dung chuyển khoản; máy không biết đó là lương, ứng lương hay mua xăng. Mỗi khoản mới
được đưa xuống bàn kế toán thành một file trong _hop-thu\\ngan-hang (trung tâm chỉ tạo file mới, như mọi thứ nó đặt vào thư mục nhân viên).
Kế toán chọn loại và ghi chú trong Bàn Việc; Bàn Việc ghi lời giải trình vào _hop-thu\\giai-trinh, Syncthing đưa về, máy chủ chép vào sổ giải
trình của công ty. Sửa lời giải trình là thêm một dòng mới: dòng cũ vẫn còn.

Ba điều máy tự canh, không cần ai nhớ:
- khoản nào quá hai ngày chưa ai giải trình;
- khoản nào được ghi là việc riêng (tài khoản là của công ty, việc riêng đi qua đó thì người điều hành phải biết);
- số dư có nối liền không: số dư sau một khoản phải bằng số dư trước đó cộng trừ đúng khoản ấy. Hở ra là có khoản máy chưa ghi được.

Mô-đun này là mã thuần cộng một hàm gọi mạng (`lay`). Nó không sửa gì bên ngân hàng: SePay chỉ đọc, và máy chủ chỉ gọi đúng một địa chỉ đọc.
Khoá SePay do người điều hành tự đặt vào một file ngoài kho; mã này nhận khoá qua tham số, không bao giờ ghi hay in nó ra.
"""
import datetime
import html
import json
import os
import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

GOC = 'https://userapi.sepay.vn'
THU = '_ngan-hang'                    # trong Luu-tru\_Ke-toan, chỉ nằm trên máy chủ
HOP = 'ngan-hang'                     # trong _hop-thu của bàn kế toán: mỗi biến động một file do trung tâm tạo
TRA = 'giai-trinh'                    # trong _hop-thu của bàn kế toán: lời giải trình do Bàn Việc ghi
SO_GT = 'giai-trinh.jsonl'
BAO_CAO = 'bien-dong.html'
LOAI_RA = ('Chi lương', 'Ứng lương', 'Chi hoạt động', 'Rút tiền mặt', 'Việc riêng', 'Khác')
LOAI_VAO = ('Thu', 'Nộp tiền mặt', 'Việc riêng', 'Khác')
CAN_GHI_CHU = ('Chi hoạt động', 'Việc riêng', 'Khác')     # ba loại này không tự nói lên tiền đi đâu: phải có ghi chú
RIENG = 'Việc riêng'
HAN = 2 * 86400                       # quá hai ngày chưa giải trình thì người điều hành được báo
GAN = 7 * 86400                       # việc riêng và chỗ hở số dư được nhắc trong bảy ngày, sau đó chỉ còn trong báo cáo
LUI = 3 * 86400                       # mỗi lượt hỏi lùi lại ba ngày, để khoản ngân hàng ghi muộn không lọt
TRA_TOI_DA = 2000000
TRANG_TOI_DA = 30                     # mỗi lượt hỏi nhiều nhất 30 trang, mỗi trang 100 khoản
TEP_TOI_DA = 4000
_ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9\-]{5,63}$')
_LUC = re.compile(r'(\d{4})-(\d\d)-(\d\d)[ T](\d\d):(\d\d):(\d\d)')
_NGAY = re.compile(r'\d{4}-\d\d-\d\d$')


def dia_chi(url):
    """Chỉ nhận địa chỉ https; http chỉ cho chính máy này (để thử). Không hợp lệ thì dùng địa chỉ thật của SePay."""
    u = str(url or '').strip().rstrip('/')
    return u if re.fullmatch(r'https://[A-Za-z0-9.\-]+(:\d+)?', u) or re.fullmatch(r'http://(127\.0\.0\.1|localhost)(:\d+)?', u) else GOC


def _chu(v, n):
    return ' '.join(''.join(c if c >= ' ' and c != '\x7f' else ' ' for c in str(v if v is not None else '')).split())[:n]


def _so(v):
    """Số tiền nguyên không âm, hoặc None. SePay trả số nguyên; chuỗi số và số thực tròn cũng nhận, mọi thứ khác thì không."""
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, str):
        v = v.strip()
        if not re.fullmatch(r'\d{1,14}(\.0+)?', v):
            return None
        v = float(v)
    if not isinstance(v, (int, float)) or v != v or v < 0 or v > 1e13 or v != int(v):
        return None
    return int(v)


def giay(luc):
    """Chuỗi 'YYYY-MM-DD HH:MM:SS' (giờ Việt Nam, cũng là giờ máy chủ) thành giây; hỏng thì 0."""
    m = _LUC.match(str(luc or ''))
    try:
        return time.mktime(datetime.datetime(*map(int, m.groups())).timetuple()) if m else 0.0
    except (ValueError, OverflowError):
        return 0.0


def chuan(x):
    """Một giao dịch SePay thành bản ghi của công ty, hoặc None khi thiếu mã, thiếu giờ hay không có tiền. Chỉ giữ những trường cần."""
    if not isinstance(x, dict):
        return None
    ma, m = str(x.get('id') or ''), _LUC.match(str(x.get('transaction_date') or ''))
    if not _ID.match(ma) or not m:
        return None
    luc = '%s-%s-%s %s:%s:%s' % m.groups()
    vao, ra = _so(x.get('amount_in')) or 0, _so(x.get('amount_out')) or 0
    if not giay(luc) or not max(vao, ra):
        return None
    return {'id': ma, 'luc': luc, 'tk': ''.join(c for c in str(x.get('account_number') or '') if c.isalnum())[:32], 'nh': _chu(x.get('bank_brand_name'), 20),
            'chieu': 'vao' if vao >= ra else 'ra', 'tien': max(vao, ra), 'du': _so(x.get('accumulated')), 'nd': _chu(x.get('transaction_content'), 300),
            'ma': _chu(x.get('reference_number'), 60)}


class _KhongChuyen(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):      # không theo lệnh chuyển hướng: khoá không bao giờ đi tới một địa chỉ khác địa chỉ đã cấu hình
        return None


def lay(khoa, tu, goc=GOC, het_gio=30, trang_toi_da=TRANG_TOI_DA):
    """Hỏi SePay mọi giao dịch từ lúc `tu` ('YYYY-MM-DD HH:MM:SS'), cũ trước. Chỉ đọc.
    Trả về {'ok', 'code', 'ds': các bản ghi đã chuẩn hoá, 'con': còn trang chưa đọc}. code là None khi không nối được."""
    mo, ra = urllib.request.build_opener(_KhongChuyen), []
    for trang in range(1, trang_toi_da + 1):
        q = urllib.parse.urlencode({'transaction_date_from': tu, 'transaction_date_sort': 'asc', 'per_page': 100, 'page': trang})
        req = urllib.request.Request(goc + '/v2/transactions?' + q, headers={'Authorization': 'Bearer ' + khoa, 'Accept': 'application/json', 'User-Agent': 'TrungTam/2'})
        try:
            with mo.open(req, timeout=het_gio) as r:
                code, data = r.status, r.read(TRA_TOI_DA + 1)
        except urllib.error.HTTPError as e:
            return {'ok': False, 'code': e.code, 'ds': ra, 'con': True}
        except Exception:
            return {'ok': False, 'code': None, 'ds': ra, 'con': True}
        try:
            j = json.loads(data.decode('utf-8')) if len(data) <= TRA_TOI_DA else None
        except ValueError:
            j = None
        ds = j.get('data') if isinstance(j, dict) else None
        if not isinstance(ds, list):
            return {'ok': False, 'code': code, 'ds': ra, 'con': True}
        ra += [g for g in (chuan(x) for x in ds[:200]) if g]
        trang_ke = ((j.get('meta') or {}).get('pagination') or {}) if isinstance(j.get('meta'), dict) else {}
        if not ds or not trang_ke.get('has_more'):
            return {'ok': True, 'code': code, 'ds': ra, 'con': False}
    return {'ok': True, 'code': 200, 'ds': ra, 'con': True}


# ---------- kho của công ty: chỉ thêm ----------
def _doc_dong(p):
    try:
        with open(p, encoding='utf-8') as f:
            for ln in f:
                try:
                    j = json.loads(ln)
                except ValueError:
                    continue                    # một dòng ghi dở lúc mất điện: bỏ dòng đó, các dòng khác vẫn dùng
                if isinstance(j, dict):
                    yield j
    except OSError:
        return


def _them_dong(p, ds):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'a', encoding='utf-8', newline='\n') as f:
        f.write(''.join(json.dumps(x, ensure_ascii=False, sort_keys=True) + '\n' for x in ds))
        f.flush()
        os.fsync(f.fileno())


def doc(thu):
    """Đọc kho: ({mã: biến động}, {mã: lời giải trình mới nhất}). Biến động trùng mã thì giữ bản ghi đầu."""
    gd, gt = {}, {}
    try:
        ten = sorted(f for f in os.listdir(thu) if re.fullmatch(r'bien-dong-\d{4}-\d\d\.jsonl', f))
    except OSError:
        ten = []
    for f in ten:
        for j in _doc_dong(os.path.join(thu, f)):
            if _ID.match(str(j.get('id') or '')) and giay(j.get('luc')) and _so(j.get('tien')) and j.get('chieu') in ('vao', 'ra'):
                gd.setdefault(j['id'], j)
    for j in _doc_dong(os.path.join(thu, SO_GT)):
        if j.get('id') in gd and hop_le(gd[j['id']], j.get('loai'), j.get('ghi_chu')) is None:
            gt[j['id']] = j
    return gd, gt


def them(thu, gd, ds, now):
    """Ghi những biến động chưa có vào kho (mỗi tháng một file, chỉ thêm dòng). `gd` được bổ sung tại chỗ. Trả về các biến động vừa ghi."""
    moi, theo = [], {}
    for g in ds:
        if g['id'] in gd or g['id'] in theo:
            continue
        g = dict(g, nhan=int(now))
        theo[g['id']] = g
        moi.append(g)
    for thang in sorted({g['luc'][:7] for g in moi}):
        _them_dong(os.path.join(thu, 'bien-dong-%s.jsonl' % thang), [g for g in moi if g['luc'][:7] == thang])
    gd.update(theo)
    return moi


def hop_le(g, loai, ghi_chu):
    """Một lời giải trình có nhận được không. Trả về None khi được, hoặc câu nói lý do."""
    if loai not in (LOAI_VAO if g['chieu'] == 'vao' else LOAI_RA):
        return 'Loại khoản không hợp với chiều tiền.'
    c = ghi_chu if isinstance(ghi_chu, str) else ''
    if len(c) > 300:
        return 'Ghi chú dài quá 300 ký tự.'
    if loai in CAN_GHI_CHU and len(c.strip()) < 3:
        return 'Loại này cần ghi chú.'
    return None


def ghi_giai_trinh(thu, gd, gt, ds, now):
    """Chép vào sổ giải trình của công ty những lời giải trình mới hoặc vừa đổi. `ds`: [{'id','loai','ghi_chu','nguoi','ban','luc'}]. Trả về số dòng vừa ghi."""
    moi = []
    for x in ds:
        g = gd.get(x.get('id'))
        if not g or hop_le(g, x.get('loai'), x.get('ghi_chu')) is not None:
            continue
        d = {'id': g['id'], 'loai': x['loai'], 'ghi_chu': _chu(x.get('ghi_chu'), 300), 'nguoi': _chu(x.get('nguoi'), 60), 'ban': _chu(x.get('ban'), 40)}
        cu = gt.get(g['id']) or {}
        if all(cu.get(k) == d[k] for k in ('loai', 'ghi_chu', 'nguoi', 'ban')):
            continue
        try:
            luc = float(x.get('luc') or 0)
        except (TypeError, ValueError):
            luc = 0.0
        d.update(luc=int(luc) if 0 < luc <= now + 600 else int(now), nhan=int(now))
        gt[g['id']] = d
        moi.append(d)
    if moi:
        _them_dong(os.path.join(thu, SO_GT), moi)
    return len(moi)


# ---------- đưa xuống bàn kế toán, nhận lời giải trình về ----------
def khong_dau(s):
    s = unicodedata.normalize('NFD', str(s or '').lower().replace('đ', 'd'))
    return ' '.join(re.sub(r'[^a-z0-9]+', ' ', ''.join(c for c in s if unicodedata.category(c) != 'Mn')).split())


def goi_y(g):
    """Máy đoán loại khoản từ nội dung chuyển khoản, để kế toán chỉ phải bấm ghi khi máy đoán đúng. Đoán không ra thì để trống."""
    s = ' %s ' % khong_dau(g.get('nd'))
    if g['chieu'] == 'vao':
        return 'Nộp tiền mặt' if re.search(r' nop (tien|tm) ', s) else 'Thu'
    if re.search(r' (tam )?ung( truoc)? luong | ung luong | tam ung ', s):
        return 'Ứng lương'
    if ' luong ' in s:
        return 'Chi lương'
    if re.search(r' rut (tien|tm) | atm ', s):
        return 'Rút tiền mặt'
    return ''


def phat(hop, g):
    """Đặt một biến động vào hộp thư của một bàn kế toán: _hop-thu\\ngan-hang\\<năm-tháng>\\<mã>.json. Chỉ tạo file mới, không bao giờ ghi đè.
    Bàn chỉ nhận thứ cần để giải trình: không có số dư, số tài khoản chỉ còn bốn số cuối. Trả về True khi vừa tạo."""
    p = os.path.join(hop, HOP, g['luc'][:7], g['id'] + '.json')
    if os.path.exists(p):
        return False
    os.makedirs(os.path.dirname(p), exist_ok=True)
    d = {'v': 1, 'id': g['id'], 'luc': g['luc'], 'chieu': g['chieu'], 'tien': g['tien'], 'nd': g.get('nd', ''), 'ma': g.get('ma', ''),
         'nh': g.get('nh', ''), 'tk': (g.get('tk') or '')[-4:], 'goi_y': goi_y(g)}
    try:
        with open(p, 'x', encoding='utf-8', newline='\n') as f:
            json.dump(d, f, ensure_ascii=False)
    except FileExistsError:
        return False
    return True


def doc_giai_trinh(hop, ban, da_doc=None):
    """Những lời giải trình Bàn Việc của một bàn đã ghi: [{'id','loai','ghi_chu','nguoi','ban','luc'}].
    `da_doc` là sổ {đường dẫn: (số byte, giờ sửa)} để lượt sau chỉ đọc file mới hoặc vừa đổi; được sửa tại chỗ."""
    ra, goc = [], os.path.join(hop, TRA)
    try:
        thang = [t for t in os.listdir(goc) if re.fullmatch(r'\d{4}-\d\d', t)]
    except OSError:
        return ra
    for t in thang:
        try:
            tep = list(os.scandir(os.path.join(goc, t)))
        except OSError:
            continue
        for e in tep:
            if not e.name.endswith('.json') or not _ID.match(e.name[:-5]):
                continue
            try:
                st = e.stat()
                if e.is_symlink() or not 0 < st.st_size <= TEP_TOI_DA:
                    continue
                dau = (st.st_size, int(st.st_mtime * 1000))
                if da_doc is not None and da_doc.get(e.path) == dau:
                    continue
                with open(e.path, encoding='utf-8-sig') as f:
                    j = json.load(f)
            except (OSError, ValueError):
                continue                        # file đang đồng bộ dở: lượt sau đọc lại
            if da_doc is not None:
                da_doc[e.path] = dau
            if isinstance(j, dict) and j.get('id') == e.name[:-5] and isinstance(j.get('loai'), str):
                ra.append({'id': j['id'], 'loai': j['loai'], 'ghi_chu': j.get('ghi_chu') if isinstance(j.get('ghi_chu'), str) else '',
                           'nguoi': j.get('nguoi') if isinstance(j.get('nguoi'), str) else '', 'ban': ban, 'luc': j.get('luc')})
    return sorted(ra, key=lambda x: (x['luc'] if isinstance(x['luc'], (int, float)) and not isinstance(x['luc'], bool) else 0, x['id']))   # ghi vào sổ theo thứ tự người dùng đã giải trình


# ---------- máy tự canh ----------
def tu_hoi(tu, gd):
    """Lượt này hỏi từ lúc nào: lùi ba ngày so với khoản mới nhất đã ghi, nhưng không sớm hơn ngày bắt đầu ghi."""
    moi = max((g['luc'] for g in gd.values()), default='')
    lui = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(giay(moi) - LUI)) if moi else ''
    return max(tu, lui)


def lech_du(ds):
    """Những chỗ số dư không nối liền: [{'tk', 'luc', 'lech'}]. `lech` dương là tài khoản có nhiều tiền hơn các khoản đã ghi cho thấy.

    Số dư sau một khoản phải bằng số dư trước cộng trừ đúng khoản đó. Các khoản cùng một giây được coi là một nhóm, vì ngân hàng không nói
    khoản nào trước. Khoản không kèm số dư thì làm đứt chuỗi ở đó mà không báo gì: không có số để so."""
    ra, theo = [], {}
    for g in ds:
        theo.setdefault(g.get('tk') or '', []).append(g)
    for tk, nhom_tk in theo.items():
        nhom, truoc = [], None
        for g in sorted(nhom_tk, key=lambda g: g['luc']):
            if nhom and nhom[-1][0]['luc'] == g['luc']:
                nhom[-1].append(g)
            else:
                nhom.append([g])
        for n in nhom:
            if any(not g.get('du') for g in n):
                truoc = None
                continue
            tong, co = sum(g['tien'] if g['chieu'] == 'vao' else -g['tien'] for g in n), [g['du'] for g in n]
            if truoc is not None and truoc + tong not in co:
                ra.append({'tk': tk, 'luc': n[0]['luc'], 'lech': co[-1] - (truoc + tong)})
                truoc = co[-1]
            elif truoc is not None:
                truoc = truoc + tong
            else:                                 # nhóm đầu chuỗi: số dư cuối nhóm là số không phải số dư "trước" của khoản nào khác trong nhóm
                dau = {g['du'] - (g['tien'] if g['chieu'] == 'vao' else -g['tien']) for g in n}
                cuoi = [d for d in co if d not in dau]
                truoc = cuoi[-1] if cuoi else co[-1]
    return sorted(ra, key=lambda x: x['luc'])


def tom(gd, gt, now):
    """Số đếm cho thẻ phòng ban. Chỉ có số đếm: thẻ đi cả về máy nhân viên."""
    thang, hom_qua = time.strftime('%Y-%m', time.localtime(now)), time.strftime('%Y-%m-%d', time.localtime(now - 86400))
    cho = [g for g in gd.values() if g['id'] not in gt]
    return {'tong': len(gd), 'thang': sum(1 for g in gd.values() if g['luc'][:7] == thang), 'hom_qua': sum(1 for g in gd.values() if g['luc'][:10] == hom_qua),
            'cho': len(cho), 'qua_han': sum(1 for g in cho if max(giay(g['luc']), g.get('nhan') or 0) + HAN < now),
            'rieng': sum(1 for g in gd.values() if (gt.get(g['id']) or {}).get('loai') == RIENG and giay(g['luc']) > now - GAN),
            'lech': sum(1 for x in lech_du(gd.values()) if giay(x['luc']) > now - GAN),
            'moi': int(max((g.get('nhan') or 0 for g in gd.values()), default=0))}


# ---------- trang cho người điều hành, chỉ nằm trên máy chủ ----------
def tien(x):
    return format(int(x), ',').replace(',', '.')


def _x(s):
    return html.escape(str(s if s is not None else ''), quote=True)


_KIEU = ('<style>body{font:15px/1.5 "Segoe UI",system-ui,sans-serif;margin:0;background:#f4f6f9;color:#14202e}main{max-width:1180px;margin:0 auto;padding:28px 24px 60px}'
         'h1{font-size:26px;margin:0 0 4px}h2{font-size:19px;margin:34px 0 10px}p{margin:0 0 10px}.mo{color:#5b6b80;font-size:13.5px}'
         '.so{display:flex;flex-wrap:wrap;gap:12px;margin:14px 0}.so div{background:#fff;border:1px solid #dde3ec;border-radius:12px;padding:10px 16px;min-width:150px}'
         '.so span{display:block;color:#5b6b80;font-size:12.5px}.so b{font-size:19px;font-variant-numeric:tabular-nums}'
         'table{border-collapse:collapse;width:100%;background:#fff;border:1px solid #dde3ec;border-radius:12px;overflow:hidden;font-size:14px}'
         'th,td{text-align:left;padding:8px 12px;border-bottom:1px solid #e8edf3;vertical-align:top}th{background:#eef1f6;font-size:12.5px;color:#46566b}'
         'td.t,th.t{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}td.g{white-space:nowrap}td.nd{overflow-wrap:anywhere;max-width:340px}'
         '.vao{color:#11703f;font-weight:600}.ra{font-weight:600}tr.cho td{background:#fff7dd}tr.rieng td{background:#fdecea}tr.han td{background:#ffe4b8}'
         '.nhan{display:inline-block;border-radius:999px;padding:1px 9px;font-size:12.5px;background:#e5edff;color:#1c3f9c}.nhan.cho{background:#f6d77a;color:#3d2f00}'
         '.nhan.rieng{background:#f3b5ae;color:#5a120c}.bao{background:#fdecea;border:1px solid #f0b8b1;border-radius:12px;padding:12px 16px;margin:12px 0}'
         '.bao ul{margin:6px 0 0;padding-left:20px}.khong{color:#5b6b80}</style>')


def trang(gd, gt, now, ten_cong_ty=''):
    """Trang biến động và lời giải trình của tháng này và tháng trước, kèm mọi khoản cũ hơn chưa giải trình. Mọi chữ đều được mã hoá, không có mã chạy."""
    nay = time.localtime(now)
    thang = time.strftime('%Y-%m', nay)
    truoc = '%04d-%02d' % ((nay.tm_year, nay.tm_mon - 1) if nay.tm_mon > 1 else (nay.tm_year - 1, 12))
    ds = sorted(gd.values(), key=lambda g: g['luc'], reverse=True)
    lech = lech_du(ds)

    def bang(hang):
        if not hang:
            return '<p class="khong">Không có khoản nào.</p>'
        dong = []
        for g in hang:
            t = gt.get(g['id'])
            han = not t and max(giay(g['luc']), g.get('nhan') or 0) + HAN < now
            lop = 'rieng' if t and t['loai'] == RIENG else 'han' if han else '' if t else 'cho'
            loai = ('<span class="nhan%s">%s</span>' % (' rieng' if t['loai'] == RIENG else '', _x(t['loai']))) if t else '<span class="nhan cho">%s</span>' % ('Quá hạn giải trình' if han else 'Chờ giải trình')
            ai = ('%s, %s' % (_x(t.get('nguoi') or t.get('ban') or ''), time.strftime('%H:%M %d/%m', time.localtime(t.get('luc') or 0)))) if t else ''
            dong.append('<tr class="%s"><td class="g">%s</td><td class="t %s">%s%s</td><td class="t">%s</td><td class="nd">%s%s</td><td>%s</td><td class="nd">%s</td><td class="g">%s</td></tr>' % (
                lop, _x(g['luc'][8:10] + '/' + g['luc'][5:7] + ' ' + g['luc'][11:16]), g['chieu'], '+' if g['chieu'] == 'vao' else '−', tien(g['tien']),
                tien(g['du']) if g.get('du') else '', _x(g.get('nd') or ''), (' <span class="mo">(%s)</span>' % _x(g['ma'])) if g.get('ma') else '', loai, _x((t or {}).get('ghi_chu', '')), ai))
        return ('<table><tr><th>Lúc</th><th class="t">Số tiền</th><th class="t">Số dư sau đó</th><th>Nội dung chuyển khoản</th><th>Loại</th><th>Ghi chú của kế toán</th><th>Người giải trình</th></tr>'
                + ''.join(dong) + '</table>')

    def mot_thang(t):
        hang = [g for g in ds if g['luc'][:7] == t]
        vao, ra = sum(g['tien'] for g in hang if g['chieu'] == 'vao'), sum(g['tien'] for g in hang if g['chieu'] == 'ra')
        loai = {}
        for g in hang:
            k = (gt.get(g['id']) or {}).get('loai') or 'Chưa giải trình'
            loai.setdefault(k, [0, 0, 0])
            loai[k][0] += 1
            loai[k][1 if g['chieu'] == 'vao' else 2] += g['tien']
        thu_tu = [k for k in LOAI_VAO + LOAI_RA + ('Chưa giải trình',) if k in loai]
        thu_tu = sorted(set(thu_tu), key=thu_tu.index)
        nhom = ('<table style="max-width:640px"><tr><th>Loại</th><th class="t">Số khoản</th><th class="t">Tiền vào</th><th class="t">Tiền ra</th></tr>' + ''.join(
            '<tr><td>%s</td><td class="t">%d</td><td class="t">%s</td><td class="t">%s</td></tr>' % (_x(k), loai[k][0], tien(loai[k][1]) if loai[k][1] else '', tien(loai[k][2]) if loai[k][2] else '')
            for k in thu_tu) + '</table>') if hang else ''
        return ('<h2>Tháng %s/%s</h2><div class="so"><div><span>Số khoản</span><b>%d</b></div><div><span>Tổng tiền vào</span><b>%s</b></div><div><span>Tổng tiền ra</span><b>%s</b></div>'
                '<div><span>Vào trừ ra</span><b>%s</b></div></div>%s<p></p>%s') % (t[5:], t[:4], len(hang), tien(vao), tien(ra), ('−' if vao < ra else '') + tien(abs(vao - ra)), nhom, bang(hang))

    cu = [g for g in ds if g['luc'][:7] not in (thang, truoc) and g['id'] not in gt]
    bao = ''
    if lech:
        bao = ('<div class="bao"><b>Số dư không nối liền ở %d chỗ.</b> Số dư sau một khoản phải bằng số dư trước đó cộng trừ đúng khoản ấy. Chỗ hở nghĩa là có khoản tiền máy chưa ghi được, '
               'hoặc ngân hàng báo số dư chậm. So với sao kê của ngân hàng quanh những lúc này:<ul>%s</ul></div>') % (len(lech), ''.join(
                   '<li>Trước %s ngày %s/%s%s: tài khoản %s %s đồng so với các khoản đã ghi.</li>' % (
                       _x(x['luc'][11:16]), _x(x['luc'][8:10]), _x(x['luc'][5:7]), (', tài khoản đuôi ' + _x(x['tk'][-4:])) if x['tk'] else '',
                       'nhiều hơn' if x['lech'] > 0 else 'ít hơn', tien(abs(x['lech']))) for x in lech[-20:]))
    return ('<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Biến động ngân hàng</title>%s</head><body><main>'
            '<h1>Biến động ngân hàng%s</h1><p class="mo">Máy chủ tự ghi từ ngân hàng lúc %s. Kho này chỉ thêm, không sửa, không xoá. Trang này chỉ nằm trên máy chủ. '
            'Dòng vàng: chưa giải trình. Dòng cam: quá hai ngày chưa giải trình. Dòng đỏ nhạt: được ghi là việc riêng.</p>%s%s%s%s</main></body></html>') % (
        _KIEU, (' của ' + _x(ten_cong_ty)) if ten_cong_ty else '', time.strftime('%H:%M ngày %d/%m/%Y', nay), bao, mot_thang(thang),
        mot_thang(truoc) if any(g['luc'][:7] == truoc for g in ds) else '',
        ('<h2>Cũ hơn, chưa giải trình</h2>' + bang(cu)) if cu else '')
