# -*- coding: utf-8 -*-
"""Gmail Drive ghi lần đầu: bàn chưa có Gmail theo bảng nhân sự thì Gmail công ty đầu tiên Bàn Việc kể trong chan-doan-drive.json thành Gmail
đăng ký của bàn (tai_khoan_google.gmail của ban-nay.json), không bao giờ bị thay; người điều hành xác nhận ở mục Cần để ý."""
import inspect
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from khung import *  # noqa: F401,F403,E402  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)


class GmailDriveBan(unittest.TestCase):

    def setUp(self):
        self.d = tempfile.mkdtemp(dir=TMP)
        self.addCleanup(shutil.rmtree, self.d, True)
        self.hop = os.path.join(self.d, 'Cuong', hop_thu.TEN)
        os.makedirs(self.hop)
        p = mock.patch.object(mc.ban, 'GDK_FILE', os.path.join(self.d, 'gmail-drive-ban.json'))
        p.start()
        self.addCleanup(p.stop)
        mc.ban.GDK['so'] = None
        self.addCleanup(mc.ban.GDK.__setitem__, 'so', None)

    def cd(self, *email):
        viet(os.path.join(self.hop, 'chan-doan-drive.json'),
             json.dumps({'v': 1, 'tai_khoan': [{'so': str(i), 'co_email': True, 'email_bls': e, 'khop': True} for i, e in enumerate(email)]}))

    def test_doc_chan_doan(self):
        g = hop_thu.gmail_drive
        self.assertEqual(g(self.hop), set())                                           # chưa có tệp
        self.cd('bls.vongoccuong@gmail.comz', 'BLS.Cuong@gmail.com', 'la@gmail.com', '')
        self.assertEqual(g(self.hop), set())                                           # ca bản 91 (thừa z), chữ hoa, không bls.: bỏ
        self.cd('bls.vongoccuong@gmail.com', '')
        self.assertEqual(g(self.hop), {'bls.vongoccuong@gmail.com'})
        viet(os.path.join(self.hop, 'chan-doan-drive.json'), '{"tai_khoan": [' + ' ' * 8000 + ']}')
        self.assertEqual(g(self.hop), set())                                           # quá 8000 byte
        viet(os.path.join(self.hop, 'chan-doan-drive.json'), '[1, 2')
        self.assertEqual(g(self.hop), set())                                           # hỏng

    def test_ghi_lan_dau_khong_thay(self):
        self.cd('bls.vongoccuong@gmail.com', 'bls.cuong@gmail.com')
        self.assertEqual(mc.ban.gdk_gmail('Cuong', self.hop, 100), '')                 # hai Gmail công ty cùng lúc: không đoán
        self.assertFalse(os.path.exists(mc.ban.GDK_FILE))
        self.cd('bls.vongoccuong@gmail.com')
        self.assertEqual(mc.ban.gdk_gmail('Cuong', self.hop, 100), 'bls.vongoccuong@gmail.com')
        with open(mc.ban.GDK_FILE, encoding='utf-8') as f:
            self.assertEqual(json.load(f), {'Cuong': {'gmail': 'bls.vongoccuong@gmail.com', 'luc': 100, 'xn': False}})
        self.cd('bls.cuong@gmail.com')                                                 # sau đó Drive đổi sang Gmail công ty khác
        self.assertEqual(mc.ban.gdk_gmail('Cuong', self.hop, 200), 'bls.vongoccuong@gmail.com')
        mc.ban.GDK['so'] = None                                                        # máy chủ khởi động lại: đọc lại sổ
        self.assertEqual(mc.ban.gdk_gmail('Cuong', self.hop, 300), 'bls.vongoccuong@gmail.com')

    def test_xac_nhan_tren_trang(self):
        self.cd('bls.vongoccuong@gmail.com')
        mc.ban.gdk_gmail('Cuong', self.hop, 100)
        w = mc.ban.gdk_can_de_y()
        self.assertEqual([(x['ma'], x['do'], x['nut']) for x in w], [('gdk-Cuong', {'do': 'gdk_ok', 'ban': 'Cuong'}, 'Xác nhận')])
        self.assertIn('bls.vongoccuong@gmail.com', w[0]['text'])
        self.assertIn('error', mc.web.act({'do': 'gdk_ok', 'ban': 'NhanvienD'}))            # chỉ bàn có trong sổ
        self.assertIn('error', mc.web.act({'do': 'gdk_ok', 'ban': ['Cuong']}))
        self.assertIn('msg', mc.web.act({'do': 'gdk_ok', 'ban': 'Cuong'}))
        self.assertEqual(mc.ban.gdk_can_de_y(), [])
        self.assertIn('error', mc.web.act({'do': 'gdk_ok', 'ban': 'Cuong'}))
        self.assertEqual(mc.ban.gdk_gmail('Cuong', self.hop, 200), 'bls.vongoccuong@gmail.com')

    def test_so_hong(self):
        viet(mc.ban.GDK_FILE, 'không phải JSON')
        self.assertEqual([x['ma'] for x in mc.ban.gdk_can_de_y()], ['gdk-so'])
        with self.assertRaises(ValueError):
            mc.ban.gdk_gmail('Cuong', self.hop, 100)

    def test_tt_ghi_chi_khi_bang_chua_co_gmail(self):
        """ban-nay.json: Gmail theo bảng nhân sự thắng; chưa có thì Gmail Drive ghi lần đầu, giữ họ tên của bảng nếu có."""
        src = inspect.getsource(mc.ban.tt_ghi)
        # B63: bàn phụ của cùng một người (cung_nguoi) lấy Gmail theo bàn chính (nguon); bàn thường nguon là chính nó
        self.assertRegex(src, r"if not tg\.get\('gmail'\):[^\n]*\n(.*\n){1,2}\s*gm = gmail_ngoai_le\(nguon\) or gdk_gmail\(nguon, os\.path\.join\(KHO, 'Nhan-vien', nguon, hop_thu\.TEN\), now\)")
        self.assertIn("nguon = cung.get(u['name'], u['name'])", src)
        self.assertLess(src.index("r['tai_khoan_google'] = {'ho_ten': g['ho_ten']"), src.index('gdk_gmail('))


if __name__ == '__main__':
    unittest.main()
