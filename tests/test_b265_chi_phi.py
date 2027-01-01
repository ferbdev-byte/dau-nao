# -*- coding: utf-8 -*-
"""B265a-3: luật chủ 01/01 22:11: chi phí AI (tiền API/AI/Claude, token, credit, hạn mức, ngân sách API, gói Claude/Ultra, USD, chi phí trợ lý/máy chủ/vận hành)
chỉ anh Cường được hỏi, kiểm theo Zalo uid (cờ "chu" trong zalo-nguoi.json), không theo tên. Người khác hỏi: đúng một câu, không lộ số, không gợi ý nơi khác.
Tiền phiếu ứng, tiền chi cho ấp KHÔNG thuộc luật này. Tên, uid trong tệp này là dữ liệu giả.
Chạy: python van-phong/test_server.py test_b265_chi_phi"""
from khung import *  # noqa: F401,F403
import re
from unittest import mock

from thienkhu import mien, zalo_bot as zb  # noqa: E402

UID_CHU, UID_TEN_GIONG, UID_THUONG = '9000000011', '9000000012', '9000000013'
BANG = {'nguoi': [
    {'uid': UID_CHU, 'ten': 'Chủ Một', 'lay_tep': True, 'xem_tai_lieu': True, 'chu': True, 'xem_host': 'day_du'},
    {'uid': UID_TEN_GIONG, 'ten': 'Chủ Một', 'lay_tep': True, 'xem_tai_lieu': True},             # trùng TÊN với chủ nhưng không có cờ: không được
    {'uid': UID_THUONG, 'ten': 'Người Thường', 'lay_tep': True, 'xem_tai_lieu': True, 'chu': 'true', 'xem_host': 'tom_tat'},       # "true" chữ không tính: chỉ True thật
]}
KHOA = 'k' * 40 + '0123456789abcdef'
CAU_CHAN = ('chi phí trợ lý tháng này bao nhiêu', 'tiền API còn bao nhiêu', 'còn bao nhiêu token', 'hạn mức claude', 'ngân sách API tháng 12',
            'gói Claude Ultra bao nhiêu đô', 'mình dùng hết bao nhiêu usd', 'chi phí vận hành máy chủ', 'trợ lý tốn bao nhiêu tiền', 'ai-chi-phi',
            'gửi file han-muc-api', 'Anthropic tính phí sao', 'credit còn không', 'máy chủ hết bao nhiêu tiền một tháng', 'Claude giá bao nhiêu')
CAU_QUA = ('phiếu ứng anh Ba bao nhiêu tiền', 'tiền chi cho ấp Bình Hòa', 'gửi hợp đồng Tuấn Phát', 'công văn mới nhất', 'báo giá phế liệu sắt',
           'ai lấy hợp đồng này', 'chi phí chi cho ấp', 'hóa đơn đã cấp số', 'tiền phiếu ứng tháng 12 của Lan', 'giá sắt hôm nay', 'gửi em báo giá qua zalo',
           'anh ơi cho xin file chi phí xử lý bao bì', 'hạn mức tín dụng ngân hàng', 'trợ lý ơi gửi hợp đồng thu gom')


class NhanCauChiPhi(unittest.TestCase):
    def test_chan_dung_cau_chi_phi(self):
        self.assertEqual([q for q in CAU_CHAN if not zb.la_hoi_chi_phi(q)], [])

    def test_khong_chan_nham_phieu_ung_tien_chi_cho_ap_va_viec_thuong(self):
        self.assertEqual([q for q in CAU_QUA if zb.la_hoi_chi_phi(q)], [])
        self.assertFalse(zb.la_hoi_chi_phi(''))
        self.assertFalse(zb.la_hoi_chi_phi(None))

    def test_co_chu_chi_nhan_dung_true(self):
        ds = zb.doc_nguoi(BANG)
        self.assertEqual({x['uid']: x['chu'] for x in ds}, {UID_CHU: True, UID_TEN_GIONG: False, UID_THUONG: False})

    def test_tom_tat_host_khong_co_khoa_chi_phi(self):
        d = {'luc': 1, 'may': {'cpu_5_phut_pct': 5}, 'skill': {'tong': 1, 'nhom': {'du_an': {'so': 1, 'ten': ['x'], 'con': 0}}, 'quet_gan_nhat': ''},
             'tep': {'tong': 3}, 'orca': {'so_kho': 1, 'so_dang_chay': 0}}
        ra = zb.host_theo_quyen(d, 'tom_tat')
        self.assertEqual(set(ra), {'muc', 'luc', 'may', 'skill', 'tep', 'orca'})
        cac_khoa = re.findall(r"'([^']+)':", repr(ra))
        self.assertEqual([k for k in cac_khoa if re.search(r'usd|token|chi_phi|han_muc|ngan_sach|credit', k)], [])

    def test_dong_can_de_y_chi_phi_bi_nhan_ra(self):
        self.assertTrue(mien.la_muc_chi_phi({'ma': 'han-muc-api-sap-het', 'text': 'x', 'goi_y': ''}))
        self.assertTrue(mien.la_muc_chi_phi({'ma': 'han-muc-khong-doc-duoc', 'text': 'x', 'goi_y': ''}))
        self.assertTrue(mien.la_muc_chi_phi({'ma': 'khac', 'text': 'Tiền Claude API còn dưới 10 USD.', 'goi_y': ''}))
        self.assertFalse(mien.la_muc_chi_phi({'ma': 'claude-host-hong', 'text': 'Claude trên máy chủ hỏng 3 lần liền: hết hạn đăng nhập.', 'goi_y': ''}))
        self.assertFalse(mien.la_muc_chi_phi({'ma': 'sao-luu-cham', 'text': 'Sao lưu chậm.', 'goi_y': 'Xem phòng Sao Lưu.'}))
        self.assertFalse(mien.la_muc_chi_phi(None))


