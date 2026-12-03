# -*- coding: utf-8 -*-
"""B24-6 (T070): khay M31 và hỏi Thoát M28 (data-model "Thông báo khay"; research R-03; design-decision mục 10; FR-030).

Mọi chữ khay đưa ra Windows (chữ gợi ý, menu, bong bóng, thông báo, hộp hỏi Thoát cũ) đi qua MỘT hàm khay._ve(loai, chu); bài thay nó trong
tiến trình bằng hàm ghi lại, nên chạy được trên CI không Windows. Quy tắc thông báo (ba loại, gộp 60 giây, cắt tên 60 ký tự, bỏ khi cửa sổ Bàn
Việc ở tiền cảnh) là hàm thuần trong khoi_dong, không đụng đĩa. Ca các dòng M31, M28 đăng ký vào sổ khung.CA; ca trả về chữ nó đọc được.
"""
import contextlib

from khung import *  # noqa: F401,F403
import khung as K

TRAM = os.path.join(GOC, 'tram')
THOAT = 'Thoát Bàn Việc?'
THOAT_CHU = ('Máy này sẽ thôi giữ tạm file, thôi lấy Google Drive và trợ lý thôi nhận việc, cho tới khi mở lại Bàn Việc. '
             'File đã lưu vẫn an toàn và vẫn đồng bộ về máy chủ như thường.')
THOAT_CU = ('Thoát Bàn Việc? Máy này sẽ thôi giữ tạm file, thôi lấy Google Drive và trợ lý thôi nhận việc cho tới khi mở lại BanViec.exe. '
            'File đã lưu vẫn đồng bộ về máy chủ như thường.')
HOI_HONG = 'Không mở được hộp hỏi. Thoát bằng nút Thoát Bàn Việc ở thẻ Máy này.'
_KHONG = object()


def setUpModule():
    getattr(K, 'bat_dau_b24', lambda: None)()


@contextlib.contextmanager
def doi(obj, **kv):
    cu = {k: getattr(obj, k, _KHONG) for k in kv}
    for k, v in kv.items():
        setattr(obj, k, v)
    try:
        yield
    finally:
        for k, v in cu.items():
            if v is _KHONG:
                delattr(obj, k)
            else:
                setattr(obj, k, v)


@contextlib.contextmanager
def thu_khay(bat=True, tra=None, hop_tra=0, hop_loi=False):
    """Bật cờ (bat), thay khay._ve (ghi (loai, chu), trả tra) và hop._ve (trả hop_tra, hay ném khi hop_loi). Trả (ve khay, ve hộp)."""
    import hop
    import kieu_moi
    import khay
    ve, vh = [], []

    def ve_khay(loai, chu):
        ve.append((loai, chu))
        return tra

    def ve_hop(loai, o):
        vh.append((loai, o))
        if hop_loi:
            raise RuntimeError('Tk không mở được (bài thử)')
        return hop_tra
    with doi(kieu_moi, BAT=bat), doi(khay, _ve=ve_khay, _MAN=['']), doi(hop, _ve=ve_hop, _mb=lambda c: None, _log=lambda c: None):
        yield ve, vh


def gy(*tra):
    """Bản góp ý như gop_y.xem trả: một góp ý mỗi phần tử, có lời đáp khi phần tử khác rỗng."""
    return {'ds': [{'ma': 'g%d' % i, 'loai': 'loi', 'nd': 'Nội dung góp ý riêng tư %d' % i, 'luc': 100 + i, 'xem': False, 'tra': t}
                   for i, t in enumerate(tra)]}


def vx(ten, ket_qua='Đã làm xong, số tiền 12.500.000', luc=200):
    """Một việc trong ngăn viec-xong như giao_dien._viec trả."""
    return {'ten': ten, 'luc': luc, 'ket_qua': ket_qua, 'tt': 'xong', 'ai': ''}


