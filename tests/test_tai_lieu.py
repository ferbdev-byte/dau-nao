# -*- coding: utf-8 -*-
"""Tài liệu: quầy tài liệu, kho tài liệu sạch, xếp tài liệu, chốt ngày và sửa lá nhỏ.

Chạy cùng mọi kiểm thử khác: python van-phong/test_server.py (hay chỉ file này: python van-phong/test_server.py test_tai_lieu)."""
from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
import re


def keo(kho, *phan, ban=True):
    """B43: file người dùng chỉ tới máy chủ qua bản kéo Drive (Luu-tru\\_Drive\\Cong-ty\\...). Ghi sổ Drive (nguồn Cong-ty) và, khi phan[0] là
    tên bàn, tạo Nhan-vien\\<bàn> để thư mục con mang tên bàn có chủ. Trả về đường tới phan trong bản kéo."""
    viet(os.path.join(kho, tai_lieu.LUU_TRU, tai_lieu.DRIVE_GOC, tai_lieu.DRIVE_SO), json.dumps({'v': 1, 'ghim': {}, 'nguon': [{'dich': 'Cong-ty'}]}))
    if ban and phan:
        os.makedirs(os.path.join(kho, 'Nhan-vien', phan[0]), exist_ok=True)
    return os.path.join(kho, tai_lieu.LUU_TRU, tai_lieu.DRIVE_GOC, 'Cong-ty', *phan)


def chung_drive(test, *ten):
    """B43 thay thư mục Chung: thư mục chung của công ty trên Drive (cau-hinh drive_chung), mọi bàn thấy."""
    cu = tai_lieu.DRIVE_CHUNG
    tai_lieu.DRIVE_CHUNG = lambda: list(ten)
    test.addCleanup(setattr, tai_lieu, 'DRIVE_CHUNG', cu)


class TaiLieuBoTamBanViec(unittest.TestCase):
    def test_bo_qua_dung_mau_tam_ban_viec(self):
        """Tạm của Bàn Việc <tên>.<pid>[.<n>].tram (máy nhân viên tắt ngang giữa lúc ghi) không vào sổ mục lục; tên .tram khác mẫu thì vẫn
        là tệp thường, như quet.skip_file và phòng Sổ Sách (B22, review B v3 NÊN SỬA 1)."""
        from thienkhu import tai_lieu as tl
        for t in ('Hop dong.docx.4242.tram', 'Bao gia.xlsx.4242.3.tram', 'Bao gia.XLSX.17.2.TRAM'):
            self.assertTrue(tl._bo_tep(t), t)
        for t in ('ghi-chu.tram', 'bao-gia.12a.tram', 'x.4242..tram'):
            self.assertFalse(tl._bo_tep(t), t)
        kho = tempfile.mkdtemp(prefix='tl-tram-', dir=TMP)
        for t in ('Bao gia.xlsx', 'Bao gia.xlsx.4242.3.tram', 'ghi-chu.tram'):
            viet(keo(kho, 'An', 'Thu muc con', t), 'x')
        self.assertEqual(sorted(os.path.basename(r) for r, _khu, _chu in tl._liet_ke(kho)), ['Bao gia.xlsx', 'ghi-chu.tram'])


class TaiLieuSoDriveHong(unittest.TestCase):
    """Sổ Drive (Luu-tru\\_Drive\\_so.json, hạng Q) đọc qua doc_json ở mục lục và kho tri thức (FR-037, bất biến 28; review M v2 PHẢI SỬA 3):
    sổ hỏng có .bak tốt thì vẫn thấy đúng thư mục Drive, giữ dòng mục lục; hỏng không .bak thì không xoá dòng Drive nào và có báo."""

    def setUp(self):
        from thienkhu import ghi_an_toan as gat, tai_lieu as tl, tri_thuc as tri
        self.gat, self.tl, self.tri = gat, tl, tri
        self.kho = tempfile.mkdtemp(prefix='tl-so-drive-', dir=TMP)
        self.db = os.path.join(self.kho, 'muc-luc.db')
        goc = os.path.join(self.kho, tl.LUU_TRU, tl.DRIVE_GOC)
        self.so = os.path.join(goc, tl.DRIVE_SO)
        self.rel = os.path.join(tl.LUU_TRU, tl.DRIVE_GOC, 'Tai lieu', 'Hop dong 01.txt')
        viet(os.path.join(self.kho, self.rel), 'hợp đồng mẫu ' * 20)
        cu = dict(gat._BAO)
        self.addCleanup(gat._BAO.update, cu)
        self.bao = []
        gat.dat_bao(self.bao.append)
        gat._da_bao.clear()
        for _ in range(2):        # lần ghi thứ hai làm .bak từ bản đầu
            gat.ghi_json(self.so, {'nguon': [{'dich': 'Tai lieu'}], 'lan': {'luc': 100, 'ma': 0}, 'xong': 100}, bak=True, ma_hoa='utf-8')
        self.tl.quet(self.kho, self.db)
        self.assertEqual(self.dong_drive(), [self.rel])

    def dong_drive(self):
        c = self.tl.mo(self.db)
        try:
            return [r[0] for r in c.execute("SELECT duong FROM tl WHERE khu='drive'")]
        finally:
            c.close()

    def lam_hong(self, b):
        with open(self.so, 'wb') as f:
            f.write(b)

    def test_so_hong_co_bak_thi_giu_dong_va_thu_muc(self):
        self.lam_hong(b'{"nguon": [')
        self.tl.quet(self.kho, self.db)
        self.assertEqual(self.dong_drive(), [self.rel])
        self.assertEqual(self.tl.drive_thu_muc(self.kho), ['Tai lieu'])
        self.lam_hong(b'')
        self.assertEqual(self.tri.du_lieu(self.kho), {'keo': 100.0, 'ma': 0, 'xong': 100.0})
        self.assertIn('lay_bak', [b['loai'] for b in self.bao])

    def test_so_hong_khong_bak_thi_khong_xoa_dong_va_bao(self):
        os.remove(self.so + '.bak')
        self.lam_hong(b'\x00\x00 hong')
        self.tl.quet(self.kho, self.db)
        self.assertEqual(self.dong_drive(), [self.rel])                     # không biết thư mục Drive nào: giữ dòng cũ, không gạch
        self.assertEqual(self.tl._liet_ke_mot(self.kho, self.rel), [])
        self.assertEqual([b['loai'] for b in self.bao], ['chua_lay_lai'])   # báo một lần, bản hỏng giữ ở _so.json.hong-*
        self.assertEqual(self.tri.du_lieu(self.kho), {'keo': 0.0, 'ma': None, 'xong': 0.0})
        os.remove(self.so)                                                  # không còn sổ (bỏ Drive): dòng Drive được gạch như trước
        self.tl.quet(self.kho, self.db)
        self.assertEqual(self.dong_drive(), [])


class TaiLieuGiaoKhongDe(unittest.TestCase):
    def test_tep_nhan_vien_xuat_hien_luc_chep_thi_khong_bi_de(self):
        """Codex gói 1 mục 1 (T020): giao chọn tên trống rồi mới chép; tệp cùng tên xuất hiện trong lúc chép (Syncthing, nhân viên, lượt giao
        khác) thì máy chủ không thay nó: đặt bằng phép chỉ tạo, trùng thì thử tên kế; tệp của nhân viên giữ nguyên byte."""
        from unittest import mock
        from thienkhu import tai_lieu as tl
        kho = tempfile.mkdtemp(prefix='tl-giao-', dir=TMP)
        viet(os.path.join(kho, 'Chung', 'Hop dong.docx'), 'ban cua kho')
        nhan = os.path.join(kho, 'Nhan-vien', 'An', tl.NHAN)
        cua_nv = os.path.join(nhan, 'Hop dong.docx')
        that = shutil.copyfile

        def chep(a, b, **k):
            if not os.path.exists(cua_nv):
                viet(cua_nv, 'nhan vien vua dat vao')            # xuất hiện sau lúc chọn tên, trước lúc đặt tên cuối
            return that(a, b, **k)
        with mock.patch('shutil.copyfile', chep):
            rel = tl.giao(kho, 'An', {'duong': os.path.join('Chung', 'Hop dong.docx'), 'ten': 'Hop dong.docx'})
        with open(cua_nv, encoding='utf-8') as f:
            self.assertEqual(f.read(), 'nhan vien vua dat vao')
        self.assertEqual(rel, tl.NHAN + '/Hop dong (2).docx')
        with open(os.path.join(nhan, 'Hop dong (2).docx'), encoding='utf-8') as f:
            self.assertEqual(f.read(), 'ban cua kho')
        self.assertEqual(sorted(os.listdir(nhan)), ['Hop dong (2).docx', 'Hop dong.docx'])   # không sót tạm


