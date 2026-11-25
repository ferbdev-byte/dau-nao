# -*- coding: utf-8 -*-
"""Máy chủ chịu được Host sập (B22): dấu chạy may-chu.dau, ghi "tắt sạch", bọc từng bước nạp lúc khởi động, đọc nhật ký sự kiện có dòng dở,
hàng rào đọc của Claude với thư mục tạm .dang-ghi. Dữ liệu mẫu trong thư mục tạm; không đụng kho thật.
Chạy riêng: python van-phong/test_server.py test_phuc_hoi"""
import subprocess
from unittest import mock

from khung import *  # noqa: F401,F403
from thienkhu import ghi_an_toan as gat


class _PhucHoiCho(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix='ph-', dir=TMP)
        self.nk = os.path.join(self.d, '_DAU-NAO', 'Nhat-ky')
        os.makedirs(self.nk)
        ph = mc.phuc_hoi
        self._cu = (ph.DA_TAT_SACH.is_set(), dict(ph.KQ), dict(gat._CHO))
        ph.DA_TAT_SACH.clear()
        for x in ('nap_loi',):
            ph.KQ[x] = []
        p = mock.patch.object(ph, 'DAU', os.path.join(self.nk, 'may-chu.dau'))
        p.start()
        self.addCleanup(p.stop)

    def tearDown(self):
        ph = mc.phuc_hoi
        (ph.DA_TAT_SACH.set if self._cu[0] else ph.DA_TAT_SACH.clear)()
        ph.KQ.clear()
        ph.KQ.update(self._cu[1])
        gat._CHO.update(self._cu[2])

    def dau(self):
        with open(mc.phuc_hoi.DAU, encoding='utf-8') as f:
            return json.load(f)


class PhucHoiDauChay(_PhucHoiCho):
    def test_bat_dau_ghi_dang_chay_va_dat_cho_tam(self):
        ph = mc.phuc_hoi
        ph.bat_dau(time.monotonic(), kho=self.d)
        d = self.dau()
        self.assertEqual((d['v'], d['trang'], d['pid']), (1, 'dang-chay', os.getpid()))
        self.assertAlmostEqual(d['luc_bat'], time.time(), delta=5)
        self.assertEqual(d['nhip'], d['luc_bat'])
        self.assertEqual(gat._CHO['thu_muc'], os.path.join(self.d, '_DAU-NAO', '.dang-ghi'))
        self.assertTrue(os.path.isdir(gat._CHO['thu_muc']))
        self.assertEqual(os.listdir(gat._CHO['thu_muc']), [])               # tạm của dấu chạy đã nằm trong .dang-ghi và đã thay xong
        self.assertEqual(sorted(os.listdir(self.nk)), ['may-chu.dau'])

    def test_tat_sach_roi_vong_nhip_khong_ghi_lai(self):
        """ghi_tat_sach() chạy trước hai giây chờ thoát; vòng nhịp rơi vào khoảng đó không đưa dấu về dang-chay (CHK016)."""
        ph = mc.phuc_hoi
        ph.bat_dau(time.monotonic(), kho=self.d)
        time.sleep(0.01)
        ph.nhip_mot()
        self.assertGreater(self.dau()['nhip'], self.dau()['luc_bat'])
        ph.ghi_tat_sach()
        self.assertEqual(self.dau()['trang'], 'tat-sach')
        ph.nhip_mot()
        self.assertEqual(self.dau()['trang'], 'tat-sach')
        # giữ cùng khoá: nhịp đang ghi dở thì tắt sạch chờ nó xong rồi mới ghi, nên dấu cuối luôn là tat-sach
        ph.DA_TAT_SACH.clear()
        bat, cho = threading.Event(), threading.Event()
        that = gat.ghi_json

        def cham(*a, **k):
            if not bat.is_set():
                bat.set()
                cho.wait(5)
            return that(*a, **k)

        with mock.patch.object(gat, 'ghi_json', cham):
            t = threading.Thread(target=ph.nhip_mot)
            t.start()
            bat.wait(5)
            t2 = threading.Thread(target=ph.ghi_tat_sach)
            t2.start()
            time.sleep(0.05)
            cho.set()
            t.join(5)
            t2.join(5)
        self.assertEqual(self.dau()['trang'], 'tat-sach')

    def test_cap_nhat_goi_tat_sach_truoc_khi_thoat(self):
        src = open(os.path.join(HERE, 'thienkhu', 'may_chu', 'cap_nhat.py'), encoding='utf-8').read()
        self.assertEqual(src.count('os._exit(0)'), 2)
        for dong in [x for x in src.splitlines() if 'os._exit(0)' in x]:
            i = src.splitlines().index(dong)
            self.assertIn('mc.phuc_hoi.ghi_tat_sach()', src.splitlines()[i - 1], dong)


