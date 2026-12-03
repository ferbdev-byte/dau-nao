# -*- coding: utf-8 -*-
"""B24 (T035): các màn dùng hằng ngày của Bàn Việc mới: Hôm nay (M06), Hồ sơ (M07), Để file ở đâu (M08), Kho (M09), Gửi file (M10),
File đã xoá (M11), ô tìm (M12). Bài CI trình duyệt.

Ca theo dòng bảng kê đăng ký vào sổ khung.CA; khung "không roll back" (test_b24_khong_lui.py) chạy chúng ở ba chế độ (thường, không WebGL,
giảm chuyển động) trên trang thử. Mỗi ca đặt một trạng thái mẫu bằng cách chặn fetch của trang ngay trong trình duyệt: /api/state trả bản mẫu,
các cổng POST được chỉ định trả lời mẫu và ghi lại thân yêu cầu (window.__goi). Ca không bấm thật vào cổng mở file, gửi file hay lấy lại
(trừ /api/mo với tệp chạy được: Bàn Việc chặn trước khi mở, và /api/hop-gui ở bàn không có thư mục Gửi lên máy chủ).

Hợp đồng trang dùng ở đây (van-phong/src/ban-viec): mỗi màn là section[data-man=…] có h1; chỗ [data-o=…] trong màn; nút mang data-lam;
BV.gui.tha([{f, duong}]) (thả file vào Gửi file); BV.ui.nhip {kho, khoHet, tra} (nhịp hỏi lại /api/tra, mili giây); BV.canh.tt().bay
(số lần tờ giấy đã bay ở Hôm nay); hộp hỏi [data-o="hop"] với nút value="co"/"khong"; ô tìm [role=combobox] trong đầu trang.
"""
import re
import time

from khung import *  # noqa: F401,F403
import khung as K
from test_b24_man_khung import kiem, chu, hien, cho, tai, CHO


def setUpModule():
    getattr(K, 'bat_dau_b24', lambda: None)()


# ---------------- trạng thái mẫu và cổng giả, đặt ngay trong trang ----------------
NAP = r"""(function(){if(window.__fs)return;window.__fs=window.fetch;window.__goi=[];
 window.fetch=function(u,o){var d=String(u).split('?')[0];
  if(d==='/api/state'&&window.__st)return Promise.resolve(new Response(JSON.stringify(window.__st)));
  var g=window.__gia&&window.__gia[d];
  if(g!==undefined){var b=null;try{b=o&&typeof o.body==='string'?JSON.parse(o.body):(o&&o.body?{tep:o.body.name}:null)}catch(e){}
   window.__goi.push({d:d,u:String(u),b:b,h:(o&&o.headers)||{}});
   var j=typeof g==='function'?g(d,o,b):g;
   return Promise.resolve(j).then(function(j){if(j===null)throw new TypeError('thử mất kết nối');return new Response(JSON.stringify(j))})}
  return window.__fs.apply(window,arguments)}})()"""
MAU = r"""var N=Date.now()/1000,D=86400;
var HO={ho:[{ma:'HS-0001',ten:'Hợp đồng khách A',kieu:'duyet',mo:N-3*D,
  tep:[{ma:'f1',ten:'HD_KhachA_PL01_2026-11-16.docx',o:'cho',tu:N-4*D-60},{ma:'f2',ten:'BaoGia_KhachB_2026-11-20.xlsx',o:'lam',tu:N-D},
       {ma:'f3',ten:'PhieuCan_PC0457_2026-11-25.pdf',o:'mat',tu:N-2*D}],
  duyet:[{ma:'d1',ten:'HD_KhachA_2026-11-12.docx',tu:N-10*D,nhom:'HopDong'}],
  doi:[[N-D,'Bạn gắn BaoGia_KhachB_2026-11-20.xlsx.'],[N-3*D,'Bạn mở hồ sơ.']],
  goi:{ma:'f9',ten:'HD_KhachA_PL02_2026-11-28.docx',o:'lam'},moi:false},
 {ma:'HS-0002',ten:'Việc kho tháng 11',kieu:'viec',mo:N-D,tep:[],duyet:[],doi:[[N-D,'Bạn mở hồ sơ.']],goi:null,moi:false}],
 le:[{ma:'f9',ten:'HD_KhachA_PL02_2026-11-28.docx',o:'lam',tu:N-3600},{ma:'f8',ten:'bien ban moi.pdf',o:'',tu:N-600}],
 ke:[{ma:'k1',ten:'BaoGia_KhachC_2026-11-01.pdf',nhom:'BaoGia',tu:N-2*D}],
 nhac:[{ma:'f1',loai:'cho',cau:'File chờ duyệt đã quá 3 ngày.'},{ma:'f8',loai:'ten',cau:'Đặt lại tên theo luật Loai_DoiTac_Ngay.'}],
 co_drive:true};
var HG={thu_muc:'',cho:[{ten:'PhieuCan_PC0458.pdf',kb:210},{ten:'Anh xe tai 25-11.jpg',kb:1400}],so_cho:2,tu_gui:true,gio:'16:30',luc:N-3600,so:3,giu:'',
 da_gui:[{ten:'BaoCao_Tuan47.xlsx',luc:N-600,tt:'cho-nhan',nhan:0,xong:0,rut:0,loi:''}],cho_nhan:1};
var LL={ds:[{bao:'b1',nguon:'chu',khoa:'b1',duong:'Hop-dong/a.docx',ten:'a.docx',cho:'',luc:N-300,kb:20,tt:'',loi:'',ban:[{luc:N-300},{luc:N-D}],bao_chu:'b1c'},
 {bao:'b2',nguon:'may',khoa:'b2',duong:'b.xlsx',ten:'b.xlsx',cho:'Hop-dong',luc:N-7200,kb:8,tt:'loi',loi:'Máy chủ không có bản đó của file này.',ban:[],bao_chu:'b2'}],
 so:5,hom_nay:3,loat:[{tu:N-3600,so:12,bao:['b1'],dang:false}],vua:[{ten:'c.docx',cho:''}]};
var LD={tt:'san-sang',buoc:'san-sang',dang_chay:false,dong:[],nut:{lenh:'mo-thu-muc',nhan:'Mở thư mục của tôi'},nut_phu:null,thu_lai:false,ten_ban:'NhanvienD',
 noi_lam:'G:\\Drive của tôi\\NhanvienD',theo:'ma',ho_ten:'',gmail:'',gmail_loi:false,thieu_ho_ten:true};
"""


def dat(t, sua='', gia='{}'):
    """Trang nhận một /api/state mẫu: bản thật lúc bắt đầu ca, sửa bằng mã JS (biến t là s.tram; MAU cho sẵn HO, HG, LL, LD). gia: cổng giả."""
    t.tinh(NAP)
    t.tinh("(function(){if(!window.__st)window.__goc=BV.ui.s;%s var s=JSON.parse(JSON.stringify(window.__goc)),t=s.tram;%s;"
           "window.__st=s;window.__gia=%s;window.__goi=[];return BV.ui.tai()})()" % (MAU, sua, gia))
    cho(t, 0)                       # tinh chờ BV.ui.tai() vẽ xong; chỉ chờ thêm hai khung cho bố cục


def bo(t):
    """Trả trang về Bàn Việc thật: bỏ trạng thái mẫu và cổng giả, đóng hộp hỏi."""
    t.tinh("(function(){var h=document.querySelector('[data-o=\"hop\"]');if(h&&h.open){var k=h.querySelector('[value=\"khong\"]');if(k)k.click()}"
           "window.__st=null;window.__gia=null;if(window.__fs){window.fetch=window.__fs;delete window.__fs}"
           "if(BV.ui.nhip0){BV.ui.nhip=BV.ui.nhip0;delete BV.ui.nhip0}return BV.ui.tai()})()")
    cho(t, 0)


def nhanh(t):
    """Nhịp hỏi lại /api/tra nhanh hơn cho bài (giá trị gốc trả lại ở bo())."""
    t.tinh("BV.ui.nhip0=BV.ui.nhip;BV.ui.nhip=Object.assign({},BV.ui.nhip,{kho:60,tra:60})")


def goi(t, d=None):
    return [x for x in t.tinh("window.__goi||[]") if d is None or x['d'] == d]


def chu_o(t, chon):
    return t.tinh("(function(e){return e?e.innerText.replace(/\\s+/g,' ').trim():null})(document.querySelector(%s))" % json.dumps(chon))


def man_chu(t, ten):
    return chu_o(t, '[data-man="%s"]' % ten) or ''


def bao(t):
    return chu(t, 'bao') or ''


def bam(t, nhan, trong='body', dung=True):
    """Bấm phần tử đang hiện có chữ (hay tên truy cập) đúng bằng nhan, trong khung chọn trong. dung=False: chữ bắt đầu bằng nhan."""
    ok = t.tinh("""(function(){var c=document.querySelector(%s);if(!c)return 'thieu-khung';
      var ds=[].filter.call(c.querySelectorAll('button,a,[role=option],label,summary,input'),function(e){
        var x=(e.getAttribute('aria-label')||e.textContent||'').replace(/\\s+/g,' ').trim();
        return (%s?x===%s:x.indexOf(%s)===0)&&e.getClientRects().length&&!e.closest('[hidden]')});
      if(!ds.length)return 'thieu';ds[0].click();return 'ok'})()""" % (json.dumps(trong), 'true' if dung else 'false', json.dumps(nhan), json.dumps(nhan)))
    kiem(ok == 'ok', 'không thấy "%s" trong %s (%s)' % (nhan, trong, ok))
    cho(t, 80)


def hop(t, co=True):
    """Hộp hỏi đang mở: trả câu hỏi rồi bấm Có (hay Không)."""
    cau = t.tinh("(function(h){return h&&h.open?h.textContent.replace(/\\s+/g,' ').trim():null})(document.querySelector('[data-o=\"hop\"]'))")
    kiem(cau, 'không có hộp hỏi')
    t.tinh("document.querySelector('[data-o=\"hop\"] [value=\"%s\"]').click()" % ('co' if co else 'khong'))
    cho(t, 120)
    return cau


def thay(t, chon):
    """Phần tử chon đang hiện và nằm trọn trong khung nhìn (không phải cuộn), điểm giữa nhận cú bấm là chính nó."""
    return t.tinh("""(function(e){if(!e||e.closest('[hidden]')||!e.getClientRects().length)return false;var b=e.getBoundingClientRect();
      if(b.top<0||b.bottom>innerHeight||b.left<0||b.right>innerWidth)return false;var p=document.elementFromPoint(b.left+b.width/2,b.top+b.height/2);
      return !!p&&(p===e||e.contains(p))})(document.querySelector(%s))""" % json.dumps(chon))


def co_trong(dong, *cau):
    for c in cau:
        kiem(c in dong, 'thiếu "%s" trong: %s' % (c, dong[:600]))


