# -*- coding: utf-8 -*-
"""B80: bộ phận và xin xem tài liệu của người khác. Quy tắc thuần (thienkhu/bo_phan.py), rồi qua tin kênh thật của máy chủ
(may_chu/xin_tai_lieu.kenh), rồi qua hộp thư khi không có kênh bàn (Bàn Việc tram/xin_tai_lieu.py ghi phiếu, máy chủ trả xin-tl.json).

Sơ đồ mẫu B65: Nhân viên A, Nhân viên B, Nhân viên C quyền cao nhất (Ban giám đốc); Nhân viên D, Nhân viên E làm hoá đơn, công nợ nên thuộc Kế toán;
Nhân viên F chưa thuộc bộ phận nào; Kinh doanh và Hành chính chưa có ai."""
from khung import *  # noqa: F401,F403
from unittest import mock

import test_b65_giao_viec as t65
from test_b65_giao_viec import T0

from thienkhu import bo_phan as bp, giao_nguoi as gn, hop_thu, phien_ban, tai_lieu  # noqa: E402
import xin_tai_lieu as tram_xin  # noqa: E402  (tram/, khung.py đã thêm vào sys.path)

CONG_NO = {'ten': 'Cong no Tuan Phat T11.xlsx', 'loai': 'Công nợ', 'chu': 'NhanvienE', 'khu': 'drive', 'duong': r'C:\Kho\Nhan-vien\NhanvienE\Drive\Cong no Tuan Phat T11.xlsx'}
HOP_DONG = {'ten': 'Hop dong Tuan Phat.docx', 'loai': 'Hợp đồng', 'chu': 'NhanvienE', 'khu': 'drive', 'duong': r'C:\Kho\Nhan-vien\NhanvienE\Drive\Hop dong Tuan Phat.docx'}
TEP = {CONG_NO['duong']: 'DriveCongNo0001', HOP_DONG['duong']: 'DriveHopDong001'}


def yc(**k):
    v = {'ma': 'xn-1', 'tu': 'NhanvienF', 'nguoi': 'Nhân viên F', 'tep': 'DriveCongNo0001', 'ten': CONG_NO['ten'], 'bp': 'ke-toan', 'chu': 'NhanvienE',
         'giu': 'Nhân viên E', 'an': True, 'ly': 'đối chiếu công nợ', 'luc': int(T0), 'tt': 'cho'}
    v.update(k)
    return v


