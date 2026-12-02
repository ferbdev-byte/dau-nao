# -*- coding: utf-8 -*-
"""Bộ chuyển sổ phát hành của B26 (van-phong/thienkhu/so_phat_hanh.py): sổ lượt thử, sổ riêng bản đang phát hành, chỗ giữ bản đang thử,
và phần hộp thư hop_thu dùng cho bàn thử (specs/026-b26-phat-hanh-thu-theo-ban data-model mục 1-3, contracts mục 2-3).
Mọi bài dùng kho tạm riêng trong thư mục tạm của khung; không trỏ vào C:\\Kho thật."""
import subprocess

from khung import *  # noqa: F401,F403
from thienkhu import so_phat_hanh as sph  # noqa: E402

H = 'c' * 64


def bam_b(b):
    return hashlib.sha256(b).hexdigest()


def luot_mau(tt='dang-thu', **kw):
    d = mien.luot_thu_moi(64, 'abcdef1', H, 100, 'Cuong', 1000.0)
    d.update(tt=tt, **kw)
    return d


class _Kho:
    """Kho tạm: _DAU-NAO\\Nhat-ky, Chung\\Claude\\tram với Tram.exe và phiếu bản 64."""

    def setUp(self):
        self.kho = os.path.join(tempfile.mkdtemp(dir=TMP), 'Kho')
        self.nk = os.path.join(self.kho, '_DAU-NAO', 'Nhat-ky')
        self.d = os.path.join(self.kho, 'Chung', 'Claude', 'tram')
        os.makedirs(self.nk)
        os.makedirs(self.d)
        self.dat_chung(b'exe ban 64')

    def dat_chung(self, b, ban=64, sha=None):
        with open(os.path.join(self.d, 'Tram.exe'), 'wb') as f:
            f.write(b)
        viet(os.path.join(self.d, 'phien-ban.json'), json.dumps({'sha256': sha or bam_b(b), 'size': len(b), 'luc': 1.0, 'phien_ban': ban}))

    def tep_nk(self):
        return sorted(os.listdir(self.nk))

    def byte(self, p):
        with open(p, 'rb') as f:
            return f.read()


