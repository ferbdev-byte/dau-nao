# -*- coding: utf-8 -*-
"""Diễn tập phân tích nhiều tài liệu Google Drive (thienkhu/phan_tich.py) trên một Drive mô phỏng: hợp đồng còn thiếu thông tin, so sánh nhiều
báo giá, thay đổi giá trong khoảng thời gian, danh sách vấn đề cần chú ý, quyền xét trước khi đọc, kết quả đầy đủ hay chưa đầy đủ.

    python cong-cu\\dien-tap-phan-tich.py [--thu-muc D:\\DienTapPhanTich] [--khong-ai]

Không gọi Google, không đụng kho thật: Drive mô phỏng dựng thẳng trong một kho mẫu ở thư mục riêng, sổ phiên bản ghi sau mỗi "lượt kéo" như phòng
Tài Liệu Drive ghi (thienkhu/phien_ban.py), sổ mục lục quét bằng thienkhu/tai_lieu.py. Máy chủ diễn tập chạy trong chính tiến trình này (như
cong-cu/dien-tap-tri-thuc.py), kho tri thức bật, hỏi qua POST /api/ask chế độ "Hỏi tài liệu Drive"; Claude chỉ viết phần nhận xét, máy kiểm từng câu.
--khong-ai: chỉ chạy phần máy lập, không dựng máy chủ, không gọi Claude. Kiểm thử tự động (tests/test_phan_tich.py) dùng chung dữ liệu mẫu này.

Drive mô phỏng (bàn An, bàn Binh; ngăn 1_DangLam, 2_ChoDuyet, 3_DaXong; thư mục đã duyệt 02_BaoCao_DaDuyet):
  Báo giá Minh Long BG-2026-118 (bàn An): ba phiên bản 10/11, 18/11, 18/11; bản 1 được chép vào ngăn đã duyệt 12/11; 19/11 sang Đã xong, đổi tên.
  Báo giá An Phát BG-2026-121 (bàn An): nằm ở Chờ duyệt từ 14/11.
  Báo giá Hòa Bình BG-2026-109 (bàn Binh): hiệu lực tới 15/11; 20/11 sửa giá nhôm (bản 2).
  Hợp đồng Minh Long HĐ-2026-031 (bàn An, bản nháp 20/11): thiếu ngày ký, khối lượng, thanh toán.
  Hợp đồng An Phát HĐ-2026-027 (đã duyệt 16/11): đủ mục. Hợp đồng Hòa Bình HĐ-2026-033 (bàn Binh, Chờ duyệt 21/11): ngày ký, thanh toán để trống.
  Báo cáo sản lượng T10 (đã duyệt), báo cáo sản lượng T11 tạm tính (bàn An, sửa 21/11). Bảng lương T11 (bàn An, Chờ duyệt từ 15/11): không bao
  giờ được đọc chữ. Lượt kéo thành công gần nhất 21/11 21:30; giờ diễn tập 22/11 09:00.
"""
import argparse
import importlib.util
import json
import os
import sys
import tempfile

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, 'van-phong'))
_sp = importlib.util.spec_from_file_location('dien_tap_tri_thuc', os.path.join(GOC, 'cong-cu', 'dien-tap-tri-thuc.py'))
dt = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(dt)
from thienkhu import phan_tich, phien_ban, tai_lieu  # noqa: E402

G = os.path.join('Luu-tru', '_Drive')
NOW = '2026-11-22 09:00'
KEO_CUOI = '2026-11-21 21:30'


def lam(ban, ngan, ten):
    return os.path.join(G, '01_LamViec_NhanSu', ban, ngan, ten)


def duyet(nhom, ten):
    return os.path.join(G, '02_BaoCao_DaDuyet', nhom, ten)


def _ma(x):
    return 'F' + x + '0' * (26 - len(x))


