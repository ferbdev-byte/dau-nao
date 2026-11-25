# -*- coding: utf-8 -*-
"""Giữ quy tắc ghi an toàn của máy chủ (B22 T013, C1; phần van-phong và cong-cu/phat-hanh.py; phần tram/ thêm ở PR sau).

1. Mọi chỗ mở tệp để ghi, đổi tên, chép, dời, liên kết, ghi zip trong mã máy chủ đi qua thienkhu/ghi_an_toan.py; chỗ nào còn gọi thẳng phải
   nằm trong DUOC (tệp, đúng chữ của LỜI GỌI theo ast.unparse, lý do): chép vào tệp tạm rồi thay_tam, đổi tên một bước cùng ổ bằng os.replace /
   os.rename (hạng C), mã riêng của lính canh, hay nhật ký xoay vòng (hạng L) theo data-model.md §3. Xét từng lời gọi, không theo cả dòng: một
   lời gọi được phép không che lời gọi khác cùng dòng (review Codex gói 2 mục 10). Chỗ ghi mới chưa xếp hạng thì bài hỏng.
   Không bao giờ miễn: shutil.move (đổi tên hỏng thì nó chép vào tên đích rồi xoá nguồn: bị giết giữa chừng để lại đích dở) và chép đè thẳng
   lên đích thật (gói 2 mục 1, 2).
   Quét mọi tệp .py/.pyw của van-phong (trừ NGOAI, có lý do) và cong-cu/phat-hanh.py (FR-035).
2. Hằng đường dẫn sổ quan trọng (hạng Q) không còn bị open()/json.load thẳng: đọc qua doc_json.
3. Mọi sổ Q trong Nhat-ky có trong hằng TEP_Q của bước phục hồi; phuc_hoi.py không nhắc thư mục nhân viên.
Chỉ đọc mã nguồn (cây cú pháp ast, không dò theo dòng chữ), không chạy gì. Chạy riêng: python van-phong/test_server.py test_quy_tac_ghi"""
import re

from khung import *  # noqa: F401,F403

_HAM_GHI = {'os.replace', 'os.rename', 'os.renames', 'os.link', 'os.symlink', 'os.truncate',
            'shutil.copyfile', 'shutil.copy2', 'shutil.copy', 'shutil.move', 'shutil.copytree'}
_PHUONG_THUC_GHI = ('write_text', 'write_bytes', 'touch', 'hardlink_to', 'symlink_to', 'link_to')   # pathlib.Path
_HAM_MO = {'open', 'io.open', 'os.fdopen', 'codecs.open', 'gzip.open', 'bz2.open', 'lzma.open', 'tarfile.open'}   # chế độ ở đối số thứ hai
_CO_GHI = {'O_WRONLY', 'O_RDWR', 'O_CREAT', 'O_APPEND', 'O_TRUNC', 'O_EXCL'}
_LA_CHE_DO = re.compile(r'^[rwxabtU+]+$')


def _ten_ham(f):
    """Tên chấm của chỗ được gọi: open, os.replace, zf.open, zipfile.ZipFile; phần không phải tên thì là '?'."""
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute):
        return _ten_ham(f.value) + '.' + f.attr
    return '?'


def _hang(m):
    """Chế độ mở: chuỗi khi là hằng chuỗi, None khi không có hay là hằng khác chuỗi, '?' khi là biểu thức (không biết, coi là ghi)."""
    if m is None or (isinstance(m, ast.Constant) and not isinstance(m.value, str)):
        return None
    return m.value if isinstance(m, ast.Constant) else '?'


def _che_do(c, ten):
    """Chế độ mở của một lời gọi open: mode= trước; hàm mở của mô-đun (open, io.open, os.fdopen...) lấy đối số thứ hai; phương thức .open của
    đối tượng (Path.open có chế độ ở đối số đầu, ZipFile.open ở đối số thứ hai) lấy đối số đầu khi nó là hằng chuỗi dạng chế độ, không thì
    đối số thứ hai."""
    k = next((k.value for k in c.keywords if k.arg == 'mode'), None)
    if k is not None:
        return _hang(k)
    if ten in _HAM_MO:
        return _hang(c.args[1]) if len(c.args) >= 2 else None
    a = c.args[0] if c.args else None
    if isinstance(a, ast.Constant) and isinstance(a.value, str) and _LA_CHE_DO.match(a.value):
        return a.value
    # shortcut: p.open(bien) chỉ một đối số là biểu thức thì không biết là Path.open(chế độ) hay zf.open(tên): coi là đọc; mã có dạng đó thì
    # đổi sang chế độ hằng hay thêm luật ở đây
    return _hang(c.args[1]) if len(c.args) >= 2 else None


