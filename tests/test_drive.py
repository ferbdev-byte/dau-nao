# -*- coding: utf-8 -*-
"""Google Drive: tài liệu từ Drive, Drive trong mục lục, xin theo link Drive.

Chạy cùng mọi kiểm thử khác: python van-phong/test_server.py (hay chỉ file này: python van-phong/test_server.py test_drive)."""
from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)


class TaiLieuGoogleDrive(unittest.TestCase):
    """Google Docs chỉ là đường link. Máy chủ kéo các thư mục Drive của công ty về kho thành file thật, một chiều, chỉ đọc:
    file bị xoá trên Drive vẫn còn ở công ty, file bị sửa thì bản cũ được giữ theo ngày. Dán link một file thì máy lấy riêng file đó về."""

    T0 = time.mktime((2026, 11, 16, 10, 0, 0, 0, 0, -1))
    DRIVE_CHUNG = '0AbCdEfGhIjK12345'
    UNG_DUNG = ('456-tailieu.apps.googleusercontent.com', 'GOCSPX-tl123456')        # ứng dụng Google riêng cho phần đọc tài liệu (giả)

    def setUp(self):
        self.goc, self.cu, self.xa = os.path.join(KHO, 'Luu-tru', '_Drive'), os.path.join(KHO, 'Luu-tru', '_Drive-cu'), os.path.join(TMP, 'drive-gia')
        self.xa_cs, self.xa_tm, self.rut = os.path.join(TMP, 'drive-gia-chia-se'), os.path.join(TMP, 'drive-gia-chung'), os.path.join(KHO, 'Luu-tru', '_Drive-rut')
        for d in (self.goc, self.cu, self.xa, self.xa_cs, self.xa_tm, self.rut):
            shutil.rmtree(d, ignore_errors=True)
            self.addCleanup(shutil.rmtree, d, True)
        os.makedirs(self.xa)                                                      # gốc "Drive của tôi" của tài khoản đọc tài liệu
        self.lenh, self.co, self.ma, self.mo, self.ma_thu = [], [False], [0], [], {}

    def goc_xa(self, lenh):
        """Thư mục giả làm chỗ trên Drive mà một lệnh rclone nhắm tới. --drive-root-folder-id: đúng thư mục mang mã đó (mất quyền thì không có)."""
        if '--drive-root-folder-id' in lenh:
            ma = lenh[lenh.index('--drive-root-folder-id') + 1]
            return next((p for p, i in self.ma_thu.items() if i == ma), os.path.join(TMP, 'khong-co-thu-muc-nay'))
        if '--drive-shared-with-me' in lenh:
            return self.xa_cs
        if '--drive-team-drive' in lenh:
            return os.path.join(self.xa_tm, lenh[lenh.index('--drive-team-drive') + 1])
        return self.xa

    def ma_thu_muc(self, p):
        """Mã Drive giả của một thư mục: giữ nguyên khi thư mục bị đổi tên (doi_ten_xa), như trên Drive thật."""
        return self.ma_thu.setdefault(os.path.normcase(os.path.abspath(p)), 'dir' + hashlib.sha1(os.path.abspath(p).encode('utf-8')).hexdigest()[:24])

    def doi_ten_xa(self, cu, moi):
        ma = self.ma_thu_muc(cu)
        os.rename(cu, moi)
        self.ma_thu[os.path.normcase(os.path.abspath(moi))] = ma

    @staticmethod
    def qua_loc(lenh, rel):
        """Luật --filter '+ /X/**' ... '- **' của rclone: chỉ file, thư mục con có phần đầu đường dẫn là một X mới qua; không có luật thì mọi thứ qua."""
        if '--filter' not in lenh:
            return True
        cho = [lenh[i + 1][3:-3] for i, x in enumerate(lenh[:-1]) if x == '--filter' and lenh[i + 1].startswith('+ /')]
        return rel.replace(os.sep, '/').split('/')[0] in cho

    @staticmethod
    def ma_gia(rel):
        return 'id' + hashlib.sha1(rel.replace(os.sep, '/').encode('utf-8')).hexdigest()[:24]

    @staticmethod
    def ten_xa(ten):
        """Tên thật trên Drive của một file giả. Drive cho đặt tên có dấu hai chấm, dấu hỏi; ổ Windows thì không, nên file giả ghi chúng là %3A, %3F."""
        return ten.replace('%3A', ':').replace('%3F', '?')

    def rclone_gia(self, lenh, het_gio):
        """Làm đúng điều `rclone copy --backup-dir` làm, trên một thư mục giả làm Drive: chép file mới và file đã đổi (tên ghi xuống theo cách rclone
        đổi ký tự Windows không nhận), chuyển bản bị thay vào thư mục bản cũ, không xoá gì ở đích. `--files-from-raw` thì chỉ chép những file đó."""
        self.lenh.append(lenh)
        if lenh[1] == 'config':
            self.co[0] = False
            return 0
        if lenh[1] == 'lsf':
            return 0 if os.path.isdir(os.path.join(self.goc_xa(lenh), lenh[2].split(':', 1)[1])) else 3
        if lenh[1] != 'copy' or self.ma[0]:
            return self.ma[0] if lenh[1] != 'lsd' else 0
        nguon, dich, cu = os.path.join(self.goc_xa(lenh), lenh[2].split(':', 1)[1]), lenh[3], lenh[lenh.index('--backup-dir') + 1]
        if not os.path.isdir(nguon):
            return 3
        chi = None
        if '--files-from-raw' in lenh:
            with open(lenh[lenh.index('--files-from-raw') + 1], encoding='utf-8') as f:
                chi = {x.strip() for x in f if x.strip()}
        for d, _c, tep in os.walk(nguon):
            for f in tep:
                rel = os.path.relpath(os.path.join(d, f), nguon)
                if chi is not None and self.ten_xa(rel.replace(os.sep, '/')) not in chi:
                    continue
                if not self.qua_loc(lenh, rel):
                    continue
                if '--exclude' in lenh and tai_lieu.CHAY.search(f):       # rclone --exclude '*.{exe,...}' --ignore-case
                    continue
                ghi = os.path.join(*[phong_drive.ma_hoa_ten(self.ten_xa(p)) for p in rel.split(os.sep)])
                moi, den = self.doc_tho(os.path.join(d, f)), os.path.join(dich, ghi)
                if os.path.exists(den) and self.doc_tho(den) != moi:
                    os.makedirs(os.path.dirname(os.path.join(cu, ghi)), exist_ok=True)
                    os.replace(den, os.path.join(cu, ghi))
                if not os.path.exists(den):
                    os.makedirs(os.path.dirname(den), exist_ok=True)
                    with open(den, 'wb') as fo:
                        fo.write(moi)
        return 0

    def rclone_ra(self, lenh, het_gio):
        self.lenh.append(lenh)
        if lenh[1] == 'backend':
            return 0, json.dumps([{'id': self.DRIVE_CHUNG, 'kind': 'drive#drive', 'name': 'Công ty'}]).encode('utf-8')
        if lenh[1] != 'lsjson' or self.ma[0]:
            return self.ma[0] or 1, b''
        nguon = os.path.join(self.goc_xa(lenh), lenh[2].split(':', 1)[1])
        if not os.path.isdir(nguon):
            return 3, b''
        if '--dirs-only' in lenh:                                               # thư mục con ngay dưới, kèm mã thư mục
            return 0, json.dumps([{'Path': n, 'Name': n, 'Size': -1, 'IsDir': True, 'ID': self.ma_thu_muc(os.path.join(nguon, n))}
                                  for n in sorted(os.listdir(nguon)) if os.path.isdir(os.path.join(nguon, n)) and self.qua_loc(lenh, n)], ensure_ascii=False).encode('utf-8')
        ds = []
        for d, _c, tep in os.walk(nguon):
            for f in tep:
                if '--exclude' in lenh and tai_lieu.CHAY.search(f):
                    continue
                if not self.qua_loc(lenh, os.path.relpath(os.path.join(d, f), nguon)):
                    continue
                rel = self.ten_xa(os.path.relpath(os.path.join(d, f), nguon).replace(os.sep, '/'))
                ds.append({'Path': rel, 'Name': self.ten_xa(f), 'Size': -1, 'IsDir': False, 'ID': self.ma_gia(os.path.relpath(os.path.join(d, f), self.goc_xa(lenh)))})
        return 0, json.dumps(ds, ensure_ascii=False).encode('utf-8')

    @staticmethod
    def doc_tho(p):
        with open(p, 'rb') as f:
            return f.read()

    def phong(self, **k):
        def noi(lenh, het_gio, thay_link):
            self.lenh.append(lenh)
            thay_link('http://127.0.0.1:53682/auth?state=abc')
            self.co[0] = True
            return 0
        k.setdefault('oauth', lambda: ('dung', self.UNG_DUNG))
        k.setdefault('thu_muc_sao_luu', 'BaoLong-MaHoa')
        return phong_drive.TaiLieuDrive(KHO, rclone=lambda: 'rclone', co_remote=lambda: self.co[0], remote='tailieu', chay=self.rclone_gia, chay_noi=noi,
                                        chay_ra=k.pop('chay_ra', self.rclone_ra), gio=(21, 30), mo=self.mo.append, **k)

    @staticmethod
    def cho(ph):
        for _ in range(300):                                                      # lượt kéo chạy ở luồng riêng: chờ nó xong
            if not ph._keo.locked() and all(v['xong'] for v in ph._link.values()):
                return
            time.sleep(0.01)

    def dang_nhap(self, ph, now):
        tt = ph.kiem(None, now)
        ph.lam('noi', tt)
        for _ in range(200):
            if not ph._noi_khoa.locked():
                break
            time.sleep(0.01)
        return ph.kiem(tt, now)

    def test_keo_ve_giu_gio_sua(self):
        """File kéo về kho giữ giờ sửa của file trên Drive, như rclone copy: sổ phiên bản lấy giờ phiên bản từ giờ sửa của file ở kho."""
        ph, now = self.phong(), self.T0
        tep_drive = os.path.join(self.xa, 'Tai lieu', 'Bao gia T11.docx')
        viet(tep_drive, 'bao gia thep')
        os.utime(tep_drive, (now - 5 * 86400, now - 5 * 86400))
        ph._doc_so()
        ph._keo_het('rclone', [{'ten': 'Tai lieu', 'duong': 'Tai lieu', 'noi': 'toi', 'dich': 'Tai lieu'}], now)
        tep_kho = os.path.join(self.goc, 'Tai lieu', 'Bao gia T11.docx')
        self.assertEqual(int(os.path.getmtime(tep_kho)), int(os.path.getmtime(tep_drive)))

    def test_chi_dang_nhap_bang_ung_dung_rieng_va_khong_nhan_tai_khoan_sao_luu(self):
        now = self.T0
        for ud in ('thieu', 'sai-loai', 'hong', 'trung'):                            # chưa có ứng dụng riêng dùng được: không có nút, bấm cũng không chạy rclone
            ph = self.phong(oauth=lambda ud=ud: (ud, None))
            tt = ph.kiem(None, now)
            the = ph.the(tt, now)
            self.assertEqual((tt['ung_dung'], [x[0] for x in ph.lenh(tt)], the['text']), (ud, [], 'Chưa có ứng dụng Google riêng để đọc tài liệu'), ud)
            self.assertIn(phong_drive.CHU_UNG_DUNG[ud], the['detail'])
            self.assertEqual(ph.lam('noi', tt), {'error': phong_drive.CHU_UNG_DUNG[ud]})
        self.assertEqual(self.lenh, [])
        self.assertEqual(self.phong(oauth=None)._oauth_tt(), ('thieu', None))
        self.assertEqual(self.phong(oauth=lambda: 1 / 0)._oauth_tt(), ('hong', None))
        self.assertNotIn(self.UNG_DUNG[1], json.dumps([tt, ph.the(tt, now)]))               # mã bí mật không lên thẻ
        os.makedirs(os.path.join(self.xa, 'BaoLong-MaHoa'))                          # gốc Drive có thư mục bản sao lưu mã hoá: đây là tài khoản sao lưu
        ph = self.phong()
        tt = self.dang_nhap(ph, now)
        self.assertEqual(self.lenh[-1], ['rclone', 'config', 'delete', 'tailieu'])     # bỏ đúng mục đăng nhập vừa tạo của phòng này
        self.assertEqual((tt['noi'], [x[0] for x in ph.lenh(tt)]), (False, ['noi']))
        self.assertIn('là tài khoản sao lưu', ph.the(tt, now)['detail'])

    def test_thu_muc_ban_chi_duoc_chia_se_rieng_keo_theo_ma(self):
        """Tài khoản đọc tài liệu chỉ được chia sẻ riêng thư mục 01_LamViec_NhanSu/Cuong và 02_BaoCao_DaDuyet, không thấy thư mục cha hay bàn khác.
        Chọn "01_LamViec_NhanSu/Cuong": máy tìm mã thư mục trong Được chia sẻ với tôi, kéo theo mã, đặt file đúng khuôn nên ngăn của từng phiên bản
        và bàn chủ vẫn đúng. Không thấy, trùng tên, ngoài drive_chi_ban thì báo lỗi, không chọn gì; mất quyền thì lượt kéo hỏng, không kéo rộng hơn."""
        from thienkhu import phien_ban
        chi = [['Cuong']]
        ph, now = self.phong(chi_ban=lambda: chi[0]), self.T0
        tt = self.dang_nhap(ph, now)
        cuong, duyet = os.path.join(self.xa_cs, 'Cuong'), os.path.join(self.xa_cs, '02_BaoCao_DaDuyet')
        viet(os.path.join(cuong, '1_DangLam', 'BG mau.docx'), 'bao gia 100 trieu')
        viet(os.path.join(cuong, '2_ChoDuyet', 'HD mau.docx'), 'hop dong')
        viet(os.path.join(cuong, '3_DaXong', 'BC mau.docx'), 'bao cao')
        viet(os.path.join(duyet, 'BaoGia', 'BG da duyet.docx'), 'ban da duyet')
        chu = os.path.join(TMP, 'drive-chu-thu-muc')                                    # Drive của chủ: bàn NhanvienA, tài khoản đọc không thấy
        viet(os.path.join(chu, 'Cong ty', '01_LamViec_NhanSu', 'NhanvienA', '1_DangLam', 'Rieng NhanvienA.docx'), 'rieng')
        self.addCleanup(shutil.rmtree, chu, True)
        luu = os.path.join(KHO, 'Luu-tru', '_Drive-ban')
        shutil.rmtree(luu, ignore_errors=True)
        self.addCleanup(shutil.rmtree, luu, True)
        nv = os.path.join(KHO, 'Nhan-vien', 'Cuong')
        if not os.path.isdir(nv):
            os.makedirs(nv)
            self.addCleanup(shutil.rmtree, nv, True)
        r = ph.lam('chon', tt, '01_LamViec_NhanSu/Cuong; 02_BaoCao_DaDuyet')
        self.assertIn('msg', r, r)
        ma_cuong = self.ma_thu_muc(cuong)
        self.assertEqual([(ng['noi'], ng['dich'], ng.get('con'), ng.get('folder_id')) for ng in ph._doc_so()['nguon']],
                         [('ma', '01_LamViec_NhanSu', 'Cuong', ma_cuong), ('chia-se', '02_BaoCao_DaDuyet', None, None)])
        self.cho(ph)
        tt = ph.kiem(None, now)
        self.cho(ph)
        tt = ph.kiem(None, now + 30)
        self.assertEqual((tt['ma'], tt['xong'] > 0), (0, True))
        theo_ma = [l for l in self.lenh if l[1] in ('copy', 'lsjson') and '--drive-root-folder-id' in l]
        self.assertTrue(theo_ma)
        for l in theo_ma:                                                                # kéo theo mã, ở gốc của chính thư mục bàn
            self.assertEqual((l[2], l[l.index('--drive-root-folder-id') + 1]), ('tailieu:', ma_cuong))
            self.assertNotIn('--drive-shared-with-me', l)
        self.assertFalse(any('NhanvienA' in ' '.join(l) or chu in ' '.join(l) for l in self.lenh))
        co = sorted(os.path.relpath(os.path.join(d, f), self.goc).replace(os.sep, '/') for d, _c, fs in os.walk(self.goc) for f in fs if not f.startswith('_'))
        self.assertEqual(co, ['01_LamViec_NhanSu/Cuong/1_DangLam/BG mau.docx', '01_LamViec_NhanSu/Cuong/2_ChoDuyet/HD mau.docx',
                              '01_LamViec_NhanSu/Cuong/3_DaXong/BC mau.docx', '02_BaoCao_DaDuyet/BaoGia/BG da duyet.docx'])
        so = phien_ban.doc(KHO)['tep']
        self.assertEqual(sorted((t['ban'][-1]['o'][-1]['drive'], t['ban'][-1]['o'][-1]['tt']) for t in so.values()),
                         [('01_LamViec_NhanSu/Cuong/1_DangLam/BG mau.docx', 'dang-lam'), ('01_LamViec_NhanSu/Cuong/2_ChoDuyet/HD mau.docx', 'cho-duyet'),
                          ('01_LamViec_NhanSu/Cuong/3_DaXong/BC mau.docx', 'da-xong'), ('02_BaoCao_DaDuyet/BaoGia/BG da duyet.docx', 'da-duyet')])
        self.assertEqual(ph.ghim()['01_LamViec_NhanSu'], {'cuong': 'Cuong'})
        cu_g = tai_lieu.DRIVE_GHIM
        tai_lieu.DRIVE_GHIM = ph.ghim
        try:
            self.assertEqual(tai_lieu.chu_drive(KHO)(os.path.join('Luu-tru', '_Drive', '01_LamViec_NhanSu', 'Cuong', '1_DangLam', 'BG mau.docx')), 'Cuong')
        finally:
            tai_lieu.DRIVE_GHIM = cu_g
        bg = os.path.join(self.goc, '01_LamViec_NhanSu', 'Cuong', '1_DangLam', 'BG mau.docx')
        viet(os.path.join(cuong, '1_DangLam', 'BG mau.docx'), 'bao gia 120 trieu')          # Cuong sửa: phiên bản mới, bản cũ còn
        ph.lam('keo', tt)
        ph.kiem(None, now + 900)
        self.cho(ph)
        fid = next(m for m, t in phien_ban.doc(KHO)['tep'].items() if t['ban'][-1]['ten'] == 'BG mau.docx')
        vs = phien_ban.doc(KHO)['tep'][fid]['ban']
        self.assertEqual([phien_ban.ban_dung(KHO, v) for v in vs], [True, True])
        with open(bg, encoding='utf-8') as f:
            self.assertEqual(f.read(), 'bao gia 120 trieu')
        viet(os.path.join(cuong, '1_DangLam', 'BG mau.docx'), 'bao gia 130 trieu')          # dán link: lấy riêng file đó, theo mã thư mục bàn
        ph._xong_keo = 0
        self.assertEqual(ph.theo_link(fid, now + 960), ('cho', None))
        self.cho(ph)
        mot = [l for l in self.lenh if '--files-from-raw' in l][-1]
        self.assertEqual((mot[2], mot[3], mot[mot.index('--drive-root-folder-id') + 1]), ('tailieu:', os.path.dirname(os.path.dirname(bg)), ma_cuong))
        with open(bg, encoding='utf-8') as f:
            self.assertEqual(f.read(), 'bao gia 130 trieu')
        nguon_cu = list(ph._doc_so()['nguon'])
        for cau, ld in (('01_LamViec_NhanSu/NhanvienA', 'không thuộc phạm vi thí điểm'), ('Cong ty/01_LamViec_NhanSu/An', 'không thuộc phạm vi thí điểm')):
            self.assertIn(ld, ph.lam('chon', tt, cau)['error'])
        chi[0] = []
        self.assertIn('Không thấy thư mục bàn “NhanvienA”', ph.lam('chon', tt, '01_LamViec_NhanSu/NhanvienA')['error'])    # không được chia sẻ: không thấy
        ra_goc = self.rclone_ra

        def hai_cuong(lenh, het_gio):                                                   # hai thư mục cùng tên Cuong xem được: không đoán
            ma, ra = ra_goc(lenh, het_gio)
            j = json.loads(ra.decode('utf-8')) if ma == 0 and '--dirs-only' in lenh else None
            if isinstance(j, list) and any(x['Name'] == 'Cuong' for x in j):
                j.append({'Path': 'Cuong', 'Name': 'Cuong', 'Size': -1, 'IsDir': True, 'ID': 'dirkhac' + '0' * 20})
                return 0, json.dumps(j).encode('utf-8')
            return ma, ra
        ph.chay_ra = hai_cuong
        self.assertIn('Thấy 2 thư mục tên “Cuong”', ph.lam('chon', tt, '01_LamViec_NhanSu/Cuong')['error'])
        ph.chay_ra = ra_goc
        self.assertEqual(ph._doc_so()['nguon'], nguon_cu)                               # lỗi thì không đổi lựa chọn nào
        chi[0] = ['Cuong']
        shutil.rmtree(cuong)                                                            # mất quyền thư mục bàn: lượt kéo hỏng, không kéo rộng hơn
        n = len(self.lenh)
        ph.lam('keo', tt)
        ph.kiem(None, now + 1800)
        self.cho(ph)
        tt = ph.kiem(None, now + 1830)
        self.assertNotEqual(tt['ma'], 0)
        self.assertEqual(ph.the(tt, now + 1830)['pill'], 'Kéo hỏng')
        moi = self.lenh[n:]
        self.assertFalse(any('+ /Cuong/**' in l for l in moi))                         # không đi tìm lại thư mục bàn ở chỗ khác
        self.assertTrue(all('--drive-root-folder-id' in l for l in moi if l[1] in ('copy', 'lsjson') and '01_LamViec_NhanSu' in l[3:4] + [l[2]]))
        self.assertTrue(os.path.isfile(bg))                                             # bản đã kéo về vẫn còn, sổ không ghi là mất
        self.assertEqual(phien_ban.doc(KHO)['tep'][fid].get('mat'), 0)

    def test_tai_khoan_chu_go_du_duong_dan_khong_tim_thu_muc_cung_ten_cho_khac(self):
        """Tài khoản chủ thấy cả đường dẫn trong Drive của tôi. Gõ đủ "Cong ty/01_LamViec_NhanSu/Cuong": máy lấy mã đúng thư mục trong thư mục cha
        đó, dù Được chia sẻ với tôi có một thư mục khác cũng tên Cuong. Thư mục cha có mà không thấy thư mục bàn (bị đổi tên, gõ sai) thì báo lỗi,
        không tìm thư mục cùng tên ở Được chia sẻ với tôi, lựa chọn đang có giữ nguyên."""
        ph, now = self.phong(chi_ban=lambda: ['Cuong']), self.T0
        tt = self.dang_nhap(ph, now)
        cha = os.path.join(self.xa, 'Cong ty', '01_LamViec_NhanSu')
        viet(os.path.join(cha, 'Cuong', '1_DangLam', 'BG mau.docx'), 'bao gia')
        viet(os.path.join(cha, 'NhanvienA', '1_DangLam', 'Rieng.docx'), 'rieng')
        viet(os.path.join(self.xa_cs, 'Cuong', 'Khac cung ten.docx'), 'thu muc khac cung ten')
        r = ph.lam('chon', tt, 'Cong ty/01_LamViec_NhanSu/Cuong')
        self.assertIn('msg', r, r)
        ma_cuong = self.ma_thu_muc(os.path.join(cha, 'Cuong'))
        self.assertEqual(ph._doc_so()['nguon'][0]['folder_id'], ma_cuong)
        self.assertNotEqual(ma_cuong, self.ma_thu_muc(os.path.join(self.xa_cs, 'Cuong')))
        self.doi_ten_xa(os.path.join(cha, 'Cuong'), os.path.join(cha, 'Cuong cu'))       # thư mục bàn bị đổi tên trên Drive, thư mục cha vẫn có
        n = len(self.lenh)
        r = ph.lam('chon', tt, 'Cong ty/01_LamViec_NhanSu/Cuong')
        self.assertIn('Không thấy thư mục bàn “Cuong” trong “Cong ty/01_LamViec_NhanSu” (Drive của tôi)', r.get('error', ''), r)
        self.assertFalse(any('--drive-shared-with-me' in l for l in self.lenh[n:]))      # không đi tìm ở Được chia sẻ với tôi
        self.assertEqual(ph._doc_so()['nguon'][0]['folder_id'], ma_cuong)               # lỗi thì không đổi lựa chọn

    def test_thu_muc_ban_theo_bang_dieu_khien_nhan_su(self):
        """drive_bang_nhan_su: trước mỗi lượt kéo máy đọc bảng điều khiển nhân sự (Sheet ở gốc Drive của tôi, đúng tên, đúng mã), tự đặt thư mục bàn
        theo mã: chỉ dòng ĐỦ / ĐÃ LÀM, chỉ khi mã đúng là thư mục con duy nhất mang tên bàn trong 01_LamViec_NhanSu; drive_chi_ban là trần. Chưa đọc
        được bảng thì không kéo bàn nào; bảng hỏng sau đó thì giữ nguyên và báo; bảng hết bàn thì thôi kéo. Gmail trong bảng không đi đâu cả."""
        import csv
        import io
        from thienkhu import phien_ban
        ten, ma_bang = 'Bảo Long - Thư mục nhân sự (quản trị)', '11CUx9iRsoIuG9koGnTJBBc6Z7PNhP-sqlV9ZgZ44Gug'
        cha = os.path.join(self.xa, 'Cong ty', '01_LamViec_NhanSu')
        viet(os.path.join(cha, 'Cuong', '1_DangLam', 'BG mau.docx'), 'bao gia')
        viet(os.path.join(cha, 'NhanvienA', '1_DangLam', 'Rieng NhanvienA.docx'), 'rieng')
        viet(os.path.join(cha, 'An', '1_DangLam', 'Cua An.docx'), 'an')
        ma01, ma_cuong, ma_td, ma_an = (self.ma_thu_muc(p) for p in (cha, os.path.join(cha, 'Cuong'), os.path.join(cha, 'NhanvienA'), os.path.join(cha, 'An')))
        luu = os.path.join(KHO, 'Luu-tru', '_Drive-ban')
        shutil.rmtree(luu, ignore_errors=True)
        self.addCleanup(shutil.rmtree, luu, True)
        cot = ['Bàn', 'Gmail nhân sự', 'Mã thư mục bàn', 'Trạng thái', 'Lúc kiểm', 'Dấu (máy dùng)']
        bang, ma_tim = [None], [ma_bang]

        def ra(lenh, het_gio):
            if lenh[1] == 'cat':
                self.lenh.append(lenh)
                if lenh[2] != 'tailieu:' + ten + '.csv' or bang[0] is None:
                    return 3, b''
                s = io.StringIO()
                csv.writer(s).writerows(bang[0])
                return 0, s.getvalue().encode('utf-8')
            if lenh[1] == 'lsjson' and '--files-only' in lenh and '--max-depth' in lenh:
                self.lenh.append(lenh)
                return 0, json.dumps([{'Path': ten + '.csv', 'Name': ten + '.csv', 'Size': -1, 'IsDir': False, 'ID': ma_tim[0]}], ensure_ascii=False).encode('utf-8')
            return self.rclone_ra(lenh, het_gio)

        def dong(ban, email, ma, tt):
            return [ban, email, ma, tt, '22/11/2026 18:00', '{"fp":"x","luc":1}']
        bang[0] = [cot, dong('Cuong', 'cuong.thu@gmail.com', ma_cuong, 'ĐỦ: Cuong (%s); Cuong/1_DangLam.' % ma_cuong),
                   dong('NhanvienA', '', ma_td, 'CHỜ (tự động đang tắt). Khi bật sẽ: tạo NhanvienA/2_ChoDuyet.'),
                   dong('An', 'an@gmail.com', 'dirgiamao' + '0' * 16, 'ĐÃ LÀM: đã tạo An (dirgiamao).'),          # mã không phải thư mục An thật
                   dong('Khac', 'khac@gmail.com', ma_an, 'ĐỦ: Khac.')]                                                # mã của thư mục mang tên khác
        chi, cf = [[]], [{'bang': ma_bang, 'ten': ten, 'thu_muc': ma01}]
        ph, now = self.phong(chi_ban=lambda: chi[0], bang_nhan_su=lambda: cf[0], chay_ra=ra), self.T0
        tt = self.dang_nhap(ph, now)
        self.assertIsNone(ph.ds_chi_ban())                                              # chưa đọc bảng: chưa kéo bàn nào
        self.assertIn('chưa đọc được bảng', ph.the(tt, now)['detail'])

        def keo(t):
            ph.lam('keo', ph.kiem(None, t))
            ph.kiem(None, t)
            self.cho(ph)
            return ph.kiem(None, t + 30)
        tt = keo(now)
        nguon = lambda: [(ng['noi'], ng['dich'], ng.get('con'), ng.get('folder_id')) for ng in ph._doc_so()['nguon']]
        self.assertEqual(nguon(), [('ma', '01_LamViec_NhanSu', 'Cuong', ma_cuong)])
        self.assertEqual(ph.ds_chi_ban(), ['Cuong'])
        co = lambda: sorted(os.path.relpath(os.path.join(d, f), self.goc).replace(os.sep, '/') for d, _c, fs in os.walk(self.goc) for f in fs if not f.startswith('_'))
        self.assertEqual(co(), ['01_LamViec_NhanSu/Cuong/1_DangLam/BG mau.docx'])
        doc = [l for l in self.lenh if l[1] == 'cat']
        self.assertEqual(doc[0][:5], ['rclone', 'cat', 'tailieu:' + ten + '.csv', '--drive-export-formats', 'csv'])
        for l in self.lenh:                                                             # chỉ lệnh đọc
            self.assertIn(l[1], ('lsjson', 'cat', 'copy', 'config', 'lsf', 'backend'), l)
            if l[1] == 'copy':
                self.assertNotIn(':', l[3][2:] if os.name == 'nt' else l[3])           # chép về ổ máy chủ, không chép lên Drive
        self.assertIn('đang kéo 1 bàn (Cuong)', ph.the(tt, now + 30)['detail'])
        tat_ca = json.dumps([ph._doc_ma(), ph._doc_so(), phien_ban.doc(KHO), tt, ph.the(tt, now + 30), ph.can_de_y(tt, now + 30)], ensure_ascii=False)
        for x in ('@gmail.com', 'Rieng NhanvienA', 'Cua An', 'dirgiamao'):
            self.assertNotIn(x, tat_ca)

        bang[0][2] = dong('NhanvienA', 'td@gmail.com', ma_td, 'ĐÃ LÀM: đã cấp quyền.')         # NhanvienA xong, nhưng trần drive_chi_ban chỉ có Cuong
        chi[0] = ['Cuong']
        tt = keo(now + 1000)
        self.assertEqual(nguon(), [('ma', '01_LamViec_NhanSu', 'Cuong', ma_cuong)])
        self.assertIn('1 bàn khác trong bảng chưa kéo vì ngoài drive_chi_ban', ph.the(tt, now + 1030)['detail'])
        chi[0] = []                                                                     # bỏ trần: kéo đủ các bàn của bảng
        tt = keo(now + 2000)
        self.assertEqual(nguon(), [('ma', '01_LamViec_NhanSu', 'Cuong', ma_cuong), ('ma', '01_LamViec_NhanSu', 'NhanvienA', ma_td)])
        self.assertEqual(co(), ['01_LamViec_NhanSu/Cuong/1_DangLam/BG mau.docx', '01_LamViec_NhanSu/NhanvienA/1_DangLam/Rieng NhanvienA.docx'])

        truoc = nguon()
        for hong, ld in ((lambda: bang.__setitem__(0, None), 'không đọc được bảng'),
                         (lambda: ma_tim.__setitem__(0, 'saibang' + '0' * 20), 'không thấy đúng bảng'),
                         (lambda: bang.__setitem__(0, [['Cột khác']]), 'bảng không đúng mẫu')):
            luu_bang, luu_ma = bang[0], ma_tim[0]
            hong()
            tt = keo(now + 3000)
            self.assertEqual(nguon(), truoc, ld)                                        # bảng hỏng: giữ nguyên các bàn đang kéo
            self.assertIn(ld, tt['bang']['loi'])
            self.assertIn('giữ nguyên danh sách đang kéo', ph.the(tt, now + 3030)['detail'])
            self.assertIn('drive-bang', [x['ma'] for x in ph.can_de_y(tt, now + 3030)])
            bang[0], ma_tim[0] = luu_bang, luu_ma
        bang[0] = [cot, dong('Cuong', 'cuong.thu@gmail.com', ma_cuong, 'LỖI: Phạm vi.')]   # bảng không còn bàn nào xong: thôi kéo thư mục bàn
        n = len(self.lenh)
        tt = keo(now + 4000)
        self.assertEqual(nguon(), [])
        self.assertIsNone(ph.ds_chi_ban())
        self.assertFalse(any(l[1] == 'copy' for l in self.lenh[n:]))
        self.assertTrue(os.path.isfile(os.path.join(self.goc, '01_LamViec_NhanSu', 'Cuong', '1_DangLam', 'BG mau.docx')))    # bản đã kéo về vẫn còn
        cf[0] = {'bang': ma_bang, 'ten': 'a/b', 'thu_muc': ma01}                        # cấu hình hỏng: không kéo bàn nào
        self.assertIsNone(ph.ds_chi_ban())
        self.assertIn('drive_bang_nhan_su trong cau-hinh.json không dùng được', ph.the(ph.kiem(None, now + 5000), now + 5000)['detail'])

    def test_thi_diem_chi_keo_thu_muc_ban_duoc_chon(self):
        """drive_chi_ban = ["Cuong"]: trong 01_LamViec_NhanSu chỉ thư mục bàn Cuong về máy chủ; bàn khác không tải, không vào sổ mã, sổ phiên bản,
        không lấy được theo link; thư mục đã duyệt kéo trọn; ngăn của từng phiên bản vẫn đúng. Tên bàn hỏng thì không kéo gì từ thư mục làm việc."""
        from thienkhu import phien_ban
        chi = [['Cuong']]
        ph, now = self.phong(chi_ban=lambda: chi[0]), self.T0
        tt = self.dang_nhap(ph, now)
        lam, duyet = os.path.join(self.xa, 'Cong ty', '01_LamViec_NhanSu'), os.path.join(self.xa, 'Cong ty', '02_BaoCao_DaDuyet')
        viet(os.path.join(lam, 'Cuong', '1_DangLam', 'BG mau nghiem thu.docx'), 'bao gia 100 trieu')
        viet(os.path.join(lam, 'Cuong', '2_ChoDuyet', 'HD mau.docx'), 'hop dong')
        viet(os.path.join(lam, 'NhanvienA', '1_DangLam', 'Ngoai pham vi.docx'), 'khong duoc keo')
        viet(os.path.join(lam, 'Ghi chu chung.docx'), 'khong thuoc ban nao')
        viet(os.path.join(duyet, 'BaoGia', 'BG da duyet.docx'), 'ban da duyet')
        luu = os.path.join(KHO, 'Luu-tru', '_Drive-ban')
        shutil.rmtree(luu, ignore_errors=True)
        self.addCleanup(shutil.rmtree, luu, True)
        self.assertIn('msg', ph.lam('chon', tt, 'Cong ty/01_LamViec_NhanSu; Cong ty/02_BaoCao_DaDuyet'))
        self.cho(ph)
        tt = ph.kiem(None, now)
        self.cho(ph)
        tt = ph.kiem(None, now + 30)
        keo = [l for l in self.lenh if l[1] in ('copy', 'lsjson')]
        for l in keo:                                                                   # luật lọc chỉ ở thư mục làm việc, ở mọi lệnh kéo và liệt kê
            if l[2].endswith('01_LamViec_NhanSu'):
                self.assertEqual(l[l.index('--filter'):l.index('--filter') + 4], ['--filter', '+ /Cuong/**', '--filter', '- **'], l)
            else:
                self.assertNotIn('--filter', l)
        co = sorted(os.path.relpath(os.path.join(d, f), self.goc).replace(os.sep, '/') for d, _c, fs in os.walk(self.goc) for f in fs if not f.startswith('_'))
        self.assertEqual(co, ['01_LamViec_NhanSu/Cuong/1_DangLam/BG mau nghiem thu.docx', '01_LamViec_NhanSu/Cuong/2_ChoDuyet/HD mau.docx',
                              '02_BaoCao_DaDuyet/BaoGia/BG da duyet.docx'])
        tat_ca = json.dumps([ph._doc_ma(), ph._doc_so(), phien_ban.doc(KHO)], ensure_ascii=False)
        for x in ('NhanvienA', 'Ngoai pham vi', 'Ghi chu chung'):                         # không tải, không ghi tên, không ghi mã
            self.assertNotIn(x, tat_ca)
        self.assertEqual([f for d, _c, fs in os.walk(KHO) for f in fs if 'Ngoai pham vi' in f], [])
        tt_ban = sorted((v['o'][-1]['drive'], v['o'][-1]['tt']) for t in phien_ban.doc(KHO)['tep'].values() for v in t['ban'])
        self.assertEqual(tt_ban, [('01_LamViec_NhanSu/Cuong/1_DangLam/BG mau nghiem thu.docx', 'dang-lam'), ('01_LamViec_NhanSu/Cuong/2_ChoDuyet/HD mau.docx', 'cho-duyet'),
                                  ('02_BaoCao_DaDuyet/BaoGia/BG da duyet.docx', 'da-duyet')])
        ngoai = self.ma_gia(os.path.relpath(os.path.join(lam, 'NhanvienA', '1_DangLam', 'Ngoai pham vi.docx'), self.xa))
        self.assertEqual(ph.theo_link(ngoai, now + 60), ('cho', None))                 # link file ngoài phạm vi: máy kéo lại theo luật lọc ...
        self.cho(ph)
        self.assertEqual(ph.theo_link(ngoai, now + 60), ('khong', None))               # ... vẫn không thấy mã đó: không lấy
        self.assertEqual([f for d, _c, fs in os.walk(KHO) for f in fs if 'Ngoai pham vi' in f], [])
        self.assertIn('chỉ kéo thư mục bàn Cuong (drive_chi_ban)', ph.the(tt, now + 30)['detail'])
        for hong in (['*'], ['../NhanvienA'], ['Cuong', 'a/b'], 'Cuong{,NhanvienA}', 7):         # tên không viết thành luật lọc an toàn được: không kéo gì
            chi[0] = hong
            self.assertEqual(ph._loc({'duong': 'Cong ty/01_LamViec_NhanSu', 'dich': '01_LamViec_NhanSu', 'noi': 'toi'}), ['--filter', '- **'], hong)
        self.assertIn('drive_chi_ban trong cau-hinh.json không dùng được', ph.the(ph.kiem(None, now + 90), now + 90)['detail'])
        chi[0] = 'Cuong'
        self.assertEqual(ph.ds_chi_ban(), ['Cuong'])
        chi[0] = []
        self.assertEqual(ph._loc({'duong': 'Cong ty/01_LamViec_NhanSu', 'dich': '01_LamViec_NhanSu', 'noi': 'toi'}), [])   # không đặt: như cũ, mọi bàn

    def test_dang_nhap_rieng_chi_doc_chon_thu_muc_roi_moi_dem_keo_mot_lan(self):
        ph, now = self.phong(), self.T0
        tt = ph.kiem(None, now)
        self.assertEqual((ph.the(tt, now)['pill'], [x[0] for x in ph.lenh(tt)], ph.can_de_y(tt, now), ph.bao_cao(tt)), ('Chưa đăng nhập', ['noi'], [], ''))
        self.assertIn('msg', ph.lam('noi', tt))
        for _ in range(200):
            if not ph._noi_khoa.locked():
                break
            time.sleep(0.01)
        self.assertEqual(self.lenh[:2], [['rclone', 'config', 'create', 'tailieu', 'drive', 'scope=drive.readonly', 'client_id=' + self.UNG_DUNG[0],
                                          'client_secret=' + self.UNG_DUNG[1]],                                     # lần đăng nhập riêng, chỉ đọc, ứng dụng riêng
                                         ['rclone', 'lsjson', 'tailieu:', '--dirs-only', '--no-mimetype', '--no-modtime', '--drive-skip-shortcuts']])   # đọc được, không phải tài khoản sao lưu
        tt = ph.kiem(tt, now)
        self.assertEqual((ph.the(tt, now)['pill'], [x[0] for x in ph.lenh(tt)]), ('Chưa chọn thư mục', ['chon', 'ngat']))
        self.assertIn('dấu ;', [x for x in ph.lenh(tt) if x[0] == 'chon'][0][2])
        for xau in ('', '   ', '..', 'a/../b', '/', 'x' * 201, 'a\x01b', ';'.join('t%d' % i for i in range(9))):
            self.assertIn('error', ph.lam('chon', tt, xau), xau)
        viet(os.path.join(self.xa, 'Tai lieu cong ty', 'Hop dong', 'HD 01 Hoa Phat.docx'), 'bản một')
        viet(os.path.join(self.xa, 'Tai lieu cong ty', 'Bang gia.xlsx'), 'giá tháng 11')
        self.lenh.clear()
        r = ph.lam('chon', tt, '  \\Tai lieu  cong ty/ ')
        self.assertIn('“Tai lieu cong ty” (Drive của tôi)', r['msg'])
        self.assertEqual(self.lenh, [['rclone', 'lsf', 'tailieu:Tai lieu cong ty', '--dirs-only', '--max-depth', '1']])     # hỏi Drive cho chắc là có thư mục đó
        with open(os.path.join(self.goc, '_so.json'), encoding='utf-8') as f:
            self.assertEqual(json.load(f)['nguon'], [{'ten': 'Tai lieu cong ty', 'duong': 'Tai lieu cong ty', 'noi': 'toi', 'dich': 'Tai lieu cong ty'}])
        self.lenh.clear()
        tt = ph.kiem(tt, now)                                                     # chọn xong là kéo ngay, không chờ tới đêm
        self.cho(ph)
        dich, cu_ngay = os.path.join(self.goc, 'Tai lieu cong ty'), os.path.join(self.cu, '2026-11-16', 'Tai lieu cong ty')
        bo = ['--exclude', '*.{%s}' % ','.join(tai_lieu.DUOI_CHAY), '--ignore-case']          # file chạy được: không kéo, không liệt kê
        self.assertEqual(self.lenh, [['rclone', 'lsjson', 'tailieu:Tai lieu cong ty', '--dirs-only', '--no-mimetype', '--no-modtime', '--drive-skip-shortcuts'],   # mã thư mục con
                                     ['rclone', 'lsjson', 'tailieu:', '--dirs-only', '--no-mimetype', '--no-modtime', '--drive-skip-shortcuts'],   # mã chính thư mục đã chọn
                                     ['rclone', 'copy', 'tailieu:Tai lieu cong ty', dich, '--backup-dir', cu_ngay, '--drive-export-formats', 'docx,xlsx,pptx', '--drive-skip-shortcuts', '--transfers', '4'] + bo,
                                     ['rclone', 'lsjson', 'tailieu:Tai lieu cong ty', '-R', '--files-only', '--no-mimetype', '--drive-export-formats', 'docx,xlsx,pptx', '--drive-skip-shortcuts'] + bo])
        nk = os.path.join(TMP, 'nhat-ky-rclone', 'drive.log')                     # có đặt file nhật ký thì thư mục của nó được tạo trước, vì rclone không tự tạo
        self.assertEqual(self.phong(nhat_ky=nk).lenh_keo('rclone', 'A', '2026-11-16')[-4:], ['--log-file', nk, '--log-level', 'NOTICE'])
        tt = ph.kiem(tt, now + 60)
        self.cho(ph)
        self.assertEqual((len(self.lenh), tt['ma'], tt['tong'], tt['cu'], ph.the(tt, now + 60)['pill'], [x[0] for x in ph.lenh(tt)]), (4, 0, 2, 0, 'Đã kéo', ['keo', 'mo', 'chon', 'ngat']))
        self.lenh.clear()
        dem = now + 12 * 3600                                                     # 22 giờ: hôm nay đã kéo rồi, không kéo nữa
        ph.kiem(tt, dem)
        self.cho(ph)
        self.assertEqual(self.lenh, [])
        lo = json.dumps([tt, ph.the(tt, dem + 60), phong.mo_ta(ph, tt, dem + 60)], ensure_ascii=False)
        self.assertTrue('Hoa Phat' not in lo and 'Bang gia' not in lo and 'Tai lieu cong ty' not in lo)   # thẻ đi cả về máy nhân viên: không tên file, không tên thư mục
        # hôm sau: trên Drive một file bị sửa, một file bị xoá
        viet(os.path.join(self.xa, 'Tai lieu cong ty', 'Hop dong', 'HD 01 Hoa Phat.docx'), 'bản hai, ai đó vừa sửa giá')
        os.remove(os.path.join(self.xa, 'Tai lieu cong ty', 'Bang gia.xlsx'))
        mai = dem + 86400
        ph.kiem(tt, mai)
        self.cho(ph)
        tt = ph.kiem(tt, mai + 60)
        doc = lambda *p: self.doc_tho(os.path.join(*p)).decode('utf-8')          # noqa: E731
        self.assertEqual(doc(dich, 'Hop dong', 'HD 01 Hoa Phat.docx'), 'bản hai, ai đó vừa sửa giá')
        self.assertEqual(doc(self.cu, '2026-11-17', 'Tai lieu cong ty', 'Hop dong', 'HD 01 Hoa Phat.docx'), 'bản một')   # bản cũ được giữ theo ngày
        self.assertEqual(doc(self.rut, '2026-11-17', 'Tai lieu cong ty', 'Bang gia.xlsx'), 'giá tháng 11')   # file bị xoá trên Drive vẫn còn ở công ty, trong kho đã rút
        self.assertFalse(os.path.exists(os.path.join(dich, 'Bang gia.xlsx')))                                     # ... nên không còn ra khi tìm
        self.assertEqual((tt['tong'], tt['cu']), (1, 1))
        self.assertIn('msg', ph.lam('mo', tt))
        self.assertEqual(self.mo, [self.goc])
        self.assertFalse(any('_Drive' in k for k in srv.walk()))                  # thư mục kéo về không thành hồ sơ của ai
        # kéo hỏng thì báo, và phòng mới (máy chủ khởi động lại) đọc lại lựa chọn cũ
        self.ma[0] = 3
        self.assertIn('msg', ph.lam('keo', tt))
        ph.kiem(tt, mai + 120)
        self.cho(ph)
        tt = ph.kiem(tt, mai + 180)
        self.assertEqual((tt['ma'], ph.the(tt, mai + 180)['pill'], [(w['ma'], w['do']['lenh']) for w in phong.dieu_can_de_y(ph, tt, mai + 180)]), (3, 'Kéo hỏng', [('drive-hong', 'keo')]))
        self.assertIn('không thấy thư mục đó trên Drive', ph.the(tt, mai + 180)['detail'])
        ph2 = self.phong(nhat_ky=nk)
        tt2 = ph2.kiem(None, mai + 200)
        self.assertEqual((tt2['chon'], tt2['ma'], tt2['tong']), (True, 3, 1))
        self.ma[0] = 0
        tre = ph2.kiem(dict(tt2, tu=mai), mai + 3 * 86400 - 12 * 3600)            # ba ngày sau, 10 giờ sáng, mà lần kéo cuối vẫn là lần hỏng
        self.assertIn('msg', ph2.lam('ngat', tre))
        self.assertEqual(self.lenh[-1], ['rclone', 'config', 'delete', 'tailieu'])
        tt = ph2.kiem(tre, mai + 3 * 86400)
        self.assertEqual((tt['noi'], ph2.the(tt, mai + 3 * 86400)['pill']), (False, 'Chưa đăng nhập'))
        self.assertTrue(os.path.exists(os.path.join(dich, 'Hop dong', 'HD 01 Hoa Phat.docx')))     # ngắt đăng nhập không đụng tới file đã kéo về
        self.co[0] = True
        ph2.lam('keo', ph2.kiem(tt, mai + 3 * 86400))
        ph2.kiem(tt, mai + 3 * 86400 + 60)
        self.cho(ph2)
        self.assertEqual((os.path.isdir(os.path.dirname(nk)), self.lenh[-1][-4:-2]), (True, ['--log-file', nk]))

    def test_nhan_su_lam_tren_drive_cong_ty_moi_nguoi_mot_thu_muc(self):
        """Nhân sự dùng Gmail thường, làm trong thư mục con của thư mục công ty: file là của bàn trùng tên thư mục con; xoá nhiều file thì báo."""
        ph, now = self.phong(lap=900), self.T0
        tt = self.dang_nhap(ph, now)
        for ai, ten in (('An', 'Bao gia thep T11.xlsx'), ('An', 'Bang luong T10.xlsx'), ('Bình', 'Bao gia nhom.xlsx'), ('Nguyen Van An', 'Ghi chu.docx')):
            viet(os.path.join(self.xa, 'Bao Long Scrap', ai, ten), 'nội dung ' + ten)
        for i in range(6):
            viet(os.path.join(self.xa, 'Bao Long Scrap', 'Bình', 'Nhap', 'nhap %d.docx' % i), 'nháp %d' % i)
        viet(os.path.join(self.xa, 'Bao Long Scrap', 'BaoCao_DaDuyet', 'Bao cao thang 10.docx'), 'báo cáo đã duyệt')
        viet(os.path.join(self.xa, 'Bao Long Scrap', 'BaoCao_DaDuyet', 'Bang luong tong hop T10.xlsx'), 'lương')
        ph.lam('chon', tt, 'Bao Long Scrap')
        ph.kiem(tt, now)
        self.cho(ph)
        tt = ph.kiem(tt, now + 60)
        db = os.path.join(tempfile.mkdtemp(dir=TMP), 'so.db')
        cu_pq, cu_db, cu_dc = tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_BAN, tai_lieu.DRIVE_CHUNG
        self.addCleanup(setattr, tai_lieu, 'PHAN_QUYEN', cu_pq)
        self.addCleanup(setattr, tai_lieu, 'DRIVE_BAN', cu_db)
        self.addCleanup(setattr, tai_lieu, 'DRIVE_CHUNG', cu_dc)
        tai_lieu.PHAN_QUYEN = lambda: {'An': [], 'Binh': []}
        tai_lieu.DRIVE_BAN = None
        tai_lieu.quet(KHO, db)
        chu = {d['ten']: d['chu'] for d in tai_lieu.theo_loai(db, '', 50) if d['khu'] == 'drive'}
        self.assertEqual((chu['Bao gia thep T11.xlsx'], chu['Bao gia nhom.xlsx'], chu['Ghi chu.docx']), ('An', 'Binh', ''))   # trùng tên bàn, không kể dấu
        tai_lieu.DRIVE_BAN = lambda: {'Nguyen Van An': 'An', 'X': 'Khong-co-ban'}
        tai_lieu.quet(KHO, db)                                                    # file không đổi mà drive_ban đổi: chủ đổi theo
        d = {d['ten']: d for d in tai_lieu.theo_loai(db, '', 50) if d['khu'] == 'drive'}
        self.assertEqual(d['Ghi chu.docx']['chu'], 'An')
        self.assertEqual((tai_lieu.quyen('An', d['Bang luong T10.xlsx']), tai_lieu.quyen('Binh', d['Bang luong T10.xlsx']),
                          tai_lieu.quyen('Binh', d['Bao gia thep T11.xlsx'])), ('thang', 'an', 'an'))          # của ai người nấy thấy
        self.assertEqual(tai_lieu.quyen('Binh', d['Bao cao thang 10.docx']), 'an')
        tai_lieu.DRIVE_CHUNG = lambda: ['BaoCao_DaDuyet']                         # thư mục chung của công ty: mọi bàn thấy, trừ giấy tờ nhạy cảm
        self.assertEqual((tai_lieu.quyen('Binh', d['Bao cao thang 10.docx']), tai_lieu.quyen('Binh', d['Bang luong tong hop T10.xlsx'])), ('thang', 'an'))
        self.assertEqual([w for w in ph.can_de_y(tt, now + 60) if w['ma'].startswith('drive-mat')], [])
        shutil.rmtree(os.path.join(self.xa, 'Bao Long Scrap', 'Bình', 'Nhap'))                 # Gmail thường: người tạo file vẫn xoá được
        os.remove(os.path.join(self.xa, 'Bao Long Scrap', 'An', 'Bao gia thep T11.xlsx'))
        ph.lam('keo', tt)
        ph.kiem(tt, now + 120)
        self.cho(ph)
        tt = ph.kiem(tt, now + 180)
        w = [x for x in ph.can_de_y(tt, now + 180) if x['ma'].startswith('drive-mat')]
        self.assertEqual(len(w), 1)
        self.assertIn('“Bình” mất 6 file', w[0]['text'])                                      # một file của An: dưới ngưỡng, không báo
        self.assertTrue(os.path.isfile(os.path.join(self.rut, '2026-11-16', 'Bao Long Scrap', 'Bình', 'Nhap', 'nhap 3.docx')))   # máy chủ vẫn giữ, trong kho đã rút
        self.assertEqual(self.phong().mat_trong_ngay(now + 180)[('Bao Long Scrap', 'Bình')], 6)    # máy chủ bật lại vẫn nhớ
        self.assertEqual([x for x in ph.can_de_y(tt, now + 2 * 86400) if x['ma'].startswith('drive-mat')], [])
        lo = json.dumps([tt, ph.the(tt, now + 180)], ensure_ascii=False)
        self.assertNotIn('Bình', lo)                                                            # thẻ đi cả về máy nhân viên: không tên thư mục

    def test_quyen_theo_ma_thu_muc_khong_theo_ten_va_khong_keo_file_chay(self):
        """Người được quyền sửa đổi được tên thư mục của mình trên Drive: tên không phải bằng chứng. Máy ghim tên theo mã thư mục; đổi tên thì file
        vẫn của bàn cũ và người điều hành được báo; hai thư mục trùng tên thì không của bàn nào. File chạy được không bao giờ về máy chủ."""
        ph, now = self.phong(), self.T0
        tt = self.dang_nhap(ph, now)
        cty = os.path.join(self.xa, 'Cong ty')
        viet(os.path.join(cty, 'An', 'Bao gia An.xlsx'), 'báo giá của An')
        viet(os.path.join(cty, 'An', 'Bang luong An T10.xlsx'), 'lương An')
        viet(os.path.join(cty, 'An', 'Bao gia.pdf.exe'), 'MZ')
        viet(os.path.join(cty, 'An', 'cai dat.BAT'), '@echo off')
        viet(os.path.join(cty, 'Bình', 'Bao gia Binh.xlsx'), 'báo giá của Bình')
        viet(os.path.join(cty, 'BaoCao_DaDuyet', 'Bao cao T10.docx'), 'báo cáo')
        cu = (tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_BAN, tai_lieu.DRIVE_CHUNG, tai_lieu.DRIVE_GHIM)
        self.addCleanup(lambda: [setattr(tai_lieu, k, v) for k, v in zip(('PHAN_QUYEN', 'DRIVE_BAN', 'DRIVE_CHUNG', 'DRIVE_GHIM'), cu)])
        tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_BAN = lambda: {'An': [], 'Binh': []}, None
        tai_lieu.DRIVE_CHUNG, tai_lieu.DRIVE_GHIM = lambda: ['BaoCao_DaDuyet'], ph.ghim
        db = os.path.join(tempfile.mkdtemp(dir=TMP), 'so.db')

        def keo(t):
            self.cho(ph)
            tt = ph.kiem(None, t)                 # lượt kéo còn chờ (chọn thư mục xong là kéo) chạy cho xong trước
            self.cho(ph)
            ph.lam('keo', tt)
            ph.kiem(None, t)
            self.cho(ph)
            tai_lieu.quet(KHO, db)
            return ph.kiem(None, t + 30), lambda p: tai_lieu.lay_duong(db, os.path.join('Luu-tru', '_Drive', *p.split('/'))) or {}

        ph.lam('chon', tt, 'Cong ty')
        tt, d = keo(now)
        self.assertTrue(any('--exclude' in l and '--ignore-case' in l for l in self.lenh if l[1] == 'copy'))
        self.assertEqual([f for _d, _c, fs in os.walk(self.goc) for f in fs if f.lower().endswith(('.exe', '.bat'))], [])   # không nằm trên máy chủ
        self.assertEqual((d('Cong ty/An/Bao gia An.xlsx')['chu'], d('Cong ty/Bình/Bao gia Binh.xlsx')['chu']), ('An', 'Binh'))
        self.assertEqual((tt['doi_ten'], [w for w in ph.can_de_y(tt, now + 30) if w['ma'].startswith(('drive-ten', 'drive-trung'))]), (0, []))

        self.doi_ten_xa(os.path.join(cty, 'An'), os.path.join(cty, 'Binh'))       # An đổi thư mục của mình thành tên bàn Bình, Bình đã có thư mục "Bình"
        tt, d = keo(now + 900)
        self.assertEqual((d('Cong ty/Binh/Bao gia An.xlsx')['chu'], d('Cong ty/Bình/Bao gia Binh.xlsx')['chu']), ('', ''))   # trùng tên: không của ai
        self.assertEqual(d('Cong ty/An/Bao gia An.xlsx'), {})                     # bản tên cũ: vào kho đã rút
        self.assertTrue(os.path.isfile(os.path.join(self.rut, '2026-11-16', 'Cong ty', 'An', 'Bao gia An.xlsx')))
        self.assertEqual(tai_lieu.quyen('Binh', d('Cong ty/Binh/Bang luong An T10.xlsx')), 'an')
        w = {x['ma'].split('-')[1]: x for x in ph.can_de_y(tt, now + 930) if x['ma'].startswith(('drive-ten', 'drive-trung'))}
        self.assertEqual(sorted(w), ['ten', 'trung'])
        self.assertIn('“An” bị đổi tên thành “Binh”', w['ten']['text'])
        self.assertEqual((w['ten']['lenh'], tt['doi_ten']), ('nhan-ten', 1))

        self.doi_ten_xa(os.path.join(cty, 'Binh'), os.path.join(cty, 'BaoCao DaDuyet'))   # đổi tiếp thành tên thư mục chung: không thành chung
        tt, d = keo(now + 1800)
        self.assertEqual(tai_lieu.quyen('Binh', d('Cong ty/BaoCao DaDuyet/Bao gia An.xlsx')), 'an')
        self.assertEqual(d('Cong ty/Bình/Bao gia Binh.xlsx')['chu'], 'Binh')

        self.doi_ten_xa(os.path.join(cty, 'BaoCao DaDuyet'), os.path.join(cty, 'Khach'))
        tt, d = keo(now + 2700)
        self.assertEqual(d('Cong ty/Khach/Bao gia An.xlsx')['chu'], 'An')          # đổi tên bao nhiêu lần vẫn của An
        self.assertEqual((tai_lieu.quyen('An', d('Cong ty/Khach/Bao gia An.xlsx')), tai_lieu.quyen('Binh', d('Cong ty/Khach/Bao gia An.xlsx')),
                          tai_lieu.quyen('Binh', d('Cong ty/BaoCao_DaDuyet/Bao cao T10.docx'))), ('thang', 'an', 'thang'))
        self.assertIn(('nhan-ten', 'Nhận tên mới của thư mục Drive'), ph.lenh(tt))
        self.assertIn('Đã nhận tên mới cho 1 thư mục', ph.lam('nhan-ten', tt)['msg'])                   # người điều hành nhận tên mới
        tai_lieu.quet(KHO, db)
        self.assertEqual(d('Cong ty/Khach/Bao gia An.xlsx')['chu'], '')             # Khach không phải bàn nào
        tt = ph.kiem(None, now + 2760)
        self.assertEqual((tt['doi_ten'], [w for w in ph.can_de_y(tt, now + 2760) if w['ma'].startswith(('drive-ten', 'drive-trung'))]), (0, []))
        self.assertEqual(self.phong().ghim()['Cong ty']['khach'], 'Khach')         # máy chủ bật lại vẫn nhớ
        self.assertNotIn('Khach', json.dumps([tt, ph.the(tt, now + 2760)], ensure_ascii=False))    # thẻ đi cả về máy nhân viên: không tên thư mục

    def test_kho_da_rut_file_khong_con_tren_drive_thi_khong_ai_tim_ra(self):
        """Nhân sự làm trong thư mục riêng, người duyệt đưa bản sao vào thư mục đã duyệt. File bị xoá, đổi tên, chuyển đi trên Drive thì máy chủ cất
        vào kho đã rút (không xoá) và không bàn nào tìm ra nữa. Một lượt mất quá nhiều file, hay Drive trả về thư mục rỗng, thì dừng chờ người điều hành."""
        ph, now = self.phong(), self.T0
        tt = self.dang_nhap(ph, now)
        lv, dd = os.path.join(self.xa, 'Cong ty', '01_LamViec'), os.path.join(self.xa, 'Cong ty', '02_DaDuyet')
        viet(os.path.join(lv, 'An', 'Bao gia Hoa Phat.xlsx'), 'giá 110 triệu, đang sửa')
        viet(os.path.join(lv, 'An', 'Nhap.docx'), 'nháp')
        viet(os.path.join(lv, 'Bình', 'Ghi chu.docx'), 'ghi chú của Bình')
        viet(os.path.join(dd, 'BaoGia', 'Bao gia Hoa Phat.xlsx'), 'giá 100 triệu, đã duyệt')
        for i in range(25):
            viet(os.path.join(dd, 'HopDong', 'HD %02d.docx' % i), 'hợp đồng %d' % i)
        cu = (tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_BAN, tai_lieu.DRIVE_CHUNG, tai_lieu.DRIVE_GHIM)
        self.addCleanup(lambda: [setattr(tai_lieu, k, v) for k, v in zip(('PHAN_QUYEN', 'DRIVE_BAN', 'DRIVE_CHUNG', 'DRIVE_GHIM'), cu)])
        tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_BAN = lambda: {'An': [], 'Binh': []}, None
        tai_lieu.DRIVE_CHUNG, tai_lieu.DRIVE_GHIM = lambda: ['02_DaDuyet'], ph.ghim         # cả thư mục đã chọn là chung
        db = os.path.join(tempfile.mkdtemp(dir=TMP), 'so.db')
        nk = []

        def keo(t):
            self.cho(ph)
            truoc = ph.kiem(None, t)
            self.cho(ph)
            ph.lam('keo', truoc)
            ph.kiem(None, t)
            self.cho(ph)
            tai_lieu.quet(KHO, db)
            moi = ph.kiem(None, t + 30)
            nk.extend(ph.su_kien(truoc, moi, t + 30))
            return moi, lambda p: tai_lieu.lay_duong(db, os.path.join('Luu-tru', '_Drive', *p.split('/')))

        def rut(p):
            return os.path.isfile(os.path.join(self.rut, '2026-11-16', *p.split('/')))

        ph.lam('chon', tt, 'Cong ty/01_LamViec; Cong ty/02_DaDuyet')
        tt, d = keo(now)
        nhap, duyet = d('01_LamViec/An/Bao gia Hoa Phat.xlsx'), d('02_DaDuyet/BaoGia/Bao gia Hoa Phat.xlsx')
        self.assertEqual((nhap['chu'], tai_lieu.quyen('An', nhap), tai_lieu.quyen('Binh', nhap)), ('An', 'thang', 'an'))     # bản làm việc: chỉ chủ thấy
        self.assertEqual((tai_lieu.quyen('Binh', duyet), tai_lieu.quyen('Binh', d('02_DaDuyet/HopDong/HD 03.docx'))), ('thang', 'thang'))   # đã duyệt: cả công ty
        ma = ph.ma_cong_ty()                    # mã của mọi thứ đã kéo về kho công ty: Bàn Việc không được kéo lại những mục này
        self.assertTrue({self.ma_thu_muc(dd), self.ma_thu_muc(lv), self.ma_thu_muc(os.path.join(dd, 'BaoGia')), self.ma_thu_muc(os.path.join(lv, 'An')),
                         self.ma_gia(os.path.join('Cong ty', '02_DaDuyet', 'BaoGia', 'Bao gia Hoa Phat.xlsx'))} <= ma)

        os.rename(os.path.join(lv, 'An', 'Nhap.docx'), os.path.join(lv, 'An', 'Nhap ban 2.docx'))     # đổi tên: bản tên cũ rút
        os.remove(os.path.join(dd, 'BaoGia', 'Bao gia Hoa Phat.xlsx'))                               # người duyệt xoá bản đã duyệt
        tt, d = keo(now + 900)
        self.assertEqual((d('01_LamViec/An/Nhap.docx'), d('02_DaDuyet/BaoGia/Bao gia Hoa Phat.xlsx')), (None, None))   # không còn trong mục lục
        self.assertEqual(d('01_LamViec/An/Nhap ban 2.docx')['chu'], 'An')
        self.assertTrue(rut('01_LamViec/An/Nhap.docx') and rut('02_DaDuyet/BaoGia/Bao gia Hoa Phat.xlsx'))   # vẫn giữ, không xoá
        self.assertFalse(os.path.exists(os.path.join(self.goc, '02_DaDuyet', 'BaoGia', 'Bao gia Hoa Phat.xlsx')))
        self.assertEqual(tai_lieu.tim(db, 'bao gia hoa phat')[0][0]['duong'].replace(os.sep, '/'), 'Luu-tru/_Drive/01_LamViec/An/Bao gia Hoa Phat.xlsx')
        self.assertTrue(any('rút 2 file' in x for x in nk))

        for i in range(22):                                                     # mất 22 trên 25 file cùng lúc: dừng, chưa rút gì
            os.remove(os.path.join(dd, 'HopDong', 'HD %02d.docx' % i))
        tt, d = keo(now + 1800)
        self.assertEqual(d('02_DaDuyet/HopDong/HD 05.docx')['chu'], '')
        self.assertEqual(tai_lieu.quyen('Binh', d('02_DaDuyet/HopDong/HD 05.docx')), 'thang')
        w = [x for x in ph.can_de_y(tt, now + 1830) if x['ma'].startswith('drive-rut')]
        self.assertEqual((len(w), w[0]['lenh'], tt['rut_cho']), (1, 'rut', 1))
        self.assertIn('22 trên 25 file', w[0]['text'])
        self.assertIn(('rut', 'Rút theo Drive'), ph.lenh(tt))
        self.assertIn('Luu-tru\\_Drive-rut', ph.lam('rut', tt)['msg'])        # người điều hành xem Drive rồi bấm
        tt, d = keo(now + 1860)
        self.assertEqual((d('02_DaDuyet/HopDong/HD 05.docx'), d('02_DaDuyet/HopDong/HD 23.docx')['chu']), (None, ''))
        self.assertTrue(rut('02_DaDuyet/HopDong/HD 05.docx'))
        self.assertEqual((tt['rut_cho'], [x for x in ph.can_de_y(tt, now + 1890) if x['ma'].startswith('drive-rut')]), (0, []))

        for f in os.listdir(os.path.join(lv, 'An')) + ['../Bình/Ghi chu.docx']:   # Drive trả về thư mục rỗng: không rút dù ít file
            os.remove(os.path.join(lv, 'An', f))
        tt, d = keo(now + 2700)
        self.assertEqual((tt['rut_cho'], d('01_LamViec/An/Nhap ban 2.docx')['chu']), (1, 'An'))
        self.assertEqual(self.phong()._doc_so()['rut_cho']['01_LamViec']['so'], 3)     # máy chủ bật lại vẫn nhớ
        self.assertNotIn('01_LamViec', json.dumps([tt, ph.the(tt, now + 2730)], ensure_ascii=False))   # thẻ đi cả về máy nhân viên: không tên thư mục

    def test_so_cu_mot_thu_muc_van_doc_duoc(self):
        os.makedirs(self.goc, exist_ok=True)
        with open(os.path.join(self.goc, '_so.json'), 'w', encoding='utf-8') as f:
            json.dump({'thu_muc': 'Cong ty/Tai lieu', 'lan': {'luc': 5, 'ma': 0, 'ngay': '2026-11-15'}}, f)
        ph = self.phong()
        self.assertEqual(ph._doc_so()['nguon'], [{'ten': 'Cong ty/Tai lieu', 'duong': 'Cong ty/Tai lieu', 'noi': 'toi', 'dich': 'Tai lieu'}])
        self.assertEqual(tai_lieu.drive_thu_muc(KHO), ['Tai lieu'])

    def test_tu_tim_thu_muc_o_ba_cho_nhieu_thu_muc_mot_lan(self):
        ph, now = self.phong(), self.T0
        tt = self.dang_nhap(ph, now)
        os.makedirs(os.path.join(self.xa, 'Hop dong'))                            # Drive của tôi
        os.makedirs(os.path.join(self.xa_cs, 'Ho so khach', 'Hop dong'))         # thư mục người khác chia sẻ cho tài khoản này
        os.makedirs(os.path.join(self.xa_tm, self.DRIVE_CHUNG, 'Ke toan'))       # Drive dùng chung "Công ty"
        r = ph.lam('chon', tt, 'Không có thư mục này; Hop dong')
        self.assertIn('thư mục “Không có thư mục này”', r['error'])
        self.assertNotIn('nguon', open(os.path.join(self.goc, '_so.json'), encoding='utf-8').read() if os.path.exists(os.path.join(self.goc, '_so.json')) else '')
        os.makedirs(os.path.join(self.goc, 'Ke toan'))                            # thư mục cũ trùng tên đang nằm ở kho: nguồn mới không chép đè vào
        r = ph.lam('chon', tt, 'Hop dong; Ho so khach/Hop dong; cong ty/Ke toan; Công ty; Được chia sẻ với tôi')
        self.assertIn('“Ho so khach/Hop dong” (Được chia sẻ với tôi)', r['msg'])
        ng = ph._doc_so()['nguon']
        self.assertEqual([(x['noi'], x['duong'], x['dich'], x.get('drive_id')) for x in ng],
                         [('toi', 'Hop dong', 'Hop dong', None), ('chia-se', 'Ho so khach/Hop dong', 'Hop dong (2)', None),
                          ('chung', 'Ke toan', 'Ke toan (2)', self.DRIVE_CHUNG), ('chung', '', 'Công ty', self.DRIVE_CHUNG), ('chia-se', '', 'Chia se voi toi', None)])
        self.assertEqual([phong_drive.TaiLieuDrive._co(x) for x in ng][1:3], [['--drive-shared-with-me'], ['--drive-team-drive', self.DRIVE_CHUNG]])
        self.assertEqual(sorted(tai_lieu.drive_thu_muc(KHO)), sorted(['Hop dong', 'Hop dong (2)', 'Ke toan (2)', 'Công ty', 'Chia se voi toi']))
        r2 = ph.lam('chon', tt, 'Ho so khach/Hop dong')                           # chọn lại: nguồn đã có giữ chỗ cũ ở kho
        self.assertIn('msg', r2)
        self.assertEqual([x['dich'] for x in ph._doc_so()['nguon']], ['Hop dong (2)'])

    def test_trong_gio_lam_keo_lai_moi_muoi_lam_phut(self):
        ph, now = self.phong(lap=900), self.T0
        tt = self.dang_nhap(ph, now)
        os.makedirs(os.path.join(self.xa, 'A'))
        ph.lam('chon', tt, 'A')
        dem = []
        for phut, gio_phut in ((0, '10:00'), (10, '10:10'), (16, '10:16'), (600, '20:00'), (12 * 60, '22:00'), (21 * 60 + 5, '07:05 hôm sau')):
            self.lenh.clear()
            tt = ph.kiem(tt, now + phut * 60)
            self.cho(ph)
            dem.append((gio_phut, sum(1 for x in self.lenh if x[1] == 'copy')))
        self.assertEqual(dem, [('10:00', 1), ('10:10', 0), ('10:16', 1), ('20:00', 0), ('22:00', 0), ('07:05 hôm sau', 1)])
        tt = ph.kiem(tt, now + (21 * 60 + 6) * 60)
        self.assertIn('mỗi 15 phút', ph.the(tt, now)['detail'])

    def test_dan_link_lay_dung_file_moi_nhat_va_khong_ra_ngoai_thu_muc_da_chon(self):
        ph, now = self.phong(), self.T0
        self.assertEqual(ph.theo_link('idkhongco1234567', now), ('chua', None))   # chưa đăng nhập, chưa chọn thư mục
        tt = self.dang_nhap(ph, now)
        bg = os.path.join(self.xa, 'Tai lieu', 'Bao gia', 'Bao gia%3A thep%3F T11.xlsx')      # trên Drive: "Bao gia: thep? T11.xlsx"
        viet(bg, 'giá thép 8.200')
        viet(os.path.join(self.xa, 'Rieng cua sep.docx'), 'ngoài thư mục chung')
        ph.lam('chon', tt, 'Tai lieu')
        tt = ph.kiem(tt, now)
        self.cho(ph)
        ma_bg, ma_rieng = self.ma_gia(os.path.join('Tai lieu', 'Bao gia', 'Bao gia%3A thep%3F T11.xlsx')), self.ma_gia('Rieng cua sep.docx')
        rel = ph.tim_ma(ma_bg)
        self.assertEqual(rel, os.path.join('Luu-tru', '_Drive', 'Tai lieu', 'Bao gia', 'Bao gia： thep？ T11.xlsx'))   # tên trên ổ là tên rclone đã đổi ký tự
        self.assertEqual(ph.theo_link(ma_bg, now), ('co', rel))                   # vừa kéo xong: giao luôn bản đang có
        viet(bg, 'giá thép 8.500, vừa sửa')                                       # có người vừa sửa trên Drive
        ph._xong_keo = 0
        self.lenh.clear()
        self.assertEqual(ph.theo_link(ma_bg, now), ('cho', None))
        self.cho(ph)
        self.assertEqual(ph.theo_link(ma_bg, now), ('co', rel))
        self.assertEqual([x[1:4] for x in self.lenh], [['copy', 'tailieu:Tai lieu', os.path.join(self.goc, 'Tai lieu')]])
        self.assertIn('--files-from-raw', self.lenh[0])                           # chỉ lấy riêng file đó, không đi hết thư mục
        with open(os.path.join(KHO, rel), encoding='utf-8') as f:
            self.assertEqual(f.read(), 'giá thép 8.500, vừa sửa')
        self.assertFalse(os.listdir(os.path.join(self.goc, '_tam')))              # danh sách tạm đã dọn
        # file vừa tạo trên Drive sau lượt kéo: chưa có mã, máy kéo lại rồi giao
        viet(os.path.join(self.xa, 'Tai lieu', 'Bien ban moi.docx'), 'biên bản vừa lập')
        ma_moi = self.ma_gia(os.path.join('Tai lieu', 'Bien ban moi.docx'))
        self.assertEqual(ph.theo_link(ma_moi, now), ('cho', None))
        self.cho(ph)
        self.assertEqual(ph.theo_link(ma_moi, now), ('co', os.path.join('Luu-tru', '_Drive', 'Tai lieu', 'Bien ban moi.docx')))
        # file nằm ngoài thư mục đã chọn: tài khoản đọc được nhưng máy chủ không lấy
        self.assertEqual(ph.theo_link(ma_rieng, now), ('cho', None))
        self.cho(ph)
        self.assertEqual(ph.theo_link(ma_rieng, now), ('khong', None))
        self.assertFalse(os.path.exists(os.path.join(self.goc, 'Rieng cua sep.docx')))
        with open(os.path.join(self.goc, '_ma.json'), encoding='utf-8') as f:
            self.assertNotIn(ma_rieng, json.load(f)['ma'])

    def test_ten_thu_muc_va_phong_nam_yen_khi_may_chua_co_rclone(self):
        self.assertEqual([phong_drive.ten_thu_muc(x) for x in ('Tai lieu', ' /A/B/ ', 'A\\B', 'Kế toán: 2026', '.', None)], ['Tai lieu', 'A/B', 'A/B', 'Kế toán: 2026', None, None])
        self.assertEqual([phong_drive.ten_dich(x) for x in ('A/B', 'Kế toán: 2026?', 'x/...')], ['B', 'Kế toán_ 2026_', 'Drive'])
        self.assertEqual(phong_drive.ds_thu_muc(' A ; B/C\nA;; '), ['A', 'B/C'])
        self.assertEqual([phong_drive.ma_hoa_ten(x) for x in ('a:b?', 'cuối. ', 'x.')], ['a：b？', 'cuối.␠', 'x．'])
        ph = phong_drive.TaiLieuDrive(KHO, rclone=lambda: None)
        tt = ph.kiem(None, self.T0)
        self.assertEqual((ph.the(tt, self.T0)['pill'], ph.lenh(tt), ph.can_de_y(tt, self.T0), ph.lam('keo', tt)), ('Chưa cài', [], [], {'error': 'Máy chủ chưa có rclone.'}))
        self.assertIn('drive', [p.ma for p in srv.PHONG])
        self.assertTrue(srv.REMOTE_TL != srv.REMOTE and {'_Drive', '_Drive-cu'} <= srv.SKIP_DIRS)   # lần đăng nhập đọc tài liệu không dùng chung tên với lần đăng nhập sao lưu
        self.assertEqual((srv.DRIVE_LAP, srv.DRIVE_GIO_LAM), (900, ((7, 0), (19, 0))))


