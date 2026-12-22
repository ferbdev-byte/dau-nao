# -*- coding: utf-8 -*-
"""B38-3 nhóm B: bốn màn của app Host mới (host-moi/man): tong-quan, bao-cao, an-giang, ke-toan.
Mở app thật (van-phong/host-moi.html) trong trình duyệt không cửa sổ, như test_ban_do.py: đi lần lượt qua bốn màn theo địa chỉ #/man/<ten>,
xem mỗi màn vẽ đúng từ /api/state của máy chủ kiểm thử, không có lỗi JS, vỏ không báo lỗi, đóng màn thì khung trống lại.
/api/tai-lieu cần phiên quản trị nên Báo cáo điều hành dùng một báo cáo mẫu chèn vào trang (chỉ trong bài kiểm, không vào app).
Không có trình duyệt thì bỏ qua phần trình duyệt."""
import html as _html
import re

from khung import *  # noqa: F401,F403
import test_giao_dien as gd

MAN = os.path.join(HERE, 'src', 'host-moi', 'man')
BON = ('tong-quan', 'bao-cao', 'an-giang', 'ke-toan')
BAO_CAO = {'luu': True, 'luc': '03/12 06:00', 'dong_bo': {'xong': '03/12 05:50'}, 'trong': False, 'day_du': True,
           'tong_quan': {'tai_lieu': 3, 'van_de': 2, 'cao': 1, 'moi': 1, 'xac_minh': 1, 'nghi_van': 1, 'bien_dong': 1, 'da_phan_tich': 3,
                         'nhom': [['Hợp đồng', 2], ['Báo giá', 1]], 'ban': [['Kho', 3]], 'trang_thai': [], 'duyet': [], 'cap_nhat': [], 'cach_loai': []},
           'van_de': [{'khoa': 'a', 'nang': 'cao', 'chu_nang': 'Mức cao', 'muc': 'xac_minh', 'chu_muc': 'Máy xác minh', 'moi': True, 'ten_kieu': 'Thiếu duyệt',
                       'chu': 'Hợp đồng A chưa có bản đã duyệt.', 'nhom': ['Công trình B'],
                       'nguon': [{'fid': 'f1', 'n': 2, 'tong': 2, 'ten': 'HĐ A', 'luc': '02/12', 'chu_tt': 'Đang làm', 'noi': 'Kho', 'dong': 3, 'chu': 'ký ngày 1/12'}]},
                      {'khoa': 'b', 'nang': 'vua', 'chu_nang': 'Mức vừa', 'muc': 'nghi_van', 'chu_muc': 'Nghi vấn', 'moi': False, 'tu': '01/12', 'ten_kieu': 'Trùng tên',
                       'chu': 'Hai tài liệu trùng tên <b>x</b>.', 'nguon': []}],
           'bien_dong': {'ngay': 7, 'tong': 1, 'dem': {'moi': 1}, 'ds': [{'luc': '02/12', 'chu_loai': 'Tài liệu mới', 'loai': 'moi', 'ten': 'HĐ A', 'viec': 'Thêm', 'n': 1, 'tong': 1, 'noi': 'Kho', 'fid': 'f1'}]},
           'nhom': [{'ten': 'Công trình B', 'chu_kieu': 'công trình', 'so_van_de': 1, 'cao': 1,
                     'tai_lieu': [{'ten': 'HĐ A', 'loai': 'Hợp đồng', 'chu_tt': 'Đang làm', 'chu_duyet': 'Chưa duyệt', 'n': 2, 'tong': 2, 'luc': '02/12', 'fid': 'f1'}]}],
           'chu': 'BÁO CÁO ĐIỀU HÀNH', 'qd': {}, 'qd_tran': {'goi': 0, 'tran': 5}}

