# -*- coding: utf-8 -*-
"""Mẫu giao diện của Bàn Việc cho bài kiểm B24: dựng lại tests/mau-giao-dien/ ở gốc mỗi PR B24, và hai lệnh kiểm chữ trước PR.

    python cong-cu/mau-giao-dien.py [--spec <thư mục spec>]   dựng lại các mẫu (trừ loai-tru.txt, viết tay)
    python cong-cu/mau-giao-dien.py --kiem-bang-ke             chuỗi người đọc chưa có trong bảng kê, chưa loại trừ (phải 0)
    python cong-cu/mau-giao-dien.py --kiem-diff                chuỗi người đọc của tram/*.py đổi so với origin/main mà không qua kieu_moi.chu() (phải 0);
                                                               PR cuối (không còn kieu_moi.py): chuỗi đổi chưa có trong bảng kê hay loại trừ (phải 0)

Thư mục spec (bản đồ ban-do-man-moi.md, bảng kê, spec, plan, research) không nằm trong git: lấy từ --spec, không có thì từ biến môi trường
SPECIFY_FEATURE_DIRECTORY. Không tìm thấy bản đồ thì báo lỗi và thoát mã khác 0. Công cụ chạy trên máy làm (cần lịch sử git), không chạy trên CI.
Chỉ thư viện chuẩn. Luật tách và so chuỗi: hàm tach_chu() dưới đây; bài kiểm nạp đúng hàm này (tests/mau-giao-dien/README.md).
"""
import ast
import html.parser
import json
import os
import re
import subprocess
import sys
import unicodedata

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAU = os.path.join(GOC, 'tests', 'mau-giao-dien')
MOC = 'd70c741'                     # commit bảng kê đã kê (phần (2) của --kiem-bang-ke so chuỗi mới với commit này)

# ---------- luật tách và so chuỗi người đọc (research R-04, analyze-3 C12) ----------
# Python: hàm hiện chữ, khoá chữ, ô gán chữ của khay. Chỉ để gắn nhãn nhóm: chuỗi ngoài các chỗ này vẫn bị so ("chưa phân loại", mặc định chặn).
HIEN_PY = {'bao', 'hoi_co', 'chon_mot', 'print', 'AppendMenuW', 'MessageBoxW'}
KHOA_CHU = {'loi', 'text', 'lam', 'nhan', 'cau', 'ghi_chu', 'error', 'answer'}
GAN_CHU = {'szTip', 'szInfo', 'szInfoTitle'}
THUOC_TINH = ('title', 'aria-label', 'placeholder', 'alt')
CHO_TACH = re.compile(r'%[-#0 +]*\d*(?:\.\d+)?[sdifrx%]|\{[^{}]*\}|<[^<>]*>|…|\.\.\.')
DANH_DAU = '\x00'                   # chỗ một biểu thức chen vào chuỗi ghép


def chuan(s):
    """Chuẩn hoá trước khi so: NFC, gộp khoảng trắng, bỏ khoảng trắng hai đầu. Giữ hoa thường và dấu."""
    return ' '.join(unicodedata.normalize('NFC', s).split())


def so_tu(s):
    return sum(1 for t in s.split() if any(c.isalpha() for c in t))


def co_dau(s):
    return any(c.isalpha() and ord(c) > 127 for c in s)


def manh(phan):
    """Mảnh hằng của một chuỗi: tách ở mọi chỗ ghép (biểu thức, %s, {…}, <…>, …), chuẩn hoá, bỏ mảnh rỗng."""
    ra = []
    for p in phan:
        for m in CHO_TACH.split(p):
            m = chuan(m)
            if m:
                ra.append(m)
    return ra


class Kho:
    """Chỗ so: mảnh của chu-bang-ke.txt và mẫu của loai-tru.txt."""

    def __init__(self, chu_bang_ke=(), loai_tru=()):
        self.lon = '\n'.join(m for d in chu_bang_ke for m in manh([d]))
        self.loai_tru = list(loai_tru)          # [(mẫu, lý do, PR)]

    def tru(self, ban_ghi, m=None):
        """Lý do loại trừ của bản ghi (hay của một mảnh), hoặc None."""
        for mau, ly_do, _ in self.loai_tru:
            if mau.startswith('='):                     # đúng một chuỗi: chuỗi khác, kể cả chuỗi chứa nó, không lọt theo
                if chuan(mau[1:]) == ban_ghi['chu']:
                    return ly_do
            elif mau.startswith('re:'):
                if re.search(mau[3:], ban_ghi['chu']):
                    return ly_do
            else:
                c = chuan(mau)
                if c and (c in ban_ghi['chu'] or (m is not None and (c in m or m in c))):
                    return ly_do
        return None

    def lot(self, ban_ghi):
        """Mảnh hai từ trở lên không là chuỗi con của mảnh nào trong bảng kê và không khớp loại trừ."""
        if self.tru(ban_ghi):
            return []
        return [m for m in ban_ghi['manh'] if so_tu(m) >= 2 and m not in self.lon and not self.tru(ban_ghi, m)]


