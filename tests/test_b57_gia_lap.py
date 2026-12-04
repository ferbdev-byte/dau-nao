# -*- coding: utf-8 -*-
"""B57: giả lập người dùng bỏ file vào Drive qua Bàn Việc rồi tìm, chạy thật toàn chuỗi bằng mã thật, có tiêm lỗi.

Chuỗi: Bàn Việc (giao_dien.luu_gui chép vào thư mục bàn trên ổ Drive, bo_file.bao báo máy chủ) → Google Drive for desktop giả (DriveMay: đẩy
từ ổ G: giả lên Drive giả sau 20 giây cộng 2,5 MB/giây; tắt, tạm dừng, hết dung lượng, mất mạng) → Drive giả (cong-cu/drive_gia.py, cửa B21)
→ máy chủ (phòng Tài Liệu Drive thật: kiem mỗi phút theo giờ làm 07-19 kéo mỗi 15 phút; tl_bo_file đọc tin vừa bỏ file; tl_luot sổ mục lục;
ngan_xem + dat_tim dựng phần Drive của ban-nay.json) → Bàn Việc (bo_file.chang: chặng của từng file; ô Tìm dò trong danh sách file công ty gửi).
Đồng hồ giả, bước 5 giây; kênh bàn trễ 15 giây mỗi chiều (tin bàn ghi lên máy chủ, ban-nay.json về bàn).

Đo từ lúc bấm Bỏ file tới khi công ty nhận và tới khi tìm được, trong giờ làm và ngoài giờ, trước B57 (không có tin bo-file) và sau B57.
Bảng đo đầy đủ (cả ca trước B57 chờ tới sáng hôm sau, chạy lâu hơn): DO_B57=<tệp .md> python van-phong/test_server.py test_b57_gia_lap
Chạy: python van-phong/test_server.py test_b57_gia_lap"""
import secrets
import subprocess

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun máy chủ và Bàn Việc đã nạp)
import bo_file  # noqa: E402
import giao_dien  # noqa: E402
from thienkhu import drive_nhac, hop_thu  # noqa: E402
from thienkhu.phong import drive as phong_drive  # noqa: E402


def _nap():
    sp = importlib.util.spec_from_file_location('drive_gia_b57', os.path.join(GOC, 'cong-cu', 'drive_gia.py'))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


drive_gia = _nap()
LAM, BAN = drive_nhac.LAM, 'An'
NG = {'ten': LAM, 'duong': LAM, 'noi': 'toi', 'dich': LAM}
BUOC, KENH = 5, 15                 # giây mỗi bước đồng hồ giả; trễ của kênh bàn mỗi chiều (tram/kenh.py NHIP)


class DriveMay:
    """Google Drive for desktop giả trên máy bàn. Đang chạy: file trong ổ G: giả lên Drive giả sau tre giây (tệp tạm của Bàn Việc thì chờ);
    xoá hay đổi tên trên ổ thì Drive xoá, đổi theo; trên Drive đã có file khác cùng tên thì lên thành bản "tên (1)". tt: 'chay' | 'tam-dung' |
    'het-cho' | 'mat-mang' (giữ file chờ, chạy lại thì đẩy tiếp) | 'tat' (không có ổ G:, Bàn Việc không chép được)."""

    def __init__(self, g, xa):
        self.g, self.xa, self.tt, self.thay, self.day, self.co = g, xa, 'chay', {}, {}, {}

    def tre(self, rel, co):
        return 20 + self.co.get(rel, co) / 2.5e6          # 20 giây, cộng 2,5 MB mỗi giây (mạng văn phòng chừng 20 Mbit/s)

    def nhip(self, now):
        if self.tt != 'chay':
            return
        co = set()
        for d, _c, ds in os.walk(self.g):
            for f in ds:
                p = os.path.join(d, f)
                rel = os.path.relpath(p, self.g)
                if giao_dien.gat.MAU_TAM.match(f):
                    continue
                co.add(rel)
                k = (os.path.getmtime(p), os.path.getsize(p))
                self.thay.setdefault((rel, k), now)
                if self.day.get(rel, (None,))[0] != k and now - self.thay[(rel, k)] >= self.tre(rel, k[1]):
                    dich = self.day[rel][1] if rel in self.day else os.path.join(self.xa, rel)
                    if rel not in self.day and os.path.exists(dich):      # trên Drive đã có file khác cùng tên: bản xung đột
                        g, d2 = os.path.splitext(dich)
                        dich = g + ' (1)' + d2
                    os.makedirs(os.path.dirname(dich), exist_ok=True)
                    shutil.copy2(p, dich)
                    self.day[rel] = (k, dich)
        for rel in [r for r in self.day if r not in co]:
            try:
                os.remove(self.day.pop(rel)[1])
            except OSError:
                pass


