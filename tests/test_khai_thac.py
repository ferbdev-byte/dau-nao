# -*- coding: utf-8 -*-
"""Trang AI tài liệu (POST /api/tai-lieu, thienkhu/khai_thac.py): chỉ quản trị viên có phiên, xét ở máy chủ; danh mục, lịch sử phiên bản, đối chiếu
hai phiên bản, so sánh tài liệu đã chọn qua bước kiểm của kho tri thức, phân tích nhanh, bằng chứng máy đưa cho Claude. Drive mô phỏng của
cong-cu/dien-tap-phan-tich.py; không gọi Claude (hàm giả), không gọi mạng, không gọi Google.
Chạy riêng: python van-phong/test_server.py test_khai_thac"""
import http.client
import importlib.util
import tempfile

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu import khai_thac, phien_ban  # noqa: E402

_sp = importlib.util.spec_from_file_location('dien_tap_phan_tich', os.path.join(GOC, 'cong-cu', 'dien-tap-phan-tich.py'))
dp = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(dp)                       # Drive mô phỏng dùng chung với công cụ diễn tập và test_phan_tich
F = dp.F


def goi(duong, than, h=None):
    """POST tới máy chủ tạm, đọc cả thân lời từ chối: (mã, JSON hay None). h None: mang phiên quản trị nếu kiểm thử đã đăng nhập."""
    c = http.client.HTTPConnection('127.0.0.1', PORT, timeout=30)
    hh = dict({'Content-Type': 'application/json', 'X-DauNao': '1'}, **(PHIEN if h is None else h))
    try:
        c.request('POST', duong, body=json.dumps(than).encode('utf-8'), headers=hh)
        r = c.getresponse()
        b = r.read()
        return r.status, (json.loads(b.decode('utf-8')) if b[:1] == b'{' else None)
    finally:
        c.close()


class _AiTaiLieu(unittest.TestCase):
    """Mỗi bài một Drive mô phỏng mới, máy chủ tạm trỏ vào đó, kho tri thức bật, đầu não giả ghi lại lời đưa cho nó."""

    def setUp(self):
        self.cu_q = (tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_CHUNG, tai_lieu.CHUNG, tai_lieu.DRIVE_BAN, tai_lieu.DRIVE_GHIM)
        tai_lieu.PHAN_QUYEN = tai_lieu.DRIVE_CHUNG = tai_lieu.CHUNG = tai_lieu.DRIVE_BAN = tai_lieu.DRIVE_GHIM = None
        self.kho, self.db = dp.dung(tempfile.mkdtemp(dir=TMP))
        self.cu = (srv.KHO, srv.TL_DB, srv.CLAUDE, srv.AI_FILE, srv.dau_nao_nghi, dict(srv.AI), os.environ.get('DAUNAO_TRI_THUC'))
        srv.KHO, srv.TL_DB, srv.CLAUDE = self.kho, self.db, __file__
        srv.AI_FILE = os.path.join(tempfile.mkdtemp(dir=TMP), 'goi-ai.json')
        self.loi, self.tra = [], ''
        srv.dau_nao_nghi = lambda loi, **k: (self.loi.append((loi, k)), (self.tra.pop(0) if isinstance(self.tra, list) else self.tra, ''))[1]
        os.environ['DAUNAO_TRI_THUC'] = '1'

    def tearDown(self):
        srv.KHO, srv.TL_DB, srv.CLAUDE, srv.AI_FILE, srv.dau_nao_nghi, ai, bat = self.cu
        srv.AI.clear()
        srv.AI.update(ai)
        if bat is None:
            os.environ.pop('DAUNAO_TRI_THUC', None)
        else:
            os.environ['DAUNAO_TRI_THUC'] = bat
        tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_CHUNG, tai_lieu.CHUNG, tai_lieu.DRIVE_BAN, tai_lieu.DRIVE_GHIM = self.cu_q

    def api(self, viec, **than):
        ma, j = goi('/api/tai-lieu', dict(than, viec=viec))
        self.assertEqual(ma, 200, j)
        return j


