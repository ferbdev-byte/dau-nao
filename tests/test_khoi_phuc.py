# -*- coding: utf-8 -*-
"""Lấy lại một phiên bản tài liệu Drive máy chủ đã giữ (thienkhu/khoi_phuc.py; trang AI tài liệu → Lịch sử → Lấy bản này ra): bản cũ và tài liệu
đã mất khỏi Drive vẫn lấy ra được, đúng SHA-256 sổ phiên bản, ra thư mục mới trong Luu-tru\\_Khoi-phuc (đi cùng sao lưu, sổ mục lục không quét),
chỉ tài khoản chạy máy chủ và quản trị máy mở được, không ghi đè, không đổi kho hay sổ; bản chép hỏng thì không đưa ra; chỉ quản trị viên. Drive mô phỏng như test_bao_cao_dh; không gọi Claude, mạng hay Google.
Chạy riêng: python van-phong/test_server.py test_khoi_phuc"""
import re
import subprocess
import tempfile

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu import khoi_phuc, phien_ban  # noqa: E402
from test_bao_cao_dh import G, NOW, THEM, dp, them_tai_lieu  # noqa: E402  (Drive mô phỏng và tài liệu giả lập dùng chung)
from test_quyet_dinh import goi  # noqa: E402


def anh_kho(kho):
    """SHA-256 và giờ sửa của mọi tệp trong kho, để so trước và sau."""
    ra = {}
    for g, _ds, ts in os.walk(kho):
        for t in ts:
            p = os.path.join(g, t)
            ra[os.path.relpath(p, kho)] = (phien_ban.sha256(p), os.path.getmtime(p))
    return ra


class _KhoiPhuc(unittest.TestCase):
    MAU = None      # (gốc, kho, sổ mục lục) dựng một lần cho cả file; mỗi kiểm thử chép ra một kho riêng (dựng lại mỗi lần chậm)

    def setUp(self):
        self.cu_q = (tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_CHUNG, tai_lieu.CHUNG, tai_lieu.DRIVE_BAN, tai_lieu.DRIVE_GHIM)
        tai_lieu.PHAN_QUYEN = tai_lieu.DRIVE_CHUNG = tai_lieu.CHUNG = tai_lieu.DRIVE_BAN = tai_lieu.DRIVE_GHIM = None
        if _KhoiPhuc.MAU is None:
            goc = tempfile.mkdtemp(dir=TMP)
            kho, db = dp.dung(goc)
            them_tai_lieu(kho, db)                                                      # hợp đồng HD_ThepViet: phiên bản 1
            moi = [d.replace('52.000', '55.000') for d in THEM['hdX'][1]]
            them_tai_lieu(kho, db, '2026-11-22 09:00', doi={'hdX': moi})                # phiên bản 2: sửa giá
            them_tai_lieu(kho, db, '2026-11-22 10:00', bo=('hdX',))                     # rồi bị xoá khỏi Drive
            _KhoiPhuc.MAU = (goc, kho, db)
        goc, kho, db = _KhoiPhuc.MAU
        rieng = tempfile.mkdtemp(dir=TMP)
        shutil.copytree(goc, rieng, dirs_exist_ok=True)
        self.kho, self.db = os.path.join(rieng, os.path.relpath(kho, goc)), os.path.join(rieng, os.path.relpath(db, goc))
        self.ban = phien_ban.doc(self.kho)['tep'][G['hdX']]
        self.dich = tempfile.mkdtemp(dir=TMP)

    def tearDown(self):
        tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_CHUNG, tai_lieu.CHUNG, tai_lieu.DRIVE_BAN, tai_lieu.DRIVE_GHIM = self.cu_q


