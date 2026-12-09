# -*- coding: utf-8 -*-
"""B63 phần A: bàn sếp không bỏ được file. Chẩn đoán thật: Drive đã cài, đang chạy, đúng tài khoản, mà o_drive rỗng (không gốc nào có
My Drive). Các bài: dò gốc Drive bền hơn (tên Drive của tôi khác dạng Unicode, ổ chữ cái bất kỳ từ cấu hình thật, thư mục gương từ
root_preference_sqlite.db), chẩn đoán ghi các gốc đã thử, ô Bỏ file báo trước khi chọn file và giữ file chờ, bàn phụ của cùng một người
(cung_nguoi) dùng chung thư mục Drive của bàn chính."""
import inspect
import sqlite3
import unicodedata
from unittest import mock

from khung import *  # noqa: F401,F403
import lo_drive  # noqa: E402

NFD = unicodedata.normalize('NFD', 'Drive của tôi')


def thu_muc(*p):
    d = os.path.join(*p)
    os.makedirs(d, exist_ok=True)
    return d


class DoGocDrive(unittest.TestCase):
    def setUp(self):
        self.goc = tempfile.mkdtemp(prefix='b63-')
        self.addCleanup(shutil.rmtree, self.goc, True)

    def test_drive_cua_toi_dang_to_hop(self):
        """Tên "Drive của tôi" trên đĩa ở dạng NFD vẫn là gốc Drive; thư mục bàn trong đó được nhận theo tên."""
        for n in lo_drive.NGAN:
            thu_muc(self.goc, NFD, 'NhanvienA', n)
        if os.path.isdir(os.path.join(self.goc, 'Drive của tôi')):
            self.skipTest('hệ tệp tự chuẩn hoá Unicode')
        self.assertEqual(lo_drive._ten_md(self.goc), [NFD])
        la, ban, thieu = lo_drive._tim_goc_drive(self.goc, 'MaThuMuc000001', 'NhanvienA')
        self.assertTrue(la)
        self.assertEqual(ban['duong'], os.path.join(self.goc, NFD, 'NhanvienA'))
        self.assertEqual(lo_drive.che_do([self.goc]), 'guong')

    def test_ten_ban_khac_hoa_thuong(self):
        for n in lo_drive.NGAN:
            thu_muc(self.goc, 'My Drive', 'nhanviena', n)
        la, ban, _ = lo_drive._tim_goc_drive(self.goc, 'MaThuMuc000001', 'NhanvienA')
        self.assertTrue(la and ban)
        self.assertEqual(os.path.basename(ban['duong']).lower(), 'nhanviena')

    def test_duong_goc(self):
        for v, ra in (('G', 'G:\\'), ('h:', 'H:\\'), ('Z:\\', 'Z:\\'), ('', ''), ('abc', '')):
            self.assertEqual(lo_drive._duong_goc(v), ra, v)
        if os.name == 'nt':
            self.assertEqual(lo_drive._duong_goc('\\\\?\\C:\\Users\\a\\My Drive'), 'C:\\Users\\a\\My Drive')
        self.assertTrue(lo_drive.la_nhan_drive('Google Drive'))
        self.assertTrue(lo_drive.la_nhan_drive('GOOGLE DRIVE (G:)'))
        self.assertFalse(lo_drive.la_nhan_drive('Data'))
        self.assertEqual(lo_drive.che_do(['G:\\'] if os.name == 'nt' else ['/']), 'o-ao')
        self.assertEqual(lo_drive.che_do([]), '')

    def test_cau_hinh_that(self):
        """PerAccountPreferences (JSON, mount_point_path chữ cái ổ) và bảng roots của root_preference_sqlite.db (định dạng DriveFS Sleuth)."""
        tc = json.dumps({'per_account_preferences': [{'key': '107923954769979851417', 'value': {'mount_point_path': 'H'}}]})
        self.assertEqual(lo_drive.goc_cau_hinh(tc, os.path.join(self.goc, 'khong-co.db')), ['H:\\'])
        self.assertEqual(lo_drive.goc_cau_hinh('không phải JSON', ''), [])
        if os.name != 'nt':
            return              # đường gương dạng Windows (C:\...) chỉ có nghĩa trên Windows
        db = os.path.join(self.goc, 'root_preference_sqlite.db')
        c = sqlite3.connect(db)
        c.execute('CREATE TABLE roots (account_token TEXT, root_id INT, media_id INT, title TEXT, root_path TEXT, sync_type INT, '
                  'destination INT, last_seen_absolute_path TEXT)')
        guong = os.path.join(self.goc, 'Nguoi', 'My Drive')
        c.execute('INSERT INTO roots VALUES (?,?,?,?,?,?,?,?)', ('1', 1, 1, 'My Drive', guong, 1, 1, guong))
        c.commit()
        c.close()
        ra = lo_drive.goc_cau_hinh('', db)
        self.assertIn(guong, ra)
        self.assertIn(os.path.dirname(guong), ra)       # gốc gương chính là thư mục My Drive: thư mục cha là gốc ứng viên

    def test_chan_doan_ke_goc_da_thu(self):
        """Chẩn đoán ghi chế độ và từng gốc đã thử, nguồn của gốc, lý do loại."""
        khong = thu_muc(self.goc, 'khong')
        co = os.path.dirname(thu_muc(self.goc, 'co', 'My Drive'))

        class May:
            nguon_goc = {khong: 'o', co: 'nguoi-dung'}

            def ban_cai(self):
                return 'GoogleDriveFS.exe'

            def dang_chay(self, ten):
                return True

            def goc_o(self):
                return [khong, co]
        ld = lo_drive.LoDrive.__new__(lo_drive.LoDrive)
        ld.may, ld.han_goc = May(), 2
        ghi = {}
        nb = ld._nhan_biet({'ma': 'MaThuMuc000001', 'ten': 'NhanvienA'})
        self.assertTrue(nb['goc'])
        ld._ghi_chan_doan = lambda nb, cd, goc_drive, thu=(): ghi.update(goc=goc_drive, thu=thu)
        ld.may.email_drive = lambda: {}
        ld.tt, ld.email, ld._luu, ld.thu_muc = lo_drive._trong(), {}, (lambda: None), self.goc
        ld._gmail_dk = lambda: ''
        ld._nhan_biet({'ma': 'MaThuMuc000001', 'ten': 'NhanvienA'})
        self.assertEqual([x['kq'] for x in ghi['thu']], ['khong-co-my-drive', 'co-drive'])
        self.assertEqual([x['nguon'] for x in ghi['thu']], ['o', 'nguoi-dung'])
        self.assertEqual(lo_drive.che_do(ghi['goc']), 'guong')
        src = inspect.getsource(lo_drive.LoDrive._ghi_chan_doan)
        self.assertIn("'goc_thu'", src)
        self.assertIn("'che_do'", src)


