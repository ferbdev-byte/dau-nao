# -*- coding: utf-8 -*-
"""Máy chủ tự phát hành Bàn Việc sau lượt tự cập nhật (specs/015-tu-phat-hanh): quy tắc thuần, dấu kiểm đạt, cờ --tu-dong của
cong-cu/phat-hanh.py, vòng tự phát hành và ca mồi. Không bài nào chạy phat-hanh.py, thu_cap_nhat.py, rclone hay PyInstaller thật,
không trỏ vào C:\\Kho thật: mọi bước nặng thay bằng bản giả, kho là kho tạm của khung.
Bài nào tạo tệp trong Nhat-ky của kho tạm thì tự dọn (NhatKyVaCauHinh đếm tệp trong đó)."""
from khung import *  # noqa: F401,F403

NHAT_KY_DON = ('cap-nhat-dat.json', 'tu-phat-hanh.json', 'tu-phat-hanh.json.tam', 'tu-phat-hanh.log', 'tu-phat-hanh-hong.log',
               'cap-nhat-kiem.log', 'cap-nhat-kiem-hong.log', 'cap-nhat-dat.json.tam')


def don_nhat_ky():
    """Xoá các tệp bài của tệp này tạo trong Nhat-ky của kho tạm (sổ sự kiện giữ nguyên)."""
    for t in NHAT_KY_DON:
        p = os.path.join(KHO, '_DAU-NAO', 'Nhat-ky', t)
        if os.path.exists(p):
            os.remove(p)


SHA = 'a' * 40
SHA2 = 'b' * 40


