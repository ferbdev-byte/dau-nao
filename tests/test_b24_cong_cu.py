# -*- coding: utf-8 -*-
"""B24 (T012): tự kiểm của cong-cu/mau-giao-dien.py: thư mục spec phải có (analyze-4 C17), --kiem-bang-ke bắt chuỗi mới ở src/js/,
loai-tru.txt sai dạng bị từ chối, bản đồ ra đúng dòng bảng kê (analyze-4 F38)."""
import subprocess

from khung import *  # noqa: F401,F403
import khung as K
from test_b24_chu_python import cong_cu


def setUpModule():
    getattr(K, 'bat_dau_b24', lambda: None)()


class B24CongCu(unittest.TestCase):

    def test_thu_muc_spec_rong_thi_thoat_khac_0(self):
        rong = tempfile.mkdtemp(dir=TMP)
        r = subprocess.run([sys.executable, '-X', 'utf8', os.path.join(GOC, 'cong-cu', 'mau-giao-dien.py'), '--spec', rong], capture_output=True,
                           env=dict(os.environ, SPECIFY_FEATURE_DIRECTORY=''), timeout=60)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('ban-do-man-moi.md', r.stderr.decode('utf-8', 'replace'))

    def test_kiem_bang_ke_bat_chuoi_moi_o_src_js(self):
        m = cong_cu()
        tep = {'van-phong/src/js/an-giang.js': "var a='Đã gửi email';\nvar b='Nút mới thêm vào trang cũ';\n",
               'tram/thu.py': "def f():\n    bao('Đã gửi email')\n", 'van-phong/src/than.html': '<div id="tram-x">Đã gửi email</div><p>Cũ vẫn còn</p>'}
        moc = {'van-phong/src/js/an-giang.js': "var a='Đã gửi email';\n", 'van-phong/src/than.html': '<p>Cũ vẫn còn</p>'}
        ds = lambda d, duoi: sorted(t for t in tep if t.startswith(d + '/') and t.endswith(duoi))  # noqa: E731
        lot, dem = m.kiem_bang_ke(m.Kho(['Đã gửi email'], []), doc=tep.get, ds=ds, doc_moc=moc.get)
        self.assertEqual([(b['tep'], b['lot']) for b in lot], [('van-phong/src/js/an-giang.js', ['Nút mới thêm vào trang cũ'])])
        lot, dem = m.kiem_bang_ke(m.Kho(['Đã gửi email'], [('=Nút mới thêm vào trang cũ', 'thử', 'B24-1a')]), doc=tep.get, ds=ds, doc_moc=moc.get)
        self.assertEqual((lot, dem), ([], {'thử': 1}))

    def test_loai_tru_dung_mot_chuoi(self):
        m = cong_cu()
        kho = m.Kho((), [('=Đang làm:', 'thử', 'B24-1a')])
        mot = lambda s: m.tach_chu("print(%r)" % s, 'py', 'tram/thu.py')[0]  # noqa: E731
        self.assertEqual(kho.tru(mot('Đang làm:')), 'thử')
        self.assertIsNone(kho.tru(mot('Đang làm: việc mới thêm sau này')), 'mẫu = chỉ khớp đúng chuỗi đó')
        self.assertEqual(kho.lot(mot('Đang làm: việc mới thêm sau này')), ['Đang làm: việc mới thêm sau này'])

    def test_kiem_diff_pr_cuoi_nhan_chu_da_ke(self):
        """B24-7 (T089): PR cuối không còn kieu_moi.chu(); chuỗi đổi qua được khi đã có trong bảng kê hay khớp loại trừ, chưa kê thì lọt.
        Trước PR cuối (không đưa bảng kê) chuỗi đã kê vẫn lọt: phải đi qua kieu_moi.chu()."""
        m = cong_cu()
        mot = lambda s: m.tach_chu("print(%r)" % s, 'py', 'tram/thu.py')[0]  # noqa: E731
        kho, bk = m.Kho((), [('=Dòng nhật ký', 'thử', 'B24-7')]), m.Kho(['Bộ đồng bộ trên máy này không chạy.'], [])
        self.assertEqual(m.loai_doi(mot('Bộ đồng bộ trên máy này không chạy.'), kho, bk), 'tru')
        self.assertEqual(m.loai_doi(mot('Dòng nhật ký'), kho, bk), 'tru')
        self.assertEqual(m.loai_doi(mot('Câu mới chưa ai kê vào bảng'), kho, bk), 'lot')
        self.assertEqual(m.loai_doi(mot('Bộ đồng bộ trên máy này không chạy.'), kho), 'lot')

    def test_kiem_id_so_muc_bo_sung_voi_phu_luc_a(self):
        """Review delta B24-1a: mảnh của mục bổ sung có ở Phụ lục A phải mang đúng ID phụ lục ghi; lệch là hỏng (--kiem-id)."""
        m = cong_cu()
        bk = ('### Phụ lục A: chữ nguyên văn\n\n| Dòng | Thuộc ID | Chữ nguyên văn |\n|---|---|---|\n'
              '| 10 | W-122, W-282 | Còn %d file một lượt chờ gửi |\n| 11 | W-129 | Máy chủ chưa xác nhận sau 10 phút. |\n\n'
              '### Phụ lục B\n\n' + m.BO_SUNG + ': thử\n\n'
              '- W-282 (`tram/hop_gui.py:1` ở HEAD): “file một lượt”\n'
              '- H-010 (`tram/hop_gui.py:2` ở HEAD): “Máy chủ chưa xác nhận sau 10 phút.”\n'
              '- H-092 (`tram/tram.py:3` ở HEAD): “lời không có ở phụ lục”\n\n## Mục sau\n')
        dem = {}
        self.assertEqual(m.kiem_id(bk, dem), (1, [('H-010', 'tram/hop_gui.py:2', 'Máy chủ chưa xác nhận sau 10 phút.', 'W-129')]))
        self.assertEqual(dem, {'dung': 1, 'con': 1, '': 1}, '"file một lượt" chỉ là chuỗi con của câu phụ lục: báo riêng, không kiểm (delta 2)')
        self.assertEqual(m.kiem_id(bk.replace('- H-010 (', '- W-129 (')), (1, []))

    def test_kiem_id_khop_dung_truoc_chuoi_con_va_chon_theo_giao_dien(self):
        """Review delta 2 B24-1a: (lỗ 1) mảnh khớp đúng một mảnh phụ lục thì không được mang ID của câu dài chỉ chứa nó; (lỗ 2) cùng chữ ở giao diện
        cũ và mới thì ID theo tệp: src/js/ban-viec.js, src/than.html, index.html lấy dòng nhóm CŨ, src/ban-moi/ lấy dòng nhóm MỚI."""
        m = cong_cu()
        bk = ('| ID | Nhóm | Người dùng thấy (chữ nguyên văn) | Loại | Mở | Làm gì | Mã | Ảnh | B25 | Màn mới | Kiểm |\n|---|---|---|---|---|---|---|---|---|---|---|\n'
              '| W-041 | MỚI · Hôm nay | x | | | | | | | | |\n| W-238 | CŨ · Gửi file | x | | | | | | | | |\n'
              '| W-050 | MỚI · Hôm nay | x | | | | | | | | |\n| W-250 | CŨ · Kế toán | x | | | | | | | | |\n\n'
              '### Phụ lục A: chữ nguyên văn\n\n| Dòng | Thuộc ID | Chữ nguyên văn |\n|---|---|---|\n'
              '| 1 | W-041 | Gửi file có biên nhận, máy chủ đã nhận thì hiện ngay |\n| 2 | W-238 | , máy chủ đã nhận |\n'
              '| 3 | W-050 | Thứ Hai |\n| 4 | W-250 | Thứ Hai |\n\n' + m.BO_SUNG + ': thử\n\n'
              '- W-041 (`van-phong/src/js/ban-viec.js:403` ở HEAD): “, máy chủ đã nhận”\n'
              '- W-050 (`van-phong/src/js/ban-viec.js:264` ở HEAD): “Thứ Hai”\n'
              '- W-050 (`van-phong/src/ban-moi/ui.js:202` ở HEAD): “Thứ Hai”\n\n## Mục sau\n')
        co, lech = m.kiem_id(bk)
        self.assertEqual((co, [(x[0], x[1], x[3]) for x in lech]),
                         (3, [('W-041', 'van-phong/src/js/ban-viec.js:403', 'W-238'), ('W-050', 'van-phong/src/js/ban-viec.js:264', 'W-250')]))
        self.assertEqual(m.kiem_id(bk.replace('- W-041 (', '- W-238 (').replace('- W-050 (`van-phong/src/js', '- W-250 (`van-phong/src/js')), (3, []))

    def test_loai_tru_sai_dang_bi_tu_choi(self):
        m = cong_cu()
        p = os.path.join(tempfile.mkdtemp(dir=TMP), 'loai-tru.txt')
        viet(p, 'mẫu không có lý do\n')
        with self.assertRaises(ValueError):
            m.doc_loai_tru(p)
        viet(p, 'tram/tram.py:main\tloại cả hàm\tB24-1a\n')
        with self.assertRaises(ValueError):
            m.doc_loai_tru(p)
        m.doc_loai_tru(os.path.join(GOC, 'tests', 'mau-giao-dien', 'loai-tru.txt'))

    def test_ban_do_ra_dong_bang_ke(self):
        m = cong_cu()
        bd = ('| W-001 | x | M25 Phục vụ trang | màn mới | B24-7 | FR-005, FR-006 |  |\n'
              '| W-189 | x | — | (e) KHÔNG CÓ CHỨC NĂNG: nút bị ẩn (`a.css:5`) | — | — | ghi chú |\n'
              '| H-012 | x | M27 Hộp | (b) GIỮ NGUYÊN: SmartScreen | B24-6 | — |  |\n')
        self.assertEqual(m.bang_ke_tsv(bd, {'W-001': 'test_W_001_trang'}),
                         [('W-001', 'man-moi', 'M25', 'B24-7', 'FR-005,FR-006', 'test_W_001_trang', '-'),
                          ('W-189', 'e', '-', '-', '-', '-', 'nút bị ẩn (`a.css:5`)'),
                          ('H-012', 'b', 'M27', 'B24-6', '-', '-', 'SmartScreen')])
