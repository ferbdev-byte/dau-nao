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
        self._cu = (ph.DA_TAT_SACH.is_set(), json.loads(json.dumps(ph.KQ)), dict(gat._CHO), dict(gat._BAO), dict(ph._LUC), dict(ph.BAN))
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
        gat._BAO.update(self._cu[3])
        ph._LUC.update(self._cu[4])
        ph.BAN.update(self._cu[5])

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

    def test_dau_hong_giua_chung_van_tat_sach_dung_cau_truc(self):
        """Review gộp B22-1 NÊN SỬA 3: dấu chạy trên đĩa hỏng giữa chừng (sửa tay, ổ lỗi): nhịp và ghi_tat_sach vẫn ghi luc_bat của lần chạy
        này (giữ trong bộ nhớ), dấu tat-sach đúng cấu trúc, lần khởi động sau không báo tắt không sạch oan."""
        ph = mc.phuc_hoi
        ph.bat_dau(time.monotonic(), kho=self.d)
        luc = self.dau()['luc_bat']
        for ham in (ph.nhip_mot, ph.ghi_tat_sach):
            with open(ph.DAU, 'wb') as f:
                f.write(b'{"h')
            ham()
            self.assertEqual(self.dau()['luc_bat'], luc, ham.__name__)
        self.assertEqual(self.dau()['trang'], 'tat-sach')
        self.assertTrue(ph._dau_dung(self.dau()))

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
        self.assertEqual(src.count('os._exit(0)'), 3)       # kéo bản mới, tự về main, quay về sau khi máy sập giữa lúc kiểm (B231)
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

    def test_nap_loi_co_so_that_thi_ban_truoc_loi_con_de_xem(self):
        """Codex gói 2 NÊN SỬA (FR-038): một bước nạp ném lỗi trên sổ thật (quan-ly-hoi-chu.json có dữ liệu): máy chủ chạy tiếp với mặc định,
        và sau lần ghi kế tiếp của phần đó, bản dữ liệu trước lỗi vẫn còn để xem (thành .bak, đúng byte)."""
        ph, ql = mc.phuc_hoi, mc.quan_ly
        cu = (set(srv.QL['da_hoi']), dict(srv.QL['luc']), dict(srv.QL['mo_ta']))

        def tra():
            for k, v in zip(('da_hoi', 'luc', 'mo_ta'), cu):
                srv.QL[k].clear()
                srv.QL[k].update(v)
        self.addCleanup(tra)
        p = srv.QL_FILE
        goc = json.dumps({'v': 1, 'hoi': {'viec-cu': time.time()}, 'mo_ta': {'viec-cu': ['An', 'Việc cũ', time.time()]}}, ensure_ascii=False).encode('utf-8')
        with open(p, 'wb') as f:
            f.write(goc)
        self.addCleanup(lambda: [os.remove(x) for x in (p, p + '.bak') if os.path.exists(x)])
        with mock.patch.object(ph, 'logerr'), mock.patch.object(ql.gat, 'doc_json', side_effect=RuntimeError('lỗi nạp')):
            ph.nap_buoc('ql_nap', ql.ql_nap)
        self.assertEqual(ph.KQ['nap_loi'], ['ql_nap'])
        with ql.ql_hoi_lock:
            srv.QL['da_hoi'].add('viec-moi')
            srv.ql_ghi_hoi()
        with open(p + '.bak', 'rb') as f:
            self.assertEqual(f.read(), goc)                                    # bản trước lỗi còn nguyên để xem
        with open(p, encoding='utf-8') as f:
            self.assertIn('viec-moi', json.load(f)['hoi'])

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
        """Cả tạm cạnh đích trong cây repo (khi không đặt được .dang-ghi, review M v2 NÊN SỬA 4): sập đúng lúc đó không làm git status bẩn."""
        for t in ('.dang-ghi/so.json.1.2.dang-ghi.tmp', 'app/may-chu.txt.70000001.3.dang-ghi.tmp', 'doi-hinh.md.17.1.dang-ghi.tmp'):
            try:
                r = subprocess.run(['git', 'check-ignore', '--no-index', '-v', t], cwd=GOC, capture_output=True, text=True)
            except OSError:
                self.skipTest('máy này không có git')
            self.assertEqual(r.returncode, 0, (t, r.stderr))
            self.assertIn('dang-ghi', r.stdout)


