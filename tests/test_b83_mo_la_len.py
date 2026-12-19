# -*- coding: utf-8 -*-
"""B83: mở Bàn Việc là lên bản mới nhất. Phiếu phát hành ghi toi_thieu = số bản vừa phát, nên mọi bản mới đều bắt buộc. Cửa sổ vừa mở thì
xét ngay và thay ngay (màn Đang cập nhật khoá trang); đang mở từ trước thì đếm ngược 60 giây, không có Để sau; việc đang chạy thì chờ xong;
hỏng thì thử lại sau 1 phút, 3 lần hỏng thì cho dùng tiếp và trang điều hành báo; mất nối công ty thì dùng tiếp bản đang có."""
from khung import *  # noqa: F401,F403
from unittest import mock  # noqa: E402
import khoi_dong  # noqa: E402

_LAM = khoi_dong.lam_cap_nhat


def doc_chu(*p):
    with open(os.path.join(GOC, *p), encoding='utf-8') as f:
        return f.read()


class B83Nen(unittest.TestCase):
    def setUp(self):
        cu = dict(giao_dien.S)
        self.addCleanup(lambda: (giao_dien.S.clear(), giao_dien.S.update(cu)))
        for k in ('ban_moi_tu', 'dem_tu', 'de_sau_luc', 'hoan_toi', 'xem_luc', 'mo_luc', 'xet_ngay', 'hong', 'dang_cap', 'dang_tai', 'tai_tu', 'bat_buoc'):
            giao_dien.S.pop(k, None)
        self.d = tempfile.mkdtemp(prefix='b83-', dir=TMP)
        self.addCleanup(shutil.rmtree, self.d, True)
        self.p = os.path.join(self.d, 'Tram.exe')
        self.addCleanup(setattr, tram, 'PHIEN_BAN', tram.PHIEN_BAN)
        tram.PHIEN_BAN = 138
        viet(os.path.join(self.d, 'phien-ban.json'), json.dumps({'sha256': 'a' * 64, 'size': 1, 'phien_ban': 139, 'toi_thieu': 139}))
        self.goi = []
        p = mock.patch.object(khoi_dong, 'lam_cap_nhat', lambda tim, d, **k: self.goi.append((tim(), k.get('lai'))) or True)
        p.start()
        self.addCleanup(p.stop)

    def chay(self, now):
        with mock.patch.object(khoi_dong.time, 'time', lambda: now):
            return khoi_dong.tu_cap_nhat(self.p, 'ban')


