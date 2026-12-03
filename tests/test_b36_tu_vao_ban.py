# -*- coding: utf-8 -*-
"""B36: nhân viên tự vào bàn, không cần danh sách Gmail (specs/036-b36-tu-vao-ban).

Đổi luồng 03/12 03:10 (plan.md QĐ-10..15): máy báo Gmail bls.<tên> qua tên thiết bị Syncthing thì tự vào bàn <tên>, bị bó tới khi
chứng minh sở hữu Gmail bằng mã trong thư mục Drive. Gmail và mã máy gửi là dữ liệu không tin. Máy chủ không ghi gì lên Google: chỉ
mở trang ghi của tài khoản mẹ trên trình duyệt của chính nó (bài Apps Script ở cong-cu/drive-chuan-bi/kiem-thu.js).
Chạy riêng: python van-phong/test_server.py test_b36_tu_vao_ban."""
import csv
import hashlib
import urllib.parse
from unittest import mock

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu import drive_nhac


class LuatTrangGhi(unittest.TestCase):
    """contracts/can-de-y-drive-dk.md bước 4: chỉ nhận đúng địa chỉ /exec của một ứng dụng web Apps Script."""

    def test_dung(self):
        u = 'https://script.google.com/macros/s/AKfycbx_1234567890-abcdefXYZ/exec'
        self.assertEqual(drive_nhac.trang_ghi_hop_le(u), u)
        self.assertEqual(drive_nhac.trang_ghi_hop_le('  ' + u + ' '), u)

    def test_sai(self):
        for u in ('', None, 5, 'http://script.google.com/macros/s/AKfycbx_1234567890/exec',
                  'https://script.google.com/macros/s/AKfycbx_1234567890/exec?ban=NhanvienD',
                  'https://script.google.com/macros/s/AKfycbx_1234567890/exec/',
                  'https://script.google.com/macros/s/AKfycbx_1234567890/dev',
                  'https://script.google.com.evil.example/macros/s/AKfycbx_1234567890/exec',
                  'https://evil.example/?https://script.google.com/macros/s/AKfycbx_1234567890/exec',
                  'https://script.google.com/macros/s/AKfy/exec',
                  'https://script.google.com/macros/s/AKfycbx 1234567890/exec',
                  'https://script.google.com/macros/s/AKfycbx_1234567890/exec#x',
                  'file:///C:/Windows/system32/calc.exe'):
            self.assertEqual(drive_nhac.trang_ghi_hop_le(u), '', repr(u))


TG = 'https://script.google.com/macros/s/AKfycbx_1234567890-abcdefXYZ/exec'


def ghi_may_nay(hop, j, tuoi=0):
    """Viết may-nay.json vào thư mục hộp thư hop (tạo nếu chưa có); tuoi: lùi giờ sửa bấy nhiêu giây."""
    os.makedirs(hop, exist_ok=True)
    p = os.path.join(hop, 'may-nay.json')
    with open(p, 'w', encoding='utf-8') as f:
        f.write(j if isinstance(j, str) else json.dumps(j, ensure_ascii=False))
    if tuoi:
        t = time.time() - tuoi
        os.utime(p, (t, t))
    return p


class BangDong(unittest.TestCase):
    """data-model.md mục 4: tên bàn và Gmail của mọi dòng bảng nhân sự, của lần đọc thành công gần nhất; trang_ghi trong cấu hình bảng."""
    TEN, MA_BANG, MA01 = 'Bảng nhân sự', '11CUx9iRsoIuG9koGnTJBBc6Z7PNhP-sqlV9ZgZ44Gug', 'MaThuMuc01xxxxxx'
    COT = ['Bàn', 'Gmail nhân sự', 'Mã thư mục bàn', 'Trạng thái', 'Lúc kiểm', 'Dấu (máy dùng)', 'Họ và tên']
    MA_CUONG = 'MaCuong000000001'

    def phong_gia(self, bang, cf=None):
        kho = tempfile.mkdtemp(dir=TMP)

        def ra(lenh, het_gio):
            if lenh[1] == 'cat':
                if bang[0] is None:
                    return 3, b''
                s = io.StringIO()
                csv.writer(s).writerows(bang[0])
                return 0, s.getvalue().encode('utf-8')
            if lenh[1] == 'lsjson' and '--files-only' in lenh:
                return 0, json.dumps([{'Name': self.TEN + '.csv', 'IsDir': False, 'ID': self.MA_BANG}], ensure_ascii=False).encode('utf-8')
            if lenh[1] == 'lsjson' and '--dirs-only' in lenh:
                return 0, json.dumps([{'Name': 'Cuong', 'IsDir': True, 'ID': self.MA_CUONG}]).encode('utf-8')
            return 3, b''
        cf = cf or {'bang': self.MA_BANG, 'ten': self.TEN, 'thu_muc': self.MA01}
        ph = phong_drive.TaiLieuDrive(kho, rclone=lambda: 'rclone', chay_ra=ra, bang_nhan_su=lambda: cf)
        return ph, ph.cau_hinh_bang()

    def test_moi_dong_moi_trang_thai(self):
        bang = [[self.COT, ['Cuong', 'vo.ngoc.cuong@gmail.com', self.MA_CUONG, 'ĐỦ: Cuong.', '', '', 'Võ Ngọc Cường'],
                 ['Lân', '', '', 'CHỜ HỌ VÀ TÊN', '', '', ''],
                 ['', '', '', '', '', '', 'Trần Văn Bình'],
                 ['Hoa', 'Hoa.Le@Gmail.com', '', 'CHỜ', '', '', '']]]
        ph, cf = self.phong_gia(bang)
        self.assertIsNone(ph.bang_dong())                       # chưa đọc bảng lần nào: không biết
        ph._dong_bo_bang('rclone', cf, 1000)
        d = ph.bang_dong()
        self.assertEqual(d['ban'], {'cuong', 'lan', 'hoa'})
        self.assertEqual(d['gmail'], {'vongoccuong@gmail.com', 'blsvongoccuong@gmail.com', 'blstranvanbinh@gmail.com', 'hoale@gmail.com'})   # dạng rút gọn
        self.assertEqual((d['thu_muc'], d['luc']), ({'cuong'}, 1000))        # F4: tên các thư mục con có sẵn trong 01_LamViec_NhanSu; C7: lúc đọc bảng
        bang[0] = None                                          # lần đọc hỏng: giữ lần đọc được gần nhất
        ph._dong_bo_bang('rclone', cf, 2000)
        self.assertEqual(ph.bang_dong(), d)

    def test_trang_ghi(self):
        cf = {'bang': self.MA_BANG, 'ten': self.TEN, 'thu_muc': self.MA01}
        self.assertEqual(self.phong_gia([None], dict(cf, trang_ghi=' ' + TG))[1]['trang_ghi'], TG)
        for sai in ('http://x', 5, None, TG + '?a=1'):
            ch = self.phong_gia([None], dict(cf, trang_ghi=sai))[1]
            self.assertIsInstance(ch, dict, repr(sai))          # trang_ghi sai không làm hỏng cấu hình bảng
            self.assertEqual(ch['trang_ghi'], '', repr(sai))
        self.assertEqual(self.phong_gia([None], cf)[1]['trang_ghi'], '')


class DriveGia:
    """Phòng Drive giả cho phần lắp ráp: chỉ những thứ ban.py đọc (bảng nhân sự của lần đọc gần nhất, cấu hình bảng, mã thư mục bàn trên bảng)."""

    def __init__(self, dong, tg=TG, ma=None):
        self.dong, self.tg, self.ma = dong, tg, dict(ma or {})

    def bang_dong(self):
        return self.dong

    def cau_hinh_bang(self):
        return {'bang': 'x' * 20, 'ten': 'Bảng', 'thu_muc': 'y' * 20, 'trang_ghi': self.tg}

    def ma_ban(self):
        return dict(self.ma)


