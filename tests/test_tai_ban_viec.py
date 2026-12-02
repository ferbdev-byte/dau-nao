# -*- coding: utf-8 -*-
"""Link tải Bàn Việc cố định (thienkhu/may_chu/tai_ban_viec.py): chép tệp cài lên MỘT tệp Drive giữ mã, kiểm SHA-256, mở quyền ai có link,
đường ngắn /tai-ban-viec. Drive giả lập bằng cong-cu/drive_gia.py (DriveGhiGia): không rclone, không mạng, chạy được trên Linux."""
import http.client
from khung import *  # noqa: F401,F403

_sp = importlib.util.spec_from_file_location('drive_gia_test_tbv', os.path.join(GOC, 'cong-cu', 'drive_gia.py'))
drive_gia = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(drive_gia)
tbv, ph = mc.tai_ban_viec, mc.phat_hanh
DICH = 'Tai-Ban-Viec/Cai-Ban-Viec.exe'


class QuyTac(unittest.TestCase):
    def test_tep_drive(self):
        h = 'AB' * 32
        self.assertEqual(mien.tep_drive(json.dumps({'ID': '1AbC_d-EfGhIj', 'Hashes': {'sha256': h}}).encode()), ('1AbC_d-EfGhIj', h.lower()))
        self.assertEqual(mien.tep_drive('{"ID": "1AbC_d-EfGhIj"}'), ('1AbC_d-EfGhIj', None))
        for ra in (b'', b'{h', b'[]', b'null', json.dumps({'ID': '1AbC_d-EfGhIj', 'IsDir': True}).encode()):
            self.assertEqual(mien.tep_drive(ra), (None, None), ra)
        for ma in ('ngắn', 'abc', 'a/b' * 6, 'x" onclick="y', 12345678901):
            self.assertIsNone(mien.tep_drive(json.dumps({'ID': ma}))[0], ma)
        self.assertIsNone(mien.tep_drive(json.dumps({'ID': '1AbC_d-EfGhIj', 'Hashes': {'sha256': 'g' * 64}}))[1])

    def test_link_tai_drive(self):
        self.assertEqual(mien.link_tai_drive('1AbC_d-EfGhIj'), 'https://drive.google.com/uc?export=download&id=1AbC_d-EfGhIj')
        for ma in ('', None, 'abc', '1AbC"><script>', '../../x/y/zzzz'):
            self.assertEqual(mien.link_tai_drive(ma), '', ma)


