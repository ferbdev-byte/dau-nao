# -*- coding: utf-8 -*-
"""B149, B194: master của repo website đổi thì máy chủ tạo bản dựng production qua Vercel API (token), 3 phút sau xem trạng thái,
ERROR/BLOCKED thì báo hộp thư bàn. Token là khoá bí mật: kiểm thử dùng token giả và kiểm rằng nó không lọt vào lý do hay thư.

Chạy: python van-phong/test_server.py test_b149_vercel_dung"""
from khung import *  # noqa: F401,F403
import subprocess  # noqa: E402
from unittest import mock  # noqa: E402

vd = mc.vercel_dung
TOKEN_GIA = 'tok-gia-khong-that-123'
CAU_HINH = {'vercel_team': 'team_GIA', 'vercel_project': 'prj_GIA', 'ban_bao_web': 'Cuong'}


def _conf(tep):
    return lambda k, _=None, mac=None: dict(CAU_HINH, vercel_token_tep=tep).get(k, mac)


class _TraLoi(io.BytesIO):
    def __init__(self, d):
        super().__init__(json.dumps(d).encode('utf-8'))

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class GoiApi(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(dir=TMP)
        self.tep = os.path.join(self.d, 'token.txt')
        p = mock.patch.object(vd, 'conf', side_effect=_conf(self.tep))
        p.start()
        self.addCleanup(p.stop)

    def ghi(self, s=TOKEN_GIA + '\n'):
        with open(self.tep, 'w', encoding='utf-8') as f:
            f.write(s)

    def test_thieu_tep_thi_neu_ly_do(self):
        d, loi = vd.goi_api('GET', '/v13/deployments/x')
        self.assertIsNone(d)
        self.assertIn('không thấy tệp token Vercel', loi)

    def test_tep_trong(self):
        self.ghi('  \n')
        self.assertIn('đang trống', vd.goi_api('GET', '/x')[1])

    def test_tao_ban_dung_than_va_token(self):
        self.ghi()
        with mock.patch.object(vd, 'org_repo', return_value=('chu-gia', 'web-gia')), \
                mock.patch.object(vd.urllib.request, 'urlopen', return_value=_TraLoi({'id': 'dpl_1'})) as m:
            self.assertEqual(vd.tao_ban('repo', 'abc123'), ('dpl_1', ''))
        req = m.call_args[0][0]
        self.assertEqual((req.get_method(), req.full_url), ('POST', 'https://api.vercel.com/v13/deployments?teamId=team_GIA'))
        self.assertEqual(req.get_header('Authorization'), 'Bearer ' + TOKEN_GIA)
        than = json.loads(req.data)
        self.assertEqual((than['project'], than['target']), ('prj_GIA', 'production'))
        self.assertEqual(than['gitSource'], {'type': 'github', 'org': 'chu-gia', 'repo': 'web-gia', 'ref': 'master', 'sha': 'abc123'})

    def test_loi_http_neu_ly_do_khong_lo_token(self):
        self.ghi()
        loi_http = urllib.error.HTTPError('u', 403, 'Forbidden', {}, io.BytesIO(b'{"error":{"message":"Not authorized"}}'))
        with mock.patch.object(vd.urllib.request, 'urlopen', side_effect=loi_http):
            self.assertEqual(vd.goi_api('GET', '/x')[1], 'Vercel trả mã 403: Not authorized')
        with mock.patch.object(vd.urllib.request, 'urlopen', side_effect=OSError(TOKEN_GIA)):
            self.assertNotIn(TOKEN_GIA, vd.goi_api('GET', '/x')[1])

    def test_da_co_ban(self):
        self.ghi()
        ds = {'deployments': [{'state': 'BLOCKED', 'meta': {'githubCommitSha': 'a'}},
                              {'state': 'READY', 'meta': {'githubCommitSha': 'b'}}]}
        with mock.patch.object(vd.urllib.request, 'urlopen', side_effect=lambda *a, **k: _TraLoi(ds)) as m:
            self.assertFalse(vd.da_co_ban('a'))   # chỉ có bản bị chặn: dựng lại
            self.assertTrue(vd.da_co_ban('b'))
            self.assertFalse(vd.da_co_ban('c'))
        self.assertIn('projectId=prj_GIA&target=production', m.call_args[0][0].full_url)

    def test_trang_thai(self):
        self.ghi()
        with mock.patch.object(vd.urllib.request, 'urlopen', return_value=_TraLoi({'readyState': 'ERROR', 'errorMessage': 'Build failed'})):
            self.assertEqual(vd.vd_trang_thai('dpl_1'), ('ERROR', 'Build failed'))


class Git(unittest.TestCase):
    def test_dau_master_va_org_repo_that(self):
        d = tempfile.mkdtemp(dir=TMP)
        goc, lam = os.path.join(d, 'goc.git'), os.path.join(d, 'lam')
        g = lambda *a, cwd=d: subprocess.run(['git'] + list(a), cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()  # noqa: E731
        g('init', '-q', '--bare', goc)
        g('clone', '-q', goc, lam)
        g('-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '--allow-empty', '-m', 'a', cwd=lam)
        g('push', '-q', 'origin', 'HEAD:refs/heads/master', cwd=lam)
        self.assertEqual(vd.dau_master(lam), g('rev-parse', 'HEAD', cwd=lam))
        self.assertIsNone(vd.org_repo(lam))
        g('remote', 'set-url', 'origin', 'https://github.com/chu-gia/web.gia.git', cwd=lam)
        self.assertEqual(vd.org_repo(lam), ('chu-gia', 'web.gia'))


class Xet(unittest.TestCase):
    def setUp(self):
        self.kho = tempfile.mkdtemp(dir=TMP)
        self.hop = os.path.join(self.kho, 'Nhan-vien', 'Cuong', '_hop-thu', 'canh-bao-seo')
        vd.VD['dau'] = 'sha-cu'
        self.tt = ('READY', '')
        p = [mock.patch.object(vd, 'vd_trang_thai', side_effect=lambda ma: self.tt),
             mock.patch.object(vd, 'tao_ban', return_value=('dpl_1', '')),
             mock.patch.object(vd, 'da_co_ban', return_value=False),
             mock.patch.object(vd, 'dau_master', return_value='sha-moi-1234567')]
        for x in p:
            x.start()
            self.addCleanup(x.stop)
        self.addCleanup(vd.VD.update, dau=None)

    def thu(self):
        return [vd.gat.doc_chu(os.path.join(self.hop, f), ma_hoa="utf-8")[0] for f in os.listdir(self.hop)] if os.path.isdir(self.hop) else []

    def test_bi_chan_thi_bao_kem_ly_do(self):
        self.tt = ('BLOCKED', 'Deployment was blocked')
        self.assertEqual(vd.xet('repo', self.kho, cho=0), 'hong')
        vd.tao_ban.assert_called_once_with('repo', 'sha-moi-1234567')
        (t,) = self.thu()
        self.assertIn('BLOCKED: Deployment was blocked', t)
        self.assertIn('sha-moi-', t)

    def test_loi_dung_thi_bao(self):
        self.tt = ('ERROR', '')
        self.assertEqual(vd.xet('repo', self.kho, cho=0), 'hong')
        self.assertIn('ERROR', self.thu()[0])

    def test_dung_xong_thi_khong_bao(self):
        self.assertEqual(vd.xet('repo', self.kho, cho=0), 'da-goi')
        self.assertEqual(self.thu(), [])

    def test_dung_lau_roi_loi_van_bao(self):
        """B231: Vercel còn đang dựng ở lần xem đầu, lỗi ở lần sau: vẫn phải báo (trước chỉ xem một lần rồi im)."""
        vd.vd_trang_thai.side_effect = [('BUILDING', ''), ('', ''), ('ERROR', 'Build failed')]
        self.assertEqual(vd.xet('repo', self.kho, cho=0), 'hong')
        self.assertIn('ERROR: Build failed', self.thu()[0])

    def test_dung_mai_khong_xong_thi_bao(self):
        """B231: quá số lần xem mà bản dựng chưa xong hay không đọc được trạng thái: báo, không coi là đã lên."""
        for tt in ('BUILDING', ''):
            self.kho = tempfile.mkdtemp(dir=TMP)            # mỗi vòng một kho: hai thư cùng giây trùng tên tệp
            self.hop = os.path.join(self.kho, 'Nhan-vien', 'Cuong', '_hop-thu', 'canh-bao-seo')
            vd.VD['dau'] = 'sha-cu'
            vd.vd_trang_thai.side_effect = lambda ma, tt=tt: (tt, '')
            self.assertEqual(vd.xet('repo', self.kho, cho=0), 'chua-xong')
            self.assertIn('chưa xong', self.thu()[0])

    def test_dau_khong_doi_thi_khong_goi(self):
        vd.VD['dau'] = 'sha-moi-1234567'
        self.assertEqual(vd.xet('repo', self.kho, cho=0), '')
        vd.tao_ban.assert_not_called()

    def test_da_co_ban_thi_bo_qua(self):
        vd.VD['dau'] = None   # máy chủ mới chạy, commit đầu đã READY
        vd.da_co_ban.return_value = True
        self.assertEqual(vd.xet('repo', self.kho, cho=0), 'bo-qua')
        vd.tao_ban.assert_not_called()

    def test_thieu_tep_token_thi_bao(self):
        vd.tao_ban.return_value = ('', 'không thấy tệp token Vercel X')
        self.assertEqual(vd.xet('repo', self.kho, cho=0), 'loi-tao')
        (t,) = self.thu()
        self.assertIn('không thấy tệp token Vercel X', t)
        self.assertNotIn(TOKEN_GIA, t)


if __name__ == '__main__':
    unittest.main()
