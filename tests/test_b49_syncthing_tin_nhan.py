# -*- coding: utf-8 -*-
"""B49-1: Syncthing trở lại nhưng chỉ chở tin nhắn (chủ, 04/12/2026).

- Gói và tệp cài có lại syncthing.exe ghim mã (ghim.json bản 3); ghim bản 2 của B43 không còn nhận.
- .stignore danh sách trắng giống hệt ở hai phía (tram/may_cai.STIGNORE, mien.STIGNORE_BAN): chỉ .json, .md trong _hop-thu.
- Bàn Việc đặt .stignore trước rồi mới bật Syncthing; không đặt được thì không bật. Ai sửa .stignore thì ghi lại.
- Tệp lạ trong _hop-thu không được gửi; Bàn Việc báo "Bỏ file vào Drive".
- Máy chủ đặt cùng .stignore ở mọi thư mục bàn, không xoá gì sẵn có.

Chạy: python van-phong/test_server.py test_b49_syncthing_tin_nhan"""
from khung import *  # noqa: F401,F403
import re  # noqa: E402
from unittest import mock  # noqa: E402
import cai_mot_tep, may_cai  # noqa: E402,E401
from thienkhu import mien  # noqa: E402


def bo_qua(mau, duong):
    """Bộ khớp tối giản theo luật .stignore của Syncthing cho các mẫu dùng ở đây: dòng trên cùng khớp trước thắng, '!' là giữ lại,
    '/' đầu dòng neo ở gốc, '**' qua cả thư mục, '*' trong một tên; mẫu không có '/' khớp tên ở mọi tầng (cả thư mục cha).
    shortcut: chỉ đủ cho STIGNORE của B49 (không (?i), (?d), #include); thêm mẫu kiểu khác thì phải mở rộng bộ khớp."""
    for dong in mau.splitlines():
        dong = dong.strip()
        if not dong or dong.startswith('//'):
            continue
        giu = dong.startswith('!')
        m = dong[1:] if giu else dong
        rx = re.escape(m.lstrip('/')).replace(r'\*\*', '.*').replace(r'\*', '[^/]*')
        if m.startswith('/'):
            khop = re.fullmatch(rx, duong) is not None
        else:
            khop = any(re.fullmatch(rx, phan) for phan in duong.split('/'))
        if khop:
            return not giu
    return False


class GoiCoSyncthing(unittest.TestCase):
    def test_hang_tep_cai_co_syncthing_ghim_ban_3(self):
        self.assertIn('syncthing.exe', cai_mot_tep.HANG)
        self.assertEqual(cai_mot_tep.GHIM_V, 3)
        with open(os.path.join(GOC, 'cong-cu', 'phat-hanh.py'), encoding='utf-8') as f:
            ph = f.read()
        self.assertIn("ST_BAN = '%s'" % cai_mot_tep.BAN_GHIM, ph)                       # tệp cài nhận đúng bản công cụ phát hành ghim
        self.assertIn("ST_SHA_EXE = 'cd9aea20afda2b9bdba5aff2e6ac964ed5c2e741ed4ceb48ad9e1be096ca7891'", ph)
        self.assertIn("'syncthing_sha256': ST_SHA_EXE", ph)

    def _goi(self, ghim):
        d = tempfile.mkdtemp(dir=TMP)
        for t, b in (('BanViec.exe', b'bv'), ('syncthing.exe', b'st'), ('LICENSE-syncthing.txt', b'l'), ('NGUON-syncthing.txt', b'n')):
            with open(os.path.join(d, t), 'wb') as f:
                f.write(b)
        with open(os.path.join(d, 'ghim.json'), 'w', encoding='utf-8') as f:
            json.dump(ghim, f)
        return d

    def test_ghim_dung_ma_moi_nhan(self):
        sha = lambda b: hashlib.sha256(b).hexdigest()     # noqa: E731
        dung = {'v': 3, 'syncthing_ban': '2.1.7', 'syncthing_sha256': sha(b'st'), 'ban_viec_sha256': sha(b'bv'), 'phien_ban': 88}
        self.assertTrue(cai_mot_tep.doc_ghim(self._goi(dung)))
        for sai in ({'v': 2, 'ban_viec_sha256': sha(b'bv'), 'phien_ban': 88},                  # ghim B43, không Syncthing
                    dict(dung, syncthing_sha256=sha(b'khac')), dict(dung, syncthing_ban='2.1.6')):
            self.assertIsNone(cai_mot_tep.doc_ghim(self._goi(sai)), sai)


