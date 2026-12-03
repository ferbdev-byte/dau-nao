# -*- coding: utf-8 -*-
"""B24 (T050): Máy này (M13), cột Trợ lý (M14), bảng chuông (M15), Gặp chuyện thì làm gì (M16), bảng tên người dùng (chín dòng M01), máy chủ
khởi động lại (W-336), cài và đăng nhập Claude (W-338, W-339). Bài CI trình duyệt.

Ca theo dòng bảng kê đăng ký vào sổ khung.CA; khung "không roll back" (test_b24_khong_lui.py) chạy chúng trong các lần mở trình duyệt của nó
(khung.mot_lan: mỗi hàm ca chạy một lần mỗi lần mở): ca đầy đủ ở lần mở thường, ca nhẹ test_M13_M16_hai_che_do_phu ở lần mở khong-webgl
và giam (R-05: ca khai chế độ nó chạy; bốn màn này không dùng WebGL), để phần B24 giữ dưới trần thời gian của CI. Trạng thái mẫu và cổng giả đặt ngay trong trang như
test_b24_man_hang_ngay.py (dat, bo): /api/state trả bản mẫu, cổng POST được chỉ định trả lời mẫu và ghi lại thân yêu cầu (window.__goi).
Ba ca bàn (E20) dựng bằng trạng thái mẫu trong cùng một ca: bàn đã lên Drive (tram.lo_drive sẵn sàng, có noi_lam), bàn chưa chuyển, bàn kế
toán; không đổi bộ dữ liệu giữa chừng (mỗi lần đổi bộ là một lần tải lại trang). Bộ "đã lên Drive" thật được khung đi qua mọi màn ở lần mở 1
(không câu nào giới thiệu "thư mục làm việc", FR-043).

Hợp đồng trang dùng ở đây (van-phong/src/ban-viec): màn section[data-man=may-nay|gap-chuyen]; cột Trợ lý aside.tl (lưới, không đè) có nút
thu/mở [data-o="tl-nut"] (aria-expanded, aria-controls) và phần thân section[data-man="tro-ly"]; chỗ [data-o=…]; nút mang data-lam; bảng
chuông [data-o="bang-chuong"] mở bằng [data-o="chuong"]; bảng tên người dùng [data-o="bang-nguoi"] mở bằng [data-o="nut-nguoi"]; trang một nền (W-192 gỡ).
màn Claude [data-o="cl-man"], thanh nhắc [data-o="cl-nhac"]; hộp hỏi [data-o="hop"] (M22).
"""
import inspect
import re
import tempfile
from unittest import mock

from khung import *  # noqa: F401,F403
import khung as K
from test_b24_man_khung import kiem, chu, hien, CHO
from test_b24_man_hang_ngay import dat, bo, chu_o, man_chu, goi, thay, co_trong
import test_b24_man_hang_ngay as HN
from test_b24_man_vao_may import ld as ld_mau, cau as cau_ld


def cho(t, ms=0):
    """Chờ hai khung vẽ (cộng ms khi cần chờ một chuyển màu): trang vẽ lại ngay sau cú bấm và cổng giả trả lời trong cùng nhịp, nên ca
    không ngủ cố định (giữ phần B24 dưới trần thời gian của CI)."""
    t.tinh(CHO % ms)


def bam(t, *a, **k):
    with mock.patch.object(HN, 'cho', cho):
        return HN.bam(t, *a, **k)


def hop(t, *a, **k):
    with mock.patch.object(HN, 'cho', cho):
        return HN.hop(t, *a, **k)


def setUpModule():
    getattr(K, 'bat_dau_b24', lambda: None)()


# mẫu riêng của các màn này (thêm vào MAU của test_b24_man_hang_ngay: HO, HG, LL, LD)
MAY = r"""var VD_TOT=[{ma:'o-day',text:'Ổ đĩa của máy sắp đầy.',lam:'Dọn bớt file không cần (thùng rác, Tải về). Ổ đầy thì file mới không lưu và không gửi được.',so:1,ten:[]}];
var VD_THANG=[{ma:'bo-thang',text:'Có file mới xuất hiện thẳng trong thư mục làm việc (bạn bỏ vào, hay trợ lý tạo ra): những file này lên máy chủ ngay, không kịp rút lại.',
 lam:'Lần sau bỏ vào Gửi lên máy chủ (lối tắt trên Desktop) để còn xem lại trước khi gửi. Gửi nhầm thì báo người điều hành.',so:2,ten:['a.docx','b.xlsx']}];
var DR={duoc:true,noi:true,dang:'',xong:false,luc:N-600,so:12,thu_muc:'Google-Drive',rclone:true,loi:'',link:'',theo_link:false,chon_link:[],
 nguoi_chia:[{chu:'an@congty.vn',so:3,ten:['Hop dong','Bao gia','Phieu can']},{chu:'',so:1,ten:['Le']}],chon_chu:['an@congty.vn'],chu_cty:[]};
var TD={'76':['Bàn Việc tự cài Claude Code.'],'75':['Tệp bạn để chờ duyệt hiện kết quả ngay cạnh tên.'],'99':['Bản chưa tới.']};
var NK=[{luc:'09:10',ai:'tram',loi:'Máy chủ vắng từ 09:00; Bàn Việc tự nối lại khi máy chủ lên.'},{luc:'09:12',ai:'tram',loi:'Đã nối lại máy chủ sau 12 phút.'},
 {luc:'09:20',ai:'tram',loi:'Bản mới chưa chạy được trên máy này, đã báo người điều hành.'},{luc:'09:30',ai:'tram',loi:'Gửi phiếu duyệt một tài liệu'},
 {luc:'09:31',ai:'tram',loi:'Gửi phiếu trả lại một tài liệu'},{luc:'09:40',ai:'claude-1',loi:'Không nhận "Soạn báo giá": vai "ke-toan" cần kỹ năng chưa có trên máy này: so-quy'},
 {luc:'08:00',ai:'tram',loi:'Máy này chưa có Claude Code: Bàn Việc chạy không có trợ lý. Cài Claude Code, đăng nhập, rồi mở lại Bàn Việc để trợ lý nhận việc được giao.'},
 {luc:'08:00',ai:'tram',loi:'Không bật được phần tự lo Claude Code: lỗi thử'},{luc:'08:00',ai:'tram',loi:'Bàn Việc đang trực cho thư mục C:\\BanViec\\NhanvienD với 1 trợ lý.'}];
var GY={ds:[{ma:'g1',loai:'Đề nghị thêm',nd:'Cho xem <b>nhanh</b> hơn',luc:N-3600,xem:true,tra:'Đã ghi nhận.'},{ma:'g2',loai:'Khác',nd:'Hỏi thử',luc:N-60,xem:false,tra:''}],
 loai:['Bàn Việc bị lỗi','Máy xếp sai giấy tờ','Đề nghị thêm','Khác'],dai:800};
var NHAC3=[{ma:'f1',loai:'cho',cau:'File chờ duyệt đã quá 3 ngày.'},{ma:'f8',loai:'ten',cau:'Đặt lại tên theo luật Loai_DoiTac_Ngay.'},{ma:'f9',loai:'ngan',cau:''}];
var CL_CHO={buoc:'tai',phan_tram:42,cau:'Đang tải Claude Code: 42%',nhac:'',nhac_ma:'',loi:'',chan:'cho-cai',ban:'',xac_minh:'',co:false,dang_nhap:'',da_cap:true,dang_mo_dang_nhap:false,nut:['nhan-dieu-hanh']};
var CL_DN={buoc:'kiem-dang-nhap',phan_tram:null,cau:'',nhac:'',nhac_ma:'',loi:'',chan:'dang-nhap',ban:'2.1.0',xac_minh:'da',co:true,dang_nhap:'khong',da_cap:true,dang_mo_dang_nhap:false,nut:['dang-nhap','nhan-dieu-hanh']};
var CL_NHAC={buoc:'xong',phan_tram:null,cau:'',nhac:'Claude chưa đăng nhập hoặc đã hết hạn: trợ lý tạm nghỉ. Bấm Đăng nhập Claude để bật lại.',nhac_ma:'het-han',loi:'',chan:'',ban:'2.1.0',
 xac_minh:'da',co:true,dang_nhap:'het',da_cap:true,dang_mo_dang_nhap:false,nut:['dang-nhap']};
"""
CHUNG = "t.van_de=[];t.noi={tt:'noi'};t.tuoi=30;t.vang={tt:''};t.tro_ly=true;t.song=1;t.tac_nhan=[{ten:'claude-1',vai:'',nguon:'claude',viec:'Đang chờ việc'}];t.drive=null;t.claude=null;"
DA_LEN = "t.lo_drive=LD;t.khoa.quyen=[];"                     # bàn đã lên Drive (FR-043): luồng Chuẩn bị máy sẵn sàng, có thư mục của bàn trên Drive
CHUA = "t.lo_drive=null;t.khoa.quyen=[];"       # bàn chưa chuyển
KE_TOAN = "t.lo_drive=null;t.khoa.quyen=['ke-toan'];"
CA_BAN = (('da-len-drive', DA_LEN), ('chua-chuyen', CHUA), ('ke-toan', KE_TOAN))


def mau(t, sua='', gia='{}'):
    dat(t, MAY + CHUNG + sua, gia)


def tim_nut(t, nhan, trong):
    """Nút (hay liên kết, tóm tắt) đang hiện có chữ (hay tên truy cập) đúng bằng nhan trong khung trong: True/False."""
    return t.tinh("""(function(c){return !!c&&[].some.call(c.querySelectorAll('button,a,summary'),function(e){
      return (e.getAttribute('aria-label')||e.textContent).replace(/\\s+/g,' ').trim()===%s&&e.getClientRects().length>0&&!e.closest('[hidden]')})})(document.querySelector(%s))"""
                  % (json.dumps(nhan), json.dumps(trong)))


