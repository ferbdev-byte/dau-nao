# -*- coding: utf-8 -*-
"""Máy chủ gửi mã thư mục bàn trên Google Drive cho đúng bàn (khoá thu_muc_drive của ban-nay.json), và bốn mã vấn đề mới của Bàn Việc
khi nó tự lo Google Drive (specs 005, nhóm máy chủ).

Máy chủ chỉ đọc sổ của phòng Drive (Luu-tru\\_Drive\\_so.json), không đọc Drive thêm, không có Gmail.
Chạy cùng mọi kiểm thử khác: python van-phong/test_server.py (hay chỉ file này: python van-phong/test_server.py test_thu_muc_drive)."""
import unicodedata

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu import drive_nhac

LAM = '01_LamViec_NhanSu'
MA_AN, MA_BINH, MA_NVD = '1AnAnAnAnAnAnAnAn', '1BinhBinhBinhBinh', '1NvDNvDNvDNvDNvDN'


def doc_byte(p):
    """Nội dung một tệp, None khi chưa có."""
    if not os.path.isfile(p):
        return None
    with open(p, 'rb') as f:
        return f.read()


def nguon(con, ma, **them):
    """Một nguồn thư mục bàn theo mã như phòng Drive ghi vào sổ (_dong_bo_bang)."""
    return dict({'ten': LAM + '/' + con, 'duong': '', 'noi': 'ma', 'dich': LAM, 'con': con, 'folder_id': ma}, **them)


class ThuMucDriveLuat(unittest.TestCase):
    """Luật trường của thu_muc_drive (data-model.md mục 1): ma "^[A-Za-z0-9_-]{10,100}$"; ten "NFC; 1–80 ký tự; không ký tự điều khiển,
    không \\ / : * ? " < > |; không phải . hay ..; không bắt đầu hay kết thúc bằng dấu cách, không kết thúc bằng dấu chấm; không phải tên
    dành riêng của Windows (CON, PRN, AUX, NUL, COM1–COM9, LPT1–LPT9, kể cả khi có đuôi)"."""

    def test_ma_dung_luat(self):
        for m in ('a' * 10, 'A' * 100, '1AbCdEfGhIjK_lmnOP', 'abc-def_GHI'):
            self.assertTrue(drive_nhac.ma_hop_le(m), m)
        for m in ('a' * 9, 'a' * 101, 'abc$defghijk', 'abc defghijk', '', None, 12345678901, 'ábcdefghijk'):
            self.assertFalse(drive_nhac.ma_hop_le(m), m)

    def test_ten_dung_luat(self):
        for t in ('Cuong', 'Nguyễn Văn A', 'NhanvienD_01', 'An.B', 'x' * 80, 'CONG', 'COM10', 'Ke-toan'):
            self.assertTrue(drive_nhac.ten_hop_le(t), t)
        sai = ['', 'x' * 81, '.', '..', 'NhanvienD.', 'NhanvienD ', ' NhanvienD', 'a/b', 'a\\b', 'a:b', 'a*b', 'a?b', 'a"b', 'a<b', 'a>b', 'a|b', 'NhanvienD\x01', 'NhanvienD\n',
               'NhanvienD\x7f', 'CON', 'con', 'PRN', 'AUX', 'NUL', 'COM1', 'com9', 'LPT1', 'LPT9', 'CON.txt', 'nul.tar.gz', 'COM1.docx', None, 5,
               unicodedata.normalize('NFD', 'Bình')]
        for t in sai:
            self.assertFalse(drive_nhac.ten_hop_le(t), repr(t))


