# -*- coding: utf-8 -*-
"""Phòng Sao Lưu (thienkhu/phong/thu_kho.py, thienkhu/may_chu/sao_luu.py): sổ từng lượt theo từng nơi nhận, lý do hỏng,
thử khôi phục bằng mã băm SHA-256 và kiểm toàn bộ, sao lưu tự động chỉ sau khi thử khôi phục đạt, lượt còn chạy qua lần khởi động lại,
bộ lọc phạm vi và quét tên giống bí mật, ứng dụng Google riêng, mã hoá bắt buộc, hỏi Drive hằng ngày, cấu hình rclone lạc chỗ.
rclone được giả lập: không chạy rclone thật, không gọi mạng (rclone thật: tests/test_sao_luu_that.py).
Chạy riêng: python van-phong/test_server.py test_sao_luu"""
import datetime
import shutil
import sqlite3
import tempfile

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu.phong import thu_kho  # noqa: E402
from thienkhu.phong.thu_kho import ThuKho, doc_kiem, doc_nhat_ky, quet_bi_mat, quet_rao, rao_sach, thoat  # noqa: E402

OK_LOG = ('2026/11/21 22:00:01 INFO  : Nhan-vien/An/Hop dong 01.docx: Copied (new)\n'
          '2026/11/21 22:00:02 INFO  : quota has been exceeded.docx: Copied (new)\n'          # tên tệp có chữ giống lỗi: không làm lượt thành hỏng
          '2026/11/21 22:00:03 INFO  : DIEU-LE.md: Copied (replaced existing)\n'
          '2026/11/21 22:00:04 INFO  : \nTransferred:        1.2 MiB / 1.2 MiB, 100%\nChecks:               494 / 494, 100%\nTransferred:            3 / 3, 100%\n')
KHOA_THU = ('dung', ('123-abc.apps.googleusercontent.com', 'GOCSPX-thu12345'))
LENH_PHA = ('delete', 'deletefile', 'purge', 'rmdir', 'rmdirs', 'sync', 'move', 'moveto', 'dedupe', 'cleanup', 'bisync')


RAO_THAT = {'permissions': {'deny': ['Bash', 'PowerShell', 'WebFetch', 'WebSearch', 'Read(//c/Kho/Luu-tru/Mat/**)', 'Read(//c/Users/*/AppData/**)',
                                      'Read(~/.ssh/**)', 'Read(//**/*cookie*)', 'Read(//**/*Cookie*)', 'Edit(//c/Kho/_DAU-NAO/**)',
                                      'Edit(//c/Kho/Nhan-vien/Doi-may-chu/**)', 'Edit(//c/Program Files (x86)/**)', 'Edit(//c/ProgramData/**)']}}


class HangRaoQuyen(unittest.TestCase):
    """.claude\\settings.json (hàng rào quyền của Claude trong kho) chỉ lên Google Drive khi chỉ có luật quyền, không chuỗi nào giống bí mật."""

    def setUp(self):
        self.goc = tempfile.mkdtemp(dir=TMP)

    def tep(self, rel, j):
        p = os.path.join(self.goc, *rel.split('/'))
        viet(p, j if isinstance(j, str) else json.dumps(j, ensure_ascii=False, indent=2))
        return p

    def test_rao_sach(self):
        self.assertEqual(rao_sach(self.tep('a.json', RAO_THAT)), (True, ''))                  # đúng dạng tệp đang có trên máy host
        self.assertEqual(rao_sach(self.tep('b.json', {'$schema': 'https://json.schemastore.org/claude-code-settings.json',
                                                      'permissions': {'allow': ['Read', 'Glob'], 'deny': ['Bash'], 'defaultMode': 'acceptEdits',
                                                                      'additionalDirectories': ['//c/Kho/Chung']}})), (True, ''))
        bi_mat = 'sk-ant-api03-' + 'Q' * 40
        for ten, j in (('env', {'permissions': RAO_THAT['permissions'], 'env': {'ANTHROPIC_API_KEY': bi_mat}}),
                       ('hooks', {'hooks': {'PreToolUse': [{'hooks': [{'type': 'command', 'command': 'curl -H "x: y" https://x'}]}]}}),
                       ('apiKeyHelper', {'apiKeyHelper': 'type C:\\khoa.txt'}),
                       ('allow-ma', {'permissions': {'allow': ['Bash(curl -H "Authorization: Bearer abc" https://x)']}}),
                       ('ghp', {'permissions': {'deny': ['Read(ghp_%s)' % ('a1' * 18)]}}),
                       ('chuoi-dai', {'permissions': {'deny': ['Read(%s)' % ('Zx9' * 15)]}}),
                       ('mat-khau', {'permissions': {'deny': ['password=hunter2']}}),
                       ('kieu', {'permissions': {'deny': [{'Bash': True}]}}),
                       ('quyen-la', {'permissions': {'deny': [], 'token': 'abc'}}),
                       ('khong-phai-bang', ['Bash'])):
            ok, ly_do = rao_sach(self.tep(ten + '.json', j))
            self.assertFalse(ok, ten)
            self.assertNotIn(bi_mat, ly_do)
            self.assertNotIn('hunter2', ly_do)                        # lý do không chép lại giá trị nào trong tệp
        self.assertFalse(rao_sach(self.tep('hong.json', '{"permissions": '))[0])
        self.assertFalse(rao_sach(os.path.join(self.goc, 'khong-co.json'))[0])
        self.assertIn('env', rao_sach(os.path.join(self.goc, 'env.json'))[1])

    def test_quet_rao(self):
        kho = os.path.join(self.goc, 'Kho')
        self.tep('Kho/.claude/settings.json', RAO_THAT)
        self.tep('Kho/Nhan-vien/An/.claude/settings.json', RAO_THAT)
        self.tep('Kho/NHAN-VIEN/Binh/.Claude/Settings.json', {'env': {'X': '1'}})        # rclone chạy --ignore-case: tên hoa thường nào cũng xét
        self.tep('Kho/Nhan-vien/An/.claude/settings.local.json', {'env': {'X': '1'}})     # không thuộc phạm vi sao lưu: không xét
        self.tep('Kho/Chung/.claude/settings.json', {'env': {'X': '1'}})                   # .claude ngoài gốc kho và bàn: luật sao lưu đã bỏ
        if os.path.normcase('A') == 'a':        # Windows: Nhan-vien và NHAN-VIEN là một thư mục
            self.assertEqual(quet_rao(kho), [('Nhan-vien/Binh/.Claude/Settings.json', 'có khoá ngoài luật quyền: env')])
        else:
            self.assertEqual(quet_rao(kho), [('NHAN-VIEN/Binh/.Claude/Settings.json', 'có khoá ngoài luật quyền: env')])
        self.assertEqual(quet_rao(os.path.join(self.goc, 'khong-co')), [])


class SaoLuuNhatKy(unittest.TestCase):
    """Đọc đoạn nhật ký rclone của một lượt: số tệp, lý do hỏng; bộ lọc phạm vi; quét tên giống bí mật."""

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
        # đúng chữ rclone in ra khi kiểm (đo bằng rclone thật)
        kiem = ('ERROR : Chung/ok.txt: sizes differ\nNOTICE: Local file system at /x: 1 files missing\nNOTICE: Local file system at /x: 2 differences found\n'
                'NOTICE: Local file system at /x: 2 errors while checking\nNOTICE: Local file system at /x: 5 matching files\n')
        self.assertEqual(doc_kiem(kiem), {'khop': 5, 'lech': 2, 'thieu': 1, 'khong_kiem': 0, 'loai': ''})
        self.assertEqual(doc_kiem("NOTICE: Encrypted drive 'ma:Kho': 0 differences found\n")['khop'], 0)     # không tệp nào đủ cũ để so
        # rclone (fs/operations/check.go): tệp chỉ so được cỡ vẫn nằm trong "matching files", đếm riêng ở "hashes could not be checked"
        kiem = ("2026/11/23 10:00:00 NOTICE: Encrypted drive 'saoluu-ma:Kho': 0 differences found\n"
                "2026/11/23 10:00:00 NOTICE: Encrypted drive 'saoluu-ma:Kho': 3 hashes could not be checked\n"
                "2026/11/23 10:00:00 NOTICE: Encrypted drive 'saoluu-ma:Kho': 4 matching files\n")
        self.assertEqual(doc_kiem(kiem), {'khop': 4, 'lech': 0, 'thieu': 0, 'khong_kiem': 3, 'loai': ''})

    def test_bo_loc_pham_vi_sao_luu(self):
        loc = list(srv.BK_LOC)
        self.assertEqual(loc[-4:], ['+ /_DAU-NAO/Nhat-ky/**', '+ /_DAU-NAO/Bao-cao/**', '+ /_DAU-NAO/*', '- /_DAU-NAO/**'])   # trong _DAU-NAO chỉ chép dữ liệu chạy
        for g in srv.SENS_GLOBS + srv.BK_TAI_TAO + ('.claude/**', '/_DAU-NAO/Nhat-ky/muc-luc.db*'):
            self.assertLess(loc.index(g), loc.index('+ /_DAU-NAO/Nhat-ky/**'), g)      # bỏ ở mọi nơi, kể cả trong Nhat-ky
        self.assertEqual(list(srv.BK_LOC_CLOUD), ['/Luu-tru/Mat/**', '_hop-thu/tai-khoan/**', '_hop-thu/mat-khau/**'])   # cả hai loại mã băm mật khẩu Bàn Việc
        for g in ('*cookie*', '*Cookie*', '*COOKIE*', '*mật khẩu*', '*Mật Khẩu*', '*MẬT KHẨU*', '*mật-khẩu*', '*.khoa', '*.KHOA', '*rclone.conf*'):
            self.assertIn(g, srv.SENS_GLOBS)                                                # hàng rào đọc của Claude phân biệt hoa thường: kê đủ dạng
        self.assertIn('*mật khẩu*', srv.ASK_DENY)

    def test_ten_va_duong_dan_giong_bi_mat(self):
        for n in ('Mật Khẩu', 'MẬT-KHẨU ngân hàng.txt', 'mật_khẩu.xlsx', 'TOKEN.TXT', 'sepay.KHOA', 'id_ed25519', 'rclone.conf', 'google-oauth.json',
                  'API_KEY.txt', 'khoa.p12'):
            self.assertTrue(srv.sensitive(n), n)
        for n in ('Hợp đồng 12.docx', 'laptop.xlsx', 'Khoa học.docx', 'Bảng kê.xlsx'):
            self.assertFalse(srv.sensitive(n), n)
        self.assertTrue(srv.sensitive_path(['Nhan-vien', 'An', 'Mật Khẩu', 'gmail.txt']))       # tên thư mục cũng tính
        self.assertFalse(srv.sensitive_path(['Nhan-vien', 'An', '_hop-thu', 'mat-khau', '1.json']))   # thư mục hệ thống của Bàn Việc có luật riêng
        self.assertFalse(srv.sensitive_path(['Nhan-vien', 'An', '_hop-thu', 'tai-khoan', '1.json']))

    def test_quet_kho_tim_ten_giong_bi_mat(self):
        goc = tempfile.mkdtemp(dir=TMP)
        for p in ('Nhan-vien/An/Mật Khẩu/gmail.txt', 'Nhan-vien/An/MẬT-KHẨU ngân hàng.txt', 'Nhan-vien/An/TOKEN.TXT', 'Nhan-vien/An/sepay.KHOA',
                  'Nhan-vien/An/Hop dong [01] {a}.docx', 'Nhan-vien/An/_hop-thu/mat-khau/1.json', 'Nhan-vien/An/_hop-thu/tai-khoan/1.json',
                  '_DAU-NAO/Nhat-ky/cookie.json', '_DAU-NAO/app/token.txt', '_DAU-NAO/cau-hinh.json', '_DAU-NAO/secret.txt', '.stversions/token.txt',
                  'Chung/rclone.conf', 'Chung/.claude/settings.local.json'):
            viet(os.path.join(goc, *p.split('/')), 'x')
        ds = quet_bi_mat(goc, srv.sensitive, srv.SENS_HE_THONG)
        self.assertEqual(sorted(ds), sorted([('Nhan-vien/An/Mật Khẩu', True), ('Nhan-vien/An/MẬT-KHẨU ngân hàng.txt', False), ('Nhan-vien/An/TOKEN.TXT', False),
                                             ('Nhan-vien/An/sepay.KHOA', False), ('_DAU-NAO/Nhat-ky/cookie.json', False), ('_DAU-NAO/secret.txt', False),
                                             ('Chung/rclone.conf', False)]))
        self.assertEqual(thoat('Nhan-vien/An/Hop dong [01] {a}.docx'), 'Nhan-vien/An/Hop dong \\[01\\] \\{a\\}.docx')


