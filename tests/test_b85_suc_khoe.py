# -*- coding: utf-8 -*-
"""B85: màn Sức khoẻ của trang điều hành Host: đọc stream-json của chính lượt gọi Claude (% gói, lỗi, hạn đăng nhập), hỏng ba lần liền thì
mục đỏ và giãn lượt tự động, đếm lượt gọi, số máy (GPU, sự kiện Windows, lính canh, CI), cổng GET /api/suc-khoe, và màn chỉ ở trang Host."""
from khung import *  # noqa: F401,F403
import subprocess

from thienkhu import de_xuat as dx
from thienkhu.phong.ky_nang_host import KyNang

SK = mc.suc_khoe
GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sj(*dong):
    return '\n'.join(json.dumps(d) for d in dong)


TRA_OK = sj({'type': 'system', 'subtype': 'init', 'apiKeySource': 'none'},
            {'type': 'rate_limit_event', 'rate_limit_info': {'status': 'allowed', 'rateLimitType': 'seven_day', 'resetsAt': 1765900000,
                                                             'unifiedWindows': {'seven_day': {'utilization': 0.61, 'resetsAt': 1765900000, 'status': 'allowed'},
                                                                                'five_hour': {'utilization': 0.2, 'resetsAt': 1765300000}}}},
            {'type': 'assistant', 'message': {'content': [{'type': 'text', 'text': 'nháp'}]}},
            {'type': 'result', 'subtype': 'success', 'is_error': False, 'result': 'Kế hoạch xong.', 'credential_expires_at': '2027-01-09T00:00:00Z'})


