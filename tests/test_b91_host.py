# -*- coding: utf-8 -*-
"""B91 (Host): lỗi phần mềm tìm thấy khi đọc nhật ký máy host ngày 13/12/2026.

1. Máy chủ chạy bằng pythonw không có stderr: chết cứng thì không để dấu vết. server.py bật faulthandler vào server.log.sap (git bỏ qua).
2. Sổ mục lục: tai_lieu.mo dựng bảng lỗi giữa chừng thì đóng kết nối, không giữ tệp sổ.
(Marketing vào ca sau mỗi lần khởi động: test_ke_toan.test_phong_marketing_noi_vai_ky_nang_va_tro_ly.)
Chạy: python van-phong/test_server.py test_b91_host"""
import fnmatch
import sqlite3

from khung import *  # noqa: F401,F403


class B91Host(unittest.TestCase):
    def test_may_chu_chet_cung_de_lai_dau_vet(self):
        with open(os.path.join(HERE, 'server.py'), encoding='utf-8') as f:
            src = f.read()
        self.assertIn("faulthandler.enable(open(os.path.join(mc.nen.HERE, 'server.log.sap'), 'a'))", src)
        self.assertIn('mc.nen.logerr()', src.split('srv.serve_forever()')[1][:200])
        with open(os.path.join(GOC, '.gitignore'), encoding='utf-8') as f:
            bo = [x.strip() for x in f if x.strip() and not x.startswith('#')]
        self.assertTrue(any(fnmatch.fnmatch('van-phong/server.log.sap', x) for x in bo), 'tệp dấu vết làm cây git bẩn thì máy host thôi tự cập nhật')

    def test_mo_so_hong_dong_ket_noi(self):
        p = os.path.join(TMP, 'b91-so-hong.db')
        with open(p, 'wb') as f:
            f.write(b'khong phai so sqlite' * 100)
        with self.assertRaises(sqlite3.DatabaseError) as cm:
            tai_lieu.mo(p)
        self.assertIsNotNone(cm.exception)      # giữ lỗi (và khung của mo) còn sống: kết nối chưa đóng thì Windows không cho xoá tệp
        os.remove(p)
        self.assertFalse(os.path.exists(p))


if __name__ == '__main__':
    unittest.main()