class Sim:
    """Một văn phòng giả: bàn An (Bàn Việc, ổ Drive), Drive giả, máy chủ (phòng Tài Liệu Drive, sổ mục lục, phần Drive của ban-nay.json)."""

    def __init__(self, tc, gio=(10, 0), sau=True):
        tam = tempfile.mkdtemp(dir=TMP)
        tc.addCleanup(shutil.rmtree, tam, True)
        self.g, xa, self.kho, self.ban = (os.path.join(tam, x) for x in ('G', 'xa', 'Kho', 'ban-An'))
        self.lam = os.path.join(self.g, LAM, BAN, '1_DangLam')
        for d in (self.lam, os.path.join(xa, LAM, BAN, '1_DangLam'), os.path.join(xa, LAM, 'Binh', '1_DangLam'), self.ban,
                  os.path.join(self.kho, 'Nhan-vien', BAN, hop_thu.TEN), os.path.join(self.kho, 'Nhan-vien', 'Binh', hop_thu.TEN)):
            os.makedirs(d)
        viet(os.path.join(xa, LAM, 'Binh', '1_DangLam', 'BG_ThepMienNam_2026-12-01.xlsx'), 'bao gia cua Binh')
        self.xa, self.may, self.cua = xa, DriveMay(self.g, xa), drive_gia.DriveGia(xa)
        self.ph = phong_drive.TaiLieuDrive(self.kho, rclone=lambda: 'rclone', co_remote=lambda: True, remote='tailieu', chay=self.cua.chay,
                                           chay_ra=self.cua.chay_ra, lap=900)
        self.ph._doc_so()['nguon'] = [dict(NG)]
        self.db, self.host, self.kenh, self.sau = os.path.join(tam, 'muc-luc.db'), True, True, sau
        for mod, k, v in ((mc.ban, 'KHO', self.kho), (mc.tai_lieu, 'KHO', self.kho), (mc.tai_lieu, 'TL_DB', self.db),
                          (mc.tai_lieu, 'drive_phong', lambda: self.ph if self.host else None)):
            tc.addCleanup(setattr, mod, k, getattr(mod, k))
            setattr(mod, k, v)
        for d in (mc.ban.NGAN, mc.tai_lieu.BF, mc.tai_lieu.TL_VONG, mc.tai_lieu.TL):
            tc.addCleanup(lambda d=d, cu=dict(d): (d.clear(), d.update(cu)))
        mc.ban.NGAN.update(mt=None, luc=0, ban={}, ke=[])
        mc.tai_lieu.BF.clear()
        mc.tai_lieu.TL_VONG.update(cho_doc=0, sach=0.0)
        self.t0 = time.mktime((2026, 12, 7, gio[0], gio[1], 0, 0, 0, -1))      # thứ Hai
        self.t = self.t0 - 600
        self.ph._keo_het('rclone', [dict(NG)], self.t)        # máy chủ chạy từ trước: lượt kéo gần nhất mười phút trước
        self.up, self.tin, self.ban_nay, self.cho_ve, self.keo = [], [], None, [], 0
        self.quet(self.t)
        self.t = self.t0

    # ---------- Bàn Việc ----------
    def bo(self, ten, than=b'noi dung', co=None):
        """Bấm Bỏ file (như giao_dien.H._up_drive): {'ok', 'ten'} hay {'loi'}: câu người dùng thấy."""
        if self.may.tt == 'tat' or not os.path.isdir(self.lam):
            return {'loi': giao_dien.CHUA_DRIVE}
        if (co or len(than)) > giao_dien.GUI_TOI_DA:
            return {'loi': giao_dien.QUA_LON % (giao_dien.GUI_TOI_DA // 1024 // 1024)}
        try:
            ten = giao_dien.luu_gui(self.lam, ten, io.BytesIO(than).read, len(than), con='')
        except ValueError as e:
            return {'loi': str(e)}
        if co:
            self.may.co[os.path.relpath(os.path.join(self.lam, ten), self.g)] = co
        self.up.append({'ma': secrets.token_hex(6), 'ten': ten, 'tt': 'xong', 'luc': int(self.t)})
        if self.sau:
            bo_file.bao(self.ban, ten, self.t)
            self.tin.append(self.t)
        return {'ok': True, 'ten': ten}

    def keo_tay(self, rel, chu='tu keo vao Drive', co=None):
        """Người dùng tự kéo file vào ổ Drive (không qua Bàn Việc): không có tin cho máy chủ."""
        viet(os.path.join(self.g, *rel.split('/')), chu)
        if co:
            self.may.co[rel.replace('/', os.sep)] = co

    def chang(self, ten):
        lam = self.lam if self.may.tt != 'tat' else None
        ds = bo_file.chang(self.up, self.ban_nay, self.t, (lambda x: os.path.exists(os.path.join(lam, x))) if lam else None)
        return next(x for x in reversed(ds) if x['ten'] == ten)

    def o_tim(self, chu):
        """Ô Tìm của Bàn Việc dò trong danh sách file công ty gửi về (ban-nay.json): tên file có chữ này."""
        return [t['ten'] for t in (self.ban_nay or {}).get('tep') or [] if chu.lower() in t['ten'].lower()]

    # ---------- máy chủ ----------
    def quet(self, t):
        mc.tai_lieu.TL['quet'] = 0
        mc.tai_lieu.tl_luot(t)
        mc.tai_lieu.TL['quet'] = t            # nhịp sổ mục lục theo đồng hồ giả: lượt kế sau TL_NGHI giây

    def buoc(self):
        t = self.t
        self.may.nhip(t)
        if self.kenh and self.host and self.tin and min(self.tin) <= t - KENH:      # kênh bàn chở tin bo-file lên máy chủ
            d = os.path.join(self.ban, bo_file.HOP_THU, bo_file.CON)
            dich = os.path.join(self.kho, 'Nhan-vien', BAN, hop_thu.TEN, hop_thu.BO_FILE)
            os.makedirs(dich, exist_ok=True)
            for f in os.listdir(d):
                shutil.copy2(os.path.join(d, f), dich)
            self.tin = [x for x in self.tin if x > t - KENH]
        if self.host:
            mc.tai_lieu.tl_bo_file(BAN, t)
            if (t - self.t0) % 60 == 0 and self.ph.kiem(None, t)['dang']:       # phòng hỏi thăm mỗi phút; kéo thì chờ lượt kéo xong
                with self.ph._keo:
                    pass
                self.keo += 1
                mc.tai_lieu.TL['quet'] = 0                                       # sau_keo: sổ mục lục quét lại ngay
            if t - mc.tai_lieu.TL['quet'] > mc.tai_lieu.TL_NGHI:
                self.quet(t)
            if (t - self.t0) % 20 == 0:                                          # tt_loop: ban-nay.json mỗi 20 giây
                ngan = mc.ban.ngan_xem(t)[0]
                self.cho_ve.append((t, mc.ban.dat_tim(dict(ngan.get(BAN) or {'tep': [], 'nhac': []}), mc.tai_lieu.TL_VONG['sach'])))
        if self.kenh and self.host:
            while self.cho_ve and self.cho_ve[0][0] <= t - KENH:
                self.ban_nay = self.cho_ve.pop(0)[1]

    def chay(self, giay):
        het = self.t + giay
        while self.t < het:
            self.buoc()
            self.t += BUOC

    def do(self, ten, toi_da, hong=None):
        """Chạy tới khi file tới chặng Tìm được: {'nhan': giây, 'tim': giây} tính từ lúc bỏ (thiếu khoá: chưa tới trong toi_da giây)."""
        luc, moc = self.t, {}
        while self.t - luc <= toi_da:
            if hong:
                hong(self.t - luc)
            self.buoc()
            c = self.chang(ten)['chang'] if any(x['ten'] == ten for x in self.up) else ('tim' if self.o_tim(ten) else '')
            if c in ('nhan', 'tim'):
                moc.setdefault('nhan', self.t - luc)
            if c == 'tim':
                moc['tim'] = self.t - luc
                break
            self.t += BUOC
        return moc


class GiaLap(unittest.TestCase):
    def setUp(self):
        popen = subprocess.Popen
        subprocess.Popen = lambda *a, **k: (_ for _ in ()).throw(AssertionError('giả lập không được mở tiến trình'))
        self.addCleanup(setattr, subprocess, 'Popen', popen)

    # 1. Tìm ngay sau khi bỏ file
    def test_1_tim_ngay_noi_dang_cho_roi_tim_duoc_trong_5_phut(self):
        s = Sim(self)
        self.assertTrue(s.bo('BG_ThepTuanPhat_2026-12-07.xlsx', b'bao gia thep')['ok'])
        c = s.chang('BG_ThepTuanPhat_2026-12-07.xlsx')
        self.assertEqual(c['chang'], 'drive')
        self.assertEqual(c['cau'], 'Bỏ lúc 10:00, đang chờ công ty nhận (thường dưới 5 phút).')     # không phải "không thấy"
        self.assertEqual(s.o_tim('ThepTuanPhat'), [])
        moc = s.do('BG_ThepTuanPhat_2026-12-07.xlsx', 1800)
        self.assertLessEqual(moc['nhan'], bo_file.CHO_PHUT * 60)
        self.assertLessEqual(moc['tim'], bo_file.CHO_PHUT * 60 + 60)
        self.assertEqual(s.o_tim('ThepTuanPhat'), ['BG_ThepTuanPhat_2026-12-07.xlsx'])
        d, _ = tai_lieu.tim(s.db, 'thep tuan phat')                           # trợ lý, ô tìm của máy chủ: sổ mục lục đã có
        self.assertTrue(any('ThepTuanPhat' in x['ten'] for x in d))

    def test_1_ngoai_gio_van_keo_ngay(self):
        for gio in ((19, 30), (22, 0), (6, 0)):
            s = Sim(self, gio)
            s.bo('PC_PheLieuThanhDat_2026-12-07.pdf', b'phieu can')
            moc = s.do('PC_PheLieuThanhDat_2026-12-07.pdf', 1800)
            self.assertLessEqual(moc.get('tim', 9e9), bo_file.CHO_PHUT * 60 + 60, gio)

    def test_1_truoc_b57_ngoai_gio_khong_ai_keo(self):
        s = Sim(self, (19, 30), sau=False)                                     # không có tin bo-file: máy chủ chỉ kéo theo nhịp
        s.bo('a.pdf')
        self.assertEqual(s.do('a.pdf', 3600), {})                               # một giờ sau vẫn chưa ai kéo (tới 07:00 sáng mai)

    # 2. Google Drive for desktop không chạy, tạm dừng, sai tài khoản, hết dung lượng
    def test_2_drive_tren_may_khong_chay_hay_sai_tai_khoan(self):
        s = Sim(self)
        s.may.tt = 'tat'          # không có ổ G: hay đăng nhập tài khoản khác: lo_drive không trả thư mục bàn (test_up_drive.test_chua_co_drive)
        self.assertEqual(s.bo('a.pdf'), {'loi': giao_dien.CHUA_DRIVE})

    def test_2_tam_dung_het_cho_noi_ro_sau_15_phut_roi_chay_lai_thi_ve(self):
        for tt in ('tam-dung', 'het-cho'):
            s = Sim(self, (20, 0))
            s.may.tt = tt
            s.bo('HD_KhachA_2026-12-07.docx')
            s.chay(14 * 60)
            self.assertIn('đang chờ công ty nhận', s.chang('HD_KhachA_2026-12-07.docx')['cau'])
            s.chay(2 * 60)
            self.assertIn('mà công ty chưa nhận', s.chang('HD_KhachA_2026-12-07.docx')['cau'])
            self.assertIn('không tạm dừng, đúng tài khoản công ty và còn dung lượng', s.chang('HD_KhachA_2026-12-07.docx')['cau'])
            s.chay(5 * 3600)
            self.assertEqual(s.keo, len(mc.tai_lieu.BF_LUI))                    # xin kéo lại có hạn, không kéo mãi
            s.may.tt = 'chay'                                                   # quá 4 giờ mới bật lại: chờ nhịp thường (sáng mai)
            self.assertEqual(s.do('HD_KhachA_2026-12-07.docx', 1800), {})
        s = Sim(self, (20, 0))
        s.may.tt = 'tam-dung'
        s.bo('b.pdf')
        s.chay(30 * 60)
        s.may.tt = 'chay'                                                       # bật lại trong vòng 4 giờ: lượt xin kế kéo về
        self.assertLessEqual(s.do('b.pdf', 3600).get('tim', 9e9), 3600)

    # 3. Mất mạng giữa lúc đẩy, file dở dang, bản xung đột
    def test_3_mat_mang_roi_co_lai(self):
        s = Sim(self)
        s.bo('BB_KhachB_2026-12-07.docx')
        moc = s.do('BB_KhachB_2026-12-07.docx', 3600, hong=lambda x: setattr(s.may, 'tt', 'mat-mang' if x < 600 else 'chay'))
        self.assertLessEqual(moc['tim'], 1200 + 120)            # mười phút mất mạng: về ở lượt xin kéo lại kế (BF_LUI, phút thứ 20)

    def test_3_gui_do_chung_khong_de_lai_gi(self):
        s = Sim(self)
        with self.assertRaises(ValueError) as e:
            giao_dien.luu_gui(s.lam, 'do-dang.pdf', io.BytesIO(b'mot nua').read, 1000, con='')
        self.assertEqual(str(e.exception), 'File gửi dở chừng, thử lại.')
        self.assertEqual(os.listdir(s.lam), [])                                # không tệp tạm, không file thiếu nào lên Drive

    def test_3_ban_xung_dot_tren_drive_van_khop(self):
        s = Sim(self)
        viet(os.path.join(s.xa, LAM, BAN, '1_DangLam', 'Bao cao.docx'), 'ban khac tren Drive')   # trên Drive đã có file cùng tên
        s.bo('Bao cao.docx', b'ban cua toi')
        self.assertIn('tim', s.do('Bao cao.docx', 1800))
        self.assertIn('Bao cao (1).docx', s.o_tim('Bao cao'))

    # 4. Trùng tên, đổi tên hay xoá ngay sau khi bỏ, sửa nội dung sau khi đã kéo
    def test_4_trung_ten_doi_ten_xoa_sua(self):
        s = Sim(self)
        self.assertEqual(s.bo('Phieu.pdf', b'mot')['ten'], 'Phieu.pdf')
        self.assertEqual(s.bo('Phieu.pdf', b'hai')['ten'], 'Phieu (2).pdf')       # không đè, mỗi lượt một chặng riêng
        s.bo('Doi ten.pdf')
        s.bo('Xoa.pdf')
        os.replace(os.path.join(s.lam, 'Doi ten.pdf'), os.path.join(s.lam, 'Ten moi.pdf'))
        os.remove(os.path.join(s.lam, 'Xoa.pdf'))
        self.assertIn('tim', s.do('Phieu (2).pdf', 1800))
        self.assertEqual(s.chang('Phieu.pdf')['chang'], 'tim')
        for ten in ('Doi ten.pdf', 'Xoa.pdf'):
            self.assertEqual(s.chang(ten)['chang'], 'mat')
            self.assertIn('đã đổi tên, chuyển đi hay xoá', s.chang(ten)['cau'])
        self.assertEqual(s.o_tim('Ten moi'), ['Ten moi.pdf'])                   # tên mới vẫn về cùng lượt kéo
        viet(os.path.join(s.lam, 'Phieu.pdf'), 'mot, da sua')                    # sửa sau khi đã kéo: không có tin, chờ nhịp 15 phút
        s.chay(16 * 60)
        with open(os.path.join(s.kho, 'Luu-tru', '_Drive', LAM, BAN, '1_DangLam', 'Phieu.pdf'), encoding='utf-8') as f:
            self.assertEqual(f.read(), 'mot, da sua')
        self.assertTrue(os.listdir(os.path.join(s.kho, 'Luu-tru', '_Drive-cu')))   # bản cũ giữ trong _Drive-cu

    # 5. File lớn, scan không chữ, tên có dấu và ký tự lạ, tên chuẩn hay lung tung
    def test_5_file_lon_tu_keo_vao_drive(self):
        s = Sim(self)
        self.assertEqual(s.bo('Video kho.mp4', co=500 * 2 ** 20), {'loi': 'File lớn hơn 300 MB. Bấm "Mở Drive của tôi" rồi kéo file vào đó.'})
        s.keo_tay(LAM + '/' + BAN + '/1_DangLam/Video kho.mp4', co=500 * 2 ** 20)      # tự kéo vào Drive: không có tin, chờ nhịp
        moc = s.do('Video kho.mp4', 3600)
        self.assertGreater(moc['nhan'], 220)                                     # Drive đẩy 500 MB mất chừng 3,5 phút
        self.assertLessEqual(moc['nhan'], 220 + 15 * 60 + 120)

    def test_5_scan_khong_chu_ten_dau_ky_tu_la(self):
        s = Sim(self)
        self.assertEqual(s.bo('Biên bản: giao hàng? số 5.pdf')['ten'], 'Biên bản giao hàng số 5.pdf')   # ký tự Windows không nhận bị bỏ
        s.bo('scan_0012.pdf', b'%PDF-1.4 anh scan khong co lop chu')
        self.assertIn('tim', s.do('Biên bản giao hàng số 5.pdf', 1800))
        self.assertIn('tim', s.do('scan_0012.pdf', 1800))
        self.assertEqual(s.o_tim('Biên bản'), ['Biên bản giao hàng số 5.pdf'])
        self.assertTrue(tai_lieu.tim(s.db, 'bien ban giao hang')[0])            # máy chủ, trợ lý: gõ không dấu ra
        self.assertTrue(tai_lieu.tim(s.db, 'scan 0012')[0])                     # scan không chữ: chỉ tìm được theo tên

    # 6. Máy chủ tắt, kênh bàn không tới, máy chủ đang tự cập nhật
    def test_6_may_chu_tat_hay_kenh_dut_noi_lai_thi_ve_ngay(self):
        for hong in ('host', 'kenh'):
            s = Sim(self, (20, 0))
            setattr(s, hong, False)
            s.bo('HD_KhachC_2026-12-07.docx')
            s.chay(30 * 60)
            self.assertEqual(s.chang('HD_KhachC_2026-12-07.docx')['chang'], 'drive')     # bàn không nối được: vẫn nói đang chờ, trang thêm câu chưa nối
            mc.tai_lieu.BF.clear()                                              # máy chủ khởi động lại (tự cập nhật): mất trí nhớ, tin còn trên đĩa
            setattr(s, hong, True)
            self.assertLessEqual(s.do('HD_KhachC_2026-12-07.docx', 1800)['tim'], 4 * 60, hong)

    # 7. Quyền: file của bàn khác, file kín
    def test_7_chi_thay_file_cua_minh(self):
        s = Sim(self)
        s.bo('Bang luong T12.xlsx', b'luong thang 12')
        self.assertIn('tim', s.do('Bang luong T12.xlsx', 1800))
        ngan = mc.ban.ngan_xem(s.t)[0]
        self.assertIn('Bang luong T12.xlsx', [t['ten'] for t in ngan[BAN]['tep']])
        self.assertNotIn('Bang luong T12.xlsx', [t['ten'] for t in ngan['Binh']['tep']])     # bàn khác không thấy, kể cả tên
        self.assertEqual(s.o_tim('ThepMienNam'), [])                                          # file của Binh không ra ở bàn An

    # 8. Bỏ nhầm chỗ: My Drive gốc thay vì thư mục bàn
    def test_8_bo_nham_cho_khong_ve(self):
        s = Sim(self)
        s.keo_tay('HD_NhamCho_2026-12-07.docx')
        s.chay(20 * 60)
        self.assertEqual(s.o_tim('NhamCho'), [])
        self.assertFalse([f for _d, _c, ds in os.walk(s.kho) for f in ds if 'NhamCho' in f])     # máy chủ không kéo ngoài thư mục đã chọn

    # 9. Trợ lý được hỏi về file vừa bỏ
    def test_9_tro_ly_chi_thay_sau_khi_vao_muc_luc(self):
        s = Sim(self)
        s.bo('HD_KhachD_2026-12-07.docx', b'hop dong khach D')
        self.assertFalse(tai_lieu.tim(s.db, 'KhachD')[0])                        # chưa về: trang nói đang chờ (chinh.js hoi()), không "không thấy"
        moc = s.do('HD_KhachD_2026-12-07.docx', 1800)
        self.assertTrue(tai_lieu.tim(s.db, 'KhachD')[0])
        self.assertGreaterEqual(moc['tim'], moc['nhan'])

    def test_tin_bo_file_co_han(self):
        s = Sim(self)
        d = os.path.join(s.kho, 'Nhan-vien', BAN, hop_thu.TEN, hop_thu.BO_FILE)
        os.makedirs(d)
        viet(os.path.join(d, 'a.json'), json.dumps({'ten': 'x.pdf', 'luc': s.t - 2 * 86400}))
        viet(os.path.join(d, 'b.json'), 'x' * 3000)
        viet(os.path.join(d, 'c.json'), json.dumps({'ten': '', 'luc': s.t}))
        viet(os.path.join(d, 'd.json'), json.dumps({'ten': 'y.pdf', 'luc': s.t - 5}))
        self.assertEqual(hop_thu.bo_file(s.kho, BAN, s.t), [{'ten': 'y.pdf', 'luc': int(s.t - 5)}])
        mau = os.path.join(GOC, 'tests', 'mau-hop-thu', '_hop-thu', 'bo-file', '20261204-113400-ab12.json')     # mẫu hộp thư (GIAO-THUC mục 17h)
        self.assertTrue(bo_file._MA.match(os.path.basename(mau)))                     # tên tệp đúng dạng Bàn Việc ghi và dọn
        d2 = os.path.join(s.kho, 'Nhan-vien', 'Binh', hop_thu.TEN, hop_thu.BO_FILE)
        os.makedirs(d2)
        shutil.copy(mau, d2)
        self.assertEqual(hop_thu.bo_file(s.kho, 'Binh', 1796362445), [{'ten': 'BG_ThepTuanPhat_2026-12-04.xlsx', 'luc': 1796362440}])
        for i in range(30):                                                     # bàn gửi tin liên tục: mỗi phút nhiều nhất một lần xin kéo
            viet(os.path.join(d, 'e%02d.json' % i), json.dumps({'ten': 'z%d.pdf' % i, 'luc': s.t + i * 5}))
            s.buoc()
            s.t += BUOC
        self.assertLessEqual(s.keo, 3)

    def test_do_thoi_gian(self):
        """Bảng đo trong giờ làm và ngoài giờ. Ca trước B57 ngoài giờ chờ tới sáng: chỉ chạy khi đặt DO_B57 (ghi bảng vào tệp đó)."""
        ra = os.environ.get('DO_B57')
        dong = []
        for gio, ten in (((10, 0), 'giờ làm 10:00'), ((19, 30), 'ngoài giờ 19:30'), ((22, 0), 'ngoài giờ 22:00')):
            for sau in ((False, True) if ra else (True,)):
                s = Sim(self, gio, sau)
                s.bo('BG_KhachE_2026-12-07.xlsx', b'bao gia')
                moc = s.do('BG_KhachE_2026-12-07.xlsx', 12 * 3600)
                if sau:
                    self.assertLessEqual(moc['tim'], bo_file.CHO_PHUT * 60 + 60, ten)
                dong.append('| %s | %s | %s | %s |' % ((ten, 'sau B57' if sau else 'trước B57') + tuple(
                    ('%d giờ %02d phút' % divmod(moc[k] // 60, 60) if moc[k] >= 3600 else '%d phút %02d giây' % divmod(moc[k], 60)) if k in moc else 'quá 12 giờ'
                    for k in ('nhan', 'tim'))))
        if ra:
            with open(ra, 'w', encoding='utf-8') as f:
                f.write('| Lúc bỏ file | Mã | Công ty đã nhận (ô Tìm thấy) | Tìm được (trợ lý thấy) |\n|---|---|---|---|\n' + '\n'.join(dong) + '\n')


if __name__ == '__main__':
    unittest.main()
