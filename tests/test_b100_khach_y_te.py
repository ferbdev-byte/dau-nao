# -*- coding: utf-8 -*-
"""B100: khách hợp đồng chất thải y tế. Quy tắc thuần (thienkhu/khach_y_te.py), phần Khách y tế trong phòng Website (phong/khach_y_te.py): khách gửi
form Nhận báo giá vào danh sách với trạng thái Mới, khách tự liên hệ và lên mục Cần để ý; đợt tìm tối đa 50 cơ sở, mỗi ngày một đợt; mẫu tin chỉ để chép.
Trạng thái lên trang chỉ có số đếm. Cổng /leads chỉ GET. Trang dịch vụ mới là trang đích của cụm chất thải ở bản đồ từ khoá B99. Nút mở trang ngoài
chạy được trong app (cầu nối pywebview). Mạng, cổng và bản đồ đều giả."""
import importlib.machinery
from unittest import mock

from khung import *  # noqa: F401,F403
from thienkhu import khach_y_te as ky, seo_ngay as sn
from thienkhu.phong import khach_y_te as pky, website as ws

NOW = 1797300000.0
LEAD = {'id': '0b6f1c3e-1111-4a2b-9c3d-123456789abc', 'name': 'Nha khoa Ánh Dương', 'phone': '0912 345 678', 'email': None, 'company': None,
        'service': 'Thu gom chất thải y tế cho phòng khám, nha khoa', 'status': 'NEW', 'createdAt': '2026-12-14T08:00:00.000Z',
        'message': 'Loại hình: Nha khoa\nĐịa chỉ: 12 Trần Phú, Rạch Giá\nKhối lượng ước tính: khoảng 5 kg mỗi tuần\nGửi từ form Nhận báo giá, trang /thu-gom-chat-thai-y-te-an-giang'}
LIEN_HE = {'id': '0b6f1c3e-2222-4a2b-9c3d-123456789abc', 'name': 'Nguyễn Văn A', 'phone': '0987654321', 'message': 'Cần bán sắt vụn', 'createdAt': '2026-12-14T09:00:00.000Z'}


def osm(n):
    return {'elements': [{'type': 'node', 'id': 1000 + i, 'tags': {'amenity': 'dentist' if i % 2 else 'clinic', 'name': 'Phòng khám số %d' % i,
                                                                    'phone': '+84 297 386 %04d' % i, 'addr:street': 'Đường %d' % i, 'operator': 'BS. Tên Người'}}
                         for i in range(n)] + [{'type': 'node', 'id': 9, 'tags': {'amenity': 'clinic'}}]}


class Cong:
    """Cổng /leads giả: trả lần lượt các câu trả lời đặt sẵn, ghi lại mốc hỏi."""
    def __init__(self, *tra):
        self.tra, self.hoi = list(tra), []

    def __call__(self, moc):
        self.hoi.append(moc)
        return self.tra.pop(0) if self.tra else (200, {'v': 1, 'leads': []})


def moi(cong=None, ban_do=None):
    d = tempfile.mkdtemp()
    return pky.KhachYTe(os.path.join(d, 'khach-y-te.json'), leads=cong, osm=ban_do or (lambda: osm(3))), d


def cho_xong(k):
    for _ in range(100):
        if not k.dang:
            return
        time.sleep(0.05)


