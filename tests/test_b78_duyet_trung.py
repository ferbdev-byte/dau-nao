# -*- coding: utf-8 -*-
"""B78 phần 1, luật chủ chốt 11/12: kỹ năng bàn người duyệt (nguoi_duyet) đẩy lên thì máy chủ tự duyệt và phát cho mọi bàn; bàn khác chờ sếp duyệt;
mục quét chặn không tự duyệt. Mọi nguồn (bàn đề xuất, sếp tự duyệt, nạp bộ trên trang điều hành): trùng hết hay giống quá ngưỡng một kỹ năng
đang có thì không nhận; cùng tên khác nội dung vẫn là bản cập nhật. Người điều hành có lệnh nạp ép."""
from unittest import mock

from khung import *  # noqa: F401,F403
from thienkhu import de_xuat as dx, kho_ky_nang as kkn
from test_b63_ky_nang import CHAN
import luat_ky_nang as lkn
import test_b78_hop_thu_ky_nang as b78

mat_mang = b78.mat_mang


class _NenB78Duyet(unittest.TestCase):
    """Kho thử, thư viện ba mục và bàn An mất mạng nội bộ như bài B78 hộp thư; không chạy lại các bài của lớp đó."""
    setUp, nha, hop, tick = b78.QuaHopThu.setUp, b78.QuaHopThu.nha, b78.QuaHopThu.hop, b78.QuaHopThu.tick

LOI = ('Mở tệp đơn hàng trong thư mục Đơn hàng. Đối chiếu từng dòng với bảng giá mới nhất của công ty, ghi số lượng, đơn giá, thành tiền. '
       'Dòng nào lệch giá quá năm phần trăm thì đánh dấu để người phụ trách xem lại. Cuối cùng lưu bản đối chiếu cạnh tệp gốc, tên có ngày.')


def ky(ten, than, mo_ta='Mô tả.'):
    return {'SKILL.md': '---\nname: %s\ndescription: %s\n---\n\n%s\n' % (ten, mo_ta, than)}