class PhucHoiNap(_PhucHoiCho):
    def test_buoc_nap_nem_loi_thi_ghi_lai_va_chay_tiep(self):
        ph = mc.phuc_hoi
        da = []

        def hong():
            raise ValueError('sổ hỏng')

        with mock.patch.object(ph, 'logerr') as le:
            ph.nap_buoc('ql_nap', hong)
            ph.nap_buoc('kh_nap', lambda: da.append(1))
        self.assertEqual(ph.KQ['nap_loi'], ['ql_nap'])
        self.assertEqual(da, [1])
        self.assertEqual(le.call_count, 1)

    def test_server_py_boc_moi_buoc_nap(self):
        src = open(os.path.join(HERE, 'server.py'), encoding='utf-8').read()
        chay = src.split("if __name__ == '__main__':", 1)[1]
        self.assertNotRegex(chay, r'\n\s+mc\.\w+\.\w+_nap\(\)')               # không còn bước nạp gọi trần
        self.assertNotIn('mc.nen.restore_events()', chay)
        for ten in ('restore_events', 'kh_nap', 'tl_nap', 'll_nap', 'gd_nap', 'cs_nap', 'ag_nap', 'ai_nap', 'lich_nap', 'ql_nap', 'doi_may_nap'):
            self.assertRegex(chay, r"\bnap\('%s', mc\.\w+\.%s\)" % (ten, ten))
        self.assertIn('nap = mc.phuc_hoi.nap_buoc', chay)
        self.assertLess(chay.index('mc.phuc_hoi.bat_dau('), chay.index("nap('restore_events'"))
        self.assertTrue(src.lstrip().splitlines()[0].startswith('#'))
        dau = src[:src.index('import importlib')]
        self.assertIn('time.monotonic()', dau)                                 # đo ngay đầu tệp, trước khi nạp các phần

    def test_su_kien_cat_giua_chu_van_nap_duoc(self):
        """Dòng cuối của su-kien-*.jsonl cắt giữa chữ "ò" (mất điện lúc nối): restore_events không ném lỗi, các dòng trước vẫn về (FR-006)."""
        nen = mc.nen
        p = os.path.join(self.nk, 'su-kien-2026-11.jsonl')
        with open(p, 'wb') as f:
            f.write(json.dumps({'id': 900001, 't': 1, 'kind': 'x', 'text': 'hai'}, ensure_ascii=False).encode('utf-8') + b'\n')
            f.write(json.dumps({'id': 900000, 't': 1, 'kind': 'x', 'text': 'một'}, ensure_ascii=False).encode('utf-8') + b'\n')
            f.write('{"id": 900002, "text": "ò'.encode('utf-8')[:-1])
        cu = list(nen.events)
        self.addCleanup(lambda: (nen.events.clear(), nen.events.extend(cu)))
        nen.events.clear()
        with mock.patch.object(nen, 'LOG_DIR', self.nk):
            nen.restore_events()
        self.assertEqual([e['id'] for e in nen.events], [900000, 900001])      # sắp lại theo id
        self.assertGreaterEqual(nen._ev, 900001)

    def test_emit_ghi_ngoai_khoa_chung(self):
        """Ghi tệp sự kiện và fsync nằm ngoài khoá chung: luồng khác lấy được khoá chung trong lúc đĩa đang đồng bộ (R9)."""
        nen = mc.nen
        thay_khoa = []
        that = gat.noi_dong

        def noi(*a, **k):
            thay_khoa.append(nen.lock.acquire(blocking=False))
            if thay_khoa[-1]:
                nen.lock.release()
            return that(*a, **k)

        cu = list(nen.events)
        self.addCleanup(lambda: (nen.events.clear(), nen.events.extend(cu)))
        with mock.patch.object(nen, 'LOG_DIR', self.nk), mock.patch.object(gat, 'noi_dong', noi):
            nen.emit('thu', 'một dòng có dấu ò')
        self.assertEqual(thay_khoa, [True])
        tep = [t for t in os.listdir(self.nk) if t.startswith('su-kien-')]
        self.assertEqual(len(tep), 1)
        self.assertEqual(json.loads(gat.doc_dong(os.path.join(self.nk, tep[0]))[-1])['text'], 'một dòng có dấu ò')


