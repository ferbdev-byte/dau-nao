# -*- coding: utf-8 -*-
"""B24 (T024): vào máy: màn khoá M02, đặt tên và mật khẩu lần đầu M03, cập nhật và hộp "Vừa lên bản" M04, Chuẩn bị máy M05. Bài CI trình duyệt.

Ca theo dòng bảng kê đăng ký vào sổ khung.CA (M02: W-008, W-205 đến W-213; M03: W-214 đến W-218; M04: W-009, W-011, W-041, W-219 đến
W-223, H-051 đến H-057, H-053 chỉ có chủ ở đây (analyze-2 A2); M05: W-053 đến W-064, H-065, H-071; H-064 là ca điểm tốt FR-004 của M05).
Khung "không roll back" (test_b24_khong_lui.py) chạy chúng trên trang thử của nó, phiên mẫu đã đăng nhập: trạng thái khoá, bản mới, Chuẩn bị
máy được dựng bằng cách vẽ một trạng thái (BV.ui.ve) hay bọc lời /api/state của trang; mọi lời gọi /api còn lại là thật.

Lớp B24ManVaoMay mở MỘT trình duyệt trên trang thật (không móc thử), Bàn Việc chưa đăng nhập: màn khoá nối /api đăng nhập thật; rồi kiểm
"mục phải thấy nằm trong màn đầu" ở 1366x690 và 1366x768 (design-decision mục 2).

Hợp đồng trang dùng ở đây (van-phong/src/ban-viec): BV.ui.ve(s), BV.ui.tai(); màn khoá [data-man="khoa"] với [data-o="khoa-…"]; nút con
mắt [data-mat="<data-o của ô>"] có aria-pressed; màn cập nhật [data-o="cap-nhat"] (alertdialog); hộp [data-o="vua-len"] trong thanh bên;
Chuẩn bị máy [data-o="chuan-bi"] trong màn Hôm nay; mục phải thấy mang [data-phai-thay]; ô cảnh [data-o3d="khoa"], [data-o3d="chuan-bi"];
BV.canh.tt().o là data-o3d của ô đang giữ canvas, .tang là số tầng tủ đã dựng.
"""
import contextlib
import inspect
import io
import re

from khung import *  # noqa: F401,F403
import khung as K
from test_b24_man_khung import CHO, LAI_FETCH, bao_sau, cho, cho_khi, chu, HEN_CHAY, hen_chay, hen_giu, hen_tra, hien, khi_mat_ket_noi, kiem, tai

import lo_drive  # noqa: E402
import khoi_dong  # noqa: E402

P11 = ('Sắp xếp (Organize)', 'Thêm lối tắt (Add shortcut)', 'Tất cả vị trí (All locations)', 'Drive của tôi (My Drive)', 'Thêm (Add)')   # plan P11
TIENG_ANH = {'Organize', 'Add shortcut', 'All locations', 'My Drive', 'Add'}
SAI_MK = 'Mật khẩu không đúng. Gõ lại, bấm hình con mắt để xem chữ vừa gõ, rồi bấm Đăng nhập.'   # design-decision mục 2
QUEN = 'Quên mật khẩu? Nhắn người điều hành cấp mật khẩu tạm'
CHO_1_PHUT = 'Chờ quá 1 phút chưa tự mở lại thì bấm đúp lối tắt Bàn Việc trên Desktop.'   # FR-029
CN_LOI = ('Chưa cập nhật được: bản mới chưa về trọn, hoặc Bàn Việc không ghi được vào thư mục của nó. Bạn dùng tiếp được; nửa giờ nữa '
          'Bàn Việc mời lại.')
GMAIL = 'bls.nguyenthimau@gmail.com'
DAN_KHOA = 'Gõ mật khẩu của bạn để vào. Máy này nhớ đăng nhập 30 ngày, tới khi bạn bấm Đăng xuất.'   # W-333: câu của B34, chức năng thật
MO_LAI = 'Bấm đúp biểu tượng Bàn Việc để mở lại. Bản mới đã được thay xong.'   # W-335 (B34: Bàn Việc chạy ở khay)

# Bọc fetch của trang: lời /api/state đi qua __gia.state (sửa trạng thái), đường trong __gia.tra trả lời giả. LAI_FETCH trả fetch thật.
GIA = r"""window.__fg=window.__fg||window.fetch;window.__gia={state:function(s){var t=s.tram;%s},tra:%s};
window.fetch=function(u,o){var d=String(u).split('?')[0],g=window.__gia;if(g.tra[d]!==undefined)return Promise.resolve(new Response(JSON.stringify(g.tra[d])));
 return window.__fg(u,o).then(function(r){if(d!=='/api/state')return r;return r.json().then(function(s){g.state(s);return new Response(JSON.stringify(s))})})};0"""
PHAI_THAY = r"""(function(chon){var ra=[],n=0;var g=document.querySelector('main.giua');if(g)g.scrollTop=0;scrollTo(0,0);
 [].forEach.call(document.querySelectorAll(chon),function(e){if(!e.getClientRects().length||e.closest('[hidden]'))return;n++;
  var b=e.getBoundingClientRect(),ok=b.top>=-0.5&&b.left>=-0.5&&b.bottom<=innerHeight+0.5&&b.right<=innerWidth+0.5;
  for(var p=e.parentElement;ok&&p&&p!==document.body;p=p.parentElement){var s=getComputedStyle(p);
   if(/(auto|scroll|hidden)/.test(s.overflowY)){var q=p.getBoundingClientRect();if(b.top<q.top-0.5||b.bottom>q.bottom+0.5)ok=false}}
  if(ok){var x=document.elementFromPoint(b.left+Math.min(b.width/2,20),b.top+b.height/2);ok=!!x&&(x===e||e.contains(x))}
  if(!ok)ra.push((e.dataset.o||e.tagName)+' "'+(e.textContent||'').trim().slice(0,30)+'" '+Math.round(b.top)+'-'+Math.round(b.bottom))});
 return {n:n,ngoai:ra}})(%s)"""
XONG_TAI = "document.readyState==='complete'&&!window.__con&&!!window.BV&&!!BV.ui&&!!BV.ui.s"


def setUpModule():
    K.bat_dau_b24()


def ve(t, sua):
    """Vẽ một trạng thái: bản sao của lời /api/state gần nhất, sửa bằng đoạn js sua (biến s, t = s.tram)."""
    t.tinh("(function(){var s=JSON.parse(JSON.stringify(BV.ui.s)),t=s.tram;%s;BV.ui.ve(s)})()" % sua)
    cho(t, 80)


def gia(t, sua, tra=None):
    """Từ giờ mọi lời /api/state của trang đi qua sua; tra: {đường: lời giả}. Hỏi lại một lần."""
    t.tinh(GIA % (sua, json.dumps(tra or {}, ensure_ascii=False)))
    tai(t)


def giu(t):
    """Giữ màn vẽ bằng ve(): lời /api/state hỏi định kỳ (5 giây) không bao giờ trả, các đường khác vẫn tới Bàn Việc thật. lai(t) trả lại.
    Gọi TRƯỚC ve() (lời hỏi 5 giây rơi vào giữa là đè mất màn vừa vẽ); đang giữ thì không gọi tai(t): BV.ui.tai() không bao giờ xong."""
    t.tinh("window.__fg=window.__fg||window.fetch;window.fetch=function(u,o){return String(u).split('?')[0]==='/api/state'?new Promise(function(){}):window.__fg(u,o)};0")


def lai(t):
    t.tinh(LAI_FETCH + "delete window.__gia;0")
    tai(t)


def cho_tai_lai(t, js, han=8):
    """Chạy js; đợi trang tự tải lại (đánh dấu window.__con mất) và vẽ xong. Trả đường dẫn của trang sau khi tải lại."""
    t.tinh("window.__con=1;" + js + ";0")
    het = time.time() + han
    while time.time() < het:
        time.sleep(0.2)
        try:
            if t.tinh(XONG_TAI):
                cho(t, 150)
                return t.tinh("location.pathname")
        except AssertionError:
            pass
    raise AssertionError('trang không tự tải lại trong %d giây' % han)


def gia_tri(t, o):
    return t.tinh("(function(e){return e?e.value:null})(document.querySelector('[data-o=\"%s\"]'))" % o)


