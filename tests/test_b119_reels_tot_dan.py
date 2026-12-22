# -*- coding: utf-8 -*-
"""B119: Reel tốt dần lên. Số liệu từng video mỗi ngày một dòng vào reels-so-lieu.jsonl (có thời gian xem trung bình), chủ đề kém hai lần liền
tạm bỏ như kiểu kể, mỗi tuần một video kiến thức theo cụm từ khoá SEO, thẻ cuối có website, bộ hiệu ứng có phiên bản (bậc mới: cảnh nền An Giang).
Không gọi Facebook thật: Graph giả của B95/B101."""
import json

from khung import *  # noqa: F401,F403
import test_b101_reels as b101
from thienkhu import reels


def _nk_kem(chu_de, now):
    """Nhật ký có 4 video đã có số: hai video gần nhất của chu_de kém (dưới 60% trung vị)."""
    ds = [('phan-loai', 1000), ('giay-carton', 1000), (chu_de, 100), (chu_de, 100)]
    return {'bai': [{'ma': 'f%d' % i, 'chu_de': c, 'loai': 'kien-thuc', 'kieu': list(reels.KIEU)[i], 'luc': now - (40 - i) * 86400,
                     'luc_dang': now - (10 - i) * 86400, 'so': {'xem_3s': d}} for i, (c, d) in enumerate(ds)]}


class QuyTacB119(unittest.TestCase):
    def test_chu_de_kem_hai_lan_lien_thi_tam_bo(self):
        now = b101.THANG12
        nk = _nk_kem('dot-giay-to', now)
        self.assertIn('dot-giay-to', reels.chu_de_tam_bo(nk, now))
        self.assertEqual(reels.chu_de_tam_bo(nk, now + 30 * 86400), {})          # hết 14 ngày kể từ video kém cuối thì thôi
        for i in range(12):
            nk['bai'].append(dict(reels.chon_luot(nk, now + i * 3600), luc=now + i * 3600, ma='m%d' % i))
            self.assertNotEqual(nk['bai'][-1]['chu_de'], 'dot-giay-to')

    def test_ti_le_hai_kien_thuc_mot_vui_giu_nguyen(self):
        now, nk = b101.THANG12, _nk_kem('dot-giay-to', b101.THANG12)
        for i in range(9):
            nk['bai'].append(dict(reels.chon_luot(nk, now + i * 3600), luc=now + i * 3600, ma='m%d' % i))
        self.assertEqual([b['loai'] for b in nk['bai'][4:]].count('vui'), 3)

    def test_chon_tu_khoa_uu_tien_cum_co_nguoi_tim(self):
        cum = [{'cum': 'thu mua phế liệu Rạch Giá', 'hien': 0}, {'cum': 'thu mua phế liệu An Giang', 'hien': 4}, {'cum': 'x', 'hien': 99}]
        self.assertEqual(reels.chon_tu_khoa(cum, []), 'thu mua phế liệu An Giang')
        self.assertEqual(reels.chon_tu_khoa(cum, ['thu mua phế liệu An Giang']), 'thu mua phế liệu Rạch Giá')
        self.assertEqual(reels.chon_tu_khoa(cum, ['thu mua phế liệu An Giang', 'thu mua phế liệu Rạch Giá']), 'thu mua phế liệu An Giang')
        self.assertEqual(reels.chon_tu_khoa([], []), '')
        dt = reels.de_tai_seo('thu mua phế liệu Long Xuyên')
        self.assertIn('không bịa số liệu', dt)
        self.assertIn('không nêu giá', dt)

    def test_the_cuoi_co_website(self):
        self.assertEqual(reels.ten_mien('https://www.vi-du.vn/'), 'vi-du.vn')
        self.assertEqual(reels.ten_mien('javascript:alert(1)'), '')
        self.assertEqual(reels.ten_mien('https://vi-du.vn:8443/trang?x=1'), 'vi-du.vn')
        kb = dict(reels.chon_luot({'bai': []}, b101.THANG12), hook='a', ket='b', tieu_de='c', chu_bai='d',
                  canh=[{'thoai': 'x', 'vat': 'tv', 'chu': 'y', 'gio': '7:00'}] * 5)
        self.assertIn('"web": "vi-du.vn"', reels.sinh_score(kb, 'Công ty mẫu', '0876789252', 'https://vi-du.vn'))
        js = open(os.path.join(reels.GOC_MAU, 'thu-vien.js'), encoding='utf-8').read()
        self.assertIn('XEM.web', js)
        self.assertIn("'Video minh họa'", js)

    def test_bac_an_giang_mo_canh_dong_que_tru_y_te(self):
        self.assertIn('An Giang', reels.CAI_TIEN[reels.AN_GIANG])
        self.assertIn("'dong-que'(ctx, t)", open(os.path.join(reels.GOC_MAU, 'thu-vien.js'), encoding='utf-8').read())
        bd = b101.THANG12
        som = {reels.chon_luot({'bai': []}, bd + w * reels.TUAN, bd, chu_de='tieu-huy-ho-so')['boi_canh'] for w in range(reels.AN_GIANG)}
        muon = [reels.chon_luot({'bai': []}, bd + w * reels.TUAN, bd, chu_de='tieu-huy-ho-so') for w in range(reels.AN_GIANG, reels.AN_GIANG + 6)]
        self.assertNotIn('dong-que', som)
        self.assertIn('dong-que', {x['boi_canh'] for x in muon})
        y = reels.chon_luot({'bai': []}, bd + 9 * reels.TUAN, bd, chu_de='kim-tiem')
        self.assertNotEqual(y['boi_canh'], 'dong-que')

    def test_bo_hieu_ung_co_phien_ban(self):
        hu = reels.bo_hieu_ung({'cai_tien': [{'cap': 0, 'luc': 1}, {'cap': 2, 'luc': 5}]})
        self.assertEqual((hu['phien_ban'], hu['mo_ta'], hu['con']), (3, reels.CAI_TIEN[2], len(reels.CAI_TIEN) - 3))
        self.assertEqual(reels.bo_hieu_ung({})['phien_ban'], 1)


