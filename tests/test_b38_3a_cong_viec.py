# -*- coding: utf-8 -*-
"""B38-3 nhóm A: bốn màn Giao việc, Cần để ý, Tài liệu (kèm sổ lấy), AI tài liệu của app Host mới (van-phong/src/host-moi/man).
Mở /host-moi trong trình duyệt không cửa sổ với máy chủ giả (tests/mau-host/cv-gia-may-chu.js thay fetch), đi qua từng màn bằng địa chỉ #/man/<ten>,
bấm như người dùng và đối chiếu lệnh gửi đi với lệnh trang cũ gửi (cùng khuôn /api/act, /api/ask, /api/tai-lieu). Không lỗi JavaScript, vỏ không báo lỗi."""
import html as _html
import re

from khung import *  # noqa: F401,F403
import test_giao_dien as gd

MAN = os.path.join(HERE, 'src', 'host-moi', 'man')

KIEM = r"""<script>(function(){var loi=[];addEventListener('error',function(e){if(e instanceof ErrorEvent)loi.push('JS: '+e.message)},true);
addEventListener('unhandledrejection',function(e){loi.push('HUA: '+(e.reason&&e.reason.message||e.reason))});
var ce=console.error;console.error=function(){loi.push('CONSOLE: '+[].map.call(arguments,String).join(' '));return ce.apply(console,arguments)};
var ngu=function(ms){return new Promise(function(r){setTimeout(r,ms)})},$=function(s){return document.querySelector(s)},$$=function(s){return [].slice.call(document.querySelectorAll(s))},
 bao=function(e,ten){e.dispatchEvent(new Event(ten,{bubbles:true}))},chu=function(s){var e=$(s);return e?e.textContent:null},
 di=async function(h){location.hash=h;await ngu(500)};
addEventListener('load',async function(){var kq={};try{await ngu(800);
 /* ---- Giao việc ---- */
 await di('#/man/giao-viec');
 await ngu(400);kq.gv={tieu:chu('#hm-man-t'),so:$$('.cv-cot-viec .cv-so-lon').map(function(e){return e.textContent}),phieu:$$('.cv-phieu').length,them:chu('.cv-them'),bang:!!$('.cv-hien table'),kh:!!$('[data-ok="k1"]')};
 $('input[name=gv-kieu][value=giao]').click();$('#gv-ai').value='NhanvienE';$('#gv-vai').value='ke-toan';$('#gv-in').value='Gửi bảng giá cho khách A';$('form.cv-giao').requestSubmit();await ngu(300);
 $('#gv-in').value='Gửi hợp đồng cho khách B';var cE=function(){$('#gv-in').dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',ctrlKey:true,bubbles:true}))};cE();cE();await ngu(300);
 kq.gv.xss=[!!document.querySelector('.hm-man img'),!!window.__xss,chu('.cv-phieu.cho .cv-tt')];
 $('input[name=gv-kieu][value=kh]').click();$('#gv-in').value='ngắn';$('form.cv-giao').requestSubmit();kq.gv.loi=$('.cv-giao .cv-loi').hidden?'':chu('.cv-giao .cv-loi');
 $('#gv-in').value='Lập kế hoạch thu mua phế liệu tháng 12 cho kho B';$('form.cv-giao').requestSubmit();await ngu(300);kq.gv.khMoi=!!$('.cv-kh-mot.dang-lap');
 $('input[name=gv-kieu][value=hoi]').click();$('#gv-in').value='Sao lưu đêm qua thế nào?';
 bao($('#gv-in'),'input');$('#gv-in').dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',ctrlKey:true,bubbles:true}));await ngu(300);kq.gv.tra=chu('.cv-tra');
 var sel=$('select[data-kh="k1"][data-so="2"]');sel.value='Hoa';bao(sel,'change');var bo=$('input[data-kh="k1"][data-bo="1"]');bo.checked=true;bao(bo,'change');
 $('[data-ok="k1"]').click();await ngu(300);
 var d=$('.cv-lai');d.open=true;await ngu(50);
 $('#gv-in').focus();window.__S.tasks[0].updated+=1;await ngu(2600);kq.gv.giuCho=[document.activeElement.id,$('.cv-lai').open];d=$('.cv-lai');var ta=d.querySelector('textarea');ta.value='Thiếu xe số 3, làm lại giúp';bao(ta,'input');d.querySelector('[data-lai-gui]').click();await ngu(300);
 kq.gv.bao=chu('.cv-bao');$('[data-drop="k1"]').click();await ngu(300);$('.cv-them').click();await ngu(100);kq.gv.phieu2=$$('.cv-phieu').length;
 /* ---- Cần để ý ---- */
 await di('#/man/can-de-y');
 kq.cd={dem:chu('#cd-dem'),mot:$$('.cv-watch-mot').length,nhe:chu('.cv-watch-them summary'),nut:$$('.cv-watch-mot button').map(function(b){return b.textContent})};
 var dn=$('.cv-watch-them details');dn.open=true;await ngu(4500);kq.cd.giuNhe=[dn.isConnected,dn.open];
 var o=$('[data-nhap="may-moi-1"]');o.value='Tuấn';bao(o,'input');$('.cv-watch-mot.cao button').click();await ngu(300);
 $$('.cv-watch-mot button').filter(function(b){return b.textContent==='Xem bàn NhanvienD'})[0].click();await ngu(300);kq.cd.ban=location.hash;
 await di('#/man/can-de-y');$$('.cv-watch-mot button').filter(function(b){return b.textContent==='Xem kế hoạch'})[0].click();await ngu(400);
 kq.cd.kh=[location.hash,$('input[name=gv-kieu]:checked').value];
 /* ---- Tài liệu ---- */
 await di('#/man/tai-lieu');
 kq.tl={dem:chu('#tl-dem'),chot:chu('.cv-tai-lieu > .cv-giai'),chips:$$('[data-loai]').map(function(b){return b.textContent}),ds:chu('.cv-tl-ds'),sl:$('#sl').open};
 $('[data-loai="Hợp đồng"]').click();await ngu(300);kq.tl.ket=$$('.cv-tl-mot').length;kq.tl.nhan=$('[data-loai="Hợp đồng"]').getAttribute('aria-pressed');
 $('[data-mo="7"]:not([data-tm])').click();await ngu(200);$('[data-sua="7"]').click();await ngu(50);
 $('#tl-sl-7').value='Báo giá';$('#tl-st-7').value='Báo giá - An Phát - 12/2026';$('[data-luu="7"]').click();await ngu(300);
 $('#tl-q').value='An Phát';$('form.cv-tim').requestSubmit();await ngu(300);
 await di('#/');await di('#/man/tai-lieu/so-lay');
 kq.tl.sl2=$('#sl').open;kq.tl.dong=$$('#sl tbody tr').length;$('#sl-ban').value='NhanvienD';bao($('#sl-ban'),'input');await ngu(50);kq.tl.dongNhanvienD=$$('#sl tbody tr').length;
 $('#sl-ten').value='hop dong';bao($('#sl-ten'),'input');await ngu(50);kq.tl.dongTen=$$('#sl tbody tr').length;
 /* ---- AI tài liệu ---- */
 await di('#/man/ai-tai-lieu');await ngu(300);
 kq.ai={tt:chu('#ai-tt'),ds:$$('#ai-ds [data-chon]').length,ss:$('#ai-ss').disabled,hoi:$('#ai-hoi').disabled};
 ['f1','f2'].forEach(function(f){var c=$('[data-chon="'+f+'"]');c.checked=true;bao(c,'change')});kq.ai.ss2=[$('#ai-ss').disabled,chu('#ai-ss')];
 $('#ai-q').value='Giá mới nhất?';$('#ai-f').requestSubmit();await ngu(400);kq.ai.kq=[chu('#ai-kq pre'),!!$('.cv-ai-the.ok'),!!$('.cv-ai-nguon .cv-dan')];
 $('#ai-ss').click();await ngu(400);$('[data-kieu="bao_gia"]').click();await ngu(400);
 $('#ai-ds [data-ls="f1"]').click();await ngu(400);kq.ai.ls=[chu('#ai-ls-t'),$$('#ai-ls-ds > li').length];
 $('#ai-dc').click();await ngu(400);kq.ai.dc=[$$('.cv-ai-dong li.tru').length,$$('.cv-ai-dong li.cong').length];
 $('[data-lay="1"]').click();await ngu(300);$('[data-mokp]').click();await ngu(300);
 $('#ai-mat').checked=true;bao($('#ai-mat'),'change');kq.ai.mat=$$('#ai-ds [data-chon]').length;
 /* ---- bảng lệnh ---- */
 await di('#/');$('#hm-tim').click();await ngu(100);kq.pal=chu('#hm-lenh-ds');$('#hm-lenh').close();
}catch(e){loi.push('KIEM: '+e.message+' '+(e.stack||'').split('\n')[1])}
kq.lenh=window.__lenh;kq.hm_loi=$('#hm-loi').hidden?'':chu('#hm-loi');kq.loi=loi;
var p=document.createElement('pre');p.id='__ket-qua';p.textContent=JSON.stringify(kq);document.body.appendChild(p)})})();</script>"""