# chèn trước mọi mã của app: /api/tai-lieu trả báo cáo mẫu; rồi đi qua bốn màn, ghi kết quả vào <pre id="__ket-qua">
# rAF chạy bằng setTimeout: Chrome không cửa sổ trên Windows đứng khung hình dưới --virtual-time-budget (rAF, ResizeObserver không gọi),
# trên Linux thì chạy; không có dòng này thì màn An Giang chỉ đặt ô bản đồ nền (mạng ngoài bị chặn, tải hỏng) trên CI Linux (B203).
CHEN = r"""<script>(function(){var loi=[],kq={},BC=__BC__,goi=[],lan;window.requestAnimationFrame=function(f){return setTimeout(function(){f(performance.now())},16)};window.cancelAnimationFrame=clearTimeout;
addEventListener('error',function(e){var t=e.target;if(e instanceof ErrorEvent)loi.push('JS: '+e.message);else loi.push('TAI: '+(t&&(t.currentSrc||t.src||(t.href&&t.href.baseVal)||t.href||t.tagName)))},true);
var f0=window.fetch;window.fetch=function(u,o){if(String(u)==='/api/tai-lieu'){var b=JSON.parse(o.body);goi.push(b.viec);
  var j=b.viec==='dieu_hanh'?BC:b.viec==='qd_ds'?{ds:[],goi:0,tran:5}:{error:'Bài kiểm không gọi Claude.'};return Promise.resolve({json:function(){return Promise.resolve(j)}})}return f0.apply(this,arguments)};
var n=function(s){return document.querySelectorAll(s).length},q=function(s){return document.querySelector(s)},mo=function(h){location.hash=h},
  buoc=[
   function(){mo('#/man/tong-quan')},
   function(){kq.tq={so:n('.m-tong-quan .tq-so .hm-so'),dong:n('.m-tong-quan .tq-dong .hm-so'),chip:n('.m-tong-quan .tq-tt .hm-chip'),tieu:q('#hm-man-t').textContent};mo('#/man/bao-cao')},
   function(){kq.bc={so:n('.m-bao-cao .dh-so .hm-so'),vd:n('.m-bao-cao .dh-vd:not(.dh-qd-ds)>li'),bd:n('.m-bao-cao .dh-bd-ds li'),nhom:n('.m-bao-cao .dh-nhom-o'),
     the_b:n('.m-bao-cao .dh-vd .dh-chu b'),an:q('.m-bao-cao .dh-than').hidden};q('[data-dh-loc="moi"]').click();kq.bc.moi=n('.m-bao-cao .dh-vd:not(.dh-qd-ds)>li');mo('#/man/an-giang')},
   function(){var sv=q('.m-an-giang .ag-bd svg'),v0=sv.getAttribute('viewBox');sv.dispatchEvent(new WheelEvent('wheel',{deltaY:-100,clientX:300,clientY:300,bubbles:true,cancelable:true}));lan=sv.getAttribute('viewBox')!==v0},
   function(){var d=q('.m-an-giang .ag-c[data-ag-loc="tat"] b');kq.ag={duong:n('.m-an-giang .ag-bd path'),ds:n('.m-an-giang .ag-ds li'),tat:d?+d.textContent:-1,lan:lan,anh:n('.m-an-giang .ag-nen image')};
     var c=q('.m-an-giang [data-ag-loc="chot"]');c.click();kq.ag.chot=+c.querySelector('b').textContent;kq.ag.ds_chot=n('.m-an-giang .ag-ds li:not(.hm-rong)');
     q('.m-an-giang [data-ag-loc="tat"]').click();var h=q('.m-an-giang .ag-ds .ag-h');h.click();kq.ag.the=n('.m-an-giang .ag-the');kq.ag.ten=q('.m-an-giang .ag-the h3').textContent===h.querySelector('.ten').textContent;
     mo('#/man/ke-toan')},
   function(){kq.kt={the:n('.m-ke-toan .kt-the'),con:q('#hm-man-noi').children.length};kq.man=Object.keys(HM.man).sort();mo('#/')},
   function(){kq.ve={an:q('#hm-man').hidden,con:q('#hm-man-noi').children.length};kq.loi=loi.concat(HM.loi.map(function(x){return 'VO: '+x.chu}));kq.goi=goi;
     var p=document.createElement('pre');p.id='__ket-qua';p.textContent=JSON.stringify(kq);document.body.appendChild(p)}],i=0;
addEventListener('load',function(){(function chay(){try{buoc[i++]()}catch(e){loi.push('BUOC '+i+': '+e.message);i=buoc.length-1;buoc[i++]()}if(i<buoc.length)setTimeout(chay,i===4?1500:700)})()})})();</script>"""


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class BonManNhomB(unittest.TestCase):
    chay = gd.GiaoDien.chay

    def test_bon_man(self):
        self.tam = tempfile.mkdtemp(dir=TMP)
        with open(os.path.join(HERE, 'host-moi.html'), encoding='utf-8') as f:
            goc = f.read()
        trang = os.path.join(self.tam, 'trang.html')
        with open(trang, 'w', encoding='utf-8', newline='\n') as f:
            f.write(goc.replace('<head>', '<head>' + CHEN.replace('__BC__', json.dumps(BAO_CAO, ensure_ascii=False)), 1))
        cu = srv.STATIC['/']
        srv.STATIC['/'] = (trang, 'text/html; charset=utf-8')
        self.addCleanup(srv.STATIC.__setitem__, '/', cu)
        ra, loi_tr = self.chay(BASE + '/', ['--disable-3d-apis', '--window-size=1280,900', '--dump-dom'], 9000)
        if b'<html' not in ra[:2000].lower():
            self.skipTest('trình duyệt không in được trang: ' + loi_tr.strip()[-300:])
        m = re.search(rb'<pre id="__ket-qua">(.*?)</pre>', ra, re.S)
        self.assertTrue(m, 'trang không chạy tới cuối đoạn kiểm tra')
        kq = json.loads(_html.unescape(m.group(1).decode('utf-8')))
        o = [x for x in kq['loi'] if x.startswith('TAI: https://tile.openstreetmap.org/')]   # ô bản đồ nền: bài chặn mạng ngoài nên tải hỏng
        self.assertEqual([x for x in kq['loi'] if x not in o], [], kq)
        self.assertTrue(o, kq)                                                    # màn An Giang có thử tải nền (cùng một đường trên Windows và CI Linux)
        self.assertEqual(kq['ag']['anh'], 0, kq)                                  # ô tải hỏng tự gỡ: không mạng thì chỉ còn các xã
        for ma in BON:
            self.assertIn(ma, kq['man'])                                            # đủ bốn màn đăng ký với vỏ (bảng lệnh Ctrl K tự có)
        self.assertEqual((kq['tq']['so'], kq['tq']['dong'], kq['tq']['tieu']), (4, 3, 'Tổng quan'), kq)
        self.assertGreaterEqual(kq['tq']['chip'], 2, kq)                            # toà có sẵn, máy chủ, Claude
        bc = kq['bc']
        self.assertEqual((bc['so'], bc['vd'], bc['bd'], bc['nhom'], bc['an'], bc['moi']), (4, 2, 1, 1, False, 1), kq)   # lọc "Mới": còn một vấn đề
        self.assertEqual(bc['the_b'], 0, kq)                                        # chữ từ tài liệu đi qua HM.esc, không thành thẻ HTML
        self.assertEqual(kq['goi'][:2], ['dieu_hanh', 'qd_ds'], kq)                 # chỉ đọc khi mở màn; không gọi Claude
        ag = kq['ag']
        self.assertGreaterEqual(ag['duong'], 100, kq)                               # bản đồ đủ các xã có đường viền
        self.assertTrue(ag['lan'], kq)                                              # lăn chuột trên bản đồ thì phóng (gắn đúng svg bản đồ, không phải biểu tượng nút)
        self.assertEqual((ag['ds'], ag['tat']), (105, 105), kq)
        self.assertEqual(ag['ds_chot'], ag['chot'], kq)                             # danh sách lọc "Đã chốt" khớp số trên nút
        self.assertTrue(ag['the'] == 1 and ag['ten'], kq)                           # bấm một xã: mở thẻ đúng xã đó
        self.assertGreaterEqual(kq['kt']['the'], 1, kq)                             # phòng Kế toán luôn có thẻ (chưa nối thì ghi chưa nối)
        self.assertEqual(kq['kt']['con'], 1, kq)                                    # mỗi lần mở màn chỉ một khung con: màn trước đã gỡ
        self.assertEqual((kq['ve']['an'], kq['ve']['con']), (True, 0), kq)        # về bản đồ: khung màn đóng, trống


