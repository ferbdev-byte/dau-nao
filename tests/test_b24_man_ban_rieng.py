# -*- coding: utf-8 -*-
"""B24 (T060): màn của bàn riêng: Sổ sách và Việc của bàn (M17), Thư mục được chia sẻ (M18), Việc được giao (M19), An Giang (M20),
Văn phòng (M21), Duyệt tài liệu (M35, W-346), lời mời của bàn tự đăng ký ở màn khoá (M02, W-350). Bài CI trình duyệt.

Ca theo dòng bảng kê đăng ký vào sổ khung.CA như test_b24_man_may_tro_ly.py (khung.mot_lan: mỗi hàm chạy một lần mỗi lần mở). Trạng thái mẫu
và cổng giả đặt ngay trong trang (test_b24_man_hang_ngay.dat): /api/state trả bản mẫu; GET /api/ke-toan, /api/thu-muc-chung, POST của
từng màn trả lời mẫu và ghi lại thân yêu cầu (window.__goi).

Màn Văn phòng (research R-16; quickstart "Màn Văn phòng M21"): đọc trạng thái ở window.__bvThu.vp (data-model "Trạng thái màn Văn phòng").
Chế độ lấy từ khung (t.che_do), không đoán từ vp.dang: lần mở 1 (thuong) và 6 (giam) là dạng 3D, rơi về dạng phẳng là HỎNG; lần mở 5
(khong-webgl) là dạng phẳng. Ca tự tắt P8 chạy ở lần mở 1: thay performance.now và requestAnimationFrame bằng đồng hồ giả (25 ms mỗi khung,
khung chạy ngay không chờ màn hình), bật Tự xoay để lịch vẽ thật của canh.js chạy liền và tự đi tới bước tắt, rồi chạy lại bảng dạng phẳng; xong thì tải lại trang.
Ca 3D ở lần mở thường ghim prefers-reduced-motion: no-preference (Host báo giảm chuyển động) như test_b24_ban_do.py.

Hợp đồng trang dùng ở đây (van-phong/src/ban-viec): màn section[data-man=so-sach|chia-se|viec-giao|an-giang|van-phong|duyet]; chỗ [data-o=…];
nút mang data-lam. M21: khung [data-o=vp] (toàn màn hình), ô cảnh [data-o=vp-canh] (tabindex=0, role=group, canvas aria-hidden), mặt bằng
[data-o=vp-phang], nhóm Máy quay [data-o=vp-may] (vp-full, vp-to, vp-nho, vp-tq, vp-xoay), dải khu nav[data-o=vp-khu] (nút data-khu, tên mục
data-vp-muc), ô chi tiết [data-o=vp-ct] (nút vp-theo), lời dạng phẳng [data-o=vp-loi] (nút vp-ve-lai), gợi ý [data-o=vp-goi-y].
"""
import re

from khung import *  # noqa: F401,F403
import khung as K
from test_b24_man_khung import kiem, chu, hien, hen_chay, hen_giu, hen_tra
from test_b24_man_hang_ngay import dat, bo, chu_o, man_chu, goi, co_trong, bao
from test_b24_man_may_tro_ly import bam, cho


def setUpModule():
    getattr(K, 'bat_dau_b24', lambda: None)()


# ---------------- mẫu ----------------
MAU = r"""var N=Date.now()/1000,D=86400,NG=function(d){var x=new Date(Date.now()-d*864e5);return x.getFullYear()+'-'+String(x.getMonth()+1).padStart(2,'0')+'-'+String(x.getDate()).padStart(2,'0')};
var KT={ngay:NG(0),so_hom_nay:1,hom_nay:[{ten:NG(0)+'/So-quy-thang-12.xlsx',luc:N-600,kb:1234}],gan_day:[{ngay:NG(1),so:3}],
 quy_trinh:[{ma:'so-quy',ten:'Sổ quỹ',mo_ta:'Thu chi tiền mặt hằng ngày',so:true,co:false}],co_chung:true,
 ngan_hang:{co:true,so_cho:1,cho:[{id:'k1',chieu:'vao',tien:1500000,luc:'2026-12-03 09:15:00',nh:'VCB',tk:'1234',nd:'CK tien hang',goi_y:''}],
  xong:[{id:'k2',chieu:'ra',tien:200000,luc:'2026-12-02 10:00:00',loai:'Chi hoạt động',ghi_chu:'mua giấy'}],
  loai:{vao:['Thu','Nộp tiền mặt','Khác'],ra:['Chi lương','Ứng lương','Chi hoạt động','Rút tiền mặt','Việc riêng','Khác'],can:['Khác','Việc riêng']}}};
var KT_RONG={ngay:NG(0),so_hom_nay:0,hom_nay:[],gan_day:[],quy_trinh:[],co_chung:false,ngan_hang:{co:false}};
var CTM={muc:[{id:'m1',ten:'Hop dong',ban:'An',ds:[{duong:'2026/HD-01.docx',kb:20,luc:N-60},{duong:'2026/BG.xlsx',kb:8,luc:N-D},{duong:'Anh.jpg',kb:300,luc:N-2*D}]},
 {id:'m2',ten:'Le',ban:'Binh',ds:[{duong:'a.pdf',kb:5,luc:N-3*D},{duong:'b.pptx',kb:50,luc:N-4*D}]}]};
var VG={cho:{so:1,ds:[{ten:'Soạn báo giá khách A',luc:N-60,ket_qua:''}]},lam:{so:0,ds:[]},
 xong:{so:2,ds:[{ten:'',luc:N-3600,ket_qua:'Không làm: việc này ngoài vai "ke-toan". Nhờ người điều hành giao cho bàn khác.',ai:'claude-1'},
  {ten:'Tìm hợp đồng',luc:N-7200,ket_qua:'Đã lấy về: HD_A.docx',ai:'claude-1'}]}};
var DV={ds:[{tep:'t1',sha:'abc',ten:'HD_A.docx',ban:'An',n:2,tu:N-D,xem:['Điều 1. Hai bên'],khac:['+ thêm điều 3','- bỏ điều 2']},
  {tep:'t2',sha:'def',ten:'BG_B.xlsx',ban:'Binh',n:1,tu:N-2*D,xem:[],khac:[],kq:{q:'tra',ai:'Cường'}}],
 tra:[{tt:'nhan',ma:'p1'},{tt:'loi',ma:'p2',loi:'Tài liệu đã đổi bản.'}],so_lay:[{ten:'HD_A.docx',ban:'An',luc:N-60,cach:'tu-dong'},{ten:'BG_B.xlsx',ban:'Binh',luc:N-D,cach:'link'}]};
var AGT={duoc:true,sua:true,tt:{},ls:[{ma:'',ten:'',ai:'Binh',luc:N-3600,thay:{gui:true}}],luc:N,pl:{},dx:[]};
var VP=function(s){s.cong_khai=true;s.name='Công ty Mẫu';s._tuoi=30;s.models=[];
 s.phong=[{ma:'p1',ten:'Phòng Một',mau:'',noi:'brain',st:'an'},{ma:'p2',ten:'Phòng Hai',mau:'',noi:'kho',st:'an'}];
 s.staff=[{name:'NhanvienD',an:false,online:true,hoat_dong:true,lien_lac:N-30,agents:[{name:'claude-1',active:true}],inbox:2,doing:1,done:5,skills:['so-quy','bao-gia'],files:3,today:1,last:N-60,devices:[]},
  {name:'Binh',an:true,online:false,hoat_dong:true,lien_lac:N-900,agents:[{name:'',active:true},{name:'',active:true}],inbox:0,doing:0,done:0,skills:[],files:0,today:0,last:0,devices:[]},
  {name:'Cuc',an:true,online:true,hoat_dong:false,lien_lac:N-60,agents:[],inbox:0,doing:0,done:0,skills:[],files:0,today:0,last:0,devices:[]}];
 s.tram.ten='NhanvienD'};
"""
GIA_KT = ("'/api/ke-toan':KT,'/api/ke-toan/huong-dan':{chu:'# Sổ quỹ\\n## Bước 1\\n1. Mở **sổ**\\n2. Ghi `thu`\\n- Gạch <b>đầu</b>'},"
          "'/api/ke-toan/so':{moi:true,ten:'So-quy-thang-12.xlsx',mo:true},'/api/ke-toan/giai-trinh':{ok:true},'/api/mo':{ok:true},'/api/ke-toan/gui':{ok:true}")
CHUNG = "t.van_de=[];t.noi={tt:'noi'};t.tuoi=30;t.vang={tt:''};t.tro_ly=true;t.song=1;t.lo_drive=null;"
KE_TOAN = CHUNG + "t.khoa.quyen=['ke-toan'];"


def mau(t, sua='', gia=''):
    dat(t, MAU + sua, '{' + gia + '}')


def mo(t, man):
    t.tinh("(function(h){if(location.hash==='#'+h)return 0;location.hash=h;return new Promise(function(r){setTimeout(r,60)})})('man=%s')" % man)
    cho(t, 0)


def doi(t, js, han=6000, loi='hết giờ chờ'):
    """Chờ biểu thức js đúng (hỏi mỗi 50 ms, tối đa han ms); trả giá trị cuối (phần tử DOM thành True: CDP trả phần tử thành {})."""
    v = t.tinh("new Promise(function(r){var t0=Date.now();(function h(){var v;try{v=(%s);if(v&&v.nodeType)v=true}catch(e){v=null}if(v||Date.now()-t0>%d)return r(v||null);"
               "setTimeout(h,50)})()})" % (js, han))
    kiem(v, '%s: %s' % (loi, js))
    return v


def go(t, chon, gia, su='input'):
    t.tinh("(function(o){o.value=%s;o.dispatchEvent(new Event(%s,{bubbles:true}))})(document.querySelector(%s))" % (json.dumps(gia), json.dumps(su), json.dumps(chon)))
    cho(t, 30)


def nut_co(t, trong, nhan):
    return t.tinh("""(function(c){if(!c)return false;return [].some.call(c.querySelectorAll('button,a,summary,label'),function(e){
      var x=(e.getAttribute('aria-label')||e.textContent||'').replace(/\\s+/g,' ').trim();return x.indexOf(%s)===0&&e.getClientRects().length&&!e.closest('[hidden]')})})
      (document.querySelector(%s))""" % (json.dumps(nhan), json.dumps(trong)))


def co_bao(t, cau, han=6000):
    doi(t, "document.querySelector('[data-o=\"bao\"]').textContent.indexOf(%s)>=0" % json.dumps(cau), han, loi='dòng báo "%s" (đang %r)' % (cau, bao(t)))


def co_man(t, man, cau, han=6000):
    doi(t, "document.querySelector('[data-man=\"%s\"]').textContent.indexOf(%s)>=0" % (man, json.dumps(cau)), han, loi='%s có "%s"' % (man, cau))


# ---------------- M17 Sổ sách và Việc của bàn ----------------

