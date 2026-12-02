# -*- coding: utf-8 -*-
"""Hai trang Bàn Việc vẽ khoá `claude` của /api/state (spec 025, quickstart ca 45; FR-005, FR-028; E3).

Hai trang dùng chung một khối mã vẽ, nằm giữa dấu `/* claude-ve: đầu */` và `/* claude-ve: cuối */` trong trang đã dựng
(`van-phong/index.html` trang cũ, `van-phong/ban-viec.html` trang mới). Bài chạy khối đó bằng Node (không trình duyệt,
không mạng; máy không có Node thì phần đó bỏ qua) và đọc thẳng mã trang cho chốt 423, lệnh gửi và nhịp hỏi."""
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CU = os.path.join(GOC, 'van-phong', 'index.html')
MOI = os.path.join(GOC, 'van-phong', 'ban-viec.html')
NODE = shutil.which('node')
DAU, CUOI = '/* claude-ve: đầu */', '/* claude-ve: cuối */'

MAN_CHO_CAI = 'Bàn Việc đang cài Claude Code cho bạn. Cài xong sẽ tới bước Đăng nhập Claude.'
MAN_CHAN = 'Công ty đã cấp cho bạn một tài khoản Claude. Đăng nhập để trợ lý làm việc cho bạn.'
CAU_DAN = ('Một cửa sổ đen của Claude sẽ mở cùng trình duyệt. Bạn đăng nhập trong trình duyệt. Nếu trình duyệt hiện một mã, '
           'chép mã đó dán vào cửa sổ đen rồi bấm Enter.')
NUT_DN, NUT_NHAN, NUT_THU = 'Đăng nhập Claude', 'Chưa có tài khoản Claude? Nhắn người điều hành', 'Thử lại'
CHUA_DN = 'Claude chưa đăng nhập hoặc đã hết hạn: trợ lý tạm nghỉ. Bấm Đăng nhập Claude để bật lại.'
NEN = 'Bàn Việc đang cài Claude Code trong nền. Bạn cứ làm việc như thường.'