class QuyTacB100(unittest.TestCase):
    def test_so_dien_thoai(self):
        self.assertEqual(ky.so_dt('+84 297 386 0001'), '02973860001')
        self.assertEqual(ky.so_dt('0912.345.678; 0913000000'), '0912345678')
        self.assertEqual(ky.so_dt('123'), '')

    def test_tu_osm_chi_lay_thong_tin_co_so(self):
        ds = ky.tu_osm(osm(2))
        self.assertEqual(len(ds), 2)            # chỗ không có tên bị bỏ
        self.assertEqual((ds[0]['loai'], ds[1]['loai']), ('Phòng khám', 'Nha khoa'))
        self.assertEqual(ds[0]['link'], 'https://www.openstreetmap.org/node/1000')
        self.assertEqual(ds[0]['nguon'], 'OpenStreetMap')
        self.assertNotIn('BS. Tên Người', json.dumps(ds, ensure_ascii=False))     # thẻ người vận hành không được lấy

    def test_them_dot_toi_da_50_khong_trung(self):
        ds = []
        self.assertEqual(ky.them_dot(ds, ky.tu_osm(osm(70)), NOW), ky.DOT)
        self.assertEqual(ky.them_dot(ds, ky.tu_osm(osm(70)), NOW), 20)
        self.assertEqual(ky.them_dot(ds, ky.tu_osm(osm(70)), NOW), 0)
        self.assertTrue(all(c['tt'] == 'chua' for c in ds))

    def test_tu_khach_chi_nhan_form_nhan_bao_gia(self):
        c = ky.tu_khach(LEAD)
        self.assertEqual((c['ten'], c['loai'], c['dia_chi'], c['sdt'], c['tt']), ('Nha khoa Ánh Dương', 'Nha khoa', '12 Trần Phú, Rạch Giá', '0912345678', 'moi'))
        self.assertEqual(c['khoi_luong'], 'khoảng 5 kg mỗi tuần')
        self.assertIn('/thu-gom-chat-thai-y-te-an-giang', c['nguon'])
        self.assertIsNone(ky.tu_khach(LIEN_HE))        # form liên hệ chung ghi tên người: không chép sang
        self.assertIsNone(ky.tu_khach(dict(LEAD, id='x')))

    def test_them_tay_phai_co_nguon_https(self):
        c, ly = ky.tu_tay('Phòng khám Minh Tâm | Phòng khám | 5 Lê Lợi | 0297 3861234 | https://maps.app.goo.gl/abc', NOW)
        self.assertEqual((c['nguon'], c['sdt'], ly), ('Google Maps', '02973861234', ''))
        self.assertIsNone(ky.tu_tay('A | B | C | D | https://www.facebook.com/pk', NOW)[0])       # tên quá ngắn
        self.assertEqual(ky.tu_tay('Phòng khám X | Khác |  |  | https://facebook.com/pkx', NOW)[0]['nguon'], 'Facebook')
        self.assertIsNone(ky.tu_tay('Phòng khám X | Khác | | | http://pkx.vn', NOW)[0])
        self.assertIsNone(ky.tu_tay('Phòng khám X | Khác | |', NOW)[0])

    def test_mau_tin_khong_gia_khong_giay_phep(self):
        m = ky.mau_tin({'ten': 'Nha khoa Ánh Dương'}, 'Công ty ví dụ', '0876789252', 'https://vi-du.test/thu-gom-chat-thai-y-te-an-giang')
        chu = ' '.join(m.values())
        for co in ('Nha khoa Ánh Dương', 'Công ty ví dụ', '0876789252', 'báo giá theo khối lượng', 'https://vi-du.test/thu-gom-chat-thai-y-te-an-giang'):
            self.assertIn(co, chu)
        for khong in ('giấy phép', 'chứng nhận', 'phạt', 'vnđ', 'VNĐ'):
            self.assertNotIn(khong, chu)
        self.assertNotRegex(chu, r'\d\s*(?:đ\b|đồng|nghìn|triệu|k\b)')        # không ghi giá


