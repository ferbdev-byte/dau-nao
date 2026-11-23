# -*- coding: utf-8 -*-
"""Hỗ trợ ra quyết định: từ một vấn đề trong báo cáo điều hành, quản trị viên yêu cầu AI phân tích sâu (nguyên nhân có bằng chứng, ảnh hưởng có thể
xảy ra, 2 đến 3 phương án xử lý với ưu điểm, hạn chế, rủi ro, điều kiện áp dụng, thông tin còn thiếu). Bản phân tích là tài liệu THAM KHẢO, không
bao giờ là quyết định đã phê duyệt: máy không duyệt, không sửa file, không gửi, không giao việc.

Dựng trên phần đã có, không làm lại: vấn đề và nguồn của báo cáo điều hành (thienkhu/dieu_hanh.py), tài liệu liên quan máy xác minh qua chỉ mục
(thienkhu/chi_muc.py), sổ bằng chứng và mã N1, N2... (phan_tich._BangChung), luật kiểm câu trả lời (tri_thuc.kiem, phan_tich._KET_LUAN).

Claude (đầu não không công cụ) trả một JSON chia rõ: dữ kiện và nguyên nhân (mỗi câu phải có mã bằng chứng), nhận định và ảnh hưởng (nhận định của
AI), phương án, thông tin còn thiếu. Máy kiểm: mã có thật; mọi con số (giá, chi phí, ngày, phần trăm) phải có trong bằng chứng, câu có số phải dẫn mã,
số phải đúng phiên bản được dẫn; không tự viết thông tin nguồn; không kết luận sai phạm, không nói tự làm việc gì; đủ cơ sở thì 2 đến 3 phương án,
không đủ thì không phương án nào và phải nêu thiếu gì. Không đạt thì viết lại đúng một lần; vẫn không đạt thì không đưa chữ nào của Claude ra.

Chỉ gọi Claude khi quản trị viên bấm. Kết quả lưu theo dấu vết dữ liệu của vấn đề (khoá vấn đề, các phiên bản làm bằng chứng): dữ liệu chưa đổi thì
trả bản đã lưu, không gọi lại. Số lần gọi mỗi ngày có trần riêng. Chỉ ghi Luu-tru/_Drive-ban/phan-tich-quyet-dinh.json.
"""
import datetime
import hashlib
import json
import os
import re
import threading
import time

from . import chi_muc, dieu_hanh, phan_tich, phien_ban as pb, tri_thuc as tri

TEP = 'phan-tich-quyet-dinh.json'
LUAT = 1
TOI_DA_LIEN = 4               # số tài liệu liên quan (máy xác minh) thêm vào bằng chứng
TOI_DA_LUU = 200              # số bản phân tích giữ lại; cũ nhất bỏ trước
TOI_DA_CAU = 8                # số câu mỗi mục
TRAN_NGAY = 30                # số lần gọi Claude mỗi ngày cho phân tích quyết định (cau-hinh.json tran_phan_tich_qd)
THAM_KHAO = 'Bản phân tích tham khảo của AI, KHÔNG phải quyết định đã phê duyệt. Người điều hành tự quyết định; máy không làm việc nào trong các phương án.'
PHAN = (('du_kien', 'Dữ kiện có dẫn bằng chứng', True), ('nguyen_nhan', 'Nguyên nhân có bằng chứng', True), ('nhan_dinh', 'Nhận định của AI', False),
        ('anh_huong', 'Ảnh hưởng có thể xảy ra', False), ('thieu', 'Thông tin còn thiếu', False))
PA = (('uu_diem', 'Ưu điểm'), ('han_che', 'Hạn chế'), ('rui_ro', 'Rủi ro'), ('dieu_kien', 'Điều kiện áp dụng'))
TEN_TRANG = {'hien_hanh': 'Dữ liệu chưa đổi từ lúc phân tích', 'du_lieu_doi': 'Tài liệu làm bằng chứng đã đổi sau lúc phân tích: bản này có thể đã cũ',
             'khong_con': 'Vấn đề không còn trong báo cáo điều hành hiện tại'}
