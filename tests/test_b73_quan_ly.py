# -*- coding: utf-8 -*-
"""B73: màn Quản lý của Bàn Việc. Đóng ngăn bên phải là sạch: màn không chạy lại hoạt cảnh vào (lỗi "bóng": cả màn mờ đi, trang chính
lộ ra phía sau), không còn lớp mờ, không còn gì chặn bấm. Thử trong trình duyệt thật với hiệu ứng đang bật, đủ ba cách đóng."""
from khung import *  # noqa: F401,F403
from unittest import mock

from thienkhu import bang_quan_ly as bql
import test_b65_giao_viec as b65
from test_b65_giao_viec import T0
import test_giao_dien as gd
from test_ban_viec_moi import BOC
from test_b62_responsive import GIAO_QL, DUYET, HAI_KHUNG

# sau khi đóng: hoạt cảnh còn chạy trên màn, độ mờ của màn, ngăn và lớp mờ đã ẩn chưa, chỗ mép phải có còn bị ngăn hay lớp mờ che không
XEM = ("(function(){var m=document.getElementById('hm-man'),e=document.elementFromPoint(innerWidth-30,innerHeight/2);"
       "return JSON.stringify({chay:m.getAnimations().filter(function(a){return a.playState==='running'}).map(function(a){return a.animationName}),"
       "mo:getComputedStyle(m).opacity,ngan:document.getElementById('ql-ngan').hidden,nen:document.getElementById('ql-mo-nen').hidden,"
       "che:!!(e&&e.closest('#ql-ngan,#ql-mo-nen'))})})()")
SACH = {'chay': [], 'mo': '1', 'ngan': True, 'nen': True, 'che': False}
# thẻ xác nhận mẫu của lệnh đọc việc (giao_doc): máy đề xuất Bình
DOC = {'doc': {'tieu_de': 'Soạn báo giá nhôm', 'khach': '', 'loai': '', 'han': '', 'ghi_chu': '', 'ro': True},
       'de_xuat': {'chon': 'Bình', 'ung_vien': [{'ten': 'Bình', 'ly_do': 'Đang có 2 việc'}], 'khac': []}, 'trung': []}


