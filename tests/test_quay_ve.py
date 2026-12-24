# -*- coding: utf-8 -*-
"""Bàn Việc quay về bản cũ, phía máy chủ (spec 027, PR B27-2; contracts/may-nay-quay-ve.md, FR-019, FR-020, FR-028).

Máy chủ lọc khoá quay_ve của _hop-thu\\may-nay.json (hop_thu.may_nay_quay_ve: hai cách đọc, còn mới 1.800 giây và tới 7 ngày cho dòng
Cần để ý), rồi nêu một dòng mức VỪA cho bàn đó: chỉ nhãn bàn và số bản. Phần lượt thử B26 (qs.quay_ve_tu) chờ PR B26 gộp.
Chạy riêng: python van-phong/test_server.py test_quay_ve."""
from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)

MAU = os.path.join(GOC, 'tests', 'mau-hop-thu', '_hop-thu')
TUAN = 7 * 86400
CHU = 'Bàn NhanvienD đã quay về bản cũ (mã 69) (bản cũ (mã 70) chưa chạy được trên máy đó).'
GOI_Y = 'Bàn Việc ở bàn đó vẫn chạy bằng bản cũ. Xem docs\\SO-TAY-SU-CO.md, mục Bàn quay về bản cũ.'


class LocQuayVe(unittest.TestCase):
    def setUp(self):
        self.hop = tempfile.mkdtemp(dir=TMP)
        self.now = time.time()

    def viet(self, j, tuoi=0, raw=None):
        p = os.path.join(self.hop, 'may-nay.json')
        with open(p, 'wb') as f:
            f.write(raw if raw is not None else json.dumps(j).encode('utf-8'))
        os.utime(p, (self.now - tuoi, self.now - tuoi))

    def qv(self, quay_ve, phien_ban=69, tuoi=0, toi_da=None):
        self.viet({'v': 1, 'phien_ban': phien_ban, 'may': 'MAY-NHANVIEND', 'thay': True, 'quay_ve': quay_ve}, tuoi)
        return hop_thu.may_nay_quay_ve(self.hop, self.now) if toi_da is None else hop_thu.may_nay_quay_ve(self.hop, self.now, toi_da)

    def test_dung_dang_thi_nhan_chi_tu_va_ve(self):
        self.assertEqual(self.qv({'tu': 70, 've': 69, 'luc': 1795000180}), {'tu': 70, 've': 69})
        self.assertEqual(self.qv({'tu': 70, 've': 69, 'luc': 1795000180, 'may': 'MAY-NHANVIEND', 'bam': 'a' * 64}), {'tu': 70, 've': 69})   # khoá lạ không đọc
        self.assertEqual(self.qv({'tu': 99999, 've': 1, 'luc': 1}, phien_ban=1), {'tu': 99999, 've': 1})

    def test_sai_kieu_tung_truong_thi_none(self):
        for sai in ([70, 69], 'tu=70', None, 70, {'tu': '70', 've': 69, 'luc': 1}, {'tu': 70.0, 've': 69, 'luc': 1}, {'tu': True, 've': 69, 'luc': 1},
                    {'tu': 70, 've': '69', 'luc': 1}, {'tu': 70, 've': 69.0, 'luc': 1}, {'tu': 70, 've': None, 'luc': 1},
                    {'tu': 70, 've': 69, 'luc': '1795000180'}, {'tu': 70, 've': 69, 'luc': 1.5}, {'tu': 70, 've': 69, 'luc': True},
                    {'tu': 70, 've': 69, 'luc': 0}, {'tu': 70, 've': 69, 'luc': -5}, {'tu': 70, 've': 69}, {'ve': 69, 'luc': 1},
                    {'tu': 100000, 've': 69, 'luc': 1}, {'tu': 70, 've': 0, 'luc': 1}, {'tu': -1, 've': 69, 'luc': 1}):
            self.assertIsNone(self.qv(sai), sai)

    def test_bool_o_ve_va_phien_ban_khong_tinh_la_so_1(self):
        self.assertIsNone(self.qv({'tu': 2, 've': True, 'luc': 1}, phien_ban=1))
        self.assertIsNone(self.qv({'tu': 2, 've': 1, 'luc': 1}, phien_ban=True))

    def test_tu_phai_lon_hon_ve(self):
        self.assertIsNone(self.qv({'tu': 69, 've': 69, 'luc': 1}))
        self.assertIsNone(self.qv({'tu': 68, 've': 69, 'luc': 1}))

    def test_ve_phai_bang_phien_ban_cua_cung_tep(self):
        self.assertIsNone(self.qv({'tu': 70, 've': 69, 'luc': 1}, phien_ban=70))
        self.assertIsNone(self.qv({'tu': 70, 've': 69, 'luc': 1}, phien_ban='69'))
        self.viet({'quay_ve': {'tu': 70, 've': 69, 'luc': 1}})                       # thiếu phien_ban
        self.assertIsNone(hop_thu.may_nay_quay_ve(self.hop, self.now))

    def test_qua_8000_byte_thi_none(self):
        j = json.dumps({'phien_ban': 69, 'quay_ve': {'tu': 70, 've': 69, 'luc': 1}})
        self.viet(None, raw=(j + ' ' * (8000 - len(j))).encode('utf-8'))
        self.assertEqual(hop_thu.may_nay_quay_ve(self.hop, self.now), {'tu': 70, 've': 69})
        self.viet(None, raw=(j + ' ' * (8001 - len(j))).encode('utf-8'))
        self.assertIsNone(hop_thu.may_nay_quay_ve(self.hop, self.now))
        self.assertIsNone(hop_thu.may_nay_quay_ve(self.hop, self.now, TUAN))

    def test_hong_hay_khong_co_tep_thi_none(self):
        self.assertIsNone(hop_thu.may_nay_quay_ve(self.hop, self.now))
        self.viet(None, raw=b'{"phien_ban": 69, "quay_ve": {')
        self.assertIsNone(hop_thu.may_nay_quay_ve(self.hop, self.now))
        self.viet(None, raw=b'[69]')
        self.assertIsNone(hop_thu.may_nay_quay_ve(self.hop, self.now))

    def test_hai_cach_doc_theo_tuoi_tep(self):
        q = {'tu': 70, 've': 69, 'luc': 1795000180}
        self.assertEqual(self.qv(q, tuoi=1700), {'tu': 70, 've': 69})
        self.assertIsNone(self.qv(q, tuoi=1801))                                            # cách "còn mới" (lượt thử B26): cũ quá nửa giờ thì thôi
        self.assertEqual(self.qv(q, tuoi=1801, toi_da=TUAN), {'tu': 70, 've': 69})          # cách dòng Cần để ý: máy bàn tắt qua đêm vẫn nhận
        self.assertEqual(self.qv(q, tuoi=TUAN - 60, toi_da=TUAN), {'tu': 70, 've': 69})
        self.assertIsNone(self.qv(q, tuoi=TUAN + 60, toi_da=TUAN))                          # quá 7 ngày thì dòng tự mất

    def test_luc_o_tuong_lai_van_nhan(self):
        """research R2: không so quay_ve.luc với đồng hồ máy chủ; độ mới do giờ sửa tệp quyết."""
        self.assertEqual(self.qv({'tu': 70, 've': 69, 'luc': int(self.now) + 10 * 86400}), {'tu': 70, 've': 69})

    def test_may_nay_giu_nguyen_dang_tra_ve(self):
        self.qv({'tu': 70, 've': 69, 'luc': 1})
        self.assertEqual(set(hop_thu.may_nay(self.hop, self.now)), {'may', 'ban', 'thay', 'luc', 'van_de'})