class BanDaDuyet(unittest.TestCase):
    """data-model.md mục 2: bàn có máy đã duyệt, tính từ tệp cấu hình Syncthing của máy chủ (không cần Syncthing trả lời)."""

    def setUp(self):
        from unittest import mock
        self.kho = tempfile.mkdtemp(dir=TMP)
        self.nha = os.path.join(self.kho, 'Nhan-vien')
        self.cfg = os.path.join(self.kho, 'config.xml')
        for p in (mock.patch.object(mc.ban, 'KHO', self.kho), mock.patch.object(mc.ban, 'ST_CFG', self.cfg)):
            p.start()
            self.addCleanup(p.stop)
        mc.ban.BDD.update(mt=None, ds=None)

    def test_luat_thuan(self):
        n = self.nha
        tm = [(os.path.join(n, 'NhanvienD'), 2), (os.path.join(n, 'NhanvienD') + os.sep, 2), (os.path.join(n, 'Hoa'), 1), (os.path.join(n, 'Mai'), 3),
              (os.path.join(n, 'Tu', 'Con'), 2), (os.path.join(self.kho, 'Chung'), 5), (os.path.join(n, 'Bad_Ten'), 2), (os.path.join(n, '02_BaoCao_DaDuyet'), 2),
              (os.path.join(n, 'Doi-may'), 2), (os.path.join(n, '..', 'NhanvienD'), 2), ('', 2), (None, 2), (os.path.join(n, 'Ba'), '2')]
        self.assertEqual(mien.ban_co_may(tm, n, ('doi-may',)), ['NhanvienD', 'Mai'])

    def xml(self, *thu_muc):
        with open(self.cfg, 'w', encoding='utf-8') as f:
            f.write('<configuration version="37">' + ''.join(
                '<folder id="nv-%s" label="%s" path="%s" type="sendreceive">%s</folder>' % (t.lower(), t, os.path.join(self.nha, t), ''.join('<device id="%s"></device>' % d for d in ds))
                for t, ds in thu_muc) + '<device id="MAYCHU" name="may chu"></device></configuration>')
        t = time.time() + len(thu_muc)                     # giờ sửa đổi mỗi lần viết
        os.utime(self.cfg, (t, t))

    def test_doc_tep(self):
        self.assertEqual(mc.ban.ban_da_duyet(), [])        # chưa có tệp: không bàn nào
        self.xml(('NhanvienD', ['MAYCHU', 'NHANVIEND-PC']), ('Hoa', ['MAYCHU']), ('Mai', ['MAYCHU', 'MAYCHU']), (mc.doi_may.DOI_NGUOI, ['MAYCHU', 'X']))
        self.assertEqual(mc.ban.ban_da_duyet(), ['NhanvienD'])
        with open(self.cfg, 'w', encoding='utf-8') as f:   # Syncthing đang ghi lại tệp (hỏng giữa chừng): giữ lần đọc được gần nhất
            f.write('<configuration><folder')
        os.utime(self.cfg, (time.time() + 99, time.time() + 99))
        self.assertEqual(mc.ban.ban_da_duyet(), ['NhanvienD'])
        self.xml(('NhanvienD', ['MAYCHU']), ('Hoa', ['MAYCHU', 'HOA-PC']))   # gỡ máy của NhanvienD, duyệt máy của Hoa
        self.assertEqual(mc.ban.ban_da_duyet(), ['Hoa'])


class TranKeo(unittest.TestCase):
    """data-model.md mục 3: trần kéo hiệu lực = drive_chi_ban + (bàn đã duyệt có dòng ĐỦ đúng mã trên bảng)."""
    TEN, MA_BANG, MA01 = 'Bảng nhân sự', '11CUx9iRsoIuG9koGnTJBBc6Z7PNhP-sqlV9ZgZ44Gug', 'MaThuMuc01xxxxxx'
    COT = ['Bàn', 'Gmail nhân sự', 'Mã thư mục bàn', 'Trạng thái', 'Lúc kiểm', 'Dấu (máy dùng)', 'Họ và tên']
    MA = {'Cuong': 'MaCuong000000001', 'NhanvienD': 'MaNhanvienD00000000001', 'Mai': 'MaMai00000000001'}

    def phong(self, chi_ban, duyet):
        kho = tempfile.mkdtemp(dir=TMP)
        bang = [self.COT] + [[b, '', self.MA[b], 'ĐỦ: %s.' % b, '', '', ''] for b in ('Cuong', 'NhanvienD', 'Mai')]

        def ra(lenh, het_gio):
            if lenh[1] == 'cat':
                s = io.StringIO()
                csv.writer(s).writerows(bang)
                return 0, s.getvalue().encode('utf-8')
            if lenh[1] == 'lsjson' and '--files-only' in lenh:
                return 0, json.dumps([{'Name': self.TEN + '.csv', 'IsDir': False, 'ID': self.MA_BANG}], ensure_ascii=False).encode('utf-8')
            if lenh[1] == 'lsjson' and '--dirs-only' in lenh:     # Mai trên Drive mang mã khác dòng bảng: không nhận
                return 0, json.dumps([{'Name': 'Cuong', 'IsDir': True, 'ID': self.MA['Cuong']}, {'Name': 'NhanvienD', 'IsDir': True, 'ID': self.MA['NhanvienD']},
                                      {'Name': 'Mai', 'IsDir': True, 'ID': 'MaKhac000000001'}]).encode('utf-8')
            return 3, b''
        cf = {'bang': self.MA_BANG, 'ten': self.TEN, 'thu_muc': self.MA01}
        ph = phong_drive.TaiLieuDrive(kho, rclone=lambda: 'rclone', chay_ra=ra, bang_nhan_su=lambda: cf, chi_ban=lambda: chi_ban, da_duyet=duyet)
        return ph, ph.cau_hinh_bang()

    def nguon(self, ph):
        return sorted(ng['con'] for ng in ph._doc_so()['nguon'] if ng['noi'] == 'ma')

    def test_ban_da_duyet_vao_roi_ra(self):
        ds = ['NhanvienD', 'Hoa', 'Mai']                     # Hoa: không có dòng; Mai: dòng sai mã
        ph, cf = self.phong(['Cuong'], lambda: list(ds))
        self.assertEqual(ph._chi_ban_cau_hinh(), ['Cuong'])           # chưa đọc bảng: chỉ trần cấu hình
        ph._dong_bo_bang('rclone', cf, 1000)
        self.assertEqual(ph._bang_tt['ban'], ['Cuong', 'NhanvienD'])
        self.assertEqual(self.nguon(ph), ['Cuong', 'NhanvienD'])
        self.assertEqual(ph.ds_chi_ban(), ['Cuong', 'NhanvienD'])
        self.assertEqual(ph._chi_ban_cau_hinh(), ['Cuong', 'NhanvienD'])
        self.assertEqual(ph._loc({'con': 'NhanvienD'}), [])
        ds.remove('NhanvienD')                                              # bỏ duyệt máy của NhanvienD
        ph._dong_bo_bang('rclone', cf, 2000)
        self.assertEqual(ph._bang_tt['ban'], ['Cuong'])
        self.assertEqual(self.nguon(ph), ['Cuong'])
        self.assertEqual(ph._loc({'con': 'NhanvienD'}), ['--filter', '- **'])

    def test_tran_rong_hay_hong_giu_nghia_cu(self):
        ph, cf = self.phong([], lambda: ['NhanvienD'])
        ph._dong_bo_bang('rclone', cf, 1000)
        self.assertEqual(ph._chi_ban_cau_hinh(), [])                  # [] vẫn là không giới hạn
        self.assertEqual(ph._bang_tt['ban'], ['Cuong', 'NhanvienD'])         # Mai: mã trên bảng khác mã thư mục, như hôm nay
        for hong in ('../x', 5, ['Cuong', 'a/b']):
            ph, cf = self.phong(hong, lambda: ['NhanvienD'])
            ph._dong_bo_bang('rclone', cf, 1000)
            self.assertIsNone(ph._chi_ban_cau_hinh(), repr(hong))      # hỏng vẫn là không kéo bàn nào
            self.assertEqual(ph._bang_tt['ban'], [], repr(hong))

    def test_da_duyet_loi_khong_them(self):
        def hong():
            raise OSError('x')
        ph, cf = self.phong(['Cuong'], hong)
        ph._dong_bo_bang('rclone', cf, 1000)
        self.assertEqual(ph._bang_tt['ban'], ['Cuong'])

    def test_giao_dien_moi_theo_tran(self):
        ph, cf = self.phong(['Cuong'], lambda: ['NhanvienD'])
        ph._dong_bo_bang('rclone', cf, 1000)
        self.assertEqual(drive_nhac.giao_dien_moi_cho(None, ph._chi_ban_cau_hinh(), set()), {'Cuong', 'NhanvienD'})
        self.assertEqual(drive_nhac.giao_dien_moi_cho(None, ph._chi_ban_cau_hinh(), {'NhanvienD'}), {'Cuong'})   # bàn kế toán không tự bật


# ---------------------------------------------------------------- đổi luồng 03/12 03:10: tự đăng ký theo Gmail bls.<tên>

GMAIL_DUNG = [('bls.nhanviend@gmail.com', 'lan'), ('bls.vongoccuong@gmail.com', 'vongoccuong'), ('bls.nv2024@gmail.com', 'nv2024'),
              ('bls.' + 'a' * 26 + '@gmail.com', 'a' * 26), ('bls.abc@gmail.com', 'abc')]
