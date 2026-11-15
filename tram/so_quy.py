# -*- coding: utf-8 -*-
"""Sổ thu chi của công ty, bản đơn giản, chạy ngay trong Bàn Việc của bàn có quyền kế toán.

Sổ là cuốn sổ ghi tiền: mỗi lần tiền vào hoặc ra thì ghi một dòng gồm số tiền, người liên quan, nội dung, chứng từ.
Sổ không chuyển tiền, không làm thuế, không xuất hoá đơn. Cần các thứ đó thì xuất Excel đưa sang phần mềm khác.

Bốn khái niệm, đủ cho việc hằng ngày:
- Khoản thu, khoản chi: tiền vào, tiền ra, ở một trong hai quỹ (tiền mặt, ngân hàng).
- Công nợ: khoản đã ghi nhưng tiền chưa trả. Khoản thu chưa trả là người ta còn nợ công ty; khoản chi chưa trả là công ty còn nợ người ta.
  Tới lúc trả thì bấm "đã trả": tiền mới vào hay ra khỏi quỹ, tính vào ngày trả.
- Số dư đầu kỳ: tiền đang có trong quỹ lúc bắt đầu dùng sổ.
- Báo sai: dòng đã ghi không sửa, không xoá. Ghi nhầm thì báo sai kèm lý do; dòng đó bị gạch, không còn tính vào quỹ, và vẫn nằm trong sổ.

Sổ nằm trong thư mục làm việc: _so-quy\\so-thu-chi.jsonl, mỗi dòng một bản ghi, chỉ ghi thêm vào cuối. Syncthing đưa về máy chủ.
Mỗi lần sổ đổi, Bàn Việc ghi lại _so-quy\\tom-tat.json (vài con số tổng); máy chủ chỉ đọc file đó để báo cho người điều hành.
"""
import calendar
import csv
import datetime
import io
import json
import os
import secrets
import threading
import time

THU_MUC = '_so-quy'            # thư mục hệ thống trong thư mục làm việc, như _hop-thu: trợ lý không ghi vào được, máy chủ không coi là hồ sơ
TEP = 'so-thu-chi.jsonl'
TOM = 'tom-tat.json'
QUY = {'tien-mat': 'Tiền mặt', 'ngan-hang': 'Ngân hàng'}
TIEN_TOI_DA = 10 ** 12
_KHOA = threading.Lock()


def _p(thu_muc, ten=TEP):
    return os.path.join(thu_muc, THU_MUC, ten)


def _ngay(s):
    """Ngày dạng YYYY-MM-DD hợp lệ, hoặc None."""
    try:
        d = datetime.date.fromisoformat(str(s)[:10])
    except ValueError:
        return None
    return d.isoformat() if 2000 <= d.year <= 2100 else None


def _chu(s, n):
    return ' '.join(str(s or '').split())[:n]


def doc(thu_muc):
    """Mọi bản ghi trong sổ, theo thứ tự ghi. Dòng hỏng thì bỏ qua."""
    ra = []
    try:
        with open(_p(thu_muc), encoding='utf-8') as f:
            for ln in f:
                try:
                    d = json.loads(ln)
                except ValueError:
                    continue
                if isinstance(d, dict) and d.get('k'):
                    ra.append(d)
    except OSError:
        pass
    return ra


def dung(ban_ghi):
    """Từ các bản ghi dựng ra tình trạng sổ: (các khoản theo mã, số dư đầu kỳ từng quỹ)."""
    khoan, dau = {}, {q: 0 for q in QUY}
    for d in ban_ghi:
        k = d.get('k')
        if k == 'ghi' and d.get('id') and d.get('id') not in khoan and d.get('loai') in ('thu', 'chi') and d.get('quy') in QUY \
                and isinstance(d.get('tien'), int) and 0 < d['tien'] <= TIEN_TOI_DA and _ngay(d.get('ngay')):
            khoan[d['id']] = {'id': d['id'], 'loai': d['loai'], 'ngay': _ngay(d['ngay']), 'tien': d['tien'], 'quy': d['quy'], 'doi_tac': _chu(d.get('doi_tac'), 120),
                              'noi_dung': _chu(d.get('noi_dung'), 300), 'chung_tu': _chu(d.get('chung_tu'), 120), 'da_tra': bool(d.get('da_tra')),
                              'luc': float(d.get('luc') or 0), 'tra_ngay': None, 'tra_luc': 0.0, 'huy': None}
        elif k == 'tra' and d.get('id') in khoan:
            x = khoan[d['id']]
            if not x['da_tra'] and not x['tra_ngay'] and not x['huy'] and _ngay(d.get('ngay')):
                x['tra_ngay'], x['tra_luc'] = _ngay(d['ngay']), float(d.get('luc') or 0)
        elif k == 'huy' and d.get('id') in khoan and not khoan[d['id']]['huy']:
            khoan[d['id']]['huy'] = {'ly_do': _chu(d.get('ly_do'), 200), 'luc': float(d.get('luc') or 0)}
        elif k == 'dau-ky' and d.get('quy') in QUY and isinstance(d.get('tien'), int) and abs(d['tien']) <= TIEN_TOI_DA:
            dau[d['quy']] = d['tien']
    return khoan, dau