def go(t, o, gt):
    t.tinh("(function(e){e.focus();e.value=%s;e.dispatchEvent(new Event('input',{bubbles:true}))})(document.querySelector('[data-o=\"%s\"]'))"
           % (json.dumps(gt), o))


def bam(t, chon):
    t.tinh("document.querySelector(%s).click()" % json.dumps(chon))
    cho(t, 120)


def gui_form(t):
    t.tinh("document.querySelector('[data-o=\"khoa-f\"]').requestSubmit()")
    cho(t, 400)


def khoa_tt(**k):
    d = {'can': True, 'co_tk': True, 'bi_khoa': False, 'ten': '', 'doi': False}
    d.update(k)
    return "t.khoa=%s" % json.dumps(d, ensure_ascii=False)


def mo_khoa_lai():
    """Ca gõ sai mật khẩu thật: một lần đăng nhập đúng đặt lại bộ đếm sai của máy chủ (tram/khoa.py SAI), các ca sau không bị chờ."""
    khoa.dang_nhap(giao_dien.S['thu_muc'], K.MK_MAU)


def mat(t, o):
    """Nút con mắt của ô o: (tên, (aria-pressed, kiểu ô) trước, sau một lần bấm, sau lần bấm thứ hai)."""
    q = "document.querySelector('[data-mat=\"%s\"]')" % o
    if not t.tinh("(function(b){return !!b&&b.getClientRects().length>0&&!b.closest('[hidden]')})(%s)" % q):
        return None
    ten = t.tinh("(function(b){return (b.getAttribute('aria-label')||b.textContent||'').trim()})(%s)" % q)

    def kieu():
        return [t.tinh(q + ".getAttribute('aria-pressed')"), t.tinh("document.querySelector('[data-o=\"%s\"]').type" % o)]
    a = kieu()
    t.tinh(q + ".click()")
    b = kieu()
    t.tinh(q + ".click()")
    return ten, a, b, kieu()


def ld(buoc, dong, **k):
    """Khoá lo_drive mẫu, đúng dạng tram/lo_drive.LoDrive.trang_thai."""
    d = {'tt': 'dang', 'buoc': buoc, 'dang_chay': False, 'dong': [{'ten': t, 'tt': tt, 'cau': c} for t, (tt, c) in zip(lo_drive.D, dong)],
         'nut': None, 'nut_phu': None, 'thu_lai': False, 'ten_ban': 'NhanvienD', 'noi_lam': '', 'theo': '', 'ho_ten': 'Nguyễn Thị Mẫu', 'gmail': GMAIL,
         'gmail_loi': False, 'thieu_ho_ten': False}
    d.update(k)
    return "t.lo_drive=%s" % json.dumps(d, ensure_ascii=False)


def cau(k):
    """Lời bước của tram/lo_drive.py lúc cờ giao diện mới đang bật (bài chạy với cờ bật)."""
    f = getattr(lo_drive, '_cau', None)
    return f(k) if f else lo_drive.CAU[k]


def chu_cb(t):
    return t.tinh("(function(c){return c?c.innerText:''})(document.querySelector('[data-o=\"chuan-bi\"]'))")


# ---------------- M02 màn khoá ----------------
def test_W_205_W_210_W_213_man_khoa(t):
    """W-205: màn khoá phủ trang, tên công ty theo bản chung (cong_khai), "Bàn Việc của <tên>"; W-206 (điểm tốt): hai dòng "Bàn:" và
    "Máy tính:"; W-207 lời dặn; W-208, W-209 ẩn ô và nút; W-210 ô mật khẩu; W-213 nay có con mắt, có "Quên mật khẩu?" ngay dưới nút Đăng nhập,
    không có "nhớ đăng nhập"."""
    try:
        giu(t)
        ve(t, khoa_tt(ten='NhanvienD Mẫu') + ";t.ten='NhanvienD';t.may='PC-NHANVIEND';s.cong_khai=true;s.org='Công Ty Mẫu Khoá'")
        kiem(hien(t, '[data-man="khoa"]') and not hien(t, 'main.giua') and not hien(t, 'header.dau'), 'chưa đăng nhập mà không có màn khoá phủ trang')
        kiem(chu(t, 'khoa-cty') == 'Công Ty Mẫu Khoá', 'W-205: tên công ty theo bản chung: %r' % chu(t, 'khoa-cty'))
        kiem(chu(t, 'khoa-ten') == 'Bàn Việc của NhanvienD Mẫu', 'W-205: %r' % chu(t, 'khoa-ten'))
        kiem(chu(t, 'khoa-ban') == 'Bàn: NhanvienD' and chu(t, 'khoa-may') == 'Máy tính: PC-NHANVIEND',
             'W-206 (điểm tốt): hai dòng "Bàn:" và "Máy tính:": %r %r' % (chu(t, 'khoa-ban'), chu(t, 'khoa-may')))
        kiem(chu(t, 'khoa-dan') == DAN_KHOA, 'W-207, W-333: %r' % chu(t, 'khoa-dan'))
        o = t.tinh("(function(e){return {t:e.type,a:e.autocomplete,m:e.maxLength,f:document.activeElement===e,"
                   "ten:e.labels&&e.labels.length?e.labels[0].textContent.trim():''}})(document.querySelector('[data-o=\"khoa-mk\"]'))")
        kiem(o['t'] == 'password' and o['a'] == 'current-password' and o['m'] == 200 and o['f'] and o['ten'], 'W-210: ô mật khẩu sai: %r' % o)
        m = mat(t, 'khoa-mk')
        kiem(m and m[0] and m[1] == ['false', 'password'] and m[2] == ['true', 'text'] and m[3] == ['false', 'password'],
             'W-213: nút con mắt phải có tên truy cập, bấm thì hiện chữ, bấm lại thì ẩn: %r' % (m,))
        q = t.tinh("""(function(){var n=document.querySelector('[data-o="khoa-nut"]'),q=document.querySelector('[data-o="khoa-quen"]');if(!n||!q)return null;
          var a=n.getBoundingClientRect(),b=q.getBoundingClientRect();return {n:n.textContent.trim(),q:q.textContent.trim(),cach:b.top-a.bottom,
          sau:!!(n.compareDocumentPosition(q)&4)}})()""")
        kiem(q and q['n'] == 'Đăng nhập' and q['q'] == QUEN and q['sau'] and 0 <= q['cach'] <= 40,
             'W-213: "%s" phải nằm ngay dưới nút Đăng nhập: %r' % (QUEN, q))
        kiem(not t.tinh("!!document.querySelector('[data-man=\"khoa\"] input[type=checkbox]')") and
             not re.search(r'nhớ đăng nhập', t.tinh("[].map.call(document.querySelectorAll('[data-man=\"khoa\"] label,[data-man=\"khoa\"] button'),"
                                                    "function(e){return e.textContent}).join(' ')"), re.I), 'W-213: không có ô "nhớ đăng nhập"')
        ve(t, khoa_tt() + ";t.ten='';t.may='PC-NHANVIEND';s.cong_khai=false")
        kiem(chu(t, 'khoa-ten') == 'Bàn Việc' and chu(t, 'khoa-dan') == 'Gõ mật khẩu người điều hành cấp cho bàn này.', 'W-207: chưa đặt tên')
        kiem(chu(t, 'khoa-ban') == 'Bàn: chưa rõ tên' and not chu(t, 'khoa-cty'), 'W-205, W-206: bàn chưa rõ tên, văn phòng trống: %r %r'
             % (chu(t, 'khoa-ban'), chu(t, 'khoa-cty')))
        for k, dan in (({'co_tk': False}, 'Bàn này chưa có tài khoản. Báo người điều hành tên bàn và tên máy ở trên để được cấp mật khẩu. Máy này '
                         'nhận sau khi đồng bộ, không cần mở lại.'), ({'bi_khoa': True}, 'Tài khoản của bàn này đang bị khoá. Hỏi người điều hành.')):
            ve(t, khoa_tt(**k))
            kiem(chu(t, 'khoa-dan') == dan, 'W-208, W-209: %r' % chu(t, 'khoa-dan'))
            kiem(not hien(t, '[data-o="khoa-mk"]') and not hien(t, '[data-o="khoa-nut"]'), 'W-208, W-209: phải ẩn ô và nút')
    finally:
        lai(t)
    kiem(not hien(t, '[data-man="khoa"]') and hien(t, 'header.dau'), 'trạng thái đã vào mà còn màn khoá')


