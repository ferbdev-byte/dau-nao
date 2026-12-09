# -*- coding: utf-8 -*-
"""B24 (T006): không thêm, không bớt, không đổi /api nào của Bàn Việc (FR-002; analyze-1 E4, analyze-2 E27).

So với tests/mau-giao-dien/dang-api.json, mẫu do cong-cu/mau-giao-dien.py dựng ở gốc mỗi PR B24 bằng chính hàm chup() dưới đây:
- danh sách đường /api mà tram/giao_dien.py phục vụ (GET và POST, đọc bằng ast);
- dạng trả lời (tên trường, kiểu, mã trả; không ghi giá trị) của mọi GET /api/*, các POST với thân đúng và phiên mẫu, và các POST lỗi,
  trên Bàn Việc dựng trong tiến trình với bộ dữ liệu "đủ màn". Ngoại lệ duy nhất được thêm: giá trị mã vấn đề ban-nay-hong (R-13).
PR cuối B24-7 (T085 gỡ cờ): trường vai_ten của tac_nhan trong /api/state, ở gốc chỉ có khi cờ kieu_moi bật, nay luôn có; mẫu dựng lại ở T089,
chỉ thêm trường đó (chỉ THÊM, không đổi nghĩa).
"""
import re
import subprocess
from unittest import mock

from khung import *  # noqa: F401,F403
import khung as K

MAU = os.path.join(GOC, 'tests', 'mau-giao-dien', 'dang-api.json')
MOT_TEP = b'%PDF-1.4 tep mau'


def setUpModule():
    getattr(K, 'bat_dau_b24', lambda: None)()


def duong_api():
    """Đường /api trong do_GET và do_POST của tram/giao_dien.py: {'GET': [...], 'POST': [...]}."""
    with open(os.path.join(GOC, 'tram', 'giao_dien.py'), encoding='utf-8') as f:
        cay = ast.parse(f.read())
    ra = {}
    for n in ast.walk(cay):
        if isinstance(n, ast.FunctionDef) and n.name in ('do_GET', 'do_POST'):
            ra[n.name[3:]] = sorted({c.value.split('?')[0] for c in ast.walk(n) if isinstance(c, ast.Constant) and isinstance(c.value, str)
                                     and c.value.startswith('/api')})
    return ra


def dang(v):
    """Dạng của một giá trị JSON: tên kiểu; dict thì dạng từng khoá; list thì các dạng phần tử khác nhau (xếp theo chữ).
    dict mà mọi khoá là số (như thay_doi: số bản -> lời) thì khoá là dữ liệu, đổi mỗi bản: gộp thành một khoá '<so>'."""
    if isinstance(v, dict) and v and all(re.match(r'^\d+$', k) for k in v):
        return {'<so>': dang(list(v.values()))}
    if isinstance(v, dict):
        return {k: dang(x) for k, x in sorted(v.items())}
    if isinstance(v, list):
        return [json.loads(s) for s in sorted({json.dumps(dang(x), sort_keys=True) for x in v})]
    return {bool: 'bool', int: 'int', float: 'float', str: 'str', type(None): 'null'}.get(type(v), type(v).__name__)


def goi(url, phuong, duong, than=None, dau=None):
    h = {'X-Tram': '1', 'Content-Type': 'application/json'} if dau is None else dau
    du = than if isinstance(than, bytes) or than is None else json.dumps(than).encode('utf-8')
    req = urllib.request.Request(url.rstrip('/') + duong, data=du if phuong == 'POST' else None, headers=h, method=phuong)
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, json.loads(r.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode('utf-8'))
        finally:
            e.close()


GET = ('/api/state', '/api/ping', '/api/tt', '/api/ke-toan', '/api/ke-toan/huong-dan?ma=so-quy', '/api/thu-muc-chung',
       '/api/tra?ma=khong-co', '/api/tra-chung?ma=khong-co', '/api/khong-co')
POST = (('/api/dang-nhap', {'mat_khau': 'sai mật khẩu'}), ('/api/doi-mat-khau', {}), ('/api/lo-drive', {'lenh': 'kiem'}),
        ('/api/xin', {'hoi': 'Hợp đồng khách A'}), ('/api/xin', {'hoi': 'x'}), ('/api/ho-so', {'lenh': 'mo', 'ten': 'Hồ sơ mẫu', 'kieu': 'duyet'}),
        ('/api/gop-y', {'loai': 'gop-y', 'noi_dung': 'Góp ý mẫu cho người điều hành'}), ('/api/lay-lai', {'tat_ca': True}),
        ('/api/lay-chung', {'id': 'khong-co', 'duong': 'a.pdf'}), ('/api/hop-gui', {'lam': 'gui'}), ('/api/drive', {'lam': 'keo'}),
        ('/api/chon-chung', {'duong': 'khong-co'}), ('/api/ke-toan/giai-trinh', {'id': 'khong-co', 'loai': 'Thu', 'ghi_chu': 'mẫu'}),
        ('/api/ke-toan/so', {'ma': 'khong-co'}), ('/api/an-giang/sua', {'ma': 'xa-an-phu', 'thay': {'gui': True}, 'ten': 'An Phú'}),
        ('/api/mo', {'ten': 'cai-dat.exe'}), ('/api/act', {}), ('/api/ask', {}), ('/api/cap-nhat', {}), ('/api/da-hieu', {}),
        ('/api/cam-tay', {'buoc': 1}),
        ('/api/khong-co', {}))