class B83MoLaLen(B83Nen):
    def test_ban_138_phieu_139_la_bat_buoc(self):
        self.assertTrue(khoi_dong.ban_bat_buoc(self.p))

    def test_khong_ai_mo_thi_thay_ngay(self):
        self.assertTrue(self.chay(time.time()))
        self.assertEqual(self.goi, [(self.p, 60)])

    def test_vua_mo_cua_so_thi_thay_ngay_khong_dem(self):
        now = time.time()
        giao_dien.S.update(xem_luc=now, mo_luc=now - 5)
        self.assertTrue(self.chay(now))
        self.assertEqual(len(self.goi), 1)

    def test_dang_mo_tu_truoc_thi_dem_60_giay(self):
        now = time.time()
        giao_dien.S.update(xem_luc=now, mo_luc=now - 600)
        self.assertFalse(self.chay(now))
        self.assertEqual(giao_dien.S['dem_tu'], now)
        giao_dien.S['xem_luc'] = now + 59
        self.assertFalse(self.chay(now + 59))
        giao_dien.S['xem_luc'] = now + 60
        self.assertTrue(self.chay(now + 60))
        self.assertEqual(len(self.goi), 1)
        self.assertEqual(giao_dien.S['dem_tu'], 0)

    def test_hong_hai_lan_thi_lan_ba_hen_nua_gio(self):
        giao_dien.S['hong'] = 2
        self.chay(time.time())
        self.assertEqual(self.goi[-1][1], 1800)

    def test_xet_ngay_khi_mo_va_khi_dem_xong(self):
        S, now = {}, time.time()
        self.assertFalse(khoi_dong.xet_ban(S, 7, now))
        self.assertTrue(khoi_dong.xet_ban(S, 20, now))
        S['xet_ngay'] = True
        self.assertTrue(khoi_dong.xet_ban(S, 7, now))
        self.assertNotIn('xet_ngay', S)                       # chỉ một lần
        S['dem_tu'] = now - 60
        self.assertTrue(khoi_dong.xet_ban(S, 7, now))
        self.assertTrue(khoi_dong.xet_ban({'dang_tai': 139}, 30, now))

    def test_api_state_cua_so_vua_mo_bat_xet_ngay(self):
        self.assertIn("S.update(mo_luc=now, xet_ngay=True)", doc_chu('tram', 'giao_dien.py'))
        self.assertIn('xet_ban(giao_dien.S, dem, time.time()) or (noi and not noi_cu)', doc_chu('tram', 'khoi_dong.py'))

    def test_ban_thi_thu_lai_sau_mot_phut_khong_tinh_hong(self):
        # B137: bước dừng quá hạn (việc dở, lượt Drive) chỉ là máy bận: không đếm hỏng, không hẹn nửa giờ
        with mock.patch.object(khoi_dong, 'buoc_dung', lambda *a: False), mock.patch.object(khoi_dong, '_nha', lambda g: None), \
                mock.patch.object(khoi_dong, '_o', lambda t: os.path.join(self.d, 'khong-co-' + t)):
            self.assertFalse(_LAM(lambda: self.p, 'ban', lai=1800))
        self.assertNotIn('hong', giao_dien.S)
        self.assertAlmostEqual(giao_dien.S['ban_moi_tu'], time.time() + 60, delta=5)

    def test_hong_thi_dem_hong_va_bo_khoa(self):
        with mock.patch.object(khoi_dong, 'buoc_dung', lambda *a: True), mock.patch.object(khoi_dong, 'cap_nhat', lambda *a: False), \
                mock.patch.object(khoi_dong, '_nha', lambda g: None), mock.patch.object(khoi_dong, '_o', lambda t: os.path.join(self.d, 'khong-co-' + t)):
            self.assertFalse(_LAM(lambda: self.p, 'ban', lai=60))
        self.assertEqual(giao_dien.S['hong'], 1)
        self.assertNotIn('dang_cap', giao_dien.S)
        self.assertAlmostEqual(giao_dien.S['ban_moi_tu'], time.time() + 60, delta=5)


class B83KhoaTrang(B83Nen):
    def test_dang_cap_thi_khoa_ghi_viec_dang_cho(self):
        giao_dien.S['dang_cap'] = {'so': 139, 'buoc': 'cho', 'cho': 'việc “Rà hợp đồng”'}
        c = giao_dien.cap_xem(giao_dien.S, time.time())
        self.assertTrue(c['khoa'])
        self.assertEqual((c['so'], c['buoc']), (139, 'cho'))
        self.assertIn('Rà hợp đồng', c['cho'])

    def test_hong_ba_lan_thi_khong_khoa(self):
        giao_dien.S.update(dang_cap={'so': 139, 'buoc': 'cho', 'cho': ''}, hong=3)
        self.assertFalse(giao_dien.cap_xem(giao_dien.S, time.time())['khoa'])

    def test_dang_tai_khoa_toi_da_10_phut(self):
        now = time.time()
        khoi_dong.dang_tai(giao_dien.S, None, 139, now)
        self.assertEqual(giao_dien.S['dang_tai'], 139)
        self.assertTrue(giao_dien.cap_xem(giao_dien.S, now)['khoa'])
        self.assertFalse(giao_dien.cap_xem(giao_dien.S, now + 601)['khoa'])
        khoi_dong.dang_tai(giao_dien.S, self.p, 139, now)        # bản mới đã về trọn: thôi tải
        self.assertEqual((giao_dien.S['dang_tai'], giao_dien.S['tai_tu']), (0, 0))
        khoi_dong.dang_tai(giao_dien.S, None, 138, now)          # máy chủ phát đúng bản đang chạy
        self.assertEqual(giao_dien.S['dang_tai'], 0)

    def test_mat_noi_thi_dung_tiep(self):
        self.assertFalse(giao_dien.cap_xem(giao_dien.S, time.time())['khoa'])
        self.assertIn('Chưa nối được công ty để kiểm bản mới', doc_chu('van-phong', 'src', 'ban-viec', 'man', 'cap-nhat.js'))

    def test_viec_dang_lam(self):
        viet(os.path.join(self.d, tram.HOP_THU, 'dang-lam', 'claude-1', 'Ra hop dong.md'), 'x')
        self.assertEqual(khoi_dong.viec_dang_lam(self.d), 'Ra hop dong')
        self.assertEqual(khoi_dong.viec_dang_lam(os.path.join(self.d, 'khong-co')), '')

    def test_ly_chua_len(self):
        self.assertEqual(khoi_dong.ly_chua_len({'ban_moi_so': 139, 'dang_cap': {'cho': 'việc x'}})['ly'], 'cho-viec')
        self.assertEqual(khoi_dong.ly_chua_len({'dang_tai': 139})['ly'], 'dang-tai')
        self.assertEqual(khoi_dong.ly_chua_len({'ban_moi_so': 139, 'hong': 2}), {'ly': 'hong', 'hong': 2, 'moi': 139})
        self.assertIsNone(khoi_dong.ly_chua_len({}))
        for ly in ('cho-viec', 'dang-thay', 'dang-tai', 'dem-nguoc', 'hong', 'cho-xet'):
            self.assertIn(ly, mien.LY_CHUA_LEN)