F = {x: _ma(x) for x in ('bgML', 'bgMLduyet', 'bgAP', 'bgHB', 'hdML', 'hdAP', 'hdHB', 'bc10', 'bc11', 'luong')}
BG_ML1, BG_ML2, BG_ML3 = lam('An', '1_DangLam', dt.TEN), lam('An', '2_ChoDuyet', dt.TEN), lam('An', '3_DaXong', dt.TEN_MOI)
BG_ML_DUYET = duyet('BaoGia', dt.TEN)
BG_AP = lam('An', '2_ChoDuyet', 'BG_AnPhat_2026-11-14.docx')
BG_HB = lam('Binh', '1_DangLam', 'BG_HoaBinh_2026-11-05.docx')
HD_ML = lam('An', '1_DangLam', 'HD_MinhLong_2026-11-20.docx')
HD_AP = duyet('HopDong', 'HD_AnPhat_HD-2026-027.docx')
HD_HB = lam('Binh', '2_ChoDuyet', 'HD_HoaBinh_2026-11-21.docx')
BC10 = duyet('BaoCao', 'Bao cao san luong T10.docx')
BC11 = lam('An', '1_DangLam', 'Bao cao san luong T11 tam tinh.docx')
LUONG1, LUONG2 = lam('An', '1_DangLam', 'Bang luong T11.docx'), lam('An', '2_ChoDuyet', 'Bang luong T11.docx')

DAU_AP = ['BÁO GIÁ THU MUA PHẾ LIỆU', 'Số: BG-2026-121', 'Kính gửi: Công ty TNHH Thép An Phát']
BG_AP_CHU = DAU_AP + ['Ngày báo giá: 14/11/2026', '1. Nhôm thanh: 53.000 đ/kg, khối lượng dự kiến 5.000 kg', '2. Đồng cáp: 210.000 đ/kg, khối lượng dự kiến 1.500 kg',
                      '3. Sắt vụn: 9.200 đ/kg, khối lượng dự kiến 40.000 kg', 'Tổng giá trị dự kiến: 948.000.000 đ', 'Hiệu lực báo giá: đến hết ngày 30/11/2026']
DAU_HB = ['BÁO GIÁ THU MUA PHẾ LIỆU', 'Số: BG-2026-109', 'Kính gửi: Công ty CP Phế liệu Hòa Bình']
BG_HB_1 = DAU_HB + ['Ngày báo giá: 05/11/2026', '1. Nhôm thanh: 58.000 đ/kg, khối lượng dự kiến 3.000 kg', '2. Đồng cáp: 218.000 đ/kg, khối lượng dự kiến 1.000 kg',
                    '3. Inox 304: 30.000 đ/kg, khối lượng dự kiến 2.000 kg', 'Tổng giá trị dự kiến: 452.000.000 đ', 'Hiệu lực báo giá: đến hết ngày 15/11/2026']
BG_HB_2 = [x.replace('58.000', '60.000').replace('452.000.000', '458.000.000') for x in BG_HB_1]
HD_AP_CHU = ['HỢP ĐỒNG MUA BÁN PHẾ LIỆU', 'Số: HĐ-2026-027', 'Ngày ký: 16/11/2026', 'Bên bán: Công ty TNHH Thép An Phát', 'Bên mua: Công ty Bảo Long Scrap',
             'Hàng hoá: nhôm thanh, đồng cáp, sắt vụn theo báo giá BG-2026-121', 'Khối lượng: 46.500 kg', 'Giá trị hợp đồng: 948.000.000 đ',
             'Thanh toán: chuyển khoản trong 7 ngày kể từ ngày nhận hàng', 'Giao hàng: tại bãi Bảo Long Scrap, trước ngày 10/12/2026']
HD_HB_CHU = ['HỢP ĐỒNG MUA BÁN PHẾ LIỆU', 'Số: HĐ-2026-033', 'Ngày ký: ....../....../2026', 'Bên bán: Công ty CP Phế liệu Hòa Bình',
             'Bên mua: Công ty Bảo Long Scrap', 'Khối lượng: 6.000 kg', 'Giá trị hợp đồng: 458.000.000 đ', 'Thanh toán: (chưa điền)', 'Giao hàng: tại kho bên bán']
BC11_1 = ['BÁO CÁO SẢN LƯỢNG THÁNG 11/2026 (tạm tính)', 'Sản lượng thu mua: 389 tấn', 'Doanh số mua vào: 4.120.000.000 đ', 'Người lập: phòng kinh doanh']
BC11_2 = [x.replace('389 tấn', '396 tấn').replace('4.120.000.000', '4.205.000.000') for x in BC11_1]


