# -*- coding: utf-8 -*-
"""Bản đồ công ty (B38-1): màn mặc định mới của trang máy chủ, sau cờ GIAO_DIEN_HOST_MOI (bật thử bằng ?ban-do=1). Mở trang thật trong trình duyệt không cửa sổ (cùng cách với test_giao_dien.py):
bản trực tiếp mở Bản đồ trước, đủ năm khu (nguồn, đầu não, bàn, phòng ban, kho tri thức) và bản tin sáng; bấm một bàn thì sang đúng màn Bàn làm việc;
/#ban-tin chỉ còn bản tin; bản mô phỏng không có bản đồ (bản đồ chỉ bày số thật). Không có trình duyệt thì bỏ qua."""
import html as _html
import re

from khung import *  # noqa: F401,F403
import test_giao_dien as gd

# đọc tình trạng bản đồ sau khi trang dựng xong, rồi bấm thẻ nhóm đầu tiên và xem trang nào mở
CHEN = r"""<script>(function(){var loi=[];addEventListener('error',function(e){if(e instanceof ErrorEvent)loi.push('JS: '+e.message)},true);
var ce=console.error;console.error=function(){loi.push('CONSOLE: '+[].map.call(arguments,String).join(' '));return ce.apply(console,arguments)};
addEventListener('load',function(){
 setTimeout(function(){var t=document.getElementById('the-bd');if(t&&!t.hidden)t.click()},2200);      /* trình duyệt không cửa sổ coi trang là ẩn lúc tải và không báo visibilitychange: bấm lại thẻ Bản đồ như người dùng quay lại */
 setTimeout(function(){
 var $=function(i){return document.getElementById(i)},n=function(s){return document.querySelectorAll(s).length},chon=function(){var b=document.querySelector('#ben [role=tablist] [aria-selected=true]');return b?b.dataset.the:''},
  bd=$('bd'),kq={the:chon(),bd_hien:!!bd&&!bd.hidden&&!bd.classList.contains('an'),vao:n('#bd-vao>li'),nut:n('#bd-sao .bd-vong'),kb:($('bd-sao')||{}).textContent||'',
  nhom:n('#bd-trai>li,#bd-phai>li'),so:n('#bd-so .dna-so'),can:n('#bd-can .bd-can'),cay:n('#bd-cay>li'),tin:n('#bd-tin-noi h4'),nk:n('#bd-nk tr'),
  in_tin:document.documentElement.classList.contains('in-tin'),app:getComputedStyle(document.querySelector('.app')).display,tin_o_body:!!bd&&$('bd-tin').parentNode===document.body,cd:bd?bd.dataset.chuyenDong||'':'',da_chay:!!bd&&bd.dataset.daChay==='1',bot:matchMedia('(prefers-reduced-motion: reduce)').matches,hat:($('bd-hat')||{}).width||0};
 var b=document.querySelector('#bd-vao [data-bd-the="nv"]');if(b&&kq.bd_hien)b.click();
 setTimeout(function(){kq.sau_bam=chon();kq.loi=loi;var p=document.createElement('pre');p.id='__ket-qua';p.textContent=JSON.stringify(kq);document.body.appendChild(p)},500)},2500)})})();</script>"""


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class BanDoCongTy(unittest.TestCase):
    chay = gd.GiaoDien.chay

    @classmethod
    def setUpClass(cls):
        cls.tam = tempfile.mkdtemp(dir=TMP)
        with open(os.path.join(HERE, 'index.html'), encoding='utf-8') as f:
            goc = f.read()
        cls.trang = os.path.join(cls.tam, 'trang.html')
        with open(cls.trang, 'w', encoding='utf-8', newline='\n') as f:
            f.write(goc.replace('<head>', '<head>' + CHEN, 1))

    def mo(self, duoi, them=()):
        cu = srv.STATIC['/']
        srv.STATIC['/'] = (self.trang, 'text/html; charset=utf-8')
        self.addCleanup(srv.STATIC.__setitem__, '/', cu)
        ra, loi_tr = self.chay(BASE + '/' + duoi, ['--disable-3d-apis', '--window-size=1280,800', '--dump-dom'] + list(them), 6000)
        if b'<html' not in ra[:2000].lower():
            self.skipTest('trình duyệt không in được trang: ' + loi_tr.strip()[-300:])
        m = re.search(rb'<pre id="__ket-qua">(.*?)</pre>', ra, re.S)
        self.assertTrue(m, 'trang không chạy tới cuối đoạn kiểm tra')
        kq = json.loads(_html.unescape(m.group(1).decode('utf-8')))
        self.assertEqual(kq['loi'], [], kq)
        return kq

    def test_co_tat_giu_tong_quan(self):
        kq = self.mo('')
        self.assertEqual((kq['the'], kq['bd_hien']), ('tq', False), kq)            # cờ GIAO_DIEN_HOST_MOI chưa bật: máy chủ vẫn mở Tổng quan như cũ

    def test_ban_do_bat_thu(self):
        kq = self.mo('?ban-do=1')
        self.assertEqual((kq['the'], kq['bd_hien']), ('bd', True), kq)
        self.assertGreaterEqual(kq['vao'], 2, kq)                                   # Bàn Việc, Claude, rồi các toà và phòng máy chủ khai
        self.assertIn('KB', kq['kb'])                                               # nút kho tri thức
        self.assertIn('ĐẦU NÃO', kq['kb'])
        self.assertEqual(kq['nut'], kq['nhom'] + 1, kq)                             # mỗi nhóm trợ lý một nút và một thẻ, thêm nút KB
        self.assertEqual((kq['so'], kq['can'], kq['cay'], kq['tin']), (6, 4, 4, 4), kq)
        self.assertGreaterEqual(kq['nk'], 1, kq)
        self.assertEqual(kq['sau_bam'], 'nv', kq)                                   # bấm Bàn Việc ở Đầu vào: mở màn Bàn làm việc có sẵn
        self.assertFalse(kq['in_tin'] or kq['tin_o_body'], kq)
        self.assertGreater(kq['hat'], 0, kq)                                         # canvas đám hạt có kích thước, đã vẽ
        if kq['bot']:                                                               # máy đặt bớt hiệu ứng (Windows tắt hiệu ứng): trình duyệt báo reduce, vòng không chạy
            self.assertEqual((kq['cd'], kq['da_chay']), ('dung', False), kq)
        else:
            self.assertTrue(kq['da_chay'] or kq['cd'] == 'nhe', kq)                 # vòng vẽ đã chạy, hoặc máy yếu đã tự hạ về ảnh tĩnh

    def test_bot_chuyen_dong_khong_chay_vong(self):
        kq = self.mo('?ban-do=1', ['--force-prefers-reduced-motion'])
        self.assertEqual((kq['bd_hien'], kq['cd'], kq['da_chay']), (True, 'dung', False), kq)            # người dùng xin bớt chuyển động: không chạy vòng vẽ, chỉ ảnh tĩnh
        self.assertGreater(kq['hat'], 0, kq)

    def test_ban_tin_trang_rieng(self):
        kq = self.mo('?ban-do=1#ban-tin')
        self.assertTrue(kq['in_tin'] and kq['tin_o_body'], kq)
        self.assertEqual((kq['app'], kq['tin']), ('none', 4), kq)                   # chỉ còn bản tin, đủ bốn mục, in được

    def test_mo_phong_khong_co_ban_do(self):
        kq = self.mo('?ban-do=1#mo-phong')
        self.assertEqual((kq['the'], kq['bd_hien']), ('tq', False), kq)            # bản mô phỏng: bản đồ chỉ bày số thật nên ẩn, mở Tổng quan như cũ


