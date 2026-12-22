# -*- coding: utf-8 -*-
"""B144: dùng hết skill SEO. Việc sửa site an toàn (schema, tiêu đề, mô tả, trang tranh từ khoá, bổ sung nội dung) vào hàng sửa site cho lượt SEO tuần
tự sửa và gộp, không còn "Chờ chủ làm"; mỗi ngày một việc kiểm nhỏ bằng script luật của plugin claude-seo; lượt tuần xem đối thủ top 3, viết một
trang mới theo brief; bản tin SEO tuần vào hộp thư bàn người duyệt. Plugin, website và Claude đều giả."""
import json
import re
from unittest import mock

from khung import *  # noqa: F401,F403
from thienkhu import ghi_an_toan as gat, seo_ngay as sn, seo_plugin
from thienkhu.phong import website as ws
from test_b94_website_seo import GOC_WEB
from test_b97_blog_tu_dang import THU_HAI
from test_b99_seo import BANG, Gsc, Web, tieu_site

VP = os.path.join(GOC, "van-phong")

THU_BA = THU_HAI + 86400


class LuatThuan(unittest.TestCase):
    def setUp(self):
        self.bd = sn.ban_do(tieu_site(), BANG)

    def test_viec_an_toan_la_sua_site_trang_moi_can_giay_phep_van_cho_chu(self):
        u = sn.ung_vien(self.bd, BANG, {'/tieu-huy-tai-lieu-an-giang': ['FAQPage']})
        loai = {x['loai']: x for x in u}
        for k in ('schema', 'tieu-de', 'trung', 'noi-dung'):
            self.assertTrue(loai[k]['sua_site'], k)
            self.assertEqual(sn.kq_dau(loai[k]), sn.KQ['sua'])
        self.assertTrue(loai['trang-dich-vu']['sua_site'])                  # chủ 21/12: tự làm hết; thiếu giấy phép thật thì lượt tuần bỏ qua
        self.assertEqual({sn.kq_dau(x) for x in u}, {sn.KQ['sua']})   # không việc nào còn "Chờ chủ làm"
        self.assertIn('301', loai['trung']['chu'])
        self.assertIn('không để 404', loai['trung']['chu'])

    def test_viec_cu_cho_chu_chuyen_sang_hang_sua_roi_danh_xong(self):
        viec = [{'luc': 100 + i, 'ngay': '2026-12-1%d' % (5 + i), 'loai': l, 'muc': m, 'cum': '', 'tu_dong': False, 'kq': 'Chờ chủ làm.', 'chu': 'x'}
                for i, (l, m) in enumerate((('trung', '/'), ('tieu-de', '/b'), ('schema', '/a'), ('schema', '/a'), ('trang-dich-vu', '')))]
        self.assertTrue(sn.chuyen_cu(viec))
        self.assertEqual([v['kq'] for v in viec], [sn.KQ['sua']] * 5)
        hs = sn.hang_sua(viec)
        self.assertEqual([h['ma'] for h in hs], ['trung-100', 'tieu-de-101', 'schema-102', 'trang-dich-vu-104'])    # schema trùng chỉ một lần
        self.assertFalse(sn.danh_xong(viec, {'ngay': '2026-12-28', 'trang_thai': 'build-hong', 'hang_sua_xong': ['trung-100']}))
        self.assertTrue(sn.danh_xong(viec, {'ngay': '2026-12-28', 'trang_thai': 'xong', 'pr': 'https://github.com/a/b/pull/9',
                                            'hang_sua_xong': ['trung-100', 'schema-102', 7]}))
        self.assertTrue(viec[0]['xong'])
        self.assertIn('2026-12-28 (https://github.com/a/b/pull/9)', viec[0]['kq'])
        self.assertEqual([h['ma'] for h in sn.hang_sua(viec)], ['tieu-de-101', 'schema-103', 'trang-dich-vu-104'])
        self.assertFalse(sn.danh_xong(viec, 'hong'))

    def test_schema_long_ben_trong_khong_bao_thieu(self):
        # site thật 21/12: LocalBusiness nằm ở Service.provider, máy chủ cũ chỉ đọc tầng ngoài nên báo thiếu ba ngày liền
        khoi = [{'@type': 'BreadcrumbList'}, {'@type': 'Service', 'provider': {'@type': 'LocalBusiness', 'address': {'@type': 'PostalAddress'}}},
                {'@type': ['FAQPage'], 'mainEntity': [{'@type': 'Question'}]}]
        self.assertTrue({'LocalBusiness', 'Service', 'FAQPage'} <= sn.loai_ld(khoi))
        viec = [{'luc': 1, 'loai': 'schema', 'muc': '/a', 'cum': '', 'sua_site': True}, {'luc': 2, 'loai': 'schema', 'muc': '/b', 'cum': '', 'sua_site': True},
                {'luc': 3, 'loai': 'schema', 'muc': '/c', 'cum': '', 'sua_site': True}]
        self.assertTrue(sn.het_thieu(viec, {'/b': ['FAQPage']}, {'/a', '/b'}))
        self.assertEqual([bool(v.get('xong')) for v in viec], [True, False, False])     # /c đọc hỏng: chưa kết luận
        # việc đã xong không nêu lại dù quá 14 ngày (bài blog nhận diện theo đường dẫn, đổi tiêu đề rồi luật vẫn thấy trùng)
        u = {'loai': 'schema', 'muc': '/a', 'cum': '', 'diem': 15, 'tu_dong': False}
        self.assertIsNone(sn.chon([u], viec, 10 ** 9))

    def test_moi_ngay_mot_viec_kiem_nho_thu_hai_nghi(self):
        dv = ['/thu-mua-phe-lieu-rach-gia']
        self.assertEqual(sn.lenh_nho(0, GOC_WEB, dv, 'c.json'), [])          # thứ Hai là lượt tuần
        self.assertEqual(sn.lenh_nho(1, GOC_WEB, dv, ''), [('page_checks', ['--url', GOC_WEB + '/']), ('page_checks', ['--url', GOC_WEB + dv[0]])])
        self.assertEqual(sn.lenh_nho(3, GOC_WEB, dv, ''), [])                # chưa có bản crawl tuần
        self.assertEqual(sn.lenh_nho(3, GOC_WEB, dv, 'c.json'), [('keyword_discover', ['--crawl', 'c.json', '--json'])])
        self.assertEqual(sn.lenh_nho(6, GOC_WEB, dv, ''), [('crawl_site', [GOC_WEB, '--json'])])
        self.assertEqual({sn.lenh_nho(d, GOC_WEB, dv, 'c.json')[0][0] for d in range(1, 7)}, {v[0] for v in sn.VIEC_NHO.values()})
        rt = seo_plugin.runtime()
        for ten, _ in sn.VIEC_NHO.values():                                   # mọi script trong lịch có thật trong plugin (khi đã cài)
            if rt:
                self.assertTrue(os.path.isfile(os.path.join(os.path.dirname(rt), ten + '.py')), ten)

    def test_tin_tuan(self):
        b = {'ngay': '2026-12-28', 'trang_thai': 'xong', 'diem': 70, 'diem_sau': 80, 'diem_truoc': 78, 'so_muc_sua': 2, 'gop': True,
             'pr': 'https://github.com/a/b/pull/9', 'da_sua': ['Thêm LocalBusiness cho /a'], 'doi_thu': ['Họ có trang hỏi đáp riêng'],
             'trang_moi': ['/thu-mua-phe-lieu-long-xuyen: thu mua phế liệu Long Xuyên'], 'chu_can_lam': ['Xác minh Google Business'], 'bo_qua': ['Trang chất thải nguy hại: thiếu giấy phép'], 'hang_sua_xong': ['a', 'b']}
        t = sn.tin_tuan(b, 'Công ty ví dụ')
        for x in ('# SEO tuần 2026-12-28 · Công ty ví dụ', 'điểm 70 lên 80 sau khi sửa', 'pull/9 (đã gộp)', '## Đối thủ top 3 làm gì hơn mình',
                  '- Họ có trang hỏi đáp riêng', '## Trang hay bài mới tuần này', '## Bỏ qua vì thiếu thông tin thật', '- Trang chất thải nguy hại: thiếu giấy phép', '## Việc cần người thật làm', '- Xác minh Google Business', 'Xong 2 việc'):
            self.assertIn(x, t)
        self.assertEqual(sn.tin_tuan({'ngay': 'x'}), '')
        self.assertNotIn('PR:', sn.tin_tuan(dict(b, pr='javascript:x')))


