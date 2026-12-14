# -*- coding: utf-8 -*-
"""B105: page Facebook dễ tìm, dễ liên hệ. Rà hồ sơ page (sửa qua Graph được thì sửa, kèm nhật ký trước/sau; không được thì thành việc chủ bấm),
mỗi tuần một video Reel hỏi đáp trả lời câu khách hay hỏi, mỗi ngày một lượt kiểm câu trả lời đã gửi (lời dặn chỉnh mẫu vào lời dặn soạn trả lời),
thẻ Khách hỏi hôm nay. Graph API, Claude đều giả: không gọi mạng thật, không sửa page thật."""
import json

from khung import *  # noqa: F401,F403
import test_b95_truyen_thong as b95
import test_b101_reels as b101
from thienkhu import hoi_dap as hd, reels
from thienkhu.phong import facebook as fbm, khach_hoi as pkh, khach_y_te as pky, website as ws

NOW = time.mktime((2026, 12, 15, 10, 0, 0, 0, 0, -1))
HS = {'ten': 'Page ví dụ', 'gioi_thieu': 'ACT LOCALLY, IMPACT GLOBALLY\n•Tiêu Hủy Hồ Sơ', 'mo_ta': '', 'sdt': '+84876789252', 'web': 'http://vi-du.vn/',
      'dia_chi': 'Số 1 Đường Ví Dụ, Rạch Giá', 'danh_muc': '', 'gio': False}


def tt_hs(graph=None):
    p, g, goi, d = b95.tt_moi(graph=graph)
    p.nhat_ky_hs = os.path.join(d, 'facebook-ho-so.json')
    return p, g, d


def post_page(g):
    return [x for x in g.goi_ds if x[0] == 'POST' and x[1] == '/' + b95.PAGE]


class HoSoPageB105(unittest.TestCase):
    def test_de_xuat_chi_dung_du_kien_co_san(self):
        dx = hd.de_xuat(HS, '', 'https://vi-du.vn')
        chu = dx['about'] + '\n' + dx['description']
        for x in hd.KHU_VUC + hd.DICH_VU:
            self.assertIn(x.lower(), chu.lower())
        self.assertLessEqual(len(dx['about']), hd.GIOI_THIEU_TOI_DA)
        self.assertIn('087.678.9252', dx['about'])                      # số lấy từ hồ sơ page khi chưa đặt hotline
        self.assertIn('zalo.me/0876789252', dx['description'])
        self.assertTrue(dx['description'].startswith('ACT LOCALLY, IMPACT GLOBALLY.'))     # giữ khẩu hiệu chủ đã đặt
        self.assertEqual(dx['website'], 'https://vi-du.vn')
        self.assertNotRegex(chu, r'(?i)giấy phép|chứng nhận|chứng chỉ|ISO|Số 1 Đường')     # không bịa giấy phép, không ghi lại địa chỉ
        self.assertEqual(hd.de_xuat(dict(HS, sdt=''), '', 'https://vi-du.vn'), {})       # không có số thì không đoán

    def test_ra_tung_muc_va_viec_chu(self):
        m = {x['ten']: x['tt'] for x in hd.ra(HS, '', 'https://vi-du.vn')}
        self.assertEqual((m['Số điện thoại'], m['Website'], m['Zalo'], m['Mô tả'], m['Danh mục'], m['Giờ mở cửa']), ('ok', 'sua', 'sua', 'sua', 'chu', 'chu'))
        v = ' '.join(hd.viec_chu(HS, {'description': 'Chữ mô tả đề xuất'}))
        self.assertIn('Giờ mở cửa', v)
        self.assertIn('Danh mục', v)
        self.assertIn('Chữ mô tả đề xuất', v)
        self.assertNotIn('Giờ mở cửa', ' '.join(hd.viec_chu(dict(HS, gio=True, danh_muc='Trung tâm tái chế'))))

    def test_sua_qua_graph_kem_nhat_ky_va_chi_tu_thu_mot_lan(self):
        p, g, d = tt_hs()
        p.kiem(None, NOW)
        po = post_page(g)
        self.assertEqual(sorted(k for x in po for k in x[3]), ['about', 'description'])     # website của page giả đã đúng: không sửa
        self.assertTrue(all(len(x[3]) == 1 for x in po))                                     # mỗi trường một lần gọi
        with open(p.nhat_ky_hs, encoding='utf-8') as f:
            nk = json.load(f)
        self.assertEqual(nk[-1]['truoc']['about'], b95.HO_SO['about'])
        self.assertEqual(set(nk[-1]['sau']), {'about', 'description'})
        self.assertNotIn(b95.MA_PAGE, json.dumps(nk))                 # mã Page không vào nhật ký
        p.kiem(None, NOW + 7 * 3600)               # page giả vẫn trả hồ sơ cũ: cùng bản đề xuất thì không tự thử lại
        self.assertEqual(len(post_page(g)), 2)
        r = p.lam('fb_hs_sua', {})                 # chủ bấm thì thử lại
        self.assertEqual(len(post_page(g)), 4)
        self.assertIn('Đã sửa hồ sơ page', r['msg'])
        r = p.lam('fb_hs_hoan', {})
        self.assertIn('Đã đưa hồ sơ page về chữ trước', r['msg'])
        self.assertIn({'description': ''}, [x[3] for x in post_page(g)[4:]])
        self.assertIn({'about': b95.HO_SO['about']}, [x[3] for x in post_page(g)[4:]])
        self.assertTrue(p.ho_so_ra()['nhat_ky'][0]['hoan'])
        self.assertIn('fb_hs_sua', [x[0] for x in p.lenh({})])

    def test_facebook_khong_cho_sua_thi_thanh_viec_chu(self):
        p, g, d = tt_hs()
        g.loi[('POST', '/' + b95.PAGE)] = fbm.LoiFB('(#200) Permissions error', 200)
        p.kiem(None, NOW)
        v = ' '.join(p.ho_so_ra()['viec_chu'])
        self.assertIn('Facebook không cho máy chủ sửa', v)
        self.assertIn(hd.de_xuat(p._doc()['ho_so'], '', p.web)['about'], v)
        with open(p.nhat_ky_hs, encoding='utf-8') as f:
            self.assertIn('lỗi 200', f.read())

    def test_khong_co_nhat_ky_thi_khong_sua(self):
        p, g, goi, d = b95.tt_moi()
        p.kiem(None, NOW)
        self.assertEqual(post_page(g), [])
        self.assertTrue(p.ho_so_ra()['muc'])


