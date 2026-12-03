# -*- coding: utf-8 -*-
"""B24-7 (T088): M33 tài liệu nhân viên. Ca của dòng H-093 (tram/goi/HUONG-DAN.txt, tờ chữ gửi kèm tệp cài) đăng ký vào khung.CA, chạy
ngoài trình duyệt, trả chữ của tờ để khung tìm dấu cũ. Ca đòi: đủ các mục của H-093 (5 bước cài, bảng xanh SmartScreen, tường lửa, mã máy
7 ký tự, tắt tự chạy dòng "Tram", lấy mật khẩu, trợ lý Claude, đồng bộ, cài lại), chữ khớp giao diện mới (không chỉ tới trang, thẻ, nút cũ)
và không chữ cấm FR-022 (chu-cam.txt) ngoài dòng khớp loai-tru.txt. Hai tài liệu kia (HUONG-DAN-NHAN-VIEN, DUNG-HANG-NGAY) do
tests/test_tai_lieu_tep_cai.py giữ.
"""
import re

from khung import *  # noqa: F401,F403
import khung as K
import test_b24_chu_python as cp

GUI_KEM = os.path.join(GOC, 'tram', 'goi', 'HUONG-DAN.txt')
# mục của H-093 (bang-ke-chuc-nang.md): mỗi mục một bộ chữ phải cùng nằm trên một dòng
MUC = (('bảng xanh SmartScreen', ('More info', 'Run anyway')), ('tường lửa', ('tường lửa', 'Hủy')), ('mã máy', ('mã máy 7 ký tự',)),
       ('tắt tự chạy', ('Ứng dụng khởi động', 'Tram')), ('lấy mật khẩu', ('mật khẩu tạm',)), ('trợ lý Claude', ('Đăng nhập Claude',)),
       ('đồng bộ', ('Đồng bộ:',)), ('cài lại', ('Muốn cài lại', 'tram.json')))
# chỗ của giao diện cũ (trang Giấy tờ, thanh bên, thẻ Máy này, thanh nhắc ở đáy) và lời đường về cũ
CU = ('trang Giấy tờ', 'nam châm', 'thẻ Máy này', 'thanh bên', 'đáy màn hình', 'Kệ giấy tờ', 'Cần lấy giấy gì', 'giao diện cũ',
      'màn Hôm nay', 'bấm tên bạn', 'trình đơn')      # hai dòng cuối: chỗ của trang B24 đã gỡ (B45)
MOI = ('nút Thêm ở góc trên bên phải', 'Bỏ file vào Drive')   # tên chỗ của trang mới (B45, van-phong/src/ban-viec/vo.html)


def kiem_tai_lieu(chu, m=None):
    """Các lỗi của tờ gửi kèm (rỗng là đạt). m: mô-đun cong-cu/mau-giao-dien.py (chuan, Kho, loai-tru)."""
    m = m or cp.cong_cu()
    dong = [m.chuan(d) for d in chu.splitlines() if d.strip()]
    loi = []
    buoc = sorted({int(x.group(1)) for x in (re.match(r'(\d)\. ', d) for d in dong) if x})
    if buoc != [1, 2, 3, 4, 5]:
        loi.append('5 bước cài: thấy %r' % buoc)
    loi += ['thiếu mục %s: không dòng nào có đủ %r' % (ten, x) for ten, x in MUC if not any(all(c in d for c in x) for d in dong)]
    loi += ['còn chỉ tới giao diện cũ: %r' % c for c in CU if c in chu]
    loi += ['thiếu tên chỗ của giao diện mới: %r' % c for c in MOI if c not in chu]
    kho = m.Kho((), m.doc_loai_tru())
    loi += ['chữ cấm %s ngoài loai-tru.txt: %s' % (c, d[:90]) for d in dong for c in cp.chu_cam(m) if c in d and not kho.tru({'chu': d})]
    return loi


def test_H_093_tai_lieu_kem(t=None):
    """H-093: tờ chữ "BÀN VIỆC - nối máy làm việc của bạn vào máy chủ" gửi kèm tệp cài, viết theo giao diện mới."""
    with open(GUI_KEM, encoding='utf-8') as f:
        chu = f.read()
    loi = kiem_tai_lieu(chu)
    if loi:
        raise AssertionError('tram/goi/HUONG-DAN.txt: ' + '; '.join(loi))
    return chu


K.dang_ky_ca('H-093', K.mot_lan(test_H_093_tai_lieu_kem))


class B24TaiLieu(unittest.TestCase):

    def test_ca_m33(self):
        self.assertIn('Bấm đúp', test_H_093_tai_lieu_kem())
        self.assertTrue(K.ca_cua('H-093'))

    def test_tu_kiem_bat_loi(self):
        """Tự kiểm: thêm chữ cấm, chỗ cũ, hay bỏ một mục thì bài phải bắt được."""
        with open(GUI_KEM, encoding='utf-8') as f:
            chu = f.read()
        m = cp.cong_cu()
        self.assertEqual(kiem_tai_lieu(chu, m), [])
        self.assertTrue(any('Syncthing' in x for x in kiem_tai_lieu(chu + '\nMở Syncthing xem đồng bộ.\n', m)))
        self.assertTrue(any('giao diện cũ' in x for x in kiem_tai_lieu(chu + '\nBấm Đăng xuất ở thẻ Máy này.\n', m)))
        self.assertTrue(any('tường lửa' in x for x in kiem_tai_lieu(re.sub(r'.*tường lửa.*\n', '', chu), m)))
        self.assertTrue(any('5 bước' in x for x in kiem_tai_lieu(chu.replace('\n5. ', '\n'), m)))


if __name__ == '__main__':
    unittest.main()
