# -*- coding: utf-8 -*-
"""Một khoá thay hai (specs 015, phần B): bàn có tên rõ trong drive_chi_ban tự có giao_dien "moi" trong ban-nay.json, trừ bàn kế toán và
bàn bị giao_dien_moi ghi rõ tắt. giao_dien_moi dạng danh sách giữ nguyên nghĩa cũ; dạng đối tượng {"<bàn>": true | false} là phần thêm.

Bảng ca: contracts/cau-hinh-giao-dien.md. Quy tắc thuần: drive_nhac.giao_dien_moi_cho(cau_hinh, tran, ke_toan) (data-model.md mục 4).
Chạy cùng mọi kiểm thử khác: python van-phong/test_server.py (hay chỉ file này: python van-phong/test_server.py test_giao_dien_mot_khoa)."""
import unicodedata

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu import drive_nhac


def nfc(x):
    return unicodedata.normalize('NFC', x)


def nfd(x):
    return unicodedata.normalize('NFD', x)


class GiaoDienMotKhoaQuyTac(unittest.TestCase):
    """drive_nhac.giao_dien_moi_cho(cau_hinh, tran, ke_toan) -> tập tên bàn (NFC) có cờ giao_dien "moi".
    cau_hinh: giá trị giao_dien_moi của cau-hinh.json. tran: kết quả _chi_ban_cau_hinh() của phòng Drive ([] không giới hạn, None hỏng).
    ke_toan: tập tên bàn kế toán, None khi không biết được (lỗi đọc tài khoản)."""

    def gd(self, cau_hinh, tran, ke_toan=()):
        return drive_nhac.giao_dien_moi_cho(cau_hinh, tran, set(ke_toan) if ke_toan is not None else None)

    def test_ban_trong_tran_co_co(self):
        self.assertEqual(self.gd(None, ['An']), {'An'})
        self.assertEqual(self.gd(None, ['An', 'NhanvienD']), {'An', 'NhanvienD'})

    def test_ban_ngoai_tran_khong_co(self):
        self.assertNotIn('Binh', self.gd(None, ['An']))

    def test_ghi_ro_tat_thang_tran(self):
        self.assertEqual(self.gd({'An': False}, ['An']), set())
        self.assertEqual(self.gd({'An': False}, ['An', 'NhanvienD']), {'NhanvienD'})

    def test_gia_tri_la_bo_qua(self):
        self.assertEqual(self.gd({'An': 'khong'}, ['An']), {'An'})                        # giá trị lạ: không phải tắt, trần vẫn bật
        self.assertEqual(self.gd({'An': 'khong', 'Binh': None, 'NhanvienD': 1, 'Mai': 0, 'Hoa': [True]}, []), set())   # và cũng không phải bật
        self.assertEqual(self.gd({'An': 0}, ['An']), {'An'})                              # 0 không phải false

    def test_ban_ke_toan_khong_bat_nho_tran(self):
        self.assertEqual(self.gd(None, ['KeToan1'], {'KeToan1'}), set())
        self.assertEqual(self.gd(None, ['KeToan1', 'An'], {'KeToan1'}), {'An'})

    def test_ban_ke_toan_co_ten_trong_danh_sach_thi_nhu_cu(self):
        self.assertEqual(self.gd(['KeToan1'], ['KeToan1'], {'KeToan1'}), {'KeToan1'})
        self.assertEqual(self.gd(['KeToan1'], [], {'KeToan1'}), {'KeToan1'})
        self.assertEqual(self.gd({'KeToan1': True}, ['KeToan1'], {'KeToan1'}), {'KeToan1'})

    def test_tran_rong_vang_hay_hong_khong_bat_them(self):
        for tran in ([], None, 5, 'An', {'An': 1}):
            self.assertEqual(self.gd(None, tran), set(), repr(tran))
            self.assertEqual(self.gd(['Binh'], tran), {'Binh'}, repr(tran))               # bàn có tên trong giao_dien_moi vẫn bật như cũ

    def test_dang_cu_khong_doi_nghia(self):
        self.assertEqual(self.gd(['Binh'], []), {'Binh'})
        self.assertEqual(self.gd(['Binh'], ['An']), {'An', 'Binh'})                       # bàn ngoài trần vẫn bật nhờ danh sách
        self.assertEqual(self.gd(['An', 5, None, ''], []), {'An'})                        # phần tử không phải tên thì bỏ
        for hong in (None, 5, 'Binh', True, [], {}):
            self.assertEqual(self.gd(hong, []), set(), repr(hong))                        # như cũ: không phải danh sách hay đối tượng thì rỗng

    def test_dang_doi_tuong_bat(self):
        self.assertEqual(self.gd({'Binh': True}, None), {'Binh'})
        self.assertEqual(self.gd({'Binh': True, 'An': False}, ['An']), {'Binh'})

    def test_khong_biet_ban_ke_toan_thi_khong_bat_nho_tran(self):
        self.assertEqual(self.gd(None, ['An'], None), set())
        self.assertEqual(self.gd(['Binh'], ['An'], None), {'Binh'})                       # danh sách rõ vẫn như cũ
        self.assertEqual(self.gd({'Binh': True}, ['An'], None), {'Binh'})

    def test_ten_so_theo_nfc(self):
        self.assertEqual(self.gd(None, [nfc('Hà')]), {nfc('Hà')})
        self.assertEqual(self.gd([nfd('Bình')], []), {nfc('Bình')})                       # tên trong danh sách viết NFD: trả về NFC
        self.assertEqual(self.gd({nfd('Bình'): True}, []), {nfc('Bình')})
        self.assertEqual(self.gd(None, [nfd('Hà')]), {nfc('Hà')})

    def test_ban_ke_toan_viet_nfd_van_bi_tru(self):
        """analyze L4: tập bàn kế toán lấy từ tên thư mục, có thể viết NFD; trần đã chuẩn hoá NFC."""
        self.assertEqual(self.gd(None, [nfc('Kế Toán')], {nfd('Kế Toán')}), set())
        self.assertEqual(self.gd(None, [nfd('Kế Toán')], {nfc('Kế Toán')}), set())

    def test_khoa_tat_viet_nfd_van_tat(self):
        """analyze L4: khoá {"X": false} viết NFD vẫn tắt bàn X viết NFC."""
        self.assertEqual(self.gd({nfd('Hà'): False}, [nfc('Hà')]), set())
        self.assertEqual(self.gd({nfc('Hà'): False}, [nfd('Hà')]), set())

    def test_tran_doc_dung_luat_phong_drive(self):
        """Trần đưa vào quy tắc thuần là kết quả _chi_ban_cau_hinh(): chuỗi đơn thành danh sách một tên, tên sai luật thì None."""
        from thienkhu.phong.drive import TaiLieuDrive
        for v, mong in (('An', {'An'}), (['An'], {'An'}), ([], set()), (5, set()), (['a/b'], set()), (['An', 'a/b'], set())):
            tl = TaiLieuDrive.__new__(TaiLieuDrive)
            tl.chi_ban, tl.bao_loi = (lambda v=v: v), (lambda *a, **k: None)
            self.assertEqual(self.gd(None, tl._chi_ban_cau_hinh()), mong, repr(v))


