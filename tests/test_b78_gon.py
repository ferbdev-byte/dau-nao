# -*- coding: utf-8 -*-
"""B78 làm gọn (chủ 12:54): màn Kỹ năng quá dài. Một dòng tóm tắt và năm thẻ (Của tôi, Kho kỹ năng công ty, Công ty, Theo việc, Thêm; B81 đổi Gợi ý thành Kho kỹ năng công ty, đặt ngay sau Của tôi), chỉ vẽ thẻ đang chọn;
mỗi kỹ năng một dòng, bấm mở chi tiết; Theo việc gom theo vai, nhóm gập có số đếm; ô tìm trên đầu danh sách; 1.000 kỹ năng vẫn nhẹ (nhóm đóng
không vẽ dòng nào, mở ra từng 50 dòng)."""
import time

from khung import *  # noqa: F401,F403
import test_giao_dien as gd
from test_ban_viec_moi import BOC

VAI = ['vai-%02d' % i for i in range(10)]
NGAN = [{'ma': 'ky-nang/vai-tro/%s/kn-%04d' % (VAI[i % 10], i), 'ten': 'kn-%04d' % i, 'mo_ta': 'Việc số %d.' % i, 'nguon': 'vai', 'bat': True,
         'tang': 'Theo việc: vai ' + VAI[i % 10], 'phien_ban': 1} for i in range(1000)]
NGAN.append({'ma': 'toi/ghi-chu', 'ten': 'ghi-chu', 'mo_ta': 'Ghi chú họp.', 'nguon': 'toi', 'bat': True, 'ban': 1, 'dx': None})
KN = {'dang': NGAN, 'luat': [], 'kho': [], 'tong': 1001, 'vai': VAI, 'duong': {'kenh': 'lan', 'luc': 0}}


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class GonNghinKyNang(unittest.TestCase):

    def test_nghin_ky_nang_theo_vai(self):
        url = ban_viec_thu(self, 'du-man')
        td = TrinhDuyet('thuong', '1366x768')
        self.addCleanup(td.dong)
        td.den(url + '#/man/ky-nang')
        T = td.tinh
        T(BOC)
        T('window.__them=%s;HM.api.hoiNgay().then(function(){return 1})' % json.dumps({'ky_nang': KN}, ensure_ascii=False))

        def cho(js, bao, giay=20):
            het = time.time() + giay
            while not T(js):
                self.assertLess(time.time(), het, bao)
                time.sleep(0.1)
        cho("document.querySelectorAll('#kn-noi details[data-ct]').length===1", 'thẻ Của tôi chưa có dòng')
        T("(function(){var x=document.querySelector('dialog.bv-hd [value=bo]');x&&x.click();return 1})()")
        self.assertEqual(T("document.querySelector('.m-kn-the [aria-selected=true]').textContent"), 'Của tôi (1)')
        self.assertIn('Trợ lý đang dùng 1001 kỹ năng.', T("document.getElementById('kn-duong').textContent"))
        t0 = T("performance.now()")
        T("document.getElementById('kn-t-vai').click()")
        self.assertLess(T("performance.now()") - t0, 1000)                                 # vẽ thẻ 1.000 kỹ năng dưới 1 giây
        nhom = json.loads(T("JSON.stringify([].map.call(document.querySelectorAll('#kn-noi .m-kn-mo'),function(b){return [b.textContent,b.getAttribute('aria-expanded')]}))"))
        self.assertEqual(nhom, [['%s (100)' % v, 'false'] for v in VAI])                 # gom theo vai, gập sẵn
        self.assertEqual(T("document.querySelectorAll('#kn-noi details[data-ct]').length"), 0)       # nhóm đóng không vẽ dòng nào
        T("(function(){var b=document.querySelector('#kn-noi [data-nhom=\"vai:vai-03\"]');b.focus();b.click();return 1})()")
        self.assertEqual(T("document.querySelectorAll('#kn-noi details[data-ct]').length"), 50)
        self.assertEqual(T("document.querySelector('#kn-noi [data-lam=them-nhom]').textContent"), 'Xem thêm 50 mục (còn 50)')
        self.assertEqual(T("document.activeElement.dataset.nhom"), 'vai:vai-03')
        T("document.querySelector('#kn-noi details[data-ct] summary').click()")       # bấm dòng mới mở chi tiết
        self.assertIn('Tầng: Theo việc: vai vai-03. Bản 1.', T("document.querySelector('#kn-noi details[data-ct]').innerText"))
        T('window.__them.ky_nang.duong.luc=1;HM.api.hoiNgay().then(function(){return 1})')      # dữ liệu mới: dòng đang mở vẫn mở
        cho("document.getElementById('kn-duong').textContent.indexOf('lần cuối')>=0", 'chưa nhận dữ liệu mới')
        self.assertTrue(T("document.querySelector('#kn-noi details[data-ct]').open"))
        T("(function(){var o=document.getElementById('kn-tim');o.focus();o.value='kn-0999';o.dispatchEvent(new Event('input',{bubbles:true}));return 1})()")
        cho("document.querySelectorAll('#kn-noi details[data-ct]').length===1", 'ô tìm chưa lọc còn một dòng')
        self.assertEqual(T("document.activeElement.id"), 'kn-tim')
        self.assertEqual(T("document.querySelector('#kn-noi .m-kn-mo').textContent"), 'vai-09 (1)')       # nhóm khớp tự mở
        T("document.getElementById('kn-t-them').click()")
        self.assertTrue(T("!document.getElementById('kn-p-them').hidden&&document.getElementById('kn-noi').hidden"))
        self.assertIn('Nhận từ công ty qua mạng nội bộ, lần cuối', T("document.getElementById('kn-duong').textContent"))
        T('window.__them.ky_nang.duong.kenh="chua-noi";HM.api.hoiNgay().then(function(){return 1})')    # B84: bàn vừa mở lại, chưa nối: không có dấu cách thừa
        cho("document.getElementById('kn-duong').textContent.indexOf('Nhận từ công ty, lần cuối')>=0", 'còn dấu cách trước dấu phẩy')


if __name__ == '__main__':
    unittest.main()
