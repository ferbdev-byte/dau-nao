# -*- coding: utf-8 -*-
"""B24 (T016): khung trang mới của Bàn Việc (M01), dòng báo (M23), hộp hỏi (M22), cảnh tủ ba ngăn (M26). Bài CI trình duyệt.

Ca theo dòng bảng kê đăng ký vào sổ khung.CA; khung "không roll back" (test_b24_khong_lui.py) chạy chúng trong sáu lần mở trình duyệt của nó,
ở trang thử có móc window.__bvThu. Không đăng ký chín dòng bảng tên người dùng (W-024, W-029 đến W-035, W-192: chủ là T050; analyze-2 A2).
Chế độ của ca (analyze-4 C15): ca lớp 3D khai 'thuong', 'giam'; ca hình tĩnh SVG khai 'khong-webgl' và khẳng định không có canvas.

Lớp B24ManKhung mở thêm MỘT trình duyệt trên trang thật, KHÔNG móc thử: bộ vẽ phần mềm thì không dựng 3D (FR-013 CHK015); tên công ty theo
org của bản chung (cong_khai), văn phòng trống thì không tên nào (FR-035; R-02; analyze-3 E32); trang không chờ 3D (FR-012); tiêu đề (FR-036).

Hợp đồng trang dùng ở đây (van-phong/src/ban-viec): window.BV với ui.tai() (hỏi /api/state một lần), ui.ve(s) (vẽ một trạng thái), ui.lanVe,
ui.chuKy, bao(chu, loi), hop({tieu, loi}) → Promise đúng/sai, post(đường, thân), canh.p8(dãy, hz), canh.p8Moi(hz), canh.p8Lai(), canh.phanMem(tên),
canh.tt(); các chỗ [data-o="…"] của khung; [data-o3d="tu"] là ô cảnh tủ, svg.du-phong là hình tĩnh.
"""
import json
import re

from khung import *  # noqa: F401,F403
import khung as K
from test_b24_tuong_phan import ten_cong_ty_viet_san

CHO = ("new Promise(function(r){requestAnimationFrame(function(){requestAnimationFrame(function(){setTimeout(r,%d)})})})")
HONG_FETCH = "window.__fg=window.__fg||window.fetch;window.fetch=function(){return Promise.reject(new TypeError('thử mất kết nối'))};"
LAI_FETCH = "if(window.__fg){window.fetch=window.__fg;delete window.__fg};"


def setUpModule():
    getattr(K, 'bat_dau_b24', lambda: None)()


def kiem(dk, loi):
    if not dk:
        raise AssertionError(loi)


def chu(t, o):
    return t.tinh("(function(e){return e?e.textContent.replace(/\\s+/g,' ').trim():null})(document.querySelector('[data-o=\"%s\"]'))" % o)


HIEN = ("(function(e){if(!e||e.closest('[hidden]'))return false;var s=getComputedStyle(e);return e.getClientRects().length>0&&s.visibility!=='hidden'"
        "&&s.display!=='none'})(document.querySelector(%s))")


def hien(t, chon):
    return t.tinh(HIEN % json.dumps(chon))


def cho(t, ms=60):
    t.tinh(CHO % ms)