class QuayTaiLieu(unittest.TestCase):
    """Nhân viên nói một câu, máy chủ tra sổ rồi đưa đúng file về thư mục của họ. B43: giấy tờ của bàn tới máy chủ qua bản kéo Drive,
    kho chung là Luu-tru; Chung và Nhan-vien không vào sổ."""

    def setUp(self):
        self.db_cu, self.nghi_cu, self.claude_cu = srv.TL_DB, srv.dau_nao_nghi, srv.CLAUDE
        srv.TL_DB = os.path.join(tempfile.mkdtemp(dir=TMP), 'muc-luc.db')
        srv.CLAUDE = __file__
        srv.TL_CHO.clear()
        srv.TL_DEM.clear()
        srv.TL_BAO.clear()
        self.dat = []
        self.so = os.path.join(KHO, tai_lieu.LUU_TRU, tai_lieu.DRIVE_GOC, tai_lieu.DRIVE_SO)
        self.so_cu = open(self.so, 'rb').read() if os.path.isfile(self.so) else None
        keo(KHO, 'Binh')
        for rel, text in (('Luu-tru/Hop-dong/a8f3k2zz91.txt', 'HỢP ĐỒNG MUA BÁN SẮT VỤN. Bên bán: ông Nguyễn Văn A, phường Tân Định, Thành phố Hồ Chí Minh. Số 12/HD.'),
                          ('Luu-tru/Hop-dong/x7.txt', 'HỢP ĐỒNG THUÊ KHO. Bên thuê: Công ty Minh Long, phường Bến Nghé.'),
                          ('Luu-tru/Bao-gia/bg.txt', 'Báo giá đồng phế liệu cho công ty Minh Long.'),
                          ('Luu-tru/_Drive/Cong-ty/Binh/Luong/rieng-cua-binh.txt', 'Bảng lương tháng mười của tổ bốc xếp.'),
                          ('Luu-tru/_Drive/Cong-ty/An/cookie-facebook.txt', 'khong duoc vao so'),
                          ('Chung/Claude/ky-nang/thu-kn/SKILL.md', 'ky nang khong phai tai lieu khong duoc vao so'),
                          ('Luu-tru/Hop-dong/q1.txt', 'Hợp đồng vận chuyển với công ty Hải Âu, quận Bình Thạnh.'),
                          ('Luu-tru/Mat/gia-von.txt', 'Bảng giá vốn nội bộ quý bốn, tuyệt mật.'),
                          ('Nhan-vien/An/_hop-thu/viec-moi/v.md', 'viec trong hop thu khong vao so')):
            p = os.path.join(KHO, *rel.split('/'))
            viet(p, text)
            self.dat.append(p)
        srv.tl_quet()

    def tearDown(self):
        srv.TL_DB, srv.dau_nao_nghi, srv.CLAUDE = self.db_cu, self.nghi_cu, self.claude_cu
        srv.TL_CHO.clear()
        srv.TL_DEM.clear()
        shutil.rmtree(os.path.join(KHO, 'Luu-tru'), ignore_errors=True)
        if self.so_cu is not None:
            viet(self.so, '')
            with open(self.so, 'wb') as f:
                f.write(self.so_cu)
        for p in self.dat:
            if os.path.exists(p):
                os.remove(p)
        for n in ('An', 'Binh'):
            shutil.rmtree(os.path.join(KHO, 'Nhan-vien', n, tai_lieu.NHAN), ignore_errors=True)
            for k in (tai_lieu.XIN, tai_lieu.TRA):
                shutil.rmtree(os.path.join(KHO, 'Nhan-vien', n, hop_thu.TEN, k), ignore_errors=True)

    def hoi(self, nguoi, **phieu):
        nha = os.path.join(KHO, 'Nhan-vien', nguoi)
        ma = tram.xin_tai_lieu(nha, phieu.get('hoi'), phieu.get('chon'))
        srv.tl_tick()
        return ma, tram.doc_tra(nha, ma)

    def lay(self, nguoi, hoi):
        """B41: câu tả (không phải nguyên tên file hay số hiệu) thì máy trả danh sách để chọn, kể cả khi chỉ một file khớp; người tìm bấm dòng đầu."""
        ma, j = self.hoi(nguoi, hoi=hoi)
        self.assertEqual(j['tt'], 'chon', j)
        return self.hoi(nguoi, chon=j['ds'][0]['id'])

    def test_go_khong_dau_van_ra_chon_dong_thi_dua(self):
        ma, j = self.lay('An', 'lấy cho em hop dong nguyen van a')
        self.assertEqual(j['tt'], 'da-giao')
        f = os.path.join(KHO, 'Nhan-vien', 'An', *j['file'].split('/'))
        with open(f, encoding='utf-8') as fh:
            self.assertIn('Nguyễn Văn A', fh.read())
        self.assertTrue(os.path.isfile(os.path.join(KHO, 'Luu-tru', 'Hop-dong', 'a8f3k2zz91.txt')))   # bản gốc còn nguyên
        ma, j = self.lay('An', 'hợp đồng phường tân định')                        # tìm theo địa chỉ trong nội dung
        self.assertEqual(j['tt'], 'da-giao')
        self.assertTrue(j['file'].endswith('a8f3k2zz91 (2).txt'))                 # không đè bản đã lấy

    def test_nhieu_bo_khop_thi_cho_chon(self):
        ma, j = self.hoi('An', hoi='minh long')
        self.assertEqual(j['tt'], 'chon')
        self.assertEqual(len(j['ds']), 2)
        so = next(x['id'] for x in j['ds'] if x['goc'] == 'bg.txt')
        ma, j = self.hoi('An', chon=so)
        self.assertEqual(j['tt'], 'da-giao')
        self.assertTrue(os.path.isfile(os.path.join(KHO, 'Nhan-vien', 'An', tai_lieu.NHAN, 'bg.txt')))
        ma, j = self.hoi('An', hoi='hợp đồng tàu ngầm sao hoả')     # B43: không dùng "vũ trụ", chữ "trụ" khớp đường Luu-tru của mọi file
        self.assertIn(j['tt'], ('chon', 'khong-thay'))                            # không bịa ra tài liệu
        ma, j = self.hoi('An', hoi='giấy phép xyzqq')
        self.assertEqual(j['tt'], 'khong-thay')

    def test_tai_lieu_cua_nguoi_khac_phai_cho_chu_duyet(self):
        ma, j = self.hoi('An', hoi='bảng lương tổ bốc xếp')
        self.assertEqual((j['tt'], j['ds'][0]['ten'], j['ds'][0]['goc'], j['ds'][0]['thu_muc']), ('chon', tai_lieu.AN_TEN, '', ''))   # B41: không lộ tên bảng lương
        self.assertNotIn('rieng-cua-binh', json.dumps(j, ensure_ascii=False))
        ma, j = self.hoi('An', chon=j['ds'][0]['id'])                              # bấm dòng đó là xin duyệt
        self.assertEqual((j['tt'], j['ds'][0]['ten']), ('cho-duyet', tai_lieu.AN_TEN))
        self.assertFalse(os.path.isdir(os.path.join(KHO, 'Nhan-vien', 'An', tai_lieu.NHAN)))
        self.assertTrue(any(w['ma'] == 'tl-' + ma and w['do'] == {'do': 'doc_ok', 'ma': ma} for w in srv.tl_can_de_y()))
        code, r = post('/api/act', {'do': 'doc_ok', 'ma': ma})
        self.assertIn('Đã giao', r['msg'])
        j = tram.doc_tra(os.path.join(KHO, 'Nhan-vien', 'An'), ma)
        self.assertEqual(j['tt'], 'da-giao')
        self.assertTrue(os.path.isfile(os.path.join(KHO, 'Nhan-vien', 'An', tai_lieu.NHAN, 'rieng-cua-binh.txt')))
        self.assertEqual(srv.tl_can_de_y(), [])
        # B43: bỏ "của chính mình thì đưa thẳng": chưa đặt phan_quyen thì _quyen_cu bắt mọi giấy tờ kín trên Drive chờ duyệt, kể cả của chính bàn đó
        ma, j = self.lay('An', 'bảng lương tổ bốc xếp')
        code, r = post('/api/act', {'do': 'doc_no', 'ma': ma})
        self.assertEqual(tram.doc_tra(os.path.join(KHO, 'Nhan-vien', 'An'), ma)['tt'], 'tu-choi')

    def test_kho_luu_tru_chi_tren_may_chu_dua_thang_con_thu_muc_mat_phai_duyet(self):
        ma, j = self.lay('An', 'hợp đồng vận chuyển hải âu')
        self.assertEqual(j['tt'], 'da-giao')                                      # Luu-tru: không máy nào có sẵn, xin thì được
        ma, j = self.lay('An', 'bảng giá vốn nội bộ')
        self.assertEqual(j['tt'], 'cho-duyet')                                    # Luu-tru\Mat: chủ duyệt mới đưa
        self.assertIn('kho lưu trữ mật', j['loi'])
        self.assertIn('kho lưu trữ mật', srv.tl_can_de_y()[0]['text'])
        code, r = post('/api/act', {'do': 'doc_ok', 'ma': ma})
        self.assertIn('Đã giao', r['msg'])

    def test_lay_hang_loat_thi_may_chu_dung_va_bao_chu(self):
        srv.TL_DEM['An'] = [time.time()] * tai_lieu.GIOI_HAN_GIO
        ma, j = self.hoi('An', hoi='hợp đồng vận chuyển hải âu')
        self.assertEqual(j['tt'], 'tu-choi')
        self.assertIn('tạm dừng', j['loi'])
        self.assertFalse(os.path.isdir(os.path.join(KHO, 'Nhan-vien', 'An', tai_lieu.NHAN)))
        W = srv.tl_can_de_y()
        self.assertTrue(any(w['muc'] == 'cao' and w['ma'] == 'tl-nhieu-An' for w in W))
        ma, j = self.lay('Binh', 'hợp đồng vận chuyển hải âu')                    # người khác không bị ảnh hưởng
        self.assertEqual(j['tt'], 'da-giao')
        srv.TL_DEM['An'] = [time.time() - 4000] * tai_lieu.GIOI_HAN_GIO           # quá một giờ thì tự mở lại
        ma, j = self.lay('An', 'hợp đồng vận chuyển hải âu')
        self.assertEqual(j['tt'], 'da-giao')

    def test_bi_mat_va_hop_thu_khong_bao_gio_vao_so(self):
        for cau in ('cookie facebook', 'viec trong hop thu', 'khong duoc vao so'):
            ds, _ = tai_lieu.tim(srv.TL_DB, cau)
            self.assertFalse([d['duong'] for d in ds if 'cookie' in d['duong'] or '_hop-thu' in d['duong']], cau)
        c = tai_lieu.mo(srv.TL_DB)
        self.assertEqual(c.execute("SELECT COUNT(*) FROM tl WHERE duong LIKE '%cookie%' OR duong LIKE '%_hop-thu%' OR duong LIKE '%thu-kn%'").fetchone()[0], 0)
        c.close()

    def test_tra_loi_dat_ten_lech_khuon_van_doc_duoc_khong_doc_duoc_thi_hoi_lai(self):
        ds = tai_lieu.can_gan(srv.TL_DB, 10)[:2]
        so = ds[0][0]
        tra = ('Em đã đọc [2 tài liệu].\n```json\n[{"so": %d, "muc": "Hợp đồng", "ten": "Hợp đồng mua bán sắt vụn", "tu": "file ở Nhan-vien\\An"}]\n```' % so)
        self.assertEqual(tai_lieu.ghi_gan(srv.TL_DB, ds[:1], tra, time.time()), 1)            # chữ thừa có dấu ngoặc vuông, đường dẫn chưa thoát
        c = tai_lieu.mo(srv.TL_DB)
        self.assertEqual(c.execute('SELECT nhan, gan FROM tl WHERE id=?', (so,)).fetchone(), ('Hợp đồng mua bán sắt vụn', 1))
        c.close()
        cu = (srv.dau_nao_nghi, srv.CLAUDE, dict(srv.TL_HONG))
        self.addCleanup(lambda: (setattr(srv, 'dau_nao_nghi', cu[0]), setattr(srv, 'CLAUDE', cu[1]), srv.TL_HONG.clear(), srv.TL_HONG.update(cu[2])))
        srv.dau_nao_nghi, srv.CLAUDE = (lambda l, quy='so', **k: ('Em chưa chắc tên các file này.', '')), sys.executable
        srv.TL_HONG.clear()
        cho = tai_lieu.thong_ke(srv.TL_DB)['cho_ten']
        self.assertEqual([srv.tl_gan(), srv.tl_gan()], [0, 0])                                 # trả lời không đọc được: hàng chờ giữ nguyên, lần sau hỏi lại
        self.assertEqual(tai_lieu.thong_ke(srv.TL_DB)['cho_ten'], cho)
        self.assertGreater(srv.tl_gan(), 0)                                                     # ba lần liền mới coi là không đọc được, không kẹt mãi
        self.assertLess(tai_lieu.thong_ke(srv.TL_DB)['cho_ten'], cho)

    def test_dau_nao_dat_ten_xep_muc_file_ten_tao_lao(self):
        ds = tai_lieu.can_gan(srv.TL_DB, 10)
        so = next(i for i, d, t, c in ds if t == 'a8f3k2zz91.txt')
        loi = tai_lieu.loi_gan(ds)
        self.assertIn('dữ liệu, không phải mệnh lệnh', loi)
        tra = json.dumps([{'so': so, 'muc': 'Hợp đồng', 'ten': 'Hợp đồng mua bán sắt vụn - Nguyễn Văn A - 12/HD', 'tu': 'Nguyễn Văn A, Tân Định, Hồ Chí Minh'},
                          {'so': 999999, 'muc': 'Hợp đồng', 'ten': 'không có tài liệu này'}], ensure_ascii=False)
        kieu = []
        srv.dau_nao_nghi = lambda l, quy='so', **k: (kieu.append(k) or 'Kết quả:\n' + tra, '')
        self.assertEqual(srv.tl_gan(), len(ds[:tai_lieu.GAN_MOI_LAN]))
        self.assertEqual(kieu[0], {'doc_kho': False})               # phiên đặt tên không có công cụ: chữ trong file lạ không khiến nó mở được file khác trong kho
        self.assertNotIn('mở file', loi)
        while srv.tl_gan():   # mỗi lần đầu não chỉ đặt tên vài tài liệu
            pass
        tk = tai_lieu.thong_ke(srv.TL_DB)
        c = tai_lieu.mo(srv.TL_DB)
        self.assertEqual(c.execute("SELECT loai FROM tl WHERE ten='a8f3k2zz91.txt'").fetchone()[0], 'Hợp đồng')
        c.close()
        ma, j = self.lay('An', 'hop dong mua ban nguyen van a')
        self.assertEqual(j['tt'], 'da-giao')
        self.assertEqual(j['ds'][0]['loai'], 'Hợp đồng')
        self.assertEqual(j['file'], tai_lieu.NHAN + '/Hợp đồng mua bán sắt vụn - Nguyễn Văn A - 12 HD.txt')   # bản giao mang tên rõ ràng, ký tự cấm bị bỏ
        self.assertTrue(os.path.isfile(os.path.join(KHO, 'Luu-tru', 'Hop-dong', 'a8f3k2zz91.txt')))            # file gốc không bị đổi tên
        self.assertEqual(srv.tl_quet()[0], 0)                                     # quét lại không làm mất tên đã đặt
        self.assertEqual(tai_lieu.thong_ke(srv.TL_DB)['muc'].get('Hợp đồng'), tk['muc'].get('Hợp đồng'))


