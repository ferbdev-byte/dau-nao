# -*- coding: utf-8 -*-
"""Tài liệu nói đúng cách cài Bàn Việc bằng một tệp (specs/020-b12-mot-tep-cai, FR-014, FR-015, FR-017; nhóm C, N8).

Chỉ đọc tài liệu trong repo, không ghi gì. Hai loại bài:
- GIỮ CŨ: duyệt máy, mật khẩu tạm, đăng nhập Claude tuỳ chọn vẫn như hôm nay.
- MỚI: một tệp Cai-Ban-Viec.exe, chỗ cài %LOCALAPPDATA%\\BanViec, Syncthing đi kèm, tự chạy bật sẵn,
  lối tắt Desktop, không còn PDF, sổ tay nói đúng trạng thái tệp cài.
"""
import os
import re
import unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEP_CAI = 'Cai-Ban-Viec.exe'
CHO_CAI = '%LOCALAPPDATA%\\BanViec'
THOAT = 'Thoát Bàn Việc'      # Bàn Việc đang trực thì bấm đúp lần nữa chỉ mở lại cửa sổ (tram/khoi_dong.py:871-875): phải thoát rồi mở lại


def doc(*duong):
    with open(os.path.join(GOC, *duong), encoding='utf-8') as f:
        return f.read()


GUI_KEM = ('tram', 'goi', 'HUONG-DAN.txt')
NHAN_VIEN = ('docs', 'HUONG-DAN-NHAN-VIEN.md')
HANG_NGAY = ('docs', 'DUNG-HANG-NGAY.md')
SO_TAY = ('docs', 'SO-TAY-SU-CO.md')
README = ('cong-cu', 'README.md')
PHUC_HOI = ('docs', 'PHUC-HOI-HOST.md')

# Câu bảo nhân sự làm theo cách cũ (FR-014): tải Syncthing, mở trang Syncthing, dán Device ID, giải nén, bấm Yes cho tự chạy.
CACH_CU = ('127.0.0.1:8384', 'device id', 'add remote device', 'syncthing.net/download', 'syncthing windows setup',
           'syncthingwindowssetup', 'bấm yes', 'c:\\banviec', 'xin người điều hành thư mục')
GIAI_NEN = 'giải nén'          # chỉ cấm ở hai tờ cài: tờ dùng hằng ngày được nói giải nén giấy tờ (review-c-v2 N1)
DRIVE = ('docs', 'HUONG-DAN-DRIVE-CHUAN-BI.md')
KIEN_TRUC = ('docs', 'KIEN-TRUC.md')


