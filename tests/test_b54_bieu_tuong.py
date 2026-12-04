# -*- coding: utf-8 -*-
"""B54: biểu tượng Bàn Việc mới (lõi sáng, ba chấm trên quỹ đạo) và biểu tượng khay theo trạng thái.

Bộ dựng cong-cu/bieu-tuong.py ghi mọi tệp (ico đủ cỡ, ico khay, PNG 512, hai SVG); bài so tệp trong kho mã với bản dựng lại, xem cỡ nhỏ có vẽ
riêng, khay mất kết nối có đúng là xám. Phần khay của Bàn Việc (tram/khay.py) thử bằng hàm thay trong tiến trình nên chạy được trên CI không
Windows. Bài đọc tài nguyên exe chỉ chạy trên Windows có PyInstaller: gắn ban-viec.ico vào một bản chép tệp mồi của PyInstaller bằng chính hàm
PyInstaller dùng lúc đóng gói (--icon), rồi đọc lại bảng tài nguyên.
"""
import base64
import importlib.util
import shutil
import struct

from khung import *  # noqa: F401,F403

CONG_CU = os.path.join(GOC, 'cong-cu', 'bieu-tuong.py')
VENDOR = os.path.join(HERE, 'vendor')
CO = {16, 20, 24, 32, 40, 48, 64, 128, 256}


def nap():
    sp = importlib.util.spec_from_file_location('bieu_tuong', CONG_CU)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def doc(*p):
    with open(os.path.join(*p), 'rb') as f:
        return f.read()


def co_cua(du):
    """Cỡ các ảnh ghi trong đầu một tệp .ico."""
    return [du[6 + 16 * i] or 256 for i in range(struct.unpack_from('<H', du, 4)[0])]


def sac(dib):
    """Độ lệch lớn nhất giữa ba kênh màu trong các điểm nhìn thấy của một ảnh bitmap 32 bit trong .ico (0 là xám hẳn)."""
    n = struct.unpack_from('<i', dib, 4)[0]
    diem = [dib[40 + 4 * i:44 + 4 * i] for i in range(n * n)]
    return max(max(d[:3]) - min(d[:3]) for d in diem if d[3])


