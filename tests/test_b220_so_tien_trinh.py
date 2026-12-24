# -*- coding: utf-8 -*-
"""B220: Windows bỏ hai bit thấp của số tiến trình, nên OpenProcess(4242) mở tiến trình 4240 nếu nó đang chạy.
Bước dọn tạm lúc khởi động (phuc_hoi._song) so lại số thật: số không chia hết cho 4 không có tiến trình nào.
Trước đây test_phuc_hoi (tạm giả số 4242) hỏng trên Host mỗi khi có tiến trình 4240 (B151, 22/12), và lượt tự cập nhật
hỏng một bài là Host không nhận bản mới.
Chạy: python van-phong/test_server.py test_b220_so_tien_trinh"""
import subprocess

from khung import *  # noqa: F401,F403


@unittest.skipUnless(os.name == 'nt', 'chỉ Windows bỏ hai bit thấp của số tiến trình')
class B220SoTienTrinhLe(unittest.TestCase):
    def test_so_le_canh_tien_trinh_song_la_khong_co(self):
        con = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])
        self.addCleanup(lambda: con.poll() is None and (con.kill(), con.wait()))
        song = mc.phuc_hoi._song
        self.assertTrue(song(con.pid))
        self.assertEqual([song(con.pid + i) for i in (1, 2, 3)], [False] * 3)   # mã cũ: cả ba mở ra chính con, nên là "còn sống"
        con.kill()
        con.wait()
        self.assertFalse(song(con.pid))


if __name__ == '__main__':
    unittest.main()