def test_W_014_W_252_W_255_so_sach(t):
    """W-014 /api/ke-toan và lời lỗi; W-252 dòng báo mất nối; W-253 bảy ngày; W-254 hôm nay đã bỏ vào; W-255 Mở thư mục Ke-toan, thả file."""
    try:
        mau(t, KE_TOAN, GIA_KT)
        mo(t, 'so-sach')
        doi(t, "document.querySelector('[data-o=\"kt-ds\"] li')", loi='M17 chưa vẽ file hôm nay')
        m = man_chu(t, 'so-sach')
        co_trong(m, 'Sổ sách', 'Bỏ sổ sách vào đây', 'Bảy ngày qua', 'Hôm nay đã bỏ vào', 'So-quy-thang-12', 'Mở thư mục Ke-toan',
                 'Lưu thẳng file vào thư mục này cũng được: nó tự đồng bộ về máy chủ.')
        kiem(re.search(r'lúc \d\d:\d\d, 1\.234 KB', m), 'W-254: "lúc HH:MM, <KB> KB": ' + m[:300])
        n = t.tinh("(function(u){return u&&u.getAttribute('aria-label')==='Số file sổ sách bỏ vào từng ngày'?u.querySelectorAll('li').length:0})"
                   "(document.querySelector('[data-o=\"kt-tuan\"]'))")
        kiem(n == 7, 'W-253: bảy cột ngày có nhãn đọc: %r' % n)
        co_trong(t.tinh("[].map.call(document.querySelectorAll('[data-o=\"kt-tuan\"] li'),function(l){return l.getAttribute('aria-label')}).join('|')"),
                 'Hôm nay', ': 1 file', ': 3 file', 'chưa có file')
        kiem(chu(t, 'kt-tong') == '4 file', 'W-253: tổng bảy ngày: %r' % chu(t, 'kt-tong'))
        bam(t, 'Mở thư mục Ke-toan', '[data-man="so-sach"]')
        kiem([x['b'] for x in goi(t, '/api/mo')] == [{'noi': 'ke-toan'}], 'W-255: mở thư mục Ke-toan')
        kiem(not hien(t, '[data-o="kt-noi"]'), 'W-252: máy chủ ổn thì không có dòng báo mất nối')
        t.tinh("BV.soSach.tha([new File(['abc'],'So-quy.xlsx')])")
        doi(t, "(window.__goi||[]).some(function(x){return x.d==='/api/ke-toan/gui'})", loi='W-255: thả file đi /api/ke-toan/gui')
        co_bao(t, 'Đã bỏ 1 file vào sổ sách')
        mau(t, KE_TOAN + "t.noi={tt:'mat',lien_lac:N-600};t.tuoi=null;", GIA_KT)
        doi(t, "(function(e){return e&&!e.hidden&&e.getClientRects().length})(document.querySelector('[data-o=\"kt-noi\"]'))", loi='W-252: dòng báo mất nối')
        co_trong(chu(t, 'kt-noi'), 'File bạn bỏ vào vẫn nằm yên trong thư mục và tự về máy chủ khi nối được.')
        mau(t, KE_TOAN, "'/api/ke-toan':KT_RONG")
        t.tinh("BV.soSach.tai()")
        co_man(t, 'so-sach', 'Hôm nay chưa có file nào')
        mau(t, KE_TOAN, "'/api/ke-toan':{loi:'Việc này chỉ dành cho tài khoản kế toán.'}")
        t.tinh("BV.soSach.tai()")
        co_man(t, 'so-sach', 'Việc này chỉ dành cho tài khoản kế toán.')
    finally:
        bo(t)


def test_W_014_hoi_ke_toan_dung_luc(t):
    """Review B24-5 PHẢI SỬA 1: /api/ke-toan chỉ hỏi ở bàn có quyền ke-toan. Mỗi lần đọc trạng thái t.noi.luc đổi (Bàn Việc làm mới nó 15 giây
    một lần, tram/suc_khoe.py). Bàn thường: không hỏi lần nào, kể cả khi gõ thẳng #man=so-sach. Bàn kế toán, màn Sổ sách ẩn: một lần khi quyền
    đổi (để có số W-197), các lần đọc trạng thái sau đó trong 60 giây không hỏi lại."""
    nhip = ("(function(i){var n=window.__st.tram.noi=Object.assign({},window.__st.tram.noi);n.luc=Math.floor(Date.now()/1000)+i;"
            "return BV.ui.tai()})(%d)")
    try:
        mau(t, CHUNG + "t.khoa.quyen=[];", GIA_KT)          # bộ du-man là bàn kế toán: bỏ quyền cho thành bàn thường
        mo(t, 'hom-nay')
        for i in range(4):
            t.tinh(nhip % i)
            cho(t, 30)
        mo(t, 'so-sach')
        for i in range(2):
            t.tinh(nhip % (10 + i))
            cho(t, 30)
        cho(t, 100)
        n = len(goi(t, '/api/ke-toan'))
        kiem(n == 0, 'bàn không có quyền ke-toan vẫn hỏi /api/ke-toan %d lần' % n)
        mo(t, 'hom-nay')
        mau(t, KE_TOAN, GIA_KT)                             # quyền đổi: hỏi một lần (cả màn Hôm nay hỏi số của nó), số W-197 lên thanh bên
        doi(t, "document.querySelector('[data-dem=\"viec-ban\"]').textContent==='2'", loi='W-197: số trên Việc của bàn sau khi quyền đổi')
        t.tinh("window.__goi=[]")
        for i in range(4):
            t.tinh(nhip % (20 + i))
            cho(t, 30)
        cho(t, 100)
        n = len(goi(t, '/api/ke-toan'))
        kiem(n == 0, 'bàn kế toán, màn ẩn: %d lần hỏi /api/ke-toan khi chỉ noi.luc đổi (tối đa 1 lần mỗi 60 giây)' % n)
    finally:
        bo(t)


def test_W_256_W_261_giai_trinh(t):
    """W-256 thẻ Việc của bàn này; W-257 đến W-261 tiền qua ngân hàng chờ giải trình; nhãn "Thu" theo P19, giá trị gửi đi vẫn Thu."""
    try:
        mau(t, KE_TOAN, GIA_KT)
        mo(t, 'so-sach')
        doi(t, "document.querySelector('[data-o=\"nh-ds\"] li[data-nh]')", loi='M17 chưa vẽ khoản chờ')
        co_trong(man_chu(t, 'so-sach'), 'Việc của bàn này', 'Mẫu và cách làm do công ty giữ. Ai ngồi bàn này cũng làm theo đúng một cách.',
                 'Tiền qua ngân hàng chờ giải trình', '+1.500.000 đ', 'tiền vào lúc 09:15 ngày 03/12, VCB đuôi 1234', 'CK tien hang')
        kiem(chu(t, 'nh-dem') == '1 khoản', 'W-257: số khoản: %r' % chu(t, 'nh-dem'))
        tuy = t.tinh("[].map.call(document.querySelectorAll('[data-o=\"nh-ds\"] li[data-nh] select option'),function(o){return o.value+'='+o.textContent})")
        kiem('Thu=Tiền vào (Thu)' in tuy and '=Khoản này là gì?' in tuy, 'P19: nhãn "Tiền vào (Thu)", giá trị Thu: %r' % tuy)
        L = '[data-o="nh-ds"] li[data-nh]'
        bam(t, 'Ghi', L)
        kiem(bao(t) == 'Chọn khoản này là gì rồi bấm Ghi.', 'W-259: chưa chọn loại: %r' % bao(t))
        go(t, L + ' select', 'Khác', 'change')
        bam(t, 'Ghi', L)
        kiem(bao(t) == 'Loại “Khác” cần ghi chú: tiền đi đâu, cho ai, việc gì.', 'W-259: loại cần ghi chú: %r' % bao(t))
        go(t, L + ' select', 'Thu', 'change')
        go(t, L + ' input', 'tiền hàng')
        t.tinh("document.querySelector('%s input').dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}))" % L.replace("'", "\\'"))
        doi(t, "(window.__goi||[]).some(function(x){return x.d==='/api/ke-toan/giai-trinh'})", loi='W-258: Enter trong ô ghi chú là Ghi')
        kiem([x['b'] for x in goi(t, '/api/ke-toan/giai-trinh')] == [{'id': 'k1', 'loai': 'Thu', 'ghi_chu': 'tiền hàng'}], 'P19: gửi đi giá trị Thu')
        co_bao(t, 'Đã ghi. Lời giải trình tự về máy chủ.')
        co_trong(chu_o(t, '[data-o="nh-xong"]'), 'Đã giải trình trong bảy ngày qua', '1 khoản')
        t.tinh("document.querySelector('[data-o=\"nh-xong\"]').open=true")
        co_trong(chu_o(t, '[data-o="nh-xong"]'), '−200.000 đ', 'Chi hoạt động', 'mua giấy')
        bam(t, 'Sửa', '[data-o="nh-xong"]')
        doi(t, "document.querySelector('[data-o=\"nh-ds\"] li[data-nh=\"k2\"]')", loi='W-261: Sửa đưa khoản lên lại')
        # khoản đang Sửa vẫn hiện khi còn trong danh sách đã giải trình (không mất dòng đang sửa): mẫu rỗng cả hai
        mau(t, KE_TOAN, "'/api/ke-toan':Object.assign({},KT,{ngan_hang:Object.assign({},KT.ngan_hang,{cho:[],so_cho:0,xong:[]})})")
        t.tinh("BV.soSach.tai()")
        co_man(t, 'so-sach', 'Mọi khoản đã được giải trình. Có khoản mới là nó hiện ở đây.')
        mau(t, KE_TOAN, "'/api/ke-toan':KT_RONG")
        t.tinh("BV.soSach.tai()")
        co_man(t, 'so-sach', 'Chưa có khoản nào. Khi công ty nối tài khoản ngân hàng với máy chủ')
    finally:
        bo(t)


def test_W_262_W_264_quy_trinh(t):
    """W-262 tạo, mở sổ tháng này; W-263 tờ hướng dẫn (chữ trong tờ không thành mã); W-264 chưa có quy trình."""
    try:
        mau(t, KE_TOAN, GIA_KT)
        mo(t, 'so-sach')
        doi(t, "document.querySelector('[data-o=\"kt-qt\"] li')", loi='M17 chưa vẽ quy trình')
        co_trong(chu_o(t, '[data-o="kt-qt"]'), 'Sổ quỹ', 'Thu chi tiền mặt hằng ngày', 'Tạo sổ tháng này từ mẫu', 'Xem hướng dẫn')
        bam(t, 'Tạo sổ tháng này từ mẫu', '[data-o="kt-qt"]')
        co_bao(t, 'Đã tạo So-quy-thang-12.xlsx từ mẫu của công ty, nằm trong thư mục Ke-toan. Đang mở bằng Excel.')
        kiem([x['b'] for x in goi(t, '/api/ke-toan/so')] == [{'ma': 'so-quy'}], 'W-262: gửi mã quy trình')
        bam(t, 'Xem hướng dẫn', '[data-o="kt-qt"]')
        doi(t, "document.querySelector('[data-o=\"kt-qt\"] .kt-hd:not([hidden]) h3')", loi='W-263: tờ hướng dẫn')
        hd = t.tinh("(function(e){return {h3:e.querySelector('h3').textContent,b:e.querySelector('b')&&e.querySelector('b').textContent,"
                    "code:e.querySelector('code')&&e.querySelector('code').textContent,li:e.querySelectorAll('li').length,chu:e.textContent,"
                    "nut:document.querySelector('[data-o=\"kt-qt\"] [aria-expanded=\"true\"]').textContent}})(document.querySelector('[data-o=\"kt-qt\"] .kt-hd:not([hidden])'))")
        kiem(hd['h3'] == 'Bước 1' and hd['b'] == 'sổ' and hd['code'] == 'thu' and hd['li'] == 3 and '<b>đầu</b>' in hd['chu'] and hd['nut'] == 'Đóng hướng dẫn',
             'W-263: tờ hướng dẫn dựng bằng phần tử, chữ trong tờ không thành mã: %r' % hd)
        mau(t, KE_TOAN, "'/api/ke-toan':KT,'/api/ke-toan/huong-dan':{loi:'Công ty chưa có tờ hướng dẫn cho việc này.'}")
        bam(t, 'Đóng hướng dẫn', '[data-o="kt-qt"]')
        bam(t, 'Xem hướng dẫn', '[data-o="kt-qt"]')
        co_bao(t, 'Công ty chưa có tờ hướng dẫn cho việc này.')
        mau(t, KE_TOAN, "'/api/ke-toan':KT_RONG")
        t.tinh("BV.soSach.tai()")
        co_man(t, 'so-sach', 'Chưa có mẫu sổ và tờ hướng dẫn nào cho bàn kế toán.')
    finally:
        bo(t)


