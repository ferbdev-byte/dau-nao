# -*- coding: utf-8 -*-
"""B78 phần 2, lệnh chủ 11:35: mục trùng hay giống không phải lỗi đỏ. Máy chủ vẫn không nhận (trùng hết hay giống từ ngưỡng), nhưng kết quả lô kèm
'trung': {ten, giong (phần trăm, 100 là trùng hết), o: cong-ty | cho, mo_ta}; tt giữ 'loi' cho Bàn Việc cũ (giao thức chỉ thêm). Bàn Việc ghi dx.tt
'trung', không gửi lại; màn kết quả có nhóm thu gọn riêng "Trùng bỏ qua" màu xám và dòng tổng "Đã lên công ty A - Trùng bỏ qua B - Lỗi C".
Trùng trong cùng một lần thả cũng vào nhóm này; vài mục trùng không chặn cả lô."""
import hashlib
import time

from khung import *  # noqa: F401,F403
import luat_ky_nang as lkn
from thienkhu import kho_ky_nang as kkn
import test_b78_hop_thu_ky_nang as b78
from test_b78_nhieu_ky_nang import _NenB78Lo, _anh, ky


def _chu(ten):
    h = ''.join(hashlib.sha256((ten + str(i)).encode()).hexdigest() for i in range(4))
    return [h[i:i + 5] for i in range(0, 200, 5)]


def dai(ten, chu=None):
    """Kỹ năng thân 40 chữ; đổi 4 chữ là giống khoảng 90%."""
    return {'SKILL.md': '---\nname: %s\ndescription: Việc %s.\n---\n\nLàm từng bước %s.\n' % (ten, ten, ' '.join(chu or _chu(ten)))}


def gan(goc):
    """Bản sửa 4 chữ của `goc`: giống khoảng 90%."""
    w = _chu(goc)
    for i in range(4):
        w[i * 9] = 'zz%03d' % i
    return dai('x', w)


class TrungMayChu(_NenB78Lo):
    def setUp(self):
        _NenB78Lo.setUp(self)
        self.sep()
        cx = os.path.join(self.tmp, 'Cho-xoa')
        for t in ('co-1', 'co-2'):
            kkn.phat_hanh(self.kn, 'ky-nang/cong-ty/' + t, ky(t), cx)
        for t in ('goc-1', 'goc-2', 'goc-3'):
            kkn.phat_hanh(self.kn, 'ky-nang/cong-ty/' + t, dai(t), cx)

    def gui(self, ds):
        kq = []
        for i in range(0, len(ds), 50):
            kq += self.lo('Binh', ds[i:i + 50], lo='q-100')['kq']
        return kq

    def test_100_muc_8_trung_khong_chan_ca_lo(self):
        ds = [('m%03d' % i, None) for i in range(92)]
        trung = [('ban-sao-co-1', ky('co-1')), ('ban-sao-co-2', ky('co-2')),                      # trùng hết với thư viện
                 ('lap-m001', ky('m001')), ('lap-m040', ky('m040')), ('lap-m090', ky('m090')),    # trùng hết trong cùng lần thả
                 ('gan-1', gan('goc-1')), ('gan-2', gan('goc-2')), ('gan-3', gan('goc-3'))]       # giống khoảng 90%
        for j, x in enumerate(trung):
            ds.insert(12 * j + 11 if j < 2 or j > 4 else 95, x)
        kq = self.gui(ds)
        self.assertEqual(len(kq), 100)
        nhan = [x for x in kq if x['tt'] == 'cho']
        bo = {x['ten']: x for x in kq if 'trung' in x}
        self.assertEqual((len(nhan), len(bo)), (92, 8), [x for x in kq if x['tt'] != 'cho'])
        self.assertEqual({x['tt'] for x in bo.values()}, {'loi'})                     # Bàn Việc cũ vẫn hiểu
        self.assertEqual({t: (x['trung']['ten'], x['trung']['giong'], x['trung']['o']) for t, x in bo.items() if x['trung']['giong'] == 100},
                         {'ban-sao-co-1': ('co-1', 100, 'cong-ty'), 'ban-sao-co-2': ('co-2', 100, 'cong-ty'),
                          'lap-m001': ('m001', 100, 'cho'), 'lap-m040': ('m040', 100, 'cho'), 'lap-m090': ('m090', 100, 'cho')})
        for t in ('gan-1', 'gan-2', 'gan-3'):
            y = bo[t]['trung']
            self.assertEqual((y['ten'], y['o']), ('goc-' + t[-1], 'cong-ty'))
            self.assertTrue(85 <= y['giong'] < 100, y)
            self.assertEqual(bo[t]['ly_do'], 'Giống %d%% với kỹ năng %s.' % (y['giong'], y['ten']))
        self.assertEqual(bo['lap-m040']['trung']['mo_ta'], 'Việc m040.')
        self.assertEqual(len(self.cho()), 92)

    def test_10_muc_3_trung(self):
        ds = [('n%d' % i, None) for i in range(7)] + [('z-lap-n3', ky('n3')), ('ban-sao-co-1', ky('co-1')), ('gan-2', gan('goc-2'))]
        kq = self.gui(ds)
        self.assertEqual(([x['tt'] for x in kq[:7]], sum(1 for x in kq if 'trung' in x)), (['cho'] * 7, 3))

    def test_loi_khac_khong_co_trung(self):
        kq = self.gui([('../x', None)])
        self.assertEqual(kq[0]['tt'], 'loi')
        self.assertNotIn('trung', kq[0])


