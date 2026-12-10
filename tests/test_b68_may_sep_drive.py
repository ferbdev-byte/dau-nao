# -*- coding: utf-8 -*-
"""B68: hai máy của sếp có Google Drive mà Bàn Việc không thấy. Luật chủ 10/12: Bàn Việc phải TỰ TÌM và TỰ BẬT Drive, người dùng không phải
làm gì. Các bài: bàn phụ (cung_nguoi) chạy luồng Drive như bàn chính; tìm chương trình Drive qua tiến trình, chỗ cài, lối tắt Start Menu,
registry; Drive đã cài mà chưa chạy thì tự bật rồi tự nhận thư mục bàn; gốc Drive chưa có My Drive, chế độ gương, tên Drive theo ngôn ngữ;
câu lý do theo từng trường hợp; chẩn đoán luôn ghi; lối thoát cuối Tự chọn thư mục Drive."""
from unittest import mock

from khung import *  # noqa: F401,F403
import lo_drive  # noqa: E402
import test_lo_drive as tld  # noqa: E402

MA = tld.MA


def thu_muc(*p):
    d = os.path.join(*p)
    os.makedirs(d, exist_ok=True)
    return d


def tep(*p):
    thu_muc(os.path.dirname(os.path.join(*p)))
    with open(os.path.join(*p), 'wb') as f:
        f.write(b'x')
    return os.path.join(*p)


class TimChuongTrinhDrive(unittest.TestCase):
    """Tìm GoogleDriveFS.exe bằng mọi đường (MayWindows.ban_cai đi qua tim_drive với các nguồn này)."""

    def setUp(self):
        self.goc = tempfile.mkdtemp(prefix='b68-')
        self.addCleanup(shutil.rmtree, self.goc, True)
        self.cai = thu_muc(self.goc, 'Program Files', 'Google', 'Drive File Stream')
        tep(self.cai, '99.0.1', lo_drive.DRIVE_EXE)
        self.exe = tep(self.cai, '120.0.3', lo_drive.DRIVE_EXE)
        tep(self.cai, 'launch.bat')

    def test_exe_tu_moi_dang_dau_vet(self):
        self.assertEqual(lo_drive.exe_tu(self.exe), self.exe)
        self.assertEqual(lo_drive.exe_tu(os.path.join(self.cai, 'launch.bat')), self.exe)             # launch.bat: bản lớn nhất cạnh nó
        self.assertEqual(lo_drive.exe_tu(self.cai), self.exe)                                         # thư mục cài
        self.assertEqual(lo_drive.exe_tu('"%s",0' % self.exe), self.exe)                              # DisplayIcon của registry
        self.assertEqual(lo_drive.exe_tu('"%s" --uninstall' % os.path.join(self.cai, '120.0.3', 'uninstall.exe')), self.exe)
        self.assertEqual(lo_drive.exe_tu(''), '')
        self.assertEqual(lo_drive.exe_tu('GoogleDriveFS.exe'), '')                                    # đường tương đối: không đoán
        self.assertEqual(lo_drive.exe_tu(thu_muc(self.goc, 'khac')), '')

    def test_chi_co_loi_tat_start_menu(self):
        """Máy giả chỉ có lối tắt Google Drive trong Start Menu (chủ chỉ thấy lối tắt ở ProgramData): đọc đích lối tắt là ra chương trình."""
        sm = thu_muc(self.goc, 'ProgramData', 'Microsoft', 'Windows', 'Start Menu', 'Programs')
        tep(sm, 'Google Drive.lnk')
        tep(sm, 'Khac.lnk')
        doc = {os.path.join(sm, 'Google Drive.lnk'): os.path.join(self.cai, 'launch.bat')}
        p, thu = lo_drive.tim_drive([('tien-trinh', lambda: []), ('cai-dat', lambda: [os.path.join(self.goc, 'khong-co')]),
                                     ('start-menu', lambda: lo_drive.lnk_drive([sm, ''], lambda x: doc.get(x, ''))),
                                     ('registry', lambda: self.fail('đã thấy thì không dò tiếp'))])
        self.assertEqual(p, self.exe)
        self.assertEqual([x['nguon'] for x in thu], ['tien-trinh', 'cai-dat', 'start-menu'])
        self.assertEqual(thu[-1]['thay'], self.exe)

    def test_chi_co_registry(self):
        """Máy giả chỉ có mục gỡ cài đặt Google Drive trong registry (WOW6432Node)."""
        k = lo_drive._GO_CAI.replace('Software\\', 'Software\\WOW6432Node\\')
        reg = {('HKLM', k): ({}, ['{abc}', 'Khac']),
               ('HKLM', k + '\\{abc}'): ({'DisplayName': 'Google Drive', 'DisplayIcon': '"%s",0' % self.exe}, []),
               ('HKLM', k + '\\Khac'): ({'DisplayName': 'Trình khác', 'InstallLocation': self.goc}, [])}
        ds = lo_drive.reg_drive(lambda h, kh: reg.get((h, kh)))
        self.assertEqual(ds, ['"%s",0' % self.exe])
        p, thu = lo_drive.tim_drive([('tien-trinh', lambda: 1 / 0), ('registry', lambda: ds)])
        self.assertEqual((p, thu[0]['thay']), (self.exe, 'loi:ZeroDivisionError'))      # nguồn lỗi không chặn nguồn sau

    def test_tien_trinh_dang_chay(self):
        self.assertEqual(lo_drive.pid_tasklist('"GoogleDriveFS.exe","4120","Console","1","120.000 K"\r\n"googledrivefs.exe","77","Console","1","1 K"\r\n'
                                               'INFO: No tasks\r\n', lo_drive.DRIVE_EXE), [4120, 77])
        exe = tep(self.goc, 'cho-la', lo_drive.DRIVE_EXE)
        self.assertEqual(lo_drive.tim_drive([('tien-trinh', lambda: ['', exe])])[0], exe)

    def test_khong_co_drive(self):
        self.assertEqual(lo_drive.tim_drive([('cai-dat', lambda: [self.goc + 'x']), ('registry', lambda: [])]), ('', [
            {'nguon': 'cai-dat', 'thay': ''}, {'nguon': 'registry', 'thay': ''}]))