class SoLuotThu(_Kho, unittest.TestCase):

    def test_ghi_doc_qua_ghi_an_toan(self):
        self.assertEqual(sph.doc_luot(self.kho), ({}, 'mac_dinh'))
        self.assertEqual(sph.doc_luot_may_chu(self.kho), ({}, 'mac_dinh'))
        l = luot_mau()
        moi, nguon = sph.sua_luot(self.kho, lambda d: l)
        self.assertEqual((moi, nguon), (l, 'mac_dinh'))
        self.assertEqual(sph.duong_luot(self.kho), os.path.join(self.nk, 'luot-thu.json'))
        self.assertEqual(sph.doc_luot(self.kho), (l, 'chinh'))
        sph.sua_luot(self.kho, lambda d: dict(d, on=600.0))
        self.assertTrue(os.path.exists(sph.duong_luot(self.kho) + '.bak'))      # bak=True: bản trước thành .bak
        self.assertEqual(sph.doc_luot_may_chu(self.kho)[0]['on'], 600.0)
        self.assertEqual(sph.sua_luot(self.kho, lambda d: None)[0]['on'], 600.0)   # fn trả None: không ghi gì

    def test_sai_mot_truong_thi_hong(self):
        for k, v in (('tt', 'la'), ('sha256', 'x'), ('ban_thu', '..'), ('on', 'mot'), ('v', 2)):
            viet(sph.duong_luot(self.kho), json.dumps(dict(luot_mau(), **{k: v})))
            self.assertEqual(sph.doc_luot(self.kho)[1], 'hong', k)

    def test_doc_luot_khong_bao_gio_ghi_ke_ca_lay_bak(self):
        """Tiến trình con chỉ đọc (CHK025): bản chính hỏng thì trả hỏng, không lấy .bak, không chép bản hỏng, không tệp mới."""
        sph.sua_luot(self.kho, lambda d: luot_mau())
        sph.sua_luot(self.kho, lambda d: luot_mau(on=5.0))
        p = sph.duong_luot(self.kho)
        viet(p, '{hong')
        truoc = (self.tep_nk(), self.byte(p))
        self.assertEqual(sph.doc_luot(self.kho), (None, 'hong'))
        self.assertEqual((self.tep_nk(), self.byte(p)), truoc)
        d, nguon = sph.doc_luot_may_chu(self.kho)                               # máy chủ: lấy .bak
        self.assertEqual((d['on'], nguon), (0, 'bak'))

    def test_so_hong_khong_bak_thi_sua_luot_khong_ghi(self):
        viet(sph.duong_luot(self.kho), '[]')
        moi, nguon = sph.sua_luot(self.kho, lambda d: luot_mau())
        self.assertEqual((moi, nguon), (None, 'hong'))
        self.assertEqual(sph.doc_luot_may_chu(self.kho)[1], 'hong')

    def test_doc_dang_mo_kieu_tien_trinh_con_khong_doi_so(self):
        """Nạp mới bộ chuyển trong một tiến trình Python khác, chỉ doc_luot: byte sổ y nguyên, không .bak mới, không đối chiếu."""
        sph.sua_luot(self.kho, lambda d: luot_mau('dang-mo'))
        p = sph.duong_luot(self.kho)
        truoc = (self.tep_nk(), self.byte(p))
        ma = ('import sys; sys.path.insert(0, sys.argv[1]); from thienkhu import so_phat_hanh as s; '
              'd, n = s.doc_luot(sys.argv[2]); print(d["tt"], n)')
        r = subprocess.run([sys.executable, '-c', ma, HERE, self.kho], capture_output=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.decode().split(), ['dang-mo', 'chinh'])
        self.assertEqual((self.tep_nk(), self.byte(p)), truoc)

    def test_doi_chieu_dang_mo_chi_khi_goi_ro(self):
        l = luot_mau('dang-mo', sha256=bam_b(b'exe ban 64'), size=10, ly_do='lenh-mo')
        sph.sua_luot(self.kho, lambda d: l)
        sph._MO['tai_cho'] = True                                               # lượt mở đang chạy tại chỗ: bỏ qua
        try:
            self.assertIsNone(sph.doi_chieu_dang_mo(self.kho))
        finally:
            sph._MO['tai_cho'] = False
        self.assertEqual(sph.doc_luot(self.kho)[0]['tt'], 'dang-mo')
        self.assertFalse(os.path.exists(sph.duong_so(self.kho)))
        self.assertEqual(sph.doi_chieu_dang_mo(self.kho), 'da-mo')              # phiếu Chung = N, băm khớp: ghi bù sổ riêng nguồn mo
        so, _ = sph.doc_so(self.kho)
        self.assertEqual((so['phien_ban'], so['sha256'], so['nguon']), (64, l['sha256'], 'mo'))
        self.assertEqual(sph.doc_luot(self.kho)[0]['tt'], 'da-mo')
        self.assertIsNone(sph.doi_chieu_dang_mo(self.kho))                      # không còn dang-mo: không làm gì
        sph.sua_luot(self.kho, lambda d: l)
        self.dat_chung(b'exe khac', ban=63)
        self.assertEqual(sph.doi_chieu_dang_mo(self.kho), 'dung-bam')
        self.assertEqual(sph.doc_luot(self.kho)[0]['ly_do'], 'mo-hong')


