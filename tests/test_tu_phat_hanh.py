# -*- coding: utf-8 -*-
"""Máy chủ tự phát hành Bàn Việc sau lượt tự cập nhật (specs/015-tu-phat-hanh): quy tắc thuần, dấu kiểm đạt, cờ --tu-dong của
cong-cu/phat-hanh.py, vòng tự phát hành và ca mồi. Không bài nào chạy phat-hanh.py, thu_cap_nhat.py, rclone hay PyInstaller thật,
không trỏ vào C:\\Kho thật: mọi bước nặng thay bằng bản giả, kho là kho tạm của khung.
Bài nào tạo tệp trong Nhat-ky của kho tạm thì tự dọn (NhatKyVaCauHinh đếm tệp trong đó)."""
from khung import *  # noqa: F401,F403


def tam_cua(dich):
    """Tệp tạm của ghi an toàn cho đích (B22): <tên đích>.<pid>.<n>.dang-ghi.tmp, cạnh đích hay trong .dang-ghi khi đã đặt chỗ."""
    from thienkhu import ghi_an_toan as gat
    ten, ra = os.path.basename(dich), []
    for d in {os.path.dirname(dich), gat._CHO['thu_muc'] or os.path.dirname(dich)}:
        if os.path.isdir(d):
            ra += [os.path.join(d, t) for t in os.listdir(d) if t.startswith(ten + '.') and gat.MAU_TAM.match(t)]
    return ra

NHAT_KY_DON = ('cap-nhat-dat.json', 'tu-phat-hanh.json', 'tu-phat-hanh.json.bak', 'tu-phat-hanh.log', 'tu-phat-hanh-hong.log',
               'cap-nhat-kiem.log', 'cap-nhat-kiem-hong.log', 'cap-nhat-dang-kiem.json')


def don_nhat_ky():
    """Xoá các tệp bài của tệp này tạo trong Nhat-ky của kho tạm (sổ sự kiện giữ nguyên), kể cả hai sổ của B26, .bak và bản hỏng giữ lại."""
    nk = os.path.join(KHO, '_DAU-NAO', 'Nhat-ky')
    for t in NHAT_KY_DON:
        p = os.path.join(nk, t)
        if os.path.exists(p):
            os.remove(p)
    for t in os.listdir(nk) if os.path.isdir(nk) else ():
        if t.startswith(('luot-thu.json', 'ban-dang-phat.json')):
            os.remove(os.path.join(nk, t))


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
        x = w('goi-hong', 'phat')                                                                   # B19: buoc trống thì lời trung tính
        self.assertIn('tệp cài cho máy mới chưa làm lại được', x['text'])
        self.assertNotIn('còn nguyên', x['text'] + x['goi_y'])                                      # không biết trạng thái thì không hứa
        self.assertIn('các lượt tự phát hành sau', x['goi_y'])                                     # I7: máy chủ tự làm lại, không chờ bản kế
        self.assertNotIn('lần phát hành kế', x['goi_y'])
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


def git_gia(tc, head=SHA, behind='1', branch='main', dirty='', origin=None):
    """git giả cho mc.cap_nhat: rev-parse HEAD trả sha đầy đủ `head`, --short trả 7 ký tự đầu, rev-parse origin/main trả `origin`
    (mặc định bằng head). Trạng thái nằm ở tc.git_tt, bài đổi được giữa lượt (HEAD đổi, cây bẩn); 'doi_sau': n thì sau n lần đọc HEAD
    trả tc.git_tt['head_sau']. Trả danh sách lệnh đã gọi."""
    calls = []
    o = tc.git_tt = {'head': head, 'dirty': dirty, 'origin': head if origin is None else origin, 'doc_head': 0}

    def git(*a, timeout=90):
        calls.append(a)
        if a[:2] == ('rev-parse', '--abbrev-ref'):
            return 0, branch
        if a == ('rev-parse', 'HEAD'):
            o['doc_head'] += 1
            if 'doi_sau' in o and o['doc_head'] > o['doi_sau']:
                o['head'] = o['head_sau']
            return 0, o['head']
        if a == ('rev-parse', 'origin/main'):
            return 0, o['origin']
        if a[:2] == ('rev-parse', '--short'):
            return 0, (o['head'] or '')[:7]
        if a[0] == 'rev-list':
            return 0, behind
        if a[0] == 'status':
            return 0, o['dirty']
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
        self.assertEqual(tam_cua(self.dau), [])                                # ghi an toàn: không sót tệp tạm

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
        ph.goi_tai_ve = lambda exe, ten=ph.TEN_TEP_CAI: goi.append('goi' if ten == ph.TEN_TEP_CAI else ('goi', ten))   # B48: tệp cài bản thử ghi riêng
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
        self.ph.phat = lambda exe, k, dat, nguon='phat-tay': self.goi.append(('phat', dat))
        self.assertEqual(self.chay(), 0)                                       # N6: dọn hỏng thì vẫn thử, rồi đi tiếp
        self.assertIn('thu', self.goi)
        self.assertIn(('phat', []), self.goi)

    def test_phat_nem_chua_go_phieu_thi_17_loi_khac_thi_15(self):
        def nem(loi):
            def phat(exe, k, dat, nguon='phat-tay'):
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
        self.ph.phat = lambda exe, k, dat, nguon='phat-tay': self.goi.append(('phat', dat))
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
        self.assertEqual(tam_cua(os.path.join(self.d, 'Tram.exe')), [])
        self.assertEqual(tam_cua(self.phieu), [])
        self.assertFalse(os.path.exists(os.path.join(self.kho, 'Nhan-vien')))   # đường tự động không ghi gì vào thư mục nhân sự

    def test_ban_chep_tam_lech_bam_thi_chua_go_phieu_ban_cu_con_nguyen(self):
        that = shutil.copyfile

        def chep(a, b, **k):
            r = that(a, b, **k)
            if b.endswith('.dang-ghi.tmp'):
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
        self.assertEqual(tam_cua(os.path.join(self.d, 'Tram.exe')), [])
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

    def test_khong_doi_ten_duoc_thi_thu_lai_khong_chep_de(self):
        """Codex gói 1 mục 5 / gói 2 mục 1: đổi tên vào Tram.exe hỏng (tệp đang mở) thì thử lại đổi tên, cách 2 giây; không bao giờ chép đè
        lên Tram.exe (bị giết giữa lần chép đè là để lại exe dở mang tên thật)."""
        from unittest import mock
        that, lan = os.replace, []

        def doi(a, b):
            if str(b).endswith('Tram.exe') and len(lan) < 2:
                lan.append(1)
                raise PermissionError('tệp đang mở')
            return that(a, b)
        chep = []
        that_chep = shutil.copyfile
        with mock.patch.object(os, 'replace', doi),                 mock.patch.object(shutil, 'copyfile', lambda a, b, **k: chep.append(str(b)) or that_chep(a, b, **k)):
            self.phat_im()
        self.assertEqual(lan, [1, 1])
        self.assertEqual([x for x in self.goi if isinstance(x, tuple) and x[0] == 'ngu'], [('ngu', 2), ('ngu', 2)])
        self.assertFalse([c for c in chep if c.endswith('Tram.exe')], chep)       # chép chỉ vào tạm, không vào Tram.exe
        self.assertEqual(bam_tep(os.path.join(self.d, 'Tram.exe')), bam_tep(self.exe))
        self.assertEqual(hop_thu.ban_phat_hanh(self.d)['sha256'], bam_tep(self.exe))
        self.assertEqual(tam_cua(os.path.join(self.d, 'Tram.exe')), [])

    def test_doi_ten_hong_ca_ba_lan_thi_giu_ban_cu_va_phieu_cu(self):
        """Tram.exe bị giữ suốt ba lần thử: giữ nguyên bản đang phát hành (exe và phiếu cũ đúng byte), xoá tạm, báo ChuaGoPhieu để lượt
        sau thử lại (đường tự động trả 17); không chép gì vào Tram.exe."""
        from unittest import mock
        chep = []
        that_chep = shutil.copyfile

        that = os.replace

        def doi(a, b):
            if str(b).endswith('Tram.exe'):
                raise PermissionError('tệp đang mở')
            return that(a, b)
        with mock.patch.object(os, 'replace', doi),                 mock.patch.object(shutil, 'copyfile', lambda a, b, **k: chep.append(str(b)) or that_chep(a, b, **k)):
            with self.assertRaises(self.ph.ChuaGoPhieu):
                self.phat_im()
        self.assertEqual([x for x in self.goi if isinstance(x, tuple) and x[0] == 'ngu'], [('ngu', 2), ('ngu', 2)])   # 3 lần, cách 2 giây
        self.assertFalse([c for c in chep if c.endswith('Tram.exe')], chep)
        self.con_nguyen()
        self.assertEqual(tam_cua(os.path.join(self.d, 'Tram.exe')), [])
        self.assertNotIn('rclone', self.goi)


    def sap_khi_thay_exe(self, sau_thay=False):
        """Tiến trình dừng hẳn (sập, bị giết) sau khi gỡ phiếu cũ, trước (hay ngay sau, sau_thay) khi thay được Tram.exe: KeyboardInterrupt
        không nhánh nào của phat() bắt, như lệnh giết."""
        from unittest import mock
        that = os.replace

        def doi(a, b):
            if str(b).endswith('Tram.exe'):
                if sau_thay:
                    that(a, b)
                raise KeyboardInterrupt
            return that(a, b)
        with mock.patch.object(os, 'replace', doi):
            with self.assertRaises(KeyboardInterrupt):
                self.phat_im()
        self.assertFalse(os.path.exists(self.phieu))

    def test_cam_sai_hay_kho_sai_khong_tao_dang_ghi(self):
        """Review gộp B22-1 NÊN SỬA 9: cờ cấm đi cùng nhau thì trả 2 trước khi tạo gì (không có _DAU-NAO\\.dang-ghi); --kho không có thì không
        dựng cây <kho>\\_DAU-NAO\\.dang-ghi; không đặt được chỗ tạm thì công cụ đi tiếp tới chỗ dừng thường, không dừng bằng traceback."""
        import contextlib
        self.addCleanup(self.ph.gat._CHO.update, dict(self.ph.gat._CHO))
        dg = os.path.join(self.kho, '_DAU-NAO', '.dang-ghi')
        self.assertEqual(self.chay('--khong-thu'), 2)
        self.assertFalse(os.path.exists(dg))
        sai = os.path.join(os.path.dirname(self.kho), 'Kho-khong-co')
        sys.argv = ['phat-hanh.py', '--kho', sai, '--tu-dong']
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.ph.main(), 11)
        self.assertFalse(os.path.exists(sai))
        os.makedirs(os.path.dirname(dg))
        viet(dg, 'tệp chiếm tên .dang-ghi')
        tram.PHIEN_BAN = 63
        self.assertEqual(self.chay(), 10, self.ra)
        self.assertIn('.dang-ghi', self.ra)

    def test_sap_sau_khi_go_phieu_thi_lan_mo_lai_tra_phieu_cu(self):
        """Codex lượt 2 gói 1b mục 4 (phần nhận, không tự lành: lần mở lại trước đây trả 11 và đứng đó): sập sau khi gỡ phiếu, trước khi thay
        được Tram.exe. Lần chạy kế tiếp trả đúng phiếu cũ (byte) vì Tram.exe còn đúng bản đó, rồi đi tiếp như thường: không có bản mới thì 10
        với bản đang phát hành còn nguyên; có bản mới thì phát hành."""
        self.sap_khi_thay_exe()
        tram.PHIEN_BAN = 63
        self.assertEqual(self.chay(), 10, self.ra)
        self.con_nguyen()
        self.sap_khi_thay_exe()
        tram.PHIEN_BAN = 64
        self.assertEqual(self.chay(), 0, self.ra)
        self.assertEqual(hop_thu.ban_phat_hanh(self.d)['sha256'], bam_tep(self.exe))
        self.assertEqual([t for t in os.listdir(os.path.join(self.kho, '_DAU-NAO', 'Nhat-ky')) if not t.startswith('ban-dang-phat.json')],
                         [])                                                   # bản phiếu giữ tạm đã bỏ (sổ riêng B26 thì ở lại)

    def test_sap_sau_khi_thay_exe_thi_khong_tra_phieu_cu(self):
        """Codex lượt 2 gói 1b mục 4: Tram.exe đã là bản mới mà phiếu mới chưa ghi: không bao giờ trả phiếu cũ cho một Tram.exe khác (máy nhân
        viên sẽ nhận nhầm); dừng ở 11 như trước, chờ người điều hành chạy tay."""
        self.sap_khi_thay_exe(sau_thay=True)
        self.assertEqual(self.chay(), 11, self.ra)
        self.assertFalse(os.path.exists(self.phieu))


TRUONG = {'commit', 'ma', 'dang', 'kq', 'lan', 'luc', 'buoc', 'bai'}   # data-model mục 2: chỉ các trường này lên /api/state
_VANG = object()                                                         # mô-đun chưa có tên đó: trả lại bằng cách xoá


class _Vong:
    """Khung chung cho bài vòng tự phát hành (TuPhatHanhVong, TuPhatHanhMoi): kho tạm của khung, tram.py giả, chỗ phát hành giả,
    git giả trả BOOT_HEAD, tiến trình con phat-hanh.py giả (đặt phiếu và Tram.exe theo ca), notify giả. Dấu kiểm đặt sẵn đúng BOOT_HEAD."""

    def setUp(self):
        import subprocess as sp
        import types
        self.ph = ph = mc.phat_hanh
        don_nhat_ky()
        self.addCleanup(don_nhat_ky)
        goc = tempfile.mkdtemp(dir=TMP)
        self.tram_py = os.path.join(goc, 'tram.py')
        viet(self.tram_py, 'PHIEN_BAN = 64\n')
        self.d = os.path.join(goc, 'tram')
        os.makedirs(self.d)
        cu = {k: getattr(ph, k, _VANG) for k in ('TRAM_PY', 'PH_DIR', 'BOOT_HEAD', 'subprocess', 'notify', 'TEP_CAI', 'SO_TEP_CAI', 'ZIP_CU')}
        app = os.path.join(goc, 'app')                                         # R22: tệp cài, sổ, zip cũ ở thư mục tạm, không bao giờ REPO\app thật
        os.makedirs(app)
        ph.TEP_CAI, ph.SO_TEP_CAI, ph.ZIP_CU = (os.path.join(app, t) for t in ('Cai-Ban-Viec.exe', 'Cai-Ban-Viec.json', 'BanViec-cu.zip'))
        self.so_theo_phieu = True                                              # mặc định tệp cài khớp phiếu: bài cũ giữ nghĩa
        self.dat_phieu(63)
        cu_auto = mc.cap_nhat.AUTO_UPDATE
        cu_kiem = self.kiem_that = mc.cap_nhat.chay_buoc_kiem
        ph.TRAM_PY, ph.PH_DIR, ph.BOOT_HEAD = self.tram_py, self.d, SHA
        mc.cap_nhat.AUTO_UPDATE = True
        self.git = git_gia(self, head=SHA, behind='0')
        mc.cap_nhat.ghi_dau_kiem(SHA)
        self.tin = []
        ph.notify = lambda t: self.tin.append(t)
        self.kiem = []
        self.kiem_ra = (True, '', [])
        mc.cap_nhat.chay_buoc_kiem = lambda c, m: self.kiem.append((c, m)) or self.kiem_ra
        self.goi, self.chay_lenh = [], []
        self.ma_thoat, self.qua_gio, self.ra = 0, False, b'dong ra cua phat-hanh.py\n'
        self.hanh = lambda: self.dat_phieu(64)                                # ca mặc định: đặt đúng bản 64, đúng mã băm
        tc = self

        class P:
            def __init__(s, cmd, **k):
                tc.goi.append((cmd, k))
                s.pid, s.dung = 4321, False
                if hasattr(k.get('stdout'), 'write'):
                    k['stdout'].write(tc.ra)
                tc.hanh()

            def wait(s, timeout=None):
                if tc.qua_gio and not s.dung:
                    raise sp.TimeoutExpired('phat-hanh.py', timeout)
                return tc.ma_thoat

            def kill(s):
                s.dung = True
        ph.subprocess = types.SimpleNamespace(Popen=P, run=lambda cmd, **k: self.chay_lenh.append(cmd) or sp.CompletedProcess(cmd, 0),
                                              DEVNULL=sp.DEVNULL, STDOUT=sp.STDOUT, PIPE=sp.PIPE, TimeoutExpired=sp.TimeoutExpired)
        ch = srv.CONF_KHO
        cu_ch = open(ch, 'rb').read() if os.path.exists(ch) else None

        def tra():
            for k, v in cu.items():
                if v is _VANG:
                    delattr(ph, k)
                else:
                    setattr(ph, k, v)
            mc.cap_nhat.AUTO_UPDATE, mc.cap_nhat.chay_buoc_kiem = cu_auto, cu_kiem
            if cu_ch is None:
                if os.path.exists(ch):
                    os.remove(ch)
            else:
                with open(ch, 'wb') as f:
                    f.write(cu_ch)
            don_nhat_ky()
            ph.nap()
        self.addCleanup(tra)
        self.cau_hinh(None)
        ph.nap()
        ph._HEAD_DA_BAO.clear()                                                 # lời "bỏ lượt" chỉ báo một lần mỗi lần máy chủ chạy: mỗi bài như máy chủ mới
        self.ev0 = mc.nen._ev
        self.u = {'ok': True, 'branch': 'main', 'head': SHA[:7], 'behind': 0, 'dirty': False, 'merged': False}

    def cau_hinh(self, khoa):
        """Ghi khoá tu_phat_hanh_ban_viec vào cau-hinh.json của kho tạm (None: không có khoá)."""
        ch = srv.CONF_KHO
        c = srv.load_conf(ch)
        c.pop('tu_phat_hanh_ban_viec', None)
        if khoa is not None:
            c['tu_phat_hanh_ban_viec'] = khoa
        viet(ch, json.dumps(c, ensure_ascii=False))

    def dat_phieu(self, ban, exe=None, size=None):
        """Đặt Tram.exe và phiếu bản `ban` ở chỗ phát hành giả, đúng mã băm (exe cho trước thì dùng nội dung đó)."""
        p = os.path.join(self.d, 'Tram.exe')
        with open(p, 'wb') as f:
            f.write(exe if exe is not None else ('exe Bàn Việc bản %d' % ban).encode('utf-8'))
        viet(os.path.join(self.d, 'phien-ban.json'), json.dumps({'sha256': bam_tep(p), 'size': os.path.getsize(p) if size is None else size,
                                                                 'luc': time.time(), 'phien_ban': ban}))
        if self.so_theo_phieu:
            self.dat_tep_cai()

    def dat_tep_cai(self, sha=None, co=None, v=1, sha_tep=None):
        """Tệp cài giả và sổ của nó (contracts/hang-so.md mục 7) ở app tạm; sha mặc định khớp phiếu đang đặt, co mặc định đúng cỡ tệp,
        sha_tep (khoá sha256 của sổ) mặc định đúng mã băm tệp cài giả: bài cố ý ghi sai thì truyền vào."""
        viet(self.ph.TEP_CAI, 'tệp cài giả')
        with open(os.path.join(self.d, 'phien-ban.json'), encoding='utf-8') as f:
            phieu = json.load(f)
        viet(self.ph.SO_TEP_CAI, json.dumps({'v': v, 'ban_viec_sha256': sha or phieu['sha256'], 'phien_ban': phieu['phien_ban'],
                                             'sha256': sha_tep or bam_tep(self.ph.TEP_CAI),
                                             'co': os.path.getsize(self.ph.TEP_CAI) if co is None else co, 'luc': time.time()}))

    def bam_cho_phat(self):
        return tuple(bam_tep(os.path.join(self.d, t)) for t in ('Tram.exe', 'phien-ban.json'))

    def luot(self):
        return self.ph.tu_phat_hanh(dict(self.u))

    def tt(self):
        return srv.snapshot(0)['tu_phat_hanh']

    def su(self):
        return [e['text'] for e in srv.events if e['id'] > self.ev0 and e['kind'] == 'update']

    def de_y(self):
        return {w['ma']: w for w in srv.snapshot(0)['watch'] if w['ma'].startswith('tu-phat-hanh')}


