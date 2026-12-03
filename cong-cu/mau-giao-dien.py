# -*- coding: utf-8 -*-
"""Luật tách và so chuỗi người đọc của Bàn Việc cho các bài kiểm B24, và lệnh dựng lại tests/mau-giao-dien/dang-api.json.

    python cong-cu/mau-giao-dien.py     dựng lại dang-api.json (dạng mọi đường /api của Bàn Việc ở mã hiện có)

Bài kiểm nạp tệp này theo đường tệp để dùng tach_chu(), Kho, chuan(), doc_loai_tru() (tests/mau-giao-dien/README.md). Chỉ thư viện chuẩn.
Phần bảng kê của trang cũ (dựng bang-ke.tsv, chu-bang-ke.txt từ thư mục spec; --kiem-bang-ke, --kiem-id, --kiem-diff) đã bỏ ở B45 cùng trang cũ:
trang Bàn Việc viết lại không còn đi theo bảng kê đó. Các mẫu còn lại trong tests/mau-giao-dien/ là tệp viết tay.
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
    """Chỗ so: mảnh của một kho chữ (trước B45 là chu-bang-ke.txt, đã bỏ) và mẫu của loai-tru.txt."""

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


# ---------- dựng lại dang-api.json ----------
def main(argv):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
    r = subprocess.run(['git', 'merge-base', 'HEAD', 'origin/main'], cwd=GOC, capture_output=True)
    if r.returncode:
        raise SystemExit('git merge-base HEAD origin/main: ' + r.stderr.decode('utf-8', 'replace').strip())
    g = r.stdout.decode('utf-8').strip()               # commit gốc của PR: chỗ nhánh tách khỏi origin/main
    r = subprocess.run([sys.executable, '-c', 'import sys,json;sys.path.insert(0,"tests");import test_b24_api as t;print();print(json.dumps(t.chup(),ensure_ascii=True,sort_keys=True))'],
                       cwd=GOC, capture_output=True)
    if r.returncode:
        raise SystemExit('Không dựng được dang-api.json:\n' + r.stderr.decode('utf-8', 'replace')[-2000:])
    da = json.loads(r.stdout.decode('utf-8').strip().splitlines()[-1])
    with open(os.path.join(MAU, 'dang-api.json'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(dict({'goc': g}, **da), ensure_ascii=False, indent=1) + '\n')
    doc_loai_tru()                    # tệp viết tay: chỉ kiểm dạng
    print('Đã dựng tests/mau-giao-dien/dang-api.json ở gốc %s: %d đường /api.' % (g[:7], len(da['tra'])))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
