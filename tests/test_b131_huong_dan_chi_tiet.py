# -*- coding: utf-8 -*-
"""B131: Bàn Việc hướng dẫn kỹ cho người lớn tuổi. Lần đầu mở mỗi màn có hướng dẫn 3-5 bước chỉ vào đúng nút (man/_tour.js), tắt được, xem lại
bằng nút ? cạnh tên màn; câu "làm sao..." trả lời bằng các bước đánh số; chỗ trống, lỗi nói vì sao và làm gì tiếp."""
import re

from khung import *  # noqa: F401,F403
import test_ban_viec_moi as bvm
import test_giao_dien as gd

FILE = {'viec': 'viec', 'tai-lieu-cua-toi': 'tai-lieu', 'xin-tai-lieu': 'xin', 'duyet': 'duyet', 'ky-nang': 'ky-nang', 'tin-nhan': 'tin-nhan', 'giao': 'giao',
        'quan-ly': 'quan-ly', 'so-sach': 'so-sach', 'an-giang': 'an-giang', 'may-nay': 'may-nay', 'huong-dan': 'huong-dan'}


def tour():
    return bvm.node(unittest.TestCase(), 'const HM={};%s;console.log(JSON.stringify(HM.TOUR))' % bvm.doc('man', '_tour.js'))


