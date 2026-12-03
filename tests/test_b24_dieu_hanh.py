# -*- coding: utf-8 -*-
"""B24-7 (T081): trang điều hành sau khi gỡ lớp Bàn Việc (chế độ tramOn) khỏi index.html.

1. Cấu trúc: so van-phong/index.html với mẫu chụp từ main (tests/mau-giao-dien/the-dieu-hanh.txt, một dòng một thẻ "tên<TAB>định danh"),
   bỏ cả cây con của các định danh trong tests/mau-giao-dien/dau-cu.txt (giao diện Bàn Việc cũ). Không thẻ nào, định danh nào của mẫu được mất;
   thêm thẻ mới thì không cần dựng lại mẫu. CI lấy kho một lớp (không có lịch sử main) nên mẫu nằm trong kho:
       python tests/test_b24_dieu_hanh.py --dung <commit>     dựng lại mẫu từ van-phong/index.html của <commit>
2. Hành vi: mở trang điều hành thật ở bản trực tiếp trong trình duyệt không cửa sổ (cùng cách với test_giao_dien), mỗi tệp đã gỡ nhánh tramOn một ca:
   ai-tai-lieu.js (K17 hỏi đáp, K18 danh mục, lịch sử, đối chiếu), an-giang.js (K39), ke-hoach.js (K40), bao-cao-dieu-hanh.js,
   bang-dieu-hanh.js, trang.js, vong-lap.js. Không có trình duyệt thì phần 2 bỏ qua.
"""
import collections
import html as _html
import html.parser
import re
import subprocess

from khung import *  # noqa: F401,F403
import test_giao_dien as gd

MAU = os.path.join(GOC, 'tests', 'mau-giao-dien', 'the-dieu-hanh.txt')
DAU_CU = os.path.join(GOC, 'tests', 'mau-giao-dien', 'dau-cu.txt')
RONG = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'}


