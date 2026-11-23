# -*- coding: utf-8 -*-
"""Lấy lại một phiên bản tài liệu Drive máy chủ đã giữ (thienkhu/khoi_phuc.py; trang AI tài liệu → Lịch sử → Lấy bản này ra): bản cũ và tài liệu
đã mất khỏi Drive vẫn lấy ra được, đúng SHA-256 sổ phiên bản, ra thư mục mới ngoài kho, không ghi đè, không đổi kho hay sổ; bản chép hỏng thì
không đưa ra; chỉ quản trị viên. Drive mô phỏng như test_bao_cao_dh; không gọi Claude, mạng hay Google.
Chạy riêng: python van-phong/test_server.py test_khoi_phuc"""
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
    def setUp(self):
        self.cu_q = (tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_CHUNG, tai_lieu.CHUNG, tai_lieu.DRIVE_BAN, tai_lieu.DRIVE_GHIM)
        tai_lieu.PHAN_QUYEN = tai_lieu.DRIVE_CHUNG = tai_lieu.CHUNG = tai_lieu.DRIVE_BAN = tai_lieu.DRIVE_GHIM = None
        self.kho, self.db = dp.dung(tempfile.mkdtemp(dir=TMP))
        them_tai_lieu(self.kho, self.db)                                                # hợp đồng HD_ThepViet: phiên bản 1
        moi = [d.replace('52.000', '55.000') for d in THEM['hdX'][1]]
        them_tai_lieu(self.kho, self.db, '2026-11-22 09:00', doi={'hdX': moi})          # phiên bản 2: sửa giá
        them_tai_lieu(self.kho, self.db, '2026-11-22 10:00', bo=('hdX',))               # rồi bị xoá khỏi Drive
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
        kho, mac = self.cu[0], self.cu[2]                       # chỗ mặc định: cạnh kho, không nằm trong kho
        self.assertEqual(mac, os.path.normpath(kho) + '-khoi-phuc')
        self.assertFalse(os.path.normcase(mac).startswith(os.path.normcase(os.path.join(kho, ''))))
