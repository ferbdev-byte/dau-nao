# -*- coding: utf-8 -*-
"""B199 (luật chủ 22/12 07:35, chốt thêm 09:39): nhóm không cần xin (sếp và người chủ chỉ định) lấy file người khác không cần xin;
nhân viên khác lấy file của nhân viên khác hay của người trong nhóm phải xin. Tên người, tên bàn trong tệp này đều là tên giả.

Nhóm là khoá lay_file_khong_xin của cau-hinh.json (tên bàn hay họ tên trong sơ đồ người), chưa đặt thì là người quyền cao nhất; bàn phụ
theo bàn chính. Hai đường lấy file:
1. Phiếu lấy tài liệu (tai_lieu.quyen): file trong thư mục người khác: nhóm lấy thẳng; nhân viên chờ duyệt (cách cũ) hay không thấy (phan_quyen).
2. Xin xem (B80, may_chu/xin_tai_lieu): người trong nhóm gửi thì đồng ý ngay, người giữ chỉ còn bước chia sẻ trên Drive.

Chạy: python van-phong/test_server.py test_b199_quyen_lay_file"""
from khung import *  # noqa: F401,F403
from unittest import mock

import test_b80_xin_tai_lieu as t80

from thienkhu import tai_lieu  # noqa: E402


def dong(chu, ten='Bao gia Tuan Phat.xlsx', loai='Báo giá', khu='drive'):
    return {'id': 1, 'ten': ten, 'loai': loai, 'chu': chu, 'khu': khu, 'sua': 0, 'nhan': '',
            'duong': os.path.join(tai_lieu.LUU_TRU, tai_lieu.DRIVE_GOC, 'Cong-ty', chu or 'Chung-cong-ty', ten)}


class QuyenPhieu(unittest.TestCase):
    """tai_lieu.quyen với móc SEP giả: SepA là sếp, NvD và NvE là nhân viên."""

    def setUp(self):
        for k, v in (('SEP', lambda ban: ban == 'SepA'), ('CHINH', lambda ban: {'NvD-2': 'NvD'}.get(ban, ban)), ('PHAN_QUYEN', lambda: {}),
                     ('CHUNG', None), ('DRIVE_CHUNG', None)):
            self.addCleanup(setattr, tai_lieu, k, getattr(tai_lieu, k))
            setattr(tai_lieu, k, v)

    def test_ban_phu_lay_file_cua_chinh_minh(self):
        self.assertEqual(tai_lieu.quyen('NvD-2', dong('NvD')), 'thang')          # bàn phụ và bàn chính của cùng một người
        self.assertEqual(tai_lieu.quyen('NvD-2', dong('NvE')), 'duyet')

    def test_cach_cu_nhan_vien_phai_xin_sep_lay_thang(self):
        self.assertEqual(tai_lieu.quyen('NvD', dong('NvE')), 'duyet')            # trước B199: file Drive không kín của người khác đưa thẳng
        self.assertEqual(tai_lieu.quyen('NvD', dong('SepA')), 'duyet')           # file của sếp cũng phải xin
        self.assertEqual(tai_lieu.quyen('SepA', dong('NvE')), 'thang')
        self.assertEqual(tai_lieu.quyen('SepA', dong('NvE', 'Bang luong T11.xlsx', 'Bảng lương')), 'thang')   # kể cả giấy tờ nhạy cảm
        self.assertEqual(tai_lieu.quyen('NvD', dong('NvD')), 'thang')            # của chính mình
        self.assertEqual(tai_lieu.quyen('NvD', dong('')), 'thang')               # Drive công ty không thuộc bàn nào: như cũ

    def test_phan_quyen_sep_chua_duoc_giao_van_lay_thang(self):
        tai_lieu.PHAN_QUYEN = lambda: {'DieuHanh': '*', 'NvD': ['Hợp đồng']}
        self.assertEqual(tai_lieu.quyen('SepA', dong('NvE')), 'thang')           # trước B199: 'an' vì bàn sếp không có trong phan_quyen
        self.assertEqual(tai_lieu.quyen('NvD', dong('NvE')), 'an')               # nhân viên: không thấy, xin qua Xin xem
        self.assertEqual(tai_lieu.quyen('NvD', dong('SepA')), 'an')

    def test_kho_mat_giu_nguyen(self):
        self.assertEqual(tai_lieu.quyen('SepA', dict(dong('NvE'), khu='mat')), 'duyet')
        tai_lieu.PHAN_QUYEN = lambda: {'DieuHanh': '*'}
        self.assertEqual(tai_lieu.quyen('SepA', dict(dong('NvE'), khu='mat')), 'an')     # kho mật chỉ người điều hành

    def test_moc_hong_coi_nhu_khong_phai_sep(self):
        def hong(ban):
            raise OSError('so do hong')
        tai_lieu.SEP = hong
        self.assertEqual(tai_lieu.quyen('SepA', dong('NvE')), 'duyet')
        tai_lieu.SEP = None
        self.assertEqual(tai_lieu.quyen('SepA', dong('NvE')), 'duyet')