def test_W_211_W_212_dang_nhap_that(t):
    """W-212: gõ sai thì lời mới (design-decision mục 2), ô bị xoá, tiêu điểm về ô; gõ lại thì lời tắt; mất kết nối: "Chưa vào được." (W-333).
    W-211: Enter là gửi (biểu mẫu); đúng mật khẩu thì tải lại cùng trang, vẫn ở giao diện mới. Mọi lời gọi là /api/dang-nhap thật."""
    try:
        giu(t)
        ve(t, khoa_tt(ten='NhanvienD Mẫu'))
        kiem(t.tinh("(function(f){return !!f&&f.tagName==='FORM'&&!!f.querySelector('[data-o=\"khoa-nut\"][type=submit],[data-o=\"khoa-nut\"]:not([type])')})"
                    "(document.querySelector('[data-o=\"khoa-f\"]'))"), 'W-211: ô mật khẩu nằm trong biểu mẫu có nút gửi (Enter là gửi)')
        go(t, 'khoa-mk', 'sai-mat-khau-thu')
        gui_form(t)
        kiem(chu(t, 'khoa-loi') == SAI_MK and hien(t, '[data-o="khoa-loi"]'), 'W-212: lời sai mật khẩu: %r' % chu(t, 'khoa-loi'))
        kiem(gia_tri(t, 'khoa-mk') == '' and t.tinh("document.activeElement===document.querySelector('[data-o=\"khoa-mk\"]')"), 'W-212: sai thì xoá ô, tiêu điểm về ô')
        kiem(t.tinh("document.querySelector('[data-o=\"khoa-loi\"]').getAttribute('role')") == 'alert', 'lời lỗi phải role=alert')
        go(t, 'khoa-mk', 'a')
        kiem(not hien(t, '[data-o="khoa-loi"]'), 'W-212: gõ lại thì lời lỗi tắt')
        x = khi_mat_ket_noi(t, lambda: (gui_form(t), chu(t, 'khoa-loi'))[1])
        kiem(x == 'Chưa vào được.', 'W-212, W-333: mất kết nối: %r' % x)
        mo_khoa_lai()
        if t.che_do == 'thuong':           # đăng nhập đúng: tải lại cùng trang (một lần là đủ)
            go(t, 'khoa-mk', K.MK_MAU)
            p = cho_tai_lai(t, "document.querySelector('[data-o=\"khoa-f\"]').requestSubmit()")
            kiem(p == '/' and hien(t, 'header.dau') and not hien(t, '[data-man="khoa"]'), 'W-211: đăng nhập đúng mà không về giao diện mới: %r' % p)
    finally:
        mo_khoa_lai()
        lai(t)


def test_W_008_chua_dang_nhap(t):
    """W-008: /api trả "Chưa đăng nhập…" (khoa: true): dòng báo nói lời đó và trang tự tải lại, vẫn là giao diện mới có màn khoá."""
    gia(t, '', {'/api/mo': {'loi': 'Chưa đăng nhập. Mở lại cửa sổ Bàn Việc rồi gõ mật khẩu.', 'khoa': True}})
    try:
        p = cho_tai_lai(t, "BV.post('/api/mo',{ten:'a.pdf'})")
        kiem(p == '/' and t.tinh("!!document.querySelector('[data-man=\"khoa\"]')"), 'W-008: tải lại phải ở trang mới có màn khoá: %r' % p)
    finally:
        lai(t)


# ---------------- M03 đặt tên và mật khẩu lần đầu ----------------
def test_W_214_W_218_dat_mat_khau(t):
    """W-214 đến W-218: màn đặt tên và mật khẩu lần đầu: con mắt ở cả hai ô (design-decision mục 8 dòng 5), lời kiểm trước khi gửi,
    lời của máy chủ (/api/doi-mat-khau thật, mật khẩu có dấu cách cuối nên máy chủ từ chối, không đổi gì)."""
    try:
        giu(t)
        ve(t, khoa_tt(doi=True))
        kiem(chu(t, 'khoa-ten') == 'Đặt tên và mật khẩu của bạn', 'W-214: %r' % chu(t, 'khoa-ten'))
        kiem(chu(t, 'khoa-dan') == ('Mật khẩu được cấp chỉ dùng để vào lần đầu. Viết tên của bạn và đặt một mật khẩu mới, ít nhất 8 ký tự. '
                                    'Từ lần sau chỉ mật khẩu mới dùng được.'), 'W-214: %r' % chu(t, 'khoa-dan'))
        o = t.tinh("""(function(q){var a=q('khoa-ten-o'),b=q('khoa-mk'),c=q('khoa-mk2');if(!a||!b||!c)return null;return {a:[a.maxLength,a.placeholder,document.activeElement===a],
          b:[b.placeholder,b.autocomplete,b.type],c:[c.placeholder,c.type,c.getClientRects().length>0]}})(function(o){return document.querySelector('[data-o="'+o+'"]')})""")
        kiem(o and o['a'] == [40, 'Tên của bạn, ví dụ Nguyễn Thị Mẫu', True], 'W-215: ô tên: %r' % (o,))
        kiem(o['b'] == ['Mật khẩu mới, ít nhất 8 ký tự', 'new-password', 'password'] and o['c'] == ['Gõ lại mật khẩu mới', 'password', True], 'W-216: %r' % o)
        for x in ('khoa-mk', 'khoa-mk2'):
            m = mat(t, x)
            kiem(m and m[0] and m[2] == ['true', 'text'] and m[3] == ['false', 'password'], 'M03: con mắt ở ô %s: %r' % (x, m))
        kiem(chu(t, 'khoa-nut') == 'Lưu và vào', 'W-217: %r' % chu(t, 'khoa-nut'))
        for ten, a, b, loi, o_loi in (('', 'abcdefgh', 'abcdefgh', 'Viết tên của bạn.', 'khoa-ten-o'),
                                      ('NhanvienD', 'ngan', 'ngan', 'Mật khẩu mới cần ít nhất 8 ký tự.', 'khoa-mk'),
                                      ('NhanvienD', 'abcdefgh', 'abcdefgx', 'Hai lần gõ mật khẩu mới chưa giống nhau.', 'khoa-mk2')):
            go(t, 'khoa-ten-o', ten)
            go(t, 'khoa-mk', a)
            go(t, 'khoa-mk2', b)
            gui_form(t)
            kiem(chu(t, 'khoa-loi') == loi and t.tinh("document.activeElement===document.querySelector('[data-o=\"%s\"]')" % o_loi),
                 'W-218: %r' % chu(t, 'khoa-loi'))
        go(t, 'khoa-ten-o', 'NhanvienD Mẫu')         # dấu cách cuối: trang cho qua, máy chủ từ chối, không ghi mật khẩu nào
        go(t, 'khoa-mk', 'mat-khau-moi ')
        go(t, 'khoa-mk2', 'mat-khau-moi ')
        gui_form(t)
        kiem(chu(t, 'khoa-loi') == 'Mật khẩu mới không quá 200 ký tự và không bắt đầu hay kết thúc bằng dấu cách.', 'W-218: lời máy chủ: %r' % chu(t, 'khoa-loi'))
    finally:
        lai(t)


# ---------------- M04 cập nhật, Vừa lên bản ----------------
def qua_150_giay(t, giua=None):
    """Bấm Cập nhật (lời /api/cap-nhat, /api/ping đã giả sẵn) rồi cho trang thấy đã quá 150 giây: hẹn hỏi lại 2 giây (rồi 1,5 giây) của màn
    cập nhật do ca giữ và bấm, đồng hồ trang tiến 151 giây, thay ngủ thật 2,2 giây. giua: phép kiểm lúc vừa bấm. Ca gọi hen_tra(t) khi xong."""
    hen_giu(t, 2000, 1500)
    bam(t, '[data-o="cn-nut"]')
    cho_khi(t, "(window.__hen||[]).some(function(h){return h.ms===2000})", 5000)
    if giua:
        giua()
    t.tinh("(function(){var g=Date.now;Date.now=function(){return g()+151000}})()")
    kiem(hen_chay(t, 2000) == 1, 'màn cập nhật không hẹn hỏi lại Bàn Việc sau 2 giây')
    cho_khi(t, "document.querySelector('[data-o=\"cn-ten\"]').textContent.indexOf('Chưa thấy')>=0", 3000)


