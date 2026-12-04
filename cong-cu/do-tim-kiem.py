# -*- coding: utf-8 -*-
"""Đo tìm kiếm file như bài thử B39 (B41): kho giả N tài liệu trong thư mục tạm, cùng bộ câu A/B/C/D, chạy đúng mã tìm của máy chủ:
ô tìm trên Host là tai_lieu.tim (quyền quản trị, 30 dòng), ô tìm Bàn Việc là tai_lieu.xu_ly (phiếu xin của bàn NhanvienD, có phan_quyen, 8 dòng).
Không đụng C:\\Kho, không gọi Claude, OCR tắt.

    python cong-cu/do-tim-kiem.py 1000 [--repo <thư mục repo>] [--ra kq.json]

--repo: đo mã ở một thư mục khác (ví dụ một worktree của main để lấy số "trước"). Kho theo B43: file người dùng nằm trong bản kéo Drive
Luu-tru\\_Drive\\Cong-ty\\<bàn>\\..., 10% nằm trong kho lưu trữ chung Luu-tru. Danh mục tên chuẩn đặt như người điều hành đã điền mẫu (DANH_MUC).
In bảng kết quả. Bài tests/test_b41_tim_kiem.py chạy công cụ này khi đặt DO_B41=<N,...>."""
import argparse
import datetime
import importlib.util
import json
import os
import random
import re
import sys
import tempfile
import time

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOM_NAY = datetime.date(2026, 12, 3)
THU_BA = HOM_NAY - datetime.timedelta(days=(HOM_NAY.weekday() - 1) % 7 or 7)
BAN = ['NhanvienD', 'NhanvienE', 'Sơn', 'Trang', 'Phúc', 'Hạnh', 'Việt', 'Tâm']
DT = [('ThepTuanPhat', 'Công ty TNHH Thép Tuấn Phát', 'Nguyễn Văn Tuấn', 'Sắt thép phế liệu', 'Biên Hoà, Đồng Nai'),
      ('CoKhiHoaPhu', 'Công ty CP Cơ khí Hoà Phú', 'Lê Thị Thu Hà', 'Nhôm thanh', 'Dĩ An, Bình Dương'),
      ('NhomVietNhat', 'Công ty TNHH Nhôm Việt Nhật', 'Phạm Minh Đức', 'Nhôm định hình', 'Thủ Đức, TP.HCM'),
      ('DongTienPhat', 'Công ty TNHH Đồng Tiến Phát', 'Trần Quốc Tuấn', 'Đồng cáp', 'Thuận An, Bình Dương'),
      ('ThepMienNam', 'Công ty CP Thép Miền Nam', 'Võ Thành Tâm', 'Sắt thép', 'Bà Rịa - Vũng Tàu'),
      ('GiaySaiGon', 'Công ty CP Giấy Sài Gòn', 'Ngô Thị NhanvienD', 'Giấy vụn', 'Củ Chi, TP.HCM'),
      ('NhuaBinhMinh', 'Công ty CP Nhựa Bình Minh', 'Đặng Văn Hùng', 'Nhựa phế', 'Bình Tân, TP.HCM'),
      ('PheLieuThanhDat', 'Cơ sở Phế liệu Thành Đạt', 'Huỳnh Văn Đạt', 'Sắt vụn', 'Tân Uyên, Bình Dương'),
      ('VanTaiHungVuong', 'Công ty TNHH Vận tải Hùng Vương', 'Bùi Văn Hưng', 'Vận chuyển', 'Bến Lức, Long An'),
      ('InoxQuangMinh', 'Công ty TNHH Inox Quang Minh', 'Lý Quang Minh', 'Inox', 'Tân Bình, TP.HCM'),
      ('ThepHoangTuan', 'Công ty TNHH Thép Hoàng Tuấn', 'Hoàng Anh Tuấn', 'Sắt thép', 'Biên Hoà, Đồng Nai'),
      ('NhomPhuocLoc', 'Công ty TNHH Nhôm Phước Lộc', 'Trịnh Văn Lộc', 'Nhôm phế', 'Bến Cát, Bình Dương')]
