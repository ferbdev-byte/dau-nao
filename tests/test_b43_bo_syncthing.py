# -*- coding: utf-8 -*-
"""B43: bỏ Syncthing. Chủ: "chỉ user đc phép đẩy file lên drive, KHÔNG được tự ý lấy bất kỳ file nào, ngưng dùng sync cắt sync khỏi toàn bộ user".

- Gói phát hành và tệp cài Bàn Việc không còn syncthing.exe hay may-chu.txt.
- Không mã nào còn gọi Syncthing (stctl, REST /rest/..., khoá API); riêng may_cai.go_dong_bo_cu dừng bản Bàn Việc cũ đã cài.
- Bàn Việc mới dừng đúng Syncthing do Bàn Việc cài và gỡ lối tắt "Gửi lên máy chủ", không đụng tệp nào khác.
- Bàn Việc không còn đường gửi file lên máy chủ: các đường cũ trả lời "Hệ thống không tự lấy file của bạn" kèm nút Mở Drive.
- Máy chủ chỉ lấy file người dùng từ bản kéo Drive: không quét, không lập mục lục thư mục bàn hay Chung, không chạy các vòng đọc file bàn.

Chạy: python van-phong/test_server.py test_b43_bo_syncthing"""
from khung import *  # noqa: F401,F403
import re  # noqa: E402
import types  # noqa: E402
from unittest import mock  # noqa: E402
import cai_mot_tep, may_cai  # noqa: E402,E401

# Dấu của một lời gọi Syncthing: chương trình dòng lệnh, REST của nó, khoá API, các hàm gọi cũ của máy chủ, tệp cấu hình của nó.
DAU_GOI = re.compile(r"stctl|/rest/(db|config|system|cluster|events)\b|X-API-Key|\bst_(goi|day|conf|get)\(|ST_CFG|Syncthing[\\/]config\.xml")
QUET = ('tram', 'cong-cu', os.path.join('van-phong', 'thienkhu'), os.path.join('van-phong', 'server.py'))
# Ngoại lệ có lý do: hàm giả của bài chụp hộp cho bản Bàn Việc cũ (không gọi gì, ném lỗi với mọi đường ghi).
NGOAI_LE = {os.path.join('cong-cu', 'do-b24', 'chup_hop.py')}


def tep_ma():
    for goc in QUET:
        p = os.path.join(GOC, goc)
        if os.path.isfile(p):
            yield goc, p
            continue
        for thu, ds, fs in os.walk(p):
            ds[:] = [d for d in ds if d not in ('__pycache__', 'build', 'dist')]
            for f in fs:
                if f.endswith(('.py', '.pyw', '.ps1', '.cmd', '.bat', '.js')):
                    yield os.path.relpath(os.path.join(thu, f), GOC), os.path.join(thu, f)


class KhongConGoiSyncthing(unittest.TestCase):
    def test_khong_ma_nao_goi_syncthing(self):
        gap = []
        for rel, p in tep_ma():
            if rel in NGOAI_LE:
                continue
            with open(p, encoding='utf-8', errors='replace') as f:
                for i, dong in enumerate(f, 1):
                    if DAU_GOI.search(dong):
                        gap.append('%s:%d: %s' % (rel, i, dong.strip()[:120]))
        self.assertEqual(gap, [])

    def test_chi_may_cai_nhac_ten_chuong_trinh_syncthing(self):
        gap = []
        for rel, p in tep_ma():
            if rel in NGOAI_LE or rel == os.path.join('tram', 'may_cai.py'):
                continue
            with open(p, encoding='utf-8', errors='replace') as f:
                if 'syncthing.exe' in f.read().lower():
                    gap.append(rel)
        self.assertEqual(gap, [])

    def test_may_chu_khong_con_phan_dong_bo(self):
        self.assertNotIn('dong_bo', mc.PHAN)
        self.assertFalse(os.path.exists(os.path.join(HERE, 'thienkhu', 'may_chu', 'dong_bo.py')))
        self.assertFalse(os.path.exists(os.path.join(HERE, 'thienkhu', 'phong', 'giao_lien.py')))
        self.assertEqual([p.ma for p in mc.phong.co_san()], ['backup', 'report'])
        self.assertNotIn('sync', srv.snap)
        for ham in ('may_quet', 'may_act', 'may_can_de_y', '_tdk_noi', '_tdk_them_may'):
            self.assertFalse(hasattr(mc.ban, ham), ham)


