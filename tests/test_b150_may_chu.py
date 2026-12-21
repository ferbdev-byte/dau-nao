# -*- coding: utf-8 -*-
"""B150: ba mục nên sửa phía máy chủ từ review B91.

1. Phòng Marketing: lần vào ca đầu tiên sau khi người điều hành bật đội (hay sau khi đủ kỹ năng) vẫn ghi sự kiện;
   chỉ lần mở lại trợ lý ngay sau khi máy chủ lên mới không ghi.
2. vong._xoay: tệp nhật ký chính đang bị giữ thì không đụng tệp cũ (trước đây mỗi lần thử mất tệp cũ nhất).
(Mục 3, bài sổ mục lục hỏng chạy được trên Linux: test_b91_host.test_mo_so_hong_dong_ket_noi.)
Chạy: python van-phong/test_server.py test_b150_may_chu"""
from unittest import mock

from khung import *  # noqa: F401,F403
from thienkhu import vong


class B150Marketing(unittest.TestCase):
    def setUp(self):
        kn = tempfile.mkdtemp(prefix='b150-mk-', dir=TMP)
        viet(os.path.join(kn, 'copywriting', 'SKILL.md'), '---\nname: copywriting\n---\n')
        self.kn, self.doi = kn, {'bat': False, 'vai': [], 'nguoi': 'Doi-may-chu'}
        self.vai = [{'name': 'marketing', 'desc': '', 'skills': ['copywriting']}]
        self.ph = PhongMarketing([kn], doc_vai=lambda: self.vai, doi=lambda: self.doi)

    def _buoc(self, truoc, now, **doi):
        self.doi.update(doi)
        tt = self.ph.kiem(truoc, now)
        return tt, (self.ph.su_kien(truoc, tt, now) if truoc else [])

    def test_bat_doi_luc_dang_chay_roi_moi_vao_ca_van_ghi(self):
        t0, _ = self._buoc(None, 1.0)                         # máy chủ lên, đội tắt
        t1, sk1 = self._buoc(t0, 2.0, bat=True)               # người điều hành bật đội; trợ lý cần vài giây mới mở
        t2, sk2 = self._buoc(t1, 3.0, vai=['marketing'])
        self.assertEqual((sk1, sk2), ([], ['Trợ lý marketing vào ca']))

    def test_thieu_ky_nang_luc_len_roi_du_thi_vao_ca_van_ghi(self):
        self.vai[0]['skills'] = ['copywriting', 'emails']
        t0, _ = self._buoc(None, 1.0, bat=True)               # đội bật sẵn nhưng vai thiếu kỹ năng: trợ lý không mở được
        t1, _ = self._buoc(t0, 2.0)
        viet(os.path.join(self.kn, 'emails', 'SKILL.md'), 'x')
        t2, _ = self._buoc(t1, 3.0)
        t3, sk = self._buoc(t2, 4.0, vai=['marketing'])
        self.assertEqual(sk, ['Trợ lý marketing vào ca'])

    def test_mo_lai_sau_khi_may_chu_len_khong_ghi(self):
        t0, _ = self._buoc(None, 1.0, bat=True)
        t1, sk1 = self._buoc(t0, 2.0)
        t2, sk2 = self._buoc(t1, 3.0, vai=['marketing'])
        t3, sk3 = self._buoc(t2, 4.0, vai=[])
        t4, sk4 = self._buoc(t3, 5.0, vai=['marketing'])
        self.assertEqual((sk1, sk2, sk3, sk4), ([], [], ['Trợ lý marketing rời ca'], ['Trợ lý marketing vào ca']))


class B150XoayNhatKy(unittest.TestCase):
    def setUp(self):
        self.cu = (vong.LOG_TOI_DA, vong.LOG_GIU)
        vong.LOG_TOI_DA, vong.LOG_GIU = 10, 3
        self.d = tempfile.mkdtemp(prefix='b150-xoay-', dir=TMP)
        self.log = os.path.join(self.d, 'x.log')

    def tearDown(self):
        vong.LOG_TOI_DA, vong.LOG_GIU = self.cu

    def _doc(self):
        out = {}
        for f in sorted(os.listdir(self.d)):
            with open(os.path.join(self.d, f), encoding='utf-8') as g:
                out[f] = g.read()
        return out

    def test_tep_chinh_bi_giu_thi_khong_mat_tep_cu(self):
        for ten, chu in (('x.log', 'moi nhat ' * 5), ('x.log.1', 'cu 1'), ('x.log.2', 'cu 2')):
            viet(os.path.join(self.d, ten), chu)
        truoc, goc = self._doc(), os.replace

        def giu(a, b):            # giả lập Windows: tệp chính đang mở ở tiến trình khác thì không đổi tên được
            if os.path.normcase(a) == os.path.normcase(self.log):
                raise PermissionError(32, 'đang bị giữ', a)
            return goc(a, b)
        with mock.patch.object(vong.os, 'replace', giu):
            for _ in range(3):
                with self.assertRaises(OSError):
                    vong._xoay(self.log)
        self.assertEqual(self._doc(), truoc)
        vong._xoay(self.log)                                  # hết bị giữ: xoay bình thường, giữ đúng LOG_GIU tệp
        self.assertEqual(self._doc(), {'x.log.1': truoc['x.log'], 'x.log.2': 'cu 1'})

    def test_lan_xoay_do_dang_de_lai_tep_0_thi_lan_sau_don(self):
        for ten, chu in (('x.log', 'moi nhat ' * 5), ('x.log.0', 'do dang'), ('x.log.1', 'cu 1')):
            viet(os.path.join(self.d, ten), chu)
        vong._xoay(self.log)
        self.assertEqual(self._doc(), {'x.log.1': 'moi nhat ' * 5, 'x.log.2': 'do dang'})   # .0 không bị tệp chính ghi đè


if __name__ == '__main__':
    unittest.main()