class CongZaloChiPhi(unittest.TestCase):
    def setUp(self):
        self.kho = tempfile.mkdtemp(prefix='b265cp-', dir=TMP)
        self.nk = os.path.join(self.kho, 'Nhat-ky')
        self.khoa = os.path.join(self.kho, 'khoa.txt')
        viet(self.khoa, KHOA)
        viet(os.path.join(self.kho, 'zalo-nguoi.json'), json.dumps(BANG, ensure_ascii=False))
        self.goi_tim = mock.Mock(return_value={'chu': 'KET QUA TIM'})
        self.goi_hoi = mock.Mock(return_value={'ds': []})
        Z = mc.zalo_bot
        for o, k, v in ((Z, 'KHO', self.kho), (Z, 'LOG_DIR', self.nk), (Z, 'ZB_NGUOI', os.path.join(self.kho, 'zalo-nguoi.json')), (Z, 'ZB_KHOA', self.khoa),
                        (Z, 'tim_tep', self.goi_tim), (Z, 'hoi_tai_lieu', self.goi_hoi)):
            p = mock.patch.object(o, k, v)
            p.start()
            self.addCleanup(p.stop)
        Z.ZB.update(so=None, chon={})
        self.addCleanup(Z.ZB.update, so=None, chon={})
        self.now = luc_an_toan(3600)

    def goi(self, loai, uid, **k):
        return mc.zalo_bot.zb_api(KHOA, dict(k, loai=loai, uid=uid), self.now)

    def so(self):
        try:
            with open(mc.zalo_bot._tep_so(self.now), encoding='utf-8') as f:
                return [json.loads(x) for x in f]
        except OSError:
            return []

    def test_nguoi_khac_hoi_chi_phi_chi_nhan_dung_mot_cau(self):
        for uid in (UID_THUONG, UID_TEN_GIONG):
            for loai in ('tim_tep', 'hoi_tai_lieu', 'chon', 'gui_anh'):
                for q in CAU_CHAN:
                    ma, ra = self.goi(loai, uid, q=q)
                    self.assertEqual((ma, ra.get('chu')), (200, 'Dạ, phần chi phí em không trả lời ạ.'), (uid, loai, q))
                    self.assertEqual(ra.get('ds'), [])
        self.goi_tim.assert_not_called()
        self.goi_hoi.assert_not_called()

    def test_chi_ghi_ly_do_khong_ghi_cau_hoi_vao_so(self):
        self.goi('tim_tep', UID_THUONG, q='chi phí trợ lý tháng này bao nhiêu')
        dong = [d for d in self.so() if d.get('viec') == 'tu_choi']
        self.assertEqual([d.get('ly') for d in dong], ['chi_phi'])
        self.assertNotIn('chi phí', json.dumps(dong, ensure_ascii=False))

    def test_chu_theo_uid_hoi_duoc(self):
        ma, ra = self.goi('tim_tep', UID_CHU, q='chi phí trợ lý tháng này bao nhiêu')
        self.assertEqual(ra, {'chu': 'KET QUA TIM'})
        self.goi_tim.assert_called_once()

    def test_nguoi_khac_hoi_viec_thuong_van_qua(self):
        for q in CAU_QUA:
            self.assertEqual(self.goi('tim_tep', UID_THUONG, q=q)[1], {'chu': 'KET QUA TIM'}, q)

    def test_uid_cho_biet_co_phai_chu_khong(self):
        self.assertTrue(self.goi('ai', UID_CHU)[1]['la_chu'])
        self.assertFalse(self.goi('ai', UID_TEN_GIONG)[1]['la_chu'])
        self.assertFalse(self.goi('ai', UID_THUONG)[1]['la_chu'])

    def test_uid_la_khong_duoc_gi(self):
        ma, ra = self.goi('tim_tep', '9000000099', q='chi phí trợ lý')
        self.assertEqual((ma, ra), (200, {'khong_quyen': True}))


if __name__ == '__main__':
    unittest.main()