# ---------------- M06 Hôm nay ----------------
def test_W_049_W_050_W_229_W_230_chao(t):
    try:
        dat(t, "t.ho_so=HO;t.nguoi_dung='Nguyễn Thị Mẫu';t.khoa.quyen=[]")
        t.man('hom-nay')
        loi = chu(t, 'loi-chao') or ''
        kiem(re.match(r'^Chào buổi (sáng|trưa|chiều|tối), Nguyễn Thị Mẫu!$', loi), 'W-229: lời chào theo buổi: %r' % loi)
        kiem(chu(t, 'cau-hoi') == 'Tiếp tục công việc của bạn?', 'W-049: có hồ sơ thì hỏi tiếp tục: %r' % chu(t, 'cau-hoi'))
        n = t.tinh("[].filter.call(document.querySelectorAll('[data-o=\"ds-viec\"]>li.viec:not(.rong):not(.giup)'),function(l){return !l.querySelector('.bieu[data-loai=\"tro-ly\"]')}).length")  # chip đếm việc của Cần bạn làm, trừ nhóm Trợ lý đang làm giúp bạn (review UX C2)
        kiem(n and chu(t, 'vien-viec') == '%d việc cần xử lý' % n, 'W-050: %r, Cần bạn làm %d dòng' % (chu(t, 'vien-viec'), n))
        kiem(chu(t, 'gioi-thieu') == 'Gửi giấy tờ lên hay lấy giấy tờ về, làm ngay ở đây.', 'W-230 bàn văn phòng: %r' % chu(t, 'gioi-thieu'))
        kiem(re.search(r'\d\d/\d\d/\d{4}', chu(t, 'ngay') or ''), 'W-050: ngày trên đầu trang')
        dat(t, "t.ho_so=Object.assign(HO,{ho:[],nhac:[],ke:[]});t.viec={cho:{so:0,ds:[]},lam:{so:0,ds:[]},xong:{so:0,ds:[]}};t.tac_nhan=[{ten:'claude-1',viec:'Đang chờ việc'}];t.nguoi_dung='';t.khoa.quyen=['ke-toan']")
        kiem(chu(t, 'loi-chao') == 'Chào bạn!', 'W-229: chưa có tên thì "Chào bạn!": %r' % chu(t, 'loi-chao'))
        kiem(chu(t, 'cau-hoi') == 'Hôm nay bạn làm gì?', 'W-049: chưa có hồ sơ')
        kiem(chu(t, 'vien-viec') == 'Không có gì cần xử lý', 'W-050: không lời nhắc, trợ lý đang chờ việc: %r' % chu(t, 'vien-viec'))
        kiem(chu(t, 'gioi-thieu') == 'Sổ sách làm xong thì bỏ vào đây, máy tự đưa về công ty.', 'W-230 bàn kế toán: %r' % chu(t, 'gioi-thieu'))
    finally:
        bo(t)


def test_W_051_W_052_can_ban_lam(t):
    try:
        dat(t, "t.ho_so=HO")
        t.man('hom-nay')
        the = chu_o(t, '[data-o="can-lam"]') or ''
        kiem(t.tinh("(document.querySelector('[data-o=\"can-lam\"] h2')||{}).textContent") == 'Cần bạn làm', 'thiếu thẻ "Cần bạn làm"')
        dau = chu_o(t, '[data-o="can-lam"] li') or ''
        co_trong(dau, 'Hợp đồng khách A', 'HS-0001', 'HD_KhachA_PL01_2026-11-16 chờ duyệt 4 ngày', 'Tài liệu trong hồ sơ (3 file của tôi)',
                 'Bản duyệt gần nhất')
        kiem('Việc thường, không có quy trình duyệt' not in the, 'hồ sơ có duyệt không ghi "Việc thường"')
        bam(t, 'Làm tiếp', '[data-o="can-lam"]')
        kiem(t.tinh("location.hash") == '#man=ho-so', 'W-051: Làm tiếp mở màn Hồ sơ')
        kiem(t.tinh("(function(){var s=document.querySelector('[data-man=\"ho-so\"]');var h=[].find.call(s.querySelectorAll('h1'),function(x){"
                    "return !x.closest('[hidden]')});return h&&h.textContent})()") == 'Hợp đồng khách A', 'W-051: Làm tiếp mở đúng hồ sơ')
        t.man('hom-nay')
        dat(t, "HO.ho.reverse();t.ho_so=HO")
        co_trong(chu_o(t, '[data-o="can-lam"] li') or '', 'Việc kho tháng 11', 'Việc thường, không có quy trình duyệt', 'Chưa gắn file nào')
    finally:
        bo(t)


def test_W_051_W_052_tu_bon_nut(t):
    """Thẻ tủ: bốn nút Đang làm, Chờ duyệt, Đã xong, Đã duyệt có số và aria-pressed; bấm một nút thì File của tôi chỉ còn file của ngăn đó."""
    try:
        dat(t, "t.ho_so=HO")
        t.man('hom-nay')
        n = t.tinh("""[].map.call(document.querySelectorAll('[data-man="hom-nay"] [data-ngan]'),function(b){return {ten:b.querySelector('span').textContent.trim(),
          so:b.querySelector('b').textContent.trim(),ap:b.getAttribute('aria-pressed'),the:b.tagName,phu:(b.querySelector('small')||{}).textContent}})""")
        kiem([x['ten'] for x in n] == ['Đang làm', 'Chờ duyệt', 'Đã xong', 'Đã duyệt'], 'bốn nút của tủ: %r' % n)
        kiem([x['so'] for x in n] == ['2', '1', '0', '2'], 'số của bốn ngăn: %r' % [x['so'] for x in n])
        kiem(all(x['the'] == 'BUTTON' and x['ap'] == 'false' for x in n), 'nút HTML, aria-pressed=false lúc đầu')
        kiem(n[3]['phu'] == 'kệ đã duyệt, cả công ty cùng xem', 'Đã duyệt theo nghĩa kệ đã duyệt (ui.js:238): %r' % n[3]['phu'])
        ds = lambda: t.tinh("[].map.call(document.querySelectorAll('[data-o=\"ds-file\"] li'),function(l){return l.querySelector('.ten').textContent})")  # noqa: E731
        kiem(len(ds()) == 7, 'File của tôi có đủ file của bàn: %r' % ds())
        t.tinh("document.querySelector('[data-ngan=\"cho\"]').click()")
        cho(t)
        kiem(t.tinh("document.querySelector('[data-ngan=\"cho\"]').getAttribute('aria-pressed')") == 'true', 'bấm Chờ duyệt: aria-pressed=true')
        kiem(ds() == ['HD_KhachA_PL01_2026-11-16.docx'], 'lọc theo ngăn Chờ duyệt: %r' % ds())
        kiem(chu(t, 'loc-ngan') == 'Chờ duyệt', 'tiêu đề lọc: %r' % chu(t, 'loc-ngan'))
        t.tinh("document.querySelector('[data-ngan=\"duyet\"]').click()")
        cho(t)
        kiem(sorted(ds()) == ['BaoGia_KhachC_2026-11-01.pdf', 'HD_KhachA_2026-11-12.docx'], 'lọc Đã duyệt: %r' % ds())
        t.tinh("document.querySelector('[data-ngan=\"duyet\"]').click()")
        cho(t)
        kiem(t.tinh("document.querySelector('[data-ngan=\"duyet\"]').getAttribute('aria-pressed')") == 'false' and len(ds()) == 7, 'bấm lại thì bỏ lọc')
        kiem(chu(t, 'loc-ngan') == 'Tất cả ngăn', 'bỏ lọc: %r' % chu(t, 'loc-ngan'))
    finally:
        bo(t)


def test_W_065_W_067_hom_nay_trong(t):
    try:
        dat(t, "t.ho_so=Object.assign(HO,{ho:[],co_drive:false,le:[],ke:[],nhac:[]});t.tac_nhan=[]")
        t.man('hom-nay')
        co_trong(chu_o(t, '[data-o="can-lam"]') or '', 'Máy chủ chưa gửi dữ liệu Drive cho bàn này', 'Phần này hiện lên sau lượt lấy Drive kế tiếp')
        dat(t, "t.ho_so=Object.assign(HO,{ho:[],nhac:[]})")
        co_trong(chu_o(t, '[data-o="can-lam"]') or '', 'Chưa có hồ sơ nào', 'Bạn có 2 file trên Drive chưa vào hồ sơ nào')
        dat(t, "t.ho_so=Object.assign(HO,{ho:[],le:[],nhac:[]})")
        co_trong(chu_o(t, '[data-o="can-lam"]') or '', 'Máy chủ chưa thấy file nào trong thư mục của bạn trên Drive công ty')
        bam(t, 'Để file ở đâu', '[data-o="can-lam"]')
        kiem(t.tinh("location.hash") == '#man=de-file', 'W-066: Để file ở đâu')
        t.man('hom-nay')
        bam(t, 'Mở hồ sơ mới', '[data-o="can-lam"]')
        kiem(t.tinh("location.hash") == '#man=ho-so', 'W-066, W-067: Mở hồ sơ mới')
    finally:
        bo(t)


def test_W_067_W_071_can_lam_phu(t):
    """Dòng phụ của "Cần bạn làm": lời nhắc (Sửa), trợ lý (Xem việc, tên việc không có "---"), bản kệ mới (Lấy về); không có gì thì một câu."""
    try:
        nhanh(t)
        dat(t, "t.ho_so=HO;t.song=1;t.tac_nhan=[{ten:'claude-1',vai:'',nguon:'claude',viec:'---'}]",
            "{'/api/ho-so':{ok:true,ma:'X9'},'/api/tra':{chinh:'Đã lấy về: BaoGia_KhachC_2026-11-01.pdf'}}")
        t.man('hom-nay')
        the = chu_o(t, '[data-o="can-lam"]') or ''
        co_trong(the, 'HD_KhachA_PL01_2026-11-16.docx', 'Chờ duyệt quá 3 ngày', 'bien ban moi.pdf', 'Chưa đặt tên đúng luật', 'Trợ lý của bàn',
                 '(Việc chưa đặt tên)', 'BaoGia_KhachC_2026-11-01.pdf', 'Vào kệ đã duyệt')
        kiem('---' not in the, 'FR-024: không hiện dòng "---"')
        kiem(t.tinh("(function(){var a=[].find.call(document.querySelectorAll('[data-o=\"can-lam\"] a'),function(a){return a.textContent.trim()==='Xem việc'});"
                    "return a&&a.getAttribute('href')})()") == '#man=tro-ly', 'W-069: Xem việc mở màn Trợ lý, không mở trang cũ')
        bam(t, 'Sửa', '[data-o="can-lam"]')
        kiem([x['b'] for x in goi(t, '/api/ho-so')] == [{'lenh': 'mo-drive', 'tep': 'f1'}], 'W-068: Sửa mở file trên Drive: %r' % goi(t))
        kiem('File chờ duyệt đã quá 3 ngày.' in bao(t), 'W-068: nhắc lại cần sửa gì: %r' % bao(t))
        bam(t, 'Lấy về', '[data-o="can-lam"]')
        kiem({'lenh': 'lay', 'tep': 'k1'} in [x['b'] for x in goi(t, '/api/ho-so')], 'W-070: Lấy về xin bản kệ')
        # vòng hỏi /api/tra của Lấy về phải xong trong ca này: còn sống thì lời trả của ca sau ghi đè dòng báo (review B24-3 PHẢI SỬA 2)
        han = time.time() + 5
        while bao(t) != 'Đã lấy về: BaoGia_KhachC_2026-11-01.pdf' and time.time() < han:
            cho(t, 50)
        kiem(bao(t) == 'Đã lấy về: BaoGia_KhachC_2026-11-01.pdf', 'W-070: vòng hỏi của Lấy về chưa xong: %r' % bao(t))
        dat(t, "t.ho_so=Object.assign(HO,{nhac:[],ke:[]});t.tac_nhan=[{ten:'claude-1',viec:''},{ten:'claude-2',viec:'Soạn báo giá'}]")
        co_trong(chu_o(t, '[data-o="can-lam"]') or '', 'Trợ lý 1')   # BV.tenTl: số thứ tự, không tên máy
        dat(t, "t.ho_so=Object.assign(HO,{nhac:[],ke:[]});t.tac_nhan=[]")
        co_trong(chu_o(t, '[data-o="can-lam"]') or '', 'Không có lời nhắc nào từ máy chủ.')
    finally:
        bo(t)


