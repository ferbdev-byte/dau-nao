# -*- coding: utf-8 -*-
"""Phòng Sao Lưu (thienkhu/phong/thu_kho.py, thienkhu/may_chu/sao_luu.py): sổ từng lượt theo từng nơi nhận, lý do hỏng,
thử khôi phục bằng mã băm SHA-256, sao lưu tự động chỉ sau khi thử khôi phục đạt, lượt còn chạy qua lần khởi động lại, bộ lọc phạm vi,
ứng dụng Google riêng, mã hoá. rclone được giả lập: không chạy rclone thật, không gọi mạng.
Chạy riêng: python van-phong/test_server.py test_sao_luu"""
import datetime
import shutil
import tempfile

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu.phong import thu_kho  # noqa: E402
from thienkhu.phong.thu_kho import ThuKho, doc_nhat_ky  # noqa: E402

OK_LOG = ('2026/11/21 22:00:01 INFO  : Nhan-vien/An/Hop dong 01.docx: Copied (new)\n'
          '2026/11/21 22:00:02 INFO  : quota has been exceeded.docx: Copied (new)\n'          # tên tệp có chữ giống lỗi: không làm lượt thành hỏng
          '2026/11/21 22:00:03 INFO  : DIEU-LE.md: Copied (replaced existing)\n'
          '2026/11/21 22:00:04 INFO  : \nTransferred:        1.2 MiB / 1.2 MiB, 100%\nChecks:               494 / 494, 100%\nTransferred:            3 / 3, 100%\n')


class SaoLuuNhatKy(unittest.TestCase):
    """Đọc đoạn nhật ký rclone của một lượt: số tệp, lý do hỏng."""

    def test_dem_tep_va_doc_ly_do_hong(self):
        self.assertEqual(doc_nhat_ky(OK_LOG), {'chep': 3, 'kiem': 494, 'loi': None, 'loai': ''})
        for loai, dong in (
                ('mang', 'ERROR : a.docx: Failed to copy: Post "https://www.googleapis.com/upload": dial tcp: lookup www.googleapis.com: no such host'),
                ('het-cho', "ERROR : a.docx: Failed to copy: googleapi: Error 403: The user's Drive storage quota has been exceeded., storageQuotaExceeded"),
                ('het-cho', 'ERROR : a.docx: Failed to copy: write E:\\SaoLuu\\Kho\\a.docx: There is not enough space on the disk.'),
                ('quyen', 'CRITICAL: Failed to create file system for "saoluu:Kho": oauth2: cannot fetch token: 400 Bad Request'),
                ('mat-dich', 'ERROR : : error reading destination root directory: directory not found'),
                ('gioi-han', 'ERROR : a.docx: Failed to copy: googleapi: Error 403: User rate limit exceeded., userRateLimitExceeded')):
            self.assertEqual(doc_nhat_ky('2026/11/21 22:00:01 ' + dong + '\nErrors:                 1 (retrying may help)\n')['loai'], loai, dong)
        self.assertEqual(doc_nhat_ky('ERROR : x: Failed to copy: lạ\nErrors: 2\n')['loi'], 2)
        self.assertEqual(thu_kho.chu_loi({'dich': 'cloud', 'loai': '', 'ma': 7}), 'rclone báo lỗi (mã 7), xem C:\\rclone\\backup.log')
        self.assertEqual(thu_kho.luat(['*cookie*', '+ /a/**', '- b']), ['- *cookie*', '+ /a/**', '- b'])

    def test_bo_loc_pham_vi_sao_luu(self):
        loc = list(srv.BK_LOC)
        self.assertEqual(loc[-4:], ['+ /_DAU-NAO/Nhat-ky/**', '+ /_DAU-NAO/Bao-cao/**', '+ /_DAU-NAO/*', '- /_DAU-NAO/**'])   # trong _DAU-NAO chỉ chép dữ liệu chạy
        for g in srv.SENS_GLOBS:
            self.assertLess(loc.index(g), loc.index('+ /_DAU-NAO/Nhat-ky/**'), g)      # tệp tên giống bí mật bị bỏ ở mọi nơi, kể cả trong Nhat-ky
        self.assertEqual(list(srv.BK_LOC_CLOUD), ['/Luu-tru/Mat/**', '_hop-thu/tai-khoan/**'])