class B83KhongDeSau(unittest.TestCase):
    def test_trang_khong_co_huy_khi_bat_buoc(self):
        js = doc_chu('van-phong', 'src', 'ban-viec', 'man', 'cap-nhat.js')
        self.assertIn("(t.bat_buoc?'':'<button type=\"button\" class=\"dna-nut\" data-lam=\"de-sau\">Huỷ</button>')", js)
        self.assertIn("if S.get('bat_buoc'):", doc_chu('tram', 'giao_dien.py'))

    def test_toi_thieu_tu_bang_so_ban(self):
        for p in (('cong-cu', 'phat-hanh.py'), ('tram', 'dong_goi.py')):
            self.assertIn("'toi_thieu': tram.PHIEN_BAN", doc_chu(*p), p)
        self.assertGreaterEqual(tram.PHIEN_BAN, 140)
        self.assertIn(tram.PHIEN_BAN, tram.THAY_DOI)


class B83MayChuB83(unittest.TestCase):
    def test_loc_may_nay_cap_nhat(self):
        j = {'phien_ban': 138, 'cap_nhat': {'ly': 'cho-viec', 'hong': 1, 'moi': 139}}
        self.assertEqual(hop_thu._loc_may_nay(j, 1)['cap_nhat'], {'ly': 'cho-viec', 'hong': 1, 'moi': 139})
        self.assertNotIn('cap_nhat', hop_thu._loc_may_nay({'phien_ban': 138, 'cap_nhat': {'ly': '<script>'}}, 1))

    def test_dong_ban_tren_the_ban(self):
        self.assertIn('bản mới nhất', mien.ban_viec_dong({'ban': 139}, 139))
        t = mien.ban_viec_dong({'ban': 138, 'cap_nhat': {'ly': 'cho-viec', 'hong': 0}}, 139)
        self.assertIn('chưa lên', t)
        self.assertIn('chờ trợ lý làm xong việc đang dở', t)
        self.assertIn('máy tắt', mien.ban_viec_dong(None, 139))
        self.assertIn('ban_viec_dong', doc_chu('van-phong', 'thienkhu', 'may_chu', 'web.py'))
        self.assertIn('u.ban_viec', doc_chu('van-phong', 'src', 'host-moi', 'man', 'ban-lam-viec.js'))

    def test_can_de_y_ban_vua_ra_chi_bao_hong_ba_lan(self):
        st = [{'name': 'An', 'may_nay': {'ban': 138}}, {'name': 'Binh', 'may_nay': {'ban': 138, 'cap_nhat': {'ly': 'hong', 'hong': 3}}}]
        self.assertEqual([w['ai'] for w in mien.duoi_toi_thieu_can_de_y(st, 139)], ['An', 'Binh'])
        w = mien.duoi_toi_thieu_can_de_y(st, 139, moi_ra=True)
        self.assertEqual([x['ai'] for x in w], ['Binh'])
        self.assertEqual(w[0]['muc'], mien.CAO)

    def test_kenh_ke_ban_moi(self):
        self.assertIn("'ban_moi': (hop_thu.ban_phat_hanh(mc.phat_hanh.PH_DIR) or {}).get('phien_ban', 0)",
                      doc_chu('van-phong', 'thienkhu', 'may_chu', 'kenh_ban.py'))
        self.assertIn("KT['ban_moi'] = bm if type(bm) is int", doc_chu('tram', 'kenh.py'))



