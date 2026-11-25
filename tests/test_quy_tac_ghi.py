# -*- coding: utf-8 -*-
"""Giữ quy tắc ghi an toàn của máy chủ (B22 T013, C1; phần van-phong và cong-cu/phat-hanh.py; phần tram/ thêm ở PR sau).

1. Mọi chỗ mở tệp để ghi, đổi tên, chép, dời, liên kết cứng, ghi zip trong mã máy chủ đi qua thienkhu/ghi_an_toan.py; chỗ nào còn gọi thẳng
   phải nằm trong DUOC (tệp, đoạn dòng, lý do): chép vào tệp tạm rồi thay_tam, đổi tên một bước cùng ổ (hạng C), mã riêng của lính canh, hay
   nhật ký xoay vòng (hạng L) theo data-model.md §3. Chỗ ghi mới chưa xếp hạng thì bài hỏng.
2. Hằng đường dẫn sổ quan trọng (hạng Q) không còn bị open()/json.load thẳng: đọc qua doc_json.
3. Mọi sổ Q trong Nhat-ky có trong hằng TEP_Q của bước phục hồi; phuc_hoi.py không nhắc thư mục nhân viên.
Chỉ đọc mã nguồn (cây cú pháp ast, không dò theo dòng chữ), không chạy gì. Chạy riêng: python van-phong/test_server.py test_quy_tac_ghi"""
import re

from khung import *  # noqa: F401,F403

_HAM_GHI = {'os.replace', 'os.rename', 'os.link', 'shutil.copyfile', 'shutil.copy2', 'shutil.copy', 'shutil.move', 'shutil.copytree'}


def _ten_ham(f):
    """Tên chấm của chỗ được gọi: open, os.replace, zf.open, zipfile.ZipFile; phần không phải tên thì là '?'."""
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute):
        return _ten_ham(f.value) + '.' + f.attr
    return '?'


def _che_do(c):
    """Chế độ mở của lời gọi (đối số thứ hai hay mode=): chuỗi, None khi không nêu, '?' khi không phải hằng chuỗi (không biết, coi là ghi)."""
    m = c.args[1] if len(c.args) >= 2 else next((k.value for k in c.keywords if k.arg == 'mode'), None)
    if m is None:
        return None
    return m.value if isinstance(m, ast.Constant) and isinstance(m.value, str) else '?'


def _la_ghi(c):
    ten = _ten_ham(c.func)
    cuoi = ten.rsplit('.', 1)[-1]
    if ten in _HAM_GHI or cuoi in ('write_text', 'write_bytes'):
        return True
    if cuoi in ('open', 'fdopen'):                 # open, io.open, os.fdopen, zf.open, tarfile.open: ghi khi chế độ có w, a, x, +
        m = _che_do(c)
        return m is not None and (m == '?' or any(ch in m for ch in 'wax+'))
    if cuoi == 'ZipFile':
        m = _che_do(c)
        return m is not None and (m == '?' or m[:1] in ('w', 'a', 'x'))
    return False


def cho_ghi(nguon):
    """[(dòng, chữ của dòng)] của mọi lời gọi mở tệp để ghi, đổi tên, chép, dời, liên kết cứng, ghi zip trong một mã nguồn Python."""
    dong = nguon.splitlines()
    return sorted((n.lineno, dong[n.lineno - 1]) for n in ast.walk(ast.parse(nguon)) if isinstance(n, ast.Call) and _la_ghi(n))