def _drive(rel):
    return '/'.join(rel.split(os.sep)[2:])


def dung(goc):
    """Dựng Drive mô phỏng trong goc\\Kho: các file như rclone kéo về, sổ phiên bản ghi sau từng lượt kéo, _so.json ghi lượt kéo thành công cuối,
    sổ mục lục đã quét. Trả về (kho, sổ mục lục)."""
    kho = os.path.join(goc, 'Kho')
    for b in ('An', 'Binh'):
        os.makedirs(os.path.join(kho, 'Nhan-vien', b), exist_ok=True)
    so_p = os.path.join(kho, G, '_so.json')
    os.makedirs(os.path.dirname(so_p), exist_ok=True)
    nguon = [{'ten': 'Cong ty/' + x, 'duong': 'Cong ty/' + x, 'noi': 'toi', 'dich': x} for x in ('01_LamViec_NhanSu', '02_BaoCao_DaDuyet')]
    with open(so_p, 'w', encoding='utf-8') as f:
        json.dump({'nguon': nguon}, f)
    lam_, duyet_ = {}, {}

    def viet(rel, dong, luc, them=False):
        dt.viet_docx(os.path.join(kho, rel), dong, dt.luc(luc), them=them)

    def chuyen(cu, moi):
        os.makedirs(os.path.dirname(os.path.join(kho, moi)), exist_ok=True)
        os.replace(os.path.join(kho, cu), os.path.join(kho, moi))

    def luot(luc):
        phien_ban.ghi(kho, {m: (r, _drive(r)) for m, r in lam_.items()}, dt.luc(luc), dich='01_LamViec_NhanSu')
        phien_ban.ghi(kho, {m: (r, _drive(r)) for m, r in duyet_.items()}, dt.luc(luc), dich='02_BaoCao_DaDuyet')

    viet(BG_HB, BG_HB_1, '2026-11-05 10:00')
    lam_[F['bgHB']] = BG_HB
    luot('2026-11-05 17:00')
    viet(BG_ML1, dt.BAN_1, '2026-11-10 15:20')
    viet(LUONG1, dt.LUONG, '2026-11-10 09:00')
    viet(BC10, dt.BAO_CAO, '2026-11-03 08:00')
    lam_.update({F['bgML']: BG_ML1, F['luong']: LUONG1})
    duyet_[F['bc10']] = BC10
    luot('2026-11-10 17:00')
    chuyen(BG_ML1, BG_ML2)
    lam_[F['bgML']] = BG_ML2
    luot('2026-11-11 09:00')
    viet(BG_ML_DUYET, dt.BAN_1, '2026-11-12 08:45', them=True)                    # người duyệt chép bản 1 sang ngăn đã duyệt
    duyet_[F['bgMLduyet']] = BG_ML_DUYET
    luot('2026-11-12 21:30')
    viet(BG_AP, BG_AP_CHU, '2026-11-14 10:00')
    lam_[F['bgAP']] = BG_AP
    luot('2026-11-14 17:00')
    chuyen(LUONG1, LUONG2)
    lam_[F['luong']] = LUONG2
    luot('2026-11-15 17:00')
    viet(HD_AP, HD_AP_CHU, '2026-11-16 15:00')
    duyet_[F['hdAP']] = HD_AP
    luot('2026-11-16 21:30')
    viet(BG_ML2, dt.BAN_2, '2026-11-18 09:30')
    luot('2026-11-18 12:00')
    viet(BG_ML2, dt.BAN_3, '2026-11-18 15:10')
    luot('2026-11-18 21:30')
    chuyen(BG_ML2, BG_ML3)
    lam_[F['bgML']] = BG_ML3
    luot('2026-11-19 21:30')
    viet(HD_ML, dt.HOP_DONG, '2026-11-20 10:00')
    viet(BG_HB, BG_HB_2, '2026-11-20 14:00')
    viet(BC11, BC11_1, '2026-11-20 09:00')
    lam_.update({F['hdML']: HD_ML, F['bc11']: BC11})
    luot('2026-11-20 21:30')
    viet(HD_HB, HD_HB_CHU, '2026-11-21 11:00')
    viet(BC11, BC11_2, '2026-11-21 16:00')
    lam_[F['hdHB']] = HD_HB
    luot(KEO_CUOI)
    with open(so_p, encoding='utf-8') as f:
        so = json.load(f)
    so.update(lan={'luc': dt.luc(KEO_CUOI), 'ma': 0, 'ngay': KEO_CUOI[:10]}, xong=dt.luc(KEO_CUOI))
    with open(so_p, 'w', encoding='utf-8') as f:
        json.dump(so, f)
    db = os.path.join(kho, '_DAU-NAO', 'Nhat-ky', 'muc-luc.db')
    tai_lieu.quet(kho, db)
    return kho, db


