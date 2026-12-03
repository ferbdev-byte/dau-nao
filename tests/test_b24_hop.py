# -*- coding: utf-8 -*-
"""B24-6 (T069): hộp tự vẽ tram/hop.py (contracts/hop-tu-ve.md; data-model "Hộp tự vẽ"; research R-02).

Mọi cửa sổ của hộp đi qua MỘT hàm hop._ve(loai, o); bài thay nó trong tiến trình bằng hàm ghi lại (như khung.py thay os.startfile), nên chạy
được trên CI không màn hình. Dự phòng khi Tk hỏng: hop._ve ném lỗi; hop._mb (hộp Windows MỘT nút, chỉ của bao) và hop._log (tram.log) cũng bị
thay. Ca các dòng M27 đến M30, M34 đăng ký vào sổ khung.CA (trừ H-010, H-011 của M32 và các dòng loại (b)); ca trả về chữ nó đọc được.
"""
import contextlib

from khung import *  # noqa: F401,F403
import khung as K

TRAM = os.path.join(GOC, 'tram')
TIEU_DE = 'Thông báo của Bàn Việc'
P15 = 'Bấm Thôi, để sau thì cửa sổ này đóng. Khi nào cần, bấm đúp lối tắt Bàn Việc trên Desktop, cửa sổ này sẽ hiện lại.'
CHUA_BAT = 'Tự chạy khi bật máy: chưa bật. Muốn bật thì nhờ người điều hành.'
CHON_LOI = 'Chưa mở được cửa sổ chọn thư mục. Mở lại Bàn Việc bằng lối tắt trên Desktop; vẫn vậy thì báo người điều hành.'
_KHONG = object()


def setUpModule():
    getattr(K, 'bat_dau_b24', lambda: None)()


class Ve:
    """Thay hop._ve: ghi (loai, o) lại; trả theo tra (giá trị, hay hàm (loai, o)); loi thì ném như khi Tk không mở được."""

    def __init__(self, tra=0, loi=False):
        self.ds, self.tra, self.loi = [], tra, loi

    def __call__(self, loai, o):
        self.ds.append((loai, o))
        if self.loi:
            raise RuntimeError('Tk không mở được (bài thử)')
        return self.tra(loai, o) if callable(self.tra) else self.tra

    def loai(self):
        return [x for x, _ in self.ds]


def chu_hop(o):
    """Mọi chữ một lần vẽ đưa ra: tiêu đề, dòng đầu, chữ đậm, chữ (hàm thì gọi), nút, danh sách, nút chép, nút làm, ô Gmail, dòng dưới."""
    ra = []
    for k in ('tieu_de', 'dong_dau', 'dam', 'chu', 'ghi_duoi', 'nhan_dang_dung'):
        v = o.get(k)
        v = v() if callable(v) else v
        if v:
            ra.append(str(v))
    for k in ('nut', 'ds', 'chep'):
        ra += [str(x) for x in (o.get(k) or ())]
    ra += [str(x) for x, _ in (o.get('lam') or ())]
    g = o.get('gmail') or {}
    ra += [str(g[k]) for k in ('nhan', 'nut') if g.get(k)]
    return '\n'.join(ra)


@contextlib.contextmanager
def doi(obj, **kv):
    """Thay thuộc tính trong tiến trình rồi trả lại (thuộc tính chưa có thì xoá đi khi xong)."""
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
def thu_hop(tra=0, loi=False, bat=True):
    """Bật cờ (bat) và thay ba bộ chuyển của hop trong tiến trình; trả (ve, mb, log). Dọn lại khi xong."""
    import kieu_moi
    import hop
    ve, mb, log = Ve(tra, loi), [], []
    with doi(kieu_moi, BAT=bat), doi(hop, _ve=ve, _mb=mb.append, _log=log.append):
        yield ve, mb, log


def thu_muc(*ten):
    d = tempfile.mkdtemp(dir=TMP)
    ds = []
    for t in ten:
        p = os.path.join(d, t)
        os.makedirs(p)
        ds.append(p)
    return d, ds


def hong_ghi(*a, **k):
    raise OSError('ổ đầy (bài thử)')


def chay_cai_dat(lam, tra=0, loi=False, cau_hinh=None, noi=None, ghi_hong=False):
    """cai_dat() trong tiến trình: cấu hình tạm, không đụng đồng bộ hay Startup thật. lam: thư mục đồng bộ giả; noi: kết quả xin_noi giả.
    Trả (kết quả, ve, mb, log, cấu hình cai_dat đã ghi hay None)."""
    import ghi_an_toan
    import khoi_dong
    import syncthing_kem
    ch = os.path.join(tempfile.mkdtemp(dir=TMP), 'tram.json')
    if cau_hinh:
        viet(ch, json.dumps(cau_hinh))
    with thu_hop(tra, loi) as (ve, mb, log), \
            doi(khoi_dong, la_may_chu=lambda: False, thu_muc_syncthing=lambda: (list(lam), ''), CAU_HINH=ch, cai_tu_chay=lambda *a: True,
                chon_thu_muc=lambda t: '', xin_noi=lambda: noi, cho_dong_bo=lambda: False), \
            doi(syncthing_kem, la_goc_cai=lambda g: False), doi(ghi_an_toan, **({'ghi_json': hong_ghi} if ghi_hong else {})):
        kq = khoi_dong.cai_dat()
    da = None
    if os.path.exists(ch):
        with open(ch, encoding='utf-8') as f:
            da = json.load(f)
    return kq, ve, mb, log, (da if da != cau_hinh else None)


