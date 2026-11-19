# -*- coding: utf-8 -*-
"""An Giang: 105 xã, phường, đặc khu (đem từ angiang-checker vào máy chủ). Máy chủ giữ sổ, Bàn Việc ghi phiếu sửa, mỗi trường lần sửa sau thắng."""
import datetime
import re
import sqlite3
import time
import urllib.error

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
        self.assertIn('- Xã Vĩnh Hậu: email: vinhhau@angiang.gov.vn; gửi email ngày %s (12 ngày trước); gần Xã An Phú' % datetime.date.fromtimestamp(now - 12 * N).strftime('%d/%m/%Y'), viec)
        bc = '\n'.join(ag_mc.bao_cao(so, now))
        self.assertIn('Đã chốt 1/105 xã, 3 xã đã gửi email đang chờ chốt, 101 xã chưa gửi.', bc)
        self.assertIn('1 xã đã gửi email hay liên hệ quá 7 ngày mà chưa chốt', bc)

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

    def test_lien_he_hen_tu_choi_va_file_hop_dong(self):
        N = ag_mc.NGAY
        now = time.mktime((2026, 11, 19, 9, 0, 0, 0, 0, -1))
        so = {}
        ag_mc.sua(so, 'xa-vinh-hau', {'gui': True}, 'An', now - 40 * N)
        self.assertEqual(ag_mc.phan_loai(so, now)['xa-vinh-hau']['nhom'], 'nguoi')
        ag_mc.sua(so, 'xa-vinh-hau', {'lien_he': '2026-11-17'}, 'An', now)                   # gọi lại hôm kia: tính từ lần liên hệ
        r = ag_mc.phan_loai(so, now)['xa-vinh-hau']
        self.assertEqual((r['nhom'], r['ngay']), ('cho_tl', 2))
        self.assertIn('Liên hệ lần cuối 2 ngày trước', r['loi'])
        ag_mc.sua(so, 'xa-vinh-hau', {'hen': '2026-11-25'}, 'An', now)
        self.assertEqual(ag_mc.phan_loai(so, now)['xa-vinh-hau']['nhom'], 'hen')
        self.assertNotIn('xa-vinh-hau', [m for d in ag_mc.de_xuat(so, now) for m in d['xa']])   # đã hẹn: chưa tới ngày thì thôi đề xuất
        r = ag_mc.phan_loai(so, now + 8 * N)['xa-vinh-hau']
        self.assertEqual((r['nhom'], r['ngay']), ('den_hen', 2))
        self.assertEqual(ag_mc.de_xuat(so, now + 8 * N)[0]['xa'], ['xa-vinh-hau'])            # tới hẹn: đứng đầu
        self.assertIn('Xã Vĩnh Hậu (quá hẹn 2 ngày)', ag_mc.de_xuat(so, now + 8 * N)[0]['text'])
        ag_mc.sua(so, 'xa-vinh-hau', {'tu_choi': True}, 'An', now + 8 * N)
        self.assertEqual(ag_mc.phan_loai(so, now + 8 * N)['xa-vinh-hau']['nhom'], 'tu_choi')
        self.assertNotIn('xa-vinh-hau', [m for d in ag_mc.de_xuat(so, now + 8 * N) for m in d['xa']])
        for thay in ({'hen': '25/11/2026'}, {'lien_he': '2026-13-01'}, {'tu_choi': 'co'}):
            self.assertRaises(ValueError, ag_mc.sua, so, 'xa-vinh-hau', thay, 'An', now)
        ds = ag_mc.danh_sach()
        hd = ag_mc.tim_hd(ds, [(1, 'Chung/Hop-dong/HĐ thu mua phế liệu xã Vĩnh Hòa Hưng.pdf', 'HĐ thu mua phế liệu xã Vĩnh Hòa Hưng.pdf', ''),
                               (2, 'Cuong/HD UBND An Phu 2026.docx', 'HD UBND An Phu 2026.docx', ''), (3, 'Cuong/HĐ huyện Châu Thành.pdf', 'x', '')])
        self.assertEqual(sorted(hd), ['xa-an-phu', 'xa-vinh-hoa-hung'])                      # Vĩnh Hòa Hưng không tính cho Vĩnh Hòa; "huyện" không phải xã
        ag_mc.sua(so, 'xa-nhon-hoi', {'hop_dong': True}, 'An', now)
        dx = {d['ma']: d for d in ag_mc.de_xuat(so, now, hd=hd)}
        self.assertEqual(sorted(dx['chot-theo-hd']['xa']), ['xa-an-phu', 'xa-vinh-hoa-hung'])
        self.assertEqual(dx['thieu-hd']['xa'], ['xa-nhon-hoi'])
        self.assertNotIn('chot-theo-hd', {d['ma'] for d in ag_mc.de_xuat(so, now)})            # chưa có mục lục: không đoán
        self.assertIn('Kho đã có 1 file hợp đồng', ag_mc.phan_loai(so, now, hd=hd)['xa-an-phu']['loi'])

    def test_doi_chieu_voi_app_cu_hai_chieu_khong_vong(self):
        N = ag_mc.NGAY
        so = {}
        ag_mc.nhap_cu(so, [{'ma': 'xa-nhon-hoi', 'thay': {'gui': True, 'hop_dong': True}, 'luc': 100 * N}])
        ag_mc.sua(so, 'xa-an-phu', {'ghi': 'Hẹn thứ hai'}, 'An', 300 * N)                     # sổ mới hơn, app cũ chưa có dòng
        ag_mc.sua(so, 'xa-vinh-hau', {'gui': True}, 'An', 300 * N)                            # sổ mới hơn app cũ
        iso = lambda t: datetime.datetime.fromtimestamp(t, datetime.timezone.utc).isoformat()
        dong = [{'commune_key': 'nhơnhội', 'commune_name': 'Xã Nhơn Hội', 'email_sent': True, 'contracted': True, 'phone': '', 'note': '', 'updated_at': iso(100 * N + 30)},
                {'commune_key': 'vĩnhhậu', 'commune_name': 'Xã Vĩnh Hậu', 'email_sent': False, 'contracted': False, 'phone': 'anh Tư, 0909', 'note': 'gọi sau', 'updated_at': iso(200 * N)},
                {'commune_key': 'phúhữu', 'commune_name': 'Xã Phú Hữu', 'email_sent': True, 'contracted': False, 'phone': '0296 123', 'note': '', 'updated_at': iso(250 * N)},
                {'commune_key': 'khôngcó', 'commune_name': 'Xã Không Có', 'email_sent': True, 'updated_at': iso(1)}]
        keo, day = ag_mc.doi_chieu(so, dong)
        self.assertEqual(keo, [('xa-vinh-hau', {'ghi': 'gọi sau'}, 200 * N), ('xa-phu-huu', {'gui': True, 'dt': '0296 123'}, 250 * N)])
        self.assertEqual(sorted(day), ['xa-an-phu', 'xa-vinh-hau'])                          # Nhơn Hội giống nhau: không đẩy, không kéo
        for m, thay, luc in keo:
            ag_mc.sua(so, m, thay, ag_mc.NGUOI_CU, luc)
        d = ag_mc.dong_cu(so, 'xa-vinh-hau', day['xa-vinh-hau'])
        self.assertEqual((d['commune_key'], d['email_sent'], d['phone'], d['note']), ('vĩnhhậu', True, 'anh Tư, 0909', 'gọi sau'))   # số có chữ: giữ nguyên bên đó
        d = ag_mc.dong_cu(so, 'xa-an-phu', None)
        self.assertEqual((d['commune_key'], d['commune_name'], d['note'], d['email_sent']), ('anphú', 'Xã An Phú', 'Hẹn thứ hai', False))
        dong[1].update(email_sent=True, updated_at=iso(400 * N))                              # sau khi đẩy lên: bên đó bằng sổ
        dong.append(dict(d, updated_at=iso(400 * N)))
        self.assertEqual(ag_mc.doi_chieu(so, dong), ([], {}))                                 # không quay vòng
        self.assertEqual(ag_mc.khoa_cu('Đặc khu Phú Quốc'), 'phúquốc')