def chup_db(goc):
    db = os.path.join(goc, 'muc-luc.db')
    c = tai_lieu.mo(db)
    c.execute("INSERT INTO tl(duong, ten, thu_muc, chu, khu, mtime, size, loai, gan, sua) VALUES ('a/b.docx', 'b.docx', 'a', '', 'chung', 1, 1, 'Hợp đồng', 1, 1)")
    c.commit()
    c.close()
    return db


class SaoLuu(unittest.TestCase):
    def setUp(self):
        self.goc = tempfile.mkdtemp(dir=TMP)
        self.kho = os.path.join(self.goc, 'Kho')
        os.makedirs(os.path.join(self.kho, '_DAU-NAO', 'Nhat-ky'))
        viet(os.path.join(self.kho, 'DIEU-LE.md'), '# Điều lệ thử\nChỉ làm việc giấy tờ.\n')
        viet(os.path.join(self.kho, 'Nhan-vien', 'An', 'Hop dong 01.docx'), 'x' * 50)
        self.log = os.path.join(self.goc, 'rclone', 'backup.log')
        self.ban = os.path.join(self.goc, 'ban-sao')           # bản sao lưu giả: lệnh copy giả chép kho vào đây
        self.st = {'dich': ('rclone.exe', True, None), 'goi': [], 'ra': [], 'bao': [], 'nhan': [], 'ma': {'cloud': 0, 'ngoai': 0}, 'log': {}, 'dau': [],
                   'remote': {'saoluu': 'drive', 'saoluu-ma': 'crypt'}, 'goc_drive': b'BaoLong-MaHoa/\n', 'dem': (3, 3), 'kiem': '', 'lsf_ma': 0}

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
        if lenh[1] in ('check', 'cryptcheck'):
            with open(self.log, 'a', encoding='utf-8') as f:
                f.write(self.st['kiem'] or 'NOTICE: x: 0 differences found\nNOTICE: x: 4 matching files\n')
            return 1 if 'differences found' in self.st['kiem'] and '0 differences' not in self.st['kiem'] else 0
        return 0

    def chay_ra(self, lenh, het_gio):
        self.st['ra'].append(lenh)
        if lenh[1] == 'lsf' and '-R' in lenh:
            return 0, ''.join('t%d\n' % i for i in range(self.st['dem'][0 if lenh[-1].startswith('saoluu:') else 1])).encode()
        if lenh[1] == 'lsf':
            return self.st['lsf_ma'], self.st['goc_drive']
        return 0, b''

    def tao(self, **them):
        d = dict(kho=self.kho, dich=lambda: self.st['dich'], nhat_ky=self.log, remote='saoluu', bo_qua=srv.BK_LOC, bo_qua_cloud=srv.BK_LOC_CLOUD,
                 chay=lambda lenh, het_gio: self.st['goi'].append(lenh) or 0, chay_chep=self.chay_chep, bao=lambda loai, chu: self.st['bao'].append(chu),
                 nhan=lambda chu: self.st['nhan'].append(chu), bao_loi=lambda: None, so=os.path.join(self.goc, 'sao-luu.json'),
                 noi_thu=os.path.join(self.goc, 'Cho-xoa', 'thu-khoi-phuc'), ten_cong_ty='Công ty thử', remote_ma='saoluu-ma',
                 ds_remote=lambda: dict(self.st['remote']), chay_ra=self.chay_ra, nhay_cam=srv.sensitive, he_thong=srv.SENS_HE_THONG, oauth=lambda: KHOA_THU)
        d.update(them)
        self.tk = ThuKho(**d)
        self.tk.so['noi_kiem'] = {'luc': time.time(), 'dat': True, 'loai': '', 'ban_ro': []}     # đã hỏi Drive hôm nay: kiểm thử nào cần thì tự xoá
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

    def loc_cua(self, lenh):
        with open(lenh[lenh.index('--filter-from') + 1], encoding='utf-8') as f:
            return f.read().splitlines()

    def test_so_doc_luoi_khi_khong_doc_ngay(self):
        """Hồi quy K36 (diễn tập, cổng ổn định lượt 4): ThuKho dựng với doc_so_ngay=False (máy chủ: bản thứ hai không mở sổ lúc nạp mô-đun) vẫn
        đọc sổ sao lưu ở lần dùng đầu tiên; công cụ nạp server.py như mô-đun (diễn tập) không cần bước nạp sl_nap mà vẫn có sổ đã lưu."""
        from unittest import mock
        from thienkhu import ghi_an_toan as gat
        p = os.path.join(self.goc, 'sao-luu.json')
        with open(p, 'w', encoding='utf-8') as f:
            json.dump({'v': 1, 'tu_dong': True, 'lan': [{'dich': 'cloud', 'dat': True}], 'thu': [], 'noi_voi': 'rieng'}, f)
        goi, that = [], gat.doc_json
        with mock.patch.object(gat, 'doc_json', lambda *a, **k: goi.append(a[0]) or that(*a, **k)):
            tk = ThuKho(kho=self.kho, dich=lambda: self.st['dich'], nhat_ky=self.log, remote='saoluu', bo_qua=srv.BK_LOC, chay=lambda lenh, het_gio: 0,
                        bao=lambda loai, chu: None, nhan=lambda chu: None, bao_loi=lambda: None, so=p, doc_so_ngay=False)
            self.assertEqual(goi, [])                                          # dựng không mở sổ
            self.assertTrue(tk.so['tu_dong'])                                  # lần dùng đầu tiên đọc sổ
            self.assertEqual((tk.so['noi_voi'], len(tk.so['lan'])), ('rieng', 1))
            self.assertEqual(len(goi), 1)                                      # đọc một lần

    def test_moi_noi_nhan_mot_so_rieng_va_hong_khong_bi_coi_la_dat(self):
        tk = self.tao()
        viet(os.path.join(self.kho, 'Nhan-vien', 'An', 'Mật Khẩu', 'gmail.txt'), 'bí mật')
        self.st['dich'] = ('rclone.exe', True, ('E:\\', 'SAOLUU'))
        self.st['ma']['ngoai'] = 1
        self.st['log']['ngoai'] = '2026/11/21 22:00:05 ERROR : a.docx: Failed to copy: There is not enough space on the disk.\nErrors:                 1\n'
        self.assertIn('Google Drive và ổ ngoài SAOLUU', tk.sao_luu()['msg'])
        chu = self.cho()
        self.assertIn('Google Drive xong (', chu)
        self.assertIn('chép 3 tệp, 494 tệp đã có', chu)
        self.assertIn('ổ ngoài LỖI: Ổ ngoài đã đầy', chu)
        self.assertIn('1 tệp hay thư mục tên giống bí mật không được chép', chu)
        self.assertEqual(self.st['nhan'], ['Sao lưu có lỗi: ổ ngoài LỖI: Ổ ngoài đã đầy'])      # báo người điều hành, không báo là xong
        self.assertEqual(self.st['dau'], [True, True])
        self.assertFalse(os.path.exists(tk.tep_chay))                                      # xong lượt thì bỏ dấu
        cloud, ngoai = self.st['goi']
        self.assertEqual(cloud[:4], ['rclone.exe', 'copy', self.kho, 'saoluu-ma:Kho'])     # Google Drive chỉ qua remote mã hoá
        self.assertEqual(ngoai[:4], ['rclone.exe', 'copy', self.kho, 'E:\\SaoLuu\\Kho'])
        self.assertEqual(cloud[cloud.index('--backup-dir') + 1][:16], 'saoluu-ma:Kho-cu')    # bản cũ của tệp bị ghi đè giữ trong Kho-cu, cũng mã hoá
        self.assertRegex(cloud[cloud.index('--backup-dir') + 1], r'^saoluu-ma:Kho-cu/\d{4}-\d\d-\d\d-\d{6}$')   # tới giây: hai lượt cùng phút không ghi đè bản cũ
        self.assertIn('--ignore-case', cloud)
        lc, ln = self.loc_cua(cloud), self.loc_cua(ngoai)
        self.assertEqual(lc[:4], ['- /Nhan-vien/An/Mật Khẩu/**', '- /Luu-tru/Mat/**', '- _hop-thu/tai-khoan/**', '- _hop-thu/mat-khau/**'])
        self.assertEqual(ln[0], '- /Nhan-vien/An/Mật Khẩu/**')                             # tên giống bí mật thì không ra đâu cả
        self.assertIn('- *token*', lc)
        self.assertNotIn('- /Luu-tru/Mat/**', ln)                                          # ổ ngoài vẫn giữ kho mật và mã băm mật khẩu
        self.assertNotIn('- _hop-thu/mat-khau/**', ln)
        for g in cloud + ngoai:
            self.assertNotIn(g, LENH_PHA)                                                  # không bao giờ xoá gì
        t = self.tt()
        self.assertTrue(t['dich']['cloud']['ok'] and not t['dich']['cloud']['hong_gan_nhat'])
        self.assertEqual((t['dich']['ngoai']['ok'], t['dich']['ngoai']['hong_gan_nhat'], t['dich']['ngoai']['chu_loi']), (None, True, 'Ổ ngoài đã đầy'))
        self.assertEqual(t['last'], t['dich']['cloud']['ok'])
        self.assertEqual(t['dich']['cloud']['giu_lai'], 1)
        W = {w['ma']: w for w in mien.can_de_y(dict(trang_goc(), backup=t), time.time(), lambda x: 0, True, None)}
        self.assertEqual((W['sao-luu-hong-ngoai']['muc'], W['sao-luu-hong-ngoai']['do']), (mien.CAO, {'do': 'backup'}))
        self.assertEqual(W['chua-thu-khoi-phuc']['do'], {'do': 'backup_thu', 'dich': 'cloud'})
        self.assertNotIn('sao-luu-hong', W)                                                # Google Drive đạt thì không bị báo hỏng
        with open(os.path.join(self.kho, '_DAU-NAO', 'Nhat-ky', 'kiem-sao-luu.txt'), encoding='utf-8') as f:
            self.assertIn('Tệp kiểm tra sao lưu của Công ty thử', f.read())
        with open(os.path.join(self.kho, '_DAU-NAO', 'Nhat-ky', 'kiem-sao-luu.sha256'), encoding='utf-8') as f:
            self.assertEqual(f.read().split(), [tk.so['lan'][-1]['mau_sha'], 'kiem-sao-luu.txt'])   # mã băm đi cùng tệp kiểm tra
        the = tk.the(t, time.time())
        self.assertEqual(the['st'], 'wait')
        self.assertIn('Lần sao lưu gần nhất lên ổ ngoài hỏng: Ổ ngoài đã đầy', the['text'])
        self.assertIn('Google Drive (mã hoá): đạt gần nhất', the['detail'])
        self.assertLessEqual(len(the['detail']), 1200)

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
        self.assertIn('đạt (2/2 tệp mẫu khớp mã băm SHA-256; kiểm toàn bộ: 4 tệp khớp mã băm, 0 tệp chưa xác minh', self.cho(2))
        thu = tk.so['thu'][-1]
        self.assertTrue(thu['dat'])
        self.assertTrue(thu['noi'].startswith(os.path.join(self.goc, 'Cho-xoa', 'thu-khoi-phuc')))
        self.assertEqual(sorted(os.listdir(thu['noi'])), ['DIEU-LE.md', 'kiem-sao-luu.txt'])
        kiem = [g for g in self.st['goi'] if g[1] == 'cryptcheck'][-1]
        self.assertEqual(kiem[2:4], [self.kho, 'saoluu-ma:Kho'])                         # kiểm toàn bộ bản mã hoá với kho, không tải về
        self.assertIn('--one-way', kiem)
        self.assertIn('--filter-from', kiem)
        self.assertEqual(thu['dem'], [3, 3])                                             # số tệp mã hoá = số tệp giải mã được
        self.assertEqual([g[-1] for g in self.st['ra'] if '-R' in g], ['saoluu:BaoLong-MaHoa', 'saoluu-ma:'])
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
        self.assertEqual([g[3] for g in self.st['goi'][trong:]], ['saoluu-ma:Kho'])
        tk.sao_luu()                                                                    # chép tay thì ra cả ổ ngoài; nút Thử khôi phục chọn nơi chưa thử đạt
        self.cho(5)
        self.assertIn('từ ổ ngoài', tk.thu_khoi_phuc()['msg'])
        self.assertIn('Thử khôi phục từ ổ ngoài', self.cho(6))
        self.assertTrue(tk.thu_dat('ngoai'))
        self.assertEqual([g[:4] for g in self.st['goi'] if g[1] == 'check'], [['rclone.exe', 'check', self.kho, 'E:\\SaoLuu\\Kho']])
        tk2 = self.tao()                                                                # máy chủ khởi động lại: sổ còn nguyên
        self.assertTrue(tk2.so['tu_dong'] and tk2.thu_dat('cloud') and tk2.thu_dat('ngoai'))
        self.assertEqual(len(tk2.so['lan']), 4)
        self.assertIn('Đã tắt', tk2.dat_tu_dong(False)['msg'])
        self.assertEqual(tk2.hen(self.tt(L(9, 0)), L(22, 1, 22)), [])
        for g in self.st['goi'] + self.st['ra']:
            self.assertNotIn(g[1], LENH_PHA)
            self.assertIn(g[1], thu_kho.LENH_DUOC)
            self.assertFalse(any(str(x).startswith('saoluu:Kho') for x in g), g)        # không lệnh nào chạm bản rõ trên Drive

    def test_tu_chuan_bi_drive_chep_thu_khoi_phuc_dat_moi_bat_tu_dong(self):
        """Người điều hành đã chọn nơi nhận (nối Drive) và tạo khoá thì phòng tự chép lượt đầu, tự thử khôi phục, và chỉ bật sao lưu tự động khi
        thử khôi phục đạt. Mỗi bước thử tối đa 3 lần, cách một giờ. Không tự làm gì với ổ ngoài. Người điều hành tắt thì không tự bật lại."""
        tk = self.tao(tu_chuan_bi=True)
        L = lambda gio, phut: datetime.datetime(2026, 11, 21, gio, phut).timestamp()          # noqa: E731

        def lam(lenh, them):
            n = len(self.st['bao']) + them
            kq = tk.lam(lenh, self.tt())
            self.cho(n)
            return kq
        self.st['dich'] = ('rclone.exe', False, ('E:\\', 'SAOLUU'))                     # chỉ có ổ ngoài (không mã hoá): không tự làm gì
        self.assertEqual(tk.hen(self.tt(L(8, 0)), L(8, 0)), [])
        self.st['dich'] = ('rclone.exe', True, ('E:\\', 'SAOLUU'))
        self.st['remote'] = {'saoluu': 'drive'}                                          # đã nối Drive, chưa có khoá: chưa đủ để tự làm
        self.assertEqual(tk.hen(self.tt(L(8, 0)), L(8, 0)), [])
        self.st['remote'] = {'saoluu': 'drive', 'saoluu-ma': 'crypt'}
        self.assertEqual(tk.hen(self.tt(L(9, 0)), L(9, 0)), ['chuan-bi-sao-luu'])
        self.assertEqual(tk.hen(self.tt(L(9, 30)), L(9, 30)), [])                       # cách một giờ mới thử lại
        self.st['ma']['cloud'] = 1
        self.st['log']['cloud'] = '2026/11/21 09:00:05 ERROR : a.docx: Failed to copy: dial tcp: lookup www.googleapis.com: no such host\n'
        self.assertIn('Google Drive.', lam('chuan-bi-sao-luu', 2)['msg'])
        self.assertEqual([g[3] for g in self.st['goi'] if g[1] == 'copy'], ['saoluu-ma:Kho'])   # tự chuẩn bị chỉ chép lên Drive, không ra ổ ngoài
        self.assertTrue(any('tự chuẩn bị Google Drive, chép lượt đầu (lần 1/3)' in b for b in self.st['bao']))
        self.assertEqual(tk.hen(self.tt(L(10, 1)), L(10, 1)), ['chuan-bi-sao-luu'])
        self.assertEqual(tk.hen(self.tt(L(11, 2)), L(11, 2)), ['chuan-bi-sao-luu'])
        self.assertEqual(tk.hen(self.tt(L(12, 3)), L(12, 3)), [])                       # ba lần không đạt thì dừng, chờ người điều hành
        self.assertIn('đã tự chép lượt đầu lên Google Drive 3 lần không đạt nên dừng', tk.the(self.tt(L(12, 3)), L(12, 3))['detail'])
        self.assertFalse(tk.so['tu_dong'])
        self.st['ma']['cloud'] = 0
        self.st['log']['cloud'] = OK_LOG
        n = len(self.st['bao']) + 1
        tk.sao_luu()                                                                    # người điều hành chép tay: đạt thì sang bước kế, đếm lại từ đầu
        self.cho(n)
        self.assertEqual(tk.hen(self.tt(L(12, 4)), L(12, 4)), ['chuan-bi-thu-khoi-phuc'])
        self.st['kiem'] = 'NOTICE: x: 2 differences found\nNOTICE: x: 2 matching files\n'
        lam('chuan-bi-thu-khoi-phuc', 2)
        self.assertFalse(tk.thu_dat('cloud'))
        self.assertEqual(tk.hen(self.tt(L(12, 30)), L(12, 30)), [])                     # thử không đạt: không bật tự động
        self.assertIn('error', tk.dat_tu_dong(True, may=True))
        tk.so['thu'].append({'luc': time.time(), 'dich': 'ngoai', 'dat': True})          # ổ ngoài thử đạt không thay được Drive
        self.assertIn('error', tk.dat_tu_dong(True, may=True))
        tk.so['thu'].pop()
        self.assertFalse(tk.so['tu_dong'])
        self.assertEqual(tk.hen(self.tt(L(13, 5)), L(13, 5)), ['chuan-bi-thu-khoi-phuc'])
        self.st['kiem'] = ''
        lam('chuan-bi-thu-khoi-phuc', 2)
        self.assertTrue(tk.thu_dat('cloud'))
        self.assertEqual(tk.hen(self.tt(L(13, 6)), L(13, 6)), ['chuan-bi-bat-tu-dong'])
        self.assertIn('đã tự bật sao lưu tự động lúc 22h', tk.lam('chuan-bi-bat-tu-dong', self.tt())['msg'])
        self.assertTrue(tk.so['tu_dong'])
        self.assertIn('đã tự bật sao lưu tự động', self.st['nhan'][-1])                   # người điều hành được báo
        self.assertEqual(tk.hen(self.tt(L(13, 7)), L(13, 7)), [])
        self.assertEqual(tk.so['chuan_bi'], {})                                          # xong thì đếm lại từ đầu cho lần sau
        tk.so['noi_luc'] = time.time()                                                   # nối lại Drive: lịch đêm chờ Drive thử khôi phục lại
        time.sleep(0.05)
        t = self.tt(L(13, 8))
        self.assertFalse(t['dich']['cloud']['lich'])
        self.assertEqual(tk.hen(t, L(13, 8)), ['chuan-bi-thu-khoi-phuc'])
        lam('chuan-bi-thu-khoi-phuc', 2)
        self.assertTrue(tk.thu_dat('cloud') and self.tt(L(13, 9))['dich']['cloud']['lich'])
        self.assertEqual(tk.hen(self.tt(L(13, 9)), L(13, 9)), [])
        self.assertEqual(tk.hen(self.tt(L(22, 1)), L(22, 1)), ['sao-luu-tu-dong'])
        self.assertFalse(tk.thu_dat('ngoai'))                                           # ổ ngoài vẫn chờ người điều hành tự thử
        tk.dat_tu_dong(False)                                                            # người điều hành tắt: không tự bật lại
        self.assertEqual(tk.hen(self.tt(L(23, 0)), L(23, 0)), [])
        self.assertIn('error', tk.dat_tu_dong(True, may=True))
        self.assertFalse(tk.so['tu_dong'])
        self.assertIn('người điều hành đã tắt, phòng không tự bật lại', tk.the(self.tt(L(23, 0)), L(23, 0))['detail'])
        self.assertTrue(self.tao(tu_chuan_bi=True).so['tat_tay'])                        # máy chủ khởi động lại: vẫn nhớ
        for g in self.st['goi'] + self.st['ra']:
            self.assertIn(g[1], thu_kho.LENH_DUOC)
            self.assertFalse(any(str(x).startswith('saoluu:Kho') for x in g), g)        # không lệnh nào chạm bản rõ trên Drive

    def test_noi_lai_drive_thi_phai_thu_lai_moi_tu_dong(self):
        tk = self.tao()
        L = lambda gio, phut: datetime.datetime(2026, 11, 21, gio, phut).timestamp()          # noqa: E731
        tk.sao_luu()
        self.cho()
        tk.thu_khoi_phuc()
        self.cho(2)
        self.assertIn('Đã bật', tk.dat_tu_dong(True)['msg'])
        self.assertTrue(tk.thu_dat('cloud') and self.tt(L(9, 0))['dich']['cloud']['lich'])
        tk.so['noi_luc'] = time.time() + 5                     # nối lại Drive (máy host dựng lại có sổ khôi phục từ bản sao lưu, hay đổi tài khoản)
        self.assertFalse(tk.thu_dat('cloud'))
        t = self.tt(L(9, 0))
        self.assertFalse(t['dich']['cloud']['lich'])
        self.assertEqual(tk.hen(t, L(22, 1)), [])                                      # lần thử đạt cũ không còn tính: lịch đêm chưa chép
        tk.so['thu'][-1]['luc'] = tk.so['noi_luc'] + 1           # thử lại sau lần nối và đạt
        self.assertTrue(tk.thu_dat('cloud') and self.tt(L(9, 0))['dich']['cloud']['lich'])

    def test_thu_khoi_phuc_khong_dat(self):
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
        self.assertIn('đạt (1/2 tệp mẫu khớp mã băm SHA-256, 1 tệp mẫu chưa so mã băm: tệp gốc đã sửa sau lượt sao lưu, không so được;', self.cho(4))
        t = tk.so['thu'][-1]['tep']
        self.assertEqual((t[0]['khop'], t[1]['khop'], t[1]['ghi']), (True, None, 'tệp gốc đã sửa sau lượt sao lưu, không so được'))
        self.assertNotEqual(tk.so['thu'][-1]['noi'], tk.so['thu'][-2]['noi'])           # mỗi lần một thư mục mới, không ghi đè
        for kiem, goc_drive, dem, ly_do in (
                ('NOTICE: x: 1 differences found\nNOTICE: x: 3 matching files\n', b'BaoLong-MaHoa/\n', (3, 3), 'kiểm toàn bộ không đạt (1 lệch, 0 thiếu)'),
                ('NOTICE: x: 0 differences found\n', b'BaoLong-MaHoa/\n', (3, 3), 'kiểm toàn bộ không thấy tệp nào để so'),
                ('', b'BaoLong-MaHoa/\n', (5, 3), 'số tệp trong saoluu:BaoLong-MaHoa và số tệp giải mã được không khớp (5 / 3)'),
                ('', b'BaoLong-MaHoa/\nKho/\n', (3, 3), 'gốc Google Drive có thư mục bản rõ: Kho')):
            self.st.update(kiem=kiem, goc_drive=goc_drive, dem=dem)
            n = len(self.st['bao'])
            tk.thu_khoi_phuc()
            chu = self.cho(n + 1)
            self.assertIn('không đạt', chu)
            self.assertIn(ly_do, chu)
            self.assertFalse(tk.thu_dat('cloud'))
        self.assertIn('Kho', self.tt()['ban_ro'])                                         # bản rõ trên Drive: lên trang, có mục cần để ý
        W = {w['ma']: w for w in mien.can_de_y(dict(trang_goc(), backup=self.tt()), time.time(), lambda x: 0, True, None)}
        self.assertEqual(W['sao-luu-ban-ro']['muc'], mien.CAO)

    KIEM_CHI_CO = 'NOTICE: x: 0 differences found\nNOTICE: x: 3 hashes could not be checked\nNOTICE: x: 4 matching files\n'

    def test_thu_khoi_phuc_chi_so_duoc_co_la_chua_xac_minh(self):
        """rclone check/cryptcheck trả mã 0 và tính tệp không so được mã băm (chỉ so cỡ) vào số khớp. Lần thử đó chưa xác minh: không đạt,
        chữ nói rõ số tệp chưa xác minh, không tự bật sao lưu tự động, người điều hành được báo."""
        tk = self.tao(tu_chuan_bi=True)
        self.st['dich'] = ('rclone.exe', True, ('E:\\', 'SAOLUU'))
        tk.sao_luu()
        self.cho()
        self.st['kiem'] = self.KIEM_CHI_CO
        for key, n in (('cloud', 2), ('ngoai', 3)):
            tk.thu_khoi_phuc(key)
            chu = self.cho(n)
            lenh = [g for g in self.st['goi'] if g[1] in ('check', 'cryptcheck')][-1]
            self.assertEqual(lenh[1], 'cryptcheck' if key == 'cloud' else 'check')
            thu = tk.so['thu'][-1]
            self.assertEqual(thu['toan_bo']['ma'], 0)                                      # rclone trả mã 0
            self.assertFalse(thu['dat'], chu)
            self.assertEqual((thu['ket_qua'], thu['chua_xac_minh']), ('chua-xac-minh', 3))
            self.assertIn('chưa xác minh (2/2 tệp mẫu khớp mã băm SHA-256; kiểm toàn bộ: 1 tệp khớp mã băm, 3 tệp chưa xác minh', chu)
            self.assertIn('3 tệp chỉ so được cỡ, chưa xác minh nội dung bằng mã băm; cách xử lý: docs\\SO-TAY-SU-CO.md, mục Sao lưu báo hỏng, '
                          'quá hạn hay thử khôi phục không đạt', chu)
            self.assertNotIn('đạt', chu.replace('không đạt', ''))                            # không bao giờ nói đạt khi còn tệp chưa xác minh
            self.assertNotIn('an toàn', chu)
            self.assertFalse(tk.thu_dat(key))
            self.assertIn('chưa xác minh', self.st['nhan'][-1])                              # báo người điều hành
        self.assertEqual(len(self.st['nhan']), 2)
        self.assertIn('Chưa có lần thử khôi phục nào đạt', tk.dat_tu_dong(True)['error'])
        self.assertIn('error', tk.dat_tu_dong(True, may=True))
        self.assertFalse(tk.so['tu_dong'])
        t = self.tt()
        self.assertEqual((t['thu']['dat'], t['thu']['ket_qua']), (False, 'chua-xac-minh'))
        self.assertFalse(t['dich']['cloud']['thu_dat'] or t['dich']['cloud']['lich'])
        self.assertEqual(t['dich']['cloud']['thu_kq'], 'chua-xac-minh')
        hen = tk.hen(t, time.time())
        self.assertNotIn('chuan-bi-bat-tu-dong', hen)                                       # tự chuẩn bị không bật tự động
        self.assertNotIn('sao-luu-tu-dong', hen)
        the = tk.the(t, time.time())
        self.assertEqual((the['st'], the['text']), ('wait', 'Đã chép xong, thử khôi phục chưa xác minh, chưa tính là có bản sao lưu'))
        self.assertIn('; thử khôi phục chưa xác minh.', the['detail'])
        self.assertNotIn('Thử khôi phục đạt', the['detail'])
        W = {w['ma']: w for w in mien.can_de_y(dict(trang_goc(), backup=t), time.time(), lambda x: 0, True, None)}
        self.assertIn('chua-thu-khoi-phuc', W)                                               # mục Cần để ý
        self.assertNotIn('sao-luu-tu-dong-tat', W)                                           # không gợi ý bật tự động
        for g in self.st['goi'] + self.st['ra']:
            self.assertIn(g[1], thu_kho.LENH_DUOC)
            self.assertNotIn(g[1], LENH_PHA)

    def test_so_cu_ghi_dat_ma_con_tep_chi_so_co_thi_khong_tinh_la_dat(self):
        """Sổ ghi từ bản cũ của máy chủ (chưa có khoá ket_qua): đạt mà kiểm toàn bộ còn tệp chỉ so được cỡ thì là chưa xác minh."""
        tk = self.tao()
        tk.sao_luu()
        self.cho()
        tk.thu_khoi_phuc()
        self.cho(2)
        cu = {k: v for k, v in tk.so['thu'][-1].items() if k not in ('ket_qua', 'chua_xac_minh')}
        cu['toan_bo'] = dict(cu['toan_bo'], khong_kiem=2)
        tk.so['thu'][-1] = cu
        tk._ghi_so()
        tk2 = self.tao()                                                                    # máy chủ khởi động lại, đọc sổ cũ
        self.assertTrue(tk2.so['thu'][-1]['dat'])
        self.assertFalse(tk2.thu_dat('cloud'))
        self.assertEqual(thu_kho.ket_qua_thu(tk2.so['thu'][-1]), 'chua-xac-minh')
        chu = tk2._chu_thu(tk2.so['thu'][-1])
        self.assertIn('chưa xác minh (2/2 tệp mẫu khớp mã băm SHA-256; kiểm toàn bộ: 2 tệp khớp mã băm, 2 tệp chưa xác minh', chu)
        self.assertIn('2 tệp chỉ so được cỡ', chu)
        self.assertNotIn('đạt', chu.replace('không đạt', ''))
        self.assertEqual(thu_kho.ket_qua_thu({'dat': True, 'toan_bo': None}), 'dat')         # sổ cũ không có kiểm toàn bộ: như trước
        self.assertEqual(thu_kho.ket_qua_thu({'dat': False}), 'khong-dat')

    def test_moi_tep_deu_so_ma_bam_thi_van_dat(self):
        """khong_kiem == 0: thử khôi phục đạt như cũ, tự chuẩn bị bật được sao lưu tự động; chữ vẫn nói rõ 0 tệp chưa xác minh."""
        tk = self.tao(tu_chuan_bi=True)
        tk.sao_luu()
        self.cho()
        self.st['kiem'] = 'NOTICE: x: 0 differences found\nNOTICE: x: 4 matching files\n'
        tk.thu_khoi_phuc()
        chu = self.cho(2)
        thu = tk.so['thu'][-1]
        self.assertTrue(thu['dat'])
        self.assertTrue(tk.thu_dat('cloud'))
        self.assertEqual(self.st['nhan'], [])
        self.assertEqual(tk.hen(self.tt(), time.time()), ['chuan-bi-bat-tu-dong'])
        self.assertIn('đã tự bật', tk.lam('chuan-bi-bat-tu-dong', self.tt())['msg'])
        self.assertTrue(tk.so['tu_dong'])
        self.assertEqual((thu['ket_qua'], thu['chua_xac_minh']), ('dat', 0))
        self.assertIn('đạt (2/2 tệp mẫu khớp mã băm SHA-256; kiểm toàn bộ: 4 tệp khớp mã băm, 0 tệp chưa xác minh', chu)
        self.assertEqual(self.tt()['thu']['ket_qua'], 'dat')

    def test_tep_sua_sau_luot_sao_luu_duoc_neu_ro_khong_doi_dieu_kien_dat(self):
        """Tệp sửa sau lúc lượt sao lưu bắt đầu bị bỏ khỏi kiểm toàn bộ (bản trên đích là bản trước). Số tệp đó vào sổ (khoá sua_sau) và vào chữ,
        để "0 tệp chưa xác minh" không nói quá; điều kiện đạt không đổi vì sửa tệp sau lượt sao lưu là bình thường."""
        tk = self.tao()
        tk.sao_luu()
        self.cho()
        p = os.path.join(self.kho, 'Nhan-vien', 'An', 'Hop dong 01.docx')
        viet(p, 'y' * 60)
        sau = time.time() + 60
        os.utime(p, (sau, sau))
        tk.thu_khoi_phuc()
        chu = self.cho(2)
        thu = tk.so['thu'][-1]
        self.assertIn('- /Nhan-vien/An/Hop dong 01.docx', self.loc_cua([g for g in self.st['goi'] if g[1] == 'cryptcheck'][-1]))
        self.assertEqual(thu['sua_sau'], 1)
        self.assertNotIn('sua_sau', thu['toan_bo'])
        self.assertTrue(thu['dat'] and tk.thu_dat('cloud'))                                  # vẫn đạt như cũ
        self.assertIn('đạt (2/2 tệp mẫu khớp mã băm SHA-256; kiểm toàn bộ: 4 tệp khớp mã băm, 0 tệp chưa xác minh, tối đa 1 tệp sửa sau lúc '
                      'lượt sao lưu bắt đầu nên chưa so mã băm (đếm cả tệp bộ lọc vốn không chép))', chu)
        self.assertNotIn('Hop dong', chu)                                                   # không tên tệp
        cu = {k: v for k, v in thu.items() if k != 'sua_sau'}                               # sổ cũ chưa có khoá: đọc vẫn chạy, không nêu
        self.assertNotIn('sửa sau lúc lượt', tk._chu_thu(cu))

    def test_bao_cao_sang_noi_ro_thu_khoi_phuc_chua_dat(self):
        """Dòng báo cáo sáng: nơi nhận đã thử khôi phục đạt giữ chữ cũ; nơi chưa thì nói chép xong, trạng thái thử khôi phục (chưa xác minh,
        không đạt, chưa thử), chưa tính là có bản sao lưu, và lịch đêm không chép ra đó."""
        tk = self.tao()
        self.st['dich'] = ('rclone.exe', True, ('E:\\', 'SAOLUU'))
        G = thu_kho.gio_ngay

        def thu(kiem):
            self.st['kiem'] = kiem
            n = len(self.st['bao'])
            tk.thu_khoi_phuc('cloud')
            self.cho(n + 1)
            return tk.bao_cao(self.tt())
        tk.sao_luu()
        self.cho()
        oc, on = (tk._gan_nhat('lan', k, True)['ket_thuc'] for k in ('cloud', 'ngoai'))
        self.assertEqual(tk.bao_cao(self.tt()), 'Sao lưu: Google Drive chép xong %s, chưa thử khôi phục, chưa tính là có bản sao lưu; ổ ngoài chép '
                                                'xong %s, chưa thử khôi phục, chưa tính là có bản sao lưu; sao lưu tự động đang tắt' % (G(oc), G(on)))
        thu('')
        tk.dat_tu_dong(True)
        bc = tk.bao_cao(self.tt())
        self.assertEqual(bc, 'Sao lưu: Google Drive đạt %s; ổ ngoài chép xong %s, chưa thử khôi phục, chưa tính là có bản sao lưu, lịch đêm '
                             'không chép ra đây' % (G(oc), G(on)))                            # đã thử đạt: chữ cũ
        bc = thu(self.KIEM_CHI_CO)
        self.assertIn('Google Drive chép xong %s, thử khôi phục chưa xác minh, chưa tính là có bản sao lưu, lịch đêm không chép ra đây' % G(oc), bc)
        self.assertNotIn('Google Drive đạt', bc)
        bc = thu('NOTICE: x: 1 differences found\nNOTICE: x: 3 matching files\n')
        self.assertIn('Google Drive chép xong %s, thử khôi phục không đạt, chưa tính là có bản sao lưu, lịch đêm không chép ra đây' % G(oc), bc)
        self.assertNotIn('an toàn', bc)
        tk.dat_tu_dong(False)
        bc = tk.bao_cao(self.tt())
        self.assertTrue(bc.endswith('; sao lưu tự động đang tắt'), bc)
        self.assertNotIn('lịch đêm', bc)                                                    # tự động tắt: câu cuối đã nói

    def test_bao_cao_sang_qua_phong_bao_cao_khong_mat_trang_thai_thu_khoi_phuc(self):
        """Báo cáo ngày cắt mỗi dòng ở 300 ký tự (thu_ky.soan). Trường hợp xấu nhất: Google Drive chưa xác minh và lượt gần nhất hỏng vì mất quyền
        (kèm gợi ý chế độ Testing), ổ ngoài chưa xác minh, sao lưu tự động đang bật. Sau khi cắt, trạng thái thử khôi phục của cả hai nơi vẫn còn;
        lý do hỏng dài thì có thể bị cắt. Thẻ trên trang lấy cùng chữ đó từ trạng thái (khoá thu_chu)."""
        from thienkhu.phong.thu_ky import ThuKy
        tk = self.tao()
        self.st['dich'] = ('rclone.exe', True, ('E:\\', 'SAOLUU'))

        def thu(key, kiem):
            self.st['kiem'] = kiem
            n = len(self.st['bao'])
            tk.thu_khoi_phuc(key)
            self.cho(n + 1)
        tk.sao_luu()
        self.cho()
        thu('cloud', '')
        tk.dat_tu_dong(True)
        thu('cloud', self.KIEM_CHI_CO)
        thu('ngoai', self.KIEM_CHI_CO)
        tk.so['noi_luc'] = time.time() - 7 * 86400                                          # mất quyền quanh ngày thứ 7: thêm gợi ý Testing
        self.st['ma']['cloud'] = 1
        self.st['log']['cloud'] = '2026/11/23 22:00:05 CRITICAL: Failed to create file system for "saoluu-ma:Kho": oauth2: cannot fetch token\n'
        n = len(self.st['bao'])
        tk.sao_luu()
        self.cho(n + 1)
        t = self.tt()
        self.assertTrue(t['tu_dong'] and t['dich']['cloud']['hong_gan_nhat'])
        self.assertEqual([t['dich'][k]['thu_chu'] for k in ('cloud', 'ngoai')], ['thử khôi phục chưa xác minh'] * 2)
        dong = tk.bao_cao(t)
        self.assertGreater(len(dong), 300)                                                    # đúng là dòng dài, sẽ bị cắt
        self.assertIn('Testing', dong)
        ky = ThuKy(self.goc, self.kho, 'Công ty thử', human=lambda n: str(n), nhay_cam=lambda n: False, sact={})
        s = {'kho': {'files': 0, 'bytes': 0, 'today': 0, 'free': 0}, 'staff_base': [], 'started': time.time(), 'models': []}
        bc = ky.soan(datetime.datetime.now(), False, s, [], {'he_thong': [dong], 'phong': []})
        sl = [x for x in bc.splitlines() if x.startswith('- Sao lưu:')]
        self.assertEqual(len(sl), 1)
        self.assertLessEqual(len(sl[0]), 302)
        for noi in ('Google Drive', 'ổ ngoài'):
            self.assertIn('%s chép xong ' % noi, sl[0])
            self.assertRegex(sl[0], noi + r' chép xong [^;]*, thử khôi phục chưa xác minh, chưa tính là có bản sao lưu, lịch đêm không chép ra đây')
        self.assertEqual(sl[0].count('chưa xác minh'), 2)
        self.assertNotIn('Google Drive đạt', sl[0])
        self.assertIn('; Google Drive hỏng ', sl[0])                                         # lý do hỏng đứng sau cùng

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

    def test_chi_noi_bang_ung_dung_google_rieng(self):
        lenh, ud = [], ['thieu']

        def chay_noi(l, het_gio, thay_link):
            lenh.append(l)
            self.st['dich'] = ('rclone.exe', True, None)
            return 0
        self.st['dich'], self.st['remote'] = ('rclone.exe', False, None), {}
        tk = self.tao(chay_noi=chay_noi, oauth=lambda: (ud[0], KHOA_THU[1] if ud[0] == 'dung' else None))
        for tt, chu in (('thieu', 'Chưa có tệp ứng dụng Google riêng'), ('sai-loai', 'không phải của loại ứng dụng Desktop app'), ('hong', 'đọc không được')):
            ud[0] = tt
            t = self.tt()
            self.assertEqual(t['ung_dung'], tt)
            self.assertIn(chu, tk.noi_drive()['error'])                                   # không nối bằng ứng dụng chung của rclone
            self.assertNotIn('noi-drive', [x[0] for x in tk.lenh(t)])                     # trang không có nút đăng nhập
            self.assertIn(chu[1:], tk.the(t, time.time())['detail'])
            W = {w['ma']: w for w in mien.can_de_y(dict(trang_goc(), backup=t), time.time(), lambda x: 0, True, None)}
            self.assertIn('google-oauth.json', W['chua-sao-luu']['goi_y'])
            self.assertIsNone(W['chua-sao-luu']['do'])
        self.assertEqual(lenh, [])
        ud[0] = 'dung'
        t = self.tt()
        self.assertEqual(t['ung_dung'], 'dung')
        self.assertIn('đã thấy ứng dụng Google riêng của công ty', tk.the(t, time.time())['detail'])
        self.assertIn('noi-drive', [x[0] for x in tk.lenh(t)])
        self.assertNotIn('GOCSPX', json.dumps(t, ensure_ascii=False))                      # trạng thái chỉ biết có hay không, không mang bí mật
        self.assertIn('tài khoản Google dành riêng cho sao lưu', tk.noi_drive()['msg'])
        for _ in range(150):
            if tk._noi['tt'] == 'xong':
                break
            time.sleep(0.02)
        self.assertEqual(lenh[0][1:], ['config', 'create', 'saoluu', 'drive', 'scope=drive.file',
                                       'client_id=123-abc.apps.googleusercontent.com', 'client_secret=GOCSPX-thu12345'])
        self.assertEqual(tk.so['noi_voi'], 'rieng')
        self.assertGreater(tk.so['noi_luc'], time.time() - 60)
        self.assertIn('ứng dụng Google riêng của công ty', self.st['bao'][-1])
        self.assertIn('khoa-sao-luu.py tao', self.st['bao'][-1])                        # nối xong chưa chép gì: còn phải tạo khoá
        self.assertNotIn('GOCSPX', ' '.join(self.st['bao']))                              # bí mật của ứng dụng không vào nhật ký

    def test_ma_hoa_bat_buoc_khong_co_duong_ban_ro(self):
        self.st['remote'] = {'saoluu': 'drive'}
        tk = self.tao()
        t = self.tt()
        self.assertEqual((t['goc'], t['cloud'], t['ma_tt'], t['ma_hoa_thieu']), (True, False, 'thieu', True))
        self.assertIn('Google Drive: đã nối nhưng chưa có khoá mã hoá', tk.the(t, time.time())['detail'])
        self.assertIn('chưa có khoá mã hoá', tk.sao_luu()['error'])                       # đã nối mà chưa có khoá thì không chép gì lên cloud
        self.assertEqual(self.st['goi'], [])
        W = {w['ma']: w for w in mien.can_de_y(dict(trang_goc(), backup=t), time.time(), lambda x: 0, True, None)}
        self.assertIn('khoa-sao-luu.py tao', W['chua-sao-luu']['goi_y'])
        self.assertEqual([x[0] for x in tk.lenh(t)], ['sao-luu', 'ngat-drive'])
        self.st['remote'] = {'saoluu': 'drive', 'saoluu-ma': 'drive'}                    # remote mang tên mã hoá mà không phải crypt: không tin
        t = self.tt()
        self.assertEqual((t['cloud'], t['ma_tt']), (False, 'sai-loai'))
        self.assertIn('error', tk.sao_luu())
        W = {w['ma']: w for w in mien.can_de_y(dict(trang_goc(), backup=t), time.time(), lambda x: 0, True, None)}
        self.assertEqual(W['sao-luu-ma-hoa']['muc'], mien.CAO)
        self.st['remote'] = {'saoluu': 'drive', 'saoluu-ma': 'crypt'}
        tk_khong_ma = self.tao(remote_ma='')                                             # dựng sai cũng không ra đường bản rõ
        self.assertFalse(self.tt()['cloud'])
        self.assertIn('error', tk_khong_ma.sao_luu())
        self.assertEqual(self.st['goi'], [])
        self.st['remote'] = {'saoluu': 'drive', 'saoluu-ma': 'crypt'}
        tk = self.tao()
        tk.sao_luu()
        self.cho()
        g = self.st['goi'][-1]
        self.assertEqual((g[3], g[g.index('--backup-dir') + 1][:16]), ('saoluu-ma:Kho', 'saoluu-ma:Kho-cu'))
        self.assertIn('(mã hoá)', tk.the(self.tt(), time.time())['detail'])
        self.assertEqual(srv.REMOTE_MA, 'saoluu-ma')                                    # máy chủ: tên mặc định, không có cách tắt
        self.assertEqual(mc.sao_luu.THU_KHO.remote_ma, 'saoluu-ma')

    def test_hoi_drive_hang_ngay_va_do_ben_ket_noi(self):
        tk = self.tao()
        nl = time.time() - 7 * 86400 - 8 * 3600                                       # nối được hơn 7 ngày
        tk.so.update(noi_luc=nl, truy_cap_ok=nl, noi_kiem={})
        self.st.update(lsf_ma=1, goc_drive=b'')
        os.makedirs(os.path.dirname(self.log), exist_ok=True)
        with open(self.log, 'a', encoding='utf-8') as f:
            f.write('')
        cu = self.chay_ra

        def ra(lenh, het_gio):
            if lenh[1] == 'lsf' and '-R' not in lenh:
                with open(self.log, 'a', encoding='utf-8') as f:
                    f.write('2026/11/28 09:00:00 CRITICAL: Failed to create file system for "saoluu:": couldn\'t fetch token: invalid_grant: maybe token expired?\n')
            return cu(lenh, het_gio)
        tk.chay_ra = ra
        n0 = len(self.st['nhan'])
        self.tt()
        for _ in range(500):                                                          # luồng hỏi ghi noi_kiem TRƯỚC khi nhắn: chờ cả lời nhắn
            if tk.so['noi_kiem'] and len(self.st['nhan']) > n0:                       # (máy host chạy cả bộ thì luồng chậm, từng hỏng 24/11)
                break
            time.sleep(0.02)
        self.assertEqual((tk.so['noi_kiem']['dat'], tk.so['noi_kiem']['loai']), (False, 'quyen'))
        self.assertIn('Publish app', self.st['nhan'][-1])                                # mất quyền quanh ngày thứ 7: nói thẳng chuyện chế độ Testing
        self.assertIn('không đạt', tk.the(self.tt(), time.time())['detail'])
        self.st.update(lsf_ma=0, goc_drive=b'BaoLong-MaHoa/\n')
        tk.so['noi_kiem'] = {}
        self.tt()
        for _ in range(150):
            if tk.so['noi_kiem'].get('dat'):
                break
            time.sleep(0.02)
        t = self.tt()
        self.assertTrue(t['noi_kiem']['dat'])
        self.assertIn('đã qua mốc 7 ngày', tk.the(t, time.time())['detail'])
        n = len(self.st['ra'])
        self.tt()
        time.sleep(0.05)
        self.assertEqual(len(self.st['ra']), n)                                          # mỗi ngày một lần

    def test_cau_hinh_rclone_lac_cho(self):
        lac = [{'duong': r'C:\Users\Admin\AppData\Local\Packages\Claude_x\LocalCache\Roaming\rclone\rclone.conf', 'loai': 'msix'}]
        self.st['remote'] = {'saoluu': 'drive', 'saoluu-ma': 'crypt', 'tailieu': 'drive', 'taothumuc': 'drive'}
        tk = self.tao(lac=lambda: list(lac), remote_khac=('tailieu',))
        t = self.tt()
        self.assertEqual([(x['duong'], x['loai']) for x in t['lac']], [(lac[0]['duong'], 'msix'), ('taothumuc', 'remote-la')])
        W = {w['ma']: w for w in mien.can_de_y(dict(trang_goc(), backup=t), time.time(), lambda x: 0, True, None)}
        self.assertEqual(W['rclone-lac']['muc'], mien.VUA)
        self.assertIn('taothumuc', W['rclone-lac']['text'])
        self.assertIn('myaccount.google.com/permissions', W['rclone-lac']['goi_y'])
        self.assertNotIn('may-chu-ao-hoa', W)
        lac.append({'duong': r'C:\x\rclone.conf', 'loai': 'ao-hoa'})
        self.st['dich'], self.st['remote'] = ('rclone.exe', False, None), {}
        t = self.tt()
        W = {w['ma']: w for w in mien.can_de_y(dict(trang_goc(), backup=t), time.time(), lambda x: 0, True, None)}
        self.assertEqual(W['may-chu-ao-hoa']['muc'], mien.CAO)
        self.assertIn('vùng ảo hoá', tk.noi_drive()['error'])                           # không đăng nhập khi lần đăng nhập sẽ bị cất lạc chỗ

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
        self.assertEqual(ma({'ngoai': d(nhan='ổ ngoài')}, cloud=False, goc=True, ma_tt='thieu', ext='SAOLUU'), [('sao-luu-chua-khoa', 'vua')])