class PhucHoiBanThuHai(unittest.TestCase):
    _BOC = r'''
import json, os, runpy, sys
kho, nhat, ma = sys.argv[1], sys.argv[2], sys.argv[3]
mo = []
def moc(su, tham):
    if su == 'open' and isinstance(tham[0], str):
        p = os.path.abspath(tham[0])
        if os.path.normcase(p).startswith(os.path.normcase(kho) + os.sep):
            mo.append([os.path.relpath(p, kho), str(tham[1])])
sys.addaudithook(moc)
sys.argv = [os.path.join(ma, 'server.py')]
try:
    runpy.run_path(sys.argv[0], run_name='__main__')
finally:
    with open(nhat, 'w', encoding='utf-8') as f:
        json.dump(mo, f)
'''

    def test_khong_giu_duoc_cong_thi_khong_doc_khong_ghi(self):
        """Bản server.py thứ hai không giữ được cổng thì thoát ngay: không đặt chỗ tạm, không ghi dấu chạy, không mở để đọc sổ nào trong
        Nhat-ky (gồm tu-phat-hanh.json: Codex gói 1 mục 11, nạp mô-đun không đọc sổ), không mở để ghi tệp nào trong kho mẫu. Chạy bản chép mã
        trong thư mục tạm (Codex gói 2 mục 4: không chạy thẳng HERE/server.py), môi trường con chỉ có các biến cần, không proxy kế thừa."""
        goc = tempfile.mkdtemp(prefix='ph-hai-', dir=TMP)
        kho = os.path.join(goc, 'Kho')
        nk = os.path.join(kho, '_DAU-NAO', 'Nhat-ky')
        os.makedirs(nk)
        viet(os.path.join(nk, 'may-chu.dau'), '{"v": 1, "trang": "dang-chay", "pid": 1}')
        viet(os.path.join(nk, 'tu-phat-hanh.json'), '{"luot": {}, "phat": {}}')
        ma = os.path.join(goc, 'ma')
        shutil.copytree(os.path.join(HERE, 'thienkhu'), os.path.join(ma, 'thienkhu'), ignore=shutil.ignore_patterns('__pycache__'))
        shutil.copy2(os.path.join(HERE, 'server.py'), ma)
        boc, nhat = os.path.join(goc, 'boc.py'), os.path.join(goc, 'mo.json')
        viet(boc, self._BOC)
        s = socket.socket()
        s.bind(('127.0.0.1', 0))
        s.listen(1)
        self.addCleanup(s.close)
        moi = {k: v for k, v in os.environ.items() if k.upper() in ('SYSTEMROOT', 'SYSTEMDRIVE', 'WINDIR', 'PATH', 'PATHEXT', 'COMSPEC', 'TEMP', 'TMP')}
        moi.update(DAUNAO_KHO=kho, DAUNAO_PORT=str(s.getsockname()[1]), APPDATA=goc, LOCALAPPDATA=goc, USERPROFILE=goc, HOME=goc,
                   THIENKHU_AUTO_UPDATE='0', HTTP_PROXY='http://127.0.0.1:9', HTTPS_PROXY='http://127.0.0.1:9', NO_PROXY='127.0.0.1,localhost',
                   PYTHONDONTWRITEBYTECODE='1', PYTHONIOENCODING='utf-8')
        truoc = sorted(os.path.relpath(os.path.join(t, f), kho) for t, _, fs in os.walk(kho) for f in fs)
        r = subprocess.run([sys.executable, '-I', boc, kho, nhat, ma], env=moi, cwd=goc, capture_output=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        sau = sorted(os.path.relpath(os.path.join(t, f), kho) for t, _, fs in os.walk(kho) for f in fs)
        self.assertEqual(sau, truoc)
        self.assertFalse(os.path.exists(os.path.join(kho, '_DAU-NAO', '.dang-ghi')))
        with open(os.path.join(nk, 'may-chu.dau'), encoding='utf-8') as f:
            self.assertEqual(json.load(f)['pid'], 1)
        with open(nhat, encoding='utf-8') as f:
            mo = json.load(f)
        self.assertEqual([m for m in mo if m[0].lower().startswith(os.path.join('_dau-nao', 'nhat-ky').lower())], [])
        self.assertEqual([m for m in mo if any(c in m[1] for c in 'wax+')], [])


class PhucHoiKhoiDong(_PhucHoiCho):
    """Bước phục hồi lúc khởi động trên kho mẫu (quickstart §2): dọn tệp tạm của máy chủ, lấy lại sổ hỏng trước mọi bước nạp, không đụng
    thư mục nào khác, ghi phuc-hoi.json và báo đúng một lần."""

    def setUp(self):
        super().setUp()
        self.bao, self.tin = [], []
        for ten, ham in (('emit', lambda k, t, **kw: self.bao.append((k, t))), ('notify', lambda t: self.tin.append(t))):
            p = mock.patch.object(mc.phuc_hoi, ten, ham)
            p.start()
            self.addCleanup(p.stop)
        self.tam = os.path.join(self.d, '_DAU-NAO', '.dang-ghi')
        self.cu = time.time() - 3600

    def dat(self, p, b, cu=True):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f:
            f.write(b)
        if cu:
            os.utime(p, (self.cu, self.cu))
        return p

    def kho_mau(self, trang='dang-chay'):
        nk = self.nk
        self.dat(os.path.join(nk, 'may-chu.dau'), json.dumps({'v': 1, 'trang': trang, 'pid': 1, 'luc_bat': self.cu - 60, 'nhip': self.cu}).encode())
        self.dat(os.path.join(nk, 'lich.json'), b'[{"id": "l')                                          # hỏng, có .bak
        self.dat(os.path.join(nk, 'lich.json.bak'), b'[{"id": "l1"}]')
        self.dat(os.path.join(nk, 'bao-thieu.json'), b'')                                               # hỏng (rỗng), không .bak
        self.dat(os.path.join(nk, 'sao-luu.dang-chay'), b'{"pid": 999999, "dich": "cloud"}')
        self.dat(os.path.join(nk, 'goi-ai.json.tam'), b'{"ngay"')                                       # tên tạm cũ của sổ chưa có: không dọn
        self.dat(os.path.join(nk, 'lay-lai.json'), b'{"tb": {}}')
        self.dat(os.path.join(nk, 'lay-lai.json.tam'), b'{"tb"')                                        # tên tạm cũ của sổ đang có: dọn
        self.dat(os.path.join(self.tam, 'lich.json.70000001.7.dang-ghi.tmp'), b'[')                          # tạm mới đúng mẫu: dọn
        os.makedirs(os.path.join(self.tam, 'ky-nang.70000001.8.dang-ghi.tmp', 'con'))                       # thư mục tạm đúng mẫu: dọn
        os.utime(os.path.join(self.tam, 'ky-nang.70000001.8.dang-ghi.tmp'), (self.cu, self.cu))
        self.dat(os.path.join(self.tam, 'la.dang-ghi.tmp'), b'x')                                       # tệp lạ cùng đuôi: còn
        self.dat(os.path.join(self.tam, 'moi.json.70000001.9.dang-ghi.tmp'), b'x', cu=False)               # mới hơn lúc tiến trình chạy: còn
        khac = []
        for d in ('Nhan-vien/An', 'Chung/Claude', '_DAU-NAO/Cho-xoa', 'Luu-tru/_Drive', '_DAU-NAO/van-phong'):
            for ten, b in (('so.json.70000001.1.dang-ghi.tmp', b'giu'), ('so.json.tam', b'giu'), ('so.json', b'{"giu": 1}')):
                khac.append(self.dat(os.path.join(self.d, *d.split('/'), ten), b))
        return khac

    def chay(self, han=None):
        ph = mc.phuc_hoi
        time.sleep(0.05)
        t0 = time.monotonic()
        ph.bat_dau(t0 - 0.02, kho=self.d)
        time.sleep(0.05)
        os.utime(os.path.join(self.tam, 'moi.json.70000001.9.dang-ghi.tmp'), None)        # tệp tạm của chính lần chạy này: không dọn
        ph.khoi_dong(han=han)
        return ph.xong_khoi_dong(t0)

    def tam_con(self):
        return sorted(os.listdir(self.tam))

    def test_don_chi_tep_thuong_khong_theo_lien_ket(self):
        """Codex gói 1 mục 4 (T019), gói 2 mục 9: nhánh tên tạm cũ trong Nhat-ky chỉ nhận tệp thường có tệp gốc là tệp thường, không bao giờ
        xoá cả cây một thư mục trùng mẫu. Tạm thật vẫn dọn. Ca junction trong .dang-ghi tách riêng (test_junction_trong_dang_ghi_khong_theo)."""
        self.dat(os.path.join(self.nk, 'may-chu.dau'), b'{"v": 1, "trang": "tat-sach", "pid": 1, "luc_bat": 1, "nhip": 1}')
        self.dat(os.path.join(self.nk, 'hoso'), b'goc')
        q = self.dat(os.path.join(self.nk, 'hoso.tmp', 'quan-trong.txt'), b'giu')                    # thư mục trùng mẫu tên cũ
        os.utime(os.path.dirname(q), (self.cu, self.cu))
        os.makedirs(os.path.join(self.nk, 'thu-muc'))
        r = self.dat(os.path.join(self.nk, 'thu-muc.tam'), b'giu')                                    # tệp gốc là thư mục: không phải tạm
        that = self.dat(os.path.join(self.nk, 'so.json.tmp'), b'{')
        self.dat(os.path.join(self.nk, 'so.json'), b'{}')
        self.dat(os.path.join(self.tam, 'moi.json.70000001.9.dang-ghi.tmp'), b'x', cu=False)
        self.chay()
        self.assertTrue(os.path.isfile(q), 'thư mục trùng mẫu tên tạm cũ bị xoá')
        self.assertTrue(os.path.isfile(r))
        self.assertFalse(os.path.exists(that))                                                         # tạm cũ thật vẫn dọn
        self.assertEqual(mc.phuc_hoi.KQ['tam_don'], 1)

    def test_khong_don_tam_cua_tien_trinh_con_song(self):
        """Review gộp B22-1 NÊN SỬA 1: tạm mang giờ sửa cũ (copy2, copystat giữ giờ của nguồn) mà tên mang số tiến trình của chính máy chủ
        hay của một tiến trình còn sống (phat-hanh.py chạy cùng lúc) thì không dọn; tạm của tiến trình đã chết vẫn dọn."""
        self.dat(os.path.join(self.nk, 'may-chu.dau'), b'{"v": 1, "trang": "tat-sach", "pid": 1, "luc_bat": 1, "nhip": 1}')
        con = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])
        self.addCleanup(lambda: (con.kill(), con.wait()))
        cua_minh = self.dat(os.path.join(self.tam, 'a.json.%d.1.dang-ghi.tmp' % os.getpid()), b'x')
        cua_con = self.dat(os.path.join(self.tam, 'Tram.exe.%d.2.dang-ghi.tmp' % con.pid), b'x')
        chet = self.dat(os.path.join(self.tam, 'c.json.70000001.3.dang-ghi.tmp'), b'x')          # số không thể có (test_so_tien_trinh_gia_khong_co)
        self.dat(os.path.join(self.tam, 'moi.json.70000001.9.dang-ghi.tmp'), b'x', cu=False)
        self.chay()
        self.assertTrue(os.path.exists(cua_minh), 'xoá tạm của chính máy chủ')
        self.assertTrue(os.path.exists(cua_con), 'xoá tạm của tiến trình còn sống')
        self.assertFalse(os.path.exists(chet))

    def test_so_tien_trinh_gia_khong_co(self):
        """B231: tạm giả của lớp này mang số 70000001, phải là tiến trình đã chết trên mọi máy. Số cũ 4242 bị Windows bỏ hai bit thấp thành 4240;
        sau lần khởi động lại 24/12 số 4240 thuộc một dịch vụ từ chối quyền hỏi (lỗi 5), _song coi là còn sống, 10 bài hỏng và Host không nhận
        bản mới. 70000001 nằm ngoài dải số Windows cấp (thử trên Host: OpenProcess trả lỗi 87) và trên giới hạn số tiến trình của Linux (2^22)."""
        self.assertFalse(mc.phuc_hoi._song(70000001), 'số tiến trình giả trùng một tiến trình đang chạy')

    def test_junction_trong_dang_ghi_khong_theo(self):
        """Codex gói 1 mục 4, gói 2 mục 9; tách riêng theo Codex lượt 2 gói 2b NÊN SỬA: một mục trong .dang-ghi trùng mẫu tạm mà là junction
        (Windows) hay liên kết tượng trưng tới thư mục nhân viên: bước dọn không đi theo, không gỡ, không tính là tạm đã dọn; thư mục đích và
        tệp trong đó giữ nguyên byte và cờ chỉ đọc. Không tạo được junction thì bài báo BỎ QUA (skip), không tính là đã kiểm."""
        import stat
        self.dat(os.path.join(self.nk, 'may-chu.dau'), b'{"v": 1, "trang": "tat-sach", "pid": 1, "luc_bat": 1, "nhip": 1}')
        dich = os.path.join(self.d, 'Nhan-vien', 'An', 'Bao-ve')
        bv = self.dat(os.path.join(dich, 'Hop dong.txt'), b'cua nhan vien')
        os.chmod(bv, stat.S_IREAD)
        self.addCleanup(os.chmod, bv, stat.S_IWRITE | stat.S_IREAD)
        lk = os.path.join(self.tam, 'nhanh.70000001.3.dang-ghi.tmp')
        os.makedirs(self.tam, exist_ok=True)
        if os.name == 'nt':
            kq = subprocess.run(['cmd', '/c', 'mklink', '/J', lk, dich], capture_output=True)
            if kq.returncode != 0 or not os.path.isjunction(lk):
                self.skipTest('không tạo được junction (mklink mã %d): ca junction chưa kiểm' % kq.returncode)
        else:
            os.symlink(dich, lk)
        os.utime(dich, (self.cu, self.cu))
        self.dat(os.path.join(self.tam, 'moi.json.70000001.9.dang-ghi.tmp'), b'x', cu=False)
        truoc = (os.stat(bv).st_mode, os.stat(dich).st_mode)
        self.chay()
        self.assertTrue(os.path.lexists(lk), 'liên kết trong .dang-ghi bị gỡ')
        self.assertEqual(os.listdir(dich), ['Hop dong.txt'])
        with open(bv, 'rb') as f:
            self.assertEqual(f.read(), b'cua nhan vien')
        self.assertEqual((os.stat(bv).st_mode, os.stat(dich).st_mode), truoc)
        self.assertEqual(mc.phuc_hoi.KQ['tam_don'], 0)                                                 # liên kết không tính là tạm đã dọn

    def test_tat_khong_sach_thi_don_lay_lai_va_bao_mot_lan(self):
        import stat
        khac = self.kho_mau()
        for p in khac[::2]:                                                                             # một nửa mang cờ chỉ đọc
            os.chmod(p, stat.S_IREAD)
        self.addCleanup(lambda: [os.chmod(p, stat.S_IWRITE | stat.S_IREAD) for p in khac if os.path.exists(p)])

        def anh(p):
            with open(p, 'rb') as f:
                return f.read(), os.stat(p).st_mode, os.stat(p).st_mtime_ns
        truoc = {p: anh(p) for p in khac}
        self.assertTrue(self.chay())
        ph = mc.phuc_hoi
        self.assertEqual(self.tam_con(), ['la.dang-ghi.tmp', 'moi.json.70000001.9.dang-ghi.tmp'])
        self.assertFalse(os.path.exists(os.path.join(self.nk, 'lay-lai.json.tam')))
        self.assertTrue(os.path.exists(os.path.join(self.nk, 'goi-ai.json.tam')))
        with open(os.path.join(self.nk, 'lich.json'), 'rb') as f:
            self.assertEqual(json.loads(f.read()), [{'id': 'l1'}])                                     # lấy lại trước mọi bước nạp
        hong = sorted(t.split('.hong-')[0] for t in os.listdir(self.nk) if '.hong-' in t)
        self.assertEqual(hong, ['bao-thieu.json', 'lich.json'])
        with open(os.path.join(self.nk, 'sao-luu.dang-chay'), 'rb') as f:
            self.assertEqual(f.read(), b'{"pid": 999999, "dich": "cloud"}')                             # dấu lượt sao lưu: không đụng
        for p in khac:                                                                                  # ngoài .dang-ghi và Nhat-ky: còn nguyên
            self.assertEqual(anh(p), truoc[p], p)                                                       # byte, cờ, giờ sửa (Codex gói 2 mục 9)
        with open(os.path.join(self.nk, 'phuc-hoi.json'), encoding='utf-8') as f:
            kq = json.load(f)
        self.assertEqual(set(kq), {'v', 'luc', 'truoc', 'windows', 'nhip_cuoi', 'giay', 'giay_san_sang', 'dang', 'tam_don', 'lay_bak', 'chua_lay_lai',
                                   'nap_loi', 'loi', 'luc_bao', 'cho_tam'})
        self.assertIsNone(kq['luc_bao'])                                                                # chưa có báo lúc đang chạy
        self.assertEqual((kq['truoc'], kq['tam_don'], kq['chua_lay_lai'], kq['nap_loi'], kq['dang']), ('khong-sach', 3, ['bao-thieu.json'], [], False))
        self.assertEqual([x['tep'] for x in kq['lay_bak']], ['lich.json'])
        self.assertIn(kq['windows'], ('khoi-dong-lai', 'chi-may-chu'))
        self.assertIsInstance(kq['giay_san_sang'], float)
        self.assertEqual([k for k, _ in self.bao], ['phuc_hoi'])                                        # một sự kiện, một tin báo
        self.assertEqual(len(self.tin), 1)
        self.assertIn('Máy chủ tắt không sạch lúc', self.bao[0][1])
        self.assertIn('Chưa lấy lại được: bao-thieu.json', self.bao[0][1])
        self.assertEqual(ph.ping(), 'xong')
        self.assertEqual(ph.trang_thai()['truoc'], 'khong-sach')
        self.assertEqual(self.dau()['trang'], 'dang-chay')

    def test_mot_buoc_nap_loi_thi_bao_muc_xau(self):
        self.kho_mau(trang='tat-sach')
        ph = mc.phuc_hoi
        time.sleep(0.05)
        t0 = time.monotonic()
        ph.bat_dau(t0, kho=self.d)
        ph.khoi_dong()
        with mock.patch.object(ph, 'logerr'):
            ph.nap_buoc('ql_nap', lambda: 1 / 0)
        self.assertTrue(ph.xong_khoi_dong(t0))
        self.assertEqual(ph.trang_thai()['nap_loi'], ['ql_nap'])
        self.assertIn('Không nạp được ql_nap lúc khởi động', self.bao[0][1])

    def test_tat_sach_van_don_tam_ma_khong_bao(self):
        self.kho_mau(trang='tat-sach')
        self.assertFalse(self.chay())
        self.assertEqual(self.tam_con(), ['la.dang-ghi.tmp', 'moi.json.70000001.9.dang-ghi.tmp'])
        with open(os.path.join(self.nk, 'lich.json'), 'rb') as f:
            self.assertEqual(f.read(), b'[{"id": "l')                                                   # tắt sạch: không kiểm sổ
        self.assertFalse(os.path.exists(os.path.join(self.nk, 'phuc-hoi.json')))
        self.assertEqual((self.bao, self.tin), ([], []))
        self.assertEqual(mc.phuc_hoi.ping(), 'khong')

    def test_het_han_thi_don_chay_nen_con_so_da_lay_lai(self):
        """Hạn dọn rất nhỏ: phần dọn còn lại chạy nền (/api/ping báo dang), sổ quan trọng vẫn lấy lại xong trước khi khoi_dong trả về."""
        self.kho_mau()
        nen = []
        with mock.patch.object(mc.phuc_hoi.vong, 'chay', lambda ten, ham, *a: nen.append((ten, ham, a))):
            self.chay(han=-1)
        with open(os.path.join(self.nk, 'lich.json'), 'rb') as f:
            self.assertEqual(json.loads(f.read()), [{'id': 'l1'}])
        self.assertEqual([x[0] for x in nen], ['phuc_hoi'])
        r = json.loads(urllib.request.urlopen(BASE + '/api/ping', timeout=10).read())
        self.assertEqual((r['app'], r['phuc_hoi']), ('thien-khu', 'dang'))
        self.assertTrue(json.loads(urllib.request.urlopen(BASE + '/api/state', timeout=10).read())['phuc_hoi']['dang'])
        nen[0][1](*nen[0][2])
        self.assertEqual(self.tam_con(), ['la.dang-ghi.tmp', 'moi.json.70000001.9.dang-ghi.tmp'])
        self.assertEqual(json.loads(urllib.request.urlopen(BASE + '/api/ping', timeout=10).read())['phuc_hoi'], 'xong')
        with open(os.path.join(self.nk, 'phuc-hoi.json'), encoding='utf-8') as f:
            kq = json.load(f)
        self.assertEqual((kq['dang'], kq['tam_don']), (False, 3))

    @kieu_windows()
    def test_khong_thay_duoc_so_hong_thi_khong_bao_nguyen_ven(self):
        """Codex gói 1 mục 7 (T018): lúc khởi động, sổ hỏng có .bak mà bản chính chỉ đọc (không thay được): tên sổ vào chua_lay_lai, mục Cần
        để ý mức cao, câu báo không viết "Dữ liệu nguyên vẹn, không phải sửa gì"."""
        import stat
        self.dat(os.path.join(self.nk, 'may-chu.dau'), json.dumps({'v': 1, 'trang': 'dang-chay', 'pid': 1, 'luc_bat': self.cu - 60, 'nhip': self.cu}).encode())
        p = self.dat(os.path.join(self.nk, 'lich.json'), b'[{"id": "l')
        self.dat(os.path.join(self.nk, 'lich.json.bak'), b'[{"id": "l1"}]')
        os.chmod(p, stat.S_IREAD)
        self.addCleanup(os.chmod, p, stat.S_IWRITE | stat.S_IREAD)
        self.dat(os.path.join(self.tam, 'moi.json.70000001.9.dang-ghi.tmp'), b'x', cu=False)
        self.assertTrue(self.chay())
        self.assertEqual(mc.phuc_hoi.KQ['chua_lay_lai'], ['lich.json'])
        c = mc.phuc_hoi.cau_bao(mc.phuc_hoi.KQ)
        self.assertIn('Chưa lấy lại được: lich.json', c)
        self.assertNotIn('nguyên vẹn', c)
        (w,) = mien.phuc_hoi_can_de_y(mc.phuc_hoi.trang_thai(), time.time())
        self.assertEqual(w['muc'], mien.CAO)

    def test_so_khong_doc_duoc_hay_khong_giu_duoc_ban_hong_thi_muc_cao(self):
        """Codex lượt 2 gói 1b mục 5: lúc khởi động, sổ không mở đọc được (lỗi khác "không có tệp") và sổ sao lưu hỏng mà không chép được bản
        hỏng (chỉ dùng .bak trong bộ nhớ): cả hai tên vào chua_lay_lai, mục Cần để ý mức cao, câu không viết "nguyên vẹn" và nhắc kiểm lại
        quyết định tắt sao lưu tự động."""
        self.dat(os.path.join(self.nk, 'may-chu.dau'), json.dumps({'v': 1, 'trang': 'dang-chay', 'pid': 1, 'luc_bat': self.cu - 60, 'nhip': self.cu}).encode())
        lich = self.dat(os.path.join(self.nk, 'lich.json'), b'[{"id": "l1"}]')
        self.dat(os.path.join(self.nk, 'sao-luu.json'), b'{"h')
        self.dat(os.path.join(self.nk, 'sao-luu.json.bak'), b'{"tu_dong": false}')
        self.dat(os.path.join(self.tam, 'moi.json.70000001.9.dang-ghi.tmp'), b'x', cu=False)
        gat = mc.phuc_hoi.gat
        that = gat._doc_byte

        def doc(q):
            if os.path.normcase(os.path.abspath(q)) == os.path.normcase(os.path.abspath(lich)):
                raise PermissionError(13, 'đang bị giữ')
            return that(q)
        with mock.patch.object(gat, '_doc_byte', doc), mock.patch.object(gat, '_giu_hong', side_effect=OSError(28, 'đầy')):
            self.assertTrue(self.chay())
        self.assertEqual(sorted(mc.phuc_hoi.KQ['chua_lay_lai']), ['lich.json', 'sao-luu.json'])
        c = mc.phuc_hoi.cau_bao(mc.phuc_hoi.KQ)
        self.assertNotIn('nguyên vẹn', c)
        self.assertIn('tắt sao lưu tự động', c)
        (w,) = mien.phuc_hoi_can_de_y(mc.phuc_hoi.trang_thai(), time.time())
        self.assertEqual(w['muc'], mien.CAO)
        self.assertIn('kiểm lại', w['goi_y'])

    def test_khong_tao_duoc_dang_ghi_thi_bao_va_khong_chup_trong_nhat_ky(self):
        """Codex gói 1 mục 3 (T017), gói 2 mục 9: không tạo được .dang-ghi (một tệp chiếm tên): máy chủ vẫn lên, báo rõ (phuc-hoi.json
        cho_tam=false, tin, mục Cần để ý mức cao); bản chụp sổ mục lục chưa lọc không bao giờ dựng cạnh đích trong Nhat-ky: bỏ lượt chụp,
        không có tệp tạm nào trong Nhat-ky, bản chụp cũ (đã lọc) giữ nguyên byte."""
        self.dat(os.path.join(self.nk, 'may-chu.dau'), b'{"v": 1, "trang": "tat-sach", "pid": 1, "luc_bat": 1, "nhip": 1}')
        self.dat(self.tam, b'tep chiem ten .dang-ghi')                                         # .dang-ghi là một tệp: không tạo được thư mục
        db = os.path.join(self.nk, 'muc-luc.db')
        c = tai_lieu.mo(db)
        c.close()
        anh = self.dat(tai_lieu.anh_cua(db), b'ban chup cu da loc')
        ph, t0 = mc.phuc_hoi, time.monotonic()
        ph.bat_dau(t0 - 0.02, kho=self.d)
        ph.khoi_dong()
        self.assertTrue(ph.xong_khoi_dong(t0))
        self.assertIs(mc.phuc_hoi.KQ['cho_tam'], False)
        self.assertEqual(len(self.tin), 1)
        (w,) = mien.phuc_hoi_can_de_y(mc.phuc_hoi.trang_thai(), time.time())
        self.assertEqual(w['muc'], mien.CAO)
        self.assertIn('.dang-ghi', w['text'])
        truoc = sorted(os.listdir(self.nk))
        self.assertRaises(OSError, tai_lieu.chup, db)
        self.assertEqual(sorted(os.listdir(self.nk)), truoc)
        with open(anh, 'rb') as f:
            self.assertEqual(f.read(), b'ban chup cu da loc')

    def test_dang_ghi_co_ma_khong_tao_duoc_tep_thi_khong_chup_o_nhat_ky(self):
        """Codex lượt 2 gói 1b mục 3 (phần nhận), gói 2b mục 6: .dang-ghi đã có mà không tạo được tệp trong đó: lúc khởi động báo cho_tam=false
        (không chỉ makedirs). Bước chuẩn bị sao lưu thật (sao_luu.truoc_chep) không để SQLite mở bản chụp hay tạm của nó (quan sát
        sqlite3.connect trong lúc chụp); gọi thẳng tai_lieu.chup không tham số cũng từ chối; bản chụp cũ giữ nguyên byte."""
        self.dat(os.path.join(self.nk, 'may-chu.dau'), b'{"v": 1, "trang": "tat-sach", "pid": 1, "luc_bat": 1, "nhip": 1}')
        os.makedirs(self.tam)
        db = os.path.join(self.nk, 'muc-luc.db')
        c = tai_lieu.mo(db)
        c.close()
        anh = self.dat(tai_lieu.anh_cua(db), b'ban chup cu da loc')
        goc, mo_that = os.path.normcase(os.path.abspath(self.tam)) + os.sep, os.open

        def mo(p, *a, **k):
            if os.path.normcase(os.path.abspath(p)).startswith(goc):
                raise PermissionError(13, 'không có quyền tạo tệp')
            return mo_that(p, *a, **k)
        ph, t0 = mc.phuc_hoi, time.monotonic()
        with mock.patch('os.open', mo):
            ph.bat_dau(t0 - 0.02, kho=self.d)
        self.assertIs(ph.KQ['cho_tam'], False)
        self.assertEqual(os.listdir(self.tam), [])
        da_mo, ket_noi = [], tai_lieu.sqlite3.connect
        with mock.patch.object(tai_lieu.sqlite3, 'connect', lambda p, *a, **k: da_mo.append(str(p)) or ket_noi(p, *a, **k)), \
                mock.patch.object(mc.sao_luu, 'LOG_DIR', self.nk):
            chu, _bo = mc.sao_luu.truoc_chep()
            self.assertRaises(OSError, tai_lieu.chup, db)
        self.assertIn('chưa chụp được sổ mục lục', chu)
        self.assertEqual([p for p in da_mo if os.path.basename(anh) in p], [])
        self.assertEqual([t for t in os.listdir(self.nk) if t.endswith('.tmp')], [])
        with open(anh, 'rb') as f:
            self.assertEqual(f.read(), b'ban chup cu da loc')

    def test_khoi_dong_sach_khong_mang_lai_lan_sap_truoc(self):
        """Codex gói 1 mục 12: phuc-hoi.json của lần sập trước (chưa quá 24 giờ) không được gọi là "lần khởi động gần nhất" sau một lần khởi
        động sạch: trạng thái chỉ là kết quả của lần chạy này (không có gì để báo thì None)."""
        self.dat(os.path.join(self.nk, 'phuc-hoi.json'), json.dumps({'v': 1, 'luc': time.time() - 3600, 'truoc': 'khong-sach', 'windows': 'khong-ro',
                 'nhip_cuoi': time.time() - 4000, 'giay': 0.1, 'giay_san_sang': 1.0, 'dang': False, 'tam_don': 0, 'lay_bak': [],
                 'chua_lay_lai': [], 'nap_loi': [], 'loi': 0}).encode())
        self.dat(os.path.join(self.nk, 'may-chu.dau'), b'{"v": 1, "trang": "tat-sach", "pid": 1, "luc_bat": 1, "nhip": 1}')
        self.dat(os.path.join(self.tam, 'moi.json.70000001.9.dang-ghi.tmp'), b'x', cu=False)
        self.assertFalse(self.chay())
        self.assertIsNone(mc.phuc_hoi.trang_thai())
        self.assertEqual(mien.phuc_hoi_can_de_y(mc.phuc_hoi.trang_thai(), time.time()), [])

    def test_dau_thieu_truong_thi_coi_la_tat_khong_sach(self):
        """Codex gói 1 mục 12: dấu chạy có chữ tat-sach mà sai cấu trúc (thiếu pid, nhịp; v lạ) không đủ để bỏ qua bước kiểm sổ."""
        for dau in (b'{"trang": "tat-sach"}', b'{"v": 1, "trang": "tat-sach", "pid": "x", "luc_bat": 1, "nhip": 1}',
                    b'{"v": 9, "trang": "tat-sach", "pid": 1, "luc_bat": 1, "nhip": 1}'):
            self.dat(os.path.join(self.nk, 'may-chu.dau'), dau)
            self.dat(os.path.join(self.tam, 'moi.json.70000001.9.dang-ghi.tmp'), b'x', cu=False)
            self.chay()
            self.assertEqual(mc.phuc_hoi.KQ['truoc'], 'khong-sach', dau)

    def test_goc_dang_ghi_la_junction_thi_khong_duyet(self):
        """Codex lượt 2 gói 1b mục 2: .dang-ghi tự nó là junction tới thư mục khác thì bước dọn không duyệt vào (tệp trùng mẫu tạm bên đích còn)."""
        if os.name != 'nt':
            self.skipTest('junction chỉ có trên Windows')
        self.dat(os.path.join(self.nk, 'may-chu.dau'), b'{"v": 1, "trang": "tat-sach", "pid": 1, "luc_bat": 1, "nhip": 1}')
        dich = os.path.join(self.d, 'Nhan-vien', 'An', 'Bao-ve')
        q = self.dat(os.path.join(dich, 'so.json.70000001.1.dang-ghi.tmp'), b'cua nhan vien')
        if subprocess.run(['cmd', '/c', 'mklink', '/J', self.tam, dich], capture_output=True).returncode != 0:
            self.skipTest('máy không tạo được junction')
        self.addCleanup(lambda: os.path.isdir(self.tam) and os.rmdir(self.tam))
        ph, t0 = mc.phuc_hoi, time.monotonic()
        ph.bat_dau(t0 - 0.02, kho=self.d)
        ph.khoi_dong()
        self.assertTrue(os.path.isfile(q), 'bước dọn duyệt vào gốc là junction')

    def test_ten_cu_thanh_thu_muc_luc_xoa_thi_khong_xoa_cay(self):
        """Codex lượt 2 gói 1b mục 2: tên tạm cũ trong Nhat-ky là tệp thường lúc liệt kê nhưng thành thư mục lúc xoá (phần chạy nền): nhánh tên cũ
        chỉ xoá tệp thường (os.remove), không rmtree."""
        self.dat(os.path.join(self.nk, 'hoso'), b'goc')
        p = self.dat(os.path.join(self.nk, 'hoso.tmp'), b'tam')
        ph = mc.phuc_hoi
        cu_luc = dict(ph._LUC)
        self.addCleanup(ph._LUC.update, cu_luc)
        ph._LUC['chay'] = time.time()
        that = ph._ds_tam

        def doi():
            for x in that():
                q = x[0] if isinstance(x, tuple) else x
                if q and q.endswith('hoso.tmp'):
                    os.remove(p)
                    self.dat(os.path.join(p, 'quan-trong.txt'), b'giu')
                yield x
        ph._don(doi())
        self.assertTrue(os.path.isfile(os.path.join(p, 'quan-trong.txt')))

    def test_dau_sai_kieu_va_gio_ngoai_khoang(self):
        """Codex lượt 2 gói 1b mục 8: v=true (True == 1) hay nhip ngoài khoảng giờ biểu diễn được là dấu hỏng (tắt không sạch); câu báo với giờ
        ngoài khoảng không ném lỗi (sự kiện và tin vẫn đi)."""
        for dau in (b'{"v": true, "trang": "tat-sach", "pid": 1, "luc_bat": 1, "nhip": 1}', b'{"v": 1, "trang": "tat-sach", "pid": 1, "luc_bat": 1, "nhip": 1e20}',
                    b'{"v": 1, "trang": "tat-sach", "pid": true, "luc_bat": 1, "nhip": 1}'):
            self.dat(os.path.join(self.nk, 'may-chu.dau'), dau)
            self.dat(os.path.join(self.tam, 'moi.json.70000001.9.dang-ghi.tmp'), b'x', cu=False)
            self.chay()
            self.assertEqual(mc.phuc_hoi.KQ['truoc'], 'khong-sach', dau)
        c = mien.phuc_hoi_cau({'truoc': 'khong-sach', 'nhip_cuoi': 1e20, 'lay_bak': [{'tep': 'a.json', 'bak_luc': 1e20}]})
        self.assertIn('không rõ giờ', c)

    def test_cong_bo_ket_qua_dung_thu_tu(self):
        """Codex lượt 2 gói 1b mục 8: hai lần công bố kết quả phục hồi xen nhau (lần trước ghi tệp chậm) thì /api/state giữ kết quả mới nhất."""
        import threading as th
        ph = mc.phuc_hoi
        cu = (dict(ph.KQ), dict(ph.BAN))
        self.addCleanup(lambda: (ph.KQ.clear(), ph.KQ.update(cu[0]), ph.BAN.clear(), ph.BAN.update(cu[1])))
        that, dau = gat.ghi_json, []

        def ghi(p, obj, **k):
            if not dau:
                dau.append(1)
                time.sleep(0.3)                          # lần công bố thứ nhất ghi tệp chậm
            return that(p, obj, **k)
        ph.KQ['chua_lay_lai'] = ['cu.json']
        with mock.patch.object(gat, 'ghi_json', ghi):
            t = th.Thread(target=ph._ghi_ph)
            t.start()
            time.sleep(0.1)
            with ph._khoa_kq:
                ph.KQ['chua_lay_lai'] = ['cu.json', 'moi.json']
            ph._ghi_ph()
            t.join(5)
        self.assertEqual(ph.BAN['ph']['chua_lay_lai'], ['cu.json', 'moi.json'])

    def test_han_xet_tung_muc_ke_ca_muc_khong_khop(self):
        """Codex lượt 2 gói 1b mục 7, gói 2b mục 7 (T022): thư mục tạm lớn toàn tên không khớp mà hết hạn thì khoi_dong trả về sau vài mục lấy
        từ bộ duyệt (không duyệt hết), phần chưa duyệt sang nền và dọn đủ; sổ quan trọng vẫn lấy lại xong trước khi trả về."""
        self.dat(os.path.join(self.nk, 'may-chu.dau'), json.dumps({'v': 1, 'trang': 'dang-chay', 'pid': 1, 'luc_bat': self.cu - 60, 'nhip': self.cu}).encode())
        self.dat(os.path.join(self.nk, 'lich.json'), b'[{"id": "l')
        self.dat(os.path.join(self.nk, 'lich.json.bak'), b'[{"id": "l1"}]')
        for k in range(300):
            self.dat(os.path.join(self.tam, 'a-%03d.txt' % k), b'x')                    # không khớp mẫu tạm: không dọn
        for k in range(3):
            self.dat(os.path.join(self.tam, 'zz.json.70000001.%d.dang-ghi.tmp' % k), b'x')
        self.dat(os.path.join(self.tam, 'moi.json.70000001.9.dang-ghi.tmp'), b'x', cu=False)
        dem, that, nen = [0], os.scandir, []

        class Dem:
            def __init__(s, d):
                s.it = that(d)

            def __enter__(s):
                return s

            def __exit__(s, *a):
                s.it.close()

            def __iter__(s):
                return s

            def __next__(s):
                dem[0] += 1
                return next(s.it)
        with mock.patch('os.scandir', Dem), mock.patch.object(mc.phuc_hoi.vong, 'chay', lambda ten, ham, *a: nen.append((ten, ham, a))):
            self.chay(han=-1)
            self.assertLess(dem[0], 20, 'duyệt hết thư mục trước khi xét hạn')   # 300 mục không khớp: mã cũ lấy 306 mục
            with open(os.path.join(self.nk, 'lich.json'), 'rb') as f:
                self.assertEqual(json.loads(f.read()), [{'id': 'l1'}])                  # sổ quan trọng xong trước khi trả về
            self.assertEqual([x[0] for x in nen], ['phuc_hoi'])
            nen[0][1](*nen[0][2])
        con = os.listdir(self.tam)
        self.assertEqual(sorted(t for t in con if t.startswith('zz.')), [])
        self.assertEqual(len([t for t in con if t.startswith('a-')]), 300)

    def test_cay_lon_xoa_o_nen(self):
        """Codex lượt 2 gói 1b mục 7: một thư mục tạm lớn (trên 200 mục) không xoá trong luồng khởi động: chuyển sang nền, nền xoá đủ."""
        self.dat(os.path.join(self.nk, 'may-chu.dau'), b'{"v": 1, "trang": "tat-sach", "pid": 1, "luc_bat": 1, "nhip": 1}')
        d = os.path.join(self.tam, 'ky-nang.70000001.5.dang-ghi.tmp')
        for k in range(250):
            self.dat(os.path.join(d, 'f%03d.md' % k), b'x')
        os.utime(d, (self.cu, self.cu))
        self.dat(os.path.join(self.tam, 'moi.json.70000001.9.dang-ghi.tmp'), b'x', cu=False)
        nen = []
        with mock.patch.object(mc.phuc_hoi.vong, 'chay', lambda ten, ham, *a: nen.append((ten, ham, a))):
            self.chay()
            self.assertTrue(os.path.isdir(d), 'cây lớn bị xoá trong luồng khởi động')
            self.assertEqual([x[0] for x in nen], ['phuc_hoi'])
            nen[0][1](*nen[0][2])
        self.assertFalse(os.path.exists(d))

    def test_khau_liet_ke_tinh_vao_han(self):
        """Codex gói 1 mục 11 (T022): khâu liệt kê tệp tạm cũng nằm trong hạn dọn: hết hạn thì khoi_dong trả về mà chưa duyệt hết .dang-ghi,
        phần còn lại (cả phần chưa liệt kê) chạy nền và dọn đủ."""
        self.dat(os.path.join(self.nk, 'may-chu.dau'), b'{"v": 1, "trang": "tat-sach", "pid": 1, "luc_bat": 1, "nhip": 1}')
        for k in range(40):
            self.dat(os.path.join(self.tam, 'so%02d.json.70000001.%d.dang-ghi.tmp' % (k, k)), b'x')
        self.dat(os.path.join(self.tam, 'moi.json.70000001.9.dang-ghi.tmp'), b'x', cu=False)
        dem = []
        that = gat.MAU_TAM

        class Dem:
            def match(self, t):
                dem.append(t)
                return that.match(t)
        nen = []
        with mock.patch.object(gat, 'MAU_TAM', Dem()),                 mock.patch.object(mc.phuc_hoi.vong, 'chay', lambda ten, ham, *a: nen.append((ten, ham, a))):
            self.chay(han=-1)
            self.assertLess(len(dem), 5, 'liệt kê hết .dang-ghi trước khi xét hạn')
            self.assertEqual([x[0] for x in nen], ['phuc_hoi'])
            nen[0][1](*nen[0][2])
        self.assertEqual(self.tam_con(), ['moi.json.70000001.9.dang-ghi.tmp'])
        self.assertEqual(mc.phuc_hoi.KQ['tam_don'], 40)

    def test_dang_chay_bao_mot_lan_va_dich_ngoai_kho(self):
        """Sau khởi động: đọc ba lần một sổ hỏng không .bak thì một bản .hong-*, một sự kiện; ghi đích ngoài kho thì tạm cạnh đích."""
        self.kho_mau(trang='tat-sach')
        self.chay()
        p = self.dat(os.path.join(self.nk, 'dieu-le-de-xuat.json'), b'{"ds"', cu=False)
        for _ in range(3):
            gat.doc_json(p)
        het = time.time() + 5
        while not self.bao and time.time() < het:
            time.sleep(0.02)
        time.sleep(0.1)
        self.assertEqual(len([t for t in os.listdir(self.nk) if t.startswith('dieu-le-de-xuat.json.hong-')]), 1)
        self.assertEqual([k for k, _ in self.bao], ['phuc_hoi'])
        self.assertEqual(mc.phuc_hoi.trang_thai()['chua_lay_lai'], ['dieu-le-de-xuat.json'])
        self.assertLess(abs(mc.phuc_hoi.trang_thai()['luc_bao'] - time.time()), 30)                    # giờ báo lúc đang chạy (NÊN SỬA 2)
        ngoai = os.path.join(tempfile.mkdtemp(prefix='ph-ngoai-', dir=TMP), 'AppData', 'TrungTam')     # ngoài kho mẫu
        os.makedirs(ngoai)
        ghi = []
        that_ghi = gat._ghi_tam
        with mock.patch.object(gat, '_ghi_tam', lambda d, *a: ghi.append(that_ghi(d, *a)) or ghi[-1]):
            gat.ghi_json(os.path.join(ngoai, 'trang.khoa'), {'mau': 1}, ma_hoa='utf-8')
        self.assertEqual(os.path.dirname(ghi[0]), ngoai)
        self.assertEqual(self.tam_con(), ['la.dang-ghi.tmp', 'moi.json.70000001.9.dang-ghi.tmp'])

    def test_tat_sach_tam_chi_doc_duoc_don_va_khong_bao(self):
        """Review M v1 PHẢI SỬA 1: tạm chỉ đọc (copy2, liên kết cứng) trong .dang-ghi vẫn dọn được; sau tắt sạch không có phuc-hoi.json,
        không sự kiện, không tin (SC-003); lỗi riêng lẻ sau tắt sạch cũng không gửi tin."""
        import stat
        self.dat(os.path.join(self.nk, 'may-chu.dau'), b'{"v": 1, "trang": "tat-sach", "pid": 1, "luc_bat": 1, "nhip": 1}')
        p = self.dat(os.path.join(self.tam, 'ban.pdf.70000001.1.dang-ghi.tmp'), b'x')
        d = os.path.join(self.tam, 'ky-nang.70000001.2.dang-ghi.tmp')
        q = self.dat(os.path.join(d, 'SKILL.md'), b'y')
        os.utime(d, (self.cu, self.cu))
        for x in (p, q):
            os.chmod(x, stat.S_IREAD)
        self.addCleanup(lambda: [os.chmod(x, stat.S_IWRITE | stat.S_IREAD) for x in (p, q) if os.path.exists(x)])
        self.dat(os.path.join(self.tam, 'moi.json.70000001.9.dang-ghi.tmp'), b'x', cu=False)
        self.assertFalse(self.chay())
        self.assertEqual(os.listdir(self.tam), ['moi.json.70000001.9.dang-ghi.tmp'])
        self.assertEqual((mc.phuc_hoi.KQ['tam_don'], mc.phuc_hoi.KQ['loi']), (2, 0))
        self.assertFalse(os.path.exists(os.path.join(self.nk, 'phuc-hoi.json')))
        self.assertEqual((self.bao, self.tin), ([], []))
        mc.phuc_hoi.KQ['loi'] = 1                                                          # lỗi riêng lẻ sau tắt sạch: không tin, không sự kiện
        mc.phuc_hoi.xong_khoi_dong(time.monotonic())
        self.assertEqual((self.bao, self.tin), ([], []))
        self.assertEqual(mien.phuc_hoi_can_de_y(mc.phuc_hoi.trang_thai(), time.time()), [])

    def test_dau_hong_thi_coi_la_tat_khong_sach(self):
        """Review M v1 NÊN SỬA 3: dấu chạy có mà đọc không được thì là tắt không sạch (FR-013), không phải không rõ."""
        self.kho_mau()
        self.dat(os.path.join(self.nk, 'may-chu.dau'), b'{"v": 1, "tra')
        self.chay()
        self.assertEqual(mc.phuc_hoi.KQ['truoc'], 'khong-sach')

    def test_luat_sao_luu_khong_chep_dang_ghi(self):
        import loc_rclone
        from thienkhu.phong import thu_kho
        luat = loc_rclone.luat_tu_ds(thu_kho.luat(srv.BK_LOC))
        self.assertFalse(loc_rclone.duoc_chep(luat, '_DAU-NAO/.dang-ghi/phieu.json.12.3.dang-ghi.tmp'))
        self.assertFalse(loc_rclone.duoc_chep(luat, '_DAU-NAO/.dang-ghi/ky-nang.12.4.dang-ghi.tmp/SKILL.md'))
        self.assertTrue(loc_rclone.duoc_chep(luat, '_DAU-NAO/Nhat-ky/lich.json.bak'))                    # .bak đi cùng sổ
        self.assertTrue(loc_rclone.duoc_chep(luat, '_DAU-NAO/Nhat-ky/phuc-hoi.json'))


