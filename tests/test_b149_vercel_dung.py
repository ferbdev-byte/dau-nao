# -*- coding: utf-8 -*-
"""B149: master của repo website đổi thì máy chủ gọi Deploy Hook Vercel, 3 phút sau xem trạng thái, hỏng thì báo hộp thư bàn.
URL của hook là khoá bí mật: kiểm thử dùng URL giả và kiểm rằng nó không lọt vào thư.

Chạy: python van-phong/test_server.py test_b149_vercel_dung"""
from khung import *  # noqa: F401,F403
import subprocess  # noqa: E402
from unittest import mock  # noqa: E402

vd = mc.vercel_dung
URL_GIA = 'https://api.vercel.com/v1/integrations/deploy/prj_GIA/khoa-gia-123'


class _TraLoi:
    status = 201

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class GoiHook(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(dir=TMP)
        self.tep = os.path.join(self.d, 'hook.txt')

    def test_thieu_tep_bo_qua_va_neu_ly_do(self):
        loi = vd.goi_hook(self.tep)
        self.assertIn('không thấy tệp Deploy Hook', loi)

    def test_post_dung_url_trong_tep(self):
        with open(self.tep, 'w', encoding='utf-8') as f:
            f.write(URL_GIA + '\n')
        with mock.patch.object(vd.urllib.request, 'urlopen', return_value=_TraLoi()) as m:
            self.assertEqual(vd.goi_hook(self.tep), '')
        req = m.call_args[0][0]
        self.assertEqual((req.get_method(), req.full_url), ('POST', URL_GIA))

    def test_loi_http_khong_lo_url(self):
        with open(self.tep, 'w', encoding='utf-8') as f:
            f.write(URL_GIA)
        loi_http = urllib.error.HTTPError(URL_GIA, 404, 'Not Found', {}, None)
        with mock.patch.object(vd.urllib.request, 'urlopen', side_effect=loi_http):
            loi = vd.goi_hook(self.tep)
        self.assertEqual(loi, 'Vercel trả mã 404')
        with mock.patch.object(vd.urllib.request, 'urlopen', side_effect=OSError(URL_GIA)):
            self.assertNotIn('khoa-gia', vd.goi_hook(self.tep))

    def test_chua_dat_khoa_cau_hinh(self):
        with mock.patch.object(vd, 'conf', return_value=''):
            self.assertIn('vercel_hook_tep', vd.goi_hook())

    def test_tep_khong_phai_https(self):
        with open(self.tep, 'w', encoding='utf-8') as f:
            f.write('http://127.0.0.1/x')
        self.assertIn('https', vd.goi_hook(self.tep))


class TrangThai(unittest.TestCase):
    def test_doc_trang_thai_vercel(self):
        r = subprocess.CompletedProcess([], 0, 'failure\tDeployment was blocked\n', '')
        with mock.patch.object(vd, '_chay', return_value=r) as m:
            self.assertEqual(vd.vd_trang_thai('repo', 'abc'), ('failure', 'Deployment was blocked'))
        self.assertIn('repos/{owner}/{repo}/commits/abc/status', m.call_args[0][0])

    def test_khong_doc_duoc(self):
        with mock.patch.object(vd, '_chay', return_value=subprocess.CompletedProcess([], 1, '', 'x')):
            self.assertEqual(vd.vd_trang_thai('repo', 'abc'), ('', ''))

    def test_dau_master_that_qua_ls_remote(self):
        d = tempfile.mkdtemp(dir=TMP)
        goc, lam = os.path.join(d, 'goc.git'), os.path.join(d, 'lam')
        g = lambda *a, cwd=d: subprocess.run(['git'] + list(a), cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()  # noqa: E731
        g('init', '-q', '--bare', goc)
        g('clone', '-q', goc, lam)
        g('-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '--allow-empty', '-m', 'a', cwd=lam)
        g('push', '-q', 'origin', 'HEAD:refs/heads/master', cwd=lam)
        self.assertEqual(vd.dau_master(lam), g('rev-parse', 'HEAD', cwd=lam))


class Xet(unittest.TestCase):
    def setUp(self):
        self.kho = tempfile.mkdtemp(dir=TMP)
        self.hop = os.path.join(self.kho, 'Nhan-vien', 'Cuong', '_hop-thu', 'canh-bao-seo')
        vd.VD['dau'] = 'sha-cu'
        self.tt = []
        p = [mock.patch.object(vd, 'vd_trang_thai', side_effect=lambda r, s: self.tt.pop(0)),
             mock.patch.object(vd, 'goi_hook', return_value=''),
             mock.patch.object(vd, 'dau_master', return_value='sha-moi-1234567')]
        for x in p:
            x.start()
            self.addCleanup(x.stop)
        self.addCleanup(vd.VD.update, dau=None)

    def thu(self):
        return [vd.gat.doc_chu(os.path.join(self.hop, f), ma_hoa="utf-8")[0] for f in os.listdir(self.hop)] if os.path.isdir(self.hop) else []

    def test_gop_moi_van_bi_chan_thi_bao(self):
        self.tt = [('failure', 'Deployment was blocked')]
        self.assertEqual(vd.xet('repo', self.kho, cho=0), 'hong')
        vd.goi_hook.assert_called_once_with()
        (t,) = self.thu()
        self.assertIn('Deployment was blocked', t)
        self.assertIn('sha-moi-', t)
        self.assertNotIn('khoa-gia', t)

    def test_gop_moi_dung_xong_thi_khong_bao(self):
        self.tt = [('success', 'Deployment has completed')]
        self.assertEqual(vd.xet('repo', self.kho, cho=0), 'da-goi')
        self.assertEqual(self.thu(), [])

    def test_dau_khong_doi_thi_khong_goi(self):
        vd.VD['dau'] = 'sha-moi-1234567'
        self.assertEqual(vd.xet('repo', self.kho, cho=0), '')
        vd.goi_hook.assert_not_called()

    def test_moi_chay_chi_goi_khi_dang_hong(self):
        vd.VD['dau'] = None
        self.tt = [('success', '')]
        self.assertEqual(vd.xet('repo', self.kho, cho=0), 'bo-qua')
        vd.goi_hook.assert_not_called()
        vd.VD['dau'] = None
        self.tt = [('error', ''), ('success', '')]
        self.assertEqual(vd.xet('repo', self.kho, cho=0), 'da-goi')

    def test_thieu_tep_hook_thi_bao(self):
        vd.goi_hook.return_value = 'không thấy tệp Deploy Hook X'
        self.assertEqual(vd.xet('repo', self.kho, cho=0), 'loi-hook')
        (t,) = self.thu()
        self.assertIn('chưa gọi được Deploy Hook', t)


if __name__ == '__main__':
    unittest.main()