def ca_noi_may(org=None, tra=0, loi=False, lam=()):
    """xin_noi() trong tiến trình với đồng bộ giả: máy chủ đã có trong cấu hình đồng bộ, chưa duyệt. org: tên công ty trong trang-thai.json
    của Chung\\Claude (None: chưa có tệp). lam: thư mục thu_muc_syncthing trả (máy chủ đã duyệt)."""
    import khoi_dong
    chung = ''
    if org is not None:
        chung = os.path.join(tempfile.mkdtemp(dir=TMP), 'Chung', 'Claude')
        viet(os.path.join(chung, 'trang-thai.json'), json.dumps({'org': org, 'ver': 1}, ensure_ascii=False))

    def st(duong, body=None, method=None):
        if duong == '/rest/system/status':
            return {'myID': 'ABCDEFG-HIJKLMN'}
        if duong == '/rest/config/devices':
            return [{'deviceID': 'MAYCHU', 'autoAcceptFolders': True}]
        return {}
    with thu_hop(tra, loi) as (ve, mb, log), doi(khoi_dong, ma_may_chu=lambda: 'MAYCHU', st_cho_thu_muc_moi=lambda: False, st_may_nay=st,
                                                 thu_muc_syncthing=lambda: (list(lam), chung)):
        kq = khoi_dong.xin_noi()
    return kq, ve, mb, log


# ---------------- ca theo dòng bảng kê (khung.CA): ca ngoài trình duyệt, trả chữ đọc được ----------------
def test_H_001_H_002_H_004_H_005_H_006_H_007_H_009_tep_cai(t=None):
    """Tệp cài: hộp báo tự vẽ, tiêu đề mới, nút "Đã hiểu" (H-009); sáu lời giữ nguyên chữ (điểm tốt E6: nói rõ chuyện gì và cách sửa).
    Hai ca chạy hết cai(): máy chủ (mã 2), gói hỏng (mã 3); các lời còn lại đi cùng đường may.bao → khoi_dong.bao → hop.bao."""
    import cai_mot_tep as cmt
    import khoi_dong

    class May:
        def __init__(self, chu):
            self.chu = chu

        def la_may_chu(self):
            return self.chu

        def bao(self, chu):
            khoi_dong.bao(chu)
    with thu_hop() as (ve, mb, log):
        if cmt.cai(May(True), tempfile.mkdtemp(dir=TMP)) != 2 or cmt.cai(May(False), tempfile.mkdtemp(dir=TMP)) != 3:
            raise AssertionError('H-001, H-002: tệp cài không dừng đúng mã 2, 3')
        for c in (cmt.LOI_GHI, cmt.LOI_KHOA, cmt.LOI_DONG_BO, cmt.LOI_MO):
            May(False).bao(c)
    if ve.loai() != ['bao'] * 6:
        raise AssertionError('H-001 đến H-007: lời của tệp cài không đi qua hộp báo tự vẽ: %r' % ve.loai())
    for (_, o), c in zip(ve.ds, (cmt.LOI_MAY_CHU, cmt.LOI_GOI, cmt.LOI_GHI, cmt.LOI_KHOA, cmt.LOI_DONG_BO, cmt.LOI_MO)):
        if o.get('tieu_de') != TIEU_DE or list(o.get('nut') or ()) != ['Đã hiểu'] or o.get('chu') != c:
            raise AssertionError('H-001 đến H-009: hộp báo sai tiêu đề, nút hay chữ: %r' % (o,))
    return '\n'.join(chu_hop(o) for _, o in ve.ds)


def test_H_003_H_008_H_035_H_096_khong_hop_cu(t=None):
    """H-003 (lời "còn một Bàn Việc từ lần cài trước") không còn từ B28. H-008, H-035: cài êm, không lời. H-096: cửa sổ chờ "Đang cài Bàn Việc"
    vẽ bằng hộp tự vẽ (loại cho), tiêu đề mới."""
    import cai_mot_tep as cmt
    import mot_tien_trinh as mtt
    with open(os.path.join(TRAM, 'cai_mot_tep.py'), encoding='utf-8') as f:
        if 'từ lần cài trước chưa xong hẳn' in f.read():
            raise AssertionError('H-003: tệp cài còn lời cũ')
    with thu_hop() as (ve, mb, log), doi(sys, frozen=True):
        mtt.cua_so_cho(cmt.CHO_CAI).dong()
    if ve.loai() != ['cho']:
        raise AssertionError('H-096: cửa sổ chờ lúc cài không vẽ bằng hộp tự vẽ: %r' % ve.loai())
    o = ve.ds[0][1]
    if o.get('tieu_de') != TIEU_DE or cmt.CHO_CAI not in chu_hop(o) or not callable(o.get('xong')):
        raise AssertionError('H-096: cửa sổ chờ sai tiêu đề, chữ, hay không tự đóng được: %r' % (o,))
    return chu_hop(o)