def cho_khi(t, js, han=3000):
    """Chờ biểu thức js (trong trang) đúng, hỏi mỗi 16 ms, tối đa han ms, rồi thêm hai khung; không kiểm: phép kiểm sau đó vẫn như cũ.
    Thay chờ cố định: máy nhanh khỏi chờ thừa, máy chậm (CI) vẫn đợi tới hạn."""
    # đếm lượt hỏi chứ không đọc Date.now: ca có thể đã giả đồng hồ của trang
    t.tinh("new Promise(function(r){var n=0;(function h(){var v;try{v=(%s)}catch(e){v=false}if(!v&&n++<%d)return setTimeout(h,16);"
           "requestAnimationFrame(function(){requestAnimationFrame(function(){r()})})})()})" % (js, han // 16))


# Hẹn giờ của trang do ca bấm (thay ngủ thật chờ hẹn 2 đến 6,5 giây): hen_giu(t, 4200) giữ lại mọi setTimeout/setInterval đúng độ dài đó (ghi độ dài,
# không chạy); hen_chay(t, 4200) chạy các hẹn đang giữ có độ dài đó, trả số hẹn đã chạy (ca kiểm độ dài hẹn bằng số này); hen_tra(t) trả hàm gốc.
# clearTimeout/clearInterval vẫn huỷ được hẹn đang giữ. Hẹn độ dài khác chạy như thường.
HEN_GIU = """(function(ds){var g=window.__henGoc=window.__henGoc||{st:setTimeout,si:setInterval,ct:clearTimeout,ci:clearInterval},n=0;window.__hen=[];
  function bat(lap){return function(f,ms){if(ds.indexOf(ms)<0)return (lap?g.si:g.st).apply(window,arguments);
    var h={id:'hen'+(++n),f:f,ms:ms,lap:lap,a:[].slice.call(arguments,2)};window.__hen.push(h);return h.id}}
  function huy(goc){return function(id){if(typeof id==='string'&&id.slice(0,3)==='hen'){window.__hen=window.__hen.filter(function(h){return h.id!==id});return}
    return goc.apply(window,arguments)}}
  window.setTimeout=bat(false);window.setInterval=bat(true);window.clearTimeout=huy(g.ct);window.clearInterval=huy(g.ci)})(%s)"""
HEN_CHAY = """(function(ms){var ds=(window.__hen||[]).filter(function(h){return h.ms===ms});
  ds.forEach(function(h){if(!h.lap)window.__hen.splice(window.__hen.indexOf(h),1);h.f.apply(window,h.a)});return ds.length})(%d)"""
HEN_TRA = ("(function(g){if(!g)return;window.setTimeout=g.st;window.setInterval=g.si;window.clearTimeout=g.ct;window.clearInterval=g.ci;"
           "delete window.__henGoc;delete window.__hen})(window.__henGoc)")


def hen_giu(t, *ms):
    t.tinh(HEN_GIU % json.dumps(list(ms)))


def hen_chay(t, ms):
    return t.tinh(HEN_CHAY % ms)


def hen_tra(t):
    t.tinh(HEN_TRA)


def tai(t):
    t.tinh("BV.ui.tai()")
    cho(t)


def noi_may_chu(gia_tri):
    """Đặt trạng thái nối máy chủ mà Bàn Việc thử báo trong /api/state (khoá tram.noi); trả hàm đặt lại."""
    cu = giao_dien.S.get('noi')
    giao_dien.S['noi'] = gia_tri

    def lai():
        if cu is None:
            giao_dien.S.pop('noi', None)
        else:
            giao_dien.S['noi'] = cu
    return lai


def bao_sau(t, js):
    """Chạy js (một Promise), đợi, trả chữ dòng báo M23."""
    t.tinh("BV.bao('');(%s).catch(function(){})" % js)
    cho(t, 120)
    return chu(t, 'bao') or ''


def khi_mat_ket_noi(t, lam):
    """Trang không gọi được Bàn Việc trên máy này (fetch hỏng) trong lúc lam(); luôn trả fetch thật, kể cả khi lam() hỏng."""
    t.tinh(HONG_FETCH)
    try:
        return lam()
    finally:
        t.tinh(LAI_FETCH)


# ---------------- ca theo dòng bảng kê (khung.CA) ----------------
def test_W_019_W_023_khung_va_tieu_de(t):
    """W-019, W-020, W-022, W-023: khung đủ phần, tiêu đề "Bàn Việc", trang ở 127.0.0.1, không số cổng; dòng "Bàn <tên> · bản <N>";
    văn phòng trống (bản chung không cong_khai, khung mặc định) thì không tên công ty nào, kể cả tên viết sẵn ở van_phong_trong()."""
    for chon, ten in (('a.hieu', 'tên Bàn Việc'), ('header.dau', 'đầu trang'), ('[data-o="nut-nguoi"]', 'nút tài khoản'), ('[data-o="may-chu"]', 'trạng thái máy chủ'),
                      ('[data-o="drive"]', 'trạng thái Drive'), ('[data-o="ban"]', 'dòng bàn và bản')):
        kiem(hien(t, chon), 'khung thiếu %s (%s)' % (ten, chon))
    kiem(t.tinh("document.title") == 'Bàn Việc', 'văn phòng trống: tiêu đề chỉ là "Bàn Việc", có %r' % t.tinh("document.title"))
    kiem(t.tinh("location.hostname") == '127.0.0.1', 'trang không ở 127.0.0.1')
    kiem(re.match(r'^Bàn \S.* · bản \d+$', chu(t, 'ban') or ''), 'dòng bàn sai dạng: %r' % chu(t, 'ban'))
    noi = t.tinh("document.body.innerText")
    kiem(not re.search(r'\b876[678]\b', noi), 'trang hiện số cổng')
    lo = [x for x in ten_cong_ty_viet_san() if x in noi or x in t.tinh("document.title")]
    kiem(not lo and not chu(t, 'cong-ty'), 'văn phòng trống mà khung hiện tên công ty %r' % (lo or chu(t, 'cong-ty')))


def test_W_026_W_027_thanh_ben_hom_nay_ho_so(t):
    for den, nhan in (('hom-nay', 'Hôm nay'), ('ho-so', 'Giấy tờ của tôi')):
        a = t.tinh("(function(a){return a?[a.getAttribute('href'),a.textContent.trim()]:null})(document.querySelector('[data-o=\"moi-man\"] a[data-den=\"%s\"]'))" % den)
        kiem(a and a[0] == '#man=' + den and nhan in a[1], 'menu Mọi màn thiếu mục %s: %r' % (nhan, a))
    t.tinh("document.querySelector('[data-o=\"moi-man\"] a[data-den=\"hom-nay\"]').click()")
    cho(t)
    kiem(t.tinh("location.hash") == '#man=hom-nay', 'bấm Hôm nay không mở #man=hom-nay')
    kiem(t.tinh("document.querySelector('[data-o=\"moi-man\"] a[data-den=\"hom-nay\"]').getAttribute('aria-current')") == 'page', 'mục đang mở thiếu aria-current')
    kiem(t.tinh("document.activeElement&&document.activeElement.tagName") == 'H1', 'mở màn thì tiêu điểm về tiêu đề màn')


def test_W_036_W_040_chan_thanh_ben(t):
    """W-036 đến W-040, bộ đủ màn (chưa lên Drive): chấm và chữ máy chủ, chữ Drive, không nút Mở thư mục, giờ máy chủ ghi khi có."""
    kiem((chu(t, 'may-chu') or '').startswith('Máy chủ: '), 'chữ máy chủ sai: %r' % chu(t, 'may-chu'))
    kiem(chu(t, 'drive') in ('Drive: máy chủ đã gửi', 'Drive: chưa có dữ liệu'), 'chữ Drive khi chưa lên Drive: %r' % chu(t, 'drive'))
    kiem(not hien(t, '[data-o="mo-thu-muc"]'), 'chưa sẵn sàng Drive mà có nút Mở thư mục của tôi')
    s = t.tinh("(function(){var s=JSON.parse(JSON.stringify(BV.ui.s));s.tram.may_chu_luc=Date.now()/1000-120;BV.ui.ve(s);"
               "return document.querySelector('[data-o=\"may-chu-luc\"]').textContent})()")
    kiem(re.match(r'^Máy chủ ghi lúc \d\d:\d\d \S', s or ''), 'W-040: %r' % s)
    x = khi_mat_ket_noi(t, lambda: (t.tinh("BV.ui.tai()"), cho(t), chu(t, 'may-chu'))[2])
    tai(t)
    kiem(x == 'Bàn Việc trên máy này không trả lời', 'W-037: /api/state không gọi được mà chân trái báo %r' % x)


def test_W_039_mo_thu_muc_cua_toi(t):
    """Bộ đã lên Drive: Drive sẵn sàng, nút "Mở thư mục của tôi" ở chân thanh bên."""
    kiem(chu(t, 'drive') == 'Drive: sẵn sàng', 'chữ Drive: %r' % chu(t, 'drive'))
    kiem(hien(t, '[data-o="mo-thu-muc"]') and chu(t, 'mo-thu-muc') == 'Mở thư mục của tôi', 'thiếu nút Mở thư mục của tôi')


def test_W_017_W_018_loi_may_chu_len_dong_bao(t):
    x = bao_sau(t, "BV.post('/api/khong-co-lenh-nay',{})")
    kiem(x == 'Không có lệnh này.', 'W-018: %r' % x)
    x = bao_sau(t, "BV.post('/api/mo',[])")
    kiem(x == 'Yêu cầu không đọc được.', 'W-017: %r' % x)


def test_W_042_W_043_dong_bao(t):
    kiem(t.tinh("document.querySelector('[data-o=\"bao\"]').getAttribute('role')") == 'status', 'dòng báo thiếu role=status')
    if t.che_do == 'thuong':           # một lần mở là đủ: hẹn tự tắt 4,2 giây do ca giữ rồi bấm, không ngủ thật 4,5 giây
        hen_giu(t, 4200)
    try:
        t.tinh("BV.bao('Đã gửi')")
        cho(t)
        kiem(hien(t, '[data-o="bao"]') and chu(t, 'bao') == 'Đã gửi', 'dòng báo không hiện')
        if t.che_do == 'thuong':
            kiem(hen_chay(t, 4200) == 1, 'dòng báo không hẹn tự tắt sau 4,2 giây')
            cho_khi(t, '!' + HIEN % json.dumps('[data-o="bao"]'), 1500)
            kiem(not hien(t, '[data-o="bao"]'), 'dòng báo không tự tắt sau 4,2 giây')
    finally:
        hen_tra(t)
    x = khi_mat_ket_noi(t, lambda: bao_sau(t, "BV.post('/api/mo',{})"))
    kiem(x == 'Không gọi được Bàn Việc trên máy này. Thử lại sau vài giây.', 'W-043: %r' % x)


def test_W_201_W_202_bao_loi_khong_chu_ky_thuat(t):
    khi_mat_ket_noi(t, lambda: bao_sau(t, "BV.post('/api/mo',{})"))
    kiem(t.tinh("document.querySelector('[data-o=\"bao\"]').dataset.loai") == 'loi', 'dòng báo lỗi không đổi kiểu (W-201)')
    kiem('BanViec.exe' not in t.tinh("document.body.innerText"), 'W-202: chữ kỹ thuật BanViec.exe')
    t.tinh("BV.bao('Đã gửi')")
    kiem(t.tinh("document.querySelector('[data-o=\"bao\"]').dataset.loai") != 'loi', 'dòng báo thường vẫn mang kiểu lỗi')


def test_H_074_H_078_mo_file_bao_loi(t):
    x = bao_sau(t, "BV.post('/api/mo',{ten:'chay-thu.exe'})")
    kiem('là chương trình hay kịch bản chạy được' in x, 'H-074: %r' % x)
    x = bao_sau(t, "BV.post('/api/mo',{ten:'khong-co-file-nay.pdf'})")
    kiem(x.startswith('Không mở được.'), 'H-078: %r' % x)
    kiem(not re.search(r'[A-Za-z]:[\\/]|Tai-lieu-nhan|/tmp/|\\\\', x), 'H-078: dòng báo hiện đường dẫn hệ thống (FR-022): %r' % x)


def test_W_044_W_046_W_184_W_185_lop_3d(t):
    """Có móc thử: cảnh tủ dựng trên SwiftShader. Canvas pointer-events:none, aria-hidden, nằm dưới mọi phần tử bấm được, không chữ trên nó;
    giảm chuyển động thì không transition và cảnh chỉ vẽ khi đổi; P8 thuần với đồng hồ giả; mất ngữ cảnh thì về hình tĩnh, khung vẫn dùng được."""
    cho(t, 300)
    r = t.tinh(r"""(function(){var o=document.querySelector('[data-o3d="tu"]'),c=o&&o.querySelector('canvas');if(!c)return {co:false,tt:BV.canh.tt()};
      var b=c.getBoundingClientRect(),s=getComputedStyle(c),che=[],chu=[];
      [].forEach.call(document.querySelectorAll('a[href],button,input,select,textarea,[tabindex]'),function(e){var q=e.getBoundingClientRect();if(!q.width)return;
        var p=document.elementFromPoint(q.left+q.width/2,q.top+q.height/2);if(p===c)che.push(e.outerHTML.slice(0,60))});
      [].forEach.call(document.querySelectorAll('body *'),function(e){if(e===c||e.contains(c)||!e.getClientRects().length)return;
        if(![].some.call(e.childNodes,function(n){return n.nodeType===3&&n.textContent.trim()}))return;var q=e.getBoundingClientRect();
        if(q.left<b.right&&q.right>b.left&&q.top<b.bottom&&q.bottom>b.top&&getComputedStyle(e).visibility!=='hidden')chu.push(e.textContent.trim().slice(0,40))});
      return {co:true,pe:s.pointerEvents,ah:c.getAttribute('aria-hidden'),che:che,chu:chu,tt:BV.canh.tt(),
        tinh:getComputedStyle(o.querySelector('svg.du-phong')).display}})()""")
    kiem(r['co'], 'có móc thử mà không dựng cảnh tủ: %r' % r.get('tt'))
    kiem(r['pe'] == 'none' and r['ah'] == 'true', 'canvas phải pointer-events:none, aria-hidden=true: %r' % r)
    kiem(not r['che'], 'canvas che phần tử bấm được: %r' % r['che'])
    kiem(not r['chu'], 'chữ nằm trên vùng canvas cảnh tủ: %r' % r['chu'])
    kiem(r['tinh'] == 'none', 'có 3D mà hình tĩnh vẫn hiện')
    kiem(r['tt']['dpr'] <= 1.5, 'DPR quá 1,5: %r' % r['tt'])
    d = t.tinh("BV.canh.thongSo()")
    kiem(d and d['ve'] <= 6 and d['tam_giac'] <= 462, 'vượt ngân sách vẽ (≤ 6 lần vẽ, ≤ 462 tam giác): %r' % d)
    if t.che_do == 'giam':
        kiem(r['tt']['giam'] is True, 'giảm chuyển động mà cảnh không biết')
        tr = t.tinh("[].map.call(document.querySelectorAll('[data-o=\"moi-man\"] a, button'),function(e){var s=getComputedStyle(e);return s.transitionDuration+'|'+s.animationDuration})")
        kiem(all(set(re.findall(r'[\d.]+', x)) <= {'0'} for x in tr), 'giảm chuyển động mà còn transition/animation: %r' % sorted(set(tr))[:4])
    # P8 (research R-05; analyze-2 F23): hàm thuần trên dãy khung/giây theo cửa sổ 1 giây
    p8 = lambda day, hz=60: t.tinh('BV.canh.p8(%s,%s)' % (json.dumps(day), hz))  # noqa: E731
    a = p8(([40] * 4 + [56]) * 3)
    kiem(a['tat'] == 5 and a['ha'] == 2, '(a) 4 giây 40 xen 1 giây 56: phải hạ ở giây 2, tắt ở giây 5: %r' % a)
    b = p8([60] * 6 + [50] + [60] * 10)
    kiem(b['ha'] == 0 and b['tat'] == 0, '(b) một giây 50 lẻ giữa các giây 60 không tính: %r' % b)
    c = p8([40] * 10)
    kiem(c['ha'] == 2 and c['tat'] == 5, '(c) hạ DPR ở giây 2, đồng hồ không đặt lại nên tắt ở giây 5: %r' % c)
    dd = p8([48] * 10, 50)
    kiem(abs(dd['nguong'] - 46) < 1e-9 and dd['tat'] == 0, '(d) màn 50 Hz: ngưỡng 0,92 × 50, 48 khung/giây không tắt: %r' % dd)
    kiem(p8([45] * 10, 50)['tat'] == 5, '(d) màn 50 Hz: 45 khung/giây dưới ngưỡng 46, tắt ở giây 5')
    g = t.tinh("""(function(){var p=BV.canh.p8Moi(60),ev=[],tt=0,i;function chay(ms,fps){var n=Math.round(ms*fps/1000);for(i=0;i<n;i++){tt+=1000/fps;var e=p.khung(tt);if(e)ev.push([e,Math.round(tt)])}}
      chay(3000,60);chay(1000,40);chay(1000,40);chay(1000,40);chay(1000,40);chay(1000,40);chay(1000,40);return ev})()""")
    kiem([e for e, _ in g] == ['ha', 'tat'] and 4500 <= g[0][1] <= 5600 and 7500 <= g[1][1] <= 8600,
         'đồng hồ giả: 3 giây khởi động không tính, rồi 40 khung/giây: hạ ở giây 3+2, tắt ở giây 3+5: %r' % g)
    if t.che_do == 'thuong':           # mất ngữ cảnh giữa lúc chạy: về hình tĩnh, dọn canvas, báo cảnh, khung vẫn dùng được; xong thì tải lại
        t.tinh("window.__bao=[];BV.canh.dangKy('ho-so',{tat:function(l){window.__bao.push(l)}});"
               "(function(){var c=document.querySelector('[data-o3d=\"tu\"] canvas');var g=c.getContext('webgl2')||c.getContext('webgl');"
               "g.getExtension('WEBGL_lose_context').loseContext()})()")
        cho(t, 300)
        m = t.tinh("({c:!!document.querySelector('[data-o3d] canvas'),k:document.documentElement.dataset.khong3d||'',b:window.__bao,"
                   "s:getComputedStyle(document.querySelector('[data-o3d=\"tu\"] svg.du-phong')).display})")
        kiem(not m['c'] and m['k'] == 'mat-ngu-canh' and m['s'] != 'none', 'mất ngữ cảnh mà không về hình tĩnh: %r' % m)
        kiem(m['b'] == ['mat-ngu-canh'], 'mất ngữ cảnh mà không báo cảnh đã đăng ký: %r' % m['b'])
        t.tinh("BV.bao('Đã gửi')")
        kiem(chu(t, 'bao') == 'Đã gửi', 'mất ngữ cảnh làm khung hỏng')
        t.td.tai_lai()
        cho(t, 300)
    # P8 nối vào lịch vẽ (T019, R-05; analyze-4 C16): cảnh giả của màn đang mở luôn chuyển động, đồng hồ giả 40 khung/giây. Lịch vẽ lấy
    # performance.now() cho P8: hạ tỉ lệ điểm ảnh về 1, rồi tự tắt 3D ('may-yeu') trong 5 giây sau 3 giây khởi động, báo mọi cảnh.
    # Cảnh của màn khác không được vẽ. Xong thì tải lại cho các ca sau.
    kiem(t.tinh("!!document.querySelector('[data-o3d=\"tu\"] canvas')"), 'tải lại mà không dựng lại cảnh tủ')
    p = t.tinh("""(function(){var q=null,tt=0,now=performance.now,raf=window.requestAnimationFrame,r={buoc:0,khac:0,tat:[],dpr:[]};
      window.requestAnimationFrame=function(f){q=f;return 1};performance.now=function(){return tt};
      try{BV.canh.dangKy('hom-nay',{buoc:function(){r.buoc++;r.dpr.push(BV.canh.tt().dpr);return true},tat:function(l){r.tat.push([l,tt])}});
        BV.canh.dangKy('ho-so',{buoc:function(){r.khac++;return true},tat:function(l){r.tat.push([l+'@ho-so',tt])}});
        for(var i=0;q&&i<2000;i++){var f=q;q=null;tt+=25;f(tt)}}
      finally{window.requestAnimationFrame=raf;performance.now=now}
      r.tt=BV.canh.tt();r.k=document.documentElement.dataset.khong3d||'';r.c=!!document.querySelector('[data-o3d] canvas');return r})()""")
    kiem(p['buoc'] > 100 and p['khac'] == 0, 'lịch vẽ phải vẽ cảnh của màn đang mở, không vẽ cảnh màn khác: %r' % {k: p[k] for k in ('buoc', 'khac')})
    kiem(p['tt']['tat'] == 'may-yeu' and p['k'] == 'may-yeu' and not p['c'], 'cảnh chuyển động 40 khung/giây mà 3D không tự tắt: %r' % p['tt'])
    kiem(sorted(x[0] for x in p['tat']) == ['may-yeu', 'may-yeu@ho-so'] and all(7500 <= x[1] <= 8600 for x in p['tat']),
         'tự tắt phải trong 5 giây sau 3 giây khởi động và báo mọi cảnh: %r' % p['tat'])
    kiem(p['dpr'] and p['dpr'][-1] == 1, 'P8 hạ mà tỉ lệ điểm ảnh không về 1: %r' % p['dpr'][-3:])
    t.td.tai_lai()
    cho(t, 300)


def test_W_044_W_046_W_184_W_185_hinh_tinh(t):
    """Không WebGL: không canvas cảnh 3D nào (canvas 2D của bản đồ bàn, B24-DNA, không cần WebGL nên không tính), hình tĩnh SVG hiện có
    kích thước (W-184: không là khối trống), khung vẫn dùng được."""
    cho(t, 200)
    r = t.tinh("""(function(){var s=document.querySelector('[data-o3d="tu"] svg.du-phong');var b=s?s.getBoundingClientRect():{width:0,height:0};
      return {c:document.querySelectorAll('[data-o3d] canvas').length,k:document.documentElement.dataset.khong3d||'',w:b.width,h:b.height,
      d:s?getComputedStyle(s).display:'',n:s?s.querySelectorAll('path,use,rect,ellipse').length:0}})()""")
    kiem(r['c'] == 0, 'không WebGL mà còn canvas')
    kiem(r['k'], 'không WebGL mà trang không ghi lý do tắt 3D')
    kiem(r['d'] != 'none' and r['w'] > 40 and r['h'] > 40 and r['n'] > 0, 'hình tĩnh trống hay ẩn: %r' % r)
    t.tinh("BV.bao('Đã gửi')")
    kiem(chu(t, 'bao') == 'Đã gửi', 'không WebGL mà khung hỏng')


def test_W_047_W_048_ve_lai_khi_doi(t):
    n = t.tinh("BV.ui.lanVe")
    tai(t)
    tai(t)
    kiem(t.tinh("BV.ui.lanVe") == n, 'dữ liệu không đổi mà vẫn dựng lại')
    t.tinh("(function(){var s=JSON.parse(JSON.stringify(BV.ui.s));s.tram.phien_ban_thu=1;s.tram.ten=s.tram.ten+'x';BV.ui.ve(s)})()")
    kiem(t.tinh("BV.ui.lanVe") == n + 1, 'dữ liệu đổi mà không dựng lại')
    tai(t)
    kiem(t.tinh("document.documentElement.scrollWidth<=innerWidth+1"), 'trang tràn ngang ở cỡ %s' % t.co)


def _tro_ly(t, mo=False):
    """Nút thu/mở khung Trợ lý (M14): có aria-expanded, aria-controls trỏ vào [data-man="tro-ly"] (hay khung chứa nó). Trả aria-expanded,
    None khi trang chưa có màn Trợ lý, 'thieu-nut' khi có màn mà không có nút như vậy. mo: bấm cho rộng ra trước."""
    return t.tinh("""(function(){var p=document.querySelector('[data-man="tro-ly"]');if(!p)return null;
      var b=[].find.call(document.querySelectorAll('[aria-expanded][aria-controls]'),function(b){var c=document.getElementById(b.getAttribute('aria-controls'));
        return c&&(c===p||p.contains(c)||c.contains(p))});if(!b)return 'thieu-nut';
      if(%s&&b.getAttribute('aria-expanded')!=='true')b.click();return b.getAttribute('aria-expanded')})()""" % ('true' if mo else 'false'))


def _go_tim(t, chu_tim='ban'):
    """Gõ vào ô tìm M12 (combobox ở đầu trang), đợi; trả {mo, hien, so} của bảng kết quả, None khi trang chưa có ô tìm."""
    if not t.tinh("""(function(){var i=document.querySelector('[role="combobox"]');if(!i)return false;i.focus();i.value=%s;
          i.dispatchEvent(new Event('input',{bubbles:true}));return true})()""" % json.dumps(chu_tim)):
        return None
    cho(t, 300)
    return t.tinh("""(function(){var i=document.querySelector('[role="combobox"]'),l=document.getElementById(i.getAttribute('aria-controls')||'');
      return {mo:i.getAttribute('aria-expanded'),hien:!!(l&&l.getClientRects().length&&!l.closest('[hidden]')),so:l?l.querySelectorAll('[role="option"]').length:0}})()""")


def test_W_178_W_180_phim_va_hop_hoi(t):
    """W-178: Esc đóng bảng kết quả của ô tìm; không có bảng kết quả thì thu khung Trợ lý đang rộng. Esc cũng đóng bảng chuông, tiêu điểm về nút.
    W-179: Enter trong ô tìm bấm kết quả đầu; Enter ở ô nhập của các màn (Kho, Tên hồ sơ, link Drive, Chỉ chỗ) là gửi biểu mẫu: ô nằm trong
    form có nút gửi. W-180: màn Gửi có ít nhất một ô thả [data-tha], mọi ô thả nhận Tab.
    Chốt (review B24-1b PHẢI SỬA 3): ô tìm M12, màn Trợ lý M14, màn Gửi M10 làm ở PR sau; phần nào trang chưa có thì bỏ qua, có rồi thì
    phải kiểm thật (PR cuối phải có đủ màn: test_b24_khong_lui). Hộp M22: hai nút Có/Không, tiêu điểm giữ trong hộp, Esc là Không, Enter
    bấm nút đang có tiêu điểm, không dùng hộp của trình duyệt."""
    t.tinh("document.querySelector('[data-o=\"chuong\"]').click()")
    cho(t)
    kiem(hien(t, '[data-o="bang-chuong"]'), 'bấm chuông không mở bảng')
    t.phim('Escape')
    cho(t, 250)
    kiem(not hien(t, '[data-o="bang-chuong"]'), 'Esc không đóng bảng chuông')
    kiem(t.tinh("document.activeElement===document.querySelector('[data-o=\"chuong\"]')"), 'đóng bảng mà tiêu điểm không về nút chuông')
    # W-180
    gui = t.tinh("(function(g){return g?[].map.call(g.querySelectorAll('[data-tha]'),function(e){return e.tabIndex}):null})(document.querySelector('[data-man=\"gui\"]'))")
    kiem(gui is None or (gui and set(gui) == {0}), 'W-180: màn Gửi phải có ô thả [data-tha] nhận Tab (tabindex=0): %r' % gui)
    kiem(t.tinh("[].every.call(document.querySelectorAll('[data-tha]'),function(e){return e.tabIndex===0})"), 'ô thả không nhận Tab')
    # W-179: Enter ở ô nhập là gửi biểu mẫu (cách gửi sẵn có của trình duyệt: ô trong form có nút gửi)
    le = t.tinh("""[].filter.call(document.querySelectorAll('[data-man] input'),function(i){return /^(text|search|url|)$/.test(i.getAttribute('type')||'')
      &&i.getAttribute('role')!=='combobox'&&!(i.form&&i.form.querySelector('button:not([type]),button[type="submit"],input[type="submit"]'))})
      .map(function(i){return i.name||i.id||i.outerHTML.slice(0,80)})""")
    kiem(not le, 'W-179: ô nhập không nằm trong biểu mẫu có nút gửi, Enter không gửi được: %r' % le)
    # W-178: Esc đóng bảng kết quả tìm trước; không còn bảng kết quả thì thu khung Trợ lý
    tl = _tro_ly(t, mo=True)
    kiem(tl in (None, 'true'), 'W-178: màn Trợ lý thiếu nút thu/mở có aria-expanded, aria-controls, hay bấm không rộng ra: %r' % tl)
    kq = _go_tim(t)
    if kq is not None:
        kiem(kq['mo'] == 'true' and kq['hien'] and kq['so'] > 0, 'ô tìm: gõ "ban" (bộ đủ màn có Hop-dong-mua-ban, Bien-ban-giao-hang) mà không có kết quả: %r' % kq)
        t.phim('Escape')
        cho(t, 150)
        sau = t.tinh("""(function(){var i=document.querySelector('[role="combobox"]'),l=document.getElementById(i.getAttribute('aria-controls')||'');
          return {mo:i.getAttribute('aria-expanded'),hien:!!(l&&l.getClientRects().length&&!l.closest('[hidden]'))}})()""")
        kiem(sau['mo'] != 'true' and not sau['hien'], 'W-178: Esc không đóng bảng kết quả tìm: %r' % sau)
        kiem(_tro_ly(t) in (None, 'true'), 'W-178: Esc khi bảng kết quả đang mở chỉ đóng bảng, không thu khung Trợ lý')
    if tl is not None:
        if kq is None:
            t.tinh("document.querySelector('[data-man]:not([hidden]) h1').focus()")
        t.phim('Escape')
        cho(t, 150)
        kiem(_tro_ly(t) == 'false', 'W-178: không có bảng kết quả tìm mà Esc không thu khung Trợ lý đang rộng')
    # W-179: Enter trong ô tìm bấm kết quả đầu (bài chặn việc của kết quả, chỉ ghi kết quả nào được bấm)
    if kq is not None:
        _go_tim(t)
        t.tinh("""window.__bam=null;(function(){var i=document.querySelector('[role="combobox"]'),o=document.getElementById(i.getAttribute('aria-controls')).querySelector('[role="option"]');
          document.addEventListener('click',function h(e){document.removeEventListener('click',h,true);window.__bam=o.contains(e.target);e.preventDefault();e.stopPropagation()},true);i.focus()})()""")
        t.phim('Enter')
        cho(t, 150)
        kiem(t.tinh("window.__bam") is True, 'W-179: Enter trong ô tìm không bấm kết quả đầu: %r' % t.tinh("window.__bam"))
    t.tinh("window.__hop=null;BV.hop({tieu:'Thoát Bàn Việc?',loi:'File đã lưu vẫn an toàn.'}).then(function(v){window.__hop=v});0")
    cho(t, 100)
    h = t.tinh("""(function(){var d=document.querySelector('dialog[data-o="hop"]');if(!d||!d.open)return null;
      return {nut:[].map.call(d.querySelectorAll('button'),function(b){return b.textContent.trim()}),trong:d.contains(document.activeElement),modal:d.matches(':modal')}})()""")
    kiem(h and h['nut'] == ['Có', 'Không'] and h['trong'], 'hộp hỏi M22 sai: %r' % h)
    for _ in range(3):
        t.phim('Tab')
        kiem(t.tinh("document.querySelector('dialog[data-o=\"hop\"]').contains(document.activeElement)"), 'Tab ra khỏi hộp hỏi')
    t.phim('Escape')
    cho(t, 100)
    kiem(t.tinh("window.__hop") is False and not t.tinh("document.querySelector('dialog[data-o=\"hop\"]').open"), 'Esc phải là Không')
    t.tinh("window.__hop=null;BV.hop({tieu:'Thoát Bàn Việc?',loi:''}).then(function(v){window.__hop=v});0")
    cho(t, 100)
    t.tinh("[].find.call(document.querySelectorAll('dialog[data-o=\"hop\"] button'),function(b){return b.textContent.trim()==='Có'}).focus()")
    t.phim('Enter')
    cho(t, 100)
    kiem(t.tinh("window.__hop") is True, 'W-179: Enter trên nút Có phải trả Có')


def test_W_037_W_186_khong_tra_loi(t):
    x = khi_mat_ket_noi(t, lambda: (t.tinh("BV.ui.tai()"), cho(t), chu(t, 'may-chu'))[2])
    tai(t)
    kiem(x == 'Bàn Việc trên máy này không trả lời', 'sau khi Bàn Việc tắt, lần hỏi kế tiếp phải báo: %r' % x)
    kiem(chu(t, 'may-chu').startswith('Máy chủ: '), 'Bàn Việc trả lời lại mà chân trái không về trạng thái máy chủ')


def test_W_187_W_191_khung_cu_doi_moi(t):
    kiem(t.tinh("document.title").startswith('Bàn Việc'), 'tiêu đề không bắt đầu bằng Bàn Việc')
    kiem('Bàn Việc' in (t.tinh("document.querySelector('header.dau a.hieu').textContent") or ''), 'thanh trên thiếu tên Bàn Việc')
    noi = t.tinh("document.body.innerText")
    kiem('Trực tiếp' not in noi, 'W-190: nhãn "Trực tiếp" của trang máy chủ')
    kiem(chu(t, 'ten-man') == 'Hôm nay', 'W-191: đầu trang thiếu tên màn: %r' % chu(t, 'ten-man'))
    kiem(re.search(r'\d{2}/\d{2}/\d{4}', chu(t, 'ngay') or ''), 'W-191: đầu trang thiếu ngày: %r' % chu(t, 'ngay'))


# màn của B24-4/5/6 chưa có trên nhánh này (lượt 3 mục 8: chưa có màn thì chưa hiện nút). Bài nào xét đường tới các màn đó thì dựng màn giả
# (một khối [data-man] rỗng, như màn thật khai khi gộp) rồi vẽ lại: nút tự hiện, đúng như lúc màn thật vào nhánh.
MAN_THIEU = ('tro-ly', 'may-nay', 'gap-chuyen', 'van-phong', 'viec-giao', 'so-sach', 'an-giang')
MAN_GIA = """(function(ds){ds.forEach(function(m){if(document.querySelector('[data-man="'+m+'"]'))return;var s=document.createElement('section');s.dataset.man=m;s.dataset.gia='1';
  s.hidden=true;s.innerHTML='<h1 tabindex="-1">'+m+'</h1>';document.querySelector('main.giua').appendChild(s)});BV.ui.ve(BV.ui.s)})(%s)"""


def man_gia(t, ds=MAN_THIEU):
    t.tinh(MAN_GIA % json.dumps(list(ds)))


def _muc(t):
    return t.tinh("[].map.call(document.querySelectorAll('[data-o=\"moi-man\"] a'),function(a){return a.hidden||a.closest('[hidden]')?'':a.textContent.replace(/\\s+/g,' ').trim()}).filter(Boolean)")


def test_W_194_W_198_thanh_ben_ban_ke_toan(t):
    """Bộ đủ màn: bàn kế toán, An Giang được phép."""
    man_gia(t)
    m = ' | '.join(_muc(t))
    for c in ('Hôm nay', 'Giấy tờ của tôi', 'Sổ sách', 'Việc của bàn', 'An Giang', 'Máy này'):
        kiem(c in m, 'bàn kế toán thiếu mục %s: %s' % (c, m))
    kiem('Việc được giao' not in m, 'bàn kế toán vẫn có Việc được giao: %s' % m)
    # B24-7b: "chưa nối" là mất nối thật; noi.tt rỗng mà bản trạng thái máy chủ còn mới (khung thử ghi trang-thai.json) là đã nối, không "!"
    lai = noi_may_chu({'tt': 'mat', 'lien_lac': int(time.time()) - 900, 'luc': int(time.time())})
    try:
        tai(t)
        m = ' | '.join(_muc(t))
        kiem(re.search(r'Máy này\s*!', m), 'W-198: máy chưa nối máy chủ mà Máy này không có dấu "!": %s' % m)
    finally:
        lai()
        tai(t)
    # W-197: Việc của bàn mở màn Sổ sách (bản đồ màn M17, T061), có chỗ hiện số. Màn Sổ sách làm ở PR sau: có màn rồi thì số phải đúng
    # "sổ tháng chưa tạo + khoản chờ" như trang bản 60 (chốt của review B24-1b PHẢI SỬA 3).
    a = t.tinh("""(function(a){return a?{h:a.getAttribute('href'),so:!!a.querySelector('[data-dem="viec-ban"]')}:null})(
      [].find.call(document.querySelectorAll('[data-o=\"moi-man\"] a'),function(a){return /Việc của bàn/.test(a.textContent)}))""")
    kiem(a and a['h'] == '#man=so-sach' and a['so'], 'W-197: Việc của bàn phải mở #man=so-sach và có chỗ hiện số [data-dem="viec-ban"]: %r' % a)
    if t.tinh("!!document.querySelector('[data-man=\"so-sach\"]:not([data-gia])')"):      # màn thật, không phải màn giả của man_gia
        tai(t)
        so = t.tinh("""fetch('/api/ke-toan',{cache:'no-store'}).then(function(r){return r.json()}).then(function(j){
          var n=(j.quy_trinh||[]).filter(function(q){return q.so&&!q.co}).length+(j.ngan_hang&&j.ngan_hang.co?j.ngan_hang.so_cho||0:0);
          return [n,document.querySelector('[data-dem="viec-ban"]').textContent.trim()]})""")
        kiem(so[1] == (str(so[0]) if so[0] else ''), 'W-197: số trên Việc của bàn phải là số sổ tháng chưa tạo cộng khoản chờ: %r' % so)


def test_W_194_W_198_thanh_ben_ban_van_phong(t):
    """Bộ chưa chuyển, không kế toán: Việc được giao kèm số; không Sổ sách, không Việc của bàn, không An Giang."""
    man_gia(t)
    m = ' | '.join(_muc(t))
    kiem(re.search(r'Việc được giao\s*\d+', m), 'bàn văn phòng thiếu Việc được giao kèm số: %s' % m)
    for c in ('Sổ sách', 'Việc của bàn', 'An Giang'):
        kiem(c not in m, 'bàn văn phòng có %s: %s' % (c, m))


def test_W_200_phim_mui_ten(t):
    t.tinh("document.querySelector('[data-o=\"nut-nguoi\"]').click()")      # menu tài khoản mở thì tiêu điểm vào mục đầu
    a = t.tinh("document.activeElement.textContent.trim()")
    t.phim('ArrowDown')
    b = t.tinh("document.activeElement.textContent.trim()")
    kiem(a != b and t.tinh("!!document.activeElement.closest('[data-o=\"bang-nguoi\"]')"), 'mũi tên xuống không sang mục kế: %r → %r' % (a, b))
    t.phim('ArrowUp')
    kiem(t.tinh("document.activeElement.textContent.trim()") == a, 'mũi tên lên không về mục trước')
    t.phim('Escape')
    kiem(t.tinh("document.activeElement.dataset.o") == 'nut-nguoi', 'Esc phải đóng menu tài khoản, tiêu điểm về nút')


def test_W_010_W_203_W_204_hoi_lai(t):
    """Hỏi /api/state 5 giây một lần; trạng thái khoá đổi thì tự tải lại trang (không về trang cũ)."""
    kiem(t.tinh("BV.ui.chuKy") == 5000, 'W-010: chu kỳ hỏi phải 5 giây')
    t.tinh("""window.__con=1;(function(){var g=window.__fg=window.fetch;window.fetch=function(u,o){return g(u,o).then(function(r){if(String(u).indexOf('/api/state')<0)return r;
      return r.json().then(function(s){s.tram.khoa={can:true};return new Response(JSON.stringify(s))})})};BV.ui.tai()})()""")
    het = time.time() + 6
    while time.time() < het:
        time.sleep(0.2)
        try:
            if t.tinh("document.readyState==='complete'&&!window.__con&&!!window.BV&&location.pathname==='/'"):
                break
        except AssertionError:
            pass
    else:
        t.tinh(LAI_FETCH)
        raise AssertionError('W-204: trạng thái khoá đổi mà trang không tự tải lại (hay tải sang trang khác)')
    cho(t, 200)


def test_W_036_W_228_khong_ro_van_con_file(t):
    """W-228 (điểm tốt; E6): ca "Không rõ" và mất kết nối của trạng thái máy chủ đều nói file vẫn nằm trên máy này; đã nối thì không."""
    lai = noi_may_chu({})
    try:
        # B24-7b: noi.tt rỗng (bàn chỉ Drive, Syncthing tắt) mà bản trạng thái máy chủ còn mới là đã nối; ca "không rõ" thật (bản cũ quá năm
        # phút) ở W-141 (test_b24_man_may_tro_ly) và băng báo ở test_b24_ban_do
        for gt, chu_mc, co_cau in (({}, 'Máy chủ: đang nối', False), ({'tt': 'mat', 'lien_lac': int(time.time()) - 900, 'luc': int(time.time())}, 'Máy chủ: mất kết nối', True),
                                   ({'tt': 'noi', 'lien_lac': int(time.time()), 'luc': int(time.time())}, 'Máy chủ: đang nối', False)):
            giao_dien.S['noi'] = gt
            tai(t)
            kiem(chu(t, 'may-chu') == chu_mc, 'máy chủ %r: chân trái %r' % (gt.get('tt'), chu(t, 'may-chu')))
            cau = hien(t, '[data-o="may-chu-yen"]') and 'file vẫn nằm trên máy này' in (chu(t, 'may-chu-yen') or '').lower()
            kiem(cau == co_cau, 'máy chủ %r: câu "file vẫn nằm trên máy này" %s' % (gt.get('tt'), 'thiếu' if co_cau else 'thừa'))
    finally:
        lai()
        tai(t)


def test_W_328_W_330_chu_trang_may_chu_va_chuong(t):
    noi = t.tinh("document.body.innerText")
    for c in ('Trung tâm điều hành', 'AI-Agent', 'Hệ thống ổn định', 'Có việc cần để ý'):
        kiem(c not in noi, 'chữ của trang máy chủ trên Bàn Việc: %s' % c)
    # giữ lời hỏi /api/state (5 giây) suốt ca: lời hỏi rơi vào giữa hai lệnh là đè màn vừa vẽ bằng BV.ui.ve (như giu() ở test_b24_man_vao_may.py)
    t.tinh("window.__fg328=window.fetch;window.fetch=function(u,o){return String(u).split('?')[0]==='/api/state'?new Promise(function(){}):window.__fg328(u,o)};0")
    try:
        # review UX N2: chuông và chip Cần bạn làm cùng một số, nên "không có việc" chỉ khi Cần bạn làm cũng trống (không hồ sơ, kệ, việc được giao)
        t.tinh("(function(){var s=JSON.parse(JSON.stringify(BV.ui.s));s.tram.ho_so=Object.assign({},s.tram.ho_so,{nhac:[],ho:[],ke:[]});s.tram.viec={};BV.ui.ve(s)})()")
        kiem(not hien(t, '[data-o="chuong"] [data-o="so-nhac"]'), 'W-330: không lời nhắc mà chuông có chấm số')
        t.tinh("document.querySelector('[data-o=\"chuong\"]').click()")
        cho(t)
        kiem('Không có việc nào cần xử lý.' in (chu(t, 'bang-chuong') or ''), 'W-330: bấm chuông khi không có lời nhắc: %r' % chu(t, 'bang-chuong'))
        t.phim('Escape')
        t.tinh("(function(){var s=JSON.parse(JSON.stringify(BV.ui.s));s.tram.ho_so=Object.assign({},s.tram.ho_so,{nhac:[{loai:'ten',ten:'a.pdf'},{loai:'cho',ten:'b.pdf'}]});BV.ui.ve(s)})()")
        kiem(hien(t, '[data-o="chuong"] [data-o="so-nhac"]') and chu(t, 'so-nhac') == '2', 'có 2 lời nhắc mà chuông không hiện số 2')
    finally:
        t.tinh("if(window.__fg328){window.fetch=window.__fg328;delete window.__fg328}0")
    tai(t)


if hasattr(K, 'dang_ky_ca'):
    for _ma, _ham, _bo, _cd in (
            ('W-019..W-020', test_W_019_W_023_khung_va_tieu_de, 'du-man', K.CHE_DO), ('W-022..W-023', test_W_019_W_023_khung_va_tieu_de, 'du-man', K.CHE_DO),
            ('W-026..W-027', test_W_026_W_027_thanh_ben_hom_nay_ho_so, 'du-man', K.CHE_DO),
            ('W-036..W-040', test_W_036_W_040_chan_thanh_ben, 'du-man', K.CHE_DO), ('W-039', test_W_039_mo_thu_muc_cua_toi, 'da-len-drive', K.CHE_DO),
            ('W-017..W-018', test_W_017_W_018_loi_may_chu_len_dong_bao, 'du-man', K.CHE_DO),
            ('W-042..W-043', test_W_042_W_043_dong_bao, 'du-man', K.CHE_DO),
            ('W-201..W-202', test_W_201_W_202_bao_loi_khong_chu_ky_thuat, 'du-man', K.CHE_DO),
            ('H-074', test_H_074_H_078_mo_file_bao_loi, 'du-man', ('thuong',)), ('H-078', test_H_074_H_078_mo_file_bao_loi, 'du-man', ('thuong',)),
            ('W-044..W-046', test_W_044_W_046_W_184_W_185_lop_3d, 'du-man', ('thuong', 'giam')),
            ('W-184..W-185', test_W_044_W_046_W_184_W_185_lop_3d, 'du-man', ('thuong', 'giam')),
            ('W-044..W-046', test_W_044_W_046_W_184_W_185_hinh_tinh, 'du-man', ('khong-webgl',)),
            ('W-184..W-185', test_W_044_W_046_W_184_W_185_hinh_tinh, 'du-man', ('khong-webgl',)),
            ('W-047..W-048', test_W_047_W_048_ve_lai_khi_doi, 'du-man', K.CHE_DO),
            ('W-178..W-180', test_W_178_W_180_phim_va_hop_hoi, 'du-man', K.CHE_DO),
            ('W-037', test_W_037_W_186_khong_tra_loi, 'du-man', K.CHE_DO), ('W-186', test_W_037_W_186_khong_tra_loi, 'du-man', K.CHE_DO),
            ('W-187..W-188', test_W_187_W_191_khung_cu_doi_moi, 'du-man', K.CHE_DO), ('W-190..W-191', test_W_187_W_191_khung_cu_doi_moi, 'du-man', K.CHE_DO),
            ('W-194..W-198', test_W_194_W_198_thanh_ben_ban_ke_toan, 'du-man', K.CHE_DO),
            ('W-194..W-198', test_W_194_W_198_thanh_ben_ban_van_phong, 'chua-chuyen', K.CHE_DO),
            ('W-200', test_W_200_phim_mui_ten, 'du-man', K.CHE_DO),
            ('W-010', test_W_010_W_203_W_204_hoi_lai, 'du-man', K.CHE_DO), ('W-203..W-204', test_W_010_W_203_W_204_hoi_lai, 'du-man', K.CHE_DO),
            ('W-036', test_W_036_W_228_khong_ro_van_con_file, 'du-man', K.CHE_DO), ('W-228', test_W_036_W_228_khong_ro_van_con_file, 'du-man', K.CHE_DO),
            ('W-328..W-330', test_W_328_W_330_chu_trang_may_chu_va_chuong, 'du-man', K.CHE_DO)):
        K.dang_ky_ca(_ma, K.mot_lan(_ham), _bo, _cd)

DONG = {'M01', 'M22', 'M23', 'M26'}
KHONG_PHAI_CUA_PR = {'W-024', 'W-029', 'W-030', 'W-031', 'W-032', 'W-033', 'W-034', 'W-035', 'W-192'}   # bảng tên người dùng: T050 (analyze-2 A2)


# ---------------- trang thật, không móc thử: một lần mở trình duyệt ----------------
class B24ManKhung(unittest.TestCase):

    def test_moi_dong_cua_pr_co_ca(self):
        from test_b24_khong_lui import doc_bang_ke
        thieu = [d['id'] for d in doc_bang_ke() if d['pr'] == 'B24-1b' and d['man'] in DONG and d['loai'] in ('man-moi', 'c')
                 and d['id'] not in KHONG_PHAI_CUA_PR and not K.ca_cua(d['id'])]
        self.assertEqual(thieu, [], 'dòng M01, M22, M23, M26 của PR B24-1b chưa có ca')
        m26 = [c['che_do'] for i in ('W-044', 'W-045', 'W-046', 'W-184', 'W-185') for c in K.ca_cua(i)]
        self.assertEqual({x for cd in m26 for x in cd}, set(K.CHE_DO), 'mỗi dòng M26 có ca ở cả ba chế độ')

    def test_html_truoc_3d(self):
        """FR-012: khung trang nằm sẵn trong HTML trước thư viện 3D và mã cảnh; canh.js chỉ dựng sau khi khung và thao tác đã xong."""
        with open(os.path.join(HERE, 'ban-viec.html'), encoding='utf-8') as f:
            html = f.read()
        self.assertTrue(html.startswith('<!doctype html>'))
        self.assertRegex(html, r'<title>Bàn Việc</title>', 'FR-036: tiêu đề bắt đầu bằng Bàn Việc')
        i = html.find('<script src="/three.min.js"')
        self.assertGreater(i, 0, 'trang chưa nạp three.js theo tuyến /three.min.js')
        for chon in ('class="khung"', 'data-o="bao"', 'data-o3d="tu"', 'class="du-phong"'):
            self.assertTrue(0 < html.find(chon) < i, '%s phải nằm trong HTML trước thư viện 3D' % chon)

    @unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
    def test_trang_that_khong_moc_thu(self):
        self.assertTrue(K.trinh_duyet(), 'CI thiếu Chrome hay Edge: bài trình duyệt B24 HỎNG, chỉ bỏ qua khi KIEM_GIAO_DIEN=0 (analyze-2 C11)')
        url = K.ban_viec_thu(self, bo='du-man', trang=False)
        with urllib.request.urlopen(url, timeout=10) as r:
            phuc_vu = r.read().decode('utf-8')
        self.assertIn('<title>Bàn Việc', phuc_vu, 'FR-036: tiêu đề trong HTML phục vụ')
        self.assertNotIn('__bvThu=', phuc_vu, 'trang thật không có móc thử')
        td = K.TrinhDuyet('thuong', '1366x768')
        self.addCleanup(td.dong)
        td.den(url)
        td.tinh(CHO % 400)
        # Bộ vẽ phần mềm (SwiftShader, Basic Render) mà không móc thử: không dựng 3D, hình tĩnh hiện, khung đủ (FR-013 CHK015, FR-012)
        tt = td.tinh("BV.canh.tt()")
        self.assertTrue(td.tinh("BV.canh.phanMem('ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero)), SwiftShader driver)')"))
        self.assertTrue(td.tinh("BV.canh.phanMem('Microsoft Basic Render Driver')"))
        self.assertFalse(td.tinh("BV.canh.phanMem('ANGLE (Intel, Intel(R) UHD Graphics 620 Direct3D11 vs_5_0 ps_5_0, D3D11)')"))
        if tt['gpu'] and td.tinh("BV.canh.phanMem(%s)" % json.dumps(tt['gpu'])) or tt['tat'] in ('phan-mem', 'khong-webgl'):
            # Chỉ cảnh 3D (canh.js, [data-o3d]) tắt theo P8; bản đồ của bàn B24-DNA vẫn chạy bằng canvas 2D khi không WebGL (plan.md, mục P8 giữ)
            self.assertEqual(td.tinh("document.querySelectorAll('[data-o3d] canvas').length"), 0, 'bộ vẽ phần mềm mà cảnh 3D vẫn có canvas: %r' % tt)
            self.assertTrue(td.tinh("[].every.call(document.querySelectorAll('canvas'),function(c){return !c.closest('[data-o3d]')&&!!c.getContext('2d')})"),
                            'bộ vẽ phần mềm: canvas ngoài cảnh 3D phải là canvas 2D, không dùng WebGL: %r' % tt)
            self.assertIn(tt['tat'], ('phan-mem', 'khong-webgl'))
            self.assertNotEqual(td.tinh("getComputedStyle(document.querySelector('[data-o3d=\"tu\"] svg.du-phong')).display"), 'none')
        else:
            print('\nTrình duyệt thử vẽ bằng GPU thật (%s): phần "bộ vẽ phần mềm" chỉ kiểm bằng hàm' % tt['gpu'], file=sys.stderr)
        self.assertTrue(td.tinh("!!document.querySelector('header.dau a.hieu')&&!!document.querySelector('[data-man=\"hom-nay\"]:not([hidden])')"), 'khung không hiện')
        # Văn phòng trống (khung thử ghi văn phòng không cong_khai): không tên công ty nào, kể cả tên viết sẵn ở van_phong_trong()
        ten = ten_cong_ty_viet_san()
        noi = td.tinh("document.title+'\\n'+document.body.innerText")
        self.assertEqual([x for x in ten if x in noi], [], 'văn phòng trống mà hiện tên công ty')
        # Bản chung của máy chủ (cong_khai) có org khác tên mặc định: khung đổi theo org
        p = os.path.join(giao_dien.S['chung'], 'trang-thai.json')
        with open(p, encoding='utf-8') as f:
            cu = f.read()
        self.addCleanup(viet, p, cu)
        org = 'Công Ty Mẫu Thử Khung %d' % (int(time.time()) % 1000)
        viet(p, json.dumps({'cong_khai': True, 'name': 'Mẫu Thử', 'org': org, 'ver': 1, 'luc': int(time.time()),
                            'staff': [{'name': 'NhanvienD', 'online': True}]}, ensure_ascii=False))
        td.tinh("BV.ui.tai()")
        td.tinh(CHO % 100)
        self.assertEqual(td.tinh("document.querySelector('[data-o=\"cong-ty\"]').textContent"), org)
        self.assertEqual(td.tinh("document.title"), 'Bàn Việc · ' + org)
        self.assertEqual([x for x in td.loi], [], 'lỗi JavaScript trên trang thật')
