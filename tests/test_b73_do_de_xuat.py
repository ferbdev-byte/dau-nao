# -*- coding: utf-8 -*-
"""B73: công cụ đo bộ đề xuất người nhận việc (cong-cu/do-de-xuat.py). Kiểm: bộ thử đúng dạng và khớp sơ đồ mẫu, phần giữ riêng tách cố
định, cách chấm một câu. Không kiểm con số đo được: số đó là kết quả, ghi trong báo cáo, không phải ngưỡng."""
from khung import *  # noqa: F401,F403
import importlib.util

_s = importlib.util.spec_from_file_location('do_de_xuat', os.path.join(GOC, 'cong-cu', 'do-de-xuat.py'))
dx = importlib.util.module_from_spec(_s)
_s.loader.exec_module(dx)


class DoDeXuat(unittest.TestCase):
    def setUp(self):
        with open(dx.BO_THU, encoding='utf-8') as f:
            self.bo = json.load(f)
        self.sd = dx.so_do()

    def test_bo_thu_dung_dang(self):
        loai, nguoi = {x['ma'] for x in self.sd['loai_viec']}, {p['ten'] for p in self.sd['nguoi']}
        self.assertEqual(sorted(x['id'] for x in self.bo), list(range(1, 151)))
        for x in self.bo:
            self.assertTrue(x['cau'].strip() and x['kieu'], x['id'])
            self.assertLessEqual(set(x['loai']), loai, x['id'])
            self.assertLessEqual(set(x['nguoi']), nguoi - {dx.NGUOI_GIAO}, x['id'])
        self.assertEqual(sum(1 for x in self.bo if dx.giu_rieng(x)), 46)

    def test_cham(self):
        x = {'loai': ['cong-no', 'hoa-don'], 'nguoi': ['Nhân viên D', 'Nhân viên E']}
        self.assertEqual(dx.cham(x, {'loai': 'hoa-don', 'chon': '', 'ds': ['Nhân viên E', 'Nhân viên D']}),
                         {'loai': True, 'dau': True, 'trong': True, 'khong_biet': True, 'chon_sai': False})
        self.assertEqual(dx.cham(x, {'loai': 'ke-toan', 'chon': 'Nhân viên F', 'ds': ['Nhân viên F']}),
                         {'loai': False, 'dau': False, 'trong': False, 'khong_biet': False, 'chon_sai': True})
        k = {'loai': [], 'nguoi': []}                                  # câu không thuộc loại nào: máy nên hỏi lại, không chấm đúng người
        self.assertEqual(dx.cham(k, {'loai': '', 'chon': '', 'ds': ['Nhân viên D']}), {'loai': True, 'dau': None, 'trong': None, 'khong_biet': True, 'chon_sai': False})
        self.assertTrue(dx.cham(k, {'loai': 'ke-toan', 'chon': 'Nhân viên E', 'ds': ['Nhân viên E']})['chon_sai'])

    def test_mot_cau_chay_qua_ham_cua_may_chu(self):
        r = dx.mot(self.sd, 'soạn hợp đồng cho Thép Tuấn Phát')
        self.assertEqual(r['loai'], 'hop-dong')
        self.assertIn('Nhân viên B', r['ds'])


