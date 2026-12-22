# -*- coding: utf-8 -*-
"""Chống sập, tự hồi phục trên máy host (cong-cu/chong-sap.py, B208): sao lưu nóng xoay 6 bản, bỏ qua nguồn toàn byte 0, trả tệp hỏng
về bản tốt và giữ bản hỏng, dựng lại index hỏng, không đụng tệp lành, báo tệp hỏng không có bản sao, không mở trùng điều phối, luật hạn mức.
Toàn bộ trên thư mục tạm có repo git mẫu và worktree mẫu; orca là lệnh giả, không mở phiên thật, không đăng ký tác vụ thật.
Chạy riêng: python van-phong/test_server.py test_chong_sap"""
import datetime
import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
import time
import unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_sp = importlib.util.spec_from_file_location('chong_sap', os.path.join(GOC, 'cong-cu', 'chong-sap.py'))
cs = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(cs)

ORCA_GIA = '''import json, os, sys
d = os.path.dirname(os.path.abspath(__file__))
if 'launch' in sys.argv:
    with open(os.path.join(d, 'launch.log'), 'a', encoding='utf-8') as f:
        f.write(json.dumps(sys.argv[1:]) + '\\n')
    print(json.dumps({'ok': True, 'result': {}}))
elif os.path.exists(os.path.join(d, 'agents.json')):
    dem = os.path.join(d, 'dem.txt')
    n = int(open(dem).read()) + 1 if os.path.exists(dem) else 1
    open(dem, 'w').write(str(n))
    sau = os.path.join(d, 'agents-sau.json')  # Orca noi lai phien cu tu lan goi thu 3
    p = sau if os.path.exists(sau) and n >= 3 else os.path.join(d, 'agents.json')
    print(json.dumps({'ok': True, 'result': {'agents': json.load(open(p, encoding='utf-8'))}}))
else:
    sys.exit(1)
'''


def git(cwd, *a):
    return subprocess.run(['git', '-C', cwd, '-c', 'user.name=t', '-c', 'user.email=t@example.invalid'] + list(a),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def ghi(p, b):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'r+b' if os.path.exists(p) else 'wb') as f:  # tệp .git của worktree bị Windows ẩn: mở 'wb' bị từ chối
        f.write(b)
        f.truncate()


def doc(p):
    with open(p, 'rb') as f:
        return f.read()


