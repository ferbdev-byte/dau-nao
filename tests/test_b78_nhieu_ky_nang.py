# -*- coding: utf-8 -*-
"""B78 phần 2: thả nhiều kỹ năng một lần (tới 1.000 mục).

Bàn lưu từng mục (`them(..., gui=False)`: chưa gửi, ghi `nen_gui`), rồi `lenh('de-xuat-lo')` gửi các mục sạch đang bật theo lô (LO_GUI mục, tối đa
LO_BYTE byte một lô) bằng tin `ky_nang_de_xuat_lo` {lo, ds}; mất mạng nội bộ thì mỗi lô là một phiếu hộp thư. Máy chủ nhận từng mục đúng luật một đề
xuất (trùng, giống, quét, bàn sếp tự phát), các mục cùng một lần quét của một bàn mang chung một mã bộ, thẻ Host ghi bàn nào gửi, bao nhiêu mục."""
import math
import time
from unittest import mock

from khung import *  # noqa: F401,F403
import luat_ky_nang as lkn
from thienkhu import de_xuat as dx, kho_ky_nang as kkn
from test_b63_ky_nang import CHAN
import test_b78_hop_thu_ky_nang as b78


def ky(ten):
    """Một kỹ năng mẫu, mỗi tên một thân riêng."""
    w = ' '.join(hashlib.sha256(ten.encode('utf-8')).hexdigest()[i:i + 4] for i in range(0, 48, 4))
    return {'SKILL.md': '---\nname: %s\ndescription: Việc %s.\n---\n\nLàm từng bước %s.\n' % (ten, ten, w)}


class _NenB78Lo(unittest.TestCase):
    setUp, nha, hop, tick = b78.QuaHopThu.setUp, b78.QuaHopThu.nha, b78.QuaHopThu.hop, b78.QuaHopThu.tick

    def sep(self, *ten):
        p = mock.patch.object(mc.duyet, 'dv_quyen', return_value={t.lower() for t in ten})
        p.start()
        self.addCleanup(p.stop)

    def lo(self, ban, ds, lo='quet-1'):
        return mc.ky_nang_tt.kenh(ban, 'ky_nang_de_xuat_lo', {'lo': lo, 'ds': [{'ten': t, 'tang': 'cong-ty', 'tep': ky(t) if tep is None else tep}
                                                                                for t, tep in ds]})

    def cho(self):
        return dx.cho_duyet(dx.doc_hang(os.path.join(self.nk, dx.HANG)))


class MayChuNhanLo(_NenB78Lo):
    def test_30_muc_mot_ma_bo_the_ghi_ban_va_so_muc(self):
        self.sep()
        r = self.lo('Binh', [('k%02d' % i, None) for i in range(25)])
        self.assertEqual([x['tt'] for x in r['kq']], ['cho'] * 25, r)
        r2 = self.lo('Binh', [('k%02d' % i, None) for i in range(25, 30)])       # lô sau của cùng lần quét: cùng mã bộ
        self.assertEqual(r2['lo'], r['lo'])
        cho = self.cho()
        self.assertEqual((len(cho), {x['lo'] for x in cho}), (30, {r['lo']}))
        kn = mc.ky_nang_tt.KY_NANG
        w = [x for x in kn.can_de_y({'cho': cho}, time.time()) if r['lo'] in x['text']]
        self.assertTrue(w and 'Bàn Binh' in w[0]['text'] and '30 mục' in w[0]['text'], w)
        self.assertIn('Đã duyệt và phát 30 mục', kn.lam('duyet', {}, r['lo'])['msg'])       # một mã duyệt cả bộ

    def test_muc_bi_chan_o_giua_va_trung_trong_lo(self):
        self.sep()
        r = self.lo('Binh', [('a', None), ('xoa-het', CHAN), ('b', None), ('ban-sao-a', ky('a'))])
        self.assertEqual([x['tt'] for x in r['kq']], ['cho', 'chan', 'cho', 'loi'], r)
        self.assertEqual(r['kq'][3]['ly_do'], 'Trùng với kỹ năng a đã có.')
        self.assertEqual(r['kq'][1]['ten'], 'xoa-het')

    def test_ban_sep_gui_lo_thi_tu_phat_ca_lo(self):
        self.sep('An')
        r = self.lo('An', [('s%d' % i, None) for i in range(5)])
        self.assertEqual([x['tt'] for x in r['kq']], ['duyet'] * 5, r)
        self.assertEqual(sum(1 for k in kkn.tinh_trang(self.kn) if k.startswith('ky-nang/cong-ty/s')), 5)
        self.assertEqual(self.cho(), [])

    def test_lo_sai_dang(self):
        self.assertIn('error', mc.ky_nang_tt.kenh('Binh', 'ky_nang_de_xuat_lo', {'lo': 'x', 'ds': 'khong'}))
        r = mc.ky_nang_tt.kenh('Binh', 'ky_nang_de_xuat_lo', {'lo': 'x', 'ds': [{'ten': '../x', 'tang': 'cong-ty', 'tep': ky('x')}] * (dx.LO_TOI_DA + 5)})
        self.assertEqual(len(r['kq']), dx.LO_TOI_DA)
        self.assertEqual(r['kq'][0]['tt'], 'loi')

    def test_tran_du_cho_1000_muc(self):
        self.assertGreaterEqual(dx.KN_MOI_BAN, 1000)
        self.assertGreaterEqual(dx.TOI_DA_CHO, 2000)
        self.assertGreaterEqual(lkn.TOI_DA_TOI, 1000)