class SaoLuu(unittest.TestCase):
    def setUp(self):
        self.goc = tempfile.mkdtemp(dir=TMP)
        self.kho = os.path.join(self.goc, 'Kho')
        os.makedirs(os.path.join(self.kho, '_DAU-NAO', 'Nhat-ky'))
        viet(os.path.join(self.kho, 'DIEU-LE.md'), '# Điều lệ thử\nChỉ làm việc giấy tờ.\n')
        viet(os.path.join(self.kho, 'Nhan-vien', 'An', 'Hop dong 01.docx'), 'x' * 50)
        self.log = os.path.join(self.goc, 'rclone', 'backup.log')
        self.ban = os.path.join(self.goc, 'ban-sao')           # bản sao lưu giả: lệnh copy giả chép kho vào đây
        self.st = {'dich': ('rclone.exe', True, None), 'goi': [], 'bao': [], 'nhan': [], 'ma': {'cloud': 0, 'ngoai': 0}, 'log': {}, 'dau': []}

    def key(self, duong):
        return 'ngoai' if duong.startswith('E:') else 'cloud'

    def chay_chep(self, lenh, het_gio, khi_chay=None):
        self.st['goi'].append(lenh)
        if khi_chay:
            khi_chay(4321)
            self.st['dau'].append(os.path.exists(self.tk.tep_chay))       # dấu lượt đang chạy có trong lúc chép
        if lenh[1] == 'copy':
            k = self.key(lenh[3])
            if self.st.get('nem'):
                raise self.st['nem']
            shutil.copytree(self.kho, os.path.join(self.ban, k), dirs_exist_ok=True)
            os.makedirs(os.path.dirname(self.log), exist_ok=True)
            with open(self.log, 'a', encoding='utf-8') as f:
                f.write(self.st['log'].get(k, OK_LOG))
            return self.st['ma'][k]
        if lenh[1] == 'copyto':
            nguon, ve = lenh[2], lenh[3]
            k, rel = ('cloud', nguon.split(':Kho/', 1)[1]) if not nguon.startswith('E:') else ('ngoai', nguon.split('\\Kho\\', 1)[1].replace('\\', '/'))
            p = os.path.join(self.ban, k, *rel.split('/'))
            if not os.path.isfile(p):
                return 3
            shutil.copyfile(p, ve)
            return 0
        return 0

    def tao(self, **them):
        d = dict(kho=self.kho, dich=lambda: self.st['dich'], nhat_ky=self.log, remote='saoluu', bo_qua=srv.BK_LOC, bo_qua_cloud=srv.BK_LOC_CLOUD,
                 chay=lambda lenh, het_gio: self.st['goi'].append(lenh) or 0, chay_chep=self.chay_chep, bao=lambda loai, chu: self.st['bao'].append(chu),
                 nhan=lambda chu: self.st['nhan'].append(chu), bao_loi=lambda: None, so=os.path.join(self.goc, 'sao-luu.json'),
                 noi_thu=os.path.join(self.goc, 'Cho-xoa', 'thu-khoi-phuc'), ten_cong_ty='Công ty thử')
        d.update(them)
        self.tk = ThuKho(**d)
        return self.tk

    def cho(self, n=1):
        for _ in range(250):
            if len(self.st['bao']) >= n and not self.tk.khoa.locked():
                return self.st['bao'][n - 1]
            time.sleep(0.02)
        self.fail('phòng Sao Lưu không làm xong')

    def tt(self, now=None):
        self.tk._dich_luc = 0
        return self.tk.kiem(None, now or time.time())

    def test_moi_noi_nhan_mot_so_rieng_va_hong_khong_bi_coi_la_dat(self):
        tk = self.tao()
        self.st['dich'] = ('rclone.exe', True, ('E:\\', 'SAOLUU'))
        self.st['ma']['ngoai'] = 1
        self.st['log']['ngoai'] = '2026/11/21 22:00:05 ERROR : a.docx: Failed to copy: There is not enough space on the disk.\nErrors:                 1\n'
        self.assertIn('Google Drive và ổ ngoài SAOLUU', tk.sao_luu()['msg'])
        chu = self.cho()
        self.assertIn('Google Drive xong (', chu)
        self.assertIn('chép 3 tệp, 494 tệp đã có', chu)
        self.assertIn('ổ ngoài LỖI: Ổ ngoài đã đầy', chu)
        self.assertEqual(self.st['nhan'], ['Sao lưu có lỗi: ổ ngoài LỖI: Ổ ngoài đã đầy'])      # báo người điều hành, không báo là xong
        self.assertEqual(self.st['dau'], [True, True])
        self.assertFalse(os.path.exists(tk.tep_chay))                                      # xong lượt thì bỏ dấu
        cloud, ngoai = self.st['goi']
        self.assertEqual(cloud[:4], ['rclone.exe', 'copy', self.kho, 'saoluu:Kho'])
        self.assertEqual(ngoai[:4], ['rclone.exe', 'copy', self.kho, 'E:\\SaoLuu\\Kho'])
        self.assertEqual(cloud[cloud.index('--backup-dir') + 1][:13], 'saoluu:Kho-cu')       # bản cũ của tệp bị ghi đè giữ trong Kho-cu
        self.assertIn('--ignore-case', cloud)
        loc = [cloud[i + 1] for i, x in enumerate(cloud) if x == '--filter']
        self.assertEqual(loc[:2], ['- /Luu-tru/Mat/**', '- _hop-thu/tai-khoan/**'])          # kho mật, mã băm mật khẩu không lên cloud
        self.assertIn('- *token*', loc)
        self.assertNotIn('- /Luu-tru/Mat/**', ngoai)                                       # ổ ngoài vẫn giữ kho mật
        for x in ('delete', 'purge', 'sync', 'move', 'dedupe', 'cleanup'):
            self.assertNotIn(x, cloud + ngoai)                                             # không bao giờ xoá gì
        t = self.tt()
        self.assertTrue(t['dich']['cloud']['ok'] and not t['dich']['cloud']['hong_gan_nhat'])
        self.assertEqual((t['dich']['ngoai']['ok'], t['dich']['ngoai']['hong_gan_nhat'], t['dich']['ngoai']['chu_loi']), (None, True, 'Ổ ngoài đã đầy'))
        self.assertEqual(t['last'], t['dich']['cloud']['ok'])
        W = {w['ma']: w for w in mien.can_de_y(dict(trang_goc(), backup=t), time.time(), lambda x: 0, True, None)}
        self.assertEqual((W['sao-luu-hong-ngoai']['muc'], W['sao-luu-hong-ngoai']['do']), (mien.CAO, {'do': 'backup'}))
        self.assertEqual(W['chua-thu-khoi-phuc']['do'], {'do': 'backup_thu', 'dich': 'cloud'})
        self.assertNotIn('sao-luu-hong', W)                                                # Google Drive đạt thì không bị báo hỏng
        with open(os.path.join(self.kho, '_DAU-NAO', 'Nhat-ky', 'kiem-sao-luu.txt'), encoding='utf-8') as f:
            self.assertIn('Tệp kiểm tra sao lưu của Công ty thử', f.read())
        the = tk.the(t, time.time())
        self.assertEqual(the['st'], 'wait')
        self.assertIn('Lần sao lưu gần nhất lên ổ ngoài hỏng: Ổ ngoài đã đầy', the['text'])
        self.assertLessEqual(len(the['detail']), 900)

    def test_tu_dong_chi_chay_sau_khi_thu_khoi_phuc_dat(self):
        tk = self.tao()
        L = lambda gio, phut, ngay=21: datetime.datetime(2026, 11, ngay, gio, phut).timestamp()      # noqa: E731
        self.assertIn('Chưa có lượt sao lưu đạt nào', tk.thu_khoi_phuc()['error'])
        tk.sao_luu()
        self.cho()
        self.assertEqual(tk.hen(self.tt(), L(22, 1, 20)), [])                           # chưa thử khôi phục, chưa bật: lịch đêm không chạy
        self.assertIn('Chưa có lần thử khôi phục nào đạt', tk.dat_tu_dong(True)['error'])
        self.assertIn('error', tk.sao_luu(auto=True))
        self.assertIn('Đang thử khôi phục 2 tệp từ Google Drive', tk.thu_khoi_phuc()['msg'])
        self.assertIn('đạt (2/2 tệp khớp mã băm SHA-256)', self.cho(2))
        thu = tk.so['thu'][-1]
        self.assertTrue(thu['dat'])
        self.assertTrue(thu['noi'].startswith(os.path.join(self.goc, 'Cho-xoa', 'thu-khoi-phuc')))
        self.assertEqual(sorted(os.listdir(thu['noi'])), ['DIEU-LE.md', 'kiem-sao-luu.txt'])
        with open(os.path.join(self.kho, 'DIEU-LE.md'), encoding='utf-8') as f:
            self.assertEqual(f.read(), '# Điều lệ thử\nChỉ làm việc giấy tờ.\n')          # không đụng tệp gốc
        self.assertIn('Đã bật sao lưu tự động lúc 22h', tk.dat_tu_dong(True)['msg'])
        t = self.tt(L(9, 0))
        self.assertTrue(t['tu_dong'] and t['dich']['cloud']['lich'])
        self.assertEqual(t['tiep'], L(22, 0))
        self.assertEqual(tk.hen(t, L(22, 1)), ['sao-luu-tu-dong'])
        self.assertEqual(tk.hen(t, L(22, 3)), [])                                       # mỗi ngày một lần
        self.st['dich'] = ('rclone.exe', True, ('E:\\', 'SAOLUU'))                       # ổ ngoài mới cắm, chưa thử khôi phục: lịch đêm chưa chép ra đó
        trong = len(self.st['goi'])
        self.assertIn('Google Drive', tk.sao_luu(auto=True)['msg'])
        self.cho(4)
        self.assertEqual([g[3] for g in self.st['goi'][trong:]], ['saoluu:Kho'])
        tk.sao_luu()                                                                    # chép tay thì ra cả ổ ngoài; nút Thử khôi phục chọn nơi chưa thử đạt
        self.cho(5)
        self.assertIn('từ ổ ngoài', tk.thu_khoi_phuc()['msg'])
        self.assertIn('Thử khôi phục từ ổ ngoài', self.cho(6))
        self.assertTrue(tk.thu_dat('ngoai'))
        tk2 = self.tao()                                                                # máy chủ khởi động lại: sổ còn nguyên
        self.assertTrue(tk2.so['tu_dong'] and tk2.thu_dat('cloud') and tk2.thu_dat('ngoai'))
        self.assertEqual(len(tk2.so['lan']), 4)
        self.assertIn('Đã tắt', tk2.dat_tu_dong(False)['msg'])
        self.assertEqual(tk2.hen(self.tt(L(9, 0)), L(22, 1, 22)), [])

    def test_thu_khoi_phuc_bao_khong_dat_khi_ma_bam_lech(self):
        tk = self.tao()
        tk.sao_luu()
        self.cho()
        viet(os.path.join(self.ban, 'cloud', '_DAU-NAO', 'Nhat-ky', 'kiem-sao-luu.txt'), 'bản sao lưu bị hỏng')
        tk.thu_khoi_phuc()
        self.assertIn('không đạt', self.cho(2))
        self.assertFalse(tk.so['thu'][-1]['dat'])
        self.assertEqual([t['khop'] for t in tk.so['thu'][-1]['tep']], [False, True])
        self.assertEqual(len(self.st['nhan']), 1)                                       # báo người điều hành
        self.assertIn('không đạt', self.st['nhan'][0])
        tk.sao_luu()                                                                    # lượt mới; điều lệ sửa sau lượt đó thì không so được, tệp kiểm tra vẫn so
        self.cho(3)
        sau = time.time() + 60
        os.utime(os.path.join(self.kho, 'DIEU-LE.md'), (sau, sau))
        tk.thu_khoi_phuc()
        self.assertIn('đạt (1/2 tệp khớp', self.cho(4))
        t = tk.so['thu'][-1]['tep']
        self.assertEqual((t[0]['khop'], t[1]['khop'], t[1]['ghi']), (True, None, 'tệp gốc đã sửa sau lượt sao lưu, không so được'))
        self.assertNotEqual(tk.so['thu'][-1]['noi'], tk.so['thu'][-2]['noi'])           # mỗi lần một thư mục mới, không ghi đè

    def test_luot_con_chay_tu_truoc_khi_khoi_dong_lai(self):
        song = [True]
        tk = self.tao(con_song=lambda pid: song[0] and pid == 999)
        os.makedirs(os.path.dirname(tk.tep_chay), exist_ok=True)
        viet(tk.tep_chay, json.dumps({'pid': 999, 'dich': 'cloud', 'bat_dau': time.time() - 600, 'tu_dong': True}))
        self.assertIn('vẫn đang chạy', tk.sao_luu()['error'])                             # không chạy hai lượt cùng lúc
        self.assertTrue(self.tt()['running'])
        self.assertTrue(tk.ban())
        song[0] = False
        self.assertFalse(tk.ban())
        self.assertFalse(os.path.exists(tk.tep_chay))
        lan = tk.so['lan'][-1]
        self.assertEqual((lan['dich'], lan['dat'], lan['loai']), ('cloud', False, 'ngat'))
        self.assertIn('bị ngắt khi máy chủ khởi động lại', self.st['bao'][-1])
        self.assertIn('bị ngắt giữa chừng', self.tt()['dich']['cloud']['chu_loi'])

    def test_qua_gio_thi_dung_va_ghi_hong(self):
        tk = self.tao()

        class TimeoutExpired(Exception):
            pass
        self.st['nem'] = TimeoutExpired()
        tk.sao_luu()
        self.assertIn('Google Drive LỖI: Quá 6 giờ chưa chép xong', self.cho())
        self.assertEqual(tk.so['lan'][-1]['loai'], 'het-gio')
        self.assertFalse(tk.khoa.locked())

    def test_noi_google_drive_bang_ung_dung_rieng(self):
        lenh = []

        def chay_noi(l, het_gio, thay_link):
            lenh.append(l)
            self.st['dich'] = ('rclone.exe', True, None)
            return 0
        self.st['dich'] = ('rclone.exe', False, None)
        tk = self.tao(chay_noi=chay_noi, oauth=lambda: ('123-abc.apps.googleusercontent.com', 'GOCSPX-thu12345'))
        t = self.tt()
        self.assertTrue(t['ung_dung'])                                                    # trước khi nối, trang đã cho biết có ứng dụng riêng hay chưa
        self.assertIn('đã thấy ứng dụng Google riêng của công ty', tk.the(t, time.time())['detail'])
        self.assertNotIn('GOCSPX', json.dumps(t, ensure_ascii=False))                      # trạng thái chỉ biết có hay không, không mang bí mật
        self.assertIn('tài khoản Google dành riêng cho sao lưu', tk.noi_drive()['msg'])
        for _ in range(150):
            if tk._noi['tt'] == 'xong':
                break
            time.sleep(0.02)
        self.assertEqual(lenh[0][-2:], ['client_id=123-abc.apps.googleusercontent.com', 'client_secret=GOCSPX-thu12345'])
        self.assertIn('scope=drive.file', lenh[0])
        self.assertEqual(tk.so['noi_voi'], 'rieng')
        self.assertIn('ứng dụng Google riêng của công ty', self.st['bao'][-1])
        self.assertNotIn('GOCSPX', ' '.join(self.st['bao']))                              # bí mật của ứng dụng không vào nhật ký
        self.st['dich'] = ('rclone.exe', False, None)
        tk2 = self.tao(chay_noi=chay_noi, so=os.path.join(self.goc, 'khac.json'))
        t = self.tt()
        self.assertFalse(t['ung_dung'])
        self.assertIn('chưa thấy tệp google-oauth.json', tk2.the(t, time.time())['detail'])
        tk2.noi_drive()
        for _ in range(150):
            if tk2._noi['tt'] == 'xong':
                break
            time.sleep(0.02)
        self.assertNotIn('client_id', ' '.join(lenh[1]))
        self.assertIn('ứng dụng chung của rclone, sắp bị ngừng', tk2.the(self.tt(), time.time())['detail'])

    def test_ma_hoa_can_remote_ma_hoa(self):
        co = [False]
        tk = self.tao(remote_ma='saoluu-ma', co_remote=lambda ten: co[0] and ten == 'saoluu-ma')
        t = self.tt()
        self.assertEqual((t['cloud'], t['ma_hoa'], t['ma_hoa_thieu']), (False, True, True))
        self.assertIn('Google Drive: đã nối nhưng chưa có remote mã hoá', tk.the(t, time.time())['detail'])
        self.assertIn('Chưa có nơi nhận', tk.sao_luu()['error'])                          # chưa có remote mã hoá thì không chép bản rõ lên cloud
        self.assertEqual([w['ma'] for w in mien.can_de_y(dict(trang_goc(), backup=t), time.time(), lambda x: 0, True, None)], ['sao-luu-ma-hoa'])
        co[0] = True
        tk.sao_luu()
        self.cho()
        g = self.st['goi'][-1]
        self.assertEqual((g[3], g[g.index('--backup-dir') + 1][:16]), ('saoluu-ma:Kho', 'saoluu-ma:Kho-cu'))
        self.assertIn('(mã hoá)', tk.the(self.tt(), time.time())['detail'])

    def test_can_de_y_theo_tung_noi_nhan(self):
        now = 10 * 86400.0
        d = lambda **x: dict({'nhan': 'Google Drive', 'ok': now - 3600, 'chep': 1, 'kiem': 5, 'loi': None, 'chu_loi': '', 'hong_gan_nhat': False,   # noqa: E731
                              'thu_dat': True, 'lich': True, 'qua_han': False}, **x)

        def ma(dich, **them):
            s = dict(trang_goc(), backup=dict({'installed': True, 'cloud': True, 'ext': None, 'last': now, 'tu_dong': True, 'dich': dich}, **them))
            return [(w['ma'], w['muc']) for w in mien.can_de_y(s, now, lambda x: 0, True, None)]
        self.assertEqual(ma({'cloud': d()}), [])
        self.assertEqual(ma({'cloud': d(ok=None, thu_dat=False, lich=False)}, tu_dong=False), [('chua-co-ban-sao', 'vua')])
        self.assertEqual(ma({'cloud': d(thu_dat=False, lich=False)}, tu_dong=False), [('chua-thu-khoi-phuc', 'vua')])
        self.assertEqual(ma({'cloud': d(lich=False)}, tu_dong=False), [('sao-luu-tu-dong-tat', 'vua')])
        self.assertEqual(ma({'cloud': d(qua_han=True)}), [('sao-luu-cu', 'vua')])
        self.assertEqual(ma({'cloud': d(hong_gan_nhat=True, chu_loi='Mất mạng hoặc không tới được Google lúc sao lưu')}), [('sao-luu-hong', 'cao')])
        self.assertEqual(ma({'cloud': d(), 'ngoai': d(nhan='ổ ngoài', ok=None, thu_dat=False, lich=False)}, ext='SAOLUU'), [('chua-co-ban-sao-ngoai', 'vua')])