class DuyetVaTrung(_NenB78Duyet):
    def setUp(self):
        super().setUp()
        p = mock.patch.object(mc.duyet, 'dv_quyen', return_value={'an'})       # An là bàn người duyệt, Binh là bàn nhân viên
        p.start()
        self.addCleanup(p.stop)

    def gui(self, ban, ten, tep):
        return mc.ky_nang_tt.kenh(ban, 'ky_nang_de_xuat', {'ten': ten, 'tang': 'cong-ty', 'tep': tep})

    def hang(self):
        return dx.doc_hang(os.path.join(self.nk, dx.HANG))

    def test_sep_day_thi_luu_vao_thu_vien(self):
        # mô hình chủ chốt 11:35 (B78 phần 2): sếp đẩy lên là lưu thư viện công ty, không phát bắt buộc cho mọi bàn
        r = self.gui('An', 'doi-chieu', ky('doi-chieu', LOI))
        self.assertEqual(r.get('tt'), 'duyet', r)
        self.assertIn('Đã lưu lên công ty', r['msg'])
        self.assertEqual(kkn.tinh_trang(self.kn)['ky-nang/thu-vien/doi-chieu']['tinh'], 'dung')
        self.assertNotIn('ky-nang/cong-ty/doi-chieu', kkn.tinh_trang(self.kn))
        self.assertEqual(dx.cho_duyet(self.hang()), [])
        r2 = self.gui('An', 'doi-chieu', ky('doi-chieu', LOI))           # gửi lại đúng bản (phiếu tới hai lần): vẫn là đã phát, không lỗi
        self.assertEqual((r2.get('tt'), r2.get('ma')), ('duyet', r['ma']))

    def test_sep_de_xuat_tang_vai_van_vao_thu_vien(self):
        r = mc.ky_nang_tt.kenh('An', 'ky_nang_de_xuat', {'ten': 'doi-chieu', 'tang': 'vai-tro', 'vai': 'ke-toan', 'tep': ky('doi-chieu', LOI)})
        if 'error' in r:          # vai chưa có trong kho thì bàn không gửi được tầng đó; đi tầng Công ty như bàn gửi thường
            r = self.gui('An', 'doi-chieu', ky('doi-chieu', LOI))
        self.assertEqual(r.get('tt'), 'duyet', r)
        self.assertIn('ky-nang/thu-vien/doi-chieu', kkn.tinh_trang(self.kn))

    def test_sep_day_muc_bi_chan_thi_cho_duyet(self):
        r = self.gui('An', 'xoa-het', CHAN)
        self.assertEqual(r.get('tt'), 'chan', r)
        self.assertTrue(r['msg'].startswith('Bị chặn: '))
        self.assertNotIn('ky-nang/cong-ty/xoa-het', kkn.tinh_trang(self.kn))
        self.assertEqual([x['khoa'] for x in dx.cho_duyet(self.hang())], ['ky-nang/cong-ty/xoa-het'])

    def test_nhan_vien_day_thi_cho_sep(self):
        r = self.gui('Binh', 'doi-chieu', ky('doi-chieu', LOI))
        self.assertEqual(r.get('tt'), 'cho', r)
        self.assertIn('Chờ sếp duyệt', r['msg'])
        self.assertNotIn('ky-nang/cong-ty/doi-chieu', kkn.tinh_trang(self.kn))

    def test_trung_het_thi_khong_nhan(self):
        kkn.phat_hanh(self.kn, 'ky-nang/cong-ty/doi-chieu', ky('doi-chieu', LOI), os.path.join(self.tmp, 'Cho-xoa'))
        for ban in ('An', 'Binh'):          # khác tên, khác mô tả, thêm khoảng trắng: vẫn là cùng nội dung
            r = self.gui(ban, 'ban-sao', ky('ban-sao', LOI.replace('. ', '.  \n'), 'Mô tả khác hẳn.'))
            self.assertEqual(r.get('error'), 'Trùng với kỹ năng doi-chieu đã có.', (ban, r))
        r = self.gui('Binh', 'doi-chieu', ky('doi-chieu', LOI))            # cùng tên cùng nội dung bản đang phát: cũng trùng
        self.assertEqual(r.get('error'), 'Trùng với kỹ năng doi-chieu đã có.')
        self.assertEqual(dx.cho_duyet(self.hang()), [])

    def test_trung_voi_muc_dang_cho_duyet(self):
        self.assertEqual(self.gui('Binh', 'doi-chieu', ky('doi-chieu', LOI)).get('tt'), 'cho')
        r = self.gui('An', 'ten-khac', ky('ten-khac', LOI))
        self.assertEqual(r.get('error'), 'Trùng với kỹ năng doi-chieu đã có.')

    def test_giong_90_phan_tram_khac_ten_thi_khong_nhan(self):
        kkn.phat_hanh(self.kn, 'ky-nang/cong-ty/doi-chieu', ky('doi-chieu', LOI), os.path.join(self.tmp, 'Cho-xoa'))
        gan = LOI.replace('Cuối cùng lưu', 'Sau đó lưu')                    # đổi hai chữ ở câu cuối
        g = kkn.giong(ky('a', LOI), ky('b', gan))
        self.assertTrue(0.85 <= g < 1, g)
        r = self.gui('Binh', 'doi-chieu-2', ky('doi-chieu-2', gan))
        self.assertRegex(r.get('error', ''), r'^Giống \d+% với kỹ năng doi-chieu\.$')
        with mock.patch.object(mc.ky_nang_tt, '_nguong', return_value=1.0):    # khoá cấu hình kn_giong_nguong
            self.assertEqual(self.gui('Binh', 'doi-chieu-2', ky('doi-chieu-2', gan)).get('tt'), 'cho')

    def test_cung_ten_noi_dung_moi_la_cap_nhat(self):
        kkn.phat_hanh(self.kn, 'ky-nang/cong-ty/doi-chieu', ky('doi-chieu', LOI), os.path.join(self.tmp, 'Cho-xoa'))
        moi = ky('doi-chieu', LOI.replace('Cuối cùng lưu', 'Sau đó lưu'))      # giống bản cũ của chính nó: vẫn nhận, là bản cập nhật
        r = self.gui('Binh', 'doi-chieu', moi)
        self.assertEqual(r.get('tt'), 'cho', r)
        self.assertIn('cập nhật', dx.cho_duyet(self.hang())[0]['tieu_de'])
        r = self.gui('An', 'doi-chieu', ky('doi-chieu', LOI + ' Thêm một câu.'))
        self.assertEqual(r.get('tt'), 'duyet', r)                     # sếp đẩy: vào thư viện, bản Công ty giữ nguyên
        self.assertEqual(kkn.doc_so(self.kn)['ky-nang/cong-ty/doi-chieu']['phien_ban'], 1)
        r = self.gui('An', 'doi-chieu', ky('doi-chieu', LOI + ' Thêm hai câu nữa.'))
        self.assertEqual(r.get('tt'), 'duyet', r)
        self.assertEqual(kkn.doc_so(self.kn)['ky-nang/thu-vien/doi-chieu']['phien_ban'], 2)

    def test_nap_bo_loc_trung_giong_ca_trong_cung_bo_va_nap_ep(self):
        kkn.phat_hanh(self.kn, 'ky-nang/cong-ty/doi-chieu', ky('doi-chieu', LOI), os.path.join(self.tmp, 'Cho-xoa'))
        kn = mc.ky_nang_tt.KY_NANG
        f = lambda k, tep: [{'path': 'bo/ky-nang/cong-ty/%s/SKILL.md' % k, 'text': tep['SKILL.md']}]   # noqa: E731
        files = (f('ban-sao', ky('ban-sao', LOI)) + f('thu-moi', ky('thu-moi', 'Viết thư mời khách đến xem bãi phế liệu, ghi giờ và người đón.'))
                 + f('thu-moi-2', ky('thu-moi-2', 'Viết thư mời khách đến xem bãi phế liệu, ghi giờ và người đón.')))
        r = kn.lam('nap_bo', {}, files)
        self.assertIn('Đã đưa 1 mục', r.get('msg', ''), r)
        self.assertIn('trùng hay giống', r['msg'])
        self.assertEqual([x['khoa'] for x in dx.cho_duyet(self.hang())], ['ky-nang/cong-ty/thu-moi'])
        r = kn.lam('nap_bo_ep', {}, f('ban-sao', ky('ban-sao', LOI)))
        self.assertIn('Đã đưa 1 mục', r.get('msg', ''), r)
        self.assertIn('nap_bo_ep', [x[0] for x in kn.lenh({})])

    def test_ky_nang_khac_nhau_that_duoi_nguong(self):
        cac = [ky('a', LOI), ky('b', 'Viết thư mời khách đến xem bãi phế liệu, ghi giờ và người đón.'),
               ky('c', 'Đặt tên giấy tờ theo mẫu: mã loại, tên khách, ngày. ' + LOI[:60]),
               ky('d', 'Cân xe vào và xe ra, lấy hiệu hai lần cân làm khối lượng hàng. Ghi biển số, giờ, người cân.')]
        for i in range(len(cac)):
            for j in range(i + 1, len(cac)):
                self.assertLess(kkn.giong(cac[i], cac[j]), 0.85, (i, j))


