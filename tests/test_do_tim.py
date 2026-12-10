# -*- coding: utf-8 -*-
"""Công cụ đo chất lượng ô tìm trước và sau khi học (cong-cu/do-tim.py, B72): bộ câu mẫu trên kho giả, và nhật ký tìm thật của máy chủ.
Chạy riêng: python van-phong/test_server.py test_do_tim"""
import hashlib
import subprocess

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu import hoc_tim

CONG_CU_DO = os.path.join(GOC, 'cong-cu', 'do-tim.py')


def _do(*tham):
    return subprocess.run([sys.executable, CONG_CU_DO] + list(tham), capture_output=True, timeout=240, env=dict(os.environ, PYTHONIOENCODING='utf-8'))


def _dong(ra):
    with open(ra, encoding='utf-8') as f:
        return [json.loads(x) for x in f if x.strip()]


def _bam(p):
    with open(p, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


class DoTimHoc(unittest.TestCase):
    def test_bo_mau_do_truoc_va_sau_khi_hoc(self):
        tam = tempfile.mkdtemp(prefix='do-tim-bai-')
        ra = os.path.join(tam, 'do-tim.jsonl')
        try:
            p = _do('--n', '150', '--ra', ra)
            self.assertEqual(p.returncode, 0, p.stderr.decode('utf-8', 'replace')[-2000:])
            kq = _dong(ra)[0]
            self.assertEqual((kq['nguon'], kq['n']), ('mau', 150))
            for luc in ('truoc', 'sau'):
                for k in ('so', 'recall8', 'mrr', 'khong_ra'):
                    self.assertIn(k, kq[luc])
            self.assertGreater(kq['cap_dang_dung'], 0)                              # các phiên dạy mẫu đủ ngưỡng: máy có từ cùng nghĩa để dùng
            self.assertLess(kq['sau']['khong_ra'], kq['truoc']['khong_ra'])         # cách gọi riêng trước không ra, học xong thì ra
            self.assertGreaterEqual(kq['sau']['recall8'], kq['truoc']['recall8'])
            self.assertGreaterEqual(kq['sau']['mrr'], kq['truoc']['mrr'])
            chung = kq['nhom']['chung']                                             # bộ câu thường (B41): học không được làm kém đi
            self.assertGreaterEqual(chung['sau']['recall8'], chung['truoc']['recall8'])
            self.assertGreaterEqual(chung['sau']['mrr'], chung['truoc']['mrr'])
            self.assertEqual(_do('--n', '150', '--ra', ra).returncode, 0)           # lần đo sau nối thêm một dòng: so được theo thời gian
            self.assertEqual(len(_dong(ra)), 2)
        finally:
            shutil.rmtree(tam, ignore_errors=True)

    def test_nhat_ky_that_chia_theo_thoi_gian_va_khong_dung_tep_goc(self):
        tam = tempfile.mkdtemp(prefix='do-tim-nk-')
        kho, db, nk, ra = os.path.join(tam, 'Kho'), os.path.join(tam, 'muc-luc.db'), os.path.join(tam, 'muc-luc.db-hoc'), os.path.join(tam, 'kq.jsonl')
        try:
            for ten in ('Hợp đồng mua bán Tuấn Phát.txt', 'Báo giá nhôm Hoà Phú.txt', 'Phiếu cân Thành Đạt.txt'):
                viet(os.path.join(kho, 'Luu-tru', 'Chung', ten), 'Nội dung ' + ten)
            tai_lieu.quet(kho, db)
            dich = tai_lieu.tim(db, 'hợp đồng mua bán tuấn phát')[0][0]['id']
            gio = [time.time() - 86400]
            so = hoc_tim.So(nk, dong_ho=lambda: gio[0])
            for ban in ('NhanvienD', 'NhanvienE', 'NhanvienD'):      # phần đầu nhật ký: ba lần gõ "hdmb" không ra rồi gõ "hợp đồng" và lấy
                so.ghi(ban, 'ban', 'hdmb', 'khong-ra', [])
                gio[0] += 20
                so.ghi(ban, 'ban', 'hợp đồng', 'du-tu', [dich])
                so.lay(ban, dich)
                gio[0] += 900
            so.ghi('Sơn', 'ban', 'phiếu cân', 'du-tu', [])
            for ban in ('NhanvienE', 'Sơn', 'Trang'):    # phần sau: có người gõ "hdmb" và lấy đúng hợp đồng đó
                gio[0] += 900
                so.ghi(ban, 'ban', 'hdmb', 'dong-nghia', [dich])
                so.lay(ban, dich)
            truoc = (_bam(db), _bam(nk))
            p = _do('--nhat-ky', nk, '--db', db, '--ra', ra)
            self.assertEqual(p.returncode, 0, p.stderr.decode('utf-8', 'replace')[-2000:])
            kq = _dong(ra)[0]
            self.assertEqual(kq['nguon'], 'nhat-ky')
            self.assertEqual((kq['dong_hoc'], kq['truoc']['co_dich']), (7, 3))      # 70% đầu để học, 30% sau để thử
            self.assertEqual((kq['truoc']['recall8'], kq['sau']['recall8']), (0.0, 1.0))
            self.assertEqual((_bam(db), _bam(nk)), truoc)                           # chỉ đọc: sổ mục lục và nhật ký gốc không đổi một byte
            self.assertNotIn('hdmb', p.stdout.decode('utf-8', 'replace'))           # câu người dùng gõ không in ra, không ghi vào tệp kết quả
            self.assertNotIn('hdmb', open(ra, encoding='utf-8').read())
            self.assertNotEqual(_do('--nhat-ky', nk).returncode, 0)                 # thiếu --db: không đoán
        finally:
            shutil.rmtree(tam, ignore_errors=True)