class SoRieng(_Kho, unittest.TestCase):

    def test_kiem_chung_nam_ket_qua(self):
        k = sph.kiem_chung
        self.assertEqual(k(self.kho)[0], 'nhan-lan-dau')
        self.assertEqual(k(self.kho, bam=False)[0], 'lech')                     # sổ vắng mà không băm: không nhận
        sph.ghi_so(self.kho, {'phien_ban': 64, 'sha256': bam_b(b'exe ban 64'), 'size': 10}, 'tu-dong')
        self.assertEqual(k(self.kho), ('khop', sph.doc_so(self.kho)[0]))
        self.assertEqual(k(self.kho, bam=False)[0], 'khop')
        self.dat_chung(b'exe khac!!', ban=64)                                   # cùng cỡ, khác nội dung, phiếu tự khớp
        self.assertEqual((k(self.kho)[0], k(self.kho, bam=False)[0]), ('lech', 'lech'))
        self.dat_chung(b'exe ban 64', sha=H)                                    # phiếu khác sổ
        self.assertEqual(k(self.kho, bam=False)[0], 'lech')
        self.dat_chung(b'exe ban 64')
        tep = os.path.join(self.kho, 'ban-chep.exe')
        viet(tep, 'khac')
        self.assertEqual(k(self.kho, tep=tep)[0], 'lech')                       # băm tệp được chỉ (bản chép), không băm Tram.exe của Chung
        self.assertEqual(k(self.kho, tep=os.path.join(self.kho, 'khong-co.exe'), chi_doc=True)[0], 'lech')   # không băm được: đóng, không khớp
        self.assertEqual(k(self.kho, bam=False)[0], 'khop')                     # chế độ không băm giữ nguyên
        os.remove(os.path.join(self.d, 'phien-ban.json'))
        self.assertEqual(k(self.kho)[0], 'khong-co-ban')
        self.dat_chung(b'exe ban 64')
        p = sph.duong_so(self.kho)
        if os.path.exists(p + '.bak'):
            os.remove(p + '.bak')
        viet(p, 'hong')
        self.assertEqual(k(self.kho)[0], 'so-hong')

    def test_nhan_lan_dau_tao_khong_de(self):
        self.assertEqual(sph.nhan_lan_dau(self.kho), 'nhan-lan-dau')
        so, nguon = sph.doc_so(self.kho)
        self.assertEqual((so['v'], so['phien_ban'], so['sha256'], so['size'], so['nguon'], nguon), (1, 64, bam_b(b'exe ban 64'), 10, 'nhan-lan-dau', 'chinh'))
        truoc = self.byte(sph.duong_so(self.kho))
        self.assertEqual(sph.nhan_lan_dau(self.kho), 'khop')
        self.dat_chung(b'exe ban 65', ban=65)
        self.assertEqual(sph.nhan_lan_dau(self.kho), 'lech')                     # sổ có rồi: không nhận lại, không đè
        self.assertEqual(self.byte(sph.duong_so(self.kho)), truoc)
        os.remove(sph.duong_so(self.kho))
        self.dat_chung(b'exe ban 65', sha=H)
        self.assertEqual(sph.nhan_lan_dau(self.kho), 'lech')                     # sổ vắng mà Tram.exe không khớp phiếu: không nhận
        self.assertFalse(os.path.exists(sph.duong_so(self.kho)))

    def test_cho_giu_theo_kho_va_bam(self):
        exe = os.path.join(self.kho, 'BanViec.exe')
        viet(exe, 'ban 65 vua dung')
        self.assertEqual(sph.cho_giu(self.kho), os.path.join(self.kho, '_DAU-NAO', 'app', 'build', 'ban-thu'))
        self.assertIsNone(sph.doc_giu(self.kho))
        ph = {'sha256': bam_b(b'ban 65 vua dung'), 'size': 15, 'luc': 2.0, 'phien_ban': 65, 'thay_doi': {}}
        self.assertEqual(sph.giu(self.kho, exe, ph), ph['sha256'])
        g = sph.doc_giu(self.kho)
        self.assertEqual((g['phien_ban'], g['sha256'], g['size']), (65, ph['sha256'], 15))
        self.assertEqual(sph.bam_tep(os.path.join(sph.cho_giu(self.kho), 'Tram.exe')), ph['sha256'])
        self.assertIsNone(sph.bam_tep(os.path.join(self.kho, 'khong-co')))