def test_H_014_H_017_H_022_H_099_hop_bao(t=None):
    """Lần mở đầu: máy chủ (H-014), không thấy thư mục (H-017), đã cài xong (H-022), không lưu được (H-099); chữ mới không có tên tệp chương
    trình hay tệp cài (FR-022)."""
    import khoi_dong
    ra = []
    with thu_hop() as (ve, mb, log), doi(khoi_dong, la_may_chu=lambda: True):
        if khoi_dong.cai_dat() is not None:
            raise AssertionError('H-014: máy chủ mà cai_dat không dừng')
    if ve.loai() != ['bao'] or 'Chép Bàn Việc sang máy làm việc của nhân viên rồi mở nó ở đó' not in chu_hop(ve.ds[0][1]):
        raise AssertionError('H-014: hộp máy chủ chưa có lời mới: %r' % ve.ds)
    ra.append(chu_hop(ve.ds[0][1]))
    kq, ve, mb, log, da = chay_cai_dat([], noi=None)
    c = [chu_hop(o) for _, o in ve.ds]
    if kq is not None or not any('bấm đúp tệp cài Bàn Việc người điều hành gửi' in x for x in c):
        raise AssertionError('H-017: chưa có lời mới khi không thấy thư mục làm việc: %r' % c)
    ra += c
    _, (lam,) = thu_muc('NhanvienD')
    kq, ve, mb, log, da = chay_cai_dat([lam], tra=1)
    xong = [chu_hop(o) for _, o in ve.ds if 'Đã cài xong Bàn Việc' in chu_hop(o)]
    if not xong or 'Bấm đúp tệp chương trình Bàn Việc' not in xong[0] or not da:
        raise AssertionError('H-022: hộp Đã cài xong chưa có lời mới: %r' % xong)
    ra += xong
    kq, ve, mb, log, da = chay_cai_dat([lam], ghi_hong=True)
    luu = [chu_hop(o) for _, o in ve.ds if 'chưa lưu được cài đặt' in chu_hop(o)]
    if not luu or 'cạnh tệp chương trình Bàn Việc' not in luu[0] or not kq:
        raise AssertionError('H-099: lời không lưu được cài đặt chưa có chữ mới: %r' % [chu_hop(o) for _, o in ve.ds])
    ra += luu
    for x in ra:
        for cam in ('BanViec.exe', 'Cai-Ban-Viec.exe', 'tram.json'):
            if cam in x:
                raise AssertionError('FR-022: hộp còn chữ %s: %s' % (cam, x))
    return '\n'.join(ra)


def test_H_015_H_016_H_019_chon_thu_muc(t=None):
    """Cửa sổ chọn thư mục M29: danh sách chỉ thư mục đang đồng bộ (P13), dòng "đang dùng" là thư mục đã lưu; đóng cửa sổ thì dừng êm, không ghi."""
    d, (a, b) = thu_muc('NhanvienD', 'Kho-NhanvienD')
    kq, ve, mb, log, da = chay_cai_dat([a, b], tra=lambda loai, o: 1 if loai == 'chon' else 0, cau_hinh={'thu_muc': b})
    chon = [o for l, o in ve.ds if l == 'chon']
    if not chon:
        raise AssertionError('H-015: không có cửa sổ chọn thư mục')
    o = chon[0]
    if list(o.get('ds') or ()) != [a, b] or o.get('dang_dung') != 1 or o.get('nhan_dang_dung') != 'đang dùng' or list(o.get('nut') or ()) != ['Chọn']:
        raise AssertionError('H-015, P13: danh sách, dòng đang dùng hay nút sai: %r' % (o,))
    if not da or da.get('thu_muc') != b:
        raise AssertionError('H-015: chọn dòng 2 mà cấu hình không ghi thư mục đó: %r' % (da,))
    kq, ve, mb, log, da = chay_cai_dat([a, b], tra=lambda loai, o: None if loai == 'chon' else 0)
    if kq is not None or da is not None or ve.loai() != ['chon'] or mb:
        raise AssertionError('H-016, H-019: đóng cửa sổ chọn thì Bàn Việc phải dừng êm, không ghi cấu hình, không hộp lỗi: %r' % ve.loai())
    return chu_hop(o)


