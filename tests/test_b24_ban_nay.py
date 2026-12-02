# -*- coding: utf-8 -*-
"""B24 (T036): phần riêng của bàn (ban-nay.json) không đọc được thì Bàn Việc báo, không im lặng (FR-006; spec FR-002 CHK019; research R-13; C1).

doc_ban_nay() trả None cho cả ba ca hỏng (quá 500.000 byte, JSON hỏng, thiếu tên) y như khi máy chủ chưa ghi tệp. Bàn Việc báo qua danh sách
van_de đã có trong /api/state: mã mới ban-nay-hong của tram/suc_khoe.py, chỉ nhắc trên máy này (CHI_MAY: ma_gui bỏ nó, không đi vào giao thức
hộp thư). Ở PR trung gian chỉ phát khi kieu_moi.BAT; cờ tắt thì Bàn Việc y như trước. Trang mới hiện câu báo ở chỗ phần Drive của Hôm nay (M06).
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

    def test_ba_ca_hong_co_ma_ban_nay_hong_khi_co_bat(self):
        K.bat_co(self)
        for ca in ('qua-lon', 'json-hong', 'thieu-ten'):
            with self.subTest(ca=ca):
                ban_nay_hong(self.d, ca)
                self.assertIsNone(giao_dien.doc_ban_nay(self.d), 'ca %s phải là ca doc_ban_nay() trả None' % ca)
                vd = [x for x in self.kiem() if x['ma'] == 'ban-nay-hong']
                self.assertEqual(len(vd), 1, 'ca %s: van_de thiếu mã ban-nay-hong' % ca)
                self.assertEqual((vd[0]['text'], vd[0]['lam']), (CAU, LAM), 'chữ phải đúng research R-13')
                self.assertEqual(sorted(vd[0]), ['lam', 'ma', 'so', 'ten', 'text'], 'mỗi mục van_de giữ đúng các trường như hôm nay (FR-002)')

    def test_ma_khong_ve_may_chu(self):
        K.bat_co(self)
        self.assertIn('ban-nay-hong', suc_khoe.CHI_MAY, 'ban-nay-hong chỉ nhắc trên máy này')
        ban_nay_hong(self.d, 'json-hong')
        vd = self.kiem()
        self.assertIn('ban-nay-hong', ma_cua(vd))
        self.assertNotIn('ban-nay-hong', ma_cua(suc_khoe.ma_gui(vd)), 'ma_gui (phần kể về máy chủ) phải bỏ ban-nay-hong')

    def test_co_tat_thi_khong_co_ma(self):
        import kieu_moi
        self.assertFalse(kieu_moi.BAT)
        for ca in ('qua-lon', 'json-hong', 'thieu-ten'):
            with self.subTest(ca=ca):
                ban_nay_hong(self.d, ca)
                self.assertNotIn('ban-nay-hong', ma_cua(self.kiem()), 'cờ tắt thì Bàn Việc y như trước')

    def test_ban_moi_chua_co_tep_thi_khong_co_ma(self):
        K.bat_co(self)
        self.assertFalse(os.path.exists(os.path.join(self.d, tram.HOP_THU, 'ban-nay.json')))
        self.assertNotIn('ban-nay-hong', ma_cua(self.kiem()), 'máy chủ chưa ghi phần riêng (bàn mới) không phải là hỏng')

    def test_ban_nay_tot_thi_khong_co_ma(self):
        K.bat_co(self)
        p = ban_nay_hong(self.d, 'json-hong')
        with open(p, 'w', encoding='utf-8') as f:
            json.dump({'ten': 'NhanvienD', 'giao_dien': 'moi'}, f)
        self.assertIsNotNone(giao_dien.doc_ban_nay(self.d))
        self.assertNotIn('ban-nay-hong', ma_cua(self.kiem()))


# ---------------- ca trang (khung.CA): câu báo hiện ở chỗ phần Drive của Hôm nay ----------------
def test_W_068_ban_nay_hong_hien_o_phan_drive(t):
    """Bàn mẫu có ban-nay.json hỏng: vòng kiểm của Bàn Việc (suc_khoe.kiem) đưa mã ban-nay-hong vào van_de; Hôm nay hiện câu báo và việc cần
    làm trong thẻ Drive (chỗ phần Drive, R-13)."""
    nha = giao_dien.S['thu_muc']
    p = os.path.join(nha, tram.HOP_THU, 'ban-nay.json')
    cu = open(p, encoding='utf-8').read() if os.path.exists(p) else None
    vd_cu = giao_dien.S.get('van_de')
    try:
        ban_nay_hong(nha, 'json-hong')
        giao_dien.S['van_de'] = suc_khoe.kiem(nha, thay=True, now=time.time(), nho={})
        if 'ban-nay-hong' not in ma_cua(giao_dien.S['van_de']):
            raise AssertionError('vòng kiểm không phát ban-nay-hong khi ban-nay.json hỏng')
        t.tinh("location.hash='man=hom-nay';BV.ui.tai()")
        t.tinh("new Promise(function(r){setTimeout(r,150)})")
        r = t.tinh("""(function(){var e=document.querySelector('[data-man="hom-nay"] [data-o="drive-bao"]');
          if(!e||e.closest('[hidden]')||!e.getClientRects().length)return null;var the=e.closest('section');
          return {chu:e.textContent.replace(/\\s+/g,' ').trim(),the:the?(the.querySelector('h2')||{}).textContent:''}})()""")
        if not r:
            raise AssertionError('Hôm nay không hiện câu báo phần riêng hỏng')
        if CAU not in r['chu'] or LAM not in r['chu']:
            raise AssertionError('câu báo sai chữ: %r' % r['chu'])
        if 'Drive' not in (r['the'] or ''):
            raise AssertionError('câu báo phải nằm ở thẻ phần Drive, đang ở %r' % r['the'])
    finally:
        if cu is None:
            if os.path.exists(p):
                os.remove(p)
        else:
            with open(p, 'w', encoding='utf-8') as f:
                f.write(cu)
        if vd_cu is None:
            giao_dien.S.pop('van_de', None)
        else:
            giao_dien.S['van_de'] = vd_cu
        t.tinh("BV.ui.tai()")
        t.tinh("new Promise(function(r){setTimeout(r,100)})")


if hasattr(K, 'dang_ky_ca'):
    K.dang_ky_ca('W-068', test_W_068_ban_nay_hong_hien_o_phan_drive, 'du-man', K.CHE_DO)