class LinkTai(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='tbv-')
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.cua = drive_gia.DriveGhiGia(os.path.join(self.tmp, 'drive'), remote=tbv.REMOTE_TBV)
        app, self.ph_dir = os.path.join(self.tmp, 'app'), os.path.join(self.tmp, 'tram')
        os.makedirs(self.ph_dir)
        self.bao, self.nhan, self.lenh = [], [], []
        cu = {(m, k): getattr(m, k) for m, ks in ((ph, ('TEP_CAI', 'SO_TEP_CAI', 'PH_DIR')), (mc.sao_luu, ('find_rclone', 'ds_remote', 'cau_hinh_lac')),
                                                  (tbv, ('_chay', '_chay_ra', 'LOG_DIR', 'emit', 'notify'))) for k in ks}
        self.addCleanup(lambda: [setattr(m, k, v) for (m, k), v in cu.items()])
        self.addCleanup(tbv.TBV.update, dict(tbv.TBV))
        ph.TEP_CAI, ph.SO_TEP_CAI, ph.PH_DIR = os.path.join(app, 'Cai-Ban-Viec.exe'), os.path.join(app, 'Cai-Ban-Viec.json'), self.ph_dir
        mc.sao_luu.find_rclone = lambda: 'rclone'
        self.remote = {'tai-ban-viec': 'drive', 'saoluu': 'drive', 'saoluu-ma': 'crypt'}
        mc.sao_luu.ds_remote = lambda rc=None: dict(self.remote)
        self.lac = []
        mc.sao_luu.cau_hinh_lac = lambda rc=None: list(self.lac)
        tbv._chay = lambda l, h: (self.lenh.append(l), self.cua.chay(l, h))[1]
        tbv._chay_ra = lambda l, h: (self.lenh.append(l), self.cua.chay_ra(l, h))[1]
        tbv.LOG_DIR = os.path.join(self.tmp, 'Nhat-ky')
        tbv.emit, tbv.notify = (lambda loai, chu: self.bao.append(chu)), self.nhan.append
        tbv.TBV.update(ma='', sha='', phien_ban=0, luc=0.0, loi='')
        self.phat(68)

    def phat(self, ban, tep_cai=None):
        """Một bản phát hành cho mọi bàn: Tram.exe + phiếu trong chỗ phát hành, tệp cài + sổ khớp phiếu (như phat-hanh.py làm)."""
        exe = ('Bàn Việc bản %d' % ban).encode('utf-8')
        with open(os.path.join(self.ph_dir, 'Tram.exe'), 'wb') as f:
            f.write(exe)
        sha_bv = hashlib.sha256(exe).hexdigest()
        viet(os.path.join(self.ph_dir, 'phien-ban.json'), json.dumps({'sha256': sha_bv, 'size': len(exe), 'luc': time.time(), 'phien_ban': ban}))
        viet(ph.TEP_CAI, tep_cai or 'tệp cài bản %d' % ban)
        viet(ph.SO_TEP_CAI, json.dumps({'v': 1, 'ban_viec_sha256': sha_bv, 'phien_ban': ban, 'sha256': self.bam(ph.TEP_CAI),
                                        'co': os.path.getsize(ph.TEP_CAI), 'luc': time.time()}))

    @staticmethod
    def bam(p):
        with open(p, 'rb') as f:
            return hashlib.sha256(f.read()).hexdigest()

    def tren_drive(self):
        return self.bam(os.path.join(self.cua.goc, *DICH.split('/')))

    def test_chep_giu_ma_qua_cac_ban(self):
        self.assertIs(tbv.tbv_tick(), True)
        ma = tbv.TBV['ma']
        self.assertEqual(self.tren_drive(), self.bam(ph.TEP_CAI))
        self.assertEqual(self.cua.chia_se, {ma})                                   # ai có link đều tải
        self.assertEqual([l[1] for l in self.lenh], ['copyto', 'lsjson', 'link'])
        self.assertEqual(self.lenh[0][2:], [ph.TEP_CAI, 'tai-ban-viec:' + DICH])          # đúng một tệp, đúng chỗ cố định
        self.assertEqual(self.cua.la, [])
        st = srv.snap['tai_ban_viec']
        self.assertEqual((st['link'], st['ngan'], st['phien_ban'], st['loi']), (mien.link_tai_drive(ma), '/tai-ban-viec', 68, ''))
        with open(os.path.join(tbv.LOG_DIR, tbv.SO), encoding='utf-8') as f:
            self.assertEqual(json.load(f)['ma'], ma)
        self.lenh.clear()
        self.assertIsNone(tbv.tbv_tick())                                               # không có gì mới: không gọi rclone
        self.assertEqual(self.lenh, [])
        self.phat(69)
        self.assertIs(tbv.tbv_tick(), True)
        self.assertEqual(tbv.TBV['ma'], ma)                                         # bản mới: cùng mã tệp, link không đổi
        self.assertEqual((self.tren_drive(), tbv.TBV['phien_ban']), (self.bam(ph.TEP_CAI), 69))
        self.assertEqual(self.nhan, [])                                             # chép đạt không nhắn tin
        tbv.TBV.update(ma='', sha='')
        tbv.tbv_nap()                                                                   # máy chủ khởi động lại: đọc sổ
        self.assertEqual((tbv.TBV['ma'], tbv.TBV['phien_ban']), (ma, 69))

    def test_ma_bam_lech_khong_ghi_so(self):
        self.cua.hong = True
        self.assertIs(tbv.tbv_tick(), False)
        self.assertEqual((tbv.TBV['ma'], tbv.TBV['sha']), ('', ''))
        self.assertIn('mã băm', tbv.TBV['loi'])
        self.assertEqual(self.cua.chia_se, set())                                   # chưa khớp thì chưa mở quyền
        self.assertEqual(len(self.nhan), 1)
        tbv.tbv_tick()
        self.assertEqual(len(self.nhan), 1)                                         # cùng lỗi chỉ báo một lần
        self.cua.hong = False
        self.assertIs(tbv.tbv_tick(), True)                                             # lượt sau tự chép lại
        self.assertEqual(tbv.TBV['loi'], '')

    def test_ban_sau_chua_xac_minh_thi_an_link(self):
        """Từ lần thứ hai tệp đã công khai: chép xong mà mã băm lệch thì link ẩn (trang, đường ngắn), kể cả qua khởi động lại."""
        self.assertIs(tbv.tbv_tick(), True)
        ma = tbv.TBV['ma']
        self.phat(69)
        self.cua.hong = True
        self.assertIs(tbv.tbv_tick(), False)
        self.assertEqual((tbv.tbv_link(), srv.snap['tai_ban_viec']['link'], srv.snap['tai_ban_viec']['ngan']), ('', '', ''))
        self.assertEqual(self.get('/tai-ban-viec'), (404, None))
        tbv.tbv_nap()                                                                   # khởi động lại giữa chừng: vẫn ẩn
        self.assertEqual(tbv.tbv_link(), '')
        self.cua.hong = False
        self.assertIs(tbv.tbv_tick(), True)
        self.assertEqual((tbv.TBV['ma'], tbv.tbv_link()), (ma, mien.link_tai_drive(ma)))
        tbv.tbv_nap()
        self.assertEqual(tbv.tbv_link(), mien.link_tai_drive(ma))

    def test_tep_cai_chua_khop_ban_phat_hanh(self):
        viet(ph.TEP_CAI, 'tệp cài đang làm dở')                                    # lệch sổ
        self.assertIsNone(tbv.tbv_tick())
        self.phat(68)
        with open(os.path.join(self.ph_dir, 'phien-ban.json'), encoding='utf-8') as f:
            p = json.load(f)
        viet(os.path.join(self.ph_dir, 'phien-ban.json'), json.dumps(dict(p, sha256='c' * 64)))   # tệp cài chưa mang bản đang phát cho mọi bàn
        self.assertIsNone(tbv.tbv_tick())
        os.remove(ph.SO_TEP_CAI)
        self.assertIsNone(tbv.tbv_tick())
        self.assertEqual(self.lenh, [])

    def test_chua_noi_drive(self):
        self.remote = {'saoluu': 'drive', 'saoluu-ma': 'crypt'}   # chỉ có remote sao lưu, chưa có remote riêng
        self.assertIs(tbv.tbv_tick(), False)
        self.assertIn('chưa nối Google Drive', tbv.TBV['loi'])
        self.assertEqual(self.lenh, [])
        self.assertEqual((len(self.bao), self.nhan), (1, []))                      # lặp sau mỗi lần khởi động lại: chỉ nhật ký, không nhắn
        self.assertNotIn('vùng ảo hoá', tbv.TBV['loi'])
        self.lac = [{'duong': r'C:\x\Packages\Claude_1\LocalCache\Roaming\rclone\rclone.conf', 'loai': 'msix'}]
        self.assertIs(tbv.tbv_tick(), False)                                       # remote tạo trong ứng dụng Claude: nói rõ chỗ lạc
        self.assertIn('vùng ảo hoá', tbv.TBV['loi'])
        self.assertNotIn('Packages', tbv.TBV['loi'])                               # không đưa đường dẫn lên trang
        self.assertEqual(self.nhan, [])
        mc.sao_luu.find_rclone = lambda: None
        self.assertIs(tbv.tbv_tick(), False)

    def test_tep_tren_drive_mat_thi_bao_link_moi(self):
        tbv.tbv_tick()
        ma = tbv.TBV['ma']
        self.cua.xoa(DICH)
        self.phat(69)
        self.assertIs(tbv.tbv_tick(), True)
        self.assertNotEqual(tbv.TBV['ma'], ma)
        self.assertEqual(len(self.nhan), 1)
        self.assertIn('ĐÃ ĐỔI', self.nhan[0])

    def get(self, path):
        c = http.client.HTTPConnection('127.0.0.1', PORT, timeout=10)     # không theo chuyển hướng: kiểm thử không ra mạng
        c.request('GET', path)
        r = c.getresponse()
        r.read()
        c.close()
        return r.status, r.getheader('Location')

    def test_duong_ngan(self):
        self.assertEqual(self.get('/tai-ban-viec'), (404, None))
        tbv.tbv_tick()
        self.assertEqual(self.get('/tai-ban-viec'), (302, mien.link_tai_drive(tbv.TBV['ma'])))

    def test_remote_khong_bao_gio_la_ma_hoa_hay_chi_doc(self):
        self.assertNotIn(tbv.REMOTE_TBV, (srv.REMOTE_MA, srv.REMOTE_TL))


if __name__ == '__main__':
    unittest.main()
