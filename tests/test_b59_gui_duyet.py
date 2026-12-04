# -*- coding: utf-8 -*-
"""B59: luồng duyệt trọn vẹn, chạy mã thật của cả hai phía với thư mục tạm.

Nhân viên (Binh) bấm Gửi sếp duyệt: Bàn Việc chuyển file trong thư mục bàn trên ổ Drive của máy sang 2_ChoDuyet và báo máy chủ kéo ngay.
Máy chủ kéo về (sổ phiên bản), người duyệt (An) thấy file trong duyet.json, duyệt hay trả lại; Binh thấy kết quả trong ban-nay.json.
Ba đường: gửi → duyệt; gửi → trả lại → sửa → gửi lại → duyệt; sửa sau khi duyệt. Bàn không có quyền không có màn duyệt và phiếu của nó bị bỏ."""
from khung import *  # noqa: F401,F403
from thienkhu import duyet as dv_quy, phien_ban  # noqa: E402
import test_duyet  # noqa: E402
import bo_file  # noqa: E402
import gui_duyet  # noqa: E402
import ho_so  # noqa: E402

LAM = test_duyet.LAM
TEN = 'HD_KhachA_2026-12-04.txt'


class LoDriveB59:
    """Lượt kiểm Drive giả: thư mục bàn trên "ổ Drive" tạm, đủ ba ngăn như máy thật (lo_drive.thu_muc_lam trả ngăn 1_DangLam)."""

    def __init__(self, ban):
        self.ban = ban

    def thu_muc_lam(self, tk):
        return os.path.join(self.ban, '1_DangLam')


