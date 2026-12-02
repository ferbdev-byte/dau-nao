# -*- coding: utf-8 -*-
"""Chữ OCR nhớ ở hai ngăn (thienkhu/ocr.py): ngăn chung (thư mục nhớ, đi theo bản sao lưu) và ngăn kín (tệp SQLite cạnh sổ mục lục, không nơi nào chép).

Đúng hợp đồng contracts/ocr-nho.md của B7. Thợ OCR giả trả chữ suy ra từ nội dung tệp (đảo ngược rồi viết hoa), nên chữ đánh dấu không có trong
chính tệp gốc. Thư mục nhớ và tệp ngăn kín nằm trong thư mục tạm riêng của từng bài; KIN giả coi tệp có tên bắt đầu bằng "kin-" là kín.
Lớp OcrHaiNgan: đọc và nhớ (T013). Lớp OcrXepNganChung: bước xếp ngăn chung trước lượt chép, co_muc() và xep(giu_chung, noi_la) (T019).
Tên chỉ có sau bản sửa (ocr.NHO_KIN, ocr.KIN, ocr.xep, ocr.co_muc...) chỉ dùng bên trong bài, để bộ chạy vẫn nhập được tệp này trên bản chưa sửa.
Chạy riêng: python van-phong/test_server.py test_ocr_nho"""
import glob
import importlib.util
import sqlite3
import stat
import traceback

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)


class _NganTam:
    """Phần dựng chung (không phải lớp kiểm thử): thợ OCR giả, ngăn chung và ngăn kín trong thư mục tạm riêng của từng bài; trả ocr như cũ khi xong."""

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

    @staticmethod
    def tep_trong(goc):
        """{đường dẫn tính từ goc, viết bằng '/': nội dung} của mọi tệp dưới goc."""
        kq = {}
        for g, _, ds in os.walk(goc):
            for t in ds:
                p = os.path.join(g, t)
                with open(p, 'rb') as f:
                    kq[os.path.relpath(p, goc).replace(os.sep, '/')] = f.read()
        return kq

    def chung(self):
        """{đường dẫn tính từ NHO, viết bằng '/': nội dung} của mọi tệp trong ngăn chung."""
        return self.tep_trong(self.nho)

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

    def sqlite_loi_ghi(self, loi, ma):
        """Cho mọi lệnh INSERT của ocr.py vào ngăn kín ném sqlite3.OperationalError(loi) mang mã ma (None: không mã), như SQLite thật báo đầy đĩa,
        lỗi ghi đĩa... Trả về hàm gỡ."""
        ocr = self.ocr

        class KetNoi(sqlite3.Connection):
            def execute(self, sql, *a):
                if sql.lstrip().upper().startswith('INSERT'):
                    e = sqlite3.OperationalError(loi)
                    if ma is not None:
                        e.sqlite_errorcode = ma
                    raise e
                return super().execute(sql, *a)

        class Sqlite:
            def __getattr__(self, ten):
                return getattr(sqlite3, ten)

            @staticmethod
            def connect(*a, **k):
                return sqlite3.connect(*a, factory=KetNoi, **k)
        ocr.sqlite3 = Sqlite()
        self.addCleanup(setattr, ocr, 'sqlite3', sqlite3)
        return lambda: setattr(ocr, 'sqlite3', sqlite3)

    def loi_khac(self):
        """Các lỗi của ngăn kín không phải tệp hỏng (review vòng 1, NS-1): [(tên ca, hàm dựng lỗi, trả về hàm gỡ)]."""
        def tra_quyen():
            if os.path.exists(self.kin):
                os.chmod(self.kin, stat.S_IREAD | stat.S_IWRITE)

        def chi_doc():
            os.chmod(self.kin, stat.S_IREAD)
            self.addCleanup(tra_quyen)
            return tra_quyen
        return [('tệp chỉ đọc (SQLITE_READONLY thật)', chi_doc),
                ('đầy đĩa (SQLITE_FULL)', lambda: self.sqlite_loi_ghi('database or disk is full', 13)),
                ('lỗi ghi đĩa (SQLITE_IOERR_WRITE)', lambda: self.sqlite_loi_ghi('disk I/O error', 778)),
                ('không mở được (SQLITE_CANTOPEN)', lambda: self.sqlite_loi_ghi('unable to open database file', 14)),
                ('lỗi không có mã', lambda: self.sqlite_loi_ghi('disk I/O error', None))]

    def hong(self):
        return glob.glob(glob.escape(self.kin) + '-hong-*')

    # Nội dung lạ của một tệp nhớ đúng tên (contracts/ocr-nho.md mục xep, NS-2): không đọc ra được một mục ghi được vào ngăn kín.
    NOI_DUNG_LA = {'số trang vô cực': '{"chu": "X", "da": 1e999}',
                   'số trang quá lớn cho SQLite': '{"chu": "X", "da": 99999999999999999999999999}',
                   'chữ có nửa cặp thay thế': '{"chu": "A\\ud800B", "da": 3}',
                   'số trang NaN': '{"chu": "X", "da": NaN}',
                   'JSON là danh sách': '[1, 2]',
                   'tệp rỗng': '',
                   'số trang là chữ': '{"chu": "X", "da": "ba"}',
                   'thiếu chu': '{"da": 3}',
                   'thiếu da': '{"chu": "X"}'}