class TuPhatHanhQuyTac(unittest.TestCase):
    """Quy tắc thuần trong thienkhu/mien.py: số bản trong mã, có đi tiếp không, mã kết quả sau tiến trình con, mục Cần để ý."""

    def test_phien_ban_trong_ma(self):
        self.assertEqual(mien.phien_ban_trong_ma('import os\nPHIEN_BAN = 64\nTHAY_DOI = {}\n'), 64)
        self.assertEqual(mien.phien_ban_trong_ma('PHIEN_BAN=7  # ghi chú\r\n'), 7)
        self.assertEqual(mien.phien_ban_trong_ma('PHIEN_BAN = 5\nPHIEN_BAN = 9\n'), 5)            # dòng khớp đầu tiên
        self.assertEqual(mien.phien_ban_trong_ma("PHIEN_BAN = 'x'\nPHIEN_BAN = 12\n"), 12)         # dòng chữ lạ không khớp khuôn
        for chu in ('PHIEN_BAN = 0\n', 'PHIEN_BAN = -3\n', 'x = 1\n', '', "PHIEN_BAN = 'abc'\n", '  PHIEN_BAN = 4\n', 'PHIEN_BAN = 4 x\n', None, 64, b'PHIEN_BAN = 3'):
            self.assertIsNone(mien.phien_ban_trong_ma(chu), repr(chu))
        with open(os.path.join(GOC, 'tram', 'tram.py'), encoding='utf-8') as f:
            self.assertEqual(mien.phien_ban_trong_ma(f.read()), tram.PHIEN_BAN)                    # đúng số bản của mã thật

    def test_xet_tu_phat_hanh(self):
        self.assertEqual(mien.xet_tu_phat_hanh(None, 63), 'ma-hong')
        self.assertEqual(mien.xet_tu_phat_hanh(None, None), 'ma-hong')
        self.assertEqual(mien.xet_tu_phat_hanh(64, 0), 'chua-co-ban')
        self.assertEqual(mien.xet_tu_phat_hanh(64, None), 'phieu-hong')
        self.assertEqual(mien.xet_tu_phat_hanh(63, 63), 'khong-can')
        self.assertEqual(mien.xet_tu_phat_hanh(62, 63), 'khong-can')                                # không bao giờ lùi bản
        self.assertEqual(mien.xet_tu_phat_hanh(64, 63), 'di-tiep')

    def test_ket_qua_phat_hanh_du_13_dong_cua_bang(self):
        k = mien.ket_qua_phat_hanh
        self.assertEqual(k(10, False, 64, 63, None), 'khong-can')                   # 1
        self.assertEqual(k(0, False, 64, 64, True), 'da-phat-hanh')                  # 2
        self.assertEqual(k(16, False, 64, 64, True), 'goi-hong')                     # 3: mã thoát khác 0
        self.assertEqual(k(0, True, 64, 64, True), 'goi-hong')                       # 3: quá giờ sau khi đã đặt đúng
        self.assertEqual(k(0, False, 64, 64, False), 'bam-lech')                     # 4 (D1): phiếu ghi bản mới mà băm lệch
        self.assertEqual(k(0, False, 64, 64, None), 'bam-lech')                      # 4: không băm được
        self.assertEqual(k(16, False, 64, 64, False), 'bam-lech')
        self.assertEqual(k(0, False, 64, -1, None), 'bam-lech')                      # 5: phiếu hỏng sau lượt
        self.assertEqual(k(15, False, 64, -1, None), 'bam-lech')
        for ma_thoat in (15, 0, 11, 12, 13, 14, 1, 2):
            self.assertEqual(k(ma_thoat, False, 64, None, None), 'phat-do', ma_thoat)  # 6: phiếu vắng sau lượt, kể cả 11-14
        self.assertEqual(k(None, True, 64, None, None), 'phat-do')                   # 6: quá giờ mà phiếu đã gỡ
        self.assertEqual(k(None, True, 64, 63, None), 'qua-gio')                     # 7
        self.assertEqual(k(10, True, 64, 63, None), 'qua-gio')                       # 1 chỉ khi không quá giờ
        self.assertEqual(k(11, False, 64, 63, None), 'chua-co-ban')                  # 8
        self.assertEqual(k(12, False, 64, 63, None), 'thieu-may-chu')                # 9
        self.assertEqual(k(13, False, 64, 63, None), 'dung-hong')                    # 10
        self.assertEqual(k(14, False, 64, 63, None), 'thu-chua-dat')                 # 11
        self.assertEqual(k(17, False, 64, 63, None), 'dat-hong')                     # 12
        for ma_thoat in (2, 15, 1, 99, -1, 0):
            self.assertEqual(k(ma_thoat, False, 64, 63, None), 'loi-khac', ma_thoat)  # 13: phiếu còn bản cũ

    def luot(self, kq, **kw):
        d = {'commit': 'a1b2c3d', 'ma': 64, 'dang': 63, 'kq': kq, 'lan': 1, 'luc': 1795500000.0, 'buoc': '', 'bai': []}
        d.update(kw)
        return d

    def test_can_de_y_khong_co_muc_cho_ket_qua_thuong_va_dau_vao_hong(self):
        for tt in (None, {}, [], 'x', 5, {'luot': 'x', 'phat': 3}, {'luot': [], 'phat': None}, {'luot': {}, 'phat': {}}):
            self.assertEqual(mien.tu_phat_hanh_can_de_y(tt), [], repr(tt))
        for kq in ('tat', 'khong-can', 'da-phat-hanh', 'da-khop', 'la-hoac', None):
            self.assertEqual(mien.tu_phat_hanh_can_de_y({'luot': self.luot(kq), 'phat': {}}), [], kq)
        for kq in ('da-phat-hanh', 'da-khop'):
            self.assertEqual(mien.tu_phat_hanh_can_de_y({'luot': {}, 'phat': self.luot(kq)}), [], kq)

    def test_can_de_y_moi_ket_qua_hong_co_mot_muc_dung_muc_va_hinh_dang(self):
        muc = {'ma-hong': mien.VUA, 'chua-co-ban': mien.VUA, 'phieu-hong': mien.VUA, 'kiem-hong': mien.VUA, 'thieu-may-chu': mien.VUA,
               'dung-hong': mien.VUA, 'thu-chua-dat': mien.VUA, 'dat-hong': mien.VUA, 'qua-gio': mien.VUA, 'loi-khac': mien.VUA}
        for kq, m in muc.items():
            W = mien.tu_phat_hanh_can_de_y({'luot': self.luot(kq), 'phat': {}})
            self.assertEqual(len(W), 1, kq)
            w = W[0]
            self.assertEqual(set(w), {'muc', 'ma', 'text', 'goi_y', 'do', 'nut', 'ai'}, kq)
            self.assertEqual(w['muc'], m, kq)
            self.assertTrue(w['ma'].startswith('tu-phat-hanh'), kq)
            self.assertIn('chưa tự phát hành được', w['text'], kq)
            self.assertIn('64', w['text'], kq)
            self.assertIn('a1b2c3d', w['text'], kq)
            self.assertNotIn('Bảo Long', w['text'] + w['goi_y'], kq)
            self.assertTrue(w['goi_y'], kq)
        for kq, m in (('phat-do', mien.CAO), ('bam-lech', mien.CAO), ('goi-hong', mien.THAP)):
            W = mien.tu_phat_hanh_can_de_y({'luot': {}, 'phat': self.luot(kq)})
            self.assertEqual([w['muc'] for w in W], [m], kq)
            self.assertIn('64', W[0]['text'])
            self.assertIn('a1b2c3d', W[0]['text'])
            self.assertNotIn('Bảo Long', W[0]['text'] + W[0]['goi_y'])
        ma = [w['ma'] for kq in list(muc) + ['phat-do', 'bam-lech', 'goi-hong']
              for w in mien.tu_phat_hanh_can_de_y({'luot': self.luot(kq) if kq in muc else {}, 'phat': {} if kq in muc else self.luot(kq)})]
        self.assertEqual(len(ma), len(set(ma)))                                     # mỗi kết quả một mã riêng

    def test_can_de_y_chu_rieng_cua_tung_ca(self):
        def w(kq, o='luot', **kw):
            tt = {'luot': {}, 'phat': {}}
            tt[o] = self.luot(kq, **kw)
            return mien.tu_phat_hanh_can_de_y(tt)[0]
        self.assertIn('python cong-cu/phat-hanh.py', w('chua-co-ban')['goi_y'])                    # cách chạy tay lần đầu
        x = w('thu-chua-dat')
        self.assertIn('8766-8768', x['goi_y'])                                                     # U5: Bàn Việc đang chạy trên máy chủ
        self.assertIn('máy chủ', x['goi_y'])
        self.assertIn('app\\may-chu.txt', w('thieu-may-chu')['goi_y'])
        self.assertIn('PyInstaller', w('dung-hong')['goi_y'])
        x = w('kiem-hong', buoc='bước kiểm thử, mã thoát 1', bai=['test_x.Lop.test_a'])
        self.assertIn('bước kiểm thử, mã thoát 1', x['text'])
        self.assertIn('test_x.Lop.test_a', x['text'])
        self.assertIn('còn nguyên', w('dat-hong')['text'] + w('dat-hong')['goi_y'])
        x = w('phat-do', 'phat')
        self.assertIn('phát hành dở', x['text'])
        self.assertIn('python cong-cu/phat-hanh.py', x['goi_y'])
        x = w('bam-lech', 'phat')
        self.assertIn('lệch mã băm, chưa xác minh', x['text'])
        self.assertNotIn('đã phát hành', x['text'])
        x = w('goi-hong', 'phat')
        self.assertIn('gói tải về chưa làm lại được', x['text'])
        self.assertIn('gói cũ', x['goi_y'])                                                         # U6: gói cũ còn dùng được
        self.assertIn('lần phát hành kế', x['goi_y'])
        self.assertIn('3 lượt', w('dung-hong', lan=3)['goi_y'])                                      # đủ lượt thì nói máy chủ thôi thử

    def test_goi_y_cua_bam_lech_noi_cach_sua_chay_duoc(self):
        """M2: phiếu đã ghi bản mới mà tệp lệch băm thì chạy tay ngay sẽ dừng ở "bản trong mã chưa lớn hơn": phải gỡ phiếu trước."""
        g = mien.tu_phat_hanh_can_de_y({'luot': {}, 'phat': self.luot('bam-lech')})[0]['goi_y']
        self.assertIn('phien-ban.json', g)
        self.assertIn('python cong-cu/phat-hanh.py', g)
        self.assertLess(g.index('phien-ban.json'), g.index('python cong-cu/phat-hanh.py'))          # gỡ phiếu trước, rồi mới chạy tay
        self.assertIn('bước thử', g)                                                                # đường tay khi đó không qua bước thử
        self.assertIn('bản kế', g)                                                                  # hoặc chờ bản kế

    def test_nhom_phat_hanh_chi_dung_tu_phat_khong_trung_muc(self):
        """N2: kết quả nhóm phát hành ghi cả luot lẫn phat, nhưng chỉ ra một mục (dựng từ phat)."""
        for kq in ('phat-do', 'bam-lech', 'goi-hong'):
            self.assertEqual(len(mien.tu_phat_hanh_can_de_y({'luot': self.luot(kq), 'phat': self.luot(kq)})), 1, kq)
            self.assertEqual(mien.tu_phat_hanh_can_de_y({'luot': self.luot(kq), 'phat': {}}), [], kq)
        W = mien.tu_phat_hanh_can_de_y({'luot': self.luot('chua-co-ban'), 'phat': self.luot('phat-do')})   # F3: mục của phat còn qua lượt sau
        self.assertEqual(sorted(w['muc'] for w in W), [mien.CAO, mien.VUA])

    def test_chu_khong_lo_gia_tri_la(self):
        x = mien.tu_phat_hanh_can_de_y({'luot': self.luot('kiem-hong', commit='C:\\Kho\\x' * 20, bai=['a b/c', 5] * 8, buoc='x' * 500), 'phat': {}})[0]
        self.assertNotIn('C:\\Kho', x['text'])
        self.assertNotIn('a b/c', x['text'])
        self.assertLess(len(x['text']), 400)