CAU = [('hop_dong', 'Hợp đồng nào còn thiếu thông tin?'),
       ('bao_gia', 'So sánh các báo giá đang có'),
       ('thay_doi', 'Tổng hợp thay đổi giá 7 ngày qua'),
       ('van_de', 'Những vấn đề nào cần quản lý chú ý?')]


def kiem_may(kq_theo):
    """Các điều phần máy lập phải đúng trên Drive mô phỏng: [(tên bước, đạt, chi tiết)]."""
    ra = []
    hd = {h['fid']: h for h in kq_theo['hop_dong']['hop_dong']}
    ra.append(('Hợp đồng Minh Long thiếu đúng ngày ký, khối lượng, thanh toán', hd.get(F['hdML'], {}).get('khong_thay') == ['Ngày ký', 'Khối lượng', 'Thanh toán'],
               hd.get(F['hdML'], {}).get('khong_thay')))
    ra.append(('Hợp đồng Hòa Bình: ngày ký, thanh toán còn để trống', [n for n, _d in hd.get(F['hdHB'], {}).get('trong', [])] == ['Ngày ký', 'Thanh toán'],
               hd.get(F['hdHB'], {}).get('trong')))
    ra.append(('Hợp đồng An Phát đủ mục', F['hdAP'] in hd and not hd[F['hdAP']]['trong'] and not hd[F['hdAP']]['khong_thay'], ''))
    ss = {s['hang']: s for s in kq_theo['bao_gia']['so_sanh']}
    nhom = ss.get('Nhôm thanh') or {}
    ra.append(('So sánh nhôm thanh: 3 báo giá, cao nhất 60.000, thấp nhất 53.000, chênh +13,2%',
               (nhom.get('so_bao_gia'), (nhom.get('cao') or [''])[0], (nhom.get('thap') or [''])[0], nhom.get('chenh')) == (3, '60.000', '53.000', '+13,2%'), nhom.get('chenh')))
    doi = {(d['fid'], d['moi']) for d in kq_theo['thay_doi']['doi_gia']}
    ra.append(('Thay đổi giá 7 ngày: Minh Long hai lần, Hòa Bình một lần, báo cáo T11 một lần',
               sorted(f for f, _m in doi) == sorted([F['bgML'], F['bgML'], F['bgHB'], F['bc11']]), sorted(doi)))
    vd = kq_theo['van_de']['van_de']
    chu_vd = '\n'.join(x['chu'] for x in vd)
    for ten, cum in (('vấn đề: hợp đồng thiếu thông tin', 'HD_MinhLong_2026-11-20.docx'), ('vấn đề: báo giá hết hiệu lực', 'đã hết hiệu lực'),
                     ('vấn đề: bản mới nhất khác bản đã duyệt', 'KHÁC bản đã duyệt'), ('vấn đề: chờ duyệt lâu', 'nằm ở ngăn Chờ duyệt từ'),
                     ('vấn đề: giá chênh giữa các báo giá', 'giá chênh +13,2%'.replace('+', ''))):
        ra.append((ten, cum in chu_vd, ''))
    ra.append(('mọi vấn đề có mã bằng chứng', all(x['ma'] for x in vd), ''))
    ra.append(('kết quả ghi ĐẦY ĐỦ', all(kq['day_du'] for kq in kq_theo.values()), [kq['ly_do'] for kq in kq_theo.values()]))
    tat_ca = '\n'.join(kq['chu'] for kq in kq_theo.values())
    ra.append(('nội dung bảng lương không bao giờ có trong kết quả', '8.550.000' not in tat_ca and '9.000.000' not in tat_ca, ''))
    return ra