def mo_tl(t, mo=True):
    """Mở (hay thu) cột Trợ lý bằng nút thu/mở của nó; trả aria-expanded."""
    t.tinh("(function(b){if(b&&(b.getAttribute('aria-expanded')==='true')!==%s)b.click()})(document.querySelector('[data-o=\"tl-nut\"]'))"
           % ('true' if mo else 'false'))
    return t.tinh("(document.querySelector('[data-o=\"tl-nut\"]')||{getAttribute:function(){return null}}).getAttribute('aria-expanded')")


MN = '[data-man="may-nay"]'
TL = '[data-man="tro-ly"]'
GC = '[data-man="gap-chuyen"]'


# ---------------- M13 Máy này ----------------
def test_W_139_W_143_W_277_W_280_W_336_dau_may_nay(t):
    """Dòng đầu, việc cần xem, ba ô; máy chủ khởi động lại (W-336) ở chân thanh bên và ở Máy này."""
    try:
        mau(t, "t.ten='NhanvienD'")          # không đổi phien_ban: trang thấy bản khác thì tự tải lại
        t.man('may-nay')
        kiem(chu_o(t, MN + ' h1') == 'Máy này', 'thiếu màn Máy này')
        dau = chu_o(t, '[data-o="may-dau"]') or ''
        co_trong(dau, 'Hoạt động tốt', 'Bàn NhanvienD, bản %s' % t.tinh("BV.ui.s.tram.phien_ban"))
        so = chu_o(t, '[data-o="may-so"]') or ''
        co_trong(so, 'Máy chủ', 'Đã kết nối', 'Trợ lý', '1 đang trực', 'Chờ gửi')
        mau(t, "t.noi={tt:'mat',lien_lac:N-600};t.song=0;t.van_de=VD_TOT;t.hop_gui=HG")
        dau = chu_o(t, '[data-o="may-dau"]') or ''
        kiem('Cần bạn xem 3 việc' in dau, 'W-139: ba việc (mất kết nối, trợ lý dừng, ổ đầy): %r' % dau)
        viec = chu_o(t, '[data-o="may-viec"]') or ''
        co_trong(viec, 'Mất kết nối với máy chủ.', 'File vẫn nằm trên máy này, không mất.', 'Các trợ lý đã dừng.', 'Ổ đĩa của máy sắp đầy.',
                 'Dọn bớt file không cần (thùng rác, Tải về).')
        so = chu_o(t, '[data-o="may-so"]') or ''
        co_trong(so, 'Mất kết nối', 'liên lạc lần cuối', 'Đã dừng', '2 file', 'tự gửi lúc 16:30')
        kiem('Syncthing' not in man_chu(t, 'may-nay'), 'FR-022: màn Máy này không có chữ Syncthing')
        mau(t, "t.vang={tt:'tam'};t.noi={tt:''};t.tuoi=200")
        kiem(chu(t, 'may-chu') == 'Máy chủ: đang nối lại', 'W-336: chân thanh bên: %r' % chu(t, 'may-chu'))
        co_trong(man_chu(t, 'may-nay'), 'Đang nối lại', 'Máy chủ đang khởi động lại.',
                 'Máy này tự nối lại khi máy chủ lên, bạn không cần bấm gì. File vẫn nằm trên máy này, không mất.')
    finally:
        bo(t)


def test_W_141_khong_ro_mat_mang(t):
    """Ca "Không rõ" của trạng thái máy chủ (chưa hỏi được đường đồng bộ, bản trạng thái cũ quá năm phút) vẫn có câu file vẫn nằm trên máy này.
    B24-7b: một nguồn trạng thái máy chủ (BV.mayChu) cho thanh trên, băng báo, dấu ở Máy này và thẻ Máy chủ: bàn chỉ dùng Drive hay Syncthing
    tắt (noi.tt rỗng) mà bản trạng thái máy chủ còn mới thì mọi chỗ cùng nói đã nối; mất máy chủ thật thì mọi chỗ cùng báo mất."""
    try:
        for sua, mc, vien, bao, the in (("t.noi={};t.tuoi=30;t.van_de=[]", 'Máy chủ: đang nối', 'Đã nối máy chủ', False, 'Đã kết nối'),
                                         ("t.noi={tt:'mat',lien_lac:N-600};t.tuoi=30", 'Máy chủ: mất kết nối', 'Mất kết nối máy chủ', True, 'Mất kết nối')):
            mau(t, sua)
            t.man('hom-nay')
            kiem(chu(t, 'may-chu') == mc and (chu(t, 'tt-chu') or '').startswith(vien), '%s: thanh trên %r / %r' % (sua, chu(t, 'may-chu'), chu(t, 'tt-chu')))
            kiem(hien(t, '[data-o="su-co"]') == bao and hien(t, '[data-o="may-chu-yen"]') == bao, '%s: băng báo phải %s' % (sua, 'hiện' if bao else 'ẩn'))
            kiem(bool((chu_o(t, '[data-dem="may"]') or '').strip()) == bao, '%s: dấu ở Máy này %r' % (sua, chu_o(t, '[data-dem="may"]')))
            t.man('may-nay')
            so = chu_o(t, '[data-o="may-so"]') or ''
            kiem(so.startswith('Máy chủ ' + the), '%s: thẻ Máy chủ ở Máy này %r' % (sua, so))
        mau(t, "t.noi={};t.tuoi=900")
        cau = hien(t, '[data-o="may-chu-yen"]') and 'file vẫn nằm trên máy này' in (chu(t, 'may-chu-yen') or '').lower()
        kiem(chu(t, 'may-chu') == 'Máy chủ: không rõ' and cau, 'W-228: không rõ thật (bản cũ quá năm phút): %r, câu %r' % (chu(t, 'may-chu'), cau))
        t.man('may-nay')
        so = chu_o(t, '[data-o="may-so"]') or ''
        kiem('Không rõ' in so, 'W-141: ô Máy chủ "Không rõ": %r' % so)
        viec = chu_o(t, '[data-o="may-viec"]') or ''
        kiem('Không rõ máy chủ còn kết nối không.' in viec, 'W-141: việc kèm: %r' % viec)
        kiem('file vẫn nằm trên máy này' in viec.lower(), 'W-141 (điểm tốt, E6): "file vẫn nằm trên máy này": %r' % viec)
        kiem('Syncthing' not in viec, 'FR-022: không chữ Syncthing')
    finally:
        bo(t)


def test_W_142_W_144_W_292_W_337_tro_ly_may_nay(t):
    """Trợ lý trên máy này; trợ lý dừng có nút theo P17; máy chưa có trợ lý (chưa cài Claude Code) không tô đỏ (FR-023)."""
    try:
        mau(t, "t.song=0;t.tac_nhan=[{ten:'claude-1',vai:'ke-toan',nguon:'claude',viec:'Soạn báo giá'},{ten:'claude-2',vai:'',nguon:'claude',viec:'Đang chờ việc'}]")
        t.man('may-nay')
        tl = chu_o(t, '[data-o="may-tl"]') or ''
        co_trong(tl, 'Trợ lý trên máy này', 'claude-1', 'vai ke-toan', 'claude-2', 'Đã dừng')
        kiem(tim_nut(t, 'Cách bật lại trợ lý', MN), 'P17: trợ lý dừng có nút "Cách bật lại trợ lý" (chưa có lệnh bật lại)')
        bam(t, 'Cách bật lại trợ lý', MN)
        kiem('Thoát Bàn Việc rồi mở lại bằng lối tắt trên Desktop' in man_chu(t, 'may-nay'), 'P17: lời giải thích cách bật lại')
        o = t.tinh("(document.querySelector('[data-o=\"may-so\"] [data-so=\"tro-ly\"]')||{}).className") or ''
        kiem('loi' in o, 'trợ lý dừng: ô Trợ lý tô đỏ: %r' % o)
        mau(t, "t.tro_ly=false;t.song=0;t.tac_nhan=[]")
        so = chu_o(t, '[data-o="may-so"]') or ''
        co_trong(so, 'Chưa có', 'máy chưa cài Claude Code')
        o = t.tinh("(document.querySelector('[data-o=\"may-so\"] [data-so=\"tro-ly\"]')||{}).className") or ''
        kiem('loi' not in o, 'FR-023: bàn chưa có trợ lý không tô đỏ: %r' % o)
        kiem('Các trợ lý đã dừng.' not in man_chu(t, 'may-nay'), 'bàn chưa có trợ lý không báo "đã dừng"')
        kiem('Máy này chưa có Claude Code. Bàn Việc đang tự cài; cài xong và đăng nhập Claude thì trợ lý tự vào ca.' in man_chu(t, 'may-nay'), 'W-337')
    finally:
        bo(t)


