# -*- coding: utf-8 -*-
"""Phần máy chủ của việc giữ chữ OCR đã nhớ khỏi bản sao lưu khi tài liệu gốc không được chép (may_chu/sao_luu.py, may_chu/tai_lieu.py).

- kin_ocr: chữ đọc từ một tệp thuộc loại không được chép không (kho mật, tên giống bí mật, bản chép của sổ phiên bản Drive, tệp ngoài kho).
- Hai cửa máy chủ đặt cho thienkhu/ocr.py: NHO_KIN (ngăn kín) và KIN (gọi kin_ocr).

Tên chỉ có sau bản sửa (mc.sao_luu.kin_ocr, ocr.NHO_KIN, ocr.KIN...) chỉ dùng trong thân bài, để tệp vẫn nhập được trên bản chưa sửa (bộ chạy nhập mọi
tệp test_*.py trước khi chọn lớp). Mọi thứ bài tạo trong kho tạm chung được dọn khi xong bài.
"""
from khung import *  # noqa: F401,F403

_THIEU = object()


def _hong(*a, **k):
    raise RuntimeError('giả: hỏng')


def _ban(sha, *kho):
    """Một phiên bản trong sổ phiên bản Drive (định dạng ở thienkhu/phien_ban.py), có một chỗ trong kho cho mỗi đường dẫn kho."""
    return {'n': 1, 'sha': sha, 'sha_chu': '', 'luc': 0, 'thay': 0, 'tep': 'Luu-tru\\_Drive-ban\\%s\\%s.png' % (sha[:2], sha), 'ten': 'a.png',
            'o': [{'tu': 1, 'drive': 'Drive-mau/a.png', 'kho': k, 'tt': ''} for k in kho]}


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

    def test_khac_hoa_thuong_voi_kho_van_la_trong_kho(self):
        hoa, thuong = KHO.upper(), KHO.lower()
        self.assertNotEqual(hoa, KHO)
        self.assertTrue(mc.sao_luu.kin_ocr(os.path.join(hoa, 'LUU-TRU', 'MAT', 'A.PNG')))              # kho mật chỉ có nghĩa ở trong kho
        self.assertTrue(mc.sao_luu.kin_ocr(os.path.join(thuong, 'luu-tru', 'mat', 'a.png')))
        self.assertFalse(mc.sao_luu.kin_ocr(os.path.join(hoa, 'CHUNG', 'A.PNG')))
        self.assertTrue(mc.sao_luu.kin_ocr(os.path.join(KHO, 'Chung', '..', 'Luu-tru', 'Mat', 'a.png')))   # '..' về đúng chỗ

    def test_ngoai_kho_chi_xet_ten(self):
        ngoai = os.path.join(TMP, 'ngoai-kho-b7')
        self.assertFalse(mc.sao_luu.kin_ocr(os.path.join(ngoai, 'Luu-tru', 'Mat', 'a.png')))    # không phải kho mật của kho
        self.assertFalse(mc.sao_luu.kin_ocr(os.path.join(ngoai, 'a.png')))
        self.assertTrue(mc.sao_luu.kin_ocr(os.path.join(ngoai, 'Mật khẩu B7.png')))
        self.assertTrue(mc.sao_luu.kin_ocr(os.path.join(ngoai, 'mat khau', 'a.png')))

    def test_khac_o_dia_la_ngoai_kho(self):
        self.assertEqual(KHO[1], ':')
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
            'FileIdB7Thuong001': {'mat': 0, 'kt': None, 'ban': [_ban(sa, 'Luu-tru\\_Drive\\Ke-toan\\Phieu can.png', 'Luu-tru\\_Drive\\Chung\\Phieu.png')]},
            'FileIdB7BiMat0002': {'mat': 0, 'kt': None, 'ban': [_ban(sb, 'Luu-tru\\_Drive\\x\\Phieu.png', 'Luu-tru\\_Drive\\x\\Mật khẩu B7.png')]},
            'FileIdB7HaiTep003': {'mat': 0, 'kt': None, 'ban': [_ban(sc, 'Luu-tru\\_Drive\\Chung\\c.png')]},
            'FileIdB7HaiTep004': {'mat': 0, 'kt': None, 'ban': [_ban(sa, 'Luu-tru\\_Drive\\Chung\\a2.png'), _ban(sc, 'Luu-tru\\Mat\\c.png')]},
            'FileIdB7SoHong005': {'mat': 0, 'kt': None, 'ban': [_ban(se, 'Luu-tru\\_Drive\\Chung\\e.png'),
                                                                dict(_ban(sf, 'Luu-tru\\_Drive\\Chung\\f.png'), o=[{'tu': 1}])]},
        }})

        def chep(sha, duoi='.png', hoa=False):
            p = os.path.join(KHO, 'Luu-tru', '_Drive-ban', sha[:2], sha + duoi)
            return mc.sao_luu.kin_ocr(p.upper() if hoa else p)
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
        self.so_mau({'v': 1, 'tep': {'FileIdB7SoLoi0001': {'mat': 0, 'kt': None, 'ban': [_ban(sa, 'Chung\\a.png')]}}})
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
