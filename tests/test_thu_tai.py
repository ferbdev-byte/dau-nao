# -*- coding: utf-8 -*-
"""Công cụ thử tải (cong-cu/thu-tai.py) không mục: chạy nó với kho giả 200 tệp, xem nó đo đủ các khâu, dọn kho giả, và không chịu chạy ngoài thư mục tạm.
Chạy riêng: python van-phong/test_server.py test_thu_tai"""
import subprocess

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)

CONG_CU = os.path.join(GOC, 'cong-cu', 'thu-tai.py')
KHAU = ('7a kéo Drive lần đầu', '2a quét kho lần đầu (walk)', '3a sổ mục lục đọc hết', '3c chỉ mục tri thức hết hàng', '4 xử lý một phiếu xin (xu_ly)',
        '5 dựng /api/state', '2c quét kho lần sau (walk)', '7b kéo Drive lần sau (1% đổi)', '3d sổ mục lục lượt sau 1% đổi', '3f sổ mục lục vòng thật hết hàng')


def _chay(*tham):
    return subprocess.run([sys.executable, CONG_CU] + list(tham), capture_output=True, timeout=120, env=dict(os.environ, PYTHONIOENCODING='utf-8'))


class ThuTai(unittest.TestCase):
    def test_do_du_khau_va_don_kho_gia(self):
        tam = tempfile.mkdtemp(prefix='thu-tai-bai-')
        goc, ra = os.path.join(tam, 'kho'), os.path.join(tam, 'kq.json')
        try:
            p = _chay('--so-tep', '200', '--ban', '5', '--khong-markitdown', '--goc', goc, '--ra', ra)
            self.assertEqual(p.returncode, 0, p.stderr.decode('utf-8', 'replace')[-2000:])
            with open(ra, encoding='utf-8') as f:
                kq = json.load(f)
            for k in KHAU:
                self.assertGreaterEqual(kq['do'][k]['giay'], 0)
            self.assertEqual((kq['kho'], kq['drive']), (160, 40))
            self.assertEqual(kq['so_muc_luc']['tong'], 200)            # mọi tệp giả (kể cả Drive kéo về) vào sổ
            self.assertEqual(kq['so_muc_luc']['cho_doc_cuoi'], 0)      # vòng thật đọc hết hàng
            self.assertEqual(kq['so_phien_ban']['tep'], 40)
            self.assertEqual((kq['quet']['thay_moi'], kq['quet']['thay_doi']), (kq['quet']['them'], kq['quet']['sua']))   # quét thấy đúng 1% mới, 1% sửa
            self.assertEqual(kq['chi_muc']['con'], 0)
            self.assertGreater(kq['gui_len']['phieu'], 0)
            self.assertEqual(kq['gui_len']['da_ky'], kq['gui_len']['phieu'])   # mọi phiếu Gửi lên có biên nhận "nhan"
            self.assertGreater(kq['tim']['hợp đồng Minh Long']['ket_qua'], 0)
            self.assertGreater(kq['state_kb'], 0)
            self.assertGreater(kq['dat_ten']['can_claude'] + kq['dat_ten']['xep_khong_can'], 0)
            self.assertGreater(kq['ram_dinh_mb'], 0)
            self.assertFalse(os.path.exists(goc))                      # kho giả đã dọn
        finally:
            shutil.rmtree(tam, ignore_errors=True)

    def test_tu_choi_ngoai_thu_muc_tam_va_thu_muc_la(self):
        ngoai = os.path.join(GOC, 'khong-duoc-tao-thu-tai')
        p = _chay('--so-tep', '10', '--goc', ngoai)
        self.assertNotEqual(p.returncode, 0)
        self.assertFalse(os.path.exists(ngoai))
        la = tempfile.mkdtemp(prefix='thu-tai-la-')                    # thư mục có sẵn không do công cụ tạo: không xoá
        try:
            with open(os.path.join(la, 'cua-nguoi-khac.txt'), 'w') as f:
                f.write('x')
            p = _chay('--so-tep', '10', '--goc', la)
            self.assertNotEqual(p.returncode, 0)
            self.assertTrue(os.path.isfile(os.path.join(la, 'cua-nguoi-khac.txt')))
        finally:
            shutil.rmtree(la, ignore_errors=True)