class OcrHaiNgan(_NganTam, unittest.TestCase):
    """Đọc OCR với hai ngăn nhớ: chữ của tài liệu kín chỉ nằm ở bộ nhớ và ngăn kín, không bao giờ ở ngăn chung."""

    def test_mac_dinh_none_va_kin_none_thi_nhu_ban_goc(self):
        ocr = self.ocr
        spec = importlib.util.spec_from_file_location('thienkhu.ocr_b7_ban_moi', ocr.__file__)     # bản nạp mới (trong gói, để nạp tương đối được)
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

    def test_ngan_kin_loi_khong_phai_hong_thi_khong_doi_ten_va_chu_kin_khong_ra_ngan_chung(self):
        ocr = self.ocr                                                        # review vòng 1, NS-1 (research R3)
        p0 = self.anh('kin-da-co.png', 'kin da co')
        k0 = self.khoa(p0)
        self.dat_kin(k0, 'CHU KIN DA CO', 3)
        with open(self.kin, 'rb') as f:
            goc = f.read()
        for i, (ca, dung) in enumerate(self.loi_khac()):
            p = self.anh('kin-loi-khac-%d.png' % i, 'loi khac %d' % i)
            chu = self.dau('loi khac %d' % i)
            go = dung()
            try:
                self.assertEqual(ocr.doc_kem(p), (chu, 3), ca)               # không ghi kín được: vẫn trả chữ, chỉ giữ ở bộ nhớ
            finally:
                go()
            self.assertEqual(self.hong(), [], ca)                            # không phải tệp hỏng: không đổi tên
            self.khong_o_chung(chu)                                          # chữ của tài liệu kín tuyệt đối không ra ngăn chung
            self.assertEqual(self.chung(), {}, ca)
            self.assertIsNone(self.kin_doc(self.khoa(p)), ca)
            self.assertEqual(self.kin_doc(k0), ('CHU KIN DA CO', 3), ca)    # chữ kín đã nhớ vẫn dùng được
            with open(self.kin, 'rb') as f:
                self.assertEqual(f.read(), goc, ca)
        self.assertEqual(ocr.doc_kem(p0), ('CHU KIN DA CO', 3))
        self.assertEqual(self.lan(), len(self.loi_khac()))

    def test_dau_tep_dung_ma_than_hong_thi_van_la_tep_hong(self):
        ocr = self.ocr                                                        # SQLite tự báo SQLITE_NOTADB: vẫn đổi tên như tệp hỏng
        rac = b'SQLite format 3\x00' + b'\xff' * 300
        with open(self.kin, 'wb') as f:
            f.write(rac)
        p = self.anh('kin-than-hong.png', 'than hong')
        self.assertEqual(ocr.doc(p), self.dau('than hong'))
        hong = self.hong()
        self.assertEqual(len(hong), 1)
        with open(hong[0], 'rb') as f:
            self.assertEqual(f.read(), rac)
        self.assertEqual(self.kin_doc(self.khoa(p)), (self.dau('than hong'), 3))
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
        viet(os.path.join(self.nho, k[:2], k + '.json.4242.7.dang-ghi.tmp'), '{"chu": "CHU CU O CHUNG"')   # tệp ghi dở của cùng khoá (tạm cạnh đích)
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

    def test_tep_chung_dung_ten_noi_dung_la_thi_doc_kem_coi_nhu_chua_nho(self):
        ocr = self.ocr                                                        # T043: contracts/ocr-nho.md mục xep (NS-2), lúc đọc coi như chưa nhớ
        da_doc = []
        for i, (ca, nd) in enumerate(self.NOI_DUNG_LA.items()):
            for loai in ('thuong', 'kin'):
                noi = 'noi dung la %d %s' % (i, loai)
                p = self.anh('%s-tep-chung-la-%d.png' % (loai, i), noi)
                k = self.khoa(p)
                viet(os.path.join(self.nho, k[:2], k + '.json'), nd)
                truoc = self.lan()
                try:
                    kq = ocr.doc_kem(p)
                except Exception as e:
                    self.fail('%s, %s: doc_kem ném %s: %s' % (ca, loai, type(e).__name__, e))
                self.assertEqual(kq, (self.dau(noi), 3), (ca, loai))         # coi như chưa nhớ: hỏi thợ, trả chữ thợ đọc, không trả chữ trong tệp lạ
                self.assertEqual(self.lan(), truoc + 1, (ca, loai))
                tep = self.chung().get(k[:2] + '/' + k + '.json')
                if loai == 'thuong':
                    self.assertEqual(json.loads(tep.decode('utf-8')), {'chu': self.dau(noi), 'da': 3}, ca)   # tài liệu thường: nhớ lại ở ngăn chung
                else:
                    self.assertIsNone(tep, ca)                                # tài liệu kín: chữ ở ngăn kín, tệp chung lạ được gỡ
                    self.assertEqual(self.kin_doc(k), (self.dau(noi), 3), ca)
                    self.khong_o_chung(self.dau(noi))
                da_doc.append((p, self.dau(noi)))
        ocr._nho.clear()                                                      # như khởi động lại: chữ vừa nhớ dùng được, không OCR lại
        truoc = self.lan()
        self.assertEqual([ocr.doc_kem(p) for p, _ in da_doc], [(chu, 3) for _, chu in da_doc])
        self.assertEqual(self.lan(), truoc)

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


