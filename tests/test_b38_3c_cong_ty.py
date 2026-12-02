# -*- coding: utf-8 -*-
"""B38-3C: năm màn nhóm C của app Host mới (phong-ban, ban-lam-viec, quan-ly, dinh-ky, nhat-ky) trong src/host-moi/man.
Không cần trình duyệt: mỗi tệp đăng ký đúng mã màn, chỉ gọi máy chủ qua HM.api, gửi đúng các lệnh cũ của nhóm, kiểu chỉ dùng token DNA.
Có trình duyệt: mở /host-moi thật, đi qua từng màn bằng địa chỉ #/man/<ten>[/<tham>], màn dựng được, không lỗi, bảng lệnh có lối vào."""
import glob
import html as _html
import re

from khung import *  # noqa: F401,F403
import test_giao_dien as gd

MAN = os.path.join(HERE, 'src', 'host-moi', 'man')
TEN = ('phong-ban', 'ban-lam-viec', 'quan-ly', 'dinh-ky', 'nhat-ky')
LENH = {'phong-ban': ("do:'phong'", 'PB_NGUY.test('),
        'ban-lam-viec': ("do:'assign'", "do:'skill_share'", "target:'staff:'", "do:'task'", "api.taiKyNang("),
        'quan-ly': ("do:'ql_undo'", "do:'tk_cap'", "do:'tk_khoa'", "do:'tk_quyen'", "do:'claude_cap'", "do:'kn_xoa'"),
        'dinh-ky': ("do:'lich_add'", "lich:'lich_bat'", "lich:'lich_del'", "'doi_may_bat'", "'doi_may_tat'", "doi:'doi_mau'", "doi:'doi_xuat'", "doi:'doi_nhap'"),
        'nhat-ky': ()}