class B54BieuTuong(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.m = nap()
        cls.mau = cls.m.doc_mau()

    def test_tep_trong_kho_la_ban_bo_dung_lam_ra(self):
        """Đổi hình hay token mà quên chạy python cong-cu/bieu-tuong.py: HỎNG."""
        tep = self.m.tat_ca()
        self.assertEqual(sorted(os.path.basename(p) for p in tep), ['ban-viec-512.png', 'ban-viec-nho.svg', 'ban-viec.ico', 'ban-viec.svg',
                                                                    'khay-lam.ico', 'khay-mat.ico', 'khay-moi.ico'])
        for p, du in tep.items():
            self.assertEqual(doc(p), du, 'chạy python cong-cu/bieu-tuong.py để dựng lại %s' % os.path.basename(p))

    def test_du_co(self):
        self.assertEqual(set(co_cua(doc(VENDOR, 'ban-viec.ico'))), CO)
        self.assertEqual(struct.unpack_from('>II', doc(VENDOR, 'ban-viec-512.png'), 16), (512, 512))
        for k in self.m.KHAY:
            self.assertEqual(co_cua(doc(VENDOR, 'khay-%s.ico' % k)), [16, 20, 24, 32], k)

    def test_co_nho_ve_rieng(self):
        """Cỡ 16 tới 24 không phải bản lớn thu nhỏ: bỏ viền và vòng quỹ đạo, chấm to hơn; đúng bản đó nằm trong tệp .ico."""
        nho, lon = self.m.hinh(self.mau, nho=True), self.m.hinh(self.mau)
        self.assertEqual([h[0] for h in nho], ['hop', 'loi', 'tron', 'tron', 'tron'])
        self.assertIn('vong', [h[0] for h in lon])
        self.assertGreater(nho[-1][3], lon[-1][3])
        anh = self.m.anh_trong_ico(doc(VENDOR, 'ban-viec.ico'))
        for n in (16, 20, 24):
            self.assertIn(self.m.dib(n, self.m.ve(n, nho)), anh, n)
        self.assertIn(self.m.dib(32, self.m.ve(32, lon)), anh)

    def test_ba_cham_cam_xanh_duong_xanh_la(self):
        cham = [h[4] for h in self.m.hinh(self.mau, nho=True) if h[0] == 'tron']
        self.assertEqual(cham, [(0xff, 0x9f, 0x43), (0x60, 0xa5, 0xfa), (0x3d, 0xdc, 0x97)])

    def test_khay_mat_ket_noi_la_xam_khong_do(self):
        for dib in self.m.anh_trong_ico(doc(VENDOR, 'khay-mat.ico')):
            self.assertLessEqual(sac(dib), 16)
        self.assertGreater(sac(self.m.anh_trong_ico(doc(VENDOR, 'ban-viec.ico'))[0]), 100)      # bài phân biệt được: bản thường có màu

    def test_khay_viec_moi_co_cham_va_dang_lam_loi_diu(self):
        diem = lambda kieu, x, y: self.m.ve(32, self.m.hinh(self.mau, kieu))[y][4 * x:4 * x + 3]  # noqa: E731
        self.assertEqual(diem('moi', 25, 7), bytes(self.mau['chu']))             # chấm trắng ở góc trên phải
        self.assertNotEqual(diem('thuong', 25, 7), bytes(self.mau['chu']))
        self.assertLess(sum(diem('lam', 16, 16)), sum(diem('thuong', 16, 16)) - 150)     # lõi dịu hẳn so với bản thường

    def test_svg_cung_hinh_voi_anh_diem(self):
        s = doc(HERE, 'src', 'anh', 'ban-viec.svg').decode()
        self.assertEqual((s.count('<rect'), s.count('<circle'), s.count('radialGradient id=')), (2, 8, 1))
        self.assertNotIn('\n', s)
        for mau in ('#ff9f43', '#60a5fa', '#3ddc97'):
            self.assertIn('fill="%s"' % mau, s)

    def test_trang_ban_viec_co_favicon_va_logo(self):
        url = 'data:image/svg+xml;base64,' + base64.b64encode(doc(HERE, 'src', 'anh', 'ban-viec-nho.svg')).decode()
        trang = doc(HERE, 'ban-viec.html').decode('utf-8')
        self.assertIn('<link rel="icon" href="%s">' % url, trang)
        self.assertIn('background:url(%s) center/contain no-repeat' % url, trang)
        self.assertNotIn('BIEU_TUONG', trang)

    def test_the_link_tai_co_anh_512(self):
        with urllib.request.urlopen(BASE + '/ban-viec-512.png', timeout=10) as r:
            self.assertEqual((r.status, r.headers['Content-Type'], r.read()), (200, 'image/png', doc(VENDOR, 'ban-viec-512.png')))
        self.assertIn('src="/ban-viec-512.png"', doc(HERE, 'host-moi.html').decode('utf-8'))

    def test_exe_mang_bieu_tuong_khay(self):
        """BanViec.exe đóng kèm bốn tệp khay vào web/vendor, đúng chỗ tram/khay.py tìm; chạy từ mã nguồn thì tìm ở van-phong/vendor."""
        import khay
        lenh = doc(GOC, 'tram', 'dong_goi.py').decode('utf-8')
        self.assertIn("for x in ('--add-data', os.path.join(VP, 'vendor', t) + os.pathsep + 'web/vendor')", lenh)
        for k, ten in khay.BIEU_TUONG.items():
            self.assertIn("'%s'" % ten, lenh)
            self.assertTrue(os.path.samefile(khay.tep_bieu_tuong(k), os.path.join(VENDOR, ten)), k)
        self.assertEqual(sorted(khay.BIEU_TUONG), ['lam', 'mat', 'moi', 'thuong'])

    def test_trang_thai_khay(self):
        import khay
        self.assertEqual([khay.trang_thai(*a) for a in ((False, 2, 1), (True, 2, 1), (True, 0, 1), (True, 0, 0))], ['mat', 'lam', 'moi', 'thuong'])

    def test_nhip_khay(self):
        """Đang làm: xen bản lõi dịu với bản thường mỗi nhịp. Trạng thái khác: đổi một lần rồi đứng yên. Chữ gợi ý nói cùng điều với hình.
        Khay chưa gắn (hàm vẽ trả None): không ghi nhận, nhịp sau thử lại."""
        import khay
        ve, tra = [], [None]
        cu = khay._ve, dict(khay._BT)
        khay._ve = lambda loai, chu: ve.append((loai, chu)) or (tra[0] if loai == 'bieu_tuong' else None)
        khay._BT.update(ten='Bàn Việc An', hien=('thuong', 'thuong'), nhip=0)
        try:
            khay.nhip('mat')
            self.assertEqual(khay._BT['hien'], ('thuong', 'thuong'))
            tra[0] = True
            del ve[:]
            for tt in ('mat', 'mat', 'lam', 'lam', 'lam', 'moi', 'moi', 'thuong'):
                khay.nhip(tt)
        finally:
            khay._ve = cu[0]
            khay._BT.update(cu[1])
        self.assertEqual([c for loai, c in ve if loai == 'bieu_tuong'], ['mat', 'lam', 'thuong', 'lam', 'moi', 'thuong'])
        self.assertEqual([c for loai, c in ve if loai == 'goi_y'][:1] + [c for loai, c in ve if loai == 'goi_y'][-2:],
                         ['Bàn Việc An · đang mất kết nối', 'Bàn Việc An · có việc mới', 'Bàn Việc An'])
        self.assertIn(('goi_y', 'Bàn Việc An · trợ lý đang làm việc'), ve)

    def test_khay_tt_doc_kenh_va_hop_thu(self):
        import kenh
        import khoi_dong
        import tram
        d = tempfile.mkdtemp(dir=TMP)
        cu = dict(kenh.KT)
        try:
            kenh.KT.update(noi=True, luc=1)
            self.assertEqual(khoi_dong.khay_tt(d), 'thuong')
            for ngan, tt in (('viec-moi', 'moi'), ('dang-lam', 'lam')):
                os.makedirs(os.path.join(d, tram.HOP_THU, ngan))
                with open(os.path.join(d, tram.HOP_THU, ngan, 'viec.md'), 'w', encoding='utf-8') as f:
                    f.write('# Việc thử\n')
                self.assertEqual(khoi_dong.khay_tt(d), tt)
            kenh.KT.update(noi=False)                   # đã từng nối, giờ không nối được: mất kết nối, dù đang có việc
            self.assertEqual(khoi_dong.khay_tt(d), 'mat')
        finally:
            kenh.KT.clear()
            kenh.KT.update(cu)

    def test_vong_chinh_goi_nhip_khay(self):
        s = doc(GOC, 'tram', 'khoi_dong.py').decode('utf-8')
        self.assertRegex(s, r"if dem % 5 == 1:\s+tt_khay = khay_tt\(c\['thu_muc'\]\)\s+khay\.nhip\(tt_khay\)")

    def test_ban_moi_co_loi_cho_nguoi_dung(self):
        import tram
        self.assertGreaterEqual(tram.PHIEN_BAN, 92)
        self.assertIn('biểu tượng mới', ' '.join(tram.THAY_DOI[92]))

    def test_doc_bieu_tuong_trong_exe(self):
        """Đóng gói có biểu tượng: gắn ban-viec.ico vào một exe bằng hàm PyInstaller dùng cho --icon rồi đọc lại tài nguyên của exe đó."""
        try:
            import PyInstaller
            from PyInstaller.utils.win32 import icon
        except Exception:
            self.skipTest('máy này không có PyInstaller cho Windows')
        moi = os.path.join(os.path.dirname(PyInstaller.__file__), 'bootloader', 'Windows-64bit-intel', 'runw.exe')
        if os.name != 'nt' or not os.path.isfile(moi):
            self.skipTest('chỉ chạy trên Windows có tệp mồi của PyInstaller')
        exe = os.path.join(tempfile.mkdtemp(dir=TMP), 'thu.exe')
        shutil.copyfile(moi, exe)
        self.assertEqual(self.m.anh_trong_exe(exe), [])
        icon.CopyIcons_FromIco(exe, [self.m.RA])
        self.assertEqual(set(self.m.anh_trong_exe(exe)), set(self.m.anh_trong_ico(doc(self.m.RA))))
        self.assertEqual(len(self.m.anh_trong_exe(exe)), len(CO))
