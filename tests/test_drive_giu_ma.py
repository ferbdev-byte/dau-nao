# -*- coding: utf-8 -*-
"""Bảng mã Drive (_ma.json) giữ mã của file chưa rút: Drive trả về rỗng, rút dừng chờ người điều hành, hay lượt chép hỏng thì file còn ở kho vẫn
giữ mã của nó (lấy theo link, ba ngăn của bàn, mốc nhắc không mất). Khoá giu_ma của _so.json để dòng "mất N file" không cộng dồn qua các lượt.

Drive giả là hai hàm nhỏ của tệp này: chay_ra trả danh sách JSON đặt sẵn cho từng lượt, chay trả mã đặt sẵn và không chép gì; file ở kho do bài tự đặt.
Chạy riêng: python van-phong/test_server.py test_drive_giu_ma"""
from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu import drive_nhac, phien_ban  # noqa: E402

CHON = {'ten': 'Cong ty/02_BaoCao_DaDuyet', 'duong': 'Cong ty/02_BaoCao_DaDuyet', 'noi': 'toi', 'dich': '02_BaoCao_DaDuyet'}       # thư mục đã chọn
BAN = {'ten': '01_LamViec_NhanSu/An', 'duong': '', 'noi': 'ma', 'dich': '01_LamViec_NhanSu', 'con': 'An', 'folder_id': 'dirAn0123456789ab'}  # thư mục bàn theo mã
KHAC = {'ten': 'Cong ty/Hop dong', 'duong': 'Cong ty/Hop dong', 'noi': 'toi', 'dich': 'Hop dong'}
F, G, H, K = 'Fbaogia00001', 'Gmoi0000001', 'Hhopdong001', 'Khopdong002'
CHO = '2_ChoDuyet/HD_KhachA_2026-11-20.docx'


def _khoa(ng):
    return ng.get('folder_id') or 'tailieu:' + ng['duong']


