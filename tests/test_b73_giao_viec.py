# -*- coding: utf-8 -*-
"""B73: màn Giao việc nói rõ giao cho ai. Máy chủ kể cho người giao từng người nhận được việc (máy đang mở hay tắt, chưa có Bàn Việc, mảng
phụ trách, loại việc làm được) và ghi dấu "đã xem" khi Bàn Việc của người nhận bày việc lên màn Việc của tôi (lệnh `thay` của giao_bam,
GIAO-THUC mục 23). Dấu đi im lặng: không vào lịch sử việc, không dòng báo, không dòng nhật ký. Giao cho người chưa có Bàn Việc thì câu trả
lời nói rõ việc phải chờ."""
from khung import *  # noqa: F401,F403
from unittest import mock

from thienkhu import giao_nguoi as gn
import test_b65_giao_viec as b65
from test_b65_giao_viec import T0
import test_b71_moi_mang as b71

sys.path.insert(0, os.path.join(GOC, 'tram'))
import giao_viec  # noqa: E402


class DaXem(b65.Nen):
    """Lệnh `thay`: người được giao đã thấy việc trên màn của họ."""

    def thay(self, ban, ma):
        return gn.tra_loi(self.so, self.sd, ban, {}, ma, 'thay', {}, self.now)

    def test_nguoi_nhan_thay_thi_nguoi_giao_biet(self):
        ma = self.g(den='NhanvienD')
        self.assertEqual(self.dg('Nhân viên A', ma)['thay'], {})
        self.now += 300
        v, loi, doi = self.thay('NhanvienD', ma)
        self.assertEqual((loi, doi), ('', True))
        self.assertEqual(self.dg('Nhân viên A', ma)['thay'], {'NhanvienD': T0 + 300})
        self.assertEqual(self.so['viec'][ma]['tt'], 'cho')                          # xem chưa phải là nhận

    def test_lan_hai_khong_doi_va_khong_vao_lich_su(self):
        ma = self.g(den='NhanvienD')
        lich = list(self.so['viec'][ma]['lich'])
        self.thay('NhanvienD', ma)
        self.now += 600
        v, loi, doi = self.thay('NhanvienD', ma)
        self.assertEqual((loi, doi, v['thay']), ('', False, {'NhanvienD': T0}))
        self.assertEqual(self.so['viec'][ma]['lich'], lich)

    def test_nguoi_khong_duoc_giao_khong_ghi_dau(self):
        ma = self.g(den='NhanvienD')
        for ban in ('Admin', 'NhanvienB'):                                              # người giao, và người quyền cao nhìn thấy việc
            v, loi, doi = self.thay(ban, ma)
            self.assertEqual((doi, v['thay']), (False, {}), ban)

    def test_gui_nhieu_nguoi_thi_ghi_tung_nguoi(self):
        ma = self.g(kieu='ai_truoc', ung=['NhanvienD', 'Nhân viên E'])
        self.thay('NhanvienE', ma)
        self.assertEqual(list(self.dg('Nhân viên A', ma)['thay']), ['Nhân viên E'])

    def test_giao_lai_thi_xoa_dau_cua_nguoi_cu(self):
        ma = self.g(den='NhanvienD')
        self.thay('NhanvienD', ma)
        self.b('Admin', ma, 'giao_lai', cho='Nhân viên E')
        self.assertEqual(self.dg('Nhân viên A', ma)['thay'], {})

    def test_viec_ghi_tu_ban_truoc_chua_co_dau(self):
        ma = self.g(den='NhanvienD')
        del self.so['viec'][ma]['thay']                                             # sổ ghi trước khi có dấu
        self.assertEqual(self.dg('Nhân viên A', ma)['thay'], {})
        self.thay('NhanvienD', ma)
        self.assertEqual(list(self.dg('Nhân viên A', ma)['thay']), ['NhanvienD'])


