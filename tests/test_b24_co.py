# -*- coding: utf-8 -*-
"""B24 (T002): cờ giao diện mới tram/kieu_moi.BAT chỉ bật được từ tests/; cờ tắt thì Bàn Việc phục vụ trang y như main.

Cờ là một hằng trong tiến trình (research R-01): không đọc tệp, biến môi trường, dòng lệnh. Móc thử của trang là window.__bvThu, chỉ
tests/khung.py chèn vào trang thử (research R-05; analyze-3 C13). Ở PR trung gian BanViec.exe không mang trang mới, chưa có biểu tượng mới.
"""
import importlib
import re

from khung import *  # noqa: F401,F403
import khung as K

KIEU_MOI = os.path.join(GOC, 'tram', 'kieu_moi.py')
BO_QUA = {'.git', 'node_modules', '__pycache__', 'tests'}


def setUpModule():
    getattr(K, 'bat_dau_b24', lambda: None)()


def tep_py():
    for goc, thu, tep in os.walk(GOC):
        thu[:] = [t for t in thu if t not in BO_QUA and not (goc == GOC and t in ('app', 'Cho-xoa', 'Bao-cao', '.omc'))]
        for t in tep:
            if t.endswith(('.py', '.pyw')):
                yield os.path.join(goc, t)


class B24Co(unittest.TestCase):

    def test_chi_mot_cho_gan_BAT_la_false_o_kieu_moi(self):
        ds = []
        for p in tep_py():
            with open(p, encoding='utf-8', errors='replace') as f:
                try:
                    cay = ast.parse(f.read())
                except SyntaxError:
                    continue
            for n in ast.walk(cay):
                dich = n.targets if isinstance(n, ast.Assign) else [n.target] if isinstance(n, (ast.AnnAssign, ast.AugAssign)) else []
                for d in dich:
                    if (isinstance(d, ast.Name) and d.id == 'BAT') or (isinstance(d, ast.Attribute) and d.attr == 'BAT'):
                        gt = n.value.value if isinstance(getattr(n, 'value', None), ast.Constant) else '?'
                        ds.append((os.path.relpath(p, GOC).replace(os.sep, '/'), gt))
        self.assertEqual(ds, [('tram/kieu_moi.py', False)], 'ngoài tests/ chỉ được một chỗ gán BAT: BAT = False ở tram/kieu_moi.py')

    def test_kieu_moi_khong_doc_gi_tu_ngoai(self):
        with open(KIEU_MOI, encoding='utf-8') as f:
            cay = ast.parse(f.read())
        ten = {n.id for n in ast.walk(cay) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(cay) if isinstance(n, ast.Attribute)}
        nhap = {a.name for n in ast.walk(cay) if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
        self.assertFalse(ten & {'environ', 'getenv', 'argv', 'open'}, 'kieu_moi.py không đọc biến môi trường, dòng lệnh, tệp')
        self.assertEqual(nhap, set(), 'kieu_moi.py không nhập mô-đun nào')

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

    def test_co_tat_thi_phuc_vu_trang_nhu_main(self):
        kieu_moi = importlib.import_module('kieu_moi')
        self.assertFalse(kieu_moi.BAT)
        web = giao_dien.thu_muc_web()
        doc = lambda t: open(os.path.join(web, t), 'rb').read()
        b24 = doc('ban-viec-b24.html')
        for dang_nhap, moi in ((False, 'index.html'), (True, 'ban-viec.html')):
            url = K.ban_viec_thu(self, bo='chua-chuyen', dang_nhap=dang_nhap, trang=False)
            if dang_nhap:            # main: bàn được máy chủ bật giao diện mới (ban-nay.json giao_dien=moi), không phải kế toán, thì / là ban-viec.html
                viet(os.path.join(giao_dien.S['thu_muc'], '_hop-thu', 'ban-nay.json'), json.dumps({'v': 1, 'ten': 'NhanvienD', 'giao_dien': 'moi'}))
            for duong, tep in (('', moi), ('index.html', moi), ('moi', moi), ('cu', 'index.html')):
                with urllib.request.urlopen(url + duong, timeout=10) as r:
                    than, cc = r.read(), r.headers.get('Cache-Control')
                self.assertEqual(than, doc(tep), '/%s (đăng nhập: %s) phải trả %s như main' % (duong, dang_nhap, tep))
                self.assertNotEqual(than, b24, 'cờ tắt: không đường nào trả ban-viec-b24.html')
                self.assertEqual(cc, 'no-store')

    def test_co_bat_thi_trang_moi_o_goc_cu_van_nhu_main(self):
        importlib.import_module('kieu_moi')
        url = K.ban_viec_thu(self, bo='chua-chuyen', trang=False)
        K.bat_co(self)
        web = giao_dien.thu_muc_web()
        doc = lambda t: open(os.path.join(web, t), 'rb').read()
        for duong, tep in (('', 'ban-viec-b24.html'), ('index.html', 'ban-viec-b24.html'), ('moi', 'ban-viec-b24.html'), ('cu', 'index.html')):
            with urllib.request.urlopen(url + duong, timeout=10) as r:
                self.assertEqual(r.read(), doc(tep), '/%s phải trả %s khi cờ bật' % (duong, tep))
                self.assertEqual(r.headers.get('Cache-Control'), 'no-store')
        with self.assertRaises(urllib.error.HTTPError) as e:        # đường không có: JSON 404 như main (contracts, analyze-1 F6)
            urllib.request.urlopen(url + 'khong-co', timeout=10)
        self.assertEqual((e.exception.code, e.exception.headers.get('Content-Type')), (404, 'application/json; charset=utf-8'))
        e.exception.close()

    def test_goi_exe_chua_mang_trang_moi_chua_co_bieu_tuong_moi(self):
        with open(os.path.join(GOC, 'tram', 'dong_goi.py'), encoding='utf-8') as f:
            s = f.read()
        self.assertNotIn('ban-viec-b24.html', s, 'PR trung gian không đóng giao diện mới vào BanViec.exe (analyze-1 E16)')
        self.assertNotIn('--icon', s, 'biểu tượng mới chỉ có ở PR cuối (analyze-1 E13)')
