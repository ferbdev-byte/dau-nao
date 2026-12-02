# -*- coding: utf-8 -*-
"""Bộ chuyển ghi an toàn của máy chủ (thienkhu/ghi_an_toan.py): rút điện giả lập, thứ tự gọi, byte không đổi, đọc tệp quan trọng hỏng."""
import locale
import random
import re
import subprocess
from unittest import mock

from khung import *  # noqa: F401,F403
from thienkhu import ghi_an_toan as gat

_CON = r'''
import json, os, sys
sys.path.insert(0, sys.argv[1])
from thienkhu import ghi_an_toan as g
kho = sys.argv[2]
g.dat_cho_tam(kho, os.path.join(kho, '_DAU-NAO', '.dang-ghi'))
nk = os.path.join(kho, '_DAU-NAO', 'Nhat-ky')
q = os.path.join(nk, 'so.json')
n = int(sys.argv[3])


def bao(s):                                # báo cho mẹ từng bước đã XONG (sau khi hàm ghi trả về)
    sys.stdout.write(s + '\n')
    sys.stdout.flush()


bao('bat-dau')
i = 0
while True:
    i += 1
    g.ghi_json(q, {'vong': n, 'i': i, 'du': 'ò' * 100000}, bak=True, ma_hoa='utf-8', ensure_ascii=False)
    bao('g %d' % i)
    try:
        g.tao_moi(os.path.join(nk, 'moi-%d-%d.json' % (n, i)), json.dumps({'n': n, 'i': i, 'du': 'x' * 50000}), ma_hoa='utf-8')
        bao('t %d' % i)
    except FileExistsError:
        pass
    g.noi_dong(os.path.join(nk, 'su-kien.jsonl'), json.dumps({'n': n, 'i': i, 'chu': 'ò'}, ensure_ascii=False), ma_hoa='utf-8')
    bao('n %d' % i)
'''
_PID_TAM = re.compile(r'^.+\.(\d+)\.\d+\.dang-ghi\.tmp$')   # trường PID trong tên tạm (ghi_an_toan.ten_tam)


class GhiAnToanCho(unittest.TestCase):
    """Mỗi bài một thư mục riêng; giữ lại chỗ đặt tạm và nơi nhận báo của tiến trình kiểm thử."""

    def setUp(self):
        self.d = tempfile.mkdtemp(prefix='gat-', dir=TMP)
        self._cho = dict(gat._CHO)
        self._bao = dict(gat._BAO)
        self.bao = []
        gat.dat_bao(self.bao.append)
        gat._da_bao.clear()

    def tearDown(self):
        gat._CHO.update(self._cho)
        gat._BAO.update(self._bao)
        shutil.rmtree(self.d, ignore_errors=True)

    def p(self, *a):
        return os.path.join(self.d, *a)

    def viet(self, p, b):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f:
            f.write(b)


class GhiAnToanRutDien(GhiAnToanCho):
    def test_rut_dien_100_vong(self):
        """Tiến trình con báo bat-dau rồi mẹ mới đếm giờ; giết ngẫu nhiên tiến trình còn sống (ba phần tư số vòng sau 0-30 ms, một phần tư sau
        50-400 ms để các bước sau lần ghi sổ đầu cũng đã xong); ≥ 80/100 trúng lúc ghi, 100/100 nguyên vẹn (FR-030, R14).
        Sửa CI PR #237 (Ubuntu 76/100): sau khoảng chờ đó, 4/5 số vòng chờ tới khi thấy tạm của con rồi mới giết, nên 80 vòng trúng lúc ghi
        không còn tuỳ tốc độ máy; 1/5 số vòng giữ giết ngẫu nhiên thuần (phủ lúc nối dòng nhật ký và điểm bất kỳ).
        Codex lượt 2 gói 2b mục 3: con báo từng bước đã xong (ghi sổ, tạo tệp mới, nối dòng nhật ký); sau mỗi lần giết đối
        chiếu thẳng với mọi thứ đã báo xong từ vòng đầu: sổ phải có, đủ byte và không lùi về trước lần ghi cuối đã xong; mọi tệp tạo mới đã xong
        còn đủ; mọi dòng nhật ký đã xong còn trong tệp (đọc thẳng byte, không qua doc_dong). Tạm của con nhận theo đúng trường PID trong tên.
        Trúng lúc ghi (FR-030): tạm của con ngay trước lệnh giết, tạm còn sót sau giết, hay "đã xong bản ghi trước, lần ghi kế đang dở":
        bước cuối con báo xong là tạo tệp mới thì lúc giết con đang nối dòng nhật ký, bước duy nhất ghi thẳng không qua tạm. Thiếu bằng chứng
        này thì số vòng trúng tuỳ tỉ lệ thời gian fsync giữa các bước trên từng máy (CI Ubuntu 77/100: fsync lần nối dòng tốn ngang lần ghi sổ)."""
        kho = self.p('Kho')
        nk = os.path.join(kho, '_DAU-NAO', 'Nhat-ky')
        tam_dir = os.path.join(kho, '_DAU-NAO', '.dang-ghi')
        os.makedirs(nk)
        q, nhat = os.path.join(nk, 'so.json'), os.path.join(nk, 'su-kien.jsonl')
        rd = random.Random(20261126)
        trung = sot = so_ghi = so_noi = 0
        ghi_cuoi, tao, noi = None, [], set()                       # đã báo xong, cộng dồn mọi vòng

        def cua_con(pid):
            return os.path.isdir(tam_dir) and any((lambda m: m and int(m.group(1)) == pid)(_PID_TAM.match(t)) for t in os.listdir(tam_dir))
        bat = time.time()
        for n in range(100):
            loi = open(self.p('loi-con.txt'), 'w+b')
            con = subprocess.Popen([sys.executable, '-I', '-c', _CON, HERE, kho, str(n)], stdout=subprocess.PIPE, stderr=loi)
            dong, co_dau = [], threading.Event()

            def doc_ra():
                for d in iter(con.stdout.readline, b''):
                    dong.append(d)
                    co_dau.set()
                co_dau.set()
            doc = threading.Thread(target=doc_ra, daemon=True)
            try:
                doc.start()
                if not co_dau.wait(60):                                # hạn chờ bat-dau: con kẹt trước khi báo không treo cả lượt kiểm
                    con.kill()
                    self.fail('vòng %d: tiến trình con không báo bat-dau trong 60 giây' % n)
                if dong[:1] == [] or dong[0].strip() != b'bat-dau':    # con chết trước khi báo: đọc lời báo lỗi sau khi nó thoát
                    con.wait(10)
                    loi.seek(0)
                    self.fail(loi.read().decode('utf-8', 'replace')[-800:])
                time.sleep(rd.uniform(0, 0.03) if n % 4 else rd.uniform(0.05, 0.4))   # một phần tư số vòng chờ lâu hơn: tạo tệp, nối nhật ký đã xong
                co_tam, han = cua_con(con.pid), time.time() + 10
                while n % 5 and not co_tam and con.poll() is None and time.time() < han:   # 4/5 số vòng: chờ thấy tạm của con rồi giết, không tuỳ tốc độ máy
                    co_tam = cua_con(con.pid)
                self.assertTrue(co_tam or not n % 5, 'vòng %d: 10 giây không thấy tạm của con' % n)
                self.assertIsNone(con.poll(), 'vòng %d: con tự chết trước khi bị giết' % n)
                con.kill()
                con.wait(10)
                doc.join(10)
            finally:
                if con.poll() is None:
                    con.kill()
                    con.wait(10)
                doc.join(10)
                con.stdout.close()
                loi.close()
            cuoi = None
            for d in dong[1:]:
                if not d.endswith(b'\n'):                              # dòng báo dở lúc bị giết: bước đó chưa tính là đã xong
                    continue
                loai, i = d.split()
                cuoi = loai
                if loai == b'g':
                    ghi_cuoi, so_ghi = (n, int(i)), so_ghi + 1
                elif loai == b't':
                    tao.append((n, int(i)))
                elif loai == b'n':
                    noi.add((n, int(i)))
            con_sot = cua_con(con.pid)
            dang_noi = cuoi == b't'                                    # bước cuối đã xong là tạo tệp mới: con chết lúc đang nối dòng nhật ký
            trung += co_tam or con_sot or dang_noi
            so_noi += dang_noi and not (co_tam or con_sot)
            sot += con_sot
            if ghi_cuoi:                                               # sổ: có, đủ byte, không lùi (có thể mới hơn một bước chưa kịp báo)
                with open(q, 'rb') as f:
                    so = json.loads(f.read())
                self.assertEqual(len(so['du']), 100000, 'vòng %d: sổ dở' % n)
                self.assertGreaterEqual((so['vong'], so['i']), ghi_cuoi, 'vòng %d: sổ lùi về trước lần ghi đã xong' % n)
                if so_ghi >= 2:
                    with open(q + '.bak', 'rb') as f:
                        bak = json.loads(f.read())
                    self.assertEqual(len(bak['du']), 100000, 'vòng %d: .bak dở' % n)
                    self.assertLessEqual((bak['vong'], bak['i']), (so['vong'], so['i']))   # bằng nhau: bị giết sau bước .bak, trước khi thay sổ
            for k, i in tao:                                           # mọi tệp tạo mới đã xong còn đủ
                with open(os.path.join(nk, 'moi-%d-%d.json' % (k, i)), 'rb') as f:
                    m = json.loads(f.read())
                self.assertEqual((m['n'], m['i'], len(m['du'])), (k, i, 50000), 'vòng %d: moi-%d-%d' % (n, k, i))
            for t in os.listdir(nk):                                   # tệp tạo mới chưa kịp báo: hoặc chưa có, hoặc đủ
                if t.startswith('moi-'):
                    with open(os.path.join(nk, t), 'rb') as f:
                        self.assertEqual(len(json.loads(f.read())['du']), 50000, 'vòng %d: %s dở' % (n, t))
            co = set()
            if noi:
                with open(nhat, 'rb') as f:
                    phan = f.read().split(b'\n')
                for ln in phan[:-1]:                                   # chỉ phần sau '\n' cuối (dòng dở cuối) được dở
                    o = json.loads(ln.rstrip(b'\r').decode('utf-8'))
                    co.add((o['n'], o['i']))
            self.assertFalse(noi - co, 'vòng %d: mất dòng nhật ký đã xong' % n)
            self.assertFalse([t for t in os.listdir(nk) if 'dang-ghi' in t or t.endswith(('.tam', '.tmp'))], 'tệp tạm lọt vào Nhat-ky')
        print('\n  rút điện: %d/100 trúng lúc ghi (%d lúc nối nhật ký), %d vòng còn tạm sót, đã xong %d lần ghi sổ, %d tệp mới, %d dòng nhật ký, %.1f giây'
              % (trung, so_noi, sot, so_ghi, len(tao), len(noi), time.time() - bat), file=sys.stderr)
        self.assertTrue(ghi_cuoi and tao and noi, 'không vòng nào báo xong bước nào: phép đối chiếu rỗng')
        self.assertGreaterEqual(trung, 80)
        self.assertGreaterEqual(sot, 1, 'không vòng nào còn tạm sót: ngưỡng 80 không được đạt chỉ nhờ các vòng nối dòng')


