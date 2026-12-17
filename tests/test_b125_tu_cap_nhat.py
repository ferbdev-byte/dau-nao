"""B125: vòng tự cập nhật của máy host. Bài hỏng sẵn ở bản đang chạy (trượt theo ngày) không chặn cập nhật mãi; bản vừa hỏng kiểm
không bị kiểm lại mỗi lượt; mỗi lượt một dòng vào Nhat-ky\\cap-nhat.jsonl; vòng xem main mỗi 5 phút."""
import json
import os
import subprocess
import tempfile

from khung import *  # noqa: F401,F403

import test_tu_phat_hanh as tph

CN = mc.cap_nhat
HONG = b'FAIL: test_a (test_x.Lop.test_a)\nERROR: test_b (test_y.Lop.test_b)\n'


def so_luot():
    p = os.path.join(srv.LOG_DIR, CN.SO_LUOT)
    if not os.path.exists(p):
        return []
    with open(p, encoding='utf-8') as f:
        return [json.loads(x) for x in f if x.strip()]


class KiemBanCu(unittest.TestCase):
    def setUp(self):
        tph.don_nhat_ky()
        self.addCleanup(tph.don_nhat_ky)
        p = os.path.join(srv.LOG_DIR, CN.SO_LUOT)
        self.addCleanup(lambda: os.path.exists(p) and os.remove(p))
        self.addCleanup(CN._HONG.clear)
        CN._HONG.clear()
        self.addCleanup(setattr, CN, 'hong_san', CN.hong_san)

    def test_bai_hong_san_o_ban_dang_chay_thi_van_cap_nhat(self):
        calls = tph.git_gia(self, head=tph.SHA)
        tph.kiem_gia(self, ma_thoat=(0, 0, 1), ra=HONG)
        hoi = []
        CN.hong_san = lambda cu, bai: hoi.append((cu, list(bai))) or {'test_x.Lop.test_a', 'test_y.Lop.test_b', 'test_z.Lop.khac'}
        r = srv.update_apply()
        self.assertIn('msg', r)
        self.assertEqual(hoi, [(tph.SHA, ['test_x.Lop.test_a', 'test_y.Lop.test_b'])])
        self.assertFalse([c for c in calls if c[0] == 'reset'])
        self.assertIsNone(CN.doc_dau_kiem())                    # chưa qua đủ bộ kiểm: không có dấu kiểm đạt, không tự phát hành Bàn Việc
        self.assertEqual(CN._HONG, {})

    def test_bai_moi_hong_thi_quay_ve_va_nho_ban_hong(self):
        calls = tph.git_gia(self, head=tph.SHA)
        tph.kiem_gia(self, ma_thoat=(0, 0, 1), ra=HONG)
        CN.hong_san = lambda cu, bai: {'test_x.Lop.test_a'}       # test_y mới hỏng ở bản mới
        r = srv.update_apply()
        self.assertIn('error', r)
        self.assertEqual(r['bai'], ['test_x.Lop.test_a', 'test_y.Lop.test_b'])
        self.assertIn(('reset', '--hard', tph.SHA), calls)
        self.assertEqual(CN._HONG['moi'], tph.SHA[:7])

    def test_hong_buoc_khac_thi_khong_xet_ban_cu(self):
        tph.git_gia(self, head=tph.SHA)
        tph.kiem_gia(self, ma_thoat=(0, 1, 0), ra=HONG)
        CN.hong_san = lambda cu, bai: self.fail('bản dựng hỏng thì không chạy lại bài ở bản cũ')
        self.assertIn('error', srv.update_apply())


