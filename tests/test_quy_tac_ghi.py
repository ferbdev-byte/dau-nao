# -*- coding: utf-8 -*-
"""Giữ quy tắc ghi an toàn của máy chủ (B22 T013, C1; phần van-phong và cong-cu/phat-hanh.py; phần tram/ thêm ở PR sau).

1. Mọi chỗ mở tệp để ghi, đổi tên, chép, dời, liên kết cứng, ghi zip trong mã máy chủ đi qua thienkhu/ghi_an_toan.py; chỗ nào còn gọi thẳng
   phải nằm trong DUOC (tệp, đoạn dòng, lý do): chép vào tệp tạm rồi thay_tam, đổi tên một bước cùng ổ (hạng C), mã riêng của lính canh, hay
   nhật ký xoay vòng (hạng L) theo data-model.md §3. Chỗ ghi mới chưa xếp hạng thì bài hỏng.
2. Hằng đường dẫn sổ quan trọng (hạng Q) không còn bị open()/json.load thẳng: đọc qua doc_json.
3. Mọi sổ Q trong Nhat-ky có trong hằng TEP_Q của bước phục hồi; phuc_hoi.py không nhắc thư mục nhân viên.
Chỉ đọc mã nguồn, không chạy gì. Chạy riêng: python van-phong/test_server.py test_quy_tac_ghi"""
import re

from khung import *  # noqa: F401,F403

_GHI = re.compile(r"open\([^)]*['\"](w|a|x|wb|ab|xb|w\+|a\+|r\+b?)['\"]|os\.replace\(|os\.rename\(|shutil\.(copyfile|copy2|copy|move|copytree)\("
                  r"|os\.link\(|ZipFile\([^)]*['\"]w['\"]")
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
    ('van-phong/thienkhu/lay_lai.py', 'shutil.copy2(ban, tam)', 'chép vào tệp tạm trong .stversions rồi fsync'),
    ('van-phong/thienkhu/lay_lai.py', "with open(tam, 'r+b') as f:", 'mở để fsync bản chép tạm'),
    ('van-phong/thienkhu/may_chu/an_giang.py', "os.replace(AG_CU, AG_CU[:-len('.json')] + '.da-nhap.json')", 'đổi tên dấu app cũ sau khi nhập (C)'),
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
          'AI_FILE', 'LICH_FILE', 'KN_FILE', 'HOC_FILE')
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
    def test_moi_cho_ghi_thang_deu_da_xep_hang(self):
        la, dung = [], set()
        for p in _cac_tep():
            r = _rel(p)
            if r == 'van-phong/thienkhu/ghi_an_toan.py':
                continue
            for i, dong in enumerate(_doc(p).splitlines(), 1):
                if not _GHI.search(dong):
                    continue
                k = [j for j, (t, doan, _) in enumerate(DUOC) if t == r and doan in dong]
                if k:
                    dung.update(k)
                else:
                    la.append('%s:%d: %s' % (r, i, dong.strip()))
        self.assertEqual(la, [], 'chỗ ghi thẳng chưa xếp hạng (dùng ghi_an_toan, hay thêm vào DUOC kèm lý do theo data-model.md §3)')
        self.assertEqual([DUOC[j][:2] for j in range(len(DUOC)) if j not in dung], [], 'mục DUOC không còn khớp dòng nào: bỏ đi')

    def test_so_quan_trong_chi_doc_qua_doc_json(self):
        la = []
        mau = re.compile(r'(open|json\.load)\(\s*(%s)\b' % '|'.join(HANG_Q))
        for p in _cac_tep():
            for i, dong in enumerate(_doc(p).splitlines(), 1):
                if mau.search(dong):
                    la.append('%s:%d: %s' % (_rel(p), i, dong.strip()))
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