class GoiPhatHanh(unittest.TestCase):
    def test_tep_cai_chi_co_ban_viec_va_ghim(self):
        self.assertEqual(cai_mot_tep.HANG, ('BanViec.exe', 'ghim.json'))
        self.assertEqual(cai_mot_tep.GHIM_V, 2)

    def test_phat_hanh_khong_lay_syncthing(self):
        with open(os.path.join(GOC, 'cong-cu', 'phat-hanh.py'), encoding='utf-8') as f:
            ma = f.read()
        for cam in ('syncthing.exe', 'ST_URL', 'ST_SHA', 'lay_syncthing', "'may-chu.txt'"):
            self.assertNotIn(cam, ma)
        with open(os.path.join(GOC, 'cong-cu', 'tu-khoi-dong.py'), encoding='utf-8') as f:
            self.assertNotIn('stctl', f.read())

    def test_ghim_cu_co_syncthing_khong_nhan(self):
        d = tempfile.mkdtemp(dir=TMP)
        with open(os.path.join(d, 'BanViec.exe'), 'wb') as f:
            f.write(b'bv')
        sha = hashlib.sha256(b'bv').hexdigest()
        with open(os.path.join(d, 'ghim.json'), 'w', encoding='utf-8') as f:
            json.dump({'v': 1, 'ban_viec_sha256': sha, 'phien_ban': 86, 'syncthing_sha256': 'x' * 64}, f)
        self.assertIsNone(cai_mot_tep.doc_ghim(d))        # ghim bản cũ (v1, có Syncthing): không cài
        with open(os.path.join(d, 'ghim.json'), 'w', encoding='utf-8') as f:
            json.dump({'v': 2, 'ban_viec_sha256': sha, 'phien_ban': 86}, f)
        self.assertTrue(cai_mot_tep.doc_ghim(d))


