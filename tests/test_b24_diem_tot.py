# -*- coding: utf-8 -*-
"""B24 (T007): điểm tốt phải giữ (FR-004; analyze-1 E6). Mỗi ID trong tests/mau-giao-dien/diem-tot.txt phải có ca trong sổ ca khung.CA;
thiếu một ID là HỎNG. Từ B45 (trang viết lại) danh sách chỉ còn các điểm tốt ngoài trang, màn Cập nhật và mã KD-640; tệp viết tay.

KD-640 (analyze-3 E33): Bàn Việc không bao giờ nhận bản có số nhỏ hơn bản đang chạy (tram/khoi_dong.py:640-658, B24 không sửa).
"""
import hashlib

from khung import *  # noqa: F401,F403
import khung as K

MAU = os.path.join(GOC, 'tests', 'mau-giao-dien', 'diem-tot.txt')


def setUpModule():
    getattr(K, 'bat_dau_b24', lambda: None)()


def test_KD_640_khong_nhan_ban_so_nho_hon(t=None):
    """Thư mục có phien-ban.json với phien_ban = PHIEN_BAN - 1, tệp bản mới đúng cỡ, đúng mã băm: _ban_trong trả None. Cùng tệp với số
    PHIEN_BAN + 1 thì được nhận, nên None ở trên là vì số bản. Trả về chữ cho khung (ca ngoài trình duyệt)."""
    import khoi_dong
    d = tempfile.mkdtemp(dir=TMP)
    b = b'ban-moi-mau-' + str(time.time()).encode()
    with open(os.path.join(d, khoi_dong.TEP_BAN_MOI), 'wb') as f:
        f.write(b)

    def phieu(so):
        viet(os.path.join(d, 'phien-ban.json'), json.dumps({'sha256': hashlib.sha256(b).hexdigest(), 'size': len(b), 'phien_ban': so}))
        return khoi_dong._ban_trong(d)
    if phieu(tram.PHIEN_BAN - 1) is not None:
        raise AssertionError('KD-640: Bàn Việc nhận bản có số nhỏ hơn bản đang chạy')
    if phieu(tram.PHIEN_BAN + 1) != (os.path.join(d, khoi_dong.TEP_BAN_MOI), tram.PHIEN_BAN + 1):
        raise AssertionError('KD-640: bản số lớn hơn, đúng cỡ, đúng mã băm không được nhận: phép thử không đúng chỗ')
    return ''


if hasattr(K, 'dang_ky_ca'):
    K.dang_ky_ca('KD-640', test_KD_640_khong_nhan_ban_so_nho_hon)


class B24DiemTot(unittest.TestCase):

    def test_KD_640_khong_nhan_ban_so_nho_hon(self):
        test_KD_640_khong_nhan_ban_so_nho_hon()

    def test_moi_diem_tot_co_ca(self):
        self.assertTrue(os.path.isfile(MAU), 'thiếu tests/mau-giao-dien/diem-tot.txt')
        with open(MAU, encoding='utf-8') as f:
            ids = [d.strip() for d in f if d.strip() and not d.startswith('# ')]
        self.assertIn('KD-640', ids)
        # 18 = 20 mục còn lại sau B45 (trang viết lại) trừ H-006, H-017 mà B43 gỡ cùng phần đồng bộ
        self.assertGreaterEqual(len(ids), 18, 'diem-tot.txt: bỏ một điểm tốt là bỏ một lời hứa với người dùng; sửa số này cùng lý do')
        importlib = __import__('importlib')
        import glob
        for p in sorted(glob.glob(os.path.join(GOC, 'tests', 'test_b24_*.py'))):
            importlib.import_module(os.path.splitext(os.path.basename(p))[0])
        co = [i for i in ids if K.ca_cua(i)]
        thieu = [i for i in ids if i not in co]
        print('\nĐiểm tốt: %d ID có ca, %d ID còn thiếu' % (len(co), len(thieu)), file=sys.stderr)
        self.assertIn('KD-640', co)
        self.assertEqual(thieu, [], 'mọi điểm tốt FR-004 phải có ca')
