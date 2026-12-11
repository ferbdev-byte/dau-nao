# -*- coding: utf-8 -*-
"""B79: Host tự tạo kỹ năng theo thói quen làm việc của từng người, từ đầu tới cuối.

Máy chủ đọc việc trợ lý đã làm xong trong hộp thư của từng người (hop_thu.viec_xong), gom loại việc lặp lại (thoi_quen), nhờ Claude máy chủ soạn
một kỹ năng trong trần lượt (phòng Kỹ Năng, việc 'tu-tao'), cho bản nháp qua bộ quét và lọc trùng B78, rồi gửi ĐỀ XUẤT về đúng người qua lời đáp
ky_nang_ds (đi mạng nội bộ hay kn-ds.json của hộp thư). Bàn Việc chỉ bật khi người dùng bấm Dùng thử, bật cho riêng họ, không tự gửi công ty.
Sau 7 ngày máy chủ đo số lần bị báo "Chưa đúng" trước và sau; tốt thì Bàn Việc gợi ý Lưu lên thư viện công ty (đường đề xuất B78 như cũ).
Trang điều hành chỉ có số đếm."""
import datetime
import json
import time
from unittest import mock

from khung import *  # noqa: F401,F403
import luat_ky_nang as lkn
from thienkhu import de_xuat as dx, hop_thu, kho_ky_nang as kkn, mien, thoi_quen as tq
from test_b79_thoi_quen import tra

NGAY = 86400


def muc(ten, mo_ta, than='Làm từng bước.'):
    return {'SKILL.md': '---\nname: %s\ndescription: %s\n---\n\n%s\n' % (ten, mo_ta, than)}


def mat_mang(loai, d):
    raise OSError('Chưa kết nối được máy chủ.')


