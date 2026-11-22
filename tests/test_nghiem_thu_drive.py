# -*- coding: utf-8 -*-
"""Công cụ nghiệm thu thí điểm Drive (cong-cu/nghiem-thu-drive.py) trên Drive mô phỏng của chính công cụ: báo riêng nhóm A (lịch sử phiên bản của
cùng một File ID) và nhóm B (quan hệ giữa bản gốc và bản sao đã duyệt, hai File ID, chỉ nối theo nội dung trùng hệt); giai đoạn chỉ thư mục bàn
thì B là CHƯA TỚI; 02 chưa được phép mà đã chọn hay đã kéo thì báo ngoài phạm vi; không báo ĐẠT sai khi 02 có một báo giá đã duyệt khác cùng số
tiền, hay khi bản sao bị sửa. Không gọi Claude, không gọi mạng, không gọi Google.
Chạy riêng: python van-phong/test_server.py test_nghiem_thu_drive"""
import contextlib
import importlib.util
import io
import json
import tempfile

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu import tri_thuc  # noqa: E402

_sp = importlib.util.spec_from_file_location('nghiem_thu_drive', os.path.join(GOC, 'cong-cu', 'nghiem-thu-drive.py'))
nt = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(nt)

A, B = ('A1', 'A2', 'A3', 'A4'), ('B1', 'B2', 'B3')


class NghiemThuHaiNhom(unittest.TestCase):

    def setUp(self):
        self.cu_q = (tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_CHUNG, tai_lieu.CHUNG, tai_lieu.DRIVE_BAN, tai_lieu.DRIVE_GHIM)
        tai_lieu.PHAN_QUYEN = tai_lieu.DRIVE_CHUNG = tai_lieu.CHUNG = tai_lieu.DRIVE_BAN = tai_lieu.DRIVE_GHIM = None

    def tearDown(self):
        tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_CHUNG, tai_lieu.CHUNG, tai_lieu.DRIVE_BAN, tai_lieu.DRIVE_GHIM = self.cu_q

    def dung(self, co_02, **k):
        return nt.mo_phong(tempfile.mkdtemp(dir=TMP), co_02=co_02, **k)

    def kiem(self, kho, co_02):
        with contextlib.redirect_stdout(io.StringIO()):
            kq = nt.kiem(kho, chi_ban=['Cuong'], co_02=co_02)
        return {t.split(':')[0]: tt for t, tt in kq}

    def test_giai_doan_1_chi_thu_muc_cuong(self):
        kq = self.kiem(self.dung(False), False)
        self.assertEqual({k: kq[k] for k in ('P1', 'P2', 'P3') + A}, dict.fromkeys(('P1', 'P2', 'P3') + A, 'dat'))
        self.assertEqual([kq[k] for k in B], ['chua'] * 3)               # chưa bổ sung 02: nhóm B không bao giờ ĐẠT

    def test_giai_doan_2_du_hai_nhom(self):
        kq = self.kiem(self.dung(True), True)
        self.assertEqual(len(kq), 10)
        self.assertEqual(set(kq.values()), {'dat'}, kq)

    def test_02_chua_duoc_phep_ma_da_chon_va_da_keo(self):
        kq = self.kiem(self.dung(True), False)
        self.assertEqual((kq['P2'], kq['P3']), ('khong', 'khong'))
        self.assertEqual([kq[k] for k in A], ['dat'] * 4)
        self.assertEqual([kq[k] for k in B], ['chua'] * 3)

    def test_lua_chon_cu_ngoai_pham_vi(self):
        kho = self.dung(False)
        p = os.path.join(kho, 'Luu-tru', '_Drive', '_so.json')
        with open(p, encoding='utf-8') as f:
            so = json.load(f)
        so['nguon'].append({'ten': 'Công ty', 'duong': 'Công ty/01_LamViec_NhanSu', 'noi': 'toi', 'dich': '01_LamViec_NhanSu'})
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(so, f)
        self.assertEqual(self.kiem(kho, False)['P2'], 'khong')

    def test_bao_gia_da_duyet_khac_cung_so_tien_khong_lam_dat_sai(self):
        kho = self.dung(True, ban_sao=None, khac=True)
        muc = tri_thuc.bang_chung(kho, os.path.join(kho, '_DAU-NAO', 'Nhat-ky', 'muc-luc.db'), 'Báo giá nghiệm thu mới nhất và bản đã duyệt')
        bay = [m for m in muc if m['trang_thai'] == 'da-duyet' and any('100.000.000' in d for d in m['dong'])]
        self.assertTrue(bay)                                              # bẫy có thật: kiểm "mọi bản đã duyệt có 100.000.000" sẽ báo đạt
        kq = self.kiem(kho, True)
        self.assertEqual([kq[k] for k in B], ['chua'] * 3)               # không có bản sao của file gốc: chưa tới, không đạt

    def test_ban_sao_bi_sua_khong_noi_duoc(self):
        kq = self.kiem(self.dung(True, ban_sao='sua'), True)
        self.assertEqual([kq[k] for k in B], ['khong', 'chua', 'chua'])

    def test_ban_sao_dung_va_bao_gia_khac_cung_luc(self):
        kq = self.kiem(self.dung(True, khac=True), True)
        self.assertEqual(set(kq.values()), {'dat'}, kq)