class ThuMucDriveGhep(unittest.TestCase):
    """Hàm thuần drive_nhac.thu_muc_ban(so, ban, drive_ban, tran) -> {bàn: {"ma", "ten"}}: bàn có nguồn noi='ma' trong sổ và nằm trong trần
    drive_chi_ban hiện hành ([] = không giới hạn, None = trần hỏng thì không bàn nào); ghép thư mục con -> bàn theo drive_ban rồi _gon_ten."""

    BAN = ['An', 'Binh', 'NhanvienD']

    def so(self, *ng):
        return {'v': 1, 'nguon': list(ng), 'ghim': {}}

    def test_ban_trong_tran_co_ban_ngoai_tran_khong(self):
        so = self.so(nguon('An', MA_AN), nguon('Binh', MA_BINH))        # cả hai bàn có dòng ĐỦ trong bảng, nhưng trần giờ chỉ còn An
        self.assertEqual(drive_nhac.thu_muc_ban(so, self.BAN, {}, ['An']), {'An': {'ma': MA_AN, 'ten': 'An'}})
        self.assertEqual(drive_nhac.thu_muc_ban(so, self.BAN, {}, []), {'An': {'ma': MA_AN, 'ten': 'An'}, 'Binh': {'ma': MA_BINH, 'ten': 'Binh'}})
        self.assertEqual(drive_nhac.thu_muc_ban(so, self.BAN, {}, None), {})                       # trần hỏng: không bàn nào
        self.assertEqual(drive_nhac.thu_muc_ban(so, self.BAN, {}, ['NhanvienD']), {})

    def test_chi_nguon_theo_ma_dung_khuon(self):
        so = self.so({'ten': LAM, 'duong': LAM, 'noi': 'toi', 'dich': LAM}, {'ten': 'X', 'duong': '', 'noi': 'chung', 'dich': 'X', 'drive_id': MA_AN},
                     nguon('Binh', 'ngan'), nguon('NhanvienD', MA_NVD, dich='Khac'), 'An', None, nguon('An', MA_AN))
        self.assertEqual(drive_nhac.thu_muc_ban(so, self.BAN, {}, []), {'An': {'ma': MA_AN, 'ten': 'An'}})
        for hong in (None, [], 'x', {'nguon': 'x'}, {'nguon': None}, {}):
            self.assertEqual(drive_nhac.thu_muc_ban(hong, self.BAN, {}, []), {})

    def test_anh_xa_drive_ban_va_khac_dau_hoa_thuong(self):
        so = self.so(nguon('NhanvienD Anh', MA_NVD), nguon('BÌNH', MA_BINH))
        kq = drive_nhac.thu_muc_ban(so, self.BAN, {'NhanvienD Anh': 'NhanvienD'}, ['NhanvienD Anh', 'BÌNH'])
        self.assertEqual(kq, {'NhanvienD': {'ma': MA_NVD, 'ten': 'NhanvienD Anh'}, 'Binh': {'ma': MA_BINH, 'ten': 'BÌNH'}})
        self.assertEqual(drive_nhac.thu_muc_ban(so, self.BAN, {'nhân viên d anh': 'NhanvienD'}, []), kq)            # khoá drive_ban cũng so theo _gon_ten
        self.assertEqual(drive_nhac.thu_muc_ban(so, self.BAN, {'NhanvienD Anh': 'Khong-co'}, []), {'Binh': {'ma': MA_BINH, 'ten': 'BÌNH'}})   # bàn không có thì bỏ
        self.assertEqual(drive_nhac.thu_muc_ban(so, self.BAN, {}, ['BÌNH']), {'Binh': {'ma': MA_BINH, 'ten': 'BÌNH'}})   # trần so đúng tên thư mục bàn
        nfd = self.so(nguon(unicodedata.normalize('NFD', 'BÌNH'), MA_BINH))
        self.assertEqual(drive_nhac.thu_muc_ban(nfd, self.BAN, {}, ['BÌNH']), {'Binh': {'ma': MA_BINH, 'ten': 'BÌNH'}})   # tên ghi theo NFC

    def test_nhap_nhang_thi_khong_ghi(self):
        hai_thu_muc = self.so(nguon('An', MA_AN), nguon('an', 'X' * 12), nguon('Binh', MA_BINH))        # hai thư mục ghép vào một bàn
        self.assertEqual(drive_nhac.thu_muc_ban(hai_thu_muc, self.BAN, {}, []), {'Binh': {'ma': MA_BINH, 'ten': 'Binh'}})
        hai_ma = self.so(nguon('An', MA_AN), nguon('An', 'X' * 12))                                      # một bàn hai mã
        self.assertEqual(drive_nhac.thu_muc_ban(hai_ma, self.BAN, {}, []), {})
        mot_ma_hai_ban = self.so(nguon('An', MA_AN), nguon('Binh', MA_AN))                               # một mã cho hai bàn
        self.assertEqual(drive_nhac.thu_muc_ban(mot_ma_hai_ban, self.BAN, {}, []), {})
        hai_ban = self.so(nguon('NhanvienD', MA_NVD))                                                          # thư mục ghép vào hai bàn trùng tên gọn
        self.assertEqual(drive_nhac.thu_muc_ban(hai_ban, ['NhanvienD', 'NhânviênD', 'An'], {}, []), {})
        self.assertEqual(drive_nhac.thu_muc_ban(hai_ban, ['NhanvienD', 'NhânviênD'], {'NhanvienD': 'NhânviênD'}, []), {'NhânviênD': {'ma': MA_NVD, 'ten': 'NhanvienD'}})   # drive_ban chỉ rõ thì hết nhập nhằng
        lap = self.so(nguon('An', MA_AN), nguon('An', MA_AN))                                            # cùng một nguồn ghi hai lần: vẫn một mã
        self.assertEqual(drive_nhac.thu_muc_ban(lap, self.BAN, {}, []), {'An': {'ma': MA_AN, 'ten': 'An'}})

    def test_ten_sai_luat_khong_ghi(self):
        for ten in ('..', 'CON', 'NhanvienD.', 'NhanvienD ', 'COM1.txt', 'x' * 81, 'a|b'):
            so = self.so(nguon(ten, MA_NVD))
            self.assertEqual(drive_nhac.thu_muc_ban(so, self.BAN, {ten: 'NhanvienD'}, []), {}, ten)
            self.assertEqual(drive_nhac.thu_muc_ban(so, self.BAN, {ten: 'NhanvienD'}, [ten]), {}, ten)

    def test_khong_co_gmail_hay_truong_la(self):
        so = self.so(nguon('An', MA_AN, gmail='an.nhan.su@gmail.com', ghi_chu='x'), nguon('Binh', MA_BINH))
        kq = drive_nhac.thu_muc_ban(so, self.BAN, {}, ['An'])
        self.assertEqual(kq, {'An': {'ma': MA_AN, 'ten': 'An'}})
        self.assertNotIn('@', json.dumps(kq))
        self.assertNotIn(MA_BINH, json.dumps(kq))

    # NS2 review W1: chỉ nguồn theo mã mà phòng Drive nhận khi đọc sổ (phong/drive.py _nguon_hop_le, _doc_so)
    def test_bo_nguon_co_duong(self):
        co_duong = self.so(nguon('An', MA_AN, duong='X/Y'), nguon('Binh', MA_BINH))               # duong khác rỗng: phòng Drive bỏ
        self.assertEqual(drive_nhac.thu_muc_ban(co_duong, self.BAN, {}, []), {'Binh': {'ma': MA_BINH, 'ten': 'Binh'}})

    def test_bo_con_bat_dau_bang_gach_hay_cham(self):
        for con in ('_An', '.An'):                                                                 # con bắt đầu bằng _ hay .: phòng Drive bỏ
            so = self.so(nguon(con, MA_AN))
            self.assertEqual(drive_nhac.thu_muc_ban(so, self.BAN, {}, []), {}, con)
            self.assertEqual(drive_nhac.thu_muc_ban(so, self.BAN, {con: 'An'}, []), {}, con)

    def test_chi_64_nguon_theo_ma_dau(self):
        ban = ['Ban%02d' % i for i in range(70)]
        nhieu = self.so(nguon('Le', 'ngan'), *[nguon(b, 'M%012d' % i) for i, b in enumerate(ban)])  # nguồn hỏng không tính vào trần 64
        kq = drive_nhac.thu_muc_ban(nhieu, ban, {}, [])
        self.assertEqual(sorted(kq), ban[:64])                                                      # phòng Drive chỉ giữ 64 nguồn theo mã đầu
        loai_khac = self.so(*[{'ten': 'T%d' % i, 'duong': 'T%d' % i, 'noi': 'toi', 'dich': 'T%d' % i} for i in range(10)], nguon('An', MA_AN))
        self.assertEqual(drive_nhac.thu_muc_ban(loai_khac, self.BAN, {}, []), {'An': {'ma': MA_AN, 'ten': 'An'}})   # nguồn loại khác đếm riêng