def test_W_232_ba_con_so(t):
    try:
        dat(t, "t.khoa.quyen=[];t.so_gui=3;t.gui=[{ten:'a.pdf',kb:2,luc:N-600}];t.so_nhan=2;t.viec={cho:{so:2,ds:[]},lam:{so:1,ds:[]},xong:{so:4,ds:[]}}")
        t.man('hom-nay')
        co_trong(chu_o(t, '[data-o="ba-so"]') or '', 'Đã gửi lên', '3 file', 'Đã lấy về', '2 file', 'Việc được giao', '1 đang làm', '4 việc đã xong')
        dat(t, "t.khoa.quyen=['ke-toan']", "{'/api/ke-toan':{so_hom_nay:2,tong:9,hom_nay:[],gan_day:[{ngay:'2026-11-30',so:4}],ngan_hang:{co:true,so_cho:3}}}")
        cho(t, 150)
        co_trong(chu_o(t, '[data-o="ba-so"]') or '', 'Sổ hôm nay', '2 file', 'Bảy ngày qua', '4 file', 'Chờ giải trình', '3 khoản', 'tiền qua ngân hàng')
    finally:
        bo(t)


def test_W_232_cho_gui_hom_nay(t):
    """Thẻ Chờ gửi của Hôm nay: file chờ, Gửi ngay, Mở thư mục, file vừa gửi với nút Rút lại."""
    try:
        dat(t, "t.hop_gui=HG", "{'/api/hop-gui':{ok:true,so:2}}")
        t.man('hom-nay')
        co_trong(chu_o(t, '[data-o="cho-gui"]') or '', 'Chờ gửi', 'PhieuCan_PC0458.pdf', 'BaoCao_Tuan47.xlsx', 'Rút lại', 'Gửi ngay')
        kiem(t.tinh("(function(){var b=[].find.call(document.querySelectorAll('[data-o=\"cho-gui\"] button'),function(b){return b.textContent.trim()==='Rút lại'});"
                    "return !!b&&b.getClientRects().length>0})()"), 'Rút lại hiện ở thẻ Chờ gửi')
        bam(t, 'Rút lại', '[data-o="cho-gui"]')
        kiem('BaoCao_Tuan47.xlsx' in hop(t), 'Rút lại hỏi lại bằng hộp trong trang')
        kiem([x['b'] for x in goi(t, '/api/hop-gui')] == [{'lam': 'rut', 'ten': 'BaoCao_Tuan47.xlsx'}], 'Rút lại gửi lệnh rut: %r' % goi(t))
        dat(t, "t.hop_gui=null")
        kiem(not hien(t, '[data-o="cho-gui"] [data-lam="hg-rut"]'), 'không có thư mục Gửi lên máy chủ thì không có nút Rút lại')
    finally:
        bo(t)


def test_W_234_ba_viec(t):
    try:
        t.tinh("try{localStorage.removeItem('bls-tram-hd')}catch(e){}")
        tai(t)
        t.man('hom-nay')
        co_trong(chu_o(t, '[data-o="ba-viec"]') or '', 'Bàn Việc làm giúp bạn ba việc', 'Gửi giấy tờ lên', 'Lấy giấy tờ về', 'Việc được giao', 'Rõ rồi')
        bam(t, 'Rõ rồi', '[data-o="ba-viec"]')
        kiem(not hien(t, '[data-o="ba-viec"]'), 'Rõ rồi thì ẩn khối')
        kiem(t.tinh("(function(){try{return localStorage.getItem('bls-tram-hd')}catch(e){return 'loi'}})()") == '1', 'nhớ đã xem')
        tai(t)
        kiem(not hien(t, '[data-o="ba-viec"]'), 'đã xem thì vẽ lại vẫn ẩn')
    finally:
        t.tinh("try{localStorage.removeItem('bls-tram-hd')}catch(e){}")
        tai(t)


def test_W_237_giay_bay(t):
    """T045: file đổi ngăn thì số đổi ngay; tờ giấy chỉ bay khi có 3D và không giảm chuyển động."""
    try:
        dat(t, "t.ho_so=HO")
        t.man('hom-nay')
        truoc = t.tinh("BV.canh.tt().bay")
        dat(t, "HO.ho[0].tep[1].o='cho';t.ho_so=HO")
        kiem(t.tinh("document.querySelector('[data-ngan=\"cho\"] b').textContent") == '2', 'số Chờ duyệt đổi ngay')
        bay = t.tinh("BV.canh.tt().bay") - truoc
        tt = t.tinh("BV.canh.tt()")
        if tt['tat'] or tt['giam']:
            kiem(bay == 0, 'không 3D hay giảm chuyển động thì không có tờ giấy bay: %r' % tt)
        else:
            kiem(bay == 1, 'file sang Chờ duyệt thì tờ giấy bay một lần: %r' % tt)
    finally:
        bo(t)


# ---------------- M07 Hồ sơ ----------------
def test_W_072_W_078_danh_sach_ho_so(t):
    try:
        dat(t, "t.ho_so=HO;t.lo_drive=LD", "{'/api/ho-so':function(d,o,b){return b.ten?{ok:true,ma:'HS-0003'}:{loi:'Đặt tên cho hồ sơ, ví dụ: Hợp đồng Tân Á.'}}}")
        t.man('ho-so')
        m = man_chu(t, 'ho-so')
        co_trong(m, 'Giấy tờ của tôi', 'Mỗi hồ sơ có mã riêng và do bạn mở.', 'HS-0001', 'Hợp đồng khách A', 'Tài liệu có duyệt', '3 file, 1 bản đã duyệt',
                 'HS-0002', 'Việc thường', 'Mở hồ sơ mới', 'Lưu file của hồ sơ vào G:\\Drive của tôi\\NhanvienD', 'Tên hồ sơ')
        o = t.tinh("(function(e){return e&&{ph:e.placeholder,ml:e.maxLength,nhan:e.labels.length}})(document.querySelector('[data-man=\"ho-so\"] input[name=\"ten\"]'))")
        kiem(o == {'ph': 'Ví dụ: Hợp đồng khách A', 'ml': 120, 'nhan': 1}, 'W-075 ô tên: %r' % o)
        kiem(t.tinh("[].map.call(document.querySelectorAll('[data-man=\"ho-so\"] input[name=\"kieu\"]'),function(r){return r.value}).join()") == 'duyet,viec',
             'W-076 hai lựa chọn')
        t.tinh("(function(i){i.focus();i.value='Hợp đồng thử';i.dispatchEvent(new Event('input',{bubbles:true}))})(document.querySelector('[data-man=\"ho-so\"] input[name=\"ten\"]'))")
        # cổng giả như Bàn Việc thật: lệnh mo thêm hồ sơ vào trạng thái rồi mới trả mã
        dat(t, "t.ho_so=HO;t.lo_drive=LD;HO.ho[1].ten='Đổi tên'", "{'/api/ho-so':function(d,o,b){window.__st.tram.ho_so.ho.push("
            "{ma:'HS-0003',ten:b.ten,kieu:b.kieu,mo:Date.now()/1000,tep:[],duyet:[],doi:[],goi:null,moi:true});return {ok:true,ma:'HS-0003'}}}")
        kiem(t.tinh("document.querySelector('[data-man=\"ho-so\"] input[name=\"ten\"]').value") == 'Hợp đồng thử', 'W-075: đang gõ thì không vẽ lại ô')
        t.tinh("document.querySelector('[data-man=\"ho-so\"] input[name=\"kieu\"][value=\"viec\"]').click()")
        bam(t, 'Mở hồ sơ', '[data-man="ho-so"] form')
        kiem([x['b'] for x in goi(t, '/api/ho-so')] == [{'lenh': 'mo', 'ten': 'Hợp đồng thử', 'kieu': 'viec'}], 'W-077: %r' % goi(t))
        kiem(bao(t) == 'Đã mở hồ sơ HS-0003. Gắn file vào ở mục “Gắn thêm file”.', 'W-077: %r' % bao(t))
        cho(t, 150)
        kiem(chu(t, 'ten-man') == 'Hợp đồng thử' and hien(t, '[data-o="ct-ho"]'),
             'W-077: mở xong phải vào hồ sơ vừa mở (review B24-3 PHẢI SỬA 3): %r' % chu(t, 'ten-man'))
        dat(t, "t.ho_so=Object.assign(HO,{ho:[]})", "{'/api/ho-so':{loi:'Đặt tên cho hồ sơ, ví dụ: Hợp đồng Tân Á.'}}")
        t.man('ho-so')
        co_trong(man_chu(t, 'ho-so'), 'Chưa có hồ sơ nào.')
        bam(t, 'Mở hồ sơ', '[data-man="ho-so"] form')
        kiem(bao(t) == 'Đặt tên cho hồ sơ, ví dụ: Hợp đồng Tân Á.', 'W-078: lỗi của Bàn Việc lên dòng báo: %r' % bao(t))
    finally:
        bo(t)


def _mo_ho(t, ma='HS-0001', sua='', gia="{'/api/ho-so':{ok:true,ma:'T1'},'/api/tra':{chinh:'Đã lấy về: HD_KhachA_2026-11-12.docx'}}"):
    dat(t, "t.ho_so=HO;" + sua, gia)
    t.man('hom-nay')                # đang xem một hồ sơ thì #man=ho-so không đổi: rời màn trước để về danh sách
    t.man('ho-so')
    bam(t, ma, '[data-man="ho-so"]', dung=False)
    kiem(t.tinh("(function(){var h=[].find.call(document.querySelectorAll('[data-man=\"ho-so\"] h1'),function(x){return !x.closest('[hidden]')});"
                "return h&&h.textContent})()") != 'Giấy tờ của tôi', 'không mở được hồ sơ %s' % ma)


def test_W_079_W_082_dau_ho_so(t):
    try:
        _mo_ho(t)
        m = man_chu(t, 'ho-so')
        co_trong(m, 'Hôm nay', 'Giấy tờ của tôi', 'HS-0001', 'Hợp đồng khách A', 'Tài liệu có duyệt', 'Hồ sơ này đang vướng ở đâu?')
        kiem(chu(t, 'ten-man') == 'Hợp đồng khách A', 'W-080: tên màn trên đầu trang theo hồ sơ: %r' % chu(t, 'ten-man'))
        bam(t, 'Hồ sơ này đang vướng ở đâu?', '[data-man="ho-so"]')
        co_trong(chu_o(t, '[data-o="tra-ho"]') or '', 'PhieuCan_PC0457_2026-11-25.pdf', 'không còn thấy trên Drive')
        bam(t, 'Giấy tờ của tôi', '[data-man="ho-so"] nav')
        kiem(chu(t, 'ten-man') == 'Giấy tờ của tôi', 'W-079: đường dẫn Giấy tờ của tôi về danh sách')
        bam(t, 'HS-0001', '[data-man="ho-so"]', dung=False)
        bam(t, 'Hôm nay', '[data-man="ho-so"] nav')
        kiem(t.tinh("location.hash") == '#man=hom-nay', 'W-079: đường dẫn Hôm nay')
    finally:
        bo(t)