class BanGuiLo(_NenB78Lo):
    def test_them_khong_gui_roi_gui_lo_qua_hop_thu(self):
        self.sep()
        binh = lkn.LuatKyNang(self.nha('Binh'), goc=os.path.join(self.tmp, 'Binh-cong-ty'), kenh=b78.mat_mang)
        for i in range(30):
            r = binh.them('m%02d' % i, ky('m%02d' % i), gui=False)
            self.assertEqual((r['bat'], r['dx']), (True, None))
        r = binh.lenh('de-xuat-lo', '')
        self.assertEqual((r['ok'], r['xep'], r['lo']), (True, 30, math.ceil(30 / lkn.LO_GUI)))
        hoi = os.path.join(self.kho, 'Nhan-vien', 'Binh', '_hop-thu', 'kn-hoi')
        self.assertEqual(len([f for f in os.listdir(hoi) if 'ky_nang_de_xuat_lo' in open(os.path.join(hoi, f), encoding='utf-8').read()]), 2)
        self.assertEqual(binh.lenh('de-xuat-lo', '')['xep'], 0)                    # đã xếp hết: bấm lại không gửi gì thêm
        self.tick()
        binh.dong_bo()
        tt = {x['ten']: x['dx']['tt'] for x in binh.trang_thai()['dang'] if x['nguon'] == 'toi'}
        self.assertEqual(set(tt.values()), {'cho'}, tt)
        self.assertEqual(len(self.cho()), 30)

    def test_them_lai_dung_noi_dung_la_giong_khong_len_ban(self):
        binh = lkn.LuatKyNang(self.nha('Binh'), goc=os.path.join(self.tmp, 'Binh-cong-ty'), kenh=b78.mat_mang)
        binh.them('m', ky('m'), gui=False)
        r = binh.them('m', ky('m'), gui=False)
        self.assertEqual((r.get('giong'), r['ban']), (True, 1))

    def test_gui_lai_cac_muc_loi(self):
        self.sep()
        binh = lkn.LuatKyNang(self.nha('Binh'), goc=os.path.join(self.tmp, 'Binh-cong-ty'), kenh=b78.mat_mang)
        with mock.patch.object(dx, 'KN_MOI_BAN', 0):
            for t in ('a', 'b'):
                binh.them(t, ky(t), gui=False)
            binh.lenh('de-xuat-lo', '')
            self.tick()
            binh.dong_bo()
        self.assertEqual({x['dx']['tt'] for x in binh.trang_thai()['dang'] if x['nguon'] == 'toi'}, {'loi'})
        self.assertEqual(binh.lenh('gui-lai', '')['xep'], 2)
        self.tick()
        binh.dong_bo()
        self.assertEqual({x['dx']['tt'] for x in binh.trang_thai()['dang'] if x['nguon'] == 'toi'}, {'cho'})

    def test_cho_gui_va_de_xuat_tat_ca(self):
        """Bảng trạng thái: mục chưa gửi ghi cho_gui; "Đề xuất tất cả cho công ty" gửi cả mục cũ chưa từng gửi, trừ mục bị chặn hay đang tắt."""
        self.sep()
        binh = lkn.LuatKyNang(self.nha('Binh'), goc=os.path.join(self.tmp, 'Binh-cong-ty'), kenh=b78.mat_mang)
        binh.them('moi', ky('moi'), gui=False)
        with binh._khoa:
            binh.so['toi']['moi'].pop('nen_gui')                 # mục cũ: chưa từng gửi, không chờ gửi
        binh.them('cho', ky('cho'), gui=False)
        binh.them('chan', CHAN, gui=False)
        binh.them('tat', ky('tat'), gui=False)
        binh.lenh('tat', 'toi/tat')
        tt = {x['ten']: x for x in binh.trang_thai()['dang'] if x['nguon'] == 'toi'}
        self.assertEqual((tt['cho']['cho_gui'], tt['moi']['cho_gui']), (True, False))
        r = binh.lenh('de-xuat-het', '')
        self.assertEqual((r['ok'], r['xep']), (True, 2), r)
        tt = {x['ten']: (x['dx'] or {}).get('tt') for x in binh.trang_thai()['dang'] if x['nguon'] == 'toi'}
        self.assertEqual(tt, {'moi': 'gui', 'cho': 'gui', 'chan': None, 'tat': None})

    def test_1000_thu_muc(self):
        """Đo thật: 1.000 kỹ năng giả qua hộp thư, bàn nhân viên. Số đo in ra (ghi vào báo cáo b78-xong.md)."""
        self.sep()
        binh = lkn.LuatKyNang(self.nha('Binh'), goc=os.path.join(self.tmp, 'Binh-cong-ty'), kenh=b78.mat_mang)
        t0 = time.time()
        for i in range(1000):
            binh.them('n%04d' % i, ky('n%04d' % i), gui=False)
        t1 = time.time()
        r = binh.lenh('de-xuat-lo', '')
        t2 = time.time()
        self.assertEqual(r['xep'], 1000)
        n, mc_giay = 0, 0.0
        while any(p['loai'] == 'ky_nang_de_xuat_lo' for _, p in binh._phieu()) and n < 20:     # máy chủ 20 phiếu mỗi bàn mỗi lượt (5 giây)
            a = time.time()
            self.tick()
            mc_giay += time.time() - a
            binh.dong_bo()
            n += 1
        t3 = time.time()
        binh.dong_bo()
        t4 = time.time()
        tt = [x['dx']['tt'] for x in binh.trang_thai()['dang'] if x['nguon'] == 'toi']
        self.assertEqual((len(tt), set(tt)), (1000, {'cho'}))
        self.assertEqual(len(self.cho()), 1000)
        print('\nB78 1000 muc: luu %.1fs, xep lo %.2fs (%d lo), may chu %.1fs (%d luot), ban nhan ket qua %.2fs' % (t1 - t0, t2 - t1, r['lo'], t3 - t2, n, t4 - t3))


if __name__ == '__main__':
    unittest.main()
