# -*- coding: utf-8 -*-
"""B38-3: hợp đồng /api của máy chủ Host khi dựng app Host mới (38h: "API chỉ thêm, không sửa").

App Host mới (van-phong/src/host-moi) chỉ đọc dữ liệu qua chính các /api mà trang cũ và Bàn Việc đang dùng. Bài này giữ:
- mọi đường /api máy chủ đang nhận (GET và POST) vẫn còn;
- dạng trả lời (đường trường và kiểu, không ghi giá trị) của các GET /api/* và vài POST mẫu không đổi gì trên đĩa vẫn còn đủ:
  thêm trường được, bớt trường hay đổi kiểu thì hỏng.
Mẫu ở tests/mau-host/dang-api-host.json, dựng ở gốc B38-3 bằng `python tests/test_b38_hop_dong_api.py --ghi`. Chỉ dựng lại mẫu khi
chủ đồng ý đổi hợp đồng. Phía Bàn Việc (tram/giao_dien.py) đã có bài chặt hơn: test_b24_api.py (không thêm, không bớt, không đổi).
"""
import re
import sys as _sys

from khung import *  # noqa: F401,F403

MAU = os.path.join(GOC, 'tests', 'mau-host', 'dang-api-host.json')
GET = ('/api/ping', '/api/dang-nhap', '/api/state')
# POST mẫu: không ghi gì lên đĩa (lệnh lạ, thiếu câu hỏi, AI tài liệu khi chưa là quản trị)
POST = (('/api/act', {'do': 'khong-co-lenh-nay'}), ('/api/ask', {}), ('/api/tai-lieu', {'viec': 'trang_thai'}))


def duong_may_chu():
    """Đường /api máy chủ nhận: GET viết trong do_GET của web.py, POST theo dang_nhap.LENH_CAN_PHIEN + DUONG_DN."""
    with open(os.path.join(HERE, 'thienkhu', 'may_chu', 'web.py'), encoding='utf-8') as f:
        web = f.read()
    than = web[web.index('def do_GET'):web.index('def do_POST')]
    return {'GET': sorted(set(re.findall(r"'(/api/[a-z0-9/_-]+)'", than))),
            'POST': sorted(set(mc.dang_nhap.LENH_CAN_PHIEN + mc.dang_nhap.DUONG_DN))}


def kieu(x):
    return 'null' if x is None else 'bool' if isinstance(x, bool) else 'so' if isinstance(x, (int, float)) else \
        'chu' if isinstance(x, str) else 'list' if isinstance(x, list) else 'dict'


def dang(x, dau='', ra=None):
    """Đường trường → kiểu. Phần tử danh sách gộp dưới `[]`; khoá không giống tên trường (tên người, mã máy...) gộp dưới `*`."""
    ra = {} if ra is None else ra
    k = kieu(x)
    if ra.get(dau, 'null') == 'null':
        ra[dau] = k
    if k == 'dict':
        for t, v in x.items():
            dang(v, dau + '.' + (t if re.fullmatch(r'[a-z_][a-z0-9_]*', t) else '*'), ra)
    elif k == 'list':
        for v in x:
            dang(v, dau + '[]', ra)
    return ra


def chup():
    """Dạng trả lời hiện tại: {'duong': ..., 'dang': {'GET /api/x': {đường: kiểu}, 'POST /api/x': {...}}}."""
    ra = {}
    for d in GET:
        with urllib.request.urlopen(BASE + d, timeout=30) as r:
            ra['GET ' + d] = dict(dang(json.loads(r.read().decode('utf-8'))), ma=r.status)
    for d, than in POST:
        try:
            code, res = post(d, than)
        except urllib.error.HTTPError as e:
            code, res = e.code, json.loads(e.read().decode('utf-8'))
        ra['POST ' + d] = dict(dang(res), ma=code)
    return {'duong': duong_may_chu(), 'dang': ra}


def rong_tren(d, co):
    """Trường d vắng vì danh sách hay bảng chứa nó lúc này rỗng (hay null): không phải mất trường."""
    while d:
        d = d[:-2] if d.endswith('[]') else d[:d.rindex('.')]
        if d in co:
            return co[d] == 'null' or not any(x.startswith(d) and len(x) > len(d) for x in co)
    return False


def thieu(mau, nay):
    """Những gì mẫu có mà bây giờ không còn: đường mất, trường mất, kiểu đổi (null ở một phía thì không tính đổi kiểu)."""
    mat = ['%s %s' % (k, d) for k in mau['duong'] for d in mau['duong'][k] if d not in nay['duong'].get(k, [])]
    for api, truong in mau['dang'].items():
        co = nay['dang'].get(api, {})
        for d, k in truong.items():
            if d not in co:
                if not rong_tren(d, co):
                    mat.append('%s: mất trường %s' % (api, d or '(gốc)'))
            elif k != co[d] and 'null' not in (k, co[d]):
                mat.append('%s: %s đổi kiểu %s → %s' % (api, d or '(gốc)', k, co[d]))
    return mat


class HopDongApiHost(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.path.isfile(MAU):
            raise unittest.SkipTest('chưa có mẫu: chạy python tests/test_b38_hop_dong_api.py --ghi ở gốc')
        with open(MAU, encoding='utf-8') as f:
            cls.mau = json.load(f)
        cls.nay = chup()

    def test_duong_api_chi_them(self):
        self.assertEqual([x for x in thieu(self.mau, self.nay) if ':' not in x], [], 'đường /api máy chủ không còn nhận')

    def test_dang_tra_loi_chi_them(self):
        self.assertEqual([x for x in thieu(self.mau, self.nay) if ':' in x], [], 'dạng trả lời /api bị bớt trường hay đổi kiểu')

    def test_mau_du(self):
        self.assertEqual(sorted(self.mau['dang']), sorted(['GET ' + d for d in GET] + ['POST ' + d for d, _ in POST]))
        self.assertGreater(len(self.mau['dang']['GET /api/state']), 100, 'mẫu /api/state quá ít trường: dựng lại trên dữ liệu thử đủ')

    def test_bai_bat_duoc(self):
        """Tự kiểm: bớt một trường, đổi kiểu, mất một đường thì bài bắt được; thêm trường thì không."""
        nay = json.loads(json.dumps(self.mau))
        self.assertEqual(thieu(self.mau, nay), [])
        nay['dang']['GET /api/state']['.them_moi'] = 'chu'
        self.assertEqual(thieu(self.mau, nay), [])
        nay['dang']['GET /api/state'].pop('.org')
        nay['dang']['GET /api/ping']['.ok'] = 'chu'
        nay['duong']['POST'].remove('/api/act')
        self.assertEqual(len(thieu(self.mau, nay)), 3, thieu(self.mau, nay))
        nay = json.loads(json.dumps(self.mau))     # bảng tên xã lúc này rỗng: các trường con vắng không tính là mất
        nay['dang']['GET /api/state'] = {k: v for k, v in nay['dang']['GET /api/state'].items() if not k.startswith('.an_giang.pl.')}
        self.assertEqual(thieu(self.mau, nay), [])


if __name__ == '__main__':
    if '--ghi' in _sys.argv:
        with open(MAU, 'w', encoding='utf-8', newline='\n') as f:
            json.dump(chup(), f, ensure_ascii=False, indent=1, sort_keys=True)
            f.write('\n')
        print('đã ghi', MAU)
        os._exit(0)     # máy chủ thử của khung còn chạy nền
    unittest.main()