def test_W_083_W_087_file_trong_ho_so(t):
    try:
        _mo_ho(t)
        ct = chu_o(t, '[data-o="ct-ho"]') or ''
        co_trong(ct, 'File của tôi', 'HD_KhachA_PL01_2026-11-16.docx', 'Chờ duyệt', 'trong ngăn Chờ duyệt từ', 'đã 4 ngày', 'Mở trên Drive',
                 'Soạn tin nhắc người duyệt', 'Gỡ khỏi hồ sơ', 'Muốn đổi trạng thái thì kéo file sang ngăn khác trên Drive.')
        bam(t, 'Mở trên Drive', '[data-o="ct-ho"]')
        kiem(goi(t, '/api/ho-so')[-1]['b'] == {'lenh': 'mo-drive', 'tep': 'f1'} and bao(t) == 'Đã mở file trong trình duyệt.', 'W-084: %r' % bao(t))
        bam(t, 'Soạn tin nhắc người duyệt', '[data-o="ct-ho"]')
        co_trong(chu_o(t, '[data-o="tra-ho"]') or '', 'HD_KhachA_PL01_2026-11-16.docx', 'HS-0001')
        bam(t, 'Gỡ khỏi hồ sơ', '[data-o="ct-ho"]')
        kiem(goi(t, '/api/ho-so')[-1]['b'] == {'lenh': 'go', 'hs': 'HS-0001', 'tep': 'f1'}, 'W-086: %r' % goi(t))
        kiem(bao(t) == 'Đã gỡ khỏi hồ sơ. File trên Drive không đổi gì.', 'W-086: %r' % bao(t))
        bam(t, 'PhieuCan_PC0457_2026-11-25', '[data-o="tat-ca"]', dung=False)
        ct = chu_o(t, '[data-o="ct-ho"]') or ''
        co_trong(ct, 'lượt lấy Drive gần nhất không thấy file này')
        kiem('Mở trên Drive' not in ct, 'W-084: file không còn trên Drive thì không có Mở trên Drive')
        dat(t, "HO.ho[0].tep[1].o='xong';t.ho_so=HO")
        bam(t, 'BaoGia_KhachB_2026-11-20', '[data-o="tat-ca"]', dung=False)
        co_trong(chu_o(t, '[data-o="ct-ho"]') or '', 'Đã xong là việc của bạn đã xong, chưa phải đã duyệt.')
    finally:
        bo(t)


def test_W_347_ket_qua_duyet(t):
    try:
        _mo_ho(t, sua="HO.ho[0].tep[0].kq={q:'tra',n:2,ai:'Hùng',luc:N-D,ly:'Thiếu chữ ký'};HO.ho[0].tep[1].kq={q:'duyet',n:1,ai:'Hùng',luc:N}")
        co_trong(chu_o(t, '[data-o="ct-ho"]') or '', 'Bản 2 bị Hùng trả lại', '. Lý do: Thiếu chữ ký')
        bam(t, 'BaoGia_KhachB_2026-11-20', '[data-o="tat-ca"]', dung=False)
        co_trong(chu_o(t, '[data-o="ct-ho"]') or '', 'Bản 1 đã được Hùng duyệt hôm nay.')
        bam(t, 'PhieuCan_PC0457_2026-11-25', '[data-o="tat-ca"]', dung=False)
        kiem('Bản ' not in (chu_o(t, '[data-o="ct-ho"]') or ''), 'W-347: tệp chưa có kết quả duyệt thì không có dòng kết quả')
    finally:
        bo(t)


def test_W_088_W_090_ban_da_duyet(t):
    try:
        nhanh(t)
        _mo_ho(t)
        bam(t, 'Bản trong kệ từ', '[data-o="tat-ca"]', dung=False)
        ct = chu_o(t, '[data-o="ct-ho"]') or ''
        co_trong(ct, 'Bản đã duyệt', 'HD_KhachA_2026-11-12.docx', 'Đã duyệt', 'có trong kệ đã duyệt (HopDong) từ', 'Lấy về máy', 'Mở trên Drive',
                 'Bàn Việc chỉ ghi nhận ngày bản này vào kệ.')
        bam(t, 'Lấy về máy', '[data-o="ct-ho"]')
        kiem(goi(t, '/api/ho-so')[-1]['b'] == {'lenh': 'lay', 'tep': 'd1'}, 'W-089: %r' % goi(t))
        cho(t, 400)
        kiem(bao(t) == 'Đã lấy về: HD_KhachA_2026-11-12.docx', 'W-089: báo câu trả lời của máy chủ: %r' % bao(t))
        kiem(goi(t, '/api/tra') and goi(t, '/api/tra')[0]['u'] == '/api/tra?ma=T1', 'W-089: hỏi /api/tra theo mã phiếu')
        bam(t, 'Mở trên Drive', '[data-o="ct-ho"]')
        kiem(goi(t, '/api/ho-so')[-1]['b'] == {'lenh': 'mo-drive', 'tep': 'd1'}, 'W-090')
    finally:
        bo(t)


def test_W_091_W_094_gan_file(t):
    try:
        _mo_ho(t, 'HS-0002')
        co_trong(man_chu(t, 'ho-so'), 'Việc thường', 'Hồ sơ trống', 'Hồ sơ chưa có file nào. Gắn file ở mục ngay dưới.', 'Gắn thêm file (2 file chưa vào hồ sơ nào)')
        kiem(t.tinh("document.querySelector('[data-o=\"gan\"]').open"), 'W-093: hồ sơ trống thì mục Gắn thêm file mở sẵn')
        kiem('BaoGia_KhachC' not in (chu_o(t, '[data-o="gan"]') or ''), 'W-093: hồ sơ việc thường không gắn bản kệ đã duyệt')
        _mo_ho(t, 'HS-0001')
        g = chu_o(t, '[data-o="gan"]') or ''
        kiem(not t.tinh("document.querySelector('[data-o=\"gan\"]').open"), 'hồ sơ có file thì mục gập đóng')
        t.tinh("document.querySelector('[data-o=\"gan\"] summary').click()")
        g = chu_o(t, '[data-o="gan"]') or ''
        co_trong(g, 'Gắn thêm file (3 file chưa vào hồ sơ nào)', 'HD_KhachA_PL02_2026-11-28', 'Ngăn Đang làm', 'Ngoài ba ngăn', 'Kệ đã duyệt, BaoGia')
        bam(t, 'Gắn', '[data-o="gan"]')
        kiem(goi(t, '/api/ho-so')[-1]['b'] == {'lenh': 'gan', 'hs': 'HS-0001', 'tep': 'f9'}, 'W-093: %r' % goi(t))
        kiem(bao(t) == 'Đã gắn vào hồ sơ HS-0001.', 'W-093: %r' % bao(t))
        t.tinh("window.__gia['/api/ho-so']={loi:'Hồ sơ đã đủ 60 file.'}")
        bam(t, 'Gắn', '[data-o="gan"]')
        kiem(bao(t) == 'Hồ sơ đã đủ 60 file.', 'W-094: lỗi gắn lên dòng báo: %r' % bao(t))
        dat(t, "t.ho_so=Object.assign(HO,{le:[],ke:[]})")
        co_trong(chu_o(t, '[data-o="gan"]') or '', 'Không còn file nào chưa gắn.')
    finally:
        bo(t)


def test_W_095_W_097_doi_goi_y(t):
    try:
        _mo_ho(t)
        co_trong(man_chu(t, 'ho-so'), 'Dòng đời hồ sơ', 'Bạn mở hồ sơ.', 'Bạn gắn BaoGia_KhachB_2026-11-20.xlsx.')
        g = chu_o(t, '[data-o="goi-y"]') or ''
        co_trong(g, 'HD_KhachA_PL02_2026-11-28.docx', 'trong ngăn Đang làm', 'có tên gần giống', 'Bàn Việc chỉ gợi ý, không tự gắn.',
                 'File này có thuộc hồ sơ HS-0001 không?', 'Gắn vào hồ sơ', 'Không phải')
        bam(t, 'Không phải', '[data-o="goi-y"]')
        kiem(goi(t, '/api/ho-so')[-1]['b'] == {'lenh': 'bo-goi', 'hs': 'HS-0001', 'tep': 'f9'}, 'W-096: %r' % goi(t))
        kiem(bao(t) == 'Sẽ không gợi ý file này cho hồ sơ HS-0001 nữa.', 'W-096: %r' % bao(t))
        dat(t, "HO.ho.shift();t.ho_so=HO")
        kiem(chu(t, 'ten-man') == 'Giấy tờ của tôi', 'W-097: hồ sơ không còn thì về danh sách: %r' % chu(t, 'ten-man'))
    finally:
        bo(t)


# ---------------- M08 Để file ở đâu ----------------
def test_W_098_W_102_de_file(t):
    try:
        dat(t, "t.lo_drive=LD", "{'/api/lo-drive':{ok:true}}")
        t.man('de-file')
        m = man_chu(t, 'de-file')
        co_trong(m, 'Để file ở đâu', 'Bạn làm việc trên Google Drive của công ty.', 'Thư mục của bạn trên máy này:', 'G:\\Drive của tôi\\NhanvienD',
                 'Lưu và mở file làm việc ở đây.', '01_LamViec_NhanSu', '1_DangLam', 'đang soạn, còn sửa', '2_ChoDuyet',
                 'đã xong phần mình, chờ người duyệt xem', '3_DaXong', 'việc của bạn đã xong. Chưa phải đã duyệt', '02_BaoCao_DaDuyet',
                 'kệ đã duyệt, cả công ty cùng xem', 'HopDong', 'BaoGia', 'HoaDon', 'BaoCao', 'Khac', 'Ba điều cần nhớ', 'Loai_DoiTac_Ngay')
        kiem('Bàn Việc nhận thư mục này theo tên.' not in m, 'theo mã thì không có câu theo tên')
        mau = t.tinh("[].map.call(document.querySelectorAll('[data-man=\"de-file\"] [data-ngan-o]'),function(e){return e.dataset.nganO+':'+getComputedStyle(e).backgroundColor})")
        kiem(len(mau) == 4 and len({x.split(':')[1] for x in mau}) == 4, 'FR-028: sơ đồ thư mục vẽ thành ô màu, mỗi ngăn một màu: %r' % mau)
        bam(t, 'Mở thư mục của tôi', '[data-man="de-file"]')
        kiem(goi(t, '/api/lo-drive') and goi(t, '/api/lo-drive')[-1]['b'] == {'lenh': 'mo-thu-muc'}, 'W-100')
        dat(t, "LD.theo='ten';t.lo_drive=LD")
        co_trong(man_chu(t, 'de-file'), 'Bàn Việc nhận thư mục này theo tên.')
        dat(t, "t.lo_drive=null")
        kiem('Thư mục của bạn trên máy này' not in man_chu(t, 'de-file'), 'W-099: chưa sẵn sàng thì không có thư mục')
    finally:
        bo(t)