GMAIL_SAI = ['', None, 5, b'bls.nhanviend@gmail.com', ['bls.nhanviend@gmail.com'],
             'BLS.nhanviend@gmail.com', 'bls.NhanvienD@gmail.com', 'bls.nhanviend@Gmail.com',                  # chữ hoa: máy chủ không chuẩn hoá hộ
             'bls.vo.ngoc@gmail.com', 'bls..nhanviend@gmail.com', 'bls.nhanviend.@gmail.com', '.bls.nhanviend@gmail.com',   # dấu chấm thêm
             'bls.nhanviend@googlemail.com', 'bls.nhanviend@gmail.com.vn', 'bls.lan', 'nhanviend@gmail.com', 'xbls.nhanviend@gmail.com', 'bls.@gmail.com',
             'bls.ab@gmail.com', 'bls.' + 'a' * 27 + '@gmail.com',                            # phần tên ngoài 3-26
             ' bls.nhanviend@gmail.com', 'bls.nhanviend@gmail.com ', 'bls.nhanviend@gmail.com\n', 'bls.l an@gmail.com',
             'bls.nhânviend@gmail.com', 'bls.lan​@gmail.com', 'bls.１２３@gmail.com', 'bls.nhanviend_1@gmail.com', 'bls.nhanviend-1@gmail.com',
             'bls.nhanviend@gmail.com 0123456789abcdef0123456789abcdef', 'bls.nhanviend@gmail.com/../x',
             'bls.nul@gmail.com', 'bls.con@gmail.com', 'bls.aux@gmail.com', 'bls.prn@gmail.com', 'bls.com1@gmail.com', 'bls.lpt9@gmail.com']   # tên dành riêng của Windows
MA_DUNG = '0123456789abcdef0123456789abcdef'


class LuatTuDangKy(unittest.TestCase):
    """plan.md QĐ-10: Gmail máy tự báo phải đúng mẫu chữ thường; tên bàn là phần sau bls.; hằng trần ở mien.py."""

    def test_dung(self):
        for g, u in GMAIL_DUNG:
            self.assertEqual(drive_nhac.gmail_tu_dang_ky(g), u, g)
            self.assertEqual(drive_nhac.gmail_chuan(u), g, g)          # spec 018: Gmail chuẩn của tên bàn đúng là Gmail đó
            self.assertTrue(mien.TEN_BAN.fullmatch(u))

    def test_sai(self):
        for g in GMAIL_SAI:
            self.assertEqual(drive_nhac.gmail_tu_dang_ky(g), '', repr(g))

    def test_tran(self):
        self.assertEqual((mien.TDK_GIO, mien.TDK_NGAY, mien.TDK_HAN, mien.TDK_SAI), (5, 20, 7 * 86400, 5))
        now = 10 ** 6
        self.assertFalse(mien.tdk_vuot_tran([now - 10] * 4, now))
        self.assertTrue(mien.tdk_vuot_tran([now - 10] * 5, now))
        self.assertFalse(mien.tdk_vuot_tran([now - 7200] * 19, now))
        self.assertTrue(mien.tdk_vuot_tran([now - 7200] * 20, now))
        self.assertFalse(mien.tdk_vuot_tran([now - 90000] * 99, now))
        for x in (MA_DUNG, 'f' * 32):
            self.assertTrue(mien.MA_XAC_MINH.fullmatch(x))
        for x in (MA_DUNG.upper(), MA_DUNG[:-1], MA_DUNG + '0', 'g' * 32, MA_DUNG + '\n'):
            self.assertFalse(mien.MA_XAC_MINH.fullmatch(x), repr(x))


class HopThuXacMinh(unittest.TestCase):
    """Trường xac_minh của may-nay.json: máy chủ đọc có giới hạn, kiểm mẫu, không đưa ra /api/state."""

    def setUp(self):
        self.hop = os.path.join(tempfile.mkdtemp(dir=TMP), '_hop-thu')

    def test_doc(self):
        ghi_may_nay(self.hop, {'v': 1, 'may': 'PC', 'xac_minh': MA_DUNG})
        self.assertEqual(hop_thu.may_nay_xac_minh(self.hop, time.time()), MA_DUNG)
        j, mt = hop_thu._doc_may_nay(self.hop, time.time())
        self.assertNotIn(MA_DUNG, json.dumps(hop_thu._loc_may_nay(j, mt)))

    def test_khong_nhan(self):
        now = time.time()
        for j, tuoi in (({'v': 1}, 0), ({'xac_minh': MA_DUNG.upper()}, 0), ({'xac_minh': MA_DUNG[:31]}, 0), ({'xac_minh': 5}, 0),
                        ({'xac_minh': MA_DUNG}, 3600), ('[1]', 0), ('{hỏng', 0), (json.dumps({'xac_minh': MA_DUNG, 'dem': 'x' * 8000}), 0)):
            ghi_may_nay(self.hop, j, tuoi)
            self.assertEqual(hop_thu.may_nay_xac_minh(self.hop, now), '', repr(j)[:50])
        self.assertEqual(hop_thu.may_nay_xac_minh(os.path.join(TMP, 'khong-co'), now), '')


class StGia:
    """Syncthing giả của máy chủ: máy xin nối, thiết bị, thư mục, mẫu bỏ qua. Cùng chữ ký mc.dong_bo.st_goi(path, body, method)."""

    def __init__(self, kho):
        self.cho, self.tb = {}, {'MAYCHU': {'deviceID': 'MAYCHU', 'name': 'may chu'}}
        self.tm = [{'id': 'chung', 'label': 'Chung', 'path': os.path.join(kho, 'Chung'), 'devices': [{'deviceID': 'MAYCHU'}]}]
        self.bo_qua, self.goi = {}, []

    def __call__(self, path, body=None, method=None):
        import copy
        self.goi.append((method or ('POST' if body is not None else 'GET'), path))
        if path == '/rest/cluster/pending/devices':
            return {i: {'name': n, 'address': '10.0.0.9:22000'} for i, n in self.cho.items()}
        if path.startswith('/rest/cluster/pending/devices?') and method == 'DELETE':
            self.cho.pop(urllib.parse.parse_qs(path.split('?', 1)[1])['device'][0], None)
            return {}
        if path == '/rest/system/status':
            return {'myID': 'MAYCHU'}
        if path == '/rest/config/defaults/device':
            return {'deviceID': '', 'name': '', 'addresses': ['dynamic'], 'autoAcceptFolders': False}
        if path == '/rest/config/defaults/folder':
            return {'id': '', 'label': '', 'path': '', 'type': 'sendreceive', 'devices': []}
        if path == '/rest/config/devices' and body is not None:
            self.tb[body['deviceID']] = copy.deepcopy(body)
            self.cho.pop(body['deviceID'], None)
            return {}
        if path.startswith('/rest/config/devices/') and method == 'DELETE':
            self.tb.pop(urllib.parse.unquote(path.rsplit('/', 1)[1]), None)
            return {}
        if path == '/rest/config/folders' and body is None:
            return copy.deepcopy(self.tm)
        if path == '/rest/config/folders':
            self.tm.append(copy.deepcopy(body))
            return {}
        if path.startswith('/rest/config/folders/') and method == 'PUT':
            fid = urllib.parse.unquote(path.rsplit('/', 1)[1])
            self.tm = [copy.deepcopy(body) if f['id'] == fid else f for f in self.tm]
            return {}
        if path.startswith('/rest/db/ignores?'):
            self.bo_qua[urllib.parse.parse_qs(path.split('?', 1)[1])['folder'][0]] = list(body['ignore'])
            return {}
        raise AssertionError('Syncthing giả không biết lời gọi %s %s' % (method, path))

    def may(self, fid):
        return [d['deviceID'] for f in self.tm if f['id'] == fid for d in f['devices']]