class GiaoDienMotKhoaBanNay(unittest.TestCase):
    """srv.tt_ghi() ghi khoá giao_dien của ban-nay.json theo drive_chi_ban và giao_dien_moi của cau-hinh.json tạm (khuôn
    tests/test_drive.py test_ban_nay_json_co_phan_drive_va_co_giao_dien_moi). Khoá giao_dien không đổi dạng: "moi" hay vắng."""

    def setUp(self):
        self.hop = {b: os.path.join(KHO, 'Nhan-vien', b, hop_thu.TEN) for b in ('An', 'Binh')}
        for d in self.hop.values():
            os.makedirs(d, exist_ok=True)
        self.cau_hinh = os.path.join(KHO, '_DAU-NAO', 'cau-hinh.json')
        self.giu = open(self.cau_hinh, 'rb').read() if os.path.isfile(self.cau_hinh) else None
        self.addCleanup(self.tra_cau_hinh)
        cu = srv.TT_FILE
        srv.TT_FILE = os.path.join(tempfile.mkdtemp(dir=TMP), 'trang-thai.json')
        self.addCleanup(dat, 'TT_FILE', cu)
        self.addCleanup(srv.TT_RIENG.clear)
        self.them = []                                     # bàn thêm vào bản chụp của lượt ghi (thư mục tạo riêng cho bài)

    def tra_cau_hinh(self):
        if self.giu is None:
            if os.path.isfile(self.cau_hinh):
                os.remove(self.cau_hinh)
        else:
            with open(self.cau_hinh, 'wb') as f:
                f.write(self.giu)

    def cau(self, **doi):
        c = json.loads(self.giu.decode('utf-8-sig')) if self.giu else {}
        for k in ('drive_chi_ban', 'giao_dien_moi'):
            c.pop(k, None)
        c.update(doi)
        with open(self.cau_hinh, 'w', encoding='utf-8') as f:
            json.dump(c, f, ensure_ascii=False)

    def them_ban(self, ten):
        """Một bàn có thư mục và hộp thư riêng trong kho tạm (tên có thể viết NFD), có mặt trong bản chụp của lượt ghi."""
        goc = os.path.join(KHO, 'Nhan-vien', ten)
        os.makedirs(os.path.join(goc, hop_thu.TEN))
        self.addCleanup(shutil.rmtree, goc, True)
        self.hop[ten] = os.path.join(goc, hop_thu.TEN)
        if not self.them:
            cu = mc.web.snapshot

            def chup(since):
                s = cu(since)
                s['staff'] = list(s.get('staff') or []) + [{'name': t} for t in self.them]
                return s
            mc.web.snapshot = chup
            self.addCleanup(setattr, mc.web, 'snapshot', cu)
        self.them.append(ten)

    def ke_toan(self, ham):
        cu = mc.so_sach.ban_ke_toan
        mc.so_sach.ban_ke_toan = ham
        self.addCleanup(setattr, mc.so_sach, 'ban_ke_toan', cu)

    def ghi(self):
        srv.TT.update(khoa='', luc=0)
        srv.TT_RIENG.clear()
        srv.tt_ghi()
        r = {}
        for b, d in self.hop.items():
            with open(os.path.join(d, 'ban-nay.json'), encoding='utf-8') as f:
                r[b] = json.load(f)
        return r

    def co(self, r):
        """Các bàn có cờ; khoá giao_dien chỉ có một giá trị là "moi"."""
        for b, x in r.items():
            self.assertIn(x.get('giao_dien', 'moi'), ('moi',), b)
        return {b for b, x in r.items() if 'giao_dien' in x}

    def test_chi_co_drive_chi_ban(self):
        self.cau(drive_chi_ban=['An'])
        self.assertEqual(self.co(self.ghi()), {'An'})

    def test_drive_chi_ban_la_chuoi_don(self):
        self.cau(drive_chi_ban='An')
        self.assertEqual(self.co(self.ghi()), {'An'})

    def test_ghi_ro_tat(self):
        self.cau(drive_chi_ban=['An'], giao_dien_moi={'An': False})
        self.assertEqual(self.co(self.ghi()), set())

    def test_gia_tri_la_bo_qua(self):
        self.cau(drive_chi_ban=['An'], giao_dien_moi={'An': 'khong'})
        self.assertEqual(self.co(self.ghi()), {'An'})

    def test_dang_doi_tuong_bat(self):
        self.cau(giao_dien_moi={'Binh': True})
        self.assertEqual(self.co(self.ghi()), {'Binh'})

    def test_dang_cu_khong_doi_nghia(self):
        self.cau(drive_chi_ban=[], giao_dien_moi=['Binh'])
        self.assertEqual(self.co(self.ghi()), {'Binh'})
        self.cau(giao_dien_moi=['An'])
        self.assertEqual(self.co(self.ghi()), {'An'})

    def test_tran_rong_vang_hay_hong_khong_bat_them(self):
        for doi in ({'drive_chi_ban': []}, {}, {'drive_chi_ban': 5}, {'drive_chi_ban': ['a/b']}, {'drive_chi_ban': ['An', 'a/b']}):
            self.cau(**doi)
            self.assertEqual(self.co(self.ghi()), set(), doi)

    def test_ban_ke_toan_khong_bat_nho_tran(self):
        """Bàn kế toán là bàn có tài khoản Bàn Việc quyền ke-toan (so_sach.ban_ke_toan); tài khoản tạo thật trong kho tạm."""
        p = tai_khoan.ghi(KHO, 'An', tai_khoan.soan('An', 'mat-khau-mau-1', ['ke-toan'], time.time()))
        self.addCleanup(os.remove, p)
        self.assertIn('An', mc.so_sach.ban_ke_toan())
        self.cau(drive_chi_ban=['An', 'Binh'])
        self.assertEqual(self.co(self.ghi()), {'Binh'})
        self.cau(drive_chi_ban=['An'], giao_dien_moi=['An'])                              # có tên trong danh sách: như cũ
        self.assertEqual(self.co(self.ghi()), {'An'})

    def test_khong_biet_ban_ke_toan_thi_khong_bat_nho_tran(self):
        def hong():
            raise OSError('không đọc được tài khoản')
        self.ke_toan(hong)
        loi = []
        cu = mc.ban.logerr
        mc.ban.logerr = lambda *a, **k: loi.append(1)
        self.addCleanup(setattr, mc.ban, 'logerr', cu)
        self.cau(drive_chi_ban=['An'], giao_dien_moi=['Binh'])
        self.assertEqual(self.co(self.ghi()), {'Binh'})                                   # An không bật nhờ trần; Binh vẫn bật như cũ
        self.assertTrue(loi)                                                              # lỗi được ghi nhật ký

    def test_thu_muc_ban_viet_nfd(self):
        self.them_ban(nfd('Hà'))
        self.cau(drive_chi_ban=[nfc('Hà')])
        self.assertEqual(self.co(self.ghi()), {nfd('Hà')})

    def test_khoa_tat_viet_nfd(self):
        self.them_ban(nfd('Hà'))
        self.cau(drive_chi_ban=[nfc('Hà')], giao_dien_moi={nfd('Hà'): False})
        self.assertEqual(self.co(self.ghi()), set())

    def test_ban_ke_toan_viet_nfd_van_bi_tru(self):
        self.them_ban(nfd('Kế Toán'))
        self.ke_toan(lambda: [nfd('Kế Toán')])                                            # tên thư mục bàn kế toán, chưa chuẩn hoá
        self.cau(drive_chi_ban=[nfc('Kế Toán'), 'An'])
        self.assertEqual(self.co(self.ghi()), {'An'})