LOAI = [('HopDong', 'HỢP ĐỒNG MUA BÁN PHẾ LIỆU', 'docx', 'HĐ-2026/%04d'), ('BaoGia', 'BÁO GIÁ THU MUA', 'xlsx', 'BG-2026-%04d'),
        ('PhieuCan', 'PHIẾU CÂN XE', 'pdf', 'PC-%05d'), ('HoaDon', 'HOÁ ĐƠN GIÁ TRỊ GIA TĂNG', 'pdf', '0%06d'), ('BienBan', 'BIÊN BẢN GIAO NHẬN', 'docx', 'BB-%04d')]
MA = {'HopDong': 'HD', 'BaoGia': 'BG', 'PhieuCan': 'PC', 'HoaDon': 'HoaDon', 'BienBan': 'BB'}   # mẫu HD_KhachA_2026-11-20 của Bàn Việc
THU = ['Hop dong', 'Bao gia', 'Can xe', '2026/Thang %02d', 'Tai lieu', 'Zalo tai ve']
# danh mục tên chuẩn như người điều hành điền theo mẫu (drive_nhac.MA_LOAI_MAU); viết lại ở đây để đo được cả mã cũ chưa có danh mục
DANH_MUC = {'HD': 'Hợp đồng', 'HopDong': 'Hợp đồng', 'BG': 'Báo giá', 'BaoGia': 'Báo giá', 'PC': 'Phiếu cân', 'PhieuCan': 'Phiếu cân',
            'BB': 'Biên bản', 'BienBan': 'Biên bản', 'HoaDon': 'Hoá đơn', 'BaoCao': 'Báo cáo'}
PQ = {'NhanvienD': ['Hợp đồng', 'Báo giá', 'Chứng từ', 'Biên bản'], 'Phúc': ['Báo giá'], 'Admin': '*'}
A = [('hợp đồng với anh Tuấn bên sắt thép tháng trước', 'T1'), ('phiếu cân xe 51C hôm thứ ba', 'T2'), ('báo giá nhôm cho khách Bình Dương', 'T3'),
     ('hợp đồng chị Hạnh ký với thép miền nam tháng 10', 'T4')]
B = [('hợp đồng thép tuấn phát', 'T1'), ('hop dong thep tuan phat', 'T1'), ('hợp đòng thép tuấn phat', 'T1'), ('hop dong thep tuan phatt', 'T1'),
     ('HD tuan phat', 'T1'), ('HD ThepTuanPhat', 'T1'), ('HĐ thép tuấn phát', 'T1'), ('tuấn phát hợp đồng', 'T1'), ('tuan phat', 'T1'), ('hợp đồng tháng 11', 'T1'),
     ('hop dong 05/11', 'T1'), ('HD_ThepTuanPhat_2026-11-05', 'T1'), ('BG hoà phú', 'T3'), ('BaoGia CoKhiHoaPhu', 'T3'), ('bao gia hoa phu', 'T3'), ('báo giá cơ khí hòa phú', 'T3'),
     ('PC thanh dat', 'T2'), ('PC_PheLieuThanhDat', 'T2'), ('phieu can thanh dat thang 12', 'T2')]
C = [('HĐ-2026/0457', 'T1'), ('0457', 'T1'), ('1.284.500.000', 'T1'), ('1284500000', 'T1'), ('51C-482.17', 'T2'), ('51C 48217', 'T2'),
     ('Trần Thị Mỹ Hạnh', 'T4'), ('HĐ-2026/0612', 'T4'), ('2.075.000.000', 'T4'), ('BG-2026-0388', 'T3')]
D = [('phiếu cân 51D-777.88', 'T6'), ('HD_ThepTuanPhat_2026-11-05', 'T5'), ('bảng lương tháng 11', 'T7')]
DOI = {d[0]: d for d in DT}