def chay_vong(buoc):
    """Chạy vong_khay qua các bước (luc, gop_y, viec_xong, tien_canh); trả các thông báo hiện ra [(luc, (tieu_de, chu, man))]."""
    import kieu_moi
    import khoi_dong
    st, ra = {}, []
    with doi(kieu_moi, BAT=True):           # vòng thông báo chỉ chạy khi cờ bật
        for luc, g, x, tc in buoc:
            tb = khoi_dong.vong_khay(st, khoi_dong.su_viec_khay(g, x), luc, tc)
            if tb:
                ra.append((luc, tb))
    return ra


# ---------------- ca theo dòng bảng kê (khung.CA): ca ngoài trình duyệt, trả chữ đọc được ----------------
def test_W_327_H_048_H_049_H_050_thong_bao(t=None):
    """FR-030: ba loại thông báo (góp ý được trả lời, việc xong, việc bị trả lại); lần đầu chỉ ghi nhận, không báo việc cũ; gộp trong 60 giây
    thành một; bỏ khi cửa sổ Bàn Việc ở tiền cảnh (trang đã có chuông); chỉ loại việc và tên việc (≤ 60 ký tự), không nội dung giấy tờ."""
    dai = 'Đối chiếu công nợ tháng 11 với kho Long An và gửi lại bảng tổng hợp cho chị Hạnh trước thứ Sáu'
    ra = chay_vong([(0, gy(''), [], False),
                    (10, gy('Đã sửa'), [], False),
                    (69, gy('Đã sửa'), [], False),
                    (70, gy('Đã sửa'), [], False)])
    if [l for l, _ in ra] != [70] or ra[0][1] != ('Người điều hành đã trả lời góp ý', 'Mở mục Góp ý ở Máy này để đọc lời đáp.', 'may-nay'):
        raise AssertionError('H-048: góp ý được trả lời phải báo một lần sau 60 giây gộp, mở Máy này: %r' % ra)
    ra2 = chay_vong([(0, gy(), [], False), (5, gy(), [vx(dai)], False), (65, gy(), [vx(dai)], False)])
    if len(ra2) != 1 or ra2[0][1][0] != 'Việc được giao đã xong' or ra2[0][1][1] != dai[:60] or ra2[0][1][2] != 'viec-giao':
        raise AssertionError('H-049: việc xong phải báo tên việc cắt 60 ký tự, mở Việc được giao: %r' % ra2)
    tra = vx('Lập phiếu nhập kho', 'Không làm: việc này ngoài vai "Kho". Lý do riêng')
    ra3 = chay_vong([(0, gy(), [], False), (5, gy(), [tra], False), (70, gy(), [tra], False)])
    if len(ra3) != 1 or ra3[0][1] != ('Việc bị trả lại', 'Lập phiếu nhập kho', 'viec-giao'):
        raise AssertionError('H-050: việc bị trả lại: %r' % ra3)
    for kq in ('Chưa làm được: Claude dừng giữa chừng (mã 1). hết lượt', 'Chưa làm xong: quá 30 phút nên trạm dừng việc này.'):
        hong = vx('Lập phiếu xuất kho', kq)     # việc làm hỏng (tram.py chay_claude) cũng vào viec-xong: không được báo "đã xong"
        ra7 = chay_vong([(0, gy(), [], False), (5, gy(), [hong], False), (70, gy(), [hong], False)])
        if len(ra7) != 1 or ra7[0][1] != ('Việc bị trả lại', 'Lập phiếu xuất kho', 'viec-giao'):
            raise AssertionError('H-050: việc làm hỏng ("%s") phải báo việc bị trả lại: %r' % (kq[:13], ra7))
    ra4 = chay_vong([(0, gy(''), [], False), (5, gy('x'), [], False), (30, gy('x'), [vx('Việc A', luc=1)], False),
                     (40, gy('x'), [vx('Việc A', luc=1), vx('Việc B', luc=2)], False), (65, gy('x'), [vx('Việc A', luc=1), vx('Việc B', luc=2)], False)])
    if len(ra4) != 1 or ra4[0][1][0] != 'Bàn Việc có 3 tin mới' or not re.match(r'^Việc [AB] và 2 việc khác$', ra4[0][1][1]):
        raise AssertionError('gộp 60 giây: ba sự việc trong một phút phải thành một thông báo: %r' % ra4)
    ra5 = chay_vong([(0, gy(), [], False), (5, gy(), [vx('Việc C')], False), (70, gy(), [vx('Việc C')], True), (200, gy(), [vx('Việc C')], False)])
    if ra5:
        raise AssertionError('R-03: cửa sổ Bàn Việc ở tiền cảnh lúc đến giờ báo thì bỏ thông báo đó: %r' % ra5)
    ra6 = chay_vong([(0, gy(), [vx('Việc cũ')], False), (100, gy(), [vx('Việc cũ')], False)])
    if ra6:
        raise AssertionError('lần đầu chỉ ghi nhận: việc đã có trước khi Bàn Việc mở không được báo: %r' % ra6)
    chu = '\n'.join(' '.join(tb) for _, tb in ra + ra2 + ra3 + ra4)
    for x in ('Nội dung góp ý', '12.500.000', 'Lý do riêng', 'Đã sửa', 'Hạnh'):
        if x in chu:
            raise AssertionError('thông báo khay có nội dung giấy tờ hay lời đáp: %s' % x)
    return chu