def test_W_145_W_151_W_287_W_291_drive(t):
    """Google Drive của tôi (chỉ bàn được bật): trạng thái, người chia sẻ, Lấy, Thôi lấy (hỏi), link, Lấy về ngay, Ngắt (hỏi), Cách dùng."""
    try:
        mau(t, "t.drive=DR", "{'/api/drive':{ok:true}}")
        t.man('may-nay')
        dr = chu_o(t, '[data-o="may-dr"]') or ''
        co_trong(dr, 'Google Drive của tôi', 'Lấy tài liệu người nghỉ việc giao lại cho bạn qua Google Drive về máy chủ công ty.',
                 'Đã nối. Lần lấy gần nhất', '12 file', 'an@congty.vn', '3 mục: Hop dong, Bao gia, Phieu can', 'Đang lấy', 'Không rõ chủ')
        bam(t, 'Lấy về ngay', '[data-o="may-dr"]')
        kiem([g['b'] for g in goi(t, '/api/drive')] == [{'lam': 'keo'}], 'W-150: Lấy về ngay: %r' % goi(t))
        bam(t, 'Thôi lấy', '[data-o="may-dr"]')
        cau = hop(t)
        kiem('Thôi lấy các mục do an@congty.vn chia sẻ?' in cau, 'W-289: hỏi trước khi thôi lấy: %r' % cau)
        kiem(goi(t, '/api/drive')[-1]['b'] == {'lam': 'chon', 'chu': 'an@congty.vn', 'lay': False}, 'W-148: Thôi lấy: %r' % goi(t))
        t.tinh("(function(f){f.querySelector('input').value='https://drive.google.com/drive/folders/abc123';f.requestSubmit()})(document.querySelector('[data-o=\"dr-lk-f\"]'))")
        cho(t)
        kiem(goi(t, '/api/drive')[-1]['b'] == {'lam': 'link', 'url': 'https://drive.google.com/drive/folders/abc123', 'lay': True}, 'W-149: link: %r' % goi(t)[-1:])
        bam(t, 'Ngắt Google Drive', '[data-o="may-dr"]')
        cau = hop(t, co=False)
        kiem('Ngắt Google Drive khỏi máy này?' in cau, 'W-290: hỏi trước khi ngắt: %r' % cau)
        kiem(goi(t, '/api/drive')[-1]['b']['lam'] != 'ngat', 'bấm Không thì không ngắt')
        kiem(t.tinh("!!document.querySelector('[data-o=\"may-dr\"] details summary')"), 'W-291: mục gập Cách dùng của Drive')
        mau(t, "DR.noi=false;t.drive=DR", "{'/api/drive':{ok:true}}")
        bam(t, 'Nối Google Drive', '[data-o="may-dr"]')
        kiem(goi(t, '/api/drive')[-1]['b'] == {'lam': 'noi'}, 'W-150: Nối Google Drive')
        # W-146 (review B24-4 PHẢI SỬA 2): link đăng nhập Drive chỉ thành liên kết khi đúng dạng tram/drive_ban.py _LINK (http://127.0.0.1)
        for lk, co in (('http://127.0.0.1:53682/auth?state=ab-1', True), ('https://vi-du.test/auth?state=x', False), ('javascript:alert(1)', False),
                       ('http://127.0.0.1:53682/auth?state=x&y=1', False)):
            mau(t, "DR.dang='noi';DR.link=%s;t.drive=DR" % json.dumps(lk))
            a = t.tinh("[].map.call(document.querySelectorAll('[data-o=\"may-dr\"] a'),function(a){return [a.getAttribute('href'),a.target,a.rel,a.textContent]})")
            kiem(a == ([[lk, '_blank', 'noopener', 'Trình duyệt chưa mở thì bấm vào đây.']] if co else []), 'W-146: link %s: %r' % (lk, a))
        # W-147, W-288: danh sách thư mục lấy theo link, Thôi lấy hỏi rồi gửi đúng mã thư mục
        mau(t, "DR.chon_link=['1AbCdEfGhIjKlMnOp'];t.drive=DR", "{'/api/drive':{ok:true}}")
        co_trong(chu_o(t, '[data-o="may-dr"]') or '', 'Thư mục …KlMnOp', 'Đang lấy')
        bam(t, 'Thôi lấy', '[data-o="may-dr"]')
        cau = hop(t)
        kiem('Thôi lấy thư mục này?' in cau, 'W-147: hỏi trước khi thôi lấy thư mục theo link: %r' % cau)
        kiem(goi(t, '/api/drive')[-1]['b'] == {'lam': 'link', 'url': '1AbCdEfGhIjKlMnOp', 'lay': False}, 'W-147: Thôi lấy theo link: %r' % goi(t)[-1:])
        mau(t, "t.drive={duoc:false}")
        kiem(not hien(t, '[data-o="may-dr"]'), 'bàn không được bật Drive thì không có khối Drive')
    finally:
        bo(t)


def test_W_152_W_311_co_gi_moi(t):
    try:
        # bản đang chạy giữ nguyên (đổi phien_ban thì trang tự tải lại): TD đặt lại theo bản đó
        mau(t, "var b=t.phien_ban;t.thay_doi={};t.thay_doi[b]=TD['76'];t.thay_doi[b-1]=TD['75'];t.thay_doi[b+22]=TD['99']")
        b = t.tinh("BV.ui.s.tram.phien_ban")
        t.man('may-nay')
        kiem(chu_o(t, '[data-o="may-moi"] summary') == 'Bàn Việc bản %s Có gì mới' % b, 'W-311: %r' % chu_o(t, '[data-o="may-moi"] summary'))
        kiem(t.tinh("(function(s){return s[1].getBoundingClientRect().left-s[0].getBoundingClientRect().right})(document.querySelectorAll('[data-o=\"may-moi\"] summary span'))")
             >= 4, 'W-311: "Có gì mới" cách tên bản (summary là flex, dấu cách không hiện)')
        t.tinh("document.querySelector('[data-o=\"may-moi\"]').open=true")
        moi = chu_o(t, '[data-o="may-moi"]') or ''
        co_trong(moi, 'Bản %s (đang dùng)' % b, 'Bàn Việc tự cài Claude Code.', 'Bản %s' % (b - 1))
        kiem('Bản %s' % (b + 22) not in moi, 'W-152: chỉ bản ≤ bản đang chạy')
    finally:
        bo(t)


def test_W_153_W_155_W_293_W_296_W_340_W_343_W_348_H_080_H_100_nhat_ky_gop_y(t):
    """Phần phụ: Nhật ký và Góp ý, mỗi lúc mở một phần (aria-expanded); dòng nhật ký do Bàn Việc ghi hiện nguyên; Hướng dẫn mở Gặp chuyện."""
    try:
        mau(t, "t.nhat_ky=NK;t.gop_y=GY", "{'/api/gop-y':{ok:true,ma:'g3'}}")
        t.man('may-nay')
        nut = "document.querySelector('[data-o=\"may-phu\"] [data-phu=\"%s\"]')"
        kiem(t.tinh((nut % 'log') + ".getAttribute('aria-expanded')") == 'false', 'W-293: Nhật ký đóng lúc đầu')
        t.tinh((nut % 'log') + '.click()')
        kiem(t.tinh((nut % 'log') + ".getAttribute('aria-expanded')") == 'true' and hien(t, '[data-o="may-log"]'), 'W-293: mở Nhật ký')
        log = chu_o(t, '[data-o="may-log"]') or ''
        for c in ('Máy chủ vắng từ 09:00; Bàn Việc tự nối lại khi máy chủ lên.', 'Đã nối lại máy chủ sau 12 phút.',
                  'Bản mới chưa chạy được trên máy này, đã báo người điều hành.', 'Gửi phiếu duyệt một tài liệu', 'Gửi phiếu trả lại một tài liệu',
                  'Không nhận "Soạn báo giá"', 'Máy này chưa có Claude Code: Bàn Việc chạy không có trợ lý.', 'Không bật được phần tự lo Claude Code: lỗi thử'):
            kiem(c in log, 'W-294, W-340, W-343, W-348, H-080, H-100: thiếu dòng nhật ký "%s"' % c)
        kiem('09:10' in log, 'W-294: giờ của dòng nhật ký')
        t.tinh((nut % 'gy') + '.click()')
        kiem(t.tinh((nut % 'log') + ".getAttribute('aria-expanded')") == 'false' and not hien(t, '[data-o="may-log"]'), 'W-293: mỗi lúc một phần')
        kiem(re.sub(r'\s+', ' ', t.tinh((nut % 'gy') + ".textContent")).strip() == 'Góp ý (1 trả lời)', 'W-293: số trả lời: %r' % t.tinh((nut % 'gy') + '.textContent'))
        ds = chu_o(t, '[data-o="gy-ds"]') or ''
        co_trong(ds, 'Đề nghị thêm', 'người điều hành đã xem', 'Cho xem <b>nhanh</b> hơn', 'Người điều hành trả lời: Đã ghi nhận.', 'chưa có ai xem')
        kiem(not t.tinh("!!document.querySelector('[data-o=\"gy-ds\"] b b, [data-o=\"gy-ds\"] script')"), 'chữ góp ý không thành HTML')
        kiem(t.tinh("[].map.call(document.querySelectorAll('[data-o=\"gy-f\"] select option'),function(o){return o.textContent}).join('|')")
             == 'Bàn Việc bị lỗi|Máy xếp sai giấy tờ|Đề nghị thêm|Khác', 'W-153: bốn loại góp ý')
        t.tinh("(function(f){f.querySelector('select').value='Khác';f.querySelector('textarea').value='Máy chậm';f.requestSubmit()})(document.querySelector('[data-o=\"gy-f\"]'))")
        cho(t)
        kiem([g['b'] for g in goi(t, '/api/gop-y')] == [{'loai': 'Khác', 'noi_dung': 'Máy chậm'}], 'W-153: gửi góp ý: %r' % goi(t))
        kiem('Đã gửi. Người điều hành sẽ thấy trên trang điều hành sau vài chục giây.' in (chu(t, 'bao') or ''), 'W-153: lời báo sau khi gửi')
        mau(t, "t.nhat_ky=[]")
        t.tinh((nut % 'log') + '.click()')
        kiem('Chưa có gì xảy ra trên máy này.' in (chu_o(t, '[data-o="may-log"]') or ''), 'W-294: nhật ký trống')
        bam(t, 'Hướng dẫn', '[data-o="may-phu"]')
        kiem(t.tinh("location.hash") == '#man=gap-chuyen', 'W-293: Hướng dẫn mở màn Gặp chuyện thì làm gì')
    finally:
        bo(t)