class LuatDeXuat(unittest.TestCase):
    """Luật đọc hiểu và chọn người sửa sau lần đo đầu (B73). Câu ở đây lấy từ phần dùng để sửa luật hay tự nghĩ, không lấy từ phần giữ riêng."""

    def setUp(self):
        self.sd, self.so = dx.so_do(), dx.gn.so_moi()
        self.lb = {b: dx.NOW for p in self.sd['nguoi'] for b in p['ban']}

    def doc(self, cau):
        return dx.gn.doc_hieu(self.sd, self.so, cau, dx.NOW)

    def chon(self, cau, lb=None):
        d = self.doc(cau)
        return dx.gn.chon(self.sd, self.so, d['khach'], d['loai'], dx.NGUOI_GIAO, self.lb if lb is None else lb, dx.NOW, goi_ten=d['goi_ten'])

    def test_viet_tat_va_cach_noi_thuong_gap(self):
        for cau, loai in (('bc tồn kho cuối tuần gửi a nhé', 'bao-cao'), ('thống kê vựa nào giao hàng nhiều nhất năm nay', 'bao-cao'),
                          ('camera bãi mất hình 2 cái', 'he-thong'), ('wifi văn phòng chập chờn quá', 'he-thong'),
                          ('phiếu chi tiền mua bao tay làm chưa', 'so-sach'), ('kiem quy tien mat cuoi ngay', 'so-sach'),
                          ('bhxh tháng này đóng chưa', 'ke-toan'), ('hạch toán khoản mua máy ép vào tài sản cố định', 'ke-toan'),
                          ('làm giấy giới thiệu cho tài xế đi lấy hàng', 'giay-to'), ('bb nghiem thu thanh ly may ep cu lam chua', 'giay-to'),
                          ('nhắc bên Tuấn Phát thanh toán nốt 85tr', 'cong-no'), ('xuất hđơn cho Kim Thành Lợi trong hôm nay', 'hoa-don')):
            self.assertEqual(self.doc(cau)['loai'], loai, cau)

    def test_viet_tat_nhieu_nghia_thi_goi_y_nhung_hoi_lai(self):
        for cau, loai in (('làm cái hđ mua sắt vụn với cty Đại Hưng Phát nha', 'hop-dong'), ('hd Tuan Phat xong chua', 'hop-dong'),
                          ('cn minh long toi dau roi', 'cong-no')):
            d = self.doc(cau)
            self.assertEqual((d['loai'], d['ro']), (loai, False), cau)
        self.assertEqual(self.doc('xuất hđ cho Đại Hưng Phát')['loai'], 'hoa-don')            # "xuất hđ" là xuất hoá đơn

    def test_tu_mot_chu_go_co_dau_thi_phai_dung_dau(self):
        self.assertEqual(self.doc('thuê thêm 2 người bốc xếp thời vụ')['loai'], '')            # thuê, không phải thuế
        self.assertEqual(self.doc('nộp thuế tháng này chưa')['loai'], 'ke-toan')
        self.assertEqual(self.doc('nop thue thang nay chua')['loai'], 'ke-toan')               # gõ không dấu thì vẫn nhận

    def test_viec_chinh_dung_truoc_va_chu_ke_toan_chi_nguoi(self):
        d = self.doc('mua thêm 1 cái máy in mới cho phòng kế toán, loại in 2 mặt')
        self.assertEqual((d['loai'], d['ro']), ('he-thong', True))                              # "phòng kế toán" là nơi đặt máy
        self.assertEqual(self.doc('gọi cty Tân Hoà Lợi nhắc chuyển khoản tiền lô nhôm, kế toán bên đó nghe máy')['loai'], 'cong-no')
        d = self.doc('xuất hoá đơn cho Đại Hưng Phát, xong làm tờ khai thuế tháng luôn')
        self.assertEqual((d['loai'], d['ro']), ('hoa-don', False))                              # hai loại việc: lấy việc đứng trước, hỏi lại
        self.assertEqual(self.chon('xuất hoá đơn cho Đại Hưng Phát, xong làm tờ khai thuế tháng luôn')['chon'], '')

    def test_goi_ten_nguoi_nhan_o_dau_cau(self):
        for cau, ten in (('c Nhân viên D tính lương tháng này giúp, Nhân viên E nghỉ ốm', 'Nhân viên D'), ('Nhân viên C lo cái hđ vận chuyển với nhà xe Phương Nam nhé', 'Nhân viên C'),
                         ('a Nhân viên B qua bên Thép Nam Sơn thu tiền mặt lô sắt', 'Nhân viên B'), ('Nhân viên E làm bc chi phí vận chuyển 3 tháng gần đây', 'Nhân viên E'),
                         ('Nhân viên B ơi bên Giấy Bình Minh đòi sửa điều khoản thanh toán trong hđ', 'Nhân viên B'), ('giao cho Nhân viên F cài lại máy in', 'Nhân viên F'),
                         ('nhan vien f oi may in het muc roi', 'Nhân viên F')):
            self.assertEqual(self.doc(cau)['goi_ten'], ten, cau)
            r = self.chon(cau)
            self.assertEqual((r['chon'], r['ung_vien'][0]['ten']), (ten, ten), cau)
            self.assertIn('gọi tên', r['ung_vien'][0]['ly_do'])
        for cau in ('cn minh long toi dau roi', 'Hai cái máy in hư rồi', 'làm giấy uỷ quyền cho a Nhân viên C đi ký thay a', 'mình làm hợp đồng này nhé',
                    'Nhân viên A ký hợp đồng Tuấn Phát rồi'):
            self.assertIn(self.doc(cau)['goi_ten'], ('', dx.NGUOI_GIAO), cau)
        self.assertEqual(self.chon('Nhân viên A ký hợp đồng Tuấn Phát rồi')['ung_vien'][0]['ten'], 'Nhân viên B')     # gọi tên chính người giao thì bỏ qua

    def test_goi_ten_nguoi_dang_vang_thi_hoi_lai(self):
        lb = {b: (0 if p['ten'] == 'Nhân viên D' else dx.NOW) for p in self.sd['nguoi'] for b in p['ban']}
        r = self.chon('c Nhân viên D tính lương tháng này giúp', lb)
        self.assertEqual(r['chon'], '')
        self.assertIn('Nhân viên D', r['hoi'])
