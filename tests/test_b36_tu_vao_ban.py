# -*- coding: utf-8 -*-
"""B36: nhân viên tự vào bàn, không cần danh sách Gmail (specs/036-b36-tu-vao-ban).

Họ tên do Bàn Việc gửi là dữ liệu không tin: cùng một luật ở máy chủ, Bàn Việc và Apps Script (bài Apps Script ở cong-cu/drive-chuan-bi/kiem-thu.js).
Máy chủ không ghi gì lên Google: chỉ mở trang xác nhận của tài khoản mẹ trên trình duyệt của chính nó.
Chạy riêng: python van-phong/test_server.py test_b36_tu_vao_ban."""
import csv
import unicodedata

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu import drive_nhac

import lo_drive  # noqa: E402  (bản chép luật họ tên trên Bàn Việc)

DUNG = [                                    # (nhập, kết quả đã chuẩn)
    ('Nguyễn Thị Lan', 'Nguyễn Thị Lan'),
    ('  Nguyễn   Thị  Lan  ', 'Nguyễn Thị Lan'),
    (unicodedata.normalize('NFD', 'Võ Ngọc Cường'), 'Võ Ngọc Cường'),
    ('Lê Bá', 'Lê Bá'),
    ('ĐẶNG VĂN ĐỨC', 'ĐẶNG VĂN ĐỨC'),
]
SAI = ['', ' ', 'A', 'An', 'Lý',                         # quá ngắn, hay không ra Gmail chuẩn (phần tên dưới 3 chữ)
       'x' * 61, 'Nguyễn Văn An Bình Minh Quang Huy Long Thành',   # quá dài, Gmail chuẩn quá 26 chữ
       'Lan2', 'Lan/An', 'Lan\\An', 'Lan..An', '..', 'Lan.An', 'Lan-Anh', "O'Neil",
       'Lan\u200bAn', 'Lan\u202eAn', 'Lan\nAn', 'Lan\tAn', 'Lan\u00a0An', 'Lan\x00An', 'Lan <b>An',
       None, 5, ['Nguyễn Thị Lan'], b'Nguyen Thi Lan']


class LuatHoTen(unittest.TestCase):
    """data-model.md mục 1: luật họ tên tự nhập, giống nhau ở máy chủ và Bàn Việc."""

    def test_dung_luat(self):
        for vao, ra in DUNG:
            self.assertEqual(drive_nhac.ho_ten_tu_nhap(vao), unicodedata.normalize('NFC', ra), repr(vao))
            self.assertEqual(lo_drive.ho_ten_tu_nhap(vao), unicodedata.normalize('NFC', ra), repr(vao))
            self.assertTrue(drive_nhac.gmail_chuan(ra))

    def test_sai_luat(self):
        for vao in SAI:
            self.assertEqual(drive_nhac.ho_ten_tu_nhap(vao), '', repr(vao))
            self.assertEqual(lo_drive.ho_ten_tu_nhap(vao), '', repr(vao))

    def test_hai_ben_cung_gmail(self):
        for vao, ra in DUNG:
            self.assertEqual(drive_nhac.gmail_rut_gon(drive_nhac.gmail_chuan(ra)), lo_drive.gmail_rut_gon(lo_drive.gmail_chuan(ra)))


class LuatTrangGhi(unittest.TestCase):
    """contracts/can-de-y-drive-dk.md bước 4: chỉ nhận đúng địa chỉ /exec của một ứng dụng web Apps Script."""

    def test_dung(self):
        u = 'https://script.google.com/macros/s/AKfycbx_1234567890-abcdefXYZ/exec'
        self.assertEqual(drive_nhac.trang_ghi_hop_le(u), u)
        self.assertEqual(drive_nhac.trang_ghi_hop_le('  ' + u + ' '), u)

    def test_sai(self):
        for u in ('', None, 5, 'http://script.google.com/macros/s/AKfycbx_1234567890/exec',
                  'https://script.google.com/macros/s/AKfycbx_1234567890/exec?ban=Lan',
                  'https://script.google.com/macros/s/AKfycbx_1234567890/exec/',
                  'https://script.google.com/macros/s/AKfycbx_1234567890/dev',
                  'https://script.google.com.evil.example/macros/s/AKfycbx_1234567890/exec',
                  'https://evil.example/?https://script.google.com/macros/s/AKfycbx_1234567890/exec',
                  'https://script.google.com/macros/s/AKfy/exec',
                  'https://script.google.com/macros/s/AKfycbx 1234567890/exec',
                  'https://script.google.com/macros/s/AKfycbx_1234567890/exec#x',
                  'file:///C:/Windows/system32/calc.exe'):
            self.assertEqual(drive_nhac.trang_ghi_hop_le(u), '', repr(u))


