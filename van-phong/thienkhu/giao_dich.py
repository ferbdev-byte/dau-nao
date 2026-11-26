# -*- coding: utf-8 -*-
"""Gửi lên máy chủ và rút lại theo mã giao dịch (bản 59). Quy tắc thuần, không biết gì về máy chủ đang chạy.
Hợp đồng với Bàn Việc: docs/GIAO-THUC.md, mục 16.

Mỗi lần Bàn Việc đưa một file vào Gui-len là một giao dịch: mã riêng, mã băm sha256, cỡ, lúc gửi (giờ máy nhân viên), ghi trong phiếu
_hop-thu\\gui-len\\<mã>.json. Máy chủ thấy file tới đủ cỡ và đúng mã băm thì ghi biên nhận _hop-thu\\bien-nhan\\<mã>.json.

Rút lại đi theo mã giao dịch, và chỉ trong thư mục của chính bàn đó. Chuỗi của một lần rút: giao dịch bàn xin rút, các giao dịch cũ hơn cùng chỗ
chưa bị rút (bản gửi trước rồi sửa), và mã băm từng nội dung của chúng. Máy chủ thu hồi:
- file đang nằm ở chỗ đó trong Gui-len, khi nội dung là của chuỗi (mã băm), hay là bản bàn sửa sau lúc xin rút (giờ sửa, giờ máy bàn);
- bản cũ Syncthing cất trong .stversions của đúng chỗ đó: nội dung của chuỗi, hay cất trong lúc chuỗi giữ chỗ (từ lúc máy chủ ký biên nhận);
- bản trong Luu-tru mà sổ nguồn ghi chép từ đúng chỗ đó và nội dung là của chuỗi. Bản chép trước bản 59 (chưa có sổ nguồn) chỉ thu hồi khi
  chắc chắn chép từ file đó: cùng mã băm, mang tên rõ ràng của file đó, vào sổ sau file đó, và không có file nào khác giống hệt có trước nó.
Mã băm không bao giờ đứng một mình: hai người gửi hai file giống hệt nhau thì mã băm trùng, nhưng chỗ (thư mục của từng bàn) khác nhau,
nên rút của người này không đụng bản của người kia.
Không xoá gì: mọi bản thu hồi chuyển vào khu cách ly nằm ngoài kho (sổ tìm kiếm không quét, đầu não không đọc được), kèm sổ ghi từ đâu tới.
"""
import hashlib
import json
import os
import re

from . import ghi_an_toan as gat

GUI, BIEN_NHAN = 'gui-len', 'bien-nhan'     # ngăn trong hộp thư: phiếu gửi của bàn, biên nhận của máy chủ
GIU_CHO = 30 * 86400                          # giao dịch rút lại còn canh chừng này: file của nó tới muộn hay tới lại là cách ly ngay
_MA = re.compile(r'\d{8}-\d{6}-[0-9a-f]{8}')
_HEX = re.compile(r'[0-9a-f]{64}')


def la_ma(ma):
    return bool(_MA.fullmatch(str(ma or '')))


