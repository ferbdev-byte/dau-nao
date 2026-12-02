# -*- coding: utf-8 -*-
"""B35 chống phá: một bàn sửa, đổi tên hay xoá quá 30 tệp trong 15 phút thì Cần để ý mức cao và đúng một tin khẩn mỗi đợt; không bản cũ nào bị xoá.
Tệp quá lớn hay quá nhiều tệp mới trong ngày vào hàng chờ của sổ phiên bản, không làm nghẽn lượt kéo. Thời gian truyền bằng tham số, không đồng hồ thật."""
from khung import *  # noqa: F401,F403
from thienkhu import chong_pha, phien_ban  # noqa: E402


def so_gia(ban_drive, n, tu, buoc):
    """Sổ phiên bản giả: n tệp của một bàn, mỗi tệp đổi chỗ một lần, lần thứ i lúc tu + i*buoc."""
    tep = {}
    for i in range(n):
        dr = '01_LamViec_NhanSu/%s/1_DangLam/t%d.docx' % (ban_drive, i)
        tep['MA%010d' % i] = {'mat': 0, 'ban': [{'n': 1, 'thay': 0, 'o': [{'tu': 0, 'drive': dr}, {'tu': tu + i * buoc, 'drive': dr.replace('1_DangLam', '2_ChoDuyet')}]}]}
    return {'v': 1, 'tep': tep}


def chu(duong):
    return duong.split('/')[1] if duong.startswith('01_LamViec_NhanSu/') else ''


class ChongPhaQuyTac(unittest.TestCase):
    def test_nguong(self):
        self.assertEqual(chong_pha.nguong(None), 30)
        self.assertEqual(chong_pha.nguong('50'), 30)
        self.assertEqual(chong_pha.nguong(True), 30)
        self.assertEqual(chong_pha.nguong(50), 50)

    def test_dem_tu_so_phien_ban(self):
        now = 10_000
        self.assertEqual(chong_pha.dem_so(so_gia('Binh', 31, now - 600, 10), chu, now - 900, now), {'Binh': 31})
        self.assertEqual(chong_pha.dem_so(so_gia('Binh', 31, now - 2400, 80), chu, now - 900, now)['Binh'], 12)   # trải 40 phút
        so = {'v': 1, 'tep': {'X' * 10: {'mat': now - 5, 'ban': [{'n': 2, 'thay': now - 9, 'o': [{'tu': now - 9, 'drive': '01_LamViec_NhanSu/An/a.docx'}]}]}}}
        self.assertEqual(chong_pha.dem_so(so, chu, now - 900, now), {'An': 2})           # một lần sửa, một lần mất

    def test_mot_dot_mot_lan_bao(self):
        dot, now = {}, 50_000
        self.assertEqual(chong_pha.xet(dot, {'Binh': 30}, now), [])
        self.assertEqual(chong_pha.xet(dot, {'Binh': 31, 'An': 2}, now), ['Binh'])
        dot['Binh']['bao'] = True
        self.assertEqual(chong_pha.xet(dot, {'Binh': 45}, now + 60), [])                   # đợt đang diễn ra: dồn vào
        self.assertEqual(dot['Binh']['so'], 45)
        self.assertEqual(chong_pha.xet(dot, {}, now + 86400 + 61), [])
        self.assertEqual(dot, {})                                                       # quá một ngày thì bỏ

    def test_moc_kho_trong_cua_so(self):
        moc = {}
        chong_pha.them(moc, 'An', 20, 1000)
        chong_pha.them(moc, 'An', 11, 1500)
        self.assertEqual(chong_pha.dem_moc(moc, 1500), {'An': 31})
        self.assertEqual(chong_pha.dem_moc(moc, 1000 + 901), {'An': 11})


