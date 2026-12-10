# -*- coding: utf-8 -*-
"""B68 phần 3: Google Drive chế độ Gương trên máy sếp (chẩn đoán thật 10/12 13:06: gốc gương C:\\Users\\Administrator có My Drive mà không có
thư mục bàn; ổ ảo H:\\ (nguồn cau-hinh) không có My Drive). Ở chế độ Gương, Drive chỉ chép My Drive về máy; thư mục công ty chia sẻ hiện ở ổ ảo
(X:\\.shortcut-targets-by-id\\<mã>\\<tên>) và lối tắt của nó trong My Drive gương là tệp .lnk. Luật chủ 10/12: tự động hoàn toàn, người dùng
không phải làm bước kỹ thuật nào. Máy giả dựng đúng hình đó."""
import io

from khung import *  # noqa: F401,F403
import giao_dien
import lo_drive
import test_lo_drive as tld
from test_b68_may_sep_drive import MayB68, thu_muc

MA = tld.MA
NGAN = ('1_DangLam', '2_ChoDuyet', '3_DaXong')


class DichLnk(unittest.TestCase):
    def test_chi_nhan_dich_trong_vung_loi_tat_cua_drive_dung_ma(self):
        goc = tempfile.mkdtemp(dir=TMP)
        dung = os.path.dirname(thu_muc(goc, 'H', '.shortcut-targets-by-id', MA, 'Cuong', '1_DangLam'))
        self.assertEqual(lo_drive.dich_lnk_ban(dung, MA, 'Cuong'), ('hop-le', os.path.normpath(dung)))
        self.assertEqual(lo_drive.dich_lnk_ban(dung, MA, 'An'), ('sai', ''))                        # tên bàn khác
        self.assertEqual(lo_drive.dich_lnk_ban(dung, 'ma-khac-0123456789', 'Cuong'), ('sai', ''))  # mã khác
        ngoai = os.path.dirname(thu_muc(goc, 'Desktop', 'Cuong', '1_DangLam'))
        self.assertEqual(lo_drive.dich_lnk_ban(ngoai, MA, 'Cuong'), ('sai', ''))                    # thư mục ngoài Drive: không nhận
        chua = os.path.join(goc, 'H2', '.shortcut-targets-by-id', MA, 'Cuong')
        self.assertEqual(lo_drive.dich_lnk_ban(chua, MA, 'Cuong'), ('chua-mo', os.path.normpath(chua)))
        self.assertEqual(lo_drive.dich_lnk_ban('', MA, 'Cuong'), ('sai', ''))


