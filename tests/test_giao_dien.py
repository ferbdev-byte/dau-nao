# -*- coding: utf-8 -*-
"""Giao diện: mở trang điều hành và trang Bàn Việc trong một trình duyệt không cửa sổ, bấm qua từng thẻ; có lỗi JavaScript là trượt.

Dùng Chrome, Chromium hay Edge có sẵn trên máy (máy chạy CI của GitHub có Chrome); không có thì bỏ qua. TRINH_DUYET=<đường dẫn> chọn trình duyệt khác,
ANH_GIAO_DIEN=<thư mục> chụp thêm ảnh từng thẻ vào thư mục đó, KIEM_GIAO_DIEN=0 bỏ qua cả lớp (máy chủ tự cập nhật thì đặt biến này: không mở trình duyệt).
Không cần thư viện ngoài: trang được chèn một đoạn mã nhỏ ghi lại lỗi và tự bấm qua các thẻ, trình duyệt in DOM ra (--dump-dom), kiểm thử đọc kết quả
ở cuối DOM. Trình duyệt chạy với hồ sơ tạm, không ra mạng ngoài (mọi tên miền trừ 127.0.0.1 đều không phân giải), xong thì xoá hồ sơ đó.

Chạy cùng mọi kiểm thử khác: python van-phong/test_server.py (hay chỉ file này: python van-phong/test_server.py test_giao_dien)."""
import html as _html
import re
import subprocess

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)

MAU = os.path.join(GOC, 'tests', 'mau-hop-thu', '_hop-thu')
MK_RIENG = 'mat-khau-mau-cua-lan'      # mật khẩu mẫu trong tests/mau-hop-thu/_hop-thu/mat-khau, chỉ dùng trong kiểm thử

# Chèn vào đầu <head>, chạy trước mọi mã của trang: ghi lại lỗi, đợi trang dựng xong rồi bấm lần lượt từng thẻ đang hiện,
# cuối cùng ghi kết quả thành JSON trong <pre id="__ket-qua"> ở cuối trang. Địa chỉ có ?chup=<thẻ> thì chỉ mở thẻ đó để chụp ảnh.
CHEN = r"""<script>(function(){var loi=[];
addEventListener('error',function(e){if(e instanceof ErrorEvent)loi.push('JS: '+e.message+(e.filename?' ('+e.filename.split('/').pop()+':'+e.lineno+')':''));
 else if(e.target&&(e.target.src||e.target.href))loi.push('TAI: '+(e.target.src||e.target.href))},true);
addEventListener('unhandledrejection',function(e){var r=e.reason;loi.push('PROMISE: '+(r&&r.message||r))});
var ce=console.error;console.error=function(){loi.push('CONSOLE: '+[].map.call(arguments,String).join(' '));return ce.apply(console,arguments)};
function xong(kq){var p=document.createElement('pre');p.id='__ket-qua';p.textContent=JSON.stringify(kq);document.body.appendChild(p)}
var chup=(location.search.match(/[?&]chup=([\w-]+)/)||[])[1];
addEventListener('load',function(){setTimeout(function(){
 var tram=document.documentElement.dataset.tram==='1',ben=document.getElementById(tram?'cb':'ben'),da=[],sk=[],dau=0,i=0,
  san=function(){var f=document.getElementById('san-3d'),w=null;try{w=f&&f.contentWindow&&f.contentWindow.__thu3d||null}catch(e){}return{f:f,w:w,cua:f&&f.contentWindow}},
  nut=ben?[].slice.call(ben.querySelectorAll('[role=tablist] [data-the]')).filter(function(b){return !b.hidden}):[];
 if(chup){nut.forEach(function(b){if(b.dataset.the===chup)b.click()});return}     /* chụp ảnh: chỉ mở đúng một thẻ */
 (function buoc(){
  if(i<nut.length){var b=nut[i++];b.click();setTimeout(function(){var p=document.getElementById(b.dataset.the);
   da.push([b.dataset.the,b.getAttribute('aria-selected')==='true',!!p&&!p.hidden&&!p.classList.contains('an')]);
   var s=san(),c=s.f&&s.f.parentNode;if(s.cua&&!dau){dau=1;try{s.cua.__dau=1}catch(e){}}      /* sân khấu 3D dùng chung: sau mỗi thẻ nó đang nằm ở trang nào, ngữ cảnh gì, có đang tạm dừng không */
   sk.push([b.dataset.the,c?(c.classList.contains('o-san')?'sodo':c.classList.contains('tq-san')?'tq':'?'):'',s.w&&s.w.nguCanh?s.w.ngu:null,s.w&&s.w.nguCanh?s.w.dangNgung:null]);buoc()},400);return}
  var an=function(id){var e=document.getElementById(id);return !e||e.hidden};
  xong({loi:loi,the:da,tram:tram,song:(document.getElementById('tq-song')||{}).textContent||'',khoa:!an('khoa-man'),cap_nhat:!an('cn-man'),khong_3d:!an('nogl'),hq:document.documentElement.classList.contains('hq'),tc:document.documentElement.classList.contains('tc'),gon:document.documentElement.classList.contains('tc-gon'),nut_gon:!!document.querySelector('#nav-ben #btn-gon')&&!!document.getElementById('tc-che'),may:document.querySelectorAll('#may-dl dt').length,ag:(document.getElementById('tq-ag-dem')||{}).textContent||'',ag_hang:document.querySelectorAll('#tq-ag-ds li').length,dv:document.querySelectorAll('#tq-kpi .kpi-so .dv').length,kpi3:(document.querySelectorAll('#tq-kpi .kpi-phu')[2]||{}).textContent||'',nk_loai:[].map.call(document.querySelectorAll('#tq-log li'),function(e){return e.dataset.l||''}).filter(function(x){return !x}).length,nk_moi:(document.getElementById('tq-log-t')||{}).textContent||'',tieu:(document.getElementById('tieu-de')||{}).textContent||'',san3d_src:(document.getElementById('san-3d')||{}).src||'',kpi:document.querySelectorAll('#tq-kpi .kpi').length,nhan:document.querySelectorAll('#so2d .hq-nhan').length,
   tuy_chon:!!document.querySelector('#tk #btn-nen')&&!!document.querySelector('#tk #mode-link'),nut_chan:!!document.querySelector('.nav-chan #btn-tk'),tt:document.querySelectorAll('#hq-tt li').length,san3d:!!document.getElementById('san-3d'),co3d:!!document.querySelector('.tq-san.co-3d,.o-san.co-3d'),sk:sk,sk_khung:document.querySelectorAll('#san-3d').length,sk_cung:(function(){var s=san();try{return !!(s.cua&&s.cua.__dau===1)}catch(e){return false}})(),sk_doi:typeof Element.prototype.moveBefore==='function',lien:document.querySelectorAll('section.lien').length,xoa:an('xoa')?-1:document.querySelectorAll('#xoa-ds li').length})})()},1500)})})();</script>"""