def kiem_gia(tc, ma_thoat=(0, 0, 0), ra=b''):
    """Ba lệnh kiểm giả của mc.cap_nhat (như CapNhat.kiem_gia ở test_may_chu): mã thoát cho trước, lệnh kiểm thử ghi `ra` vào sổ.
    Không bao giờ thoát tiến trình kiểm thử (threading.Timer giả). Trả danh sách (lệnh, đối số) đã gọi."""
    import subprocess as that
    import types
    goi, cu = [], mc.cap_nhat.subprocess

    def run(cmd, **k):
        i = len(goi)
        goi.append((cmd, k))
        if i == 2 and k.get('stdout') is not that.DEVNULL:
            k['stdout'].write(ra)
            k['stdout'].flush()
        return that.CompletedProcess(cmd, ma_thoat[i])
    mc.cap_nhat.subprocess = types.SimpleNamespace(run=run, DEVNULL=that.DEVNULL, TimeoutExpired=that.TimeoutExpired, PIPE=that.PIPE)
    hen, mc.cap_nhat.threading = mc.cap_nhat.threading, types.SimpleNamespace(Timer=lambda *a, **k: types.SimpleNamespace(start=lambda: None))
    tc.addCleanup(lambda: (setattr(mc.cap_nhat, 'subprocess', cu), setattr(mc.cap_nhat, 'threading', hen)))
    return goi