class GhiAnToanThuTu(GhiAnToanCho):
    def test_thu_tu_goi(self):
        """write → flush → fsync(tạm) → (.bak: fsync → replace) → replace(tạm, đích) (FR-030, CHK033)."""
        p = self.p('so.json')
        self.viet(p, b'{"cu": 1}')
        nk = []
        that_open, that_fsync, that_replace = open, os.fsync, os.replace

        class Tep:
            def __init__(s, f):
                s.f = f

            def write(s, x):
                nk.append(('write', s.f.name))
                return s.f.write(x)

            def flush(s):
                nk.append(('flush', s.f.name))
                return s.f.flush()

            def fileno(s):
                return s.f.fileno()

            def __enter__(s):
                return s

            def __exit__(s, *a):
                s.f.close()

        def mo(p_, mode='r', *a, **k):
            f = that_open(p_, mode, *a, **k)
            return Tep(f) if 'w' in mode or 'x' in mode else f

        def fsync(fd):
            nk.append(('fsync', fd))
            return that_fsync(fd)

        def replace(a, b):
            nk.append(('replace', os.path.basename(a), os.path.basename(b)))
            return that_replace(a, b)

        with mock.patch.object(gat, 'open', mo, create=True), mock.patch('os.fsync', fsync), mock.patch('os.replace', replace):
            gat.ghi_json(p, {'moi': 1}, bak=True, ma_hoa='utf-8')
        ten = [x[0] for x in nk]
        self.assertEqual(ten, ['write', 'flush', 'fsync', 'write', 'flush', 'fsync', 'replace', 'replace'])
        self.assertTrue(nk[0][1].endswith('.dang-ghi.tmp'))
        self.assertEqual(nk[6][2], 'so.json.bak')
        self.assertEqual(nk[7][2], 'so.json')
        with open(p + '.bak', 'rb') as f:
            self.assertEqual(f.read(), b'{"cu": 1}')
        with open(p, 'rb') as f:
            self.assertEqual(json.loads(f.read()), {'moi': 1})

    def test_thay_khong_duoc_thi_xoa_tam(self):
        p = self.p('a.json')

        def tu_choi(a, b):
            raise PermissionError('đang mở')

        with mock.patch('os.replace', tu_choi), mock.patch('time.sleep'):
            self.assertRaises(PermissionError, gat.ghi_de, p, b'x')
        self.assertEqual(os.listdir(self.d), [])

    def test_ghi_hong_thi_bao_va_ban_chinh_nguyen(self):
        """Ổ đầy giả hay đích bị giữ: hàm báo được gọi (một lần), bản chính nguyên byte, không sót tạm (FR-011; analyze C1)."""
        p = self.p('q.json')
        self.viet(p, b'{"cu": 1}')
        that = open

        class Day:
            def __init__(s, f):
                s.f = f

            def write(s, x):
                raise OSError(28, 'No space left on device')

            def __enter__(s):
                return s

            def __exit__(s, *a):
                s.f.close()

        def mo(p_, mode='r', *a, **k):
            f = that(p_, mode, *a, **k)
            return Day(f) if 'w' in mode or 'x' in mode else f

        with mock.patch.object(gat, 'open', mo, create=True):
            for _ in range(2):
                self.assertRaises(OSError, gat.ghi_json, p, {'moi': 1}, bak=True, ma_hoa='utf-8')
        self.assertEqual([b['loai'] for b in self.bao], ['loi_ghi'])
        self.assertIn('No space', self.bao[0]['chu'])

        def giu(a, b):
            raise PermissionError(13, 'đang bị giữ')

        with mock.patch('os.replace', giu), mock.patch('time.sleep'):
            self.assertRaises(PermissionError, gat.ghi_json, p, {'moi': 2}, ma_hoa='utf-8')
        self.assertEqual([b['loai'] for b in self.bao], ['loi_ghi', 'loi_ghi'])
        with open(p, 'rb') as f:
            self.assertEqual(f.read(), b'{"cu": 1}')
        self.assertEqual(os.listdir(self.d), ['q.json'])


