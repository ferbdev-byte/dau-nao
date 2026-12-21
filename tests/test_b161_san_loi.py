# -*- coding: utf-8 -*-
"""B161: bốn lỗi giao diện tìm được khi rà app Host mới (trang máy chủ phục vụ ở /, bản mô phỏng và trực tiếp) trong trình duyệt không cửa sổ.

1. Màn Cần để ý in chữ "null" khi không có ghi chú mức thấp: replaceChildren gốc của DOM biến null thành chữ.
2. Màn Nhật ký hiện mã loại thô (file_add, an_giang, task...) ở cột "ai" và ở chip lọc.
3. Màn Phòng ban dồn chi tiết nhiều dòng của phòng (Giao Việc, Kỹ Năng gửi "\\n") thành một dòng.
4. Công ty mẫu: thử khôi phục đã đạt mà màn Máy chủ vẫn ghi "chờ thử khôi phục đạt mới chạy" (thiếu lần sao lưu kế tiếp).
Phần tĩnh chạy mọi nơi; phần trình duyệt mở trang thật (thời gian thật, không WebGL) bằng khung.TrinhDuyet."""
import glob
import re

from khung import *  # noqa: F401,F403

SRC = os.path.join(HERE, 'src')


def doc(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


class Tinh(unittest.TestCase):

    def test_dom_goc_khong_nhan_null(self):
        """Lỗi 1: không chỗ nào đưa "x ? y : null" thẳng vào append, replaceChildren... của DOM (hàm h() của app mới thì bỏ null, DOM gốc thì không)."""
        sai = []
        for f in glob.glob(os.path.join(SRC, 'js', '*.js')) + glob.glob(os.path.join(SRC, 'host-moi', '**', '*.js'), recursive=True):
            s = doc(f)
            for m in re.finditer(r'[:?]\s*(null|undefined)\b(?=\s*[,)])', s):
                i, d = m.start(), 0
                while i > 0:          # lùi tới dấu mở ngoặc của lời gọi đang chứa giá trị này
                    i -= 1
                    if s[i] in ')]}':
                        d += 1
                    elif s[i] in '([{':
                        if d == 0:
                            break
                        d -= 1
                if s[i] == '(' and re.search(r'\.(append|prepend|replaceChildren|before|after|replaceWith)\s*$', s[max(0, i - 40):i]):
                    sai.append('%s:%d' % (os.path.relpath(f, SRC), s.count('\n', 0, m.start()) + 1))
        self.assertEqual(sai, [])

    def test_nhat_ky_co_ten_moi_loai(self):
        """Lỗi 2: mọi loại sự kiện máy chủ phát (emit) và công ty mẫu phát đều có tên tiếng Việt; toà có sẵn lấy tên từ trạng thái."""
        nk = doc(os.path.join(SRC, 'host-moi', 'man', 'nhat-ky.js'))
        co = set(re.findall(r'(\w+):\'', re.search(r'const NK_LOAI=\{(.*?)\};', nk, re.S).group(1)))
        phat = set()
        for f in glob.glob(os.path.join(HERE, 'thienkhu', '**', '*.py'), recursive=True):
            phat |= set(re.findall(r"""\bemit\(\s*['"]([a-z_]+)['"]""", doc(f)))
        phat |= set(re.findall(r"'(file_(?:add|mod|del))'", doc(os.path.join(HERE, 'thienkhu', 'may_chu', 'quet.py'))))
        phat |= set(re.findall(r"\bsu\('([a-z_]+)'", doc(os.path.join(SRC, 'host-moi', 'man', 'mo-phong.js'))))
        self.assertIn('file_add', phat)
        self.assertEqual(sorted(phat - co - {'backup', 'report', 'sync'}), [])      # ba toà có sẵn: tên từ s.toa

    def test_chi_tiet_giu_xuong_dong(self):
        """Lỗi 3: màn Phòng ban giữ xuống dòng ở chi tiết của phòng."""
        hm = doc(os.path.join(HERE, 'host-moi.html'))
        self.assertIn('.m-c .pb-ct{white-space:pre-line}', hm)
        self.assertIn('<span class="hm-mo pb-ct">', hm)


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(trinh_duyet(), 'không có Chrome, Chromium hay Edge trên máy này')
class TrinhDuyetThat(unittest.TestCase):

    def setUp(self):      # mỗi bài một hồ sơ trình duyệt: app Host mới lưu lựa chọn trong trình duyệt, trang chính đọc lại
        self.T = TrinhDuyet('khong-webgl', '1366x768')
        self.addCleanup(self.T.dong)

    def cho(self, js, han=15):
        """Chạy js tới khi trả về giá trị khác rỗng (trang thật, đồng hồ thật), quá hạn thì trả giá trị cuối."""
        het, v = time.time() + han, None
        while time.time() < het:
            v = self.T.tinh(js)
            if v:
                return v
            time.sleep(0.3)
        return v

    def test_host_moi_mo_phong(self):
        T = self.T
        T.den(BASE + '/host-moi?mo-phong=1')
        self.assertTrue(self.cho('!!(window.HM&&HM.api.trang())'))
        T.tinh("location.hash='#/man/can-de-y'")
        chu = self.cho("(document.querySelector('.cv-watch')||{}).textContent||''")
        self.assertIn('Đây là số liệu ví dụ', chu)                     # công ty mẫu: chỉ có mục "nên xem", không có ghi chú mức thấp
        self.assertNotIn('null', chu)                                     # lỗi 1
        T.tinh("location.hash='#/man/nhat-ky'")
        ai = self.cho("[...document.querySelectorAll('#hm-man-noi .hm-nk td')].map(e=>e.textContent).join('|')+'|'"
                      "+[...document.querySelectorAll('[data-loc] button')].map(e=>e.textContent).join('|')")
        self.assertIn('Giao việc', ai)
        self.assertEqual(re.findall(r'\b(?:task|file_new|standup)\b', ai), [])     # lỗi 2: không còn mã thô
        T.tinh("location.hash='#/man/may-chu'")
        mc_ = self.cho("(t=>t.includes('Sao lưu tự động')?t:'')(document.getElementById('hm-man-noi').innerText)")
        self.assertIn('Sao lưu tự động, lần kế tiếp', mc_)              # lỗi 4
        self.assertNotIn('chờ thử khôi phục đạt mới chạy', mc_)
        # lỗi 3: ô chi tiết của phòng giữ xuống dòng
        self.assertEqual(T.tinh("(()=>{const d=document.createElement('div');d.className='m-c';d.innerHTML='<span class=\"hm-mo pb-ct\">a</span>';"
                                "document.body.append(d);const w=getComputedStyle(d.firstChild).whiteSpace;d.remove();return w})()"), 'pre-line')


if __name__ == '__main__':
    unittest.main()
