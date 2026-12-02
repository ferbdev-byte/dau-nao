# -*- coding: utf-8 -*-
"""B24 (T046): /api/state của Bàn Việc không làm lại việc nặng theo cỡ hộp thư mỗi lần hỏi (FR-033).

Số đo T020 (bao-cao-do-b24-1.md): 5.001 phiếu, bảng Drive 4.000 file, 20 hồ sơ × 200 file, p95 556 ms. Hai chỗ tốn:
- `_viec` mở và đọc mọi phiếu của ba ngăn, dù chỉ trả 6 phiếu mới nhất mỗi ngăn;
- `ho_so._goi_y` xếp lại cả bảng Drive và tách chữ lại mọi tên file cho từng hồ sơ.
Bài so với cách cũ (chép nguyên văn từ ea901ad làm mẫu): cùng giá trị trả về, nhưng chỉ mở chừng ấy phiếu và chỉ xếp bảng Drive một lần.
"""
import re
from unittest import mock

from khung import *  # noqa: F401,F403
import khung as K
import ho_so

tram = sys.modules['tram']


def setUpModule():
    getattr(K, 'bat_dau_b24', lambda: None)()


def viec_cu(d, trang_thai, n=6):
    """tram/giao_dien.py:_viec ở ea901ad (trước T046)."""
    ds = []
    cho = [d] + ([os.path.join(d, x) for x in os.listdir(d) if os.path.isdir(os.path.join(d, x))] if os.path.isdir(d) else [])
    for thu in cho:
        try:
            ten = [f for f in os.listdir(thu) if f.endswith('.md')]
        except OSError:
            continue
        for f in ten:
            p = os.path.join(thu, f)
            try:
                with open(p, encoding='utf-8-sig', errors='replace') as fh:
                    text = fh.read(6000)
                mt = os.path.getmtime(p)
            except OSError:
                continue
            _meta, than = tram.tach(text)
            kq = ''
            if '## Kết quả' in than:
                than, kq = than.split('## Kết quả', 1)
            ds.append({'ten': tram.tieu_de(than, 300), 'luc': mt, 'ket_qua': ' '.join(kq.split())[:200], 'tt': trang_thai,
                       'ai': os.path.basename(thu) if thu != d else ''})
    ds.sort(key=lambda x: -x['luc'])
    return len(ds), ds[:n]


def tu_khoa_cu(ten):
    goc = ho_so._BAN_SAO.sub('', os.path.splitext(str(ten))[0].strip()).lower()
    return {x for x in re.split(r'[_\s]+', goc) if len(x) >= 4 and not re.match(r'^\d{4}-\d{2}-\d{2}', x) and not re.match(r'^[a-z]{1,3}\d*$', x)}


def goi_y_cu(h, bang, da_gan):
    """tram/ho_so.py:_goi_y ở ea901ad (trước T046)."""
    cua = set()
    for e in h['tep']:
        cua |= tu_khoa_cu(e['ten'])
    if not cua:
        return None
    for ma, (cho, t) in sorted(bang.items(), key=lambda x: (-int(x[1][1].get('tu') or 0), x[0])):
        if ma in da_gan or ma in h['bo'] or (cho == 'ke' and h['kieu'] != 'duyet'):
            continue
        if tu_khoa_cu(t.get('ten') or '') & cua:
            return {'ma': ma, 'ten': str(t.get('ten') or ''), 'o': cho}
    return None


