# -*- coding: utf-8 -*-
"""B48: đưa Bàn Việc mới tới bàn. Script tường lửa cho kênh bàn (chỉ chuẩn bị, không chạy) và tệp cài bản đang thử không lẫn tệp cài bản đang phát."""
from khung import *  # noqa: F401,F403


class MoCongBan(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(GOC, 'cong-cu', 'mo-cong-ban.ps1'), 'rb') as f:
            b = f.read()
        self.assertTrue(b.startswith(b'\xef\xbb\xbf'), 'PowerShell 5.1 cần BOM để đọc đúng tiếng Việt trong lời chú')
        self.s = b.decode('utf-8-sig')

    def test_cong_mac_dinh_va_chi_mang_con(self):
        self.assertIn('[int]$Cong = %d' % mien.KENH_CONG, self.s)       # trùng cổng kênh bàn (B44: 8770, ngoài 8766-8768 của Bàn Việc trên máy)
        for c in ('8765', '8766'):
            self.assertRegex(self.s, r'if \(\$Cong -eq %s\) \{[^}]*exit 1 \}' % c)
        luat = [l for l in self.s.splitlines() if l.startswith('New-NetFirewallRule')]
        self.assertEqual(len(luat), 2)
        for l in luat:
            self.assertIn('-Direction Inbound', l)
            self.assertIn('-RemoteAddress LocalSubnet', l)
            self.assertIn('-LocalPort $Cong', l)
        self.assertIn("@('Private')", self.s)                           # Public chỉ khi chủ thêm -ChoCaPublic
        self.assertNotIn('Set-NetConnectionProfile', self.s)            # không đổi loại mạng của máy


class TepCaiBanThu(unittest.TestCase):
    def test_ten_tep_cai_ban_thu_tach_rieng(self):
        sp = importlib.util.spec_from_file_location('phat_hanh_b48', os.path.join(GOC, 'cong-cu', 'phat-hanh.py'))
        ph = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(ph)
        self.assertNotEqual(ph.TEN_TEP_CAI_THU, ph.TEN_TEP_CAI)
        self.assertEqual(os.path.basename(mc.phat_hanh.TEP_CAI_THU), ph.TEN_TEP_CAI_THU)
        self.assertEqual(mc.tai_ban_viec.TEN_THU, ph.TEN_TEP_CAI_THU)
        self.assertNotEqual(mc.phat_hanh.SO_TEP_CAI_THU, mc.phat_hanh.SO_TEP_CAI)


if __name__ == '__main__':
    unittest.main()
