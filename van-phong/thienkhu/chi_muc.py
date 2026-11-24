# -*- coding: utf-8 -*-
"""Chỉ mục tri thức của tài liệu Google Drive: loại tài liệu, thực thể (số hiệu, mã hồ sơ, khách hàng và đối tác, dự án và công trình) và quan hệ
giữa các tài liệu, mỗi điều kèm dòng bằng chứng.

Dựng trên phần đã có, không làm lại: sổ phiên bản theo File ID (thienkhu/phien_ban.py: phiên bản, chỗ, lịch sử), bộ đọc chữ (phien_ban.doc_dong:
Word, Excel, Google Docs và Google Sheets kéo về dưới dạng Word và Excel, PDF có lớp chữ hay qua OCR), luật đoán mục theo tên của sổ mục lục
(tai_lieu._loai_ten, tai_lieu.drive_loai), quyền đọc theo từng phiên bản (tri_thuc.ho_so_doc). Máy rút bằng luật: không gọi AI, không gọi Google.
Chỉ vòng sổ mục lục của máy chủ (cap_nhat, sau mỗi lượt kéo Drive) ghi Luu-tru/_Drive-ban/chi-muc.json; câu hỏi và trang AI tài liệu chỉ đọc: nội dung
chưa vào chỉ mục thì rút ngay trong lần hỏi, không ghi gì. Mỗi nội dung chỉ đọc một lần, theo SHA-256 của chữ bên trong (sổ phiên bản ghi sẵn; không có chữ thì
SHA-256 của file): file được lưu lại mà chữ không đổi thì không xử lý lại.

Hai mức, không bao giờ trộn:
  'xac_minh': điều máy thấy nguyên văn trong tài liệu (tiêu đề ghi loại giấy tờ; cùng một số hiệu, cùng tên đầy đủ của tổ chức, cùng tên dự án hay
              công trình ở cả hai tài liệu), kèm số dòng và chữ của dòng đó ở từng bên.
  'suy_luan': dấu hiệu gần mà máy không xác minh được (loại đoán theo tên file hay thư mục; cùng tên riêng của tổ chức mà khác loại hình; tên dự án
              này nằm trong tên dự án kia): luôn ghi là máy suy luận, chưa xác minh.
Không có dấu hiệu thì không có quan hệ. Công ty mình (bên mua trong mọi hợp đồng) không bao giờ là dấu hiệu liên kết.
"""
import json
import os
import re
import threading
import time

from . import doi_chieu, phan_tich, phien_ban as pb, tai_lieu, tri_thuc as tri

TEP = 'chi-muc.json'
LUAT = 4                      # đổi luật rút thì tăng: mọi phiên bản được đọc lại một lần (3: ghi 'mot_phan' khi chỉ đọc một phần; 4: dữ kiện đối chiếu
                              # hồ sơ 'dc', tên tổ chức cắt ở cuối câu, nhãn trong ngoặc và đơn giá theo bảng của hợp đồng)
TOI_DA_GIAY = 8               # mỗi lượt cập nhật đọc tối đa chừng ấy giây, phần còn lại để lượt sau
DONG_DAU = 6                  # số dòng đầu xét làm tiêu đề
DONG_SO = 15                  # số dòng đầu tìm số hiệu của chính tài liệu ("Số: ...")
TU_TIEU_DE = 12               # dòng dài hơn chừng ấy từ không phải tiêu đề
TU_GIA_TRI = 12               # tên tổ chức, dự án dài nhất máy giữ
TOI_DA_THE = 80               # số thực thể giữ cho một phiên bản
TOI_DA_NHOM = 200             # một giá trị có ở quá chừng ấy tài liệu thì không tính quan hệ từng cặp
TOI_DA_DONG_TIM = 40          # số tài liệu mỗi nhóm trong danh sách tài liệu liên quan
NHOM = {'Hợp đồng': 'Hợp đồng', 'Báo giá': 'Báo giá', 'Báo cáo': 'Báo cáo', 'Hồ sơ': 'Hồ sơ', 'Hồ sơ nhân sự': 'Hồ sơ', 'Giấy tờ pháp lý': 'Hồ sơ'}
NHOM_TEN = ('Hợp đồng', 'Báo giá', 'Báo cáo', 'Hồ sơ', 'Khác')
TEN_KIEU = {'ma': 'số hiệu', 'to_chuc': 'khách hàng, đối tác', 'du_an': 'dự án, công trình'}
TEN_MUC = {'xac_minh': 'máy xác minh', 'suy_luan': 'máy suy luận, CHƯA xác minh'}
# câu hỏi muốn danh sách tài liệu liên quan (máy lập thẳng, không qua Claude): có cụm quan hệ và có dáng hỏi danh sách
LIEN = ('lien quan', 'lien ket', 'quan he', 'cung du an', 'cung cong trinh', 'cung khach hang', 'cung doi tac', 'ho so cua', 'ho so ve',
        'tai lieu cua', 'tai lieu ve', 'giay to cua', 'giay to ve')