class PhucHoiHangRao(unittest.TestCase):
    def test_rao_doc_chan_dang_ghi(self):
        nen = mc.nen
        self.assertIn('.dang-ghi', nen.HT_CAM)
        self.assertIn('.dang-ghi/**', nen.HT_CAM)
        self.assertIn('Read(%s/_DAU-NAO/.dang-ghi/**)' % nen.KHO_RULE, nen.ASK_DENY.split(','))
        kho = tempfile.mkdtemp(prefix='ph-rao-', dir=TMP)
        nk = os.path.join(kho, '_DAU-NAO', 'Nhat-ky')
        tam = os.path.join(kho, '_DAU-NAO', '.dang-ghi')
        os.makedirs(nk)
        os.makedirs(tam)
        for p in (os.path.join(nk, 'lich.json'), os.path.join(nk, 'lich.json.12.3.dang-ghi.tmp'), os.path.join(tam, 'phieu.json.12.4.dang-ghi.tmp'),
                  os.path.join(kho, '_DAU-NAO', 'GHI-CHU.md'), os.path.join(kho, '_DAU-NAO', 'x.md.12.5.dang-ghi.tmp')):
            viet(p, '{}')
        ds = [r for r, _, _ in nen.danh_muc_he_thong(kho)]
        self.assertIn('Nhat-ky\\lich.json', ds)
        self.assertIn('GHI-CHU.md', ds)
        self.assertFalse([r for r in ds if 'dang-ghi' in r], ds)

    def test_gitignore_bo_qua_dang_ghi(self):
        try:
            r = subprocess.run(['git', 'check-ignore', '--no-index', '-v', '.dang-ghi/so.json.1.2.dang-ghi.tmp'], cwd=GOC, capture_output=True, text=True)
        except OSError:
            self.skipTest('máy này không có git')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('.dang-ghi', r.stdout)


class PhucHoiBanThuHai(unittest.TestCase):
    def test_khong_giu_duoc_cong_thi_khong_doc_khong_ghi(self):
        """Bản server.py thứ hai không giữ được cổng thì thoát ngay: không đặt chỗ tạm, không ghi dấu chạy, không ghi gì vào kho mẫu."""
        goc = tempfile.mkdtemp(prefix='ph-hai-', dir=TMP)
        kho = os.path.join(goc, 'Kho')
        os.makedirs(os.path.join(kho, '_DAU-NAO', 'Nhat-ky'))
        viet(os.path.join(kho, '_DAU-NAO', 'Nhat-ky', 'may-chu.dau'), '{"v": 1, "trang": "dang-chay", "pid": 1}')
        s = socket.socket()
        s.bind(('127.0.0.1', 0))
        s.listen(1)
        self.addCleanup(s.close)
        moi = dict(os.environ, DAUNAO_KHO=kho, DAUNAO_PORT=str(s.getsockname()[1]), APPDATA=goc, LOCALAPPDATA=goc, USERPROFILE=goc, HOME=goc,
                   THIENKHU_AUTO_UPDATE='0', HTTP_PROXY='http://127.0.0.1:9', HTTPS_PROXY='http://127.0.0.1:9', NO_PROXY='127.0.0.1,localhost')
        truoc = sorted(os.path.relpath(os.path.join(t, f), kho) for t, _, fs in os.walk(kho) for f in fs)
        r = subprocess.run([sys.executable, os.path.join(HERE, 'server.py')], env=moi, capture_output=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        sau = sorted(os.path.relpath(os.path.join(t, f), kho) for t, _, fs in os.walk(kho) for f in fs)
        self.assertEqual(sau, truoc)
        self.assertFalse(os.path.exists(os.path.join(kho, '_DAU-NAO', '.dang-ghi')))
        with open(os.path.join(kho, '_DAU-NAO', 'Nhat-ky', 'may-chu.dau'), encoding='utf-8') as f:
            self.assertEqual(json.load(f)['pid'], 1)
