# -*- coding: utf-8 -*-
"""B24 (T004): chữ Python đổi cho giao diện mới đi qua kieu_moi.chu(cu, moi), và cu là đúng chữ cũ ở gốc PR (research R-06; analyze-1 F1).

cu so với tests/mau-giao-dien/chu-python-goc.txt, tệp do cong-cu/mau-giao-dien.py dựng ở gốc mỗi PR B24. Tách chuỗi bằng đúng hàm
tach_chu() của công cụ (nạp theo đường tệp; analyze-3 C12). Bài không so chuỗi ngoài chu(): phần đó là lệnh trước PR --kiem-diff.
"""
import importlib
import inspect
import re

from khung import *  # noqa: F401,F403
import khung as K

MAU = os.path.join(GOC, 'tests', 'mau-giao-dien')
CONG_CU = os.path.join(GOC, 'cong-cu', 'mau-giao-dien.py')


def setUpModule():
    getattr(K, 'bat_dau_b24', lambda: None)()


def cong_cu():
    """Mô-đun cong-cu/mau-giao-dien.py, nạp theo đường tệp (tên tệp có gạch ngang, không nhập thẳng được)."""
    if not os.path.isfile(CONG_CU):
        raise AssertionError('thiếu cong-cu/mau-giao-dien.py (hàm tach_chu)')
    sp = importlib.util.spec_from_file_location('mau_giao_dien', CONG_CU)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def chu_tram(m):
    ra = []
    for t in sorted(os.listdir(os.path.join(GOC, 'tram'))):
        if t.endswith('.py'):
            with open(os.path.join(GOC, 'tram', t), encoding='utf-8') as f:
                ra += m.tach_chu(f.read(), 'py', 'tram/' + t)
    return ra


class B24ChuPython(unittest.TestCase):

    def test_mau_goc_co_commit_va_co_chuoi(self):
        p = os.path.join(MAU, 'chu-python-goc.txt')
        self.assertTrue(os.path.isfile(p), 'thiếu tests/mau-giao-dien/chu-python-goc.txt: chạy python cong-cu/mau-giao-dien.py')
        with open(p, encoding='utf-8') as f:
            ds = f.read().splitlines()
        self.assertRegex(ds[0], r'^# goc [0-9a-f]{40}$')
        self.assertGreater(len([d for d in ds[1:] if d.strip()]), 0)

    def test_cu_cua_chu_la_chu_o_goc(self):
        m = cong_cu()
        goc = {d.split('\t', 1)[1] for d in m.doc_dong(os.path.join(MAU, 'chu-python-goc.txt'))}
        sai = [(b['tep'], b['dong'], b['chu']) for b in chu_tram(m) if b['nhom'] == 'chu-cu' and b['chu'] not in goc]
        self.assertEqual(sai, [], 'đối số cu của kieu_moi.chu() phải là đúng chữ cũ ở gốc PR (chu-python-goc.txt)')

    def test_luat_tach_python(self):
        m = cong_cu()
        ra = m.tach_chu("def f(n):\n    '''Lời chú thích không tính.'''\n    kieu_moi.chu('Còn %d file' % n, 'Còn ' + str(n) + ' file nữa…')\n"
                        "    ghi('tram', f'Đã gửi {n} file lên máy chủ')\n    x = 'utf-8'\n", 'py', 'tram/thu.py')
        self.assertEqual([(b['nhom'], b['chu'], b['manh']) for b in ra],
                         [('chu-cu', 'Còn %d file', ['Còn', 'file']), ('chu-moi', 'Còn {} file nữa…', ['Còn', 'file nữa']),
                          ('hien', 'Đã gửi {} file lên máy chủ', ['Đã gửi', 'file lên máy chủ'])])

    def test_loi_buoc_lo_drive_cu_khop_mau_moi_co_nam_nhan(self):
        """T025 (plan P11, F9): lời bước thêm lối tắt của tram/lo_drive.py đi qua kieu_moi.chu (hàm _cau): cờ tắt thì đúng chữ ở gốc PR;
        cờ bật thì mỗi nhãn dùng đúng một trong năm nhãn của P11, lời cho-loi-tat có đủ năm; trang_thai lấy lời qua _cau."""
        lo_drive = importlib.import_module('lo_drive')
        cau = getattr(lo_drive, '_cau', None)
        self.assertIsNotNone(cau, 'tram/lo_drive.py chưa có _cau(k): lời bước chưa đi qua kieu_moi.chu')
        goc = {d.split('\t', 1)[1] for d in cong_cu().doc_dong(os.path.join(MAU, 'chu-python-goc.txt'))}
        for k in ('cho-loi-tat', 'loi-tat-lap'):
            self.assertIn(cau(k), goc, 'cờ tắt: lời %s phải là đúng chữ cũ ở gốc PR' % k)
        nguon = inspect.getsource(lo_drive.LoDrive.trang_thai)
        self.assertNotRegex(nguon, r"CAU\['(cho-loi-tat|loi-tat-lap)'\]", 'trang_thai phải lấy lời bước thêm lối tắt qua _cau')
        K.bat_co(self)
        p11 = ('Sắp xếp (Organize)', 'Thêm lối tắt (Add shortcut)', 'Tất cả vị trí (All locations)', 'Drive của tôi (My Drive)', 'Thêm (Add)')
        for k in ('cho-loi-tat', 'loi-tat-lap'):
            x = cau(k)
            anh = set(re.findall(r'\(([A-Z][A-Za-z ]+)\)', x))
            self.assertTrue(anh and anh <= {n.split(' (')[1][:-1] for n in p11}, 'cờ bật: nhãn tiếng Anh của %s ngoài P11: %r' % (k, x))
            con = x
            for n in p11:
                con = con.replace(n, '')
            self.assertNotRegex(con, r'(Sắp xếp|Thêm lối tắt|Tất cả vị trí) →|→ (Drive của tôi|Thêm)\b', 'cờ bật: %s còn nhãn thiếu tiếng Anh: %r' % (k, x))
        x = cau('cho-loi-tat')
        self.assertEqual([n for n in p11 if n not in x], [], x)

    def test_co_tat_chu_tra_cu_co_bat_tra_moi(self):
        kieu_moi = importlib.import_module('kieu_moi')
        self.assertFalse(kieu_moi.BAT)
        self.assertEqual(kieu_moi.chu('chữ cũ', 'chữ mới'), 'chữ cũ')
        K.bat_co(self)
        self.assertEqual(kieu_moi.chu('chữ cũ', 'chữ mới'), 'chữ mới')