def _su_kien(khoan):
    """Các sự kiện của sổ xếp theo ngày: (ngày, lúc ghi, kiểu, khoản). Kiểu 'tien': tiền đi ngay; 'no': ghi nợ, tiền chưa đi; 'tra': trả một khoản nợ."""
    ra = []
    for x in khoan.values():
        if x['da_tra']:
            ra.append((x['ngay'], x['luc'], 'tien', x))
        else:
            ra.append((x['ngay'], x['luc'], 'no', x))
            if x['tra_ngay']:
                ra.append((x['tra_ngay'], x['tra_luc'], 'tra', x))
    ra.sort(key=lambda e: (e[0], e[1]))
    return ra


def _dau(x):
    return x['tien'] if x['loai'] == 'thu' else -x['tien']


def xem(thu_muc, thang=None, hom_nay=None):
    """Sổ của một tháng (YYYY-MM) cho trang: số dư từng quỹ, các dòng kèm số dư luỹ kế, công nợ, và tên người liên quan đã dùng."""
    hom_nay = hom_nay or datetime.date.today()
    try:
        nam, th = (int(v) for v in str(thang or '').split('-'))
        datetime.date(nam, th, 1)
    except (ValueError, TypeError):
        nam, th = hom_nay.year, hom_nay.month
    thang = '%04d-%02d' % (nam, th)
    tu, den = thang + '-01', '%s-%02d' % (thang, calendar.monthrange(nam, th)[1])
    khoan, dau = dung(doc(thu_muc))
    du, dau_thang, thu, chi, dong = dict(dau), None, 0, 0, []
    for ngay, _luc, kieu, x in _su_kien(khoan):
        if ngay >= tu and dau_thang is None:
            dau_thang = dict(du)                      # số dư ngay trước sự kiện đầu tiên của tháng này (hoặc của các tháng sau)
        di = kieu != 'no' and not x['huy']            # sự kiện này có làm tiền vào hay ra khỏi quỹ không
        if di:
            du[x['quy']] += _dau(x)
        if tu <= ngay <= den:
            if di:
                thu, chi = thu + (x['tien'] if x['loai'] == 'thu' else 0), chi + (x['tien'] if x['loai'] == 'chi' else 0)
            dong.append({'id': x['id'], 'kieu': kieu, 'ngay': ngay, 'loai': x['loai'], 'tien': x['tien'], 'quy': x['quy'], 'doi_tac': x['doi_tac'], 'noi_dung': x['noi_dung'],
                         'chung_tu': x['chung_tu'], 'huy': x['huy']['ly_do'] if x['huy'] else None, 'da_tra': bool(x['da_tra'] or x['tra_ngay']),
                         'so_du': du[x['quy']] if di else None})
    if dau_thang is None:
        dau_thang = dict(du)
    cuoi_thang = dict(dau_thang)
    for d in dong:
        if d['so_du'] is not None:
            cuoi_thang[d['quy']] = d['so_du']
    no = [x for x in khoan.values() if not x['da_tra'] and not x['tra_ngay'] and not x['huy']]
    no.sort(key=lambda x: (x['ngay'], x['luc']))
    ten = []
    for x in sorted(khoan.values(), key=lambda x: -x['luc']):
        if x['doi_tac'] and x['doi_tac'] not in ten:
            ten.append(x['doi_tac'])
    return {'thang': thang, 'nay': '%04d-%02d' % (hom_nay.year, hom_nay.month), 'quy': {q: {'ten': QUY[q], 'dau': dau_thang[q], 'cuoi': cuoi_thang[q], 'hien': du[q]} for q in QUY},
            'thu': thu, 'chi': chi, 'dong': dong[::-1], 'so_khoan': len(khoan), 'co_dau_ky': any(dau.values()),
            'phai_thu': sum(x['tien'] for x in no if x['loai'] == 'thu'), 'phai_tra': sum(x['tien'] for x in no if x['loai'] == 'chi'),
            'no': [{k: x[k] for k in ('id', 'ngay', 'loai', 'tien', 'quy', 'doi_tac', 'noi_dung', 'chung_tu')} for x in no][:200], 'doi_tac': ten[:60]}


