# -*- coding: utf-8 -*-
"""An Giang: 105 xã, phường, đặc khu (đem từ angiang-checker vào máy chủ). Máy chủ giữ sổ, Bàn Việc ghi phiếu sửa, mỗi trường lần sửa sau thắng."""
import re

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu import an_giang as ag_mc  # noqa: E402  (quy tắc thuần của máy chủ)
import an_giang as ag_bv  # noqa: E402  (An Giang trên Bàn Việc)


class AnGiangSo(unittest.TestCase):
    def test_danh_sach_va_ban_do(self):
        ds = ag_mc.danh_sach()
        self.assertEqual(len(ds), 105)
        self.assertEqual(ds['xa-an-phu']['email'], ['banbientap.anphu@angiang.gov.vn'])
        self.assertEqual(sum(1 for x in ds.values() if x.get('d')), 102)              # ba đặc khu đảo không có trong bản đồ: chỉ hiện trong danh sách
        self.assertTrue(all(re.fullmatch(r'[MLZ0-9 \-]+', x['d']) for x in ds.values() if x.get('d')))

    def test_moi_truong_lan_sua_sau_thang(self):
        so = {}
        self.assertEqual(ag_mc.sua(so, 'xa-an-phu', {'gui': True, 'dt': ' 0296  3841 234 '}, 'An', 100), {'gui': True, 'dt': '0296 3841 234'})
        self.assertEqual(ag_mc.sua(so, 'xa-an-phu', {'ghi': 'Hẹn thứ hai'}, 'Binh', 90), {'ghi': 'Hẹn thứ hai'})   # trường khác: giữ cả hai
        self.assertEqual(ag_mc.sua(so, 'xa-an-phu', {'gui': False}, 'Binh', 95), {})                              # phiếu cũ tới muộn: không đè
        self.assertEqual(ag_mc.sua(so, 'xa-an-phu', {'hop_dong': True}, 'An', 120), {'hop_dong': True})
        g = ag_mc.gon(so)['xa-an-phu']
        self.assertEqual((g['gui'], g['hop_dong'], g['dt'], g['ghi'], g['ai'], g['luc']), (True, True, '0296 3841 234', 'Hẹn thứ hai', 'An', 120))
        self.assertEqual(ag_mc.dem(so), {'tat': 105, 'gui': 1, 'chot': 1, 'cho': 104})
        self.assertEqual([x['ai'] for x in so['ls']], ['An', 'Binh', 'An'])
        for thay in ({'email': 'khong phai email'}, {'dt': '090 abc'}, {'gui': 'co'}, {'ghi': 'x' * 1001}, {'la': 1}, {}):
            self.assertRaises(ValueError, ag_mc.sua, so, 'xa-an-phu', thay, 'An', 200)
        self.assertRaises(ValueError, ag_mc.sua, so, 'xa-khong-co', {'gui': True}, 'An', 200)


