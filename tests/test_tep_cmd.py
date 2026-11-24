# -*- coding: utf-8 -*-
"""Tệp .cmd, .bat của repo viết theo cmd.exe: không có /dev/null (cmd.exe hiểu thành đường dẫn, dòng lệnh hỏng).
Chỉ đọc tệp git đang theo dõi (git ls-files), không duyệt cây: trên máy host có tệp .cmd ngoài git trong app\\ và Cho-xoa\\.
Không chạy tệp nào. Không có git hay thư mục không phải bản lấy từ git thì bỏ qua kèm lý do."""
import os
import shutil
import subprocess
import unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HAN_GIT = 30   # giây mỗi lệnh git
BAT = 'cong-cu/Bat-trung-tam.cmd'


def chuan(p):
    return os.path.normcase(os.path.realpath(p))


class TepCmdKhongDevNull(unittest.TestCase):

    def tep_cmd(self):
        """Danh sách tệp .cmd, .bat git đang theo dõi (đường dẫn dạng a/b); bỏ qua bài khi không dùng được git."""
        exe = shutil.which('git')
        if not exe and os.path.isfile(r'C:\Program Files\Git\cmd\git.exe'):
            exe = r'C:\Program Files\Git\cmd\git.exe'
        if not exe:
            self.skipTest('không tìm thấy lệnh git')
        env = dict(os.environ, GIT_TERMINAL_PROMPT='0')

        def chay(*args):
            try:
                r = subprocess.run([exe, '-C', GOC] + list(args), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, timeout=HAN_GIT, env=env,
                                   creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            except (OSError, subprocess.TimeoutExpired) as e:
                self.skipTest('lệnh git không chạy được: %s' % e)
            if r.returncode:
                self.skipTest('thư mục không phải bản lấy từ git (git mã thoát %d)' % r.returncode)
            return r.stdout.decode('utf-8', 'replace')

        goc_git = chay('rev-parse', '--show-toplevel').strip()
        if chuan(goc_git) != chuan(GOC):
            self.skipTest('gốc git (%s) không phải gốc repo' % goc_git)
        return sorted(p for p in chay('ls-files', '-z', '--', '*.cmd', '*.bat', '*.CMD', '*.BAT').split('\0') if p)

    def doc(self, p):
        with open(os.path.join(GOC, *p.split('/')), 'rb') as f:
            return f.read()

    def test_khong_tep_nao_co_dev_null(self):
        ds = self.tep_cmd()
        self.assertIn(BAT, ds, 'git phải theo dõi %s' % BAT)
        co = [p for p in ds if b'/dev/null' in self.doc(p)]
        self.assertEqual(co, [], 'tệp cmd còn /dev/null (cmd.exe không hiểu, dùng nul): %s' % ', '.join(co))

    def test_bat_trung_tam_dong_6_dung_nul(self):
        self.tep_cmd()
        dong = self.doc(BAT).split(b'\r\n')
        self.assertEqual(dong[5], b'where pythonw >nul 2>nul && (start "" pythonw "%F%" & exit /b 0)', BAT + ' dòng 6')

    def test_bat_trung_tam_giu_crlf(self):
        self.tep_cmd()
        b = self.doc(BAT)
        self.assertTrue(b.endswith(b'\r\n'), BAT + ' phải kết thúc bằng CRLF')
        self.assertEqual(b.count(b'\n'), b.count(b'\r\n'), BAT + ' phải giữ CRLF ở mọi dòng')
        self.assertEqual(len(b.split(b'\r\n')), 9, BAT + ' giữ đúng 8 dòng')


if __name__ == '__main__':
    unittest.main()