class TrungBanViec(_NenB78Lo):
    """Qua hộp thư: bàn Binh thả 10 kỹ năng, 3 trùng. Bảng của tôi: 7 đã lên công ty, 3 trùng (không phải lỗi); Gửi lại các mục lỗi không gửi mục trùng."""

    def test_10_muc_3_trung_qua_hop_thu(self):
        self.sep()
        cx = os.path.join(self.tmp, 'Cho-xoa')
        kkn.phat_hanh(self.kn, 'ky-nang/cong-ty/co-1', ky('co-1'), cx)
        kkn.phat_hanh(self.kn, 'ky-nang/cong-ty/goc-2', dai('goc-2'), cx)
        binh = lkn.LuatKyNang(self.nha('Binh'), goc=os.path.join(self.tmp, 'Binh-cong-ty'), kenh=b78.mat_mang)
        for t in ['n%d' % i for i in range(7)]:
            binh.them(t, ky(t), gui=False)
        binh.them('z-lap-n3', ky('n3'), gui=False)
        binh.them('ban-sao-co-1', ky('co-1'), gui=False)
        binh.them('gan-2', gan('goc-2'), gui=False)
        self.assertTrue(binh.lenh('de-xuat-lo', '')['ok'])
        self.tick()
        binh.dong_bo()
        toi = {x['ten']: x['dx'] for x in binh.trang_thai()['dang'] if x['nguon'] == 'toi'}
        self.assertEqual(sorted(t for t, d in toi.items() if d['tt'] == 'cho'), ['n%d' % i for i in range(7)])
        tr = {t: d for t, d in toi.items() if d['tt'] == 'trung'}
        self.assertEqual(sorted(tr), ['ban-sao-co-1', 'gan-2', 'z-lap-n3'])
        self.assertEqual((tr['z-lap-n3']['trung']['ten'], tr['z-lap-n3']['trung']['giong'], tr['z-lap-n3']['trung']['o']), ('n3', 100, 'cho'))
        self.assertEqual((tr['ban-sao-co-1']['trung']['ten'], tr['ban-sao-co-1']['trung']['o']), ('co-1', 'cong-ty'))
        self.assertEqual(tr['gan-2']['trung']['mo_ta'], 'Việc goc-2.')
        self.assertTrue(85 <= tr['gan-2']['trung']['giong'] < 100)
        self.assertEqual(binh.lenh('gui-lai', '').get('xep'), 0)        # mục trùng không gửi lại

    def test_cau_trung_cua_may_chu_cu_cung_la_trung(self):
        # máy chủ chưa có trường trung (hay đường mạng nội bộ báo lỗi một mục): Bàn Việc đọc câu của máy chủ
        d = lkn._dx_loi('Giống 91% với kỹ năng bao-gia.')
        self.assertEqual((d['tt'], d['trung']['ten'], d['trung']['giong'], d['trung']['o']), ('trung', 'bao-gia', 91, ''))
        self.assertEqual(lkn._dx_loi('Tên kỹ năng hay vai không hợp lệ.')['tt'], 'loi')
        d = lkn._dx_loi('Trùng với kỹ năng a đã có.', {'o': 'sai', 'mo_ta': 'x' * 900, 'ten': '../b'})
        self.assertEqual((d['trung']['ten'], d['trung']['o'], len(d['trung']['mo_ta'])), ('a', '', 240))


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
class TrungTrinhDuyet(_NenB78Lo):
    """Trang thật: kết quả một lần thả là dòng tổng "Đã lên công ty A - Trùng bỏ qua B - Lỗi C" rồi các nhóm thu gọn có số đếm, không bày từng dòng.
    Mở nhóm "Trùng bỏ qua" (xám) thì mỗi mục một dòng "tên → trùng với X" hay "giống NN% với X", mở xem được kỹ năng đã có. Bàn sếp thả thì
    nhóm là "Đã lưu vào thư viện", không có chữ chờ sếp duyệt."""

    def mo(self, url, ban):
        import giao_dien
        giao_dien.S['luat_ky_nang'] = ban
        ban.video(0, het=True)      # B81: bàn mẫu đã xem hết video bắt buộc của màn Kỹ năng
        td = TrinhDuyet('thuong', '1366x768')
        self.addCleanup(td.dong)
        td.den(url + '#/man/ky-nang')
        T = td.tinh
        het = time.time() + 20
        while not T("!!document.querySelector('#kn-tha [data-kieu=zip]')&&!document.getElementById('kn-them').hidden"):
            self.assertLess(time.time(), het, 'màn Kỹ năng chưa mở')
            time.sleep(0.1)
        T("(function(){var x=document.querySelector('dialog.bv-hd [value=bo]');x&&x.click();return 1})()")
        return td, T

    def tha(self, T, ds):
        """B86: bấm Chọn tệp .zip (hộp chọn của Windows giả trả một tệp bo.zip) rồi bấm Nhận trong hộp của Bàn Việc."""
        zp = viet_zip(self.tmp, 'bo.zip', {'bo/%s/%s' % (t, k): v for t, tep in ds for k, v in tep.items()})
        chon_ky_nang_gia(self, T, [zp])
        het = time.time() + 120
        while not T("!!document.querySelector('#kn-kq .m-kn-tong')"):
            self.assertLess(time.time(), het, 'chưa có kết quả')
            time.sleep(0.1)

    def cho_tong(self, T, ban, chu):
        het = time.time() + 30
        while chu not in T("document.getElementById('kn-kq').innerText"):
            self.assertLess(time.time(), het, 'dòng tổng chưa theo câu trả lời của công ty: ' + T("document.getElementById('kn-kq').innerText"))
            self.tick()
            ban.dong_bo()
            T("HM.api.hoiNgay().then(function(){return 1})")
            time.sleep(0.3)

    def nhom(self, T):
        return json.loads(T("JSON.stringify([].map.call(document.querySelectorAll('#kn-kq .m-kn-mo'),function(b){return [b.textContent,b.getAttribute('aria-expanded')]}))"))

    def dong(self, T):
        return json.loads(T("JSON.stringify([].map.call(document.querySelectorAll('#kn-kq .m-kn-dong1'),function(x){return x.textContent}))"))

    def test_bang_ket_qua_co_nhom_trung(self):
        import test_giao_dien as gd
        if not gd.TRINH_DUYET:
            self.skipTest('không có Chrome, Chromium hay Edge trên máy này')
        self.sep()
        cx = os.path.join(self.tmp, 'Cho-xoa')
        kkn.phat_hanh(self.kn, 'ky-nang/cong-ty/co-1', ky('co-1'), cx)
        kkn.phat_hanh(self.kn, 'ky-nang/cong-ty/goc-2', dai('goc-2'), cx)
        url = ban_viec_thu(self, 'du-man')
        binh = lkn.LuatKyNang(self.nha('Binh'), goc=os.path.join(self.tmp, 'Binh-cong-ty'), kenh=b78.mat_mang)
        td, T = self.mo(url, binh)
        self.tha(T, [('n%d' % i, ky('n%d' % i)) for i in range(7)] + [('z-lap-n3', ky('n3')), ('ban-sao-co-1', ky('co-1')), ('gan-2', gan('goc-2'))])
        self.assertIn('Đã lên công ty 0 - Trùng bỏ qua 0 - Lỗi 0', T("document.getElementById('kn-kq').innerText"))
        self.cho_tong(T, binh, 'Đã lên công ty 7 - Trùng bỏ qua 3 - Lỗi 0')
        self.assertEqual(self.nhom(T), [['Lỗi (0)', 'false'], ['Trùng bỏ qua (3)', 'false'], ['Đã lên công ty (7)', 'false']])
        self.assertEqual(self.dong(T), [])
        self.assertIn('bv-phu', T("document.querySelector('#kn-kq [data-nhom=\"kq:trung\"]').className"))      # xám, không đỏ
        T("(function(){var b=document.querySelector('#kn-kq [data-nhom=\"kq:trung\"]');b.focus();b.click();return 1})()")
        time.sleep(0.2)
        d = self.dong(T)
        self.assertEqual([x.split(' → ')[0] for x in d], ['ban-sao-co-1', 'gan-2', 'z-lap-n3'])
        self.assertTrue(d[0].startswith('ban-sao-co-1 → Công ty đã có co-1, nên không gửi nữa.'), d[0])     # B86: một câu lý do, một nút nên bấm
        self.assertIn('Xoá bản của tôi', d[0])
        self.assertNotIn('Vẫn giữ', d[0])                                                                      # chỉ bàn sếp có Vẫn giữ
        self.assertRegex(d[1], r'^gan-2 → Giống \d\d% với goc-2 đã có, nên công ty không nhận\.')
        T("document.querySelectorAll('#kn-kq .m-kn-dong1')[1].querySelector('details').open=true")
        gan2 = T("document.querySelectorAll('#kn-kq .m-kn-dong1')[1].innerText")
        self.assertIn('Xem khác nhau chỗ nào', gan2)
        self.assertIn('Bản của bạn: ', gan2)
        self.assertIn('Bản đã có: ', gan2)

        self.assertEqual(T("document.activeElement&&document.activeElement.dataset.nhom"), 'kq:trung')          # bấm mở nhóm không mất chỗ đứng

    def test_sep_tha_100_muc_8_trung_thu_gon(self):
        import test_giao_dien as gd
        from test_b78_nhieu_ky_nang import _anh
        if not gd.TRINH_DUYET:
            self.skipTest('không có Chrome, Chromium hay Edge trên máy này')
        self.sep('An')
        cx = os.path.join(self.tmp, 'Cho-xoa')
        for t in ('co-1', 'co-2'):
            kkn.phat_hanh(self.kn, 'ky-nang/thu-vien/' + t, ky(t), cx)
        for t in ('goc-1', 'goc-2', 'goc-3'):
            kkn.phat_hanh(self.kn, 'ky-nang/thu-vien/' + t, dai(t), cx)
        ds = [('m%03d' % i, ky('m%03d' % i)) for i in range(92)]
        ds += [('ban-sao-co-1', ky('co-1')), ('ban-sao-co-2', ky('co-2')), ('z-lap-m001', ky('m001')), ('z-lap-m040', ky('m040')),
               ('z-lap-m090', ky('m090')), ('gan-1', gan('goc-1')), ('gan-2', gan('goc-2')), ('gan-3', gan('goc-3'))]
        url = ban_viec_thu(self, 'du-man')
        an = lkn.LuatKyNang(self.nha('An'), goc=os.path.join(self.tmp, 'An-cong-ty'), kenh=b78.mat_mang)
        td, T = self.mo(url, an)
        self.tha(T, ds)
        self.cho_tong(T, an, 'Đã lưu vào thư viện 92 - Trùng bỏ qua 8 - Lỗi 0')
        kq = T("document.getElementById('kn-kq').innerText")
        self.assertNotIn('chờ sếp duyệt', kq)
        self.assertEqual(self.nhom(T), [['Lỗi (0)', 'false'], ['Trùng bỏ qua (8)', 'false'], ['Đã lưu vào thư viện (92)', 'false']])
        self.assertEqual(self.dong(T), [])                       # thu gọn: không bày 100 dòng
        T("document.getElementById('kn-kq').scrollIntoView({block:'start'})")
        time.sleep(0.3)
        _anh(td, 'trung')
        T("document.querySelector('#kn-kq [data-nhom=\"kq:trung\"]').click()")
        time.sleep(0.2)
        d = self.dong(T)
        self.assertEqual(len(d), 8)
        self.assertEqual(len([x for x in d if 'nên không gửi nữa.' in x]), 5)
        self.assertEqual(len([x for x in d if ' → Giống ' in x]), 3)
        n = T("document.querySelectorAll('#kn-kq [data-lam=giu]').length")                    # bàn sếp: trùng hẳn với kho thì có Vẫn giữ
        self.assertGreater(n, 0)
        T("document.querySelector('#kn-kq [data-lam=giu]').click()")
        het = time.time() + 10
        while T("document.querySelectorAll('#kn-kq [data-lam=giu]').length") != n - 1:
            self.assertLess(time.time(), het, 'Vẫn giữ chưa ẩn nút của dòng đó')
            time.sleep(0.05)
        T("document.getElementById('kn-kq').scrollIntoView({block:'start'})")
        time.sleep(0.3)
        _anh(td, 'trung-mo')
        T("document.querySelector('#kn-kq [data-nhom=\"kq:luu\"]').click()")
        time.sleep(0.2)
        self.assertEqual(len(self.dong(T)), 8 + 50)               # nhóm lớn mở ra từng 50 dòng


if __name__ == '__main__':
    unittest.main()
