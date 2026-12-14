# -*- coding: utf-8 -*-
"""B72: tìm tài liệu tự học từ cách dùng (thienkhu/hoc_tim.py): nhật ký tìm, từ cùng nghĩa học được, xếp hạng theo mức dùng, báo cáo tìm không ra,
và luật quyền: phần học không bao giờ đưa tên hay sự tồn tại của tài liệu bàn khác ra ngoài.

Chạy riêng: python van-phong/test_server.py test_b72_hoc_tim"""
from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu import hoc_tim, tai_lieu

NGAY = 86400


def keo(kho, *phan):
    viet(os.path.join(kho, tai_lieu.LUU_TRU, tai_lieu.DRIVE_GOC, tai_lieu.DRIVE_SO), json.dumps({'v': 1, 'ghim': {}, 'nguon': [{'dich': 'Cong-ty'}]}))
    os.makedirs(os.path.join(kho, 'Nhan-vien', phan[0]), exist_ok=True)
    return os.path.join(kho, tai_lieu.LUU_TRU, tai_lieu.DRIVE_GOC, 'Cong-ty', *phan)


class KhungHoc(unittest.TestCase):
    """Một kho nhỏ, sổ mục lục và sổ học riêng; tai_lieu.HOC trỏ vào sổ học trong lúc bài chạy."""
    PQ = {'NhanvienD': ['Hợp đồng', 'Báo giá'], 'Phúc': ['Báo giá'], 'Admin': '*'}
    TEP = (('NhanvienD', 'Hop dong mua ban Tuan Phat.txt', 'hợp đồng mua bán phế liệu với công ty thép tuấn phát ' * 6),
           ('NhanvienD', 'Bao gia Hoa Phu dot 1.txt', 'báo giá thu mua nhôm cơ khí hoà phú đợt một ' * 6),
           ('NhanvienD', 'Bao gia Hoa Phu dot 2.txt', 'báo giá thu mua nhôm cơ khí hoà phú đợt hai ' * 6),
           ('NhanvienE', 'Hop dong mua ban Mien Nam.txt', 'hợp đồng mua bán với thép miền nam ' * 6))

    def setUp(self):
        self.kho = tempfile.mkdtemp(prefix='b72-', dir=TMP)
        self.db = os.path.join(self.kho, 'muc-luc.db')
        for ban, ten, chu in self.TEP:
            viet(keo(self.kho, ban, ten), chu)
        for k, v in (('PHAN_QUYEN', lambda: self.PQ), ('HOC', None)):
            self.addCleanup(setattr, tai_lieu, k, getattr(tai_lieu, k))
            setattr(tai_lieu, k, v)
        tai_lieu.quet(self.kho, self.db)
        self.luc = [1_800_000_000.0]
        self.so = hoc_tim.So(self.db + '-hoc', dong_ho=lambda: self.luc[0])
        tai_lieu.HOC = self.so

    def id(self, ten):
        return tai_lieu.lay_duong(self.db, os.path.relpath(keo(self.kho, next(b for b, t, _c in self.TEP if t == ten), ten), self.kho))['id']

    def dong(self, sql='SELECT ban, kenh, cau, so, bac, ids, lay FROM nk ORDER BY id'):
        c = hoc_tim.mo(self.so.db)
        try:
            return c.execute(sql).fetchall()
        finally:
            c.close()

    def xin(self, ban, hoi=None, chon=None):
        return tai_lieu.xu_ly(self.kho, self.db, ban, {'chon': chon} if chon else {'hoi': hoi})[0]

    def hong_roi_lay(self, ban, a, b, ten):
        """Bàn gõ câu a mà không lấy gì (không ra, hay ra danh sách không có thứ cần), một phút sau gõ câu b rồi lấy tài liệu `ten`."""
        self.assertIn(self.xin(ban, a)['tt'], ('khong-thay', 'chon'))
        self.luc[0] += 60
        tra = self.xin(ban, b)
        self.assertIn(tra['tt'], ('chon', 'da-giao'), tra)
        if tra['tt'] == 'chon':
            self.assertEqual(self.xin(ban, chon=self.id(ten))['tt'], 'da-giao')
        self.luc[0] += 60


