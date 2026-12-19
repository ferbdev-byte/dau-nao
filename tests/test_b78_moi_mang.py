# -*- coding: utf-8 -*-
"""B78: mọi tính năng Bàn Việc <-> máy chủ chạy ở mọi mạng; kênh bàn (mạng nội bộ, tram/kenh.py) chỉ là đường nhanh (GIAO-THUC mục 22).

Quét tĩnh tram/*.py: mô-đun nào dùng kênh bàn (import kenh, hay lấy kenh_mac_dinh) phải có đường hộp thư (ghi phiếu vào thư mục một vòng hộp
thư của máy chủ đọc, và đọc tệp vòng đó đẩy về), hoặc nằm trong danh sách ngoại lệ kèm lý do. Mọi loại tin bàn gửi qua /ban/tin, và mọi loại
máy chủ nhận ở /ban/tin, phải có đường hộp thư phía máy chủ (phiếu, hay tệp máy chủ đẩy sẵn) hoặc nằm trong danh sách ngoại lệ."""
import inspect
import re
import textwrap

from khung import *  # noqa: F401,F403
from thienkhu import giao_nguoi as gn, nhan_tin as nt
import kenh  # noqa: E402

TRAM = os.path.join(GOC, 'tram')

# Mô-đun dùng kênh bàn mà không cần đường hộp thư: không gửi tin tính năng nào (không gọi kenh.gui).
MO_DUN_CHI_LAN = {
    'khoi_dong.py': 'chỉ chạy kenh.chay và đọc kenh.KT để báo đã nối máy chủ chưa',
    'giao_dien.py': 'chỉ gọi kenh.nho_mat_khau, kenh.day và đọc kenh.KT; tin tính năng đi qua giao_viec, tin_nhan, luat_ky_nang',
    'video_dau.py': 'B133: tệp video hàng chục MB, hộp thư đồng bộ chỉ chở .json, .md; không có kênh thì không khoá trang, không mất gì',
}
# Loại tin chỉ đi mạng nội bộ (hiện không có loại nào).
LOAI_CHI_LAN = {'/ban/video': 'B133: tệp video không đi hộp thư được; không có kênh thì Bàn Việc không khoá trang'}
# Loại tin không đi phiếu: máy chủ tự đẩy sẵn tệp này vào hộp thư mọi bàn.
DAY_SAN = {'ky_nang_lay': mc.ky_nang_hop.KH_MUC, 'giao_ds': mc.giao_hop.GH_DS, 'giao_ql': mc.giao_hop.GH_QL, 'tin_ds': mc.nhan_tin.NT_NHAN}
PHIEU_HOP = set(mc.ky_nang_hop.KH_LOAI) | set(gn.PHIEU_LOAI) | set(nt.PHIEU_LOAI) | set(mc.xin_tai_lieu.LOAI)      # loại tin vòng hộp thư của máy chủ nhận bằng phiếu
THU_MUC_PHIEU = {mc.ky_nang_hop.KH_HOI, mc.giao_hop.GH_HOI, mc.nhan_tin.NT_GUI, mc.xin_tai_lieu.XL_GUI, mc.nhat_ky_nhan.KEO_THU}         # thư mục phiếu các vòng đó đọc
TEP_DAY = {mc.ky_nang_hop.KH_DS, mc.giao_hop.GH_DS, mc.nhan_tin.NT_NHAN, mc.xin_tai_lieu.XL_NHAN, mc.nhat_ky_nhan.TD_TEN}                # tệp trả lời các vòng đó đẩy về
_LOAI = re.compile(r'^[a-z]+(?:_[a-z]+)+$')


def _cay(p):
    with open(p, encoding='utf-8') as f:
        return ast.parse(f.read(), p)


def _chuoi(cay):
    return {n.value for n in ast.walk(cay) if isinstance(n, ast.Constant) and isinstance(n.value, str)}


def _dung_kenh(cay):
    for n in ast.walk(cay):
        if isinstance(n, ast.Import) and any(a.name == 'kenh' for a in n.names):
            return True
        if isinstance(n, ast.ImportFrom) and (n.module == 'kenh' or any(a.name == 'kenh_mac_dinh' for a in n.names)):
            return True
    return False