def test_W_102_dong_cuoi_khong_bi_che(t):
    """FR-016 (analyze-2 E26): dòng chữ cuối của Để file ở đâu nhận cú bấm ở điểm giữa, khi bảng kết quả của ô tìm đang mở và đang đóng."""
    xem = """(function(){var s=document.querySelector('[data-man="de-file"]');var ds=[].filter.call(s.querySelectorAll('p,li'),function(e){
      return e.getClientRects().length&&e.textContent.trim()});var e=ds[ds.length-1];e.scrollIntoView({block:'end'});var b=e.getBoundingClientRect();
      var p=document.elementFromPoint(b.left+Math.min(40,b.width/2),b.top+b.height/2);return {ok:!!p&&(p===e||e.contains(p)),chu:e.textContent.slice(0,40)}})()"""
    try:
        t.man('de-file')
        r = t.tinh(xem)
        kiem(r['ok'], 'dòng cuối bị che khi ô tìm đóng: %r' % r)
        t.tinh("(function(i){i.focus();i.value='a';i.dispatchEvent(new Event('input',{bubbles:true}))})(document.querySelector('[role=\"combobox\"]'))")
        cho(t)
        kiem(t.tinh("document.querySelector('[role=\"combobox\"]').getAttribute('aria-expanded')") == 'true', 'ô tìm chưa mở bảng kết quả')
        r = t.tinh(xem)
        kiem(r['ok'], 'dòng cuối bị che khi ô tìm đang mở: %r' % r)
    finally:
        t.tinh("(function(i){if(!i)return;i.value='';i.dispatchEvent(new Event('input',{bubbles:true}));i.blur()})(document.querySelector('[role=\"combobox\"]'))")


# ---------------- M09 Kho ----------------
def test_W_013_W_103_W_111_W_240_W_242_tim_kho(t):
    try:
        nhanh(t)
        dat(t, "", "{'/api/xin':{ok:true,ma:'X1'},'/api/tra':{},'/api/mo':{ok:true}}")
        t.man('kho')
        m = man_chu(t, 'kho')
        co_trong(m, 'Tài liệu đã duyệt', 'Máy chủ tìm trong những tài liệu bàn của bạn được xem.', 'Tìm')
        o = t.tinh("(function(e){return e&&{ph:e.placeholder,ml:e.maxLength,ten:e.getAttribute('aria-label')}})(document.querySelector('[data-man=\"kho\"] input'))")
        kiem(o == {'ph': 'Ví dụ: hợp đồng khách A tháng 11', 'ml': 300, 'ten': 'Tài liệu cần tìm trong kho công ty'}, 'W-104: %r' % o)
        go = "(function(i){i.value=%s;i.dispatchEvent(new Event('input',{bubbles:true}));i.form.requestSubmit()})(document.querySelector('[data-man=\"kho\"] input'))"
        t.tinh(go % json.dumps('a'))
        cho(t)
        kiem(chu(t, 'kho-tt') == 'Viết tên khách, số hợp đồng hoặc tên file cần lấy.', 'W-105, W-241: %r' % chu(t, 'kho-tt'))
        kiem(not goi(t, '/api/xin'), 'gõ dưới 2 chữ thì không gửi phiếu')
        t.tinh(go % json.dumps('hợp đồng khách A'))
        cho(t, 150)
        kiem(goi(t, '/api/xin')[-1]['b'] == {'hoi': 'hợp đồng khách A'}, 'W-104: %r' % goi(t))
        kiem((chu(t, 'kho-tt') or '').startswith('Đã gửi về máy chủ, đang chờ trả lời.'), 'W-106: %r' % chu(t, 'kho-tt'))
        kiem(t.tinh("document.querySelector('[data-man=\"kho\"] form button').disabled"), 'W-104: nút Tìm khoá khi đang chờ')
        han = time.time() + 3   # lời hỏi /api/tra chạy theo hẹn giờ: máy chậm (không WebGL) có thể chưa tới sau 150 ms
        while '/api/tra?ma=X1' not in [x['u'] for x in goi(t, '/api/tra')] and time.time() < han:
            cho(t, 50)
        kiem('/api/tra?ma=X1' in [x['u'] for x in goi(t, '/api/tra')], 'W-013: hỏi /api/tra theo mã phiếu: %r' % goi(t, '/api/tra'))
        t.tinh("window.__gia['/api/tra']={tt:'chon',ds:[{id:3,ten:'HD_A.docx',loai:'Hợp đồng',thu_muc:'HopDong',ngay:'12/11',kb:20,quyen:'duyet'}]}")
        cho(t, 200)
        co_trong(man_chu(t, 'kho'), 'Có 1 tài liệu khớp. Bấm Lấy ở tài liệu bạn cần.', 'HD_A.docx', 'Hợp đồng, HopDong, 12/11, 20 KB, cần người điều hành duyệt')
        t.tinh("window.__gia['/api/tra']={}")
        bam(t, 'Lấy', '[data-man="kho"]')
        kiem(goi(t, '/api/xin')[-1]['b'] == {'chon': 3}, 'W-109: %r' % goi(t, '/api/xin'))
        t.tinh("window.__gia['/api/tra']={tt:'da-giao',file:'Tai-lieu-nhan/HD_A.docx'}")
        cho(t, 200)
        kiem(chu(t, 'kho-tt') == 'Đã lấy về: HD_A.docx', 'W-108: %r' % chu(t, 'kho-tt'))
        bam(t, 'Mở file', '[data-man="kho"]')
        kiem(goi(t, '/api/mo')[-1]['b'] == {'ten': 'HD_A.docx'}, 'W-108: Mở file')
        t.tinh("window.__gia['/api/tra']={tt:'tu-choi',loi:'Bàn này không được xem tài liệu đó.'}")
        t.tinh(go % json.dumps('bảng lương'))
        cho(t, 200)
        kiem(chu(t, 'kho-tt') == 'Bàn này không được xem tài liệu đó.', 'W-110: %r' % chu(t, 'kho-tt'))
        t.tinh("window.__gia['/api/tra']={};BV.ui.nhip.khoHet=0")
        t.tinh(go % json.dumps('hoá đơn'))
        cho(t, 250)
        kiem((chu(t, 'kho-tt') or '').startswith('Máy chủ chưa trả lời. Phiếu vẫn nằm trong hộp thư'), 'W-107: %r' % chu(t, 'kho-tt'))
        t.tinh("window.__gia['/api/xin']={loi:'Không ghi được phiếu xin: đĩa đầy'}")
        t.tinh(go % json.dumps('hoá đơn'))
        cho(t, 150)
        kiem(chu(t, 'kho-tt') == 'Không ghi được phiếu xin: đĩa đầy', 'W-111: %r' % chu(t, 'kho-tt'))
    finally:
        bo(t)


def test_W_112_W_115_W_243_tai_lieu_da_lay(t):
    nha = giao_dien.S['thu_muc']
    p = os.path.join(nha, 'Tai-lieu-nhan', 'cai-dat.exe')
    try:
        viet(p, 'MZ')
        tai(t)
        t.man('kho')
        m = man_chu(t, 'kho')
        co_trong(m, 'Đã lấy về (3)', 'Bien-ban-giao-hang-0457.pdf', 'Hop-dong-mua-ban-Nguyen-Van-A.docx', 'Mở thư mục Tài liệu nhận')
        kiem('Tai-lieu-nhan' not in m, 'FR-022: không hiện tên thư mục kỹ thuật')
        bam(t, 'Mở cai-dat.exe', '[data-man="kho"]')
        cho(t, 150)
        kiem('là chương trình hay kịch bản chạy được' in bao(t) and 'không mở nó' in bao(t), 'W-114: tệp chạy được thì không mở: %r' % bao(t))
        dat(t, "", "{'/api/mo':{loi:'Không mở được. Thư mục: C:\\\\Users\\\\lan\\\\Tai-lieu-nhan'}}")
        bam(t, 'Mở thư mục Tài liệu nhận', '[data-man="kho"]')
        kiem(goi(t, '/api/mo')[-1]['b'] == {}, 'W-113: %r' % goi(t))
        kiem(bao(t) == 'Không mở được.', 'W-115: không hiện đường dẫn máy: %r' % bao(t))
        dat(t, "t.nhan=[];t.so_nhan=0")
        co_trong(man_chu(t, 'kho'), 'Đã lấy về (0)', 'Chưa lấy file nào về máy này.')
    finally:
        bo(t)
        if os.path.exists(p):
            os.remove(p)
        tai(t)


# ---------------- M10 Gửi file ----------------
THA = """BV.gui.tha([{f:new File(['abc'],'Phieu can 0459.pdf'),duong:''},{f:new File([],'rong.pdf'),duong:''},{f:new File(['x'],'Bao gia.gdoc'),duong:''},
  {f:new File(['x'],'Loi tat.lnk'),duong:''},{f:{name:'phim.mp4',size:300*1048576+1},duong:''}])"""


def test_W_116_W_120_W_235_W_239_tha_file(t):
    try:
        dat(t, "t.lo_drive=null", "{'/api/gui':function(){return new Promise(function(r){setTimeout(function(){r({ok:true})},300)})}}")
        t.man('gui')
        m = man_chu(t, 'gui')
        co_trong(m, 'Gửi file lên máy chủ', 'Dùng cho file nằm trên máy này, ngoài Drive công ty.', 'Thả file hoặc thư mục vào đây',
                 'hoặc bấm để chọn file. Mỗi file tối đa 300 MB.')
        kiem(t.tinh("(function(i){return !!i&&i.multiple})(document.querySelector('[data-man=\"gui\"] input[type=\"file\"]'))"), 'W-117: chọn nhiều file')
        bam_o = t.tinh("""(function(){var l=document.querySelector('[data-o="tha"]'),i=l.querySelector('input[type="file"]'),n=0,c=i.click;i.click=function(){n++};
          l.focus();l.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}));l.dispatchEvent(new KeyboardEvent('keydown',{key:' ',bubbles:true}));
          i.click=c;return {n:n,tieu:document.activeElement===l}})()""")
        kiem(bam_o == {'n': 2, 'tieu': True}, 'W-235: Enter, Space ở ô thả mở hộp chọn file: %r' % bam_o)
        t.tinh(THA)
        cho(t, 80)
        kiem('Đang gửi 0/1 file…' in (chu_o(t, '[data-o="gui-tien"]') or ''), 'W-118: %r' % chu_o(t, '[data-o="gui-tien"]'))
        cho(t, 450)
        loi = chu_o(t, '[data-o="gui-tien"]') or ''
        co_trong(loi, 'Không gửi được (4)', 'rong.pdf', 'File rỗng (0 byte), không có gì để gửi.', 'Bao gia.gdoc', 'Lối tắt Google Docs, không có nội dung.',
                 'Loi tat.lnk', 'Đây là lối tắt, không phải tài liệu.', 'phim.mp4', 'File lớn hơn 300 MB.')
        kiem(bao(t) == 'Đã gửi 1 file. Máy chủ nhận đủ thì cạnh file ghi “máy chủ đã nhận”. 4 file không gửi được, lý do ghi ở từng mục.', 'W-120: %r' % bao(t))
        g = goi(t, '/api/gui')
        kiem(len(g) == 1 and g[0]['h'].get('X-Ten') == 'Phieu%20can%200459.pdf' and g[0]['h'].get('X-Tram') == '1', 'W-117: chỉ gửi file hợp lệ: %r' % g)
    finally:
        bo(t)