class BoFileBaoTruoc(unittest.TestCase):
    def test_san(self):
        d = tempfile.mkdtemp(prefix='b63-lam-')
        self.addCleanup(shutil.rmtree, d, True)
        self.assertEqual(giao_dien.bo_file_san(d, None), {'san': True})

    def test_chua_gan(self):
        r = giao_dien.bo_file_san(None, None)
        self.assertFalse(r['san'])
        self.assertIn('người điều hành', r['cau'])

    def test_theo_buoc_drive(self):
        ld = {'dong': [{'tt': 'xong', 'cau': 'ok'}, {'tt': 'loi', 'cau': 'Chưa thấy thư mục bàn NhanvienA trên ổ Google Drive.'}],
              'nut': {'lenh': 'mo-trang-ban', 'nhan': 'Mở trang thư mục bàn'}, 'nut_phu': None, 'thu_lai': True}
        r = giao_dien.bo_file_san(None, ld)
        self.assertFalse(r['san'])
        self.assertIn('Chưa thấy thư mục bàn NhanvienA', r['cau'])
        self.assertEqual(r['nut']['lenh'], 'mo-trang-ban')
        self.assertTrue(r['thu_lai'])

    def test_cong_tra_cho_va_trang_giu_file(self):
        """Cổng /api/up-drive chưa có thư mục thì trả cờ cho để trang giữ file lại; trang có hàng chờ và tự bỏ tiếp khi sửa xong."""
        self.assertIn("'cho': True", inspect.getsource(giao_dien.H._up_drive))
        with open(os.path.join(HERE, 'src', 'ban-viec', 'man', 'chinh.js'), encoding='utf-8') as f:
            js = f.read()
        self.assertIn('C.cho.push(ds[i])', js)
        self.assertIn('t.bo_file.san){const ds=C.cho.splice(0)', js)
        self.assertIn('id="c-bo-chua"', js)


