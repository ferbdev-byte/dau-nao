# -*- coding: utf-8 -*-
"""Mật khẩu của trang điều hành trên máy host (thienkhu/khoa_trang.py, thienkhu/may_chu/dang_nhap.py).

Chưa đặt mật khẩu thì trang mở như trước. Đặt rồi thì trang điều hành và lệnh đổi trạng thái cần phiên; /api/state, /api/ping, thư viện vẽ
và trang đăng nhập vẫn mở. Mỗi kiểm thử dọn file mật khẩu và khoá máy khi xong, để các kiểm thử khác vẫn chạy với trang mở.
Chạy riêng: python van-phong/test_server.py test_dang_nhap"""
import http.client
import subprocess
import unicodedata

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu import khoa_trang  # noqa: E402

MK = 'Thép vụn 2026 an toàn'


def goi(phuong, duong, than=None, h=None):
    """Một yêu cầu tới máy chủ tạm, không tự đi theo chuyển hướng. Trả về (mã, header, JSON hay None)."""
    c = http.client.HTTPConnection('127.0.0.1', PORT, timeout=20)
    hh = {}
    data = None
    if than is not None:
        data = json.dumps(than).encode('utf-8')
        hh.update({'Content-Type': 'application/json', 'X-DauNao': '1'})
    hh.update(h or {})
    try:
        c.request(phuong, duong, body=data, headers=hh)
        r = c.getresponse()
        b = r.read()
        try:
            j = json.loads(b.decode('utf-8'))
        except ValueError:
            j = None
        return r.status, r, j
    finally:
        c.close()


def phien_cua(r):
    """Cookie phiên trong Set-Cookie, dạng gửi lại được: phien_dieu_hanh=..."""
    return (r.getheader('Set-Cookie') or '').split(';', 1)[0]


def don_khoa():
    for p in (mc.dang_nhap.TRANG_KHOA, mc.dang_nhap.MAY_KHOA):
        try:
            os.remove(p)
        except OSError:
            pass
    mc.dang_nhap.DN.update(sai=0, den=0.0, huy={})