def test_H_020_H_021_hoi_tu_chay(t=None):
    """H-020: hộp hỏi Có/Không tự vẽ, mặc định Không, Esc là Không; câu không còn "Yes". H-021: nút là chữ tiếng Việt do Bàn Việc vẽ.
    Bấm Không thì hộp Đã cài xong ghi dòng tự chạy chưa bật (F22)."""
    _, (lam,) = thu_muc('NhanvienD')
    kq, ve, mb, log, da = chay_cai_dat([lam], tra=lambda loai, o: 1 if loai == 'hoi' else 0)
    hoi = [o for l, o in ve.ds if l == 'hoi']
    if not hoi:
        raise AssertionError('H-020: không có hộp hỏi tự chạy')
    o = hoi[0]
    if list(o['nut']) != ['Có', 'Không'] or o.get('mac_dinh') != 1 or o.get('esc') != 1 or o.get('tieu_de') != TIEU_DE:
        raise AssertionError('H-020, H-021: nút, mặc định hay Esc sai: %r' % (o,))
    if re.search(r'\b(Yes|No)\b', chu_hop(o)) or 'Nên chọn Có' not in chu_hop(o):
        raise AssertionError('H-021: câu hỏi còn Yes/No: %s' % chu_hop(o))
    xong = [chu_hop(x) for _, x in ve.ds if 'Đã cài xong' in chu_hop(x)]
    if not xong or CHUA_BAT not in xong[0] or (da or {}).get('tu_chay'):
        raise AssertionError('H-020: bấm Không mà hộp Đã cài xong không ghi dòng tự chạy chưa bật: %r' % xong)
    return chu_hop(o) + '\n' + xong[0]


def test_H_026_H_027_H_028_H_029_H_097_H_101_noi_may(t=None):
    """Cửa sổ nối máy M30: nút "Chép mã máy", mã 7 ký tự, câu P15 dưới nút, ô Gmail B36; tên công ty chỉ từ org của Chung (C10)."""
    import khoi_dong
    kq, ve, mb, log = ca_noi_may(org='Công Ty Mẫu Thử', tra=0)
    if ve.loai() != ['noi_may'] or kq != []:
        raise AssertionError('H-026, H-027: bấm Thôi, để sau phải ra [] (cai_dat dừng): %r %r' % (ve.loai(), kq))
    o = ve.ds[0][1]
    c = chu_hop(o)
    if o.get('tieu_de') != TIEU_DE or o.get('dong_dau') != 'Công Ty Mẫu Thử' or list(o.get('chep') or ()) != ['Chép mã máy', 'Đã chép mã máy'] \
            or o.get('ma') != 'ABCDEFG':
        raise AssertionError('H-026: tiêu đề, dòng tên công ty, nút chép hay mã sai: %r' % (o,))
    if o.get('ghi_duoi') != P15 or list(o.get('nut') or ()) != ['Thôi, để sau']:
        raise AssertionError('H-027, P15: thiếu câu cách mở lại hay nút Thôi, để sau: %r' % (o,))
    if o.get('dam') != 'Đã gửi yêu cầu nối máy này tới máy chủ' or 'ABCDEFG' not in c or not callable((o.get('gmail') or {}).get('gui')):
        raise AssertionError('H-026, H-097, H-101: thiếu chữ đậm, mã máy hay ô Gmail: %s' % c)
    with doi(khoi_dong, dat_ten_may=lambda g: True):
        if 'Máy chủ tự nối máy này trong ít phút' not in o['gmail']['gui']('bls.nhanviend@gmail.com'):
            raise AssertionError('H-101: gửi Gmail không báo lời đã gửi')
    kq, ve, _, _ = ca_noi_may(org=None, tra=0)
    if ve.ds[0][1].get('dong_dau') or re.search(r'B[aả]o Long', chu_hop(ve.ds[0][1])):
        raise AssertionError('C10: chưa có bản trạng thái chung mà cửa sổ có tên công ty: %r' % (ve.ds[0][1],))

    def duyet(loai, o):                 # H-028: máy chủ duyệt thì cửa sổ tự đóng (o['xong']() đúng)
        return True if o['xong']() else 0
    kq, ve, _, _ = ca_noi_may(tra=duyet, lam=['C:/NhanvienD'])
    if kq != ['C:/NhanvienD']:
        raise AssertionError('H-028: được duyệt mà xin_noi không trả thư mục: %r' % (kq,))
    kq, ve, mb, log = ca_noi_may(loi=True)
    if kq is not None or not log or mb:
        raise AssertionError('H-029: Tk lỗi thì xin_noi trả None (cai_dat đi nhánh như main) và ghi nhật ký: %r %r' % (kq, mb))
    return c


def test_H_025_tk_hong(t=None):
    """Tk không mở được (F5, F22): bao ghi nhật ký rồi dự phòng MỘT nút của Windows với đúng lời; hoi trả Không, ghi nhật ký, không hộp Windows;
    chon trả None, cai_dat báo bằng bao rồi dừng không ghi cấu hình; noi_may trả None."""
    import hop
    with thu_hop(loi=True) as (ve, mb, log):
        hop.bao('Lời thử hộp báo.')
        if mb != ['Lời thử hộp báo.'] or len(log) != 1:
            raise AssertionError('bao: Tk hỏng thì phải ghi nhật ký và hiện hộp Windows MỘT nút với đúng lời: %r %r' % (mb, log))
        del mb[:], log[:]
        if hop.hoi('Hỏi thử?') is not False or mb or len(log) != 1:
            raise AssertionError('hoi: Tk hỏng thì trả Không, ghi nhật ký, không hỏi bằng hộp Windows: %r' % mb)
        if hop.chon('Chọn', ['a', 'b']) is not None or hop.noi_may('ABCDEFG', lambda: False) is not None:
            raise AssertionError('chon, noi_may: Tk hỏng thì trả None')
    d, (a, b) = thu_muc('NhanvienD', 'Kho-NhanvienD')
    kq, ve, mb, log, da = chay_cai_dat([a, b], loi=True)
    if kq is not None or da is not None or CHON_LOI not in mb:
        raise AssertionError('chon hỏng: cai_dat phải báo "%s" rồi dừng, không ghi cấu hình: %r' % (CHON_LOI, mb))
    _, (lam,) = thu_muc('NhanvienD')
    kq, ve, mb, log, da = chay_cai_dat([lam], loi=True)
    xong = [m for m in mb if 'Đã cài xong' in m]
    if not xong or CHUA_BAT not in xong[0]:
        raise AssertionError('hoi hỏng (H-020): hộp Đã cài xong (dự phòng của bao) phải ghi dòng tự chạy chưa bật: %r' % mb)
    return '\n'.join(mb)