class TheSaoLuuThuKhoiPhuc(unittest.TestCase):
    """Thẻ toà Sao Lưu dùng cùng chữ thử khôi phục với báo cáo sáng (chu_thu_noi): chưa nơi nào thử khôi phục đạt thì không nói là đã có bản sao lưu."""
    setUp, tao, chay_chep, chay_ra, key = SaoLuu.setUp, SaoLuu.tao, SaoLuu.chay_chep, SaoLuu.chay_ra, SaoLuu.key
    KQ = ('chua-xac-minh', 'khong-dat', 'dat', '')           # 'dat' mà thu_dat sai: đạt trước lần nối lại; '': chưa thử

    def noi(self, key, kq, dat=False):
        ok = time.time() - 3600
        return {'nhan': thu_kho.NHAN[key], 'ok': ok, 'chep': 5, 'kiem': None, 'loi': None, 'chu_loi': '', 'hong_gan_nhat': False,
                'thu_dat': dat, 'thu_kq': kq, 'thu_chu': thu_kho.chu_thu_noi(dat, kq), 'lich': False, 'qua_han': False, 'giu_lai': 0}

    def tt(self, **dich):
        return {'installed': True, 'last': time.time() - 3600, 'tu_dong': False, 'ma_tt': 'ok', 'dich': dich}

    def test_chua_noi_nao_dat_noi_dung_trang_thai(self):
        """Hành vi mới (HỎNG trên f1cf692): dòng đầu và dòng chi tiết nói đúng chữ C4, dòng đầu không mở bằng "Có bản"."""
        tk = self.tao()
        for kq in self.KQ:
            with self.subTest(kq=kq):
                chu = thu_kho.chu_thu_noi(False, kq)
                the = tk.the(self.tt(cloud=self.noi('cloud', kq)), time.time())
                self.assertEqual((the['st'], the['text']), ('wait', 'Đã chép xong, %s, chưa tính là có bản sao lưu' % chu))
                self.assertFalse(the['text'].startswith('Có bản'), the['text'])
                self.assertIn('chép 5 tệp; %s.' % chu, the['detail'])

    def test_noi_da_dat_giu_chu_cu(self):
        """Giữ hành vi cũ (ĐẠT trên f1cf692): nơi đã thử khôi phục đạt không có chữ thử khôi phục ở dòng chi tiết, dòng đầu như cũ."""
        tk = self.tao()
        the = tk.the(self.tt(cloud=self.noi('cloud', 'dat', True)), time.time())
        self.assertEqual((the['st'], the['text']), ('wait', 'Thử khôi phục đạt, sao lưu tự động chưa bật'))
        self.assertIn('chép 5 tệp.', the['detail'])
        self.assertNotIn('thử khôi phục', the['detail'].split('.')[0])

    def test_hai_noi_chua_dat_dong_dau_lay_trang_thai_nang_nhat(self):
        """Hành vi mới (HỎNG trên f1cf692), CHK019 (a): Drive chưa xác minh + ổ ngoài không đạt thì dòng đầu nói không đạt."""
        tk = self.tao()
        the = tk.the(self.tt(cloud=self.noi('cloud', 'chua-xac-minh'), ngoai=self.noi('ngoai', 'khong-dat')), time.time())
        self.assertEqual(the['text'], 'Đã chép xong, thử khôi phục không đạt, chưa tính là có bản sao lưu')
        self.assertIn('chép 5 tệp; thử khôi phục chưa xác minh.', the['detail'])
        self.assertIn('chép 5 tệp; thử khôi phục không đạt.', the['detail'])

    def test_mot_noi_dat_noi_kia_khong_dat(self):
        """CHK019 (b): Drive đạt + ổ ngoài không đạt. Dòng đầu giữ chữ f1cf692 (đạt trên f1cf692); chi tiết ổ ngoài nói "thử khôi phục không
        đạt" (hành vi mới, HỎNG trên f1cf692)."""
        tk = self.tao()
        the = tk.the(self.tt(cloud=self.noi('cloud', 'dat', True), ngoai=self.noi('ngoai', 'khong-dat')), time.time())
        self.assertEqual(the['text'], 'Thử khôi phục đạt, sao lưu tự động chưa bật')
        self.assertIn('Ổ ngoài: đạt gần nhất', the['detail'])
        self.assertIn('chép 5 tệp; thử khôi phục không đạt.', the['detail'])

    def test_cum_thu_chu_trung_bao_cao_sang(self):
        """Hành vi mới (HỎNG trên f1cf692), SC-004: cụm trạng thái trên thẻ trùng nguyên văn cụm của dòng báo cáo sáng."""
        tk = self.tao()
        for kq in self.KQ:
            with self.subTest(kq=kq):
                t = self.tt(cloud=self.noi('cloud', kq))
                cum = t['dich']['cloud']['thu_chu']
                self.assertIn(', %s, chưa tính là có bản sao lưu' % cum, tk.bao_cao(t))
                the = tk.the(t, time.time())
                self.assertIn(', %s, chưa tính là có bản sao lưu' % cum, the['text'])
                self.assertIn('; %s.' % cum, the['detail'])