class TuDangKy(unittest.TestCase):
    """plan.md QĐ-10..15: máy báo Gmail bls.<tên> thì máy chủ tự nối, bó tới khi khớp mã; khoá, trần, quá hạn, quá cỡ."""

    def setUp(self):
        self.kho = tempfile.mkdtemp(dir=TMP)
        os.makedirs(os.path.join(self.kho, 'Nhan-vien', 'Cuong'))
        os.makedirs(os.path.join(self.kho, 'Chung'))
        self.st = StGia(self.kho)
        self.drive = DriveGia({'ban': {'cuong'}, 'gmail': {'blsvongoccuong@gmail.com'}}, ma={'Cuong': 'MaCuong000000001', 'lan': 'MaNhanvienD00000000001'})
        self.mo, self.su = [], []
        for p in (mock.patch.object(mc.ban, 'KHO', self.kho), mock.patch.object(mc.ban, 'TDK_FILE', os.path.join(self.kho, 'tu-dang-ky.json')),
                  mock.patch.object(mc.ban, '_phong_drive', lambda: self.drive), mock.patch.object(mc.dong_bo, 'st_goi', self.st),
                  mock.patch.object(mc.so_sach, 'mo_trang', lambda u: self.mo.append(u)),
                  mock.patch.object(mc.ban, 'emit', lambda loai, chu, **k: self.su.append(chu))):
            p.start()
            self.addCleanup(p.stop)
        mc.ban.TDK.update(so=None, vuot=0.0, bao={})
        self.addCleanup(mc.ban.TDK.update, so=None, vuot=0.0, bao={})
        getattr(mc.ban, 'TDK_MA', {}).clear()
        self.addCleanup(getattr(mc.ban, 'TDK_MA', {}).clear)
        self.now = 10 ** 9

    def chay(self, them=0):
        mc.ban.may_quet()
        mc.ban.tu_dang_ky(self.now + them)

    def so(self):
        with open(mc.ban.TDK_FILE, encoding='utf-8') as f:
            return json.load(f)

    def ma(self):
        """Mã trong địa chỉ trang ghi vừa mở (chỉ trình duyệt máy chủ thấy)."""
        return urllib.parse.parse_qs(urllib.parse.urlsplit(self.mo[-1]).query)['ma'][0]

    def nhan(self, ma, ban='lan'):
        ghi_may_nay(os.path.join(self.kho, 'Nhan-vien', ban, '_hop-thu'), {'v': 1, 'xac_minh': ma})

    def dang_ky_lan(self):
        self.st.cho['NHANVIENDPC'] = 'bls.nhanviend@gmail.com'
        self.chay()
        self.assertEqual(self.so()['ban']['lan']['tt'], 'cho')

    def test_ban_moi_noi_bo(self):
        self.dang_ky_lan()
        nha = os.path.join(self.kho, 'Nhan-vien', 'lan')
        self.assertIn('NHANVIENDPC', self.st.tb)
        self.assertEqual(self.st.may('nv-lan'), ['MAYCHU', 'NHANVIENDPC'])
        self.assertEqual(self.st.may('chung'), ['MAYCHU'])                 # chưa xác minh: không chia sẻ thư mục Chung
        with open(os.path.join(nha, '.stignore'), encoding='utf-8') as f:
            bo = [x for x in f.read().splitlines() if x and not x.startswith('//')]
        self.assertEqual(bo[-1], '*')
        self.assertEqual(sorted(bo[:-1]), ['!/_hop-thu/ban-nay.json', '!/_hop-thu/may-nay.json', '!/_hop-thu/tai-khoan'])
        r = self.so()['ban']['lan']
        self.assertEqual((r['gmail'], r['may'], r['luc'], r['sai']), ('bls.nhanviend@gmail.com', 'NHANVIENDPC', self.now, 0))
        self.assertEqual(len(self.mo), 1)                                   # mở trang ghi đúng một lần
        u = urllib.parse.urlsplit(self.mo[0])
        self.assertEqual(urllib.parse.urlunsplit(u._replace(query='')), TG)
        q = urllib.parse.parse_qs(u.query)
        self.assertEqual((q['ban'], q['gmail']), (['lan'], ['bls.nhanviend@gmail.com']))
        ma = q['ma'][0]
        self.assertTrue(mien.MA_XAC_MINH.fullmatch(ma))
        self.assertEqual(r['bam'], hashlib.sha256(ma.encode()).hexdigest())
        with open(mc.ban.TDK_FILE, encoding='utf-8') as f:
            self.assertNotIn(ma, f.read())                                  # sổ chỉ giữ mã băm
        chu = json.dumps([self.su, mc.ban.tdk_can_de_y()], ensure_ascii=False)
        self.assertIn('bls.nhanviend@gmail.com', chu)                            # nhật ký và trang có Gmail, máy, bàn
        self.assertNotIn(ma, chu)
        self.assertNotIn(r['bam'], chu)
        tk = tai_khoan.moi_nhat(self.kho, 'lan')
        self.assertEqual((tk['quyen'], tk['tu_dat'], tk['tam']), ([], True, True))     # tài khoản văn phòng, người dùng tự đặt mật khẩu
        self.assertEqual(mc.ban.tdk_chan(), {'lan'})
        self.chay(60)
        self.assertEqual(len(self.mo), 1)

    def test_gmail_sai_khong_lam_gi(self):
        for i, g in enumerate(x for x in GMAIL_SAI if isinstance(x, str)):
            self.st.cho['PC%02d' % i] = g
        self.chay()
        self.assertEqual(sorted(self.st.tb), ['MAYCHU'])
        self.assertEqual((self.mo, sorted(os.listdir(os.path.join(self.kho, 'Nhan-vien')))), ([], ['Cuong']))
        self.assertFalse(os.path.exists(mc.ban.TDK_FILE))

    def test_trung_chi_bao(self):
        for g, sua in (('bls.cuong@gmail.com', None),                                   # thư mục Nhan-vien\\Cuong đã có (không phân biệt hoa thường)
                       ('bls.hoa@gmail.com', {'ban': {'cuong', 'hoa'}, 'gmail': set()}),  # bảng đã có bàn hoa
                       ('bls.mai@gmail.com', {'ban': {'cuong'}, 'gmail': {'blsmai@gmail.com'}}),   # bảng đã có Gmail đó
                       ('bls.hung@gmail.com', {'ban': {'cuong'}, 'gmail': set(), 'thu_muc': {'cuong', 'hung'}}),   # F4: thư mục Drive có sẵn
                       ('bls.tuan@gmail.com', 'chua')):                                   # bảng chưa đọc được lần nào
            self.drive.dong = None if sua == 'chua' else (sua or {'ban': {'cuong'}, 'gmail': set()})
            self.st.cho = {'X1': g}
            self.chay()
            self.assertEqual(sorted(self.st.tb), ['MAYCHU'], g)
            self.assertEqual(self.mo, [], g)
            self.assertTrue(any(g in m['text'] for m in mc.ban.tdk_can_de_y()), g)

    def test_xet_du_danh_sach_may_xin_noi(self):
        """NÊN SỬA 5: mười máy rác đứng trước không làm máy thật mất lượt tự đăng ký (trang vẫn chỉ hiện 10 máy chờ duyệt tay)."""
        for i in range(12):
            self.st.cho['AAA%02d' % i] = 'may-rac-%d' % i
        self.st.cho['ZZNHANVIEND'] = 'bls.nhanviend@gmail.com'
        self.chay()
        self.assertEqual(self.so()['ban']['lan']['may'], 'ZZNHANVIEND')
        self.assertEqual(len(mc.ban.may_can_de_y()), 10)

    def test_mot_gmail_mot_ban_va_may_khong_doi_ban(self):
        self.dang_ky_lan()
        self.st.cho['KHAC'] = 'bls.nhanviend@gmail.com'          # máy khác khai Gmail của bàn đã có
        self.chay(60)
        self.assertNotIn('KHAC', self.st.tb)
        self.assertEqual(self.st.may('nv-lan'), ['MAYCHU', 'NHANVIENDPC'])
        self.assertTrue(any('đã có bàn' in m['text'] and 'bls.nhanviend@gmail.com' in m['text'] for m in mc.ban.tdk_can_de_y()))
        mc.web.act({'do': 'tdk_khoa', 'ban': 'lan'})        # máy NHANVIENDPC bị gỡ, rồi khai Gmail khác để sang bàn khác
        self.st.cho = {'NHANVIENDPC': 'bls.mai@gmail.com'}
        self.chay(120)
        self.assertNotIn('NHANVIENDPC', self.st.tb)
        self.assertNotIn('mai', self.so()['ban'])
        self.assertFalse(os.path.exists(os.path.join(self.kho, 'Nhan-vien', 'mai')))

    def test_xac_minh_dung(self):
        self.dang_ky_lan()
        self.nhan(self.ma())
        self.chay(60)
        self.assertEqual(self.so()['ban']['lan']['tt'], 'xong')
        self.assertEqual(self.st.may('chung'), ['MAYCHU', 'NHANVIENDPC'])
        self.assertEqual(self.st.bo_qua['nv-lan'], [])                     # bỏ mẫu bỏ qua: bàn thành bàn thường
        self.assertEqual(mc.ban.tdk_chan(), set())

    def test_sai_nam_lan_thi_khoa(self):
        self.dang_ky_lan()
        for i in range(4):
            self.nhan('%032x' % i)
            self.chay(60 + i)
            self.chay(60 + i)                                               # cùng một mã sai đọc lại không tính thêm
        self.assertEqual(self.so()['ban']['lan']['sai'], 4)
        self.assertIn('NHANVIENDPC', self.st.tb)
        self.nhan('%032x' % 9)
        self.chay(90)
        r = self.so()['ban']['lan']
        self.assertEqual((r['tt'], r['ly_do']), ('khoa', 'sai'))
        self.assertNotIn('NHANVIENDPC', self.st.tb)
        self.assertEqual((self.st.may('nv-lan'), self.st.may('chung')), (['MAYCHU'], ['MAYCHU']))
        self.st.cho = {'NHANVIENDPC': 'bls.nhanviend@gmail.com'}                        # máy báo lại: đang khoá thì không tự nối
        self.chay(200)
        self.assertNotIn('NHANVIENDPC', self.st.tb)
        self.assertEqual(mc.ban.tdk_chan(), {'lan'})

    def test_qua_han_go_noi(self):
        self.dang_ky_lan()
        self.chay(mien.TDK_HAN - 60)
        self.assertIn('NHANVIENDPC', self.st.tb)
        self.chay(mien.TDK_HAN + 1)
        self.assertEqual(self.so()['ban']['lan']['ly_do'], 'het-han')
        self.assertNotIn('NHANVIENDPC', self.st.tb)
        self.assertTrue(any('quá' in x or 'hạn' in x for x in self.su))

    def test_qua_co_go_noi(self):
        self.dang_ky_lan()
        d = os.path.join(self.kho, 'Nhan-vien', 'lan', 'rac')
        os.makedirs(d)
        for i in range(mien.TDK_TEP + 1):
            open(os.path.join(d, '%d.txt' % i), 'w').close()
        self.chay(60)
        self.assertEqual(self.so()['ban']['lan']['ly_do'], 'qua-co')
        self.assertNotIn('NHANVIENDPC', self.st.tb)
        self.assertTrue(os.path.isdir(d))                                   # không xoá gì trong thư mục bàn

    def test_qua_co_dung_luong(self):
        self.dang_ky_lan()
        with open(os.path.join(self.kho, 'Nhan-vien', 'lan', '_hop-thu', 'may-nay.json'), 'wb') as f:
            f.write(b' ' * (mien.TDK_CO + 1))
        self.chay(60)
        self.assertEqual(self.so()['ban']['lan']['ly_do'], 'qua-co')

    def test_tran_toan_cuc(self):
        for i in range(mien.TDK_GIO + 2):
            self.st.cho['PC%d' % i] = 'bls.nv%03d@gmail.com' % i
        self.chay()
        self.assertEqual(len(self.so()['ban']), mien.TDK_GIO)
        self.assertEqual(len(self.st.cho), 2)                               # máy còn lại vẫn chờ, không tự nối
        cao = [m for m in mc.ban.tdk_can_de_y() if m['muc'] == 'cao']
        self.assertEqual(len(cao), 1)
        self.chay(3601)                                                     # giờ sau: nối tiếp
        self.assertEqual(len(self.so()['ban']), mien.TDK_GIO + 2)
        so = self.so()
        so['lich'] = [self.now + 3601] * mien.TDK_NGAY
        with open(mc.ban.TDK_FILE, 'w', encoding='utf-8') as f:
            json.dump(so, f)
        mc.ban.TDK['so'] = None
        self.st.cho = {'PCX': 'bls.nvx001@gmail.com'}
        self.chay(4 * 3600)                                                 # đủ hai mươi trong một ngày
        self.assertNotIn('nvx001', self.so()['ban'])

    def test_khoa_mo_tren_trang(self):
        self.dang_ky_lan()
        self.nhan(self.ma())
        self.chay(60)
        self.assertIn('msg', mc.web.act({'do': 'tdk_khoa', 'ban': 'lan'}))
        self.assertNotIn('NHANVIENDPC', self.st.tb)
        self.assertEqual(mc.ban.tdk_chan(), {'lan'})
        self.assertIn('msg', mc.web.act({'do': 'tdk_mo', 'ban': 'lan'}))   # đã xác minh: nối lại đúng máy cũ
        self.assertEqual((self.st.may('nv-lan'), self.st.may('chung')), (['MAYCHU', 'NHANVIENDPC'], ['MAYCHU', 'NHANVIENDPC']))
        self.assertEqual(mc.ban.tdk_chan(), set())
        for sai in ('../lan', 'NhanvienD\n', '', None, 5, 'cuong', 'mai'):
            self.assertIn('error', mc.web.act({'do': 'tdk_khoa', 'ban': sai}), repr(sai))

    def test_mo_khoa_ban_chua_xac_minh_dang_ky_lai(self):
        self.dang_ky_lan()
        ma_cu = self.ma()
        mc.web.act({'do': 'tdk_khoa', 'ban': 'lan'})
        self.st.cho = {'NHANVIENDPC': 'bls.nhanviend@gmail.com'}
        self.chay(60)
        self.assertNotIn('NHANVIENDPC', self.st.tb)
        mc.web.act({'do': 'tdk_mo', 'ban': 'lan'})
        self.chay(120)                                                      # đăng ký lại vào thư mục cũ
        self.assertEqual(self.so()['ban']['lan']['tt'], 'cho')
        self.assertEqual(self.st.may('nv-lan'), ['MAYCHU', 'NHANVIENDPC'])
        self.assertEqual(self.st.bo_qua['nv-lan'][-1], '*')
        self.assertEqual((len(self.mo), self.ma()), (2, ma_cu))            # C4: trang ghi không thay mã đang chờ, nên máy chủ mở lại đúng mã cũ
        mc.web.act({'do': 'tdk_khoa', 'ban': 'lan'})
        mc.ban.TDK_MA.clear()                                               # máy chủ khởi động lại: mã thô chỉ nằm trong bộ nhớ
        mc.web.act({'do': 'tdk_mo', 'ban': 'lan'})
        self.st.cho = {'NHANVIENDPC': 'bls.nhanviend@gmail.com'}                        # máy báo lại
        self.chay(150)
        self.assertNotEqual(self.ma(), ma_cu)
        self.nhan(ma_cu)                                                    # mã cũ không còn khớp mã băm
        self.chay(180)
        self.assertEqual(self.so()['ban']['lan']['tt'], 'cho')
        self.nhan(self.ma())
        self.chay(240)
        self.assertEqual(self.so()['ban']['lan']['tt'], 'xong')

    def xac_minh_lan(self):
        self.dang_ky_lan()
        self.nhan(self.ma())
        self.chay(60)
        self.assertEqual(self.so()['ban']['lan']['tt'], 'xong')

    def test_quyen_ke_toan_do_may_chu_quyet(self):
        """F1: sau xác minh, máy tự ghi tệp tài khoản có quyền kế toán (thư mục tai-khoan đồng bộ hai chiều): máy chủ vẫn coi là văn phòng,
        không phát khoản ngân hàng, không là bàn kế toán của Sổ Sách. Chỉ người điều hành cấp trên trang mới thành kế toán."""
        self.xac_minh_lan()
        tai_khoan.ghi(self.kho, 'Cuong', tai_khoan.soan('Cuong', 'x' * 12, ['ke-toan'], self.now))
        tai_khoan.ghi(self.kho, 'lan', tai_khoan.soan('lan', 'x' * 12, ['ke-toan'], self.now + 100))    # máy lạ tự ghi
        with mock.patch.object(mc.so_sach, 'KHO', self.kho), mock.patch.dict(mc.so_sach.snap, {'staff_base': [{'name': 'lan'}, {'name': 'Cuong'}]}):
            self.assertEqual(mc.so_sach.ban_ke_toan(), ['Cuong'])
            self.assertEqual(mc.ban.tk_xem('lan')['quyen'], [])
            self.assertEqual(mc.ban.tk_xem('Cuong')['quyen'], ['ke-toan'])
            self.assertIn('msg', mc.web.act({'do': 'tk_quyen', 'staff': 'lan', 'ke_toan': True}))      # người điều hành cấp trên trang
            self.assertEqual(mc.so_sach.ban_ke_toan(), ['lan', 'Cuong'])
            tai_khoan.ghi(self.kho, 'lan', tai_khoan.soan('lan', 'x' * 12, [], self.now + 200))
            self.assertEqual(mc.so_sach.ban_ke_toan(), ['lan', 'Cuong'])       # quyền theo sổ máy chủ, không theo tệp
            self.assertIn('msg', mc.web.act({'do': 'tk_quyen', 'staff': 'lan', 'ke_toan': False}))
            self.assertEqual(mc.so_sach.ban_ke_toan(), ['Cuong'])

    def test_so_hong_thi_khong_doi_tai_khoan(self):
        """Review delta NÊN SỬA 3: sổ tự đăng ký hỏng (cả bản dự phòng) thì cấp tài khoản báo lỗi rõ và không ghi tệp tài khoản nào."""
        import glob as g
        self.dang_ky_lan()
        for p in g.glob(mc.ban.TDK_FILE + '*'):
            with open(p, 'w', encoding='utf-8') as f:
                f.write('{hong')
        mc.ban.TDK['so'] = None
        with mock.patch.dict(mc.ban.snap, {'staff_base': [{'name': 'Cuong'}]}):
            kq = mc.web.act({'do': 'tk_cap', 'staff': 'Cuong', 'ke_toan': True})
        self.assertIn('Sổ tự đăng ký', kq.get('error', ''))
        self.assertIsNone(tai_khoan.moi_nhat(self.kho, 'Cuong'))

    def test_quyen_mot_cua(self):
        """F1: trong máy chủ, chỉ tk_xem đọc quyền từ tệp tài khoản (máy ghi được); mọi chỗ khác đi qua nó."""
        import glob as g
        import inspect
        for p in g.glob(os.path.join(GOC, 'van-phong', 'thienkhu', '**', '*.py'), recursive=True):
            with open(p, encoding='utf-8') as f:
                src = f.read()
            n = src.count('tai_khoan.xem(')
            if p.endswith(os.path.join('may_chu', 'ban.py')):
                self.assertEqual(n, 1, p)
                self.assertIn('tai_khoan.xem(', inspect.getsource(mc.ban.tk_xem))
            else:
                self.assertEqual(n, 0, p)

    def test_khoa_luc_syncthing_loi_thu_lai(self):
        """F2: bấm khoá lúc Syncthing từ chối: sổ ghi khoá kèm cờ còn phải gỡ, trang báo đúng (mức cao), mỗi lượt thử gỡ lại tới khi xong."""
        self.xac_minh_lan()
        goc, hong = self.st, {'on': True}

        def st(path, body=None, method=None):
            if hong['on'] and method in ('PUT', 'DELETE'):
                raise OSError('Syncthing từ chối')
            return goc(path, body, method)
        with mock.patch.object(mc.dong_bo, 'st_goi', st):
            kq = mc.web.act({'do': 'tdk_khoa', 'ban': 'lan'})
            self.assertIn('chưa gỡ', kq.get('error', ''))
            r = self.so()['ban']['lan']
            self.assertEqual((r['tt'], r.get('go')), ('khoa', True))
            self.assertIn('NHANVIENDPC', self.st.may('chung'))
            m = [x for x in mc.ban.tdk_can_de_y(self.now + 60) if x['ma'] == 'tdk-lan'][0]
            self.assertEqual((m['muc'], m['do']['do']), ('cao', 'tdk_khoa'))
            self.assertIn('chưa gỡ', m['text'])
            self.chay(120)                                                  # Syncthing còn lỗi: lượt sau thử lại, vòng không vỡ
            self.assertIn('NHANVIENDPC', self.st.may('chung'))
            hong['on'] = False
            self.chay(180)
        self.assertNotIn('NHANVIENDPC', self.st.tb)
        self.assertEqual((self.st.may('chung'), self.st.may('nv-lan')), (['MAYCHU'], ['MAYCHU']))
        self.assertFalse(self.so()['ban']['lan'].get('go'))
        m = [x for x in mc.ban.tdk_can_de_y(self.now + 200) if x['ma'] == 'tdk-lan'][0]
        self.assertEqual((m['do']['do'], m['nut']), ('tdk_mo', 'Mở khoá'))

    def test_mo_khoa_loi_syncthing_khong_ghi_xong(self):
        """NÊN SỬA 8: mở khoá bàn đã xác minh mà Syncthing lỗi: sổ vẫn khoá (không ghi xong khi máy chưa nối lại)."""
        self.xac_minh_lan()
        mc.web.act({'do': 'tdk_khoa', 'ban': 'lan'})

        def hong(path, body=None, method=None):
            if method in ('PUT', 'POST') or body is not None:
                raise OSError('Syncthing từ chối')
            return self.st(path, body, method)
        with mock.patch.object(mc.dong_bo, 'st_goi', hong):
            self.assertIn('error', mc.web.act({'do': 'tdk_mo', 'ban': 'lan'}))
        r = self.so()['ban']['lan']
        self.assertEqual((r['tt'], r.get('go')), ('khoa', True))        # review delta NÊN SỬA 2b: phần máy đã thêm lại được gỡ ở lượt sau
        self.chay(60)
        self.assertNotIn('NHANVIENDPC', self.st.tb)
        self.assertEqual((self.so()['ban']['lan']['tt'], self.so()['ban']['lan'].get('go')), ('khoa', None))

    def test_mo_khoa_khi_chua_go_xong_bi_tu_choi(self):
        """Review delta NÊN SỬA 2a: còn cờ phải gỡ (Syncthing lỗi lúc khoá) thì không mở khoá: sổ giữ khoá và cờ, máy chủ vẫn thử gỡ."""
        self.dang_ky_lan()

        def hong(path, body=None, method=None):
            if method in ('PUT', 'DELETE'):
                raise OSError('Syncthing từ chối')
            return self.st(path, body, method)
        with mock.patch.object(mc.dong_bo, 'st_goi', hong):
            mc.web.act({'do': 'tdk_khoa', 'ban': 'lan'})
            self.assertIn('chưa gỡ', mc.web.act({'do': 'tdk_mo', 'ban': 'lan'}).get('error', ''))
        r = self.so()['ban']['lan']
        self.assertEqual((r['tt'], r.get('go')), ('khoa', True))
        self.chay(60)
        self.assertNotIn('NHANVIENDPC', self.st.tb)

    def test_ban_da_xac_minh_van_co_nut_khoa(self):
        """F3: bàn tự đăng ký đã xác minh vẫn có mục với nút Gỡ và khoá: mức vừa trong bảy ngày đầu, sau đó ở mục nhẹ (không bao giờ mất)."""
        self.xac_minh_lan()
        m = [x for x in mc.ban.tdk_can_de_y(self.now + 3600) if x['ma'] == 'tdk-lan']
        self.assertEqual(len(m), 1)
        self.assertEqual((m[0]['muc'], m[0]['do'], m[0]['nut']), ('vua', {'do': 'tdk_khoa', 'ban': 'lan'}, 'Gỡ và khoá'))
        self.assertIn('đã xác minh', m[0]['text'])
        m = [x for x in mc.ban.tdk_can_de_y(self.now + mien.TDK_HAN + 120) if x['ma'] == 'tdk-lan']
        self.assertEqual((m[0]['muc'], m[0]['do']['do']), ('thap', 'tdk_khoa'))
        self.assertIn('msg', mc.web.act({'do': 'tdk_khoa', 'ban': 'lan'}))
        self.assertNotIn('NHANVIENDPC', self.st.may('chung'))

    def test_khong_dat_ban_viec_vao_ban_chua_xac_minh(self):
        """F5: máy chủ không đặt bản Bàn Việc (tệp lớn) vào hộp thư bàn chưa xác minh, kẻo chính nó làm bàn đó quá cỡ rồi tự khoá."""
        self.dang_ky_lan()
        dat = []
        bv = {'agents': [], 'may_nay': {'thay': False, 'ban': 78}}
        with mock.patch.dict(mc.ban.snap, {'staff_base': [dict(bv, name='lan'), dict(bv, name='Cuong')]}), \
                mock.patch.object(mc.ban.so_phat_hanh, 'kiem_chung', return_value=('khop', None)), \
                mock.patch.object(mc.ban.so_phat_hanh, 'doc_luot_may_chu', return_value=(None, None)), \
                mock.patch.object(mc.ban.hop_thu, 'ban_phat_hanh', return_value={'phien_ban': 79, 'luc': 0}), \
                mock.patch.object(mc.ban.hop_thu, 'dat_ban_moi', side_effect=lambda kho, ten, nguon, ph: dat.append(ten) or True):
            self.assertEqual(mc.ban.ban_viec_bu(self.now + 10 ** 6), ['Cuong'])
        self.assertEqual(dat, ['Cuong'])

    def test_trang_ghi_chua_ghi_thi_mo_lai_cung_ma(self):
        """C7: bảng nhân sự đọc sau lúc mở trang mà chưa có dòng của bàn: quá TDK_XAC_NHAN thì mở lại đúng mã đó, tới TDK_MO_LAI lần;
        hết trần thì Cần để ý mức cao (không có mã). Bảng chưa đọc lại hay đã có dòng thì không mở lại."""
        self.dang_ky_lan()
        ma = self.ma()
        self.drive.dong = {'ban': {'cuong'}, 'gmail': set(), 'luc': self.now + 60}
        self.chay(120)
        self.assertEqual(len(self.mo), 1)                                   # chưa đủ lâu
        t = self.now
        for lan in range(2, mien.TDK_MO_LAI + 1):
            t += mien.TDK_XAC_NHAN + 1
            self.drive.dong = {'ban': {'cuong'}, 'gmail': set(), 'luc': t - 1}
            self.chay(t - self.now)
            self.assertEqual((len(self.mo), self.ma()), (lan, ma))
        t += mien.TDK_XAC_NHAN + 1
        self.drive.dong = {'ban': {'cuong'}, 'gmail': set(), 'luc': t - 1}
        self.chay(t - self.now)
        self.assertEqual(len(self.mo), mien.TDK_MO_LAI)                    # hết trần: không mở nữa
        m = [x for x in mc.ban.tdk_can_de_y(t) if x['ma'] == 'tdk-lan'][0]
        self.assertEqual(m['muc'], 'cao')
        self.assertIn('chưa có dòng', m['text'])
        self.assertNotIn(ma, json.dumps(m, ensure_ascii=False))

    def test_bang_co_dong_hay_chua_doc_lai_thi_khong_mo_lai(self):
        self.dang_ky_lan()
        self.drive.dong = {'ban': {'cuong'}, 'gmail': set(), 'luc': self.now - 5}     # bảng đọc trước lúc mở trang: chưa biết
        self.chay(mien.TDK_XAC_NHAN * 2)
        self.drive.dong = {'ban': {'cuong', 'lan'}, 'gmail': set(), 'luc': self.now + mien.TDK_XAC_NHAN * 3}
        self.chay(mien.TDK_XAC_NHAN * 4)
        self.assertEqual(len(self.mo), 1)
        self.assertEqual([x['muc'] for x in mc.ban.tdk_can_de_y(self.now + mien.TDK_XAC_NHAN * 4) if x['ma'] == 'tdk-lan'], ['vua'])
        m = [x for x in mc.ban.tdk_can_de_y(self.now + 3 * 3600) if x['ma'] == 'tdk-lan'][0]
        self.assertIn('ô C3', m['goi_y'])                                    # C6: bảng có dòng mà lâu chưa có mã: chỉ tới lý do script ghi

    def test_chua_co_trang_ghi(self):
        self.drive.tg = ''
        self.dang_ky_lan()
        self.assertEqual(self.mo, [])
        self.assertTrue(any('trang_ghi' in m.get('goi_y', '') for m in mc.ban.tdk_can_de_y()))
        self.drive.tg = TG
        self.chay(60)
        self.assertEqual(len(self.mo), 1)

    def test_mo_trang_loi_khong_lo_ma(self):
        """Không mở được trình duyệt: lỗi của os.startfile mang cả địa chỉ (có mã). server.log và dòng lỗi vòng (lên Cần để ý) không được có mã;
        mã băm không được ghi (lượt sau sinh mã mới)."""
        from thienkhu import vong
        mo = []

        def hong(u):
            mo.append(u)
            raise OSError(2, 'Không mở được', u)
        log = os.path.join(self.kho, 'server.log')
        with mock.patch.object(mc.so_sach, 'mo_trang', hong), mock.patch.object(mc.ban, 'logerr', lambda: vong.ghi_loi(log, 'b36-thu')):
            self.dang_ky_lan()
        ma = urllib.parse.parse_qs(urllib.parse.urlsplit(mo[-1]).query)['ma'][0]
        with open(log, encoding='utf-8') as f:
            chu = f.read()
        self.assertIn('trang ghi', chu)
        self.assertNotIn(ma, chu)
        self.assertFalse(any(ma in x['chu'] for x in vong.LOI.values()))
        self.assertEqual(self.so()['ban']['lan']['bam'], '')

    def test_phien_nen_khong_mo_trang_ma_bao(self):
        """NEN 1: máy chủ chạy nền (session 0) thì cửa sổ trình duyệt không hiện ra đâu: không coi là đã mở trang ghi, Cần để ý nói rõ."""
        with mock.patch.object(mc.nen, 'phien_nen', lambda: True):
            self.dang_ky_lan()
            self.assertEqual((self.mo, self.so()['ban']['lan']['bam']), ([], ''))
            m = [x for x in mc.ban.tdk_can_de_y(self.now) if x['ma'] == 'tdk-lan'][0]
            self.assertIn('chạy nền', m['goi_y'])

    def test_thu_muc_drive_va_giao_dien(self):
        self.dang_ky_lan()
        self.assertEqual(mc.ban.tdk_thu_muc(), {'lan': {'ma': 'MaNhanvienD00000000001', 'ten': 'lan'}})   # mã thư mục bàn lấy từ bảng
        self.assertEqual(mc.ban.tdk_giao_dien(), {'lan'})
        self.nhan(self.ma())
        self.chay(60)
        self.assertEqual(mc.ban.tdk_thu_muc(), {})                         # đã xác minh: theo sổ phòng Drive như mọi bàn

    def test_chua_xac_minh_bi_chan(self):
        import inspect
        self.dang_ky_lan()
        for ham in (mc.tai_lieu.tl_tick, mc.tai_lieu.tl_quet, mc.lay_lai.ll_tick, mc.chia_se.cs_tick, mc.chia_se.cs_tick_lay, mc.duyet.dv_tick):
            self.assertIn('tdk_chan()', inspect.getsource(ham), ham.__name__)
        self.assertRegex(inspect.getsource(mc.ban.tt_ghi), r"u\['name'\] not in chan:[^\n]*\n\s*mc\.duyet\.dv_ghi_rieng\(")   # B35: không ghi duyet.json
        # B35 (gộp từ main): bàn chưa xác minh không gửi phiếu duyệt được, kể cả khi tên trùng người duyệt trong cấu hình
        for b in ('lan', 'Cuong'):
            d = os.path.join(self.kho, 'Nhan-vien', b, hop_thu.TEN, mc.duyet.DV_GUI)
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, 'p1.json'), 'w', encoding='utf-8') as f:
                json.dump({'ma': 'p1'}, f)
        xet = []
        with mock.patch.object(mc.duyet, 'KHO', self.kho), \
                mock.patch.object(mc.duyet, 'dv_quyen', return_value={mc.duyet.dv_quy.khoa('lan'), mc.duyet.dv_quy.khoa('Cuong')}), \
                mock.patch.object(mc.duyet, 'dv_xet', side_effect=lambda ai, j, now, ngan: (xet.append(ai), (None, ''))[1]), \
                mock.patch.object(mc.duyet, 'dv_tra'), mock.patch.object(mc.duyet, '_ngan', return_value={}), \
                mock.patch.object(mc.dong_bo, 'st_day'):
            mc.duyet.dv_tick(self.now)
        self.assertEqual(xet, ['Cuong'])
        with open(os.path.join(self.kho, 'Nhan-vien', 'lan', 'bao-cao.md'), 'w', encoding='utf-8') as f:     # tệp lọt qua mẫu bỏ qua cũng không vào mục lục
            f.write('x')
        with open(os.path.join(self.kho, 'Nhan-vien', 'Cuong', 'bao-cao.md'), 'w', encoding='utf-8') as f:
            f.write('x')
        self.assertEqual([c for _d, _k, c in tai_lieu._liet_ke(self.kho, [], bo={'lan'}) if c], ['Cuong'])
        tai_khoan.ghi(self.kho, 'lan', tai_khoan.soan('lan', 'x' * 12, ['ke-toan'], self.now + 1))    # máy lạ tự ghi tài khoản kế toán
        with mock.patch.object(mc.so_sach, 'KHO', self.kho), mock.patch.dict(mc.so_sach.snap, {'staff_base': [{'name': 'lan'}, {'name': 'Cuong'}]}):
            self.assertEqual(mc.so_sach.ban_ke_toan(), [])