class GocDrive(unittest.TestCase):
    def setUp(self):
        self.goc = tempfile.mkdtemp(prefix='b68-goc-')
        self.addCleanup(shutil.rmtree, self.goc, True)

    def test_goc_chua_co_my_drive_ma_co_loi_tat(self):
        """Ổ Drive mới gắn, chưa thấy My Drive mà có thư mục ẩn của lối tắt: vẫn là gốc Drive và nhận thư mục bàn theo mã."""
        thu_muc(self.goc, lo_drive.LOI_TAT_ID, MA, 'Cuong', '1_DangLam')
        la, ban, _ = lo_drive._tim_trong_goc(self.goc, MA, 'Cuong')
        self.assertTrue(la)
        self.assertEqual((ban['theo'], ban['duong']), ('ma', os.path.join(self.goc, lo_drive.LOI_TAT_ID, MA, 'Cuong')))

    def test_goc_chi_co_bo_nho_dung_chung(self):
        thu_muc(self.goc, 'Shared drives')
        self.assertEqual(lo_drive._tim_trong_goc(self.goc, MA, 'Cuong')[:2], (True, None))
        self.assertEqual(lo_drive._tim_trong_goc(thu_muc(self.goc, 'khac'), MA, 'Cuong')[:2], (False, None))

    def test_guong_va_ten_ngon_ngu_khac(self):
        """Chế độ gương: My Drive là thư mục trong hồ sơ người dùng; máy tiếng Pháp đặt tên Mon Drive."""
        for ten in ('My Drive', 'Mon Drive'):
            h = thu_muc(self.goc, ten.replace(' ', ''))
            for n in lo_drive.NGAN:
                thu_muc(h, ten, 'Cuong', n)
            la, ban, _ = lo_drive._tim_trong_goc(h, MA, 'Cuong')
            self.assertEqual((la, ban['theo']), (True, 'ten'), ten)
            self.assertEqual(lo_drive.che_do([h]), 'guong')