class HoiDapB105(unittest.TestCase):
    def test_cau_hoi_lam_sach_bo_trung_khong_lay_ten_co_so(self):
        bl = [{'chu': 'Cho hỏi giá nhôm bao nhiêu, gọi 0901 234 567 hay mail a@b.vn nha', 'luc': NOW - 60, 'khach_hoi': True},
              {'chu': 'Cho hỏi giá nhôm bao nhiêu, gọi hay mail nha', 'luc': NOW - 120, 'khach_hoi': True},
              {'chu': 'Đẹp quá', 'luc': NOW - 30, 'khach_hoi': False}]
        ds = hd.cau_hoi(bl, [{'ma': 'web-1', 'ten': 'Nha khoa Ánh Dương', 'loai': 'Nha khoa', 'luc': NOW - 600}], NOW)
        self.assertEqual(len(ds), 2)
        self.assertNotRegex(' '.join(ds), r'0901|a@b|Ánh Dương')
        self.assertIn('Nha khoa cần thu gom', ds[1])

    def test_chon_cau_khach_truoc_roi_cau_chung(self):
        self.assertEqual(hd.chon_cau(['Câu khách A?'], []), 'Câu khách A?')
        self.assertEqual(hd.chon_cau(['Câu khách A?'], ['Câu khách A?']), hd.CAU_CHUNG[0])
        self.assertEqual(hd.chon_cau([], list(hd.CAU_CHUNG) + [hd.CAU_CHUNG[0]]), hd.CAU_CHUNG[1])     # đều làm rồi: câu làm lâu nhất

    def test_moi_tuan_mot_video_hoi_dap(self):
        p, g, goi, the, d = b101.reel_moi()
        p.kiem(None, NOW)
        with p._khoa:
            so = p._doc()
            so['bl'].append({'id': '1_2', 'chu': 'Phế liệu sắt có cần chặt nhỏ không, số mình 0901234567', 'luc': time.time() - 60, 'khach_hoi': True, 'tt': 'da-gui'})
            p._ghi(so)
        for _ in range(4):
            p.soan(time.time(), tay=True)
            b101.cho_dung(p)
        nk = b101.nk_cua(d)['bai']
        hdp = [x for x in nk if x.get('hoi_dap')]
        self.assertEqual(len(hdp), 1)
        self.assertEqual((hdp[0]['chu_de'], hdp[0]['loai']), ('hoi-dap', 'kien-thuc'))
        self.assertTrue(any(x['chu_de'] in reels.Y_TE for x in nk))          # video y tế mỗi tuần của B102 vẫn giữ
        loi = next(x for x in goi if 'bài hỏi đáp' in x)
        self.assertIn('Phế liệu sắt có cần chặt nhỏ không', loi)
        self.assertNotIn('0901234567', loi)
        b = next(x for x in p._doc()['bai'] if x.get('chu_de') == 'hoi-dap')
        self.assertEqual((b['media'], b['video']['tt']), ('video', 'xong'))     # bài hỏi đáp có video