class GraphXemTB(b101.GraphReel):
    def goi(self, ma, duong, tham=None, phuong='GET', truong=None, tep=None):
        if duong.endswith('/video_insights') and (tham or {}).get('metric') == 'total_video_avg_time_watched':
            return {'data': [{'values': [{'value': 8400}]}]}
        return b101.GraphReel.goi(self, ma, duong, tham, phuong, truong, tep)


class LapVaoTruyenThong(unittest.TestCase):
    def test_so_lieu_moi_ngay_mot_dong_jsonl_va_khung_mau(self):
        p, g, _, _, d = b101.reel_moi(graph=GraphXemTB())
        p.kiem(None, time.time())
        p.soan(time.time(), tay=True)
        b101.cho_dung(p)
        b101.toi_gio(p)
        self.assertIn('Đã đăng', p.dang_den_han(time.time()).get('msg', ''))
        for _ in range(2):          # hai lượt đọc trong cùng ngày: chỉ một dòng
            so = p._doc()
            so['ls_luc'] = 0
            p._ghi(so)
            p.kiem({}, time.time())
        self.assertEqual(b101.nk_cua(d)['bai'][0]['so']['xem_tb'], 8400)
        with open(os.path.join(d, 'reels-so-lieu.jsonl'), encoding='utf-8') as f:
            dong = [json.loads(x) for x in f]
        self.assertEqual(len(dong), 1)
        self.assertEqual((dong[0]['xem_3s'], dong[0]['xem_tb'], dong[0]['ngay']), (500, 8400, time.strftime('%Y-%m-%d')))
        rt = p.xem({})['reel_tuan']
        self.assertEqual(rt['bai'][0]['xem_tb'], 8400)
        hu = rt['hieu_ung']
        self.assertEqual((hu['phien_ban'], hu['ma']), (1, b101.bai(p)['ma']))
        self.assertTrue(hu['tep'].endswith('.png'))

    def test_moi_tuan_mot_video_theo_tu_khoa_seo(self):
        p, _, goi, _, d = b101.reel_moi()
        p.tu_khoa = lambda: [{'cum': 'thu mua phế liệu Long Xuyên', 'hien': 3}]
        p.kiem(None, time.time())
        for _ in range(4):
            p.soan(time.time(), tay=True)
        nk = b101.nk_cua(d)
        seo = [b for b in nk['bai'] if b.get('tu_khoa')]
        self.assertEqual([b['tu_khoa'] for b in seo], ['thu mua phế liệu Long Xuyên'])      # tuần này một video, không hơn
        self.assertEqual(seo[0]['loai'], 'kien-thuc')
        self.assertTrue(any('thu mua phế liệu Long Xuyên' in x for x in goi))

    def test_may_chu_noi_ban_do_seo(self):
        src = open(os.path.join(HERE, 'thienkhu', 'may_chu', 'phong.py'), encoding='utf-8').read()
        self.assertIn('tu_khoa=lambda: _ban_do_seo()', src)
        self.assertIn("'seo-ban-do.json'", src)


if __name__ == '__main__':
    unittest.main()
