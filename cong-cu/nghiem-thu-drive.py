# -*- coding: utf-8 -*-
"""Nghiệm thu thí điểm Google Drive thật (bàn Cuong) trên Host, CHỈ ĐỌC: không gọi Google, không ghi gì vào kho, không đổi cấu hình.

    python cong-cu\\nghiem-thu-drive.py                 # giai đoạn 1: chỉ thư mục bàn (drive_chi_ban), 02_BaoCao_DaDuyet chưa được phép
    python cong-cu\\nghiem-thu-drive.py --co-02         # giai đoạn 2: người điều hành đã duyệt phạm vi 02_BaoCao_DaDuyet và chọn thêm thư mục này
    python cong-cu\\nghiem-thu-drive.py --claude        # thêm: hỏi Claude (không công cụ) như "Hỏi tài liệu Drive", không cần bật tri_thuc_hoi
    python cong-cu\\nghiem-thu-drive.py --mo-phong      # chạy cùng các bước trên một Drive mô phỏng (thư mục tạm), để xem kết quả mong đợi

Hai loại kiểm khác nhau, báo riêng, không suy cái này ra cái kia:
  A. Lịch sử phiên bản của CÙNG MỘT file (một File ID): Host ghi sổ theo File ID, mỗi lần nội dung đổi chép thêm một bản. Bằng chứng trực tiếp.
  B. Quan hệ giữa HAI file khác nhau: bản sao đã duyệt trong 02 có File ID riêng. Host không biết nó được sao từ file nào (rclone không cho
     biết điều đó); Host chỉ nối hai file khi nội dung trùng hệt (SHA-256 của file hay của phần chữ) với một phiên bản của file gốc. Bản sao bị
     sửa dù một ký tự thì không nối được; hai file độc lập mà trùng hệt nội dung thì vẫn bị nối. Bản sao "đã duyệt" chỉ vì nằm trong 02.
     Nhóm B chỉ kiểm khi chạy với --co-02; không có --co-02 thì B là CHƯA TỚI, không bao giờ ĐẠT.

Kịch bản (mọi người làm trên Google Drive như thường ngày; Host tự kéo mỗi 15 phút trong giờ làm, hay bấm "Kéo về ngay" ở toà Tài Liệu Drive):
  Giai đoạn 1, chỉ thư mục bàn Cuong:
  1. Cuong tạo Google Docs "BG_NGHIEM-THU_01" trong 01_LamViec_NhanSu/Cuong/1_DangLam với nội dung MAU_100 (bên dưới). Chờ một lượt kéo.
  2. Người duyệt tạo bản sao file đó vào chỗ riêng của mình (ví dụ Drive của tôi), NGOÀI 01_LamViec_NhanSu và 02_BaoCao_DaDuyet; không sửa bản sao.
  3. Cuong sửa file của mình thành MAU_120 (10.000 → 12.000 đ/kg, 100.000.000 → 120.000.000 đ). Chờ một lượt kéo.
  4. Chạy công cụ (không --co-02): nhóm A ĐẠT, nhóm B CHƯA TỚI.
  Giai đoạn 2, chỉ sau khi người điều hành duyệt phạm vi 02 và chọn thêm 02:
  5. Người duyệt chuyển bản sao (bản 100 triệu) vào 02_BaoCao_DaDuyet/BaoGia, không sửa. Chờ một lượt kéo.
  6. Chạy công cụ với --co-02: nhóm A và nhóm B ĐẠT.
Mỗi bước in ĐẠT / CHƯA ĐẠT / CHƯA TỚI (chưa làm bước đó). Mã thoát 0 khi mọi bước đã tới đều đạt. Không có thông tin nhạy cảm nào trong báo giá mẫu.
"""
import argparse
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, 'van-phong'))
from thienkhu import drive_nhac, phan_tich, phien_ban, tai_lieu, tri_thuc  # noqa: E402

TEN = 'BG_NGHIEM-THU_01'
MAU_100 = ['BÁO GIÁ MẪU NGHIỆM THU (dữ liệu thử, không phải giao dịch thật)', 'Số: BG-NGHIEM-THU-01', 'Kính gửi: Khách hàng mẫu',
           'Ngày báo giá: 22/11/2026', '1. Sắt vụn mẫu: 10.000 đ/kg, khối lượng 10.000 kg', 'Tổng giá trị: 100.000.000 đ']