class DriveTrongMucLuc(unittest.TestCase):
    """File kéo từ Drive của công ty vào sổ mục lục: tìm theo tên hay chữ bên trong, dán link là lấy được. Không đi qua đầu não.
    File lương, chấm công, nhân sự, kế toán, giấy tờ pháp lý thì người điều hành duyệt mới đưa."""

    def setUp(self):
        self.kho = tempfile.mkdtemp(dir=TMP)
        self.db = os.path.join(self.kho, 'so.db')
        g = os.path.join(self.kho, 'Luu-tru', '_Drive')
        os.makedirs(g)
        with open(os.path.join(g, '_so.json'), 'w', encoding='utf-8') as f:
            json.dump({'v': 2, 'nguon': [{'ten': 'Tai lieu cong ty', 'duong': 'Tai lieu cong ty', 'noi': 'toi', 'dich': 'Tai lieu cong ty'}]}, f)
        for rel, chu in (('Tai lieu cong ty/Hop dong/HD 01 Hoa Phat.txt', 'Hợp đồng mua bán phế liệu với Hoà Phát, phường Linh Trung.'),
                         ('Tai lieu cong ty/Bang gia thep T11.txt', 'Bảng giá thép phế tháng 11.'),
                         ('Tai lieu cong ty/Ke toan/So quy T10.txt', 'Sổ quỹ tiền mặt tháng 10.'),
                         ('Tai lieu cong ty/Nhan su/Nguyen Van Binh.txt', 'Sơ yếu lý lịch.'),
                         ('Tai lieu cong ty/Tong hop T10.txt', 'Họ tên, Lương cơ bản, Thực lĩnh, Ký nhận'),
                         ('Tai lieu cong ty/Phieu can xe 51C.txt', 'Phiếu cân xe 51C, khối lượng 12 tấn.'),
                         ('Tai lieu cong ty/Ban do kho.txt.partial', 'rclone đang ghi dở'),
                         ('Nguon da bo/x.txt', 'thư mục của nguồn đã bỏ chọn'),
                         ('_tam/mot-1.txt', 'danh sách tạm')):
            viet(os.path.join(g, *rel.split('/')), chu)
        self.nha = os.path.join(self.kho, 'Nhan-vien', 'An')
        os.makedirs(self.nha)

    def test_vao_so_khong_qua_dau_nao_tim_duoc_va_file_kin_cho_duyet(self):
        _t, _m, tong = tai_lieu.quet(self.kho, self.db)
        self.assertEqual(tong, 6)                                                 # bỏ file rclone đang ghi dở, nguồn đã bỏ chọn, danh sách tạm
        self.assertEqual(tai_lieu.can_gan(self.db), [])                           # không file nào phải hỏi đầu não
        muc = {d['ten']: (d['loai'], d['nhan'], tai_lieu.quyen('An', d)) for d in tai_lieu.theo_loai(self.db, '', 20)}
        self.assertEqual(muc, {'HD 01 Hoa Phat.txt': ('Hợp đồng', 'HD 01 Hoa Phat', 'thang'), 'Bang gia thep T11.txt': ('Báo giá', 'Bang gia thep T11', 'thang'),
                               'So quy T10.txt': ('Khác', 'So quy T10', 'duyet'), 'Nguyen Van Binh.txt': ('Hồ sơ nhân sự', 'Nguyen Van Binh', 'duyet'),
                               'Tong hop T10.txt': ('Bảng lương', 'Tong hop T10', 'duyet'), 'Phieu can xe 51C.txt': ('Phiếu cân', 'Phieu can xe 51C', 'thang')})
        tra, cho, giao = tai_lieu.xu_ly(self.kho, self.db, 'An', {'hoi': 'hợp đồng hoà phát'})
        self.assertEqual((tra['tt'], tra['ds'][0]['thu_muc'], tra['ds'][0]['loai']), ('da-giao', 'Drive: Tai lieu cong ty/Hop dong', 'Hợp đồng'))
        self.assertTrue(os.path.isfile(os.path.join(self.nha, tai_lieu.NHAN, 'HD 01 Hoa Phat.txt')))
        tra, _c, _g = tai_lieu.xu_ly(self.kho, self.db, 'An', {'hoi': 'phường linh trung'})          # tìm theo chữ bên trong
        self.assertEqual(tra['tt'], 'da-giao')
        tra, cho, giao = tai_lieu.xu_ly(self.kho, self.db, 'An', {'hoi': 'sổ quỹ tháng 10'})
        self.assertEqual((tra['tt'], bool(cho), giao), ('cho-duyet', True, None))
        self.assertIn('phải có người điều hành duyệt', tra['loi'])
        self.assertEqual(tai_lieu.noi_o(cho), 'Drive của công ty')
        d = next(x for x in tai_lieu.theo_loai(self.db, '', 20) if x['ten'] == 'Nguyen Van Binh.txt')
        tai_lieu.sua(self.kho, self.db, d['id'], 'Hợp đồng', 'Hợp đồng mua bán - Nguyễn Văn Bình', time.time())     # người điều hành tự xếp lại: theo cách người đó xếp
        d = tai_lieu.lay(self.db, d['id'])
        self.assertEqual((d['loai'], d['sua'], tai_lieu.quyen('An', d)), ('Hợp đồng', True, 'thang'))
        self.assertTrue(os.path.isfile(os.path.join(self.kho, d['duong'])))       # file kéo từ Drive không bị dời đi đâu
        viet(os.path.join(self.kho, d['duong']), 'Sơ yếu lý lịch, bản sửa trên Drive')
        tai_lieu.quet(self.kho, self.db)
        self.assertEqual(tai_lieu.lay(self.db, d['id'])['loai'], 'Hợp đồng')       # kéo lại bản mới vẫn giữ cách người điều hành đã xếp

    def test_doan_muc_theo_ten_va_dau_kin(self):
        self.assertEqual([tai_lieu.loai_theo_ten(x) for x in ('Biên bản thanh lý hợp đồng', 'HĐ-02 Thép Việt', 'Lương T10', 'Bảng kê khối lượng', 'Vật tư tháng 10', 'Sổ tay')],
                         ['Hợp đồng', 'Hợp đồng', 'Bảng lương', 'Danh sách', '', ''])   # biên bản thanh lý thuộc hợp đồng
        self.assertTrue(tai_lieu.drive_kin('Luu-tru/_Drive/Cong ty/Bí mật/a.docx'))
        self.assertTrue(tai_lieu.drive_kin('Luu-tru/_Drive/Kế toán 2026/Bao gia.xlsx'))
        self.assertFalse(tai_lieu.drive_kin('Luu-tru/_Drive/Cong ty/Mặt hàng/Bang ke khoi luong.xlsx'))   # "mặt hàng", "khối lượng" không phải dấu kín
        self.assertEqual(tai_lieu.drive_loai('Luu-tru/_Drive/Cong ty/Hop dong/Nguyen Van A.docx'), 'Hợp đồng')   # tên file không nói gì: lấy theo thư mục chứa nó

    def test_doc_link_google(self):
        a = '1AbCdEfGhIjKlMnOpQrStUvWxYz0123456789_-xy'
        self.assertEqual([tai_lieu.link_drive(x) for x in (
            'lấy giúp file này https://docs.google.com/document/d/%s/edit?usp=sharing nhé' % a,
            'https://docs.google.com/spreadsheets/u/0/d/%s/edit#gid=0' % a,
            'https://drive.google.com/file/d/%s/view?usp=drive_link' % a,
            'https://drive.google.com/open?id=%s' % a,
            'https://drive.google.com/drive/u/1/folders/%s' % a,
            'https://docs.google.com/document/d/e/2PACX-1vabcdefghijklmnop/pub',
            'hợp đồng nguyễn văn a')],
            [('tep', a), ('tep', a), ('tep', a), ('tep', a), ('thu-muc', a), ('khac', None), (None, None)])

    def test_quet_co_han_gio_lan_sau_doc_tiep_va_doc_ngay_mot_file(self):
        _t, _m, tong = tai_lieu.quet(self.kho, self.db, han=0)                   # hết giờ ngay: chưa đọc file nào
        self.assertEqual(tong, 0)
        rel = os.path.join('Luu-tru', '_Drive', 'Tai lieu cong ty', 'Bang gia thep T11.txt')
        d = tai_lieu.quet_mot(self.kho, self.db, rel)                             # bàn vừa dán link file này: đọc ngay file đó
        self.assertEqual((d['khu'], d['loai']), ('drive', 'Báo giá'))
        self.assertIsNone(tai_lieu.quet_mot(self.kho, self.db, os.path.join('Luu-tru', '_Drive', 'Nguon da bo', 'x.txt')))
        self.assertIsNone(tai_lieu.quet_mot(self.kho, self.db, os.path.join('Nhan-vien', 'An', 'x.txt')))
        self.assertEqual(tai_lieu.quet(self.kho, self.db)[2], 6)