class QuyTacB85(unittest.TestCase):
    def test_doc_sj_lay_chu_tra_loi_gioi_han_va_han(self):
        chu, tt = mien.doc_sj(TRA_OK)
        self.assertEqual(chu, 'Kế hoạch xong.')
        self.assertEqual(tt['gioi_han']['seven_day'], {'pt': 61.0, 'reset': 1765900000, 'tt': 'allowed'})
        self.assertEqual(tt['gioi_han']['five_hour']['pt'], 20.0)
        self.assertEqual((tt['het_han'], tt['nguon_khoa']), ('2027-01-09T00:00:00Z', 'none'))
        self.assertNotIn('loi', tt)

    def test_doc_sj_chu_thuong_va_loi_tu_bao(self):
        self.assertEqual(mien.doc_sj('được'), ('được', {}))                          # Claude Code cũ in chữ thường
        chu, tt = mien.doc_sj(sj({'type': 'result', 'is_error': True, 'result': 'Claude AI usage limit reached'}))
        self.assertEqual((chu, tt['loi']), ('Claude AI usage limit reached', 'Claude AI usage limit reached'))
        # chỉ có cửa sổ tuần: không bịa số 5 giờ
        _, tt = mien.doc_sj(sj({'type': 'rate_limit_event', 'rate_limit_info': {'rateLimitType': 'seven_day', 'resetsAt': 5, 'status': 'allowed'}}))
        self.assertEqual(tt['gioi_han'], {'seven_day': {'reset': 5, 'tt': 'allowed'}})

    def test_loai_loi_va_gian_goi_lai(self):
        for chu, ma in (('Claude AI usage limit reached', 'het-luot'), ('Invalid API key · Please run /login', 'dang-nhap'),
                        ('getaddrinfo ENOTFOUND api.anthropic.com', 'mang'), ('Đầu não nghĩ quá 7 phút', 'qua-gio'), ('lạ', 'khac'), ('', 'khac')):
            self.assertEqual(mien.loai_loi_claude(chu), ma, chu)
        self.assertEqual([mien.gian_goi_lai(n) for n in (0, 1, 2, 3, 4, 9)], [0, 0, 0, 900, 3600, 3600])

    def test_gop_gioi_han_giu_cua_so_cu(self):
        cu = mien.gop_gioi_han({}, {'five_hour': {'pt': 10.0}}, 100)
        moi = mien.gop_gioi_han(cu, {'seven_day': {'pt': 61.0}}, 200)
        self.assertEqual(moi, {'five_hour': {'pt': 10.0, 'luc': 100}, 'seven_day': {'pt': 61.0, 'luc': 200}})

    def test_thong_ke_luot(self):
        now = 1765000000
        dong = [{'luc': now - 10, 'ngay': '2025-12-06', 'viec': 'tro-ly', 'ok': True, 'chu_vao': 100, 'chu_ra': 40},
                {'luc': now - 20, 'ngay': '2025-12-06', 'viec': 'dat-ten', 'ok': False, 'chu_vao': 50, 'chu_ra': 0},
                {'luc': now - 3 * 86400, 'ngay': '2025-12-03', 'viec': 'tro-ly', 'ok': True, 'chu_vao': 1, 'chu_ra': 1},
                {'luc': now - 9 * 86400, 'ngay': '2025-11-27', 'viec': 'tro-ly', 'ok': True}, 'hỏng', {'luc': 'x'}]
        t = mien.thong_ke_luot(dong, now, '2025-12-06')
        self.assertEqual({k: t['hom_nay'][k] for k in ('tong', 'ok', 'hong', 'chu_vao', 'chu_ra')}, {'tong': 2, 'ok': 1, 'hong': 1, 'chu_vao': 150, 'chu_ra': 40})
        self.assertEqual(t['hom_nay']['viec'], {'tro-ly': [1, 0], 'dat-ten': [0, 1]})
        self.assertEqual((t['tuan']['tong'], t['tuan']['viec']['tro-ly']), (3, [2, 0]))

    def test_gpu_su_kien_canh_ci(self):
        self.assertEqual(mien.gpu_pt([('pid_1_luid_0x1_phys_0_eng_0_engtype_3D', 30.0), ('pid_2_luid_0x1_phys_0_eng_0_engtype_3D', 25.0),
                                      ('pid_2_luid_0x1_phys_0_eng_1_engtype_3D', 70.0)]), 70.0)
        self.assertIsNone(mien.gpu_pt([]))
        xml = ("<Event xmlns='x'><System><TimeCreated SystemTime='2026-12-10T01:02:03.123Z'/></System><Data>pythonw.exe</Data></Event>"
               "<Event xmlns='x'><System><TimeCreated SystemTime='2026-12-11T01:02:03.000Z'/></System><Data>chrome.exe</Data></Event>")
        self.assertEqual(len(mien.su_kien_xml(xml)), 2)
        self.assertEqual(mien.su_kien_xml(xml, 'pythonw.exe'),
                         [datetime.datetime(2026, 12, 10, 1, 2, 3, tzinfo=datetime.timezone.utc).timestamp()])
        moc = mien.canh_bat_lai(['2026-12-10 08:00:00 may chu im, khoi dong lai', '2026-12-10 08:01:00 van song', 'rác khoi dong lai'])
        self.assertEqual(moc, [datetime.datetime(2026, 12, 10, 8, 0, 0).timestamp()])
        self.assertEqual(mien.dem_moc([100, 90000, 99000], 100000), {'ngay': 2, 'tuan': 3, 'cuoi': 99000})
        self.assertEqual(mien.dem_moc([], 1)['cuoi'], None)
        runs = [{'status': 'in_progress'}, {'status': 'completed', 'conclusion': 'failure', 'createdAt': '2026-12-12T01:00:00Z', 'headBranch': 'b'}]
        self.assertEqual(mien.ci_tom(runs, [{'steps': []}])['tt'], 'khong-chay')            # job không chạy bước nào: hết phút
        self.assertEqual(mien.ci_tom(runs, [{'steps': [{'name': 'x'}]}])['tt'], 'hong')
        self.assertEqual(mien.ci_tom([{'status': 'completed', 'conclusion': 'success'}], [])['tt'], 'chay-duoc')
        self.assertEqual(mien.ci_tom([], [])['tt'], 'chua-co')

    def test_muc_do_tu_ba_lan_lien(self):
        self.assertEqual(mien.can_de_y_claude_host(2, 'het-luot', 0), [])
        w = mien.can_de_y_claude_host(3, 'dang-nhap', time.time())
        self.assertEqual((w[0]['muc'], w[0]['ma']), (mien.CAO, 'claude-host-hong'))
        self.assertIn('claude auth login', w[0]['goi_y'])
        self.assertIn('setup-token', w[0]['goi_y'])

    def test_dem_luot_bo_luot_tro_ly(self):
        p = os.path.join(tempfile.mkdtemp(dir=TMP), dx.LUOT)
        now = time.time()
        dx.ghi_luot(p, 'quet', True, 1, 1, 1, now)
        dx.ghi_luot(p, 'tro-ly', False, 1, 1, 0, now, nguon='tro-ly', loi='het-luot')
        self.assertEqual(dx.dem_luot(p, datetime.date.fromtimestamp(now).isoformat()), 1)     # lượt trợ lý không ăn trần phòng Kỹ Năng
        with open(p, encoding='utf-8') as f:
            self.assertIn('"loi": "het-luot"', f.read())

    def test_ky_nang_khong_goi_khi_dang_gian(self):
        tmp = tempfile.mkdtemp(dir=TMP)
        goi = []
        k = KyNang(*(os.path.join(tmp, x) for x in ('kho-kn', 'Nhat-ky', 'Cho-xoa')), nghi=lambda l: goi.append(l) or ('', ''),
                   co_claude=lambda: True, loai_ds=tai_lieu.LOAI, ban_ds=lambda: [], cho=lambda: 600)
        self.assertIsNone(k._goi('quet', 'thử'))
        self.assertEqual(goi, [])


