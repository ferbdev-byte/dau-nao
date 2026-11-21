# -*- coding: utf-8 -*-
"""Kho tri thức (thienkhu/tri_thuc.py): phiên bản của tài liệu Drive, trạng thái theo ngăn, bản đã duyệt khớp theo SHA-256, bằng chứng đánh số,
quyền đọc của người hỏi, kiểm câu trả lời của đầu não. Không gọi đầu não (dùng hàm giả), không gọi mạng; phần kéo Drive bằng rclone thật nằm ở
test_dien_tap_chay_tron (bỏ qua khi máy không có rclone). Chạy riêng: python van-phong/test_server.py test_tri_thuc"""
import importlib.util
import shutil
import subprocess
import tempfile

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu import tri_thuc  # noqa: E402

_sp = importlib.util.spec_from_file_location('dien_tap_tri_thuc', os.path.join(GOC, 'cong-cu', 'dien-tap-tri-thuc.py'))
dt = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(dt)                       # dữ liệu mẫu và cách ghi file Word dùng chung với cong-cu/dien-tap-tri-thuc.py
LAM = os.path.join('Luu-tru', '_Drive', '01_LamViec_NhanSu', 'An', '2_ChoDuyet', dt.TEN)
CU = os.path.join('Luu-tru', '_Drive-cu', '2026-11-18', '01_LamViec_NhanSu', 'An', '2_ChoDuyet', dt.TEN)
DUYET = os.path.join('Luu-tru', '_Drive', '02_BaoCao_DaDuyet', 'BaoGia', dt.TEN)
LUONG = os.path.join('Luu-tru', '_Drive', '01_LamViec_NhanSu', 'An', '1_DangLam', 'Bang luong T11.docx')