class _Cay(html.parser.HTMLParser):
    """Dãy (độ sâu, tên thẻ, định danh) theo thứ tự xuất hiện."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ngan, self.ra = [], []

    def handle_starttag(self, tag, at):
        self.ra.append((len(self.ngan), tag, dict(at).get('id') or ''))
        if tag not in RONG:
            self.ngan.append(tag)

    def handle_startendtag(self, tag, at):
        self.ra.append((len(self.ngan), tag, dict(at).get('id') or ''))

    def handle_endtag(self, tag):
        if tag in self.ngan:
            while self.ngan and self.ngan.pop() != tag:
                pass


def dinh_danh_cu():
    """(cây, thẻ) từ dau-cu.txt. cây: định danh ghi nguồn là trang điều hành (khối #tram*, #khoa*, #cn-* của lớp Bàn Việc cũ), bỏ cả cây con.
    thẻ: định danh của trang Bàn Việc cũ (src/ban-moi); vài cái trùng tên thẻ chứa của trang điều hành (#ben, #san, #kq) nên chỉ bỏ chính thẻ đó."""
    cay, the = set(), set()
    with open(DAU_CU, encoding='utf-8') as f:
        for d in (x.rstrip('\n').split('\t') for x in f):
            if d[0] == 'id' and len(d) == 3:
                (cay if d[2] == 'van-phong/src/than.html' else the).add(d[1])
    return cay, the


def the_trang(chu, cay=None, the=()):
    """[(tên thẻ, định danh)] của trang, bỏ cả cây con của thẻ có định danh trong `cay`, bỏ riêng thẻ có định danh trong `the`."""
    if cay is None:
        cay, the = dinh_danh_cu()
    p = _Cay()
    p.feed(chu)
    ra, sau = [], None
    for d, t, i in p.ra:
        if sau is not None and d > sau:
            continue
        sau = None
        if i in cay:
            sau = d
        elif i not in the:
            ra.append((t, i))
    return ra


def doc_mau():
    with open(MAU, encoding='utf-8') as f:
        dong = f.read().splitlines()
    return dong[0], [tuple(x.split('\t')) for x in dong[1:]]


def thieu_so_voi_mau(chu):
    """Thẻ và định danh của mẫu mà trang `chu` không còn (Counter, rỗng là đạt)."""
    return collections.Counter(doc_mau()[1]) - collections.Counter(the_trang(chu))


def dung_mau(commit):
    chu = subprocess.run(['git', 'show', commit + ':van-phong/index.html'], cwd=GOC, capture_output=True, check=True).stdout.decode('utf-8')
    sha = subprocess.run(['git', 'rev-parse', commit], cwd=GOC, capture_output=True, text=True, check=True).stdout.strip()
    with open(MAU, 'w', encoding='utf-8', newline='\n') as f:
        f.write('# goc %s\n' % sha + ''.join('%s\t%s\n' % x for x in the_trang(chu)))


class B24DieuHanhCauTruc(unittest.TestCase):

    def test_cung_the_cung_dinh_danh_voi_main(self):
        dau, mau = doc_mau()
        self.assertRegex(dau, r'^# goc [0-9a-f]{40}$')
        self.assertGreater(len(mau), 300, 'mẫu phải chụp cả trang điều hành')
        with open(os.path.join(HERE, 'index.html'), encoding='utf-8') as f:
            thieu = thieu_so_voi_mau(f.read())
        self.assertEqual(dict(thieu), {}, 'trang điều hành mất thẻ hay định danh so với main (ngoài phần giao diện Bàn Việc cũ trong dau-cu.txt)')

    def test_khong_con_ban_cu_trong_trang_dieu_hanh(self):
        """Review B24-7 (38d, T084): khối bàn cũ #ban, luật [data-tram], nhánh dataset.tram, agSua (An Giang luôn sửa được), lớp ban-san, kiểu màn
        khoá cũ (khoa-hop, khoa-man) và ba tệp kiểu của bàn cũ gỡ hẳn, không chỉ ẩn."""
        with open(os.path.join(HERE, 'index.html'), encoding='utf-8') as f:
            chu = f.read()
        self.assertEqual(re.findall(r'\bid="(ban|cb)"', chu), [], 'khối bàn cũ #ban còn trong index.html')
        self.assertEqual([d for d in ('data-tram', 'dataset.tram', 'agSua', 'ban-san', 'khoa-hop', 'khoa-man') if d in chu], [])
        self.assertEqual([t for t in ('ban-viec-ban.css', 'ban-viec-trang.css', 'khoa.css') if os.path.exists(os.path.join(HERE, 'src', 'css', t))], [])
        self.assertIn('ban', dinh_danh_cu()[0], 'dau-cu.txt ghi #ban là cây cũ, để mẫu so với main bỏ cả khối')

    def test_tu_kiem_bat_mat_the(self):
        with open(os.path.join(HERE, 'index.html'), encoding='utf-8') as f:
            chu = f.read()
        mat = re.sub(r'<section id="lich"', '<section id="lich-khac"', chu, count=1)
        self.assertNotEqual(mat, chu)
        self.assertIn(('section', 'lich'), thieu_so_voi_mau(mat))
        self.assertEqual(the_trang('<div id="a"><p id="b"></p></div><i id="c"></i>', {'a'}), [('i', 'c')], 'bỏ cả cây con của định danh cũ')
        self.assertEqual(the_trang('<div id="a"><p id="b"></p></div>', set(), {'a'}), [('p', 'b')], 'định danh trùng tên: chỉ bỏ chính thẻ')


# Chèn vào đầu <head>: ghi lỗi; máy chủ thử chưa có phiếu nào đã xong, chưa đặt bàn lo An Giang, nên lời trả /api/state được thêm một phiếu
# đã xong (khối "Làm lại kèm góp ý" của bang-dieu-hanh.js) và bàn NhanvienD (nút "Giao cho" của an-giang.js). Đợi qua hai lượt hỏi máy chủ (2 giây
# một lượt; ai-tai-lieu.js, bao-cao-dieu-hanh.js chỉ hiện từ lượt sau khi gắn xong nút), bấm thẻ An Giang, mở bảng lệnh, ghi kết quả.
CHEN = r"""<script>(function(){var loi=[];
addEventListener('error',function(e){if(e instanceof ErrorEvent)loi.push('JS: '+e.message+(e.filename?' ('+e.filename.split('/').pop()+':'+e.lineno+')':''))},true);
addEventListener('unhandledrejection',function(e){var r=e.reason;loi.push('PROMISE: '+(r&&r.message||r))});
var ce=console.error;console.error=function(){loi.push('CONSOLE: '+[].map.call(arguments,String).join(' '));return ce.apply(console,arguments)};
var f0=window.fetch;window.fetch=function(u){var p=f0.apply(this,arguments);if(typeof u!=='string'||u.indexOf('/api/state')!==0)return p;
 return p.then(function(r){return r.clone().json().then(function(s){var n=Date.now()/1000;
  s.tasks=(s.tasks||[]).concat([{id:'b24-xong',staff:'NhanvienD',state:'xong',title:'Việc thử đã xong',created:n-600,updated:n-60,ket_qua:'Đã làm xong.'}]);if(s.an_giang&&!s.an_giang.ban)s.an_giang.ban='NhanvienD';
  return new Response(JSON.stringify(s),{status:r.status,headers:{'Content-Type':'application/json'}})},function(){return r})})};
addEventListener('load',function(){setTimeout(function(){
 var $=function(i){return document.getElementById(i)},an=function(i){var e=$(i);return !e||e.hidden},n=function(s){return document.querySelectorAll(s).length},
  the=function(t){return document.querySelector('#ben [role=tablist] [data-the="'+t+'"]')},kq={};
 var tq=the('tq');if(tq)tq.click();
 kq.tieu=($('tieu-de')||{}).textContent||'';kq.khung=document.documentElement.classList.contains('hq')||document.documentElement.classList.contains('tc');
 kq.tram=document.documentElement.dataset.tram||'';kq.tram_id=n('[id^=tram-],[id^=khoa-],[id^=cn-]');kq.so_the=n('#ben [role=tablist] [data-the]');
 kq.org=($('org')||{}).textContent||'';kq.desk=($('desk-ten')||{}).textContent||'';kq.lai=n('[data-lai="b24-xong"]');
 kq.aitl=!an('aitl');kq.ai=['ai-q','ai-hoi','ai-ds','ai-ls','ai-dc','ai-ss'].filter(function(i){return !$(i)});kq.bcdh=!an('bcdh');
 kq.tk=!an('tk-hop');kq.kn=!an('kn-hop');kq.khotl=!an('khotl');kq.lich=!an('lich');
 var b=the('ag');if(b)b.click();
 setTimeout(function(){kq.ag=!an('ag')&&!(the('ag')||{}).hidden;kq.ag_mo=!!$('ag')&&!$('ag').classList.contains('an');kq.bag=an('bag');
  kq.ag_q=n('#ag .ag-q');kq.ag_giao=n('#ag [data-ag-giao]');kq.ag_khoa=n('#ag input:disabled,#ag select:disabled,#ag textarea:disabled');kq.ag_o=n('#ag input,#ag select');
  var po=$('pal-open'),pal=$('pal');if(po)po.click();kq.pal=!!(pal&&pal.open);if(kq.pal)pal.close();kq.loi=loi;
  var p=document.createElement('pre');p.id='__ket-qua';p.textContent=JSON.stringify(kq);document.body.appendChild(p)},500)},4500)})})();</script>"""


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class B24DieuHanhTrinhDuyet(unittest.TestCase):
    chay = gd.GiaoDien.chay
    dieu_hanh = gd.GiaoDien.dieu_hanh
    kq = None

    @classmethod
    def setUpClass(cls):
        cls.tam = tempfile.mkdtemp(dir=TMP)
        with open(os.path.join(HERE, 'index.html'), encoding='utf-8') as f:
            goc = f.read()
        cls.trang = os.path.join(cls.tam, 'trang.html')
        with open(cls.trang, 'w', encoding='utf-8', newline='\n') as f:
            f.write(goc.replace('<head>', '<head>' + CHEN, 1))

    def mo(self):
        """Một lần mở trang cho cả lớp (mỗi ca đọc một phần kết quả)."""
        if B24DieuHanhTrinhDuyet.kq is None:
            ra, loi_tr = self.chay(self.dieu_hanh(), ['--disable-3d-apis', '--window-size=1280,800', '--dump-dom'], 9000)
            if b'<html' not in ra[:2000].lower():
                self.skipTest('trình duyệt không in được trang: ' + loi_tr.strip()[-300:])
            m = re.search(rb'<pre id="__ket-qua">(.*?)</pre>', ra, re.S)
            self.assertTrue(m, 'trang điều hành không chạy tới cuối đoạn kiểm tra')
            B24DieuHanhTrinhDuyet.kq = json.loads(_html.unescape(m.group(1).decode('utf-8')))
        return B24DieuHanhTrinhDuyet.kq

    def test_khong_loi_va_khong_con_lop_ban_viec(self):
        """trang.js: không còn data-tram hay khối #tram*, #khoa*, #cn-*; tiêu đề trang theo thẻ đang mở; không lỗi JS."""
        kq = self.mo()
        loi = [x for x in kq['loi'] if 'Error creating WebGL context' not in x]
        self.assertEqual(loi, [])
        self.assertEqual((kq['tram'], kq['tram_id']), ('', 0))
        self.assertGreater(kq['so_the'], 5)
        self.assertTrue(kq['khung'], 'trang.js: HQ bật cho trang điều hành (khung hq hay tc)')
        self.assertTrue(kq['tieu'].strip(), 'trang.js: tiêu đề theo thẻ đang mở')

    def test_ai_tai_lieu_k17_k18(self):
        """ai-tai-lieu.js: bản trực tiếp có trang AI tài liệu với ô hỏi (K17), danh mục, lịch sử, đối chiếu, so sánh (K18)."""
        kq = self.mo()
        self.assertTrue(kq['aitl'], 'trang AI tài liệu phải hiện ở bản trực tiếp')
        self.assertEqual(kq['ai'], [])

    def test_an_giang_k39(self):
        """an-giang.js: trang điều hành dùng #ag (sửa được, có quyền bàn và nút giao), không bao giờ mở #bag của Bàn Việc."""
        kq = self.mo()
        self.assertTrue(kq['ag'] and kq['ag_mo'], 'thẻ An Giang hiện và mở được')
        self.assertTrue(kq['bag'], '#bag (An Giang của Bàn Việc) phải ẩn')
        self.assertEqual(kq['ag_q'], 1, 'mục "Bàn được dùng An Giang" chỉ trang điều hành có')
        self.assertGreater(kq['ag_giao'], 0, 'đề xuất có nút "Giao cho" bàn')
        self.assertEqual(kq['ag_khoa'], 0, 'trang điều hành luôn sửa được sổ')

    def test_ke_hoach_k40(self):
        """ke-hoach.js: bản trực tiếp hiện tài khoản bàn, sổ kinh nghiệm, kho tài liệu, việc định kỳ."""
        kq = self.mo()
        self.assertEqual((kq['tk'], kq['kn'], kq['khotl'], kq['lich']), (True, True, True, True))

    def test_bao_cao_dieu_hanh(self):
        kq = self.mo()
        self.assertTrue(kq['bcdh'], 'báo cáo điều hành hiện ở bản trực tiếp')

    def test_bang_dieu_hanh(self):
        """bang-dieu-hanh.js: thương hiệu hai dòng và dòng "AI Agent Company"; phiếu đã xong có khối "Làm lại kèm góp ý"."""
        kq = self.mo()
        self.assertEqual(kq['desk'], 'AI Agent Company')
        self.assertTrue(kq['org'].strip())
        self.assertEqual(kq['lai'], 1)

    def test_vong_lap_bang_lenh(self):
        """vong-lap.js: nút bảng lệnh mở bảng lệnh."""
        self.assertTrue(self.mo()['pal'])


if __name__ == '__main__':
    if sys.argv[1:2] == ['--dung'] and len(sys.argv) == 3:
        dung_mau(sys.argv[2])
        print('Đã dựng', MAU)
    else:
        print('Dùng: python tests/test_b24_dieu_hanh.py --dung <commit>')
