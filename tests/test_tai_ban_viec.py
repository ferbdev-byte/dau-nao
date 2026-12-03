# -*- coding: utf-8 -*-
"""Link tải Bàn Việc cho máy mới (thienkhu/may_chu/tai_ban_viec.py, B51): máy chủ không đặt tệp nào lên Google Drive; máy mới tải tệp cài
thẳng từ kênh bàn (HTTPS thật trên 127.0.0.1, chứng chỉ tự ký). Lệnh dọn tệp cũ trên Drive (cong-cu/don-tep-cai-tren-drive.py) chỉ chạm
đúng mã tệp ghi trong sổ. Không rclone, không mạng."""
import glob
import http.client
import ssl
from contextlib import redirect_stdout
from unittest import mock
from khung import *  # noqa: F401,F403
from thienkhu import chung_chi

tbv, ph, kb = mc.tai_ban_viec, mc.phat_hanh, mc.kenh_ban
_sp = importlib.util.spec_from_file_location('don_tep_cai', os.path.join(GOC, 'cong-cu', 'don-tep-cai-tren-drive.py'))
don = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(don)


def bam(p):
    with open(p, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


class KhongGhiDrive(unittest.TestCase):
    """Quét mã: máy chủ không còn đường nào đặt tệp lên Drive (B51). Lệnh rclone ghi lên cloud chỉ còn ở phòng Sao Lưu, qua remote mã hoá."""

    def test_quet_ma_may_chu(self):
        lenh = re.compile(r"""\[\s*rc\s*,\s*['"]([a-z]+)['"]""")             # mọi lệnh rclone của máy chủ viết [rc, '<lệnh>', ...]
        ghi = {'copyto', 'link', 'rcat', 'moveto', 'move', 'sync', 'deletefile', 'delete', 'purge', 'mkdir', 'touch', 'settier'}
        cho, tat_ca = {}, set()
        for p in glob.glob(os.path.join(GOC, 'van-phong', 'thienkhu', '**', '*.py'), recursive=True) + [os.path.join(GOC, 'van-phong', 'server.py')]:
            with open(p, encoding='utf-8') as f:
                ds = set(lenh.findall(f.read()))
            tat_ca |= ds
            if ds & ghi:
                cho[os.path.relpath(p, GOC).replace(os.sep, '/')] = sorted(ds & ghi)
        self.assertIn('lsjson', tat_ca)                                             # bộ quét còn bắt được lệnh rclone
        # thu_kho: copyto chỉ trong thử khôi phục (từ đích về thư mục tạm trên máy); sao lưu lên cloud dùng `copy` tới remote mã hoá
        self.assertEqual(cho, {'van-phong/thienkhu/phong/thu_kho.py': ['copyto']})
        with open(os.path.join(GOC, 'van-phong', 'thienkhu', 'may_chu', 'tai_ban_viec.py'), encoding='utf-8') as f:
            s = f.read()
        self.assertNotIn('_chay', s)
        self.assertNotIn('sao_luu', s)

    def test_chi_lenh_don_xoa_tren_drive(self):
        co = []
        for p in glob.glob(os.path.join(GOC, '**', '*.py'), recursive=True):
            if os.sep + 'tests' + os.sep in p or os.sep + '.' in p:
                continue
            with open(p, encoding='utf-8', errors='replace') as f:
                if "'deletefile'" in f.read():
                    co.append(os.path.relpath(p, GOC).replace(os.sep, '/'))
        self.assertEqual(co, ['cong-cu/don-tep-cai-tren-drive.py'])


class TaiQuaKenh(unittest.TestCase):
    """GET /tai-ban-viec, /tai-ban-viec-thu ở kênh bàn: trả đúng tệp cài khi khớp, 404 khi chưa khớp; trang có link nội bộ."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='tbv-', dir=TMP)
        self.addCleanup(shutil.rmtree, self.tmp, True)
        app, self.ph_dir = os.path.join(self.tmp, 'app'), os.path.join(self.tmp, 'tram')
        os.makedirs(self.ph_dir)
        self.luot_thu = None
        for p in (mock.patch.multiple(ph, TEP_CAI=os.path.join(app, 'Cai-Ban-Viec.exe'), SO_TEP_CAI=os.path.join(app, 'Cai-Ban-Viec.json'),
                                      TEP_CAI_THU=os.path.join(app, 'Cai-Ban-Viec-thu.exe'), SO_TEP_CAI_THU=os.path.join(app, 'Cai-Ban-Viec-thu.json'),
                                      PH_DIR=self.ph_dir),
                  mock.patch.object(tbv.sph, 'doc_luot_may_chu', lambda kho: (self.luot_thu, 'chinh' if self.luot_thu else 'mac_dinh')),
                  mock.patch.object(kb, 'KB_BAT', True)):
            p.start()
            self.addCleanup(p.stop)
        kb._TOC.clear()
        khoa, cc, _ = chung_chi.tao('thu')
        viet(os.path.join(self.tmp, 'c.pem'), cc)
        viet(os.path.join(self.tmp, 'k.pem'), khoa)
        self.srv = kb.MayKenh(('127.0.0.1', 0), kb.ngu_canh_tls(os.path.join(self.tmp, 'c.pem'), os.path.join(self.tmp, 'k.pem')))
        self.cong = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def phat(self, ban):
        """Một bản phát hành cho mọi bàn: Tram.exe + phiếu trong chỗ phát hành, tệp cài + sổ khớp phiếu (như phat-hanh.py làm)."""
        exe = ('Bàn Việc bản %d' % ban).encode('utf-8')
        with open(os.path.join(self.ph_dir, 'Tram.exe'), 'wb') as f:
            f.write(exe)
        sha_bv = hashlib.sha256(exe).hexdigest()
        viet(os.path.join(self.ph_dir, 'phien-ban.json'), json.dumps({'sha256': sha_bv, 'size': len(exe), 'luc': time.time(), 'phien_ban': ban}))
        viet(ph.TEP_CAI, 'tệp cài bản %d' % ban)
        viet(ph.SO_TEP_CAI, json.dumps({'v': 1, 'ban_viec_sha256': sha_bv, 'phien_ban': ban, 'sha256': bam(ph.TEP_CAI),
                                        'co': os.path.getsize(ph.TEP_CAI), 'luc': time.time()}))

    def thu(self, ban, tt='da-dat', so_ban=None):
        """Lượt thử bản ban ở bàn Cuong và tệp cài bản thử khớp sổ (như phat-hanh.py --giu-thu làm)."""
        sha_bv = hashlib.sha256(('Bàn Việc bản thử %d' % ban).encode('utf-8')).hexdigest()
        self.luot_thu = {'ban': ban, 'sha256': sha_bv, 'ban_thu': 'Cuong', 'tt': tt}
        viet(ph.TEP_CAI_THU, 'tệp cài bản thử %d' % ban)
        viet(ph.SO_TEP_CAI_THU, json.dumps({'v': 1, 'ban_viec_sha256': sha_bv, 'phien_ban': so_ban or ban, 'sha256': bam(ph.TEP_CAI_THU),
                                            'co': os.path.getsize(ph.TEP_CAI_THU), 'luc': time.time()}))

    def get(self, path):
        nc = ssl.create_default_context()
        nc.check_hostname, nc.verify_mode = False, ssl.CERT_NONE                  # chứng chỉ tự ký, như trình duyệt sau khi bấm Tiếp tục
        c = http.client.HTTPSConnection('127.0.0.1', self.cong, timeout=10, context=nc)
        c.request('GET', path)
        r = c.getresponse()
        b = r.read()
        c.close()
        return r.status, b, r.getheader('Content-Disposition')

    def test_tai_ban_cho_moi_ban(self):
        self.assertEqual(self.get('/tai-ban-viec')[0], 404)                         # chưa có tệp cài
        self.phat(68)
        with open(ph.TEP_CAI, 'rb') as f:
            self.assertEqual(self.get('/tai-ban-viec'), (200, f.read(), 'attachment; filename="Cai-Ban-Viec.exe"'))
        tbv.tbv_tick()
        st = srv.snap['tai_ban_viec']
        self.assertEqual((st['link'], st['phien_ban'], st['sha'], st['loi']),
                         ('https://%s:%d/tai-ban-viec' % (socket.gethostname(), kb.KB_CONG), 68, bam(ph.TEP_CAI), ''))
        self.assertNotIn('drive.google', json.dumps(st))
        viet(ph.TEP_CAI, 'tệp cài đang làm dở')                                    # lệch sổ: không trả
        self.assertEqual(self.get('/tai-ban-viec')[0], 404)
        self.phat(68)
        with open(os.path.join(self.ph_dir, 'phien-ban.json'), encoding='utf-8') as f:
            p = json.load(f)
        viet(os.path.join(self.ph_dir, 'phien-ban.json'), json.dumps(dict(p, sha256='c' * 64)))   # tệp cài chưa mang bản đang phát
        self.assertEqual(self.get('/tai-ban-viec')[0], 404)
        for duong in ('/', '/tai-ban-viec/../x', '/tai-ban-viec?x=1', '/Cai-Ban-Viec.exe'):
            self.assertEqual(self.get(duong)[0], 404, duong)

    def test_tai_ban_thu_chi_khi_luot_con_chay(self):
        self.phat(68)
        self.assertEqual(self.get('/tai-ban-viec-thu')[0], 404)                    # không có lượt thử
        self.thu(70)
        with open(ph.TEP_CAI_THU, 'rb') as f:
            self.assertEqual(self.get('/tai-ban-viec-thu')[:2], (200, f.read()))
        tbv.tbv_tick()
        th = srv.snap['tai_ban_viec']['thu']
        self.assertEqual((th['link'].endswith(':%d/tai-ban-viec-thu' % kb.KB_CONG), th['phien_ban'], th['ban_thu']), (True, 70, 'Cuong'))
        self.thu(70, so_ban=69)                                                     # sổ mang bản khác lượt thử
        self.assertEqual(self.get('/tai-ban-viec-thu')[0], 404)
        self.thu(70, tt='da-mo')                                                    # lượt thử xong
        self.assertEqual(self.get('/tai-ban-viec-thu')[0], 404)
        tbv.tbv_tick()
        self.assertEqual(srv.snap['tai_ban_viec']['thu']['link'], '')

    def test_kenh_tat_thi_khong_co_link(self):
        self.phat(68)
        with mock.patch.object(kb, 'KB_BAT', False):
            tbv.tbv_tick()
        st = srv.snap['tai_ban_viec']
        self.assertEqual(st['link'], '')
        self.assertIn('kênh bàn đang tắt', st['loi'])


class DonTepCai(unittest.TestCase):
    """cong-cu/don-tep-cai-tren-drive.py: chỉ xoá tệp ở đúng chỗ máy chủ đã đặt, mang đúng mã trong sổ; không --that thì không xoá gì."""
    MA, MA_THU = '1DrL6bmDM4H0k8bVXkd5O2iQTq9sFqYS', '1ThuAbCdEfGhIjKlMnOpQrStUvWxYz'

    def setUp(self):
        self.nk = tempfile.mkdtemp(dir=TMP)
        viet(os.path.join(self.nk, 'tai-ban-viec.json'), json.dumps({'ma': self.MA, 'sha': 'a' * 64, 'phien_ban': 69, 'luc': 1.0, 'ngo': False}))
        viet(os.path.join(self.nk, 'tai-ban-viec-thu.json'), json.dumps({'ma': self.MA_THU, 'sha': 'b' * 64, 'phien_ban': 70, 'luc': 1.0, 'ngo': False}))
        self.drive = {'tai-ban-viec:Tai-Ban-Viec/Cai-Ban-Viec.exe': self.MA,
                      'tai-ban-viec:Tai-Ban-Viec/Cai-Ban-Viec-thu.exe': '1KhacKhacKhacKhacKhac',      # mã khác sổ: không đụng
                      'tai-ban-viec:Tai-Ban-Viec/Khac.exe': '1TepNguoiDungDat0000'}
        self.lenh = []

    def chay(self, lenh):
        self.lenh.append(lenh[1:])
        dich = lenh[-1]
        if lenh[1:3] == ['lsjson', '--stat']:
            return (0, json.dumps({'ID': self.drive[dich], 'IsDir': False}).encode()) if dich in self.drive else (3, b'')
        if lenh[1] == 'deletefile' and dich in self.drive:
            del self.drive[dich]
            return 0, b''
        return 1, b''

    def main(self, *them):
        with redirect_stdout(io.StringIO()) as ra:
            ma = don.main(['--nhat-ky', self.nk, '--remote', 'tai-ban-viec', '--rclone', 'rclone'] + list(them), chay=self.chay)
        return ma, ra.getvalue()

    def test_chi_in_khi_khong_that(self):
        ma, ra = self.main()
        self.assertEqual(ma, 0)
        self.assertIn(self.MA, ra)
        self.assertIn('mã khác sổ', ra)
        self.assertNotIn('deletefile', [l[0] for l in self.lenh])
        self.assertEqual(len(self.drive), 3)

    def test_that_chi_xoa_dung_ma(self):
        ma, ra = self.main('--that')
        self.assertEqual(ma, 0, ra)
        self.assertEqual([l for l in self.lenh if l[0] == 'deletefile'], [['deletefile', 'tai-ban-viec:Tai-Ban-Viec/Cai-Ban-Viec.exe']])
        self.assertEqual(set(self.drive.values()), {'1KhacKhacKhacKhacKhac', '1TepNguoiDungDat0000'})
        self.lenh.clear()
        self.assertEqual(self.main('--that')[0], 0)                                # chạy lại: không còn gì để xoá
        self.assertNotIn('deletefile', [l[0] for l in self.lenh])

    def test_so_hong_hay_remote_la(self):
        viet(os.path.join(self.nk, 'tai-ban-viec.json'), json.dumps({'ma': '../../x'}))
        self.assertEqual(self.main('--that')[0], 0)
        self.assertEqual(len(self.drive), 3)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(don.main(['--nhat-ky', self.nk, '--remote', 'a b:c', '--rclone', 'rclone'], chay=self.chay), 2)


if __name__ == '__main__':
    unittest.main()
