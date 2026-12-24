# -*- coding: utf-8 -*-
"""B41: sửa tìm kiếm file theo bài thử B39 (C:\\Orca\\_tam\\gui\\thu-tim-kiem.md).

1. Chỉ tự giao khi chắc thật: câu tìm là nguyên tên một file hay số hiệu chỉ một tài liệu có; khớp nhờ đường dẫn thì trả danh sách.
2. Hiểu tên chuẩn Loai_DoiTac_Ngay: tách chữ viết liền, mã loại theo danh mục (DANH_MUC), ngày dạng 2026-11-05, 11/2026, "tháng 11", 05/11.
3. Bàn được giao mục thấy file thuộc mục đó dù chưa xếp mục (suy từ tên chuẩn hay tiêu đề trong chữ).
4. Máy tự đặt tên: tên đúng chuẩn thì giữ (tests/test_tai_lieu.py, DatTenNhieuTaiLieu).
5. Không lộ tên file bàn không có quyền.
6. Bài đo như B39 (1k, 10k tài liệu, bộ câu A/B/C/D): chạy riêng vì lâu, đặt DO_B41=1000,10000 (cong-cu/do-tim-kiem.py).

Chạy: python van-phong/test_server.py test_b41_tim_kiem"""
from khung import *  # noqa: F401,F403
import importlib.util
import re

from thienkhu import drive_nhac, kho_ky_nang as kkn

# bảng tên chuẩn B52 mặc định (HD, BG, PC) cộng một mã người điều hành thêm bằng lệnh ten_chuan
DM = {x['ma']: x['ten'] for x in drive_nhac.ten_chuan_sua(drive_nhac.ten_chuan()['loai'], 'BB: Biên bản')[0]}


def keo(kho, *phan):
    """File trong bản kéo Drive (B43) của nguồn Cong-ty; phan[0] là tên bàn (có thư mục Nhan-vien\\<bàn>)."""
    viet(os.path.join(kho, tai_lieu.LUU_TRU, tai_lieu.DRIVE_GOC, tai_lieu.DRIVE_SO), json.dumps({'v': 1, 'ghim': {}, 'nguon': [{'dich': 'Cong-ty'}]}))
    os.makedirs(os.path.join(kho, 'Nhan-vien', phan[0]), exist_ok=True)
    return os.path.join(kho, tai_lieu.LUU_TRU, tai_lieu.DRIVE_GOC, 'Cong-ty', *phan)


class DatMoc(unittest.TestCase):
    """Đặt danh mục và phan_quyen cho một bài, trả lại như cũ sau bài."""

    def dat(self, **kv):
        for k, v in kv.items():
            self.addCleanup(setattr, tai_lieu, k, getattr(tai_lieu, k))
            setattr(tai_lieu, k, v)


