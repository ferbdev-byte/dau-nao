# -*- coding: utf-8 -*-
"""B24 (T002, T085): PR cuối gỡ cờ giao diện mới. Không còn tram/kieu_moi.py, không chỗ nào gán hay nhập cờ; mọi bàn nhận trang mới
(ban-viec.html) bất kể ban-nay.json ghi gì; BanViec.exe mang trang mới và biểu tượng mới.

Móc thử của trang là window.__bvThu, chỉ tests/khung.py chèn vào trang thử (research R-05; analyze-3 C13).
"""
import re
import warnings

from khung import *  # noqa: F401,F403
import khung as K

BO_QUA = {'.git', 'node_modules', '__pycache__', 'tests'}


def setUpModule():
    getattr(K, 'bat_dau_b24', lambda: None)()


HERE_TESTS = os.path.dirname(os.path.abspath(__file__))


def tep_py():
    for goc, thu, tep in os.walk(GOC):
        thu[:] = [t for t in thu if t not in BO_QUA and not (goc == GOC and t in ('app', 'Cho-xoa', 'Bao-cao', '.omc'))]
        for t in tep:
            if t.endswith(('.py', '.pyw')):
                yield os.path.join(goc, t)


class B24Co(unittest.TestCase):

    def test_khong_con_co(self):
        self.assertFalse(os.path.exists(os.path.join(GOC, 'tram', 'kieu_moi.py')), 'T085: tram/kieu_moi.py phải gỡ')
        ds = []
        for p in list(tep_py()) + [os.path.join(HERE_TESTS, t) for t in os.listdir(HERE_TESTS) if t.endswith('.py')]:
            with open(p, encoding='utf-8', errors='replace') as f:
                try:
                    with warnings.catch_warnings():         # chuỗi \d... cũ trong vài bài: chỉ cần cây, không cần lời nhắc
                        warnings.simplefilter('ignore', SyntaxWarning)
                        cay = ast.parse(f.read())
                except SyntaxError:
                    continue
            rel = os.path.relpath(p, GOC).replace(os.sep, '/')
            for n in ast.walk(cay):
                nhap = isinstance(n, ast.ImportFrom) and n.module == 'kieu_moi'
                if nhap or isinstance(n, (ast.Import, ast.ImportFrom)) and any(a.name == 'kieu_moi' for a in n.names):
                    ds.append(rel + ': nhập kieu_moi')
                dich = n.targets if isinstance(n, ast.Assign) else [n.target] if isinstance(n, (ast.AnnAssign, ast.AugAssign)) else []
                if not rel.startswith('tests/'):       # tests/ có biến BAT riêng (tệp .bat của test_tep_cmd), không phải cờ
                    ds += [rel + ': gán BAT' for d in dich if (isinstance(d, ast.Name) and d.id == 'BAT') or (isinstance(d, ast.Attribute) and d.attr == 'BAT')]
        self.assertEqual(ds, [], 'không còn cờ giao diện: không chỗ nào nhập kieu_moi hay gán BAT')

    def test_moc_thu_chi_tests_dat(self):
        lo = []
        for thu in ('tram', 'van-phong', 'cong-cu'):
            for goc, con, tep in os.walk(os.path.join(GOC, thu)):
                con[:] = [c for c in con if c not in BO_QUA]
                for t in tep:
                    if not t.endswith(('.py', '.pyw', '.js', '.mjs', '.html', '.css', '.json', '.md', '.txt', '.cmd', '.ps1')):
                        continue
                    p = os.path.join(goc, t)
                    with open(p, encoding='utf-8', errors='replace') as f:
                        s = f.read()
                    rel = os.path.relpath(p, GOC).replace(os.sep, '/')
                    if re.search(r'__bvThu\s*=(?!=)', s):
                        lo.append(rel + ': gán window.__bvThu')
                    if thu == 'tram' and ('__thu' in s or '__bv' in s):
                        lo.append(rel + ': tram/ có __thu hay __bv')
        self.assertEqual(lo, [], 'chỉ tests/khung.py đặt móc thử; trang chỉ đọc nó, tram/ không có đường thử')

    def test_moi_ban_nhan_trang_moi(self):
        """Bàn chưa chuyển, bàn ghi giao_dien cu hay moi, chưa đăng nhập hay đã đăng nhập: / và /index.html đều là ban-viec.html (no-store)."""
        web = giao_dien.thu_muc_web()
        with open(os.path.join(web, 'ban-viec.html'), 'rb') as f:
            moi = f.read()
        self.assertIn(b'name="ban-viec-giao-dien"', moi[:4096])
        for dang_nhap, gd in ((False, None), (True, 'cu'), (True, 'moi')):
            url = K.ban_viec_thu(self, bo='chua-chuyen', dang_nhap=dang_nhap, trang=False)
            if gd:
                viet(os.path.join(giao_dien.S['thu_muc'], '_hop-thu', 'ban-nay.json'), json.dumps({'v': 1, 'ten': 'NhanvienD', 'giao_dien': gd}))
            for duong in ('', 'index.html'):
                with urllib.request.urlopen(url + duong, timeout=10) as r:
                    self.assertEqual((r.read(), r.headers.get('Cache-Control')), (moi, 'no-store'), '/%s (đăng nhập %s, %s)' % (duong, dang_nhap, gd))

    def test_giao_thuc_ghi_mot_trang(self):
        """B202: mục 17b của GIAO-THUC còn câu "Giao diện cũ luôn có ở /cu" (giao thức chỉ thêm, không xoá); phải có dòng thêm của B24-7
        nói /cu không còn trang cũ, bàn kế toán cũng nhận trang mới, và khoá giao_dien từ đó chỉ quyết luồng Drive."""
        with open(os.path.join(GOC, 'docs', 'GIAO-THUC.md'), encoding='utf-8') as f:
            muc = f.read().split('## 17b.', 1)[1].split('\n## ', 1)[0]
        dong = [d for d in muc.splitlines() if 'B24-7' in d]
        self.assertTrue(dong, 'mục 17b thiếu dòng thêm của B24-7')
        for y in ('`/cu`', 'kế toán', 'Drive'):
            self.assertIn(y, dong[0])

    def test_goi_exe_mang_trang_moi_va_bieu_tuong_moi(self):
        with open(os.path.join(GOC, 'tram', 'dong_goi.py'), encoding='utf-8') as f:
            s = f.read()
        self.assertIn('ban-viec.html', s, 'BanViec.exe đóng trang mới')
        self.assertNotIn('ban-viec-b24.html', s)
        self.assertIn('--icon', s, 'PR cuối có biểu tượng mới (analyze-1 E13)')