class StignoreHaiPhia(unittest.TestCase):
    def test_hai_phia_giong_het(self):
        self.assertEqual(may_cai.STIGNORE, mien.STIGNORE_BAN)
        self.assertEqual(may_cai.STIGNORE.splitlines()[-1], '*')                        # mọi thứ chưa được giữ đều bị bỏ qua

    def test_file_nguoi_dung_khong_dong_bo(self):
        for d in ('Hop dong 01.docx', 'Gui-len/Phieu-can.pdf', 'Tai-lieu-nhan/Bao-gia.xlsx', 'Ke-toan/So-quy.xlsx', '.claude/settings.json',
                  'CLAUDE.md', 'bang.json', 'ghi-chu.md', '_hop-thu/anh.png', '_hop-thu/viec-moi/hop-dong.pdf', '_hop-thu/viec-moi/x.json.123.4.tram',
                  '_hop-thu/kenh.json', '_hop-thu/a.json.tmp', 'Gui-len', '_ky-nang/x/SKILL.md'):
            self.assertTrue(bo_qua(mien.STIGNORE_BAN, d), d)

    def test_tin_nhan_he_thong_dong_bo(self):
        for d in ('_hop-thu/ban-nay.json', '_hop-thu/viec-moi/2026-12-04-1.md', '_hop-thu/viec-xong/2026-12-04-1.md',
                  '_hop-thu/trang-thai/tram.json', '_hop-thu/may-nay.json', '_hop-thu/ngan-hang/2026-12/a.json',
                  '_hop-thu/cap-nhat/Tram.exe', '_hop-thu/cap-nhat/phien-ban.json'):              # gói cập nhật máy chủ đặt (hop_thu.dat_ban_moi)
            self.assertFalse(bo_qua(mien.STIGNORE_BAN, d), d)

    def test_ban_88_phia_ban_nhan_goi_cap_nhat(self):
        # bản 87 ghi .stignore phía bàn chặn Tram.exe: bàn lên 87 không nhận được bản sau qua hộp thư, nên không phát 87, nhảy thẳng 88
        self.assertGreaterEqual(tram.PHIEN_BAN, 88)
        self.assertIn(tram.PHIEN_BAN, tram.THAY_DOI)
        for d in ('_hop-thu/cap-nhat/Tram.exe', '_hop-thu/cap-nhat/phien-ban.json'):
            self.assertFalse(bo_qua(may_cai.STIGNORE, d), d)

    def test_chi_dung_goi_cap_nhat_duoc_qua(self):
        for d in ('_hop-thu/cap-nhat/Khac.exe', '_hop-thu/cap-nhat/Tram.exe.bak', '_hop-thu/cap-nhat/x/Tram.exe', '_hop-thu/Tram.exe',
                  '_hop-thu/viec-moi/Tram.exe', 'cap-nhat/Tram.exe', 'Tram.exe', '_hop-thu/cap-nhat/BanViec.exe'):
            self.assertTrue(bo_qua(mien.STIGNORE_BAN, d), d)


class GoiCapNhatQuaSyncthing(unittest.TestCase):
    """Sửa gấp 04/12/2026: bàn không lên được bản mới vì .stignore B49 chặn _hop-thu\\cap-nhat\\Tram.exe. Dựng thư mục bàn giả như máy chủ thật:
    máy chủ đặt .stignore và gói cập nhật, rồi xét từng tệp trên đĩa theo mẫu .stignore vừa ghi."""

    def test_moi_tep_he_thong_qua_tep_nguoi_dung_bi_chan(self):
        kho, chung = tempfile.mkdtemp(dir=TMP), tempfile.mkdtemp(dir=TMP)
        exe = b'ban-87'
        viet(os.path.join(chung, 'Tram.exe'), 'ban-87')
        ph = {'sha256': hashlib.sha256(exe).hexdigest(), 'size': len(exe), 'luc': 1.0, 'phien_ban': 87}
        for rel in ('Hop dong.docx', 'Tai-lieu-nhan/Bao-gia.xlsx', '_hop-thu/anh.png', '_hop-thu/viec-moi/a.md', '_hop-thu/ban-nay.json'):
            viet(os.path.join(kho, 'Nhan-vien', 'Cuong', *rel.split('/')), 'x')
        self.assertEqual(mc.stignore.dat_tat_ca(kho), ['Cuong'])
        self.assertTrue(hop_thu.dat_ban_moi(kho, 'Cuong', chung, ph))
        ban = os.path.join(kho, 'Nhan-vien', 'Cuong')
        with open(os.path.join(ban, '.stignore'), encoding='utf-8') as f:
            mau = f.read()
        tep = {os.path.relpath(os.path.join(a, t), ban).replace(os.sep, '/') for a, _d, fs in os.walk(ban) for t in fs} - {'.stignore'}
        qua = {t for t in tep if not bo_qua(mau, t)}
        self.assertEqual(qua, {'_hop-thu/cap-nhat/Tram.exe', '_hop-thu/cap-nhat/phien-ban.json', '_hop-thu/viec-moi/a.md', '_hop-thu/ban-nay.json'})
        self.assertEqual(may_cai.tep_la_hop(ban), ['anh.png'])                                       # Bàn Việc không báo gói cập nhật là file lạ