class HocNhatKy(KhungHoc):
    def test_moi_lan_tim_ghi_mot_dong(self):
        self.xin('NhanvienD', 'Báo giá Hoà Phú')
        (ban, kenh, cau, so, bac, ids, lay), = self.dong()
        self.assertEqual((ban, kenh, cau, so, bac, lay), ('NhanvienD', 'ban', 'bao gia hoa phu', 2, 'du-tu', None))
        self.assertEqual(sorted(json.loads(ids)), sorted([self.id('Bao gia Hoa Phu dot 1.txt'), self.id('Bao gia Hoa Phu dot 2.txt')]))

    def test_tim_khong_ra_ghi_bac_khong_ra(self):
        self.xin('NhanvienD', 'giấy phép xây dựng')
        self.assertEqual([(r[3], r[4]) for r in self.dong()], [(0, 'khong-ra')])

    def test_lay_tai_lieu_ghi_vao_lan_tim_vua_roi(self):
        self.xin('NhanvienD', 'báo giá hoà phú')
        x = self.id('Bao gia Hoa Phu dot 2.txt')
        self.assertEqual(self.xin('NhanvienD', chon=x)['tt'], 'da-giao')
        self.assertEqual([r[6] for r in self.dong()], [x])

    def test_lay_cua_ban_khac_khong_gan_vao_lan_tim_cua_minh(self):
        self.xin('NhanvienD', 'báo giá hoà phú')
        self.so.lay('Phúc', self.id('Bao gia Hoa Phu dot 2.txt'))
        self.assertEqual([r[6] for r in self.dong()], [None])

    def test_day_thi_bo_dong_cu_nhat(self):
        so = hoc_tim.So(self.so.db, dong_ho=lambda: self.luc[0], giu=5)
        for i in range(9):
            self.luc[0] += 20
            so.ghi('NhanvienD', 'ban', 'cau so %d' % i, 'khong-ra', [])
        self.assertEqual([r[2] for r in self.dong()], ['cau so %d' % i for i in range(4, 9)])

    def test_bam_hai_lan_lien_chi_ghi_mot_dong(self):
        self.xin('NhanvienD', 'báo giá hoà phú')
        self.luc[0] += 3
        self.xin('NhanvienD', 'báo giá hoà phú')
        self.assertEqual(len(self.dong()), 1)

    def test_tat_thi_khong_ghi_gi(self):
        tai_lieu.HOC = None
        self.assertEqual(self.xin('NhanvienD', 'báo giá hoà phú')['tt'], 'chon')
        self.assertFalse(os.path.exists(self.so.db))

    def test_so_hoc_hong_khong_lam_hong_viec_tim(self):
        viet(self.so.db, 'đây không phải SQLite ' * 50)
        loi = []
        tai_lieu.HOC = hoc_tim.So(self.so.db, bao=lambda: loi.append(1))
        self.assertEqual(self.xin('NhanvienD', 'báo giá hoà phú')['tt'], 'chon')
        self.assertTrue(loi)

    def test_so_hoc_nam_trong_luat_loai_cua_sao_luu(self):
        """Câu tìm là dữ liệu nội bộ: sổ học mang tên muc-luc.db-hoc để luật sao lưu đang có (/_DAU-NAO/Nhat-ky/muc-luc.db*) loại nó, cả tệp -wal, -shm."""
        ten = os.path.basename(mc.tai_lieu.TL_HOC)
        self.assertTrue(ten.startswith('muc-luc.db'), ten)
        self.assertEqual(os.path.dirname(mc.tai_lieu.TL_HOC), os.path.dirname(mc.tai_lieu.TL_DB))
        self.assertIn('/_DAU-NAO/Nhat-ky/muc-luc.db*', mc.nen.BK_LOC)


