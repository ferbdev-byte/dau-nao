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
        x = {'loai': ['cong-no', 'hoa-don'], 'nguoi': ['NhanvienD', 'Nhân viên E']}
        self.assertEqual(dx.cham(x, {'loai': 'hoa-don', 'chon': '', 'ds': ['Nhân viên E', 'NhanvienD']}),
                         {'loai': True, 'dau': True, 'trong': True, 'khong_biet': True, 'chon_sai': False})
        self.assertEqual(dx.cham(x, {'loai': 'ke-toan', 'chon': 'Cường', 'ds': ['Cường']}),
                         {'loai': False, 'dau': False, 'trong': False, 'khong_biet': False, 'chon_sai': True})
        k = {'loai': [], 'nguoi': []}                                  # câu không thuộc loại nào: máy nên hỏi lại, không chấm đúng người
        self.assertEqual(dx.cham(k, {'loai': '', 'chon': '', 'ds': ['NhanvienD']}), {'loai': True, 'dau': None, 'trong': None, 'khong_biet': True, 'chon_sai': False})
        self.assertTrue(dx.cham(k, {'loai': 'ke-toan', 'chon': 'Nhân viên E', 'ds': ['Nhân viên E']})['chon_sai'])

    def test_mot_cau_chay_qua_ham_cua_may_chu(self):
        r = dx.mot(self.sd, 'soạn hợp đồng cho Thép Tuấn Phát')
        self.assertEqual(r['loai'], 'hop-dong')
        self.assertIn('Nhân viên B', r['ds'])
