# -*- coding: utf-8 -*-
"""B44: kênh bàn qua mạng nội bộ. Máy chủ kênh thật (HTTPS, chứng chỉ tự ký) trên 127.0.0.1 và Bàn Việc thật (tram/kenh.py),
hai thư mục tạm: vào bằng mật khẩu rồi thẻ máy, ghim chứng chỉ, chở hộp thư hai chiều, Chung\\Claude, Tai-lieu-nhan; bàn không gửi được
file người dùng hay ghi ra ngoài các mục của mình; chặn địa chỉ ngoài mạng nội bộ, giới hạn lần vào sai; UDP dò tìm."""
from khung import *  # noqa: F401,F403
import base64
import socket
from unittest import mock

import kenh
from thienkhu import chung_chi, kenh_tep, tai_khoan

kb = mc.kenh_ban
MK = 'Thep-vun-2026-tam'
_CC = {}


def chu(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


def chung_chi_thu():
    """Một chứng chỉ cho cả lớp (tạo mất chừng một giây)."""
    if not _CC:
        d = tempfile.mkdtemp(dir=TMP)
        khoa, cc, ma = chung_chi.tao('thu')
        _CC.update(cc=os.path.join(d, 'c.pem'), khoa=os.path.join(d, 'k.pem'), ma=ma)
        viet(_CC['cc'], cc)
        viet(_CC['khoa'], khoa)
    return _CC


class _NenKenh(unittest.TestCase):
    def setUp(self):
        cc = chung_chi_thu()
        self.ma = cc['ma']
        for p in (mock.patch.object(mc.ky_nang_tt, 'ten_ban', lambda: ['An', 'Binh']),
                  mock.patch.object(kb, 'KB_THE', os.path.join(tempfile.mkdtemp(dir=TMP), 'kenh-the.json'))):
            p.start()
            self.addCleanup(p.stop)
        kb._SAI.clear()
        kb._TOC.clear()
        self.srv = kb.MayKenh(('127.0.0.1', 0), kb.ngu_canh_tls(cc['cc'], cc['khoa']))
        self.cong = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        self.hop = os.path.join(KHO, 'Nhan-vien', 'An', '_hop-thu')
        shutil.rmtree(self.hop, ignore_errors=True)
        shutil.rmtree(os.path.join(KHO, 'Nhan-vien', 'An', 'Tai-lieu-nhan'), ignore_errors=True)
        shutil.rmtree(os.path.join(KHO, 'Chung', 'Claude', 'vai'), ignore_errors=True)
        tai_khoan.ghi(KHO, 'An', tai_khoan.soan('An', MK, [], time.time()))
        goc = tempfile.mkdtemp(dir=TMP)
        self.tm = os.path.join(goc, 'Ban-Viec')
        os.makedirs(self.tm)
        self.chung_ban = os.path.join(goc, 'Chung', 'Claude')

    def kenh(self, ma=None):
        return kenh.Kenh(self.tm, bao_ve=lambda b: b[::-1], mo_bao_ve=lambda b: b[::-1],
                         tim=lambda: [('127.0.0.1', {'v': 1, 'ten': '', 'cong': self.cong, 'ma_cc': ma or self.ma})], cong=self.cong)

    def vao(self):
        k = self.kenh()
        k.tim_may_chu()
        k.vao('An', MK)
        return k


class KenhVao(_NenKenh):
    def test_mat_khau_roi_the_may_va_cap_lai_thi_the_cu_het(self):
        k = self.kenh()
        k.tim_may_chu()
        self.assertEqual((k.dia_chi, k.s['ma_cc']), ('127.0.0.1', self.ma))            # lần đầu ghim mã từ câu trả lời dò tìm
        with self.assertRaises(kenh.LoiKenh):
            k.vao('An', 'sai mat khau')
        with self.assertRaises(kenh.LoiKenh):
            k.vao('NhanvienD', MK)                                                            # không có trong kho
        k.vao('An', MK)
        self.assertTrue(k.phien and k.s['the'])
        k2 = kenh.Kenh(self.tm, bao_ve=lambda b: b[::-1], mo_bao_ve=lambda b: b[::-1], tim=lambda: [], cong=self.cong)
        k2.tim_may_chu()                                                                # đã ghim: tìm theo địa chỉ lần trước
        k2.vao()                                                                        # bằng thẻ máy, không cần mật khẩu
        self.assertTrue(k2.phien)
        with open(kb.KB_THE, encoding='utf-8') as f:
            self.assertNotIn(base64.b64decode(k.s['the'])[::-1].decode(), f.read())      # máy chủ chỉ giữ mã băm của thẻ
        tai_khoan.ghi(KHO, 'An', tai_khoan.soan('An', 'Mat-khau-tam-moi', [], time.time() + 5))   # cấp lại mật khẩu
        with self.assertRaises(kenh.LoiKenh):
            k2.vao()

    def test_tai_khoan_khoa_va_vao_sai_nhieu_lan(self):
        k = self.kenh()
        k.tim_may_chu()
        tai_khoan.doi(KHO, 'An', time.time() + 1, khoa=True)
        with self.assertRaises(kenh.LoiKenh):
            k.vao('An', MK)
        tai_khoan.doi(KHO, 'An', time.time() + 2, khoa=False)
        for _ in range(mien.KENH_SAI[0] - 1):
            with self.assertRaises(kenh.LoiKenh):
                k.vao('An', 'sai')
        with self.assertRaises(kenh.LoiKenh) as e:
            k.vao('An', MK)                                                             # đã chạm trần: mật khẩu đúng cũng phải chờ
        self.assertIn('Chờ', str(e.exception))

    def test_ghim_sai_thi_khong_gui_gi(self):
        k = self.kenh(ma='0' * 64)
        with self.assertRaises(kenh.LoiKenh):
            k.tim_may_chu()
        with mock.patch.object(kb, 'vao', side_effect=AssertionError('không được tới máy chủ')):
            with self.assertRaises(kenh.LoiKenh):
                kenh.goi('127.0.0.1', self.cong, '0' * 64, '/ban/vao', {'ban': 'An', 'mat_khau': MK})

    def test_phien_het_va_khong_phien(self):
        k = self.vao()
        k.phien = 'phien-gia-' + 'x' * 30
        self.assertEqual(k._goi('/ban/ke', {'goc': 'hop'})[0], 401)
        k.phien = ''
        self.assertEqual(k._goi('/ban/gui', {'co': {}})[0], 401)

    def test_dia_chi_ngoai_mang_noi_bo_bi_dong_truoc_tls(self):
        for ip, dung in (('192.168.0.143', True), ('10.1.2.3', True), ('172.20.0.5', True), ('127.0.0.1', True), ('::1', True),
                         ('8.8.8.8', False), ('172.32.0.1', False), ('100.64.0.1', False), ('x', False), ('::ffff:192.168.1.2', True)):
            self.assertEqual(mien.ip_noi_bo(ip), dung, ip)
        with mock.patch.object(self.srv.ngu_canh, 'wrap_socket', side_effect=AssertionError('không bắt tay')):
            self.srv.finish_request(mock.Mock(), ('8.8.8.8', 4444))


class KenhCho(_NenKenh):
    def test_cho_hop_thu_hai_chieu_chung_va_tai_lieu_nhan(self):
        k = self.vao()
        ma = hop_thu.dat_viec(KHO, 'An', 'Soạn báo giá', datetime.datetime.now())
        viet(os.path.join(self.hop, 'ban-nay.json'), '{"v": 1}')
        chung = os.path.join(KHO, 'Chung', 'Claude')
        viet(os.path.join(chung, 'vai', 'ke-toan', 'VAI.md'), '# Vai kế toán\n')
        viet(os.path.join(KHO, 'Nhan-vien', 'An', 'Tai-lieu-nhan', 'Hợp đồng 01.txt'), 'bản được duyệt')
        hb = os.path.join(self.tm, '_hop-thu')
        cu = time.time() - 120
        viet(os.path.join(hb, 'trang-thai', 'claude-1.json'), '{"ten": "claude-1"}')
        os.utime(os.path.join(hb, 'trang-thai', 'claude-1.json'), (cu, cu))
        viet(os.path.join(self.tm, 'Hop dong rieng.docx'), 'file người dùng')
        viet(os.path.join(hb, 'gop-y', 'anh.png'), 'không phải .json')
        k.luot()
        p = os.path.join(self.hop, 'trang-thai', 'claude-1.json')
        self.assertEqual(chu(p), '{"ten": "claude-1"}')
        self.assertAlmostEqual(os.path.getmtime(p), cu, delta=2)                        # giữ giờ sửa: máy chủ biết trợ lý còn chạy theo giờ này
        self.assertTrue(os.path.isfile(os.path.join(hb, 'viec-moi', ma + '.md')))
        self.assertTrue(os.path.isfile(os.path.join(hb, 'ban-nay.json')))
        self.assertEqual(sorted(os.listdir(os.path.join(hb, 'tai-khoan'))), sorted(os.listdir(os.path.join(self.hop, 'tai-khoan'))))
        self.assertEqual(chu(os.path.join(self.chung_ban, 'vai', 'ke-toan', 'VAI.md')), '# Vai kế toán\n')
        self.assertTrue(os.path.isfile(os.path.join(self.tm, 'Tai-lieu-nhan', 'Hợp đồng 01.txt')))
        ten_may_chu = [f for _r, _d, fs in os.walk(os.path.join(KHO, 'Nhan-vien', 'An')) for f in fs]
        self.assertFalse({'Hop dong rieng.docx', 'anh.png'} & set(ten_may_chu))      # không bao giờ gửi file người dùng
        # bàn nhận việc: dời sang dang-lam; lượt sau máy chủ thấy đang làm, lượt sau nữa bỏ bản chờ, không gửi lại
        os.makedirs(os.path.join(hb, 'dang-lam', 'claude-1'))
        os.replace(os.path.join(hb, 'viec-moi', ma + '.md'), os.path.join(hb, 'dang-lam', 'claude-1', ma + '.md'))
        k.luot()
        self.assertTrue(os.path.isfile(os.path.join(self.hop, 'dang-lam', 'claude-1', ma + '.md')))
        k.luot()
        self.assertFalse(os.path.exists(os.path.join(self.hop, 'viec-moi', ma + '.md')))
        self.assertFalse(os.path.exists(os.path.join(hb, 'viec-moi', ma + '.md')))
        self.assertEqual([t['state'] for t in hop_thu.doc(KHO, 'An', time.time())['tasks']], [mien.DANG_LAM])
        # làm xong: dời sang viec-xong; máy chủ bỏ bản đang làm của mình
        os.makedirs(os.path.join(hb, 'viec-xong', 'claude-1'))
        os.replace(os.path.join(hb, 'dang-lam', 'claude-1', ma + '.md'), os.path.join(hb, 'viec-xong', 'claude-1', ma + '.md'))
        k.luot()
        self.assertFalse(os.path.exists(os.path.join(self.hop, 'dang-lam', 'claude-1', ma + '.md')))
        self.assertEqual([t['state'] for t in hop_thu.doc(KHO, 'An', time.time())['tasks']], [mien.XONG])
        # máy chủ bỏ một tệp của mình ở Chung: bàn bỏ bản chưa ai sửa
        os.remove(os.path.join(chung, 'vai', 'ke-toan', 'VAI.md'))
        k.luot()
        self.assertFalse(os.path.exists(os.path.join(self.chung_ban, 'vai', 'ke-toan', 'VAI.md')))

    def test_ban_khong_ghi_ra_ngoai_muc_cua_minh(self):
        k = self.vao()
        bay = {'../ngoai.json': 'x', 'tai-khoan/999999999999999.json': '{"kieu": "gia"}', 'ban-nay.json': '{}', 'dang-lam/a/Hop dong.docx': 'x',
               'trang-thai/../../x.json': 'x', 'gop-y/CON.json': 'x', 'xin/' + 'a' * 130 + '.json': 'x', 'gop-y/lon.json': 'x' * (mien.KENH_TEP_B + 1)}
        bay_gio = {'gop-y/nan.json': [base64.b64encode(b'{}').decode(), float('nan')], 'gop-y/am.json': [base64.b64encode(b'{}').decode(), -5]}
        self.assertEqual(k._goi('/ban/gui', {'gui': bay_gio})[0], 200)
        code, _d = k._goi('/ban/gui', {'gui': {p: [base64.b64encode(v.encode()).decode(), time.time()] for p, v in bay.items()}})
        self.assertEqual(code, 200)
        self.assertEqual(kenh_tep.ke(self.hop, 'hop', 'B'), {})
        self.assertFalse(os.path.exists(os.path.join(self.hop, 'tai-khoan', '999999999999999.json')))
        self.assertFalse(os.path.exists(os.path.join(KHO, 'Nhan-vien', 'An', 'ngoai.json')))
        self.assertFalse(os.path.exists(os.path.join(self.hop, 'ban-nay.json')))
        self.assertEqual(k._goi('/ban/lay', {'goc': 'hop', 'duong': '../Hop dong 01.docx'})[0], 404)   # không đọc ra ngoài hộp thư
        self.assertEqual(k._goi('/ban/lay', {'goc': 'chung', 'duong': '../../Nhan-vien/An/Hop dong 01.docx'})[0], 404)
        self.assertEqual(k._goi('/ban/ke', {'goc': 'Nhan-vien'})[0], 400)

    def test_viec_tra_ve_khong_bi_xoa_theo_ban_ke_va_su_kien_tram(self):
        k = self.vao()
        hb = os.path.join(self.tm, '_hop-thu')
        viet(os.path.join(hb, 'viec-moi', 'tra-ve-1.md'), '---\nma: tra-ve-1\n---\nViệc trả về\n')
        dau = mc.su_kien_tram.tu_dau(None)
        viet(os.path.join(hb, 'xin', 'tl-1.json'), '{"hoi": "hợp đồng Tân Tiến"}')
        k.gui_len()
        k.gui_len()
        self.assertTrue(os.path.isfile(os.path.join(self.hop, 'viec-moi', 'tra-ve-1.md')))
        moi = [e for _, e in mc.su_kien_tram.sau(dau)]
        self.assertEqual([(e['loai'], e['viec']) for e in moi], [('tram-gui', 'tim')])
        self.assertNotIn('Tân Tiến', json.dumps(moi, ensure_ascii=False))
        ma = hop_thu.dat_viec(KHO, 'An', 'Việc mới', datetime.datetime.now())
        k.gui_len()                                                                     # bàn chưa có việc mới: bản kê không được xoá nó
        self.assertTrue(os.path.isfile(os.path.join(self.hop, 'viec-moi', ma + '.md')))

    def test_tin_muc_21_qua_kenh_dang_chay(self):
        kenh._K.clear()
        with self.assertRaises(kenh.LoiKenh):
            kenh.gui('ky_nang_ds', {})                                                    # chưa có kênh chạy: luat_ky_nang thử lại sau
        k = self.vao()
        kenh._K['k'] = k
        self.addCleanup(kenh._K.clear)
        goi = []
        with mock.patch.object(mc.ky_nang_tt, 'kenh', lambda ban, loai, d: goi.append((ban, loai, d)) or {'ds': []}):
            self.assertEqual(kenh.gui('ky_nang_ds', {'dang_dung': {}}), {'ds': []})
        self.assertEqual(goi, [('An', 'ky_nang_ds', {'dang_dung': {}})])              # máy chủ biết bàn theo phiên, không theo lời bàn
        k.phien = 'phien-gia-' + 'x' * 30
        with self.assertRaises(kenh.LoiKenh):
            kenh.gui('ky_nang_ds', {})

    def test_mat_mang_thi_tep_cho_nam_yen_va_lan_sau_gui(self):
        k = self.vao()
        hb = os.path.join(self.tm, '_hop-thu')
        self.srv.shutdown()
        self.srv.server_close()
        viet(os.path.join(hb, 'gop-y', 'g1.json'), '{"chu": "Nút in khó thấy"}')
        with self.assertRaises((kenh.LoiKenh, OSError)):
            k.luot()
        self.assertTrue(os.path.isfile(os.path.join(hb, 'gop-y', 'g1.json')))        # chưa gửi được thì vẫn nằm đó
        cc = chung_chi_thu()
        srv2 = kb.MayKenh(('127.0.0.1', 0), kb.ngu_canh_tls(cc['cc'], cc['khoa']))
        threading.Thread(target=srv2.serve_forever, daemon=True).start()
        self.addCleanup(srv2.server_close)
        self.addCleanup(srv2.shutdown)
        k.s['cong'] = srv2.server_address[1]
        k.dia_chi, k.phien = '', ''
        k.luot()
        self.assertTrue(os.path.isfile(os.path.join(self.hop, 'gop-y', 'g1.json')))

    def test_vong_bao_chua_ket_noi(self):
        k = self.kenh(ma='1' * 64)
        k.s['ma_cc'] = '1' * 64
        k.tim = lambda: []
        dung = threading.Event()
        with mock.patch.object(kenh._DANH, 'wait', lambda t: dung.set()):
            kenh.chay(self.tm, dung=dung, k=k)
        self.assertFalse(kenh.KT['noi'])
        self.assertTrue(kenh.KT['loi'])

    def test_vong_song_qua_loi_la(self):
        """B91: lỗi ngoài danh sách bắt (máy chủ trả JSON lạ, lỗi mã) từng làm luồng kênh chết hẳn: bàn mất kênh khác mạng tới khi mở lại."""
        k = self.kenh(ma='1' * 64)
        lan, ghi, dung = [], [], threading.Event()

        def luot():
            lan.append(1)
            if len(lan) == 1:
                raise TypeError('máy chủ trả dạng lạ')

        loi = []

        def cho(t):
            loi.append(kenh.KT['loi'])
            if len(lan) >= 2:
                dung.set()
        k.luot = luot
        with mock.patch.object(kenh._DANH, 'wait', cho):
            kenh.chay(self.tm, dung=dung, k=k, ghi=ghi.append)
        self.assertEqual(len(lan), 2)                  # lượt sau vẫn chạy
        self.assertEqual(loi[0], 'TypeError')          # B151: trạng thái chỉ mang tên loại lỗi, thông điệp chỉ vào nhật ký máy
        self.assertTrue(kenh.KT['noi'])
        self.assertTrue(any('TypeError' in x for x in ghi), ghi)


class KenhKhac(unittest.TestCase):
    def test_bang_ben_duoc_ghi_khop_hai_ben(self):
        self.assertEqual((kenh.GOC, kenh.HOP_H, kenh.HOP_B, kenh.HOP_HAI, kenh.HOP_BO, kenh.TEP_B, kenh.CONG),
                         (mien.KENH_GOC, mien.KENH_HOP_H, mien.KENH_HOP_B, mien.KENH_HOP_HAI, mien.KENH_HOP_BO, mien.KENH_TEP_B, mien.KENH_CONG))
        for d in ('trang-thai/a.json', '../x.json', 'viec-moi/a.md', 'tai-khoan/1.json', 'vai/CON.md', 'a/b/c/d/e.json', 'gop-y/x.docx'):
            for goc in mien.KENH_GOC:
                for ben in 'HB':
                    self.assertEqual(kenh.duong(goc, d, ben), mien.kenh_duong(goc, d, ben), (goc, d, ben))
        self.assertNotEqual(mien.KENH_CONG, 8765)
        self.assertFalse(set(mien.KENH_HOP_H) & set(mien.KENH_HOP_B))

    def test_ke_hoach_nhan(self):
        may = {'viec-moi/a.md': ['s1', 1, 1], 'ban-nay.json': ['s2', 1, 1], 'tra/t.json': ['s3', 1, 1]}
        so = {'viec-moi/a.md': 's1', 'ban-nay.json': 's2', 'tra/t.json': 's3', 'huy/cu.md': 's4'}
        lay, xoa, bo, so_moi = kenh.ke_hoach_nhan('hop', may, so, {'huy/cu.md': 's4'})
        self.assertEqual((lay, xoa, bo), (['ban-nay.json'], ['huy/cu.md'], ['tra/t.json', 'viec-moi/a.md']))
        self.assertNotIn('huy/cu.md', so_moi)
        self.assertEqual(kenh.ke_hoach_nhan('nhan', {'a.pdf': ['s', 1, 1]}, {'a.pdf': 's'}, {})[:3], ([], [], []))   # người dùng dời đi: để yên
        self.assertEqual(kenh.ke_hoach_nhan('chung', {'a.md': ['s', 1, 1]}, {'a.md': 's'}, {})[0], ['a.md'])        # Chung: lấy lại
        self.assertEqual(kenh.ke_hoach_nhan('chung', {}, {'a.md': 's'}, {'a.md': 'sua'})[1], [])                     # bản đã sửa: không xoá

    def test_udp_do_tim(self):
        u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        u.bind(('127.0.0.1', 0))
        u.settimeout(0.2)
        dung = threading.Event()
        threading.Thread(target=kb.tra_loi_tim, args=(u, 'a' * 64, dung), daemon=True).start()
        self.addCleanup(u.close)
        self.addCleanup(dung.set)
        ra = kenh.do_tim(1.0, cong=u.getsockname()[1])
        self.assertTrue(ra)
        self.assertEqual((ra[0][0], ra[0][1]['ma_cc'], ra[0][1]['cong']), ('127.0.0.1', 'a' * 64, kb.KB_CONG))

    def test_chung_chi_nap_duoc_va_ghim(self):
        cc = chung_chi_thu()
        with open(cc['cc'], encoding='ascii') as f:
            self.assertEqual(chung_chi.ma_bam(chung_chi.der(f.read())), cc['ma'])
        kb.ngu_canh_tls(cc['cc'], cc['khoa'])                                            # OpenSSL nạp được

    def test_tat_mac_dinh_va_khong_trung_cong_dieu_hanh(self):
        self.assertFalse(kb.KB_BAT)
        self.assertIsNone(kb.kb_loop())
        with mock.patch.object(kb, 'KB_BAT', True), mock.patch.object(kb, 'KB_CONG', mc.nen.PORT):
            kb.kb_loop()
            self.assertIn('trùng', kb.tinh_trang()['loi'])
        kb.KB['loi'] = ''
        with urllib.request.urlopen(BASE + '/api/state', timeout=30) as r:
            s = json.loads(r.read().decode('utf-8'))
        self.assertEqual(sorted(s['kenh_ban']), ['ban', 'bat', 'chay', 'cong', 'loi', 'ma_cc'])

    def test_kiem_mat_khau_may_chu_theo_luat_ban_viec(self):
        kho = tempfile.mkdtemp(dir=TMP)
        now = time.time()
        tk = tai_khoan.soan('NhanvienD', 'Tam-123456', [], now)
        tai_khoan.ghi(kho, 'NhanvienD', tk)
        self.assertTrue(tai_khoan.kiem(kho, 'NhanvienD', 'Tam-123456'))
        self.assertIsNone(tai_khoan.kiem(kho, 'NhanvienD', 'sai'))
        muoi = '00' * 16
        viet(os.path.join(kho, 'Nhan-vien', 'NhanvienD', '_hop-thu', 'mat-khau', '%015d.json' % int(now * 1000)),
             json.dumps({'kieu': tai_khoan.KIEU, 'vong': 100000, 'muoi': muoi, 'bam': tai_khoan.bam('Rieng-cua-NhanvienD', muoi, 100000), 'goc': tk['cap']}))
        self.assertTrue(tai_khoan.kiem(kho, 'NhanvienD', 'Rieng-cua-NhanvienD'))
        self.assertIsNone(tai_khoan.kiem(kho, 'NhanvienD', 'Tam-123456'))                    # đã đặt mật khẩu riêng: mật khẩu tạm hết tác dụng
        tai_khoan.ghi(kho, 'NhanvienD', tai_khoan.soan_tu_dat('NhanvienD', now + 5))
        self.assertIsNone(tai_khoan.kiem(kho, 'NhanvienD', ''))                               # bàn tự đăng ký chưa đặt mật khẩu: không vào được kênh

if __name__ == '__main__':
    unittest.main()