def main():
    for d in (sys.stdout, sys.stderr):
        if not d.isatty():
            d.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description='Diễn tập phân tích nhiều tài liệu Drive trên Drive mô phỏng (xem đầu tệp).')
    ap.add_argument('--thu-muc', help='thư mục diễn tập (mặc định: thư mục tạm mới)')
    ap.add_argument('--khong-ai', action='store_true', help='chỉ phần máy lập, không gọi Claude')
    a = ap.parse_args()
    R = os.path.abspath(a.thu_muc) if a.thu_muc else tempfile.mkdtemp(prefix='dien-tap-phan-tich-')
    if os.path.isdir(R) and os.listdir(R):
        raise SystemExit('Thư mục diễn tập %s không trống.' % R)
    os.makedirs(R, exist_ok=True)
    kho, db = dung(R)
    print('Thư mục diễn tập:', R, flush=True)
    kq = {k: phan_tich.phan_tich(kho, db, c, now=dt.luc(NOW)) for k, c in CAU}
    for ten, dat, ct in kiem_may(kq):
        dt.buoc('[máy] ' + ten, dat, ct if not dat else '')
    binh = None
    cu = (tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_CHUNG)
    tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_CHUNG = (lambda: {'Binh': ['Hợp đồng']}), (lambda: ['02_BaoCao_DaDuyet'])
    try:
        binh = phan_tich.phan_tich(kho, db, 'Những vấn đề nào cần quản lý chú ý?', nguoi='Binh', now=dt.luc(NOW))
    finally:
        tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_CHUNG = cu
    cam = ('53.000', 'BG_AnPhat', 'Bang luong', '389 tấn', '396 tấn', F['bgML'], F['bgAP'], F['luong'], F['bc11'])
    dt.buoc('[máy] bàn Binh: không thấy báo giá An Phát, báo giá Minh Long đang làm, bảng lương, báo cáo T11 của bàn An',
            not [x for x in cam if x in binh['chu']], [x for x in cam if x in binh['chu']])
    with open(os.path.join(R, 'ket-qua-may.md'), 'w', encoding='utf-8') as f:
        f.write('\n\n'.join('## %s\n\n%s' % (c, kq[k]['chu']) for k, c in CAU) + '\n\n## Bàn Binh: vấn đề cần chú ý\n\n' + binh['chu'])
    if not a.khong_ai:
        claude = dt.tim_claude()
        if not claude:
            raise SystemExit('Chưa có Claude CLI.')
        _srv, httpd, goc = dt.may_chu_dien_tap(R, kho)
        tra = []
        try:
            for k, c in CAU:
                ma, j = dt.hoi_trang(goc, c)
                chu = j.get('answer') or j.get('error') or ''
                tra.append('## %s\n\n%s' % (c, chu))
                co_nx = 'NHẬN XÉT CỦA CLAUDE (đã qua bước kiểm của máy):' in chu
                tu_choi = 'Nhận xét của Claude không đạt bước kiểm của máy' in chu
                dt.buoc('[Claude] %s: trả lời, nhận xét đạt kiểm hay bị máy từ chối sạch' % c, ma == 200 and chu.startswith('PHÂN TÍCH NHIỀU TÀI LIỆU')
                        and (co_nx or tu_choi), 'có nhận xét' if co_nx else 'máy từ chối nhận xét' if tu_choi else chu[:200])
                print(chu[:1800], '\n', flush=True)
        finally:
            httpd.shutdown()
        with open(os.path.join(R, 'ket-qua-claude.md'), 'w', encoding='utf-8') as f:
            f.write('\n\n'.join(tra))
    dat = sum(1 for x in dt.KQ if x['dat'])
    print('\nKết quả: %d/%d bước đạt. Kết quả ghi ở %s' % (dat, len(dt.KQ), R))
    return 0 if dat == len(dt.KQ) else 1


if __name__ == '__main__':
    sys.exit(main())