def _loai_ban_gui(cay):
    """Loại tin bàn gửi: chữ đứng đầu trong lời gọi _goi/gui/kenh, và các bộ tên loại (LOAI, PHIEU, HOP_GHI...) mà trang hay phiếu đưa vào _goi."""
    ra = set()
    for n in ast.walk(cay):
        if isinstance(n, ast.Call) and n.args and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str):
            ten = n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, 'id', '')
            if ten in ('_goi', 'gui', 'kenh'):
                ra.add(n.args[0].value)
    for n in cay.body:
        if isinstance(n, ast.Assign) and isinstance(n.value, ast.Tuple) and n.value.elts:
            gt = [e.value for e in n.value.elts if isinstance(e, ast.Constant)]
            if len(gt) == len(n.value.elts) and all(isinstance(x, str) and _LOAI.match(x) for x in gt):
                ra.update(gt)
    return ra


def _loai_may_chu_nhan(ham):
    """Loại tin một hàm kenh của máy chủ nhận: các chữ so với biến loai (loai == 'x', loai in (...))."""
    ra = set()
    for n in ast.walk(ast.parse(textwrap.dedent(inspect.getsource(ham)))):
        if isinstance(n, ast.Compare) and isinstance(n.left, ast.Name) and n.left.id == 'loai':
            for c in n.comparators:
                for e in (c.elts if isinstance(c, (ast.Tuple, ast.List, ast.Set)) else [c]):
                    if isinstance(e, ast.Constant) and isinstance(e.value, str):
                        ra.add(e.value)
    return ra



class MoiMangQuetTinh(unittest.TestCase):
    def setUp(self):
        self.cay = {f: _cay(os.path.join(TRAM, f)) for f in sorted(os.listdir(TRAM)) if f.endswith('.py')}
        self.dung = [f for f, c in self.cay.items() if _dung_kenh(c)]

    def test_bang_duong_hop_thu_khop_kenh(self):
        self.assertTrue(THU_MUC_PHIEU <= set(kenh.HOP_B), 'Thư mục phiếu phải nằm trong kenh.HOP_B để kênh bàn chở được.')
        self.assertTrue(TEP_DAY | set(DAY_SAN.values()) <= set(kenh.HOP_H), 'Tệp máy chủ đẩy phải nằm trong kenh.HOP_H.')
        self.assertFalse(PHIEU_HOP & set(DAY_SAN), 'Một loại tin chỉ đi một đường hộp thư: phiếu, hay tệp đẩy sẵn.')

    def test_mo_dun_dung_kenh_co_duong_hop_thu(self):
        self.assertIn('luat_ky_nang.py', self.dung)                    # bộ quét còn thấy mô-đun dùng kênh
        for f in self.dung:
            with self.subTest(mo_dun=f):
                if f in MO_DUN_CHI_LAN:
                    goi = [n for n in ast.walk(self.cay[f]) if isinstance(n, ast.Attribute) and n.attr == 'gui'
                           and isinstance(n.value, ast.Name) and n.value.id == 'kenh']
                    self.assertFalse(goi, 'tram/%s nằm trong danh sách chỉ mạng nội bộ nhưng gọi kenh.gui: thêm đường hộp thư.' % f)
                    continue
                ch = _chuoi(self.cay[f])
                self.assertTrue(ch & THU_MUC_PHIEU and ch & TEP_DAY,
                                'tram/%s dùng kênh bàn (mạng nội bộ) mà chưa có đường hộp thư. Mọi tính năng Bàn Việc với máy chủ phải chạy ở '
                                'mọi mạng: ghi phiếu vào _hop-thu (như giao_viec, tin_nhan, luat_ky_nang) và đọc tệp máy chủ đẩy về, '
                                'hoặc ghi vào MO_DUN_CHI_LAN kèm lý do.' % f)

    def test_moi_loai_tin_co_duong_hop_thu(self):
        ban = set().union(*(_loai_ban_gui(self.cay[f]) for f in self.dung))
        may = set().union(*(_loai_may_chu_nhan(h) for h in (mc.ky_nang_tt.kenh, mc.giao_nguoi.kenh, mc.nhan_tin.kenh, mc.xin_tai_lieu.kenh)))
        self.assertTrue({'ky_nang_ds', 'giao_gui', 'tin_gui'} <= ban and {'ky_nang_de_xuat', 'giao_bam', 'tin_doc'} <= may)   # bộ quét còn chạy
        for loai in sorted(ban | may):
            with self.subTest(loai=loai):
                self.assertTrue(loai in PHIEU_HOP or loai in DAY_SAN or loai in LOAI_CHI_LAN,
                                'Tin "%s" chỉ đi được mạng nội bộ. Thêm đường hộp thư ở máy chủ (KH_LOAI, PHIEU_LOAI, hay tệp đẩy sẵn trong '
                                'DAY_SAN), hoặc ghi vào LOAI_CHI_LAN kèm lý do.' % loai)