def test_H_039_H_040_H_041_H_042_H_047_H_094_chu_khay(t=None):
    """Chữ gợi ý (H-039), menu Mở / Thoát (H-041, H-042), bong bóng lúc tự chạy (H-047) và lúc đóng cửa sổ lần đầu (H-094) đều qua khay._ve;
    bấm biểu tượng hay bấm Mở là mở cửa sổ (H-040)."""
    import giao_dien
    import khay
    with thu_khay() as (ve, vh):
        khay.goi_y('Bàn Việc NhanvienD')
        khay.menu(True)
        khay.menu(False)
        khay.bao_bat_nen()
        khay.bao(*giao_dien.BAO_KHAY)
    if [l for l, _ in ve] != ['goi_y', 'menu', 'menu', 'bong', 'bong']:
        raise AssertionError('M31: chữ khay không đi qua khay._ve: %r' % ve)
    if ve[0][1] != 'Bàn Việc NhanvienD' or list(ve[1][1]) != ['Mở Bàn Việc', '', 'Thoát Bàn Việc'] or list(ve[2][1]) != ['Mở Bàn Việc']:
        raise AssertionError('H-039, H-041, H-042: chữ gợi ý hay menu sai: %r' % ve)
    if ve[3][1] != ('Bàn Việc đang chạy', 'Bấm vào biểu tượng này để mở Bàn Việc. Không thấy thì bấm mũi tên ^ cạnh đồng hồ.') or ve[4][1] != giao_dien.BAO_KHAY:
        raise AssertionError('H-047, H-094: bong bóng sai: %r' % ve[3:])
    mo = []
    with thu_khay():
        khay.bam(lambda man='': mo.append(man))
    if mo != ['']:
        raise AssertionError('H-040: bấm biểu tượng phải mở cửa sổ (màn mặc định): %r' % mo)
    return '\n'.join(c if isinstance(c, str) else '\n'.join(c) for _, c in ve)