class GhiAnToanByte(GhiAnToanCho):
    def test_byte_giong_cach_cu(self):
        """Chỗ gọi truyền đúng encoding/newline như cũ thì byte ghi ra giống hệt open() (FR-010)."""
        chu = 'dòng một\nhai\r\nba\rbốn\n'
        ma_he = locale.getpreferredencoding(False)
        for ma, nl in (('utf-8', None), ('utf-8', ''), ('utf-8', '\n'), ('utf-8', '\r\n'), ('utf-8-sig', None), (ma_he, None)):
            s = chu if ma != ma_he else 'abc\nxyz\n'
            cu, moi = self.p('cu.txt'), self.p('moi.txt')
            with open(cu, 'w', encoding=ma, newline=nl) as f:
                f.write(s)
            gat.ghi_de(moi, s, ma_hoa=ma, xuong_dong=nl)
            with open(cu, 'rb') as a, open(moi, 'rb') as b:
                self.assertEqual(a.read(), b.read(), (ma, nl))
        obj = {'a': 'ò', 'b': [1, 2], 'c': {'d': None}}
        for kw in ({}, {'ensure_ascii': False}, {'ensure_ascii': False, 'indent': 1}, {'indent': 2, 'sort_keys': True}):
            with open(self.p('cu.json'), 'w', encoding='utf-8') as f:
                json.dump(obj, f, **kw)
            gat.ghi_json(self.p('moi.json'), obj, ma_hoa='utf-8', **kw)
            with open(self.p('cu.json'), 'rb') as a, open(self.p('moi.json'), 'rb') as b:
                self.assertEqual(a.read(), b.read(), kw)
        for ma, nl in (('utf-8', None), ('utf-8', '\n')):
            with open(self.p('cu.log'), 'a', encoding=ma, newline=nl) as f:
                f.write('một\n')
                f.write('hai\n')
            gat.noi_dong(self.p('moi.log'), 'một\n', ma_hoa=ma, xuong_dong=nl)
            gat.noi_dong(self.p('moi.log'), 'hai', ma_hoa=ma, xuong_dong=nl)
            with open(self.p('cu.log'), 'rb') as a, open(self.p('moi.log'), 'rb') as b:
                self.assertEqual(a.read(), b.read(), (ma, nl))
            os.remove(self.p('cu.log'))
            os.remove(self.p('moi.log'))
        gat.ghi_de(self.p('b.bin'), b'\x00\x01\r\n')
        with open(self.p('b.bin'), 'rb') as f:
            self.assertEqual(f.read(), b'\x00\x01\r\n')

    def test_chu_phai_neu_ma_hoa(self):
        self.assertRaises(ValueError, gat.ghi_de, self.p('a.txt'), 'x')
        self.assertRaises(ValueError, gat.ghi_json, self.p('a.json'), {})
        self.assertRaises(ValueError, gat.noi_dong, self.p('a.log'), 'x')
        self.assertRaises(ValueError, gat.doc_chu, self.p('a.md'))
        self.assertEqual(os.listdir(self.d), [])

    def test_noi_dong_sau_dong_do(self):
        """Dòng cuối dở (thiếu \\n) thì xuống dòng trước khi nối, để bản ghi mới không dính vào dòng dở."""
        p = self.p('n.jsonl')
        self.viet(p, b'{"a": 1}\n{"b": ')
        gat.noi_dong(p, '{"c": 3}', ma_hoa='utf-8', xuong_dong='\n')
        with open(p, 'rb') as f:
            self.assertEqual(f.read(), b'{"a": 1}\n{"b": \n{"c": 3}\n')
        gat.noi_dong(p, b'{"d": 4}', dong_bo=False)
        self.assertEqual(gat.doc_dong(p)[-1], '{"d": 4}')

    def test_doc_dong_cat_giua_chu(self):
        """Nhật ký có dòng cuối cắt giữa chữ "ò" vẫn đọc được bằng doc_dong."""
        p = self.p('su-kien.jsonl')
        b = json.dumps({'id': 1, 'text': 'ò'}, ensure_ascii=False).encode('utf-8') + b'\n' + 'ò'.encode('utf-8')[:1]
        self.viet(p, b)
        with open(p, encoding='utf-8') as f:
            self.assertRaises(UnicodeDecodeError, f.read)
        dong = gat.doc_dong(p)
        self.assertEqual(json.loads(dong[0])['text'], 'ò')
        self.assertEqual(len(dong), 1)              # Codex NÊN SỬA: dòng UTF-8 hỏng bị bỏ riêng, không thay bằng ký tự thay thế rồi nhận vào sổ
        self.assertEqual(gat.doc_dong(self.p('khong-co.jsonl')), [])
        self.assertEqual(gat.doc_dong(p, toi_da_byte=1), [])

    def test_doc_dong_co_gioi_han_va_bo_dong_hong(self):
        """Codex NÊN SỬA: đọc nhật ký có giới hạn byte (chỉ phần đuôi, bỏ dòng dở ở đầu chỗ cắt), bỏ riêng dòng có UTF-8 hỏng; restore_events
        đọc có giới hạn."""
        p = self.p('su-kien.jsonl')
        dong = [json.dumps({'id': i, 'chu': 'ò' * 30}, ensure_ascii=False).encode('utf-8') for i in range(200)]
        dong[150] = b'{"id": 150, "chu": "\xff\xfe"}'
        self.viet(p, b'\n'.join(dong) + b'\n')
        doc = gat.doc_dong(p, toi_da_byte=60 * len(dong[0]))
        ids = [json.loads(d)['id'] for d in doc]
        self.assertEqual(ids[-1], 199)
        self.assertNotIn(150, ids)
        self.assertLess(len(ids), 65)
        self.assertLess(ids[0], 150)
        self.assertEqual(ids, list(range(ids[0], 150)) + list(range(151, 200)))   # dòng đầu chỗ cắt (dở) đã bỏ, không dòng nào hỏng
        srv.emit('kiem', 'sự kiện thử cho restore_events')                    # có ít nhất một tệp su-kien-*.jsonl, chạy riêng tệp bài này cũng vậy
        goi = []
        that = gat.doc_dong
        with mock.patch.object(gat, 'doc_dong', lambda q, toi_da_byte=None: goi.append(toi_da_byte) or that(q, toi_da_byte)):
            srv.restore_events()
        self.assertTrue(goi and all(goi), goi)

    def test_tao_moi_khong_de(self):
        p = self.p('m.json')
        gat.tao_moi(p, '{"a": 1}', ma_hoa='utf-8')
        self.assertRaises(FileExistsError, gat.tao_moi, p, '{"a": 2}', ma_hoa='utf-8')
        with open(p, 'rb') as f:
            self.assertEqual(f.read(), b'{"a": 1}')
        self.assertEqual(os.listdir(self.d), ['m.json'])

    def test_thay_tam_thu_muc_va_khong_de(self):
        dich = self.p('ky-nang', 'mot')
        os.makedirs(os.path.dirname(dich))
        tam = gat.ten_tam(dich, thu_muc=True)
        self.assertTrue(gat.MAU_TAM.match(os.path.basename(tam)))
        self.assertTrue(os.path.isdir(tam))                                   # thư mục tạm đã được giữ chỗ (mkdir)
        self.viet(os.path.join(tam, 'SKILL.md'), b'# a')
        gat.thay_tam(tam, dich, khong_de=True)
        self.assertTrue(os.path.isfile(os.path.join(dich, 'SKILL.md')))
        tam2 = gat.ten_tam(dich, thu_muc=True)
        self.assertRaises(FileExistsError, gat.thay_tam, tam2, dich, khong_de=True)
        self.assertFalse(os.path.exists(tam2))

    def test_thay_tam_tep_chi_doc_va_lien_ket_cung(self):
        """Bản chép copy2 của tệp chỉ đọc, hay liên kết cứng tới tệp chỉ đọc: vẫn đồng bộ đĩa và thay được, cờ chỉ đọc giữ nguyên."""
        import stat as st
        a = self.p('goc.bin')
        self.viet(a, b'noi dung')
        os.chmod(a, st.S_IREAD)
        self.addCleanup(lambda: [os.chmod(x, st.S_IWRITE | st.S_IREAD) for x in (a, self.p('ban.bin'), self.p('lk.bin')) if os.path.exists(x)])
        tam = gat.ten_tam(self.p('ban.bin'))
        shutil.copy2(a, tam)
        gat.thay_tam(tam, self.p('ban.bin'))
        self.assertFalse(os.stat(self.p('ban.bin')).st_mode & st.S_IWRITE)
        tam = gat.ten_tam(self.p('lk.bin'), giu=False)         # bài tự tạo liên kết cứng (phép chỉ tạo) vào tên này
        try:
            os.link(a, tam)
        except OSError:
            self.skipTest('ổ này không cho liên kết cứng')
        gat.thay_tam(tam, self.p('lk.bin'), khong_de=True)
        self.assertEqual(os.stat(self.p('lk.bin')).st_ino, os.stat(a).st_ino)
        self.assertFalse(os.stat(a).st_mode & st.S_IWRITE)

    @kieu_windows()
    def test_thay_hong_voi_tam_chi_doc_khong_sot_tam(self):
        """Review M v1 PHẢI SỬA 1: thay_tam hỏng (đích bị giữ) với tạm chỉ đọc thì vẫn xoá được tạm."""
        import stat as st
        a = self.p('goc.bin')
        self.viet(a, b'noi dung')
        os.chmod(a, st.S_IREAD)
        self.addCleanup(lambda: [os.chmod(os.path.join(g, t), st.S_IWRITE | st.S_IREAD) for g, _, ts in os.walk(self.d) for t in ts])
        tam = gat.ten_tam(self.p('dich.bin'))
        shutil.copy2(a, tam)
        with mock.patch('os.replace', side_effect=OSError(32, 'đích đang bị giữ')):
            self.assertRaises(OSError, gat.thay_tam, tam, self.p('dich.bin'))
        self.assertEqual(sorted(os.listdir(self.d)), ['goc.bin'])

    @kieu_windows()
    def test_xoa_tam_lien_ket_cung_khong_bo_co_tep_goc(self):
        """Review M v2 PHẢI SỬA 4: tạm là liên kết cứng tới tệp chỉ đọc của nhân viên (chia sẻ Drive giữ bản bằng os.link) dùng chung bản ghi
        tệp với tệp gốc; xoá tạm không bao giờ bỏ cờ chỉ đọc (bỏ là sửa tệp nhân viên, quy tắc bắt buộc 2). Không xoá được thì tạm ở lại trong
        .dang-ghi, báo OSError; phần còn lại của thư mục tạm vẫn dọn; tệp gốc giữ cờ chỉ đọc ở mọi lối (xoa_tam, _xoa, thay_tam hỏng)."""
        import stat as st
        goc = self.p('Kho', 'Nhan-vien', 'An', 'Google-Drive', 'Hop dong.pdf')
        self.viet(goc, b'hop dong')
        os.chmod(goc, st.S_IREAD)
        cho = self.p('Kho', '_DAU-NAO', '.dang-ghi')
        gat.dat_cho_tam(self.p('Kho'), cho)
        self.addCleanup(lambda: [os.chmod(os.path.join(g, t), st.S_IWRITE | st.S_IREAD) for g, _, ts in os.walk(self.d) for t in ts])
        dich = self.p('Kho', 'Luu-tru', '_Drive-chung', 'Hop dong.pdf')
        tam = gat.ten_tam(dich, giu=False)         # bài tự tạo liên kết cứng (phép chỉ tạo) vào tên này
        try:
            os.link(goc, tam)
        except OSError:
            self.skipTest('ổ này không cho liên kết cứng')

        def con_chi_doc():
            self.assertFalse(os.stat(goc).st_mode & st.S_IWRITE, 'tệp nhân viên mất cờ chỉ đọc')
        self.assertRaises(OSError, gat.xoa_tam, tam)
        con_chi_doc()
        self.assertTrue(os.path.exists(tam))
        gat._xoa(tam)
        con_chi_doc()
        with mock.patch('os.replace', side_effect=OSError(32, 'đích đang bị giữ')):
            self.assertRaises(OSError, gat.thay_tam, tam, dich)
        con_chi_doc()
        d = gat.ten_tam(self.p('Kho', 'Chung', 'ky-nang'), thu_muc=True)
        os.link(goc, os.path.join(d, 'lk.pdf'))
        self.viet(os.path.join(d, 'ban.txt'), b'y')
        os.chmod(os.path.join(d, 'ban.txt'), st.S_IREAD)                    # bản copy2 chỉ đọc của chính máy chủ: vẫn dọn được
        self.assertRaises(OSError, gat.xoa_tam, d)
        con_chi_doc()
        self.assertEqual(os.listdir(d), ['lk.pdf'])
        os.chmod(goc, st.S_IWRITE | st.S_IREAD)                              # (chỉ bài kiểm) bàn xoá tệp gốc: tạm chỉ còn một tên, của máy chủ
        os.remove(goc)
        gat.xoa_tam(tam)
        gat.xoa_tam(d)
        self.assertEqual(os.listdir(cho), [])

    def test_doc_dong_giu_ky_tu_tach_dong_unicode(self):
        """Review M v1 NÊN SỬA 7: chỉ tách ở \\n; U+2028, U+0085 trong chuỗi JSON không làm gãy dòng."""
        p = self.p('n.jsonl')
        self.viet(p, json.dumps({'a': 'x y\x85z'}, ensure_ascii=False).encode('utf-8') + b'\r\n{"b": 1}\n')
        self.assertEqual([json.loads(d) for d in gat.doc_dong(p)], [{'a': 'x y\x85z'}, {'b': 1}])

    def test_doc_json_buoc_a_hong_thi_khong_thay_ban_chinh(self):
        """Review M v1 NÊN SỬA 6 (theo lệnh điều phối): chép .hong-* hỏng thì không thay bản chính (không mất bản hỏng), vẫn trả dữ liệu .bak, báo lỗi."""
        p = self.p('q.json')
        self.viet(p, b'{"h')
        self.viet(p + '.bak', b'{"ok": 1}')
        with mock.patch.object(gat, '_giu_hong', side_effect=OSError(28, 'đầy')):
            self.assertEqual(gat.doc_json(p), ({'ok': 1}, 'bak'))
        with open(p, 'rb') as f:
            self.assertEqual(f.read(), b'{"h')
        self.assertIn('loi_ghi', [b['loai'] for b in self.bao])

    def test_chep(self):
        a, b = self.p('a.bin'), self.p('b.bin')
        self.viet(a, b'du lieu')
        os.utime(a, (1000000000, 1000000000))
        gat.chep(a, b, giu_gio=True)
        self.assertEqual(int(os.path.getmtime(b)), 1000000000)
        with open(b, 'rb') as f:
            self.assertEqual(f.read(), b'du lieu')
        self.assertEqual(sorted(os.listdir(self.d)), ['a.bin', 'b.bin'])

    def test_bak_chi_khi_ban_cu_doc_duoc_va_nho(self):
        p = self.p('q.json')
        gat.ghi_json(p, {'a': 1}, bak=True, ma_hoa='utf-8')        # chưa có bản cũ: không .bak
        self.assertFalse(os.path.exists(p + '.bak'))
        self.viet(p, b'')                                            # bản cũ rỗng là hỏng: không thành .bak
        gat.ghi_json(p, {'a': 2}, bak=True, ma_hoa='utf-8')
        self.assertFalse(os.path.exists(p + '.bak'))
        gat.ghi_json(p, {'a': 3}, bak=True, ma_hoa='utf-8')
        with open(p + '.bak', 'rb') as f:
            self.assertEqual(json.loads(f.read()), {'a': 2})
        with mock.patch.object(gat, 'BAK_TOI_DA', 3):
            gat.ghi_json(p, {'a': 4}, bak=True, ma_hoa='utf-8')
            gat.ghi_json(p, {'a': 5}, bak=True, ma_hoa='utf-8')
        with open(p + '.bak', 'rb') as f:
            self.assertEqual(json.loads(f.read()), {'a': 2})
        self.assertEqual([b['loai'] for b in self.bao], ['bak_lon'])   # báo một lần
        t = self.p('so-tay.md')
        gat.ghi_de(t, 'một', bak=True, ma_hoa='utf-8')
        self.viet(t, b'\xff\xfe')
        gat.ghi_de(t, 'hai', bak=True, ma_hoa='utf-8')                  # bản cũ không giải mã chặt được: không thành .bak
        self.assertFalse(os.path.exists(t + '.bak'))


