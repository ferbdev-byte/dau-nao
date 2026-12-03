# -*- coding: utf-8 -*-
"""B24 (T007): chữ của giao diện mới có trong bảng kê (FR-003; analyze-1 E5, analyze-2 E21, E28).

Phần giao diện mới: mọi chuỗi người đọc của van-phong/src/ban-viec/ và mọi chuỗi người đọc của tram/*.py không có ở gốc B24
(tests/mau-giao-dien/chu-python-goc.txt; trước T085 là đối số moi của kieu_moi.chu) phải có trong tests/mau-giao-dien/chu-bang-ke.txt hay khớp
loai-tru.txt. Tách và so bằng đúng hàm tach_chu() của cong-cu/mau-giao-dien.py (analyze-3 C12). Chữ cấm (chu-cam.txt) của tram/*.py:
test_b24_chu_python. Phần chuỗi cũ của tram/*.py không ở đây: lệnh trước PR --kiem-bang-ke (analyze-1 F1).
"""
from khung import *  # noqa: F401,F403
import khung as K
from test_b24_chu_python import chu_tram, cong_cu

MAU = os.path.join(GOC, 'tests', 'mau-giao-dien')
BAN_VIEC = os.path.join(GOC, 'van-phong', 'src', 'ban-viec')


def setUpModule():
    getattr(K, 'bat_dau_b24', lambda: None)()


def chu_trang_moi(m):
    ra = []
    for goc, _, tep in os.walk(BAN_VIEC):
        for t in sorted(tep):
            if t.endswith(('.html', '.js')):
                p = os.path.join(goc, t)
                with open(p, encoding='utf-8') as f:
                    ra += m.tach_chu(f.read(), 'html' if t.endswith('.html') else 'js', os.path.relpath(p, GOC).replace(os.sep, '/'))
    return ra


class B24ChuBangKe(unittest.TestCase):

    def test_luat_tach_so_tu_kiem(self):
        m = cong_cu()
        kho = m.Kho(['Còn <n> file nữa…'], [])
        ra = m.tach_chu("var s='Còn '+n+' file nữa…';", 'js', 'thu.js', kho)
        self.assertEqual([(b['manh'], b['lot']) for b in ra], [(['Còn', 'file nữa'], [])], 'chuỗi ghép khớp dòng bảng kê "Còn <n> file nữa…"')
        ra = m.tach_chu("var s='Nút lạ hoắc '+n+' file nữa';", 'js', 'thu.js', kho)
        self.assertEqual([b['lot'] for b in ra], [['Nút lạ hoắc']], 'mảnh hai từ không có trong bảng kê: bài báo đúng mảnh đó')
        ra = m.tach_chu('<button title="Mở rộng">Gửi ngay</button>', 'html', 'thu.html', m.Kho(['Gửi ngay'], []))
        self.assertEqual([(b['chu'], b['lot']) for b in ra], [('Mở rộng', ['Mở rộng']), ('Gửi ngay', [])])

    def test_chu_giao_dien_moi_co_trong_bang_ke(self):
        m = cong_cu()
        self.assertTrue(os.path.isfile(os.path.join(MAU, 'chu-bang-ke.txt')), 'thiếu tests/mau-giao-dien/chu-bang-ke.txt')
        kho = m.nap_kho()
        goc = {d.split('	', 1)[1] for d in m.doc_dong(os.path.join(MAU, 'chu-python-goc.txt'))}
        ds = chu_trang_moi(m) + [b for b in chu_tram(m) if b['chu'] not in goc]
        lot = ['%s:%d %s' % (b['tep'], b['dong'], ' | '.join(kho.lot(b))) for b in ds if kho.lot(b)]
        self.assertEqual(lot, [], 'chữ mới phải có dòng bảng kê (chu-bang-ke.txt) hay dòng loại trừ có lý do (loai-tru.txt)')