class OcrXepNganChung(_NganTam, unittest.TestCase):
    """Bước xếp ngăn chung trước lượt chép: co_muc() và xep(giu_chung, noi_la=None) của contracts/ocr-nho.md, bất biến 2 và tệp lạ (CHK006, F1, C5, C6)."""

    RONG = {'giu': 0, 'chuyen': 0, 'xoa_hong': 0, 'la': [], 'da_doi': 0}

    @staticmethod
    def khoa_moi(dau=''):
        """Một khoá đúng mẫu <SHA-256>-<số trang>-<8 ký tự>, bắt đầu bằng dau nếu có."""
        return (dau + os.urandom(32).hex())[:64] + '-3-0a1b2c3d'

    def dat(self, rel, noi_dung):
        p = os.path.join(self.nho, *rel.split('/'))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f:
            f.write(noi_dung if isinstance(noi_dung, bytes) else noi_dung.encode('utf-8'))
        return p

    def dat_tep_la(self):
        """Đủ các kiểu tệp lạ của data-model.md mục 2a. Trả về {mục lạ tính từ NHO: {tệp tính từ NHO: nội dung}}; thư mục lạ là một mục."""
        ka, kb = self.khoa_moi('ab'), self.khoa_moi('12')
        tep = {'ghi-chu.txt': 'ghi chú ở gốc thư mục nhớ',
               'thu-muc-la/con/x.json': '{"chu": "chữ trong thư mục lạ"}',
               'g1/y.json': '{"chu": "thư mục 2 ký tự không phải thập lục phân"}',
               'abc/z.json': '{"chu": "thư mục 3 ký tự"}',
               'ab/ten-khac.txt': 'tên khác mẫu',
               'ab/' + ka.upper() + '.json': '{"chu": "khoá viết hoa", "da": 3}',
               'ab/' + ka + '.json.bak': '{"chu": "đuôi khác", "da": 3}',
               'ab/zz/w.json': '{"chu": "thư mục con trong thư mục 2 ký tự"}',
               'ef/' + kb + '.json': '{"chu": "khoá không khớp thư mục", "da": 3}'}
        la = {}
        for rel, nd in tep.items():
            self.dat(rel, nd)
            phan = rel.split('/')
            muc = phan[0] if len(phan) == 1 or phan[0] in ('thu-muc-la', 'g1', 'abc') else '/'.join(phan[:2])
            la.setdefault(muc, {})[rel] = nd.encode('utf-8')
        return la

    def theo_doi_mo(self):
        """Ghi lại mọi tệp ocr.py mở (che hàm open của mô-đun trong bài này)."""
        ocr, mo = self.ocr, []

        def mo_tep(p, *a, **k):
            mo.append(os.path.normcase(os.path.abspath(p)))
            return open(p, *a, **k)
        ocr.open = mo_tep
        self.addCleanup(lambda: vars(ocr).pop('open', None))
        return mo

    def test_co_muc_khi_co_tep_nho_hay_tep_la(self):
        ocr = self.ocr
        mo = self.theo_doi_mo()
        ocr.NHO = None
        self.assertFalse(ocr.co_muc())
        ocr.NHO = self.nho
        self.assertFalse(ocr.co_muc())                                       # chưa có thư mục nhớ
        os.makedirs(os.path.join(self.nho, 'ab'))
        self.assertFalse(ocr.co_muc())                                       # chỉ có thư mục 2 ký tự rỗng: không có mục nào để xếp
        for rel in ('ghi-chu.txt', 'ab/ten-khac.txt'):
            p = self.dat(rel, 'tệp lạ')
            self.assertTrue(ocr.co_muc(), rel)
            os.remove(p)
            self.assertFalse(ocr.co_muc(), rel)
        self.dat('thu-muc-la/con/x.json', 'tệp lạ')
        self.assertTrue(ocr.co_muc())
        shutil.rmtree(os.path.join(self.nho, 'thu-muc-la'))
        self.assertFalse(ocr.co_muc())
        os.makedirs(os.path.join(self.nho, 'thu-muc-la-rong'))
        self.assertTrue(ocr.co_muc())                                        # thư mục lạ, kể cả rỗng, là một mục
        os.rmdir(os.path.join(self.nho, 'thu-muc-la-rong'))
        self.assertFalse(ocr.co_muc())
        self.dat_chung(self.khoa_moi(), 'MOT TEP NHO')
        self.assertTrue(ocr.co_muc())
        self.assertEqual(mo, [])                                             # không đọc nội dung tệp nào

    def test_xep_giu_chuyen_sang_kin_va_xoa_tep_hong(self):
        ocr = self.ocr
        p = self.anh('thuong-da-nho-cu.png', 'tep nho cu')                   # một tài liệu thật để đọc lại sau khi xếp (SHA-256 bắt đầu bằng "ce")
        kc1 = self.khoa(p)
        kg, kg2, kc2, kt, kh = [self.khoa_moi('0%d' % i) for i in range(5)]   # tiền tố cố định: không khoá nào khác rơi vào thư mục CD
        kcd = self.khoa_moi('cd')
        self.dat_chung(kg, 'GIU O CHUNG')
        self.dat(kg2[:2] + '/' + kg2 + '.json.4242.7.dang-ghi.tmp', '{"chu": "GIU GHI DO"')   # tạm của ghi_an_toan cạnh đích
        self.dat_chung(kc1, 'CHUYEN MOT', 3)
        self.dat_chung(kc2, 'CHUYEN HAI', ocr.TRANG_PDF)
        self.dat(kt[:2] + '/' + kt + '.json.tam', json.dumps({'chu': 'GHI DO', 'da': 3}))   # .tam là ghi dở: xoá, kể cả khi đọc ra được
        self.dat(kh[:2] + '/' + kh + '.json', '{"chu": "JSON HONG')
        self.dat('CD/' + kcd + '.json', json.dumps({'chu': 'THU MUC CHU HOA', 'da': 3}))  # tên thư mục so không phân biệt hoa thường
        goi = []

        def giu(k):
            goi.append(k)
            return k in (kg, kg2)
        kq = ocr.xep(giu)
        self.assertEqual(kq, {'giu': 2, 'chuyen': 3, 'xoa_hong': 2, 'la': [], 'da_doi': 0})
        self.assertEqual(sorted(goi), sorted([kg, kg2, kc1, kc2, kt, kh, kcd]))   # giu_chung nhận đúng khoá
        self.assertEqual(sorted(self.chung()), sorted([kg[:2] + '/' + kg + '.json', kg2[:2] + '/' + kg2 + '.json.4242.7.dang-ghi.tmp']))   # bất biến 2
        self.assertEqual([self.kin_doc(k) for k in (kc1, kc2, kcd)], [('CHUYEN MOT', 3), ('CHUYEN HAI', ocr.TRANG_PDF), ('THU MUC CHU HOA', 3)])
        self.assertEqual([self.kin_doc(k) for k in (kg, kg2, kt, kh)], [None] * 4)
        self.assertEqual(ocr.doc_kem(p), ('CHUYEN MOT', 3))                  # chữ đã chuyển vẫn dùng được, không OCR lại, không ra lại ngăn chung
        self.assertEqual(self.lan(), 0)
        self.assertEqual(len(self.chung()), 2)

    def test_xep_khong_noi_la_thi_tep_la_de_nguyen_khong_doc(self):
        ocr = self.ocr
        la = self.dat_tep_la()
        kg = self.khoa_moi()
        self.dat_chung(kg, 'GIU')
        truoc = self.chung()
        mo = self.theo_doi_mo()
        kq = ocr.xep(lambda k: True)
        self.assertEqual(sorted(kq.pop('la')), sorted(la))
        self.assertEqual(kq, {'giu': 1, 'chuyen': 0, 'xoa_hong': 0, 'da_doi': 0})
        self.assertEqual(self.chung(), truoc)                                # không đọc, không chuyển, không xoá, không dời
        self.assertEqual(mo, [])
        self.assertEqual(os.listdir(os.path.dirname(self.kin)), [])         # không có gì để chuyển: không tạo ngăn kín

    def test_xep_doi_tep_la_sang_noi_la_dung_noi_dung(self):
        ocr = self.ocr
        la = self.dat_tep_la()
        kg, kc = self.khoa_moi(), self.khoa_moi()
        self.dat_chung(kg, 'GIU')
        self.dat_chung(kc, 'CHUYEN')
        mo = self.theo_doi_mo()
        noi = os.path.join(self.d, 'Cho-xoa', 'ocr-nho-la-20261123-000000')
        kq = ocr.xep(lambda k: k == kg, noi)
        self.assertEqual(sorted(kq.pop('la')), sorted(la))
        self.assertEqual(kq, {'giu': 1, 'chuyen': 1, 'xoa_hong': 0, 'da_doi': len(la)})
        self.assertEqual(list(self.chung()), [kg[:2] + '/' + kg + '.json'])  # NHO không còn tệp lạ
        self.assertEqual([t for t in os.listdir(self.nho) if len(t) != 2 or t == 'g1'], [])
        mong = {}
        for tep in la.values():
            mong.update(tep)
        self.assertEqual(self.tep_trong(noi), mong)                          # đúng chỗ, đúng nội dung, xep không ghi tệp nào khác vào noi_la
        la_tuyet_doi = {os.path.normcase(os.path.join(self.nho, *r.split('/'))) for r in mong}
        self.assertEqual([p for p in mo if p in la_tuyet_doi], [])          # không đọc nội dung tệp lạ
        noi2 = os.path.join(self.d, 'Cho-xoa', 'ocr-nho-la-20261123-000001')
        self.assertEqual(ocr.xep(lambda k: True, noi2), dict(self.RONG, giu=1))
        self.assertFalse(os.path.exists(noi2))                               # không có tệp lạ: không tạo noi_la

    def test_xep_khong_ghi_de_o_dich(self):
        ocr = self.ocr
        self.dat('ab/ten-khac.txt', 'LA O NHO')
        self.dat('thu-muc-la/x.txt', 'THU MUC LA O NHO')
        noi = os.path.join(self.d, 'Cho-xoa', 'ocr-nho-la-trung')
        for rel, nd in (('ab/ten-khac.txt', 'DA CO O DICH'), ('thu-muc-la/khac.txt', 'THU MUC DA CO O DICH')):
            viet(os.path.join(noi, *rel.split('/')), nd)
        truoc_noi, truoc_nho = self.tep_trong(noi), self.chung()
        with self.assertRaises(FileExistsError):
            ocr.xep(lambda k: True, noi)
        self.assertEqual(self.tep_trong(noi), truoc_noi)                     # tệp ở đích giữ nguyên
        self.assertEqual(self.chung(), truoc_nho)                            # tệp lạ chưa dời vẫn ở NHO

    def test_xep_doi_do_dang_thi_khong_doi_nguoc_va_loi_khong_mang_ten(self):
        ocr = self.ocr
        self.dat('la-mot-b7.txt', 'MOT')
        self.dat('la-hai-b7.txt', 'HAI')
        noi = os.path.join(self.d, 'Cho-xoa', 'ocr-nho-la-do-dang')
        goc, dem = os.replace, [0]

        def doi(a, b, *k, **kw):
            if 'ocr-nho-la-do-dang' in str(b):
                dem[0] += 1
                if dem[0] == 2:
                    raise PermissionError(13, 'giả: tệp đang mở', str(a), None, str(b))
            return goc(a, b, *k, **kw)
        os.replace = doi
        self.addCleanup(setattr, os, 'replace', goc)
        with self.assertRaises(OSError) as loi:
            ocr.xep(lambda k: True, noi)
        os.replace = goc
        vet = ''.join(traceback.format_exception(loi.exception))              # đúng phần logerr() sẽ ghi vào server.log
        self.assertNotIn('la-mot-b7', vet)
        self.assertNotIn('la-hai-b7', vet)
        o_noi, o_nho = self.tep_trong(noi), self.chung()
        self.assertEqual((len(o_noi), len(o_nho)), (1, 1))                   # tệp đã dời ở lại noi_la, tệp chưa dời ở lại NHO
        o_noi.update(o_nho)
        self.assertEqual(o_noi, {'la-mot-b7.txt': b'MOT', 'la-hai-b7.txt': b'HAI'})

    def test_xep_nho_kin_none_ma_co_tep_phai_chuyen_thi_nem_loi(self):
        ocr = self.ocr
        ocr.NHO_KIN = None
        self.dat_chung(self.khoa_moi(), 'PHAI CHUYEN')
        truoc = self.chung()
        with self.assertRaises(OSError):
            ocr.xep(lambda k: False)
        self.assertEqual(self.chung(), truoc)                                # chưa ghi kín được thì không xoá

    def test_xep_khong_ghi_duoc_ngan_kin_thi_nem_loi_khong_xoa(self):
        ocr = self.ocr
        k = self.khoa_moi()
        self.dat_chung(k, 'PHAI CHUYEN')
        truoc = self.chung()
        chan = os.path.join(self.d, 'khong-phai-thu-muc')
        viet(chan, 'x')
        ocr.NHO_KIN = os.path.join(chan, 'muc-luc.db-ocr')                    # thư mục cha là một tệp
        with self.assertRaises((OSError, sqlite3.Error)):
            ocr.xep(lambda k: False)
        self.assertEqual(self.chung(), truoc)
        ocr.NHO_KIN, ocr.CHO_KIN = self.kin, 0.2
        self.dat_kin(self.khoa_moi(), 'MOT MUC KHAC')
        c = sqlite3.connect(self.kin, timeout=0, isolation_level=None)       # ngăn kín đang bị tiến trình khác khoá: lúc ghi thì ném lỗi
        self.addCleanup(c.close)
        c.execute('BEGIN EXCLUSIVE')
        try:
            with self.assertRaises(sqlite3.Error):
                ocr.xep(lambda k: False)
        finally:
            c.execute('ROLLBACK')
        self.assertEqual(self.chung(), truoc)
        self.assertEqual(glob.glob(glob.escape(self.kin) + '-hong-*'), [])   # đang khoá không phải hỏng
        self.assertEqual(ocr.xep(lambda k: False), dict(self.RONG, chuyen=1))   # hết khoá: lượt sau làm được
        self.assertEqual(self.kin_doc(k), ('PHAI CHUYEN', 3))
        self.assertEqual(self.chung(), {})

    def test_xep_ngan_kin_hong_thi_doi_ten_roi_ghi_doi_ten_khong_duoc_thi_nem_loi(self):
        ocr = self.ocr
        k = self.khoa_moi()
        self.dat_chung(k, 'PHAI CHUYEN')
        truoc = self.chung()
        rac = b'ngan kin hong khi xep ' + os.urandom(16).hex().encode()
        with open(self.kin, 'wb') as f:
            f.write(rac)
        goc = os.rename

        def khong_doi(*a, **kw):
            raise PermissionError(13, 'giả: không đổi tên được')
        os.rename = khong_doi
        self.addCleanup(setattr, os, 'rename', goc)
        with self.assertRaises(OSError):
            ocr.xep(lambda k: False)
        os.rename = goc
        self.assertEqual(self.chung(), truoc)
        with open(self.kin, 'rb') as f:
            self.assertEqual(f.read(), rac)
        self.assertEqual(ocr.xep(lambda k: False), dict(self.RONG, chuyen=1))
        hong = glob.glob(glob.escape(self.kin) + '-hong-*')
        self.assertEqual(len(hong), 1)
        with open(hong[0], 'rb') as f:
            self.assertEqual(f.read(), rac)                                  # tệp hỏng còn nguyên, không xoá
        self.assertEqual(self.kin_doc(k), ('PHAI CHUYEN', 3))
        self.assertEqual(self.chung(), {})

    def test_xep_ngan_kin_loi_khong_phai_hong_thi_nem_loi_khong_doi_ten(self):
        ocr = self.ocr                                                        # review vòng 1, NS-1: đi đường thất bại thì đóng, không đổi tên
        k0 = self.khoa_moi()
        self.dat_kin(k0, 'CHU KIN DA CO', 3)
        for ca, dung in self.loi_khac():
            k = self.khoa_moi()
            self.dat_chung(k, 'PHAI CHUYEN')
            truoc = self.chung()
            go = dung()
            try:
                with self.assertRaises(sqlite3.Error, msg=ca):
                    ocr.xep(lambda k: False)
            finally:
                go()
            self.assertEqual(self.hong(), [], ca)
            self.assertEqual(self.chung(), truoc, ca)                        # chưa ghi kín được thì không xoá
            self.assertIsNone(self.kin_doc(k), ca)
            self.assertEqual(self.kin_doc(k0), ('CHU KIN DA CO', 3), ca)
            self.assertEqual(ocr.xep(lambda k: False), dict(self.RONG, chuyen=1), ca)   # hết lỗi: lượt sau chuyển được
            self.assertEqual(self.kin_doc(k), ('PHAI CHUYEN', 3), ca)
            self.assertEqual(self.chung(), {}, ca)

    def test_xep_khong_xoa_duoc_tep_phai_bo_thi_nem_loi(self):
        ocr = self.ocr
        for ca in ('chuyen', 'hong'):
            k = self.khoa_moi()
            if ca == 'chuyen':
                self.dat_chung(k, 'PHAI CHUYEN')
            else:
                self.dat(k[:2] + '/' + k + '.json', '{"chu": "HONG')
            truoc = self.chung()
            goc = os.remove

            def khong_xoa(*a, **kw):
                raise PermissionError(13, 'giả: không xoá được')
            os.remove = khong_xoa
            try:
                with self.assertRaises(OSError, msg=ca):
                    ocr.xep(lambda k: False)
            finally:
                os.remove = goc
            self.assertEqual(self.chung(), truoc, ca)
            self.assertEqual(ocr.xep(lambda k: False), dict(self.RONG, **{'chuyen' if ca == 'chuyen' else 'xoa_hong': 1}), ca)
            self.assertEqual(self.chung(), {}, ca)

    def test_xep_nho_none_hay_chua_co_hay_trong_thi_tra_so_0(self):
        ocr = self.ocr
        goi = []
        noi = os.path.join(self.d, 'Cho-xoa', 'ocr-nho-la-khong-co')

        def giu(k):
            goi.append(k)
            return False
        ocr.NHO = None
        self.assertEqual(ocr.xep(giu, noi), self.RONG)
        ocr.NHO = self.nho
        self.assertEqual(ocr.xep(giu, noi), self.RONG)                       # chưa có thư mục nhớ
        os.makedirs(os.path.join(self.nho, 'ab'))
        self.assertEqual(ocr.xep(giu, noi), self.RONG)                       # thư mục nhớ chỉ có thư mục 2 ký tự rỗng
        self.assertEqual(goi, [])
        self.assertFalse(os.path.exists(noi))
        self.assertEqual(os.listdir(os.path.dirname(self.kin)), [])

    # --- tệp nhớ đúng tên mà nội dung không đúng dạng (review vòng 1, NS-2) ---

    def test_xep_tep_nho_noi_dung_khong_dung_dang_la_tep_hong(self):
        ocr = self.ocr
        for ca, nd in self.NOI_DUNG_LA.items():
            k = self.khoa_moi()
            self.dat(k[:2] + '/' + k + '.json', nd)
        truoc = self.chung()
        self.assertEqual(ocr.xep(lambda k: True), dict(self.RONG, giu=len(truoc)))   # được giữ: để nguyên
        self.assertEqual(self.chung(), truoc)
        kq = ocr.xep(lambda k: False)                 # tên đúng mẫu nên là tệp nhớ; không đọc ra được mục ghi kín được thì là tệp hỏng: xoá, không ném lỗi
        self.assertEqual(kq, dict(self.RONG, xoa_hong=len(truoc)))
        self.assertEqual(self.chung(), {})
        self.assertEqual(os.listdir(os.path.dirname(self.kin)), [])

    # --- không theo lối tắt (review vòng 1, NS-3) ---

    def ngoai_kho(self, ten, dau):
        """Một thư mục ngoài NHO chứa một tệp mang đúng mẫu tên tệp nhớ. Trả về (thư mục, {tên tệp: nội dung})."""
        g = os.path.join(self.d, ten)
        k = self.khoa_moi(dau)
        nd = json.dumps({'chu': 'CHU NGOAI QUA LOI TAT ' + ten.upper(), 'da': 3}).encode('utf-8')
        os.makedirs(g)
        with open(os.path.join(g, k + '.json'), 'wb') as f:
            f.write(nd)
        return g, {k + '.json': nd}

    def kiem_loi_tat(self, lien_ket, ngoai, la_mong):
        """lien_ket: {mục tính từ NHO: hàm kiểm mục đó vẫn là lối tắt}; ngoai: [(thư mục ngoài, nội dung)]. xep không đi theo lối tắt nào."""
        ocr = self.ocr
        kt = self.khoa_moi('ef')
        self.dat_chung(kt, 'TEP NHO THAT PHAI CHUYEN')
        mo = self.theo_doi_mo()
        self.assertTrue(ocr.co_muc())
        kq = ocr.xep(lambda k: False)
        self.assertEqual(sorted(kq.pop('la')), sorted(la_mong))           # lối tắt là tệp lạ, một mục, không đi vào trong
        self.assertEqual(kq, {'giu': 0, 'chuyen': 1, 'xoa_hong': 0, 'da_doi': 0})
        for g, nd in ngoai:
            self.assertEqual(self.tep_trong(g), nd)                          # tệp ngoài NHO không bị chuyển, xoá hay đổi
            for ten in nd:
                self.assertIsNone(self.kin_doc(ten[:-len('.json')]))
        self.assertEqual(self.kin_doc(kt), ('TEP NHO THAT PHAI CHUYEN', 3))
        cam = [os.path.normcase(os.path.abspath(g)) for g, _ in ngoai] + [os.path.normcase(os.path.join(self.nho, *r.split('/'))) for r in lien_ket]
        self.assertEqual([p for p in mo if any(p == c or p.startswith(c + os.sep) for c in cam)], [])   # không mở tệp nào qua lối tắt
        noi = os.path.join(self.d, 'Cho-xoa', 'ocr-nho-la-loi-tat')
        kq = ocr.xep(lambda k: False, noi)
        self.assertEqual(kq['da_doi'], len(la_mong))
        for rel, con_la_loi_tat in lien_ket.items():
            self.assertFalse(os.path.lexists(os.path.join(self.nho, *rel.split('/'))), rel)
            self.assertTrue(con_la_loi_tat(os.path.join(noi, *rel.split('/'))), rel)   # dời chính lối tắt, không dời thứ nó trỏ tới
        for g, nd in ngoai:
            self.assertEqual(self.tep_trong(g), nd)

    def test_xep_khong_theo_junction(self):
        if os.name != 'nt':
            self.skipTest('junction chỉ có trên Windows')
        try:
            import _winapi
            tao = _winapi.CreateJunction
        except (ImportError, AttributeError):
            self.skipTest('bản Python này không tạo được junction (_winapi.CreateJunction)')
        g1, nd1 = self.ngoai_kho('ngoai-junction-goc', 'ab')
        g2, nd2 = self.ngoai_kho('ngoai-junction-con', 'cd')
        os.makedirs(os.path.join(self.nho, 'cd'))
        try:
            tao(g1, os.path.join(self.nho, 'ab'))                            # junction mang tên 2 ký tự ở gốc NHO, trỏ ra ngoài
            tao(g2, os.path.join(self.nho, 'cd', 'lien-ket'))                # junction nằm trong một thư mục 2 ký tự thật
        except OSError as e:
            self.skipTest('máy này không tạo được junction: %s' % e)
        la_junction = getattr(os.path, 'isjunction', None) or (lambda p: os.path.isdir(p) and os.path.realpath(p) != os.path.abspath(p))
        self.kiem_loi_tat({'ab': la_junction, 'cd/lien-ket': la_junction}, [(g1, nd1), (g2, nd2)], ['ab', 'cd/lien-ket'])

    def test_xep_khong_theo_symlink(self):
        g1, nd1 = self.ngoai_kho('ngoai-symlink-goc', 'ab')
        g2, nd2 = self.ngoai_kho('ngoai-symlink-tep', 'cd')
        k2 = next(iter(nd2))
        os.makedirs(os.path.join(self.nho, 'cd'))
        try:
            os.symlink(g1, os.path.join(self.nho, 'ab'), target_is_directory=True)   # symlink thư mục mang tên 2 ký tự
            os.symlink(os.path.join(g2, k2), os.path.join(self.nho, 'cd', k2))       # symlink tệp mang đúng mẫu tên tệp nhớ
        except (OSError, NotImplementedError) as e:
            self.skipTest('máy này không cho tạo symlink (Windows cần quyền quản trị hay Developer Mode): %s' % e)
        self.kiem_loi_tat({'ab': os.path.islink, 'cd/' + k2: os.path.islink}, [(g1, nd1), (g2, nd2)], ['ab', 'cd/' + k2])