class GiuMa(unittest.TestCase):
    T0 = time.mktime((2026, 11, 20, 10, 0, 0, 0, 0, -1))

    def setUp(self):
        self.kho = self.kho_moi()
        self.ds, self.chep, self.lenh, self.khi_chep = {}, [0], [], None

    @staticmethod
    def kho_moi():
        kho = os.path.join(tempfile.mkdtemp(dir=TMP), 'Kho')
        os.makedirs(os.path.join(kho, 'Nhan-vien', 'An'))
        return kho

    # ---------- Drive giả ----------
    def chay(self, lenh, _h):
        self.lenh.append(lenh)
        if self.khi_chep:           # lệnh chép thay file ở kho (Drive có file mới cùng tên)
            self.khi_chep()
        return self.chep[0]

    def chay_ra(self, lenh, _h):
        if '--files-only' not in lenh:
            return 0, b'[]'
        k = lenh[lenh.index('--drive-root-folder-id') + 1] if '--drive-root-folder-id' in lenh else lenh[2]
        ds = self.ds.get(k)
        if ds is None:
            return 1, b''
        return 0, json.dumps([{'Path': p, 'Name': p.split('/')[-1], 'ID': i, 'IsDir': False, 'Size': 1} for i, p in ds.items()]).encode('utf-8')

    def drive(self, ng, ds):
        self.ds[_khoa(ng)] = dict(ds)

    def phong(self, nguon, kho=None):
        ph = phong_drive.TaiLieuDrive(kho or self.kho, rclone=lambda: 'rclone', co_remote=lambda: True, chay=self.chay, chay_ra=self.chay_ra)
        ph._doc_so()['nguon'] = list(nguon)
        return ph

    @staticmethod
    def tep(kho, ng, p):
        return os.path.join(kho, 'Luu-tru', '_Drive', ng['dich'], *([ng['con']] if ng.get('con') else []), *p.split('/'))

    def dat(self, ng, ds, kho=None):
        """Drive giả liệt kê ds ({mã: đường dẫn trong thư mục}) và file đã có ở kho như sau một lượt chép xong."""
        self.drive(ng, ds)
        for p in ds.values():
            t = self.tep(kho or self.kho, ng, p)
            os.makedirs(os.path.dirname(t), exist_ok=True)
            with open(t, 'wb') as f:
                f.write(p.encode('utf-8'))

    @staticmethod
    def rel(ng, p):
        return os.path.join('Luu-tru', '_Drive', ng['dich'], *([ng['con']] if ng.get('con') else []), *p.split('/'))

    @staticmethod
    def ngan(kho, ma, now):
        so, vd = drive_nhac.quet(ma, {}, int(now))
        ban, _ke = drive_nhac.cua_ban(ma, so, vd, tai_lieu.chu_drive(kho), lambda _d: False, int(now))
        return ban

    def rut_rong(self, kho=None):
        return phong_drive.dem_tep(os.path.join(kho or self.kho, 'Luu-tru', '_Drive-rut')) == 0

    # ---------- bài hỏng trên bản trước khi sửa ----------
    def test_drive_tra_rong_giu_ma(self):
        for ng in (CHON, BAN):
            with self.subTest(noi=ng['noi']):
                self.kho, p = self.kho_moi(), 'BaoGia/Bao gia Minh Long.docx' if ng is CHON else CHO
                ph = self.phong([ng])
                self.dat(ng, {F: p})
                ph._keo_het('rclone', [ng], self.T0)
                self.drive(ng, {})                                                   # Drive trả về rỗng, mã 0: rút dừng chờ người điều hành
                ph._keo_het('rclone', [ng], self.T0 + 900)
                self.assertIn(F, ph._doc_ma())
                self.assertEqual(ph.tim_ma(F), self.rel(ng, p))
                self.assertIn(F, ph.ma_cong_ty())
                self.assertIn(ph._pv(ng), ph._doc_so()['rut_cho'])
                self.assertTrue(self.rut_rong())
                self.assertEqual(phien_ban.doc(self.kho)['tep'][F]['mat'], 0)

    def test_ba_ngan_va_moc_nhac_giu(self):
        """Ba ngăn của bàn đọc kho của máy chủ thử (srv.ngan_xem), nên bài này đặt file dưới KHO của khung và trả lại mọi thứ sau bài."""
        for d in ('_Drive', '_Drive-ban', '_Drive-rut', '_Drive-cu'):
            self.addCleanup(self._chup(os.path.join(KHO, 'Luu-tru', d)))
        self.addCleanup(srv.NGAN.update, mt=None, luc=0, ban={}, ke=[])
        ph = self.phong([BAN], KHO)
        self.dat(BAN, {F: CHO}, KHO)
        ph._keo_het('rclone', [BAN], self.T0)
        srv.NGAN.update(mt=None, luc=0, ban={}, ke=[])
        srv.ngan_xem(self.T0)
        self.drive(BAN, {})
        ph._keo_het('rclone', [BAN], self.T0 + 900)
        srv.NGAN.update(mt=None, luc=0, ban={}, ke=[])
        ban, _ke = srv.ngan_xem(self.T0 + 900)
        tep = {x['ma']: x for x in ban.get('An', {}).get('tep', [])}
        self.assertIn(F, tep)
        with open(os.path.join(KHO, 'Luu-tru', '_Drive', '_nhac.json'), encoding='utf-8') as f:
            thay = json.load(f).get('thay') or {}
        self.assertIn(F, thay)
        self.assertEqual(tep[F]['ngan'], 'cho')
        self.assertEqual(thay[F][1], int(self.T0))                                  # mốc "lần đầu thấy ở ngăn chờ duyệt" không mất

    def _chup(self, goc):
        """Chụp một cây thư mục; trả về hàm đưa nó về đúng như lúc chụp (bỏ file, thư mục mới; ghi lại nội dung cũ)."""
        co = os.path.isdir(goc)
        thu = {d for d, _c, _f in os.walk(goc)}
        tep = {}
        for d, _c, fs in os.walk(goc):
            for x in fs:
                with open(os.path.join(d, x), 'rb') as f:
                    tep[os.path.join(d, x)] = f.read()

        def tra():
            if not co:
                shutil.rmtree(goc, ignore_errors=True)
                return
            for d, _c, fs in os.walk(goc, topdown=False):
                for x in fs:
                    if os.path.join(d, x) not in tep:
                        os.remove(os.path.join(d, x))
                if d not in thu and not os.listdir(d):
                    os.rmdir(d)
            for p, b in tep.items():                    # chỉ ghi lại file bài đã đổi: file không đụng giữ nguyên giờ sửa
                try:
                    with open(p, 'rb') as f:
                        if f.read() == b:
                            continue
                except OSError:
                    os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, 'wb') as f:
                    f.write(b)
        return tra

    def test_rut_theo_drive_bo_ma(self):
        ph = self.phong([CHON])
        self.dat(CHON, {F: 'BaoGia/a.docx'})
        ph._keo_het('rclone', [CHON], self.T0)
        self.drive(CHON, {})
        ph._keo_het('rclone', [CHON], self.T0 + 900)
        self.assertIn(F, ph._doc_ma())
        self.assertIn('msg', ph.lam('rut', {}))                                     # người điều hành xem Drive rồi bấm Rút theo Drive
        ph._keo_het('rclone', [CHON], self.T0 + 1800)
        ngay = time.strftime('%Y-%m-%d', time.localtime(self.T0 + 1800))
        self.assertTrue(os.path.isfile(os.path.join(self.kho, 'Luu-tru', '_Drive-rut', ngay, '02_BaoCao_DaDuyet', 'BaoGia', 'a.docx')))
        self.assertNotIn(F, ph._doc_ma())
        self.assertNotIn(ph._pv(CHON), ph._doc_so()['giu_ma'])

    def test_chep_hong_giu_ma(self):
        ph = self.phong([CHON])
        self.dat(CHON, {F: 'HopDong/a.docx', G: 'HopDong/b.docx'})
        ph._keo_het('rclone', [CHON], self.T0)
        self.chep[0] = 1                                                            # lượt chép hỏng, danh sách thiếu F
        self.drive(CHON, {G: 'HopDong/b.docx'})
        ph._keo_het('rclone', [CHON], self.T0 + 900)
        self.assertIn(F, ph._doc_ma())
        self.assertEqual(ph._doc_ma()[F], ['02_BaoCao_DaDuyet', 'HopDong/a.docx'])         # giữ đúng chỗ cũ
        self.assertTrue(os.path.isfile(self.tep(self.kho, CHON, 'HopDong/a.docx')))
        n = sum(ph.mat_trong_ngay(self.T0 + 900).values())
        self.assertEqual(n, 1)
        ph = self.phong([CHON])                                                     # máy chủ bật lại: sổ giữ mã đọc từ đĩa
        ph._keo_het('rclone', [CHON], self.T0 + 1800)
        self.assertIn(F, ph._doc_ma())
        self.assertEqual(ph._doc_ma()[F], ['02_BaoCao_DaDuyet', 'HopDong/a.docx'])
        self.assertTrue(os.path.isfile(self.tep(self.kho, CHON, 'HopDong/a.docx')))
        self.assertEqual(sum(ph.mat_trong_ngay(self.T0 + 1800).values()), n)

    def test_hai_nguon_mot_rong(self):
        ph = self.phong([CHON, KHAC])
        self.dat(CHON, {F: 'BaoGia/a.docx'})
        self.dat(KHAC, {H: 'h.docx', K: 'k.docx'})
        ph._keo_het('rclone', [CHON, KHAC], self.T0)
        self.drive(CHON, {})
        ph._keo_het('rclone', [CHON, KHAC], self.T0 + 900)
        ma = ph._doc_ma()
        self.assertIn(F, ma)
        self.assertEqual(ma[F], ['02_BaoCao_DaDuyet', 'BaoGia/a.docx'])
        self.assertEqual({k for k, v in ma.items() if v[0] == KHAC['dich']}, {H, K})

    def test_doc_so_giu_ma(self):
        p = os.path.join(self.kho, 'Luu-tru', '_Drive', '_so.json')
        os.makedirs(os.path.dirname(p))

        def doc(so):
            with open(p, 'w', encoding='utf-8') as f:
                json.dump(so, f)
            return self.phong([])._doc_so().get('giu_ma')
        self.assertEqual(doc({'lan': {'luc': 5, 'ma': 0, 'ngay': '2026-11-19'}}), {})                 # sổ của bản trước: không có khoá
        self.assertEqual(doc({'giu_ma': 'chuoi'}), {})
        self.assertEqual(doc({'giu_ma': {'02_BaoCao_DaDuyet': 'chuoi'}}), {})
        self.assertEqual(doc({'giu_ma': {'02_BaoCao_DaDuyet': ['sai mau!', 5]}}), {})
        self.assertEqual(doc({'giu_ma': {'02_BaoCao_DaDuyet': [F, 'sai mau!']}}), {'02_BaoCao_DaDuyet': [F]})
        nhieu = doc({'giu_ma': {'02_BaoCao_DaDuyet': ['F%013d' % i for i in range(5001)]}})
        self.assertEqual(len(nhieu['02_BaoCao_DaDuyet']), 5000)

    # ---------- ca canh: đạt cả trước lẫn sau khi sửa ----------
    def test_trung_duong_dan_khi_dang_giu(self):
        ten = ['2_ChoDuyet/HD_KhachA_%02d_2026-11-20.docx' % i for i in range(25)]
        ma25 = {'F%013d' % i: p for i, p in enumerate(ten)}
        cu = 'F%013d' % 0
        for kieu in ('rut-cho', 'chep-hong'):
            with self.subTest(kieu=kieu):
                self.kho, self.chep[0] = self.kho_moi(), 0
                ph = self.phong([BAN])
                self.dat(BAN, ma25)
                ph._keo_het('rclone', [BAN], self.T0)
                if kieu == 'rut-cho':                       # mất 20 file trên 25 cùng lúc: rút dừng chờ; file ở chỗ của mã cũ nay mang mã G
                    ds = dict({G: ten[0]}, **{'F%013d' % i: ten[i] for i in range(21, 25)})
                else:                                       # lượt chép hỏng
                    self.chep[0] = 1
                    ds = dict({G: ten[0]}, **{'F%013d' % i: ten[i] for i in range(1, 25)})
                self.drive(BAN, ds)
                ph._keo_het('rclone', [BAN], self.T0 + 900)
                if kieu == 'rut-cho':
                    self.assertIn(ph._pv(BAN), ph._doc_so()['rut_cho'])
                ma = ph._doc_ma()
                self.assertNotIn(cu, ma)
                self.assertEqual(ma[G], ['01_LamViec_NhanSu', 'An/' + ten[0]])
                tep = self.ngan(self.kho, ma, self.T0 + 900)['An']['tep']
                self.assertEqual(len([x for x in tep if x['ten'] == ten[0].split('/')[-1]]), 1)

    def test_ma_chuyen_nguon(self):
        for thu_tu in ((CHON, KHAC), (KHAC, CHON)):
            with self.subTest(dau=thu_tu[0]['dich']):
                self.kho, self.ds = self.kho_moi(), {}
                ph = self.phong(thu_tu)
                self.dat(CHON, {F: 'BaoGia/f.docx', G: 'BaoGia/g.docx'})
                self.dat(KHAC, {H: 'h.docx'})
                ph._keo_het('rclone', list(thu_tu), self.T0)
                self.drive(CHON, {})                                                 # F chuyển từ thư mục đã chọn này sang thư mục kia
                self.drive(KHAC, {H: 'h.docx', F: 'f.docx'})
                ph._keo_het('rclone', list(thu_tu), self.T0 + 900)
                self.assertEqual(ph._doc_ma()[F][0], KHAC['dich'])

    def test_file_roi_kho_khong_giu(self):
        ph = self.phong([CHON])
        self.dat(CHON, {F: 'BaoGia/a.docx', G: 'BaoGia/b.docx'})
        ph._keo_het('rclone', [CHON], self.T0)
        os.remove(self.tep(self.kho, CHON, 'BaoGia/a.docx'))                        # file của F không còn ở kho
        self.drive(CHON, {})
        ph._keo_het('rclone', [CHON], self.T0 + 900)
        self.assertIn(ph._pv(CHON), ph._doc_so()['rut_cho'])
        self.assertNotIn(F, ph._doc_ma())

    def test_xoa_roi_tai_lai_cung_ten(self):
        ph = self.phong([BAN])
        self.dat(BAN, {F: CHO})
        ph._keo_het('rclone', [BAN], self.T0)
        self.drive(BAN, {G: CHO})                                                   # xoá trên Drive rồi tải lại cùng tên: mã mới, lượt rút thường
        ph._keo_het('rclone', [BAN], self.T0 + 900)
        ma = ph._doc_ma()
        self.assertEqual(list(ma), [G])
        tep = self.ngan(self.kho, ma, self.T0 + 900)['An']['tep']
        self.assertEqual(len([x for x in tep if x['ten'] == CHO.split('/')[-1]]), 1)

    def test_mat_n_khong_cong_don(self):
        ten = ['HopDong/HD %02d.docx' % i for i in range(25)]
        self.dat(CHON, {'F%013d' % i: p for i, p in enumerate(ten)})
        self.phong([CHON])._keo_het('rclone', [CHON], self.T0)
        self.drive(CHON, {'F%013d' % i: ten[i] for i in range(21, 25)})            # mất 21 trên 25: rút dừng chờ, danh sách chưa rỗng
        for k in range(1, 4):
            now = self.T0 + 900 * k
            ph = self.phong([CHON])
            ph._keo_het('rclone', [CHON], now)
            self.assertEqual(ph.mat_trong_ngay(now), {('02_BaoCao_DaDuyet', 'HopDong'): 21})
            tt = {'rclone': True, 'noi': True, 'chon': True, 'rut_cho': len(ph._doc_so()['rut_cho'])}
            w = ph.can_de_y(tt, now + 30)
            rut = [x for x in w if x['ma'].startswith('drive-rut')]
            self.assertEqual([(x['lenh'], x['nut']) for x in rut], [('rut', 'Rút theo Drive')])
            self.assertIn('21 trên 25 file', rut[0]['text'])
            self.assertTrue(any('mất 21 file' in x['text'] for x in w if x['ma'].startswith('drive-mat')))
            self.assertIn(('rut', 'Rút theo Drive'), ph.lenh(tt))
            self.assertTrue(self.rut_rong())

    # ---------- lượt sửa theo review-b-v1 ----------
    def test_dan_link_ma_dang_giu(self):
        """N1: dán link một mã đang giữ sau lượt chép hỏng: giao bản ở kho, không lấy lại từ Drive, sổ phiên bản giữ nguyên dấu "mất" và mốc của nó."""
        ph = self.phong([CHON])
        self.dat(CHON, {F: 'HopDong/a.docx', G: 'HopDong/b.docx'})
        ph._keo_het('rclone', [CHON], self.T0)
        self.chep[0] = 1
        self.drive(CHON, {G: 'HopDong/b.docx'})
        ph._keo_het('rclone', [CHON], self.T0 + 900)
        self.assertEqual(phien_ban.doc(self.kho)['tep'][F]['mat'], int(self.T0 + 900))
        rel, self.lenh[:] = ph.tim_ma(F), []
        ph._lay_link('rclone', F, rel, self.T0 + 1000)
        self.assertEqual(phien_ban.doc(self.kho)['tep'][F]['mat'], int(self.T0 + 900))
        self.assertEqual([x for x in self.lenh if '--files-from-raw' in x], [])
        ph._keo_het('rclone', [CHON], self.T0 + 1800)
        self.assertEqual(phien_ban.doc(self.kho)['tep'][F]['mat'], int(self.T0 + 900))
        self.assertEqual(ph.tim_ma(F), rel)

    def test_qua_tran_giu_ma_mat_dem_mot_lan(self):
        """N2: một thư mục giữ quá trần sổ giữ mã: mã bị cắt khỏi sổ không bị đếm "mất" thêm ở các lượt sau."""
        tran, phong_drive.GIU_TOI_DA = phong_drive.GIU_TOI_DA, 22
        self.addCleanup(setattr, phong_drive, 'GIU_TOI_DA', tran)
        ten = ['HopDong/HD %02d.docx' % i for i in range(30)]
        self.dat(CHON, {'F%013d' % i: p for i, p in enumerate(ten)})
        self.phong([CHON])._keo_het('rclone', [CHON], self.T0)
        self.drive(CHON, {'F%013d' % i: ten[i] for i in range(26, 30)})            # mất 26 trên 30: rút chờ, giữ 26 mã, sổ giữ chỉ ghi 22
        for k in range(1, 4):
            ph = self.phong([CHON])
            ph._keo_het('rclone', [CHON], self.T0 + 900 * k)
            self.assertEqual(len(ph._doc_ma()), 26)                                # 4 mã trong danh sách và 22 mã giữ: mã vượt trần không giữ
            self.assertEqual(ph.mat_trong_ngay(self.T0 + 900 * k), {('02_BaoCao_DaDuyet', 'HopDong'): 26})

    def test_rut_goi_dung_mot_lan(self):
        """N4 (ca canh): _rut chạy đúng một lần mỗi nguồn khi lượt chép xong và liệt kê được, với đúng cờ người điều hành đã bấm."""
        ph = self.phong([CHON, KHAC])
        goi, rut = [], ph._rut
        ph._rut = lambda ng, ds, now, duoc: goi.append((ng['dich'], duoc)) or rut(ng, ds, now, duoc)
        self.dat(CHON, {F: 'BaoGia/a.docx'})
        self.dat(KHAC, {H: 'h.docx'})

        def luot(t):
            goi[:] = []
            ph._keo_het('rclone', [CHON, KHAC], self.T0 + t)
            return list(goi)
        hai = [('02_BaoCao_DaDuyet', False), ('Hop dong', False)]
        self.assertEqual(luot(0), hai)                                              # chép xong
        self.chep[0] = 1
        self.assertEqual(luot(900), [])                                             # chép hỏng: không rút
        self.chep[0], self.ds[_khoa(KHAC)] = 0, None
        self.assertEqual(luot(1800), [('02_BaoCao_DaDuyet', False)])               # liệt kê hỏng ở một nguồn: nguồn đó không rút
        self.drive(KHAC, {H: 'h.docx'})
        self.drive(CHON, {})
        self.assertEqual(luot(2700), hai)                                           # Drive trả rỗng: gọi, _rut tự dừng chờ
        self.assertIn('msg', ph.lam('rut', {}))
        self.assertEqual(luot(3600), [('02_BaoCao_DaDuyet', True), ('Hop dong', True)])

    # ---------- lượt sửa theo review-b-v2 (NÊN SỬA 1, cách A) ----------
    def tran(self, n):
        cu, phong_drive.GIU_TOI_DA = phong_drive.GIU_TOI_DA, n
        self.addCleanup(setattr, phong_drive, 'GIU_TOI_DA', cu)

    def test_bang_ma_giu_dung_so_giu(self):
        """P1: lượt chép hỏng giữ 5 mã, trần 3: bảng mã chỉ giữ đúng 3 mã sổ giữ ghi; mã vượt trần không còn trong bảng nên dán link không lấy riêng được."""
        self.tran(3)
        ten = {'F%013d' % i: 'BaoGia/bg %02d.docx' % i for i in range(10)}
        ph = self.phong([CHON])
        self.dat(CHON, ten)
        ph._keo_het('rclone', [CHON], self.T0)
        self.chep[0] = 1
        self.drive(CHON, {k: v for k, v in ten.items() if k >= 'F%013d' % 5})
        ph._keo_het('rclone', [CHON], self.T0 + 900)
        ma, giu = ph._doc_ma(), ph._doc_so()['giu_ma'][ph._pv(CHON)]
        self.assertEqual({k for k in ma if k < 'F%013d' % 5}, set(giu))
        self.assertEqual(len(giu), 3)
        cat = sorted(set(ten) - set(ma))
        self.assertEqual([ph.tim_ma(k) for k in cat], [None, None])

    def _hai_ngan(self, vang, chep):
        """Thư mục đã chọn có HopDong (vang file vắng ngay lượt đầu, 4 file còn) và BaoGia 10 file; trần sổ giữ 22.
        Lượt 1: HopDong vắng (rút chờ hay chép hỏng); lượt 2: thêm file BaoGia bị xoá thật trên Drive. Trả về (phòng, lúc lượt 2)."""
        self.tran(22)
        hd = {'H%013d' % i: 'HopDong/hd %02d.docx' % i for i in range(vang + 4)}
        bg = {'B%013d' % i: 'BaoGia/bg %02d.docx' % i for i in range(10)}
        self.dat(CHON, dict(hd, **bg))
        self.phong([CHON])._keo_het('rclone', [CHON], self.T0)
        con = {k: v for k, v in hd.items() if k >= 'H%013d' % vang}
        self.chep[0] = chep
        self.drive(CHON, dict(con, **bg))
        ph = self.phong([CHON])
        ph._keo_het('rclone', [CHON], self.T0 + 900)
        self.assertEqual(ph.mat_trong_ngay(self.T0 + 900), {('02_BaoCao_DaDuyet', 'HopDong'): vang})
        return con, bg

    def test_cham_tran_mat_moi_van_dem(self):
        """P2, P2b: thư mục đang giữ tới trần (vượt trần hay vừa đúng trần), rút chờ; file BaoGia bị xoá thật sau đó vẫn lên dòng "mất N", HopDong không đếm lại."""
        for vang in (26, 22):
            with self.subTest(vang=vang):
                self.kho, self.ds, self.chep[0] = self.kho_moi(), {}, 0
                con, bg = self._hai_ngan(vang, 0)
                self.drive(CHON, dict(con, **{k: v for k, v in bg.items() if k >= 'B%013d' % 5}))     # xoá thật 5 file BaoGia
                ph = self.phong([CHON])
                ph._keo_het('rclone', [CHON], self.T0 + 1800)
                self.assertIn(ph._pv(CHON), ph._doc_so()['rut_cho'])
                self.assertEqual(ph.mat_trong_ngay(self.T0 + 1800), {('02_BaoCao_DaDuyet', 'HopDong'): vang, ('02_BaoCao_DaDuyet', 'BaoGia'): 5})
                w = ph.can_de_y({'rclone': True, 'noi': True, 'chon': True}, self.T0 + 1830)
                self.assertTrue(any('“BaoGia” mất 5 file' in x['text'] for x in w if x['ma'].startswith('drive-mat')))

    def test_chep_hong_cham_tran_mat_moi_van_dem(self):
        """P2c: chép hỏng hai lượt liền, sổ giữ vượt trần (không có dòng chờ rút); lượt 2 xoá thật 10 file BaoGia: BaoGia đếm 10, HopDong không đếm lại."""
        con, _bg = self._hai_ngan(26, 1)
        self.drive(CHON, con)                                                       # chép vẫn hỏng, thêm 10 file BaoGia bị xoá thật
        ph = self.phong([CHON])
        ph._keo_het('rclone', [CHON], self.T0 + 1800)
        self.assertEqual(ph._doc_so()['rut_cho'], {})
        self.assertEqual(ph.mat_trong_ngay(self.T0 + 1800), {('02_BaoCao_DaDuyet', 'HopDong'): 26, ('02_BaoCao_DaDuyet', 'BaoGia'): 10})

    # ---------- chép đạt mà liệt kê hỏng: tệp ở kho vừa đổi thì mã trong bảng không còn được tin (Codex lượt 2 mục 1) ----------
    A, B_F, B_G = 'HopDong/a.docx', b'noi dung cua F', b'noi dung cua G, file moi cung ten'

    def ghi_kho(self, ng, p, chu, luc):
        t = self.tep(self.kho, ng, p)
        os.makedirs(os.path.dirname(t), exist_ok=True)
        with open(t, 'wb') as f:
            f.write(chu)
        os.utime(t, (luc, luc))

    def nhan_khi_dan_link(self, ph, ma, now):
        """Dán link mã (gọi thẳng phần chạy nền của theo_link), rồi byte bàn nhận được: bản ở kho mà tim_ma trỏ tới, hay None khi không có."""
        ph._lay_link('rclone', ma, ph.tim_ma(ma), now)
        rel = ph.tim_ma(ma)
        if not rel:
            return None
        with open(os.path.join(self.kho, rel), 'rb') as f:
            return f.read()

    def sha_ban(self, ma):
        return [b['sha'] for b in (phien_ban.doc(self.kho)['tep'].get(ma) or {}).get('ban', [])]

    def test_dan_link_sau_lieu_ke_hong_chuoi_giu(self):
        """Chuỗi K (B21): lượt 1 kéo F về a; lượt 2 Drive trả rỗng nên giữ F; lượt 3 G mới cùng tên a, chép đạt, liệt kê hỏng.
        Dán link F không được giao byte của G, sổ phiên bản không ghi G cho F."""
        ph = self.phong([CHON])
        self.drive(CHON, {F: self.A})
        self.ghi_kho(CHON, self.A, self.B_F, self.T0 - 86400)
        ph._keo_het('rclone', [CHON], self.T0)
        self.drive(CHON, {})
        ph._keo_het('rclone', [CHON], self.T0 + 900)
        self.assertIn(F, ph._doc_so()['giu_ma'].get(ph._pv(CHON), []))                  # K1: đang giữ F
        self.ds.pop(_khoa(CHON))                                                         # lượt 3: liệt kê hỏng
        self.khi_chep = lambda: self.ghi_kho(CHON, self.A, self.B_G, self.T0 + 1000)      # chép đạt: G thay byte ở a
        ph._keo_het('rclone', [CHON], self.T0 + 1800)
        self.khi_chep = None
        self.drive(CHON, {G: self.A})
        self.assertNotEqual(self.nhan_khi_dan_link(ph, F, self.T0 + 2000), self.B_G)
        self.assertNotIn(phien_ban.sha256(self.tep(self.kho, CHON, self.A)), self.sha_ban(F))
        self.assertNotIn(F, ph._doc_so()['giu_ma'].get(ph._pv(CHON), []))
        self.assertNotIn(F, ph._doc_ma())

    def test_dan_link_sau_lieu_ke_hong_chuoi_main(self):
        """Chuỗi M (có sẵn trên main): lượt 1 F ở a; lượt 2 G mới thay F cùng tên, chép đạt, liệt kê hỏng.
        Dán link F không được ghi bản của G vào sổ phiên bản của F, không giao byte của G."""
        ph = self.phong([CHON])
        self.drive(CHON, {F: self.A})
        self.ghi_kho(CHON, self.A, self.B_F, self.T0 - 86400)
        ph._keo_het('rclone', [CHON], self.T0)
        self.ds.pop(_khoa(CHON))
        self.khi_chep = lambda: self.ghi_kho(CHON, self.A, self.B_G, self.T0 + 600)
        ph._keo_het('rclone', [CHON], self.T0 + 900)
        nhan = self.nhan_khi_dan_link(ph, F, self.T0 + 1000)           # Drive vẫn không liệt kê được, lấy riêng theo link vẫn chép G
        self.assertNotIn(hashlib.sha256(self.B_G).hexdigest(), self.sha_ban(F))
        self.assertNotEqual(nhan, self.B_G)
        self.assertNotIn(F, ph._doc_ma())

    def test_lieu_ke_hong_ma_khong_doi_van_giu(self):
        """Ca canh: chép đạt mà liệt kê hỏng, tệp ở kho của mã không đổi: mã vẫn trong bảng và trong giu_ma như K1."""
        ph = self.phong([CHON])
        self.drive(CHON, {F: self.A, H: 'HopDong/h.docx'})
        self.ghi_kho(CHON, self.A, self.B_F, self.T0 - 86400)
        self.ghi_kho(CHON, 'HopDong/h.docx', b'hop dong H', self.T0 - 86400)
        ph._keo_het('rclone', [CHON], self.T0)
        self.drive(CHON, {})
        ph._keo_het('rclone', [CHON], self.T0 + 900)
        self.ds.pop(_khoa(CHON))
        self.khi_chep = lambda: self.ghi_kho(CHON, self.A, self.B_G, self.T0 + 1000)
        ph._keo_het('rclone', [CHON], self.T0 + 1800)
        self.assertEqual(ph._doc_ma().get(H), ['02_BaoCao_DaDuyet', 'HopDong/h.docx'])
        self.assertIn(H, ph._doc_so()['giu_ma'].get(ph._pv(CHON), []))
        self.assertEqual(len(self.sha_ban(H)), 1)

    def test_dan_link_sau_keo_hong_giua_chung_va_lieu_ke_hong(self):
        """Lệnh kéo trả mã khác 0 nhưng đã chép xong tệp G thay F ở đường dẫn a, liệt kê hỏng: luật bản 4 vẫn áp (bất kể mã của lệnh kéo).
        Dán link F không được nhận byte của G, sổ phiên bản không ghi G cho F."""
        ph = self.phong([CHON])
        self.drive(CHON, {F: self.A, H: 'HopDong/h.docx'})
        self.ghi_kho(CHON, self.A, self.B_F, self.T0 - 86400)
        self.ghi_kho(CHON, 'HopDong/h.docx', b'hop dong H', self.T0 - 86400)
        ph._keo_het('rclone', [CHON], self.T0)
        self.ds.pop(_khoa(CHON))
        self.chep[0] = 1                                                                 # kéo hỏng giữa chừng, G đã chép xong
        self.khi_chep = lambda: self.ghi_kho(CHON, self.A, self.B_G, self.T0 + 600)
        ph._keo_het('rclone', [CHON], self.T0 + 900)
        nhan = self.nhan_khi_dan_link(ph, F, self.T0 + 1000)
        self.assertNotIn(hashlib.sha256(self.B_G).hexdigest(), self.sha_ban(F))
        self.assertNotEqual(nhan, self.B_G)
        self.assertNotIn(F, ph._doc_ma())
        self.assertEqual(ph._doc_ma().get(H), ['02_BaoCao_DaDuyet', 'HopDong/h.docx'])          # tệp không bị chạm: mã vẫn giữ (T017 (d))
        self.assertEqual(self.nhan_khi_dan_link(ph, H, self.T0 + 1100), b'hop dong H')

    def test_dan_link_ma_dang_giu_trong_luot_keo(self):
        """Mã F đang giữ; lượt kéo chép G mới cùng tên vào chỗ của F. Bàn dán link F trong lúc lượt đó còn chạy (liệt kê sau đó hỏng, hay đạt):
        theo_link không được giao bản đang có (byte G); chờ lượt xong rồi xét lại, F ra khỏi bảng mã (review gộp v3 PHẢI SỬA 1, SC-003).
        Ca canh: Drive vẫn rỗng, tệp không đổi: giữa lượt chờ, sau lượt giao bản ở kho (N1 qua theo_link; review gộp v4 NÊN SỬA 1)."""
        for kieu in ('hong', 'dat', 'rong'):
            with self.subTest(kieu=kieu):
                self.kho, self.chep[0] = self.kho_moi(), 0
                ph = self.phong([CHON])
                ph._da_noi = True
                self.drive(CHON, {F: self.A})
                self.ghi_kho(CHON, self.A, self.B_F, self.T0 - 86400)
                ph._keo_het('rclone', [CHON], self.T0)
                self.drive(CHON, {})
                ph._keo_het('rclone', [CHON], self.T0 + 900)                          # Drive trả rỗng: giữ F
                self.assertIn(F, ph._doc_so()['giu_ma'].get(ph._pv(CHON), []))
                if kieu == 'dat':
                    self.drive(CHON, {G: self.A})
                elif kieu == 'hong':
                    self.ds.pop(_khoa(CHON))
                nhan, tl = [], []

                def chep_roi_dan_link():
                    if kieu != 'rong':
                        self.ghi_kho(CHON, self.A, self.B_G, self.T0 + 1000)
                    r = ph.theo_link(F, self.T0 + 1000)                               # bàn dán link F giữa lượt
                    tl.append(r)
                    if r[0] == 'co':
                        with open(os.path.join(self.kho, r[1]), 'rb') as f:
                            nhan.append(f.read())
                self.khi_chep = chep_roi_dan_link
                with ph._keo:                                                           # lượt kéo đang chạy giữ khoá kéo, như _lam_keo
                    ph._keo_het('rclone', [CHON], self.T0 + 1800)
                self.khi_chep = None
                han = time.time() + 10
                while ph._link.get(F, {}).get('xong') == 0 and time.time() < han:      # _lay_link chạy nền sau khi lượt nhả khoá
                    time.sleep(0.02)
                r = ph.theo_link(F, self.T0 + 2000)
                tl.append(r)
                if r[0] == 'co':
                    with open(os.path.join(self.kho, r[1]), 'rb') as f:
                        nhan.append(f.read())
                self.assertEqual(tl[0], ('cho', None))                                   # giữa lượt: chờ, không giao bản đang có
                if kieu == 'rong':
                    self.assertEqual((tl[-1][0], nhan), ('co', [self.B_F]))
                    continue
                self.assertNotIn(self.B_G, nhan, tl)
                self.assertEqual(tl[-1], ('khong', None))
                self.assertNotIn(F, ph._doc_ma())

    def test_rut_cho_khong_giu_ma_co_tep_vua_bi_thay(self):
        """Chuỗi K2: lệnh kéo chép G vào chỗ của F (mã 0), liệt kê trả rỗng mã 0 nên rút chờ: F không được giữ với tệp mang byte G;
        H có tệp không đổi vẫn giữ (review gộp v3 NÊN SỬA 1)."""
        ph = self.phong([CHON])
        self.drive(CHON, {F: self.A, H: 'HopDong/h.docx'})
        self.ghi_kho(CHON, self.A, self.B_F, self.T0 - 86400)
        self.ghi_kho(CHON, 'HopDong/h.docx', b'hop dong H', self.T0 - 86400)
        ph._keo_het('rclone', [CHON], self.T0)
        self.drive(CHON, {})
        self.khi_chep = lambda: self.ghi_kho(CHON, self.A, self.B_G, self.T0 + 600)
        ph._keo_het('rclone', [CHON], self.T0 + 900)
        self.khi_chep = None
        self.assertIn(ph._pv(CHON), ph._doc_so()['rut_cho'])
        self.assertNotEqual(self.nhan_khi_dan_link(ph, F, self.T0 + 1000), self.B_G)
        self.assertNotIn(F, ph._doc_ma())
        self.assertEqual(ph._doc_ma().get(H), ['02_BaoCao_DaDuyet', 'HopDong/h.docx'])
        self.assertIn(H, ph._doc_so()['giu_ma'].get(ph._pv(CHON), []))

    def dan(self, ph, ma, now):
        """Bàn dán link qua theo_link như thật: chờ _lay_link chạy nền xong rồi hỏi lại. [(lời đáp, byte nhận được hay None)]."""
        ra = []
        for k in range(2):
            r = ph.theo_link(ma, now + k)
            chu = None
            if r[0] == 'co':
                with open(os.path.join(self.kho, r[1]), 'rb') as f:
                    chu = f.read()
            ra.append((r, chu))
            han = time.time() + 10
            while ph._link.get(ma, {}).get('xong') == 0 and time.time() < han:
                time.sleep(0.02)
        return ra

    def test_dan_link_sau_luot_do_dang(self):
        """Lượt kéo dở dang vì máy chủ dừng giữa lượt (sau khi lệnh chép đã thay tệp a của F đang giữ bằng G): máy chủ lên lại, dán link F
        không bao giờ ra byte G, kể cả sau một lượt liệt kê hỏng nữa; H có tệp không đổi vẫn giao bản ở kho (review gộp v4 PHẢI SỬA 1)."""
        class Chet(BaseException):
            pass

        def chet():
            self.ghi_kho(ng, self.A, self.B_G, self.T0 + 1000)
            raise Chet()
        for ng in (CHON, BAN):
            with self.subTest(noi=ng['noi']):
                self.kho, self.chep[0], self.khi_chep = self.kho_moi(), 0, None
                ph = self.phong([ng])
                self.drive(ng, {F: self.A, H: 'HopDong/h.docx'})
                self.ghi_kho(ng, self.A, self.B_F, self.T0 - 86400)
                self.ghi_kho(ng, 'HopDong/h.docx', b'hop dong H', self.T0 - 86400)
                ph._keo_het('rclone', [ng], self.T0)
                self.drive(ng, {})
                ph._keo_het('rclone', [ng], self.T0 + 900)                             # Drive rỗng: giữ F, H
                self.assertIn(F, ph._doc_so()['giu_ma'].get(ph._pv(ng), []))
                self.ds.pop(_khoa(ng))                                                  # từ đây Drive không liệt kê được
                self.khi_chep = chet
                with self.assertRaises(Chet):                                          # lệnh chép thay a bằng G rồi tiến trình chết
                    ph._keo_het('rclone', [ng], self.T0 + 1800)
                self.khi_chep = None
                ph = self.phong([ng])                                                   # máy chủ lên lại trên đúng kho đó
                ph._da_noi = True
                nhan = self.dan(ph, F, self.T0 + 2000)
                self.assertNotIn(self.B_G, [c for _r, c in nhan], nhan)
                self.assertEqual(self.dan(ph, H, self.T0 + 2100)[-1], (('co', ph.tim_ma(H)), b'hop dong H'))
                ph._keo_het('rclone', [ng], self.T0 + 2700)                            # thêm một lượt liệt kê hỏng
                ph._link.clear()
                nhan = self.dan(ph, F, self.T0 + 3000)
                self.assertNotIn(self.B_G, [c for _r, c in nhan], nhan)
                self.assertNotIn(F, ph._doc_ma())

    def test_dan_link_luc_rclone_cu_con_chay(self):
        """Lượt dở dang mà rclone của tiến trình cũ còn chạy: đã cất a của F (đang giữ) sang --backup-dir, đang tải G thì máy chủ dừng.
        Lên lại, bàn dán F lúc a chưa có; rclone cũ chép xong G trước lần chụp kho của lượt đầu, liệt kê vẫn hỏng: không ra byte G
        (review gộp v5 PHẢI SỬA 1: mã đang giữ không bao giờ được giao bản kho mà không qua đối chiếu SHA)."""
        class Chet(BaseException):
            pass
        for ng in (CHON, BAN):
            with self.subTest(noi=ng['noi']):
                self.kho, self.chep[0], self.khi_chep = self.kho_moi(), 0, None
                ph = self.phong([ng])
                self.drive(ng, {F: self.A, H: 'HopDong/h.docx'})
                self.ghi_kho(ng, self.A, self.B_F, self.T0 - 86400)
                self.ghi_kho(ng, 'HopDong/h.docx', b'hop dong H', self.T0 - 86400)
                ph._keo_het('rclone', [ng], self.T0)
                self.drive(ng, {})
                ph._keo_het('rclone', [ng], self.T0 + 900)                     # Drive rỗng: giữ F, H
                self.ds.pop(_khoa(ng))                                          # từ đây liệt kê hỏng
                a = self.tep(self.kho, ng, self.A)

                def chet():
                    os.replace(a, os.path.join(os.path.dirname(self.kho), 'a-cu.docx'))       # rclone cất a sang chỗ bản cũ
                    raise Chet()
                self.khi_chep = chet
                with self.assertRaises(Chet):
                    ph._keo_het('rclone', [ng], self.T0 + 1800)
                self.khi_chep = None
                ph = self.phong([ng])                                           # máy chủ lên lại
                ph._da_noi = True
                with ph._keo:                                                   # lượt đầu sau khi lên lại
                    self.assertEqual(ph.theo_link(F, self.T0 + 2000), ('cho', None))       # a chưa có lúc bàn dán
                    self.ghi_kho(ng, self.A, self.B_G, self.T0 + 1000)          # rclone cũ chép xong G
                    ph._keo_het('rclone', [ng], self.T0 + 2000)
                nhan = self.dan(ph, F, self.T0 + 2100)
                self.assertNotIn(self.B_G, [c for _r, c in nhan], nhan)

    def test_so_phien_ban_thieu_hay_hong_thi_khong_giao_ban_kho(self):
        """T017 (g): F đang giữ, tệp không đổi, mà sổ phiên bản không có hay hỏng: không giao bản ở kho (không đối chiếu được SHA);
        F ra khỏi bảng mã, tệp vẫn ở kho, không rút gì."""
        for hong in ('xoa', 'hong'):
            with self.subTest(so=hong):
                self.kho, self.chep[0], self.khi_chep = self.kho_moi(), 0, None
                ph = self.phong([CHON])
                ph._da_noi = True
                self.drive(CHON, {F: self.A})
                self.ghi_kho(CHON, self.A, self.B_F, self.T0 - 86400)
                ph._keo_het('rclone', [CHON], self.T0)
                self.drive(CHON, {})
                ph._keo_het('rclone', [CHON], self.T0 + 900)                   # Drive rỗng: giữ F, tệp không đổi
                self.assertIn(F, ph._doc_so()['giu_ma'].get(ph._pv(CHON), []))
                so = os.path.join(self.kho, 'Luu-tru', phien_ban.GOC_BAN, phien_ban.SO)
                if hong == 'xoa':
                    os.remove(so)
                else:
                    with open(so, 'w', encoding='utf-8') as f:
                        f.write('{"v": 1, "tep": {"' + F + '": {"ban": [hong ca so phien ban, khong doc duoc}')
                    if os.path.exists(so + '.bak'):     # B35 ghi mốc vang khi Drive rỗng nên sổ có .bak; sổ hỏng thì đọc .bak (bất biến 28): bỏ để không đối chiếu được SHA
                        os.remove(so + '.bak')
                nhan = self.dan(ph, F, self.T0 + 1000)
                self.assertEqual(nhan[-1], (('khong', None), None), nhan)
                self.assertNotIn(F, ph._doc_ma())
                self.assertTrue(os.path.isfile(self.tep(self.kho, CHON, self.A)))
                self.assertTrue(self.rut_rong())