_MA = re.compile(r'\[(N\d+)\]')
_khoa = threading.Lock()


def _p(kho):
    return os.path.join(pb.goc(kho), TEP)


def doc(kho):
    try:
        with open(_p(kho), encoding='utf-8') as f:
            j = json.load(f)
        if isinstance(j, dict) and isinstance(j.get('ds'), list):
            return j
    except (OSError, ValueError):
        pass
    return {'v': 1, 'ds': [], 'ngay': '', 'goi': 0}


def _ghi(kho, c):
    os.makedirs(pb.goc(kho), exist_ok=True)
    with open(_p(kho) + '.tmp', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(c, f, ensure_ascii=False)
    os.replace(_p(kho) + '.tmp', _p(kho))


def _ngay_nay(now):
    return datetime.date.fromtimestamp(now).isoformat()


def da_goi(kho, now=None):
    """Số lần gọi Claude cho phân tích quyết định hôm nay."""
    c = doc(kho)
    return c['goi'] if c.get('ngay') == _ngay_nay(now or time.time()) else 0


def co_so(kho, db, bo=()):
    """Phần dùng chung của một lần xem: {File ID: (dòng sổ, mọi phiên bản, trạng thái)} và các quan hệ của chỉ mục (không đọc chữ tài liệu)."""
    k = tri._Kho(kho, db)
    return ({ma: (row, vs, tt) for ma, row, _doc, tt, vs in tri.ho_so_doc(k, None)},
            chi_muc.quan_he(chi_muc.tai_lieu_doc(kho, db, None, bo)))


def ho_so(x, nen):
    """Các phiên bản làm bằng chứng cho vấn đề x: phiên bản máy dẫn trong vấn đề, phiên bản mới nhất của các tài liệu đó, và phiên bản mới nhất của tài
    liệu liên quan máy xác minh qua chỉ mục (tối đa TOI_DA_LIEN). nen: co_so(). Trả về ([(File ID, n)], [(quan hệ, File ID kia)])."""
    theo, qh = nen
    dung = []

    def them(f, n):
        if f in theo and any(w['n'] == n for w in theo[f][1]) and (f, n) not in dung:
            dung.append((f, n))
    fids = []
    for s in x['nguon']:
        them(s['fid'], s['n'])
        if s['fid'] not in fids:
            fids.append(s['fid'])
    for f in fids:
        if f in theo and theo[f][2] != 'mat':
            them(f, theo[f][1][-1]['n'])
    lien, khac = [], []
    for r in qh:
        if r['muc'] != 'xac_minh' or (r['a'] in fids) == (r['b'] in fids):
            continue
        o = r['b'] if r['a'] in fids else r['a']
        if o not in khac and len(khac) >= TOI_DA_LIEN:
            continue
        if o not in khac:
            khac.append(o)
            them(o, theo[o][1][-1]['n'])
        lien.append((r, o))
    return dung, lien


def _ban(theo, f, n):
    return next(w for w in theo[f][1] if w['n'] == n)


def dau_vet(theo, dung, x):
    """Dấu vết dữ liệu của một bản phân tích: khoá vấn đề và đúng các phiên bản làm bằng chứng (SHA-256). Lời máy lập không tính: số ngày chờ duyệt
    đổi theo ngày mà tài liệu không đổi."""
    return hashlib.sha256(json.dumps([LUAT, x['khoa'], [(f, n, _ban(theo, f, n)['sha']) for f, n in dung]],
                                     ensure_ascii=False).encode('utf-8')).hexdigest()


def bang_chung(kho, theo, dung, lien, x):
    """Bằng chứng đưa Claude: mỗi phiên bản một mã (phan_tich._BangChung: toàn văn khi ngắn, không thì các dòng đã dẫn và các dòng có số), cùng phần máy
    lập (vấn đề, căn cứ máy dẫn, quan hệ máy xác minh giữa các tài liệu). Trả về {'muc', 'tom'}."""
    bc = phan_tich._BangChung(kho, None)
    for f, n in dung:
        v = _ban(theo, f, n)
        bc.cho_doc(v)
        bc.ma(theo[f][0], v)
    ref = []
    for s in x['nguon']:
        if (s['fid'], s['n']) in dung:
            ref.append(bc.dan(theo[s['fid']][0], _ban(theo, s['fid'], s['n']), s['dong'] - 1 if s['dong'] else None)[1])
    moi = {f: bc.ma(theo[f][0], theo[f][1][-1]) for f, _n in dung}

    def goi(f):
        return '[%s]' % moi[f] if f in moi else 'một tài liệu khác'
    tom = ['VẤN ĐỀ (máy lập trong báo cáo điều hành): ' + x['chu'],
           'Loại: %s. Mức: %s. Máy ghi: %s.' % (x['ten_kieu'], x['chu_nang'], x['chu_muc'].lower()),
           'Căn cứ máy dẫn: ' + ('; '.join(ref) or 'không có dòng chữ nào (vấn đề theo sổ phiên bản)')]
    if lien:
        tom.append('Quan hệ giữa các tài liệu (máy lập từ chỉ mục, ghi rõ mức):')
        tom += ['- ' + chi_muc.chu_quan_he(r, goi) for r, _o in lien]
    return {'muc': bc.xong(), 'tom': '\n'.join(tom)}


KHUON = ('{"du_co_so": true, "du_kien": ["..."], "nguyen_nhan": ["..."], "nhan_dinh": ["..."], "anh_huong": ["..."], '
         '"phuong_an": [{"ten": "...", "mo_ta": "...", "uu_diem": ["..."], "han_che": ["..."], "rui_ro": ["..."], "dieu_kien": ["..."]}], "thieu": ["..."]}')


def loi(kq):
    return '\n'.join([
        'Bạn là trợ lý hỗ trợ ra quyết định cho người điều hành công ty thu mua phế liệu. Chỉ dùng BẰNG CHỨNG và VẤN ĐỀ MÁY LẬP bên dưới; không dùng '
        'hiểu biết riêng về giá thị trường, luật, đối tác hay con người.',
        'Nhiệm vụ: phân tích sâu vấn đề: nguyên nhân có bằng chứng, ảnh hưởng có thể xảy ra, và khi đủ cơ sở thì 2 đến 3 phương án xử lý khác nhau thật '
        'sự, mỗi phương án có ưu điểm, hạn chế, rủi ro, điều kiện áp dụng. Người điều hành tự quyết định; bạn chỉ đề xuất để tham khảo.',
        'Trả lời DUY NHẤT một đối tượng JSON đúng khuôn sau, không thêm chữ nào ngoài JSON: ' + KHUON,
        'Luật:',
        '1. du_kien: điều bằng chứng ghi rõ, liên quan tới vấn đề. nguyen_nhan: nguyên nhân thấy trực tiếp trong bằng chứng. MỖI câu trong hai mục này '
        'phải có mã bằng chứng trong ngoặc vuông, ví dụ [N1]; con số nào thì dẫn đúng mã của phiên bản ghi con số đó.',
        '2. nhan_dinh, anh_huong, phuong_an: là nhận định của bạn, không phải dữ kiện. Được viết không có mã, nhưng KHÔNG được có con số, số tiền, chi phí, '
        'ngày, thời hạn hay phần trăm nào không có trong bằng chứng; cần nhắc con số của tài liệu thì dẫn mã. Không đoán chi phí, giá thị trường, '
        'lỗi của ai.',
        '3. thieu: những thông tin cần để quyết định mà bằng chứng không có.',
        '4. Bằng chứng không đủ để biết nguyên nhân hay để đề xuất: du_co_so false, phuong_an là danh sách rỗng, và nêu rõ ở thieu. Đủ cơ sở: '
        'du_co_so true và 2 hoặc 3 phương án.',
        '5. Không viết tên file, File ID, SHA-256, nơi lưu, lượt kéo, thời điểm dữ liệu: máy tự ghi nguồn. Gọi tài liệu bằng mã và loại, ví dụ '
        '"hợp đồng [N1]".',
        '6. Không kết luận ai sai phạm, vi phạm, gian lận hay cố ý. Không nói bạn hay máy đã làm hay sẽ tự làm việc gì (duyệt, gửi, sửa, xoá, liên hệ, '
        'giao việc): phương án là việc người điều hành có thể chọn làm.',
        '7. Tiếng Việt, mỗi mục tối đa 5 câu ngắn, không markdown, không đánh số thứ tự bằng chữ số (máy tự đánh số phương án).',
        '', '=== BẰNG CHỨNG ===', phan_tich.chu_bang_chung(kq['muc']), '=== HẾT BẰNG CHỨNG ===', '',
        '=== VẤN ĐỀ MÁY LẬP ===', kq['tom'], '=== HẾT VẤN ĐỀ ==='])


def _danh(x):
    if isinstance(x, str):
        x = [x]
    if not isinstance(x, list) or not all(isinstance(y, str) for y in x):
        return None
    return [' '.join(y.split())[:600] for y in x if y.strip()][:TOI_DA_CAU]


def doc_ket(tra):
    """JSON Claude trả về, đã chuẩn hoá; None khi không đọc được hay sai khuôn."""
    t = (tra or '').strip()
    a, b = t.find('{'), t.rfind('}')
    if a < 0 or b <= a:
        return None
    try:
        j = json.loads(t[a:b + 1])
    except ValueError:
        return None
    if not isinstance(j, dict) or not isinstance(j.get('du_co_so'), bool) or not isinstance(j.get('phuong_an', []), list):
        return None
    ra = {'du_co_so': j['du_co_so']}
    for khoa, _ten, _ma in PHAN:
        ra[khoa] = _danh(j.get(khoa) or [])
        if ra[khoa] is None:
            return None
    ra['phuong_an'] = []
    for p in j.get('phuong_an') or []:
        if not isinstance(p, dict) or not isinstance(p.get('ten'), str):
            return None
        q = {'ten': ' '.join(p['ten'].split())[:200], 'mo_ta': ' '.join(str(p.get('mo_ta') or '').split())[:800]}
        for khoa, _ten in PA:
            q[khoa] = _danh(p.get(khoa) or [])
            if q[khoa] is None:
                return None
        ra['phuong_an'].append(q)
    return ra


def _cac_cau(ket):
    """(mục, câu, có phải mục dữ kiện) của mọi chữ trong kết quả."""
    for khoa, ten, can_ma in PHAN:
        for c in ket[khoa]:
            yield ten, c, can_ma
    for i, p in enumerate(ket['phuong_an']):
        for c in [p['ten'], p['mo_ta']] + [y for khoa, _t in PA for y in p[khoa]]:
            if c:
                yield 'Phương án %d' % (i + 1), c, False


def _cac_so(s):
    """Mọi con số trong một đoạn chữ, kể cả số nhỏ (7 ngày, 5%), bỏ dấu ngăn: 52.000 → 52000."""
    return {re.sub(r'[.,]', '', y) for y in re.findall(r'\d+(?:[.,]\d+)*', s)}


def _chu_so(m):
    """Chữ của một mục bằng chứng mà con số trong câu trả lời được phép lấy: các dòng, tên, phiên bản, các mốc thời gian (không gồm File ID, SHA-256)."""
    return ' '.join(['\n'.join(m['dong']), m['ten'], '%d/%d' % (m['n'], m['tong']), tri._ngay(m['luc']), tri._ngay(m['thay'])]
                    + [tri._ngay(z[0]) for z in m['lich']])


def kiem(ket, muc, tom=''):
    """Bước kiểm của máy. tom: phần máy lập (con số máy tính ở đó được dẫn lại). Trả về {'hop_le', 'loi': [lời báo chỗ sai], 'dan': [mã đã dẫn]}."""
    if ket is None:
        return {'hop_le': False, 'loi': ['Không đọc được JSON đúng khuôn.'], 'dan': []}
    theo = {m['ma']: m for m in muc}
    may, tl = _cac_so(_MA.sub(' ', tom)), _cac_so(' '.join(_chu_so(m) for m in muc))
    may -= tl                                 # chỉ con số máy tự tính (phần trăm, số ngày); số của tài liệu phải đúng phiên bản được dẫn
    tat_ca = tl | may
    nguon = {y.lower() for m in muc for y in (m['fid'], m['sha'][:12], m['ten'], *(z[3] for z in m['lich'])) if y and len(y) >= 6}
    sai, dan = [], []
    pa = len(ket['phuong_an'])
    if ket['du_co_so'] and not 2 <= pa <= 3:
        sai.append('Đủ cơ sở thì phải có 2 hoặc 3 phương án (đang có %d).' % pa)
    if not ket['du_co_so'] and pa:
        sai.append('Không đủ cơ sở thì không được đưa phương án nào.')
    if not ket['du_co_so'] and not ket['thieu']:
        sai.append('Không đủ cơ sở thì phải nêu thông tin còn thiếu.')
    if not ket['du_kien']:
        sai.append('Thiếu dữ kiện có dẫn bằng chứng.')
    for muc_ten, doan, can_ma in _cac_cau(ket):
        if can_ma and not _MA.search(doan):
            sai.append('%s: câu không có mã bằng chứng: "%s"' % (muc_ten, doan[:120]))
        for cau in tri._CAU.split(doan):
            ma = _MA.findall(cau)
            dan += ma
            la = [y for y in ma if y not in theo]
            if la:
                sai.append('%s: mã không có trong bằng chứng: %s' % (muc_ten, ', '.join(la)))
            so = _cac_so(_MA.sub(' ', cau))
            co = _cac_so(' '.join(_chu_so(theo[y]) for y in ma if y in theo)) | may
            for s in sorted(so):
                if s not in tat_ca:
                    sai.append('%s: con số %s không có trong bằng chứng nào (không được tự đặt số liệu, chi phí): "%s"' % (muc_ten, s, cau[:120]))
                elif not ma:
                    sai.append('%s: câu có con số %s mà không dẫn mã: "%s"' % (muc_ten, s, cau[:120]))
                elif s not in co:
                    sai.append('%s: con số %s không có trong phiên bản được dẫn: "%s"' % (muc_ten, s, cau[:120]))
            if tri._TU_VIET.search(cau) or any(y in cau.lower() for y in nguon):
                sai.append('%s: câu tự viết thông tin nguồn (máy ghi): "%s"' % (muc_ten, cau[:120]))
            if phan_tich._KET_LUAN.search(cau):
                sai.append('%s: câu kết luận sai phạm hay nói tự làm việc gì: "%s"' % (muc_ten, cau[:120]))
    if not dan:
        sai.append('Không dẫn mã bằng chứng nào.')
    return {'hop_le': not sai, 'loi': sai[:20], 'dan': sorted(set(dan), key=lambda y: int(y[1:]))}


def _sua(tra, k):
    return '\n'.join(['', '=== LẦN TRẢ LỜI TRƯỚC KHÔNG ĐẠT BƯỚC KIỂM CỦA MÁY ===', (tra or '')[:4000], 'Lỗi:'] + ['- ' + y for y in k['loi']]
                     + ['Viết lại TOÀN BỘ JSON theo đúng luật. Câu nào không dẫn được mã hay có con số không có trong bằng chứng thì bỏ câu đó.'])


def _gon(x):
    return {y: x.get(y) for y in ('khoa', 'chu', 'ten_kieu', 'kieu', 'chu_nang', 'nang', 'chu_muc', 'muc', 'nhom', 'luc')}


def _bang_chung_hien(muc, dan):
    """Bằng chứng cho người xem: các mã đã dẫn trước, mỗi mã một phiên bản với File ID và đúng các dòng chữ đã đưa Claude."""
    theo = {m['ma']: m for m in muc}
    ra = []
    for ma in list(dan) + [m['ma'] for m in muc if m['ma'] not in dan]:
        m = theo[ma]
        ra.append({'ma': ma, 'ten': m['ten'], 'fid': m['fid'], 'n': m['n'], 'tong': m['tong'], 'luc': tri._ngay(m['luc']), 'noi': m['drive'],
                   'chu_tt': tri.TEN_TT.get(m['trang_thai'], m['trang_thai']).split(' (')[0], 'dan': ma in dan, 'toan_van': bool(m.get('toan_van')),
                   'dong': m['dong'][:60]})
    return ra


def tim(kho, db, khoa, bo=(), now=None):
    """Vấn đề khoa trong báo cáo hiện tại, bằng chứng của nó và bản phân tích đã lưu cho đúng dữ liệu đó. {'loi'} khi vấn đề không còn."""
    r = dieu_hanh.xem(kho, db, bo, now)
    x = next((y for y in r['van_de'] if y['khoa'] == khoa), None) if isinstance(khoa, str) else None
    if not x:
        return {'loi': 'Vấn đề này không còn trong báo cáo điều hành hiện tại (dữ liệu đã đổi hay vấn đề đã hết): làm mới báo cáo rồi chọn lại.'}
    theo, qh = nen = co_so(kho, db, bo)
    dung, lien = ho_so(x, nen)
    dau = dau_vet(theo, dung, x)
    luu = next((y for y in reversed(doc(kho)['ds']) if y['khoa'] == khoa and y['dau'] == dau), None)
    return {'x': x, 'theo': theo, 'dung': dung, 'lien': lien, 'dau': dau, 'luu': luu, 'du_lieu': r['du_lieu']}


def phan_tich_vd(kho, db, khoa, nghi, bo=(), ep=False, tran=TRAN_NGAY, now=None):
    """Phân tích sâu một vấn đề. Dữ liệu chưa đổi và đã có bản lưu thì trả bản đó, không gọi Claude (ep True: phân tích lại, vẫn tính trần). Hết trần
    gọi trong ngày thì từ chối, không gọi. nghi(lời) -> (câu trả lời, lỗi) là đầu não không công cụ."""
    now = now or time.time()
    t = tim(kho, db, khoa, bo, now)
    if 'loi' in t:
        return t
    if t['luu'] and not ep:
        return dict(t['luu'], luu=True, trang='hien_hanh', chu_trang=TEN_TRANG['hien_hanh'])
    if tran and da_goi(kho, now) + 1 > tran:
        return {'loi': 'Hôm nay đã gọi Claude %d lần cho phân tích quyết định, chạm trần %d lần (tran_phan_tich_qd trong cau-hinh.json). '
                       'Các bản đã lưu vẫn xem được.' % (da_goi(kho, now), tran)}
    kq = bang_chung(kho, t['theo'], t['dung'], t['lien'], t['x'])
    lo = loi(kq)
    goi = 0

    def hoi(chu):
        nonlocal goi
        goi += 1
        return nghi(chu)
    tra, l = hoi(lo)
    ket = doc_ket(tra)
    k = kiem(ket, kq['muc'], kq['tom'])
    if (tra or '').strip() and not k['hop_le'] and not (tran and da_goi(kho, now) + goi + 1 > tran):
        tra2, l2 = hoi(lo + '\n' + _sua(tra, k))
        if (tra2 or '').strip():
            tra, l, ket = tra2, l2, doc_ket(tra2)
            k = kiem(ket, kq['muc'], kq['tom'])
    with _khoa:
        c = doc(kho)
        if c.get('ngay') != _ngay_nay(now):
            c['ngay'], c['goi'] = _ngay_nay(now), 0
        c['goi'] += goi
        if not (tra or '').strip():
            _ghi(kho, c)
            return {'loi': 'Claude trên máy host không trả lời được (%s).' % (l or 'không có câu trả lời')}
        ra = {'id': 'qd-%d' % int(now * 1000), 'khoa': khoa, 'dau': t['dau'], 't': now, 'luc': tri._ngay(now), 'van_de': _gon(t['x']),
              'xac_minh': k['hop_le'], 'lan': goi, 'ket': ket if k['hop_le'] else None,
              'loi_kiem': [] if k['hop_le'] else sorted({re.sub(r'\d+', '…', y.split(': "')[0]) for y in k['loi']}),   # chỉ loại lỗi, không giữ chữ, số của Claude
              'bang_chung': _bang_chung_hien(kq['muc'], k['dan'] if k['hop_le'] else []),
              'nguon': tri.nguon(kq['muc'], k['dan']) if k['hop_le'] else [], 'du_lieu': t['du_lieu'], 'tham_khao': THAM_KHAO}
        c['ds'] = (c['ds'] + [ra])[-TOI_DA_LUU:]
        _ghi(kho, c)
    return dict(ra, luu=False, trang='hien_hanh', chu_trang=TEN_TRANG['hien_hanh'])


def _trang(kho, db, ban, bo, r, nho):
    """Bản phân tích đã lưu còn đúng dữ liệu hiện tại không. nho: {khoá vấn đề: dấu vết hiện tại} dùng lại trong một lần xem."""
    x = next((y for y in r['van_de'] if y['khoa'] == ban['khoa']), None)
    if not x:
        return 'khong_con'
    if ban['khoa'] not in nho:
        if '' not in nho:
            nho[''] = co_so(kho, db, bo)
        nho[ban['khoa']] = dau_vet(nho[''][0], ho_so(x, nho[''])[0], x)
    return 'hien_hanh' if nho[ban['khoa']] == ban['dau'] else 'du_lieu_doi'


def danh_sach(kho, db, bo=(), tran=TRAN_NGAY, now=None):
    """Các bản phân tích đã lưu, mới trước, kèm trạng thái so với dữ liệu hiện tại; và số lần gọi hôm nay so với trần."""
    r = dieu_hanh.xem(kho, db, bo, now)
    nho, ra = {}, []
    for b in reversed(doc(kho)['ds']):
        tr = _trang(kho, db, b, bo, r, nho)
        ra.append({'id': b['id'], 'luc': b['luc'], 'khoa': b['khoa'], 'van_de': b['van_de'], 'xac_minh': b['xac_minh'],
                   'so_pa': len((b.get('ket') or {}).get('phuong_an') or []), 'du_co_so': (b.get('ket') or {}).get('du_co_so'), 'trang': tr,
                   'chu_trang': TEN_TRANG[tr]})
    return {'ds': ra, 'goi': da_goi(kho, now), 'tran': tran, 'tham_khao': THAM_KHAO}


def xem(kho, db, ma, bo=(), now=None):
    """Một bản phân tích đã lưu, kèm trạng thái so với dữ liệu hiện tại."""
    b = next((y for y in doc(kho)['ds'] if y['id'] == ma), None) if isinstance(ma, str) else None
    if not b:
        return {'loi': 'Không có bản phân tích này.'}
    tr = _trang(kho, db, b, bo, dieu_hanh.xem(kho, db, bo, now), {})
    return dict(b, luu=True, trang=tr, chu_trang=TEN_TRANG[tr])


def moi_nhat(kho):
    """{khoá vấn đề: bản phân tích lưu gần nhất (id, lúc, đạt bước kiểm)} cho báo cáo điều hành hiện nút xem lại."""
    ra = {}
    for b in doc(kho)['ds']:
        ra[b['khoa']] = {'id': b['id'], 'luc': b['luc'], 'xac_minh': b['xac_minh']}
    return ra