class DangNhap(unittest.TestCase):
    def setUp(self):
        don_khoa()
        self.addCleanup(don_khoa)
        self.tin = []
        cu = mc.dang_nhap.notify
        mc.dang_nhap.notify = self.tin.append
        self.addCleanup(setattr, mc.dang_nhap, 'notify', cu)

    def dat(self, mk=MK):
        code, r, j = goi('POST', '/api/dat-mat-khau', {'moi': mk, 'nhap_lai': mk})
        self.assertEqual(code, 200, j)
        return phien_cua(r)

    def test_chua_co_mat_khau_thi_trang_mo_nhu_cu_va_nhac_dat(self):
        code, r, _ = goi('GET', '/')
        self.assertEqual(code, 200)
        self.assertEqual(r.getheader('X-Frame-Options'), 'SAMEORIGIN')     # trang lạ không lồng được trang điều hành vào khung
        self.assertEqual(goi('POST', '/api/act', {'do': 'khong-co'})[2], {'error': 'Không có việc đó.'})
        self.assertEqual(goi('GET', '/api/dang-nhap')[2], {'co_mat_khau': False, 'hong': False, 'da_vao': False, 'cho': 0})
        w = [x for x in goi('GET', '/api/state')[2]['watch'] if x['ma'] == 'trang-chua-khoa']
        self.assertEqual(len(w), 1)
        self.assertEqual(w[0]['muc'], mien.CAO)

    def test_dat_mat_khau_roi_trang_va_lenh_can_phien(self):
        ck = self.dat()
        self.assertRegex(ck, r'^phien_dieu_hanh=[0-9]+\.[0-9a-f]{32}\.[0-9a-f]{64}$')
        with open(mc.dang_nhap.TRANG_KHOA, encoding='utf-8') as f:
            ban = json.load(f)
        self.assertEqual(sorted(ban), ['bam', 'bi_mat', 'kieu', 'luc', 'muoi', 'v', 'vong'])
        self.assertNotIn(MK, json.dumps(ban, ensure_ascii=False))                       # chỉ có muối và mã băm
        self.assertEqual(len(mc.dang_nhap.khoa_may()), 64)                              # có mật khẩu thì có khoá máy cho cửa MCP
        self.assertFalse(any(MK in json.dumps(e, ensure_ascii=False) for e in list(srv.events)))   # sự kiện không mang mật khẩu
        # không có phiên: trang điều hành chuyển sang đăng nhập, lệnh đổi trạng thái bị từ chối
        for duong in ('/', '/index.html', '/thu-3d'):
            code, r, _ = goi('GET', duong)
            self.assertEqual((code, r.getheader('Location')), (303, '/dang-nhap'), duong)
        for duong, than in (('/api/act', {'do': 'khong-co'}), ('/api/ask', {'q': 'Kho có gì?'}), ('/api/skill', {'ten': 'x'})):
            code, r, j = goi('POST', duong, than)
            self.assertEqual((code, r.getheader('X-Can-Dang-Nhap')), (401, '1'), duong)
            self.assertIn('đăng nhập', j['error'])
        # vẫn mở: bản trạng thái chỉ đọc, ping, thư viện vẽ, trang đăng nhập
        for duong in ('/api/state', '/api/ping', '/three.min.js', '/dang-nhap', '/api/dang-nhap'):
            self.assertEqual(goi('GET', duong)[0], 200, duong)
        self.assertFalse([x for x in goi('GET', '/api/state')[2]['watch'] if x['ma'] == 'trang-chua-khoa'])
        # có phiên: như trước
        self.assertEqual(goi('GET', '/', h={'Cookie': ck})[0], 200)
        self.assertEqual(goi('GET', '/thu-3d', h={'Cookie': 'khac=1; ' + ck})[0], 200)
        self.assertEqual(goi('POST', '/api/act', {'do': 'khong-co'}, {'Cookie': ck})[2], {'error': 'Không có việc đó.'})
        self.assertTrue(goi('GET', '/api/dang-nhap', h={'Cookie': ck})[2]['da_vao'])

    def test_dang_nhap_sai_bi_dem_va_khoa_roi_bao_ra_ngoai(self):
        self.dat()
        for i in range(khoa_trang.SAI_TOI_DA - 1):
            code, r, j = goi('POST', '/api/dang-nhap', {'mat_khau': 'sai %d lần' % i})
            self.assertEqual((code, j), (401, {'error': 'Sai mật khẩu.'}))
            self.assertIsNone(r.getheader('Set-Cookie'))
        code, _, j = goi('POST', '/api/dang-nhap', {'mat_khau': 'sai lần cuối'})
        self.assertEqual((code, j['cho']), (429, 60))
        code, r, j = goi('POST', '/api/dang-nhap', {'mat_khau': MK})          # đang khoá thì đúng mật khẩu cũng chưa vào được
        self.assertEqual(code, 429)
        self.assertIsNone(r.getheader('Set-Cookie'))
        self.assertGreater(goi('GET', '/api/dang-nhap')[2]['cho'], 0)
        het = time.time() + 5
        while not self.tin and time.time() < het:
            time.sleep(.05)
        self.assertEqual(len(self.tin), 1)                                     # báo người điều hành một lần khi bắt đầu khoá
        self.assertIn('sai mật khẩu trang điều hành 5 lần liền', self.tin[0])
        mc.dang_nhap.DN['den'] = 0.0                                           # hết giờ khoá
        code, r, j = goi('POST', '/api/dang-nhap', {'mat_khau': MK})
        self.assertEqual(code, 200)
        self.assertEqual(goi('GET', '/', h={'Cookie': phien_cua(r)})[0], 200)
        self.assertEqual(mc.dang_nhap.DN['sai'], 0)

    def test_phien_gia_het_han_hay_da_dang_xuat_thi_khong_vao_duoc(self):
        ck = self.dat()
        ban, _ = mc.dang_nhap.doc_ban()
        lech = ck[:-1] + ('0' if ck[-1] != '0' else '1')
        cu = 'phien_dieu_hanh=' + khoa_trang.phien_moi(ban, time.time() - khoa_trang.PHIEN_GIAY - 5)
        la = 'phien_dieu_hanh=' + khoa_trang.phien_moi(dict(ban, bi_mat='ab' * 32), time.time())
        for sai in (lech, cu, la, 'phien_dieu_hanh=', 'phien_dieu_hanh=1.2.3', ck + 'x', ck.replace('phien_dieu_hanh=', 'phien=')):
            self.assertEqual(goi('GET', '/', h={'Cookie': sai})[0], 303, sai)
            self.assertEqual(goi('POST', '/api/act', {'do': 'khong-co'}, {'Cookie': sai})[0], 401, sai)
        code, r, j = goi('POST', '/api/dang-xuat', {}, {'Cookie': ck})
        self.assertEqual((code, j), (200, {'msg': 'Đã đăng xuất.'}))
        self.assertIn('Max-Age=0', r.getheader('Set-Cookie'))
        self.assertEqual(goi('GET', '/', h={'Cookie': ck})[0], 303)          # trình duyệt giữ lại chuỗi cũ cũng không vào được
        self.assertFalse(goi('GET', '/api/dang-nhap', h={'Cookie': ck})[2]['da_vao'])

    def test_doi_mat_khau_can_mat_khau_hien_tai_va_bo_moi_phien_cu(self):
        ck = self.dat()
        moi = 'Mật khẩu mới 2027'
        for than, code, loi in (({'cu': 'sai rồi nhé', 'moi': moi, 'nhap_lai': moi}, 401, 'Mật khẩu hiện tại không đúng.'),
                                ({'moi': moi, 'nhap_lai': moi}, 401, 'Mật khẩu hiện tại không đúng.'),      # có mật khẩu rồi thì không ai đặt đè được
                                ({'cu': MK, 'moi': moi, 'nhap_lai': moi + '!'}, 400, 'Hai lần gõ mật khẩu mới không giống nhau.'),
                                ({'cu': MK, 'moi': 'ngắn', 'nhap_lai': 'ngắn'}, 400, 'Mật khẩu cần ít nhất 8 ký tự.'),
                                ({'cu': MK, 'moi': ' ' + moi, 'nhap_lai': ' ' + moi}, 400, 'Mật khẩu không bắt đầu hay kết thúc bằng dấu cách.'),
                                ({'cu': MK, 'moi': 'mật\ud800khẩu mới', 'nhap_lai': 'mật\ud800khẩu mới'}, 400, 'Mật khẩu có ký tự không gõ được bằng bàn phím. Gõ lại.'),
                                ({'cu': MK, 'moi': MK, 'nhap_lai': MK}, 400, 'Mật khẩu mới phải khác mật khẩu hiện tại.')):
            self.assertEqual(goi('POST', '/api/dat-mat-khau', than)[::2], (code, {'error': loi}), than)
        self.assertEqual(goi('GET', '/', h={'Cookie': ck})[0], 200)            # đổi hỏng thì mật khẩu và phiên cũ còn nguyên
        code, r, j = goi('POST', '/api/dat-mat-khau', {'cu': MK, 'moi': moi, 'nhap_lai': moi})
        self.assertEqual((code, j), (200, {'msg': 'Đã đổi mật khẩu.'}))
        self.assertEqual(goi('GET', '/', h={'Cookie': ck})[0], 303)            # phiên cũ hết hiệu lực
        self.assertEqual(goi('GET', '/', h={'Cookie': phien_cua(r)})[0], 200)  # người vừa đổi vẫn ở trong
        self.assertEqual(goi('POST', '/api/dang-nhap', {'mat_khau': MK})[0], 401)
        self.assertEqual(goi('POST', '/api/dang-nhap', {'mat_khau': moi})[0], 200)

    def test_cung_mat_khau_go_bang_bo_go_khac_van_dung(self):
        self.dat(unicodedata.normalize('NFD', MK))                             # dấu tổ hợp
        self.assertEqual(goi('POST', '/api/dang-nhap', {'mat_khau': unicodedata.normalize('NFC', MK)})[0], 200)
        self.assertEqual(goi('POST', '/api/dang-nhap', {'mat_khau': 'Thép\ud800vụn'})[::2], (401, {'error': 'Sai mật khẩu.'}))   # nửa cặp ký tự: sai, không lỗi máy chủ

    def test_khoa_may_chi_mo_lenh_giao_viec_lon(self):
        self.dat()
        k = mc.dang_nhap.khoa_may()
        code, _, j = goi('POST', '/api/act', {'do': 'plan', 'muc_tieu': 'ngắn'}, {'X-Khoa-May': k})
        self.assertEqual(code, 200)
        self.assertIn('Viết rõ mục tiêu', j['error'])                         # qua cửa, tới đúng lệnh plan
        for duong, than, khoa in (('/api/act', {'do': 'khong-co'}, k), ('/api/act', {'do': 'plan_ok', 'id': 'x'}, k),
                                  ('/api/act', {'do': 'claude_cap', 'ban': 'An', 'cap': True}, k),     # khoá máy không mở được dấu đã cấp Claude
                                  ('/api/ask', {'q': 'Kho có gì?'}, k), ('/api/act', {'do': 'plan', 'muc_tieu': 'ngắn'}, 'f' * 64),
                                  ('/api/act', {'do': 'plan', 'muc_tieu': 'ngắn'}, '')):
            self.assertEqual(goi('POST', duong, than, {'X-Khoa-May': khoa})[0], 401, (duong, than))

    def test_cua_mcp_gui_khoa_may_khi_trang_co_mat_khau(self):
        self.dat()
        lenh = {'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call', 'params': {'name': 'giao_viec_lon', 'arguments': {'muc_tieu': 'ngắn'}}}

        def chay():
            r = subprocess.run([sys.executable, '-I', os.path.join(GOC, 'cong-cu', 'mcp-may-chu.py')], input=(json.dumps(lenh) + '\n').encode('utf-8'),
                               capture_output=True, timeout=60, env=dict(os.environ, DAUNAO_PORT=str(PORT)))
            return json.loads(r.stdout.decode('utf-8'))['result']['content'][0]['text']
        self.assertIn('Viết rõ mục tiêu', chay())                             # cửa đọc may.khoa và qua được
        os.remove(mc.dang_nhap.MAY_KHOA)
        self.assertIn('chưa có khoá máy hợp lệ', chay())
        self.assertEqual(goi('POST', '/api/dang-nhap', {'mat_khau': MK})[0], 200)   # đăng nhập một lần thì máy chủ sinh lại khoá máy
        self.assertIn('Viết rõ mục tiêu', chay())

    def test_van_giu_chan_yeu_cau_tu_trang_la(self):
        self.dat()
        for h in ({'Content-Type': 'application/json'}, {'Content-Type': 'application/json', 'X-DauNao': '1', 'Origin': 'http://evil.test'},
                  {'Content-Type': 'text/plain', 'X-DauNao': '1'}, {'Content-Type': 'application/json', 'X-DauNao': '1', 'Host': 'evil.test:%d' % PORT}):
            for duong in ('/api/dang-nhap', '/api/dat-mat-khau', '/api/dang-xuat'):
                c = http.client.HTTPConnection('127.0.0.1', PORT, timeout=20)
                c.request('POST', duong, body=json.dumps({'mat_khau': MK, 'moi': 'abcdefgh1', 'nhap_lai': 'abcdefgh1'}).encode(), headers=h)
                r = c.getresponse()
                r.read()
                c.close()
                self.assertEqual(r.status, 403, (duong, h))
        self.assertEqual(goi('GET', '/api/dang-nhap', h={'Host': 'evil.test:%d' % PORT})[0], 403)
        self.assertEqual(mc.dang_nhap.DN['sai'], 0)                            # yêu cầu bị chặn ở cửa không được thử mật khẩu

    def test_file_mat_khau_hong_thi_dong_chu_khong_mo(self):
        os.makedirs(os.path.dirname(mc.dang_nhap.TRANG_KHOA), exist_ok=True)
        for noi_dung in ('khong phai json', json.dumps({'kieu': khoa_trang.KIEU, 'vong': 1000, 'muoi': 'x', 'bam': 'y', 'bi_mat': 'z'})):
            with open(mc.dang_nhap.TRANG_KHOA, 'w', encoding='utf-8') as f:
                f.write(noi_dung)
            self.assertEqual(goi('GET', '/')[0], 303)
            self.assertEqual(goi('POST', '/api/act', {'do': 'khong-co'})[0], 401)
            self.assertEqual(goi('GET', '/api/dang-nhap')[2], {'co_mat_khau': True, 'hong': True, 'da_vao': False, 'cho': 0})
            self.assertEqual(goi('POST', '/api/dang-nhap', {'mat_khau': MK})[0], 409)
            self.assertEqual(goi('POST', '/api/dat-mat-khau', {'moi': MK, 'nhap_lai': MK})[0], 409)   # không ai đặt đè được qua trang