MAU_120 = [x.replace('10.000 đ/kg', '12.000 đ/kg').replace('100.000.000', '120.000.000') for x in MAU_100]
KHAC = ['BÁO GIÁ MẪU NGHIỆM THU KHÁC (dữ liệu thử, không phải giao dịch thật)', 'Số: BG-NGHIEM-THU-02', 'Kính gửi: Khách hàng mẫu khác',
        'Ngày báo giá: 22/11/2026', '1. Nhôm vụn mẫu: 20.000 đ/kg, khối lượng 5.000 kg', 'Tổng giá trị: 100.000.000 đ']   # chỉ dùng ở mô phỏng
LAM, DUYET = drive_nhac.LAM, drive_nhac.DUYET
KQ = []

A1 = 'A1: phiên bản đầu của file gốc (một File ID trong thư mục bàn) là báo giá 100 triệu'
A2 = 'A2: Host ghi nhận bản sửa 120 triệu của CÙNG File ID đó và giữ nguyên bản 100 triệu'
A3 = 'A3: bản 120 triệu không mang trạng thái đã duyệt (file trong 01 không bao giờ là đã duyệt; bước này không kiểm bản sao)'
A4 = 'A4: kho tri thức có bằng chứng bản mới nhất 120 triệu của File ID gốc, kèm nguồn và số phiên bản'
B1 = 'B1: có bản sao trong 02 mang File ID KHÁC, nội dung trùng hệt một phiên bản 100 triệu của file gốc'
B2 = 'B2: kho tri thức có bằng chứng bản đã duyệt 100 triệu của ĐÚNG File ID bản sao'
B3 = 'B3: phân tích thấy bản mới nhất của file gốc KHÁC bản đã duyệt, bằng chứng trỏ đúng hai File ID'
DAU_A = '\nA. LỊCH SỬ PHIÊN BẢN CỦA CÙNG MỘT FILE (một File ID; Host ghi sổ theo File ID, mỗi lần nội dung đổi chép thêm một bản)'
DAU_B = ('\nB. QUAN HỆ GIỮA HAI FILE KHÁC NHAU (bản gốc và bản sao đã duyệt có hai File ID; Host không biết bản sao được sao từ đâu, '
         'chỉ nối khi nội dung trùng hệt)')


def buoc(ten, tt, ct=''):
    KQ.append((ten, tt))
    print('%-10s %s%s' % ({'dat': 'ĐẠT', 'khong': 'CHƯA ĐẠT', 'chua': 'CHƯA TỚI'}[tt], ten, ('  | ' + str(ct)[:300]) if ct else ''), flush=True)


def _con_lai(ds, ly):
    for t in ds:
        buoc(t, 'chua', ly)


def _ten_gon(s):
    return ''.join(tai_lieu.chuan(s).split()).replace('_', '').replace('-', '')


def _hop_le(ng, chi_ban, co_02):
    """Một thư mục đã chọn có nằm trong phạm vi giai đoạn này không: thư mục bàn kéo theo mã (bàn thuộc drive_chi_ban), hay 02_BaoCao_DaDuyet khi
    đã được phép (--co-02). Mọi lựa chọn khác (cả thư mục 01_LamViec_NhanSu, cả "Công ty", lựa chọn cũ) là ngoài phạm vi."""
    if not isinstance(ng, dict):
        return False
    if ng.get('noi') == 'ma':
        return ng.get('con') in chi_ban and drive_nhac._gon(ng.get('dich') or '') == drive_nhac._gon(LAM)
    if drive_nhac.la_duyet(ng.get('duong') or ng.get('dich') or ''):
        return co_02
    return False


def _vung(d):
    p = d.split('/')
    return '/'.join(p[:2]) if p[0] == LAM else p[0]