class KiemTraLoiB105(unittest.TestCase):
    BL = [{'id': '1_9', 'chu': 'Giá đồng bao nhiêu vậy?', 'luc': NOW - 3600, 'khach_hoi': True, 'tt': 'da-gui', 'nhap': 'Cảm ơn anh/chị. Vui lòng liên hệ hotline.',
           'tra_loi': 'Dạ anh nhắn page giúp em loại đồng và khối lượng nha, em báo giá liền.', 'luc_gui': NOW - 1800},
          {'id': '1_8', 'chu': 'Có thu mua ở Rạch Giá không', 'luc': NOW - 600, 'khach_hoi': True, 'tt': 'moi'}]
    KY = [{'ma': 'web-1', 'ten': 'Nha khoa A', 'loai': 'Nha khoa', 'tt': 'da-lh', 'tra_loi': 'Chào nha khoa, bên em đã nhận yêu cầu.', 'luc': NOW - 300, 'luc_tt': NOW - 200}]

    def test_loc_loi_dan(self):
        self.assertTrue(hd.loc_dan('Viết như người thật, bớt câu khách sáo'))
        for x in ('Ghi giá 5.000 đồng/kg', 'Nhắc giấy phép môi trường', 'Mời gọi 0876789252', 'Dẫn https://vi-du.vn', 'ngắn'):
            self.assertEqual(hd.loc_dan(x), '', x)
        cham, dan = hd.doc_kiem(json.dumps({'cham': [{'ma': 'bl:1_9', 'danh_gia': 'cung', 'ly': 'rập khuôn'}, {'ma': 'la', 'danh_gia': 'dat'},
                                                     {'ma': 'ky:web-1', 'danh_gia': 'xau'}],
                                            'loi_dan': ['Hỏi lại loại hàng và khối lượng thay vì chỉ mời gọi hotline', 'Báo giá 9 triệu']}), {'bl:1_9', 'ky:web-1'})
        self.assertEqual(cham, {'bl:1_9': ('cung', 'rập khuôn')})
        self.assertEqual(dan, ['Hỏi lại loại hàng và khối lượng thay vì chỉ mời gọi hotline'])

    def kh(self, tra):
        hoi = []
        k = pkh.KhachHoi(os.path.join(tempfile.mkdtemp(dir=TMP), 'khach-hoi.json'), bl=lambda: self.BL, ky=lambda: self.KY,
                         nghi=lambda loi: hoi.append(loi) or (tra, ''))
        return k, hoi

    def test_moi_ngay_kiem_cau_da_gui_va_chinh_mau(self):
        tra = json.dumps({'cham': [{'ma': 'bl:1_9', 'danh_gia': 'dat', 'ly': 'tự nhiên'}, {'ma': 'ky:web-1', 'danh_gia': 'cung', 'ly': 'ngắn quá, chưa hỏi khối lượng'}],
                          'loi_dan': ['Tin Zalo nên hỏi lại khối lượng và lịch thu gom khách muốn']}, ensure_ascii=False)
        k, hoi = self.kh(tra)
        tt = k.kiem(None, NOW)
        self.assertTrue(tt['can'])
        self.assertEqual(k.hen(tt, NOW), ['hd_kiem'])
        self.assertNotIn('Giá đồng', json.dumps([tt, k.bao_cao(tt), k.can_de_y(tt, NOW)], ensure_ascii=False))     # chữ khách chỉ qua hd_xem
        r = k.lam('hd_kiem', tt)
        self.assertIn('1 đạt', r['msg'])
        self.assertIn('Dạ anh nhắn page', hoi[0])                     # câu thật đã gửi được đem chấm
        self.assertEqual(k.loi_dan(), ['Tin Zalo nên hỏi lại khối lượng và lịch thu gom khách muốn'])
        tt = k.kiem(tt, time.time())
        self.assertFalse(tt['can'])                                    # đã kiểm hết, lại vừa thử
        self.assertEqual(k.lam('hd_kiem', tt)['msg'], 'Không có câu trả lời mới để kiểm.')
        x = k.lam('hd_xem', tt)['hd']
        self.assertEqual(sorted(c['danh_gia_chu'] for c in x['cham']), ['Cứng nhắc', 'Đạt'])
        hn = hd.hom_nay(self.BL, self.KY, NOW)
        self.assertEqual(len(hn), 3)
        self.assertEqual([h['tt'] for h in hn].count('Chờ trả lời'), 1)
        self.assertIn('Đã bỏ lời dặn', k.lam('hd_bo_dan', tt, '1')['msg'])
        self.assertEqual(k.loi_dan(), [])
        self.assertIn('error', k.lam('hd_bo_dan', tt, '1'))

    def test_claude_hong_khong_lap_trong_ngay(self):
        k, hoi = self.kh('xin lỗi')
        self.assertIn('error', k.lam('hd_kiem', {}))
        self.assertFalse(k.kiem(None, time.time())['can'])
        self.assertEqual(k.loi_dan(), [])

    def test_loi_dan_vao_soan_tra_loi_ca_hai_phan(self):
        p, g, goi, d = b95.tt_moi(tra=(json.dumps({'tra_loi': []}), ''))
        p.dan_tl = lambda: ['Hỏi lại loại hàng trước khi mời gọi', 'Gọi số 0876789252']
        p.kiem(None, NOW)
        with p._khoa:
            so = p._doc()
            so['bl'].append({'id': '3_4', 'chu': 'giá sắt?', 'luc': time.time(), 'khach_hoi': True, 'tt': 'moi', 'nhap': ''})
            p._ghi(so)
        p.soan_tra_loi()
        self.assertIn('Hỏi lại loại hàng trước khi mời gọi', goi[-1])
        self.assertNotIn('Gọi số 0876789252', goi[-1])                 # lời dặn không qua bộ lọc thì không dùng
        hoi = []
        k = pky.KhachYTe(os.path.join(tempfile.mkdtemp(dir=TMP), 'k.json'), nghi=lambda loi: hoi.append(loi) or ('', 'hỏng'), dan=lambda: ['Viết ngắn, bớt chào hỏi'])
        ma = 'web-' + '0' * 36
        k._sua(lambda so: so['ds'].append({'ma': ma, 'ten': 'Nha khoa B', 'tt': 'moi'}))
        k.dang += 1
        k._soan([ma], {})
        self.assertIn('Viết ngắn, bớt chào hỏi', hoi[0])