class TaiLieuTepCai(unittest.TestCase):
    def dong(self, tep, *chu):
        """Các dòng của tệp có đủ mọi chữ trong chu; không có dòng nào thì bài hỏng, nói rõ tìm gì ở đâu."""
        ra = [d for d in doc(*tep).splitlines() if all(x in d for x in chu)]
        self.assertTrue(ra, '%s: không có dòng nào chứa %r' % ('/'.join(tep), chu))
        return ra

    def muc(self, tep, dau):
        """Đoạn từ dòng tiêu đề dau tới tiêu đề ## kế tiếp."""
        chu = doc(*tep)
        self.assertIn('\n' + dau + '\n', chu, '%s: không có mục %r' % ('/'.join(tep), dau))
        return re.split(r'\n## ', chu.split('\n' + dau + '\n', 1)[1])[0]

    # ---------- GIỮ CŨ: phải đạt cả trước lẫn sau khi sửa ----------
    def test_giu_duyet_may_va_mat_khau_tam(self):
        g = doc(*GUI_KEM)
        for x in ('7 ký tự', 'Duyệt máy này', 'mật khẩu tạm', 'Có bản Bàn Việc mới'):
            self.assertIn(x, g)
        self.assertIn('mật khẩu tạm', doc(*NHAN_VIEN))

    def test_claude_bat_buoc_khi_da_cap(self):
        # spec 025 FR-023 thay luật cũ "Claude không bắt buộc, bỏ qua được": Bàn Việc tự cài, bàn được cấp tài khoản thì bắt buộc đăng nhập
        dong = [d for d in doc(*GUI_KEM).splitlines() if 'Claude Code' in d]
        self.assertTrue(any('tự cài Claude Code' in d for d in dong), dong)
        self.assertFalse(any('bỏ qua được' in d for d in dong), dong)

    # ---------- MỚI: hỏng trên 1d583f9 ----------
    def test_khong_con_cach_cu(self):
        for tep in (GUI_KEM, NHAN_VIEN, HANG_NGAY):
            chu = doc(*tep).lower()
            for x in CACH_CU + ((GIAI_NEN,) if tep != HANG_NGAY else ()):
                self.assertNotIn(x, chu, '%s còn câu cách cũ: %s' % ('/'.join(tep), x))

    def test_pdf_khong_con(self):
        self.assertEqual([t for t in os.listdir(os.path.join(GOC, 'tram', 'goi')) if t.lower().endswith('.pdf')], [])
        for tep in (GUI_KEM, NHAN_VIEN, HANG_NGAY, README):
            chu = doc(*tep).lower()
            for x in ('huong-dan-cai-dat', 'pdf trong gói', 'bản đầy đủ có hình'):   # chỉ PDF cài đặt cũ; chữ "PDF" khác (giấy tờ) vẫn được
                self.assertNotIn(x, chu, '%s còn nhắc PDF cài đặt cũ: %s' % ('/'.join(tep), x))

    def test_co_ten_tep_cai(self):
        for tep in (GUI_KEM, NHAN_VIEN, SO_TAY, README, PHUC_HOI):
            self.assertIn(TEP_CAI, doc(*tep), '/'.join(tep))

    def test_loi_gui_kem(self):
        g = doc(*GUI_KEM)
        dong = g.splitlines()
        xanh = [d for d in dong if 'Run anyway' in d]
        self.assertEqual(len(xanh), 1, xanh)                                   # bảng xanh SmartScreen: một dòng (QĐ-4)
        self.assertIn('More info', xanh[0])
        self.assertIn('người điều hành gửi trực tiếp', xanh[0])                # tệp cài không ký: chỉ chạy tệp người điều hành gửi (AN-1, CHK002)
        lua = [d for d in dong if 'tường lửa' in d]
        self.assertEqual(len(lua), 1, lua)                                     # hộp tường lửa: một dòng (R4, chưa xác minh)
        self.assertIn('Hủy', lua[0])
        tat = [d for d in dong if 'Ứng dụng khởi động' in d]
        self.assertEqual(len(tat), 1, tat)                                     # tự chạy bật sẵn, một dòng chỗ tắt (Q4)
        self.assertIn('Trình quản lý tác vụ', tat[0])
        self.assertIn('đồng bộ', tat[0])                                       # tắt tự chạy thì đồng bộ cũng chờ tới khi mở Bàn Việc
        self.assertTrue(any('Syncthing' in d and 'kèm' in d for d in dong))    # Syncthing đi kèm, không cài riêng
        self.assertTrue(any('lối tắt' in d and 'Desktop' in d for d in dong))  # mở lại bằng lối tắt (Q5)
        self.assertIn('Internet', g)                                           # đồng bộ trong văn phòng cần Internet (CHK017)
        self.assertIn('DUNG-HANG-NGAY', g)                                     # hướng dẫn dùng hằng ngày ở đâu (R8)
        for d in self.dong(GUI_KEM, CHO_CAI + '\\tram.json'):                  # cài lại: tram.json ở chỗ mới (CHK019), thoát trước khi mở lại
            self.assertIn(THOAT, d)

    def test_huong_dan_nhan_vien(self):
        n = doc(*NHAN_VIEN)
        self.assertIn('Ứng dụng khởi động', n)
        for d in self.dong(NHAN_VIEN, 'Ứng dụng khởi động'):
            self.assertIn('đồng bộ', d)
        for d in self.dong(NHAN_VIEN, 'Run anyway'):
            self.assertIn('người điều hành gửi trực tiếp', d)
        self.assertTrue(any('lối tắt' in d and 'Desktop' in d for d in n.splitlines()))
        mac = [d for d in n.splitlines() if re.search(r'\bMac\b', d)]
        self.assertTrue(any('chưa có Bàn Việc' in d for d in mac), mac)      # dòng Mac (QĐ-3, CHK030)
        for d in self.dong(NHAN_VIEN, 'tram.json'):                            # chỗ tram.json mới; sửa xong phải thoát rồi mở lại
            self.assertIn(CHO_CAI + '\\tram.json', d)
            self.assertIn(THOAT, d)
            self.assertIn('kiểu cũ', d)                                        # máy cài kiểu cũ: tram.json nằm cạnh BanViec.exe
        tu_chay = self.muc(NHAN_VIEN, '## 3. Bàn Việc tự chạy tiếp')
        self.assertNotIn('không phải bấm gì thêm', tu_chay)                    # còn hộp "Đã cài xong Bàn Việc" (tram/khoi_dong.py:602)
        self.assertIn('Đã cài xong Bàn Việc', tu_chay)

    def test_bat_tro_ly_sau_khi_cai(self):
        # spec 025: Bàn Việc tự tìm, tự cài Claude Code và trợ lý vào ca muộn khi Claude sẵn sàng, nên không còn bảo cài tay rồi thoát, mở lại
        for tep in (GUI_KEM, NHAN_VIEN, HANG_NGAY):
            chu = doc(*tep)
            for x in ('Muốn có trợ lý', 'chỉ tìm Claude Code lúc khởi động', 'Cài Claude Code trước khi'):
                self.assertNotIn(x, chu, '/'.join(tep))
        self.assertIn('Không phải mở lại Bàn Việc', self.muc(NHAN_VIEN, '## Để Claude tự nhận việc'))
        for d in self.dong(HANG_NGAY, 'chưa có Claude Code'):
            self.assertIn('tự cài', d)

    def test_khong_xin_mat_khau_lan_hai(self):
        claude = self.muc(NHAN_VIEN, '## Để Claude tự nhận việc')             # mật khẩu đã đặt ở mục 4 (QĐ-1)
        for x in ('nhận một mật khẩu tạm', 'đặt một mật khẩu mới'):
            self.assertNotIn(x, claude)
        self.assertIn('Quên thì nhờ người điều hành cấp lại', claude)

    def test_dung_hang_ngay_loi_tat(self):
        h = doc(*HANG_NGAY)
        mo = [d for d in h.splitlines() if 'Không thấy cửa sổ Bàn Việc' in d]
        self.assertEqual(len(mo), 1, mo)
        self.assertIn('lối tắt', mo[0])                                        # :91
        self.assertIn('BanViec.exe', mo[0])                                    # máy cài từ trước không có lối tắt (FR-017)
        gui = self.muc(HANG_NGAY, '## Bỏ file vào Drive').strip().splitlines()[0]   # B45: trang mới không còn chỗ gửi file lên, chỉ bỏ file vào Drive
        self.assertIn('lối tắt', gui)                                          # :11
        self.assertIn('Desktop', gui)
        for d in self.dong(HANG_NGAY, 'Báo người điều hành giúp em'):          # Syncthing đi kèm vô hình: không bảo nhân sự kiểm nó (B45: trang ghi "Đang kết nối lại…")
            self.assertIn(THOAT, d)
            self.assertIn('tệp cài', d)                                        # hai ca (review-c-v2 N3): máy cài bằng tệp cài
            self.assertIn('máy cài từ trước', d)                               # và máy cài từ trước (không có phần đồng bộ đi kèm)
            if 'Syncthing' in d:                                               # chỉ máy cài từ trước mới được nhắc Syncthing
                self.assertGreater(d.index('Syncthing'), d.index('máy cài từ trước'))

    def test_so_tay_dung_trang_thai(self):
        s = doc(*SO_TAY)
        muc = [d for d in s.splitlines() if 'chưa làm lại được' in d]
        self.assertTrue(muc)
        for d in muc:
            self.assertNotIn('không cần làm gì thêm', d)                       # CHK027: không hứa gói cũ còn nguyên
        self.assertNotIn('Gói tải về cũ (tệp zip trong `app\\`) còn nguyên', s)
        m = '\n'.join(muc)
        for x in (TEP_CAI, 'chưa có tệp cài', 'tự làm lại'):
            self.assertIn(x, m)

    def test_so_tay_ket_qua_moi_cua_lan_lam_lai(self):
        kiem = self.dong(SO_TAY, 'chưa làm lại được tệp cài cho máy mới')      # lời kiem-hong của nhánh làm lại (analyze U16)
        self.assertTrue(any('mức vừa' in d for d in kiem), kiem)
        cham = self.dong(SO_TAY, 'đã đổi trong lượt máy chủ làm lại tệp cài')  # tep-cai-cham-ban (contracts mục 10)
        self.assertEqual(len(cham), 1, cham)
        for x in ('mức nặng', 'phien-ban.json', 'Tram.exe'):
            self.assertIn(x, cham[0])

    def test_khong_con_chu_cu_ve_goi_va_cho_cai(self):
        self.assertNotIn('gói tải về', doc(*README))                           # analyze C5: README :9, :15
        self.assertNotIn('làm lại gói', doc(*SO_TAY))                          # analyze C5: sổ tay :153
        for d in self.dong(SO_TAY, 'máy chủ tự dựng'):
            self.assertIn('tự làm lại', d)

    def test_tat_may_luc_cho_duyet(self):
        dong = [d for d in doc(*GUI_KEM).splitlines() if 'đang chờ duyệt' in d]   # analyze U15
        self.assertEqual(len(dong), 1, dong)
        self.assertIn('lối tắt', dong[0])

    def test_cho_duyet_may_dung_ten_tren_trang(self):
        for tep in (NHAN_VIEN, GUI_KEM):                                       # trang điều hành không có thẻ "Chờ duyệt" (review-c-v2 N2)
            chu = doc(*tep)
            self.assertNotIn('Chờ duyệt', chu, '/'.join(tep))
            self.assertIn('Cần để ý', chu, '/'.join(tep))

    def test_may_cai_kieu_cu_mo_bang_ban_viec_exe(self):
        for tep in (NHAN_VIEN, GUI_KEM):                                       # máy cài kiểu cũ không có lối tắt (review-c-v2 N4, FR-017)
            for d in self.dong(tep, 'tram.json'):
                if 'lối tắt' in d:
                    self.assertRegex(d, r'kiểu cũ: bấm đúp `?BanViec\.exe', '/'.join(tep))

    def test_so_tay_luot_lam_lai_hong(self):
        for d in self.dong(SO_TAY, 'tệp cài cho máy mới chưa làm lại được'):  # review-c-v2 N5
            self.assertIn('chỉ làm lại tệp cài mà hỏng', d)
            self.assertIn('cùng một commit', d)

    def test_drive_chuan_bi_cai_bang_tep_cai(self):
        for d in self.dong(DRIVE, '**Tải Trạm**'):                             # review-c-v2 G1: :373 còn tả cách cài cũ
            self.assertIn(TEP_CAI, d)
            self.assertNotIn('xin người điều hành thư mục', d)
            self.assertIn('docs/HUONG-DAN-NHAN-VIEN.md', d)                    # tests/test_trang_lo_drive.py đòi chữ này

    def test_kien_truc(self):
        k = doc(*KIEN_TRUC)                                                    # CHK043, T010
        for d in self.dong(KIEN_TRUC, 'cài bằng tay lần đầu'):
            self.assertNotIn('gói tải về', d)
            self.assertIn(TEP_CAI, d)
        for x in ('--chi-tep-cai', 'tep-cai-dat', 'tep-cai-hong', 'tep-cai-cham-ban'):   # máy chủ tự làm lại tệp cài (data-model §6)
            self.assertIn(x, k)
        yeu = self.muc(KIEN_TRUC, '## 15. Điểm yếu đã biết')
        self.assertNotIn('Máy nhân viên phải có sẵn Claude Code và Syncthing', yeu)
        so4 = [d for d in yeu.splitlines() if d.startswith('4. ')]
        self.assertEqual(len(so4), 1, so4)
        self.assertIn('Claude Code', so4[0])
        self.assertIn('đi kèm', so4[0])
        for chu in (('2.1.7', 'đường cập nhật'), ('127.0.0.1', 'mật khẩu', 'nhiều tài khoản Windows')):   # CHK008; CHK007, R18
            self.dong(KIEN_TRUC, *chu)
        for m in ('tram/syncthing_kem.py', 'tram/cai_mot_tep.py'):             # bảng mô-đun
            self.assertTrue([d for d in k.splitlines() if d.startswith('| `%s`' % m)], m)

    def test_gop_y_b23(self):
        """Chữ hướng dẫn theo góp ý B19 (specs/024-b23-tai-lieu-gop-y research.md R1, R7); mỗi ý một subTest."""
        n, h, g = doc(*NHAN_VIEN), doc(*HANG_NGAY), doc(*GUI_KEM)

        def khong(x, chu, ten):                                                # báo ngắn, không in cả tệp
            self.assertFalse(x in chu, '%s còn chữ cũ: %r' % (ten, x))

        with self.subTest('1 ô tìm tài liệu: không có ô tên Lấy tài liệu; nêu đúng màn của giao diện mới'):
            for cu in ('ô **Lấy tài liệu**', 'ô Lấy tài liệu'):                 # chỉ cấm tên ô cũ; "Lấy tài liệu" làm tiêu đề vẫn được (review-v1 N5)
                khong(cu, h, 'HN')
            drive = self.muc(HANG_NGAY, '## Tài liệu đang nằm trên Google Drive')
            self.assertIn('Tìm tài liệu', drive)                               # ô tìm ở trang chính (B45, van-phong/src/ban-viec/man/chinh.js)
            for cu in ('Cần lấy giấy gì?', 'trang Giấy tờ', 'Tìm trong kho công ty', 'Gửi file lên máy chủ'):   # không còn chỉ tới ô, trang, màn cũ (B45: nút Thêm là nút thật của trang mới)
                khong(cu, h, 'HN')
        with self.subTest('2 bản sửa tên có (ban 2)'):
            for tep, chu in ((NHAN_VIEN, n), (HANG_NGAY, h)):                  # tram/tram.py:803 '%s (ban %d)'
                self.assertTrue('"(ban 2)"' in chu, '%s thiếu chữ "(ban 2)"' % '/'.join(tep))
        with self.subTest('3 link thư mục Drive nằm ở mục Dùng hằng ngày'):
            khong('Lấy thư mục này', self.muc(NHAN_VIEN, '## Để Claude tự nhận việc'), 'NV mục Để Claude tự nhận việc')
            self.assertIn('Lấy thư mục này', self.muc(NHAN_VIEN, '## 5. Dùng hằng ngày'))
        with self.subTest('4 bấm chuột phải'):
            for tep, chu in ((NHAN_VIEN, n), (GUI_KEM, g)):
                khong('bấm phải biểu tượng', chu, '/'.join(tep))
        with self.subTest('5 dòng Tram là Bàn Việc'):
            for d in self.dong(NHAN_VIEN, 'Ứng dụng khởi động'):
                self.assertIn('(đó là Bàn Việc)', d)
        with self.subTest('6 cửa sổ hỏi mật khẩu, không phải màn hình khoá'):
            for tep, chu in ((NHAN_VIEN, n), (HANG_NGAY, h)):
                khong('Màn hình khoá ghi tên bàn', chu, '/'.join(tep))
        with self.subTest('7 xoá tram.json là cài lại'):
            self.dong(NHAN_VIEN, 'tram.json', 'Muốn cài lại')                  # tram/khoi_dong.py:10
            khong('Muốn chọn lại thư mục thì', n, 'NV')
        with self.subTest('8 trang của bàn kế toán: kể tên, không đếm'):
            khong('có ba trang', h, 'HN')
            for d in self.dong(HANG_NGAY, 'Kế toán', 'bấm **Thêm**'):          # mục của bàn kế toán nằm trong nút Thêm (B45)
                self.assertIn('**Sổ sách**', d)
            for cu in ('bấm tên bạn', 'màn Hôm nay', 'Sơ đồ văn phòng', 'Việc của bàn'):   # trình đơn tên người và các màn của trang B24 đã gỡ
                khong(cu, h, 'HN')
                khong(cu, n, 'NV')
            khong('thanh bên trái', h, 'HN')
        with self.subTest('9 chỗ File đã xoá ở trang mới'):
            for d in self.dong(NHAN_VIEN, 'mục File đã xoá', 'để lâu hơn'):
                self.assertIn('chọn **File đã xoá**', d)                       # trong nút Thêm (B45)
        with self.subTest('10 B24-7: không còn chỉ tới giao diện cũ'):
            for tep, chu in ((NHAN_VIEN, n), (HANG_NGAY, h), (GUI_KEM, g)):
                for cu in ('trang Giấy tờ', 'nam châm', 'thẻ Máy này', 'thanh bên', 'đáy màn hình', 'Kệ giấy tờ'):
                    khong(cu, chu, '/'.join(tep))

    def test_cong_cu_va_phuc_hoi(self):
        self.assertIn('app/' + TEP_CAI, doc(*README))
        dong = [d for d in doc(*PHUC_HOI).splitlines() if d.startswith('| `_DAU-NAO\\app\\build`')]
        self.assertEqual(len(dong), 1, dong)
        self.assertIn(TEP_CAI, dong[0])


if __name__ == '__main__':
    unittest.main()