class CungNguoi(unittest.TestCase):
    def test_loc(self):
        self.assertEqual(mien.cung_nguoi({'Admin': 'NhanvienA'}), {'Admin': 'NhanvienA'})
        self.assertEqual(mien.cung_nguoi(None), {})
        self.assertEqual(mien.cung_nguoi(['Admin']), {})
        self.assertEqual(mien.cung_nguoi({'Admin': 'Admin', 'x/y': 'NhanvienA', 'A1': 5, ' B1 ': ' NhanvienA '}), {'B1': 'NhanvienA'})
        self.assertEqual(mien.cung_nguoi({'A1': 'B1', 'B1': 'C1'}), {'B1': 'C1'})          # không nối chuỗi

    def test_ban_phu_dung_thu_muc_ban_chinh(self):
        """tt_ghi: ban-nay.json của bàn phụ mang thư mục Drive, danh sách file, Gmail của bàn chính; duyet.json theo bàn chính."""
        kho = tempfile.mkdtemp(prefix='b63-kho-')
        self.addCleanup(shutil.rmtree, kho, True)
        for b in ('Admin', 'NhanvienA'):
            thu_muc(kho, 'Nhan-vien', b, hop_thu.TEN)
        dv = []
        ngan = {'NhanvienA': {'tep': [{'ten': 'a.pdf'}], 'nhac': []}}
        with mock.patch.object(mc.ban, 'KHO', kho), \
                mock.patch.object(mc.ban, 'TT_FILE', os.path.join(kho, 'khong', 'tt.json')), \
                mock.patch.object(mc.web, 'snapshot', lambda *a: {'staff': [{'name': 'Admin'}, {'name': 'NhanvienA'}]}), \
                mock.patch.object(mc.ban, 'tt_cong_khai', lambda snap, now: {}), \
                mock.patch.object(mc.ban, 'tt_rieng', lambda u, now: {}), \
                mock.patch.object(mc.ban, 'ngan_xem', lambda now: (ngan, [])), \
                mock.patch.object(mc.ban, 'giao_dien_moi', lambda: set()), \
                mock.patch.object(mc.ban, 'thu_muc_drive', lambda: {'NhanvienA': {'ma': 'MaNhanvienA0001', 'ten': 'NhanvienA'}}), \
                mock.patch.object(mc.ban, 'tdk_chan', lambda: set()), \
                mock.patch.object(mc.ban, 'tdk_giao_dien', lambda: set()), \
                mock.patch.object(mc.ban, 'tdk_thu_muc', lambda: {}), \
                mock.patch.object(mc.ban, 'gmail_ban', lambda n: {'tt': 'co', 'ho_ten': 'Mau', 'gmail': 'mau-%s@example.com' % n.lower()}), \
                mock.patch.object(mc.ban, 'cung_nguoi', lambda: {'Admin': 'NhanvienA'}), \
                mock.patch.object(mc.ban, 'dat_tim', lambda d, s: d), \
                mock.patch.object(mc.duyet, 'dv_kq', lambda d, so: d), \
                mock.patch.object(mc.duyet, 'dv_ghi_rieng', lambda *a: dv.append(a)), \
                mock.patch.object(mc.claude_cap, 'cc_co', lambda n: False):
            mc.ban.TT_RIENG.clear()
            mc.ban.tt_ghi()
            mc.ban.TT_RIENG.clear()
        with open(os.path.join(kho, 'Nhan-vien', 'Admin', hop_thu.TEN, 'ban-nay.json'), encoding='utf-8') as f:
            r = json.load(f)
        self.assertEqual(r['cung_nguoi'], 'NhanvienA')
        self.assertEqual(r['thu_muc_drive'], {'ma': 'MaNhanvienA0001', 'ten': 'NhanvienA'})
        self.assertEqual(r['drive']['tep'], [{'ten': 'a.pdf'}])
        self.assertEqual(r['tai_khoan_google']['gmail'], 'mau-nhanviena@example.com')
        with open(os.path.join(kho, 'Nhan-vien', 'NhanvienA', hop_thu.TEN, 'ban-nay.json'), encoding='utf-8') as f:
            self.assertNotIn('cung_nguoi', json.load(f))
        self.assertEqual({(a[0], a[-1]) for a in dv}, {('Admin', 'NhanvienA'), ('NhanvienA', 'NhanvienA')})