# ---------------- M18 Thư mục được chia sẻ ----------------

def test_W_015_W_244_W_247_chia_se(t):
    """W-015 /api/thu-muc-chung; W-244 mục thanh bên, ô tìm; W-245 lọc loại, sắp; W-246 đi vào thư mục; W-247 lấy về và hỏi /api/tra-chung."""
    D = '[data-o="ctm-ds"]'
    try:
        mau(t, CHUNG + "t.chung={so_muc:2,so_tep:5};", "'/api/thu-muc-chung':CTM,'/api/lay-chung':{ok:true,ma:'c1'},'/api/tra-chung':{tt:'da-giao',file:'Tai-lieu-nhan/Anh.jpg'}")
        kiem(not t.tinh("document.querySelector('[data-o=\"moi-man\"] a[data-den=\"chia-se\"]').hidden"), 'W-244: mục Thư mục được chia sẻ (Ctrl K, bản đồ) khi có mục chia sẻ')
        mo(t, 'chia-se')
        doi(t, "document.querySelector('[data-o=\"ctm-ds\"] button[data-ctm-di]')", loi='W-015: đọc /api/thu-muc-chung')
        co_trong(man_chu(t, 'chia-se'), 'Thư mục được chia sẻ', '(5 file)', 'máy chủ giữ bản', 'Hop dong', '3 file, máy chủ giữ qua bàn An', 'Le')
        kiem(t.tinh("document.querySelector('[data-o=\"ctm-tim\"]').placeholder") == 'Tìm theo tên file hay thư mục, gõ không dấu cũng được', 'W-244 ô tìm')
        co_trong(chu_o(t, '[data-man="chia-se"] [role="group"][aria-label="Loại file"]'), 'Tất cả 5', 'Word 1', 'Excel 1', 'PowerPoint 1', 'PDF 1', 'Ảnh 1')
        co_trong(chu_o(t, '[data-man="chia-se"] select'), 'Mới sửa trước', 'Tên A–Z')
        bam(t, 'Hop dong', D, dung=False)
        co_trong(chu_o(t, '[data-man="chia-se"] nav[aria-label="Đang ở"]'), 'Tất cả', 'Hop dong')
        co_trong(chu_o(t, D), '2026', '2 file', 'Anh.jpg', '300 KB')
        kiem(nut_co(t, '[data-man="chia-se"]', 'Lấy cả thư mục này (3 file)'), 'W-247: nút lấy cả thư mục')
        bam(t, 'Lấy về', D)
        kiem([x['b'] for x in goi(t, '/api/lay-chung')] == [{'id': 'm1', 'duong': 'Anh.jpg'}], 'W-247: lấy một file: %r' % goi(t, '/api/lay-chung'))
        kiem(bao(t) == 'Đã xin máy chủ. File về Kệ giấy tờ đã lấy về sau ít giây.', 'W-247: %r' % bao(t))
        co_bao(t, 'Đã lấy về: Anh.jpg', 8000)
        bam(t, 'Lấy cả thư mục này (3 file)', '[data-man="chia-se"]')
        kiem(goi(t, '/api/lay-chung')[-1]['b'] == {'id': 'm1', 'thu_muc': ''}, 'W-247: lấy cả thư mục')
        go(t, '[data-o="ctm-tim"]', 'khong co dau')
        co_trong(chu_o(t, D), 'Không có file nào khớp.')
        go(t, '[data-o="ctm-tim"]', 'anh')
        co_trong(chu_o(t, D), 'Anh.jpg')
        go(t, '[data-o="ctm-tim"]', '')
        bam(t, 'Excel 1', '[data-man="chia-se"] [aria-label="Loại file"]')
        kiem('BG.xlsx' in chu_o(t, D) and 'Anh.jpg' not in chu_o(t, D), 'W-245: lọc Excel')
        mau(t, CHUNG + "t.chung={so_muc:0,so_tep:0};")
        doi(t, "!(function(e){return e&&!e.hidden&&e.getClientRects().length})(document.querySelector('[data-o=\"moi-man\"] a[data-den=\"chia-se\"]'))",
            loi='W-244: không có mục chia sẻ thì không có mục ở thanh bên')
    finally:
        bo(t)


# ---------------- M19 Việc được giao ----------------

def test_W_265_W_268_viec_giao(t):
    """W-265 đến W-268; tên vai theo P18 (vai_ten có dấu, không có thì không in mã vai, review N5); C1 một việc; việc không tên ghi "(Việc chưa đặt tên)"."""
    try:
        mau(t, CHUNG + "t.khoa.quyen=[];t.viec=VG;t.tac_nhan=[{ten:'claude-1',vai:'ke-toan',vai_ten:'Kế toán',nguon:'claude',viec:'Đang chờ việc'},"
                "{ten:'claude-2',vai:'kho',nguon:'claude',viec:'Đang làm: Kiểm kho rất dài '+Array(160).join('chữ ')}];")
        mo(t, 'viec-giao')
        co_trong(man_chu(t, 'viec-giao'), 'Việc được giao', 'Trợ lý 1', 'vai Kế toán', 'Trợ lý 2', 'làm theo vai riêng', 'Đang chờ việc', 'Kiểm kho rất dài')
        kiem('claude-' not in man_chu(t, 'viec-giao') and 'vai kho' not in man_chu(t, 'viec-giao'), 'N5: không lộ mã máy, mã vai')
        ct = chu_o(t, '[data-o="vg-ct"]')
        co_trong(ct, 'Kết quả', 'Đã giao', 'Trợ lý làm', 'Người điều hành giao')
        bam(t, 'Tìm hợp đồng', '[data-o="vg-duong"]', dung=False)
        co_trong(chu_o(t, '[data-o="vg-ct"]'), 'Tìm hợp đồng', 'Trợ lý đã làm xong. Đọc kết quả bên dưới.', 'Đã lấy về: HD_A.docx', 'Kết quả có nhắc tới file HD_A.docx')
        kiem(nut_co(t, '[data-o="vg-ct"]', 'Mở thư mục làm việc'), 'C1: việc có file kết quả thì có nút mở thư mục')
        kiem(t.tinh("(function(a){return !!a&&a.getAttribute('aria-current')==='true'&&a.textContent.indexOf('Tìm hợp đồng')>=0})(document.activeElement)"),
             'review UX3B: tiêu điểm ở lại phiếu vừa chọn')
        mau(t, CHUNG + "t.khoa.quyen=[];t.viec=VG;t.tac_nhan=[{ten:'claude-1',vai:'',nguon:'claude',viec:'Đang chờ việc'}];"
                "t.lo_drive={tt:'san-sang',noi_lam:'G:\\Drive của tôi\\NhanvienD'};")
        kiem(nut_co(t, '[data-o="vg-ct"]', 'Mở thư mục đồng bộ với máy chủ'), 'FR-043: bàn đã lên Drive gọi đúng tên thư mục nút mở')
        mau(t, CHUNG + "t.khoa.quyen=[];t.tac_nhan=[{ten:'claude-1',vai:'',nguon:'claude',viec:'Đang chờ việc'}];"
                "t.viec={cho:{so:0,ds:[]},lam:{so:0,ds:[]},xong:{so:1,ds:[{ten:'Rà sổ',luc:N-60,ket_qua:Array(101).join('ab'),ai:'claude-1'}]}};")
        co_trong(chu_o(t, '[data-o="vg-ct"]'), 'ab…', 'Bàn Việc chỉ hiện đoạn đầu của kết quả.')
        mau(t, CHUNG + "t.khoa.quyen=[];t.viec=VG;t.tac_nhan=[{ten:'claude-1',vai:'ke-toan',vai_ten:'Kế toán',nguon:'claude',viec:'Đang chờ việc'},"
                "{ten:'claude-2',vai:'kho',nguon:'claude',viec:'Đang làm: Kiểm kho rất dài '+Array(160).join('chữ ')}];")   # về dữ liệu đầu bài
        t.man('hom-nay')
        t.tinh("[].filter.call(document.querySelectorAll('li.viec-giao'),function(li){return li.textContent.indexOf('Soạn báo giá khách A')>=0})[0].querySelector('a[href=\"#man=viec-giao\"]').click()")
        cho(t, 120)
        kiem((chu_o(t, '[data-o="vg-ct"] h2') or '') == 'Soạn báo giá khách A', 'C1: Mở việc ở Hôm nay mở đúng việc: %r' % chu_o(t, '[data-o="vg-ct"] h2'))
        duong = chu_o(t, '[data-o="vg-duong"][aria-label="Đường việc"]')
        co_trong(duong, 'Đang chờ tới lượt · 1', 'Trợ lý đang làm · 0', 'Vừa xong · 2', 'Soạn báo giá khách A', '(Việc chưa đặt tên)',
                 'Trợ lý đang làm việc nào thì phiếu nằm ở đây.', 'Không làm: việc này ngoài vai "ke-toan".', 'Đã lấy về: HD_A.docx')
        kiem('việc không có tiêu đề' not in duong, 'việc không tên dùng chữ mới')
        n = t.tinh("[].filter.call(document.querySelectorAll('[data-o=\"vg-tl\"] button[aria-expanded]'),function(b){return !b.hidden&&b.getClientRects().length}).length")
        kiem(n == 1, 'W-266: một nút Xem cả việc cho việc dài quá hai dòng: %r' % n)
        bam(t, 'Xem cả việc', '[data-o="vg-tl"]')
        kiem(nut_co(t, '[data-o="vg-tl"]', 'Thu gọn'), 'W-266: Xem cả việc đổi thành Thu gọn')
        mau(t, CHUNG + "t.khoa.quyen=[];t.viec={cho:{so:0,ds:[]},lam:{so:0,ds:[]},xong:{so:0,ds:[]}};t.tac_nhan=[];t.tro_ly=false;")
        co_man(t, 'viec-giao', 'Chưa có việc nào chờ. Thảnh thơi!')
        co_trong(man_chu(t, 'viec-giao'), 'Trợ lý tự nhận và làm, bạn không phải làm gì.', 'Chưa có trợ lý', 'Máy này chưa có Claude Code.',
                 'Việc xong về đây, kèm kết quả.')
        mau(t, CHUNG + "t.khoa.quyen=[];t.viec=VG;t.tac_nhan=[];t.tro_ly=true;")
        co_man(t, 'viec-giao', 'Bàn Việc chưa mở trợ lý nào trên máy này.')
        bam(t, 'Soạn báo giá khách A', '[data-o="vg-duong"]', dung=False)
        co_trong(chu_o(t, '[data-o="vg-ct"]'), 'Máy này chưa có trợ lý nên việc nằm chờ.', 'vừa giao')
        kiem('Trợ lý làm xong việc trước' not in chu_o(t, '[data-o="vg-ct"]'), 'review UX3B: không hứa trợ lý tự nhận khi máy chưa có trợ lý')
    finally:
        bo(t)


# ---------------- M20 An Giang ----------------

def _ag_mo(t, sua='true'):
    mau(t, CHUNG + "t.an_giang=Object.assign({},AGT,{sua:%s});" % sua, "'/api/an-giang/sua':{ok:true}")
    mo(t, 'an-giang')
    doi(t, "document.querySelector('[data-man=\"an-giang\"] svg path[data-ag-ma]')", han=8000, loi='W-271: hình các xã từ /an-giang.json')


