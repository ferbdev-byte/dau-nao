# -*- coding: utf-8 -*-
"""B35: người duyệt (khoá nguoi_duyet) xét tài liệu 2_ChoDuyet trong Bàn Việc; quyết định ghi vào sổ phiên bản trên Host, không ghi Drive.
Phiếu là dữ liệu: người duyệt là bàn của thư mục phiếu, mã băm phải đúng bản mới nhất, tệp phải còn ở 2_ChoDuyet, không tự duyệt."""
from khung import *  # noqa: F401,F403
from thienkhu import duyet as dv_quy, phien_ban  # noqa: E402

LAM = '01_LamViec_NhanSu'


class NenDuyet(unittest.TestCase):
    def setUp(self):
        self.now = 1_800_000_000
        self.cu = (mc.duyet._conf, mc.ban.ngan_xem, mc.dong_bo.st_day)
        self.conf = {}
        mc.duyet._conf = lambda k: self.conf.get(k)
        mc.dong_bo.st_day = lambda *a, **k: None
        self.id_b, self.id_a = 'B35binhAAAA%d' % id(self), 'B35anAAAAAA%d' % id(self)
        self.dr_b = '%s/Binh/2_ChoDuyet/HD_KhachA_2026-11-20.txt' % LAM
        self.p_b = self.tep(self.dr_b, 'dòng một\ndòng hai\n')
        self.dr_a = '%s/An/2_ChoDuyet/BG_KhachB_2026-11-21.txt' % LAM
        self.tep(self.dr_a, 'của An\n')
        phien_ban.ghi(KHO, {self.id_b: (self.rel(self.dr_b), self.dr_b), self.id_a: (self.rel(self.dr_a), self.dr_a)}, self.now)
        with open(self.p_b, 'w', encoding='utf-8') as f:
            f.write('dòng một\ndòng hai đã sửa\n')
        os.utime(self.p_b, (self.now + 5, self.now + 5))
        phien_ban.ghi(KHO, {self.id_b: (self.rel(self.dr_b), self.dr_b)}, self.now + 10)
        self.ngan = {'Binh': {'tep': [{'ma': self.id_b, 'ten': 'HD_KhachA_2026-11-20.txt', 'ngan': 'cho', 'tu': self.now}], 'nhac': []},
                     'An': {'tep': [{'ma': self.id_a, 'ten': 'BG_KhachB_2026-11-21.txt', 'ngan': 'cho', 'tu': self.now}], 'nhac': []}}
        mc.ban.ngan_xem = lambda now: (self.ngan, [])
        for b in ('An', 'Binh'):
            shutil.rmtree(os.path.join(KHO, 'Nhan-vien', b, '_hop-thu'), ignore_errors=True)
            os.makedirs(os.path.join(KHO, 'Nhan-vien', b, '_hop-thu'))
        mc.duyet.DV_GHI.clear()

    def tearDown(self):
        mc.duyet._conf, mc.ban.ngan_xem, mc.dong_bo.st_day = self.cu

    def rel(self, dr):
        return os.path.join(tai_lieu.LUU_TRU, '_Drive', *dr.split('/'))

    def tep(self, dr, chu):
        p = os.path.join(KHO, self.rel(dr))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8') as f:
            f.write(chu)
        os.utime(p, (self.now - 100, self.now - 100))
        return p

    def hop(self, b, *p):
        return os.path.join(KHO, 'Nhan-vien', b, '_hop-thu', *p)

    def sha(self, ma):
        return phien_ban.doc(KHO)['tep'][ma]['ban'][-1]['sha']

    def phieu(self, b, ma, tep, sha, q='duyet', ly=''):
        os.makedirs(self.hop(b, 'duyet-gui'), exist_ok=True)
        with open(self.hop(b, 'duyet-gui', ma + '.json'), 'w', encoding='utf-8') as f:
            json.dump({'ma': ma, 'tep': tep, 'sha': sha, 'q': q, 'ly': ly}, f)

    def tra(self, b, ma):
        with open(self.hop(b, 'duyet-tra', ma + '.json'), encoding='utf-8') as f:
            return json.load(f)