class HopThuBanThu(unittest.TestCase):
    """hop_thu.may_nay(cho_cu=True) giữ mọi giới hạn trừ tuổi tệp; hàm đọc bản vừa đặt trong _hop-thu\\cap-nhat."""

    def setUp(self):
        self.kho = os.path.join(tempfile.mkdtemp(dir=TMP), 'Kho')
        self.base = os.path.join(self.kho, 'Nhan-vien', 'Cuong', '_hop-thu')
        os.makedirs(self.base)

    def test_may_nay_cho_cu(self):
        p = os.path.join(self.base, 'may-nay.json')
        viet(p, json.dumps({'may': 'PC', 'phien_ban': 63, 'van_de': [{'ma': 'o-day'}, {'ma': 'la'}]}))
        now = time.time()
        os.utime(p, (now - 7200, now - 7200))
        self.assertIsNone(hop_thu.may_nay(self.base, now))
        cu = hop_thu.may_nay(self.base, now, cho_cu=True)
        self.assertEqual((cu['ban'], [x['ma'] for x in cu['van_de']]), (63, ['o-day']))
        viet(p, json.dumps({'phien_ban': 63, 'rac': 'x' * 9000}))
        os.utime(p, (now - 7200, now - 7200))
        self.assertIsNone(hop_thu.may_nay(self.base, now, cho_cu=True))          # trần 8000 byte vẫn giữ
        viet(p, json.dumps({'phien_ban': 63}))
        self.assertEqual(hop_thu.may_nay(self.base, time.time())['ban'], 63)

    def test_ban_vua_dat_trong_cap_nhat(self):
        self.assertIsNone(hop_thu.phieu_cap_nhat(self.kho, 'Cuong'))
        self.assertIsNone(hop_thu.bam_cap_nhat(self.kho, 'Cuong'))
        nguon = os.path.join(self.kho, 'giu')
        os.makedirs(nguon)
        b = b'exe ban 64'
        with open(os.path.join(nguon, 'Tram.exe'), 'wb') as f:
            f.write(b)
        ph = {'sha256': bam_b(b), 'size': len(b), 'luc': 1.0, 'phien_ban': 64}
        self.assertTrue(hop_thu.dat_ban_moi(self.kho, 'Cuong', nguon, ph))
        self.assertEqual(hop_thu.phieu_cap_nhat(self.kho, 'Cuong'), {'phien_ban': 64, 'sha256': bam_b(b)})
        self.assertEqual(hop_thu.bam_cap_nhat(self.kho, 'Cuong'), bam_b(b))


# ---------- cong-cu/thu_cap_nhat.py: chép Tram.exe của Chung ra trước, băm bản chép, chỉ chạy bản chép khớp sổ riêng (T012, CHK007, CHK044) ----------
import contextlib  # noqa: E402
import importlib.util  # noqa: E402
import io  # noqa: E402
import types  # noqa: E402


class _Dung(Exception):
    """Tiến trình giả dừng luồng thử ngay khi bản cũ được chạy: bài không bao giờ gọi tới Bàn Việc thật nào trên máy (cổng 8766)."""


