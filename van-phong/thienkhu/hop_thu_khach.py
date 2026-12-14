# -*- coding: utf-8 -*-
"""Hộp thư khách chung (B107): quy tắc thuần, không đụng đĩa, mạng. Phần lắp ở phong/hop_thu_khach.py.

Gom ba nguồn khách tự tìm đến về một danh sách: bình luận trên page (phong/facebook.py, sổ 'bl'), form Nhận báo giá trên website
(phong/khach_y_te.py) và bài đã duyệt trong nhóm Facebook của công ty (phong/nhom_fb.py). Tin nhắn Messenger chưa đọc được (ứng dụng chưa có
quyền pages_messaging). Mỗi khách một trạng thái của hộp thư; thời gian trả lời là từ lúc khách hỏi tới lần đầu rời trạng thái Mới.
Xếp hạng (chủ duyệt 14/12/2026): khách hỏi chưa được trả lời lên đầu, chờ lâu nhất trước (trả lời càng sớm càng dễ chốt, không ai bị bỏ sót);
rồi bình luận Mới không phải câu hỏi; rồi khách đã xử lý, mới trước. Câu trả lời soạn sẵn đi kèm từng khách (nhap); máy không tự gửi."""
import re

TT = {'moi': 'Mới', 'da-tl': 'Đã trả lời', 'bao-gia': 'Đã báo giá', 'chot': 'Đã chốt', 'khong': 'Không chốt'}
NGUON = {'bl': 'Bình luận page', 'web': 'Form báo giá trên web', 'nhom': 'Bài trong nhóm công ty'}
MA = re.compile(r'(bl|web|nhom):[A-Za-z0-9_.\-]{1,80}$')
TU_KY = {'moi': 'moi', 'chua': 'moi', 'da-lh': 'da-tl', 'bao-gia': 'bao-gia', 'ky': 'chot', 'khong': 'khong'}   # trạng thái Khách y tế -> hộp thư
VE_KY = {'da-tl': 'da-lh', 'bao-gia': 'bao-gia', 'chot': 'ky', 'khong': 'khong'}                                 # hộp thư -> Khách y tế
GIU = 2000
GIU_NGAY = 180 * 86400  # khách chủ đã đổi trạng thái vẫn ở hộp thư chừng ấy sau khi nguồn bỏ dòng đó (sổ bình luận chỉ giữ 200 dòng, 14 ngày)
BAN = ('nguon', 'ai', 'chu', 'luc', 'link', 'man', 'hoi')
CHO_LAU = 3600          # khách Mới chờ quá chừng này là chờ lâu
TB_NGAY = 30 * 86400    # thời gian trả lời trung bình tính trên khách hỏi trong 30 ngày


def _mot(s, dai):
    return re.sub(r'\s+', ' ', str(s or '')).strip()[:dai]


def _so(x):
    try:
        return float(x or 0)
    except (TypeError, ValueError):
        return 0.0


def nguon(bl, ky_ds, nhom_ds, link_nhom=''):
    """Khách từ ba nguồn, mỗi khách: mã hộp thư, nguồn, ai, chữ, lúc hỏi, trạng thái theo nguồn và lúc đổi (tt0, luc0), màn hay link để trả lời."""
    ds = []
    for b in bl or []:
        if not isinstance(b, dict) or b.get('tt') == 'bo' or not b.get('id'):
            continue
        gui = b.get('tt') == 'da-gui'
        ds.append({'ma': 'bl:' + str(b['id']), 'nguon': 'bl', 'ai': '', 'chu': _mot(b.get('chu'), 300), 'luc': _so(b.get('luc')),
                   'link': str(b.get('link') or '')[:300], 'man': 'truyen-thong', 'hoi': bool(b.get('khach_hoi')), 'nhap': '' if gui else _mot(b.get('nhap'), 1500),
                   'tt0': 'da-tl' if gui else 'moi', 'luc0': _so(b.get('luc_gui')) if gui else _so(b.get('luc'))})
    for c in ky_ds or []:
        if not isinstance(c, dict) or not str(c.get('ma', '')).startswith('web-'):
            continue
        ds.append({'ma': 'web:' + c['ma'], 'nguon': 'web', 'ai': _mot(c.get('ten'), 120),
                   'chu': ', '.join(_mot(c.get(k), 100) for k in ('loai', 'dich_vu', 'khoi_luong') if c.get(k)), 'luc': _so(c.get('luc')),
                   'link': '', 'man': 'khach-y-te', 'hoi': True, 'nhap': str(c.get('tra_loi') or '')[:1500], 'tt0': TU_KY.get(c.get('tt'), 'moi'), 'luc0': _so(c.get('luc_tt') or c.get('luc'))})
    for p in nhom_ds or []:
        if not isinstance(p, dict) or p.get('tt') != 'da-duyet' or not p.get('ma'):
            continue
        ds.append({'ma': 'nhom:' + str(p['ma']), 'nguon': 'nhom', 'ai': _mot(p.get('tac_gia'), 120), 'chu': _mot(p.get('chu'), 300),
                   'luc': _so(p.get('luc')), 'link': link_nhom, 'man': '', 'hoi': True, 'nhap': '', 'tt0': 'moi', 'luc0': _so(p.get('luc'))})
    return [x for x in ds if MA.match(x['ma'])]