class XinQuy(unittest.TestCase):
    def setUp(self):
        self.sd, self.cf = t65.so_do(), bp.doc(None)

    def test_bo_phan_mac_dinh_suy_tu_so_do(self):
        tv, chua = bp.thanh_vien(self.cf, self.sd)
        self.assertEqual(tv['ke-toan'], ['Nhân viên D', 'Nhân viên E'])
        self.assertEqual(tv['giam-doc'], ['Nhân viên A', 'Nhân viên B', 'Nhân viên C'])
        self.assertEqual((tv['kinh-doanh'], tv['hanh-chinh'], chua), ([], [], ['Nhân viên F']))
        self.assertEqual(bp.bp_ho_so(self.cf, self.sd, CONG_NO), 'ke-toan')
        self.assertEqual(bp.bp_ho_so(self.cf, self.sd, HOP_DONG), 'kinh-doanh')
        self.assertEqual(bp.bp_ho_so(self.cf, self.sd, dict(HOP_DONG, loai='')), 'ke-toan')       # loại chưa rõ: theo bàn giữ

    def test_bo_phan_khac_khong_thay_ten_tai_lieu_kin(self):
        for ban, thay in (('NhanvienF', False), ('Nhân viên D', True), ('Admin', True), ('NhanvienC', True)):
            self.assertEqual(bp.thay_ten(self.cf, self.sd, ban, CONG_NO, 'ke-toan'), thay, ban)
        self.assertTrue(bp.thay_ten(self.cf, self.sd, 'NhanvienF', HOP_DONG, 'kinh-doanh'))                # hợp đồng không kín
        for d in (dict(HOP_DONG, loai='Bảng lương'), dict(HOP_DONG, ten='mat khau ngan hang.txt'), dict(HOP_DONG, khu='mat')):
            self.assertFalse(bp.thay_ten(self.cf, self.sd, 'NhanvienF', d, bp.bp_ho_so(self.cf, self.sd, d)), d)

    def test_chi_thanh_vien_hay_sep_duyet_nguoi_xin_khong_tu_duyet(self):
        self.assertFalse(bp.duoc_duyet(self.cf, self.sd, 'NhanvienF', 'ke-toan', 'Nhân viên D'))                   # người ngoài
        self.assertTrue(bp.duoc_duyet(self.cf, self.sd, 'NhanvienE', 'ke-toan', 'Nhân viên F'))
        for b in ('ke-toan', 'kinh-doanh', 'hanh-chinh', 'giam-doc', ''):
            self.assertTrue(bp.duoc_duyet(self.cf, self.sd, 'Admin', b, 'Nhân viên F'), b)                    # sếp duyệt mọi bộ phận
        self.assertFalse(bp.duoc_duyet(self.cf, self.sd, 'NhanvienE', 'ke-toan', 'Nhân viên E'))              # không tự duyệt
        self.assertFalse(bp.duoc_duyet(self.cf, self.sd, 'NhanvienB', 'ke-toan', 'Nhân viên B'))
        self.assertEqual(bp.nguoi_duyet(self.cf, self.sd, 'ke-toan', 'Nhân viên D'), ['Nhân viên E', 'Nhân viên A', 'Nhân viên B', 'Nhân viên C'])
        self.assertEqual(bp.nguoi_duyet(self.cf, self.sd, 'kinh-doanh', 'Nhân viên F'), ['Nhân viên A', 'Nhân viên B', 'Nhân viên C'])  # trống: chỉ sếp

    def test_gan_lai_co_hieu_luc_ngay(self):
        cf, msg = bp.sua(self.cf, self.sd, 'bp_gan', 'NhanvienF = ke toan')
        self.assertIn('Kế toán', msg)
        self.assertTrue(bp.thay_ten(cf, self.sd, 'NhanvienF', CONG_NO, 'ke-toan'))
        self.assertTrue(bp.duoc_duyet(cf, self.sd, 'NhanvienF', 'ke-toan', 'Nhân viên D'))
        cf, _ = bp.sua(cf, self.sd, 'bp_gan', 'Nhân viên E = Kinh doanh')
        self.assertFalse(bp.duoc_duyet(cf, self.sd, 'NhanvienE', 'ke-toan', 'Nhân viên F'))
        cf, _ = bp.sua(cf, self.sd, 'bp_gan', 'Nhân viên F =')                                               # bỏ gán tay
        self.assertFalse(bp.duoc_duyet(cf, self.sd, 'NhanvienF', 'ke-toan', 'Nhân viên D'))
        cf, _ = bp.sua(cf, self.sd, 'bp_loai', 'Cong no = Ban giam doc')
        self.assertEqual(bp.bp_ho_so(cf, self.sd, CONG_NO), 'giam-doc')
        self.assertEqual(bp.sua(cf, self.sd, 'bp_gan', 'Người lạ = Kế toán')[0], None)
        self.assertEqual(bp.sua(cf, self.sd, 'bp_them', 'giam-doc:')[0], None)
        cf, _ = bp.sua(cf, self.sd, 'bp_them', 'kho-bai: Kho bãi')
        self.assertEqual(cf['bo_phan'][-2]['ma'], 'kho-bai')
        self.assertEqual(bp.doc(json.loads(json.dumps(cf)))['bo_phan'], cf['bo_phan'])

    def test_gop_trung_va_het_han(self):
        so = bp.so_moi()
        so['yc']['xn-1'] = yc()
        self.assertEqual(bp.trung(so, 'cường', 'DriveCongNo0001', T0)['ma'], 'xn-1')
        self.assertIsNone(bp.trung(so, 'Nhân viên D', 'DriveCongNo0001', T0))
        v, loi = bp.bam(so, self.cf, self.sd, 'NhanvienE', 'xn-1', 'dong-y', '', T0)
        self.assertEqual((loi, v['tt'], v['ai'], v['han']), ('', 'dong-y', 'Nhân viên E', int(T0) + bp.HAN))
        self.assertIsNotNone(bp.trung(so, 'Nhân viên F', 'DriveCongNo0001', T0 + 60))
        self.assertEqual(bp.het_han(so, T0 + bp.HAN - 1), [])
        self.assertEqual([x['ma'] for x in bp.het_han(so, T0 + bp.HAN)], ['xn-1'])
        self.assertIsNone(bp.trung(so, 'Nhân viên F', 'DriveCongNo0001', T0 + bp.HAN))                      # hết hạn: xin lại là yêu cầu mới

    def test_bam_nguoi_ngoai_bi_chan_nguoi_sau_thay_ket_qua(self):
        so = bp.so_moi()
        so['yc']['xn-1'] = yc()
        v, loi = bp.bam(so, self.cf, self.sd, 'Nhân viên D', 'xn-1', 'tu-choi', 'ok', T0)
        self.assertIn('lý do', loi)
        _, loi = bp.bam(so, self.cf, self.sd, 'NhanvienF', 'xn-1', 'dong-y', '', T0)
        self.assertEqual(loi, 'Chỉ người thuộc bộ phận Kế toán hay sếp mới duyệt được yêu cầu này.')
        v, loi = bp.bam(so, self.cf, self.sd, 'Nhân viên D', 'xn-1', 'tu-choi', 'chưa cần xem', T0)
        self.assertEqual((loi, v['tt'], v['ly_tc']), ('', 'tu-choi', 'chưa cần xem'))
        _, loi = bp.bam(so, self.cf, self.sd, 'Admin', 'xn-1', 'dong-y', '', T0)
        self.assertEqual(loi, 'Đã được Nhân viên D từ chối.')
        _, loi = bp.bam(so, self.cf, self.sd, 'NhanvienF', 'xn-1', 'huy', '', T0)
        self.assertIn('đã được xét', loi)
        so['yc']['xn-2'] = yc(ma='xn-2')
        _, loi = bp.bam(so, self.cf, self.sd, 'Nhân viên D', 'xn-2', 'huy', '', T0)
        self.assertEqual(loi, 'Chỉ người xin mới huỷ được yêu cầu.')
        bp.bam(so, self.cf, self.sd, 'NhanvienB', 'xn-2', 'dong-y', '', T0)
        _, loi = bp.bam(so, self.cf, self.sd, 'Nhân viên D', 'xn-2', 'da-chia', '', T0)
        self.assertIn('Chỉ người giữ', loi)
        v, loi = bp.bam(so, self.cf, self.sd, 'NhanvienE', 'xn-2', 'da-chia', '', T0)
        self.assertEqual((loi, v['chia']), ('', int(T0)))