def test_W_156_W_159_YT3_03_YT5_01_thu_muc(t):
    """Câu ba thư mục theo hai lời (FR-028); bàn đã lên Drive: mục thu gọn "Thư mục đồng bộ (nâng cao)" đang đóng, đường dẫn và nút ở trong
    (FR-045); bàn chưa chuyển, bàn kế toán: đường dẫn và nút "Mở thư mục làm việc" hiện thẳng. Nút gọi /api/mo {noi:'lam'} như main."""
    try:
        for ten, sua in CA_BAN:
            mau(t, sua + "t.thu_muc='C:\\\\BanViec\\\\NhanvienD'", "{'/api/mo':{ok:true}}")
            t.man('may-nay')
            tm = chu_o(t, '[data-o="may-thu-muc"]') or ''
            ba = chu_o(t, '[data-o="ba-thu-muc"]') or ''
            kiem('Tài liệu nhận' in ba, '%s: câu ba thư mục nói Tài liệu nhận: %r' % (ten, ba))
            nc = '[data-o="dong-bo-nc"]'
            if ten == 'da-len-drive':
                co_trong(ba, 'thư mục đồng bộ với máy chủ', 'Google Drive')
                kiem('thư mục làm việc' not in tm, 'FR-043: bàn đã lên Drive không gọi "thư mục làm việc": %r' % tm)
                co_trong(tm, 'Thư mục đồng bộ với máy chủ và phiên làm việc', 'Thư mục dưới đây là chỗ nhận file từ máy chủ, không phải nơi làm việc.',
                         'G:\\Drive của tôi\\NhanvienD')
                kiem(chu_o(t, nc + ' summary') == 'Thư mục đồng bộ (nâng cao)', 'YT5-01: có mục thu gọn')
                kiem(t.tinh("document.querySelector('%s').open" % nc) is False, 'YT5-01: mục thu gọn mặc định đóng')
                kiem(not hien(t, nc + ' [data-lam="may-mo"]'), 'YT5-01: nút nằm trong mục thu gọn')
                t.tinh("document.querySelector('%s').open=true" % nc)
                kiem('C:\\BanViec\\NhanvienD' in (chu_o(t, nc) or ''), 'YT5-01: đường dẫn trong mục thu gọn (không ẩn hẳn)')
                t.tinh("document.querySelector('%s [data-lam=\"may-mo\"]').scrollIntoView({block:'center'})" % nc)
                kiem(thay(t, nc + ' [data-lam="may-mo"]'), 'YT5-01: mở ra thì nút bấm được')
                bam(t, 'Mở thư mục đồng bộ với máy chủ', nc)
            else:
                kiem(not t.tinh("!!document.querySelector('%s')" % nc), '%s: không có mục thu gọn' % ten)
                co_trong(tm, 'Thư mục và phiên làm việc', 'C:\\BanViec\\NhanvienD')
                kiem('thư mục làm việc' in ba, '%s: câu ba thư mục lời cũ: %r' % (ten, ba))
                bam(t, 'Mở thư mục làm việc', MN)
            kiem(goi(t, '/api/mo')[-1]['b'] == {'noi': 'lam'}, '%s: W-159: /api/mo {noi:lam}: %r' % (ten, goi(t)))
    finally:
        bo(t)


def test_W_157_W_158_W_281_H_090_chi_cho_chung(t):
    """Chỉ chỗ thư mục Chung khi chưa thấy bản trạng thái máy chủ: không chữ Syncthing (P16); lỗi của Bàn Việc hiện ở dòng báo."""
    try:
        mau(t, "t.tuoi=null", "{'/api/chon-chung':function(d,o,b){return b.duong==='C:\\\\sai'?{loi:'Không thấy thư mục đó trên máy này.'}:{ok:true}}}")
        t.man('may-nay')
        k = '[data-o="chung-tay"]'
        kiem(chu_o(t, k + ' summary') == 'Chỉ chỗ thư mục Chung trên máy này', 'W-281: mục gập chỉ chỗ')
        t.tinh("document.querySelector('%s').open=true" % k)
        noi = chu_o(t, k) or ''
        kiem('Syncthing' not in noi, 'P16: không chữ Syncthing: %r' % noi)
        kiem(t.tinh("document.querySelector('%s input').placeholder" % k) == 'Dán đường dẫn thư mục Chung trên máy này (người điều hành chỉ chỗ nếu cần)',
             'P16: chữ gợi ý ô')
        for duong, bao in (('C:\\sai', 'Không thấy thư mục đó trên máy này.'), ('C:\\Chung', 'Đã ghi chỗ thư mục Chung.')):
            t.tinh("(function(f){f.querySelector('input').value=%s;f.requestSubmit()})(document.querySelector('%s form'))" % (json.dumps(duong), k))
            cho(t)
            kiem(goi(t, '/api/chon-chung')[-1]['b'] == {'duong': duong}, 'W-157: %r' % goi(t))
            kiem(bao in (chu(t, 'bao') or ''), 'W-158: lời báo "%s": %r' % (bao, chu(t, 'bao')))
        mau(t, "t.tuoi=30")
        kiem(not hien(t, k), 'đã thấy máy chủ thì không có ô chỉ chỗ')
    finally:
        bo(t)


def test_W_160_W_162_W_313_W_314_dang_xuat_thoat(t):
    """Đăng xuất, Thoát Bàn Việc (hộp M22, câu chung P14); không có liên kết về giao diện cũ (W-162)."""
    try:
        mau(t, "", "{'/api/dung':{ok:true},'/api/dang-xuat':{ok:true}}")
        t.man('may-nay')
        bam(t, 'Thoát Bàn Việc', MN)
        cau = hop(t, co=False)
        kiem(cau.startswith('Thoát Bàn Việc?') and 'File đã lưu vẫn an toàn và vẫn đồng bộ về máy chủ như thường.' in cau, 'P14: %r' % cau)
        kiem(not goi(t, '/api/dung'), 'bấm Không thì không thoát')
        bam(t, 'Thoát Bàn Việc', MN)
        hop(t)
        kiem(len(goi(t, '/api/dung')) == 1, 'W-161: Có thì gọi /api/dung')
        kiem('Bàn Việc đã thoát. Mở lại Bàn Việc khi cần, như lúc bật máy.' in (chu(t, 'bao') or ''), 'W-161: lời sau khi thoát')
        bam(t, 'Đăng xuất', MN)
        kiem(len(goi(t, '/api/dang-xuat')) == 1, 'W-160: Đăng xuất gọi /api/dang-xuat')
        kiem(not t.tinh("!!document.querySelector('a[href=\"/cu\"],a[href^=\"/cu?\"]')"), 'W-162: không có liên kết về giao diện cũ')
    finally:
        bo(t)


def test_YT4_01_YT4_02_W_286_bo_thang_cach_dung(t):
    """YT-4 trên ba ca bàn: lời khuyên của vấn đề bo-thang và mục gập "Cách dùng" của Gửi lên máy chủ. Bàn đã lên Drive chỉ về thư mục của bàn
    trên Google Drive, không khuyên bỏ vào Gửi lên máy chủ; bàn chưa chuyển, bàn kế toán: y như main (FR-044)."""
    BAY = ('Bỏ file vào thư mục Gửi lên máy chủ (lối tắt trên Desktop), hay chuột phải vào file, chọn Gửi tới, Gửi lên máy chủ.',
           'Đừng bỏ file thẳng vào thư mục làm việc: ở đó file lên máy chủ ngay.')
    try:
        for ten, sua in CA_BAN:
            mau(t, sua + "t.van_de=VD_THANG;t.hop_gui=HG")
            t.man('may-nay')
            viec = chu_o(t, '[data-o="may-viec"]') or ''
            k = '[data-o="may-cach"]'
            kiem(chu_o(t, k + ' summary') == 'Cách dùng', '%s: mục gập Cách dùng của Gửi lên máy chủ' % ten)
            t.tinh("document.querySelector('%s').open=true" % k)
            cach = t.tinh("[].map.call(document.querySelectorAll('%s li'),function(l){return l.textContent.replace(/\\s+/g,' ').trim()})" % k)
            kiem('a.docx, b.xlsx' in viec, '%s: tên file bỏ thẳng: %r' % (ten, viec))
            if ten == 'da-len-drive':
                kiem('Lần sau bỏ vào Gửi lên máy chủ' not in viec and 'Google Drive' in viec, 'YT4-01: lời khuyên chỉ về Drive: %r' % viec)
                kiem('G:\\Drive của tôi\\NhanvienD' in viec, 'YT4-01: chỉ đúng thư mục của bàn trên Drive')
                kiem(not any(re.search('bỏ (file )?vào (thư mục )?Gửi lên máy chủ', c, re.I) for c in cach), 'YT4-02: không khuyên bỏ vào Gửi lên máy chủ: %r' % cach)
                kiem(not any('thư mục làm việc' in c for c in cach), 'FR-043: %r' % cach)
                kiem(any('Google Drive' in c for c in cach), 'YT4-02: chỉ nơi làm việc trên Drive: %r' % cach)
            else:
                kiem('Lần sau bỏ vào Gửi lên máy chủ (lối tắt trên Desktop) để còn xem lại trước khi gửi.' in viec, '%s: YT4-01 như main: %r' % (ten, viec))
                kiem(len(cach) == 7 and cach[0] == BAY[0] and cach[6] == BAY[1], '%s: W-286 bảy dòng như main: %r' % (ten, cach))
    finally:
        bo(t)


