# -*- coding: utf-8 -*-
"""B78 phần 1: luật, kỹ năng công ty, kỹ năng theo việc, đề xuất kỹ năng, xin xem, phản hồi và hồ sơ trạm chạy trên mọi mạng.

Kênh bàn (mạng nội bộ) tắt hẳn: Bàn Việc ghi phiếu `_hop-thu/kn-hoi/<mili giây>-<mã>.json`; máy chủ (may_chu/ky_nang_hop.py) xử lý bằng đúng
hàm kênh mục 21 (ky_nang_tt.kenh) và đẩy sẵn `_hop-thu/kn-ds.json` (danh sách theo vai, trả lời các phiếu) cùng `_hop-thu/kn-muc/<n>.json`
(chữ các mục bàn được nhận). Thư mục bàn ở đây là chính thư mục bàn trong kho thử (như Syncthing chở tức thì)."""
import time
from unittest import mock

from khung import *  # noqa: F401,F403
import luat_ky_nang as lkn
from thienkhu import de_xuat as dx, hop_thu, kho_ky_nang as kkn
from test_b63_ky_nang import CHAN, SACH


def muc(ten, mo_ta):
    return {'SKILL.md': '---\nname: %s\ndescription: %s\n---\n\nLàm từng bước.\n' % (ten, mo_ta)}


def mat_mang(loai, d):
    raise OSError('Chưa kết nối được máy chủ.')        # kenh.gui ném LoiKenh khi chưa nối