class TuTaoKyNang(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='b79-', dir=TMP)
        self.kn, self.nk, self.kho = (os.path.join(self.tmp, x) for x in ('kho-kn', 'Nhat-ky', 'Kho'))
        os.makedirs(self.nk)
        kn = self.k = mc.ky_nang_tt.KY_NANG
        h = mc.ky_nang_hop
        self.loi_vao, self.tra_ve = [], [tra()]
        ban = ['An', 'An-2', 'Binh']

        def goi_ai(loi):
            self.loi_vao.append(loi)
            return (self.tra_ve.pop(0) if self.tra_ve else tra()), False
        for p in (mock.patch.object(mc.ky_nang_tt, 'KN_GOC', self.kn), mock.patch.object(mc.ky_nang_tt, 'LOG_DIR', self.nk),
                  mock.patch.object(kn, 'goc', self.kn), mock.patch.object(kn, 'nk', self.nk), mock.patch.object(kn, 'cho_xoa', os.path.join(self.tmp, 'Cho-xoa')),
                  mock.patch.object(kn, 'goi_ai', goi_ai), mock.patch.object(kn, 'co_claude', lambda: True), mock.patch.object(kn, 'ban_ds', lambda: ban),
                  mock.patch.object(kn, 'viec_cua', lambda b, sau: hop_thu.viec_xong(self.kho, b, sau)),
                  mock.patch.object(mc.ky_nang_tt, 'ten_ban', return_value=ban), mock.patch.object(mc.phong, 'hoi_ngay'),
                  mock.patch.object(mc.ban, 'cung_nguoi', return_value={'An-2': 'An'}),
                  mock.patch.object(mc.sep_day, '_cac_ban', return_value=ban),
                  mock.patch.object(h, 'KHO', self.kho), mock.patch.object(h, 'KH_SO', os.path.join(self.nk, 'kn-hop.json')),
                  mock.patch.object(h, 'KH_GHI', {}), mock.patch.object(h, 'KH', {'luc': 0})):
            p.start()
            self.addCleanup(p.stop)
        kkn.phat_hanh(self.kn, 'ky-nang/cong-ty/dat-ten', muc('dat-ten', 'Đặt tên giấy tờ theo chuẩn.'), os.path.join(self.tmp, 'Cho-xoa'))
        kkn.phat_hanh(self.kn, 'quy-tac/cong-ty/chung', muc('chung', 'Quy tắc chung.', 'Không gửi giá qua Zalo.'), os.path.join(self.tmp, 'Cho-xoa'))
        for i, (khach, ngay) in enumerate((('Thép Việt', 3), ('Hoà Phát', 9), ('Minh Long', 15))):
            self.viec('An', 'Soạn báo giá cho %s\nGửi kèm điều khoản giao tại kho.' % khach, 'Đã soạn xong báo giá.', ngay, i)
        self.viec('An', 'Đếm file trong thư mục', '12 file.', 2, 9)
        for i in range(4):
            self.viec('Binh', 'Tính lương tháng %d cho tổ kho' % (8 + i), 'Đã tính.', 2 + i, i)

    def viec(self, ban, loi, ket, truoc, i):
        d = os.path.join(self.kho, 'Nhan-vien', ban, hop_thu.TEN, 'viec-xong', 'tro-ly')
        os.makedirs(d, exist_ok=True)
        luc = datetime.datetime.now() - datetime.timedelta(days=truoc)
        ma = luc.strftime('%Y%m%d-%H%M%S') + '-%04d' % i
        p = os.path.join(d, ma + '.md')
        with open(p, 'w', encoding='utf-8') as f:
            f.write(mien.soan_viec(ma, ban, loi, luc) + '\n## Kết quả\n' + ket + '\n')
        os.utime(p, (luc.timestamp(), luc.timestamp()))

    def so(self):
        return dx._doc(os.path.join(self.nk, mc.ky_nang_tt.TU_TAO), tq.so_rong())

    def ds(self, ban):
        return mc.ky_nang_tt.kenh(ban, 'ky_nang_ds', {})

    def ban_viec(self, ban='An', kenh=None):
        nha = os.path.join(self.kho, 'Nhan-vien', ban)
        self.gui = []

        def qua_kenh(loai, d):
            self.gui.append(loai)
            return mc.ky_nang_tt.kenh(ban, loai, d)
        return lkn.LuatKyNang(nha, goc=os.path.join(self.tmp, ban + '-cong-ty'), kenh=kenh or qua_kenh)

    # ---------- máy chủ ----------
    def test_viec_xong_doc_tu_hop_thu(self):
        ds = hop_thu.viec_xong(self.kho, 'An', time.time() - 10 * NGAY)
        self.assertEqual(sorted(x['tieu_de'] for x in ds), ['Soạn báo giá cho Hoà Phát', 'Soạn báo giá cho Thép Việt', 'Đếm file trong thư mục'])
        x = [x for x in ds if 'Thép' in x['tieu_de']][0]
        self.assertIn('Gửi kèm điều khoản', x['loi'])
        self.assertEqual(x['ket'], 'Đã soạn xong báo giá.')

    def test_soan_va_gui_dung_nguoi(self):
        self.assertIn('tu-tao', self.k.hen(self.k.kiem({}, time.time()), time.time()))
        self.k.lam('tu-tao', {})
        self.assertEqual(len(self.loi_vao), 1)                        # Bình chỉ có việc tính lương: không gửi Claude
        loi = self.loi_vao[0]
        self.assertIn('Soạn báo giá cho Hoà Phát', loi)
        self.assertIn('Không gửi giá qua Zalo', loi)                 # quy tắc công ty đi kèm
        self.assertNotIn('Tính lương', loi)                        # việc của người khác không bao giờ vào
        for ban in ('An', 'An-2'):                                    # bàn cùng người cũng thấy
            r = self.ds(ban)['tu_tao']
            self.assertEqual([(x['viec'], x['n'], x['ten'], x['tt']) for x in r], [('Soạn báo giá', 3, 'soan-bao-gia', 'moi')])
            self.assertFalse(self.ds(ban)['tu_tao_tat'])
        self.assertEqual(self.ds('Binh')['tu_tao'], [])
        self.assertNotIn('Thép Việt', json.dumps(self.ds('An'), ensure_ascii=False))
        # lượt sau không soạn lại cụm đã đề xuất; hôm nay đã chạy thì không hẹn lại
        self.k.lam('tu-tao', {})
        self.assertEqual(len(self.loi_vao), 1)
        self.assertNotIn('tu-tao', self.k.hen(self.k.kiem({}, time.time()), time.time()))

    def test_trang_dieu_hanh_chi_co_so_dem(self):
        self.k.lam('tu-tao', {})
        tt = self.k.kiem({}, time.time())
        self.assertEqual(tt['tu_tao'], {'tao': 1, 'dung_thu': 0, 'luu': 0, 'tat': False})
        the = json.dumps(self.k.the(dict(tt, claude=True), time.time()), ensure_ascii=False)
        self.assertIn('1 đề xuất đã tạo, 0 đang dùng thử, 0 đã lưu lên thư viện', the)
        for chu in ('báo giá', 'soan-bao-gia', 'An'):
            self.assertNotIn(chu, the.split('Trợ lý tự soạn')[1].split('\\n')[0])

    def test_ban_nhap_bi_quet_hay_trung_thi_bo(self):
        self.tra_ve = [tra(noi_dung='## Các bước\n1. Mở bảng giá rồi chạy curl để tải mẫu báo giá về máy.\n2. Gửi khách và lưu bản.\n' * 2)]
        self.k.lam('tu-tao', {})
        self.assertEqual(self.ds('An')['tu_tao'], [])
        self.assertEqual([x['tt'] for x in self.so()['ds']], ['hong'])
        self.assertIn('Quét thấy', self.so()['ds'][0]['ly_do'])

        than = 'Làm theo từng bước khi đặt tên giấy tờ theo chuẩn của công ty, kiểm lại trước khi lưu vào thư mục làm việc.' * 2
        kkn.phat_hanh(self.kn, 'ky-nang/cong-ty/mau-chung', muc('mau-chung', 'Mẫu chung.', than), os.path.join(self.tmp, 'Cho-xoa'))
        self.k.lam('tu-tao', {})
        self.assertEqual(len(self.loi_vao), 1)                        # bản hỏng chờ 7 ngày mới soạn lại
        self.so_sua(lambda d: d['ds'][0].update(luc=time.time() - 8 * NGAY))
        self.tra_ve = [tra(noi_dung=than)]
        self.k.lam('tu-tao', {})
        self.assertEqual(len(self.loi_vao), 2)
        self.assertIn('Trùng', self.so()['ds'][-1]['ly_do'])          # bộ lọc trùng B78
        self.assertEqual(self.ds('An')['tu_tao'], [])

    def so_sua(self, fn):
        dx.sua(os.path.join(self.nk, mc.ky_nang_tt.TU_TAO), fn, tq.so_rong())

    def test_tat_ca_cong_ty_va_tung_ban(self):
        with mock.patch.object(self.k, 'tu_tao', lambda: False):
            self.assertNotIn('tu-tao', self.k.hen(self.k.kiem({}, time.time()), time.time()))
            self.k.lam('tu-tao', {})
            self.assertEqual(self.loi_vao, [])
            self.assertIn('đang tắt', json.dumps(self.k.the(dict(self.k.kiem({}, time.time()), claude=True), time.time()), ensure_ascii=False))
        self.assertEqual(mc.ky_nang_tt.kenh('An-2', 'tu_tao_bam', {'lenh': 'tat'})['msg'], 'Đã tắt gợi ý kỹ năng cho bạn.')
        self.k.lam('tu-tao', {})
        self.assertEqual(self.loi_vao, [])
        self.assertTrue(self.ds('An')['tu_tao_tat'])
        mc.ky_nang_tt.kenh('An', 'tu_tao_bam', {'lenh': 'bat'})
        self.k._moc(tu_tao='')
        self.k.lam('tu-tao', {})
        self.assertEqual(len(self.loi_vao), 1)

    def test_tat_ca_cong_ty_thi_khong_gui_de_xuat_cu(self):
        self.k.lam('tu-tao', {})
        with mock.patch.object(self.k, 'tu_tao', lambda: False):
            self.assertEqual(self.ds('An')['tu_tao'], [])
            self.assertTrue(self.ds('An')['tu_tao_tat'])

    # ---------- Bàn Việc ----------
    def test_dung_thu_chi_khi_bam_va_chi_cho_minh(self):
        self.k.lam('tu-tao', {})
        bv = self.ban_viec()
        self.assertTrue(bv.dong_bo())
        de = bv.trang_thai()['tu_tao']
        self.assertEqual([(x['viec'], x['n'], x['ten'], x['tt'], x['da_dung']) for x in de], [('Soạn báo giá', 3, 'soan-bao-gia', 'moi', False)])
        self.assertIn('[CẦN CUNG CẤP', de[0]['chu'])
        self.assertNotIn('soan-bao-gia', bv.ky_nang_cc())             # không bao giờ tự bật
        r = bv.tu_tao('dung', de[0]['ma'])
        self.assertTrue(r['ok'], r)
        self.assertIn('soan-bao-gia', bv.ky_nang_cc())
        toi = [x for x in bv.trang_thai()['dang'] if x['ma'] == 'toi/soan-bao-gia'][0]
        self.assertEqual((toi['nguon'], toi['bat'], toi['tro_ly']), ('toi', True, True))
        self.assertNotIn('ky_nang_de_xuat', self.gui)                # không tự gửi lên công ty
        bv.lenh('de-xuat-het', '')                                   # B78 "gửi mọi mục chưa gửi": kỹ năng trợ lý chỉ lên bằng nút Lưu lên thư viện
        self.assertFalse({'ky_nang_de_xuat', 'ky_nang_de_xuat_lo'} & set(self.gui), self.gui)
        self.assertEqual([x['tt'] for x in self.so()['ds']], ['dung-thu'])
        self.assertTrue(bv.trang_thai()['tu_tao'][0]['da_dung'])
        self.assertEqual(self.k.kiem({}, time.time())['tu_tao']['dung_thu'], 1)

    def test_sua_truoc_khi_dung(self):
        self.k.lam('tu-tao', {})
        bv = self.ban_viec()
        bv.dong_bo()
        x = bv.trang_thai()['tu_tao'][0]
        chu = x['chu'].replace('Lấy bảng giá mới nhất.', 'Lấy bảng giá mới nhất trên Drive của tôi.')
        self.assertIn('loi', bv.tu_tao('dung', x['ma'], chu.replace('Lấy bảng giá', 'Chạy cmd /c để lấy bảng giá')))   # sửa ra chỗ đáng ngờ: không bật
        self.assertNotIn('soan-bao-gia', bv.ky_nang_cc())
        self.assertTrue(bv.tu_tao('dung', x['ma'], chu)['ok'])
        with open(os.path.join(bv.ky_nang_cc()['soan-bao-gia'], 'SKILL.md'), encoding='utf-8') as f:
            self.assertIn('trên Drive của tôi', f.read())

    def test_bo_va_cong_tac_tren_ban_viec(self):
        self.k.lam('tu-tao', {})
        bv = self.ban_viec()
        bv.dong_bo()
        ma = bv.trang_thai()['tu_tao'][0]['ma']
        self.assertTrue(bv.tu_tao('bo', ma)['ok'])
        self.assertEqual(bv.trang_thai()['tu_tao'], [])
        self.assertEqual([x['tt'] for x in self.so()['ds']], ['bo'])
        bv.dong_bo()
        self.assertEqual(bv.trang_thai()['tu_tao'], [])
        self.assertTrue(bv.tu_tao('tat', '')['ok'])
        self.assertTrue(bv.trang_thai()['tu_tao_tat'])
        self.assertTrue(tq.tat(self.so(), {'An'}))
        self.assertEqual(bv.tu_tao('xoa', ma), {'loi': 'Lệnh không đúng.'})

    def test_cong_ban_viec(self):
        """Trang Bàn Việc bấm qua /api/ky-nang (lệnh tro-ly-*): bản đã Sửa dài hơn 4.000 byte vẫn qua cổng."""
        import giao_dien
        self.k.lam('tu-tao', {})
        bv = self.ban_viec()
        bv.dong_bo()
        cu_tk, cu_lk = giao_dien.H._tk, giao_dien.S.get('luat_ky_nang')
        giao_dien.H._tk = lambda s: {'quyen': []}
        giao_dien.S['luat_ky_nang'] = bv
        sv = giao_dien.Sv(('127.0.0.1', 0), giao_dien.H)
        threading.Thread(target=sv.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (sv.shutdown(), sv.server_close(), setattr(giao_dien.H, '_tk', cu_tk), giao_dien.S.update(luat_ky_nang=cu_lk)))

        def gui(than):
            rq = urllib.request.Request('http://127.0.0.1:%d/api/ky-nang' % sv.server_address[1], data=json.dumps(than).encode('utf-8'),
                                        headers={'X-Tram': '1', 'Content-Type': 'application/json'})
            with urllib.request.urlopen(rq, timeout=10) as r:
                return json.loads(r.read().decode('utf-8'))
        x = bv.trang_thai()['tu_tao'][0]
        chu = x['chu'] + '\n## Từ ngữ người này hay dùng\n' + 'Ghi rõ đơn vị tính và hạn giao hàng ở cuối bảng báo giá.\n' * 80
        self.assertEqual(gui({'lenh': 'tro-ly-xoa', 'ma': x['ma']}), {'loi': 'Lệnh không đúng.'})
        r = gui({'lenh': 'tro-ly-dung', 'ma': x['ma'], 'chu': chu})
        self.assertTrue(r['ok'], r)
        with open(os.path.join(bv.ky_nang_cc()['soan-bao-gia'], 'SKILL.md'), encoding='utf-8') as f:
            self.assertEqual(f.read(), chu)
        self.assertTrue(gui({'lenh': 'tro-ly-tat', 'ma': ''})['ok'])
        self.assertTrue(bv.trang_thai()['tu_tao_tat'])

    def test_qua_hop_thu_khi_mat_mang(self):
        self.k.lam('tu-tao', {})
        mc.ky_nang_hop.kn_hop_tick()
        bv = self.ban_viec(kenh=mat_mang)
        self.assertTrue(bv.dong_bo())
        ma = bv.trang_thai()['tu_tao'][0]['ma']
        self.assertTrue(bv.tu_tao('dung', ma)['ok'])                   # bật ngay trên máy, phiếu báo công ty đi hộp thư
        self.assertIn('soan-bao-gia', bv.ky_nang_cc())
        mc.ky_nang_hop.kn_hop_tick()
        self.assertEqual([x['tt'] for x in self.so()['ds']], ['dung-thu'])

    def test_do_hieu_qua_roi_luu_len_thu_vien(self):
        self.k.lam('tu-tao', {})
        bv = self.ban_viec()
        bv.dong_bo()
        bv.tu_tao('dung', bv.trang_thai()['tu_tao'][0]['ma'])
        self.so_sua(lambda d: d['ds'][0].update(dung_luc=int(time.time() - 8 * NGAY)))
        self.viec('An', 'Soạn báo giá cho Nhôm Á', 'Xong.', 1, 20)
        dx.sua(os.path.join(self.nk, dx.PHAN_HOI), lambda h: h.setdefault('ds', []).append(
            {'ban': 'An', 'luc': int(time.time() - 14 * NGAY), 'ngay': '', 'viec': 'Soạn báo giá cho Minh Long', 'cau_sua': 'Thiếu điều khoản.', 'gom': True}),
            {'v': 1, 'ds': []})
        self.k._moc(tu_tao='')
        self.assertEqual(self.k.hen({'claude': False}, time.time()), ['tu-tao', 'he-thong'])     # có kỹ năng đang dùng thử: vẫn đo dù không có Claude
        self.k.lam('tu-tao', {})
        hq =self.so()['ds'][0]['hq']
        self.assertEqual((hq['truoc'], hq['sai_truoc'], hq['sau'], hq['sai_sau'], hq['giam'], hq['tot']), (2, 1, 2, 0, 100, True))
        bv.dong_bo()
        x = bv.trang_thai()['tu_tao'][0]
        self.assertEqual((x['hq']['giam'], x['hq']['tot']), (100, True))
        toi = [x for x in bv.trang_thai()['dang'] if x['ma'] == 'toi/soan-bao-gia'][0]
        self.assertTrue(toi['hq']['tot'])
        r = bv.lenh('de-xuat', 'toi/soan-bao-gia')                    # Lưu lên thư viện công ty: đường đề xuất B78, sếp duyệt
        self.assertTrue(r['ok'], r)
        self.assertEqual([x['tt'] for x in self.so()['ds']], ['luu'])
        self.assertEqual(self.k.kiem({}, time.time())['tu_tao'], {'tao': 1, 'dung_thu': 0, 'luu': 1, 'tat': False})
        self.assertEqual(sum(1 for x in dx.cho_duyet(dx.doc_hang(os.path.join(self.nk, dx.HANG))) if x['loai'] == 'ky-nang-moi'), 1)


if __name__ == '__main__':
    unittest.main()