class PhanKhachYTe(unittest.TestCase):
    def test_khach_tu_lien_he_vao_danh_sach_va_bao_trong_app(self):
        cong = Cong((200, {'v': 1, 'leads': [LEAD, LIEN_HE]}))
        k, _ = moi(cong)
        truoc = k.kiem(None, NOW)
        self.assertEqual(k.hen(truoc, NOW), ['ky_keo'])
        r = k.lam('ky_keo', truoc)
        self.assertEqual(r['msg'], 'Có 1 khách mới tự liên hệ.')
        keo = k._sua(lambda so: so['keo_luc'], ghi=False)
        self.assertEqual(cong.hoi[0], pky._iso(keo - pky.DAU_LAY))       # lần đầu chỉ lấy 14 ngày
        tt = k.kiem(truoc, NOW)
        self.assertEqual(tt['dem']['moi'], 1)
        self.assertEqual(k.su_kien(truoc, tt, NOW), ['Khách y tế: có 1 khách mới tự liên hệ qua form Nhận báo giá trên website. Mở màn Khách y tế để gọi lại.'])
        self.assertEqual([(x['muc'], x['ma']) for x in k.can_de_y(tt, NOW)], [(pky.VUA, 'khach-y-te-moi')])
        chu = json.dumps([tt, k.the(tt, NOW), k.can_de_y(tt, NOW), k.bao_cao(tt), k.su_kien(truoc, tt, NOW)], ensure_ascii=False)
        for rieng in ('Ánh Dương', '0912', 'Trần Phú', 'Nguyễn Văn A'):
            self.assertNotIn(rieng, chu)          # trạng thái, thẻ, báo cáo, nhật ký: chỉ số đếm
        self.assertEqual(k.hen(tt, keo + 60), [])       # vừa kéo: một giờ sau mới kéo lại
        self.assertEqual(k.hen(tt, keo + pky.KEO_NHIP), ['ky_keo'])
        # lượt sau: mốc là giờ tạo mới nhất, cùng yêu cầu không vào hai lần
        cong.tra.append((200, {'v': 1, 'leads': [LEAD]}))
        k.lam('ky_keo', tt)
        self.assertEqual(cong.hoi[1], '2026-12-14T09:00:00.000Z')
        self.assertEqual(k.kiem(tt, NOW)['tong'], 1)

    def test_cong_chua_mo_hay_chua_co_khoa(self):
        k, _ = moi(Cong((0, None), (404, None), (500, None)))
        tt = k.kiem(None, NOW)
        self.assertIn('Chưa có khoá', k.lam('ky_keo', tt)['msg'])
        self.assertEqual(k.kiem(tt, NOW)['loi'], '')
        self.assertIn('error', k.lam('ky_keo', tt))
        self.assertIn('chưa mở', k.kiem(tt, NOW)['loi'])
        self.assertIn('error', k.lam('ky_keo', tt))
        self.assertEqual([x['ma'] for x in k.can_de_y(k.kiem(tt, NOW), NOW)], ['khach-y-te-loi'])
        k2, _ = moi(None)
        self.assertEqual(k2.hen(k2.kiem(None, NOW), NOW), [])      # chưa cấu hình hệ thống quản trị: không hỏi

    def test_dot_tim_toi_da_50_moi_ngay_mot_dot(self):
        goi = []
        k, _ = moi(None, lambda: goi.append(1) or osm(80))
        self.assertIn('msg', k.lam('ky_tim', {}))
        cho_xong(k)
        tt = k.kiem(None, NOW)
        self.assertEqual((tt['tong'], tt['dem']['chua'], len(goi)), (50, 50, 1))
        self.assertIn('Mỗi ngày chỉ tìm một đợt', k.lam('ky_tim', tt)['error'])
        self.assertEqual(len(goi), 1)
        x = k.xem()
        self.assertEqual(x['tim_kq'], 'Đợt tìm thêm 50 cơ sở mới.')
        self.assertIn('không phải do cơ sở tự đăng', x['luu_y'])

    def test_ban_do_loi_thi_bao_khong_lach(self):
        k, _ = moi(None, lambda: None)
        k.lam('ky_tim', {})
        cho_xong(k)
        self.assertIn('không lấy được', k.xem()['tim_kq'])
        self.assertIn('error', k.lam('ky_tim', {}))       # không thử lại ngay

    def test_doi_trang_thai_them_tay_mau_tin(self):
        k, _ = moi(Cong((200, {'v': 1, 'leads': [LEAD]})))
        k.lam('ky_keo', {})
        ma = 'web-' + LEAD['id']
        self.assertIn('error', k.lam('ky_tt', {}, ma + ':moi'))
        self.assertIn('error', k.lam('ky_tt', {}, ma + ':gi-do'))
        self.assertIn('error', k.lam('ky_tt', {}, '../x:ky'))
        self.assertIn('đã báo giá', k.lam('ky_tt', {}, ma + ':bao-gia')['msg'])
        self.assertEqual(k.kiem(None, NOW)['dem']['bao-gia'], 1)
        dong = 'Phòng khám Minh Tâm | Phòng khám | 5 Lê Lợi | 0297 3861234 | https://maps.app.goo.gl/abc'
        self.assertIn('Đã thêm', k.lam('ky_them', {}, dong)['msg'])
        self.assertIn('đã có', k.lam('ky_them', {}, dong)['msg'])
        r = k.lam('ky_mau', {}, ma, lien_he={'cong_ty': 'Công ty ví dụ', 'sdt': '0876789252', 'trang': 'https://vi-du.test/x'})
        self.assertIn('Nha khoa Ánh Dương', r['mau']['zalo'])
        self.assertIn('không gửi', r['msg'])
        self.assertIn('error', k.lam('ky_gui', {}, ma))           # không có lệnh gửi