class AnGiangMayChuVaBan(unittest.TestCase):
    """Bàn Việc ghi phiếu, máy chủ ghi sổ và gửi bản trạng thái cho mọi bàn được xem."""

    def setUp(self):
        cu = (srv.AG_FILE, json.loads(json.dumps(mc.an_giang.AG)), mc.dong_bo.st_day, mc.chia_se.tai_lieu.PHAN_QUYEN)
        srv.AG_FILE = os.path.join(tempfile.mkdtemp(dir=TMP), 'an-giang.json')
        mc.an_giang.AG.update(tt={}, ls=[], phieu={})
        mc.an_giang.AG_DANG.clear()
        mc.dong_bo.st_day = lambda *a, **k: None
        ag_bv.CHO.clear()
        self.ban = {b: os.path.join(KHO, 'Nhan-vien', b) for b in ('An', 'Binh')}
        for p in self.ban.values():
            for d in ('an-giang', 'an-giang-tt.json'):
                q = os.path.join(p, '_hop-thu', d)
                shutil.rmtree(q, True) if os.path.isdir(q) else (os.remove(q) if os.path.exists(q) else None)
                self.addCleanup(lambda q=q: shutil.rmtree(q, True) if os.path.isdir(q) else (os.remove(q) if os.path.exists(q) else None))

        def tra_lai():
            srv.AG_FILE, mc.dong_bo.st_day, mc.chia_se.tai_lieu.PHAN_QUYEN = cu[0], cu[2], cu[3]
            mc.an_giang.AG.update(cu[1])
            mc.an_giang.AG_DANG.clear()
            ag_bv.CHO.clear()
        self.addCleanup(tra_lai)

    def test_ban_sua_may_chu_ghi_moi_ban_thay(self):
        an, binh = self.ban['An'], self.ban['Binh']
        self.assertEqual(ag_bv.xem(an), {'duoc': False})                              # máy chủ chưa gửi gì: trang ẩn
        mc.an_giang.ag_tick(1000)
        self.assertTrue(ag_bv.xem(an)['duoc'])
        ma = ag_bv.sua(an, 'xa-an-phu', {'gui': True, 'dt': '0296 3841 234'}, now=1100)
        x = ag_bv.xem(an)['tt']['xa-an-phu']
        self.assertEqual((x['gui'], x['ai'], x['cho']), (True, 'Máy này', True))        # hiện ngay trên máy này, trong lúc chờ máy chủ
        viet(os.path.join(an, '_hop-thu', 'an-giang', '20261119-101010-abcd.json'), json.dumps({'v': 1, 'xa': 'xa-an-phu', 'thay': {'email': 'sai'}, 'luc': 1100}))
        mc.an_giang.ag_tick(1200)
        so = mc.an_giang.ag_xem()
        self.assertEqual((so['tt']['xa-an-phu']['gui'], so['tt']['xa-an-phu']['ai'], so['tt']['xa-an-phu']['email']), (True, 'An', ''))   # người sửa theo thư mục; phiếu sai bị bỏ
        y = ag_bv.xem(binh)['tt']['xa-an-phu']
        self.assertEqual((y['dt'], y['ai']), ('0296 3841 234', 'An'))                  # bàn khác thấy
        ag_bv.xem(an)
        self.assertFalse(os.path.exists(os.path.join(an, '_hop-thu', 'an-giang', ma + '.json')))   # máy chủ đã nhận: Bàn Việc dọn phiếu
        self.assertEqual(ag_bv.CHO[an], {})
        self.assertEqual(srv.act({'do': 'ag_sua', 'ma': 'xa-an-phu', 'thay': {'hop_dong': True}}), {'msg': 'Đã lưu.'})
        self.assertIn('error', srv.act({'do': 'ag_sua', 'ma': 'xa-an-phu', 'thay': {'email': 'khong-dung'}}))
        self.assertEqual(mc.an_giang.ag_xem()['dem']['chot'], 1)
        with open(srv.AG_FILE, encoding='utf-8') as f:
            self.assertIn('xa-an-phu', json.load(f)['tt'])                              # sổ nằm trên máy chủ

    def test_chi_ban_duoc_giao_moi_thay_va_sua(self):
        an, binh = self.ban['An'], self.ban['Binh']
        mc.chia_se.tai_lieu.PHAN_QUYEN = lambda: {'An': ['Hợp đồng'], 'Binh': ['An Giang']}
        ag_bv.CHO.clear()
        viet(os.path.join(an, '_hop-thu', 'an-giang', '20261119-101010-abcd.json'), json.dumps({'v': 1, 'xa': 'xa-an-phu', 'thay': {'gui': True}, 'luc': 1100}))
        mc.an_giang.ag_tick(1200)
        self.assertEqual(ag_bv.xem(an), {'duoc': False})
        self.assertTrue(ag_bv.xem(binh)['duoc'])
        self.assertEqual(mc.an_giang.ag_xem()['tt'], {})                                # phiếu của bàn không được xem: bỏ qua
        self.assertRaises(ValueError, ag_bv.sua, binh, '', {'gui': True})
        self.assertRaises(ValueError, ag_bv.sua, binh, 'xa-an-phu', {'ghi': 'x' * 2000})