class TuChonHopLe(unittest.TestCase):
    def setUp(self):
        self.goc = tempfile.mkdtemp(prefix='b68-chon-')
        self.addCleanup(shutil.rmtree, self.goc, True)

    def test_luat(self):
        ban = thu_muc(self.goc, 'G', lo_drive.LOI_TAT_ID, MA, 'NhanvienA')
        thu_muc(ban, '1_DangLam')
        k = lo_drive.tu_chon_hop_le
        self.assertEqual(k(ban, 'NhanvienA'), ban)
        self.assertEqual(k(os.path.join(ban, '1_DangLam'), 'NhanvienA'), ban)                         # chọn nhầm ngăn: lấy thư mục cha
        self.assertEqual(k(ban, 'nhanviena'), ban)                                                     # tên so không phân hoa thường
        self.assertEqual(k(ban, 'Cuong'), '')                                                         # sai tên
        ngoai = thu_muc(self.goc, 'Syncthing', 'NhanvienA')
        thu_muc(ngoai, '1_DangLam')
        self.assertEqual(k(ngoai, 'NhanvienA'), '')                                                    # không nằm trong Google Drive
        g = thu_muc(self.goc, 'My Drive', 'NhanvienA')
        thu_muc(g, '1_DangLam')
        self.assertEqual(k(g, 'NhanvienA'), g)
        self.assertEqual(k(g, 'NhanvienA', g), '')                                                     # là thư mục làm việc của Bàn Việc
        self.assertEqual(k(g, 'NhanvienA', os.path.join(g, '_hop-thu')), '')
        thu_muc(self.goc, 'My Drive', 'Rong')
        self.assertEqual(k(os.path.join(self.goc, 'My Drive', 'Rong'), 'Rong'), '')                  # thiếu ngăn 1_DangLam
        self.assertEqual(k('tuong-doi', 'NhanvienA'), '')


class MayB68(tld.MayGia):
    """Máy giả có phần chẩn đoán (email_drive, chan_doan_may) và hộp chọn thư mục."""

    def __init__(self, dt):
        super().__init__(dt)
        self.chon = ''
        self.chan_doan = {'goc_co': False}

    def email_drive(self):
        return {}

    def chan_doan_may(self):
        return {'user_windows': 'Administrator', 'tim_cai': [{'nguon': 'cai-dat', 'thay': self.cai}]}

    def chon_thu_muc(self, tieu_de):
        self.goi.append(('chon_thu_muc', tieu_de))
        return self.chon