class SaoLuuMayChu(unittest.TestCase):
    """Phần nối với máy chủ: ứng dụng Google riêng, lệnh từ trang, chờ sao lưu xong mới tự cập nhật."""

    def test_doc_tep_ung_dung_google_rieng(self):
        p = srv.GOOGLE_OAUTH
        self.addCleanup(lambda: os.path.exists(p) and os.remove(p))
        self.assertIsNone(srv.google_oauth())
        viet(p, json.dumps({'installed': {'client_id': '123-abc.apps.googleusercontent.com', 'client_secret': 'GOCSPX-thu12345', 'project_id': 'x'}}))
        self.assertEqual(srv.google_oauth(), ('123-abc.apps.googleusercontent.com', 'GOCSPX-thu12345'))
        for hong in ({'installed': {'client_id': 'khong-phai-google', 'client_secret': 'GOCSPX-thu12345'}},
                     {'installed': {'client_id': '123-abc.apps.googleusercontent.com', 'client_secret': 'a b'}}, ['x']):
            viet(p, json.dumps(hong))
            self.assertIsNone(srv.google_oauth(), hong)
        viet(p, 'không phải json')
        self.assertIsNone(srv.google_oauth())

    def test_lenh_tu_trang(self):
        self.assertIn('Chưa cài rclone', post('/api/act', {'do': 'backup_thu'})[1]['error'])        # máy chủ thử không có rclone
        self.assertIn('Chưa có lần thử khôi phục nào đạt', post('/api/act', {'do': 'backup_tu_dong', 'bat': True})[1]['error'])
        self.assertIn('Đã tắt', post('/api/act', {'do': 'backup_tu_dong', 'bat': False})[1]['msg'])

    def test_cho_sao_luu_xong_moi_tu_cap_nhat(self):
        goi = []
        cu_git = mc.cap_nhat.git

        def git(*a, timeout=90):
            goi.append(a)
            return {'rev-list': (0, '3'), 'status': (0, '')}.get(a[0], (0, 'main' if a[:2] == ('rev-parse', '--abbrev-ref') else 'abc1234'))
        srv.git = git
        mc.sao_luu.THU_KHO.ban = lambda: True
        self.addCleanup(lambda: (setattr(srv, 'git', cu_git), mc.sao_luu.THU_KHO.__dict__.pop('ban', None)))
        self.assertIn('Phòng Sao Lưu đang chép', srv.update_apply()['error'])
        self.assertFalse(any(c[0] in ('merge', 'reset') for c in goi))