class B24ApiNhanh(unittest.TestCase):

    def setUp(self):
        self.tam = tempfile.mkdtemp(dir=TMP)
        self.addCleanup(shutil.rmtree, self.tam, True)

    def ngan(self, so):
        """Một ngăn hộp thư: phiếu ở gốc và ở hai thư mục trợ lý, hai phiếu một giờ sửa (thứ tự khi trùng giờ phải như cũ), phiếu có và
        không có Kết quả, cộng các thứ không phải phiếu: tệp .txt, thư mục tên .md, thư mục cháu (cách cũ không xuống tới)."""
        d = os.path.join(self.tam, 'viec-xong')
        now = time.time()
        for i in range(so):
            thu = (d, os.path.join(d, 'claude-1'), os.path.join(d, 'claude-2'))[i % 3]
            os.makedirs(thu, exist_ok=True)
            p = os.path.join(thu, 'phieu-%04d.md' % i)
            with open(p, 'w', encoding='utf-8') as f:
                f.write('---\ngiao-thuc: 1\nid: %d\n---\nPhiếu mẫu %d: rà hợp đồng mua bán mẫu.\n%s'
                        % (i, i, '## Kết quả\nĐã rà %d dòng sổ mẫu.\n' % i if i % 2 else ''))
            t = now - (i // 2) * 60
            os.utime(p, (t, t))
        with open(os.path.join(d, 'ghi-chu.txt'), 'w', encoding='utf-8') as f:
            f.write('không phải phiếu')
        os.makedirs(os.path.join(d, 'claude-1', 'thu-muc.md'))
        os.makedirs(os.path.join(d, 'claude-2', 'chau'))
        with open(os.path.join(d, 'claude-2', 'chau', 'sau.md'), 'w', encoding='utf-8') as f:
            f.write('---\nid: chau\n---\nPhiếu ở thư mục cháu: không tính.\n')
        return d

    def test_viec_cung_ket_qua_nhu_cu(self):
        d = self.ngan(40)
        for n in (6, 3, 100):
            self.assertEqual(giao_dien._viec(d, 'xong', n), viec_cu(d, 'xong', n), 'n=%d' % n)
        self.assertEqual(giao_dien._viec(os.path.join(self.tam, 'khong-co'), 'cho'), (0, []))
        os.makedirs(os.path.join(self.tam, 'trong'))
        self.assertEqual(giao_dien._viec(os.path.join(self.tam, 'trong'), 'lam'), (0, []))

    def test_viec_chi_mo_phieu_se_tra(self):
        d = self.ngan(300)
        mo, that = [], open

        def dem(p, *a, **k):
            mo.append(p)
            return that(p, *a, **k)
        with mock.patch.object(giao_dien, 'open', dem, create=True):
            so, ds = giao_dien._viec(d, 'xong')
        self.assertEqual((so, len(ds)), (300, 6))
        self.assertLessEqual(len(mo), 6, 'mở %d phiếu để trả 6' % len(mo))

    def test_viec_phieu_mat_giua_chung_thi_lay_phieu_ke(self):
        """Phiếu bị chuyển ngăn sau lúc liệt kê, trước lúc đọc: như cũ, không tính và không hiện; danh sách lấy phiếu kế tiếp."""
        d = self.ngan(20)
        mat = os.path.join(d, 'phieu-0000.md')
        that = open

        def mo(p, *a, **k):
            if os.path.normcase(p) == os.path.normcase(mat):
                raise FileNotFoundError(2, 'đã chuyển ngăn', p)
            return that(p, *a, **k)
        with mock.patch.object(giao_dien, 'open', mo, create=True):
            so, ds = giao_dien._viec(d, 'xong')
        os.remove(mat)
        self.assertEqual((so, ds), viec_cu(d, 'xong'))

    def drive_va_so(self):
        """Bảng Drive 300 file của 10 khách, kệ đã duyệt, tên lạ (số, danh sách); 8 hồ sơ mỗi hồ sơ gắn 20 file của một khách."""
        now = 1764633600
        tep = [{'ma': 'B24NhanhTep%04d' % i, 'ten': 'HD_KhachMau%02d_Phu-luc-%03d_2026-11-%02d.docx' % (i // 30, i % 30, i % 28 + 1),
                'ngan': ('lam', 'cho', 'xong')[i % 3], 'tu': now - (i // 2) * 300} for i in range(300)]
        tep += [{'ma': 'B24NhanhLa%04d' % i, 'ten': ten, 'ngan': 'lam', 'tu': now} for i, ten in enumerate((5, ['la'], None, 'Bản sao của HD_KhachMau03_moi.docx'))]
        tep.append({'ma': 'B24NhanhDai0001', 'ten': 'HD_KhachMau05_' + 'x' * 400 + '.docx', 'ngan': 'cho', 'tu': now + 100})    # tên dài: không nhớ
        ke = [{'ma': 'B24NhanhKe%04d' % i, 'ten': 'KhachMau%02d_ban-duyet-%d.pdf' % (i % 10, i), 'nhom': 'Hợp đồng', 'tu': now + i} for i in range(12)]
        drive = {'tep': tep, 'ke': ke, 'nhac': []}
        ho = {}
        for h in range(8):
            ho['HS-%04d' % (h + 1)] = {'ten': 'Hồ sơ khách %02d' % h, 'kieu': 'duyet' if h % 2 else 'viec', 'mo': now - 86400,
                                       'tep': [{'ma': t['ma'], 'ten': t['ten'], 'o': t['ngan']} for t in tep[h * 30:h * 30 + 20]],
                                       'bo': [tep[h * 30 + 29]['ma']] if h == 2 else [], 'doi': [[now - 86400, 'Bạn mở hồ sơ.']]}
        ho['HS-0009'] = {'ten': 'Hồ sơ không có file', 'kieu': 'duyet', 'mo': now, 'tep': [], 'bo': [], 'doi': [[now, 'Bạn mở hồ sơ.']]}
        nha = os.path.join(self.tam, 'nha')
        os.makedirs(os.path.join(nha, ho_so.HOP_THU))
        with open(os.path.join(nha, ho_so.HOP_THU, ho_so.TEN_SO), 'w', encoding='utf-8') as f:
            json.dump({'v': 1, 'ke': 9, 'ho': ho}, f, ensure_ascii=False)
        return nha, drive

    def test_goi_y_cung_ket_qua_nhu_cu(self):
        nha, drive = self.drive_va_so()
        kq = ho_so.xem(nha, drive, 1764633600)
        so, bang = ho_so._doc(nha), ho_so._bang(drive)
        da_gan = {e['ma'] for h in so['ho'].values() for e in h['tep']}
        goi = {x['ma']: x['goi'] for x in kq['ho']}
        self.assertEqual(goi, {ma: goi_y_cu(h, bang, da_gan) for ma, h in so['ho'].items()})
        self.assertGreaterEqual(sum(1 for g in goi.values() if g), 6, 'mẫu phải có gợi ý thật để so')
        self.assertTrue(any(g and g['o'] == 'ke' for g in goi.values()), 'mẫu phải có gợi ý từ kệ đã duyệt')
        self.assertIn('B24NhanhDai0001', [g and g['ma'] for g in goi.values()], 'mẫu phải có gợi ý tên dài')

    def test_trang_thai_doc_ban_nay_mot_lan(self):
        """ban-nay.json tới 500 KB: một lượt trả lời đọc nó một lần, giá trị như khi mỗi phần tự đọc lại."""
        K.ban_viec_thu(self, bo='du-man', trang=False)
        bn = giao_dien.doc_ban_nay(giao_dien.S['thu_muc'])
        self.assertTrue(bn and isinstance(bn.get('drive'), dict), 'bộ đủ màn phải có ban-nay.json với phần drive')
        lan, that = [], giao_dien.doc_ban_nay

        def dem(*a, **k):
            lan.append(1)
            return that(*a, **k)
        with mock.patch.object(giao_dien, 'doc_ban_nay', dem):
            t = giao_dien.trang_thai()
        self.assertEqual(len(lan), 1)
        self.assertEqual((t['giao_dien'], t['may_chu_luc']), ('moi' if giao_dien.giao_dien_moi() else '', int(bn.get('luc') or 0)))
        self.assertEqual(t['ho_so'], ho_so.xem(giao_dien.S['thu_muc'], giao_dien.drive_cua_ban(), time.time()))

    def test_tach_chu_nho_co_han(self):
        ho_so._chu.cache_clear()
        dai = 'HD_KhachMau05_' + 'x' * 400 + '.docx'
        self.assertEqual(ho_so._tu_khoa(dai), tu_khoa_cu(dai))
        self.assertEqual(ho_so._chu.cache_info().currsize, 0, 'tên dài bất thường không được nằm lại trong bộ nhớ')
        self.assertEqual(ho_so._tu_khoa(['la']), tu_khoa_cu(['la']))
        self.assertEqual(ho_so._chu.cache_info().currsize, 1)

    def test_goi_y_xep_bang_drive_mot_lan(self):
        nha, drive = self.drive_va_so()
        lan, that = [], sorted

        def dem(*a, **k):
            lan.append(1)
            return that(*a, **k)
        with mock.patch.object(ho_so, 'sorted', dem, create=True):
            ho_so.xem(nha, drive, 1764633600)
        self.assertLessEqual(len(lan), 1, 'bảng Drive xếp %d lần cho 9 hồ sơ' % len(lan))