class AiTaiLieuQuyen(_AiTaiLieu):
    def test_chua_co_mat_khau_thi_ai_tai_lieu_dong(self):
        for duong, than in (('/api/tai-lieu', {'viec': 'trang_thai'}), ('/api/tai-lieu', {'viec': 'danh_muc'}),
                            ('/api/ask', {'q': 'Báo giá Minh Long mới nhất là bao nhiêu?', 'che_do': 'tai-lieu'})):
            ma, j = goi(duong, than)
            self.assertEqual(ma, 403, duong)
            self.assertTrue(j['can_quan_tri'])
            self.assertIn('chỉ dành cho quản trị viên đã đăng nhập', j['error'])
        self.assertEqual(self.loi, [])                                                       # không gọi Claude
        self.assertEqual(goi('/api/act', {'do': 'khong-co'}), (200, {'error': 'Không có việc đó.'}))   # phần khác của trang vẫn như cũ

    def test_co_mat_khau_chi_phien_quan_tri_moi_dung_duoc(self):
        ck = dang_nhap_quan_tri(self)
        gia = 'phien_dieu_hanh=%d.%s.%s' % (time.time() + 3600, '0' * 32, '0' * 64)
        for h in ({}, {'X-Khoa-May': mc.dang_nhap.khoa_may()}, {'Cookie': gia}):    # không phiên, khoá máy của cửa MCP, phiên giả: đều không vào
            for than in ({'viec': 'danh_muc'}, {'viec': 'trang_thai', 'nguoi': 'Admin', 'quan_tri': True}):
                self.assertEqual(goi('/api/tai-lieu', than, h)[0], 401, (h, than))
            self.assertEqual(goi('/api/ask', {'q': 'Báo giá Minh Long?', 'che_do': 'tai-lieu'}, h)[0], 401, h)
        j = self.api('trang_thai')
        self.assertEqual((j['quan_tri'], j['tri_thuc'], j['toi_da_chon']), (True, True, khai_thac.TOI_DA_CHON))
        self.assertEqual(goi('/api/dang-xuat', {}, {'Cookie': ck})[0], 200)
        self.assertEqual(goi('/api/tai-lieu', {'viec': 'trang_thai'}, {'Cookie': ck})[0], 401)   # đã đăng xuất: phiên cũ không dùng lại được
        self.assertEqual(self.loi, [])

    def test_nguoi_hoi_do_may_chu_dat_khong_theo_than_yeu_cau(self):
        dang_nhap_quan_tri(self)
        tai_lieu.PHAN_QUYEN = lambda: {'Binh': ['Hợp đồng']}
        tai_lieu.DRIVE_CHUNG = lambda: ['02_BaoCao_DaDuyet']
        het = {x['fid'] for x in self.api('danh_muc', nguoi='Binh', ban='Binh')['ds']}      # thân yêu cầu không chọn được người hỏi
        binh = {x['fid'] for x in khai_thac.danh_muc(self.kho, self.db, 'Binh')['ds']}
        self.assertEqual(het, {x['fid'] for x in khai_thac.danh_muc(self.kho, self.db)['ds']})
        self.assertLess(len(binh), len(het))                                                 # quyền của bàn vẫn xét ở máy chủ khi có người hỏi
        self.assertNotIn(F['luong'], binh)
        self.assertEqual(khai_thac.lich_su(self.kho, self.db, F['luong'], 'Binh'),
                         {'loi': 'Không có tài liệu này trong sổ phiên bản Drive, hoặc bạn không được đọc tài liệu này.'})

    def test_kho_tri_thuc_tat_thi_chi_bao_trang_thai(self):
        dang_nhap_quan_tri(self)
        os.environ['DAUNAO_TRI_THUC'] = '0'
        self.assertFalse(self.api('trang_thai')['tri_thuc'])
        for viec in ('danh_muc', 'lich_su', 'hoi', 'so_sanh', 'phan_tich'):
            self.assertIn('Kho tri thức đang tắt', self.api(viec, fid=F['bgML'], q='Báo giá?', kieu='bao_gia')['error'], viec)
        self.assertEqual(self.loi, [])