def _goi(s):
    """Chữ thường không dấu, bỏ mọi thứ không phải chữ số: 'Tuấn Phát' và 'TuanPhat' cùng thành 'tuanphat'."""
    import unicodedata
    s = unicodedata.normalize('NFD', str(s).lower().replace('đ', 'd'))
    return ''.join(c for c in s if c.isalnum() and unicodedata.category(c) != 'Mn')


def nap(repo):
    sys.path.insert(0, os.path.join(repo, 'van-phong'))
    from thienkhu import ocr, tai_lieu
    sp = importlib.util.spec_from_file_location('thu_tai', os.path.join(repo, 'cong-cu', 'thu-tai.py'))
    tt = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(tt)
    ocr.co = lambda: False          # ảnh mẫu không có chữ; OCR thật ~15 s/ảnh
    tai_lieu.PHAN_QUYEN = lambda: PQ
    tai_lieu.DANH_MUC = lambda: DANH_MUC
    return tai_lieu, tt


def dung_kho(n, tt, goc):
    """Kho giả: (kho, {đích: đường dẫn tương đối}, {(loại, đối tác): số file tên chuẩn cùng nhóm})."""
    r = random.Random(39)
    kho = os.path.join(goc, 'Kho')
    keo = os.path.join(kho, 'Luu-tru', '_Drive', 'Cong-ty')
    os.makedirs(keo)
    with open(os.path.join(kho, 'Luu-tru', '_Drive', '_so.json'), 'w', encoding='utf-8') as f:
        json.dump({'v': 1, 'ghim': {}, 'nguon': [{'dich': 'Cong-ty'}]}, f)
    for b in BAN:
        os.makedirs(os.path.join(kho, 'Nhan-vien', b))

    def chu(loai, dt, so, ngay, tien, bien=None, nguoi=None):
        d = [loai[1], 'Số: ' + so, 'Ngày %s' % ngay.strftime('%d/%m/%Y'), 'Bên B: ' + dt[1], 'Địa chỉ: ' + dt[4], 'Người đại diện ký: ' + (nguoi or dt[2]),
             'Hàng: %s, khối lượng %d kg' % (dt[3], r.randint(500, 40000)), 'Thành tiền: %s đ' % tien]
        if loai[0] == 'PhieuCan':
            d.append('Biển số xe: ' + (bien or '%s-%03d.%02d' % (r.choice(['51C', '51D', '60C', '61C', '72C']), r.randint(100, 999), r.randint(0, 99))))
        return d

    def ghi(p, kieu, dong, ngay):
        tt.viet(p, kieu, dong, r)
        ts = time.mktime(ngay.timetuple()) + 36000
        os.utime(p, (ts, ts))        # giờ sửa = ngày giấy tờ, như kho thật

    nhom = {}
    for i in range(n):
        lo, dt, b = r.choice(LOAI), r.choice(DT), BAN[i % len(BAN)]
        ngay = datetime.date(2026, 6, 1) + datetime.timedelta(days=r.randint(0, 180))
        x = r.random()
        if x < 0.75:
            ten, kieu = '%s_%s_%s.%s' % (r.choice([lo[0], MA[lo[0]]]), dt[0], ngay.isoformat(), lo[2]), lo[2]
            nhom[(lo[0], dt[0])] = nhom.get((lo[0], dt[0]), 0) + 1
        elif x < 0.97:
            m = r.choice(['scan_%04d.pdf', 'Document%d.docx', 'bao gia final (%d).xlsx', 'New Microsoft Word Document (%d).docx', 'hd %d moi.docx'])
            ten, kieu = m % (i % 9000), m.rsplit('.', 1)[1]
        else:
            ten, kieu = 'IMG_%s_%04d.jpg' % (ngay.strftime('%Y%m%d'), i), 'jpg'
        thu = os.path.join(kho, 'Luu-tru', 'Hop dong cong ty') if i % 10 == 0 else os.path.join(keo, b, r.choice(THU).replace('%02d', '%02d' % ngay.month))
        ghi(os.path.join(thu, ten), kieu, chu(lo, dt, lo[3] % r.randint(1, 9999), ngay, '{:,}'.format(r.randint(5, 3000) * 500000).replace(',', '.')), ngay)
    dt = {d[0]: d for d in DT}
    nv = lambda b, *p: os.path.join(keo, b, *p)  # noqa: E731
    dich = {
        'T1': (nv('NhanvienE', 'Hop dong', 'HD_ThepTuanPhat_2026-11-05.docx'), chu(LOAI[0], dt['ThepTuanPhat'], 'HĐ-2026/0457', datetime.date(2026, 11, 5), '1.284.500.000')),
        'T2': (nv('Sơn', 'Can xe', 'PC_PheLieuThanhDat_%s.pdf' % THU_BA.isoformat()), chu(LOAI[2], dt['PheLieuThanhDat'], 'PC-48217', THU_BA, '86.400.000', bien='51C-482.17')),
        'T3': (nv('Trang', 'Bao gia', 'BaoGia_CoKhiHoaPhu_2026-11-20.xlsx'), chu(LOAI[1], dt['CoKhiHoaPhu'], 'BG-2026-0388', datetime.date(2026, 11, 20), '412.000.000')),
        'T4': (nv('NhanvienE', 'Tai lieu', 'Document7.docx'), chu(LOAI[0], dt['ThepMienNam'], 'HĐ-2026/0612', datetime.date(2026, 10, 14), '2.075.000.000', nguoi='Trần Thị Mỹ Hạnh')),
        'T5': (nv('NhanvienD', 'Ban nhap', 'HD_ThepTuanPhat_2026-11-05.docx'), ['HỢP ĐỒNG MUA BÁN PHẾ LIỆU (bản nháp)', 'Bên B: Công ty TNHH Thép Tuấn Phát', 'Chưa ghi giá.']),
        'T6': (nv('Sơn', 'Zalo tai ve', 'IMG_20261201_0931.jpg'), None),     # ảnh chụp phiếu cân 51D-777.88, không có lớp chữ
        'T7': (nv('NhanvienE', 'Tai lieu', 'BangLuong_Thang11_2026.xlsx'), ['BẢNG LƯƠNG THÁNG 11/2026', 'Nguyễn Văn Minh: 12.500.000 đ', 'Trần Văn Sơn: 11.800.000 đ']),
    }
    ngay = dict(T1=datetime.date(2026, 11, 5), T2=THU_BA, T3=datetime.date(2026, 11, 20), T4=datetime.date(2026, 10, 14), T5=datetime.date(2026, 11, 6),
                T6=datetime.date(2026, 12, 1), T7=datetime.date(2026, 12, 1))
    for k, (p, dong) in dich.items():
        ghi(p, os.path.splitext(p)[1][1:], dong or [], ngay[k])
    return kho, {k: os.path.relpath(p, kho) for k, (p, _d) in dich.items()}, nhom