def test_W_341_ten_file_tam(t):
    cau = 'Tên file giống file tạm của Bàn Việc. Đổi tên file rồi gửi lại.'      # lời của luu_gui (tram/giao_dien.py) khi tên khớp ghi_an_toan.MAU_TAM
    try:
        dat(t, "t.lo_drive=null", "{'/api/gui':{loi:'%s'}}" % cau)
        t.man('gui')
        t.tinh("BV.gui.tha([{f:new File(['abc'],'Phieu.pdf.123.tram'),duong:''}])")
        cho(t, 150)
        loi = chu_o(t, '[data-o="gui-tien"]') or ''
        co_trong(loi, 'Phieu.pdf.123.tram', cau)
        kiem(bao(t) == cau, 'W-341: một file không gửi được thì dòng báo là lời của máy: %r' % bao(t))
    finally:
        bo(t)


def _gui_lon(t, cau):
    try:
        t.man('gui')
        t.tinh(NAP)
        t.tinh("window.__gia={'/api/gui':{ok:true}};window.__goi=[];BV.gui.tha([{f:{name:'phim.mp4',size:300*1048576+1},duong:''}])")
        cho(t, 150)
        loi = chu_o(t, '[data-o="gui-tien"]') or ''
        kiem(cau in loi, 'YT3-01: lời file quá 300 MB phải là "%s": %r' % (cau, loi))
        kiem(not goi(t, '/api/gui'), 'file quá 300 MB không gửi lên')
    finally:
        bo(t)


def test_YT3_01_qua_300mb_da_len_drive(t):
    _gui_lon(t, 'File lớn hơn 300 MB. Lưu thẳng file vào thư mục đồng bộ với máy chủ, máy tự đưa về máy chủ.')


def test_YT3_01_qua_300mb_chua_chuyen(t):
    _gui_lon(t, 'File lớn hơn 300 MB. Lưu thẳng file vào thư mục làm việc, máy tự đưa về máy chủ.')


def test_W_121_W_126_W_130_W_282_W_284_thu_muc_gui(t):
    try:
        dat(t, "HG.giu='hơn 200 file';t.hop_gui=HG", "{'/api/hop-gui':{ok:true,so:2}}")
        t.man('gui')
        m = man_chu(t, 'gui')
        co_trong(m, 'Thư mục Gửi lên máy chủ: 2 file chờ gửi.', 'Tự gửi lúc 16:30 (máy tắt lúc đó thì gửi khi mở lại).', 'Lần gửi gần nhất: 3 file',
                 'Không tự gửi lượt này vì hơn 200 file.', 'PhieuCan_PC0458.pdf', '210 KB, chờ gửi', 'Gửi ngay', 'Mở thư mục', 'Tự gửi lúc 16:30')
        bam(t, 'Gửi ngay', '[data-man="gui"]')
        kiem('Lượt này có hơn 200 file. Chắc là gửi hết lên máy chủ?' in hop(t), 'W-124: lượt bất thường thì hỏi lại')
        kiem(goi(t, '/api/hop-gui')[-1]['b'] == {'lam': 'gui'} and bao(t) == 'Đã gửi 2 file. File lên máy chủ trong ít phút.', 'W-124: %r' % bao(t))
        t.tinh("window.__gia['/api/hop-gui']={ok:true,so:0}")
        bam(t, 'Gửi ngay', '[data-man="gui"]')
        hop(t, co=False)
        kiem(len(goi(t, '/api/hop-gui')) == 1, 'W-124: bấm Không thì không gửi')
        dat(t, "t.hop_gui=HG", "{'/api/hop-gui':{ok:true,so:0}}")
        bam(t, 'Gửi ngay', '[data-man="gui"]')
        kiem(bao(t) == 'Không có file nào để gửi.', 'W-124: %r' % bao(t))
        bam(t, 'Mở thư mục', '[data-man="gui"]')
        kiem(goi(t, '/api/hop-gui')[-1]['b'] == {'lam': 'mo'}, 'W-125')
        t.tinh("document.querySelector('[data-man=\"gui\"] input[type=\"checkbox\"]').click()")
        cho(t)
        kiem(goi(t, '/api/hop-gui')[-1]['b'] == {'lam': 'tu_gui', 'bat': False}, 'W-126: %r' % goi(t))
        kiem(bao(t) == 'Đã tắt tự gửi. File chỉ lên máy chủ khi bạn bấm Gửi ngay.', 'W-284: %r' % bao(t))
        dat(t, "HG.cho=[];HG.so_cho=0;HG.luc=0;t.hop_gui=HG")
        co_trong(man_chu(t, 'gui'), 'Thư mục Gửi lên máy chủ: không có file nào chờ gửi.', 'Bàn Việc chưa tự gửi lần nào.')
        kiem(t.tinh("[].find.call(document.querySelectorAll('[data-man=\"gui\"] button'),function(b){return b.textContent.trim()==='Gửi ngay'}).disabled"),
             'W-124: không có file chờ thì Gửi ngay khoá')
        bo(t)
        t.man('gui')
        kiem('Thư mục Gửi lên máy chủ:' not in man_chu(t, 'gui'), 'bàn không có thư mục Gửi lên máy chủ thì không có mục đó')
        t.tinh("BV.post('/api/hop-gui',{lam:'mo'})")
        cho(t, 150)
        kiem(bao(t) == 'Hệ thống không tự lấy file của bạn. Bấm Mở Drive rồi tự đưa file lên thư mục Drive của bạn.', 'W-130: %r' % bao(t))   # B43: Bàn Việc không còn đường gửi file
    finally:
        bo(t)


def test_W_127_W_129_W_285_da_gui(t):
    try:
        da = ("HG.da_gui=[{ten:'a.pdf',luc:N-600,tt:'cho-nhan'},{ten:'b.pdf',luc:N-700,tt:'da-nhan'},{ten:'c.pdf',luc:N-800,tt:'khac'},"
              "{ten:'d.pdf',luc:N-900,tt:'dang-rut'},{ten:'e.pdf',luc:N-950,tt:'cho-thu-hoi'},{ten:'f.pdf',luc:N-D,tt:'da-rut',xong:N-60},"
              "{ten:'g.pdf',luc:N-D,tt:'cho-nhan',loi:'Máy chủ không rút lại được file này.'}];t.hop_gui=HG")
        dat(t, da, "{'/api/hop-gui':{ok:true}}")
        t.man('gui')
        m = chu_o(t, '[data-o="da-gui"]') or ''
        co_trong(m, 'Đã gửi gần đây (7)', 'đang chờ máy chủ nhận', 'máy chủ đã nhận', 'máy chủ đang giữ một bản khác bản này', 'đang rút lại, chờ máy chủ xác nhận',
                 'đang rút lại: file tới là máy chủ thu hồi ngay', 'Đã rút lại', 'File của bạn ở thư mục _Đã rút lại',
                 'Chưa rút lại được: Máy chủ không rút lại được file này.', 'Đang rút lại…')
        n = t.tinh("document.querySelectorAll('[data-o=\"da-gui\"] [data-lam=\"hg-rut\"]').length")
        kiem(n == 4, 'W-127: Rút lại chỉ ở file chưa rút (a, b, c, g): %r' % n)
        bam(t, 'Rút lại', '[data-o="da-gui"]')
        kiem('Rút lại “a.pdf”? Máy chủ sẽ thu hồi bản của lần gửi này.' in hop(t, co=False), 'W-128: hỏi lại trước khi rút')
        kiem(not goi(t, '/api/hop-gui'), 'W-128: Không thì không rút')
        bam(t, 'Rút lại', '[data-o="da-gui"]')
        hop(t)
        kiem(goi(t, '/api/hop-gui')[-1]['b'] == {'lam': 'rut', 'ten': 'a.pdf'}, 'W-128: %r' % goi(t))
        kiem(bao(t) == 'Đã gửi yêu cầu rút lại. File của bạn chỉ cất đi khi máy chủ xác nhận đã thu hồi.', 'W-128: %r' % bao(t))
        t.tinh("window.__gia['/api/hop-gui']={loi:'Không thấy file này trong Gửi lên máy chủ nữa.'}")
        bam(t, 'Rút lại', '[data-o="da-gui"]')
        hop(t)
        kiem(bao(t) == 'Không thấy file này trong Gửi lên máy chủ nữa.', 'W-129: lỗi rút lên dòng báo: %r' % bao(t))
        dat(t, "t.hop_gui=null;t.gui=[{ten:'x.pdf',kb:2,luc:N-60}]")
        m = chu_o(t, '[data-o="da-gui"]') or ''
        co_trong(m, 'Đã gửi gần đây (1)', 'x.pdf')
        kiem(not t.tinh("document.querySelectorAll('[data-o=\"da-gui\"] [data-lam=\"hg-rut\"]').length"), 'không có thư mục Gửi lên máy chủ thì không rút')
        dat(t, "t.hop_gui=null;t.gui=[]")
        co_trong(chu_o(t, '[data-o="da-gui"]') or '', 'Chưa gửi file nào từ máy này.')
    finally:
        bo(t)


def test_H_059_H_061_gui_toi(t):
    """Mục Gửi tới của Explorer (H-059) và Explorer mở thư mục (H-061) do Windows vẽ, giữ nguyên (FR-031): Bàn Việc vẫn đặt mục Gửi tới."""
    import hop_gui
    import khoi_dong
    kiem(callable(getattr(hop_gui.HopGui, 'menu_gui_toi', None)) and callable(getattr(khoi_dong, 'gui_len_tu_menu', None)), 'H-059: mất mục Gửi tới')
    return 'Gửi lên máy chủ'


