# -*- coding: utf-8 -*-
"""B78 phần 2, mô hình chủ chốt 11:35: sếp đẩy kỹ năng lên là lưu vào thư viện công ty (tầng 'ky-nang/thu-vien', không phát bắt buộc); bàn nào cần
thì kéo về (Lấy từ công ty). Quy tắc và kỹ năng đã duyệt giữ tầng cũ. Người điều hành (trang Host) hay sếp (Bàn Việc) đổi được tầng một mục thư viện
sang mọi bàn hay một vai. Người thường đẩy lên vẫn chờ sếp duyệt."""
from khung import *  # noqa: F401,F403
import luat_ky_nang as lkn
from thienkhu import kho_ky_nang as kkn
from test_b63_ky_nang import CHAN
import test_b78_hop_thu_ky_nang as b78
from test_b78_nhieu_ky_nang import _NenB78Lo, ky

TV = 'ky-nang/thu-vien/'


class ThuVienMayChu(_NenB78Lo):
    def setUp(self):
        _NenB78Lo.setUp(self)
        self.sep('An')

    def ds(self, ban, d=None):
        return mc.ky_nang_tt.kenh(ban, 'ky_nang_ds', d or {})

    def day(self, ban, ten, tep=None):
        return mc.ky_nang_tt.kenh(ban, 'ky_nang_de_xuat', {'ten': ten, 'tang': 'cong-ty', 'tep': tep or ky(ten)})

    def test_sep_day_la_luu_thu_vien_khong_phat_bat_buoc(self):
        r = self.day('An', 'doi-chieu')
        self.assertEqual((r['tt'], r['khoa']), ('duyet', TV + 'doi-chieu'), r)
        self.assertIn('Đã lưu lên công ty', r['msg'])
        s = kkn.doc_so(self.kn)[TV + 'doi-chieu']
        self.assertEqual(s['duyet'], 'Bàn An')
        ds = self.ds('Binh')
        self.assertNotIn(TV + 'doi-chieu', [x['khoa'] for x in ds['ds']])                   # không phát bắt buộc
        self.assertIn('ky-nang/cong-ty/bao-gia', [x['khoa'] for x in ds['ds']])              # kỹ năng đã duyệt giữ tầng cũ
        tv = {x['khoa']: x for x in ds['thu_vien']}
        self.assertEqual((tv[TV + 'doi-chieu']['mo_ta'], tv[TV + 'doi-chieu']['duyet'], tv[TV + 'doi-chieu']['phien_ban']),
                         ('Việc doi-chieu.', 'Bàn An', 1))

    def test_sep_day_muc_bi_chan_van_cho_duyet(self):
        r = self.day('An', 'xoa-het', CHAN)
        self.assertEqual(r['tt'], 'chan')
        self.assertFalse([k for k in kkn.tinh_trang(self.kn) if k.startswith(TV)])

    def test_nguoi_thuong_day_van_cho_sep(self):
        self.assertEqual(self.day('Binh', 'doi-chieu')['tt'], 'cho')
        self.assertEqual(len(self.cho()), 1)

    def test_keo_ve_thi_ban_do_nhan_va_giu_lai(self):
        self.day('An', 'doi-chieu')
        ds = self.ds('Binh', {'keo': [TV + 'doi-chieu', TV + 'khong-co', '../x']})
        self.assertIn(TV + 'doi-chieu', [x['khoa'] for x in ds['ds']])
        self.assertEqual(mc.ky_nang_tt.kenh('Binh', 'ky_nang_lay', {'khoa': TV + 'doi-chieu'})['tep'], ky('doi-chieu'))
        self.assertIn(TV + 'doi-chieu', [x['khoa'] for x in self.ds('Binh')['ds']])          # máy chủ nhớ bàn đã kéo gì (hộp thư hỏi không kèm keo)
        self.assertNotIn(TV + 'doi-chieu', [x['khoa'] for x in self.ds('An')['ds']])
        ds = self.ds('Binh', {'keo': []})                                                     # bỏ kéo
        self.assertNotIn(TV + 'doi-chieu', [x['khoa'] for x in ds['ds']])

    def test_sep_duyet_ky_nang_nguoi_khac_vao_thu_vien(self):
        x = self.day('Binh', 'doi-chieu')
        r = mc.ky_nang_tt.kenh('An', 'ky_nang_quyet', {'ma': x['ma'], 'lenh': 'duyet', 'tang': 'thu vien'})
        self.assertIn('msg', r, r)
        self.assertIn(TV + 'doi-chieu', kkn.tinh_trang(self.kn))

    def test_doi_tang_muc_thu_vien_tren_host_va_tren_ban_sep(self):
        self.day('An', 'doi-chieu')
        self.day('An', 'so-quy')
        kn = mc.ky_nang_tt.KY_NANG
        r = kn.lam('doi_tang', {}, TV + 'doi-chieu: moi ban')
        self.assertIn('msg', r, r)
        tt = kkn.tinh_trang(self.kn)
        self.assertNotIn(TV + 'doi-chieu', [k for k, v in tt.items() if v['tinh'] == 'dung'])
        self.assertEqual(tt['ky-nang/cong-ty/doi-chieu']['tinh'], 'dung')
        self.assertIn('ky-nang/cong-ty/doi-chieu', [x['khoa'] for x in self.ds('Binh')['ds']])
        kkn.phat_hanh(self.kn, 'ky-nang/vai-tro/ke-toan/mau', ky('mau'), os.path.join(self.tmp, 'Cho-xoa'))
        self.assertIn('error', mc.ky_nang_tt.kenh('Binh', 'ky_nang_doi_tang', {'khoa': TV + 'so-quy', 'tang': 'moi ban'}))
        r = mc.ky_nang_tt.kenh('An', 'ky_nang_doi_tang', {'khoa': TV + 'so-quy', 'tang': 'vai ke-toan'})
        self.assertIn('msg', r, r)
        self.assertEqual(kkn.tinh_trang(self.kn)['ky-nang/vai-tro/ke-toan/so-quy']['tinh'], 'dung')
        self.assertIn('error', mc.ky_nang_tt.kenh('An', 'ky_nang_doi_tang', {'khoa': 'ky-nang/cong-ty/bao-gia', 'tang': 'vai ke-toan'}))   # chỉ mục thư viện

    def test_the_phong_doi_tang_qua_lenh_duyet(self):
        # thẻ phòng tối đa 8 lệnh (B76): đổi tầng mục thư viện đi chung lệnh Duyệt, hiện cả khi không có gì chờ
        kn = mc.ky_nang_tt.KY_NANG
        self.assertNotIn('duyet', [x[0] for x in kn.lenh(kn.kiem({}, 0))])
        self.day('An', 'doi-chieu')
        tt = kn.kiem({}, 0)
        self.assertEqual(tt['kho']['thu_vien'], 1)
        lenh = {x[0]: x for x in kn.lenh(tt)}
        self.assertIn('Đổi tầng', lenh['duyet'][1])
        self.assertLessEqual(len(lenh), 8)
        self.assertIn('msg', kn.lam('duyet', {}, TV + 'doi-chieu: moi ban'))
        self.assertEqual(kkn.tinh_trang(self.kn)['ky-nang/cong-ty/doi-chieu']['tinh'], 'dung')

    def test_doi_tang_khong_de_len_muc_cung_ten(self):
        self.day('An', 'doi-chieu')
        kkn.phat_hanh(self.kn, 'ky-nang/cong-ty/doi-chieu', ky('khac-han'), os.path.join(self.tmp, 'Cho-xoa'))
        self.assertIn('error', mc.ky_nang_tt.KY_NANG.lam('doi_tang', {}, TV + 'doi-chieu: moi ban'))
        self.assertEqual(kkn.tinh_trang(self.kn)[TV + 'doi-chieu']['tinh'], 'dung')


