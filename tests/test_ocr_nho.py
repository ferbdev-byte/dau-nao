# -*- coding: utf-8 -*-
"""Chữ OCR nhớ ở hai ngăn (thienkhu/ocr.py): ngăn chung (thư mục nhớ, đi theo bản sao lưu) và ngăn kín (tệp SQLite cạnh sổ mục lục, không nơi nào chép).

Đúng hợp đồng contracts/ocr-nho.md của B7. Thợ OCR giả trả chữ suy ra từ nội dung tệp (đảo ngược rồi viết hoa), nên chữ đánh dấu không có trong
chính tệp gốc. Thư mục nhớ và tệp ngăn kín nằm trong thư mục tạm riêng của từng bài; KIN giả coi tệp có tên bắt đầu bằng "kin-" là kín.
Tên chỉ có sau bản sửa (ocr.NHO_KIN, ocr.KIN, ocr.xep, ocr.co_muc...) chỉ dùng bên trong bài, để bộ chạy vẫn nhập được tệp này trên bản chưa sửa.
Chạy riêng: python van-phong/test_server.py test_ocr_nho"""
import glob
import importlib.util
import sqlite3

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)


class OcrHaiNgan(unittest.TestCase):
    """Đọc OCR với hai ngăn nhớ: chữ của tài liệu kín chỉ nằm ở bộ nhớ và ngăn kín, không bao giờ ở ngăn chung."""

    def setUp(self):
        from thienkhu import ocr
        self.ocr = ocr
        ten = ('co', 'THO', 'NHO', 'NHO_KIN', 'KIN', 'CHO_KIN')
        cu = {t: getattr(ocr, t) for t in ten if hasattr(ocr, t)}

        def tra():
            for t in ten:
                if t in cu:
                    setattr(ocr, t, cu[t])
                elif hasattr(ocr, t):
                    delattr(ocr, t)
            ocr._nho.clear()
            ocr.dung()
        self.addCleanup(tra)
        ocr.dung()                                  # thợ của bài khác (nếu còn) không được trả lời thay thợ giả của bài này
        ocr._nho.clear()
        self.d = tempfile.mkdtemp(dir=TMP)
        self.nho = os.path.join(self.d, 'ocr-nho')
        self.kin = os.path.join(self.d, 'Nhat-ky', 'muc-luc.db-ocr')
        os.makedirs(os.path.dirname(self.kin))
        self.dem = os.path.join(self.d, 'dem-ocr.txt')
        tho = os.path.join(self.d, 'tho_b7.py')
        viet(tho, 'import sys, json\n'
                  'for d in sys.stdin:\n'
                  '    y = json.loads(d)\n'
                  '    with open(%r, "a") as f:\n'
                  '        f.write("x")\n'
                  '    with open(y["p"], "rb") as f:\n'
                  '        b = f.read().decode("utf-8", "replace")\n'
                  '    print(json.dumps({"chu": "" if b.startswith("RONG") else "B7OCR " + b[::-1].upper()}), flush=True)\n' % self.dem)
        ocr.co, ocr.THO, ocr.NHO = (lambda: True), tho, self.nho
        ocr.NHO_KIN = self.kin
        ocr.KIN = lambda p: os.path.basename(p).startswith('kin-')

    # --- phần dựng dùng chung ---

    def lan(self):
        """Số lần thợ giả đã được gọi."""
        try:
            with open(self.dem) as f:
                return len(f.read())
        except FileNotFoundError:
            return 0

    def anh(self, ten, noi_dung):
        p = os.path.join(self.d, 'kho', ten)
        viet(p, noi_dung)
        return p

    @staticmethod
    def dau(noi_dung):
        """Chữ thợ giả trả cho một nội dung."""
        return 'B7OCR ' + noi_dung[::-1].upper()

    def khoa(self, p, trang=3):
        return self.ocr._khoa_nho(p, trang)

    def chung(self):
        """{đường dẫn tính từ NHO, viết bằng '/': nội dung} của mọi tệp trong ngăn chung."""
        kq = {}
        for g, _, ds in os.walk(self.nho):
            for t in ds:
                p = os.path.join(g, t)
                with open(p, 'rb') as f:
                    kq[os.path.relpath(p, self.nho).replace(os.sep, '/')] = f.read()
        return kq

    def khong_o_chung(self, chu):
        co = [r for r, b in self.chung().items() if chu.encode('utf-8') in b]
        self.assertEqual(co, [], 'chữ của tài liệu kín nằm ở ngăn chung: ' + ', '.join(co))

    def kin_doc(self, k, p=None):
        """(chữ, số trang) của khoá k trong ngăn kín, đọc thẳng bằng SQLite; None khi chưa có. Không tạo tệp."""
        p = p or self.kin
        if not os.path.isfile(p):
            return None
        c = sqlite3.connect(p)
        try:
            r = c.execute('SELECT chu, da FROM nho WHERE khoa = ?', (k,)).fetchone()
        finally:
            c.close()
        return tuple(r) if r else None

    def dat_kin(self, k, chu, da=3):
        c = sqlite3.connect(self.kin)
        try:
            with c:
                c.execute('CREATE TABLE IF NOT EXISTS nho(khoa TEXT PRIMARY KEY, chu TEXT NOT NULL, da INTEGER NOT NULL)')
                c.execute('INSERT OR REPLACE INTO nho(khoa, chu, da) VALUES (?, ?, ?)', (k, chu, da))
        finally:
            c.close()

    def dat_chung(self, k, chu, da=3):
        """Tệp nhớ ở ngăn chung, đúng cách ghi của bản gốc."""
        viet(os.path.join(self.nho, k[:2], k + '.json'), json.dumps({'chu': chu, 'da': da}, ensure_ascii=False))

    # --- bài ---

    def test_mac_dinh_none_va_kin_none_thi_nhu_ban_goc(self):
        ocr = self.ocr
        spec = importlib.util.spec_from_file_location('ocr_b7_ban_moi', ocr.__file__)     # bản nạp mới: giá trị mặc định của hợp đồng
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        self.assertIsNone(m.NHO_KIN)
        self.assertIsNone(m.KIN)
        ocr.KIN = None                                                         # máy chủ chưa đặt KIN: mọi tệp là thường, như hôm nay
        p = self.anh('kin-nhung-khong-co-kin.png', 'kin none nhu ban goc')
        chu = self.dau('kin none nhu ban goc')
        self.assertEqual(ocr.doc_kem(p), (chu, 3))
        k = self.khoa(p)
        self.assertEqual({r: json.loads(b.decode('utf-8')) for r, b in self.chung().items()}, {k[:2] + '/' + k + '.json': {'chu': chu, 'da': 3}})
        self.assertFalse(os.path.exists(self.kin))
        ocr._nho.clear()
        self.assertEqual(ocr.doc(p), chu)
        self.assertEqual(self.lan(), 1)

    def test_bat_bien_1_tai_lieu_kin_khong_de_chu_o_ngan_chung(self):
        ocr = self.ocr
        p = self.anh('kin-hop-dong.png', 'hop dong kin b7')
        chu = self.dau('hop dong kin b7')
        self.assertEqual(ocr.doc_kem(p), (chu, 3))
        self.assertEqual(ocr.doc_kem(p, ocr.TRANG_PDF), (chu, ocr.TRANG_PDF))
        self.assertEqual(self.chung(), {})
        self.assertEqual(self.kin_doc(self.khoa(p)), (chu, 3))
        self.assertEqual(self.kin_doc(self.khoa(p, ocr.TRANG_PDF)), (chu, ocr.TRANG_PDF))
        ocr._nho.clear()                                                       # như máy chủ khởi động lại: lấy ở ngăn kín, không OCR lại
        self.assertEqual(ocr.doc_kem(p), (chu, 3))
        self.assertEqual(self.lan(), 2)
        self.assertEqual(self.chung(), {})

    def test_bat_bien_3_nho_none_khong_tao_tep_nao(self):
        ocr = self.ocr
        ocr.NHO = None
        pk, pt = self.anh('kin-x.png', 'nho none kin'), self.anh('thuong-x.png', 'nho none thuong')
        self.assertEqual([ocr.doc(pk), ocr.doc(pt), ocr.doc(pk)], [self.dau('nho none kin'), self.dau('nho none thuong'), self.dau('nho none kin')])
        self.assertEqual(self.lan(), 2)
        self.assertEqual(sorted(os.listdir(self.d)), sorted(['kho', 'Nhat-ky', 'tho_b7.py', 'dem-ocr.txt']))
        self.assertEqual(os.listdir(os.path.dirname(self.kin)), [])
        ocr.NHO = self.nho                                 # đặt lại NHO: chữ kín đang ở bộ nhớ được bảo đảm nằm ở ngăn kín, không ra ngăn chung
        self.assertEqual(ocr.doc(pk), self.dau('nho none kin'))
        self.assertEqual(self.lan(), 2)
        self.assertEqual(self.kin_doc(self.khoa(pk)), (self.dau('nho none kin'), 3))
        self.assertEqual(self.chung(), {})

    def test_bat_bien_4_chua_co_chu_kin_thi_khong_co_tep_ngan_kin(self):
        ocr = self.ocr
        a, b = self.anh('thuong-a.png', 'chi thuong a'), self.anh('thuong-b.png', 'chi thuong b')
        ocr.doc(a)
        ocr.doc(b)
        ocr._nho.clear()
        ocr.doc(a)
        ocr.doc_kem(b, ocr.TRANG_PDF)
        self.assertEqual(os.listdir(os.path.dirname(self.kin)), [])           # chỉ có tài liệu thường: không có tệp ngăn kín, kể cả tệp phụ
        self.assertEqual(len(self.chung()), 3)
        k = self.anh('kin-c.png', 'kin dau tien')
        self.assertEqual(ocr.doc(k), self.dau('kin dau tien'))
        self.assertTrue(os.path.isfile(self.kin))                             # chữ kín đầu tiên: tệp được tạo
        self.assertEqual(self.kin_doc(self.khoa(k)), (self.dau('kin dau tien'), 3))

    def test_bat_bien_5_tep_kin_hong_thi_doi_ten_khong_xoa(self):
        ocr = self.ocr
        rac1 = b'khong phai sqlite b7 mot ' + os.urandom(16).hex().encode()
        rac2 = b'khong phai sqlite b7 hai ' + os.urandom(16).hex().encode()
        with open(self.kin, 'wb') as f:
            f.write(rac1)
        with open(self.kin + '-journal', 'wb') as f:
            f.write(b'tep journal rac b7')
        p1 = self.anh('kin-hong-1.png', 'kin hong mot')
        self.assertEqual(ocr.doc(p1), self.dau('kin hong mot'))
        self.assertEqual(self.kin_doc(self.khoa(p1)), (self.dau('kin hong mot'), 3))   # tệp kín mới đọc được
        with open(self.kin, 'wb') as f:                                       # hỏng lần nữa, cùng giây: tên -hong- không được đè lên tệp trước
            f.write(rac2)
        p2 = self.anh('kin-hong-2.png', 'kin hong hai')
        self.assertEqual(ocr.doc(p2), self.dau('kin hong hai'))
        hong = sorted(glob.glob(glob.escape(self.kin) + '-hong-*'))
        noi_dung = []
        for p in hong:
            self.assertRegex(p[len(self.kin):], r'^-hong-\d{8}-\d{6}')
            with open(p, 'rb') as f:
                noi_dung.append(f.read())
        self.assertIn(rac1, noi_dung)                                         # không xoá: mọi tệp hỏng còn nguyên dưới tên -hong-
        self.assertIn(rac2, noi_dung)
        self.assertIn(b'tep journal rac b7', noi_dung)
        self.assertFalse(os.path.exists(self.kin + '-journal'))
        self.assertEqual(self.kin_doc(self.khoa(p2)), (self.dau('kin hong hai'), 3))
        self.assertEqual(self.chung(), {})

    def test_kin_nem_loi_thi_coi_la_kin(self):
        ocr = self.ocr

        def hong(p):
            raise RuntimeError('phân loại hỏng')
        ocr.KIN = hong
        p = self.anh('thuong-nhung-kin-loi.png', 'kin nem loi')
        self.assertEqual(ocr.doc_kem(p), (self.dau('kin nem loi'), 3))
        self.assertEqual(self.chung(), {})
        self.assertEqual(self.kin_doc(self.khoa(p)), (self.dau('kin nem loi'), 3))

    def test_thu_tu_tim_bo_nho_roi_ngan_kin_roi_ngan_chung(self):
        ocr = self.ocr
        p = self.anh('thuong-thu-tu.png', 'thu tu tim')
        k = self.khoa(p)
        self.dat_kin(k, 'TU NGAN KIN', 3)
        self.dat_chung(k, 'TU NGAN CHUNG', 3)
        self.assertEqual(ocr.doc_kem(p), ('TU NGAN KIN', 3))                  # ngăn kín trước ngăn chung
        ocr._nho[k] = ('TU BO NHO', 3)
        self.assertEqual(ocr.doc_kem(p), ('TU BO NHO', 3))                    # bộ nhớ trước hết
        ocr._nho.clear()
        os.remove(self.kin)
        self.assertEqual(ocr.doc_kem(p), ('TU NGAN CHUNG', 3))                # không có tệp kín: ngăn chung
        self.assertEqual(self.lan(), 0)
        self.assertEqual(list(self.chung()), [k[:2] + '/' + k + '.json'])     # tài liệu thường: không xoá, không ghi gì ở ngăn chung

    def test_doc_tai_lieu_kin_khi_chu_dang_o_chung_thi_chuyen_sang_kin(self):
        ocr = self.ocr
        p = self.anh('kin-chu-cu.png', 'chuyen sang kin')
        k = self.khoa(p)
        self.dat_chung(k, 'CHU CU O CHUNG', 3)                                # tệp nhớ ghi theo bản gốc
        viet(os.path.join(self.nho, k[:2], k + '.json.tam'), '{"chu": "CHU CU O CHUNG"')   # tệp ghi dở của cùng khoá
        self.assertEqual(ocr.doc_kem(p), ('CHU CU O CHUNG', 3))
        self.assertEqual(self.lan(), 0)
        self.assertEqual(self.kin_doc(k), ('CHU CU O CHUNG', 3))
        self.assertEqual(self.chung(), {})

    def test_cung_noi_dung_o_hai_loai_cho_doc_theo_ca_hai_thu_tu(self):
        ocr = self.ocr
        t1, k1 = self.anh('thuong-1.png', 'cung noi dung mot'), self.anh('kin-1.png', 'cung noi dung mot')
        chu1 = self.dau('cung noi dung mot')
        self.assertEqual(ocr.doc(t1), chu1)
        self.assertIn(chu1.encode('utf-8'), b''.join(self.chung().values()))  # tài liệu thường đọc trước: ở ngăn chung như hôm nay
        self.assertEqual(ocr.doc(k1), chu1)                                   # rồi tài liệu kín cùng nội dung (bộ nhớ đang có): mức chặt hơn thắng
        self.khong_o_chung(chu1)
        self.assertEqual(self.kin_doc(self.khoa(k1)), (chu1, 3))
        self.assertEqual(ocr.doc(t1), chu1)
        ocr._nho.clear()
        self.assertEqual(ocr.doc(t1), chu1)                                   # đọc lại tài liệu thường: dùng ngăn kín, không ghi lại ngăn chung
        self.khong_o_chung(chu1)
        t2, k2 = self.anh('thuong-2.png', 'cung noi dung hai'), self.anh('kin-2.png', 'cung noi dung hai')
        chu2 = self.dau('cung noi dung hai')
        self.assertEqual([ocr.doc(k2), ocr.doc(t2)], [chu2, chu2])           # kín trước, thường sau
        ocr._nho.clear()
        self.assertEqual(ocr.doc(t2), chu2)
        self.khong_o_chung(chu2)
        self.assertEqual(self.lan(), 2)

    def test_doc_tai_lieu_thuong_khi_chu_dang_o_kin_thi_dung_khong_ghi(self):
        ocr = self.ocr
        p = self.anh('thuong-o-kin.png', 'thuong o kin')
        k = self.khoa(p)
        self.dat_kin(k, 'CHU O KIN', 3)
        with open(self.kin, 'rb') as f:
            truoc = f.read()
        self.assertEqual(ocr.doc_kem(p), ('CHU O KIN', 3))
        ocr._nho.clear()
        self.assertEqual(ocr.doc_kem(p), ('CHU O KIN', 3))
        self.assertEqual(self.lan(), 0)
        self.assertEqual(self.chung(), {})
        with open(self.kin, 'rb') as f:
            self.assertEqual(f.read(), truoc)

    def test_nho_kin_none_thi_chu_kin_chi_o_bo_nho(self):
        ocr = self.ocr
        ocr.NHO_KIN = None
        p = self.anh('kin-chi-bo-nho.png', 'chi bo nho')
        q = self.anh('kin-cu-o-chung.png', 'cu o chung')
        kq = self.khoa(q)
        self.dat_chung(kq, 'CU O CHUNG', 3)
        self.assertEqual(ocr.doc(p), self.dau('chi bo nho'))
        self.assertEqual(ocr.doc(q), 'CU O CHUNG')
        self.assertEqual(list(self.chung()), [kq[:2] + '/' + kq + '.json'])   # chữ mới không ra ngăn chung; tệp cũ để nguyên cho bước xếp
        self.assertEqual(os.listdir(os.path.dirname(self.kin)), [])
        ocr._nho.clear()
        self.assertEqual(ocr.doc(p), self.dau('chi bo nho'))                  # không có chỗ kín trên đĩa: khởi động lại thì OCR lại
        self.assertEqual(self.lan(), 2)
        self.khong_o_chung(self.dau('chi bo nho'))

    def test_ngan_kin_dang_khoa_luc_doc_thi_coi_nhu_chua_nho(self):
        ocr = self.ocr
        ocr.CHO_KIN = 0.2                                                     # không chờ lâu ở bài này
        p = self.anh('kin-dang-khoa.png', 'dang bi khoa')
        k = self.khoa(p)
        self.dat_kin(k, 'CHU TRONG KIN', 3)
        c = sqlite3.connect(self.kin, timeout=0, isolation_level=None)       # tiến trình khác đang giữ khoá ghi độc quyền
        self.addCleanup(c.close)
        c.execute('BEGIN EXCLUSIVE')
        try:
            self.assertEqual(ocr.doc_kem(p), (self.dau('dang bi khoa'), 3))   # không đọc được: như chưa nhớ, hỏi thợ
        finally:
            c.execute('ROLLBACK')
        self.assertEqual(self.lan(), 1)
        self.assertEqual(self.chung(), {})                                    # ghi kín không được: chỉ giữ ở bộ nhớ, không ghi ngăn chung
        self.assertEqual(glob.glob(glob.escape(self.kin) + '-hong-*'), [])    # đang khoá không phải hỏng: không đổi tên
        self.assertEqual(self.kin_doc(k), ('CHU TRONG KIN', 3))

    def test_cung_gia_tri_va_so_lan_goi_tho_nhu_ban_goc(self):
        ocr = self.ocr
        a = self.anh('thuong-fr018.png', 'fr018 a')
        b = self.anh('kin-fr018-b.png', 'fr018 b')
        c = self.anh('kin-fr018-c.png', 'fr018 a')                            # cùng nội dung với a
        ca, cb = self.dau('fr018 a'), self.dau('fr018 b')
        mong = [(ca, 3), (cb, 3), (ca, 3), (ca, ocr.TRANG_PDF)]
        self.assertEqual([ocr.doc_kem(a), ocr.doc_kem(b), ocr.doc_kem(c), ocr.doc_kem(a, ocr.TRANG_PDF)], mong)
        self.assertEqual([ocr.doc(a), ocr.doc(b), ocr.doc(c)], [ca, cb, ca])
        self.assertEqual(self.lan(), 3)                                       # bản gốc cũng gọi thợ đúng 3 lần: a, b, a nhiều trang
        ocr._nho.clear()
        self.assertEqual([ocr.doc_kem(a), ocr.doc_kem(b), ocr.doc_kem(c), ocr.doc_kem(a, ocr.TRANG_PDF)], mong)
        self.assertEqual(self.lan(), 3)
        ka = self.khoa(a, ocr.TRANG_PDF)
        self.assertEqual(list(self.chung()), [ka[:2] + '/' + ka + '.json'])   # chỉ a nhiều trang (không tài liệu kín nào có) ở ngăn chung
        self.assertEqual(self.kin_doc(self.khoa(c)), (ca, 3))
        self.assertEqual(self.kin_doc(self.khoa(b)), (cb, 3))

    def test_chu_rong_cua_tai_lieu_kin(self):
        ocr = self.ocr
        p = self.anh('kin-rong.png', 'RONG khong co chu')
        self.assertEqual(ocr.doc_kem(p), ('', 3))
        self.assertEqual(self.chung(), {})
        self.assertEqual(self.kin_doc(self.khoa(p)), ('', 3))
        ocr._nho.clear()
        self.assertEqual(ocr.doc_kem(p), ('', 3))                             # chữ rỗng cũng được nhớ: không OCR lại
        self.assertEqual(self.lan(), 1)

    def test_ghi_ngan_kin_loi_luc_doc_thi_chi_o_bo_nho(self):
        ocr = self.ocr
        chan = os.path.join(self.d, 'khong-phai-thu-muc')
        viet(chan, 'x')
        ocr.NHO_KIN = os.path.join(chan, 'muc-luc.db-ocr')                    # thư mục cha là một tệp: không tạo được ngăn kín
        p = self.anh('kin-ghi-loi.png', 'ghi kin loi')
        self.assertEqual(ocr.doc_kem(p), (self.dau('ghi kin loi'), 3))
        self.assertEqual(self.chung(), {})
        ocr._nho.clear()
        self.assertEqual(ocr.doc(p), self.dau('ghi kin loi'))
        self.assertEqual(self.lan(), 2)
        self.assertEqual(self.chung(), {})
        with open(chan) as f:
            self.assertEqual(f.read(), 'x')
