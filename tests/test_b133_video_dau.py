# -*- coding: utf-8 -*-
"""B133: video hướng dẫn bắt buộc lần đầu mở Bàn Việc. Máy chủ chọn video theo sơ đồ người (may_chu/video_dau.py), giữ sổ xem xong;
Bàn Việc (tram/video_dau.py) tải qua kênh, kiểm mã băm, chỉ khoá khi tệp đã có, lỗi thì báo máy chủ và không khoá.
Chạy: python van-phong/test_server.py test_b133_video_dau"""
from khung import *  # noqa: F401,F403
from unittest import mock
import hashlib
import types

import video_dau as tram_vd  # noqa: E402  (tram/)

SD = {'nguoi': [{'ten': 'Nhân viên A', 'quyen': 'cao-nhat', 'ban': ['NhanvienA', 'Admin']}, {'ten': 'NhanvienD', 'quyen': 'thuong', 'ban': ['NhanvienD']},
                {'ten': 'Cường', 'quyen': 'cao-nhat', 'ban': ['Cuong']}]}
DAY, NV = b'video-day-du' * 100, b'video-nhan-vien' * 100


class VideoDauMayChu(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix='b133-', dir=TMP)
        os.makedirs(os.path.join(self.d, 'video'))
        for ten, b in (('huong-dan-ban-viec.mp4', DAY), ('huong-dan-ban-viec-nhan-vien.mp4', NV)):
            with open(os.path.join(self.d, 'video', ten), 'wb') as f:
                f.write(b)
        g = mc.video_dau
        for x in (mock.patch.object(g, 'VD_DIR', os.path.join(self.d, 'video')), mock.patch.object(g, 'VD_SO', os.path.join(self.d, 'so.json')),
                  mock.patch.object(g, 'load_conf', return_value={'drive_chi_ban': ['Cuong']}),
                  mock.patch.object(mc.giao_nguoi, 'so_do', return_value=SD), mock.patch.object(mc.giao_nguoi, 'GN_SO_DO', __file__), mock.patch.object(mc.ban, 'cung_nguoi', return_value={})):
            x.start()
            self.addCleanup(x.stop)

    def test_chon_video_theo_nguoi(self):
        g = mc.video_dau
        self.assertEqual([g.loai_cua(b) for b in ('NhanvienA', 'Admin', 'NhanvienD', 'Cuong', 'Doi-may-chu')], ['day-du', 'day-du', 'nhan-vien', 'day-du', ''])
        self.assertEqual([g.bat_buoc(b) for b in ('NhanvienA', 'NhanvienD', 'Cuong', 'Doi-may-chu')], [True, True, False, False])
        with open(g.tep_cua('NhanvienD'), 'rb') as f:
            self.assertEqual(f.read(), NV)
        with open(g.tep_cua('Cuong'), 'rb') as f:          # B135: bàn người điều hành không bị khoá nhưng vẫn tải được để xem lại
            self.assertEqual(f.read(), DAY)
        self.assertEqual(g.dong('Cuong'), '')
        tt = g.kenh('Cuong', 'video_tt', {})
        self.assertEqual((tt['can'], tt['loai'], tt['co']), ('', 'day-du', len(DAY)))

    def test_xem_thu_chi_ban_dieu_hanh(self):
        g = mc.video_dau
        thu = g.kenh('Cuong', 'video_tt', {})['thu']
        self.assertEqual(thu, {'day-du': {'sha': hashlib.sha256(DAY).hexdigest(), 'co': len(DAY)}, 'nhan-vien': {'sha': hashlib.sha256(NV).hexdigest(), 'co': len(NV)}})
        with open(g.tep_cua('Cuong', 'nhan-vien'), 'rb') as f:
            self.assertEqual(f.read(), NV)
        self.assertEqual(g.kenh('NhanvienA', 'video_tt', {})['thu'], {})
        with open(g.tep_cua('NhanvienA', 'nhan-vien'), 'rb') as f:      # bàn khác xin loại khác: vẫn chỉ nhận video của mình
            self.assertEqual(f.read(), DAY)
        self.assertEqual(g.tep_cua('Cuong', '../x'), g.tep_cua('Cuong'))      # loại lạ: về video của chính bàn

    def test_dat_video_vao_hop_thu(self):
        # B138: video đi theo hộp thư như Tram.exe; bàn người điều hành nhận cả hai bản xem thử
        g = mc.video_dau
        with mock.patch.object(g, 'KHO', self.d):
            self.assertTrue(g.vd_dat_hop('NhanvienD'))
            self.assertFalse(g.vd_dat_hop('NhanvienD'))                       # đã có đúng tệp: không chép lại
            self.assertTrue(g.vd_dat_hop('Cuong'))
        hop = lambda b, *p: os.path.join(self.d, 'Nhan-vien', b, '_hop-thu', 'video', *p)
        with open(hop('NhanvienD', 'nhan-vien.mp4'), 'rb') as f:
            self.assertEqual(f.read(), NV)
        self.assertFalse(os.path.exists(hop('NhanvienD', 'day-du.mp4')))
        ph = json.load(open(hop('NhanvienD', 'video.json'), encoding='utf-8'))
        self.assertEqual((ph['can'], ph['loai'], ph['sha'], ph['co']), ('nhan-vien', 'nhan-vien', hashlib.sha256(NV).hexdigest(), len(NV)))
        self.assertEqual(sorted(f for f in os.listdir(hop('Cuong')) if f.endswith('.mp4')), ['day-du.mp4', 'nhan-vien.mp4'])
        self.assertIn('!/_hop-thu/video/*.mp4', mien.STIGNORE_BAN)
        self.assertNotIn('Doi-may-chu', os.listdir(os.path.join(self.d, 'Nhan-vien')))

    def test_khoa_bo_qua_thay_mac_dinh(self):
        with mock.patch.object(mc.video_dau, 'load_conf', return_value={'drive_chi_ban': ['Cuong'], 'video_bo_qua': ['NhanvienD']}):
            self.assertEqual((mc.video_dau.bat_buoc('NhanvienD'), mc.video_dau.bat_buoc('Cuong')), (False, True))

    def test_tt_xong_loi_va_dong(self):
        g = mc.video_dau
        tt = g.kenh('NhanvienA', 'video_tt', {})
        self.assertEqual(tt, {'can': 'day-du', 'loai': 'day-du', 'sha': hashlib.sha256(DAY).hexdigest(), 'co': len(DAY), 'xong': False, 'thu': {}})
        self.assertEqual(g.dong('NhanvienA'), 'Chưa xem video hướng dẫn')
        g.kenh('NhanvienA', 'video_loi', {'loi': 'mã 4' * 200})
        self.assertIn('Video hướng dẫn lỗi', g.dong('NhanvienA'))
        self.assertLessEqual(len(g._doc()['NhanvienA']['loi']), 200)
        g.kenh('NhanvienA', 'video_xong', {'sha': tt['sha'] + '<x>'}, now=1797000000)
        self.assertTrue(g.dong('NhanvienA').startswith('Đã xem hết video hướng dẫn lúc '))
        self.assertEqual(g._doc()['NhanvienA']['sha'], tt['sha'])
        self.assertTrue(g.kenh('NhanvienA', 'video_tt', {})['xong'])
        self.assertIn('error', g.kenh('NhanvienA', 'video_la', {}))

    def test_chua_co_tep(self):
        os.remove(os.path.join(self.d, 'video', 'huong-dan-ban-viec-nhan-vien.mp4'))
        self.assertEqual(mc.video_dau.kenh('NhanvienD', 'video_tt', {}), {'can': 'nhan-vien', 'loai': 'nhan-vien', 'sha': '', 'co': 0, 'xong': False, 'thu': {}})

    def test_kenh_ban_noi_vao(self):
        self.assertEqual(mc.kenh_ban.tin('NhanvienD', {'loai': 'video_tt', 'd': {}})[1]['can'], 'nhan-vien')