class TriThuc(unittest.TestCase):
    def setUp(self):
        self.kho = os.path.join(tempfile.mkdtemp(dir=TMP), 'Kho')
        for b in ('An', 'Binh'):
            os.makedirs(os.path.join(self.kho, 'Nhan-vien', b))
        viet(os.path.join(self.kho, 'Luu-tru', '_Drive', '_so.json'), json.dumps({'nguon': [
            {'ten': 'Cong ty/' + x, 'duong': 'Cong ty/' + x, 'noi': 'toi', 'dich': x} for x in ('01_LamViec_NhanSu', '02_BaoCao_DaDuyet')]}))
        dt.viet_docx(os.path.join(self.kho, CU), dt.BAN_1, dt.luc('2026-11-10 15:20'))
        dt.viet_docx(os.path.join(self.kho, LAM), dt.BAN_2, dt.luc('2026-11-18 10:05'))
        os.makedirs(os.path.dirname(os.path.join(self.kho, DUYET)))
        shutil.copyfile(os.path.join(self.kho, CU), os.path.join(self.kho, DUYET))         # người duyệt chép đúng bản 1
        os.utime(os.path.join(self.kho, DUYET), (dt.luc('2026-11-12 08:45'),) * 2)
        dt.viet_docx(os.path.join(self.kho, LUONG), dt.LUONG, dt.luc('2026-11-11 09:00'))
        self.db = os.path.join(self.kho, '_DAU-NAO', 'Nhat-ky', 'muc-luc.db')
        self.assertEqual(tai_lieu.quet(self.kho, self.db)[2], 3)
        self.cu_q = (tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_CHUNG, tai_lieu.CHUNG, tai_lieu.DRIVE_BAN, tai_lieu.DRIVE_GHIM)
        tai_lieu.PHAN_QUYEN = tai_lieu.DRIVE_CHUNG = tai_lieu.CHUNG = tai_lieu.DRIVE_BAN = tai_lieu.DRIVE_GHIM = None

    def tearDown(self):
        tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_CHUNG, tai_lieu.CHUNG, tai_lieu.DRIVE_BAN, tai_lieu.DRIVE_GHIM = self.cu_q

    def binh(self):
        tai_lieu.PHAN_QUYEN = lambda: {'Binh': ['Hợp đồng']}            # bàn Binh: chỉ mục Hợp đồng và thư mục chung đã duyệt
        tai_lieu.DRIVE_CHUNG = lambda: ['02_BaoCao_DaDuyet']

    def test_trang_thai_theo_ngan(self):
        for duong, tt in ((LAM, 'cho-duyet'), (LUONG, 'dang-lam'), (DUYET, 'da-duyet'),
                          ('Luu-tru/_Drive/01_LamViec_NhanSu/An/3_DaXong/x.docx', 'da-xong'),           # đã xong KHÔNG phải đã duyệt
                          ('Luu-tru/_Drive/01_LamViec_NhanSu/An/x.docx', 'ngoai-ngan'),
                          ('Luu-tru/_Drive/Cong ty/02_BaoCao_DaDuyet/HopDong/x.docx', 'da-duyet'),    # chọn cả thư mục Cong ty trên Drive
                          ('Nhan-vien/An/Bao gia.docx', '')):
            self.assertEqual(tri_thuc.trang_thai(duong), tt, duong)
        self.assertNotEqual(tri_thuc.TEN_TT['da-xong'], tri_thuc.TEN_TT['da-duyet'])

    def test_phien_ban_doc_va_so(self):
        pb = tri_thuc.phien_ban(self.kho, LAM)
        self.assertEqual([(v['duong'], v['hien_tai'], v['thay']) for v in pb], [(CU, False, '2026-11-18'), (LAM, True, '')])     # cũ trước
        self.assertEqual(pb[0]['sha'], tri_thuc.sha256(os.path.join(self.kho, DUYET)))
        shutil.copytree(os.path.join(self.kho, 'Luu-tru', '_Drive-cu', '2026-11-18'), os.path.join(self.kho, 'Luu-tru', '_Drive-cu', '2026-11-19'))
        self.assertEqual(len(tri_thuc.phien_ban(self.kho, LAM)), 2)                    # hai ngày giữ cùng một nội dung: vẫn một phiên bản
        self.assertEqual(tri_thuc.doc_dong(os.path.join(self.kho, LAM)), dt.BAN_2)
        self.assertIn('Tổng giá trị dự kiến: 1.164.000.000 đ', tri_thuc.dong_so(dt.BAN_2))
        self.assertNotIn('Kính gửi: ' + dt.KHACH, tri_thuc.dong_so(dt.BAN_2))
        khac = tri_thuc.khac_nhau(dt.BAN_1, dt.BAN_2)
        self.assertIn(('-', '3. Sắt vụn: 9.500 đ/kg, khối lượng dự kiến 30.000 kg'), khac)
        self.assertIn(('+', '3. Sắt vụn: 9.800 đ/kg, khối lượng dự kiến 30.000 kg'), khac)
        self.assertNotIn(('-', '2. Đồng cáp: 215.000 đ/kg, khối lượng dự kiến 2.000 kg'), khac)                          # dòng không đổi
        self.assertEqual(tri_thuc.cau_tim('Báo giá Minh Long: bản nào đã được duyệt, bản nào chưa?'), 'bao gia minh long')
        self.assertEqual(tri_thuc.cau_tim('Báo giá mới nhất cho Minh Long là bao nhiêu?'), 'bao gia cho minh long')

    def test_bang_chung_moi_cau_hoi(self):
        for _k, cau in dt.CAU:
            muc = tri_thuc.bang_chung(self.kho, self.db, cau)
            self.assertEqual([(m['ma'], m['duong'], m['trang_thai'], m['khop']) for m in muc],
                             [('N1', CU, '', ''), ('N2', LAM, 'cho-duyet', ''), ('N3', DUYET, 'da-duyet', 'N1')], cau)
            self.assertEqual(muc[1]['cua'], 'N1')
            self.assertIn(('+', 'Tổng giá trị dự kiến: 1.164.000.000 đ'), muc[1]['khac'])
            self.assertFalse(any('luong' in tai_lieu.chuan(m['ten']) for m in muc))         # bảng lương không vào bằng chứng về báo giá
        chu = tri_thuc.chu_bang_chung(muc)
        for x in ('[N1]', 'bản cũ', 'bị thay ngày 2026-11-18', 'Trạng thái: Chờ duyệt', 'Trạng thái: Đã duyệt', 'trùng hệt (cùng SHA-256) phiên bản [N1]',
                  'Drive: 01_LamViec_NhanSu/An/2_ChoDuyet', 'Khác với phiên bản liền trước [N1]'):
            self.assertIn(x, chu)

    def test_quyen_cua_nguoi_hoi(self):
        self.binh()
        muc = tri_thuc.bang_chung(self.kho, self.db, 'Báo giá Minh Long đã duyệt là bao nhiêu?', nguoi='Binh')
        self.assertEqual([(m['duong'], m['trang_thai'], m['khop']) for m in muc], [(DUYET, 'da-duyet', '')])    # không thấy bản nháp của An, không nối sang nó
        self.assertEqual(tri_thuc.bang_chung(self.kho, self.db, 'bảng lương tháng 11', nguoi='Binh'), [])
        tai_lieu.PHAN_QUYEN = lambda: {'An': [], 'Binh': ['Hợp đồng']}
        self.assertEqual([m['ma'] for m in tri_thuc.bang_chung(self.kho, self.db, 'Báo giá Minh Long', nguoi='An')], ['N1', 'N2', 'N3'])   # file của chính An
        self.assertIn('Bang luong', ' '.join(m['ten'] for m in tri_thuc.bang_chung(self.kho, self.db, 'bảng lương tháng 11')))           # người điều hành

    def test_kiem_cau_tra_loi(self):
        muc = tri_thuc.bang_chung(self.kho, self.db, 'Báo giá Minh Long')
        k = tri_thuc.kiem('Bản mới nhất: tổng 1.164.000.000 đ, chờ duyệt [N2]; bản đã duyệt 1.131.000.000 đ [N3], cùng SHA-256 với [N1].', muc)
        self.assertEqual((k['hop_le'], k['dan'], k['ma_la'], k['so_khong_co']), (True, ['N1', 'N2', 'N3'], [], []))
        self.assertEqual(tri_thuc.kiem('Tổng 1.164.000.000 đ [N7]', muc)['ma_la'], ['N7'])                         # mã dẫn không có
        self.assertEqual(tri_thuc.kiem('Cộng lại: 416.000.000 + 430.000.000 [N1]', muc)['so_khong_co'], ['416000000', '430000000'])   # tự tính ra
        self.assertFalse(tri_thuc.kiem('Tổng 1.164.000.000 đ', muc)['hop_le'])                                   # không dẫn nguồn
        self.assertTrue(tri_thuc.kiem('Sửa lúc 18/11/2026 10:05 [N2]', muc)['hop_le'])                           # ngày giờ có trong bằng chứng

    def test_hoi_dua_dung_loi_cho_dau_nao(self):
        loi = []

        def nghi(x):
            loi.append(x)
            return 'Báo giá mới nhất 1.164.000.000 đ, Chờ duyệt [N2].', ''
        r = tri_thuc.hoi(self.kho, self.db, 'Báo giá mới nhất cho Minh Long là bao nhiêu?', nghi)
        self.assertTrue(r['kiem']['hop_le'], r)
        self.assertEqual([b['ma'] for b in r['bang_chung']], ['N1', 'N2', 'N3'])
        self.assertEqual(r['bang_chung'][1]['luc'], '18/11/2026 10:05')
        for x in ('Chỉ dùng BẰNG CHỨNG', 'không tự tính ra con số mới', 'KHÔNG phải đã duyệt', 'Không tự kết luận bản nào đang có hiệu lực',
                  '1.131.000.000', '1.164.000.000', 'Câu hỏi: Báo giá mới nhất cho Minh Long là bao nhiêu?'):
            self.assertIn(x, loi[0])
        self.assertNotIn('thực lĩnh', loi[0])                                                                  # bảng lương không tới đầu não
        self.binh()
        loi.clear()
        tri_thuc.hoi(self.kho, self.db, 'Báo giá Minh Long đã duyệt là bao nhiêu?', nghi, nguoi='Binh')
        self.assertNotIn('55.000', loi[0])                                                                    # bản nháp của An không tới đầu não của Binh
        self.assertIn('52.000', loi[0])
        loi.clear()
        r = tri_thuc.hoi(self.kho, self.db, 'bảng lương tháng 11', nghi, nguoi='Binh')
        self.assertEqual((loi, r['bang_chung']), ([], []))                                                    # không có gì được đọc: không gọi đầu não

    @unittest.skipUnless(dt.tim_rclone(), 'máy này không có rclone')
    def test_dien_tap_chay_tron(self):
        """Nhân sự làm trên Drive mẫu → phòng Tài Liệu Drive kéo về hai lượt bằng rclone thật → sổ mục lục → bằng chứng; không gọi đầu não."""
        r = os.path.join(tempfile.mkdtemp(dir=TMP), 'dt')
        p = subprocess.run([sys.executable, os.path.join(GOC, 'cong-cu', 'dien-tap-tri-thuc.py'), '--thu-muc', r, '--khong-ai'], stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONIOENCODING='utf-8'), timeout=600)
        ra = p.stdout.decode('utf-8', 'replace')
        self.assertEqual(p.returncode, 0, ra)
        self.assertNotIn('KHÔNG ĐẠT', ra)
        with open(os.path.join(r, 'ket-qua.json'), encoding='utf-8') as f:
            self.assertTrue(all(x['dat'] for x in json.load(f)['buoc']))