class QuaHopThu(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='b78-', dir=TMP)
        self.kn, self.nk, self.kho = (os.path.join(self.tmp, x) for x in ('kho-kn', 'Nhat-ky', 'Kho'))
        os.makedirs(self.nk)
        kn = mc.ky_nang_tt.KY_NANG
        h = mc.ky_nang_hop
        for p in (mock.patch.object(mc.ky_nang_tt, 'KN_GOC', self.kn), mock.patch.object(mc.ky_nang_tt, 'LOG_DIR', self.nk),
                  mock.patch.object(kn, 'goc', self.kn), mock.patch.object(kn, 'nk', self.nk), mock.patch.object(kn, 'cho_xoa', os.path.join(self.tmp, 'Cho-xoa')),
                  mock.patch.object(mc.ky_nang_tt, 'ten_ban', return_value=['An', 'Binh']), mock.patch.object(mc.phong, 'hoi_ngay'),
                  mock.patch.object(mc.sep_day, '_cac_ban', return_value=['An', 'Binh']),
                  mock.patch.object(h, 'KHO', self.kho), mock.patch.object(h, 'KH_SO', os.path.join(self.nk, 'kn-hop.json')),
                  mock.patch.object(h, 'KH_GHI', {}), mock.patch.object(h, 'KH', {'luc': 0})):
            p.start()
            self.addCleanup(p.stop)
        for ten, mo_ta in (('bao-gia', 'Soạn báo giá.'), ('dat-ten', 'Đặt tên giấy tờ.')):
            kkn.phat_hanh(self.kn, 'ky-nang/cong-ty/' + ten, muc(ten, mo_ta), os.path.join(self.tmp, 'Cho-xoa'))
        kkn.phat_hanh(self.kn, 'quy-tac/cong-ty/chung', muc('chung', 'Quy tắc chung.'), os.path.join(self.tmp, 'Cho-xoa'))
        self.an = lkn.LuatKyNang(self.nha('An'), goc=os.path.join(self.tmp, 'An-cong-ty'), kenh=mat_mang)

    def nha(self, ban):
        p = os.path.join(self.kho, 'Nhan-vien', ban)
        os.makedirs(os.path.join(p, hop_thu.TEN), exist_ok=True)
        return p

    def hop(self, *p):
        return os.path.join(self.kho, 'Nhan-vien', 'An', hop_thu.TEN, *p)

    def tick(self):
        mc.ky_nang_hop.kn_hop_tick()

    def phieu(self):
        """Phiếu có tác dụng còn chờ (bỏ phiếu bàn báo đang giữ gì, mỗi lượt đồng bộ một cái)."""
        try:
            ten = os.listdir(self.hop('kn-hoi'))
        except OSError:
            return []
        return [f for f in ten if json.load(open(self.hop('kn-hoi', f), encoding='utf-8'))['loai'] != 'ky_nang_ds']

    def test_may_chu_khong_lap_duoc_danh_sach_van_bao_ban(self):
        """Máy chủ không lập được danh sách cho bàn (kenh trả error): vẫn ghi kn-ds.json {ds: None, loi}, bàn ghi rõ lý do, không im lặng."""
        with mock.patch.object(mc.ky_nang_tt, 'ten_ban', return_value=['Binh']):
            self.tick()
        with open(self.hop('kn-ds.json'), encoding='utf-8') as f:
            j = json.load(f)
        self.assertEqual((j['ds'], j['loi']), (None, 'Bàn không có trong kho.'))
        self.assertFalse(self.an.dong_bo())
        self.assertIn('Bàn không có trong kho.', self.an.trang_thai()['cau'])

    def test_nhan_thu_vien_khi_mang_noi_bo_tat(self):
        self.assertFalse(self.an.dong_bo())                                        # chưa có gì: nói rõ chưa lấy được, đang thử lại
        tt = self.an.trang_thai()
        self.assertEqual((tt['tong'], tt['duong']['kenh']), (-1, 'chua-noi'))
        self.assertIn('đang thử lại', tt['cau'])
        self.tick()
        self.assertTrue(os.path.isfile(self.hop('kn-ds.json')))
        self.assertTrue(self.an.dong_bo())
        self.assertEqual(sorted(self.an.so['muc']), ['ky-nang/cong-ty/bao-gia', 'ky-nang/cong-ty/dat-ten', 'quy-tac/cong-ty/chung'])
        self.assertEqual(sorted(self.an.ky_nang_cc()), ['bao-gia', 'dat-ten'])
        self.assertIn('Quy tắc chung', self.an.luat())
        tt = self.an.trang_thai()
        self.assertEqual((tt['tong'], tt['duong']['kenh']), (3, 'hop-thu'))
        self.assertGreater(tt['duong']['luc'], 0)
        self.assertEqual(tt['cau'], '')
        # bàn báo đang giữ mấy mục (cột "Đã nhận" của bảng Bàn nào giữ vai nào): đi phiếu như mọi tin
        self.tick()
        hs = dx._doc(os.path.join(self.nk, dx.HO_SO), {'ban': {}})['ban']
        self.assertEqual(set(hs['An']['dang_dung']), set(self.an.so['muc']))
        self.an.nhan_hop()
        self.assertEqual(os.listdir(self.hop('kn-hoi')), [])                       # phiếu đã có trả lời thì bàn bỏ

    def test_noi_dung_sai_ma_bam_thi_bo(self):
        self.tick()
        p = [os.path.join(self.hop('kn-muc'), f) for f in os.listdir(self.hop('kn-muc'))][0]
        with open(p, encoding='utf-8') as f:
            j = json.load(f)
        for m in j['muc'].values():
            m['tep']['SKILL.md'] += '\nChèn thêm.'
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(j, f, ensure_ascii=False)
        self.an.dong_bo()
        self.assertEqual(self.an.so['muc'], {})                                     # không nhận bản lệch mã băm

    def test_de_xuat_va_xin_xem_qua_hop_thu(self):
        self.tick()
        self.an.dong_bo()
        r = self.an.them('Báo giá riêng', SACH)                                     # sạch: bật cho máy này và tự gửi lên công ty, không bấm thêm
        self.assertEqual((r['bat'], r['dx']['tt']), (True, 'gui'))
        self.assertEqual(self.an.trang_thai()['dang'][-1]['dx']['tt'], 'gui')     # trang ghi "Đã gửi lên công ty"
        self.assertEqual(len(self.phieu()), 1)
        self.assertEqual(self.an.lenh('de-xuat', 'toi/bao-gia-rieng')['msg'], lkn.CAU['dang-gui'])   # bấm lại: vẫn một phiếu
        self.assertEqual(len(self.phieu()), 1)
        self.assertEqual(self.an.them('Thần số học', CHAN)['dx'], None)            # bị chặn: không tự gửi đề xuất
        self.assertEqual(self.an.lenh('xin-xem', 'toi/than-so-hoc')['msg'], lkn.CAU['dang-gui'])
        self.tick()
        self.tick()                                                                 # chạy lại: không làm đôi
        cho = dx.cho_duyet(dx.doc_hang(os.path.join(self.nk, dx.HANG)))
        self.assertEqual(sorted(x['loai'] for x in cho), ['ky-nang-moi', 'xem-ky-nang'])
        self.an.dong_bo()
        toi = {m['ten']: m for m in self.an.trang_thai()['dang'] if m['nguon'] == 'toi'}
        self.assertEqual(toi['Báo giá riêng']['dx']['tt'], 'cho')
        self.assertEqual(toi['Thần số học']['xem']['tt'], 'cho')
        self.assertEqual(self.phieu(), [])
        de = [x for x in cho if x['loai'] == 'ky-nang-moi'][0]
        self.assertEqual(self.an.so['toi']['bao-gia-rieng']['de_xuat'], de['ma'])
        # người điều hành duyệt: kết quả về bàn qua kn-ds.json, kỹ năng mới tới bàn qua kn-muc
        kn = mc.ky_nang_tt.KY_NANG
        self.assertIn('msg', kn.lam('duyet', kn.kiem({}, time.time()), de['ma']))
        self.tick()
        self.an.dong_bo()
        self.assertEqual(self.an.so['toi']['bao-gia-rieng']['dx']['tt'], 'duyet')
        self.assertIn('ky-nang/cong-ty/bao-gia-rieng', self.an.so['muc'])

    def test_may_chu_tu_choi_thi_bao_loi_cho_gui_lai(self):
        with mock.patch.object(dx, 'KN_MOI_BAN', 0):
            self.an.them('Báo giá riêng', SACH)
            self.tick()
        self.an.dong_bo()
        d = self.an.trang_thai()['dang'][-1]['dx']
        self.assertEqual(d['tt'], 'loi')
        self.assertIn('chờ duyệt', d['ly_do'])
        self.assertEqual(self.an.lenh('de-xuat', 'toi/bao-gia-rieng')['msg'], lkn.CAU['dang-gui'])     # gửi lại được

    def test_phan_hoi_va_ho_so_qua_hop_thu(self):
        self.assertEqual(self.an.phan_hoi('Soạn báo giá', 'Thiếu đơn giá vận chuyển.')['ok'], True)
        r = self.an.ho_so({'viec': 'Làm báo giá'})
        self.assertTrue(r['ok'])
        self.tick()
        self.assertEqual(len(dx.doc_phan_hoi(os.path.join(self.nk, dx.PHAN_HOI))), 1)
        self.assertEqual(dx._doc(os.path.join(self.nk, dx.HO_SO), {'ban': {}})['ban']['An']['ho_so']['viec'], 'Làm báo giá')
        self.an.dong_bo()
        self.assertEqual(self.phieu(), [])

    def test_phieu_hop_thu_co_su_kien_tram_nhu_mang_noi_bo(self):
        self.tick()
        self.an.dong_bo()
        self.an.phan_hoi('Soạn báo giá', 'Thiếu đơn giá vận chuyển.')
        self.an.them('Báo giá riêng', SACH)
        with mock.patch.object(mc.su_kien_tram, 'phat') as phat:
            self.tick()
        sk = mc.kenh_ban.SU_KIEN_TIN
        self.assertEqual(sorted(c.args for c in phat.call_args_list),
                         sorted((sk[x][0], 'An') + sk[x][1:] for x in ('phan_hoi', 'ky_nang_de_xuat')))   # phiếu ky_nang_ds không báo gì

    def test_phieu_hong_qua_han_va_ban_khac(self):
        os.makedirs(self.hop('kn-hoi'))
        cu = int(time.time()) - 3 * 86400
        for ten, nd in (('0000000000001-a.json', '{hỏng'), ('0000000000002-b.json', json.dumps({'v': 1, 'loai': 'ky_nang_lay', 'd': {}, 'luc': int(time.time())})),
                        ('0000000000003-c.json', json.dumps({'v': 1, 'loai': 'phan_hoi', 'd': {'cau_sua': 'Câu sửa đủ dài.'}, 'luc': cu}))):
            with open(self.hop('kn-hoi', ten), 'w', encoding='utf-8') as f:
                f.write(nd)
        self.tick()
        with open(self.hop('kn-ds.json'), encoding='utf-8') as f:
            tra = json.load(f)['tra']
        self.assertEqual(sorted(tra), ['0000000000001-a', '0000000000002-b', '0000000000003-c'])
        self.assertTrue(all('error' in v for v in tra.values()))
        self.assertEqual(dx.doc_phan_hoi(os.path.join(self.nk, dx.PHAN_HOI)), [])
        self.assertFalse(os.path.exists(os.path.join(self.kho, 'Nhan-vien', 'Binh', hop_thu.TEN, 'kn-hoi')))
        with open(os.path.join(self.kho, 'Nhan-vien', 'Binh', hop_thu.TEN, 'kn-ds.json'), encoding='utf-8') as f:
            self.assertEqual(json.load(f)['tra'], {})                              # trả lời phiếu của An không sang bàn Binh

    def test_mang_noi_bo_noi_duoc_thi_dung_mang(self):
        an = lkn.LuatKyNang(self.nha('An'), goc=os.path.join(self.tmp, 'An-2'), kenh=lambda loai, d: mc.ky_nang_tt.kenh('An', loai, json.loads(json.dumps(d))))
        self.assertTrue(an.dong_bo())
        self.assertEqual(an.trang_thai()['duong']['kenh'], 'lan')
        self.assertEqual(an.them('Báo giá riêng', SACH)['dx']['tt'], 'cho')        # đi mạng: công ty nhận ngay
        self.assertIn('mã', an.lenh('de-xuat', 'toi/bao-gia-rieng')['msg'])         # bấm lại: máy chủ trả đúng mã cũ, không thêm mục
        self.assertEqual(len(dx.cho_duyet(dx.doc_hang(os.path.join(self.nk, dx.HANG)))), 1)
        self.assertFalse(os.path.exists(self.hop('kn-hoi')))

    def test_bang_duong_kenh_khop(self):
        import kenh
        from thienkhu import mien
        self.assertIn('kn-hoi', kenh.HOP_B)
        self.assertTrue({'kn-ds.json', 'kn-muc'} <= set(kenh.HOP_H))
        self.assertEqual((kenh.HOP_H, kenh.HOP_B), (mien.KENH_HOP_H, mien.KENH_HOP_B))