class HocDongNghia(KhungHoc):
    def cap(self):
        return {(x['a'], x['b']): (x['tt'], x['lan']) for x in self.so.cap()}

    def test_cau_hong_roi_cau_ra_thanh_ung_vien(self):
        self.hong_roi_lay('NhanvienD', 'hdmb tuấn phát', 'hợp đồng mua bán tuấn phát', 'Hop dong mua ban Tuan Phat.txt')
        self.assertEqual(self.cap(), {('hdmb', 'hop dong mua ban'): ('cho', 1)})
        self.assertEqual(self.so.dong_nghia(), {})                     # ứng viên chưa dùng khi tìm

    def test_ba_lan_tu_hai_ban_thanh_tu_dung(self):
        for ban in ('NhanvienD', 'NhanvienD', 'Admin'):
            self.hong_roi_lay(ban, 'hdmb tuấn phát', 'hợp đồng mua bán tuấn phát', 'Hop dong mua ban Tuan Phat.txt')
        self.assertEqual(self.cap(), {('hdmb', 'hop dong mua ban'): ('dung', 3)})
        self.assertEqual(self.so.dong_nghia(), {'hdmb': ['hop dong mua ban'], 'hop dong mua ban': ['hdmb']})

    def test_ba_lan_mot_ban_trong_mot_ngay_chua_du(self):
        for _ in range(3):
            self.hong_roi_lay('NhanvienD', 'hdmb tuấn phát', 'hợp đồng mua bán tuấn phát', 'Hop dong mua ban Tuan Phat.txt')
        self.assertEqual(self.cap(), {('hdmb', 'hop dong mua ban'): ('cho', 3)})

    def test_ba_lan_mot_ban_hai_ngay_thanh_tu_dung(self):
        for i in range(3):
            self.luc[0] += NGAY * (i == 2)
            self.hong_roi_lay('NhanvienD', 'hdmb tuấn phát', 'hợp đồng mua bán tuấn phát', 'Hop dong mua ban Tuan Phat.txt')
        self.assertEqual(self.cap()[('hdmb', 'hop dong mua ban')][0], 'dung')

    def test_nguong_dat_duoc(self):
        tai_lieu.HOC = self.so = hoc_tim.So(self.so.db, dong_ho=lambda: self.luc[0], lan=lambda: 2)
        for ban in ('NhanvienD', 'Admin'):
            self.hong_roi_lay(ban, 'hdmb tuấn phát', 'hợp đồng mua bán tuấn phát', 'Hop dong mua ban Tuan Phat.txt')
        self.assertEqual(self.cap()[('hdmb', 'hop dong mua ban')], ('dung', 2))

    def test_cau_hong_qua_lau_khong_tinh(self):
        self.xin('NhanvienD', 'hdmb tuấn phát')
        self.luc[0] += hoc_tim.CUA_SO + 60
        self.xin('NhanvienD', 'hợp đồng mua bán tuấn phát')
        self.xin('NhanvienD', chon=self.id('Hop dong mua ban Tuan Phat.txt'))
        self.assertEqual(self.cap(), {})

    def test_hai_cau_khac_han_nhau_khong_thanh_cap(self):
        """Đổi quá bốn từ thì không biết từ nào ứng với từ nào: không đoán."""
        self.hong_roi_lay('NhanvienD', 'giấy phép xây dựng nhà xưởng mới', 'hợp đồng mua bán tuấn phát', 'Hop dong mua ban Tuan Phat.txt')
        self.assertEqual(self.cap(), {})

    def test_xoa_roi_khong_tu_hoc_lai(self):
        self.so.them('hdmb', 'hợp đồng mua bán')
        self.assertTrue(self.so.xoa('hdmb', 'hop dong mua ban'))
        for ban in ('NhanvienD', 'NhanvienD', 'Admin'):
            self.hong_roi_lay(ban, 'hdmb tuấn phát', 'hợp đồng mua bán tuấn phát', 'Hop dong mua ban Tuan Phat.txt')
        self.assertEqual(self.so.dong_nghia(), {})
        self.assertEqual(self.so.cap(), [])                             # cặp đã xoá không hiện lại trong bảng

    def test_them_tay_dung_ngay_va_duyet_ung_vien(self):
        self.so.them('BG', 'báo giá')
        self.assertEqual(self.cap(), {('bg', 'bao gia'): ('dung', 0)})
        self.hong_roi_lay('NhanvienD', 'hdmb tuấn phát', 'hợp đồng mua bán tuấn phát', 'Hop dong mua ban Tuan Phat.txt')
        self.assertTrue(self.so.duyet('hdmb', 'hop dong mua ban'))
        self.assertFalse(self.so.duyet('khong', 'co cap nay'))
        self.assertEqual(self.so.dong_nghia()['hdmb'], ['hop dong mua ban'])

    def test_them_tay_tu_choi_cap_vo_nghia(self):
        for a, b in (('', 'báo giá'), ('báo giá', 'bao gia'), ('a', 'b'), ('x' * 80, 'yy')):
            with self.assertRaises(ValueError, msg=(a, b)):
                self.so.them(a, b)

    def test_tim_mo_rong_bang_tu_cung_nghia(self):
        ket = {}
        self.assertEqual(tai_lieu.tim(self.db, 'hdmb', ket=ket), ([], False))
        self.assertEqual(ket['bac'], 'khong-ra')
        self.assertEqual(len(tai_lieu.tim(self.db, 'hdmb tuấn phát', ket=ket)[0]), 1)           # chưa dạy: máy bỏ chữ lạ "hdmb", tìm theo "tuấn phát"
        self.assertEqual(ket['bac'], 'noi')
        self.so.them('hdmb', 'hợp đồng mua bán')
        ds, chac = tai_lieu.tim(self.db, 'hdmb', ket=ket)
        self.assertEqual(sorted(d['ten'] for d in ds), ['Hop dong mua ban Mien Nam.txt', 'Hop dong mua ban Tuan Phat.txt'])
        self.assertFalse(chac)                                         # tìm ra nhờ từ cùng nghĩa: để người tìm chọn, không tự giao
        self.assertEqual(ket['bac'], 'dong-nghia')
        ds, chac = tai_lieu.tim(self.db, 'hdmb tuấn phát', ket=ket)   # đủ từ (tính cả từ cùng nghĩa) đi trước việc bỏ chữ lạ
        self.assertEqual(([d['ten'] for d in ds], chac, ket['bac']), (['Hop dong mua ban Tuan Phat.txt'], False, 'dong-nghia'))

    def test_bac_du_tu_khong_doi_khi_co_tu_cung_nghia(self):
        truoc = tai_lieu.tim(self.db, 'hợp đồng mua bán')
        self.assertEqual(len(truoc[0]), 2)
        self.so.them('hợp đồng mua bán', 'báo giá')
        ket = {}
        self.assertEqual(tai_lieu.tim(self.db, 'hợp đồng mua bán', ket=ket), truoc)
        self.assertEqual(ket['bac'], 'du-tu')

    def test_ten_file_nguyen_van_van_giao_ngay(self):
        self.so.them('hdmb', 'hợp đồng mua bán')
        self.assertEqual(self.xin('NhanvienD', 'Hop dong mua ban Tuan Phat')['tt'], 'da-giao')


