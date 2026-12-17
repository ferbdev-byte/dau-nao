# -*- coding: utf-8 -*-
"""B124: nhật ký sử dụng Bàn Việc trên máy chủ (câu tìm, số kết quả, tệp mở, màn mở, lúc nào) và thẻ Sử dụng Bàn Việc hôm nay.
Chạy riêng: python van-phong/test_server.py test_b124_su_dung"""
from unittest import mock

from khung import *  # noqa: F401,F403
import bo_file  # noqa: E402
from thienkhu import hop_thu, su_dung, hoc_tim  # noqa: E402
from thienkhu.may_chu import nen as mc_nen  # noqa: E402

T = 1796916600


class TongHopSuDung(unittest.TestCase):
    def test_tim_khong_ra_ra_khong_mo_mo_nhieu_nhat_man(self):
        dong = [{'luc': T, 'ban': 'An', 'k': 'tim', 'cau': 'hợp đồng tuấn phát', 'so': 2, 'ten': ['a.pdf', 'b.pdf']},
                {'luc': T + 60, 'ban': 'An', 'k': 'mo', 'ten': 'a.pdf'},                       # mở từ lần tìm trên: lần đó đã dùng
                {'luc': T + 100, 'ban': 'An', 'k': 'tim', 'cau': 'báo giá thép', 'so': 1, 'ten': ['c.xlsx']},   # ra mà không mở
                {'luc': T + 200, 'ban': 'An', 'k': 'tim', 'cau': 'hđmb', 'so': 0, 'ten': []},       # không ra
                {'luc': T + 300, 'ban': 'An', 'k': 'mo', 'ten': 'a.pdf'},
                {'luc': T + 400, 'ban': 'An', 'k': 'man', 'man': 'tin-nhan'},
                {'luc': T + 500, 'ban': 'An', 'k': 'man', 'man': 'tin-nhan'},
                {'luc': T + 3000, 'ban': 'An', 'k': 'mo', 'ten': 'c.xlsx'},                    # quá 30 phút sau lần tìm: không tính cho lần đó
                {'luc': T + 50, 'ban': 'Binh', 'k': 'man', 'man': 'xin'}]
        nk = [{'luc': T + 10, 'ban': 'Binh', 'kenh': 'ban', 'cau': 'luong thang 11', 'so': 0, 'lay': None},
              {'luc': T + 20, 'ban': 'Binh', 'kenh': 'hoi', 'cau': 'cong no', 'so': 3, 'lay': None},
              {'luc': T + 30, 'ban': 'Binh', 'kenh': 'ban', 'cau': 'bien ban', 'so': 2, 'lay': 77}]
        giao = [{'luc': T + 40, 'ban': 'Binh', 'ten': 'BB_2026.pdf'}]
        kq = su_dung.tong_hop(dong, nk, giao)
        an, binh = kq['ban']
        self.assertEqual((an['ban'], an['tim'], an['khong_ra'], an['ra_khong_mo'], an['mo'], an['giao']), ('An', 3, 1, 1, 3, 0))
        self.assertEqual(an['mo_nhieu'], [['a.pdf', 2], ['c.xlsx', 1]])
        self.assertEqual(an['man'], [['tin-nhan', 2]])
        self.assertEqual((binh['tim'], binh['khong_ra'], binh['ra_khong_mo'], binh['giao'], binh['mo_nhieu'], binh['man']),
                         (3, 1, 1, 1, [['BB_2026.pdf', 1]], [['xin', 1]]))
        self.assertEqual([(x['cau'], x['noi']) for x in kq['khong_ra']], [('hđmb', 'Ô Tìm'), ('luong thang 11', 'Xin tài liệu')])
        self.assertEqual([(x['cau'], x['so'], x['noi']) for x in kq['ra_khong_mo']], [('báo giá thép', 1, 'Ô Tìm'), ('cong no', 3, 'Hỏi trợ lý')])

    def test_che_ten_giong_bi_mat(self):
        kq = su_dung.tong_hop([{'luc': T, 'ban': 'An', 'k': 'mo', 'ten': 'mat-khau.txt'}], [], [], che=lambda t: '(che).txt' if 'mat-khau' in t else t)
        self.assertEqual(kq['ban'][0]['mo_nhieu'], [['(che).txt', 1]])

    def test_dong_tu_tin_loc_kieu(self):
        self.assertEqual(su_dung.dong_tu_tin('An', {'cau': 'x', 'ten': ['a'], 'lay': '', 'man': ''}, T),
                         [{'luc': T, 'ban': 'An', 'k': 'tim', 'cau': 'x', 'so': 1, 'ten': ['a']}])
        self.assertEqual(su_dung.dong_tu_tin('An', {'cau': '', 'ten': [], 'lay': '', 'man': 'Tin nhắn'}, T), [])     # mã màn sai dạng: bỏ
        self.assertEqual([d['k'] for d in su_dung.dong_tu_tin('An', {'cau': '', 'ten': [], 'lay': 'a.pdf', 'man': 'tai-lieu'}, T)], ['mo', 'man'])