def _ghi_theo_che_do(m):
    return m is not None and (m == '?' or any(ch in m for ch in 'wax+'))


def _la_ghi(c):
    ten = _ten_ham(c.func)
    cuoi = ten.rsplit('.', 1)[-1]
    la_pt = isinstance(c.func, ast.Attribute)
    if ten in _HAM_GHI or (la_pt and cuoi in _PHUONG_THUC_GHI):
        return True
    if ten == 'os.open':                           # cờ ghi trong đối số thứ hai; cờ không phải tên O_* (biến) thì coi là ghi
        co = c.args[1] if len(c.args) >= 2 else next((k.value for k in c.keywords if k.arg == 'flags'), None)
        ten_co = {n.attr if isinstance(n, ast.Attribute) else n.id for n in ast.walk(co) if isinstance(n, (ast.Attribute, ast.Name))} if co else set()
        return bool(ten_co & _CO_GHI) or not any(t.startswith('O_') for t in ten_co)
    if la_pt and cuoi in ('rename', 'replace') and len(c.args) == 1 and not c.keywords:
        return True                                # Path.rename(đích) / Path.replace(đích); str.replace cần hai đối số
    if cuoi in ('open', 'fdopen'):                 # open, io.open, os.fdopen, Path.open, zf.open, tarfile.open: ghi khi chế độ có w, a, x, +
        return _ghi_theo_che_do(_che_do(c, ten))
    if cuoi == 'ZipFile':
        m = _hang(c.args[1]) if len(c.args) >= 2 else _hang(next((k.value for k in c.keywords if k.arg == 'mode'), None))
        return m is not None and (m == '?' or m[:1] in ('w', 'a', 'x'))
    return False


def cho_ghi(nguon):
    """[(dòng, chữ của lời gọi theo ast.unparse)] của mọi lời gọi mở tệp để ghi, đổi tên, chép, dời, liên kết, ghi zip trong một mã nguồn."""
    return sorted((n.lineno, ast.unparse(n)) for n in ast.walk(ast.parse(nguon)) if isinstance(n, ast.Call) and _la_ghi(n))


def chua_xep(rel, nguon, duoc=None):
    """(['tệp:dòng: lời gọi' chưa xếp hạng], {chỉ số mục DUOC đã khớp}): mỗi lời gọi khớp một mục khi đúng tệp và đúng chữ lời gọi."""
    duoc = DUOC if duoc is None else duoc
    la, dung = [], set()
    for i, goi in cho_ghi(nguon):
        k = [j for j, (t, g, _) in enumerate(duoc) if t == rel and g == goi]
        if k:
            dung.update(k)
        else:
            la.append('%s:%d: %s' % (rel, i, goi))
    return la, dung


