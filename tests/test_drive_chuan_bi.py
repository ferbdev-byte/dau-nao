# -*- coding: utf-8 -*-
"""Script chuẩn bị thư mục Drive cho nhân sự (cong-cu/drive-chuan-bi/chuan-bi-thu-muc.gs, Google Apps Script chạy trong tài khoản mẹ):
chạy bộ kiểm cong-cu/drive-chuan-bi/kiem-thu.js trên Drive giả lập bằng Node, không gọi Google. Máy không có Node thì bỏ qua."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unicodedata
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


@unittest.skipUnless(shutil.which('node'), 'máy không có Node')
class DriveChuanBiNoiHaiDau(unittest.TestCase):
    """Spec 018 R11: chuỗi trạng thái script bản 6 sinh ra trên Drive giả đi qua đúng luật nhận dòng và tên cột của máy chủ (đọc từ mã máy chủ, không chép tay)."""

    def test_trang_thai_qua_luat_may_chu(self):
        sys.path.insert(0, os.path.join(GOC, 'van-phong'))
        from thienkhu.phong.drive import BANG_COT, BANG_HO_TEN, BANG_XONG
        with tempfile.TemporaryDirectory() as tam:
            tep = os.path.join(tam, 'xuat.json')
            r = subprocess.run(['node', KIEM], capture_output=True, timeout=180, env=dict(os.environ, KIEM_THU_XUAT_TRANG_THAI=tep))
            self.assertEqual(r.returncode, 0, (r.stdout + r.stderr).decode('utf-8', 'replace'))
            with open(tep, encoding='utf-8') as f:
                ds = json.load(f)
        tieu = [x['tieuDe'] for x in ds if 'tieuDe' in x]
        self.assertTrue(tieu)
        for td in tieu:
            self.assertEqual(tuple(td[:4]), BANG_COT, td)
            self.assertEqual(td.count(BANG_HO_TEN), 1, td)
        dong = [x for x in ds if 'trangThai' in x]
        du = [x for x in dong if x['duCauTruc']]
        self.assertTrue(du)
        for x in du:
            self.assertTrue(unicodedata.normalize('NFC', x['trangThai']).startswith(BANG_XONG), x)
        cac = ' '.join(x['trangThai'] for x in dong)
        for chu in ('CHỜ GMAIL', 'Gmail tự điền', 'LỖI GMAIL', 'Thiếu họ và tên'):
            self.assertIn(chu, cac)
        # ca 11 sửa (F1): dòng đủ cấu trúc, Gmail khác dạng bị Google từ chối
        self.assertTrue(any('LỖI GMAIL: Google không cho cấp quyền' in x['trangThai'] for x in du), du)