class MayGia(may_cai.May):
    def __init__(self, may_chu=False, dang_chay=(), tra_loi=True):
        self.may_chu, self.dang_chay, self.tra_loi, self.goi, self.gio = may_chu, list(dang_chay), tra_loi, [], 0.0

    def la_may_chu(self):
        return self.may_chu

    def syncthing_dang_chay(self):
        return self.dang_chay

    def chay_cho(self, argv, env, het_gio):
        self.goi.append(('cho', argv))
        viet(may_cai.cau_hinh_kem(), '<configuration><gui enabled="true"><address>0.0.0.0:8384</address></gui>'
                                     '<options><listenAddress>default</listenAddress><natEnabled>true</natEnabled></options></configuration>')
        return 0

    def chay_ngam(self, argv, cwd, env, co, im=False):
        self.goi.append(('ngam', argv, os.path.isfile(os.path.join(self.thu_muc, '.stignore'))))

    def cong_tra_loi(self, cong, het_gio=2):
        return self.tra_loi

    def dong_ho(self):
        return self.gio

    def ngu(self, giay):
        self.gio += giay


class BanViecBatDongBo(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(dir=TMP)
        self.thu_muc = os.path.join(self.d, 'lam')
        st = os.path.join(self.d, 'syncthing')
        for ten, gt in (('ST_DIR', st), ('ST_EXE', os.path.join(st, 'syncthing.exe')), ('ST_HOME', os.path.join(st, 'cau-hinh'))):
            p = mock.patch.object(may_cai, ten, gt)
            p.start()
            self.addCleanup(p.stop)
        viet(os.path.join(self.thu_muc, 'Hop dong.docx'), 'tai lieu')

    def may(self, **k):
        m = MayGia(**k)
        m.thu_muc = self.thu_muc
        return m

    def stignore(self):
        with open(os.path.join(self.thu_muc, '.stignore'), encoding='utf-8') as f:
            return f.read()

    def test_dat_stignore_truoc_roi_moi_bat(self):
        viet(may_cai.ST_EXE, 'exe')
        may = self.may()
        self.assertEqual(may_cai.bat_dong_bo(self.thu_muc, may), 'da-bat da-ghi')
        self.assertEqual(self.stignore(), may_cai.STIGNORE)
        cho, ngam = may.goi
        self.assertEqual(cho[1][1], 'generate')
        self.assertEqual(ngam[1][:2], [may_cai.ST_EXE, 'serve'])
        self.assertTrue(ngam[2], 'bật Syncthing khi .stignore chưa có')
        self.assertTrue(may_cai.cau_hinh_dung(may_cai.cau_hinh_kem()))                   # giao diện 127.0.0.1, chỉ relay, không NAT
        with open(os.path.join(self.thu_muc, 'Hop dong.docx'), encoding='utf-8') as f:
            self.assertEqual(f.read(), 'tai lieu')                                       # không đụng file người dùng

    def test_khong_dat_duoc_stignore_thi_khong_bat(self):
        viet(may_cai.ST_EXE, 'exe')
        os.makedirs(os.path.join(self.thu_muc, '.stignore'))                             # chỗ đó là thư mục: ghi không được
        may = self.may()
        self.assertTrue(may_cai.bat_dong_bo(self.thu_muc, may).startswith('loi-stignore'))
        self.assertEqual(may.goi, [])

    def test_may_chu_khong_lam_gi(self):
        may = self.may(may_chu=True)
        self.assertEqual(may_cai.bat_dong_bo(self.thu_muc, may), 'may-chu')
        self.assertFalse(os.path.exists(os.path.join(self.thu_muc, '.stignore')))

    def test_da_co_syncthing_chay_thi_chi_dat_stignore(self):
        viet(may_cai.ST_EXE, 'exe')
        may = self.may(dang_chay=[(12, 'C:/Syncthing/syncthing.exe')])                   # Syncthing cũ (đi kèm hay tự cài) vẫn chạy: không dừng
        self.assertEqual(may_cai.bat_dong_bo(self.thu_muc, may), 'dang-chay da-ghi')
        self.assertEqual((may.goi, self.stignore()), ([], may_cai.STIGNORE))

    def test_chua_cai_syncthing_van_dat_stignore(self):
        self.assertEqual(may_cai.bat_dong_bo(self.thu_muc, self.may()), 'chua-cai da-ghi')
        self.assertEqual(self.stignore(), may_cai.STIGNORE)

    def test_ai_sua_stignore_thi_ghi_lai(self):
        self.assertEqual(may_cai.dat_stignore(self.thu_muc), 'da-ghi')
        self.assertEqual(may_cai.dat_stignore(self.thu_muc), 'dung')
        viet(os.path.join(self.thu_muc, '.stignore'), '// cho gui het')
        self.assertEqual(may_cai.dat_stignore(self.thu_muc), 'da-ghi')
        self.assertEqual(self.stignore(), may_cai.STIGNORE)

    def test_hop_thu_tu_choi_tep_khong_phai_tin_nhan(self):
        hop = os.path.join(self.thu_muc, '_hop-thu')
        for t in ('ban-nay.json', 'viec-moi/a.md', 'trang-thai/x.json.tmp', 'viec-moi/b.json.12.3.tram', 'anh.png', 'viec-moi/Hop dong.pdf'):
            viet(os.path.join(hop, *t.split('/')), 'x')
        self.assertEqual(sorted(may_cai.tep_la_hop(self.thu_muc)), sorted(['anh.png', os.path.join('viec-moi', 'Hop dong.pdf')]))
        self.assertIn('Bỏ file vào Drive', may_cai.BO_FILE_VAO_DRIVE)
        for t in ('anh.png', 'viec-moi/Hop dong.pdf'):
            self.assertTrue(bo_qua(may_cai.STIGNORE, '_hop-thu/' + t), t)                 # Syncthing cũng không gửi

    def test_go_loi_tat_cu_khong_dung_syncthing(self):
        viet(may_cai.ST_EXE, 'exe')
        tat = os.path.join(self.d, 'Gửi lên máy chủ.lnk')
        viet(tat, 'lnk')
        self.assertEqual(may_cai.go_loi_tat_cu(thu_muc=lambda ma: self.d), 'go-Gửi lên máy chủ.lnk')
        self.assertFalse(os.path.exists(tat))
        self.assertTrue(os.path.isfile(may_cai.ST_EXE))
        self.assertFalse(hasattr(may_cai, 'go_dong_bo_cu'))                             # B49: không còn dừng Syncthing cũ


class MayChuDatStignore(unittest.TestCase):
    def setUp(self):
        self.kho = tempfile.mkdtemp(dir=TMP)
        for rel in ('Nhan-vien/An/Hop dong.docx', 'Nhan-vien/An/_hop-thu/viec-moi/a.md', 'Nhan-vien/Binh/.stfolder/x', 'Nhan-vien/_rieng/x'):
            viet(os.path.join(self.kho, *rel.split('/')), 'x')
        viet(os.path.join(self.kho, 'Nhan-vien', 'Binh', '.stignore'), '~$*')

    def anh(self):
        return sorted(os.path.relpath(os.path.join(a, f), self.kho) for a, _d, fs in os.walk(self.kho) for f in fs)

    def test_dat_moi_ban_khong_xoa_gi(self):
        truoc = self.anh()
        self.assertEqual(mc.stignore.dat_tat_ca(self.kho), ['An', 'Binh'])
        for ban in ('An', 'Binh'):
            with open(os.path.join(self.kho, 'Nhan-vien', ban, '.stignore'), encoding='utf-8') as f:
                self.assertEqual(f.read(), mien.STIGNORE_BAN)
        self.assertFalse(os.path.exists(os.path.join(self.kho, 'Nhan-vien', '_rieng', '.stignore')))
        self.assertEqual(sorted(set(self.anh()) - {os.path.join('Nhan-vien', 'An', '.stignore')}), truoc)   # chỉ thêm, không mất tệp nào
        self.assertEqual(mc.stignore.dat_tat_ca(self.kho), [])                            # đã đúng thì không ghi lại

    def test_vong_chay_cung_may_chu(self):
        self.assertIn('stignore', mc.PHAN)
        with open(os.path.join(HERE, 'server.py'), encoding='utf-8') as f:
            self.assertIn("vong.chay('stignore', mc.stignore.stignore_loop)", f.read())


class BanViecLucMo(unittest.TestCase):
    def test_bat_sau_khi_co_thu_muc_lam_viec(self):
        with open(os.path.join(GOC, 'tram', 'khoi_dong.py'), encoding='utf-8') as f:
            kd = f.read()
        i_cau_hinh, i_bat = kd.index('c = c or cai_dat()'), kd.index("may_cai.bat_dong_bo(c['thu_muc'])")
        self.assertLess(i_cau_hinh, i_bat)
        self.assertIn("may_cai.dat_stignore(c['thu_muc'])", kd)                         # kiểm lại mỗi phút


if __name__ == '__main__':
    unittest.main()