class TuPhatHanhVong(_Vong, unittest.TestCase):
    """Một lượt tự phát hành (mc.phat_hanh.tu_phat_hanh) khi dấu kiểm đã đúng BOOT_HEAD."""

    def test_ban_ma_lon_hon_thi_goi_dung_lenh_va_da_phat_hanh(self):
        self.luot()
        self.assertEqual(len(self.goi), 1)
        cmd, k = self.goi[0]
        self.assertEqual(cmd[1:], [os.path.join(mc.cap_nhat.REPO, 'cong-cu', 'phat-hanh.py'), '--kho', KHO, '--tu-dong'])
        self.assertTrue(os.path.isabs(cmd[0]))
        self.assertFalse(k.get('shell'))
        self.assertEqual(k.get('cwd'), mc.cap_nhat.REPO)
        self.assertEqual(k.get('stdin'), subprocess_devnull())
        self.assertFalse({'--dat-ngay', '--khong-thu'} & set(cmd))
        tt = self.tt()
        self.assertEqual((tt['luot']['kq'], tt['phat']['kq']), ('da-phat-hanh', 'da-phat-hanh'))
        self.assertEqual((tt['luot']['ma'], tt['luot']['dang'], tt['luot']['commit']), (64, 63, SHA[:7]))
        self.assertTrue(any('64' in t and 'phát hành' in t for t in self.su()), self.su())
        self.assertEqual(len(self.tin), 1)
        self.assertEqual(self.kiem, [])                                        # đã có dấu kiểm đúng commit: không kiểm lại
        self.assertEqual(self.de_y(), {})

    def test_bang_hay_nho_hon_thi_khong_can_khong_goi_gi(self):
        for ban in (63, 62):
            viet(self.tram_py, 'PHIEN_BAN = %d\n' % ban)
            self.luot()
            self.assertEqual(self.tt()['luot']['kq'], 'khong-can', ban)
        self.assertEqual(self.goi, [])
        self.assertEqual(self.su(), [])
        self.assertEqual(self.tin, [])

    def test_khoa_tat_thi_tat_bat_lai_cung_commit_thi_phat_hanh(self):
        for khoa in ('0', 0, False, 'false'):
            self.cau_hinh(khoa)
            self.luot()
            self.assertEqual(self.tt()['luot']['kq'], 'tat', repr(khoa))
            self.assertEqual(self.tt()['luot']['lan'], 0)
        self.assertEqual(self.goi, [])
        self.assertEqual(self.tin, [])
        self.cau_hinh(None)                                                    # F4: tắt rồi bật lại trên cùng commit thì lượt sau phát hành
        self.luot()
        self.assertEqual(self.tt()['luot']['kq'], 'da-phat-hanh')
        self.assertEqual(len(self.goi), 1)

    def test_tu_cap_nhat_tat_thi_tat(self):
        mc.cap_nhat.AUTO_UPDATE = False
        self.luot()
        self.assertEqual(self.tt()['luot']['kq'], 'tat')
        self.assertEqual(self.goi, [])

    def test_truoc_tien_trinh_con_phieu_vang_phieu_hong_ma_hong(self):
        os.remove(os.path.join(self.d, 'phien-ban.json'))
        self.luot()
        self.assertEqual(self.tt()['luot']['kq'], 'chua-co-ban')
        self.assertIn('python cong-cu/phat-hanh.py', self.de_y()['tu-phat-hanh-chua-co-ban']['goi_y'])
        self.dat_phieu(63, size=5)                                             # cỡ sai
        self.luot()
        self.assertEqual(self.tt()['luot']['kq'], 'phieu-hong')
        self.dat_phieu(63)
        viet(self.tram_py, 'THAY_DOI = {}\n')
        self.luot()
        self.assertEqual(self.tt()['luot']['kq'], 'ma-hong')
        self.assertEqual(self.goi, [])
        self.assertEqual(self.kiem, [])

    def ma(self, ma_thoat, hanh=None):
        self.ma_thoat = ma_thoat
        self.hanh = hanh or (lambda: None)
        truoc = self.bam_cho_phat()
        self.luot()
        return truoc

    def test_ma_thoat_cua_tien_trinh_con(self):
        for i, (ma_thoat, kq) in enumerate(((12, 'thieu-may-chu'), (13, 'dung-hong'), (14, 'thu-chua-dat'), (17, 'dat-hong'), (1, 'loi-khac'))):
            viet(self.tram_py, 'PHIEN_BAN = %d\n' % (64 + i))                  # mỗi ca một bản: không chạm trần 3 lượt của một (commit, bản)
            truoc = self.ma(ma_thoat)
            self.assertEqual(self.tt()['luot']['kq'], kq, ma_thoat)
            self.assertEqual(self.tt()['phat'], {}, ma_thoat)                  # chưa đặt gì: không phải kết quả phát hành
            self.assertEqual(self.bam_cho_phat(), truoc, ma_thoat)              # bản đang phát hành còn nguyên
            self.assertIn('tu-phat-hanh-' + kq, self.de_y(), ma_thoat)
        self.assertIn('Bàn Việc đang chạy trên chính máy chủ', mien.tu_phat_hanh_can_de_y({'luot': dict(self.tt()['luot'], kq='thu-chua-dat')})[0]['goi_y'])
        s = json.loads(json.dumps(mc.nen.snap))
        s['tu_phat_hanh'] = {'luot': {'kq': 'dung-hong', 'ma': 64}, 'phat': {}}
        self.assertIn('tu-phat-hanh-dung-hong', [w['ma'] for w in mc.bao_cao.attention(s)])
        s['tu_phat_hanh'] = 'hỏng'
        self.assertIsInstance(mc.bao_cao.attention(s), list)                   # trạng thái sai dạng không làm hỏng Cần để ý

    def test_qua_gio_thi_dung_ca_cay_va_qua_gio(self):
        self.qua_gio, self.hanh = True, lambda: None
        self.luot()
        self.assertEqual(self.ph.HAN_PHAT_HANH, 900)
        self.assertEqual(self.goi and self.chay_lenh, [['taskkill', '/F', '/T', '/PID', '4321']])
        self.assertEqual(self.tt()['luot']['kq'], 'qua-gio')
        self.assertIn('900', self.tt()['luot']['buoc'])

    def test_bam_lech_thi_cao_chua_xac_minh_khong_bao_da_phat_hanh(self):
        def hanh():
            self.dat_phieu(64)
            p = os.path.join(self.d, 'Tram.exe')
            with open(p, 'r+b') as f:                                           # cùng cỡ, khác nội dung
                c = f.read(1)
                f.seek(0)
                f.write(bytes([c[0] ^ 1]))
        self.ma(0, hanh)
        tt = self.tt()
        self.assertEqual((tt['luot']['kq'], tt['phat']['kq']), ('bam-lech', 'bam-lech'))
        w = self.de_y()['tu-phat-hanh-bam-lech']
        self.assertEqual(w['muc'], mien.CAO)
        self.assertIn('chưa xác minh', w['text'])
        self.assertFalse(any('đã phát hành' in t.lower() or 'đã tự phát hành' in t.lower() for t in self.su()), self.su())

    def test_phieu_mat_sau_luot_thi_phat_do(self):
        self.ma(15, lambda: os.remove(os.path.join(self.d, 'phien-ban.json')))
        self.assertEqual(self.tt()['phat']['kq'], 'phat-do')
        self.assertEqual(self.de_y()['tu-phat-hanh-phat-do']['muc'], mien.CAO)

    def test_ma_16_dung_bam_thi_goi_hong(self):
        self.ma(16, lambda: self.dat_phieu(64))
        self.assertEqual(self.tt()['phat']['kq'], 'goi-hong')
        self.assertEqual(self.de_y()['tu-phat-hanh-goi-hong']['muc'], mien.THAP)

    def test_canh_bao_phat_hanh_con_qua_luot_sau_va_het_khi_khop_lai(self):
        self.ma(16, lambda: self.dat_phieu(64))                                # goi-hong
        self.assertIn('tu-phat-hanh-goi-hong', self.de_y())
        self.ph.nap()                                                          # còn cả sau khi máy chủ khởi động lại
        self.assertIn('tu-phat-hanh-goi-hong', self.de_y())
        self.luot()                                                            # khung _Vong: tệp cài khớp phiếu, nên goi-hong hết (B19 S3)
        self.assertEqual(self.tt()['luot']['kq'], 'khong-can')
        self.assertNotIn('tu-phat-hanh-goi-hong', self.de_y())
        viet(self.tram_py, 'PHIEN_BAN = 65\n')
        self.ma(15, lambda: os.remove(os.path.join(self.d, 'phien-ban.json')))  # phat-do, rồi lượt kế ra chua-co-ban
        self.luot()
        self.assertEqual(self.tt()['luot']['kq'], 'chua-co-ban')
        self.assertEqual(set(self.de_y()), {'tu-phat-hanh-phat-do', 'tu-phat-hanh-chua-co-ban'})
        n = len(self.goi)
        self.dat_phieu(65)                                                     # người điều hành sửa tay: phiếu và tệp khớp băm trở lại
        self.luot()
        self.assertEqual(self.tt()['phat']['kq'], 'da-khop')
        self.assertEqual(self.tt()['luot']['kq'], 'khong-can')
        self.assertEqual(self.de_y(), {})
        self.assertEqual(len(self.goi), n)
        self.luot()
        self.assertEqual(sum('khớp' in t for t in self.su()), 1)              # da-khop chỉ báo một lần

    def test_hai_luot_cung_ket_qua_hong_chi_bao_mot_lan(self):
        self.ma(13)
        self.ma(13)
        self.assertEqual(len(self.goi), 2)                                     # vẫn thử lại
        self.assertEqual(len(self.su()), 1)
        self.assertEqual(len(self.tin), 1)                                     # notify được gọi khi hỏng, một lần
        self.assertEqual(self.tt()['luot']['lan'], 2)

    def test_bo_luot_khi_sao_luu_hay_khoa_ban(self):
        mc.sao_luu.THU_KHO.ban = lambda: True
        self.addCleanup(lambda: mc.sao_luu.THU_KHO.__dict__.pop('ban', None))
        self.luot()
        mc.sao_luu.THU_KHO.__dict__.pop('ban', None)
        self.assertTrue(mc.cap_nhat.updating.acquire(blocking=False))
        try:
            self.luot()
        finally:
            mc.cap_nhat.updating.release()
        self.assertEqual(self.goi, [])
        self.assertEqual(self.tt(), {'luot': {}, 'phat': {}})                  # lượt bị bỏ không ghi gì
        self.assertFalse(os.path.exists(os.path.join(srv.LOG_DIR, 'tu-phat-hanh.json')))
        self.assertEqual(self.su(), [])

    def test_bo_luot_khi_git_khong_sach(self):
        for kw in ({'branch': 'thu-nghiem'}, {'dirty': True}, {'behind': 2}, {'ok': False}):
            u = dict(self.u, **kw)
            self.ph.tu_phat_hanh(u)
            self.assertEqual(self.goi, [], kw)
        self.assertEqual(self.tt(), {'luot': {}, 'phat': {}})

    def test_toi_da_3_luot_cho_mot_commit_va_ban(self):
        for _ in range(5):
            self.ma(13)
        self.assertEqual(len(self.goi), 3)
        self.assertEqual(self.tt()['luot']['lan'], 3)
        self.assertIn('3 lượt', self.de_y()['tu-phat-hanh-dung-hong']['goi_y'])

    def test_so_log_da_che_bi_mat(self):
        self.ra = b'Loi: token=abc123def456 sai\n'
        self.ma(13)
        with open(os.path.join(srv.LOG_DIR, 'tu-phat-hanh.log'), encoding='utf-8') as f:
            chu = f.read()
        self.assertNotIn('abc123def456', chu)
        self.assertIn('[đã che]', chu)
        self.assertTrue(os.path.exists(os.path.join(srv.LOG_DIR, 'tu-phat-hanh-hong.log')))

    def test_trang_thai_chi_co_truong_cua_data_model(self):
        import re
        self.ma(13)
        self.ma(0, lambda: self.dat_phieu(64))
        with open(os.path.join(srv.LOG_DIR, 'tu-phat-hanh.json'), encoding='utf-8') as f:
            tep = json.load(f)
        for tt in (self.tt(), tep):
            self.assertEqual(set(tt), {'luot', 'phat'})
            for k in ('luot', 'phat'):
                d = tt[k]
                self.assertEqual(set(d), TRUONG, k)
                self.assertTrue(re.fullmatch(r'[0-9a-f]{7,12}', d['commit']))
                self.assertLessEqual(len(d['buoc']), 80)
                self.assertTrue(isinstance(d['bai'], list) and len(d['bai']) <= 10 and all(re.fullmatch(r'[\w.]+', b) for b in d['bai']))
                chu = json.dumps(d, ensure_ascii=False)
                self.assertNotIn(KHO.replace('\\', '\\\\'), chu)                # không đường dẫn tuyệt đối
                self.assertIsNone(__import__('re').search(r'[0-9a-f]{64}', chu))             # không mã băm
        self.assertEqual(self.tt()['luot']['kq'], 'da-phat-hanh')

    def test_ten_cap_mo_dun_khong_trung_phan_khac(self):
        """srv.X đọc X ở phần đầu tiên có nó: phần mới không được che tên của phần khác (TT của ban, _so của dang_nhap)."""
        import ast

        def ten(p):
            with open(os.path.join(HERE, 'thienkhu', 'may_chu', p + '.py'), encoding='utf-8') as f:
                cay = ast.parse(f.read())
            s = set()
            for n in cay.body:
                if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
                    s.add(n.name)
                elif isinstance(n, (ast.Assign, ast.AnnAssign)):
                    s |= {x.id for x in ast.walk(n) if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store)}
            return s
        moi = ten('phat_hanh')
        for p in mc.PHAN:
            if p != 'phat_hanh':
                self.assertEqual(moi & ten(p), set(), p)


def subprocess_devnull():
    import subprocess
    return subprocess.DEVNULL


class TuPhatHanhMoi(_Vong, unittest.TestCase):
    """Ca mồi: máy chủ khởi động bằng một commit chưa có dấu kiểm (lượt cập nhật của bản cũ, tự về main, git pull tay).
    Chỉ khi có bản Bàn Việc mới hơn bản đang phát hành thì tự chạy lại đúng ba bước kiểm rồi mới phát hành."""

    def setUp(self):
        super().setUp()
        os.remove(os.path.join(srv.LOG_DIR, 'cap-nhat-dat.json'))
        self.khoa = []
        cu = self.kiem_ra

        def kiem(c, m):
            self.khoa.append(mc.cap_nhat.updating.locked())
            self.kiem.append((c, m))
            return self.kiem_ra
        self.kiem_ra = cu
        mc.cap_nhat.chay_buoc_kiem = kiem

    def test_khong_dau_thi_kiem_mot_lan_ghi_dau_roi_phat_hanh(self):
        self.luot()
        self.assertEqual(self.kiem, [(SHA[:7], SHA[:7])])
        self.assertEqual(self.khoa, [True])                                    # chạy dưới khoá updating
        self.assertEqual(mc.cap_nhat.doc_dau_kiem(), SHA)
        self.assertEqual(len(self.goi), 1)
        self.assertEqual(self.tt()['phat']['kq'], 'da-phat-hanh')
        self.luot()                                                            # lượt sau: đã có dấu, bản đã phát hành
        self.assertEqual(len(self.kiem), 1)
        self.assertEqual(self.tt()['luot']['kq'], 'khong-can')

    def test_kiem_hong_thi_kiem_hong_khong_phat_hanh_khong_quay_ve(self):
        self.kiem_ra = (False, 'bước kiểm thử, mã thoát 1', ['test_x.Lop.test_a'])
        self.luot()
        l = self.tt()['luot']
        self.assertEqual((l['kq'], l['buoc'], l['bai'], l['lan']), ('kiem-hong', 'bước kiểm thử, mã thoát 1', ['test_x.Lop.test_a'], 1))
        self.assertEqual(self.goi, [])
        self.assertFalse(any(c[0] in ('reset', 'merge', 'checkout') for c in self.git))   # không kéo lùi mã
        self.assertIsNone(mc.cap_nhat.doc_dau_kiem())
        self.assertIn('test_x.Lop.test_a', self.de_y()['tu-phat-hanh-kiem-hong']['text'])
        self.luot()
        self.assertEqual(self.tt()['luot']['lan'], 2)
        self.luot()
        self.luot()                                                            # lượt thứ 4: đủ 3 lượt, không kiểm nữa
        self.assertEqual(len(self.kiem), 3)
        self.assertEqual(len(self.su()), 1)

    def test_dau_cua_commit_khac_thi_kiem_lai(self):
        mc.cap_nhat.ghi_dau_kiem(SHA2)
        self.luot()
        self.assertEqual(len(self.kiem), 1)
        self.assertEqual(mc.cap_nhat.doc_dau_kiem(), SHA)
        self.assertEqual(self.tt()['luot']['kq'], 'da-phat-hanh')

    def test_head_khac_boot_head_thi_bo_luot_va_bao_mot_lan(self):
        git_gia(self, head=SHA2, behind='0')                                   # mã trên đĩa đã đổi (git pull tay) mà máy chủ chưa khởi động lại
        self.luot()
        self.luot()
        self.assertEqual((self.kiem, self.goi), ([], []))
        self.assertEqual(self.tt(), {'luot': {}, 'phat': {}})
        self.assertEqual(len([t for t in self.su() if 'khởi động lại' in t]), 1)

    def test_boot_head_none_thi_khong_bao_gio_phat_hanh(self):
        self.ph.BOOT_HEAD = None
        mc.cap_nhat.ghi_dau_kiem(SHA)
        self.luot()
        self.assertEqual((self.kiem, self.goi), ([], []))

    def test_host_sau_khi_gop_ban_bang_nhau_khong_kiem_khong_bao(self):
        viet(self.tram_py, 'PHIEN_BAN = 63\n')                                 # bản 63 đã phát hành tay
        self.luot()
        self.assertEqual(self.kiem, [])
        self.assertEqual(self.tt()['luot']['kq'], 'khong-can')
        self.assertEqual(self.su(), [])
        self.assertIsNone(mc.cap_nhat.doc_dau_kiem())

    def test_ba_buoc_kiem_cua_ca_moi_tat_tu_cap_nhat(self):
        mc.cap_nhat.chay_buoc_kiem = self.kiem_that                            # hàm kiểm thật, ba lệnh giả
        goi = kiem_gia(self, ra=b'OK\n')
        self.luot()
        self.assertEqual(len(goi), 3)
        self.assertTrue(all(trong_luot_cap_nhat(k['env']) for _c, k in goi))   # FR-013: bộ kiểm thử trong đó không tự phát hành
        self.assertEqual(mc.cap_nhat.doc_dau_kiem(), SHA)
        self.assertEqual(self.tt()['phat']['kq'], 'da-phat-hanh')


class TuPhatHanhNguonQuyTac(unittest.TestCase):
    """Review cuối vòng 1, C2: mã trên đĩa lệch trong lúc tiến trình phát hành chạy thì không bao giờ là da-phat-hanh (quy tắc thuần)."""

    def test_nguon_lech_thi_khong_bao_da_phat_hanh(self):
        k = mien.ket_qua_phat_hanh
        self.assertEqual(k(0, False, 64, 64, True, False), 'nguon-lech')
        self.assertEqual(k(16, False, 64, 64, True, False), 'nguon-lech')
        self.assertEqual(k(0, False, 64, 64, True, True), 'da-phat-hanh')
        self.assertEqual(k(0, False, 64, 64, True), 'da-phat-hanh')                    # mặc định: nguồn khớp
        self.assertEqual(k(13, False, 64, 63, None, False), 'dung-hong')              # chưa đặt gì: kết quả hỏng như cũ
        self.assertEqual(k(0, False, 64, 64, False, False), 'bam-lech')
        self.assertEqual(k(15, False, 64, None, None, False), 'phat-do')
        self.assertIn('nguon-lech', mien.TPH_PHAT)

    def test_muc_nguon_lech_muc_nang_chua_xac_minh_nguon(self):
        d = {'commit': 'a1b2c3d', 'ma': 64, 'dang': 63, 'kq': 'nguon-lech', 'lan': 0, 'luc': 1.0, 'buoc': '', 'bai': []}
        W = mien.tu_phat_hanh_can_de_y({'luot': d, 'phat': d})
        self.assertEqual([w['muc'] for w in W], [mien.CAO])                            # chỉ dựng từ phat: một mục
        self.assertIn('chưa xác minh nguồn', W[0]['text'])
        self.assertIn('64', W[0]['text'])
        self.assertNotIn('đã phát hành', W[0]['text'].lower())
        self.assertIn('phien-ban.json', W[0]['goi_y'])
        self.assertEqual(mien.tu_phat_hanh_can_de_y({'luot': d, 'phat': {}}), [])


class TuPhatHanhNguonVong(_Vong, unittest.TestCase):
    """Review cuối vòng 1: C2 (xét lại HEAD và cây sạch trước khi ghi dấu, trước và sau tiến trình con), N1 (cau-hinh.json viết sai
    thì tắt), N2 (lệch mã băm còn qua lượt sau), N3 (commit không nằm trên origin/main không được phát hành)."""

    def khong_dau(self, doi):
        os.remove(os.path.join(srv.LOG_DIR, 'cap-nhat-dat.json'))

        def kiem(c, m):
            self.kiem.append((c, m))
            doi()                                                               # mã trên đĩa đổi trong lúc đang kiểm
            return (True, '', [])
        mc.cap_nhat.chay_buoc_kiem = kiem

    def bo_luot_khong_ghi_gi(self):
        self.assertEqual(self.goi, [])                                          # không gọi tiến trình con
        self.assertIsNone(mc.cap_nhat.doc_dau_kiem())                           # không ghi dấu
        self.assertEqual(self.tt(), {'luot': {}, 'phat': {}})
        self.assertFalse(os.path.exists(os.path.join(srv.LOG_DIR, 'tu-phat-hanh.json')))

    def test_head_doi_trong_luc_kiem_thi_bo_luot_khong_ghi_dau(self):
        self.khong_dau(lambda: self.git_tt.update(head=SHA2))
        self.luot()
        self.luot()                                                             # lượt sau: HEAD đã khác lúc khởi động, bỏ ngay từ đầu
        self.assertEqual(len(self.kiem), 1)
        self.bo_luot_khong_ghi_gi()
        self.assertEqual(len([t for t in self.su() if 'bỏ lượt này' in t]), 1)  # mỗi lý do báo một lần
        self.assertEqual(len([t for t in self.su() if 'chờ khởi động lại' in t]), 1)

    def test_cay_ban_sau_khi_kiem_thi_bo_luot_khong_ghi_dau(self):
        self.khong_dau(lambda: self.git_tt.update(dirty=' M van-phong/server.py'))
        self.luot()
        self.assertEqual(len(self.kiem), 1)
        self.bo_luot_khong_ghi_gi()
        self.assertEqual(len(self.su()), 1)

    def test_da_co_dau_head_doi_ngay_truoc_tien_trinh_con_thi_bo_luot(self):
        self.git_tt.update(doi_sau=1, head_sau=SHA2)                           # lần đọc HEAD đầu lượt còn đúng, lần sau đã khác
        self.luot()
        self.assertEqual(self.goi, [])
        self.assertEqual(self.kiem, [])
        self.assertEqual(self.tt(), {'luot': {}, 'phat': {}})
        self.assertEqual(mc.cap_nhat.doc_dau_kiem(), SHA)                       # dấu cũ của BOOT_HEAD giữ nguyên

    def test_da_co_dau_cay_ban_ngay_truoc_tien_trinh_con_thi_bo_luot(self):
        mc.sao_luu.THU_KHO.ban = lambda: self.git_tt.update(dirty=' M tram/tram.py') or False   # sửa tay rơi đúng sau bước xét đầu lượt
        self.addCleanup(lambda: mc.sao_luu.THU_KHO.__dict__.pop('ban', None))
        self.luot()
        self.assertEqual(self.goi, [])
        self.assertEqual(self.tt(), {'luot': {}, 'phat': {}})
        self.assertEqual(len(self.su()), 1)

    def test_head_doi_hay_cay_ban_trong_luc_tien_trinh_con_chay_thi_chua_xac_minh_nguon(self):
        for i, doi in enumerate(({'head': SHA2}, {'dirty': ' M tram/tram.py'})):
            git_gia(self, head=SHA, behind='0')
            viet(self.tram_py, 'PHIEN_BAN = %d\n' % (64 + i))
            self.dat_phieu(63 + i)
            self.hanh = lambda doi=doi, ban=64 + i: (self.dat_phieu(ban), self.git_tt.update(doi))
            self.luot()
            tt = self.tt()
            self.assertEqual((tt['luot']['kq'], tt['phat']['kq']), ('nguon-lech', 'nguon-lech'), doi)
            w = self.de_y()['tu-phat-hanh-nguon-lech']
            self.assertEqual(w['muc'], mien.CAO)
            self.assertIn('chưa xác minh nguồn', w['text'])
        self.assertEqual(len(self.goi), 2)
        self.assertFalse(any('đã tự phát hành' in t.lower() for t in self.su()), self.su())
        self.assertEqual(len(self.tin), 2)                                      # mỗi lần lệch một tin báo
        self.luot()                                                             # lượt sau: bản trong mã bằng bản đã đặt, mục vẫn còn
        self.assertEqual(self.tt()['luot']['kq'], 'khong-can')
        self.assertIn('tu-phat-hanh-nguon-lech', self.de_y())

    def test_cau_hinh_viet_sai_thi_tat_va_noi_ly_do(self):
        viet(srv.CONF_KHO, '{"tu_phat_hanh_ban_viec": "0",}')                  # thừa một dấu phẩy: chủ tưởng đã tắt
        self.luot()
        l = self.tt()['luot']
        self.assertEqual(l['kq'], 'tat')
        self.assertEqual(self.goi, [])
        self.assertTrue(any('đang tắt' in t and 'viết sai' in t for t in self.su()), self.su())
        self.assertIn('viết sai', l['buoc'])
        self.assertNotIn(KHO, l['buoc'])                                        # không đường dẫn tuyệt đối lên /api/state
        viet(srv.CONF_KHO, '[1, 2]')                                            # JSON đọc được mà không phải đối tượng: cũng tắt
        self.luot()
        self.assertEqual(self.tt()['luot']['kq'], 'tat')
        viet(srv.CONF_KHO, '{}')                                                # sửa lại cho đúng thì bật như cũ
        self.luot()
        self.assertEqual(self.tt()['luot']['kq'], 'da-phat-hanh')

    def test_bam_lech_con_qua_cac_luot_sau(self):
        def hanh():
            self.dat_phieu(64)
            with open(os.path.join(self.d, 'Tram.exe'), 'r+b') as f:             # cùng cỡ, lệch băm
                c = f.read(1)
                f.seek(0)
                f.write(bytes([c[0] ^ 1]))
        self.hanh = hanh
        self.luot()
        self.assertEqual(self.tt()['phat']['kq'], 'bam-lech')
        for _ in range(2):
            self.luot()
            tt = self.tt()
            self.assertEqual((tt['luot']['kq'], tt['phat']['kq']), ('khong-can', 'bam-lech'))
            self.assertEqual(self.de_y()['tu-phat-hanh-bam-lech']['muc'], mien.CAO)
        self.assertEqual(len(self.goi), 1)

    def test_commit_khong_nam_tren_origin_main_thi_khong_phat_hanh(self):
        git_gia(self, head=SHA, behind='0', origin=SHA2)                       # commit tạo tại chỗ trên main của máy host
        self.luot()
        os.remove(os.path.join(srv.LOG_DIR, 'cap-nhat-dat.json'))              # cả ca mồi cũng không kiểm, không phát hành
        self.luot()
        self.assertEqual((self.goi, self.kiem), ([], []))
        self.assertEqual(self.tt(), {'luot': {}, 'phat': {}})
        self.assertEqual(len([t for t in self.su() if 'origin/main' in t]), 1)


def luot_mau(kq, **kw):
    d = {'commit': 'a1b2c3d', 'ma': 64, 'dang': 64, 'kq': kq, 'lan': 1, 'luc': 1795500000.0, 'buoc': '', 'bai': []}
    d.update(kw)
    return d


