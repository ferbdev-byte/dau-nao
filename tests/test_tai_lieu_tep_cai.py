# -*- coding: utf-8 -*-
"""Tài liệu nói đúng cách cài Bàn Việc bằng một tệp (specs/020-b12-mot-tep-cai, FR-014, FR-015, FR-017; nhóm C, N8).

Chỉ đọc tài liệu trong repo, không ghi gì. Hai loại bài:
- GIỮ CŨ: duyệt máy, mật khẩu tạm, đăng nhập Claude tuỳ chọn vẫn như hôm nay.
- MỚI: một tệp Cai-Ban-Viec.exe, chỗ cài %LOCALAPPDATA%\\BanViec, Syncthing đi kèm, tự chạy bật sẵn,
  lối tắt Desktop, không còn PDF, sổ tay nói đúng trạng thái tệp cài.
"""
import os
import unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEP_CAI = 'Cai-Ban-Viec.exe'
CHO_CAI = '%LOCALAPPDATA%\\BanViec'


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
           'syncthingwindowssetup', 'giải nén', 'bấm yes', 'c:\\banviec', 'xin người điều hành thư mục')


class TaiLieuTepCai(unittest.TestCase):
    # ---------- GIỮ CŨ: phải đạt cả trước lẫn sau khi sửa ----------
    def test_giu_duyet_may_va_mat_khau_tam(self):
        g = doc(*GUI_KEM)
        for x in ('7 ký tự', 'Duyệt máy này', 'mật khẩu tạm', 'Có bản Bàn Việc mới'):
            self.assertIn(x, g)
        self.assertIn('mật khẩu tạm', doc(*NHAN_VIEN))

    def test_giu_claude_tuy_chon(self):
        dong = [d for d in doc(*GUI_KEM).splitlines() if 'Claude Code' in d]
        self.assertTrue(dong)
        self.assertTrue(any('bỏ qua được' in d for d in dong), dong)

    # ---------- MỚI: hỏng trên 1d583f9 ----------
    def test_khong_con_cach_cu(self):
        for tep in (GUI_KEM, NHAN_VIEN, HANG_NGAY):
            chu = doc(*tep).lower()
            for x in CACH_CU:
                self.assertNotIn(x, chu, '%s còn câu cách cũ: %s' % ('/'.join(tep), x))

    def test_pdf_khong_con(self):
        self.assertEqual([t for t in os.listdir(os.path.join(GOC, 'tram', 'goi')) if t.lower().endswith('.pdf')], [])
        for tep in (GUI_KEM, NHAN_VIEN, HANG_NGAY, README):
            chu = doc(*tep).lower()
            self.assertNotIn('.pdf', chu, '/'.join(tep))
            self.assertNotIn('file pdf', chu, '/'.join(tep))
            self.assertNotIn('pdf trong gói', chu, '/'.join(tep))

    def test_co_ten_tep_cai(self):
        for tep in (GUI_KEM, NHAN_VIEN, SO_TAY, README, PHUC_HOI):
            self.assertIn(TEP_CAI, doc(*tep), '/'.join(tep))

    def test_loi_gui_kem(self):
        g = doc(*GUI_KEM)
        dong = g.splitlines()
        xanh = [d for d in dong if 'Run anyway' in d]
        self.assertEqual(len(xanh), 1, xanh)                                   # bảng xanh SmartScreen: một dòng (QĐ-4)
        self.assertIn('More info', xanh[0])
        lua = [d for d in dong if 'tường lửa' in d]
        self.assertEqual(len(lua), 1, lua)                                     # hộp tường lửa: một dòng (R4, chưa xác minh)
        self.assertIn('Hủy', lua[0])
        tat = [d for d in dong if 'Ứng dụng khởi động' in d]
        self.assertEqual(len(tat), 1, tat)                                     # tự chạy bật sẵn, một dòng chỗ tắt (Q4)
        self.assertIn('Trình quản lý tác vụ', tat[0])
        self.assertTrue(any('Syncthing' in d and 'kèm' in d for d in dong))    # Syncthing đi kèm, không cài riêng
        self.assertTrue(any('lối tắt' in d and 'Desktop' in d for d in dong))  # mở lại bằng lối tắt (Q5)
        self.assertIn('Internet', g)                                           # đồng bộ trong văn phòng cần Internet (CHK017)
        self.assertIn('DUNG-HANG-NGAY', g)                                     # hướng dẫn dùng hằng ngày ở đâu (R8)
        self.assertIn(CHO_CAI + '\\tram.json', g)                              # cài lại: tram.json ở chỗ mới (CHK019)

    def test_huong_dan_nhan_vien(self):
        n = doc(*NHAN_VIEN)
        self.assertIn(CHO_CAI + '\\tram.json', n)                              # :85 chỗ tram.json mới
        self.assertIn('Ứng dụng khởi động', n)
        self.assertTrue(any('lối tắt' in d and 'Desktop' in d for d in n.splitlines()))
        mac = [d for d in n.splitlines() if 'Mac' in d]
        self.assertEqual(len(mac), 1, mac)                                     # một dòng Mac (QĐ-3, CHK030)
        self.assertIn('chưa có Bàn Việc', mac[0])

    def test_dung_hang_ngay_loi_tat(self):
        h = doc(*HANG_NGAY)
        dong = h.splitlines()
        mo = [d for d in dong if 'Không thấy cửa sổ Bàn Việc' in d]
        self.assertEqual(len(mo), 1, mo)
        self.assertIn('lối tắt', mo[0])                                        # :91
        gui = h.split('## Gửi giấy tờ lên máy chủ', 1)[1].strip().splitlines()[0]
        self.assertIn('lối tắt', gui)                                          # :11
        self.assertIn('Desktop', gui)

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

    def test_khong_con_chu_cu_ve_goi_va_cho_cai(self):
        for tep in (README, SO_TAY):                                           # analyze C5: README :9, sổ tay :153
            self.assertNotIn('làm lại gói tải về', doc(*tep), '/'.join(tep))
        self.assertNotIn('mở `tram.json` cạnh `BanViec.exe`', doc(*NHAN_VIEN))  # analyze C5: NHAN-VIEN :83, chỗ cài mới
        self.assertIn('tự làm lại', [d for d in doc(*SO_TAY).splitlines() if 'máy chủ tự dựng' in d][0])

    def test_tat_may_luc_cho_duyet(self):
        dong = [d for d in doc(*GUI_KEM).splitlines() if 'đang chờ duyệt' in d]   # analyze U15
        self.assertEqual(len(dong), 1, dong)
        self.assertIn('lối tắt', dong[0])

    def test_cong_cu_va_phuc_hoi(self):
        self.assertIn('app/' + TEP_CAI, doc(*README))
        dong = [d for d in doc(*PHUC_HOI).splitlines() if d.startswith('| `_DAU-NAO\\app\\build`')]
        self.assertEqual(len(dong), 1, dong)
        self.assertIn(TEP_CAI, dong[0])


if __name__ == '__main__':
    unittest.main()