class TrangPhanHoi(unittest.TestCase):
    def doc(self, *p):
        with open(os.path.join(GOC, 'van-phong', 'src', 'ban-viec', *p), encoding='utf-8') as f:
            return f.read()

    def test_tha_khong_bao_gio_im_lang(self):
        vo = self.doc('vo.js')
        i, j = vo.index('async function voThaFile'), vo.index("if(!ds.length||!bf)return")
        self.assertLess(vo.index("/^#\\/man\\/ky-nang/.test(location.hash)", i), j)     # màn Kỹ năng: báo trước khi xét ô Bỏ file
        m = self.doc('man', 'ky-nang.js')
        self.assertIn("goc.addEventListener('drop'", m)                                 # cả màn nhận thả, không chỉ ô nhỏ
        self.assertIn('Không thấy tệp nào trong đó.', m)
        self.assertIn('Chưa lấy được kỹ năng từ công ty. Bàn Việc đang thử lại.', m)
        self.assertIn('qua hộp thư', m)


class TenPhanMayChuKhongTrung(unittest.TestCase):
    """CI PR #345 (11/12): ky_nang_hop đặt kh_tick, kh_loop, kh_lock trùng tên của ke_hoach. Kiểm thử gán srv.kh_tick = ... (khung.dat thay tên ở
    MỌI phần đang giữ tên đó) rồi trả lại bản của ke_hoach cho cả hai: vòng kỹ năng qua hộp thư chạy nhầm vòng kế hoạch, bàn không nhận được gì.
    Hai phần máy chủ không được đặt cùng một tên công khai (trừ các tên đã trùng từ trước, xem CO_SAN)."""
    CO_SAN = {'KN_BAT', 'kenh', 'tai_lieu', 'tinh_trang'}

    def test_ten_cong_khai_khong_trung_giua_cac_phan(self):
        import ast
        ai = {}
        for p in mc.PHAN:
            if p == 'nen':
                continue
            with open(os.path.join(HERE, 'thienkhu', 'may_chu', p + '.py'), encoding='utf-8') as f:
                cay = ast.parse(f.read())
            for n in cay.body:
                ten = [n.name] if isinstance(n, (ast.FunctionDef, ast.ClassDef)) else \
                      [x.id for t in n.targets for x in ast.walk(t) if isinstance(x, ast.Name)] if isinstance(n, ast.Assign) else []
                for t in ten:
                    if not t.startswith('_'):
                        ai.setdefault(t, set()).add(p)
        trung = {t: sorted(v) for t, v in ai.items() if len(v) > 1 and t not in self.CO_SAN}
        self.assertEqual(trung, {}, 'tên công khai trùng giữa các phần máy chủ: srv.<tên> = ... sẽ thay ở mọi phần. Đổi tên cho riêng một phần.')

    def test_thay_va_tra_kh_tick_cua_ke_hoach_khong_dung_vong_ky_nang(self):
        rieng = mc.ky_nang_hop.kn_hop_tick
        cu = srv.kh_tick
        srv.kh_tick = lambda: None
        srv.kh_tick = cu
        self.assertIs(mc.ky_nang_hop.kn_hop_tick, rieng)
        self.assertIs(mc.ke_hoach.kh_tick, cu)


if __name__ == '__main__':
    unittest.main()
