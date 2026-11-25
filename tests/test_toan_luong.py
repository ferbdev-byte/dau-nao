# -*- coding: utf-8 -*-
"""Toàn luồng trên máy không có rclone: công cụ diễn tập (cong-cu/dien-tap-tri-thuc.py) chạy trong tiến trình này với Drive giả lập
(cong-cu/drive_gia.py), bảy lượt kéo → sổ phiên bản → sổ mục lục → chỉ mục → báo cáo điều hành → hỏi đáp dẫn nguồn với hàm nghĩ giả.
Không rclone, không Claude, không mạng, không mở tiến trình; mọi trạng thái chung công cụ đụng tới được trả lại sau bài.
Chạy riêng: python van-phong/test_server.py test_toan_luong"""
import io
import subprocess

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu import chi_muc, dieu_hanh, phien_ban, tri_thuc  # noqa: E402

QUYEN = ('PHAN_QUYEN', 'DRIVE_CHUNG', 'CHUNG', 'DRIVE_BAN', 'DRIVE_GHIM')


def _cam_tien_trinh(*a, **k):
    raise AssertionError('toàn luồng không được mở tiến trình: %r' % (a[:1],))


def goi_dien_tap(tc, thu_muc, ten):
    """Chạy main() của một bản công cụ diễn tập nạp riêng (tên mô-đun `ten`) với --thu-muc thu_muc --khong-ai, khi máy không có rclone, không có
    Claude và không được mở tiến trình. Lưu và trả lại mọi trạng thái chung công cụ đụng tới (research R6); khẳng định biến môi trường và thư mục
    hiện hành không đổi. Trả về (mã thoát, chữ công cụ in ra)."""
    duong = list(sys.path)
    sp = importlib.util.spec_from_file_location(ten, os.path.join(GOC, 'cong-cu', 'dien-tap-tri-thuc.py'))
    dt = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(dt)
    sys.path[:] = duong                                       # công cụ chèn van-phong vào sys.path lúc nạp; khung đã có sẵn
    cu = ([getattr(tai_lieu, x) for x in QUYEN], sys.argv, sys.stdout, sys.stderr, subprocess.Popen)
    env, cwd = dict(os.environ), os.getcwd()
    ra = io.TextIOWrapper(io.BytesIO(), encoding='utf-8')     # không io.StringIO: công cụ gọi reconfigure() khi đầu ra không phải tty
    dt.tim_rclone = dt.tim_claude = lambda: None
    for x in QUYEN:                                           # như khi chạy riêng: không có máy chủ đặt các hàm quyền
        setattr(tai_lieu, x, None)
    sys.argv = ['dien-tap-tri-thuc.py', '--thu-muc', thu_muc, '--khong-ai']
    sys.stdout = sys.stderr = ra
    subprocess.Popen = _cam_tien_trinh
    try:
        try:
            ma = dt.main()
        except SystemExit as e:
            ma = e.code
    finally:
        quyen, sys.argv, sys.stdout, sys.stderr, subprocess.Popen = cu
        for x, f in zip(QUYEN, quyen):
            setattr(tai_lieu, x, f)
    ra.flush()
    tc.assertEqual(dict(os.environ), env)
    tc.assertEqual(os.getcwd(), cwd)
    tc.assertEqual([m for m in sys.modules if m.startswith('drive_gia')], [])     # công cụ nạp cửa theo đường dẫn tệp, không vào sys.modules
    return ma, ra.buffer.getvalue().decode('utf-8', 'replace')