def test_W_269_W_272_an_giang(t):
    """W-269 lọc, tìm, Xuất CSV; W-270 đề xuất; W-271 bản đồ không ô ảnh nền (R-17); W-272 danh sách xã."""
    A = '[data-man="an-giang"]'
    try:
        _ag_mo(t)
        co_trong(man_chu(t, 'an-giang'), 'An Giang', 'Xuất CSV', 'Chưa gửi', 'Đã gửi email', 'Đã chốt hợp đồng', 'Rạch Giá', 'OpenStreetMap',
                 'Bấm một xã trên bản đồ hay trong danh sách để ghi đã gửi email, chốt hợp đồng, số điện thoại và ghi chú.')
        co_trong(chu_o(t, A + ' [role="group"][aria-label="Lọc theo trạng thái"]'), 'Tất cả', 'Chưa gửi', 'Đã gửi', 'Đã chốt', 'Thiếu email')
        kiem(t.tinh("document.querySelector('[data-man=\"an-giang\"] input[type=search]').placeholder") == 'Tên xã, phường, email, ghi chú', 'W-269 ô tìm')
        lk = t.tinh("[].map.call(document.querySelectorAll('[data-man=\"an-giang\"] a[href^=\"http\"]'),function(a){return [a.href,a.target,a.rel]})")
        kiem(lk == [['https://www.openstreetmap.org/copyright', '_blank', 'noopener']], 'W-271: liên kết ghi công duy nhất: %r' % lk)
        ngoai = t.tinh("performance.getEntriesByType('resource').map(function(e){return e.name}).filter(function(u){return !/^https?:\\/\\/(127\\.0\\.0\\.1|localhost)[:/]/.test(u)&&!/^(data|blob):/.test(u)})")
        kiem(ngoai == [], 'W-271: không yêu cầu nào ngoài máy này: %r' % ngoai)
        kiem(t.tinh("!document.querySelector('[data-man=\"an-giang\"] svg image')"), 'W-271: không ô ảnh nền')
        vb = lambda: [float(x) for x in t.tinh("document.querySelector('[data-man=\"an-giang\"] svg:has(path[data-ag-ma])').getAttribute('viewBox')").split()]  # noqa: E731
        v0 = vb()
        bam(t, 'Phóng to', A)
        v1 = vb()
        kiem(v1[2] < v0[2], 'W-271 Phóng to: %s -> %s' % (v0, v1))
        bam(t, 'Thu nhỏ', A)
        kiem(vb()[2] > v1[2], 'W-271 Thu nhỏ')
        t.tinh("document.querySelector('[data-man=\"an-giang\"] svg:has(path[data-ag-ma])').dispatchEvent(new WheelEvent('wheel',{deltaY:-100,clientX:300,clientY:300,bubbles:true,cancelable:true}))")
        cho(t, 30)
        v2 = vb()
        kiem(v2[2] < v0[2] * 1.01 or v2 != v1, 'W-271: lăn chuột phóng')
        b = t.tinh("(function(s){var r=s.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})(document.querySelector('[data-man=\"an-giang\"] svg:has(path[data-ag-ma])'))")
        for ty, x in (('mousePressed', 0), ('mouseMoved', 30), ('mouseMoved', 60), ('mouseReleased', 60)):
            t.td.gui('Input.dispatchMouseEvent', type=ty, x=b[0] + x, y=b[1], button='left', buttons=1 if ty != 'mouseReleased' else 0, clickCount=1)
        cho(t, 30)
        kiem(vb()[0] != v2[0], 'W-271: kéo để dời bản đồ: %s -> %s' % (v2, vb()))
        bam(t, 'Xem cả tỉnh', A)
        kiem(vb() == v0, 'W-271 Xem cả tỉnh: %s' % vb())
        bam(t, 'Chưa gửi', A + ' [aria-label="Lọc theo trạng thái"]', dung=False)
        kiem(t.tinh("document.querySelector('[data-ag-loc=\"cho\"]').getAttribute('aria-pressed')") == 'true', 'W-269 lọc Chưa gửi')
        go(t, A + ' input[type=search]', 'khong co xa nay')
        co_trong(chu_o(t, A + ' [aria-label="Danh sách xã"]'), 'Không có xã nào khớp.')
        go(t, A + ' input[type=search]', '')
        bam(t, 'Tất cả', A + ' [aria-label="Lọc theo trạng thái"]', dung=False)
        dl = t.tinh("new Promise(function(r){var c=HTMLAnchorElement.prototype.click;HTMLAnchorElement.prototype.click=function(){HTMLAnchorElement.prototype.click=c;r(this.download)};"
                    "document.querySelector('[data-man=\"an-giang\"] [data-ag-csv]').click();setTimeout(function(){r(null)},500)})")
        kiem(dl and dl.startswith('An Giang Tất cả ') and dl.endswith('.csv'), 'W-269: Xuất CSV: %r' % dl)
        mau(t, CHUNG + "t.an_giang=Object.assign({},AGT,{dx:[{ma:'d1',tieu:'Gửi lại email',goi_y:'Đã quá 7 ngày',muc:'cao',xa:[]}]});")
        doi(t, "document.querySelector('[data-ag-dx=\"d1\"]')", loi='W-270: đề xuất của máy chủ')
        co_trong(chu_o(t, A + ' [aria-label="Máy chủ đề xuất"]'), 'Gửi lại email', 'Đã quá 7 ngày')
        t.tinh("document.querySelector('[data-ag-dx=\"d1\"]').click()")
        cho(t, 30)
        kiem(t.tinh("document.querySelector('[data-ag-dx=\"d1\"]').getAttribute('aria-pressed')") == 'true', 'W-270: bấm đề xuất thì lọc theo đề xuất')
    finally:
        bo(t)


def test_W_269_csv_khong_cong_thuc(t):
    """Review B24-5 PHẢI SỬA 2 (an-giang.js, hàm csv): ô bắt đầu bằng = + - @ thêm dấu ' ở đầu để Excel không chạy thành công thức; dấu " nhân đôi.
    Đọc chữ của tệp CSV qua Blob (thay tạm URL.createObjectURL), không tải tệp."""
    A = '[data-man="an-giang"]'
    try:
        _ag_mo(t)
        ma = t.tinh("document.querySelector('[data-man=\"an-giang\"] svg path[data-ag-ma]').dataset.agMa")
        tt = json.dumps({ma: {'ghi': '=1+1', 'dt': '+84 912', 'hen': '-1', 'ai': '@Bình "Bé"'}})
        mau(t, CHUNG + "t.an_giang=Object.assign({},AGT,{tt:%s});" % tt, "'/api/an-giang/sua':{ok:true}")
        go(t, A + ' input[type=search]', '')
        bam(t, 'Tất cả', A + ' [aria-label="Lọc theo trạng thái"]', dung=False)
        csv = t.tinh("""new Promise(function(r){var u=URL.createObjectURL,c=HTMLAnchorElement.prototype.click;
          URL.createObjectURL=function(b){URL.createObjectURL=u;b.text().then(r);return u.call(URL,b)};
          HTMLAnchorElement.prototype.click=function(){HTMLAnchorElement.prototype.click=c};
          document.querySelector('[data-man="an-giang"] [data-ag-csv]').click();setTimeout(function(){r(null)},1500)})""")
        kiem(csv, 'Xuất CSV không tạo tệp')
        for o in ('"\'=1+1"', '"\'+84 912"', '"\'-1"', '"\'@Bình ""Bé"""'):
            kiem(o in csv, 'CSV thiếu ô đã chặn công thức %s' % o)
        for o in ('"=1+1"', '"+84 912"', '"-1"', '"@Bình'):
            kiem(o not in csv, 'CSV còn ô thành công thức khi mở bằng Excel: %s' % o)
    finally:
        bo(t)


def test_W_273_W_276_xa(t):
    """W-273 thẻ xã; W-274 sửa và Lưu (/api/an-giang/sua); W-275 chỉ xem; W-276 Ai vừa sửa gì."""
    A = '[data-man="an-giang"]'
    try:
        _ag_mo(t)
        t.tinh("document.querySelector('[data-man=\"an-giang\"] [aria-label=\"Danh sách xã\"] button[data-ag-ma]').click()")
        cho(t, 30)
        co_trong(chu_o(t, A + ' .ag-the'), 'Đã gửi email', 'Đã chốt hợp đồng', 'Xã từ chối', 'Liên hệ lần cuối', 'Hôm nay', 'Hẹn liên hệ lại',
                 'Số điện thoại liên hệ', 'Email (khi danh sách thiếu hay sai)', 'Ghi chú', 'Lưu')
        kiem(nut_co(t, A + ' .ag-the', 'Đóng'), 'W-273: nút Đóng')
        go(t, A + ' .ag-the [data-ag-f="dt"]', '0296 3841 234')
        bam(t, 'Lưu', A + ' .ag-the')
        g = goi(t, '/api/an-giang/sua')
        kiem(g and g[-1]['b']['thay'] == {'dt': '0296 3841 234'}, 'W-274: Lưu gửi phần đổi: %r' % g)
        co_bao(t, 'Đã lưu. Máy chủ ghi vào sổ trong vài giây.')
        t.tinh("document.querySelector('[data-man=\"an-giang\"] details.ag-ls').open=true")
        co_trong(chu_o(t, A + ' details.ag-ls'), 'Ai vừa sửa gì', 'Binh', 'đánh dấu đã gửi email')
        _ag_mo(t, 'false')
        t.tinh("document.querySelector('[data-man=\"an-giang\"] [aria-label=\"Danh sách xã\"] button[data-ag-ma]').click()")
        cho(t, 30)
        co_trong(chu_o(t, A + ' .ag-the'), 'Bàn này chỉ được xem. Muốn sửa thì nhờ người điều hành cho phép.')
        kiem(t.tinh("document.querySelector('[data-man=\"an-giang\"] .ag-the [data-ag-f=\"gui\"]').disabled"), 'W-275: chỉ xem thì ô khoá')
    finally:
        bo(t)


# ---------------- M35 Duyệt tài liệu (W-346), M02 bàn tự đăng ký (W-350) ----------------