class AiTaiLieuKho(_AiTaiLieu):
    def setUp(self):
        super().setUp()
        dang_nhap_quan_tri(self)

    def test_danh_muc_moi_tai_lieu_drive(self):
        j = self.api('danh_muc')
        so = phien_ban.doc(self.kho)['tep']
        self.assertEqual(j['tong'], len([m for m in so if so[m]['ban']]))
        theo = {x['fid']: x for x in j['ds']}
        for ten in ('bgML', 'bgAP', 'hdAP', 'luong'):
            self.assertIn(F[ten], theo, ten)
        x = theo[F['bgML']]
        self.assertEqual(x['n'], x['tong'])
        self.assertTrue(x['ten'] and x['noi'].startswith('Drive') and x['chu_tt'] and x['luc'])
        self.assertIn('Dữ liệu Drive tính tới lượt kéo thành công lúc', j['du_lieu'])

    def test_lich_su_va_doi_chieu_hai_phien_ban(self):
        ls = self.api('lich_su', fid=F['bgML'])
        n = ls['ban'][0]['tong']
        self.assertGreaterEqual(n, 2)
        self.assertEqual([b['n'] for b in ls['ban']], list(range(n, 0, -1)))                 # mới trước
        self.assertTrue(ls['ban'][0]['hien_tai'] and all(b['con_ban'] and len(b['sha']) == 12 and b['lich'] for b in ls['ban']))
        dc = self.api('doi_chieu', fid=F['bgML'], a=n, b=1)                                  # thứ tự nào cũng được: bản cũ trước
        self.assertEqual((dc['cu']['n'], dc['moi']['n']), (1, n))
        self.assertTrue(any(d[0] == '-' for d in dc['dong']) and any(d[0] == '+' for d in dc['dong']), dc['dong'])
        so = phien_ban.doc(self.kho)['tep'][F['bgML']]['ban']
        cu = phien_ban.doc_dong(os.path.join(self.kho, so[0]['tep']))
        moi = phien_ban.doc_dong(os.path.join(self.kho, so[-1]['tep']))
        self.assertEqual({d[1] for d in dc['dong'] if d[0] == '-'}, set(cu) - set(moi))       # đúng các dòng chỉ có ở bản cũ
        self.assertEqual({d[1] for d in dc['dong'] if d[0] == '+'}, set(moi) - set(cu))
        self.assertEqual(len(dc['so_lieu']['doi']), len(khai_thac.phan_tich.khac_so_lieu(cu, moi)[0]))
        for than, loi in (({'fid': F['bgML'], 'a': 1, 'b': 1}, 'Chọn hai phiên bản khác nhau.'), ({'fid': F['bgML'], 'a': 1, 'b': 99}, 'Không có phiên bản đó'),
                          ({'fid': '../../x', 'a': 1, 'b': 2}, 'Mã File ID không hợp lệ.'), ({'fid': 'K' * 25, 'a': 1, 'b': 2}, 'Không có tài liệu này')):
            self.assertIn(loi, self.api('doi_chieu', **than)['error'])
        self.assertIn('Mã File ID không hợp lệ.', self.api('lich_su', fid=['x'])['error'])

    def test_so_sanh_tai_lieu_da_chon_qua_buoc_kiem(self):
        self.tra = 'Hai tài liệu là báo giá gửi hai công ty khác nhau [N1] [N2].'
        j = self.api('so_sanh', fid=[F['bgAP'], F['bgHB']])
        self.assertTrue(j['answer'].startswith(self.tra), j)
        self.assertIn('\n\nNguồn (máy ghi theo mã bằng chứng):\n[N1] ', j['answer'])
        self.assertTrue(j['tri_thuc']['xac_minh'])
        self.assertEqual(len(self.loi), 1)
        loi, k = self.loi[0]
        self.assertEqual(k, {'doc_kho': False, 'het_gio': 240})                               # đầu não không công cụ, không đọc kho
        self.assertIn('Câu hỏi: ' + khai_thac.SO_SANH, loi)
        for ma in (F['bgAP'], F['bgHB']):
            self.assertIn(ma, loi)
            self.assertIn(ma, j['tri_thuc']['chu_bang_chung'])                                # đúng chữ máy đưa cho Claude, để quản trị viên kiểm
        self.assertEqual(j['tri_thuc']['chu_bang_chung'], loi.split('=== BẰNG CHỨNG ===\n', 1)[1].split('\n=== HẾT BẰNG CHỨNG ===', 1)[0])
        self.assertNotIn(F['luong'], loi)                                                     # tài liệu không chọn không vào lời đưa cho Claude
        self.loi.clear()
        self.tra = 'Tổng giá trị là 9.999.999 đ [N1].'                                       # con số bịa: hai lần không đạt, máy từ chối
        j = self.api('so_sanh', fid=[F['bgAP'], F['bgHB']], q='Báo giá nào cao hơn?')
        self.assertTrue(j['answer'].startswith('Chưa trả lời được bằng câu đã kiểm chứng'), j['answer'])
        self.assertNotIn('9.999.999', j['answer'])
        self.assertEqual((j['tri_thuc']['xac_minh'], len(self.loi)), (False, 2))
        self.assertIn('Câu hỏi: Báo giá nào cao hơn?', self.loi[0][0])
        self.loi.clear()
        for fid in ([], [F['bgAP']] * 1 + ['K' * 25], [F[x] for x in ('bgML', 'bgAP', 'bgHB', 'hdML', 'hdAP')], 'chu', [1]):
            self.assertIn('error', self.api('so_sanh', fid=fid), fid)
        self.assertEqual(self.loi, [])

    def test_phan_tich_nhanh_kem_bang_chung(self):
        srv.CLAUDE = os.path.join(TMP, 'khong-co-claude.exe')                                 # không có Claude: vẫn có kết quả máy lập
        j = self.api('phan_tich', kieu='bao_gia')
        self.assertTrue(j['answer'].startswith('PHÂN TÍCH NHIỀU TÀI LIỆU GOOGLE DRIVE'), j)
        self.assertEqual(j['tri_thuc']['phan_tich']['kieu'], ['bao_gia'])
        self.assertIn('[N4] BG_AnPhat_2026-11-14.docx\nPhiên bản: 1/1', j['tri_thuc']['chu_bang_chung'])     # đúng chữ máy đưa cho Claude
        self.assertIn((F['bgAP'], 'N4'), [(x['fid'], x['ma']) for x in j['tri_thuc']['bang_chung']])       # nguồn: mã nào là File ID nào
        self.assertEqual(self.api('phan_tich', kieu='van_de')['tri_thuc']['phan_tich']['kieu'], list(khai_thac.phan_tich.KIEU))
        self.assertIn('Không có kiểu phân tích đó.', self.api('phan_tich', kieu='xoa_het')['error'])
        self.assertIn('Thiếu câu hỏi.', self.api('hoi', q='  ')['error'])
        self.assertIn('Không có việc đó.', self.api('sua_drive')['error'])
        self.assertEqual(self.loi, [])

    def test_chi_doc_khong_doi_gi_trong_kho(self):
        def anh():
            ra = []
            for g, _d, ds in os.walk(self.kho):
                for x in ds:
                    p = os.path.join(g, x)
                    if not p.endswith(('.db', '.db-wal', '.db-shm', '.db-journal')):
                        with open(p, 'rb') as f:
                            ra.append((p, hashlib.sha256(f.read()).hexdigest()))
            return sorted(ra)
        truoc = anh()
        self.tra = 'Báo giá An Phát [N1].'
        self.api('danh_muc')
        self.api('lich_su', fid=F['bgML'])
        self.api('doi_chieu', fid=F['bgML'], a=1, b=2)
        self.api('so_sanh', fid=[F['bgAP'], F['hdAP']])
        self.assertEqual(anh(), truoc)