def test_W_219_W_222_H_051_H_052_H_056_cap_nhat(t):
    """W-219, H-051: màn "Có bản Bàn Việc mới" phủ trang (alertdialog), danh sách cuộn được, MỘT nút, không ô mật khẩu, dòng chờ quá 1 phút
    (điểm tốt W-219, W-220, H-051, H-056; FR-029), kể cả khi đang ở màn khoá. W-221, H-052: lời của /api/cap-nhat thật. W-220: bấm thì "Đang cập
    nhật", hỏi /api/ping, bản mới lên thì tải lại, vẫn giao diện mới. W-222: quá 150 giây chưa thấy. H-056: phiên giữ qua lần thay bản."""
    gi = ['Dòng thử %d có gì mới.' % i for i in range(14)]
    co_moi = "t.ban_moi=true;t.ban_moi_gi=%s" % json.dumps(gi, ensure_ascii=False)
    cu = {k: giao_dien.S.get(k) for k in ('ban_moi', 'ban_moi_tu')}
    try:
        gia(t, co_moi)
        r = t.tinh("""(function(d){if(!d||d.closest('[hidden]'))return null;var nut=[].filter.call(d.querySelectorAll('button'),function(b){return b.getClientRects().length>0});
          var g=d.querySelector('[data-o="cn-gi"]'),k=document.querySelector('.khung');return {role:d.getAttribute('role'),modal:d.getAttribute('aria-modal'),
          nut:nut.map(function(b){return b.textContent.trim()}),mk:d.querySelectorAll('input').length,tieu:document.activeElement===nut[0],
          gi:g?g.querySelectorAll('li').length:0,cuon:g?/auto|scroll/.test(getComputedStyle(g).overflowY):false,khung:!!(k&&k.inert)}})(document.querySelector('[data-o="cap-nhat"]'))""")
        kiem(r and r['role'] == 'alertdialog' and r['modal'] == 'true', 'W-219: màn cập nhật phải là alertdialog phủ trang: %r' % (r,))
        kiem(r['nut'] == ['Cập nhật'] and r['mk'] == 0 and r['tieu'], 'W-220, H-051, H-056: một nút Cập nhật, không đòi mật khẩu, nút lấy tiêu điểm: %r' % r)
        kiem(r['gi'] == len(gi) and r['cuon'] and r['khung'], 'W-219: danh sách cuộn được, khung trang không bấm được: %r' % r)
        kiem(chu(t, 'cn-ten') == 'Có bản Bàn Việc mới', 'W-219: %r' % chu(t, 'cn-ten'))
        kiem(chu(t, 'cn-dan') == ('Bấm Cập nhật để dùng tiếp. Mất chừng nửa phút; không phải tải hay cài gì, và việc đang làm không mất. Bản mới có:'),
             'W-219: %r' % chu(t, 'cn-dan'))
        kiem(chu(t, 'cn-cho') == CHO_1_PHUT and hien(t, '[data-o="cn-cho"]'), 'FR-029: dòng chờ quá 1 phút: %r' % chu(t, 'cn-cho'))
        giu(t)                            # trạng thái khoá chỉ vẽ được bằng ve(); lời hỏi 5 giây không được đè nó
        ve(t, khoa_tt(ten='NhanvienD Mẫu') + ";t.ban_moi=true;t.ban_moi_gi=[]")
        kiem(hien(t, '[data-o="cap-nhat"]') and t.tinh("(function(m){return !!m&&(m.inert||!!m.closest('[inert]'))})(document.querySelector('[data-man=\"khoa\"]'))"),
             'H-056: đang khoá mà có bản mới: vẫn một nút Cập nhật, không đòi đăng nhập')
        gia(t, co_moi)
        bam(t, '[data-o="cn-nut"]')
        cho(t, 300)
        kiem(chu(t, 'cn-loi') == CN_LOI and hien(t, '[data-o="cn-loi"]'), 'W-221, H-052: lời /api/cap-nhat thật: %r' % chu(t, 'cn-loi'))
        kiem(not t.tinh("document.querySelector('[data-o=\"cn-nut\"]').disabled"), 'W-221: lỗi thì bấm lại được')
        ban = t.tinh("BV.ui.s.tram.phien_ban")
        if t.che_do == 'thuong':
            gia(t, "t.ban_moi=true;t.ban_moi_gi=[]", {'/api/cap-nhat': {'ok': True}, '/api/ping': {'tram': True, 'phien_ban': ban}})
            try:
                qua_150_giay(t, lambda: kiem(
                    chu(t, 'cn-ten') == 'Đang cập nhật Bàn Việc' and chu(t, 'cn-dan') == 'Chờ chừng nửa phút. Trang này tự mở lại khi bản mới chạy lên.'
                    and not hien(t, '[data-o="cn-nut"]') and hien(t, '[data-o="cn-cho"]'), 'W-220: đang cập nhật: %r' % chu(t, 'cn-dan')))
                kiem(chu(t, 'cn-ten') == 'Chưa thấy Bàn Việc chạy lại' and chu(t, 'cn-dan') == MO_LAI,
                     'W-222, W-335: %r' % chu(t, 'cn-dan'))
            finally:
                hen_tra(t)
            t.td.tai_lai()
            cho(t, 200)
            gia(t, "t.ban_moi=true;t.ban_moi_gi=[]", {'/api/cap-nhat': {'ok': True}, '/api/ping': {'tram': True, 'phien_ban': ban + 1}})
            hen_giu(t, 2000, 1500)        # hẹn hỏi lại do ca bấm, đồng hồ trang tiến quá 3 giây: thấy bản mới thì trang tự tải lại, không chờ thật 3,5 giây
            try:
                p = cho_tai_lai(t, "document.querySelector('[data-o=\"cn-nut\"]').click();(function h(){if(!(window.__hen||[]).some(function(x){return x.ms===2000}))"
                                   "return window.__henGoc.st.call(window,h,16);var g=Date.now;Date.now=function(){return g()+3100};" + HEN_CHAY % 2000 + "})()")
            finally:
                hen_tra(t)
            kiem(p == '/' and t.tinh("!!document.querySelector('header.dau a.hieu')"), 'W-220: cập nhật xong tải lại phải vẫn ở giao diện mới: %r' % p)
        # H-056: Bàn Việc cất phiên trước khi thay bản, bản mới nhận lại: không phải đăng nhập lại
        f = os.path.join(TMP, 'phien-thu-%d.tam' % os.getpid())
        truoc = set(khoa.PHIEN_CHO)
        khoa.cat_phien(f)
        try:
            kiem(khoa.nhan_phien(f) >= 1, 'H-056: bản mới phải nhận lại phiên đang mở')
        finally:
            for k in set(khoa.PHIEN_CHO) - truoc:
                khoa.PHIEN_CHO.pop(k, None)
    finally:
        giao_dien.S.update(cu)
        lai(t)
    kiem(not hien(t, '[data-o="cap-nhat"]'), 'không có bản mới mà còn màn cập nhật')


def test_W_009_W_011_co_ban_moi(t):
    """W-009: có bản mới thì lệnh bị chặn (409) với lời "Có bản Bàn Việc mới…", trang hỏi lại và hiện màn cập nhật. W-011: /api/ping."""
    cu = giao_dien.S.get('ban_moi')
    giao_dien.S['ban_moi'] = True
    try:
        x = bao_sau(t, "BV.post('/api/mo',{ten:'a.pdf'})")
        kiem(x == 'Có bản Bàn Việc mới. Bấm Cập nhật để dùng tiếp.', 'W-009: %r' % x)
        tai(t)
        kiem(hien(t, '[data-o="cap-nhat"]'), 'W-009: có bản mới mà trang không hiện màn cập nhật')
    finally:
        giao_dien.S['ban_moi'] = cu
        tai(t)
    p = t.tinh("fetch('/api/ping',{cache:'no-store'}).then(function(r){return r.json()})")
    kiem(p == {'tram': True, 'phien_ban': tram.PHIEN_BAN}, 'W-011: %r' % p)