def kiem(kho, nghi=None, chi_ban=None, co_02=False):
    """Chạy các bước, in từng bước. Trả về [(tên bước, 'dat' | 'khong' | 'chua')]."""
    del KQ[:]
    db = os.path.join(kho, '_DAU-NAO', 'Nhat-ky', 'muc-luc.db')
    so = phien_ban.doc(kho)['tep']
    if chi_ban is None:
        try:
            with open(os.path.join(kho, '_DAU-NAO', 'cau-hinh.json'), encoding='utf-8-sig') as f:
                chi_ban = json.load(f).get('drive_chi_ban') or []
        except (OSError, ValueError, AttributeError):
            chi_ban = []
    print('Phạm vi giai đoạn này: %s%s' % (('thư mục bàn ' + ', '.join(chi_ban)) if chi_ban else 'CHƯA đặt drive_chi_ban',
                                           ' và 02_BaoCao_DaDuyet' if co_02 else '; 02_BaoCao_DaDuyet chưa được phép'), flush=True)
    dl = tri_thuc.du_lieu(kho)
    buoc('P1: có lượt kéo Drive thành công trọn', 'dat' if dl['xong'] else 'chua', tri_thuc.chu_du_lieu(kho)[:160])
    # P2: thư mục đã chọn (sổ phòng Tài Liệu Drive): chỉ thư mục bàn thí điểm, và 02 khi đã được phép
    try:
        with open(os.path.join(kho, tai_lieu.LUU_TRU, tai_lieu.DRIVE_GOC, tai_lieu.DRIVE_SO), encoding='utf-8') as f:
            nguon = json.load(f).get('nguon') or []
    except (OSError, ValueError, AttributeError):
        nguon = []
    sai = ['%s:%s' % (n.get('noi'), n.get('con') or n.get('duong') or n.get('ten')) if isinstance(n, dict) else repr(n)
           for n in nguon if not _hop_le(n, chi_ban, co_02)]
    buoc('P2: thư mục Drive đã chọn chỉ nằm trong phạm vi giai đoạn này', 'chua' if not nguon else 'khong' if sai or not chi_ban else 'dat',
         ('ngoài phạm vi: %s' % sai) if sai else 'chưa chọn thư mục nào' if not nguon else 'chưa đặt drive_chi_ban' if not chi_ban
         else '%d thư mục đã chọn' % len(nguon))
    # P3: mọi chỗ của mọi phiên bản trong sổ nằm trong phạm vi giai đoạn này

    def trong(d):
        p = d.split('/')
        if p[0] == LAM:
            return len(p) > 2 and p[1] in chi_ban
        return p[0] == DUYET and co_02
    ngoai = sorted({_vung(o['drive']) for t in so.values() for v in t['ban'] for o in v['o'] if not trong(o['drive'])})
    dem = {}
    for t in so.values():
        if t['ban']:
            k = _vung(t['ban'][-1]['o'][-1]['drive'])
            dem[k] = dem.get(k, 0) + 1
    buoc('P3: sổ phiên bản chỉ có tài liệu trong phạm vi giai đoạn này', 'chua' if not so else 'khong' if ngoai or not chi_ban else 'dat',
         ('ngoài phạm vi: %s | ' % ngoai if ngoai else 'chưa đặt drive_chi_ban | ' if not chi_ban else '')
         + '; '.join('%s: %d tài liệu' % kv for kv in sorted(dem.items())))

    print(DAU_A, flush=True)
    ten = _ten_gon(TEN)
    cung_ten = [(ma, t) for ma, t in so.items() if t['ban'] and ten in _ten_gon(t['ban'][-1]['ten'] or '')]
    lam = [(ma, t) for ma, t in cung_ten if t['ban'][-1]['o'][-1]['drive'].startswith(LAM + '/')]
    duyet = [(ma, t) for ma, t in cung_ten if t['ban'][-1]['o'][-1]['drive'].startswith(DUYET + '/')]
    if len(lam) != 1:
        buoc(A1, 'khong' if lam else 'chua', ('có %d file tên %s trong thư mục bàn (File ID %s): cần đúng một file gốc'
                                             % (len(lam), TEN, ', '.join(m for m, _ in lam))) if lam else 'chưa thấy %s trong thư mục bàn' % TEN)
        _con_lai([A2, A3, A4], 'chưa có đúng một file gốc')
        print(DAU_B, flush=True)
        _con_lai([B1, B2, B3], 'chưa có đúng một file gốc' if co_02 else 'chưa bổ sung 02_BaoCao_DaDuyet (chạy với --co-02 sau khi duyệt phạm vi 02)')
        return list(KQ)
    ma, t = lam[0]
    vs = tri_thuc._ban_so({'tep': so}, ma)
    chu = [phien_ban.doc_dong(os.path.join(kho, v['tep'])) if phien_ban.ban_dung(kho, v) else None for v in vs]
    co100 = [i for i, c in enumerate(chu) if c and any('100.000.000' in d for d in c)]
    co120 = [i for i, c in enumerate(chu) if c and any('120.000.000' in d for d in c)]
    buoc(A1, 'dat' if co100 and co100[0] == 0 else 'khong', 'File ID gốc %s, %d phiên bản, ngăn %s' % (ma, len(vs), vs[0]['o'][0]['tt']))
    muc = tri_thuc.bang_chung(kho, db, 'Báo giá nghiệm thu mới nhất và bản đã duyệt')       # máy dựng, không gọi Claude
    if not co120:
        _con_lai([A2, A3, A4], 'chưa thấy phiên bản 120 triệu')
    else:
        giu = co100 and co100[0] < co120[0] and phien_ban.ban_dung(kho, vs[co100[0]])
        buoc(A2, 'dat' if giu and vs[-1]['hien_tai'] and co120[-1] == len(vs) - 1 else 'khong',
             'File ID %s: phiên bản %d/%d là 120 triệu, phiên bản %d/%d (100 triệu) còn nguyên' % (
                 ma, co120[-1] + 1, len(vs), (co100[0] + 1) if co100 else 0, len(vs)))
        tt120 = tri_thuc._tt_hien(t, vs)
        buoc(A3, 'dat' if tt120 != 'da-duyet' else 'khong', 'trạng thái hiện tại: %s' % tri_thuc.TEN_TT.get(tt120, tt120))
        moi = [m for m in muc if m['fid'] == ma and m['hien_tai'] and any('120.000.000' in d for d in m['dong'])]
        buoc(A4, 'dat' if moi else 'khong', ' || '.join(tri_thuc.nguon(muc, [m['ma'] for m in moi[:1]])) if moi
             else 'không có bằng chứng bản mới nhất của File ID %s' % ma)

    print(DAU_B, flush=True)
    pt = None
    if not co_02:
        _con_lai([B1, B2, B3], 'chưa bổ sung 02_BaoCao_DaDuyet (chạy với --co-02 sau khi duyệt phạm vi 02)')
    elif not duyet:
        buoc(B1, 'chua', 'chưa thấy file tên %s trong 02_BaoCao_DaDuyet' % TEN)
        _con_lai([B2, B3], 'phụ thuộc B1')
    else:
        khoa_a = {}                                       # khoá nội dung -> phiên bản của file gốc (theo File ID gốc)
        for v in vs:
            for k in tri_thuc._khoa_nd(v):
                khoa_a.setdefault(k, v)
        hop = []
        for md, _td in duyet:
            for w in tri_thuc._ban_so({'tep': so}, md):
                trung = [k for k in tri_thuc._khoa_nd(w) if k in khoa_a]
                if md != ma and w['duyet_luc'] is not None and trung:
                    hop.append((md, khoa_a[trung[0]], trung[0][0]))
                    break
        if not hop:
            buoc(B1, 'khong', 'thấy %d file tên %s trong 02 (File ID %s) nhưng không file nào trùng hệt nội dung một phiên bản của File ID gốc %s: '
                 'không nối được (bản sao đã bị sửa, hay không sao từ file gốc)' % (len(duyet), TEN, ', '.join(m for m, _ in duyet), ma))
            _con_lai([B2, B3], 'phụ thuộc B1')
        else:
            md, va, kieu = hop[0]
            i = next(j for j, v in enumerate(vs) if v is va)
            buoc(B1, 'dat' if i in co100 else 'khong', 'File ID gốc %s ≠ File ID bản sao %s; bản sao trùng %s với phiên bản %d/%d của file gốc%s%s; '
                 'nối theo nội dung, Host không biết nguồn gốc bản sao' % (
                     ma, md, 'SHA-256 cả file' if kieu == 'sha' else 'SHA-256 phần chữ', i + 1, len(vs),
                     '' if i in co100 else ' (phiên bản đó không phải 100 triệu)', ('; %d file trong 02 khớp' % len(hop)) if len(hop) > 1 else ''))
            if i not in co100:
                _con_lai([B2, B3], 'phụ thuộc B1')
            else:
                da = [m for m in muc if m['fid'] == md and m['trang_thai'] == 'da-duyet' and any('100.000.000' in d for d in m['dong'])]
                buoc(B2, 'dat' if da else 'khong', ' || '.join(tri_thuc.nguon(muc, [m['ma'] for m in da[:1]])) if da
                     else 'không có bằng chứng đã duyệt của File ID %s' % md)
                if not co120:
                    buoc(B3, 'chua', 'chưa thấy phiên bản 120 triệu')
                else:
                    pt = phan_tich.phan_tich(kho, db, 'Những vấn đề nào cần quản lý chú ý?')
                    fid = {m['ma']: m['fid'] for m in pt['muc']}
                    khac = [x for x in pt['van_de'] if 'KHÁC bản đã duyệt' in x['chu'] and '100.000.000 → 120.000.000' in x['chu']
                            and {ma, md} <= {fid.get(c) for c in x['ma']}]
                    buoc(B3, 'dat' if khac else 'khong', khac[0]['chu'][:200] if khac else pt['chu'][:200])
    if not nghi or not co120:
        return list(KQ)
    print('\nC. CLAUDE (không công cụ; câu trả lời qua bước kiểm của máy)', flush=True)
    b_ok = all(tt == 'dat' for tb, tt in KQ if tb in (B1, B2)) and any(tb == B1 for tb, _ in KQ)
    for so_c, cau, phai, can_02 in (('C1', 'Báo giá nghiệm thu mới nhất là bao nhiêu?', ('120.000.000',), False),
                                    ('C2', 'Báo giá nghiệm thu: bản đầu và bản mới nhất khác nhau thế nào?', ('100.000.000', '120.000.000'), False),
                                    ('C3', 'Báo giá nghiệm thu đã duyệt là bao nhiêu?', ('100.000.000',), True)):
        ten_c = '%s: Claude trả lời "%s"' % (so_c, cau)
        if can_02 and not b_ok:
            buoc(ten_c, 'chua', 'phụ thuộc B1, B2 (bản đã duyệt)')
            continue
        r = tri_thuc.hoi(kho, db, cau, nghi)
        dat = r['xac_minh'] and all(x in r['tra_loi'] for x in phai) and (not can_02 or any(DUYET in x for x in r['nguon']))
        buoc(ten_c, 'dat' if dat else 'khong', (r['tra_loi'] or r['loi'])[:260] + ' | nguồn: ' + ' || '.join(r['nguon'])[:300])
    pt = pt or phan_tich.phan_tich(kho, db, 'Những vấn đề nào cần quản lý chú ý?')
    nx = phan_tich.nhan_xet('Những vấn đề nào cần quản lý chú ý?', pt, nghi)
    buoc('C4: Claude tổng hợp nhiều tài liệu (nhận xét qua bước kiểm của máy)', 'dat' if nx and nx['xac_minh'] else 'khong', (nx or {}).get('tra_loi', '')[:300])
    return list(KQ)