class KenhGia:
    """Kênh giả của Bàn Việc: gui() trả lời như máy chủ, _K['k']._goi() ghi tệp video."""

    def __init__(self, b, can='nhan-vien', hong=False, loai=None):
        self.b, self.can, self.hong, self.gui_ds, self.xong = b, can, hong, [], False
        self.loai = can if loai is None else loai
        self._K = {'k': types.SimpleNamespace(phien='p', _goi=self._goi)}

    def _goi(self, duong, than, ra_tep=None, het_gio=30):
        with open(ra_tep, 'wb') as f:
            f.write(b'hong' if self.hong else self.b)
        return 200, None

    def gui(self, loai, d):
        self.gui_ds.append((loai, d))
        if loai == 'video_tt':
            return {'thu': getattr(self, 'thu', {}), 'can': self.can, 'loai': self.loai, 'sha': hashlib.sha256(self.b).hexdigest(), 'co': len(self.b), 'xong': self.xong}
        if loai == 'video_xong':
            self.xong = True
        return {'ok': True}


class VideoDauBanViec(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix='b133-bv-', dir=TMP)

    def test_tai_xem_het_bao_may_chu(self):
        k = KenhGia(NV)
        v = tram_vd.VideoDau(self.d, k)
        self.assertFalse(v.xem()['co'])                 # chưa hỏi máy chủ: không khoá
        self.assertFalse(v.luot())
        self.assertEqual(v.xem(), {'can': 'nhan-vien', 'loai': 'nhan-vien', 'co': True, 'xong': False, 'vi_tri': 0.0, 'tai': None, 'loi': '', 'thu': {}})
        v.ghi(vi_tri=42.5)
        self.assertEqual(tram_vd.VideoDau(self.d, k).so['vi_tri'], 42.5)      # mở lại Bàn Việc: xem tiếp từ chỗ cũ
        self.assertTrue(v.ghi(het=True)['ok'])
        self.assertIn(('video_xong', {'sha': hashlib.sha256(NV).hexdigest()}), k.gui_ds)
        self.assertTrue(v.xem()['xong'])
        self.assertTrue(v.luot())                       # đã xong: vòng nghỉ dài

    def test_tep_hong_khong_khoa(self):
        v = tram_vd.VideoDau(self.d, KenhGia(NV, hong=True))
        v.luot()
        self.assertFalse(v.xem()['co'])
        self.assertIn('lỗi giữa đường', v.xem()['loi'])
        self.assertFalse(os.path.exists(os.path.join(self.d, 'video.tai')))

    def test_loi_phat_bao_may_chu(self):
        k = KenhGia(NV)
        v = tram_vd.VideoDau(self.d, k)
        v.luot()
        self.assertTrue(v.xem()['co'])
        v.ghi(loi='Không phát được tệp video (mã 4).')
        self.assertEqual(k.gui_ds[-1][0], 'video_loi')
        self.assertFalse(v.xem()['co'])                 # trang hỏi lại 5 giây sau: không khoá lại
        self.assertFalse(tram_vd.VideoDau(self.d, k).xem()['co'])

    def test_ban_bo_qua_van_tai_khong_khoa(self):
        v = tram_vd.VideoDau(self.d, KenhGia(DAY, can='', loai='day-du'))
        v.luot()                                        # lượt đầu tải về
        self.assertTrue(v.luot())                       # lượt sau: không còn việc
        x = v.xem()
        self.assertEqual((x['can'], x['loai'], x['co']), ('', 'day-du', True))      # trang không khoá, màn xem lại có video

    def test_xem_thu_tai_ca_hai_ban(self):
        k = KenhGia(DAY, can='', loai='day-du')
        k.thu = {'day-du': {'sha': hashlib.sha256(DAY).hexdigest(), 'co': len(DAY)}, 'nhan-vien': {'sha': hashlib.sha256(NV).hexdigest(), 'co': len(NV)}}
        than = []

        def goi(duong, d, ra_tep=None, het_gio=30):
            than.append(d)
            with open(ra_tep, 'wb') as f:
                f.write(NV if d.get('loai') == 'nhan-vien' else DAY)
            return 200, None
        k._K['k'].__dict__['_goi'] = goi
        v = tram_vd.VideoDau(self.d, k)
        for _ in range(4):
            xong = v.luot()
        self.assertTrue(xong)
        self.assertEqual(v.xem()['thu'], {'day-du': True, 'nhan-vien': True})
        self.assertEqual(than, [{}, {'loai': 'nhan-vien'}])       # bản sếp trùng video chính: không tải lại
        with open(v.tep_thu('nhan-vien'), 'rb') as f:
            self.assertEqual(f.read(), NV)
        self.assertIsNone(v.tep_thu('..'))

    def test_ngoai_mang_cong_ty_dung_video_trong_hop_thu(self):
        # B138: kênh không nối được: đọc phiếu và tệp máy chủ đặt trong hộp thư (Syncthing chở), không đòi tải qua HTTP
        tm = os.path.join(self.d, 'ban')
        hop = os.path.join(tm, '_hop-thu', 'video')
        os.makedirs(hop)
        k = KenhGia(NV)
        k.gui = lambda loai, d: {'error': 'Chưa nối được máy chủ.'}
        v = tram_vd.VideoDau(os.path.join(self.d, 'tai'), k, thu_muc=tm)
        self.assertFalse(v.luot())
        self.assertIn('đang về máy', v.xem()['loi'])
        with open(os.path.join(hop, 'nhan-vien.mp4'), 'wb') as f:
            f.write(NV)
        with open(os.path.join(hop, 'video.json'), 'w', encoding='utf-8') as f:
            json.dump({'v': 1, 'can': 'nhan-vien', 'loai': 'nhan-vien', 'sha': hashlib.sha256(NV).hexdigest(), 'co': len(NV), 'xong': False, 'thu': {}}, f)
        self.assertTrue(v.luot())
        x = v.xem()
        self.assertEqual((x['co'], x['can'], x['loi']), (True, 'nhan-vien', ''))
        self.assertEqual(v.tep(), os.path.join(hop, 'nhan-vien.mp4'))
        with open(os.path.join(hop, 'nhan-vien.mp4'), 'wb') as f:      # tệp hỏng giữa đường: không dùng
            f.write(b'hong')
        self.assertIsNone(v.tep())

    def test_dang_tai_bao_phan_tram(self):
        k = KenhGia(NV)
        v = tram_vd.VideoDau(self.d, k)

        def goi(duong, than, ra_tep=None, het_gio=30):
            with open(ra_tep, 'wb') as f:
                f.write(NV[:len(NV) // 2])
            self.giua = v.xem()
            with open(ra_tep, 'ab') as f:
                f.write(NV[len(NV) // 2:])
            return 200, None
        k._K['k'].__dict__['_goi'] = goi
        v.luot()
        self.assertEqual((self.giua['tai'], self.giua['co']), (50, False))
        self.assertEqual((v.xem()['tai'], v.xem()['co']), (None, True))

    def test_ban_khong_can_va_mat_kenh(self):
        self.assertTrue(tram_vd.VideoDau(self.d, KenhGia(NV, can='', loai='')).luot())
        k = KenhGia(NV)

        def mat(loai, d):
            raise OSError('Chưa kết nối được máy chủ.')
        k.gui = mat
        v = tram_vd.VideoDau(self.d, k)
        self.assertFalse(v.luot())
        self.assertEqual(v.xem()['can'], '')            # mất kênh: trang không khoá
        self.assertIn('đang về máy', v.xem()['loi'])
        v.ghi(het=True)                                 # xem hết lúc mất kênh: giữ dấu, lượt sau báo
        self.assertTrue(v.so.get('bao'))


class TrangB133(unittest.TestCase):
    def test_lan_dau_khong_thanh_tua_xem_lai_co(self):
        s = open(os.path.join(GOC, 'van-phong', 'src', 'ban-viec', 'man', 'video-dau.js'), encoding='utf-8').read()
        lop = s[s.index('function vdMo'):s.index('HM.api.nghe')]
        self.assertNotIn('controls', lop)
        self.assertIn("'video-dau',{loi:", lop)
        self.assertIn('<video controls', s[s.index("HM.dangKy({ten:'video-ban-viec'"):])
        thu = lop[lop.index("if(thu){dong();location.hash"):]
        self.assertIn("if(!thu&&xa-luu>=5)", lop)         # xem thử: không ghi chỗ đang xem
        self.assertLess(thu.index('return'), thu.index("'video-dau',{het:true}"))      # xem thử hết: không báo máy chủ đã xem
        self.assertIn("'video-dau'", open(os.path.join(GOC, 'van-phong', 'src', 'ban-viec', 'api.js'), encoding='utf-8').read())
