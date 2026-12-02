# -*- coding: utf-8 -*-
"""Cửa giả lập Drive dùng chung (cong-cu/drive_gia.py): bài kiểm và công cụ diễn tập kéo một Drive mẫu qua đúng mã của phòng Tài Liệu Drive
mà không cần rclone. Cửa giữ mã theo file khi file đổi tên hay đổi ngăn, giữ giờ sửa, không kéo file chạy được, từ chối lệnh lạ, chỉ đọc
Drive giả, và chỉ đọc, ghi trong thư mục tạm. Không mở tiến trình nào.
Chạy riêng: python van-phong/test_server.py test_drive_gia"""
import subprocess

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu import phien_ban  # noqa: E402


def _nap():
    """Nạp cửa theo đường dẫn tệp, như công cụ diễn tập nạp nó; None khi chưa có."""
    p = os.path.join(GOC, 'cong-cu', 'drive_gia.py')
    if not os.path.isfile(p):
        return None
    sp = importlib.util.spec_from_file_location('drive_gia_bai_kiem', p)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


drive_gia = _nap()
CHUA = 'chưa có cửa giả lập Drive dùng chung (cong-cu/drive_gia.py)'


def _cam_tien_trinh(*a, **k):
    raise AssertionError('cửa giả lập Drive không được mở tiến trình: %r' % (a[:1],))


def noi(dich, lk):
    """Thư mục nối lk trỏ tới dich (junction trên Windows, symlink nơi khác); False khi máy không tạo được."""
    try:
        if os.name == 'nt':
            import _winapi
            _winapi.CreateJunction(dich, lk)
        else:
            os.symlink(dich, lk)
        return True
    except (OSError, ImportError, AttributeError):
        return False


def chup(goc):
    """{đường dẫn: (băm, giờ sửa)} của mọi file dưới goc."""
    ra = {}
    for d, _c, tep in os.walk(goc):
        for f in tep:
            p = os.path.join(d, f)
            with open(p, 'rb') as fo:
                ra[p] = (hashlib.sha1(fo.read()).hexdigest(), os.stat(p).st_mtime_ns)
    return ra


