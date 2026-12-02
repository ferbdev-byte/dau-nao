# -*- coding: utf-8 -*-
"""Phần máy chủ của việc giữ chữ OCR đã nhớ khỏi bản sao lưu khi tài liệu gốc không được chép (may_chu/sao_luu.py, may_chu/tai_lieu.py).

- kin_ocr: chữ đọc từ một tệp thuộc loại không được chép không (kho mật, tên giống bí mật, bản chép của sổ phiên bản Drive, tệp ngoài kho).
- Hai cửa máy chủ đặt cho thienkhu/ocr.py: NHO_KIN (ngăn kín) và KIN (gọi kin_ocr).
- ocr_lop, giu_chung: bảng nối nội dung với tài liệu (sổ mục lục, sổ phiên bản Drive), luật giữ một chữ nhớ ở thư mục được chép.
- truoc_chep() → (chữ, bỏ): xếp chữ nhớ OCR trước mỗi lượt chép, dời tệp lạ sang Cho-xoa kèm tệp lý do, thất bại thì đóng, không bao giờ ném lỗi.

Bài không cần mã mới của ocr.py: ocr.NHO, ocr.co_muc, ocr.xep(giu_chung, noi_la) được thay bằng bản giả đúng chữ ký trong thân bài.
Tên chỉ có sau bản sửa (mc.sao_luu.kin_ocr, ocr_lop, giu_chung, ocr.NHO_KIN, ocr.KIN, ocr.co_muc, ocr.xep) chỉ dùng trong thân bài, để tệp vẫn nhập
được trên bản chưa sửa (bộ chạy nhập mọi tệp test_*.py trước khi chọn lớp). Mọi thứ bài tạo trong kho tạm chung được dọn khi xong bài.
"""
import builtins
import errno
import itertools
import sqlite3
import traceback

from khung import *  # noqa: F401,F403

_THIEU = object()
_SO_BAI = itertools.count(1)       # số thứ tự bài trong lần chạy: tên thư mục riêng của bài chỉ có chữ số (xem SaoLuuOcrTruocChep.setUp)
LA_WINDOWS = os.name == 'nt'
OCR_NHO_REL = 'Luu-tru/_Drive-ban/ocr-nho'
CHUP_0 = 'đã chụp sổ mục lục (0 tài liệu)'
LOI_CHUA_SO = ('Chưa có sổ mục lục nên chưa xếp được chữ nhớ OCR; lượt này không chép thư mục chữ nhớ OCR. Máy chủ tự xếp ở lượt sau khi sổ đã có. '
               'Chưa nên bấm Thử khôi phục cho tới khi có một lượt sao lưu không còn lời báo này.')
LOI_XEP = ('Chưa xếp được chữ nhớ OCR (xem server.log) nên lượt này không chép thư mục chữ nhớ OCR; các hồ sơ khác vẫn chép. Máy chủ tự thử lại ở '
           'lượt sau. Chưa nên bấm Thử khôi phục cho tới khi có một lượt sao lưu không còn lời báo này.')
LY_DO = 'Tệp lạ trong thư mục chữ nhớ OCR (Luu-tru\\_Drive-ban\\ocr-nho), không do máy chủ ghi. Dời ra để không đi theo bản sao lưu; không xoá.'
LY_DO_DO_DANG = ' Lượt dời này gặp lỗi giữa chừng (xem server.log): các tệp còn lại vẫn ở thư mục chữ nhớ OCR, lượt sau máy chủ dời tiếp.'
NK_XONG = 'Phòng Sao Lưu: đã dời %d tệp lạ khỏi thư mục chữ nhớ OCR sang _DAU-NAO\\Cho-xoa\\%s (không xoá, xem tệp lý do trong đó)'
NK_DO_DANG = ('Phòng Sao Lưu: dời dở dang tệp lạ khỏi thư mục chữ nhớ OCR sang _DAU-NAO\\Cho-xoa\\%s rồi gặp lỗi (không xoá, xem tệp lý do trong đó '
              'và server.log)')


def _hong(*a, **k):
    raise RuntimeError('giả: hỏng')


class _TepDocHong:
    """Tệp mở được mà đọc thì lỗi (thay cho tệp thật trong bài giả lỗi đọc)."""

    def __init__(self, loi):
        self.loi = loi

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self, *a):
        raise self.loi


def _rel(duong):
    """Đường dẫn trong kho viết bằng '/' đổi sang dấu phân cách của hệ đang chạy, đúng như máy chủ ghi vào sổ mục lục và sổ phiên bản
    (os.path.relpath ở thienkhu/tai_lieu.py và thienkhu/phong/drive.py): '\\' trên Windows, '/' trên Linux."""
    return os.path.join(*duong.split('/'))


def _ban(sha, *kho):
    """Một phiên bản trong sổ phiên bản Drive (định dạng ở thienkhu/phien_ban.py), có một chỗ trong kho cho mỗi đường dẫn kho (viết bằng '/')."""
    return {'n': 1, 'sha': sha, 'sha_chu': '', 'luc': 0, 'thay': 0, 'tep': _rel('Luu-tru/_Drive-ban/%s/%s.png' % (sha[:2], sha)), 'ten': 'a.png',
            'o': [{'tu': 1, 'drive': 'Drive-mau/a.png', 'kho': _rel(k), 'tt': ''} for k in kho]}


class _Thay:
    """Lớp trộn cho các bài của tệp này (không phải lớp kiểm thử): thay tạm một tên, tạo tạm thư mục, tệp và sổ phiên bản trong kho tạm chung."""

    def thay(self, dt, ten, gia_tri):
        """Thay tên trên một đối tượng (mô-đun) trong bài; dọn lại khi xong bài (tên vốn chưa có thì xoá đi)."""
        cu = vars(dt).get(ten, _THIEU) if hasattr(dt, '__dict__') else getattr(dt, ten, _THIEU)

        def tra():
            if cu is _THIEU:
                if hasattr(dt, ten):
                    delattr(dt, ten)
            else:
                setattr(dt, ten, cu)
        self.addCleanup(tra)
        setattr(dt, ten, gia_tri)

    def dat_tam(self, ten, gia_tri):
        """Như dat của khung (thay ở mọi phần máy chủ đang giữ tên), trả lại giá trị cũ của từng phần khi xong bài."""
        cu = [(m, vars(m)[ten]) for m in (sys.modules['thienkhu.may_chu.' + p] for p in mc.PHAN) if ten in vars(m)]
        self.addCleanup(lambda: [setattr(m, ten, v) for m, v in cu])
        dat(ten, gia_tri)

    def thu_muc(self, d):
        """Tạo thư mục d (và thư mục cha còn thiếu); phần bài tạo ra được xoá khi xong bài."""
        if os.path.isdir(d):
            return d
        dau = d
        while not os.path.exists(os.path.dirname(dau)):
            dau = os.path.dirname(dau)
        os.makedirs(d)
        self.addCleanup(shutil.rmtree, dau, True)
        return d

    def tao(self, rel, noi_dung):
        """Một tệp trong kho tạm chung (rel viết bằng '/'); xoá khi xong bài."""
        p = os.path.join(KHO, *rel.split('/'))
        self.thu_muc(os.path.dirname(p))
        with open(p, 'wb') as f:
            f.write(noi_dung)
        self.addCleanup(lambda: os.path.exists(p) and os.remove(p))
        return p

    def so_mau(self, so):
        """Viết sổ phiên bản Drive mẫu vào kho tạm chung; sổ cũ (nếu có) được trả lại khi xong bài."""
        p = os.path.join(KHO, 'Luu-tru', '_Drive-ban', 'so.json')
        cu = None
        if os.path.isfile(p):
            with open(p, 'rb') as f:
                cu = f.read()

        def tra():
            if cu is None:
                if os.path.exists(p):
                    os.remove(p)
            else:
                with open(p, 'wb') as f:
                    f.write(cu)
        self.thu_muc(os.path.dirname(p))
        self.addCleanup(tra)
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(so, f, ensure_ascii=False)