def test_W_333_W_335_chu_b34(t):
    """W-333 (M02): câu B34 "nhớ đăng nhập 30 ngày" ở màn khoá và lời mất kết nối "Chưa vào được."; W-334 (M03): gợi ý ô mật khẩu mới;
    W-335 (M04): quá 150 giây chưa thấy Bàn Việc chạy lại thì bảo bấm đúp biểu tượng (B34: Bàn Việc ở khay)."""
    try:
        giu(t)
        ve(t, khoa_tt(ten='NhanvienD Mẫu'))
        kiem(chu(t, 'khoa-dan') == DAN_KHOA, 'W-333: %r' % chu(t, 'khoa-dan'))
        go(t, 'khoa-mk', 'x')
        x = khi_mat_ket_noi(t, lambda: (gui_form(t), chu(t, 'khoa-loi'))[1])
        kiem(x == 'Chưa vào được.', 'W-333: mất kết nối: %r' % x)
        giu(t)                            # khi_mat_ket_noi trả fetch thật: giữ lại trước lần vẽ kế
        ve(t, khoa_tt(doi=True))
        kiem(t.tinh("document.querySelector('[data-o=\"khoa-mk\"]').placeholder") == 'Mật khẩu mới, ít nhất 8 ký tự', 'W-334')
    finally:
        lai(t)
    if t.che_do != 'thuong':              # lượt chờ 150 giây chỉ cần ở một lần mở
        return
    try:
        ban = t.tinh("BV.ui.s.tram.phien_ban")
        gia(t, "t.ban_moi=true;t.ban_moi_gi=[]", {'/api/cap-nhat': {'ok': True}, '/api/ping': {'tram': True, 'phien_ban': ban}})
        qua_150_giay(t)
        kiem(chu(t, 'cn-dan') == MO_LAI, 'W-335: %r' % chu(t, 'cn-dan'))
    finally:
        hen_tra(t)
        t.td.tai_lai()
        cho(t, 200)


def test_W_342_W_344_W_345_W_349_W_351_co_gi_moi(t):
    """W-342, W-344, W-345, W-349, W-351 (M04): những dòng "có gì mới" thật của bản 70 đến 73, 75, 77 và 79 (tram.THAY_DOI) hiện đủ, đúng chữ, trong
    danh sách của màn cập nhật."""
    ds = [x for b in (79, 77, 75, 73, 72, 71, 70) for x in tram.THAY_DOI[b]]
    try:
        gia(t, "t.ban_moi=true;t.ban_moi_gi=%s" % json.dumps(ds, ensure_ascii=False))
        li = t.tinh("[].map.call(document.querySelectorAll('[data-o=\"cn-gi\"] li'),function(l){return l.textContent.trim()})")
        kiem(li == ds, 'W-342, W-344, W-345, W-349, W-351: %r' % li)
    finally:
        lai(t)


def test_W_041_W_223_H_057_vua_len_ban(t):
    """W-041, W-223, H-057: vừa lên bản thì hộp "Bàn Việc vừa lên bản <N>" nằm đầu vùng giữa (lượt 2: không còn thanh bên) (không phủ trang, không lấy tiêu điểm),
    "Có gì mới:", tối đa 10 dòng, nút "Đã hiểu" gọi /api/da-hieu thật (Bàn Việc nhớ bản đã báo)."""
    cu = giao_dien.S.get('ban_da_xem')
    try:
        gia(t, "var n=t.phien_ban;t.ban_moi=false;t.ban_da_xem=n-1;t.thay_doi={};t.thay_doi[n]=%s"
            % json.dumps(['Dòng mới %d.' % i for i in range(12)], ensure_ascii=False))
        r = t.tinh("""(function(h){if(!h||h.closest('[hidden]')||!h.getClientRects().length)return null;return {ben:!!h.closest('main.giua'),
          li:h.querySelectorAll('li').length,tieu:h.contains(document.activeElement),phu:!!document.querySelector('[data-o="cap-nhat"]:not([hidden])'),
          nut:[].map.call(h.querySelectorAll('button'),function(b){return b.textContent.trim()})}})(document.querySelector('[data-o="vua-len"]'))""")
        kiem(r and r['ben'] and not r['phu'] and not r['tieu'], 'W-041: hộp vừa lên bản nằm đầu vùng giữa, không phủ trang, không lấy tiêu điểm: %r' % (r,))
        kiem(r['li'] == 10 and r['nut'] == ['Đã hiểu'], 'W-223: tối đa 10 dòng và nút Đã hiểu: %r' % r)
        kiem(chu(t, 'vl-ten') == 'Bàn Việc vừa lên bản %d' % tram.PHIEN_BAN and 'Có gì mới:' in (chu(t, 'vua-len') or ''), 'W-041: %r' % chu(t, 'vl-ten'))
        giao_dien.S.pop('ban_da_xem', None)
        bam(t, '[data-o="vua-len"] button')
        cho(t, 200)
        kiem(giao_dien.S.get('ban_da_xem') == tram.PHIEN_BAN, 'H-057: Đã hiểu phải gọi /api/da-hieu')
        kiem(not hien(t, '[data-o="vua-len"]'), 'W-223: bấm Đã hiểu mà hộp còn')
    finally:
        if cu is None:
            giao_dien.S.pop('ban_da_xem', None)
        else:
            giao_dien.S['ban_da_xem'] = cu
        lai(t)


def test_H_053_H_055_tu_thay_ngam(t):
    """H-053 (điểm tốt): Bàn Việc chỉ tự thay ngầm khi không ai mở cửa sổ (trang hỏi /api/state, xem_luc dưới 30 giây) và không trợ lý nào
    đang làm dở. H-054: bấm đúp lúc có bản mới thì thay trước khi vào ca. H-055: lời nhật ký khi không thay được."""
    tai(t)
    kiem(time.time() - (giao_dien.S.get('xem_luc') or 0) < 30, 'H-053: trang đang mở mà Bàn Việc không biết có người dùng (xem_luc)')
    d = tempfile.mkdtemp(dir=TMP)
    kiem(not khoi_dong.dang_lam_viec(d), 'H-053: hộp thư trống mà coi là đang làm dở')
    viet(os.path.join(d, tram.HOP_THU, 'dang-lam', 'claude-1', 'viec.md'), 'x')
    kiem(khoi_dong.dang_lam_viec(d), 'H-053: trợ lý đang làm dở mà Bàn Việc vẫn tự thay')
    nguon = inspect.getsource(khoi_dong)
    kiem(re.search(r"now - giao_dien\.S\.get\('xem_luc', 0\) > 30 and .*and da_ranh\(thu_muc\)", nguon) and
         'dang_lam_viec(thu_muc) is False' in inspect.getsource(khoi_dong.da_ranh), 'H-053: điều kiện tự thay ngầm đã đổi')   # B27: rảnh = không việc dở
    kiem(re.search(r"if p and cap_nhat\(p, nen\):", nguon), 'H-054: thay bản trước khi vào ca')
    ra = io.StringIO()
    with contextlib.redirect_stdout(ra):
        kq = khoi_dong.cap_nhat(os.path.join(d, 'khong-co-ban-moi.exe'), True)
    kiem(not kq, 'H-055: không có bản mới mà vẫn thay: %r' % ra.getvalue())
    # B27: thiếu phiếu thì cap_nhat trả False lặng lẽ; lời nhật ký chỉ in khi chép hỏng, gây được thì phải ghi tệp lượt thật nên soi mã
    kiem("print('Không cập nhật được Bàn Việc: %s' % e)" in inspect.getsource(khoi_dong.cap_nhat), 'H-055: lời nhật ký khi không thay được đã đổi')


