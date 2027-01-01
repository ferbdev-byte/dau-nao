# -*- coding: utf-8 -*-
"""B265b: màn Trợ lý Zalo của Bàn Việc cho người điều hành (van-phong/src/ban-viec/man/tro-ly-zalo.js). Bài này kiểm màn; số liệu thật đi từ
máy chủ tới bàn thì ở tests/test_b265b_tro_ly_zalo_that.py.

TroLyZaloMa không cần trình duyệt: màn nằm ở nút Thêm và chỉ bàn được công ty cho phép mới thấy, cổng nằm trong danh sách, màn chỉ gửi hai
lệnh (hỏi, kích hoạt; không gửi tin vào nhóm, không duyệt tiền), chữ gọi là trợ lý, kiểu chữ nằm dưới .m-tro-ly-zalo, tên xã khớp cả khi gõ
không dấu, phần gửi lệnh chỉ có khi công ty kể tên nó.
TroLyZaloTrinhDuyet mở trang thật trên bàn mẫu tạm của khung.ban_viec_thu. Bàn mẫu là bàn nhân viên, không có màn này, nên bài chèn
tram.tro_ly_zalo ngay trong trình duyệt và giả cổng /api/tro-ly-zalo: ba phần mỗi phần nhiều nhất một nút chính, chữ từ 16 px, chỗ bấm từ 44 px,
hỏi một câu, kích hoạt một nhóm có hỏi lại, dòng báo khi trợ lý mất đăng nhập hay tắt. Bài không gọi Zalo. Không có trình duyệt thì bỏ qua phần sau.
Thẻ Hạn mức API và các số của trợ lý ở phần Tình trạng đọc tram.tro_ly_zalo.han_muc và .hoat_dong. Kiểm mức của tiền, cách viết số tiền, việc che
khoá và số điện thoại (test_muc_tien_so_tien_va_che_chu), rồi thẻ trên trang thật ở từng mức và dòng báo ở trang chính
(test_the_han_muc_api_va_so_trong_ngay). Bài không gọi API nào tốn tiền.
Thẻ Chất lượng trợ lý theo ngày và theo tuần đọc tram.tro_ly_zalo.chat_luong. Bấm một mục thì danh sách mở trong thẻ; mỗi dòng chỉ có điều kiện
đã che và mã mục, không có nguyên văn câu hỏi (test_the_chat_luong_tro_ly).
Bản thật (test_du_lieu_that_chi_ve_so_do_duoc): trạng thái đúng hình tram/tro_ly_zalo.py đưa lên. Màn chỉ có phần Tình trạng, không có nút gửi lệnh
và mục Cần để ý; thẻ Hạn mức API có số lần gọi và tiền hôm nay của từng khoá; số nào công ty chưa đo được thì ghi chưa có, không ghi số 0."""
import re

from khung import *  # noqa: F401,F403
import test_giao_dien as gd
from test_ban_viec_moi import BOC, CAM, DO, doc, node

# tên nhóm có dấu < để thấy màn không coi chữ của công ty là HTML
NHOM = [{'ma': 'n1', 'ten': 'Nhóm mẫu 1', 'xa': 'Xã An Phú'}, {'ma': 'n2', 'ten': 'Nhóm mẫu <b>2', 'xa': ''}, {'ma': 'n3', 'ten': 'Nhóm mẫu 3', 'xa': ''}]
CANH = [{'muc': 'canh', 'text': 'Ấp Mẫu 3 báo 180 kg, bảng tổng hợp ghi 145 kg. Lệch 35 kg.'},
        {'muc': 'loi', 'text': 'Nhóm mẫu <b>2 có 3 tin bị sót.', 'goi_y': 'Trợ lý đã lưu bổ sung.'}]
# cổng /api/tro-ly-zalo giả ngay trong trình duyệt: ghi lệnh vào window.__gui; hỏi thì trả một câu hai dòng, kích hoạt thì ghi tên xã vào nhóm
# của trạng thái chèn thêm (như công ty vừa nhận lệnh). window.__tra: câu trả lời thay cho lệnh kế tiếp; window.__cho: số mili giây chờ.
GIA = ("window.__gui=[];(function(){var F=window.fetch;window.fetch=function(u,o){if(String(u).indexOf('/api/tro-ly-zalo')<0)return F.apply(this,arguments);"
       "var b=JSON.parse(String((o||{}).body||'{}')),tra=window.__tra;window.__gui.push(b);window.__tra=null;"
       "if(!tra&&b.lenh==='kich-hoat')(window.__them.tro_ly_zalo.nhom||[]).forEach(function(n){if(n.ma===b.nhom)n.xa=b.xa});"
       "tra=tra||(b.lenh==='hoi'?{ok:true,tl:'Hôm nay 2 nhóm đã báo.\\nTổng 327 kg.',nguon:'tin các nhóm'}:{ok:true});"
       "return new Promise(function(x){setTimeout(function(){x(new Response(JSON.stringify(tra),{status:200,headers:{'Content-Type':'application/json'}}))},window.__cho||0)})}})()")
CHINH = "JSON.stringify([].filter.call(document.querySelectorAll('#hm-man .hm-nut-chinh'),function(e){return e.offsetParent}).map(function(e){return e.textContent}))"
BAO = "document.getElementById('bv-bao').textContent"
GUI = 'JSON.stringify(window.__gui)'


def zalo(**doi):
    """Dữ liệu mẫu đủ ba phần: công ty kể tên hai phần gửi lệnh (lenh), có mục Cần để ý (canh) và danh sách nhóm."""
    luc = time.time()
    z = {'duoc': True, 'mau': True, 'tt': 'nghe', 'tu': 0, 'kiem': luc - 40, 'lam': '', 'lenh': ['hoi', 'kich-hoat'],
         'canh': [dict(c, luc=luc - 600 * (i + 1)) for i, c in enumerate(CANH)], 'nhom': [dict(n) for n in NHOM]}
    z.update(doi)
    return {'tro_ly_zalo': z}


def that(**doi):
    """tram.tro_ly_zalo đúng hình tram/tro_ly_zalo.py đưa lên từ tệp công ty ghi (số bịa): không có mau, lenh, canh, nhom, hoat_dong; số dư chưa có
    ngày hết hạn; thẻ Chất lượng không có số câu hỏi, số trả đúng, số trả "chưa có" vì trợ lý chưa ghi từng câu trả lời."""
    luc = time.time()
    ky = {'so': {'nghi_sot': 1, 'sai_roi': 1, 'loi_mo': 1, 'loi_sua': 1, 'may_sap': 1, 'phut_tat': 13},
          'cau': [{'luc': luc - 600, 'kq': 'nghi_sot', 'dk': ['Xã Mẫu Đông', 'loại phiếu cân', 'ngày 30/12/2026'], 'ma': 'anh:a1, giay:g2 và 4 mục nữa'},
                  {'luc': luc - 3 * 3600, 'kq': 'sai_roi', 'dk': ['Trợ lý hiểu sai câu hỏi'], 'ma': '1798790000000'}],
          'loi': [{'ma': '1798790000000', 'dk': ['Trợ lý hiểu sai câu hỏi'], 'mo': luc - 3 * 3600, 'sua': 0},
                  {'ma': '1798540000000', 'dk': ['Dữ liệu ghi sai'], 'mo': luc - 3 * 86400, 'sua': luc - 3600}],
          'sap': [{'luc': luc - 5 * 3600, 'phut': 13}]}
    z = {'duoc': True, 'luc': luc - 20, 'tt': 'nghe', 'tu': 0, 'kiem': luc - 40, 'lam': '',
         'han_muc': {'co': True, 'con_lai': 14.0, 'so_du_moc': 20.0, 'muc': 'ok', 'bao_duoi': 10.0, 'ngung_duoi': 3.0, 'hom_nay': 0.21,
                     'hom_nay_viec': [{'ten': 'Trợ lý', 'usd': 0.2}, {'ten': 'Chấm đêm', 'usd': 0}, {'ten': 'Đọc hợp đồng', 'usd': 0.01}, {'ten': 'Thử', 'usd': 0}, {'ten': 'Khác', 'usd': 0}],
                     'du_bao_het_sau_ngay': 12.7, 'het_han': None, 'luc': luc - 120, 'khoa_thu': {'con_lai': 487.6, 'muc': 'ok'},
                     'hom_nay_khoa': [{'ten': 'Khoá chính chủ', 'lan': 1234, 'usd': 0.21}, {'ten': 'Khoá thử', 'lan': 0, 'usd': 0}]},
         'chat_luong': {'luc': luc - 20, 'ngay': ky, 'tuan': ky}}
    z.update(doi)
    return {'tro_ly_zalo': z}