class GiaoChoAiQuaKenh(unittest.TestCase):
    setUp, k, dien_ban = b65.QuaKenh.setUp, b65.QuaKenh.k, b65.QuaKenh.dien_ban

    def test_nguoi_giao_thay_tung_nguoi_nhan_duoc_viec(self):
        """Người quyền cao nhất: mỗi người kèm máy đang mở, mảng phụ trách, loại việc làm được. Người thường không nhận phần đó."""
        self.dien_ban()
        mc.giao_nguoi.sua('sua_nguoi', 'NhanvienD: khách=Thép A')
        mc.giao_nguoi.sua('sua_nguoi', 'Cường: bàn=')                                # Cường chưa có bàn
        with mock.patch.object(mc.nhan_tin, '_dang_mo', return_value=frozenset(['NhanvienD'])):
            r = {p['ten']: p for p in self.k('Admin', 'giao_ds')['nguoi']}
            thuong = self.k('NhanvienD', 'giao_ds')['nguoi']
        self.assertEqual((r['NhanvienD']['co_ban'], r['NhanvienD']['mo'], r['Nhân viên E']['mo'], r['Cường']['co_ban'], r['Cường']['mo']), (True, True, False, False, False))
        self.assertEqual(r['NhanvienD']['phu_trach']['khach'], ['Thép A'])
        sd = mc.giao_nguoi.so_do()
        self.assertEqual(r['NhanvienD']['lam_duoc'], [x['ten'] for x in sd['loai_viec'] if 'NhanvienD' in x['nguoi']])
        self.assertTrue(r['NhanvienD']['lam_duoc'])
        self.assertEqual({k for p in thuong for k in p}, {'ten', 'co_ban', 'vai_tro'})

    def test_dau_da_xem_qua_kenh_khong_len_nhat_ky(self):
        self.dien_ban()
        ma = self.k('Admin', 'giao_gui', noi_dung='soạn hợp đồng xyz', den='NhanvienD')['ma']
        n = len(list(mc.nen.events))
        r = self.k('NhanvienD', 'giao_bam', ma=ma, lenh='thay')
        self.assertNotIn('error', r)
        self.assertEqual(list(self.k('NhanvienA', 'giao_ds')['da_giao'][0]['thay']), ['NhanvienD'])
        self.assertEqual(list(self.k('NhanvienD', 'giao_ds')['cua_toi'][0]['thay']), ['NhanvienD'])      # bàn người nhận biết đã báo, không báo lại
        self.assertEqual(len(list(mc.nen.events)), n)

    def test_giao_cho_nguoi_chua_co_ban_viec_thi_noi_ro_viec_cho(self):
        self.dien_ban()
        mc.giao_nguoi.sua('sua_nguoi', 'Cường: bàn=')
        r = self.k('Admin', 'giao_gui', noi_dung='sửa máy in phòng kế toán', den='Cường')
        self.assertIn('Cường chưa có Bàn Việc', r['msg'])
        self.assertIn('chờ', r['msg'])
        self.assertEqual(mc.giao_nguoi._doc()['viec'][r['ma']]['tt'], 'cho')
        self.assertNotIn('chưa có Bàn Việc', self.k('Admin', 'giao_gui', noi_dung='soạn hợp đồng xyz', den='NhanvienD')['msg'])


class DauDiImLang(unittest.TestCase):
    """Bàn Việc chở lệnh `thay` qua hộp thư như mọi lệnh, nhưng người dùng không bấm gì nên trang không được báo gì."""
    setUp, bv, tick, hop = b71.GiaoQuaHopThu.setUp, b71.GiaoQuaHopThu.bv, b71.GiaoQuaHopThu.tick, b71.GiaoQuaHopThu.hop

    def test_di_hop_thu_khong_dong_bao_nao(self):
        sep, lan = self.bv('Admin'), self.bv('NhanvienD')
        self.tick()
        sep.hoi('giao_gui', {'noi_dung': 'soạn hợp đồng xyz', 'den': 'NhanvienD'})
        self.tick()
        ma = sep.xem()['ds']['da_giao'][0]['ma']
        self.assertTrue(lan.hoi('giao_bam', {'ma': ma, 'lenh': 'thay'})['cho_gui'])
        self.assertEqual(lan.xem()['cho_gui'], [])                                  # trang không ghi "đang gửi 1 lệnh"
        lan.hoi('giao_bam', {'ma': ma, 'lenh': 'thay'})                             # mở lại trang lúc chưa gửi được: không chất thêm phiếu
        self.assertEqual(lan.chan_doan()['cho'], 1)                                 # chẩn đoán vẫn đếm đủ phiếu
        self.tick()
        self.assertEqual(lan.xem()['tra'], [])                                      # không dòng "đã gửi"
        self.assertEqual(os.listdir(self.hop('NhanvienD', 'giao-hoi')), [])
        self.tick()
        self.assertEqual(list(sep.xem()['ds']['da_giao'][0]['thay']), ['NhanvienD'])

    def test_may_chu_ban_cu_tu_choi_cung_khong_bao(self):
        lan = self.bv('NhanvienD')
        lan.hoi('giao_bam', {'ma': 'gv-1', 'lenh': 'thay'})
        lan.hoi('giao_bam', {'ma': 'gv-1', 'lenh': 'nhan'})
        lan.gui = lambda loai, d: {'error': 'Lệnh không hợp lệ.'}                   # kênh bàn nối lại, máy chủ chưa biết lệnh thay
        self.assertEqual(lan.gui_lai(), 2)
        self.assertEqual([x['loi'] for x in lan.xem()['tra']], ['Lệnh không hợp lệ.'])      # chỉ lệnh người dùng bấm mới được báo

    def test_lenh_im_lang(self):
        self.assertTrue(giao_viec.im('giao_bam', {'lenh': 'thay'}))
        for loai, d in (('giao_bam', {'lenh': 'nhan'}), ('giao_gui', {'lenh': 'thay'}), ('giao_bam', None)):
            self.assertFalse(giao_viec.im(loai, d), (loai, d))


if __name__ == '__main__':
    unittest.main()