class CuaGia(unittest.TestCase):
    T0 = time.mktime((2026, 11, 16, 10, 0, 0, 0, 0, -1))
    NG = {'ten': 'Cong ty', 'duong': 'Cong ty', 'noi': 'toi', 'dich': 'Cong ty'}

    def setUp(self):
        popen = subprocess.Popen
        subprocess.Popen = _cam_tien_trinh              # mọi subprocess.run đi qua Popen: cửa mà mở tiến trình là bài hỏng
        self.addCleanup(setattr, subprocess, 'Popen', popen)
        self.tam = tempfile.mkdtemp(dir=TMP)            # Drive giả và kho riêng của bài, không dùng KHO chung
        self.addCleanup(shutil.rmtree, self.tam, True)
        self.xa, self.kho = os.path.join(self.tam, 'drive'), os.path.join(self.tam, 'Kho')
        os.makedirs(self.xa)

    def phong(self, cua):
        ph = phong_drive.TaiLieuDrive(self.kho, rclone=lambda: 'rclone', co_remote=lambda: True, remote='tailieu', chay=cua.chay, chay_ra=cua.chay_ra)
        ph._doc_so()
        return ph

    def dat(self, rel, chu, luc):
        p = os.path.join(self.xa, *rel.split('/'))
        viet(p, chu)
        os.utime(p, (luc, luc))
        return p

    def test_keo_giu_ma_va_gio_sua(self):
        self.assertIsNotNone(drive_gia, CHUA)
        cua = drive_gia.DriveGia(self.xa)
        ph, t1 = self.phong(cua), self.T0 - 3 * 86400
        bg = self.dat('Cong ty/An/1_DangLam/BG mau.docx', 'bao gia 100 trieu', t1)
        self.dat('Cong ty/An/1_DangLam/cai dat.exe', 'MZ', t1)
        ph._keo_het('rclone', [self.NG], self.T0)
        F = cua.ma.ma('Cong ty/An/1_DangLam/BG mau.docx')
        self.assertEqual(ph._doc_ma().get(F), ['Cong ty', 'An/1_DangLam/BG mau.docx'])
        o_kho = os.path.join(self.kho, 'Luu-tru', '_Drive', 'Cong ty', 'An', '1_DangLam')
        self.assertEqual(int(os.path.getmtime(os.path.join(o_kho, 'BG mau.docx'))), int(t1))       # giờ sửa giữ
        self.assertFalse(os.path.exists(os.path.join(o_kho, 'cai dat.exe')))                        # file chạy được không về
        moi = os.path.join(self.xa, 'Cong ty', 'An', '2_ChoDuyet', 'BG MinhLong.docx')              # An kéo sang ngăn khác và đổi tên
        os.makedirs(os.path.dirname(moi))
        os.replace(bg, moi)
        cua.ma.keo('Cong ty/An/1_DangLam/BG mau.docx', 'Cong ty/An/2_ChoDuyet/BG MinhLong.docx')
        ph._keo_het('rclone', [self.NG], self.T0 + 3600)
        self.assertEqual(ph._doc_ma().get(F), ['Cong ty', 'An/2_ChoDuyet/BG MinhLong.docx'])          # cùng mã, chỗ mới
        t = phien_ban.doc(self.kho)['tep'][F]
        self.assertEqual(len(t['ban']), 1)                                                          # một File ID, một phiên bản, hai chỗ
        self.assertEqual([o['drive'] for o in t['ban'][0]['o']], ['Cong ty/An/1_DangLam/BG mau.docx', 'Cong ty/An/2_ChoDuyet/BG MinhLong.docx'])
        o_moi = os.path.join(self.kho, 'Luu-tru', '_Drive', 'Cong ty', 'An', '2_ChoDuyet', 'BG MinhLong.docx')
        self.assertEqual(int(os.path.getmtime(o_moi)), int(t1))
        t2 = self.T0 + 7200                                                                         # sửa trên Drive rồi lấy riêng file đó theo link
        viet(moi, 'bao gia 120 trieu')
        os.utime(moi, (t2, t2))
        self.assertEqual(ph._lay_mot('rclone', self.NG, 'An/2_ChoDuyet/BG MinhLong.docx', self.T0 + 7300), 0)
        with open(o_moi, encoding='utf-8') as f:
            self.assertEqual(f.read(), 'bao gia 120 trieu')
        self.assertEqual(int(os.path.getmtime(o_moi)), int(t2))

    def test_rao_thu_muc_tam(self):
        self.assertIsNotNone(drive_gia, CHUA)
        with self.assertRaises(ValueError):                                                         # Drive giả ngoài thư mục tạm: không tạo cửa
            drive_gia.DriveGia(os.path.join(GOC, 'tests'))
        self.dat('A/a.docx', 'a', self.T0)
        cua, cu = drive_gia.DriveGia(self.xa), os.path.join(self.tam, 'cu')
        tam, pid = os.path.realpath(tempfile.gettempdir()), os.getpid()
        for dich in (os.path.join(GOC, 'khong-duoc-ghi-%d' % pid), os.path.join(tam, '..', 'ngoai-%d' % pid),
                     os.path.join(tam.rstrip(os.sep) + '-canh-%d' % pid, 'x')):                  # thư mục cạnh, tên bắt đầu giống thư mục tạm
            self.assertFalse(os.path.exists(dich), dich)
            self.assertEqual(cua.chay(['rclone', 'copy', 'tailieu:A', dich, '--backup-dir', cu], 60), 2, dich)
            self.assertFalse(os.path.exists(dich), dich)
        dich = os.path.join(self.tam, 'dich')
        self.assertEqual(cua.chay(['rclone', 'copy', 'tailieu:A', dich, '--backup-dir', os.path.join(GOC, 'khong-duoc-ghi-%d' % pid)], 60), 2)
        ds = os.path.join(GOC, 'khong-co-ds-%d.txt' % pid)                                          # danh sách --files-from-raw ngoài thư mục tạm
        self.assertEqual(cua.chay(['rclone', 'copy', 'tailieu:A', dich, '--files-from-raw', ds, '--backup-dir', cu], 60), 2)
        self.assertFalse(os.path.exists(dich))
        ngoai = drive_gia.DriveGia(self.xa, goc_cua=lambda l: GOC if '--drive-root-folder-id' in l else None)    # gốc theo cờ trỏ ra ngoài
        co = ['--drive-root-folder-id', 'idngoai1234567']
        self.assertNotEqual(ngoai.chay(['rclone', 'copy', 'tailieu:tests', dich, '--backup-dir', cu] + co, 60), 0)
        self.assertNotEqual(ngoai.chay_ra(['rclone', 'lsjson', 'tailieu:tests', '-R', '--files-only'] + co, 60)[0], 0)
        self.assertNotEqual(ngoai.chay_ra(['rclone', 'lsjson', 'tailieu:', '--dirs-only'] + co, 60)[0], 0)
        self.assertFalse(os.path.exists(dich))

    def test_lenh_la_va_chi_doc(self):
        self.assertIsNotNone(drive_gia, CHUA)
        cua = drive_gia.DriveGia(self.xa)
        self.assertNotEqual(cua.chay(['rclone', 'config', 'create', 'tailieu', 'drive'], 60), 0)
        self.assertEqual(cua.la, ['config'])
        self.dat('Cong ty/An/1_DangLam/BG mau.docx', 'bao gia', self.T0 - 86400)
        self.dat('Cong ty/An/2_ChoDuyet/HD mau.docx', 'hop dong', self.T0 - 2 * 86400)
        self.dat('Cong ty/An/cai dat.exe', 'MZ', self.T0 - 86400)
        ph, goi, hong = self.phong(cua), [], []

        def boc(ham):
            def f(lenh, het_gio):
                truoc = chup(self.xa)
                ra = ham(lenh, het_gio)
                if chup(self.xa) != truoc:          # không assert ở đây: _chay, _chay_ra của phòng Drive nuốt mọi lỗi
                    hong.append(lenh[:3])
                goi.append(lenh[1])                 # chỉ ghi lệnh đã chạy xong
                return ra
            return f
        ph.chay, ph.chay_ra = boc(cua.chay), boc(cua.chay_ra)
        ph._keo_het('rclone', [self.NG], self.T0)
        viet(os.path.join(self.xa, 'Cong ty', 'An', '1_DangLam', 'BG mau.docx'), 'bao gia sua')
        self.assertEqual(ph._lay_mot('rclone', self.NG, 'An/1_DangLam/BG mau.docx', self.T0 + 60), 0)
        self.assertEqual(hong, [])                                                                  # Drive giả không đổi quanh từng lệnh
        self.assertEqual(sorted(goi), ['copy', 'copy', 'lsjson', 'lsjson', 'lsjson'])             # lượt kéo: 3 lsjson, 1 copy; theo link: 1 copy
        self.assertEqual(cua.la, ['config'])                                                        # một lượt kéo, một lần lấy theo link: không lệnh lạ

    def test_dich_trong_drive_gia_thi_dung(self):
        """Đích chép hay chỗ cất bản cũ nằm trong chính gốc Drive giả: mã 2, Drive giả không đổi (Drive giả chỉ được đọc)."""
        self.assertIsNotNone(drive_gia, CHUA)
        self.dat('A/a.docx', 'a', self.T0)
        cua, truoc = drive_gia.DriveGia(self.xa), chup(self.xa)
        ngoai = os.path.join(self.tam, 'dich')
        self.assertEqual(cua.chay(['rclone', 'copy', 'tailieu:A', os.path.join(self.xa, 'B'), '--backup-dir', os.path.join(self.tam, 'cu')], 60), 2)
        self.assertEqual(cua.chay(['rclone', 'copy', 'tailieu:A', ngoai, '--backup-dir', os.path.join(self.xa, 'cu')], 60), 2)
        self.assertEqual(chup(self.xa), truoc)
        self.assertFalse(os.path.exists(os.path.join(self.xa, 'B')) or os.path.exists(os.path.join(self.xa, 'cu')) or os.path.exists(ngoai))

    def test_lien_ket_khong_theo(self):
        """Liên kết trong Drive giả (thư mục nối kiểu junction hay symlink, file symlink) không được liệt kê hay chép: như rclone không -L, và
        để cửa không đọc theo liên kết ra chỗ khác. Máy không tạo được liên kết nào thì bỏ qua."""
        self.assertIsNotNone(drive_gia, CHUA)
        self.dat('A/that.docx', 'that', self.T0)
        cho = os.path.join(self.tam, 'cho-khac')
        viet(os.path.join(cho, 'qua-lien-ket.docx'), 'khong duoc doc')
        co = []
        try:
            if os.name == 'nt':
                import _winapi
                _winapi.CreateJunction(cho, os.path.join(self.xa, 'A', 'noi'))
            else:
                os.symlink(cho, os.path.join(self.xa, 'A', 'noi'))
            co.append('thu muc')
        except (OSError, ImportError, AttributeError):
            pass
        try:
            os.symlink(os.path.join(cho, 'qua-lien-ket.docx'), os.path.join(self.xa, 'A', 'lk.docx'))
            co.append('file')
        except OSError:
            pass
        if not co:
            self.skipTest('máy này không tạo được liên kết nào')
        cua = drive_gia.DriveGia(self.xa)
        ma, ra = cua.chay_ra(['rclone', 'lsjson', 'tailieu:A', '-R', '--files-only'], 60)
        self.assertEqual((ma, sorted(x['Path'] for x in json.loads(ra.decode('utf-8')))), (0, ['that.docx']), co)
        ma, ra = cua.chay_ra(['rclone', 'lsjson', 'tailieu:A', '--dirs-only'], 60)
        self.assertEqual((ma, json.loads(ra.decode('utf-8'))), (0, []), co)
        dich = os.path.join(self.tam, 'dich')
        self.assertEqual(cua.chay(['rclone', 'copy', 'tailieu:A', dich, '--backup-dir', os.path.join(self.tam, 'cu')], 60), 0)
        self.assertEqual(sorted(os.listdir(dich)), ['that.docx'], co)

    def test_nguon_khac_remote_la_lenh_la(self):
        """Nguồn không mang tên remote của cửa (tailieu:) là lệnh lạ: mã 1, ghi vào cua.la, không đọc không ghi gì."""
        self.assertIsNotNone(drive_gia, CHUA)
        self.dat('A/a.docx', 'a', self.T0)
        cua, dich = drive_gia.DriveGia(self.xa), os.path.join(self.tam, 'dich')
        self.assertEqual(cua.chay(['rclone', 'copy', 'saoluu:A', dich, '--backup-dir', os.path.join(self.tam, 'cu')], 60), 1)
        self.assertEqual(cua.chay_ra(['rclone', 'lsjson', 'A', '-R', '--files-only'], 60), (1, b''))
        self.assertEqual(cua.la, ['copy', 'lsjson'])
        self.assertFalse(os.path.exists(dich))

    def test_dich_con_la_lien_ket_thi_dung(self):
        """Thư mục con ở đích hay ở chỗ cất bản cũ là liên kết ra ngoài đích, hay vào Drive giả: mã 2 trước lần ghi đầu tiên, không ghi gì."""
        self.assertIsNotNone(drive_gia, CHUA)
        self.dat('A/b.docx', 'b moi', self.T0)                      # os.walk trả file ở gốc trước: lần ghi đầu là b.docx
        self.dat('A/sub/a.docx', 'a moi', self.T0)
        cua, ngoai = drive_gia.DriveGia(self.xa), os.path.join(self.tam, 'ngoai')
        os.makedirs(ngoai)
        for ten, dich_lk in (('ra-ngoai', ngoai), ('vao-drive', os.path.join(self.xa, 'A', 'sub'))):
            dich = os.path.join(self.tam, 'dich-' + ten)
            os.makedirs(dich)
            if not noi(dich_lk, os.path.join(dich, 'sub')):
                self.skipTest('máy này không tạo được thư mục nối')
            truoc = chup(self.xa)
            self.assertEqual(cua.chay(['rclone', 'copy', 'tailieu:A', dich, '--backup-dir', os.path.join(self.tam, 'cu-' + ten)], 60), 2, ten)
            self.assertEqual(sorted(os.listdir(dich)), ['sub'], ten)                                  # b.docx không được chép trước khi dừng
            self.assertEqual(os.listdir(ngoai), [], ten)
            self.assertEqual(chup(self.xa), truoc, ten)
        dich, cu = os.path.join(self.tam, 'dich-cu'), os.path.join(self.tam, 'cu-lk')                  # bản bị thay sẽ cất qua cu/sub là nối
        viet(os.path.join(dich, 'sub', 'a.docx'), 'a cu')
        os.makedirs(cu)
        self.assertTrue(noi(ngoai, os.path.join(cu, 'sub')))
        self.assertEqual(cua.chay(['rclone', 'copy', 'tailieu:A', dich, '--backup-dir', cu], 60), 2)
        self.assertEqual(sorted(os.listdir(dich)), ['sub'])
        with open(os.path.join(dich, 'sub', 'a.docx'), encoding='utf-8') as f:
            self.assertEqual(f.read(), 'a cu')
        self.assertEqual(os.listdir(ngoai), [])

    def test_nguon_ngoai_goc_thi_dung(self):
        """Nguồn thực phải nằm dưới gốc hiệu lực của lệnh: một cây mẫu bên cạnh (qua ../ hay qua thư mục nối trong Drive giả) không được đọc."""
        self.assertIsNotNone(drive_gia, CHUA)
        self.dat('A/a.docx', 'a', self.T0)
        canh = os.path.join(self.tam, 'kho-khac')
        viet(os.path.join(canh, 'khac.docx'), 'cua kho khac')
        cua, dich = drive_gia.DriveGia(self.xa), os.path.join(self.tam, 'dich')
        nguon = ['tailieu:../kho-khac']
        if noi(canh, os.path.join(self.xa, 'A', 'noi')):
            nguon.append('tailieu:A/noi')                           # chính thư mục bắt đầu duyệt là nối
        for n in nguon:
            ma, ra = cua.chay_ra(['rclone', 'lsjson', n, '-R', '--files-only'], 60)
            self.assertEqual(ma, 2, n)
            self.assertNotIn(b'khac.docx', ra, n)
            self.assertEqual(cua.chay_ra(['rclone', 'lsjson', n, '--dirs-only'], 60)[0], 2, n)
            self.assertEqual(cua.chay(['rclone', 'copy', n, dich, '--backup-dir', os.path.join(self.tam, 'cu')], 60), 2, n)
            self.assertFalse(os.path.exists(dich), n)
        ma, ra = cua.chay_ra(['rclone', 'lsjson', 'tailieu:A', '-R', '--files-only'], 60)                # cây của Drive giả vẫn đọc được
        self.assertEqual((ma, sorted(x['Path'] for x in json.loads(ra.decode('utf-8')))), (0, ['a.docx']))

    def test_lenh_ngoai_hop_dong_la_lenh_la(self):
        """Tên lệnh đúng mà cờ ngoài hợp đồng (copy --dry-run, cờ lạ, lsjson thiếu hay thừa cờ): mã 1, ghi cua.la, không đọc không ghi gì."""
        self.assertIsNotNone(drive_gia, CHUA)
        self.dat('A/a.docx', 'a', self.T0)
        self.dat('A/con/b.docx', 'b', self.T0)
        cua, dich, cu = drive_gia.DriveGia(self.xa), os.path.join(self.tam, 'dich'), os.path.join(self.tam, 'cu')
        for them in (['--dry-run'], ['--checksum'], ['--backup-dir'], ['--transfers', '4', 'thua']):
            self.assertEqual(cua.chay(['rclone', 'copy', 'tailieu:A', dich, '--backup-dir', cu] + them, 60), 1, them)
            self.assertFalse(os.path.exists(dich), them)
        for them in (['--files-only'], ['-R'], ['--dirs-only', '-R'], ['-R', '--files-only', '--dirs-only'],
                     ['-R', '--files-only', '--max-depth', '1'], ['-R', '--files-only', '--hash']):
            self.assertEqual(cua.chay_ra(['rclone', 'lsjson', 'tailieu:A'] + them, 60), (1, b''), them)
        self.assertEqual(cua.chay(['rclone', 'copy', 'tailieu:A', '--dry-run'], 60), 1)            # cờ đứng ở chỗ đích: không thành đích tương đối
        self.assertFalse(os.path.exists('--dry-run'))
        self.assertEqual(cua.la, ['copy'] * 4 + ['lsjson'] * 6 + ['copy'])

    def test_dich_la_cha_cua_drive_gia_thi_dung(self):
        """Đích là thư mục cha của Drive giả: một file chép xuống sẽ rơi vào chính Drive giả (và bản cũ ở đó bị chuyển đi): mã 2, Drive giả không đổi.
        Canh vế "chỗ ghi nằm dưới gốc hiệu lực hay gốc Drive giả" của rào từng chỗ ghi (review gộp v2, đột biến M1)."""
        self.assertIsNotNone(drive_gia, CHUA)
        ten = os.path.basename(self.xa)
        self.dat('x.docx', 'ban trong Drive gia', self.T0)
        self.dat(ten + '/x.docx', 'ban khac, cung ten', self.T0)          # chép về tam/<ten>/x.docx là đè lên xa/x.docx
        cua, truoc = drive_gia.DriveGia(self.xa), chup(self.xa)
        self.assertEqual(cua.chay(['rclone', 'copy', 'tailieu:', self.tam, '--backup-dir', os.path.join(self.tam, 'cu')], 60), 2)
        self.assertEqual(chup(self.xa), truoc)
        self.assertFalse(os.path.exists(os.path.join(self.tam, 'cu')))

    def test_loi_doc_thu_muc_con_tra_ma_loi(self):
        """Không đọc được một thư mục con: lsjson và copy trả mã lỗi như rclone (6), không trả 0 với kết quả thiếu; phòng Drive không rút nhầm."""
        self.assertIsNotNone(drive_gia, CHUA)
        for p in ('Cong ty/sub1/a.docx', 'Cong ty/sub2/b.docx', 'Cong ty/c.docx'):
            self.dat(p, p, self.T0)
        cua = drive_gia.DriveGia(self.xa)
        ph = self.phong(cua)
        ph._keo_het('rclone', [self.NG], self.T0)
        tep_b = os.path.join(self.kho, 'Luu-tru', '_Drive', 'Cong ty', 'sub2', 'b.docx')
        self.assertTrue(os.path.isfile(tep_b))
        hong, scandir = os.path.normcase(os.path.realpath(os.path.join(self.xa, 'Cong ty', 'sub2'))), os.scandir

        def scandir_hong(p='.'):
            if os.path.normcase(os.path.realpath(p)) == hong:
                raise PermissionError(13, 'Access is denied', p)
            return scandir(p)
        os.scandir = scandir_hong
        self.addCleanup(setattr, os, 'scandir', scandir)
        self.assertEqual(cua.chay_ra(['rclone', 'lsjson', 'tailieu:Cong ty', '-R', '--files-only'], 60), (6, b''))
        dich = os.path.join(self.tam, 'dich')
        self.assertEqual(cua.chay(['rclone', 'copy', 'tailieu:Cong ty', dich, '--backup-dir', os.path.join(self.tam, 'cu')], 60), 6)
        self.assertFalse(os.path.exists(dich))                                                      # lỗi trước lần ghi đầu
        ph._keo_het('rclone', [self.NG], self.T0 + 900)
        self.assertTrue(os.path.isfile(tep_b))                                                      # không bị rút sang _Drive-rut
        self.assertEqual(phong_drive.dem_tep(os.path.join(self.kho, 'Luu-tru', '_Drive-rut')), 0)

    def test_cung_byte_gio_sua_moi_thi_cap_nhat_gio(self):
        """Lưu lại trên Drive giả cùng byte mà giờ sửa mới: lượt sau giờ sửa ở đích theo giờ mới, như rclone thật."""
        self.assertIsNotNone(drive_gia, CHUA)
        tep = self.dat('A/a.docx', 'giu nguyen', self.T0 - 86400)
        cua, dich = drive_gia.DriveGia(self.xa), os.path.join(self.tam, 'dich')
        lenh = ['rclone', 'copy', 'tailieu:A', dich, '--backup-dir', os.path.join(self.tam, 'cu')]
        self.assertEqual(cua.chay(lenh, 60), 0)
        os.utime(tep, (self.T0, self.T0))
        self.assertEqual(cua.chay(lenh, 60), 0)
        self.assertEqual(int(os.path.getmtime(os.path.join(dich, 'a.docx'))), int(self.T0))
        self.assertFalse(os.path.exists(os.path.join(self.tam, 'cu')))                             # cùng byte: không có bản cũ để cất
