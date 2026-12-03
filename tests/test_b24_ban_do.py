# -*- coding: utf-8 -*-
"""B24-DNA (T202, T215): DNA chung và bản đồ của một bàn, màn chính của Bàn Việc (plan.md mục "B24-DNA" và "B24-DNA lượt 2"; lệnh anh Cường
03/12/2026 04:46, 05:03, 06:21, 07:17).

- Trang dựng ghép dna.css (B38) trước kieu.css, rồi kiểu của từng màn (man/*.css).
- Bản đồ: tâm là trợ lý của bàn, mỗi nút một nhóm việc, mỗi tia một việc hay tệp THẬT của nhóm (số trên nút là tổng thật, tia = min(tổng, 24)), thẻ nhóm mang tên việc thật,
  Nhật ký việc mới nhất ở trên. Rê chuột vào nút thì nhóm đó sáng, thẻ khác mờ; bấm nút thì phóng to, Esc lùi ra.
- Một vòng requestAnimationFrame; dừng khi tab ẩn; đồng hồ giả bước lớn (không phụ thuộc tốc độ máy): bỏ 3 giây đầu, chỉ đo khi tab hiện và có
  tiêu điểm, trung vị 5 mẫu một giây dưới 30 khung/giây thì hạ một bậc (bớt hạt, thôi trôi), lần nữa thì đứng yên và dừng vòng (B24-UX3); giảm chuyển động thì không chạy vòng (chỉ vẽ một khung khi dữ liệu đổi). Canvas 2D nên không WebGL vẫn vẽ.
- Chụp khung hình nhiều thời điểm vào C:\\Orca\\_tam\\gui\\b24-anim-*.png và màn M02, M06 vào b24-dna-*.png khi có thư mục đó (máy host).

Hợp đồng trang: [data-o="ban-do"] là khối bản đồ; BV.banDo.tt() trả {nhom: [{ma, ten, so, tia, x, y}], chay, ha, giam, xin, khung, focus, zoom,
loi}; x, y là toạ độ khung nhìn của nút; xin là số lần vòng xin khung; BV.banDo.dung(), BV.banDo.chay() dừng, chạy lại vòng;
BV.banDo.veKhung(t) vẽ một khung lúc t (mili giây). Thẻ nhóm: [data-bd-nhom="<ma>"], lớp sang (đang chọn) hay mo (mờ).
"""
import base64
import json
import math

from khung import *  # noqa: F401,F403
import khung as K
from test_b24_man_khung import kiem, cho, cho_khi, CHO, HIEN, chu, hien, man_gia, MAN_THIEU
from test_b24_man_hang_ngay import dat, goi

GUI = r'C:\Orca\_tam\gui'
# HO, HG của MAU (test_b24_man_hang_ngay) cộng gui, nhan, viec dưới đây. Số việc thật của từng nhóm:
# ho: 2 hồ sơ; drive: 5 tệp khác mã (f1 f2 f3 trong HS-0001, f9 f8 rời); gui: 2 tệp đã gửi (lượt 3: tệp chờ gửi ở chip, không cộng vào nút); nhan: 1; viec: 1 việc chờ;
# duyet: 1 bản trên kệ + 1 bản duyệt trong hồ sơ.
SUA = ("t.ho_so=HO;t.hop_gui=HG;t.gui=[{ten:'PhieuCan_PC0456.pdf',kb:20,luc:N-900},{ten:'HoaDon_0457.pdf',kb:30,luc:N-1200}];t.so_gui=2;"
       "t.nhan=[{ten:'HopDong_Mau.docx',kb:40,luc:N-120}];t.so_nhan=1;"
       "t.viec={cho:{so:1,ds:[{ten:'Soạn báo giá khách D',luc:N-300}]},lam:{so:0,ds:[]},xong:{so:0,ds:[]}}")
# bàn văn phòng (bộ du-man là bàn kế toán): nút 'viec' là Việc được giao, đếm việc được giao; bàn kế toán đếm sổ (W-197, test_viec_cua_ban_mot_nguon)
VAN_PHONG = ";t.khoa=Object.assign({},t.khoa,{quyen:[]})"
SO = {'ho': 2, 'drive': 5, 'gui': 2, 'nhan': 1, 'viec': 1, 'duyet': 2}
TRAN = 24


def setUpModule():
    getattr(K, 'bat_dau_b24', lambda: None)()


# Ca chế độ giảm chuyển động của màn chính dùng chung một trình duyệt (review B24-DNA 2 NÊN SỬA 1: phần B24 sát trần CI); mỗi ca vẫn có máy chủ
# thử riêng (cổng mới, trang tải lại từ đầu), cỡ màn, chuột và danh sách lỗi đặt lại trước khi tải.
_CHUNG = {}


def tearDownModule():
    td = _CHUNG.pop('giam', None)
    if td:
        td.dong()


def trinh_duyet_giam(tc):
    td = _CHUNG.get('giam')
    if td is None or td.tt.poll() is not None:
        td = _CHUNG['giam'] = K.TrinhDuyet('giam', '1366x768')
    td.doi_co('1366x768')
    td.gui('Input.dispatchMouseEvent', type='mouseMoved', x=0, y=0)
    del td.loi[:]

    def roi():          # rời trang trước khi máy chủ thử của ca đóng, để lời hỏi dở của trang cũ không thành lỗi của ca sau
        try:
            td.gui('Page.navigate', cho='Page.loadEventFired', url='about:blank')
        except Exception:
            _CHUNG.pop('giam', None)
            td.dong()
    tc.addCleanup(roi)
    return td


# Đồng hồ giả từ lúc tải trang (review B24-DNA PHẢI SỬA 3): mỗi khung thật đẩy đồng hồ trang thêm 16 ms, performance.now đọc đồng hồ đó.
# Máy nhanh hay chậm, bản đồ đều thấy 60 khung/giây; thời gian (tự lần lượt, phóng, đếm số) chỉ đi khi bài tua.
DONG_HO = """(function(){var raf=window.requestAnimationFrame.bind(window),n=performance.now.bind(performance),cu=-1,d=window.__dh={t:n(),thuc:n};
  performance.now=function(){return d.t};
  window.requestAnimationFrame=function(f){return raf(function(ts){if(ts!==cu){cu=ts;d.t+=16}f(d.t)})}})()"""
TUA = """(function(ms){var d=window.__dh;BV.banDo.dung();for(var e=d.t+ms;d.t<e;){d.t+=16;BV.banDo.veKhung(d.t)}BV.banDo.chay();return BV.banDo.tt()})(%d)"""
# Chạy vòng vẽ đồng bộ với bước giả: buoc là biểu thức JS theo tt (giờ giả) và t0 (lúc bắt đầu).
GIA = """(function(n){var q=null,t0=1e6,tt=t0,now=performance.now,raf=window.requestAnimationFrame;BV.banDo.dung();
  window.requestAnimationFrame=function(f){q=f;return 1};performance.now=function(){return tt};
  try{BV.banDo.chay();for(var i=0;q&&i<n;i++){var f=q;q=null;tt+=(%s);f(tt)}}finally{window.requestAnimationFrame=raf;performance.now=now}
  var r=BV.banDo.tt();r.con=!!q;return r})(%d)"""


DA_VE = "window.BV&&BV.banDo&&BV.banDo.tt().khung>=1"     # bản đồ đã vẽ ít nhất một khung


def da_goi(api, n=1):
    """Biểu thức JS: trang đã gọi cổng giả api ít nhất n lần (window.__goi của test_b24_man_hang_ngay.dat)."""
    return "(window.__goi||[]).filter(function(x){return x.d===%s}).length>=%d" % (json.dumps(api), n)


def tua(t, ms):
    """Tua đồng hồ giả ms mili giây, vẽ từng khung 16 ms (không ngủ thật), rồi cho vòng chạy lại."""
    t.tinh(TUA % ms)
    cho(t, 0)


def tt(t):
    return t.tinh("BV.banDo.tt()")


def toi_ban_do(t):
    # trang không cuộn mượt: cuộn xong ngay; chờ tới khi bản đồ ở đầu khung nhìn (hay trang hết chỗ cuộn) rồi hai khung cho bản đồ vẽ lại
    t.tinh("document.querySelector('[data-o=\"ban-do\"]').scrollIntoView({block:'start'})")
    cho_khi(t, "Math.abs(document.querySelector('[data-o=\"ban-do\"]').getBoundingClientRect().top)<1||"
               "scrollY+innerHeight>=document.documentElement.scrollHeight-1", 1000)


def chup(t, ten):
    """Ảnh khung nhìn vào C:\\Orca\\_tam\\gui (chỉ máy host có thư mục này; CI bỏ qua)."""
    if os.environ.get('KIEM_CHUP') != '1' or not os.path.isdir(GUI):     # chỉ chụp khi được bảo, kẻo lượt nào cũng ghi ra ngoài repo
        return
    d = t.gui('Page.captureScreenshot', format='png')['data']
    with open(os.path.join(GUI, ten), 'wb') as f:
        f.write(base64.b64decode(d))


