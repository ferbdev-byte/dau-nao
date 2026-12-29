# -*- coding: utf-8 -*-
"""B264: nối Bàn Việc từ xa bằng mã máy, người điều hành duyệt (chủ chốt 29/12/2026). Máy ở đâu cũng được: Syncthing đi kèm gọi máy chủ.

Phía bàn (tram/noi_xa.py): thêm máy chủ vào Syncthing đi kèm, hiện mã máy, chỉ nhận thư mục bàn (vào thư mục làm việc, có .stignore trước)
và Chung (cạnh thư mục làm việc, chỉ nhận) do máy chủ chia; bàn đã có tài khoản thì không làm gì.
Phía máy chủ (van-phong/thienkhu/may_chu/noi_xa.py): thẻ Cần để ý cho máy chờ, Duyệt thêm máy, chia thư mục bàn và Chung, cấp tài khoản tự đặt.
B263: trang Bàn Việc ở màn khoá không tự tải lại mãi khi một lệnh nền trả "chưa đăng nhập" (bấm Hướng dẫn lúc chưa vào làm màn hình chớp).

Chạy: python van-phong/test_server.py test_b264_noi_xa"""
from khung import *  # noqa: F401,F403
import copy  # noqa: E402
from unittest import mock  # noqa: E402

import may_cai  # noqa: E402
import noi_xa  # noqa: E402

MC = '-'.join(['ABCDEFG'] * 8)          # mã Syncthing giả của máy chủ
TOI = '-'.join(['MAYMOI2'] * 8)         # mã Syncthing giả của máy mới
LA = '-'.join(['QQQQQQQ'] * 8)          # máy lạ


class StGia:
    """Syncthing giả: cấu hình trong bộ nhớ, đủ các đường REST mà noi_xa dùng."""

    def __init__(self, toi, cho=None):
        self.toi, self.dev, self.tm, self.cho, self.goi_ds = toi, [], [], cho or {}, []

    def goi(self, duong, body=None, method=None, het_gio=6):
        method = method or ('POST' if body is not None else 'GET')
        self.goi_ds.append((method, duong))
        if duong == '/rest/system/status':
            return {'myID': self.toi}
        if duong == '/rest/config/devices':
            if method == 'POST':
                self.dev.append(copy.deepcopy(body))
                return None
            return copy.deepcopy(self.dev)
        if duong == '/rest/config/defaults/device':
            return {'deviceID': '', 'name': '', 'addresses': ['dynamic'], 'autoAcceptFolders': False}
        if duong == '/rest/config/defaults/folder':
            return {'id': '', 'label': '', 'path': '', 'type': 'sendreceive', 'devices': [], 'rescanIntervalS': 3600}
        if duong == '/rest/config/folders':
            if method == 'POST':
                self.tm.append(copy.deepcopy(body))
                return None
            return copy.deepcopy(self.tm)
        if duong.startswith('/rest/config/folders/') and method == 'PUT':
            ma = urllib.parse.unquote(duong.rsplit('/', 1)[1])
            self.tm = [copy.deepcopy(body) if f['id'] == ma else f for f in self.tm]
            return None
        if duong.startswith('/rest/cluster/pending/folders'):
            return copy.deepcopy(self.cho)
        if duong == '/rest/cluster/pending/devices':
            return copy.deepcopy(self.cho)
        raise AssertionError('đường lạ ' + method + ' ' + duong)


def moi(ma, nhan, ai=MC):
    return {ma: {'offeredBy': {ai: {'time': '2026-12-29T11:00:00+07:00', 'label': nhan}}}}


