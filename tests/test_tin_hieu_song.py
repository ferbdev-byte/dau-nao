# -*- coding: utf-8 -*-
"""Tín hiệu sống phía máy chủ: đọc tệp tình trạng do lính canh ghi (nen.doc_tin_hieu_song), biết khoá đã đặt hay chưa mà không giữ địa chỉ
(nen.tin_hieu_song_dat), bảng quyết định và chữ (mien.tin_hieu_song), mục Cần để ý (mien.tin_hieu_song_can_de_y), lắp ráp vào /api/state và
attention() có bọc lỗi. Hợp đồng: specs/002-tin-hieu-song/contracts/tep-trang-thai.md và api-state.md.
Không gọi mạng, không đọc %APPDATA%\\TrungTam thật (khung đặt APPDATA = thư mục tạm), không đụng tệp thật trong van-phong.
Chạy riêng: python van-phong/test_server.py test_tin_hieu_song"""
from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)

NOW = 1795000000

LY_DO = {
    'linh-canh': 'lính canh không chạy',
    'chua-doc-duoc': 'chưa đọc được tình trạng lính canh ghi',
    'chua-dat': 'chưa đặt địa chỉ',
    'sai-cho': 'khoá đặt sai chỗ (trong tệp cấu hình của kho)',
    'khong-hop-le': 'địa chỉ không hợp lệ',
    'ban-cu': 'lính canh đang chạy là bản cũ, chưa gửi tín hiệu sống',
    'chua-gui-duoc': 'đã bật hơn 10 phút mà chưa gửi được lần nào',
}
LOI = {'tu-choi': 'không kết nối được', 'qua-gio': 'quá 10 giây không trả lời', 'ten-mien': 'không tìm được địa chỉ máy',
       'chua-xong': 'lần gửi trước chưa xong', 'khac': 'lỗi khác'}
HD = ' Xem docs\\HUONG-DAN-TIN-HIEU-SONG.md.'
CAN_DE_Y = {   # (text, goi_y) của mục Cần để ý theo contracts/api-state.md
    'chua-chay': ('Đã đặt địa chỉ tín hiệu sống nhưng lính canh đang chạy là bản cũ: nếu máy host tắt sẽ không ai được báo.',
                  'Chạy lại lính canh: tắt tiến trình pythonw đang chạy canh-gac.pyw rồi mở lại van-phong\\canh-gac.pyw từ Explorer '
                  '(không mở từ cửa sổ của ứng dụng Claude), hoặc đăng xuất rồi đăng nhập lại Windows.' + HD),
    'gui-loi': ('Tín hiệu sống đã bật hơn 10 phút mà chưa gửi được lần nào: dịch vụ canh ngoài sẽ báo nhầm là máy host im lặng.',
                'Lỗi lần cuối: không kết nối được. Kiểm địa chỉ đã dán (đúng địa chỉ ping lấy trên dịch vụ ngoài) và mạng của máy host.' + HD),
    'sai-cho': ('Địa chỉ tín hiệu sống đang nằm trong tệp cấu hình của kho nên chưa được dùng.',
                'Chuyển khoá tin_hieu_song_url sang %APPDATA%\\TrungTam\\cau-hinh.json (tự mở bằng Notepad) và xoá khỏi '
                'C:\\Kho\\_DAU-NAO\\cau-hinh.json: tệp của kho đi theo bản sao lưu.' + HD),
    'khong-hop-le': ('Địa chỉ tín hiệu sống không hợp lệ nên chưa gửi gì.',
                     'Địa chỉ phải bắt đầu bằng https:// và không có dấu ? hay #. Chép lại đúng địa chỉ ping từ dịch vụ ngoài.' + HD),
}
KHOA_TEP = {'phien_ban', 'bat', 'ly_do', 'bat_dau', 'bat_tu', 'cap_nhat', 'lan_cuoi', 'lan_duoc'}
KHOA_LAN = {'luc', 'loai', 'ket_qua', 'loi', 'ma'}