class TepCaiLamLai(_Vong, unittest.TestCase):
    """B19 nhóm D (specs/020-b12-mot-tep-cai, data-model.md mục 6, contracts/hang-so.md mục 7-10): bản trong mã bằng bản đang phát hành
    mà tệp cài cho máy mới vắng hay lệch sổ thì máy chủ tự gọi phat-hanh.py --tu-dong --chi-tep-cai; lời goi-hong nói đúng trạng thái thật.
    Tệp cài, sổ, zip cũ là thư mục tạm của _Vong; tiến trình con là bản giả (không bao giờ chạy phat-hanh.py thật)."""

    def setUp(self):
        super().setUp()
        viet(self.tram_py, 'PHIEN_BAN = 64\n')
        self.dat_phieu(64)                                                     # bản 64 đang phát hành, đúng mã băm
        self.so_theo_phieu = False
        os.remove(self.ph.SO_TEP_CAI)                                          # mặc định của lớp này: sổ vắng
        self.hanh = lambda: self.dat_tep_cai()                                 # tiến trình con giả làm lại tệp cài, ghi sổ khớp

    def lenh(self, i=-1):
        return self.goi[i][0]

    def test_so_vang_hay_lech_thi_goi_mot_lan_voi_chi_tep_cai(self):
        ca = (('sổ vắng', lambda: None),
              ('sổ lệch mã', lambda: self.dat_tep_cai(sha='d' * 64)),
              ('cỡ lệch sổ', lambda: self.dat_tep_cai(co=1)),
              ('sổ hỏng', lambda: viet(self.ph.SO_TEP_CAI, '{hỏng')),
              ('tệp cài vắng', lambda: (self.dat_tep_cai(), os.remove(self.ph.TEP_CAI))))
        truoc = self.bam_cho_phat()
        for i, (ten, dat) in enumerate(ca):
            if os.path.exists(self.ph.SO_TEP_CAI):
                os.remove(self.ph.SO_TEP_CAI)
            dat()
            n = len(self.goi)
            self.luot()
            self.assertEqual(len(self.goi), n + 1, ten)                       # đúng một lần mỗi lượt
            cmd = self.lenh()
            self.assertEqual(cmd[1:], [os.path.join(mc.cap_nhat.REPO, 'cong-cu', 'phat-hanh.py'), '--kho', KHO, '--tu-dong', '--chi-tep-cai'], ten)
            self.assertFalse({'--dat-ngay', '--khong-thu'} & set(cmd), ten)
            self.assertEqual(self.bam_cho_phat(), truoc, ten)                  # phiếu và Tram.exe nguyên byte
            self.luot()                                                        # sổ đã khớp: khong-can, không gọi, đếm lượt về 0 (N1)
            self.assertEqual((len(self.goi), self.tt()['luot']['kq']), (n + 1, 'khong-can'), ten)

    def test_ma_0_thi_goi_hong_thanh_da_phat_hanh_va_het_can_de_y(self):
        viet(self.tram_py, 'PHIEN_BAN = 65\n')
        self.ma_thoat, self.hanh = 16, (lambda: self.dat_phieu(65))            # lượt thường: Tram.exe 65 đặt đúng, tệp cài hỏng (mã 16)
        self.luot()
        self.assertEqual(self.tt()['phat']['kq'], 'goi-hong')
        self.assertIn('tu-phat-hanh-goi-hong', self.de_y())
        self.ma_thoat, self.hanh = 0, (lambda: self.dat_tep_cai())             # lượt sau: chỉ làm lại tệp cài, đạt
        self.luot()
        self.assertEqual(len(self.goi), 2)
        self.assertIn('--chi-tep-cai', self.lenh())
        tt = self.tt()
        self.assertEqual(tt['luot']['kq'], 'tep-cai-dat')
        self.assertEqual((tt['phat']['kq'], tt['phat']['ma'], tt['phat']['commit']), ('da-phat-hanh', 65, SHA[:7]))
        self.assertEqual(self.de_y(), {})                                      # hết Cần để ý
        self.luot()                                                            # sổ đã khớp: lượt sau không gọi gì
        self.assertEqual(len(self.goi), 2)
        self.assertEqual(self.tt()['luot']['kq'], 'khong-can')

    def test_tep_cai_khop_thi_khong_goi_gi(self):
        """Giữ hành vi cũ: bản bằng nhau, tệp cài khớp sổ và phiếu thì khong-can, không tiến trình con, không báo."""
        self.dat_tep_cai()
        self.luot()
        self.assertEqual(self.goi, [])
        self.assertEqual(self.tt()['luot']['kq'], 'khong-can')
        self.assertEqual((self.su(), self.tin, self.de_y()), ([], [], {}))

    def test_loi_goi_hong_theo_trang_thai_khong_noi_con_nguyen(self):
        def w(buoc):
            W = mien.tu_phat_hanh_can_de_y({'luot': {}, 'phat': luot_mau('goi-hong', buoc=buoc)})
            self.assertEqual([x['muc'] for x in W], [mien.THAP], buoc)
            return W[0]['text'] + ' ' + W[0]['goi_y']
        x = w('tep-cai:khong; mã thoát 16')
        self.assertNotIn('còn nguyên', x)
        self.assertNotIn('Gói cũ còn dùng được', x)
        self.assertIn('chưa có tệp cài nào và không còn gói cũ: chưa cài được máy mới', x)
        x = w('tep-cai:chi-zip; quá 900 giây')
        self.assertNotIn('còn nguyên', x)
        self.assertIn('máy mới tạm cài bằng gói zip cũ', x)
        self.assertIn('còn nguyên và còn dùng được', w('tep-cai:co; mã thoát 16'))
        x = w('tep-cai:chua-xac-minh; mã thoát 16')                           # bản 6: có tệp mà chưa xác minh được bằng mã băm sổ
        for chu in ('chưa xác minh', 'đừng gửi', '(mã thoát 16)'):
            self.assertIn(chu, x)
        for chu in ('còn nguyên', 'còn dùng được'):
            self.assertNotIn(chu, x)
        for buoc in ('', 'tep-cai:la', 'x' * 80, 'bước phát hành, mã thoát 16'):
            x = w(buoc)
            self.assertNotIn('còn nguyên', x, buoc)
            self.assertIn('tệp cài cho máy mới chưa làm lại được', x, buoc)
        for buoc in ('tep-cai:khong', 'tep-cai:chi-zip', 'tep-cai:co', 'tep-cai:chua-xac-minh', ''):
            self.assertIn('tối đa 3 lượt cho mỗi commit; có commit mới thì máy chủ thử lại', w(buoc), buoc)   # I3

    def test_bam_lech_hay_phat_can_nguoi_xem_thi_khong_vao_nhanh(self):
        p = os.path.join(self.d, 'Tram.exe')
        with open(p, 'r+b') as f:                                              # U4: cùng cỡ (ban_phat_hanh đọc được), lệch băm
            c = f.read(1)
            f.seek(0)
            f.write(bytes([c[0] ^ 1]))
        self.luot()
        self.assertEqual(self.goi, [])
        self.assertEqual(self.tt()['luot']['kq'], 'khong-can')
        self.dat_phieu(64)                                                     # khớp lại; sổ vẫn vắng
        for kq in ('nguon-lech', 'tep-cai-cham-ban'):
            self.ph.TPH['phat'] = luot_mau(kq, commit=SHA[:7])
            self.luot()
            self.assertEqual(self.goi, [], kq)
        self.ph.TPH['phat'] = {}
        self.luot()
        self.assertEqual(len(self.goi), 1)

    def test_ma_10_ba_luot_thi_thoi(self):
        self.ma_thoat, self.hanh = 10, (lambda: None)                         # U4: mã 10 của --chi-tep-cai là tep-cai-hong, tính lượt
        for _ in range(5):
            self.luot()
        self.assertEqual(len(self.goi), 3)
        l = self.tt()['luot']
        self.assertEqual((l['kq'], l['lan'], l['buoc']), ('tep-cai-hong', 3, 'tep-cai:chua-xac-minh; mã thoát 10'))   # bản 6: sổ vắng
        self.assertEqual(self.tt()['phat'], {})
        w = self.de_y()['tu-phat-hanh-tep-cai-hong']
        self.assertEqual(w['muc'], mien.THAP)
        self.assertIn('tệp cài cho máy mới chưa làm lại được (mã thoát 10)', w['text'])
        self.assertIn('3 lượt', w['goi_y'])
        self.assertEqual(len(self.tin), 1)                                     # cùng kết quả chỉ báo một lần

    def test_qua_gio_thi_tep_cai_hong(self):
        self.qua_gio, self.hanh = True, (lambda: None)
        self.luot()
        self.assertEqual(self.chay_lenh, [['taskkill', '/F', '/T', '/PID', '4321']])
        l = self.tt()['luot']
        self.assertEqual(l['kq'], 'tep-cai-hong')
        self.assertIn('900', l['buoc'])
        self.assertTrue(l['buoc'].startswith('tep-cai:'))

    def test_nguon_lech_thi_khong_dat(self):
        self.hanh = lambda: (self.dat_tep_cai(), self.git_tt.update(head=SHA2))   # U5: mã đổi trong lúc làm
        self.luot()
        l = self.tt()['luot']
        self.assertEqual(l['kq'], 'tep-cai-hong')
        self.assertIn('đổi trong lúc làm', l['buoc'])

    def test_tien_trinh_con_doi_phieu_thi_cham_ban(self):
        self.hanh = lambda: (self.dat_tep_cai(), self.dat_phieu(64, exe=b'Tram.exe khac'))   # U2: lượt chỉ được đọc phiếu và Tram.exe
        self.luot()
        tt = self.tt()
        self.assertEqual((tt['luot']['kq'], tt['phat']['kq']), ('tep-cai-cham-ban', 'tep-cai-cham-ban'))
        w = self.de_y()['tu-phat-hanh-tep-cai-cham-ban']
        self.assertEqual(w['muc'], mien.CAO)
        self.assertNotRegex(w['text'] + w['goi_y'], r'[0-9a-f]{64}')
        self.assertEqual(len(self.tin), 1)
        os.remove(self.ph.SO_TEP_CAI)
        self.luot()                                                            # mục CAO cần người xem: không tự làm lại nữa
        self.assertEqual(len(self.goi), 1)
        self.assertIn('tu-phat-hanh-tep-cai-cham-ban', self.de_y())

    def test_buoc_cua_goi_hong_theo_tep_co_that(self):
        self.ma_thoat = 16
        ca = (('khong', lambda: os.remove(self.ph.TEP_CAI)),
              ('chi-zip', lambda: viet(self.ph.ZIP_CU, 'zip cũ')),
              ('co', lambda: self.dat_tep_cai()),                             # bản 6: co là tệp nguyên (đúng mã băm sổ của nó)
              ('chua-xac-minh', lambda: viet(self.ph.TEP_CAI, 'tệp cài cũ khác sổ')))
        for i, (tt, dat) in enumerate(ca):
            viet(self.tram_py, 'PHIEN_BAN = %d\n' % (65 + i))
            self.hanh = lambda b=65 + i: self.dat_phieu(b)
            dat()
            self.luot()
            p = self.tt()['phat']
            self.assertEqual((p['kq'], p['buoc']), ('goi-hong', 'tep-cai:%s; mã thoát 16' % tt), tt)
            w = self.de_y()['tu-phat-hanh-goi-hong']
            self.assertEqual('còn nguyên' in w['goi_y'], tt == 'co', tt)
            self.assertNotIn('tu-phat-hanh-tep-cai-hong', self.de_y())
        x = mien.tu_phat_hanh_can_de_y({'phat': luot_mau('goi-hong', buoc='tep-cai:khong; mã thoát 16')})[0]
        self.assertIn('chưa cài được máy mới', x['goi_y'])

    def test_kiem_hong_o_ca_moi_cua_nhanh_noi_tep_cai(self):
        os.remove(os.path.join(srv.LOG_DIR, 'cap-nhat-dat.json'))             # chưa có dấu kiểm của commit đang chạy
        self.kiem_ra = (False, 'bước kiểm thử, mã thoát 1', ['test_x.Lop.test_a'])
        self.luot()
        self.assertEqual((self.goi, len(self.kiem)), ([], 1))
        w = self.de_y()['tu-phat-hanh-kiem-hong']
        self.assertIn('chưa làm lại được tệp cài cho máy mới', w['text'])
        self.assertNotIn('chưa tự phát hành được', w['text'])
        self.kiem_ra = (True, '', [])
        self.luot()                                                            # kiểm đạt: ghi dấu rồi mới chạy --chi-tep-cai
        self.assertEqual(len(self.kiem), 2)
        self.assertEqual(mc.cap_nhat.doc_dau_kiem(), SHA)
        self.assertIn('--chi-tep-cai', self.lenh())
        self.assertEqual(self.tt()['luot']['kq'], 'tep-cai-dat')

    def test_so_qua_4kb_thi_lech(self):
        self.dat_tep_cai()
        with open(self.ph.SO_TEP_CAI, encoding='utf-8') as f:
            so = json.load(f)
        so['them'] = 'x' * 5000                                                 # đúng dạng nhưng quá 4 KB: không đọc, coi là lệch
        viet(self.ph.SO_TEP_CAI, json.dumps(so))
        self.luot()
        self.assertEqual(len(self.goi), 1)

    def test_repo_app_that_khong_doi(self):
        """R22: bài và nhánh làm lại chỉ đụng thư mục tạm, không bao giờ REPO\\app thật."""
        app = os.path.join(mc.cap_nhat.REPO, 'app')
        for h in (self.ph.TEP_CAI, self.ph.SO_TEP_CAI, self.ph.ZIP_CU):
            self.assertFalse(os.path.abspath(h).startswith(os.path.abspath(app)), h)

        def chup():
            if not os.path.isdir(app):
                return None
            return sorted((n, os.path.getsize(os.path.join(app, n)), os.path.getmtime(os.path.join(app, n))) for n in os.listdir(app))
        truoc = chup()
        self.luot()
        self.assertIn('--chi-tep-cai', self.lenh())
        self.assertEqual(chup(), truoc)

    # ----- review vòng 1 (review-d-v1.md): P1, N1, N2, N3 -----
    HUA = 'Máy chủ tự làm lại tệp cài ở các lượt'

    def test_goi_hong_het_3_luot_lam_lai_thi_noi_thoi_thu(self):
        """P1, FR-018: phat là goi-hong, ba lượt làm lại đều hỏng thì mục goi-hong nói rõ đã thôi thử, lý do của lượt mới nhất."""
        viet(self.tram_py, 'PHIEN_BAN = 65\n')
        self.ma_thoat, self.hanh = 16, (lambda: self.dat_phieu(65))
        self.luot()
        self.assertEqual(self.tt()['phat']['kq'], 'goi-hong')
        self.ma_thoat, self.hanh = 10, (lambda: None)
        for i in range(3):
            self.luot()
            self.assertEqual(len(self.goi), 2 + i)
            self.assertEqual(set(self.de_y()), {'tu-phat-hanh-goi-hong'})        # một mục, không trùng
            w = self.de_y()['tu-phat-hanh-goi-hong']
            self.assertIn('mã thoát 10', w['text'])                             # lý do của lượt làm lại mới nhất
            if i < 2:
                self.assertIn(self.HUA, w['goi_y'])
                self.assertNotIn('thôi thử', w['goi_y'])
        self.assertIn('Đã thử 3 lượt cho bản này: máy chủ thôi thử tới khi có commit mới.', w['goi_y'])
        self.assertNotIn(self.HUA, w['goi_y'])                                  # không còn hứa tự làm lại
        self.luot()                                                            # lần 4: không gọi tiến trình con
        self.assertEqual(len(self.goi), 4)
        self.assertIn('thôi thử', self.de_y()['tu-phat-hanh-goi-hong']['goi_y'])

    def test_ma_0_ma_tep_cai_van_lech_thi_hong_tinh_luot(self):
        """N1: tiến trình con trả 0 mà tệp cài vẫn lệch sổ thì là một lượt hỏng, tối đa 3 lượt, rồi thôi và báo."""
        self.hanh = lambda: None                                               # không làm lại gì mà vẫn trả 0
        for _ in range(5):
            self.luot()
        self.assertEqual(len(self.goi), 3)
        l = self.tt()['luot']
        self.assertEqual((l['kq'], l['lan']), ('tep-cai-hong', 3))
        self.assertIn('vẫn lệch', l['buoc'])
        w = self.de_y()['tu-phat-hanh-tep-cai-hong']
        self.assertIn('thôi thử', w['goi_y'])
        self.assertNotIn(self.HUA, w['goi_y'])

    def test_dat_roi_lech_lai_thi_toi_da_3_lan_va_bao(self):
        """N1: làm lại đạt mà sau lượt tệp cài lại mất (vd. bị cách ly) thì không dựng lại mãi: tối đa 3 lần cho một commit, rồi báo."""
        for _ in range(5):
            self.luot()
            if os.path.exists(self.ph.TEP_CAI):
                os.remove(self.ph.TEP_CAI)
        self.assertEqual(len(self.goi), 3)
        l = self.tt()['luot']
        self.assertEqual((l['kq'], l['lan']), ('tep-cai-hong', 3))
        self.assertIn('lại lệch sau 3 lần làm', l['buoc'])                     # S4 (M21)
        w = self.de_y()['tu-phat-hanh-tep-cai-hong']
        self.assertIn('thôi thử', w['goi_y'])
        self.assertTrue(any('tệp cài cho máy mới chưa làm lại được' in t for t in self.su()), self.su())
        self.commit_moi()                                                      # S4 (M10): commit mới mở lại lượt
        self.luot()
        self.assertEqual(len(self.goi), 4)
        self.assertEqual((self.tt()['luot']['kq'], self.tt()['luot']['lan'], self.tt()['luot']['commit']), ('tep-cai-dat', 1, SHA2[:7]))

    def test_tep_cai_dat_chi_ghi_nhat_ky_khong_tin_bao(self):
        """N2 (M8): tep-cai-dat chỉ một dòng nhật ký, không tin báo (data-model.md mục 6)."""
        self.luot()
        self.assertEqual(self.tt()['luot']['kq'], 'tep-cai-dat')
        self.assertEqual(self.tin, [])
        self.assertEqual(len([t for t in self.su() if 'đã làm lại tệp cài cho máy mới' in t]), 1)
        self.assertEqual(len(self.su()), 1)

    def test_ban_ma_nho_hon_ban_dang_phat_hanh_thi_khong_vao_nhanh(self):
        """N2 (M11): nhánh chỉ khi bản trong mã BẰNG bản đang phát hành; mã nhỏ hơn (lùi bản) thì khong-can, không gọi gì."""
        viet(self.tram_py, 'PHIEN_BAN = 63\n')
        self.luot()
        self.assertEqual(self.goi, [])
        self.assertEqual(self.tt()['luot']['kq'], 'khong-can')

    def test_so_long_qua_sau_khong_lam_vo_vong(self):
        """N3: sổ ≤ 4 KB mà JSON lồng quá sâu (RecursionError, không phải ValueError) thì coi là lệch, lượt không văng lỗi."""
        viet(self.ph.SO_TEP_CAI, '[' * 4096)                         # đúng 4 KB: json ra RecursionError
        try:
            self.luot()
        except RecursionError:
            self.fail('sổ lồng sâu làm vỡ lượt tự phát hành')
        self.assertEqual(len(self.goi), 1)
        self.assertEqual(self.tt()['luot']['kq'], 'tep-cai-dat')

    # ----- review vòng 2 (review-d-v2.md): S1, S3, S4 -----
    def commit_moi(self):
        """Máy chủ khởi động lại bằng commit mới SHA2 (đã lên origin/main)."""
        self.ph.BOOT_HEAD = SHA2
        self.git_tt.update(head=SHA2, origin=SHA2)

    def goi_hong_65(self):
        """Lượt thường phát hành bản 65 đúng, tệp cài hỏng (mã 16): phat là goi-hong bản 65."""
        viet(self.tram_py, 'PHIEN_BAN = 65\n')
        self.ma_thoat, self.hanh = 16, (lambda: self.dat_phieu(65))
        self.luot()
        self.assertEqual(self.tt()['phat']['kq'], 'goi-hong')

    def khong_hua(self):
        for ma, w in self.de_y().items():
            self.assertNotIn(self.HUA, w['goi_y'], ma)

    def test_tep_cai_khop_bang_duong_khac_thi_het_goi_hong(self):
        """S3a: tệp cài đã khớp phiếu (người đặt lại) thì lượt kế không gọi gì và mục goi-hong hết, không còn hứa tự làm lại."""
        self.goi_hong_65()
        self.dat_tep_cai()
        self.luot()
        self.assertEqual(len(self.goi), 1)
        tt = self.tt()
        self.assertEqual((tt['luot']['kq'], tt['phat']['kq'], tt['phat']['ma']), ('khong-can', 'da-phat-hanh', 65))
        self.assertEqual(self.de_y(), {})

    def test_nguon_lech_roi_commit_moi_thi_khong_hua(self):
        """S3b: lượt làm lại ghi sổ khớp nhưng nguồn lệch (tep-cai-hong), rồi máy chủ chạy commit mới: tệp cài khớp nên không làm lại,
        và Cần để ý không được hứa tự làm lại."""
        self.goi_hong_65()
        self.ma_thoat, self.hanh = 0, (lambda: (self.dat_tep_cai(), self.git_tt.update(head=SHA2)))
        self.luot()
        self.assertEqual(self.tt()['luot']['kq'], 'tep-cai-hong')
        self.commit_moi()
        self.luot()
        self.assertEqual(len(self.goi), 2)                                     # không gọi thêm
        self.khong_hua()
        self.assertNotIn('tu-phat-hanh-goi-hong', self.de_y())

    def test_ca_moi_kiem_hong_het_luot_khi_goi_hong_thi_khong_hua(self):
        """S3c: ca mồi của nhánh kiểm hỏng đủ 3 lượt khi phat là goi-hong: mục goi-hong nói thôi thử, không hứa tự làm lại."""
        self.goi_hong_65()
        os.remove(os.path.join(srv.LOG_DIR, 'cap-nhat-dat.json'))
        self.kiem_ra = (False, 'bước kiểm thử, mã thoát 1', [])
        for _ in range(4):
            self.luot()
        self.assertEqual((len(self.goi), len(self.kiem)), (1, 3))
        self.assertEqual((self.tt()['luot']['kq'], self.tt()['luot']['lan']), ('kiem-hong', 3))
        self.khong_hua()
        self.assertIn('thôi thử', self.de_y()['tu-phat-hanh-goi-hong']['goi_y'])

    def test_commit_moi_mo_lai_3_luot(self):
        """S4 (M10): hết 3 lượt cho một commit; commit mới thì máy chủ thử lại từ lượt 1."""
        self.ma_thoat, self.hanh = 10, (lambda: None)
        for _ in range(4):
            self.luot()
        self.assertEqual(len(self.goi), 3)
        self.commit_moi()
        self.luot()
        self.assertEqual(len(self.goi), 4)
        l = self.tt()['luot']
        self.assertEqual((l['kq'], l['lan'], l['commit']), ('tep-cai-hong', 1, SHA2[:7]))
        self.assertNotIn('thôi thử', self.de_y()['tu-phat-hanh-tep-cai-hong']['goi_y'])

    def test_luot_thuong_het_luot_roi_phat_hanh_tay_thi_van_lam_lai_tep_cai(self):
        """S1: lượt thường của bản 65 hỏng đủ 3 lượt, rồi bản 65 được phát hành tay mà tệp cài còn thiếu: nhánh làm lại có đủ lượt riêng."""
        viet(self.tram_py, 'PHIEN_BAN = 65\n')
        self.ma_thoat, self.hanh = 13, (lambda: None)
        for _ in range(4):
            self.luot()
        self.assertEqual((len(self.goi), self.tt()['luot']['kq']), (3, 'dung-hong'))
        self.dat_phieu(65)                                                     # phát hành tay; sổ tệp cài vẫn của bản cũ (lệch)
        self.ma_thoat, self.hanh = 0, (lambda: self.dat_tep_cai())
        self.luot()
        self.assertEqual(len(self.goi), 4)
        self.assertIn('--chi-tep-cai', self.lenh())
        self.assertEqual((self.tt()['luot']['kq'], self.tt()['luot']['lan']), ('tep-cai-dat', 1))
        self.assertEqual(self.de_y(), {})

    def test_khoa_tat_khi_goi_hong_thi_khong_hua(self):
        """Ca 'tat': khoá tự phát hành tắt khi phat là goi-hong thì máy chủ không làm lại tệp cài: mục nói đang tắt, không hứa;
        bật lại thì lượt kế làm lại thật."""
        self.goi_hong_65()
        self.cau_hinh('0')
        self.luot()
        self.assertEqual((self.tt()['luot']['kq'], len(self.goi)), ('tat', 1))
        self.khong_hua()
        self.assertIn('đang tắt', self.de_y()['tu-phat-hanh-goi-hong']['goi_y'])
        self.cau_hinh(None)
        self.ma_thoat, self.hanh = 0, (lambda: self.dat_tep_cai())
        self.luot()
        self.assertEqual(len(self.goi), 2)
        self.assertIn('--chi-tep-cai', self.lenh())
        self.assertEqual(self.de_y(), {})

    def test_tram_exe_lech_phieu_khi_goi_hong_thi_khong_hua(self):
        """Tram.exe ở chỗ phát hành không trùng phiếu (cùng cỡ) khi phat là goi-hong: nhánh không chạy, mục không được hứa."""
        self.goi_hong_65()
        with open(os.path.join(self.d, 'Tram.exe'), 'r+b') as f:
            c = f.read(1)
            f.seek(0)
            f.write(bytes([c[0] ^ 1]))
        self.luot()
        self.assertEqual((self.tt()['luot']['kq'], len(self.goi)), ('khong-can', 1))
        self.khong_hua()
        self.assertIn('mã băm', self.de_y()['tu-phat-hanh-goi-hong']['goi_y'])

    # ----- bản 5 (đề bài 19c C1, Codex mục 1): tệp cài khớp theo mã băm sổ, không theo cỡ -----
    def mo_tep_cai(self, loi=False):
        """Bọc open của phat_hanh: ghi lại mỗi lần mở TEP_CAI (mỗi lần băm tệp cài mở nó một lần); loi: giả lỗi đọc (tệp bị khoá).
        Trả về danh sách lần mở để bài đếm."""
        import builtins
        lan = []

        def mo(p, *a, **k):
            if isinstance(p, str) and os.path.abspath(p) == os.path.abspath(self.ph.TEP_CAI):
                lan.append(p)
                if loi:
                    raise PermissionError(13, 'giả tệp bị khoá', p)
            return builtins.open(p, *a, **k)
        from thienkhu import so_phat_hanh
        for m in (self.ph, so_phat_hanh):                                      # _bam_tep băm qua so_phat_hanh.bam_tep (B26, analyze D1)
            m.open = mo
            self.addCleanup(lambda m=m: m.__dict__.pop('open', None))
        return lan

    def lam_hong_cung_co(self, cach):
        """Đổi nội dung tệp cài mà giữ nguyên cỡ: 'zero' toàn byte 0, 'mot-byte' đổi byte cuối."""
        with open(self.ph.TEP_CAI, 'rb') as f:
            b = f.read()
        b = bytes(len(b)) if cach == 'zero' else b[:-1] + bytes([b[-1] ^ 1])
        with open(self.ph.TEP_CAI, 'wb') as f:
            f.write(b)
        with open(self.ph.SO_TEP_CAI, encoding='utf-8') as f:
            self.assertEqual(os.path.getsize(self.ph.TEP_CAI), json.load(f)['co'])

    def phieu_dang(self):
        return self.ph._phieu()[1]

    def test_cung_co_khac_noi_dung_thi_lam_lai(self):
        """Điều a (máy chủ): tệp cài cùng cỡ với sổ mà khác nội dung là lệch: lượt gọi --chi-tep-cai đúng một lần, rồi đạt."""
        for cach in ('zero', 'mot-byte'):
            self.dat_tep_cai()
            self.lam_hong_cung_co(cach)
            n = len(self.goi)
            self.luot()
            self.assertEqual(len(self.goi), n + 1, cach)
            self.assertIn('--chi-tep-cai', self.lenh(), cach)
            self.assertEqual(self.tt()['luot']['kq'], 'tep-cai-dat', cach)    # tiến trình con giả đặt lại tệp đúng mã băm sổ
            self.luot()
            self.assertEqual((len(self.goi), self.tt()['luot']['kq']), (n + 1, 'khong-can'), cach)

    def test_goi_hong_khong_tu_het_khi_tep_cai_cung_co_khac_noi_dung(self):
        """Điều a: phat goi-hong cùng bản, tệp cài cùng cỡ mà hỏng nội dung: mục goi-hong không tự hết (phat_hanh.py:329-331 trên f8cb39c)."""
        self.goi_hong_65()
        self.dat_tep_cai()
        self.lam_hong_cung_co('zero')
        self.ma_thoat, self.hanh = 0, (lambda: None)                          # tiến trình con không sửa được gì
        self.luot()
        self.assertEqual(self.tt()['phat']['kq'], 'goi-hong')
        self.assertIn('tu-phat-hanh-goi-hong', self.de_y())
        self.assertEqual(len(self.goi), 2)                                    # nhánh làm lại đã chạy
        self.assertIn('--chi-tep-cai', self.lenh())

    def test_so_thieu_hay_sai_dang_sha256_thi_lech(self):
        """Điều b (máy chủ): sổ không có sha256 đúng 64 hex thường là lệch, kể cả khi tệp cài đúng cỡ."""
        ph = self.phieu_dang()
        for ten, sua in (('vắng', lambda so: so.pop('sha256')), ('chữ hoa', lambda so: so.update(sha256=so['sha256'].upper())),
                         ('63 ký tự', lambda so: so.update(sha256=so['sha256'][:63]))):
            self.dat_tep_cai()
            with open(self.ph.SO_TEP_CAI, encoding='utf-8') as f:
                so = json.load(f)
            sua(so)
            viet(self.ph.SO_TEP_CAI, json.dumps(so))
            self.assertTrue(self.ph._tep_cai_lech(ph), ten)
        self.luot()                                                           # ca cuối: lượt đi nhánh làm lại
        self.assertEqual(len(self.goi), 1)
        self.assertIn('--chi-tep-cai', self.lenh())

    def test_khong_bam_duoc_tep_cai_thi_lech(self):
        """Điều c (máy chủ): tệp cài đúng sổ nhưng không đọc được (giả lỗi đọc ở hàm băm của phat_hanh) là lệch, không coi là khớp."""
        self.dat_tep_cai()
        lan = self.mo_tep_cai(loi=True)
        self.assertTrue(self.ph._tep_cai_lech(self.phieu_dang()))
        self.assertEqual(len(lan), 1)
        self.luot()
        self.assertEqual(len(self.goi), 1)
        self.assertIn('--chi-tep-cai', self.lenh())
        self.assertEqual(self.tt()['luot']['kq'], 'tep-cai-hong')             # sau lượt vẫn không xác minh được: không đạt

    def test_ly_do_re_thi_khong_bam_tep_cai(self):
        """Điều e (máy chủ): lý do rẻ thì không mở tệp cài để băm; tệp cài khớp thì băm đúng một lần mỗi lần xét (điều d)."""
        ph = self.phieu_dang()
        lan = self.mo_tep_cai()
        for ten, dat in (('sổ vắng', lambda: None),
                         ('tệp cài vắng', lambda: (self.dat_tep_cai(), os.remove(self.ph.TEP_CAI))),
                         ('sổ hỏng', lambda: (self.dat_tep_cai(), viet(self.ph.SO_TEP_CAI, '{hỏng'))),
                         ('sổ khác phiếu', lambda: self.dat_tep_cai(sha='d' * 64)),
                         ('khác cỡ', lambda: self.dat_tep_cai(co=1)),
                         ('v sai', lambda: self.dat_tep_cai(v=2))):
            for p in (self.ph.SO_TEP_CAI, self.ph.TEP_CAI):
                if os.path.exists(p):
                    os.remove(p)
            dat()
            self.assertTrue(self.ph._tep_cai_lech(ph), ten)
            self.assertEqual(lan, [], ten)
        self.dat_tep_cai()
        self.assertFalse(self.ph._tep_cai_lech(ph))
        self.assertEqual(len(lan), 1)

    def test_lam_lai_dat_tep_cai_sai_ma_bam_so_thi_khong_dat(self):
        """Điều f: lượt làm lại mà tiến trình con đặt tệp cài không đúng mã băm sổ thì không ra tep-cai-dat (xét lại sau lượt cùng luật)."""
        self.hanh = lambda: self.dat_tep_cai(sha_tep='e' * 64)
        self.luot()
        self.assertEqual(len(self.goi), 1)
        l = self.tt()['luot']
        self.assertEqual(l['kq'], 'tep-cai-hong')
        self.assertIn('vẫn lệch', l['buoc'])

    # ----- bản 6 (review-gop-v2 PHẢI SỬA 1, converge-v2 F1): lời tệp cài theo mã băm, không theo "có tệp" -----
    def chua_xac_minh(self, w, ly):
        """Mục Cần để ý w nói tệp cài chưa xác minh, bảo đừng gửi, giữ lý do; không bao giờ nói "còn nguyên", "còn dùng được"."""
        x = w['text'] + ' ' + w['goi_y']
        for chu in ('chưa xác minh', 'đừng gửi', ly):
            self.assertIn(chu, x)
        for chu in ('còn nguyên', 'còn dùng được'):
            self.assertNotIn(chu, x)

    def test_goi_hong_lam_lai_khong_sua_duoc_tep_cung_co_thi_chua_xac_minh(self):
        """Tái hiện a (converge-v2 mục 4): goi-hong bản 65, tệp cài cùng cỡ toàn byte 0, lượt làm lại thoát 0 mà không sửa được gì."""
        self.goi_hong_65()
        self.dat_tep_cai()
        self.lam_hong_cung_co('zero')
        self.ma_thoat, self.hanh = 0, (lambda: None)
        self.luot()
        l = self.tt()['luot']
        self.assertEqual((l['kq'], l['buoc']), ('tep-cai-hong', 'tep-cai:chua-xac-minh; tệp cài vẫn lệch sổ sau khi làm'))
        self.chua_xac_minh(self.de_y()['tu-phat-hanh-goi-hong'], 'vẫn lệch sổ')

    def test_tep_cung_co_khac_noi_dung_ma_16_thi_chua_xac_minh(self):
        """Tái hiện b: bản 64 đang phát hành, tệp cài cùng cỡ toàn byte 0, lượt làm lại thoát 16."""
        self.dat_tep_cai()
        self.lam_hong_cung_co('zero')
        self.ma_thoat, self.hanh = 16, (lambda: None)
        self.luot()
        l = self.tt()['luot']
        self.assertEqual((l['kq'], l['buoc']), ('tep-cai-hong', 'tep-cai:chua-xac-minh; mã thoát 16'))
        self.chua_xac_minh(self.de_y()['tu-phat-hanh-tep-cai-hong'], 'mã thoát 16')

    def test_tep_khong_doc_duoc_ma_16_thi_chua_xac_minh(self):
        """Tái hiện c: tệp cài đúng sổ mà không đọc được (giả lỗi đọc), lượt làm lại thoát 16."""
        self.dat_tep_cai()
        self.mo_tep_cai(loi=True)
        self.ma_thoat, self.hanh = 16, (lambda: None)
        self.luot()
        l = self.tt()['luot']
        self.assertEqual((l['kq'], l['buoc']), ('tep-cai-hong', 'tep-cai:chua-xac-minh; mã thoát 16'))
        self.chua_xac_minh(self.de_y()['tu-phat-hanh-tep-cai-hong'], 'mã thoát 16')

    def test_tep_cai_nguyen_ban_cu_o_goi_hong_van_la_co(self):
        """Tệp cài nguyên của bản cũ (sổ ghi phiếu 64, đúng mã băm của chính sổ) khi lượt thường phát hành 65 mà dựng tệp cài hỏng:
        vẫn tep-cai:co, lời cũ (máy mới cài bằng nó rồi tự lên bản mới). Không đòi khớp phiếu (R30)."""
        self.dat_tep_cai()
        self.goi_hong_65()
        self.assertEqual(self.tt()['phat']['buoc'], 'tep-cai:co; mã thoát 16')
        self.assertIn('còn nguyên và còn dùng được', self.de_y()['tu-phat-hanh-goi-hong']['goi_y'])

    def test_buoc_toi_da_80_ky_tu_ly_do_khong_mat(self):
        """Mọi lý do của D ghép với trạng thái dài nhất chua-xac-minh vẫn trong 80 ký tự, không cắt mất lý do (U16)."""
        viet(self.ph.TEP_CAI, 'tệp cài không có sổ')
        for a, ly in (((16, False), 'mã thoát 16'), ((None, True), 'quá 900 giây'), ((0, False, False), 'mã trên máy chủ đổi trong lúc làm'),
                      ((None, False), 'không chạy được'), ((0, False), 'tệp cài vẫn lệch sổ sau khi làm'),
                      ((0, False, True, 'tệp cài lại lệch sau 3 lần làm'), 'tệp cài lại lệch sau 3 lần làm')):
            b = self.ph._buoc_tep_cai(*a)
            self.assertEqual(b, 'tep-cai:chua-xac-minh; ' + ly, a)
            self.assertLessEqual(len(b), 80, a)

    def test_luot_thuong_va_ly_do_re_khong_bam_them(self):
        """Chỉ băm thêm trên đường hỏng, và chỉ khi hết lý do rẻ: lượt khong-can với tệp cài khớp băm đúng một lần (_tep_cai_lech);
        dựng buoc khi sổ vắng thì không băm."""
        self.dat_tep_cai()
        lan = self.mo_tep_cai()
        self.luot()
        self.assertEqual((self.tt()['luot']['kq'], len(lan)), ('khong-can', 1))
        os.remove(self.ph.SO_TEP_CAI)
        self.ph._buoc_tep_cai(16, False)
        self.assertEqual(len(lan), 1)

    def test_cho_goi_thu_hai_tram_exe_lech_tep_cung_co_hong_thi_goi_hong_khong_het(self):
        """review-gop-v2 NÊN SỬA 1 (bịt đột biến 5): Tram.exe lệch phiếu nên chỗ gọi thứ nhất không vào nhánh; tệp cài cùng cỡ mà hỏng
        thì chỗ gọi thứ hai (mục goi-hong tự hết) cũng phải theo mã băm: goi-hong còn, không tiến trình con mới."""
        self.goi_hong_65()
        self.dat_tep_cai()
        self.lam_hong_cung_co('zero')
        p = os.path.join(self.d, 'Tram.exe')
        with open(p, 'r+b') as f:                                              # cùng cỡ, lệch băm: _bam_khop không phải True
            c = f.read(1)
            f.seek(0)
            f.write(bytes([c[0] ^ 1]))
        n = len(self.goi)
        self.luot()
        self.assertEqual(self.tt()['phat']['kq'], 'goi-hong')
        self.assertEqual(len(self.goi), n)