def git_gia(tc, head=SHA, behind='1', branch='main', dirty=''):
    """git giả cho mc.cap_nhat: rev-parse HEAD trả sha đầy đủ `head`, --short trả 7 ký tự đầu. Trả danh sách lệnh đã gọi."""
    calls = []

    def git(*a, timeout=90):
        calls.append(a)
        if a[:2] == ('rev-parse', '--abbrev-ref'):
            return 0, branch
        if a == ('rev-parse', 'HEAD'):
            return 0, head
        if a[:2] == ('rev-parse', '--short'):
            return 0, (head or '')[:7]
        if a[0] == 'rev-list':
            return 0, behind
        if a[0] == 'status':
            return 0, dirty
        if a[0] == 'merge-base':
            return 1, ''
        return 0, ''
    cu = mc.cap_nhat.git
    srv.git = git
    tc.addCleanup(setattr, srv, 'git', cu)
    return calls


class DauKiemDat(unittest.TestCase):
    """Hàm kiểm dùng chung chay_buoc_kiem, dấu kiểm đạt Nhat-ky\\cap-nhat-dat.json gắn sha đầy đủ, và một lượt update_tick của vòng."""

    def setUp(self):
        don_nhat_ky()
        self.addCleanup(don_nhat_ky)
        self.dau = os.path.join(srv.LOG_DIR, 'cap-nhat-dat.json')

    def test_kiem_dat_thi_ghi_dau_dung_sha_day_du(self):
        git_gia(self, head=SHA)
        kiem_gia(self, ra=b'OK\n')
        self.assertIn('msg', srv.update_apply())
        with open(self.dau, encoding='utf-8') as f:
            d = json.load(f)
        self.assertEqual(d['commit'], SHA)
        self.assertIsInstance(d['luc'], float)
        self.assertEqual(mc.cap_nhat.doc_dau_kiem(), SHA)

    def test_kiem_hong_thi_khong_co_dau(self):
        calls = git_gia(self, head=SHA)
        kiem_gia(self, ma_thoat=(0, 0, 1))
        self.assertIn('error', srv.update_apply())
        self.assertIn(('reset', '--hard', SHA), calls)
        self.assertFalse(os.path.exists(self.dau))
        self.assertIsNone(mc.cap_nhat.doc_dau_kiem())

    def test_sha_ngan_hay_la_thi_khong_ghi(self):
        for c in ('abc1234', 'A' * 40, 'g' * 40, 'a' * 39, '', None, 5, SHA + '\n'):
            mc.cap_nhat.ghi_dau_kiem(c)
            self.assertFalse(os.path.exists(self.dau), repr(c))
        mc.cap_nhat.ghi_dau_kiem(SHA2)
        self.assertEqual(mc.cap_nhat.doc_dau_kiem(), SHA2)
        self.assertFalse(os.path.exists(self.dau + '.tam'))                    # ghi bằng tệp tạm rồi đổi tên

    def test_tep_dau_hong_hay_sai_dang_thi_khong_co_dau(self):
        self.assertIsNone(mc.cap_nhat.doc_dau_kiem())                          # vắng
        for chu in ('không phải json', '[1, 2]', '{"commit": "abc1234"}', '{"commit": 5}', '{"luc": 1}', '"%s"' % SHA, '{"commit": "%s"}' % SHA.upper()):
            viet(self.dau, chu)
            self.assertIsNone(mc.cap_nhat.doc_dau_kiem(), chu)
        viet(self.dau, json.dumps({'commit': SHA, 'luc': 1.0}))
        self.assertEqual(mc.cap_nhat.doc_dau_kiem(), SHA)

    def test_chay_buoc_kiem_goi_dung_ba_lenh_han_va_moi_truong(self):
        goi = kiem_gia(self, ra=b'....\nOK\n')
        ok, ly_do, bai = mc.cap_nhat.chay_buoc_kiem('abc1234', 'def5678')
        self.assertEqual((ok, ly_do, bai), (True, '', []))
        self.assertEqual([os.path.basename(c[-1]) for c, _k in goi], ['canh-gac.pyw', '--check', 'test_server.py'])
        self.assertEqual([k['timeout'] for _c, k in goi], [180, 180, mc.cap_nhat.han_kiem_thu()])
        self.assertTrue(all((k['env']['THIENKHU_AUTO_UPDATE'], k['env']['KIEM_GIAO_DIEN']) == ('0', '0') for _c, k in goi))
        with open(os.path.join(srv.LOG_DIR, mc.cap_nhat.KIEM_LOG), encoding='utf-8') as f:
            self.assertIn('def5678', f.read())
        goi = kiem_gia(self, ma_thoat=(0, 0, 1), ra=b'FAIL: test_a (test_x.Lop.test_a)\ntoken=abc123def456\n')
        ok, ly_do, bai = mc.cap_nhat.chay_buoc_kiem('abc1234', 'def5678')
        self.assertEqual((ok, ly_do, bai), (False, 'bước kiểm thử, mã thoát 1', ['test_x.Lop.test_a']))
        with open(os.path.join(srv.LOG_DIR, mc.cap_nhat.KIEM_HONG), encoding='utf-8') as f:
            self.assertNotIn('abc123def456', f.read())                         # vẫn che bí mật như lượt cập nhật

    def test_xong_so_kiem_ghi_ban_hong_vao_ten_cho_truoc(self):
        p = os.path.join(srv.LOG_DIR, 'tu-phat-hanh.log')
        so = open(p, 'wb')
        so.write(b'FAIL: test_b (test_y.Lop.test_b)\npassword=Abcdef123456\n')
        self.assertEqual(mc.cap_nhat._xong_so_kiem(so, False, hong='tu-phat-hanh-hong.log'), ['test_y.Lop.test_b'])
        with open(os.path.join(srv.LOG_DIR, 'tu-phat-hanh-hong.log'), encoding='utf-8') as f:
            self.assertNotIn('Abcdef123456', f.read())
        self.assertFalse(os.path.exists(os.path.join(srv.LOG_DIR, mc.cap_nhat.KIEM_HONG)))

    def tick(self, behind, nem=False):
        import types
        goi = []
        u = {'ok': True, 'branch': 'main', 'head': 'abc1234', 'behind': behind, 'dirty': False, 'merged': False}
        cu = {k: getattr(mc.cap_nhat, k) for k in ('update_check', 've_main', 'update_apply', 'AUTO_UPDATE')}
        mc.cap_nhat.update_check = lambda fetch=True: u
        mc.cap_nhat.ve_main = lambda x: x
        mc.cap_nhat.update_apply = lambda auto=False: goi.append(('update_apply', auto)) or {'msg': ''}
        mc.cap_nhat.AUTO_UPDATE = True
        co = 'phat_hanh' in vars(mc)
        ph_cu = getattr(mc, 'phat_hanh', None)

        def tu(x):
            goi.append(('tu_phat_hanh', x))
            if nem:
                raise RuntimeError('hỏng thử')
        mc.phat_hanh = types.SimpleNamespace(tu_phat_hanh=tu)

        def tra():
            for k, v in cu.items():
                setattr(mc.cap_nhat, k, v)
            if co:
                mc.phat_hanh = ph_cu
            else:
                del mc.phat_hanh
        self.addCleanup(tra)
        return goi, u

    def test_update_tick_khong_cham_thi_goi_tu_phat_hanh_mot_lan(self):
        goi, u = self.tick(0)
        mc.cap_nhat.update_tick()
        self.assertEqual(goi, [('tu_phat_hanh', u)])

    def test_update_tick_cham_thi_cap_nhat_khong_tu_phat_hanh(self):
        goi, _u = self.tick(2)
        mc.cap_nhat.update_tick()
        self.assertEqual(goi, [('update_apply', True)])

    def test_update_tick_tu_phat_hanh_nem_loi_thi_khong_ne_ra_ngoai(self):
        goi, u = self.tick(0, nem=True)
        mc.cap_nhat.update_tick()                                              # không ném
        self.assertEqual(goi, [('tu_phat_hanh', u)])


