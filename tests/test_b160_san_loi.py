# -*- coding: utf-8 -*-
"""B160: năm lỗi phía máy chủ. Bốn lỗi đầu cùng một gốc: một tệp lạ do máy nhân viên ghi (dữ liệu, không phải mệnh lệnh) làm một hàm đọc ném
loại lỗi mà nơi gọi không chờ, vòng nền hỏng lại ở đúng tệp đó mỗi lượt và mọi bàn khác chịu theo.
1. JSON lồng quá sâu: json.loads ném RecursionError, không phải ValueError.
2. Số không hữu hạn (NaN, vô cực) hay quá lớn: lọt mọi phép so rồi int() ném lỗi; NaN còn bị ghi xuống sổ An Giang.
3. Tệp trạng thái sai kiểu trường (ky_nang không phải danh sách, mã vấn đề là danh sách).
4. Tệp .docx hỏng dòng nén, thẻ đoạn không đóng, hay bung ra rất lớn làm sổ phiên bản ném lỗi, treo, ngốn bộ nhớ.
5. Lượt sao lưu đêm gặp lúc khoá đang bận thì bị bỏ, không ai được báo."""
from khung import *  # noqa: F401,F403
from unittest import mock
from thienkhu import an_giang, hop_thu, lay_lai, nhan_tin, phien_ban, tai_khoan, tai_lieu
from thienkhu import duyet as dv_quy
from thienkhu import giao_nguoi as gn

TO = '1' + '0' * 400    # số nguyên JSON quá lớn: phép trừ với số thực ném OverflowError
SAU = '[' * 4000        # vừa trần 4000 ký tự của các chỗ đọc phiếu


def viet(p, chu, kieu='w'):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, kieu, **({} if 'b' in kieu else {'encoding': 'utf-8'})) as f:
        f.write(chu)
    return p


def hop_moi(ten='An'):
    """Một kho tạm riêng với hộp thư của một bàn: (kho, thư mục hộp thư)."""
    kho = tempfile.mkdtemp(dir=TMP)
    hop = os.path.join(kho, 'Nhan-vien', ten, '_hop-thu')
    os.makedirs(hop)
    return kho, hop


def don(*tep):
    """Gỡ tệp bài kiểm đặt vào kho tạm dùng chung, và thư mục chứa nó nếu đã trống."""
    for p in tep:
        try:
            if os.path.exists(p):
                os.remove(p)
            os.rmdir(os.path.dirname(p))
        except OSError:
            pass