class NoiXaBan(unittest.TestCase):
    def setUp(self):
        self.goc = tempfile.mkdtemp(prefix='b264-ban-')
        self.lam = os.path.join(self.goc, 'Ban-Viec')
        os.makedirs(self.lam)
        noi_xa.NX.update(ma='', tt='', ten='')

    def tearDown(self):
        shutil.rmtree(self.goc, ignore_errors=True)

    def test_may_moi_goi_may_chu_va_co_ma(self):
        st = StGia(TOI)
        self.assertEqual(noi_xa.buoc(self.lam, st, MC), 'cho_duyet')
        self.assertEqual(noi_xa.xem()['ma'], 'MAYMOI2')
        self.assertEqual([d['deviceID'] for d in st.dev], [MC])
        self.assertIs(st.dev[0]['autoAcceptFolders'], False)       # không tự nhận thư mục nào
        noi_xa.buoc(self.lam, st, MC)
        self.assertEqual(len(st.dev), 1)                           # lượt sau không thêm lần nữa
        self.assertEqual(st.tm, [])

    def test_nhan_thu_muc_ban_va_chung(self):
        cho = dict(moi('nv-lan', 'Lan'), **moi('chung', 'Chung'))
        st = StGia(TOI, cho)
        self.assertEqual(noi_xa.buoc(self.lam, st, MC), 'da_duyet')
        ban = next(f for f in st.tm if f['id'] == 'nv-lan')
        self.assertEqual((ban['path'], ban['type'], ban['label']), (self.lam, 'sendreceive', 'Lan'))
        self.assertEqual([d['deviceID'] for d in ban['devices']], [MC])
        with open(os.path.join(self.lam, '.stignore'), encoding='utf-8') as f:
            self.assertEqual(f.read(), may_cai.STIGNORE)            # danh sách trắng có trước khi thư mục vào Syncthing
        chung = next(f for f in st.tm if f['id'] == 'chung')
        self.assertEqual((chung['path'], chung['type']), (os.path.join(self.goc, 'Chung'), 'receiveonly'))
        self.assertEqual(noi_xa.xem()['ten'], 'Lan')
        st.cho = {}
        self.assertEqual(noi_xa.buoc(self.lam, st, MC), 'da_duyet')   # đã có thư mục bàn: vẫn là đã duyệt, không thêm gì
        self.assertEqual(len(st.tm), 2)

    def test_khong_nhan_thu_muc_la(self):
        cho = dict(moi('abc-xyz', 'La'), **moi('nv-khac', 'Khac', ai=LA))
        st = StGia(TOI, cho)
        self.assertEqual(noi_xa.buoc(self.lam, st, MC), 'cho_duyet')
        self.assertEqual(st.tm, [])

    def test_chi_mot_thu_muc_ban(self):
        st = StGia(TOI, dict(moi('nv-lan', 'Lan'), **moi('nv-hung', 'Hung')))
        noi_xa.buoc(self.lam, st, MC)
        self.assertEqual([f['id'] for f in st.tm], ['nv-hung'])     # thư mục làm việc chỉ nhận một thư mục bàn

    def test_chung_da_co_file_thi_khong_de(self):
        os.makedirs(os.path.join(self.goc, 'Chung'))
        with open(os.path.join(self.goc, 'Chung', 'cua-nguoi-dung.txt'), 'w') as f:
            f.write('x')
        st = StGia(TOI, moi('chung', 'Chung'))
        noi_xa.buoc(self.lam, st, MC)
        self.assertEqual(st.tm, [])

    def test_stignore_hong_thi_khong_nhan(self):
        st = StGia(TOI, moi('nv-lan', 'Lan'))
        with mock.patch.object(may_cai, 'dat_stignore', side_effect=OSError('khong ghi duoc')):
            with self.assertRaises(OSError):
                noi_xa.buoc(self.lam, st, MC)
        self.assertEqual(st.tm, [])

    def test_ban_co_tai_khoan_thi_khong_lam_gi(self):
        st = StGia(TOI, moi('nv-lan', 'Lan'))
        noi_xa.vong(self.lam, lambda: {'kieu': 'x'}, st=st, mc=MC, ngu=lambda s: None)
        self.assertEqual(st.goi_ds, [])

    def test_khong_co_ma_may_chu(self):
        noi_xa.vong(self.lam, lambda: None, st=StGia(TOI), mc='', ngu=lambda s: None)
        self.assertEqual(noi_xa.xem()['tt'], 'khong')

    def test_vong_dung_khi_tai_khoan_ve(self):
        st, lan = StGia(TOI, moi('nv-lan', 'Lan')), []

        def co():
            return len(lan) >= 2 and {'kieu': 'x'}
        with mock.patch.object(noi_xa.time, 'time', side_effect=lambda: 1000.0 + 700 * len(lan)):
            noi_xa.vong(self.lam, co, st=st, mc=MC, ngu=lambda s: lan.append(s))
        self.assertEqual(noi_xa.xem()['tt'], 'da_duyet')
        self.assertLessEqual(len(lan), 3)

    def test_doc_ma_may_chu(self):
        with open(os.path.join(self.goc, noi_xa.TEP_MAY_CHU), 'w', encoding='utf-8') as f:
            f.write(MC.lower() + '\n')
        self.assertEqual(noi_xa.ma_may_chu([self.goc]), MC)
        self.assertEqual(noi_xa.ma_may_chu([os.path.join(self.goc, 'khong-co')]), '')


