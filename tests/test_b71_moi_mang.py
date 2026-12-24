# -*- coding: utf-8 -*-
"""B71: Giao việc và Quản lý chạy trên mọi mạng. Kênh bàn (mạng nội bộ) tắt hẳn: Bàn Việc gửi phiếu vào hộp thư đồng bộ, máy chủ xử lý bằng
đúng hàm kênh của mình (may_chu/giao_hop.py) và đẩy giao-ds.json, giao-ql.json. Thư mục bàn ở đây là chính thư mục bàn trong kho thử
(như Syncthing chở tức thì). Kiểm: thấy Quản lý và Giao việc, giao, nhận, xong, duyệt, không làm đôi, hai người bấm Nhận cùng lúc một người
được, chẩn đoán kênh, trang không ẩn mục khi chưa có dữ liệu."""
from khung import *  # noqa: F401,F403
from unittest import mock

import test_b65_giao_viec as t65

sys.path.insert(0, os.path.join(GOC, 'tram'))
import giao_viec  # noqa: E402

from thienkhu import giao_nguoi as gn, hop_thu  # noqa: E402


class GiaoQuaHopThu(unittest.TestCase):
    def setUp(self):
        t65.QuaKenh.setUp(self)
        t65.QuaKenh.dien_ban(self)
        self.kho = tempfile.mkdtemp(prefix='b71-', dir=TMP)
        for b in t65.CAC_BAN:
            os.makedirs(os.path.join(self.kho, 'Nhan-vien', b, hop_thu.TEN))
        g = mc.giao_hop
        for x in (mock.patch.object(g, 'KHO', self.kho), mock.patch.object(g, 'GH_SO', os.path.join(self.kho, 'giao-hop.json')),
                  mock.patch.object(g, 'GH_GHI', {}), mock.patch.object(g, 'GH', {'luc': 0}),
                  mock.patch.object(mc.sep_day, '_cac_ban', return_value=list(t65.CAC_BAN))):
            x.start()
            self.addCleanup(x.stop)
        self.ban = {}

    def bv(self, ban):
        """Bàn Việc của một bàn, kênh bàn tắt hẳn (gui=None)."""
        if ban not in self.ban:
            self.ban[ban] = giao_viec.GiaoViec(os.path.join(self.kho, 'Nhan-vien', ban), gui=None)
        return self.ban[ban]

    def tick(self):
        mc.giao_hop.gh_tick()
        for b in self.ban.values():
            b.lam_moi()

    def hop(self, ban, ten):
        return os.path.join(self.kho, 'Nhan-vien', ban, hop_thu.TEN, ten)

    def test_giao_nhan_xong_duyet_chi_qua_hop_thu(self):
        sep, lan, cuong = self.bv('Admin'), self.bv('NhanvienD'), self.bv('NhanvienF')
        sep.lam_moi()
        self.assertEqual((sep.xem()['ds'], sep.xem()['kenh']), (None, 'chua-noi'))      # chưa có gì: trang ghi đang lấy, không ẩn mục
        self.tick()
        x = sep.xem()
        self.assertEqual((x['kenh'], x['ds']['cao_nhat'], x['ds']['quan_ly']), ('hop-thu', True, True))
        self.assertIn('can', x['ql'])                                                   # bảng tổng quan có sẵn, không phải hỏi
        self.assertIsNone(lan.xem()['ql'])
        self.assertFalse(os.path.exists(self.hop('NhanvienD', 'giao-ql.json')))               # bàn thường không có bảng tổng quan
        self.assertEqual(sep.chan_doan(), {'kenh': 'hop-thu', 'luc': x['luc'], 'cho': 0})

        r = sep.hoi('giao_doc', {'chu': t65.CAU2})
        self.assertTrue(r['cho_hop'])
        self.assertTrue(sep.hoi('giao_doc', {'chu': t65.CAU2})['cho_hop'])               # trang hỏi lại: cùng một phiếu
        self.assertEqual(len(os.listdir(self.hop('Admin', 'giao-hoi'))), 1)
        self.tick()
        r = sep.hoi('giao_doc', {'chu': t65.CAU2})
        self.assertEqual(r['doc']['tieu_de'], 'Soạn hợp đồng abc')
        self.assertNotIn('nguoi', r)                                                    # phần chung đã có trong giao-ds.json

        r = sep.hoi('giao_gui', {'noi_dung': t65.CAU2, 'den': 'Nhân viên D', 'loai': 'hop-dong', 'buoc': 'soan', 'tieu_de': 'Soạn hợp đồng abc'})
        self.assertEqual((r['cho_gui'], r['msg']), (True, giao_viec.DANG_GUI))
        self.assertEqual(len(sep.xem()['cho_gui']), 1)
        self.tick()
        self.assertEqual(sep.xem()['cho_gui'], [])
        self.assertIn('Đã giao cho Nhân viên D', sep.xem()['tra'][-1]['ok'])
        self.assertEqual(os.listdir(self.hop('Admin', 'giao-hoi')), [])                 # bàn bỏ phiếu đã có trả lời
        ma = sep.xem()['ds']['da_giao'][0]['ma']
        self.assertEqual([v['ma'] for v in lan.xem()['ds']['cua_toi']], [ma])
        self.assertFalse(any(cuong.xem()['ds'][k] for k in ('cua_toi', 'da_giao', 'theo_doi', 'cung_lam')))   # không lộ việc bàn khác

        lan.hoi('giao_bam', {'ma': ma, 'lenh': 'nhan'})
        self.tick()
        self.assertEqual(sep.xem()['ds']['da_giao'][0]['tt'], 'nhan')
        lan.hoi('giao_bam', {'ma': ma, 'lenh': 'xong', 'ten_tep': 'HS_A.docx'})
        self.tick()
        self.assertEqual(sep.xem()['ds']['da_giao'][0]['tt'], 'xem')
        self.assertTrue(sep.tep_duoc_mo('KetQuaNhanvienD0001'))                               # mở được file kết quả theo danh sách qua hộp thư
        sep.hoi('giao_bam', {'ma': ma, 'lenh': 'duyet', 'id': 'duyet-1'})
        self.tick()
        self.assertEqual(sep.xem()['ds']['da_giao'][0]['tt'], 'xong')

        lich = len(mc.giao_nguoi._doc()['viec'][ma]['lich'])
        sep._viet('giao_bam', {'ma': ma, 'lenh': 'duyet', 'id': 'duyet-1'}, 'duyet-1')   # gửi lại lệnh đã làm: không làm đôi
        mc.giao_hop.gh_tick()
        self.assertEqual(len(mc.giao_nguoi._doc()['viec'][ma]['lich']), lich)
        so = len(json.load(open(mc.giao_hop.GH_SO, encoding='utf-8')))
        mc.giao_hop.gh_tick()                                                          # lượt sau không xử lý lại phiếu cũ
        self.assertEqual(len(json.load(open(mc.giao_hop.GH_SO, encoding='utf-8'))), so)

    def test_hai_nguoi_bam_nhan_cung_luc_qua_hop_thu(self):
        sep, lan, thinh = self.bv('Admin'), self.bv('NhanvienD'), self.bv('NhanvienB')
        sep.hoi('giao_gui', {'noi_dung': 'soạn hợp đồng xyz', 'kieu': 'ai_truoc', 'ung': ['Nhân viên B', 'Nhân viên D'], 'loai': 'hop-dong'})
        self.tick()
        ma = lan.xem()['ds']['cua_toi'][0]['ma']
        lan.hoi('giao_bam', {'ma': ma, 'lenh': 'nhan'})
        thinh.hoi('giao_bam', {'ma': ma, 'lenh': 'nhan'})                              # cả hai phiếu tới trước lượt máy chủ
        self.tick()
        v = mc.giao_nguoi._doc()['viec'][ma]
        self.assertEqual(list(v['nhan']), [v['den']])                                   # đúng một người được
        thua = thinh if v['den'] == 'Nhân viên D' else lan
        self.assertIn('đã nhận trước', thua.xem()['tra'][-1]['loi'])

    def test_may_dang_mo_khong_can_kenh_ban(self):
        with open(self.hop('NhanvienD', 'may-nay.json'), 'w', encoding='utf-8') as f:
            json.dump({'v': 1, 'may': 'PC', 'giao': {'kenh': 'hop-thu', 'luc': 1, 'cho': 0, 'mo': True}}, f)
        with mock.patch.object(mc.giao_nguoi, 'KHO', self.kho), mock.patch.dict(mc.kenh_ban.KB['ban'], {}, clear=True):
            m = mc.giao_nguoi._may(mc.giao_nguoi.so_do(), time.time())
        self.assertEqual((m['Nhân viên D']['mo'], m['NhanvienE']['mo']), (True, False))

    def test_phieu_cu_qua_han_va_sai_dang(self):
        now = time.time()
        self.assertEqual(gn.doc_phieu({'loai': 'giao_bam', 'd': {}, 'luc': now - 3 * 86400}, now)[:12], 'Lệnh này ghi')
        self.assertEqual(gn.doc_phieu({'loai': 'giao_ds', 'd': {}, 'luc': now}, now), 'Phiếu không đúng dạng.')
        self.assertEqual(gn.doc_phieu({'loai': 'giao_bam', 'd': {'ma': 'x'}, 'luc': now}, now), ('giao_bam', {'ma': 'x'}))
        self.assertTrue(gn.ten_phieu('1765400000000-ab_c-1.json'))
        self.assertFalse(gn.ten_phieu('../1765400000000-x.json'))
        d = self.hop('NhanvienD', 'giao-hoi')
        os.makedirs(d)
        with open(os.path.join(d, '1765400000000-hong.json'), 'w', encoding='utf-8') as f:
            f.write('{khong phai json')
        mc.giao_hop.gh_tick()
        j = json.load(open(self.hop('NhanvienD', 'giao-ds.json'), encoding='utf-8'))
        self.assertEqual(j['tra']['1765400000000-hong'], {'error': 'Phiếu không đúng dạng.'})