def _py(nguon, tep):
    cay = ast.parse(nguon)
    cha, ham = {}, {}

    def di(n, ten):
        for c in ast.iter_child_nodes(n):
            cha[c] = n
            t = ten
            if isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                t = (ten + '.' if ten != '<mo-dun>' else '') + c.name
            ham[c] = t
            di(c, t)
    ham[cay] = '<mo-dun>'
    di(cay, '<mo-dun>')

    def la_chu(n):
        return isinstance(n, ast.Constant) and isinstance(n.value, str)

    def co_chu(n):
        return la_chu(n) or isinstance(n, ast.JoinedStr) or isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add) and (co_chu(n.left) or co_chu(n.right))

    def goc(n):                       # gốc của một chuỗi ghép bằng + hay f-string
        while True:
            p = cha.get(n)
            if isinstance(p, ast.JoinedStr):
                n = p
            elif isinstance(p, ast.BinOp) and isinstance(p.op, ast.Add) and (co_chu(p.left) or co_chu(p.right)):
                n = p
            else:
                return n

    def phan(n):
        if la_chu(n):
            return [n.value]
        if isinstance(n, ast.JoinedStr):
            return [v.value if la_chu(v) else DANH_DAU for v in n.values]
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
            return phan(n.left) + phan(n.right)
        return [DANH_DAU]

    def nhom(n):
        while True:                   # nhìn qua phép định dạng: 'chữ %s' % x, 'chữ {}'.format(x)
            p = cha.get(n)
            if isinstance(p, ast.BinOp) and isinstance(p.op, ast.Mod) and p.left is n:
                n = p
            elif isinstance(p, ast.Attribute) and p.attr == 'format' and isinstance(cha.get(p), ast.Call):
                n = cha[p]
            else:
                break
        if isinstance(p, ast.Call):
            f = p.func
            ten_f = f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else ''
            if ten_f == 'chu' and isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id == 'kieu_moi' and n in p.args[:2]:
                return 'chu-cu' if p.args.index(n) == 0 else 'chu-moi'
            if ten_f in HIEN_PY or ten_f == 'ghi' and len(p.args) > 1 and n is p.args[1]:
                return 'hien'
        if isinstance(p, ast.Dict) and n in p.values:
            k = p.keys[p.values.index(n)]
            if la_chu(k) and k.value in KHOA_CHU:
                return 'khoa'
        if isinstance(p, ast.Assign) and any(isinstance(t, ast.Attribute) and t.attr in GAN_CHU for t in p.targets):
            return 'hien'
        q = n
        while q in cha:
            q = cha[q]
            if isinstance(q, ast.FunctionDef) and q.name == 'xin_noi':
                return 'hien'
        return 'chua-phan-loai'

    da, ra = set(), []
    for n in ast.walk(cay):
        if not (la_chu(n) or isinstance(n, ast.JoinedStr)):
            continue
        if isinstance(cha.get(n), ast.Expr):          # docstring và chuỗi đứng riêng: là lời chú thích, không hiện ra
            continue
        if isinstance(cha.get(n), (ast.JoinedStr, ast.FormattedValue)):     # phần của một f-string (hay đặc tả định dạng): đã tính ở gốc
            continue
        r = goc(n)
        if r in da or isinstance(cha.get(r), ast.Expr):
            continue
        da.add(r)
        p = phan(r)
        chu = chuan(''.join('{}' if x == DANH_DAU else x for x in p))
        hang = ' '.join(x for x in p if x != DANH_DAU)
        if not chu or not (so_tu(hang) >= 2 or co_dau(hang)):
            continue
        ra.append({'tep': tep, 'dong': r.lineno, 'chu': chu, 'nhom': nhom(r), 'ham': ham.get(r, '<mo-dun>'),
                   'manh': manh([x for x in p if x != DANH_DAU])})
    ra.sort(key=lambda b: b['dong'])
    return ra


class _Html(html.parser.HTMLParser):
    RONG = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'}

    def __init__(self, loc_khoi=None):
        super().__init__(convert_charrefs=True)
        self.ngan, self.ra, self.loc, self.trong = [], [], loc_khoi, 0     # loc_khoi: None mọi chỗ; True chỉ trong khối; False ngoài khối

    def _vao(self):
        return self.loc is None or (self.trong > 0) == self.loc

    def handle_starttag(self, tag, at):
        d = dict(at)
        khoi = int(bool(re.match(r'^(tram|khoa|cn-)', d.get('id') or '')))
        self.trong += khoi
        if self._vao():
            for k in THUOC_TINH:
                if d.get(k):
                    self.ra.append((self.getpos()[0], [d[k]], 'thuoc-tinh'))
        if tag in self.RONG:
            self.trong -= khoi
        else:
            self.ngan.append((tag, khoi))

    def handle_endtag(self, tag):
        if not any(t == tag for t, _ in self.ngan):
            return
        while self.ngan:
            t, khoi = self.ngan.pop()
            self.trong -= khoi
            if t == tag:
                break

    def handle_data(self, d):
        if self.ngan and self.ngan[-1][0] in ('script', 'style'):
            if self.ngan[-1][0] == 'script' and self._vao():
                for dong, phan_, _ in _js_chuoi(d):
                    self.ra.append((self.getpos()[0] + dong - 1, phan_, 'js'))
            return
        if d.strip() and self._vao():
            self.ra.append((self.getpos()[0], [d], 'nut'))