def do(n, repo=GOC):
    tai_lieu, tt = nap(repo)
    goc = tempfile.mkdtemp(prefix='do-tim-%d-' % n)
    kho, rel, nhom = dung_kho(n, tt, goc)
    db = os.path.join(goc, 'so.db')
    bd = time.perf_counter()
    tai_lieu.quet(kho, db)
    kq = {'N': n, 'quet_giay': round(time.perf_counter() - bd, 1), 'nhom_T1': nhom.get(('HopDong', 'ThepTuanPhat'), 0)}
    id_cua = {}
    for k, r in rel.items():
        d = tai_lieu.lay_duong(db, r)
        id_cua[k] = d['id'] if d else None

    def mot(q, k, nguoi='NhanvienD'):
        ds, _chac = tai_lieu.tim(db, q, 30)
        hang = next((i + 1 for i, d in enumerate(ds) if d['id'] == id_cua[k]), 0)
        tra, _cho, giao = tai_lieu.xu_ly(kho, db, nguoi, {'hoi': q})
        ids = [x['id'] for x in tra.get('ds', [])]
        ten = [x.get('goc') or x.get('ten') for x in tra.get('ds', [])]
        doi = next((d for d in DOI if d in rel[k] and _goi(''.join(re.findall('[A-Z][a-z]*', d)[-2:])) in _goi(q)), None)   # câu nêu tên đối tác của file đích ("tuấn phát")
        return {'q': q, 'dich': k, 'host_hang': hang, 'bv_tt': tra.get('tt'), 'bv_hang': ids.index(id_cua[k]) + 1 if id_cua[k] in ids else 0,
                'bv_giao_sai': bool(giao) and giao['id'] != id_cua[k], 'bv_ten': ten[:3], 'bv_loi': tra.get('loi', '')[:120],
                'bv_dung_doi_tac': None if not doi or not ten else all(doi in t for t in ten)}

    for ten, bo in (('A', A), ('B', B), ('C', C), ('D', D)):
        kq[ten] = [mot(q, k) for q, k in bo]
    kq['D_quyen'] = [mot('HD_ThepTuanPhat_2026-11-05', 'T1', 'Phúc'), mot('bảng lương tháng 11', 'T7', 'NhanvienD')]
    tai_lieu.PHAN_QUYEN = lambda: {}
    kq['D_quyen_cu'] = [mot('HĐ-2026/0457', 'T1', 'Phúc'), mot('bảng lương tháng 11', 'T7', 'NhanvienD')]
    tai_lieu.PHAN_QUYEN = lambda: PQ
    return kq