class BanDoMa(unittest.TestCase):
    """Không cần trình duyệt: bản đồ có trong trang dựng sẵn, chỉ đọc /api/state, không gửi lệnh nào lên máy chủ."""

    def test_ten_vai_co_dau(self):
        """Vai mang tên tiếng Việt có dấu cho trang: "ten:" trong VAI.md trước, không có thì bảng TEN_VAI, không có nữa thì để trống (trang tự viết lại mã)."""
        from thienkhu import ky_nang
        NL = chr(10)
        goc = tempfile.mkdtemp(dir=TMP)
        for ma, dau in (('bao-gia', 'mo-ta: Soạn báo giá'), ('kiem-kho', 'mo-ta: Đếm kho' + NL + 'ten: Kiểm kho'), ('lam-la', 'mo-ta: Việc lạ')):
            os.makedirs(os.path.join(goc, ma))
            with open(os.path.join(goc, ma, 'VAI.md'), 'w', encoding='utf-8') as f:
                f.write(NL.join(['---', dau, '---', '']))
        ten = {v['name']: v['ten'] for v in ky_nang.doc_vai(goc)}
        self.assertEqual(ten, {'bao-gia': 'Báo giá', 'kiem-kho': 'Kiểm kho', 'lam-la': ''})

    def test_trong_trang_va_chi_doc(self):
        with open(os.path.join(HERE, 'index.html'), encoding='utf-8') as f:
            trang = f.read()
        for x in ('id="bd"', 'id="the-bd"', 'id="bd-tin"', 'id="bd-sao"', 'function veBanDo', "dungThe($('ben'),bd?'bd':'tq')", 'const GIAO_DIEN_HOST_MOI=false'):
            self.assertIn(x, trang)
        with open(os.path.join(HERE, 'src', 'js', 'ban-do.js'), encoding='utf-8') as f:
            ma = f.read()
        for cam in ('fetch(', 'hostAct(', 'XMLHttpRequest', 'localStorage', 'setInterval(', 'setTimeout('):
            self.assertNotIn(cam, ma)                                              # không gọi máy chủ, không hẹn giờ riêng
        self.assertEqual(ma.count('requestAnimationFrame('), 2)                    # một vòng vẽ duy nhất (khởi động và tự gọi lại)
        for x in ('visibilitychange', 'prefers-reduced-motion', 'document.hidden', '<30'):
            self.assertIn(x, ma)                                                   # dừng khi trang ẩn, không chạy khi bớt chuyển động, tự hạ khi dưới 30 khung/giây