class PhieuThat(unittest.TestCase):
    """xu_ly trên sổ mục lục thật (cách cũ, chưa đặt phan_quyen): NvD xin báo giá trong thư mục Drive của NvE."""

    def setUp(self):
        for k, v in (('SEP', lambda ban: ban == 'SepA'), ('CHINH', None), ('PHAN_QUYEN', lambda: {}), ('CHUNG', None), ('DRIVE_CHUNG', None)):
            self.addCleanup(setattr, tai_lieu, k, getattr(tai_lieu, k))
            setattr(tai_lieu, k, v)
        self.kho = tempfile.mkdtemp(prefix='b199-', dir=TMP)
        self.db = os.path.join(self.kho, 'so.db')
        for ban in ('NvE', 'NvD', 'SepA'):
            os.makedirs(os.path.join(self.kho, 'Nhan-vien', ban))
        viet(os.path.join(self.kho, tai_lieu.LUU_TRU, tai_lieu.DRIVE_GOC, tai_lieu.DRIVE_SO), json.dumps({'v': 1, 'ghim': {}, 'nguon': [{'dich': 'Cong-ty'}]}))
        viet(os.path.join(self.kho, tai_lieu.LUU_TRU, tai_lieu.DRIVE_GOC, 'Cong-ty', 'NvE', 'BG_TuanPhat_2026-12-01.txt'), 'BÁO GIÁ THU MUA\nThép Tuấn Phát')
        tai_lieu.quet(self.kho, self.db)

    def test_nhan_vien_cho_duyet_sep_nhan_ngay(self):
        tra, cho, giao = tai_lieu.xu_ly(self.kho, self.db, 'NvD', {'hoi': 'BG_TuanPhat_2026-12-01'})
        self.assertEqual((tra['tt'], cho and cho['chu'], giao), ('cho-duyet', 'NvE', None))
        self.assertIn('của NvE nên phải xin', tra['loi'])
        self.assertNotIn('lương', tra['loi'])
        tra, cho, giao = tai_lieu.xu_ly(self.kho, self.db, 'SepA', {'hoi': 'BG_TuanPhat_2026-12-01'})
        self.assertEqual((tra['tt'], cho), ('da-giao', None))
        self.assertTrue(os.path.isfile(os.path.join(self.kho, 'Nhan-vien', 'SepA', tra['file'])))


# Sơ đồ giả như máy thật lúc chủ chốt (22/12 09:39): ngoài sếp còn hai người quyền cao nhất chưa gắn bàn; NvD, NvE là nhân viên
SO_DO_THAT = {'nguoi': [{'ten': 'Người A', 'quyen': 'cao-nhat', 'ban': ['SepA', 'SepA-2']},
                        {'ten': 'Người B', 'quyen': 'cao-nhat', 'ban': []}, {'ten': 'Người C', 'quyen': 'cao-nhat', 'ban': []},
                        {'ten': 'Người D', 'quyen': 'thuong', 'ban': ['NvD']}, {'ten': 'Người E', 'quyen': 'thuong', 'ban': ['NvE']}]}
NHOM = ['Người A', 'Người B', 'Người C']        # khoá lay_file_khong_xin theo lời chủ: sếp và hai người quyền cao nhất kia


