# -*- coding: utf-8 -*-
"""B24-UX4 (lệnh anh 03/12/2026 20:09): chuyển động của Bàn Việc phản ứng theo thao tác của nhân viên, mã ở van-phong/src/ban-viec/man/_dong.js.

- Menu tài khoản có mục Hiệu ứng chuyển động: bấm thì bật / tắt (data-giam), nhớ trên máy này (localStorage bv-hieu-ung), chưa chọn thì theo Windows.
- Tấm phủ, bản sao, thẻ bay nằm riêng trong body, aria-hidden: danh sách của màn không có thêm dòng nào; tắt hiệu ứng thì không có tấm phủ nào.
- Kéo file chỉ sáng ô thả ở màn nhận file thật; dòng trợ lý bật tắt "đang làm" không bị coi là vừa xong.
- Ô tìm: chữ khớp tô sáng (mark) nhưng tên đọc ra y nguyên; không thấy thì gợi ý cách gõ khác.
- Trợ lý đang làm: dòng của trợ lý ở Hôm nay có chấm thở (lớp dang-lam).

Hai bài, cả hai mượn trình duyệt chung của chế độ giảm (mở trình duyệt mới tốn vài giây trên CI, tính vào trần 240 giây của phần bài B24,
test_b24_zz_thoi_gian); bài cần chuyển động thì giả lập "Windows không xin bớt chuyển động" trên trang đó rồi trả lại khi xong.
"""
from khung import *  # noqa: F401,F403
from test_b24_man_khung import kiem, cho_khi
import khung as K
import test_b24_ban_do as BD   # chỉ mượn hàm mở trang; import lớp vào đây thì unittest chạy lại bài của lớp đó
from test_b24_man_hang_ngay import dat

TRO_LY = ";t.song=true;t.tac_nhan=[{ten:'claude-1',viec:'Viết biên bản kho'}]"
NUT = "document.querySelector('[data-lam=\"hieu-ung\"]')"
GIAM = "document.documentElement.hasAttribute('data-giam')"
ROI = "!!document.querySelector('.dong-roi')"
# đổi danh sách Cần bạn làm rồi đọc ngay (bản sao, nếu có, được tạo trong lượt observer, trước khi lời gọi trả về)
DOI = """(function(sel){var ds=document.querySelector('[data-o="ds-viec"]'),li=ds.querySelector(sel);if(!li)return null;
  var n=ds.children.length;%s;return Promise.resolve().then(function(){var c=document.querySelector('.dong-roi');
  return {n:n,sau:ds.children.length,roi:!!c,ngoai:!!c&&!ds.contains(c),an:!!c&&c.getAttribute('aria-hidden')==='true'}})})(%r)"""
KEO = """(function(){var d=new DataTransfer();d.items.add(new File(['x'],'a.pdf',{type:'application/pdf'}));
  document.body.dispatchEvent(new DragEvent('dragover',{bubbles:true,cancelable:true,dataTransfer:d}));
  var c=document.documentElement.hasAttribute('data-keo');delete document.documentElement.dataset.keo;return c})()"""