class TenChuan(DatMoc):
    def test_tach_ten_chuan(self):
        self.assertEqual(drive_nhac.tach_ten('HD_ThepTuanPhat_2026-11-05.docx', DM),
                         {'ma': 'HD', 'loai': 'Hợp đồng', 'doi_tac': 'Thep Tuan Phat', 'ngay': '2026-11-05'})
        self.assertEqual(drive_nhac.tach_ten('pc_PheLieuThanhDat_2026-12-01.pdf', DM)['loai'], 'Phiếu cân')      # mã không phân biệt hoa thường
        self.assertEqual(drive_nhac.tach_ten('HD_ThepTuanPhat_2026-11-05.docx')['loai'], '')                    # chưa có danh mục: chỉ tách
        self.assertIsNone(drive_nhac.tach_ten('scan_0012.pdf'))
        self.assertIsNone(drive_nhac.tach_ten('bao gia final (3).xlsx'))
        for vao, ra in (('ThepTuanPhat', 'Thep Tuan Phat'), ('HĐMB', 'HĐMB'), ('ABCCorp', 'ABC Corp'), ('ĐồngTiếnPhát', 'Đồng Tiến Phát'), ('PL01', 'PL 01')):
            self.assertEqual(drive_nhac.tach_chu(vao), ra)

    def test_may_chu_doc_bang_ten_chuan_b52(self):
        goc = mc.ky_nang_tt.KN_GOC                                                  # một nguồn: bảng người điều hành sửa ở phòng Kỹ Năng
        self.addCleanup(shutil.rmtree, goc, True)
        shutil.rmtree(goc, True)
        self.assertEqual(tai_lieu.DANH_MUC, mc.tai_lieu.tl_danh_muc)
        self.assertEqual(tai_lieu.danh_muc(), {'HD': 'Hợp đồng', 'BG': 'Báo giá', 'PC': 'Phiếu cân'})   # chưa ai sửa: bảng mặc định
        self.assertEqual(tai_lieu.loai_theo_phan(['PT_ThepMienNam_2026-10-01']), '')     # BB, BG đầu tên tự hiểu từ B123: thử bằng mã PT
        kkn.ghi_ten_chuan(goc, drive_nhac.ten_chuan_sua(drive_nhac.ten_chuan()['loai'], 'PT: Phiếu thu')[0])
        self.assertEqual(tai_lieu.loai_theo_phan(['PT_ThepMienNam_2026-10-01']), 'Phiếu thu chi')    # sửa bảng là tìm kiếm hiểu ngay

    def test_ma_loai_theo_danh_muc(self):
        self.dat(DANH_MUC=None)
        self.assertEqual(tai_lieu.loai_theo_phan(['PC_CoKhiHoaPhu_2026-11-20']), '')       # chưa có danh mục: PC không nói gì
        self.assertEqual(tai_lieu.loai_theo_phan(['BG_CoKhiHoaPhu_2026-11-20']), 'Báo giá')   # B123: BG, BB, CV, TB, QĐ đầu tên tự hiểu
        self.assertEqual(tai_lieu.loai_theo_phan(['BaoGia_CoKhiHoaPhu_2026-11-20']), 'Báo giá')   # viết đủ chữ thì tách ra vẫn hiểu
        self.dat(DANH_MUC=lambda: DM)
        for ten, loai in (('BG_CoKhiHoaPhu_2026-11-20', 'Báo giá'), ('PC_PheLieuThanhDat_2026-12-01', 'Phiếu cân'), ('BB_ThepMienNam_2026-10-01', 'Biên bản'),
                          ('HoaDon_NhomVietNhat_2026-09-09', 'Hoá đơn'), ('HD_ThepTuanPhat_2026-11-05', 'Hợp đồng'), ('PhieuCan_GiaySaiGon_2026-08-08', 'Phiếu cân')):
            self.assertEqual(tai_lieu._loai_ten(ten, tach=True), (loai, False), ten)                # HD ở chỗ mã loại của tên chuẩn: không còn là dấu yếu
        self.assertEqual(tai_lieu.loai_theo_phan(['BG_BangLuong_2026-11-30']), 'Bảng lương')   # dấu nhạy cảm vẫn thắng mã loại
        self.assertEqual(tai_lieu._loai_ten('HD 0457 moi'), ('Hợp đồng', True))            # ngoài tên chuẩn, HĐ trơn vẫn là dấu yếu
        self.dat(DANH_MUC=lambda: 1 / 0)
        self.assertEqual(tai_lieu.loai_theo_phan(['PC_CoKhiHoaPhu_2026-11-20']), '')            # danh mục hỏng: như chưa có

    def test_ngay_trong_cau_tim(self):
        tk = tai_lieu.tu_khoa
        self.assertEqual(tk('hợp đồng tháng 11'), ['hop', 'dong', 'thang11'])
        self.assertEqual(tk('hop dong 05/11'), ['hop', 'dong', 'ngay0511'])
        self.assertEqual(tk('HD_ThepTuanPhat_2026-11-05'), ['hd', 'theptuanphat', 'ngay05112026'])
        self.assertEqual(tk('báo giá 11/2026'), ['bao', 'gia', 'thang112026'])
        self.assertEqual(tk('tháng 11 năm 2026'), ['thang112026'])
        self.assertEqual(tk('phiếu cân 5/12/2026'), ['phieu', 'can', 'ngay05122026'])
        self.assertEqual(tk('HĐ-2026/0457'), ['hd', '2026', '0457'])                    # số hiệu không bị coi là ngày
        self.assertEqual(tk('12/2026/HĐMB'), ['12', '2026', 'hdmb'])
        self.assertEqual(tk('51C-482.17'), ['51c', '482', '17'])
        self.assertEqual(tk('35/13'), ['35', '13'])                                      # không phải ngày thì giữ nguyên
        tu = lambda s: set(re.findall('[0-9a-z]+', s))  # noqa: E731  (từ như bộ tách của sổ tìm)
        ten = tai_lieu.ten_tim('HD_ThepTuanPhat_2026-11-05.docx', 0)
        self.assertTrue({'theptuanphat', 'thep', 'tuan', 'phat', 'ngay05112026', 'thang112026'} <= tu(ten), ten)
        ts = time.mktime((2026, 9, 3, 10, 0, 0, 0, 0, -1))
        self.assertIn('ngay03092026', tu(tai_lieu.ten_tim('scan_0012.pdf', ts)))         # tên không có ngày: ngày sửa file