class GhiAnToanDoc(GhiAnToanCho):
    def hong(self, p):
        return sorted(t for t in os.listdir(os.path.dirname(p)) if t.startswith(os.path.basename(p) + '.hong-'))

    def test_doc_json_cac_nhanh(self):
        p = self.p('q.json')
        self.assertEqual(gat.doc_json(p, mac_dinh={'md': 1}), ({'md': 1}, 'mac_dinh'))
        self.viet(p + '.bak', b'{"bak": 1}')
        self.assertEqual(gat.doc_json(p, mac_dinh={}), ({}, 'mac_dinh'))      # bản chính không có: không lấy .bak
        self.viet(p, b'{"chinh": 1}')
        self.assertEqual(gat.doc_json(p), ({'chinh': 1}, 'chinh'))
        self.viet(p, '{"dở'.encode('utf-8'))
        self.assertEqual(gat.doc_json(p), ({'bak': 1}, 'bak'))
        with open(p, 'rb') as f:
            self.assertEqual(f.read(), b'{"bak": 1}')                         # bản chính đã thay bằng .bak
        self.assertEqual(len(self.hong(p)), 1)
        with open(os.path.join(self.d, self.hong(p)[0]), 'rb') as f:
            self.assertEqual(f.read(), '{"dở'.encode('utf-8'))
        self.assertEqual([b['loai'] for b in self.bao], ['lay_bak'])
        self.assertEqual(gat.doc_json(p), ({'bak': 1}, 'chinh'))
        self.assertEqual(len(self.bao), 1)
        self.assertEqual(gat.doc_json(p, kiem=lambda o: 'x' in o, mac_dinh=0), (0, 'hong'))   # kiem dạng: chính và .bak đều không qua

    def test_hong_trung_ma_bam_van_lay_bak(self):
        """Đã có .hong-* trùng mã băm (bị giết giữa chép .hong và thay .bak) thì vẫn lấy .bak, không chép thêm, không báo chưa lấy lại."""
        p = self.p('q.json')
        self.viet(p, b'{"h')
        self.viet(p + '.hong-20260101-000000', b'{"h')
        self.viet(p + '.bak', b'{"ok": 1}')
        self.assertEqual(gat.doc_json(p), ({'ok': 1}, 'bak'))
        self.assertEqual(len(self.hong(p)), 1)
        self.assertEqual([b['loai'] for b in self.bao], ['lay_bak'])

    def test_tam_do_cua_buoc_a_khong_tinh_la_ban_hong(self):
        """Tạm dở của bước a (<p>.hong-<giờ>.<pid>.<n>.dang-ghi.tmp, bị giết trước khi đổi tên) dù trùng mã băm vẫn không tính là bản .hong đã
        có: vẫn chép một bản .hong thật (review B v2 NÊN SỬA 3, bản máy chủ)."""
        p = self.p('q.json')
        self.viet(p, b'{"h')
        self.viet(p + '.hong-20260101-000000.4242.1.dang-ghi.tmp', b'{"h')
        self.viet(p + '.bak', b'{"ok": 1}')
        self.assertEqual(gat.doc_json(p), ({'ok': 1}, 'bak'))
        that = [t for t in self.hong(p) if not gat.MAU_TAM.match(t)]
        self.assertEqual(len(that), 1)
        with open(os.path.join(self.d, that[0]), 'rb') as f:
            self.assertEqual(f.read(), b'{"h')

    def test_rong_lap_lai_van_lay_bak(self):
        p = self.p('q.json')
        self.viet(p + '.bak', b'{"ok": 1}')
        for _ in range(3):
            self.viet(p, b'')
            self.assertEqual(gat.doc_json(p), ({'ok': 1}, 'bak'))
        self.assertEqual(len(self.hong(p)), 1)
        self.assertEqual([b['loai'] for b in self.bao], ['lay_bak'] * 3)

    def test_khong_bak_bao_mot_lan(self):
        p = self.p('q.json')
        self.viet(p, b'')
        for _ in range(3):
            self.assertEqual(gat.doc_json(p, mac_dinh=[]), ([], 'hong'))
        self.assertEqual([b['loai'] for b in self.bao], ['chua_lay_lai'])
        self.assertEqual(len(self.hong(p)), 1)
        with open(p, 'rb') as f:
            self.assertEqual(f.read(), b'')                                    # bản chính hỏng để nguyên, đã giữ bản chép
        self.viet(p, b'{"k')                                                   # hỏng kiểu khác: chép thêm, báo lại
        gat.doc_json(p)
        self.assertEqual([b['loai'] for b in self.bao], ['chua_lay_lai', 'chua_lay_lai'])
        self.assertEqual(len(self.hong(p)), 2)

    def test_doc_hong_roi_ghi_hai_lan_giu_bak(self):
        """Đọc hỏng rồi ghi hai lần: .bak không bao giờ bị đè bằng trạng thái rỗng (FR-037, CHK003)."""
        p = self.p('q.json')
        self.viet(p, b'{"h')
        self.viet(p + '.bak', b'{"tot": 1}')
        v, _ = gat.doc_json(p)
        gat.ghi_json(p, dict(v, lan=1), bak=True, ma_hoa='utf-8')
        with open(p + '.bak', 'rb') as f:
            self.assertEqual(json.loads(f.read()), {'tot': 1})
        gat.ghi_json(p, dict(v, lan=2), bak=True, ma_hoa='utf-8')
        with open(p + '.bak', 'rb') as f:
            self.assertEqual(json.loads(f.read()), {'tot': 1, 'lan': 1})

    def test_doc_chu(self):
        p = self.p('doi-hinh.md')
        self.viet(p, 'một\r\nhai'.encode('utf-8'))
        self.assertEqual(gat.doc_chu(p, ma_hoa='utf-8'), ('một\nhai', 'chinh'))
        self.viet(p + '.bak', 'cũ'.encode('utf-8'))
        self.viet(p, 'ò'.encode('utf-8')[:1])
        self.assertEqual(gat.doc_chu(p, ma_hoa='utf-8'), ('cũ', 'bak'))
        self.viet(p, b'')
        os.remove(p + '.bak')
        self.assertEqual(gat.doc_chu(p, mac_dinh='', ma_hoa='utf-8'), ('', 'hong'))