class SoSuDungTrenDia(unittest.TestCase):
    def test_ghi_doc_va_don_khi_qua_lon(self):
        d = tempfile.mkdtemp(dir=TMP)
        su_dung.ghi(d, [{'luc': T, 'ban': 'An', 'k': 'man', 'man': 'xin'}], T)
        su_dung.ghi(d, [{'luc': T + 5, 'ban': 'An', 'k': 'mo', 'ten': 'Hợp đồng.pdf'}], T + 5)
        self.assertEqual([x['k'] for x in su_dung.doc(d, T - 1, T + 10)], ['man', 'mo'])
        self.assertEqual(su_dung.doc(d, T + 1, T + 10)[0]['ten'], 'Hợp đồng.pdf')
        with mock.patch.object(su_dung, 'TOI_DA_BYTE', 10):                   # quá lớn: chỉ giữ 7 ngày gần nhất
            su_dung.ghi(d, [{'luc': T + 8 * 86400, 'ban': 'An', 'k': 'man', 'man': 'viec'}], T + 8 * 86400)
        self.assertEqual([x['man'] for x in su_dung.doc(d, 0, T + 9 * 86400)], ['viec'])

    def test_ten_so_khong_vao_sao_luu_va_tro_ly_khong_doc(self):
        self.assertTrue(su_dung.TEN.startswith('muc-luc.db'))
        self.assertIn('/_DAU-NAO/Nhat-ky/muc-luc.db*', mc_nen.BK_LOC)
        self.assertIn('Nhat-ky/muc-luc*', mc_nen.HT_CAM)
        self.assertIn('_DAU-NAO/Nhat-ky/muc-luc.db-*', mc_nen.ASK_DENY)
        self.assertIn('_hop-thu/tim/**', mc_nen.ASK_DENY)


class BanViecBaoMan(unittest.TestCase):
    def test_bao_man_va_hop_thu_doc_lai(self):
        nha = tempfile.mkdtemp(dir=TMP)
        self.assertTrue(bo_file.bao_tim(nha, man='tin-nhan', now=T))
        self.assertFalse(bo_file.bao_tim(nha, man='../x', now=T + 1))         # mã màn lạ: không ghi
        kho = tempfile.mkdtemp(dir=TMP)
        shutil.copytree(os.path.join(nha, '_hop-thu', 'tim'), os.path.join(kho, 'Nhan-vien', 'An', hop_thu.TEN, hop_thu.BAO_TIM))
        ds = hop_thu.bao_tim(kho, 'An', T + 30)
        self.assertEqual([(x['man'], x['cau'], x['lay'], x['luc']) for x in ds], [('tin-nhan', '', '', T)])

    def test_trang_ban_viec_bao_man_khi_mo(self):
        with open(os.path.join(GOC, 'van-phong', 'src', 'ban-viec', 'vo.js'), encoding='utf-8') as f:
            js = f.read()
        self.assertIn("VO.dang={ten:m[1],o};voBaoMan(m[1])", js)
        self.assertIn("lenh:'bao-tim',man:t", js)


class MayChuSuDung(unittest.TestCase):
    def setUp(self):
        self.tl = mc.tai_lieu
        self.p = su_dung.duong(mc_nen.LOG_DIR)
        os.makedirs(mc_nen.LOG_DIR, exist_ok=True)
        self.don()
        self.addCleanup(self.don)

    def don(self):
        self.tl.BT.pop('An', None)
        self.tl.SD_NHO['luc'] = 0.0
        if os.path.exists(self.p):
            os.remove(self.p)

    def test_may_chu_ghi_so_ca_khi_tat_phan_hoc_va_the_tren_trang(self):
        now = time.time()
        ds = [{'ma': '20261210-200000-0000', 'cau': 'có từ trước', 'ten': [], 'lay': '', 'man': '', 'luc': now - 50}]
        with mock.patch.object(tai_lieu, 'HOC', None), mock.patch.object(hop_thu, 'bao_tim', lambda kho, n, now, sau='': [x for x in ds if x['ma'] > sau]):
            self.tl.tl_bao_tim('An', now)                          # lượt đầu: chỉ đặt mốc
            self.assertFalse(os.path.exists(self.p))
            ds += [{'ma': '20261210-200001-0001', 'cau': 'hợp đồng', 'ten': [], 'lay': '', 'man': '', 'luc': now - 40},
                   {'ma': '20261210-200002-0002', 'cau': '', 'ten': [], 'lay': '', 'man': 'tai-lieu', 'luc': now - 30}]
            self.tl.tl_bao_tim('An', now)
            self.tl.tl_bao_tim('An', now + 2)                       # đọc lại: không ghi trùng
            kq = self.tl.tl_su_dung(now)
        an = next(x for x in kq['ban'] if x['ban'] == 'An')
        self.assertEqual((an['tim'], an['khong_ra'], an['man']), (1, 1, [['tai-lieu', 1]]))
        self.assertEqual(kq['khong_ra'][0]['cau'], 'hợp đồng')

    def test_api_state_chi_cho_nguoi_da_vao_trang(self):
        with open(os.path.join(GOC, 'van-phong', 'thienkhu', 'may_chu', 'web.py'), encoding='utf-8') as f:
            web = f.read()
        self.assertIn("s['su_dung'] = mc.tai_lieu.tl_su_dung()", web)
        self.assertIn("s['su_dung'] = {}                                             # B124", web)


class SoHocKhoang(unittest.TestCase):
    def test_nk_khoang_chi_ban_va_kenh_hoi(self):
        db = os.path.join(tempfile.mkdtemp(dir=TMP), 'muc-luc.db-hoc')
        gio = [T]
        h = hoc_tim.So(db, dong_ho=lambda: gio[0])
        self.assertEqual(h.nk_khoang(0, T + 10, ('ban',)), [])           # chưa có sổ: không tạo
        h.ghi('An', 'ban', 'hop dong', 'ten', [1, 2])
        gio[0] = T + 20
        h.ghi('', 'trang', 'luong', 'ten', [])                        # người điều hành tìm trên trang: không phải bàn
        h.ghi('An', 'ban-viec', 'bao gia', 'ten', [])
        self.assertEqual([(x['ban'], x['kenh'], x['so']) for x in h.nk_khoang(0, T + 30, ('ban', 'hoi'))], [('An', 'ban', 2)])


if __name__ == '__main__':
    unittest.main()