class LuotVong(unittest.TestCase):
    def setUp(self):
        p = os.path.join(srv.LOG_DIR, CN.SO_LUOT)
        if os.path.exists(p):
            os.remove(p)
        self.addCleanup(lambda: os.path.exists(p) and os.remove(p))
        self.addCleanup(CN._HONG.clear)
        CN._HONG.clear()

    def tick(self, **u):
        goi = []
        x = dict({'ok': True, 'branch': 'main', 'head': 'abc1234', 'moi': 'def5678', 'behind': 1, 'dirty': False, 'merged': False, 'tai': True}, **u)
        cu = {k: getattr(CN, k) for k in ('update_check', 've_main', 'update_apply', 'AUTO_UPDATE')}
        self.addCleanup(lambda: [setattr(CN, k, v) for k, v in cu.items()])
        CN.update_check = lambda fetch=True: x
        CN.ve_main = lambda y: y
        CN.update_apply = lambda auto=False: goi.append(auto) or {'error': 'Bản mới không qua được kiểm tra.', 'bai': ['test_x.Lop.test_a']}
        CN.AUTO_UPDATE = True
        CN.update_tick(phat_hanh=False)
        return goi

    def test_moi_luot_mot_dong_ro_ly_do(self):
        self.assertEqual(self.tick(), [True])
        self.assertEqual([(d['kq'], d['head'], d['moi']) for d in so_luot()], [('bat-dau', 'abc1234', 'def5678'), ('khong-cap-nhat', 'abc1234', 'def5678')])
        self.assertEqual(so_luot()[-1]['bai'], ['test_x.Lop.test_a'])
        self.tick(behind=0)
        self.assertEqual((so_luot()[-1]['kq'], so_luot()[-1]['ly']), ('khong-can', 'đang ở bản mới nhất'))
        self.assertEqual(self.tick(dirty=True), [])
        self.assertIn('chưa lưu vào git', so_luot()[-1]['ly'])
        self.tick(behind=0, tai=False)
        self.assertIn('không tải được main', so_luot()[-1]['ly'])

    def test_ban_vua_hong_khong_kiem_lai_moi_luot(self):
        CN._HONG.update(moi='def5678', luc=time.time())
        self.assertEqual(self.tick(), [])
        self.assertEqual(so_luot()[-1]['kq'], 'cho-thu-lai')
        self.assertEqual(self.tick(moi='9999999'), [True])          # main có bản mới hơn: kiểm ngay
        CN._HONG.update(moi='def5678', luc=time.time() - CN.THU_LAI_HONG - 1)
        self.assertEqual(self.tick(), [True])                       # quá hạn chờ: kiểm lại (bài chập chờn)

    def test_vong_nam_phut_mot_luot(self):
        self.assertLessEqual(CN.CHO_LUOT, 300)
        self.assertEqual(CN.CHO_LUOT * CN.PHAT_HANH_MOI, 1800)       # tự phát hành Bàn Việc vẫn 30 phút một lần


class HongSanThat(unittest.TestCase):
    """hong_san chạy thật: kho git tạm có một bài hỏng, một bài đạt; cây tạm của bản cũ dọn sạch sau khi chạy."""

    def test_chay_lai_bai_o_cay_tam_cua_ban_cu(self):
        goc = tempfile.mkdtemp(dir=TMP)
        g = ['git', '-C', goc, '-c', 'user.name=t', '-c', 'user.email=t@vi-du.test']
        subprocess.run(g[:3] + ['init', '-q'], check=True)
        viet(os.path.join(goc, 'tests', 'test_x.py'), 'import unittest\nclass Lop(unittest.TestCase):\n'
             '    def test_hong(self):\n        self.assertEqual(1, 2)\n    def test_dat(self):\n        pass\n')
        subprocess.run(g + ['add', '-A'], check=True)
        subprocess.run(g + ['commit', '-q', '-m', 'mau'], check=True)
        sha = subprocess.run(g + ['rev-parse', 'HEAD'], capture_output=True, check=True).stdout.decode().strip()
        self.addCleanup(setattr, CN, 'REPO', CN.REPO)
        CN.REPO = goc
        self.assertEqual(CN.hong_san(sha, ['test_x.Lop.test_hong', 'test_x.Lop.test_dat']), {'test_x.Lop.test_hong'})
        ds = subprocess.run(g + ['worktree', 'list', '--porcelain'], capture_output=True, check=True).stdout.decode()
        self.assertEqual(ds.count('worktree '), 1)                  # cây tạm đã gỡ
        self.assertFalse(os.path.exists(os.path.join(tempfile.gettempdir(), 'kiem-ban-cu-%d' % os.getpid())))
        self.assertEqual(CN.hong_san('0' * 40, ['test_x.Lop.test_hong']), set())    # bản cũ không lấy ra được: coi như không hỏng


if __name__ == '__main__':
    unittest.main()
