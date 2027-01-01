# -*- coding: utf-8 -*-
"""B265b: màn Trợ lý Zalo của bàn người điều hành (docs/GIAO-THUC.md mục 32). Bàn chỉ đọc.

Công ty ghi `_hop-thu/tro-ly-zalo.json` = {v, luc, duoc, tt, tu, kiem, lam, han_muc, chat_luong} cho bàn được xem; bàn khác không có tệp nên
không có màn. Kênh bàn chở tệp khi cùng mạng, đồng bộ chở khi khác mạng. Tệp đi qua mạng nên bàn lọc lại trước khi đưa lên trang: chỉ khoá đã biết,
số hữu hạn, chữ cắt ngắn, danh sách có trần. Công ty ngừng ghi quá CU giây thì tình trạng là chưa rõ: không nói trợ lý đang nghe khi không ai vừa kiểm."""
import json
import os

import bo_file

TEN = 'tro-ly-zalo.json'
TOI_DA = 600000
CU = 900                     # công ty ghi lại ít nhất mỗi 5 phút; trễ ba lượt thì số liệu không còn mới
LOI_CU = 'Máy công ty chưa gửi tình trạng mới.'
MUC = ('ok', 'bao', 'ngung_het')
KQ = ('tra_dung', 'chua_co', 'nghi_sot', 'sai_roi')
SO = ('cau_hoi', 'tra_dung', 'chua_co', 'nghi_sot', 'sai_roi', 'may_sap', 'phut_tat', 'loi_mo', 'loi_sua')
_NHO = {}                    # thư mục bàn -> ((giờ sửa, cỡ) của tệp, bản đã lọc)


def _so(v, mac=0, duoi=0):
    """Số hữu hạn từ duoi trở lên; không phải thì mac."""
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) and duoi <= v < 10 ** 11 else mac


def _chu(v, dai):
    return v[:dai] if isinstance(v, str) else ''


def _ds(v, ham, tran):
    return [x for x in (ham(y) for y in v[:tran]) if x is not None] if isinstance(v, list) else []


def _muc(v):
    return v if isinstance(v, str) and v in MUC else 'ok'


def _viec(v):
    return {'ten': _chu(v.get('ten'), 40), 'usd': _so(v.get('usd'))} if isinstance(v, dict) else None


def _khoa(v):
    return {'ten': _chu(v.get('ten'), 40), 'lan': int(_so(v.get('lan'))), 'usd': _so(v.get('usd'))} if isinstance(v, dict) else None


def _han_muc(h):
    """Thẻ Hạn mức API: số tiền (có thể âm), mức, giờ; thiếu số thì None hay 0 để trang tự bỏ dòng đó."""
    if not isinstance(h, dict):
        return None
    if h.get('co') is not True:
        return {'co': False}
    kt = h.get('khoa_thu')
    ra = {k: _so(h.get(k), 0, -10 ** 9) for k in ('con_lai', 'so_du_moc', 'bao_duoi', 'ngung_duoi', 'hom_nay')}
    ra.update({k: _so(h.get(k), None) for k in ('du_bao_het_sau_ngay', 'het_han', 'luc')})
    ra.update(co=True, muc=_muc(h.get('muc')), hom_nay_viec=_ds(h.get('hom_nay_viec'), _viec, 12), hom_nay_khoa=_ds(h.get('hom_nay_khoa'), _khoa, 4),
              khoa_thu={'con_lai': _so(kt.get('con_lai'), None, -10 ** 9), 'muc': _muc(kt.get('muc'))} if isinstance(kt, dict) else None)
    return ra


def _dk(v):
    return [x[:80] for x in (v if isinstance(v, list) else [v])[:8] if isinstance(x, str) and x]


def _cau(r):
    if not isinstance(r, dict) or not isinstance(r.get('kq'), str) or r['kq'] not in KQ:
        return None
    return {'luc': _so(r.get('luc')), 'kq': r['kq'], 'dk': _dk(r.get('dk')), 'ma': _chu(r.get('ma'), 120)}


def _sap(r):
    if not isinstance(r, dict):
        return None
    phut = _so(r.get('phut'), None)
    return dict({'luc': _so(r.get('luc'))}, **({} if phut is None else {'phut': phut}))


def _loi(r):
    return {'ma': _chu(r.get('ma'), 40), 'dk': _dk(r.get('dk')), 'mo': _so(r.get('mo')), 'sua': _so(r.get('sua'))} if isinstance(r, dict) else None


def _ky(k):
    """Một kỳ của thẻ Chất lượng. Số đếm công ty không gửi thì không có khoá đó: trang ghi là chưa có, không ghi số 0."""
    if not isinstance(k, dict) or not isinstance(k.get('so'), dict):
        return None
    return {'so': {c: k['so'][c] for c in SO if _so(k['so'].get(c), None) is not None},
            'cau': _ds(k.get('cau'), _cau, 200), 'sap': _ds(k.get('sap'), _sap, 100), 'loi': _ds(k.get('loi'), _loi, 200)}


def _loc(j):
    if not isinstance(j, dict) or j.get('duoc') is not True:
        return None
    tt = j.get('tt')
    r = {'duoc': True, 'luc': _so(j.get('luc')), 'tt': tt if isinstance(tt, str) and tt in ('nghe', 'mat', 'tat') else '', 'tu': _so(j.get('tu')),
         'kiem': _so(j.get('kiem')), 'lam': _chu(j.get('lam'), 200)}
    h, c = _han_muc(j.get('han_muc')), j.get('chat_luong')
    if h:
        r['han_muc'] = h
    if isinstance(c, dict):
        r['chat_luong'] = {'luc': r['luc'], 'ngay': _ky(c.get('ngay')), 'tuan': _ky(c.get('tuan'))}
    return r


def xem(thu_muc, now):
    """Bản công ty ghi gần nhất, đã lọc. None khi bàn này không được xem: chưa có tệp, tệp hỏng hay quá to, hay công ty ghi duoc là sai.
    shortcut: so giờ máy này với giờ công ty ghi; đồng hồ máy này nhanh quá CU giây thì tình trạng luôn là chưa rõ, lúc đó chỉnh lại đồng hồ."""
    p = os.path.join(thu_muc, bo_file.HOP_THU, TEN)
    try:
        st = os.stat(p)
        if st.st_size > TOI_DA:
            return None
        khoa = (st.st_mtime, st.st_size)
        if _NHO.get(thu_muc, (None,))[0] != khoa:
            with open(p, encoding='utf-8') as f:
                _NHO[thu_muc] = (khoa, _loc(json.load(f)))
    except (OSError, ValueError, RecursionError):
        return None
    r = _NHO[thu_muc][1]
    return dict(r, tt='', tu=0, lam=LOI_CU) if r and now - r['luc'] > CU else r