class ChongPhaMayChu(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(dir=TMP)
        self.cu = (mc.duyet.CP_FILE, dict(mc.duyet.CP['dot']), dict(mc.duyet.CP_KHO))
        mc.duyet.CP_FILE = os.path.join(self.tmp, 'chong-pha.json')
        mc.duyet.CP['dot'].clear()
        mc.duyet.CP_KHO.clear()
        self.tin = []

    def tearDown(self):
        mc.duyet.CP_FILE = self.cu[0]
        mc.duyet.CP['dot'].clear(); mc.duyet.CP['dot'].update(self.cu[1])   # noqa: E702
        mc.duyet.CP_KHO.clear(); mc.duyet.CP_KHO.update(self.cu[2])         # noqa: E702

    def test_xoa_hang_loat_trong_kho_bao_khan_mot_lan(self):
        now = 1_800_000_000
        mc.duyet.cp_kho([('file_del', os.path.join('Nhan-vien', 'An', 'f%d.docx' % i), 0) for i in range(25)], now)
        self.assertEqual(mc.duyet.cp_tick(now, self.tin.append), [])
        mc.duyet.cp_kho([('file_mod', os.path.join('Nhan-vien', 'An', 'g%d.docx' % i), 5) for i in range(6)]
                        + [('file_add', os.path.join('Nhan-vien', 'An', 'moi.docx'), 5)], now + 60)
        self.assertEqual(mc.duyet.cp_tick(now + 60, self.tin.append), ['An'])
        self.assertEqual(len(self.tin), 1)
        self.assertIn('KHẨN', self.tin[0])
        self.assertIn('31 tệp', self.tin[0])
        self.assertEqual(mc.duyet.cp_tick(now + 120, self.tin.append), [])
        w = [x for x in mc.duyet.cp_can_de_y(now + 120) if x['ma'].startswith('chong-pha-An')]
        self.assertEqual(w[0]['muc'], 'cao')
        mc.duyet.CP['dot'].clear()                       # khởi động lại: đọc lại đợt đã báo, không báo lần nữa
        mc.duyet.cp_nap()
        self.assertEqual(mc.duyet.cp_tick(now + 180, self.tin.append), [])
        self.assertEqual(len(self.tin), 1)

    def test_drive_vang_hang_loat_van_bao_khan(self):
        # Review B35 PHẢI SỬA: thiếu 31/100 tệp vượt luật "mất nhiều bất thường" (20 tệp, 20%) nên sổ không ghi 'mat'; vẫn phải báo khẩn đúng một lần.
        now, kho = 1_800_000_000, tempfile.mkdtemp(dir=TMP)
        os.makedirs(os.path.join(kho, 'Nhan-vien', 'An'))
        ds = {}
        for i in range(100):
            rel = os.path.join('Luu-tru', '_Drive', '01_LamViec_NhanSu', 'An', '1_DangLam', 't%d.txt' % i)
            os.makedirs(os.path.dirname(os.path.join(kho, rel)), exist_ok=True)
            with open(os.path.join(kho, rel), 'w') as f:
                f.write('tep %d' % i)
            ds['MA%09d' % i] = (rel, '01_LamViec_NhanSu/An/1_DangLam/t%d.txt' % i)
        phien_ban.ghi(kho, ds, now - 3600, dich='01_LamViec_NhanSu/An')
        con = dict(list(ds.items())[31:])
        phien_ban.ghi(kho, con, now, dich='01_LamViec_NhanSu/An')
        so = phien_ban.doc(kho)
        self.assertFalse(any(t.get('mat') for t in so['tep'].values()))   # luật cũ giữ nguyên: chưa ghi là mất
        cu = mc.duyet.KHO
        mc.duyet.KHO = kho
        try:
            self.assertEqual(mc.duyet.cp_tick(now + 60, self.tin.append), ['An'])
            self.assertEqual(mc.duyet.cp_tick(now + 120, self.tin.append), [])
        finally:
            mc.duyet.KHO = cu
        self.assertEqual(len(self.tin), 1)
        self.assertIn('31 tệp', self.tin[0])
        self.assertIn('không còn thấy trên Drive', self.tin[0])
        phien_ban.ghi(kho, ds, now + 600, dich='01_LamViec_NhanSu/An')         # thấy lại: gỡ mốc vắng
        self.assertFalse(any(t.get('vang') for t in phien_ban.doc(kho)['tep'].values()))

    def test_rai_rac_khong_bao(self):
        now = 1_800_000_000
        for i in range(31):
            mc.duyet.cp_kho([('file_mod', os.path.join('Nhan-vien', 'Binh', 'f.docx'), 1)], now + i * 80)
            self.assertEqual(mc.duyet.cp_tick(now + i * 80, self.tin.append), [])
        self.assertEqual(self.tin, [])


class HangCho(unittest.TestCase):
    def setUp(self):
        self.kho = tempfile.mkdtemp(dir=TMP)
        self.cu = (phien_ban.TOI_DA_CO, phien_ban.TOI_DA_MOI)
        phien_ban.TOI_DA_CO, phien_ban.TOI_DA_MOI = 1000, 2
        self.now = 1_800_000_000

    def tearDown(self):
        phien_ban.TOI_DA_CO, phien_ban.TOI_DA_MOI = self.cu

    def tep(self, ten, co):
        rel = os.path.join('Luu-tru', '_Drive', '01_LamViec_NhanSu', 'An', '1_DangLam', ten)
        p = os.path.join(self.kho, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f:
            f.write(os.urandom(co))
        return rel, '01_LamViec_NhanSu/An/1_DangLam/' + ten

    def test_tep_lon_vao_hang_roi_lam_sau(self):
        lon, nho = self.tep('lon.pdf', 2000), self.tep('nho.pdf', 10)
        phien_ban.ghi(self.kho, {'LONxxxxxxxx': lon, 'NHOxxxxxxxx': nho}, self.now)
        so = phien_ban.doc(self.kho)
        self.assertFalse(so['tep']['LONxxxxxxxx']['ban'])
        self.assertEqual(len(so['tep']['NHOxxxxxxxx']['ban']), 1)
        self.assertEqual(phien_ban.so_hang(so), {'lon': 1, 'nhieu': 0})
        phien_ban.ghi(self.kho, {'LONxxxxxxxx': lon}, self.now + 60)                   # lượt kéo sau: vẫn chờ, không băm
        self.assertFalse(phien_ban.doc(self.kho)['tep']['LONxxxxxxxx']['ban'])
        self.assertEqual(phien_ban.ghi_hang(self.kho, self.now + 90), 1)
        so = phien_ban.doc(self.kho)
        self.assertEqual(len(so['tep']['LONxxxxxxxx']['ban']), 1)
        self.assertEqual(phien_ban.so_hang(so), {'lon': 0, 'nhieu': 0})
        self.assertTrue(phien_ban.ban_dung(self.kho, so['tep']['LONxxxxxxxx']['ban'][0]))

    def test_qua_nhieu_tep_moi_trong_ngay(self):
        ds = {'MOI%08d' % i: self.tep('m%d.txt' % i, 10 + i) for i in range(3)}
        phien_ban.ghi(self.kho, ds, self.now)
        so = phien_ban.doc(self.kho)
        self.assertEqual(sum(1 for m in ds if so['tep'][m]['ban']), 2)
        self.assertEqual(phien_ban.so_hang(so), {'lon': 0, 'nhieu': 1})
        self.assertEqual(phien_ban.ghi_hang(self.kho, self.now + 30), 1)
        so = phien_ban.doc(self.kho)
        self.assertTrue(all(so['tep'][m]['ban'] for m in ds))
        self.assertEqual(phien_ban.so_hang(so), {'lon': 0, 'nhieu': 0})

    def test_tep_trong_hang_da_mat_thi_bo(self):
        lon = self.tep('lon2.pdf', 2000)
        phien_ban.ghi(self.kho, {'LON2xxxxxxx': lon}, self.now)
        os.remove(os.path.join(self.kho, lon[0]))
        phien_ban.ghi_hang(self.kho, self.now + 30)
        self.assertEqual(phien_ban.so_hang(phien_ban.doc(self.kho)), {'lon': 0, 'nhieu': 0})
