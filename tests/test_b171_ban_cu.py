# -*- coding: utf-8 -*-
"""B171: nhắc sếp khi một bàn chạy Bàn Việc bản cũ quá 24 giờ kể từ lúc bản mới nhất phát hành: quy tắc thuần mien.ban_cu_lau,
khoá ban_cu của /api/state, mục Cần để ý ban-cu-<bàn> (thay mục mức vừa B78 của cùng bàn), thẻ trong giao_ql.can.ban_cu của Bàn Việc người duyệt."""
from khung import *  # noqa: F401,F403
from unittest import mock  # noqa: E402
import test_b70_quan_ly as b70  # noqa: E402

NGAY = 86400


def doc_chu(*p):
    with open(os.path.join(GOC, *p), encoding='utf-8') as f:
        return f.read()


class QuyTac(unittest.TestCase):
    def test_lech_qua_24_gio(self):
        now = 2e9
        ban = {'NhanvienA': 157, 'An': 159, 'Binh': 0, 'Cuong': None}
        self.assertEqual(mien.ban_cu_lau(ban, 159, now - NGAY - 7200, now), [{'ai': 'NhanvienA', 'ban': 157, 'moi': 159, 'gio': 26}])
        self.assertEqual(mien.ban_cu_lau(ban, 159, now - NGAY + 60, now), [])         # bản mới ra chưa đủ 24 giờ
        for moi, luc in ((None, now - 2 * NGAY), (0, now - 2 * NGAY), (159, None), (159, True)):
            self.assertEqual(mien.ban_cu_lau(ban, moi, luc, now), [])
        self.assertEqual(mien.ban_cu_lau(None, 159, 0, now), [])

    def test_can_de_y_thay_muc_vua_giu_muc_nang(self):
        st = [{'name': 'An', 'may_nay': {'ban': 150}}, {'name': 'Binh', 'may_nay': {'ban': 150, 'cap_nhat': {'ly': 'hong', 'hong': 3}}},
              {'name': 'Cuong', 'may_nay': {'ban': 150}}]
        duoi = mien.duoi_toi_thieu_can_de_y(st, 159)
        cu = mien.ban_cu_lau({'An': 150, 'Binh': 150}, 159, 0, 2 * NGAY)
        w = mien.ban_cu_can_de_y(cu, duoi)
        self.assertEqual(sorted(x['ma'] for x in w), ['ban-cu-An', 'duoi-toi-thieu-Binh', 'duoi-toi-thieu-Cuong'])
        x = next(x for x in w if x['ma'] == 'ban-cu-An')
        self.assertEqual(set(x), {'muc', 'ma', 'text', 'goi_y', 'do', 'nut', 'ai'})
        self.assertEqual((x['muc'], x['ai']), (mien.VUA, 'An'))
        self.assertIn('quá 24 giờ', x['text'])
        self.assertNotIn('48', x['text'])                     # chữ không đổi theo giờ: vòng báo chỉ báo một lần
        self.assertEqual(mien.ban_cu_can_de_y([], duoi), duoi)


class TrenTrang(unittest.TestCase):
    PH = {'phien_ban': 159, 'luc': 0, 'toi_thieu': 159, 'sha256': '0' * 64, 'size': 1}

    def setUp(self):
        x = mock.patch.object(hop_thu, 'ban_phat_hanh', return_value=dict(self.PH, luc=time.time() - 2 * NGAY))
        x.start()
        self.addCleanup(x.stop)

    def test_attention_va_state(self):
        with srv.lock:
            trang = json.loads(json.dumps(srv.snap))
        w = srv.attention(dict(trang, staff_base=[{'name': 'NhanvienA', 'may_nay': {'ban': 157}}, {'name': 'An', 'may_nay': {'ban': 159}}]))
        self.assertEqual([x['ai'] for x in w if x['ma'].startswith(('ban-cu-', 'duoi-toi-thieu-'))], ['NhanvienA'])
        self.assertIn('ban-cu-NhanvienA', [x['ma'] for x in w])
        self.assertIsInstance(srv.snapshot(0)['ban_cu'], list)
        self.assertIn("s['ban_cu'] = mien.ban_cu_lau(", doc_chu('van-phong', 'thienkhu', 'may_chu', 'web.py'))


class TrenBanViec(b70.QuaKenhQL):
    def test_giao_ql_co_ban_cu(self):
        self.dien_ban()
        now = time.time()
        may = {'NhanvienD': {'luc': 0, 'mo': True, 'drive': None, 'ban': 157, 'giup': None, 'ke': now},
               'NhanvienB': {'luc': 0, 'mo': False, 'drive': None, 'ban': 150, 'giup': None, 'ke': now - NGAY}}    # máy tắt từ hôm qua: không nhắc
        with mock.patch.object(mc.giao_nguoi, '_may', return_value=may), \
                mock.patch.object(hop_thu, 'ban_phat_hanh', return_value=dict(TrenTrang.PH, luc=now - 2 * NGAY)):
            q = self.k('Admin', 'giao_ql')
        self.assertEqual([(x['ai'], x['ban'], x['moi']) for x in q['can']['ban_cu']], [('NhanvienD', 157, 159)])

    def test_man_ban_viec_dem_va_ve_the(self):
        ql, chinh = doc_chu('van-phong', 'src', 'ban-viec', 'man', 'quan-ly.js'), doc_chu('van-phong', 'src', 'ban-viec', 'man', 'chinh.js')
        self.assertIn('(c.ban_cu||[]).length', ql)
        self.assertIn("'Bàn Việc bản cũ'", ql)
        self.assertIn('(c.ban_cu||[]).length', chinh)
        self.assertIn('(c.ban_cu||[]).length', doc_chu('van-phong', 'ban-viec.html'))      # trang đã dựng lại


for _k in dir(b70.QuaKenhQL):                  # chỉ mượn setUp của bài B70, không chạy lại bài của nó
    if _k.startswith('test_') and _k not in TrenBanViec.__dict__:
        setattr(TrenBanViec, _k, None)


if __name__ == '__main__':
    unittest.main()