class SaoLuuOcrPhanLoai(_Thay, unittest.TestCase):
    """kin_ocr(đường dẫn): chữ OCR đọc từ tệp này có thuộc loại không được chép không. Cùng luật với bản chụp sổ mục lục (khong_vao_anh);
    bản chép của sổ phiên bản xét mọi chỗ trong kho từng có nội dung đó; tệp ngoài kho chỉ xét tên; không chắc thì kín."""

    def kin(self, *phan):
        return mc.sao_luu.kin_ocr(os.path.join(KHO, *phan))

    def test_trong_kho_theo_luat_khong_vao_anh(self):
        self.assertFalse(mc.sao_luu.khong_vao_anh(KHO))                              # đường dẫn tới kho tạm không có phần nào giống bí mật
        self.assertFalse(self.kin('Chung', 'Ke-toan', 'Phieu can 7.png'))
        self.assertFalse(self.kin('Nhan-vien', 'An', 'Hop dong scan.pdf'))
        self.assertFalse(self.kin('Luu-tru', 'Matxa', 'a.png'))                     # chỉ đúng thư mục Luu-tru\Mat là kho mật
        self.assertTrue(self.kin('Luu-tru', 'Mat', 'B7 scan mat.png'))
        self.assertTrue(self.kin('Luu-tru', 'mat', 'Con', 'b.pdf'))
        self.assertTrue(self.kin('Nhan-vien', 'An', 'Mật khẩu ngân hàng.png'))     # tên giống bí mật, có dấu
        self.assertTrue(self.kin('Chung', 'mat khau wifi.jpg'))                     # không dấu
        self.assertTrue(self.kin('Chung', 'B7 secret scan.png'))
        self.assertTrue(self.kin('Nhan-vien', 'Binh', 'Mật Khẩu', 'scan.png'))     # tên thư mục giống bí mật
        self.assertTrue(self.kin('Chung', 'Token cu', 'a', 'scan.pdf'))
        self.assertIs(self.kin('Luu-tru', 'Mat', 'a.png'), True)                   # đúng kiểu bool, không phải giá trị "giống đúng"
        self.assertIs(self.kin('Chung', 'a.png'), False)

    def test_duong_dan_chua_chuan_hoa_van_ve_dung_cho(self):
        self.assertTrue(self.kin('Chung', '..', 'Luu-tru', 'Mat', 'a.png'))       # '..' về đúng chỗ
        self.assertTrue(self.kin('Chung', '.', '..', 'Luu-tru', 'Mat', 'a.png'))
        self.assertTrue(mc.sao_luu.kin_ocr(KHO + os.sep + os.sep + os.path.join('Luu-tru', 'Mat', 'a.png')))   # hai dấu phân cách liền
        self.assertFalse(self.kin('Luu-tru', 'Mat', '..', 'Chung', 'a.png'))      # ra khỏi kho mật thì thường
        self.assertFalse(mc.sao_luu.kin_ocr(os.path.join(KHO, '..', 'Kho-khac-b7', 'Luu-tru', 'Mat', 'a.png')))   # '..' ra ngoài kho: chỉ xét tên

    @unittest.skipUnless(LA_WINDOWS, 'chỉ Windows không phân biệt hoa thường trong đường dẫn; trên Linux xem test_khac_hoa_thuong_tren_linux_la_cho_khac')
    def test_khac_hoa_thuong_voi_kho_van_la_trong_kho(self):
        hoa, thuong = KHO.upper(), KHO.lower()
        self.assertNotEqual(hoa, KHO)
        self.assertTrue(mc.sao_luu.kin_ocr(os.path.join(hoa, 'LUU-TRU', 'MAT', 'A.PNG')))              # kho mật chỉ có nghĩa ở trong kho
        self.assertTrue(mc.sao_luu.kin_ocr(os.path.join(thuong, 'luu-tru', 'mat', 'a.png')))
        self.assertFalse(mc.sao_luu.kin_ocr(os.path.join(hoa, 'CHUNG', 'A.PNG')))

    @unittest.skipIf(LA_WINDOWS, 'trên Windows đường dẫn khác hoa thường là cùng một chỗ: xem test_khac_hoa_thuong_voi_kho_van_la_trong_kho')
    def test_khac_hoa_thuong_tren_linux_la_cho_khac(self):
        hoa = KHO.upper()                                                           # Linux phân biệt hoa thường (normcase không đổi gì)
        self.assertNotEqual(hoa, KHO)
        self.assertFalse(mc.sao_luu.khong_vao_anh(hoa))
        self.assertFalse(mc.sao_luu.kin_ocr(os.path.join(hoa, 'LUU-TRU', 'MAT', 'A.PNG')))   # chỗ khác, ngoài kho: chỉ xét tên
        self.assertTrue(mc.sao_luu.kin_ocr(os.path.join(hoa, 'CHUNG', 'MẬT KHẨU B7.PNG')))
        self.assertTrue(self.kin('Luu-tru', 'Mat', 'a.png'))                       # đúng chữ của kho thì vẫn là trong kho

    def test_ngoai_kho_chi_xet_ten(self):
        ngoai = os.path.join(os.path.splitdrive(KHO)[0] + os.sep, 'ngoai-kho-b7')   # cùng ổ, ngoài kho; tên cố định, không lấy từ thư mục tạm
        self.assertFalse(mc.sao_luu.kin_ocr(os.path.join(ngoai, 'Luu-tru', 'Mat', 'a.png')))    # không phải kho mật của kho
        self.assertFalse(mc.sao_luu.kin_ocr(os.path.join(ngoai, 'a.png')))
        self.assertTrue(mc.sao_luu.kin_ocr(os.path.join(ngoai, 'Mật khẩu B7.png')))
        self.assertTrue(mc.sao_luu.kin_ocr(os.path.join(ngoai, 'mat khau', 'a.png')))

    @unittest.skipUnless(LA_WINDOWS, 'chỉ Windows có chữ ổ đĩa; trên Linux tệp ngoài kho đã có test_ngoai_kho_chi_xet_ten')
    def test_khac_o_dia_la_ngoai_kho(self):
        self.assertEqual(KHO[1], ':')
        self.assertFalse(mc.sao_luu.khong_vao_anh(KHO), 'đường dẫn kho tạm tình cờ có phần giống tên bí mật')
        khac = ('Q' if KHO[0].upper() != 'Q' else 'R') + KHO[1:]                   # cùng đường dẫn, khác chữ ổ đĩa
        self.assertFalse(mc.sao_luu.kin_ocr(os.path.join(khac, 'Chung', 'a.png')))
        self.assertFalse(mc.sao_luu.kin_ocr(os.path.join(khac, 'Luu-tru', 'Mat', 'a.png')))   # ngoài kho: chỉ xét tên
        self.assertTrue(mc.sao_luu.kin_ocr(os.path.join(khac, 'Chung', 'Mật khẩu B7.png')))
        self.assertTrue(mc.sao_luu.kin_ocr(os.path.join(khac, 'Nhan-vien', 'secret', 'a.png')))

    def test_khong_tinh_duoc_duong_dan_trong_kho_thi_kin(self):
        p = os.path.join(KHO, 'Chung', 'Ke-toan', 'Phieu can 7.png')
        self.assertFalse(mc.sao_luu.kin_ocr(p))
        self.thay(os.path, 'relpath', _hong)
        self.assertTrue(mc.sao_luu.kin_ocr(p))

    def test_ban_chep_cua_so_phien_ban(self):
        sa, sb, sc, sd, se, sf = [hashlib.sha256(('b7 ban chep %d' % i).encode()).hexdigest() for i in range(6)]
        self.so_mau({'v': 1, 'tep': {
            'FileIdB7Thuong001': {'mat': 0, 'kt': None, 'ban': [_ban(sa, 'Luu-tru/_Drive/Ke-toan/Phieu can.png', 'Luu-tru/_Drive/Chung/Phieu.png')]},
            'FileIdB7BiMat0002': {'mat': 0, 'kt': None, 'ban': [_ban(sb, 'Luu-tru/_Drive/x/Phieu.png', 'Luu-tru/_Drive/x/Mật khẩu B7.png')]},
            'FileIdB7HaiTep003': {'mat': 0, 'kt': None, 'ban': [_ban(sc, 'Luu-tru/_Drive/Chung/c.png')]},
            'FileIdB7HaiTep004': {'mat': 0, 'kt': None, 'ban': [_ban(sa, 'Luu-tru/_Drive/Chung/a2.png'), _ban(sc, 'Luu-tru/Mat/c.png')]},
            'FileIdB7SoHong005': {'mat': 0, 'kt': None, 'ban': [_ban(se, 'Luu-tru/_Drive/Chung/e.png'),
                                                                dict(_ban(sf, 'Luu-tru/_Drive/Chung/f.png'), o=[{'tu': 1}])]},
        }})

        def chep(sha, duoi='.png', hoa=False):
            # hoa: viết HOA phần trong kho (tên thư mục, mã băm, đuôi). Mẫu tên bản chép so không phân biệt hoa thường trên mọi hệ; gốc kho giữ
            # nguyên vì Linux phân biệt hoa thường ở đường dẫn (khác hoa thường với kho đã có bài riêng)
            rel = os.path.join('Luu-tru', '_Drive-ban', sha[:2], sha + duoi)
            return mc.sao_luu.kin_ocr(os.path.join(KHO, rel.upper() if hoa else rel))
        self.assertFalse(chep(sa))                             # có trong sổ, mọi chỗ trong kho được chép: chữ đi theo sao lưu
        self.assertFalse(chep(sa, '.pdf'))
        self.assertFalse(chep(sa, ''))
        self.assertFalse(chep(sa, hoa=True))
        self.assertFalse(chep(se))
        self.assertTrue(chep(sb))                              # một chỗ tên giống bí mật
        self.assertTrue(chep(sc))                              # cùng nội dung ở một chỗ thường và một chỗ trong kho mật
        self.assertTrue(chep(sd))                              # không có trong sổ phiên bản
        self.assertTrue(chep(sd, hoa=True))
        self.assertTrue(chep(sf))                              # chỗ ghi hỏng (không có đường dẫn): không chắc thì kín

    def test_so_phien_ban_doc_loi_thi_kin(self):
        from thienkhu import phien_ban
        sa = hashlib.sha256(b'b7 so loi').hexdigest()
        self.so_mau({'v': 1, 'tep': {'FileIdB7SoLoi0001': {'mat': 0, 'kt': None, 'ban': [_ban(sa, 'Chung/a.png')]}}})
        p = os.path.join(KHO, 'Luu-tru', '_Drive-ban', sa[:2], sa + '.png')
        self.assertFalse(mc.sao_luu.kin_ocr(p))
        self.thay(phien_ban, 'doc', _hong)
        self.assertTrue(mc.sao_luu.kin_ocr(p))
        self.assertFalse(mc.sao_luu.kin_ocr(os.path.join(KHO, 'Chung', 'a.png')))   # tệp không phải bản chép không cần sổ phiên bản

    def test_may_chu_dat_hai_cua_cho_ocr(self):
        from thienkhu import ocr
        self.assertEqual(ocr.NHO_KIN, srv.TL_DB + '-ocr')                           # ngăn kín: một tệp cạnh sổ mục lục, khớp luật bỏ muc-luc.db*
        self.assertEqual(os.path.dirname(ocr.NHO_KIN), os.path.join(KHO, '_DAU-NAO', 'Nhat-ky'))
        goi = []
        self.thay(mc.sao_luu, 'kin_ocr', lambda p: goi.append(p) or 'gia')
        self.assertEqual(ocr.KIN('x.png'), 'gia')                                  # gọi theo tên phần lúc chạy
        self.assertEqual(goi, ['x.png'])


