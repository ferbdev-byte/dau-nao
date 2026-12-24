# -*- coding: utf-8 -*-
"""B77: máy chủ tự gán kỹ năng theo vai cho từng bàn từ sơ đồ người, và tự dạy bàn mới.

Vai của một bàn = vai người điều hành gõ tay (vai-ban.json, luôn thắng) hợp với vai tự động: bàn của người nào trong sơ đồ người thì nhận
vai trùng mã các loại việc người đó làm được; người quyền cao nhất nhận mọi vai đang có kỹ năng. Người điều hành loại một vai tự động khỏi
một bàn bằng "-vai"; khoá cấu hình ky_nang_tu_gan "0" tắt hẳn. Tính lại ở mỗi lượt bàn hỏi, không ai phải bấm. Bàn cũ nhận như trước."""
from khung import *  # noqa: F401,F403
from unittest import mock

import luat_ky_nang as lkn
import tram
from thienkhu import de_xuat as dx, giao_nguoi as gn, kho_ky_nang as kkn
from test_b46_ky_nang_host import _NenB46, T
from test_b76_ky_nang import _NenB76, muc

SRC = os.path.join(HERE, 'src')
VAI = {'hop-dong', 'giay-to', 'ke-toan'}                  # các vai đang có kỹ năng trong thư viện


def so_do(**ban):
    """Sơ đồ nhỏ: Sếp (quyền cao nhất), NhanvienD (hợp đồng, giấy tờ, và một loại chưa có kỹ năng), NhanvienE (giấy tờ, kế toán). ban: {người: [bàn]}."""
    return gn.doc_so_do({'v': 1, 'nguoi': [{'ten': 'Sếp', 'ban': ban.get('sep', ['Sep']), 'quyen': 'cao-nhat'}, {'ten': 'NhanvienD', 'ban': ban.get('lan', ['NhanvienD'])},
                                             {'ten': 'NhanvienE', 'ban': ban.get('minh', ['NhanvienE'])}],
                         'loai_viec': [{'ma': 'hop-dong', 'ten': 'Hợp đồng', 'nguoi': ['NhanvienD']}, {'ma': 'giay-to', 'ten': 'Giấy tờ', 'nguoi': ['NhanvienD', 'NhanvienE']},
                                       {'ma': 'ke-toan', 'ten': 'Kế toán', 'nguoi': ['NhanvienE']}, {'ma': 'so-sach', 'ten': 'Sổ sách', 'nguoi': ['NhanvienD']}]})


class QuyTacB77(unittest.TestCase):
    def test_nguoi_thuong_nhan_vai_trung_ma_loai_viec_minh_lam(self):
        self.assertEqual(gn.vai_theo_viec(so_do(), 'NhanvienD', {}, VAI), ('NhanvienD', {'hop-dong': 'loại việc Hợp đồng', 'giay-to': 'loại việc Giấy tờ'}))
        self.assertEqual(gn.vai_theo_viec(so_do(), 'NhanvienE', {}, VAI)[1], {'giay-to': 'loại việc Giấy tờ', 'ke-toan': 'loại việc Kế toán'})
        self.assertEqual(gn.vai_theo_viec(so_do(), 'NhanvienD', {}, {'ke-toan'}), ('NhanvienD', {}))          # loại việc chưa có kỹ năng nào thì bỏ qua

    def test_nguoi_cao_nhat_nhan_moi_vai_dang_co_ky_nang(self):
        self.assertEqual(gn.vai_theo_viec(so_do(), 'Sep', {}, VAI), ('Sếp', {v: 'quyền cao nhất' for v in VAI}))

    def test_ban_phu_cung_nguoi_theo_ban_chinh(self):
        sd = so_do(sep=['NhanvienA'])
        self.assertEqual(gn.vai_theo_viec(sd, 'Admin', {}, VAI), ('', {}))
        self.assertEqual(gn.vai_theo_viec(sd, 'Admin', {'Admin': 'NhanvienA'}, VAI), gn.vai_theo_viec(sd, 'NhanvienA', {}, VAI))
        self.assertEqual(sorted(gn.vai_theo_viec(sd, 'Admin', {'Admin': 'NhanvienA'}, VAI)[1]), sorted(VAI))

    def test_ban_chua_thuoc_nguoi_nao(self):
        self.assertEqual(gn.vai_theo_viec(so_do(), 'Khach', {}, VAI), ('', {}))
        self.assertEqual(gn.vai_theo_viec(gn.doc_so_do(None), 'NhanvienD', {}, VAI), ('', {}))