class GhiAnToanChoTam(GhiAnToanCho):
    def test_cho_dat_tam(self):
        """Đích trong kho: tạm trong .dang-ghi; đích ngoài kho: tạm cạnh đích, không bao giờ vào kho; chưa đặt chỗ: cạnh đích."""
        kho = self.p('Kho')
        cho = os.path.join(kho, '_DAU-NAO', '.dang-ghi')
        ngoai = self.p('AppData', 'TrungTam')
        os.makedirs(ngoai)
        os.makedirs(os.path.join(kho, 'Nhat-ky'))
        gat._CHO.update(kho=None, thu_muc=None)
        t = gat.ten_tam(os.path.join(kho, 'Nhat-ky', 'a.json'), giu=False)
        self.assertEqual(os.path.dirname(t), os.path.join(kho, 'Nhat-ky'))
        gat.dat_cho_tam(kho, cho)
        t1 = gat.ten_tam(os.path.join(kho, 'Nhat-ky', 'a.json'), giu=False)
        t2 = gat.ten_tam(os.path.join(kho, 'Nhat-ky', 'a.json'), giu=False)
        self.assertEqual(os.path.dirname(t1), cho)
        self.assertNotEqual(t1, t2)
        self.assertTrue(gat.MAU_TAM.match(os.path.basename(t1)))
        self.assertTrue(os.path.basename(t1).startswith('a.json.%d.' % os.getpid()))
        self.assertEqual(os.path.dirname(gat.ten_tam(os.path.join(ngoai, 'trang.khoa'), giu=False)), ngoai)
        self.assertEqual(os.path.dirname(gat.ten_tam(os.path.join(kho + '-cach-ly', 'so.json'), giu=False)), kho + '-cach-ly')
        nhan = []
        that = gat._ghi_tam

        def ghi_tam(d, *a):
            r = that(d, *a)
            nhan.append(r)
            return r

        with mock.patch.object(gat, '_ghi_tam', ghi_tam):
            gat.ghi_de(os.path.join(ngoai, 'may.khoa'), b'k')
            gat.ghi_json(os.path.join(kho, 'Nhat-ky', 'a.json'), {'a': 1}, bak=True, ma_hoa='utf-8')
        self.assertEqual(os.path.dirname(nhan[0]), ngoai)
        self.assertEqual(os.path.dirname(nhan[1]), cho)
        self.assertEqual(os.listdir(cho), [])
        self.assertEqual(os.listdir(ngoai), ['may.khoa'])
        self.assertEqual(os.listdir(os.path.join(kho, 'Nhat-ky')), ['a.json'])


class GhiAnToanDoiTen(GhiAnToanCho):
    """Codex gói 2 mục 2: dời tệp hay thư mục ở chỗ ghi B22 là đổi tên một bước (gat.doi_ten), không đè, và không bao giờ lùi sang chép rồi
    xoá như shutil.move (bị giết giữa lần chép là để lại đích dở). Đổi tên không được (khác ổ, bị giữ) thì báo lỗi, nguồn còn nguyên."""

    def test_doi_ten_khong_de_khong_chep(self):
        a, b = self.p('a.txt'), self.p('b.txt')
        self.viet(a, b'a')
        self.viet(b, b'b')
        self.assertRaises(FileExistsError, gat.doi_ten, a, b)
        with open(b, 'rb') as f:
            self.assertEqual(f.read(), b'b')
        os.remove(b)
        with mock.patch('os.rename', side_effect=OSError(18, 'khác ổ')), mock.patch('os.replace', side_effect=OSError(18, 'khác ổ')):
            self.assertRaises(OSError, gat.doi_ten, a, b)
        self.assertFalse(os.path.exists(b))
        gat.doi_ten(a, b)
        self.assertEqual((os.path.exists(a), os.path.exists(b)), (False, True))

    def test_cach_ly_khong_chep_khi_doi_ten_hong(self):
        from thienkhu import giao_dich
        nguon = self.p('Kho', 'Nhan-vien', 'An', 'Hop dong.txt')
        self.viet(nguon, b'hop dong')
        goc = self.p('Kho-cach-ly')
        with mock.patch('os.rename', side_effect=OSError(18, 'khác ổ')), mock.patch('os.replace', side_effect=OSError(18, 'khác ổ')):
            self.assertRaises(OSError, giao_dich.cach_ly, goc, 'An', 'gd1', 'gui-len', nguon, 'Hop dong.txt')
        self.assertTrue(os.path.exists(nguon))
        self.assertEqual([t for _g, _d, ts in os.walk(goc) for t in ts], [])          # không có bản chép dở trong khu cách ly
        d1 = giao_dich.cach_ly(goc, 'An', 'gd1', 'gui-len', nguon, 'Hop dong.txt')
        self.viet(nguon, b'ban hai')
        d2 = giao_dich.cach_ly(goc, 'An', 'gd1', 'gui-len', nguon, 'Hop dong.txt')
        self.assertEqual((os.path.basename(d1), os.path.basename(d2)), ('Hop dong.txt', 'Hop dong (2).txt'))   # trùng tên: tên kế, không đè
        with open(d1, 'rb') as f:
            self.assertEqual(f.read(), b'hop dong')

    def test_dua_ky_nang_chung_khong_chep_khi_doi_ten_hong(self):
        """Đưa lại kỹ năng: bản chung cũ dời vào Cho-xoa bằng đổi tên một bước; đổi tên hỏng thì báo lỗi, bản chung cũ còn nguyên chỗ."""
        goc = os.path.join(KHO, 'Nhan-vien', 'An', '_ky-nang', 'kn-doi-ten')
        dich = os.path.join(srv.KN_CHUNG, 'kn-doi-ten')
        self.addCleanup(lambda: srv.stats(srv.walk()))                 # chạy sau cùng: bản trạng thái kho trở lại như trước bài
        self.addCleanup(shutil.rmtree, goc, True)
        self.addCleanup(shutil.rmtree, dich, True)
        viet(os.path.join(goc, 'SKILL.md'), '---\nname: kn-doi-ten\ndescription: Bản mới\n---\n')
        viet(os.path.join(dich, 'SKILL.md'), '---\nname: kn-doi-ten\ndescription: Bản cũ\n---\n')
        srv.stats(srv.walk())
        cho = os.path.join(KHO, '_DAU-NAO', 'Cho-xoa')
        truoc = set(os.listdir(cho)) if os.path.isdir(cho) else set()
        that = os.rename

        def doi(a, b):
            if 'Cho-xoa' in str(b):
                raise OSError(18, 'khác ổ')
            return that(a, b)
        with mock.patch('os.rename', doi), mock.patch('os.replace', doi):
            r = post('/api/act', {'do': 'skill_share', 'staff': 'An', 'skill': 'kn-doi-ten'})[1]
        self.assertIn('error', r)
        with open(os.path.join(dich, 'SKILL.md'), encoding='utf-8') as f:
            self.assertIn('Bản cũ', f.read())
        sau = set(os.listdir(cho)) if os.path.isdir(cho) else set()
        self.assertEqual(sorted(x for x in sau - truoc if 'kn-doi-ten' in x), [])     # không có bản chép dở trong Cho-xoa


