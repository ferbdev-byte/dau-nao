# -*- coding: utf-8 -*-
"""Hướng dẫn nhân sự cho luồng Trạm tự lo Google Drive (specs 005, nhóm W3: T012): docs/HUONG-DAN-DRIVE-CHUAN-BI.md mục "Nhân sự (một lần)".

B24-7: các bài thẻ "Chuẩn bị máy làm việc" chạy mã trang Bàn Việc cũ (ui.js, ban-viec.js) gỡ cùng trang cũ; thẻ đó trên trang mới kiểm ở
tests/test_b24_man_vao_may.py, tests/test_b24_man_may_tro_ly.py (bảng bài thay ở tests/test_b24_bai_cu.py)."""
import os
import re
import unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HUONG_DAN = os.path.join(GOC, 'docs', 'HUONG-DAN-DRIVE-CHUAN-BI.md')


def doc(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


class TrangLoDriveHuongDan(unittest.TestCase):
    """docs/HUONG-DAN-DRIVE-CHUAN-BI.md mục "Nhân sự (một lần)": đúng ba việc, cú bấm bắt buộc, cách cũ chỉ là dự phòng (FR-020)."""

    def muc(self):
        m = re.search(r'^## Nhân sự \(một lần\)\n(.*?)(?=^## )', doc(HUONG_DAN), re.S | re.M)
        self.assertTrue(m, 'không thấy mục Nhân sự (một lần)')
        return m.group(1)

    def test_dung_ba_viec(self):
        m = self.muc()
        dau = m.split('\n### ')[0]                                                        # phần trước các mục con
        viec = re.findall(r'^(\d+)\. (.*)$', dau, re.M)
        self.assertEqual([v[0] for v in viec], ['1', '2', '3'], viec)
        for (_, cau), can in zip(viec, (r'^\*\*Tải Trạm', r'^\*\*Đăng nhập Trạm', r'^\*\*Đăng nhập Google một lần')):
            self.assertRegex(cau, can)

    def test_cu_bam_bat_buoc_va_dieu_kien(self):
        m = self.muc()
        for c in ('Google LLC', 'Đăng nhập bằng trình duyệt', 'Thêm lối tắt', 'drive_chi_ban', 'giao_dien_moi', 'CHƯA XÁC MINH', 'OAuth'):
            self.assertIn(c, m)

    def test_cach_cu_chi_la_du_phong(self):
        m = self.muc()
        self.assertIn('dự phòng', m)
        self.assertGreater(m.find('Mở email Google'), m.find('dự phòng'))
        self.assertNotIn('Luồng này không cần Bàn Việc, Syncthing hay Trạm', m)
        self.assertIn('không đi qua Trạm', m)                                             # analyze F9: Trạm chỉ chuẩn bị máy một lần

    def test_dieu_kien_dong_bo_va_syncthing(self):
        """Review W3 NS1: Trạm nhận mã thư mục bàn qua hộp thư đồng bộ, nên máy phải ghép đồng bộ; tài liệu hằng ngày không đi qua Trạm hay Syncthing."""
        m = self.muc()
        self.assertIn('Tài liệu hằng ngày không đi qua Trạm hay Syncthing', m)
        self.assertNotIn('không cần Syncthing', m)
        self.assertRegex(m, r'(?m)^- Máy nhân sự đã ghép đồng bộ với máy chủ.*thư mục làm việc đã về máy')
        self.assertIn('docs/HUONG-DAN-NHAN-VIEN.md', m)

    def test_dieu_kien_dong_du_hay_da_lam(self):
        """Converge T018: máy chủ kéo dòng ĐỦ hay ĐÃ LÀM (van-phong/thienkhu/phong/drive.py BANG_XONG), nên điều kiện thứ hai nêu cả hai."""
        m = self.muc()
        self.assertRegex(m, r'(?m)^- Bàn nằm trong trần `drive_chi_ban` và có dòng `ĐỦ` hay `ĐÃ LÀM` trên trang Nhân sự')


if __name__ == '__main__':
    unittest.main()