class BanViecTuDat(unittest.TestCase):
    """plan.md QĐ-15: tài khoản máy chủ tạo cho bàn tự đăng ký không có mật khẩu tạm nào để trao; lần đầu vào không cần mật khẩu và phải đặt ngay."""

    def setUp(self):
        self.kho = tempfile.mkdtemp(dir=TMP)
        self.nha = os.path.join(self.kho, 'Nhan-vien', 'lan')
        khoa.PHIEN.clear()
        khoa.SAI.update(so=0, toi=0.0)
        self.addCleanup(khoa.PHIEN.clear)

    def test_lan_dau_vao_trong_roi_phai_dat_mat_khau(self):
        tai_khoan.ghi(self.kho, 'lan', tai_khoan.soan_tu_dat('lan', time.time()))
        self.assertTrue(khoa.tinh_trang(self.nha)['tu_dat'])
        ma = khoa.dang_nhap(self.nha, '')[0]
        self.assertTrue(ma)
        self.assertIsNone(khoa.phien(self.nha, ma))                         # chưa vào được: phải đặt tên và mật khẩu trước
        self.assertTrue(khoa.phai_doi(self.nha, ma))
        self.assertEqual(khoa.doi_mat_khau(self.nha, ma, 'NhanvienD', 'mat-khau-moi-1'), '')
        self.assertNotIn('tu_dat', khoa.tinh_trang(self.nha))
        self.assertEqual(khoa.dang_nhap(self.nha, '')[0], '')               # đã có mật khẩu riêng: vào trống hết được
        self.assertEqual(khoa.dang_nhap(self.nha, 'bat-ky-gi-do')[0], '')
        self.assertEqual(khoa.phien(self.nha, khoa.dang_nhap(self.nha, 'mat-khau-moi-1')[0])['nguoi'], 'lan')

    def test_tai_khoan_thuong_hay_bi_khoa_van_nhu_cu(self):
        tai_khoan.ghi(self.kho, 'lan', tai_khoan.soan('lan', 'ABCD-EFGH-JKLM', [], time.time()))
        self.assertEqual(khoa.dang_nhap(self.nha, '')[0], '')
        self.assertEqual(khoa.tinh_trang(self.nha), {'co_tk': True, 'bi_khoa': False, 'ten': ''})
        tai_khoan.ghi(self.kho, 'lan', dict(tai_khoan.soan_tu_dat('lan', time.time() + 1), khoa=True))
        self.assertIn('bị khoá', khoa.dang_nhap(self.nha, '')[1])

    def test_trang_cho_vao_khong_mat_khau(self):
        with open(os.path.join(GOC, 'van-phong', 'src', 'ban-viec', 'man', 'khoa.js'), encoding='utf-8') as f:     # B24-7: màn khoá của trang mới
            js = f.read()
        self.assertIn('tu=!doi&&!an&&!!k.tu_dat', js)                    # B45: kiểu "tu" của màn khoá viết lại
        self.assertIn("+(tu?'':O_MK('k-mk',", js)                        # không có ô mật khẩu
        self.assertIn("(doi?'Lưu và vào':tu?'Vào':'Đăng nhập')", js)     # chỉ nút Vào
        self.assertIn("else if(mk&&!mk.value)return mk.focus();", js)    # không có ô thì gửi mật khẩu rỗng, không bị chặn vì ô trống