def trang_kiem(tam, kiem=KIEM):
    """host-moi.html chèn máy chủ giả và đoạn kiểm ngay sau meta charset; trả đường dẫn trang."""
    with open(os.path.join(HERE, 'host-moi.html'), encoding='utf-8') as f:
        goc = f.read()
    with open(os.path.join(GOC, 'tests', 'mau-host', 'cv-gia-may-chu.js'), encoding='utf-8') as f:
        gia = f.read()
    p = os.path.join(tam, 'host-moi-kiem.html')
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(goc.replace('<meta charset="utf-8">', '<meta charset="utf-8"><script>' + gia + '</script>' + kiem, 1))
    return p


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class CongViecHostMoi(unittest.TestCase):
    chay = gd.GiaoDien.chay

    @classmethod
    def setUpClass(cls):
        cls.tam = tempfile.mkdtemp(dir=TMP)
        cu = srv.STATIC['/host-moi']
        srv.STATIC['/host-moi'] = (trang_kiem(cls.tam), 'text/html; charset=utf-8')
        try:
            ra, loi_tr = cls.chay(cls, BASE + '/host-moi', ['--disable-3d-apis', '--window-size=1280,900', '--dump-dom'], 32000)
        finally:
            srv.STATIC['/host-moi'] = cu
        m = re.search(rb'<pre id="__ket-qua">(.*?)</pre>', ra, re.S)
        cls.kq = json.loads(_html.unescape(m.group(1).decode('utf-8'))) if m else None
        cls.loi_tr = loi_tr

    def setUp(self):
        if self.kq is None:
            self.skipTest('trình duyệt không chạy tới cuối đoạn kiểm tra: ' + self.loi_tr.strip()[-300:])

    def lenh(self, **loc):
        return [x for x in self.kq['lenh'] if all(x.get(k) == v for k, v in loc.items())]

    def test_khong_loi(self):
        self.assertEqual(self.kq['loi'], [], self.kq)
        self.assertEqual(self.kq['hm_loi'], '')                                   # vỏ không bắt được lỗi nào của bốn màn

    def test_giao_viec(self):
        gv = self.kq['gv']
        self.assertEqual(gv['tieu'], 'Giao việc')
        self.assertEqual(gv['so'], ['1', '1', '5'])                              # chờ nhận, đang làm, đã xong: số thật từ /api/state
        self.assertEqual((gv['phieu'], gv['phieu2']), (6, 7))                    # việc xong hiện 4, "Xem thêm" mở hết
        self.assertEqual(gv['them'], 'Xem thêm 1 việc đã xong')
        self.assertTrue(gv['bang'] and gv['kh'])
        self.assertEqual(self.lenh(do='assign')[0], {'do': 'assign', 'staff': 'NhanvienE', 'text': 'Gửi bảng giá cho khách A', 'can': 'ke-toan'})
        self.assertEqual(len(self.lenh(do='assign', text='Gửi hợp đồng cho khách B')), 1)      # Ctrl Enter hai lần liền: chỉ một phiếu
        self.assertEqual(gv['xss'], [False, False, 'Soạn báo giá 20 tấn sắt vụn <img src=x onerror="window.__xss=1">'])   # chữ máy chủ chỉ là chữ
        self.assertEqual(gv['giuCho'], ['gv-in', True])                          # vẽ lại đường việc không kéo con trỏ vào ô góp ý đang mở
        self.assertEqual(len(self.lenh(do='plan')), 1)
        self.assertTrue(gv['khMoi'])                                             # kế hoạch vừa gửi hiện ngay dạng "Đầu não đang lập"
        self.assertEqual(self.lenh(do='plan_drop'), [{'do': 'plan_drop', 'id': 'k1'}])
        self.assertIn('ít nhất 15 ký tự', gv['loi'])                              # mục tiêu quá ngắn: báo, không gửi
        self.assertEqual(self.lenh(cong='ask'), [{'cong': 'ask', 'q': 'Sao lưu đêm qua thế nào?', 'che_do': 'he-thong'}])   # Ctrl Enter gửi
        self.assertIn('đồng bộ xong', gv['tra'])
        ok = self.lenh(do='plan_ok')
        self.assertEqual(len(ok), 1)
        self.assertEqual(sorted(ok[0]['buoc'], key=lambda b: b['so']), [{'so': 1, 'nguoi': '', 'bo': True}, {'so': 2, 'nguoi': 'Hoa', 'bo': False}])
        self.assertEqual(self.lenh(do='task_lai'), [{'do': 'task_lai', 'staff': 'Hoa', 'id': 't3', 'gop_y': 'Thiếu xe số 3, làm lại giúp'}])
        self.assertEqual(gv['bao'], 'Máy chủ đã nhận lệnh.')                    # kết quả lệnh hiện ở dòng trạng thái của màn

    def test_can_de_y(self):
        cd = self.kq['cd']
        self.assertEqual(cd['dem'], '1 cần làm ngay')
        self.assertEqual(cd['mot'], 4)
        self.assertEqual(cd['nhe'], '1 ghi chú khác')
        self.assertEqual(cd['giuNhe'], [True, True])                             # mở ghi chú nhẹ: không dựng lại cả danh sách mỗi lượt hỏi máy chủ
        self.assertEqual(cd['nut'], ['Nhận máy', 'Xem kế hoạch', 'Xem bàn NhanvienD'])
        self.assertEqual(self.lenh(do='pair_ok'), [{'do': 'pair_ok', 'id': 'm1', 'ten': 'Tuấn'}])     # ô nhập đi kèm lệnh máy chủ soạn sẵn
        self.assertEqual(cd['ban'], '#/man/ban-lam-viec/NhanvienD')
        self.assertEqual(cd['kh'], ['#/man/giao-viec/kh', 'kh'])

    def test_tai_lieu(self):
        tl = self.kq['tl']
        self.assertTrue(tl['dem'].startswith('12 tài liệu trong sổ. Đang đặt tên và xếp mục 10/12 tệp, còn khoảng 4 phút'), tl)
        self.assertIn('Chốt ngày 02/12', tl['chot'])
        self.assertEqual(tl['chips'], ['Hợp đồng5', 'Báo giá5', 'Chưa đặt tên2'])
        self.assertIn('Gõ tên khách', tl['ds'])                                   # chưa tìm, chưa chọn loại: không gọi máy chủ
        self.assertFalse(tl['sl'])
        self.assertEqual((tl['ket'], tl['nhan']), (1, 'true'))
        self.assertEqual(self.lenh(do='doc_tim')[0], {'do': 'doc_tim', 'q': '', 'loai': 'Hợp đồng'})
        self.assertIn({'do': 'doc_tim', 'q': 'An Phát', 'loai': 'Hợp đồng'}, self.lenh(do='doc_tim'))
        self.assertEqual(self.lenh(do='doc_mo'), [{'do': 'doc_mo', 'id': 7, 'thu_muc': 0}])
        self.assertEqual(self.lenh(do='doc_sua'), [{'do': 'doc_sua', 'id': 7, 'loai': 'Báo giá', 'ten': 'Báo giá - An Phát - 12/2026'}])
        self.assertTrue(tl['sl2'])                                                # #/man/tai-lieu/so-lay mở sẵn sổ lấy
        self.assertEqual((tl['dong'], tl['dongNhanvienD'], tl['dongTen']), (3, 2, 1))  # lọc theo bàn rồi theo tên (không cần dấu)

    def test_ai_tai_lieu(self):
        ai = self.kq['ai']
        self.assertIn('Đã đăng nhập quản trị', ai['tt'])
        self.assertEqual((ai['ds'], ai['ss'], ai['hoi']), (3, True, False))
        self.assertEqual(ai['ss2'], [False, 'So sánh 2 tài liệu đã chọn'])
        self.assertEqual(ai['kq'], ['Báo giá mới nhất là 9.200 đồng/kg [A1].', True, True])
        viec = [x['viec'] for x in self.lenh(cong='tai-lieu')]
        self.assertEqual(viec, ['trang_thai', 'danh_muc', 'hoi', 'so_sanh', 'phan_tich', 'lich_su', 'doi_chieu', 'lay_ban'])
        self.assertEqual(self.lenh(viec='so_sanh')[0]['fid'], ['f1', 'f2'])
        self.assertEqual(self.lenh(viec='phan_tich')[0]['kieu'], 'bao_gia')
        self.assertEqual({k: self.lenh(viec='doi_chieu')[0][k] for k in ('fid', 'a', 'b')}, {'fid': 'f1', 'a': 1, 'b': 2})
        self.assertEqual(ai['ls'], ['Báo giá Minh Long', 2])
        self.assertEqual(ai['dc'], [1, 1])
        self.assertEqual(self.lenh(do='open'), [{'do': 'open', 'target': 'khoi-phuc'}])
        self.assertEqual(ai['mat'], 1)

    def test_bang_lenh(self):
        for x in ('Giao việc', 'Cần để ý', 'Tài liệu', 'AI tài liệu', 'Xem ai lấy tài liệu nào', 'Giao việc qua quản lý', 'Hỏi hệ thống', 'Hỏi tài liệu Drive'):
            self.assertIn(x, self.kq['pal'])


