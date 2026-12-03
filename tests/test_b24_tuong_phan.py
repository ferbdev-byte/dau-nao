# -*- coding: utf-8 -*-
"""B24 (T015): ngôn ngữ thiết kế của giao diện mới Bàn Việc, quét tĩnh van-phong/src/ban-viec/.

- Màu theo DNA chung (B24-DNA, lệnh 03/12/2026 04:46): token ở van-phong/src/css/dna.css (của B38, một nền tối), đạt WCAG 2.2 AA (FR-046).
  vo.css và man/*.css của Bàn Việc (trang viết lại ở B45) không có token hay mã màu riêng, chỉ đọc var(--dna-*); --mau là màu nhóm của một
  thẻ hay nút, bao giờ cũng trỏ về một token DNA. Cách tính tỉ lệ chép từ specs/028-b24-lam-lai-ui-tram/thiet-ke/bang-chung/tuong-phan.py.
- Không confirm(, alert(, prompt( (FR-020 CHK003; R-10); không đọc location.search (R-14); không @font-face; chỉ Segoe UI và Consolas
  (FR-035); không chữ nào của chu-cam.txt (E11).
- Không địa chỉ http(s):// ra ngoài. Ngoại lệ DUY NHẤT: https://www.openstreetmap.org/copyright trong thẻ <a target="_blank" rel="noopener">
  của man/an-giang.js (research R-17; analyze-3 E31).
- Không tên công ty viết cứng (FR-035; analyze-3 E32): tên đọc lúc chạy bằng ast từ van_phong_trong() của tram/giao_dien.py.
- Tài nguyên trang nạp (trang dựng xong, cộng thư viện nếu trang gọi) không quá 2 MB (FR-047, E15).
"""
import re
import unicodedata

from khung import *  # noqa: F401,F403
import khung as K

BAN_VIEC = os.path.join(GOC, 'van-phong', 'src', 'ban-viec')
MAU = os.path.join(GOC, 'tests', 'mau-giao-dien')
OSM = 'https://www.openstreetmap.org/copyright'
PHONG_DUOC = {'Segoe UI', 'Consolas', 'sans-serif', 'monospace', 'inherit'}
DNA = os.path.join(GOC, 'van-phong', 'src', 'css', 'dna.css')
# (chữ, nền, mức cần) theo tên token DNA; 4,5 cho chữ (1.4.3); 3 cho viền ô nhập, vòng tiêu điểm, biểu tượng (1.4.11).
# --dna-mo chỉ là chữ trên --dna-nen; trên thẻ nó là viền ô nhập (3:1), chữ phụ trên thẻ dùng --dna-chu2.
CAP = [('dna-chu', 'dna-nen', 4.5), ('dna-chu', 'dna-the', 4.5), ('dna-chu', 'dna-the2', 4.5), ('dna-chu', 'dna-nen2', 4.5),
       ('dna-chu2', 'dna-nen', 4.5), ('dna-chu2', 'dna-the', 4.5), ('dna-chu2', 'dna-the2', 4.5), ('dna-chu2', 'dna-nen2', 4.5),
       ('dna-mo', 'dna-nen', 4.5), ('dna-mo', 'dna-the', 3), ('dna-mo', 'dna-the2', 3), ('dna-nen', 'dna-chu', 4.5),
       ('dna-ok', 'dna-the', 4.5), ('dna-cho', 'dna-the', 4.5), ('dna-loi', 'dna-the', 4.5)] +       [('dna-p%d' % i, b, 4.5) for i in range(1, 9) for b in ('dna-nen', 'dna-the')] + [('dna-nen', 'dna-p%d' % i, 4.5) for i in range(1, 9)]


def setUpModule():
    getattr(K, 'bat_dau_b24', lambda: None)()


def kenh(c):
    c = c / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def sang(hexs):
    h = hexs.lstrip('#')
    if len(h) == 3:
        h = ''.join(x * 2 for x in h)
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * kenh(r) + 0.7152 * kenh(g) + 0.0722 * kenh(b)