def test_W_012_api_tt(t):
    """W-012: GET /api/tt (trạng thái riêng máy này) vẫn trả lời cho phiên đã vào (FR-033: Máy này đọc /api/state, không đổi đường)."""
    r = t.tinh("fetch('/api/tt').then(function(r){return r.json().then(function(j){return [r.status,typeof j.thu_muc]})})")
    kiem(r == [200, 'string'], 'W-012: %r' % r)


# ---------------- M14 cột Trợ lý ----------------
def test_W_028_W_163_W_172_W_231_tro_ly(t):
    """Cột Trợ lý: lời "chưa gõ câu hỏi riêng được" ngay dưới tiêu đề (FR-028), câu gợi ý theo hồ sơ, câu trả lời dựng bằng textContent."""
    try:
        mau(t, "HO.ho[0].ten='Hợp đồng <img src=x onerror=window.__xss=1>';t.ho_so=HO", "{'/api/ho-so':{ok:true}}")
        t.tinh("window.__chep=null;BV.chep=function(s){window.__chep=s;return Promise.resolve()}")
        t.man('hom-nay')
        t.tinh("document.querySelector('[data-o=\"hd-hoi\"]').click()")      # lượt 3: Hỏi trợ lý ở thanh Làm nhanh (không còn thanh bên)
        cho(t, 80)
        kiem(t.tinh("location.hash") == '#man=tro-ly' and hien(t, TL), 'W-028: mục Trợ lý mở cột Trợ lý')
        kiem(t.tinh("document.querySelector('[data-o=\"tl-nut\"]').getAttribute('aria-expanded')") == 'true', 'W-164: cột đang rộng')
        kiem(chu_o(t, TL + ' h2') == 'Câu hỏi thường gặp', 'W-163, review C4: tiêu đề cột')
        kiem(chu_o(t, TL + ' [data-o="tl-ghi"]') == 'Bấm một câu để xem trả lời, lấy từ dữ liệu của bàn này. Chưa gõ câu hỏi riêng được.',
             'FR-028: lời dưới tiêu đề: %r' % chu_o(t, TL + ' [data-o="tl-ghi"]'))
        kiem((chu_o(t, '[data-o="tl-nc"]') or '').startswith('Đang xem: HS-0001'), 'W-163: ngữ cảnh: %r' % chu_o(t, '[data-o="tl-nc"]'))
        for g in ('Hồ sơ này đang vướng ở đâu?', 'Bản nào đang có hiệu lực?', 'Soạn tin nhắc người duyệt', 'Tóm tắt hồ sơ này',
                  'Hôm nay tôi nên làm gì trước?', 'File nào chờ duyệt lâu nhất?'):
            kiem(tim_nut(t, g, TL), 'W-167: thiếu gợi ý "%s"' % g)
        bam(t, 'Hồ sơ này đang vướng ở đâu?', TL)
        tra = chu_o(t, '[data-o="tl-ds"]') or ''
        kiem('PhieuCan_PC0457_2026-11-25.pdf không còn thấy trên Drive.' in tra, 'W-168: %r' % tra[-300:])
        bam(t, 'Soạn tin nhắc người duyệt', '[data-o="tl-goi"]')
        tra = chu_o(t, '[data-o="tl-ds"]') or ''
        kiem('Tin nhắn soạn sẵn, bạn tự gửi qua Zalo hoặc email:' in tra and 'Anh/chị xem giúp em HD_KhachA_PL01_2026-11-16' in tra, 'W-169: %r' % tra[-400:])
        kiem('<img src=x onerror=window.__xss=1>' in tra and not t.tinh("!!document.querySelector('[data-o=\"tl-ds\"] img')") and not t.tinh("!!window.__xss"),
             'câu trả lời dựng bằng textContent: tên hồ sơ không thành HTML')
        bam(t, 'Chép tin nhắn', TL)
        kiem((t.tinh("window.__chep") or '').startswith('Anh/chị xem giúp em') and 'Đã chép tin nhắn.' in (chu(t, 'bao') or ''), 'W-169: chép tin nhắn')
        bam(t, 'Bản nào đang có hiệu lực?', '[data-o="tl-goi"]')
        kiem('Tôi không kết luận được bản nào đang có hiệu lực' in (chu_o(t, '[data-o="tl-ds"]') or ''), 'W-170')
        bam(t, 'Tóm tắt hồ sơ này', '[data-o="tl-goi"]')
        kiem('Hồ sơ HS-0001' in (chu_o(t, '[data-o="tl-ds"]') or ''), 'W-171')
        bam(t, 'File nào chờ duyệt lâu nhất?', '[data-o="tl-goi"]')
        kiem('HD_KhachA_PL01_2026-11-16.docx, vào ngăn Chờ duyệt' in (chu_o(t, '[data-o="tl-ds"]') or ''), 'W-172')
        bam(t, 'Hôm nay tôi nên làm gì trước?', '[data-o="tl-goi"]')
        kiem('File chờ duyệt đã quá 3 ngày.' in (chu_o(t, '[data-o="tl-ds"]') or '') and tim_nut(t, 'Mở file trên Drive', '[data-o="tl-ds"]'), 'W-172: làm gì trước')
        for g in ('Đặt tên file thế nào cho đúng?', 'File tôi vừa gửi đã tới máy chủ chưa?', 'Để hợp đồng ở thư mục nào?'):
            kiem(tim_nut(t, g, '[data-o="tl-moi"]'), 'review C4: thiếu câu người mới "%s"' % g)
        # thẻ Câu hỏi thường gặp ở Hôm nay đọc BV.tl.cau(): câu người mới cũng có ở đó (review C4)
        o_hn = t.tinh("(function(o){return o?o.textContent:''})(document.querySelector('[data-o=cau-ds]'))") or ''
        kiem(all(g in o_hn for g in ('Đặt tên file thế nào cho đúng?', 'Hôm nay tôi nên làm gì trước?')), 'review C4: thẻ Hôm nay thiếu câu người mới: %r' % o_hn)
        bam(t, 'Đặt tên file thế nào cho đúng?', '[data-o="tl-moi"]')
        kiem('chỉ cần cho file trong Drive công ty; file gửi lên máy chủ thì không cần đặt tên.' in (chu_o(t, '[data-o="tl-ds"]') or '')
             and tim_nut(t, 'Để file ở đâu', '[data-o="tl-ds"]'), 'review C4, N6: câu đặt tên file')
        bam(t, 'Để hợp đồng ở thư mục nào?', '[data-o="tl-moi"]')
        kiem('ngăn Chờ duyệt' in (chu_o(t, '[data-o="tl-ds"]') or ''), 'review C4: để hợp đồng ở đâu')
        bam(t, 'File tôi vừa gửi đã tới máy chủ chưa?', '[data-o="tl-moi"]')
        tra = (chu_o(t, '[data-o="tl-ds"]') or '')[-200:]
        kiem(('gửi' in tra or 'chưa gửi file nào' in tra) and tim_nut(t, 'Gửi file lên máy chủ', '[data-o="tl-ds"]'), 'review C4: file vừa gửi: %r' % tra)
        bam(t, 'File nào chờ duyệt lâu nhất?', '[data-o="tl-goi"]')
        bam(t, 'Mở HS-0001', TL)
        kiem(t.tinh("location.hash") == '#man=ho-so', 'W-172: nút Mở <mã> mở hồ sơ')
        # W-231: trợ lý đang làm việc; trợ lý dừng thì có khung đã dừng ở đầu cột và nhãn "đã dừng" ở mục Trợ lý của thanh bên
        mo_tl(t)
        mau(t, "t.ho_so=HO;t.tac_nhan=[{ten:'claude-1',vai:'',nguon:'claude',viec:'Đang làm: Soạn báo giá'},{ten:'claude-2',vai:'',nguon:'claude',viec:'Đang chờ việc'}]")
        co_trong(chu_o(t, '[data-o="tl-tt"]') or '', 'Trợ lý 1', 'và 1 trợ lý nữa', 'Đang làm “Soạn báo giá”')
        mau(t, "t.ho_so=HO;t.song=0")
        kiem('Trợ lý đã dừng' in (chu_o(t, '[data-o="tl-dung"]') or '') and tim_nut(t, 'Cách bật lại trợ lý', '[data-o="tl-dung"]'), 'khung Trợ lý đã dừng')
        kiem(t.tinh("document.querySelector('[data-dem=\"tro-ly\"]').textContent") == 'đã dừng', 'nhãn đã dừng ở thanh bên')
        mau(t, "t.ho_so=HO;t.tro_ly=false;t.song=0;t.tac_nhan=[]")
        kiem(not hien(t, '[data-o="tl-dung"]') and t.tinh("document.querySelector('[data-dem=\"tro-ly\"]').textContent") == '',
             'bàn chưa có trợ lý không báo dừng, không tô đỏ')
        kiem('Máy này chưa có Claude Code.' in (chu_o(t, '[data-o="tl-tt"]') or ''), 'W-231, W-337: chưa có trợ lý')
    finally:
        mo_tl(t, False)
        bo(t)


