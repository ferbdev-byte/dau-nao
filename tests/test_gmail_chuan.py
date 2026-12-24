# -*- coding: utf-8 -*-
"""Gmail chuẩn của từng bàn, phía máy chủ (spec 018, nhóm C): đọc cột "Họ và tên" của bảng nhân sự (chỉ đọc), tính Gmail chuẩn
bls.<họ và tên>@gmail.com, ghi tai_khoan_google vào ban-nay.json của đúng bàn, và dòng Gmail trên trang điều hành.

Họ tên và Gmail không ra tệp trạng thái chung, sổ phòng Drive, server.log hay bàn khác (FR-020, SC-005).
Chạy cùng mọi kiểm thử khác: python van-phong/test_server.py (hay chỉ file này: python van-phong/test_server.py test_gmail_chuan)."""
import csv
import re
import unicodedata

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu import drive_nhac

MAU = os.path.join(GOC, 'tests', 'mau-gmail-chuan.json')
LAM = '01_LamViec_NhanSu'
MA_AN, MA_BINH = '1AnAnAnAnAnAnAnAn', '1BinhBinhBinhBinh'
HO_TEN = 'Phạm Gia Khiêm'                       # họ tên riêng của bài này: không bài nào khác ghi chữ này ra đĩa
GMAIL = 'bls.phamgiakhiem@gmail.com'


def doc_byte(p):
    if not os.path.isfile(p):
        return None
    with open(p, 'rb') as f:
        return f.read()


def tra_tep(p, cu):
    if cu is None:
        if os.path.isfile(p):
            os.remove(p)
    else:
        with open(p, 'wb') as f:
            f.write(cu)