# (tệp tính từ gốc repo, đoạn có trong dòng, lý do theo data-model.md §3)
DUOC = (
    ('van-phong/canh-gac.pyw', "with open(tam, 'w', encoding='utf-8') as f:", 'lính canh: tên tạm cố định tin-hieu-song.json.tmp, flush + fsync (mã riêng)'),
    ('van-phong/canh-gac.pyw', 'os.replace(tam, TRANG_THAI)', 'lính canh: thay sau fsync'),
    ('van-phong/canh-gac.pyw', "os.replace(LOG, LOG + '.1')", 'nhật ký lính canh xoay vòng (L)'),
    ('van-phong/canh-gac.pyw', "with open(LOG, 'a', encoding='utf-8') as f:", 'nhật ký lính canh nối dòng (N, không đồng bộ đĩa)'),
    ('van-phong/canh-gac.pyw', "with open(BEAT, 'w') as f:", 'canh-gac.beat: chỉ xét giờ sửa (L)'),
    ('van-phong/thienkhu/giao_dich.py', 'shutil.move(nguon, dich)', 'dời vào khu cách ly: đổi tên một bước cùng ổ (C)'),
    ('van-phong/thienkhu/khoi_phuc.py', "shutil.copy2(os.path.join(kho, v['tep']), tam)", 'chép vào tệp tạm (tên ten_tam) rồi thay_tam'),
    ('van-phong/thienkhu/ky_nang.py', 'shutil.copyfile(os.path.join(nguon, rel), d)', 'dựng trong thư mục tạm ten_tam(thu_muc=True) rồi thay_tam'),
    ('van-phong/thienkhu/ky_nang.py', "with open(d, 'w', encoding='utf-8', newline='') as fh:", 'dựng trong thư mục tạm rồi thay_tam'),
    ('van-phong/thienkhu/lay_lai.py', 'os.rename(tam, dich)', 'đặt tên không đè cho bản chép đã fsync (C)'),
    ('van-phong/thienkhu/lay_lai.py', 'shutil.copy2(ban, tam)', 'chép vào tệp tạm (.dang-ghi, hay .stversions khi chưa đặt chỗ) rồi dong_bo'),
    ('van-phong/thienkhu/may_chu/an_giang.py', "os.replace(AG_CU, AG_CU[:-len('.json')] + '.da-nhap.json')", 'đổi tên dấu app cũ sau khi nhập (C)'),
    ('van-phong/thienkhu/may_chu/cap_nhat.py', "f = open(os.path.join(LOG_DIR, KIEM_LOG), 'wb')", 'nhật ký tiến trình con của lượt kiểm, mở lại mỗi lượt (L)'),
    ('van-phong/thienkhu/may_chu/phat_hanh.py', "so = open(os.path.join(LOG_DIR, SO_LOG), 'wb')", 'nhật ký tiến trình con của lượt phát hành, mở lại mỗi lượt (L)'),
    ('van-phong/thienkhu/may_chu/chia_se.py', 'os.link(nguon, tam)', 'liên kết cứng vào tệp tạm rồi thay_tam'),
    ('van-phong/thienkhu/may_chu/chia_se.py', 'shutil.copy2(nguon, tam)', 'chép vào tệp tạm rồi thay_tam'),
    ('van-phong/thienkhu/may_chu/tro_ly.py', 'shutil.move(dich, cu)', 'dời kỹ năng chung cũ vào Cho-xoa: đổi tên một bước (C)'),
    ('van-phong/thienkhu/may_chu/tro_ly.py', 'shutil.move(nguon, dich)', 'đặt kỹ năng vừa dựng: đổi tên một bước (C)'),
    ('van-phong/thienkhu/may_chu/web.py', 'shutil.move(dich, cu)', 'dời kỹ năng chung cũ vào Cho-xoa: đổi tên một bước (C)'),
    ('van-phong/thienkhu/ocr.py', 'os.rename(NHO_KIN + duoi, ten + duoi)', 'giữ ngăn kín hỏng dưới tên khác (C)'),
    ('van-phong/thienkhu/ocr.py', 'os.replace(p, dich)', 'dời tệp lạ khỏi ngăn nhớ, đã kiểm đích chưa có (C)'),
    ('van-phong/thienkhu/phien_ban.py', 'shutil.copy2(p, tam)', 'chép vào tệp tạm rồi so mã băm, thay_tam'),
    ('van-phong/thienkhu/phong/drive.py', 'os.replace(os.path.join(goc, rel), den)', 'dời bản bị rút vào Rut: đổi tên một bước (C)'),
    ('van-phong/thienkhu/phong/so_sach.py', 'shutil.copyfile(os.path.join(goc, rel), tam)', 'chép vào tệp tạm rồi thay_tam'),
    ('van-phong/thienkhu/tai_lieu.py', 'shutil.copyfile(nguon, tam)', 'chép vào tệp tạm rồi so mã băm, thay_tam'),
    ('van-phong/thienkhu/tai_lieu.py', 'os.replace(nguon, dich)', 'xếp tài liệu vào mục: đổi tên một bước (C)'),
    ('van-phong/thienkhu/vong.py', "os.replace(cu, '%s.%d' % (duong, i + 1))", 'server.log xoay vòng (L)'),
    ('van-phong/thienkhu/vong.py', "os.replace(duong, duong + '.1')", 'server.log xoay vòng (L)'),
    ('cong-cu/phat-hanh.py', "with zf.open(muc) as r, open(dich, 'wb') as w:", 'bung zip Syncthing vào tệp tạm ten_tam rồi thay_tam'),
    ('cong-cu/phat-hanh.py', 'shutil.copyfile(exe, tam)', 'chép Tram.exe vào tệp tạm, so mã băm, fsync'),
    ('cong-cu/phat-hanh.py', "with open(tam, 'r+b') as f:", 'mở để fsync bản chép tạm'),
    ('cong-cu/phat-hanh.py', 'os.replace(tam, dich)', 'thay Tram.exe bằng bản chép đã fsync'),
    ('cong-cu/phat-hanh.py', 'shutil.copyfile(tam, dich)', 'Tram.exe đang bị giữ: chép đè 3 lần như trước, so mã băm trước khi ghi phiếu'),
    ('cong-cu/phat-hanh.py', 'shutil.copyfile(ra, tam)', 'chép tệp cài vào tệp tạm, so mã băm, thay_tam'),
)
# Hằng đường dẫn sổ quan trọng (hạng Q) của máy chủ: chỉ đọc qua ghi_an_toan.doc_json
HANG_Q = ('AG_FILE', 'GY_BAO_FILE', 'CS_FILE', 'DOI_MAY_FILE', 'LL_FILE', 'GD_FILE', 'QL_FILE', 'BT_FILE', 'DL_FILE', 'TL_CHO_FILE', 'TL_CHOT_FILE',
          'AI_FILE', 'LICH_FILE', 'KN_FILE', 'HOC_FILE', 'DRIVE_SO')   # DRIVE_SO: Luu-tru\_Drive\_so.json (review M v2 PHẢI SỬA 3)
