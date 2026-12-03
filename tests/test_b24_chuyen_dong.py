# -*- coding: utf-8 -*-
"""B24-UX4 (lệnh anh 03/12/2026 20:09): chuyển động của Bàn Việc phản ứng theo thao tác của nhân viên, mã ở van-phong/src/ban-viec/man/_dong.js.

- Menu tài khoản có mục Hiệu ứng chuyển động: bấm thì bật / tắt (data-giam), nhớ trên máy này (localStorage bv-hieu-ung), chưa chọn thì theo Windows.
- Tấm phủ, bản sao, thẻ bay nằm riêng trong body, aria-hidden: danh sách của màn không có thêm dòng nào; tắt hiệu ứng thì không có tấm phủ nào.
- Ô tìm: chữ khớp tô sáng (mark) nhưng tên đọc ra y nguyên; không thấy thì gợi ý cách gõ khác.
- Trợ lý đang làm: dòng của trợ lý ở Hôm nay có chấm thở (lớp dang-lam).
"""
from khung import *  # noqa: F401,F403
from test_b24_man_khung import kiem, cho
import test_b24_ban_do as BD   # chỉ mượn hàm mở trang; import lớp vào đây thì unittest chạy lại bài của lớp đó


class B24ChuyenDong(unittest.TestCase):
    mo = BD.B24BanDoManChinh.mo

    def test_bat_tat_hieu_ung_nho_tren_may(self):
        t = self.mo('thuong', sua=BD.SUA + BD.VAN_PHONG)
        nut = "document.querySelector('[data-lam=\"hieu-ung\"]')"
        kiem(t.tinh("!document.documentElement.hasAttribute('data-giam')") and t.tinh(nut + ".getAttribute('aria-pressed')") == 'true',
             'Windows không xin bớt chuyển động, chưa chọn gì: hiệu ứng phải bật')
        t.tinh(nut + ".click()")
        kiem(t.tinh("document.documentElement.hasAttribute('data-giam')") and t.tinh("localStorage.getItem('bv-hieu-ung')") == 'tat'
             and t.tinh(nut + ".getAttribute('aria-pressed')") == 'false', 'bấm Hiệu ứng chuyển động phải tắt và nhớ "tat"')
        kiem('Đang tắt' in t.tinh("document.querySelector('[data-o=\"hu-chu\"]').textContent"), 'dòng giải thích phải nói đang tắt')
        t.tinh("location.reload()")
        cho(t, 1500)
        kiem(t.tinh("document.documentElement.hasAttribute('data-giam')"), 'mở lại trang mà quên lựa chọn tắt hiệu ứng')
        t.tinh(nut + ".click()")
        kiem(not t.tinh("document.documentElement.hasAttribute('data-giam')") and t.tinh("localStorage.getItem('bv-hieu-ung')") == 'bat',
             'bấm lần nữa phải bật lại')
        t.tinh("localStorage.removeItem('bv-hieu-ung')")

    def test_dong_vua_het_viec_chi_la_ban_sao_nam_de(self):
        t = self.mo('thuong', sua=BD.SUA + BD.VAN_PHONG)
        t.tinh("location.hash='#man=hom-nay'")
        cho(t, 300)
        kq = t.tinh("""(function(){var ds=document.querySelector('[data-o="ds-viec"]'),li=ds.querySelector('li.viec:not(.rong)'),n=ds.children.length;
          li.remove();return new Promise(function(r){setTimeout(function(){var c=document.querySelector('.dong-roi');
          r({n:n,sau:ds.children.length,roi:!!c,ngoai:!!c&&!ds.contains(c),an:!!c&&c.getAttribute('aria-hidden')==='true'})},30)})})()""")
        kiem(kq['roi'] and kq['ngoai'] and kq['an'] and kq['sau'] == kq['n'] - 1,
             'dòng vừa hết việc: bản sao loé phải nằm ngoài danh sách, ẩn với máy đọc, danh sách không thêm dòng: %r' % kq)
        cho(t, 600)
        kiem(not t.tinh("!!document.querySelector('.dong-roi')"), 'bản sao phải tự dọn sau chuyển động (≤ 400 ms)')
        t.tinh("document.querySelector('[data-lam=\"hieu-ung\"]').click()")
        t.tinh("document.querySelector('[data-o=\"ds-viec\"] li.viec:not(.rong)').remove()")
        cho(t, 30)
        kiem(not t.tinh("!!document.querySelector('.dong-roi')"), 'tắt hiệu ứng mà vẫn có bản sao bay')
        t.tinh("localStorage.removeItem('bv-hieu-ung')")

    def test_tim_to_chu_khop_ten_van_nguyen_va_goi_y(self):
        t = self.mo('giam', sua=BD.SUA + BD.VAN_PHONG)
        t.tinh("var o=document.querySelector('[role=\"combobox\"]');o.focus();o.value='hop dong khach';o.dispatchEvent(new Event('input'))")
        kq = t.tinh("""(function(){var b=[].filter.call(document.querySelectorAll('.kq-tim li b'),function(b){return b.querySelector('mark')})[0];
          return b?{ten:b.textContent,mark:[].map.call(b.querySelectorAll('mark'),function(m){return m.textContent})}:null})()""")
        kiem(kq and kq['ten'].startswith('HD_KhachA') and kq['mark'] == ['HD', 'Khach'],
             'gõ "hop dong khach": tô HD và Khach, tên đọc ra y nguyên: %r' % kq)
        t.tinh("o.value='zzzqqq';o.dispatchEvent(new Event('input'))")
        kiem('Thử gõ ít chữ hơn' in (t.tinh("(document.querySelector('.kq-tim .goi-y')||{}).textContent") or ''), 'không thấy mà không gợi ý cách gõ khác')

    def test_tro_ly_dang_lam_co_cham_tho(self):
        t = self.mo('giam', sua=BD.SUA + BD.VAN_PHONG + ";t.song=true;t.tac_nhan=[{ten:'claude-1',viec:'Viết biên bản kho'}]")
        t.tinh("location.hash='#man=hom-nay'")
        cho(t, 300)
        kiem(t.tinh("!!document.querySelector('[data-o=\"ds-viec\"] li.viec.giup.dang-lam')"), 'trợ lý đang làm mà dòng của trợ lý không có chấm thở')