# ---------------- M05 Chuẩn bị máy ----------------
def test_W_053_W_058_the_gmail(t):
    """W-053 đến W-058: thẻ Tài khoản Google của bàn ở cột phải: Gmail chữ to, Chép (Clipboard hỏng thì Gmail được bôi đen sẵn, lời bảo bấm
    Ctrl C), Tôi đã có Gmail này (thu gọn), Tạo Gmail này (ba dòng hướng dẫn); thiếu họ tên, Gmail lỗi; chưa có tên thì nút Mở Google Drive khoá."""
    cho_dn = [('cho', cau('chua-chay')), ('chua', ''), ('chua', '')]
    nut = {'lenh': 'mo-google-drive', 'nhan': 'Mở Google Drive'}
    try:
        gia(t, ld('chua-chay', cho_dn, nut=nut, thu_lai=True))
        kiem(hien(t, '[data-man="hom-nay"] [data-o="chuan-bi"]'), 'M05: có luồng Chuẩn bị máy mà màn Hôm nay không có Chuẩn bị máy')
        kiem(t.tinh("!!document.querySelector('[data-o=\"cb-phai\"] [data-o=\"tk-g\"]')"), 'W-053: thẻ Gmail nằm ở cột phải')
        g = chu(t, 'tk-g') or ''
        kiem('Tên trên bảng nhân sự: Nguyễn Thị Mẫu' in g and chu(t, 'tk-gm') == GMAIL and 'Gmail này phải ĐÚNG Y HỆT tên trên' in g, 'W-053: %r' % g)
        kiem(t.tinh("parseFloat(getComputedStyle(document.querySelector('[data-o=\"tk-gm\"]')).fontSize)") >= 17, 'W-053: Gmail chữ to')
        t.tinh("navigator.clipboard.writeText=function(){return Promise.reject(new Error('thử'))};0")
        x = bao_sau(t, "Promise.resolve(document.querySelector('[data-tk=\"chep\"]').click())")
        kiem(x == 'Không chép được. Gmail đã được chọn sẵn, bấm Ctrl C để chép.' and t.tinh("String(getSelection())") == GMAIL,
             'W-054 (điểm tốt): Clipboard hỏng thì bôi đen Gmail: %r %r' % (x, t.tinh("String(getSelection())")))
        t.tinh("window.__chep='';navigator.clipboard.writeText=function(x){window.__chep=x;return Promise.resolve()};0")
        x = bao_sau(t, "Promise.resolve(document.querySelector('[data-tk=\"chep\"]').click())")
        kiem(x == 'Đã chép Gmail.' and t.tinh("window.__chep") == GMAIL, 'W-054: %r' % x)
        x = bao_sau(t, "Promise.resolve(document.querySelector('[data-o=\"chuan-bi\"] [data-ld=\"tao-gmail\"]').click())")
        kiem(x == 'Bàn này chưa được chuẩn bị máy làm việc.', 'W-063: lời /api/lo-drive thật: %r' % x)
        t.tinh("window.__gia.tra['/api/lo-drive']={ok:true};0")
        bam(t, '[data-o="chuan-bi"] [data-ld="tao-gmail"]')
        cho(t, 200)
        g = chu(t, 'tk-g') or ''
        kiem('gõ đúng tên người dùng bls.nguyenthimau (có dấu chấm sau bls).' in g and 'Tôi đã tạo xong' in g, 'W-056: ba dòng hướng dẫn: %r' % g)
        bam(t, '[data-tk="gon"]')
        kiem(re.search(r'Gmail của bàn: ' + re.escape(GMAIL), chu(t, 'tk-g') or '') and hien(t, '[data-tk="chep"]'), 'W-055: thu gọn: %r' % chu(t, 'tk-g'))
        t.tinh("delete window.__gia.tra['/api/lo-drive'];0")
        gia(t, ld('chua-chay', cho_dn, nut=nut, thu_lai=True, thieu_ho_ten=True, ho_ten='', gmail=''))
        kiem('Quản trị chưa nhập họ và tên cho bàn này.' in (chu(t, 'tk-g') or ''), 'W-057: %r' % chu(t, 'tk-g'))
        n = t.tinh("""(function(b){if(!b)return null;var m=document.getElementById(b.getAttribute('aria-describedby')||'');return {k:b.disabled,
          d:m?m.textContent.trim():''}})(document.querySelector('[data-o="chuan-bi"] [data-ld="mo-google-drive"]'))""")
        kiem(n and n['k'] and 'chờ người điều hành nhập tên' in n['d'], 'M05: chưa có tên thì nút Mở Google Drive khoá, có chữ "chờ người điều hành nhập tên": %r' % (n,))
        gia(t, ld('chua-chay', cho_dn, gmail='', ho_ten='', gmail_loi=True))
        kiem('Họ và tên trên bảng nhân sự chưa tạo được Gmail chuẩn. Báo người điều hành.' in (chu(t, 'tk-g') or ''), 'W-058: %r' % chu(t, 'tk-g'))
    finally:
        lai(t)


def test_W_059_W_064_cac_buoc(t):
    """W-059 đến W-064: các bước (dấu Đã xong/Đang làm/Cần làm/Chưa tới có tên truy cập, aria-busy khi đang chạy), nút chính, nút phụ, Thử
    lại ngay dưới bước đang chờ (design-decision mục 2), lời của lệnh; Sẵn sàng trong lần mở thì giữ một dòng và nút Mở thư mục của tôi."""
    try:
        gia(t, ld('chua-thay', [('xong', cau('da-dang-nhap')), ('loi', cau('chua-thay') % 'NhanvienD'), ('loi', cau('chua-thay-3'))], dang_chay=True,
                  nut={'lenh': 'mo-trang-ban', 'nhan': 'Mở trang thư mục bàn'}, nut_phu={'lenh': 'mo-google-drive', 'nhan': 'Mở Google Drive'}, thu_lai=True))
        r = t.tinh("""(function(c){if(!c)return null;var li=[].slice.call(c.querySelectorAll('[data-o="cb-buoc"] > li'));return {busy:c.querySelector('[aria-busy="true"]')?1:0,
          dau:li.map(function(l){var d=l.querySelector('[role=img]');return d?d.getAttribute('aria-label'):''}),
          nut:li.map(function(l){return [].map.call(l.querySelectorAll('button'),function(b){return b.textContent.trim()})})}})(document.querySelector('[data-o="chuan-bi"]'))""")
        kiem(r and r['dau'] == ['Đã xong', 'Cần làm', 'Cần làm'] and r['busy'], 'W-059: ba dòng bước có dấu đọc được, aria-busy khi chạy: %r' % (r,))
        kiem(r['nut'][1] == ['Mở trang thư mục bàn', 'Mở Google Drive', 'Thử lại'] and not r['nut'][0] and not r['nut'][2],
             'W-060, W-061, W-062: nút chính, nút phụ, Thử lại đứng ngay dưới bước đang chờ: %r' % r['nut'])
        kiem(chu_cb(t).count('Chưa thấy thư mục bàn NhanvienD trên ổ Google Drive') == 1, 'W-059: lời bước')
        x = bao_sau(t, "Promise.resolve(document.querySelector('[data-o=\"chuan-bi\"] [data-ld=\"mo-trang-ban\"]').click())")
        kiem(x == 'Bàn này chưa được chuẩn bị máy làm việc.', 'W-063: %r' % x)
        gia(t, ld('san-sang', [('xong', cau('da-dang-nhap')), ('xong', ''), ('xong', cau('san-sang'))], tt='san-sang',
                  nut={'lenh': 'mo-thu-muc', 'nhan': 'Mở thư mục của tôi'}))
        kiem(hien(t, '[data-o="cb-san-sang"]') and 'Sẵn sàng làm việc' in (chu(t, 'cb-san-sang') or '') and
             hien(t, '[data-o="cb-san-sang"] [data-ld="mo-thu-muc"]') and not hien(t, '[data-o="cb-buoc"]'),
             'W-064: vừa sẵn sàng trong lần mở: một dòng Sẵn sàng làm việc và nút Mở thư mục của tôi: %r' % chu(t, 'cb-san-sang'))
        kiem(hien(t, '[data-man="hom-nay"] .the.tu'), 'W-064: vừa sẵn sàng thì thẻ Drive của tôi phải hiện lại ngay, không đợi tải lại trang')
        if t.che_do != 'khong-webgl':
            kiem(t.tinh("BV.canh.tt().o") == 'tu', 'W-064: vừa sẵn sàng thì tủ 3D về ô tủ Hôm nay: %r' % t.tinh("BV.canh.tt()"))
    finally:
        lai(t)