def bam_tep(p):
    with open(p, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


class PhatHanhTuDong(unittest.TestCase):
    """cong-cu/phat-hanh.py --tu-dong (contracts/phat-hanh-tu-dong.md): mã thoát từng chỗ dừng, phat() so mã băm trước khi gỡ phiếu và
    trước khi ghi phiếu, goi_tai_ve() kiểm gói tạm trước khi thay gói cũ. dung, thu, _diet, dat_rclone luôn là bản giả."""

    def setUp(self):
        import types
        spec = importlib.util.spec_from_file_location('phat_hanh_tu_dong_thu', os.path.join(GOC, 'cong-cu', 'phat-hanh.py'))
        ph = self.ph = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ph)
        goc = tempfile.mkdtemp(dir=TMP)
        self.kho, ph.REPO = os.path.join(goc, 'Kho'), os.path.join(goc, 'repo')
        os.makedirs(os.path.join(ph.REPO, 'app'))                              # không tạo app\build: phat() tự tạo (N5)
        viet(os.path.join(ph.REPO, 'app', 'may-chu.txt'), 'AAAAAAA-BBBBBBB-CCCCCCC-DDDDDDD-EEEEEEE-FFFFFFF-GGGGGGG-HHHHHHH')
        self.d = os.path.join(self.kho, 'Chung', 'Claude', 'tram')
        os.makedirs(self.d)
        viet(os.path.join(self.d, 'Tram.exe'), 'exe bản 63 cũ')
        self.phieu = os.path.join(self.d, 'phien-ban.json')
        viet(self.phieu, json.dumps({'sha256': bam_tep(os.path.join(self.d, 'Tram.exe')), 'size': os.path.getsize(os.path.join(self.d, 'Tram.exe')),
                                     'luc': 1.0, 'phien_ban': 63}))
        self.cu = (bam_tep(self.phieu), bam_tep(os.path.join(self.d, 'Tram.exe')))
        self.exe = os.path.join(goc, 'BanViec.exe')
        viet(self.exe, 'exe bản 64 mới, đã thử')
        self.goi = goi = []
        ph.dung = lambda: goi.append('dung') or self.exe
        ph.dat_rclone = lambda k: goi.append('rclone')
        ph.goi_tai_ve = lambda exe: goi.append('goi')
        ph.time = types.SimpleNamespace(time=time.time, sleep=lambda s: goi.append(('ngu', s)))
        self.tcn = tcn = types.ModuleType('thu_cap_nhat')
        tcn.thu = lambda exe, k: goi.append('thu') or (8, 8)
        tcn._diet = lambda g: goi.append(('diet', g))
        cu_tcn, argv, cu_ban = sys.modules.get('thu_cap_nhat'), sys.argv, tram.PHIEN_BAN
        sys.modules['thu_cap_nhat'] = tcn
        tram.PHIEN_BAN = 64

        def tra():
            sys.argv, tram.PHIEN_BAN = argv, cu_ban
            if cu_tcn:
                sys.modules['thu_cap_nhat'] = cu_tcn
            else:
                sys.modules.pop('thu_cap_nhat', None)
        self.addCleanup(tra)

    def chay(self, *them):
        import contextlib
        sys.argv = ['phat-hanh.py', '--kho', self.kho, '--tu-dong'] + list(them)
        ra = io.StringIO()
        with contextlib.redirect_stdout(ra):
            ma = self.ph.main()
        self.ra = ra.getvalue()
        return ma

    def phat_im(self):
        import contextlib
        with contextlib.redirect_stdout(io.StringIO()):
            return self.ph.phat(self.exe, self.kho, [])

    def con_nguyen(self):
        self.assertEqual((bam_tep(self.phieu), bam_tep(os.path.join(self.d, 'Tram.exe'))), self.cu)

    def test_co_cam_di_cung_tu_dong_thi_tra_2_truoc_moi_buoc(self):
        for them in (('--dat-ngay', 'An'), ('--khong-thu',), ('--khong-thu', '--dat-ngay', 'Binh')):
            del self.goi[:]
            self.assertEqual(self.chay(*them), 2, them)                       # main() TRẢ về 2, không ném SystemExit của argparse (N4)
            self.assertEqual(self.goi, [], them)
            self.assertIn('--tu-dong', self.ra)
            self.con_nguyen()

    def test_ban_ma_khong_lon_hon_thi_10(self):
        for ban in (63, 62):
            tram.PHIEN_BAN = ban
            self.assertEqual(self.chay(), 10)
        self.assertEqual(self.goi, [])
        self.con_nguyen()

    def test_chua_co_ban_dang_phat_hanh_thi_11_khong_dung_khong_phat(self):
        os.remove(self.phieu)
        self.ph.phat = lambda *a: self.goi.append('phat')
        self.assertEqual(self.chay(), 11)
        self.assertEqual(self.goi, [])                                         # không bỏ bước thử: dừng, không dựng, không phát hành

    def test_thieu_may_chu_va_goi_cu_thi_12(self):
        os.remove(os.path.join(self.ph.REPO, 'app', 'may-chu.txt'))
        self.assertEqual(self.chay(), 12)
        self.assertEqual(self.goi, [])
        self.con_nguyen()

    def test_dung_hong_thi_13(self):
        self.ph.dung = lambda: self.goi.append('dung') and None
        self.assertEqual(self.chay(), 13)
        self.assertEqual(self.goi, ['dung'])
        self.con_nguyen()

    def test_thu_chua_dat_thi_14_va_don_ban_thu_mo_coi_truoc(self):
        self.tcn.thu = lambda exe, k: self.goi.append('thu') or (3, 8)
        self.assertEqual(self.chay(), 14)
        g = os.path.join(self.ph.REPO, 'Cho-xoa', 'thu-cap-nhat')
        self.assertEqual(self.goi[0], 'dung')
        self.assertEqual(self.goi[1], ('diet', g))                             # L5: dọn Bàn Việc thử mồ côi của lượt trước
        self.assertEqual(self.goi[-1], 'thu')
        self.assertNotIn('rclone', self.goi)
        self.con_nguyen()

    def test_don_ban_thu_hong_thi_van_thu(self):
        def diet(g):
            self.goi.append('diet')
            raise OSError('powershell hỏng')
        self.tcn._diet = diet
        self.ph.phat = lambda exe, k, dat: self.goi.append(('phat', dat))
        self.assertEqual(self.chay(), 0)                                       # N6: dọn hỏng thì vẫn thử, rồi đi tiếp
        self.assertIn('thu', self.goi)
        self.assertIn(('phat', []), self.goi)

    def test_phat_nem_chua_go_phieu_thi_17_loi_khac_thi_15(self):
        def nem(loi):
            def phat(exe, k, dat):
                self.goi.append(('phat', dat))
                raise loi
            return phat
        self.ph.phat = nem(self.ph.ChuaGoPhieu('chép tạm lệch'))
        self.assertEqual(self.chay(), 17)
        self.ph.phat = nem(RuntimeError('đặt hỏng'))
        self.assertEqual(self.chay(), 15)
        self.assertEqual([x for x in self.goi if isinstance(x, tuple) and x[0] == 'phat'], [('phat', []), ('phat', [])])   # không bao giờ đặt vào hộp thư bàn nào
        self.assertNotIn('goi', self.goi)

    def test_goi_tai_ve_hong_thi_16(self):
        self.ph.phat = lambda exe, k, dat: self.goi.append(('phat', dat))
        for loi in (SystemExit('Gói zip hỏng: x'), zipfile.BadZipFile('x'), OSError('đầy ổ')):
            def goi(exe, loi=loi):
                raise loi
            self.ph.goi_tai_ve = goi
            self.assertEqual(self.chay(), 16, repr(loi))

    def test_du_thi_0_phieu_moi_dung_bam_va_khong_dat_hop_thu(self):
        self.assertEqual(self.chay(), 0)
        self.assertEqual([x for x in self.goi if not isinstance(x, tuple)], ['dung', 'thu', 'rclone', 'goi'])
        with open(self.phieu, encoding='utf-8') as f:
            p = json.load(f)
        self.assertEqual((p['phien_ban'], p['sha256'], p['size']), (64, bam_tep(self.exe), os.path.getsize(self.exe)))
        self.assertEqual(bam_tep(os.path.join(self.d, 'Tram.exe')), bam_tep(self.exe))
        self.assertEqual(hop_thu.ban_phat_hanh(self.d)['phien_ban'], 64)
        self.assertFalse(os.path.exists(os.path.join(self.ph.REPO, 'app', 'build', 'Tram.exe.tam')))
        self.assertFalse(os.path.exists(self.phieu + '.tam'))
        self.assertFalse(os.path.exists(os.path.join(self.kho, 'Nhan-vien')))   # đường tự động không ghi gì vào thư mục nhân sự

    def test_ban_chep_tam_lech_bam_thi_chua_go_phieu_ban_cu_con_nguyen(self):
        that = shutil.copyfile

        def chep(a, b, **k):
            r = that(a, b, **k)
            if b.endswith('.tam'):
                with open(b, 'r+b') as f:                                       # cùng cỡ, sai một byte
                    c = f.read(1)
                    f.seek(0)
                    f.write(bytes([c[0] ^ 1]))
            return r
        from unittest import mock
        with mock.patch.object(shutil, 'copyfile', chep):
            with self.assertRaises(self.ph.ChuaGoPhieu):
                self.phat_im()
        self.con_nguyen()
        self.assertFalse(os.path.exists(os.path.join(self.ph.REPO, 'app', 'build', 'Tram.exe.tam')))
        with mock.patch.object(shutil, 'copyfile', chep):
            self.assertEqual(self.chay(), 17)                                  # qua đường tự động: mã 17, phiếu và tệp cũ còn nguyên
        self.con_nguyen()

    def test_ban_da_dat_lech_bam_thi_khong_ghi_phieu(self):
        that = os.replace

        def doi(a, b):
            that(a, b)
            if str(b).endswith('Tram.exe'):
                with open(b, 'ab') as f:
                    f.write(b'!')
        from unittest import mock
        with mock.patch.object(os, 'replace', doi):
            with self.assertRaises(Exception) as cm:
                self.phat_im()
        self.assertNotIsInstance(cm.exception, self.ph.ChuaGoPhieu)
        self.assertFalse(os.path.exists(self.phieu))                           # không có phiếu mới cho tệp lệch băm
        self.assertNotIn('rclone', self.goi)

    def test_khong_doi_ten_duoc_thi_chep_de_va_van_so_bam(self):
        that = os.replace
        lan = []

        def doi(a, b):
            if str(b).endswith('Tram.exe'):
                lan.append(1)
                raise PermissionError('tệp đang mở')
            return that(a, b)
        from unittest import mock
        with mock.patch.object(os, 'replace', doi):
            self.phat_im()
        self.assertEqual(lan, [1])
        self.assertEqual(bam_tep(os.path.join(self.d, 'Tram.exe')), bam_tep(self.exe))
        self.assertEqual(hop_thu.ban_phat_hanh(self.d)['sha256'], bam_tep(self.exe))
        self.assertFalse(os.path.exists(os.path.join(self.ph.REPO, 'app', 'build', 'Tram.exe.tam')))   # N5: xoá .tam sau khi chép đè

    def test_chep_de_hong_ca_ba_lan_thi_loi_va_khong_ghi_phieu(self):
        from unittest import mock
        that = shutil.copyfile

        def chep(a, b, **k):
            if str(b).endswith('Tram.exe'):
                raise PermissionError('vẫn đang mở')
            return that(a, b, **k)

        def doi(a, b):
            raise PermissionError('tệp đang mở')
        with mock.patch.object(os, 'replace', doi), mock.patch.object(shutil, 'copyfile', chep):
            with self.assertRaises(OSError):
                self.phat_im()
        self.assertEqual([x for x in self.goi if isinstance(x, tuple) and x[0] == 'ngu'], [('ngu', 2), ('ngu', 2)])   # 3 lần, cách 2 giây
        self.assertFalse(os.path.exists(self.phieu))

    def goi_that(self):
        """Dựng đủ tệp cho goi_tai_ve thật trong REPO tạm, kèm một gói cũ; trả về (đường dẫn gói, mã băm gói cũ)."""
        R = self.ph.REPO
        viet(os.path.join(R, 'tram', 'goi', 'HUONG-DAN.txt'), 'Hướng dẫn cài\n')
        viet(os.path.join(R, 'tram', 'goi', self.ph.TEN_PDF), '%PDF giả')
        viet(os.path.join(R, 'docs', 'DUNG-HANG-NGAY.md'), 'Dùng hằng ngày')
        z = os.path.join(R, 'app', 'BanViec-Bao-Long-Scrap.zip')
        with zipfile.ZipFile(z, 'w') as zf:
            zf.writestr(self.ph.GOC_ZIP + 'BanViec.exe', 'exe bản 63 cũ')
        return z, bam_tep(z)

    def test_goi_tam_hong_thi_goi_cu_con_nguyen(self):
        spec = importlib.util.spec_from_file_location('phat_hanh_goi_thu', os.path.join(GOC, 'cong-cu', 'phat-hanh.py'))
        ph = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ph)
        ph.REPO = self.ph.REPO
        z, cu = self.goi_that()
        from unittest import mock
        with mock.patch.object(zipfile.ZipFile, 'testzip', lambda self: 'BanViec-Bao-Long-Scrap/BanViec.exe'):
            with self.assertRaises(SystemExit):
                ph.goi_tai_ve(self.exe)
        self.assertEqual(bam_tep(z), cu)                                       # U6: gói cũ còn nguyên
        self.assertFalse(os.path.exists(z + '.tam'))
        import contextlib
        with contextlib.redirect_stdout(io.StringIO()):
            ph.goi_tai_ve(self.exe)                                            # gói tốt thì thay gói cũ như trước
        with zipfile.ZipFile(z) as zf:
            self.assertEqual(hashlib.sha256(zf.read(ph.GOC_ZIP + 'BanViec.exe')).hexdigest(), bam_tep(self.exe))
        self.assertFalse(os.path.exists(z + '.tam'))
