# -*- coding: utf-8 -*-
"""B122 (luật chủ 17/12): giấy tờ bàn sếp đẩy lên Drive thì máy tự duyệt, kể cả tệp nhạy cảm, không vào Chờ duyệt; vẫn ghi nhật ký
"Tự duyệt theo luật chủ 17/12". Tệp của bàn khác giữ luật cũ. Tự duyệt không đổi ai xem được: bàn khác vẫn không thấy giấy tờ kín của sếp.
Bàn sếp đặt bằng khoá tu_duyet_ban của cau-hinh.json, kèm bàn cùng người (cung_nguoi). Tên bàn trong bài là tên giả.
Chạy: python van-phong/test_server.py test_b122_sep_tu_duyet"""
from khung import *  # noqa: F401,F403
from unittest import mock

from thienkhu import nhat_ky_nhan as nkn  # noqa: E402

TL = mc.tai_lieu
NGUON = '01_LamViec_NhanSu'


def duong(ban, *phan):
    return os.path.join(tai_lieu.LUU_TRU, tai_lieu.DRIVE_GOC, NGUON, ban, *phan)


def kho_mau():
    """Kho tạm: sổ Drive một nguồn, ba bàn; bàn Sep đẩy giấy tờ nhân sự, giấy phép, tệp trong thư mục riêng và một báo giá thường;
    bàn An đẩy một hồ sơ nhân sự."""
    kho = tempfile.mkdtemp(dir=TMP)
    viet(os.path.join(kho, tai_lieu.LUU_TRU, tai_lieu.DRIVE_GOC, tai_lieu.DRIVE_SO), json.dumps({'v': 1, 'ghim': {}, 'nguon': [{'dich': NGUON}]}))
    for b in ('Sep', 'SepPhu', 'An'):
        os.makedirs(os.path.join(kho, 'Nhan-vien', b), exist_ok=True)
    tep = {'ns': duong('Sep', '1_DangLam', 'Ho so nhan su nhan vien moi.jpg'),
           'gp': duong('Sep', '1_DangLam', 'Giay phep kinh doanh thay doi lan 06.txt'),
           'rieng': duong('Sep', 'Rieng', 'page-01.png'),
           'phu': duong('SepPhu', '1_DangLam', 'Giay phep chi nhanh.txt'),
           'bg': duong('Sep', '1_DangLam', 'Bao gia thep phe thang 12.txt'),
           'an': duong('An', '1_DangLam', 'Ho so nhan su.jpg')}
    for k, p in tep.items():
        viet(os.path.join(kho, p), 'Giấy chứng nhận đăng ký doanh nghiệp, mã số doanh nghiệp, người đại diện theo pháp luật.' if k in ('gp', 'phu')
             else 'Báo giá thép phế loại 1, đơn giá theo kg, giao tại kho của bên mua.' if k == 'bg' else '\x89PNG ảnh mẫu')
    db = os.path.join(kho, 'so.db')
    tai_lieu.quet(kho, db)
    tai_lieu.can_gan(db, 50)
    return kho, db, tep


def dong(db, p):
    return tai_lieu.theo_duong(db, [p])[p]


def tt(db, p):
    return nkn.trang_thai({'ten': os.path.basename(p)}, dong(db, p), {})