def doc(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


class CongTyHostMoiMa(unittest.TestCase):
    def test_moi_man_dang_ky_va_chi_qua_api(self):
        for ten in TEN:
            ma = doc(os.path.join(MAN, ten + '.js'))
            self.assertIn("HM.dangKy({ten:'%s'" % ten, ma)
            for cam in ('fetch(', 'XMLHttpRequest', 'localStorage', 'setInterval(', 'than.html', 'hostAct(', 'prompt(', 'Bảo Long'):
                self.assertNotIn(cam, ma, (ten, cam))                               # chỉ gọi máy chủ qua HM.api; không hộp thoại trình duyệt; không tên công ty
            for l in LENH[ten]:
                self.assertIn(l, ma, (ten, l))                                       # đủ lệnh cũ của nhóm C
            self.assertIn('unmount(){this.bo&&this.bo();this.ac&&this.ac.abort()}', ma)   # bỏ nghe và gỡ sự kiện khi rời màn

    def test_kieu_chi_token_dna(self):
        for p in glob.glob(os.path.join(MAN, 'cong-ty.css')):
            css = re.sub(r'/\*.*?\*/', '', doc(p), flags=re.S)
            self.assertIsNone(re.search(r'#[0-9a-fA-F]{3,8}\b', css))               # không màu viết cứng
            for luat in re.findall(r'([^{}]+)\{', css):
                if luat.strip().startswith(('@', 'from', 'to')):
                    continue                                                     # @media, khung hình động
                for s in luat.split(','):
                    self.assertTrue(s.strip().startswith('.m-c'), s)                 # mọi luật nằm dưới lớp gốc của màn

    def test_phong_ban_khong_viet_cung_ma_phong(self):
        ma = doc(os.path.join(MAN, 'phong-ban.js'))
        for cam in ("'sync'", "'backup'", "'report'", "sync:", "backup:", "report:", "'rescan'"):
            self.assertNotIn(cam, ma)                                                # chỉ bày lệnh phòng tự khai (CLAUDE.md: không viết cứng tên phòng ban trong src)

    def test_tai_ky_nang_qua_api(self):
        ma = doc(os.path.join(HERE, 'src', 'host-moi', 'api.js'))
        self.assertIn("async taiKyNang(body){try{const r=await fetch('/api/skill'", ma)   # /api/skill chỉ gọi trong api.js, như /api/act

    def test_co_trong_trang_dung(self):
        trang = doc(os.path.join(HERE, 'host-moi.html'))
        for ten in TEN:
            self.assertIn("HM.dangKy({ten:'%s'" % ten, trang)                       # build.py đã ghép (build --check giữ khớp)
        self.assertNotIn("HM.dangKy({ten:'phong-ban'", doc(os.path.join(HERE, 'index.html')))   # app cũ không đổi


CHEN = r"""<script>(function(){var loi=[];addEventListener('error',function(e){if(e instanceof ErrorEvent)loi.push('JS: '+e.message)},true);
var ce=console.error;console.error=function(){loi.push('CONSOLE: '+[].map.call(arguments,String).join(' '));return ce.apply(console,arguments)};
addEventListener('load',function(){setTimeout(function(){
 var s=HM.api.trang()||{},ban=((s.staff||[])[0]||{}).name||'',pb=((s.toa||[])[0]||{}).ma||'',ds=['phong-ban','phong-ban/'+pb,'ban-lam-viec','ban-lam-viec/'+ban,'quan-ly','dinh-ky','nhat-ky'],kq={man:{},co_state:!!HM.api.trang()};
 kq.pal=[];Object.keys(HM.man).forEach(function(k){var o=HM.man[k];if(o.lenh)(o.lenh(s,HM.api,HM.dh)||[]).forEach(function(l){kq.pal.push(l.nhan)})});
 var i=0;(function buoc(){if(i>=ds.length){kq.loi=loi.concat(HM.loi.map(function(x){return 'HM: '+x.chu}));var p=document.createElement('pre');p.id='__ket-qua';p.textContent=JSON.stringify(kq);document.body.appendChild(p);return}
  var d=ds[i++];location.hash='#/man/'+d;setTimeout(function(){var ten=d.split('/')[0],g=document.querySelector('#hm-man-noi .m-c.m-'+ten);
   kq.man[d]={tieu:document.getElementById('hm-man-t').textContent,goc:!!g,so:g?g.querySelectorAll('.hm-so').length:0,the:g?g.querySelectorAll('.hm-the').length:0,
    loi:!document.getElementById('hm-loi').hidden};buoc()},300)})()},2500)})})();</script>"""


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class CongTyHostMoi(unittest.TestCase):
    chay = gd.GiaoDien.chay

    @classmethod
    def setUpClass(cls):
        cls.tam = tempfile.mkdtemp(dir=TMP)
        cls.trang = os.path.join(cls.tam, 'host-moi.html')
        with open(cls.trang, 'w', encoding='utf-8', newline='\n') as f:
            f.write(doc(os.path.join(HERE, 'host-moi.html')).replace('<head>', '<head>' + CHEN, 1))

    def test_di_qua_tung_man(self):
        cu = srv.STATIC['/host-moi']
        srv.STATIC['/host-moi'] = (self.trang, 'text/html; charset=utf-8')
        self.addCleanup(srv.STATIC.__setitem__, '/host-moi', cu)
        ra, loi_tr = self.chay(BASE + '/host-moi', ['--disable-3d-apis', '--window-size=1280,800', '--dump-dom'], 8000)
        if b'<html' not in ra[:2000].lower():
            self.skipTest('trình duyệt không in được trang: ' + loi_tr.strip()[-300:])
        m = re.search(rb'<pre id="__ket-qua">(.*?)</pre>', ra, re.S)
        self.assertTrue(m, 'trang không chạy tới cuối đoạn kiểm tra')
        kq = json.loads(_html.unescape(m.group(1).decode('utf-8')))
        if os.environ.get('IN_KQ'):
            print(json.dumps(kq))
        self.assertEqual([x for x in kq['loi'] if not x.startswith('TAI: ')], [], kq)
        self.assertTrue(kq['co_state'], kq)
        tieu = {'phong-ban': 'Phòng ban', 'ban-lam-viec': 'Bàn làm việc', 'quan-ly': 'Quản lý', 'dinh-ky': 'Định kỳ', 'nhat-ky': 'Nhật ký'}
        for d, v in kq['man'].items():
            ten = d.split('/')[0]
            self.assertEqual((v['tieu'], v['goc'], v['loi']), (tieu[ten], True, False), (d, v))
            self.assertGreaterEqual(v['so'] + v['the'], 1, (d, v))                    # màn có nội dung thật, không trống
        for d in ('phong-ban', 'ban-lam-viec', 'quan-ly', 'dinh-ky', 'nhat-ky'):
            self.assertGreaterEqual(kq['man'][d]['so'], 4, d)                         # dải số đo ở đầu mỗi màn
        self.assertIn('Đặt việc định kỳ mới', kq['pal'], kq)                          # bảng lệnh có lối vào riêng của màn


if __name__ == '__main__':
    unittest.main()