# Demo 2: số bịa cho thẻ Hạn mức API (cùng hình với số công ty đọc từ han-muc-api.json, thêm het_han và hom_nay_viec) và số của trợ lý trong ngày.
# Chuỗi giống khoá và số điện thoại (đầu số 010 không còn dùng) cũng là chữ bịa, ghép lúc chạy, để thấy màn không đưa chúng lên.
KHOA_GIA = 'sk-' + 'ant-' + 'khongphaikhoathat0000'
SDT_GIA = '0100000678'
HOAT = {'tra_ma': 42, 'goi_mo_hinh': 7, 'tran_mo_hinh': 30, 'sai_roi': 2}
# đọc hai thẻ của phần Tình trạng: màu thẻ, số dư, chip hạn dùng, thanh và hai vạch mốc, các câu, các dòng số [nhãn, số, lớp]
THE = """JSON.stringify((function(){var q=function(s,g){return [].slice.call((g||document).querySelectorAll(s))},hm=document.getElementById('tlz-hm'),tl=document.getElementById('tlz-tt'),
  dong=function(g){return q('.m-tro-ly-zalo-so li',g).map(function(li){return [li.children[0].textContent,li.children[1].textContent,li.className]})},
  du=hm.querySelector('.m-tro-ly-zalo-du'),th=hm.querySelector('.m-tro-ly-zalo-thanh'),tt=hm.querySelector('.tp-tt'),the=hm.querySelector('.tp-the'),o=function(e){return e?e.textContent:''};
  return {mau:the?the.getAttribute('style'):'',so:du?o(du.querySelector('b')):'',du:du?du.className:'',han:tt?[tt.className.trim(),tt.textContent]:null,
    thanh:th?[th.className.trim(),th.querySelector('i').style.width].concat(q('b',th).map(function(b){return b.style.left})):null,
    cau:q('p',hm).map(function(p){return [p.className,p.textContent]}),dong:dong(hm),tl:dong(tl),goi:q('.m-tro-ly-zalo-thanh i',tl).map(function(i){return i.style.width}),
    nho:o(tl.querySelector('small')),phai:o(hm.querySelector('.bd-pb-dau em')),dem:o(document.querySelector('#tlz-the .bv-dem')),an:getComputedStyle(hm).display,
    rong:tl.offsetWidth,chu:document.getElementById('hm-man').innerText}})())"""


def han_muc(**doi):
    luc = time.time()
    h = {'mau': False, 'co': True, 'so_du_moc': 20.0, 'con_lai': 14.0, 'da_dung_tu_moc': 6.0, 'muc': 'ok', 'bao_duoi': 10.0, 'ngung_duoi': 3.0, 'hom_nay': 0.3,
         'hom_nay_viec': [{'ten': 'Trợ lý', 'usd': 0.21}, {'ten': 'Chấm đêm', 'usd': 0}, {'ten': 'Đọc hợp đồng', 'usd': 0.08}, {'ten': '<b>' + SDT_GIA, 'usd': 0.01}],
         'du_bao_het_sau_ngay': 12.7, 'luc': luc - 120, 'het_han': luc + 20 * 86400, 'khoa_thu': {'da_dung': 12.4, 'con_lai': 487.6, 'muc': 'ok'},
         'khoa': KHOA_GIA, 'sdt': SDT_GIA}      # hai trường lạ: màn không được vẽ
    h.update(doi)
    return h


# Demo 3: số bịa cho thẻ Chất lượng trợ lý (tram.tro_ly_zalo.chat_luong = {luc, ngay, tuan}; mỗi kỳ: so, cau, sap, loi). Dòng đầu mang nguyên văn câu hỏi
# ở ba trường lạ, một số điện thoại và chữ có dấu < trong điều kiện; một mã mục là chuỗi giống khoá. Màn chỉ được vẽ điều kiện đã che và mã mục.
CAU_GIA = 'Nguyên văn câu hỏi của người dùng không được lên màn'
# đọc thẻ: màu, câu và số to, thanh chia đoạn [lớp, rộng], hai nút kỳ, các mục (dấu * là đang chọn), danh sách đang mở [điều kiện, dòng phụ, giờ]
CL = """JSON.stringify((function(){var q=function(s,g){return [].slice.call((g||document).querySelectorAll(s))},c=document.getElementById('tlz-cl'),the=c.querySelector('.tp-the'),
  o=function(e){return e?e.textContent:''},du=c.querySelector('.m-tro-ly-zalo-du'),th=c.querySelector('.m-tro-ly-zalo-thanh'),f=document.activeElement,
  nut=function(s){return q(s,c).map(function(b){return b.textContent.replace(/\\s+/g,' ').trim()+(b.getAttribute('aria-pressed')==='true'?'*':'')})};
  return {mau:the?the.getAttribute('style'):'',an:getComputedStyle(c).display,so:du?o(du.querySelector('b')):'',pt:du?o(du.querySelector('.tp-tt')):'',
    thanh:th?q('i',th).map(function(i){return [i.className,i.style.width]}):null,cau:q('.tp-the>p',c).map(function(p){return p.textContent}),
    ky:nut('[data-lam=ky]'),chip:nut('[data-lam=cl]'),tieu:o(c.querySelector('.m-tro-ly-zalo-cl-ds h3')),giai:o(c.querySelector('.m-tro-ly-zalo-cl-ds p')),
    dong:q('.m-tro-ly-zalo-cl-ds li',c).map(function(li){var s=li.querySelector('span');return [o(s.firstChild),o(s.querySelector('small')),o(li.querySelector('.m-tro-ly-zalo-luc'))]}),
    cham:q('.m-tro-ly-zalo-cl-ds li .dna-cham',c).map(function(e){return e.className}),b:q('.m-tro-ly-zalo-cl-ds li>span>b',c).length,
    them:o(c.querySelector('[data-lam=cl-them]')),phai:o(c.querySelector('.bd-pb-dau em')),tieu_diem:f&&f.dataset?f.dataset.khoa||'':'',
    chu:document.getElementById('hm-man').innerText}})())"""


def chat_luong(so=None, **doi):
    luc = time.time()
    cau = ([{'kq': 'nghi_sot', 'dk': ['Xã Mẫu Đông', 'ngày 30/12', 'phiếu cân của số ' + SDT_GIA, '<b>đậm'], 'ma': 'PC-0412', 'hoi': CAU_GIA, 'cau': CAU_GIA, 'text': CAU_GIA},
            {'kq': 'sai_roi', 'dk': ['Ấp Mẫu 3', 'ảnh hiện trường'], 'ma': 'AH-0733'},
            {'kq': 'nghi_sot', 'dk': 'Xã Mẫu Tây', 'ma': KHOA_GIA},                 # điều kiện là một chuỗi, không phải mảng: vẫn vẽ
            {'kq': 'chua_co', 'dk': ['Xã Mẫu Tây', 'bảng kê tháng 11']}]
           + [{'kq': 'tra_dung', 'dk': ['Xã Mẫu Đông', 'số cân hôm nay'], 'ma': 'SC-%04d' % i} for i in range(21)])
    ngay = {'so': dict({'cau_hoi': 48, 'tra_dung': 41, 'chua_co': 6, 'nghi_sot': 2, 'sai_roi': 1, 'may_sap': 2, 'phut_tat': 19, 'loi_mo': 1, 'loi_sua': 3}, **(so or {})),
            'cau': [dict(c, luc=luc - 300 * (i + 1)) for i, c in enumerate(cau)],      # công ty chỉ gửi 25 dòng mới nhất trên 48 câu
            'sap': [{'luc': luc - 5 * 3600, 'phut': 4}, {'luc': luc - 8 * 3600, 'phut': 15}],
            'loi': [{'ma': 'L-07', 'dk': ['Hỏi số cân theo tuần'], 'mo': luc - 3 * 3600, 'sua': 0}]
                   + [{'ma': 'L-0%d' % i, 'dk': ['Hỏi ảnh của hai xã trong một câu'], 'mo': luc - 30 * 3600, 'sua': luc - i * 3600} for i in (1, 2, 3)]}
    tuan = {'so': {'cau_hoi': 312, 'tra_dung': 280, 'chua_co': 22, 'nghi_sot': 6, 'sai_roi': 4, 'may_sap': 3, 'phut_tat': 41, 'loi_mo': 1, 'loi_sua': 5},
            'cau': [{'luc': luc - 2 * 86400 - 60 * i, 'kq': 'tra_dung', 'dk': ['Xã Mẫu Đông', 'số cân'], 'ma': 'SC-1%03d' % i} for i in range(3)], 'sap': [], 'loi': []}
    c = {'luc': luc - 180, 'ngay': ngay, 'tuan': tuan}
    c.update(doi)
    return c