def doc(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


def khoi(p):
    s = doc(p)
    i, j = s.find(DAU), s.find(CUOI)
    return s[i:j + len(CUOI)] if 0 <= i < j else ''


def cl(**k):
    d = {'buoc': '', 'phan_tram': 0, 'loi': '', 'cau': '', 'chan': '', 'nhac': '', 'nhac_ma': '', 'ban': '', 'xac_minh': '',
         'co': False, 'dang_nhap': 'khong-ro', 'da_cap': False, 'dang_mo_dang_nhap': False, 'nut': []}
    d.update(k)
    return d


KICH = {
    'cho-cai': (cl(buoc='tai', phan_tram=45, cau='Đang tải Claude Code: 45%', chan='cho-cai', da_cap=True, nut=['nhan-dieu-hanh']), {'nut': True, 'the': True}),
    'chan': (cl(buoc='xong', cau='Chưa thấy đăng nhập Claude. Bấm Đăng nhập Claude để thử lại.', chan='dang-nhap', co=True, dang_nhap='khong',
                da_cap=True, nut=['dang-nhap', 'nhan-dieu-hanh']), {'nut': True, 'the': False}),
    'nhac': (cl(buoc='xong', co=True, dang_nhap='khong', nhac=CHUA_DN, nhac_ma='chua-dang-nhap', nut=['dang-nhap', 'nhan-dieu-hanh']), {'nut': True}),
    'loi': (cl(buoc='loi-cai', loi='mat-mang', nhac='Chưa cài được Claude Code vì máy không vào được mạng. Kiểm mạng rồi bấm Thử lại.',
               nhac_ma='mat-mang', nut=['thu-lai']), {'nut': True}),
    'khoa': ({'buoc': 'tai', 'phan_tram': 12, 'cau': 'Đang tải Claude Code: 12%', 'nhac': NEN, 'nhac_ma': 'dang-cai-nen'}, {'nut': False}),
    'khoa-loi': ({'buoc': 'loi-cai', 'phan_tram': 0, 'cau': '', 'nhac': 'Máy <b>x</b> & y', 'nhac_ma': 'cai-hong'}, {'nut': False}),
    'thoat': (cl(buoc='xong', co=True, dang_nhap='khong', nhac='<img src=x onerror=1> & "a"', nhac_ma='chua-dang-nhap', nut=['dang-nhap']), {'nut': True}),
    'yen': (cl(buoc='xong', co=True, dang_nhap='co', da_cap=True, ban='2.1.330'), {'nut': True}),
    'rong': (None, {'nut': True}),
}

CHAY = r"""
const fs = require('fs'), vm = require('vm');
const src = fs.readFileSync(process.argv[2], 'utf8'), kich = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const ctx = {}; vm.createContext(ctx);
vm.runInContext(src + '\n;this.__ve = claudeVe; this.__nhanh = claudeNhanh;', ctx);
const ra = {};
for (const k of Object.keys(kich)) { const [c, o] = kich[k]; ra[k] = { ve: ctx.__ve(c, o), nhanh: ctx.__nhanh(c) }; }
process.stdout.write(JSON.stringify(ra));
"""


class TrangClaude(unittest.TestCase):
    """Ca 45: đọc thẳng mã hai trang đã dựng."""

    def test_hai_trang_co_khoi_ve_chung(self):
        a, b = khoi(CU), khoi(MOI)
        self.assertTrue(a, 'trang cũ chưa có khối vẽ Claude')
        self.assertEqual(a, b, 'hai trang phải dùng đúng một khối vẽ')
        for cau in (MAN_CHO_CAI, MAN_CHAN, CAU_DAN, NUT_DN, NUT_NHAN, NUT_THU):
            self.assertIn(cau, a)

    def test_hai_trang_co_cho_ve(self):
        for p in (CU, MOI):
            s = doc(p)
            self.assertIn('id="claude-man"', s, p)
            self.assertIn('id="claude-nhac"', s, p)

    def test_trang_xu_ly_423_va_lenh_chi_gui_ten(self):
        for p in (CU, MOI):
            s = doc(p)
            self.assertIn('/api/claude', s, p)
            self.assertIn('423', s, p)
            self.assertRegex(s, r"/api/claude['\"]\s*,\s*\{\s*lenh\s*:", p)

    def test_trang_cu_ve_claude_ca_tren_man_khoa(self):
        s = doc(CU)
        i, j = s.find('claudeXem()'), s.find('if(khoaDang)return')
        self.assertGreater(i, 0, 'trang cũ chưa gọi claudeXem')
        self.assertLess(i, j, 'claudeXem phải chạy trước khi màn khoá dừng vẽ')
        self.assertRegex(s, r'setTimeout\(\s*poll\s*,\s*2000\s*\)', 'trang cũ hỏi trạng thái 2 giây một lần')

    def test_trang_moi_hoi_nhanh_khi_dang_cai_hay_chan(self):
        s = doc(MOI)
        self.assertRegex(s, r'setInterval\(\s*\(\)\s*=>\s*\{\s*if\s*\(\s*claudeNhanh\([^)]*\)\s*\)\s*tai\(\)\s*;?\s*\}\s*,\s*2000\s*\)')
        self.assertRegex(s, r'setInterval\(\s*tai\s*,\s*5000\s*\)', 'nhịp cũ giữ nguyên')
        # B34: thẻ khoá nằm ngay trên trang mới; lúc thẻ che trang, màn Claude không được che thẻ (không nút, như màn khoá trang cũ)
        self.assertRegex(s, r'if \(veCua\(t\)\) \{[^}]*veClaude\(true\)')
        self.assertIn('nut: !khoa', s)


@unittest.skipUnless(NODE, 'máy không có Node')
class TrangClaudeNode(unittest.TestCase):
    """Ca 45: chạy khối vẽ bằng Node trên từng trạng thái."""

    @classmethod
    def setUpClass(cls):
        cls.ra = {}
        th = tempfile.mkdtemp()
        try:
            for ten, p in (('cu', CU), ('moi', MOI)):
                k = khoi(p)
                if not k:
                    continue
                ma, kb, js = (os.path.join(th, ten + x) for x in ('.js', '.json', '-chay.js'))
                for duong, chu in ((ma, k), (kb, json.dumps(KICH, ensure_ascii=False)), (js, CHAY)):
                    with open(duong, 'w', encoding='utf-8') as f:
                        f.write(chu)
                r = subprocess.run([NODE, js, ma, kb], capture_output=True, text=True, encoding='utf-8', timeout=60)
                cls.ra[ten] = json.loads(r.stdout) if r.returncode == 0 else r.stderr
        finally:
            shutil.rmtree(th, ignore_errors=True)

    def moi_trang(self):
        for ten in ('cu', 'moi'):
            ra = self.ra.get(ten)
            self.assertIsInstance(ra, dict, '%s: %s' % (ten, ra))
            yield ten, ra

    def test_man_cho_cai(self):
        for ten, ra in self.moi_trang():
            v = ra['cho-cai']['ve']
            self.assertIn(MAN_CHO_CAI, v['man'], ten)
            self.assertIn('Đang tải Claude Code: 45%', v['man'], ten)
            self.assertIn('45', v['man'], ten)
            self.assertIn('data-cl="nhan-dieu-hanh"', v['man'], ten)
            self.assertIn(NUT_NHAN, v['man'], ten)
            self.assertIn('data-cl-the', v['man'], ten)
            self.assertNotIn('data-cl="dang-nhap"', v['man'], ten)
            self.assertNotIn('<input', v['man'], ten)
            self.assertTrue(ra['cho-cai']['nhanh'], ten)

    def test_man_chan(self):
        for ten, ra in self.moi_trang():
            v = ra['chan']['ve']
            for cau in (MAN_CHAN, NUT_DN, CAU_DAN, NUT_NHAN, 'Chưa thấy đăng nhập Claude.'):
                self.assertIn(cau, v['man'], ten)
            self.assertLess(v['man'].find(NUT_DN), v['man'].find(CAU_DAN), ten)
            self.assertNotIn('data-cl-the', v['man'], ten)
            self.assertNotIn('<input', v['man'], ten)
            self.assertEqual(v['nhac'], '', ten)
            self.assertTrue(ra['chan']['nhanh'], ten)

    def test_thanh_nhac_co_nut(self):
        for ten, ra in self.moi_trang():
            v = ra['nhac']['ve']
            self.assertEqual(v['man'], '', ten)
            self.assertIn(CHUA_DN, v['nhac'], ten)
            self.assertIn('data-cl="dang-nhap"', v['nhac'], ten)
            self.assertIn('data-cl="nhan-dieu-hanh"', v['nhac'], ten)
            self.assertFalse(ra['nhac']['nhanh'], ten)
            v = ra['loi']['ve']
            self.assertIn('data-cl="thu-lai"', v['nhac'], ten)
            self.assertIn(NUT_THU, v['nhac'], ten)

    def test_man_khoa_tien_trinh_va_nhac_khong_nut(self):
        for ten, ra in self.moi_trang():
            v = ra['khoa']['ve']
            self.assertEqual(v['man'], '', ten)
            self.assertIn(NEN, v['nhac'], ten)
            self.assertIn('Đang tải Claude Code: 12%', v['tin'], ten)
            for k in ('khoa', 'khoa-loi'):
                for o in ra[k]['ve'].values():
                    self.assertNotIn('data-cl', o, ten)
                    self.assertNotIn('<button', o, ten)
            self.assertTrue(ra['khoa']['nhanh'], ten)

    def test_thoat_chu(self):
        for ten, ra in self.moi_trang():
            s = json.dumps(ra['thoat']['ve']) + json.dumps(ra['khoa-loi']['ve'])
            self.assertNotIn('<img', s, ten)
            self.assertNotIn('<b>', s, ten)
            self.assertIn('&lt;img', s, ten)

    def test_yen_thi_khong_ve(self):
        for ten, ra in self.moi_trang():
            for k in ('yen', 'rong'):
                v = ra[k]['ve']
                self.assertEqual((v['man'], v['nhac']), ('', ''), ten + k)
                self.assertFalse(ra[k]['nhanh'], ten + k)


if __name__ == '__main__':
    unittest.main()