class LuongB68(tld._NenLoDrive):
    def setUp(self):
        super().setUp()
        self.may = MayB68(self.dt)
        self.may.dong_ho = self.dong
        self.ld = self.tao()
        self.ld.tai_khoan_drive = lambda: (True, '')         # luật bls. có bài riêng; ở đây chỉ xét tìm và bật Drive

    def chan_doan(self):
        with open(os.path.join(self.nha, '_hop-thu', lo_drive.TEP_CHAN_DOAN), encoding='utf-8') as f:
            return json.load(f)

    def test_da_cai_chua_chay_tu_bat_roi_tu_nhan_thu_muc(self):
        """Máy đã từng Sẵn sàng (ca máy anh Cường 10/12): bật máy, Drive không tự chạy. Bàn Việc mở là tự bật Drive, ổ hiện thì tự nhận
        thư mục bàn, người dùng không bấm gì."""
        lam = self.ban_theo_ten()
        self.ld.tt.update(buoc='san-sang', ma=MA, luc_san_sang=1)
        self.may.cai, self.may.drive_tu_chay = 'C:/x/GoogleDriveFS.exe', True
        self.ld.nhip()                                          # lượt kiểm đầu khi Bàn Việc mở
        self.assertEqual(self.may.cua_so(), [('mo_drive',)])
        self.assertEqual(self.ld.bat_lan, 1)
        self.may.goc = [self.o]                                 # ổ Drive hiện sau khi Drive chạy
        self.dong.t += lo_drive.NHIP
        self.ld.nhip()
        t = self.ld.trang_thai(tld.TK)
        self.assertEqual((t['buoc'], t['noi_lam'], t['ly_do']), ('san-sang', lam, ''))
        self.assertEqual(self.may.cua_so(), [('mo_drive',)])    # bật đúng một lần, không mở gì khác

    def test_bat_mai_chua_duoc_thi_moi_co_nut(self):
        self.may.cai, self.may.drive_tu_chay = 'C:/x/GoogleDriveFS.exe', False
        self.ld.kiem()
        t = self.ld.trang_thai(tld.TK)
        self.assertEqual((t['buoc'], t['dong'][0]['tt'], t['dong'][0]['cau'], t['nut']), ('chua-chay', 'dang', lo_drive.CAU['ld-dang-bat'], None))
        self.ld.kiem()                                          # chưa đủ TU_BAT giây: không bật lần hai
        self.assertEqual(len(self.may.cua_so()), 1)
        for _ in range(5):
            self.dong.t += lo_drive.TU_BAT
            self.ld.kiem()
        self.assertEqual(len(self.may.cua_so()), lo_drive.TU_BAT_TOI_DA)
        t = self.ld.trang_thai(tld.TK)
        self.assertEqual((t['dong'][0]['tt'], t['nut'], t['nut_phu'], t['thu_lai']), ('loi', lo_drive.NUT_BAT, lo_drive.NUT_GOI, True))
        self.assertIn('chưa chạy', t['dong'][0]['cau'])
        self.assertEqual(giao_dien.bo_file_san(None, t)['nut'], lo_drive.NUT_BAT)

    def test_cau_ly_do_tung_truong_hop(self):
        ten = 'Cuong'
        self.assertEqual(self.ld.ly_do(ten)[0], lo_drive.CAU['ld-dang-kiem'])
        self.ld.kiem()
        self.assertEqual(self.ld.ly_do(ten), (lo_drive.CAU['ld-chua-cai'], None, None))
        self.may.chay = True                                    # Drive chạy (tìm ra qua tiến trình) mà ổ chưa hiện
        self.ld.kiem()
        self.assertEqual(self.ld.ly_do(ten), (lo_drive.CAU['ld-chua-o'], lo_drive.NUT_DRIVE, lo_drive.NUT_GOI))
        self.may.goc = [self.o]                                 # có My Drive, thư mục bàn mới nằm ở Được chia sẻ với tôi
        self.ld.kiem()                                          # ổ giả là thư mục: chế độ Gương (B68 phần 3)
        self.assertEqual(self.ld.ly_do(ten), (lo_drive.CAU['ld-guong'], lo_drive.NUT_BAN, lo_drive.NUT_CHON))
        with mock.patch.object(lo_drive, 'che_do', lambda g: 'o-ao' if g else ''):     # ổ ảo (Stream): như máy anh Cường
            self.ld.kiem()
        c, n1, n2 = self.ld.ly_do(ten)
        self.assertIn('Được chia sẻ với tôi', c)
        self.assertEqual((n1, n2), (lo_drive.NUT_BAN, lo_drive.NUT_CHON))
        self.ld.tai_khoan_drive = lambda: (None, 'Máy này đang đăng nhập Drive bằng tài khoản khác.')
        self.assertEqual(self.ld.ly_do(ten)[0], 'Máy này đang đăng nhập Drive bằng tài khoản khác.')
        for c in [v for k, v in lo_drive.CAU.items() if k.startswith('ld-')]:
            self.assertNotEqual(c.strip(), 'Chưa thấy thư mục Drive của bạn trên máy này.')

    def test_bo_file_noi_ly_do(self):
        self.may.cai, self.may.drive_tu_chay = 'C:/x/GoogleDriveFS.exe', False
        self.ld.kiem()
        b = giao_dien.bo_file_san(None, self.ld.trang_thai(tld.TK))
        self.assertEqual(b['san'], False)
        self.assertIn('chưa chạy', b['cau'])
        self.assertIn('tự bật', b['cau'])

    def test_mo_thu_muc_khi_chua_co_khong_im_lang(self):
        """Nút Mở thư mục của tôi khi chưa thấy thư mục: bật Drive ngay và nói vì sao."""
        self.ld.tt.update(buoc='san-sang', ma=MA, luc_san_sang=1)
        self.may.cai, self.may.drive_tu_chay = 'C:/x/GoogleDriveFS.exe', False
        self.ld.kiem()
        self.may.goi = []
        self.dong.t += lo_drive.NHIP
        r = self.ld.lenh('mo-thu-muc', tld.TK)
        self.assertIn('chưa chạy', r['loi'])
        self.assertEqual(self.may.cua_so(), [('mo_drive',)])

    def test_chan_doan_ghi_ca_khi_chua_tim_ra_drive(self):
        self.ld.kiem()
        cd = self.chan_doan()
        self.assertEqual((cd['drive_cai'], cd['drive_chay'], cd['buoc'], cd['cau']), (False, False, 'thieu-cai', lo_drive.CAU['ld-chua-cai']))
        self.assertEqual(cd['may']['user_windows'], 'Administrator')
        self.assertIn('tim_cai', cd['may'])
        self.assertNotIn('@', json.dumps(cd))

    def test_chan_doan_khi_luong_khong_chay(self):
        """Bàn chưa được máy chủ bật luồng Drive (ca máy Admin 10/12): ghi lý do thay vì im lặng; không dò ổ nào."""
        self.ban_nay(giao_dien='')
        self.ld.kiem()
        self.assertEqual({k: v for k, v in self.chan_doan().items() if k != 'luc'}, {'v': 1, 'luong': 'khong-chay', 'ly_do': 'chua-giao-dien-moi'})
        self.assertNotIn(('goc_o',), self.may.goi)

    def test_tu_chon_thu_muc(self):
        """Lối thoát cuối: người dùng tự chọn thư mục bàn; đúng luật thì nhớ, nhận làm thư mục bàn, và bước Thử bỏ 1 file phải làm lại."""
        self.may.cai, self.may.chay, self.may.goc = 'x', True, [self.o]
        ban = thu_muc(self.o, 'Shared drives', 'Cong ty', 'Cuong')
        thu_muc(ban, '1_DangLam')
        self.ld.tt['thu_bo'] = MA
        self.may.chon = os.path.join(self.goc, 'khac', 'Cuong')
        thu_muc(self.may.chon, '1_DangLam')
        self.assertIn('không phải thư mục Cuong', self.ld.lenh('chon-thu-muc', tld.TK)['loi'])
        self.assertEqual(self.ld.tt['tu_chon'], '')
        self.may.chon = ban
        self.assertEqual(self.ld.lenh('chon-thu-muc', tld.TK), {'ok': True})
        self.assertEqual((self.ld.tt['tu_chon'], self.ld.tt['thu_bo']), (ban, ''))
        self.ld.kiem()
        t = self.ld.trang_thai(tld.TK)
        self.assertEqual((t['buoc'], t['noi_lam'], t['theo']), ('san-sang', os.path.join(ban, '1_DangLam'), 'tu-chon'))
        self.assertFalse(self.ld.thu_bo_xong())
        with open(self.ld.tep, encoding='utf-8') as f:
            self.assertEqual(json.load(f)['tu_chon'], ban)