class PhieuLongSau(unittest.TestCase):
    def setUp(self):
        try:
            json.loads(SAU)
        except RecursionError:
            pass                    # máy chủ thật (Windows, Python 3.12) ở nhánh này
        except ValueError:
            self.skipTest('Python này chưa ném RecursionError ở 4000 lớp lồng nên bài không giữ được gì')

    def test_mat_khau_rieng_long_sau_khong_lam_hong_trang(self):
        kho, hop = hop_moi()
        tai_khoan.ghi(kho, 'An', tai_khoan.soan('An', 'mat-khau-tam-1', [], time.time()))
        viet(os.path.join(hop, tai_khoan.RIENG, '999999999999999.json'), SAU)
        self.assertTrue(tai_khoan.xem(kho, 'An')['co'])                 # /api/state gọi hàm này cho từng bàn
        self.assertIsNotNone(tai_khoan.kiem(kho, 'An', 'mat-khau-tam-1'))  # tệp riêng hỏng: vẫn kiểm theo mật khẩu tạm
        cap = tai_khoan.moi_nhat(kho, 'An')['cap']
        for luc, ra in (('NaN', None), ('1e999', None), (TO, None), ('1766345000', 1766345000.0)):
            viet(os.path.join(hop, tai_khoan.RIENG, '999999999999999.json'), '{"goc": %r, "ten": "An", "luc": %s}' % (cap, luc))
            self.assertEqual(tai_khoan.xem(kho, 'An')['doi_luc'], ra, luc)      # NaN lên /api/state thì trình duyệt không đọc được JSON
        viet(os.path.join(hop, tai_khoan.RIENG, '999999999999999.json'),
             '{"kieu": %s, "goc": %r, "vong": 1e999, "muoi": "00", "bam": "x"}' % (json.dumps(tai_khoan.KIEU), cap))
        self.assertIsNone(tai_khoan.kiem(kho, 'An', 'mat-khau-tam-1'))
        viet(os.path.join(tai_khoan._thu_muc(kho, 'An'), '999999999999999.json'), SAU)      # bản tài khoản mới nhất cũng lồng sâu
        self.assertFalse(tai_khoan.xem(kho, 'An')['co'])

    def test_phieu_xin_tai_lieu_va_phieu_an_giang(self):
        kho, hop = hop_moi()
        viet(os.path.join(hop, tai_lieu.XIN, 'phieu-160.json'), SAU)
        self.assertEqual(tai_lieu.phieu_cho(kho, 'An'), [('phieu-160', {})])
        self.assertIsNone(lay_lai.doc(viet(os.path.join(hop, 'sau.json'), '[' * 20000)))

    def test_vong_duyet_van_tra_loi(self):
        hop = os.path.join(KHO, 'Nhan-vien', 'An', hop_thu.TEN)
        gui = viet(os.path.join(hop, mc.duyet.DV_GUI, 'phieu-160.json'), SAU)
        tra = os.path.join(hop, mc.duyet.DV_TRA, 'phieu-160.json')
        try:
            with mock.patch.object(mc.duyet, 'dv_quyen', lambda: {dv_quy.khoa('An')}), mock.patch.object(mc.ban, 'tdk_chan', lambda: set()):
                mc.duyet.dv_tick()
            self.assertTrue(os.path.exists(tra))                        # có trả lời thì lượt sau không đọc lại phiếu đó
        finally:
            don(gui, tra)

    def test_vong_sep_day_ghi_phieu_la_khong(self):
        ma = 'sd-20261222-010203-160'
        day = viet(os.path.join(KHO, 'Nhan-vien', 'An', hop_thu.TEN, mc.sep_day.SD_PHIEU, ma + '.json'), SAU)
        so = os.path.join(tempfile.mkdtemp(dir=TMP), 'sep-day.json')    # sổ riêng; không ghi gì vào hộp thư của bàn
        va = lambda ten, ham: mock.patch.object(mc.sep_day, ten, ham)   # noqa: E731
        try:
            with va('SD_FILE', so), va('_cac_ban', lambda: ['An']), va('_ghi_ban', lambda *a, **k: None):
                mc.sep_day.sd_tick()
                self.assertEqual(mc.sep_day._doc()['phieu']['An/' + ma][1], 'khong')
        finally:
            don(day)


class SoKhongHuuHan(unittest.TestCase):
    def test_phieu_tin_nhan(self):
        now = time.time()
        for luc in (float('inf'), float('nan'), json.loads('1e999'), int(TO), -1):
            self.assertIsInstance(nhan_tin.doc_phieu({'loai': 'tin_gui', 'd': {}, 'luc': luc}, now), str, luc)
            self.assertIsInstance(gn.doc_phieu({'loai': 'giao_doc', 'd': {}, 'luc': luc}, now), str, luc)
            self.assertIsInstance(mc.ky_nang_hop.doc_phieu({'loai': 'ky_nang_ds', 'd': {}, 'luc': luc}, now), str, luc)
        self.assertEqual(nhan_tin.doc_phieu({'loai': 'tin_gui', 'd': {}, 'luc': now}, now), ('tin_gui', {}))
        self.assertEqual(gn.doc_phieu({'loai': 'giao_doc', 'd': {}, 'luc': int(now)}, now), ('giao_doc', {}))
        self.assertEqual(mc.ky_nang_hop.doc_phieu({'loai': 'ky_nang_ds', 'd': {}, 'luc': now}, now), ('ky_nang_ds', {}))

    def test_phieu_xin_tai_lieu_luc_qua_lon(self):
        now = time.time()
        p = viet(os.path.join(mc.giao_hop._hop('An'), mc.xin_tai_lieu.XL_GUI, '%013d-b160.json' % (now * 1000)),
                 '{"v": 1, "loai": "xin_ds", "d": {}, "luc": %s}' % TO)
        hs = {}
        try:
            mc.xin_tai_lieu._xu_ly(hs, ['An'], now)
        finally:
            don(p)
        self.assertIn('error', hs['An/' + os.path.basename(p)[:-5]][1])

    def test_phieu_an_giang_luc_qua_lon(self):
        class Dung(Exception):
            pass

        def dung(now):
            raise Dung()
        ma = '20261222-010203-b160'
        p = viet(os.path.join(KHO, 'Nhan-vien', 'An', hop_thu.TEN, mc.an_giang.AG_PHIEU, ma + '.json'), '{"xa": "x", "thay": {"gui": true}, "luc": %s}' % TO)
        try:
            va = lambda ten, ham: mock.patch.object(mc.an_giang, ten, ham)       # noqa: E731
            with va('_ag_ban', lambda: ['An']), va('ag_quyen', lambda b: 'sua'), va('ag_luu', lambda: None), va('_ag_ban_tt', dung):
                with self.assertRaises(Dung):           # qua được vòng đọc phiếu; dừng trước khi gửi gì cho bàn
                    mc.an_giang.ag_tick(time.time())
        finally:
            don(p)
            mc.an_giang.AG['phieu'].pop('An:' + ma, None)

    def test_so_an_giang_khong_nhan_nan(self):
        ds, so = {'x1': {'ten': 'Xã Một'}}, {}
        for luc in (float('nan'), float('inf')):
            with self.assertRaises(ValueError):
                an_giang.sua(so, 'x1', {'gui': True}, 'An', luc, ds=ds)
        self.assertNotIn('gui', so.get('tt', {}).get('x1', {}).get('_luc', {}))     # lỗi rồi thì sổ không giữ nửa lần sửa
        self.assertEqual(an_giang.sua(so, 'x1', {'gui': True}, 'An', 100.0, ds=ds), {'gui': True})

    def test_can_giup(self):
        kho, hop = hop_moi()
        now = time.time()
        for chu in ('{"luc": NaN}', '{"luc": 1e999}', '{"luc": -1e999}'):
            viet(os.path.join(hop, 'can-giup.json'), chu)
            self.assertIsNone(hop_thu.can_giup(hop, now), chu)
        viet(os.path.join(hop, 'can-giup.json'), json.dumps({'luc': now, 'cau': 'kẹt'}))
        self.assertEqual(hop_thu.can_giup(hop, now)['cau'], 'kẹt')

    def test_phieu_chon_tai_lieu(self):
        kho, _ = hop_moi()
        db = os.path.join(kho, 'muc-luc.db')
        for chon in (float('inf'), float('nan'), 10 ** 20):
            self.assertEqual(tai_lieu.xu_ly(kho, db, 'An', {'chon': chon})[0]['tt'], 'khong-thay', chon)