class GmailChuanMayChu(unittest.TestCase):
    """Quy tắc thuần (data-model.md mục 1, 2) và phần đọc cột "Họ và tên" của phòng Drive (contracts/may-chu-gmail.md mục 2)."""

    # ---------- B55: Gmail ngoại lệ luật bls. ----------
    def test_b55_gmail_ngoai_le(self):
        f = drive_nhac.gmail_ngoai_le
        v = {' Sep.Rieng@Gmail.com ': 'nhanviena', 'bls.an@gmail.com': 'An'}
        self.assertEqual(f(v, 'NhanvienA'), 'sep.rieng@gmail.com')               # không phân biệt hoa thường, cả tên bàn
        self.assertEqual(f(v, 'An'), 'bls.an@gmail.com')
        self.assertEqual(f(v, 'Binh'), '')                                       # bàn khác: không có ngoại lệ
        self.assertEqual(f({'a@gmail.com': 'An', 'b@gmail.com': 'an'}, 'An'), '')  # hai email cho một bàn: không đoán
        for sai in (None, [], 'a@gmail.com', {'khong-phai-email': 'An'}, {'a@gmail.com': 5}, {'a@gmail.com': [5, None]}, {'a@gmail.com': []}):
            self.assertEqual(f(sai, 'An'), '')
        self.assertEqual(f(v, None), '')
        n = {'NhanVienAOneDrive@gmail.com': ['NhanvienA', ' admin ']}              # một người hai máy: danh sách bàn
        self.assertEqual(f(n, 'NhanvienA'), 'nhanvienaonedrive@gmail.com')
        self.assertEqual(f(n, 'Admin'), 'nhanvienaonedrive@gmail.com')
        self.assertEqual(f(n, 'An'), '')                                         # bàn ngoài danh sách: vẫn chặn
        self.assertEqual(f({'a@gmail.com': ['An', 5]}, 'An'), 'a@gmail.com')     # phần tử sai kiểu bỏ qua
        self.assertEqual(f({'a@gmail.com': ['An'], 'b@gmail.com': 'an'}, 'An'), '')   # hai email cho một bàn: không đoán


    # ---------- quy tắc thuần ----------
    def test_gmail_chuan_dung_bo_mau_chung(self):
        with open(MAU, encoding='utf-8') as f:
            mau = json.load(f)
        for x in mau['gmail']:
            self.assertEqual(drive_nhac.gmail_chuan(x['ho_ten']), x['gmail'], x['vi_sao'])
        for x in mau['so_sanh']:
            self.assertEqual(drive_nhac.gmail_rut_gon(x['a']) == drive_nhac.gmail_rut_gon(x['b']), x['bang'], (x['a'], x['b']))
        self.assertEqual(drive_nhac.TIEN_TO_GMAIL, 'bls.')

    def test_khong_phai_chuoi_cho_rong(self):
        for x in (None, 5, 3.5, ['Võ Ngọc Cường'], {'a': 1}, b'abc'):
            self.assertEqual(drive_nhac.gmail_chuan(x), '', repr(x))
            self.assertEqual(drive_nhac.gmail_rut_gon(x), '', repr(x))

    def test_ho_ten_hop_le(self):
        self.assertEqual(drive_nhac.ho_ten_hop_le('  Võ Ngọc Cường '), 'Võ Ngọc Cường')
        self.assertEqual(drive_nhac.ho_ten_hop_le(unicodedata.normalize('NFD', 'Võ Ngọc Cường')), unicodedata.normalize('NFC', 'Võ Ngọc Cường'))
        self.assertEqual(drive_nhac.ho_ten_hop_le('A'), 'A')
        self.assertEqual(drive_nhac.ho_ten_hop_le('x' * 120), 'x' * 120)
        for x in ('', '   ', 'x' * 121, 'NhanvienD\x01', 'NhanvienD\nAn', 'NhanvienD\tAn', 'NhanvienD\x7f', None, 5, ['NhanvienD']):
            self.assertIsNone(drive_nhac.ho_ten_hop_le(x), repr(x))

    # ---------- đọc bảng ----------
    TEN, MA_BANG, MA01 = 'Bảo Long - Thư mục nhân sự (quản trị)', '11CUx9iRsoIuG9koGnTJBBc6Z7PNhP-sqlV9ZgZ44Gug', 'MaThuMuc01xxxxxx'
    MA_CUONG, MA_TD = 'MaCuong000000001', 'MaNhanvienA000001'
    COT = ['Bàn', 'Gmail nhân sự', 'Mã thư mục bàn', 'Trạng thái', 'Lúc kiểm', 'Dấu (máy dùng)']

    def phong_gia(self, bang):
        """Phòng Drive trên một kho tạm riêng; ba lệnh chỉ đọc của bảng trả CSV giả (bang[0] là các dòng, None là bảng hỏng)."""
        kho = tempfile.mkdtemp(dir=TMP)
        self.lenh = []

        def ra(lenh, het_gio):
            self.lenh.append(lenh)
            if lenh[1] == 'cat':
                if bang[0] is None:
                    return 3, b''
                s = io.StringIO()
                csv.writer(s).writerows(bang[0])
                return 0, s.getvalue().encode('utf-8')
            if lenh[1] == 'lsjson' and '--files-only' in lenh:
                return 0, json.dumps([{'Name': self.TEN + '.csv', 'IsDir': False, 'ID': self.MA_BANG}], ensure_ascii=False).encode('utf-8')
            if lenh[1] == 'lsjson' and '--dirs-only' in lenh:
                return 0, json.dumps([{'Name': 'Cuong', 'IsDir': True, 'ID': self.MA_CUONG}, {'Name': 'NhanvienA', 'IsDir': True, 'ID': self.MA_TD}]).encode('utf-8')
            return 3, b''
        ph = phong_drive.TaiLieuDrive(kho, rclone=lambda: 'rclone', chay_ra=ra)
        return ph, kho, {'bang': self.MA_BANG, 'ten': self.TEN, 'thu_muc': self.MA01}

    def dong(self, ban, ma, tt, ho_ten=None):
        r = [ban, ban.lower() + '@gmail.com', ma, tt, '22/11/2026 18:00', '{"fp":"x","luc":1}']
        return r if ho_ten is None else r + [ho_ten]

    def test_cot_ho_va_ten_o_vi_tri_7(self):
        bang = [[self.COT + ['Họ và tên'], self.dong('Cuong', self.MA_CUONG, 'ĐỦ: Cuong.', 'Võ Ngọc Cường'),
                 self.dong('NhanvienA', self.MA_TD, 'CHỜ (tự động đang tắt).', 'Nguyễn Văn Mẫu')]]     # dòng chưa được nhận: không lấy họ tên
        ph, kho, cf = self.phong_gia(bang)
        self.assertEqual(ph.ho_ten_ban(), {})                                                   # chưa đọc bảng lần nào
        ph._dong_bo_bang('rclone', cf, 1000)
        self.assertEqual(ph._bang_ds, ['Cuong'])
        self.assertEqual(ph.ho_ten_ban(), {'Cuong': 'Võ Ngọc Cường'})
        ph.ho_ten_ban()['Cuong'] = 'sua'                                                         # trả bản chép
        self.assertEqual(ph.ho_ten_ban(), {'Cuong': 'Võ Ngọc Cường'})
        for l in self.lenh:                                                                      # chỉ lệnh đọc
            self.assertIn(l[1], ('lsjson', 'cat'), l)
        # họ tên không vào sổ, trạng thái bảng hay bất cứ tệp nào phòng Drive ghi
        chu = json.dumps([ph._doc_so(), ph._bang_tt], ensure_ascii=False)
        for d, _c, fs in os.walk(kho):
            for f in fs:
                chu += (doc_byte(os.path.join(d, f)) or b'').decode('utf-8', 'replace')
        for x in ('Võ Ngọc Cường', 'Nguyễn Văn Mẫu', 'bls.'):
            self.assertNotIn(x, chu)

    def test_tim_cot_theo_tieu_de(self):
        cot = self.COT + ['Ghi chú', '  ' + unicodedata.normalize('NFD', 'Họ và tên') + ' ']   # cột ở chỗ khác, tiêu đề NFD và có khoảng trắng
        bang = [[cot, self.dong('Cuong', self.MA_CUONG, 'ĐỦ: Cuong.', 'x') + [' Võ Ngọc Cường ']]]
        ph, _k, cf = self.phong_gia(bang)
        ph._dong_bo_bang('rclone', cf, 1000)
        self.assertEqual(ph.ho_ten_ban(), {'Cuong': 'Võ Ngọc Cường'})

    def test_khong_co_cot_thi_rong_va_nhan_ban_nhu_cu(self):
        bang = [[self.COT, self.dong('Cuong', self.MA_CUONG, 'ĐỦ: Cuong.'), self.dong('NhanvienA', self.MA_TD, 'ĐÃ LÀM: đã cấp quyền.')]]
        ph, _k, cf = self.phong_gia(bang)
        ph._dong_bo_bang('rclone', cf, 1000)
        self.assertEqual(ph._bang_ds, ['Cuong', 'NhanvienA'])
        self.assertEqual(ph.ho_ten_ban(), {})
        self.assertEqual(phong_drive.BANG_HO_TEN, 'Họ và tên')

    def test_ho_ten_sai_luat_bi_bo(self):
        for xau in ('Võ\x01Cường', '', '   ', 'x' * 121):
            bang = [[self.COT + ['Họ và tên'], self.dong('Cuong', self.MA_CUONG, 'ĐỦ: Cuong.', xau),
                     self.dong('NhanvienA', self.MA_TD, 'ĐỦ: NhanvienA.', 'Nguyễn Văn Mẫu')]]
            ph, _k, cf = self.phong_gia(bang)
            ph._dong_bo_bang('rclone', cf, 1000)
            self.assertEqual(ph._bang_ds, ['Cuong', 'NhanvienA'], repr(xau))                       # bàn vẫn được nhận
            self.assertEqual(ph.ho_ten_ban(), {'NhanvienA': 'Nguyễn Văn Mẫu'}, repr(xau))

    def test_bang_hong_thi_giu_lan_doc_gan_nhat(self):
        bang = [[self.COT + ['Họ và tên'], self.dong('Cuong', self.MA_CUONG, 'ĐỦ: Cuong.', 'Võ Ngọc Cường')]]
        ph, _k, cf = self.phong_gia(bang)
        ph._dong_bo_bang('rclone', cf, 1000)
        bang[0] = None
        ph._dong_bo_bang('rclone', cf, 2000)
        self.assertEqual(ph.ho_ten_ban(), {'Cuong': 'Võ Ngọc Cường'})
        self.assertEqual(ph._bang_ds, ['Cuong'])