class DuyetHost(NenDuyet):
    def test_quyen_mac_dinh_an_toan(self):
        for v in (None, 'An', {'An': True}, 5, [], [1, '', '   ']):
            self.assertEqual(dv_quy.quyen(v), set(), v)
        self.assertEqual(dv_quy.quyen([' An ', 'Binh']), {'an', 'binh'})

    def test_khong_cau_hinh_thi_khong_ai_co_danh_sach_va_phieu_bi_bo(self):
        mc.duyet.dv_ghi_rieng('An', self.now)
        self.assertFalse(os.path.exists(self.hop('An', 'duyet.json')))
        self.phieu('An', 'phieu-01', self.id_b, self.sha(self.id_b))
        mc.duyet.dv_tick(self.now)
        self.assertFalse(os.path.exists(self.hop('An', 'duyet-tra')))
        self.assertIsNone(phien_ban.ket_qua(phien_ban.doc(KHO)['tep'][self.id_b]))

    def test_chi_ban_co_quyen_thay_danh_sach_khong_co_tep_cua_minh(self):
        self.conf['nguoi_duyet'] = ['An']
        for b in ('An', 'Binh'):
            mc.duyet.dv_ghi_rieng(b, self.now)
        self.assertFalse(os.path.exists(self.hop('Binh', 'duyet.json')))
        with open(self.hop('An', 'duyet.json'), encoding='utf-8') as f:
            j = json.load(f)
        self.assertTrue(j['quyen'])
        self.assertEqual([d['tep'] for d in j['ds']], [self.id_b])
        d = j['ds'][0]
        self.assertEqual((d['ban'], d['n'], d['sha']), ('Binh', 2, self.sha(self.id_b)))
        self.assertIn('dòng hai đã sửa', d['xem'])
        self.assertIn('-dòng hai', d['khac'])
        self.assertIn('+dòng hai đã sửa', d['khac'])
        self.assertIn('so_lay', j)
        self.conf['nguoi_duyet'] = []                     # mất quyền: tệp cũ bị ghi đè bằng bản rỗng
        mc.duyet.dv_ghi_rieng('An', self.now + 1)
        with open(self.hop('An', 'duyet.json'), encoding='utf-8') as f:
            self.assertEqual(json.load(f), {'v': 1, 'quyen': False})

    def test_phieu_dung_ghi_so_va_nhan_vien_thay_ket_qua(self):
        self.conf['nguoi_duyet'] = ['An']
        self.phieu('An', 'phieu-ok', self.id_b, self.sha(self.id_b), 'tra', '  Sai   số tiền  ')
        mc.duyet.dv_tick(self.now + 20)
        self.assertEqual(self.tra('An', 'phieu-ok')['tt'], 'nhan')
        t = phien_ban.doc(KHO)['tep'][self.id_b]
        k = phien_ban.ket_qua(t)
        self.assertEqual((k['q'], k['ai'], k['n'], k['ly'], k['sha'], k['luc']), ('tra', 'An', 2, 'Sai số tiền', self.sha(self.id_b), self.now + 20))
        self.assertIsNone(phien_ban.hieu_luc(t))
        self.phieu('An', 'phieu-ok2', self.id_b, self.sha(self.id_b))
        mc.duyet.dv_tick(self.now + 30)
        t = phien_ban.doc(KHO)['tep'][self.id_b]
        self.assertEqual(phien_ban.hieu_luc(t)['n'], 2)
        tep = mc.duyet.dv_kq({'tep': self.ngan['Binh']['tep']}, phien_ban.doc(KHO))['tep']
        self.assertEqual((tep[0]['kq']['q'], tep[0]['kq']['ai']), ('duyet', 'An'))
        self.assertNotIn('kq', self.ngan['Binh']['tep'][0])          # không đổi danh sách gốc của máy chủ
        self.assertEqual(len(t['ban']), 2)                            # bản cũ còn nguyên
        self.assertTrue(phien_ban.ban_dung(KHO, t['ban'][0]))

    def test_phieu_sai_bi_tu_choi(self):
        self.conf['nguoi_duyet'] = ['An']
        sai = phien_ban.doc(KHO)['tep'][self.id_b]['ban'][0]['sha']          # bản cũ: tệp đã sửa sau lúc xem
        self.phieu('An', 'phieu-cu', self.id_b, sai)
        self.phieu('An', 'phieu-tu', self.id_a, self.sha(self.id_a))         # tự duyệt
        self.phieu('Binh', 'phieu-kq', self.id_a, self.sha(self.id_a))       # bàn không có quyền: không đọc
        mc.duyet.dv_tick(self.now)
        self.assertEqual(self.tra('An', 'phieu-cu')['tt'], 'khong')
        self.assertIn('bản mới', self.tra('An', 'phieu-cu')['loi'])
        self.assertIn('chính bàn mình', self.tra('An', 'phieu-tu')['loi'])
        self.assertFalse(os.path.exists(self.hop('Binh', 'duyet-tra')))
        self.ngan['Binh']['tep'][0]['ngan'] = 'lam'                           # đã kéo về 1_DangLam
        self.phieu('An', 'phieu-lam', self.id_b, self.sha(self.id_b))
        mc.duyet.dv_tick(self.now)
        self.assertIn('2_ChoDuyet', self.tra('An', 'phieu-lam')['loi'])
        so = phien_ban.doc(KHO)
        self.assertIsNone(phien_ban.ket_qua(so['tep'][self.id_b]))
        self.assertIsNone(phien_ban.ket_qua(so['tep'][self.id_a]))

    def test_ten_cau_hinh_khac_hoa_thuong(self):
        # Review B35 NÊN SỬA 1: "an" trong cấu hình vẫn là bàn An; không được tự duyệt tệp của An, ghi sổ theo tên thư mục bàn.
        self.conf['nguoi_duyet'] = ['an']
        self.assertEqual(dv_quy.xet('an', {'tep': self.id_a}, dv_quy.quyen(['An']), self.ngan), 'Không tự duyệt tài liệu của chính bàn mình.')
        self.phieu('An', 'phieu-tu-hoa', self.id_a, self.sha(self.id_a))
        self.phieu('An', 'phieu-b-hoa', self.id_b, self.sha(self.id_b))
        mc.duyet.dv_tick(self.now + 20)
        self.assertIn('chính bàn mình', self.tra('An', 'phieu-tu-hoa')['loi'])
        self.assertEqual(self.tra('An', 'phieu-b-hoa')['tt'], 'nhan')
        so = phien_ban.doc(KHO)
        self.assertIsNone(phien_ban.ket_qua(so['tep'][self.id_a]))
        self.assertEqual(phien_ban.ket_qua(so['tep'][self.id_b])['ai'], 'An')
        mc.duyet.dv_ghi_rieng('An', self.now + 21)
        with open(self.hop('An', 'duyet.json'), encoding='utf-8') as f:
            self.assertTrue(json.load(f)['quyen'])

    def test_phieu_hong_va_phieu_trung(self):
        self.assertIsInstance(dv_quy.doc_phieu({'ma': 'abc-123', 'tep': self.id_b, 'sha': 'a' * 64, 'q': 'tra', 'ly': 'x'}), str)
        self.assertIsInstance(dv_quy.doc_phieu({'ma': 'ABC', 'tep': self.id_b, 'sha': 'a' * 64, 'q': 'duyet'}), str)
        self.assertIsInstance(dv_quy.doc_phieu([]), str)
        self.conf['nguoi_duyet'] = ['An']
        self.phieu('An', 'phieu-x1', self.id_b, self.sha(self.id_b))
        mc.duyet.dv_tick(self.now)
        os.remove(self.hop('An', 'duyet-tra', 'phieu-x1.json'))               # trả lời mất: phiếu đọc lại nhưng không ghi hai lần
        mc.duyet.dv_tick(self.now + 1)
        self.assertIn('đã xét', self.tra('An', 'phieu-x1')['loi'])
        self.assertEqual(len(phien_ban.doc(KHO)['tep'][self.id_b]['ban'][-1]['duyet']), 1)

    def test_tai_lieu_kin_khong_gui_chu(self):
        dr = '%s/Binh/2_ChoDuyet/Bang luong thang 11.txt' % LAM
        self.tep(dr, 'Lương anh A: 12 triệu\n')
        ma = 'B35luongAAA%d' % id(self)
        phien_ban.ghi(KHO, {ma: (self.rel(dr), dr)}, self.now + 1)
        self.ngan['Binh']['tep'].append({'ma': ma, 'ten': 'Bang luong thang 11.txt', 'ngan': 'cho', 'tu': self.now + 1})
        self.conf['nguoi_duyet'] = ['An']
        d = {x['tep']: x for x in mc.duyet.dv_noi_dung('An', self.now + 2)['ds']}
        self.assertEqual((d[ma]['xem'], d[ma]['khac']), ([], []))            # vẫn duyệt được, nhưng chữ bên trong không rời máy chủ
        self.assertTrue(d[self.id_b]['xem'])

    def test_phieu_sai_ten_va_nhieu_phieu_cu(self):
        self.conf['nguoi_duyet'] = ['An']
        os.makedirs(self.hop('An', 'duyet-tra'), exist_ok=True)
        for i in range(60):                                                   # 60 phiếu cũ đã trả lời: không chặn phiếu mới
            for d in ('duyet-gui', 'duyet-tra'):
                os.makedirs(self.hop('An', d), exist_ok=True)
                with open(self.hop('An', d, 'a-cu-%03d.json' % i), 'w') as f:
                    f.write('{}')
        self.phieu('An', 'phieu-sai', self.id_b, self.sha(self.id_b))
        os.replace(self.hop('An', 'duyet-gui', 'phieu-sai.json'), self.hop('An', 'duyet-gui', 'ten-khac.json'))
        self.phieu('An', 'z-phieu-moi', self.id_b, self.sha(self.id_b))
        mc.duyet.dv_tick(self.now)
        self.assertEqual(self.tra('An', 'ten-khac')['tt'], 'khong')            # tên tệp khác mã: không xét, vẫn trả lời
        self.assertEqual(self.tra('An', 'z-phieu-moi')['tt'], 'nhan')
        self.assertEqual(len(phien_ban.doc(KHO)['tep'][self.id_b]['ban'][-1]['duyet']), 1)