# (tệp tính từ gốc repo, chữ lời gọi theo ast.unparse, lý do theo data-model.md §3)
DUOC = (
    ('van-phong/canh-gac.pyw', "open(tam, 'w', encoding='utf-8')", 'lính canh: tên tạm cố định tin-hieu-song.json.tmp, flush + fsync (mã riêng)'),
    ('van-phong/canh-gac.pyw', 'os.replace(tam, TRANG_THAI)', 'lính canh: thay sau fsync'),
    ('van-phong/canh-gac.pyw', "os.replace(LOG, LOG + '.1')", 'nhật ký lính canh xoay vòng (L)'),
    ('van-phong/canh-gac.pyw', "open(LOG, 'a', encoding='utf-8')", 'nhật ký lính canh nối dòng (N, không đồng bộ đĩa)'),
    ('van-phong/canh-gac.pyw', "open(BEAT, 'w')", 'canh-gac.beat: chỉ xét giờ sửa (L)'),
    ('van-phong/thienkhu/khoi_phuc.py', "shutil.copy2(os.path.join(kho, v['tep']), tam)", 'chép vào tệp tạm (tên ten_tam) rồi thay_tam'),
    ('van-phong/thienkhu/ky_nang.py', 'shutil.copyfile(os.path.join(nguon, rel), d)', 'dựng trong thư mục tạm ten_tam(thu_muc=True) rồi thay_tam'),
    ('van-phong/thienkhu/ky_nang.py', "open(d, 'w', encoding='utf-8', newline='')", 'dựng trong thư mục tạm rồi thay_tam'),
    ('van-phong/thienkhu/lay_lai.py', 'os.rename(tam, dich)', 'đặt tên không đè cho bản chép đã fsync (C)'),
    ('van-phong/thienkhu/lay_lai.py', 'shutil.copy2(ban, tam)', 'chép vào tệp tạm (.dang-ghi, hay .stversions khi chưa đặt chỗ) rồi dong_bo'),
    ('van-phong/thienkhu/may_chu/an_giang.py', "os.replace(AG_CU, AG_CU[:-len('.json')] + '.da-nhap.json')", 'đổi tên dấu app cũ sau khi nhập (C)'),
    ('van-phong/thienkhu/may_chu/cap_nhat.py', "open(os.path.join(LOG_DIR, KIEM_LOG), 'wb')", 'nhật ký tiến trình con của lượt kiểm, mở lại mỗi lượt (L)'),
    ('van-phong/thienkhu/may_chu/phat_hanh.py', "open(os.path.join(LOG_DIR, SO_LOG), 'wb')", 'nhật ký tiến trình con của lượt phát hành, mở lại mỗi lượt (L)'),
    ('van-phong/thienkhu/may_chu/chia_se.py', 'os.link(nguon, tam)', 'liên kết cứng vào tệp tạm rồi thay_tam'),
    ('van-phong/thienkhu/may_chu/chia_se.py', 'shutil.copy2(nguon, tam)', 'chép vào tệp tạm rồi thay_tam'),
    ('van-phong/thienkhu/ocr.py', 'os.rename(NHO_KIN + duoi, ten + duoi)', 'giữ ngăn kín hỏng dưới tên khác (C)'),
    ('van-phong/thienkhu/ocr.py', 'os.replace(p, dich)', 'dời tệp lạ khỏi ngăn nhớ, đã kiểm đích chưa có (C)'),
    ('van-phong/thienkhu/phien_ban.py', 'shutil.copy2(p, tam)', 'chép vào tệp tạm rồi so mã băm, thay_tam'),
    ('van-phong/thienkhu/phong/drive.py', 'os.replace(os.path.join(goc, rel), den)', 'dời bản bị rút vào Rut: đổi tên một bước (C)'),
    ('van-phong/thienkhu/phong/so_sach.py', 'shutil.copyfile(os.path.join(goc, rel), tam)', 'chép vào tệp tạm rồi thay_tam'),
    ('van-phong/thienkhu/tai_lieu.py', 'shutil.copyfile(nguon, tam)', 'chép vào tệp tạm rồi so mã băm, thay_tam'),
    ('van-phong/thienkhu/tai_lieu.py', 'os.replace(nguon, dich)', 'xếp tài liệu vào mục: đổi tên một bước (C)'),
    ('van-phong/thienkhu/vong.py', "os.replace(cu, '%s.%d' % (duong, i + 1))", 'server.log xoay vòng (L)'),
    ('van-phong/thienkhu/vong.py', "os.replace(duong, duong + '.1')", 'server.log xoay vòng (L)'),
    ('cong-cu/phat-hanh.py', "open(dich, 'wb')", 'bung zip Syncthing vào tệp tạm ten_tam rồi thay_tam'),
    ('cong-cu/phat-hanh.py', 'shutil.copyfile(exe, tam)', 'chép Tram.exe vào tệp tạm, so mã băm, fsync'),
    ('cong-cu/phat-hanh.py', "open(tam, 'r+b')", 'mở để fsync bản chép tạm'),
    ('cong-cu/phat-hanh.py', 'os.replace(tam, dich)', 'thay Tram.exe bằng bản chép đã fsync'),
    ('cong-cu/phat-hanh.py', 'shutil.copyfile(ra, tam)', 'chép tệp cài vào tệp tạm, so mã băm, thay_tam'),
)
# tệp .py/.pyw của van-phong không quét, kèm lý do
NGOAI = {
    'van-phong/test_server.py': 'chạy bộ kiểm thử, không phải mã vận hành',
    'van-phong/src/build.py': 'dựng index.html lúc phát triển; máy host chỉ chạy build.py --check (cap_nhat.py), không ghi',
}
GAT = 'van-phong/thienkhu/ghi_an_toan.py'   # chính bộ chuyển ghi an toàn: không xét chỗ ghi của nó (các bài sổ Q vẫn quét nó)
# Hằng đường dẫn sổ quan trọng (hạng Q) của máy chủ: chỉ đọc qua ghi_an_toan.doc_json
HANG_Q = ('AG_FILE', 'GY_BAO_FILE', 'CS_FILE', 'DOI_MAY_FILE', 'LL_FILE', 'GD_FILE', 'QL_FILE', 'BT_FILE', 'DL_FILE', 'TL_CHO_FILE', 'TL_CHOT_FILE',
          'AI_FILE', 'LICH_FILE', 'KN_FILE', 'HOC_FILE', 'DRIVE_SO')   # DRIVE_SO: Luu-tru\_Drive\_so.json (review M v2 PHẢI SỬA 3)