class TrongPhongWebsiteB100(unittest.TestCase):
    def test_lenh_ky_qua_phong_website(self):
        k, d = moi(Cong((200, {'v': 1, 'leads': [LEAD]})))
        w = ws.Website(os.path.join(d, 'web.json'), ky=k, ten_cong_ty=lambda: 'Công ty ví dụ')
        tt = w.kiem(None, NOW)
        self.assertTrue(tt['ky']['co'])
        ten = [x[0] for x in w.lenh(tt)]
        for l in ('ky_xem', 'ky_keo', 'ky_tim', 'ky_them', 'ky_tt', 'ky_mau'):
            self.assertIn(l, ten)
        self.assertIn('ky_keo', w.hen(tt, NOW))
        w.lam('ky_keo', tt)
        tt = w.kiem(tt, NOW)
        the = w.the(tt, NOW)
        self.assertEqual((the['st'], the['pill'], the['text']), ('wait', 'Khách mới', '1 khách mới tự liên hệ'))
        self.assertIn('khach-y-te-moi', [x['ma'] for x in w.can_de_y(tt, NOW)])
        self.assertIn('Khách y tế:', w.bao_cao(tt))
        self.assertIn('ky', w.lam('ky_xem', tt))
        w._trang = [ws.TRANG_Y_TE]
        r = w.lam('ky_mau', dict(tt, goc='https://vi-du.test', gbp=[{'ma': 'sdt', 'ten': 'Số điện thoại', 'chu': '0876789252'}]), 'web-' + LEAD['id'])
        self.assertIn('https://vi-du.test/thu-gom-chat-thai-y-te-an-giang', r['mau']['zalo'])
        self.assertIn('0876789252', r['mau']['zalo'])

    def test_trang_y_te_la_trang_dich_cum_chat_thai(self):
        """Bản đồ từ khoá B99: trang dịch vụ mới giữ cụm chất thải An Giang, Kiên Giang; bài blog cùng cụm bị chặn là ăn thịt từ khoá."""
        trang = {'/': 'Thu Mua Phế Liệu Tiêu Hủy Tài Liệu An Giang', ws.TRANG_Y_TE: 'Thu Gom Chất Thải Y Tế An Giang, Kiên Giang | Công ty ví dụ',
                 '/thu-mua-phe-lieu-rach-gia': 'Thu Mua Phế Liệu Rạch Giá, Kiên Giang | Công ty ví dụ'}
        bd = sn.ban_do(trang, {})
        c = {x['ma']: x for x in bd}
        self.assertEqual((c['chat-thai-1']['dich'], c['chat-thai-2']['dich']), (ws.TRANG_Y_TE, ws.TRANG_Y_TE))
        self.assertEqual(c['phe-lieu-0']['dich'], '/thu-mua-phe-lieu-rach-gia')          # trang mới không giành cụm phế liệu
        self.assertEqual(sn.an_thit('Thu gom chất thải nguy hại An Giang cho phòng khám', 'thu-gom-chat-thai-an-giang', 'chat-thai-1', bd)[0], ws.TRANG_Y_TE)