class GiaoKenhVaChanDoan(unittest.TestCase):
    def test_duong_kenh_chap_nhan_tep_moi(self):
        self.assertIsNotNone(mien.kenh_duong('hop', 'giao-hoi/1765400000000-a.json', 'B'))
        for t in ('giao-ds.json', 'giao-ql.json'):
            self.assertIsNotNone(mien.kenh_duong('hop', t, 'H'))
            self.assertIsNone(mien.kenh_duong('hop', t, 'B'))                         # bàn không ghi đè được tệp của máy chủ

    def test_may_nay_ke_kenh_giao(self):
        d = tempfile.mkdtemp(prefix='b71mn-', dir=TMP)
        with open(os.path.join(d, 'may-nay.json'), 'w', encoding='utf-8') as f:
            json.dump({'v': 1, 'may': 'PC', 'phien_ban': 120, 'giao': {'kenh': 'hop-thu', 'luc': 1765400000, 'cho': 2, 'mo': True, 'la': 'x'}}, f)
        self.assertEqual(hop_thu.may_nay(d, time.time())['giao'], {'kenh': 'hop-thu', 'luc': 1765400000, 'cho': 2, 'mo': True})
        with open(os.path.join(d, 'may-nay.json'), 'w', encoding='utf-8') as f:
            json.dump({'v': 1, 'giao': {'kenh': 'mang-la'}}, f)
        self.assertNotIn('giao', hop_thu.may_nay(d, time.time()))

    def test_trang_khong_an_muc_quan_ly(self):
        doc = lambda *p: open(os.path.join(GOC, 'van-phong', 'src', *p), encoding='utf-8').read()
        g, q, c = doc('ban-viec', 'man', 'giao.js'), doc('ban-viec', 'man', 'quan-ly.js'), doc('ban-viec', 'man', 'chinh.js')
        self.assertIn("duoc:t=>GV.laQL(t)", g)
        self.assertIn("duoc:t=>QV.laQL(t)", q)
        self.assertIn("li.hidden=!HM.gv.laQL(t)", c)
        self.assertIn('(t&&t.duyet)||(t&&t.sep_day&&t.sep_day.sep)', g)               # quyền từ duyet.json, sep-day.json đã đồng bộ
        self.assertIn('Đang lấy dữ liệu từ công ty', g)
        self.assertIn('r.cho_hop', g)
        self.assertIn('may_nay||{}).giao', doc('host-moi', 'man', 'ban-lam-viec.js'))


if __name__ == '__main__':
    unittest.main()