# Sổ Q trong Nhat-ky (data-model.md §3b): mỗi tên một chỗ ghi bak=True
Q_NHAT_KY = ('an-giang.json', 'bao-thieu.json', 'chot-ngay.json', 'dieu-le-de-xuat.json', 'doi-may-chu.json', 'drive-chia-se.json', 'giao-dich.json',
             'goi-ai.json', 'gop-y-da-bao.json', 'hoc-tung-ban.json', 'kinh-nghiem.json', 'lay-lai.json', 'lich.json', 'quan-ly-hoi-chu.json',
             'sao-luu.json', 'tu-phat-hanh.json', 'xin-tai-lieu.json')


def _rel(p):
    return os.path.relpath(p, GOC).replace(os.sep, '/')


def _cac_tep():
    ds = [os.path.join(GOC, 'cong-cu', 'phat-hanh.py')]
    for goc, dirs, fs in os.walk(HERE):
        dirs[:] = [d for d in dirs if d not in ('__pycache__', 'vendor')]
        ds += [os.path.join(goc, f) for f in fs if f.endswith(('.py', '.pyw'))]
    return sorted(p for p in ds if _rel(p) not in NGOAI)


def _doc(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


class QuyTacGhiMayChu(unittest.TestCase):
    def test_bo_quet_bat_moi_dang_ghi(self):
        """Tự kiểm bộ quét: các dạng ghi bị bắt, mỗi dạng một lời gọi; mở để đọc thì không (review M v2 PHẢI SỬA 1, Codex gói 2 mục 10)."""
        ghi = ["with open(os.path.join(a, 'b'), 'w') as f:", "f = open(p + '.tam', 'w')", "open(_p(kho) + '.tmp', mode='a')", "open(x, 'r+b')",
               "open(p, che_do)", "io.open(os.path.join(a, b), 'xb')", "os.fdopen(fd, 'wb')", "os.replace(a, b)", "os.rename(a, b)", "os.link(a, b)",
               "shutil.copy2(a, b)", "shutil.copyfile(a, b)", "shutil.move(a, b)", "shutil.copytree(a, b)", "zipfile.ZipFile(z, 'w')",
               "ZipFile(os.path.join(a, b), mode='a')", "pathlib.Path(p).write_text(s)", "x = [open(os.path.join(d, n), 'ab') for n in ds]",
               "with Path(p).open('wb') as f:", "p.open('a', encoding='utf-8')", "p.open(mode='w')", "zf.open(muc, 'w')", "gzip.open(p, 'wt')",
               "os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL)", "os.open(p, co)", "p.touch()", "p.rename(q)", "p.replace(q)",
               "p.hardlink_to(q)", "os.symlink(a, b)", "os.truncate(p, 0)", "os.renames(a, b)"]
        doc = ["open(p)", "open(os.path.join(a, 'b'), 'rb')", "open(p, encoding='utf-8')", "zf.open(muc)", "zipfile.ZipFile(z)",
               "zipfile.ZipFile(z, 'r')", "os.path.join(a, 'w')", "f.write(s)", "Path(p).open()", "p.open('rb')", "p.open(encoding='utf-8')",
               "s.replace('a', 'b')", "d.replace(year=2020)", "os.open(p, os.O_RDONLY | os.O_BINARY)", "Image.open(p)", "webbrowser.open(url, 2)"]
        for s in ghi:
            self.assertEqual(len(cho_ghi(s + '\n    pass' if s.endswith(':') else s)), 1, s)
        for s in doc:
            self.assertEqual(cho_ghi(s), [], s)
        self.assertEqual([i for i, _ in cho_ghi("x = 1\nwith open(\n    os.path.join(a, 'b'),\n    'w') as f:\n    pass\n")], [2])

    def test_xet_theo_tung_loi_goi(self):
        """Một lời gọi được phép không che lời gọi ghi khác cùng dòng; mục phải đúng chữ cả lời gọi, không phải một đoạn của nó."""
        duoc = (('a.py', 'os.replace(tam, dich)', 'thử'),)
        self.assertEqual(chua_xep('a.py', "os.replace(tam, dich); f = open(x, 'w')\n", duoc), (["a.py:1: open(x, 'w')"], {0}))
        self.assertEqual(chua_xep('a.py', 'os.replace(tam, dich + "x")\n', duoc)[0], ["a.py:1: os.replace(tam, dich + 'x')"])
        self.assertEqual(chua_xep('b.py', 'os.replace(tam, dich)\n', duoc)[0], ['b.py:1: os.replace(tam, dich)'])
        self.assertEqual(chua_xep('a.py', 'os.replace(tam,\n           dich)\n', duoc), ([], {0}))

    def test_duoc_khong_mien_dang_ghi_cam(self):
        """shutil.move không bao giờ là đổi tên một bước; chép đè Tram.exe lên đích thật không được miễn (Codex gói 2 mục 1, 2)."""
        self.assertEqual([d[:2] for d in DUOC if d[1].startswith('shutil.move(')], [])
        self.assertNotIn(('cong-cu/phat-hanh.py', 'shutil.copyfile(tam, dich)'), [d[:2] for d in DUOC])

    def test_quet_du_mo_dun_van_hanh(self):
        """Mọi tệp .py/.pyw của van-phong được quét, trừ NGOAI (FR-035); mục NGOAI phải còn tồn tại."""
        co = {_rel(p) for p in _cac_tep()}
        for t in ('van-phong/server.py', 'van-phong/canh-gac.pyw', 'van-phong/doi_tho.py', 'cong-cu/phat-hanh.py',
                  'van-phong/thienkhu/may_chu/nen.py'):
            self.assertIn(t, co)
        self.assertEqual([t for t in NGOAI if not os.path.isfile(os.path.join(GOC, *t.split('/')))], [])

    def test_moi_cho_ghi_thang_deu_da_xep_hang(self):
        la, dung = [], set()
        for p in _cac_tep():
            if _rel(p) == GAT:
                continue
            a, b = chua_xep(_rel(p), _doc(p))
            la += a
            dung |= b
        self.assertEqual(la, [], 'chỗ ghi thẳng chưa xếp hạng (dùng ghi_an_toan, hay thêm vào DUOC kèm lý do theo data-model.md §3)')
        self.assertEqual([DUOC[j][:2] for j in range(len(DUOC)) if j not in dung], [], 'mục DUOC không còn khớp lời gọi nào: bỏ đi')

    def test_so_quan_trong_chi_doc_qua_doc_json(self):
        """Không lời gọi open nào có hằng sổ Q (tên trơn hay mo_dun.TEN) trong đường dẫn: đọc qua doc_json."""
        la = []
        for p in _cac_tep():
            nguon = _doc(p)
            dong = nguon.splitlines()
            for n in ast.walk(ast.parse(nguon)):
                if isinstance(n, ast.Call) and _ten_ham(n.func).rsplit('.', 1)[-1] in ('open', 'load') and n.args and any(
                        (isinstance(x, ast.Name) and x.id in HANG_Q) or (isinstance(x, ast.Attribute) and x.attr in HANG_Q) for x in ast.walk(n.args[0])):
                    la.append('%s:%d: %s' % (_rel(p), n.lineno, dong[n.lineno - 1].strip()))
        self.assertEqual(la, [])

    def test_so_q_trong_nhat_ky_deu_duoc_kiem_luc_khoi_dong(self):
        from thienkhu.may_chu import phuc_hoi
        self.assertEqual(sorted(phuc_hoi.TEP_Q), sorted(Q_NHAT_KY))
        # hằng NAME = os.path.join(LOG_DIR, '<tên>.json') mà mã ghi bằng ghi_json(NAME, ..., bak=True): tên đó phải có trong TEP_Q
        hang = {}
        for p in _cac_tep():
            for m in re.finditer(r"^(\w+)\s*=\s*os\.path\.join\(LOG_DIR,\s*'([\w.-]+\.json)'\)", _doc(p), re.M):
                hang[m.group(1)] = m.group(2)
        thieu = []
        for p in _cac_tep():
            for dong in _doc(p).splitlines():
                m = re.search(r'ghi_json\((\w+),.*bak=True', dong)
                if m and m.group(1) in hang and hang[m.group(1)] not in phuc_hoi.TEP_Q:
                    thieu.append(hang[m.group(1)])
        self.assertEqual(thieu, [])

    def test_phuc_hoi_khong_nhac_thu_muc_nhan_vien(self):
        self.assertNotIn('Nhan-vien', _doc(os.path.join(HERE, 'thienkhu', 'may_chu', 'phuc_hoi.py')))