class TepCaiLamLaiQuyTac(unittest.TestCase):
    """Quy tắc thuần của nhóm D trong thienkhu/mien.py (data-model.md mục 6, contracts/hang-so.md mục 7, 9, 10)."""

    H, C = 'a' * 64, 'c' * 64
    SO = {'v': 1, 'ban_viec_sha256': 'a' * 64, 'phien_ban': 67, 'sha256': 'c' * 64, 'co': 10, 'luc': 1.0}

    class Bam:
        """bam_that giả: trả kq, đếm số lần được gọi (điều e)."""
        def __init__(self, kq):
            self.kq, self.n = kq, 0

        def __call__(self):
            self.n += 1
            return self.kq

    def test_tep_cai_lech(self):
        """Mọi ca cũ giữ nghĩa với chữ ký mới (bam_that đúng mã băm sổ, nên chỉ các lý do cũ còn làm lệch)."""
        h, so, khop = self.H, self.SO, (lambda: self.C)
        self.assertFalse(mien.tep_cai_lech(so, True, 10, h, khop))
        self.assertTrue(mien.tep_cai_lech(so, False, None, h, khop))                # không có exe
        for la in (None, [], 'x', {}):
            self.assertTrue(mien.tep_cai_lech(la, True, 10, h, khop), repr(la))
        for k, v in (('v', 2), ('v', True), ('v', '1'), ('ban_viec_sha256', 'A' * 64), ('ban_viec_sha256', 'a' * 63), ('ban_viec_sha256', 'b' * 64),
                     ('ban_viec_sha256', None), ('co', 11), ('co', '10'), ('co', None)):
            self.assertTrue(mien.tep_cai_lech(dict(so, **{k: v}), True, 10, h, khop), (k, v))
        self.assertTrue(mien.tep_cai_lech(dict(so, co=True), True, 1, h, khop))      # bool không phải số byte
        self.assertTrue(mien.tep_cai_lech(so, True, 10, None, khop))                 # phiếu không có mã băm

    def test_cung_co_khac_noi_dung_thi_lech(self):
        """Điều a: cùng cỡ với sổ mà mã băm thật khác sha256 của sổ là lệch."""
        b = self.Bam('d' * 64)
        self.assertTrue(mien.tep_cai_lech(self.SO, True, 10, self.H, b))
        self.assertEqual(b.n, 1)

    def test_sha256_cua_so_vang_hay_sai_dang_thi_lech(self):
        """Điều b: sổ không có sha256 đúng 64 hex thường là lệch, và không băm tệp."""
        so = dict(self.SO)
        del so['sha256']
        for ten, s in (('vắng', so), ('chữ hoa', dict(self.SO, sha256='C' * 64)), ('63 ký tự', dict(self.SO, sha256='c' * 63)),
                       ('không phải chuỗi', dict(self.SO, sha256=12)), ('None', dict(self.SO, sha256=None))):
            b = self.Bam(self.C)
            self.assertTrue(mien.tep_cai_lech(s, True, 10, self.H, b), ten)
            self.assertEqual(b.n, 0, ten)

    def test_khong_bam_duoc_thi_lech(self):
        """Điều c: bam_that trả None (không đọc hay không băm được) là lệch, không coi là khớp."""
        b = self.Bam(None)
        self.assertTrue(mien.tep_cai_lech(self.SO, True, 10, self.H, b))
        self.assertEqual(b.n, 1)

    def test_dung_ma_bam_va_so_khop_phieu_thi_khong_lech(self):
        """Điều d: đúng mã băm sổ, sổ khớp phiếu: không lệch, băm đúng một lần."""
        b = self.Bam(self.C)
        self.assertFalse(mien.tep_cai_lech(self.SO, True, 10, self.H, b))
        self.assertEqual(b.n, 1)

    def test_ly_do_re_thi_khong_bam(self):
        """Điều e: đã lệch vì lý do rẻ thì bam_that được gọi 0 lần."""
        so = self.SO
        for ten, a in (('không exe', (so, False, None, self.H)), ('sổ hỏng', (None, True, 10, self.H)), ('v sai', (dict(so, v=2), True, 10, self.H)),
                       ('sổ khác phiếu', (so, True, 10, 'b' * 64)), ('khác cỡ', (so, True, 11, self.H)),
                       ('sha256 sai dạng', (dict(so, sha256='C' * 64), True, 10, self.H))):
            b = self.Bam(self.C)
            self.assertTrue(mien.tep_cai_lech(*a, b), ten)
            self.assertEqual(b.n, 0, ten)

    def test_tep_cai_nguyen(self):
        """Bản 6: tệp cài nguyên = sổ đúng dạng và tệp đúng mã băm của chính sổ; không xét ban_viec_sha256; rẻ trước, băm nhiều nhất một lần."""
        n = mien.tep_cai_nguyen
        b = self.Bam(self.C)
        self.assertTrue(n(self.SO, 10, b))
        self.assertEqual(b.n, 1)
        self.assertTrue(n(dict(self.SO, ban_viec_sha256='b' * 64), 10, self.Bam(self.C)))   # tệp cài nguyên của bản cũ: vẫn nguyên
        for ten, kq in (('sai mã băm', 'd' * 64), ('không băm được', None)):
            b = self.Bam(kq)
            self.assertFalse(n(self.SO, 10, b), ten)
            self.assertEqual(b.n, 1, ten)
        so = dict(self.SO)
        del so['sha256']
        for ten, a in (('không có tệp', (self.SO, None)), ('sổ None', (None, 10)), ('sổ không phải dict', ([], 10)), ('v 2', (dict(self.SO, v=2), 10)),
                       ('v bool', (dict(self.SO, v=True), 10)), ('sha256 vắng', (so, 10)), ('sha256 hoa', (dict(self.SO, sha256='C' * 64), 10)),
                       ('sha256 63', (dict(self.SO, sha256='c' * 63), 10)), ('sha256 số', (dict(self.SO, sha256=1), 10)),
                       ('co khác', (self.SO, 11)), ('co bool', (dict(self.SO, co=True), 1)), ('co chuỗi', (dict(self.SO, co='10'), 10))):
            b = self.Bam(self.C)
            self.assertFalse(n(*a, b), ten)
            self.assertEqual(b.n, 0, ten)

    def test_ket_qua_tep_cai(self):
        k = mien.ket_qua_tep_cai
        self.assertEqual(k(0, False, True, False), 'tep-cai-dat')
        for a in ((10, False, True, False), (16, False, True, False), (2, False, True, False), (None, False, True, False),
                  (0, True, True, False), (None, True, True, False), (0, False, False, False)):
            self.assertEqual(k(*a), 'tep-cai-hong', a)
        for a in ((0, False, True, True), (16, True, False, True)):
            self.assertEqual(k(*a), 'tep-cai-cham-ban', a)

    def test_trang_thai_tep_cai(self):
        t = mien.trang_thai_tep_cai                                            # bản 6: đối số thứ ba nguyen, bắt buộc
        self.assertEqual((t(True, True, True), t(True, False, True), t(True, True, False), t(True, False, False),
                          t(False, True, False), t(False, False, False)), ('co', 'co', 'chua-xac-minh', 'chua-xac-minh', 'chi-zip', 'khong'))
        with self.assertRaises(TypeError):
            t(True, True)                                                      # không mặc định: chỗ gọi quên đối số thì vỡ, không lặng lẽ nói "còn nguyên"
        self.assertLessEqual(len('tep-cai:chua-xac-minh; '), 23)
        self.assertIn('đừng gửi', mien._TPH_TEP_CAI['chua-xac-minh'])

    def test_ma_moi_khong_doi_nghia_ma_cu(self):
        self.assertEqual(mien.TPH_HONG_DA_CHAY[:7], ('kiem-hong', 'thieu-may-chu', 'dung-hong', 'thu-chua-dat', 'dat-hong', 'qua-gio', 'loi-khac'))
        self.assertIn('tep-cai-hong', mien.TPH_HONG_DA_CHAY)
        self.assertEqual(mien.TPH_PHAT[:5], ('da-phat-hanh', 'goi-hong', 'phat-do', 'bam-lech', 'nguon-lech'))
        self.assertIn('tep-cai-cham-ban', mien.TPH_PHAT)
        for kq in ('tep-cai-dat', 'tep-cai-hong', 'tep-cai-cham-ban'):
            self.assertLessEqual(len(kq), 20)                                   # _sach cắt kq ở 20 ký tự
        w = mien.tu_phat_hanh_can_de_y({'luot': luot_mau('thieu-may-chu', dang=63)})[0]
        self.assertIn('tệp cài cho máy mới', w['text'])                        # C5
        self.assertNotIn('gói tải về', w['text'])

    def test_can_de_y_tep_cai_hong(self):
        l = luot_mau('tep-cai-hong', buoc='tep-cai:co; quá 900 giây')
        W = mien.tu_phat_hanh_can_de_y({'luot': l, 'phat': {}})
        self.assertEqual([(w['muc'], w['ma']) for w in W], [(mien.THAP, 'tu-phat-hanh-tep-cai-hong')])
        self.assertIn('tệp cài cho máy mới chưa làm lại được (quá 900 giây)', W[0]['text'])
        self.assertIn('còn nguyên và còn dùng được', W[0]['goi_y'])
        self.assertNotIn('3 lượt cho bản này', W[0]['goi_y'])
        self.assertIn('3 lượt cho bản này', mien.tu_phat_hanh_can_de_y({'luot': dict(l, lan=3)})[0]['goi_y'])
        W = mien.tu_phat_hanh_can_de_y({'luot': l, 'phat': luot_mau('goi-hong', buoc='tep-cai:khong; mã thoát 16')})
        self.assertEqual([w['ma'] for w in W], ['tu-phat-hanh-goi-hong'])      # goi-hong đã nói việc này: không trùng mục
        x = mien.tu_phat_hanh_can_de_y({'luot': luot_mau('tep-cai-hong', buoc='tep-cai:khong; mã thoát 16')})[0]
        self.assertNotIn('còn nguyên', x['text'] + x['goi_y'])

    def test_can_de_y_tep_cai_cham_ban_va_kiem_hong(self):
        W = mien.tu_phat_hanh_can_de_y({'luot': {}, 'phat': luot_mau('tep-cai-cham-ban')})
        self.assertEqual([w['muc'] for w in W], [mien.CAO])
        self.assertIn('Chung\\Claude\\tram', W[0]['text'])
        self.assertIn('python cong-cu/phat-hanh.py', W[0]['goi_y'])
        self.assertIn('chưa làm lại được tệp cài cho máy mới', mien.tu_phat_hanh_can_de_y({'luot': luot_mau('kiem-hong')})[0]['text'])
        self.assertIn('chưa tự phát hành được', mien.tu_phat_hanh_can_de_y({'luot': luot_mau('kiem-hong', dang=63)})[0]['text'])

    def test_het_luot_thi_khong_con_hua_tu_lam_lai(self):
        """P1, FR-018: lan >= 3 thì cả mục tep-cai-hong lẫn mục goi-hong (lượt mới nhất là tep-cai-hong) nói thôi thử, không hứa tự làm lại."""
        hua, thoi = 'Máy chủ tự làm lại tệp cài ở các lượt', 'máy chủ thôi thử tới khi có commit mới'
        l3 = luot_mau('tep-cai-hong', lan=3, buoc='tep-cai:khong; mã thoát 16')
        for tt in ({'luot': l3, 'phat': {}}, {'luot': l3, 'phat': luot_mau('goi-hong', buoc='tep-cai:co; mã thoát 16')}):
            W = mien.tu_phat_hanh_can_de_y(tt)
            self.assertEqual(len(W), 1)
            self.assertIn(thoi, W[0]['goi_y'])
            self.assertNotIn(hua, W[0]['goi_y'])
            self.assertIn('chưa cài được máy mới', W[0]['goi_y'])                # trạng thái của lượt mới nhất
            self.assertNotIn('còn nguyên', W[0]['goi_y'])
        W = mien.tu_phat_hanh_can_de_y({'luot': luot_mau('tep-cai-hong', lan=1, buoc='tep-cai:khong; mã thoát 16'),
                                        'phat': luot_mau('goi-hong', buoc='tep-cai:co; mã thoát 16')})
        self.assertIn(hua, W[0]['goi_y'])
        self.assertNotIn(thoi, W[0]['goi_y'])

    def test_goi_hong_ban_cu_khong_che_tep_cai_hong_ban_moi(self):
        """S2 (review vòng 2): phat là goi-hong bản 64, bản 65 đã phát hành (tay) và làm lại tệp cài cho bản 65 hết lượt: mục nói về
        bản đang phát hành (65) và nói thôi thử; mục goi-hong của bản 64 đã cũ, không hứa gì nữa."""
        W = mien.tu_phat_hanh_can_de_y({'luot': luot_mau('tep-cai-hong', ma=65, dang=65, lan=3, buoc='tep-cai:khong; mã thoát 16'),
                                        'phat': luot_mau('goi-hong', buoc='tep-cai:co; mã thoát 16')})
        self.assertEqual([w['ma'] for w in W], ['tu-phat-hanh-tep-cai-hong'])
        self.assertIn('bản cũ (mã 65)', W[0]['text'])
        self.assertIn('máy chủ thôi thử tới khi có commit mới', W[0]['goi_y'])
        self.assertNotIn('Máy chủ tự làm lại tệp cài ở các lượt', W[0]['goi_y'])
        W = mien.tu_phat_hanh_can_de_y({'luot': luot_mau('dung-hong', ma=65, dang=64, lan=3), 'phat': luot_mau('goi-hong')})
        self.assertIn('tu-phat-hanh-goi-hong', [w['ma'] for w in W])           # bản 64 còn là bản đang phát hành: mục goi-hong giữ

    def test_goi_hong_chi_hua_khi_nhanh_lam_lai_se_chay(self):
        """Soát mọi ca của mục goi-hong (bản 64): chỉ hứa tự làm lại khi lượt kế thật sự vào nhánh làm lại tệp cài."""
        hua = 'Máy chủ tự làm lại tệp cài ở các lượt'
        phat = luot_mau('goi-hong', buoc='tep-cai:khong; mã thoát 16')

        def g(luot):
            W = [w for w in mien.tu_phat_hanh_can_de_y({'luot': luot, 'phat': phat}) if w['ma'] == 'tu-phat-hanh-goi-hong']
            self.assertEqual(len(W), 1, luot)
            return W[0]['goi_y']
        for luot in ({}, dict(phat), luot_mau('tep-cai-hong', lan=1, buoc='tep-cai:khong; mã thoát 16'), luot_mau('kiem-hong', lan=2)):
            self.assertIn(hua, g(luot), luot)                                   # lượt kế vào nhánh: hứa đúng
        khong = ((luot_mau('tat', ma=None, dang=None, buoc='khoá tu_phat_hanh_ban_viec tắt'), 'đang tắt'),
                 (luot_mau('khong-can'), 'mã băm'),
                 (luot_mau('khong-can', ma=63), 'nhỏ hơn'),
                 (luot_mau('dung-hong', ma=65, lan=3), 'không làm lại tệp cài'),
                 (luot_mau('ma-hong', ma=None), 'không làm lại tệp cài'),
                 (luot_mau('tep-cai-hong', lan=3, buoc='tep-cai:khong; mã thoát 16'), 'thôi thử'),
                 (luot_mau('kiem-hong', lan=3), 'thôi thử'))
        for luot, chu in khong:
            x = g(luot)
            self.assertNotIn(hua, x, luot)
            self.assertIn(chu, x, luot)
            self.assertIn('chưa cài được máy mới', x, luot)                     # trạng thái thật vẫn nói
        self.assertIn('Chung\\Claude\\tram', g(luot_mau('khong-can')))         # đường viết đúng, không ký tự điều khiển


