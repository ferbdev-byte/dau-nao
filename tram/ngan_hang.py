# -*- coding: utf-8 -*-
"""Tiền qua ngân hàng chờ giải trình, trên bàn kế toán.

Máy chủ tự ghi mọi khoản tiền vào, ra của tài khoản công ty và đặt mỗi khoản thành một file trong _hop-thu\\ngan-hang\\<năm-tháng>\\ của bàn
kế toán. Bàn Việc bày các khoản đó ra; kế toán chỉ nói mỗi khoản là khoản gì (loại và ghi chú). Lời giải trình được ghi vào
_hop-thu\\giai-trinh\\<năm-tháng>\\<mã>.json; Syncthing đưa về máy chủ, máy chủ chép vào sổ của công ty.

Bàn Việc không sửa, không xoá file máy chủ đặt xuống. Ngày giờ và số tiền là của ngân hàng: ở đây không có chỗ nào đổi được chúng.
Sửa lời giải trình thì ghi đè file lời giải trình của chính bàn này; máy chủ giữ cả lời cũ lẫn lời mới.
Danh sách loại ở đây phải khớp với thienkhu/ngan_hang.py trên máy chủ (hai bên không dùng chung mã; hợp đồng nằm trong docs/GIAO-THUC.md).
"""
import json
import os
import re
import time

HOP_THU, VAO, TRA = '_hop-thu', 'ngan-hang', 'giai-trinh'
LOAI_RA = ('Chi lương', 'Ứng lương', 'Chi hoạt động', 'Rút tiền mặt', 'Việc riêng', 'Khác')
LOAI_VAO = ('Thu', 'Nộp tiền mặt', 'Việc riêng', 'Khác')
CAN_GHI_CHU = ('Chi hoạt động', 'Việc riêng', 'Khác')
TEP_TOI_DA = 4000
GAN = 7 * 86400                       # lời giải trình trong bảy ngày qua còn hiện để sửa
_ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9\-]{5,63}$')
_THANG = re.compile(r'\d{4}-\d\d$')
_LUC = re.compile(r'\d{4}-\d\d-\d\d \d\d:\d\d:\d\d$')
_da_doc = {}                          # file máy chủ đặt xuống không bao giờ đổi: mỗi file chỉ cần đọc một lần


def _doc(p):
    try:
        if os.path.islink(p) or not 0 < os.path.getsize(p) <= TEP_TOI_DA:
            return None
        with open(p, encoding='utf-8-sig') as f:
            j = json.load(f)
    except (OSError, ValueError):
        return None
    return j if isinstance(j, dict) else None


def _chu(v, n):
    return ' '.join(''.join(c if c >= ' ' and c != '\x7f' else ' ' for c in str(v if v is not None else '')).split())[:n]


def _bien_dong(p, ma):
    """Một khoản máy chủ đặt xuống, đã kiểm hình dạng. Hỏng hay đang đồng bộ dở thì None (không nhớ, lượt sau đọc lại)."""
    if p in _da_doc:
        return _da_doc[p]
    j = _doc(p) or {}
    t = j.get('tien')
    if j.get('id') != ma or j.get('chieu') not in ('vao', 'ra') or not _LUC.match(str(j.get('luc') or '')) or isinstance(t, bool) or not isinstance(t, int) or not 0 < t <= 10 ** 13:
        return None
    gy = j.get('goi_y')
    bd = {'id': ma, 'luc': j['luc'], 'chieu': j['chieu'], 'tien': t, 'nd': _chu(j.get('nd'), 300), 'ma': _chu(j.get('ma'), 60), 'nh': _chu(j.get('nh'), 20),
          'tk': _chu(j.get('tk'), 4), 'goi_y': gy if gy in (LOAI_VAO if j['chieu'] == 'vao' else LOAI_RA) else ''}
    if len(_da_doc) > 20000:
        _da_doc.clear()
    _da_doc[p] = bd
    return bd


def hop_le(bd, loai, ghi_chu):
    """Câu nói lý do một lời giải trình chưa nhận được, hoặc None khi được."""
    if loai not in (LOAI_VAO if bd['chieu'] == 'vao' else LOAI_RA):
        return 'Chọn khoản này là gì.'
    if len(ghi_chu) > 300:
        return 'Ghi chú dài quá 300 ký tự.'
    if loai in CAN_GHI_CHU and len(ghi_chu) < 3:
        return 'Loại “%s” cần ghi chú: tiền đi đâu, cho ai, việc gì.' % loai
    return None