HT_LAN = 'Nguyễn Thị Lan'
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


class HopThuHoTen(unittest.TestCase):
    """contracts/may-nay-ho-ten.md: máy chủ đọc ho_ten của may-nay.json có giới hạn, kiểm lại luật, không đưa ra /api/state."""

    def setUp(self):
        self.hop = os.path.join(tempfile.mkdtemp(dir=TMP), '_hop-thu')

    def test_doc_dung(self):
        ghi_may_nay(self.hop, {'v': 1, 'may': 'PC-LAN', 'ho_ten': '  Nguyễn  Thị Lan '})
        self.assertEqual(hop_thu.may_nay_ho_ten(self.hop, time.time()), HT_LAN)

    def test_khong_nhan(self):
        now = time.time()
        for j, tuoi in (({'v': 1}, 0), ({'ho_ten': 'Lan/../An'}, 0), ({'ho_ten': 5}, 0), ({'ho_ten': HT_LAN}, 3600),
                        ('[1, 2]', 0), ('{hỏng', 0), (json.dumps({'ho_ten': HT_LAN, 'dem': 'x' * 8000}), 0)):
            ghi_may_nay(self.hop, j, tuoi)
            self.assertEqual(hop_thu.may_nay_ho_ten(self.hop, now), '', repr(j)[:60])
        self.assertEqual(hop_thu.may_nay_ho_ten(os.path.join(TMP, 'khong-co'), now), '')

    def test_khong_ra_trang_thai_chung(self):
        ghi_may_nay(self.hop, {'v': 1, 'may': 'PC-LAN', 'phien_ban': 70, 'ho_ten': HT_LAN})
        j, mt = hop_thu._doc_may_nay(self.hop, time.time())
        self.assertNotIn(HT_LAN, json.dumps(hop_thu._loc_may_nay(j, mt), ensure_ascii=False))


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
    """Phòng Drive giả cho phần lắp ráp: chỉ hai thứ ban.py đọc."""

    def __init__(self, dong, tg=TG):
        self.dong, self.tg = dong, tg

    def bang_dong(self):
        return self.dong

    def cau_hinh_bang(self):
        return {'bang': 'x' * 20, 'ten': 'Bảng', 'thu_muc': 'y' * 20, 'trang_ghi': self.tg}