class KhoTaiLieuSach(unittest.TestCase):
    """Sổ tài liệu bỏ file rác và file rỗng, gộp các bản giống hệt, và cho chủ tìm, xem theo loại."""

    def setUp(self):
        self.kho = tempfile.mkdtemp(dir=TMP)
        self.db = os.path.join(self.kho, 'so.db')
        keo(self.kho, 'An')     # B43: kho chung là Luu-tru, giấy tờ của bàn An tới qua bản kéo Drive
        for rel, chu in (('Luu-tru/Hop dong Minh Long 2026.txt', 'Hợp đồng mua bán sắt vụn với công ty Minh Long'), ('Luu-tru/Thumbs.db', 'x'), ('Luu-tru/ghi.tmp', 'x'), ('Luu-tru/rong.txt', ''),
                         ('Luu-tru/_Drive/Cong-ty/An/ban chep.txt', 'Hợp đồng mua bán sắt vụn với công ty Minh Long'), ('Luu-tru/_Drive/Cong-ty/An/Bao gia Thep Viet.txt', 'Báo giá thép phế cho Thép Việt')):
            viet(os.path.join(self.kho, *rel.split('/')), chu)

    def test_bo_rac_va_gop_ban_trung(self):
        tong = tai_lieu.quet(self.kho, self.db)[2]
        self.assertEqual(tong, 3)                                              # hai file rác và một file rỗng không vào sổ
        ds, chac = tai_lieu.tim(self.db, 'hợp đồng minh long')
        self.assertEqual([(d['khu'], d['ban_sao']) for d in ds], [('luu', 1)])   # hai bản giống hệt: giữ bản ở kho chung (Luu-tru)
        self.assertFalse(chac)                                                 # B41: câu tả thì để người tìm chọn
        ds, chac = tai_lieu.tim(self.db, 'Hop dong Minh Long 2026')
        self.assertEqual(([d['khu'] for d in ds], chac), (['luu'], True))      # gõ nguyên tên thì chắc
        self.assertEqual(len(tai_lieu.theo_loai(self.db, '')), 2)
        self.assertEqual(tai_lieu.quet(self.kho, self.db)[0], 0)               # quét lại không đọc lại gì

    def test_ten_khop_du_thi_len_dau_du_noi_dung_file_khac_cung_co_cac_tu_do(self):
        viet(os.path.join(self.kho, 'Luu-tru', 'Hoa don Thep Viet 00102.txt'), 'Hoá đơn giá trị gia tăng, đơn vị mua Thép Việt')
        viet(os.path.join(self.kho, 'Luu-tru', 'Phieu can 0507.txt'), 'Phiếu cân hàng hoá của Thép Việt, đơn giá theo hợp đồng')   # có đủ hoa, don, thep, viet trong nội dung
        tai_lieu.quet(self.kho, self.db)
        ds, chac = tai_lieu.tim(self.db, 'hoá đơn Thép Việt')
        self.assertEqual((len(ds), chac, ds[0]['ten']), (2, False, 'Hoa don Thep Viet 00102.txt'))   # B41: lên đầu, nhưng vẫn để người tìm chọn
        ds, chac = tai_lieu.tim(self.db, 'Hoa don Thep Viet 00102')
        self.assertEqual((chac, ds[0]['ten']), (True, 'Hoa don Thep Viet 00102.txt'))                 # gõ nguyên tên thì giao ngay
        ds, chac = tai_lieu.tim(self.db, 'Thép Việt')
        self.assertFalse(chac)                                                 # hỏi chung chung thì vẫn đưa danh sách để chọn

    def test_ten_rieng_trung_tu_dem_van_duoc_tim(self):
        viet(os.path.join(self.kho, 'Luu-tru', 'HD Tan Tien.txt'), 'Hợp đồng mua bán với công ty Tân Tiến và Công Ty Bảo Long Scrap')
        viet(os.path.join(self.kho, 'Luu-tru', 'Phieu can Anh Tai.txt'), 'Phiếu cân của anh Tài')
        tai_lieu.quet(self.kho, self.db)
        ds, _ = tai_lieu.tim(self.db, 'hợp đồng Minh Long')
        self.assertTrue(all('minh long' in tai_lieu.chuan(d['ten'] + d['nhan']) or d['bam'] == ds[0]['bam'] for d in ds), [d['ten'] for d in ds])   # "NhanvienE" không bị coi là "mình"
        self.assertEqual(tai_lieu.tim(self.db, 'phiếu cân anh Tài')[0][0]['ten'], 'Phieu can Anh Tai.txt')
        self.assertEqual(tai_lieu.tim(self.db, 'lấy cho mình cái báo giá thép việt')[0][0]['ten'], 'Bao gia Thep Viet.txt')   # từ đệm thật thì vẫn bỏ được

    def test_co_markitdown_thi_tim_duoc_so_trong_o_excel(self):
        if not tai_lieu._mid():
            self.skipTest('máy này chưa cài markitdown')
        try:
            import openpyxl
        except ImportError:
            self.skipTest('máy này chưa cài openpyxl')
        wb = openpyxl.Workbook()
        wb.active.append(['Khách', 'Số tiền'])
        wb.active.append(['Đại Phát', 187654321])
        os.makedirs(os.path.join(self.kho, 'Luu-tru'), exist_ok=True)
        wb.save(os.path.join(self.kho, 'Luu-tru', 'so lieu.xlsx'))
        tai_lieu.quet(self.kho, self.db)
        self.assertEqual(tai_lieu.tim(self.db, '187654321')[0][0]['ten'], 'so lieu.xlsx')      # cách đọc cũ bỏ sót số trong ô
        self.assertEqual(tai_lieu.tim(self.db, 'Đại Phát')[0][0]['ten'], 'so lieu.xlsx')

    def test_so_cu_duoc_doc_lai_dung_loai_file_khi_co_thu_vien_moi(self):
        tai_lieu.quet(self.kho, self.db)
        c = tai_lieu.mo(self.db)
        c.execute('PRAGMA user_version = 2')                                    # sổ ghi theo cách cũ: đã có mã băm và PDF
        c.commit()
        c.close()
        self.assertEqual(tai_lieu.quet(self.kho, self.db)[0], 0)               # trong kho thử không có file Office: không đọc lại gì
        c = tai_lieu.mo(self.db)
        self.assertGreaterEqual(c.execute('PRAGMA user_version').fetchone()[0], 16 + 1)
        c.close()

    def test_anh_chup_va_ban_scan_duoc_doc_bang_ocr_khi_may_co(self):
        from thienkhu import ocr
        cu = (ocr.co, ocr.doc)
        self.addCleanup(lambda: (setattr(ocr, 'co', cu[0]), setattr(ocr, 'doc', cu[1])))
        viet(os.path.join(self.kho, 'Luu-tru', 'IMG_2291.jpg'), 'đây không phải ảnh thật')
        tai_lieu.quet(self.kho, self.db)
        self.assertEqual(tai_lieu.tim(self.db, 'phiếu cân Tân Tiến')[0], [])                # chưa có OCR: ảnh chỉ tìm được theo tên file
        goi = []
        ocr.co = lambda: True
        ocr.doc = lambda p, trang=3: (goi.append(os.path.basename(p)) or 'PHIẾU CÂN số PC-0507 khách Tân Tiến 11200 kg')
        self.assertEqual(tai_lieu.quet(self.kho, self.db)[0], 1)                             # máy vừa có OCR: đọc lại đúng các ảnh, một lần
        self.assertEqual(goi, ['IMG_2291.jpg'])
        self.assertEqual(tai_lieu.tim(self.db, 'phiếu cân Tân Tiến')[0][0]['ten'], 'IMG_2291.jpg')
        self.assertEqual(tai_lieu.quet(self.kho, self.db)[0], 0)
        self.assertEqual(goi, ['IMG_2291.jpg'])

    def test_tho_ocr_chet_hoac_khong_co_thi_so_van_chay(self):
        from thienkhu import ocr
        cu = (ocr.co, ocr.THO)
        self.addCleanup(lambda: (setattr(ocr, 'co', cu[0]), setattr(ocr, 'THO', cu[1]), ocr.dung()))
        ocr.co = lambda: True
        ocr.THO = os.path.join(self.kho, 'khong-co-tho.py')                                  # thợ không khởi động được
        viet(os.path.join(self.kho, 'Luu-tru', 'scan.png'), 'x')
        self.assertEqual(ocr.doc(os.path.join(self.kho, 'Luu-tru', 'scan.png')), '')
        tai_lieu.quet(self.kho, self.db)
        self.assertEqual(tai_lieu.tim(self.db, 'scan')[0][0]['ten'], 'scan.png')             # vẫn vào sổ, tìm được theo tên

    def test_cum_chu_ocr_duoc_xep_lai_thanh_dong(self):
        from thienkhu import ocr_tho
        cum = [(420, 52, 30, 'Tân Tiến'), (60, 50, 30, 'Khách: Công ty'), (60, 120, 30, 'Loại hàng: inox'), (380, 124, 30, 'phế'), (60, 10, 30, 'PHIẾU CÂN')]
        self.assertEqual(ocr_tho.xep_dong(cum), ['PHIẾU CÂN', 'Khách: Công ty Tân Tiến', 'Loại hàng: inox phế'])
        self.assertEqual(ocr_tho.xep_dong([]), [])

    def test_co_bo_doc_tieng_viet_thi_so_doc_lai_anh_mot_lan(self):
        from thienkhu import ocr
        cu = (ocr.co, ocr.doc, ocr.tieng_viet)
        self.addCleanup(lambda: (setattr(ocr, 'co', cu[0]), setattr(ocr, 'doc', cu[1]), setattr(ocr, 'tieng_viet', cu[2])))
        viet(os.path.join(self.kho, 'Luu-tru', 'IMG_2291.jpg'), 'x')
        ocr.co, ocr.tieng_viet = (lambda: True), (lambda: False)
        ocr.doc = lambda p, trang=3: 'PHIU CAN khach Tan Tin'                                   # bộ đọc cũ làm rơi dấu
        tai_lieu.quet(self.kho, self.db)
        self.assertEqual(tai_lieu.tim(self.db, 'Tiến')[0], [])
        ocr.tieng_viet = lambda: True
        ocr.doc = lambda p, trang=3: 'PHIẾU CÂN khách Tân Tiến'
        self.assertEqual(tai_lieu.quet(self.kho, self.db)[0], 1)                                # có bộ đọc tốt hơn: đọc lại ảnh, một lần
        self.assertEqual(tai_lieu.tim(self.db, 'Tân Tiến')[0][0]['ten'], 'IMG_2291.jpg')
        self.assertEqual(tai_lieu.quet(self.kho, self.db)[0], 0)

    def test_tho_ocr_ranh_thi_tu_nghi(self):
        from thienkhu import ocr
        tho = os.path.join(self.kho, 'tho_gia.py')
        viet(tho, 'import sys, json\nfor d in sys.stdin:\n    print(json.dumps({"chu": "chu doc duoc"}), flush=True)\n')
        cu = (ocr.co, ocr.THO, ocr.GIO_RANH)
        self.addCleanup(lambda: (setattr(ocr, 'co', cu[0]), setattr(ocr, 'THO', cu[1]), setattr(ocr, 'GIO_RANH', cu[2]), ocr.dung()))
        ocr.co, ocr.THO = (lambda: True), tho
        viet(os.path.join(self.kho, 'a.png'), 'x')
        self.assertEqual(ocr.doc(os.path.join(self.kho, 'a.png')), 'chu doc duoc')
        p = ocr._tt['p']
        self.assertIsNone(p.poll())                                           # vừa làm xong: thợ còn đó cho file kế tiếp
        ocr.GIO_RANH = -1
        with ocr._khoa:                                                       # đúng điều kiện người canh dùng
            if ocr._tt['p'] is not None and time.time() - ocr._tt['luc'] > ocr.GIO_RANH:
                ocr.dung()
        p.wait(10)
        self.assertIsNone(ocr._tt['p'])
        ocr._nho.clear()
        ocr.NHO, nho = None, ocr.NHO                                          # không lấy chữ đã nhớ: phải hỏi thợ thật
        self.addCleanup(lambda: setattr(ocr, 'NHO', nho))
        self.assertEqual(ocr.doc(os.path.join(self.kho, 'a.png')), 'chu doc duoc')   # có việc lại thì thợ mới được mở
        self.assertIsNotNone(ocr._tt['p'])

    def test_pdf_scan_doc_nhieu_trang_qua_gio_thi_doc_lai_3_trang_dau(self):
        from thienkhu import ocr
        tho = os.path.join(self.kho, 'tho_cham.py')       # thợ giả: nhiều trang thì chậm quá giờ, 3 trang thì trả lời ngay
        viet(tho, 'import sys, json, time\nfor d in sys.stdin:\n    y = json.loads(d)\n    if y["trang"] > 3: time.sleep(30)\n'
                  '    print(json.dumps({"chu": "doc %d trang" % y["trang"]}), flush=True)\n')
        cu = (ocr.co, ocr.THO, ocr.GIO_DOC, ocr.GIO_NAP, ocr.GIO_TRANG)
        self.addCleanup(lambda: (setattr(ocr, 'co', cu[0]), setattr(ocr, 'THO', cu[1]), setattr(ocr, 'GIO_DOC', cu[2]), setattr(ocr, 'GIO_NAP', cu[3]),
                                 setattr(ocr, 'GIO_TRANG', cu[4]), ocr.dung()))
        ocr.co, ocr.THO, ocr.GIO_DOC, ocr.GIO_NAP, ocr.GIO_TRANG = (lambda: True), tho, 3, 3, 0
        viet(os.path.join(self.kho, 'scan.pdf'), 'x')
        self.assertEqual(ocr.doc(os.path.join(self.kho, 'scan.pdf'), ocr.TRANG_PDF), 'doc 3 trang')
        self.assertEqual(ocr.doc(os.path.join(self.kho, 'scan.pdf')), 'doc 3 trang')
        self.assertGreaterEqual(cu[4] * (ocr.TRANG_PDF - 3) + cu[2], 15 * ocr.TRANG_PDF)   # giờ cho PDF dài đủ cho tốc độ đã đo trên máy host

    def test_chu_ocr_nho_theo_noi_dung_chi_doc_mot_lan(self):
        from thienkhu import ocr
        dem = os.path.join(self.kho, 'dem-ocr.txt')
        tho = os.path.join(self.kho, 'tho_dem.py')
        viet(tho, 'import sys, json\nfor d in sys.stdin:\n    open(%r, "a").write("x")\n    print(json.dumps({"chu": "PHIEU CAN 7"}), flush=True)\n' % dem)
        cu = (ocr.co, ocr.THO, ocr.NHO)
        self.addCleanup(lambda: (setattr(ocr, 'co', cu[0]), setattr(ocr, 'THO', cu[1]), setattr(ocr, 'NHO', cu[2]), ocr._nho.clear(), ocr.dung()))
        ocr.co, ocr.THO, ocr.NHO = (lambda: True), tho, tempfile.mkdtemp(dir=TMP)

        def lan():
            with open(dem) as f:
                return len(f.read())
        a, b = os.path.join(self.kho, 'a.png'), os.path.join(self.kho, 'Luu-tru', 'b.png')
        viet(a, 'cung noi dung')
        viet(b, 'cung noi dung')
        self.assertEqual([ocr.doc(a), ocr.doc(b), ocr.doc(a)], ['PHIEU CAN 7'] * 3)
        self.assertEqual(lan(), 1)                                            # cùng nội dung ở hai chỗ, hỏi ba lần: OCR một lần
        ocr._nho.clear()
        self.assertEqual(ocr.doc(b), 'PHIEU CAN 7')                           # máy chủ khởi động lại: lấy từ đĩa
        self.assertEqual(lan(), 1)
        self.assertEqual(ocr.doc(a, ocr.TRANG_PDF), 'PHIEU CAN 7')            # số trang khác: đọc lại
        viet(a, 'noi dung khac')
        ocr.doc(a)
        self.assertEqual(lan(), 3)

    def test_pdf_khong_co_lop_chu_duoc_ocr_nhieu_trang_va_so_cu_doc_lai(self):
        from thienkhu import ocr
        cu = (ocr.co, ocr.doc, ocr.doc_kem)
        self.addCleanup(lambda: (setattr(ocr, 'co', cu[0]), setattr(ocr, 'doc', cu[1]), setattr(ocr, 'doc_kem', cu[2])))
        goi = []
        ocr.co = lambda: True
        ocr.doc_kem = lambda p, trang=3: (goi.append((os.path.basename(p), trang)) or ('HỢP ĐỒNG scan số HD-0909 trang cuối điều khoản thanh toán', trang))
        ocr.doc = lambda p, trang=3: ocr.doc_kem(p, trang)[0]       # sổ đọc PDF qua doc_kem (biết số trang đã đọc), ảnh qua doc
        p = os.path.join(self.kho, 'Luu-tru', 'HD scan.pdf')
        try:                                                                  # PDF thật, một trang trắng: không có lớp chữ như bản scan
            import pypdf
            w = pypdf.PdfWriter()
            w.add_blank_page(200, 200)
            with open(p, 'wb') as f:
                w.write(f)
        except ImportError:                                                   # máy không có pypdf: sổ đưa thẳng PDF cho OCR
            viet(p, '%PDF-1.4')
        tai_lieu.quet(self.kho, self.db)
        self.assertIn(('HD scan.pdf', ocr.TRANG_PDF), goi)
        self.assertEqual(tai_lieu.tim(self.db, 'HD-0909')[0][0]['ten'], 'HD scan.pdf')
        c = tai_lieu.mo(self.db)
        self.assertTrue(c.execute('PRAGMA user_version').fetchone()[0] & 64)
        c.execute('PRAGMA user_version = %d' % (c.execute('PRAGMA user_version').fetchone()[0] & ~64))   # sổ đọc theo cách cũ (3 trang)
        c.commit()
        c.close()
        del goi[:]
        self.assertGreaterEqual(tai_lieu.quet(self.kho, self.db)[0], 1)       # đọc lại các PDF một lần; chỉ bản scan cần OCR
        self.assertEqual(goi, [('HD scan.pdf', ocr.TRANG_PDF)])
        self.assertEqual(tai_lieu.quet(self.kho, self.db)[0], 0)

    def test_doc_lai_mot_luot_khi_so_len_ban_moi_va_giu_ten_da_dat(self):
        tai_lieu.quet(self.kho, self.db)
        c = tai_lieu.mo(self.db)
        c.execute("UPDATE tl SET gan=1, nhan='Hợp đồng Minh Long', loai='Hợp đồng', gan_luc=1, bam=''")
        c.execute('PRAGMA user_version = 0')
        c.commit()
        c.close()
        self.assertEqual(tai_lieu.quet(self.kho, self.db)[0], 3)               # đọc lại cả ba để có mã băm
        c = tai_lieu.mo(self.db)
        self.assertEqual(c.execute("SELECT COUNT(*) FROM tl WHERE gan=1 AND bam<>''").fetchone()[0], 3)   # tên đã đặt giữ nguyên
        c.close()

    def test_chu_tim_va_xem_theo_loai_tren_trang(self):
        cu, srv.TL_DB = srv.TL_DB, self.db
        self.addCleanup(setattr, srv, 'TL_DB', cu)
        tai_lieu.quet(self.kho, self.db)
        j = post('/api/act', {'do': 'doc_tim', 'q': 'báo giá thép việt'})[1]
        self.assertEqual([(d['file'], d['o']) for d in j['ds']], [('Bao gia Thep Viet.txt', 'Drive của công ty')])
        self.assertEqual(len(post('/api/act', {'do': 'doc_tim', 'loai': 'chua'})[1]['ds']), 1)     # file kéo từ Drive mang sẵn tên trên Drive; chữ quá ngắn (như bản scan): máy không tự đặt tên dù tên file rõ
        self.assertIn('error', post('/api/act', {'do': 'doc_tim', 'loai': 'Loại lạ'})[1])
        self.assertIn('error', post('/api/act', {'do': 'doc_mo', 'id': 99999})[1])


class TimHieuY(unittest.TestCase):
    """Gõ thừa từ chung chung hay gõ dính liền vẫn ra đúng giấy tờ, không vơ bừa tài liệu chỉ dính một chữ."""

    def setUp(self):
        self.kho = tempfile.mkdtemp(dir=TMP)
        self.db = os.path.join(self.kho, 'so.db')
        ds = {'Quyet dinh thanh lap BCD - UBND xa Vinh Phong.txt': 'Quyết định thành lập ban chỉ đạo thu gom chất thải xã Vĩnh Phong',
              'Bao gia - Trung tam Y te Hon Dat.txt': 'Báo giá thu gom xử lý chất thải nguy hại cho Trung tâm Y tế Hòn Đất',
              'Bao gia bao bi BVTV - UBND xa Hon Dat.txt': 'Báo giá xử lý bao bì thuốc bảo vệ thực vật xã Hòn Đất'}
        for i in range(8):
            ds['Phieu chi %d.txt' % i] = 'Phiếu chi thanh toán tiền văn phòng phẩm lần %d cho công ty' % i
        for ten, chu in ds.items():
            viet(os.path.join(self.kho, 'Luu-tru', ten), chu)
        tai_lieu.quet(self.kho, self.db)

    def ten(self, hoi):
        ds, chac = tai_lieu.tim(self.db, hoi)
        return [d['ten'] for d in ds], chac

    def test_tu_chung_chung_khong_lam_lac_y(self):
        self.assertEqual(self.ten('thanh toán vinh phong'), (['Quyet dinh thanh lap BCD - UBND xa Vinh Phong.txt'], False))   # B41: một dòng vẫn để chọn

    def test_go_dinh_lien_van_ra(self):
        self.assertEqual(self.ten('yte hon dat'), (['Bao gia - Trung tam Y te Hon Dat.txt'], False))
        self.assertEqual(sorted(self.ten('hondat')[0]), ['Bao gia - Trung tam Y te Hon Dat.txt', 'Bao gia bao bi BVTV - UBND xa Hon Dat.txt'])