class TroLyZaloMa(unittest.TestCase):

    def test_man_o_nut_them_chi_ban_duoc_phep_moi_thay(self):
        m = doc('man', 'tro-ly-zalo.js')
        self.assertIn("HM.dangKy({ten:'tro-ly-zalo',nhan:'Trợ lý Zalo',them:true,", m)
        self.assertIn('duoc:t=>!!zl(t)', m)
        self.assertIn('const zl=t=>t&&t.tro_ly_zalo&&t.tro_ly_zalo.duoc?t.tro_ly_zalo:null;', m)
        self.assertIn("'tro-ly-zalo'", re.search(r'const CONG=\[(.*?)\];', doc('api.js'), re.S).group(1))
        with open(os.path.join(HERE, 'ban-viec.html'), encoding='utf-8') as f:
            self.assertIn("HM.dangKy({ten:'tro-ly-zalo'", f.read())            # trang đã dựng có màn này

    def test_chi_hoi_va_kich_hoat(self):
        """Chủ đã bỏ phần nhắn vào nhóm và để phần duyệt tiền lại sau: màn chỉ gửi hai lệnh, qua một cổng."""
        m = doc('man', 'tro-ly-zalo.js')
        self.assertEqual(re.findall(r"HM\.lam\(nut,'([a-z-]+)',\{lenh:'([a-z-]+)'", m), [('tro-ly-zalo', 'hoi'), ('tro-ly-zalo', 'kich-hoat')])
        self.assertEqual(len(re.findall(r'\blam\(', m)), 2)

    def test_chu_goi_la_tro_ly_kieu_nam_duoi_lop_cua_man(self):
        bo = lambda s: re.sub(r'/\*.*?\*/', '', s, flags=re.S)      # noqa: E731  không tính lời chú thích
        m, c = bo(doc('man', 'tro-ly-zalo.js')), bo(doc('man', 'tro-ly-zalo.css'))
        for x in ('bot', 'Bot', 'BOT', 'sếp'):
            self.assertNotIn(x, m, x)
        self.assertEqual(re.findall(r'@keyframes ([\w-]+)', c), ['m-tro-ly-zalo-day'])      # chuyển động của màn mang tên màn
        luat = re.findall(r'([^{}]+)\{', re.sub(r'@keyframes[^{]*\{(?:[^{}]*\{[^{}]*\})*\}', '', c))
        self.assertGreater(len(luat), 5)
        for l in luat:
            for s in l.split(','):
                self.assertIn('.m-tro-ly-zalo', s, s)                           # README: kiểu của một màn nằm dưới lớp .m-<tên màn>

    def test_phan_gui_lenh_chi_co_khi_cong_ty_ke_ten(self):
        """Bản thật: công ty chưa gửi lenh nên bàn chỉ có phần Tình trạng; địa chỉ trỏ vào phần bàn không có thì màn vẽ phần Tình trạng."""
        m = doc('man', 'tro-ly-zalo.js')
        js = (m[m.index('const ZE=HM.esc,PHAN='):m.index('const ZTT=')].replace('HM.esc', 'String') + m[m.index('const zPhan='):m.index('/* mức của tiền API')]
              + "console.log(JSON.stringify([null,{},{lenh:'hoi'},{lenh:['hoi']},{lenh:['kich-hoat','hoi','la']}].map(z=>zPhan(z).map(p=>p[0]))))")
        self.assertEqual(node(self, js), [[''], [''], [''], ['', 'hoi'], ['', 'hoi', 'kich-hoat']])
        self.assertIn("ds=zPhan(z),phan=ds.some(p=>p[0]===Z.phan)?Z.phan:''", m)
        self.assertIn('VE[phan](q,z,now)', m)

    def test_ten_xa_khop_ca_khi_go_khong_dau(self):
        """Trùng cả tên thì chỉ lấy tên đó, không thì các tên có chứa chữ gõ; chữ Xã, Phường, Đặc khu ở đầu không tính."""
        m, ch = doc('man', 'tro-ly-zalo.js'), doc('man', '_chung.js')
        js = ('const HM={bv:{}};Object.assign(HM.bv,{' + ch[ch.index('  kd:s=>'):ch.rindex('};')] + '});'
              "const Z={xa:['Xã Mẫu','Xã Mẫu Đông','Phường Mẫu Tây','Đặc khu Thử']};" + m[m.index('const zBo='):m.index('const KHUNG=')]
              + "console.log(JSON.stringify(['mau','MẪU đông','xã mẫu','tay','thu','phuong','khong co','  ',''].map(zXa)))")
        self.assertEqual(node(self, js), [['Xã Mẫu'], ['Xã Mẫu Đông'], ['Xã Mẫu'], ['Phường Mẫu Tây'], ['Đặc khu Thử'], [], [], [], []])

    def test_muc_tien_so_tien_va_che_chu(self):
        """Demo 2. Mức của tiền API: 1 khi công ty báo sắp hết hay số dư hết hạn trong ba ngày, 2 khi đã ngừng hay đã hết hạn, chưa có số liệu thì 0.
        Số tiền viết kiểu Việt; số đếm thiếu thì ghi chưa có; chữ công ty soạn bị che khoá và số điện thoại, ngày giờ và số cân thì còn nguyên."""
        m = doc('man', 'tro-ly-zalo.js')
        che = ['Số 0100 000 678 nhắn 3 tin.', 'gọi +84100000678 nhé', '(' + SDT_GIA + ')', 'Lỗi ' + KHOA_GIA + ' hết.',
               'Lệch 35 kg, ghi 145 kg lúc 09:41 ngày 01-01-2027.', 'Tổng 1.200.000 đ, mã 20261231, 0,5 tấn.', None]
        js = ('const HM={esc:s=>String(s)},ZE=HM.esc;' + m[m.index('const Z_HAN='):m.index('/* tên xã khớp chữ gõ')]
              + "const n=1e6,h=o=>({han_muc:Object.assign({co:true,muc:'ok'},o)});console.log(JSON.stringify({"
              "tien:[zTien(null,n),zTien({},n),zTien({han_muc:{co:false,muc:'ngung_het'}},n),zTien(h({}),n),zTien(h({muc:'bao'}),n),zTien(h({muc:'ngung_het'}),n),"
              "zTien(h({het_han:n+4*86400}),n),zTien(h({het_han:n+2*86400}),n),zTien(h({het_han:n-1}),n),zTien(h({muc:'bao',het_han:n-1}),n)],"
              "so:[zSo({canh:[1,2],tt:'nghe'},n),zSo(Object.assign({canh:[1,2],tt:'tat'},h({muc:'bao'})),n),zSo(null,n)],"
              "usd:[zUsd(14),zUsd(0.294),zUsd(1234.5),zUsd(10,1),zUsd(2.5,1),zUsd('x')],con:[zCon(86400),zCon(86400+3599),zCon(2*86400+5*3600+59)],"
              "dem:[zDem(42,'câu'),zDem(0,'câu'),zDem(1234,'câu'),zDem(undefined,'câu'),zDem(null,'câu'),zDem('7','câu'),zDem(-1,'câu')],"
              "che:" + json.dumps(che, ensure_ascii=False) + ".map(zChe)}))")
        kq = node(self, js)
        self.assertEqual(kq['tien'], [0, 0, 0, 0, 1, 2, 0, 1, 2, 2])
        self.assertEqual(kq['so'], [2, 4, 0])
        self.assertEqual(kq['usd'], ['14,00 USD', '0,29 USD', '1.234,50 USD', '10 USD', '2,5 USD', '0,00 USD'])
        self.assertEqual(kq['con'], ['1 ngày', '1 ngày', '2 ngày 5 giờ'])      # từ một ngày: kể cả giờ lẻ; dưới một ngày thì HM.dai lo
        self.assertEqual(kq['dem'], ['42 câu', '0 câu', '1.234 câu', 'chưa có', 'chưa có', 'chưa có', 'chưa có'])
        self.assertEqual(kq['che'], ['Số •••• ••• 678 nhắn 3 tin.', 'gọi •••• ••• 678 nhé', '(•••• ••• 678)', 'Lỗi (khoá đã che) hết.', che[4], che[5], ''])


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class TroLyZaloTrinhDuyet(unittest.TestCase):

    def cho(self, js, han=10):
        het = time.time() + han
        while not self.td.tinh('!!(' + js + ')'):
            if time.time() > het:
                self.fail('chờ quá %d giây: %s' % (han, js))
            time.sleep(0.05)

    def dat(self, them):
        self.td.tinh('window.__them=%s;HM.api.hoiNgay().then(function(){return 1})' % json.dumps(them, ensure_ascii=False))

    def do(self, ten):
        kq = json.loads(self.td.tinh(DO + "('#hm-man')"))
        self.assertEqual(kq['nho'], [], ten + ': chữ nhỏ hơn 16 px')
        self.assertEqual(kq['thap'], [], ten + ': chỗ bấm thấp hơn 44 px')
        for x in CAM + ('bot', 'Bot', 'sếp', 'Hồ sơ', 'hồ sơ'):
            self.assertNotIn(x, kq['chu'], ten)

    def mo(self):
        url = ban_viec_thu(self, 'du-man')
        td = self.td = TrinhDuyet('thuong', '1366x768')
        self.addCleanup(td.dong)
        td.den(url)
        td.tinh("localStorage.setItem('bv-hd','1')")
        td.tai_lai()
        self.cho("document.querySelector('#bd-sao .bd-nut')")
        td.tinh(BOC)
        td.tinh(GIA)
        return td.tinh

    def test_ba_phan_moi_phan_nhieu_nhat_mot_nut_chinh(self):
        T = self.mo()
        VAO = "document.querySelector('#bv-them-bang a[href=\"#/man/tro-ly-zalo\"]')"
        THEM = "document.getElementById('bv-them').click()"
        # bàn chưa được công ty cho phép: nút Thêm không có mục này
        T(THEM)
        self.assertFalse(T('!!' + VAO))
        T(THEM)
        self.dat(zalo())
        T(THEM)
        self.assertEqual(json.loads(T("JSON.stringify([%s.firstChild.textContent,%s.querySelector('.bv-dem').textContent])" % (VAO, VAO))), ['Trợ lý Zalo', '2'])
        T(VAO + '.click()')
        self.cho("document.querySelector('#tlz-canh li')")
        self.assertEqual(T("document.getElementById('hm-man-t').textContent"), 'Trợ lý Zalo')
        kq = json.loads(T("""JSON.stringify({the:[].map.call(document.querySelectorAll('#tlz-the a'),function(a){return a.firstChild.textContent+(a.getAttribute('aria-current')?'*':'')}),
          dem:document.querySelector('#tlz-the .bv-dem').textContent,mau:document.querySelector('#tlz-the .tp-tt').textContent,tt:document.querySelector('#tlz-tt .bv-t').textContent,
          tieu:document.getElementById('tlz-canh-t').textContent,canh:[].map.call(document.querySelectorAll('#tlz-canh li>span'),function(e){return e.textContent}),
          cham:[].map.call(document.querySelectorAll('#tlz-canh .dna-cham'),function(e){return e.className}),b:document.querySelectorAll('#tlz-canh b').length})"""))
        self.assertEqual(kq['the'], ['Tình trạng*', 'Hỏi về các nhóm', 'Kích hoạt xã'])
        self.assertEqual((kq['dem'], kq['mau'], kq['tt'], kq['tieu']), ('2', 'Dữ liệu mẫu', 'Đang nghe tin nhắn', 'Cần để ý (2)'), kq)
        self.assertEqual(kq['canh'], [CANH[0]['text'], CANH[1]['text'] + CANH[1]['goi_y']])
        self.assertEqual((kq['cham'], kq['b']), (['dna-cham cho', 'dna-cham loi'], 0), kq)
        self.assertEqual(json.loads(T(CHINH)), [])                                # phần tình trạng chỉ để xem
        self.do('tình trạng')

        T("location.hash='#/man/tro-ly-zalo/hoi'")
        self.cho("document.getElementById('tlz-q')")
        self.assertEqual(json.loads(T(CHINH)), ['Hỏi'])
        self.assertEqual(T("document.querySelectorAll('#tlz-hoi-f [data-lam=mau]').length"), 3)
        self.do('hỏi về các nhóm')

        T("location.hash='#/man/tro-ly-zalo/kich-hoat'")
        self.cho("document.querySelector('#tlz-nhom option')")
        self.assertEqual(json.loads(T("JSON.stringify([].map.call(document.querySelectorAll('#tlz-nhom option'),function(o){return o.value+':'+o.textContent}))")),
                         ['n2:Nhóm mẫu <b>2', 'n3:Nhóm mẫu 3'])                   # chỉ nhóm chưa kích hoạt
        self.assertEqual(json.loads(T(CHINH)), ['Kích hoạt'])
        self.assertEqual(T("document.getElementById('tlz-da').textContent"), 'Đã kích hoạt 1 nhóm.')
        self.do('kích hoạt xã')
        # không còn nhóm nào chờ: ô nhập ẩn đi, có một dòng nói vì sao
        self.dat(zalo(nhom=[NHOM[0]], canh=[]))
        self.cho("document.querySelector('#tlz-kh-rong .tp-rong')")
        self.assertTrue(T("document.getElementById('tlz-kh-f').hidden"))
        self.assertEqual(json.loads(T(CHINH)), [])
        self.assertIn('Không có nhóm nào chờ kích hoạt.', T("document.getElementById('tlz-kh-rong').textContent"))
        self.do('không có nhóm chờ')

        T("location.hash='#/man/tro-ly-zalo'")
        self.cho("document.querySelector('#tlz-canh li')")
        self.assertEqual(T("document.getElementById('tlz-canh').textContent"), 'Không có gì cần để ý.')
        self.assertFalse(T("!!document.querySelector('#tlz-the .bv-dem')"))
        # mất đăng nhập: thẻ nói từ lúc nào, bao lâu, cần làm gì; đang mở màn này thì không có dòng báo ở đáy trang
        T("HM.bao('')")
        self.dat(zalo(tt='mat', tu=time.time() - 1745, lam='Cần quét mã QR bằng Zalo trên điện thoại của trợ lý.', canh=[]))
        self.cho("document.querySelector('#tlz-tt .bv-t').textContent.indexOf('Mất đăng nhập từ ')===0")
        chu = T("document.getElementById('tlz-tt').innerText")
        self.assertRegex(chu, r'Mất đăng nhập từ \d\d:\d\d( ngày [\d/]+)?, đã 29 phút')
        self.assertIn('Trợ lý chưa nhận được tin. Cần quét mã QR bằng Zalo trên điện thoại của trợ lý.', chu)
        self.assertEqual(T("document.querySelector('#tlz-the .bv-dem').textContent"), '1')
        self.assertEqual(T(BAO), '')
        self.do('mất đăng nhập')
        # ở trang chính: trợ lý nghe lại rồi tắt thì có một dòng báo, nói chỗ xem
        T("location.hash='#/'")
        self.dat(zalo())
        self.dat(zalo(tt='tat', tu=time.time() - 300, lam='Cần chạy lại trợ lý trên máy của công ty.'))
        self.assertEqual(T(BAO), 'Trợ lý Zalo đang tắt. Bấm Thêm, chọn Trợ lý Zalo để xem.')
        self.assertTrue(T("document.getElementById('bv-bao').classList.contains('loi')"))
        # bàn thôi được phép: ai mở thẳng địa chỉ thì thấy một dòng, không có nút nào
        self.dat({'tro_ly_zalo': {'duoc': False}})
        T("location.hash='#/man/tro-ly-zalo/kich-hoat'")
        self.cho("document.getElementById('tlz-mat')&&!document.getElementById('tlz-mat').hidden")
        self.assertTrue(T("document.getElementById('tlz-than').hidden"))
        self.assertEqual(json.loads(T(CHINH)), [])
        self.assertEqual(self.td.loi, [], self.td.loi)

    def test_vua_mo_trang_ma_tro_ly_dang_tat(self):
        """Lần báo trạng thái đầu tiên đã nói trợ lý tắt: ở trang chính có dòng báo; mở thẳng màn Trợ lý Zalo thì không, vì thẻ trên màn đã nói rõ.
        Lần báo đầu về trước khi vỏ mở màn, nên bài chèn trạng thái từ lúc trang bắt đầu tải."""
        url = ban_viec_thu(self, 'du-man')
        td = self.td = TrinhDuyet('thuong', '1366x768')
        self.addCleanup(td.dong)
        td.den(url)
        td.tinh("localStorage.setItem('bv-hd','1')")
        td.gui('Page.addScriptToEvaluateOnNewDocument', source=BOC + ';window.__them=' + json.dumps(
            zalo(tt='tat', tu=time.time() - 300, lam='Cần chạy lại trợ lý trên máy của công ty.'), ensure_ascii=False))
        td.tai_lai()
        self.cho("document.querySelector('#bd-sao .bd-nut')")
        self.assertEqual(td.tinh(BAO), 'Trợ lý Zalo đang tắt. Bấm Thêm, chọn Trợ lý Zalo để xem.')
        self.assertIn('Trợ lý Zalo: 3', td.tinh("document.getElementById('bv-them').title"))      # số trên nút Thêm: hai điều cần để ý, thêm một vì trợ lý không nghe
        td.tinh("location.hash='#/man/tro-ly-zalo'")
        td.tai_lai()
        self.cho("document.querySelector('#tlz-tt .bv-t')")
        self.assertRegex(td.tinh("document.getElementById('tlz-tt').innerText"), r'Đang tắt từ \d\d:\d\d( ngày [\d/]+)?, đã 5 phút')
        self.assertEqual(td.tinh(BAO), '')
        self.assertEqual(td.loi, [], td.loi)

    def test_hoi_mot_cau_va_kich_hoat_mot_nhom(self):
        T = self.mo()
        self.dat(zalo())
        T("location.hash='#/man/tro-ly-zalo/hoi'")
        self.cho("document.getElementById('tlz-q')")
        # bấm một câu mẫu là hỏi luôn; đang chờ thì bấm câu khác không gửi thêm
        T("window.__cho=400;var m=document.querySelectorAll('#tlz-hoi-f [data-lam=mau]');m[0].click();m[1].click()")
        self.assertTrue(T("document.querySelector('#tlz-hoi-f [type=submit]').disabled"))
        self.cho("document.querySelectorAll('#tlz-tra li').length===1")
        self.assertEqual(json.loads(T(GUI)), [{'lenh': 'hoi', 'q': 'Hôm nay các nhóm báo bao nhiêu kg?'}])
        self.assertEqual(json.loads(T("JSON.stringify([document.querySelector('#tlz-tra li b').textContent,document.querySelector('#tlz-tra li p').innerText,"
                                      "document.querySelector('#tlz-tra li small').textContent,document.getElementById('tlz-q').value])")),
                         ['Hôm nay các nhóm báo bao nhiêu kg?', 'Hôm nay 2 nhóm đã báo.\nTổng 327 kg.', 'Nguồn: tin các nhóm', ''])
        self.do('câu trả lời')
        # câu tự gõ; công ty báo chưa làm được thì hiện đúng lời đó, câu đang gõ còn nguyên
        T("window.__cho=0;window.__tra={loi:'Trợ lý đang bận. Hỏi lại sau một phút.'};document.getElementById('tlz-q').value='Nhóm nào chưa báo?';"
          "document.querySelector('#tlz-hoi-f [type=submit]').click()")
        self.cho(BAO + "==='Trợ lý đang bận. Hỏi lại sau một phút.'")
        self.assertEqual(json.loads(T(GUI))[1], {'lenh': 'hoi', 'q': 'Nhóm nào chưa báo?'})
        self.assertEqual(T("document.getElementById('tlz-q').value"), 'Nhóm nào chưa báo?')
        self.assertEqual(T("document.querySelectorAll('#tlz-tra li').length"), 1)
        # hỏi lại câu đó; trả lời về lúc người dùng đã gõ câu khác: chữ đang gõ còn nguyên
        T("window.__cho=300;document.querySelector('#tlz-hoi-f [type=submit]').click();document.getElementById('tlz-q').value='Câu đang gõ dở'")
        self.cho("document.querySelectorAll('#tlz-tra li').length===2")
        self.assertEqual(json.loads(T(GUI))[2], {'lenh': 'hoi', 'q': 'Nhóm nào chưa báo?'})
        self.assertEqual(T("document.getElementById('tlz-q').value"), 'Câu đang gõ dở')
        T("window.__cho=0")

        T("location.hash='#/man/tro-ly-zalo/kich-hoat'")
        self.cho("document.querySelector('#tlz-nhom option')")
        LOI = "document.getElementById('tlz-kh-loi').textContent"
        NUT = "document.querySelector('#tlz-kh-f [type=submit]').click()"
        GO = "(function(c){var o=document.getElementById('tlz-xa');o.value=c;o.dispatchEvent(new Event('input',{bubbles:true}))})"
        HOP = "document.querySelector('dialog.bv-hop[open]')"
        T(NUT)
        self.assertEqual(T(LOI), 'Gõ tên xã, phường của nhóm này.')
        self.cho(GO + "('phu')||!document.getElementById('tlz-goi').hidden")         # gõ không dấu: gợi ý hiện khi danh sách tên xã đã tải
        goi = json.loads(T("JSON.stringify([].map.call(document.querySelectorAll('#tlz-goi button'),function(b){return b.textContent}))"))
        self.assertTrue(1 < len(goi) <= 8, goi)
        self.assertIn('Xã An Phú', goi)
        T(NUT)
        self.assertRegex(T(LOI), r'^Có \d+ xã, phường khớp\. Chọn một nơi, hay gõ thêm chữ\.$')
        T(GO + "('khong co xa nay')")
        T(NUT)
        self.assertEqual(T(LOI), 'Không thấy xã, phường nào tên như vậy. Gõ lại tên.')
        # bấm một gợi ý: điền đúng tên, hỏi lại trước khi gửi; Thôi thì không gửi
        T(GO + "('phu')")
        T("[].find.call(document.querySelectorAll('#tlz-goi button'),function(b){return b.textContent==='Xã An Phú'}).click()")
        self.assertEqual(json.loads(T("JSON.stringify([document.getElementById('tlz-xa').value,document.getElementById('tlz-goi').hidden,%s])" % LOI)), ['Xã An Phú', True, ''])
        T(NUT)
        self.cho(HOP)
        self.assertEqual(T("document.querySelector('dialog.bv-hop p').textContent"), 'Kích hoạt nhóm “Nhóm mẫu <b>2” cho Xã An Phú? Trợ lý sẽ trả lời trong nhóm này.')
        T("document.querySelector('dialog.bv-hop [value=khong]').click()")
        self.cho("!document.querySelector('dialog.bv-hop')")
        self.assertEqual(len(json.loads(T(GUI))), 3)
        # gõ không dấu đúng một tên: gửi tên đủ dấu; xong thì nhóm rời danh sách chờ
        T(GO + "('an phu')")
        T(NUT)
        self.cho(HOP)
        T("document.querySelector('dialog.bv-hop [value=co]').click()")
        self.cho("document.querySelectorAll('#tlz-nhom option').length===1")
        self.assertEqual(json.loads(T(GUI))[3], {'lenh': 'kich-hoat', 'nhom': 'n2', 'xa': 'Xã An Phú'})
        self.assertEqual(T(BAO), 'Đã kích hoạt nhóm “Nhóm mẫu <b>2” cho Xã An Phú.')
        self.assertEqual(json.loads(T("JSON.stringify([document.getElementById('tlz-xa').value,document.getElementById('tlz-da').textContent,document.getElementById('tlz-nhom').value])")),
                         ['', 'Đã kích hoạt 2 nhóm.', 'n3'])
        # hộp hỏi lại đang mở thì nhóm đó được kích hoạt ở nơi khác: lệnh vẫn mang đúng nhóm đã nêu trong câu hỏi; công ty từ chối thì hiện
        # đúng lời đó, tên đang gõ còn nguyên
        T(GO + "('xã tây phú')")
        T(NUT)
        self.cho(HOP)
        self.dat(zalo(nhom=[dict(n, xa=n['xa'] or 'Xã An Phú') for n in NHOM]))
        self.cho("!document.querySelector('#tlz-nhom option')")
        T("window.__tra={loi:'Nhóm này đã kích hoạt rồi.'}")
        T("document.querySelector('dialog.bv-hop [value=co]').click()")
        self.cho(BAO + "==='Nhóm này đã kích hoạt rồi.'")
        self.assertEqual(json.loads(T(GUI))[4], {'lenh': 'kich-hoat', 'nhom': 'n3', 'xa': 'Xã Tây Phú'})
        self.assertEqual(T("document.getElementById('tlz-xa').value"), 'Xã Tây Phú')
        self.assertEqual(self.td.loi, [], self.td.loi)

    def test_the_han_muc_api_va_so_trong_ngay(self):
        """Demo 2: phần Tình trạng có thêm thẻ Hạn mức API và các số của trợ lý. Thẻ chỉ vẽ số, giờ và tên việc đã biết; tiền xuống mức xấu hơn thì
        thẻ đổi màu, số trên chip tăng một, ở trang chính có một dòng báo."""
        T = self.mo()
        luc = time.time()
        hd = dict(HOAT, chay_lai=luc - 9000, vang=luc - 40 * 3600, vang_dai=720)
        canh = CANH + [{'muc': 'canh', 'text': 'Số 0100 000 678 nhắn 3 tin ngoài giờ.', 'goi_y': 'Tin có chuỗi ' + KHOA_GIA + '.'}]
        xem = lambda: json.loads(T(THE))      # noqa: E731
        GIO = r'\d\d:\d\d ngày \d\d/\d\d'
        self.dat(zalo(han_muc=han_muc(), hoat_dong=hd, canh=canh))
        T("location.hash='#/man/tro-ly-zalo'")
        self.cho("document.querySelector('#tlz-hm .m-tro-ly-zalo-du')")
        kq = xem()
        # tiền còn nhiều, hạn còn xa: thẻ xanh, chip hạn dùng màu xám, thanh đầy 14 phần 20, hai vạch mốc ở 3 và 10 USD
        self.assertEqual((kq['mau'], kq['so'], kq['du'], kq['an']), ('--mau:var(--dna-ok)', '14,00 USD', 'm-tro-ly-zalo-du ok', 'grid'), kq)
        self.assertEqual(kq['han'][0], 'tp-tt')
        self.assertRegex(kq['han'][1], '^Hết hạn ' + GIO + '$')
        self.assertEqual(kq['thanh'], ['m-tro-ly-zalo-thanh ok', '70%', '15%', '50%'])
        self.assertEqual(kq['cau'], [['bv-phu', 'Khoá chính chủ còn'], ['bv-phu', 'Báo khi còn dưới 10 USD. Dưới 3 USD thì trợ lý ngừng gọi AI.']])
        self.assertEqual(kq['dong'], [['Hôm nay đã dùng', '0,30 USD', ''], ['Trợ lý', '0,21 USD', 'con'], ['Đọc hợp đồng', '0,08 USD', 'con'], ['Khác', '0,01 USD', 'con'],
                                      ['Đủ dùng khoảng', '12 ngày', ''], ['Khoá thử còn', '487,60 USD', '']])
        self.assertRegex(kq['phai'], r'^cập nhật \d\d:\d\d')
        # thẻ Trợ lý Zalo: lần khởi động lại và lần mất đăng nhập gần nhất, rồi ba số trong ngày; lượt gọi AI có thanh 7 phần 30
        self.assertEqual([d[0] for d in kq['tl']], ['Khởi động lại gần nhất', 'Mất đăng nhập gần nhất', 'Trả lời không gọi AI', 'Trả lời có gọi AI', 'Bị báo “sai rồi”'])
        self.assertRegex(kq['tl'][0][1], r'^\d\d:\d\d( ngày \d\d/\d\d)?$')
        self.assertRegex(kq['tl'][1][1], '^' + GIO + ', trong 12 phút$')
        self.assertEqual([d[1:] for d in kq['tl'][2:]], [['42 câu', ''], ['7 trên 30 lượt', ''], ['2 câu', '']])
        self.assertEqual((kq['goi'], kq['nho']), (['23.3%'], ''))
        # khoá và số điện thoại: hai trường lạ và tên việc lạ không lên thẻ; chữ công ty soạn thì bị che
        for x in (KHOA_GIA, SDT_GIA, '0100 000 678', 'sk-'):
            self.assertNotIn(x, kq['chu'], x)
        self.assertIn('Số •••• ••• 678 nhắn 3 tin ngoài giờ.', kq['chu'])
        self.assertIn('Tin có chuỗi (khoá đã che).', kq['chu'])
        self.assertEqual(kq['dem'], '3')                                          # ba điều cần để ý; tiền ổn nên không cộng thêm
        self.assertEqual(json.loads(T(CHINH)), [])
        self.do('hạn mức API')

        # số dư hết hạn trong ba ngày: chip vàng có thời gian còn lại, thẻ vàng, số trên chip tăng một; không nêu số ngày đủ dùng nữa
        self.dat(zalo(han_muc=han_muc(het_han=luc + 36 * 3600 + 900), hoat_dong=hd, canh=canh))
        self.cho("document.querySelector('#tlz-hm .tp-tt.cho')")
        kq = xem()
        self.assertRegex(kq['han'][1], '^Hết hạn ' + GIO + ', còn 1 ngày 12 giờ$')
        self.assertEqual((kq['mau'], kq['du'], kq['dem']), ('--mau:var(--dna-cho)', 'm-tro-ly-zalo-du ok', '4'), kq)
        self.assertNotIn('Đủ dùng khoảng', [d[0] for d in kq['dong']])
        # công ty báo sắp hết: số dư, thanh và câu dưới thanh màu vàng
        self.dat(zalo(han_muc=han_muc(con_lai=8.4, muc='bao'), hoat_dong=hd))
        self.cho("document.querySelector('#tlz-hm .m-tro-ly-zalo-du.cho')")
        kq = xem()
        self.assertEqual((kq['mau'], kq['so'], kq['thanh'][:2]), ('--mau:var(--dna-cho)', '8,40 USD', ['m-tro-ly-zalo-thanh cho', '42%']), kq)
        self.assertEqual(kq['cau'][1], ['bv-canh', 'Còn dưới 10 USD. Dưới 3 USD thì trợ lý ngừng gọi AI.'])
        # dưới mức ngừng: màu đỏ, câu nói trợ lý đã ngừng gọi AI
        self.dat(zalo(han_muc=han_muc(con_lai=2.1, muc='ngung_het'), hoat_dong=hd))
        self.cho("document.querySelector('#tlz-hm .m-tro-ly-zalo-du.loi')")
        kq = xem()
        self.assertEqual((kq['mau'], kq['so'], kq['thanh'][:2]), ('--mau:var(--dna-loi)', '2,10 USD', ['m-tro-ly-zalo-thanh loi', '10.5%']), kq)
        self.assertEqual(kq['cau'][1], ['bv-loi', 'Còn dưới 3 USD nên trợ lý đã ngừng gọi AI. Có thêm tiền thì trợ lý tự gọi lại.'])
        self.assertNotIn('Đủ dùng khoảng', [d[0] for d in kq['dong']])            # trợ lý đã ngừng gọi AI: không nêu số ngày còn đủ dùng
        self.do('dưới mức ngừng')
        # số dư đã hết hạn: chip, số dư và thẻ đều đỏ dù tiền còn nhiều; thanh và câu về mức báo hết nghĩa nên không vẽ
        self.dat(zalo(han_muc=han_muc(het_han=luc - 60), hoat_dong=hd))
        self.cho("document.querySelector('#tlz-hm .tp-tt.loi')")
        kq = xem()
        self.assertRegex(kq['han'][1], r'^Đã hết hạn \d\d:\d\d( ngày \d\d/\d\d)?$')
        self.assertEqual((kq['mau'], kq['du'], kq['thanh'], kq['cau']), ('--mau:var(--dna-loi)', 'm-tro-ly-zalo-du loi', None, [['bv-phu', 'Khoá chính chủ còn']]), kq)
        # đã hết hạn và công ty cũng đã báo ngừng: vẫn có thanh và câu nói trợ lý đã ngừng gọi AI
        self.dat(zalo(han_muc=han_muc(het_han=luc - 60, con_lai=2.1, muc='ngung_het'), hoat_dong=hd))
        self.cho("document.querySelector('#tlz-hm .m-tro-ly-zalo-thanh.loi')")
        self.assertEqual(xem()['cau'][1][0], 'bv-loi')
        # đủ trần lượt gọi AI của ngày: dòng đó màu vàng, có một câu nói rõ; khoá thử dưới mức ngừng thì số của nó màu đỏ
        self.dat(zalo(han_muc=han_muc(khoa_thu={'con_lai': 2.0, 'muc': 'ngung_het'}), hoat_dong=dict(hd, goi_mo_hinh=30)))
        self.cho("document.querySelector('#tlz-tt small')")
        kq = xem()
        self.assertEqual((kq['tl'][3], kq['goi'], kq['nho']), (['Trả lời có gọi AI', '30 trên 30 lượt', 'cho'], ['100%'], 'Hôm nay đã đủ 30 lượt nên trợ lý không gọi AI thêm. Câu không cần gọi AI vẫn được trả lời.'), kq)
        self.assertEqual(kq['dong'][-1], ['Khoá thử còn', '2,00 USD', 'loi'])
        self.do('đủ trần lượt gọi')
        # công ty chưa có số liệu: thẻ nói rõ, không vẽ số; số của trợ lý thiếu thì ghi chưa có
        self.dat(zalo(han_muc={'mau': False, 'co': False}, hoat_dong={}))
        self.cho("!document.querySelector('#tlz-hm .m-tro-ly-zalo-du')")
        kq = xem()
        self.assertEqual((kq['so'], kq['thanh'], kq['cau']), ('', None, [['bv-phu', 'Chưa có số liệu về tiền API.']]), kq)
        self.assertEqual([d[1] for d in kq['tl']], ['chưa có'] * 5)
        self.assertEqual(kq['goi'], [])
        # công ty không gửi hai phần mới: thẻ Hạn mức API không chiếm chỗ, thẻ Trợ lý Zalo rộng hết hàng như bản trước
        hep = kq['rong']
        self.dat(zalo())
        self.cho("!document.querySelector('#tlz-tt .m-tro-ly-zalo-so')")
        kq = xem()
        self.assertEqual((kq['an'], kq['tl'], kq['dem']), ('none', [], '2'), kq)
        self.assertGreater(kq['rong'], hep * 1.8)

        # ở trang chính: tiền xuống mức báo thì có dòng báo màu vàng; xuống mức ngừng cùng lúc trợ lý tắt thì một dòng màu đỏ nói cả hai
        LOP = "document.getElementById('bv-bao').className"
        CUOI = ' Bấm Thêm, chọn Trợ lý Zalo để xem.'
        T("location.hash='#/'")
        T("HM.bao('')")
        self.dat(zalo(han_muc=han_muc(con_lai=8.4, muc='bao')))
        self.assertEqual(T(BAO), 'Tiền API của trợ lý Zalo còn dưới 10 USD.' + CUOI)
        self.assertRegex(T(LOP), r'\bcho\b')
        self.assertNotRegex(T(LOP), r'\bloi\b')
        self.assertIn('Trợ lý Zalo: 3', T("document.getElementById('bv-them').title"))      # hai điều cần để ý, thêm một vì tiền
        self.dat(zalo(tt='tat', tu=luc - 300, han_muc=han_muc(con_lai=2.1, muc='ngung_het')))
        self.assertEqual(T(BAO), 'Trợ lý Zalo đang tắt. Tiền API của trợ lý Zalo còn dưới 3 USD.' + CUOI)
        self.assertRegex(T(LOP), r'\bloi\b')
        # tiền ổn lại rồi số dư sắp hết hạn, rồi hết hạn: mỗi lần xấu hơn một dòng báo
        self.dat(zalo(han_muc=han_muc()))
        T("HM.bao('')")
        self.dat(zalo(han_muc=han_muc(het_han=luc + 36 * 3600)))
        self.assertRegex(T(BAO), '^Tiền API của trợ lý Zalo hết hạn lúc ' + GIO + r'\.' + CUOI + '$')
        self.assertNotRegex(T(LOP), r'\bloi\b')
        self.dat(zalo(han_muc=han_muc(het_han=luc - 60)))
        self.assertEqual(T(BAO), 'Tiền API của trợ lý Zalo đã hết hạn.' + CUOI)
        self.assertRegex(T(LOP), r'\bloi\b')
        self.assertEqual(self.td.loi, [], self.td.loi)

    def test_the_chat_luong_tro_ly(self):
        """Demo 3: dưới hai thẻ của phần Tình trạng có thẻ Chất lượng trợ lý theo ngày và theo tuần. Bấm một mục thì danh sách của mục đó mở ngay
        trong thẻ; mỗi dòng chỉ có điều kiện đã che và mã mục, không có nguyên văn câu hỏi. Thẻ chỉ để xem, không gửi lệnh nào."""
        T = self.mo()
        xem = lambda: json.loads(T(CL))      # noqa: E731
        bam = lambda k: T("document.querySelector('#tlz-cl [data-khoa=\"%s\"]').click()" % k)      # noqa: E731
        GIO = r'\d\d:\d\d( ngày \d\d/\d\d)?'
        CUOI = ' Mỗi dòng chỉ ghi điều kiện và mã mục.'
        self.dat(zalo(han_muc=han_muc(), hoat_dong=HOAT, chat_luong=chat_luong()))
        T("location.hash='#/man/tro-ly-zalo'")
        self.cho("document.querySelector('#tlz-cl .tp-the')")
        kq = xem()
        # hôm nay: 41 trên 48 câu trả đúng; thanh chia bốn đoạn (đúng, chưa có, nghi sót, sai rồi); có câu bị báo sai nên thẻ đỏ; chưa mở danh sách nào
        self.assertEqual((kq['mau'], kq['cau'], kq['so'], kq['pt']), ('--mau:var(--dna-loi)', ['Trả đúng hôm nay'], '41 trên 48 câu', '85%'), kq)
        self.assertEqual(kq['thanh'], [['ok', '85.4%'], ['', '8.3%'], ['cho', '4.2%'], ['loi', '2.1%']])
        self.assertEqual(kq['ky'], ['Hôm nay*', '7 ngày'])
        self.assertEqual(kq['chip'], ['Câu hỏi 48', 'Trả đúng 41', 'Trả “chưa có” 6', 'Nghi sót 2', 'Bị báo “sai rồi” 1',
                                      'Máy công ty sập 2 lần, trợ lý tắt 19 phút', 'Lỗi đang mở 1', 'Lỗi đã sửa 3'])
        self.assertEqual((kq['tieu'], kq['dong'], kq['them']), ('', [], ''))
        # chữ và số của mỗi mục nằm chung một span: ô là flex, để rời thì khoảng cách của ô tách dấu phẩy của mục máy sập khỏi số lần
        self.assertEqual(json.loads(T("JSON.stringify([].map.call(document.querySelectorAll('#tlz-cl [data-lam=cl]'),function(b){return [].map.call(b.children,function(e){return e.tagName}).join('')}))")),
                         ['SPAN', 'ISPAN', 'ISPAN', 'ISPAN', 'ISPAN', 'SPAN', 'SPAN', 'SPAN'])
        self.assertRegex(kq['phai'], r'^cập nhật \d\d:\d\d')
        self.assertEqual(json.loads(T(CHINH)), [])                                # thẻ chỉ để xem
        self.do('chất lượng, chưa mở danh sách')

        # bấm Nghi sót: danh sách mở trong thẻ. Mỗi dòng: điều kiện (số điện thoại bị che, chữ có dấu < vẫn là chữ), kết quả và mã mục, giờ hỏi
        bam('cl-nghi_sot')
        kq = xem()
        self.assertEqual((kq['tieu'], kq['giai']), ('Nghi sót', 'Trợ lý đã trả “chưa có”, rồi tự tìm lại rộng hơn và thấy mục có thể khớp.' + CUOI))
        self.assertEqual([d[:2] for d in kq['dong']], [['Xã Mẫu Đông, ngày 30/12, phiếu cân của số •••• ••• 678, <b>đậm', 'Nghi sót · mục PC-0412'],
                                                       ['Xã Mẫu Tây', 'Nghi sót · mục (khoá đã che)']])
        for d in kq['dong']:
            self.assertRegex(d[2], '^' + GIO + '$')
        self.assertEqual((kq['cham'], kq['b'], kq['them']), (['dna-cham cho', 'dna-cham cho'], 0, ''), kq)
        self.assertIn('Nghi sót 2*', kq['chip'])
        for x in (CAU_GIA, 'Nguyên văn', SDT_GIA, KHOA_GIA, 'sk-'):
            self.assertNotIn(x, kq['chu'], x)                                     # nguyên văn câu hỏi, số điện thoại và khoá không lên màn
        self.do('nghi sót')
        # Trả "chưa có" gồm cả câu nghi sót; công ty gửi ít dòng hơn số đếm thì thẻ nói rõ
        bam('cl-chua_co')
        kq = xem()
        self.assertEqual(kq['giai'], 'Câu trợ lý trả lời là chưa có dữ liệu, gồm cả câu nghi sót.' + CUOI + ' Danh sách có 3 mục mới nhất trên 6.')
        self.assertEqual([d[1] for d in kq['dong']], ['Nghi sót · mục PC-0412', 'Nghi sót · mục (khoá đã che)', 'Trả “chưa có”'])
        self.assertEqual(kq['cham'], ['dna-cham cho', 'dna-cham cho', 'dna-cham '])
        # Câu hỏi: 20 dòng đầu, nút Xem thêm mở phần còn lại rồi biến mất, con trỏ bàn phím về mục đang chọn
        bam('cl-cau_hoi')
        kq = xem()
        self.assertEqual((len(kq['dong']), kq['them'], kq['tieu']), (20, 'Xem thêm 5 mục', 'Câu hỏi'), kq)
        self.assertEqual(kq['giai'], 'Mọi câu người dùng hỏi trợ lý.' + CUOI + ' Danh sách có 25 mục mới nhất trên 48.')
        self.assertEqual(kq['dong'][1][:2], ['Ấp Mẫu 3, ảnh hiện trường', 'Bị báo “sai rồi” · mục AH-0733'])
        self.assertEqual(kq['dong'][4][:2], ['Xã Mẫu Đông, số cân hôm nay', 'Trả đúng · mục SC-0000'])
        T("var b=document.querySelector('#tlz-cl [data-lam=cl-them]');b.focus();b.click()")
        kq = xem()
        self.assertEqual((len(kq['dong']), kq['them'], kq['tieu_diem']), (25, '', 'cl-cau_hoi'), kq)
        self.do('câu hỏi, đã xem thêm')

        # 7 ngày: số của tuần, mục đang chọn giữ nguyên, giờ có kèm ngày
        bam('ky-tuan')
        kq = xem()
        self.assertEqual((kq['ky'], kq['cau'], kq['so'], kq['pt'], kq['chip'][0]), (['Hôm nay', '7 ngày*'], ['Trả đúng trong 7 ngày qua'], '280 trên 312 câu', '90%', 'Câu hỏi 312*'), kq)
        self.assertEqual(kq['chip'][5], 'Máy công ty sập 3 lần, trợ lý tắt 41 phút')
        self.assertEqual(len(kq['dong']), 3)
        self.assertRegex(kq['dong'][0][2], r'^\d\d:\d\d ngày \d\d/\d\d$')
        self.assertTrue(kq['giai'].endswith(' Danh sách có 3 mục mới nhất trên 312.'), kq['giai'])
        bam('ky-ngay')
        # máy công ty sập: mỗi lần một dòng, có số phút trợ lý tắt; lỗi đang mở và lỗi đã sửa: điều kiện, mã, ngày mở, ngày sửa
        bam('cl-may_sap')
        kq = xem()
        self.assertEqual((kq['tieu'], kq['giai'], [d[0] for d in kq['dong']], kq['cham']),
                         ('Máy công ty sập', 'Mỗi dòng là một lần máy công ty sập.', ['Trợ lý tắt 4 phút', 'Trợ lý tắt 15 phút'], ['dna-cham cho'] * 2), kq)
        bam('cl-loi_mo')
        kq = xem()
        self.assertEqual((kq['giai'], kq['dong'][0][0], kq['cham']), ('Lỗi của trợ lý đã ghi nhận, chưa sửa xong.', 'Hỏi số cân theo tuần', ['dna-cham loi']), kq)
        self.assertRegex(kq['dong'][0][1], '^Mã L-07, mở ' + GIO + '$')
        bam('cl-loi_sua')
        kq = xem()
        self.assertEqual(([d[0] for d in kq['dong']], kq['cham']), (['Hỏi ảnh của hai xã trong một câu'] * 3, ['dna-cham ok'] * 3), kq)
        self.assertRegex(kq['dong'][0][1], r'^Mã L-01, mở \d\d:\d\d ngày \d\d/\d\d, sửa ' + GIO + '$')
        self.do('lỗi đã sửa')
        # bấm lại mục đang chọn: danh sách đóng. Bấm bằng bàn phím thì con trỏ ở lại đúng mục vừa bấm
        bam('cl-loi_sua')
        kq = xem()
        self.assertEqual((kq['tieu'], kq['dong'], [c for c in kq['chip'] if c.endswith('*')]), ('', [], []), kq)
        T("var b=document.querySelector('#tlz-cl [data-khoa=cl-sai_roi]');b.focus();b.click()")
        kq = xem()
        self.assertEqual((kq['tieu_diem'], kq['dong'][0][:2]), ('cl-sai_roi', ['Ấp Mẫu 3, ảnh hiện trường', 'Bị báo “sai rồi” · mục AH-0733']), kq)
        bam('cl-sai_roi')

        # không có câu sai rồi và lỗi đang mở, còn nghi sót và máy sập: thẻ vàng, thanh không còn đoạn đỏ; không còn gì xấu: thẻ xanh
        self.dat(zalo(chat_luong=chat_luong(so={'sai_roi': 0, 'loi_mo': 0})))
        self.cho("document.querySelector('#tlz-cl .tp-the').getAttribute('style').indexOf('dna-cho')>0")
        self.assertEqual(xem()['thanh'], [['ok', '85.4%'], ['', '8.3%'], ['cho', '4.2%']])
        self.dat(zalo(chat_luong=chat_luong(so={'sai_roi': 0, 'loi_mo': 0, 'nghi_sot': 0, 'may_sap': 0})))
        self.cho("document.querySelector('#tlz-cl .tp-the').getAttribute('style').indexOf('dna-ok')>0")
        self.assertEqual(xem()['chip'][5], 'Máy công ty sập 0 lần, trợ lý tắt 19 phút')      # máy không sập mà trợ lý vẫn tắt: số phút vẫn hiện
        # mỗi thứ xấu một mình cũng đủ đổi màu: chỉ còn lỗi đang mở thì đỏ, chỉ còn máy sập thì vàng
        self.dat(zalo(chat_luong=chat_luong(so={'sai_roi': 0})))
        self.cho("document.querySelector('#tlz-cl .tp-the').getAttribute('style').indexOf('dna-loi')>0")
        self.dat(zalo(chat_luong=chat_luong(so={'sai_roi': 0, 'loi_mo': 0, 'nghi_sot': 0})))
        self.cho("document.querySelector('#tlz-cl .tp-the').getAttribute('style').indexOf('dna-cho')>0")
        # công ty không gửi một số đếm: mục đó ghi chưa có, không ghi số 0
        self.dat(zalo(chat_luong=chat_luong(so={'nghi_sot': None})))
        self.cho("document.querySelector('#tlz-cl [data-khoa=cl-nghi_sot]').textContent.indexOf('chưa có')>0")
        self.assertEqual(xem()['chip'][3], 'Nghi sót chưa có')
        # chưa có câu hỏi nào: một câu nói rõ, không vẽ số to và thanh; máy sập 0 lần thì mục đó không kể số phút
        self.dat(zalo(chat_luong=chat_luong(so=dict.fromkeys(('cau_hoi', 'tra_dung', 'chua_co', 'nghi_sot', 'sai_roi', 'may_sap', 'phut_tat', 'loi_mo', 'loi_sua'), 0))))
        self.cho("!document.querySelector('#tlz-cl .m-tro-ly-zalo-du')")
        kq = xem()
        self.assertEqual((kq['cau'], kq['thanh'], kq['mau'], kq['chip'][5]), (['Hôm nay chưa có câu hỏi nào.'], None, '--mau:var(--dna-ok)', 'Máy công ty sập 0 lần'), kq)
        self.do('chưa có câu hỏi')
        # công ty chưa có số của tuần: bấm 7 ngày thì thẻ nói rõ, không vẽ mục nào
        self.dat(zalo(chat_luong=chat_luong(tuan={})))
        bam('ky-tuan')
        kq = xem()
        self.assertEqual((kq['cau'], kq['chip'], kq['mau'], kq['ky']), (['Chưa có số liệu cho khoảng này.'], [], '--mau:var(--dna-tat)', ['Hôm nay', '7 ngày*']), kq)
        bam('ky-ngay')
        # công ty không gửi phần này: thẻ không chiếm chỗ, phần còn lại của màn như bản trước
        self.dat(zalo())
        self.cho("getComputedStyle(document.getElementById('tlz-cl')).display==='none'")
        self.assertEqual(T("document.getElementById('tlz-canh-t').textContent"), 'Cần để ý (2)')
        self.assertEqual(json.loads(T(GUI)), [])                                  # cả bài không gửi lệnh nào về công ty
        self.assertEqual(self.td.loi, [], self.td.loi)

    def test_du_lieu_that_chi_ve_so_do_duoc(self):
        """Bản thật: công ty chỉ gửi số đo được. Màn chỉ có phần Tình trạng với ba thẻ, không có hàng chọn phần, mục Cần để ý hay nút gửi lệnh.
        Thẻ Hạn mức API có số lần gọi và tiền hôm nay của từng khoá. Thẻ Chất lượng nói rõ số nào chưa có, không ghi số 0."""
        T = self.mo()
        VAO = "document.querySelector('#bv-them-bang a[href=\"#/man/tro-ly-zalo\"]')"
        bam = lambda k: T("document.querySelector('#tlz-cl [data-khoa=\"%s\"]').click()" % k)      # noqa: E731
        xem = lambda: json.loads(T(CL))      # noqa: E731
        self.dat(that())
        T("document.getElementById('bv-them').click()")
        self.assertEqual(json.loads(T("JSON.stringify([%s.firstChild.textContent,!!%s.querySelector('.bv-dem')])" % (VAO, VAO))), ['Trợ lý Zalo', False])      # mọi thứ ổn: không có số
        T(VAO + '.click()')
        self.cho("document.querySelector('#tlz-cl .tp-the')")
        kq = json.loads(T("JSON.stringify({the:document.getElementById('tlz-the').hidden,chip:document.querySelectorAll('#tlz-the a').length,"
                          "canh:document.getElementById('tlz-canh-t').parentNode.hidden,tt:document.querySelector('#tlz-tt .bv-t').textContent,"
                          "p:document.querySelectorAll('#tlz-tt p').length,so:!!document.querySelector('#tlz-tt .m-tro-ly-zalo-so'),chu:document.getElementById('hm-man').innerText})"))
        self.assertEqual((kq['the'], kq['chip'], kq['canh'], kq['tt'], kq['p'], kq['so']), (True, 0, True, 'Đang nghe tin nhắn', 1, False), kq)
        for x in ('Dữ liệu mẫu', 'Cần để ý', 'Hỏi về các nhóm', 'Kích hoạt'):
            self.assertNotIn(x, kq['chu'], x)
        self.assertEqual(json.loads(T(CHINH)), [])
        # thẻ Hạn mức API: công ty chưa ghi ngày hết hạn nên không có chip hạn dùng; dưới tiền theo việc là số lần gọi và tiền của từng khoá
        hm = json.loads(T(THE))
        self.assertEqual((hm['mau'], hm['so'], hm['han']), ('--mau:var(--dna-ok)', '14,00 USD', None), hm)
        self.assertEqual(hm['dong'], [['Hôm nay đã dùng', '0,21 USD', ''], ['Trợ lý', '0,20 USD', 'con'], ['Đọc hợp đồng', '0,01 USD', 'con'],
                                      ['Khoá chính chủ hôm nay', '1.234 lần gọi, 0,21 USD', ''], ['Khoá thử hôm nay', '0 lần gọi, 0,00 USD', ''],
                                      ['Đủ dùng khoảng', '12 ngày', ''], ['Khoá thử còn', '487,60 USD', '']])
        # thẻ Chất lượng: ba số trợ lý chưa ghi thì "chưa có", không có số to và thanh; số đo được thì như bản đã duyệt
        kq = xem()
        self.assertEqual((kq['mau'], kq['cau'], kq['so'], kq['thanh']),
                         ('--mau:var(--dna-loi)', ['Trợ lý chưa ghi lại từng câu trả lời nên chưa có số câu hỏi, số câu trả đúng.'], '', None), kq)
        self.assertEqual(kq['chip'], ['Câu hỏi chưa có', 'Trả đúng chưa có', 'Trả “chưa có” chưa có', 'Nghi sót 1', 'Bị báo “sai rồi” 1',
                                      'Máy công ty sập 1 lần, trợ lý tắt 13 phút', 'Lỗi đang mở 1', 'Lỗi đã sửa 1'])
        bam('cl-cau_hoi')      # mục chưa có số: danh sách nói rõ, không liệt kê câu của mục khác
        kq = xem()
        self.assertEqual((kq['tieu'], kq['giai'], kq['dong'], kq['them']), ('Câu hỏi', 'Chưa có số liệu cho mục này.', [], ''), kq)
        bam('cl-chua_co')
        self.assertEqual(xem()['dong'], [])
        bam('cl-nghi_sot')
        self.assertEqual([d[:2] for d in xem()['dong']], [['Xã Mẫu Đông, loại phiếu cân, ngày 30/12/2026', 'Nghi sót · mục anh:a1, giay:g2 và 4 mục nữa']])
        bam('cl-sai_roi')
        self.assertEqual([d[:2] for d in xem()['dong']], [['Trợ lý hiểu sai câu hỏi', 'Bị báo “sai rồi” · mục 1798790000000']])
        bam('cl-may_sap')
        self.assertEqual([d[0] for d in xem()['dong']], ['Trợ lý tắt 13 phút'])
        bam('cl-loi_mo')
        kq = xem()
        self.assertEqual(kq['dong'][0][0], 'Trợ lý hiểu sai câu hỏi')
        self.assertRegex(kq['dong'][0][1], r'^Mã 1798790000000, mở \d\d:\d\d( ngày \d\d/\d\d)?$')
        self.do('bản thật')
        # công ty không đọc được số lần máy sập: mục đó ghi chưa có, không kể số phút
        ky = that()['tro_ly_zalo']['chat_luong']['ngay']
        ky = dict(ky, so={k: v for k, v in ky['so'].items() if k not in ('may_sap', 'phut_tat')})
        self.dat(that(chat_luong={'luc': time.time(), 'ngay': ky, 'tuan': ky}))
        self.cho("document.querySelector('#tlz-cl [data-khoa=cl-may_sap]').textContent.indexOf('chưa có')>0")
        self.assertEqual(xem()['chip'][5], 'Máy công ty sập chưa có')
        # sổ trợ lý chưa tạo: mục ghi chưa có, không ghi 0. Có lần sập không rõ trợ lý tắt bao lâu: còn số lần, không có tổng số phút, dòng của lần đó nói rõ
        ky = dict(ky, so={'may_sap': 2}, sap=ky['sap'] + [{'luc': time.time() - 7200}])
        self.dat(that(chat_luong={'luc': time.time(), 'ngay': ky, 'tuan': ky}))
        self.cho("document.querySelector('#tlz-cl [data-khoa=cl-may_sap]').textContent.indexOf('2 lần')>0")
        self.assertEqual(xem()['chip'][3:], ['Nghi sót chưa có', 'Bị báo “sai rồi” chưa có', 'Máy công ty sập 2 lần', 'Lỗi đang mở chưa có*', 'Lỗi đã sửa chưa có'])      # * là mục đang chọn
        bam('cl-may_sap')
        self.assertEqual([d[0] for d in xem()['dong']], ['Trợ lý tắt 13 phút', 'Chưa rõ trợ lý tắt bao lâu'])
        # tình trạng chưa rõ: thẻ chỉ nói điều công ty báo, không nói trợ lý chưa nhận được tin
        self.dat(that(tt='', lam='Máy công ty chưa kiểm được trợ lý.'))
        self.cho("document.querySelector('#tlz-tt .bv-t').textContent==='Chưa rõ tình trạng'")
        chu = T("document.getElementById('tlz-tt').innerText")
        self.assertIn('Máy công ty chưa kiểm được trợ lý.', chu)
        self.assertNotIn('chưa nhận được tin', chu)
        self.do('tình trạng chưa rõ')
        # luật chủ 01/01/2027: bàn không được xem chi phí thì công ty không gửi han_muc. Thẻ Hạn mức API không có trên màn (không vẽ, không chỉ làm mờ),
        # thẻ Trợ lý Zalo rộng hết hàng, cả màn không còn chữ nào về tiền
        khong = that()
        del khong['tro_ly_zalo']['han_muc']
        self.dat(khong)
        self.cho("!document.querySelector('#tlz-hm .tp-the')")
        kq = json.loads(T("JSON.stringify((function(){var hm=document.getElementById('tlz-hm'),tt=document.getElementById('tlz-tt'),hai=document.getElementById('tlz-hai');"
                          "return {con:hm.children.length,an:getComputedStyle(hm).display,rong:[tt.offsetWidth,hai.clientWidth],cl:!!document.querySelector('#tlz-cl .tp-the'),"
                          "chu:document.getElementById('hm-man').innerText}})())"))
        self.assertEqual((kq['con'], kq['an'], kq['cl']), (0, 'none', True), kq)
        self.assertLessEqual(abs(kq['rong'][0] - kq['rong'][1]), 1, kq)
        for x in ('Hạn mức', 'USD', 'Khoá', 'lần gọi', 'Đủ dùng', 'tiền', 'Tiền'):
            self.assertNotIn(x, kq['chu'], x)
        self.do('bàn không xem chi phí')
        # địa chỉ của một phần gửi lệnh: bàn này không có phần đó nên vẫn là phần Tình trạng, không có ô nhập hay nút chính
        T("location.hash='#/man/tro-ly-zalo/kich-hoat'")
        self.cho("document.querySelector('#tlz-tt .bv-t')")
        self.assertEqual(json.loads(T("JSON.stringify([!!document.getElementById('tlz-kh-f'),!!document.getElementById('tlz-q'),document.getElementById('tlz-the').hidden])")),
                         [False, False, True])
        self.assertEqual(json.loads(T(CHINH)), [])
        # ở trang chính: tình trạng chưa rõ không có dòng báo (chưa ai kiểm được nên không nói mất đăng nhập), nhưng vẫn là một điều cần để ý
        T("location.hash='#/'")
        T("HM.bao('')")
        self.dat(that())
        self.dat(that(tt='', lam='Máy công ty chưa gửi tình trạng mới.'))
        self.assertEqual(T(BAO), '')
        self.assertIn('Trợ lý Zalo: 1', T("document.getElementById('bv-them').title"))
        self.dat(that(tt='mat', tu=time.time() - 600, lam='Cần quét mã QR bằng Zalo trên điện thoại của trợ lý.'))
        self.assertEqual(T(BAO), 'Trợ lý Zalo mất đăng nhập. Bấm Thêm, chọn Trợ lý Zalo để xem.')
        self.assertEqual(json.loads(T(GUI)), [])                                  # cả bài không gửi lệnh nào về công ty
        self.assertEqual(self.td.loi, [], self.td.loi)


if __name__ == '__main__':
    unittest.main()