def tep(**doi):
    """Tệp tình trạng hợp lệ (dạng đã lọc): đang bật, lần gửi cuối được. Khoá nào truyền vào thì thay khoá đó."""
    t = {'phien_ban': 1, 'bat': True, 'ly_do': None, 'bat_dau': NOW - 1000, 'bat_tu': NOW - 1000, 'cap_nhat': NOW - 10,
         'lan_cuoi': {'luc': NOW - 10, 'loai': 'song', 'ket_qua': 'duoc', 'loi': None, 'ma': None}, 'lan_duoc': NOW - 10}
    t.update(doi)
    return t


def lan(loai='song', ket_qua='loi', loi='tu-choi', ma=None, luc=NOW - 20):
    return {'luc': luc, 'loai': loai, 'ket_qua': ket_qua, 'loi': loi, 'ma': ma}


def lay(path):
    try:
        with urllib.request.urlopen(BASE + path, timeout=30) as r:
            return r.status, r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'replace')


class TinHieuSongMayChu(unittest.TestCase):
    def setUp(self):
        cu = srv.TIN_HIEU_SONG if 'TIN_HIEU_SONG' in vars(mc.nen) else None
        srv.TIN_HIEU_SONG = os.path.join(TMP, 'tin-hieu-song.json')     # mã cũ chưa có tên này: dòng này ném lỗi ở từng bài
        self.addCleanup(dat, 'TIN_HIEU_SONG', cu)
        self.addCleanup(self._xoa, os.path.join(TMP, 'tin-hieu-song.json'))
        self.nhip()

    # ---------- tiện ích ----------
    def _xoa(self, p):
        try:
            os.remove(p)
        except OSError:
            pass

    def nhip(self):
        """Lính canh đang chạy: tệp nhịp mới."""
        viet(srv.BEAT, str(time.time()))
        self.addCleanup(self._xoa, srv.BEAT)

    def ghi_tep(self, noi_dung):
        p = srv.TIN_HIEU_SONG
        with open(p, 'wb') as f:
            f.write(noi_dung if isinstance(noi_dung, bytes) else json.dumps(noi_dung).encode('utf-8'))
        self.addCleanup(self._xoa, p)

    def dat_khoa(self, gia_tri):
        """Tạo <CONF_DIR>\\cau-hinh.json (CONF_DIR nằm trong thư mục tạm của kiểm thử) có tin_hieu_song_url; dọn trả lại như cũ."""
        d = srv.CONF_DIR
        self.assertTrue(os.path.abspath(d).startswith(os.path.abspath(TMP)))
        moi_dir = not os.path.isdir(d)
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, 'cau-hinh.json')
        cu = None
        if os.path.isfile(p):
            with open(p, 'rb') as f:
                cu = f.read()
        viet(p, json.dumps({'tin_hieu_song_url': gia_tri}))

        def tra():
            if cu is None:
                self._xoa(p)
            else:
                with open(p, 'wb') as f:
                    f.write(cu)
            if moi_dir:
                try:
                    os.rmdir(d)
                except OSError:
                    pass
        self.addCleanup(tra)

    def state(self):
        code, than = lay('/api/state')
        self.assertEqual(code, 200)
        return than, json.loads(than)

    # ---------- (1) bảng quyết định của mien.tin_hieu_song ----------
    def test_bang_quyet_dinh_bay_dong(self):
        f = mien.tin_hieu_song
        lc = {'luc': NOW - 10, 'loai': 'song', 'duoc': True, 'loi': None}
        # dòng 1: lính canh không chạy -> tắt, kể cả khi tệp nói đang bật hay tệp hỏng
        self.assertEqual(f(tep(), NOW, True, False), {'tt': 'tat', 'ly_do': LY_DO['linh-canh'], 'lan_cuoi': lc, 'lan_duoc': NOW - 10})
        self.assertEqual(f(False, NOW, True, False), {'tt': 'tat', 'ly_do': LY_DO['linh-canh'], 'lan_cuoi': None, 'lan_duoc': None})
        self.assertEqual(f(None, NOW, False, False)['tt'], 'tat')
        # dòng 2: tệp có mà không đọc được
        self.assertEqual(f(False, NOW, True, True), {'tt': 'chua-biet', 'ly_do': LY_DO['chua-doc-duoc'], 'lan_cuoi': None, 'lan_duoc': None})
        self.assertEqual(f(False, NOW, False, True)['tt'], 'chua-biet')
        # dòng 3, 4: không có tệp
        self.assertEqual(f(None, NOW, False, True), {'tt': 'tat', 'ly_do': LY_DO['chua-dat'], 'lan_cuoi': None, 'lan_duoc': None})
        self.assertEqual(f(None, NOW, True, True), {'tt': 'chua-chay', 'ly_do': LY_DO['ban-cu'], 'lan_cuoi': None, 'lan_duoc': None})
        # dòng 5: tệp nói tắt -> lý do của tệp; null hay lạ -> chưa đặt; khoá đặt hay không không đổi gì
        for ma in ('chua-dat', 'sai-cho', 'khong-hop-le'):
            for kd in (True, False):
                r = f(tep(bat=False, ly_do=ma, bat_tu=None), NOW, kd, True)
                self.assertEqual((r['tt'], r['ly_do']), ('tat', LY_DO[ma]))
        for la in (None, 'xyz', 'linh-canh', 5):
            self.assertEqual(f(tep(bat=False, ly_do=la, bat_tu=None), NOW, True, True)['ly_do'], LY_DO['chua-dat'])
        r = f(tep(bat=False, ly_do='sai-cho', lan_cuoi=lan(), lan_duoc=NOW - 900), NOW, True, True)      # lần gửi cũ vẫn theo tệp
        self.assertEqual((r['lan_cuoi'], r['lan_duoc']), ({'luc': NOW - 20, 'loai': 'song', 'duoc': False, 'loi': LOI['tu-choi']}, NOW - 900))
        # dòng 6: bật hơn 600 giây mà chưa lần nào gửi được
        r = f(tep(bat_tu=NOW - 601, lan_duoc=None, lan_cuoi=lan()), NOW, True, True)
        self.assertEqual(r, {'tt': 'gui-loi', 'ly_do': LY_DO['chua-gui-duoc'], 'lan_cuoi': {'luc': NOW - 20, 'loai': 'song', 'duoc': False, 'loi': LOI['tu-choi']}, 'lan_duoc': None})
        self.assertEqual(f(tep(bat_tu=NOW - 601, lan_duoc=None, lan_cuoi=None), NOW, False, True)['tt'], 'gui-loi')
        # dòng 7: còn lại là bật (vừa đủ 600 giây, bat_tu không phải số, đã từng gửi được)
        self.assertEqual(f(tep(bat_tu=NOW - 600, lan_duoc=None, lan_cuoi=None), NOW, True, True), {'tt': 'bat', 'ly_do': None, 'lan_cuoi': None, 'lan_duoc': None})
        self.assertEqual(f(tep(bat_tu=None, lan_duoc=None), NOW, True, True)['tt'], 'bat')
        self.assertEqual(f(tep(bat_tu='1', lan_duoc=None), NOW, True, True)['tt'], 'bat')
        self.assertEqual(f(tep(bat_tu=NOW - 9000), NOW, True, True), {'tt': 'bat', 'ly_do': None, 'lan_cuoi': lc, 'lan_duoc': NOW - 10})

    def test_chu_cua_lan_gui(self):
        f = lambda lc: mien.tin_hieu_song(tep(lan_cuoi=lc), NOW, True, True)['lan_cuoi']   # noqa: E731
        for ma, chu in LOI.items():
            self.assertEqual(f(lan(loi=ma)), {'luc': NOW - 20, 'loai': 'song', 'duoc': False, 'loi': chu})
        self.assertEqual(f(lan(loai='hong', loi='ma-tra-ve', ma=404)), {'luc': NOW - 20, 'loai': 'hong', 'duoc': False, 'loi': 'dịch vụ trả mã 404'})
        self.assertEqual(f(lan(loai='hong', ket_qua='duoc', loi=None)), {'luc': NOW - 20, 'loai': 'hong', 'duoc': True, 'loi': None})
        # giá trị lạ trong tệp bị lọc: không chuỗi nào của tệp lên thẳng trang
        self.assertEqual(f(lan(loi='http://127.0.0.1/ma-bi-mat-123')), {'luc': NOW - 20, 'loai': 'song', 'duoc': False, 'loi': LOI['khac']})
        self.assertEqual(f(lan(loai='la', ket_qua='la', loi=None, luc='x')), {'luc': None, 'loai': 'song', 'duoc': False, 'loi': LOI['khac']})
        self.assertEqual(f(lan(loi='ma-tra-ve', ma=None))['loi'], LOI['khac'])
        self.assertIsNone(f('khong phai object'))
        r = mien.tin_hieu_song(dict(tep(lan_duoc=1.5), url='https://vi-du.invalid/ma-bi-mat-123'), NOW, True, True)
        self.assertEqual(set(r), {'tt', 'ly_do', 'lan_cuoi', 'lan_duoc'})
        self.assertIsNone(r['lan_duoc'])
        self.assertNotIn('ma-bi-mat-123', json.dumps(r, ensure_ascii=False))

    # ---------- (2) mục Cần để ý ----------
    def test_muc_can_de_y(self):
        g = mien.tin_hieu_song_can_de_y
        ca = {
            'chua-chay': mien.tin_hieu_song(None, NOW, True, True),
            'gui-loi': mien.tin_hieu_song(tep(bat_tu=NOW - 700, lan_duoc=None, lan_cuoi=lan()), NOW, True, True),
            'sai-cho': mien.tin_hieu_song(tep(bat=False, ly_do='sai-cho', bat_tu=None), NOW, False, True),
            'khong-hop-le': mien.tin_hieu_song(tep(bat=False, ly_do='khong-hop-le', bat_tu=None), NOW, True, True),
        }
        for k, tsh in ca.items():
            text, goi_y = CAN_DE_Y[k]
            self.assertEqual(g(tsh), [{'muc': mien.VUA, 'ma': 'tin-hieu-song', 'text': text, 'goi_y': goi_y, 'do': None, 'nut': '', 'ai': ''}], k)
        w = g(mien.tin_hieu_song(tep(bat_tu=NOW - 700, lan_duoc=None, lan_cuoi=lan(loi='ma-tra-ve', ma=503)), NOW, True, True))
        self.assertTrue(w[0]['goi_y'].startswith('Lỗi lần cuối: dịch vụ trả mã 503. '))
        khong = [mien.tin_hieu_song(tep(), NOW, True, True),                                           # bật
                 mien.tin_hieu_song(tep(bat=False, ly_do='chua-dat', bat_tu=None), NOW, False, True),  # tắt, chưa đặt
                 mien.tin_hieu_song(None, NOW, False, True),                                           # tắt, chưa đặt, không có tệp
                 mien.tin_hieu_song(tep(), NOW, True, False),                                          # tắt vì lính canh không chạy
                 mien.tin_hieu_song(False, NOW, True, True)]                                           # chưa biết
        for tsh in khong:
            self.assertEqual(g(tsh), [], tsh)
        self.assertEqual(g(None), [])

    # ---------- (3) đọc tệp ----------
    def test_doc_tep_trang_thai(self):
        self.assertIsNone(srv.doc_tin_hieu_song())                       # không có tệp
        for hong in (b'{khong phai json', b'[1, 2]', b'"chuoi"', json.dumps(tep(phien_ban=2)).encode(), json.dumps(tep(phien_ban='1')).encode(),
                     json.dumps({k: v for k, v in tep().items() if k != 'phien_ban'}).encode(), json.dumps(tep()).encode() + b' ' * 4100,
                     b'\xff\xfe\x00'):
            self.ghi_tep(hong)
            self.assertIs(srv.doc_tin_hieu_song(), False, hong[:40])
        self.ghi_tep(tep())
        self.assertEqual(srv.doc_tin_hieu_song(), tep())
        la = dict(tep(bat='co', ly_do='http://vi-du.invalid/ma-bi-mat-123', bat_dau=1.5, bat_tu='123', cap_nhat=None, lan_duoc=True,
                      lan_cuoi={'luc': NOW, 'loai': 'x', 'ket_qua': 'y', 'loi': 'z', 'ma': 99, 'url': 'https://vi-du.invalid/ma-bi-mat-123'}),
                  url='https://vi-du.invalid/ma-bi-mat-123')
        self.ghi_tep(la)
        d = srv.doc_tin_hieu_song()
        self.assertEqual(set(d), KHOA_TEP)
        self.assertEqual(set(d['lan_cuoi']), KHOA_LAN)
        self.assertEqual(d, {'phien_ban': 1, 'bat': False, 'ly_do': None, 'bat_dau': None, 'bat_tu': None, 'cap_nhat': None, 'lan_duoc': None,
                             'lan_cuoi': {'luc': NOW, 'loai': 'song', 'ket_qua': 'loi', 'loi': 'khac', 'ma': None}})
        self.assertNotIn('ma-bi-mat-123', json.dumps(d))
        self.ghi_tep(tep(lan_cuoi=lan(loai='hong', loi='ma-tra-ve', ma=700), ly_do='sai-cho', bat=False))
        d = srv.doc_tin_hieu_song()
        self.assertEqual((d['lan_cuoi']['ma'], d['lan_cuoi']['loi'], d['lan_cuoi']['loai'], d['ly_do'], d['bat']), (None, 'ma-tra-ve', 'hong', 'sai-cho', False))
        self.ghi_tep(tep(lan_cuoi=lan(loi=None, ket_qua='loi', ma=404)))
        self.assertEqual(srv.doc_tin_hieu_song()['lan_cuoi'], {'luc': NOW - 20, 'loai': 'song', 'ket_qua': 'loi', 'loi': None, 'ma': 404})
        self.ghi_tep(tep(lan_cuoi='x'))
        self.assertIsNone(srv.doc_tin_hieu_song()['lan_cuoi'])
        self.ghi_tep(b'\xef\xbb\xbf' + json.dumps(tep()).encode('utf-8'))   # có BOM vẫn đọc được
        self.assertEqual(srv.doc_tin_hieu_song(), tep())

    # ---------- (4) /api/state ----------
    def test_api_state_cac_tinh_trang(self):
        def tsh():
            return self.state()[1]['tin_hieu_song']

        now = time.time()
        self.assertEqual(tsh(), {'tt': 'tat', 'ly_do': LY_DO['chua-dat'], 'lan_cuoi': None, 'lan_duoc': None})     # không tệp, không khoá
        self.ghi_tep(b'{hong')
        _, s = self.state()
        self.assertEqual(s['tin_hieu_song'], {'tt': 'chua-biet', 'ly_do': LY_DO['chua-doc-duoc'], 'lan_cuoi': None, 'lan_duoc': None})
        self.assertNotIn('tin-hieu-song', [w['ma'] for w in s['watch']])
        self.ghi_tep(tep(bat=False, ly_do='khong-hop-le', bat_tu=None, lan_cuoi=None, lan_duoc=None))
        _, s = self.state()
        self.assertEqual(s['tin_hieu_song'], {'tt': 'tat', 'ly_do': LY_DO['khong-hop-le'], 'lan_cuoi': None, 'lan_duoc': None})
        self.assertEqual([w['text'] for w in s['watch'] if w['ma'] == 'tin-hieu-song'], [CAN_DE_Y['khong-hop-le'][0]])
        self.ghi_tep(tep(bat_tu=int(now) - 700, lan_cuoi=None, lan_duoc=None))
        _, s = self.state()
        self.assertEqual(s['tin_hieu_song'], {'tt': 'gui-loi', 'ly_do': LY_DO['chua-gui-duoc'], 'lan_cuoi': None, 'lan_duoc': None})
        self.assertEqual([w['text'] for w in s['watch'] if w['ma'] == 'tin-hieu-song'], [CAN_DE_Y['gui-loi'][0]])
        self.ghi_tep(tep(bat_tu=int(now) - 700, lan_cuoi=lan(luc=int(now) - 5, ket_qua='duoc', loi=None), lan_duoc=int(now) - 5))
        _, s = self.state()
        self.assertEqual(s['tin_hieu_song'], {'tt': 'bat', 'ly_do': None, 'lan_cuoi': {'luc': int(now) - 5, 'loai': 'song', 'duoc': True, 'loi': None},
                                              'lan_duoc': int(now) - 5})
        self.assertNotIn('tin-hieu-song', [w['ma'] for w in s['watch']])
        self.ghi_tep(tep(bat_tu=int(now) - 100, lan_cuoi=lan(luc=int(now) - 5, loai='hong', loi='qua-gio'), lan_duoc=None))
        self.assertEqual(tsh(), {'tt': 'bat', 'ly_do': None, 'lan_cuoi': {'luc': int(now) - 5, 'loai': 'hong', 'duoc': False, 'loi': LOI['qua-gio']},
                                 'lan_duoc': None})

    # ---------- (5) khoá đã đặt: chỉ biết có hay không, không lộ địa chỉ ----------
    def test_khoa_dat_khong_lo_dia_chi(self):
        self.assertFalse(srv.tin_hieu_song_dat())
        for rong in ('', '   ', 123, None):
            self.dat_khoa(rong)
            self.assertFalse(srv.tin_hieu_song_dat(), rong)
        self.dat_khoa('https://vi-du.invalid/ma-bi-mat-456')
        self.assertIs(srv.tin_hieu_song_dat(), True)
        than, s = self.state()
        self.assertEqual(s['tin_hieu_song'], {'tt': 'chua-chay', 'ly_do': LY_DO['ban-cu'], 'lan_cuoi': None, 'lan_duoc': None})
        self.assertEqual([w for w in s['watch'] if w['ma'] == 'tin-hieu-song'][0]['text'], CAN_DE_Y['chua-chay'][0])
        w = srv.attention(trang_goc())
        self.assertEqual([x['text'] for x in w if x['ma'] == 'tin-hieu-song'], [CAN_DE_Y['chua-chay'][0]])
        self.assertNotIn('ma-bi-mat-456', than)
        self.assertNotIn('vi-du.invalid', than)
        self.assertNotIn('ma-bi-mat-456', json.dumps(w, ensure_ascii=False))
        self.assertNotIn('ma-bi-mat-456', json.dumps(mc.bao_cao.watch_list(trang_goc()), ensure_ascii=False))

    # ---------- (6) lắp ráp lỗi không làm hỏng trang ----------
    def test_lap_rap_loi_khong_hong_trang(self):
        _, goc = self.state()
        goc_ma = sorted(w['ma'] for w in goc['watch'])
        goc_at = sorted(w['ma'] for w in srv.attention(trang_goc()))
        self.assertTrue(goc_ma)
        cu = srv.doc_tin_hieu_song

        def hong():
            raise RuntimeError('thu loi doc tep tin hieu song')
        srv.doc_tin_hieu_song = hong
        self.addCleanup(dat, 'doc_tin_hieu_song', cu)
        code, than = lay('/api/state')
        self.assertEqual(code, 200)
        s = json.loads(than)
        self.assertIn('tin_hieu_song', s)
        self.assertIsNone(s['tin_hieu_song'])
        self.assertEqual(sorted(w['ma'] for w in s['watch']), goc_ma)
        self.assertEqual(sorted(w['ma'] for w in srv.attention(trang_goc())), goc_at)

    # ---------- (7) tệp tình trạng không phục vụ qua HTTP ----------
    def test_khong_phuc_vu_tep(self):
        self.ghi_tep(tep())
        self.assertNotIn('/tin-hieu-song.json', srv.STATIC)
        code, than = lay('/tin-hieu-song.json')
        self.assertEqual(code, 404)
        self.assertNotIn('phien_ban', than)

    # ---------- (8) bản trạng thái công khai cho máy nhân viên không có tín hiệu sống ----------
    def test_khong_vao_ban_cong_khai(self):
        s = mc.web.snapshot(0)
        self.assertIn('tin_hieu_song', s)
        self.assertNotIn('tin_hieu_song', mc.ban.tt_cong_khai(s, time.time()))
        self.assertNotIn('tin_hieu_song', mc.ban.tt_cong_khai())