def test_W_164_W_165_tro_ly_khong_che(t):
    """Cột Trợ lý nằm trong lưới, không nổi lên trên: thu gọn (76) ở trạng thái nghỉ, nút tròn mở rộng (W-164) và thu lại (W-165); chọn mục
    khác ở thanh bên thì thu lại. Ở trạng thái nghỉ cũng như khi rộng, không gì che File của tôi, nút Tìm kiếm, nút Mở, thẻ Chờ gửi (B25 mục 2)."""
    CHE = ('#bv-t-file', '[data-o="tim"] button[type=submit]', '[data-o="ds-file"] [data-lam="mo-drive"]', '#bv-t-cho')
    try:
        mau(t, "t.ho_so=HO;t.hop_gui=HG")
        t.man('hom-nay')
        b = '[data-o="tl-nut"]'
        kiem(t.tinh("(function(b){var c=document.getElementById(b.getAttribute('aria-controls'));return !!c&&(c.matches('%s')||!!c.querySelector('%s'))})"
                    "(document.querySelector('%s'))" % (TL, TL, b)), 'nút thu/mở trỏ vào cột Trợ lý (aria-controls)')
        kiem(t.tinh("document.querySelector('%s').getAttribute('aria-expanded')" % b) == 'false' and not hien(t, TL), 'trạng thái nghỉ: cột thu gọn')
        kiem(thay(t, b), 'nút tròn mở rộng bấm được ở trạng thái nghỉ')
        for c in CHE:                   # lượt 3 mục 2: File của tôi, Chờ gửi nằm dưới nếp gấp ở 1366x768; cuộn tới rồi mới xét bị che
            t.tinh("(function(e){if(e)e.scrollIntoView({block:'center'})})(document.querySelector(%s))" % json.dumps(c))
            kiem(thay(t, c), 'trạng thái nghỉ: %s bị che hay không thấy' % c)
        kiem(mo_tl(t) == 'true' and hien(t, TL), 'W-164: bấm nút tròn mở rộng cột')
        for c in CHE[:2]:
            t.tinh("(function(e){if(e)e.scrollIntoView({block:'center'})})(document.querySelector(%s))" % json.dumps(c))
            kiem(thay(t, c), 'cột rộng: %s bị che' % c)
        kiem(t.tinh("(function(a,g){var x=a.getBoundingClientRect(),y=g.getBoundingClientRect();return x.left>=y.right-1})"
                    "(document.querySelector('aside.tl'),document.querySelector('main.giua'))"), 'cột Trợ lý nằm cạnh phần giữa, không đè lên')
        kiem(mo_tl(t, False) == 'false' and not hien(t, TL), 'W-165: bấm lần nữa thì thu lại')
        t.man('tro-ly')
        kiem(hien(t, TL), 'mục Trợ lý mở cột')
        t.man('ho-so')
        kiem(not hien(t, TL), 'chọn mục khác thì cột Trợ lý thu lại')
    finally:
        mo_tl(t, False)
        bo(t)


# ---------------- M15 bảng chuông ----------------
def test_W_025_W_173_chuong(t):
    try:
        mau(t, "t.ho_so=Object.assign({},HO,{nhac:[],ho:[],ke:[]});t.viec={}")   # review UX N2: "không có việc" chỉ khi Cần bạn làm cũng trống
        t.man('hom-nay')
        kiem(not hien(t, '[data-o="so-nhac"]'), 'FR-026: không lời nhắc thì không chấm đỏ')
        t.tinh("document.querySelector('[data-o=\"chuong\"]').click()")
        kiem(t.tinh("document.querySelector('[data-o=\"chuong\"]').getAttribute('aria-expanded')") == 'true', 'chuông mở bảng')
        kiem('Không có việc nào cần xử lý.' in (chu_o(t, '[data-o="bang-chuong"]') or ''), 'W-173: không lời nhắc')
        t.phim('Escape')
        kiem(t.tinh("document.querySelector('[data-o=\"chuong\"]').getAttribute('aria-expanded')") == 'false', 'Esc đóng bảng chuông')
        mau(t, "HO.nhac=NHAC3;t.ho_so=HO", "{'/api/ho-so':{ok:true}}")
        kiem(chu(t, 'so-nhac') == '3' and hien(t, '[data-o="so-nhac"]'), 'W-025: số lời nhắc')
        kiem(t.tinh("document.querySelector('[data-o=\"chuong\"]').getAttribute('aria-label')") == 'Cần bạn xem 3 việc', 'W-025: tên của nút chuông')
        t.tinh("document.querySelector('[data-o=\"chuong\"]').click()")
        b = chu_o(t, '[data-o="bang-chuong"]') or ''
        co_trong(b, 'HD_KhachA_PL01_2026-11-16.docx', 'Chờ duyệt quá 3 ngày', 'File chờ duyệt đã quá 3 ngày.', 'bien ban moi.pdf', 'Chưa đặt tên đúng luật',
                 'Nằm ngoài ba ngăn')
        n = t.tinh("document.querySelectorAll('[data-o=\"bang-chuong\"] [data-lam=\"mo-drive\"]').length")
        kiem(n == 3, 'FR-026: mỗi dòng có nút Mở file trên Drive: %r' % n)
        kiem(thay(t, '[data-o="bang-chuong"] [data-lam="mo-drive"]'), 'nút trong bảng chuông bấm được')
        bam(t, 'Mở file trên Drive', '[data-o="bang-chuong"]')
        kiem(goi(t, '/api/ho-so')[-1]['b'] == {'lenh': 'mo-drive', 'tep': 'f1'}, 'Mở file trên Drive gửi đúng mã: %r' % goi(t))
        if t.tinh("document.querySelector('[data-o=\"chuong\"]').getAttribute('aria-expanded')") != 'true':
            t.tinh("document.querySelector('[data-o=\"chuong\"]').click()")
        t.tinh("document.querySelector('main.giua').dispatchEvent(new MouseEvent('click',{bubbles:true}))")
        kiem(t.tinh("document.querySelector('[data-o=\"chuong\"]').getAttribute('aria-expanded')") == 'false', 'bấm ra ngoài đóng bảng chuông')
        mau(t, "var n=[];for(var i=0;i<12;i++)n.push({ma:'x'+i,loai:'ten',cau:''});HO.nhac=n;t.ho_so=HO")
        kiem('Còn 2 lời nhắc nữa' in (chu_o(t, '[data-o="bang-chuong"]') or ''), 'W-173: còn n lời nhắc nữa')
    finally:
        bo(t)


# ---------------- M16 Gặp chuyện thì làm gì ----------------
CAU_GC = ('Lỡ bỏ nhầm file vào Gửi lên máy chủ', 'Đã gửi nhầm file lên máy chủ', 'Lỡ kéo cả thư mục ảnh hay rất nhiều file',
          'Sửa file rồi, muốn máy chủ có bản mới', 'Máy tắt lúc 16:30', 'Không biết file đã gửi đi đâu', 'Tìm tài liệu mà không ra', 'Tìm mà chờ lâu',
          'Lấy file về, sửa xong, muốn mọi người có bản mới', 'Giấy tờ riêng tư (lương, căn cước, hồ sơ nhân sự)',
          'Quên mật khẩu Bàn Việc hay bị khoá vì gõ sai', 'Mất máy, máy hỏng hay đổi máy mới', 'Máy chủ không trả lời')


def test_W_297_W_310_W_312_gap_chuyen(t):
    try:
        mau(t, CHUA)
        t.man('gap-chuyen')
        kiem(chu_o(t, GC + ' h1') == 'Trợ giúp', 'W-297, review N3: màn Trợ giúp')
        nhom = t.tinh("[].map.call(document.querySelectorAll('%s details.nhom>summary'),function(s){return s.textContent.replace(/\\s+/g,' ').trim()})" % GC)
        kiem(len(nhom) == 4 and nhom[0].startswith('Gửi file lên máy chủ') and nhom[3].startswith('Tài khoản và máy'), 'W-297: bốn nhóm: %r' % nhom)
        t.tinh("[].forEach.call(document.querySelectorAll('%s details.nhom'),function(d){d.open=true})" % GC)
        noi = man_chu(t, 'gap-chuyen')
        for c in CAU_GC + ('Xoá nhầm file trong thư mục làm việc',):
            kiem(c in noi, 'W-298 đến W-310: thiếu câu "%s"' % c)
        kiem('Tai-lieu-nhan' not in noi and 'Syncthing' not in noi, 'FR-022: không tên thư mục mã, không Syncthing')
        bam(t, 'Quên mật khẩu Bàn Việc hay bị khoá vì gõ sai', GC)
        kiem('Báo người điều hành cấp mật khẩu tạm, rồi đặt mật khẩu mới của riêng bạn.' in man_chu(t, 'gap-chuyen'), 'W-308: bấm câu nào mở câu đó')
        mau(t, DA_LEN)
        t.tinh("[].forEach.call(document.querySelectorAll('%s details.nhom'),function(d){d.open=true})" % GC)
        noi = man_chu(t, 'gap-chuyen')
        kiem('Xoá nhầm file trong thư mục đồng bộ với máy chủ' in noi and 'thư mục làm việc' not in noi, 'FR-043: bàn đã lên Drive')
        t.tinh("try{localStorage.setItem('bls-tram-hd','1')}catch(e){}")
        bam(t, 'Cách dùng Bàn Việc', GC)
        kiem(t.tinh("location.hash") == '#man=hom-nay' and hien(t, '[data-o="ba-viec"]'), 'W-312: Cách dùng Bàn Việc hiện khối ba việc ở Hôm nay')
        mau(t, KE_TOAN)
        t.man('gap-chuyen')
        bam(t, 'Cách dùng Bàn Việc', GC)
        kiem(t.tinh("location.hash") == '#man=so-sach', 'W-312: bàn kế toán mở Việc của bàn')
    finally:
        bo(t)