# ---------- B26: phát hành thử theo bàn (specs/026-b26-phat-hanh-thu-theo-ban) ----------
H64, H64B = 'c' * 64, 'd' * 64


def luot_thu(tt='giu', **kw):
    """Lượt thử bản 64 ở bàn Cuong, giữ lúc 1000 (mã lượt g = 1000)."""
    d = mien.luot_thu_moi(64, 'abcdef1', H64, 100, 'Cuong', 1000.0)
    d.update(tt=tt, **kw)
    return d


def qs(now, song=True, ban=64, van_de=(), luc=None, cu=None, giu_khop=None, hop_thu_dung=True, so_rieng=None):
    """Một lần quan sát (data-model mục 3). cu mặc định = chính lần báo này (cho_cu đọc cùng tệp)."""
    vd = [{'ma': m, 'so': 1} for m in van_de]
    return {'song': song, 'luc': (now - 30 if luc is None else luc) if song else None, 'ban': ban if song else 0, 'van_de': list(van_de) if song else [],
            'cu': ({'ban': ban, 'van_de': vd} if song else None) if cu is None else cu, 'chung': 63, 'so_rieng': so_rieng,
            'giu_khop': giu_khop, 'hop_thu_dung': hop_thu_dung}


class LuotThuQuyTac(unittest.TestCase):
    """Quy tắc thuần lượt thử trong mien (data-model mục 1-5, contracts/phat-hanh-thu.md mục 1-2, FR-027)."""

    def test_b55_ban_thu_them_chi_giu_ban_hop_le(self):
        ds = ['An', 'Binh', 'Chi', 'Doi']
        self.assertEqual(mien.ban_thu_them(['Binh', 'An', 'Binh', 'Khong', 5, {}, 'Chi', 'Doi', '../x'], ds, 'Doi', 'An'), ['Binh', 'Chi'])
        for sai in (None, 'Binh', {'Binh': True}, 5):
            self.assertEqual(mien.ban_thu_them(sai, ds, 'Doi', 'An'), [])

    def buoc(self, l, q, now, bat=True):
        return mien.luot_thu_buoc(l, q, now, bat)

    def chay(self, l, now, n, buoc=300, bat=True, **k):
        """n lần quan sát cách nhau `buoc` giây; trả (lượt, mọi việc gặp, now)."""
        viec = []
        for _ in range(n):
            now += buoc
            l, v = self.buoc(l, qs(now, **k), now, bat)
            viec += v
        return l, viec, now

    def test_luot_moi_va_kiem_truong(self):
        l = luot_thu()
        self.assertEqual((l['tt'], l['ban'], l['ban_thu'], l['on'], l['chua_len'], l['dat_luc'], l['co_so'], l['ly_do']),
                         ('giu', 64, 'Cuong', 0, 0, None, None, ''))
        self.assertTrue(mien.luot_thu_hop_le(l))
        self.assertTrue(mien.luot_thu_hop_le({}))                               # sổ chưa có lượt
        for k, v in (('v', 2), ('ban', 0), ('ban', True), ('commit', 'xyz'), ('sha256', 'C' * 64), ('size', 0), ('ban_thu', '../x'),
                     ('giu_luc', 0), ('dat_luc', 'x'), ('on', -1), ('on', 4e9), ('qs_ok', 1), ('co_so', ['la']), ('tt', 'gi-do'),
                     ('ly_do', 'la'), ('ma_loi', ['la']), ('xong_luc', 'x'), ('chua_len', None)):
            self.assertFalse(mien.luot_thu_hop_le(dict(l, **{k: v})), (k, v))
        d = dict(l)
        del d['qs_cu']
        self.assertFalse(mien.luot_thu_hop_le(d))
        self.assertFalse(mien.luot_thu_hop_le([]))

    def test_giu_va_da_dat_dat_lai_va_len_N(self):
        l, v = self.buoc(luot_thu(), qs(2000, ban=63), 2000)
        self.assertEqual((l['tt'], v), ('giu', ['dat-lai']))                     # giu: luôn đặt lại (idempotent), chưa đếm chưa lên
        l = mien.luot_thu_dat(l, 'vua-dat', 2000)
        self.assertEqual((l['tt'], l['dat_luc']), ('da-dat', 2000))
        self.assertEqual(mien.luot_thu_dat(luot_thu(), 'da-dung', 5)['tt'], 'da-dat')
        self.assertEqual((mien.luot_thu_dat(luot_thu(), 'lech', 5)['tt'], mien.luot_thu_dat(luot_thu(), 'lech', 5)['ly_do']), ('dung-bam', 'giu-lech'))
        self.assertEqual(mien.luot_thu_dat(luot_thu(), 'loi', 5)['tt'], 'giu')
        self.assertEqual(self.buoc(l, qs(2300, ban=63, hop_thu_dung=True), 2300)[1], [])
        self.assertEqual(self.buoc(l, qs(2300, ban=63, hop_thu_dung=False), 2300)[1], ['dat-lai'])
        l2, v = self.buoc(l, qs(2300), 2300)
        self.assertEqual((l2['tt'], l2['on'], v), ('dang-thu', 0, []))

    def test_du_24_gio_on_thi_tu_mo_tat_thi_dem_ma_khong_mo(self):
        l = self.buoc(luot_thu('da-dat', dat_luc=1500.0), qs(2000), 2000)[0]
        l, viec, now = self.chay(l, 2000, 287)
        self.assertEqual((l['tt'], viec), ('dang-thu', []))
        self.assertLess(l['on'], mien.THU_GIAY)
        l2, viec, _ = self.chay(l, now, 2)
        self.assertGreaterEqual(l2['on'], mien.THU_GIAY)
        self.assertIn('tu-mo', viec)
        l3, viec, _ = self.chay(l, now, 2, bat=False)                           # tự phát hành tắt: vẫn đếm, không tự mở
        self.assertGreaterEqual(l3['on'], mien.THU_GIAY)
        self.assertNotIn('tu-mo', viec)
        self.assertEqual(l3['tt'], 'dang-thu')

    def test_tat_may_hay_khoang_qua_900_giay_khong_cong(self):
        l = self.buoc(luot_thu('da-dat', dat_luc=1.0), qs(2000), 2000)[0]
        l, _, now = self.chay(l, 2000, 2)
        on = l['on']
        self.assertEqual(on, 600)
        l, _, now = self.chay(l, now, 3, song=False)                            # bàn tắt: đồng hồ dừng
        self.assertEqual(l['on'], on)
        l, _, now = self.chay(l, now, 1)                                        # lần sống đầu sau khi tắt: lần trước không ổn nên không cộng
        self.assertEqual(l['on'], on)
        l, _ = self.buoc(l, qs(now + 901), now + 901)                           # khoảng > 900 giây: không cộng
        self.assertEqual(l['on'], on)
        l, _ = self.buoc(l, qs(now + 1201), now + 1201)
        self.assertEqual(l['on'], on + 300)
        l2, _ = self.buoc(l, qs(now + 1501, luc=now + 1501 + 121), now + 1501)  # giờ sửa tệp ở tương lai: coi như không sống
        self.assertEqual((l2['on'], l2['qs_ok']), (l['on'], False))

    def test_ma_nang_va_duong_co_so(self):
        l = luot_thu('da-dat', dat_luc=1.0)
        l, _ = self.buoc(l, qs(2000, ban=63, van_de=('o-day',)), 2000)          # lần báo ở bản cũ: đường cơ sở = o-day
        self.assertEqual(l['co_so'], ['o-day'])
        l, _ = self.buoc(l, qs(2300, van_de=('o-day',)), 2300)                  # lên N, mã đã có từ trước: không nặng
        self.assertEqual(l['tt'], 'dang-thu')
        l2, _ = self.buoc(l, qs(2600, van_de=('o-day', 'gui-ket')), 2600)       # mã mới: dừng vì lỗi
        self.assertEqual((l2['tt'], l2['ly_do'], l2['ma_loi']), ('dung-loi', 'ban-thu-bao-loi', ['gui-ket']))
        l3, _ = self.buoc(l2, qs(2900), 2900)                                   # hết lỗi vẫn không tự mở, không đếm
        self.assertEqual((l3['tt'], l3['on']), ('dung-loi', l2['on']))
        # bàn tắt lúc đặt rồi lên thẳng N: chưa từng có lần báo bản cũ (co_so None) thì mọi mã là nặng
        l4, _ = self.buoc(luot_thu('da-dat', dat_luc=1.0), qs(2000, van_de=('o-day',)), 2000)
        self.assertEqual(l4['tt'], 'dung-loi')
        # có lần báo bản cũ đã quá nửa giờ (chỉ đọc được với cho_cu): vẫn dùng làm đường cơ sở
        l5, _ = self.buoc(luot_thu('da-dat', dat_luc=1.0), qs(2000, song=False, cu={'ban': 63, 'van_de': [{'ma': 'o-day', 'so': 1}]}), 2000)
        self.assertEqual(l5['co_so'], ['o-day'])
        self.assertEqual(self.buoc(l5, qs(2300, van_de=('o-day',)), 2300)[0]['tt'], 'dang-thu')

    def test_hai_gio_chua_len_thi_dung_tam_roi_len_N_thi_dem_lai(self):
        l = luot_thu('da-dat', dat_luc=1.0)
        l, _, now = self.chay(l, 1000, 24, ban=63)
        self.assertEqual(l['tt'], 'da-dat')
        l, _, now = self.chay(l, now, 1, ban=63)
        self.assertEqual((l['tt'], l['ly_do']), ('dung-chua-len', 'chua-len'))
        self.assertGreaterEqual(l['chua_len'], mien.CHUA_LEN_GIAY)
        l2, _ = self.buoc(l, qs(now + 300), now + 300)
        self.assertEqual((l2['tt'], l2['on'], l2['ly_do']), ('dang-thu', 0, ''))
        l3, _ = self.buoc(l, qs(now + 300, van_de=('gui-ket',)), now + 300)      # dừng tạm + lên N kèm mã nặng
        self.assertEqual(l3['tt'], 'dung-loi')

    def test_dang_thu_bao_ban_cu_hay_ban_moi_hon_thi_o_yen(self):
        l = self.buoc(luot_thu('da-dat', dat_luc=1.0), qs(2000), 2000)[0]
        l, _, now = self.chay(l, 2000, 2)
        for b in (63, 65):
            l2, _, _ = self.chay(l, now, 3, ban=b)
            self.assertEqual((l2['tt'], l2['on'], l2['chua_len']), ('dang-thu', l['on'], l['chua_len']), b)
        l3, _ = self.buoc(luot_thu('da-dat', dat_luc=1.0), qs(2000, ban=65, van_de=('gui-ket',)), 2000)
        self.assertEqual((l3['tt'], l3['co_so']), ('da-dat', None))             # bản > N: lần quan sát không dùng được

    def test_phat_tay_chi_tu_so_rieng(self):
        l = luot_thu('dang-thu', dat_luc=1.0)
        for sr, tt in ((('phat-tay', 64, 2000.0), 'phat-tay'), (('phat-tay', 65, 2000.0), 'phat-tay'), (('phat-tay', 63, 2000.0), 'dang-thu'),
                       (('mo', 64, 2000.0), 'dang-thu'), (('phat-tay', 64, 999.0), 'dang-thu'), (None, 'dang-thu')):
            q = qs(3000, so_rieng=None if sr is None else (sr[1], sr[0], sr[2]))
            self.assertEqual(self.buoc(l, q, 3000)[0]['tt'], tt, sr)

    def test_dang_mo_va_ket_thuc_khong_doi_giu_mat_thi_dung_bam(self):
        for tt in ('dang-mo', 'da-mo', 'thoi', 'thay-bang-ban-moi', 'phat-tay', 'dung-bam'):
            l = luot_thu(tt)
            self.assertEqual(self.buoc(l, qs(3000, van_de=('gui-ket',), giu_khop=False), 3000), (l, []), tt)
        for tt in ('giu', 'da-dat', 'dang-thu', 'dung-chua-len'):
            l = self.buoc(luot_thu(tt), qs(3000, giu_khop=False), 3000)[0]
            self.assertEqual((l['tt'], l['ly_do']), ('dung-bam', 'giu-mat'), tt)

    def test_xet_luot_thu(self):
        x = mien.xet_luot_thu
        self.assertEqual(x(64, {}, 'mac_dinh'), 'di-tiep')
        self.assertEqual(x(64, {}, 'hong'), 'so-hong')
        for tt in ('giu', 'da-dat', 'dang-thu', 'dung-loi', 'dung-bam', 'dung-chua-len', 'dang-mo', 'thoi'):
            self.assertEqual(x(64, luot_thu(tt), 'chinh'), 'bo-qua', tt)
        for tt in ('da-mo', 'phat-tay', 'thay-bang-ban-moi'):
            self.assertEqual(x(64, luot_thu(tt), 'chinh'), 'di-tiep', tt)
        for tt in ('giu', 'dang-thu', 'dung-loi'):
            self.assertEqual(x(65, luot_thu(tt), 'bak'), 'thay', tt)
        self.assertEqual(x(65, luot_thu('dang-mo'), 'chinh'), 'bo-qua')         # đang mở: chờ tiến trình con
        self.assertEqual(x(65, luot_thu('thoi'), 'chinh'), 'di-tiep')

    def test_chon_ban_thu(self):
        c, ds = mien.chon_ban_thu, ['Cuong', 'NhanvienA', 'May-chu']
        self.assertEqual(c('NhanvienA', ['Cuong'], ds, 'May-chu'), ('NhanvienA', ''))
        self.assertEqual(c(None, ['Cuong', 'NhanvienA'], ds, 'May-chu'), ('Cuong', ''))
        ten, cb = c('Ai-do-la', ['Cuong'], ds, 'May-chu')
        self.assertEqual(ten, 'Cuong')
        self.assertTrue(cb)
        self.assertNotIn('Ai-do-la', cb)                                        # không chép nguyên chuỗi khoá sai (CHK018)
        for khoa, chi in ((None, []), (None, None), ('May-chu', ['May-chu']), ('x/../y', ['Khong-co'])):
            ten, cb = c(khoa, chi, ds, 'May-chu')
            self.assertIsNone(ten, (khoa, chi))
            self.assertIn('chưa có bàn thử', cb.lower())
        self.assertEqual(c('', ['Cuong'], ds, 'May-chu'), ('Cuong', ''))

    def test_so_rieng_xet(self):
        x = mien.so_rieng_xet
        ph = {'phien_ban': 64, 'sha256': H64, 'size': 100}
        so = {'v': 1, 'phien_ban': 64, 'sha256': H64, 'size': 100, 'luc': 5.0, 'nguon': 'tu-dong'}
        self.assertEqual(x(so, 'chinh', None, None), 'khong-co-ban')
        self.assertEqual(x(None, 'hong', ph, H64), 'so-hong')
        self.assertEqual(x(dict(so, sha256='x'), 'chinh', ph, None), 'so-hong')  # sổ đọc được mà sai dạng: như hỏng
        self.assertEqual(x(None, 'mac_dinh', ph, H64), 'nhan-lan-dau')
        self.assertEqual(x(None, 'mac_dinh', ph, H64B), 'lech')
        self.assertEqual(x(None, 'mac_dinh', ph, None), 'lech')
        self.assertEqual(x(dict(so, sha256=H64B), 'chinh', ph, None), 'lech')
        self.assertEqual(x(so, 'chinh', ph, H64B), 'lech')
        self.assertEqual(x(so, 'chinh', ph, None), 'khop')
        self.assertEqual(x(so, 'bak', ph, H64), 'khop')

    def trang_thai(self, l, now=5000.0, **k):
        a = dict(nguon='chinh', so='khop', canh_bao='', tu_mo_bat=True, tep_cai_lech=False)
        a.update(k)
        return mien.luot_thu_trang_thai(l, a['nguon'], now, a['so'], a['canh_bao'], a['tu_mo_bat'], a['tep_cai_lech'])

    def test_trang_thai_chi_dung_khoa(self):
        KHOA = {'ban', 'g', 'ban_thu', 'tt', 'ly_do', 'con_giay', 'qua_72', 'ma_loi', 'so', 'so_luot', 'canh_bao_ban_thu', 'tu_mo_bat', 'tep_cai_lech', 'cho_mo', 'thu_truoc'}   # cho_mo: B60, thu_truoc: B67
        for l in (luot_thu('dang-thu', on=3600.0, dat_luc=1.0), {}, None):
            t = self.trang_thai(l)
            self.assertEqual(set(t), KHOA, l)
            for v in t.values():
                self.assertNotIn(':\\', str(v))
                self.assertNotRegex(str(v), '[0-9a-f]{64}')
        t = self.trang_thai(luot_thu('dang-thu', on=3600.0, dat_luc=1.0))
        self.assertEqual((t['ban'], t['g'], t['ban_thu'], t['con_giay'], t['qua_72']), (64, 1000, 'Cuong', 86400 - 3600, False))
        self.assertTrue(self.trang_thai(luot_thu('dang-thu', dat_luc=1.0), now=1.0 + mien.HOI_GIAY)['qua_72'])
        self.assertTrue(self.trang_thai(luot_thu('giu'), now=1000.0 + mien.HOI_GIAY)['qua_72'])     # dat_luc null: tính từ giu_luc
        self.assertFalse(self.trang_thai(luot_thu('dung-loi', dat_luc=1.0), now=1e9)['qua_72'])
        self.assertEqual(self.trang_thai(luot_thu('dang-thu', on=9e4))['con_giay'], 0)

    def test_the_mau_chu(self):
        for on, h in ((0, 24), (4 * 3600, 20), (23 * 3600, 1)):
            t = mien.luot_thu_the(self.trang_thai(luot_thu('dang-thu', on=float(on), dat_luc=1.0)), 'Phát hành thử')
            self.assertIn('bản cũ (mã 64) đang thử ở bàn Cuong, còn %d giờ' % h, t['text'])
        for tt, chu in (('giu', 'chưa đặt được'), ('da-dat', 'chờ bàn Cuong lên bản mới'), ('dung-loi', 'dừng thử ở bàn Cuong'),
                        ('dang-mo', 'đang được mở cho mọi bàn')):
            self.assertIn(chu, mien.luot_thu_the(self.trang_thai(luot_thu(tt)), 'Phát hành thử')['text'], tt)
        for l in ({}, luot_thu('da-mo')):
            t = mien.luot_thu_the(self.trang_thai(l), 'Phát hành thử')
            self.assertIn('Không có bản nào đang thử', t['text'])
            self.assertNotIn('mã 64', t['text'] + t['detail'])

    def test_lenh_gan_ma_luot(self):
        self.assertEqual(mien.luot_thu_lenh(self.trang_thai(luot_thu('dang-thu'))),
                         [('mo-64-1000', 'Mở cho mọi bàn ngay'), ('thoi-64-1000', 'Thôi bản này')])
        for l in ({}, luot_thu('dang-mo'), luot_thu('da-mo'), luot_thu('thoi')):
            self.assertEqual(mien.luot_thu_lenh(self.trang_thai(l)), [], l)
        self.assertLessEqual(len('thoi-%d-%d' % (99999, 4102444800)), 24)

    def de_y(self, l, now=5000.0, **k):
        return mien.luot_thu_can_de_y(self.trang_thai(l, now, **k), 'Phát hành thử')

    def test_can_de_y_muc_va_nut(self):
        W = self.de_y(luot_thu('dung-loi', ma_loi=['gui-ket'], ly_do='ban-thu-bao-loi'))
        self.assertEqual([(w['muc'], w['lenh'], w['nut']) for w in W], [(mien.CAO, 'thoi-64-1000', 'Thôi bản này')])
        for ly in ('giu-lech', 'giu-mat', 'mo-hong'):
            self.assertEqual([(w['muc'], w['lenh']) for w in self.de_y(luot_thu('dung-bam', ly_do=ly))], [(mien.CAO, 'thoi-64-1000')], ly)
        W = self.de_y(luot_thu('dung-chua-len', ly_do='chua-len'))
        self.assertEqual([(w['muc'], w.get('lenh')) for w in W], [(mien.VUA, None)])
        W = self.de_y(luot_thu('dang-thu', dat_luc=1.0), now=1.0 + mien.HOI_GIAY)
        self.assertEqual([(w['muc'], w['lenh'], w['nut']) for w in W], [(mien.VUA, 'mo-64-1000', 'Mở cho mọi bàn ngay')])
        for tt in ('giu', 'da-dat'):
            W = self.de_y(luot_thu(tt), now=1000.0 + mien.HOI_GIAY)
            self.assertEqual([(w['muc'], w['lenh']) for w in W], [(mien.VUA, 'thoi-64-1000')], tt)
        self.assertIn('chưa đặt được bản cũ (mã 64) cho bàn Cuong', self.de_y(luot_thu('giu'), now=1000.0 + mien.HOI_GIAY)[0]['text'])
        self.assertEqual(self.de_y(luot_thu('dang-thu', dat_luc=1.0)), [])
        self.assertEqual(mien.luot_thu_can_de_y({}, 'Phát hành thử'), [])        # phòng chưa hỏi thăm lần nào
        # mở xong mà tệp cài cho máy mới chưa làm lại: VỪA, tự hết khi tệp cài khớp
        W = self.de_y(luot_thu('da-mo', ly_do='mo-tep-cai-hong'), tep_cai_lech=True)
        self.assertEqual([w['muc'] for w in W], [mien.VUA])
        self.assertIn('tệp cài cho máy mới chưa làm lại', W[0]['text'])
        self.assertEqual(self.de_y(luot_thu('da-mo', ly_do='mo-tep-cai-hong'), tep_cai_lech=False), [])
        self.assertEqual(self.de_y(luot_thu('da-mo', ly_do='tu-mo'), tep_cai_lech=True), [])

    def test_can_de_y_so_va_ban_thu_toi_da_mot_muc_cho_luot(self):
        W = self.de_y(luot_thu('dung-loi'), so='lech', canh_bao='Chưa có bàn thử: bản mới tới mọi bàn cùng lúc.')
        self.assertEqual(sorted(w['muc'] for w in W), [mien.CAO, mien.CAO, mien.VUA])
        self.assertEqual(len([w for w in W if w['ma'] == 'ban-thu-luot']), 1)
        self.assertIn('không phải bản máy chủ đã đặt', next(w for w in W if w['ma'] == 'ban-thu-so')['text'])
        self.assertIn('SO-TAY-SU-CO', next(w for w in W if w['ma'] == 'ban-thu-so')['goi_y'])
        self.assertEqual([w['muc'] for w in self.de_y({}, so='so-hong')], [mien.CAO])
        self.assertEqual([w['muc'] for w in self.de_y({}, nguon='hong')], [mien.CAO])
        self.assertEqual([w['muc'] for w in self.de_y(luot_thu('dang-thu'), nguon='bak')], [mien.VUA])
        for w in self.de_y(luot_thu('dung-loi'), so='lech') + self.de_y(luot_thu('dang-thu', dat_luc=1.0), now=1.0 + mien.HOI_GIAY):
            self.assertLessEqual(len(w['goi_y']), 400)

    def test_chu_muc_khong_doi_theo_gio(self):
        """bao_cao.auto_loop so theo chữ mục: hai lần quan sát cùng một lần dừng phải ra cùng chữ (báo đúng một lần)."""
        for l in (luot_thu('dung-loi', ma_loi=['gui-ket']), luot_thu('dung-chua-len'), luot_thu('dang-thu', dat_luc=1.0, on=3600.0)):
            a = [w['text'] for w in self.de_y(l, now=1.0 + mien.HOI_GIAY)]
            b = [w['text'] for w in self.de_y(dict(l, on=l['on'] + 600), now=1.0 + mien.HOI_GIAY + 7200)]
            self.assertEqual(a, b, l['tt'])

    def test_ket_qua_giu_va_ma_18_19(self):
        k = mien.ket_qua_phat_hanh
        self.assertEqual((k(18, False, 64, 63, None), k(19, False, 64, 63, None)), ('giu-hong', 'giu-lech'))
        g = mien.ket_qua_giu
        self.assertEqual(g(0, False, True, True), 'giu-xong')
        self.assertEqual((g(0, False, False, True), g(0, False, True, False)), ('giu-lech', 'giu-lech'))
        self.assertEqual((g(18, False, None, True), g(14, False, None, True), g(None, True, None, True), g(10, False, None, True)),
                         ('giu-hong', 'thu-chua-dat', 'qua-gio', 'khong-can'))
        self.assertIn('giu-hong', mien.TPH_HONG_DA_CHAY)
        for kq in ('giu-xong', 'giu-lech'):
            self.assertNotIn(kq, mien.TPH_HONG_DA_CHAY)
            self.assertNotIn(kq, mien.TPH_PHAT)
        W = mien.tu_phat_hanh_can_de_y({'luot': luot_mau('giu-lech'), 'phat': {}})
        self.assertEqual([w['muc'] for w in W], [mien.CAO])
        self.assertIn('chưa đưa tới bàn thử', W[0]['text'])
        W = mien.tu_phat_hanh_can_de_y({'luot': luot_mau('giu-hong'), 'phat': {}})
        self.assertEqual([w['muc'] for w in W], [mien.VUA])
        self.assertEqual(mien.tu_phat_hanh_can_de_y({'luot': luot_mau('giu-xong'), 'phat': {}}), [])

    # ---------- B27-2: bàn thử quay về bản cũ (specs/027, FR-021, FR-022, FR-028, data-model mục 8) ----------
    def test_ban_thu_quay_ve_tu_N_thi_dung_cho_lenh(self):
        for tt in ('da-dat', 'dang-thu', 'dung-chua-len'):
            l = luot_thu(tt, dat_luc=1.0, on=600 if tt == 'dang-thu' else 0, qs_luc=1700.0, qs_ok=tt == 'dang-thu')
            L, v = self.buoc(l, dict(qs(2000, ban=63), quay_ve_tu=64), 2000)
            self.assertEqual((L['tt'], L['ly_do'], L['ma_loi'], v), ('dung-loi', 'ban-thu-quay-ve', [], []), tt)
            self.assertEqual(L['on'], l['on'], tt)                                   # không đếm tiếp
            self.assertTrue(mien.luot_thu_hop_le(L), tt)                            # sổ ghi lại vẫn đọc được
            L2, v2, _ = self.chay(L, 2000, 300)                                     # bàn lên lại N, đủ hơn 24 giờ: vẫn dừng, không tự mở
            self.assertEqual((L2['tt'], L2['ly_do'], L2['on'], 'tu-mo' in v2), ('dung-loi', 'ban-thu-quay-ve', l['on'], False), tt)

    def test_quay_ve_khac_N_hay_trang_thai_khac_khong_doi(self):
        """Bài giữ hành vi nên đạt cả trên mã cũ: tín hiệu quay về chỉ đổi lượt khi tu == N, bàn sống, lượt ở da-dat/dang-thu/dung-chua-len."""
        l = luot_thu('dang-thu', dat_luc=1.0, on=600, qs_luc=1700.0, qs_ok=True)
        for tu in (63, 65, None):                                                  # quay về từ bản khác N: như không có
            self.assertEqual(self.buoc(l, dict(qs(2000, ban=62), quay_ve_tu=tu), 2000), self.buoc(l, qs(2000, ban=62), 2000), tu)
        self.assertEqual(self.buoc(l, dict(qs(2000, song=False), quay_ve_tu=64), 2000), self.buoc(l, qs(2000, song=False), 2000))   # bàn không sống
        for tt in ('giu', 'dang-mo', 'dung-loi', 'dung-bam'):
            l = luot_thu(tt, ly_do='ban-thu-bao-loi' if tt == 'dung-loi' else '', ma_loi=['gui-ket'] if tt == 'dung-loi' else [])
            self.assertEqual(self.buoc(l, dict(qs(2000, ban=63), quay_ve_tu=64), 2000), self.buoc(l, qs(2000, ban=63), 2000), tt)
        self.assertEqual(sorted(mien.VAN_DE), ['cho-lau', 'dong-bo-loi', 'dong-bo-ngoai', 'dong-bo-tat', 'drive-bo-cai-hong', 'drive-can-quan-tri',
                                               'drive-chua-thay-ban', 'drive-loi-tat-lap', 'drive-sai-tai-khoan', 'drive-tai-hong', 'gui-ket', 'o-day',
                                               'quy-tac-bi-sua', 'trung-sua'])   # FR-022; B46 phần B thêm hai mã của trạm

    def test_quay_ve_mot_muc_can_de_y_cua_luot_va_loi_tren_the(self):
        L, _ = self.buoc(luot_thu('dang-thu', dat_luc=1.0), dict(qs(2000, ban=63), quay_ve_tu=64), 2000)
        tt = mien.luot_thu_trang_thai(L, 'mien', 2000, None, '', True, False)
        W = mien.luot_thu_can_de_y(tt, 'Phát hành thử')
        self.assertEqual([w['ma'] for w in W], ['ban-thu-luot'])
        self.assertIn('bàn thử quay về bản cũ', W[0]['text'])
        self.assertEqual(mien.luot_thu_the(tt, 'Phát hành thử')['text'], 'bản cũ (mã 64) dừng thử ở bàn Cuong: bàn thử quay về bản cũ')