class HocXepHang(KhungHoc):
    def ten(self, tra):
        return [x['goc'] for x in tra['ds']]

    def test_tai_lieu_hay_duoc_lay_len_dau(self):
        dau = self.ten(self.xin('NhanvienD', 'báo giá hoà phú'))
        self.assertEqual(len(dau), 2)
        for _ in range(2):
            self.luc[0] += 3600
            self.xin('NhanvienD', 'báo giá hoà phú')
            self.xin('NhanvienD', chon=self.id(dau[1]))
        self.luc[0] += 3600
        self.assertEqual(self.ten(self.xin('NhanvienD', 'hoà phú báo giá')), dau[::-1])       # cùng các từ, khác thứ tự: vẫn là câu đó

    def test_lay_mot_lan_chua_doi_thu_tu(self):
        dau = self.ten(self.xin('NhanvienD', 'báo giá hoà phú'))
        self.xin('NhanvienD', chon=self.id(dau[1]))
        self.luc[0] += 3600
        self.assertEqual(self.ten(self.xin('NhanvienD', 'báo giá hoà phú')), dau)

    def test_lau_khong_ai_lay_thi_het_duoc_day(self):
        dau = self.ten(self.xin('NhanvienD', 'báo giá hoà phú'))
        for _ in range(2):
            self.luc[0] += 3600
            self.xin('NhanvienD', 'báo giá hoà phú')
            self.xin('NhanvienD', chon=self.id(dau[1]))
        self.luc[0] += 200 * NGAY
        self.assertEqual(self.ten(self.xin('NhanvienD', 'báo giá hoà phú')), dau)

    def test_ket_qua_chac_khong_bi_xep_lai(self):
        """Gõ nguyên tên một file thì máy giao đúng file đó, dù với câu ấy người ta hay lấy file khác."""
        viet(keo(self.kho, 'NhanvienD', 'Bao gia Hoa Phu.txt'), 'báo giá thu mua nhôm cơ khí hoà phú bản gốc ' * 6)
        tai_lieu.quet(self.kho, self.db)
        d2 = self.id('Bao gia Hoa Phu dot 2.txt')
        for _ in range(3):
            self.luc[0] += 3600
            self.so.ghi('NhanvienD', 'ban', 'Bao gia Hoa Phu', 'du-tu', [d2])
            self.so.lay('NhanvienD', d2)
        self.luc[0] += 3600
        tra = self.xin('NhanvienD', 'Bao gia Hoa Phu')
        self.assertEqual((tra['tt'], self.ten(tra)), ('da-giao', ['Bao gia Hoa Phu.txt']))