class ToanLuongDriveGia(unittest.TestCase):
    def setUp(self):
        cu = [getattr(tai_lieu, x) for x in QUYEN]
        self.addCleanup(lambda: [setattr(tai_lieu, x, f) for x, f in zip(QUYEN, cu)])
        popen = subprocess.Popen
        subprocess.Popen = _cam_tien_trinh                    # cả bài, không chỉ lúc gọi công cụ: chỉ mục, báo cáo, hỏi đáp cũng không mở tiến trình
        self.addCleanup(setattr, subprocess, 'Popen', popen)
        for x in QUYEN:                                       # sau công cụ: chỉ mục, báo cáo, hỏi đáp với tư cách người điều hành
            setattr(tai_lieu, x, None)

    def test_toan_luong(self):
        from test_bao_cao_dh import BO
        R = os.path.join(tempfile.mkdtemp(dir=TMP), 'dt')
        ma_thoat, chu = goi_dien_tap(self, R, 'dien_tap_toan_luong')
        self.assertEqual(ma_thoat, 0, 'toàn luồng dừng khi máy không có rclone: %r' % ma_thoat)
        with open(os.path.join(R, 'ket-qua.json'), encoding='utf-8') as f:
            buoc = json.load(f)['buoc']
        self.assertEqual([x['buoc'] for x in buoc if not x['dat']], [], chu)          # (a)(b)(e) và lượt rút 20/11: mọi bước của công cụ đạt
        self.assertTrue(any('7 lượt kéo' in x['buoc'] for x in buoc))
        kho = os.path.join(R, 'Kho')
        db = os.path.join(kho, '_DAU-NAO', 'Nhat-ky', 'muc-luc.db')
        so = phien_ban.doc(kho)['tep']
        ba = [f for f, t in so.items() if len(t['ban']) == 3]
        self.assertEqual(len(ba), 1)
        fid = ba[0]                                                                     # File ID báo giá Minh Long: ba phiên bản
        self.assertTrue(so[fid]['ban'][-1]['o'][-1]['drive'].endswith('/3_DaXong/BG_MinhLong_BG-2026-118.docx'))
        chi_muc.cap_nhat(kho, han=60)
        r, _lai = dieu_hanh.cap_nhat(kho, db, BO, datetime.datetime(2026, 11, 20, 22, 0).timestamp())
        self.assertEqual(r['tong_quan']['tai_lieu'], sum(1 for t in so.values() if t['ban'] and not t.get('mat')))
        bd = [(x['loai'], x['fid'], x['n'], x['tong']) for x in r['bien_dong']['ds']]
        vd = [(x['kieu'], s['fid'], s['n'], s['tong']) for x in r['van_de'] for s in x['nguon']]
        self.assertTrue([x for x in bd + vd if x[1] == fid and x[2] == 3], (bd, vd))   # sàn: nguồn đúng File ID báo giá và số phiên bản
        self.assertIn(('noi_dung', fid, 2, 3), bd)                                      # chốt theo đầu ra thật (bai-truoc-ma/A2.md)
        self.assertIn(('noi_dung', fid, 3, 3), bd)
        self.assertIn(('so_lieu_doi', fid, 3, 3), vd)

        def nghi_gia(loi):                                                              # trả lời đúng theo bằng chứng bản 3/3 của File ID đó
            ma = next(m['ma'] for m in tri_thuc.bang_chung(kho, db, CAU) if m['fid'] == fid and m['n'] == 3)
            return 'Tổng giá trị dự kiến 1.164.000.000 đ, phiên bản 3/3, ngăn Đã xong [%s].' % ma, ''
        h = tri_thuc.hoi(kho, db, CAU, nghi_gia)
        dan = [m for m in h['bang_chung'] if m['ma'] in h['kiem']['dan']]
        self.assertTrue(h['xac_minh'], h)
        self.assertEqual([(m['fid'], m['n'], m['tong']) for m in dan], [(fid, 3, 3)])
        self.assertIn('1.164.000.000', h['tra_loi'])
        self.assertIn(fid, '\n'.join(h['nguon']))


CAU = 'Báo giá mới nhất cho Minh Long là bao nhiêu?'


class KhongNapCuaGia(unittest.TestCase):
    def test_may_chu_khong_nhac_cua_gia(self):
        """FR-009: máy chủ không nạp cửa giả; máy chủ vẫn gọi rclone thật; repo không có tệp nào tên rclone để PATH có thể thấy."""
        for d, _c, tep in os.walk(os.path.join(GOC, 'van-phong')):
            for f in tep:
                if f.endswith('.py'):
                    with open(os.path.join(d, f), encoding='utf-8', errors='replace') as fo:
                        self.assertNotIn('drive_gia', fo.read(), os.path.join(d, f))
        with open(os.path.join(GOC, 'van-phong', 'thienkhu', 'may_chu', 'phong.py'), encoding='utf-8') as f:
            chu = f.read()
        self.assertIn('find_rclone', chu)
        self.assertIn('_chay_rclone', chu)
        ten = [f for f in os.listdir(GOC) if os.path.isfile(os.path.join(GOC, f))]
        for g in ('van-phong', 'cong-cu', 'tests', 'tram', 'app'):
            for _d, _c, tep in os.walk(os.path.join(GOC, g)):
                ten += tep
        self.assertEqual([f for f in ten if f.lower() == 'rclone' or f.lower().startswith('rclone.')], [])