class KhoaTrang(unittest.TestCase):
    """Quy tắc thuần của mật khẩu trang điều hành."""

    def test_khoa_dang_nhap_tang_dan_toi_muoi_lam_phut(self):
        self.assertEqual([khoa_trang.giay_khoa(n) for n in range(0, 12)], [0, 0, 0, 0, 0, 60, 120, 240, 480, 900, 900, 900])

    def test_doc_cookie_va_phien(self):
        self.assertEqual(khoa_trang.lay_phien('banviec=1; phien_dieu_hanh=abc ; b=2'), 'abc')
        self.assertEqual(khoa_trang.lay_phien('phien_dieu_hanhx=1; phien=2'), '')
        self.assertEqual(khoa_trang.lay_phien(None), '')
        ban = khoa_trang.soan('mật khẩu thử', 1000)
        p = khoa_trang.phien_moi(ban, 1000)
        self.assertTrue(khoa_trang.doc_phien(ban, p, 1001))
        self.assertIsNone(khoa_trang.doc_phien(ban, p, 1000 + khoa_trang.PHIEN_GIAY))       # hết hạn
        self.assertIsNone(khoa_trang.doc_phien(ban, p, 1000 - 3600))                         # hạn xa hơn mức máy chủ cấp
        self.assertIsNone(khoa_trang.doc_phien(ban, '١٢٣.' + p.split('.', 1)[1], 1001))     # chữ số lạ
        self.assertIsNone(khoa_trang.doc_phien(None, p, 1001))
        self.assertTrue(khoa_trang.dung(ban, 'mật khẩu thử'))
        self.assertFalse(khoa_trang.dung(ban, 'mật khẩu thử' * 30))                         # dài quá thì không băm
        self.assertFalse(khoa_trang.dung(ban, None))
        self.assertFalse(khoa_trang.dung(ban, 'mật\ud800khẩu'))                                # nửa cặp ký tự: không băm, không lỗi
        self.assertTrue(khoa_trang.loi_mat_khau('mật\ud800khẩu dài'))
        self.assertFalse(khoa_trang.dung_khoa_may('', ''))
        self.assertFalse(khoa_trang.dung_khoa_may('a' * 64, 'ạ' * 64))

    def test_cookie_chi_doc_duoc_tu_may_chu_va_chi_gui_ve_dung_trang(self):
        c = khoa_trang.cookie('1.2.3')
        for can in ('phien_dieu_hanh=1.2.3', 'Path=/', 'HttpOnly', 'SameSite=Strict'):
            self.assertIn(can, c)
        self.assertNotIn('Max-Age', c)                                         # trình duyệt không cất lâu dài; hạn nằm trong chữ ký