class PhucHoiBaoLenTrang(unittest.TestCase):
    """Mục Cần để ý, báo cáo sáng và thẻ Máy chủ cho lần khởi động có phục hồi (B22 T007, contracts/api-ping-state.md)."""

    def kq(self, **kw):
        k = {'v': 1, 'luc': time.time() - 60, 'truoc': 'khong-sach', 'windows': 'khoi-dong-lai', 'nhip_cuoi': time.time() - 400, 'giay': 0.4,
             'giay_san_sang': 3.1, 'dang': False, 'tam_don': 2, 'lay_bak': [{'tep': 'lich.json', 'bak_luc': 1}], 'chua_lay_lai': [], 'nap_loi': [],
             'loi': 0}
        k.update(kw)
        return k

    def test_quy_tac_thuan(self):
        now = time.time()
        f = mien.phuc_hoi_can_de_y
        self.assertEqual(f(None, now), [])
        self.assertEqual(f('sai', now), [])
        self.assertEqual(f(self.kq(luc=now - 90000), now), [])                                    # quá 24 giờ
        self.assertEqual(f(self.kq(truoc='khong-ro', tam_don=0, lay_bak=[]), now), [])            # không rõ và không sửa gì
        (w,) = f(self.kq(), now)
        self.assertEqual((w['muc'], w['ma']), (mien.VUA, 'phuc-hoi'))
        self.assertIn('Máy chủ tắt không sạch lúc', w['text'])
        self.assertIn('Windows đã khởi động lại', w['text'])
        self.assertIn('lấy bản dự phòng cho 1 sổ', w['text'])
        self.assertEqual(w['goi_y'], 'Không cần làm gì.')
        self.assertTrue({'muc', 'ma', 'text', 'goi_y', 'do', 'nut', 'ai'} <= set(w))
        (w,) = f(self.kq(chua_lay_lai=['bao-thieu.json']), now)
        self.assertEqual(w['muc'], mien.CAO)
        self.assertIn('Chưa lấy lại được: bao-thieu.json', w['text'])
        self.assertEqual(w['goi_y'], mien._GOI_Y_HONG)                                              # nơi giữ .hong-*: cạnh sổ (Codex NÊN SỬA)
        (w,) = f(self.kq(nap_loi=['ql_nap']), now)
        self.assertEqual(w['muc'], mien.CAO)
        self.assertIn('Không nạp được ql_nap lúc khởi động; máy chủ chạy với dữ liệu mặc định cho phần đó.', w['text'])
        self.assertEqual(mc.phuc_hoi.cau_bao(self.kq()), mien.phuc_hoi_cau(self.kq()))           # một câu cho sự kiện, tin báo và trang

    def test_api_chi_xuat_truong_dung_kieu(self):
        """Codex gói 1 mục 12: /api/state chỉ nhận các trường phuc_hoi đúng kiểu của contracts/dau-chay.md; khoá lạ và dữ liệu lồng bị bỏ."""
        ban = self.kq(la={'x': 1}, truoc='la-lam', luc='x', lay_bak=[{'tep': 'a.json', 'bak_luc': 1, 'them': 'x'}, 'sai', {'tep': 5}],
                      chua_lay_lai=['b.json', {'x': 1}], loi='9', luc_bao=None, cho_tam=False)
        r = mien.phuc_hoi_sach(ban)
        self.assertEqual(set(r) - {'v', 'luc', 'truoc', 'windows', 'nhip_cuoi', 'giay', 'giay_san_sang', 'dang', 'tam_don', 'lay_bak', 'chua_lay_lai',
                                   'nap_loi', 'loi', 'luc_bao', 'cho_tam'}, set())
        self.assertNotIn('la', r)
        self.assertIsNone(r['truoc'])
        self.assertIsNone(r['luc'])
        self.assertEqual(r['lay_bak'], [{'tep': 'a.json', 'bak_luc': 1}])
        self.assertEqual(r['chua_lay_lai'], ['b.json'])
        self.assertEqual((r['loi'], r['cho_tam']), (0, False))
        self.assertIsNone(mien.phuc_hoi_sach(None))
        with mock.patch.object(mc.phuc_hoi, 'BAN', {'ph': ban}):
            self.assertNotIn('la', mc.phuc_hoi.trang_thai())

    def test_cau_neu_ten_so_gio_ban_du_phong_va_cho_giu_hong(self):
        """Codex gói 1 NÊN SỬA: câu báo nêu tên sổ và giờ của bản dự phòng đã dùng (lúc khởi động và lúc đang chạy); lời khuyên chỉ đúng nơi
        giữ <sổ>.hong-*: cạnh sổ đó, SO-TAY.md ở gốc kho chứ không phải Nhat-ky."""
        import datetime as dt
        now = time.time()
        luc = dt.datetime.fromtimestamp(now - 7200).strftime('%H:%M %d/%m')
        (w,) = mien.phuc_hoi_can_de_y(self.kq(lay_bak=[{'tep': 'lich.json', 'bak_luc': now - 7200}]), now)
        self.assertIn('lich.json', w['text'])
        self.assertIn(luc, w['text'])
        (w,) = mien.phuc_hoi_can_de_y(self.kq(luc=now - 3 * 86400, luc_bao=now - 60, lay_bak=[{'tep': 'lich.json', 'bak_luc': now - 7200}]), now)
        self.assertIn(luc, w['text'])
        (w,) = mien.phuc_hoi_can_de_y(self.kq(chua_lay_lai=['SO-TAY.md']), now)
        self.assertIn('gốc kho', w['goi_y'])
        bao = []
        ph = mc.phuc_hoi
        cu_luc = dict(ph._LUC)
        self.addCleanup(ph._LUC.update, cu_luc)
        ph._LUC['khoi_dong'] = False
        with mock.patch.object(ph, '_ghi_ph'), mock.patch.object(ph, 'emit', lambda k, t, **kw: bao.append(t)):
            ph._nhan_bao({'loai': 'lay_bak', 'tep': 'x/lich.json', 'bak_luc': now - 7200}).join(5)
        self.assertIn('lich.json', bao[0])
        self.assertIn(luc, bao[0])

    def test_cau_neu_du_moi_so(self):
        """Codex lượt 2 NÊN SỬA: câu báo nêu tên và giờ của mọi sổ lấy bản dự phòng (bài nghiệm thu dùng sáu sổ), không chỉ năm sổ đầu."""
        now = time.time()
        bak = [{'tep': 'so%d.json' % k, 'bak_luc': now - 60 * k} for k in range(6)]
        c = mien.phuc_hoi_cau(self.kq(lay_bak=bak))
        for k in range(6):
            self.assertIn('so%d.json' % k, c)

    def test_lay_bak_so_co_quyet_dinh_thi_muc_cao(self):
        """Codex gói 1 mục 10 (phần nhận): .bak của sổ sao lưu (có quyết định tắt sao lưu tự động) hay sổ chia sẻ Drive (có quyết định thu
        hồi) có thể chưa có quyết định mới nhất: mục Cần để ý mức cao, câu và lời khuyên nhắc kiểm lại; lúc khởi động hay lúc đang chạy."""
        now = time.time()
        f = mien.phuc_hoi_can_de_y
        for ten, cau in (('sao-luu.json', 'tắt sao lưu tự động'), ('drive-chia-se.json', 'thu hồi chia sẻ')):
            (w,) = f(self.kq(lay_bak=[{'tep': ten, 'bak_luc': now - 7200}]), now)
            self.assertEqual(w['muc'], mien.CAO, ten)
            self.assertIn(cau, w['text'])
            self.assertIn('kiểm lại', w['goi_y'])
            (w,) = f(self.kq(luc=now - 3 * 86400, luc_bao=now - 60, lay_bak=[{'tep': ten, 'bak_luc': now - 7200}]), now)
            self.assertEqual(w['muc'], mien.CAO, ten)
            self.assertIn(cau, w['text'])
        (w,) = f(self.kq(), now)                                                                  # sổ khác (lich.json): như cũ
        self.assertEqual(w['muc'], mien.VUA)

    def test_cau_khong_noi_nguyen_ven_khi_co_loi_hay_nap_loi(self):
        """Review gộp B22-1 NÊN SỬA 2: tắt không sạch mà một bước nạp hỏng hay bước phục hồi có lỗi: câu không viết "Dữ liệu nguyên vẹn"."""
        for kw in ({'nap_loi': ['ql_nap']}, {'loi': 2}):
            self.assertNotIn('nguyên vẹn', mien.phuc_hoi_cau(self.kq(lay_bak=[], tam_don=0, **kw)), kw)
        self.assertIn('nguyên vẹn', mien.phuc_hoi_cau(self.kq(lay_bak=[], tam_don=0)))

    def test_so_tay_lay_bak_thi_chi_toi_ban_hong(self):
        """Review gộp B22-1 NÊN SỬA 13: SO-TAY.md lấy bản dự phòng (người điều hành có thể vừa sửa tay, lưu sai bảng mã): lời khuyên chỉ tới
        SO-TAY.md.hong-*, không viết "Không cần làm gì."; lúc khởi động hay lúc đang chạy."""
        now = time.time()
        bak = [{'tep': 'SO-TAY.md', 'bak_luc': now - 60}]
        for kq in (self.kq(lay_bak=bak), self.kq(luc=now - 3 * 86400, luc_bao=now - 60, lay_bak=bak)):
            (w,) = mien.phuc_hoi_can_de_y(kq, now)
            self.assertIn('SO-TAY.md.hong-', w['goi_y'])
            self.assertNotIn('Không cần làm gì', w['goi_y'])

    def test_chua_lay_lai_so_co_quyet_dinh_thi_nhac_kiem_lai(self):
        """Codex lượt 2 gói 1b mục 5: sổ sao lưu hay sổ chia sẻ Drive chưa lấy lại được (dùng .bak trong bộ nhớ hay dữ liệu mặc định) cũng có
        thể thiếu quyết định mới nhất: câu và lời khuyên nhắc kiểm lại, lúc khởi động hay lúc đang chạy; mỗi quyết định chỉ nhắc một lần."""
        now = time.time()
        f = mien.phuc_hoi_can_de_y
        for ten, cau in (('sao-luu.json', 'tắt sao lưu tự động'), ('drive-chia-se.json', 'thu hồi chia sẻ')):
            for kq in (self.kq(lay_bak=[], chua_lay_lai=[ten]), self.kq(luc=now - 3 * 86400, luc_bao=now - 60, lay_bak=[], chua_lay_lai=[ten]),
                       self.kq(lay_bak=[{'tep': ten, 'bak_luc': now - 60}], chua_lay_lai=[ten])):
                (w,) = f(kq, now)
                self.assertEqual(w['muc'], mien.CAO, ten)
                self.assertEqual(w['text'].count(cau), 1, w['text'])
                self.assertIn('kiểm lại', w['goi_y'])
        self.assertEqual(mien._quyet_dinh({'lay_bak': [{'tep': ['sai']}], 'chua_lay_lai': [['sai'], 'lich.json']}), [])
        c = mc.phuc_hoi._cau_luc_chay                                                            # câu lúc đang chạy: không hứa bản .hong-* chưa có
        self.assertIn('chưa chép giữ được bản hỏng', c('chua_lay_lai', 'a.json', {'khong_thay': True, 'khong_giu': True}))
        self.assertNotIn('.hong-*', c('chua_lay_lai', 'a.json', {'khong_giu': True}))
        self.assertIn('a.json.hong-*', c('chua_lay_lai', 'a.json', {}))

    def test_bao_luc_dang_chay_sau_24_gio(self):
        """Review M v2 NÊN SỬA 2: máy chủ đã chạy quá 24 giờ mà một sổ hỏng lúc đang chạy (luc_bao mới) thì vẫn lên Cần để ý, xét 24 giờ theo
        giờ mới hơn trong hai giờ; câu không nhắc lại "tắt không sạch" hay bước nạp của lần khởi động cũ."""
        now = time.time()
        f = mien.phuc_hoi_can_de_y
        cu = self.kq(luc=now - 3 * 86400, nhip_cuoi=now - 3 * 86400 - 400, nap_loi=['ql_nap'], lay_bak=[], chua_lay_lai=['dieu-le-de-xuat.json'],
                     luc_bao=now - 60)
        (w,) = f(cu, now)
        self.assertEqual(w['muc'], mien.CAO)
        self.assertIn('Chưa lấy lại được: dieu-le-de-xuat.json', w['text'])
        self.assertIn('đang chạy', w['text'])
        for cau in ('tắt không sạch', 'khởi động', 'tệp tạm', 'ql_nap'):
            self.assertNotIn(cau, w['text'])
        (w,) = f(dict(cu, chua_lay_lai=[], lay_bak=[{'tep': 'lich.json', 'bak_luc': 1}]), now)
        self.assertEqual((w['muc'], w['goi_y']), (mien.VUA, 'Không cần làm gì.'))
        self.assertIn('lấy bản dự phòng cho 1 sổ', w['text'])
        self.assertEqual(f(dict(cu, luc_bao=now - 90000), now), [])                                # cả hai giờ quá 24 giờ
        self.assertEqual(f(dict(cu, luc_bao=None), now), [])
        (w,) = f(self.kq(luc_bao=now - 30), now)                                                  # lần khởi động còn mới: câu như cũ
        self.assertIn('Máy chủ tắt không sạch lúc', w['text'])
        ph = mc.phuc_hoi                                                                           # nơi nhận báo: báo cũ quá 24 giờ thì bắt đầu lại
        cu_kq, cu_luc = dict(ph.KQ), dict(ph._LUC)
        self.addCleanup(lambda: (ph.KQ.clear(), ph.KQ.update(cu_kq), ph._LUC.update(cu_luc)))
        ph.KQ.update(luc=now - 3 * 86400, luc_bao=None, lay_bak=[{'tep': 'lich.json', 'bak_luc': 1}], chua_lay_lai=['cu.json'])
        ph._LUC['khoi_dong'] = False
        with mock.patch.object(ph, '_ghi_ph'), mock.patch.object(ph, 'emit'):
            ph._nhan_bao({'loai': 'chua_lay_lai', 'tep': os.path.join('x', 'bao-thieu.json')}).join(5)
            self.assertEqual((ph.KQ['lay_bak'], ph.KQ['chua_lay_lai']), ([], ['bao-thieu.json']))
            ph._nhan_bao({'loai': 'lay_bak', 'tep': 'lich.json', 'bak_luc': 2}).join(5)               # lần báo sau trong 24 giờ: cộng thêm
            self.assertEqual((ph.KQ['lay_bak'], ph.KQ['chua_lay_lai']), ([{'tep': 'lich.json', 'bak_luc': 2}], ['bao-thieu.json']))
        self.assertLess(now - 5, ph.KQ['luc_bao'])

    def test_can_de_y_va_bao_cao_sang(self):
        ph = mc.phuc_hoi
        with mock.patch.object(ph, 'trang_thai', lambda: self.kq(nap_loi=['ql_nap'])):
            s = dict(srv.snapshot(0), staff_base=[])
            ma = [w for w in srv.attention(s) if w['ma'] == 'phuc-hoi']
            self.assertEqual([w['muc'] for w in ma], [mien.CAO])
            ten = srv.make_report()
            with open(os.path.join(srv.BAOCAO, ten), encoding='utf-8') as f:
                self.assertIn('Máy chủ tắt không sạch lúc', f.read())
        with mock.patch.object(ph, 'trang_thai', lambda: None):
            self.assertEqual([w for w in srv.attention(dict(srv.snapshot(0), staff_base=[])) if w['ma'] == 'phuc-hoi'], [])
        with mock.patch.object(ph, 'trang_thai', lambda: self.kq(truoc='sach', tam_don=0, lay_bak=[])):
            self.assertEqual([w for w in srv.attention(dict(srv.snapshot(0), staff_base=[])) if w['ma'] == 'phuc-hoi'], [])   # tắt sạch, không sửa gì

    def test_the_may_chu_tren_trang(self):
        with open(os.path.join(HERE, 'index.html'), encoding='utf-8') as f:
            trang = f.read()
        self.assertIn('function phThe(', trang)
        self.assertIn('phThe(tshThe(', trang)
        self.assertIn('Lần khởi động gần nhất', trang)
        self.assertIn('p.luc_bao', trang)                                                               # báo lúc đang chạy sau 24 giờ (NÊN SỬA 2)
        self.assertIn('Lúc đang chạy', trang)