class NguonNhomB(unittest.TestCase):
    """Không cần trình duyệt: bốn màn đúng chỗ, đúng khuôn, không viết cứng tên công ty, Kế toán chỉ gửi lệnh phòng."""

    def test_khuon(self):
        with open(os.path.join(HERE, 'host-moi.html'), encoding='utf-8') as f:
            trang = f.read()
        for ten in BON:
            with open(os.path.join(MAN, ten + '.js'), encoding='utf-8') as f:
                ma = f.read()
            with open(os.path.join(MAN, ten + '.css'), encoding='utf-8') as f:
                css = f.read()
            self.assertIn("HM.dangKy({ten:'%s'" % ten, ma)
            self.assertIn("HM.dangKy({ten:'%s'" % ten, trang)                        # build.py đã ghép vào app
            self.assertIn('unmount()', ma)
            self.assertIn('.m-' + ten, css)
            self.assertNotIn('Bảo Long', ma)
            self.assertNotIn('localStorage', ma)
            self.assertEqual(re.findall(r'var\(--(?!dna-|mau\b|ag-)[\w-]+', css), [], ten)   # chỉ token --dna-* (và biến riêng của màn)
        with open(os.path.join(MAN, 'ke-toan.js'), encoding='utf-8') as f:
            kt = f.read()
        self.assertIn("do:'phong'", kt)                                             # Kế toán chỉ gửi lệnh phòng tự khai, qua /api/act
        self.assertNotIn('fetch(', kt)