class TuDuyetSoMucLuc(unittest.TestCase):
    def test_tep_ban_sep_tu_duyet_tep_ban_khac_van_cho(self):
        kho, db, tep = kho_mau()
        for k in ('ns', 'gp', 'rieng', 'an'):
            self.assertEqual(tt(db, tep[k])[0], 'cho_duyet', k)                       # trước luật: đều chờ người điều hành
        truoc = {k: dong(db, tep[k]) for k in tep}
        ra = tai_lieu.tu_duyet(db, {'Sep'}, 1797000000)
        self.assertEqual(sorted(b for _i, b, _l in ra), ['Sep', 'Sep', 'Sep'])          # ba giấy tờ kín của Sep; báo giá thường không cần duyệt
        for k in ('ns', 'gp', 'rieng'):
            d = dong(db, tep[k])
            self.assertEqual((d['tu_duyet'], d['sua'], d['loai']), (1, 0, truoc[k]['loai']), k)      # mục giữ nguyên, không tính là người sửa tay
            self.assertTrue(d['nhan'], k)                                              # có tên rõ ràng: tên tệp
            self.assertEqual(tt(db, tep[k]), ('tim', nkn.TU_DUYET), k)
        self.assertEqual(dong(db, tep['gp'])['nhan'], 'Giay phep kinh doanh thay doi lan 06')
        self.assertEqual(tt(db, tep['an'])[0], 'cho_duyet')                            # tệp bàn khác: luật cũ
        self.assertEqual(tt(db, tep['phu'])[0], 'cho_duyet')                           # bàn phụ chưa nằm trong danh sách truyền vào
        self.assertEqual(dong(db, tep['bg'])['tu_duyet'], 0)
        self.assertEqual(tai_lieu.tu_duyet(db, {'Sep'}, 1797000060), [])               # chạy lại không duyệt lại
        self.assertEqual(tai_lieu.tu_duyet(db, set(), 1797000060), [])
        self.assertEqual(tai_lieu.tu_duyet(os.path.join(kho, 'khong-co.db'), {'Sep'}, 1797000060), [])

    def test_khong_doi_ai_xem_duoc(self):
        kho, db, tep = kho_mau()
        ids = {k: tai_lieu.lay(db, self._id(db, tep[k])) for k in ('ns', 'gp', 'rieng')}

        def quyen(pq):
            with mock.patch.object(tai_lieu, 'PHAN_QUYEN', pq):
                return {k: (tai_lieu.quyen('An', tai_lieu.lay(db, d['id'])), tai_lieu.quyen('Sep', tai_lieu.lay(db, d['id'])),
                            tai_lieu.la_kin(tai_lieu.lay(db, d['id']))) for k, d in ids.items()}
        moi, cu = (lambda: {'Sep': '*'}), None                                          # phân quyền theo mảng, và cách cũ khi chưa đặt
        truoc = (quyen(moi), quyen(cu))
        tai_lieu.tu_duyet(db, {'Sep'}, 1797000000)
        self.assertEqual((quyen(moi), quyen(cu)), truoc)
        self.assertEqual({k: v[0] for k, v in truoc[0].items()}, {'ns': 'an', 'gp': 'an', 'rieng': 'an'})       # bàn khác vẫn không thấy
        self.assertTrue(all(v[2] for v in truoc[1].values()))                           # vẫn là giấy tờ kín

    def test_nguoi_dieu_hanh_sua_tay_thi_may_khong_dung(self):
        kho, db, tep = kho_mau()
        d = tai_lieu.lay(db, self._id(db, tep['ns']))
        tai_lieu.sua(kho, db, d['id'], 'Hồ sơ nhân sự', 'Hồ sơ nhân sự - nhân viên mới', 1797000000)
        self.assertEqual([b for _i, b, _l in tai_lieu.tu_duyet(db, {'Sep'}, 1797000060) if _i == d['id']], [])
        self.assertEqual(dong(db, tep['ns'])['tu_duyet'], 0)

    def _id(self, db, p):
        c = tai_lieu.mo(db)
        try:
            return c.execute('SELECT id FROM tl WHERE duong=?', (p,)).fetchone()[0]
        finally:
            c.close()


class TuDuyetMayChu(unittest.TestCase):
    def test_ban_sep_theo_cau_hinh_va_cung_nguoi(self):
        with mock.patch.object(mc.ban, 'cung_nguoi', lambda: {'SepPhu': 'Sep'}):
            for conf, ra in (({'tu_duyet_ban': ['Sep']}, {'Sep', 'SepPhu'}), ({'tu_duyet_ban': ['SepPhu']}, {'Sep', 'SepPhu'}),
                             ({}, set()), ({'tu_duyet_ban': 'Sep'}, set()), ({'tu_duyet_ban': ['', 3]}, set())):
                with mock.patch.object(TL, 'load_conf', lambda *a, **k: conf):
                    self.assertEqual(TL.tl_tu_duyet_ban(), ra, conf)

    def test_vong_tu_duyet_ghi_nhat_ky_khong_co_ten_giay_to(self):
        kho, db, tep = kho_mau()
        nk = os.path.join(kho, 'tu-duyet.jsonl')
        su = []
        with mock.patch.object(TL, 'TL_DB', db), mock.patch.object(TL, 'TD_FILE', nk), \
                mock.patch.object(TL, 'tl_tu_duyet_ban', lambda: {'Sep', 'SepPhu'}), \
                mock.patch.object(TL, 'emit', lambda loai, chu, **k: su.append((loai, chu, k.get('owner')))):
            self.assertEqual(TL.tl_tu_duyet(1797000000), 4)
            self.assertEqual(TL.tl_tu_duyet(1797000060), 0)
        with open(nk, encoding='utf-8') as f:
            tho = f.read()
        ds = [json.loads(x) for x in tho.splitlines() if x.strip()]
        self.assertEqual(len(ds), 4)
        self.assertEqual({x['ly'] for x in ds}, {'Tự duyệt theo luật chủ 17/12'})
        self.assertEqual(sorted(x['ban'] for x in ds), ['Sep', 'Sep', 'Sep', 'SepPhu'])
        self.assertEqual(set(ds[0]), {'luc', 'id', 'ban', 'muc', 'ly'})
        tho += json.dumps(su, ensure_ascii=False)
        for p in tep.values():
            self.assertNotIn(os.path.splitext(os.path.basename(p))[0], tho)            # nhật ký và luồng sự kiện không có tên giấy tờ
        self.assertEqual(sorted(su), [('doc', 'Tự duyệt theo luật chủ 17/12: 1 giấy tờ nhạy cảm của bàn SepPhu', 'SepPhu'),
                                      ('doc', 'Tự duyệt theo luật chủ 17/12: 3 giấy tờ nhạy cảm của bàn Sep', 'Sep')])
        self.assertEqual(tt(db, tep['an'])[0], 'cho_duyet')

    def test_chua_dat_khoa_thi_khong_doi_gi(self):
        kho, db, tep = kho_mau()
        with mock.patch.object(TL, 'TL_DB', db), mock.patch.object(TL, 'TD_FILE', os.path.join(kho, 'tu-duyet.jsonl')), \
                mock.patch.object(TL, 'load_conf', lambda *a, **k: {}), mock.patch.object(mc.ban, 'cung_nguoi', lambda: {'SepPhu': 'Sep'}):
            self.assertEqual(TL.tl_tu_duyet(1797000000), 0)
        self.assertFalse(os.path.exists(os.path.join(kho, 'tu-duyet.jsonl')))
        self.assertEqual(tt(db, tep['ns'])[0], 'cho_duyet')

    def test_vong_dat_ten_goi_tu_duyet(self):
        import inspect
        self.assertIn('tl_tu_duyet()', inspect.getsource(TL.tl_gan_loop))           # chạy mỗi vòng, cả khi việc đặt tên bằng Claude tắt