class ThuMucDriveBanNay(unittest.TestCase):
    """srv.tt_ghi() ghi thu_muc_drive vào ban-nay.json của đúng bàn, từ sổ Luu-tru\\_Drive\\_so.json của phòng Drive và trần drive_chi_ban
    đọc theo đúng luật của phòng Drive (_chi_ban_cau_hinh: chuỗi đơn thành danh sách; không phải danh sách hay tên sai luật thì hỏng)."""

    def setUp(self):
        self.goc = os.path.join(KHO, 'Luu-tru', '_Drive')
        os.makedirs(self.goc, exist_ok=True)
        self.so_p = os.path.join(self.goc, '_so.json')
        giu_so = doc_byte(self.so_p)
        self.addCleanup(self.tra_tep, self.so_p, giu_so)
        self.hop = {b: os.path.join(KHO, 'Nhan-vien', b, hop_thu.TEN) for b in ('An', 'Binh')}
        for d in self.hop.values():
            os.makedirs(d, exist_ok=True)
        self.cau_hinh = os.path.join(KHO, '_DAU-NAO', 'cau-hinh.json')
        self.giu = doc_byte(self.cau_hinh)
        self.addCleanup(self.tra_tep, self.cau_hinh, self.giu)
        cu = srv.TT_FILE
        srv.TT_FILE = os.path.join(tempfile.mkdtemp(dir=TMP), 'trang-thai.json')
        self.addCleanup(dat, 'TT_FILE', cu)
        self.addCleanup(srv.TT_RIENG.clear)
        self.viet_so({'v': 1, 'nguon': [nguon('An', MA_AN, gmail='an.nhan.su@gmail.com'), nguon('Binh', MA_BINH)], 'ghim': {}})

    @staticmethod
    def tra_tep(p, cu):
        if cu is None:
            if os.path.isfile(p):
                os.remove(p)
        else:
            with open(p, 'wb') as f:
                f.write(cu)

    def viet_so(self, j):
        with open(self.so_p, 'w', encoding='utf-8') as f:
            f.write(j if isinstance(j, str) else json.dumps(j, ensure_ascii=False))

    def cau(self, **doi):
        c = json.loads(self.giu.decode('utf-8-sig')) if self.giu else {}
        for k in ('drive_chi_ban', 'drive_ban'):
            c.pop(k, None)
        c.update(doi)
        with open(self.cau_hinh, 'w', encoding='utf-8') as f:
            json.dump(c, f, ensure_ascii=False)

    def ghi(self):
        srv.TT.update(khoa='', luc=0)
        srv.TT_RIENG.clear()
        srv.tt_ghi()
        r = {}
        for b, d in self.hop.items():
            with open(os.path.join(d, 'ban-nay.json'), encoding='utf-8') as f:
                r[b] = json.load(f)
        return r

    def test_ban_trong_tran_co_khoa_ban_khac_khong(self):
        self.cau(drive_chi_ban=['An'])
        r = self.ghi()
        self.assertEqual(r['An']['thu_muc_drive'], {'ma': MA_AN, 'ten': 'An'})
        self.assertNotIn('thu_muc_drive', r['Binh'])                                     # có dòng ĐỦ trong bảng mà ngoài trần: không có khoá
        chu = json.dumps(r['An'], ensure_ascii=False)
        self.assertNotIn(MA_BINH, chu)                                                    # không lộ mã thư mục của bàn khác
        self.assertNotIn('@gmail', chu)                                                   # không có Gmail
        self.assertNotIn(MA_AN, json.dumps(r['Binh'], ensure_ascii=False))
        for k in ('v', 'ten', 'luc', 'files', 'devices', 'agents', 'skills', 'drive'):     # khoá cũ vẫn còn đủ
            self.assertIn(k, r['An'])

    def test_tran_la_mot_chuoi(self):
        self.cau(drive_chi_ban='An')                                                      # chuỗi đơn: như danh sách một bàn (luật của phòng Drive)
        r = self.ghi()
        self.assertEqual(r['An'].get('thu_muc_drive'), {'ma': MA_AN, 'ten': 'An'})
        self.assertNotIn('thu_muc_drive', r['Binh'])

    def test_tran_rong_thi_moi_ban_co_ma_cua_minh(self):
        self.cau(drive_chi_ban=[])
        r = self.ghi()
        self.assertEqual((r['An'].get('thu_muc_drive'), r['Binh'].get('thu_muc_drive')), ({'ma': MA_AN, 'ten': 'An'}, {'ma': MA_BINH, 'ten': 'Binh'}))

    def test_tran_sai_kieu_hay_sai_luat_thi_khong_ban_nao(self):
        for tran in (5, {'An': 1}, True, ['An/*'], ['An.'], ['An', 'a/b']):
            self.cau(drive_chi_ban=tran)
            r = self.ghi()
            self.assertNotIn('thu_muc_drive', r['An'], tran)
            self.assertNotIn('thu_muc_drive', r['Binh'], tran)

    def test_anh_xa_drive_ban_trong_cau_hinh(self):
        self.viet_so({'v': 1, 'nguon': [nguon('NhanvienD Anh', MA_NVD)], 'ghim': {}})
        self.cau(drive_chi_ban=['NhanvienD Anh'], drive_ban={'NhanvienD Anh': 'Binh'})
        r = self.ghi()
        self.assertEqual(r['Binh'].get('thu_muc_drive'), {'ma': MA_NVD, 'ten': 'NhanvienD Anh'})
        self.assertNotIn('thu_muc_drive', r['An'])

    def test_so_hong_hay_chua_co_thi_khong_ghi_khoa(self):
        self.cau(drive_chi_ban=['An'])
        loi = []
        cu = mc.ban.logerr
        mc.ban.logerr = lambda *a, **k: loi.append(sys.exc_info()[1])
        self.addCleanup(setattr, mc.ban, 'logerr', cu)
        self.viet_so('{không phải json')
        r = self.ghi()
        self.assertNotIn('thu_muc_drive', r['An'])
        self.assertTrue(loi)                                                              # sổ hỏng: ghi nhật ký lỗi
        self.assertIn('hỏng', str(loi[0]))                                                # chữ rõ (review gộp B22-1 NÊN SỬA 7), không "lỗi không rõ"
        os.remove(self.so_p)
        del loi[:]
        r = self.ghi()
        self.assertNotIn('thu_muc_drive', r['An'])                                        # chưa có sổ (chưa dùng Drive): không có khoá, không phải lỗi
        self.assertFalse(loi)

    def test_so_khong_mo_duoc_thi_giu_lan_doc_gan_nhat(self):
        """NS1 review W1: phòng Drive ghi sổ bằng tệp tạm rồi os.replace; trên Windows lúc đó mở sổ có thể gặp PermissionError. Tệp không mở được
        thì giữ lần đọc được gần nhất (như ngan_xem), không để khoá biến mất một nhịp; mở được mà không phải JSON thì vẫn bỏ khoá (bài trên)."""
        import builtins
        self.cau(drive_chi_ban=['An'])
        loi, chan = [], [False]
        cu = mc.ban.logerr
        mc.ban.logerr = lambda *a, **k: loi.append(1)
        self.addCleanup(setattr, mc.ban, 'logerr', cu)

        def mo(p, *a, **k):
            if chan[0] and os.path.normcase(os.path.abspath(str(p))) == os.path.normcase(os.path.abspath(self.so_p)):
                raise PermissionError(13, 'tệp đang bị thay')
            return builtins.open(p, *a, **k)
        from thienkhu import ghi_an_toan as gat      # sổ đọc qua ghi_an_toan.doc_json (B22): chặn mở tệp ở đó
        gat.open = mo
        self.addCleanup(lambda: vars(gat).pop('open', None))
        self.assertEqual(self.ghi()['An'].get('thu_muc_drive'), {'ma': MA_AN, 'ten': 'An'})
        chan[0] = True
        self.assertEqual(self.ghi()['An'].get('thu_muc_drive'), {'ma': MA_AN, 'ten': 'An'})     # đang bị thay: giữ lần đọc trước
        self.assertFalse(loi)
        chan[0] = False
        os.remove(self.so_p)
        self.assertNotIn('thu_muc_drive', self.ghi()['An'])                                     # sổ không còn: bỏ lần đọc trước
        self.viet_so({'v': 1, 'nguon': [nguon('An', MA_AN)], 'ghim': {}})
        chan[0] = True
        self.assertNotIn('thu_muc_drive', self.ghi()['An'])                                     # chưa đọc được lần nào: không có khoá

    def test_may_chu_khong_sua_so(self):
        self.cau(drive_chi_ban=['An'])
        truoc = doc_byte(self.so_p)
        self.ghi()
        self.assertEqual(doc_byte(self.so_p), truoc)