def test_H_043_H_044_H_091_hoi_thoat(t=None):
    """M28: hỏi Thoát ở khay bằng hộp hỏi tự vẽ, cùng lời với nút Thoát Bàn Việc trên trang (W-161); Có thì thoát (H-044: thoat() ghi nhật ký,
    gỡ khay rồi dừng), Không thì ở lại; hộp hỏi hỏng thì không thoát và có bong bóng chỉ cách thoát (F5). H-091: thoát từ trang cũng gỡ khay."""
    import khay
    thoat = []
    with thu_khay(hop_tra=0) as (ve, vh):
        khay.hoi_thoat(lambda: thoat.append(1))
    if thoat != [1] or [l for l, _ in vh] != ['hoi']:
        raise AssertionError('H-043: bấm Có phải thoát: %r %r' % (thoat, vh))
    o = vh[0][1]
    if o.get('dam') != THOAT or o.get('chu') != THOAT_CHU or list(o.get('nut')) != ['Có', 'Không'] or o.get('mac_dinh') != 1:
        raise AssertionError('H-043: lời hay nút hỏi Thoát không phải lời chung của trang: %r' % (o,))
    with thu_khay(hop_tra=1) as (ve, vh):
        khay.hoi_thoat(lambda: thoat.append(2))
    with thu_khay(hop_loi=True) as (ve2, vh2):
        khay.hoi_thoat(lambda: thoat.append(3))
    if thoat != [1] or ve2 != [('bong', ('Thông báo của Bàn Việc', HOI_HONG))]:
        raise AssertionError('F5: bấm Không hay hộp hỏi hỏng thì không thoát; hỏng thì có bong bóng chỉ cách thoát: %r %r' % (thoat, ve2))
    with open(os.path.join(TRAM, 'khoi_dong.py'), encoding='utf-8') as f:
        kd = f.read()
    with open(os.path.join(TRAM, 'giao_dien.py'), encoding='utf-8') as f:
        gd = f.read()
    if not re.search(r"Thoát Bàn Việc từ biểu tượng ở khay'\)\s+khay\.tat\(\)\s+os\._exit\(0\)", kd) or "S['tat_khay']()" not in gd \
            or "giao_dien.S['tat_khay'] = khay.tat" not in kd:
        raise AssertionError('H-044, H-091: thoát (khay hay trang) phải ghi nhật ký, gỡ biểu tượng rồi mới dừng')
    return '%s\n%s\n%s' % (THOAT, THOAT_CHU, HOI_HONG)


def test_H_045_H_046_H_058_khay_ben(t=None):
    """Điểm tốt E6: Explorer chạy lại thì gắn lại biểu tượng (H-045); không gắn được thì Bàn Việc chạy tiếp và nhật ký có một dòng (H-046);
    thay bản hay dừng thì gỡ biểu tượng trước (H-058)."""
    import khay
    with open(os.path.join(TRAM, 'khay.py'), encoding='utf-8') as f:
        ma = f.read()
    if not re.search(r"RegisterWindowMessageW\('TaskbarCreated'\)", ma) or not re.search(r'if msg == tao_lai:[^\n]*\n\s+gan\(\)', ma):
        raise AssertionError('H-045: mất đường gắn lại biểu tượng khi Explorer chạy lại')

    def hong(*a):
        raise OSError('Shell_NotifyIconW')
    out = io.StringIO()
    with doi(khay, _vong=hong), contextlib.redirect_stdout(out):
        khay._chay('Bàn Việc', lambda: None, False, None)
    if 'Không gắn được biểu tượng ở khay: Shell_NotifyIconW' not in out.getvalue():
        raise AssertionError('H-046: khay hỏng phải ghi một dòng nhật ký: %r' % out.getvalue())
    go = []
    with doi(khay, _GO=[lambda: go.append(1)]):
        khay.tat()
    with open(os.path.join(TRAM, 'khoi_dong.py'), encoding='utf-8') as f:
        if go != [1] or 'khay.tat(), os._exit(0)' not in f.read():
            raise AssertionError('H-058: thay bản phải gỡ biểu tượng trước khi dừng')
    return out.getvalue()


CA_KHAY = (('W-327', test_W_327_H_048_H_049_H_050_thong_bao), ('H-048..H-050', test_W_327_H_048_H_049_H_050_thong_bao),
           ('H-039..H-042', test_H_039_H_040_H_041_H_042_H_047_H_094_chu_khay), ('H-047', test_H_039_H_040_H_041_H_042_H_047_H_094_chu_khay),
           ('H-094', test_H_039_H_040_H_041_H_042_H_047_H_094_chu_khay),
           ('H-043..H-044', test_H_043_H_044_H_091_hoi_thoat), ('H-091', test_H_043_H_044_H_091_hoi_thoat),
           ('H-045..H-046', test_H_045_H_046_H_058_khay_ben), ('H-058', test_H_045_H_046_H_058_khay_ben))