DANH = ('nao', 'nhung gi', 'co gi', 'gom', 'tat ca', 'liet ke', 'danh sach', 'nhung tai lieu', 'cac tai lieu', 'nhung giay to', 'cac giay to')
_PHAP = ('cong ty', 'cty', 'doanh nghiep tu nhan', 'dntn', 'hop tac xa', 'htx', 'tap doan', 'tnhh mot thanh vien', 'tnhh mtv', 'tnhh', 'co phan', 'cp',
         'mot thanh vien', 'mtv')
_VIET = {'cty': 'cong ty', 'cp': 'co phan', 'mtv': 'mot thanh vien', 'dntn': 'doanh nghiep tu nhan', 'htx': 'hop tac xa'}
_KHONG_TEN = ('chung toi', 'toi', 'ban', 'minh', 'nay', 'do', 'tren', 'cua', 'khach', 'doi tac', 'chung ta', 'quy')
_VAI = ('kinh gui', 'ben a', 'ben b', 'ben ban', 'ben mua', 'khach hang', 'doi tac', 'nha cung cap', 'chu dau tu', 'nha thau', 'don vi', 'nguoi mua',
        'nguoi ban')
_LUAT_NN = {'cp', 'qh', 'qh11', 'qh12', 'qh13', 'qh14', 'qh15', 'btc', 'bct', 'bxd', 'btnmt', 'bldtbxh', 'ttg', 'ubtvqh'}   # số hiệu văn bản pháp luật
_TOKEN = re.compile(r'[0-9A-Za-zĐđ]+(?:[-./][0-9A-Za-zĐđ]+)+')
_HOA = re.compile(r'^[A-ZĐ]{2,}[A-ZĐ0-9]*$')
_CHU = re.compile(r'^[A-Za-zĐđ]{2,}[A-Za-zĐđ0-9]*$')
_TO_CHUC = re.compile(r'(?<!\w)(công ty|cty|doanh nghiệp tư nhân|dntn|hợp tác xã|htx|tập đoàn)(?!\w)\s*(.*)', re.I)
_DU_AN = re.compile(r'(?<!\w)(dự án|công trình|gói thầu)(?!\w)\s*[:：]?\s*(.*)', re.I)
_CAT = re.compile(r'\s*(?:[,;()\[\]]|\s[-–—]\s|:|\.(?:\s|$)|(?<!\w)mst(?!\w)|(?<!\w)mã số thuế|(?<!\w)địa chỉ|(?<!\w)đại diện|(?<!\w)theo (?:báo giá|hợp đồng)'
                  r'|(?-i:(?<!\w)(?:theo|dự kiến|đề nghị|xin|cam kết|đồng ý|tại|là|với|giao|nhận|bán|mua)(?!\w))).*$', re.I)
# tên tổ chức dừng ở cuối câu (". Bên nhận") và trước chữ thường của câu ("... Tân Phú Hưng dự kiến giao", "... theo HĐ"); tên riêng viết hoa
# ("Công ty TNHH Giao Nhận Phú Tài") không bị cắt
_SO_MINH = re.compile(r'^\s*(số|số hiệu|mã số|số hợp đồng|số báo giá|số hồ sơ|mã hồ sơ)\s*[:：]', re.I)
_khoa = threading.Lock()


def _p(kho):
    return os.path.join(pb.goc(kho), TEP)


def doc(kho):
    """Chỉ mục đã lưu: {'v', 'ban': {khoá nội dung (_khoa_ban): bản ghi của rut()}, 'hong': {SHA-256: 1} (bản chép hỏng hay mất)}; chưa có hay hỏng
    thì rỗng (lượt sau đọc lại)."""
    try:
        with open(_p(kho), encoding='utf-8') as f:
            j = json.load(f)
        if isinstance(j, dict) and isinstance(j.get('ban'), dict):
            return j
    except (OSError, ValueError):
        pass
    return {'v': 1, 'ban': {}}