class HuongDanTungBuoc(unittest.TestCase):
    def test_moi_man_3_den_5_buoc_chi_dung_cho_co_that(self):
        t = tour()
        self.assertEqual(sorted(t), sorted(FILE))
        vo = bvm.doc('vo.html')
        for man, ds in t.items():
            self.assertTrue(2 <= len(ds) + 1 <= 5, man)                  # cộng bước cuối chỉ nút ?
            ma = bvm.doc('man', FILE[man] + '.js')
            for chon, chu in ds:
                for i in re.findall(r'#([a-z0-9-]+)', chon):
                    self.assertTrue('id="%s"' % i in ma or 'id="%s"' % i in vo, (man, i))
                for cau in re.split(r'(?<=[.!?])\s+', chu):
                    self.assertLessEqual(len(cau.split()), 20, cau)        # lời thường: câu không quá 20 từ
                for x in bvm.CAM:
                    self.assertNotIn(x, chu)

    def test_cau_lam_sao_tra_bang_cac_buoc(self):
        hd = [{'ma': 'gui-duyet', 'ten': 'Gửi file cho sếp duyệt', 'vai': '', 'mo_ta': 'Gửi file cho sếp duyệt.',
               'html': '<p>Mở đầu</p><ol class="m-hd-buoc"><li>Bấm <b>Bỏ file vào Drive</b>.</li><li>Chọn sếp &amp; bấm Gửi.</li></ol><ol><li>khác</li></ol>'}]
        r = bvm.node(self, 'const HM={esc:s=>String(s),truoc:()=>"",hdMuc:%s};%s;%s;const x=HM.hoiHe.tra("Làm sao gửi file cho sếp duyệt?",{},1);'
                           'console.log(JSON.stringify({ma:HM.hoiHe.hieu("Làm sao gửi file cho sếp duyệt?"),x}))'
                     % (json.dumps(hd, ensure_ascii=False), bvm.doc('man', '_chung.js'), bvm.doc('man', '_hoi.js')))
        self.assertEqual(r['ma'], 'cach')
        self.assertEqual(r['x']['buoc'], ['Bấm Bỏ file vào Drive.', 'Chọn sếp & bấm Gửi.'])
        self.assertIn('Làm theo 2 bước', r['x']['tl'])
        self.assertIn('m-chinh-buoc', bvm.doc('man', 'chinh.js'))

    def test_cho_trong_noi_vi_sao_va_lam_gi_tiep(self):
        c = bvm.doc('man', 'chinh.js')
        self.assertIn('Drive của bạn chưa có file nào nên chưa tìm được. Bấm nút Bỏ file vào Drive', c)
        self.assertIn("không nằm trong Drive của bạn mà ở bàn '+ai", c)        # tìm ra ở bàn khác: nói bàn ai, bấm Xin xem
        self.assertIn('đồng ý là bạn mở được', c)
        for f, cau in (('tai-lieu', 'bấm Bỏ file vào Drive rồi chọn file'), ('viec', 'kèm nút Nhận việc'), ('xin', 'rồi bấm Xin xem. Người giữ đồng ý'),
                       ('duyet', 'việc hiện ở đây'), ('khoa', 'Quên mật khẩu thì báo người điều hành'), ('huong-dan', 'Gõ ít chữ hơn')):
            self.assertIn(cau, bvm.doc('man', f + '.js'), f)


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class HuongDanTungBuocTrinhDuyet(unittest.TestCase):
    def cho(self, js, han=8):
        het = time.time() + han
        while not self.td.tinh('!!(' + js + ')'):
            if time.time() > het:
                self.fail('chờ quá %d giây: %s' % (han, js))
            time.sleep(0.05)

    def test_lan_dau_mo_man_tat_duoc_xem_lai_bang_nut_hoi(self):
        url = ban_viec_thu(self, 'chua-chuyen')
        td = self.td = TrinhDuyet('thuong', '1366x768')
        self.addCleanup(td.dong)
        td.den(url)
        T = td.tinh
        T("localStorage.setItem('bv-hd','1')")
        td.tai_lai()
        T("location.hash='#/man/huong-dan'")
        self.cho("document.querySelector('.bv-tour[role=dialog]')")
        hop = "document.querySelector('.bv-tour[role=dialog]')"
        n = int(re.search(r'Bước 1 trong (\d)', T(hop + ".textContent")).group(1))
        self.assertTrue(3 <= n <= 5, n)
        self.assertTrue(T("!!document.querySelector('.bv-tour-chi')"))                 # chỉ vào đúng chỗ
        self.assertFalse(T("!!document.querySelector('dialog[open]')"))               # không chặn phím tắt của màn (các màn ngưng phím khi có dialog[open])
        self.assertFalse(T("!!document.activeElement.closest('.bv-tour')"))           # tự mở thì không giành bàn phím
        kq = json.loads(T("JSON.stringify([].map.call(document.querySelectorAll('.bv-tour[role=dialog] p,.bv-tour[role=dialog] button'),function(e){var s=getComputedStyle(e);"
                          "return [parseFloat(s.fontSize),e.tagName==='BUTTON'?e.getBoundingClientRect().height:99]}))"))
        self.assertTrue(all(c >= 16 and h >= 44 for c, h in kq), kq)                  # chữ từ 16 px, chỗ bấm từ 44 px
        for _ in range(n - 1):
            T(hop + ".querySelector('[value=tiep]').click()")
        self.assertEqual(T(hop + ".querySelector('[value=tiep]').textContent"), 'Xong')
        self.assertIn('nút dấu hỏi', T(hop + ".textContent"))
        T(hop + ".querySelector('[value=tiep]').click()")
        self.cho("!document.querySelector('.bv-tour[role=dialog]')")
        self.assertIsNone(T("document.querySelector('.bv-tour-chi')"))
        T("location.hash='#/';")
        T("location.hash='#/man/huong-dan'")
        time.sleep(1.2)
        self.assertFalse(T("!!document.querySelector('.bv-tour[role=dialog]')"))             # lần sau không tự mở
        self.assertFalse(T("document.getElementById('hm-tour').hidden"))
        T("document.getElementById('hm-tour').click()")                               # nút ? mở lại
        self.cho("document.querySelector('.bv-tour[role=dialog]')")
        self.assertFalse(T("!!document.querySelector('.bv-tour[role=dialog] [value=tat]')"))
        T("document.querySelector('.bv-tour[role=dialog] [value=bo]').click()")
        self.cho("!document.querySelector('.bv-tour[role=dialog]')")
        T("location.hash='#/man/tai-lieu-cua-toi'")                                   # tắt hẳn: màn khác cũng không tự mở
        self.cho("document.querySelector('.bv-tour[role=dialog] [value=tat]')")
        T("document.querySelector('.bv-tour[role=dialog] [value=tat]').click()")
        self.assertEqual(T("localStorage.getItem('bv-tour-tat')"), '1')
        T("location.hash='#/man/viec'")
        time.sleep(1.2)
        self.assertFalse(T("!!document.querySelector('.bv-tour[role=dialog]')"))


if __name__ == '__main__':
    unittest.main()