class ThuVienBanViec(_NenB78Lo):
    """Qua hộp thư (mạng nội bộ tắt): sếp đẩy, bàn khác thấy trong Lấy từ công ty, kéo về một hay nhiều mục, bỏ kéo."""

    def setUp(self):
        _NenB78Lo.setUp(self)
        self.sep('An')
        self.binh = lkn.LuatKyNang(self.nha('Binh'), goc=os.path.join(self.tmp, 'Binh-cong-ty'), kenh=b78.mat_mang)

    def vong(self):
        self.tick()
        self.an.dong_bo()
        self.binh.dong_bo()
        self.tick()
        self.an.dong_bo()
        self.binh.dong_bo()

    def test_sep_day_van_bat_tren_ban_minh_va_ghi_da_luu(self):
        self.an.them('doi-chieu', ky('doi-chieu'))
        self.vong()
        x = {y['ten']: y for y in self.an.trang_thai()['dang'] if y['nguon'] == 'toi'}['doi-chieu']
        self.assertTrue(x['bat'])
        self.assertEqual((x['dx']['tt'], x['dx']['tang']), ('duyet', lkn.ten_tang(TV + 'doi-chieu')))
        self.assertIn('Thư viện', x['dx']['tang'])

    def test_keo_ve_mot_muc_roi_bo(self):
        for t in ('doi-chieu', 'so-quy'):
            self.an.them(t, ky(t))
        self.vong()
        kho = {x['ma']: x for x in self.binh.trang_thai()['kho']}
        self.assertEqual((kho[TV + 'doi-chieu']['da_cai'], kho[TV + 'doi-chieu']['mo_ta']), (False, 'Việc doi-chieu.'))
        self.assertTrue(self.binh.lenh('cai', TV + 'doi-chieu')['ok'])
        self.vong()
        dang = {x['ma']: x for x in self.binh.trang_thai()['dang']}
        self.assertEqual(dang[TV + 'doi-chieu']['nguon'], 'thu-vien')
        self.assertIn('doi-chieu', self.binh.ky_nang_cc())
        self.assertNotIn('so-quy', self.binh.ky_nang_cc())
        self.assertTrue(self.binh.lenh('bo-keo', TV + 'doi-chieu')['ok'])
        self.vong()
        self.assertNotIn(TV + 'doi-chieu', [x['ma'] for x in self.binh.trang_thai()['dang']])

    def test_keo_ve_150_muc_mot_lan(self):
        ten = ['m%03d' % i for i in range(150)]
        kq = []
        for i in range(0, 150, 50):
            kq += mc.ky_nang_tt.kenh('An', 'ky_nang_de_xuat_lo', {'lo': 'q', 'ds': [{'ten': t, 'tang': 'cong-ty', 'tep': ky(t)} for t in ten[i:i + 50]]})['kq']
        self.assertEqual({x['tt'] for x in kq}, {'duyet'})
        self.vong()
        self.assertEqual(len([x for x in self.binh.trang_thai()['kho'] if x['ma'].startswith(TV)]), 150)
        r = self.binh.lenh('keo', '', ds=[TV + t for t in ten] + ['../x'])
        self.assertEqual((r['ok'], r['them']), (True, 150), r)
        self.vong()
        dang = [x['ma'] for x in self.binh.trang_thai()['dang'] if x['nguon'] == 'thu-vien']
        self.assertEqual(len(dang), 150)


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
class ThuVienTrinhDuyet(_NenB78Lo):
    """Trang thật của bàn Binh (làm công nợ): thẻ Lấy từ công ty bày thư viện (sếp An lưu 64 mục) thành nhóm thu gọn, lọc mặc định "Chưa có trên
    máy này". B81: các nhóm gập sẵn; "Hợp với việc của bạn" mỗi dòng kèm lý do, bỏ được từng gợi ý. "Sếp đưa lên" chứa nhóm theo tiền tố tên, có
    "Kéo về cả nhóm". Tìm thì mở nhóm khớp; chọn hai mục, Kéo về các mục đã chọn, tiến độ "Đã kéo về X/Y"; "Kéo về tất cả chưa có" kéo phần còn lại."""

    def test_nhom_goi_y_tim_chon_va_keo_ve(self):
        import time
        from unittest import mock
        import giao_dien
        import test_giao_dien as gd
        from test_b78_nhieu_ky_nang import _anh
        from test_b78_goi_y import so_do
        if not gd.TRINH_DUYET:
            self.skipTest('không có Chrome, Chromium hay Edge trên máy này')
        self.sep('An')
        mo_ta = {'doi-chieu-cong-no': 'Đối chiếu công nợ khách hàng cuối tháng.', 'nhac-cong-no': 'Nhắc khách trả công nợ quá hạn.',
                 'gsap-core': 'Animation library for the web.', 'gsap-timeline': 'Sequence animations.'}
        ten = ['bao-gia-%02d' % i for i in range(30)] + ['phieu-can-%02d' % i for i in range(30)] + sorted(mo_ta)
        tep = {t: {'SKILL.md': ky(t)['SKILL.md'].replace('description: Việc %s.' % t, 'description: ' + mo_ta.get(t, 'Việc %s.' % t))} for t in ten}
        for i in range(0, len(ten), 32):
            mc.ky_nang_tt.kenh('An', 'ky_nang_de_xuat_lo', {'lo': 'q', 'ds': [{'ten': t, 'tang': 'cong-ty', 'tep': tep[t]} for t in ten[i:i + 32]]})
        p = mock.patch.object(mc.giao_nguoi, 'so_do', return_value=so_do(('Binh', 'thuong'), loai=[{'ma': 'cong-no', 'ten': 'Công nợ', 'tu': ['công nợ'], 'nguoi': ['Binh']}]))
        p.start()
        self.addCleanup(p.stop)
        mc.ky_nang_tt._GOI_Y.clear()
        binh = lkn.LuatKyNang(self.nha('Binh'), goc=os.path.join(self.tmp, 'Binh-cong-ty'), kenh=b78.mat_mang)
        binh.dong_bo()
        self.tick()
        binh.dong_bo()
        url = ban_viec_thu(self, 'du-man')
        giao_dien.S['luat_ky_nang'] = binh
        binh.video(0, het=True)      # B81: bàn mẫu đã xem hết video bắt buộc của màn Kỹ năng
        td = TrinhDuyet('thuong', '1366x768')
        self.addCleanup(td.dong)
        td.den(url + '#/man/ky-nang')
        T = td.tinh

        def cho(js, bao, giay=20):
            het = time.time() + giay
            while not T(js):
                self.assertLess(time.time(), het, bao + ': ' + T("(document.querySelector('.m-kn-tv')||document.body).innerText.slice(0,600)"))
                time.sleep(0.1)

        def nhom():
            return json.loads(T("JSON.stringify([].map.call(document.querySelectorAll('.m-kn-tv .m-kn-mo'),function(b){return [b.textContent,b.getAttribute('aria-expanded')]}))"))

        def chu(sel):
            return T("(function(){var x=document.querySelector('%s');return x?x.textContent:''})()" % sel)
        cho("!!document.getElementById('kn-t-kho')&&!document.getElementById('kn-them').hidden", 'màn Kỹ năng chưa mở')
        T("(function(){var x=document.querySelector('dialog.bv-hd [value=bo]');x&&x.click();return 1})()")
        T("document.getElementById('kn-t-kho').click()")
        cho("!!document.querySelector('.m-kn-tv .m-kn-mo')", 'chưa có thư viện')
        self.assertEqual(chu('.m-kn-tv [data-loc=chua]'), 'Chưa có trên máy này (64)')
        self.assertEqual(T("document.querySelector('.m-kn-tv [data-loc=tat]').getAttribute('aria-pressed')"), 'true')      # B86: mặc định Tất cả
        self.assertEqual(nhom(), [['Hợp với việc của bạn (2)', 'false'], ['Sếp đưa lên (64)', 'false']])     # B81: các nhóm gập sẵn, nhóm rỗng không hiện
        self.assertEqual(T("document.querySelectorAll('.m-kn-tv .m-kn-dong').length"), 0)
        T("document.querySelector('.m-kn-tv [data-nhom=\"tv:goi-y\"]').click()")
        cho("document.querySelectorAll('.m-kn-tv .m-kn-dong').length===2", 'nhóm gợi ý chưa mở')
        dong = json.loads(T("JSON.stringify([].map.call(document.querySelectorAll('.m-kn-tv .m-kn-dong'),function(x){return x.querySelector('b').textContent+'|'+x.querySelector('.m-kn-ly').textContent}))"))
        self.assertEqual(sorted(dong), ['doi-chieu-cong-no|Vì bạn làm công nợ.', 'nhac-cong-no|Vì bạn làm công nợ.'])   # chỉ nhóm gợi ý mở: 2 dòng
        self.assertEqual(chu('.m-kn-tv [data-lam=keo-goi-y]'), 'Kéo về tất cả gợi ý (2)')
        self.assertEqual(chu('.m-kn-tv [data-lam=keo-het]'), 'Kéo về tất cả chưa có (64)')
        T("document.querySelector('.m-kn-tv [data-nhom=\"tv:sep\"]').click()")
        self.assertEqual(nhom(), [['Hợp với việc của bạn (2)', 'true'], ['Sếp đưa lên (64)', 'true'], ['bao-gia (30)', 'false'], ['gsap (2)', 'false'],
                                  ['phieu-can (30)', 'false'], ['Khác (2)', 'false']])
        self.assertEqual(chu('.m-kn-tv [data-lam=keo-nhom][data-nhom=bao-gia]'), 'Kéo về cả nhóm (30)')
        T("document.querySelector('.m-kn-tv').scrollIntoView({block:'start'})")
        time.sleep(0.3)
        _anh(td, 'thu-vien')
        T("document.querySelector('.m-kn-tv [data-lenh=bo-goi-y][data-ma$=nhac-cong-no]').click()")
        cho("/Hợp với việc của bạn \\(1\\)/.test(document.querySelector('.m-kn-tv').textContent)", 'bỏ gợi ý chưa bớt một dòng')
        T("(function(){var o=document.getElementById('kn-tv-tim');o.focus();o.value='phieu can';o.dispatchEvent(new Event('input',{bubbles:true}));return 1})()")
        cho("document.querySelectorAll('.m-kn-tv .m-kn-dong').length===30", 'ô tìm chưa mở nhóm khớp với 30 mục')
        self.assertEqual(T("document.activeElement.id"), 'kn-tv-tim')                              # gõ tiếp được, không mất ô tìm
        self.assertEqual(nhom(), [['Sếp đưa lên (30)', 'true'], ['phieu-can (30)', 'true']])
        for i in (0, 1):
            T("(function(){var c=document.querySelectorAll('.m-kn-tv [data-chon]')[%d];c.click();return 1})()" % i)
        cho("document.querySelector('[data-lam=keo-chon]').textContent==='Kéo về các mục đã chọn (2)'", 'chưa đếm hai mục đã chọn')
        T("document.querySelector('[data-lam=keo-chon]').click()")
        cho("document.querySelector('.m-kn-tv').innerText.indexOf('Đã kéo về 0/2. Còn 2 mục đang về')>=0", 'chưa gửi xong yêu cầu kéo về')
        self.tick()
        binh.dong_bo()
        T("HM.api.hoiNgay().then(function(){return 1})")
        cho("document.querySelector('.m-kn-tv').innerText.indexOf('Đã kéo về 2/2. Xong.')>=0", 'chưa về đủ hai mục')
        self.assertIn('Đã về máy (2)', T("document.querySelector('.m-kn-tv .m-kn-lo').textContent"))
        self.assertEqual(chu('.m-kn-tv [data-lam=keo-het]'), 'Kéo về tất cả chưa có (28)')        # theo ô tìm; mục đã về rời lọc Chưa có
        self.assertEqual(chu('.m-kn-tv [data-loc=da]'), 'Đã có (2)')
        T("document.querySelector('[data-lam=keo-het]').click()")
        cho("/Đã kéo về [0-9]+[/]28[.] (Còn|Xong)/.test(document.querySelector('.m-kn-tv').innerText)", 'Kéo về tất cả chưa gửi xong')
        for _ in range(3):
            self.tick()
            binh.dong_bo()
        self.assertEqual(len([x for x in binh.trang_thai()['dang'] if x['nguon'] == 'thu-vien']), 30)
        T("document.getElementById('kn-t-cong-ty').click()")
        cho("/Kéo từ thư viện/.test(document.getElementById('kn-noi').textContent)", 'chưa có nhóm Kéo từ thư viện')
        self.assertFalse(T("!!document.querySelector('.m-kn-tv [data-lam=doi-tang]')"))           # bàn thường không đổi tầng được