class ChongSap(unittest.TestCase):
    def setUp(self):
        self.goc = tempfile.mkdtemp(prefix='b208-thu-')
        self.addCleanup(shutil.rmtree, self.goc, True)
        self.repo = os.path.join(self.goc, 'dau-nao')
        os.makedirs(self.repo)
        git(self.repo, 'init', '-q', '-b', 'main')
        ghi(os.path.join(self.repo, 'a.txt'), b'mot\n')
        git(self.repo, 'add', '.')
        git(self.repo, 'commit', '-qm', 'dau')
        self.wt = os.path.join(self.goc, 'wt-b1')
        self.assertEqual(git(self.repo, 'worktree', 'add', '-q', '-b', 'de-xuat/b1', self.wt).returncode, 0)
        ghi(os.path.join(self.goc, 'BaoLong', 'SO-BUOC.md'), b'- 22/12 11:00 LENH ANH: thu\n')
        self.orca_dir = os.path.join(self.goc, 'orca-cau-hinh')
        ghi(os.path.join(self.orca_dir, 'cai-dat.json'), b'{"x": 1}')
        self.dich = os.path.join(self.goc, '_sao-luu-nong')
        self.gia = os.path.join(self.goc, 'orca-gia', 'orca.py')
        ghi(self.gia, ORCA_GIA.encode())
        self.phien([])
        self.sap = datetime.datetime.now().isoformat(timespec='seconds')

    def phien(self, ds):
        ghi(os.path.join(os.path.dirname(self.gia), 'agents.json'), json.dumps(ds).encode())

    def lan_mo(self):
        p = os.path.join(os.path.dirname(self.gia), 'launch.log')
        if not os.path.exists(p):
            return []
        with open(p, encoding='utf-8') as f:
            return [json.loads(d) for d in f]

    def khoi_phuc(self):
        return cs.main(['khoi-phuc', '--goc', self.goc, '--orca-cau-hinh', self.orca_dir, '--orca', self.gia, '--cho-orca', '1',
                        '--cho-noi-lai', '3', '--gia-sap', self.sap])

    def so_buoc(self):
        with open(os.path.join(self.goc, 'BaoLong', 'SO-BUOC.md'), encoding='utf-8') as f:
            return f.read()

    def test_chon_dung_tep(self):
        ds = cs.tep_repo(self.goc) + cs.tep_worktree(self.goc) + cs.tep_orca(self.orca_dir)
        ten = {os.path.relpath(p, self.goc).replace('\\', '/') for p in ds}
        for t in ('dau-nao/.git/config', 'dau-nao/.git/HEAD', 'dau-nao/.git/worktrees/wt-b1/gitdir', 'dau-nao/.git/worktrees/wt-b1/HEAD',
                  'dau-nao/.git/worktrees/wt-b1/commondir', 'wt-b1/.git', 'dau-nao/.git/refs/heads/de-xuat/b1', 'BaoLong/SO-BUOC.md',
                  'orca-cau-hinh/cai-dat.json'):
            self.assertIn(t, ten)
        self.assertFalse([t for t in ten if t.endswith('index')], 'index lon: khong chep, dung lai tu HEAD')

    def test_xoay_vong_giu_6_ban_moi_nhat(self):
        t0 = datetime.datetime(2026, 12, 22, 12, 0, 0)
        for i in range(8):
            cs.sao_luu(self.goc, self.dich, self.orca_dir, bay_gio=t0 + datetime.timedelta(minutes=10 * i))
        self.assertEqual(sorted(os.listdir(self.dich)), ['20261222-%02d%02d00' % divmod(12 * 60 + 10 * i, 60) for i in range(2, 8)])

    def test_nguon_toan_byte_0_khong_de_len_ban_tot_va_khong_mat_khi_xoay(self):
        cfg = os.path.join(self.repo, '.git', 'config')
        tot = doc(cfg)
        t0 = datetime.datetime(2026, 12, 22, 12, 0, 0)
        cs.sao_luu(self.goc, self.dich, self.orca_dir, bay_gio=t0)
        ghi(cfg, b'\0' * len(tot))
        for i in range(1, 9):
            _, bo = cs.sao_luu(self.goc, self.dich, self.orca_dir, bay_gio=t0 + datetime.timedelta(minutes=10 * i))
            self.assertIn(cfg, bo)
        self.assertEqual(len(os.listdir(self.dich)), 6)
        for b in cs.cac_ban(self.dich):
            self.assertEqual(doc(os.path.join(b, cs.khoa(cfg))), tot)

    def test_khoi_phuc_sau_sap_gia_lap(self):
        cfg = os.path.join(self.repo, '.git', 'config')
        tep_wt = os.path.join(self.wt, '.git')
        head = os.path.join(self.repo, '.git', 'HEAD')
        cfg_tot, wt_tot = doc(cfg), doc(tep_wt)
        self.phien([{'orcaSessionId': 's1', 'state': 'working', 'repo': 'dau-nao', 'workspace': 'b1-viec', 'title': 'B1 lam viec'},
                    {'orcaSessionId': 's2', 'state': 'working', 'repo': 'tracking', 'workspace': 'b2-con', 'title': 'B2 con song'}])
        cs.sao_luu(self.goc, self.dich, self.orca_dir, self.gia)
        # cú sập: config và tệp .git của worktree thành toàn byte 0, index của worktree hỏng, một tệp cấu hình mới ghi chưa có bản sao
        ghi(cfg, b'\0' * len(cfg_tot))
        ghi(tep_wt, b'\0' * len(wt_tot))
        idx = os.path.join(self.repo, '.git', 'worktrees', 'wt-b1', 'index')
        ghi(idx, b'\0' * os.path.getsize(idx))
        pr = os.path.join(self.orca_dir, 'moi-ghi.json')
        ghi(pr, b'\0' * 40)
        head_truoc = (doc(head), os.path.getmtime(head))
        self.phien([{'orcaSessionId': 's2', 'state': 'working', 'repo': 'tracking', 'workspace': 'b2-con', 'title': 'B2 con song'}])

        self.assertEqual(self.khoi_phuc(), 0)
        self.assertEqual(doc(cfg), cfg_tot)
        self.assertEqual(doc(tep_wt), wt_tot)
        hong = [n for n in os.listdir(os.path.join(self.repo, '.git')) if n.startswith('config.hong-')]
        self.assertEqual(len(hong), 1)
        self.assertTrue(cs.hong(os.path.join(self.repo, '.git', hong[0])))
        self.assertTrue([n for n in os.listdir(self.wt) if n.startswith('.git.hong-')])
        self.assertEqual((doc(head), os.path.getmtime(head)), head_truoc, 'tep lanh khong bi dung')
        self.assertTrue(cs.hong(pr), 'khong co ban sao thi de nguyen, chi bao')
        self.assertEqual(git(self.wt, 'status', '--porcelain').returncode, 0, 'index dung lai tu HEAD')
        self.assertTrue([n for n in os.listdir(os.path.dirname(idx)) if n.startswith('index.hong-')])
        dong = [d for d in self.so_buoc().splitlines() if ' MAY SAP ' in d]
        self.assertEqual(len(dong), 1)
        for chu in ('khoi phuc 2 tep', 'KHONG CO BAN SAO', 'moi-ghi.json', 'dung lai index', 'fsck (dau-nao ok)', 'b1-viec', 'Da mo dieu phoi'):
            self.assertIn(chu, dong[0])
        self.assertNotIn('b2-con', dong[0])
        mo = self.lan_mo()
        self.assertEqual(len(mo), 1)
        self.assertEqual(mo[0][mo[0].index('--model') + 1], 'claude-opus-5-5')
        self.assertEqual(mo[0][mo[0].index('--effort') + 1], 'high')
        self.assertEqual(mo[0][mo[0].index('--worktree') + 1], 'path:' + self.repo)
        loi = mo[0][mo[0].index('--prompt') + 1]
        for chu in ('LUAT WIP', 'moi 15 phut', 'tran 12 phien', '85%', 'khong merge master baolongscrap.vn', 'b1-viec'):
            self.assertIn(chu, loi)
        # chạy lại (tác vụ khởi động rồi tới đăng nhập): không làm lại, không mở thêm
        self.assertEqual(self.khoi_phuc(), 0)
        self.assertEqual(len(self.lan_mo()), 1)
        self.assertEqual(len([d for d in self.so_buoc().splitlines() if ' MAY SAP ' in d]), 1)

    def test_fsck_bao_ok_tren_repo_lanh(self):
        self.assertEqual(cs.fsck(self.goc, 60), ['dau-nao ok'])

    def test_khong_mo_trung_khi_con_dieu_phoi_song(self):
        self.phien([{'orcaSessionId': 'd', 'state': 'waiting', 'repo': 'dau-nao', 'workspace': 'dieu-phoi-x', 'title': 'ĐIỀU PHỐI 2212d'}])
        self.khoi_phuc()
        self.assertEqual(self.lan_mo(), [])
        self.assertIn('Khong mo dieu phoi moi: con dieu-phoi-x', self.so_buoc())

    def test_cho_orca_noi_lai_dieu_phoi_cu_khong_mo_trung(self):
        # sập thật 12:28: Orca trả lời trước khi nối lại phiên cũ, tác vụ thấy trống và mở trùng điều phối
        dp = {'orcaSessionId': 'dp', 'state': 'working', 'repo': 'dau-nao', 'workspace': 'dieu-phoi-2212c', 'title': 'DIEU PHOI 2212c'}
        self.phien([dp])
        cs.sao_luu(self.goc, self.dich, self.orca_dir, self.gia)
        os.remove(os.path.join(os.path.dirname(self.gia), 'dem.txt'))
        self.phien([])
        ghi(os.path.join(os.path.dirname(self.gia), 'agents-sau.json'), json.dumps([dp]).encode())
        self.khoi_phuc()
        self.assertEqual(self.lan_mo(), [])
        dong = [d for d in self.so_buoc().splitlines() if ' MAY SAP ' in d][0]
        self.assertIn('Khong mo dieu phoi moi: con dieu-phoi-2212c', dong)
        self.assertIn('phien chet: khong', dong)

    def test_dieu_phoi_cu_khong_noi_lai_thi_mo_sau_khi_cho(self):
        dp = {'orcaSessionId': 'dp', 'state': 'working', 'repo': 'dau-nao', 'workspace': 'dieu-phoi-2212c', 'title': 'DIEU PHOI 2212c'}
        self.phien([dp])
        cs.sao_luu(self.goc, self.dich, self.orca_dir, self.gia)
        self.phien([])
        t0 = time.time()
        self.khoi_phuc()
        self.assertGreaterEqual(time.time() - t0, 2.5, 'da cho Orca noi lai')
        self.assertEqual(len(self.lan_mo()), 1)
        self.assertIn('dieu-phoi-2212c', self.so_buoc())

    def test_luat_han_muc_85(self):
        p = os.path.join(self.orca_dir, 'orca-usage-readings.json')
        bay_gio = int(time.time())
        ghi(p, json.dumps({'series': {'local|claude|default|weekly': {'points': [[bay_gio, 88, bay_gio + 3600]]}}}).encode())
        self.khoi_phuc()
        self.assertEqual(self.lan_mo(), [])
        self.assertIn('han muc tuan 88%', self.so_buoc())
        ghi(p, json.dumps({'series': {'local|claude|default|weekly': {'points': [[bay_gio - 9000, 88, bay_gio - 10]]}}}).encode())
        self.assertIsNone(cs.han_muc(self.orca_dir), 'so do qua gio dat lai thi khong tinh')

    def test_orca_chua_chay_thi_de_lan_sau_mo(self):
        os.remove(os.path.join(os.path.dirname(self.gia), 'agents.json'))
        cfg = os.path.join(self.repo, '.git', 'config')
        cs.sao_luu(self.goc, self.dich, self.orca_dir)
        ghi(cfg, b'\0' * 10)
        self.khoi_phuc()
        self.assertFalse(cs.hong(cfg), 'tep da ve du Orca chua chay')
        self.assertNotIn('MAY SAP', self.so_buoc())
        self.phien([])
        self.khoi_phuc()
        self.assertEqual(len(self.lan_mo()), 1)
        self.assertIn('khoi phuc 1 tep', self.so_buoc())

    def test_doc_su_kien_va_lan_tat_truoc(self):
        x = ("<Event xmlns='e'><System><EventID>41</EventID><TimeCreated SystemTime='2026-12-22T04:47:59.31Z'/></System></Event>"
             "<Event xmlns='e'><System><EventID Qualifiers='32768'>6008</EventID><TimeCreated SystemTime='2026-12-22T04:48:14.17Z'/>"
             "</System><EventData><Data>11:47:00 AM</Data><Data>12/22/2026</Data></EventData></Event>")
        sk = cs.su_kien_sap(x)
        self.assertEqual(sk[0], datetime.datetime(2026, 12, 22, 4, 48, 14, tzinfo=datetime.timezone.utc))
        self.assertIn('11:47:00 AM', sk[1])
        self.assertIsNone(cs.su_kien_sap(''))
        kd = datetime.datetime(2026, 12, 22, 4, 47, 30, tzinfo=datetime.timezone.utc)
        self.assertTrue(cs.la_sap_lan_nay(sk, kd))
        self.assertFalse(cs.la_sap_lan_nay(sk, kd + datetime.timedelta(hours=3)), 'su kien cua lan khoi dong truoc')
        self.assertFalse(cs.la_sap_lan_nay(None, kd))

    def test_tac_vu_windows(self):
        x = cs.xml_tac_vu('MAY\\Admin', 'C:\\Py\\pythonw.exe', 'C:\\Orca\\dau-nao\\cong-cu\\chong-sap.py', 'sao-luu', 'C:\\Orca')
        self.assertIn('<Interval>PT10M</Interval>', x)
        self.assertIn('pythonw.exe', x)
        self.assertIn('InteractiveToken', x)
        self.assertNotIn('Password', x)
        k = cs.xml_tac_vu('MAY\\Admin', 'C:\\Py\\pythonw.exe', 'C:\\Orca\\dau-nao\\cong-cu\\chong-sap.py', 'khoi-phuc', 'C:\\Orca')
        self.assertIn('<LogonTrigger>', k)
        self.assertIn('<BootTrigger>', k)
        self.assertNotIn('<BootTrigger>', cs.xml_tac_vu('A', 'p', 't', 'khoi-phuc', 'g', khoi_dong=False))


if __name__ == '__main__':
    unittest.main()
