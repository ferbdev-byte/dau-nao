# -*- coding: utf-8 -*-
"""cong-cu/dien-tap-phuc-hoi.py khi repo đang ở HEAD rời: không có --nhanh thì dừng ngay bằng lời rõ (git clone --branch không
nhận mã commit), trước khi tạo thư mục diễn tập hay lấy mã. Có --nhanh, hay repo đang ở một nhánh, thì không chặn.
Không chạy diễn tập thật: mkdtemp, lay_ma, tim_rclone, trong_kho được giả. Repo git tạm nằm trong thư mục tạm riêng."""
import importlib.util
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEP = os.path.join(GOC, 'cong-cu', 'dien-tap-phuc-hoi.py')
HAN_GIT = 30


def nap():
    spec = importlib.util.spec_from_file_location('dien_tap_head_roi_thu', TEP)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class DungGia(Exception):
    """Giả trong_kho ném lỗi này: diễn tập đã qua bước chọn nhánh, dừng ở đây."""


class DienTapHeadRoi(unittest.TestCase):

    def setUp(self):
        self.m = nap()
        self.tam = tempfile.mkdtemp(prefix='thu-head-roi-')
        self.addCleanup(self.da_don)                     # dọn chạy theo thứ tự ngược: bước này chạy sau xoa_cay
        self.addCleanup(self.m.xoa_cay, self.tam)        # gỡ cả tệp chỉ đọc (đối tượng git trên Windows)
        self.dich = os.path.join(self.tam, 'dien-tap')     # chưa có: diễn tập không được tạo nó khi dừng

    def da_don(self):
        self.assertFalse(os.path.exists(self.tam), 'bài phải xoá hết thư mục tạm %s' % self.tam)

    def repo(self, roi):
        """Repo git tạm, một commit; roi=True thì tách HEAD. Diễn tập gọi 'git' theo PATH nên tìm git theo PATH."""
        exe = shutil.which('git')
        if not exe:
            self.skipTest('không tìm thấy lệnh git trên PATH (dien-tap-phuc-hoi.py gọi git theo PATH)')
        r = os.path.join(self.tam, 'repo')
        env = dict(os.environ, GIT_TERMINAL_PROMPT='0')
        lenh = [['init', '-q', '-b', 'main', r],
                ['-C', r, '-c', 'user.email=mau@example.invalid', '-c', 'user.name=Nguoi Mau', 'commit', '-q', '--allow-empty', '-m', 'mau']]
        if roi:
            lenh.append(['-C', r, 'checkout', '-q', '--detach'])
        for args in lenh:
            try:
                p = subprocess.run([exe] + args, stdin=subprocess.DEVNULL, capture_output=True, timeout=HAN_GIT, env=env,
                                   creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            except (OSError, subprocess.TimeoutExpired) as e:
                self.skipTest('lệnh git không chạy được: %s' % e)
            if p.returncode:
                self.skipTest('git %s mã thoát %d: %s' % (args[0], p.returncode, p.stderr.decode('utf-8', 'replace')[:200]))
        self.m.DAY = r
        return r

    def chay(self, argv, trong_kho=None):
        """Gọi main với mkdtemp, lay_ma, tim_rclone giả; trả (SystemExit hay None, lời gọi mkdtemp, lời gọi lay_ma)."""
        tk = trong_kho or self.m.trong_kho
        with mock.patch.object(self.m.tempfile, 'mkdtemp', side_effect=AssertionError('mkdtemp không được gọi')) as mk, \
                mock.patch.object(self.m, 'lay_ma', return_value=(False, 'giả')) as lm, \
                mock.patch.object(self.m, 'tim_rclone', return_value=None), \
                mock.patch.object(self.m, 'trong_kho', side_effect=tk):
            try:
                self.m.main(argv)
            except SystemExit as e:
                return e, mk.call_count, lm.call_count
        return None, mk.call_count, lm.call_count

    def kiem_loi_c5(self, e, mk, lm):
        self.assertIsNotNone(e, 'phải dừng bằng SystemExit')
        loi = str(e.code)
        self.assertIn('HEAD rời', loi)
        self.assertIn('--nhanh <tên nhánh>', loi)
        self.assertIn('git clone --branch không nhận mã commit', loi)
        self.assertIn(self.m.DAY, loi)
        self.assertFalse(os.path.exists(self.dich), 'không được tạo thư mục diễn tập trước khi dừng')
        self.assertEqual((mk, lm), (0, 0), 'không được gọi mkdtemp hay lay_ma')

    def test_head_roi_khong_nhanh_thi_dung_truoc(self):
        self.repo(roi=True)
        self.kiem_loi_c5(*self.chay(['--thu-muc', self.dich]))

    def test_head_roi_khong_thu_muc_cung_dung_truoc_mkdtemp(self):
        self.repo(roi=True)
        self.kiem_loi_c5(*self.chay([]))

    def test_git_nem_oserror_ra_cung_loi(self):
        self.m.DAY = os.path.join(self.tam, 'khong-co-repo')
        that = subprocess.run

        def gia(cmd, *a, **k):
            if cmd and cmd[0] == 'git':
                raise FileNotFoundError('không có git')
            return that(cmd, *a, **k)
        with mock.patch.object(self.m.subprocess, 'run', side_effect=gia):
            self.kiem_loi_c5(*self.chay(['--thu-muc', self.dich]))

    def test_co_nhanh_thi_khong_chan(self):
        self.repo(roi=True)

        def dung(d):
            raise DungGia(d)
        with self.assertRaises(DungGia):
            self.chay(['--thu-muc', self.dich, '--nhanh', 'main'], trong_kho=dung)

    def test_dang_o_nhanh_thi_khong_chan(self):
        self.repo(roi=False)

        def dung(d):
            raise DungGia(d)
        with self.assertRaises(DungGia):
            self.chay(['--thu-muc', self.dich], trong_kho=dung)


if __name__ == '__main__':
    unittest.main()
