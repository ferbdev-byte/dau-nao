# -*- coding: utf-8 -*-
"""An Giang: 105 xã, phường, đặc khu (đem từ angiang-checker vào máy chủ). Máy chủ giữ sổ, Bàn Việc ghi phiếu sửa, mỗi trường lần sửa sau thắng."""
import re
import time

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

    def test_phan_loai_va_de_xuat_theo_ngay_gui_va_xa_da_chot_gan_do(self):
        ds, N = ag_mc.danh_sach(), ag_mc.NGAY
        now = 1000 * N
        so = {}
        ag_mc.sua(so, 'xa-an-phu', {'hop_dong': True}, 'An', now - 100 * N)                 # đã chốt
        ag_mc.sua(so, 'xa-phu-huu', {'gui': True}, 'An', now - 3 * N)                        # mới gửi
        ag_mc.sua(so, 'xa-vinh-hau', {'gui': True}, 'An', now - 12 * N)                      # quá 7 ngày
        ag_mc.sua(so, 'xa-khanh-binh', {'gui': True}, 'An', now - 45 * N)                    # quá 30 ngày
        pl = ag_mc.phan_loai(so, now)
        self.assertEqual([pl[m]['nhom'] for m in ('xa-an-phu', 'xa-phu-huu', 'xa-vinh-hau', 'xa-khanh-binh')], ['chot', 'cho_tl', 'goi_lai', 'nguoi'])
        self.assertEqual((pl['xa-vinh-hau']['ngay'], pl['xa-vinh-hau']['gan']), (12, 'xa-an-phu'))          # Vĩnh Hậu kề An Phú đã chốt
        self.assertIn('Xã An Phú', pl['xa-vinh-hau']['loi'])
        thieu = next(m for m, x in ds.items() if not x.get('email') and m not in so['tt'])
        self.assertEqual(pl[thieu]['nhom'], 'thieu')
        ag_mc.sua(so, thieu, {'dt': '0296 111'}, 'An', now)
        self.assertEqual(ag_mc.phan_loai(so, now)[thieu]['nhom'], 'xin_email')
        dx = {d['ma']: d for d in ag_mc.de_xuat(so, now)}
        self.assertEqual((dx['goi-lai']['xa'], dx['goi-lai']['muc'], dx['gui-lai']['xa']), (['xa-vinh-hau'], 'vua', ['xa-khanh-binh']))
        self.assertEqual(dx['tim-lien-he']['xa'][0], thieu)                                   # có số điện thoại để xin email: đứng đầu
        self.assertEqual(dx['gui-ngay']['so'] + dx['tim-lien-he']['so'] + 4, 105)
        self.assertEqual(ds[dx['gui-ngay']['xa'][0]].get('email') != [], True)
        self.assertIn('Xã Vĩnh Hậu (12 ngày, gần Xã An Phú đã chốt)', dx['goi-lai']['text'])
        viec = ag_mc.loi_giao(so, dx['goi-lai'], now)
        self.assertIn('- Xã Vĩnh Hậu: email: vinhhau@angiang.gov.vn; đã gửi email 12 ngày trước; gần Xã An Phú', viec)
        bc = '\n'.join(ag_mc.bao_cao(so, now))
        self.assertIn('Đã chốt 1/105 xã, 3 xã đã gửi email đang chờ chốt, 101 xã chưa gửi.', bc)
        self.assertIn('1 xã đã gửi email quá 7 ngày mà chưa chốt', bc)

    def test_nhap_app_cu_lui_ngay_va_khong_de_lan_sua_moi(self):
        so, N = {}, ag_mc.NGAY
        ag_mc.sua(so, 'xa-vinh-hau', {'gui': True}, ag_mc.DIEU_HANH, 500 * N)                 # lần nhập tay hôm nay, chưa có ngày thật
        ag_mc.sua(so, 'xa-an-phu', {'gui': False}, 'An', 500 * N)                             # bàn đã sửa khác app cũ: giữ
        hang = [{'ma': 'xa-vinh-hau', 'thay': {'gui': True}, 'luc': 400 * N}, {'ma': 'xa-an-phu', 'thay': {'gui': True}, 'luc': 400 * N},
                {'ma': 'xa-nhon-hoi', 'thay': {'gui': True, 'hop_dong': True}, 'luc': 300 * N}, {'ma': 'xa-khong-co', 'thay': {'gui': True}, 'luc': 1},
                {'ma': 'xa-tan-an', 'thay': {'la': 1}, 'luc': 1}]
        self.assertEqual(ag_mc.nhap_cu(so, hang), 2)
        e = so['tt']['xa-vinh-hau']
        self.assertEqual((e['gui'], e['_luc']['gui'], e['_ai']['gui']), (True, 400 * N, 'App cũ'))
        self.assertEqual((so['tt']['xa-an-phu'].get('gui', False), so['tt']['xa-an-phu']['_ai']['gui']), (False, 'An'))
        self.assertEqual([(x['ai'], x['ma']) for x in so['ls']], [('App cũ', 'xa-nhon-hoi'), ('App cũ', 'xa-vinh-hau')])   # dòng của lần nhập tay đã bỏ
        self.assertEqual(ag_mc.phan_loai(so, 500 * N)['xa-vinh-hau']['nhom'], 'nguoi')        # 100 ngày: biết là đã nguội