def test_H_034_H_092_loi_in_ra(t=None):
    """H-034 (ba cổng bận, nhật ký) và H-092 (dòng lệnh): lời in ra đi qua kieu_moi.chu; lời mới không có số cổng hay tên phần mềm đồng bộ."""
    import kieu_moi
    ra = []
    for tep in ('khoi_dong.py', 'tram.py'):
        with open(os.path.join(TRAM, tep), encoding='utf-8') as f:
            cay = ast.parse(f.read())
        for n in ast.walk(cay):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == 'chu' and len(n.args) == 2 \
                    and all(isinstance(a, ast.Constant) and isinstance(a.value, str) for a in n.args) \
                    and re.search(r'8766|Syncthing', n.args[0].value) and re.search(r'Không mở được giao diện|Máy chủ chưa trả lời', n.args[0].value):
                ra.append(n.args[1].value)
    if len(ra) != 2:
        raise AssertionError('H-034, H-092: hai lời in ra phải đi qua kieu_moi.chu: %r' % ra)
    for c in ra:
        if re.search(r'876\d|Syncthing', c):
            raise AssertionError('FR-022: lời mới còn số cổng hay tên phần mềm: %s' % c)
    with doi(kieu_moi, BAT=False):      # khung không lùi chạy ca với cờ bật: cờ tắt thì lời in ra vẫn là lời cũ
        if kieu_moi.chu('cũ', 'mới') != 'cũ':
            raise AssertionError('cờ tắt mà kieu_moi.chu không trả lời cũ')
    return '\n'.join(ra)


def test_H_060_H_079_H_095_H_098_hop_khac(t=None):
    """H-060 (Gửi tới có file không bỏ vào được), H-095 (cửa sổ chờ lúc mở), H-098 (chờ đồng bộ, nút Thử lại không đóng cửa sổ): hộp tự vẽ.
    H-079: không còn hộp "Không trợ lý nào vào ca" từ B23-1 (Bàn Việc vẫn chạy, trang có thanh nhắc)."""
    import khoi_dong
    import mot_tien_trinh as mtt
    with thu_hop() as (ve, mb, log):
        khoi_dong.bao('Có file chưa bỏ vào Gửi lên máy chủ được:\n\nmau.lnk: là lối tắt')
        with doi(sys, frozen=True):
            mtt.cua_so_cho(khoi_dong.CHO_MO).dong()
        with doi(khoi_dong, ma_may_chu=lambda: 'MAYCHU', thu_muc_syncthing=lambda: ([], '')):
            if khoi_dong.cho_dong_bo() is not False:
                raise AssertionError('H-098: bấm Thôi, để sau mà cho_dong_bo không trả False')
    if ve.loai() != ['bao', 'cho', 'cho']:
        raise AssertionError('H-060, H-095, H-098: không đi qua hộp tự vẽ: %r' % ve.loai())
    ra = [chu_hop(o) for _, o in ve.ds]
    o = ve.ds[2][1]
    if khoi_dong.CHO_MO not in ra[1] or o.get('dam') != 'Đang chờ đường đồng bộ của máy này' or [x for x, _ in o.get('lam') or ()] != ['Thử lại'] \
            or list(o.get('nut') or ()) != ['Thôi, để sau']:
        raise AssertionError('H-095, H-098: cửa sổ chờ thiếu chữ hay nút Thử lại: %r' % ra)
    with open(os.path.join(TRAM, 'khoi_dong.py'), encoding='utf-8') as f:
        if 'Sửa tram.json cạnh' in f.read():
            raise AssertionError('H-079: còn hộp lời cũ')
    return '\n'.join(ra)