# ---------------- M11 File đã xoá ----------------
def test_W_131_W_138_W_248_W_251_lay_lai(t):
    try:
        dat(t, "t.lay_lai=LL;t.lo_drive=null", "{'/api/lay-lai':{ok:true}}")
        t.man('xoa')
        m = man_chu(t, 'xoa')
        co_trong(m, 'File đã xoá', 'File bạn xoá trong thư mục làm việc mà máy chủ còn giữ bản.', 'bàn này mất 12 file một lúc.',
                 'Không cố ý xoá thì lấy lại cả loạt một lần.', 'Lấy lại cả loạt', 'Vừa lấy lại', 'c.docx', 'Đã về ở thư mục làm việc',
                 'Còn lấy lại được (5)', 'a.docx', 'Xoá 5 phút trước, ở thư mục làm việc', 'b.xlsx', 'trong Hop-dong', 'Máy chủ không có bản đó của file này.',
                 'Thử lại', 'Còn 3 file nữa chưa bày ra. Lấy lại tất cả thì lấy cả những file đó.', 'Lấy lại tất cả')
        bam(t, 'Lấy lại cả loạt', '[data-man="xoa"]')
        kiem(goi(t, '/api/lay-lai')[-1]['b'] == {'loat': 'b1'} and bao(t) == 'Đã xin máy chủ lấy lại cả loạt.', 'W-132: %r' % bao(t))
        cb = "(function(){var b=[].find.call(document.querySelectorAll('[data-man=\"xoa\"] button'),function(b){return b.textContent.trim()==='Chọn bản'});return b&&b.getAttribute('aria-expanded')})()"
        kiem(t.tinh(cb) == 'false', 'W-135, W-250: Chọn bản có aria-expanded')
        bam(t, 'Chọn bản', '[data-man="xoa"]')
        kiem(t.tinh(cb) == 'true', 'W-135: Chọn bản mở danh sách bản')
        co_trong(man_chu(t, 'xoa'), 'Máy chủ còn giữ các bản này, chọn bản muốn lấy:', '(lúc xoá)')
        t.tinh(
            "[].find.call(document.querySelectorAll('[data-lam=\"ll-ban\"]'),function(b){return /lúc xoá/.test(b.textContent)}).click()")
        cho(t)
        b = goi(t, '/api/lay-lai')[-1]['b']
        kiem(b.get('bao') == 'b1c' and b.get('duong') == 'Hop-dong/a.docx' and isinstance(b.get('ban'), (int, float)), 'W-135: %r' % b)
        bam(t, 'Lấy lại', '[data-man="xoa"]')
        kiem(goi(t, '/api/lay-lai')[-1]['b'] == {'bao': 'b1', 'duong': 'Hop-dong/a.docx'}, 'W-134: %r' % goi(t, '/api/lay-lai'))
        kiem(bao(t) == 'Đã xin máy chủ lấy lại file.', 'W-134: %r' % bao(t))
        bam(t, 'Thử lại', '[data-man="xoa"]')
        kiem(goi(t, '/api/lay-lai')[-1]['b'] == {'bao': 'b2', 'duong': 'b.xlsx', 'may': True}, 'W-134: bản tạm trên máy: %r' % goi(t, '/api/lay-lai'))
        bam(t, 'Lấy lại tất cả', '[data-man="xoa"]')
        kiem('Lấy lại tất cả file đã xoá?' in hop(t), 'W-137: hỏi lại')
        kiem(goi(t, '/api/lay-lai')[-1]['b'] == {'tat_ca': True} and bao(t) == 'Đã xin máy chủ lấy lại tất cả.', 'W-137: %r' % bao(t))
        t.tinh("window.__gia['/api/lay-lai']={loi:'Không lấy lại được.'}")
        bam(t, 'Lấy lại', '[data-man="xoa"]')
        kiem(bao(t) == 'Không lấy lại được.', 'W-138: %r' % bao(t))
        dat(t, "LL.ds[0].tt='dang';t.lay_lai=LL")
        co_trong(man_chu(t, 'xoa'), 'Đang lấy lại…')
        dat(t, "t.lay_lai={ds:[],so:0,hom_nay:0,loat:[],vua:[]}")
        m = man_chu(t, 'xoa')
        co_trong(m, 'Không có file nào đã xoá mà máy chủ còn giữ.')
        kiem('Lấy lại tất cả' not in m, 'W-137: dưới 2 file thì không có Lấy lại tất cả')
    finally:
        bo(t)


def _xoa_noi(t, drive):
    try:
        dat(t, "t.lay_lai=LL")
        t.man('xoa')
        m = man_chu(t, 'xoa')
        if drive:
            co_trong(m, 'File bạn xoá trong thư mục đồng bộ với máy chủ', 'File xoá trên Google Drive: mở Thùng rác của Google Drive', 'Đã về ở thư mục đồng bộ',
                     'ở thư mục đồng bộ')
            kiem('thư mục làm việc' not in m, 'YT3-02: bàn đã lên Drive không gọi "thư mục làm việc"')
        else:
            co_trong(m, 'File bạn xoá trong thư mục làm việc', 'Đã về ở thư mục làm việc')
            kiem('Thùng rác của Google Drive' not in m and 'thư mục đồng bộ' not in m, 'YT3-02: bàn chưa chuyển giữ lời cũ')
    finally:
        bo(t)


def test_YT3_02_da_len_drive(t):
    _xoa_noi(t, True)


def test_YT3_02_chua_chuyen(t):
    _xoa_noi(t, False)


def test_W_224_W_227_vua_xoa(t):
    try:
        t.tinh("try{Object.keys(localStorage).forEach(function(k){if(k.indexOf('bls-xoa-')===0)localStorage.removeItem(k)})}catch(e){}")
        dat(t, "LL.ds=[LL.ds[0]];LL.so=1;LL.loat=[];LL.vua=[];t.lay_lai=LL", "{'/api/lay-lai':{ok:true}}")
        t.man('xoa')
        d = chu_o(t, '[data-o="vua-xoa"]') or ''
        co_trong(d, 'Bạn vừa xoá “a.docx”. Xoá nhầm thì bấm Lấy lại.', 'Lấy lại', 'Xem file đã xoá', 'Ẩn')
        bam(t, 'Lấy lại', '[data-o="vua-xoa"]')
        kiem(goi(t, '/api/lay-lai')[-1]['b'] == {'bao': 'b1', 'duong': 'Hop-dong/a.docx'}, 'W-224: %r' % goi(t))
        dat(t, "LL.ds[1].luc=N-120;LL.ds[1].tt='';t.lay_lai=LL", "{'/api/lay-lai':{ok:true}}")
        d = chu_o(t, '[data-o="vua-xoa"]') or ''
        co_trong(d, 'Bạn vừa xoá 2 file. Xoá nhầm thì bấm Lấy lại cả 2 file.', 'Lấy lại cả 2 file')
        bam(t, 'Lấy lại cả 2 file', '[data-o="vua-xoa"]')
        cho(t, 150)
        kiem([x['b'] for x in goi(t, '/api/lay-lai')] == [{'bao': 'b1', 'duong': 'Hop-dong/a.docx'}, {'bao': 'b2', 'duong': 'b.xlsx', 'may': True}],
             'W-224: lấy lại cả hai file: %r' % goi(t))
        kiem(bao(t) == 'Đã xin lấy lại 2 file. File về đúng chỗ cũ sau ít giây.', 'W-224, W-251: %r' % bao(t))
        bam(t, 'Xem file đã xoá', '[data-o="vua-xoa"]')
        kiem(t.tinh("document.activeElement&&document.activeElement.textContent.indexOf('Còn lấy lại được')===0"), 'W-226: tới mục File đã xoá')
        bam(t, 'Ẩn', '[data-o="vua-xoa"]')
        kiem(not hien(t, '[data-o="vua-xoa"]'), 'W-227: Ẩn')
        tai(t)
        dat(t, "LL.ds[1].luc=N-120;LL.ds[1].tt='';t.lay_lai=LL")
        kiem(not hien(t, '[data-o="vua-xoa"]'), 'W-227: đã ẩn thì nhớ trong trình duyệt')
        dat(t, "LL.ds.forEach(function(x){x.luc=N-5*3600});LL.hom_nay=3;t.lay_lai=LL;t.nhac_viec='00:00'")
        co_trong(chu_o(t, '[data-o="nhac-chieu"]') or '', 'Hôm nay bạn đã xoá 3 file. Xoá nhầm file nào thì lấy lại trước khi nghỉ.')
    finally:
        t.tinh("try{Object.keys(localStorage).forEach(function(k){if(k.indexOf('bls-xoa-')===0)localStorage.removeItem(k)})}catch(e){}")
        bo(t)


# ---------------- M12 ô tìm ----------------
def test_W_174_W_177_o_tim(t):
    try:
        nhanh(t)
        dat(t, "t.ho_so=HO;HO.le.push({ma:'f7',ten:'<img src=x onerror=window.__xss=1>khach.pdf',o:'lam',tu:N})",
            "{'/api/xin':{ok:true,ma:'X2'},'/api/tra':{},'/api/ho-so':{ok:true,ma:'T2'}}")
        t.man('hom-nay')
        o = t.tinh("""(function(i){return i&&{ten:i.getAttribute('aria-label'),ph:i.placeholder,mo:i.getAttribute('aria-expanded'),ac:i.getAttribute('aria-autocomplete'),
          ds:!!document.getElementById(i.getAttribute('aria-controls')),dau:!!i.closest('header')}})(document.querySelector('[role="combobox"]'))""")
        kiem(o == {'ten': 'Tìm tài liệu và hồ sơ của tôi', 'ph': 'Gõ tên tài liệu hoặc mã hồ sơ…', 'mo': 'false', 'ac': 'list', 'ds': True, 'dau': True}, 'W-174: %r' % o)
        kiem(t.tinh("!![].find.call(document.querySelectorAll('header button'),function(b){return b.textContent.trim()==='Tìm kiếm'})"), 'W-174: nút Tìm kiếm')
        go = "(function(i){i.focus();i.value=%s;i.dispatchEvent(new Event('input',{bubbles:true}))})(document.querySelector('[role=\"combobox\"]'))"
        t.tinh(go % json.dumps('khach'))
        cho(t)
        ds = t.tinh("[].map.call(document.querySelectorAll('[role=\"listbox\"] [role=\"option\"]'),function(o){return o.textContent.replace(/\\s+/g,' ').trim()})")
        kiem(t.tinh("document.querySelector('[role=\"combobox\"]').getAttribute('aria-expanded')") == 'true', 'W-175: gõ thì mở bảng kết quả')
        kiem(len(ds) <= 8 and ds[-1].startswith('Tìm “khach” trong kho công ty'), 'W-175, W-176: tối đa 7 dòng và dòng cuối tìm kho: %r' % ds)
        noi = ' | '.join(ds)
        co_trong(noi, 'HS-0001', 'Hồ sơ', 'kệ đã duyệt từ', 'Chưa vào hồ sơ nào. Bấm để mở trên Drive', 'Kệ đã duyệt, từ', 'Bấm để lấy về máy',
                 'Máy chủ tìm trong những tài liệu bàn của bạn được xem')
        kiem(not t.tinh("!!document.querySelector('[role=\"listbox\"] img')||!!window.__xss"), 'F8: tên file dựng bằng textContent, không thành mã HTML')
        t.phim('ArrowDown')
        a = t.tinh("""(function(i){var id=i.getAttribute('aria-activedescendant'),o=id&&document.getElementById(id);
          return o&&{chon:o.getAttribute('aria-selected'),chu:o.textContent,tieu:document.activeElement===i}})(document.querySelector('[role="combobox"]'))""")
        kiem(a and a['chon'] == 'true' and 'HS-0001' in a['chu'] and a['tieu'], 'W-175: mũi tên xuống chọn dòng đầu, tiêu điểm vẫn ở ô: %r' % a)
        t.phim('Enter')
        cho(t)
        kiem(t.tinh("location.hash") == '#man=ho-so' and chu(t, 'ten-man') == 'Hợp đồng khách A', 'W-175: Enter mở hồ sơ')
        kiem(t.tinh("document.querySelector('[role=\"combobox\"]').getAttribute('aria-expanded')") == 'false', 'chọn xong thì đóng bảng')
        t.tinh(go % json.dumps('zzz'))
        cho(t)
        ds = t.tinh("[].map.call(document.querySelectorAll('[role=\"listbox\"] [role=\"option\"]'),function(o){return o.textContent.replace(/\\s+/g,' ').trim()})")
        co_trong(chu_o(t, '[role="listbox"]') or '', 'Không thấy trong hồ sơ, file của bạn và kệ đã duyệt.')
        kiem(len(ds) == 1, 'không thấy thì chỉ còn dòng tìm kho: %r' % ds)
        t.tinh("document.querySelector('main.giua').dispatchEvent(new MouseEvent('click',{bubbles:true}))")
        cho(t)
        kiem(t.tinh("document.querySelector('[role=\"combobox\"]').getAttribute('aria-expanded')") == 'false', 'W-177: bấm ra ngoài thì đóng bảng')
        t.tinh(go % json.dumps('hợp đồng'))
        cho(t)
        t.tinh("[].find.call(document.querySelectorAll('[role=\"option\"]'),function(o){return /trong kho công ty/.test(o.textContent)}).click()")
        cho(t, 150)
        kiem(t.tinh("location.hash") == '#man=kho', 'W-176: dòng tìm kho mở màn Kho')
        kiem(goi(t, '/api/xin') and goi(t, '/api/xin')[-1]['b'] == {'hoi': 'hợp đồng'}, 'W-176: tìm ngay trong kho: %r' % goi(t))
        kiem(t.tinh("document.querySelector('[data-man=\"kho\"] input').value") == 'hợp đồng', 'W-176: ô Kho mang chữ đã gõ')
        # dừng vòng hỏi Kho của ca này: còn sống thì lời hỏi /api/tra của nó lọt vào sổ gọi của ca sau
        t.tinh("window.__gia['/api/tra']={tt:'tu-choi',loi:'Ca ô tìm xong.'}")
        han = time.time() + 5
        while chu(t, 'kho-tt') != 'Ca ô tìm xong.' and time.time() < han:
            cho(t, 50)
        kiem(chu(t, 'kho-tt') == 'Ca ô tìm xong.', 'vòng hỏi Kho của ca ô tìm chưa dừng: %r' % chu(t, 'kho-tt'))
    finally:
        bo(t)