def test_W_346_duyet_tai_lieu(t):
    try:
        mau(t, CHUNG + "t.duyet=DV;", "'/api/duyet':{ok:true}")
        kiem(not t.tinh("document.querySelector('[data-o=\"moi-man\"] a[data-den=\"duyet\"]').hidden"), 'W-346: mục Duyệt tài liệu khi bàn được giao duyệt')
        mo(t, 'duyet')
        co_trong(man_chu(t, 'duyet'), 'Duyệt tài liệu', 'Tài liệu các bàn đặt trong ngăn Chờ duyệt trên Drive.', 'Chờ duyệt (2)', 'HD_A.docx', 'bàn An, bản 2',
                 'đã trả lại (Cường)', 'Phiếu vừa gửi', 'Máy chủ đã ghi', 'Máy chủ không nhận', 'Tài liệu đã đổi bản.', 'Ai lấy tài liệu nào', 'Tự động', 'Theo link')
        t.tinh("document.querySelectorAll('[data-man=\"duyet\"] details').forEach(function(d){d.open=true})")
        co_trong(man_chu(t, 'duyet'), 'Xem trước', 'Điều 1. Hai bên', 'Khác bản trước', '+ thêm điều 3', 'Không xem trước được loại file này; mở bản trên Drive để xem.')
        t.tinh("document.querySelector('[data-man=\"duyet\"] [data-dv=\"tra\"]').click()")
        cho(t, 30)
        kiem(bao(t) == 'Ghi lý do trả lại, ít nhất 3 ký tự.', 'W-346: lý do ngắn: %r' % bao(t))
        t.tinh("document.querySelector('[data-man=\"duyet\"] [data-dv=\"duyet\"]').click()")
        doi(t, "(window.__goi||[]).some(function(x){return x.d==='/api/duyet'})", loi='W-346 Duyệt')
        kiem(goi(t, '/api/duyet')[0]['b'] == {'lenh': 'duyet', 'tep': 't1', 'sha': 'abc', 'ly': ''}, 'W-346: phiếu duyệt: %r' % goi(t, '/api/duyet'))
        co_bao(t, 'Đã gửi phiếu duyệt. Máy chủ ghi sổ trong ít phút.')
        go(t, '[data-man="duyet"] select', 'Binh', 'change')
        kiem('BG_B.xlsx' in chu_o(t, '[data-o="sl-ds"]') and 'HD_A' not in chu_o(t, '[data-o="sl-ds"]'), 'W-346: lọc sổ theo bàn')
        ng = t.tinh("[].map.call(document.querySelectorAll('[data-man=\"duyet\"] [data-sl=\"ngay\"] option'),function(o){return o.textContent})")
        kiem(ng[0] == 'Mọi ngày' and len(ng) > 1 and all(re.match(r'^\d\d/\d\d/\d{4}$', x) for x in ng[1:]), 'review N5: ô ngày ghi dd/mm/yyyy: %r' % ng)
        mau(t, CHUNG + "t.duyet=null;")
        co_man(t, 'duyet', 'Bàn này không được giao duyệt tài liệu.')
        kiem(t.tinh("document.querySelector('[data-o=\"moi-man\"] a[data-den=\"duyet\"]').hidden"), 'W-346: bàn không được giao duyệt thì không có mục')
    finally:
        bo(t)


def test_W_350_tu_dang_ky(t):
    """Màn khoá của bàn tự đăng ký chưa có mật khẩu (khoa.tu_dat, B36): ẩn ô mật khẩu, nút Vào gửi /api/dang-nhap không mật khẩu."""
    # giữ lời hỏi /api/state suốt ca (như W-328): lời hỏi thật rơi giữa lúc vẽ màn khoá giả và lúc bấm Vào là đè màn khoá
    t.tinh(r"""(function(){var s=JSON.parse(JSON.stringify(BV.ui.s));s.tram.khoa={can:true,co_tk:true,tu_dat:true,ten:''};
      window.__fk=window.fetch;window.__goi=[];window.fetch=function(u,o){if(String(u)==='/api/dang-nhap'){window.__goi.push({d:'/api/dang-nhap',b:JSON.parse(o.body)});
        return Promise.resolve(new Response(JSON.stringify({loi:'thử'})))}
        if(String(u).split('?')[0]==='/api/state')return new Promise(function(){});return window.__fk.apply(window,arguments)};
      BV.ui.moc.forEach(function(f){f(s)})})()""")
    try:
        cho(t, 30)
        co_trong(chu(t, 'khoa-dan'), 'Bàn này tự đăng ký bằng Gmail công ty và chưa có mật khẩu. Bấm Vào, rồi viết tên của bạn và đặt mật khẩu.')
        kiem(not hien(t, '[data-o="khoa-mk"]') and not hien(t, '[data-o="khoa-l-mk"]'), 'W-350: ẩn ô mật khẩu')
        kiem(chu(t, 'khoa-nut') == 'Vào', 'W-350: nút Vào: %r' % chu(t, 'khoa-nut'))
        t.tinh("document.querySelector('[data-o=\"khoa-nut\"]').click()")
        doi(t, "(window.__goi||[]).length", loi='W-350: Vào gửi /api/dang-nhap')
        kiem(goi(t, '/api/dang-nhap')[0]['b'] == {'mat_khau': ''}, 'W-350: không mật khẩu: %r' % goi(t, '/api/dang-nhap'))
    finally:
        t.tinh("if(window.__fk){window.fetch=window.__fk;delete window.__fk}var s=JSON.parse(JSON.stringify(BV.ui.s));BV.ui.moc.forEach(function(f){f(s)});BV.ui.tai()")
        cho(t, 0)


# ---------------- hai chế độ phụ (không WebGL, giảm chuyển động) của M17 đến M20, M35 ----------------

def test_M17_M35_hai_che_do_phu(t):
    """Ca nhẹ ở lần mở khong-webgl và giam: mỗi màn có phần chính; các màn này không dùng WebGL."""
    try:
        mau(t, KE_TOAN + "t.chung={so_muc:2,so_tep:5};t.viec=VG;t.duyet=DV;t.an_giang=AGT;", GIA_KT + ",'/api/thu-muc-chung':CTM")
        for man, chon, cau in (('so-sach', '[data-o="kt-ds"] li', 'Bảy ngày qua'), ('chia-se', '[data-o="ctm-ds"] button', 'Thư mục được chia sẻ'),
                               ('viec-giao', '[data-o="vg-duong"]', 'Vừa xong · 2'), ('an-giang', 'svg path[data-ag-ma]', 'Xuất CSV'),
                               ('duyet', '[data-dv]', 'Chờ duyệt (2)')):
            mo(t, man)
            doi(t, "document.querySelector(%s)" % json.dumps('[data-man="%s"] %s' % (man, chon)), han=8000, loi='%s (%s)' % (man, t.che_do))
            co_man(t, man, cau)
    finally:
        bo(t)


# ---------------- M21 Văn phòng ----------------

def vp(t):
    return t.tinh("JSON.parse(JSON.stringify((window.__bvThu||{}).vp||null))") or {}


def _vp_mo(t):
    """Mở M21 với văn phòng mẫu. Theo chế độ của khung: thuong, giam là dạng 3D; khong-webgl là dạng phẳng.

    P8 cộng dồn các cửa sổ chậm qua mọi ca trên cùng một trang. Trên CI (bộ vẽ phần mềm, chừng 20 khung/giây) các ca có chuyển động
    (bay, Tham quan, Tự xoay) cộng lại đủ 5 cửa sổ chậm nên 3D tự tắt đúng như máy yếu thật, và các ca 3D sau đó thấy dạng phẳng (CI #272).
    Mỗi ca 3D bắt đầu P8 mới (BV.canh.p8Lai, không tải lại trang), để số cửa sổ chậm của ca trước không làm 3D tắt giữa ca này (CI #272
    W-318). Chỉ khi 3D đã tắt vì máy yếu mới tải lại trang. Lý do tắt khác vẫn HỎNG ở kiểm dạng dưới đây."""
    if t.che_do in ('thuong', 'giam'):
        if t.tinh("(BV.canh.tt()||{}).tat") == 'may-yeu':
            t.td.tai_lai()
        t.tinh("BV.canh.p8Lai()")
    if t.che_do == 'thuong':
        t.td.gui('Emulation.setEmulatedMedia', features=[{'name': 'prefers-reduced-motion', 'value': 'no-preference'}])
    mau(t, CHUNG + "VP(s);")
    mo(t, 'van-phong')
    can = '3d' if t.che_do in ('thuong', 'giam') else 'phang'
    d = doi(t, "window.__bvThu&&window.__bvThu.vp&&window.__bvThu.vp.dang", han=10000, loi='M21 chưa ghi __bvThu.vp')
    kiem(d == can, 'M21 ở chế độ %s phải là dạng %s, đang %r' % (t.che_do, can, d))


def _bam_vp(t, lam):
    ok = t.tinh("(function(b){if(!b||b.hidden||b.closest('[hidden]')||!b.getClientRects().length)return false;b.click();return true})"
                "(document.querySelector('[data-man=\"van-phong\"] [data-lam=\"%s\"]'))" % lam)
    kiem(ok, 'M21: thiếu nút %s' % lam)
    cho(t, 30)


def _khu(t, k):
    ok = t.tinh("(function(b){if(!b||!b.getClientRects().length)return false;b.click();return true})(document.querySelector('[data-o=\"vp-khu\"] [data-khu=\"%s\"]'))" % k)
    kiem(ok, 'M21: thiếu nút khu %s' % k)
    cho(t, 30)


def _muc(t, ma, trong='[data-man="van-phong"]'):
    ok = t.tinh("(function(b){if(!b)return false;b.click();return true})(document.querySelector(%s))" % json.dumps('%s [data-vp-muc="%s"]' % (trong, ma)))
    kiem(ok, 'M21: thiếu nút mục %s trong %s' % (ma, trong))
    cho(t, 30)


def _cho_yen(t):
    """Chờ máy quay bay xong (vp.khoang và vp.goc thôi đổi)."""
    t.tinh("new Promise(function(r){var a=null,n=0,t0=Date.now();(function h(){var v=window.__bvThu.vp,k=v.khoang+'|'+v.goc;n=k===a?n+1:0;a=k;"
           "if(n>=3||Date.now()-t0>4000)return r();setTimeout(h,60)})()})")


def _keo(t, dx, chon='[data-o="vp-canh"]'):
    b = t.tinh("(function(s){var r=s.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})(document.querySelector(%s))" % json.dumps(chon))
    for ty, x in (('mousePressed', 0), ('mouseMoved', dx * 0.4), ('mouseMoved', dx), ('mouseReleased', dx)):
        t.td.gui('Input.dispatchMouseEvent', type=ty, x=b[0] + x, y=b[1], button='left', buttons=1 if ty != 'mouseReleased' else 0, clickCount=1)
    cho(t, 60)
    return b


def test_W_199_W_233_W_321_vp_chung(t):
    """W-199 mục Sơ đồ văn phòng ở menu tài khoản, tiêu điểm về tiêu đề; W-233 mở từ Hôm nay một thao tác: Ctrl K, gõ "Sơ đồ", Enter (lệnh anh
    Cường 07:17: mục ít dùng vào menu tài khoản và Ctrl K); W-321 không có phần của trang điều hành."""
    try:
        mau(t, CHUNG + "VP(s);")
        mo(t, 'hom-nay')
        a = '[data-o="moi-man"] a[data-den="van-phong"]'      # lượt 3 mục 6: Sơ đồ văn phòng ở menu tài khoản (mở menu rồi bấm)
        t.tinh("(function(b){if(b.getAttribute('aria-expanded')!=='true')b.click()})(document.querySelector('[data-o=\"nut-nguoi\"]'))")
        kiem(hien(t, a) and chu_o(t, a) == 'Sơ đồ văn phòng', 'W-199: mục "Sơ đồ văn phòng" ở thanh bên: %r' % chu_o(t, a))
        t.tinh("document.querySelector(%s).click()" % json.dumps(a))
        doi(t, "location.hash==='#man=van-phong'&&!document.querySelector('[data-man=\"van-phong\"]').hidden", loi='W-199: mục menu mở M21')
        mo(t, 'hom-nay')
        t.tinh("document.dispatchEvent(new KeyboardEvent('keydown',{key:'k',ctrlKey:true,bubbles:true,cancelable:true}))")
        t.tinh("(function(o){o.value='Sơ đồ';o.dispatchEvent(new Event('input',{bubbles:true}))})(document.querySelector('[data-o=\"o-tim\"]'))")
        cho(t, 100)
        t.phim('Enter')
        doi(t, "location.hash==='#man=van-phong'&&!document.querySelector('[data-man=\"van-phong\"]').hidden", loi='W-233: Ctrl K, "Sơ đồ", Enter mở M21')
        doi(t, "document.activeElement&&document.activeElement.tagName==='H1'&&!!document.activeElement.closest('[data-man=\"van-phong\"]')", loi='W-199: tiêu điểm về tiêu đề')
        m = man_chu(t, 'van-phong')
        for c in ('Tốc độ', 'Giờ trong ngày', 'Thử tình huống', 'Định kỳ', 'AI tài liệu', 'Báo cáo điều hành'):
            kiem(c not in m, 'W-321: M21 không có "%s"' % c)
        dau = t.tinh("[].map.call(document.querySelectorAll('[data-man=\"van-phong\"] h1,[data-man=\"van-phong\"] h2,[data-man=\"van-phong\"] h3,[data-man=\"van-phong\"] button'),"
                     "function(e){return e.textContent.trim()})")
        kiem(not [x for x in dau if x in ('Tài liệu', 'Kỹ năng')], 'W-321: không mục Tài liệu, Kỹ năng: %r' % dau)
    finally:
        bo(t)