def goi_dung(url):
    """POST /api/dung mà không tắt tiến trình kiểm. Bộ xử lý trả lời rồi mới tạo threading.Timer gọi os._exit; Timer giả chỉ được gỡ sau khi
    bộ xử lý đã tạo nó, nên dù bộ xử lý chậm bao lâu cũng không có Timer thật nào chạy (review B24-1a v1 PHẢI SỬA 1)."""
    da = threading.Event()

    class TimerGia:
        def __init__(self, *a, **k):
            da.set()

        def start(self):
            pass
    with mock.patch.object(giao_dien.threading, 'Timer', TimerGia):
        kq = goi(url, 'POST', '/api/dung', {})
        if not da.wait(30):
            raise AssertionError('/api/dung không hẹn giờ tắt như main')
    return kq


def chup():
    """Dạng mọi /api ở mã hiện có. Dùng cho bài này và cho công cụ dựng mẫu (cong-cu/mau-giao-dien.py)."""
    class _Tc(unittest.TestCase):
        def runTest(self):
            pass
    tc = _Tc()
    try:
        url = K.ban_viec_thu(tc, bo='du-man', trang=False)
        tra = {}
        for d in GET:
            tra['GET ' + d] = goi(url, 'GET', d)
        for d, b in POST:
            tra['POST %s %s' % (d, json.dumps(b, ensure_ascii=True, sort_keys=True))] = goi(url, 'POST', d, b)
        tra['POST /api/gui (tệp)'] = goi(url, 'POST', '/api/gui', MOT_TEP, {'X-Tram': '1', 'X-Ten': 'Phieu-mau.pdf'})
        tra['POST /api/ke-toan/gui (tệp)'] = goi(url, 'POST', '/api/ke-toan/gui', MOT_TEP, {'X-Tram': '1', 'X-Ten': 'So-mau.xlsx'})
        tra['POST /api/xin (thiếu X-Tram)'] = goi(url, 'POST', '/api/xin', {'hoi': 'mẫu'}, {'Content-Type': 'application/json'})
        tra['POST /api/xin (thân hỏng)'] = goi(url, 'POST', '/api/xin', b'{hong', None)
        tra['POST /api/dung'] = goi_dung(url)
        tra['POST /api/dang-xuat'] = goi(url, 'POST', '/api/dang-xuat', {})
        tra['GET /api/tt (đã đăng xuất)'] = goi(url, 'GET', '/api/tt')
        tra['GET /api/state (Host lạ)'] = goi(url, 'GET', '/api/state', None, {'Host': 'vi-du.vn'})
    finally:
        tc.doCleanups()
    return {'duong': duong_api(), 'tra': {k: {'ma': c, 'dang': dang(j)} for k, (c, j) in tra.items()}}


class B24Api(unittest.TestCase):

    def mau(self):
        self.assertTrue(os.path.isfile(MAU), 'thiếu tests/mau-giao-dien/dang-api.json: chạy python cong-cu/mau-giao-dien.py ở gốc PR')
        with open(MAU, encoding='utf-8') as f:
            m = json.load(f)
        self.assertRegex(m.get('goc', ''), r'^[0-9a-f]{40}$', 'mẫu ghi commit gốc')
        return m

    def test_duong_api_khong_them_khong_bot(self):
        self.assertEqual(duong_api(), self.mau()['duong'])

    def test_dang_tra_loi_khong_doi(self):
        m = self.mau()
        hien = chup()['tra']
        self.assertEqual(sorted(hien), sorted(m['tra']), 'bộ lời gọi của bài khác bộ ở mẫu: dựng lại mẫu ở gốc PR')
        for k in sorted(m['tra']):
            self.assertEqual(hien[k], m['tra'][k], k)

    def test_dung_cham_khong_tat_tien_trinh_kiem(self):
        """Review B24-1a v1 PHẢI SỬA 1: bộ xử lý /api/dung trả lời rồi mới hẹn giờ tắt tiến trình. Chậm 50 ms sau lời trả thì tiến trình kiểm
        vẫn phải sống (trước đây thoát mã 0 giữa chừng, CI xanh giả). Chạy ở tiến trình con để lỗi không tắt chính bộ kiểm này."""
        ma = ("import sys, time; sys.path.insert(0, 'tests'); import test_b24_api as t, giao_dien\n"
              "goc = giao_dien.H._json\n"
              "def cham(self, *a, **k):\n"
              "    goc(self, *a, **k)\n"
              "    if self.path == '/api/dung': time.sleep(0.05)\n"
              "giao_dien.H._json = cham\n"
              "t.chup(); print('SONG', flush=True); time.sleep(1.5); print('XONG', flush=True)\n")
        r = subprocess.run([sys.executable, '-X', 'utf8', '-c', ma], cwd=GOC, capture_output=True, timeout=120)
        ra = r.stdout.decode('utf-8', 'replace')
        self.assertIn('XONG', ra, 'tiến trình kiểm bị /api/dung tắt (mã %d): %s' % (r.returncode, r.stderr.decode('utf-8', 'replace')[-800:]))

    def test_dang_bo_qua_gia_tri(self):
        self.assertEqual(dang({'b': [1, 2, 'x'], 'a': None, 'c': {'d': 1.5, 'e': True}}),
                         {'a': 'null', 'b': ['int', 'str'], 'c': {'d': 'float', 'e': 'bool'}})
        self.assertEqual(dang({'69': ['x'], '68': ['y', 'z']}), dang({'64': ['x']}), 'khoá số bản là dữ liệu, không phải dạng')