class SepMayChu(unittest.TestCase):
    """Móc SEP máy chủ đặt: khoá lay_file_khong_xin (tên bàn hay họ tên trong sơ đồ), chưa đặt thì người quyền cao nhất; bàn phụ theo bàn chính."""

    def setUp(self):
        self.p = os.path.join(tempfile.mkdtemp(prefix='b199-sd-', dir=TMP), 'so-do-nguoi.json')
        self.conf = {}
        for x in (mock.patch.object(mc.giao_nguoi, 'GN_SO_DO', self.p), mock.patch.object(mc.tai_lieu, 'load_conf', lambda *a, **k: self.conf),
                  mock.patch.object(mc.ban, 'cung_nguoi', lambda: {'SepA-3': 'SepA'}), mock.patch.dict(mc.tai_lieu._SEP)):
            x.start()
            self.addCleanup(x.stop)

    def nhom(self, *ban):
        mc.tai_lieu._SEP['luc'] = 0
        return [b for b in ban if mc.tai_lieu.tl_sep(b)]

    def viet_so_do(self, b=None, c=None):
        sd = json.loads(json.dumps(SO_DO_THAT))
        sd['nguoi'][1]['ban'], sd['nguoi'][2]['ban'] = b or [], c or []
        viet(self.p, json.dumps(sd, ensure_ascii=False))

    def test_chua_co_so_do_khong_tao_tep(self):
        self.assertEqual(self.nhom('SepA'), [])
        self.assertFalse(os.path.exists(self.p))         # giao_nguoi.so_do() chép sơ đồ mẫu vào kho; xét quyền thì không

    def test_chua_dat_khoa_theo_so_do(self):
        self.viet_so_do(['QlB'])
        self.assertIs(tai_lieu.SEP, mc.tai_lieu.tl_sep)
        self.assertEqual(self.nhom('SepA', 'SepA-2', 'SepA-3', 'QlB', 'NvD', 'NvE', ''), ['SepA', 'SepA-2', 'SepA-3', 'QlB'])
        self.assertEqual((tai_lieu.CHINH('SepA-3'), tai_lieu.CHINH('NvD')), ('SepA', 'NvD'))

    def test_hai_nguoi_cao_nhat_theo_ho_ten_ke_ca_ban_gan_sau(self):
        self.conf = {'lay_file_khong_xin': NHOM}
        self.viet_so_do()
        self.assertEqual(self.nhom('SepA', 'SepA-2', 'SepA-3', 'NvD', 'NvE'), ['SepA', 'SepA-2', 'SepA-3'])
        self.viet_so_do(['QlB'], ['QlC-VP'])          # người điều hành gắn bàn cho B, C trong sơ đồ: tự vào nhóm
        self.assertEqual(self.nhom('QlB', 'QlC-VP', 'NvD', 'NvE'), ['QlB', 'QlC-VP'])

    def test_theo_ten_ban_rong_sai_dang(self):
        self.viet_so_do()
        self.conf = {'lay_file_khong_xin': ['SepA', 'QlB', 'QlC']}
        self.assertEqual(self.nhom('SepA', 'SepA-2', 'QlB', 'QlC', 'NvD'), ['SepA', 'QlB', 'QlC'])   # theo tên bàn: chỉ đúng bàn đã ghi
        self.conf = {'lay_file_khong_xin': []}
        self.assertEqual(self.nhom('SepA', 'SepA-2', 'QlB'), [])                            # danh sách rỗng: ai cũng phải xin
        self.conf = {'lay_file_khong_xin': 'QlB'}
        self.assertEqual(self.nhom('QlB', 'SepA'), ['SepA'])                                # sai dạng: như chưa đặt

    def test_quyen_that_nhom_lay_thang_nhan_vien_phai_xin(self):
        self.conf = {'lay_file_khong_xin': ['Người A', 'QlB', 'QlC']}
        self.viet_so_do()
        mc.tai_lieu._SEP['luc'] = 0
        for k, v in (('PHAN_QUYEN', lambda: {}), ('CHUNG', None), ('DRIVE_CHUNG', None)):
            self.addCleanup(setattr, tai_lieu, k, getattr(tai_lieu, k))
            setattr(tai_lieu, k, v)
        for ai in ('QlB', 'QlC', 'SepA'):
            self.assertEqual(tai_lieu.quyen(ai, dong('NvE')), 'thang', ai)                  # không cần xin
            self.assertEqual(tai_lieu.quyen(ai, dong('NvD', 'Bang luong T11.xlsx', 'Bảng lương')), 'thang', ai)
        for chu in ('QlB', 'QlC', 'SepA', 'NvE'):
            self.assertEqual(tai_lieu.quyen('NvD', dong(chu)), 'duyet', chu)                # nhân viên lấy file của nhóm hay nhân viên khác: phải xin
        self.assertEqual(tai_lieu.quyen('QlB', dong('QlC')), 'thang')

    def test_so_do_hong_khong_doc_lai_moi_dong(self):
        doc = mock.Mock(side_effect=ValueError('hong'))
        with mock.patch.object(mc.tai_lieu.gat, 'doc_json', doc), mock.patch.dict(mc.tai_lieu._SEP, luc=0, ban=frozenset(), cn={}), \
                mock.patch.object(mc.tai_lieu, 'logerr') as ghi:
            self.assertEqual([mc.tai_lieu.tl_sep(b) for b in ('SepA', 'NvD', 'QlB')], [False] * 3)
            self.assertEqual((doc.call_count, ghi.call_count), (1, 1))