class Guong(tld._NenLoDrive):
    def setUp(self):
        super().setUp()
        self.may = MayB68(self.dt)
        self.may.dong_ho = self.dong
        self.ld = self.tao()
        self.ld.tai_khoan_drive = lambda: (True, '')
        self.may.cai, self.may.chay = 'C:/x/GoogleDriveFS.exe', True
        self.guong = os.path.dirname(thu_muc(self.goc, 'Administrator', 'My Drive'))     # gốc gương: My Drive không có thư mục bàn
        thu_muc(self.guong, 'My Drive', 'Hoa don cu')
        self.h = thu_muc(self.goc, 'H')                                                   # ổ ảo của Drive: không có My Drive
        self.may.goc = [self.h, self.guong]

    def o_ao(self, ngan=NGAN):
        d = os.path.join(self.h, '.shortcut-targets-by-id', MA, 'Cuong')
        for n in ngan:
            thu_muc(d, n)
        return d

    def chan_doan(self):
        with open(os.path.join(self.nha, '_hop-thu', lo_drive.TEP_CHAN_DOAN), encoding='utf-8') as f:
            return json.load(f)

    def test_o_ao_chi_co_loi_tat_nhan_thu_muc_ban_va_bo_file_duoc(self):
        ban = self.o_ao()
        viet(os.path.join(self.guong, 'My Drive', 'Cuong.lnk'), ban)        # lối tắt trong My Drive gương là tệp .lnk
        self.ld.co_the_bat_dau(tld.TK)
        t = self.ld.trang_thai(tld.TK)
        self.assertEqual((t['buoc'], t['noi_lam'], t['ly_do']), ('san-sang', os.path.join(ban, '1_DangLam'), ''))
        lam = self.ld.thu_muc_lam(tld.TK)
        self.assertEqual(giao_dien.luu_gui(lam, 'Phiếu cân.pdf', io.BytesIO(b'x').read, 1, con=''), 'Phiếu cân.pdf')
        self.assertTrue(os.path.isfile(os.path.join(ban, '1_DangLam', 'Phiếu cân.pdf')))
        cd = self.chan_doan()
        self.assertEqual((cd['thay_ban'], cd['thu_muc_ban']), (True, ban))
        self.assertIn('co-ban', [x['kq'] for x in cd['goc_thu'] if x['goc'] == self.h])

    def test_o_ao_co_thu_muc_ma_guong_khong_co_lnk(self):
        """Bản Drive không đặt .lnk trong My Drive gương: thư mục ở ổ ảo vẫn được nhận."""
        ban = self.o_ao()
        self.ld.co_the_bat_dau(tld.TK)
        t = self.ld.trang_thai(tld.TK)
        self.assertEqual((t['buoc'], t['noi_lam']), ('san-sang', os.path.join(ban, '1_DangLam')))

    def test_chi_thay_qua_lnk_khi_o_ao_khong_duoc_liet_ke(self):
        ban = os.path.join(self.goc, 'Z', '.shortcut-targets-by-id', MA, 'Cuong')
        for n in NGAN:
            thu_muc(ban, n)
        viet(os.path.join(self.guong, 'My Drive', 'Thư mục bàn.lnk'), ban)     # tên tệp khác tên bàn: nhận theo mã ở đích
        viet(os.path.join(self.guong, 'My Drive', 'Khac.lnk'), os.path.join(self.goc, 'Desktop'))
        self.ld.co_the_bat_dau(tld.TK)
        self.assertEqual(self.ld.thu_muc_lam(tld.TK), os.path.join(ban, '1_DangLam'))
        self.assertIn({'tep': 'Thư mục bàn.lnk', 'kq': 'hop-le'}, self.chan_doan()['loi_tat_guong'])

    def test_lnk_tro_ra_ngoai_drive_khong_nhan(self):
        ngoai = os.path.join(self.goc, 'Desktop', 'Cuong')
        for n in NGAN:
            thu_muc(ngoai, n)
        viet(os.path.join(self.guong, 'My Drive', 'Cuong.lnk'), ngoai)
        self.ld.kiem()
        self.assertIsNone(self.ld.thu_muc_lam(tld.TK))
        self.assertIn({'tep': 'Cuong.lnk', 'kq': 'sai'}, self.chan_doan()['loi_tat_guong'])

    def test_chua_co_thu_muc_noi_dung_nguyen_nhan_tu_bao_dieu_hanh(self):
        self.ld.kiem()
        self.assertEqual(self.ld.ly_do('Cuong'), (lo_drive.CAU['ld-guong'], lo_drive.NUT_BAN, lo_drive.NUT_CHON))
        self.assertIn('đang ở chế độ Gương nên chưa thấy thư mục công ty', lo_drive.CAU['ld-guong'])
        self.assertIn('Còn đúng 1 bước', lo_drive.CAU['ld-guong'])     # B69: một lần bấm thay cho không cần làm gì
        t = self.ld.trang_thai(tld.TK)
        self.assertEqual(t['ly_do'], lo_drive.CAU['ld-guong'])
        self.assertEqual((self.chan_doan()['che_do'], self.chan_doan()['cau']), ('guong', lo_drive.CAU['ld-guong']))
        # tự báo người điều hành (can-giup.json, Cần để ý trên trang điều hành), một lần mỗi ngày, không chờ ai bấm
        cu = dict(giao_dien.S)
        self.addCleanup(lambda: (giao_dien.S.clear(), giao_dien.S.update(cu)))
        giao_dien.S.update(thu_muc=self.nha, lo_drive=self.ld, lo_claude=None)
        self.assertTrue(giao_dien.tu_goi_guong(self.ld, tld.TK, now=1000))
        p = os.path.join(self.nha, '_hop-thu', giao_dien.TEP_CAN_GIUP)
        with open(p, encoding='utf-8') as f:
            j = json.load(f)
        self.assertIn('chế độ Gương', j['cau'])
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(dict(j, luc=1000), f)
        self.assertFalse(giao_dien.tu_goi_guong(self.ld, tld.TK, now=2000))
        self.assertTrue(giao_dien.tu_goi_guong(self.ld, tld.TK, now=1000 + giao_dien.GOI_GUONG + 1))
        self.assertFalse(giao_dien.tu_goi_guong(self.ld, None, now=10 ** 10))          # không phiên: không báo
        self.assertFalse(giao_dien.tu_goi_guong(self.ld, {'quyen': ['ke-toan']}, now=10 ** 10))
        self.o_ao()                                                                    # thư mục hiện: thôi báo
        self.ld.kiem()
        self.assertFalse(giao_dien.tu_goi_guong(self.ld, tld.TK, now=10 ** 10))