class CanDeYDriveDk(unittest.TestCase):
    """contracts/can-de-y-drive-dk.md: mục Cần để ý cho bàn đã duyệt máy, đã gửi họ tên, bảng chưa có dòng; lệnh drive_dk mở trang xác nhận."""

    def setUp(self):
        from unittest import mock
        self.kho = tempfile.mkdtemp(dir=TMP)
        self.duyet = ['Lan', 'Hoa']
        self.drive = DriveGia({'ban': {'cuong'}, 'gmail': {'blsvongoccuong@gmail.com'}})    # Gmail rút gọn, như bang_dong()
        self.mo = []
        for p in (mock.patch.object(mc.ban, 'KHO', self.kho), mock.patch.object(mc.ban, 'ban_da_duyet', lambda: list(self.duyet), create=True),
                  mock.patch.object(mc.ban, '_phong_drive', lambda: self.drive, create=True),
                  mock.patch.object(mc.so_sach, 'mo_trang', lambda u: self.mo.append(u))):
            p.start()
            self.addCleanup(p.stop)
        mc.ban.DK['luc'] = 0

    def ho_ten(self, ban, h, tuoi=0):
        ghi_may_nay(os.path.join(self.kho, 'Nhan-vien', ban, '_hop-thu'), {'v': 1, 'ho_ten': h}, tuoi)

    def muc(self):
        mc.ban.DK['luc'] = 0
        return mc.ban.dk_can_de_y()

    def test_hien_mot_muc_khong_co_ho_ten(self):
        self.ho_ten('Lan', HT_LAN)
        ds = self.muc()
        self.assertEqual(len(ds), 1)
        m = ds[0]
        self.assertEqual(m['do'], {'do': 'drive_dk', 'ban': 'Lan'})
        self.assertTrue(m['nut'])
        self.assertIn('Lan', m['text'])
        chu = json.dumps(ds, ensure_ascii=False).lower()
        for x in ('nguyễn', 'thị', 'nguyenthilan', '@gmail'):
            self.assertNotIn(x, chu)

    def test_thieu_dieu_kien_thi_khong_hien(self):
        self.ho_ten('Lan', HT_LAN)
        self.drive.dong = None                                  # bảng chưa đọc được lần nào
        self.assertEqual(self.muc(), [])
        self.drive.dong = {'ban': {'cuong', 'lan'}, 'gmail': set()}     # bảng đã có dòng mang tên gọn "lan" (vd "Lân")
        self.assertEqual(self.muc(), [])
        self.drive.dong = {'ban': {'cuong'}, 'gmail': set()}
        self.duyet = ['Hoa']                                    # Lan chưa duyệt máy (hay đã bỏ duyệt)
        self.assertEqual(self.muc(), [])
        self.duyet = ['Lan', mc.doi_may.DOI_NGUOI]
        self.ho_ten(mc.doi_may.DOI_NGUOI, 'Trần Văn Bình')
        self.assertEqual([m['do']['ban'] for m in self.muc()], ['Lan'])   # đội máy chủ không bao giờ
        for sai, tuoi in (('Lan/../An', 0), ('Lan2', 0), (HT_LAN, 3600)):
            self.ho_ten('Lan', sai, tuoi)
            self.assertEqual([m for m in self.muc() if 'Lan' in m['ma']], [], repr(sai))

    def test_trung_gmail_khong_co_nut(self):
        self.ho_ten('Lan', HT_LAN)
        self.ho_ten('Hoa', 'Nguyen Thi Lan')                    # cùng Gmail chuẩn với Lan
        ds = {m['ma']: m for m in self.muc()}
        self.assertEqual(len(ds), 2)
        for m in ds.values():
            self.assertNotIn('do', m)
            self.assertNotIn('nut', m)
        self.assertIn('Hoa', ds['drive-dk-Lan']['goi_y'])
        self.assertIn('Lan', ds['drive-dk-Hoa']['goi_y'])
        self.ho_ten('Hoa', 'Võ Ngọc Cường')                     # trùng Gmail chuẩn của một dòng có sẵn trên bảng
        ds = {m['ma']: m for m in self.muc()}
        self.assertIn('do', ds['drive-dk-Lan'])
        self.assertNotIn('do', ds['drive-dk-Hoa'])
        self.assertNotIn('Ngọc', json.dumps(ds, ensure_ascii=False))

    def test_chua_co_trang_ghi(self):
        self.ho_ten('Lan', HT_LAN)
        self.drive.tg = ''
        m = self.muc()[0]
        self.assertNotIn('do', m)
        self.assertIn('trang_ghi', m['goi_y'])

    def test_lenh_mo_dung_trang(self):
        import urllib.parse
        self.ho_ten('Lan', '  Nguyễn Thị   Lan ')
        r = mc.web.act({'do': 'drive_dk', 'ban': 'Lan', 'ho_ten': 'Kẻ Mạo Danh', 'url': 'https://evil.example/'})
        self.assertIn('msg', r, r)
        self.assertEqual(len(self.mo), 1)
        u = urllib.parse.urlsplit(self.mo[0])
        self.assertEqual(urllib.parse.urlunsplit(u._replace(query='')), TG)
        self.assertEqual(urllib.parse.parse_qs(u.query), {'ban': ['Lan'], 'ho_ten': [HT_LAN]})    # họ tên đọc lại từ hộp thư, không từ trang
        self.assertNotIn('Nguyễn', r['msg'])

    def test_lenh_tu_choi(self):
        self.ho_ten('Lan', HT_LAN)
        for ban in ('../Lan', 'Lan\n', '', None, 5, ['Lan'], 'Cuong', 'Hoa'):
            r = mc.web.act({'do': 'drive_dk', 'ban': ban})
            self.assertIn('error', r, repr(ban))
        self.drive.dong = {'ban': {'cuong', 'lan'}, 'gmail': set()}       # bảng vừa có dòng Lan sau khi trang hiện mục
        self.assertIn('error', mc.web.act({'do': 'drive_dk', 'ban': 'Lan'}))
        self.drive.dong = {'ban': {'cuong'}, 'gmail': set()}
        self.drive.tg = ''
        self.assertIn('error', mc.web.act({'do': 'drive_dk', 'ban': 'Lan'}))
        self.assertEqual(self.mo, [])

    def test_mo_hong(self):
        from unittest import mock
        self.ho_ten('Lan', HT_LAN)

        def hong(u):
            raise OSError('không có trình duyệt')
        with mock.patch.object(mc.so_sach, 'mo_trang', hong):
            self.assertIn('error', mc.web.act({'do': 'drive_dk', 'ban': 'Lan'}))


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
        tm = [(os.path.join(n, 'Lan'), 2), (os.path.join(n, 'Lan') + os.sep, 2), (os.path.join(n, 'Hoa'), 1), (os.path.join(n, 'Mai'), 3),
              (os.path.join(n, 'Tu', 'Con'), 2), (os.path.join(self.kho, 'Chung'), 5), (os.path.join(n, 'Bad_Ten'), 2), (os.path.join(n, '02_BaoCao_DaDuyet'), 2),
              (os.path.join(n, 'Doi-may'), 2), (os.path.join(n, '..', 'Lan'), 2), ('', 2), (None, 2), (os.path.join(n, 'Ba'), '2')]
        self.assertEqual(mien.ban_co_may(tm, n, ('doi-may',)), ['Lan', 'Mai'])

    def xml(self, *thu_muc):
        with open(self.cfg, 'w', encoding='utf-8') as f:
            f.write('<configuration version="37">' + ''.join(
                '<folder id="nv-%s" label="%s" path="%s" type="sendreceive">%s</folder>' % (t.lower(), t, os.path.join(self.nha, t), ''.join('<device id="%s"></device>' % d for d in ds))
                for t, ds in thu_muc) + '<device id="MAYCHU" name="may chu"></device></configuration>')
        t = time.time() + len(thu_muc)                     # giờ sửa đổi mỗi lần viết
        os.utime(self.cfg, (t, t))

    def test_doc_tep(self):
        self.assertEqual(mc.ban.ban_da_duyet(), [])        # chưa có tệp: không bàn nào
        self.xml(('Lan', ['MAYCHU', 'LAN-PC']), ('Hoa', ['MAYCHU']), ('Mai', ['MAYCHU', 'MAYCHU']), (mc.doi_may.DOI_NGUOI, ['MAYCHU', 'X']))
        self.assertEqual(mc.ban.ban_da_duyet(), ['Lan'])
        with open(self.cfg, 'w', encoding='utf-8') as f:   # Syncthing đang ghi lại tệp (hỏng giữa chừng): giữ lần đọc được gần nhất
            f.write('<configuration><folder')
        os.utime(self.cfg, (time.time() + 99, time.time() + 99))
        self.assertEqual(mc.ban.ban_da_duyet(), ['Lan'])
        self.xml(('Lan', ['MAYCHU']), ('Hoa', ['MAYCHU', 'HOA-PC']))   # gỡ máy của Lan, duyệt máy của Hoa
        self.assertEqual(mc.ban.ban_da_duyet(), ['Hoa'])


