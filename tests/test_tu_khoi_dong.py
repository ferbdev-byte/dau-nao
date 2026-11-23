# -*- coding: utf-8 -*-
"""Trung tâm tự chạy cùng Windows không cần đăng nhập (cong-cu/tu-khoi-dong.py): tác vụ khởi động cùng Windows và lặp mỗi 5 phút, quyền thường,
không chạy chồng, không giới hạn giờ chạy; mật khẩu Windows chỉ do schtasks hỏi trong cửa sổ, không nằm trong tệp hay dòng lệnh; mỗi lần chạy
bật Syncthing khi chưa chạy rồi chạy lính canh. Máy chủ chạy nền (phiên 0) thì nút mở thư mục báo đường dẫn thay vì mở cửa sổ không ai thấy.
Không đăng ký tác vụ thật, không bật Syncthing thật.
Chạy riêng: python van-phong/test_server.py test_tu_khoi_dong"""
import xml.etree.ElementTree as ET

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-dun và hàm dùng chung)

_sp = importlib.util.spec_from_file_location('tu_khoi_dong', os.path.join(GOC, 'cong-cu', 'tu-khoi-dong.py'))
tkd = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(tkd)
NS = '{http://schemas.microsoft.com/windows/2004/02/mit/task}'


def cay(x):
    return ET.fromstring(x.split('?>', 1)[1])


def tim(g, d):
    return g.find('./' + '/'.join(NS + p for p in d.split('/')))


class TuKhoiDong(unittest.TestCase):
    def test_tac_vu_chay_khi_khoi_dong_va_moi_5_phut_quyen_thuong_khong_chua_mat_khau(self):
        g = cay(tkd.xml('MAY\\Admin', r'C:\Python\pythonw.exe', r'C:\Kho\_DAU-NAO\cong-cu\tu-khoi-dong.py'))
        self.assertEqual(tim(g, 'Triggers/BootTrigger/Enabled').text, 'true')
        self.assertEqual(tim(g, 'Triggers/TimeTrigger/Repetition/Interval').text, 'PT5M')
        self.assertEqual(tim(g, 'Principals/Principal/UserId').text, 'MAY\\Admin')
        self.assertEqual(tim(g, 'Principals/Principal/LogonType').text, 'Password')          # chạy dù chưa ai đăng nhập
        self.assertEqual(tim(g, 'Principals/Principal/RunLevel').text, 'LeastPrivilege')      # không nâng quyền
        self.assertEqual(tim(g, 'Settings/MultipleInstancesPolicy').text, 'IgnoreNew')
        self.assertEqual(tim(g, 'Settings/ExecutionTimeLimit').text, 'PT0S')
        self.assertEqual(tim(g, 'Settings/DisallowStartIfOnBatteries').text, 'false')
        self.assertEqual(len(tim(g, 'Actions')), 1)
        self.assertEqual(tim(g, 'Actions/Exec/Command').text, r'C:\Python\pythonw.exe')
        self.assertEqual(tim(g, 'Actions/Exec/Arguments').text, r'"C:\Kho\_DAU-NAO\cong-cu\tu-khoi-dong.py" chay')
        self.assertEqual(tim(g, 'Actions/Exec/WorkingDirectory').text, os.path.dirname(tkd.CANH_GAC))
        self.assertEqual([e.tag for e in g.iter() if e.tag.endswith('Password')], [])        # không có thẻ mật khẩu nào trong định nghĩa
        self.assertTrue(os.path.isfile(tkd.CANH_GAC))

    def test_ten_co_ky_tu_dac_biet_van_ra_xml_dung(self):
        g = cay(tkd.xml('A&B\\<x>', 'p"w.exe', r'C:\a&b\tu-khoi-dong.py'))
        self.assertEqual(tim(g, 'Principals/Principal/UserId').text, 'A&B\\<x>')
        self.assertEqual(tim(g, 'Actions/Exec/Arguments').text, r'"C:\a&b\tu-khoi-dong.py" chay')

    def test_mat_khau_chi_do_schtasks_hoi_trong_cua_so(self):
        l = tkd.lenh_cai(r'C:\t\tac-vu.xml', 'MAY\\Admin')
        self.assertEqual(l[l.index('/RP') + 1], '*')            # schtasks hỏi, chữ không hiện; không truyền mật khẩu qua dòng lệnh
        self.assertEqual(l[l.index('/RU') + 1], 'MAY\\Admin')
        self.assertNotIn('/RL', l)                              # mức quyền lấy từ định nghĩa: LeastPrivilege
        self.assertEqual(l[l.index('/TN') + 1], 'Bao Long\\Trung tam')

    def test_moi_lan_chay_bat_syncthing_khi_chua_chay_roi_chay_linh_canh(self):
        cu = (tkd.stctl, os.getcwd())
        self.addCleanup(lambda: (setattr(tkd, 'stctl', cu[0]), os.chdir(cu[1])))
        for co_st, dang_chay, mong in (('X:\\stctl.exe', False, [['X:\\stctl.exe', '--start']]), ('X:\\stctl.exe', True, []), ('', False, [])):
            bat, canh = [], []
            tkd.stctl = lambda: co_st
            tkd.chay(bat=lambda l, **kw: bat.append(l), co=lambda: dang_chay, canh_gac=lambda: canh.append(os.getcwd()))
            self.assertEqual(bat, mong)
            self.assertEqual(canh, [os.path.dirname(tkd.CANH_GAC)])      # lính canh luôn chạy, trong thư mục van-phong


class MoThuMucKhiChayNen(unittest.TestCase):
    def setUp(self):
        self.mo = []
        self.cu = (srv.phien_nen, getattr(os, 'startfile', None))
        os.startfile = self.mo.append
        self.addCleanup(self.tra)

    def tra(self):
        srv.phien_nen = self.cu[0]
        if self.cu[1] is None:
            del os.startfile
        else:
            os.startfile = self.cu[1]

    def test_chay_nen_thi_bao_duong_dan_khong_mo_cua_so(self):
        srv.phien_nen = lambda: True
        kq = post('/api/act', {'do': 'open', 'target': 'kho'})[1]
        self.assertEqual(self.mo, [])
        self.assertIn('File Explorer', kq['msg'])
        self.assertIn(srv.KHO, kq['msg'])
        srv.phien_nen = lambda: False
        kq = post('/api/act', {'do': 'open', 'target': 'kho'})[1]
        self.assertEqual(self.mo, [srv.KHO])
        self.assertTrue(kq['msg'].startswith('Đã mở '))

    def test_phien_nen_tren_may_nay_khong_loi(self):
        self.assertIn(self.cu[0](), (True, False))


if __name__ == '__main__':
    unittest.main()