class HocQuyen(KhungHoc):
    """Phúc chỉ được xem Báo giá: hợp đồng của NhanvienD và NhanvienE là 'an' với Phúc."""

    def test_muc_dung_khong_dua_tai_lieu_ban_khac_len(self):
        truoc = self.xin('Phúc', 'mua bán')
        for _ in range(4):
            self.luc[0] += 3600
            self.xin('NhanvienD', 'mua bán')
            self.xin('NhanvienD', chon=self.id('Hop dong mua ban Tuan Phat.txt'))
        self.luc[0] += 3600
        sau = self.xin('Phúc', 'mua bán')
        self.assertEqual(sau, truoc)
        self.assertNotIn('Tuan Phat', json.dumps(sau, ensure_ascii=False))

    def test_tu_cung_nghia_khong_lo_tai_lieu_ban_khac(self):
        """Câu của Phúc chỉ khớp hợp đồng (nhờ từ cùng nghĩa): trả lời như không có gì, không nói "có tài liệu khớp nhưng bạn chưa được giao"."""
        khong = self.xin('Phúc', 'zzkhongco')
        self.so.them('hdmb', 'hợp đồng mua bán')
        tra = self.xin('Phúc', 'hdmb')
        self.assertEqual(tra['tt'], 'khong-thay')
        self.assertEqual(tra['loi'].replace('hdmb', 'zzkhongco'), khong['loi'])
        self.assertEqual(self.xin('NhanvienD', 'hdmb tuấn phát')['tt'], 'chon')                # NhanvienD được xem hợp đồng: ra

    def test_nhat_ky_cua_ban_khong_ghi_ma_tai_lieu_bi_an(self):
        self.xin('Phúc', 'mua bán')
        self.assertEqual([(r[0], r[3], r[4], r[5]) for r in self.dong()], [('Phúc', 0, 'khong-ra', '[]')])

    def test_tu_cung_nghia_chi_lay_chu_nguoi_tim_go(self):
        """Ứng viên chỉ gồm chữ trong hai câu người tìm đã gõ, không lấy chữ từ tên hay nội dung tài liệu."""
        self.hong_roi_lay('NhanvienD', 'hdmb', 'hợp đồng mua bán', 'Hop dong mua ban Tuan Phat.txt')
        chu = json.dumps(self.so.cap(), ensure_ascii=False)
        self.assertIn('hdmb', chu)
        for x in ('tuan', 'phat', 'mien', 'thep'):
            self.assertNotIn(x, chu)


class HocBaoCao(KhungHoc):
    def test_cau_tim_khong_ra_nhieu_nhat(self):
        for ban, cau in (('NhanvienD', 'giấy phép xây dựng'), ('Phúc', 'xây dựng giấy phép'), ('NhanvienD', 'sổ hồng'), ('NhanvienD', 'báo giá hoà phú')):
            self.luc[0] += 60
            self.xin(ban, cau)
        self.luc[0] += 60
        self.assertEqual(self.so.khong_ra(7), [{'cau': 'giay phep xay dung', 'lan': 2, 'ban': 2}, {'cau': 'so hong', 'lan': 1, 'ban': 1}])
        self.assertEqual(self.so.dem_khong_ra(self.luc[0] - NGAY, self.luc[0]), 3)
        self.luc[0] += 8 * NGAY
        self.assertEqual(self.so.khong_ra(7), [])
        self.assertEqual(len(self.so.khong_ra(30)), 2)

    def test_tim_lai_ra_duoc_thi_khong_con_trong_danh_sach(self):
        """Câu trước không ra, nay đã ra (có từ cùng nghĩa, hay tài liệu đã vào): không còn là việc phải xử lý."""
        self.xin('NhanvienD', 'hdmb')
        self.assertEqual([x['cau'] for x in self.so.khong_ra(7)], ['hdmb'])
        self.luc[0] += 60
        self.so.them('hdmb', 'hợp đồng mua bán')
        self.assertEqual(self.xin('NhanvienD', 'hdmb')['tt'], 'chon')
        self.assertEqual(self.so.khong_ra(7), [])