for _ma, _ham in CA_KHAY:
    K.dang_ky_ca(_ma, K.mot_lan(_ham))


class B24Khay(unittest.TestCase):

    def test_ca_khay(self):
        for ma, ham in CA_KHAY:
            with self.subTest(ma=ma):
                ham()

    def test_bam_bong_mo_man(self):
        """R-03: bấm thông báo thì mở cửa sổ ở /#man=<màn> của thông báo đó; bong bóng không màn (H-094) thì mở màn mặc định."""
        import khay
        mo = []
        with thu_khay():
            khay.bao('Việc được giao đã xong', 'Việc A', 'viec-giao')
            khay.bam_bong(lambda man='': mo.append(man))
            khay.bao('Bàn Việc vẫn chạy ở đây', 'x')
            khay.bam_bong(lambda man='': mo.append(man))
        self.assertEqual(mo, ['viec-giao', ''])

    def test_duong_mo_man(self):
        """Đường mở cửa sổ chỉ nhận hai tên màn của thông báo; tên khác (hay chữ lạ) thì mở trang đầu như cũ."""
        import giao_dien
        url = []
        with doi(giao_dien, _mo_url=lambda u: url.append(u) or True), doi(giao_dien.khoa, ma_vao=lambda: ''), \
                doi(giao_dien, S=dict(giao_dien.S, cong=8766)):
            for man in ('may-nay', 'viec-giao', 'khoa', '../x', ''):
                giao_dien.mo_tai_day(man)
        self.assertEqual(url, ['http://127.0.0.1:8766/#man=may-nay', 'http://127.0.0.1:8766/#man=viec-giao'] + ['http://127.0.0.1:8766/'] * 3)

    def test_co_tat_nhu_main(self):
        """Cờ tắt: hỏi Thoát bằng hộp Windows lời cũ qua khay._ve('hoi'); bấm bong bóng không mở gì; vòng thông báo không báo; bao hai tham số."""
        import khay
        import khoi_dong
        thoat, mo = [], []
        with thu_khay(bat=False, tra=True) as (ve, vh):
            khay.hoi_thoat(lambda: thoat.append(1))
            khay.bao('Bàn Việc vẫn chạy ở đây', 'x')
            khay.bam_bong(lambda man='': mo.append(man))
            self.assertIsNone(khoi_dong.vong_khay({}, {}, 0, False))
        self.assertEqual((thoat, mo, vh), ([1], [], []))
        self.assertEqual(ve, [('hoi', THOAT_CU), ('bong', ('Bàn Việc vẫn chạy ở đây', 'x'))])
        with thu_khay(bat=False, tra=False):
            khay.hoi_thoat(lambda: thoat.append(2))
        self.assertEqual(thoat, [1])

    def test_quy_tac_thuan(self):
        """Quy tắc thông báo là hàm thuần (T074): su_viec_khay, vong_khay không mở tệp, không gọi mạng."""
        import khoi_dong
        with open(os.path.join(TRAM, 'khoi_dong.py'), encoding='utf-8') as f:
            cay = ast.parse(f.read())
        for n in cay.body:
            if isinstance(n, ast.FunctionDef) and n.name in ('su_viec_khay', 'vong_khay', 'chu_khay'):
                goi = {x.func.id if isinstance(x.func, ast.Name) else x.func.attr for x in ast.walk(n) if isinstance(x, ast.Call)}
                self.assertFalse(goi & {'open', 'listdir', 'scandir', 'urlopen', 'xem', 'trang_thai', 'ghi_json'}, n.name)
        self.assertTrue(callable(khoi_dong.chu_khay))
