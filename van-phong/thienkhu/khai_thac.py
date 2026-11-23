# -*- coding: utf-8 -*-
"""Khai thác tài liệu Google Drive cho người điều hành (trang AI tài liệu): danh mục tài liệu, lịch sử phiên bản, đối chiếu hai phiên bản,
bằng chứng cho các tài liệu người điều hành chọn để so sánh.

Dựng trên kho tri thức có sẵn, không làm lại: sổ phiên bản theo File ID, trạng thái theo ngăn, quyền theo từng phiên bản, mục bằng chứng
(thienkhu/tri_thuc.py), và con số có nhãn đổi giữa hai phiên bản (thienkhu/phan_tich.py). Chỉ đọc kho: không gọi Google, không gọi AI, không
ghi gì. Phần hỏi Claude nằm ở may_chu/tro_ly.py và luôn qua bước kiểm của tri_thuc (mã dẫn, con số đúng phiên bản, nguồn do máy ghi).
Người hỏi None là người điều hành; bàn nào thì xét quyền như bằng chứng (tri_thuc.ho_so_doc: quyền xét trước khi đọc chữ)."""
import difflib
import os
import re

from . import chi_muc, phan_tich, phien_ban as pb, tri_thuc as tri

MA_DRIVE = re.compile(r'^[A-Za-z0-9_-]{10,200}$')
TOI_DA_DANH_MUC = 500                 # số tài liệu hiện trong danh mục (tổng số luôn ghi đủ)
TOI_DA_CHON = tri.TOI_DA_HO_SO        # số tài liệu so sánh một lần: như một câu hỏi
TOI_DA_DONG_DOI = 400                 # số dòng của một lần đối chiếu hai phiên bản
SO_SANH = ('So sánh các tài liệu này với nhau: điểm giống và điểm khác (giá, khối lượng, điều khoản, ngày, các bên), thông tin còn thiếu, '
           'và chỗ mâu thuẫn giữa chúng.')


def _ho(k, nguoi):
    """{File ID: (dòng sổ, phiên bản đọc được, trạng thái hiện tại, mọi phiên bản)} của các tài liệu người hỏi được đọc."""
    return {ma: (row, doc, tt, vs) for ma, row, doc, tt, vs in tri.ho_so_doc(k, nguoi)}


def _tt_ban(v):
    """Trạng thái của một phiên bản ở chỗ gần nhất nó nằm (như mục bằng chứng): trong ngăn đã duyệt thì đã duyệt, đã bị rút, hay chỉ là bản sửa sau duyệt."""
    tt = v['o'][-1]['tt']
    if tt == 'da-duyet':
        tt = 'da-rut' if v.get('rut') else 'da-duyet' if v.get('duyet_luc') is not None else 'sua-sau-duyet'
    return tt


def _tim(k, nguoi, fid):
    if not isinstance(fid, str) or not MA_DRIVE.match(fid):
        return None, 'Mã File ID không hợp lệ.'
    h = _ho(k, nguoi).get(fid)
    return (h, '') if h else (None, 'Không có tài liệu này trong sổ phiên bản Drive, hoặc bạn không được đọc tài liệu này.')


def danh_muc(kho, db, nguoi=None):
    """Mọi tài liệu Drive người hỏi được đọc, hoạt động gần nhất trước: tên, nơi, loại, trạng thái hiện tại, phiên bản mới nhất đọc được."""
    k = tri._Kho(kho, db)
    bd = chi_muc.doc(kho)['ban']
    ra = []
    for ma, (row, doc, tt, vs) in _ho(k, nguoi).items():
        v, o = doc[-1], doc[-1]['o'][-1]
        ra.append((phan_tich._hoat_dong(vs), {'fid': ma, 'ten': tri._ten(o, v, row), 'noi': tri._xem(o, row), 'loai': row.get('loai') or '',
                                              'trang_thai': tt, 'chu_tt': tri.TEN_TT_LK.get(tt, tt).split(' (')[0], 'n': v['n'], 'tong': v['tong'],
                                              'luc': tri._ngay(v['luc']), 'mat': tri._ngay(vs[-1].get('mat')) if tt == 'mat' else '',
                                              'mot_phan': (bd.get(chi_muc._khoa_ban(v)) or {}).get('mot_phan') or ''}))
    ra.sort(key=lambda x: -x[0])
    return {'tong': len(ra), 'ds': [x for _l, x in ra[:TOI_DA_DANH_MUC]], 'du_lieu': tri.chu_du_lieu(kho)}


