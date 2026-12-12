# -*- coding: utf-8 -*-
"""B88: các màn phụ của Bàn Việc theo kiểu trang chính, ở khổ 1366x768.

Mỗi màn (Bộ phận, Xin tài liệu, Máy này, Phiên bản, Duyệt tài liệu, một bài Hướng dẫn) với dữ liệu mẫu: không kéo ngang, chữ đủ lớn,
chỗ bấm đủ cao, không chữ nào tràn ra ngoài khung nhìn, chữ của dữ liệu đều có mặt. Kèm vài điểm riêng của từng màn: thanh ba bước,
bản đang chạy sáng, nhóm theo ngày, nút Bỏ khỏi kho chỉ hiện khi rê chuột, mục lục sáng mục đang đọc."""
import json
import time

from khung import *  # noqa: F401,F403
import giao_dien
import ho_so
from test_ban_viec_moi import DO

NOW = time.time()
BO_PHAN = [
    {'ma': 'ke-toan', 'ten': 'Kế toán', 'nguoi': ['NhanvienD', 'Hoa', 'NhanvienE'], 'duyet': ['Cường', 'Hoa', 'Thảo'], 'loai': ['Sổ quỹ', 'Công nợ', 'Hoá đơn']},
    {'ma': 'kinh-doanh', 'ten': 'Kinh doanh', 'nguoi': ['Bình', 'Tuấn', 'Ngọc', 'Phúc'], 'duyet': ['Bình'], 'loai': ['Hợp đồng', 'Báo giá']},
    {'ma': 'kho-bai', 'ten': 'Kho bãi', 'nguoi': ['Dũng', 'Sơn'], 'duyet': [], 'loai': ['Phiếu cân', 'Biên bản giao hàng']},
    {'ma': 'nhan-su', 'ten': 'Nhân sự', 'nguoi': [], 'duyet': [], 'loai': []},
]
XIN = {'ten': 'NhanvienD', 'bp': 'ke-toan', 'sep': True, 'han_ngay': 7, 'bo_phan': BO_PHAN,
       'can_chia': [{'ma': 'x1', 'ten': 'Hợp đồng mua bán 0457.docx', 'bp_ten': 'Kế toán', 'nguoi': 'Bình', 'gmail': 'binh@vi-du.vn', 'luc': NOW - 3600, 'tt': 'dong-y', 'ly': 'Đối chiếu công nợ'}],
       'can_go': [],
       'can_duyet': [{'ma': 'x2', 'ten': 'Sổ quỹ tháng 11.xlsx', 'bp_ten': 'Kế toán', 'nguoi': 'Tuấn', 'luc': NOW - 7200, 'tt': 'cho', 'ly': 'Cần số chi tháng 11', 'giu': 'Hoa'}],
       'cua_toi': [{'ma': 'x3', 'ten': 'Báo giá thép tháng 12.pdf', 'bp_ten': 'Kinh doanh', 'giu': 'Ngọc', 'luc': NOW - 86400, 'tt': 'dong-y', 'han': NOW + 6 * 86400, 'chia': True},
                   {'ma': 'x5', 'ten': 'Biên bản giao hàng 0457.pdf', 'bp_ten': 'Kho bãi', 'giu': 'Dũng', 'luc': NOW - 3 * 86400, 'tt': 'tu-choi', 'ly_tc': 'Đã có bản mới hơn', 'ai': 'Dũng'}],
       'nhat_ky': []}


class XinGia:
    def hoi(self, lenh, b):
        return {}

    def xem(self):
        return {'ds': XIN, 'tra': {}, 'cho': [], 'kenh': True}

    def tom(self):
        return {'duyet': 1, 'chia': 1, 'go': 0, 'cua': [['x3', 'dong-y'], ['x5', 'tu-choi']]}


DUYET = {'ds': [{'tep': 't1', 'sha': 'a1', 'ten': 'Hop-dong-mua-ban-0457.docx', 'ban': 'Bình', 'n': 2, 'tu': NOW - 600, 'xem': [], 'khac': []},
                {'tep': 't2', 'sha': 'a2', 'ten': 'So-quy-thang-11.xlsx', 'ban': 'Hoa', 'n': 1, 'tu': NOW - 86400 * 3, 'xem': [], 'khac': []}],
         'so_lay': [{'ten': 'Bao-gia-thep-thang-12.pdf', 'ban': 'Ngọc', 'luc': NOW - 4000, 'cach': 'duoc-duyet'}]}
SEP = {'sep': True, 'gui': [], 'kho': [{'ma': 's2', 'ten': 'Mau-hop-dong-2026.docx', 'luc': NOW - 86400 * 4}], 'tra': {}, 'nhan': []}

# chữ có mặt trong màn (textContent: không bị đổi hoa bởi kiểu chữ)
CO = {'bo-phan': ('Kế toán', 'Kinh doanh', 'Bộ phận của bạn', 'Chưa có ai: chỉ sếp duyệt', 'Phiếu cân'),
      'xin-tai-lieu': ('Xin xem tài liệu của bộ phận khác', 'File chỉ đi qua Google Drive'),
      'may-nay': ('Kết nối', 'Chuẩn bị máy', 'Google Drive', 'Trợ lý', 'Thử bỏ file'),
      'phien-ban': ('Bản đang chạy', 'Mỗi bản đổi gì', 'Đang chạy'),
      'duyet': ('Hop-dong-mua-ban-0457.docx', 'So-quy-thang-11.xlsx', 'Hôm nay', 'Mau-hop-dong-2026.docx', 'Bỏ khỏi kho', 'Bao-gia-thep-thang-12.pdf'),
      'huong-dan/xin-tai-lieu': ('Trong bài này',)}