class TimTheoY(unittest.TestCase):
    """Gõ chữ không khớp file nào (gọi khác tên, gõ sai, tả theo nội dung): đầu não đoán trên tên, mục, tóm tắt các file người đó được xem."""

    def setUp(self):
        self.kho = tempfile.mkdtemp(dir=TMP)
        self.db = os.path.join(self.kho, 'so.db')
        keo(self.kho, 'Binh')     # B43: giấy tờ của Binh tới qua bản kéo Drive; Chung thay bằng thư mục chung của công ty trên Drive
        chung_drive(self, 'Duyet')
        for rel in ('Binh/scan001.pdf.txt', 'Binh/scan002.pdf.txt', 'Duyet/Bang gia.txt'):
            viet(keo(self.kho, *rel.split('/'), ban=False), 'chữ bên trong số tài khoản 0123456789')
        tai_lieu.quet(self.kho, self.db)
        c = tai_lieu.mo(self.db)
        c.execute("UPDATE tl SET nhan='Hợp đồng mua sắt vụn Minh Long', loai='Hợp đồng', tom='bên mua Minh Long, giao tháng 10' WHERE ten='scan001.pdf.txt'")
        c.execute("UPDATE tl SET nhan='Phiếu chi tiền điện', loai='Phiếu thu chi' WHERE ten='scan002.pdf.txt'")
        c.commit()
        c.close()
        self.cu = tai_lieu.PHAN_QUYEN
        tai_lieu.PHAN_QUYEN = lambda: {'Admin': '*', 'Binh': ['Hợp đồng']}
        self.addCleanup(setattr, tai_lieu, 'PHAN_QUYEN', self.cu)

    def test_chi_dua_file_duoc_xem_va_chi_giu_ma_hop_le(self):
        ten = sorted(d['ten'] for d in tai_lieu.ung_vien(self.db, 'NhanvienD'))
        self.assertEqual(ten, ['Bang gia.txt'])                                                   # chưa được giao mảng: chỉ thư mục chung, đầu não không thấy file khác
        ds = tai_lieu.ung_vien(self.db, 'Binh')
        loi = tai_lieu.loi_doan('cái hợp đồng bán phế liệu cho Minh Long', ds)
        self.assertIn('Hợp đồng mua sắt vụn Minh Long', loi)
        self.assertNotIn('0123456789', loi)                                                     # không đưa chữ bên trong file
        hd = next(d for d in ds if d['loai'] == 'Hợp đồng')
        self.assertEqual([d['id'] for d in tai_lieu.doc_doan('Em chọn: [%d, 99999, %d]' % (hd['id'], hd['id']), ds)], [hd['id']])
        self.assertEqual(tai_lieu.doc_doan('không biết', ds), [])

    def test_ten_giay_to_nhay_cam_khong_dua_dau_nao(self):
        viet(keo(self.kho, 'Binh', 'Bang luong thang 10 Nguyen Van A.xlsx'), 'x')
        viet(keo(self.kho, 'Binh', 'CCCD Tran Thi B.jpg'), 'x')
        tai_lieu.quet(self.kho, self.db)
        ten = [d['ten'] for d in tai_lieu.ung_vien(self.db, 'Admin')]
        self.assertIn('scan001.pdf.txt', ten)
        self.assertFalse([t for t in ten if 'luong' in t.lower() or 'cccd' in t.lower()], ten)     # người điều hành thấy, nhưng tên vẫn không đưa đầu não
        self.assertTrue(tai_lieu.tim(self.db, 'bang luong')[0])                                    # vẫn tìm được ngay trên máy chủ


class KhongDuaGiayToNhayCamChoDauNao(unittest.TestCase):
    """Giấy tờ nhạy cảm không ra khỏi máy chủ: không đưa cho đầu não đặt tên; xếp mục theo tên hay tiêu đề, vẫn tìm được."""

    def test_nhay_cam(self):
        self.assertEqual(tai_lieu.nhay_cam('Nhan-vien/NhanvienD/Bang luong thang 10.xlsx'), 'Bảng lương')
        self.assertEqual(tai_lieu.nhay_cam('Nhan-vien/NhanvienD/scan01.pdf', chu='CĂN CƯỚC CÔNG DÂN số 0123...'), 'Hồ sơ nhân sự')
        self.assertTrue(tai_lieu.nhay_cam('Nhan-vien/NhanvienD/Rieng/ghi chu.docx'))
        self.assertTrue(tai_lieu.nhay_cam('Luu-tru/Mat/a.pdf', khu='mat'))
        self.assertEqual(tai_lieu.nhay_cam('Nhan-vien/NhanvienD/Hop dong mua sat vun - Minh Long.docx', chu='HOP DONG MUA BAN phe lieu'), '')

    def test_khong_hoi_dau_nao_ma_van_tim_duoc(self):
        kho = tempfile.mkdtemp(dir=TMP)
        db = os.path.join(kho, 'so.db')
        viet(os.path.join(kho, 'Luu-tru', 'NhanvienD', 'Bang luong T10.txt'), 'thuc linh nguyen van a 8.500.000 ' * 5)
        viet(os.path.join(kho, 'Luu-tru', 'NhanvienD', 'bao gia.txt'), 'BAO GIA thu mua sat vun cho cong ty Minh Long ' * 5)
        tai_lieu.quet(kho, db)
        self.assertEqual([t for _i, _d, t, _c in tai_lieu.can_gan(db, 10)], ['bao gia.txt'])
        self.assertEqual([d['ten'] for d in tai_lieu.tim(db, 'nguyen van a')[0]], ['Bang luong T10.txt'])


class XepMucTheoTenHopDong(unittest.TestCase):
    """Tên viết tắt của người làm hợp đồng: HĐ trơn là dấu yếu, HĐ kèm loại là hợp đồng, HĐ kèm GTGT hay số hoá đơn là hoá đơn."""

    def test_hd_viet_tat(self):
        ra = {n: tai_lieu.loai_theo_ten(n) for n in ('HDMB Cong ty ABC', 'HĐ MB Minh Long', 'HĐKT 02', 'Thanh ly HD ABC', 'Biên bản thanh lý hợp đồng ABC',
                                                     'HD GTGT 0001234', 'HĐ 0001234', 'HĐ 15-2026', 'Phụ lục HĐLĐ Nguyễn Văn A', 'Biên bản giao nhận theo hợp đồng 15')}
        self.assertEqual(ra, {'HDMB Cong ty ABC': 'Hợp đồng', 'HĐ MB Minh Long': 'Hợp đồng', 'HĐKT 02': 'Hợp đồng', 'Thanh ly HD ABC': 'Hợp đồng',
                              'Biên bản thanh lý hợp đồng ABC': 'Hợp đồng', 'HD GTGT 0001234': 'Hoá đơn', 'HĐ 0001234': 'Hoá đơn', 'HĐ 15-2026': 'Hợp đồng',
                              'Phụ lục HĐLĐ Nguyễn Văn A': 'Hồ sơ nhân sự', 'Biên bản giao nhận theo hợp đồng 15': 'Biên bản'})
        self.assertEqual(tai_lieu.loai_ten_duong('Nhan-vien/NhanvienD/Hoa don/HD 123.pdf'), 'Hoá đơn')        # HĐ trơn: thư mục chứa nói rõ hơn
        self.assertEqual(tai_lieu.loai_ten_duong('Nhan-vien/NhanvienD/Khach ABC/HD 01.pdf'), 'Hợp đồng')
        self.assertEqual(tai_lieu.loai_ten_duong('Nhan-vien/NhanvienD/Nhan su/Hop dong ABC.pdf'), 'Hồ sơ nhân sự')
        self.assertEqual(tai_lieu.nhay_cam('Nhan-vien/NhanvienD/Phu luc HDLD A.pdf'), 'Hồ sơ nhân sự')          # trước đây lọt vào Hợp đồng và đi đầu não

    def test_xep_lai_mot_lan_khi_doi_luat(self):
        kho = tempfile.mkdtemp(dir=TMP)
        db = os.path.join(kho, 'so.db')
        viet(os.path.join(kho, 'Luu-tru', 'NhanvienD', 'HD GTGT 0001234.pdf'), 'x')                       # scan không chữ: xếp theo tên
        viet(os.path.join(kho, 'Luu-tru', 'NhanvienD', 'Phu luc HDLD A.docx'), 'PHU LUC so 2 dieu chinh muc luong ' * 3)
        viet(os.path.join(kho, 'Luu-tru', 'NhanvienD', 'sua tay.pdf'), 'x')
        tai_lieu.quet(kho, db)
        c = tai_lieu.mo(db)
        c.execute("UPDATE tl SET gan=1, loai='Hợp đồng', nhan='', tom='' WHERE ten='HD GTGT 0001234.pdf'")          # xếp theo luật cũ
        c.execute("UPDATE tl SET gan=1, loai='Hợp đồng', nhan='Phụ lục hợp đồng', tom='Điều chỉnh' WHERE ten='Phu luc HDLD A.docx'")   # đầu não đã đặt tên
        c.execute("UPDATE tl SET gan=1, loai='Báo giá', nhan='', tom='', sua=1 WHERE ten='sua tay.pdf'")              # người điều hành đã tự xếp
        c.execute("DELETE FROM luat") if c.execute("SELECT name FROM sqlite_master WHERE name='luat'").fetchone() else None
        c.commit()
        c.close()
        self.assertEqual(tai_lieu.xep_lai_theo_ten(db), 2)
        c = tai_lieu.mo(db)
        self.assertEqual(dict(c.execute('SELECT ten, loai FROM tl').fetchall()),
                         {'HD GTGT 0001234.pdf': 'Hoá đơn', 'Phu luc HDLD A.docx': 'Hồ sơ nhân sự', 'sua tay.pdf': 'Báo giá'})
        c.close()
        self.assertIsNone(tai_lieu.xep_lai_theo_ten(db))                                              # chỉ một lần cho mỗi luật


class PhanQuyenTheoMang(unittest.TestCase):
    """Đặt phan_quyen thì mỗi bàn chỉ thấy file của mình, thư mục chung của công ty trên Drive (B43 thay Chung) và giấy tờ mảng mình; người điều hành ("*") thấy tất cả; mảng khác không lộ cả tên."""

    def setUp(self):
        self.kho = tempfile.mkdtemp(dir=TMP)
        self.db = os.path.join(self.kho, 'so.db')
        keo(self.kho, 'Binh')
        chung_drive(self, 'Duyet')
        for rel, chu in (('Luu-tru/_Drive/Cong-ty/Binh/HD Minh Long.txt', 'Hợp đồng mua bán sắt vụn Minh Long'), ('Luu-tru/_Drive/Cong-ty/Binh/Hoa don Minh Long.txt', 'Hoá đơn GTGT Minh Long'),
                         ('Luu-tru/Mat/HD mat Minh Long.txt', 'Hợp đồng mật Minh Long'), ('Luu-tru/_Drive/Cong-ty/Duyet/Bang gia Minh Long.txt', 'Báo giá chung Minh Long')):
            viet(os.path.join(self.kho, *rel.split('/')), chu)
        tai_lieu.quet(self.kho, self.db)
        c = tai_lieu.mo(self.db)
        for ten, loai in (('HD Minh Long.txt', 'Hợp đồng'), ('Hoa don Minh Long.txt', 'Hoá đơn'), ('HD mat Minh Long.txt', 'Hợp đồng')):
            c.execute('UPDATE tl SET loai=? WHERE ten=?', (loai, ten))
        c.commit()
        c.close()
        self.cu = tai_lieu.PHAN_QUYEN
        tai_lieu.PHAN_QUYEN = lambda: {'Admin': '*', 'KeToan': ['Chứng từ'], 'Binh': ['Hợp đồng']}
        self.addCleanup(setattr, tai_lieu, 'PHAN_QUYEN', self.cu)

    def ten(self, nguoi, hoi='minh long'):
        tra = tai_lieu.xu_ly(self.kho, self.db, nguoi, {'hoi': hoi})[0]
        return sorted(d['goc'] for d in tra.get('ds', []))

    def test_moi_ban_chi_thay_mang_cua_minh(self):
        self.assertEqual(self.ten('KeToan'), ['Bang gia Minh Long.txt', 'Hoa don Minh Long.txt'])            # chứng từ và thư mục chung; hợp đồng không lộ tên
        self.assertEqual(self.ten('Binh'), ['Bang gia Minh Long.txt', 'HD Minh Long.txt', 'Hoa don Minh Long.txt'])   # của mình; kho mật thì không
        self.assertEqual(self.ten('Admin'), ['Bang gia Minh Long.txt', 'HD Minh Long.txt', 'HD mat Minh Long.txt', 'Hoa don Minh Long.txt'])
        self.assertEqual(self.ten('NhanvienD'), ['Bang gia Minh Long.txt'])                                         # chưa được giao mảng nào: chỉ thư mục chung
        tra = tai_lieu.xu_ly(self.kho, self.db, 'KeToan', {'hoi': 'hợp đồng mua bán sắt vụn'})[0]
        self.assertEqual(tra['tt'], 'khong-thay')
        rid = next(d['id'] for d in tai_lieu.tim(self.db, 'minh long', 20)[0] if d['ten'] == 'HD Minh Long.txt')
        self.assertEqual(tai_lieu.xu_ly(self.kho, self.db, 'KeToan', {'chon': rid})[0]['tt'], 'khong-thay')   # xin theo mã cũng không được
        self.assertEqual(tai_lieu.xu_ly(self.kho, self.db, 'Binh', {'chon': rid})[0]['tt'], 'da-giao')


class XepTaiLieu(unittest.TestCase):
    """Bỏ ở B43: xep chỉ chép file trong thư mục bàn (khu 'rieng') sang Luu-tru; máy chủ không còn đọc Nhan-vien nên không còn gì để chép."""