def _them(thu_muc, d):
    """Ghi thêm một bản ghi vào cuối sổ, rồi ghi lại bản tóm tắt cho máy chủ."""
    p = _p(thu_muc)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'a', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(d, ensure_ascii=False) + '\n')
        f.flush()
        os.fsync(f.fileno())
    tom_tat(thu_muc)


def _tien(v):
    """Số tiền nguyên dương, hoặc None. Nhận số, hoặc chuỗi có dấu chấm, phẩy, khoảng trắng ngăn hàng nghìn."""
    if isinstance(v, bool):
        return None
    if isinstance(v, str):
        v = ''.join(c for c in v if c.isdigit()) if all(c.isdigit() or c in '., đ₫' for c in v.strip()) else ''
        v = int(v) if v else None
    return v if isinstance(v, int) and 0 < v <= TIEN_TOI_DA else None


def ghi(thu_muc, d, now=None):
    """Ghi một khoản thu hoặc chi. Trả về (khoản, '') hoặc (None, lời báo)."""
    now = time.time() if now is None else now
    tien, ngay = _tien(d.get('tien')), _ngay(d.get('ngay'))
    doi_tac, noi_dung = _chu(d.get('doi_tac'), 120), _chu(d.get('noi_dung'), 300)
    if d.get('loai') not in ('thu', 'chi'):
        return None, 'Chọn khoản thu hay khoản chi.'
    if tien is None:
        return None, 'Số tiền phải là số nguyên lớn hơn 0.'
    if not ngay:
        return None, 'Ngày không hợp lệ.'
    if d.get('quy') not in QUY:
        return None, 'Chọn tiền mặt hay ngân hàng.'
    if len(noi_dung) < 2:
        return None, 'Viết nội dung: tiền này để làm gì.'
    if not d.get('da_tra') and not doi_tac:
        return None, 'Khoản chưa trả thì phải ghi người liên quan, để biết ai nợ ai.'
    moi = {'k': 'ghi', 'id': 'tc-%s-%s' % (time.strftime('%Y%m%d-%H%M%S', time.localtime(now)), secrets.token_hex(2)), 'loai': d['loai'], 'ngay': ngay, 'tien': tien,
           'quy': d['quy'], 'doi_tac': doi_tac, 'noi_dung': noi_dung, 'chung_tu': _chu(d.get('chung_tu'), 120), 'da_tra': bool(d.get('da_tra')), 'luc': now}
    with _KHOA:
        _them(thu_muc, moi)
    return moi, ''


def tra(thu_muc, id_, ngay, now=None):
    """Một khoản nợ đã được trả: từ ngày này tiền mới tính vào quỹ. Trả về lời báo lỗi, hoặc chuỗi rỗng."""
    now = time.time() if now is None else now
    ngay = _ngay(ngay)
    with _KHOA:
        x = dung(doc(thu_muc))[0].get(str(id_))
        if not x or x['huy'] or x['da_tra'] or x['tra_ngay']:
            return 'Khoản này không còn là công nợ.'
        if not ngay or ngay < x['ngay']:
            return 'Ngày trả không hợp lệ, hoặc trước ngày ghi khoản này.'
        _them(thu_muc, {'k': 'tra', 'id': x['id'], 'ngay': ngay, 'luc': now})
    return ''