def test_W_193_khong_bang_lenh(t):
    t.man('hom-nay')
    t.tinh("document.querySelector('main.giua').focus&&document.activeElement.blur&&document.activeElement.blur()")
    for k in ("{key:'k',ctrlKey:true}", "{key:'/'}"):
        t.tinh("document.dispatchEvent(new KeyboardEvent('keydown',Object.assign(%s,{bubbles:true,cancelable:true})))" % k)
    cho(t)
    kiem(not t.tinh("!!document.querySelector('#pal,[data-o=\"bang-lenh\"],dialog[open]')"), 'W-193: Ctrl K và phím / không mở bảng lệnh')
    kiem('Tìm và ra lệnh' not in (t.tinh("document.body.innerText") or ''), 'W-193: không có nút Tìm và ra lệnh')


def _mot_lan(ham, bo, _boc={}):
    """Như khung.mot_lan (chỉ chạy một lần mỗi lần mở trình duyệt, giữ phần B24 dưới 240 giây), nhưng theo cặp (hàm, bộ dữ liệu): một hàm
    đăng ký cho hai bộ (YT3-01, YT3-02) vẫn chạy ở cả hai bộ."""
    if (ham, bo) not in _boc:
        def ca(t):
            return ham(t)
        ca.__name__, ca.__doc__ = ham.__name__, ham.__doc__
        _boc[ham, bo] = K.mot_lan(ca)
    return _boc[ham, bo]


if hasattr(K, 'dang_ky_ca'):
    _DM, _DR, _CC = 'du-man', 'da-len-drive', 'chua-chuyen'
    for _ma, _ham, _bo in (
            ('W-049..W-050', test_W_049_W_050_W_229_W_230_chao, _DM), ('W-229..W-230', test_W_049_W_050_W_229_W_230_chao, _DM),
            ('W-051..W-052', test_W_051_W_052_can_ban_lam, _DM), ('W-051..W-052', test_W_051_W_052_tu_bon_nut, _DM),
            ('W-065..W-067', test_W_065_W_067_hom_nay_trong, _DM), ('W-067..W-071', test_W_067_W_071_can_lam_phu, _DM),
            ('W-232', test_W_232_ba_con_so, _DM), ('W-232', test_W_232_cho_gui_hom_nay, _DM), ('W-234', test_W_234_ba_viec, _DM),
            ('W-237', test_W_237_giay_bay, _DM),
            ('W-072..W-078', test_W_072_W_078_danh_sach_ho_so, _DM), ('W-079..W-082', test_W_079_W_082_dau_ho_so, _DM),
            ('W-083..W-087', test_W_083_W_087_file_trong_ho_so, _DM), ('W-347', test_W_347_ket_qua_duyet, _DM), ('W-088..W-090', test_W_088_W_090_ban_da_duyet, _DM),
            ('W-091..W-094', test_W_091_W_094_gan_file, _DM), ('W-095..W-097', test_W_095_W_097_doi_goi_y, _DM),
            ('W-098..W-102', test_W_098_W_102_de_file, _DR), ('W-102', test_W_102_dong_cuoi_khong_bi_che, _DM),
            ('W-013', test_W_013_W_103_W_111_W_240_W_242_tim_kho, _DM), ('W-103..W-111', test_W_013_W_103_W_111_W_240_W_242_tim_kho, _DM),
            ('W-240..W-242', test_W_013_W_103_W_111_W_240_W_242_tim_kho, _DM),
            ('W-112..W-115', test_W_112_W_115_W_243_tai_lieu_da_lay, _DM), ('W-243', test_W_112_W_115_W_243_tai_lieu_da_lay, _DM),
            ('W-116..W-120', test_W_116_W_120_W_235_W_239_tha_file, _DM), ('W-235..W-236', test_W_116_W_120_W_235_W_239_tha_file, _DM),
            ('W-238..W-239', test_W_116_W_120_W_235_W_239_tha_file, _DM), ('W-341', test_W_341_ten_file_tam, _DM),
            ('YT3-01', test_YT3_01_qua_300mb_da_len_drive, _DR), ('YT3-01', test_YT3_01_qua_300mb_chua_chuyen, _CC),
            ('YT3-01', test_YT3_01_qua_300mb_chua_chuyen, _DM),
            ('W-121..W-126', test_W_121_W_126_W_130_W_282_W_284_thu_muc_gui, _DM), ('W-130', test_W_121_W_126_W_130_W_282_W_284_thu_muc_gui, _DM),
            ('W-282..W-284', test_W_121_W_126_W_130_W_282_W_284_thu_muc_gui, _DM),
            ('W-127..W-129', test_W_127_W_129_W_285_da_gui, _DM), ('W-285', test_W_127_W_129_W_285_da_gui, _DM),
            ('H-059', test_H_059_H_061_gui_toi, _DM), ('H-061', test_H_059_H_061_gui_toi, _DM),
            ('W-131..W-138', test_W_131_W_138_W_248_W_251_lay_lai, _DM), ('W-248..W-251', test_W_131_W_138_W_248_W_251_lay_lai, _DM),
            ('YT3-02', test_YT3_02_da_len_drive, _DR), ('YT3-02', test_YT3_02_chua_chuyen, _CC), ('YT3-02', test_YT3_02_chua_chuyen, _DM),
            ('W-224..W-227', test_W_224_W_227_vua_xoa, _DM),
            ('W-174..W-177', test_W_174_W_177_o_tim, _DM), ('W-193', test_W_193_khong_bang_lenh, _DM)):
        K.dang_ky_ca(_ma, _mot_lan(_ham, _bo), _bo, K.CHE_DO)

MAN_PR = {'M06', 'M07', 'M08', 'M09', 'M10', 'M11', 'M12'}


class B24ManHangNgay(unittest.TestCase):

    def test_moi_dong_cua_pr_co_ca(self):
        from test_b24_khong_lui import doc_bang_ke, thieu_che_do
        dong = [d for d in doc_bang_ke() if d['pr'] == 'B24-3' and d['man'] in MAN_PR]
        self.assertGreater(len(dong), 100)
        thieu = [d['id'] for d in dong if not K.ca_cua(d['id'])]
        self.assertEqual(thieu, [], 'dòng M06 đến M12 của PR B24-3 chưa có ca')
        self.assertEqual(thieu_che_do(dong, K.ca_cua), [], 'mỗi dòng W có ca ở chế độ không WebGL và giảm chuyển động')
        # cột ca của bảng kê là bằng chứng của từng dòng: phải là một ca khung thật sự chạy cho dòng đó (review B24-3 PHẢI SỬA 4)
        sai = [(d['id'], d['ca']) for d in dong if d['ca'] not in {c['ham'].__name__ for c in K.ca_cua(d['id'])}]
        self.assertEqual(sai, [], 'cột ca của bang-ke.tsv không phải ca khung chạy cho dòng đó')
        for i in ('YT3-01', 'YT3-02'):
            self.assertEqual({c['bo'] for c in K.ca_cua(i)}, set(K.BO), '%s chạy trên ba ca dữ liệu (đã lên Drive, chưa chuyển, kế toán)' % i)

    def test_gui_toi_giu_nguyen(self):
        self.assertEqual(test_H_059_H_061_gui_toi(None), 'Gửi lên máy chủ')

    @unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
    def test_rut_lai_thay_ngay_1366x690_khi_mat_mang(self):
        """design-decision mục 8 dòng 14: ở cửa sổ thật 1366x690, máy chủ mất kết nối, nút Rút lại của thẻ Chờ gửi ở Hôm nay thấy ngay, không phải cuộn."""
        self.assertTrue(K.trinh_duyet(), 'CI thiếu Chrome hay Edge: bài trình duyệt B24 HỎNG, chỉ bỏ qua khi KIEM_GIAO_DIEN=0')
        url = K.ban_viec_thu(self, bo='du-man')
        cu = giao_dien.S.get('noi')
        giao_dien.S['noi'] = {'tt': 'mat', 'lien_lac': time.time() - 600}
        self.addCleanup(lambda: giao_dien.S.pop('noi', None) if cu is None else giao_dien.S.__setitem__('noi', cu))
        td = K.TrinhDuyet('thuong', '1366x690')
        self.addCleanup(td.dong)
        td.den(url + '#man=hom-nay')
        td.tinh(CHO % 300)
        dat(td, "t.hop_gui=HG;t.ho_so=HO;t.tac_nhan=[{ten:'claude-1',viec:'Soạn báo giá'}]")
        td.tinh(CHO % 150)
        self.assertEqual(chu(td, 'may-chu'), 'Máy chủ: mất kết nối')
        nut = "[data-o=\"cho-gui\"] [data-lam=\"hg-rut\"]"
        r = td.tinh("(function(e){var b=e&&e.getBoundingClientRect();return b&&{tren:b.top,duoi:b.bottom,cao:innerHeight}})(document.querySelector(%s))" % json.dumps(nut))
        self.assertTrue(thay(td, nut), 'Rút lại phải thấy ngay ở 1366x690 khi mất mạng: %r' % r)
        self.assertEqual(td.loi, [], 'lỗi JavaScript')
