# -*- coding: utf-8 -*-
"""B24 (T004, T085): chữ người đọc của tram/*.py không có chữ cấm FR-022 (tests/mau-giao-dien/chu-cam.txt), trừ chuỗi khớp loai-tru.txt
(chuỗi không hiện ra, nhật ký kỹ thuật). PR cuối B24 (T085) đã gỡ cờ tram/kieu_moi.py: chữ mới là chữ duy nhất, nên bài quét MỌI chuỗi.

Tách chuỗi bằng đúng hàm tach_chu() của cong-cu/mau-giao-dien.py (nạp theo đường tệp; analyze-3 C12).
"""
import importlib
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


def chu_cam(m):
    return [d.split('\t')[0] for d in m.doc_dong(os.path.join(MAU, 'chu-cam.txt'))]


class B24ChuPython(unittest.TestCase):

    def test_mau_goc_co_commit_va_co_chuoi(self):
        p = os.path.join(MAU, 'chu-python-goc.txt')
        self.assertTrue(os.path.isfile(p), 'thiếu tests/mau-giao-dien/chu-python-goc.txt: chạy python cong-cu/mau-giao-dien.py')
        with open(p, encoding='utf-8') as f:
            ds = f.read().splitlines()
        self.assertRegex(ds[0], r'^# goc [0-9a-f]{40}$')
        self.assertGreater(len([d for d in ds[1:] if d.strip()]), 0)

    def test_khong_con_co_giao_dien(self):
        """T085: tram/kieu_moi.py đã gỡ; không tệp nào của Bàn Việc còn nhắc tới nó."""
        self.assertFalse(os.path.exists(os.path.join(GOC, 'tram', 'kieu_moi.py')))
        con = []
        for t in sorted(os.listdir(os.path.join(GOC, 'tram'))):
            if t.endswith('.py'):
                with open(os.path.join(GOC, 'tram', t), encoding='utf-8') as f:
                    if 'kieu_moi' in f.read():
                        con.append(t)
        self.assertEqual(con, [], 'tram/*.py còn nhắc kieu_moi')

    def test_chu_tram_khong_co_chu_cam(self):
        """FR-022, SC-010: mọi chuỗi người đọc của tram/*.py (hộp, khay, lời báo, trạng thái lên trang) không có chữ cấm."""
        m = cong_cu()
        cam = chu_cam(m)
        self.assertGreater(len(cam), 0)
        kho = m.Kho((), m.doc_loai_tru())
        sai = ['%s:%d %s: %s' % (b['tep'], b['dong'], c, b['chu'][:80]) for b in chu_tram(m) if not kho.tru(b) for c in cam if c in b['chu']]
        self.assertEqual(sai, [], 'chữ cấm FR-022 trong chữ người đọc của Bàn Việc (sửa chữ; chuỗi không hiện ra thì thêm dòng loai-tru.txt)')

    def test_tu_kiem_bat_chu_cam(self):
        m = cong_cu()
        ra = m.tach_chu("def f():\n    bao('Bộ đồng bộ (Syncthing) trên máy này không chạy.')\n", 'py', 'tram/thu.py')
        kho = m.Kho((), m.doc_loai_tru())
        self.assertEqual([c for b in ra if not kho.tru(b) for c in chu_cam(m) if c in b['chu']], ['Syncthing'])

    def test_luat_tach_python(self):
        m = cong_cu()
        ra = m.tach_chu("def f(n):\n    '''Lời chú thích không tính.'''\n    bao('Còn ' + str(n) + ' file nữa…')\n"
                        "    ghi('tram', f'Đã gửi {n} file lên máy chủ')\n    x = 'utf-8'\n", 'py', 'tram/thu.py')
        self.assertEqual([(b['nhom'], b['chu'], b['manh']) for b in ra],
                         [('hien', 'Còn {} file nữa…', ['Còn', 'file nữa']), ('hien', 'Đã gửi {} file lên máy chủ', ['Đã gửi', 'file lên máy chủ'])])

    def test_loi_buoc_lo_drive_co_nam_nhan(self):
        """T025 (plan P11, F9): lời bước thêm lối tắt của tram/lo_drive.py dùng đúng năm nhãn của P11 (kèm tiếng Anh của Google Drive);
        lời cho-loi-tat có đủ năm."""
        lo_drive = importlib.import_module('lo_drive')
        p11 = ('Sắp xếp (Organize)', 'Thêm lối tắt (Add shortcut)', 'Tất cả vị trí (All locations)', 'Drive của tôi (My Drive)', 'Thêm (Add)')
        for k in ('cho-loi-tat', 'loi-tat-lap'):
            x = lo_drive.CAU[k]
            anh = set(re.findall(r'\(([A-Z][A-Za-z ]+)\)', x))
            self.assertTrue(anh and anh <= {n.split(' (')[1][:-1] for n in p11}, 'nhãn tiếng Anh của %s ngoài P11: %r' % (k, x))
            con = x
            for n in p11:
                con = con.replace(n, '')
            self.assertNotRegex(con, r'(Sắp xếp|Thêm lối tắt|Tất cả vị trí) →|→ (Drive của tôi|Thêm)\b', '%s còn nhãn thiếu tiếng Anh: %r' % (k, x))
        x = lo_drive.CAU['cho-loi-tat']
        self.assertEqual([n for n in p11 if n not in x], [], x)