def huy(thu_muc, id_, ly_do, now=None):
    """Báo sai một dòng: dòng bị gạch, không còn tính vào quỹ hay công nợ, và vẫn nằm trong sổ."""
    now = time.time() if now is None else now
    ly_do = _chu(ly_do, 200)
    if len(ly_do) < 4:
        return 'Viết lý do báo sai, ít nhất 4 ký tự.'
    with _KHOA:
        x = dung(doc(thu_muc))[0].get(str(id_))
        if not x or x['huy']:
            return 'Dòng này không còn, hoặc đã báo sai rồi.'
        _them(thu_muc, {'k': 'huy', 'id': x['id'], 'ly_do': ly_do, 'luc': now})
    return ''


def dau_ky(thu_muc, quy, tien, now=None):
    """Khai tiền đang có trong một quỹ lúc bắt đầu dùng sổ. Khai lại thì số mới thay số cũ; số cũ vẫn nằm trong sổ."""
    now = time.time() if now is None else now
    if quy not in QUY:
        return 'Chọn tiền mặt hay ngân hàng.'
    if isinstance(tien, str):
        tien = ''.join(c for c in tien if c.isdigit())
        tien = int(tien) if tien else None
    if not isinstance(tien, int) or isinstance(tien, bool) or not 0 <= tien <= TIEN_TOI_DA:
        return 'Số dư đầu kỳ phải là số nguyên từ 0 trở lên.'
    with _KHOA:
        _them(thu_muc, {'k': 'dau-ky', 'quy': quy, 'tien': tien, 'luc': now})
    return ''


def tom_tat(thu_muc, hom_nay=None):
    """Ghi lại vài con số tổng cho máy chủ đọc. Không có tên người hay nội dung khoản nào."""
    s = xem(thu_muc, None, hom_nay)
    d = {'v': 1, 'cap_nhat': time.time(), 'thang': s['thang'], 'quy': {q: s['quy'][q]['hien'] for q in QUY}, 'thu': s['thu'], 'chi': s['chi'],
         'phai_thu': s['phai_thu'], 'phai_tra': s['phai_tra'], 'so_khoan': s['so_khoan'], 'so_no': len(s['no'])}
    p = _p(thu_muc, TOM)
    try:
        with open(p + '.tmp', 'w', encoding='utf-8', newline='\n') as f:
            json.dump(d, f, ensure_ascii=False)
        os.replace(p + '.tmp', p)
    except OSError:
        pass
    return d


def bang_csv(thu_muc, thang):
    """Sổ một tháng thành bảng CSV, dòng cũ trước, để dựng file Excel. Trả về (tháng, chữ CSV)."""
    s = xem(thu_muc, thang)
    o = io.StringIO()
    w = csv.writer(o, lineterminator='\n')
    w.writerow(['Ngày', 'Việc', 'Thu', 'Chi', 'Quỹ', 'Số dư quỹ', 'Người liên quan', 'Nội dung', 'Chứng từ', 'Ghi chú'])
    for q in QUY:
        w.writerow([s['thang'] + '-01', 'Số dư đầu tháng', '', '', QUY[q], s['quy'][q]['dau'], '', '', '', ''])
    for d in s['dong'][::-1]:
        viec = {'tien': 'Thu' if d['loai'] == 'thu' else 'Chi', 'no': 'Ghi nợ phải thu' if d['loai'] == 'thu' else 'Ghi nợ phải trả',
                'tra': 'Thu nợ' if d['loai'] == 'thu' else 'Trả nợ'}[d['kieu']]
        di = d['kieu'] != 'no' and d['huy'] is None
        w.writerow(['%s/%s/%s' % (d['ngay'][8:], d['ngay'][5:7], d['ngay'][:4]), viec, d['tien'] if di and d['loai'] == 'thu' else '', d['tien'] if di and d['loai'] == 'chi' else '',
                    QUY[d['quy']], d['so_du'] if d['so_du'] is not None else '', d['doi_tac'], d['noi_dung'], d['chung_tu'],
                    ('Đã báo sai: ' + d['huy']) if d['huy'] is not None else ('Chưa trả, %s đ' % format(d['tien'], ',').replace(',', '.') if d['kieu'] == 'no' and not d['da_tra'] else '')])
    for q in QUY:
        w.writerow(['', 'Số dư cuối tháng', '', '', QUY[q], s['quy'][q]['cuoi'], '', '', '', ''])
    return s['thang'], o.getvalue()