class GhiAnToanTenTam(GhiAnToanCho):
    """Codex gói 1 mục 2 (T021): tên tạm sót trùng số tiến trình và số đếm có thể là liên kết cứng tới tệp khác (tệp nhân viên). ten_tam
    không bao giờ trả tên đã có; chỗ tự tạo nội dung tạm (ghi an toàn, chia sẻ Drive) không bao giờ mở cắt ngắn hay chép vào tên đã có;
    tạm sót không phải của lượt này thì không bị xoá."""

    def dat_tam_sot(self, dich, n):
        import stat as st
        nv = self.p('Kho', 'Nhan-vien', 'An', 'Google-Drive', 'Bao gia.txt')
        self.viet(nv, b'cua nhan vien')
        cho = self.p('Kho', '_DAU-NAO', '.dang-ghi')
        gat.dat_cho_tam(self.p('Kho'), cho)
        sot = os.path.join(cho, '%s.%d.%d.dang-ghi.tmp' % (os.path.basename(dich), os.getpid(), n))
        os.makedirs(cho, exist_ok=True)
        try:
            os.link(nv, sot)
        except OSError:
            self.skipTest('ổ này không cho liên kết cứng')
        self.addCleanup(lambda: [os.chmod(os.path.join(g, t), st.S_IWRITE | st.S_IREAD) for g, _, ts in os.walk(self.d) for t in ts])
        return nv, sot, os.stat(nv).st_mode

    def con_nguyen(self, nv, sot, mode):
        with open(nv, 'rb') as f:
            self.assertEqual(f.read(), b'cua nhan vien')
        self.assertEqual(os.stat(nv).st_mode, mode)
        self.assertTrue(os.path.exists(sot))                     # tạm sót không phải của lượt này: không xoá

    def test_ghi_khong_xuyen_qua_tam_sot(self):
        import itertools
        dich = self.p('Kho', '_DAU-NAO', 'Nhat-ky', 'so.json')
        n = 7000000 + random.randrange(1000000)
        nv, sot, mode = self.dat_tam_sot(dich, n)
        os.makedirs(os.path.dirname(dich), exist_ok=True)
        with mock.patch.object(gat, '_dem', itertools.count(n)):
            self.assertNotEqual(gat.ten_tam(dich), sot)
        with mock.patch.object(gat, '_dem', itertools.count(n)):
            gat.ghi_json(dich, {'a': 1}, ma_hoa='utf-8')
        self.con_nguyen(nv, sot, mode)
        self.assertEqual(gat.doc_json(dich), ({'a': 1}, 'chinh'))

    def test_chia_se_khong_chep_vao_ten_tam_da_co(self):
        """_giao: ten_tam trả một tên vừa bị chiếm (đua) thì chọn tên khác, không copy2 xuyên qua liên kết."""
        nguon = self.p('Kho', 'Luu-tru', '_Drive-chung', 'Muc', 'Hop dong.txt')
        self.viet(nguon, b'ban chia se')
        dich = os.path.join(KHO, 'Nhan-vien', 'Binh', tai_lieu.NHAN, 'Muc', 'Hop dong.txt')
        nv, sot, mode = self.dat_tam_sot(dich, 1)
        self.addCleanup(shutil.rmtree, os.path.join(KHO, 'Nhan-vien', 'Binh', tai_lieu.NHAN), True)
        that, lan = gat.ten_tam, []

        def ten(d, thu_muc=False, giu=True):
            lan.append(d)
            return sot if len(lan) == 1 else that(d, thu_muc, giu)
        that_link = os.link
        with mock.patch.object(gat, 'ten_tam', ten), \
                mock.patch('os.link', lambda a, b: (_ for _ in ()).throw(FileExistsError(b)) if b == sot else that_link(a, b)):
            rel = mc.chia_se._giao('Binh', nguon, 'Muc/Hop dong.txt')
        self.con_nguyen(nv, sot, mode)
        with open(os.path.join(KHO, 'Nhan-vien', 'Binh', *rel.split('/')), 'rb') as f:
            self.assertEqual(f.read(), b'ban chia se')


class GhiAnToanPhucHoiDua(GhiAnToanCho):
    def test_ban_chinh_vua_duoc_ghi_moi_thi_khong_lay_bak_de(self):
        """Codex gói 1 mục 8: giữa lúc đọc bản chính hỏng và lúc lấy .bak thay nó, một luồng khác ghi xong sổ mới. Luồng phục hồi không được
        ghi lùi: bản chính vừa đổi (khác bản hỏng đã đọc) thì thôi, không thay bằng .bak."""
        p = self.p('so.json')
        self.viet(p, b'{"h')
        self.viet(p + '.bak', b'{"cu": 1}')
        that = gat._giu_hong

        def giu(q, b):
            r = that(q, b)
            gat.ghi_json(q, {'moi': 2}, ma_hoa='utf-8')       # luồng khác ghi xong bản mới đúng lúc này
            return r
        with mock.patch.object(gat, '_giu_hong', giu):
            gt, nguon = gat.doc_json(p)
        with open(p, 'rb') as f:
            self.assertEqual(json.loads(f.read()), {'moi': 2})
        self.assertEqual((gt, nguon), ({'moi': 2}, 'chinh'))
        self.assertNotIn('lay_bak', [b['loai'] for b in self.bao])

    @kieu_windows()
    def test_khong_thay_duoc_ban_hong_thi_dung_bak_bao_va_giu_bak(self):
        """Codex gói 1 mục 7 (T018): bản chính hỏng mà không thay được bằng .bak (chỉ đọc, đang bị giữ): dùng dữ liệu .bak trong bộ nhớ,
        báo "chưa lấy lại được" một lần (dù đọc nhiều lần), không ném lỗi; hai lần ghi kế tiếp hỏng theo mà .bak tốt còn nguyên byte."""
        import stat as st
        p = self.p('so.json')
        self.viet(p, b'{"h')
        self.viet(p + '.bak', b'{"cu": 1}')
        os.chmod(p, st.S_IREAD)
        self.addCleanup(lambda: os.path.exists(p) and os.chmod(p, st.S_IWRITE | st.S_IREAD))
        for _ in range(2):
            self.assertEqual(gat.doc_json(p), ({'cu': 1}, 'bak'))
        self.assertEqual([b['loai'] for b in self.bao if b['loai'] in ('chua_lay_lai', 'lay_bak')], ['chua_lay_lai'])
        for _ in range(2):
            self.assertRaises(OSError, gat.ghi_json, p, {'moi': 1}, bak=True, ma_hoa='utf-8')
            with open(p + '.bak', 'rb') as f:
                self.assertEqual(f.read(), b'{"cu": 1}')
        with open(p, 'rb') as f:
            self.assertEqual(f.read(), b'{"h')

    @kieu_windows()
    def test_khong_bao_gio_chmod_qua_lien_ket_cung(self):
        """Codex gói 2 mục 3: suốt đường đồng bộ đĩa và dọn tạm (thay_tam, xoa_tam, _xoa, thư mục tạm), kể cả khi bị ngắt giữa chừng
        (KeyboardInterrupt lúc thay), không lời gọi chmod nào chạm tạm là liên kết cứng hay tệp gốc của nó; tệp gốc giữ cờ chỉ đọc."""
        import stat as st
        goc = self.p('Kho', 'Nhan-vien', 'An', 'Google-Drive', 'Hop dong.pdf')
        self.viet(goc, b'hop dong')
        os.chmod(goc, st.S_IREAD)
        gat.dat_cho_tam(self.p('Kho'), self.p('Kho', '_DAU-NAO', '.dang-ghi'))
        self.addCleanup(lambda: [os.chmod(os.path.join(g, t), st.S_IWRITE | st.S_IREAD) for g, _, ts in os.walk(self.d) for t in ts])
        dich = self.p('Kho', 'Luu-tru', '_Drive-chung', 'Hop dong.pdf')
        goi, that = [], os.chmod

        def bao_ve(p):                     # nhận diện ngay lúc gọi chmod (Codex lượt 2 gói 2b mục 4): tệp gốc hay một tên khác của nó
            try:
                return os.path.samefile(p, goc) or not os.path.isdir(p) and os.stat(p).st_nlink > 1   # thư mục Linux có st_nlink ≥ 2
            except OSError:
                return False
        with mock.patch('os.chmod', lambda p, *a, **k: goi.append((p, bao_ve(p))) or that(p, *a, **k)):
            for loi in (OSError(32, 'đích đang bị giữ'), KeyboardInterrupt()):
                tam = gat.ten_tam(dich, giu=False)         # bài tự tạo liên kết cứng (phép chỉ tạo) vào tên này
                try:
                    os.link(goc, tam)
                except OSError:
                    self.skipTest('ổ này không cho liên kết cứng')
                with mock.patch('os.replace', side_effect=loi):
                    self.assertRaises(type(loi), gat.thay_tam, tam, dich)
                gat._xoa(tam)
                self.assertRaises(OSError, gat.xoa_tam, tam)
            d = gat.ten_tam(self.p('Kho', 'Chung', 'kn'), thu_muc=True)
            os.link(goc, os.path.join(d, 'lk.pdf'))
            self.assertRaises(OSError, gat.xoa_tam, d)
        self.assertEqual([p for p, bv in goi if bv], [])
        self.assertFalse(os.stat(goc).st_mode & st.S_IWRITE)