class GmailChuanMayChuBan5(unittest.TestCase):
    """Bản 5 (PR-2): đọc bảng sớm sau khởi động (QĐ-26, N1, research R18) và luật họ tên chặn Cf, Zl, Zp (QĐ-27, S2, research R20)."""
    G = GmailChuanMayChu

    def phong(self, bang):
        """Phòng Drive vừa khởi động (_bang_ds is None): có cấu hình bảng, đã nối Drive, kéo mỗi 15 phút trong giờ làm.
        self.ra: lệnh chỉ đọc (lsjson, cat); self.chay: lệnh kéo tệp (phải rỗng)."""
        G, kho = self.G, tempfile.mkdtemp(dir=TMP)
        self.ra, self.chay = [], []

        def ra(lenh, het_gio):
            self.ra.append(lenh)
            if lenh[1] == 'cat':
                if bang[0] is None:
                    return 3, b''
                s = io.StringIO()
                csv.writer(s).writerows(bang[0])
                return 0, s.getvalue().encode('utf-8')
            if lenh[1] == 'lsjson' and '--files-only' in lenh:
                return 0, json.dumps([{'Name': G.TEN + '.csv', 'IsDir': False, 'ID': G.MA_BANG}], ensure_ascii=False).encode('utf-8')
            if lenh[1] == 'lsjson' and '--dirs-only' in lenh:
                return 0, json.dumps([{'Name': 'Cuong', 'IsDir': True, 'ID': G.MA_CUONG}]).encode('utf-8')
            return 3, b''
        cf = {'bang': G.MA_BANG, 'ten': G.TEN, 'thu_muc': G.MA01}
        ph = phong_drive.TaiLieuDrive(kho, rclone=lambda: 'rclone', co_remote=lambda: True, chay=lambda l, h: self.chay.append(l) or 0,
                                      chay_ra=ra, lap=900, bang_nhan_su=lambda: dict(cf))
        return ph, kho

    def bang(self):
        G = self.G
        return [[G.COT + ['Họ và tên'], G.dong(G, 'Cuong', G.MA_CUONG, 'ĐỦ: Cuong.', HO_TEN)]]

    @staticmethod
    def luc(h, m):
        return time.mktime((2026, 11, 24, h, m, 0, 0, 0, -1))

    def cho_xong(self, ph):
        het = time.time() + 5
        while ph._keo.locked() and time.time() < het:
            time.sleep(0.01)
        self.assertFalse(ph._keo.locked())

    def kiem_giua_hai_luot(self, ph, now, lan_truoc):
        so = ph._doc_so()
        so['lan']['luc'], so['lan']['ngay'] = lan_truoc, '2026-11-24'           # lượt kéo trước vừa xong: chưa tới lượt kéo
        kq = ph.kiem({}, now)                                                     # khoá kéo được lấy ngay trong kiem, trước khi luồng đọc chạy
        self.cho_xong(ph)
        return kq

    def test_doc_bang_ngay_sau_khoi_dong_khong_keo_tep(self):
        for h, m, truoc in ((10, 0, self.luc(9, 55)), (22, 0, self.luc(21, 30))):
            ph, kho = self.phong(self.bang())
            self.assertIsNone(ph._bang_ds)
            kq = self.kiem_giua_hai_luot(ph, self.luc(h, m), truoc)
            self.assertEqual(ph.ho_ten_ban(), {'Cuong': HO_TEN}, (h, m))
            self.assertEqual(ph._bang_ds, ['Cuong'])
            self.assertEqual(self.chay, [], (h, m))                                  # không lệnh kéo tệp nào
            for l in self.ra:
                self.assertIn(l[1], ('lsjson', 'cat'), l)
            chu = json.dumps(kq, ensure_ascii=False, default=str)                    # họ tên không vào trạng thái hay tệp nào
            for d, _c, fs in os.walk(kho):
                for f in fs:
                    chu += (doc_byte(os.path.join(d, f)) or b'').decode('utf-8', 'replace')
            self.assertNotIn(HO_TEN, chu)

    def test_doc_hong_thu_lai_moi_phut(self):
        bang = [None]
        ph, _k = self.phong(bang)
        t0, truoc = self.luc(10, 0), self.luc(9, 55)
        self.kiem_giua_hai_luot(ph, t0, truoc)
        self.assertEqual(sum(l[1] == 'cat' for l in self.ra), 1)                       # đã thử đọc, hỏng
        self.assertIsNone(ph._bang_ds)
        bang[0] = self.bang()[0]
        self.kiem_giua_hai_luot(ph, t0 + 59, truoc)
        self.assertEqual(sum(l[1] == 'cat' for l in self.ra), 1)                       # chưa đủ 60 giây: không thử lại
        self.kiem_giua_hai_luot(ph, t0 + 60, truoc)
        self.assertEqual(sum(l[1] == 'cat' for l in self.ra), 2)
        self.assertEqual(ph.ho_ten_ban(), {'Cuong': HO_TEN})
        self.kiem_giua_hai_luot(ph, t0 + 200, truoc)                                   # đã đọc được: thôi đọc sớm
        self.assertEqual(sum(l[1] == 'cat' for l in self.ra), 2)
        self.assertEqual(self.chay, [])

    def test_khong_doc_som_khi_chua_noi_hay_khong_co_bang(self):
        ph, _k = self.phong(self.bang())
        ph.co_remote = lambda: False
        self.kiem_giua_hai_luot(ph, self.luc(10, 0), self.luc(9, 55))
        ph.co_remote, ph.bang_nhan_su = (lambda: True), (lambda: None)
        self.kiem_giua_hai_luot(ph, self.luc(10, 5), self.luc(9, 55))
        self.assertEqual(self.ra, [])
        self.assertEqual(self.chay, [])

    def test_ho_ten_chan_cf_zl_zp(self):
        for c in ('‮', '​', ' ', ' ', '­', '﻿'):
            self.assertIsNone(drive_nhac.ho_ten_hop_le('Võ Ngọc' + c + 'Cường'), repr(c))
        for x in ('Võ Ngọc Cường', 'Phạm Gia Khiêm', "O'Neil Anne-Marie", 'Lê Thị Ánh'):
            self.assertEqual(drive_nhac.ho_ten_hop_le(x), x)


