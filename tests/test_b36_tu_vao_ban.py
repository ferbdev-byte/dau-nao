# -*- coding: utf-8 -*-
"""B36: nhân viên tự vào bàn, không cần danh sách Gmail (specs/036-b36-tu-vao-ban).

Họ tên do Bàn Việc gửi là dữ liệu không tin: cùng một luật ở máy chủ, Bàn Việc và Apps Script (bài Apps Script ở cong-cu/drive-chuan-bi/kiem-thu.js).
Máy chủ không ghi gì lên Google: chỉ mở trang xác nhận của tài khoản mẹ trên trình duyệt của chính nó.
Chạy riêng: python van-phong/test_server.py test_b36_tu_vao_ban."""
import unicodedata

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu import drive_nhac

import lo_drive  # noqa: E402  (bản chép luật họ tên trên Bàn Việc)

DUNG = [                                    # (nhập, kết quả đã chuẩn)
    ('Nguyễn Thị Mẫu', 'Nguyễn Thị Mẫu'),
    ('  Nguyễn   Thị  NhanvienD  ', 'Nguyễn Thị Mẫu'),
    (unicodedata.normalize('NFD', 'Võ Ngọc Cường'), 'Võ Ngọc Cường'),
    ('Lê Bá', 'Lê Bá'),
    ('ĐẶNG VĂN ĐỨC', 'ĐẶNG VĂN ĐỨC'),
]
SAI = ['', ' ', 'A', 'An', 'Lý',                         # quá ngắn, hay không ra Gmail chuẩn (phần tên dưới 3 chữ)
       'x' * 61, 'Nguyễn Văn An Bình Minh Quang Huy Long Thành',   # quá dài, Gmail chuẩn quá 26 chữ
       'NhanvienD2', 'NhanvienD/An', 'NhanvienD\\An', 'NhanvienD..An', '..', 'NhanvienD.An', 'NhanvienD-Anh', "O'Neil",
       'NhanvienD\u200bAn', 'NhanvienD\u202eAn', 'NhanvienD\nAn', 'NhanvienD\tAn', 'NhanvienD\u00a0An', 'NhanvienD\x00An', 'NhanvienD <b>An',
       None, 5, ['Nguyễn Thị Mẫu'], b'Nguyen Thi Mau']


class LuatHoTen(unittest.TestCase):
    """data-model.md mục 1: luật họ tên tự nhập, giống nhau ở máy chủ và Bàn Việc."""

    def test_dung_luat(self):
        for vao, ra in DUNG:
            self.assertEqual(drive_nhac.ho_ten_tu_nhap(vao), unicodedata.normalize('NFC', ra), repr(vao))
            self.assertEqual(lo_drive.ho_ten_tu_nhap(vao), unicodedata.normalize('NFC', ra), repr(vao))
            self.assertTrue(drive_nhac.gmail_chuan(ra))

    def test_sai_luat(self):
        for vao in SAI:
            self.assertEqual(drive_nhac.ho_ten_tu_nhap(vao), '', repr(vao))
            self.assertEqual(lo_drive.ho_ten_tu_nhap(vao), '', repr(vao))

    def test_hai_ben_cung_gmail(self):
        for vao, ra in DUNG:
            self.assertEqual(drive_nhac.gmail_rut_gon(drive_nhac.gmail_chuan(ra)), lo_drive.gmail_rut_gon(lo_drive.gmail_chuan(ra)))


class LuatTrangGhi(unittest.TestCase):
    """contracts/can-de-y-drive-dk.md bước 4: chỉ nhận đúng địa chỉ /exec của một ứng dụng web Apps Script."""

    def test_dung(self):
        u = 'https://script.google.com/macros/s/AKfycbx_1234567890-abcdefXYZ/exec'
        self.assertEqual(drive_nhac.trang_ghi_hop_le(u), u)
        self.assertEqual(drive_nhac.trang_ghi_hop_le('  ' + u + ' '), u)

    def test_sai(self):
        for u in ('', None, 5, 'http://script.google.com/macros/s/AKfycbx_1234567890/exec',
                  'https://script.google.com/macros/s/AKfycbx_1234567890/exec?ban=NhanvienD',
                  'https://script.google.com/macros/s/AKfycbx_1234567890/exec/',
                  'https://script.google.com/macros/s/AKfycbx_1234567890/dev',
                  'https://script.google.com.evil.example/macros/s/AKfycbx_1234567890/exec',
                  'https://evil.example/?https://script.google.com/macros/s/AKfycbx_1234567890/exec',
                  'https://script.google.com/macros/s/AKfy/exec',
                  'https://script.google.com/macros/s/AKfycbx 1234567890/exec',
                  'https://script.google.com/macros/s/AKfycbx_1234567890/exec#x',
                  'file:///C:/Windows/system32/calc.exe'):
            self.assertEqual(drive_nhac.trang_ghi_hop_le(u), '', repr(u))


if __name__ == '__main__':
    unittest.main()