def gop(ds, so):
    """Trạng thái cuối của từng khách: chủ đổi trong hộp thư sau lần nguồn đổi thì lấy của chủ, không thì lấy theo nguồn.
    so: {mã: {'tt', 'luc_tt', 'luc_tl'}}. Lúc trả lời: lần đầu rời Mới (sổ nhớ), không thì lúc nguồn báo đã trả lời hay lúc chủ đổi."""
    ra, thay = [], {x['ma'] for x in ds}
    ds = list(ds) + [dict(r['ban'], ma=k, nhap='', tt0=r['tt'], luc0=_so(r.get('luc_tt'))) for k, r in so.items()
                     if k not in thay and isinstance(r, dict) and isinstance(r.get('ban'), dict) and r.get('tt') in TT]   # nguồn đã bỏ: lấy bản chép
    for x in ds:
        r = so.get(x['ma']) if isinstance(so.get(x['ma']), dict) else {}
        tt = r['tt'] if r.get('tt') in TT and _so(r.get('luc_tt')) >= x['luc0'] else x['tt0']
        if r.get('luc_tl'):
            tl = _so(r['luc_tl'])
        elif tt != 'moi':
            tl = x['luc0'] if x['tt0'] != 'moi' else _so(r.get('luc_tt'))
        else:
            tl = 0
        y = {k: v for k, v in x.items() if k not in ('tt0', 'luc0')}
        y.update(tt=tt, luc_tl=tl, phut_tl=max(0, int(round((tl - x['luc']) / 60))) if tl and x['luc'] else None)
        ra.append(y)
    return sorted(ra, key=hang)


def hang(y):
    """Thứ hạng: khách hỏi còn Mới, chờ lâu nhất trước; rồi bình luận Mới khác; rồi khách đã xử lý, mới trước."""
    if y['tt'] == 'moi':
        return (0, y['luc']) if y['hoi'] else (1, -y['luc'])
    return (2, -y['luc'])


def nho_tra_loi(so, ds):
    """Ghi lúc trả lời đầu tiên vào sổ cho khách đã rời Mới mà sổ chưa nhớ (nguồn sau này đổi tiếp thì thời gian trả lời không đổi). Trả số đã ghi."""
    n = 0
    for y in ds:
        if y['tt'] != 'moi' and y['luc_tl'] and not (so.get(y['ma']) or {}).get('luc_tl'):
            so.setdefault(y['ma'], {})['luc_tl'] = y['luc_tl']
            n += 1
    return n


def doi(so, x, tt, now):
    """Chủ đổi trạng thái một khách (x: một dòng của gop). Lần đầu rời Mới thì nhớ lúc trả lời. Giữ bản chép dòng đó: nguồn bỏ dòng thì hộp thư vẫn còn."""
    r = so.setdefault(x['ma'], {})
    r.update(tt=tt, luc_tt=now, ban={k: x.get(k) for k in BAN})
    if tt != 'moi' and not r.get('luc_tl'):
        r['luc_tl'] = now
    return r


def don(so, ds, now):
    """Sổ giữ khách còn trong nguồn, và khách chủ đã đổi trạng thái trong GIU_NGAY; tối đa GIU dòng."""
    co = {y['ma'] for y in ds}
    giu = [(k, v) for k, v in so.items() if isinstance(v, dict) and (k in co or v.get('ban') and now - _so(v.get('luc_tt')) < GIU_NGAY)]
    return dict(sorted(giu, key=lambda kv: -_so(kv[1].get('luc_tt') or kv[1].get('luc_tl')))[:GIU])


def thong_ke(ds, now):
    """Chỉ số đếm và số phút, cho /api/state: đếm theo trạng thái và nguồn, trả lời trung bình (khách hỏi trong 30 ngày), khách hỏi còn Mới chờ lâu."""
    tl = [y['phut_tl'] for y in ds if y['phut_tl'] is not None and now - y['luc'] <= TB_NGAY]
    cho = [now - y['luc'] for y in ds if y['tt'] == 'moi' and y['hoi'] and y['luc']]      # chỉ khách hỏi: bình luận khen, chào không tính chờ
    return {'dem': {k: sum(1 for y in ds if y['tt'] == k) for k in TT}, 'nguon': {k: sum(1 for y in ds if y['nguon'] == k) for k in NGUON},
            'tong': len(ds), 'tl_tb': int(round(sum(tl) / len(tl))) if tl else None, 'tl_n': len(tl),
            'cho_lau': sum(1 for t in cho if t > CHO_LAU), 'cho_lau_nhat': int(max(cho) // 60) if cho else 0}