class LoDriveGia:
    """Luồng Drive giả cho bước 3: xong(tk) và thư mục làm việc tạm; nhớ thu_bo như LoDrive thật."""
    def __init__(self, lam, xong=True):
        self.lam, self._xong, self.thu = lam, xong, False

    def xong(self, tk):
        return self._xong

    def thu_bo_xong(self):
        return self.thu

    def dat_thu_bo(self):
        self.thu = True

    def thu_muc_lam(self, tk):
        return self.lam if self._xong else None

    def trang_thai(self, tk):
        return {'buoc': 'chua-thay', 'dong': [{'tt': 'loi', 'cau': 'Chưa thấy thư mục bàn NhanvienA.'}], 'thay': 'Bàn Việc đang thấy: Google Drive đang chạy.'}


class DanTungBuoc(unittest.TestCase):
    """Chủ 09/12 17:19: màn Chuẩn bị máy dẫn tới khi bỏ được một file tới công ty; kẹt thì gọi người điều hành."""
    TK = {'quyen': []}

    def setUp(self):
        self.goc = tempfile.mkdtemp(prefix='b63-buoc-')
        self.addCleanup(shutil.rmtree, self.goc, True)
        self.lam = thu_muc(self.goc, 'Drive', 'NhanvienA', '1_DangLam')
        self.nha = thu_muc(self.goc, 'Nha')
        thu_muc(self.nha, '_hop-thu')
        self.ld = LoDriveGia(self.lam)
        p = mock.patch.dict(giao_dien.S, {'lo_drive': self.ld, 'thu_muc': self.nha, 'lo_claude': None})
        p.start()
        self.addCleanup(p.stop)
        giao_dien.UP_DRIVE.clear()
        self.addCleanup(giao_dien.UP_DRIVE.clear)

    def test_chua_bo_thu_thi_chan_trang_chinh(self):
        t = giao_dien.thu_bo(self.TK, {})
        self.assertFalse(t['xong'])
        self.assertEqual(t['nut']['lenh'], 'tep-thu')
        self.assertEqual(giao_dien.chuan_bi(self.TK), {'du': False, 'thieu': ['thu-bo']})

    def test_bo_tep_thu_roi_cong_ty_nhan(self):
        r = giao_dien.bo_tep_thu(self.TK)
        self.assertTrue(r['ok'])
        self.assertTrue(os.path.isfile(os.path.join(self.lam, giao_dien.TEP_THU)))
        self.assertTrue(os.listdir(os.path.join(self.nha, '_hop-thu', 'bo-file')))        # báo máy chủ kéo ngay
        t = giao_dien.thu_bo(self.TK, {})
        self.assertEqual((t['xong'], t['chang']), (False, 'drive'))                          # đã lên Drive, chờ công ty nhận
        nhan = {'drive': {'tep': [{'ten': giao_dien.TEP_THU, 'tu': time.time(), 'ma': 'm1'}]}}
        self.assertTrue(giao_dien.thu_bo(self.TK, nhan)['xong'])
        self.assertTrue(self.ld.thu)                                                         # nhớ: không bắt làm lại
        self.assertTrue(giao_dien.thu_bo(self.TK, {})['xong'])
        self.assertEqual(giao_dien.chuan_bi(self.TK), {'du': True, 'thieu': []})

    def test_cong_ty_da_co_file_cua_ban_thi_xong_ngay(self):
        self.assertTrue(giao_dien.thu_bo(self.TK, {'drive': {'tep': [{'ten': 'cu.pdf', 'tu': 1}]}})['xong'])

    def test_chua_xong_drive_hay_khong_co_buoc_drive(self):
        self.ld._xong = False
        self.assertFalse(giao_dien.thu_bo(self.TK, {})['xong'])
        self.assertEqual(giao_dien.bo_tep_thu(self.TK), {'loi': giao_dien.CHUA_DRIVE})
        self.assertEqual(giao_dien.chuan_bi(self.TK), {'du': False, 'thieu': ['drive']})
        self.ld._xong = None                                                                   # bàn kế toán: không có bước Drive, không chặn
        self.assertTrue(giao_dien.thu_bo(self.TK, {})['xong'])

    def test_goi_dieu_hanh_va_may_chu_doc(self):
        self.assertEqual(giao_dien.goi_dieu_hanh(self.TK), {'ok': True})
        hop = os.path.join(self.nha, '_hop-thu')
        j = hop_thu.can_giup(hop, time.time())
        self.assertEqual(j['thieu'], ['thu-bo'])
        self.assertIn('Chưa thấy thư mục bàn NhanvienA', j['cau'])
        self.assertIn('Google Drive đang chạy', j['thay'])
        self.assertIsNone(hop_thu.can_giup(hop, time.time() + 3 * 86400))                   # quá 2 ngày thì thôi
        with open(os.path.join(hop, 'can-giup.json'), 'w', encoding='utf-8') as f:
            json.dump({'luc': time.time(), 'thieu': ['drive', 'lam-gi-do'], 'drive': '../x', 'cau': 'a\x00b' * 300}, f)
        j = hop_thu.can_giup(hop, time.time())
        self.assertEqual((j['thieu'], j['drive']), (['drive'], ''))
        self.assertLessEqual(len(j['cau']), 400)
        self.assertNotIn('\x00', j['cau'])
        kho = tempfile.mkdtemp(prefix='b63-cg-')
        self.addCleanup(shutil.rmtree, kho, True)
        shutil.copytree(hop, os.path.join(kho, 'Nhan-vien', 'NhanvienA', hop_thu.TEN))
        with mock.patch.object(mc.ban, 'KHO', kho):
            w = mc.ban.cg_can_de_y(time.time())
        self.assertEqual([x['ma'] for x in w], ['can-giup-NhanvienA'])
        self.assertIn('Google Drive', w[0]['text'])

    def test_lo_drive_ke_dang_thay_va_nho_thu_bo(self):
        ld = lo_drive.LoDrive.__new__(lo_drive.LoDrive)
        ld.thay_cuoi = {'chay': True, 'so_goc': 4, 'goc_drive': 0, 'che_do': '', 'ban': False}
        c = ld.cau_thay('NhanvienA', 'mau@example.com', True)
        self.assertIn('đang chạy bằng tài khoản mau@example.com', c)
        self.assertIn('đã dò 4 chỗ', c)
        self.assertIn('chưa thấy thư mục NhanvienA', c)
        self.assertNotIn('mau@example.com', ld.cau_thay('NhanvienA', 'mau@example.com', False))   # sai tài khoản: không kể Gmail
        ld.tt, ld._luu = lo_drive._trong(), (lambda: None)
        ld.tt['ma'] = 'MaThuMuc000001'
        self.assertFalse(ld.thu_bo_xong())
        ld.dat_thu_bo()
        self.assertTrue(ld.thu_bo_xong())
        ld.tt['ma'] = 'MaKhac00000001'                                                          # đổi thư mục bàn: phải bỏ thử lại
        self.assertFalse(ld.thu_bo_xong())
        self.assertEqual(lo_drive.NHIP_TRANG, 3)

    def test_man_chuan_bi_co_buoc_3_va_nut_goi(self):
        with open(os.path.join(HERE, 'src', 'ban-viec', 'man', 'cai-dat.js'), encoding='utf-8') as f:
            js = f.read()
        for x in ("'Bước 3 · Thử bỏ 1 file'", "xongThu(t.thu_bo)", "lenh:'goi-dieu-hanh'", "Date.now()-G.mo>=300000", "d.thay"):
            self.assertIn(x, js)


if __name__ == '__main__':
    unittest.main()