class B83GhiChuVideo(unittest.TestCase):
    """Chủ 18:00: ghi chú rõ "Xem hết video hướng dẫn mới vào được màn Kỹ năng." trên lớp video, kèm "Đã xem x/y đoạn";
    lối vào (Thêm, gợi ý của ô hỏi) ghi "Cần xem hết video hướng dẫn" khi chưa xem hết; xem hết thì ẩn."""
    def test_lop_video_co_ghi_chu_va_so_doan(self):
        kn = doc_chu('van-phong', 'src', 'ban-viec', 'man', 'ky-nang.js')
        self.assertIn('Xem hết video hướng dẫn mới vào được màn Kỹ năng.', kn)
        self.assertIn("'Đã xem '+x+'/'+y+' đoạn'", kn)
        self.assertIn('bb.doan(ds.filter((c,i)=>cuoi(i)<=xa+1).length,ds.length)', doc_chu('van-phong', 'src', 'ban-viec', 'man', 'video.js'))

    def test_loi_vao_ghi_chu_khi_chua_xem_het(self):
        kn = doc_chu('van-phong', 'src', 'ban-viec', 'man', 'ky-nang.js')
        self.assertIn("return v&&v.xong===false?'Cần xem hết video hướng dẫn':''", kn)
        vo = doc_chu('van-phong', 'src', 'ban-viec', 'vo.js')
        self.assertIn('HM.esc(o.nhan)+voGhi(o,t)', vo)
        self.assertIn("Kỹ năng của trợ lý'+voGhi(HM.man['ky-nang'])", vo)
        html = doc_chu('van-phong', 'ban-viec.html')
        self.assertIn('Cần xem hết video hướng dẫn', html)


if __name__ == '__main__':
    unittest.main()


class B137ChungCuaKenh(unittest.TestCase):
    def test_ban_moi_tim_ca_cho_kenh_chep_chung_ve(self):
        # B137: c['chung'] trỏ vào thư mục Syncthing cũ; kênh bàn chép Chung về cạnh thư mục làm việc: vẫn thấy bản mới ở đó
        d = tempfile.mkdtemp(prefix='b137-', dir=TMP)
        self.addCleanup(shutil.rmtree, d, True)
        tm = os.path.join(d, 'ThienKhu')
        kenh_chung = os.path.join(d, 'Chung', 'Claude', khoi_dong.BAN_MOI)
        xem = []

        def ban_trong(p):
            xem.append(os.path.normcase(p))
            return (os.path.join(p, 'Tram.exe'), 155) if os.path.normcase(p) == os.path.normcase(kenh_chung) else None
        with mock.patch.object(khoi_dong, '_ban_trong', ban_trong), mock.patch.object(khoi_dong.sys, 'frozen', True, create=True):
            self.assertEqual(khoi_dong.ban_moi(os.path.join(d, 'cu', 'Chung', 'Claude'), tm), os.path.join(kenh_chung, 'Tram.exe'))
            xem.clear()
            khoi_dong.ban_moi(os.path.join(d, 'Chung', 'Claude'), tm)       # trùng chỗ: không xét hai lần
            self.assertEqual(xem.count(os.path.normcase(kenh_chung)), 1)