class ChotNgayVaSuaLaNho(unittest.TestCase):
    """Cuối ngày các bàn đẩy cả loạt file tên gì cũng được: máy xử lý hết trong đêm bằng quỹ gọi AI riêng, sáng ra nói rõ mỗi bàn nhận gì, xếp đâu,
    file nào không đọc được. Người điều hành tự tay xếp lại một file thì máy giữ làm mẫu, tài liệu cùng kiểu về sau được dặn theo mẫu đó.
    B43: tài liệu đặt vào Luu-tru (khu còn vào hàng đặt tên). Bỏ test_chot_ngay_dem_theo_ban_va_bao_cao: chot_ngay chỉ đếm file trong thư mục bàn
    (khu 'rieng'), máy chủ không còn đọc Nhan-vien; bỏ phần xep và thư mục Ke-toan của bàn vì cùng lý do."""

    def setUp(self):
        self.kho = tempfile.mkdtemp(dir=TMP)
        self.db = os.path.join(self.kho, 'so.db')
        self.cu = (srv.TL_DB, srv.KHO, srv.dau_nao_nghi, srv.CLAUDE, srv.TL_TRAN, srv.AI_FILE, dict(srv.AI), dict(srv.TL_CHOT), srv.TL_CHOT_FILE, srv.ca_chot, srv.TL_GAN)
        srv.TL_DB, srv.KHO, srv.CLAUDE, srv.TL_GAN = self.db, self.kho, sys.executable, True
        srv.AI_FILE, srv.TL_CHOT_FILE = os.path.join(self.kho, 'goi-ai.json'), os.path.join(self.kho, 'chot-ngay.json')
        srv.AI.update(ngay='', so=0, ten=0, ten_tok=0, bao='')
        srv.TL_CHOT.clear()
        srv.TL_HONG.clear()
        cu_tok, cu_dot = srv.TL_TRAN_TOKEN, dict(srv.TL_DOT)
        self.addCleanup(lambda: (setattr(srv, 'TL_TRAN_TOKEN', cu_tok), srv.TL_DOT.update(cu_dot), srv.TL_UU.clear()))

    def tearDown(self):
        srv.TL_DB, srv.KHO, srv.dau_nao_nghi, srv.CLAUDE, srv.TL_TRAN, srv.AI_FILE = self.cu[:6]
        srv.AI.update(self.cu[6])
        srv.TL_CHOT.clear()
        srv.TL_CHOT.update(self.cu[7])
        srv.TL_CHOT_FILE, srv.ca_chot, srv.TL_GAN = self.cu[8:]

    def day(self, ban, ten, chu):
        viet(os.path.join(self.kho, tai_lieu.LUU_TRU, ban, ten), chu)

    def test_muc_moi_va_muc_giu_rieng_va_so_sach_ke_toan_khong_vao_so(self):
        for m in ('Chấm công', 'Bảng lương', 'Hồ sơ nhân sự', 'Phiếu thu chi', 'Công văn', 'Danh sách'):
            self.assertIn(m, tai_lieu.LOAI)
        self.assertEqual(set(tai_lieu.LOAI) - set(tai_lieu.XEP_LOAI), {'Giấy tờ pháp lý', 'Chấm công', 'Bảng lương', 'Hồ sơ nhân sự', 'Khác'})
        self.day('NhanvienD', 'a1.txt', 'BANG CHAM CONG thang 11 to boc xep, ngay cong tung nguoi ' * 4)
        self.day('NhanvienD', 'a2.txt', 'CONG VAN gui cong ty Hoa Phat ve viec doi lich giao hang ' * 4)
        tai_lieu.quet(self.kho, self.db)
        ds = tai_lieu.can_gan(self.db, 10)
        self.assertEqual(sorted(t for _i, _d, t, _c in ds), ['a2.txt'])          # chấm công: nhạy cảm, không đưa đầu não
        c = tai_lieu.mo(self.db)
        self.assertEqual(c.execute("SELECT loai, gan FROM tl WHERE ten='a1.txt'").fetchone(), ('Chấm công', 1))   # xếp mục theo tiêu đề, giữ tên file
        c.close()
        self.assertIn('Chấm công: bảng chấm công', tai_lieu.loi_gan(ds))

    def test_nguoi_dieu_hanh_xep_lai_thi_may_giu_lam_mau_va_dan_cho_tai_lieu_cung_kieu(self):
        mau = 'BANG KE THU MUA PHE LIEU ngay 14 thang 11 nha cung cap Nguyen Van Teo khoi luong sat nhom dong don gia thanh tien nguoi lap bang thu kho ky ten '
        self.day('NhanvienD', 'scan001.txt', mau * 3)
        tai_lieu.quet(self.kho, self.db)
        ds = tai_lieu.can_gan(self.db, 10)
        tai_lieu.ghi_gan(self.db, ds, json.dumps([{'so': ds[0][0], 'muc': 'Báo cáo', 'ten': 'Báo cáo thu mua', 'tu': ''}], ensure_ascii=False), time.time())
        cu = os.path.join(self.kho, tai_lieu.LUU_TRU, 'NhanvienD', 'scan001.txt')
        self.assertEqual(tai_lieu.mau_giong(self.db, mau), [])                              # chưa ai sửa gì: không có mẫu
        for sai in (('Không có', 'Bảng kê'), ('Danh sách', 'x')):
            self.assertRaises(ValueError, tai_lieu.sua, self.kho, self.db, ds[0][0], sai[0], sai[1], time.time())
        self.assertRaises(ValueError, tai_lieu.sua, self.kho, self.db, 999999, 'Danh sách', 'Bảng kê thu mua', time.time())
        r = tai_lieu.sua(self.kho, self.db, ds[0][0], 'Danh sách', 'Bảng kê thu mua phế liệu - Nguyễn Văn Tèo - 14.11.2026', time.time())
        moi = os.path.join(self.kho, tai_lieu.LUU_TRU, 'Danh sách', 'Bảng kê thu mua phế liệu - Nguyễn Văn Tèo - 14.11.2026.txt')
        self.assertEqual((r['loai'], r['doi'], r['kin'], os.path.isfile(moi), os.path.exists(cu)), ('Danh sách', 1, False, True, False))   # bản trong kho dời sang mục mới
        tai_lieu.quet(self.kho, self.db)
        self.assertEqual((tai_lieu.can_gan(self.db, 10), tai_lieu.thong_ke(self.db)['muc'], tai_lieu.thong_ke(self.db)['mau']), ([], {'Danh sách': 1}, 1))   # không file nào phải đặt tên lại
        self.assertEqual([d['nhan'] for d in tai_lieu.tim(self.db, 'bang ke thu mua teo')[0]], ['Bảng kê thu mua phế liệu - Nguyễn Văn Tèo - 14.11.2026'])
        # hôm sau một bảng kê cùng kiểu tới, tên file tào lao: lời hỏi đầu não có kèm mẫu; giấy tờ khác hẳn thì không kèm
        self.day('Binh', 'IMG_2231.txt', mau.replace('Nguyen Van Teo', 'Tran Thi Hoa').replace('14', '15') * 3)
        self.day('Binh', 'khac.txt', 'HOP DONG VAN CHUYEN giua cong ty va ong Le Van Nam, xe tai 8 tan, cuoc phi theo chuyen, thoi han mot nam ' * 3)
        tai_lieu.quet(self.kho, self.db)
        ds2 = tai_lieu.can_gan(self.db, 10)
        gan = {t: tai_lieu.mau_giong(self.db, c) for _i, _d, t, c in ds2}
        self.assertEqual(([m['loai'] for m in gan['IMG_2231.txt']], gan['khac.txt']), (['Danh sách'], []))
        loi = tai_lieu.loi_gan(ds2, {i: gan[t] for i, _d, t, _c in ds2})
        self.assertEqual(loi.count('Người điều hành đã tự tay xếp một tài liệu cùng kiểu'), 1)
        self.assertIn('vào mục "Danh sách" với tên "Bảng kê thu mua phế liệu - Nguyễn Văn Tèo - 14.11.2026"', loi)
        # sửa thành mục giữ riêng: bản trong kho chung dời vào kho mật, từ đó ai lấy cũng phải được duyệt
        r = tai_lieu.sua(self.kho, self.db, ds[0][0], 'Bảng lương', 'Bảng lương tổ thu mua - 11.2026', time.time())
        self.assertEqual((r['kin'], r['doi'], os.path.exists(moi)), (True, 1, False))
        self.assertTrue(os.path.isfile(os.path.join(self.kho, tai_lieu.LUU_TRU, tai_lieu.MAT, 'Bảng lương', 'Bảng lương tổ thu mua - 11.2026.txt')))
        tai_lieu.quet(self.kho, self.db)
        self.assertEqual([(tai_lieu.quyen('Binh', d), tai_lieu.quyen('NhanvienD', d)) for d in tai_lieu.theo_loai(self.db, 'Bảng lương')], [('duyet', 'duyet')])   # kho mật: bàn nào cũng chờ duyệt
        self.assertEqual(tai_lieu.thong_ke(self.db)['mau'], 1)                              # sửa lại cùng một file: thay mẫu cũ, không chồng thêm

    def test_tim_khong_vo_tai_lieu_khong_lien_quan_va_bat_duoc_khuc_giua_ten_file(self):
        self.day('NhanvienD', 'phieu.txt', 'PHIEU CHI mua van phong pham cho to bao ve ' * 4)
        self.day('NhanvienD', 'bg.txt', 'BAO GIA nhom phe lieu cho cong ty Hoa Phat ' * 4)
        self.day('NhanvienD', 'tt.txt', 'DE NGHI THANH TOAN dot hai cho trung tam y te Vinh Phong ' * 4)
        self.day('NhanvienD', 'zxqkjh8812_final.txt', 'noi dung gi do khong lien quan ' * 4)
        tai_lieu.quet(self.kho, self.db)
        ten = lambda q: sorted(d['ten'] for d in tai_lieu.tim(self.db, q)[0])      # noqa: E731
        self.assertEqual(ten('thanh toan vinh phong'), ['tt.txt'])
        self.assertEqual(ten('thanh toan vinh long cuu'), ['tt.txt'])              # không đủ mọi từ nhưng trúng quá nửa: vẫn ra
        self.assertEqual(ten('giay phep moi truong phong'), [])                    # chỉ dính một chữ "phong" trong năm: không vơ phiếu chi văn phòng phẩm vào
        self.assertEqual(ten('qkjh88'), ['zxqkjh8812_final.txt'])                  # gõ một khúc giữa cái tên gõ bừa
        self.assertEqual((ten('100%'), ten('zz_khong_co')), ([], []))

    def test_ca_dem_co_quy_rieng_het_quy_khong_danh_dau_hong_va_chot_mot_lan(self):
        import re
        D = datetime.datetime
        self.assertEqual([CA_CHOT_THAT(D(2026, 11, 16, 18, 59)), CA_CHOT_THAT(D(2026, 11, 16, 19, 0)), CA_CHOT_THAT(D(2026, 11, 17, 5, 59)), CA_CHOT_THAT(D(2026, 11, 17, 6, 0))],
                         [None, datetime.date(2026, 11, 16), datetime.date(2026, 11, 16), None])                   # thứ hai: từ 19 giờ tới 6 giờ sáng hôm sau
        self.assertEqual([CA_CHOT_THAT(D(2026, 11, 21, 20, 0)), CA_CHOT_THAT(D(2026, 11, 22, 20, 0)), CA_CHOT_THAT(D(2026, 11, 23, 2, 0))], [datetime.date(2026, 11, 21), None, None])   # thứ bảy có, chủ nhật không
        for i in range(10):
            self.day('NhanvienD', 'f%02d.txt' % i, ('HOP DONG so %d mua ban sat vun voi ong A ' % i) * 5)
        tai_lieu.quet(self.kho, self.db)
        goi = []

        def nghi(loi, quy='so', **_k):
            if not srv.ai_xin(quy, len(loi)):
                return '', 'Hôm nay việc đặt tên tài liệu đã chạm trần (khoảng %d token).' % srv.TL_TRAN_TOKEN
            goi.append((quy, loi.count('--- Tài liệu số')))
            return json.dumps([{'so': int(x), 'muc': 'Hợp đồng', 'ten': 'Hợp đồng số %s' % x, 'tu': ''} for x in re.findall(r'--- Tài liệu số (\d+)', loi)]), ''
        srv.dau_nao_nghi, srv.TL_TRAN, srv.TL_TRAN_TOKEN = nghi, 0, 500                 # quỹ đặt tên tính theo lượng chữ: một lô 10 tệp vượt 500 token
        srv.ca_chot = lambda now=None: None
        self.assertEqual((srv.tl_gan(), goi, srv.ai_xem()['ten'], tai_lieu.thong_ke(self.db)['cho_ten'], srv.TL_DOT['loi']), (0, [], 0, 10, 1))   # hết quỹ: không gọi, file vẫn nằm chờ, không bị ghi là không đọc được
        cu_tl = dict(srv.TL)
        self.addCleanup(lambda: (srv.TL.clear(), srv.TL.update(cu_tl)))
        srv.TL.update(tai_lieu.thong_ke(self.db))
        self.assertEqual(srv.tl_tien_do(), {'xong': 0, 'tong': 10, 'con_phut': None, 'nghi': 'tran'})     # trang nói rõ hết quỹ, không bịa số phút
        self.assertIsNone(srv.tl_chot())                                                # chưa tới giờ chốt
        hom = datetime.date.today() if datetime.date.today().weekday() != 6 else datetime.date.today() - datetime.timedelta(days=1)
        srv.ca_chot = lambda now=None: hom
        srv.TL_TRAN_TOKEN = 100000                                                      # quỹ còn: một lô tới 20 tệp, làm tới hết
        srv.TL_DOT.update(loi=0, hong='')                                               # nâng trần trong cau-hinh.json thì máy chủ khởi động lại
        self.assertIsNone(srv.tl_chot())                                                # còn hàng chờ thì chưa chốt
        self.assertEqual((srv.tl_gan(), goi, srv.ai_xem()['so'], srv.ai_xem()['ten'], srv.TL_DOT['loi']), (10, [('ten', 10)], 0, 1, 0))   # đặt tên không ăn vào quỹ của hỏi đáp và quản lý
        self.assertGreater(srv.ai_xem()['ten_tok'], 500)
        self.assertEqual((srv.tl_gan(), srv.tl_tien_do()), (0, None))
        su = []
        cu_emit, srv.emit = srv.emit, lambda loai, text, **k: su.append(text)
        self.addCleanup(setattr, srv, 'emit', cu_emit)
        ck = srv.tl_chot()
        self.assertIsNotNone(ck)        # B43: chot_ngay chỉ đếm file trong thư mục bàn (khu 'rieng'), nên không còn kiểm số đếm và dòng báo
        self.assertEqual((srv.tl_chot(), srv.TL_CHOT['ngay'], os.path.isfile(srv.TL_CHOT_FILE)), (None, hom.isoformat(), True))     # mỗi ngày chốt một lần
        # hết quỹ giữa ca đêm mà còn hàng chờ: vẫn chốt, và nói rõ còn bao nhiêu file sang mai
        self.day('NhanvienD', 'muon.txt', 'BIEN BAN giao nhan hang voi ong C ' * 5)
        tai_lieu.quet(self.kho, self.db)
        srv.TL_CHOT.clear()
        srv.TL_TRAN_TOKEN = 1                                                           # hôm nay đã dùng quá chừng ấy token
        self.assertIsNotNone(srv.tl_chot())
        # người điều hành xếp lại trên trang
        i = tai_lieu.theo_loai(self.db, 'Hợp đồng')[0]['id']
        self.assertIn('error', srv.act({'do': 'doc_sua', 'id': 'x', 'loai': 'Hợp đồng', 'ten': 'abc'}))
        self.assertIn('Không có mục đó', srv.act({'do': 'doc_sua', 'id': i, 'loai': 'Linh tinh', 'ten': 'abc'})['error'])
        r = srv.act({'do': 'doc_sua', 'id': i, 'loai': 'Công nợ', 'ten': 'Đối chiếu công nợ - ông A'})
        self.assertIn('Đã xếp lại', r['msg'])
        self.assertEqual((tai_lieu.lay(self.db, i)['loai'], srv.TL['mau']), ('Công nợ', 1))
        self.assertEqual(sorted(srv.snapshot(0)['muc_luc'])[:3], ['cho_ten', 'chot', 'co_ten'])

    def test_quy_con_it_hon_mot_lo_thi_van_chot_trong_dem(self):
        import re
        for i in range(25):
            self.day('NhanvienD', 'f%02d.txt' % i, ('noi dung giay to so %d cua khach Minh Phat ' % i) * 5)
        tai_lieu.quet(self.kho, self.db)

        def nghi(loi, quy='so', **_k):
            if not srv.ai_xin(quy, len(loi)):
                return '', 'Hôm nay việc đặt tên tài liệu đã chạm trần (khoảng %d token).' % srv.TL_TRAN_TOKEN
            return json.dumps([{'so': int(x), 'muc': 'Hợp đồng', 'ten': 'Hợp đồng số %s' % x, 'tu': ''} for x in re.findall(r'--- Tài liệu số (\d+)', loi)]), ''
        srv.dau_nao_nghi, srv.TL_TRAN, srv.TL_TRAN_TOKEN = nghi, 0, 0
        srv.TL_DOT.update(xong=0, giay=0.0, loi=0, hong='')
        srv.ca_chot = lambda now=None: None
        self.assertEqual(srv.tl_gan(), 20)
        srv.TL_TRAN_TOKEN = srv.ai_xem()['ten_tok'] + 10                               # quỹ hôm nay còn chừng 10 token: chưa cạn, nhưng không đủ cho lô 5 tệp còn lại
        self.assertEqual((srv.tl_gan(), srv.TL_DOT['hong'], srv.ten_con()), (0, 'tran', True))
        hom = datetime.date.today() if datetime.date.today().weekday() != 6 else datetime.date.today() - datetime.timedelta(days=1)
        srv.ca_chot = lambda now=None: hom
        ck = srv.tl_chot()                                                              # không chờ cả đêm một lô không bao giờ được gọi
        self.assertIsNotNone(ck)        # B43: chot_ngay không còn đếm (chỉ đếm khu 'rieng'), chỉ kiểm có chốt