class VongNgay(unittest.TestCase):
    def setUp(self):
        self.goc = tempfile.mkdtemp(dir=TMP)
        self.hop = os.path.join(self.goc, 'ban', '_hop-thu')
        os.makedirs(self.hop)
        self.tep = os.path.join(self.goc, 'website-seo.json')
        self.chay = []

        def chay_kiem(ten, ts, ra):
            self.chay.append((ten, ts, ra))
            with open(ra, 'w', encoding='utf-8') as f:
                f.write('{}')
            return 0
        self.p = ws.Website(self.tep, goc=lambda: GOC_WEB, nghi=lambda loi: ('', 'hỏng'), lay=Web(), ten_cong_ty=lambda: 'Công ty ví dụ', gsc=Gsc(),
                            chay_kiem=chay_kiem, hop=lambda: self.hop, lay_day=lambda url: None)     # B143 canh() không gọi mạng thật
        # như sổ thật 15/12: một việc tranh từ khoá ghi "Chờ chủ làm"
        gat.ghi_json(self.tep, {'nhap': [], 'thu': [THU_BA], 'viec': [{'luc': THU_HAI - 6 * 86400, 'ngay': '2026-12-08', 'loai': 'trung', 'muc': '/',
                                                                        'cum': 'c', 'tu_dong': False, 'kq': 'Chờ chủ làm.', 'chu': 'Bài x tranh cụm c.'}]}, ma_hoa='utf-8')

    def chay_ngay(self, now):
        tt = self.p.kiem(None, now)
        with mock.patch.object(ws.time, 'time', return_value=now):
            return self.p.lam('seo_ngay', tt)

    def test_thu_ba_kiem_nho_hang_sua_va_ban_tin_tuan(self):
        r = self.chay_ngay(THU_BA)
        self.assertIn('Kiểm nhỏ: kiểm 49 mục on-page', r['msg'])
        self.assertEqual([c[0] for c in self.chay], ['page_checks'] * 3)      # trang chủ và hai trang dịch vụ khu vực
        self.assertTrue(all(os.path.isfile(c[2]) and os.sep + os.path.join('seo', 'ngay') + os.sep in c[2] for c in self.chay))
        so = gat.doc_json(self.tep)[0]
        self.assertEqual(so['viec'][-1]['loai'], 'kiem-nho')
        self.assertEqual(so['viec'][0]['kq'], sn.KQ['sua'])                   # việc cũ "Chờ chủ làm" đã sang hàng sửa site
        hs = gat.doc_json(os.path.join(self.goc, 'seo', 'hang-sua.json'))[0]['viec']
        self.assertIn(sn.ma_viec(so['viec'][0]), [h['ma'] for h in hs])
        bt = gat.doc_json(os.path.join(self.goc, 'seo-tuan.json'))[0]['tuan'][0]
        self.assertFalse(any('tranh cụm c' in x for x in bt['viec_chu']))
        self.assertFalse(os.path.exists(os.path.join(self.hop, 'seo-tuan')))  # chưa có lượt tuần nào: không gửi gì
        # lượt tuần sửa xong việc đó và gộp: hôm sau đánh dấu xong, gửi bản tin đúng một lần
        with open(os.path.join(self.goc, 'seo', 'tom-tat.jsonl'), 'w', encoding='utf-8') as f:
            f.write(json.dumps({'ngay': '2026-12-15', 'thu_muc': '2026-12-15', 'trang_thai': 'xong', 'diem': 70, 'so_muc_sua': 1, 'gop': True,
                                'da_sua': ['Gộp trang tranh cụm c'], 'doi_thu': ['Họ có hỏi đáp'], 'hang_sua_xong': [sn.ma_viec(so['viec'][0])]}) + '\n')
        self.p._bd_luc = 0
        self.chay_ngay(THU_BA + 86400)
        so = gat.doc_json(self.tep)[0]
        self.assertTrue(so['viec'][0]['xong'])
        self.assertNotIn(sn.ma_viec(so['viec'][0]), [h['ma'] for h in gat.doc_json(os.path.join(self.goc, 'seo', 'hang-sua.json'))[0]['viec']])
        tin = os.path.join(self.hop, 'seo-tuan', 'seo-tuan-2026-12-15.md')
        with open(tin, encoding='utf-8') as f:
            self.assertIn('Họ có hỏi đáp', f.read())
        os.remove(tin)
        self.chay_ngay(THU_BA + 2 * 86400)
        self.assertFalse(os.path.exists(tin))

    def test_khong_co_plugin_thi_khong_kiem(self):
        self.p.chay_kiem = None
        self.assertNotIn('Kiểm nhỏ', self.chay_ngay(THU_BA)['msg'])
        self.assertEqual(seo_plugin.chay('page_checks', [], os.path.join(self.goc, 'x.json'), goc=os.path.join(self.goc, 'khong-co')), -2)