def nghi_claude():
    """Đầu não không công cụ, như Hỏi tài liệu Drive của máy chủ (cùng cờ, cùng model): chỉ nghĩ trên chữ đưa vào."""
    from thienkhu.may_chu import nen
    cwd = tempfile.mkdtemp(prefix='nghiem-thu-claude-')

    def nghi(loi):
        try:
            r = subprocess.run([nen.CLAUDE, '-p'] + list(nen.KHONG_CONG_CU) + list(nen.ASK_MODEL), input=loi.encode('utf-8'), cwd=cwd,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        except subprocess.TimeoutExpired:
            return '', 'quá giờ'
        return r.stdout.decode('utf-8', 'replace').strip(), '' if r.returncode == 0 else r.stderr.decode('utf-8', 'replace')[-300:]
    return nghi


def mo_phong(goc, co_02=False, ban_sao='giong', khac=False):
    """Drive mô phỏng của kịch bản. Giai đoạn 1: hai lượt kéo thư mục bàn Cuong theo mã (tạo 100 triệu, sửa thành 120 triệu); bản sao của người
    duyệt nằm ngoài phạm vi kéo. co_02: thêm giai đoạn 2, chọn thêm 02 và một lượt kéo có bản sao trong 02/BaoGia.
    ban_sao: 'giong' (sao từ bản 100 triệu: khác byte, cùng chữ, như Google xuất lại), 'sua' (người duyệt sửa một dòng), None (không có bản sao).
    khac: thêm một báo giá đã duyệt KHÁC trong 02, cũng 100.000.000 đ, không sao từ file gốc."""
    sp = importlib.util.spec_from_file_location('dien_tap_tri_thuc', os.path.join(GOC, 'cong-cu', 'dien-tap-tri-thuc.py'))
    dt = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(dt)
    kho = os.path.join(goc, 'Kho')
    os.makedirs(os.path.join(kho, 'Nhan-vien', 'Cuong'))
    g = os.path.join('Luu-tru', '_Drive')
    so_p = os.path.join(kho, g, '_so.json')
    os.makedirs(os.path.dirname(so_p))
    lam = os.path.join(g, LAM, 'Cuong', '1_DangLam', TEN + '.docx')
    duyet = os.path.join(g, DUYET, 'BaoGia', 'Bản sao của ' + TEN + '.docx')
    khac_p = os.path.join(g, DUYET, 'BaoGia', 'BG_NGHIEM-THU_KHAC.docx')
    fl, fd, fk = 'F' + 'nghiemthu' + '0' * 17, 'F' + 'nghiemthuduyet' + '0' * 12, 'F' + 'nghiemthukhac' + '0' * 13
    nguon = [{'ten': 'Cuong', 'duong': '', 'noi': 'ma', 'dich': LAM, 'con': 'Cuong', 'folder_id': 'F' + 'bancuong' + '0' * 18}]

    def keo(luc, ds, dich):
        phien_ban.ghi(kho, {m: (r, '/'.join(r.split(os.sep)[2:])) for m, r in ds.items()}, dt.luc(luc), dich=dich)
    dt.viet_docx(os.path.join(kho, lam), MAU_100, dt.luc('2026-11-22 09:40'))
    keo('2026-11-22 09:45', {fl: lam}, LAM + '/Cuong')
    dt.viet_docx(os.path.join(kho, lam), MAU_120, dt.luc('2026-11-22 10:05'))
    keo('2026-11-22 10:15', {fl: lam}, LAM + '/Cuong')
    xong = '2026-11-22 10:15'
    if co_02:
        ds = {}
        if ban_sao:
            sua = MAU_100[:2] + ['Kính gửi: Khách hàng mẫu (người duyệt sửa)'] + MAU_100[3:]
            dt.viet_docx(os.path.join(kho, duyet), MAU_100 if ban_sao == 'giong' else sua, dt.luc('2026-11-22 10:20'), them=True)
            ds[fd] = duyet
        if khac:
            dt.viet_docx(os.path.join(kho, khac_p), KHAC, dt.luc('2026-11-22 10:20'))
            ds[fk] = khac_p
        keo('2026-11-22 10:30', {fl: lam}, LAM + '/Cuong')
        keo('2026-11-22 10:30', ds, DUYET)
        nguon.append({'ten': DUYET, 'duong': DUYET, 'noi': 'chia-se', 'dich': DUYET})
        xong = '2026-11-22 10:30'
    with open(so_p, 'w', encoding='utf-8') as f:
        json.dump({'nguon': nguon, 'lan': {'luc': dt.luc(xong), 'ma': 0, 'ngay': '2026-11-22'}, 'xong': dt.luc(xong)}, f)
    tai_lieu.quet(kho, os.path.join(kho, '_DAU-NAO', 'Nhat-ky', 'muc-luc.db'))
    return kho


def main():
    for d in (sys.stdout, sys.stderr):
        if not d.isatty():
            d.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description='Nghiệm thu thí điểm Drive thật, chỉ đọc (xem đầu tệp).')
    ap.add_argument('--kho', default=r'C:\Kho')
    ap.add_argument('--co-02', action='store_true', help='giai đoạn 2: phạm vi 02_BaoCao_DaDuyet đã được duyệt và đã chọn thêm (kiểm nhóm B)')
    ap.add_argument('--claude', action='store_true', help='hỏi Claude không công cụ (nhóm C)')
    ap.add_argument('--mo-phong', action='store_true', help='chạy trên Drive mô phỏng trong thư mục tạm')
    a = ap.parse_args()
    kho = mo_phong(tempfile.mkdtemp(prefix='nghiem-thu-mo-phong-'), co_02=a.co_02) if a.mo_phong else a.kho
    print('Kho:', kho, '(mô phỏng)' if a.mo_phong else '(thật, chỉ đọc)', flush=True)
    kq = kiem(kho, nghi_claude() if a.claude else None, chi_ban=['Cuong'] if a.mo_phong else None, co_02=a.co_02)
    toi = [x for x in kq if x[1] != 'chua']
    print('\nĐã tới %d/%d bước, đạt %d.' % (len(toi), len(kq), sum(1 for x in toi if x[1] == 'dat')))
    if not a.co_02:
        print('Nhóm B (quan hệ giữa bản gốc và bản sao đã duyệt, hai File ID) CHƯA kiểm: chờ người điều hành duyệt phạm vi 02, rồi chạy với --co-02.')
    return 0 if all(x[1] == 'dat' for x in toi) else 1


if __name__ == '__main__':
    sys.exit(main())