def test_W_315_W_317_W_320_vp_chon(t):
    """W-315 chọn sẵn bàn của mình sau 0,6 giây; W-317 bốn nút khu, không AI Lab; W-320 ô chi tiết bàn mình, bàn khác, không chia sẻ, Không rõ; W-332 không nút."""
    try:
        _vp_mo(t)
        doi(t, "window.__bvThu.vp.chon==='ban:NhanvienD'", han=3000, loi='W-315: chọn sẵn bàn của mình')
        khu = t.tinh("[].map.call(document.querySelectorAll('[data-o=\"vp-khu\"] [data-khu]'),function(b){return [b.dataset.khu,b.textContent.replace(/\\s+/g,' ').trim()]})")
        kiem([k for k, _ in khu] == ['all', 'dh', 'kho', 'lv'], 'W-317: đúng bốn nút khu, không AI Lab: %r' % khu)
        kiem(all(x.startswith(n) for (_, x), n in zip(khu, ('Toàn cảnh', 'Điều hành', 'Kho và hạ tầng', 'Khu làm việc'))), 'W-317 chữ: %r' % khu)
        ct = chu(t, 'vp-ct')
        co_trong(ct, 'NhanvienD', 'Đang kết nối', 'Bàn Việc đang mở', 'claude-1', '2 việc chờ', '1 đang làm', '5 đã xong', 'so-quy', 'bao-gia')
        for c in ('Đưa thành kỹ năng chung', 'Cập nhật bản chung'):
            kiem(c not in ct, 'W-332: không có "%s"' % c)
        kiem(t.tinh("!document.querySelector('[data-o=\"vp-ct\"] input,[data-o=\"vp-ct\"] form,[data-o=\"vp-ct\"] textarea')"), 'W-320: không biểu mẫu, tải lên')
        nut = t.tinh("[].map.call(document.querySelectorAll('[data-o=\"vp-ct\"] button'),function(b){return b.textContent.trim()})")
        kiem(nut == ['Theo dõi'], 'W-320: chỉ nút Theo dõi ở ô chi tiết bàn: %r' % nut)
        _muc(t, 'ban:Binh')
        ct = chu(t, 'vp-ct')
        co_trong(ct, 'Binh', 'Mất kết nối', '2 trợ lý')
        kiem('so-quy' not in ct and 'việc chờ' not in ct, 'W-320: bàn khác chỉ kết nối, hoạt động, số trợ lý: %s' % ct)
        _muc(t, 'phong:p1')
        co_trong(chu(t, 'vp-ct'), 'Phòng Một', 'không chia sẻ')
        _muc(t, 'cty')
        co_trong(chu(t, 'vp-ct'), 'Công ty Mẫu')
        mau(t, CHUNG + "VP(s);s._tuoi=900;")
        cho(t, 200)
        _muc(t, 'ban:Cuc')
        co_trong(chu(t, 'vp-ct'), 'Cuc', 'Không rõ')
        mau(t, CHUNG + "VP(s);s.cong_khai=false;s.name='';s.staff=[s.staff[0]];s.phong=[];")
        cho(t, 200)
        _muc(t, 'cty')
        co_trong(chu(t, 'vp-ct'), 'Toà Điều hành')
    finally:
        bo(t)


def test_W_315_vp_canh_3d(t):
    """W-315 dạng 3D: ô cảnh có nhãn truy cập kể các khu, canvas aria-hidden không nhận chuột, dòng gợi ý; kéo đổi góc; lăn đổi khoảng; bấm đúp bay tới."""
    try:
        _vp_mo(t)
        o = t.tinh("""(function(o){var c=o&&o.querySelector('canvas');return o&&{tab:o.tabIndex,role:o.getAttribute('role'),nhan:o.getAttribute('aria-label'),
          an:c&&c.getAttribute('aria-hidden'),pe:c&&getComputedStyle(c).pointerEvents}})(document.querySelector('[data-o="vp-canh"]'))""")
        kiem(o and o['tab'] == 0 and o['role'] == 'group' and o['an'] == 'true' and o['pe'] == 'none', 'W-315: ô cảnh và canvas: %r' % o)
        co_trong(o['nhan'], 'Văn phòng 3D của công ty nhìn từ trên xuống:', 'Điều hành, Kho và hạ tầng, Khu làm việc', 'Sơ đồ công ty ở dưới có đủ các mục.')
        kiem(chu(t, 'vp-goi-y') == 'Kéo để xoay, cuộn để phóng. Bấm một phòng hay một bàn để xem, bấm đúp để tới gần.', 'W-315 gợi ý: %r' % chu(t, 'vp-goi-y'))
        _cho_yen(t)
        g0, k0 = vp(t)['goc'], vp(t)['khoang']
        b = _keo(t, 100)
        kiem(abs(vp(t)['goc'] - g0) > 0.05, 'W-315: kéo 100 điểm ảnh đổi góc: %r -> %r' % (g0, vp(t)['goc']))
        t.td.gui('Input.dispatchMouseEvent', type='mouseWheel', x=b[0], y=b[1], deltaX=0, deltaY=-300)
        cho(t, 150)
        _cho_yen(t)
        kiem(vp(t)['khoang'] < k0, 'W-315: lăn để phóng: %r -> %r' % (k0, vp(t)['khoang']))
        _muc(t, 'ban:Binh')
        _cho_yen(t)
        _bam_vp(t, 'vp-nho')
        _bam_vp(t, 'vp-nho')
        _cho_yen(t)
        k1 = vp(t)['khoang']
        t.tinh("document.querySelector('[data-o=\"vp-canh\"]').dispatchEvent(new MouseEvent('dblclick',{bubbles:true,clientX:%d,clientY:%d}))" % (b[0], b[1]))
        _cho_yen(t)
        kiem(vp(t)['chon'] and vp(t)['khoang'] < k1 * 0.8, 'W-315: bấm đúp bay tới mục: %r -> %r' % (k1, vp(t)))
    finally:
        bo(t)


def _toan_man(t):
    t.tinh(r"""(function(){window.__tm=[];var el=null;Object.defineProperty(document,'fullscreenElement',{configurable:true,get:function(){return el}});
      Element.prototype.requestFullscreen=function(){el=this;window.__tm.push('vao:'+(this.dataset.o||'')+':'+!!this.querySelector('[data-o="vp-ct"]'));
        document.dispatchEvent(new Event('fullscreenchange'));return Promise.resolve()};
      document.exitFullscreen=function(){el=null;window.__tm.push('ra');document.dispatchEvent(new Event('fullscreenchange'));return Promise.resolve()}})()""")
    try:
        _bam_vp(t, 'vp-full')
        _bam_vp(t, 'vp-full')
        kiem(t.tinh("window.__tm") == ['vao:vp:true', 'ra'], 'W-316 Toàn màn hình (cả khung, có ô chi tiết), bấm lại thì thoát: %r' % t.tinh("window.__tm"))
    finally:
        t.tinh("delete document.fullscreenElement")


def test_W_316_vp_toan_man(t):
    """W-316 "Toàn màn hình": đưa cả khung M21 (có ô chi tiết) ra toàn màn hình; bấm lại thì thoát. Trang thử ghi lại lời gọi."""
    try:
        _vp_mo(t)
        _toan_man(t)
    finally:
        bo(t)


def _vp_he(t, lam, he):
    _vp_mo(t)
    _cho_yen(t)
    k0 = vp(t)['khoang']
    _bam_vp(t, lam)
    _cho_yen(t)
    k1 = vp(t)['khoang']
    kiem(abs(k1 - k0 * he) < k0 * 0.03, '%s: khoảng × %s: %r -> %r' % (lam, he, k0, k1))


def test_W_316_vp_phong_to(t):
    try:
        _vp_he(t, 'vp-to', 0.78)
    finally:
        bo(t)


def test_W_316_vp_thu_nho(t):
    try:
        _vp_he(t, 'vp-nho', 1.28)
    finally:
        bo(t)


def test_W_316_vp_tham_quan(t):
    """"Tham quan": aria-pressed, chữ "Dừng tham quan", đổi mục mỗi 6,5 giây; bấm lại thì dừng."""
    try:
        _vp_mo(t)
        _muc(t, 'ban:Cuc')   # không phải mục đầu: ca trước trên cùng trang có thể để lại mục đầu đang chọn
        c0 = vp(t)['chon']
        hen_giu(t, 6500)        # hẹn lặp 6,5 giây của Tham quan do ca bấm, không chờ thật
        _bam_vp(t, 'vp-tq')
        b = "document.querySelector('[data-lam=\"vp-tq\"]')"
        kiem(t.tinh(b + ".getAttribute('aria-pressed')") == 'true' and t.tinh(b + ".textContent.trim()") == 'Dừng tham quan' and vp(t)['tham_quan'],
             'W-316 Tham quan bật')
        c1 = vp(t)['chon']
        kiem(c1 and c1 != c0, 'W-316: Tham quan bắt đầu từ mục đầu: %r -> %r' % (c0, c1))
        kiem(hen_chay(t, 6500) == 1, 'W-316: Tham quan không hẹn đổi mục mỗi 6,5 giây')
        doi(t, "window.__bvThu.vp.chon!==%s" % json.dumps(c1), han=2000, loi='W-316: tham quan đổi mục sau 6,5 giây')
        _bam_vp(t, 'vp-tq')
        kiem(t.tinh(b + ".getAttribute('aria-pressed')") == 'false' and t.tinh(b + ".textContent.trim()") == 'Tham quan' and not vp(t)['tham_quan'], 'W-316 Tham quan dừng')
        kiem(not t.tinh("(window.__hen||[]).length"), 'W-316: dừng tham quan mà hẹn đổi mục còn chạy')
    finally:
        hen_tra(t)
        bo(t)


def test_W_316_vp_tu_xoay(t):
    try:
        _vp_mo(t)
        _cho_yen(t)
        g0 = vp(t)['goc']
        if t.che_do == 'giam':
            hen_giu(t, 3000)    # giảm chuyển động: hẹn bước 45 độ mỗi 3 giây do ca bấm, không chờ thật
        _bam_vp(t, 'vp-xoay')
        kiem(t.tinh("document.querySelector('[data-lam=\"vp-xoay\"]').getAttribute('aria-pressed')") == 'true' and vp(t)['tu_xoay'], 'W-316 Tự xoay bật')
        if t.che_do == 'giam':
            kiem(hen_chay(t, 3000) == 1, 'giảm chuyển động: Tự xoay không hẹn bước mỗi 3 giây')
        doi(t, "Math.abs(window.__bvThu.vp.goc-(%r))>0.05" % g0, han=2500, loi='W-316: Tự xoay đổi góc theo thời gian')
        if t.che_do == 'giam':
            kiem(abs(abs(vp(t)['goc'] - g0) - 0.7854) < 0.02, 'giảm chuyển động: Tự xoay đổi 45 độ một bước: %r -> %r' % (g0, vp(t)['goc']))
        _bam_vp(t, 'vp-xoay')
        kiem(not vp(t)['tu_xoay'], 'W-316 Tự xoay tắt')
        kiem(not t.tinh("(window.__hen||[]).length"), 'W-316: tắt Tự xoay mà hẹn bước còn chạy')
    finally:
        hen_tra(t)
        bo(t)


