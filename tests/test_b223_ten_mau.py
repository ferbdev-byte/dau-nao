# -*- coding: utf-8 -*-
"""B223: repo công khai nên sơ đồ người mẫu chỉ mang tên mẫu (người "Nhân viên A"..., bàn "NhanvienA"...). Bài thứ nhất giữ dạng đó cho
mọi tên người, tên bàn trong tệp mẫu, để không ai ghi lại tên người thật vào đây. Tên mẫu không còn tên gọi thường của người Việt nên luật
gọi tên đầu câu (đúng dấu, chữ trùng số đếm, câu gõ không dấu, tên dài hơn là tên khách) kiểm ở bài thứ hai, trên sơ đồ mẫu thêm một người
có tên gọi "Sáu": trùng số đếm "sáu" và chữ "sau"."""
import re

from khung import *  # noqa: F401,F403

from thienkhu import giao_nguoi as gn

TEN_MAU = re.compile(r'Nhân viên [A-Z]')
BAN_MAU = re.compile(r'Nhanvien[A-Z]|Admin')


def doc_mau():
    with open(os.path.join(HERE, 'so-do-nguoi.mau.json'), encoding='utf-8') as f:
        return json.load(f)


class SoDoMauTenMau(unittest.TestCase):
    def test_moi_ten_nguoi_va_ten_ban_dung_dang_mau(self):
        sd = doc_mau()
        ten = [p['ten'] for p in sd['nguoi']] + [x for p in sd['nguoi'] for x in p['cap_tren']] + [x for lv in sd['loai_viec'] for x in lv['nguoi']]
        ban = [b for p in sd['nguoi'] for b in p['ban']]
        self.assertEqual(len(sd['nguoi']), 6)
        self.assertTrue(ban)
        for x in ten:
            self.assertTrue(TEN_MAU.fullmatch(x), x)
        for b in ban:
            self.assertTrue(BAN_MAU.fullmatch(b), b)
        for p in sd['nguoi']:
            self.assertEqual(p['phu_trach'], {'khach': [], 'giay_to': [], 'khu_vuc': []}, p['ten'])     # mẫu không mang khách thật


class GoiTenSoDem(unittest.TestCase):
    def setUp(self):
        mau = doc_mau()
        mau['nguoi'].append({'ten': 'Nhân viên Sáu', 'ban': ['NhanvienSau'], 'vai_tro': 'Kho', 'cap_tren': [], 'quyen': 'thuong'})
        self.sd, self.so = gn.doc_so_do(mau), gn.so_moi()

    def goi(self, cau):
        return gn.doc_hieu(self.sd, self.so, cau, 1765400000)['goi_ten']

    def test_goi_bang_ten_goi(self):
        for cau, ai in (('Sáu ơi làm hợp đồng cho Thép Tuấn Phát', 'Nhân viên Sáu'), ('giao cho Sáu soạn hợp đồng', 'Nhân viên Sáu'),
                        ('a Sau oi lam hop dong', 'Nhân viên Sáu'), ('c Nhân viên D tính lương tháng này giúp', 'Nhân viên D')):
            self.assertEqual(self.goi(cau), ai, cau)

    def test_chu_thuong_va_so_dem_khong_goi(self):
        for cau in ('Sau khi cân xong thì làm hợp đồng', 'Sau khi can xong thi lam hop dong', 'Sâu quá, làm lại hợp đồng',
                    'Sáu Hưng gọi đòi hợp đồng', 'làm hợp đồng rồi gửi Sáu'):
            self.assertEqual(self.goi(cau), '', cau)


if __name__ == '__main__':
    unittest.main()