def _js_chuoi(nguon):
    """Hằng chuỗi của mã JS: (dòng, phần, '') với phần là các đoạn hằng; chỗ ${…} thành DANH_DAU. Bỏ chú thích và biểu thức chính quy."""
    i, n, dong, ra, truoc, het = 0, len(nguon), 1, [], '', -1
    while i < n:
        c = nguon[i]
        if c == '\n':
            dong += 1
            i += 1
            continue
        if nguon.startswith('//', i):
            j = nguon.find('\n', i)
            i = n if j < 0 else j
            continue
        if nguon.startswith('/*', i):
            j = nguon.find('*/', i + 2)
            j = n if j < 0 else j + 2
            dong += nguon.count('\n', i, j)
            i = j
            continue
        if c == '/' and truoc in ('', '(', ',', '=', ':', '[', '!', '&', '|', '?', '{', '}', ';', '+', '-', '*', '%', '<', '>', '~', '^', 'kw'):
            j, lop = i + 1, False                       # biểu thức chính quy: bỏ qua tới dấu / đóng
            while j < n and nguon[j] != '\n':
                if nguon[j] == '\\':
                    j += 2
                    continue
                if nguon[j] == '[':
                    lop = True
                elif nguon[j] == ']':
                    lop = False
                elif nguon[j] == '/' and not lop:
                    break
                j += 1
            i, truoc = j + 1, 'x'
            continue
        if c in '\'"`':
            j, phan_, cur, d0 = i + 1, [], [], dong
            while j < n and nguon[j] != c:
                if nguon[j] == '\\' and j + 1 < n:
                    cur.append({'n': '\n', 't': '\t'}.get(nguon[j + 1], nguon[j + 1]))
                    j += 2
                    continue
                if c == '`' and nguon.startswith('${', j):
                    phan_.append(''.join(cur))
                    cur, sau = [], 1
                    j += 2
                    while j < n and sau:                # bỏ biểu thức trong ${…}, kể cả ngoặc và chuỗi lồng
                        if nguon[j] in '\'"`':
                            q = nguon[j]
                            j += 1
                            while j < n and nguon[j] != q:
                                j += 2 if nguon[j] == '\\' else 1
                        elif nguon[j] == '{':
                            sau += 1
                        elif nguon[j] == '}':
                            sau -= 1
                        if nguon[j:j + 1] == '\n':
                            dong += 1
                        j += 1
                    phan_.append(DANH_DAU)
                    continue
                if nguon[j] == '\n':
                    dong += 1
                cur.append(nguon[j])
                j += 1
            phan_.append(''.join(cur))
            giua = nguon[het:i] if ra and het >= 0 else None
            if giua is not None and re.match(r'^\s*\+\s*(?:[^\'"`;{}+]*?\s*\+\s*)?$', giua):     # chuỗi ghép 'a' + x + 'b': một chuỗi, chỗ ghép là chỗ tách
                d1, p1, _ = ra.pop()
                ra.append((d1, p1 + ([DANH_DAU] if giua.count('+') > 1 else []) + phan_, ''))
            else:
                ra.append((d0, phan_, ''))
            i, truoc, het = j + 1, 'x', j + 1
            continue
        if c.isalpha() or c in '_$':
            w = re.match(r'[\w$]+', nguon[i:]).group(0)
            truoc = 'kw' if w in ('return', 'typeof', 'case', 'in', 'of', 'else', 'do') else 'x'
            i += len(w)
            continue
        if c.isdigit():
            truoc = 'x'
        elif not c.isspace():
            truoc = 'x' if c in ')]' else c
        i += 1
    return ra


def _ham_js(nguon):
    """Chỗ bắt đầu của các hàm có tên trong mã JS: [(dòng, tên)]. Hàm của một chuỗi là hàm có tên gần nhất phía trên nó (gần đúng)."""
    ra = []
    for m in re.finditer(r'\bfunction\s+([\w$]+)|^(?:const|let|var)\s+([\w$]+)\s*=\s*(?:function\b|\([^()]*\)\s*=>|[\w$]+\s*=>)', nguon, re.M):
        ra.append((nguon.count('\n', 0, m.start()) + 1, m.group(1) or m.group(2)))
    return ra


def _web(nguon, tep, kieu, loc_khoi=None):
    if kieu == 'html':
        p = _Html(loc_khoi)
        p.feed(nguon)
        p.close()
        tho, ham_ds = p.ra, []
    else:
        tho, ham_ds = [(d, ph, 'js') for d, ph, _ in _js_chuoi(nguon)], _ham_js(nguon)
    ra = []
    for dong, phan_, loai in tho:
        hang = [x for x in phan_ if x != DANH_DAU]
        if loai == 'js' and any(re.search(r'<[a-zA-Z/!]|^[^<]*>', x) for x in hang):
            # mã HTML trong chuỗi JS, kể cả thẻ bị cắt ngang ở chỗ ghép ('<b class="x" data-a="' + v + '">Chữ</b>'): lấy bốn thuộc tính
            # thành chuỗi riêng, bỏ thẻ (thẻ là chỗ tách), bỏ đuôi thẻ đầu đoạn ('">') và đầu thẻ cuối đoạn ('<b class="')
            con = []
            for x in hang:
                con += [([v], 'nut') for v in re.findall(r'\b(?:%s)="([^"<>]+)"' % '|'.join(THUOC_TINH), x)]
            sach = []
            for x in phan_:
                if x != DANH_DAU:
                    x = re.sub(r'^[^<>]*?["\'\w-]*\s*/?>', '', x) if re.match(r'^[^<]*>', x) and re.match(r'^[^<>]*["=]|^\s*/?>', x) else x
                    x = re.sub(r'<[a-zA-Z/!][^<>]*$', DANH_DAU, re.sub(r'<[^<>]*>', DANH_DAU, x))
                sach.append(x)
            con.append(([y for x in sach for y in x.split(DANH_DAU)], 'nut'))
        else:
            con = [(phan_, loai)]
        for ph, lo in con:
            ph = [x for x in ph if x != DANH_DAU]
            noi = ' '.join(ph)
            if lo == 'js' and not (re.search(r'\S\s+\S', noi) or co_dau(noi)):
                continue
            chu = chuan(''.join(ph))
            if not chu or not any(ch.isalpha() for ch in chu):
                continue
            h = [t for d, t in ham_ds if d <= dong]
            ra.append({'tep': tep, 'dong': dong, 'chu': chu, 'nhom': 'trang', 'ham': h[-1] if h else '<mo-dun>', 'manh': manh(ph)})
    return ra