class XinTheoLinkDrive(unittest.TestCase):
    """Dán link Google Docs vào ô lấy tài liệu: máy chủ lấy đúng file đó từ Drive của công ty về, theo luật thường (file lương chờ duyệt)."""

    def setUp(self):
        self.db_cu, self.dp_cu = srv.TL_DB, srv.drive_phong
        srv.TL_DB = os.path.join(tempfile.mkdtemp(dir=TMP), 'muc-luc.db')
        srv.TL_CHO.clear()
        srv.TL_DEM.clear()
        srv.TL_LINK.clear()
        g = os.path.join(KHO, 'Luu-tru', '_Drive')
        self.addCleanup(shutil.rmtree, os.path.join(KHO, 'Luu-tru'), True)
        os.makedirs(g, exist_ok=True)
        with open(os.path.join(g, '_so.json'), 'w', encoding='utf-8') as f:
            json.dump({'v': 2, 'nguon': [{'ten': 'Cong ty', 'duong': 'Cong ty', 'noi': 'toi', 'dich': 'Cong ty'}]}, f)
        viet(os.path.join(g, 'Cong ty', 'Bao gia Hoa Phat.docx'), 'Báo giá thép cho Hoà Phát')
        viet(os.path.join(g, 'Cong ty', 'Luong', 'Bang luong T10.xlsx'), 'Bảng lương tháng 10')
        self.dap = {}

        class Gia:
            def theo_link(o, ma, now):
                return self.dap.get(ma, ('khong', None))
        srv.drive_phong = lambda: Gia()

    def tearDown(self):
        srv.TL_DB, srv.drive_phong = self.db_cu, self.dp_cu
        srv.TL_CHO.clear()
        srv.TL_LINK.clear()
        for k in (tai_lieu.XIN, tai_lieu.TRA):
            shutil.rmtree(os.path.join(KHO, 'Nhan-vien', 'An', hop_thu.TEN, k), ignore_errors=True)
        shutil.rmtree(os.path.join(KHO, 'Nhan-vien', 'An', tai_lieu.NHAN), ignore_errors=True)

    def xin(self, hoi):
        nha = os.path.join(KHO, 'Nhan-vien', 'An')
        ma = tram.xin_tai_lieu(nha, hoi)
        srv.tl_tick()
        return nha, ma, tram.doc_tra(nha, ma)

    def test_dan_link_cho_lay_ve_roi_giao_file_luong_cho_duyet(self):
        a, b = 'idBaoGiaHoaPhat0123456789', 'idBangLuongT10x0123456789'
        self.dap[a] = ('cho', None)
        nha, ma, j = self.xin('https://docs.google.com/document/d/%s/edit?usp=sharing' % a)
        self.assertIsNone(j)                                                      # máy chủ đang lấy file về: chưa trả lời, Bàn Việc vẫn chờ
        self.dap[a] = ('co', os.path.join('Luu-tru', '_Drive', 'Cong ty', 'Bao gia Hoa Phat.docx'))
        srv.tl_tick()
        j = tram.doc_tra(nha, ma)
        self.assertEqual((j['tt'], j['file']), ('da-giao', 'Tai-lieu-nhan/Bao gia Hoa Phat.docx'))
        self.assertNotIn(ma, srv.TL_LINK)
        self.dap[b] = ('co', os.path.join('Luu-tru', '_Drive', 'Cong ty', 'Luong', 'Bang luong T10.xlsx'))
        _n, ma, j = self.xin('https://docs.google.com/spreadsheets/d/%s/edit' % b)
        self.assertEqual(j['tt'], 'cho-duyet')
        self.assertTrue(any(w['ma'] == 'tl-' + ma and 'trong Drive của công ty' in w['text'] for w in srv.tl_can_de_y()))
        for link, can in (('https://drive.google.com/drive/folders/%s' % a, 'link của cả một thư mục'), ('https://drive.google.com/file/d/idNgoaiThuMuc0123456789/view', 'không nằm trong thư mục Drive'),
                          ('https://docs.google.com/document/d/e/2PACX-1vabcdefghijklmnop/pub', 'không trỏ tới một file')):
            _n, _m, j = self.xin(link)
            self.assertEqual(j['tt'], 'khong-thay')
            self.assertIn(can, j['loi'])
        self.dap['idChua0123456789'] = ('chua', None)
        _n, _m, j = self.xin('https://drive.google.com/open?id=idChua0123456789')
        self.assertIn('chưa nối Google Drive', j['loi'])
        self.dap['idCham0123456789'] = ('cho', None)
        nha, ma, j = self.xin('https://drive.google.com/open?id=idCham0123456789')
        srv.TL_LINK[ma] -= srv.LINK_CHO + 1                                       # Drive trả chậm quá thời gian Bàn Việc còn chờ
        srv.tl_tick()
        self.assertIn('trả file về chậm', tram.doc_tra(nha, ma)['loi'])