def tim_trinh_duyet():
    """Đường dẫn Chrome, Chromium hay Edge trên máy này, hoặc None."""
    if os.environ.get('TRINH_DUYET'):
        return os.environ['TRINH_DUYET'] if os.path.isfile(os.environ['TRINH_DUYET']) else None
    for ten in ('google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'microsoft-edge', 'msedge', 'chrome'):
        p = shutil.which(ten)
        if p:
            return p
    for p in (r'%ProgramFiles%\Google\Chrome\Application\chrome.exe', r'%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe',
              r'%LocalAppData%\Google\Chrome\Application\chrome.exe', r'%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe',
              r'%ProgramFiles%\Microsoft\Edge\Application\msedge.exe', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'):
        p = os.path.expandvars(p)
        if os.path.isfile(p):
            return p
    return None


TRINH_DUYET = tim_trinh_duyet()
from thienkhu import an_giang as ag_mc  # noqa: E402
AG_MAU = [('xa-an-phu', {'gui': True}), ('phuong-long-xuyen', {'gui': True, 'hop_dong': True, 'dt': '0296 3841 234'}), ('phuong-rach-gia', {'gui': True}),
          ('xa-chau-thanh', {'gui': True, 'ghi': 'Hẹn gọi lại thứ hai'}), ('dac-khu-phu-quoc', {'hop_dong': True})]


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class GiaoDien(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.tam = tempfile.mkdtemp(dir=TMP)
        with open(os.path.join(HERE, 'index.html'), encoding='utf-8') as f:
            goc = f.read()
        cls.trang = os.path.join(cls.tam, 'trang.html')       # trang thật, chèn thêm đoạn kiểm tra
        with open(cls.trang, 'w', encoding='utf-8', newline='\n') as f:
            f.write(goc.replace('<head>', '<head>' + CHEN, 1))

    def chay(self, url, them, cho):
        """Một lần chạy trình duyệt không cửa sổ với hồ sơ tạm. Trả về (stdout, stderr)."""
        ho_so = tempfile.mkdtemp(dir=self.tam)
        lenh = [TRINH_DUYET, '--headless', '--no-first-run', '--no-default-browser-check', '--user-data-dir=' + ho_so, '--no-proxy-server',
                '--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1', '--disable-background-networking', '--disable-component-update',
                '--disable-sync', '--disable-extensions', '--disable-default-apps', '--no-pings', '--mute-audio', '--enable-unsafe-swiftshader',
                '--virtual-time-budget=%d' % cho] + them + [url]
        if sys.platform.startswith('linux'):
            lenh.insert(1, '--no-sandbox')      # máy Linux chạy CI hay chạy bằng root thường không dựng được hộp cát; trang chỉ là trang của mình, mạng ngoài đã chặn
        try:
            r = subprocess.run(lenh, capture_output=True, timeout=90)
        finally:
            shutil.rmtree(ho_so, ignore_errors=True)
        return r.stdout, r.stderr.decode('utf-8', 'replace')

    def mo(self, url, ten, co_3d=False):
        """Mở trang, bấm qua mọi thẻ; trang không được có lỗi JavaScript và mỗi thẻ bấm vào phải mở đúng bảng của nó. Trả về kết quả đoạn kiểm tra."""
        them = [] if co_3d else ['--disable-3d-apis']           # máy không có 3D vẫn phải dùng được trang
        ra, loi_tr = self.chay(url, them + ['--window-size=1280,800', '--dump-dom'], 9000)
        if b'<html' not in ra[:2000].lower():
            self.skipTest('trình duyệt không in được trang: ' + loi_tr.strip()[-300:])
        m = re.search(rb'<pre id="__ket-qua">(.*?)</pre>', ra, re.S)
        self.assertTrue(m, '%s: trang không chạy tới cuối đoạn kiểm tra' % ten)
        kq = json.loads(_html.unescape(m.group(1).decode('utf-8')))
        goc = url.split('#')[0].rstrip('/')
        loi = [x for x in kq['loi'] if not (x.startswith('TAI: ') and not x[5:].startswith(goc))]     # chỉ tính file của chính trang; phông chữ từ mạng ngoài bị chặn
        if co_3d and any('Error creating WebGL context' in x for x in loi):
            self.skipTest('trình duyệt trên máy này không có WebGL')
        if not co_3d:
            loi = [x for x in loi if 'Error creating WebGL context' not in x]        # three.js tự báo khi không tạo được cảnh: đúng điều đang thử
        self.assertEqual(loi, [], ten)
        self.assertEqual([t for t, chon, hien in kq['the'] if not (chon and hien)], [], '%s: thẻ bấm vào mà không mở bảng của nó' % ten)
        self.assertTrue(kq['khong_3d'], ten)                    # từ 20/11/2026 sân khấu là ảnh trụ sở kèm nhãn sống, trang không dựng cảnh WebGL nữa
        anh = os.environ.get('ANH_GIAO_DIEN')
        if anh:
            os.makedirs(anh, exist_ok=True)
            dau, _, sau = url.partition('#')
            for the in [t[0] for t in kq['the'] if not co_3d or t[0] in ('tq', 'sodo')]:      # ảnh có 3D lâu: chỉ chụp hai trang có văn phòng
                self.chay(dau + '?chup=' + the + ('#' + sau if sau else ''), them + ['--window-size=1440,900', '--hide-scrollbars',
                          '--screenshot=' + os.path.join(os.path.abspath(anh), '%s-%s.png' % (ten, the))], 3500)
        return kq

    # ---------- trang điều hành trên máy chủ ----------
    def dieu_hanh(self):
        cu = srv.STATIC['/']
        srv.STATIC['/'] = (self.trang, 'text/html; charset=utf-8')         # đường dẫn tuyệt đối: os.path.join bỏ phần thư mục của máy chủ
        self.addCleanup(srv.STATIC.__setitem__, '/', cu)
        cu_ag = json.loads(json.dumps(mc.an_giang.AG))                     # trang An Giang có vài xã đã gửi, đã chốt để bày đủ màu
        self.addCleanup(lambda: mc.an_giang.AG.update(cu_ag))
        so = {}
        for i, (ma, thay) in enumerate(AG_MAU):
            ag_mc.sua(so, ma, thay, 'NhanvienD', time.time() - 3600 + i)
        ag_mc.sua(so, 'xa-vinh-hau', {'gui': True}, 'NhanvienD', time.time() - 20 * 86400)       # gửi lâu chưa chốt: có đề xuất gọi lại
        mc.an_giang.AG.update(tt=so['tt'], ls=so['ls'], giao={})
        return BASE + '/'

    def test_trang_dieu_hanh_truc_tiep(self):
        kq = self.mo(self.dieu_hanh(), 'dieu-hanh')
        self.assertEqual((kq['tram'], kq['song']), (False, 'Trực tiếp'))
        self.assertGreaterEqual(len(kq['the']), 8)
        # trang máy chủ khoác khung mới (lớp tc, nền than chì) thay cho lớp hq: bốn thẻ số liệu, nhãn sống trên ảnh, nút tuỳ chọn giữ đổi nền và đường sang mô phỏng
        self.assertTrue(kq['tc'] and not kq['hq'] and kq['tuy_chon'] and kq['nut_chan'], kq)
        self.assertTrue(kq['nut_gon'], kq)                         # nút thu gọn thanh bên và lớp che của thanh bên nổi
        self.assertFalse(kq['gon'], kq)                            # cửa sổ thử rộng 1280 (trên 1180): thanh bên mở sẵn, chưa ai bấm thu gọn
        self.assertEqual(kq['may'], 3)                             # bảng tình trạng máy chủ ở chân thanh bên: đã chạy, đồng bộ, cần để ý
        self.assertRegex(kq['ag'], r'^\d+ đang chạy tác vụ, \d+ trợ lý đang bật$')     # khối Agent đang chạy tác vụ: trợ lý có việc đang làm, tách khỏi trợ lý đang bật; số đang online nằm ở thẻ AI-Assistant
        self.assertGreaterEqual(kq['ag_hang'], 1)
        self.assertEqual(kq['dv'], 3)                              # dải chỉ số: ba ô có số to kèm đơn vị nhỏ
        self.assertIn('chạy tác vụ', kq['kpi3'])                   # ô AI-Assistant đang online ghi riêng số trợ lý đang chạy tác vụ
        self.assertEqual((kq['nk_loai'], kq['nk_moi']), (0, 'Hoạt động trực tiếp'))     # dòng nào của Hoạt động trực tiếp cũng có loại nguồn
        self.assertEqual(kq['kpi'], 4)
        self.assertGreaterEqual(kq['nhan'], 1)
        self.assertFalse(kq['san3d'] or kq['co3d'], kq)             # máy không có WebGL: khung 3D tự gỡ, sân khấu ảnh và các nhãn dùng như cũ

    def test_trang_dieu_hanh_khung_cu(self):
        """Đường quay lui: mở trang với ?khung=cu thì trang máy chủ dùng lại lớp hq như trước khi có khung mới, không còn lớp tc."""
        kq = self.mo(self.dieu_hanh() + '?khung=cu', 'dieu-hanh-khung-cu')
        self.assertTrue(kq['hq'] and not kq['tc'] and not kq['gon'], kq)
        self.assertEqual(kq['kpi'], 4)

    def test_trang_dieu_hanh_mo_phong(self):
        kq = self.mo(self.dieu_hanh() + '#mo-phong', 'dieu-hanh-mo-phong')
        self.assertEqual((kq['tram'], kq['song']), (False, 'Mô phỏng'))
        self.assertTrue(kq['tc'] and not kq['hq'], kq)
        self.assertEqual(kq['kpi'], 4)                             # bản mô phỏng cũng bốn thẻ, số của mô phỏng

    def test_ban_thu_3d(self):
        """Bản thử sân khấu 3D ở /thu-3d: không lỗi JavaScript; máy không có WebGL thì hiện ảnh tĩnh; có WebGL thì bàn và phòng ban lấy từ /api/state."""
        with open(os.path.join(HERE, 'thu-3d.html'), encoding='utf-8') as f:
            goc = f.read()
        chen = ("<script>(function(){var loi=[];addEventListener('error',function(e){if(e instanceof ErrorEvent)loi.push(e.message)});"
                "addEventListener('load',function(){setTimeout(function(){var p=document.createElement('pre'),t=window.__thu3d;p.id='__ket-qua';"
                "var r={loi:loi,tinh:document.documentElement.classList.contains('khong-3d'),that:!!(t&&t.that),tc:document.documentElement.classList.contains('tc'),gon:document.querySelectorAll('.nh.gon').length,"
                "ban:t?t.BAN.filter(function(b){return b.hien}).map(function(b){return b.ten}):[],phong:t?t.PHONG.filter(function(x){return x&&x.hien}).length:0,nguon:document.getElementById('nguon').textContent},ghi=function(){p.textContent=JSON.stringify(r);document.body.appendChild(p)};"
                "if(!t||!t.nguCanh||!/[?&]nhung=1/.test(location.search)){ghi();return}"
                "t.nguCanh('sodo');r.ngu=t.ngu;r.lop_sodo=document.documentElement.classList.contains('sodo');r.mq=t.mq;t.ngung(true);var a=t.soLap,v=t.soVe;"
                "setTimeout(function(){r.dung=[t.soLap-a,t.soVe-v,t.dangNgung];r.nghi=t.choNhip;t.ngung(false);r.chay=[t.dangNgung,t.choNhip];t.nguCanh('tq');r.ngu2=t.ngu;r.mq2=t.mq;ghi()},400)},3500)})})();</script>")
        tep = os.path.join(self.tam, 'thu-3d.html')
        with open(tep, 'w', encoding='utf-8', newline='\n') as f:
            f.write(goc.replace('<head>', '<head>' + chen, 1))
        srv.STATIC['/thu-3d-kiem'] = (tep, 'text/html; charset=utf-8')
        self.addCleanup(srv.STATIC.pop, '/thu-3d-kiem', None)

        def chay(them, tham='?tu-giam=0'):
            ra, loi_tr = self.chay(BASE + '/thu-3d-kiem' + tham, them + ['--window-size=1280,800', '--dump-dom'], 7000)      # đoạn kiểm tra ghi kết quả sau 3,5 giây; máy CI vẽ bằng phần mềm nên không để dư nhiều
            if b'<html' not in ra[:2000].lower():
                self.skipTest('trình duyệt không in được trang: ' + loi_tr.strip()[-300:])
            m = re.search(rb'<pre id="__ket-qua">(.*?)</pre>', ra, re.S)
            self.assertTrue(m, 'trang thử không chạy tới cuối đoạn kiểm tra')
            return json.loads(_html.unescape(m.group(1).decode('utf-8')))
        kq = chay(['--disable-3d-apis'])
        self.assertEqual(kq['loi'], [])
        self.assertTrue(kq['tinh'])                                 # không có WebGL: ảnh tĩnh, không dựng cảnh
        kq = chay([])
        self.assertEqual([x for x in kq['loi'] if 'WebGL' not in x], [])
        if not kq['tinh']:                                          # máy có WebGL: trang đọc việc thật, không còn là mô phỏng
            self.assertTrue(kq['that'], kq)
            self.assertEqual(kq['nguon'], 'Trực tiếp')
            self.assertTrue(1 <= len(kq['ban']) <= 6, kq)           # bàn nào có trên máy chủ mới hiện, tối đa sáu chỗ
            self.assertNotIn('Bàn A', kq['ban'])                    # tên bàn là tên thật, không còn tên mẫu của bản mô phỏng
            self.assertGreaterEqual(kq['phong'], 1)                 # phòng ban của máy chủ có ô trên sân khấu
            self.assertEqual((kq['tc'], kq['gon']), (False, 0))     # trang đứng riêng: nhãn hiện đủ như trước, không có dạng gọn
        kq = chay([], '?nhung=1&vo=tc&giam=1')                      # nhúng trong khung mới của trang máy chủ: lớp tc, bàn và phòng ban ở dạng gọn. Chạy ở chế độ giảm hiệu ứng (chỉ vẽ khi có thay đổi) để máy CI không có card đồ hoạ kịp chạy xong
        self.assertEqual([x for x in kq['loi'] if 'WebGL' not in x], [])
        self.assertTrue(kq['tc'], kq)
        if not kq['tinh']:
            self.assertGreaterEqual(kq['gon'], 1, kq)
            # hai ngữ cảnh trên cùng một cảnh: Sơ đồ văn phòng đổi góc máy quay, không dựng cảnh mới; trang không hiện sân khấu thì vòng lặp nghỉ hẳn, bật lại thì chạy tiếp
            self.assertEqual((kq['ngu'], kq['lop_sodo'], kq['ngu2']), ('sodo', True, 'tq'), kq)
            self.assertEqual(kq['dung'], [0, 0, True], kq)             # trong lúc tạm dừng: vòng lặp không chạy lượt nào, không vẽ khung hình nào
            self.assertEqual(kq['chay'], [False, True], kq)             # bật lại: đúng một nhịp vẽ được hẹn
            self.assertNotEqual(kq['mq'], kq['mq2'], kq)                # hai ngữ cảnh, hai góc máy quay toàn cảnh

    def test_trang_dang_nhap_may_host(self):
        """Trang đăng nhập của trang điều hành: hiện đúng bước theo tình trạng mật khẩu, không lỗi JavaScript,
        bắt lỗi gõ lại ngay trên trang (không gửi gì đi), đếm ngược và khoá nút khi máy chủ đang khoá đăng nhập."""
        with open(os.path.join(HERE, 'dang-nhap.html'), encoding='utf-8') as f:
            goc = f.read()
        chen = ("<script>(function(){var loi=[];"
                "addEventListener('error',function(e){if(e instanceof ErrorEvent)loi.push('JS: '+e.message);else if(e.target&&(e.target.src||e.target.href))loi.push('TAI: '+(e.target.src||e.target.href))},true);"
                "addEventListener('unhandledrejection',function(e){loi.push('PROMISE: '+(e.reason&&e.reason.message||e.reason))});"
                "addEventListener('load',function(){setTimeout(function(){var $=function(i){return document.getElementById(i)},"
                "r={tieu:$('tieu').textContent,dat:!$('f-dat').hidden,vao:!$('f-vao').hidden,da:!$('da').hidden,khoa:$('vao-nut').disabled,org:$('org').textContent};"
                "if(r.dat){$('dat-mk').value='abcdefgh1';$('dat-mk2').value='abcdefgh2';$('f-dat').requestSubmit()}"
                "r.bao=$('loi').hidden?'':$('loi').textContent;r.loi=loi;var p=document.createElement('pre');p.id='__ket-qua';p.textContent=JSON.stringify(r);document.body.appendChild(p)},1500)})})();</script>")
        tep = os.path.join(self.tam, 'dang-nhap.html')
        with open(tep, 'w', encoding='utf-8', newline='\n') as f:
            f.write(goc.replace('<head>', '<head>' + chen, 1))
        srv.STATIC['/dang-nhap-kiem'] = (tep, 'text/html; charset=utf-8')
        self.addCleanup(srv.STATIC.pop, '/dang-nhap-kiem', None)

        def don():
            for p in (mc.dang_nhap.TRANG_KHOA, mc.dang_nhap.MAY_KHOA):
                if os.path.exists(p):
                    os.remove(p)
            mc.dang_nhap.DN.update(sai=0, den=0.0, huy={})
        don()
        self.addCleanup(don)

        def xem():
            ra, loi_tr = self.chay(BASE + '/dang-nhap-kiem', ['--window-size=1280,800', '--dump-dom'], 5000)
            if b'<html' not in ra[:2000].lower():
                self.skipTest('trình duyệt không in được trang: ' + loi_tr.strip()[-300:])
            m = re.search(rb'<pre id="__ket-qua">(.*?)</pre>', ra, re.S)
            self.assertTrue(m, 'trang đăng nhập không chạy tới cuối đoạn kiểm tra')
            kq = json.loads(_html.unescape(m.group(1).decode('utf-8')))
            self.assertEqual([x for x in kq['loi'] if not (x.startswith('TAI: ') and not x[5:].startswith(BASE))], [])   # phông chữ từ mạng ngoài bị chặn
            return kq
        kq = xem()
        self.assertEqual((kq['tieu'], kq['dat'], kq['vao'], kq['da'], kq['org']), ('Đặt mật khẩu cho trang điều hành', True, False, False, srv.TEN_CONG_TY))
        self.assertEqual(kq['bao'], 'Hai lần gõ mật khẩu mới không giống nhau.')
        self.assertFalse(os.path.exists(mc.dang_nhap.TRANG_KHOA))              # gõ lại sai thì trang không gửi gì đi
        self.assertEqual(post('/api/dat-mat-khau', {'moi': 'mat khau thu 1', 'nhap_lai': 'mat khau thu 1'})[0], 200)
        mc.dang_nhap.DN['den'] = time.time() + 120
        kq = xem()
        self.assertEqual((kq['tieu'], kq['dat'], kq['vao'], kq['da'], kq['khoa']), ('Đăng nhập trang điều hành', False, True, False, True))
        self.assertRegex(kq['bao'], r'^Sai mật khẩu quá nhiều lần\. Thử lại sau \d+ giây\.$')

    def test_trang_dieu_hanh_co_van_phong_3d(self):
        kq = self.mo(self.dieu_hanh(), 'dieu-hanh-3d', co_3d=True)
        self.assertEqual(kq['san3d'], kq['co3d'], kq)               # có WebGL thì khung 3D báo sẵn sàng; không thì khung đã gỡ, không treo lơ lửng
        if not kq['san3d']:
            return
        # Tổng quan và Sơ đồ văn phòng dùng chung một khung 3D: đổi trang thì khung được dời sang trang kia chứ không tạo khung mới, không tải lại
        self.assertEqual((kq['sk_khung'], kq['sk_cung']), (1, True), kq['sk'])
        noi = {the: o for the, o, _, _ in kq['sk']}
        self.assertEqual(noi['tq'], 'tq', kq['sk'])
        self.assertEqual(noi['sodo'], 'sodo' if kq['sk_doi'] else 'tq', kq['sk'])       # trình duyệt chưa có moveBefore: khung ở yên Tổng quan, Sơ đồ dùng sân khấu ảnh
        for the, o, ngu, ngung in kq['sk']:
            if ngu is None:
                continue                                            # sân khấu chưa dựng xong lúc bấm thẻ này
            if the == 'tq' or (the == 'sodo' and kq['sk_doi']):
                self.assertEqual((ngu, ngung), (the, False), kq['sk'])      # đúng ngữ cảnh của trang, đang vẽ
            else:
                self.assertTrue(ngung, kq['sk'])                    # trang không có sân khấu: tạm dừng vẽ

    # ---------- Bàn Việc trên máy nhân viên ----------
    def ban_viec(self, quyen):
        """Một Bàn Việc chạy ngay trong tiến trình kiểm thử. Thư mục làm việc mang hộp thư mẫu (việc, xin tài liệu, góp ý, tiền ngân hàng),
        giấy tờ đã nhận, file đã gửi, sổ sách. quyen None: chưa ai đăng nhập; còn lại: đã đăng nhập bằng tài khoản có các quyền đó."""
        kho = tempfile.mkdtemp(dir=self.tam)
        nha = os.path.join(kho, 'Nhan-vien', 'NhanvienD')
        shutil.copytree(MAU, os.path.join(nha, '_hop-thu'), copy_function=shutil.copyfile, ignore=shutil.ignore_patterns('cap-nhat'))
        hom_nay = time.strftime('%Y-%m-%d')
        for rel in ('Tai-lieu-nhan/Hop-dong-mua-ban-Nguyen-Van-A.docx', 'Tai-lieu-nhan/Bien-ban-giao-hang-0457.pdf', 'Gui-len/Phieu-can-0457.pdf',
                    'Ke-toan/%s/So-quy-thang-11.xlsx' % hom_nay, 'Ke-toan/Cong-no-thang-11.xlsx'):
            viet(os.path.join(nha, *rel.split('/')), 'x' * 3000)
        ma_xoa = time.strftime('%Y%m%d-%H%M%S') + '-0d0d'        # một file vừa xoá: mục File đã xoá có việc để bày
        viet(os.path.join(nha, '_hop-thu', 'da-xoa', ma_xoa + '.json'), json.dumps({'v': 1, 'ma': ma_xoa, 'luc': int(time.time()) - 120, 'so': 1,
             'ds': [{'duong': 'Bao-gia/Bao gia sat vun thang 11.xlsx', 'ten': 'Bao gia sat vun thang 11.xlsx', 'kb': 21}]}, ensure_ascii=False))
        chung = os.path.join(kho, 'Chung', 'Claude')
        shutil.copytree(os.path.join(HERE, 'quy-trinh', 'so-quy'), os.path.join(chung, 'ky-nang', 'so-quy'))
        cu = dict(giao_dien.S)
        self.addCleanup(lambda: (giao_dien.S.clear(), giao_dien.S.update(cu)))
        giao_dien.S.update(thu_muc=nha, chung=chung, tac_nhan=[{'ten': 'claude-1', 'vai': '', 'nguon': 'claude'}, {'ten': 'claude-2', 'vai': 'doi-chieu', 'nguon': 'claude'}],
                           luong=[], ten='NhanvienD', ban_moi=False, bat_dau=time.time())
        so = {}
        for i, (ma, thay) in enumerate(AG_MAU):
            ag_mc.sua(so, ma, thay, 'Binh', time.time() - 3600 + i)
        ag_mc.sua(so, 'xa-vinh-hau', {'gui': True}, 'Binh', time.time() - 20 * 86400)
        viet(os.path.join(nha, '_hop-thu', 'an-giang-tt.json'), json.dumps({'v': 1, 'duoc': True, 'sua': True, 'tt': ag_mc.gon(so), 'ls': so['ls'], 'da': [], 'luc': int(time.time()),
                                                                           'pl': ag_mc.phan_loai(so, time.time()), 'dx': ag_mc.de_xuat(so, time.time())}, ensure_ascii=False))
        vp = giao_dien.van_phong_trong()
        vp.pop('_tuoi', None)
        viet(os.path.join(chung, 'trang-thai.json'), json.dumps(vp, ensure_ascii=False))     # bản trạng thái máy chủ ghi vào thư mục Chung
        for duong in ('/', '/cu'):                                   # B34: bàn văn phòng chỉ tới trang cũ khi tự bấm (/cu); bàn kế toán vào thẳng ở /
            self.addCleanup(giao_dien.TEP.__setitem__, duong, giao_dien.TEP[duong])
            giao_dien.TEP[duong] = (self.trang, 'text/html; charset=utf-8')
        if quyen is not None:
            tai_khoan.doi(kho, 'NhanvienD', time.time(), quyen=quyen)              # cùng lần cấp: mật khẩu riêng trong hộp thư mẫu vẫn dùng được
            ma, loi = khoa.dang_nhap(nha, MK_RIENG)
            self.assertEqual(loi, '')
            cu_phien = giao_dien.H._ma_phien
            giao_dien.H._ma_phien = lambda h: ma                         # trình duyệt không mang được cookie: coi mọi yêu cầu là của phiên này
            self.addCleanup(setattr, giao_dien.H, '_ma_phien', cu_phien)
        sv = giao_dien.Sv(('127.0.0.1', 0), giao_dien.H)
        threading.Thread(target=sv.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (sv.shutdown(), sv.server_close()))
        return 'http://127.0.0.1:%d/' % sv.server_address[1]

    def test_ban_viec_chua_dang_nhap(self):
        kq = self.mo(self.ban_viec(None), 'ban-viec-khoa')         # tài khoản trong hộp thư mẫu là bàn kế toán: màn khoá trang cũ (B34 ngoại lệ)
        self.assertEqual((kq['tram'], kq['khoa'], kq['cap_nhat']), (True, True, False))

    def test_ban_viec_tai_khoan_van_phong(self):
        kq = self.mo(self.ban_viec([]) + 'cu', 'ban-viec-van-phong')   # B34: trang đầu của bàn văn phòng là trang mới; trang cũ là nút người dùng tự bấm
        the = [t[0] for t in kq['the']]
        self.assertEqual((kq['tram'], kq['khoa']), (True, False))
        self.assertFalse(kq['hq'])                                 # áo trụ sở chỉ dành cho trang máy chủ, Bàn Việc cũ giữ bố cục của nó
        self.assertTrue(kq['tuy_chon'])                            # nút đổi nền nằm trong nút tuỳ chọn ở đầu trang
        self.assertTrue({'giay', 'tv', 'may', 'sodo'} <= set(the) and 'kq' not in the, the)        # bàn văn phòng không có đường tới việc của bàn kế toán
        self.assertGreaterEqual(kq['xoa'], 1)                                                     # mục File đã xoá bày file vừa xoá, có nút Lấy lại

    def test_ban_viec_ban_60_trang_moi_cho_ban_duoc_bat(self):
        """Bàn được máy chủ bật giao diện mới: trang riêng ban-viec.html, dựng từ sổ hồ sơ và phần drive trong ban-nay.json. Máy không có 3D vẫn dùng được."""
        import ho_so
        url = self.ban_viec([])
        nha, now = giao_dien.S['thu_muc'], int(time.time())
        drive = {'tep': [{'ma': 'A' * 14, 'ten': 'HD_KhachA_PL01_2026-11-16.docx', 'ngan': 'cho', 'duong': '2_ChoDuyet/HD_KhachA_PL01_2026-11-16.docx', 'tu': now - 4 * 86400}],
                 'nhac': [{'ma': 'A' * 14, 'loai': 'cho', 'cau': 'HD_KhachA_PL01_2026-11-16.docx chờ duyệt đã 4 ngày.'}],
                 'ke': [{'ma': 'E' * 14, 'ten': 'HD_KhachA_2026-11-06.docx', 'nhom': 'HopDong', 'tu': now - 14 * 86400}]}
        viet(os.path.join(nha, '_hop-thu', 'ban-nay.json'), json.dumps({'v': 1, 'ten': 'NhanvienD', 'luc': now, 'drive': drive, 'giao_dien': 'moi'}))
        ma = ho_so.mo(nha, 'Hợp đồng khách A', 'duyet', now - 86400)
        for m in ('A', 'E'):
            ho_so.gan(nha, ma, m * 14, drive, now - 3600)
        with open(os.path.join(HERE, 'ban-viec.html'), encoding='utf-8') as f:
            goc = f.read()
        trang = os.path.join(self.tam, 'ban-viec-thu.html')
        with open(trang, 'w', encoding='utf-8', newline='\n') as f:
            f.write(goc.replace('<head>', '<head>' + CHEN, 1))
        cu = giao_dien.TEP['/moi']
        giao_dien.TEP['/moi'] = (trang, 'text/html; charset=utf-8')
        self.addCleanup(giao_dien.TEP.__setitem__, '/moi', cu)
        ra, loi_tr = self.chay(url, ['--disable-3d-apis', '--window-size=1366,768', '--dump-dom'], 9000)
        if b'<html' not in ra[:2000].lower():
            self.skipTest('trình duyệt không in được trang: ' + loi_tr.strip()[-300:])
        dom = ra.decode('utf-8', 'replace')
        m = re.search(r'<pre id="__ket-qua">(.*?)</pre>', dom, re.S)
        self.assertTrue(m, 'trang mới không chạy tới cuối đoạn kiểm tra')
        loi = [x for x in json.loads(_html.unescape(m.group(1)))['loi'] if not (x.startswith('TAI: ') and not x[5:].startswith(url.rstrip('/'))) and 'Error creating WebGL context' not in x]
        self.assertEqual(loi, [])
        self.assertNotRegex(dom, r'<a href="/cu">Tìm tài liệu')                                 # tìm trong kho công ty nằm ngay trên trang mới, không sang giao diện cũ
        self.assertNotIn('href="/cu"', re.search(r'<div id="them".*?</div>', dom, re.S).group(0))   # mục Thêm không còn đường nào về giao diện cũ
        for can in ('<button data-man="gui">Gửi file lên máy chủ</button>', '<button data-man="xoa">File đã xoá</button>', '<button data-man="may">Máy này</button>', 'id="m-kho"', '<button data-man="kho">Tìm tài liệu trong kho công ty</button>', 'id="m-ho"', 'class="holo"', 'Hợp đồng khách A', 'HD_KhachA_PL01_2026-11-16.docx', 'Bản duyệt gần nhất', '1 việc cần xử lý', 'Trợ lý'):
            self.assertIn(can, dom)
        self.assertNotIn('hiệu lực)', dom)                                                        # thẻ bản đã duyệt chỉ ghi ngày

    def test_ban_viec_tai_khoan_ke_toan(self):
        kq = self.mo(self.ban_viec(['ke-toan']), 'ban-viec-ke-toan')
        the = [t[0] for t in kq['the']]
        self.assertEqual((kq['tram'], kq['khoa']), (True, False))
        self.assertTrue({'giay', 'kq', 'may', 'sodo'} <= set(the) and 'tv' not in the, the)      # thẻ Giấy tờ của bàn kế toán là Sổ sách
