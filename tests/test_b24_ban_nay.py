# -*- coding: utf-8 -*-
"""B24 (T036): phần riêng của bàn (ban-nay.json) không đọc được thì Bàn Việc báo, không im lặng (FR-006; spec FR-002 CHK019; research R-13; C1).

doc_ban_nay() trả None cho cả ba ca hỏng (quá 500.000 byte, JSON hỏng, thiếu tên) y như khi máy chủ chưa ghi tệp. Bàn Việc báo qua danh sách
van_de đã có trong /api/state: mã mới ban-nay-hong của tram/suc_khoe.py, chỉ nhắc trên máy này (CHI_MAY: ma_gui bỏ nó, không đi vào giao thức
hộp thư).
"""
from khung import *  # noqa: F401,F403
import khung as K
import giao_dien
import suc_khoe
import tram

CAU = 'Bàn Việc chưa đọc được phần riêng của bàn từ máy chủ.'          # research R-13, nguyên văn
LAM = 'Nhắn người điều hành: phần riêng của bàn bị hỏng.'


def setUpModule():
    getattr(K, 'bat_dau_b24', lambda: None)()


def ban_nay_hong(thu_muc, ca):
    """Ghi ban-nay.json hỏng theo một trong ba ca của R-13."""
    p = os.path.join(thu_muc, tram.HOP_THU, 'ban-nay.json')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if ca == 'qua-lon':
        than = json.dumps({'ten': 'NhanvienD', 'giao_dien': 'moi', 'dem': ''})
        than = than[:-2] + 'x' * (500001 - len(than.encode('utf-8'))) + '"}'
        assert len(than.encode('utf-8')) == 500001
    elif ca == 'json-hong':
        than = '{"ten": "NhanvienD", "giao_dien": "moi"'
    else:
        than = json.dumps({'giao_dien': 'moi', 'luc': 1})
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(than)
    return p


def ma_cua(ds):
    return [x['ma'] for x in ds]


class B24BanNay(unittest.TestCase):

    def setUp(self):
        self.d = tempfile.mkdtemp(dir=TMP)

    def kiem(self):
        return suc_khoe.kiem(self.d, thay=True, now=time.time(), nho={})

    def test_ba_ca_hong_co_ma_ban_nay_hong(self):
        for ca in ('qua-lon', 'json-hong', 'thieu-ten'):
            with self.subTest(ca=ca):
                ban_nay_hong(self.d, ca)
                self.assertIsNone(giao_dien.doc_ban_nay(self.d), 'ca %s phải là ca doc_ban_nay() trả None' % ca)
                vd = [x for x in self.kiem() if x['ma'] == 'ban-nay-hong']
                self.assertEqual(len(vd), 1, 'ca %s: van_de thiếu mã ban-nay-hong' % ca)
                self.assertEqual((vd[0]['text'], vd[0]['lam']), (CAU, LAM), 'chữ phải đúng research R-13')
                self.assertEqual(sorted(vd[0]), ['lam', 'ma', 'so', 'ten', 'text'], 'mỗi mục van_de giữ đúng các trường như hôm nay (FR-002)')

    def test_ma_khong_ve_may_chu(self):
        self.assertIn('ban-nay-hong', suc_khoe.CHI_MAY, 'ban-nay-hong chỉ nhắc trên máy này')
        ban_nay_hong(self.d, 'json-hong')
        vd = self.kiem()
        self.assertIn('ban-nay-hong', ma_cua(vd))
        self.assertNotIn('ban-nay-hong', ma_cua(suc_khoe.ma_gui(vd)), 'ma_gui (phần kể về máy chủ) phải bỏ ban-nay-hong')

    def test_ban_moi_chua_co_tep_thi_khong_co_ma(self):
        self.assertFalse(os.path.exists(os.path.join(self.d, tram.HOP_THU, 'ban-nay.json')))
        self.assertNotIn('ban-nay-hong', ma_cua(self.kiem()), 'máy chủ chưa ghi phần riêng (bàn mới) không phải là hỏng')

    def test_ban_nay_tot_thi_khong_co_ma(self):
        p = ban_nay_hong(self.d, 'json-hong')
        with open(p, 'w', encoding='utf-8') as f:
            json.dump({'ten': 'NhanvienD', 'giao_dien': 'moi'}, f)
        self.assertIsNotNone(giao_dien.doc_ban_nay(self.d))
        self.assertNotIn('ban-nay-hong', ma_cua(self.kiem()))