class B24BanDoTinh(unittest.TestCase):

    def test_dna_ghep_truoc_kieu_ban_viec(self):
        with open(os.path.join(HERE, 'ban-viec.html'), encoding='utf-8') as f:
            html = f.read()
        i, j = html.find('--dna-nen:'), html.find('.khung{')
        self.assertTrue(i > 0 and j > i, 'ban-viec.html phải có dna.css trước kieu.css')
        k = html.find('[data-o="ban-do"]', html.find('<style>'))
        self.assertTrue(j < k < html.find('</style>'), 'kiểu của màn (man/ban-do.css) ghép sau kieu.css')
        self.assertIn('data-o="ban-do"', html)


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
class B24BanDo(unittest.TestCase):

    def mo(self, che_do, dang_nhap=True, dong_ho=False):
        self.assertTrue(K.trinh_duyet(), 'CI thiếu Chrome hay Edge: bài trình duyệt B24 HỎNG, chỉ bỏ qua khi KIEM_GIAO_DIEN=0')
        url = K.ban_viec_thu(self, bo='du-man', dang_nhap=dang_nhap)
        if che_do == 'giam' and not dong_ho:
            td = trinh_duyet_giam(self)
        else:
            td = K.TrinhDuyet(che_do, '1366x768')
            self.addCleanup(td.dong)
        if che_do == 'thuong':          # Windows tắt hiệu ứng (hay vào qua Remote Desktop) thì trình duyệt báo giảm chuyển động: ghim theo chế độ của ca
            td.gui('Emulation.setEmulatedMedia', features=[{'name': 'prefers-reduced-motion', 'value': 'no-preference'}])
        if dong_ho:
            td.gui('Page.addScriptToEvaluateOnNewDocument', source=DONG_HO)
        td.den(url)                     # lượt 2: bản đồ của bàn là màn chính
        cho_khi(td, DA_VE, 2000)
        return td

    def test_ban_do_viec_that_chuyen_dong_tu_ha(self):
        t = self.mo('thuong', dong_ho=True)
        chup(t, 'b24-dna-m06-hom-nay.png')
        dat(t, SUA + VAN_PHONG)
        toi_ban_do(t)
        tua(t, 800)                                          # số trong thẻ đếm xong (0,6 giây) rồi mới đọc, mới chụp
        r = tt(t)
        kiem(r['loi'] == '', 'bản đồ báo lỗi: %r' % r['loi'])
        so = {g['ma']: g['so'] for g in r['nhom'] if not g['ma'].startswith('man-')}   # man-*: nút màn khai bằng BV.khai (An Giang, Duyệt...)
        kiem(so == SO, 'số việc thật của từng nhóm: %r, cần %r' % (so, SO))
        kiem(all(g['tia'] == min(g['so'], TRAN) for g in r['nhom']), 'mỗi tia một việc thật (trần %d): %r' % (TRAN, r['nhom']))
        kiem(r['chay'] and not r['giam'] and not r['ha'], 'đang thấy bản đồ mà vòng vẽ không chạy: %r' % r)
        the = t.tinh("(function(){var o={};[].forEach.call(document.querySelectorAll('[data-bd-nhom]'),function(e){o[e.dataset.bdNhom]=e.innerText});return o})()")
        kiem('Hợp đồng khách A' in the.get('ho', '') and 'Soạn báo giá khách D' in the.get('viec', ''), 'thẻ nhóm phải mang tên việc thật: %r' % the)
        nk = t.tinh("[].map.call(document.querySelectorAll('[data-o=\"bd-nk\"] tr'),function(e){return e.innerText.replace(/\\s+/g,' ')})")
        kiem(len(nk) >= 4 and 'HopDong_Mau.docx' in nk[0] and any('BaoCao_Tuan47.xlsx' in x for x in nk), 'Nhật ký việc: mới nhất ở trên: %r' % nk)
        kiem('Bàn Việc' in nk[0] and any('Trợ lý' in x and 'Soạn báo giá khách D' in x for x in nk), 'Nhật ký có cột người làm và việc được giao: %r' % nk)
        # 38g mục 5: dải Đầu vào, chip sáng khi nguồn hoạt động (mẫu có Drive và hộp thư Gửi lên)
        vao = t.tinh("(function(){var o={};[].forEach.call(document.querySelectorAll('[data-vao]'),function(e){o[e.dataset.vao]=e.className+'|'+e.innerText});return o})()")
        kiem(len(vao) == 5 and 'bat' in vao['gui'].split('|')[0] and '2 chờ gửi' in vao['gui'], 'dải Đầu vào: %r' % vao)
        # 38g mục 6: cây hồ sơ, hồ sơ rồi file gắn vào
        cay = t.tinh("[].map.call(document.querySelectorAll('[data-o=\"bd-cay\"] li'),function(e){return e.className+'|'+e.textContent})")
        kiem(sum(1 for x in cay if x.startswith('cay-ho|')) == 2 and any('HD_KhachA_PL01' in x for x in cay), 'cây hồ sơ của bàn: %r' % cay)
        # 38g mục 2, 7: đám mây vài trăm hạt (máy ≤ 2 nhân ít hơn); nút trôi chậm theo thời gian
        kiem(r['hat'] >= 60, 'đám mây hạt quá thưa: %r' % r['hat'])
        p0 = [(g['x'], g['y']) for g in r['nhom']]
        chup(t, 'b24-dna-m06-ban-do.png')
        chup(t, 'b24-anim-01-dau.png')
        for i, ms in ((2, 1000), (3, 1000), (4, 3400)):     # trôi chậm và tự lần lượt nhóm khi không ai chạm (5 giây một nhóm), theo đồng hồ giả
            tua(t, ms)
            chup(t, 'b24-anim-%02d-%s.png' % (i, 'troi' if i < 4 else 'tu-lan-luot'))
        r = tt(t)
        kiem(r['focus'] >= 0, 'không ai chạm mà không tự chọn nhóm: %r' % r['focus'])
        kiem(r['nhe'] or [(g['x'], g['y']) for g in r['nhom']] != p0, 'nút phải trôi chậm: %r' % p0)
        # rê chuột vào nút thứ ba: nút đó được chọn, thẻ của nó sáng, thẻ khác mờ
        g = tt(t)['nhom'][2]
        t.gui('Input.dispatchMouseEvent', type='mouseMoved', x=g['x'], y=g['y'])
        cho(t, 50)
        r = tt(t)
        lop = t.tinh("(function(){var o={};[].forEach.call(document.querySelectorAll('[data-bd-nhom]'),function(e){o[e.dataset.bdNhom]=e.className});return o})()")
        kiem(r['focus'] == 2 and 'sang' in lop[g['ma']] and all('mo' in v.split() for k, v in lop.items() if k != g['ma']),
             'rê chuột: nhóm sáng, nhóm khác mờ: %r %r' % (r['focus'], lop))
        tua(t, 600)
        chup(t, 'b24-anim-05-ro-chuot.png')
        g = tt(t)['nhom'][2]
        t.gui('Input.dispatchMouseEvent', type='mousePressed', x=g['x'], y=g['y'], button='left', clickCount=1)
        t.gui('Input.dispatchMouseEvent', type='mouseReleased', x=g['x'], y=g['y'], button='left', clickCount=1)
        tua(t, 300)
        kiem(0.05 < tt(t)['zoom'] < 1 and t.tinh("location.hash") != '#man=gui', 'bấm nút: đang phóng tới nhóm thì chưa đổi màn: %r' % tt(t)['zoom'])
        chup(t, 'b24-anim-06-phong-to.png')
        tua(t, 500)
        kiem(tt(t)['zoom'] > 0.95 and t.tinh("location.hash") == '#man=gui', 'phóng xong mà không mở màn của nhóm: %r %r' % (tt(t)['zoom'], t.tinh("location.hash")))
        t.phim('Escape')                                     # Esc ở màn khác: về bản đồ, bản đồ thu từ nhóm ra toàn cảnh
        cho(t, 100)
        kiem(t.tinh("location.hash") == '#man=hom-nay', 'Esc ở màn khác không về bản đồ: %r' % t.tinh("location.hash"))
        toi_ban_do(t)
        tua(t, 800)
        kiem(tt(t)['zoom'] < 0.05, 'về Hôm nay mà bản đồ chưa lùi ra toàn cảnh: %r' % tt(t)['zoom'])
        toi_ban_do(t)
        # thời gian vẽ một khung (in ra để so máy; trần rộng vì CI vẽ bằng phần mềm); đo bằng đồng hồ thật của trình duyệt
        ms = t.tinh("(function(){var n=window.__dh.thuc,a=n();for(var i=0;i<60;i++)BV.banDo.veKhung(20000+i*16);return (n()-a)/60})()")
        print('\nBản đồ bàn: %.2f ms một khung' % ms, file=sys.stderr)
        kiem(ms < 25, 'một khung vẽ quá lâu: %.1f ms' % ms)
        # tab ẩn: vòng thôi xin khung; hiện lại thì chạy tiếp
        t.tinh("Object.defineProperty(document,'hidden',{configurable:true,get:function(){return true}});document.dispatchEvent(new Event('visibilitychange'))")
        r = tt(t)
        x0 = r['xin']
        kiem(not r['chay'], 'tab ẩn mà vòng vẫn chạy: %r' % r)
        cho(t, 100)
        kiem(tt(t)['xin'] <= x0, 'tab ẩn mà vòng vẫn xin khung: %r' % tt(t))
        t.tinh("delete document.hidden;document.dispatchEvent(new Event('visibilitychange'))")
        kiem(tt(t)['chay'], 'tab hiện lại mà vòng không chạy')
        # đồng hồ giả, bước lớn: 60 khung/giây không hạ; 20 khung/giây quá 2 giây thì tự hạ và dừng vòng
        r = t.tinh(GIA % ('16', 400))
        kiem(not r['ha'] and r['con'], '60 khung/giây mà bản đồ tự hạ: %r' % r)
        # giật lúc mới chạy (3 giây đầu 20 khung/giây) không hạ cả phiên: chỉ đo sau 3 giây khởi động
        r = t.tinh(GIA % ('tt-t0<3000?50:16', 400))
        kiem(not r['ha'] and r['con'], 'giật 3 giây đầu mà bản đồ tự hạ: %r' % r)
        # B24-UX3, đo như máy chủ (B38-5): một giây giật giữa chừng không hạ (trung vị 5 mẫu một giây); cửa sổ không có tiêu điểm thì không đo;
        # chậm kéo dài thì hạ từng bậc: bậc 1 bớt hạt, thôi trôi, vòng vẫn chạy; thêm 5 giây chậm nữa mới đứng yên (bậc 2)
        r = t.tinh(GIA % ('tt-t0>5000&&tt-t0<6000?100:16', 600))
        kiem(r['cap'] == 0 and not r['ha'] and r['con'], 'một giây giật mà bản đồ tự hạ: %r' % r)
        r = t.tinh("(function(){document.hasFocus=function(){return false};try{return %s}finally{delete document.hasFocus}})()" % (GIA % ('50', 400)))
        kiem(r['cap'] == 0 and r['con'], 'cửa sổ không có tiêu điểm (máy đang lo việc khác) mà vẫn đo và hạ: %r' % r)
        r = t.tinh(GIA % ('50', 230))
        kiem(r['cap'] == 1 and not r['ha'] and r['con'] and r['hat'] < 100, '20 khung/giây 5 giây: phải hạ một bậc (bớt hạt), vòng vẫn chạy: %r' % r)
        r = t.tinh(GIA % ('50', 400))
        kiem(r['cap'] == 2 and r['ha'] and not r['con'] and not r['chay'], 'chậm thêm 5 giây mà bản đồ không đứng yên, không dừng vòng: %r' % r)
        kiem(not t.tinh("document.querySelector('[data-o=\"bd-loi\"]').hidden===false"), 'hạ cấp không phải lỗi: không được báo trong khối: %r' % r)
        chup(t, 'b24-anim-07-may-yeu.png')
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_so_that_khi_api_cat_danh_sach(self):
        """Review B24-DNA PHẢI SỬA 1: Trạm chỉ gửi đoạn đầu danh sách (gui[:5], nhan[:12], cho[:20], viec.*.ds); số trên nút và thẻ là tổng thật."""
        t = self.mo('giam')
        dat(t, SUA + VAN_PHONG + ";t.so_gui=30;t.so_nhan=20;t.hop_gui.so_cho=9;t.viec.cho.so=7;t.viec.xong.so=3")
        r = tt(t)
        so = {g['ma']: g['so'] for g in r['nhom']}
        # lượt 3, một nguồn số (BV.so): gửi = đã gửi lên (so_gui), việc = còn mở (chờ + đang làm, không tính đã xong); chờ gửi ở chip
        kiem(so['gui'] == 30 and so['nhan'] == 20 and so['viec'] == 7, 'số trên nút phải là tổng thật (so_gui, so_nhan, viec.*.so): %r' % so)
        b = t.tinh("(function(){var o={};[].forEach.call(document.querySelectorAll('[data-bd-nhom] .bd-dau b'),function(e){o[e.closest('[data-bd-nhom]').dataset.bdNhom]=e.textContent});return o})()")
        kiem(b['gui'] == '30' and b['nhan'] == '20', 'số trên thẻ nhóm phải là tổng thật: %r' % b)
        kiem(all(g['tia'] == min(g['so'], TRAN) for g in r['nhom']), 'số tia = min(tổng thật, trần): %r' % r['nhom'])
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_nhat_ky_theo_trang_thai_that(self):
        """Review B24-DNA PHẢI SỬA 2: trạng thái dòng nhật ký theo tt thật (da-nhan là xong; cho-nhan hay rỗng là chờ; đã rút thì bỏ dòng)."""
        t = self.mo('giam')
        dat(t, SUA + ";t.gui[0].tt='da-nhan';t.gui[1].tt='cho-nhan';"
                     "t.hop_gui.da_gui=t.hop_gui.da_gui.concat([{ten:'DaNhan_01.pdf',luc:N-30,tt:'da-nhan'},{ten:'Rut_Roi.pdf',luc:N-20,tt:'da-rut'}])")
        nk = t.tinh("[].map.call(document.querySelectorAll('[data-o=\"bd-nk\"] tr'),function(e){return e.innerText.replace(/\\s+/g,' ').trim()})")
        dong = lambda ten: [x for x in nk if ten in x]
        kiem(len(dong('PhieuCan_PC0456.pdf')) == 1 and dong('PhieuCan_PC0456.pdf')[0].endswith('xong'), 'máy chủ đã ký nhận (da-nhan) thì xong: %r' % nk)
        kiem(len(dong('HoaDon_0457.pdf')) == 1 and dong('HoaDon_0457.pdf')[0].endswith('chờ'), 'máy chủ chưa ký nhận (cho-nhan) thì chờ: %r' % nk)
        kiem(len(dong('DaNhan_01.pdf')) == 1 and dong('DaNhan_01.pdf')[0].endswith('xong'), 'dòng da_gui đã nhận thì xong: %r' % nk)
        kiem(not dong('Rut_Roi.pdf'), 'file đã rút lại không hiện là đã gửi: %r' % nk)
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_chip_drive_theo_quy_tac_thanh_ben(self):
        """Review delta D1: chip Google Drive theo đúng quy tắc của thanh bên (ui.js): có lo_drive thì sáng chỉ khi tt là san-sang;
        không có lo_drive mới xét co_drive ("máy chủ đã gửi")."""
        t = self.mo('giam')
        chip = "(function(){var e=document.querySelector('[data-vao=\"drive\"]');return [e.classList.contains('bat'),e.querySelector('small').textContent]})()"
        for sua, bat, chu in (("t.lo_drive={tt:'chua-thay',buoc:'chua-thay'}", False, 'chưa thấy thư mục bàn'),
                              ("t.lo_drive={tt:'dang',buoc:'chua-du-ngan'}", False, 'thư mục bàn chưa đủ ngăn'),
                              ("t.lo_drive={tt:'san-sang',buoc:'san-sang'}", True, 'sẵn sàng'),
                              ("delete t.lo_drive", True, 'máy chủ đã gửi')):
            dat(t, SUA + ';' + sua)
            r = t.tinh(chip)
            kiem(r == [bat, chu], 'chip Drive khi %s: %r, cần %r' % (sua, r, [bat, chu]))
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_giam_chuyen_dong_khong_chay_vong(self):
        t = self.mo('giam')
        dat(t, SUA)
        toi_ban_do(t)
        time.sleep(0.5)
        r = tt(t)
        kiem(r['giam'] and not r['chay'] and r['xin'] == 0 and r['khung'] >= 1, 'giảm chuyển động: vẽ một khung, không vòng vẽ: %r' % r)
        g = r['nhom'][1]
        t.gui('Input.dispatchMouseEvent', type='mouseMoved', x=g['x'], y=g['y'])
        cho(t, 100)
        r2 = tt(t)
        kiem(r2['focus'] == 1 and r2['xin'] == 0 and r2['khung'] > r['khung'], 'giảm chuyển động: rê chuột vẽ lại một khung, không vòng: %r' % r2)
        chup(t, 'b24-anim-08-giam-chuyen-dong.png')
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_khong_webgl_ban_do_van_ve_va_man_khoa(self):
        t = self.mo('khong-webgl')
        dat(t, SUA)
        toi_ban_do(t)
        r = tt(t)
        kiem(r['khung'] >= 1 and r['loi'] == '' and len([g for g in r['nhom'] if not g['ma'].startswith('man-')]) == 6, 'không WebGL mà bản đồ không vẽ: %r' % r)
        self.assertEqual([x for x in t.loi if 'WebGL' not in x], [], 'lỗi JavaScript')
        if os.environ.get('KIEM_CHUP') != '1' or not os.path.isdir(GUI):     # màn khoá M02 chỉ để chụp ảnh (KIEM_CHUP=1 trên máy host)
            return
        k = self.mo('thuong', dang_nhap=False)
        kiem(k.tinh("!!document.querySelector('[data-man=\"khoa\"]:not([hidden])')"), 'chưa đăng nhập phải ở màn khoá')
        chup(k, 'b24-dna-m02-khoa.png')