class TranKeo(unittest.TestCase):
    """data-model.md mục 3: trần kéo hiệu lực = drive_chi_ban + (bàn đã duyệt có dòng ĐỦ đúng mã trên bảng)."""
    TEN, MA_BANG, MA01 = 'Bảng nhân sự', '11CUx9iRsoIuG9koGnTJBBc6Z7PNhP-sqlV9ZgZ44Gug', 'MaThuMuc01xxxxxx'
    COT = ['Bàn', 'Gmail nhân sự', 'Mã thư mục bàn', 'Trạng thái', 'Lúc kiểm', 'Dấu (máy dùng)', 'Họ và tên']
    MA = {'Cuong': 'MaCuong000000001', 'Lan': 'MaLan00000000001', 'Mai': 'MaMai00000000001'}

    def phong(self, chi_ban, duyet):
        kho = tempfile.mkdtemp(dir=TMP)
        bang = [self.COT] + [[b, '', self.MA[b], 'ĐỦ: %s.' % b, '', '', ''] for b in ('Cuong', 'Lan', 'Mai')]

        def ra(lenh, het_gio):
            if lenh[1] == 'cat':
                s = io.StringIO()
                csv.writer(s).writerows(bang)
                return 0, s.getvalue().encode('utf-8')
            if lenh[1] == 'lsjson' and '--files-only' in lenh:
                return 0, json.dumps([{'Name': self.TEN + '.csv', 'IsDir': False, 'ID': self.MA_BANG}], ensure_ascii=False).encode('utf-8')
            if lenh[1] == 'lsjson' and '--dirs-only' in lenh:     # Mai trên Drive mang mã khác dòng bảng: không nhận
                return 0, json.dumps([{'Name': 'Cuong', 'IsDir': True, 'ID': self.MA['Cuong']}, {'Name': 'Lan', 'IsDir': True, 'ID': self.MA['Lan']},
                                      {'Name': 'Mai', 'IsDir': True, 'ID': 'MaKhac000000001'}]).encode('utf-8')
            return 3, b''
        cf = {'bang': self.MA_BANG, 'ten': self.TEN, 'thu_muc': self.MA01}
        ph = phong_drive.TaiLieuDrive(kho, rclone=lambda: 'rclone', chay_ra=ra, bang_nhan_su=lambda: cf, chi_ban=lambda: chi_ban, da_duyet=duyet)
        return ph, ph.cau_hinh_bang()

    def nguon(self, ph):
        return sorted(ng['con'] for ng in ph._doc_so()['nguon'] if ng['noi'] == 'ma')

    def test_ban_da_duyet_vao_roi_ra(self):
        ds = ['Lan', 'Hoa', 'Mai']                     # Hoa: không có dòng; Mai: dòng sai mã
        ph, cf = self.phong(['Cuong'], lambda: list(ds))
        self.assertEqual(ph._chi_ban_cau_hinh(), ['Cuong'])           # chưa đọc bảng: chỉ trần cấu hình
        ph._dong_bo_bang('rclone', cf, 1000)
        self.assertEqual(ph._bang_tt['ban'], ['Cuong', 'Lan'])
        self.assertEqual(self.nguon(ph), ['Cuong', 'Lan'])
        self.assertEqual(ph.ds_chi_ban(), ['Cuong', 'Lan'])
        self.assertEqual(ph._chi_ban_cau_hinh(), ['Cuong', 'Lan'])
        self.assertEqual(ph._loc({'con': 'Lan'}), [])
        ds.remove('Lan')                                              # bỏ duyệt máy của Lan
        ph._dong_bo_bang('rclone', cf, 2000)
        self.assertEqual(ph._bang_tt['ban'], ['Cuong'])
        self.assertEqual(self.nguon(ph), ['Cuong'])
        self.assertEqual(ph._loc({'con': 'Lan'}), ['--filter', '- **'])

    def test_tran_rong_hay_hong_giu_nghia_cu(self):
        ph, cf = self.phong([], lambda: ['Lan'])
        ph._dong_bo_bang('rclone', cf, 1000)
        self.assertEqual(ph._chi_ban_cau_hinh(), [])                  # [] vẫn là không giới hạn
        self.assertEqual(ph._bang_tt['ban'], ['Cuong', 'Lan'])         # Mai: mã trên bảng khác mã thư mục, như hôm nay
        for hong in ('../x', 5, ['Cuong', 'a/b']):
            ph, cf = self.phong(hong, lambda: ['Lan'])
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
        ph, cf = self.phong(['Cuong'], lambda: ['Lan'])
        ph._dong_bo_bang('rclone', cf, 1000)
        self.assertEqual(drive_nhac.giao_dien_moi_cho(None, ph._chi_ban_cau_hinh(), set()), {'Cuong', 'Lan'})
        self.assertEqual(drive_nhac.giao_dien_moi_cho(None, ph._chi_ban_cau_hinh(), {'Lan'}), {'Cuong'})   # bàn kế toán không tự bật