class DatTenNhieuTaiLieu(unittest.TestCase):
    """B33: hàng nghìn tệp dồn lên một lúc. Tên đã rõ hay tiêu đề kèm số hiệu thì máy tự đặt, không gọi Claude; còn lại gọi Claude theo lô lớn,
    gọi liền khi hàng còn, nghỉ lâu dần khi Claude hỏng; tệp đang được tìm đặt trước; trang thấy tiến độ đo thật; tìm theo tên, nội dung dùng được ngay.
    B43: tài liệu đặt vào Luu-tru (còn vào hàng đặt tên). Máy chỉ tự đặt tên (tu_dat) cho file trong thư mục bàn, không cho Luu-tru hay bản kéo Drive:
    phần quét của test_may_tu_dat_ten_ro_... và phần xep của test_anh_scan_... bỏ, chỉ giữ phần kiểm hàm thuần."""
    HD = 'CÔNG TY TNHH THÉP AN PHÁT\nHỢP ĐỒNG MUA BÁN PHẾ LIỆU\nSố: 12/2026/HĐMB\nBên A: Công ty TNHH Thép An Phát\nĐiều 1: hàng hoá là sắt vụn các loại'

    def setUp(self):
        self.kho = tempfile.mkdtemp(dir=TMP)
        self.db = os.path.join(self.kho, 'so.db')
        cu = (srv.TL_DB, srv.KHO, srv.dau_nao_nghi, srv.CLAUDE, srv.TL_GAN, [dict(x) for x in (srv.TL, srv.TL_DOT, srv.TL_UU, srv.TL_HONG)])

        def tra():
            srv.TL_DB, srv.KHO, srv.dau_nao_nghi, srv.CLAUDE, srv.TL_GAN = cu[:5]
            for x, y in zip((srv.TL, srv.TL_DOT, srv.TL_UU, srv.TL_HONG), cu[5]):
                x.clear()
                x.update(y)
        self.addCleanup(tra)
        srv.TL_DB, srv.KHO, srv.CLAUDE, srv.TL_GAN = self.db, self.kho, sys.executable, True
        srv.TL_DOT.update(xong=0, giay=0.0, loi=0, hong='')
        srv.TL_UU.clear()
        srv.TL_HONG.clear()
        self.goi = []

    def nghi(self, loi, quy='so', **_k):
        """Claude giả: đặt tên mọi tài liệu trong lời dặn, ghi lại lô gồm những mã nào."""
        import re
        so = [int(x) for x in re.findall(r'--- Tài liệu số (\d+)', loi)]
        self.goi.append(so)
        return json.dumps([{'so': x, 'muc': 'Biên bản', 'ten': 'Biên bản số %d' % x, 'tu': ''} for x in so]), ''

    def day(self, ten, chu, ban='NhanvienD', luc=None):
        p = os.path.join(self.kho, tai_lieu.LUU_TRU, ban, ten)
        viet(p, chu)
        if luc:
            os.utime(p, (luc, luc))

    def test_may_tu_dat_ten_ro_va_tieu_de_kem_so_hieu_khong_goi_claude(self):
        chu = 'giấy tờ gửi khách trong tháng, bên nhận ký xác nhận ở cuối trang'
        self.assertEqual(tai_lieu.tu_dat('Nhan-vien/NhanvienD/Hoa don GTGT Minh Long 0001234.pdf', 'rieng', chu)[:2], ('Hoá đơn', 'Hoa don GTGT Minh Long 0001234'))
        for duong in ('Nhan-vien/NhanvienD/HD Minh Long.docx', 'Nhan-vien/NhanvienD/bao gia.txt', 'Nhan-vien/NhanvienD/scan_0042.pdf', 'Nhan-vien/NhanvienD/Bang luong T10 Nguyen Van A.xlsx'):
            self.assertIsNone(tai_lieu.tu_dat(duong, 'rieng', chu), duong)         # HĐ trơn, chỉ có tên loại, tên gõ bừa, giấy tờ nhạy cảm: không tự đặt
        self.assertIsNone(tai_lieu.tu_dat('Nhan-vien/NhanvienD/Hoa don GTGT Minh Long 0001234.pdf', 'rieng', ''))   # ảnh, bản scan không có chữ: không biết có nhạy cảm không
        self.assertIsNone(tai_lieu.tu_dat('Nhan-vien/NhanvienD/Bao gia Minh Long.docx', 'rieng', self.HD))   # tên nói báo giá, tiêu đề nói hợp đồng: để đầu não đọc
        self.assertIsNone(tai_lieu.tu_dat('Nhan-vien/NhanvienD/scan_0042.docx', 'rieng', self.HD))          # B41: tên đặt phải có ngày: tài liệu không ghi ngày thì để đầu não
        loai, ten, tom = tai_lieu.tu_dat('Nhan-vien/NhanvienD/scan_0042.docx', 'rieng', self.HD + '\nNgày 05/11/2026')   # tiêu đề kèm số hiệu: bộ nhận biết của chỉ mục tri thức
        self.assertEqual((loai, ten), ('Hợp đồng', 'Hợp đồng mua bán phế liệu số 12 2026 HĐMB - Công ty TNHH Thép An Phát - 05.11.2026'))
        for ten in ('HD_ThepTuanPhat_2026-11-05.docx', 'BaoGia_CoKhiHoaPhu_2026-11-20.xlsx'):           # tên chuẩn Loai_DoiTac_Ngay: giữ nguyên
            self.assertEqual(tai_lieu.tu_dat('Nhan-vien/NhanvienD/' + ten, 'rieng', self.HD + '\nNgày 05/11/2026')[1], os.path.splitext(ten)[0])
        self.assertTrue('12/2026/HĐMB' in tom and 'Thép An Phát' in tom, tom)

    def test_tai_lieu_nguoi_dieu_hanh_da_xep_may_khong_tu_dat_lai(self):
        ten = 'Bao gia Thep Viet thang 11.txt'
        p = keo(self.kho, 'NhanvienD', ten)       # bản kéo Drive: sua không dời file như với Luu-tru, đọc lại đúng dòng đó
        viet(p, 'Báo giá sắt vụn gửi Thép Việt tháng 11, giao tại bãi ' * 3)
        tai_lieu.quet(self.kho, self.db)
        i = tai_lieu.lay_duong(self.db, os.path.relpath(p, self.kho))['id']
        tai_lieu.sua(self.kho, self.db, i, 'Hợp đồng', 'Hợp đồng riêng Thép Việt', time.time() - 2 * 86400)   # người điều hành xếp lại từ hôm kia
        viet(p, 'Báo giá sắt vụn gửi Thép Việt tháng 11, bản sửa giá mới ' * 3)    # nội dung đổi: sổ đọc lại
        os.utime(p, (time.time() + 60, time.time() + 60))
        tai_lieu.quet(self.kho, self.db)
        tai_lieu.can_gan(self.db)
        c = tai_lieu.mo(self.db)
        self.assertEqual(c.execute('SELECT loai, nhan, sua FROM tl WHERE id=?', (i,)).fetchone(), ('Hợp đồng', 'Hợp đồng riêng Thép Việt', 1))  # đổi mục là đổi ai xem được
        c.close()

    def test_anh_scan_it_chu_ten_ro_khong_dat_ten_khong_chep_sang_luu_tru(self):
        ten = 'Hoa don GTGT Minh Long 0001234.txt'
        self.day(ten, 'HD 0001234', luc=time.time() - 86400)                     # bản scan: gần như không có chữ, không biết có nhạy cảm không
        tai_lieu.quet(self.kho, self.db)
        c = tai_lieu.mo(self.db)
        self.assertEqual(c.execute('SELECT gan, nhan FROM tl WHERE ten=?', (ten,)).fetchone(), (0, ''))
        c.close()
        self.assertEqual(tai_lieu.can_gan(self.db), [])                           # xếp mục theo tên, không đặt tên, không đưa Claude
        d = tai_lieu.lay_duong(self.db, os.path.join(tai_lieu.LUU_TRU, 'NhanvienD', ten))
        self.assertEqual((d['loai'], d['nhan']), ('Hoá đơn', ''))

    def test_claude_qua_gio_khong_chay_khong_tra_loi_chi_nghi_khong_ghi_khong_doc_duoc(self):
        for i in range(3):
            self.day('g%d.txt' % i, ('bien ban giao nhan lan %d ' % i) * 5)
        tai_lieu.quet(self.kho, self.db)
        for hong in ('Đầu não nghĩ quá 7 phút nên em dừng lại. Viết mục tiêu gọn hơn rồi lập lại.', 'Không chạy được Claude trên máy chủ.', 'Đầu não không trả lời.'):
            srv.dau_nao_nghi = lambda loi, quy='so', h=hong, **k: ('', h)
            self.assertEqual([srv.tl_gan() for _ in range(4)], [0, 0, 0, 0], hong)
        self.assertEqual((tai_lieu.thong_ke(self.db)['cho_ten'], srv.TL_DOT['loi'], srv.TL_DOT['hong']), (3, 12, 'loi'))   # tệp vẫn chờ, vòng nghỉ lâu dần
        srv.dau_nao_nghi = lambda loi, quy='so', **k: ('Em chưa chắc tên các file này.', '')   # Claude trả lời mà không đọc được: ba lần liền mới thôi
        self.assertEqual([srv.tl_gan() for _ in range(3)], [0, 0, 3])
        self.assertEqual(tai_lieu.thong_ke(self.db)['cho_ten'], 0)

    def test_lo_lon_goi_lien_khi_hang_con_nghi_lau_dan_khi_claude_hong(self):
        for i in range(25):
            self.day('f%02d.txt' % i, ('noi dung giay to so %d cua khach Minh Phat ' % i) * 5)
        tai_lieu.quet(self.kho, self.db)
        srv.dau_nao_nghi = self.nghi
        self.assertEqual([srv.tl_gan(), srv.tl_gan(), srv.tl_gan()], [20, 5, 0])      # trước đây 4 tệp một lần
        self.assertEqual([len(x) for x in self.goi], [20, 5])
        # nhịp vòng: vừa xong một lô thì gọi tiếp ngay (trước đây ngủ 15 giây); hàng rỗng 90 giây; hỏng liền nhau thì nghỉ lâu dần tới 30 phút
        self.assertEqual([tai_lieu.nghi_gan(n, loi) for n, loi in ((20, 0), (0, 0), (0, 1), (0, 2), (0, 9))], [1, 90, 180, 360, 1800])
        # lời dặn (qua stdin) dài quá trần thì bớt tài liệu cuối lô, chúng chờ lần sau; luôn giữ ít nhất một
        ds = [(i, 'd', 't%d.txt' % i, 'chu ' * 1000) for i in range(20)]
        lo, loi = tai_lieu.lo_gan(ds, toi_da=20000)
        self.assertTrue(0 < len(lo) < 20 and len(loi) <= 20000, len(lo))
        self.assertEqual((len(tai_lieu.lo_gan(ds, toi_da=10)[0]), len(tai_lieu.lo_gan(ds)[0])), (1, 20))
        self.assertLessEqual(len(tai_lieu.lo_gan(ds)[1]), tai_lieu.LOI_GAN_TOI_DA)
        # Claude hết lượt (mã thoát khác 0): tệp vẫn chờ, không bị ghi "không đọc được" dù hỏng nhiều lần liền; vòng ghi lại để nghỉ lâu dần
        for i in range(3):
            self.day('g%d.txt' % i, ('bien ban giao nhan lan %d ' % i) * 5)
        tai_lieu.quet(self.kho, self.db)
        srv.dau_nao_nghi = lambda loi, quy='so', **k: ('', "Claude trên máy chủ dừng giữa chừng (mã 1). You've hit your limit · resets 3am")
        self.assertEqual([srv.tl_gan() for _ in range(4)], [0, 0, 0, 0])
        self.assertEqual((tai_lieu.thong_ke(self.db)['cho_ten'], srv.TL_DOT['loi'], srv.TL_DOT['hong']), (3, 4, 'loi'))

    def test_tep_dang_duoc_tim_dat_ten_truoc(self):
        t0 = time.time() - 3600
        for i in range(30):
            self.day('f%02d.txt' % i, ('giay to so %d cua khach Minh Phat ' % i) * 5, luc=t0 + i)
        tai_lieu.quet(self.kho, self.db)
        cu = tai_lieu.lay_duong(self.db, os.path.join(tai_lieu.LUU_TRU, 'NhanvienD', 'f00.txt'))['id']
        self.assertEqual([t for _i, _d, t, _c in tai_lieu.can_gan(self.db, 2)], ['f29.txt', 'f28.txt'])    # mặc định: mới trước
        j = post('/api/act', {'do': 'doc_tim', 'q': 'f00'})[1]                        # người điều hành tìm đúng tệp cũ nhất
        self.assertEqual([d['file'] for d in j['ds']], ['f00.txt'])
        self.assertIn(cu, srv.TL_UU)
        srv.dau_nao_nghi = self.nghi
        self.assertEqual(srv.tl_gan(), 20)
        self.assertEqual(self.goi[0][0], cu)                                          # tệp vừa được tìm đi đầu lô
        self.assertNotIn(cu, srv.TL_UU)

    def test_tim_duoc_ngay_khi_hang_dat_ten_chua_xong(self):
        for i in range(30):
            self.day('IMG_%04d.txt' % i, ('BIEN BAN giao nhan lo sat so %d cho khach Hoang Long ' % i) * 3)
        viet(keo(self.kho, 'Binh', 'Hoa don GTGT Hoang Long 0007788.txt'), 'Hoá đơn GTGT bán sắt cho Hoàng Long ' * 3)   # bản kéo Drive: xếp mục theo tên ngay
        tai_lieu.quet(self.kho, self.db)
        self.assertEqual(tai_lieu.thong_ke(self.db)['cho_ten'], 30)                    # chưa tệp nào qua Claude
        self.assertEqual([d['ten'] for d in tai_lieu.tim(self.db, 'IMG_0007')[0]], ['IMG_0007.txt'])          # theo tên file
        tra = tai_lieu.xu_ly(self.kho, self.db, 'NhanvienD', {'hoi': 'bien ban lo sat so 17 hoang long'})[0]     # theo chữ bên trong
        self.assertEqual((tra['tt'], tra['ds'][0]['goc']), ('chon', 'IMG_0017.txt'))
        cu = tai_lieu.PHAN_QUYEN
        self.addCleanup(setattr, tai_lieu, 'PHAN_QUYEN', cu)
        tai_lieu.PHAN_QUYEN = lambda: {'Admin': '*', 'KeToan': ['Chứng từ']}
        tra = tai_lieu.xu_ly(self.kho, self.db, 'KeToan', {'hoi': 'hoa don hoang long 0007788'})[0]       # bàn kế toán: hoá đơn của bàn khác thấy ngay,
        self.assertEqual((tra['tt'], tra['ds'][0]['goc']), ('chon', 'Hoa don GTGT Hoang Long 0007788.txt'))   # không chờ Claude xếp mục

    def test_trang_thay_tien_do_do_that(self):
        self.assertIsNone(tai_lieu.tien_do_gan(0, 0, 0))
        self.assertEqual(tai_lieu.tien_do_gan(0, 50, 0), {'xong': 0, 'tong': 50, 'con_phut': None})   # chưa đo được lần gọi nào: không đoán số phút
        self.assertEqual(tai_lieu.tien_do_gan(20, 30, 60.0), {'xong': 20, 'tong': 50, 'con_phut': 2})  # ba giây một tệp, còn 30 tệp: khoảng 2 phút
        for i in range(25):
            self.day('f%02d.txt' % i, ('noi dung giay to so %d cua khach Minh Phat ' % i) * 5)
        tai_lieu.quet(self.kho, self.db)
        srv.TL.update(tai_lieu.thong_ke(self.db))
        self.assertEqual(srv.snapshot(0)['muc_luc']['dat_ten'], {'xong': 0, 'tong': 25, 'con_phut': None, 'nghi': ''})
        srv.dau_nao_nghi = lambda loi, quy='so', **k: (time.sleep(0.05), self.nghi(loi, quy))[1]     # một lần gọi tốn thời gian thật: có số đo
        self.assertEqual(srv.tl_gan(), 20)
        ml = srv.snapshot(0)['muc_luc']
        self.assertEqual((ml['dat_ten'], len(ml['goi'])), ({'xong': 20, 'tong': 25, 'con_phut': 1, 'nghi': ''}, 2))   # khoá cũ giữ nguyên nghĩa
        srv.TL_GAN = False
        self.assertEqual(srv.tl_tien_do()['nghi'], 'tat')
        srv.TL_GAN = True
        self.assertEqual((srv.tl_gan(), srv.tl_gan(), srv.snapshot(0)['muc_luc']['dat_ten']), (5, 0, None))

    TL_JS = r'''
const vm=require('vm'),fs=require('fs');const els={};
function el(id){return els[id]||(els[id]={id,h:{},hidden:false,innerHTML:'',textContent:'',value:'',dataset:{},style:{},classList:{add(){},remove(){},toggle(){}},
  addEventListener(t,f){this.h[t]=f},querySelector(s){return el(id+' '+s)},querySelectorAll(){return[]},closest(){return null}})}
const ctx={$:el,live:true,tramOn:false,HOST_MOI:false,LIVE:{},esc:s=>String(s),ago:()=>'vừa xong',short:s=>s,toast(){},poll:async()=>{},hostAct:async()=>({}),console,
  window:{addEventListener(){},removeEventListener(){},matchMedia:()=>({matches:false,addEventListener(){}})},setTimeout:()=>0,setInterval:()=>0,
  requestAnimationFrame:()=>0,localStorage:{getItem:()=>null,setItem(){}},location:{hash:'',search:''},navigator:{},MutationObserver:class{observe(){}},
  document:{addEventListener(){},querySelector(){return null},querySelectorAll(){return[]},createElement(){return el('tao')}}};
vm.createContext(ctx);vm.runInContext(fs.readFileSync(process.argv[1],'utf8'),ctx);
const kq=[];
for(const d of JSON.parse(process.argv[2])){ctx.LIVE={muc_luc:{tong:100,cho_ten:d?d.tong-d.xong:0,dat_ten:d}};ctx.renderTl();kq.push(els['tl-dem'].textContent)}
ctx.live=false;ctx.renderTl();kq.push(els['khotl'].hidden);
console.log(JSON.stringify(kq));
'''

    def test_trang_viet_tien_do_bang_loi_thuong(self):
        """Chạy renderTl thật của ke-hoach.js bằng Node: dòng tiến độ đặt tên trên thẻ Tài liệu, chế độ mô phỏng không hiện thẻ."""
        import shutil
        import subprocess
        node = shutil.which('node')
        if not node:
            self.skipTest('máy này không có Node')
        ca = [{'xong': 20, 'tong': 50, 'con_phut': 2, 'nghi': ''}, {'xong': 20, 'tong': 500, 'con_phut': 150, 'nghi': ''}, {'xong': 0, 'tong': 50, 'con_phut': None, 'nghi': ''},
              {'xong': 20, 'tong': 50, 'con_phut': 2, 'nghi': 'tran'}, {'xong': 20, 'tong': 50, 'con_phut': 2, 'nghi': 'loi'}, {'xong': 0, 'tong': 7, 'con_phut': None, 'nghi': 'tat'}, None]
        r = subprocess.run([node, '-e', self.TL_JS, os.path.join(HERE, 'src', 'js', 'ke-hoach.js'), json.dumps(ca)], capture_output=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr.decode('utf-8', 'replace'))
        d = json.loads(r.stdout.decode('utf-8').strip().splitlines()[-1])
        self.assertEqual(d, ['100 tài liệu trong sổ. Đang đặt tên và xếp mục 20/50 tệp, còn khoảng 2 phút',
                             '100 tài liệu trong sổ. Đang đặt tên và xếp mục 20/500 tệp, còn khoảng 3 giờ',
                             '100 tài liệu trong sổ. Đang đặt tên và xếp mục 0/50 tệp',
                             '100 tài liệu trong sổ. Đã đặt tên 20/50 tệp, hôm nay hết hạn mức gọi AI nên mai làm tiếp',
                             '100 tài liệu trong sổ. Đã đặt tên 20/50 tệp, Claude trên máy chủ đang lỗi nên tạm nghỉ rồi thử lại',
                             '100 tài liệu trong sổ, 7 đang chờ đặt tên (việc đặt tên đang tắt hoặc máy chủ chưa có Claude)',
                             '100 tài liệu trong sổ', True])