# phần tử có chữ riêng mà mép trái hay phải nằm ngoài khung nhìn (chữ bị cắt mất)
TRAN = r"""(function(){var w=innerWidth;return JSON.stringify([].filter.call(document.querySelectorAll('#hm-man *'),function(e){
  if(!e.offsetParent||e.closest('[hidden],svg'))return false;if(![].some.call(e.childNodes,function(n){return n.nodeType===3&&n.textContent.trim()}))return false;
  var r=e.getBoundingClientRect();return r.width>0&&(r.left<-1||r.right>w+1)}).map(function(e){return e.tagName+':'+e.textContent.trim().slice(0,24)}))})()"""


class B88KhuGiaoDien(unittest.TestCase):
    def test_man_phu_o_1366(self):
        url = ban_viec_thu(self, 'du-man')
        giao_dien.S['xin_tl'] = XinGia()
        cu_d, cu_s = giao_dien._duyet_xem, ho_so.doc_sep_day
        giao_dien._duyet_xem = lambda: dict(DUYET, tra=[])
        ho_so.doc_sep_day = lambda tm: SEP
        self.addCleanup(lambda: (setattr(giao_dien, '_duyet_xem', cu_d), setattr(ho_so, 'doc_sep_day', cu_s)))
        td = TrinhDuyet('thuong', '1366x768')
        self.addCleanup(td.dong)
        td.den(url + '#/')
        T = td.tinh

        def cho(js, giay=30):
            het = time.time() + giay
            while not T(js):
                self.assertLess(time.time(), het, js)
                time.sleep(0.05)

        cho("!!document.querySelector('#hm-chinh .bd-pb')")
        T("(function(){var x=document.querySelector('dialog [value=bo]');x&&x.click();return 1})()")
        T("document.getElementById('bv').classList.add('tinh')")          # tắt hiệu ứng: đo đúng chỗ cuối
        for man, chu in CO.items():
            T("location.hash='#/man/%s'" % man)
            cho("!document.getElementById('hm-man').hidden&&document.getElementById('hm-man').textContent.indexOf(%s)>=0" % json.dumps(chu[0]))
            time.sleep(0.4)
            rong = json.loads(T("JSON.stringify([document.documentElement.scrollWidth,innerWidth,document.getElementById('hm-man').scrollWidth,document.getElementById('hm-man').clientWidth])"))
            self.assertLessEqual(rong[0], rong[1], man + ': trang kéo ngang')
            self.assertLessEqual(rong[2], rong[3], man + ': màn kéo ngang')
            self.assertEqual(json.loads(T(TRAN)), [], man + ': chữ tràn ra ngoài khung nhìn')
            kq = json.loads(T(DO + '("#hm-man")'))
            self.assertEqual(kq['nho'], [], man + ': chữ nhỏ hơn 16 px')
            # ô chọn của màn Duyệt nằm trong nhãn cao 44 px (B59): chỗ bấm là cả nhãn, đo nhãn thay cho ô
            self.assertEqual([x for x in kq['thap'] if not x.startswith('INPUT.m-duyet-chon:')], [], man + ': chỗ bấm thấp hơn 44 px')
            self.assertEqual(T("[].filter.call(document.querySelectorAll('.m-duyet-chon-o'),function(e){return e.offsetHeight<44}).length"), 0, man)
            nd = T("document.getElementById('hm-man').textContent")
            for x in chu:
                self.assertIn(x, nd, man)
            if man == 'bo-phan':      # lưới hai cột ở 1366; bộ phận của bạn nổi bật; bấm thẻ thì danh sách người trượt ra
                self.assertEqual(T("getComputedStyle(document.querySelector('.m-bp-luoi')).gridTemplateColumns.split(' ').length"), 2)
                self.assertEqual(T("document.querySelectorAll('.m-bp-the.cua').length"), 1)
                T("document.querySelectorAll('.m-bp-mo')[1].click()")
                cho("document.querySelectorAll('.m-bp-the.mo .m-bp-ct').length===1")
                self.assertIn('Tuấn', T("document.querySelector('.m-bp-the.mo .m-bp-ct').textContent"))
            elif man == 'may-nay':
                self.assertEqual(T("document.querySelectorAll('#mn-tien .tp-buoc>li').length"), 3)
                self.assertEqual(T("document.querySelectorAll('#mn-noi .tp-so>div').length>=1"), True)
            elif man == 'phien-ban':
                self.assertEqual(T("document.querySelectorAll('.m-pb-ban.dang').length"), 1)
                self.assertEqual(T("document.querySelectorAll('.m-pb-ban li>svg.m-pb-ic').length>0"), True)
            elif man == 'duyet':
                self.assertEqual(T("document.querySelectorAll('#d-ds .m-duyet-ngay').length"), 2)
                self.assertEqual(T("document.querySelectorAll('#d-ds li[data-tep]>svg.tp-loai').length"), 2)
                self.assertEqual(T("document.querySelectorAll('#d-sd .m-duyet-an').length"), 1)
            elif man.startswith('huong-dan'):     # mục đầu sáng; cuộn hết bài thì mục cuối sáng
                self.assertEqual(T("document.querySelectorAll('#hd-mluc [aria-current]').length"), 1)
                T("var p=document.getElementById('hm-man');p.scrollTop=p.scrollHeight")
                cho("(function(){var b=document.querySelectorAll('#hd-mluc button');return b[b.length-1].getAttribute('aria-current')==='location'})()")
                self.assertEqual(T("document.querySelectorAll('#hd-mluc [aria-current]').length"), 1)


if __name__ == '__main__':
    unittest.main()