# ---------- B26: vòng phát hành thử theo bàn (máy chủ, phat-hanh.py, đường thật) ----------
from unittest import mock  # noqa: E402
from thienkhu import so_phat_hanh as sph  # noqa: E402


def khong_duong_dan(tc, ds):
    """Lời nhật ký và thông báo không chứa đường dẫn (analyze G3)."""
    for t in ds:
        tc.assertNotIn(':\\', t)
        tc.assertNotIn(KHO, t)
        tc.assertNotIn(TMP, t)


class _LuotThu(_Vong):
    """Khung _Vong với chỗ phát hành là Chung\\Claude\\tram của kho tạm (cùng chỗ bộ chuyển so_phat_hanh đọc), sổ riêng khớp bản 63,
    bàn thử An (khoá ban_thu_phat_hanh), An và Binh trực ở bản 63. Tiến trình con giả làm theo cờ: --giu-thu đặt chỗ giữ, --mo-ban-thu
    đặt bản giữ vào Chung rồi ghi sổ riêng, không cờ thì đặt thẳng vào Chung. Luồng nền của mo_ban_thu chạy ngay (đồng bộ)."""

    def setUp(self):
        super().setUp()
        ph = self.ph
        self.d = os.path.join(KHO, 'Chung', 'Claude', 'tram')
        os.makedirs(self.d, exist_ok=True)
        self.addCleanup(shutil.rmtree, self.d, True)
        self.addCleanup(shutil.rmtree, sph.cho_giu(KHO), True)
        for t in ('An', 'Binh'):
            self.addCleanup(shutil.rmtree, os.path.join(KHO, 'Nhan-vien', t, '_hop-thu', 'cap-nhat'), True)
        ph.PH_DIR = self.d
        self.dat_phieu(63)
        sph.ghi_so(KHO, hop_thu.ban_phat_hanh(self.d), 'phat-tay')
        co, cu_staff = 'staff_base' in srv.snap, srv.snap.get('staff_base')
        self.ban(An=63, Binh=63)
        self.addCleanup(lambda: srv.snap.__setitem__('staff_base', cu_staff) if co else srv.snap.pop('staff_base', None))
        self.thuc = []
        ph.DANH_THUC.append(self.thuc_day)
        self.addCleanup(ph.DANH_THUC.remove, self.thuc_day)
        cu_nen = ph._NEN
        ph._NEN = lambda f: f()
        self.addCleanup(setattr, ph, '_NEN', cu_nen)
        self.addCleanup(sph._MO.__setitem__, 'tai_cho', False)
        self.chon('An')
        self.so_luc_chay = None
        self.hanh = self.hanh_ban_thu

    def thuc_day(self):
        self.thuc.append(1)

    def ban(self, **ds):
        srv.snap['staff_base'] = [{'name': t, 'agents': [{'active': True, 'tram': b}], 'last': time.time()} for t, b in ds.items()]

    def chon(self, ten, chi_ban=None):
        c = srv.load_conf(srv.CONF_KHO)
        c['thu_truoc_khi_phat'] = '1'                  # B67: cơ chế bàn thử cũ chỉ chạy khi khoá này bật
        for k, v in (('ban_thu_phat_hanh', ten), ('drive_chi_ban', chi_ban)):
            c.pop(k, None)
            if v is not None:
                c[k] = v
        viet(srv.CONF_KHO, json.dumps(c, ensure_ascii=False))

    def ban_ma(self):
        with open(self.tram_py, encoding='utf-8') as f:
            return mien.phien_ban_trong_ma(f.read())

    def giu_mau(self, ban, sai=False):
        d = sph.cho_giu(KHO)
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, 'Tram.exe')
        with open(p, 'wb') as f:
            f.write(('exe Bàn Việc bản %d' % ban).encode('utf-8'))
        viet(os.path.join(d, 'phien-ban.json'), json.dumps({'sha256': 'f' * 64 if sai else bam_tep(p), 'size': os.path.getsize(p), 'luc': time.time(),
                                                            'phien_ban': ban, 'thay_doi': {}}))

    def hanh_ban_thu(self):
        cmd = self.goi[-1][0]
        self.so_luc_chay = os.path.exists(sph.duong_so(KHO))
        if '--giu-thu' in cmd:
            self.giu_mau(self.ban_ma())
        elif '--mo-ban-thu' in cmd:
            with open(os.path.join(sph.cho_giu(KHO), 'Tram.exe'), 'rb') as f:
                self.dat_phieu(sph.doc_luot(KHO)[0]['ban'], exe=f.read())
            sph.ghi_so(KHO, hop_thu.ban_phat_hanh(self.d), 'mo')
        else:
            self.dat_phieu(self.ban_ma())

    def luot_so(self):
        return sph.doc_luot_may_chu(KHO)[0]

    def dang_thu(self):
        self.luot()
        sph.sua_luot(KHO, lambda d: dict(d, tt='dang-thu'))
        l = self.luot_so()
        return l['ban'], int(l['giu_luc'])


class LuotThuVong(_LuotThu, unittest.TestCase):
    """Lượt tự phát hành có bàn thử (SC-001, SC-005, FR-016, FR-028, FR-029, FR-032) và mo_ban_thu (CHK016, analyze I1)."""

    def test_co_ban_thu_dat_cho_ban_thu_truoc_khong_ban_nao_khac(self):
        ph = self.ph
        self.ban(An=62, Binh=62)                                               # An là bàn thử còn chạy bản cũ: ban_viec_bu phải bỏ qua An
        tep_cai = (bam_tep(ph.TEP_CAI), bam_tep(ph.SO_TEP_CAI))
        self.luot()
        cmd = self.goi[0][0]
        self.assertEqual(cmd[-2:], ['--tu-dong', '--giu-thu'])
        self.assertEqual(self.tt()['luot']['kq'], 'giu-xong')
        self.assertEqual(self.tt()['luot']['lan'], 0)
        l = self.luot_so()
        self.assertEqual((l['ban'], l['ban_thu'], l['tt'], l['commit']), (64, 'An', 'da-dat', SHA[:7]))
        self.assertEqual(hop_thu.phieu_cap_nhat(KHO, 'An'), {'phien_ban': 64, 'sha256': l['sha256']})
        self.assertEqual(hop_thu.bam_cap_nhat(KHO, 'An'), l['sha256'])
        self.assertEqual(hop_thu.ban_phat_hanh(self.d)['phien_ban'], 63)       # Chung còn bản 63
        self.assertEqual(len(self.tin), 1, self.tin)
        self.assertIn('bàn thử An', self.tin[0])
        self.assertIn('24 giờ', self.tin[0])
        self.assertEqual(self.de_y(), {})
        self.assertEqual(self.thuc, [1])
        self.assertEqual((bam_tep(ph.TEP_CAI), bam_tep(ph.SO_TEP_CAI)), tep_cai)
        khong_duong_dan(self, self.su() + self.tin)
        an = hop_thu.bam_cap_nhat(KHO, 'An')
        self.assertEqual(srv.ban_viec_bu(time.time() + 1000), ['Binh'])        # Binh nhận bản đang phát hành (63), không phải 64
        self.assertEqual(hop_thu.phieu_cap_nhat(KHO, 'Binh')['phien_ban'], 63)
        self.assertEqual(hop_thu.bam_cap_nhat(KHO, 'An'), an)                  # hộp thư bàn thử không bị đè bằng bản 63

    def test_b55_ban_thu_them_nhan_ngay_ban_dang_thu(self):
        c = srv.load_conf(srv.CONF_KHO)
        c['ban_thu_them'] = ['Binh', 'An', 'Khong-co']
        viet(srv.CONF_KHO, json.dumps(c, ensure_ascii=False))
        self.luot()
        l = self.luot_so()
        self.assertEqual((l['ban'], l['ban_thu']), (64, 'An'))                 # bàn thử chính không đổi
        self.assertIsNone(hop_thu.phieu_cap_nhat(KHO, 'Binh'))
        self.assertEqual(srv.ban_viec_bu(time.time()), ['Binh'])               # không chờ 24 giờ hay CHO_TU_CAP_NHAT
        self.assertEqual(hop_thu.phieu_cap_nhat(KHO, 'Binh'), {'phien_ban': 64, 'sha256': l['sha256']})
        self.assertEqual(hop_thu.bam_cap_nhat(KHO, 'Binh'), l['sha256'])
        self.assertFalse(os.path.exists(os.path.join(KHO, 'Nhan-vien', 'Khong-co')))
        self.assertEqual(srv.ban_viec_bu(time.time() + 1000), [])              # đã có đúng bản: không đặt lại, không đè bằng bản 63
        self.assertEqual(hop_thu.phieu_cap_nhat(KHO, 'Binh')['phien_ban'], 64)
        self.assertEqual(hop_thu.bam_cap_nhat(KHO, 'An'), l['sha256'])
        with open(os.path.join(sph.cho_giu(KHO), 'Tram.exe'), 'ab') as f:      # chỗ giữ lệch mã băm sổ: không đặt cho bàn thêm
            f.write(b'hong')
        shutil.rmtree(os.path.join(KHO, 'Nhan-vien', 'Binh', '_hop-thu', 'cap-nhat'))
        self.assertEqual(srv.ban_viec_bu(time.time()), [])
        self.assertIsNone(hop_thu.phieu_cap_nhat(KHO, 'Binh'))

    def test_khong_ban_thu_thi_phat_nhu_hom_nay(self):
        self.chon(None)
        self.assertEqual(self.ph.chon_ban_thu(), (None, 'Chưa có bàn thử: bản Bàn Việc mới tới mọi bàn cùng lúc.'))
        self.luot()
        self.assertNotIn('--giu-thu', self.goi[0][0])
        self.assertEqual(self.tt()['luot']['kq'], 'da-phat-hanh')
        self.assertEqual(self.luot_so(), {})
        self.assertIsNone(hop_thu.phieu_cap_nhat(KHO, 'An'))

    def test_khoa_sai_ten_thi_ban_thi_diem_va_canh_bao(self):
        self.chon('Khong-co-ban', ['Binh'])
        ten, cb = self.ph.chon_ban_thu()
        self.assertEqual(ten, 'Binh')
        self.assertIn('Binh', cb)
        self.assertNotIn('Khong-co-ban', cb)
        self.luot()
        self.assertEqual(self.luot_so()['ban_thu'], 'Binh')

    def test_cung_ban_khong_dung_lai_ke_ca_khi_da_thoi(self):
        self.luot()
        self.luot()
        self.assertEqual(len(self.goi), 1)
        self.assertEqual(self.tt()['luot']['lan'], 0)
        sph.sua_luot(KHO, lambda d: dict(d, tt='thoi', ly_do='lenh-thoi'))
        self.luot()
        self.assertEqual(len(self.goi), 1)

    def test_ban_moi_hon_thi_thay_luot_va_danh_thuc_phong(self):
        self.luot()
        viet(self.tram_py, 'PHIEN_BAN = 65\n')
        self.luot()
        self.assertEqual(len(self.goi), 2)
        l = self.luot_so()
        self.assertEqual((l['ban'], l['tt']), (65, 'da-dat'))
        self.assertTrue(any('mã 64' in t and '65' in t for t in self.su()), self.su())
        self.assertGreaterEqual(len(self.thuc), 2)

    def test_so_rieng_vang_thi_nhan_lan_dau_truoc_tien_trinh_con(self):
        for t in os.listdir(os.path.dirname(sph.duong_so(KHO))):
            if t.startswith('ban-dang-phat.json'):
                os.remove(os.path.join(os.path.dirname(sph.duong_so(KHO)), t))
        self.luot()
        self.assertTrue(self.so_luc_chay)
        so = sph.doc_so(KHO)[0]
        self.assertEqual((so['phien_ban'], so['nguon']), (63, 'nhan-lan-dau'))
        self.assertTrue(any('lần đầu' in t for t in self.su()), self.su())

    def test_ban_vua_dat_lech_bam_thi_dung_bam(self):
        with mock.patch.object(hop_thu, 'bam_cap_nhat', lambda k, n: 'e' * 64):
            self.luot()
        l = self.luot_so()
        self.assertEqual((l['tt'], l['ly_do']), ('dung-bam', 'giu-lech'))

    def test_so_luot_hong_khong_dat_gi_khong_tao_luot(self):
        os.makedirs(os.path.dirname(sph.duong_luot(KHO)), exist_ok=True)
        viet(sph.duong_luot(KHO), '{hong')
        truoc = self.bam_cho_phat()
        self.luot()
        self.assertEqual(self.goi, [])
        self.assertEqual(self.bam_cho_phat(), truoc)
        self.assertEqual(sph.doc_luot_may_chu(KHO)[1], 'hong')
        self.assertIsNone(hop_thu.phieu_cap_nhat(KHO, 'An'))

    def test_khoi_dong_lai_o_bon_diem(self):
        self.luot()
        for tt in ('giu', 'dang-thu', 'dung-loi'):
            sph.sua_luot(KHO, lambda d, tt=tt: dict(d, tt=tt))
            self.ph.nap()                                                      # máy chủ mới: chỉ còn các sổ trên đĩa
            self.luot()
            self.assertEqual(len(self.goi), 1, tt)
            self.assertEqual(self.luot_so()['tt'], tt)
        sph.sua_luot(KHO, lambda d: dict(d, tt='dang-mo', ly_do='tu-mo'))
        self.luot()
        self.assertEqual(len(self.goi), 1)
        with open(os.path.join(sph.cho_giu(KHO), 'Tram.exe'), 'rb') as f:   # tiến trình con đã đặt bản 64 vào Chung rồi chết trước khi ghi sổ riêng
            self.dat_phieu(64, exe=f.read())
        self.assertEqual(sph.doi_chieu_dang_mo(KHO), 'da-mo')
        so = sph.doc_so(KHO)[0]
        self.assertEqual((so['phien_ban'], so['nguon']), (64, 'mo'))
        self.assertEqual(self.luot_so()['tt'], 'da-mo')

    def test_ban_viec_bu_chi_chep_khi_so_rieng_khop(self):
        self.ban(Binh=62)
        sau = time.time() + 1000
        sph.ghi_so(KHO, dict(hop_thu.ban_phat_hanh(self.d), sha256='e' * 64), 'phat-tay')
        self.assertEqual(srv.ban_viec_bu(sau), [])
        os.remove(sph.duong_so(KHO) + '.bak')
        viet(sph.duong_so(KHO), '{hong')
        self.assertEqual(srv.ban_viec_bu(sau), [])
        self.assertIsNone(hop_thu.phieu_cap_nhat(KHO, 'Binh'))
        don_nhat_ky()
        sph.ghi_so(KHO, hop_thu.ban_phat_hanh(self.d), 'phat-tay')
        self.assertEqual(srv.ban_viec_bu(sau), ['Binh'])

    def test_mo_ban_thu_dat_chung_roi_ghi_da_mo(self):
        ban, g = self.dang_thu()
        n = len(self.goi)
        r = self.ph.mo_ban_thu(ban, g, 'lenh-mo')
        self.assertIn('msg', r)
        self.assertEqual(self.goi[n][0][-2:], ['--tu-dong', '--mo-ban-thu'])
        l = self.luot_so()
        self.assertEqual((l['tt'], l['ly_do']), ('da-mo', 'lenh-mo'))
        p = hop_thu.ban_phat_hanh(self.d)
        self.assertEqual((p['phien_ban'], p['sha256'], bam_tep(os.path.join(self.d, 'Tram.exe'))), (64, l['sha256'], l['sha256']))
        self.assertEqual(sph.doc_so(KHO)[0]['nguon'], 'mo')
        self.assertFalse(sph._MO['tai_cho'])
        self.assertTrue(mc.cap_nhat.updating.acquire(blocking=False))
        mc.cap_nhat.updating.release()
        khong_duong_dan(self, self.su() + self.tin + [r['msg']])

    def test_mo_ma_16_thi_da_mo_tep_cai_hong(self):
        ban, g = self.dang_thu()
        self.ma_thoat = 16
        self.ph.mo_ban_thu(ban, g, 'tu-mo')
        l = self.luot_so()
        self.assertEqual((l['tt'], l['ly_do']), ('da-mo', 'mo-tep-cai-hong'))

    def test_mo_ma_19_thi_dung_bam_chung_khong_doi(self):
        ban, g = self.dang_thu()
        truoc = self.bam_cho_phat()
        self.ma_thoat, self.hanh = 19, (lambda: None)
        self.ph.mo_ban_thu(ban, g, 'lenh-mo')
        l = self.luot_so()
        self.assertEqual((l['tt'], l['ly_do']), ('dung-bam', 'mo-hong'))
        self.assertEqual(self.bam_cho_phat(), truoc)
        self.assertFalse(sph._MO['tai_cho'])

    def test_mo_khi_ma_da_len_ban_moi_hon_thi_khong_chay(self):
        ban, g = self.dang_thu()
        self.cau_hinh('0')                                                     # tự phát hành tắt: mã lên 65 mà chưa có lượt 65
        viet(self.tram_py, 'PHIEN_BAN = 65\n')
        n, truoc = len(self.goi), self.bam_cho_phat()
        r = self.ph.mo_ban_thu(ban, g, 'lenh-mo')
        self.assertIn('bản cũ (mã 65)', r['error'])
        self.assertTrue(r.get('hoi_ngay'))
        self.assertEqual(len(self.goi), n)
        self.assertEqual(self.bam_cho_phat(), truoc)
        l = self.luot_so()
        self.assertEqual((l['tt'], l['ly_do']), ('thay-bang-ban-moi', 'ban-moi-hon'))

    def test_mo_ma_luot_cu_bi_tu_choi(self):
        ban, g = self.dang_thu()
        n, ev = len(self.goi), len(self.su())
        r = self.ph.mo_ban_thu(ban, g + 1, 'lenh-mo')
        self.assertIn('không còn', r['error'])
        self.assertEqual(len(self.goi), n)
        self.assertEqual(self.luot_so()['tt'], 'dang-thu')
        self.assertEqual(len(self.su()), ev + 1)

    def test_mo_khi_khoa_cap_nhat_ban_thi_thu_lai_sau(self):
        ban, g = self.dang_thu()
        n = len(self.goi)
        self.assertTrue(mc.cap_nhat.updating.acquire(blocking=False))
        try:
            r = self.ph.mo_ban_thu(ban, g, 'tu-mo')
        finally:
            mc.cap_nhat.updating.release()
        self.assertEqual(r['error'], 'Máy chủ đang cập nhật, phát hành hay sao lưu; thử lại sau ít phút.')
        self.assertEqual((len(self.goi), self.luot_so()['tt']), (n, 'dang-thu'))

    def test_giu_thu_ma_18_va_cho_giu_lech(self):
        self.ma_thoat, self.hanh = 18, (lambda: None)
        self.luot()
        self.assertEqual((self.tt()['luot']['kq'], self.tt()['luot']['lan']), ('giu-hong', 1))
        self.assertEqual(self.luot_so(), {})
        viet(self.tram_py, 'PHIEN_BAN = 65\n')
        self.ma_thoat, self.hanh = 0, (lambda: self.giu_mau(65, sai=True))
        self.luot()
        self.assertEqual(self.tt()['luot']['kq'], 'giu-lech')
        self.assertEqual(self.luot_so(), {})
        self.assertIsNone(hop_thu.phieu_cap_nhat(KHO, 'An'))
        self.assertEqual(self.de_y()['tu-phat-hanh-giu-lech']['muc'], mien.CAO)


