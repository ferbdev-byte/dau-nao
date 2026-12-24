# -*- coding: utf-8 -*-
"""B36: nhân viên tự vào bàn, không cần danh sách Gmail (specs/036-b36-tu-vao-ban).

Đổi luồng 03/12 03:10 (plan.md QĐ-10..15): máy báo Gmail bls.<tên> thì tự vào bàn <tên>, bị bó tới khi chứng minh sở hữu Gmail
bằng mã trong thư mục Drive. B43 bỏ Syncthing: máy chủ không còn tự nối máy mới; bàn đã vào sổ vẫn xác minh, khoá, mở khoá như cũ. Gmail và mã máy gửi là dữ liệu không tin. Máy chủ không ghi gì lên Google: chỉ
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
                 ['NhânviênD', '', '', 'CHỜ HỌ VÀ TÊN', '', '', ''],
                 ['', '', '', '', '', '', 'Trần Văn Bình'],
                 ['Hoa', 'Hoa.Le@Gmail.com', '', 'CHỜ', '', '', '']]]
        ph, cf = self.phong_gia(bang)
        self.assertIsNone(ph.bang_dong())                       # chưa đọc bảng lần nào: không biết
        ph._dong_bo_bang('rclone', cf, 1000)
        d = ph.bang_dong()
        self.assertEqual(d['ban'], {'cuong', 'nhanviend', 'hoa'})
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
    """data-model.md mục 2, sau B43: bàn là thư mục ngay dưới Nhan-vien (chỉ đọc tên thư mục), tên đúng mẫu, khác đội máy chủ."""

    def setUp(self):
        self.kho = tempfile.mkdtemp(dir=TMP)
        p = mock.patch.object(mc.ban, 'KHO', self.kho)
        p.start()
        self.addCleanup(p.stop)

    def test_doc_thu_muc(self):
        self.assertEqual(mc.ban.ban_da_duyet(), [])        # chưa có Nhan-vien: không bàn nào
        nv = os.path.join(self.kho, 'Nhan-vien')
        for t in ('NhanvienD', 'Hoa', 'Bad_Ten', '02_BaoCao_DaDuyet', mc.doi_may.DOI_NGUOI):
            os.makedirs(os.path.join(nv, t))
        viet(os.path.join(nv, 'Mai'), 'tệp, không phải thư mục')
        self.assertEqual(mc.ban.ban_da_duyet(), ['Hoa', 'NhanvienD'])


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

GMAIL_DUNG = [('bls.nhanviend@gmail.com', 'nhanviend'), ('bls.vongoccuong@gmail.com', 'vongoccuong'), ('bls.nv2024@gmail.com', 'nv2024'),
              ('bls.' + 'a' * 26 + '@gmail.com', 'a' * 26), ('bls.abc@gmail.com', 'abc')]
GMAIL_SAI = ['', None, 5, b'bls.nhanviend@gmail.com', ['bls.nhanviend@gmail.com'],
             'BLS.nhanviend@gmail.com', 'bls.NhanvienD@gmail.com', 'bls.nhanviend@Gmail.com',                  # chữ hoa: máy chủ không chuẩn hoá hộ
             'bls.vo.ngoc@gmail.com', 'bls..nhanviend@gmail.com', 'bls.nhanviend.@gmail.com', '.bls.nhanviend@gmail.com',   # dấu chấm thêm
             'bls.nhanviend@googlemail.com', 'bls.nhanviend@gmail.com.vn', 'bls.nhanviend', 'nhanviend@gmail.com', 'xbls.nhanviend@gmail.com', 'bls.@gmail.com',
             'bls.ab@gmail.com', 'bls.' + 'a' * 27 + '@gmail.com',                            # phần tên ngoài 3-26
             ' bls.nhanviend@gmail.com', 'bls.nhanviend@gmail.com ', 'bls.nhanviend@gmail.com\n', 'bls.nhanvien d@gmail.com',
             'bls.nhânviend@gmail.com', 'bls.nhanviend​@gmail.com', 'bls.１２３@gmail.com', 'bls.nhanviend_1@gmail.com', 'bls.nhanviend-1@gmail.com',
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


class TuDangKy(unittest.TestCase):
    """plan.md QĐ-10..15 sau B43: bàn đã vào sổ chờ xác minh (mã, hạn, số lần sai, trang ghi); khoá, mở khoá. Máy chủ không còn Syncthing
    nên không tự nối máy mới (bàn mới vào qua kênh B44)."""

    def setUp(self):
        self.kho = tempfile.mkdtemp(dir=TMP)
        os.makedirs(os.path.join(self.kho, 'Nhan-vien', 'Cuong'))
        self.drive = DriveGia({'ban': {'cuong'}, 'gmail': {'blsvongoccuong@gmail.com'}}, ma={'Cuong': 'MaCuong000000001', 'nhanviend': 'MaNhanvienD00000000001'})
        self.mo, self.su = [], []
        for p in (mock.patch.object(mc.ban, 'KHO', self.kho), mock.patch.object(mc.ban, 'TDK_FILE', os.path.join(self.kho, 'tu-dang-ky.json')),
                  mock.patch.object(mc.ban, '_phong_drive', lambda: self.drive),
                  mock.patch.object(mc.so_sach, 'mo_trang', lambda u: self.mo.append(u)),
                  mock.patch.object(mc.ban, 'emit', lambda loai, chu, **k: self.su.append(chu))):
            p.start()
            self.addCleanup(p.stop)
        mc.ban.TDK.update(so=None)
        self.addCleanup(mc.ban.TDK.update, so=None)
        getattr(mc.ban, 'TDK_MA', {}).clear()
        self.addCleanup(getattr(mc.ban, 'TDK_MA', {}).clear)
        self.now = 10 ** 9

    def chay(self, them=0):
        mc.ban.tu_dang_ky(self.now + them)

    def so(self):
        with open(mc.ban.TDK_FILE, encoding='utf-8') as f:
            return json.load(f)

    def ma(self):
        """Mã trong địa chỉ trang ghi vừa mở (chỉ trình duyệt máy chủ thấy)."""
        return urllib.parse.parse_qs(urllib.parse.urlsplit(self.mo[-1]).query)['ma'][0]

    def nhan(self, ma, ban='nhanviend'):
        ghi_may_nay(os.path.join(self.kho, 'Nhan-vien', ban, '_hop-thu'), {'v': 1, 'xac_minh': ma})

    def dang_ky_lan(self):
        """Bàn nhanviend đã vào sổ (trước B43), đang chờ xác minh: lượt đầu mở trang ghi."""
        os.makedirs(os.path.join(self.kho, 'Nhan-vien', 'nhanviend', '_hop-thu'), exist_ok=True)
        with open(mc.ban.TDK_FILE, 'w', encoding='utf-8') as f:
            json.dump({'v': 1, 'ban': {'nhanviend': {'tt': 'cho', 'gmail': 'bls.nhanviend@gmail.com', 'may': 'NHANVIENDPC', 'luc': self.now, 'sai': 0, 'bam': ''}},
                       'lich': [self.now]}, f)
        mc.ban.TDK['so'] = None
        self.chay()
        self.assertEqual(self.so()['ban']['nhanviend']['tt'], 'cho')

    def test_khong_tu_noi_may_moi(self):
        """B43: sổ rỗng thì một lượt không tạo bàn, không mở trang ghi, không ghi sổ."""
        self.chay()
        self.assertEqual((self.mo, os.listdir(os.path.join(self.kho, 'Nhan-vien'))), ([], ['Cuong']))
        self.assertFalse(os.path.exists(mc.ban.TDK_FILE))

    def test_mo_trang_ghi_mot_lan(self):
        self.dang_ky_lan()
        r = self.so()['ban']['nhanviend']
        self.assertEqual(len(self.mo), 1)                                   # mở trang ghi đúng một lần
        u = urllib.parse.urlsplit(self.mo[0])
        self.assertEqual(urllib.parse.urlunsplit(u._replace(query='')), TG)
        q = urllib.parse.parse_qs(u.query)
        self.assertEqual((q['ban'], q['gmail']), (['nhanviend'], ['bls.nhanviend@gmail.com']))
        ma = q['ma'][0]
        self.assertTrue(mien.MA_XAC_MINH.fullmatch(ma))
        self.assertEqual(r['bam'], hashlib.sha256(ma.encode()).hexdigest())
        with open(mc.ban.TDK_FILE, encoding='utf-8') as f:
            self.assertNotIn(ma, f.read())                                  # sổ chỉ giữ mã băm
        chu = json.dumps([self.su, mc.ban.tdk_can_de_y()], ensure_ascii=False)
        self.assertIn('bls.nhanviend@gmail.com', chu)                            # trang có Gmail, máy, bàn
        self.assertNotIn(ma, chu)
        self.assertNotIn(r['bam'], chu)
        self.assertEqual(mc.ban.tdk_chan(), {'nhanviend'})
        self.chay(60)
        self.assertEqual(len(self.mo), 1)

    def test_mo_khoa_ban_chua_xac_minh_cho_kenh_moi(self):
        self.dang_ky_lan()
        mc.web.act({'do': 'tdk_khoa', 'ban': 'nhanviend'})
        self.assertIn('kênh', mc.web.act({'do': 'tdk_mo', 'ban': 'nhanviend'})['msg'])
        self.chay(120)
        self.assertEqual((self.so()['ban']['nhanviend']['tt'], len(self.mo)), ('lai', 1))
        self.assertEqual(mc.ban.tdk_chan(), {'nhanviend'})                        # chưa xác minh: vẫn bị chặn

    def test_xac_minh_dung(self):
        self.dang_ky_lan()
        self.nhan(self.ma())
        self.chay(60)
        self.assertEqual(self.so()['ban']['nhanviend']['tt'], 'xong')
        self.assertEqual(mc.ban.tdk_chan(), set())

    def test_sai_nam_lan_thi_khoa(self):
        self.dang_ky_lan()
        for i in range(4):
            self.nhan('%032x' % i)
            self.chay(60 + i)
            self.chay(60 + i)                                               # cùng một mã sai đọc lại không tính thêm
        self.assertEqual(self.so()['ban']['nhanviend']['sai'], 4)
        self.nhan('%032x' % 9)
        self.chay(90)
        r = self.so()['ban']['nhanviend']
        self.assertEqual((r['tt'], r['ly_do']), ('khoa', 'sai'))
        self.chay(200)
        self.assertEqual(mc.ban.tdk_chan(), {'nhanviend'})

    def test_qua_han_thi_khoa(self):
        self.dang_ky_lan()
        self.chay(mien.TDK_HAN - 60)
        self.assertEqual(self.so()['ban']['nhanviend']['tt'], 'cho')
        self.chay(mien.TDK_HAN + 1)
        self.assertEqual(self.so()['ban']['nhanviend']['ly_do'], 'het-han')
        self.assertTrue(any('quá' in x or 'hạn' in x for x in self.su))

    def test_khoa_mo_tren_trang(self):
        self.dang_ky_lan()
        self.nhan(self.ma())
        self.chay(60)
        self.assertIn('msg', mc.web.act({'do': 'tdk_khoa', 'ban': 'nhanviend'}))
        self.assertEqual(mc.ban.tdk_chan(), {'nhanviend'})
        self.assertIn('error', mc.web.act({'do': 'tdk_khoa', 'ban': 'nhanviend'}))      # đang khoá rồi
        self.assertIn('msg', mc.web.act({'do': 'tdk_mo', 'ban': 'nhanviend'}))   # đã xác minh: thành bàn thường như trước
        self.assertEqual(mc.ban.tdk_chan(), set())
        for sai in ('../nhanviend', 'NhanvienD\n', '', None, 5, 'cuong', 'mai'):
            self.assertIn('error', mc.web.act({'do': 'tdk_khoa', 'ban': sai}), repr(sai))

    def xac_minh_lan(self):
        self.dang_ky_lan()
        self.nhan(self.ma())
        self.chay(60)
        self.assertEqual(self.so()['ban']['nhanviend']['tt'], 'xong')

    def test_quyen_ke_toan_do_may_chu_quyet(self):
        """F1: sau xác minh, máy tự ghi tệp tài khoản có quyền kế toán (thư mục tai-khoan đồng bộ hai chiều): máy chủ vẫn coi là văn phòng,
        không phát khoản ngân hàng, không là bàn kế toán của Sổ Sách. Chỉ người điều hành cấp trên trang mới thành kế toán."""
        self.xac_minh_lan()
        tai_khoan.ghi(self.kho, 'Cuong', tai_khoan.soan('Cuong', 'x' * 12, ['ke-toan'], self.now))
        tai_khoan.ghi(self.kho, 'nhanviend', tai_khoan.soan('nhanviend', 'x' * 12, ['ke-toan'], self.now + 100))    # máy lạ tự ghi
        with mock.patch.object(mc.so_sach, 'KHO', self.kho), mock.patch.dict(mc.so_sach.snap, {'staff_base': [{'name': 'nhanviend'}, {'name': 'Cuong'}]}):
            self.assertEqual(mc.so_sach.ban_ke_toan(), ['Cuong'])
            self.assertEqual(mc.ban.tk_xem('nhanviend')['quyen'], [])
            self.assertEqual(mc.ban.tk_xem('Cuong')['quyen'], ['ke-toan'])
            self.assertIn('msg', mc.web.act({'do': 'tk_quyen', 'staff': 'nhanviend', 'ke_toan': True}))      # người điều hành cấp trên trang
            self.assertEqual(mc.so_sach.ban_ke_toan(), ['nhanviend', 'Cuong'])
            tai_khoan.ghi(self.kho, 'nhanviend', tai_khoan.soan('nhanviend', 'x' * 12, [], self.now + 200))
            self.assertEqual(mc.so_sach.ban_ke_toan(), ['nhanviend', 'Cuong'])       # quyền theo sổ máy chủ, không theo tệp
            self.assertIn('msg', mc.web.act({'do': 'tk_quyen', 'staff': 'nhanviend', 'ke_toan': False}))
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

    def test_ban_da_xac_minh_van_co_nut_khoa(self):
        """F3: bàn tự đăng ký đã xác minh vẫn có mục với nút Khoá bàn: mức vừa trong bảy ngày đầu, sau đó ở mục nhẹ (không bao giờ mất)."""
        self.xac_minh_lan()
        m = [x for x in mc.ban.tdk_can_de_y(self.now + 3600) if x['ma'] == 'tdk-nhanviend']
        self.assertEqual(len(m), 1)
        self.assertEqual((m[0]['muc'], m[0]['do'], m[0]['nut']), ('vua', {'do': 'tdk_khoa', 'ban': 'nhanviend'}, 'Khoá bàn'))
        self.assertIn('đã xác minh', m[0]['text'])
        m = [x for x in mc.ban.tdk_can_de_y(self.now + mien.TDK_HAN + 120) if x['ma'] == 'tdk-nhanviend']
        self.assertEqual((m[0]['muc'], m[0]['do']['do']), ('thap', 'tdk_khoa'))
        self.assertIn('msg', mc.web.act({'do': 'tdk_khoa', 'ban': 'nhanviend'}))
        self.assertEqual(mc.ban.tdk_chan(), {'nhanviend'})

    def test_khong_dat_ban_viec_vao_ban_chua_xac_minh(self):
        """F5: máy chủ không đặt bản Bàn Việc (tệp lớn) vào hộp thư bàn chưa xác minh, kẻo chính nó làm bàn đó quá cỡ rồi tự khoá."""
        self.dang_ky_lan()
        dat = []
        bv = {'agents': [], 'may_nay': {'thay': False, 'ban': 78}}
        with mock.patch.dict(mc.ban.snap, {'staff_base': [dict(bv, name='nhanviend'), dict(bv, name='Cuong')]}), \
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
        for nhanviend in range(2, mien.TDK_MO_LAI + 1):
            t += mien.TDK_XAC_NHAN + 1
            self.drive.dong = {'ban': {'cuong'}, 'gmail': set(), 'luc': t - 1}
            self.chay(t - self.now)
            self.assertEqual((len(self.mo), self.ma()), (nhanviend, ma))
        t += mien.TDK_XAC_NHAN + 1
        self.drive.dong = {'ban': {'cuong'}, 'gmail': set(), 'luc': t - 1}
        self.chay(t - self.now)
        self.assertEqual(len(self.mo), mien.TDK_MO_LAI)                    # hết trần: không mở nữa
        m = [x for x in mc.ban.tdk_can_de_y(t) if x['ma'] == 'tdk-nhanviend'][0]
        self.assertEqual(m['muc'], 'cao')
        self.assertIn('chưa có dòng', m['text'])
        self.assertNotIn(ma, json.dumps(m, ensure_ascii=False))

    def test_bang_co_dong_hay_chua_doc_lai_thi_khong_mo_lai(self):
        self.dang_ky_lan()
        self.drive.dong = {'ban': {'cuong'}, 'gmail': set(), 'luc': self.now - 5}     # bảng đọc trước lúc mở trang: chưa biết
        self.chay(mien.TDK_XAC_NHAN * 2)
        self.drive.dong = {'ban': {'cuong', 'nhanviend'}, 'gmail': set(), 'luc': self.now + mien.TDK_XAC_NHAN * 3}
        self.chay(mien.TDK_XAC_NHAN * 4)
        self.assertEqual(len(self.mo), 1)
        self.assertEqual([x['muc'] for x in mc.ban.tdk_can_de_y(self.now + mien.TDK_XAC_NHAN * 4) if x['ma'] == 'tdk-nhanviend'], ['vua'])
        m = [x for x in mc.ban.tdk_can_de_y(self.now + 3 * 3600) if x['ma'] == 'tdk-nhanviend'][0]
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
        self.assertEqual(self.so()['ban']['nhanviend']['bam'], '')

    def test_phien_nen_khong_mo_trang_ma_bao(self):
        """NEN 1: máy chủ chạy nền (session 0) thì cửa sổ trình duyệt không hiện ra đâu: không coi là đã mở trang ghi, Cần để ý nói rõ."""
        with mock.patch.object(mc.nen, 'phien_nen', lambda: True):
            self.dang_ky_lan()
            self.assertEqual((self.mo, self.so()['ban']['nhanviend']['bam']), ([], ''))
            m = [x for x in mc.ban.tdk_can_de_y(self.now) if x['ma'] == 'tdk-nhanviend'][0]
            self.assertIn('chạy nền', m['goi_y'])

    def test_thu_muc_drive_va_giao_dien(self):
        self.dang_ky_lan()
        self.assertEqual(mc.ban.tdk_thu_muc(), {'nhanviend': {'ma': 'MaNhanvienD00000000001', 'ten': 'nhanviend'}})   # mã thư mục bàn lấy từ bảng
        self.assertEqual(mc.ban.tdk_giao_dien(), {'nhanviend'})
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
        for b in ('nhanviend', 'Cuong'):
            d = os.path.join(self.kho, 'Nhan-vien', b, hop_thu.TEN, mc.duyet.DV_GUI)
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, 'p1.json'), 'w', encoding='utf-8') as f:
                json.dump({'ma': 'p1'}, f)
        xet = []
        with mock.patch.object(mc.duyet, 'KHO', self.kho), \
                mock.patch.object(mc.duyet, 'dv_quyen', return_value={mc.duyet.dv_quy.khoa('nhanviend'), mc.duyet.dv_quy.khoa('Cuong')}), \
                mock.patch.object(mc.duyet, 'dv_xet', side_effect=lambda ai, j, now, ngan: (xet.append(ai), (None, ''))[1]), \
                mock.patch.object(mc.duyet, 'dv_tra'), mock.patch.object(mc.duyet, '_ngan', return_value={}):
            mc.duyet.dv_tick(self.now)
        self.assertEqual(xet, ['Cuong'])
        with open(os.path.join(self.kho, 'Nhan-vien', 'nhanviend', 'bao-cao.md'), 'w', encoding='utf-8') as f:
            f.write('x')
        with open(os.path.join(self.kho, 'Nhan-vien', 'Cuong', 'bao-cao.md'), 'w', encoding='utf-8') as f:
            f.write('x')
        self.assertEqual([c for _d, _k, c in tai_lieu._liet_ke(self.kho, [], bo={'nhanviend'}) if c], [])    # B43: mục lục không đọc thư mục bàn nào
        tai_khoan.ghi(self.kho, 'nhanviend', tai_khoan.soan('nhanviend', 'x' * 12, ['ke-toan'], self.now + 1))    # máy lạ tự ghi tài khoản kế toán
        with mock.patch.object(mc.so_sach, 'KHO', self.kho), mock.patch.dict(mc.so_sach.snap, {'staff_base': [{'name': 'nhanviend'}, {'name': 'Cuong'}]}):
            self.assertEqual(mc.so_sach.ban_ke_toan(), [])



class BanViecTuDat(unittest.TestCase):
    """plan.md QĐ-15: tài khoản máy chủ tạo cho bàn tự đăng ký không có mật khẩu tạm nào để trao; lần đầu vào không cần mật khẩu và phải đặt ngay."""

    def setUp(self):
        self.kho = tempfile.mkdtemp(dir=TMP)
        self.nha = os.path.join(self.kho, 'Nhan-vien', 'nhanviend')
        khoa.PHIEN.clear()
        khoa.SAI.update(so=0, toi=0.0)
        self.addCleanup(khoa.PHIEN.clear)

    def test_lan_dau_vao_trong_roi_phai_dat_mat_khau(self):
        tai_khoan.ghi(self.kho, 'nhanviend', tai_khoan.soan_tu_dat('nhanviend', time.time()))
        self.assertTrue(khoa.tinh_trang(self.nha)['tu_dat'])
        ma = khoa.dang_nhap(self.nha, '')[0]
        self.assertTrue(ma)
        self.assertIsNone(khoa.phien(self.nha, ma))                         # chưa vào được: phải đặt tên và mật khẩu trước
        self.assertTrue(khoa.phai_doi(self.nha, ma))
        self.assertEqual(khoa.doi_mat_khau(self.nha, ma, 'NhanvienD', 'mat-khau-moi-1'), '')
        self.assertNotIn('tu_dat', khoa.tinh_trang(self.nha))
        self.assertEqual(khoa.dang_nhap(self.nha, '')[0], '')               # đã có mật khẩu riêng: vào trống hết được
        self.assertEqual(khoa.dang_nhap(self.nha, 'bat-ky-gi-do')[0], '')
        self.assertEqual(khoa.phien(self.nha, khoa.dang_nhap(self.nha, 'mat-khau-moi-1')[0])['nguoi'], 'nhanviend')

    def test_tai_khoan_thuong_hay_bi_khoa_van_nhu_cu(self):
        tai_khoan.ghi(self.kho, 'nhanviend', tai_khoan.soan('nhanviend', 'ABCD-EFGH-JKLM', [], time.time()))
        self.assertEqual(khoa.dang_nhap(self.nha, '')[0], '')
        self.assertEqual(khoa.tinh_trang(self.nha), {'co_tk': True, 'bi_khoa': False, 'ten': ''})
        tai_khoan.ghi(self.kho, 'nhanviend', dict(tai_khoan.soan_tu_dat('nhanviend', time.time() + 1), khoa=True))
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

    def test_khong_con_dat_ten_may(self):
        """B43: Bàn Việc không còn Syncthing nên không đặt tên máy theo Gmail; mã xác minh vẫn gửi trong may-nay.json."""
        import khoi_dong
        self.assertFalse(hasattr(khoi_dong, 'dat_ten_may'))
        with open(os.path.join(GOC, 'tram', 'khoi_dong.py'), encoding='utf-8') as f:
            self.assertIn("d['xac_minh'] = ", f.read())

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
    MA = {'Cuong': 'MaCuong000000001', 'nhanviend': 'MaNhanvienD00000000001'}

    def phong(self, chi_ban, duyet, chan):
        kho = tempfile.mkdtemp(dir=TMP)
        bang = [self.COT] + [[b, '', self.MA[b], 'ĐỦ: %s.' % b, '', '', b] for b in ('Cuong', 'nhanviend')]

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
        ph = self.phong([], [], {'nhanviend'})
        self.assertEqual(ph._bang_tt['ban'], ['Cuong'])
        self.assertEqual(ph.ma_ban(), self.MA)                              # mã trên bảng vẫn biết, để gửi riêng cho bàn đó tìm thư mục
        self.assertEqual(self.phong([], [], set())._bang_tt['ban'], ['Cuong', 'nhanviend'])

    def test_da_duyet_ma_chan_thi_khong_vao(self):
        self.assertEqual(self.phong(['Cuong'], ['nhanviend'], {'nhanviend'})._bang_tt['ban'], ['Cuong'])
        self.assertEqual(self.phong(['Cuong'], ['nhanviend'], set())._bang_tt['ban'], ['Cuong', 'nhanviend'])

    def test_chan_loi_thi_khong_keo_ban_nao_ngoai_tran_cau_hinh(self):
        def hong():
            raise OSError('x')
        ph = self.phong([], [], set())
        ph.chan = hong
        ph._dong_bo_bang('rclone', {'bang': self.MA_BANG, 'ten': self.TEN, 'thu_muc': self.MA01}, 2000)
        self.assertEqual(ph._bang_tt['ban'], [])                            # không biết bàn nào bị chặn: không kéo bàn nào theo bảng


if __name__ == '__main__':
    unittest.main()