class Plugin(unittest.TestCase):
    def test_runtime_ban_moi_nhat(self):
        g = tempfile.mkdtemp(dir=TMP)
        for b in ('2.9.0', '3.0.0', '10.0.1'):
            os.makedirs(os.path.join(g, b, 'scripts'))
            open(os.path.join(g, b, 'scripts', 'runtime.py'), 'w').close()
        self.assertEqual(seo_plugin.runtime(g), os.path.join(g, '10.0.1', 'scripts', 'runtime.py'))


class LoiDanTuan(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(VP, 'seo-tuan-loi-dan.md'), encoding='utf-8') as f:
            self.l = f.read()
        with open(os.path.join(VP, 'seo-tuan.ps1'), encoding='ascii') as f:
            self.s = f.read()

    def test_moi_cho_trong_deu_duoc_thay(self):
        for k in set(re.findall(r'\{\{([A-Z_]+)\}\}', self.l)):
            self.assertIn("'{{%s}}'" % k, self.s, k)

    def test_doi_thu_brief_va_luat_duyet(self):
        for x in ('tiêu hủy tài liệu An Giang', 'thu gom chất thải y tế An Giang', 'thu gom rác thải y tế Kiên Giang', 'DOI-THU.md', 'BRIEF.md',
                  'Không có bước chờ duyệt', '301 về trang đúng', 'Không để trang nào ra 404', 'không chèn schema Review', 'hang_sua_xong',
                  'không mua link', '`bo_qua`'):
            self.assertIn(x, self.l)
        self.assertNotIn('Chờ duyệt', self.l)
        # B214: phế liệu chỉ theo dõi, không phân cụm khi chủ chưa xác nhận. Chủ 23/12: "xử lý" chỉ đi với chất thải y tế, không công nghiệp
        for x in ('Phế liệu chỉ để theo dõi hạng', 'luôn ghi rõ là chất thải y tế', 'không làm chất thải nguy hại công nghiệp', 'kim tiêm',
                  '`theo_doi`', 'phân cụm bệnh viện'):
            self.assertIn(x, self.l)
        self.assertNotIn('/thu-mua-phe-lieu-long-xuyen', self.l)
        for k in ('doi_thu', 'trang_moi', 'hang_sua_xong', 'bo_qua'):
            self.assertIn('$Kq.%s' % k, self.s)
        self.assertIn("'drift_baseline.py'", self.s)
        self.assertIn("'keyword_discover.py'", self.s)


if __name__ == '__main__':
    unittest.main()