class ThuCapNhat(_Kho, unittest.TestCase):

    def setUp(self):
        super().setUp()
        spec = importlib.util.spec_from_file_location('thu_cap_nhat_b26', os.path.join(GOC, 'cong-cu', 'thu_cap_nhat.py'))
        m = self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        m.REPO = tempfile.mkdtemp(dir=TMP)                                       # thư mục thử Cho-xoa\thu-cap-nhat nằm trong thư mục tạm
        m.ping, m._diet = (lambda: None), (lambda g: None)
        m.time = types.SimpleNamespace(sleep=lambda s: None, time=time.time)
        self.chay = []

        def popen(cmd, **k):
            self.chay.append((cmd[0], bam_b(self.byte(cmd[0]))))
            raise _Dung()
        m.subprocess = types.SimpleNamespace(Popen=popen, run=None)
        self.moi = os.path.join(m.REPO, 'BanViec-moi.exe')
        with open(self.moi, 'wb') as f:
            f.write(b'exe ban moi')
        sph.ghi_so(self.kho, hop_thu.ban_phat_hanh(self.d), 'phat-tay')         # sổ riêng khớp bản 64 của Chung

    def thu(self):
        ra = io.StringIO()
        with contextlib.redirect_stdout(ra):
            try:
                kq = self.m.thu(self.moi, self.kho)
            except _Dung:
                kq = 'da-chay'
        return kq, ra.getvalue()

    def test_tep_chung_cung_co_khac_noi_dung_thi_khong_chay(self):
        with open(os.path.join(self.d, 'Tram.exe'), 'wb') as f:
            f.write(b'exe ban 6X')                                               # cùng cỡ, khác nội dung, phiếu và sổ giữ nguyên
        kq, ra = self.thu()
        self.assertEqual((kq, self.chay), ((0, 1), []))
        self.assertIn('TRUOT Tram.exe trong Chung lệch mã băm với sổ của máy chủ: không chạy', ra)

    def test_ban_chep_khong_bam_duoc_thi_khong_chay(self):
        that = sph.bam_tep
        sph.bam_tep = lambda p: None                                             # mở hay đọc bản chép hỏng thoáng qua
        try:
            kq, ra = self.thu()
        finally:
            sph.bam_tep = that
        self.assertEqual((kq, self.chay), ((0, 1), []))
        self.assertIn('TRUOT Tram.exe trong Chung lệch mã băm với sổ của máy chủ: không chạy', ra)

    def test_khop_thi_chay_ban_chep_da_bam(self):
        kq, _ra = self.thu()
        self.assertEqual(kq, 'da-chay')
        self.assertEqual([h for _p, h in self.chay], [bam_b(b'exe ban 64')])
        self.assertTrue(self.chay[0][0].startswith(self.m.REPO))                # chạy bản chép, không chạy tệp trong Chung

    def test_tep_chung_bi_thay_ngay_sau_khi_chep_thi_tep_chay_van_la_ban_da_bam(self):
        nguon = os.path.join(self.d, 'Tram.exe')

        def chep(a, b):
            shutil.copyfile(a, b)
            if os.path.normcase(a) == os.path.normcase(nguon):
                with open(nguon, 'wb') as f:
                    f.write(b'exe ban 6Y')                                     # cùng cỡ: phiếu vẫn đọc được
        self.m.shutil = types.SimpleNamespace(copyfile=chep, rmtree=shutil.rmtree)
        kq, _ra = self.thu()
        self.assertEqual(kq, 'da-chay')
        self.assertEqual([h for _p, h in self.chay], [sph.doc_so(self.kho)[0]['sha256']])
        self.assertNotEqual(bam_b(self.byte(nguon)), self.chay[0][1])

    def test_so_vang_thi_khong_chay_khong_tao_tep_nao_trong_nhat_ky(self):
        for t in self.tep_nk():
            os.remove(os.path.join(self.nk, t))
        kq, ra = self.thu()
        self.assertEqual((kq, self.chay), ((0, 1), []))
        self.assertIn('chưa có sổ riêng của máy chủ', ra)
        self.assertEqual(self.tep_nk(), [])

    def test_so_hong_thi_khong_chay_chi_doc_so(self):
        for t in self.tep_nk():
            os.remove(os.path.join(self.nk, t))
        viet(sph.duong_so(self.kho), '{hong')
        kq, ra = self.thu()
        self.assertEqual((kq, self.chay), ((0, 1), []))
        self.assertIn('sổ riêng của máy chủ hỏng', ra)
        self.assertEqual(self.tep_nk(), ['ban-dang-phat.json'])                 # không chép bản hỏng, không lấy .bak

    def test_main_nhan_kho(self):
        for t in self.tep_nk():
            os.remove(os.path.join(self.nk, t))
        ra = io.StringIO()
        with contextlib.redirect_stdout(ra):
            ma = self.m.main([self.moi, '--kho', self.kho])
        self.assertEqual((ma, self.chay), (1, []))
        self.assertIn('chưa có sổ riêng của máy chủ', ra.getvalue())