class AnGiangMayChuVaBan(unittest.TestCase):
    """Bàn Việc ghi phiếu, máy chủ ghi sổ và gửi bản trạng thái cho mọi bàn được xem."""

    def setUp(self):
        cu = (srv.AG_FILE, json.loads(json.dumps(mc.an_giang.AG)), mc.dong_bo.st_day, mc.chia_se.tai_lieu.PHAN_QUYEN, srv.AG_CU, srv.AG_KHOA,
              mc.an_giang._ag_goi, dict(mc.an_giang.AG_SB), dict(mc.an_giang.AG_HD), mc.tai_lieu.TL_DB, mc.an_giang._ag_trang)
        mc.an_giang._ag_trang = lambda url: 'window.__SUPABASE_CONFIG__ = {"url":"https://abc.supabase.co","anonKey":"cong-khai"};'   # không ra mạng
        d = tempfile.mkdtemp(dir=TMP)
        srv.AG_FILE, srv.AG_CU, srv.AG_KHOA = os.path.join(d, 'an-giang.json'), os.path.join(d, 'an-giang-cu.json'), os.path.join(d, 'an-giang.khoa')
        mc.an_giang.AG_HD.update(luc=0, ds=None)
        mc.an_giang._AG_PHIEN.clear()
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
            srv.AG_FILE, mc.dong_bo.st_day, mc.chia_se.tai_lieu.PHAN_QUYEN, srv.AG_CU, srv.AG_KHOA, mc.an_giang._ag_goi = cu[0], cu[2], cu[3], cu[4], cu[5], cu[6]
            mc.an_giang.AG_SB.clear(), mc.an_giang.AG_SB.update(cu[7]), mc.an_giang.AG_HD.update(cu[8]), mc.an_giang._AG_PHIEN.clear()
            mc.tai_lieu.TL_DB, mc.an_giang._ag_trang = cu[9], cu[10]
            mc.an_giang.AG.update(cu[1])
            mc.an_giang.AG_DANG.clear()
            ag_bv.CHO.clear()
        self.addCleanup(tra_lai)

    def test_ban_sua_may_chu_ghi_moi_ban_thay(self):
        an, binh = self.ban['An'], self.ban['Binh']
        self.assertEqual(ag_bv.xem(an), {'duoc': False})                              # máy chủ chưa gửi gì: trang ẩn
        mc.an_giang.ag_tick(1000)
        self.assertEqual(ag_bv.xem(an), {'duoc': False})                              # chưa ai cho phép: không bàn nào thấy
        self.assertEqual(srv.act({'do': 'ag_quyen', 'ban': 'An', 'muc': 'sua'}), {'msg': 'Bàn An giờ xem và sửa trang An Giang.'})
        self.assertEqual(srv.act({'do': 'ag_quyen', 'ban': 'Binh', 'muc': 'xem'}), {'msg': 'Bàn Binh giờ chỉ xem trang An Giang.'})
        self.assertIn('error', srv.act({'do': 'ag_quyen', 'ban': 'Binh', 'muc': 'admin'}))
        self.assertIn('error', srv.act({'do': 'ag_quyen', 'ban': 'Khong-co', 'muc': 'xem'}))
        cu_pq = mc.chia_se.tai_lieu.PHAN_QUYEN
        mc.chia_se.tai_lieu.PHAN_QUYEN = lambda: {'An': '*', 'Binh': '*'}
        self.assertEqual((mc.an_giang.ag_quyen('An'), mc.an_giang.ag_quyen('Binh')), ('sua', 'xem'))   # "*" là xem mọi giấy tờ: không tự cho sửa An Giang
        mc.chia_se.tai_lieu.PHAN_QUYEN = cu_pq
        mc.an_giang.ag_tick(1000)
        self.assertEqual((ag_bv.xem(an)['duoc'], ag_bv.xem(an)['sua'], ag_bv.xem(binh)['duoc'], ag_bv.xem(binh)['sua']), (True, True, True, False))
        viet(os.path.join(binh, '_hop-thu', 'an-giang', '20261119-090909-bbbb.json'), json.dumps({'v': 1, 'xa': 'xa-an-phu', 'thay': {'hop_dong': True}, 'luc': 1000}))
        mc.an_giang.ag_tick(1050)
        self.assertNotIn('xa-an-phu', mc.an_giang.ag_xem()['tt'])                     # bàn chỉ xem: phiếu bị bỏ, sổ không đổi
        ag_bv.xem(binh)
        self.assertEqual(os.listdir(os.path.join(binh, '_hop-thu', 'an-giang')), [])   # phiếu bị bỏ vẫn được dọn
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
        self.assertIn('Bàn được dùng An Giang', w['ag-goi-lai']['goi_y'])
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
            self.assertIn('- Xã Vĩnh Hậu: email: vinhhau@angiang.gov.vn; gửi email ngày %s (12 ngày trước); gần Xã An Phú' % datetime.date.fromtimestamp(now - 12 * N).strftime('%d/%m/%Y'), fh.read())
        self.assertNotIn('ag-goi-lai', [x['ma'] for x in mc.an_giang.ag_can_de_y(now)])          # vừa giao: thôi nêu
        self.assertIn('ag-goi-lai', [x['ma'] for x in mc.an_giang.ag_can_de_y(now + 4 * N)])
        mc.an_giang.ag_tick(now)
        with open(os.path.join(an, '_hop-thu', 'an-giang-tt.json'), encoding='utf-8') as fh:
            j = json.load(fh)
        self.assertEqual((j['pl']['xa-vinh-hau']['nhom'], j['dx'][0]['ma']), ('goi_lai', 'goi-lai'))
        x = ag_bv.xem(an)
        self.assertEqual((x['pl']['xa-vinh-hau']['ten'], x['dx'][0]['xa']), ('Cần gọi lại', ['xa-vinh-hau']))
        self.assertIn('## An Giang', mc.an_giang.ag_bao_cao(now))

    def test_dong_bo_app_cu_qua_supabase(self):
        goi = []
        bang = [{'commune_key': 'vĩnhhậu', 'commune_name': 'Xã Vĩnh Hậu', 'email_sent': True, 'contracted': False, 'phone': '', 'note': 'đã gửi qua app cũ',
                 'updated_at': '2026-11-10T02:22:58.655+00:00'}]

        def gia(url, du_lieu=None, dau=None, cach=None, het=20):
            goi.append((url.split('?')[0].rsplit('/', 2)[-2:], cach, dict(dau or {}), du_lieu))
            if 'grant_type=password' in url:
                if du_lieu['password'] != 'dung':
                    raise ValueError('đăng nhập không được: sai email hay mật khẩu trong an-giang.khoa.')
                return {'access_token': 'tok-1', 'refresh_token': 'r-1', 'expires_in': 3600, 'user': {'id': 'uid-1'}}
            if cach == 'POST':
                return None
            return bang
        mc.an_giang._ag_goi = gia
        mc.an_giang.ag_cu_tick(1000)
        self.assertEqual((mc.an_giang.AG_SB['bat'], goi), (False, []))                         # chưa có khoá: không gọi gì
        self.assertIn('ag-cu-chua-noi', [x['ma'] for x in mc.an_giang.ag_can_de_y(1000)])
        viet(srv.AG_KHOA, json.dumps({'email': 'may-chu@x.vn', 'mat_khau': 'sai', 'url': 'https://abc.supabase.co', 'anon': 'cong-khai'}))
        mc.an_giang.ag_cu_tick(1000)
        self.assertIn('sai email hay mật khẩu', mc.an_giang.AG_SB['loi'])
        self.assertIn('ag-cu-loi', [x['ma'] for x in mc.an_giang.ag_can_de_y(1000 + 700)])
        viet(srv.AG_KHOA, json.dumps({'email': 'may-chu@x.vn', 'mat_khau': 'dung', 'url': 'https://abc.supabase.co', 'anon': 'cong-khai'}))
        mc.an_giang.ag_sua('xa-an-phu', {'hop_dong': True}, 'An', 2000)
        goi.clear()
        mc.an_giang.ag_cu_tick(3000)
        self.assertEqual(mc.an_giang.AG_SB['loi'], '')
        self.assertEqual(mc.an_giang.ag_xem()['tt']['xa-vinh-hau']['ghi'], 'đã gửi qua app cũ')          # kéo về
        self.assertEqual(mc.an_giang.ag_xem()['tt']['xa-vinh-hau']['ai'], 'App cũ')
        day = [g for g in goi if g[1] == 'POST' and g[0] == ['v1', 'commune_states']]
        self.assertEqual(len(day), 1)
        self.assertEqual([(x['commune_key'], x['contracted'], x['updated_by']) for x in day[0][3]], [('anphú', True, 'uid-1')])   # đẩy lên
        self.assertEqual(day[0][2]['Authorization'], 'Bearer tok-1')
        self.assertNotIn('dung', json.dumps(mc.an_giang.ag_xem(), ensure_ascii=False))                  # mật khẩu, mã không lên trang
        self.assertNotIn('tok-1', json.dumps(mc.an_giang.ag_xem(), ensure_ascii=False))
        bang.append(dict(day[0][3][0], updated_at='2026-11-19T00:00:00+00:00'))
        goi.clear()
        mc.an_giang.ag_cu_tick(3030)
        self.assertEqual([g for g in goi if g[1] == 'POST'], [])                                     # đã bằng nhau: không đăng nhập lại, không đẩy

    def test_file_hop_dong_trong_muc_luc(self):
        db = os.path.join(tempfile.mkdtemp(dir=TMP), 'muc-luc.db')
        c = tai_lieu.mo(db)
        c.executemany('INSERT INTO tl(id, duong, ten, thu_muc, chu, khu, mtime, size, loai) VALUES (?,?,?,?,?,?,?,?,?)', [
            (1, 'Nhan-vien/An/HĐ thu mua xã Vĩnh Hậu.pdf', 'HĐ thu mua xã Vĩnh Hậu.pdf', '', 'An', 'rieng', 1, 10, 'Hợp đồng'),
            (2, 'Nhan-vien/An/Báo giá xã An Phú.pdf', 'Báo giá xã An Phú.pdf', '', 'An', 'rieng', 1, 10, 'Báo giá'),
            (3, 'Nhan-vien/An/HĐMB xa Phu Huu.docx', 'HĐMB xa Phu Huu.docx', '', 'An', 'rieng', 1, 10, ''),
            (4, 'Mat/HĐ xã Tân An.pdf', 'HĐ xã Tân An.pdf', '', 'An', 'mat', 1, 10, 'Hợp đồng')])
        c.commit()
        c.close()
        mc.tai_lieu.TL_DB = db
        mc.an_giang.AG['quyen'] = {'An': 'xem'}
        mc.an_giang.ag_hd_moi(5000)
        self.assertEqual(sorted(mc.an_giang.AG_HD['ds']), ['xa-phu-huu', 'xa-vinh-hau'])         # báo giá không tính, kho mật không tính
        x = mc.an_giang.ag_xem(5000)
        self.assertEqual((x['hd']['xa-vinh-hau'], x['pl']['xa-vinh-hau']['hd']), ([{'id': 1, 'ten': 'HĐ thu mua xã Vĩnh Hậu.pdf'}], 1))
        self.assertIn('chot-theo-hd', [d['ma'] for d in x['dx']])
        mc.an_giang.ag_tick(5000)
        with open(os.path.join(self.ban['An'], '_hop-thu', 'an-giang-tt.json'), encoding='utf-8') as fh:
            j = json.load(fh)
        self.assertNotIn('HĐ thu mua', json.dumps(j, ensure_ascii=False))                         # bàn chỉ thấy số file, không thấy tên
        self.assertEqual(j['pl']['xa-vinh-hau']['hd'], 1)

    def test_noi_app_cu_mot_lan_khong_giu_mat_khau(self):
        lam_moi, goi = ['r-1'], []

        def gia(url, du_lieu=None, dau=None, cach=None, het=20):
            goi.append(url.split('?')[-1] if '/auth/' in url else cach)
            if 'grant_type=password' in url:
                if du_lieu['password'] != 'dung':
                    raise ValueError('đăng nhập không được: sai email hay mật khẩu trong an-giang.khoa.')
                return {'access_token': 'tok-1', 'refresh_token': lam_moi[-1], 'expires_in': 3600, 'user': {'id': 'uid-1'}}
            if 'grant_type=refresh_token' in url:
                if du_lieu['refresh_token'] != lam_moi[-1]:
                    raise urllib.error.HTTPError(url, 400, 'bad', {}, None)
                lam_moi.append('r-%d' % (len(lam_moi) + 1))
                return {'access_token': 'tok-%d' % len(lam_moi), 'refresh_token': lam_moi[-1], 'expires_in': 3600, 'user': {'id': 'uid-1'}}
            return None if cach == 'POST' else []
        mc.an_giang._ag_goi = gia
        self.assertIn('sai email', srv.act({'do': 'ag_cu_noi', 'email': 'baolongscrap@gmail.com', 'mat_khau': 'sai'})['error'])
        self.assertFalse(os.path.exists(srv.AG_KHOA))
        self.assertEqual(mc.an_giang._AG_PHIEN['url'], 'https://abc.supabase.co')            # địa chỉ lấy từ trang cấu hình công khai của app cũ
        r = srv.act({'do': 'ag_cu_noi', 'email': 'baolongscrap@gmail.com', 'mat_khau': 'dung'})
        self.assertEqual(r, {'msg': 'Đã nối với app cũ. Hai bên tự khớp mỗi nửa phút.'})
        with open(srv.AG_KHOA, encoding='utf-8') as fh:
            k = fh.read()
        self.assertNotIn('dung', k)                                                           # không giữ mật khẩu
        self.assertEqual(json.loads(k), {'email': 'baolongscrap@gmail.com', 'lam_moi': 'r-1'})
        self.assertTrue(mc.an_giang.AG_SB['bat'])
        mc.an_giang._AG_PHIEN.pop('tok')                                                     # máy chủ bật lại: chỉ còn file khoá
        mc.an_giang._AG_PHIEN.pop('lam_moi')
        mc.an_giang.ag_cu_tick(time.time())
        with open(srv.AG_KHOA, encoding='utf-8') as fh:
            self.assertEqual(json.load(fh)['lam_moi'], 'r-2')                                 # mã gia hạn đổi mỗi lần dùng: ghi lại
        self.assertEqual(mc.an_giang.AG_SB['loi'], '')
        lam_moi.append('r-khac')                                                              # mã bị thu hồi bên Supabase
        mc.an_giang._AG_PHIEN.pop('tok')
        mc.an_giang.ag_cu_tick(time.time())
        self.assertIn('nối lại', mc.an_giang.AG_SB['loi'])