class GhiAnToanGiuCho(GhiAnToanCho):
    """Codex lượt 2 gói 1b mục 1, gói 2b mục 4: tên tạm bị chiếm ngay giữa phép kiểm "chưa có" và lúc tạo. ten_tam giữ chỗ bằng phép chỉ tạo
    (tệp: tạo 'x'; thư mục: mkdir), trùng thì tên kế; đường chép (gat.chep) không ghi xuyên liên kết cứng vào tệp nhân viên; kỹ năng (thư mục
    tạm) không bao giờ xoá thư mục không phải của lượt mình."""

    def chiem(self, dich, n, thu_muc=False):
        import itertools
        cho = self.p('Kho', '_DAU-NAO', '.dang-ghi')
        gat.dat_cho_tam(self.p('Kho'), cho)
        sot = os.path.join(cho, '%s.%d.%d.dang-ghi.tmp' % (os.path.basename(dich), os.getpid(), n))
        that = os.path.lexists
        p1 = mock.patch.object(gat, '_dem', itertools.count(n))
        p2 = mock.patch('os.path.lexists', lambda q: False if os.path.normcase(q) == os.path.normcase(sot) else that(q))
        return sot, p1, p2

    def test_chep_khong_xuyen_qua_ten_bi_chiem_luc_tao(self):
        import stat as st
        nv = self.p('Kho', 'Nhan-vien', 'An', 'Bao gia.txt')
        self.viet(nv, b'cua nhan vien')
        nguon = self.p('nguon.txt')
        self.viet(nguon, b'ban chep')
        dich = self.p('Kho', 'Luu-tru', 'ban.txt')
        os.makedirs(os.path.dirname(dich))
        sot, p1, p2 = self.chiem(dich, 8100000 + random.randrange(100000))
        try:
            os.link(nv, sot)
        except OSError:
            self.skipTest('ổ này không cho liên kết cứng')
        self.addCleanup(lambda: [os.chmod(os.path.join(g, t), st.S_IWRITE | st.S_IREAD) for g, _, ts in os.walk(self.d) for t in ts])
        mode = os.stat(nv).st_mode
        with p1, p2:
            gat.chep(nguon, dich)
        with open(nv, 'rb') as f:
            self.assertEqual(f.read(), b'cua nhan vien')
        self.assertEqual(os.stat(nv).st_mode, mode)
        self.assertTrue(os.path.exists(sot))
        with open(dich, 'rb') as f:
            self.assertEqual(f.read(), b'ban chep')

    def test_ky_nang_khong_xoa_thu_muc_khong_phai_cua_minh(self):
        from thienkhu import ky_nang
        nguon = self.p('nguon-kn')
        self.viet(os.path.join(nguon, 'SKILL.md'), b'---\nname: kn\ndescription: x\n---\n')
        dich = self.p('Kho', 'Chung', 'Claude', 'ky-nang', 'kn')
        os.makedirs(os.path.dirname(dich))
        sot, p1, p2 = self.chiem(dich, 8200000 + random.randrange(100000), thu_muc=True)
        self.viet(os.path.join(sot, 'cua-nguoi-khac.txt'), b'giu')
        with p1, p2:
            ky_nang.chep(nguon, dich)
        self.assertTrue(os.path.isfile(os.path.join(sot, 'cua-nguoi-khac.txt')))
        self.assertTrue(os.path.isfile(os.path.join(dich, 'SKILL.md')))

    @kieu_windows()
    def test_khong_biet_so_lien_ket_thi_khong_chmod(self):
        """Codex lượt 2 gói 1b mục 2: không xác định được số liên kết (stat lỗi) thì coi như có thể là tệp của người khác: không chmod, báo lỗi."""
        import stat as st
        p = self.p('tam.4242.1.dang-ghi.tmp')
        self.viet(p, b'x')
        os.chmod(p, st.S_IREAD)
        self.addCleanup(lambda: os.path.exists(p) and os.chmod(p, st.S_IWRITE | st.S_IREAD))
        that_stat, goi = os.stat, []

        def stat(q, *a, **k):
            if os.path.normcase(os.path.abspath(q)) == os.path.normcase(p) and not k.get('follow_symlinks', True) is False:
                raise PermissionError(13, 'không đọc được thuộc tính')
            return that_stat(q, *a, **k)
        with mock.patch('os.stat', stat), mock.patch('os.chmod', lambda q, *a, **k: goi.append(q)):
            self.assertRaises(OSError, gat.xoa_tam, p)
        self.assertEqual(goi, [])


    def test_dich_chua_co_thu_muc_cha_khi_tam_o_dang_ghi(self):
        """Review gộp B22-1 PHẢI SỬA 1: máy chủ thật đã đặt chỗ tạm (.dang-ghi), đích nằm trong thư mục chưa có (tải kỹ năng lên: Cho-xoa\
        ky-nang-tai-len-<lúc>\<tên>): đặt được, không báo sai "không thấy SKILL.md". Trước B22 tạm nằm cạnh đích nên makedirs(tạm) tạo cả thư mục
        cha; nay thay_tam tự tạo thư mục cha của đích."""
        from thienkhu import ky_nang
        kho = self.p('Kho')
        gat.dat_cho_tam(kho, os.path.join(kho, '_DAU-NAO', '.dang-ghi'))
        thu = os.path.join(kho, '_DAU-NAO', 'Cho-xoa', 'ky-nang-tai-len-1')
        ten, n, bo = ky_nang.nhan([{'path': 'SKILL.md', 'text': '---\nname: soan-hop-dong\ndescription: x\n---\n'}], thu)
        self.assertEqual((ten, n, bo), ('soan-hop-dong', 1, 0))
        self.assertTrue(os.path.isfile(os.path.join(thu, 'soan-hop-dong', 'SKILL.md')))
        dich = os.path.join(kho, 'Luu-tru', 'Moi', 'Con', 'so.json')                  # mọi chỗ ghi qua bộ chuyển: thư mục cha chưa có
        gat.ghi_json(dich, {'a': 1}, ma_hoa='utf-8')
        gat.tao_moi(os.path.join(kho, 'Luu-tru', 'Moi2', 'a.txt'), 'x', ma_hoa='utf-8')
        self.assertEqual(gat.doc_json(dich), ({'a': 1}, 'chinh'))

    def test_doc_dong_duyet_tung_dong_khong_doc_ca_tep(self):
        """Codex lượt 2 gói 1b mục 9: doc_dong (sổ ngân hàng đọc không giới hạn) duyệt từng dòng byte, không đọc cả tệp vào bộ nhớ một lần;
        dòng UTF-8 hỏng vẫn bỏ riêng; có giới hạn byte thì vẫn chỉ phần đuôi."""
        p = self.p('so.jsonl')
        self.viet(p, b'{"a": 1}\r\n{"b": "\xff"}\n{"c": 3}\n')
        doc, that = [], open

        class Tep:
            def __init__(s, f):
                s.f = f

            def read(s, n=-1):
                doc.append(n)
                return s.f.read(n)

            def __iter__(s):
                return iter(s.f)

            def seek(s, *a):
                return s.f.seek(*a)

            def tell(s):
                return s.f.tell()

            def __enter__(s):
                return s

            def __exit__(s, *a):
                s.f.close()
        with mock.patch.object(gat, 'open', lambda q, *a, **k: Tep(that(q, *a, **k)), create=True):
            self.assertEqual(gat.doc_dong(p), ['{"a": 1}', '{"c": 3}'])
            self.assertEqual(gat.doc_dong(p, toi_da_byte=9), ['{"c": 3}'])
            self.assertEqual(gat.doc_dong(p, toi_da_byte=10 ** 6), ['{"a": 1}', '{"c": 3}'])     # giới hạn lớn hơn tệp: đọc từ đầu
        self.assertEqual([n for n in doc if n is None or n < 0], [])

    def test_ghi_moi_sau_lan_doi_chieu_cuoi_khong_bi_bak_de(self):
        """Codex lượt 2 gói 1b mục 6: một luồng khác ghi xong sổ mới NGAY SAU lần đối chiếu cuối của bước lấy .bak (trong lúc bước b đang ghi
        .bak vào bản chính): bản mới phải còn nguyên. Khoá theo đích: kiểm và thay trong cùng khoá, lần ghi kia chờ rồi mới ghi."""
        import threading as th
        p = self.p('so.json')
        self.viet(p, b'{"h')
        self.viet(p + '.bak', b'{"cu": 1}')
        that, khac = os.replace, []

        def thay(a, b):
            if not khac and os.path.normcase(os.path.abspath(b)) == os.path.normcase(os.path.abspath(p)):   # phép thay của bước b, sau lần
                t = th.Thread(target=lambda: gat.ghi_json(p, {'moi': 2}, ma_hoa='utf-8'))                   # đối chiếu cuối
                khac.append(t)
                t.start()
                t.join(0.5)                                            # có khoá: luồng kia chờ; không khoá: nó ghi xong ngay
            return that(a, b)
        with mock.patch('os.replace', thay):
            gat.doc_json(p)
        khac[0].join(5)
        with open(p, 'rb') as f:
            self.assertEqual(json.loads(f.read()), {'moi': 2})

    def doc(self, p):
        with open(p, 'rb') as f:
            return f.read()

    def test_khong_giu_duoc_ban_hong_thi_bao_chua_lay_lai(self):
        """Codex lượt 2 gói 1b mục 5: không chép được bản hỏng sang .hong-* (ổ đầy): báo chua_lay_lai đúng tên sổ, một lần dù đọc nhiều lần,
        có .bak (dữ liệu .bak trong bộ nhớ) hay không; hai lần ghi kế tiếp: lần đầu không đụng .bak tốt, lần sau .bak là bản vừa ghi."""
        p, q = self.p('co.json'), self.p('khong.json')
        self.viet(p, b'{"h')
        self.viet(p + '.bak', b'{"cu": 1}')
        self.viet(q, b'{"h')
        with mock.patch.object(gat, '_giu_hong', side_effect=OSError(28, 'đầy')):
            for _ in range(2):
                self.assertEqual(gat.doc_json(p), ({'cu': 1}, 'bak'))
                self.assertEqual(gat.doc_json(q, {}), ({}, 'hong'))
        self.assertEqual(sorted(os.path.basename(b['tep']) for b in self.bao if b['loai'] == 'chua_lay_lai'), ['co.json', 'khong.json'])
        self.assertEqual(self.doc(p), b'{"h')
        gat.ghi_json(p, {'moi': 1}, bak=True, ma_hoa='utf-8')
        self.assertEqual((self.doc(p + '.bak'), json.loads(self.doc(p))), (b'{"cu": 1}', {'moi': 1}))
        gat.ghi_json(p, {'moi': 2}, bak=True, ma_hoa='utf-8')
        self.assertEqual((json.loads(self.doc(p + '.bak')), json.loads(self.doc(p))), ({'moi': 1}, {'moi': 2}))

    def test_doc_ban_chinh_loi_khi_lam_bak_thi_khong_thay(self):
        """Codex lượt 2 gói 1b mục 5: đọc bản chính để làm .bak hỏng vì lỗi khác "không có tệp" (đang bị giữ): không thay bản chính (thế hệ
        cuối dùng được còn nguyên), lần ghi ném OSError; hai lần như vậy liền nhau; hết lỗi thì lần ghi sau xoay .bak như thường."""
        p = self.p('so.json')
        self.viet(p, b'{"g": 1}')
        self.viet(p + '.bak', b'{"g": 0}')
        that = gat._doc_byte

        def doc(q):
            if os.path.normcase(q) == os.path.normcase(p):
                raise PermissionError(13, 'đang bị giữ')
            return that(q)
        with mock.patch.object(gat, '_doc_byte', doc):
            for _ in range(2):
                self.assertRaises(OSError, gat.ghi_json, p, {'g': 2}, bak=True, ma_hoa='utf-8')
                self.assertEqual((self.doc(p), self.doc(p + '.bak')), (b'{"g": 1}', b'{"g": 0}'))
        gat.ghi_json(p, {'g': 3}, bak=True, ma_hoa='utf-8')
        self.assertEqual((json.loads(self.doc(p)), self.doc(p + '.bak')), ({'g': 3}, b'{"g": 1}'))
        self.assertEqual(sorted(os.listdir(self.d)), ['so.json', 'so.json.bak'])

    def test_loi_o_buoc_dat_bak_thi_giu_ca_hai_qua_hai_lan_ghi(self):
        """Codex lượt 2 gói 2b mục 5: lỗi riêng ở bước đặt .bak (phép thay vào p.bak), bản chính vẫn thay được: hai lần ghi liên tiếp đều ném
        OSError và sau từng lần cả bản chính lẫn .bak giữ nguyên byte; hết lỗi thì lần ghi sau xoay đúng."""
        p = self.p('so.json')
        self.viet(p, b'{"g": 1}')
        self.viet(p + '.bak', b'{"g": 0}')
        that = os.replace

        def thay(a, b):
            if os.path.normcase(os.path.abspath(b)) == os.path.normcase(os.path.abspath(p + '.bak')):
                raise OSError(28, 'đầy')
            return that(a, b)
        with mock.patch('os.replace', thay):
            for k in range(2):
                self.assertRaises(OSError, gat.ghi_json, p, {'g': 2 + k}, bak=True, ma_hoa='utf-8')
                self.assertEqual((self.doc(p), self.doc(p + '.bak')), (b'{"g": 1}', b'{"g": 0}'))
        gat.ghi_json(p, {'g': 4}, bak=True, ma_hoa='utf-8')
        self.assertEqual((json.loads(self.doc(p)), self.doc(p + '.bak')), ({'g': 4}, b'{"g": 1}'))
        self.assertEqual(sorted(os.listdir(self.d)), ['so.json', 'so.json.bak'])

    def test_khong_thay_duoc_ban_hong_loi_o_phep_thay(self):
        """Codex lượt 2 gói 2b mục 5: như ca bản chính chỉ đọc, nhưng gây lỗi ngay ở phép thay bản chính (cờ chỉ đọc khác nhau giữa các hệ):
        dữ liệu .bak trong bộ nhớ, báo chua_lay_lai một lần; hai lần ghi kế tiếp hỏng theo, .bak tốt và bản hỏng còn nguyên byte."""
        p = self.p('so.json')
        self.viet(p, b'{"h')
        self.viet(p + '.bak', b'{"cu": 1}')
        that = os.replace

        def thay(a, b):
            if os.path.normcase(os.path.abspath(b)) == os.path.normcase(os.path.abspath(p)):
                raise PermissionError(13, 'đang bị giữ')
            return that(a, b)
        with mock.patch('os.replace', thay):
            for _ in range(2):
                self.assertEqual(gat.doc_json(p), ({'cu': 1}, 'bak'))
            self.assertEqual([b['loai'] for b in self.bao if b['loai'] in ('chua_lay_lai', 'lay_bak')], ['chua_lay_lai'])
            for _ in range(2):
                self.assertRaises(OSError, gat.ghi_json, p, {'moi': 1}, bak=True, ma_hoa='utf-8')
                self.assertEqual((self.doc(p), self.doc(p + '.bak')), (b'{"h', b'{"cu": 1}'))

    def test_tam_canh_dich_khi_thu_muc_dich_chua_co(self):
        """Hồi quy của lần giữ chỗ tên tạm (Codex lượt 2 gói 1b mục 1): chưa đặt chỗ tạm riêng (công cụ, kiểm thử) và thư mục của đích chưa
        có: ghi_json, tao_moi vẫn tạo thư mục như trước B22 (tạm cạnh đích mở kiểu 'x' cần thư mục đó)."""
        gat._CHO.update(kho=None, thu_muc=None)
        p, q = self.p('moi', 'so.json'), self.p('moi2', 'x.bin')
        gat.ghi_json(p, {'a': 1}, bak=True, ma_hoa='utf-8')
        gat.tao_moi(q, b'x')
        self.assertEqual((json.loads(self.doc(p)), self.doc(q)), ({'a': 1}, b'x'))

    def test_doi_chieu_lai_truoc_moi_lan_thu_thay(self):
        """Review gộp B22-1 NÊN SỬA 4: bản chính đang bị một trình soạn thảo ngoài giữ (lần thay đầu bị từ chối) và nó lưu xong bản mới trước
        lần thử lại: bước b đối chiếu lại trước mỗi lần thử, thấy bản chính đã đổi thì bỏ lần thay (xoá tạm), bản vừa lưu còn nguyên."""
        p = self.p('so.json')
        self.viet(p, b'{"h')
        self.viet(p + '.bak', b'{"cu": 1}')
        that, lan = os.replace, []

        def thay(a, b):
            if not lan and os.path.normcase(os.path.abspath(b)) == os.path.normcase(os.path.abspath(p)):
                lan.append(a)
                with open(p, 'wb') as f:                               # trình soạn thảo lưu bản mới trong lúc giữ tệp
                    f.write(b'{"tay": 1}')
                raise PermissionError(13, 'đang bị giữ')
            return that(a, b)
        with mock.patch('os.replace', thay):
            self.assertEqual(gat.doc_json(p), ({'tay': 1}, 'chinh'))
        self.assertEqual(self.doc(p), b'{"tay": 1}')
        self.assertFalse(os.path.exists(lan[0]), 'tạm của lần thay bị bỏ còn sót')
        self.assertNotIn('lay_bak', [b['loai'] for b in self.bao])