class CongViecHostMoiMa(unittest.TestCase):
    """Không cần trình duyệt: bốn màn chỉ gọi máy chủ qua HM.api, không dựng HTML từ chuỗi, có trong trang dựng sẵn; api.goi chỉ mở hai cổng."""

    def test_chi_qua_api(self):
        for ten in ('_cv-chung.js', 'giao-viec.js', 'can-de-y.js', 'tai-lieu.js', 'ai-tai-lieu.js'):
            with open(os.path.join(MAN, ten), encoding='utf-8') as f:
                ma = f.read()
            for cam in ('fetch(', 'XMLHttpRequest', 'innerHTML', 'insertAdjacentHTML', 'localStorage', 'setInterval(', 'eval('):
                self.assertNotIn(cam, ma, ten)
        with open(os.path.join(HERE, 'src', 'host-moi', 'api.js'), encoding='utf-8') as f:
            api = f.read()
        self.assertIn("if(url!=='/api/ask'&&url!=='/api/tai-lieu')return{error:", api)
        self.assertIn("if(HM.moPhong&&HM.moPhong.bat)return{error:'Bản mô phỏng", api)          # bản mô phỏng không hỏi Claude trên máy chủ

    def test_du_lenh_bang_ke(self):
        """Lệnh của nhóm A trong bảng kê B38-0 (tests/mau-host/bang-ke-host.tsv) đều có ở bốn màn mới."""
        ma = ''
        for ten in ('giao-viec.js', 'can-de-y.js', 'tai-lieu.js', 'ai-tai-lieu.js'):
            with open(os.path.join(MAN, ten), encoding='utf-8') as f:
                ma += f.read()
        for x in ('assign', 'plan', 'task_lai', 'plan_ok', 'plan_drop', 'doc_tim', 'doc_mo', 'doc_sua'):
            self.assertIn("do:'%s'" % x, ma)
        for x in ('trang_thai', 'danh_muc', 'lich_su', 'lay_ban', 'doi_chieu', 'hoi', 'so_sanh', 'phan_tich'):
            self.assertIn("viec:'%s'" % x, ma)
        for x in ("'/api/ask'", "'/api/tai-lieu'", "target:'bao-cao'", "target:'khoi-phuc'"):
            self.assertIn(x, ma)

    def test_trong_trang(self):
        with open(os.path.join(HERE, 'host-moi.html'), encoding='utf-8') as f:
            trang = f.read()
        for x in ("ten:'giao-viec'", "ten:'can-de-y'", "ten:'tai-lieu'", "ten:'ai-tai-lieu'", '.cv-man{'):
            self.assertIn(x, trang)
        self.assertLess(trang.index('const CV=window.HM_CV={}'), trang.index("ten:'ai-tai-lieu'"))   # phần chung ghép trước bốn màn
        with open(os.path.join(MAN, 'cong-viec.css'), encoding='utf-8') as f:
            self.assertIn('prefers-reduced-motion:reduce', f.read())


if __name__ == '__main__':
    unittest.main()