class TrangThaiSaiKieu(unittest.TestCase):
    def test_tin_bo_file_va_tin_tim(self):
        kho, hop = hop_moi()
        now = time.time()
        viet(os.path.join(hop, hop_thu.BO_FILE, 'a.json'), '{"ten": "a.docx", "luc": %s}' % TO)
        viet(os.path.join(hop, hop_thu.BO_FILE, 'b.json'), '{"ten": "b.docx", "luc": NaN}')
        viet(os.path.join(hop, hop_thu.BO_FILE, 'c.json'), json.dumps({'ten': 'c.docx', 'luc': int(now)}))
        self.assertEqual(hop_thu.bo_file(kho, 'An', now), [{'ten': 'c.docx', 'luc': int(now)}])
        viet(os.path.join(hop, hop_thu.BAO_TIM, '20261222-010203-0001.json'), '{"cau": "x", "luc": %s}' % TO)
        viet(os.path.join(hop, hop_thu.BAO_TIM, '20261222-010203-0002.json'), '[' * 7000)
        viet(os.path.join(hop, hop_thu.BAO_TIM, '20261222-010203-0003.json'), json.dumps({'cau': 'hợp đồng', 'luc': int(now)}))
        self.assertEqual([x['cau'] for x in hop_thu.bao_tim(kho, 'An', now)], ['hợp đồng'])

    def test_ky_nang_khong_phai_danh_sach(self):
        kho, hop = hop_moi()
        viet(os.path.join(hop, 'trang-thai', 'a.json'), '{"viec": "x", "ky_nang": {"bao-gia": true}}')
        viet(os.path.join(hop, 'trang-thai', 'b.json'), '{"viec": "y", "ky_nang": 5}')
        viet(os.path.join(hop, 'trang-thai', 'c.json'), '{"viec": "z", "ky_nang": ["bao-gia", 7]}')
        ag = {a['name']: a['ky_nang'] for a in hop_thu.doc(kho, 'An', time.time())['agents']}
        self.assertEqual(ag, {'a': [], 'b': [], 'c': ['bao-gia']})

    def test_may_nay_ma_la_danh_sach(self):
        kho, hop = hop_moi()
        viet(os.path.join(hop, 'may-nay.json'), json.dumps({'may': 'PC-1', 'van_de': [{'ma': ['x']}, {'ma': {}}], 'cap_nhat': {'ly': ['x']}}))
        m = hop_thu.may_nay(hop, time.time())
        self.assertEqual((m['may'], m['van_de']), ('PC-1', []))
        self.assertNotIn('cap_nhat', m)