class SaoLuuOcrTruocChep(_Thay, unittest.TestCase):
    """Bước trước lượt chép của máy chủ: bảng nối nội dung với tài liệu (ocr_lop, giu_chung) và truoc_chep() → (chữ, bỏ).
    ocr.NHO, ocr.co_muc, ocr.xep là bản giả đúng chữ ký của thienkhu/ocr.py; sổ mục lục là sổ tạm (LOG_DIR tạm của bài)."""

    def setUp(self):
        # Thư mục riêng của bài trong kho tạm chung (đường dẫn khác bài khác nên bảng nhớ mã băm không lẫn). Tên tất định và chỉ có chữ số sau
        # 'B7D-': không bao giờ chứa từ nào của SENS (như '2fa' mà tên ngẫu nhiên hệ 16 có thể chứa), để tài liệu thường của bài không thành tên
        # giống bí mật.
        self.ten = 'B7D-%04d' % next(_SO_BAI)
        self.assertFalse(mc.sao_luu.sensitive(self.ten), self.ten)
        self.assertFalse(mc.sao_luu.khong_vao_anh(os.path.join('Chung', self.ten, 'a.png')), self.ten)

    def so_tam(self):
        """LOG_DIR tạm cho bài; trả đường dẫn sổ mục lục trong đó (chưa tạo)."""
        d = tempfile.mkdtemp(dir=TMP)
        self.addCleanup(shutil.rmtree, d, True)
        self.dat_tam('LOG_DIR', d)
        return os.path.join(d, 'muc-luc.db')

    def ghi_so(self, db, dong):
        """Sổ mục lục (tai_lieu.mo) với các dòng (đường dẫn trong kho, khu)."""
        c = tai_lieu.mo(db)
        try:
            for duong, khu in dong:
                c.execute('INSERT INTO tl(duong, ten, thu_muc, chu, khu, mtime, size) VALUES(?,?,?,?,?,?,?)',
                          (duong, os.path.basename(duong), os.path.dirname(duong), '', khu, 0, 0))
            c.commit()
        finally:
            c.close()

    def dung(self, co_muc=True, xep=None, so=True):
        """Bước trước lượt chép với ocr giả: thư mục nhớ tạm; ocr.co_muc() trả co_muc (hàm thì gọi); ocr.xep(giu_chung, noi_la) gọi xep (mặc
        định: không có gì để làm). Sổ mục lục tạm (so: đã có hay chưa); emit, notify, logerr ghi lại lời gọi vào self.goi. Trả đường dẫn sổ."""
        from thienkhu import ocr
        db = self.so_tam()
        if so:
            self.ghi_so(db, [])
        nho = tempfile.mkdtemp(dir=TMP)
        self.addCleanup(shutil.rmtree, nho, True)
        self.thay(ocr, 'NHO', nho)
        self.goi = {'co_muc': 0, 'xep': [], 'emit': [], 'notify': [], 'logerr': 0}

        def co():
            self.goi['co_muc'] += 1
            return co_muc() if callable(co_muc) else co_muc

        def xep_gia(giu_chung, noi_la=None):
            self.goi['xep'].append((giu_chung, noi_la))
            return xep(giu_chung, noi_la) if xep else {'giu': 0, 'chuyen': 0, 'xoa_hong': 0, 'la': [], 'da_doi': 0}
        self.thay(ocr, 'co_muc', co)
        self.thay(ocr, 'xep', xep_gia)
        self.dat_tam('emit', lambda loai, chu, **kw: self.goi['emit'].append((loai, chu)))
        self.dat_tam('notify', lambda chu: self.goi['notify'].append(chu))
        self.dat_tam('logerr', self.dem_loi)
        return db

    def dem_loi(self):
        self.goi['logerr'] += 1

    def doi_la(self, noi_la, tep):
        """Như ocr.xep dời tệp lạ: tạo noi_la (bài dọn khi xong) và đặt các tệp {đường dẫn viết bằng '/': nội dung} vào đó."""
        self.thu_muc(noi_la)
        for rel, nd in tep.items():
            p = os.path.join(noi_la, *rel.split('/'))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'wb') as f:
                f.write(nd)

    @staticmethod
    def doc(p):
        with open(p, encoding='utf-8') as f:
            return f.read()

    # ---------- ocr_lop, giu_chung ----------
    def test_ocr_lop_tu_so_muc_luc_va_so_phien_ban(self):
        from thienkhu import ocr
        db = self.so_tam()
        self.thay(ocr, 'TOI_DA_ANH', 64)                                          # tệp quá cỡ: OCR không đọc nên không bao giờ có chữ nhớ
        n = self.ten
        tai = {'Chung/%s/Phieu can.png' % n: ('chung', b'b7d thuong png'),
               'Chung/%s/Hop dong.PDF' % n: ('chung', b'b7d thuong pdf'),
               'Luu-tru/Mat/%s/scan.png' % n: ('mat', b'b7d kho mat'),
               'Chung/%s/khu mat.jpg' % n: ('mat', b'b7d khu mat'),
               'Nhan-vien/An/%s/Mật khẩu B7.tif' % n: ('rieng', b'b7d ten bi mat'),
               'Chung/%s/van ban.docx' % n: ('chung', b'b7d khong phai anh'),
               'Chung/%s/to qua.png' % n: ('chung', b'x' * 65)}
        for rel, (_khu, nd) in tai.items():
            self.tao(rel, nd)
        sha = {rel: hashlib.sha256(nd).hexdigest() for rel, (_khu, nd) in tai.items()}
        self.ghi_so(db, [(_rel(rel), khu) for rel, (khu, _nd) in tai.items()] + [(_rel('Chung/%s/da xoa.png' % n), 'chung')])
        phieu = 'Chung/%s/Phieu can.png' % n
        sx, sy = hashlib.sha256(b'b7d drive thuong').hexdigest(), hashlib.sha256(b'b7d drive bi mat').hexdigest()
        self.so_mau({'v': 1, 'tep': {
            'FileIdB7dThuong01': {'mat': 0, 'kt': None, 'ban': [_ban(sx, 'Luu-tru/_Drive/Ke-toan/a.png')]},
            'FileIdB7dBiMat002': {'mat': 0, 'kt': None, 'ban': [_ban(sy, 'Luu-tru/_Drive/x/a.png', 'Luu-tru/_Drive/x/Mật khẩu B7.png')]},
            'FileIdB7dKhoMat03': {'mat': 0, 'kt': None, 'ban': [_ban(sha[phieu], 'Luu-tru/Mat/b.png')]}}})
        lop = mc.sao_luu.ocr_lop()
        self.assertEqual({k: sorted(v) for k, v in lop.items()}, {
            sha[phieu]: [False, True],                                             # sổ mục lục: chỗ thường; sổ phiên bản: kho mật
            sha['Chung/%s/Hop dong.PDF' % n]: [True],
            sha['Luu-tru/Mat/%s/scan.png' % n]: [False],
            sha['Chung/%s/khu mat.jpg' % n]: [False],
            sha['Nhan-vien/An/%s/Mật khẩu B7.tif' % n]: [False],
            sx: [True],
            sy: [False, True]})                                                     # .docx, tệp quá cỡ, dòng sổ mà tệp đã mất: không có

    def test_ocr_lop_mo_so_chi_doc(self):
        db = self.so_tam()
        self.so_mau({'v': 1, 'tep': {}})
        self.tao('Chung/%s/a.png' % self.ten, b'b7d chi doc')
        self.ghi_so(db, [(_rel('Chung/%s/a.png' % self.ten), 'chung')])
        with open(db, 'rb') as f:
            truoc = f.read()
        self.assertEqual(mc.sao_luu.ocr_lop(), {hashlib.sha256(b'b7d chi doc').hexdigest(): [True]})
        with open(db, 'rb') as f:
            self.assertEqual(f.read(), truoc)                                       # không ghi gì vào sổ
        self.assertEqual(os.listdir(os.path.dirname(db)), ['muc-luc.db'])          # không tạo tệp nào cạnh sổ
        os.remove(db)
        with self.assertRaises(sqlite3.Error):
            mc.sao_luu.ocr_lop()                                                    # chưa có sổ: ném lỗi
        self.assertFalse(os.path.exists(db))                                        # và không tạo sổ
        rac = b'day khong phai sqlite ' * 8
        with open(db, 'wb') as f:
            f.write(rac)
        with self.assertRaises(sqlite3.Error):
            mc.sao_luu.ocr_lop()                                                    # sổ đọc không được: ném lỗi
        with open(db, 'rb') as f:
            self.assertEqual(f.read(), rac)

    def test_ocr_lop_bam_lai_chi_khi_tep_doi(self):
        db = self.so_tam()
        self.so_mau({'v': 1, 'tep': {}})
        a = self.tao('Chung/%s/a.png' % self.ten, b'b7d noi dung a')
        b = self.tao('Chung/%s/b.pdf' % self.ten, b'b7d noi dung b')
        self.ghi_so(db, [(_rel('Chung/%s/a.png' % self.ten), 'chung'), (_rel('Chung/%s/b.pdf' % self.ten), 'chung')])
        goc, dem = hashlib.sha256, []

        def bam(*x, **kw):
            dem.append(1)
            return goc(*x, **kw)
        self.thay(hashlib, 'sha256', bam)
        mc.sao_luu.ocr_lop()
        self.assertEqual(len(dem), 2)
        mc.sao_luu.ocr_lop()
        self.assertEqual(len(dem), 2)                                               # tệp không đổi: không băm lại
        with open(a, 'wb') as f:
            f.write(b'b7d noi dung a, ban moi')
        lop = mc.sao_luu.ocr_lop()
        self.assertEqual(len(dem), 3)                                               # đổi nội dung (và cỡ): băm lại đúng tệp đó
        self.assertIn(goc(b'b7d noi dung a, ban moi').hexdigest(), lop)
        self.assertNotIn(goc(b'b7d noi dung a').hexdigest(), lop)
        st = os.stat(b)
        os.utime(b, (st.st_atime, st.st_mtime + 100))
        mc.sao_luu.ocr_lop()
        self.assertEqual(len(dem), 4)                                               # chỉ đổi giờ sửa: cũng băm lại
        from thienkhu import phien_ban

        def khoa(p):
            raise PermissionError('giả: tệp đang bị khoá')
        self.thay(phien_ban, 'sha256', khoa)
        mc.sao_luu.ocr_lop()                                                        # tệp không đổi: dùng mã băm đã nhớ, không cần đọc lại
        os.utime(b, (st.st_atime, st.st_mtime + 200))
        with self.assertRaises(OSError):
            mc.sao_luu.ocr_lop()                                                    # tệp còn mà đọc không được: ném lỗi, không coi là không rõ nguồn

    def test_giu_chung(self):
        g = mc.sao_luu.giu_chung
        s1, s2 = 'a' * 64, 'b' * 64

        def k(s):
            return s + '-3-0a1b2c3d'
        self.assertFalse(g({}, k(s1)))                                              # không rõ nguồn
        self.assertFalse(g({s1: []}, k(s1)))
        self.assertFalse(g({s1: [True, False]}, k(s1)))                             # một tài liệu có nội dung đó không được chép
        self.assertTrue(g({s1: [True]}, k(s1)))
        self.assertTrue(g({s1: [True, True]}, k(s1)))
        self.assertFalse(g({s1: [True]}, k(s2)))
        self.assertTrue(g({s1: [True], s2: [False]}, k(s1)))
        self.assertFalse(g({s1: [True], s2: [False]}, k(s2)))
        self.assertIs(g({s1: [True]}, k(s1)), True)
        self.assertIs(g({s1: [True, False]}, k(s1)), False)

    # ---------- truoc_chep ----------
    def test_truoc_chep_khong_co_gi_de_xep(self):
        from thienkhu import ocr
        db = self.dung(co_muc=False)
        dem = []
        self.thay(mc.sao_luu, 'ocr_lop', lambda: dem.append(1) or {})
        self.assertEqual(mc.sao_luu.truoc_chep(), (CHUP_0, []))                    # thư mục nhớ chưa có hay trống: không có lời về chữ nhớ
        self.assertEqual((self.goi['co_muc'], self.goi['xep'], dem), (1, [], []))  # không lập bảng, không băm, không xếp
        self.thay(ocr, 'NHO', None)                                                 # chỉ nhớ trong bộ nhớ: không cả hỏi thư mục nhớ
        self.assertEqual(mc.sao_luu.truoc_chep(), (CHUP_0, []))
        self.assertEqual((self.goi['co_muc'], self.goi['xep'], dem), (1, [], []))
        os.remove(db)
        self.assertEqual(mc.sao_luu.truoc_chep(), ('chưa có sổ mục lục', []))
        self.assertEqual((self.goi['emit'], self.goi['notify'], self.goi['logerr']), ([], [], 0))

    def test_truoc_chep_chua_co_so_thi_bo_ca_thu_muc_nho(self):
        db = self.dung(so=False)
        dem = []
        self.thay(mc.sao_luu, 'ocr_lop', lambda: dem.append(1) or {})
        self.assertEqual(mc.sao_luu.truoc_chep(), (LOI_CHUA_SO + '; chưa có sổ mục lục', [OCR_NHO_REL]))
        self.assertEqual((self.goi['xep'], dem), ([], []))                          # thiếu sổ: không chuyển gì
        self.assertFalse(os.path.exists(db))                                        # và không tạo sổ
        self.ghi_so(db, [])                                                         # sổ đã có: lượt sau xếp bình thường, không bỏ gì
        self.assertEqual(mc.sao_luu.truoc_chep(), ('đã xếp chữ nhớ OCR (giữ 0, chuyển 0 sang chỗ không chép); ' + CHUP_0, []))
        self.assertEqual((len(self.goi['xep']), dem), (1, [1]))
        self.assertEqual((self.goi['emit'], self.goi['notify'], self.goi['logerr']), ([], [], 0))

    def test_truoc_chep_xep_xong_khong_co_tep_la(self):
        lop = {'a' * 64: [True], 'b' * 64: [True, False]}
        self.thay(mc.sao_luu, 'ocr_lop', lambda: lop)
        kq = {'giu': 2, 'chuyen': 3, 'xoa_hong': 0, 'la': [], 'da_doi': 0}
        self.dung(xep=lambda g, noi_la: dict(kq))
        self.assertEqual(mc.sao_luu.truoc_chep(), ('đã xếp chữ nhớ OCR (giữ 2, chuyển 3 sang chỗ không chép); ' + CHUP_0, []))
        (g, noi_la), = self.goi['xep']
        self.assertEqual([g(s * 64 + '-3-0a1b2c3d') for s in 'abc'], [True, False, False])   # luật giữ là giu_chung trên bảng của lượt này
        self.assertEqual(os.path.dirname(noi_la), os.path.join(KHO, '_DAU-NAO', 'Cho-xoa'))
        self.assertRegex(os.path.basename(noi_la), r'^ocr-nho-la-\d{8}-\d{6}$')
        self.assertFalse(os.path.exists(noi_la))                                   # không có tệp lạ: không tạo gì ở Cho-xoa
        kq['xoa_hong'] = 1
        self.assertEqual(mc.sao_luu.truoc_chep(), ('đã xếp chữ nhớ OCR (giữ 2, chuyển 3 sang chỗ không chép); xoá 1 tệp nhớ hỏng; ' + CHUP_0, []))
        self.assertEqual((self.goi['emit'], self.goi['notify'], self.goi['logerr']), ([], [], 0))   # không có dòng nhật ký nào về chữ nhớ

    def test_truoc_chep_doi_tep_la_sang_cho_xoa(self):
        self.thay(mc.sao_luu, 'ocr_lop', lambda: {})
        la = {'ab/ghi-chu B7D.txt': b'tep la mot', 'thu-muc-la B7D/con/x.json': b'{"chu": "tep la hai"}'}

        def xep(g, noi_la):
            self.doi_la(noi_la, la)
            return {'giu': 1, 'chuyen': 0, 'xoa_hong': 1, 'la': ['ab/ghi-chu B7D.txt', 'thu-muc-la B7D'], 'da_doi': 2}
        self.dung(xep=xep)
        chu, bo = mc.sao_luu.truoc_chep()
        self.assertEqual(bo, [])                                                    # đã dời xong: lượt này không phải bỏ gì
        self.assertEqual(chu, 'đã xếp chữ nhớ OCR (giữ 1, chuyển 0 sang chỗ không chép); đã dời 2 tệp lạ sang Cho-xoa (không xoá); '
                              'xoá 1 tệp nhớ hỏng; ' + CHUP_0)
        noi_la = self.goi['xep'][0][1]
        self.assertTrue(noi_la.startswith(os.path.join(KHO, '_DAU-NAO', 'Cho-xoa', 'ocr-nho-la-')))
        self.assertEqual(self.doc(os.path.join(noi_la, 'LY-DO.txt')).strip(), LY_DO)
        self.assertEqual(sorted(os.listdir(noi_la)), ['LY-DO.txt', 'ab', 'thu-muc-la B7D'])   # máy chủ chỉ thêm tệp lý do
        for rel, nd in la.items():
            with open(os.path.join(noi_la, *rel.split('/')), 'rb') as f:
                self.assertEqual(f.read(), nd)                                      # tệp lạ còn nguyên
        self.assertEqual(self.goi['emit'], [('backup', NK_XONG % (2, os.path.basename(noi_la)))])   # đúng một dòng nhật ký sự kiện
        self.assertEqual(self.goi['notify'], [])                                    # không phải cảnh báo gửi người điều hành
        for ten in ('ghi-chu', 'B7D', 'x.json'):
            self.assertNotIn(ten, chu + self.goi['emit'][0][1])                      # lời và nhật ký không có tên tệp lạ

    def test_truoc_chep_doi_do_dang_van_ghi_ly_do(self):
        self.thay(mc.sao_luu, 'ocr_lop', lambda: {})

        def xep(g, noi_la):
            self.doi_la(noi_la, {'da-doi B7D.txt': b'da doi truoc khi loi'})
            raise OSError('giả: tệp lạ thứ hai đang mở, không dời được')
        self.dung(xep=xep)
        self.assertEqual(mc.sao_luu.truoc_chep(), (LOI_XEP + '; ' + CHUP_0, [OCR_NHO_REL]))   # thất bại thì đóng
        noi_la = self.goi['xep'][0][1]
        self.assertEqual(self.doc(os.path.join(noi_la, 'LY-DO.txt')).strip(), LY_DO + LY_DO_DO_DANG)
        self.assertEqual(sorted(os.listdir(noi_la)), ['LY-DO.txt', 'da-doi B7D.txt'])
        with open(os.path.join(noi_la, 'da-doi B7D.txt'), 'rb') as f:
            self.assertEqual(f.read(), b'da doi truoc khi loi')                     # tệp đã dời ở lại, không dời ngược, không xoá
        self.assertEqual(self.goi['emit'], [('backup', NK_DO_DANG % os.path.basename(noi_la))])
        self.assertEqual(self.goi['notify'], [])
        self.assertGreaterEqual(self.goi['logerr'], 1)

    def test_truoc_chep_tep_ly_do_khong_ghi_de(self):
        self.thay(mc.sao_luu, 'ocr_lop', lambda: {})
        co_san = {}

        def xep(g, noi_la):
            self.doi_la(noi_la, co_san)
            return {'giu': 0, 'chuyen': 0, 'xoa_hong': 0, 'la': sorted(co_san), 'da_doi': len(co_san)}
        self.dung(xep=xep)
        co_san['LY-DO.txt'] = b'noi dung rieng cua mot tep la'                     # một tệp lạ vừa dời có đúng tên tệp lý do
        chu, bo = mc.sao_luu.truoc_chep()
        self.assertEqual(bo, [])
        self.assertIn('đã dời 1 tệp lạ sang Cho-xoa (không xoá)', chu)
        noi_la = self.goi['xep'][-1][1]
        with open(os.path.join(noi_la, 'LY-DO.txt'), 'rb') as f:
            self.assertEqual(f.read(), co_san['LY-DO.txt'])                         # giữ nguyên
        self.assertEqual(self.doc(os.path.join(noi_la, 'LY-DO-2.txt')).strip(), LY_DO)
        shutil.rmtree(noi_la)
        co_san['LY-DO-2.txt'] = b'tep la thu hai'
        self.assertEqual(mc.sao_luu.truoc_chep()[1], [])
        noi_la = self.goi['xep'][-1][1]
        for ten in ('LY-DO.txt', 'LY-DO-2.txt'):
            with open(os.path.join(noi_la, ten), 'rb') as f:
                self.assertEqual(f.read(), co_san[ten])
        self.assertEqual(self.doc(os.path.join(noi_la, 'LY-DO-3.txt')).strip(), LY_DO)
        self.assertEqual(sorted(os.listdir(noi_la)), ['LY-DO-2.txt', 'LY-DO-3.txt', 'LY-DO.txt'])

    def test_truoc_chep_moi_loi_thi_that_bai_thi_dong(self):
        def doi_mot(g, noi_la):
            self.doi_la(noi_la, {'la B7D.txt': b'tep la'})
            return {'giu': 0, 'chuyen': 0, 'xoa_hong': 0, 'la': ['la B7D.txt'], 'da_doi': 1}
        for ca, lop, co, xep in (('ocr_lop ném lỗi', _hong, True, None),
                                 ('co_muc ném lỗi', None, _hong, None),
                                 ('ocr.xep ném lỗi', None, True, _hong),
                                 ('ocr.xep trả về sai dạng', None, True, lambda g, noi_la: None),
                                 ('ocr.xep thiếu số', None, True, lambda g, noi_la: {'giu': 1}),
                                 ('ghi nhật ký sự kiện hỏng', None, True, doi_mot),
                                 ('ghi tệp lý do hỏng', None, True, doi_mot)):
            with self.subTest(ca):
                self.thay(mc.sao_luu, 'ocr_lop', lop or (lambda: {}))
                self.dung(co_muc=co, xep=xep)
                if ca == 'ghi nhật ký sự kiện hỏng':
                    self.dat_tam('emit', lambda loai, chu, **kw: (self.goi['emit'].append((loai, chu)), _hong()))

                def mo(p, *a, **kw):
                    if os.path.basename(str(p)).upper().startswith('LY-DO'):
                        raise PermissionError('giả: không ghi được tệp lý do')
                    return builtins.open(p, *a, **kw)
                if ca == 'ghi tệp lý do hỏng':
                    from thienkhu import ghi_an_toan as gat
                    self.thay(gat, 'open', mo)                 # tệp lý do ghi qua ghi an toàn (B22): tệp tạm mang tên LY-DO...*.dang-ghi.tmp
                kq = mc.sao_luu.truoc_chep()
                self.assertEqual(kq, (LOI_XEP + '; ' + CHUP_0, [OCR_NHO_REL]))
                self.assertGreaterEqual(self.goi['logerr'], 1)
                self.assertEqual(self.goi['notify'], [])
                noi_la = self.goi['xep'][-1][1] if self.goi['xep'] else None
                if xep is doi_mot:
                    with open(os.path.join(noi_la, 'la B7D.txt'), 'rb') as f:
                        self.assertEqual(f.read(), b'tep la')                        # tệp lạ còn nguyên
                    ly_do = sorted(x for x in os.listdir(noi_la) if x.startswith('LY-DO'))
                    self.assertEqual(ly_do, [] if ca == 'ghi tệp lý do hỏng' else ['LY-DO.txt'])   # không ghi lý do hai lần
                    self.assertEqual(len(self.goi['emit']), 1 if ca == 'ghi tệp lý do hỏng' else 2)
                    self.assertTrue(all(loai == 'backup' and os.path.basename(noi_la) in chu and 'B7D' not in chu
                                        for loai, chu in self.goi['emit']))
                    if ca == 'ghi nhật ký sự kiện hỏng':
                        self.assertEqual(self.goi['emit'][0], ('backup', NK_XONG % (1, os.path.basename(noi_la))))
                else:
                    self.assertEqual(self.goi['emit'], [])
                    self.assertTrue(noi_la is None or not os.path.exists(noi_la))
                if noi_la:
                    shutil.rmtree(noi_la, True)                                     # ca sau trong cùng giây có cùng tên thư mục

    def test_truoc_chep_khong_bao_gio_nem_loi(self):
        self.thay(mc.sao_luu, 'ocr_lop', lambda: {})
        self.dung()
        self.thay(tai_lieu, 'chup', _hong)                                          # chụp sổ hỏng: vẫn xếp chữ nhớ, lời chụp như cũ
        self.assertEqual(mc.sao_luu.truoc_chep(), ('đã xếp chữ nhớ OCR (giữ 0, chuyển 0 sang chỗ không chép); '
                                                   'chưa chụp được sổ mục lục, xem server.log', []))
        self.assertGreaterEqual(self.goi['logerr'], 1)

        def doi_roi_hong(g, noi_la):
            self.doi_la(noi_la, {'la B7D.txt': b'tep la'})
            raise OSError('giả: dời dở dang')
        for ca, lop, co, xep in (('ocr_lop ném lỗi', _hong, True, None),
                                 ('ocr.xep ném lỗi', None, True, _hong),
                                 ('co_muc ném lỗi', None, _hong, None),
                                 ('dời dở dang, nhật ký sự kiện cũng hỏng', None, True, doi_roi_hong)):
            with self.subTest(ca):
                self.thay(mc.sao_luu, 'ocr_lop', lop or (lambda: {}))
                self.dung(co_muc=co, xep=xep)
                self.dat_tam('logerr', _hong)                                       # logerr cũng hỏng
                self.dat_tam('emit', _hong)
                self.assertEqual(mc.sao_luu.truoc_chep(), (LOI_XEP + '; chưa chụp được sổ mục lục, xem server.log', [OCR_NHO_REL]))

    # ---------- Nhật ký không mang đường dẫn tài liệu (rà an ninh T036, N-AN-1) ----------
    def nhat_ky_that(self):
        """Thay logerr bằng bản ghi lại đúng những gì logerr() thật đưa vào nhật ký (thienkhu/vong.py ghi_loi): traceback.format_exc() vào
        server.log, và 'loại: lời' giữ trong LOI rồi 160 ký tự đầu lên mục Cần để ý. Trả danh sách chuỗi đã ghi."""
        ghi = []

        def logerr_gia():
            loai, gt, _tb = sys.exc_info()
            ghi.append(traceback.format_exc())
            ghi.append(('%s: %s' % (loai.__name__, gt)) if loai else 'lỗi không rõ')
        self.dat_tam('logerr', logerr_gia)
        return ghi

    def khong_mang_ten(self, chuoi, tep):
        """Không chuỗi nào có tên tệp, tên thư mục tài liệu hay đường dẫn kho, kể cả dạng repr của lời OSError ('\\' thành '\\\\')."""
        cam = {KHO, os.path.join('Luu-tru', 'Mat'), 'Mật khẩu'}
        for p in tep:
            cam |= {p, os.path.basename(p), os.path.dirname(p), os.path.basename(os.path.dirname(p))}
        cam |= {x.replace('\\', '\\\\') for x in cam}
        for s in chuoi:
            for x in cam:
                self.assertNotIn(x, s)
            self.assertNotIn('None -> None', s)                                    # bỏ đường dẫn cho sạch, không để lại chỗ trống
            self.assertFalse(s.rstrip().endswith(': None'), s)

    def test_loi_doc_tai_lieu_kin_khong_dua_duong_dan_vao_nhat_ky(self):
        n = self.ten
        mat_rel, bm_rel = 'Luu-tru/Mat/%s/Hop dong mat B7D.png' % n, 'Nhan-vien/An/%s/Mật khẩu B7D.pdf' % n
        mat, bm = self.tao(mat_rel, b'b7d an ninh kho mat'), self.tao(bm_rel, b'b7d an ninh ten bi mat')
        self.so_mau({'v': 1, 'tep': {}})
        goc_open, hong = builtins.open, {}

        def mo(p, *a, **kw):
            """open() như thật, trừ tệp đang giả hỏng: mở thì ném đúng lỗi open() của Python (có đường dẫn đầy đủ), hay mở được mà đọc lỗi."""
            loi = hong.get(os.path.normcase(os.path.abspath(p))) if isinstance(p, str) else None
            if loi and loi[0] == 'mo':
                raise loi[1]
            f = goc_open(p, *a, **kw)
            if loi:
                f.close()
                return _TepDocHong(loi[1])
            return f
        self.thay(builtins, 'open', mo)
        for ca, p, cach, loi in (('mở tài liệu kho mật bị từ chối', mat, 'mo', PermissionError(errno.EACCES, 'Permission denied', mat)),
                                 ('đọc tài liệu tên giống bí mật lỗi', bm, 'doc', OSError(errno.EIO, 'Input/output error', bm)),
                                 ('lỗi khác loại mà lời có đường dẫn', bm, 'doc', ValueError('không đọc được ' + bm))):
            with self.subTest(ca):
                db = self.dung()
                self.ghi_so(db, [(_rel(mat_rel), 'mat'), (_rel(bm_rel), 'rieng')])
                ghi = self.nhat_ky_that()
                hong.clear()
                hong[os.path.normcase(os.path.abspath(p))] = (cach, loi)
                with self.assertRaises(OSError) as cm:
                    mc.sao_luu.ocr_lop()                                            # vẫn ném lỗi (thất bại thì đóng), nhưng không mang đường dẫn
                self.assertIsNone(cm.exception.filename)
                self.assertTrue(cm.exception.__suppress_context__)                  # lỗi gốc có đường dẫn không đi kèm khi in
                if isinstance(loi, OSError):
                    self.assertEqual(cm.exception.errno, loi.errno)                 # giữ loại lỗi và errno để còn biết vì sao
                kq = mc.sao_luu.truoc_chep()
                self.assertEqual(kq, (LOI_XEP + '; ' + CHUP_0, [OCR_NHO_REL]))     # lượt này bỏ cả thư mục chữ nhớ
                self.assertTrue(ghi)                                                # lỗi vẫn được ghi, chỉ không có tên
                self.assertIn(('%s: [Errno %d] ' % (type(loi).__name__, loi.errno) if isinstance(loi, OSError) else 'OSError: ')
                              + 'không băm được một tài liệu trong sổ mục lục' + ('' if isinstance(loi, OSError) else ' (ValueError)'), ghi)
                self.khong_mang_ten([str(cm.exception), kq[0]] + ghi + [c for _l, c in self.goi['emit']] + self.goi['notify'], [mat, bm])
                hong.clear()

    def test_loi_tu_phan_khac_khong_dua_duong_dan_vao_nhat_ky(self):
        mat = os.path.join(KHO, 'Luu-tru', 'Mat', self.ten, 'Hop dong mat B7D.png')        # chỉ là chữ trong lời lỗi giả, không cần tệp
        bm = os.path.join(KHO, 'Nhan-vien', 'An', self.ten, 'Mật khẩu B7D.pdf')
        self.thay(mc.sao_luu, 'ocr_lop', lambda: {})

        def xep_hong(g, noi_la):
            raise PermissionError(errno.EACCES, 'Permission denied', mat)

        def xep_noi(g, noi_la):
            try:
                raise FileNotFoundError(errno.ENOENT, 'No such file or directory', bm)
            except OSError:
                raise RuntimeError('giả: lỗi sau khi xử lý lỗi trước')              # lỗi trước (có đường dẫn) nằm trong chuỗi lỗi

        def chup_hong(*a, **kw):
            raise OSError(errno.EACCES, 'Permission denied', mat, None, bm)          # đủ hai đường dẫn như lỗi os.replace

        for ca, xep, chup, mong in (('ocr.xep ném lỗi có đường dẫn', xep_hong, None, (LOI_XEP + '; ' + CHUP_0, [OCR_NHO_REL])),
                                    ('lỗi nối sau lỗi có đường dẫn', xep_noi, None, (LOI_XEP + '; ' + CHUP_0, [OCR_NHO_REL])),
                                    ('chụp sổ ném lỗi có đường dẫn', None, chup_hong,
                                     ('đã xếp chữ nhớ OCR (giữ 0, chuyển 0 sang chỗ không chép); chưa chụp được sổ mục lục, xem server.log', []))):
            with self.subTest(ca):
                self.dung(xep=xep)
                ghi = self.nhat_ky_that()
                if chup:
                    self.thay(tai_lieu, 'chup', chup)
                kq = mc.sao_luu.truoc_chep()
                self.assertEqual(kq, mong)
                self.assertTrue(ghi)
                if xep is xep_hong:
                    self.assertIn('PermissionError: [Errno 13] Permission denied', ghi)   # còn loại lỗi và errno, không còn đường dẫn
                if xep is xep_noi:
                    self.assertIn('FileNotFoundError: [Errno 2] No such file or directory\n', ghi[0])   # lỗi trước trong chuỗi cũng sạch
                self.khong_mang_ten([kq[0]] + ghi + [c for _l, c in self.goi['emit']] + self.goi['notify'], [mat, bm])