class BanViecHoTen(unittest.TestCase):
    """T007: Bàn Việc hỏi họ tên khi chưa có, lưu vào tram.json, gửi qua may-nay.json chỉ khi đúng luật (FR-001, FR-003; research R7)."""

    def setUp(self):
        import khoi_dong
        self.kd, self.d = khoi_dong, tempfile.mkdtemp()
        self.c = {'thu_muc': os.path.join(self.d, 'Lan')}
        os.makedirs(os.path.join(self.c['thu_muc'], '_hop-thu'))
        cu = khoi_dong.CAU_HINH
        khoi_dong.CAU_HINH = os.path.join(self.d, 'tram.json')
        self.addCleanup(setattr, khoi_dong, 'CAU_HINH', cu)
        self.addCleanup(shutil.rmtree, self.d, True)

    def ban_nay(self, j):
        with open(os.path.join(self.c['thu_muc'], '_hop-thu', 'ban-nay.json'), 'w', encoding='utf-8') as f:
            json.dump(j, f, ensure_ascii=False)

    def test_can_hoi_khi_chua_co_ho_ten(self):
        self.assertTrue(self.kd.can_hoi_ho_ten(self.c))
        for sai in ('Lan/An', 'x', 5, None):
            self.assertTrue(self.kd.can_hoi_ho_ten(dict(self.c, ho_ten=sai)), repr(sai))
        self.assertFalse(self.kd.can_hoi_ho_ten(dict(self.c, ho_ten='Nguyễn Thị Lan')))

    def test_bang_da_gui_ho_ten_thi_khong_hoi(self):
        self.ban_nay({'tai_khoan_google': {'ho_ten': 'Nguyễn Thị Lan', 'gmail': 'bls.nguyenthilan@gmail.com'}})
        self.assertFalse(self.kd.can_hoi_ho_ten(self.c))
        self.ban_nay({'tai_khoan_google': {'ho_ten': 'Lan\nAn'}})          # họ tên sai luật từ máy chủ: như chưa có
        self.assertTrue(self.kd.can_hoi_ho_ten(self.c))

    def test_luu_ho_ten_vao_tram_json(self):
        self.assertEqual(self.kd.luu_ho_ten(self.c, '  Nguyễn   Thị Lan '), 'Nguyễn Thị Lan')
        with open(self.kd.CAU_HINH, encoding='utf-8') as f:
            self.assertEqual(json.load(f), dict(self.c, ho_ten='Nguyễn Thị Lan'))
        self.assertEqual(self.c['ho_ten'], 'Nguyễn Thị Lan')               # luồng chính thấy ngay ở lượt kể kế

    def test_ho_ten_sai_khong_luu(self):
        for sai in SAI:
            self.assertEqual(self.kd.luu_ho_ten(self.c, sai), '', repr(sai))
        self.assertFalse(os.path.exists(self.kd.CAU_HINH))
        self.assertNotIn('ho_ten', self.c)

    def test_xem_truoc_neu_gmail(self):
        self.assertIn('bls.nguyenthilan@gmail.com', self.kd.xem_truoc_ho_ten('Nguyễn Thị Lan'))
        for sai in ('Lan2', 'Lan/An', ''):
            self.assertNotIn('@', self.kd.xem_truoc_ho_ten(sai), sai)

    def test_may_nay_co_ho_ten_chi_khi_hop_le(self):
        d = {'may': 'PC'}
        self.assertEqual(self.kd.them_ho_ten(d, dict(self.c, ho_ten=' Nguyễn  Thị Lan')), {'may': 'PC', 'ho_ten': 'Nguyễn Thị Lan'})
        for sai in ('Lan/An', 'Lan\nAn', 5, None):
            self.assertEqual(self.kd.them_ho_ten({'may': 'PC'}, dict(self.c, ho_ten=sai)), {'may': 'PC'}, repr(sai))
        self.assertEqual(self.kd.them_ho_ten({'may': 'PC'}, self.c), {'may': 'PC'})

    def test_gan_vao_ca_lam_viec(self):
        import inspect
        nguon = inspect.getsource(self.kd.chay_ca)
        self.assertIn('them_ho_ten(', nguon)                           # lượt kể mỗi phút gửi họ tên
        self.assertIn('can_hoi_ho_ten(c)', nguon)                     # hỏi sau khi cửa sổ chờ đã đóng, ở luồng riêng


if __name__ == '__main__':
    unittest.main()
