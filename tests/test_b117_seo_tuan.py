# -*- coding: utf-8 -*-
"""B117: SEO tự vận hành hằng tuần. van-phong/seo-tuan.ps1 (Task Scheduler, thứ Hai 02:37) ghi một dòng vào Nhat-ky/seo/tom-tat.jsonl;
thẻ Website & SEO hiện dòng "SEO tuần" từ dòng cuối. Script gọi claude -p có hàng rào: chỉ công cụ tệp và WebFetch, không lệnh shell."""
import re

from khung import *  # noqa: F401,F403
from thienkhu import seo_ngay as sn
from thienkhu.phong import website as ws
from test_b94_website_seo import GOC_WEB, Web

VP = os.path.join(GOC, 'van-phong')


class DongSeoTuan(unittest.TestCase):
    def test_xong_co_diem_truoc_sau_va_so_muc(self):
        self.assertEqual(sn.dong_seo_tuan({'ngay': '2026-12-21', 'trang_thai': 'xong', 'diem': 64, 'diem_truoc': 58, 'so_muc_sua': 3}),
                         'SEO tuần 21/12: điểm 64 (tuần trước 58), đã sửa 3 mục trên website.')
        self.assertEqual(sn.dong_seo_tuan({'ngay': '2026-12-16', 'trang_thai': 'khong-sua', 'diem': 58, 'diem_sau': 58, 'so_muc_sua': 0}),
                         'SEO tuần 16/12: điểm 58, không có mục nào cần sửa.')

    def test_diem_sau_khi_sua_chi_hien_khi_da_gop(self):
        ban = {'ngay': '2026-12-21', 'trang_thai': 'xong', 'diem': 64, 'diem_sau': 75, 'diem_truoc': 58, 'so_muc_sua': 9}
        self.assertEqual(sn.dong_seo_tuan(ban), 'SEO tuần 21/12: điểm 64 lên 75 sau khi sửa (tuần trước 58), đã sửa 9 mục trên website.')
        self.assertNotIn('lên 75', sn.dong_seo_tuan(dict(ban, trang_thai='build-hong')))   # PR chưa gộp: chưa lên site

    def test_mat_mang_va_loi(self):
        self.assertEqual(sn.dong_seo_tuan({'ngay': '2026-12-21', 'trang_thai': 'mat-mang'}), 'SEO tuần 21/12: bỏ qua vì mất mạng.')
        self.assertIn('bản build hỏng, PR để mở', sn.dong_seo_tuan({'ngay': '2026-12-21', 'trang_thai': 'build-hong', 'diem': 60}))
        self.assertIn('seo-tuan.log', sn.dong_seo_tuan({'ngay': '2026-12-21', 'trang_thai': 'loi'}))

    def test_sai_dang_thi_rong(self):
        for x in (None, [], {}, {'ngay': '21/12'}, {'ngay': 'x' * 10}):
            self.assertEqual(sn.dong_seo_tuan(x), '')


class TheWebsite(unittest.TestCase):
    def setUp(self):
        self.thu = os.path.join(TMP, 'b117-%d' % time.time_ns())
        os.makedirs(os.path.join(self.thu, 'seo'))
        self.p = ws.Website(os.path.join(self.thu, 'website-seo.json'), goc=lambda: GOC_WEB, lay=Web())

    def the(self):
        now = time.time()
        return self.p._the_web(self.p.kiem(None, now), now)['detail']

    def test_hien_dong_cuoi_cua_tom_tat(self):
        with open(os.path.join(self.thu, 'seo', 'tom-tat.jsonl'), 'w', encoding='utf-8') as f:
            f.write(json.dumps({'ngay': '2026-12-16', 'trang_thai': 'xong', 'diem': 58, 'so_muc_sua': 3}) + '\n')
            f.write(json.dumps({'ngay': '2026-12-21', 'trang_thai': 'xong', 'diem': 64, 'diem_truoc': 58, 'so_muc_sua': 2}) + '\n\n')
        self.assertIn('SEO tuần 21/12: điểm 64 (tuần trước 58), đã sửa 2 mục', self.the())

    def test_chua_chay_hay_tep_hong_thi_khong_co_dong(self):
        self.assertNotIn('SEO tuần', self.the())
        with open(os.path.join(self.thu, 'seo', 'tom-tat.jsonl'), 'w', encoding='utf-8') as f:
            f.write('{hong\n')
        self.assertNotIn('SEO tuần', self.the())