class NoiB105(unittest.TestCase):
    def test_website_dan_lenh_va_xem(self):
        k = pkh.KhachHoi(os.path.join(tempfile.mkdtemp(dir=TMP), 'kh.json'))
        w = ws.Website(os.path.join(tempfile.mkdtemp(dir=TMP), 'w.json'), hd=k)
        self.assertIn('hd_kiem', [x[0] for x in w.lenh({})])
        self.assertIn('hd', w.lam('hd_xem', {}))
        self.assertIn('hd', w.dau())
        self.assertIn('hd', w.xem({}))

    def test_may_chu_noi_du(self):
        self.assertIs(mc.phong.WEBSITE.hd, mc.phong.KHACH_HOI)
        self.assertTrue(mc.phong.TRUYEN_THONG.nhat_ky_hs.endswith('facebook-ho-so.json'))
        self.assertIsNotNone(mc.phong.KHACH_HOI.nghi)
        self.assertIs(mc.phong.KHACH_HOI.ky.__self__, mc.phong.KHACH_Y_TE)

    def test_man_co_hai_the(self):
        with io.open(os.path.join(GOC, 'van-phong', 'src', 'host-moi', 'man', 'website-seo.js'), encoding='utf-8') as f:
            js = f.read()
        for x in ('Khách hỏi hôm nay', 'Hồ sơ Facebook', "'hd-kiem':'hd_kiem'", "'hs-sua':'fb_hs_sua'", "'hs-hoan':'fb_hs_hoan'"):
            self.assertIn(x, js)