def docx(p, xml):
    with zipfile.ZipFile(p, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('word/document.xml', xml)
    return p


def doan(*chu):
    return '<w:document><w:body>%s</w:body></w:document>' % ''.join('<w:p><w:r><w:t>%s</w:t></w:r></w:p>' % c for c in chu)


class DocxLa(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(dir=TMP)

    def test_tep_thuong_doc_nhu_cu(self):
        p = docx(os.path.join(self.d, 'a.docx'), doan('Một', 'Hai &amp; ba', '') + '<w:p><w:r><w:t>dở')
        self.assertEqual(phien_ban.doc_dong_kem(p), (['Một', 'Hai & ba'], ''))

    def test_dong_nen_hong_khong_nem_loi(self):
        p = docx(os.path.join(self.d, 'hong.docx'), doan(*['Dòng %d' % i for i in range(200)]))
        with open(p, 'r+b') as f:
            f.seek(30 + len('word/document.xml'))       # ngay sau đầu mục: byte đầu của dòng nén thành kiểu khối không có (zlib.error)
            f.write(b'\xff' * 8)
        self.assertEqual(phien_ban.doc_dong_kem(p)[0], [])
        self.assertEqual(phien_ban.sha_chu(p), '')

    def test_the_doan_khong_dong_khong_treo(self):
        p = docx(os.path.join(self.d, 'la.docx'), '<w:p >' * 34000)      # 200 KB: mã cũ chạy bậc hai, gần nửa phút, trong lúc giữ khoá sổ
        t = time.time()
        phien_ban.doc_dong_kem(p)
        self.assertLess(time.time() - t, 10)

    def test_bung_qua_tran_thi_noi_chi_doc_mot_phan(self):
        p = docx(os.path.join(self.d, 'to.docx'), doan(*['x' * 1000] * 10))
        with mock.patch.object(tai_lieu, 'TOI_DA_XML', 2500):
            dong, mp = phien_ban.doc_dong_kem(p)
        self.assertLess(len(dong), 10)
        self.assertTrue(mp.startswith('Chỉ đọc một phần'), mp)


class SaoLuuDemKhiKhoaBan(unittest.TestCase):
    def test_khoa_ban_thi_thu_lai_va_bao_mot_lan(self):
        from thienkhu.phong.thu_kho import ThuKho
        L = lambda gio, phut: datetime.datetime(2026, 11, 17, gio, phut).timestamp()       # noqa: E731
        d, da = tempfile.mkdtemp(dir=TMP), []
        tk = ThuKho(d, dich=lambda: ('rclone', False, ('E:\\', 'SAOLUU')), nhat_ky=os.path.join(d, 'nk', 'rclone.log'), remote='r', bo_qua=(),
                    chay=None, bao=lambda loai, chu: da.append(chu), nhan=None, bao_loi=None, gio=(22, 0))
        tk.so['tu_dong'], tk.thu_dat, tk._chay_luot = True, lambda key: True, lambda *a: None
        co = {'dich': {'ngoai': {'lich': True}}}
        ban = dict(co, running=True)
        tk.khoa.acquire()                                               # một lượt thử khôi phục đang chạy
        self.assertEqual(tk.hen(ban, L(22, 1)), ['sao-luu-tu-dong'])
        self.assertIn('error', tk.lam('sao-luu-tu-dong', ban))
        for luc in (L(22, 2), L(22, 30), L(22, 30) + 2 * 3600):         # lượt kia còn chạy: chờ, không gọi rclone mỗi lượt; qua nửa đêm vẫn nợ
            self.assertEqual(tk.hen(ban, luc), [], luc)
        self.assertEqual(tk.hen(co, L(22, 30) + 2 * 3600 + 60), ['sao-luu-tu-dong'])       # trạng thái vừa hết "đang chạy" mà khoá chưa nhả
        self.assertIn('error', tk.lam('sao-luu-tu-dong', co))
        self.assertEqual(len(da), 1, da)                                # báo một lần, không báo mỗi lượt
        tk.khoa.release()
        self.assertEqual(tk.hen(co, L(22, 30) + 2 * 3600 + 120), ['sao-luu-tu-dong'])      # 00:32 hôm sau: trả nợ
        self.assertIn('msg', tk.lam('sao-luu-tu-dong', co))
        self.assertEqual(tk.hen(co, L(22, 30) + 2 * 3600 + 180), [])    # đã chép: không gọi nữa
        self.assertEqual(tk.hen(co, L(22, 1) + 86400), ['sao-luu-tu-dong'])                # lượt đêm của ngày mới vẫn tới giờ
        self.assertEqual(tk.hen(co, L(22, 2) + 86400), [])              # mỗi ngày một lần như cũ
        self.assertEqual(len(da), 1, da)