def _thang(goc):
    try:
        return sorted(t for t in os.listdir(goc) if _THANG.match(t) and os.path.isdir(os.path.join(goc, t)))
    except OSError:
        return []


def xem(thu_muc, now=None):
    """Cho thẻ Việc của bàn: các khoản chờ giải trình (cũ trước) và các khoản vừa giải trình trong bảy ngày qua (mới trước)."""
    now = time.time() if now is None else now
    goc, tra = os.path.join(thu_muc, HOP_THU, VAO), os.path.join(thu_muc, HOP_THU, TRA)
    cho, xong, co = [], [], False
    for thang in _thang(goc):
        try:
            da = set(os.listdir(os.path.join(tra, thang)))
        except OSError:
            da = set()
        try:
            ten = os.listdir(os.path.join(goc, thang))
        except OSError:
            continue
        for f in ten:
            ma = f[:-5]
            if not f.endswith('.json') or not _ID.match(ma):
                continue
            co = True
            p = os.path.join(goc, thang, f)
            if f not in da:
                bd = _bien_dong(p, ma)
                if bd:
                    cho.append(bd)
                continue
            pg = os.path.join(tra, thang, f)
            try:
                luc = os.path.getmtime(pg)
            except OSError:
                continue
            if luc < now - GAN:
                continue
            bd, gt = _bien_dong(p, ma), _doc(pg) or {}
            if not bd:
                continue
            loai, chu = gt.get('loai'), gt.get('ghi_chu') if isinstance(gt.get('ghi_chu'), str) else ''
            if gt.get('id') == ma and isinstance(loai, str) and hop_le(bd, loai, chu) is None:
                ghi = gt.get('luc')
                xong.append(dict(bd, loai=loai, ghi_chu=chu, luc_gt=luc, ghi_luc=ghi if isinstance(ghi, int) and not isinstance(ghi, bool) else 0))
            else:
                cho.append(bd)                # lời giải trình hỏng thì coi như chưa có, để người dùng ghi lại
    cho.sort(key=lambda x: (x['luc'], x['id']))
    xong.sort(key=lambda x: (-x['luc_gt'], -x['ghi_luc'], x['id']))      # hai lời ghi sát nhau có thể cùng giờ sửa file: xếp tiếp theo giờ ghi trong lời giải trình
    return {'co': co, 'so_cho': len(cho), 'cho': cho[:60], 'xong': xong[:40], 'loai': {'ra': list(LOAI_RA), 'vao': list(LOAI_VAO), 'can': list(CAN_GHI_CHU)}}


def giai_trinh(thu_muc, ma, loai, ghi_chu, nguoi='', now=None):
    """Ghi lời giải trình cho một khoản. Trả về khoản đó kèm lời vừa ghi. Ném ValueError kèm câu nói cho người dùng khi không nhận được."""
    now = time.time() if now is None else now
    ma = str(ma or '')
    if not _ID.match(ma):
        raise ValueError('Không có khoản đó.')
    goc, bd, thang = os.path.join(thu_muc, HOP_THU, VAO), None, ''
    for thang in _thang(goc):
        p = os.path.join(goc, thang, ma + '.json')
        if os.path.isfile(p):
            bd = _bien_dong(p, ma)
            break
    if not bd:
        raise ValueError('Không thấy khoản đó trên máy này. Chờ đồng bộ xong rồi thử lại.')
    chu = _chu(ghi_chu, 2000)
    loi = hop_le(bd, loai, chu)
    if loi:
        raise ValueError(loi)
    d = os.path.join(thu_muc, HOP_THU, TRA, thang)
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, ma + '.json')
    with open(p + '.tmp', 'w', encoding='utf-8', newline='\n') as f:
        json.dump({'v': 1, 'id': ma, 'loai': loai, 'ghi_chu': chu, 'nguoi': _chu(nguoi, 60), 'luc': int(now)}, f, ensure_ascii=False)
    os.replace(p + '.tmp', p)
    return dict(bd, loai=loai, ghi_chu=chu)