class BanThayKetQua(_NenB78Duyet):
    """Bàn gửi nhận trạng thái thật qua hộp thư: đã phát (sếp), chờ sếp duyệt (người khác), bị chặn hay không nhận vì trùng."""

    def setUp(self):
        super().setUp()
        p = mock.patch.object(mc.duyet, 'dv_quyen', return_value={'an'})
        p.start()
        self.addCleanup(p.stop)

    def test_sep_qua_hop_thu_thay_da_phat(self):
        r = self.an.them('doi-chieu', ky('doi-chieu', LOI))
        self.assertEqual(r['dx']['tt'], 'gui', r)
        self.tick()
        self.an.dong_bo()
        x = next(x for x in self.an.trang_thai()['dang'] if x['nguon'] == 'toi' and x['ten'] == 'doi-chieu')
        self.assertEqual(x['dx']['tt'], 'duyet', x)

    def test_nhan_vien_qua_hop_thu_thay_cho_sep_hay_ly_do_khong_nhan(self):
        binh = lkn.LuatKyNang(self.nha('Binh'), goc=os.path.join(self.tmp, 'Binh-cong-ty'), kenh=mat_mang)
        binh.them('doi-chieu', ky('doi-chieu', LOI))
        binh.them('ban-sao', ky('ban-sao', LOI))
        self.tick()
        binh.dong_bo()
        dx_ = {x['ten']: x['dx'] for x in binh.trang_thai()['dang'] if x['nguon'] == 'toi'}
        self.assertEqual(dx_['doi-chieu']['tt'], 'cho')
        # chủ 11:35: trùng không phải lỗi; Bàn Việc ghi tt trung kèm mục đã có
        self.assertEqual((dx_['ban-sao']['tt'], dx_['ban-sao']['ly_do'], dx_['ban-sao']['trung']['ten']), ('trung', 'Trùng với kỹ năng doi-chieu đã có.', 'doi-chieu'))


if __name__ == '__main__':
    unittest.main()
