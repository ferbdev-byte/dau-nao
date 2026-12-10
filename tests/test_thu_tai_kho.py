# -*- coding: utf-8 -*-
"""Công cụ đo sức chịu tải khi kho phình to (cong-cu/thu-tai-kho.py, B72): chạy nó với kho giả 300 tệp, xem kho giả có đủ kiểu tệp lộn xộn,
nó đo đủ các phần của ô tìm và dọn kho giả. Chạy riêng: python van-phong/test_server.py test_thu_tai_kho"""
import sqlite3
import subprocess

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)

CONG_CU_KHO = os.path.join(GOC, 'cong-cu', 'thu-tai-kho.py')


class ThuTaiKho(unittest.TestCase):
    def test_do_phan_tim_tren_kho_lon_xon(self):
        tam = tempfile.mkdtemp(prefix='thu-tai-kho-bai-')
        goc, ra, so = os.path.join(tam, 'kho'), os.path.join(tam, 'kq.json'), os.path.join(tam, 'so-giu.db')
        try:
            p = subprocess.run([sys.executable, CONG_CU_KHO, '--so-tep', '300', '--ban', '5', '--khong-markitdown', '--goc', goc, '--ra', ra, '--giu-so', so, '--chu-kb', '4'],
                               capture_output=True, timeout=240, env=dict(os.environ, PYTHONIOENCODING='utf-8'))
            self.assertEqual(p.returncode, 0, p.stderr.decode('utf-8', 'replace')[-2000:])
            with open(ra, encoding='utf-8') as f:
                kq = json.load(f)
            self.assertEqual((kq['kho'], kq['drive']), (240, 60))
            self.assertLess(kq['so_muc_luc']['tong'], 300)             # tệp rác (.bak) có trong kho giả và không vào sổ
            self.assertGreater(kq['so_muc_luc']['tong'], 270)
            k = kq['kho_lon']
            self.assertEqual(sorted(k['tim']), ['1_tu', '3_tu', 'khong_ra', 'khuc_ten'])
            for nhom in k['tim'].values():
                self.assertGreaterEqual(nhom['p95_ms'], nhom['p50_ms'])
                self.assertGreaterEqual(nhom['so'], 20)
            self.assertEqual(list(k['tim']['khong_ra']['bac']), ['khong-ra'])       # câu gõ bừa đi hết mọi bậc, kể cả quét khúc tên
            self.assertGreater(k['tim']['khuc_ten']['bac'].get('like', 0), 0)       # khúc giữa tên: chỉ bậc LIKE bắt được
            self.assertGreater(k['tim']['1_tu']['bac'].get('du-tu', 0), 0)
            self.assertGreaterEqual(k['do_tre']['luot'], 1)                         # file mới phải qua ít nhất một lượt quét mới tìm được
            self.assertLess(k['do_tre']['luot'], 50)
            self.assertGreater(k['do_tre']['giay_cham_nhat'], k['do_tre']['giay_may'])
            self.assertGreater(k['tim_khi_ghi']['doc_lai'], 0)
            self.assertIn('bi_khoa', k['tim_khi_ghi'])
            self.assertEqual(sorted(k['truy_van_nen']), ['ban_chep', 'can_gan', 'chot_ngay', 'drive_moi', 'ke_thua', 'luu_cung_bam', 'theo_loai', 'thong_ke'])
            self.assertEqual((k['tim_khi_doc_dau']['bi_khoa'], k['tim_khi_doc_dau']['loi_quet']), (0, ''))   # kho nhỏ: tìm không bao giờ bị lượt đọc đầu khoá
            self.assertGreaterEqual(k['tim_khi_doc_dau']['luot'], 1)
            self.assertTrue(k['state_cham'] and all(len(x) == 2 and x[1] >= 0 for x in k['state_cham']))     # hàm nào của máy chủ tốn giờ nhất khi dựng /api/state
            self.assertIn('web.py:snapshot', [x[0] for x in k['state_cham']])
            c = sqlite3.connect(so)                                                 # --giu-so: sổ của kho giả được chép ra, mở được, đủ dòng
            try:
                self.assertEqual(c.execute('SELECT COUNT(*) FROM tl').fetchone()[0], k['so']['dong'])
                dai, tat = c.execute("SELECT SUM(length(tim.chu) >= 3500), COUNT(*) FROM tl JOIN tim ON tim.rowid = tl.id WHERE lower(tl.duong) LIKE '%.txt'").fetchone()
                self.assertGreater(tat, 10)
                self.assertGreaterEqual(dai, tat - 2)                                 # --chu-kb 4: mỗi tệp có chữ dài cỡ một tài liệu thật, không chỉ vài dòng
            finally:
                c.close()
            self.assertGreater(k['ocr']['tep'], 0)                                  # ảnh và PDF scan của kho giả
            self.assertFalse(k['ocr']['do_that'])                                   # không nêu --ocr-python thì không chạy OCR
            self.assertGreater(k['so']['dong'], 270)
            self.assertGreater(k['so']['db_mb'], 0)
            self.assertIn(k['so']['journal_mode'], ('delete', 'wal'))
            self.assertFalse(os.path.exists(goc))                                   # kho giả đã dọn
        finally:
            shutil.rmtree(tam, ignore_errors=True)