def test_H_064_H_065_H_071_buoc_drive(t):
    """H-064 (điểm tốt FR-004; analyze-2 E22): dòng dặn về hộp UAC hiện trên thẻ trước bước cài cần quản trị. H-065: bấm Không ở UAC.
    H-071 (plan P11, F9): bước thêm lối tắt dùng đúng năm nhãn tiếng Anh, dải ba hình đánh số có chú thích. Dải mất mạng ở cột phải."""
    try:
        gia(t, ld('cho-uac', [('cho', cau('cho-uac')), ('chua', ''), ('chua', '')], dang_chay=True))
        kiem(cau('cho-uac') in chu_cb(t), 'H-064: dòng dặn về hộp UAC phải hiện trên thẻ: %r' % chu_cb(t))
        gia(t, ld('loi-cai', [('loi', cau('can-quan-tri')), ('chua', ''), ('chua', '')], tt='chua', thu_lai=True))
        kiem(cau('can-quan-tri') in chu_cb(t) and hien(t, '[data-o="chuan-bi"] [data-ld="thu-lai"]'), 'H-065: %r' % chu_cb(t))
        gia(t, ld('cho-loi-tat', [('xong', cau('da-dang-nhap')), ('cho', cau('cho-loi-tat')), ('dang', cau('cho-hien'))],
                  nut={'lenh': 'mo-trang-ban', 'nhan': 'Mở trang thư mục bàn'}) + ";t.noi={tt:'mat',lien_lac:Date.now()/1000-900}")
        c = t.tinh("(function(e){var b=e.getBoundingClientRect(),s=getComputedStyle(e);return [e.className,b.width,b.height,s.paddingTop]})"
                   "(document.querySelector('[data-o=\"cham-may-chu\"]'))")
        kiem(c[0] == 'cham loi' and abs(c[1] - c[2]) < 0.5 and c[1] <= 10 and c[3] == '0px',
             'mất kết nối: chấm đỏ của khung giữ cỡ chấm, lớp lời lỗi của M02, M04 không được đè: %r' % (c,))
        noi = chu_cb(t)
        anh = sorted(set(re.findall(r'\(([A-Z][A-Za-z ]+)\)', noi)))
        kiem(set(anh) == TIENG_ANH, 'H-071 (F9): đúng năm nhãn tiếng Anh của P11, có %r' % anh)
        for n in P11:
            kiem(n in noi, 'H-071: thiếu nhãn %s' % n)
        h = t.tinh("""[].map.call(document.querySelectorAll('[data-o="ba-hinh"] figure'),function(f){return {svg:!!f.querySelector('svg'),
          cap:f.querySelector('figcaption')?f.querySelector('figcaption').textContent.replace(/\\s+/g,' ').trim():''}})""")
        kiem(len(h) == 3 and all(x['svg'] for x in h) and [x['cap'][:1] for x in h] == ['1', '2', '3'], 'M05: ba hình đánh số có chú thích: %r' % h)
        kiem(t.tinh("!!document.querySelector('[data-o=\"cb-buoc\"] [data-o=\"ba-hinh\"]')"), 'M05: dải ba hình nằm ở cột bước, ngay dưới bước đang chờ')
        kiem(t.tinh("(function(m){return !!m&&!!m.closest('[data-o=\"cb-phai\"]')&&m.getClientRects().length>0})(document.querySelector('[data-o=\"cb-mat-mang\"]'))"),
             'M05: dải mất mạng nằm ở cột phải')
        kiem('Mất kết nối với máy chủ.' in (chu(t, 'cb-mat-mang') or ''), 'M05: %r' % chu(t, 'cb-mat-mang'))
    finally:
        lai(t)


def test_canh_tu_khoa_chuan_bi(t):
    """T030 (design-decision mục 6): màn khoá có tủ to (ô ≤ 560x480), vẽ trong 30 giây sau lần đụng cuối rồi thôi; Chuẩn bị máy có tủ dựng
    dần (ô ≤ 280x132), số tầng theo số bước đã xong. Không WebGL: hình tĩnh SVG ở mỗi ô."""
    o_js = ("(function(o){if(!o)return null;var b=o.getBoundingClientRect(),s=o.querySelector('svg.du-phong');return {w:b.width,h:b.height,"
            "c:!!o.querySelector('canvas'),s:s?getComputedStyle(s).display:'none'}})(document.querySelector('[data-o3d=\"%s\"]'))")
    try:
        giu(t)
        ve(t, khoa_tt(ten='NhanvienD Mẫu'))
        cho(t, 200)
        o = t.tinh(o_js % 'khoa')
        kiem(o and 0 < o['w'] <= 560 and 0 < o['h'] <= 480, 'ô tủ màn khoá phải ≤ 560x480: %r' % (o,))
        if t.che_do == 'khong-webgl':
            kiem(not o['c'] and o['s'] != 'none', 'không WebGL: màn khoá phải có hình tĩnh: %r' % o)
        else:
            kiem(o['c'] and t.tinh("BV.canh.tt().o") == 'khoa', 'màn khoá phải giữ canvas tủ: %r' % t.tinh("BV.canh.tt()"))
            # Mỗi khung giả là một lần vẽ WebGL thật, dồn liền một mạch không chờ màn hình: bước 16 ms là 1875 lần vẽ, bộ vẽ phần mềm của CI
            # (SwiftShader) vẽ chưa hết thì lời gọi kế (BV.ui.tai đổi cỡ canvas) đứng chờ quá 60 giây. Bước 600 ms (quá 500 ms, P8 không lấy
            # mẫu; P8 có bài riêng ở test_b24_man_khung) chỉ 50 lần vẽ mà vẫn đo đúng lúc thôi vẽ.
            p = t.tinh("""(function(){var q=null,tt=0,now=performance.now,raf=window.requestAnimationFrame,r={cuoi:0,n:0};
              window.requestAnimationFrame=function(f){q=f;return 1};performance.now=function(){return tt};
              try{document.dispatchEvent(new Event('pointermove'));for(var i=0;q&&i<4000;i++){var f=q;q=null;tt+=600;f(tt);r.n++;r.cuoi=tt}}
              finally{window.requestAnimationFrame=raf;performance.now=now}r.tt=BV.canh.tt();return r})()""")
            if t.che_do == 'giam' or p['tt'].get('giam'):     # Windows tắt hiệu ứng thì cả lần "thường" cũng là giảm chuyển động
                kiem(p['n'] <= 2, 'giảm chuyển động: tủ màn khoá không lắc, chỉ vẽ khi đổi: %r' % p)
            else:
                kiem(29000 <= p['cuoi'] <= 31000 and not p['tt']['tat'], 'màn khoá: vẽ trong 30 giây sau lần đụng cuối rồi thôi: %r' % p)
        lai(t)
        gia(t, ld('chua-thay', [('xong', cau('da-dang-nhap')), ('loi', cau('chua-thay') % 'NhanvienD'), ('loi', cau('chua-thay-3'))], thu_lai=True))
        cho(t, 200)
        o = t.tinh(o_js % 'chuan-bi')
        kiem(o and 0 < o['w'] <= 280 and 0 < o['h'] <= 132, 'ô tủ Chuẩn bị máy phải ≤ 280x132: %r' % (o,))
        if t.che_do == 'khong-webgl':
            kiem(not o['c'] and o['s'] != 'none', 'không WebGL: Chuẩn bị máy phải có hình tĩnh: %r' % o)
        else:
            tt = t.tinh("BV.canh.tt()")
            kiem(o['c'] and tt.get('o') == 'chuan-bi' and tt.get('tang') == 1, 'Chuẩn bị máy: tủ dựng một tầng khi xong một bước: %r' % tt)
    finally:
        lai(t)
    if t.che_do != 'khong-webgl':
        kiem(t.tinh("BV.canh.tt().o") == 'tu', 'về Hôm nay thường mà canvas không về ô tủ Hôm nay: %r' % t.tinh("BV.canh.tt()"))


for _ma, _ham in (
        ('W-205..W-210', test_W_205_W_210_W_213_man_khoa), ('W-213', test_W_205_W_210_W_213_man_khoa), ('W-205', test_canh_tu_khoa_chuan_bi),
        ('W-211..W-212', test_W_211_W_212_dang_nhap_that), ('W-008', test_W_008_chua_dang_nhap),
        ('W-214..W-218', test_W_214_W_218_dat_mat_khau),
        ('W-219..W-222', test_W_219_W_222_H_051_H_052_H_056_cap_nhat), ('H-051..H-052', test_W_219_W_222_H_051_H_052_H_056_cap_nhat),
        ('H-056', test_W_219_W_222_H_051_H_052_H_056_cap_nhat),
        ('W-009', test_W_009_W_011_co_ban_moi), ('W-011', test_W_009_W_011_co_ban_moi),
        ('W-333..W-335', test_W_333_W_335_chu_b34), ('W-342', test_W_342_W_344_W_345_W_349_W_351_co_gi_moi), ('W-344', test_W_342_W_344_W_345_W_349_W_351_co_gi_moi),
        ('W-345', test_W_342_W_344_W_345_W_349_W_351_co_gi_moi), ('W-349', test_W_342_W_344_W_345_W_349_W_351_co_gi_moi),
        ('W-351', test_W_342_W_344_W_345_W_349_W_351_co_gi_moi),
        ('W-041', test_W_041_W_223_H_057_vua_len_ban), ('W-223', test_W_041_W_223_H_057_vua_len_ban), ('H-057', test_W_041_W_223_H_057_vua_len_ban),
        ('H-053..H-055', test_H_053_H_055_tu_thay_ngam),
        ('W-053..W-058', test_W_053_W_058_the_gmail), ('W-053', test_canh_tu_khoa_chuan_bi),
        ('W-059..W-064', test_W_059_W_064_cac_buoc),
        ('H-064..H-065', test_H_064_H_065_H_071_buoc_drive), ('H-071', test_H_064_H_065_H_071_buoc_drive)):
    K.dang_ky_ca(_ma, K.mot_lan(_ham), 'du-man', K.CHE_DO)

