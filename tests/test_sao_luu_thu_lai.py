# -*- coding: utf-8 -*-
"""Phòng Sao Lưu thử lại trong đêm (B236): lượt tự động 22h hỏng thì cứ 2 giờ sau lượt hỏng gần nhất thử lại, tới 06:00 sáng hôm sau;
tới 06:00 vẫn hỏng thì lên Cần để ý mức cao, nói đã thử mấy lần và lỗi gì. Mục "chưa được sao lưu ở đâu cả" nêu thư mục cấp cao của kho.
Quy tắc thuần ở mien.sao_luu_dem; đồng hồ giả, sổ giả, không chạy rclone.
Chạy riêng: python van-phong/test_server.py test_sao_luu_thu_lai"""
import datetime
import tempfile

from khung import *  # noqa: F401,F403
from thienkhu.phong.thu_kho import ThuKho  # noqa: E402

GIO = (22, 0)


def L(ngay, gio, phut=0):
    return datetime.datetime(2026, 11, ngay, gio, phut).timestamp()


def lan(dich, bat, xong, dat, tu_dong=True, loai='mang'):
    return {'dich': dich, 'bat_dau': bat, 'ket_thuc': xong, 'dat': dat, 'ma': 0 if dat else 1, 'loai': '' if dat else loai, 'tu_dong': tu_dong}


class QuyTacThuLai(unittest.TestCase):
    def test_hong_luc_22h_thi_thu_lai_sau_hai_gio(self):
        so = [lan('cloud', L(21, 22), L(21, 22, 20), False)]
        self.assertFalse(mien.sao_luu_dem(so, GIO, L(21, 23))['thu_lai'])              # chưa đủ hai giờ
        d = mien.sao_luu_dem(so, GIO, L(22, 0, 21))
        self.assertEqual((d['thu_lai'], d['het'], d['lan'], [x['dich'] for x in d['hong']]), (True, False, 1, ['cloud']))

    def test_thu_lai_dat_thi_thoi(self):
        so = [lan('cloud', L(21, 22), L(21, 22, 20), False), lan('cloud', L(22, 0, 21), L(22, 0, 40), True)]
        self.assertEqual(mien.sao_luu_dem(so, GIO, L(22, 3)), {})
        self.assertEqual(mien.sao_luu_dem(so, GIO, L(22, 7)), {})

    def test_toi_6h_van_hong_thi_het(self):
        so = [lan('cloud', L(21, 22), L(21, 22, 20), False), lan('cloud', L(22, 0, 21), L(22, 0, 30), False),
              lan('cloud', L(22, 2, 31), L(22, 2, 40), False), lan('cloud', L(22, 4, 41), L(22, 4, 50), False)]
        d = mien.sao_luu_dem(so, GIO, L(22, 5, 30))
        self.assertEqual((d['thu_lai'], d['het']), (False, False))                      # chưa đủ hai giờ, chưa tới 06:00
        d = mien.sao_luu_dem(so, GIO, L(22, 6, 0))
        self.assertEqual((d['thu_lai'], d['het'], d['lan']), (False, True, 4))
        d = mien.sao_luu_dem(so, GIO, L(22, 7, 0))
        self.assertEqual((d['thu_lai'], d['het']), (False, True))                      # qua 06:00 không thử lại nữa
        self.assertEqual(mien.sao_luu_dem(so, GIO, L(22, 22, 1)), {})                  # đêm mới: tính lại từ đầu

    def test_chi_xet_noi_nhan_trong_lich_dem(self):
        so = [lan('cloud', L(21, 22), L(21, 22, 20), True), lan('ngoai', L(21, 23), L(21, 23, 5), False, tu_dong=False)]
        self.assertEqual(mien.sao_luu_dem(so, GIO, L(22, 2)), {})                      # ổ ngoài chép tay hỏng: không phải lượt đêm
        self.assertEqual(mien.sao_luu_dem([], GIO, L(22, 2)), {})

    def test_chep_tay_dat_trong_dem_cung_tinh(self):
        so = [lan('cloud', L(21, 22), L(21, 22, 20), False), lan('cloud', L(21, 23), L(21, 23, 10), True, tu_dong=False)]
        self.assertEqual(mien.sao_luu_dem(so, GIO, L(22, 1)), {})