class PhatHanhBanThu(unittest.TestCase):
    """cong-cu/phat-hanh.py --giu-thu, --mo-ban-thu (contracts/phat-hanh-thu.md mục 1), sổ riêng do phat() ghi. Cùng khung bản giả với
    PhatHanhTuDong: không dựng, không thử, không rclone, không tệp cài thật."""
    setUp = PhatHanhTuDong.setUp
    chay = PhatHanhTuDong.chay
    con_nguyen = PhatHanhTuDong.con_nguyen

    def chay_tay(self, *them):
        import contextlib
        sys.argv = ['phat-hanh.py', '--kho', self.kho] + list(them)
        with contextlib.redirect_stdout(io.StringIO()):
            return self.ph.main()

    def giu_mau(self, ban=64):
        d = sph.cho_giu(self.kho)
        os.makedirs(d, exist_ok=True)
        self.giu = os.path.join(d, 'Tram.exe')
        viet(self.giu, 'exe bản %d giữ để thử' % ban)
        viet(os.path.join(d, 'phien-ban.json'), json.dumps({'sha256': bam_tep(self.giu), 'size': os.path.getsize(self.giu), 'luc': 1.0,
                                                            'phien_ban': ban, 'thay_doi': {}}))

    def luot_mo(self, **kw):
        l = mien.luot_thu_moi(64, 'abcdef1', bam_tep(self.giu), os.path.getsize(self.giu), 'An', 1000.0)
        l.update(dict({'tt': 'dang-mo', 'ly_do': 'lenh-mo'}, **kw))
        os.makedirs(os.path.dirname(sph.duong_luot(self.kho)), exist_ok=True)
        viet(sph.duong_luot(self.kho), json.dumps(l))
        return bam_tep(sph.duong_luot(self.kho))

    def test_rang_buoc_co_thi_2(self):
        for them in (('--giu-thu',), ('--mo-ban-thu',)):
            self.assertEqual(self.chay_tay(*them), 2, them)
        for them in (('--giu-thu', '--mo-ban-thu'), ('--giu-thu', '--chi-tep-cai'), ('--mo-ban-thu', '--chi-tep-cai'),
                     ('--giu-thu', '--khong-thu'), ('--mo-ban-thu', '--dat-ngay', 'An')):
            self.assertEqual(self.chay(*them), 2, them)
        self.assertEqual(self.goi, [])
        self.con_nguyen()

    def test_giu_thu_chep_vao_cho_giu_khong_dung_chung(self):
        self.assertEqual(self.chay('--giu-thu'), 0, self.ra)
        g = os.path.join(sph.cho_giu(self.kho), 'Tram.exe')
        self.assertEqual(bam_tep(g), bam_tep(self.exe))
        p = sph.doc_giu(self.kho)
        self.assertEqual((p['phien_ban'], p['sha256']), (64, bam_tep(self.exe)))
        self.con_nguyen()
        self.assertIn('thu', self.goi)
        self.assertNotIn('goi', self.goi)                                      # tệp cài cho máy mới không đổi
        self.assertIn(('goi', 'Cai-Ban-Viec-thu.exe'), self.goi)               # B48: tệp cài riêng cho bàn thử cài lần đầu qua link
        self.assertNotIn('rclone', self.goi)
        self.assertFalse(os.path.exists(sph.duong_so(self.kho)))

    def test_giu_thu_hong_thi_18(self):
        with mock.patch.object(sph, 'giu', side_effect=OSError('o day')):
            self.assertEqual(self.chay('--giu-thu'), 18)
        with mock.patch.object(sph, 'giu', side_effect=ValueError('lech')):
            self.assertEqual(self.chay('--giu-thu'), 18)
        self.con_nguyen()
        self.assertNotIn('goi', self.goi)

    def test_mo_ban_thu_dat_chung_ghi_so_rieng_khong_ghi_so_luot(self):
        self.giu_mau()
        bam_luot = self.luot_mo()
        self.assertEqual(self.chay('--mo-ban-thu'), 0, self.ra)
        p = hop_thu.ban_phat_hanh(self.d)
        self.assertEqual((p['phien_ban'], p['sha256']), (64, bam_tep(self.giu)))
        so = sph.doc_so(self.kho)[0]
        self.assertEqual((so['phien_ban'], so['sha256'], so['nguon']), (64, bam_tep(self.giu), 'mo'))
        self.assertEqual(self.goi.count('goi'), 1)
        self.assertFalse({'dung', 'thu'} & set(self.goi))
        self.assertEqual(bam_tep(sph.duong_luot(self.kho)), bam_luot)
        self.assertFalse(os.path.exists(sph.duong_luot(self.kho) + '.bak'))

    def test_mo_ban_thu_19_khi_khong_du_dieu_kien_chung_khong_doi(self):
        self.giu_mau()
        tram.PHIEN_BAN = 65                                                    # mã trên đĩa đã lên bản khác lượt (analyze I1)
        self.luot_mo()
        self.assertEqual(self.chay('--mo-ban-thu'), 19)
        tram.PHIEN_BAN = 64
        for sua in ({'tt': 'dang-thu'}, {'sha256': 'e' * 64}, {'ban': 63}):
            self.luot_mo(**sua)
            self.assertEqual(self.chay('--mo-ban-thu'), 19, sua)
        bam_luot = self.luot_mo()
        viet(os.path.join(sph.cho_giu(self.kho), 'phien-ban.json'), json.dumps({'sha256': bam_tep(self.giu), 'size': os.path.getsize(self.giu),
                                                                                'luc': 1.0, 'phien_ban': 65}))
        self.assertEqual(self.chay('--mo-ban-thu'), 19)                        # phiếu chỗ giữ khác bản lượt
        viet(sph.duong_luot(self.kho), '{hong')
        self.assertEqual(self.chay('--mo-ban-thu'), 19)                        # sổ hỏng: không lấy .bak, không ghi gì
        self.assertEqual(sorted(t for t in os.listdir(os.path.dirname(sph.duong_luot(self.kho))) if t.startswith('luot-thu')), ['luot-thu.json'])
        self.giu_mau()
        self.luot_mo()
        os.remove(self.giu)
        self.assertEqual(self.chay('--mo-ban-thu'), 19)                        # chỗ giữ vắng
        self.assertNotEqual(bam_luot, None)
        self.con_nguyen()
        self.assertNotIn('goi', self.goi)
        self.assertFalse(os.path.exists(sph.duong_so(self.kho)))

    def test_phat_ghi_phieu_roi_so_rieng(self):
        thay = []
        that = sph.ghi_so

        def ghi_so(kho, ph, nguon):
            thay.append((hop_thu.ban_phat_hanh(self.d)['phien_ban'], nguon))   # phiếu Chung đã là bản mới lúc ghi sổ
            that(kho, ph, nguon)
        with mock.patch.object(sph, 'ghi_so', ghi_so):
            self.assertEqual(self.chay_tay(), 0)
            self.assertEqual(self.chay(), 10)                                  # cùng bản: không làm gì
        self.assertEqual(thay, [(64, 'phat-tay')])
        so = sph.doc_so(self.kho)[0]
        self.assertEqual((so['phien_ban'], so['sha256']), (64, bam_tep(os.path.join(self.d, 'Tram.exe'))))

    def test_tu_dong_khong_ban_thu_ghi_so_nguon_tu_dong(self):
        self.assertEqual(self.chay(), 0, self.ra)
        self.assertEqual(sph.doc_so(self.kho)[0]['nguon'], 'tu-dong')


_CHAY_THAT = r'''# -*- coding: utf-8 -*-
import importlib.util, os, sys
goc_repo, tam, ghi, hong = sys.argv[1:5]
argv = sys.argv[5:]
if '--kho' not in argv:
    sys.exit(97)
kho = os.path.abspath(argv[argv.index('--kho') + 1])
if os.path.commonpath([kho, os.path.abspath(tam)]) != os.path.abspath(tam):
    sys.exit(97)
spec = importlib.util.spec_from_file_location('phat_hanh_duong_that', os.path.join(goc_repo, 'cong-cu', 'phat-hanh.py'))
ph = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ph)


def goi(exe, ten='Cai-Ban-Viec.exe'):
    with open(ghi, 'a') as f:
        f.write('goi\n')
    if hong == '1':
        raise RuntimeError('ban gia hong')


def rclone(k):
    with open(ghi, 'a') as f:
        f.write('rclone\n')


ph.goi_tai_ve, ph.dat_rclone = goi, rclone
sys.argv = ['phat-hanh.py'] + argv
sys.exit(ph.main())
'''


class PhatHanhDuongThat(unittest.TestCase):
    """Bài ĐƯỜNG THẬT (CHK025, research R12d): một tiến trình Python mới nạp cong-cu/phat-hanh.py, chỉ thay goi_tai_ve và dat_rclone, rồi
    gọi main() với --kho là thư mục tạm của bài (tệp chạy dừng mã 97 khi thiếu --kho hay --kho ra ngoài thư mục tạm)."""

    def setUp(self):
        import subprocess
        self.sp = subprocess
        self.goc = tempfile.mkdtemp(dir=TMP)
        self.kho = os.path.join(self.goc, 'Kho')
        with open(os.path.join(GOC, 'tram', 'tram.py'), encoding='utf-8') as f:
            self.n = mien.phien_ban_trong_ma(f.read())                         # bản trong mã trên đĩa (tiến trình mới đọc đúng tệp này)
        self.d = os.path.join(self.kho, 'Chung', 'Claude', 'tram')
        os.makedirs(self.d)
        viet(os.path.join(self.d, 'Tram.exe'), 'exe bản cũ')
        viet(os.path.join(self.d, 'phien-ban.json'), json.dumps({'sha256': bam_tep(os.path.join(self.d, 'Tram.exe')), 'luc': 1.0,
                                                                 'size': os.path.getsize(os.path.join(self.d, 'Tram.exe')), 'phien_ban': self.n - 1}))
        g = sph.cho_giu(self.kho)
        os.makedirs(g)
        self.giu = os.path.join(g, 'Tram.exe')
        viet(self.giu, 'exe bản %d giữ để thử' % self.n)
        viet(os.path.join(g, 'phien-ban.json'), json.dumps({'sha256': bam_tep(self.giu), 'size': os.path.getsize(self.giu), 'luc': 1.0,
                                                            'phien_ban': self.n, 'thay_doi': {}}))
        l = mien.luot_thu_moi(self.n, 'abcdef1', bam_tep(self.giu), os.path.getsize(self.giu), 'An', 1000.0)
        l.update(tt='dang-mo', ly_do='tu-mo')
        os.makedirs(os.path.dirname(sph.duong_luot(self.kho)))
        viet(sph.duong_luot(self.kho), json.dumps(l))
        self.bam_luot = bam_tep(sph.duong_luot(self.kho))
        self.chay_py, self.ghi = os.path.join(self.goc, 'chay_that.py'), os.path.join(self.goc, 'goi.txt')
        viet(self.chay_py, _CHAY_THAT)

    def chay(self, hong='0', argv=None):
        argv = ['--kho', self.kho, '--tu-dong', '--mo-ban-thu'] if argv is None else argv
        r = self.sp.run([sys.executable, self.chay_py, GOC, self.goc, self.ghi, hong] + argv, capture_output=True, timeout=120,
                        env=dict(os.environ, PYTHONIOENCODING='utf-8'), stdin=self.sp.DEVNULL)
        self.ra = (r.stdout + r.stderr).decode('utf-8', 'replace')
        return r.returncode

    def goi(self):
        if not os.path.exists(self.ghi):
            return []
        with open(self.ghi, encoding='utf-8') as f:
            return f.read().split()

    def test_mo_ban_thu_qua_tien_trinh_moi_ma_0(self):
        self.assertEqual(self.chay(), 0, self.ra)
        p = hop_thu.ban_phat_hanh(self.d)
        self.assertEqual((p['phien_ban'], p['sha256']), (self.n, bam_tep(self.giu)))
        self.assertEqual(bam_tep(os.path.join(self.d, 'Tram.exe')), bam_tep(self.giu))
        so = sph.doc_so(self.kho)[0]
        self.assertEqual((so['phien_ban'], so['nguon']), (self.n, 'mo'))
        self.assertEqual(self.goi().count('goi'), 1)
        self.assertEqual(bam_tep(sph.duong_luot(self.kho)), self.bam_luot)

    def test_tep_cai_hong_thi_16_ban_van_vao_chung(self):
        self.assertEqual(self.chay(hong='1'), 16, self.ra)
        self.assertEqual(hop_thu.ban_phat_hanh(self.d)['phien_ban'], self.n)
        self.assertEqual(bam_tep(sph.duong_luot(self.kho)), self.bam_luot)

    def test_tep_chay_tu_choi_kho_ngoai_thu_muc_tam(self):
        self.assertEqual(self.chay(argv=['--tu-dong', '--mo-ban-thu']), 97)
        self.assertEqual(self.chay(argv=['--kho', os.path.join(TMP, 'khac'), '--tu-dong', '--mo-ban-thu']), 97)
        self.assertEqual(self.goi(), [])
        self.assertEqual(hop_thu.ban_phat_hanh(self.d)['phien_ban'], self.n - 1)


class _PhongKhung(_LuotThu):
    """Khung _LuotThu cho phòng ban-thu: phòng dựng bằng hàm tiêm thật (thay được từng hàm), may-nay.json giả của bàn thử, trạng thái
    phòng đặt vào phong_tt để đường Cần để ý của máy chủ (bao_cao.attention) đọc như khi chạy thật."""

    def setUp(self):
        super().setUp()
        cu = mc.phong.phong_tt.get('ban-thu')
        self.addCleanup(mc.phong.phong_tt.__setitem__, 'ban-thu', cu)

    def bao(self, tt):
        """Mục Cần để ý của phòng ban-thu theo đúng đường báo của bao_cao.auto_loop (attention trên bản chép của snap): {chữ: mục}."""
        with srv.lock:
            mc.phong.phong_tt['ban-thu'] = tt
            s0 = json.loads(json.dumps(srv.snap))
        return {w['text']: w for w in mc.bao_cao.attention(s0) if w['ma'].startswith('ban-thu')}

    def phong(self, **doi):
        return mc.phong.ban_thu_moi(**doi)

    def may_nay(self, ban, now, van_de=(), ten='An'):
        d = os.path.join(KHO, 'Nhan-vien', ten, '_hop-thu')
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, 'may-nay.json')
        if not os.path.exists(p):
            self.addCleanup(lambda: os.path.exists(p) and os.remove(p))
        viet(p, json.dumps({'may': 'MAY-' + ten, 'phien_ban': ban, 'thay': True, 'van_de': [{'ma': m, 'so': 1} for m in van_de]}))
        os.utime(p, (now, now))

    def chay_on(self, p, tt, t0, buoc=300, n=288):
        for i in range(1, n + 1):
            now = t0 + buoc * i
            self.may_nay(64, now)
            tt = p.kiem(tt, now)
        return tt, now