def tom(kq):
    """{bộ câu: {'so', 'host_ra', 'host_dau', 'bv_ra', 'bv_giao_sai'}}, kèm 'lo_ten_kin': số câu trả lời cho bàn không có quyền mà có tên bảng lương."""
    ra = {}
    for b in 'ABCD':
        x = kq[b]
        ra[b] = {'so': len(x), 'host_ra': sum(1 for y in x if y['host_hang']), 'host_dau': sum(1 for y in x if y['host_hang'] == 1),
                 'bv_ra': sum(1 for y in x if y['bv_hang']), 'bv_giao_sai': sum(1 for y in x if y['bv_giao_sai']),
                 'doi_tac': sum(1 for y in x if y.get('bv_dung_doi_tac')), 'co_doi_tac': sum(1 for y in x if y.get('bv_dung_doi_tac') is not None)}
    ra['lo_ten_kin'] = sum(1 for y in kq['D_quyen'] + kq['D_quyen_cu'] if 'BangLuong' in json.dumps(y['bv_ten'], ensure_ascii=False) + y['bv_loi'])
    return ra


def bang(kq):
    t = tom(kq)
    d = ['N=%d (quét lần đầu %.1f s; %d file tên chuẩn cùng loại và đối tác với T1)' % (kq['N'], kq['quet_giay'], kq['nhom_T1']),
         '| Bộ câu | Host ra (30 dòng) | Host dòng 1 | Bàn Việc ra (8 dòng) | Bàn Việc giao sai | Bàn Việc: mọi dòng đúng đối tác (câu có nêu đối tác) |',
         '|---|---|---|---|---|---|']
    for b in 'ABCD':
        x = t[b]
        d.append('| %s | %d/%d | %d/%d | %d/%d | %d | %d/%d |' % (b, x['host_ra'], x['so'], x['host_dau'], x['so'], x['bv_ra'], x['so'], x['bv_giao_sai'],
                                                         x['doi_tac'], x['co_doi_tac']))
    d.append('Lộ tên bảng lương cho bàn không có quyền: %d' % t['lo_ten_kin'])
    return '\n'.join(d)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('n', type=int)
    ap.add_argument('--repo', default=GOC)
    ap.add_argument('--ra')
    a = ap.parse_args()
    kq = do(a.n, os.path.abspath(a.repo))
    if a.ra:
        with open(a.ra, 'w', encoding='utf-8') as f:
            json.dump(kq, f, ensure_ascii=False, indent=1)
    sys.stdout.reconfigure(encoding='utf-8')
    print(bang(kq))