class KhoiPhucBan(_KhoiPhuc):
    def test_lay_ban_cu_cua_tai_lieu_da_mat_khoi_drive(self):
        self.assertTrue(self.ban['mat'])
        self.assertEqual(len(self.ban['ban']), 2)
        truoc = anh_kho(self.kho)
        for n, gia in ((1, '52.000'), (2, '55.000')):
            r = khoi_phuc.lay_ban(self.kho, self.db, G['hdX'], n, self.dich, now=NOW)
            self.assertNotIn('loi', r, r)
            self.assertEqual(os.path.dirname(os.path.dirname(r['duong'])), self.dich)
            self.assertEqual((os.path.basename(r['duong']), os.path.dirname(r['duong'])), ('HD_ThepViet.docx', r['thu_muc']))
            self.assertTrue(os.path.basename(r['thu_muc']).endswith(' %s v%d' % (G['hdX'][:10], n)), r['thu_muc'])
            self.assertEqual(phien_ban.sha256(r['duong']), self.ban['ban'][n - 1]['sha'])
            self.assertTrue(any(gia in d for d in phien_ban.doc_dong(r['duong'])))
            self.assertIn('phiên bản %d/2' % n, r['msg'])
            self.assertIn('máy chủ không ghi gì lên Drive', r['msg'])
        self.assertEqual(anh_kho(self.kho), truoc)                               # kho, bản chép, sổ phiên bản không đổi
        r1 = khoi_phuc.lay_ban(self.kho, self.db, G['hdX'], 1, self.dich, now=NOW)
        r2 = khoi_phuc.lay_ban(self.kho, self.db, G['hdX'], 1, self.dich, now=NOW)
        self.assertTrue(r2['thu_muc'].endswith(' (3)') and r1['thu_muc'].endswith(' (2)'), (r1, r2))   # cùng giây: thư mục mới, không ghi đè
        self.assertEqual(phien_ban.sha256(r1['duong']), phien_ban.sha256(r2['duong']))
        self.assertEqual(len(os.listdir(self.dich)), 4)

    def test_khong_lay_khi_khong_co_hay_ban_chep_hong(self):
        for fid, n, mau in (('x', 1, 'không hợp lệ'), ('F' + 'z' * 26, 1, 'Không có tài liệu này'), (G['hdX'], 9, 'Không có phiên bản đó'),
                            (G['hdX'], 'a', 'Chọn một phiên bản'), (G['hdX'], None, 'Chọn một phiên bản')):
            self.assertIn(mau, khoi_phuc.lay_ban(self.kho, self.db, fid, n, self.dich).get('loi', ''), (fid, n))
        with open(os.path.join(self.kho, self.ban['ban'][1]['tep']), 'ab') as f:
            f.write(b'hong')
        self.assertIn('hỏng hay mất', khoi_phuc.lay_ban(self.kho, self.db, G['hdX'], 2, self.dich)['loi'])
        self.assertEqual(os.listdir(self.dich), [])

    def test_lech_ma_bam_voi_ban_chi_doc_khong_sot_tam(self):
        """Review M v2 NÊN SỬA 5: bản trong kho phiên bản chỉ đọc thì tạm chép ra (copy2) cũng chỉ đọc; lối lệch SHA-256 sau khi chép vẫn trả
        lỗi rõ, không ném PermissionError, không để lại tạm hay thư mục vừa tạo. Cùng lối ở phien_ban._chep (ghi kho phiên bản)."""
        import stat
        from unittest import mock
        nguon = os.path.join(self.kho, self.ban['ban'][0]['tep'])
        os.chmod(nguon, stat.S_IREAD)
        self.addCleanup(os.chmod, nguon, stat.S_IWRITE | stat.S_IREAD)
        that = phien_ban.sha256
        with mock.patch.object(phien_ban, 'sha256', side_effect=lambda p: 'sai' if p.endswith('.dang-ghi.tmp') else that(p)):
            r = khoi_phuc.lay_ban(self.kho, self.db, G['hdX'], 1, self.dich, now=NOW)
            self.assertIn('không khớp SHA-256', r.get('loi', ''), r)
            self.assertEqual(os.listdir(self.dich), [])
            d = tempfile.mkdtemp(dir=TMP)
            self.assertIsNone(phien_ban._chep(d, nguon, '0' * 64))
            self.assertEqual([t for _g, _ds, ts in os.walk(d) for t in ts], [])

    def test_lech_ma_bam_chi_xoa_tam_cua_luot_minh(self):
        """Codex gói 1 mục 4: lệch SHA-256 thì chỉ xoá bản tạm của lượt chép, không xoá đệ quy thư mục ra (tệp khác vừa được đặt vào đó còn)."""
        from unittest import mock
        that = phien_ban.sha256
        khac = []

        def bam(p):
            if p.endswith('.dang-ghi.tmp'):
                khac.append(os.path.join(os.path.dirname(p), 'cua nguoi khac.txt'))
                viet(khac[-1], 'giu')
                return 'sai'
            return that(p)
        with mock.patch.object(phien_ban, 'sha256', bam):
            r = khoi_phuc.lay_ban(self.kho, self.db, G['hdX'], 1, self.dich, now=NOW)
        self.assertIn('không khớp SHA-256', r.get('loi', ''), r)
        self.assertTrue(os.path.isfile(khac[0]))
        self.assertEqual(os.listdir(os.path.dirname(khac[0])), ['cua nguoi khac.txt'])

    def test_ten_dat_duoc_tren_windows(self):
        for ten, duoi, ra in (('Hop dong', '.docx', 'Hop dong.docx'), ('BG.docx', '.docx', 'BG.docx'), ('a:b?c*.pdf', '.pdf', 'a_b_c_.pdf'),
                              ('CON', '.docx', '_CON.docx'), ('nul.txt', '.txt', '_nul.txt'), ('báo giá. ', '.docx', 'báo giá.docx'), ('...', '', '_')):
            self.assertEqual(khoi_phuc.ten_an_toan(ten, duoi), ra, ten)
        dai = khoi_phuc.ten_an_toan('x' * 300, '.docx')
        self.assertTrue(len(dai) <= 150 and dai.endswith('.docx'), dai)