class DungSyncthingCu(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(dir=TMP)
        self.st = os.path.join(self.d, 'syncthing', 'syncthing.exe')
        p = mock.patch.object(may_cai, 'ST_EXE', self.st)
        p.start()
        self.addCleanup(p.stop)
        h = mock.patch.object(may_cai.lo_drive, 'thu_muc_he_thong', lambda: self.d)   # CI Linux không có thư mục hệ thống Windows
        h.start()
        self.addCleanup(h.stop)
        self.goi = []

    def chay(self, lenh, **k):
        self.goi.append((lenh, k))
        return types.SimpleNamespace(stdout='1\n', returncode=0)

    def test_khong_co_ban_cu_thi_khong_goi_gi(self):
        self.assertEqual(may_cai.go_dong_bo_cu(self.chay, thu_muc=lambda ma: self.d), 'khong-co')
        self.assertEqual(self.goi, [])

    def test_dung_dung_tien_trinh_cua_ban_viec_va_go_loi_tat(self):
        viet(self.st, 'exe')
        tat = os.path.join(self.d, 'Gửi lên máy chủ.lnk')
        giu = os.path.join(self.d, 'Hop dong.docx')
        viet(tat, 'lnk')
        viet(giu, 'tai lieu')
        kq = may_cai.go_dong_bo_cu(self.chay, thu_muc=lambda ma: self.d)
        self.assertEqual(kq, 'dung-1 go-Gửi lên máy chủ.lnk')
        (lenh, k), = self.goi
        self.assertEqual(k['env']['BV_ST'], self.st)               # chỉ tiến trình chạy đúng tệp Bàn Việc đã cài
        self.assertIn('ExecutablePath', lenh[-1])
        self.assertIn('Terminate', lenh[-1])
        for cam in ('Remove-Item', 'del ', 'rmdir', 'Uninstall'):
            self.assertNotIn(cam, lenh[-1])
        self.assertFalse(os.path.exists(tat))
        self.assertTrue(os.path.isfile(giu) and os.path.isfile(self.st))    # không xoá tệp nào khác, kể cả syncthing.exe và dữ liệu của nó


class BanViecKhongGuiFile(unittest.TestCase):
    def setUp(self):
        self.goc = ban_viec_thu(self, bo='du-man', trang=False)

    def post(self, duong, body=None):
        q = urllib.request.Request(self.goc.rstrip('/') + duong, data=json.dumps(body or {}).encode('utf-8'), method='POST',
                                   headers={'Content-Type': 'application/json', 'X-Tram': '1'})
        with urllib.request.urlopen(q, timeout=10) as r:
            return json.loads(r.read().decode('utf-8'))

    def test_duong_gui_file_cu_tra_loi_mo_drive(self):
        nha = giao_dien.S['thu_muc']
        truoc = sorted(os.path.relpath(os.path.join(a, f), nha) for a, _d, fs in os.walk(nha) for f in fs)
        for duong in giao_dien.DA_BO_GUI_FILE:
            r = self.post(duong, {'duong': 'Gui-len/Phieu-can-0457.pdf'})
            self.assertTrue(r.get('mo_drive'), duong)
            self.assertIn('Hệ thống không tự lấy file của bạn', r.get('loi', ''), duong)
        self.assertEqual(sorted(os.path.relpath(os.path.join(a, f), nha) for a, _d, fs in os.walk(nha) for f in fs), truoc)

    def test_mo_drive_chi_mo_dia_chi_viet_san(self):
        mo = []
        with mock.patch.object(giao_dien.webbrowser, 'open', lambda u: mo.append(u) or True):
            self.assertEqual(self.post('/api/mo-drive', {'url': 'https://vi-du.invalid/'}), {'ok': True})
        self.assertEqual(mo, [giao_dien.URL_DRIVE])

    def test_trang_ghi_ro_khong_tu_lay_file(self):
        # B45: trang viết lại. Nút "Mở Drive của tôi" gọi cổng mo-drive; trang không còn gọi cổng nào trong DA_BO_GUI_FILE.
        def doc(*ten):
            with open(os.path.join(HERE, 'src', 'ban-viec', *ten), encoding='utf-8') as f:
                return f.read()
        chinh, api = doc('man', 'chinh.js'), doc('api.js')
        self.assertIn('File đi thẳng vào Drive của bạn. Hệ thống không tự lấy file.', chinh)   # B50: thêm nút Chọn file, file vào thẳng thư mục Drive của bạn
        self.assertEqual(chinh.count("HM.lam(b,'mo-drive',{},"), 1)
        cong = re.findall(r"'([a-z/-]+)'", api.split('const CONG=[', 1)[1].split('];', 1)[0])
        self.assertIn('mo-drive', cong)
        for duong in giao_dien.DA_BO_GUI_FILE:
            self.assertNotIn(duong[len('/api/'):], cong, duong)


class MayChuChiLayTuDrive(unittest.TestCase):
    def setUp(self):
        self.kho = tempfile.mkdtemp(dir=TMP)
        for rel in ('Nhan-vien/An/Gui-len/Phieu-can.pdf', 'Nhan-vien/An/Hop dong 01.txt', 'Nhan-vien/An/Ke-toan/So-quy.xlsx',
                    'Chung/Kinh-doanh/Bao-gia.docx', 'Luu-tru/Ho-so-may-chu.txt', 'Luu-tru/_Drive/An/Bao-gia-Drive.docx'):
            viet(os.path.join(self.kho, *rel.split('/')), 'x')

    def test_quet_kho_khong_vao_thu_muc_ban_hay_chung(self):
        with mock.patch.object(mc.quet, 'KHO', self.kho):
            cur = mc.quet.walk()
        self.assertFalse([p for p in cur if p.split(os.sep)[0].lower() in ('nhan-vien', 'chung')], cur)
        self.assertIn(os.path.join('Luu-tru', 'Ho-so-may-chu.txt'), cur)

    def test_muc_luc_chi_co_luu_tru_va_ban_keo_drive(self):
        ds = [d for d, _khu, _chu in tai_lieu._liet_ke(self.kho, ['An'])]
        self.assertFalse([d for d in ds if d.split(os.sep)[0].lower() in ('nhan-vien', 'chung')], ds)
        self.assertIn(os.path.join('Luu-tru', '_Drive', 'An', 'Bao-gia-Drive.docx'), ds)

    def test_khong_chay_vong_doc_file_ban(self):
        with open(os.path.join(HERE, 'server.py'), encoding='utf-8') as f:
            sv = f.read()
        vong_chay = re.findall(r"vong\.chay\('[^']+', mc\.(\w+)\.(\w+)", sv)
        for cam in (('lay_lai', 'll_loop'), ('chia_se', 'cs_loop'), ('so_sach', 'so_quy_loop')):
            self.assertNotIn(cam, vong_chay)
        self.assertNotIn('sosach', [p.ma for p in mc.phong.PHONG])
        with open(os.path.join(HERE, 'thienkhu', 'may_chu', 'quet.py'), encoding='utf-8') as f:
            self.assertNotIn('ll_xoa', f.read())        # quét kho không còn giữ bản cũ file bàn xoá (Gui-len)


if __name__ == '__main__':
    unittest.main()