def tach_chu(nguon, kieu, tep='', kho=None, loc_khoi=None):
    """Hàm duy nhất tách chuỗi người đọc và tách, so mảnh (research R-04, analyze-3 C12).

    nguon: mã của một tệp; kieu: 'py' (tram/*.py, đọc bằng ast), 'html' hay 'js' (trang). tep: đường tệp tương đối, ghi vào bản ghi.
    loc_khoi (chỉ 'html'): True chỉ lấy các khối #tram*, #khoa*, #cn-*; False lấy phần ngoài các khối đó; None lấy hết.
    Trả về danh sách bản ghi {tep, dong, chu, nhom, ham, manh}. Có kho (Kho) thì mỗi bản ghi thêm 'tru' (lý do loại trừ cả chuỗi, hay None)
    và 'lot' (mảnh hai từ trở lên chưa có trong chu-bang-ke.txt và không khớp loai-tru.txt; rỗng là đạt).
    nhom: 'hien' (đối số hàm hiện chữ), 'khoa' (giá trị khoá chữ), 'chu-cu'/'chu-moi' (đối số kieu_moi.chu), 'trang', 'chua-phan-loai'.
    """
    ra = _py(nguon, tep) if kieu == 'py' else _web(nguon, tep, kieu, loc_khoi)
    if kho is not None:
        for b in ra:
            b['tru'] = kho.tru(b)
            b['lot'] = kho.lot(b)
    return ra


# ---------- đọc mẫu ----------
def doc_dong(p):
    """Các dòng nội dung của một tệp mẫu chữ: bỏ dòng '# …' và dòng trống."""
    with open(p, encoding='utf-8') as f:
        return [d.rstrip('\n') for d in f if d.strip() and not d.startswith('# ')]


def doc_loai_tru(p=None):
    """loai-tru.txt viết tay: mỗi dòng 'mẫu<TAB>lý do<TAB>PR'. Dòng sai dạng (thiếu mẫu, lý do hay PR) ném ValueError."""
    ra = []
    for i, d in enumerate(doc_dong(p or os.path.join(MAU, 'loai-tru.txt')), 1):
        c = d.split('\t')
        if len(c) < 3 or not c[0].strip() or not c[1].strip() or not c[2].strip():
            raise ValueError('loai-tru.txt dòng %d sai dạng (cần mẫu, lý do, PR cách nhau bằng TAB): %r' % (i, d))
        if re.match(r'^[\w./-]+\.(py|js|html):[\w.<>*-]+$', c[0]):     # review B24-1a v1: loại cả một hàm che mọi chuỗi bước khác thêm sau
            raise ValueError('loai-tru.txt dòng %d loại cả một hàm (%s): loại từng chuỗi (=chuỗi) hay thêm chữ vào bảng kê' % (i, c[0]))
        ra.append((c[0], c[1], c[2]))
    return ra


def nap_kho():
    return Kho(doc_dong(os.path.join(MAU, 'chu-bang-ke.txt')), doc_loai_tru())


# ---------- git ----------
def git(*a, kiem=True):
    r = subprocess.run(('git',) + a, cwd=GOC, capture_output=True)
    if kiem and r.returncode:
        raise SystemExit('git %s: %s' % (' '.join(a), r.stderr.decode('utf-8', 'replace').strip()))
    return r.stdout.decode('utf-8', 'replace') if r.returncode == 0 else None


def commit_goc():
    """Commit gốc của PR: chỗ nhánh tách khỏi origin/main."""
    return git('merge-base', 'HEAD', 'origin/main').strip()


def doc_o(ref, tep):
    """Nội dung tệp ở một commit, hay None khi tệp chưa có ở đó."""
    return git('show', '%s:%s' % (ref, tep), kiem=False)


def tep_o(ref, thu_muc, duoi):
    ds = git('ls-tree', '--name-only', ref, thu_muc + '/', kiem=False) or ''
    return sorted(t for t in ds.split() if t.endswith(duoi))


def doc_head(tep):
    try:
        with open(os.path.join(GOC, tep), encoding='utf-8') as f:
            return f.read()
    except OSError:
        return None


def tep_head(thu_muc, duoi):
    d = os.path.join(GOC, thu_muc)
    return sorted('%s/%s' % (thu_muc, t) for t in (os.listdir(d) if os.path.isdir(d) else ()) if t.endswith(duoi))


# ---------- dựng mẫu ----------
def thu_muc_spec(argv):
    """Thư mục spec (analyze-4 C17): --spec, không có thì SPECIFY_FEATURE_DIRECTORY. Không có bản đồ ở đó thì dừng, mã thoát khác 0."""
    d = argv[argv.index('--spec') + 1] if '--spec' in argv and argv.index('--spec') + 1 < len(argv) else os.environ.get('SPECIFY_FEATURE_DIRECTORY', '')
    p = os.path.join(d, 'ban-do-man-moi.md') if d else ''
    if not p or not os.path.isfile(p):
        raise SystemExit('Không thấy bản đồ ban-do-man-moi.md (đã tìm: %s). Chỉ thư mục spec bằng --spec <thư mục> hay biến SPECIFY_FEATURE_DIRECTORY.'
                         % (p or 'không có --spec, không có SPECIFY_FEATURE_DIRECTORY'))
    return d