class TimTenChuan(DatMoc):
    def setUp(self):
        self.kho = tempfile.mkdtemp(prefix='b41-', dir=TMP)
        self.db = os.path.join(self.kho, 'so.db')
        self.dat(DANH_MUC=lambda: DM, PHAN_QUYEN=lambda: {'NhanvienD': ['Hợp đồng', 'Báo giá', 'Chứng từ'], 'Phuc': ['Báo giá'], 'Admin': '*'})
        for ban, thu, ten, chu, ngay in (
                ('NhanvienE', 'Hop dong', 'HD_ThepTuanPhat_2026-11-05.docx', 'HỢP ĐỒNG MUA BÁN\nSố: HĐ-2026/0457\nBên B: Công ty TNHH Thép Tuấn Phát', (2026, 11, 5)),
                ('NhanvienE', 'Hop dong', 'HopDong_ThepTuanPhat_2026-08-02.docx', 'HỢP ĐỒNG MUA BÁN\nSố: HĐ-2026/0101\nBên B: Công ty TNHH Thép Tuấn Phát', (2026, 8, 2)),
                ('Trang', 'Bao gia', 'BG_CoKhiHoaPhu_2026-11-20.xlsx', 'BÁO GIÁ THU MUA\nSố: BG-2026-0388\nCông ty CP Cơ khí Hoà Phú', (2026, 11, 20)),
                ('Son', 'Can xe', 'PC_PheLieuThanhDat_2026-12-01.txt', 'PHIẾU CÂN XE\nBiển số xe: 51C-482.17\nCơ sở Phế liệu Thành Đạt', (2026, 12, 1)),
                ('Son', 'Zalo', 'scan_0012.txt', 'PHIẾU CÂN XE\nBiển số xe: 60C-111.22\nKhách lẻ', (2026, 9, 1)),
                # B39 lỗ hổng 1: đủ mọi từ nhờ đường dẫn (tên bàn Hạnh, thư mục "Thang 10"), nhưng là hợp đồng khác
                ('Hanh', '2026/Thang 10', 'HopDong_ThepMienNam_2026-10-20.docx', 'HỢP ĐỒNG MUA BÁN\nSố: HĐ-2026/9037\nBên B: Công ty CP Thép Miền Nam', (2026, 10, 20)),
                ('NhanvienE', 'Tai lieu', 'Document7.txt', 'HỢP ĐỒNG MUA BÁN\nSố: HĐ-2026/0612\nBên B: Công ty CP Thép Miền Nam\nNgười ký: Trần Thị Mỹ Hạnh', (2026, 10, 14)),
                ('NhanvienE', 'Tai lieu', 'BangLuong_Thang11_2026.xlsx', 'BẢNG LƯƠNG THÁNG 11/2026\nNguyễn Văn Minh: 12.500.000 đ', (2026, 12, 1))):
            p = keo(self.kho, ban, thu, ten)
            viet(p, chu)
            ts = time.mktime(ngay + (10, 0, 0, 0, 0, -1))
            os.utime(p, (ts, ts))
        tai_lieu.quet(self.kho, self.db)

    def ten(self, hoi, n=8):
        ds, chac = tai_lieu.tim(self.db, hoi, n)
        return [d['ten'] for d in ds], chac

    def bv(self, nguoi, hoi):
        return tai_lieu.xu_ly(self.kho, self.db, nguoi, {'hoi': hoi})

    def test_tim_theo_ten_chuan_go_kieu_thuong(self):
        for hoi, dau in (('tuan phat', None), ('HD tuan phat', None), ('BG hoà phú', 'BG_CoKhiHoaPhu_2026-11-20.xlsx'), ('bao gia hoa phu', 'BG_CoKhiHoaPhu_2026-11-20.xlsx'),
                         ('PC thanh dat', 'PC_PheLieuThanhDat_2026-12-01.txt'), ('phieu can thanh dat thang 12', 'PC_PheLieuThanhDat_2026-12-01.txt'),
                         ('hop dong tuan phat thang 11', 'HD_ThepTuanPhat_2026-11-05.docx'), ('hợp đồng tuấn phát 05/11', 'HD_ThepTuanPhat_2026-11-05.docx'),
                         ('tuan phat 11/2026', 'HD_ThepTuanPhat_2026-11-05.docx')):
            ds, chac = self.ten(hoi)
            self.assertTrue(ds, hoi)
            self.assertFalse(chac, hoi)                                                 # câu tả: để người tìm chọn
            if dau:
                self.assertEqual(ds[0], dau, hoi)
        self.assertEqual(sorted(self.ten('tuan phat')[0]), ['HD_ThepTuanPhat_2026-11-05.docx', 'HopDong_ThepTuanPhat_2026-08-02.docx'])
        self.assertEqual(self.ten('hop dong tuan phat thang 8')[0], ['HopDong_ThepTuanPhat_2026-08-02.docx'])

    def test_chi_giao_ngay_khi_go_nguyen_ten_hay_so_hieu(self):
        self.assertEqual(self.ten('HD_ThepTuanPhat_2026-11-05'), (['HD_ThepTuanPhat_2026-11-05.docx'], True))
        self.assertEqual(self.ten('HD_ThepTuanPhat_2026-11-05.docx')[1], True)
        self.assertEqual(self.ten('HĐ-2026/0612'), (['Document7.txt'], True))
        self.assertEqual(self.ten('51C-482.17')[0][0], 'PC_PheLieuThanhDat_2026-12-01.txt')
        tra, _cho, giao = self.bv('NhanvienD', 'HĐ-2026/0612')
        self.assertEqual((tra['tt'], giao and giao['ten']), ('da-giao', 'Document7.txt'))
        # B39 lỗ hổng 1: mọi từ chỉ khớp ở một file nhờ đường dẫn: trước đây giao luôn file sai, nay trả danh sách
        tra, _cho, giao = self.bv('NhanvienD', 'hợp đồng chị Hạnh ký với thép miền nam tháng 10')
        self.assertEqual((tra['tt'], giao), ('chon', None))
        self.assertIn('Document7.txt', [x['goc'] for x in tra['ds']])
        self.assertEqual(self.ten('0457')[1], False)                                      # một khúc số không phải số hiệu
        self.assertEqual(self.ten('Thep Tuan Phat')[1], False)

    def test_ban_duoc_giao_muc_thay_file_chua_xep_muc(self):
        tra = self.bv('NhanvienD', 'PC thanh dat')[0]                                           # phiếu cân của bàn Sơn, mục theo mã PC của tên chuẩn
        self.assertEqual([x['goc'] for x in tra['ds']], ['PC_PheLieuThanhDat_2026-12-01.txt'])
        tra = self.bv('NhanvienD', '60C-111.22')[0]                                             # tên không nói gì: theo tiêu đề "PHIẾU CÂN XE" trong chữ
        self.assertEqual((tra['tt'], tra['ds'][0]['goc']), ('da-giao', 'scan_0012.txt'))
        c = tai_lieu.mo(self.db)
        c.execute("UPDATE tl SET loai='Khác' WHERE ten LIKE 'PC%'")                       # xếp lúc danh mục chưa có mã PC: quyền theo tên lúc này
        c.commit()
        c.close()
        self.assertEqual([x['goc'] for x in self.bv('NhanvienD', 'PC thanh dat')[0]['ds']], ['PC_PheLieuThanhDat_2026-12-01.txt'])
        self.dat(DANH_MUC=None)
        self.assertEqual(self.bv('NhanvienD', 'PC thanh dat')[0]['tt'], 'khong-thay')        # danh mục chưa có mã: không đoán bừa

    def test_khong_lo_ten_file_khong_co_quyen(self):
        tra = self.bv('Phuc', 'HD_ThepTuanPhat_2026-11-05')[0]                             # bàn chỉ được Báo giá
        self.assertEqual(tra['tt'], 'khong-thay')
        self.assertIn('chưa được giao', tra['loi'])
        self.assertNotIn('ThepTuanPhat', json.dumps(tra, ensure_ascii=False).replace('HD_ThepTuanPhat_2026-11-05', ''))
        tra = self.bv('Phuc', 'không có file nào tên thế này')[0]
        self.assertNotIn('chưa được giao', tra['loi'].split('có thể')[0])                 # không có gì khớp: câu cũ
        self.dat(PHAN_QUYEN=lambda: {})                                                     # cách cũ: chưa đặt phan_quyen
        tra, cho, _giao = self.bv('NhanvienD', 'bảng lương tháng 11')
        self.assertEqual((tra['tt'], cho), ('chon', None))
        self.assertNotIn('BangLuong', json.dumps(tra, ensure_ascii=False))
        self.assertEqual(tra['ds'][0]['ten'], tai_lieu.AN_TEN)
        tra, cho, _giao = tai_lieu.xu_ly(self.kho, self.db, 'NhanvienD', {'chon': tra['ds'][0]['id']})   # bấm dòng đó là xin duyệt
        self.assertEqual((tra['tt'], cho['ten']), ('cho-duyet', 'BangLuong_Thang11_2026.xlsx'))
        self.assertNotIn('BangLuong', json.dumps(tra, ensure_ascii=False))

    def test_so_cu_duoc_ghi_lai_cot_ten(self):
        def dem(q):
            c = tai_lieu.mo(self.db)
            try:
                return c.execute('SELECT count(*) FROM tim WHERE tim MATCH ?', (q,)).fetchone()[0]
            finally:
                c.close()
        self.assertEqual((dem('ten : thang112026'), dem('ten : tuan')), (2, 2))
        c = tai_lieu.mo(self.db)
        for i, ten in c.execute('SELECT id, ten FROM tl').fetchall():                     # sổ lập trước B41: tên chưa tách, chưa có dấu ngày
            c.execute('UPDATE tim SET ten=? WHERE rowid=?', (tai_lieu.chuan(os.path.splitext(ten)[0]), i))
        c.execute("DELETE FROM luat WHERE k='tim'")
        c.commit()
        c.close()
        self.assertEqual((dem('ten : thang112026'), dem('ten : tuan')), (0, 0))
        self.assertEqual(tai_lieu.quet(self.kho, self.db)[0], 0)                          # lượt quét sau ghi lại cột tên, không đọc lại file nào
        self.assertEqual((dem('ten : thang112026'), dem('ten : tuan')), (2, 2))


@unittest.skipUnless(os.environ.get('DO_B41'), 'bài đo như B39 chạy lâu (10k tài liệu ~3 phút): đặt DO_B41=1000,10000')
class DoNhuB39(unittest.TestCase):
    def test_do(self):
        sp = importlib.util.spec_from_file_location('do_tim_kiem', os.path.join(GOC, 'cong-cu', 'do-tim-kiem.py'))
        do = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(do)
        for n in (int(x) for x in os.environ['DO_B41'].split(',')):
            kq = do.do(n)
            print('\n' + do.bang(kq))
            t = do.tom(kq)
            self.assertEqual(sum(t[b]['bv_giao_sai'] for b in 'ABCD'), 0, n)            # không còn giao sai file
            self.assertEqual(t['lo_ten_kin'], 0, n)                                       # không lộ tên bảng lương
            self.assertGreaterEqual(t['C']['bv_ra'], 8, n)
            self.assertEqual(t['B']['doi_tac'], t['B']['co_doi_tac'], n)                   # câu nêu đối tác: mọi dòng Bàn Việc trả về đúng đối tác đó


if __name__ == '__main__':
    unittest.main()