class B24ChuyenDong(unittest.TestCase):
    mo = BD.B24BanDoManChinh.mo

    def test_hieu_ung_theo_thao_tac_va_bat_tat(self):
        self.assertTrue(K.trinh_duyet(), 'CI thiếu Chrome hay Edge: bài trình duyệt B24 HỎNG, chỉ bỏ qua khi KIEM_GIAO_DIEN=0')
        K.bat_co(self)
        url = K.ban_viec_thu(self, bo='du-man')
        t = BD.trinh_duyet_giam(self)
        t.gui('Emulation.setEmulatedMedia', features=[{'name': 'prefers-reduced-motion', 'value': 'no-preference'}])
        self.addCleanup(t.gui, 'Emulation.setEmulatedMedia', features=[])          # chạy trước khi trang chung rời đi (dọn ngược thứ tự)
        self.addCleanup(lambda: t.tinh("localStorage.removeItem('bv-hieu-ung')"))
        t.den(url + '#man=hom-nay')
        cho_khi(t, BD.DA_VE, 2000)
        dat(t, BD.SUA + BD.VAN_PHONG + TRO_LY)
        kiem(not t.tinh(GIAM) and t.tinh(NUT + ".getAttribute('aria-pressed')") == 'true',
             'Windows không xin bớt chuyển động, chưa chọn gì: hiệu ứng phải bật')
        cho_khi(t, '!' + ROI, 1000)    # bản sao của lượt dựng đầu (dữ liệu mẫu thay dữ liệu thật) tự dọn trước
        kq = t.tinh(DOI % ("var m=li.cloneNode(true);m.classList.remove('dang-lam');li.replaceWith(m)", 'li.viec.giup.dang-lam'))
        kiem(kq is not None and not kq['roi'], 'dòng trợ lý chỉ đổi lớp dang-lam mà bị coi là vừa xong (bản sao loé): %r' % kq)
        kq = t.tinh(DOI % ('li.remove()', 'li.viec:not(.rong)'))
        kiem(kq and kq['roi'] and kq['ngoai'] and kq['an'] and kq['sau'] == kq['n'] - 1,
             'dòng vừa hết việc: bản sao loé phải nằm ngoài danh sách, ẩn với máy đọc, danh sách không thêm dòng: %r' % kq)
        cho_khi(t, '!' + ROI, 1000)
        kiem(not t.tinh(ROI), 'bản sao phải tự dọn sau chuyển động (≤ 400 ms)')

        for man, nhan in (('gui', True), ('kho', False), ('hom-nay', True)):
            t.tinh("location.hash='#man=%s'" % man)
            cho_khi(t, "!document.querySelector('[data-man=\"%s\"]').hidden" % man, 1000)
            kiem(t.tinh(KEO) == nhan, 'kéo file ở màn %s: ô thả %s sáng' % (man, 'phải' if nhan else 'không được'))

        t.tinh(NUT + ".click()")
        kiem(t.tinh(GIAM) and t.tinh("localStorage.getItem('bv-hieu-ung')") == 'tat' and t.tinh(NUT + ".getAttribute('aria-pressed')") == 'false',
             'bấm Hiệu ứng chuyển động phải tắt và nhớ "tat"')
        kiem('Đang tắt' in t.tinh("document.querySelector('[data-o=\"hu-chu\"]').textContent"), 'dòng giải thích phải nói đang tắt')
        kq = t.tinh(DOI % ('li.remove()', 'li.viec:not(.rong)'))
        kiem(kq and not kq['roi'], 'tắt hiệu ứng mà vẫn có bản sao bay: %r' % kq)
        t.tinh("location.reload()")
        cho_khi(t, BD.DA_VE, 3000)
        kiem(t.tinh(GIAM), 'mở lại trang mà quên lựa chọn tắt hiệu ứng')
        t.tinh(NUT + ".click()")
        kiem(not t.tinh(GIAM) and t.tinh("localStorage.getItem('bv-hieu-ung')") == 'bat', 'bấm lần nữa phải bật lại')

    def test_tim_to_chu_khop_va_tro_ly_cham_tho(self):
        t = self.mo('giam', hash='#man=hom-nay', sua=BD.SUA + BD.VAN_PHONG + TRO_LY)
        kiem(t.tinh(GIAM), 'trình duyệt chung của chế độ giảm phải còn xin bớt chuyển động (bài trên trả lại giả lập khi xong)')
        kiem(t.tinh("!!document.querySelector('[data-o=\"ds-viec\"] li.viec.giup.dang-lam')"), 'trợ lý đang làm mà dòng của trợ lý không có chấm thở')
        t.tinh("var o=document.querySelector('[role=\"combobox\"]');o.focus();o.value='hop dong khach';o.dispatchEvent(new Event('input'))")
        kq = t.tinh("""(function(){var b=[].filter.call(document.querySelectorAll('.kq-tim li b'),function(b){return b.querySelector('mark')})[0];
          return b?{ten:b.textContent,mark:[].map.call(b.querySelectorAll('mark'),function(m){return m.textContent})}:null})()""")
        kiem(kq and kq['ten'].startswith('HD_KhachA') and kq['mark'] == ['HD', 'Khach'],
             'gõ "hop dong khach": tô HD và Khach, tên đọc ra y nguyên: %r' % kq)
        t.tinh("o.value='zzzqqq';o.dispatchEvent(new Event('input'))")
        kiem('Thử gõ ít chữ hơn' in (t.tinh("(document.querySelector('.kq-tim .goi-y')||{}).textContent") or ''), 'không thấy mà không gợi ý cách gõ khác')
