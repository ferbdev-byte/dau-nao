# -*- coding: utf-8 -*-
"""B24 (T015): ngôn ngữ thiết kế của giao diện mới Bàn Việc, quét tĩnh van-phong/src/ban-viec/.

- Màu theo DNA chung (B24-DNA, lệnh 03/12/2026 04:46): token ở van-phong/src/css/dna.css (của B38, một nền tối), đạt WCAG 2.2 AA (FR-046).
  kieu.css và man/*.css của Bàn Việc không có token hay mã màu riêng, chỉ đọc var(--dna-*). Cách tính tỉ lệ chép từ
  specs/028-b24-lam-lai-ui-tram/thiet-ke/bang-chung/tuong-phan.py.
- Không confirm(, alert(, prompt( (FR-020 CHK003; R-10); không đọc location.search (R-14); không @font-face; chỉ Segoe UI và Consolas
  (FR-035); không chữ nào của chu-cam.txt (E11).
- Không địa chỉ http(s):// ra ngoài. Ngoại lệ DUY NHẤT: https://www.openstreetmap.org/copyright trong thẻ <a target="_blank" rel="noopener">
  của man/an-giang.js (research R-17; analyze-3 E31).
- Không tên công ty viết cứng (FR-035; analyze-3 E32): tên đọc lúc chạy bằng ast từ van_phong_trong() của tram/giao_dien.py.
- Tài nguyên trang nạp (trang dựng xong cộng thư viện, kể cả OrbitControls.js của màn Văn phòng) không quá 2 MB (FR-047, E15).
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

    def test_the_mo_cua_ban_do_dat_aa(self):
        """Review B24-DNA PHẢI SỬA 4: thẻ nhóm mờ (li.mo, opacity) vẫn là liên kết đang dùng, chữ trên đó phải đạt 4,5:1.
        Thẻ nền --dna-nen2 nằm trên khối .the nền --dna-the; mờ o thì chữ và nền thẻ trộn với nền khối."""
        with open(DNA, encoding='utf-8') as f:
            tk = token(f.read(), ':root')
        with open(os.path.join(BAN_VIEC, 'man', 'ban-do.css'), encoding='utf-8') as f:
            m = re.search(r'li\.mo \.bd-the\{opacity:([\d.]+)\}', f.read())
        self.assertTrue(m, 'ban-do.css thiếu luật li.mo .bd-the{opacity:...}')
        o = float(m.group(1))
        tron = lambda a, b: '#' + ''.join('%02x' % round(o * int(a[i:i + 2], 16) + (1 - o) * int(b[i:i + 2], 16)) for i in (1, 3, 5))
        nen = tron(tk['dna-nen2'], tk['dna-the'])
        for c in ('dna-chu', 'dna-chu2'):
            r = ti_le(tron(tk[c], tk['dna-the']), nen)
            self.assertGreaterEqual(r, 4.5, 'thẻ mờ opacity %s: --%s trên thẻ còn %.2f:1' % (o, c, r))

    def test_chu_chip_tat_va_ten_nhom_mo_dat_aa(self):
        """Review delta D2: tên chip đang tắt của dải Đầu vào (nền --dna-the) và tên nhóm mờ vẽ trên canvas (nền nhãn: --dna-nen độ trong 0,85
        trên khối --dna-the) phải đạt 4,5:1. Chữ trên canvas mờ a thì trộn với nền nhãn."""
        with open(DNA, encoding='utf-8') as f:
            tk = token(f.read(), ':root')
        with open(os.path.join(BAN_VIEC, 'man', 'ban-do.css'), encoding='utf-8') as f:
            m = re.search(r'\.bd-vao \.dna-chip\.tat\{color:var\(--([\w-]+)\)\}', f.read())
        self.assertTrue(m, 'ban-do.css thiếu luật .bd-vao .dna-chip.tat{color:var(--dna-...)} (dna.css đặt --dna-mo, 4,35:1 trên --dna-the)')
        r = ti_le(tk[m.group(1)], tk['dna-the'])
        self.assertGreaterEqual(r, 4.5, 'chip tắt: --%s trên --dna-the còn %.2f:1' % (m.group(1), r))
        with open(os.path.join(BAN_VIEC, 'man', 'ban-do.js'), encoding='utf-8') as f:
            m = re.search(r'cx\.globalAlpha = \(1 - z\) \* \(mo \? ([\d.]+) : 1\);\s*cx\.fillStyle = dang \? g\.mau : M\.chu2;', f.read())
        self.assertTrue(m, 'ban-do.js: không thấy chỗ vẽ tên nhóm mờ')
        tron = lambda a, b, o: '#' + ''.join('%02x' % round(o * int(a[i:i + 2], 16) + (1 - o) * int(b[i:i + 2], 16)) for i in (1, 3, 5))
        nen = tron(tk['dna-nen'], tk['dna-the'], 0.85)
        o = float(m.group(1))
        r = ti_le(tron(tk['dna-chu2'], nen, o), nen)
        self.assertGreaterEqual(r, 4.5, 'tên nhóm mờ độ trong %s còn %.2f:1' % (o, r))

    def test_nen_am_tron_token_van_dat_aa(self):
        """Lượt 3 (ấm hơn): nền trộn chút màu nhấn ấm vào token nền, color-mix(in srgb,var(--dna-pN) X%,var(--dna-nen|the|nen2)).
        Chữ chính và chữ phụ trên mọi nền trộn như vậy vẫn đạt 4,5:1; chỉ được trộn token DNA."""
        with open(DNA, encoding='utf-8') as f:
            tk = token(f.read(), ':root')
        tron = lambda a, b, o: '#' + ''.join('%02x' % round(o * int(a[i:i + 2], 16) + (1 - o) * int(b[i:i + 2], 16)) for i in (1, 3, 5))
        thay, sai = 0, []
        for tep, chu in cac_tep(('.css',)).items():
            for p, x, nen in re.findall(r'color-mix\(in srgb,var\(--(dna-p\d)\) (\d+)%,var\(--(dna-(?:nen2?|the2?))\)\)', chu):
                thay += 1
                m = tron(tk[p], tk[nen], int(x) / 100)
                sai += ['%s: %s %s%% trên --%s = %s, --%s %.2f:1' % (tep, p, x, nen, m, c, ti_le(tk[c], m))
                        for c in ('dna-chu', 'dna-chu2') if ti_le(tk[c], m) < 4.5]
        self.assertTrue(thay, 'chưa thấy nền ấm nào (lượt 3)')
        self.assertEqual(sai, [])

    def test_kieu_ban_viec_chi_doc_token_dna(self):
        """kieu.css và man/*.css: không token tự đặt mang màu, không mã màu #…, rgb(, hsl(; màu nào cũng là var(--dna-*) (B24-DNA).
        Bóng và lớp phủ đen rgba(0,0,0,…) được phép: không phải màu của DNA."""
        can_thu_muc(self)
        sai = []
        for tep, chu in cac_tep(('.css',)).items():
            chu = re.sub(r'/\*.*?\*/', '', chu, flags=re.S)
            sai += ['%s: token màu riêng --%s' % (tep, m) for m in re.findall(r'--([\w-]+)\s*:\s*(?:#|rgb|hsl)', chu)]
            sai += ['%s: mã màu %s' % (tep, m) for m in re.findall(r'#[0-9A-Fa-f]{3,8}\b|\b(?:rgb|hsl)a?\((?!0,\s*0,\s*0,)[^)]*\)', chu)]
            sai += ['%s: var(--%s) không phải token DNA' % (tep, m) for m in re.findall(r'var\(--(?!dna-)([\w-]+)', chu)
                    if re.search(r'--' + re.escape(m) + r'\s*:\s*(?:#|rgb|hsl|var\(--dna-(?:nen|the|vien|chu|mo|ok|cho|loi|tat|p\d))', chu)]
        self.assertEqual(sai, [], 'Bàn Việc chỉ đọc màu từ dna.css')

    def test_tu_kiem_cach_tinh_tuong_phan(self):
        self.assertAlmostEqual(ti_le('#1F1F1F', '#FFFFFF'), 16.48, places=1)
        self.assertAlmostEqual(ti_le('#FFFFFF', '#0958D9'), 6.16, places=1)
        self.assertLess(ti_le('#8C8C8C', '#FFFFFF'), 4.5)

    def test_khong_hop_he_thong_khong_tham_so_trang_khong_phong_ngoai(self):
        can_thu_muc(self)
        sai = []
        for tep, chu in cac_tep().items():
            for mau, ly_do in ((r'\b(?:confirm|alert|prompt)\s*\(', 'hộp hỏi của trình duyệt (dùng hop.js)'), (r'location\.search', 'đọc tham số trang'),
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
        for t in set(re.findall(r'<script src="/([\w.-]+)"', html)) | {'OrbitControls.js'}:     # OrbitControls.js: màn Văn phòng nạp khi mở
            q = os.path.join(HERE, 'vendor', t)
            self.assertTrue(os.path.isfile(q), 'trang gọi /%s mà vendor/ không có' % t)
            tong += os.path.getsize(q)
            ds.append(t)
        print('\nTài nguyên trang mới: %.0f KB (%s)' % (tong / 1024, ', '.join(sorted(ds))), file=sys.stderr)
        self.assertLessEqual(tong, 2 * 1024 * 1024)