class PhongBanThu(_PhongKhung, unittest.TestCase):
    """Phòng ban-thu (phong/ban_thu.py, contracts/phat-hanh-thu.md mục 2), phần US2: quan sát bàn thử, cộng giờ ổn, tự mở khi đủ 24 giờ
    (SC-004). Đồng hồ giả: kiem/hen/lam gọi thẳng với now của bài; may-nay.json của bàn thử đặt giờ sửa theo now đó."""

    def test_phong_dang_ky_dung_khuon(self):
        p = next(x for x in mc.phong.PHONG if x.ma == 'ban-thu')
        self.assertEqual((p.ten, p.nhip, p.noi), ('Phát hành thử', 300, 'brain'))
        self.assertLessEqual(len(mc.phong.PHONG), phong.TOI_DA)
        self.assertEqual(sorted(p.dau()), sorted(['ban', 'g', 'ban_thu', 'tt', 'ly_do', 'con_giay', 'qua_72', 'ma_loi', 'so', 'so_luot',
                                                  'canh_bao_ban_thu', 'tu_mo_bat', 'tep_cai_lech', 'cho_mo', 'thu_truoc']))

    def test_du_24_gio_on_thi_tu_mo_mot_thong_bao_roi_bu_cho_ban_khac(self):
        p = self.phong()
        self.luot()
        t0 = time.time()
        self.may_nay(64, t0)
        tt = p.kiem(None, t0)
        self.assertEqual((tt['tt'], tt['ban'], tt['ban_thu'], tt['con_giay']), ('dang-thu', 64, 'An', mien.THU_GIAY))
        tt, now = self.chay_on(p, tt, t0, n=287)
        self.assertEqual(tt['con_giay'], 300)
        self.assertEqual(p.hen(tt, now), [])
        tt, now = self.chay_on(p, tt, now, n=1)
        self.assertEqual((tt['con_giay'], tt['tu_mo_bat']), (0, True))
        self.assertEqual(p.hen(tt, now), ['tu-mo'])
        n0 = len(self.tin)
        self.assertIn('msg', p.lam('tu-mo', tt))
        tt = p.kiem(tt, now + 1)
        self.assertEqual((tt['tt'], tt['ly_do']), ('da-mo', 'tu-mo'))
        moi = self.tin[n0:]
        self.assertEqual(len(moi), 1, moi)
        self.assertIn('bản cũ (mã 64)', moi[0])
        self.assertEqual(len(self.tin[n0:]), len(moi))
        p.kiem(tt, now + 2)
        self.assertEqual(len(self.tin), n0 + 1)                                # không báo lại
        ph = hop_thu.ban_phat_hanh(self.d)
        self.assertEqual((ph['phien_ban'], ph['sha256']), (64, self.luot_so()['sha256']))
        self.assertEqual(sph.doc_so(KHO)[0]['sha256'], ph['sha256'])
        self.assertFalse(self.ph._tep_cai_lech(ph))                           # tệp cài cho máy mới đã làm lại theo bản 64
        self.assertEqual(srv.ban_viec_bu(time.time() + 1000), ['Binh'])
        self.assertEqual(hop_thu.phieu_cap_nhat(KHO, 'Binh')['phien_ban'], 64)

    def test_tu_phat_hanh_tat_thi_dem_ma_khong_mo(self):
        p = self.phong()
        self.luot()
        self.cau_hinh('0')
        t0 = time.time()
        self.may_nay(64, t0)
        tt, now = self.chay_on(p, p.kiem(None, t0), t0)
        self.assertEqual((tt['con_giay'], tt['tu_mo_bat']), (0, False))
        self.assertEqual(p.hen(tt, now), [])
        self.cau_hinh(None)
        tt, now = self.chay_on(p, tt, now, n=1)
        self.assertEqual(p.hen(tt, now), ['tu-mo'])

    def test_ban_thu_quay_ve_thi_phong_dung_cho_lenh(self):
        """B27-2 (FR-021): quan sát đọc quay_ve của bàn thử (cách còn mới) thành qs.quay_ve_tu; lượt dừng, một mục Cần để ý của lượt."""
        p = self.phong()
        self.luot()
        t0 = time.time()
        self.may_nay(64, t0)
        tt = p.kiem(None, t0)
        self.assertEqual(tt['tt'], 'dang-thu')
        d = os.path.join(KHO, 'Nhan-vien', 'An', '_hop-thu', 'may-nay.json')
        viet(d, json.dumps({'may': 'MAY-An', 'phien_ban': 63, 'thay': True, 'van_de': [], 'quay_ve': {'tu': 64, 've': 63, 'luc': int(t0) + 200}}))
        os.utime(d, (t0 + 300, t0 + 300))
        tt = p.kiem(tt, t0 + 300)
        self.assertEqual((tt['tt'], tt['ly_do'], tt['ma_loi']), ('dung-loi', 'ban-thu-quay-ve', []))
        W = self.bao(tt)
        self.assertEqual([w['ma'] for w in W.values()], ['ban-thu-luot'])
        self.assertIn('bàn thử quay về bản cũ', next(iter(W)))
        self.assertEqual(p.hen(tt, t0 + 300), [])

    def test_khoa_ban_thi_thu_lai_lan_sau_dong_ho_con(self):
        p = self.phong()
        self.luot()
        t0 = time.time()
        self.may_nay(64, t0)
        tt, now = self.chay_on(p, p.kiem(None, t0), t0)
        self.assertTrue(mc.cap_nhat.updating.acquire(blocking=False))
        try:
            self.assertIn('error', p.lam('tu-mo', tt))
        finally:
            mc.cap_nhat.updating.release()
        with mock.patch.object(mc.sao_luu.THU_KHO, 'ban', lambda: True):      # phòng Sao Lưu đang chép
            self.assertIn('error', p.lam('tu-mo', tt))
        self.assertEqual(self.luot_so()['tt'], 'dang-thu')
        tt, now = self.chay_on(p, tt, now, n=1)
        self.assertEqual((tt['tt'], tt['con_giay']), ('dang-thu', 0))
        self.assertEqual(p.hen(tt, now), ['tu-mo'])

    def test_kiem_luc_dang_mo_tai_cho_khong_doi(self):
        p = self.phong()
        self.luot()
        p.kiem(None, time.time())
        sph.sua_luot(KHO, lambda d: dict(d, tt='dang-mo', ly_do='lenh-mo'))
        sph._MO['tai_cho'] = True
        truoc = bam_tep(sph.duong_luot(KHO))
        tt = p.kiem(None, time.time())
        self.assertEqual(tt['tt'], 'dang-mo')
        self.assertEqual(bam_tep(sph.duong_luot(KHO)), truoc)

    def test_so_rieng_vang_phieu_khop_thi_nhan_lan_dau(self):
        don_nhat_ky()
        tt = self.phong().kiem(None, time.time())
        self.assertEqual(tt['so'], 'nhan-lan-dau')
        self.assertEqual(sph.doc_so(KHO)[0]['nguon'], 'nhan-lan-dau')
        lan_dau = [t for t in self.su() if 'lần đầu' in t]
        self.assertEqual(len(lan_dau), 1, self.su())                            # FR-021: nhận qua phòng cũng để lại đúng một dòng nhật ký
        self.assertIn(mien.ban_chu(sph.doc_so(KHO)[0]['phien_ban']) + ' ', lan_dau[0])
        self.assertEqual(self.phong().kiem(None, time.time())['so'], 'khop')
        self.assertEqual(len([t for t in self.su() if 'lần đầu' in t]), 1)    # lần sau đã khớp: không ghi thêm

    def test_doi_chieu_dang_mo_mot_lan_sau_khoi_dong(self):
        self.luot()
        sph.sua_luot(KHO, lambda d: dict(d, tt='dang-mo', ly_do='tu-mo'))
        with open(os.path.join(sph.cho_giu(KHO), 'Tram.exe'), 'rb') as f:
            self.dat_phieu(64, exe=f.read())
        lan = []
        p = self.phong(doi_chieu=lambda: lan.append(1) or sph.doi_chieu_dang_mo(KHO))
        n0 = len(self.tin)
        tt = p.kiem(None, time.time())
        tt = p.kiem(tt, time.time())
        self.assertEqual(lan, [1])
        self.assertEqual(tt['tt'], 'da-mo')
        self.assertEqual(len(self.tin), n0 + 1)


class PhongBanThuCanDeY(_PhongKhung, unittest.TestCase):
    """Phòng ban-thu, phần US3: dừng khi bàn thử báo lỗi hay chưa lên bản mới; mục Cần để ý qua đúng đường báo của máy chủ và dòng
    nhật ký (SC-003, FR-010 đến FR-013, contracts/phat-hanh-thu.md mục 2 bảng mức và nút)."""

    def dang_thu_phong(self):
        p = self.phong()
        self.luot()
        t0 = time.time()
        self.may_nay(64, t0)
        tt = p.kiem(None, t0)
        self.assertEqual(tt['tt'], 'dang-thu')
        return p, tt, t0

    def mot_muc(self, W):
        self.assertEqual(len(W), 1, W)
        return next(iter(W.values()))

    def test_ban_thu_bao_loi_thi_dung_mot_muc_cao_bao_mot_lan_khong_ban_nao_khac(self):
        p, tt, t0 = self.dang_thu_phong()
        self.assertEqual(self.bao(tt), {})
        n0 = len(self.tin)
        self.may_nay(64, t0 + 300, van_de=('o-day',))
        tt2 = p.kiem(tt, t0 + 300)
        self.assertEqual((tt2['tt'], tt2['ly_do'], tt2['ma_loi']), ('dung-loi', 'ban-thu-bao-loi', ['o-day']))
        W = self.bao(tt2)
        w = self.mot_muc(W)
        self.assertEqual((w['muc'], w['nut'], w['do']['lenh']), (mien.CAO, 'Thôi bản này', 'thoi-64-%d' % tt2['g']))
        self.assertIn('bản cũ (mã 64)', w['text'])
        self.may_nay(64, t0 + 600, van_de=('o-day',))
        tt3 = p.kiem(tt2, t0 + 600)
        self.assertEqual(set(self.bao(tt3)), set(W))                            # chữ mục không đổi: vòng báo không báo lần hai
        self.assertEqual(len(self.tin), n0)                                     # dừng không đi qua nhan
        self.assertEqual(p.hen(tt3, t0 + 600), [])
        self.assertEqual(hop_thu.ban_phat_hanh(self.d)['phien_ban'], 63)
        self.ban(An=64, Binh=62)
        srv.ban_viec_bu(time.time() + 1000)
        self.assertEqual(hop_thu.phieu_cap_nhat(KHO, 'Binh')['phien_ban'], 63)  # bàn khác nhận bản đang phát hành, không phải 64

    def test_dung_loi_het_loi_van_khong_tu_mo(self):
        p, tt, t0 = self.dang_thu_phong()
        self.may_nay(64, t0 + 300, van_de=('o-day',))
        tt, now = self.chay_on(p, p.kiem(tt, t0 + 300), t0 + 300)
        self.assertEqual((tt['tt'], tt['con_giay']), ('dung-loi', mien.THU_GIAY))
        self.assertEqual(p.hen(tt, now), [])

    def test_hai_gio_van_ban_cu_thi_dung_tam_khong_nut_roi_len_ban_moi_thi_het(self):
        p = self.phong()
        self.luot()
        t0, tt = time.time(), None
        for i in range(26):
            self.may_nay(63, t0 + 300 * i)
            tt = p.kiem(tt, t0 + 300 * i)
        self.assertEqual((tt['tt'], tt['ly_do']), ('dung-chua-len', 'chua-len'))
        w = self.mot_muc(self.bao(tt))
        self.assertEqual((w['muc'], w['do']), (mien.VUA, None))
        self.may_nay(64, t0 + 300 * 26)
        tt = p.kiem(tt, t0 + 300 * 26)
        self.assertEqual((tt['tt'], tt['con_giay']), ('dang-thu', mien.THU_GIAY))
        self.assertEqual(self.bao(tt), {})

    def test_mo_ma_16_mot_muc_vua_tu_het_khi_tep_cai_lam_lai(self):
        p = self.phong()
        ban, g = self.dang_thu()
        tt = p.kiem(None, time.time())
        self.so_theo_phieu, self.ma_thoat = False, 16
        n0 = len(self.tin)
        self.assertIn('msg', self.ph.mo_ban_thu(ban, g, 'lenh-mo'))
        tt = p.kiem(tt, time.time())
        self.assertEqual((tt['tt'], tt['ly_do'], tt['tep_cai_lech']), ('da-mo', 'mo-tep-cai-hong', True))
        self.assertEqual(len(self.tin), n0 + 1)                                 # vẫn đúng một thông báo "đã mở"
        self.assertIn('tệp cài', self.tin[-1].lower())
        self.assertEqual(self.mot_muc(self.bao(tt))['muc'], mien.VUA)
        self.dat_tep_cai()
        tt = p.kiem(tt, time.time())
        self.assertFalse(tt['tep_cai_lech'])
        self.assertEqual(self.bao(tt), {})
        self.assertEqual(len(self.tin), n0 + 1)

    def test_qua_72_gio_muc_vua_ke_ca_ket_giu(self):
        p = self.phong(dat_lai=lambda: 'loi')
        self.luot()
        sph.sua_luot(KHO, lambda d: dict(d, tt='giu', dat_luc=None, giu_luc=d['giu_luc'] - mien.HOI_GIAY - 60))
        tt = p.kiem(None, time.time())
        self.assertEqual((tt['tt'], tt['qua_72']), ('giu', True))
        w = self.mot_muc(self.bao(tt))
        self.assertEqual((w['muc'], w['nut']), (mien.VUA, 'Thôi bản này'))
        self.assertIn('chưa đặt được bản cũ (mã 64)', w['text'])
        self.assertIn('chưa đặt được', mien.luot_thu_the(tt, p.ten)['text'])
        sph.sua_luot(KHO, lambda d: dict(d, tt='dang-thu'))
        tt = p.kiem(tt, time.time())
        w = self.mot_muc(self.bao(tt))
        self.assertEqual((w['muc'], w['nut'], w['do']['lenh']), (mien.VUA, 'Mở cho mọi bàn ngay', 'mo-64-%d' % tt['g']))

    def test_su_kien_mot_dong_moi_lan_doi(self):
        p = self.phong()
        tt0 = p.kiem(None, time.time())
        self.luot()
        t0 = time.time()
        tt1 = p.kiem(tt0, t0)
        self.may_nay(64, t0 + 300)
        tt2 = p.kiem(tt1, t0 + 300)
        tt3 = p.kiem(tt2, t0 + 300)
        self.may_nay(64, t0 + 600, van_de=('o-day',))
        tt4 = p.kiem(tt3, t0 + 600)
        self.assertEqual([x['tt'] for x in (tt0, tt1, tt2, tt3, tt4)], ['', 'da-dat', 'dang-thu', 'dang-thu', 'dung-loi'])
        D = [p.su_kien(a, b, t0) for a, b in ((None, tt1), (tt0, tt1), (tt1, tt2), (tt2, tt3), (tt3, tt4))]
        self.assertEqual([len(x) for x in D], [0, 1, 1, 0, 1], D)
        self.assertIn('bản cũ (mã 64)', D[1][0])
        self.assertIn('An', D[1][0])
        self.assertIn('dừng thử', D[4][0])
        sph.sua_luot(KHO, lambda d: dict(d, tt='thoi', ly_do='lenh-thoi'))
        tt5 = p.kiem(tt4, t0 + 900)
        D5 = p.su_kien(tt4, tt5, t0)
        self.assertEqual(len(D5), 1)
        self.assertIn('thôi', D5[0].lower())
        khong_duong_dan(self, sum(D, []) + D5)


class PhongBanThuLenh(_PhongKhung, unittest.TestCase):
    """Phòng ban-thu, phần US4: thẻ trên /api/state, hai lệnh mang mã lượt, cửa /api/act (SC-002, FR-014 đến FR-017, FR-024, CHK016,
    CHK018, spec US4 kịch bản 4)."""

    def state(self, tt):
        with srv.lock:
            mc.phong.phong_tt['ban-thu'] = tt
        with urllib.request.urlopen(BASE + '/api/state', timeout=10) as r:
            s = json.loads(r.read().decode('utf-8'))
        return next(x for x in s['phong'] if x['ma'] == 'ban-thu')

    def act(self, lenh, **kw):
        return post('/api/act', dict({'do': 'phong', 'ma': 'ban-thu', 'lenh': lenh}, **kw))[1]

    def dang_thu_tt(self, on=0):
        p = self.phong()
        ban, g = self.dang_thu()
        sph.sua_luot(KHO, lambda d: dict(d, on=on))
        tt = p.kiem(None, time.time())
        with srv.lock:
            mc.phong.phong_tt['ban-thu'] = tt                                  # như vòng phòng vừa hỏi thăm: trang có thẻ và nút
        return p, tt

    def test_the_con_h_gio_dung_o_0_4_23_gio(self):
        for on, h in ((0, 24), (4 * 3600, 20), (23 * 3600, 1)):
            _p, tt = self.dang_thu_tt(on)
            self.assertEqual(self.state(tt)['text'], 'bản cũ (mã 64) đang thử ở bàn An, còn %d giờ' % h, on)
            don_nhat_ky()
            sph.ghi_so(KHO, hop_thu.ban_phat_hanh(self.d), 'phat-tay')

    def test_the_du_chu_cho_moi_trang_thai_va_khong_luot(self):
        p = self.phong(dat_lai=lambda: 'loi')                                  # giữ lượt ở giu: không đặt được cho bàn thử
        self.assertEqual(self.state(p.kiem(None, time.time()))['text'], 'Không có bản nào đang thử')
        self.luot()
        for tt_so, chu in (('giu', 'bản cũ (mã 64) đã dựng, chưa đặt được cho bàn An'), ('da-dat', 'bản cũ (mã 64) đã đặt cho bàn An, chờ bàn An lên bản mới'),
                           ('dung-loi', 'bản cũ (mã 64) dừng thử ở bàn An: bàn thử báo lỗi'), ('dang-mo', 'bản cũ (mã 64) đang được mở cho mọi bàn')):
            sph.sua_luot(KHO, lambda d, t=tt_so: dict(d, tt=t, ly_do='ban-thu-bao-loi' if t == 'dung-loi' else d['ly_do']))
            the = self.state(p.kiem(None, time.time()))
            self.assertTrue(the['text'].startswith(chu), (tt_so, the['text']))

    def test_lenh_hai_lenh_khi_chua_ket_thuc_khong_lenh_khi_khong_co_hay_dang_mo(self):
        p = self.phong()
        self.assertEqual(p.lenh(p.kiem(None, time.time())), [])
        _p, tt = self.dang_thu_tt()
        self.assertEqual([x['nut'] for x in self.state(tt)['lenh']], ['Mở cho mọi bàn ngay', 'Thôi bản này'])
        self.assertEqual([x['ma'] for x in self.state(tt)['lenh']], ['mo-64-%d' % tt['g'], 'thoi-64-%d' % tt['g']])
        sph.sua_luot(KHO, lambda d: dict(d, tt='dang-mo', ly_do='lenh-mo'))
        sph._MO['tai_cho'] = True
        self.assertEqual(p.lenh(p.kiem(tt, time.time())), [])

    def test_mo_qua_api_act_dat_chung_va_bao_cao_mot_dong(self):
        p, tt = self.dang_thu_tt()
        self.assertTrue(p.bao_cao(tt).endswith('bản cũ (mã 64) đang thử ở bàn An, còn 24 giờ.'), p.bao_cao(tt))
        n = len(self.goi)
        r = self.act('mo-64-%d' % tt['g'], gia_tri='C:\\Kho\\la')            # gia_tri lạ bị bỏ qua: lệnh không khai câu hỏi
        self.assertIn('msg', r)
        self.assertEqual(self.goi[n][0][-1], '--mo-ban-thu')
        self.assertEqual(self.luot_so()['tt'], 'da-mo')
        self.assertEqual(hop_thu.ban_phat_hanh(self.d)['phien_ban'], 64)
        self.assertEqual(p.bao_cao(p.kiem(tt, time.time())), '')

    def test_thoi_qua_api_act_va_luot_tu_phat_hanh_sau_khong_dung_lai(self):
        _p, tt = self.dang_thu_tt()
        r = self.act('thoi-64-%d' % tt['g'])
        self.assertEqual(r['msg'], 'Đã thôi bản cũ (mã 64): máy chủ không đưa bản này tới các bàn khác. Bàn thử chưa lên bản cũ (mã 64) vẫn có thể tự lên '
                                   'khi mở máy.')
        l = self.luot_so()
        self.assertEqual((l['tt'], l['ly_do']), ('thoi', 'lenh-thoi'))
        n = len(self.goi)
        self.luot()
        self.assertEqual(len(self.goi), n)
        self.assertEqual(hop_thu.ban_phat_hanh(self.d)['phien_ban'], 63)

    def test_lenh_cua_luot_cu_bi_tu_choi_khong_chay_tien_trinh_con(self):
        _p, tt = self.dang_thu_tt()
        sph.sua_luot(KHO, lambda d: dict(d, ban=65))                           # sổ đã sang bản 65, trạng thái phòng còn cũ
        n, ev0 = len(self.goi), srv.events[-1]['id'] if srv.events else 0
        with srv.lock:
            mc.phong.phong_tt['ban-thu'] = tt
        for l in ('mo-64-%d' % tt['g'], 'thoi-64-%d' % tt['g']):
            r = self.act(l)
            self.assertIn('không còn', r['error'], l)
            self.assertIn('bản cũ (mã 65)', r['error'], l)
        self.assertEqual(len(self.goi), n)
        self.assertEqual(self.luot_so()['tt'], 'dang-thu')
        self.assertTrue([e for e in srv.events if e['id'] > ev0 and 'không còn' in e['text']])
        moi = self.phong().kiem(tt, time.time())                               # trạng thái đã mới: cửa trang từ chối bằng lời chung
        with srv.lock:
            mc.phong.phong_tt['ban-thu'] = moi
        self.assertEqual(self.act('mo-64-%d' % tt['g']), {'error': 'Phòng này không nhận lệnh đó lúc này.'})
        self.assertEqual(len(self.goi), n)

    def test_khoa_may_va_khong_phien_bi_tu_choi(self):
        _p, tt = self.dang_thu_tt()
        dang_nhap_quan_tri(self)
        with srv.lock:
            mc.phong.phong_tt['ban-thu'] = tt
        than = {'do': 'phong', 'ma': 'ban-thu', 'lenh': 'mo-64-%d' % tt['g']}
        h = {'Content-Type': 'application/json', 'X-DauNao': '1'}
        self.assertEqual(post('/api/act', than, dict(h, **{'X-Khoa-May': mc.dang_nhap.khoa_may()}))[0], 401)
        self.assertEqual(post('/api/act', than, h)[0], 401)
        self.assertEqual(self.luot_so()['tt'], 'dang-thu')

    def test_trang_thai_chi_dung_khoa_khong_duong_dan_khong_ma_bam(self):
        xau = 'C:\\Kho\\' + 'f' * 64
        self.chon(xau, ['Binh'])
        p, tt = self.dang_thu_tt()
        self.assertEqual(set(tt), set(p.dau()))
        chu = json.dumps(tt, ensure_ascii=False) + json.dumps(self.state(tt), ensure_ascii=False)
        self.assertNotIn(':\\', chu)
        self.assertIsNone(__import__('re').search(r'[0-9a-f]{64}', chu))
        self.assertTrue(tt['canh_bao_ban_thu'])
        self.assertNotIn(xau, tt['canh_bao_ban_thu'])


class PhatThangB67(_LuotThu, unittest.TestCase):
    """B67: khoá thu_truoc_khi_phat mặc định tắt: bản mới qua bộ thử tự động là vào thẳng Chung cho mọi bàn; lượt thử dở thì kết thúc."""

    def tat(self, v=None):
        c = srv.load_conf(srv.CONF_KHO)
        c.pop('thu_truoc_khi_phat', None)
        if v is not None:
            c['thu_truoc_khi_phat'] = v
        viet(srv.CONF_KHO, json.dumps(c, ensure_ascii=False))

    def test_quy_tac(self):
        for v in (None, '', '0', 0, False, 'khong', 'false'):
            self.assertFalse(mien.thu_truoc_bat(v), v)
        for v in ('1', 1, True, ' 1 ', 'true'):
            self.assertTrue(mien.thu_truoc_bat(v), v)
        L = luot_thu('dang-thu')
        self.assertEqual(mien.xet_luot_thu(64, L, 'chinh'), 'bo-qua')          # khoá bật: như cũ
        self.assertEqual(mien.xet_luot_thu(64, L, 'chinh', False), 'thay')     # khoá tắt: kết thúc lượt cùng bản, phát thẳng
        self.assertEqual(mien.xet_luot_thu(64, luot_thu('dang-mo'), 'chinh', False), 'bo-qua')
        self.assertEqual(mien.xet_luot_thu(64, luot_thu('thoi'), 'chinh', False), 'bo-qua')    # người điều hành đã thôi bản này
        self.assertEqual(mien.xet_luot_thu(64, L, 'hong', False), 'so-hong')
        the = mien.luot_thu_the(mien.luot_thu_trang_thai({}, 'mac_dinh', 0, '', '', True, False, False), 'Phát hành thử')
        self.assertEqual(the['text'], 'Đang phát thẳng tới mọi bàn (không thử trước)')
        the = mien.luot_thu_the(mien.luot_thu_trang_thai({}, 'mac_dinh', 0, '', '', True, False), 'Phát hành thử')
        self.assertEqual(the['text'], 'Không có bản nào đang thử')

    def test_mac_dinh_phat_thang_moi_ban(self):
        self.tat()
        self.assertEqual(self.ph.chon_ban_thu(), (None, ''))                   # không bàn thử, không mục Cần để ý "chưa có bàn thử"
        self.luot()
        self.assertNotIn('--giu-thu', self.goi[0][0])
        self.assertEqual(self.tt()['luot']['kq'], 'da-phat-hanh')
        self.assertEqual(hop_thu.ban_phat_hanh(self.d)['phien_ban'], 64)
        self.assertEqual(self.luot_so(), {})
        self.assertIsNone(hop_thu.phieu_cap_nhat(KHO, 'An'))

    def test_chuyen_tiep_ket_thuc_luot_dang_thu_roi_phat_thang(self):
        self.dang_thu()                                                        # khoá bật: bản 64 đang thử ở bàn An
        self.assertEqual(hop_thu.ban_phat_hanh(self.d)['phien_ban'], 63)
        self.tat('0')
        n = len(self.goi)
        self.luot()
        self.assertNotIn('--giu-thu', self.goi[n][0])
        l = self.luot_so()
        self.assertEqual((l['ban'], l['tt'], l['ly_do']), (64, 'thay-bang-ban-moi', 'phat-thang'))
        self.assertEqual(self.tt()['luot']['kq'], 'da-phat-hanh')
        self.assertEqual(hop_thu.ban_phat_hanh(self.d)['phien_ban'], 64)
        self.assertTrue(any('phát thẳng' in t for t in self.su()), self.su())
        tt = srv.snapshot(0)['phong']
        p = [x for x in tt if x['ma'] == 'ban-thu']
        if p and isinstance(p[0].get('the'), dict):                            # thẻ phòng nếu vòng phòng đã chạy
            self.assertNotIn('đang thử', p[0]['the'].get('text', ''))


class B138cThuLai(unittest.TestCase):
    def test_hong_tren_commit_cu_thi_xet_lai_ngay(self):
        ph = mc.phat_hanh
        cu = dict(ph.TPH['luot'])
        self.addCleanup(lambda: ph.TPH.__setitem__('luot', cu))
        with mock.patch.object(ph, 'BOOT_HEAD', 'eb01299c' + '0' * 32):
            ph.TPH['luot'] = {'commit': 'ae57f9a', 'kq': 'kiem-hong'}
            self.assertTrue(ph.can_thu_lai())
            ph.TPH['luot'] = {'commit': 'eb01299', 'kq': 'kiem-hong'}         # cùng commit: chờ như cũ, không chạy bộ kiểm mỗi 5 phút
            self.assertFalse(ph.can_thu_lai())
            ph.TPH['luot'] = {'commit': 'ae57f9a', 'kq': 'khong-can'}
            self.assertFalse(ph.can_thu_lai())