class BanViecGmail(unittest.TestCase):
    """plan.md QĐ-10, QĐ-11 phía Bàn Việc: Gmail gõ khi nối máy thành tên máy trong Syncthing; mã xác minh đọc từ thư mục bàn trên ổ Drive."""

    def test_gmail_noi(self):
        import lo_drive
        for g, _u in GMAIL_DUNG:
            self.assertEqual(lo_drive.gmail_noi(g), g)
        self.assertEqual(lo_drive.gmail_noi('  BLS.NhanvienD@Gmail.COM \n'), 'bls.nhanviend@gmail.com')     # máy người dùng gõ: bỏ cách hai đầu, viết thường
        for g in GMAIL_SAI:
            if isinstance(g, str) and g.strip().lower() in [x for x, _u in GMAIL_DUNG]:
                continue
            self.assertEqual(lo_drive.gmail_noi(g), '', repr(g))

    def test_dat_ten_may(self):
        import khoi_dong
        cfg, goi = {'deviceID': 'TOI', 'name': 'DESKTOP-1', 'addresses': ['dynamic']}, []

        def st(duong, body=None, method=None):
            goi.append((method or ('POST' if body is not None else 'GET'), duong))
            if duong == '/rest/system/status':
                return {'myID': 'TOI'}
            if duong == '/rest/config/devices/TOI':
                if method == 'PUT':
                    cfg.update(body)
                    return None
                return dict(cfg)
            return None
        with mock.patch.object(khoi_dong, 'st_may_nay', st), mock.patch.object(khoi_dong, 'ma_may_chu', lambda: 'MAYCHU'):
            self.assertFalse(khoi_dong.dat_ten_may('bls.nhanviend@yahoo.com'))
            self.assertEqual(goi, [])
            self.assertTrue(khoi_dong.dat_ten_may(' Bls.NhanvienD@gmail.com'))
        self.assertEqual((cfg['name'], cfg['addresses']), ('bls.nhanviend@gmail.com', ['dynamic']))
        self.assertIn(('POST', '/rest/system/pause?device=MAYCHU'), goi)          # nối lại để máy chủ thấy tên mới
        self.assertEqual(goi[-1], ('POST', '/rest/system/resume?device=MAYCHU'))
        with open(os.path.join(GOC, 'tram', 'khoi_dong.py'), encoding='utf-8') as f:
            src = f.read()
        self.assertIn('dat_ten_may(', src[src.index('def xin_noi'):src.index('def xin_noi') + 6000])
        self.assertIn("d['xac_minh'] = ", src)

    def test_ma_xac_minh(self):
        import lo_drive
        d = tempfile.mkdtemp(dir=TMP)
        ld = lo_drive.LoDrive(d, may=None, goc=tempfile.mkdtemp(dir=TMP))
        self.assertEqual(ld.ma_xac_minh(), '')                              # chưa Sẵn sàng
        ld.ban = {'goc': d, 'duong': d, 'lam': d, 'theo': 'ma'}
        self.assertEqual(ld.ma_xac_minh(), '')                              # chưa có tệp
        p = os.path.join(d, 'ma-xac-minh.txt')
        for noi, ra in ((MA_DUNG + '\r\n', MA_DUNG), (MA_DUNG.upper(), ''), (MA_DUNG[:-1], ''), (MA_DUNG + 'x', ''), (MA_DUNG + ' ' * 80, ''),
                        ('﻿' + MA_DUNG, ''), ('', '')):
            with open(p, 'w', encoding='utf-8', newline='') as f:
                f.write(noi)
            self.assertEqual(ld.ma_xac_minh(), ra, repr(noi))