def sha256_tep(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for khoi in iter(lambda: f.read(1 << 20), b''):
            h.update(khoi)
    return h.hexdigest()


def bam_hai(p):
    """Mã băm sha256 (giao dịch) và sha1 (sổ tìm kiếm) của một file, đọc một lượt."""
    a, b = hashlib.sha256(), hashlib.sha1()
    with open(p, 'rb') as f:
        for khoi in iter(lambda: f.read(1 << 20), b''):
            a.update(khoi)
            b.update(khoi)
    return a.hexdigest(), b.hexdigest()


def _so(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def duong_sach(r):
    """Đường dẫn trong Gui-len viết xuôi, hay '' khi không dùng được (trống, có '..', đường dẫn tuyệt đối, ổ đĩa)."""
    r = str(r or '').replace('\\', '/').strip('/')
    phan = r.split('/')
    if not r or ':' in r or any(p in ('', '.', '..') for p in phan):
        return ''
    return r


def doc_phieu_gui(p):
    """Phiếu gửi một file của Bàn Việc: {'ma', 'duong', 'sha256', 'size', 'luc'}, hay None khi phiếu hỏng hay không đúng dạng."""
    try:
        if os.path.getsize(p) > 8000:
            return None
        with open(p, encoding='utf-8') as f:
            j = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(j, dict) or not la_ma(j.get('ma')) or os.path.basename(p) != j['ma'] + '.json':
        return None
    r, sha = duong_sach(j.get('duong')), str(j.get('sha256') or '')
    if not r or not _HEX.fullmatch(sha) or not isinstance(j.get('size'), int) or isinstance(j.get('size'), bool) or j['size'] < 0 or not _so(j.get('luc')):
        return None
    return {'ma': j['ma'], 'duong': r, 'sha256': sha, 'size': j['size'], 'luc': float(j['luc'])}


def doc_phieu_rut(j):
    """Phiếu rút lại bản 59 (v 2): {'ma', 'luc', 'duong', 'gd', 'sha256', 'luc_gui', 'cu': [{'gd', 'sha256'}]}, hay None khi không đúng dạng.
    cu: các giao dịch cũ hơn của cùng file mà bàn còn nhớ (gửi rồi sửa), để máy chủ thu hồi cả bản cũ dù chưa thấy phiếu gửi của chúng."""
    if not isinstance(j, dict) or j.get('v') != 2:
        return None
    ds = j.get('ds')
    r = duong_sach(ds[0]) if isinstance(ds, list) and len(ds) == 1 else ''
    gd, sha = str(j.get('gd') or ''), str(j.get('sha256') or '')
    if not r or not la_ma(gd) or not _HEX.fullmatch(sha) or not _so(j.get('luc')):
        return None
    cu = [{'gd': x['gd'], 'sha256': x['sha256']} for x in (j.get('cu') if isinstance(j.get('cu'), list) else [])[:20]
          if isinstance(x, dict) and la_ma(x.get('gd')) and _HEX.fullmatch(str(x.get('sha256') or ''))]
    return {'ma': str(j.get('ma') or ''), 'luc': float(j['luc']), 'duong': r, 'gd': gd, 'sha256': sha,
            'luc_gui': float(j['luc_gui']) if _so(j.get('luc_gui')) else 0.0, 'cu': cu}


def ghi_json(thu, ten, j, bak=False):
    """Ghi an toàn; bak=True chỉ cho tệp quan trọng nằm ngoài thư mục đồng bộ (sổ khu cách ly, sổ giao dịch)."""
    os.makedirs(thu, exist_ok=True)
    p = os.path.join(thu, ten)
    gat.ghi_json(p, j, bak=bak, ma_hoa='utf-8', ensure_ascii=False)
    return p


def cach_ly(goc, ban, ma, loai, nguon, rel):
    """Dời file nguon vào khu cách ly: <goc>\\<bàn>\\<mã giao dịch>\\<loai>\\<rel>. Không đè: trùng tên thì thêm (2), (3)... Trả về chỗ mới."""
    d = os.path.join(goc, ban, ma, loai, *str(rel).replace('\\', '/').split('/'))
    os.makedirs(os.path.dirname(d), exist_ok=True)
    dich = d
    for k in range(2, 10002):
        try:
            gat.doi_ten(nguon, dich)          # một bước, không đè; khác ổ thì lỗi, không chép
            return dich
        except FileExistsError:
            dich = '%s (%d)%s' % (os.path.splitext(d)[0], k, os.path.splitext(d)[1])
    raise FileExistsError(d)


def ghi_so_cach_ly(goc, ban, ma, ban_ghi, them):
    """Sổ của một giao dịch trong khu cách ly (so.json): giao dịch là gì, và từng bản đã dời vào từ đâu, lúc nào. Chỉ thêm, không bỏ dòng nào."""
    thu = os.path.join(goc, ban, ma)
    try:
        so, _ = gat.doc_json(os.path.join(thu, 'so.json'), mac_dinh={})
    except OSError:
        so = {}
    if not isinstance(so, dict):
        so = {}
    so.update(ban_ghi)
    so['da_doi'] = (so.get('da_doi') if isinstance(so.get('da_doi'), list) else []) + list(them)
    ghi_json(thu, 'so.json', so, bak=True)