LOAI = (('màn mới', 'man-moi'), ('(a)', 'a'), ('(b)', 'b'), ('(c)', 'c'), ('(d)', 'd'), ('(e)', 'e'))


def bang_ke_tsv(ban_do, ca_cu):
    """Dòng bảng kê từ bản đồ: (id, loai, man, pr, fr, ca, can_cu). Cột ca giữ giá trị đã có ở bang-ke.tsv (ca do các PR màn ghi);
    can_cu là phần sau dấu hai chấm của cột Loại (analyze-4 F38); cột PR lấy giá trị đầu (analyze-1 F14)."""
    ra = []
    for d in ban_do.splitlines():
        c = [x.strip() for x in d.strip().strip('|').split('|')]
        if len(c) < 7 or not re.match(r'^(W-\d{3}|H-\d{3}|YT\d-\d{2}|[A-Z]+\d*-\d{2,3})$', c[0]):
            continue
        loai = next((v for k, v in LOAI if c[3].startswith(k)), None)
        if not loai:
            raise SystemExit('Bản đồ dòng %s: cột Loại không rõ: %r' % (c[0], c[3]))
        man = re.match(r'^(M\d\d)\b', c[2])
        pr = re.search(r'B24-(1a|1b|[2-7])\b', c[4])
        fr = re.findall(r'FR-\d{3}', c[5])
        can_cu = c[3].split(':', 1)[1].strip() if loai != 'man-moi' and ':' in c[3] else '-'
        ca = ca_cu.get(c[0]) or ('(tasks)' if loai in ('man-moi', 'c') else '-')
        ra.append((c[0], loai, man.group(1) if man else '-', 'B24-' + pr.group(1) if pr else '-', ','.join(fr) or '-', ca,
                   ' '.join(can_cu.replace('\t', ' ').split()) or '-'))
    return ra


def chu_trong_ngoac(van_ban):
    """Chữ nguyên văn trong ngoặc kép ("…" hay “…”) của một văn bản."""
    return [chuan(x) for m in re.findall(r'"([^"\n|]{2,}?)"|“([^”\n]{2,}?)”', van_ban) for x in m if x and chuan(x)]


def muc(van_ban, mau_dau):
    """Các mục (## …) của một văn bản có tiêu đề khớp mẫu."""
    ra, lay = [], False
    for d in van_ban.splitlines():
        if d.startswith('## '):
            lay = bool(re.match(mau_dau, d[3:]))
        if lay:
            ra.append(d)
    return '\n'.join(ra)


def chu_bang_ke(spec):
    """Chữ nguyên văn của bảng kê (cả mục bổ sung cuối tệp), chữ FR của spec, câu chốt ở plan P11, P14-P17, P19 và research R-02, R-13, R-16, R-17."""
    def doc(t):
        with open(os.path.join(spec, t), encoding='utf-8') as f:
            return f.read()
    bk = doc('bang-ke-chuc-nang.md')
    cot = []                          # cột "Người dùng thấy (chữ nguyên văn)" của mọi dòng bảng kê, cắt ở dấu ngoặc kép
    for d in bk.splitlines():
        c = d.strip().strip('|').split('|')
        if len(c) > 3 and re.match(r'^\s*(W-\d{3}|H-\d{3}|YT\d-\d{2})\s*$', c[0]):
            cot += [x for x in re.split(r'["“”]', c[2]) if so_tu(x) >= 2]
    nguon = [bk,
             '\n'.join(d for d in doc('spec.md').splitlines() if 'FR-' in d),
             '\n'.join(d for d in doc('plan.md').splitlines() if re.match(r'^\| P(11|14|15|16|17|19) \|', d)),
             muc(doc('research.md'), r'R-(02|13|16|17) ')]
    ra, da = [], set()
    for c in [x for v in nguon for x in chu_trong_ngoac(v)] + [chuan(x) for x in cot]:
        if c and c not in da:
            da.add(c)
            ra.append(c)
    return ra


BO_SUNG = '## Bổ sung review B24-1a v1'


def phu_luc_a(bk):
    """Phụ lục A của bảng kê (`| Dòng | Thuộc ID | Chữ nguyên văn |`): [(tập ID, mảnh của chữ)]. Người kê đã gắn ID cho từng câu."""
    ra, trong = [], False
    for d in bk.splitlines():
        if d.startswith('#'):
            trong = d.startswith('### Phụ lục A')
            continue
        c = [x.strip() for x in d.strip().strip('|').split('|')]
        if trong and len(c) >= 3 and re.match(r'^\d+$', c[0]):
            ids = set(re.findall(r'(?:W|H)-\d{3}|YT\d-\d{2}', c[1]))
            if ids:
                ra.append((ids, manh(['|'.join(c[2:]).replace('\\|', '|')])))
    return ra


def nhom_id(bk):
    """Cột Nhóm của các bảng chính của bảng kê: {ID: nhóm}, ví dụ 'MỚI · Hôm nay', 'CŨ · Gửi file', 'Tệp cài'."""
    ra = {}
    for d in bk.splitlines():
        c = [x.strip() for x in d.strip().strip('|').split('|')]
        if len(c) > 3 and re.match(r'^((?:W|H)-\d{3}|YT\d-\d{2})$', c[0]):
            ra.setdefault(c[0], c[1])
    return ra


def giao_dien_cua(tep):
    """'CŨ' hay 'MỚI' theo tệp chứa chuỗi (giao diện cũ: src/js/ban-viec.js, src/than.html, index.html; mới: src/ban-moi/), hay None."""
    tep = tep.rsplit(':', 1)[0] if re.search(r':\d+$', tep) else tep
    if '/ban-moi/' in tep:
        return 'MỚI'
    return 'CŨ' if tep.endswith(('src/js/ban-viec.js', 'src/than.html', 'index.html')) else None