# ---------------- bảng tên người dùng (M01) ----------------
def test_W_024_W_029_W_035_nguoi_dung(t):
    """Bấm tên người dùng mở bảng có Máy này, Đăng xuất, Thoát Bàn Việc, mỗi mục một dòng giải thích (FR-025); nhóm "Công cụ khác" ở thanh bên
    thay menu Thêm; không còn nút đổi nền (W-192 gỡ)."""
    n = '[data-o="nut-nguoi"]'
    try:
        mau(t, "t.nguoi_dung='Nguyễn Thị Mẫu'", "{'/api/dung':{ok:true},'/api/dang-xuat':{ok:true}}")
        t.man('hom-nay')
        kiem(chu(t, 'vt') == 'N' and chu(t, 'nguoi') == 'Nguyễn Thị Mẫu' and t.tinh("document.querySelector('%s').tagName" % n) == 'BUTTON'
             and t.tinh("document.querySelector('%s').contains(document.querySelector('[data-o=\"nguoi\"]'))" % n), 'W-024: tên người dùng là nút')
        kiem(t.tinh("document.querySelector('%s').getAttribute('aria-expanded')" % n) == 'false', 'W-029: aria-expanded')
        t.tinh("document.querySelector('%s').click()" % n)
        kiem(t.tinh("document.querySelector('%s').getAttribute('aria-expanded')" % n) == 'true' and hien(t, '[data-o="bang-nguoi"]'), 'bấm tên mở bảng')
        muc = t.tinh("""[].map.call(document.querySelectorAll('[data-o="bang-nguoi"] .muc'),function(m){var b=m.querySelector('button,a');
          return [b?b.textContent.replace(/\\s+/g,' ').trim():'',(m.querySelector('small')||{}).textContent||'']})""")
        kiem([m[0] for m in muc[:3]] == ['Máy này', 'Đăng xuất', 'Thoát Bàn Việc'] and all(m[1] for m in muc), 'FR-025: ba mục kèm dòng giải thích: %r' % muc)
        kiem(thay(t, '[data-o="bang-nguoi"] .muc button'), 'mục trong bảng bấm được')
        t.phim('Escape')
        kiem(t.tinh("document.querySelector('%s').getAttribute('aria-expanded')" % n) == 'false' and t.tinh("document.activeElement===document.querySelector('%s')" % n), 'Esc đóng bảng tên, tiêu điểm về nút')
        t.tinh("document.querySelector('%s').click()" % n)
        bam(t, 'Máy này', '[data-o="bang-nguoi"]')
        kiem(t.tinh("location.hash") == '#man=may-nay' and t.tinh("document.querySelector('%s').getAttribute('aria-expanded')" % n) == 'false', 'W-035: mục Máy này mở màn Máy này')
        t.tinh("document.querySelector('%s').click()" % n)
        bam(t, 'Thoát Bàn Việc', '[data-o="bang-nguoi"]')
        kiem(hop(t, co=False).startswith('Thoát Bàn Việc?'), 'Thoát ở bảng tên hỏi bằng hộp M22')
        t.tinh("document.querySelector('%s').click()" % n)
        t.tinh("document.querySelector('main.giua').dispatchEvent(new MouseEvent('click',{bubbles:true}))")
        kiem(t.tinh("document.querySelector('%s').getAttribute('aria-expanded')" % n) == 'false', 'bấm ra ngoài đóng bảng tên')
        kiem(t.tinh("[].map.call(document.querySelectorAll('[data-o=\"moi-man\"] h2'),function(h){return h.textContent}).join('|')") == 'Công cụ khác',
             'W-030: "Những thứ dùng thưa hơn" đổi thành "Công cụ khác"')
        for den, ten in (('de-file', 'Để file ở đâu'), ('kho', 'Tài liệu đã duyệt'), ('gui', 'Gửi file lên máy chủ'), ('xoa', 'File đã xoá'), ('may-nay', 'Máy này')):
            t.tinh("(function(b){if(b.getAttribute('aria-expanded')!=='true')b.click()})(document.querySelector('[data-o=\"nut-nguoi\"]'))")
            bam(t, ten, '[data-o="bang-nguoi"]', dung=False)
            kiem(t.tinh("location.hash") == '#man=' + den, 'W-031 đến W-035: %s mở %s' % (ten, den))
        t.man('hom-nay')
        t.tinh("document.querySelector('%s').click()" % n)
        # W-192 gỡ: DNA lượt 1 bỏ cặp sáng/tối (lệnh 38c), trang chỉ một nền; nút đổi nền không đổi màu gì nên không còn ở menu (review B24-DNA 2)
        kiem(not tim_nut(t, 'Đổi sang nền tối', '[data-o="bang-nguoi"]') and not t.tinh("!!document.querySelector('[data-lam=\"nd-nen\"]')"),
             'W-192 gỡ: menu tài khoản còn nút đổi nền chết')
    finally:
        t.tinh("var b=document.querySelector('[data-o=\"nut-nguoi\"]');if(b&&b.getAttribute('aria-expanded')==='true')b.click()")
        bo(t)


# ---------------- Claude Code (W-338, W-339; chuyển từ B24-2) ----------------
def test_W_338_W_339_claude(t):
    try:
        mau(t, "t.claude=CL_CHO")
        k = '[data-o="cl-man"]'
        kiem(hien(t, k) and t.tinh("document.querySelector('%s').getAttribute('role')" % k) == 'alertdialog', 'W-338: màn chờ cài Claude Code')
        co_trong(chu_o(t, k) or '', 'Đang cài Claude Code', 'Bàn Việc đang cài Claude Code cho bạn. Cài xong sẽ tới bước Đăng nhập Claude.',
                 'Đang tải Claude Code: 42%', 'Chưa có tài khoản Claude? Nhắn người điều hành')
        kiem(t.tinh("document.querySelector('.khung').inert") is True, 'màn Claude che: phần còn lại không bấm')
        kiem(not tim_nut(t, 'Chuẩn bị máy làm việc', k), 'bàn không có luồng Drive: màn che không có nút Chuẩn bị máy làm việc')
        # W-338 (review B24-4 PHẢI SỬA 1): bàn trong luồng Drive thì màn che có "Chuẩn bị máy làm việc"; bấm thì màn thu thành thanh có
        # "Quay lại" và thẻ Chuẩn bị máy M05 bấm được trong lúc cài Claude Code (như trang trên main, src/ban-moi/ui.js veClaude)
        ldc = ld_mau('chua-thay', [('xong', cau_ld('da-dang-nhap')), ('loi', cau_ld('chua-thay') % 'NhanvienD'), ('loi', cau_ld('chua-thay-3'))],
                     nut={'lenh': 'mo-trang-ban', 'nhan': 'Mở trang thư mục bàn'}, nut_phu={'lenh': 'mo-google-drive', 'nhan': 'Mở Google Drive'}, thu_lai=True)
        for cl in ('CL_CHO', 'CL_DN'):
            mau(t, "t.claude=%s;%s" % (cl, ldc))
            kiem(hien(t, k) and tim_nut(t, 'Chuẩn bị máy làm việc', k), 'W-338: %s có nút Chuẩn bị máy làm việc' % cl)
        mau(t, "t.claude=CL_CHO;" + ldc)
        bam(t, 'Chuẩn bị máy làm việc', k)
        kiem(not hien(t, k) and t.tinh("document.querySelector('.khung').inert") is False and t.tinh("location.hash") == '#man=hom-nay',
             'W-338: bấm Chuẩn bị máy làm việc thì thả màn che, mở Hôm nay')
        kiem(thay(t, '[data-o="chuan-bi"] [data-ld="mo-trang-ban"]') and thay(t, '[data-o="chuan-bi"] [data-ld="mo-google-drive"]'),
             'W-338: thẻ Chuẩn bị máy bấm được trong lúc cài Claude Code')
        kiem('Đang tải Claude Code: 42%' in (chu_o(t, '[data-o="cl-nhac"]') or '') and tim_nut(t, 'Quay lại', '[data-o="cl-nhac"]'),
             'W-338: thanh có lời đang cài và nút Quay lại: %r' % chu_o(t, '[data-o="cl-nhac"]'))
        mau(t, "t.claude=CL_CHO;" + ldc)
        kiem(not hien(t, k), 'lần hỏi trạng thái sau vẫn giữ màn che đã cất')
        bam(t, 'Quay lại', '[data-o="cl-nhac"]')
        kiem(hien(t, k) and t.tinh("document.querySelector('.khung').inert") is True and not tim_nut(t, 'Quay lại', '[data-o="cl-nhac"]'),
             'W-338: Quay lại che lại')
        bam(t, 'Chuẩn bị máy làm việc', k)
        mau(t, "t.claude=CL_NHAC;" + ldc)
        mau(t, "t.claude=CL_DN;" + ldc)
        kiem(hien(t, k), 'hết chặn thì bỏ trạng thái cất: lần chặn sau che lại')
        mau(t, "t.claude=CL_DN", "{'/api/claude':{ok:true}}")
        co_trong(chu_o(t, k) or '', 'Đăng nhập Claude', 'Công ty đã cấp cho bạn một tài khoản Claude. Đăng nhập để trợ lý làm việc cho bạn.',
                 'Một cửa sổ đen của Claude sẽ mở cùng trình duyệt.')
        bam(t, 'Đăng nhập Claude', k)
        kiem(goi(t, '/api/claude')[-1]['b'] == {'lenh': 'dang-nhap'}, 'W-339: nút chỉ gửi tên lệnh: %r' % goi(t))
        mau(t, "t.claude=CL_NHAC", "{'/api/claude':{ok:true}}")
        kiem(not hien(t, k) and t.tinh("document.querySelector('.khung').inert") is False, 'chỉ nhắc: không che trang')
        nh = chu_o(t, '[data-o="cl-nhac"]') or ''
        kiem('Claude chưa đăng nhập hoặc đã hết hạn: trợ lý tạm nghỉ.' in nh and tim_nut(t, 'Đăng nhập Claude', '[data-o="cl-nhac"]'), 'W-339: thanh nhắc đỏ: %r' % nh)
        kiem(thay(t, '[data-o="cl-nhac"] button'), 'nút của thanh nhắc bấm được')
        mau(t, "t.claude=null")
        kiem(not hien(t, k) and not hien(t, '[data-o="cl-nhac"]'), 'không có Claude: không màn, không thanh')
    finally:
        bo(t)