class MayChuB85(unittest.TestCase):
    def setUp(self):
        cu_ch = dict(SK.CH)
        SK.CH.update(lien_hong=0, hong_luc=0.0, loi='', gioi_han={}, het_han='', nguon_khoa='')
        cu_run, cu_claude, cu_ai_file, cu_ai = subprocess.run, srv.CLAUDE, srv.AI_FILE, dict(srv.AI)
        srv.CLAUDE = __file__                                                              # tl_gan cần thấy tệp Claude có thật
        srv.AI_FILE = os.path.join(tempfile.mkdtemp(dir=TMP), 'goi-ai.json')

        def tra():
            subprocess.run, srv.CLAUDE, srv.AI_FILE = cu_run, cu_claude, cu_ai_file
            srv.AI.clear()
            srv.AI.update(cu_ai)
            SK.CH.clear()
            SK.CH.update(cu_ch)
        self.addCleanup(tra)

    def gia(self, stdout, ma=0):
        class R:
            pass
        R.stdout, R.stderr, R.returncode = stdout.encode('utf-8'), b'', ma
        self.lenh = []
        subprocess.run = lambda lenh, **k: self.lenh.append(lenh) or R()

    def luot(self):
        with open(os.path.join(srv.LOG_DIR, dx.LUOT), encoding='utf-8') as f:
            return [json.loads(d) for d in f if d.strip()]

    def test_lan_goi_doc_stream_json_va_ghi_suc_khoe(self):
        self.gia(TRA_OK)
        self.assertEqual(srv.dau_nao_nghi('thử', doc_kho=False), ('Kế hoạch xong.', ''))
        self.assertEqual(self.lenh[0][-3:], ['--output-format', 'stream-json', '--verbose'])
        self.assertEqual((SK.CH['lien_hong'], SK.CH['gioi_han']['seven_day']['pt'], SK.CH['het_han']), (0, 61.0, '2027-01-09T00:00:00Z'))
        d = self.luot()[-1]
        self.assertEqual((d['viec'], d['ok'], d['nguon'], d['chu_ra']), ('tro-ly', True, 'tro-ly', len('Kế hoạch xong.')))
        with open(SK.CH_FILE, encoding='utf-8') as f:
            self.assertEqual(json.load(f)['gioi_han']['seven_day']['pt'], 61.0)

    def test_hong_ba_lan_lien_muc_do_va_gian_roi_tu_het(self):
        self.gia(sj({'type': 'result', 'is_error': True, 'result': 'Invalid API key · Please run /login'}), ma=1)
        for _ in range(3):
            out, hong = srv.dau_nao_nghi('thử', doc_kho=False)
            self.assertEqual(out, '')
            self.assertIn('Please run /login', hong)
        self.assertEqual((SK.CH['lien_hong'], SK.CH['loi']), (3, 'dang-nhap'))
        self.assertEqual(self.luot()[-1]['loi'], 'dang-nhap')
        self.assertGreater(SK.cho(time.time()), 800)                                        # lượt tự động chờ 15 phút
        w = [x for x in json.loads(urllib.request.urlopen(BASE + '/api/state', timeout=10).read())['watch'] if x['ma'] == 'claude-host-hong']
        self.assertEqual(len(w), 1)
        self.assertIn('claude auth login', w[0]['goi_y'])
        self.gia(TRA_OK)                                                                    # chủ hỏi một câu, gọi được: thẻ tự xanh
        self.assertEqual(srv.dau_nao_nghi('thử', doc_kho=False)[0], 'Kế hoạch xong.')
        self.assertEqual((SK.CH['lien_hong'], SK.cho(time.time()), SK.sk_can_de_y()), (0, 0.0, []))

    def test_tl_gan_khong_goi_khi_dang_gian(self):
        SK.CH.update(lien_hong=4, hong_luc=time.time())
        self.gia(TRA_OK)
        self.assertEqual(srv.tl_gan(), 0)
        self.assertEqual(self.lenh, [])

    def test_cong_api_suc_khoe(self):
        SK.CH.update(lien_hong=1, loi='mang')
        with urllib.request.urlopen(BASE + '/api/suc-khoe', timeout=30) as r:
            j = json.loads(r.read().decode('utf-8'))
        self.assertEqual(set(j), {'luc', 'claude', 'may', 'su_kien', 'canh', 'internet', 'mau', 'he_thong'})
        self.assertEqual((j['claude']['lien_hong'], j['claude']['loi_chu']), (1, mien.LOI_CLAUDE['mang']))
        self.assertIn(j['claude']['ma_dai_han'], (True, False))                              # chỉ có hay không, không có mã
        self.assertIn('tuan', j['claude']['luot'])
        self.assertEqual(set(j['he_thong']), {'drive', 'quet_loi', 'kiem', 'ci'})
        dang_nhap_quan_tri(self)                                                           # có mật khẩu mà không có phiên: không xem được
        try:
            urllib.request.urlopen(BASE + '/api/suc-khoe', timeout=10)
            self.fail('phải cần đăng nhập')
        except urllib.error.HTTPError as e:
            self.assertEqual((e.code, e.headers.get('X-Can-Dang-Nhap')), (401, '1'))
        req = urllib.request.Request(BASE + '/api/suc-khoe', headers={'Cookie': PHIEN['Cookie']})
        with urllib.request.urlopen(req, timeout=30) as r:
            self.assertEqual(r.status, 200)

    def test_mot_luot_ghi_mau_va_cat_cu(self):
        os.makedirs(srv.LOG_DIR, exist_ok=True)
        now = time.time() + 10000                                                           # phút của bài nằm sau mọi lượt các bài khác vừa ghi
        with open(SK.MAU_FILE, 'w', encoding='utf-8') as f:
            f.write(json.dumps([int(now - 8 * 86400), 1, 1, 0]) + '\nrác\n')
        dx.ghi_luot(os.path.join(srv.LOG_DIR, dx.LUOT), 'tro-ly', True, 1, 1, 1, now - 30, nguon='tro-ly')

        class Pdh:
            def doc(self):
                return {'cpu': 12.5, 'gpu': None, 'nhiet': None}
        mt = SK.may_tinh
        cu = {k: getattr(mt, k) for k in ('ram', 'internet', 'su_kien', 'dang_nhap_claude', 'ci')}
        self.addCleanup(lambda: [setattr(mt, k, v) for k, v in cu.items()])
        mt.ram, mt.internet, mt.su_kien = (lambda: (50, 200)), (lambda: True), (lambda: None)
        mt.dang_nhap_claude, mt.ci = (lambda c: None), (lambda r: None)
        SK.SK.update(cat=0, cham=0, ci_luc=0)
        SK.mot_luot(Pdh(), now - 60, now)
        self.assertEqual(SK._mau(), [[int(now), 12.5, 25.0, 1]])                            # mẫu cũ hơn 7 ngày và dòng rác đã bỏ
        self.assertEqual(SK.api()['may']['cpu5'], 12.5)