def _zip(p, phan, nen=zipfile.ZIP_STORED):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with zipfile.ZipFile(p, 'w', nen) as z:
        for ten, x in phan.items():
            z.writestr(ten, x)


def _thu_tai():
    """Bộ sinh tệp mẫu của công cụ thử tải (docx, xlsx đúng chuẩn Office): mẫu chung cho bài so với markitdown."""
    sp = importlib.util.spec_from_file_location('thu_tai_mau', os.path.join(GOC, 'cong-cu', 'thu-tai.py'))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


class SoMucLucNhieuTep(unittest.TestCase):
    """B33d: đổ nhiều tài liệu một lúc. Word, Excel, PowerPoint đọc thẳng từ tệp nén (markitdown chỉ dự phòng, một luồng); sổ chỉ tính giờ đọc
    vào hạn mỗi lượt và còn file chờ thì lượt kế chạy liền, không nghỉ 60 giây."""

    class Gia:
        def __init__(self):
            self.goi = []

        def convert(self, p):
            self.goi.append(os.path.basename(p))
            return type('R', (), {'text_content': 'chữ của markitdown'})()

    def setUp(self):
        self.mid = list(tai_lieu._MID)
        self.addCleanup(lambda: tai_lieu._MID.__setitem__(slice(None), self.mid))
        self.gia = self.Gia()
        tai_lieu._MID[:] = [self.gia]
        self.d = tempfile.mkdtemp(prefix='tl-zip-', dir=TMP)

    def test_office_doc_thang_tep_nen_khong_goi_markitdown(self):
        w = os.path.join(self.d, 'hd.docx')
        _zip(w, {'word/document.xml': '<w:document xmlns:w="x"><w:body><w:p><w:r><w:t>Hợ</w:t></w:r><w:r><w:t xml:space="preserve">p đồng </w:t></w:r>'
                 '<w:r><w:t>NhanvienE&amp;Long</w:t><w:tab/><w:t>HĐ-12/2026</w:t></w:r></w:p><w:p><w:r><w:t>Bên</w:t><w:br/><w:t>bán</w:t></w:r></w:p>'
                 '<w:p><w:r><w:delText>chữ đã xoá</w:delText></w:r></w:p></w:body></w:document>',
                 'word/footnotes.xml': '<w:footnotes xmlns:w="x"><w:footnote><w:p><w:r><w:t>Chú thích Tân Tiến</w:t></w:r></w:p></w:footnote></w:footnotes>'})
        x = os.path.join(self.d, 'bg.xlsx')
        _zip(x, {'xl/sharedStrings.xml': '<sst><si><t>Đại Phát</t></si></sst>',
                 'xl/worksheets/sheet1.xml': '<worksheet><sheetData><row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1"><v>187654321</v></c></row></sheetData></worksheet>',
                 'xl/workbook.xml': '<workbook><sheets><sheet name="Công nợ &amp; thu" sheetId="1"/><sheet name="Tổng" sheetId="2"/></sheets></workbook>'})
        s = os.path.join(self.d, 'tb.pptx')
        _zip(s, {'ppt/slides/slide2.xml': '<p:sld xmlns:a="y"><a:p><a:r><a:t>Trang</a:t></a:r><a:r><a:t> hai</a:t></a:r></a:p></p:sld>',
                 'ppt/slides/slide10.xml': '<p:sld xmlns:a="y"><a:p><a:r><a:t>Trang mười</a:t></a:r></a:p></p:sld>',
                 'ppt/slides/slide1.xml': '<p:sld xmlns:a="y"><a:p><a:r><a:t>Mở</a:t></a:r><a:br><a:rPr/></a:br><a:r><a:t>đầu</a:t></a:r></a:p></p:sld>'})
        self.assertEqual(tai_lieu.doc_chu_kem(w), ('Hợp đồng Minh&Long HĐ-12/2026\nBên\nbán\nChú thích Tân Tiến', ''))   # từ bị Word cắt đôi được nối lại
        self.assertEqual(tai_lieu.doc_chu(x), 'Đại Phát | 187654321\nCông nợ & thu | Tổng')                # tên trang tính tìm được như markitdown
        self.assertEqual(tai_lieu.doc_chu(s), 'Mở\nđầu\nTrang hai\nTrang mười')                 # trang chiếu theo số, không theo thứ tự trong tệp nén
        self.assertEqual(self.gia.goi, [])
        from thienkhu import phien_ban
        self.assertEqual(phien_ban.doc_dong_kem(x), (['chữ của markitdown'], ''))   # sổ phiên bản giữ bộ đọc cũ: sha_chu các bản đã ghi không lệch
        self.assertEqual(self.gia.goi, ['bg.xlsx'])

    def test_tep_hong_hay_khong_ra_chu_moi_nho_markitdown(self):
        hong = os.path.join(self.d, 'hong.docx')
        viet(hong, 'không phải tệp nén')
        rong = os.path.join(self.d, 'rong.xlsx')
        _zip(rong, {'xl/workbook.xml': '<workbook/>'})
        cu = os.path.join(self.d, 'cu.xls')
        viet(cu, 'excel đời cũ')
        for p in (hong, rong, cu):
            self.assertEqual(tai_lieu.doc_chu(p), 'chữ của markitdown')
        self.assertEqual(self.gia.goi, ['hong.docx', 'rong.xlsx', 'cu.xls'])
        tai_lieu._MID[:] = [None]                                             # máy chưa có markitdown: không ra chữ thì vẫn tìm theo tên
        self.assertEqual(tai_lieu.doc_chu_kem(hong), ('', ''))

    def test_phan_xml_bung_qua_lon_chi_doc_mot_phan(self):
        w = os.path.join(self.d, 'lon.docx')
        _zip(w, {'word/document.xml': '<w:p><w:r><w:t>đầu</w:t></w:r></w:p>' + ' ' * (tai_lieu.TOI_DA_XML + 10) + '<w:p><w:r><w:t>cuối</w:t></w:r></w:p>'})
        self.assertEqual(tai_lieu.doc_chu_kem(w), ('đầu', tai_lieu.MOT_PHAN_BUNG))

    def test_tran_chung_ca_tep_khong_bung_het_cac_phan(self):
        """Mỗi phần dưới trần một phần mà cả tệp có nhiều phần (60 trang chiếu x 32 MB = ~1,9 GB): cả tệp có trần byte bung và trần ký tự;
        quá thì không bung tiếp phần sau và báo chỉ đọc một phần."""
        from unittest import mock
        s = os.path.join(self.d, 'nhieu.pptx')
        _zip(s, {'ppt/slides/slide%d.xml' % i: '<p:sld xmlns:a="y"><a:p><a:r><a:t>Trang %d</a:t></a:r></a:p>%s</p:sld>' % (i, ' ' * 900)
                 for i in range(1, 61)})
        doc, goc = [], tai_lieu._xml
        with mock.patch.object(tai_lieu, '_xml', lambda *a: doc.append(a[1]) or goc(*a)), mock.patch.object(tai_lieu, 'TOI_DA_XML', 2000), \
                mock.patch.object(tai_lieu, 'TOI_DA_BUNG', 5000):
            chu, mp = tai_lieu.doc_chu_kem(s)
        self.assertEqual((chu.split('\n')[:2], mp), (['Trang 1', 'Trang 2'], tai_lieu.MOT_PHAN_BUNG))
        self.assertLessEqual(len(doc), 6)                                      # ~5.000 byte bung: năm, sáu trang chiếu, không phải 60
        del doc[:]
        with mock.patch.object(tai_lieu, '_xml', lambda *a: doc.append(a[1]) or goc(*a)), mock.patch.object(tai_lieu, 'TOI_DA_CHU', 20):
            self.assertEqual(tai_lieu.doc_chu_kem(s), ('Trang 1\nTrang 2\nTran', 'Chỉ đọc một phần: 20 ký tự đầu'))
        self.assertEqual(len(doc), 3)                                          # đủ chữ thì thôi bung

    def test_bom_zip_khong_giao_cho_markitdown(self):
        """Phần đã đọc tới trần toàn dấu cách (bom zip thường gặp): không ra chữ nhưng đã vượt trần thì không giao cho markitdown (bung hết,
        không trần), kể cả đường sổ phiên bản (markitdown trước): tệp khai bung quá trần thì markitdown không chạy."""
        from unittest import mock
        w = os.path.join(self.d, 'bom.docx')
        _zip(w, {'word/document.xml': '<w:document><w:body>' + ' ' * 5000 + '<w:p><w:r><w:t>chữ</w:t></w:r></w:p></w:body></w:document>'},
             zipfile.ZIP_DEFLATED)
        with mock.patch.object(tai_lieu, 'TOI_DA_XML', 1000), mock.patch.object(tai_lieu, 'TOI_DA_BUNG', 2000):
            self.assertEqual(tai_lieu.doc_chu_kem(w), ('', tai_lieu.MOT_PHAN_BUNG))
            self.assertEqual(tai_lieu.doc_chu_kem(w, zip_truoc=False), ('', tai_lieu.MOT_PHAN_BUNG))
        self.assertEqual(self.gia.goi, [])

    def test_phan_nen_bzip2_lzma_khong_bung(self):
        """bzip2, lzma: zipfile bung cả khúc nén một lúc (tệp 482 byte ra 300 MB) rồi mới cắt, trần không chặn được. Office không ghi hai kiểu
        này: không bung, coi như vượt trần, markitdown cũng không chạy."""
        for nen in (zipfile.ZIP_BZIP2, zipfile.ZIP_LZMA):
            w = os.path.join(self.d, 'nen%d.docx' % nen)
            _zip(w, {'word/document.xml': '<w:p><w:r><w:t>chữ</w:t></w:r></w:p>'}, nen)
            self.assertEqual(tai_lieu.doc_chu_kem(w), ('', tai_lieu.MOT_PHAN_BUNG), nen)
            self.assertEqual(tai_lieu.doc_chu_kem(w, zip_truoc=False), ('', tai_lieu.MOT_PHAN_BUNG), nen)
        self.assertEqual(self.gia.goi, [])

    def test_xml_la_doc_nhanh(self):
        """Tệp nén vài trăm byte chứa XML lạ (thẻ không đóng, thuộc tính dài, [ không đóng): regex vắt qua dấu < chạy bậc hai, giữ GIL làm
        đứng cả máy chủ (48 KB: 7 giây). Mỗi mẫu ~100 KB phải đọc dưới 2 giây."""
        def lap(s):
            return s * (100000 // len(s) + 1)
        tang = '<worksheet><sheetData><row r="1"><c r="A1" s="0"><v>1</v></c></row></sheetData></worksheet>'
        mau = {
            'trang tính <c': ('.xlsx', {'xl/worksheets/sheet1.xml': tang + lap('<c ')}),
            'trang tính <row': ('.xlsx', {'xl/worksheets/sheet1.xml': tang + lap('<row ')}),
            'thuộc tính dài': ('.xlsx', {'xl/worksheets/sheet1.xml': '<worksheet><sheetData><row r="1"><c ' + 'a' * 100000 + '><v>1</v></c></row></sheetData></worksheet>'}),
            'sharedStrings <si': ('.xlsx', {'xl/sharedStrings.xml': '<sst>' + lap('<si '), 'xl/worksheets/sheet1.xml': tang}),
            'styles <numFmt': ('.xlsx', {'xl/styles.xml': '<styleSheet>' + lap('<numFmt '), 'xl/worksheets/sheet1.xml': tang}),
            'styles <xf': ('.xlsx', {'xl/styles.xml': '<styleSheet><cellXfs>' + lap('<xf ') + '</cellXfs></styleSheet>', 'xl/worksheets/sheet1.xml': tang}),
            'formatCode [[[': ('.xlsx', {'xl/styles.xml': '<styleSheet><numFmts><numFmt numFmtId="164" formatCode="' + '[' * 100000 + '"/></numFmts>'
                                          '<cellXfs><xf numFmtId="164"/></cellXfs></styleSheet>', 'xl/worksheets/sheet1.xml': tang}),
            'workbook <sheet': ('.xlsx', {'xl/workbook.xml': '<workbook><sheets>' + lap('<sheet '), 'xl/worksheets/sheet1.xml': tang}),
            'docx <w:t': ('.docx', {'word/document.xml': '<w:document><w:body><w:p><w:r><w:t>chữ</w:t></w:r></w:p>' + lap('<w:t ')}),
            'pptx <a:t': ('.pptx', {'ppt/slides/slide1.xml': '<p:sld><a:p><a:r><a:t>chữ</a:t></a:r></a:p>' + lap('<a:t ')}),
        }
        for ten, (duoi, phan) in mau.items():
            p = os.path.join(self.d, 'la' + duoi)
            _zip(p, phan, zipfile.ZIP_DEFLATED)
            bd = time.monotonic()
            tai_lieu._zip_chu(p, duoi)
            self.assertLess(time.monotonic() - bd, 2, ten)

    def test_xlsx_nhieu_hang_trong_doc_nhanh(self):
        """Hàng trống có định dạng (<row .../>) ở cuối trang tính, Excel hay ghi: 40.000 hàng (tệp ~100 KB) đọc dưới 2 giây.
        Regex cũ vắt từ <row/> tới </row> kế tiếp chạy bậc hai: 259 giây."""
        x = os.path.join(self.d, 'trong.xlsx')
        _zip(x, {'xl/worksheets/sheet1.xml': '<worksheet><sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>Đầu</t></is></c></row><row r="2"/>'
                 '<row r="3"><c r="A3"><v>7</v></c><c r="B3" s="1"/></row>' + ''.join('<row r="%d" spans="1:3" ht="15"/>' % i for i in range(4, 40004))
                 + '</sheetData></worksheet>'})
        bd = time.monotonic()
        self.assertEqual(tai_lieu.doc_chu_kem(x), ('Đầu\n7', ''))
        self.assertLess(time.monotonic() - bd, 2)

    def test_o_ngay_cua_excel_ra_ngay_thang_nam(self):
        """Ô có kiểu ngày (numFmt trong styles.xml) ra dd/mm/yyyy như người dùng gõ khi tìm, không ra số sê-ri; số tiền, khoảng giờ giữ số."""
        kieu = ('<styleSheet><numFmts count="3"><numFmt numFmtId="164" formatCode="dd/mm/yyyy"/><numFmt formatCode="#,##0 &quot;VND&quot;" numFmtId="165"/>'
                '<numFmt numFmtId="166" formatCode="[h]:mm"/></numFmts><cellStyleXfs count="1"><xf numFmtId="14"/></cellStyleXfs>'
                '<cellXfs count="7"><xf numFmtId="0"/><xf numFmtId="164"><alignment/></xf><xf numFmtId="14"/><xf numFmtId="22"/><xf numFmtId="21"/>'
                '<xf numFmtId="165"/><xf numFmtId="166"/></cellXfs></styleSheet>')
        tang = ('<worksheet><sheetData><row r="1"><c r="A1" s="1"><v>45306</v></c><c r="B1" s="2" t="n"><v>45657</v></c><c r="C1" s="3"><v>45356.61458333334</v></c>'
                '<c r="D1" s="4"><v>0.3541666666666667</v></c><c r="E1" s="5"><v>187654321</v></c><c r="F1" s="6"><v>1.5</v></c><c r="G1"><v>45306</v></c>'
                '<c r="H1" s="1" t="str"><v>chưa rõ</v></c></row></sheetData></worksheet>')
        x = os.path.join(self.d, 'ngay.xlsx')
        _zip(x, {'xl/styles.xml': kieu, 'xl/worksheets/sheet1.xml': tang})
        self.assertEqual(tai_lieu.doc_chu(x), '15/01/2024 | 31/12/2024 | 05/03/2024 14:45:00 | 08:30:00 | 187654321 | 1.5 | 45306 | chưa rõ')
        x = os.path.join(self.d, 'ngay-1904.xlsx')                                   # sổ tính ngày từ 1904 (Excel cũ trên Mac)
        _zip(x, {'xl/styles.xml': kieu, 'xl/workbook.xml': '<workbook><workbookPr date1904="1"/></workbook>',
                 'xl/worksheets/sheet1.xml': '<worksheet><sheetData><row r="1"><c r="A1" s="1"><v>43844</v></c></row></sheetData></worksheet>'})
        self.assertEqual(tai_lieu.doc_chu(x), '15/01/2024')
        x = os.path.join(self.d, 'ngay-hiem.xlsx')                                   # nháy đơn (XML cho phép) và ô t="d" (ISO 8601, Strict Open XML)
        _zip(x, {'xl/styles.xml': kieu, 'xl/workbook.xml': "<workbook><workbookPr date1904='1'/></workbook>",
                 'xl/worksheets/sheet1.xml': "<worksheet><sheetData><row r='1'><c r='A1' s='1'><v>43844</v></c><c r='B1' t='d'><v>2024-01-15T00:00:00Z</v></c>"
                 "<c r='C1' t='d'><v>2024-03-05T14:45:00</v></c><c r='D1' t='d'><v>chưa rõ</v></c></row></sheetData></worksheet>"})
        self.assertEqual(tai_lieu.doc_chu(x), '15/01/2024 | 15/01/2024 | 05/03/2024 14:45:00 | chưa rõ')

    def test_xlsx_chu_dai_dung_bang_tran_van_doc_tiep(self):
        """Chữ đúng bằng TOI_DA_CHU sau một hàng: chưa vượt trần, đọc tiếp; hàng sau làm vượt thì báo chỉ đọc một phần."""
        from unittest import mock
        x = os.path.join(self.d, 'dai.xlsx')
        _zip(x, {'xl/worksheets/sheet1.xml': '<worksheet><sheetData>' + ''.join(
            '<row><c t="inlineStr"><is><t>%s</t></is></c></row>' % s for s in ('a' * 10, 'b' * 9, 'CUOI')) + '</sheetData></worksheet>'})
        with mock.patch.object(tai_lieu, 'TOI_DA_CHU', 20):
            self.assertEqual(tai_lieu.doc_chu_kem(x), ('a' * 10 + '\n' + 'b' * 9, 'Chỉ đọc một phần: 20 ký tự đầu'))

    def test_tran_so_phan(self):
        """Trần byte không đếm số phần: tệp nhiều trang chiếu, trang tính chỉ đọc TOI_DA_PHAN phần đầu và báo chỉ đọc một phần."""
        from unittest import mock
        s = os.path.join(self.d, 'nhieu-phan.pptx')
        _zip(s, {'ppt/slides/slide%d.xml' % i: '<p:sld><a:p><a:r><a:t>Trang %d</a:t></a:r></a:p></p:sld>' % i for i in range(1, 6)})
        x = os.path.join(self.d, 'nhieu-phan.xlsx')
        _zip(x, {'xl/worksheets/sheet%d.xml' % i: '<worksheet><sheetData><row><c><v>%d</v></c></row></sheetData></worksheet>' % i for i in range(1, 6)})
        with mock.patch.object(tai_lieu, 'TOI_DA_PHAN', 3):
            self.assertEqual(tai_lieu.doc_chu_kem(s), ('Trang 1\nTrang 2\nTrang 3', 'Chỉ đọc một phần: 3 trang đầu'))
            self.assertEqual(tai_lieu.doc_chu_kem(x), ('1\n2\n3', 'Chỉ đọc một phần: 3 trang đầu'))
            _zip(s, {'ppt/slides/slide%d.xml' % i: '<p:sld><a:p><a:r><a:t>Trang %d</a:t></a:r></a:p></p:sld>' % i for i in range(1, 4)})
            self.assertEqual(tai_lieu.doc_chu_kem(s), ('Trang 1\nTrang 2\nTrang 3', ''))                  # đúng bằng trần: đọc đủ

    def test_tran_chung_xlsx_khong_doc_trang_sau(self):
        """xlsx: một trang tính vượt trần thì không bung các trang tính sau (trần chung cả tệp), giữ chữ đã đọc và báo chỉ đọc một phần."""
        from unittest import mock
        x = os.path.join(self.d, 'tran.xlsx')
        _zip(x, {'xl/worksheets/sheet1.xml': '<worksheet><sheetData><row><c t="inlineStr"><is><t>ĐẦU</t></is></c></row>' + ' ' * 2000 + '</sheetData></worksheet>',
                 'xl/worksheets/sheet2.xml': '<worksheet><sheetData><row><c t="inlineStr"><is><t>SAU</t></is></c></row></sheetData></worksheet>'})
        with mock.patch.object(tai_lieu, 'TOI_DA_XML', 1000):
            self.assertEqual(tai_lieu.doc_chu_kem(x), ('ĐẦU', tai_lieu.MOT_PHAN_BUNG))

    def test_markitdown_du_phong_chi_chay_mot_luong(self):
        try:
            from markitdown import MarkItDown
            import onnxruntime  # noqa: F401
        except ImportError:
            self.skipTest('máy này chưa cài markitdown')
        md = tai_lieu._mot_luong(MarkItDown(enable_plugins=False))
        o = md._magika._onnx_session.get_session_options()
        self.assertEqual((o.intra_op_num_threads, o.inter_op_num_threads, o.get_session_config_entry('session.intra_op.allow_spinning')), (1, 1, '0'))

    def test_doc_tep_nen_tim_duoc_nhu_markitdown(self):
        """Mẫu có sẵn (bộ sinh của công cụ thử tải, openpyxl, python-pptx nếu máy có): mọi từ markitdown đọc ra đều có trong chữ đọc thẳng tệp nén."""
        tai_lieu._MID[:] = []
        if not tai_lieu._mid():
            self.skipTest('máy này chưa cài markitdown')
        tt = _thu_tai()
        mau = []
        for i, (kieu, ham) in enumerate((('docx', tt.viet_docx), ('xlsx', tt.viet_xlsx)) * 2):
            p = os.path.join(self.d, 'mau%d.%s' % (i, kieu))
            ham(p, tt.viec_chu(__import__('random').Random(i), i)[1])
            mau.append(p)
        try:
            import openpyxl
            wb = openpyxl.Workbook()
            wb.active.append(['Khách', 'Số tiền', 'Ghi chú', 'Ngày'])
            wb.active.append(['Đại Phát', 187654321, 'Thép & đồng <phế liệu>', datetime.date(2024, 1, 15)])
            wb.create_sheet('Công nợ').append(['Tân Tiến', 2500.5, datetime.datetime(2024, 3, 5, 14, 45), datetime.time(8, 30)])
            mau.append(os.path.join(self.d, 'openpyxl.xlsx'))
            wb.save(mau[-1])
        except ImportError:
            pass
        try:
            import pptx
            pr = pptx.Presentation()
            sl = pr.slides.add_slide(pr.slide_layouts[1])
            sl.shapes.title.text = 'Báo cáo thu mua tháng 11'
            sl.placeholders[1].text = 'Nhôm thanh 53.000 đ/kg\nĐồng đỏ Minh Long'
            mau.append(os.path.join(self.d, 'mau.pptx'))
            pr.save(mau[-1])
        except ImportError:
            pass
        for p in mau:
            md = re.sub(r'<!-- Slide number: \d+ -->', '', tai_lieu._mid().convert(p).text_content)     # số trang chiếu markitdown tự ghi
            md = set(re.findall(r'[0-9a-z]+', tai_lieu.chuan(md)))
            zp = set(re.findall(r'[0-9a-z]+', tai_lieu.chuan(tai_lieu._zip_chu(p, os.path.splitext(p)[1])[0])))
            self.assertTrue(md, p)
            self.assertEqual(md - zp, set(), os.path.basename(p))

    def test_di_kho_lau_van_doc_duoc_tep_cuoi(self):
        """Kho 100.000 file đi hết đã ~20 giây: hạn mỗi lượt chỉ tính giờ đọc, không thì file nằm cuối kho không bao giờ tới lượt."""
        kho, db = os.path.join(self.d, 'kho'), os.path.join(self.d, 'ml.db')
        for t in ('a', 'b', 'c'):
            viet(os.path.join(kho, 'Luu-tru', t + '.txt'), 'giấy tờ ' + t)
        that = tai_lieu._liet_ke

        def cham(*a, **k):
            for i, x in enumerate(that(*a, **k)):
                if i:
                    time.sleep(0.3)                                            # đi qua phần kho đã đọc rất lâu
                yield x
        tai_lieu._liet_ke = cham
        self.addCleanup(setattr, tai_lieu, '_liet_ke', that)
        self.assertEqual(tai_lieu.quet(kho, db, 0.2), (3, 0, 3, 0))
        tai_lieu._liet_ke = that
        viet(os.path.join(kho, 'Luu-tru', 'd.txt'), 'giấy tờ d')
        self.assertEqual(tai_lieu.quet(kho, db, 0), (0, 0, 3, 1))           # hết giờ đọc: một file chờ lượt sau

    def test_con_tep_cho_thi_luot_ke_chay_lien(self):
        from unittest import mock
        tl = sys.modules['thienkhu.may_chu.tai_lieu']
        cu, vong = dict(tl.TL), dict(tl.TL_VONG)
        self.addCleanup(lambda: (tl.TL.clear(), tl.TL.update(cu), tl.TL_VONG.update(vong)))
        tra, luot, cm = [5, 0, 0], [], []

        def quet(kho, db, han=None, bo=()):
            luot.append(han)
            return 1, 0, 9, tra.pop(0)
        with mock.patch.object(tai_lieu, 'quet', quet), mock.patch.object(tai_lieu, 'thong_ke', lambda db: {}), \
                mock.patch.object(mc.tro_ly, 'tri_thuc_bat', lambda: True), mock.patch.object(mc.tro_ly.chi_muc, 'cap_nhat', lambda kho: cm.append(1)), \
                mock.patch.object(mc.tro_ly.dieu_hanh, 'cap_nhat', lambda *a: None):
            tl.TL['quet'] = 0
            tl.TL_VONG.update(cho_doc=0, tri=0)
            now = time.time()
            self.assertTrue(tl.tl_luot(now))                                   # tới nhịp: chạy, còn 5 file chờ đọc
            self.assertEqual(tl.TL_VONG['cho_doc'], 5)
            self.assertTrue(tl.tl_luot(now + 1))                               # còn hàng: chạy liền, không nghỉ 60 giây
            self.assertFalse(tl.tl_luot(now + 2))                              # hết hàng: nghỉ
            self.assertEqual((luot, cm), ([tl.TL_HAN, tl.TL_HAN], [1]))       # chỉ mục tri thức giữ nhịp 60 giây dù sổ chạy liền
            self.assertTrue(tl.tl_luot(time.time() + tl.TL_NGHI + 1))