# ---------------- B24-DNA lượt 2 (T215): bỏ thanh bên, bản đồ của bàn là màn chính ----------------
# Mục của thanh bên cũ và màn của nó (than.html trước lượt 2): bàn văn phòng, bàn kế toán, An Giang. Mọi mục phải có đường tới qua thẻ nhóm
# trên bản đồ, menu Mọi màn hay bảng lệnh Ctrl K (ô tìm), theo đúng quyền như cũ.
CU_CHUNG = {'Hôm nay': 'hom-nay', 'Giấy tờ của tôi': 'ho-so', 'Để file ở đâu': 'de-file', 'Tài liệu đã duyệt': 'kho', 'Gửi file lên máy chủ': 'gui',
            'File đã xoá': 'xoa', 'Máy này': 'may-nay', 'Trợ lý': 'tro-ly', 'Trợ giúp': 'gap-chuyen', 'Sơ đồ văn phòng': 'van-phong'}
CU_VAN_PHONG = dict(CU_CHUNG, **{'Việc được giao': 'viec-giao'})
CU_KE_TOAN = dict(CU_CHUNG, **{'Sổ sách': 'so-sach', 'Việc của bàn': 'so-sach'})
# tên và màn của mọi đường tới: thẻ nhóm trên bản đồ, mục menu Mọi màn, dòng bảng lệnh (Ctrl K, ô trống)
DUONG = """(function(){var o={},them=function(e,ten,man){if(e&&e.closest('[hidden]'))return;ten=(ten||'').replace(/\\s+/g,' ').trim();if(ten&&man)(o[ten]=o[ten]||[]).push(man)};
  [].forEach.call(document.querySelectorAll('[data-o="ban-do"] [data-bd-nhom] a.bd-the'),function(a){them(a,a.querySelector('.bd-dau').firstChild.textContent,(a.getAttribute('href')||'').replace('#man=',''))});
  [].forEach.call(document.querySelectorAll('[data-o="moi-man"] a[href^="#man="]'),function(a){if(!a.hidden)them(null,a.firstChild.textContent,a.getAttribute('href').replace('#man=',''))});
  var i=document.querySelector('[data-o="o-tim"]');i.value='';document.dispatchEvent(new KeyboardEvent('keydown',{key:'k',ctrlKey:true,bubbles:true,cancelable:true}));
  [].forEach.call(document.querySelectorAll('#bv-kq-tim [role=option][data-den]'),function(l){them(null,l.querySelector('b').textContent,l.dataset.den)});
  i.blur();return o})()"""