class TranKeoTuDangKy(unittest.TestCase):
    """Bàn chưa xác minh hay bị khoá không bao giờ vào phạm vi kéo, kể cả khi trần không giới hạn (kéo về là đưa tệp mã cho máy lạ)."""
    TEN, MA_BANG, MA01 = 'Bảng nhân sự', '11CUx9iRsoIuG9koGnTJBBc6Z7PNhP-sqlV9ZgZ44Gug', 'MaThuMuc01xxxxxx'
    COT = ['Bàn', 'Gmail nhân sự', 'Mã thư mục bàn', 'Trạng thái', 'Lúc kiểm', 'Dấu (máy dùng)', 'Họ và tên']
    MA = {'Cuong': 'MaCuong000000001', 'lan': 'MaNhanvienD00000000001'}

    def phong(self, chi_ban, duyet, chan):
        kho = tempfile.mkdtemp(dir=TMP)
        bang = [self.COT] + [[b, '', self.MA[b], 'ĐỦ: %s.' % b, '', '', b] for b in ('Cuong', 'lan')]

        def ra(lenh, het_gio):
            if lenh[1] == 'cat':
                s = io.StringIO()
                csv.writer(s).writerows(bang)
                return 0, s.getvalue().encode('utf-8')
            if lenh[1] == 'lsjson' and '--files-only' in lenh:
                return 0, json.dumps([{'Name': self.TEN + '.csv', 'IsDir': False, 'ID': self.MA_BANG}], ensure_ascii=False).encode('utf-8')
            if lenh[1] == 'lsjson' and '--dirs-only' in lenh:
                return 0, json.dumps([{'Name': b, 'IsDir': True, 'ID': m} for b, m in self.MA.items()]).encode('utf-8')
            return 3, b''
        cf = {'bang': self.MA_BANG, 'ten': self.TEN, 'thu_muc': self.MA01}
        ph = phong_drive.TaiLieuDrive(kho, rclone=lambda: 'rclone', chay_ra=ra, bang_nhan_su=lambda: cf, chi_ban=lambda: chi_ban,
                                      da_duyet=lambda: duyet, chan=lambda: chan)
        ph._dong_bo_bang('rclone', cf, 1000)
        return ph

    def test_khong_gioi_han_van_bo_ban_chan(self):
        ph = self.phong([], [], {'lan'})
        self.assertEqual(ph._bang_tt['ban'], ['Cuong'])
        self.assertEqual(ph.ma_ban(), self.MA)                              # mã trên bảng vẫn biết, để gửi riêng cho bàn đó tìm thư mục
        self.assertEqual(self.phong([], [], set())._bang_tt['ban'], ['Cuong', 'lan'])

    def test_da_duyet_ma_chan_thi_khong_vao(self):
        self.assertEqual(self.phong(['Cuong'], ['lan'], {'lan'})._bang_tt['ban'], ['Cuong'])
        self.assertEqual(self.phong(['Cuong'], ['lan'], set())._bang_tt['ban'], ['Cuong', 'lan'])

    def test_chan_loi_thi_khong_keo_ban_nao_ngoai_tran_cau_hinh(self):
        def hong():
            raise OSError('x')
        ph = self.phong([], [], set())
        ph.chan = hong
        ph._dong_bo_bang('rclone', {'bang': self.MA_BANG, 'ten': self.TEN, 'thu_muc': self.MA01}, 2000)
        self.assertEqual(ph._bang_tt['ban'], [])                            # không biết bàn nào bị chặn: không kéo bàn nào theo bảng


if __name__ == '__main__':
    unittest.main()