class PhongThuLai(unittest.TestCase):
    def setUp(self):
        self.goc = tempfile.mkdtemp(dir=TMP)
        self.kho = os.path.join(self.goc, 'Kho')
        for d in ('Chung', 'Nhan-vien', '_DAU-NAO'):
            os.makedirs(os.path.join(self.kho, d))
        viet(os.path.join(self.kho, 'DIEU-LE.md'), 'x')
        self.bao = []
        self.tk = ThuKho(kho=self.kho, dich=lambda: (None, False, None), nhat_ky=os.path.join(self.goc, 'rclone', 'backup.log'), remote='saoluu',
                         bo_qua=[], chay=lambda lenh, het_gio: 0, bao=lambda loai, chu: self.bao.append(chu), nhan=lambda chu: None,
                         bao_loi=lambda: None, so=None, gio=GIO)
        self.tk.so['tu_dong'] = True

    def tt(self, running=False):
        return {'dich': {'cloud': {'lich': True}}, 'running': running}

    def test_hen_goi_thu_lai_mot_lan_khong_chong_luot(self):
        self.tk.so['lan'] = [lan('cloud', L(21, 22), L(21, 22, 20), False)]
        self.assertEqual(self.tk.hen(self.tt(), L(21, 23)), [])
        self.assertEqual(self.tk.hen(self.tt(running=True), L(22, 0, 21)), [])          # lượt khác đang chạy: không chồng
        self.assertEqual(self.tk.hen(self.tt(), L(22, 0, 22)), ['sao-luu-tu-dong'])
        self.assertEqual(self.tk.hen(self.tt(), L(22, 0, 23)), [])                      # chưa có kết quả: không gọi lại mỗi nhịp
        self.assertEqual(self.tk.hen({'dich': {'cloud': {'lich': False}}, 'running': False}, L(22, 2, 30)), [])   # tắt lịch: thôi

    def test_kiem_va_can_de_y_khi_toi_6h_van_hong(self):
        self.tk.so['lan'] = [lan('cloud', L(21, 22), L(21, 22, 20), False), lan('cloud', L(22, 0, 21), L(22, 0, 30), False),
                             lan('cloud', L(22, 2, 31), L(22, 2, 40), False), lan('cloud', L(22, 4, 41), L(22, 4, 50), False)]
        t = self.tk.kiem(None, L(22, 6, 1))
        self.assertEqual((t['dem']['lan'], t['dem']['het']), (4, True))
        b = dict(t, installed=True, cloud=True, ext=None, last=L(20, 22), dich={'cloud': {'nhan': 'Google Drive', 'hong_gan_nhat': True,
                 'chu_loi': 'Mất mạng hoặc không tới được Google lúc sao lưu', 'ok': L(20, 22), 'thu_dat': True, 'lich': True}}, tu_dong=True)
        W = {w['ma']: w for w in mien.can_de_y(dict(trang_goc(), backup=b), L(22, 6, 1), lambda x: 0, True, None)}
        w = W['sao-luu-dem-hong']
        self.assertEqual(w['muc'], mien.CAO)
        self.assertIn('4 lần', w['text'])
        self.assertIn('Mất mạng', w['text'])
        self.assertLess(len(w['text'].split('.')[0].split()), 20)
        self.assertNotIn('sao-luu-hong', W)                                            # không báo hai lần cùng một chuyện
        W = {w['ma'] for w in mien.can_de_y(dict(trang_goc(), backup=dict(b, running=True)), L(22, 6, 1), lambda x: 0, True, None)}
        self.assertNotIn('sao-luu-dem-hong', W)                                        # đang chép lại: chờ kết quả

    def test_chua_sao_luu_neu_thu_muc_cap_cao(self):
        t = self.tk.kiem(None, L(22, 9))
        self.assertEqual(t['thu_muc'], ['Chung', 'Nhan-vien', '_DAU-NAO'])
        W = {w['ma']: w for w in mien.can_de_y(dict(trang_goc(), backup=t), L(22, 9), lambda x: 0, True, None)}
        chu = W['chua-sao-luu']['text']
        self.assertIn('chưa được sao lưu ở đâu cả', chu)
        self.assertIn('Chung, Nhan-vien, _DAU-NAO', chu)
        self.assertNotIn('DIEU-LE', chu)                                               # chỉ tên thư mục, không tên tệp


if __name__ == '__main__':
    unittest.main()