class HocMayChu(unittest.TestCase):
    """Phần lắp ráp: lệnh trên trang điều hành, /api/state, khoá cấu hình."""

    def setUp(self):
        self.ck = dang_nhap_quan_tri(self)
        self.assertIsNotNone(tai_lieu.HOC)                             # mặc định bật
        self.assertEqual(tai_lieu.HOC.db, mc.tai_lieu.TL_HOC)
        self.don()
        self.addCleanup(self.don)

    def don(self):
        for p in (mc.tai_lieu.TL_HOC, mc.tai_lieu.TL_HOC + '-wal', mc.tai_lieu.TL_HOC + '-shm'):
            if os.path.exists(p):
                os.remove(p)

    def lam(self, **b):
        return post('/api/act', b)[1]

    def state(self, vao=True):
        r = urllib.request.Request(BASE + '/api/state', headers={'Cookie': self.ck} if vao else {})
        return json.loads(urllib.request.urlopen(r, timeout=10).read().decode('utf-8'))

    def test_bang_tu_cung_nghia_tren_trang(self):
        self.assertIn('msg', self.lam(do='dn_them', a='HĐMB', b='hợp đồng mua bán'))
        self.assertIn('error', self.lam(do='dn_them', a='', b='x'))
        self.assertEqual([(x['a'], x['b'], x['tt']) for x in self.state()['hoc_tim']['tu']], [('hdmb', 'hop dong mua ban', 'dung')])
        self.assertIn('msg', self.lam(do='dn_xoa', a='hdmb', b='hop dong mua ban'))
        self.assertIn('error', self.lam(do='dn_xoa', a='hdmb', b='hop dong mua ban'))
        self.assertIn('error', self.lam(do='dn_duyet', a='khong', b='co cap nay'))

    def test_duyet_phieu_xin_cung_tinh_la_lay(self):
        import sqlite3
        tl = mc.tai_lieu
        cu = (tl.tai_lieu.lay, tl.tai_lieu.giao, tl.tai_lieu.tra_loi, dict(tl.TL_CHO))
        p = os.path.join(KHO, 'Chung', 'B72 cho duyet.txt')
        viet(p, 'x')
        tai_lieu.HOC.ghi('An', 'ban', 'b72 chờ duyệt', 'du-tu', [72])      # An tìm, máy đưa dòng chờ duyệt
        try:
            tl.tai_lieu.lay = lambda db, i: {'id': 72, 'duong': os.path.relpath(p, KHO), 'ten': 'B72 cho duyet.txt', 'khu': 'chung', 'nhan': '', 'loai': '',
                                             'thu_muc': 'Chung', 'ngay': '', 'kb': 1, 'chu': ''}
            tl.tai_lieu.giao = lambda kho, n, d: 'Tai-lieu-nhan/B72 cho duyet.txt'
            tl.tai_lieu.tra_loi = lambda *a, **k: None
            tl.TL_CHO['b72-phieu'] = {'nguoi': 'An', 'id': 72, 'ten': 'B72 cho duyet.txt', 'chu': 'kho', 'luc': 1}
            self.assertIn('msg', tl.tl_act('doc_ok', {'ma': 'b72-phieu'}))
        finally:
            tl.tai_lieu.lay, tl.tai_lieu.giao, tl.tai_lieu.tra_loi = cu[:3]
            tl.TL_CHO.clear(); tl.TL_CHO.update(cu[3])        # noqa: E702
            tl.tl_luu()
        c = sqlite3.connect(tl.TL_HOC)
        try:
            self.assertEqual(c.execute('SELECT ban, lay FROM nk').fetchall(), [('An', 72)])   # người điều hành duyệt xong: tài liệu tới tay người xin
        finally:
            c.close()

    def test_tim_tren_trang_ghi_nhat_ky_va_bao_cao_tim_khong_ra(self):
        self.lam(do='doc_tim', q='zz giấy phép không có b72')
        kr = self.state()['hoc_tim']['khong_ra']
        self.assertEqual((kr['7'][0]['cau'], kr['7'][0]['lan']), ('zz giay phep khong co b72', 1))
        self.assertEqual(kr['30'], kr['7'])

    def test_chua_dang_nhap_khong_thay_cau_tim(self):
        self.lam(do='doc_tim', q='zz câu tìm nội bộ b72')
        self.assertIn('noi bo', json.dumps(self.state()['hoc_tim']))
        self.assertEqual(self.state(vao=False)['hoc_tim'], {})

    def test_bao_cao_sang_co_dong_tim_khong_ra(self):
        self.assertEqual(mc.tai_lieu.hoc_dong_bao_cao(time.time()), '')
        self.lam(do='doc_tim', q='zz giấy phép không có b72')
        self.assertIn('1 lần tìm tài liệu không ra kết quả. Xem ở màn Tài liệu, thẻ Tìm không ra và từ cùng nghĩa.', mc.tai_lieu.hoc_dong_bao_cao(time.time()))