def id_phu_luc_a(pla, m, tep='', nhom=None):
    """(tập ID, cách khớp) mà Phụ lục A ghi cho một mảnh (review delta 2 B24-1a). Cách khớp:
    - 'dung': mảnh bằng đúng một mảnh của phụ lục; chỉ lấy các dòng khớp đúng (câu dài chỉ chứa mảnh không kéo ID của nó vào);
    - 'con': không dòng nào khớp đúng, mảnh chỉ là chuỗi con của câu phụ lục: phụ lục không nói chắc về mảnh này;
    - 'khac': có tep và nhom (nhom_id), tệp thuộc một giao diện (CŨ hay MỚI) mà mọi ID phụ lục ghi thuộc giao diện kia;
    - '': phụ lục không có mảnh này.
    Cùng chữ ở hai giao diện thì chỉ giữ ID cùng giao diện với tệp chứa chuỗi."""
    dung = [ids for ids, ms in pla if m in ms]
    if not dung:
        con = set().union(set(), *(ids for ids, ms in pla if any(m in x for x in ms)))
        return con, 'con' if con else ''
    ra = set().union(*dung)
    gd = giao_dien_cua(tep) if nhom else None
    if not gd:
        return ra, 'dung'
    loc = {i for i in ra if nhom.get(i, '').startswith(gd)}
    if not loc and all(nhom.get(i, '').startswith('MỚI' if gd == 'CŨ' else 'CŨ') for i in ra):
        return ra, 'khac'
    return loc or ra, 'dung'


def bo_sung(bk):
    """Các dòng của mục bổ sung: [(ID đã gắn, tệp:dòng, mảnh)] (mỗi dòng gạch đầu dòng một mảnh trong ngoặc kép)."""
    ra, trong = [], False
    for d in bk.splitlines():
        if d.startswith('## '):
            trong = d.startswith(BO_SUNG)
            continue
        g = re.match(r'^- ((?:W|H)-\d{3}|YT\d-\d{2}) \(`([^`]+)`[^)]*\): (.*)$', d) if trong else None
        if g:
            ra += [(g.group(1), g.group(2), chuan(x or y)) for x, y in re.findall(r'“([^”]+)”|"([^"]+)"', g.group(3))]
    return ra


def kiem_id(bk, dem=None):
    """Mảnh của mục bổ sung khớp đúng Phụ lục A (cùng giao diện) mà ID gắn khác ID phụ lục ghi: (số mảnh đã kiểm, [(ID gắn, tệp:dòng, mảnh,
    ID phụ lục)]). dem (dict) nhận số mảnh theo cách khớp ('dung', 'con', 'khac', '') để lệnh in ra phần không kiểm được."""
    pla, nh, co, lech = phu_luc_a(bk), nhom_id(bk), 0, []
    for i, cho, m in bo_sung(bk):
        a, cach = id_phu_luc_a(pla, m, cho, nh)
        if dem is not None:
            dem[cach] = dem.get(cach, 0) + 1
        if cach == 'dung':
            co += 1
            if i not in a:
                lech.append((i, cho, m, ', '.join(sorted(a))))
    return co, lech


def diem_tot(spec):
    """Mọi ID FR-004 kể (dải 'H-001 đến H-007' trải ra), cùng mã KD-640 (không nhận bản số nhỏ hơn, tram/khoi_dong.py:640-658; analyze-3 E33)."""
    with open(os.path.join(spec, 'spec.md'), encoding='utf-8') as f:
        s = f.read()
    m = re.search(r'\*\*FR-004\*\*(.*?)\n- \*\*FR-', s, re.S)
    if not m:
        raise SystemExit('spec.md không có FR-004')
    ra = []
    for a, b in re.findall(r'([WH]-\d{3})(?: đến ([WH]-\d{3}))?', m.group(1).split('**Kiểm**')[0]):
        for i in ([a] if not b else ['%s-%03d' % (a[0], k) for k in range(int(a[2:]), int(b[2:]) + 1)]):
            if i not in ra:
                ra.append(i)
    return ra + ['KD-640']


CHU_CAM = (('BanViec.exe', 'FR-022: tên tệp chương trình'), ('Tram.exe', 'FR-022: tên tệp chương trình'), ('Cai-Ban-Viec.exe', 'FR-022: tên tệp chương trình'),
           ('Trạm', 'FR-022: tên cũ của Bàn Việc'), ('Syncthing', 'FR-022: tên phần mềm đồng bộ'),
           ('8766', 'FR-022: số cổng'), ('8767', 'FR-022: số cổng'), ('8768', 'FR-022: số cổng'), ('127.0.0.1', 'FR-022: địa chỉ máy'), ('localhost', 'FR-022: địa chỉ máy'),
           ('%LOCALAPPDATA%', 'FR-022: đường dẫn hệ thống'), ('%APPDATA%', 'FR-022: đường dẫn hệ thống'), ('AppData', 'FR-022: đường dẫn hệ thống'),
           ('Program Files', 'FR-022: đường dẫn hệ thống'), ('_MEIPASS', 'FR-022: đường dẫn hệ thống'),
           ('tram.json', 'FR-022: tên tệp cấu hình'), ('ban-nay.json', 'FR-022: tên tệp cấu hình'), ('phien-ban.json', 'FR-022: tên tệp cấu hình'),
           ('trang-thai.json', 'FR-022: tên tệp cấu hình'), ('lo-drive.json', 'FR-022: tên tệp cấu hình'), ('cau-hinh.json', 'FR-022: tên tệp cấu hình'),
           ('tram.log', 'FR-022: tên tệp nhật ký'), ('_hop-thu', 'FR-022: tên thư mục hộp thư'),
           ('Gui-len', 'FR-022 (bảng kê D11, W-129): tên thư mục mã'), ('Tai-lieu-nhan', 'FR-022 (bảng kê D11, W-115): tên thư mục mã'))