def _ghi(kho, c):
    os.makedirs(pb.goc(kho), exist_ok=True)
    with open(_p(kho) + '.tmp', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(c, f, ensure_ascii=False)
    os.replace(_p(kho) + '.tmp', _p(kho))


def _khoa_ban(v):
    """Khoá nội dung của một phiên bản: SHA-256 của chữ bên trong khi có chữ, không thì SHA-256 của file."""
    return ('c:' + v['sha_chu']) if v.get('sha_chu') else ('s:' + v['sha'])


def _cum(s):
    return ' '.join(re.findall(r'[0-9a-z]+', tai_lieu.chuan(s)))


def _gia_tri(s):
    return ' '.join(_CAT.sub('', s).strip(' .\t').split()[:TU_GIA_TRI])


def _ten_rieng(g):
    """Tên riêng viết hoa (Thép An Phát, NHÀ XƯỞNG LONG AN), không phải câu thường ("sẽ thanh toán trong 30 ngày", "chúng tôi xin gửi")."""
    w = g.split()
    return bool(w) and w[0][0].isupper() and sum(1 for x in w if x[0].isupper() or x[0].isdigit()) >= 2


def _loi_to_chuc(khoa):
    """Tên riêng của một tổ chức: bỏ loại hình ở đầu (công ty, TNHH, cổ phần...)."""
    t, doi = ' %s ' % khoa, True
    while doi:
        doi = False
        for x in _PHAP:
            if t.startswith(' %s ' % x):
                t, doi = t[len(x) + 1:], True
    return t.strip()


def _ma_khoa(tok):
    return re.sub(r'[^0-9a-z]', '', tai_lieu.chuan(tok))


def _la_ma(tok, hoa=True):
    """Một số hiệu: có chữ số và một đoạn chữ cái từ hai chữ, viết hoa (trong tài liệu; hoa False: như người gõ câu hỏi); không phải ngày, số tiền,
    hay số hiệu văn bản pháp luật (NĐ-CP, QH, BTC...) mà nhiều tài liệu cùng dẫn."""
    phan = re.split(r'[-./]', tok)
    if not any(c.isdigit() for c in tok) or len(tok) > 40 or any(_ma_khoa(x) in _LUAT_NN for x in phan):
        return False
    return any((_HOA if hoa else _CHU).match(x) for x in phan)


def _loai_noi_dung(dong):
    """Loại theo tiêu đề trong chữ: dòng đầu ngắn ghi rõ loại giấy tờ (HỢP ĐỒNG..., BÁO GIÁ..., BÁO CÁO..., HỒ SƠ...). Tiêu đề thì cụm đứng đầu
    quyết định ("BÁO CÁO SẢN LƯỢNG THÁNG 10" là báo cáo, không phải bảng lương vì có "lượng tháng")."""
    for i, d in enumerate(dong[:DONG_DAU]):
        if len(d.split()) > TU_TIEU_DE:
            continue
        loai, yeu = tai_lieu._loai_ten(d, kin_truoc=False)
        if not loai and tai_lieu._cum(d).startswith(' ho so '):
            loai, yeu = 'Hồ sơ', False
        if loai and not yeu:
            return {'loai': loai, 'dong': i + 1, 'chu': d[:200]}
    return None


def rut(dong, mot_phan=''):
    """Những gì máy rút được từ chữ của một phiên bản (mot_phan: câu "Chỉ đọc một phần: ..." của bộ đọc, phien_ban.doc_dong_kem), để các phần sau không phải đọc lại chữ: loại theo tiêu đề, các thực thể (mỗi thực thể kèm số
    dòng và chữ của dòng), số dòng ('so_dong', 0: không đọc được chữ), các mục bắt buộc của hợp đồng ('hd': phan_tich.kiem_hop_dong), các con số có
    nhãn ('sl': phan_tich.so_lieu), hạn hiệu lực ('hieu_luc'), và chữ của mọi dòng được dẫn ('dong': {chỉ số dòng: chữ})."""
    the = []
    for i, d in enumerate(dong):
        if len(the) >= TOI_DA_THE:
            break
        so_minh = _SO_MINH.match(d) if i < DONG_SO else None
        dau = _TOKEN.search(d, so_minh.end()) if so_minh else None
        for m in _TOKEN.finditer(d):
            tok = m.group(0)
            cua = bool(dau) and m.start() == dau.start() and any(c.isdigit() for c in tok)
            if cua or _la_ma(tok):
                the.append({'kieu': 'ma', 'gia_tri': tok, 'khoa': _ma_khoa(tok), 'loi': '', 'dong': i + 1, 'chu': d[:200],
                            'vai': ('ma_ho_so' if 'ho so' in tai_lieu.chuan(so_minh.group(1)) else 'cua') if cua else 'nhac'})
        truoc = d.split(':', 1)[0] if ':' in d else ''
        vai = truoc.strip()[:40] if _cum(truoc) in _VAI else ''
        for m in _TO_CHUC.finditer(d):
            g = _gia_tri(m.group(2))
            khoa = ' '.join(_VIET.get(w, w) for w in _cum(m.group(1) + ' ' + g).split())
            loi = _loi_to_chuc(khoa)
            if not _ten_rieng(g) or len(loi.split()) < 2 or any(loi == x or loi.startswith(x + ' ') for x in _KHONG_TEN):
                continue
            the.append({'kieu': 'to_chuc', 'gia_tri': (m.group(1) + ' ' + g).strip(), 'khoa': khoa, 'loi': loi, 'vai': vai, 'dong': i + 1, 'chu': d[:200]})
        for m in _DU_AN.finditer(d):
            g = _gia_tri(m.group(2))
            khoa = _cum(g)
            if not _ten_rieng(g) or len(khoa.split()) < 2:
                continue
            the.append({'kieu': 'du_an', 'gia_tri': '%s %s' % (m.group(1), g), 'khoa': khoa, 'loi': khoa, 'vai': m.group(1).lower(), 'dong': i + 1,
                        'chu': d[:200]})
    loai, hd, sl = _loai_noi_dung(dong), phan_tich.kiem_hop_dong(dong), phan_tich.so_lieu(dong)
    hl = phan_tich.doc_bao_gia(dong)['hieu_luc']
    dc = doi_chieu.rut(dong)
    dan = ({i for _tt, i in hd.values() if i is not None} | {x[0] for x in sl.values()} | ({hl[0]} if hl else set()) | ({loai['dong'] - 1} if loai else set())
           | {t['dong'] - 1 for t in the[:TOI_DA_THE]} | doi_chieu.dong_dan(dc))
    return {'luat': LUAT, 'loai': loai, 'the': the[:TOI_DA_THE], 'so_dong': len(dong), 'mot_phan': mot_phan, 'hd': {k: list(x) for k, x in hd.items()},
            'sl': {k: list(x) for k, x in sl.items()}, 'hieu_luc': list(hl) if hl else None, 'dc': dc,
            'dong': {str(i): dong[i][:200] for i in sorted(dan) if 0 <= i < len(dong)}}


def cap_nhat(kho, han=TOI_DA_GIAY, cho=False):
    """Đọc vào chỉ mục các phiên bản có nội dung chưa có (_khoa_ban; luật rút đổi thì đọc lại), tối đa han giây một lượt. Chỉ vòng sổ mục lục của máy
    chủ gọi, sau mỗi lượt quét (ngay sau lượt kéo Drive). Bản chép hỏng hay mất thì bỏ qua. Đang có lượt khác chạy thì
    không chờ (cho False). Trả về {'moi': số phiên bản vừa đọc, 'con': số phiên bản còn chờ lượt sau}."""
    if not _khoa.acquire(blocking=cho):
        return {'moi': 0, 'con': -1}
    try:
        so, c = pb.doc(kho), doc(kho)
        bd, moi, con, het = c['ban'], 0, 0, time.time() + han
        for t in so['tep'].values():
            for v in t.get('ban') or []:
                x = bd.get(_khoa_ban(v))
                if (x and x.get('luat') == LUAT) or v['sha'] in c.get('hong', {}):
                    continue
                if time.time() > het:
                    con += 1
                    continue
                if pb.ban_dung(kho, v):
                    bd[_khoa_ban(v)] = rut(*pb.doc_dong_kem(os.path.join(kho, v['tep'])))
                    c.get('hong', {}).pop(v['sha'], None)
                    moi += 1
                elif v['sha'] not in c.setdefault('hong', {}):
                    c['hong'][v['sha']] = 1
                    moi += 1
        if moi:
            _ghi(kho, c)
        return {'moi': moi, 'con': con}
    finally:
        _khoa.release()


def phan_loai(ten, noi, tay=False):
    """Loại của một tài liệu. ten: mục theo tên file và thư mục (sổ mục lục; tay: người điều hành tự xếp), noi: loại theo tiêu đề trong chữ.
    Người điều hành xếp tay thì theo đó; có tiêu đề thì máy xác minh (kèm dòng), trừ khi tên mang dấu nhạy cảm (lương, chấm công, nhân sự, pháp lý):
    dấu đó luôn thắng; không có tiêu đề thì là đoán theo tên (máy suy luận). Trả về {'loai', 'nhom', 'theo', 'muc', 'dong', 'chu'}."""
    ten = ten or 'Khác'
    if tay and ten != 'Khác':
        r = {'loai': ten, 'theo': 'tay', 'muc': 'xac_minh', 'dong': None, 'chu': ''}
    elif noi and (ten not in tai_lieu.KIN_DRIVE or noi['loai'] == ten):
        r = {'loai': noi['loai'], 'theo': 'noi_dung', 'muc': 'xac_minh', 'dong': noi['dong'], 'chu': noi['chu']}
    elif ten != 'Khác':
        r = {'loai': ten, 'theo': 'ten', 'muc': 'suy_luan', 'dong': None, 'chu': ''}
    else:
        r = {'loai': 'Khác', 'theo': '', 'muc': '', 'dong': None, 'chu': ''}
    r['nhom'] = NHOM.get(r['loai'], 'Khác')
    return r


def chu_loai(r):
    if r['theo'] == 'noi_dung':
        return '%s (máy xác minh theo tiêu đề, dòng %d: “%s”)' % (r['loai'], r['dong'], r['chu'][:120])
    if r['theo'] == 'tay':
        return '%s (người điều hành xếp tay)' % r['loai']
    if r['theo'] == 'ten':
        return '%s (máy suy luận theo tên file hay thư mục, CHƯA xác minh trong chữ)' % r['loai']
    return 'Khác (máy không nhận ra loại giấy tờ)'


def chu_loai_gon(r):
    return {'noi_dung': '%s (xác minh theo tiêu đề)', 'tay': '%s (xếp tay)', 'ten': '%s (suy luận theo tên)'}.get(r['theo'], '%s') % r['loai']


def _minh(bo):
    """Tên riêng của công ty mình (TEN_CONG_TY), để bỏ khỏi dấu hiệu liên kết."""
    return {x for x in (_loi_to_chuc(' '.join(_VIET.get(w, w) for w in _cum(b).split())) for b in bo if b) if x}


def _cua_minh(x, minh):
    return x['kieu'] == 'to_chuc' and any(m == x['loi'] or m in x['loi'] or x['loi'] in m for m in minh)


def _rut_ban(kho, bd, v):
    x = bd.get(_khoa_ban(v))
    if x and x.get('luat') == LUAT:
        return x
    return rut(*pb.doc_dong_kem(os.path.join(kho, v['tep']))) if pb.ban_dung(kho, v) else None


def tai_lieu_doc(kho, db, nguoi=None, bo=()):
    """Mọi tài liệu còn trên Drive mà người hỏi được đọc (tri_thuc.ho_so_doc: quyền xét trước khi đọc chữ), với phiên bản mới nhất đọc được:
    loại và thực thể của phiên bản đó (đã bỏ tên công ty mình)."""
    bd, k, minh, ra = doc(kho)['ban'], tri._Kho(kho, db), _minh(bo), []
    for ma, row, docs, tt, _vs in tri.ho_so_doc(k, nguoi):
        if tt == 'mat':
            continue
        for v in reversed(docs):
            x = _rut_ban(kho, bd, v)
            if x is not None:
                break
        else:
            continue
        o = v['o'][-1]
        loai = phan_loai(row.get('loai') or tai_lieu.drive_loai(o['kho']), x['loai'], bool(row.get('sua')))
        ra.append({'fid': ma, 'ten': tri._ten(o, v, row), 'noi': tri._xem(o, row), 'tt': tt, 'n': v['n'], 'tong': v['tong'], 'luc': tri._ngay(v['luc']),
                   'sha': v['sha'], 'loai': loai, 'the': [t for t in x['the'] if not _cua_minh(t, minh)]})
    return ra


def _chua(ngan, dai):
    """Dãy từ ngan nằm liền trong dãy từ dai (ngắn hơn, từ hai từ)."""
    a, b = ngan.split(), dai.split()
    return 2 <= len(a) < len(b) and any(b[i:i + len(a)] == a for i in range(len(b) - len(a) + 1))


def quan_he(ds, qua_pho=None):
    """Quan hệ giữa các tài liệu ds ([{'fid', 'the'}]): [{'a', 'b' (File ID), 'kieu', 'muc', 'nhan', 'x', 'y' (thực thể ở a, ở b), 'dan', 'goc'}].
    'dan'/'goc': tài liệu dẫn số hiệu và tài liệu mang số hiệu đó (khi biết). Giá trị có ở quá nhiều tài liệu (quá nửa, từ 10 tài liệu) thì không
    phân biệt được gì nên không tính."""
    qua_pho = min(TOI_DA_NHOM, qua_pho or max(10, len(ds) // 2 + 1))
    theo = {}
    for d in ds:
        for x in d['the']:
            theo.setdefault((x['kieu'], x['khoa']), {}).setdefault(d['fid'], x)
    ra, co = [], set()

    def them(a, b, x, y, kieu, muc, nhan, **them_):
        k = (min(a, b), max(a, b), kieu, muc, min(x['khoa'], y['khoa']), max(x['khoa'], y['khoa']))
        if a != b and k not in co:
            co.add(k)
            ra.append(dict({'a': a, 'b': b, 'kieu': kieu, 'muc': muc, 'nhan': nhan, 'x': x, 'y': y, 'dan': '', 'goc': ''}, **them_))
    for (kieu, khoa), cua in theo.items():
        if not 2 <= len(cua) < qua_pho:
            continue
        ds2 = sorted(cua.items())
        for i, (a, x) in enumerate(ds2):
            for b, y in ds2[i + 1:]:
                if kieu != 'ma':
                    them(a, b, x, y, kieu, 'xac_minh', 'cùng %s “%s”' % (TEN_KIEU[kieu], x['gia_tri']))
                elif (x['vai'] == 'nhac') != (y['vai'] == 'nhac'):
                    dan, goc = (a, b) if x['vai'] == 'nhac' else (b, a)
                    them(a, b, x, y, kieu, 'xac_minh', 'dẫn số hiệu %s' % x['gia_tri'], dan=dan, goc=goc)
                elif x['vai'] == 'nhac':
                    them(a, b, x, y, kieu, 'xac_minh', 'cùng nhắc tới số hiệu %s' % x['gia_tri'])
                else:
                    them(a, b, x, y, kieu, 'xac_minh', 'cùng mang số hiệu %s' % x['gia_tri'])
    xm = {(min(r['a'], r['b']), max(r['a'], r['b']), r['kieu']) for r in ra}
    to_chuc, du_an = {}, {}
    for d in ds:
        for x in d['the']:
            if x['kieu'] == 'to_chuc':
                to_chuc.setdefault(x['loi'], []).append((d['fid'], x))
            elif x['kieu'] == 'du_an':
                w = x['khoa'].split()
                for i in range(len(w) - 1):
                    du_an.setdefault(' '.join(w[i:i + 2]), []).append((d['fid'], x))
    for loi, cac in to_chuc.items():
        if len({a for a, _x in cac}) >= qua_pho:
            continue
        for i, (a, x) in enumerate(cac):
            for b, y in cac[i + 1:]:
                if a != b and x['khoa'] != y['khoa'] and (min(a, b), max(a, b), 'to_chuc') not in xm:
                    them(a, b, x, y, 'to_chuc', 'suy_luan', 'có thể cùng một tổ chức: cùng tên riêng nhưng khác loại hình (“%s” và “%s”)' % (
                        x['gia_tri'], y['gia_tri']))
    for d in ds:
        for x in d['the']:
            if x['kieu'] != 'du_an':
                continue
            w = x['khoa'].split()
            for b, y in du_an.get(' '.join(w[:2]), []):
                if b != d['fid'] and _chua(x['khoa'], y['khoa']) and (min(d['fid'], b), max(d['fid'], b), 'du_an') not in xm:
                    them(d['fid'], b, x, y, 'du_an', 'suy_luan', 'có thể cùng dự án, công trình: “%s” nằm trong “%s”' % (x['gia_tri'], y['gia_tri']))
    return ra


def _dong_the(x):
    return 'dòng %d: “%s”' % (x['dong'], x['chu'][:160])


def chu_quan_he(r, goi):
    """Lời của một quan hệ; goi(File ID) là cách gọi tài liệu đó (tên, hay mã bằng chứng [N1])."""
    if r['dan']:
        nhan = '%s dẫn số hiệu %s, là số hiệu của %s' % (goi(r['dan']), r['x']['gia_tri'], goi(r['goc']))
    else:
        nhan = '%s và %s %s' % (goi(r['a']), goi(r['b']), r['nhan'][0].lower() + r['nhan'][1:])
    return '%s (%s): %s ở %s; %s ở %s' % (nhan, TEN_MUC[r['muc']], _dong_the(r['x']), goi(r['a']), _dong_the(r['y']), goi(r['b']))


def lien_quan(kho, db, fid, nguoi=None, bo=()):
    """Loại, thực thể và quan hệ của một tài liệu với các tài liệu khác người hỏi được đọc (mỗi quan hệ kèm dòng ở cả hai bên và mức xác minh).
    {'loi'} khi không có hay không được đọc."""
    ds = tai_lieu_doc(kho, db, nguoi, bo)
    theo = {d['fid']: d for d in ds}
    d = theo.get(fid) if isinstance(fid, str) else None
    if not d:
        return {'loi': 'Không có tài liệu này trong sổ phiên bản Drive (còn trên Drive), hoặc bạn không được đọc tài liệu này.'}

    def goi(f):
        return 'tài liệu này' if f == fid else '“%s”' % theo[f]['ten']
    lq = []
    for r in quan_he(ds):
        if fid in (r['a'], r['b']):
            e = theo[r['b'] if r['a'] == fid else r['a']]
            lq.append({'fid': e['fid'], 'ten': e['ten'], 'n': e['n'], 'tong': e['tong'], 'noi': e['noi'], 'luc': e['luc'], 'loai': chu_loai_gon(e['loai']),
                       'muc': r['muc'], 'kieu': TEN_KIEU[r['kieu']], 'chu': chu_quan_he(r, goi)})
    lq.sort(key=lambda z: (z['muc'] != 'xac_minh', z['ten']))
    return {'fid': fid, 'ten': d['ten'], 'n': d['n'], 'tong': d['tong'], 'loai': d['loai'], 'chu_loai': chu_loai(d['loai']),
            'the': [{'kieu': TEN_KIEU[x['kieu']], 'gia_tri': x['gia_tri'], 'vai': x['vai'], 'dong': x['dong'], 'chu': x['chu']} for x in d['the']],
            'lien_quan': lq, 'du_lieu': tri.chu_du_lieu(kho)}


def thong_ke(kho, db, bo=()):
    """Số tài liệu theo nhóm, cách nhận biết loại, số thực thể, số quan hệ máy xác minh và máy suy luận, số phiên bản đã đọc vào chỉ mục."""
    ds = tai_lieu_doc(kho, db, None, bo)
    qh = quan_he(ds)
    nhom, theo = {x: 0 for x in NHOM_TEN}, {}
    for d in ds:
        nhom[d['loai']['nhom']] += 1
        theo[d['loai']['theo'] or 'khong'] = theo.get(d['loai']['theo'] or 'khong', 0) + 1
    return {'tai_lieu': len(ds), 'nhom': nhom, 'theo': theo, 'the': sum(len(d['the']) for d in ds), 'phien_ban_da_doc': len(doc(kho)['ban']),
            'xac_minh': sum(1 for r in qh if r['muc'] == 'xac_minh'), 'suy_luan': sum(1 for r in qh if r['muc'] == 'suy_luan'),
            'du_lieu': tri.chu_du_lieu(kho)}


def la_hoi_lien(hoi):
    """Câu hỏi muốn danh sách tài liệu liên quan (tài liệu nào liên quan tới..., hồ sơ của khách hàng... gồm những gì)."""
    q = ' %s ' % _cum(hoi)
    return any(' %s ' % x in q for x in LIEN) and any(' %s ' % x in q for x in DANH)


def _khop(ds, hoi):
    """Tài liệu khớp giá trị nêu trong câu hỏi: {File ID: (thực thể, lý do)} cho ba nhóm: khop (nguyên văn số hiệu, tên đầy đủ hay tên riêng của tổ
    chức, tên dự án; hay tên rút gọn, tức hai chữ cuối của tên riêng, khi chỉ một tổ chức hay dự án khớp), noi (nối với khop bằng số hiệu, máy
    xác minh), gan (chỉ khớp một phần tên: máy suy luận). Cùng danh sách giá trị đã khớp."""
    q = ' %s ' % _cum(hoi)
    ma_hoi = {_ma_khoa(t) for t in _TOKEN.findall(hoi) if _la_ma(t, hoa=False)}
    khop, duoi, gan, gia = {}, {}, {}, []
    for d in ds:
        for x in d['the']:
            if x['kieu'] == 'ma':
                if x['khoa'] in ma_hoi:
                    khop.setdefault(d['fid'], (x, 'có số hiệu %s' % x['gia_tri']))
                    gia.append(x['gia_tri'])
                continue
            w = x['loi'].split()
            if ' %s ' % x['loi'] in q:
                khop.setdefault(d['fid'], (x, 'có %s “%s”' % (TEN_KIEU[x['kieu']], x['gia_tri'])))
                gia.append(x['gia_tri'])
            elif len(w) >= 3 and ' %s ' % ' '.join(w[-2:]) in q:
                duoi.setdefault((x['kieu'], ' '.join(w[-2:])), []).append((d['fid'], x))
            elif len(w) >= 3 and any(' %s ' % ' '.join(w[i:i + 2]) in q for i in range(len(w) - 2)):
                gan.setdefault(d['fid'], (x, 'chỉ khớp một phần tên %s “%s”' % (TEN_KIEU[x['kieu']], x['gia_tri'])))
    for (_kieu, ten), cac in duoi.items():
        if len({x['loi'] for _f, x in cac}) == 1:
            for f, x in cac:
                khop.setdefault(f, (x, 'có %s “%s” (câu hỏi ghi tên rút gọn “%s”)' % (TEN_KIEU[x['kieu']], x['gia_tri'], ten)))
            gia.append(cac[0][1]['gia_tri'])
        else:
            for f, x in cac:
                gan.setdefault(f, (x, 'tên rút gọn “%s” khớp nhiều tên khác nhau, đây là %s “%s”' % (ten, TEN_KIEU[x['kieu']], x['gia_tri'])))
    theo, noi = {d['fid']: d for d in ds}, {}
    for r in quan_he(ds) if khop else []:
        if r['kieu'] != 'ma' or r['muc'] != 'xac_minh':
            continue
        for a, b, y in ((r['a'], r['b'], r['y']), (r['b'], r['a'], r['x'])):
            if a in khop and b not in khop:
                noi.setdefault(b, (y, '%s với “%s”' % (r['nhan'], theo[a]['ten'])))
    gan = {f: v for f, v in gan.items() if f not in khop and f not in noi}
    return khop, noi, gan, gia


def ho_lien(kho, db, hoi, nguoi=None, bo=(), n=None):
    """File ID các tài liệu câu hỏi nêu đích danh (số hiệu, khách hàng hay đối tác, dự án) và các tài liệu nối với chúng bằng số hiệu (máy xác
    minh): để bằng chứng của câu hỏi lấy chúng trước, ngoài những tài liệu lời tìm thấy. Không gồm tài liệu chỉ khớp một phần tên."""
    ds = tai_lieu_doc(kho, db, nguoi, bo)
    khop, noi, _gan, _gia = _khop(ds, hoi)
    ten = {d['fid']: d['ten'] for d in ds}
    return (sorted(khop, key=lambda f: ten[f]) + sorted(noi, key=lambda f: ten[f]))[:n or tri.TOI_DA_HO_SO]


def noi_so_hieu(kho, db, fids, nguoi=None, bo=(), n=None):
    """File ID các tài liệu nối với các tài liệu fids bằng số hiệu (máy xác minh: cùng một số hiệu ở cả hai, như số hợp đồng tài liệu kia dẫn), không
    gồm chính fids: để câu hỏi không nêu đích danh tài liệu nào vẫn có các tài liệu cùng hồ sơ trong bằng chứng (biên bản kèm phiếu cân nó dẫn, hợp
    đồng kèm kế hoạch giao). Chỉ tài liệu người hỏi được đọc."""
    if not fids:
        return []
    co, ra = set(fids), []
    for r in quan_he(tai_lieu_doc(kho, db, nguoi, bo)):
        if r['kieu'] != 'ma' or r['muc'] != 'xac_minh':
            continue
        for a, b in ((r['a'], r['b']), (r['b'], r['a'])):
            if a in co and b not in co and b not in ra:
                ra.append(b)
    return ra[:n or tri.TOI_DA_HO_SO]


def tim(kho, db, hoi, nguoi=None, bo=()):
    """Danh sách tài liệu liên quan tới số hiệu, khách hàng hay đối tác, dự án hay công trình nêu trong câu hỏi: máy lập thẳng từ chỉ mục (không qua
    Claude), xét mọi tài liệu người hỏi được đọc. Ba nhóm ghi riêng: khớp nguyên văn (máy xác minh), nối bằng số hiệu (máy xác minh), chỉ khớp một phần
    tên (máy suy luận, chưa xác minh). None khi câu hỏi không hỏi danh sách liên quan hay không nêu giá trị nào có trong chỉ mục (lối hỏi khác lo).
    Trả về {'chu', 'loc', 'tong', 'dong'} như tri_thuc.liet_ke."""
    if not la_hoi_lien(hoi):
        return None
    ds = tai_lieu_doc(kho, db, nguoi, bo)
    khop, noi, gan, gia = _khop(ds, hoi)
    if not khop and not gan:
        return None
    theo, dong, ra, ma = {d['fid']: d for d in ds}, [], [], {}
    for bo_, tieu, muc in ((khop, 'Có nguyên văn giá trị nêu trong câu hỏi (máy xác minh)', 'xac_minh'),
                           (noi, 'Nối với các tài liệu trên bằng số hiệu (máy xác minh)', 'xac_minh'),
                           (gan, 'Máy suy luận, CHƯA xác minh: chỉ khớp một phần tên, cần người kiểm', 'suy_luan')):
        if not bo_:
            continue
        ra.append(tieu + ':')
        for fid, (x, ly) in sorted(bo_.items(), key=lambda z: theo[z[0]]['ten'])[:TOI_DA_DONG_TIM]:
            d = theo[fid]
            ma[fid] = 'L%d' % (len(dong) + 1)
            dong.append({'ma': ma[fid], 'ten': d['ten'], 'fid': fid, 'n': d['n'], 'tong': d['tong'], 'luc': d['luc'], 'noi': d['noi'], 'muc': muc,
                         'chu_tt': '%s; %s, %s' % (chu_loai_gon(d['loai']), ly, _dong_the(x))})
            ra.append('[%s] %s: %s, %s. Loại: %s. Phiên bản %d/%d, sửa trên Drive %s, %s, File ID %s.' % (
                ma[fid], d['ten'], ly, _dong_the(x), chu_loai(d['loai']), d['n'], d['tong'], d['luc'], d['noi'], fid))
    qh = [chu_quan_he(r, lambda f: '[%s]' % ma[f]) for r in quan_he(ds) if r['a'] in ma and r['b'] in ma]
    loc = ('liên quan tới ' + ', '.join(sorted(set(gia))[:5])) if gia else 'khớp một phần tên'
    dau = ('Danh sách do máy lập thẳng từ chỉ mục tri thức (xét mọi tài liệu Google Drive bạn được đọc, không qua Claude). Lọc: %s. Tổng %d tài liệu.'
           % (loc, len(dong)))
    return {'chu': '\n'.join([dau] + ra + (['Quan hệ giữa các tài liệu trong danh sách:'] + ['- ' + x for x in qh] if qh else [])
                             + [tri.chu_du_lieu(kho)]), 'loc': loc, 'tong': len(dong), 'dong': dong}


def gan_bang_chung(kho, muc, bo=()):
    """Ghi vào mục bằng chứng (tri_thuc, cho Claude) loại tài liệu máy nhận biết (m['loai_may']) và quan hệ với các tài liệu khác trong cùng bằng
    chứng (m['lien'], ở phiên bản mới nhất của mỗi tài liệu), kèm mức xác minh. Chỉ dựa trên chính các phiên bản trong bằng chứng; không thêm tài
    liệu nào."""
    if not muc:
        return muc
    bd, so, minh, cuoi, dc_ds = doc(kho)['ban'], pb.doc(kho), _minh(bo), {}, {}
    for m in muc:
        v = next((w for w in (so['tep'].get(m['fid']) or {}).get('ban') or [] if w['n'] == m['n']), None) if m.get('fid') else None
        x = bd.get(_khoa_ban(v)) if v else None
        if not x or x.get('luat') != LUAT:
            x = rut(m.get('dong') or [])
        rel = v['o'][-1]['kho'] if v else m['duong']
        ten_loai = tai_lieu.drive_loai(rel, '\n'.join(m.get('dong') or []))
        pl = phan_loai(ten_loai, x['loai'])
        m['loai_may'] = chu_loai(pl)
        if m.get('fid') and (m['fid'] not in cuoi or m['n'] > cuoi[m['fid']][0]['n']):
            cuoi[m['fid']] = (m, [t for t in x['the'] if not _cua_minh(t, minh)])
            if x.get('dc') and ten_loai not in tai_lieu.KIN_DRIVE and pl['loai'] not in tai_lieu.KIN_DRIVE:
                dc_ds[m['fid']] = {'fid': m['fid'], 'ten': m['ten'], 'loai': pl['loai'], 'dc': x['dc'], '_m': m}
            else:
                dc_ds.pop(m['fid'], None)
    lien = {}
    for r in quan_he([{'fid': f, 'the': t} for f, (_m, t) in cuoi.items()], qua_pho=10 ** 6):
        c = chu_quan_he(r, lambda f: '[%s]' % cuoi[f][0]['ma'])
        lien.setdefault(r['a'], []).append(c)
        lien.setdefault(r['b'], []).append(c)
    for f, (m, _t) in cuoi.items():
        if f in lien:
            m['lien'] = lien[f]
    # đối chiếu hồ sơ (thienkhu/doi_chieu.py) giữa các tài liệu trong bằng chứng, phiên bản mới nhất có trong bằng chứng; giấy tờ nhạy cảm không vào.
    # Mỗi điều gắn vào mọi tài liệu nguồn của nó (m['doi_chieu']), tên tài liệu thay bằng mã bằng chứng: câu trả lời dẫn tài liệu nào trong số đó
    # cũng nhắc lại được con số máy tính (tri_thuc.kiem).
    for x in doi_chieu.kiem(list(dc_ds.values())):
        ms = [d['_m'] for d, _i in x['nguon']]
        chu = x['chu']
        for d in sorted(dc_ds.values(), key=lambda d: -len(d['ten'])):
            chu = chu.replace('“%s”' % d['ten'], '[%s]' % d['_m']['ma'])
        dong = '; '.join('[%s] dòng %d' % (mm['ma'], i + 1) for mm, (_d, i) in zip(ms, x['nguon']))
        dong = '%s (%s; căn cứ: %s)' % (chu, 'máy xác minh' if x['muc'] == 'xac_minh' else 'máy suy luận, CHƯA xác minh', dong)
        for mm in {id(y): y for y in ms}.values():
            mm.setdefault('doi_chieu', []).append(dong)
    return muc