import html as _html  # noqa: E402
import re  # noqa: E402
import test_b38_3a_cong_viec as cv  # noqa: E402  (trang app Host với máy chủ giả)
import test_giao_dien as gd  # noqa: E402

KIEM_HOC = r"""<script>(function(){var loi=[];addEventListener('error',function(e){if(e instanceof ErrorEvent)loi.push('JS: '+e.message)},true);
addEventListener('unhandledrejection',function(e){loi.push('HUA: '+(e.reason&&e.reason.message||e.reason))});
var ngu=function(ms){return new Promise(function(r){setTimeout(r,ms)})},$=function(s){return document.querySelector(s)},$$=function(s){return [].slice.call(document.querySelectorAll(s))},
 dong=function(s){return $$(s+' tr').map(function(e){return [].map.call(e.cells,function(c){return c.textContent})})};
addEventListener('load',async function(){var kq={};try{await ngu(800);
 window.__S.hoc_tim={nguong:3,tu:[{a:'hdmb',b:'hop dong mua ban',tt:'cho',lan:2,nguon:'hoc'},{a:'bg',b:'bao gia',tt:'dung',lan:0,nguon:'tay'}],
  khong_ra:{'7':[{cau:'giay phep <b>xay</b> dung',lan:3,ban:2}],'30':[{cau:'giay phep <b>xay</b> dung',lan:3,ban:2},{cau:'so hong',lan:1,ban:1}]}};
 window.__S.muc_luc=Object.assign(window.__S.muc_luc||{},{so_mb:15.3,tre:62,vuot:['Sổ <b>lớn</b> quá mức đã đo.']});
 location.hash='#/man/tai-lieu/hoc-tim';await ngu(3200);
 kq.suc=$('#tl-suc').textContent;kq.canh=$$('.cv-tai-lieu .cv-cb').map(function(e){return e.textContent});kq.xssCanh=!!$('.cv-cb b');
 kq.mo=$('#hoc-tim').open;kq.kr7=dong('#hoc-kr');kq.xss=!!$('#hoc-kr b');
 $('[data-kr="30"]').click();await ngu(150);kq.kr30=dong('#hoc-kr').length;
 kq.dn=dong('#hoc-dn');
 $('[data-ghep]').click();kq.ghep=[$('#dn-a').value,document.activeElement.id];
 $('#dn-b').value='giấy phép XD';$('#hoc-them').requestSubmit();await ngu(300);kq.sauThem=[$('#dn-a').value,$('#dn-b').value];
 $('[data-dn="dn_duyet"]').click();await ngu(300);$$('[data-dn="dn_xoa"]')[1].click();await ngu(300);
 window.__S.hoc_tim={};window.__S.muc_luc=Object.assign(window.__S.muc_luc,{so_mb:null,tre:5400,vuot:[]});await ngu(3200);
 kq.suc2=[$('#tl-suc').textContent,$$('.cv-tai-lieu .cv-cb').length];kq.rong=[$('#hoc-kr-rong').textContent,$('#hoc-dn-rong').textContent];
 location.hash='#/';await ngu(400);$('#hm-tim').click();await ngu(100);const o_=$('#hm-lenh-o');o_.value='tim khong ra';o_.dispatchEvent(new Event('input',{bubbles:true}));await ngu(80);kq.pal=$('#hm-lenh-ds').textContent;$('#hm-lenh').close();
}catch(e){loi.push('KIEM: '+e.message+' '+(e.stack||'').split('\n')[1])}
kq.lenh=window.__lenh;kq.loi=loi;
var p=document.createElement('pre');p.id='__ket-qua';p.textContent=JSON.stringify(kq);document.body.appendChild(p)})})();</script>"""


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class HocTrangHost(unittest.TestCase):
    """Thẻ "Tìm không ra và từ cùng nghĩa" ở màn Tài liệu của trang điều hành, với máy chủ giả."""
    chay = gd.GiaoDien.chay

    @classmethod
    def setUpClass(cls):
        cls.tam = tempfile.mkdtemp(dir=TMP)
        cu = srv.STATIC['/host-moi']
        srv.STATIC['/host-moi'] = (cv.trang_kiem(cls.tam, KIEM_HOC), 'text/html; charset=utf-8')
        try:
            ra, loi_tr = cls.chay(cls, BASE + '/host-moi', ['--disable-3d-apis', '--window-size=1280,900', '--dump-dom'], 20000)
        finally:
            srv.STATIC['/host-moi'] = cu
        m = re.search(rb'<pre id="__ket-qua">(.*?)</pre>', ra, re.S)
        cls.kq = json.loads(_html.unescape(m.group(1).decode('utf-8'))) if m else None
        cls.loi_tr = loi_tr

    def setUp(self):
        if self.kq is None:
            self.skipTest('trình duyệt không chạy tới cuối đoạn kiểm tra: ' + self.loi_tr.strip()[-300:])

    def lenh(self, do):
        return [x for x in self.kq['lenh'] if x.get('do') == do]

    def test_khong_loi_va_chu_may_chu_chi_la_chu(self):
        self.assertEqual(self.kq['loi'], [], self.kq)
        self.assertFalse(self.kq['xss'])

    def test_cau_tim_khong_ra(self):
        self.assertTrue(self.kq['mo'])                                  # #/man/tai-lieu/hoc-tim mở sẵn thẻ
        self.assertEqual([d[:3] for d in self.kq['kr7']], [['giay phep <b>xay</b> dung', '3', '2']])
        self.assertEqual(self.kq['kr30'], 2)                           # bấm "30 ngày qua"
        self.assertEqual(self.kq['ghep'], ['giay phep <b>xay</b> dung', 'dn-b'])   # nút ghép điền sẵn ô thứ nhất, con trỏ sang ô thứ hai

    def test_bang_tu_cung_nghia(self):
        self.assertEqual([d[:3] for d in self.kq['dn']], [['hdmb', 'hop dong mua ban', 'Chờ bạn duyệt. Máy đã thấy 2 lần.'], ['bg', 'bao gia', 'Đang dùng. Bạn tự thêm.']])
        self.assertEqual(self.lenh('dn_them'), [{'do': 'dn_them', 'a': 'giay phep <b>xay</b> dung', 'b': 'giấy phép XD'}])
        self.assertEqual(self.kq['sauThem'], ['', ''])
        self.assertEqual(self.lenh('dn_duyet'), [{'do': 'dn_duyet', 'a': 'hdmb', 'b': 'hop dong mua ban'}])
        self.assertEqual(self.lenh('dn_xoa'), [{'do': 'dn_xoa', 'a': 'bg', 'b': 'bao gia'}])

    def test_chua_dang_nhap_hay_chua_co_gi(self):
        self.assertIn('chưa đăng nhập', self.kq['rong'][0])
        self.assertTrue(self.kq['rong'][1])

    def test_co_so_do_tre_va_canh_bao(self):
        self.assertEqual(self.kq['suc'], 'Sổ mục lục nặng 15,3 MB. File mới vào kho tìm được sau khoảng 1 phút.')
        self.assertEqual((self.kq['canh'], self.kq['xssCanh']), (['Sổ <b>lớn</b> quá mức đã đo.'], False))
        self.assertEqual(self.kq['suc2'], ['File mới vào kho tìm được sau khoảng 2 giờ.', 0])      # chưa đo được cỡ sổ thì không nêu

    def test_co_trong_bang_lenh(self):
        self.assertIn('Xem câu tìm không ra', self.kq['pal'])