PHIM = "document.dispatchEvent(new KeyboardEvent('keydown',Object.assign(%s,{bubbles:true,cancelable:true})))"


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
class B24BanDoManChinh(unittest.TestCase):

    def mo(self, che_do, hash='', sua=None):
        self.assertTrue(K.trinh_duyet(), 'CI thiếu Chrome hay Edge: bài trình duyệt B24 HỎNG, chỉ bỏ qua khi KIEM_GIAO_DIEN=0')
        url = K.ban_viec_thu(self, bo='du-man')
        if che_do == 'giam':
            td = trinh_duyet_giam(self)
        else:
            td = K.TrinhDuyet(che_do, '1366x768')
            self.addCleanup(td.dong)
        if che_do == 'thuong':
            td.gui('Emulation.setEmulatedMedia', features=[{'name': 'prefers-reduced-motion', 'value': 'no-preference'}])
        td.den(url + hash)
        cho_khi(td, DA_VE, 2000)
        if sua is not None:
            dat(td, sua)
        return td

    def test_man_chinh_danh_sach_cot_loi_di(self):
        """Anh chốt bố cục theo review UX (03/12): cột lối đi bên trái luôn thấy (năm mục chính, nhóm Ít dùng), Hôm nay là danh sách: Cần bạn làm
        ở trên, bản đồ của bàn là một cách xem nằm dưới (mục "Bản đồ của bàn" cuộn tới); một viên trạng thái trên thanh trên."""
        t = self.mo('giam', sua=SUA + VAN_PHONG + ";t.noi={tt:'noi'}")
        ben = t.tinh("""[].filter.call(document.querySelectorAll('[data-o="ben"] a,[data-o="ben"] h2'),function(a){return !a.hidden})
          .map(function(a){return a.firstChild.textContent.trim()})""")
        ben = [x for x in ben if x not in ('Duyệt tài liệu', 'An Giang')]     # hai mục theo quyền của bàn mẫu, nằm sau Việc
        kiem(ben[:5] == ['Hôm nay', 'Giấy tờ của tôi', 'Việc', 'Tài liệu đã duyệt', 'Trợ giúp'] and ben[5:] == ['Ít dùng', 'Bản đồ của bàn', 'Máy này', 'File đã xoá'],
             'cột lối đi: %r' % ben)
        kiem(hien(t, '[data-o="ben"]') and t.tinh("document.querySelector('[data-o=\"ben\"] a[aria-current=page]').dataset.den") == 'hom-nay', 'cột lối đi phải thấy, đánh dấu Hôm nay')
        kiem(not t.tinh("!!document.querySelector('[data-o=\"ben\"] [data-dem^=\"viec\"]')"), 'mục Việc ở cột lối đi không mang số (review UX lượt 2: khác chip việc cần xử lý)')
        r = t.tinh("""(function(c,b){var x=c.getBoundingClientRect(),y=b.getBoundingClientRect();return {can:x.top,bd:y.top,cao:innerHeight,
          truoc:!!(c.compareDocumentPosition(b)&Node.DOCUMENT_POSITION_FOLLOWING)}})(document.querySelector('[data-o="can-lam"]'),document.querySelector('[data-o="ban-do"]'))""")
        kiem(r['truoc'] and r['can'] < r['bd'] and r['can'] < r['cao'] - 200, 'Cần bạn làm phải ở trên, trước bản đồ, trong màn đầu: %r' % r)
        kiem(hien(t, '[data-o="ban-do"] canvas') and hien(t, '[data-o="bd-vao"]'), 'Hôm nay phải còn bản đồ của bàn và dải Đầu vào')
        kiem('Đã nối máy chủ' in (chu(t, 'tt-chu') or '') and t.tinh("document.querySelectorAll('header .vien-tt').length") == 1, 'một viên trạng thái: %r' % chu(t, 'tt-chu'))
        t.tinh("document.querySelector('[data-o=\"ben\"] a[data-den=\"ban-do\"]').click()")
        cho(t, 200)
        r = t.tinh("""[location.hash,(function(b){var r=b.getBoundingClientRect();return r.top>=-2&&r.top<innerHeight/2})(document.querySelector('[data-o="ban-do"]')),
          document.querySelector('[data-o="ben"] a[aria-current=page]').dataset.den,!document.querySelector('[data-man="hom-nay"]').hidden]""")
        kiem(r == ['#man=ban-do', True, 'ban-do', True], 'mục Bản đồ của bàn phải mở Hôm nay rồi cuộn tới bản đồ: %r' % r)
        kiem('Soạn báo giá khách D' in (chu(t, 'can-lam') or ''), 'Cần bạn làm thiếu việc được giao: %r' % chu(t, 'can-lam'))
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_moi_muc_thanh_ben_cu_co_duong_toi(self):
        t = self.mo('giam', sua=SUA)
        man_gia(t)                  # lượt 3 mục 8: màn chưa có trên nhánh thì chưa có nút; bài này xét đường tới các màn đó
        vp = "t.khoa=Object.assign({},t.khoa,{quyen:[]});t.an_giang={duoc:false}"      # bộ du-man là bàn kế toán có An Giang
        for sua, can, khong in ((vp, CU_VAN_PHONG, ('Sổ sách', 'Việc của bàn', 'An Giang')),
                                ("t.khoa=Object.assign({},t.khoa,{quyen:['ke-toan']});t.an_giang={duoc:false}", CU_KE_TOAN, ('Việc được giao', 'An Giang')),
                                (vp + ";t.an_giang={duoc:true}", dict(CU_VAN_PHONG, **{'An Giang': 'an-giang'}), ())):
            dat(t, SUA + ';' + sua)
            o = t.tinh(DUONG)
            thieu = {k: v for k, v in can.items() if v not in o.get(k, [])}
            kiem(not thieu, 'mục thanh bên cũ không còn đường tới (%s): %r trong %r' % (sua, thieu, o))
            kiem(not [k for k in khong if k in o], 'bàn không có quyền mà có đường tới (%s): %r' % (sua, [k for k in khong if k in o]))
        # Máy này mang dấu "!" khi máy có chuyện (W-198), ở menu Mọi màn
        dat(t, SUA + ";t.noi={tt:'mat'}")
        kiem(t.tinh("(function(a){return a&&a.textContent.indexOf('!')>=0})(document.querySelector('[data-o=\"moi-man\"] a[href=\"#man=may-nay\"]'))"), 'Máy này thiếu dấu !')
        # menu Mọi màn mở bằng nút, Esc đóng và trả tiêu điểm về nút
        t.tinh("document.querySelector('[data-o=\"nut-nguoi\"]').click()")
        kiem(t.tinh("document.querySelector('[data-o=\"bang-nguoi\"]').classList.contains('mo')") and t.tinh("document.activeElement.closest('[data-o=\"bang-nguoi\"]')!==null"),
             'bấm nút tài khoản mà menu không mở hay tiêu điểm không vào menu')
        t.phim('Escape')
        kiem(not t.tinh("document.querySelector('[data-o=\"bang-nguoi\"]').classList.contains('mo')") and t.tinh("document.activeElement.dataset.o") == 'nut-nguoi', 'Esc không đóng menu tài khoản')
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_khai_mot_dong_co_nut_va_lenh(self):
        t = self.mo('giam', sua=SUA)
        man_gia(t, ('thu-moi', 'thu-menu', 'thu-kt'))                  # lượt 3 mục 8: màn chưa có trên nhánh thì chưa có nút; bài này xét đường tới các màn đó
        t.tinh("BV.khai({man:'thu-moi',ten:'Màn thử',noi:'ban-do',dem:function(t){return {so:3,ds:['Một','Hai','Ba'],can:1}}});"
               "BV.khai({man:'thu-menu',ten:'Menu thử',noi:'menu'});BV.khai({man:'thu-kt',ten:'Chỉ kế toán',noi:'ban-do',chi:'ke-toan'});BV.ui.ve(BV.ui.s)")
        cho(t)
        g = [x for x in t.tinh("BV.banDo.tt().nhom") if x['ma'] == 'man-thu-moi']
        kiem(g and g[0]['so'] == 3 and g[0]['tia'] == 3, 'khai một dòng mà bản đồ không có nút: %r' % g)
        kiem(t.tinh("document.querySelector('[data-bd-nhom=\"man-thu-moi\"]').classList.contains('can')"), 'khu có việc chờ mà nút không sáng')
        o = t.tinh(DUONG)
        kiem(o.get('Màn thử') and 'thu-menu' in o.get('Menu thử', []) and 'thu-kt' in o.get('Chỉ kế toán', []), 'khai một dòng mà không có mục/lệnh: %r' % o)
        n = len(t.tinh("BV.banDo.tt().nhom"))
        dat(t, SUA + ";t.khoa=Object.assign({},t.khoa,{quyen:[]})")
        o = t.tinh(DUONG)
        kiem('Chỉ kế toán' not in o and len(t.tinh("BV.banDo.tt().nhom")) == n - 1, 'khu chỉ kế toán vẫn hiện ở bàn văn phòng: %r' % o)
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_ctrl_k_mo_man(self):
        t = self.mo('giam', sua=SUA)
        man_gia(t)                  # lượt 3 mục 8: màn chưa có trên nhánh thì chưa có nút; bài này xét đường tới các màn đó
        t.tinh("document.activeElement&&document.activeElement.blur&&document.activeElement.blur()")
        t.tinh(PHIM % "{key:'k',ctrlKey:true}")
        cho(t)
        kiem(hien(t, '#bv-kq-tim') and t.tinh("document.activeElement===document.querySelector('[data-o=\"o-tim\"]')"), 'Ctrl K không mở bảng lệnh')
        n = t.tinh("document.querySelectorAll('#bv-kq-tim [role=option][data-den]').length")
        kiem(n >= 10, 'Ctrl K, ô trống: phải liệt kê mọi màn: %r' % n)
        t.tinh("(function(i){i.value='may nay';i.dispatchEvent(new Event('input',{bubbles:true}))})(document.querySelector('[data-o=\"o-tim\"]'))")
        cho(t)
        ds = t.tinh("[].map.call(document.querySelectorAll('#bv-kq-tim [role=option]'),function(o){return (o.dataset.den||'')+'|'+o.textContent.replace(/\\s+/g,' ').trim()})")
        kiem(any(x.startswith('may-nay|Máy này') for x in ds) and 'Tìm “may nay” trong kho công ty' in ds[-1], 'gõ không dấu "may nay" mà không có màn Máy này: %r' % ds)
        i = [k for k, x in enumerate(ds) if x.startswith('may-nay|')][0]
        for _ in range(i + 1):
            t.phim('ArrowDown')
        t.phim('Enter')
        cho(t, 120)
        kiem(t.tinh("location.hash") == '#man=may-nay' and not hien(t, '#bv-kq-tim'), 'Enter không mở Máy này: %r' % t.tinh("location.hash"))
        t.tinh("document.activeElement.blur()")
        t.tinh(PHIM % "{key:'/'}")
        cho(t)
        kiem(hien(t, '#bv-kq-tim'), 'phím / không mở bảng lệnh')
        t.phim('Escape')
        cho(t)
        kiem(not hien(t, '#bv-kq-tim') and t.tinh("location.hash") == '#man=may-nay', 'Esc đóng bảng lệnh mà không đổi màn')
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_bam_nut_phong_vao_roi_mo_man(self):
        t = self.mo('thuong', sua=SUA)
        toi_ban_do(t)
        g = [x for x in tt(t)['nhom'] if x['ma'] == 'ho'][0]
        t.gui('Input.dispatchMouseEvent', type='mousePressed', x=g['x'], y=g['y'], button='left', clickCount=1)
        t.gui('Input.dispatchMouseEvent', type='mouseReleased', x=g['x'], y=g['y'], button='left', clickCount=1)
        cho_khi(t, "location.hash==='#man=ho-so'&&" + HIEN % json.dumps('[data-man="ho-so"]'), 4000)
        kiem(t.tinh("location.hash") == '#man=ho-so' and hien(t, '[data-man="ho-so"]'), 'bấm nút Hồ sơ mà không mở màn Hồ sơ: %r' % t.tinh("location.hash"))
        t.tinh("document.querySelector('a.hieu').click()")
        cho_khi(t, HIEN % json.dumps('[data-man="hom-nay"]') + "&&BV.banDo.tt().zoom<0.05", 4000)
        kiem(hien(t, '[data-man="hom-nay"]') and tt(t)['zoom'] < 0.05, 'về Hôm nay mà bản đồ chưa ở toàn cảnh: %r' % tt(t)['zoom'])
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_giam_bam_nut_mo_man_ngay(self):
        t = self.mo('giam', sua=SUA + ";t.khoa=Object.assign({},t.khoa,{quyen:[]})")
        man_gia(t)                  # lượt 3 mục 8: màn chưa có trên nhánh thì chưa có nút; bài này xét đường tới các màn đó
        toi_ban_do(t)
        g = [x for x in tt(t)['nhom'] if x['ma'] == 'viec'][0]
        t.gui('Input.dispatchMouseEvent', type='mousePressed', x=g['x'], y=g['y'], button='left', clickCount=1)
        t.gui('Input.dispatchMouseEvent', type='mouseReleased', x=g['x'], y=g['y'], button='left', clickCount=1)
        cho(t, 60)
        kiem(t.tinh("location.hash") == '#man=viec-giao', 'giảm chuyển động: bấm nút phải mở màn ngay: %r' % t.tinh("location.hash"))
        kiem(not tt(t)['chay'], 'giảm chuyển động mà vòng vẽ chạy')
        # bàn kế toán: nút việc mở Sổ sách, thẻ mang tên Việc của bàn
        t.tinh("location.hash='#man=hom-nay'")
        dat(t, SUA + ";t.khoa=Object.assign({},t.khoa,{quyen:['ke-toan']})")
        r = t.tinh("(function(a){return [a.getAttribute('href'),a.querySelector('.bd-dau').firstChild.textContent]})(document.querySelector('[data-bd-nhom=\"viec\"] a'))")
        kiem(r == ['#man=so-sach', 'Việc của bàn'], 'bàn kế toán: nút việc phải mở Sổ sách: %r' % r)
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_tha_file_vao_ban_do_la_gui(self):
        t = self.mo('giam', sua=None)
        dat(t, SUA + ";t.lo_drive=null", "{'/api/gui':{ok:true}}")
        t.tinh("""(function(){var d=new DataTransfer();d.items.add(new File(['abc'],'Phieu can 0460.pdf'));
          document.querySelector('[data-man="hom-nay"] [data-o="bd-san"]').dispatchEvent(new DragEvent('drop',{bubbles:true,cancelable:true,dataTransfer:d}))})()""")
        cho_khi(t, "location.hash==='#man=gui'&&" + da_goi('/api/gui'), 3000)
        g = goi(t, '/api/gui')
        kiem(t.tinh("location.hash") == '#man=gui' and len(g) == 1 and g[0]['h'].get('X-Ten') == 'Phieu%20can%200460.pdf', 'thả file vào bản đồ không gửi: %r %r' % (t.tinh("location.hash"), g))
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_ctrl_k_o_trong_mui_ten_enter(self):
        """Review B24-DNA 2, PHẢI SỬA 2: Ctrl K, ô trống (bảng lệnh liệt kê hành động và màn), mũi tên tới một màn rồi Enter là mở màn đó."""
        t = self.mo('giam', sua=SUA)
        man_gia(t)
        t.tinh(PHIM % "{key:'k',ctrlKey:true}")
        cho(t)
        ds = t.tinh("[].map.call(document.querySelectorAll('#bv-kq-tim [role=option]'),function(l){return l.dataset.den||''})")
        i = [k for k, m in enumerate(ds) if m and m != 'hom-nay'][0]
        for _ in range(i + 1):
            t.phim('ArrowDown')
        t.phim('Enter')
        cho(t, 100)
        kiem(t.tinh("location.hash") == '#man=' + ds[i], 'Ctrl K, ô trống, mũi tên %d lần, Enter phải mở %s: %r' % (i + 1, ds[i], t.tinh("location.hash")))
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_ke_toan_mo_viec_toi_dung_viec(self):
        """Review B24-DNA 2, PHẢI SỬA 3: ở bàn kế toán, nút "Mở việc" của một việc được giao trong "Cần bạn làm" mở màn có chính việc đó
        (Việc được giao), không phải Sổ sách (Việc của bàn ở Sổ sách là quy trình sổ kế toán, W-197)."""
        t = self.mo('giam', sua=SUA + ";t.khoa=Object.assign({},t.khoa,{quyen:['ke-toan']});t.viec={cho:{so:0,ds:[]},"
                    "lam:{so:1,ds:[{ten:'Viết biên bản kho XYZ',luc:N-100}]},xong:{so:0,ds:[]}}")
        nut = "[].filter.call(document.querySelectorAll('[data-o=\"ds-viec\"] .viec-giao a'),function(a){return a.textContent.indexOf('Mở việc')>=0})[0]"
        kiem(t.tinh("!!" + nut), 'không có nút Mở việc')
        t.tinh(nut + ".click()")
        cho(t, 100)
        h = t.tinh("location.hash")
        m = t.tinh("(function(s){return s&&!s.hidden?s.innerText:''})(document.querySelector('[data-man=\"'+location.hash.slice(5)+'\"]'))")
        kiem('Viết biên bản kho XYZ' in m, 'bàn kế toán: Mở việc tới %s mà màn đó không có việc này' % h)
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_chip_viec_cung_nguon_can_lam(self):
        """Review B24-DNA 2, PHẢI SỬA 4: chip cạnh lời chào đếm đúng các dòng của "Cần bạn làm" ngay dưới nó: danh sách có việc thì không được
        nói "Không có gì cần xử lý"; danh sách trống thì mới nói vậy. Dòng "Trợ lý của bàn" là trạng thái, không phải việc: không đếm (review delta
        B24-DNA 2, PHẢI SỬA 2), nên bàn rảnh có trợ lý đang chờ việc (như Trạm trả) vẫn thấy "Không có gì cần xử lý"."""
        CHIP = ("[document.querySelector('[data-o=\"vien-viec\"]').textContent,[].filter.call(document.querySelectorAll('[data-o=\"ds-viec\"]>li.viec:not(.rong)'),"
                "function(l){return !l.querySelector('.bieu[data-loai=\"tro-ly\"]')}).length,!!document.querySelector('[data-o=\"ds-viec\"] .bieu[data-loai=\"tro-ly\"]')]")
        t = self.mo('giam', sua=SUA)
        c, n, _ = t.tinh(CHIP)
        kiem(n > 0 and c == '%d việc cần xử lý' % n, 'Cần bạn làm có %d việc mà chip ghi %r' % (n, c))
        dat(t, SUA + ";t.ho_so=Object.assign({},HO,{ho:[],nhac:[],ke:[]});t.viec={cho:{so:0,ds:[]},lam:{so:0,ds:[]},xong:{so:0,ds:[]}};t.duyet=null;"
               "t.tac_nhan=[{ten:'claude-1',viec:'Đang chờ việc'}]")
        c, n, tl = t.tinh(CHIP)
        kiem(tl and n == 0 and c == 'Không có gì cần xử lý', 'bàn rảnh (trợ lý đang chờ: %r, %d việc) mà chip ghi %r' % (tl, n, c))
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_tha_file_khap_hom_nay_la_gui(self):
        """Review B24-DNA 2, PHẢI SỬA 1: ở Hôm nay thả file vào nút "Gửi file" (ghi "hoặc kéo thả"), cột "Cần bạn làm" hay thanh trên cũng là gửi,
        như thả vào bản đồ; không chỗ nào để trình duyệt tự mở file."""
        for chon in ('[data-o="hd-gui"]', '[data-o="can-lam"]', 'header.dau'):
            t = self.mo('giam', sua=None)
            dat(t, SUA + ";t.lo_drive=null", "{'/api/gui':{ok:true}}")
            r = t.tinh("""(function(c){var d=new DataTransfer();['a','b','c'].forEach(function(n){d.items.add(new File(['abc'],n+'.pdf'))});
              var o=new DragEvent('dragover',{bubbles:true,cancelable:true,dataTransfer:d});c.dispatchEvent(o);
              c.dispatchEvent(new DragEvent('drop',{bubbles:true,cancelable:true,dataTransfer:d}));return o.defaultPrevented})(document.querySelector(%s))""" % json.dumps(chon))
            cho_khi(t, "location.hash==='#man=gui'&&" + da_goi('/api/gui', 3), 3000)
            g = goi(t, '/api/gui')
            kiem(r and t.tinh("location.hash") == '#man=gui' and len(g) == 3, 'thả 3 file vào %s không gửi: %r %r %r' % (chon, r, t.tinh("location.hash"), len(g)))
            self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_keo_tha_that_vao_so_sach_van_gui(self):
        """Review delta B24-DNA 2, PHẢI SỬA 1 (W-255): kéo thả thật của trình duyệt (Input.dispatchDragEvent, có xét dropEffect) vào ô thả
        của Sổ sách vẫn gửi; nhánh chặn trình duyệt tự mở file của gui.js không được đè ô thả riêng của màn khác. Hôm nay vẫn gửi như cũ."""
        tep = os.path.join(tempfile.mkdtemp(dir=K.TMP), 'So-quy-thang-12.xlsx')
        with open(tep, 'wb') as f:
            f.write(b'x' * 100)
        t = self.mo('giam', sua=None)
        for man, o, api in (('so-sach', '[data-o="kt-tha"]', '/api/ke-toan/gui'), ('hom-nay', '[data-o="ban-do"]', '/api/gui')):
            dat(t, SUA + ";t.lo_drive=null", "{'%s':{ok:true}}" % api)
            t.tinh("location.hash='#man=%s'" % man)
            cho_khi(t, HIEN % json.dumps('[data-man="%s"] %s' % (man, o)), 2000)
            x, y = t.tinh("(function(e){e.scrollIntoView({block:'center'});var r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})"
                          "(document.querySelector('[data-man=\"%s\"] %s'))" % (man, o))
            d = {'items': [], 'files': [tep], 'dragOperationsMask': 1}
            for loai in ('dragEnter', 'dragOver', 'drop'):
                t.gui('Input.dispatchDragEvent', type=loai, x=x, y=y, data=d)
            cho_khi(t, da_goi(api), 3000)
            kiem(len(goi(t, api)) == 1, '%s: kéo thả thật một file không gọi %s: %r' % (man, api, len(goi(t, api))))
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_chip_may_chu_do_bam_ra_cach_sua(self):
        t = self.mo('giam', sua=SUA + ";t.noi={tt:'mat'}")
        man_gia(t)                  # lượt 3 mục 8: màn chưa có trên nhánh thì chưa có nút; bài này xét đường tới các màn đó
        r = t.tinh("(function(a){return [a.className,a.getAttribute('href'),a.textContent]})(document.querySelector('[data-vao=\"may-chu\"]'))")
        kiem('loi' in r[0].split() and r[1] == '#man=gap-chuyen' and 'mất kết nối' in r[2], 'mất kết nối: chip Máy chủ phải đỏ và mở cách sửa: %r' % r)
        kiem(chu(t, 'may-chu') == 'Máy chủ: mất kết nối' and hien(t, '[data-o="may-chu-yen"]'), 'chữ máy chủ: %r' % chu(t, 'may-chu'))
        r = t.tinh("(function(a){var b=a.getBoundingClientRect();return [a.hidden,a.getAttribute('href'),a.textContent,b.bottom<=innerHeight&&b.height>0]})(document.querySelector('[data-o=\"vien-may-chu\"]'))")
        kiem(r[0] is False and r[1] == '#man=gap-chuyen' and 'mất kết nối' in r[2] and r[3], 'mất kết nối phải báo ngay ngang mắt (dòng chào), bấm ra cách sửa: %r' % r)
        r = t.tinh("[document.querySelector('[data-o=\"vien-viec\"]').hidden,document.querySelector('[data-vao=\"drive\"]').className]")
        kiem(r[0] is True and 'bat' not in r[1].split(), 'mất máy chủ: số liệu cũ, không được nói \"không có gì cần xử lý\" hay để chip Drive xanh: %r' % r)
        chup(t, 'b24-ux-may-chu-mat.png')
        dat(t, SUA + ";t.noi={tt:'noi'}")
        kiem(t.tinh("document.querySelector('[data-o=\"vien-may-chu\"]').hidden") is True, 'nối lại mà vẫn báo mất kết nối ở dòng chào')
        r = t.tinh("(function(a){return [a.className,a.getAttribute('href')]})(document.querySelector('[data-vao=\"may-chu\"]'))")
        kiem('loi' not in r[0].split() and 'bat' in r[0].split() and r[1] == '#man=may-nay', 'nối lại mà chip vẫn đỏ: %r' % r)
        self.assertEqual(t.loi, [], 'lỗi JavaScript')