# Xin xem (B80) qua kênh thật trên sơ đồ mẫu của B65 có sẵn trong repo: tra bàn theo quyền, không ghi tên người vào tệp này
_SD80 = t80.t65.so_do()
CAO_NHAT = [(p['ban'][0], p['ten']) for p in _SD80['nguoi'] if p['quyen'] == 'cao-nhat' and p['ban']]
GIU = t80.CONG_NO['chu']
NHAN_VIEN = next(p['ban'][0] for p in _SD80['nguoi'] if p['quyen'] != 'cao-nhat' and p['ban'] and GIU not in p['ban'])


class SepXinXem(unittest.TestCase):
    """Người trong nhóm xin thì đồng ý ngay; nhân viên vẫn chờ duyệt. Mượn khung của B80, không chạy lại bài của nó."""
    k, xin = t80.XinQuaKenh.k, t80.XinQuaKenh.xin

    def setUp(self):
        t80.XinQuaKenh.setUp(self)
        self.conf = {'lay_file_khong_xin': [t for _b, t in CAO_NHAT]}
        for x in (mock.patch.object(mc.tai_lieu, 'load_conf', lambda *a, **k: self.conf), mock.patch.dict(mc.tai_lieu._SEP, luc=0)):
            x.start()
            self.addCleanup(x.stop)

    def test_ca_nhom_xin_la_dong_y_ngay(self):
        self.assertGreaterEqual(len(CAO_NHAT), 3)
        for ban, ten in CAO_NHAT:
            r = self.xin(ban)
            self.assertEqual((r['tt'], r['gop']), ('dong-y', False), ban)
            v = mc.xin_tai_lieu._doc()['yc'][r['ma']]
            self.assertEqual((v['ai'], v['han'] > self.now), (ten, True))
            self.assertIn(r['ma'], [x['ma'] for x in self.k(GIU, 'xin_ds')['can_chia']])     # người giữ thấy ngay việc chia sẻ
            self.assertEqual(self.xin(ban)['gop'], True)                                    # xin lại: gộp vào lần đã đồng ý

    def test_nhan_vien_van_phai_xin(self):
        r = self.xin(NHAN_VIEN)
        self.assertEqual(r['tt'], 'cho')
        self.assertEqual(self.k(GIU, 'xin_ds')['can_chia'], [])

    def test_bo_mot_nguoi_khoi_danh_sach_thi_nguoi_do_phai_xin(self):
        self.conf = {'lay_file_khong_xin': [t for _b, t in CAO_NHAT[:-1]]}
        self.assertEqual(self.xin(CAO_NHAT[-1][0])['tt'], 'cho')
        self.assertEqual(self.xin(CAO_NHAT[0][0])['tt'], 'dong-y')