def dau_cu(ref):
    """Dấu nhận thành phần cũ ở commit gốc: (loai, gia_tri, nguon)."""
    ra = []
    for tep, loc in (('van-phong/src/ban-moi/than.html', None), ('van-phong/src/than.html', r'^(tram|khoa|cn-|ban$)')):
        for i in re.findall(r'\bid="([^"]+)"', doc_o(ref, tep) or ''):
            if (loc is None or re.match(loc, i)) and ('id', i, tep) not in ra:
                ra.append(('id', i, tep))
    return ra + [('tep', 'index.html', 'tram/giao_dien.py'), ('tep', 'gsap.min.js', 'van-phong/src/build.py'), ('tep', 'lenis.min.js', 'van-phong/src/build.py'),
                 ('duong', '/cu', 'tram/giao_dien.py'), ('duong', 'thu-3d', 'van-phong/src/js/trang.js'), ('duong', 'fonts.googleapis.com', 'van-phong/src/build.py'),
                 ('chu', 'giao diện cũ', 'van-phong/src/ban-moi/ui.js'), ('chu', 'Về giao diện mới', 'van-phong/src/js/ban-viec.js')]


def dung(argv):
    spec = thu_muc_spec(argv)
    g = commit_goc()
    dau = '# goc %s\n' % g
    os.makedirs(MAU, exist_ok=True)

    def viet(ten, s):
        with open(os.path.join(MAU, ten), 'w', encoding='utf-8', newline='\n') as f:
            f.write(s)
    ca_cu = {}
    p = os.path.join(MAU, 'bang-ke.tsv')
    if os.path.isfile(p):
        for d in doc_dong(p)[1:]:
            c = d.split('\t')
            if len(c) >= 6 and c[5] not in ('(tasks)', '(plan)', '-'):
                ca_cu[c[0]] = c[5]
    with open(os.path.join(spec, 'ban-do-man-moi.md'), encoding='utf-8') as f:
        bk = bang_ke_tsv(f.read(), ca_cu)
    viet('bang-ke.tsv', dau + 'id\tloai\tman\tpr\tfr\tca\tcan_cu\n' + ''.join('\t'.join(r) + '\n' for r in bk))
    cbk = chu_bang_ke(spec)
    viet('chu-bang-ke.txt', dau + ''.join(c + '\n' for c in cbk))
    viet('chu-cam.txt', dau + ''.join('%s\t%s\n' % x for x in CHU_CAM))
    dc = dau_cu(g)
    viet('dau-cu.txt', dau + ''.join('\t'.join(x) + '\n' for x in dc))
    py = []
    for tep in tep_o(g, 'tram', '.py'):
        for b in tach_chu(doc_o(g, tep), 'py', tep):
            if (b['tep'], b['chu']) not in py:
                py.append((b['tep'], b['chu']))
    viet('chu-python-goc.txt', dau + ''.join('%s\t%s\n' % x for x in py))
    dt = diem_tot(spec)
    viet('diem-tot.txt', dau + ''.join(i + '\n' for i in dt))
    r = subprocess.run([sys.executable, '-c', 'import sys,json;sys.path.insert(0,"tests");import test_b24_api as t;print("\\n"+json.dumps(t.chup(),ensure_ascii=True,sort_keys=True))'],
                       cwd=GOC, capture_output=True)
    if r.returncode:
        raise SystemExit('Không dựng được dang-api.json:\n' + r.stderr.decode('utf-8', 'replace')[-2000:])
    da = json.loads(r.stdout.decode('utf-8').strip().splitlines()[-1])
    viet('dang-api.json', json.dumps(dict({'goc': g}, **da), ensure_ascii=False, indent=1) + '\n')
    doc_loai_tru()                    # tệp viết tay: chỉ kiểm dạng, không dựng lại
    print('Đã dựng tests/mau-giao-dien ở gốc %s: %d dòng bảng kê, %d chữ bảng kê, %d chuỗi Python gốc, %d dấu cũ, %d điểm tốt, %d đường /api.'
          % (g[:7], len(bk), len(cbk), len(py), len(dc), len(dt), len(da['tra'])))


# ---------- hai lệnh kiểm ----------
def pham_vi_bang_ke(doc=doc_head, ds=tep_head, doc_moc=lambda t: doc_o(MOC, t)):
    """Bản ghi chuỗi người đọc trong phạm vi --kiem-bang-ke (research R-04, analyze-3 E30).
    (1) toàn bộ chuỗi ở HEAD: van-phong/src/ban-moi/, src/js/ban-viec.js, khối #tram* #khoa* #cn-* của src/than.html, tram/*.py;
    (2) chuỗi mới so với d70c741: mọi van-phong/src/js/*.js khác và phần còn lại của src/than.html."""
    ra = []
    for tep in ds('van-phong/src/ban-moi', '.html') + ds('van-phong/src/ban-moi', '.js') + ['van-phong/src/js/ban-viec.js']:
        ra += tach_chu(doc(tep) or '', 'html' if tep.endswith('.html') else 'js', tep)
    ra += tach_chu(doc('van-phong/src/than.html') or '', 'html', 'van-phong/src/than.html', loc_khoi=True)
    for tep in ds('tram', '.py'):
        ra += tach_chu(doc(tep) or '', 'py', tep)
    phan2 = [(t, 'js', None) for t in ds('van-phong/src/js', '.js') if t != 'van-phong/src/js/ban-viec.js'] + [('van-phong/src/than.html', 'html', False)]
    for tep, kieu, loc in phan2:
        cu = {b['chu'] for b in tach_chu(doc_moc(tep) or '', kieu, tep, loc_khoi=loc)}
        ra += [b for b in tach_chu(doc(tep) or '', kieu, tep, loc_khoi=loc) if b['chu'] not in cu]
    return ra