class HangRaoScript(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(VP, 'seo-tuan.ps1'), 'rb') as f:
            self.b = f.read()
        self.s = self.b.decode('ascii')         # PowerShell 5.1 đọc tệp không BOM theo ANSI: giữ script toàn ASCII

    def test_claude_co_rao_va_khong_co_lenh_shell(self):
        self.assertIn("'--restricted', '--strict-mcp-config'", self.s)
        tools = re.search(r"\$Tools = '([^']*)'", self.s).group(1).split(',')
        self.assertEqual(tools, ['Read', 'Glob', 'Grep', 'Edit', 'Write', 'WebFetch', 'WebSearch'])
        for cam in ('bypassPermissions', 'dangerously', 'Bash', 'PowerShell'):
            self.assertNotIn(cam, re.search(r'\$ThamSo = @\((.*?)\)\n', self.s, re.S).group(1))
        self.assertIn("$Model = 'claude-opus-5-5'", self.s)
        self.assertIn('RedirectStandardInput', self.s)          # lời dặn qua stdin, không trên dòng lệnh

    def test_khoa_mat_mang_va_pham_vi_sua(self):
        self.assertIn('seo-tuan.khoa', self.s)
        self.assertIn("'mat-mang'", self.s)
        self.assertIn(r"$ChoSua = '^(src/|public/|next\.config\.js$)'", self.s)
        self.assertNotIn('--admin', self.s)                     # không gộp vượt luật bảo vệ nhánh
        # PowerShell 5.1 đưa cả mảng JSON đi như một đối tượng: không trải ra thì không bao giờ thấy Vercel xanh
        self.assertRegex(self.s, r"Lenh gh @\('pr', 'checks', .*\| ConvertFrom-Json \| ForEach-Object \{ \$_ \} \| Where-Object \{ \$_\.name -eq 'Vercel' \}")
        self.assertNotIn('push origin master', self.s)

    def test_b142_stderr_lenh_ngoai_khong_nem_loi(self):
        # 21/12: git push đã lên nhưng dòng 'remote: ...' trên stderr bị PowerShell 5.1 (Stop) ném thành lỗi, log chỉ có "error: remote:"
        ham = re.search(r'function Lenh\(.*?\n}\n', self.s, re.S).group(0)
        ngoai = self.s.replace(ham, '')
        self.assertNotRegex(ngoai, r'2>(&1|\$null)')            # mọi lệnh ngoài có stderr đi qua Lenh
        self.assertIn("foreach ($lan in 1, 2)", self.s)          # push thử lại một lần
        self.assertIn('Ghi-Log "git push try $lan exit ${LASTEXITCODE}: $script:LenhLoi"', self.s)
        ps = shutil.which('powershell')
        if not ps:
            self.skipTest('không có PowerShell')
        kich = ("$ErrorActionPreference = 'Stop'\n" + ham +
                "$o = Lenh cmd @('/c', 'echo remote: dong 1 1>&2 & echo remote: dong 2 1>&2 & echo ra & exit 3')\n"
                "Write-Output \"ma=$LASTEXITCODE ra=$o loi=$script:LenhLoi\"\n")
        with tempfile.TemporaryDirectory() as d:
            tep = os.path.join(d, 'k.ps1')
            with open(tep, 'w', encoding='ascii') as f:
                f.write(kich)
            r = subprocess.run([ps, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', tep], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.stdout.split(), 'ma=3 ra=ra loi=remote: dong 1 | remote: dong 2'.split(), r.stderr)

    def test_loi_dan_co_du_cho_dien(self):
        with open(os.path.join(VP, 'seo-tuan-loi-dan.md'), encoding='utf-8') as f:
            loi = f.read()
        for k in ('{{URL}}', '{{NGAY}}', '{{AUDIT}}', '{{KET_QUA}}', '{{TRUOC_BAO_CAO}}', '{{TRUOC_DIEM}}', '{{NHANH}}'):
            self.assertIn(k, loi)
            self.assertIn(k, self.s)
        self.assertIn('bỏ qua vì thiếu thông tin thật', loi)     # tự làm hết, nhưng không bịa
        self.assertIn('Không bịa giá', loi)
        self.assertIn('Cấm đăng số năm kinh nghiệm, sản lượng (tấn) hay số khách hàng khi chưa có nguồn thật', loi)  # B191
        self.assertIn('BV Đa khoa An Giang, MM Mega Market', loi)  # B191: đối tác thật, giữ nguyên
        for k in ('diem_muc', 'diem_sau', 'diem_muc_sau'):        # điểm trước/sau từng mục vào tom-tat.jsonl
            self.assertIn(k, loi)
            self.assertIn('$Kq.' + k, self.s)
        self.assertIn('$Truoc.diem_muc', self.s)
        self.assertIn('$Truoc.diem_sau', self.s)                  # tuần này so với điểm sau khi sửa của tuần trước


if __name__ == '__main__':
    unittest.main()