class NoiXaMayChu(unittest.TestCase):
    TAO = ('Chi-b264', 'Dung-b264', 'Moi-b264')

    def setUp(self):
        self.st = StGia(MC, {TOI: {'time': '2026-12-29T11:00:00+07:00', 'name': 'DESKTOP-60MBAQO', 'address': ''}})
        self.st.dev = [{'deviceID': MC, 'name': 'host'}]
        self.st.tm = [{'id': 'chung', 'path': os.path.join(KHO, 'Chung'), 'type': 'sendonly', 'devices': [{'deviceID': MC}]}]
        self.p = mock.patch.object(mc.noi_xa, 'st_goi', self.st.goi)
        self.p.start()
        mc.noi_xa.MAY.update(cho=[], luc=0.0, loi='')

    def tearDown(self):
        self.p.stop()
        mc.noi_xa.MAY.update(cho=[], luc=0.0, loi='')
        for t in self.TAO:
            shutil.rmtree(os.path.join(KHO, 'Nhan-vien', t), ignore_errors=True)

    def test_the_can_de_y(self):
        ds = mc.noi_xa.nx_can_de_y(time.time())
        self.assertEqual(len(ds), 1)
        w = ds[0]
        self.assertEqual(w['do'], {'do': 'may_duyet', 'id': TOI})
        self.assertIn('MAYMOI2', w['text'])
        self.assertIn('DESKTOP-60MBAQO', w['text'])
        self.assertIn('nhap', w)
        self.assertNotIn(TOI, w['text'] + w['goi_y'])                # chỉ mã ngắn trên trang

    def test_duyet_ban_moi(self):
        r = mc.noi_xa.duyet({'id': TOI, 'ten': 'Moi-b264'})
        self.assertIn('msg', r, r)
        nha = os.path.join(KHO, 'Nhan-vien', 'Moi-b264')
        with open(os.path.join(nha, '.stignore'), encoding='utf-8') as f:
            self.assertEqual(f.read(), srv.mien.STIGNORE_BAN)
        f = next(x for x in self.st.tm if x['id'] == 'nv-moi-b264')
        self.assertEqual((f['path'], f['label'], f['type']), (nha, 'Moi-b264', 'sendreceive'))
        self.assertEqual(sorted(d['deviceID'] for d in f['devices']), sorted([MC, TOI]))
        self.assertTrue(any(d['deviceID'] == TOI for d in next(x for x in self.st.tm if x['id'] == 'chung')['devices']))
        self.assertTrue(any(d['deviceID'] == TOI and d['autoAcceptFolders'] is False for d in self.st.dev))
        tk = srv.tai_khoan.moi_nhat(KHO, 'Moi-b264')
        self.assertIs(tk.get('tu_dat'), True)                         # không có mật khẩu tạm phải chuyển tay

    def test_duyet_ban_da_co_giu_tai_khoan(self):
        nha = os.path.join(KHO, 'Nhan-vien', 'Dung-b264')
        os.makedirs(nha)
        self.st.tm.append({'id': 'nv-dung-b264', 'path': nha, 'type': 'sendreceive', 'devices': [{'deviceID': MC}]})
        srv.tai_khoan.ghi(KHO, 'Dung-b264', srv.tai_khoan.soan('Dung-b264', 'mat-khau-cu-123', [], time.time()))
        truoc = srv.tai_khoan.moi_nhat(KHO, 'Dung-b264')
        r = mc.noi_xa.duyet({'id': TOI, 'ten': 'dung-b264'})          # gõ chữ thường vẫn ra bàn đã có
        self.assertIn('mật khẩu đang có', r.get('msg', ''), r)
        f = next(x for x in self.st.tm if x['id'] == 'nv-dung-b264')
        self.assertTrue(any(d['deviceID'] == TOI for d in f['devices']))
        self.assertEqual(len([x for x in self.st.tm if x['id'] == 'nv-dung-b264']), 1)   # không tạo thư mục thứ hai
        self.assertEqual(srv.tai_khoan.moi_nhat(KHO, 'Dung-b264'), truoc)

    def test_ban_co_thu_muc_chua_co_syncthing(self):
        os.makedirs(os.path.join(KHO, 'Nhan-vien', 'Chi-b264'))
        r = mc.noi_xa.duyet({'id': TOI, 'ten': 'Chi-b264'})
        self.assertIn('msg', r, r)
        self.assertTrue(any(x['id'] == 'nv-chi-b264' for x in self.st.tm))

    def test_tu_choi_sai(self):
        self.assertIn('error', mc.noi_xa.duyet({'id': LA, 'ten': 'Moi-b264'}))         # không còn trong danh sách chờ
        self.assertIn('error', mc.noi_xa.duyet({'id': TOI, 'ten': 'tên có dấu'}))
        self.assertIn('error', mc.noi_xa.duyet({'id': TOI, 'ten': mc.doi_may.DOI_NGUOI}))
        self.assertFalse(os.path.isdir(os.path.join(KHO, 'Nhan-vien', 'Moi-b264')))

    def test_lenh_tu_trang(self):
        r = mc.web.act({'do': 'may_duyet', 'id': TOI, 'ten': 'Moi-b264'})
        self.assertIn('msg', r, r)

    def test_syncthing_chet_thi_trang_van_chay(self):
        with mock.patch.object(mc.noi_xa, 'st_goi', side_effect=OSError('khong noi')):
            self.assertEqual(mc.noi_xa.nx_can_de_y(time.time()), [])
            self.assertIn('error', mc.noi_xa.duyet({'id': TOI, 'ten': 'Moi-b264'}))


class NoiXaTrang(unittest.TestCase):
    """B263, B264: mã trang Bàn Việc (đọc nguồn, không chạy trình duyệt)."""

    def doc(self, *p):
        with open(os.path.join(GOC, 'van-phong', 'src', 'ban-viec', *p), encoding='utf-8') as f:
            return f.read()

    def test_khong_tai_lai_mai_o_man_khoa(self):
        api = self.doc('api.js')
        self.assertIn('if(j&&j.khoa){if(!(S&&S.tram&&S.tram.khoa&&S.tram.khoa.can))location.reload();return j}', api)
        self.assertIn('function voBaoMan(t){const n=Date.now();if(VO.goc&&VO.goc.chan)return;', self.doc('vo.js'))

    def test_man_khoa_co_ma_may(self):
        k = self.doc('man', 'khoa.js')
        self.assertIn('id="k-ma-chu"', k)
        self.assertIn("'chep-ma'", k)
        self.assertIn('không cần cùng Wi-Fi', k)