class NguoiDayDu(b65.Nen):
    """Dòng người của bảng tổng quan đủ cho ngăn người: bản Bàn Việc đang chạy, mảng phụ trách và loại việc làm được (sơ đồ người)."""

    def test_ban_phu_trach_va_loai_viec(self):
        lan = next(p for p in self.sd['nguoi'] if p['ten'] == 'NhanvienD')
        lan['phu_trach'] = {'khach': ['Thép A'], 'giay_to': ['Hợp đồng'], 'khu_vuc': []}
        may = {'NhanvienD': {'luc': T0 - 60, 'mo': True, 'drive': None, 'giup': None, 'ban': 120},
               'NhanvienA': {'luc': T0, 'mo': False, 'drive': None, 'giup': None, 'ban': 118}, 'Admin': {'luc': T0, 'mo': True, 'drive': None, 'giup': None, 'ban': 121}}
        r = {p['ten']: p for p in bql.tong_quan(self.so, self.sd, may, [], self.now)['nguoi']}
        self.assertEqual(r['NhanvienD']['ban'], 120)
        self.assertEqual(r['Nhân viên A']['ban'], 121)                                # hai máy: bản mới nhất
        self.assertEqual(r['Nhân viên E']['ban'], 0)                                  # chưa có bàn kể: 0, trang ghi "chưa rõ"
        self.assertEqual(r['NhanvienD']['phu_trach'], {'khach': ['Thép A'], 'giay_to': ['Hợp đồng'], 'khu_vuc': []})
        self.assertEqual(r['NhanvienD']['lam_duoc'], [x['ten'] for x in self.sd['loai_viec'] if 'NhanvienD' in x['nguoi']])
        self.assertTrue(r['NhanvienD']['lam_duoc'])

    def test_may_ke_ban_tu_may_nay(self):
        """may-nay.json của bàn (hop_thu.may_nay) có bản đang chạy: _may đưa vào dòng của bàn."""
        mn = {'may': 'PC-NHANVIEND', 'ban': 120, 'thay': True, 'luc': T0, 'van_de': []}
        with mock.patch.object(mc.giao_nguoi, 'cac_ban', return_value=['NhanvienD']), mock.patch.object(mc.giao_nguoi, 'luc_ban', return_value={'NhanvienD': T0}), \
                mock.patch.object(hop_thu, 'may_nay', return_value=mn), mock.patch.object(hop_thu, 'can_giup', return_value=None), \
                mock.patch.object(mc.ban, 'drive_ban', return_value=None):
            self.assertEqual(mc.giao_nguoi._may(self.sd, T0)['NhanvienD']['ban'], 120)


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class DongNgan(unittest.TestCase):

    def cho(self, js, han=10):
        het = time.time() + han
        while not self.td.tinh('!!(' + js + ')'):
            if time.time() > het:
                self.fail('chờ quá %d giây: %s' % (han, js))
            time.sleep(0.05)

    def mo_quan_ly(self):
        url = ban_viec_thu(self, 'du-man')
        td = self.td = TrinhDuyet('thuong', '1366x768')
        self.addCleanup(td.dong)
        td.den(url)
        td.tinh("localStorage.setItem('bv-hd','1');localStorage.removeItem('hm-hieu-ung')")      # hiệu ứng bật: lỗi chỉ có khi màn có hoạt cảnh vào
        td.tai_lai()
        self.cho("document.querySelector('#bd-sao .bd-nut')")
        td.tinh(BOC)
        td.tinh('window.__them=%s;HM.api.hoiNgay().then(function(){return 1})' % json.dumps({'giao': GIAO_QL, 'duyet': DUYET}, ensure_ascii=False))
        td.tinh("location.hash='#/man/quan-ly'")
        self.cho("document.querySelector('.m-ql-ng')&&document.querySelector('.m-ql-v')")
        self.cho("!document.getElementById('hm-man').getAnimations().some(function(a){return a.playState==='running'})")      # hoạt cảnh vào màn đã xong
        return td

    def ngan(self, ten):
        """Mở ngăn của một người, trả chữ trong ngăn (khoảng trắng đã gọn)."""
        self.td.tinh("document.querySelector('[data-lam=ql-mo][data-ng=%s]').click()" % json.dumps(ten, ensure_ascii=False))
        self.cho("!document.getElementById('ql-ngan').hidden&&document.getElementById('ql-ngan-t').textContent===%s" % json.dumps(ten, ensure_ascii=False))
        return ' '.join(self.td.tinh("document.getElementById('ql-ngan-than').innerText").split())

    def test_ngan_nguoi_tra_loi_duoc_ngay(self):
        """Ngăn người: người này đang thế nào (Bàn Việc, lần cuối thấy, phiên bản, Drive bằng lời thường, việc theo nhóm, mảng phụ trách) và
        tôi làm gì được với họ (Giao việc cho người này, Xem việc của người này). Người chưa cài Bàn Việc: nói rõ lý do và bước tiếp."""
        td = self.mo_quan_ly()
        chi = self.ngan('Chi')
        for x in ('Đang tắt', 'Thấy lần cuối', 'Phiên bản 25', 'Google Drive Sẵn sàng', '4 đang giữ', '1 trễ hạn', 'Trễ hạn', 'Xác nhận số dư với Thép Việt',
                  'Đang làm', 'Làm được Báo giá, Công nợ', 'Khách phụ trách Nhôm Tân Á', 'Giao việc cho người này', 'Xem việc của người này'):
            self.assertIn(x, chi)
        self.assertIn('Vừa xong Báo cáo tồn kho tháng 11', self.ngan('Em'))
        dung = self.ngan('Dung')
        self.assertIn('Chờ nhận Đối chiếu công nợ tháng 11', dung)
        self.assertIn('Máy chưa thấy thư mục công ty.', dung)                       # nấc Drive đang kẹt, nói bằng lời thường
        giang = self.ngan('Giang')
        for x in ('chưa cài Bàn Việc', 'chưa nhận tin nhắn', 'người điều hành cài'):
            self.assertIn(x, giang)
        for x in ('Giao việc cho người này', 'Xem việc của người này', 'Thấy lần cuối'):
            self.assertNotIn(x, giang)
        self.ngan('Chi')
        td.tinh("document.querySelector('#ql-ngan [data-lam=ql-xem-viec]').click();" + HAI_KHUNG)
        self.assertTrue(td.tinh("document.getElementById('ql-ngan').hidden&&document.querySelector('.m-ql-chip[data-k=nguoi][data-v=Chi]').getAttribute('aria-pressed')==='true'"))
        self.assertEqual(td.tinh("[].map.call(document.querySelectorAll('#ql-bang .m-ql-v-ai'),function(e){return e.textContent}).filter(function(x){return x.indexOf('Chi')<0}).length"), 0)
        self.ngan('Chi')
        td.tinh("document.querySelector('#ql-ngan a[href^=\"#/man/giao/\"]').click()")
        self.cho("location.hash==='#/man/giao/Chi'&&document.getElementById('g-cho')")
        self.assertIn('Chi', td.tinh("document.getElementById('g-cho').textContent"))
        # đọc việc xong (máy giả trả thẻ xác nhận đề xuất Bình), người chọn sẵn vẫn là Chi ở ô Hay người khác
        td.tinh("var F=window.fetch;window.fetch=function(u,o){return String(u).indexOf('/api/giao-viec')>=0&&String((o||{}).body).indexOf('giao_doc')>=0"
                "?Promise.resolve(new Response(%s,{status:200,headers:{'Content-Type':'application/json'}})):F.apply(this,arguments)};"
                "document.getElementById('g-chu').value='Soạn báo giá nhôm';document.querySelector('[data-lam=g-doc]').click()" % json.dumps(json.dumps(DOC, ensure_ascii=False), ensure_ascii=False))
        self.cho("document.querySelector('[name=khac]')")
        self.assertEqual(td.tinh("document.querySelector('[name=khac]').value"), 'Chi')
        self.assertEqual(td.loi, [], td.loi)

    def test_bo_cuc_theo_mat_nguoi_quan_ly(self):
        """Thứ nhìn đầu tiên là thứ phải làm: thẻ Cần bạn quyết đứng trước bản đồ, cột Trễ hạn đứng đầu bảng việc, người có việc trễ hay
        máy cần giúp đứng đầu lưới người, người chưa cài Bàn Việc gom thành một hàng gọn ở cuối."""
        td = self.mo_quan_ly()
        self.assertTrue(td.tinh("document.getElementById('ql-k-can').getBoundingClientRect().left<document.querySelector('.m-ql-sao').getBoundingClientRect().left"))
        self.assertEqual(td.tinh("document.querySelector('#ql-bang .m-ql-cot h3').textContent.replace(/\\d+$/,'')"), 'Trễ hạn')
        self.assertEqual(td.tinh("[].map.call(document.querySelectorAll('#ql-ng .m-ql-ng'),function(e){return e.dataset.ng}).join('|')"), 'Bình|Chi|Dung|Nhân viên A|Em')
        self.assertEqual(td.tinh("[].map.call(document.querySelectorAll('#ql-ng .m-ql-ngc'),function(e){return e.dataset.ng}).join('|')"), 'Giang')
        self.assertIn('Chưa cài Bàn Việc', td.tinh("document.querySelector('#ql-ng .m-ql-chua').textContent"))
        self.assertEqual(td.loi, [], td.loi)

    def test_dong_la_sach(self):
        td = self.mo_quan_ly()
        mo = {'người': "document.querySelector('.m-ql-ng').click()", 'việc': "document.querySelector('.m-ql-v').click()"}
        dong = {'nút Đóng': "document.querySelector('#ql-ngan [data-lam=ql-dong]').click()", 'bấm ra ngoài': "document.getElementById('ql-mo-nen').click()", 'Esc': ''}
        for loai, js_mo in mo.items():
            for cach, js_dong in dong.items():
                td.tinh(js_mo)
                self.cho("!document.getElementById('ql-ngan').hidden")
                if not js_dong:
                    td.phim('Escape')      # phím thật: Esc chỉ đóng ngăn, màn Quản lý vẫn ở lại (vỏ cũng nghe Esc để về trang chính)
                td.tinh((js_dong or '0') + ';' + HAI_KHUNG)
                self.assertEqual(td.tinh("location.hash"), '#/man/quan-ly', 'đóng ngăn %s bằng %s mà rời màn Quản lý' % (loai, cach))
                self.assertEqual(json.loads(td.tinh(XEM)), SACH, 'mở ngăn %s rồi đóng bằng %s' % (loai, cach))
        self.assertEqual(td.loi, [], td.loi)