class ManChiOHost(unittest.TestCase):
    def doc(self, *p):
        with open(os.path.join(GOC, *p), encoding='utf-8') as f:
            return f.read()

    def test_man_suc_khoe_chi_o_trang_host(self):
        js = self.doc('van-phong', 'src', 'host-moi', 'man', 'suc-khoe.js')
        self.assertIn("'suc-khoe'", js)
        self.assertIn('api.sucKhoe', js)
        self.assertNotIn('fetch(', js)                                                    # api.js là chỗ gọi máy chủ duy nhất
        # giao diện theo màn nhóm C của Host: lớp chung .m-c, thẻ có chấm và dòng tóm tắt, vòng %, chip thay bảng; css chỉ dùng token --dna-*
        self.assertIn("'m-c m-suc-khoe'", js)
        for lop in ('sk-vong', 'sk-chips', 'sk-bd', 'HM.ui.the('):
            self.assertIn(lop, js)
        self.assertNotIn('HM.ui.bang(', js)
        css = self.doc('van-phong', 'src', 'host-moi', 'man', 'suc-khoe.css')
        self.assertNotRegex(css, r'#[0-9a-fA-F]{3,8}|rgba?\(')
        self.assertIn('prefers-reduced-motion', css)
        self.assertIn("'/api/suc-khoe'", self.doc('van-phong', 'src', 'host-moi', 'api.js'))
        self.assertIn('m-suc-khoe', self.doc('van-phong', 'host-moi.html'))
        for p in (('van-phong', 'ban-viec.html'), ('van-phong', 'index.html'), ('tram', 'tram.py')):
            if os.path.exists(os.path.join(GOC, *p)):
                chu = self.doc(*p)
                self.assertNotIn('suc-khoe', chu, p)
                self.assertNotIn('claude-host-hong', chu, p)


if __name__ == '__main__':
    unittest.main()