class AnGiangMayChuVaBan(unittest.TestCase):
    """Bàn Việc ghi phiếu, máy chủ ghi sổ và gửi bản trạng thái cho mọi bàn được xem."""

    def setUp(self):
        cu = (srv.AG_FILE, json.loads(json.dumps(mc.an_giang.AG)), mc.dong_bo.st_day, mc.chia_se.tai_lieu.PHAN_QUYEN, srv.AG_CU)
        d = tempfile.mkdtemp(dir=TMP)
        srv.AG_FILE, srv.AG_CU = os.path.join(d, 'an-giang.json'), os.path.join(d, 'an-giang-cu.json')
        mc.an_giang.AG.update(tt={}, ls=[], phieu={}, giao={})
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
            srv.AG_FILE, mc.dong_bo.st_day, mc.chia_se.tai_lieu.PHAN_QUYEN, srv.AG_CU = cu[0], cu[2], cu[3], cu[4]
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

    def test_de_xuat_vao_can_de_y_giao_cho_ban_phu_trach(self):
        an, N = self.ban['An'], ag_mc.NGAY
        now = time.time()
        viet(srv.AG_CU, json.dumps({'v': 1, 'ai': 'App cũ', 'hang': [{'ma': 'xa-vinh-hau', 'thay': {'gui': True}, 'luc': now - 12 * N},
                                                                    {'ma': 'xa-an-phu', 'thay': {'hop_dong': True}, 'luc': now - 90 * N}]}))
        mc.an_giang.ag_nap()
        self.assertFalse(os.path.exists(srv.AG_CU))
        self.assertTrue(os.path.exists(srv.AG_CU[:-5] + '.da-nhap.json'))                 # nhập một lần
        self.assertEqual(mc.an_giang.ag_xem()['pl']['xa-vinh-hau']['nhom'], 'goi_lai')
        w = {x['ma']: x for x in mc.an_giang.ag_can_de_y(now)}
        self.assertIsNone(w['ag-goi-lai']['do'])                                           # chưa rõ bàn phụ trách: không có nút giao
        self.assertIn('phân quyền', w['ag-goi-lai']['goi_y'])
        self.assertIn('error', srv.act({'do': 'ag_giao', 'loai': 'goi-lai'}))
        mc.chia_se.tai_lieu.PHAN_QUYEN = lambda: {'An': ['An Giang'], 'Binh': ['Hợp đồng']}
        self.assertEqual(mc.an_giang.ag_ban_lam(), 'An')
        w = {x['ma']: x for x in mc.an_giang.ag_can_de_y(now)}
        self.assertEqual((w['ag-goi-lai']['do'], w['ag-goi-lai']['nut'], w['ag-goi-lai']['muc']), ({'do': 'ag_giao', 'loai': 'goi-lai'}, 'Giao cho An', 'vua'))
        r = srv.act({'do': 'ag_giao', 'loai': 'goi-lai'})
        self.assertIn('Đã giao việc', r['msg'])
        moi = os.path.join(an, '_hop-thu', 'viec-moi')
        f = [x for x in os.listdir(moi) if x.endswith('.md')]
        self.addCleanup(lambda: [os.remove(os.path.join(moi, x)) for x in f if os.path.exists(os.path.join(moi, x))])
        with open(os.path.join(moi, f[-1]), encoding='utf-8') as fh:
            self.assertIn('- Xã Vĩnh Hậu: email: vinhhau@angiang.gov.vn; đã gửi email 12 ngày trước; gần Xã An Phú', fh.read())
        self.assertNotIn('ag-goi-lai', [x['ma'] for x in mc.an_giang.ag_can_de_y(now)])          # vừa giao: thôi nêu
        self.assertIn('ag-goi-lai', [x['ma'] for x in mc.an_giang.ag_can_de_y(now + 4 * N)])
        mc.an_giang.ag_tick(now)
        with open(os.path.join(an, '_hop-thu', 'an-giang-tt.json'), encoding='utf-8') as fh:
            j = json.load(fh)
        self.assertEqual((j['pl']['xa-vinh-hau']['nhom'], j['dx'][0]['ma']), ('goi_lai', 'goi-lai'))
        x = ag_bv.xem(an)
        self.assertEqual((x['pl']['xa-vinh-hau']['ten'], x['dx'][0]['xa']), ('Cần gọi lại', ['xa-vinh-hau']))
        self.assertIn('## An Giang', mc.an_giang.ag_bao_cao(now))