CA_HOP = (('H-001..H-002', test_H_001_H_002_H_004_H_005_H_006_H_007_H_009_tep_cai),
          ('H-004..H-007', test_H_001_H_002_H_004_H_005_H_006_H_007_H_009_tep_cai),
          ('H-009', test_H_001_H_002_H_004_H_005_H_006_H_007_H_009_tep_cai),
          ('H-003', test_H_003_H_008_H_035_H_096_khong_hop_cu), ('H-008', test_H_003_H_008_H_035_H_096_khong_hop_cu),
          ('H-035', test_H_003_H_008_H_035_H_096_khong_hop_cu), ('H-096', test_H_003_H_008_H_035_H_096_khong_hop_cu),
          ('H-014', test_H_014_H_017_H_022_H_099_hop_bao), ('H-017', test_H_014_H_017_H_022_H_099_hop_bao),
          ('H-022', test_H_014_H_017_H_022_H_099_hop_bao), ('H-099', test_H_014_H_017_H_022_H_099_hop_bao),
          ('H-015..H-016', test_H_015_H_016_H_019_chon_thu_muc), ('H-019', test_H_015_H_016_H_019_chon_thu_muc),
          ('H-020..H-021', test_H_020_H_021_hoi_tu_chay), ('H-025', test_H_025_tk_hong),
          ('H-026..H-029', test_H_026_H_027_H_028_H_029_H_097_H_101_noi_may), ('H-097', test_H_026_H_027_H_028_H_029_H_097_H_101_noi_may),
          ('H-101', test_H_026_H_027_H_028_H_029_H_097_H_101_noi_may),
          ('H-034', test_H_034_H_092_loi_in_ra), ('H-092', test_H_034_H_092_loi_in_ra),
          ('H-060', test_H_060_H_079_H_095_H_098_hop_khac), ('H-079', test_H_060_H_079_H_095_H_098_hop_khac),
          ('H-095', test_H_060_H_079_H_095_H_098_hop_khac), ('H-098', test_H_060_H_079_H_095_H_098_hop_khac))
for _ma, _ham in CA_HOP:
    K.dang_ky_ca(_ma, K.mot_lan(_ham))


def tk_gia(goc):
    """tkinter giả đủ cho hop._dung, không màn hình. Như Tk thật: lệnh đăng ký (after, bind, protocol, command) do gốc giữ (Tcl giữ), gốc giữ
    con và con giữ gốc; destroy xoá hết. goc nhận weakref của mỗi gốc tạo ra."""
    import types
    import weakref
    tk = types.ModuleType('tkinter')

    class W:
        def __init__(s, master=None, **kw):
            s.master, s.kw = master, dict(kw)
            if master is not None:
                s.goc.con.append(s)
            s.config(**kw)

        @property
        def goc(s):                     # gốc không tự giữ mình (Tk thật cũng không)
            return s.master.goc if s.master is not None else s

        def config(s, **kw):
            f = kw.pop('command', None)    # Tk thật không giữ hàm ở widget: Tcl giữ, xoá khi destroy
            s.kw.update(kw)
            if callable(f):
                s.goc.lenh.append(f)

        def bind(s, _ev, f):
            s.goc.lenh.append(f)

        def cget(s, k):
            return s.kw.get(k, '')

        def curselection(s):
            return (0,)

        def __getattr__(s, k):          # pack, insert, focus_set, title, attributes...: không làm gì
            return lambda *a, **kw: None

    class Tk(W):
        def __init__(s):
            s.lenh, s.con = [], []
            W.__init__(s)
            goc.append(weakref.ref(s))

        def after(s, _ms, f):
            s.lenh.append(f)

        def protocol(s, _ten, f):
            s.lenh.append(f)

        def winfo_screenwidth(s):
            return 1366
        winfo_screenheight = winfo_reqwidth = winfo_reqheight = winfo_screenwidth

        def destroy(s):
            s.lenh.clear()
            s.con.clear()
    for ten in ('Label', 'Button', 'Frame', 'Listbox', 'Entry'):
        setattr(tk, ten, type(ten, (W,), {}))
    tk.Tk = Tk
    return tk


CHAY_TK_THAT = r'''
import gc, sys, threading, weakref
sys.path.insert(0, 'tram')
try:
    import tkinter
    tkinter.Tk().destroy()
except Exception as e:
    print('KHONG_TK %s: %s' % (e.__class__.__name__, e)); sys.exit(3)
gc.collect()
import kieu_moi, hop
goc = []
class Tk(tkinter.Tk):
    def __init__(s, *a, **k):
        super().__init__(*a, **k); goc.append(weakref.ref(s)); s.after(200, s.quit)
tkinter.Tk = Tk
kieu_moi.BAT = True
hop._log = hop._mb = lambda c: print('HONG', c)
def mot(ten, ham, o_luong_phu):
    if o_luong_phu:
        t = threading.Thread(target=ham); t.start(); t.join()
    else:
        ham()
    if goc[-1]() is not None:
        print('CON_SONG', ten)
    if o_luong_phu:
        gc.collect()                                            # thu gom ở luồng khác luồng đã tạo Tk
    else:
        t = threading.Thread(target=gc.collect); t.start(); t.join()
mot('hoi o luong phu (hoi Thoat o khay)', lambda: hop.hoi('Thoát Bàn Việc?'), True)
mot('cho o luong phu (cua so cho)', lambda: hop.cho(lambda: 'Đang mở', lambda: False, nut=['Thôi']), True)
mot('bao o luong chinh', lambda: hop.bao('Đã cài xong'), False)
mot('noi_may o luong chinh', lambda: hop.noi_may('ABCDEFG', lambda: False, gmail={'nhan': 'Gmail', 'nut': 'Gửi', 'gui': lambda g: ''}, nut='Thôi'), False)
print('SONG', len(goc))
'''