DONG = {'M02', 'M03', 'M04', 'M05'}


# ---------------- trang thật, không móc thử, chưa đăng nhập: một lần mở trình duyệt ----------------
class B24ManVaoMay(unittest.TestCase):

    def test_moi_dong_cua_pr_co_ca(self):
        from test_b24_khong_lui import doc_bang_ke
        dong = [d for d in doc_bang_ke() if d['man'] in DONG]
        thieu = [d['id'] for d in dong if d['pr'] == 'B24-2' and d['loai'] in ('man-moi', 'c') and not K.ca_cua(d['id'])]
        self.assertEqual(thieu, [], 'dòng M02 đến M05 của PR B24-2 chưa có ca')
        self.assertTrue(K.ca_cua('H-053') and K.ca_cua('H-064'), 'H-053 chỉ có chủ ở đây (analyze-2 A2); H-064 có ca điểm tốt ở M05 (analyze-2 E22)')

    def test_loi_buoc_lo_drive_dung_nam_nhan(self):
        """T031: lời bước thêm lối tắt khi cờ bật có đúng năm nhãn P11."""
        K.bat_co(self)
        x = cau('cho-loi-tat')
        self.assertEqual(sorted(set(re.findall(r'\(([A-Z][A-Za-z ]+)\)', x))), sorted(TIENG_ANH), x)

    @unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
    def test_trang_that_chua_dang_nhap(self):
        self.assertTrue(K.trinh_duyet(), 'CI thiếu Chrome hay Edge: bài trình duyệt B24 HỎNG, chỉ bỏ qua khi KIEM_GIAO_DIEN=0 (analyze-2 C11)')
        K.bat_co(self)
        url = K.ban_viec_thu(self, bo='du-man', dang_nhap=False, trang=False)
        td = K.TrinhDuyet('thuong', '1366x768')
        self.addCleanup(td.dong)
        self.addCleanup(mo_khoa_lai)
        td.den(url)
        td.tinh(CHO % 300)

        def q(o):
            return td.tinh("(function(e){return e&&e.getClientRects().length&&!e.closest('[hidden]')?e.textContent.replace(/\\s+/g,' ').trim():null})"
                           "(document.querySelector('[data-o=\"%s\"]'))" % o)

        def co(h):
            td.gui('Emulation.setDeviceMetricsOverride', width=1366, height=h, deviceScaleFactor=1, mobile=False)
            td.tinh(CHO % 100)

        self.assertTrue(td.tinh("!!document.querySelector('[data-man=\"khoa\"]:not([hidden])')"), 'chưa đăng nhập: trang mới phải mở màn khoá')
        self.assertEqual(q('khoa-dan'), DAN_KHOA if khoa.tinh_trang(giao_dien.S['thu_muc'])['ten']
                         else 'Gõ mật khẩu người điều hành cấp cho bàn này.')
        self.assertEqual(q('khoa-quen'), QUEN)
        for h in (768, 690):
            co(h)
            p = td.tinh(PHAI_THAY % json.dumps('[data-man="khoa"] [data-phai-thay]'))
            self.assertTrue(p['n'] >= 4 and not p['ngoai'], 'M02: mục phải thấy nằm ngoài màn đầu ở 1366x%d: %r' % (h, p))
        co(768)
        r = td.tinh("fetch('/api/mo',{method:'POST',headers:{'Content-Type':'application/json','X-Tram':'1'},body:'{}'})"
                    ".then(function(r){return r.json().then(function(j){return [r.status,j]})})")
        self.assertEqual(r[1], {'loi': 'Chưa đăng nhập. Mở lại cửa sổ Bàn Việc rồi gõ mật khẩu.', 'khoa': True}, r)
        # gõ sai rồi đúng mật khẩu qua biểu mẫu thật: /api/dang-nhap đặt cookie, trang tải lại, vào khung giao diện mới
        td.tinh("(function(e){e.value='sai-mat-khau-thu';e.form.requestSubmit()})(document.querySelector('[data-o=\"khoa-mk\"]'))")
        td.tinh(CHO % 400)
        self.assertEqual(q('khoa-loi'), SAI_MK)
        self.assertEqual(td.tinh("document.querySelector('[data-o=\"khoa-mk\"]').value"), '')
        mo_khoa_lai()
        td.tinh("window.__con=1;(function(e){e.value=%s;e.form.requestSubmit()})(document.querySelector('[data-o=\"khoa-mk\"]'));0" % json.dumps(K.MK_MAU))
        het = time.time() + 8
        while time.time() < het and not td.tinh(XONG_TAI):
            time.sleep(0.2)
        td.tinh(CHO % 200)
        self.assertTrue(td.tinh("!!document.querySelector('header.dau')&&getComputedStyle(document.querySelector('header.dau')).display!=='none'"
                                "&&!!document.querySelector('[data-man=\"khoa\"][hidden]')"), 'đăng nhập đúng mà không vào khung giao diện mới')
        # M04 ở hai cỡ: nút Cập nhật và dòng chờ thấy ngay
        td.tinh(GIA % ("t.ban_moi=true;t.ban_moi_gi=%s" % json.dumps(['Dòng thử %d có gì mới, đủ dài để chiếm chỗ trên màn hình nhỏ.' % i
                                                                      for i in range(30)], ensure_ascii=False), '{}'))
        td.tinh("BV.ui.tai()")            # qua GIA: lời hỏi 5 giây cũng giữ bản mới, không đè màn cập nhật giữa hai cỡ
        for h in (768, 690):
            co(h)
            p = td.tinh(PHAI_THAY % json.dumps('[data-o="cap-nhat"] [data-phai-thay]'))
            self.assertTrue(p['n'] >= 2 and not p['ngoai'], 'M04: mục phải thấy nằm ngoài màn đầu ở 1366x%d: %r' % (h, p))
        # M05 ở 1366x690 (cửa sổ thật trên laptop)
        td.tinh(GIA % (ld('cho-loi-tat', [('xong', cau('da-dang-nhap')), ('cho', cau('cho-loi-tat')), ('dang', cau('cho-hien'))],
                          nut={'lenh': 'mo-trang-ban', 'nhan': 'Mở trang thư mục bàn'}, thu_lai=True) + ";t.ban_moi=false", '{}'))
        td.tinh("BV.ui.tai()")
        td.tinh(CHO % 300)
        p = td.tinh(PHAI_THAY % json.dumps('[data-o="chuan-bi"] [data-phai-thay]'))
        self.assertTrue(p['n'] >= 4 and not p['ngoai'], 'M05: mục phải thấy nằm ngoài màn đầu ở 1366x690: %r' % p)
        # phông rộng như CI Linux (#274: DejaVu Sans; Host: Verdana cùng cỡ chữ rộng): địa chỉ Gmail chữ lớn xuống hai dòng, khe giữa hai dòng
        # là thẻ cha nên mục không còn "thấy" được; bố cục M05 không được dựa vào bề rộng chữ của phông Windows
        td.tinh("(function(){var e=document.createElement('style');e.id='phong-rong';e.textContent='*{font-family:Verdana,DejaVu Sans,sans-serif!important}';"
                "document.head.appendChild(e)})()")
        try:
            td.tinh(CHO % 100)
            p = td.tinh(PHAI_THAY % json.dumps('[data-o="chuan-bi"] [data-phai-thay]'))
            self.assertTrue(p['n'] >= 4 and not p['ngoai'], 'M05 phông rộng: mục phải thấy nằm ngoài màn đầu ở 1366x690: %r' % p)
        finally:
            td.tinh("(function(e){if(e)e.remove()})(document.getElementById('phong-rong'))")
        self.assertEqual(list(td.loi), [], 'lỗi JavaScript trên trang thật')