class PhongB77(_NenB46):
    """Phòng Kỹ Năng với sơ đồ người tiêm vào: hợp vai, bảng trên thẻ, điều cần để ý, dòng nhật ký khi vai tự động đổi."""
    def setUp(self):
        super().setUp()
        self.sd, self.cn, self.bat = so_do(), {}, True
        for v in sorted(VAI):
            kkn.phat_hanh(self.goc, 'ky-nang/vai-tro/%s/lam-%s' % (v, v), {'SKILL.md': muc('lam-' + v)}, self.cx, T)
        kkn.phat_hanh(self.goc, 'ky-nang/cong-ty/chung', {'SKILL.md': muc('chung')}, self.cx, T)
        kkn.phat_hanh(self.goc, 'quy-tac/cong-ty/luat', {'SKILL.md': muc('luat')}, self.cx, T)

    def ph(self, ban=('Sep', 'NhanvienD', 'NhanvienE', 'Khach')):
        return self.phong(ban_ds=lambda: list(ban), vai_tu=lambda b, co: gn.vai_theo_viec(self.sd, b, self.cn, co) if self.bat else None)

    def vai(self, ph, ban):
        return ph.vai_cua(ban, kkn.tinh_trang(self.goc))['vai']

    def test_hop_vai_go_tay_va_tu_dong_go_tay_luon_thang(self):
        ph = self.ph()
        self.assertEqual(self.vai(ph, 'NhanvienD'), ['giay-to', 'hop-dong'])
        self.assertIn('msg', ph.lam('gan_vai', {}, 'NhanvienD: ke-toan'))                            # gõ tay thêm vai sơ đồ không cho
        self.assertEqual(self.vai(ph, 'NhanvienD'), ['ke-toan', 'giay-to', 'hop-dong'])
        self.sd = so_do(lan=[])                                                                # NhanvienD rời sơ đồ: vai gõ tay vẫn còn
        self.assertEqual(self.vai(ph, 'NhanvienD'), ['ke-toan'])
        self.assertEqual(self.vai(ph, 'Khach'), [])
        self.assertEqual(self.vai(self.phong(), 'NhanvienD'), ['ke-toan'])                           # phòng không được tiêm sơ đồ: chỉ có vai gõ tay

    def test_loai_mot_vai_tu_dong_khoi_mot_ban(self):
        ph = self.ph()
        r = ph.lam('gan_vai', {}, 'NhanvienD: -hop-dong, ke-toan')
        self.assertEqual(r['msg'], 'Bàn NhanvienD giữ vai: ke-toan. Bàn NhanvienD thôi nhận vai tự động: hop-dong.')
        self.assertEqual((kkn.doc_vai_ban(self.goc), kkn.doc_vai_tay(self.goc)[1]), ({'NhanvienD': ['ke-toan']}, {'NhanvienD': ['hop-dong']}))
        self.assertEqual(self.vai(ph, 'NhanvienD'), ['ke-toan', 'giay-to'])
        self.assertEqual(self.vai(ph, 'NhanvienE'), ['giay-to', 'ke-toan'])                         # chỉ loại ở bàn đó
        self.assertEqual(kkn.vai_co(self.goc), VAI)                                            # "-vai" không thành một vai mới
        self.assertIn('error', ph.lam('gan_vai', {}, 'NhanvienD: --x'))
        self.assertIn('error', ph.lam('gan_vai', {}, 'NhanvienD: -'))
        ph.lam('gan_vai', {}, 'NhanvienD:')                                                          # bỏ hết phần gõ tay: về lại tự động
        self.assertEqual((kkn.doc_vai_tay(self.goc), self.vai(ph, 'NhanvienD')), (({}, {}), ['giay-to', 'hop-dong']))
        cau = [x[2] for x in ph.lenh({}) if x[0] == 'gan_vai'][0]
        self.assertIn('-kho', cau)
        self.assertLessEqual(len(cau), 160)                                                    # mo_ta cắt câu dẫn ở 160 ký tự

    def test_tat_bang_cau_hinh_chi_con_vai_go_tay(self):
        ph = self.ph()
        ph.lam('gan_vai', {}, 'NhanvienE: hop-dong')
        self.bat = False
        self.assertEqual((self.vai(ph, 'NhanvienD'), self.vai(ph, 'Sep'), self.vai(ph, 'NhanvienE')), ([], [], ['hop-dong']))
        tt = ph.kiem(None, T)
        self.assertEqual(ph.can_de_y(tt, T), [])                                               # đã tắt thì không nhắc bàn chưa có người
        self.assertIn('Đã tắt tự gán', phong.mo_ta(ph, tt, T)['bang']['dong'][1][2])

    def test_bang_ban_nao_giu_vai_nao(self):
        ph = self.ph()
        ph.lam('gan_vai', {}, 'NhanvienD: -hop-dong, ke-toan')
        with open(os.path.join(self.nk, dx.HO_SO), 'w', encoding='utf-8') as f:                # bàn NhanvienD đã báo đang giữ 2 trong 3 kỹ năng được nhận
            json.dump({'v': 1, 'ban': {'NhanvienD': {'dang_dung': {'ky-nang/cong-ty/chung': 1, 'ky-nang/vai-tro/giay-to/lam-giay-to': 1, 'quy-tac/cong-ty/luat': 1,
                                                             'ky-nang/vai-tro/hop-dong/lam-hop-dong': 1}, 'dung_luc': T - 300}}}, f)
        tt = ph.kiem(None, T)
        json.dumps(tt)                                                                         # trạng thái lên trang phải là JSON
        b = phong.mo_ta(ph, tt, T)['bang']
        self.assertEqual((b['ten'], b['cot']), ('Bàn nào giữ vai nào', ['Bàn', 'Người', 'Vai tự động', 'Vai gán tay', 'Kỹ năng', 'Đã nhận']))
        d = {r[0]: r[1:] for r in b['dong']}
        self.assertEqual(d['Sep'], ['Sếp', 'giay-to (quyền cao nhất)\nhop-dong (quyền cao nhất)\nke-toan (quyền cao nhất)', '', '4', 'Chưa hỏi lần nào'])
        self.assertEqual(d['NhanvienD'], ['NhanvienD', 'giay-to (loại việc Giấy tờ)\nĐã loại: hop-dong', 'ke-toan', '3', '2/3, 5 phút trước'])
        self.assertEqual(d['Khach'], ['', 'Chưa có trong sơ đồ người', '', '1', 'Chưa hỏi lần nào'])

    def test_ban_chua_thuoc_nguoi_len_can_de_y(self):
        ph = self.ph()
        ph.lam('gan_vai', {}, 'NhanvienE: hop-dong')
        self.sd = so_do(minh=[])                                                               # NhanvienE không còn trong sơ đồ nhưng có vai gõ tay: không nhắc
        w = ph.can_de_y(ph.kiem(None, T), T)
        self.assertEqual([(x['ma'], x['text']) for x in w],
                         [('chua-nguoi-Khach', 'Bàn Khach chưa gán vào người nào trong sơ đồ người, nên chưa có kỹ năng theo việc')])
        self.assertIn('"Sửa người"', w[0]['goi_y'])

    def test_nhat_ky_chi_khi_vai_tu_dong_doi(self):
        ph = self.ph()
        tt = ph.kiem(None, T)
        sk = ph.su_kien(None, tt, T)
        self.assertIn('Vai tự động của bàn NhanvienD đổi: trước chưa có, nay là giay-to, hop-dong', sk)
        self.assertEqual(len(sk), 3)                                                           # Sep, NhanvienD, NhanvienE; bàn Khach không có gì để ghi
        tt2 = ph.kiem(tt, T + 300)
        self.assertEqual(ph.su_kien(tt, tt2, T + 300), [])                                     # không đổi thì không ghi
        ph2 = self.ph()                                                                        # máy chủ khởi động lại: sổ còn nhớ, không ghi lại
        self.assertEqual(ph2.su_kien(None, ph2.kiem(None, T + 600), T + 600), [])
        self.sd = so_do(lan=[], minh=['NhanvienE', 'NhanvienD'])                                          # đổi sơ đồ: bàn NhanvienD sang người NhanvienE
        tt3 = ph2.kiem(None, T + 900)
        self.assertEqual(ph2.su_kien(None, tt3, T + 900), ['Vai tự động của bàn NhanvienD đổi: trước là giay-to, hop-dong, nay là giay-to, ke-toan'])
        ph3 = self.ph(ban=('Sep', 'NhanvienE'))                                                     # danh sách bàn tạm thiếu NhanvienD (máy chủ vừa lên): không coi là đổi
        self.assertEqual(ph3.su_kien(None, ph3.kiem(None, T + 1000), T + 1000), [])
        self.assertEqual(ph2.su_kien(None, ph2.kiem(None, T + 1100), T + 1100), [])
        self.sd = so_do(lan=[], minh=['NhanvienE'])
        self.assertEqual(ph2.su_kien(None, ph2.kiem(None, T + 1200), T + 1200), ['Vai tự động của bàn NhanvienD đổi: trước là giay-to, ke-toan, nay không còn vai nào'])