class B24Hop(unittest.TestCase):
    def test_hop_khong_giu_tk_trong_vong_tham_chieu(self):
        """Review PHẢI SỬA 1: Tk chỉ được giải phóng ở luồng đã tạo nó. Gốc Tk nằm trong vòng tham chiếu thì bộ thu gom ở luồng khác giải phóng
        nó và Tcl dừng cả tiến trình (0x80000003). Bài thuần (Tk giả, chạy mọi máy): tắt bộ thu gom, gốc phải chết ngay khi _ve trả về."""
        import gc
        import hop
        from unittest import mock
        goc = []
        chung = {'tieu_de': TIEU_DE, 'chu': 'Chữ', 'nut': ['Có', 'Không'], 'mac_dinh': 0, 'esc': 1}
        ca = [('bao', {}), ('hoi', {'dam': 'Thoát Bàn Việc?'}), ('chon', {'ds': ['C:/A', 'C:/B'], 'dang_dung': 1, 'nhan_dang_dung': 'đang dùng'}),
              ('noi_may', {'ma': 'ABCDEFG', 'chep': ('Chép mã máy', 'Đã chép mã máy'), 'xong': lambda: False, 'nhip': 3000,
                           'gmail': {'nhan': 'Gmail', 'nut': 'Gửi', 'gui': lambda g: ''}, 'ghi_duoi': 'P15', 'mac_dinh': None}),
              ('cho', {'chu': lambda: 'Đang chờ', 'xong': lambda: False, 'lam': [('Thử lại', lambda: None)], 'nut': ['Thôi'], 'mac_dinh': None})]
        bat = gc.isenabled()
        gc.disable()
        try:
            with mock.patch.dict(sys.modules, {'tkinter': tk_gia(goc)}):
                for loai, o in ca:
                    hop._ve(loai, dict(chung, **o))
                    self.assertIsNone(goc[-1](), 'hộp %s: gốc Tk còn sống sau khi _ve trả về (vòng tham chiếu), bộ thu gom ở luồng khác sẽ '
                                      'giải phóng nó và Bàn Việc chết' % loai)
        finally:
            if bat:
                gc.enable()
        self.assertEqual(len(goc), len(ca))

    def test_hop_tk_that_thu_gom_o_luong_khac_khong_chet(self):
        """Review PHẢI SỬA 1, tái hiện trên máy có màn hình: tiến trình con vẽ hộp thật (tự đóng sau 200 ms) ở luồng phụ rồi thu gom ở luồng
        chính, và ngược lại; mã thoát phải 0. Máy không mở được Tk (CI Linux không màn hình) thì bỏ qua: bài thuần ở trên vẫn chạy."""
        r = subprocess.run([sys.executable, '-c', CHAY_TK_THAT], cwd=GOC, capture_output=True, timeout=120,
                           env=dict(os.environ, PYTHONIOENCODING='utf-8'))
        ra = r.stdout.decode('utf-8', 'replace') + r.stderr.decode('utf-8', 'replace')
        if r.returncode == 3 and 'KHONG_TK' in ra:
            self.skipTest('máy này không mở được cửa sổ Tk (CI Linux không màn hình): %s' % ra.strip()[:200])
        self.assertEqual(r.returncode, 0, 'tiến trình vẽ hộp thật chết khi thu gom ở luồng khác (mã %#x): %s' % (r.returncode & 0xffffffff, ra[-600:]))
        self.assertIn('SONG 4', ra)
        self.assertNotIn('CON_SONG', ra, ra)
        self.assertNotIn('HONG', ra, ra)


    def test_ca_hop(self):
        for ma, ham in CA_HOP:
            with self.subTest(ma=ma):
                ham()

    def test_co_tat_goi_ham_cu(self):
        """Cờ tắt: bao, hoi_co, chon_mot, xin_noi của khoi_dong chạy đúng đường cũ (dòng lệnh khi Tk hỏng), không đụng hop._ve."""
        import builtins
        import khoi_dong
        with thu_hop(bat=False) as (ve, mb, log), doi(khoi_dong, _tk=lambda: (None, None, None), ma_may_chu=lambda: ''), \
                doi(builtins, input=lambda *a: '2'), contextlib.redirect_stdout(io.StringIO()):
            khoi_dong.bao('x')
            self.assertFalse(khoi_dong.hoi_co('Hỏi?'))
            self.assertEqual(khoi_dong.chon_mot('Chọn:', ['a', 'b']), 'b')
            self.assertIsNone(khoi_dong.xin_noi())
        self.assertEqual((ve.ds, mb, log), ([], [], []), 'cờ tắt mà hộp tự vẽ được gọi')

    def test_bao_hoi_chon_co_bat(self):
        import hop
        with thu_hop(tra=0) as (ve, mb, log):
            self.assertIsNone(hop.bao('Lời báo.'))
            self.assertTrue(hop.hoi('Hỏi?'))
            self.assertEqual(hop.chon('Chọn', ['a', 'b'], dang_dung='b'), 0)
        self.assertEqual(ve.ds[2][1]['dang_dung'], 1)
        self.assertEqual(list(ve.ds[0][1]['nut']), ['Đã hiểu'])
        for l, o in ve.ds:
            self.assertEqual(o['tieu_de'], TIEU_DE)
        with thu_hop(tra=1):
            self.assertFalse(hop.hoi('Hỏi?'))
        with thu_hop(tra=None):
            self.assertFalse(hop.hoi('Hỏi?'), 'đóng hộp hỏi là Không')
            self.assertIsNone(hop.chon('Chọn', ['a']))

    def test_nut_tuy_chon(self):
        import hop
        with thu_hop() as (ve, _, _):
            hop.bao('x', nut='Đóng')
            hop.hoi('y', co='Thoát', khong='Ở lại', mac_dinh='co')
        self.assertEqual(list(ve.ds[0][1]['nut']), ['Đóng'])
        self.assertEqual((list(ve.ds[1][1]['nut']), ve.ds[1][1]['mac_dinh'], ve.ds[1][1]['esc']), (['Thoát', 'Ở lại'], 0, 1))

    def test_p15_mo_lai_thi_cua_so_noi_may_hien_lai(self):
        """P15: bấm Thôi, để sau thì cai_dat dừng không ghi gì; lần mở sau cai_dat lại gọi cửa sổ nối máy."""
        import khoi_dong
        ch = os.path.join(tempfile.mkdtemp(dir=TMP), 'tram.json')
        goi = []
        with thu_hop() as (ve, mb, log), doi(khoi_dong, la_may_chu=lambda: False, thu_muc_syncthing=lambda: ([], ''), CAU_HINH=ch,
                                             xin_noi=lambda: goi.append(1) or []):
            self.assertIsNone(khoi_dong.cai_dat())
            self.assertIsNone(khoi_dong.cai_dat())
        self.assertFalse(os.path.exists(ch))
        self.assertEqual(len(goi), 2, 'lần mở sau phải hiện lại cửa sổ nối máy')

    def test_ten_cong_ty_khong_viet_cung(self):
        """C10: hộp tự vẽ không có tên công ty viết cứng."""
        with open(os.path.join(TRAM, 'hop.py'), encoding='utf-8') as f:
            ma = f.read()
        self.assertIsNone(re.search(r'B[aả]o Long', ma))

    def test_chi_tests_gan_bo_chuyen(self):
        """Chế độ thử: ngoài tests/ không chỗ nào gán hop._ve, hop._mb, hop._log, khay._ve."""
        lo = []
        for goc, con, tep in os.walk(GOC):
            con[:] = [c for c in con if c not in ('.git', 'node_modules', '__pycache__', 'tests', 'Cho-xoa', '.omc', '.claude', '.specify')]
            for t in tep:
                if not t.endswith('.py'):
                    continue
                p = os.path.join(goc, t)
                with open(p, encoding='utf-8', errors='replace') as f:
                    try:
                        cay = ast.parse(f.read())
                    except SyntaxError:
                        continue
                for n in ast.walk(cay):
                    for d in (n.targets if isinstance(n, ast.Assign) else []):
                        for x in (d.elts if isinstance(d, ast.Tuple) else [d]):
                            if isinstance(x, ast.Attribute) and x.attr in ('_ve', '_mb', '_log') and isinstance(x.value, ast.Name) \
                                    and x.value.id in ('hop', 'khay'):
                                lo.append(os.path.relpath(p, GOC))
        self.assertEqual(lo, [])

    def test_khong_con_yes_no(self):
        """Chữ người đọc của hộp mới không còn Yes/No: chuỗi trong hop.py và mọi chữ mới (đối số sau của kieu_moi.chu) ở tram/."""
        lo = []
        for t in os.listdir(TRAM):
            if not t.endswith('.py'):
                continue
            with open(os.path.join(TRAM, t), encoding='utf-8') as f:
                cay = ast.parse(f.read())
            for n in ast.walk(cay):
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == 'chu' and len(n.args) == 2 \
                        and isinstance(n.args[1], ast.Constant) and isinstance(n.args[1].value, str) and re.search(r'\b(Yes|No)\b', n.args[1].value):
                    lo.append('%s: %s' % (t, n.args[1].value))
        self.assertIn('hop.py', os.listdir(TRAM))
        self.assertEqual(lo, [])

    def test_mau_hop_la_token_dna(self):
        """Hộp tự vẽ dùng màu của DNA chung (van-phong/src/css/dna.css), không màu riêng: mọi mã màu trong hop.MAU có trong dna.css."""
        import hop
        with open(os.path.join(GOC, 'van-phong', 'src', 'css', 'dna.css'), encoding='utf-8') as f:
            dna = dict(re.findall(r'--dna-([a-z0-9]+):\s*(#[0-9a-fA-F]{6})\b', f.read()))
        self.assertTrue(hop.MAU)
        for k, v in hop.MAU.items():
            self.assertIn(k, dna, 'hop.MAU[%s] không phải token DNA' % k)
            self.assertEqual(v.lower(), dna[k].lower(), 'hop.MAU[%s] lệch dna.css' % k)
