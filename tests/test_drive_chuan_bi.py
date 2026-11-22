# -*- coding: utf-8 -*-
"""Script chuẩn bị thư mục Drive cho nhân sự (cong-cu/drive-chuan-bi/chuan-bi-thu-muc.gs, Google Apps Script chạy trong tài khoản mẹ):
chạy bộ kiểm cong-cu/drive-chuan-bi/kiem-thu.js trên Drive giả lập bằng Node, không gọi Google. Máy không có Node thì bỏ qua."""
import os
import shutil
import subprocess
import unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KIEM = os.path.join(GOC, 'cong-cu', 'drive-chuan-bi', 'kiem-thu.js')


@unittest.skipUnless(shutil.which('node'), 'máy không có Node')
class DriveChuanBiThuMuc(unittest.TestCase):
    def test_tren_drive_gia_lap(self):
        r = subprocess.run(['node', KIEM], capture_output=True, timeout=120)
        ra = (r.stdout + r.stderr).decode('utf-8', 'replace')
        self.assertEqual(r.returncode, 0, ra)
        self.assertIn('ĐẠT:', ra)
        self.assertNotIn('HỎNG', ra)