def test_W_318_vp_enter(t):
    try:
        _vp_mo(t)
        _muc(t, 'ban:Cuc')
        _bam_vp(t, 'vp-nho')
        _cho_yen(t)
        k0 = vp(t)['khoang']
        t.tinh("document.querySelector('[data-o=\"vp-canh\"]').focus()")
        t.phim('Enter')
        _cho_yen(t)
        kiem(vp(t)['khoang'] < k0 * 0.8 and vp(t)['chon'] == 'ban:Cuc', 'W-318: Enter bay tới mục đang chọn: %r -> %r' % (k0, vp(t)))
    finally:
        bo(t)


def test_W_318_vp_home(t):
    try:
        _vp_mo(t)
        _khu(t, 'lv')
        _cho_yen(t)
        t.tinh("document.querySelector('[data-o=\"vp-canh\"]').focus()")
        t.phim('Home')
        _cho_yen(t)
        kiem(vp(t)['khu'] == 'all' and t.tinh("document.querySelector('[data-o=\"vp-khu\"] [data-khu=\"all\"]').getAttribute('aria-pressed')") == 'true',
             'W-318: Home về toàn cảnh, nút Toàn cảnh sáng: %r' % vp(t))
    finally:
        bo(t)


def test_W_317_vp_khu_3d(t):
    """Mỗi nút khu: máy quay về khu, nút sáng; bấm tên trong danh sách của khu thì chọn mục đó."""
    try:
        _vp_mo(t)
        for k in ('dh', 'kho', 'lv', 'all'):
            _khu(t, k)
            kiem(vp(t)['khu'] == k and t.tinh("document.querySelector('[data-o=\"vp-khu\"] [data-khu=\"%s\"]').getAttribute('aria-pressed')" % k) == 'true',
                 'W-317 khu %s: %r' % (k, vp(t)))
        ten = t.tinh("[].map.call(document.querySelectorAll('[data-o=\"vp-khu\"] [data-vp-muc]'),function(b){return b.textContent.trim()})")
        co_trong(' | '.join(ten), 'Công ty Mẫu', 'Phòng Một', 'Phòng Hai', 'NhanvienD', 'Binh', 'Cuc')
        _muc(t, 'phong:p2', '[data-o="vp-khu"]')
        kiem(vp(t)['chon'] == 'phong:p2', 'W-317: tên trong danh sách khu chọn mục: %r' % vp(t))
    finally:
        bo(t)


def test_W_331_vp_theo_doi(t):
    """W-331 dạng 3D: Theo dõi bay tới bàn, vp.theo đúng; kéo thì thôi theo dõi."""
    try:
        _vp_mo(t)
        _muc(t, 'ban:Binh')
        _bam_vp(t, 'vp-theo')
        kiem(vp(t)['theo'] == 'ban:Binh' and t.tinh("document.querySelector('[data-lam=\"vp-theo\"]').getAttribute('aria-pressed')") == 'true', 'W-331 Theo dõi')
        _cho_yen(t)
        _keo(t, 50)
        kiem(not vp(t)['theo'], 'W-331: kéo thì thôi theo dõi: %r' % vp(t))
    finally:
        bo(t)


def test_W_315_W_317_vp_nen_duc(t):
    """Nền đục (analyze-3 C14): nút của nhóm Máy quay và dải khu nằm trên nền độ đục 1; dải khu không đè nhóm nút (lỗi ảnh B25 24)."""
    try:
        _vp_mo(t)
        r = t.tinh("""(function(){var duc=function(e){for(;e&&e!==document.documentElement;e=e.parentElement){var m=/rgba?\\(([^)]+)\\)/.exec(getComputedStyle(e).backgroundColor);
            if(m){var p=m[1].split(','),a=p.length>3?parseFloat(p[3]):1;if(a>=1)return true;if(a>0)return false}}return false};
          var ds=[].slice.call(document.querySelectorAll('[data-o="vp-may"] button,[data-o="vp-khu"] button')).filter(function(e){return e.getClientRects().length});
          var hong=ds.filter(function(e){return !duc(e)}).map(function(e){return e.textContent.trim()});
          var a=document.querySelector('[data-o="vp-may"]').getBoundingClientRect(),b=document.querySelector('[data-o="vp-khu"]').getBoundingClientRect();
          return {so:ds.length,hong:hong,de:!(a.right<=b.left||b.right<=a.left||a.bottom<=b.top||b.bottom<=a.top)}})()""")
        kiem(r['so'] >= 9 and not r['hong'] and not r['de'], 'C14: nền đục và không đè: %r' % r)
    finally:
        bo(t)


# dạng phẳng: mỗi việc một thân hàm; ca ở lần mở 5 (không WebGL) mở màn rồi chạy thân; ca tự tắt P8 (lần mở 1) chạy lại cả bảng

def _ty(t):
    return round(vp(t)['ty_le'], 2)


def _p_phong_to(t):
    _khu(t, 'all')
    _bam_vp(t, 'vp-to')
    kiem(_ty(t) == 1.3, 'Phóng to +0,3: %r' % _ty(t))
    for _ in range(6):
        _bam_vp(t, 'vp-to')
    kiem(_ty(t) == 2.6, 'Phóng to trần 2,6: %r' % _ty(t))
    kiem(t.tinh("(function(o){return o.scrollWidth>o.clientWidth||o.scrollHeight>o.clientHeight})(document.querySelector('[data-o=\"vp-phang\"]'))"),
         'tỉ lệ trên 1 thì mặt bằng cuộn được')


def _p_thu_nho(t):
    _khu(t, 'lv')
    _bam_vp(t, 'vp-nho')
    kiem(_ty(t) == 1.2, 'Thu nhỏ −0,3: %r' % _ty(t))
    for _ in range(3):
        _bam_vp(t, 'vp-nho')
    kiem(_ty(t) == 1.0, 'Thu nhỏ sàn 1: %r' % _ty(t))


def _p_khu(t):
    for k, ty in (('dh', 1.55), ('kho', 1.55), ('lv', 1.5), ('all', 1.0)):
        _khu(t, k)
        kiem(_ty(t) == ty and vp(t)['khu'] == k, 'dạng phẳng khu %s: tỉ lệ %s: %r' % (k, ty, vp(t)))
    khu = t.tinh("[].map.call(document.querySelectorAll('[data-o=\"vp-khu\"] [data-khu]'),function(b){return b.dataset.khu})")
    kiem(khu == ['all', 'dh', 'kho', 'lv'], 'dạng phẳng: bốn nút khu: %r' % khu)


def _p_chon(t):
    P = '[data-o="vp-phang"] [data-vp-muc="ban:Binh"]'
    kiem(hien(t, P), 'dạng phẳng: mỗi mục một nút trên mặt bằng')
    co_trong(chu_o(t, P), 'Binh', 'Mất kết nối')
    _muc(t, 'ban:Binh', '[data-o="vp-phang"]')
    kiem(vp(t)['chon'] == 'ban:Binh' and 'Binh' in chu(t, 'vp-ct'), 'dạng phẳng: bấm nút bàn thì ô chi tiết hiện bàn đó')
    co_trong(chu_o(t, '[data-o="vp-phang"]'), 'Điều hành', 'Kho và hạ tầng', 'Khu làm việc', '2/3 đang kết nối, cập nhật lúc', 'không chia sẻ')


def _p_theo(t):
    _muc(t, 'ban:Cuc', '[data-o="vp-phang"]')
    _bam_vp(t, 'vp-theo')
    kiem(vp(t)['theo'] == 'ban:Cuc' and _ty(t) == 1.5, 'W-331 dạng phẳng: Theo dõi phóng tới bàn (1,5): %r' % vp(t))
    _bam_vp(t, 'vp-to')
    kiem(not vp(t)['theo'], 'Phóng to thì thôi theo dõi')


def _p_phim(t):
    _khu(t, 'lv')
    t.tinh("document.querySelector('[data-o=\"vp-phang\"]').focus()")
    t.phim('Home')
    cho(t, 30)
    kiem(vp(t)['khu'] == 'all' and _ty(t) == 1.0, 'W-318 dạng phẳng: Home về toàn cảnh: %r' % vp(t))


def _p_ba_nut(t):
    for lam in ('vp-full', 'vp-to', 'vp-nho'):
        kiem(hien(t, '[data-lam="%s"]' % lam), 'dạng phẳng có %s' % lam)
    for lam in ('vp-tq', 'vp-xoay'):
        kiem(not hien(t, '[data-lam="%s"]' % lam), 'dạng phẳng không có %s' % lam)
    kiem(not hien(t, '[data-o="vp-canh"]') and not hien(t, '[data-o="vp-goi-y"]'), 'dạng phẳng không ô cảnh, không gợi ý')
    kiem(t.tinh("document.querySelectorAll('[data-o=\"vp-khu\"] [data-khu]').length") == 4, 'dạng phẳng: dải khu đủ')


PHANG = [('toan_man', _toan_man), ('phong_to', _p_phong_to), ('thu_nho', _p_thu_nho), ('khu', _p_khu), ('chon', _p_chon), ('theo', _p_theo), ('phim', _p_phim)]


def _ca_phang(ten, than):
    def ca(t):
        try:
            _vp_mo(t)
            than(t)
        finally:
            bo(t)
    ca.__name__ = 'test_vp_phang_' + ten
    ca.__doc__ = 'Dạng phẳng (lần mở không WebGL): ' + ten
    return ca


test_vp_phang_toan_man, test_vp_phang_phong_to, test_vp_phang_thu_nho, test_vp_phang_khu, test_vp_phang_chon, test_vp_phang_theo, test_vp_phang_phim = \
    [_ca_phang(ten, than) for ten, than in PHANG]


def test_W_319_vp_phang_loi(t):
    """Không WebGL (lần mở 5): lời thứ nhất, không có nút "Vẽ lại 3D"; dải khu và ba nút vẫn đủ; không Tham quan, Tự xoay; không nạp OrbitControls."""
    try:
        _vp_mo(t)
        kiem(chu(t, 'vp-loi') == 'Máy này không vẽ được 3D, nên văn phòng hiện dạng phẳng. Bấm một phòng hay một bàn để xem.', 'W-319 lời: %r' % chu(t, 'vp-loi'))
        kiem(not hien(t, '[data-lam="vp-ve-lai"]'), 'không WebGL thì không có nút Vẽ lại 3D')
        _p_ba_nut(t)
        kiem(t.tinh("!document.querySelector('[data-man=\"van-phong\"] img')"), 'dạng phẳng không nạp ảnh')
        kiem(t.tinh("!performance.getEntriesByType('resource').some(function(e){return /OrbitControls/.test(e.name)})"), 'không WebGL thì không nạp OrbitControls')
    finally:
        bo(t)


DONG_HO = r"""(function(){var t=performance.now(),q=[];performance.now=function(){return t};
  window.requestAnimationFrame=function(f){q.push(f);if(q.length===1)setTimeout(function(){var ds=q;q=[];t+=25;ds.forEach(function(f){try{f(t)}catch(e){}})},0);return q.length};
  window.cancelAnimationFrame=function(){}})()"""