class DongCanDeY(unittest.TestCase):
    def setUp(self):
        self.now = datetime.datetime(2026, 11, 26, 22, 0).timestamp()      # ngoài giờ làm: không lẫn dòng "im lặng"

    def W(self, *staff, cua_phong=()):
        m = trang_goc(staff_base=list(staff))
        return [w for w in mien.can_de_y(m, self.now, lambda t: 0, True, (50, 100), cua_phong=list(cua_phong)) if w['ma'].startswith('ban-viec-quay-ve')]

    def ban(self, ten, quay_ve, may_nay=None):
        return {'name': ten, 'last': self.now, 'files': 1, 'agents': [], 'may_nay': may_nay, 'may_nay_luc': self.now, 'quay_ve': quay_ve}

    def test_dong_vua_dung_chu_chi_nhan_ban_va_so_ban(self):
        mn = {'may': 'MAY-NHANVIEND', 'ban': 69, 'thay': True, 'luc': self.now, 'van_de': []}
        W = self.W(self.ban('NhanvienD', {'tu': 70, 've': 69}, mn), self.ban('An', None, mn), self.ban('Chi', None))
        self.assertEqual(W, [{'muc': 'vua', 'ma': 'ban-viec-quay-ve-NhanvienD-70', 'text': CHU, 'goi_y': GOI_Y, 'do': None, 'nut': '', 'ai': 'NhanvienD'}])
        self.assertNotIn('MAY-NHANVIEND', W[0]['text'] + W[0]['goi_y'])
        self.assertNotRegex(W[0]['text'], r'[0-9a-f]{16}|[A-Za-z]:\\')        # không mã băm, không đường dẫn

    def test_ban_thu_cua_luot_thu_van_co_dong_rieng(self):
        """FR-020: bàn thử của lượt thử B26 vẫn có dòng riêng; mục của lượt thử (do phòng nêu) không thay hay gộp dòng này."""
        thu = {'muc': 'vua', 'ma': 'ban-thu-dung', 'text': 'Lượt thử bản 70 đã dừng.', 'goi_y': '', 'do': None, 'nut': '', 'ai': 'NhanvienD'}
        W = self.W(self.ban('NhanvienD', {'tu': 70, 've': 69}), cua_phong=[thu])
        self.assertEqual([w['ma'] for w in W], ['ban-viec-quay-ve-NhanvienD-70'])

    def test_tep_cu_hai_gio_van_ra_cung_chu_dong(self):
        """FR-020, R11: máy bàn tắt 2 giờ thì may_nay đã thôi, nhưng dòng quay về giữ nguyên chữ và mã: đường báo mục mới không báo lại."""
        kho = tempfile.mkdtemp(dir=TMP)
        hop = os.path.join(kho, 'Nhan-vien', 'NhanvienD', '_hop-thu')
        os.makedirs(hop)
        shutil.copyfile(os.path.join(MAU, 'may-nay-quay-ve.json'), os.path.join(hop, 'may-nay.json'))
        now = time.time()
        moi = hop_thu.doc(kho, 'NhanvienD', now)
        os.utime(os.path.join(hop, 'may-nay.json'), (now - 7200, now - 7200))
        cu = hop_thu.doc(kho, 'NhanvienD', now)
        self.assertEqual((moi['quay_ve'], cu['quay_ve'], cu['may_nay']), ({'tu': 70, 've': 69}, {'tu': 70, 've': 69}, None))
        hai = [self.W(dict(self.ban('NhanvienD', None), quay_ve=h['quay_ve'], may_nay=h['may_nay'])) for h in (moi, cu)]
        self.assertEqual(hai[0], hai[1])
        self.assertEqual([w['text'] for w in hai[0]], [CHU])
        os.utime(os.path.join(hop, 'may-nay.json'), (now - TUAN - 60, now - TUAN - 60))
        self.assertIsNone(hop_thu.doc(kho, 'NhanvienD', now)['quay_ve'])

    def test_goi_y_tro_toi_muc_so_tay_co_that_va_giao_thuc_co_khoa(self):
        """FR-020, FR-023: mục sổ tay mà dòng gợi ý trỏ tới có trong cùng PR; GIAO-THUC mục 14 nói khoá quay_ve và câu không đổi nghĩa luật nhận bản."""
        with open(os.path.join(GOC, 'docs', 'SO-TAY-SU-CO.md'), encoding='utf-8') as f:
            self.assertIn('\n## Bàn quay về bản cũ\n', f.read())
        with open(os.path.join(GOC, 'docs', 'GIAO-THUC.md'), encoding='utf-8') as f:
            g = f.read()
        muc14 = g[g.index('\n## 14. '):g.index('\n## 15. ')]
        self.assertIn('"quay_ve": {"tu": 70, "ve": 69, "luc": 1795000180}', muc14)
        self.assertIn('không đổi nghĩa "không bao giờ nhận bản số nhỏ hơn"', muc14)

    def test_ban_chua_co_khoa_quay_ve_khong_loi(self):
        """Bài giữ hành vi cũ nên không hỏng được trên mã cũ: mã mới đọc khoá quay_ve bằng get, trạng thái kiểu cũ không ném lỗi."""
        self.assertEqual(self.W({'name': 'NhanvienD', 'last': self.now, 'may_nay': None}), [])     # trạng thái kiểu cũ không có khoá quay_ve