class ThuMucDriveVanDe(unittest.TestCase):
    """Các mã vấn đề Drive Bàn Việc kể trong may-nay.json (van_de) thành dòng Cần để ý, đúng lời của contracts/ma-van-de.md."""

    LOI = {
        'drive-can-quan-tri': ('chưa cài được Google Drive vì cần quyền quản trị máy',
                               'Nhờ người có quyền quản trị máy đó bấm Có khi Bàn Việc cài Google Drive.'),
        'drive-tai-hong': ('chưa tải được bộ cài Google Drive', 'Thường do mạng máy đó; nhờ người đó bấm Thử lại khi có mạng.'),
        'drive-bo-cai-hong': ('bộ cài Google Drive tải về không có chữ ký của Google hay cài lỗi',
                              'Đáng ngờ nếu lặp lại: kiểm máy đó có phần mềm lạ không; cài tay từ trang của Google.'),
        'drive-chua-thay-ban': ('Google Drive trên máy đó chưa có thư mục bàn (quá một ngày)',
                                'Nhờ người đó thêm lối tắt thư mục bàn, hay kiểm Drive for desktop đăng nhập đúng Gmail công ty cấp.'),
        # contracts/lo-drive-loi-tat.md mục 2 (spec 021): lối tắt đặt nhầm trong thư mục bàn
        'drive-loi-tat-lap': ('thư mục bàn trên Drive có lối tắt đặt nhầm bên trong, máy đó mở thư mục bị lặp vòng',
                              'Mở thư mục bàn trên Drive bằng tài khoản mẹ, xem ngay trong thư mục bàn và ba ngăn, tìm mục mang tên bàn. '
                              'Lối tắt có biểu tượng kèm mũi tên nhỏ ở góc: chỉ Chuyển vào thùng rác lối tắt đó, không xoá thư mục thật. '
                              'Là tệp hay thư mục thật thì nhờ người đó đổi tên, không xoá.'),
    }

    def test_ban_tin_sau_khong_con_ma_thi_dong_tu_het(self):
        """Quickstart ca 34 (SC-003): bản tin kế tiếp của cùng bàn không còn drive-loi-tat-lap thì dòng Cần để ý tự hết."""
        hop = tempfile.mkdtemp(dir=TMP)
        p = os.path.join(hop, 'may-nay.json')

        def dong(van_de):
            with open(p, 'w', encoding='utf-8') as f:
                json.dump({'v': 1, 'phien_ban': 68, 'may': 'MAY-AN', 'thay': True, 'van_de': van_de}, f)
            now = time.time()
            u = {'name': 'An', 'last': now, 'files': 1, 'agents': [], 'may_nay_luc': now, 'may_nay': hop_thu.may_nay(hop, now)}
            return [w['ma'] for w in mien.can_de_y(trang_goc(staff_base=[u]), now, lambda t: 0, True, (50, 100))]

        self.assertIn('van-de-drive-loi-tat-lap-An', dong([{'ma': 'drive-loi-tat-lap', 'so': 1}]))
        self.assertNotIn('van-de-drive-loi-tat-lap-An', dong([]))

    def test_hop_thu_nhan_loi_tat_lap_thanh_mot_dong(self):
        """Quickstart ca 26: may-nay.json chỉ kể drive-loi-tat-lap ra đúng một dòng Cần để ý; máy chủ cũ bỏ mã lạ, không lỗi."""
        hop = tempfile.mkdtemp(dir=TMP)
        with open(os.path.join(hop, 'may-nay.json'), 'w', encoding='utf-8') as f:
            json.dump({'v': 1, 'phien_ban': 68, 'may': 'MAY-AN', 'thay': True, 'van_de': [{'ma': 'drive-loi-tat-lap', 'so': 1}]}, f)
        now = time.time()
        mn = hop_thu.may_nay(hop, now)
        self.assertEqual(mn['van_de'], [{'ma': 'drive-loi-tat-lap', 'so': 1}])
        u = {'name': 'An', 'last': now, 'files': 1, 'agents': [], 'may_nay_luc': now, 'may_nay': mn}
        W = [w for w in mien.can_de_y(trang_goc(staff_base=[u]), now, lambda t: 0, True, (50, 100)) if w['ma'].startswith('van-de-')]
        loi, goi_y = self.LOI['drive-loi-tat-lap']
        self.assertEqual([(w['ma'], w['text'], w['goi_y'], w['ai']) for w in W],
                         [('van-de-drive-loi-tat-lap-An', 'Bàn An: %s.' % loi, goi_y, 'An')])

    def test_loi_dung_hop_dong(self):
        for ma, loi in self.LOI.items():
            self.assertEqual(mien.VAN_DE.get(ma), loi, ma)
        self.assertIs(hop_thu.VAN_DE, mien.VAN_DE)

    def test_may_nay_nhan_ma_moi_chi_ma_va_so(self):
        hop = tempfile.mkdtemp(dir=TMP)
        with open(os.path.join(hop, 'may-nay.json'), 'w', encoding='utf-8') as f:
            json.dump({'v': 1, 'phien_ban': 63, 'may': 'MAY-AN', 'thay': True,
                       'van_de': [{'ma': m, 'so': 1, 'duong': 'C:\\Users\\an\\Google Drive', 'ma_thu_muc': MA_AN} for m in self.LOI]}, f)
        self.assertEqual(hop_thu.may_nay(hop, time.time())['van_de'], [{'ma': m, 'so': 1} for m in self.LOI])

    def test_thanh_dong_can_de_y(self):
        now = time.time()
        u = {'name': 'An', 'last': now, 'files': 1, 'agents': [], 'may_nay_luc': now,
             'may_nay': {'may': 'MAY-AN', 'ban': 63, 'thay': True, 'luc': now, 'van_de': [{'ma': m, 'so': 1} for m in self.LOI]}}
        W = {w['ma']: w for w in mien.can_de_y(trang_goc(staff_base=[u]), now, lambda t: 0, True, (50, 100))}
        for ma, (loi, goi_y) in self.LOI.items():
            w = W.get('van-de-%s-An' % ma)
            self.assertIsNotNone(w, ma)
            self.assertEqual((w['text'], w['goi_y'], w['ai']), ('Bàn An: %s.' % loi, goi_y, 'An'))
