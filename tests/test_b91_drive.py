# -*- coding: utf-8 -*-
"""B91 (Drive): nhật ký kéo Drive (C:\\rclone\\drive.log) chưa bao giờ xoay, rclone chỉ ghi thêm. Quá 5 MB thì thành .1 trước lượt kéo;
phát hiện quá tải của B90 vẫn đọc đúng phần lượt mới ghi.
Chạy: python van-phong/test_server.py test_b91_drive"""
from khung import *  # noqa: F401,F403
from unittest import mock

from thienkhu import vong  # noqa: E402
from thienkhu.phong import drive as drv  # noqa: E402


class B91Drive(unittest.TestCase):
    def test_nhat_ky_keo_xoay_vong(self):
        kho = tempfile.mkdtemp(dir=TMP)
        ph = drv.TaiLieuDrive(kho, chay=lambda lenh, het: 0, nhat_ky=os.path.join(kho, 'drive.log'), lap=900, lap_ngoai=3600)
        with open(ph.nhat_ky, 'wb') as f:
            f.write(b'cu: rateLimitExceeded\n' * (vong.LOG_TOI_DA // 20))

        def keo(rc, nguon, now):
            with open(ph.nhat_ky, 'a', encoding='utf-8') as f:
                f.write('2026/12/13 10:00:01 ERROR : googleapi: Error 403: User Rate Limit Exceeded, userRateLimitExceeded\n')
        ph._keo.acquire()
        with mock.patch.object(ph, '_keo_het', keo):
            ph._lam_keo('rclone', [{'ten': 'x'}], time.time())
        self.assertGreaterEqual(os.path.getsize(ph.nhat_ky + '.1'), vong.LOG_TOI_DA)
        self.assertLess(os.path.getsize(ph.nhat_ky), 200)
        self.assertEqual(ph._lui, drv.LUI_DAU)          # quá tải của lượt này vẫn thấy sau khi xoay
        ph._keo.acquire()
        with mock.patch.object(ph, '_keo_het', lambda *a: None):
            ph._lam_keo('rclone', [{'ten': 'x'}], time.time())
        self.assertEqual(ph._lui, 0)                    # tệp nhỏ: không xoay, dòng của lượt trước không tính


if __name__ == '__main__':
    unittest.main()