def ti_le(a, b):
    la, lb = sang(a), sang(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def can_thu_muc(tc):
    tc.assertTrue(os.path.isdir(BAN_VIEC), 'chưa có van-phong/src/ban-viec/ (giao diện mới, PR B24-1b)')


def cac_tep(duoi=('.css', '.html', '.js')):
    ra = {}
    for goc, _, tep in os.walk(BAN_VIEC):
        for t in sorted(tep):
            if t.endswith(duoi):
                p = os.path.join(goc, t)
                with open(p, encoding='utf-8') as f:
                    ra[os.path.relpath(p, BAN_VIEC).replace(os.sep, '/')] = f.read()
    return ra


def token(css, chon):
    """Biến --x: #màu trong khối có đúng bộ chọn chon (khối đầu tiên)."""
    m = re.search(r'(?:^|[}\s])' + re.escape(chon) + r'\s*\{([^{}]*)\}', css)
    if not m:
        return None
    return {k: v.strip() for k, v in re.findall(r'--([\w-]+)\s*:\s*(#[0-9A-Fa-f]{3,6})\b', m.group(1))}


def dia_chi_ngoai(chu, tep):
    """Mọi địa chỉ http(s):// không về 127.0.0.1, trừ ngoại lệ OSM đúng chỗ, đúng thẻ."""
    sai = []
    for m in re.finditer(r'https?://[^\s\'"<>)`]+', chu):
        u = m.group(0)
        if re.match(r'https?://127\.0\.0\.1(?::\d+)?(?:/|$)', u):
            continue
        if u == OSM and tep == 'man/an-giang.js':
            the = chu[chu.rfind('<a', 0, m.start()):chu.find('>', m.end()) + 1]
            if the.startswith('<a') and 'target="_blank"' in the and re.search(r'rel="[^"]*\bnoopener\b', the):
                continue
        sai.append('%s: %s' % (tep, u))
    return sai


def bo_dau(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn').replace('đ', 'd').replace('Đ', 'D')


def ten_cong_ty_viet_san():
    """Giá trị name, org mà van_phong_trong() viết sẵn, đọc bằng ast (bài không tự viết tên công ty)."""
    with open(os.path.join(GOC, 'tram', 'giao_dien.py'), encoding='utf-8') as f:
        cay = ast.parse(f.read())
    ham = next(n for n in ast.walk(cay) if isinstance(n, ast.FunctionDef) and n.name == 'van_phong_trong')
    ra = set()
    for n in ast.walk(ham):
        if isinstance(n, ast.Dict):
            for k, v in zip(n.keys, n.values):
                if isinstance(k, ast.Constant) and k.value in ('name', 'org') and isinstance(v, ast.Constant) and isinstance(v.value, str):
                    ra.add(v.value)
    return ra


def khop_ten(chu, ten):
    """Các tên (có dấu hay bỏ dấu, không phân biệt hoa thường) có mặt trong chu."""
    c = bo_dau(chu).lower()
    return sorted(t for t in ten if bo_dau(t).lower() in c)


class B24TuongPhan(unittest.TestCase):

    def test_token_dna_dat_wcag_aa(self):
        with open(DNA, encoding='utf-8') as f:
            tk = token(f.read(), ':root')
        self.assertTrue(tk, 'thiếu bộ token :root của dna.css')
        sai = []
        for a, b, can in CAP:
            if a not in tk or b not in tk:
                sai.append('dna.css thiếu --%s hay --%s' % (a, b))
            elif ti_le(tk[a], tk[b]) < can:
                sai.append('--%s %s / --%s %s = %.2f:1, cần %.1f' % (a, tk[a], b, tk[b], ti_le(tk[a], tk[b]), can))
        self.assertEqual(sai, [])

    def test_nen_tron_token_van_dat_aa(self):
        """Nền trộn một màu nhấn vào token nền, color-mix(in srgb,var(--X) N%,var(--dna-nen|the|nen2|the2)): chữ chính và chữ phụ trên nền đó vẫn
        đạt 4,5:1. X là một token DNA có mã màu, hay --mau (màu nhóm): khi đó thử với mọi màu nhấn và màu trạng thái của DNA."""
        with open(DNA, encoding='utf-8') as f:
            tk = token(f.read(), ':root')
        tron = lambda a, b, o: '#' + ''.join('%02x' % round(o * int(a[i:i + 2], 16) + (1 - o) * int(b[i:i + 2], 16)) for i in (1, 3, 5))
        nhom = sorted(k for k in tk if re.match(r'dna-(?:p\d|ok|cho|loi|tat)$', k))
        self.assertGreaterEqual(len(nhom), 12, nhom)
        thay, sai = 0, []
        for tep, chu in cac_tep(('.css',)).items():
            for x, pt, nen in re.findall(r'color-mix\(in srgb,var\(--([\w-]+)\) (\d+)%,var\(--(dna-(?:nen2?|the2?))\)\)', chu):
                thay += 1
                if x != 'mau' and x not in tk:
                    sai.append('%s: trộn --%s không phải token màu của DNA' % (tep, x))
                    continue
                for p in (nhom if x == 'mau' else [x]):
                    m = tron(tk[p], tk[nen], int(pt) / 100)
                    sai += ['%s: %s %s%% trên --%s = %s, --%s %.2f:1' % (tep, p, pt, nen, m, c, ti_le(tk[c], m))
                            for c in ('dna-chu', 'dna-chu2') if ti_le(tk[c], m) < 4.5]
        self.assertTrue(thay, 'không còn nền trộn nào: bài này hết việc, xoá đi')
        self.assertEqual(sai, [])

    def test_kieu_ban_viec_chi_doc_token_dna(self):
        """vo.css và man/*.css: không token tự đặt mang màu, không mã màu #…, rgb(, hsl(; màu nào cũng là var(--dna-*) (B24-DNA).
        Bóng và lớp phủ đen rgba(0,0,0,…) được phép: không phải màu của DNA. --mau (màu nhóm của thẻ, nút, nhãn; README của ban-viec) là biến
        duy nhất không mang tiền tố dna-, và ở CSS, HTML hay JS nó chỉ được đặt bằng var(--dna-…)."""
        can_thu_muc(self)
        sai = []
        for tep, chu in cac_tep(('.css',)).items():
            chu = re.sub(r'/\*.*?\*/', '', chu, flags=re.S)
            sai += ['%s: token màu riêng --%s' % (tep, m) for m in re.findall(r'--([\w-]+)\s*:\s*(?:#|rgb|hsl)', chu)]
            sai += ['%s: mã màu %s' % (tep, m) for m in re.findall(r'#[0-9A-Fa-f]{3,8}\b|\b(?:rgb|hsl)a?\((?!0,\s*0,\s*0,)[^)]*\)', chu)]
            sai += ['%s: var(--%s) không phải token DNA' % (tep, m) for m in re.findall(r'var\(--(?!dna-)([\w-]+)', chu)
                    if m != 'mau' and re.search(r'--' + re.escape(m) + r'\s*:\s*(?:#|rgb|hsl|var\(--dna-(?:nen|the|vien|chu|mo|ok|cho|loi|tat|p\d))', chu)]
        for tep, chu in cac_tep().items():       # JS ghép chuỗi: "--mau:'+NUT[i].mau" thì xét các giá trị mau:'…' của chính tệp đó
            gt = re.findall(r'--mau\s*:\s*([^;}"\']*)', chu) + re.findall(r"(?<![-\w])mau:'([^']*)'", chu)
            sai += ['%s: --mau đặt bằng %r, không phải var(--dna-…)' % (tep, g) for g in gt if g and not g.startswith('var(--dna-')]
        self.assertEqual(sai, [], 'Bàn Việc chỉ đọc màu từ dna.css')

    def test_tu_kiem_cach_tinh_tuong_phan(self):
        self.assertAlmostEqual(ti_le('#1F1F1F', '#FFFFFF'), 16.48, places=1)
        self.assertAlmostEqual(ti_le('#FFFFFF', '#0958D9'), 6.16, places=1)
        self.assertLess(ti_le('#8C8C8C', '#FFFFFF'), 4.5)

    def test_khong_hop_he_thong_khong_tham_so_trang_khong_phong_ngoai(self):
        can_thu_muc(self)
        sai = []
        for tep, chu in cac_tep().items():
            for mau, ly_do in ((r'\b(?:confirm|alert|prompt)\s*\(', 'hộp hỏi của trình duyệt (dùng HM.hoi)'), (r'location\.search', 'đọc tham số trang'),
                               (r'URLSearchParams', 'đọc tham số trang'), (r'@font-face', 'phông tải về'), (r'@import', 'kiểu tải về')):
                sai += ['%s: %s' % (tep, ly_do) for _ in re.findall(mau, chu)]
            for v in re.findall(r'font-family\s*:\s*([^;}]*)', chu) + re.findall(r'--phong[\w-]*\s*:\s*([^;}]*)', chu):
                for p in v.split(','):
                    p = p.strip().strip('"\'').strip()
                    if p and p not in PHONG_DUOC and not p.startswith('var('):
                        sai.append('%s: phông %s' % (tep, p))
            for v in re.findall(r'(?<![\w-])font\s*:\s*([^;}]*)', chu):
                if not re.search(r'(var\(--(?:phong|dna-font|dna-mono)[\w-]*\)|inherit)\s*$', v.strip()):
                    sai.append('%s: font: %s (họ phông phải là var(--dna-font), var(--dna-mono) hay var(--phong…))' % (tep, v.strip()))
        self.assertEqual(sai, [])

    def test_khong_chu_cam(self):
        can_thu_muc(self)
        with open(os.path.join(MAU, 'chu-cam.txt'), encoding='utf-8') as f:
            cam = [d.rstrip('\n').split('\t')[0] for d in f if d.strip() and not d.startswith('# ')]
        self.assertGreater(len(cam), 0)
        sai = ['%s: %s' % (tep, c) for tep, chu in cac_tep().items() for c in cam if c in chu]
        self.assertEqual(sai, [], 'chữ kỹ thuật FR-022 trong mã giao diện mới')

    def test_khong_dia_chi_ngoai(self):
        can_thu_muc(self)
        sai = [x for tep, chu in cac_tep().items() for x in dia_chi_ngoai(chu, tep)]
        self.assertEqual(sai, [])

    def test_tu_kiem_dia_chi_ngoai(self):
        dung = '<a href="%s" target="_blank" rel="noopener">OpenStreetMap</a>' % OSM
        self.assertEqual(dia_chi_ngoai(dung, 'man/an-giang.js'), [])
        self.assertEqual(dia_chi_ngoai("fetch('http://127.0.0.1:1/api/state')", 'ui.js'), [])
        self.assertEqual(len(dia_chi_ngoai(dung + ' https://tile.openstreetmap.org/1/1/1.png', 'man/an-giang.js')), 1, 'thêm một địa chỉ ngoài khác: HỎNG')
        self.assertEqual(len(dia_chi_ngoai(dung, 'ui.js')), 1, 'ngoại lệ OSM chỉ ở man/an-giang.js')
        self.assertEqual(len(dia_chi_ngoai('<a href="%s">OSM</a>' % OSM, 'man/an-giang.js')), 1, 'thiếu target="_blank" rel="noopener": HỎNG')

    def test_khong_ten_cong_ty_viet_cung(self):
        can_thu_muc(self)
        ten = ten_cong_ty_viet_san()
        self.assertTrue(ten, 'không đọc được name, org của van_phong_trong()')
        chu = dict(('src/ban-viec/' + t, c) for t, c in cac_tep().items())
        with open(os.path.join(GOC, 'tram', 'hop.py'), encoding='utf-8') as f:
            chu['tram/hop.py'] = f.read()
        from test_b24_chu_python import chu_tram, cong_cu
        m = cong_cu()
        kho = m.Kho((), m.doc_loai_tru())          # loai-tru: tên thiết bị đồng bộ của máy chủ, không hiện cho nhân viên (FR-021)
        chu['tram/*.py (chữ người đọc)'] = '\n'.join(b['chu'] for b in chu_tram(m) if not kho.tru(b))
        sai = ['%s: %s' % (t, ' / '.join(khop_ten(c, ten))) for t, c in chu.items() if khop_ten(c, ten)]
        self.assertEqual(sai, [], 'tên công ty lấy từ org của /api/state (cong_khai), không viết cứng')

    def test_tu_kiem_tim_ten_cong_ty(self):
        ten = ten_cong_ty_viet_san()
        mot = sorted(ten)[0]
        self.assertTrue(khop_ten('title = "%s"' % bo_dau(mot).upper(), ten), 'bản bỏ dấu, chữ hoa vẫn bị bắt')
        self.assertEqual(khop_ten('Bàn Việc', ten), [])

    def test_tai_nguyen_trang_khong_qua_2mb(self):
        can_thu_muc(self)
        p = os.path.join(HERE, 'ban-viec.html')
        with open(p, encoding='utf-8') as f:
            html = f.read()
        tong, ds = os.path.getsize(p), ['ban-viec.html']
        for t in set(re.findall(r'<script src="/([\w.-]+)"', html)):          # B45: trang là một tệp; còn gọi thư viện nào thì tính cả vào
            q = os.path.join(HERE, 'vendor', t)
            self.assertTrue(os.path.isfile(q), 'trang gọi /%s mà vendor/ không có' % t)
            tong += os.path.getsize(q)
            ds.append(t)
        print('\nTài nguyên trang mới: %.0f KB (%s)' % (tong / 1024, ', '.join(sorted(ds))), file=sys.stderr)
        self.assertLessEqual(tong, 2 * 1024 * 1024)