class B59(test_duyet.NenDuyet):
    def setUp(self):
        super().setUp()
        self.conf['nguoi_duyet'] = ['An']
        self.id = 'B59fileBBBB%d' % id(self)
        self.ban = tempfile.mkdtemp(dir=TMP)                               # thư mục bàn Binh trên ổ Drive của máy Binh
        for n in ('1_DangLam', '2_ChoDuyet', '3_DaXong'):
            os.makedirs(os.path.join(self.ban, n))
        self.p = os.path.join(self.ban, '1_DangLam', TEN)
        with open(self.p, 'w', encoding='utf-8') as f:
            f.write('Bên A: Khách A\nGiá: 10\n')
        self.nha_b, self.nha_a = os.path.join(KHO, 'Nhan-vien', 'Binh'), os.path.join(KHO, 'Nhan-vien', 'An')
        self.t = self.now
        gui_duyet.THEO.clear()

    # ---- máy chủ giả lập lượt kéo Drive: chép file từ "ổ Drive" của Binh vào kho, ghi sổ phiên bản, dựng danh sách file của bàn ----
    def keo(self):
        self.t += 60
        tep = []
        for n, ngan in (('1_DangLam', 'lam'), ('2_ChoDuyet', 'cho')):
            for ten in os.listdir(os.path.join(self.ban, n)):
                dr = '%s/Binh/%s/%s' % (LAM, n, ten)
                q = os.path.join(KHO, self.rel(dr))
                os.makedirs(os.path.dirname(q), exist_ok=True)
                shutil.copyfile(os.path.join(self.ban, n, ten), q)
                os.utime(q, (self.t, self.t))
                phien_ban.ghi(KHO, {self.id: (self.rel(dr), dr)}, self.t)
                cu = next((x for x in self.ngan['Binh']['tep'] if x['ma'] == self.id), None)
                tep.append({'ma': self.id, 'ten': ten, 'ngan': ngan, 'duong': '%s/%s' % (n, ten), 'tu': cu['tu'] if cu and cu['ngan'] == ngan else self.t})
        self.ngan['Binh']['tep'] = tep
        mc.duyet.DV_GHI.clear()
        mc.duyet.dv_ghi_rieng('An', self.t)

    def drive_binh(self):
        """Phần Drive của ban-nay.json máy chủ ghi cho Binh (kèm kết quả duyệt)."""
        return mc.duyet.dv_kq({'tep': self.ngan['Binh']['tep']}, phien_ban.doc(KHO))

    def kq_binh(self):
        return ho_so._kq(self.drive_binh()['tep'][0])

    def cho_an(self):
        return [x for x in ho_so.doc_duyet(self.nha_a)['ds'] if x['tep'] == self.id]

    def quyet(self, q, ly=''):
        x = self.cho_an()[0]
        ma = ho_so.gui_duyet(self.nha_a, self.id, x['sha'], q, ly, self.t)
        self.t += 5
        mc.duyet.dv_tick(self.t)
        tra = [x for x in ho_so.tra_duyet(self.nha_a) if x['ma'] == ma]
        self.assertEqual([x['tt'] for x in tra], ['nhan'], tra)
        self.keo()

    def test_gui_tra_lai_sua_gui_lai_duyet_roi_sua_sau_duyet(self):
        self.keo()
        self.assertEqual(self.cho_an(), [])                                       # còn ở Đang làm: chưa vào hàng chờ của ai
        ten = gui_duyet.chuyen(self.ban, self.drive_binh(), self.id)              # Binh bấm Gửi sếp duyệt
        self.assertEqual(ten, TEN)
        self.assertFalse(os.path.exists(self.p))
        self.assertTrue(os.path.isfile(os.path.join(self.ban, '2_ChoDuyet', TEN)))
        self.assertTrue(bo_file.bao(self.nha_b, ten, self.t))                     # máy chủ được báo kéo ngay (B57)
        self.assertIn(TEN, [x['ten'] for x in hop_thu.bo_file(KHO, 'Binh', self.t)])
        self.keo()
        x = self.cho_an()[0]
        self.assertEqual((x['ban'], x['ten'], x['kq']), ('Binh', TEN, None))      # sếp thấy: của ai, tên, chưa xét
        self.assertIn('Giá: 10', x['xem'])                                        # xem trước nội dung
        self.assertIsNone(self.kq_binh())
        # sếp trả lại kèm lý do: Binh thấy Bị từ chối và lý do
        self.quyet('tra', 'Thiếu chữ ký')
        self.assertEqual((self.kq_binh()['q'], self.kq_binh()['ly']), ('tra', 'Thiếu chữ ký'))
        # Binh bấm Sửa và gửi lại: file mở trong Chờ duyệt; lưu lại thì Bàn Việc báo máy chủ kéo ngay
        p = gui_duyet.mo_sua(self.ban, self.drive_binh(), self.id, self.t)
        self.assertEqual(gui_duyet.da_sua(self.t), [])
        with open(p, 'w', encoding='utf-8') as f:
            f.write('Bên A: Khách A\nGiá: 12\nĐã ký\n')
        os.utime(p, (self.t + 30, self.t + 30))
        self.assertEqual(gui_duyet.da_sua(self.t + 31), [TEN])
        self.assertEqual(gui_duyet.da_sua(self.t + 32), [])                       # mỗi lần lưu báo một lần
        self.keo()
        x = self.cho_an()[0]
        self.assertIsNone(x['kq'])                                                # bản mới tự vào lại hàng chờ
        self.assertIn('+Giá: 12', x['khac'])                                      # so khác với bản bị trả lại
        self.assertIsNone(self.kq_binh())                                         # bị trả lại rồi sửa: chỉ là chờ duyệt, không phải "sửa sau duyệt"
        self.quyet('duyet')
        self.assertEqual((self.kq_binh()['q'], self.kq_binh()['ai']), ('duyet', 'An'))
        # sửa sau khi duyệt: bản mới chưa ai xét, lần xét gần nhất là duyệt
        with open(os.path.join(self.ban, '2_ChoDuyet', TEN), 'a', encoding='utf-8') as f:
            f.write('Thêm dòng\n')
        self.keo()
        k = self.kq_binh()
        self.assertEqual((k['q'], k['ai'], k['n']), ('sua', 'An', 3))
        self.assertIsNone(self.cho_an()[0]['kq'])                                 # và lại chờ người duyệt
        # nhật ký duyệt của máy chủ: ai xét gì, lúc nào, mới nhất trước
        nk = dv_quy.nhat_ky({'tep': {self.id: phien_ban.doc(KHO)['tep'][self.id]}}, tai_lieu.chu_drive(KHO), lambda t: t)     # kho dùng chung giữa các bài: chỉ tệp của bài này
        self.assertEqual([(x['q'], x['ai'], x['ban'], x['ly']) for x in nk], [('duyet', 'An', 'Binh', ''), ('tra', 'An', 'Binh', 'Thiếu chữ ký')])
        self.assertGreater(nk[0]['luc'], nk[1]['luc'])

    def test_gui_roi_duyet_ngay_va_ban_khong_quyen(self):
        self.keo()
        gui_duyet.chuyen(self.ban, self.drive_binh(), self.id)
        self.keo()
        self.quyet('duyet')
        self.assertEqual(self.kq_binh()['q'], 'duyet')
        # Binh không có quyền: không có duyet.json, không có màn duyệt, phiếu tự ghi không được xét
        self.assertEqual(mc.duyet.dv_noi_dung('Binh', self.t), {'v': 1, 'quyen': False})
        mc.duyet.dv_ghi_rieng('Binh', self.t)
        self.assertIsNone(ho_so.doc_duyet(self.nha_b))
        with self.assertRaises(ValueError):
            ho_so.gui_duyet(self.nha_b, self.id, self.cho_an()[0]['sha'], 'duyet', '', self.t)
        self.phieu('Binh', 'dv-20261204-120000-001', self.id, self.cho_an()[0]['sha'], 'tra', 'Tự trả lại')
        mc.duyet.dv_tick(self.t + 5)
        self.assertFalse(os.path.exists(self.hop('Binh', 'duyet-tra')))           # bàn không quyền: phiếu không được đọc
        self.assertEqual(self.kq_binh()['q'], 'duyet')

    def test_chuyen_an_toan(self):
        self.keo()
        d = self.drive_binh()
        with self.assertRaises(ValueError):
            gui_duyet.chuyen(self.ban, d, 'khong-co-ma-nay')
        for duong in ('../ngoai.txt', '1_DangLam/../../ngoai.txt', 'C:/Windows/win.ini', ''):
            with self.assertRaises(ValueError, msg=duong):                        # dữ liệu từ máy chủ không đưa được ra ngoài thư mục bàn
                gui_duyet.chuyen(self.ban, {'tep': [dict(d['tep'][0], duong=duong)]}, self.id)
        with open(os.path.join(self.ban, '2_ChoDuyet', TEN), 'w', encoding='utf-8') as f:
            f.write('bản khác cùng tên\n')
        self.assertEqual(gui_duyet.chuyen(self.ban, d, self.id), 'HD_KhachA_2026-12-04 (2).txt')    # không đè file đang có
        with open(os.path.join(self.ban, '2_ChoDuyet', TEN), encoding='utf-8') as f:
            self.assertEqual(f.read(), 'bản khác cùng tên\n')
        with self.assertRaises(ValueError):                                       # file đã chuyển: danh sách cũ không còn đúng chỗ
            gui_duyet.chuyen(self.ban, d, self.id)
        self.keo()
        with self.assertRaises(ValueError):                                       # đã ở Chờ duyệt
            gui_duyet.chuyen(self.ban, {'tep': [x for x in self.drive_binh()['tep'] if x['ngan'] == 'cho']}, self.id)
        with self.assertRaises(ValueError):                                       # thiếu ngăn Chờ duyệt: không tạo thư mục trên Drive
            gui_duyet.ngan_cho(os.path.join(self.ban, '1_DangLam'))

    def test_hang_cho_qua_han_len_can_de_y(self):
        self.keo()
        gui_duyet.chuyen(self.ban, self.drive_binh(), self.id)
        self.keo()
        so = phien_ban.doc(KHO)
        self.assertEqual(dv_quy.qua_han(so, self.ngan, self.t + 86400, 2), [])
        self.assertEqual([x[:2] for x in dv_quy.qua_han(so, self.ngan, self.t + 3 * 86400, 2) if x[1] == TEN], [('Binh', TEN)])
        cu = mc.duyet._ngan
        mc.duyet._ngan = lambda now: {'Binh': self.ngan['Binh']}     # tệp mẫu của An (NenDuyet) cũng đã chờ lâu: chỉ xét bàn Binh
        self.addCleanup(setattr, mc.duyet, '_ngan', cu)
        mc.duyet.DV_NHO['luc'] = 0
        w = mc.duyet.dv_can_de_y(self.t + 3 * 86400)
        self.assertEqual((w[0]['ma'], w[0]['muc']), ('cho-duyet-qua-han', 'vua'))
        self.assertIn('Binh', w[0]['text'])
        self.conf['nguoi_duyet'] = []                                             # không ai được giao duyệt: mức cao, nói rõ cách sửa
        mc.duyet.DV_NHO['luc'] = 0
        self.assertEqual(mc.duyet.dv_can_de_y(self.t + 3 * 86400)[0]['muc'], 'cao')
        self.conf['han_cho_duyet_ngay'] = 5
        mc.duyet.DV_NHO['luc'] = 0
        self.assertEqual(mc.duyet.dv_can_de_y(self.t + 3 * 86400), [])
        self.conf['nguoi_duyet'] = ['An']
        self.quyet('duyet')                                                       # đã xét thì thôi quá hạn
        self.assertEqual([x for x in dv_quy.qua_han(phien_ban.doc(KHO), self.ngan, self.t + 9 * 86400, 2) if x[1] == TEN], [])

    def test_cong_gui_duyet_va_bo_vao_gui_duyet_luon(self):
        """Cổng /api/gui-duyet và /api/up-drive (X-Gui-Duyet) của Bàn Việc thật, đi qua HTTP."""
        self.keo()
        cu = (dict(giao_dien.S), giao_dien.H._tk)
        giao_dien.S.update(thu_muc=self.nha_b, ban_moi=False, lo_drive=LoDriveB59(self.ban))
        giao_dien.H._tk = lambda self: {'quyen': []}
        sv = giao_dien.Sv(('127.0.0.1', 0), giao_dien.H)
        threading.Thread(target=sv.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (sv.shutdown(), sv.server_close(), giao_dien.S.clear(), giao_dien.S.update(cu[0]), setattr(giao_dien.H, '_tk', cu[1])))
        os.makedirs(os.path.join(self.nha_b, '_hop-thu'), exist_ok=True)
        with open(os.path.join(self.nha_b, '_hop-thu', 'ban-nay.json'), 'w', encoding='utf-8') as f:
            json.dump({'ten': 'Binh', 'drive': self.drive_binh()}, f, ensure_ascii=False)
        url = 'http://127.0.0.1:%d/api/' % sv.server_address[1]

        def goi(cong, than, dau=None):
            h = {'X-Tram': '1', 'Content-Type': 'application/json'}
            h.update(dau or {})
            r = urllib.request.urlopen(urllib.request.Request(url + cong, data=than if isinstance(than, bytes) else json.dumps(than).encode(), headers=h), timeout=10)
            return json.loads(r.read().decode('utf-8'))
        self.assertIn('loi', goi('gui-duyet', {'lenh': 'xoa', 'tep': self.id}))
        self.assertIn('loi', goi('gui-duyet', {'lenh': 'gui', 'tep': 'ma-la-khong-co'}))
        self.assertIn('loi', goi('gui-duyet', {'lenh': 'sua', 'tep': self.id}))   # chưa ở Chờ duyệt thì không có "sửa và gửi lại"
        r = goi('gui-duyet', {'lenh': 'gui', 'tep': self.id})
        self.assertEqual((r.get('ok'), r.get('ten')), (True, TEN), r)
        self.assertTrue(os.path.isfile(os.path.join(self.ban, '2_ChoDuyet', TEN)))
        self.assertIn(TEN, [x['ten'] for x in hop_thu.bo_file(KHO, 'Binh', time.time())])
        # bỏ file mới, chọn "Bỏ vào và gửi sếp duyệt luôn": file vào thẳng Chờ duyệt, không vào Đang làm
        moi = 'BG_KhachB_2026-12-04.txt'
        r = goi('up-drive', b'noi dung moi', {'Content-Type': 'application/octet-stream', 'X-Ten': urllib.parse.quote(moi), 'X-Gui-Duyet': '1'})
        self.assertTrue(r.get('ok'), r)
        self.assertTrue(os.path.isfile(os.path.join(self.ban, '2_ChoDuyet', moi)))
        self.assertFalse(os.path.exists(os.path.join(self.ban, '1_DangLam', moi)))
        st = giao_dien.trang_thai_chung({'quyen': []})['tram']
        self.assertNotEqual([x for x in st['up_drive'] if x['ten'] == moi][0]['chang'], 'mat')    # nằm ở Chờ duyệt không phải là đã mất
        self.assertIsNone(st['duyet'])                                            # bàn không quyền: không có màn duyệt
        shutil.rmtree(os.path.join(self.ban, '2_ChoDuyet'))
        r = goi('up-drive', b'x', {'Content-Type': 'application/octet-stream', 'X-Ten': 'a.txt', 'X-Gui-Duyet': '1'})
        self.assertIn('Chờ duyệt', r.get('loi', ''))                              # thiếu ngăn: báo, không tạo thư mục trên Drive
        self.assertFalse(os.path.exists(os.path.join(self.ban, '2_ChoDuyet')))


class B59Trang(unittest.TestCase):
    """Trang Bàn Việc: màn Duyệt chỉ ở bàn người duyệt, nút gửi duyệt không ở bàn người duyệt; cổng mới nằm trong danh sách cổng của trang."""

    def test_trang(self):
        src = os.path.join(HERE, 'src', 'ban-viec')

        def doc(*p):
            with open(os.path.join(src, *p), encoding='utf-8') as f:
                return f.read()
        self.assertIn("duoc:t=>!!t.duyet", doc('man', 'duyet.js'))               # màn Duyệt chỉ có khi máy chủ ghi duyet.json có quyền
        c = doc('man', '_chung.js')
        self.assertIn("sep=!!(t&&t.duyet)", c)
        self.assertIn("return sep?null:{chu:'',nut:['dv-gui','Gửi sếp duyệt']}", c)
        self.assertIn("'gui-duyet'", doc('api.js'))
        self.assertIn("li.hidden=!d;", doc('man', 'chinh.js'))                   # thẻ Chờ duyệt chỉ hiện ở bàn người duyệt