class KenhB77(_NenB76):
    """Đường thật: Bàn Việc hỏi máy chủ qua hàm kênh; sơ đồ người và danh sách bàn thay bằng bản thử."""
    def setUp(self):
        super().setUp()
        self.sd, self.cn, self.ds_ban = so_do(), {}, ['NhanvienD', 'NhanvienE']
        ds = lambda: list(self.ds_ban)      # noqa: E731
        for p in (mock.patch.object(mc.ky_nang_tt, 'ten_ban', side_effect=ds), mock.patch.object(mc.ky_nang_tt.KY_NANG, 'ban_ds', side_effect=ds),
                  mock.patch.object(mc.giao_nguoi, 'so_do', side_effect=lambda: self.sd), mock.patch.object(mc.ban, 'cung_nguoi', side_effect=lambda: dict(self.cn))):
            p.start()
            self.addCleanup(p.stop)
        for v in sorted(VAI):
            kkn.phat_hanh(self.kn, 'ky-nang/vai-tro/%s/lam-%s' % (v, v), {'SKILL.md': muc('lam-' + v)}, os.path.join(self.tmp, 'Cho-xoa'))
        kkn.phat_hanh(self.kn, 'ky-nang/cong-ty/chung', {'SKILL.md': muc('chung')}, os.path.join(self.tmp, 'Cho-xoa'))

    def giu(self, b):
        self.assertTrue(b.dong_bo())
        t = b.trang_thai()
        return sorted(d['ten'] for d in t['dang']), t['vai']

    def test_ban_moi_ghep_va_doi_so_do_tu_nhan_khong_ai_bam(self):
        lan = self.ban('NhanvienD')
        self.assertEqual(self.giu(lan), (['chung', 'lam-giay-to', 'lam-hop-dong'], ['giay-to', 'hop-dong']))
        self.ds_ban.append('Moi')                                                              # bàn mới ghép, chưa ai thêm vào sơ đồ: chỉ tầng Công ty
        moi = self.ban('Moi')
        self.assertEqual(self.giu(moi), (['chung'], []))
        self.sd = so_do(minh=['NhanvienE', 'Moi'])                                                  # người điều hành thêm bàn cho NhanvienE: lượt hỏi kế là có
        self.assertEqual(self.giu(moi), (['chung', 'lam-giay-to', 'lam-ke-toan'], ['giay-to', 'ke-toan']))
        self.sd['loai_viec'][0]['nguoi'] = []                                                  # NhanvienD thôi làm hợp đồng: kỹ năng đó rời bàn NhanvienD
        self.assertEqual(self.giu(lan), (['chung', 'lam-giay-to'], ['giay-to']))
        self.assertIsNone(mc.ky_nang_tt.kenh('NhanvienD', 'ky_nang_lay', {'khoa': 'ky-nang/vai-tro/hop-dong/lam-hop-dong'}).get('tep'))

    def test_cung_nguoi_admin_theo_nhanviena_va_nguoi_cao_nhat_nhan_het(self):
        self.sd, self.cn, self.ds_ban = so_do(sep=['NhanvienA']), {'Admin': 'NhanvienA'}, ['NhanvienA', 'Admin']
        het = (['chung', 'lam-giay-to', 'lam-hop-dong', 'lam-ke-toan'], ['giay-to', 'hop-dong', 'ke-toan'])
        self.assertEqual((self.giu(self.ban('NhanvienA')), self.giu(self.ban('Admin'))), (het, het))

    def test_tat_bang_cau_hinh_va_go_tay(self):
        self.assertIs(mc.ky_nang_tt.KN_TU_GAN, True)                                           # mặc định bật
        with mock.patch.object(mc.ky_nang_tt, 'KN_TU_GAN', False):
            self.assertEqual(self.giu(self.ban('NhanvienD')), (['chung'], []))
            self.assertIn('msg', self.host('gan_vai', 'NhanvienD: ke-toan'))
            self.assertEqual(self.giu(self.ban('NhanvienD')), (['chung', 'lam-ke-toan'], ['ke-toan']))
        self.assertIn('msg', self.host('gan_vai', 'NhanvienD: ke-toan, -giay-to'))
        self.assertEqual(self.giu(self.ban('NhanvienD')), (['chung', 'lam-hop-dong', 'lam-ke-toan'], ['ke-toan', 'hop-dong']))

    def test_ban_cu_hoi_kieu_cu_van_nhan_vai(self):
        """Bàn Việc từ bản 86 đã hiểu tầng vai-tro: tin kiểu cũ (không dang_dung) nhận cùng danh sách, cùng dạng trả lời như trước."""
        r = mc.ky_nang_tt.kenh('NhanvienD', 'ky_nang_ds', {})
        self.assertEqual((r['vai'], [x['khoa'] for x in r['ds']]),
                         (['giay-to', 'hop-dong'], ['ky-nang/cong-ty/chung', 'ky-nang/vai-tro/giay-to/lam-giay-to', 'ky-nang/vai-tro/hop-dong/lam-hop-dong']))
        self.assertTrue(all(isinstance(v, str) and lkn.TEN.match(v) for v in r['vai']))
        self.assertEqual(set(r['ds'][0]), {'khoa', 'phien_ban', 'sha', 'cung', 'duyet', 'luc', 'mo_ta'})
        x = mc.ky_nang_tt.kenh('NhanvienD', 'ky_nang_lay', {'khoa': r['ds'][2]['khoa']})
        self.assertEqual(kkn.bam(x['tep']), r['ds'][2]['sha'])

    def test_man_ky_nang_cua_ban_viec_ghi_vai_cong_ty_tu_chon(self):
        with open(os.path.join(SRC, 'ban-viec', 'man', 'ky-nang.js'), encoding='utf-8') as f:
            m = f.read()
        self.assertIn('Công ty tự chọn theo việc bạn làm: ', m)
        self.assertIn(tram.PHIEN_BAN, tram.THAY_DOI)
        self.assertGreaterEqual(tram.PHIEN_BAN, 130)