class GmailChuanBanNay(unittest.TestCase):
    """Máy chủ ghi tai_khoan_google vào ban-nay.json của đúng bàn (contracts/may-chu-gmail.md mục 3), /api/state có staff[i].gmail
    (data-model.md mục 6), và họ tên, Gmail không ra chỗ nào khác."""

    def setUp(self):
        self.goc = os.path.join(KHO, 'Luu-tru', '_Drive')
        os.makedirs(self.goc, exist_ok=True)
        self.so_p = os.path.join(self.goc, '_so.json')
        self.addCleanup(tra_tep, self.so_p, doc_byte(self.so_p))
        self.hop = {b: os.path.join(KHO, 'Nhan-vien', b, hop_thu.TEN) for b in ('An', 'Binh')}
        for d in self.hop.values():
            os.makedirs(d, exist_ok=True)
            p = os.path.join(d, 'ban-nay.json')
            self.addCleanup(tra_tep, p, doc_byte(p))
        self.cau_hinh = os.path.join(KHO, '_DAU-NAO', 'cau-hinh.json')
        self.giu = doc_byte(self.cau_hinh)
        self.addCleanup(tra_tep, self.cau_hinh, self.giu)
        cu = srv.TT_FILE
        srv.TT_FILE = os.path.join(tempfile.mkdtemp(dir=TMP), 'trang-thai.json')
        self.addCleanup(dat, 'TT_FILE', cu)
        self.addCleanup(srv.TT_RIENG.clear)
        with open(self.so_p, 'w', encoding='utf-8') as f:
            json.dump({'v': 1, 'ghim': {}, 'nguon': [{'ten': LAM + '/' + b, 'duong': '', 'noi': 'ma', 'dich': LAM, 'con': b, 'folder_id': m}
                                                     for b, m in (('An', MA_AN), ('Binh', MA_BINH))]}, f)
        self.ph = next(x for x in mc.phong.PHONG if getattr(x, 'ma', '') == 'drive')
        cu_ht = getattr(self.ph, '_bang_ho_ten', None)
        self.addCleanup(setattr, self.ph, '_bang_ho_ten', cu_ht)
        self.log = mc.nen.LOG
        self.log_truoc = len(doc_byte(self.log) or b'')

    def cau(self, **doi):
        c = json.loads(self.giu.decode('utf-8-sig')) if self.giu else {}
        for k in ('drive_chi_ban', 'drive_ban'):
            c.pop(k, None)
        c.update(doi)
        with open(self.cau_hinh, 'w', encoding='utf-8') as f:
            json.dump(c, f, ensure_ascii=False)

    def ghi(self, ho_ten):
        self.ph._bang_ho_ten = dict(ho_ten)
        srv.TT.update(khoa='', luc=0)
        srv.TT_RIENG.clear()
        srv.tt_ghi()
        r = {}
        for b, d in self.hop.items():
            with open(os.path.join(d, 'ban-nay.json'), encoding='utf-8') as f:
                r[b] = json.load(f)
        return r

    def test_dung_ban_co_tai_khoan_google(self):
        self.cau(drive_chi_ban=[])
        r = self.ghi({'An': HO_TEN})
        self.assertEqual(r['An']['tai_khoan_google'], {'ho_ten': HO_TEN, 'gmail': GMAIL})
        self.assertEqual(r['An']['thu_muc_drive'], {'ma': MA_AN, 'ten': 'An'})
        self.assertNotIn('tai_khoan_google', r['Binh'])                                    # thiếu họ tên: không có khoá
        ben_kia = json.dumps(r['Binh'], ensure_ascii=False)
        self.assertNotIn(HO_TEN, ben_kia)
        self.assertNotIn('phamgiakhiem', ben_kia)
        r = self.ghi({'An': HO_TEN, 'Binh': 'Ab'})                                          # họ tên không tạo được Gmail chuẩn
        self.assertEqual(r['Binh']['tai_khoan_google'], {'ho_ten': 'Ab', 'gmail': ''})
        self.assertNotIn(HO_TEN, json.dumps(r['Binh'], ensure_ascii=False))

    def test_ngoai_tran_hay_khong_co_thu_muc_thi_khong_co_khoa(self):
        self.cau(drive_chi_ban=['Binh'])
        r = self.ghi({'An': HO_TEN, 'Binh': 'Nguyễn Văn Bình'})
        self.assertNotIn('tai_khoan_google', r['An'])
        self.assertEqual(r['Binh']['tai_khoan_google'], {'ho_ten': 'Nguyễn Văn Bình', 'gmail': 'bls.nguyenvanbinh@gmail.com'})

    def test_khong_ra_trang_thai_chung_so_va_nhat_ky(self):
        self.cau(drive_chi_ban=[])
        self.ghi({'An': HO_TEN, 'Binh': 'Ab'})
        chu = (doc_byte(srv.TT_FILE) or b'').decode('utf-8') + (doc_byte(self.so_p) or b'').decode('utf-8')
        chu += json.dumps(srv.tt_cong_khai(), ensure_ascii=False)
        chu += (doc_byte(self.log) or b'')[self.log_truoc:].decode('utf-8', 'replace')
        self.assertTrue(chu)
        for x in (HO_TEN, 'phamgiakhiem', '@gmail.com'):
            self.assertNotIn(x, chu)

    def test_b55_gmail_ngoai_le_chi_dung_ban(self):
        import lo_drive
        ng = 'sep.rieng@gmail.com'
        self.cau(drive_chi_ban=[], drive_ngoai_le={'Sep.Rieng@Gmail.com': 'an'})
        r = self.ghi({'An': HO_TEN, 'Binh': 'Nguyễn Văn Bình'})
        self.assertEqual(r['An']['tai_khoan_google'], {'ho_ten': HO_TEN, 'gmail': ng})      # thay Gmail chuẩn theo bảng
        self.assertEqual(r['Binh']['tai_khoan_google']['gmail'], 'bls.nguyenvanbinh@gmail.com')
        self.assertNotIn('sep.rieng', json.dumps(r['Binh'], ensure_ascii=False))
        dk = lo_drive.gmail_dang_ky(r['An'])
        self.assertEqual(dk, ng)
        self.assertEqual(lo_drive.doc_tai_khoan_google(r['An']), {'ho_ten': HO_TEN, 'gmail': ng})
        self.assertTrue(lo_drive.khop_bls('Sep.Rieng@gmail.com', dk))           # Bàn Việc nhận Gmail ngoại lệ ở đúng bàn
        self.assertFalse(lo_drive.khop_bls(GMAIL, dk))                          # bàn đã có Gmail ngoại lệ: Gmail bls. khác không vào
        self.assertFalse(lo_drive.khop_bls(ng, lo_drive.gmail_dang_ky(r['Binh'])))   # dùng ở bàn khác: vẫn chặn
        self.assertFalse(lo_drive.khop_bls(ng, ''))                             # bàn chưa đăng ký Gmail: vẫn luật bls.
        self.assertTrue(lo_drive.khop_bls('bls.ai@gmail.com', ''))
        g = {u['name']: u.get('gmail') for u in mc.web.snapshot(0)['staff']}
        self.assertEqual(g['An'], {'tt': 'co', 'ho_ten': HO_TEN, 'gmail': ng})
        r = self.ghi({'Binh': 'Nguyễn Văn Bình'})                               # bảng thiếu họ tên của bàn: vẫn gửi Gmail ngoại lệ
        self.assertEqual(r['An']['tai_khoan_google'], {'ho_ten': '', 'gmail': ng})
        self.assertEqual(lo_drive.doc_tai_khoan_google(r['An']), {'ho_ten': '', 'gmail': ng})
        self.cau(drive_chi_ban=[], drive_ngoai_le={'Sep.Rieng@Gmail.com': ['an', 'Binh']})   # một người hai máy, hai bàn
        r = self.ghi({'An': HO_TEN, 'Binh': 'Nguyễn Văn Bình'})
        for b in ('An', 'Binh'):
            dk = lo_drive.gmail_dang_ky(r[b])
            self.assertEqual(dk, ng)
            self.assertTrue(lo_drive.khop_bls('Sep.Rieng@gmail.com', dk))
        self.cau(drive_chi_ban=[], drive_ngoai_le={'Sep.Rieng@Gmail.com': 'Khac'})
        r = self.ghi({'An': HO_TEN})
        self.assertEqual(r['An']['tai_khoan_google'], {'ho_ten': HO_TEN, 'gmail': GMAIL})   # ngoại lệ của bàn khác: An giữ Gmail chuẩn

    def test_api_state_co_bon_trang_thai(self):
        def gm(ho_ten, **cau):
            self.cau(**cau)
            self.ghi(ho_ten)
            return {u['name']: u.get('gmail') for u in mc.web.snapshot(0)['staff']}
        g = gm({'An': HO_TEN, 'Binh': 'Ab'}, drive_chi_ban=[])
        self.assertEqual(g['An'], {'tt': 'co', 'ho_ten': HO_TEN, 'gmail': GMAIL})
        self.assertEqual(g['Binh'], {'tt': 'khong-chuan', 'ho_ten': 'Ab', 'gmail': ''})
        g = gm({'An': HO_TEN}, drive_chi_ban=[])
        self.assertEqual(g['Binh'], {'tt': 'thieu-ho-ten', 'ho_ten': '', 'gmail': ''})
        g = gm({'An': HO_TEN, 'Binh': 'Ab'}, drive_chi_ban=['An'])
        self.assertEqual(g['Binh'], {'tt': 'chua-co-thu-muc', 'ho_ten': '', 'gmail': ''})
        self.assertEqual(mc.ban.gmail_ban('Khong-co-ban-nay'), {'tt': 'chua-co-thu-muc', 'ho_ten': '', 'gmail': ''})