class XinQuaKenh(unittest.TestCase):
    """Tin xin_* qua kenh() thật của máy chủ; sổ mục lục và bảng mã Drive giả: Nhân viên E giữ một tệp công nợ và một hợp đồng."""

    def setUp(self):
        t65.QuaKenh.setUp(self)
        t65.QuaKenh.dien_ban(self)
        self.d = tempfile.mkdtemp(prefix='b80-', dir=TMP)
        g = mc.xin_tai_lieu
        sop = {'tep': {m: {'ban': [{'o': [{'kho': p}]}]} for p, m in TEP.items()}}
        dong = {p: dict(x, id=i) for i, (p, x) in enumerate(((CONG_NO['duong'], CONG_NO), (HOP_DONG['duong'], HOP_DONG)))}

        def tim(db, q, n, khu='drive', ket=None):
            k = gn._kd(q)
            return [x for x in dong.values() if any(w in gn._kd(x['ten']) for w in k.split())], None
        for x in (mock.patch.object(g, 'XL_CF', os.path.join(self.d, 'bo-phan.json')), mock.patch.object(g, 'XL_SO', os.path.join(self.d, 'xin.json')),
                  mock.patch.object(g, 'XL_HOP_SO', os.path.join(self.d, 'xin-hop.json')), mock.patch.object(g, 'XL', g.xl_moi()),
                  mock.patch.object(tai_lieu, 'tim', side_effect=tim), mock.patch.object(tai_lieu, 'lay_duong', side_effect=lambda db, p: dong.get(p)),
                  mock.patch.object(phien_ban, 'doc', return_value=sop),
                  mock.patch.object(phien_ban, 'theo_kho', return_value={os.path.normcase(p): m for p, m in TEP.items()}),
                  mock.patch.object(g, 'gmail_cua', side_effect=lambda ban: ban.lower() + '@gmail.com')):
            x.start()
            self.addCleanup(x.stop)
        self.now = T0

    def k(self, ban, loai, /, **d):
        self.now += 1
        return mc.xin_tai_lieu.kenh(ban, loai, d, self.now)

    def xin(self, ban, ten='cong no', ly='đối chiếu cuối tháng'):
        r = self.k(ban, 'xin_tim', q=ten)
        return self.k(ban, 'xin_gui', k=r['kq'][0]['k'], ly=ly)

    def test_tim_khong_lo_ten_kin_cho_bo_phan_khac(self):
        r = self.k('NhanvienF', 'xin_tim', q='tuan phat')
        a = {x['bp']: x for x in r['kq']}
        self.assertEqual(set(a), {'ke-toan', 'kinh-doanh'})
        self.assertTrue(a['ke-toan']['an'])
        self.assertNotIn('Cong no', json.dumps(r, ensure_ascii=False))
        self.assertFalse({'ten', 'giu', 'loai'} & set(a['ke-toan']))
        self.assertEqual((a['kinh-doanh']['ten'], a['kinh-doanh']['giu']), (HOP_DONG['ten'], 'Nhân viên E'))
        self.assertEqual(a['kinh-doanh']['duyet'], ['Nhân viên A', 'Nhân viên B', 'Nhân viên C'])         # bộ phận trống: chỉ sếp
        self.assertNotIn('Drive', json.dumps(r))                                                          # không mã Drive, không đường dẫn
        self.assertEqual(self.k('NhanvienE', 'xin_tim', q='tuan phat')['kq'], [])                              # của chính mình: không hiện
        r = self.k('NhanvienD', 'xin_tim', q='cong no')
        self.assertEqual(r['kq'][0]['ten'], CONG_NO['ten'])                                               # cùng bộ phận thấy tên
        self.assertEqual(self.k('NhanvienF', 'xin_tim', q='cong no', bp='kinh-doanh')['kq'], [])              # lọc bộ phận
        r = self.xin('NhanvienF')
        self.assertNotIn('Cong no', json.dumps(r['cua_toi'], ensure_ascii=False))                         # chưa duyệt: vẫn chưa thấy tên
        self.assertFalse(any('Cong no' in e['text'] for e in list(mc.nen.events)))                        # luồng sự kiện không có tên tài liệu
        self.k('NhanvienD', 'xin_bam', ma=r['ma'], q='dong-y')
        x = self.k('NhanvienF', 'xin_ds')['cua_toi'][0]
        self.assertEqual((x['tt'], x['ten'], x['tep']), ('dong-y', CONG_NO['ten'], 'DriveCongNo0001'))    # đồng ý rồi mới có tên và mã Drive

    def test_xin_trung_gop_mot(self):
        a = self.xin('NhanvienF')
        b = self.xin('NhanvienF', ly='xin lại lần nữa')
        self.assertEqual((a['gop'], b['gop'], a['ma']), (False, True, b['ma']))
        self.assertEqual(len(mc.xin_tai_lieu._doc()['yc']), 1)
        self.assertEqual(len(self.k('Admin', 'xin_ds')['can_duyet']), 1)
        self.assertIn('của bạn', self.k('NhanvienE', 'xin_gui', k=mc.xin_tai_lieu._khoa('DriveCongNo0001'), ly='xem lại')['error'])
        self.assertIn('lý do', self.k('NhanvienD', 'xin_gui', k=mc.xin_tai_lieu._khoa('DriveCongNo0001'), ly='x')['error'])
        self.assertTrue(self.k('NhanvienD', 'xin_gui', k='khong-co', ly='xem lại')['tu_choi'])

    def test_gui_ca_bo_phan_va_sep_nguoi_ngoai_bi_chan(self):
        ma = self.xin('NhanvienF')['ma']
        for ban, thay in (('Nhân viên D', True), ('NhanvienE', True), ('Admin', True), ('NhanvienB', True), ('NhanvienC', True), ('NhanvienF', False)):
            self.assertEqual(any(x['ma'] == ma for x in self.k(ban, 'xin_ds')['can_duyet']), thay, ban)
        r = self.k('NhanvienF', 'xin_bam', ma=ma, q='dong-y')
        self.assertTrue(r['tu_choi'])
        self.assertIn('Kế toán hay sếp', r['error'])
        ma2 = self.xin('NhanvienD', 'hop dong')['ma']                                                            # bộ phận Kinh doanh trống
        self.assertFalse(any(x['ma'] == ma2 for x in self.k('NhanvienE', 'xin_ds')['can_duyet']))
        self.assertEqual(self.k('NhanvienC', 'xin_bam', ma=ma2, q='dong-y')['tt'], 'dong-y')                    # sếp duyệt bộ phận nào cũng được
        self.assertTrue(self.k('NhanvienD', 'xin_bam', ma=ma, q='huy')['tu_choi'])                               # không phải người xin

    def test_hai_nguoi_bam_cung_luc_mot_ket_qua(self):
        ma = self.xin('NhanvienF')['ma']
        cua, kq = threading.Barrier(2), {}

        def bam(ban, q):
            cua.wait()
            kq[ban] = mc.xin_tai_lieu.kenh(ban, 'xin_bam', {'ma': ma, 'q': q, 'ly': 'chưa cần xem'}, T0 + 10)
        ts = [threading.Thread(target=bam, args=a) for a in (('Nhân viên D', 'dong-y'), ('Admin', 'tu-choi'))]
        for t in ts:
            t.start()
        for t in ts:
            t.join(10)
        thang = [b for b, r in kq.items() if 'error' not in r]
        self.assertEqual(len(thang), 1)
        thua = ({'Nhân viên D', 'Admin'} - set(thang)).pop()
        v = mc.xin_tai_lieu._doc()['yc'][ma]
        self.assertEqual(kq[thua]['error'], 'Đã được %s %s.' % (v['ai'], 'đồng ý' if v['tt'] == 'dong-y' else 'từ chối'))

    def test_dong_y_nguoi_giu_chia_roi_het_han_nhac_go(self):
        ma = self.xin('NhanvienF')['ma']
        self.assertEqual(self.k('NhanvienE', 'xin_ds')['can_chia'], [])
        self.k('Admin', 'xin_bam', ma=ma, q='dong-y')
        c = self.k('NhanvienE', 'xin_ds')['can_chia']
        self.assertEqual([(x['ma'], x['tep'], x['gmail']) for x in c], [(ma, 'DriveCongNo0001', 'cuong@gmail.com')])
        self.assertEqual(self.k('NhanvienD', 'xin_ds')['can_chia'], [])                                         # chỉ người giữ
        self.k('NhanvienE', 'xin_bam', ma=ma, q='da-chia')
        self.assertEqual(self.k('NhanvienE', 'xin_ds')['can_chia'], [])
        with mock.patch.object(mc.sep_day, '_cac_ban', return_value=[]):
            mc.xin_tai_lieu.xl_tick(self.now + bp.HAN + 5)
        self.assertEqual(self.k('NhanvienF', 'xin_ds')['cua_toi'][0]['tt'], 'het-han')
        self.assertEqual([x['ma'] for x in self.k('NhanvienE', 'xin_ds')['can_go']], [ma])                    # máy chủ không tự gỡ, chỉ nhắc
        self.k('NhanvienE', 'xin_bam', ma=ma, q='da-go')
        self.assertEqual(self.k('NhanvienE', 'xin_ds')['can_go'], [])
        nk = self.k('Admin', 'xin_ds')['nhat_ky']                                                          # sếp thấy nhật ký
        self.assertEqual((nk[0]['nguoi'], nk[0]['ai']), ('Nhân viên F', 'Nhân viên A'))
        self.assertNotIn('nhat_ky', self.k('NhanvienD', 'xin_ds'))

    def test_gan_lai_qua_phong_giao_viec(self):
        ma = self.xin('NhanvienD', 'hop dong')['ma']
        self.assertFalse(any(x['ma'] == ma for x in self.k('NhanvienF', 'xin_ds')['can_duyet']))
        self.assertEqual(mc.giao_nguoi.sua('bp_gan', 'Nhân viên F = Kinh doanh')['hoi_ngay'], True)
        self.assertTrue(any(x['ma'] == ma for x in self.k('NhanvienF', 'xin_ds')['can_duyet']))                # có hiệu lực ngay
        self.assertEqual(self.k('NhanvienF', 'xin_bam', ma=ma, q='dong-y')['tt'], 'dong-y')
        tt = mc.giao_nguoi.tinh_trang()
        self.assertEqual(tt['xin']['trong'], ['Hành chính - Nhân sự'])
        ph = next(p for p in mc.phong.PHONG if p.ma == 'giao-viec')
        de_y = {x['ma'] for x in ph.can_de_y(tt, 0)}
        self.assertIn('bo-phan-trong', de_y)
        self.assertNotIn('bo-phan-chua-gan', de_y)
        self.assertNotIn('Hop dong', json.dumps(tt['xin'], ensure_ascii=False))                          # trang điều hành không có tên tài liệu