class TrangB77(unittest.TestCase):
    def test_the_phong_bay_duoc_nhieu_bang(self):
        b1, b2 = {'ten': 'Một', 'cot': ['a'], 'dong': [['1']]}, {'ten': 'Hai', 'cot': list('abcdef'), 'dong': [list('123456')]}

        class P(phong.Phong):
            ma, ten = 'thu', 'Thử'

            def __init__(self, bang):
                self.b = bang

            def the(self, tt, now):
                return {'bang': self.b}
        self.assertEqual(phong.mo_ta(P(b1), {}, T)['bang'], b1)                                 # một bảng: như cũ
        self.assertNotIn('bang_them', phong.mo_ta(P(b1), {}, T))
        m = phong.mo_ta(P([b1, None, {'cot': [], 'dong': []}, b2]), {}, T)
        self.assertEqual((m['bang'], m['bang_them']), (b1, [b2]))                               # bảng thứ hai có đủ sáu cột
        self.assertEqual(phong.mo_ta(P([None, b2]), {}, T)['bang'], b2)
        self.assertNotIn('bang', phong.mo_ta(P([None]), {}, T))
        with open(os.path.join(SRC, 'host-moi', 'man', 'phong-ban.js'), encoding='utf-8') as f:
            self.assertIn('bang_them', f.read())


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
class TrangHostB77(_NenB76):
    def test_trang_phong_ky_nang_hien_bang_ban_nao_giu_vai_nao(self):
        kn = mc.ky_nang_tt.KY_NANG
        kkn.phat_hanh(self.kn, 'ky-nang/vai-tro/hop-dong/lam-hop-dong', {'SKILL.md': muc('lam-hop-dong')}, os.path.join(self.tmp, 'Cho-xoa'))
        td = TrinhDuyet('thuong', '1366x768')
        self.addCleanup(td.dong)
        with mock.patch.object(mc.giao_nguoi, 'so_do', return_value=so_do(lan=['An'])), mock.patch.object(mc.ban, 'cung_nguoi', return_value={}):
            tt = kn.kiem({}, time.time())
        with mock.patch.dict(mc.phong.phong_tt, {kn.ma: tt}):
            td.den(BASE + '/host-moi#/man/phong-ban/' + kn.ma)
            het = time.time() + 40
            while not td.tinh("!!document.querySelector('#hm-man .pb-bang table')"):
                self.assertLess(time.time(), het, 'trang chưa hiện bảng của phòng')
                time.sleep(0.05)
            bang = json.loads(td.tinh("JSON.stringify([].map.call(document.querySelectorAll('#hm-man .pb-bang table tr'),function(r){return [].map.call(r.cells,function(c){return c.textContent})}))"))
        self.assertEqual(bang[0], ['Bàn', 'Người', 'Vai tự động', 'Vai gán tay', 'Kỹ năng', 'Đã nhận'])
        d = {r[0]: r[1:] for r in bang[1:]}
        self.assertEqual(d['An'], ['NhanvienD', 'hop-dong (loại việc Hợp đồng)', '', '1', 'Chưa hỏi lần nào'])
        self.assertEqual(d['Binh'][:2], ['', 'Chưa có trong sơ đồ người'])
        self.assertEqual(td.loi, [])


if __name__ == '__main__':
    unittest.main()