# ---------------- lượt 3 (dispatch 03/12 sau tự duyệt Fable): ấm hơn, chữ to, trên nếp gấp, số khớp, một lối Tìm, menu tài khoản ----------------
# Mọi chữ đang thấy (không tính canvas, chữ chỉ cho máy đọc màn hình): cỡ < 14 px thì sai; chữ màu chính (--dna-chu) < 15 px thì sai.
CO_CHU = """(function(){var sai=[],w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT),chinh=getComputedStyle(document.body).color;
  for(var n;(n=w.nextNode());){var s=n.textContent.trim();if(!s)continue;var e=n.parentElement;if(!e||e.closest('[hidden],canvas,.an,script,style'))continue;
    var r=e.getBoundingClientRect(),cs=getComputedStyle(e);if(!r.width||!r.height||cs.visibility==='hidden'||+cs.opacity===0)continue;
    var f=parseFloat(cs.fontSize);if(f<14||(f<15&&cs.color===chinh))sai.push(f+'px '+e.tagName+'.'+e.className+' '+s.slice(0,24))}
  return sai})()"""
# màu nền đã tính: 'rgb(r, g, b)' hay 'color(srgb r g b)' (color-mix) ra [r, g, b] 0..255
MAU_NEN = """(function(e){var c=getComputedStyle(e).backgroundColor,m=/color\(srgb ([\d.]+) ([\d.]+) ([\d.]+)/.exec(c);
  if(m)return [m[1]*255,m[2]*255,m[3]*255];m=/rgba?\((\d+), (\d+), (\d+)/.exec(c);return m?[+m[1],+m[2],+m[3]]:null})(document.querySelector(%s))"""


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
class B24BanDoLuot3(unittest.TestCase):
    mo = B24BanDoManChinh.mo

    def test_viec_giao_ten_va_dong_phu_tach_rieng(self):
        # review B24-DNA 2 (ảnh b24-ux-3-mo-viec.png): tên trợ lý dính "việc chung", tên việc dính "5 phút trước"
        t = self.mo('giam', sua=SUA + VAN_PHONG + ";t.tac_nhan=[{ten:'tro-ly',viec:'Viết biên bản kho'}]")
        t.tinh("location.hash='#man=viec-giao'")
        cho(t, 200)
        kiem(hien(t, '[data-man="viec-giao"]'), 'không mở được màn Việc được giao')
        dinh = t.tinh("""[].map.call(document.querySelectorAll('[data-man="viec-giao"] :is(li,.vg-chon)'),function(li){var b=li.querySelector(':scope>b'),
          s=li.querySelector(':scope>small');if(!b||!s)return null;var rb=b.getBoundingClientRect(),rs=s.getBoundingClientRect();
          return (rs.top>=rb.bottom-1||rs.left-rb.right>=6)?null:b.textContent+'|'+s.textContent}).filter(Boolean)""")
        n = t.tinh("document.querySelectorAll('[data-man=\"viec-giao\"] :is(li,.vg-chon)>b+small').length")
        kiem(n >= 2, 'thiếu dòng trợ lý hay phiếu việc để kiểm: %r' % n)
        kiem(dinh == [], 'tên và dòng phụ dính nhau (không xuống dòng, không cách): %r' % dinh)
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_am_hon_chu_to(self):
        t = self.mo('giam', sua=SUA)
        kiem(float(t.tinh("parseFloat(getComputedStyle(document.body).fontSize)")) >= 15, 'chữ chính dưới 15 px')
        sai = {}
        moi = t.tinh("[].map.call(document.querySelectorAll('main.giua>[data-man]'),function(m){return m.dataset.man})")   # mọi màn trên nhánh, cả màn vào sau
        kiem(len(moi) >= 6, 'ít màn quá: %r' % moi)
        for man in moi:
            t.tinh("location.hash='#man=%s'" % man)
            cho(t, 120)
            s = t.tinh(CO_CHU)
            if s:
                sai[man] = s[:30]
        kiem(not sai, 'chữ phụ phải >= 14 px, chữ chính >= 15 px: %r' % sai)
        t.tinh("location.hash='#man=hom-nay'")
        cho(t, 120)
        for chon in ('body', '.the', '.bd-the'):
            c = t.tinh(MAU_NEN % json.dumps(chon))
            kiem(c and c[0] > c[2], 'nền %s chưa ấm (đỏ phải hơn xanh lam): %r' % (chon, c))
        with open(os.path.join(GOC, 'van-phong', 'src', 'ban-viec', 'man', 'ban-do.js'), encoding='utf-8') as f:
            nho = [int(x) for x in re.findall(r"cx\.font = '(?:\d+ )?(\d+)px", f.read())]
        kiem(nho and min(nho) >= 14, 'chữ trên canvas bản đồ phải >= 14 px: %r' % nho)
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_ban_do_va_can_lam_tren_nep_gap(self):
        """Anh chốt bố cục theo review UX: ở 1366x768 và 1366x690 (laptop thật) thấy ngay hai việc đầu của Cần bạn làm, không cuộn, kể cả khi
        Cần bạn làm đầy (hồ sơ, hai việc giao, hai lời nhắc, trợ lý, kệ) và khi mất máy chủ (băng báo và thẻ Chờ gửi hiện lên, ô gửi nhường chỗ).
        Bản đồ nằm dưới (một cách xem): thẻ nhóm của nó vẫn không bị cắt."""
        nhieu = (SUA + ";t.viec={cho:{so:3,ds:[{ten:'Soạn báo giá khách D',luc:N-300},{ten:'Đối chiếu phiếu cân',luc:N-200}]},"
                 "lam:{so:2,ds:[{ten:'Viết biên bản kho',luc:N-100}]},xong:{so:4,ds:[]}};t.tac_nhan=[{ten:'claude-1',viec:'Viết biên bản kho'}]")
        t = self.mo('giam', sua=nhieu)
        for h in (768, 690):
            t.gui('Emulation.setDeviceMetricsOverride', width=1366, height=h, deviceScaleFactor=1, mobile=False)
            for sua in (nhieu, nhieu + ";t.noi={tt:'mat'}"):
                dat(t, sua)
                cho(t, 150)
                r = t.tinh("""(function(){var o={cao:innerHeight,cuon:document.querySelector('main.giua').scrollTop};
                  ['can-lam'].forEach(function(k){var b=document.querySelector('[data-o="'+k+'"]').getBoundingClientRect();o[k]=[Math.round(b.top),Math.round(b.bottom)]});
                  return o})()""")
                ngoai = [k for k in ('can-lam',) if r[k][0] < 0 or r[k][0] > r['cao'] - 150]
                kiem(not ngoai and r['cuon'] == 0, '1366x%d%s: nằm ngoài màn đầu %r: %r' % (h, ' mất máy chủ' if 'mat' in sua else '', ngoai, r))
                kiem(t.tinh("document.querySelector('[data-o=\"ds-viec\"]').textContent.indexOf('Hợp đồng khách A')>=0"), 'Cần bạn làm mất việc đầu')
                # review B24-DNA 2, PHẢI SỬA 5: ít nhất một dòng việc của Cần bạn làm thấy trọn (không phải cuộn), cả khi mất máy chủ
                tron = t.tinh("""(function(d){var k=d.getBoundingClientRect();return [].filter.call(d.querySelectorAll(':scope>li'),function(e){var b=e.getBoundingClientRect();
                  return b.height&&b.top>=k.top-0.5&&b.bottom<=k.bottom+0.5&&b.bottom<=innerHeight})
                  .length})(document.querySelector('[data-o="ds-viec"]'))""")
                kiem(tron >= 2, '1366x%d%s: Cần bạn làm phải thấy trọn hai dòng đầu: %r' % (h, ' mất máy chủ' if 'mat' in sua else '', tron))
                # review delta B24-DNA 2, NÊN SỬA 1: tên việc không bị cắt còn chừng 12 ký tự: lúc thường tên xuống tối đa hai dòng, tên mẫu (như
                # "Hợp đồng khách A HS-0001") thấy đủ; lúc mất máy chủ mới ép một dòng. Lúc nào cũng có title mang tên đủ.
                ten = t.tinh("""[].map.call(document.querySelectorAll('[data-o="ds-viec"]>li.viec>div>b'),function(b){
                  return [b.textContent,b.title===b.textContent,b.scrollHeight<=b.clientHeight+1&&b.scrollWidth<=b.clientWidth+1]})""")
                kiem(ten and all(x[1] for x in ten), '1366x%d: tên việc thiếu title đủ chữ: %r' % (h, [x[0] for x in ten if not x[1]]))
                if 'mat' not in sua:
                    kiem(all(x[2] for x in ten), '1366x%d: tên việc bị cắt: %r' % (h, [x[0] for x in ten if not x[2]]))
                # mọi thẻ nhóm trên bản đồ nằm trọn trong cột của nó: không thẻ nào bị cắt mép (thẻ "Đã lấy về" cuối cột trái, ảnh b24-ux-0)
                cat = t.tinh("""[].concat.apply([],[].map.call(document.querySelectorAll('.bd-cot'),function(c){var k=c.getBoundingClientRect();
                  return [].filter.call(c.querySelectorAll('.bd-the'),function(e){var b=e.getBoundingClientRect();return b.height&&(b.top<k.top-0.5||b.bottom>k.bottom+0.5)})
                    .map(function(e){return e.querySelector('.bd-dau').textContent})}))""")
                kiem(not cat, '1366x%d%s: thẻ bản đồ bị cắt: %r' % (h, ' mất máy chủ' if 'mat' in sua else '', cat))
        dat(t, SUA + ";t.viec={cho:{so:1,ds:[{ten:'---',luc:N-300}]},lam:{so:0,ds:[]},xong:{so:0,ds:[]}}")
        c = chu(t, 'can-lam') or ''
        kiem('---' not in c and '(Việc chưa đặt tên)' in c, 'FR-024: việc được giao tên "---" trong Cần bạn làm: %r' % c)
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_so_khop_menu_ban_do_o_so(self):
        """Lệnh 07:17 + tự duyệt: một nguồn số. Việc được giao: số trên menu, nút bản đồ, ô số đều là việc còn mở (chờ + đang làm), không lẫn việc
        đã xong; Gửi: nút bản đồ = ô "Đã gửi lên"; Chờ gửi: chip, dòng đếm và danh sách cùng một số (danh sách cắt thì nói còn mấy file)."""
        cho5 = ','.join("{ten:'Cho_%d.pdf',kb:10}" % i for i in range(5))
        sua = (SUA + ";t.khoa=Object.assign({},t.khoa,{quyen:[]});t.so_gui=18;t.viec={cho:{so:2,ds:[{ten:'Soạn báo giá khách D',luc:N-300}]},"
               "lam:{so:1,ds:[{ten:'Viết biên bản kho',luc:N-100}]},xong:{so:4,ds:[{ten:'Xong A',luc:N-900}]}};"
               "t.hop_gui=Object.assign({},HG,{so_cho:6,cho:[%s]})" % cho5)
        t = self.mo('giam', sua=sua)
        nhom = {g['ma']: g['so'] for g in tt(t)['nhom']}
        menu = t.tinh("document.querySelector('[data-dem=\"viec-giao\"]').textContent")
        o = t.tinh("[].map.call(document.querySelectorAll('[data-o=\"so\"]>div'),function(d){return [d.querySelector('dt').textContent,d.querySelector('dd.v').textContent]})")
        o = {k: int(re.match(r'\d+', v).group()) for k, v in o}
        kiem(menu == '3' and nhom['viec'] == 3 and o['Việc được giao'] == 3, 'Việc được giao: menu %r, bản đồ %r, ô số %r (phải cùng 3 việc còn mở)' % (menu, nhom['viec'], o))
        kiem(nhom['gui'] == 18 and o['Đã gửi lên'] == 18, 'Gửi: bản đồ %r, ô số %r (phải cùng 18)' % (nhom['gui'], o))
        chip = t.tinh("document.querySelector('[data-vao=\"gui\"] small').textContent")
        the = chu(t, 'cho-gui-ds') or ''
        kiem(chip.startswith('6 ') and '6 file đang chờ' in the and t.tinh("document.querySelectorAll('[data-o=\"cho-gui-ds\"] .ds-cho li').length") == 6,
             'Chờ gửi: chip %r, thẻ %r (5 dòng tên + 1 dòng còn lại)' % (chip, the))
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_can_lam_khong_o_vuong_rong(self):
        """Tự duyệt Fable: ô vuông viền rỗng đầu mỗi dòng Cần bạn làm trông như ô tick, nhân viên bấm để đánh dấu xong. Nay mỗi dòng mang biểu tượng
        theo loại việc (cùng màu nhóm đó trên bản đồ), không viền ô."""
        t = self.mo('giam', sua=SUA + ";t.tac_nhan=[{ten:'claude-1',viec:'Viết biên bản kho'}]")
        r = t.tinh("""[].map.call(document.querySelectorAll('[data-o="ds-viec"] .viec .bieu'),function(b){var s=getComputedStyle(b);
          return {loai:b.dataset.loai||'',ve:!!b.querySelector('svg path,svg circle,svg rect'),vien:s.borderTopWidth}})""")
        kiem(len(r) >= 3 and all(x['ve'] and x['vien'] == '0px' and x['loai'] for x in r), 'dòng Cần bạn làm còn ô vuông rỗng hay thiếu biểu tượng: %r' % r)
        kiem({'ho', 'viec', 'tro-ly'} <= {x['loai'] for x in r}, 'thiếu loại việc: %r' % r)
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_mot_loi_vao_tim_la_bang_lenh(self):
        """Lệnh 07:17 mục 5: một lối vào Tìm. Ctrl K và phím / cùng mở một ô (ô ở đầu trang; nút Tìm riêng bỏ theo bố cục anh chốt); ô trống là bảng lệnh:
        liệt kê hành động (Gửi file, Mở thư mục của tôi) và các màn đi tới được; gõ thì tìm file, hành động và màn cùng một danh sách."""
        t = self.mo('giam', sua=SUA)
        DS = """(function(){var d=document.getElementById('bv-kq-tim');return {mo:!d.hidden,o:document.activeElement.dataset.o||'',
          hd:[].map.call(d.querySelectorAll('[role=option][data-loai="hanh-dong"] b'),function(b){return b.textContent}),
          man:d.querySelectorAll('[role=option][data-den]').length}})()"""
        # ô lọc riêng trong một màn (vd lọc xã ở An Giang) không phải lối vào Tìm
        kiem(t.tinh("[].filter.call(document.querySelectorAll('input[role=combobox],input[type=search]'),function(e){return !e.closest('[data-man]')}).length") == 1,
             'trang có hơn một ô tìm')
        for ten, lam in (('Ctrl K', "document.dispatchEvent(new KeyboardEvent('keydown',{key:'k',ctrlKey:true,bubbles:true,cancelable:true}))"),
                         ('/', "document.dispatchEvent(new KeyboardEvent('keydown',{key:'/',bubbles:true,cancelable:true}))")):
            t.tinh("document.activeElement.blur();document.body.click()")
            lam = t.tinh(lam)
            r = t.tinh(DS)
            kiem(r['mo'] and r['o'] == 'o-tim', '%s không mở ô tìm ở đầu trang: %r' % (ten, r))
            kiem({'Gửi file', 'Mở thư mục của tôi'} <= set(r['hd']) and r['man'] >= 3, '%s: bảng lệnh thiếu hành động hay màn: %r' % (ten, r))
        t.tinh("var o=document.querySelector('[data-o=\"o-tim\"]');o.value='gui';o.dispatchEvent(new Event('input'))")
        r = t.tinh(DS)
        kiem('Gửi file' in r['hd'] and r['man'] >= 1, 'gõ "gui": thiếu hành động Gửi file hay màn Gửi: %r' % r)
        kiem(not t.tinh("!!document.querySelector('#pal,[data-o=\"bang-lenh\"],dialog[open]')"), 'không mở hộp bảng lệnh riêng (W-193)')
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_menu_tai_khoan_goc_phai(self):
        """Lệnh 07:17 mục 6: mục ít dùng (File đã xoá, Máy này, Gặp chuyện, Để file ở đâu, công cụ khác, Văn phòng) nằm trong menu tài khoản ở góc
        phải (nút mang tên người dùng) và trong Ctrl K; không còn nút "Mọi màn"; màn chính (Hôm nay, Hồ sơ, Việc được giao, Trợ lý) không lặp
        trong menu (đã có trên bản đồ, thanh Làm nhanh, Ctrl K)."""
        t = self.mo('giam', sua=SUA + ";t.nguoi_dung='NhanvienD'")
        t.tinh("['may-nay','gap-chuyen','van-phong'].forEach(function(m){if(!document.querySelector('[data-man=\"'+m+'\"]')){var s=document.createElement('section');"
               "s.dataset.man=m;s.hidden=true;s.innerHTML='<h1>'+m+'</h1>';document.querySelector('main.giua').appendChild(s)}});BV.ui.ve(BV.ui.s)")
        nut = t.tinh("""(function(b){var r=b.getBoundingClientRect();return {ten:b.textContent.replace(/\s+/g,' ').trim(),phai:innerWidth-r.right,
          vt:!!b.querySelector('[data-o="vt"]'),nguoi:!!b.querySelector('[data-o="nguoi"]')}})(document.querySelector('[data-o="nut-nguoi"]'))""")
        kiem(nut['vt'] and nut['nguoi'] and 'NhanvienD' in nut['ten'] and nut['phai'] < 60, 'nút tài khoản phải mang tên người dùng, ở góc phải: %r' % nut)
        kiem('Mọi màn' not in (t.tinh("document.querySelector('header.dau').innerText") or ''), 'đầu trang còn nút Mọi màn')
        t.tinh("document.querySelector('[data-o=\"nut-nguoi\"]').click()")
        thay = t.tinh("""[].filter.call(document.querySelectorAll('[data-o="bang-nguoi"] a,[data-o="bang-nguoi"] .muc button'),function(a){return a.getClientRects().length})
          .map(function(a){return a.firstChild.textContent.trim()})""")
        for c in ('Để file ở đâu', 'File đã xoá', 'Máy này', 'Trợ giúp', 'Sơ đồ văn phòng', 'Tài liệu đã duyệt', 'Đăng xuất'):
            kiem(c in thay, 'menu tài khoản thiếu %s: %r' % (c, thay))
        for c in ('Hôm nay', 'Giấy tờ của tôi', 'Việc được giao', 'Trợ lý'):
            kiem(c not in thay, 'menu tài khoản lặp màn chính %s: %r' % (c, thay))
        kiem(t.tinh("!!document.activeElement.closest('[data-o=\"bang-nguoi\"]') && document.activeElement.getClientRects().length>0"), 'mở menu mà tiêu điểm không vào mục thấy được')
        t.phim('Escape')
        o = t.tinh(DUONG)
        for ten, man in (('File đã xoá', 'xoa'), ('Máy này', 'may-nay'), ('Trợ giúp', 'gap-chuyen'), ('Để file ở đâu', 'de-file'), ('Sơ đồ văn phòng', 'van-phong'), ('Giấy tờ của tôi', 'ho-so')):
            kiem(man in o.get(ten, []), 'Ctrl K thiếu %s: %r' % (ten, o))
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_viec_cua_ban_mot_nguon(self):
        """Lệnh 07:17 mục 3 ở bàn kế toán: mục menu và nút bản đồ cùng tên "Việc của bàn" phải cùng một nguồn, cùng một số:
        số sổ kế toán của W-197 (sổ tháng chưa tạo + khoản chờ giải trình), không phải số việc được giao."""
        import test_b24_man_ban_rieng as BR
        t = self.mo('giam')
        BR.mau(t, BR.KE_TOAN, BR.GIA_KT)
        BR.doi(t, "document.querySelector('.moi-man [data-dem=\"viec-ban\"]').textContent==='2'", loi='W-197: số trên Việc của bàn')
        cho(t, 100)
        g = [x for x in t.tinh("BV.banDo.tt().nhom") if x['ma'] == 'viec'][0]
        kiem(g['ten'] == 'Việc của bàn' and g['so'] == 2, 'nút bản đồ "Việc của bàn" phải cùng số với menu (2): %r' % g)
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_nut_tach_roi_so_trong_the(self):
        """Review B24-DNA 2, PHẢI SỬA 6: ở 1366x768 và 1366x690 (bàn văn phòng có Thư mục được chia sẻ, Duyệt tài liệu, có và không có An Giang),
        không hai nút nào cách nhau dưới đường kính nút; tên tâm và tên nhóm trên tia không đè nút; số của mỗi thẻ nằm trong khung thẻ."""
        t = self.mo('giam', sua=SUA + VAN_PHONG)
        # có An Giang: 8 nút; không: 7 nút, vòng nhỏ hơn (ảnh b24-ux). chat: cột giữa hẹp như khi phông chữ khác làm cột thẻ rộng ra (CI Linux #274:
        # 27 px ở 1366x690): vòng xuống bán kính sàn, khoảng cách nút không được dựa vào bề rộng chữ của máy nào
        for ag, h, chat in ((True, 768, False), (True, 690, False), (False, 768, False), (False, 690, False), (True, 690, True), (False, 690, True)):
            vp = SUA + VAN_PHONG + ";t.an_giang={duoc:%s}" % ('true' if ag else 'false')
            t.gui('Emulation.setDeviceMetricsOverride', width=1366, height=h, deviceScaleFactor=1, mobile=False)
            t.tinh("(function(c){var e=document.getElementById('bd-chat');if(c&&!e){e=document.createElement('style');e.id='bd-chat';"
                   "e.textContent='.bd-san{grid-template-columns:300px minmax(0,1fr) 300px!important}';document.head.appendChild(e)}if(!c&&e)e.remove()})(%s)"
                   % ('true' if chat else 'false'))
            dat(t, vp)
            toi_ban_do(t)
            cho(t, 150)
            r = tt(t)
            p = [(g['x'], g['y'], g['ma']) for g in r['nhom']]
            gan = [(a[2], b[2], round(math.hypot(a[0] - b[0], a[1] - b[1]))) for i, a in enumerate(p) for b in p[i + 1:] if math.hypot(a[0] - b[0], a[1] - b[1]) < 30]
            kiem(len(p) >= (8 if ag else 7) and not gan, '1366x%d: %d nút, nút chồng nhau (dưới 30 px): %r' % (h, len(p), gan))
            nhan = t.tinh("BV.banDo.nhanChu()")      # tên tâm và tên từng nhóm trên tia
            kiem(len(nhan) == len(p) + 1, '1366x%d: thiếu nhãn: %r' % (h, [n['ten'] for n in nhan]))
            de = [(n['ten'], g['ma']) for n in nhan for g in r['nhom']
                  if math.hypot(g['x'] - min(max(g['x'], n['x0']), n['x1']), g['y'] - min(max(g['y'], n['y0']), n['y1'])) < 15]
            kiem(not de, '1366x%d: nhãn đè nút: %r' % (h, de))
            tran = t.tinh("""[].filter.call(document.querySelectorAll('[data-bd-nhom] .bd-the'),function(a){var k=a.getBoundingClientRect(),b=a.querySelector('.bd-dau b').getBoundingClientRect();
              return b.right>k.right-1||b.left<k.left}).map(function(a){return a.querySelector('.bd-dau').textContent})""")
            kiem(not tran, '1366x%d: số tràn ra ngoài thẻ: %r' % (h, tran))
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_tro_ly_dung_moi_cho_mot_y(self):
        """Lệnh 07:17 mục 7 (cùng ý): Trạm không còn luồng chạy (song = 0) thì trợ lý đã dừng ở mọi chỗ: cột Trợ lý, chip Trợ lý trên bản đồ,
        dòng Trợ lý trong Cần bạn làm; không chỗ nào còn "đang làm" theo việc cũ. Còn chạy thì chip sáng và nói việc đang làm."""
        TL = """(function(){var c=document.querySelector('[data-vao="tro-ly"]'),r=document.querySelector('[data-o="ds-viec"] .bieu[data-loai="tro-ly"]');
          return {chip:[c.classList.contains('bat'),c.querySelector('small').textContent],dem:document.querySelector('[data-o="tl-dem"]').textContent,
            dong:r?r.parentElement.innerText:''}})()"""
        for song, bat, chu in (("delete t.song", False, 'đã dừng'), ("t.song=2", True, 'Viết biên bản kho')):
            t = self.mo('giam', sua=SUA + ";t.tac_nhan=[{ten:'claude-1',viec:'Viết biên bản kho'}];" + song)
            r = t.tinh(TL)
            kiem(r['chip'] == [bat, chu] and (r['dem'] == 'đã dừng') == (not bat), '%s: chip Trợ lý và cột Trợ lý phải cùng một ý: %r' % (song, r))
            kiem(('đã dừng' in r['dong']) == (not bat) and ('Viết biên bản kho' in r['dong']) == bat, '%s: dòng Trợ lý ở Cần bạn làm: %r' % (song, r))
            self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_mat_may_chu_moi_dong_mot_y(self):
        """Lệnh 07:17 mục 7: mất máy chủ thì mọi chip, dòng trạng thái nói cùng một ý: không chấm xanh, không chip sáng nào nói máy chủ vẫn gửi,
        Drive "chưa rõ" (tin Drive do máy chủ gửi đã cũ) ở cả dòng trạng thái lẫn chip, giờ máy chủ ghi là "lần cuối"."""
        for ld in ("delete t.lo_drive", "t.lo_drive={tt:'san-sang',buoc:'san-sang'}"):
            t = self.mo('giam', sua=SUA + ";t.ho_so=Object.assign({},HO,{co_drive:true});t.tac_nhan=[];t.noi={tt:'mat'};t.chung={so_muc:3,so_tep:41};t.may_chu_luc=Math.floor(N)-600;" + ld)
            r = t.tinh("""(function(q){var h=document.querySelector('[data-man="hom-nay"]'),d=document.querySelector('[data-vao="drive"]');return {
              xanh:[].map.call(document.querySelectorAll('header .cham.tot,[data-man="hom-nay"] .cham.tot'),function(e){return e.nextElementSibling&&e.nextElementSibling.textContent}),
              sang:[].map.call(h.querySelectorAll('[data-vao].bat'),function(e){return e.dataset.vao}),
              drive:q('drive'),chip:[d.classList.contains('bat'),d.querySelector('small').textContent],luc:q('may-chu-luc'),
              mc:document.querySelector('[data-vao="may-chu"]').classList.contains('loi'),vien:!document.querySelector('[data-o="vien-may-chu"]').hidden}})(
              function(o){return document.querySelector('[data-o="'+o+'"]').textContent})""")
            kiem(not r['xanh'] and not r['sang'], '%s: mất máy chủ mà còn chấm xanh hay chip sáng: %r' % (ld, r))
            kiem(r['drive'] == 'Drive: chưa rõ' and r['chip'] == [False, 'chưa rõ'], '%s: Drive phải "chưa rõ" ở dòng và chip: %r' % (ld, r))
            kiem(r['luc'].startswith('Máy chủ ghi lần cuối lúc ') and r['mc'] and r['vien'], '%s: giờ máy chủ, chip Máy chủ, viền báo: %r' % (ld, r))
            self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_review_ux_c3_tim_go_nhu_noi(self):
        """Review UX 03/12 18:41, C3: ô tìm bỏ dấu cả hai phía, coi gạch ngang, gạch dưới, dấu chấm và dấu cách như nhau, tách chữ hoa giữa từ,
        khớp từng từ không cần liền nhau, hiểu tên tắt HD/BG/PC; tìm cả file đã gửi lên và đã lấy về (bấm thì mở màn có danh sách đó)."""
        t = self.mo('giam', sua=SUA)
        GO = ("(function(i){i.focus();i.value=%s;i.dispatchEvent(new Event('input',{bubbles:true}));return [].map.call(document.querySelectorAll("
              "'[role=\"listbox\"] [role=\"option\"]'),function(o){return o.textContent.replace(/\\s+/g,' ').trim()})})(document.querySelector('[role=\"combobox\"]'))")
        for go, ten, phu in (('phiếu cân', 'PhieuCan_PC0456.pdf', 'Đã gửi lên'), ('PC 0456', 'PhieuCan_PC0456.pdf', 'Đã gửi lên'),
                             ('hd mẫu', 'HopDong_Mau.docx', 'Đã lấy về máy này'), ('hop-dong_mau', 'HopDong_Mau.docx', 'Đã lấy về máy này')):
            ds = t.tinh(GO % json.dumps(go))
            kiem(any(ten in d and phu in d for d in ds), 'gõ %r không ra %s (%s): %r' % (go, ten, phu, ds))
        kiem(not any('PhieuCan' in d for d in t.tinh(GO % json.dumps('phiếu bán'))), 'mọi từ phải khớp: "phiếu bán" không được ra phiếu cân')
        t.tinh(GO % json.dumps('phieu can'))
        t.tinh("[].find.call(document.querySelectorAll('[role=\"option\"]'),function(o){return /PhieuCan_PC0456/.test(o.textContent)}).click()")
        cho(t, 100)
        kiem(t.tinh("location.hash") == '#man=gui', 'bấm file đã gửi phải mở màn Gửi file: %r' % t.tinh("location.hash"))
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_review_ux_c2_n2_tro_ly_tach_mot_nguon_dem(self):
        """Review UX, C2: việc trợ lý đang làm và dòng trợ lý nằm ở nhóm "Trợ lý đang làm giúp bạn" cuối Cần bạn làm, sau mọi việc của bạn, không
        đếm vào chip. N2: chip và chuông cùng một nguồn đếm (BV.canLam); không lời nhắc mà Cần bạn làm còn việc thì chuông nói đúng như vậy."""
        t = self.mo('giam', sua=SUA + ";t.ho_so=Object.assign({},HO,{nhac:[]});t.tac_nhan=[{ten:'claude-1',viec:'Viết biên bản kho'}];t.song=1;"
                    "t.viec.lam={so:1,ds:[{ten:'Đối chiếu sổ kho',luc:N-60}]}")
        r = t.tinh("""(function(u){var l=[].slice.call(u.children),h=u.querySelector('.nhom-tl'),i=l.indexOf(h);return {
          nhom:h&&h.textContent,sau:l.slice(i+1).map(function(x){return x.classList.contains('giup')}),truoc:l.slice(0,i).filter(function(x){return x.classList.contains('giup')}).length,
          chu:l.slice(i+1).map(function(x){return x.innerText}).join('|'),chip:document.querySelector('[data-o="vien-viec"]').textContent,
          so:u.querySelectorAll(':scope>li.viec:not(.rong):not(.giup)').length,can:BV.canLam(BV.ui.s.tram)}})(document.querySelector('[data-o="ds-viec"]'))""")
        kiem(r['nhom'] == 'Trợ lý đang làm giúp bạn' and r['sau'] == [True, True] and r['truoc'] == 0, 'C2: nhóm trợ lý phải ở cuối, gồm đúng hai dòng: %r' % r)
        kiem('Đối chiếu sổ kho' in r['chu'] and 'Viết biên bản kho' in r['chu'], 'C2: việc trợ lý đang làm và dòng trợ lý vào nhóm trợ lý: %r' % r)
        kiem(r['so'] == r['can'] > 0 and r['chip'] == '%d việc cần xử lý' % r['can'], 'N2: chip, dòng và BV.canLam phải cùng một số: %r' % r)
        t.tinh("document.querySelector('[data-o=\"chuong\"]').click()")
        cho(t)
        kiem('Cần bạn làm còn %d việc' % r['can'] in chu(t, 'bang-chuong') and 'Không có việc nào cần xử lý' not in chu(t, 'bang-chuong'),
             'N2: chuông không được nói "không có việc" khi Cần bạn làm còn việc: %r' % chu(t, 'bang-chuong'))
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_review_ux_n8_mot_bang_bao_su_co(self):
        """Review UX, N8: mất máy chủ thì một băng báo ở đầu vùng giữa, mọi màn: chuyện gì (bấm ra cách sửa), file có sao không, bao nhiêu file
        tự gửi khi nối lại, ba bước bạn làm. Bàn Việc trên máy này không trả lời thì băng nói vậy và nút
        Gửi file tắt. Nối lại thì băng tắt."""
        t = self.mo('giam', sua=SUA + ";t.noi={tt:'mat'}")
        man_gia(t)
        BANG = """(function(b){var r=b.getBoundingClientRect();return {hien:!b.hidden&&r.height>0,tren:r.top<130,chu:b.innerText,buoc:b.querySelectorAll('ol li').length,
          gui:document.querySelector('[data-o="hd-gui"]').getAttribute('aria-disabled'),cho:!!document.querySelector('[data-man="hom-nay"] .cot-can [data-o="cho-gui"]')}})(
          document.querySelector('[data-o="su-co"]'))"""
        for man in ('hom-nay', 'ho-so'):
            t.tinh("location.hash='#man=%s'" % man)
            cho(t, 100)
            r = t.tinh(BANG)
            kiem(r['hien'] and r['tren'] and r['buoc'] == 3 and 'mất kết nối' in r['chu'] and 'File vẫn nằm trên máy này, không mất.' in r['chu']
                 and 'file sẽ tự gửi khi nối lại' in r['chu'] and r['gui'] is None, '%s: băng báo mất máy chủ: %r' % (man, r))
        t.tinh("location.hash='#man=hom-nay'")
        t.tinh("window.__f8=window.fetch;window.fetch=function(u,o){return String(u).split('?')[0]==='/api/state'?Promise.reject(new Error('tat')):window.__f8(u,o)};BV.ui.tai()")
        cho(t, 200)
        r = t.tinh(BANG)
        t.tinh("window.fetch=window.__f8")
        kiem(r['hien'] and 'Bàn Việc trên máy này không trả lời.' in r['chu'] and r['buoc'] == 2 and r['gui'] == 'true' and 'mất kết nối' not in r['chu'],
             'Bàn Việc không trả lời: băng nói đúng chuyện và nút Gửi file tắt: %r' % r)
        kiem(t.tinh("document.querySelector('[data-man=\"hom-nay\"] [data-lam=\"mo-thu-muc-drive\"]').disabled"), 'Bàn Việc không trả lời mà nút Mở Drive ở Hôm nay còn sáng')   # B43: thay nút Chọn file…
        dat(t, SUA + ";t.noi={tt:'ro'};t.tuoi=900")   # B24-7b: chưa rõ thật là bản trạng thái máy chủ đã cũ; bản còn mới thì là đã nối
        r = t.tinh(BANG)
        do = t.tinh("getComputedStyle(document.querySelector('[data-o=\"su-co\"]')).borderTopColor===getComputedStyle(document.querySelector('[data-o=\"sc-gi\"]')).color")
        kiem(r['buoc'] == 0 and r['chu'].strip().startswith('File vẫn nằm trên máy này, không mất.') and not do and chu(t, 'tt-chu') == 'Máy chủ: không rõ',
             'máy chủ chưa rõ không phải sự cố: một câu yên tâm, không đỏ, không bước; viên cùng tên với Đầu vào: %r đỏ=%r %r' % (r, do, chu(t, 'tt-chu')))
        dat(t, SUA + ";t.noi={tt:'noi'}")
        r = t.tinh(BANG)
        kiem(not r['hien'] and r['gui'] is None, 'nối lại mà băng báo còn hay nút Gửi file còn tắt: %r' % r)
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_review_ux_ban_do_chi_cuon_vung_giua(self):
        """Review UX lượt 2 (NẶNG 3): bấm Bản đồ của bàn hay một câu hỏi thường gặp thì chỉ vùng giữa cuộn; trang không cao hơn cửa sổ,
        thanh trên không trượt mất; về Hôm nay vẫn thấy thanh trên. Mục Việc ở cột lối đi không mang số khác chip "việc cần xử lý" (NẶNG 2)."""
        t = self.mo('giam', sua=SUA)
        man_gia(t)
        DO = """JSON.stringify({doc:document.scrollingElement.scrollHeight-innerHeight,cuon:document.scrollingElement.scrollTop,
          dau:Math.round(document.querySelector('.dau, header').getBoundingClientRect().top),
          bd:Math.round(document.querySelector('[data-o="ban-do"]').getBoundingClientRect().top-document.querySelector('main.giua').getBoundingClientRect().top)})"""
        kiem(json.loads(t.tinh(DO))['doc'] <= 0, 'trang cao hơn cửa sổ (hai thanh cuộn): %s' % t.tinh(DO))
        t.tinh("document.querySelector('[data-o=\"ben\"] a[data-den=\"ban-do\"]').click()")
        cho(t, 200)
        r = json.loads(t.tinh(DO))
        kiem(r['doc'] <= 0 and r['cuon'] == 0 and r['dau'] == 0 and abs(r['bd']) < 40, 'bấm Bản đồ của bàn: %r' % r)
        t.tinh("document.querySelector('[data-o=\"ben\"] a[data-den=\"hom-nay\"]').click()")
        cho(t, 200)
        r = json.loads(t.tinh(DO))
        kiem(r['cuon'] == 0 and r['dau'] == 0, 'về Hôm nay mà thanh trên còn trượt: %r' % r)
        for man, muc in (('gui', 'hom-nay'), ('de-file', 'gap-chuyen')):   # màn không có mục riêng thì sáng mục chứa nó
            t.tinh("location.hash='#man=%s'" % man)
            cho(t, 100)
            sang = t.tinh("(document.querySelector('[data-o=\"ben\"] a[aria-current]')||{}).dataset.den")
            kiem(not t.tinh("document.querySelector('[data-man=\"%s\"]')" % man) or sang == muc, 'màn %s sáng mục %r ở cột lối đi, cần %s' % (man, sang, muc))
        kiem(not t.tinh("!!document.querySelector('[data-o=\"ben\"] [data-dem^=\"viec\"]')"), 'mục ở cột lối đi mang số riêng, khác chip việc cần xử lý')
        self.assertEqual(t.loi, [], 'lỗi JavaScript')

    def test_man_chua_co_thi_chua_hien_nut(self):
        """Lệnh 07:17 mục 8: màn chưa có trên nhánh (B24-4/5/6 sẽ khai bằng BV.khai) thì chưa hiện nút tới nó: không mục menu, không dòng Ctrl K,
        không nút Hỏi trợ lý, Mở việc, Xem việc; thẻ và chip trên bản đồ vẫn hiện số thật nhưng không là liên kết; bấm nút trên bản đồ không về
        Hôm nay giả. Màn vào nhánh (khai khối [data-man]) thì mọi nút đó tự hiện lại."""
        t = self.mo('giam', sua=SUA + ";t.tac_nhan=[{ten:'claude-1',viec:'Viết biên bản kho'}];t.noi={tt:'mat'};t.khoa=Object.assign({},t.khoa,{quyen:[]})")
        # sau khi gộp main các màn này đã có trên nhánh: tạm cất dấu data-man của chúng để giả màn chưa có, cuối bài trả lại
        CAT = ("(function(ds,cat){ds.forEach(function(m){var s=document.querySelector(cat?'[data-man=\"'+m+'\"]':'[data-man-cat=\"'+m+'\"]');"
               "if(!s)return;if(cat){s.dataset.manCat=m;delete s.dataset.man}else{s.dataset.man=m;delete s.dataset.manCat}});BV.ui.ve(BV.ui.s)})(%s,%s)")
        t.tinh(CAT % (json.dumps(list(MAN_THIEU)), 'true'))
        self.assertEqual(t.loi, [], 'lỗi JavaScript khi màn chưa có')
        THAY = """(function(){var co=function(m){return !!document.querySelector(m==='ban-do'?'[data-o="ban-do"]':'[data-man="'+m+'"]')},o=[];
          [].forEach.call(document.querySelectorAll('a[href^="#man="]'),function(a){var m=a.getAttribute('href').slice(5);
            if(!co(m)&&a.getClientRects().length&&!a.closest('[data-o="moi-man"]'))o.push(m+':'+a.textContent.trim().slice(0,30))});
          [].forEach.call(document.querySelectorAll('[data-o="moi-man"] a'),function(a){if(!a.hidden&&!co(a.getAttribute('href').slice(5)))o.push('menu:'+a.textContent.trim())});
          var i=document.querySelector('[data-o="o-tim"]');i.value='';document.dispatchEvent(new KeyboardEvent('keydown',{key:'k',ctrlKey:true,bubbles:true,cancelable:true}));
          [].forEach.call(document.querySelectorAll('#bv-kq-tim [role=option][data-den]'),function(l){if(!co(l.dataset.den))o.push('ctrl-k:'+l.dataset.den)});
          i.blur();document.body.click();return o})()"""
        thua = t.tinh(THAY)
        kiem(not thua, 'còn nút tới màn chưa có trên nhánh: %r' % thua)
        kiem(t.tinh("document.querySelector('[data-o=\"hd-hoi\"]').hidden") and not t.tinh("document.querySelector('[data-bd-nhom=\"viec\"] a').hasAttribute('href')"),
             'nút Hỏi trợ lý hay thẻ Việc giao còn là liên kết: %r' % t.tinh("[document.querySelector('[data-o=\"hd-hoi\"]').outerHTML.slice(0,80),document.querySelector('[data-bd-nhom=\"viec\"] a').outerHTML.slice(0,80)]"))
        kiem('xem cách sửa' not in t.tinh("document.querySelector('[data-o=\"vien-may-chu\"]').innerText+document.querySelector('[data-vao=\"may-chu\"]').innerText"),
             'chưa có màn Gặp chuyện mà vẫn mời "xem cách sửa"')
        toi_ban_do(t)
        g = [x for x in tt(t)['nhom'] if x['ma'] == 'viec'][0]
        t.gui('Input.dispatchMouseEvent', type='mousePressed', x=g['x'], y=g['y'], button='left', clickCount=1)
        t.gui('Input.dispatchMouseEvent', type='mouseReleased', x=g['x'], y=g['y'], button='left', clickCount=1)
        cho(t, 60)
        kiem(t.tinh("location.hash") in ('', '#man=hom-nay'), 'bấm nút Việc giao mà đổi đường tới màn chưa có: %r' % t.tinh("location.hash"))
        t.tinh(CAT % (json.dumps(list(MAN_THIEU)), 'false'))
        r = t.tinh("""[!document.querySelector('[data-o="hd-hoi"]').hidden,document.querySelector('[data-bd-nhom="viec"] a').getAttribute('href'),
          document.querySelector('[data-vao="may-chu"]').getAttribute('href'),!document.querySelector('[data-o="moi-man"] a[data-den="may-nay"]').hidden]""")
        kiem(r == [True, '#man=viec-giao', '#man=gap-chuyen', True], 'màn vào nhánh mà nút không hiện lại: %r' % r)
        self.assertEqual(t.loi, [], 'lỗi JavaScript')