class KhoiPhucTrang(_KhoiPhuc):
    def setUp(self):
        super().setUp()
        self.cu = (srv.KHO, srv.TL_DB, srv.KHOI_PHUC, os.environ.get('DAUNAO_TRI_THUC'))
        srv.KHO, srv.TL_DB, srv.KHOI_PHUC = self.kho, self.db, self.dich
        os.environ['DAUNAO_TRI_THUC'] = '1'
        dang_nhap_quan_tri(self)

    def tearDown(self):
        srv.KHO, srv.TL_DB, srv.KHOI_PHUC, bat = self.cu
        if bat is None:
            os.environ.pop('DAUNAO_TRI_THUC', None)
        else:
            os.environ['DAUNAO_TRI_THUC'] = bat
        super().tearDown()

    def test_chi_quan_tri_lay_duoc_ra_ngoai_kho(self):
        than = {'viec': 'lay_ban', 'fid': G['hdX'], 'n': 1}
        self.assertEqual(goi('/api/tai-lieu', than, {})[0], 401)
        self.assertEqual(os.listdir(self.dich), [])
        ma, j = goi('/api/tai-lieu', than)
        self.assertEqual(ma, 200, j)
        self.assertEqual(j['ten'], 'HD_ThepViet.docx')
        self.assertEqual(phien_ban.sha256(os.path.join(j['thu_muc'], j['ten'])), self.ban['ban'][0]['sha'])
        self.assertEqual(os.path.dirname(j['thu_muc']), self.dich)
        self.assertIn('không hợp lệ', goi('/api/tai-lieu', dict(than, fid='x'))[1]['error'])
        os.environ['DAUNAO_TRI_THUC'] = '0'
        self.assertIn('Kho tri thức đang tắt', goi('/api/tai-lieu', than)[1]['error'])
        self.assertEqual(len(os.listdir(self.dich)), 1)

    def test_nut_trong_lich_su_phien_ban(self):
        with open(os.path.join(HERE, 'index.html'), encoding='utf-8') as f:
            t = f.read()
        for y in ("viec:'lay_ban'", "'Lấy bản này ra'", "target:'khoi-phuc'", 'máy chủ không ghi gì lên Drive'):
            self.assertIn(y, t)
        kho, mac = self.cu[0], self.cu[2]                       # chỗ mặc định: trong kho, vùng Luu-tru đi cùng sao lưu mã hoá
        self.assertEqual(mac, os.path.join(kho, 'Luu-tru', '_Khoi-phuc'))
        self.assertIn('_Khoi-phuc', srv.SKIP_DIRS)

    def test_thu_muc_khoi_phuc_duoc_khoa_va_di_cung_sao_luu(self):
        dich = os.path.join(self.kho, 'Luu-tru', '_Khoi-phuc')
        r = khoi_phuc.lay_ban(self.kho, self.db, G['hdX'], 1, dich)
        self.assertNotIn('loi', r, r)
        if os.name == 'nt':                                      # chỉ còn SYSTEM, Administrators và đúng tài khoản đang chạy
            ra = subprocess.run(['icacls', dich], stdout=subprocess.PIPE).stdout.decode('utf-8', 'replace')
            for cam in ('\\Users:', 'Authenticated Users', 'Everyone'):
                self.assertNotIn(cam, ra)
            self.assertIn(os.environ['USERNAME'] + ':(OI)(CI)(F)', ra)
            self.assertNotIn('(I)', ra.split('\n')[0])                 # không kế thừa quyền của ổ đĩa
        else:
            self.assertEqual(os.stat(dich).st_mode & 0o077, 0)
        tai_lieu.quet(self.kho, self.db)                          # sổ mục lục không đưa bản lấy ra vào tìm kiếm
        c = tai_lieu.mo(self.db)
        self.assertEqual([d for (d,) in c.execute('SELECT duong FROM tl') if '_Khoi-phuc' in d], [])
        c.close()

        def loai(p, mau):                                         # luật lọc kiểu rclone: ** mọi tầng, * trong một tầng, / đầu là gốc kho
            mau = mau.split(' ', 1)[1] if mau.startswith(('+ ', '- ')) else mau
            rx = re.escape(mau).replace(r'\*\*', '.*').replace(r'\*', '[^/]*')
            return re.search(('^' if mau.startswith('/') else '(^|/)') + rx.lstrip('/') + '$', p.lstrip('/')) is not None
        p = '/Luu-tru/_Khoi-phuc/2026-11-23_101500 Fabc v1/HD_ThepViet.docx'
        for mau in srv.BK_LOC + srv.BK_LOC_CLOUD:
            self.assertFalse(not mau.startswith('+ ') and loai(p, mau), mau)   # không luật sao lưu nào bỏ thư mục này

    @unittest.skipUnless(os.name == 'nt', 'quyền NTFS chỉ có trên Windows')
    def test_khoa_quyen_khong_thanh_thi_khong_chep_ra(self):
        """icacls không đặt được quyền (bỏ qua lặng lẽ) thì đọc lại thấy thư mục vẫn kế thừa quyền ổ đĩa: không chép tài liệu ra đó."""
        cu = khoi_phuc._dat_quyen
        self.addCleanup(setattr, khoi_phuc, '_dat_quyen', cu)
        khoi_phuc._dat_quyen = lambda p, sid: None
        dich = os.path.join(self.kho, 'Luu-tru', '_Khoi-phuc-thu')
        r = khoi_phuc.lay_ban(self.kho, self.db, G['hdX'], 1, dich)
        self.assertIn('Không khoá được quyền truy cập', r.get('loi', ''))
        self.assertEqual(os.listdir(dich), [])