_DK = (
    ('W-012', test_W_012_api_tt),
    ('W-139..W-140', test_W_139_W_143_W_277_W_280_W_336_dau_may_nay), ('W-143', test_W_139_W_143_W_277_W_280_W_336_dau_may_nay),
    ('W-277..W-280', test_W_139_W_143_W_277_W_280_W_336_dau_may_nay), ('W-336', test_W_139_W_143_W_277_W_280_W_336_dau_may_nay),
    ('W-141', test_W_141_khong_ro_mat_mang),
    ('W-142', test_W_142_W_144_W_292_W_337_tro_ly_may_nay), ('W-144', test_W_142_W_144_W_292_W_337_tro_ly_may_nay),
    ('W-292', test_W_142_W_144_W_292_W_337_tro_ly_may_nay), ('W-337', test_W_142_W_144_W_292_W_337_tro_ly_may_nay),
    ('W-145..W-151', test_W_145_W_151_W_287_W_291_drive), ('W-287..W-291', test_W_145_W_151_W_287_W_291_drive),
    ('W-152', test_W_152_W_311_co_gi_moi), ('W-311', test_W_152_W_311_co_gi_moi),
    ('W-153..W-155', test_W_153_W_155_W_293_W_296_W_340_W_343_W_348_H_080_H_100_nhat_ky_gop_y), ('W-293..W-296', test_W_153_W_155_W_293_W_296_W_340_W_343_W_348_H_080_H_100_nhat_ky_gop_y),
    ('W-340', test_W_153_W_155_W_293_W_296_W_340_W_343_W_348_H_080_H_100_nhat_ky_gop_y), ('W-343', test_W_153_W_155_W_293_W_296_W_340_W_343_W_348_H_080_H_100_nhat_ky_gop_y),
    ('W-348', test_W_153_W_155_W_293_W_296_W_340_W_343_W_348_H_080_H_100_nhat_ky_gop_y), ('H-080..H-089', test_W_153_W_155_W_293_W_296_W_340_W_343_W_348_H_080_H_100_nhat_ky_gop_y),
    ('H-100', test_W_153_W_155_W_293_W_296_W_340_W_343_W_348_H_080_H_100_nhat_ky_gop_y),
    ('W-156', test_W_156_W_159_YT3_03_YT5_01_thu_muc), ('W-159', test_W_156_W_159_YT3_03_YT5_01_thu_muc),
    ('YT3-03', test_W_156_W_159_YT3_03_YT5_01_thu_muc), ('YT5-01', test_W_156_W_159_YT3_03_YT5_01_thu_muc),
    ('W-157..W-158', test_W_157_W_158_W_281_H_090_chi_cho_chung), ('W-281', test_W_157_W_158_W_281_H_090_chi_cho_chung),
    ('H-090', test_W_157_W_158_W_281_H_090_chi_cho_chung),
    ('W-160..W-162', test_W_160_W_162_W_313_W_314_dang_xuat_thoat), ('W-313..W-314', test_W_160_W_162_W_313_W_314_dang_xuat_thoat),
    ('W-286', test_YT4_01_YT4_02_W_286_bo_thang_cach_dung), ('YT4-01..YT4-02', test_YT4_01_YT4_02_W_286_bo_thang_cach_dung),
    ('W-028', test_W_028_W_163_W_172_W_231_tro_ly), ('W-163', test_W_028_W_163_W_172_W_231_tro_ly), ('W-166..W-172', test_W_028_W_163_W_172_W_231_tro_ly),
    ('W-231', test_W_028_W_163_W_172_W_231_tro_ly), ('W-164..W-165', test_W_164_W_165_tro_ly_khong_che),
    ('W-025', test_W_025_W_173_chuong), ('W-173', test_W_025_W_173_chuong),
    ('W-297..W-310', test_W_297_W_310_W_312_gap_chuyen), ('W-312', test_W_297_W_310_W_312_gap_chuyen),
    ('W-024', test_W_024_W_029_W_035_nguoi_dung), ('W-029..W-035', test_W_024_W_029_W_035_nguoi_dung),
    ('W-192', test_W_024_W_029_W_035_nguoi_dung),   # W-192 gỡ: ca kiểm menu không còn nút đổi nền
    ('W-338..W-339', test_W_338_W_339_claude),
)


def test_M13_M16_hai_che_do_phu(t):
    """Ca nhẹ cho lần mở khong-webgl và giam (R-05: ca khai chế độ nó chạy): bốn màn của PR không dùng WebGL, nên ở hai chế độ phụ chỉ kiểm
    màn vẽ ra và các bảng mở, đóng được bằng chuột và phím; ở giam bảng chỉ hiện mờ dần, không trượt, không co (kieu.css data-giam). Ca đầy đủ chạy ở lần mở 1."""
    def mo(o):
        return t.tinh("document.querySelector('[data-o=\"%s\"]').getAttribute('aria-expanded')" % o)
    try:
        mau(t, "t.nguoi_dung='Nguyễn Thị Mẫu'")
        t.man('may-nay')
        kiem(hien(t, MN) and t.tinh("document.querySelectorAll('%s [data-so]').length" % MN) == 3 and tim_nut(t, 'Thoát Bàn Việc', MN),
             '%s: màn Máy này' % t.che_do)
        t.man('gap-chuyen')
        kiem(t.tinh("document.querySelectorAll('%s details.nhom').length" % GC) == 4, '%s: Gặp chuyện có bốn nhóm' % t.che_do)
        t.man('hom-nay')
        kiem(mo_tl(t) == 'true' and hien(t, TL) and mo_tl(t, False) == 'false', '%s: cột Trợ lý mở, thu' % t.che_do)
        for nut, bang in (('chuong', 'bang-chuong'), ('nut-nguoi', 'bang-nguoi')):
            t.tinh("document.querySelector('[data-o=\"%s\"]').click()" % nut)
            kiem(mo(nut) == 'true', '%s: %s mở bảng' % (t.che_do, nut))
            if t.che_do == 'giam':
                kiem(t.tinh("(function(c){return c.translate+'|'+c.scale})(getComputedStyle(document.querySelector('[data-o=\"%s\"]')))" % bang)
                     == 'none|none', 'giam: %s không trượt, không co' % bang)
            t.phim('Escape')
            kiem(mo(nut) == 'false', '%s: Esc đóng %s' % (t.che_do, bang))
    finally:
        bo(t)


if hasattr(K, 'dang_ky_ca'):
    _boc = {}
    for _ma, _ham in _DK:
        if _ham not in _boc:
            _boc[_ham] = K.mot_lan(_ham)
        K.dang_ky_ca(_ma, _boc[_ham], 'du-man', ('thuong',))
    _phu = K.mot_lan(test_M13_M16_hai_che_do_phu)
    for _ma in sorted({m for m, _ in _DK if m.startswith('W-')}):     # thieu_che_do: mỗi dòng W có ca ở khong-webgl và giam
        K.dang_ky_ca(_ma, _phu, 'du-man', ('khong-webgl', 'giam'))

MAN_PR = {'M13', 'M14', 'M15', 'M16'}


class B24ManMayTroLy(unittest.TestCase):

    def test_moi_dong_cua_pr_co_ca(self):
        from test_b24_khong_lui import doc_bang_ke, thieu_che_do
        dong = [d for d in doc_bang_ke() if d['pr'] == 'B24-4']
        self.assertGreater(len(dong), 100)
        self.assertTrue({d['man'] for d in dong} >= MAN_PR | {'M01'})
        thieu = [d['id'] for d in dong if not K.ca_cua(d['id'])]
        self.assertEqual(thieu, [], 'dòng của PR B24-4 chưa có ca')
        self.assertEqual(thieu_che_do(dong, K.ca_cua), [], 'mỗi dòng W có ca ở chế độ không WebGL và giảm chuyển động')
        # cột ca của bảng kê là bằng chứng của từng dòng: phải là một ca khung thật sự chạy cho dòng đó (T057)
        sai = [(d['id'], d['ca']) for d in dong if d['ca'] not in {c['ham'].__name__ for c in K.ca_cua(d['id'])}]
        self.assertEqual(sai, [], 'cột ca của bang-ke.tsv không phải ca khung chạy cho dòng đó')

    def test_ba_ca_ban_trong_mot_ca(self):
        """YT3-03, YT4-01, YT4-02, YT5-01 (E20): ca đi qua đủ ba ca bàn (đã lên Drive, chưa chuyển, kế toán) bằng trạng thái mẫu."""
        self.assertEqual([t for t, _ in CA_BAN], ['da-len-drive', 'chua-chuyen', 'ke-toan'])
        for i in ('YT3-03', 'YT4-01', 'YT4-02', 'YT5-01'):
            ds = K.ca_cua(i)
            self.assertTrue(ds, i)
            self.assertTrue(all('CA_BAN' in inspect.getsource(globals()[c['ham'].__name__]) for c in ds), i)

    def test_H_090_chi_cho_chung_khong_syncthing(self):
        """H-090, P16: lời Bàn Việc trả khi người dùng chỉ sai chỗ thư mục Chung không nhắc Syncthing hay tên tệp mã."""
        import khoi_dong
        with tempfile.TemporaryDirectory() as d:
            loi = []
            for duong in (os.path.join(d, 'khong-co'), d):
                with self.assertRaises(ValueError) as e:
                    khoi_dong.nhan_chung(duong)
                loi.append(str(e.exception))
            self.assertFalse([x for x in loi if 'Syncthing' in x or 'trang-thai.json' in x], loi)
            self.assertTrue(loi[0].startswith('Không thấy thư mục đó trên máy này.'), loi)