class BaNganVaKeDaDuyet(unittest.TestCase):
    """Bản 60: mỗi bàn nhận qua ban-nay.json file của chính mình trong ba ngăn, lời nhắc, và kệ đã duyệt dùng chung.
    Máy chủ chỉ đọc bảng mã của lượt kéo; mốc thời gian là lúc nó thấy file ở chỗ đó lần đầu."""

    def setUp(self):
        from thienkhu import tai_lieu as tl
        self.tl, self.goc = tl, os.path.join(KHO, 'Luu-tru', '_Drive')
        os.makedirs(self.goc, exist_ok=True)
        self.giu = {}
        for t in ('_ma.json', '_nhac.json'):
            p = os.path.join(self.goc, t)
            if os.path.isfile(p):
                with open(p, 'rb') as f:
                    self.giu[t] = f.read()
        self.chung_cu, tl.DRIVE_CHUNG = tl.DRIVE_CHUNG, lambda: ['02_BaoCao_DaDuyet']
        self.ma = {'A' * 12: ['01_LamViec_NhanSu', 'An/2_ChoDuyet/HD_TanA_PL01_2026-11-16.docx'], 'B' * 12: ['01_LamViec_NhanSu', 'An/Scan001.pdf'],
                   'C' * 12: ['01_LamViec_NhanSu', 'Binh/1_DangLam/Viec rieng cua Binh.docx'], 'D' * 12: ['02_BaoCao_DaDuyet', 'HopDong/HD_TanA_2026-11-06.docx'],
                   'E' * 12: ['Thu muc khac', 'HopDong/Khong phai ke.docx']}
        self.viet(self.ma)
        srv.NGAN.update(mt=None, luc=0, ban={}, ke=[])

    def viet(self, ma):
        with open(os.path.join(self.goc, '_ma.json'), 'w', encoding='utf-8') as f:
            json.dump({'v': 1, 'ma': ma}, f)

    def tearDown(self):
        self.tl.DRIVE_CHUNG = self.chung_cu
        for t in ('_ma.json', '_nhac.json'):
            p = os.path.join(self.goc, t)
            if t in self.giu:
                with open(p, 'wb') as f:
                    f.write(self.giu[t])
            elif os.path.isfile(p):
                os.remove(p)
        srv.NGAN.update(mt=None, luc=0, ban={}, ke=[])

    def test_moi_ban_chi_nhan_file_cua_minh_va_ke_chung(self):
        t0 = 1763600000
        ban, ke = srv.ngan_xem(t0)
        self.assertEqual({(x['ten'], x['ngan']) for x in ban['An']['tep']}, {('HD_TanA_PL01_2026-11-16.docx', 'cho'), ('Scan001.pdf', '')})
        self.assertEqual([(x['ten'], x['ngan']) for x in ban['Binh']['tep']], [('Viec rieng cua Binh.docx', 'lam')])
        self.assertEqual([(x['ten'], x['nhom'], x['tu']) for x in ke], [('HD_TanA_2026-11-06.docx', 'HopDong', t0)])       # thư mục khác không phải kệ
        self.assertEqual([x['loai'] for x in ban['An']['nhac']], ['ngan'])                                                # Scan001.pdf nằm ngoài ba ngăn
        self.assertEqual(ban['Binh']['nhac'], [])
        srv.NGAN.update(mt=None)
        ban, ke = srv.ngan_xem(t0 + 4 * 86400)                                                                             # bốn ngày sau vẫn ở Chờ duyệt
        self.assertEqual(sorted(x['loai'] for x in ban['An']['nhac']), ['cho', 'ngan'])
        self.assertIn('4 ngày', next(x['cau'] for x in ban['An']['nhac'] if x['loai'] == 'cho'))
        self.assertEqual(next(x['tu'] for x in ban['An']['tep'] if x['ngan'] == 'cho'), t0)                                 # mốc là lần đầu thấy, không trôi
        ma = dict(self.ma)
        ma['A' * 12] = ['01_LamViec_NhanSu', 'An/3_DaXong/HD_TanA_PL01_2026-11-16.docx']                                   # người dùng kéo sang ngăn khác trên Drive
        self.viet(ma)
        srv.NGAN.update(mt=None)
        ban, ke = srv.ngan_xem(t0 + 5 * 86400)
        x = next(x for x in ban['An']['tep'] if x['ma'] == 'A' * 12)
        self.assertEqual((x['ngan'], x['tu']), ('xong', t0 + 5 * 86400))
        self.assertEqual([x['loai'] for x in ban['An']['nhac']], ['ngan'])
        from thienkhu import drive_nhac
        self.assertTrue(drive_nhac.TEN.match('HD_KhachA_2026-11-20.docx') and drive_nhac.TEN.match('HD_TanA_PL01_2026-11-16.docx'))
        self.assertFalse(drive_nhac.TEN.match('Scan001.pdf') or drive_nhac.TEN.match('bao gia.xlsx') or drive_nhac.TEN.match('HD_2026-11-20.docx'))
        with open(os.path.join(self.goc, '_ma.json'), encoding='utf-8') as f:
            self.assertEqual(json.load(f)['ma'], ma)                                                                       # máy chủ không sửa bảng mã

    def test_ban_nay_json_co_phan_drive_va_co_giao_dien_moi(self):
        hop = {b: os.path.join(KHO, 'Nhan-vien', b, hop_thu.TEN) for b in ('An', 'Binh')}
        for d in hop.values():
            os.makedirs(d, exist_ok=True)
        cu, srv.TT_FILE = srv.TT_FILE, os.path.join(tempfile.mkdtemp(dir=TMP), 'trang-thai.json')
        cau_hinh = os.path.join(KHO, '_DAU-NAO', 'cau-hinh.json')
        giu = open(cau_hinh, 'rb').read() if os.path.isfile(cau_hinh) else None
        with open(cau_hinh, 'w', encoding='utf-8') as f:
            json.dump(dict(json.loads(giu.decode('utf-8-sig')) if giu else {}, giao_dien_moi=['An']), f)
        try:
            srv.TT.update(khoa='', luc=0)
            srv.TT_RIENG.clear()
            srv.tt_ghi()
            r = {}
            for b, d in hop.items():
                with open(os.path.join(d, 'ban-nay.json'), encoding='utf-8') as f:
                    r[b] = json.load(f)
            self.assertEqual(r['An'].get('giao_dien'), 'moi')
            self.assertNotIn('giao_dien', r['Binh'])                                                                       # bàn chưa được bật vẫn dùng giao diện cũ
            self.assertEqual({x['ten'] for x in r['An']['drive']['tep']}, {'HD_TanA_PL01_2026-11-16.docx', 'Scan001.pdf'})
            self.assertEqual([x['ten'] for x in r['Binh']['drive']['ke']], ['HD_TanA_2026-11-06.docx'])                     # kệ đã duyệt ai cũng thấy
            self.assertNotIn('Viec rieng cua Binh', json.dumps(r['An'], ensure_ascii=False))                                # không lộ file của bàn khác
        finally:
            srv.TT_FILE = cu
            srv.TT_RIENG.clear()
            if giu is None:
                os.remove(cau_hinh)
            else:
                with open(cau_hinh, 'wb') as f:
                    f.write(giu)