class ThemCotAnToan(unittest.TestCase):
    """Sửa B122: lúc máy chủ khởi động 00:05:53 hai vòng mở sổ cùng lúc, cả hai thấy thiếu cột tu_duyet và cùng thêm: 'duplicate column'."""

    def so_cu(self):
        import sqlite3
        db = os.path.join(tempfile.mkdtemp(dir=TMP), 'muc-luc.db')
        c = sqlite3.connect(db)
        c.execute('CREATE TABLE tl(id INTEGER PRIMARY KEY, duong TEXT UNIQUE, ten TEXT, thu_muc TEXT, chu TEXT, khu TEXT, mtime REAL, size INTEGER, '
                  "nhan TEXT DEFAULT '', loai TEXT DEFAULT '', tom TEXT DEFAULT '', gan INTEGER DEFAULT 0, gan_luc REAL DEFAULT 0)")
        c.execute("INSERT INTO tl(duong, ten, khu) VALUES('a/b.txt', 'b.txt', 'drive')")
        c.commit()
        c.close()
        return db

    def test_nhieu_luong_mo_so_cu_cung_luc(self):
        db, loi, cho = self.so_cu(), [], threading.Barrier(8)

        def mo():
            try:
                cho.wait()
                tai_lieu.mo(db).close()
            except Exception as e:      # noqa: BLE001  (bài cần thấy mọi lỗi)
                loi.append(repr(e))
        ts = [threading.Thread(target=mo) for _ in range(8)]
        for t in ts:
            t.start()
        for t in ts:
            t.join(30)
        self.assertEqual(loi, [])
        c = tai_lieu.mo(db)
        try:
            cot = [r[1] for r in c.execute('PRAGMA table_info(tl)')]
            self.assertEqual([cot.count(t) for t, _k in tai_lieu.COT_THEM], [1, 1, 1, 1])
            self.assertEqual(c.execute('SELECT ten, tu_duyet, sua FROM tl').fetchall(), [('b.txt', 0, 0)])      # dòng cũ còn, cột mới mặc định 0
        finally:
            c.close()

    def test_tien_trinh_khac_vua_them_cot_thi_bo_qua(self):
        import sqlite3

        class KetNoiCu:
            """Danh sách cột đã cũ: tiến trình khác thêm tu_duyet ngay sau lúc ta xem."""
            def __init__(self, loi):
                self.loi, self.alter = loi, []

            def execute(self, sql):
                if sql.startswith('PRAGMA'):
                    return [(0, t) for t in ('id', 'bam', 'them', 'sua')]
                self.alter.append(sql)
                raise sqlite3.OperationalError(self.loi)
        k = KetNoiCu('duplicate column name: tu_duyet')
        tai_lieu.them_cot(k)
        self.assertEqual(k.alter, ['ALTER TABLE tl ADD COLUMN tu_duyet INTEGER DEFAULT 0'])
        with self.assertRaises(sqlite3.OperationalError):          # lỗi khác (sổ hỏng, bị khoá) vẫn báo lên
            tai_lieu.them_cot(KetNoiCu('database is locked'))

    def test_du_cot_thi_khong_khoa(self):
        db = self.so_cu()
        tai_lieu.mo(db).close()
        with mock.patch.object(tai_lieu, '_COT_KHOA', None):        # đủ cột: không chạm tới khoá
            tai_lieu.mo(db).close()


if __name__ == '__main__':
    unittest.main()