class XinQuaHopThu(XinQuaKenh):
    """Không có kênh bàn: Bàn Việc ghi phiếu vào _hop-thu\\xin-tl-gui, máy chủ xét rồi đẩy _hop-thu\\xin-tl.json; bàn đọc câu trả lời."""

    def setUp(self):
        super().setUp()
        self.kho = tempfile.mkdtemp(prefix='b80-hop-', dir=TMP)
        for b in t65.CAC_BAN:
            os.makedirs(os.path.join(self.kho, 'Nhan-vien', b, hop_thu.TEN))
        for x in (mock.patch.object(mc.giao_hop, 'KHO', self.kho), mock.patch.object(mc.giao_hop, 'GH_GHI', {}),
                  mock.patch.object(mc.sep_day, '_cac_ban', return_value=list(t65.CAC_BAN))):
            x.start()
            self.addCleanup(x.stop)
        self.bv = {}

    def ban(self, b):
        if b not in self.bv:
            self.bv[b] = tram_xin.XinTaiLieu(os.path.join(self.kho, 'Nhan-vien', b), gui=None, gio=lambda: self.now, mo=mock.Mock(), chep=mock.Mock(return_value=True))
        return self.bv[b]

    def vong(self):
        self.now += 20
        mc.xin_tai_lieu.xl_tick(self.now)
        for x in self.bv.values():
            x.nap_hop()

    def test_moi_duong_qua_hop_thu(self):
        cuong, lan, minh = self.ban('NhanvienF'), self.ban('NhanvienD'), self.ban('NhanvienE')
        r = cuong.hoi('tim', {'q': 'cong no'})
        self.assertIn('phieu', r)
        self.vong()
        kq = cuong.xem()['tra'][r['phieu']]['kq']
        self.assertEqual(cuong.xem()['cho'], [])                                                          # phiếu đã trả lời thì bàn bỏ
        self.assertTrue(kq[0]['an'])
        r = cuong.hoi('gui', {'k': kq[0]['k'], 'ly': 'đối chiếu cuối tháng'})
        r2 = cuong.hoi('gui', {'k': kq[0]['k'], 'ly': 'gửi lại'})
        self.vong()
        a, b = cuong.xem()['tra'][r['phieu']], cuong.xem()['tra'][r2['phieu']]
        self.assertEqual((a['gop'], b['gop'], a['ma']), (False, True, b['ma']))
        ma = a['ma']
        self.vong()
        self.assertEqual([x['ma'] for x in lan.xem()['ds']['can_duyet']], [ma])
        self.assertEqual(cuong.tom()['cua'], [[ma, 'cho']])
        self.assertEqual((lan.tom()['duyet'], cuong.tom()['duyet']), (1, 0))                              # B156: chấm đỏ chỉ ở người duyệt
        r = cuong.hoi('bam', {'ma': ma, 'q': 'dong-y'})                                                    # người xin tự duyệt: máy chủ chặn
        self.vong()
        self.assertIn('error', cuong.xem()['tra'][r['phieu']])
        lan.hoi('bam', {'ma': ma, 'q': 'dong-y'})
        self.vong()
        self.vong()
        self.assertEqual(cuong.xem()['ds']['cua_toi'][0]['tt'], 'dong-y')
        self.assertEqual(lan.tom()['duyet'], 0)                                                           # duyệt xong thì chấm đỏ tắt
        self.assertEqual(minh.tom()['chia'], 1)
        r = minh.hoi('chep', {'ma': ma})
        self.assertEqual((r['gmail'], r['da_chep']), ('cuong@gmail.com', True))
        minh.hoi('mo', {'ma': ma})
        minh.mo.assert_called_once_with('https://drive.google.com/file/d/DriveCongNo0001/view')
        cuong.hoi('mo', {'ma': ma})
        cuong.mo.assert_called_once_with('https://drive.google.com/file/d/DriveCongNo0001/view')
        self.assertIn('error', lan.hoi('mo', {'ma': ma}))                                                   # không phải người giữ hay người xin
        self.assertIn('error', cuong.hoi('chep', {'ma': ma}))                                               # người xin không chép Gmail
        p = os.path.join(self.kho, 'Nhan-vien', 'NhanvienF', hop_thu.TEN, 'xin-tl.json')
        with open(p, encoding='utf-8') as f:
            self.assertEqual(set(json.load(f)), {'v', 'ds', 'tra', 'luc'})

    def test_phieu_hong_va_cu_bi_tu_choi(self):
        d = os.path.join(self.kho, 'Nhan-vien', 'NhanvienD', hop_thu.TEN, 'xin-tl-gui')
        os.makedirs(d)
        ms = int(self.now * 1000)
        for i, nd in enumerate(('{', json.dumps({'v': 1, 'loai': 'xin_gui', 'd': {}, 'luc': int(self.now) - 3 * 86400}),
                                json.dumps({'v': 1, 'loai': 'tin_gui', 'd': {}, 'luc': int(self.now)}))):
            with open(os.path.join(d, '%013d-a%d.json' % (ms + i, i)), 'w', encoding='utf-8') as f:
                f.write(nd)
        self.ban('NhanvienD')
        self.vong()
        tra = self.bv['NhanvienD'].xem()['tra']
        self.assertEqual(len(tra), 3)
        self.assertTrue(all('error' in v for v in tra.values()))
        self.assertEqual(mc.xin_tai_lieu._doc()['yc'], {})


if __name__ == '__main__':
    unittest.main()