# Sổ Q trong Nhat-ky (data-model.md §3b): mỗi tên một chỗ ghi bak=True
Q_NHAT_KY = ('an-giang.json', 'bao-thieu.json', 'chot-ngay.json', 'dieu-le-de-xuat.json', 'doi-may-chu.json', 'drive-chia-se.json', 'giao-dich.json',
             'goi-ai.json', 'gop-y-da-bao.json', 'hoc-tung-ban.json', 'kinh-nghiem.json', 'lay-lai.json', 'lich.json', 'quan-ly-hoi-chu.json',
             'sao-luu.json', 'tu-phat-hanh.json', 'xin-tai-lieu.json')


def _cac_tep():
    ds = [os.path.join(GOC, 'cong-cu', 'phat-hanh.py'), os.path.join(HERE, 'canh-gac.pyw'), os.path.join(HERE, 'server.py')]
    for goc, dirs, fs in os.walk(os.path.join(HERE, 'thienkhu')):
        dirs[:] = [d for d in dirs if d != '__pycache__']
        ds += [os.path.join(goc, f) for f in fs if f.endswith('.py')]
    return sorted(ds)


def _rel(p):
    return os.path.relpath(p, GOC).replace(os.sep, '/')


def _doc(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


class QuyTacGhiMayChu(unittest.TestCase):
    def test_bo_quet_bat_moi_dang_ghi(self):
        """Tự kiểm bộ quét: dạng ghi hay gặp nhất (open của một biểu thức có ngoặc) bị bắt; mở để đọc thì không (review M v2 PHẢI SỬA 1)."""
        ghi = ["with open(os.path.join(a, 'b'), 'w') as f:", "f = open(p + '.tam', 'w')", "open(_p(kho) + '.tmp', mode='a')", "open(x, 'r+b')",
               "open(p, che_do)", "io.open(os.path.join(a, b), 'xb')", "os.fdopen(fd, 'wb')", "os.replace(a, b)", "os.rename(a, b)", "os.link(a, b)",
               "shutil.copy2(a, b)", "shutil.copyfile(a, b)", "shutil.move(a, b)", "shutil.copytree(a, b)", "zipfile.ZipFile(z, 'w')",
               "ZipFile(os.path.join(a, b), mode='a')", "pathlib.Path(p).write_text(s)", "x = [open(os.path.join(d, n), 'ab') for n in ds]"]
        doc = ["open(p)", "open(os.path.join(a, 'b'), 'rb')", "open(p, encoding='utf-8')", "zf.open(muc)", "zipfile.ZipFile(z)",
               "zipfile.ZipFile(z, 'r')", "os.path.join(a, 'w')", "f.write(s)"]
        for s in ghi:
            self.assertEqual(len(cho_ghi(s + '\n    pass' if s.endswith(':') else s)), 1, s)
        for s in doc:
            self.assertEqual(cho_ghi(s), [], s)
        self.assertEqual([i for i, _ in cho_ghi("x = 1\nwith open(\n    os.path.join(a, 'b'),\n    'w') as f:\n    pass\n")], [2])

    def test_moi_cho_ghi_thang_deu_da_xep_hang(self):
        la, dung = [], set()
        for p in _cac_tep():
            r = _rel(p)
            if r == 'van-phong/thienkhu/ghi_an_toan.py':
                continue
            for i, dong in cho_ghi(_doc(p)):
                k = [j for j, (t, doan, _) in enumerate(DUOC) if t == r and doan in dong]
                if k:
                    dung.update(k)
                else:
                    la.append('%s:%d: %s' % (r, i, dong.strip()))
        self.assertEqual(la, [], 'chỗ ghi thẳng chưa xếp hạng (dùng ghi_an_toan, hay thêm vào DUOC kèm lý do theo data-model.md §3)')
        self.assertEqual([DUOC[j][:2] for j in range(len(DUOC)) if j not in dung], [], 'mục DUOC không còn khớp dòng nào: bỏ đi')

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