class BanPhuGiaoDien(unittest.TestCase):
    def test_ban_phu_nhan_giao_dien_cua_ban_chinh(self):
        """Máy Admin là bàn phụ của NhanvienA (cung_nguoi): giao_dien_moi chỉ ghi NhanvienA mà ban-nay.json của Admin cũng phải có giao_dien
        "moi", không thì Bàn Việc trên máy Admin không bao giờ chạy luồng Drive."""
        kho = tempfile.mkdtemp(prefix='b68-kho-')
        self.addCleanup(shutil.rmtree, kho, True)
        for b in ('Admin', 'NhanvienA', 'Khac'):
            thu_muc(kho, 'Nhan-vien', b, hop_thu.TEN)
        with mock.patch.object(mc.ban, 'KHO', kho), \
                mock.patch.object(mc.ban, 'TT_FILE', os.path.join(kho, 'khong', 'tt.json')), \
                mock.patch.object(mc.web, 'snapshot', lambda *a: {'staff': [{'name': 'Admin'}, {'name': 'NhanvienA'}, {'name': 'Khac'}]}), \
                mock.patch.object(mc.ban, 'tt_cong_khai', lambda snap, now: {}), \
                mock.patch.object(mc.ban, 'tt_rieng', lambda u, now: {}), \
                mock.patch.object(mc.ban, 'ngan_xem', lambda now: ({}, [])), \
                mock.patch.object(mc.ban, 'giao_dien_moi', lambda: {'NhanvienA'}), \
                mock.patch.object(mc.ban, 'thu_muc_drive', lambda: {'NhanvienA': {'ma': 'MaNhanvienA0001', 'ten': 'NhanvienA'}}), \
                mock.patch.object(mc.ban, 'tdk_chan', lambda: set()), \
                mock.patch.object(mc.ban, 'tdk_giao_dien', lambda: set()), \
                mock.patch.object(mc.ban, 'tdk_thu_muc', lambda: {}), \
                mock.patch.object(mc.ban, 'gmail_ban', lambda n: {'tt': 'co', 'ho_ten': 'Mau', 'gmail': 'mau@example.com'}), \
                mock.patch.object(mc.ban, 'cung_nguoi', lambda: {'Admin': 'NhanvienA'}), \
                mock.patch.object(mc.ban, 'dat_tim', lambda d, s: d), \
                mock.patch.object(mc.duyet, 'dv_kq', lambda d, so: d), \
                mock.patch.object(mc.duyet, 'dv_ghi_rieng', lambda *a: None), \
                mock.patch.object(mc.claude_cap, 'cc_co', lambda n: False):
            mc.ban.TT_RIENG.clear()
            mc.ban.tt_ghi()
            mc.ban.TT_RIENG.clear()

        def doc(b):
            with open(os.path.join(kho, 'Nhan-vien', b, hop_thu.TEN, 'ban-nay.json'), encoding='utf-8') as f:
                return json.load(f)
        self.assertEqual(doc('Admin').get('giao_dien'), 'moi')
        self.assertEqual(doc('NhanvienA').get('giao_dien'), 'moi')
        self.assertNotIn('giao_dien', doc('Khac'))


if __name__ == '__main__':
    unittest.main()