class GmailChuanTrang(unittest.TestCase):
    """Dòng Gmail của từng bàn trong renderTk (contracts/may-chu-gmail.md mục 5). Đọc mã nguồn trong src, không đọc index.html."""

    def setUp(self):
        with open(os.path.join(HERE, 'src', 'js', 'ke-hoach.js'), encoding='utf-8') as f:
            js = f.read()
        i = js.index('function renderTk(')
        self.tk = js[i:js.index('\nfunction ', i + 1)]

    def test_bon_cau_nguyen_van(self):
        for c in ('Họ và tên trên bảng: ', ' · Gmail chuẩn: ', 'Họ và tên trên bảng không tạo được Gmail chuẩn.',
                  'Bảng nhân sự chưa có họ và tên cho bàn này.', 'Máy chủ chưa đọc thư mục Drive của bàn này nên chưa tính được Gmail chuẩn.'):
            self.assertIn(c, self.tk)
        for tt in ("'co'", "'khong-chuan'", "'thieu-ho-ten'"):
            self.assertIn(tt, self.tk)

    def test_chu_qua_esc_va_gmail_trong_khoa(self):
        self.assertRegex(self.tk, r'esc\([^()]*\.ho_ten\)')
        self.assertRegex(self.tk, r'esc\([^()]*\.gmail\)')
        k = re.search(r'k=JSON\.stringify\((.*?)\);el\.hidden', self.tk)
        self.assertTrue(k)
        self.assertIn('u.gmail', k.group(1))


import unittest.mock  # noqa: E402  (giả drive_nhac.ban_trung_gmail ném lỗi)

_CHUA_CO = object()


def _hong(*_a, **_k):
    raise RuntimeError()                        # lỗi không mang dữ liệu bảng; ném từ tệp này để khoá bỏ lỗi lặp của vong.ghi_loi là riêng