def lich_su(kho, db, fid, nguoi=None):
    """Lịch sử phiên bản của một tài liệu, mới trước: giờ sửa trên Drive, lúc máy chủ nhận, trạng thái, các ngăn đã nằm, lúc vào ngăn đã duyệt,
    bị rút hay bị sửa sau duyệt, SHA-256 (12 ký tự đầu), bản chép trên máy chủ còn nguyên không. {'loi'} khi không có hay không được đọc."""
    k = tri._Kho(kho, db)
    h, loi = _tim(k, nguoi, fid)
    if not h:
        return {'loi': loi}
    row, doc, tt, vs = h
    bd = chi_muc.doc(kho)['ban']
    ban = []
    for v in doc:
        t = _tt_ban(v)
        ban.append({'n': v['n'], 'tong': v['tong'], 'ten': tri._ten(v['o'][-1], v, row), 'luc': tri._ngay(v['luc']), 'thay': tri._ngay(v['thay']),
                    'sha': v['sha'][:12], 'trang_thai': t, 'chu_tt': tri.TEN_TT.get(t, t), 'hien_tai': v['hien_tai'],
                    'lich': [{'luc': tri._ngay(x['tu']), 'chu_tt': tri.TEN_TT.get(x['tt'], x['tt']), 'noi': tri._xem(x, row), 'ten': tri._ten(x, v, row)}
                             for x in v['o']],
                    'duyet_luc': tri._ngay(v.get('duyet_luc')),
                    'rut': ('%s, %s' % (tri._ngay(v['rut'][0]), tri.LY_DO_RUT.get(v['rut'][1], v['rut'][1]))) if v.get('rut') else '',
                    'bi_sua': tri._ngay(v['bi_sua'][0]) if v.get('bi_sua') else '', 'con_ban': pb.ban_dung(kho, v),
                    'mot_phan': (bd.get(chi_muc._khoa_ban(v)) or {}).get('mot_phan') or ''})
    o = vs[-1]['o'][-1]
    return {'fid': fid, 'ten': tri._ten(o, vs[-1], row), 'noi': tri._xem(o, row), 'trang_thai': tt, 'chu_tt': tri.TEN_TT_LK.get(tt, tt),
            'mat': tri._ngay(vs[-1].get('mat')), 'ban': ban[::-1], 'du_lieu': tri.chu_du_lieu(kho)}


def _gon(v, row):
    t = _tt_ban(v)
    return {'n': v['n'], 'tong': v['tong'], 'ten': tri._ten(v['o'][-1], v, row), 'luc': tri._ngay(v['luc']), 'chu_tt': tri.TEN_TT.get(t, t),
            'sha': v['sha'][:12]}


def doi_chieu(kho, db, fid, a, b, nguoi=None):
    """Đối chiếu hai phiên bản của một tài liệu (bản cũ trước): các dòng khác nhau (máy so từng dòng chữ, kèm một dòng chung trước sau), và các con số
    có nhãn đã đổi, thêm, bỏ (phan_tich.khac_so_lieu; % đổi do máy tính). Chỉ đọc bản chép trên máy chủ còn đúng SHA-256 sổ phiên bản."""
    try:
        a, b = int(a), int(b)
    except (TypeError, ValueError):
        return {'loi': 'Chọn hai phiên bản để đối chiếu.'}
    if a == b:
        return {'loi': 'Chọn hai phiên bản khác nhau.'}
    k = tri._Kho(kho, db)
    h, loi = _tim(k, nguoi, fid)
    if not h:
        return {'loi': loi}
    row, doc, _tt, _vs = h
    theo = {v['n']: v for v in doc}
    if a not in theo or b not in theo:
        return {'loi': 'Không có phiên bản đó, hoặc bạn không được đọc phiên bản đó.'}
    cu, moi = (theo[a], theo[b]) if a < b else (theo[b], theo[a])
    for v in (cu, moi):
        if not pb.ban_dung(kho, v):
            return {'loi': 'Bản chép phiên bản %d/%d trên máy chủ hỏng hay mất (lệch SHA-256 sổ phiên bản) nên không đối chiếu được.' % (v['n'], v['tong'])}
    dc, dm = pb.doc_dong(os.path.join(kho, cu['tep'])), pb.doc_dong(os.path.join(kho, moi['tep']))
    dong = []
    for d in difflib.unified_diff(dc, dm, lineterm='', n=1):
        if d.startswith(('---', '+++')):
            continue
        dong.append(['@', ''] if d.startswith('@@') else [d[0] if d[:1] in ('+', '-') else ' ', d[1:]])
    doi, them, bo = phan_tich.khac_so_lieu(dc, dm)
    return {'fid': fid, 'cu': _gon(cu, row), 'moi': _gon(moi, row), 'dong': dong[:TOI_DA_DONG_DOI], 'het': len(dong) > TOI_DA_DONG_DOI,
            'giong_chu': not dong, 'cung_sha': cu['sha'] == moi['sha'],
            'so_lieu': {'doi': [{'nhan': x[0], 'cu': x[3], 'moi': x[4], 'don_vi': x[5], 'pt': x[6]} for x in doi],
                        'them': [{'nhan': x[0], 'so': x[2], 'don_vi': x[3]} for x in them],
                        'bo': [{'nhan': x[0], 'so': x[2], 'don_vi': x[3]} for x in bo]},
            'du_lieu': tri.chu_du_lieu(kho)}


def bang_chung_chon(kho, db, fids, nguoi=None):
    """Bằng chứng cho các tài liệu người điều hành chọn để so sánh: phiên bản mới nhất đọc được của mỗi tài liệu, cộng bản đã duyệt trùng nội dung
    (như bằng chứng của một câu hỏi, tri_thuc.bang_chung_ho). (mục, '') hay (None, lời báo)."""
    if not isinstance(fids, list) or not all(isinstance(x, str) for x in fids):
        return None, 'Chọn tài liệu để so sánh.'
    fids = list(dict.fromkeys(fids))
    if not 1 <= len(fids) <= TOI_DA_CHON:
        return None, 'Chọn từ 1 tới %d tài liệu để so sánh.' % TOI_DA_CHON
    k = tri._Kho(kho, db)
    ho = []
    for ma in fids:
        h, loi = _tim(k, nguoi, ma)
        if not h:
            return None, loi
        ho.append((ma, h[0], ma))
    muc, _da = tri.bang_chung_ho(kho, k, ho, nguoi, len(ho), so_ban=1)
    return muc, ''