def kiem_bang_ke(kho=None, **k):
    """(chuỗi lọt kèm mảnh lọt, đếm chuỗi loại trừ theo lý do)."""
    kho = kho or nap_kho()
    lot, dem = [], {}
    for b in pham_vi_bang_ke(**k):
        ly_do = kho.tru(b)
        if ly_do:
            dem[ly_do] = dem.get(ly_do, 0) + 1
            continue
        m = kho.lot(b)
        if m:
            lot.append(dict(b, lot=m))
    return lot, dem


def pr_cuoi():
    """PR cuối B24 (T085): HEAD không còn cờ tram/kieu_moi.py, chữ mới là chữ duy nhất."""
    return not os.path.isfile(os.path.join(GOC, 'tram', 'kieu_moi.py'))


def loai_doi(b, kho, bk=None):
    """Một chuỗi đổi của --kiem-diff: 'tru' khi khớp loai-tru.txt, hay (PR cuối, bk là chỗ so của bảng kê) khi mọi mảnh đã có trong bảng kê;
    còn lại 'lot'. Trước PR cuối (bk None) chuỗi đổi phải đi qua kieu_moi.chu(), bảng kê không cứu được."""
    return 'tru' if kho.tru(b) or (bk is not None and not bk.lot(b)) else 'lot'


def kiem_diff(ref='origin/main', loai_tru=None, bk=None):
    """(chuỗi lọt, chuỗi loại trừ): chuỗi người đọc của tram/*.py có ở HEAD mà không có ở ref, không đi qua kieu_moi.chu() (research R-06).
    Chuỗi khớp một dòng của loai-tru.txt được loại trừ có lý do, ví dụ đúng câu THAY_DOI của bản mới mà PR phải thêm. PR cuối (không còn
    kieu_moi.py): chuỗi đổi phải có trong bảng kê (chu-bang-ke.txt) hay khớp loai-tru.txt (loai_doi)."""
    kho = Kho((), doc_loai_tru() if loai_tru is None else loai_tru)
    if bk is None and pr_cuoi():
        bk = nap_kho()
    ra, tru = [], []
    for tep in tep_head('tram', '.py'):
        cu = {b['chu'] for b in tach_chu(doc_o(ref, tep) or '', 'py', tep)}
        for b in tach_chu(doc_head(tep) or '', 'py', tep):
            if b['chu'] not in cu and b['nhom'] not in ('chu-cu', 'chu-moi'):
                (tru if loai_doi(b, kho, bk) == 'tru' else ra).append(b)
    return ra, tru


def main(argv):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
    if '--kiem-bang-ke' in argv:
        lot, dem = kiem_bang_ke()
        for b in lot:
            print('%s:%d\t%s\t%s\t%s' % (b['tep'], b['dong'], b['nhom'], b['ham'], ' | '.join(b['lot'])))
        print('Loại trừ theo lý do (số chuỗi):')
        for ly_do, n in sorted(dem.items(), key=lambda x: -x[1]):
            print('  %4d  %s' % (n, ly_do))
        print('Chuỗi lọt: %d' % len(lot))
        return 1 if lot else 0
    if '--kiem-id' in argv:              # mảnh của mục bổ sung có trong Phụ lục A phải mang đúng ID phụ lục ghi (review delta B24-1a)
        with open(os.path.join(thu_muc_spec(argv), 'bang-ke-chuc-nang.md'), encoding='utf-8') as f:
            dem = {}
            co, lech = kiem_id(f.read(), dem)
        for x in lech:
            print('%s\t%s\t%s\tPhụ lục A: %s' % x)
        print('Mảnh khớp đúng Phụ lục A, cùng giao diện (đã kiểm): %d, gắn lệch ID: %d (%.1f%%)' % (co, len(lech), 100.0 * len(lech) / co if co else 0))
        print('Không kiểm được (gắn tay theo mã): chỉ khớp chuỗi con %d, phụ lục chỉ ghi giao diện kia %d, không có ở phụ lục %d'
              % (dem.get('con', 0), dem.get('khac', 0), dem.get('', 0)))
        return 1 if lech else 0
    if '--kiem-diff' in argv:
        ra, tru = kiem_diff()
        for b in tru:
            print('loại trừ %s:%d\t%s' % (b['tep'], b['dong'], b['chu']))
        for b in ra:
            print('%s:%d\t%s' % (b['tep'], b['dong'], b['chu']))
        if pr_cuoi():
            print('PR cuối (không còn kieu_moi): chuỗi đổi chưa có trong bảng kê hay loại trừ: %d (đã kê hay loại trừ: %d)' % (len(ra), len(tru)))
        else:
            print('Chuỗi đổi ngoài kieu_moi.chu(): %d (loại trừ có lý do: %d)' % (len(ra), len(tru)))
        return 1 if ra else 0
    dung(argv)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