class GmailTrung(unittest.TestCase):
    """Spec 019 M1: hai bàn có họ tên ra cùng một Gmail chuẩn thì không bàn nào nhận Gmail đó (contracts C1-C3b, plan.md nhóm A, S1-S9).
    Bảng giả đọc qua phòng Drive dùng chung của máy chủ tạm (_dong_bo_bang), rồi tt_ghi ghi ban-nay.json như máy chủ thật."""
    G = GmailChuanMayChu
    MA_CHI = '1ChiChiChiChiChiChi'
    CF = {'bang': G.MA_BANG, 'ten': G.TEN, 'thu_muc': G.MA01}
    KHOA = 'Trần Minh Khoa'                     # họ tên mẫu, không phải người thật
    GM_KHOA = 'bls.tranminhkhoa@gmail.com'
    GIU = ('_bang_ho_ten', '_bang_trung', '_doc_ho_ten', '_doc_trung', '_bang_ds', '_bang_tt', '_bang_thu', '_dem', 'chay_ra', 'rclone', 'co_remote', '_da_noi', '_ngay', '_so')

    def setUp(self):
        GmailChuanBanNay.setUp(self)            # kho tạm của hai bàn An, Binh, sổ phòng Drive có hai nguồn theo mã, TT_FILE riêng
        for k in self.GIU:
            self.addCleanup(self._tra, k, self.ph.__dict__.get(k, _CHUA_CO))
        self.thu = {'An': MA_AN, 'Binh': MA_BINH, 'Chi': self.MA_CHI}
        self.bang = [None]
        self.ph.chay_ra = self.ra
        self.log = getattr(mc.nen, 'LOG', os.path.join(HERE, 'server.log'))     # sau bước gộp: nhật ký thử của khung (nhóm C)
        self.log_truoc = len(doc_byte(self.log) or b'')
        GmailChuanBanNay.cau(self, drive_chi_ban=[])

    def _tra(self, k, cu):
        if cu is _CHUA_CO:
            self.ph.__dict__.pop(k, None)
        else:
            setattr(self.ph, k, cu)

    def ra(self, lenh, het_gio):
        if lenh[1] == 'cat':
            if self.bang[0] is None:
                return 3, b''
            s = io.StringIO()
            csv.writer(s).writerows(self.bang[0])
            return 0, s.getvalue().encode('utf-8')
        if lenh[1] == 'lsjson' and '--files-only' in lenh:
            return 0, json.dumps([{'Name': self.G.TEN + '.csv', 'IsDir': False, 'ID': self.G.MA_BANG}], ensure_ascii=False).encode('utf-8')
        if lenh[1] == 'lsjson' and '--dirs-only' in lenh:
            return 0, json.dumps([{'Name': b, 'IsDir': True, 'ID': m} for b, m in self.thu.items()]).encode('utf-8')
        return 3, b''

    def dong(self, ban, ho_ten, tt='ĐỦ: xong.'):
        return [ban, '', self.thu.get(ban, ''), tt, '22/11/2026 18:00', '', ho_ten]

    def doc(self, *dong, now=1000):
        """Một lần đọc bảng (dòng 2 trở đi là dong; doc(None) là bảng đọc hỏng) của phòng Drive dùng chung."""
        self.bang[0] = None if dong == (None,) else [list(self.G.COT) + ['Họ và tên']] + [list(d) for d in dong]
        self.ph._dong_bo_bang('rclone', self.CF, now)

    def ban_nay(self):
        srv.TT.update(khoa='', luc=0)
        srv.TT_RIENG.clear()
        srv.tt_ghi()
        r = {}
        for b, d in self.hop.items():
            with open(os.path.join(d, 'ban-nay.json'), encoding='utf-8') as f:
                r[b] = json.load(f)
        return r

    def gmail(self):
        self.ban_nay()
        return {b: mc.ban.gmail_ban(b) for b in ('An', 'Binh')}

    def dieu(self, ma='drive-gmail-trung'):
        ds = [w for w in phong.dieu_can_de_y(self.ph, {}, 1000) if w['ma'] == ma]
        return ds[0] if ds else None

    def trung(self, g, b, ho_ten):
        self.assertEqual(g[b], {'tt': 'khong-chuan', 'ho_ten': ho_ten, 'gmail': ''}, b)

    # ---------- tập trùng ----------
    def test_hai_ban_trung(self):
        self.doc(self.dong('An', self.KHOA), self.dong('Binh', self.KHOA))
        g = self.gmail()
        self.trung(g, 'An', self.KHOA)
        self.trung(g, 'Binh', self.KHOA)
        w = self.dieu()
        self.assertIsNotNone(w)
        self.assertEqual(w['muc'], phong.VUA)
        self.assertIn('“An”, “Binh”', w['text'])

    def test_ba_ban_trung(self):
        self.doc(self.dong('An', self.KHOA), self.dong('Binh', self.KHOA), self.dong('Chi', self.KHOA))
        g = self.gmail()
        self.trung(g, 'An', self.KHOA)
        self.trung(g, 'Binh', self.KHOA)
        w = self.dieu()
        self.assertIsNotNone(w)
        self.assertIn('“An”, “Binh”, “Chi”', w['text'])

    def test_khac_dau_hoa_thuong(self):
        for kia in ('TRAN MINH KHOA', 'tran  minh khoa', unicodedata.normalize('NFD', 'Trần Minh Khóa'), 'Trần.Minh.Khoa'):
            self.doc(self.dong('An', self.KHOA), self.dong('Binh', kia))
            g = self.gmail()
            self.trung(g, 'An', self.KHOA)
            self.assertEqual(g['Binh']['gmail'], '', repr(kia))
            self.assertIsNotNone(self.dieu(), repr(kia))

    def test_dong_chua_nhan_van_tinh(self):
        for tt in ('ĐÃ NHẬN.', 'CHỜ (tự động đang tắt).', 'LỖI: không tạo được thư mục.'):
            self.doc(self.dong('An', self.KHOA), self.dong('Dung', self.KHOA, tt))
            g = self.gmail()
            self.trung(g, 'An', self.KHOA)
            w = self.dieu()
            self.assertIsNotNone(w, tt)
            self.assertIn('“An”, “Dung”', w['text'], tt)

    def test_ho_ten_ky_tu_an_hay_xuong_dong(self):
        for kia in ('Trần Minh​Khoa', 'Trần Minh\nKhoa', '‮Trần Minh Khoa'):
            self.doc(self.dong('An', self.KHOA), self.dong('Binh', kia))
            g = self.gmail()
            self.trung(g, 'An', self.KHOA)
            self.assertEqual(g['Binh'], {'tt': 'thieu-ho-ten', 'ho_ten': '', 'gmail': ''}, repr(kia))     # họ tên gửi bàn vẫn qua ho_ten_hop_le
            w = self.dieu()
            self.assertIsNotNone(w, repr(kia))
            self.assertIn('“An”, “Binh”', w['text'])

    def test_o_ban_trong_hay_sai_luat_la_dong_n(self):
        for o in ('', '_x', '.an', 'a/b'):
            self.doc(self.dong('An', self.KHOA), [o, '', '', 'CHỜ.', '', '', self.KHOA])
            g = self.gmail()
            self.trung(g, 'An', self.KHOA)
            w = self.dieu()
            self.assertIsNotNone(w, repr(o))
            self.assertIn('“An”, “dòng 3”', w['text'], repr(o))
            if o:
                self.assertNotIn('“' + o, w['text'])

    def test_ban_ten_dong_3_va_dong_3_sai_luat(self):
        self.doc(self.dong('dòng 3', self.KHOA, 'CHỜ.'), ['_y', '', '', 'CHỜ.', '', '', self.KHOA])
        w = self.dieu()
        self.assertIsNotNone(w)
        self.assertEqual(w['text'].count('“dòng 3”'), 2)                   # hai nhãn khác nhau: bàn tên "dòng 3" và dòng 3 của trang tính

    def test_qua_muoi_ban_trung(self):
        self.doc(*[self.dong('B%02d' % i, self.KHOA, 'CHỜ.') for i in range(1, 13)])
        w = self.dieu()
        self.assertIsNotNone(w)
        for i in range(1, 11):
            self.assertIn('“B%02d”' % i, w['text'])
        self.assertNotIn('“B11”', w['text'])
        self.assertIn('và 2 bàn khác', w['text'])
        self.assertLessEqual(len(w['text']), 400)
        self.assertTrue(w['text'].endswith('cho các bàn này.'))
        self.doc(*[self.dong(('Ban%02d-' % i) + 'x' * 70, self.KHOA, 'CHỜ.') for i in range(1, 13)])     # tên bàn dài: chữ vẫn không bị cắt
        w = [x for x in self.ph.can_de_y({}, 1000) if x['ma'] == 'drive-gmail-trung'][0]
        self.assertLessEqual(len(w['text']), 400)
        self.assertTrue(w['text'].endswith('cho các bàn này.'))

    def test_mot_ban_hai_dong_khong_tu_trung_va_ban_khong_trung_giu_nguyen(self):
        """Giữ hành vi cũ (kb 4): bàn không trùng vẫn nhận Gmail chuẩn như f1cf692."""
        self.doc(self.dong('An', self.KHOA), self.dong('An', self.KHOA), self.dong('Binh', 'Lê Thu Hà'),
                 self.dong('Dung', 'Phan Văn Tú', 'CHỜ.'), self.dong('Em', 'Phan Van Tu', 'CHỜ.'))
        g = self.gmail()
        self.assertEqual(g['An'], {'tt': 'co', 'ho_ten': self.KHOA, 'gmail': self.GM_KHOA})
        self.assertEqual(g['Binh'], {'tt': 'co', 'ho_ten': 'Lê Thu Hà', 'gmail': 'bls.lethuha@gmail.com'})

    def test_ho_ten_121_ky_tu_khong_hong_dong_khac(self):
        """Giữ hành vi cũ: một dòng họ tên quá dài không làm hỏng dòng khác."""
        self.doc(self.dong('An', self.KHOA), self.dong('Binh', 'x' * 121), self.dong('Chi', 'y' * 121))
        g = self.gmail()
        self.assertEqual(g['An'], {'tt': 'co', 'ho_ten': self.KHOA, 'gmail': self.GM_KHOA})
        self.assertEqual(g['Binh'], {'tt': 'thieu-ho-ten', 'ho_ten': '', 'gmail': ''})

    # ---------- chiều đóng ----------
    def test_bang_hong_giu_tap_cu_het_trung_thi_tro_lai(self):
        self.doc(self.dong('An', self.KHOA), self.dong('Binh', self.KHOA))
        self.doc(None, now=2000)                                             # bảng đọc hỏng: giữ tập cũ
        g = self.gmail()
        self.trung(g, 'An', self.KHOA)
        self.assertIsNotNone(self.dieu())
        self.doc(self.dong('An', self.KHOA), self.dong('Binh', 'Lê Thu Hà'), now=3000)     # hết trùng (kb 6)
        g = self.gmail()
        self.assertEqual(g['An'], {'tt': 'co', 'ho_ten': self.KHOA, 'gmail': self.GM_KHOA})
        self.assertIsNone(self.dieu())

    def test_loi_tinh_nhom_thi_chan_het_van_keo(self):
        """Bản 3, I1: quy tắc tính nhóm ném lỗi thì không bàn nào có Gmail chuẩn, Drive vẫn cập nhật, có điều C3b, lỗi vào nhật ký lỗi.
        Bài duy nhất gây lỗi này (vong.ghi_loi bỏ lỗi lặp cùng chỗ trong một giờ)."""
        self.ph._bang_ds = None
        with unittest.mock.patch.object(drive_nhac, 'ban_trung_gmail', _hong, create=True):
            self.doc(self.dong('An', self.KHOA), self.dong('Binh', 'Lê Thu Hà'), self.dong('Chi', 'Phan Văn Tú'))
        g = self.gmail()
        self.assertEqual(g['An'], {'tt': 'khong-chuan', 'ho_ten': self.KHOA, 'gmail': ''})
        self.assertEqual(g['Binh'], {'tt': 'khong-chuan', 'ho_ten': 'Lê Thu Hà', 'gmail': ''})
        self.assertEqual(self.ph._bang_ds, ['An', 'Binh', 'Chi'])
        with open(self.so_p, encoding='utf-8') as f:
            self.assertIn(self.MA_CHI, [ng.get('folder_id') for ng in json.load(f)['nguon']])          # nguồn kéo vẫn cập nhật
        w = self.dieu('drive-gmail-trung-loi')
        self.assertIsNotNone(w)
        self.assertEqual(w['muc'], phong.VUA)
        self.assertEqual(w['text'], 'Máy chủ chưa so được Gmail chuẩn trùng ở lần đọc bảng nhân sự gần nhất (lỗi, xem server.log). '
                                    'Tạm thời máy chủ không gửi Gmail chuẩn cho bàn nào.')
        self.assertEqual(w['goi_y'], 'Lần đọc bảng sau tính được thì tự hết. Còn mãi thì báo người phụ trách kỹ thuật.')
        self.assertIsNone(self.dieu())
        moi = (doc_byte(self.log) or b'')[self.log_truoc:].decode('utf-8', 'replace')
        self.assertIn('RuntimeError', moi)
        for x in (self.KHOA, 'Lê Thu Hà', 'Phan Văn Tú', 'tranminhkhoa', '@gmail.com'):
            self.assertNotIn(x, moi)
        self.doc(self.dong('An', self.KHOA), self.dong('Binh', 'Lê Thu Hà'), now=2000)       # lần đọc sau tính được: tự hết
        self.assertEqual(self.gmail()['An']['gmail'], self.GM_KHOA)
        self.assertIsNone(self.dieu('drive-gmail-trung-loi'))

    # ---------- những gì người khác thấy ----------
    def test_api_state_staff_gmail(self):
        self.doc(self.dong('An', self.KHOA), self.dong('Binh', 'TRAN MINH KHOA'))
        self.ban_nay()
        g = {u['name']: u.get('gmail') for u in mc.web.snapshot(0)['staff']}
        self.assertEqual(g['An'], {'tt': 'khong-chuan', 'ho_ten': self.KHOA, 'gmail': ''})
        self.assertEqual(g['Binh'], {'tt': 'khong-chuan', 'ho_ten': 'TRAN MINH KHOA', 'gmail': ''})

    def test_can_de_y_dung_c3_va_khong_lo(self):
        self.doc(self.dong('An', self.KHOA), self.dong('Binh', 'TRAN MINH KHOA'), ['_bi-mat', '', '', 'CHỜ.', '', '', 'Trần minh khoa'])
        w = self.dieu()
        self.assertIsNotNone(w)
        self.assertEqual(w['text'], 'Trên bảng nhân sự, các bàn “An”, “Binh”, “dòng 4” có họ và tên ra cùng một Gmail chuẩn. '
                                    'Máy chủ không gửi Gmail chuẩn cho các bàn này.')
        self.assertTrue(w['goi_y'].startswith('Gõ tay vào cột B (Gmail nhân sự) một Gmail riêng cho từng dòng trùng'))
        self.assertTrue(w['goi_y'].endswith('còn hiện tới khi họ và tên trên bảng hết trùng.'))
        r = self.ban_nay()
        chu = json.dumps([w, srv.tt_cong_khai()], ensure_ascii=False) + (doc_byte(srv.TT_FILE) or b'').decode('utf-8')
        chu += (doc_byte(self.so_p) or b'').decode('utf-8') + (doc_byte(self.log) or b'')[self.log_truoc:].decode('utf-8', 'replace')
        for x in (self.KHOA, 'TRAN MINH KHOA', 'Trần minh khoa', 'tranminhkhoa', '@gmail.com', 'bi-mat'):
            self.assertNotIn(x, chu)
        self.assertNotIn(self.KHOA, json.dumps(r['Binh'], ensure_ascii=False))          # S4: bàn B không thấy họ tên của bàn A

    def test_ban_viec_66_thay_gmail_loi(self):
        import lo_drive
        self.doc(self.dong('An', self.KHOA), self.dong('Binh', self.KHOA))
        r = self.ban_nay()
        tg = lo_drive.doc_tai_khoan_google(r['An'])
        self.assertIsNotNone(tg)
        self.assertEqual(tg['gmail'], '')                                     # đúng điều kiện gmail_loi (tram/lo_drive.py:1107)
        self.assertEqual(r['An']['tai_khoan_google'], {'ho_ten': self.KHOA, 'gmail': ''})

    def test_ban_dang_dung_gmail_roi_moi_trung(self):
        self.doc(self.dong('An', self.KHOA))
        self.assertEqual(self.ban_nay()['An']['tai_khoan_google'], {'ho_ten': self.KHOA, 'gmail': self.GM_KHOA})
        self.doc(self.dong('An', self.KHOA), self.dong('Binh', 'TRAN MINH KHOA'), now=2000)    # kb 11: dòng trùng xuất hiện sau
        r = self.ban_nay()
        self.assertEqual(r['An']['tai_khoan_google'], {'ho_ten': self.KHOA, 'gmail': ''})
        self.assertEqual(r['Binh']['tai_khoan_google'], {'ho_ten': 'TRAN MINH KHOA', 'gmail': ''})

    # ---------- review vòng 1 ----------
    def test_doc_chen_giua_luot_ghi_thay_cap_nhat_quan(self):
        """Review vòng 1, N1: tt_ghi hay trang đọc (họ tên, tập trùng) đúng lúc _dong_bo_bang thay cặp đó thì phải thấy trọn một lần đọc bảng,
        không lẫn họ tên của lần v với tập trùng của lần v+1. Lượt ghi chạy thật ở luồng khác, chen vào ngay lúc lượt đọc đang chép họ tên."""
        self.doc(self.dong('An', self.KHOA), self.dong('Binh', self.KHOA))          # lần v: An, Binh trùng, cả hai bị chặn
        self.ban_nay()                                                               # thư mục của An, Binh đã có (TMD)
        self.bang[0] = [list(self.G.COT) + ['Họ và tên'], self.dong('An', 'Lê Thu Hà'), self.dong('Binh', self.KHOA)]   # v+1: An đổi họ tên
        ph, luong = self.ph, []

        def chen():
            if not luong:
                t = threading.Thread(target=ph._dong_bo_bang, args=('rclone', self.CF, 2000), daemon=True)
                luong.append(t)
                t.start()
                t.join(0.5)                     # cặp được giữ nhất quán thì lượt ghi phải chờ lượt đọc này xong: hết 0.5 giây vẫn chưa xong

        class Chen(dict):
            def __iter__(s):
                return super().__iter__()

            def keys(s):                        # dict(...) của lượt đọc gọi keys(): lượt ghi chen vào đúng chỗ này
                chen()
                return super().keys()
        ph._bang_ho_ten = Chen(ph._bang_ho_ten)
        g_an = mc.ban.gmail_ban('An')
        self.assertTrue(luong)
        luong[0].join(5)
        self.assertFalse(luong[0].is_alive())
        g_binh = mc.ban.gmail_ban('Binh')
        self.assertFalse(g_an['gmail'] and g_an['gmail'] == g_binh['gmail'], (g_an, g_binh))   # không bao giờ hai bàn cùng một Gmail
        self.assertEqual(g_an, {'tt': 'khong-chuan', 'ho_ten': self.KHOA, 'gmail': ''})          # trọn lần v
        self.assertEqual(g_binh, {'tt': 'co', 'ho_ten': self.KHOA, 'gmail': self.GM_KHOA})       # lần v+1 đã vào sau đó
        self.assertEqual(mc.ban.gmail_ban('An'), {'tt': 'co', 'ho_ten': 'Lê Thu Hà', 'gmail': 'bls.lethuha@gmail.com'})

    def test_kiem_va_api_state_khong_lo(self):
        """Review vòng 1, N2 (S2): kiem() của phòng Drive và /api/state (ngoài staff[].gmail và watch) không có họ tên, Gmail, tên rút gọn,
        nhãn bàn trùng hay chữ ô Bàn sai luật."""
        self.ph.rclone, self.ph.co_remote = (lambda: None), (lambda: False)      # kiem không chạy rclone, không mở luồng kéo
        self.doc(self.dong('An', self.KHOA), self.dong('Binh', 'TRAN MINH KHOA'), self.dong('Qx7Ban', 'Trần minh khoa', 'CHỜ.'),
                 ['_bimat9q', '', '', 'LỖI.', '', '', 'Tran Minh Khoa'])
        self.assertIsNotNone(self.dieu())
        cam = (self.KHOA, 'TRAN MINH KHOA', 'Trần minh khoa', 'Tran Minh Khoa', 'tranminhkhoa', 'bls.', '@gmail.com', 'Qx7Ban', 'bimat9q', 'dòng 5')

        def quet(chu):
            self.assertTrue(chu)
            for x in cam:
                self.assertNotIn(x, chu, x)
        quet(json.dumps(self.ph.kiem({}, 1000), ensure_ascii=False, default=str))
        quet(json.dumps(srv.tt_cong_khai(), ensure_ascii=False, default=str))
        self.ban_nay()
        s = mc.web.snapshot(0)
        w = json.dumps(s.pop('watch', []), ensure_ascii=False)
        for u in s.get('staff') or []:
            self.assertEqual((u.get('gmail') or {}).get('gmail', ''), '', u.get('name'))     # bàn trùng: không Gmail chuẩn nào lên trang
            u.pop('gmail', None)                                                           # ngoại lệ có chủ ý: staff[].gmail.ho_ten của chính bàn
        quet(json.dumps(s, ensure_ascii=False, default=str))
        self.assertIn('“Qx7Ban”', w)                                                       # nhãn chỉ ở mục Cần để ý (C3)
        self.assertIn('“dòng 5”', w)
        self.assertNotIn('bimat9q', w)
