# -*- coding: utf-8 -*-
"""B152: bộ kiểm không ghi vào tram\\tram.log thật cạnh mã (lỗi 16 của B91); Bàn Việc tắt ngang giữa lúc chép file lên Drive
thì lần sau thấy thư mục bàn sẽ dọn tệp tạm .tram của chính nó, không đụng tệp khác (lỗi 17, TASKS B49-2 điểm 2)."""
from khung import *  # noqa: F401,F403
from test_lo_drive import _NenLoDrive, viet

import ghi_an_toan as gat
import khoi_dong


class B152TramLog(unittest.TestCase):

    def test_luong_sot_sau_bai_ghi_vao_cho_tam(self):
        self.assertEqual(os.environ.get('TRAM_LOG_KIEM'), TMP)                  # khung.py đặt cho mọi bài
        that = os.path.join(khoi_dong._GOC_MA, 'tram.log')
        truoc = os.path.getsize(that) if os.path.exists(that) else None
        cu = khoi_dong.GOC
        khoi_dong.GOC = khoi_dong._GOC_MA                                       # như luồng nền còn chạy sau khi bài trả GOC về
        try:
            khoi_dong.ghi_tram_log('b152-dong-thu')
        finally:
            khoi_dong.GOC = cu
        self.assertEqual(os.path.getsize(that) if os.path.exists(that) else None, truoc)
        with open(os.path.join(TMP, 'tram.log'), encoding='utf-8') as f:
            self.assertIn('b152-dong-thu', f.read())

    def test_goc_cua_bai_van_nhan_log(self):
        d = tempfile.mkdtemp(dir=TMP)
        cu = khoi_dong.GOC
        khoi_dong.GOC = d                                                      # bài đổi GOC sang chỗ riêng: log vào đó như cũ
        try:
            khoi_dong.ghi_tram_log('b152-goc-rieng')
        finally:
            khoi_dong.GOC = cu
        with open(os.path.join(d, 'tram.log'), encoding='utf-8') as f:
            self.assertIn('b152-goc-rieng', f.read())


class B152DonTamDrive(_NenLoDrive):

    def test_lan_dau_thay_ban_don_tam_cu_chi_tep_cua_ban_viec(self):
        self.may.cai, self.may.chay, self.may.goc = 'x', True, [self.o]
        lam = self.ban_theo_ten()
        ban = os.path.dirname(lam)
        cho, xong = os.path.join(ban, '2_ChoDuyet'), os.path.join(ban, '3_DaXong')
        cu = time.time() - 600
        ten = {'sot': os.path.join(lam, 'Hop dong.docx.123.0.tram'), 'sot_cho': os.path.join(cho, 'Bao gia.xlsx.77.tram'),
               'moi': os.path.join(lam, 'Dang chep.pdf.123.1.tram'), 'nguoi': os.path.join(lam, 'Hop dong.docx'),
               'giong': os.path.join(lam, 'ghi-chu.tram'), 'xong': os.path.join(xong, 'Cu.pdf.5.0.tram')}
        for k, p in ten.items():
            viet(p, 'x')
            if k != 'moi':
                os.utime(p, (cu, cu))
        self.ld.kiem()
        self.assertEqual(self.tt()['buoc'], 'san-sang')
        con = {k for k, p in ten.items() if os.path.exists(p)}
        self.assertEqual(con, {'moi', 'nguoi', 'giong', 'xong'})               # chỉ tệp tạm cũ của Bàn Việc ở ngăn Làm và Chờ duyệt
        viet(ten['sot'], 'x')
        os.utime(ten['sot'], (cu, cu))
        self.ld.kiem()
        self.assertTrue(os.path.exists(ten['sot']))                            # mỗi lần chạy chỉ dọn một lần, lúc đầu
        self.assertIsNotNone(gat.MAU_TAM.match(os.path.basename(ten['sot'])))