class DuyetBanViec(NenDuyet):
    """Phía Bàn Việc (tram/ho_so.py, cổng /api/duyet): chỉ đọc duyet.json máy chủ ghi, chỉ gửi phiếu cho tệp và mã băm máy chủ đưa; máy chủ nhận đúng phiếu đó."""

    def test_vong_tron_ban_viec_toi_may_chu(self):
        import ho_so
        nha = os.path.join(KHO, 'Nhan-vien', 'An')
        self.assertIsNone(ho_so.doc_duyet(nha))                                   # chưa có quyền: không có màn duyệt
        with self.assertRaises(ValueError):
            ho_so.gui_duyet(nha, self.id_b, self.sha(self.id_b), 'duyet', '', self.now)
        self.conf['nguoi_duyet'] = ['An']
        mc.duyet.dv_ghi_rieng('An', self.now)
        d = ho_so.doc_duyet(nha)
        self.assertEqual([x['tep'] for x in d['ds']], [self.id_b])
        cu = phien_ban.doc(KHO)['tep'][self.id_b]['ban'][0]['sha']
        for sai in ((self.id_b, cu, 'duyet', ''), (self.id_a, self.sha(self.id_a), 'duyet', ''), (self.id_b, self.sha(self.id_b), 'tra', ' x '),
                    (self.id_b, self.sha(self.id_b), 'xoa', '')):
            with self.assertRaises(ValueError, msg=sai):                          # bản cũ, tệp không được đưa, trả lại thiếu lý do, lệnh lạ
                ho_so.gui_duyet(nha, *sai, self.now)
        self.assertFalse(os.path.exists(self.hop('An', 'duyet-gui')))
        ma = ho_so.gui_duyet(nha, self.id_b, self.sha(self.id_b), 'tra', '  Thiếu   chữ ký ', self.now)
        with open(self.hop('An', 'duyet-gui', ma + '.json'), encoding='utf-8') as f:
            self.assertNotIsInstance(dv_quy.doc_phieu(json.load(f)), str)         # phiếu Bàn Việc ghi đúng khuôn máy chủ đọc
        mc.duyet.dv_tick(self.now + 20)
        x = ho_so.tra_duyet(nha)[0]
        self.assertEqual((x['ma'], x['tt']), (ma, 'nhan'))
        tep = mc.duyet.dv_kq({'tep': self.ngan['Binh']['tep']}, phien_ban.doc(KHO))['tep'][0]
        self.assertEqual(ho_so._kq(tep), {'q': 'tra', 'ai': 'An', 'luc': self.now + 20, 'ly': 'Thiếu chữ ký', 'n': 2})   # người gửi thấy kết quả
        self.assertIsNone(ho_so._kq({'kq': {'q': 'xoa'}}))
        self.assertIsNone(ho_so._kq(None))

    def test_ma_phieu_khong_de_phieu_cu(self):
        import ho_so
        nha = os.path.join(KHO, 'Nhan-vien', 'An')
        self.conf['nguoi_duyet'] = ['An']
        mc.duyet.dv_ghi_rieng('An', self.now)
        cu = ho_so._SO_PHIEU[0]
        a = ho_so.gui_duyet(nha, self.id_b, self.sha(self.id_b), 'duyet', '', self.now)
        ho_so._SO_PHIEU[0] = cu                                                   # như Bàn Việc vừa chạy lại: bộ đếm về chỗ cũ
        b = ho_so.gui_duyet(nha, self.id_b, self.sha(self.id_b), 'tra', 'Sai số', self.now)
        self.assertNotEqual(a, b)
        self.assertEqual(len(os.listdir(self.hop('An', 'duyet-gui'))), 2)

    def test_cong_api_duyet(self):
        nha = os.path.join(KHO, 'Nhan-vien', 'An')
        cu = (dict(giao_dien.S), giao_dien.H._tk)
        giao_dien.S.update(thu_muc=nha, ban_moi=False)
        giao_dien.H._tk = lambda self: {'quyen': []}
        sv = giao_dien.Sv(('127.0.0.1', 0), giao_dien.H)
        threading.Thread(target=sv.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (sv.shutdown(), sv.server_close(), giao_dien.S.clear(), giao_dien.S.update(cu[0]), setattr(giao_dien.H, '_tk', cu[1])))
        goc = 'http://127.0.0.1:%d' % sv.server_address[1]

        def gui(than):
            req = urllib.request.Request(goc + '/api/duyet', data=json.dumps(than).encode('utf-8'), headers={'Content-Type': 'application/json', 'X-Tram': '1'}, method='POST')
            with urllib.request.urlopen(req, timeout=10) as r:
                return json.loads(r.read().decode('utf-8'))
        than = {'lenh': 'duyet', 'tep': self.id_b, 'sha': self.sha(self.id_b)}
        self.assertIn('không có quyền', gui(than)['loi'])
        self.conf['nguoi_duyet'] = ['An']
        mc.duyet.dv_ghi_rieng('An', self.now)
        self.assertEqual(len(giao_dien._duyet_xem()['ds']), 1)
        self.assertIn('lý do', gui(dict(than, lenh='tra'))['loi'])
        j = gui(than)
        self.assertTrue(j['ok'])
        self.assertTrue(os.path.isfile(self.hop('An', 'duyet-gui', j['ma'] + '.json')))

class MauHopThuDuyet(unittest.TestCase):
    """tests/mau-hop-thu: mẫu duyet.json, duyet-gui, duyet-tra (GIAO-THUC mục 17f); hai bên cùng đọc được."""

    def test_hai_ben_cung_hieu_mau(self):
        import ho_so
        goc = tempfile.mkdtemp(dir=TMP)
        shutil.copytree(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mau-hop-thu', '_hop-thu'), os.path.join(goc, ho_so.HOP_THU))
        d = ho_so.doc_duyet(goc)
        self.assertEqual((len(d['ds']), d['ds'][0]['ban'], len(d['so_lay'])), (1, 'Binh', 2))
        with open(os.path.join(goc, ho_so.HOP_THU, 'duyet-gui', 'dv-20261202-100000-001.json'), encoding='utf-8') as f:
            p = dv_quy.doc_phieu(json.load(f))
        self.assertEqual((p['q'], p['ly'], p['sha']), ('tra', 'Thiếu chữ ký bên B', d['ds'][0]['sha']))
        self.assertEqual(ho_so.tra_duyet(goc)[0]['tt'], 'nhan')