class CongLeadsB100(unittest.TestCase):
    def test_chi_get_va_dung_dang(self):
        for phuong, duong in (('POST', '/leads?since=2026-12-14T08:00:00.000Z'), ('PATCH', '/leads?since=2026-12-14T08:00:00.000Z'),
                              ('GET', '/leads?since=x'), ('GET', '/leads?since=2026-12-14T08:00:00.000Z&limit=9'), ('GET', '/leads')):
            with self.assertRaises(ValueError):
                ke_toan.bai_blog('https://vi-du.test', 'k' * 40, phuong, duong)
        self.assertEqual(ke_toan.bai_blog('http://127.0.0.1:9', 'k' * 40, 'GET', '/leads?since=2026-12-14T08:00:00.000Z', het_gio=2), (None, None))

    def test_may_chu_noi_phan_khach_y_te(self):
        self.assertIs(mc.phong.WEBSITE.ky, mc.phong.KHACH_Y_TE)
        self.assertTrue(mc.phong.KHACH_Y_TE.tep.endswith('khach-y-te.json'))


class TrongAppB100(unittest.TestCase):
    """Luật chủ 14/12/2026: mọi thứ người dùng thấy nằm trong app; nút mở trang ngoài không được là nút chết."""
    def test_cau_noi_pywebview_chi_mo_https(self):
        app = importlib.machinery.SourceFileLoader('thienkhu_app_b100', os.path.join(GOC, 'app', 'ThienKhu.pyw')).load_module()
        with mock.patch.object(app.webbrowser, 'open') as mo:
            self.assertTrue(app.CauNoi().mo('https://search.google.com/search-console'))
            self.assertTrue(app.CauNoi().mo('http://127.0.0.1:53682/auth?state=abc_DEF-1'))
            for xau in ('javascript:alert(1)', 'file:///C:/Windows', 'http://vi-du.test', 'C:\\Windows\\system32\\cmd.exe', 'https://x.test/a b', None):
                self.assertFalse(app.CauNoi().mo(xau))
        self.assertEqual(mo.call_count, 2)
        self.assertIn('js_api=CauNoi()', io.open(os.path.join(GOC, 'app', 'ThienKhu.pyw'), encoding='utf-8').read())

    def test_vo_chuyen_link_ngoai_qua_cau_noi(self):
        vo = io.open(os.path.join(GOC, 'van-phong', 'src', 'host-moi', 'vo.js'), encoding='utf-8').read()
        self.assertIn('a[target="_blank"][href]', vo)
        self.assertIn('window.pywebview', vo)
        self.assertIn('c.mo(a.href)', vo)

    def test_man_khach_y_te_trong_app(self):
        g = os.path.join(GOC, 'van-phong', 'src', 'host-moi')
        js = io.open(os.path.join(g, 'man', 'khach-y-te.js'), encoding='utf-8').read()
        self.assertIn("ten:'khach-y-te'", js)
        self.assertIn("['khach-y-te','Khách y tế']", io.open(os.path.join(g, 'ban-do', 'ban-do.js'), encoding='utf-8').read())
        self.assertIn('href="#/man/khach-y-te"', io.open(os.path.join(g, 'man', 'website-seo.js'), encoding='utf-8').read())
        for chu in (js, open(ky.__file__, encoding='utf-8').read(), open(pky.__file__, encoding='utf-8').read()):
            self.assertNotIn('127.0.0.1', chu)
            self.assertNotIn('8765', chu)
        khai = [x[0] for x in pky.KhachYTe('x').lenh({})]
        for l in re.findall(r"\b(ky_\w+)", js):          # màn chỉ gửi lệnh phòng tự khai
            self.assertIn(l, khai)


if __name__ == '__main__':
    unittest.main()