def test_W_319_vp_tu_tat(t):
    """Tự tắt P8 ở lần mở 1: đồng hồ giả 25 ms mỗi khung; lịch vẽ thật của canh.js tắt 3D; M21 chuyển dạng phẳng giữ mục đang chọn, khu đang sáng,
    lời thứ ba và nút "Vẽ lại 3D"; rồi chạy lại bảng dạng phẳng. Mất ngữ cảnh: lời thứ hai, có nút. Xong mỗi phần thì tải lại trang."""
    try:
        _vp_mo(t)
        _muc(t, 'ban:Cuc')
        _khu(t, 'lv')
        t.tinh(DONG_HO)
        _bam_vp(t, 'vp-xoay')     # Tự xoay giữ lịch vẽ chạy liền (M21 không có chuyển động nền), để P8 đếm đủ cửa sổ
        doi(t, "window.__bvThu.vp.dang==='phang'", han=40000, loi='P8: lịch vẽ thật tắt 3D với đồng hồ giả')
        kiem(t.tinh("document.documentElement.dataset.khong3d") == 'may-yeu', 'P8: lý do may-yeu')
        kiem(vp(t)['chon'] == 'ban:Cuc' and vp(t)['khu'] == 'lv', 'đổi dạng giữ mục đang chọn và khu đang sáng: %r' % vp(t))
        kiem(chu(t, 'vp-loi').startswith('Máy này vẽ 3D chậm, nên văn phòng hiện dạng phẳng.'), 'W-319 lời P8: %r' % chu(t, 'vp-loi'))
        kiem(hien(t, '[data-lam="vp-ve-lai"]'), 'P8: có nút Vẽ lại 3D')
        _p_ba_nut(t)
        for _, than in PHANG:
            than(t)
        t.tinh("window.__veLai=0;BV.vp.taiLai=function(){window.__veLai++}")
        _bam_vp(t, 'vp-ve-lai')
        kiem(t.tinh("window.__veLai") == 1 and t.tinh("location.hash") == '#man=van-phong', 'W-319: Vẽ lại 3D tải lại trang ở M21')
    finally:
        bo(t)
        t.td.tai_lai()
    try:
        _vp_mo(t)
        t.tinh("var c=document.querySelector('[data-o=\"vp-canh\"] canvas'),g=c.getContext('webgl2')||c.getContext('webgl');g.getExtension('WEBGL_lose_context').loseContext()")
        doi(t, "window.__bvThu.vp.dang==='phang'", han=5000, loi='mất ngữ cảnh: dạng phẳng')
        kiem(chu(t, 'vp-loi').startswith('Sơ đồ 3D tạm mất hình (máy vừa ngủ dậy hay card màn hình đang bận), nên văn phòng hiện dạng phẳng.'),
             'W-319 lời mất hình: %r' % chu(t, 'vp-loi'))
        kiem(hien(t, '[data-lam="vp-ve-lai"]'), 'mất hình: có nút Vẽ lại 3D')
        _p_ba_nut(t)
    finally:
        bo(t)
        t.td.tai_lai()


def test_W_315_W_319_vp_giam(t):
    """Giảm chuyển động (lần mở 6): dạng 3D, không lời dạng phẳng; năm nút và hai phím vẫn có; máy quay nhảy tới đích, không bay."""
    try:
        _vp_mo(t)
        kiem(not hien(t, '[data-o="vp-loi"]'), 'W-319: 3D vẽ được thì không có lời dạng phẳng')
        for lam in ('vp-full', 'vp-to', 'vp-nho', 'vp-tq', 'vp-xoay'):
            kiem(hien(t, '[data-lam="%s"]' % lam), 'giảm chuyển động vẫn có %s' % lam)
        k0 = vp(t)['khoang']
        _bam_vp(t, 'vp-to')
        kiem(abs(vp(t)['khoang'] - k0 * 0.78) < k0 * 0.02, 'giảm chuyển động: Phóng to nhảy ngay: %r -> %r' % (k0, vp(t)['khoang']))
        _khu(t, 'lv')
        t.tinh("document.querySelector('[data-o=\"vp-canh\"]').focus()")
        t.phim('Home')
        cho(t, 30)
        kiem(vp(t)['khu'] == 'all', 'giảm chuyển động: Home nhảy về toàn cảnh')
        _muc(t, 'ban:Binh')
        k1 = vp(t)['khoang']
        t.tinh("document.querySelector('[data-o=\"vp-canh\"]').focus()")
        t.phim('Enter')
        cho(t, 30)
        kiem(vp(t)['khoang'] < k1 * 0.8, 'giảm chuyển động: Enter nhảy tới mục: %r -> %r' % (k1, vp(t)['khoang']))
    finally:
        bo(t)


# ---------------- đăng ký ca ----------------
BA, THUONG, PHANG_CD, BA_CHIEU, GIAM = K.CHE_DO, ('thuong',), ('khong-webgl',), ('thuong', 'giam'), ('giam',)
_DK = [
    ('W-014', test_W_014_W_252_W_255_so_sach, THUONG), ('W-014', test_W_014_hoi_ke_toan_dung_luc, THUONG), ('W-252..W-255', test_W_014_W_252_W_255_so_sach, THUONG),
    ('W-256..W-261', test_W_256_W_261_giai_trinh, THUONG), ('W-262..W-264', test_W_262_W_264_quy_trinh, THUONG),
    ('W-015', test_W_015_W_244_W_247_chia_se, THUONG), ('W-244..W-247', test_W_015_W_244_W_247_chia_se, THUONG),
    ('W-265..W-268', test_W_265_W_268_viec_giao, THUONG),
    ('W-269..W-272', test_W_269_W_272_an_giang, THUONG), ('W-269..W-272', test_W_269_csv_khong_cong_thuc, THUONG), ('W-273..W-276', test_W_273_W_276_xa, THUONG),
    ('W-346', test_W_346_duyet_tai_lieu, THUONG), ('W-350', test_W_350_tu_dang_ky, BA),
    ('W-199', test_W_199_W_233_W_321_vp_chung, BA), ('W-233', test_W_199_W_233_W_321_vp_chung, BA), ('W-321', test_W_199_W_233_W_321_vp_chung, BA),
    ('W-315', test_W_315_W_317_W_320_vp_chon, BA), ('W-317', test_W_315_W_317_W_320_vp_chon, BA), ('W-320', test_W_315_W_317_W_320_vp_chon, BA),
    ('W-315', test_W_315_vp_canh_3d, THUONG), ('W-315', test_W_315_W_317_vp_nen_duc, BA_CHIEU), ('W-317', test_W_317_vp_khu_3d, BA_CHIEU),
    ('W-316', test_W_316_vp_toan_man, BA_CHIEU), ('W-316', test_W_316_vp_phong_to, BA_CHIEU), ('W-316', test_W_316_vp_thu_nho, BA_CHIEU),
    ('W-316', test_W_316_vp_tham_quan, THUONG), ('W-316', test_W_316_vp_tu_xoay, BA_CHIEU),
    ('W-318', test_W_318_vp_enter, THUONG), ('W-318', test_W_318_vp_home, THUONG), ('W-318', test_W_315_W_319_vp_giam, GIAM),
    ('W-331', test_W_331_vp_theo_doi, BA_CHIEU), ('W-319', test_W_319_vp_tu_tat, THUONG), ('W-319', test_W_315_W_319_vp_giam, GIAM),
    ('W-319', test_W_319_vp_phang_loi, PHANG_CD),
    ('W-316', test_vp_phang_toan_man, PHANG_CD), ('W-316', test_vp_phang_phong_to, PHANG_CD), ('W-316', test_vp_phang_thu_nho, PHANG_CD),
    ('W-317', test_vp_phang_khu, PHANG_CD), ('W-315', test_vp_phang_chon, PHANG_CD), ('W-320', test_vp_phang_chon, PHANG_CD),
    ('W-331', test_vp_phang_theo, PHANG_CD), ('W-318', test_vp_phang_phim, PHANG_CD),
]
_PHU = ('W-014', 'W-252..W-255', 'W-256..W-261', 'W-262..W-264', 'W-015', 'W-244..W-247', 'W-265..W-268', 'W-269..W-272', 'W-273..W-276', 'W-346')

_boc = {}
for _ma, _ham, _cd in _DK:
    _boc.setdefault(_ham, K.mot_lan(_ham))
    K.dang_ky_ca(_ma, _boc[_ham], 'du-man', _cd)
_phu = K.mot_lan(test_M17_M35_hai_che_do_phu)
for _ma in _PHU:
    K.dang_ky_ca(_ma, _phu, 'du-man', ('khong-webgl', 'giam'))

MAN_PR = {'M17', 'M18', 'M19', 'M20', 'M21'}


class B24ManBanRieng(unittest.TestCase):

    def test_moi_dong_cua_pr_co_ca(self):
        from test_b24_khong_lui import doc_bang_ke, thieu_che_do
        dong = [d for d in doc_bang_ke() if d['pr'] == 'B24-5' and d['loai'] in ('man-moi', 'c')]
        self.assertTrue({d['man'] for d in dong} >= MAN_PR, 'bảng kê thiếu màn của PR B24-5')
        thieu = [d['id'] for d in dong if not K.ca_cua(d['id'])]
        self.assertEqual(thieu, [], 'dòng của PR B24-5 chưa có ca')
        self.assertEqual(thieu_che_do(dong, K.ca_cua), [], 'mỗi dòng W có ca ở chế độ không WebGL và giảm chuyển động')
        for ma in ('W-346', 'W-350'):
            self.assertTrue(K.ca_cua(ma), '%s có ca' % ma)
        sai = [(d['id'], d['ca']) for d in dong if d['ca'] not in {c['ham'].__name__ for c in K.ca_cua(d['id'])}]
        self.assertEqual(sai, [], 'cột ca của bang-ke.tsv không phải ca khung chạy cho dòng đó')

    def test_m21_moi_nut_moi_ca(self):
        """R-16: dạng 3D mỗi nút, mỗi phím một ca; dạng phẳng mỗi việc một ca ở lần mở 5, và ca P8 chạy lại bảng dạng phẳng."""
        ten = {c['ham'].__name__ for c in K.CA}
        for f in ('test_W_316_vp_toan_man', 'test_W_316_vp_phong_to', 'test_W_316_vp_thu_nho', 'test_W_316_vp_tham_quan', 'test_W_316_vp_tu_xoay',
                  'test_W_318_vp_enter', 'test_W_318_vp_home', 'test_W_317_vp_khu_3d', 'test_W_331_vp_theo_doi', 'test_W_319_vp_tu_tat',
                  'test_W_319_vp_phang_loi') + tuple('test_vp_phang_' + x for x, _ in PHANG):
            self.assertIn(f, ten)

    def test_ten_vai_p18(self):
        """P18: tên vai lấy tiêu đề đầu của VAI.md khi tiêu đề có dấu; không thì để trống (trang ghi mã vai như hôm nay). Chỉ khi cờ giao diện mới bật."""
        import kieu_moi
        import giao_dien as gd
        with tempfile.TemporaryDirectory() as d:
            for ma, chu_vai in (('ke-toan', '# Kế toán\n\nLàm sổ.'), ('kho', '# kho\n'), ('rong', ''), ('dai', '# ' + 'Ế' * 200)):
                os.makedirs(os.path.join(d, 'vai', ma))
                with open(os.path.join(d, 'vai', ma, 'VAI.md'), 'w', encoding='utf-8') as f:
                    f.write(chu_vai)
            self.assertEqual(gd.ten_vai(d, 'ke-toan'), 'Kế toán')
            self.assertEqual(gd.ten_vai(d, 'kho'), '')
            self.assertEqual(gd.ten_vai(d, 'rong'), '')
            self.assertLessEqual(len(gd.ten_vai(d, 'dai')), 60)
            for sai in ('../x', 'khong-co', ''):
                self.assertEqual(gd.ten_vai(d, sai), '')
            self.assertEqual(gd.ten_vai('', 'ke-toan'), '')
        self.assertFalse(kieu_moi.BAT, 'cờ giao diện mới tắt mặc định')