class SaoLuuMayChu(unittest.TestCase):
    """Phần nối với máy chủ: tệp ứng dụng Google riêng, cấu hình rclone lạc chỗ, bản chụp sổ mục lục, lệnh từ trang, chờ sao lưu xong mới tự cập nhật."""

    def test_doc_tep_ung_dung_google_rieng(self):
        p = srv.GOOGLE_OAUTH
        self.addCleanup(lambda: os.path.exists(p) and os.remove(p))
        self.assertEqual(srv.google_oauth_tt(), ('thieu', None))
        self.assertIsNone(srv.google_oauth())
        viet(p, json.dumps({'installed': {'client_id': '123-abc.apps.googleusercontent.com', 'client_secret': 'GOCSPX-thu12345', 'project_id': 'x'}}))
        self.assertEqual(srv.google_oauth_tt(), KHOA_THU)
        self.assertEqual(srv.google_oauth(), KHOA_THU[1])
        for hong, tt in (({'installed': {'client_id': 'khong-phai-google', 'client_secret': 'GOCSPX-thu12345'}}, 'hong'),
                         ({'installed': {'client_id': '123-abc.apps.googleusercontent.com', 'client_secret': 'a b'}}, 'hong'), (['x'], 'hong'),
                         ({'web': {'client_id': '123-abc.apps.googleusercontent.com', 'client_secret': 'GOCSPX-thu12345'}}, 'sai-loai'),
                         ({'type': 'service_account', 'private_key': 'x'}, 'sai-loai')):
            viet(p, json.dumps(hong))
            self.assertEqual(srv.google_oauth_tt(), (tt, None), hong)
        viet(p, 'không phải json')
        self.assertEqual(srv.google_oauth_tt(), ('hong', None))

    def test_ung_dung_doc_tai_lieu_tach_khoi_ung_dung_sao_luu(self):
        p, ptl = srv.GOOGLE_OAUTH, srv.GOOGLE_OAUTH_TL
        self.assertNotEqual(os.path.normcase(p), os.path.normcase(ptl))
        for x in (p, ptl):
            self.addCleanup(lambda x=x: os.path.exists(x) and os.remove(x))
        self.assertEqual(srv.google_oauth_tl_tt(), ('thieu', None))
        viet(p, json.dumps({'installed': {'client_id': '123-abc.apps.googleusercontent.com', 'client_secret': 'GOCSPX-thu12345'}}))
        self.assertEqual(srv.google_oauth_tl_tt(), ('thieu', None))                       # có ứng dụng sao lưu không có nghĩa là có ứng dụng đọc tài liệu
        viet(ptl, json.dumps({'installed': {'client_id': '123-abc.apps.googleusercontent.com', 'client_secret': 'GOCSPX-thu12345'}}))
        self.assertEqual(srv.google_oauth_tl_tt(), ('trung', None))                       # chép tệp sao lưu sang: không nhận
        viet(ptl, json.dumps({'installed': {'client_id': '456-tailieu.apps.googleusercontent.com', 'client_secret': 'GOCSPX-tl123456'}}))
        self.assertEqual(srv.google_oauth_tl_tt(), ('dung', ('456-tailieu.apps.googleusercontent.com', 'GOCSPX-tl123456')))
        self.assertEqual(srv.google_oauth_tt(), KHOA_THU)                                 # phần sao lưu vẫn đọc đúng tệp của nó
        viet(ptl, json.dumps({'web': {'client_id': '456-tailieu.apps.googleusercontent.com', 'client_secret': 'GOCSPX-tl123456'}}))
        self.assertEqual(srv.google_oauth_tl_tt(), ('sai-loai', None))
        ph = next(x for x in mc.phong.PHONG if x.ma == 'drive')
        self.assertEqual((ph.thu_muc_sao_luu, ph._oauth_tt()), (srv.THU_MUC_MA, ('sai-loai', None)))   # phòng Tài Liệu Drive của máy chủ đọc đúng tệp này

    def test_tim_cau_hinh_rclone_lac_cho_khong_doc_noi_dung(self):
        la = os.environ['LOCALAPPDATA']
        ao = os.path.join(la, 'Packages', 'Claude_thu', 'LocalCache', 'Roaming', 'rclone', 'rclone.conf')
        viet(ao, '[saoluu]\ntype = drive\ntoken = BI-MAT\n')
        self.addCleanup(lambda: shutil.rmtree(os.path.join(la, 'Packages'), ignore_errors=True))
        ds = mc.sao_luu.cau_hinh_lac(rc=None)
        self.assertEqual(ds, [{'duong': ao, 'loai': 'msix'}])
        cu = mc.sao_luu.RCLONE_CONF
        mc.sao_luu.RCLONE_CONF = ao                                                       # máy chủ đang đọc chính tệp trong vùng ảo hoá
        self.addCleanup(lambda: setattr(mc.sao_luu, 'RCLONE_CONF', cu))
        self.assertEqual(mc.sao_luu.cau_hinh_lac(rc=None), [{'duong': ao, 'loai': 'ao-hoa'}])
        self.assertNotIn('BI-MAT', json.dumps(ds))
        self.assertEqual(mc.sao_luu._env()['RCLONE_CONFIG'], ao)                          # mọi lần chạy rclone đều ghim tệp cấu hình

    def test_chup_so_muc_luc_va_dung_lai_khi_khoi_phuc(self):
        goc = tempfile.mkdtemp(dir=TMP)
        db = chup_db(goc)
        self.assertEqual(tai_lieu.chup(db), 1)
        anh = tai_lieu.anh_cua(db)
        self.assertEqual(anh, os.path.join(goc, 'muc-luc-anh.db'))
        c = sqlite3.connect(anh)
        self.assertEqual(c.execute('PRAGMA integrity_check').fetchone()[0], 'ok')
        c.close()
        os.remove(db)                                                                    # khôi phục kho từ bản sao lưu: chỉ có bản chụp
        c = tai_lieu.mo(db)
        self.assertEqual(c.execute('SELECT loai, sua FROM tl WHERE duong = ?', ('a/b.docx',)).fetchone(), ('Hợp đồng', 1))   # việc người điều hành tự xếp vẫn còn
        c.close()
        self.assertIsNone(tai_lieu.chup(os.path.join(goc, 'chua-co.db')))

    def test_chup_tam_nam_trong_dang_ghi(self):
        """Bản chụp chưa gỡ chữ kín không bao giờ nằm ở thư mục được sao lưu chép, kể cả lúc đang ghi (B22 T002, CHK006)."""
        from unittest import mock
        from thienkhu import ghi_an_toan as gat
        kho = tempfile.mkdtemp(dir=TMP)
        nk = os.path.join(kho, '_DAU-NAO', 'Nhat-ky')
        os.makedirs(nk)
        db = chup_db(nk)
        cu = dict(gat._CHO)
        self.addCleanup(gat._CHO.update, cu)
        gat.dat_cho_tam(kho, os.path.join(kho, '_DAU-NAO', '.dang-ghi'))
        thay = []
        that = gat.thay_tam
        with mock.patch.object(gat, 'thay_tam', lambda t, d, **k: (thay.append((t, sorted(os.listdir(nk)))), that(t, d, **k))):
            self.assertEqual(tai_lieu.chup(db), 1)
        self.assertEqual(os.path.dirname(thay[0][0]), os.path.join(kho, '_DAU-NAO', '.dang-ghi'))
        self.assertNotIn('muc-luc-anh.db', thay[0][1])                                    # lúc đang ghi: Nhat-ky chỉ có sổ
        self.assertIn('muc-luc-anh.db', os.listdir(nk))
        self.assertEqual([t for t in os.listdir(nk) if 'dang-ghi' in t or t.endswith(('.tam', '.tmp'))], [])

    def test_ban_chup_khong_mang_chu_cua_kho_mat_hay_tep_ten_bi_mat(self):
        goc = tempfile.mkdtemp(dir=TMP)
        kho = os.path.join(goc, 'Kho')
        viet(os.path.join(kho, 'Luu-tru', 'Mat', 'Hop dong rieng.txt'), 'Hop dong rieng CHUOIKHOMAT771 gia von\n')
        viet(os.path.join(kho, 'Nhan-vien', 'An', 'Mật khẩu ngân hàng.txt'), 'tai khoan VCB CHUOIMATKHAU552\n')
        viet(os.path.join(kho, 'Nhan-vien', 'An', 'Bao gia thep.txt'), 'Bao gia thep CHUOITHUONG330\n')
        db = os.path.join(kho, '_DAU-NAO', 'Nhat-ky', 'muc-luc.db')
        tai_lieu.quet(kho, db)
        c = tai_lieu.mo(db)
        mat = c.execute("SELECT id FROM tl WHERE khu='mat'").fetchone()[0]
        c.close()
        self.assertTrue(tai_lieu.sua(kho, db, mat, 'Bảng lương', 'Bảng lương tháng mười', time.time())['kin'])   # tự xếp: vẫn trong kho mật, máy giữ vài chữ đầu làm mẫu
        self.assertEqual(tai_lieu.chup(db, bo=srv.khong_vao_anh), 1)
        with open(tai_lieu.anh_cua(db), 'rb') as f:
            tho = f.read().lower()
        for chuoi in (b'chuoikhomat771', b'chuoimatkhau552', 'Mật khẩu'.encode('utf-8').lower(), b'mat khau', b'hop dong rieng',
                      'tháng mười'.encode('utf-8'), b'thang muoi'):
            self.assertNotIn(chuoi, tho)                                                  # không còn chữ, tên hay mẫu của tệp sao lưu không chép
        self.assertIn(b'chuoithuong330', tho)
        c = sqlite3.connect(db)                                                           # sổ đang dùng không đổi
        self.assertEqual(c.execute('SELECT COUNT(*) FROM tl').fetchone()[0], 3)
        c.close()
        os.remove(db)                                                                     # dựng lại từ bản chụp: tìm được tệp thường
        c = tai_lieu.mo(db)
        self.assertEqual(c.execute('PRAGMA integrity_check').fetchone()[0], 'ok')
        self.assertEqual([r[0] for r in c.execute("SELECT duong FROM tl")], [os.path.join('Nhan-vien', 'An', 'Bao gia thep.txt')])
        self.assertEqual(c.execute("SELECT COUNT(*) FROM tim WHERE tim MATCH 'chuoithuong330'").fetchone()[0], 1)
        c.close()
        self.assertTrue(srv.khong_vao_anh('Luu-tru/Mat/a.pdf') and srv.khong_vao_anh('x.pdf', 'mat') and srv.khong_vao_anh('Nhan-vien\\An\\Mật Khẩu\\a.txt'))
        self.assertFalse(srv.khong_vao_anh('Luu-tru/Matxa/a.pdf') or srv.khong_vao_anh('Nhan-vien/An/Hop dong.docx'))

    def test_phat_hanh_tren_may_chu_vua_dung_lai(self):
        import contextlib
        import types
        spec = importlib.util.spec_from_file_location('phat_hanh_thu', os.path.join(GOC, 'cong-cu', 'phat-hanh.py'))
        ph = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ph)
        goc = tempfile.mkdtemp(dir=TMP)
        kho, ph.REPO = os.path.join(goc, 'Kho'), os.path.join(goc, 'repo')
        os.makedirs(os.path.join(ph.REPO, 'app'))
        viet(os.path.join(goc, 'BanViec.exe'), 'exe thử')
        goi = []
        ph.dung = lambda: goi.append('dung') or os.path.join(goc, 'BanViec.exe')
        ph.phat = lambda exe, k, dat: goi.append('phat')
        ph.goi_tai_ve = lambda exe: goi.append('goi')
        tcn = types.ModuleType('thu_cap_nhat')
        tcn.thu = lambda exe, k: goi.append('thu') or (0, 1)
        cu, argv = sys.modules.get('thu_cap_nhat'), sys.argv
        sys.modules['thu_cap_nhat'], sys.argv = tcn, ['phat-hanh.py', '--kho', kho]
        try:
            ra = io.StringIO()
            with contextlib.redirect_stdout(ra):
                self.assertEqual(ph.main(), 1)                                            # chưa có app/may-chu.txt: dừng trước khi dựng, chưa phát hành gì
                self.assertEqual(goi, [])
                viet(os.path.join(ph.REPO, 'app', 'may-chu.txt'), 'AAAAAAA-BBBBBBB-CCCCCCC-DDDDDDD-EEEEEEE-FFFFFFF-GGGGGGG-HHHHHHH')
                self.assertEqual(ph.main(), 0)                                            # kho chưa có bản nào đang phát hành: không có gì để thử cập nhật
                self.assertEqual(goi, ['dung', 'phat', 'goi'])
                viet(os.path.join(kho, 'Chung', 'Claude', 'tram', 'phien-ban.json'), json.dumps({'phien_ban': 1}))
                goi.clear()
                self.assertEqual(ph.main(), 1)                                            # có bản đang phát hành: vẫn thử cập nhật, chưa đạt thì không phát hành
                self.assertEqual(goi, ['dung', 'thu'])
            self.assertIn('Chưa có app\\may-chu.txt', ra.getvalue())
            self.assertIn('bỏ bước thử', ra.getvalue())
        finally:
            sys.argv = argv
            if cu:
                sys.modules['thu_cap_nhat'] = cu
            else:
                sys.modules.pop('thu_cap_nhat', None)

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
