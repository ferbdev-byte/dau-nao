# -*- coding: utf-8 -*-
"""B78 phần 2 (chủ 12:26): "muốn lấy skill phù hợp với công việc thì sao". Máy chủ tính sẵn cho từng bàn (không gọi AI, không dịch vụ ngoài)
các kỹ năng thư viện hợp việc của người ngồi bàn: khớp tên và mô tả kỹ năng với (a) loại việc của người đó trong sơ đồ người, (b) chữ các việc
người đó được giao hay đã giao trong 30 ngày, (c) các câu người đó tìm tài liệu (sổ học B72). Mỗi gợi ý kèm lý do ngắn. Bàn Việc bày nhóm
"Hợp với việc của bạn" đầu thẻ thư viện, bỏ được từng gợi ý (không gợi ý lại), và sau mỗi việc trợ lý làm thì nhắc một dòng khi thư viện có
kỹ năng hợp việc đó mà bàn chưa kéo về (không tự kéo)."""
import json
import time
from unittest import mock

from khung import *  # noqa: F401,F403
import luat_ky_nang as lkn
from thienkhu import goi_y_kn as gy
import test_b78_hop_thu_ky_nang as b78
from test_b78_nhieu_ky_nang import _NenB78Lo


def ky(ten, mo_ta):
    return {'SKILL.md': '---\nname: %s\ndescription: %s\n---\n\nLàm theo các bước của %s.\n' % (ten, mo_ta, ten)}


TV = [{'khoa': 'ky-nang/thu-vien/doi-chieu-cong-no', 'ten': 'doi-chieu-cong-no', 'mo_ta': 'Đối chiếu công nợ khách hàng cuối tháng.'},
      {'khoa': 'ky-nang/thu-vien/bao-gia', 'ten': 'bao-gia', 'mo_ta': 'Soạn báo giá phế liệu cho khách.'},
      {'khoa': 'ky-nang/thu-vien/phieu-can', 'ten': 'phieu-can', 'mo_ta': 'Đọc phiếu cân xe vào bãi.'},
      {'khoa': 'ky-nang/thu-vien/gsap-core', 'ten': 'gsap-core', 'mo_ta': 'Animation library for the web.'}]


def so_do(*nguoi, loai=()):
    return {'v': 1, 'hoc_tu_nhan': 0, 'loai_viec': list(loai),
            'nguoi': [{'ten': t, 'ban': [t], 'vai_tro': '', 'cap_tren': [], 'quyen': q, 'phu_trach': {}} for t, q in nguoi]}


def so_trong(tc):
    """Sổ học trống riêng cho bài: sổ chung của bộ kiểm có câu tìm của bài khác."""
    from thienkhu import hoc_tim, tai_lieu
    so = hoc_tim.So(os.path.join(tc.tmp, 'hoc-trong.db'))
    p = mock.patch.object(tai_lieu, 'HOC', so)
    p.start()
    tc.addCleanup(p.stop)
    return so


class GoiYThuan(unittest.TestCase):
    def test_vai_cong_no_thay_doi_chieu_cong_no_len_dau(self):
        r = gy.goi_y(TV, loai=[('Công nợ', ['công nợ', 'đối chiếu'])])
        self.assertEqual(r[0]['khoa'], 'ky-nang/thu-vien/doi-chieu-cong-no')
        self.assertEqual(r[0]['ly_do'], 'Vì bạn làm công nợ.')
        self.assertNotIn('ky-nang/thu-vien/gsap-core', [x['khoa'] for x in r])

    def test_khong_vai_van_co_goi_y_tu_viec_gan_day(self):
        viec = ['Soạn báo giá thép cho anh Tư', 'Gửi báo giá nhôm cho chị NhanvienD', 'Làm lại báo giá đồng', 'Dọn kho']
        r = gy.goi_y(TV, viec=viec)
        self.assertEqual((r[0]['khoa'], r[0]['ly_do']), ('ky-nang/thu-vien/bao-gia', 'Vì 3 việc gần đây nhắc báo giá.'))
        r = gy.goi_y(TV, tim=['phiếu cân xe tải', 'phiếu cân tháng 11'])
        self.assertEqual((r[0]['khoa'], r[0]['ly_do']), ('ky-nang/thu-vien/phieu-can', 'Vì bạn hay tìm “phiếu cân”.'))

    def test_bo_qua_muc_da_keo_va_cum_qua_chung(self):
        self.assertEqual(gy.goi_y(TV, viec=['báo giá'] * 3, bo={'ky-nang/thu-vien/bao-gia'}), [])
        tv = [{'khoa': 'ky-nang/thu-vien/k%d' % i, 'ten': 'k%d' % i, 'mo_ta': 'Việc cho khách hàng số %d.' % i} for i in range(20)]
        self.assertEqual(gy.goi_y(tv, viec=['Gọi khách hàng'] * 5), [])          # cụm có trong quá nhiều kỹ năng thì không tính


class GoiYMayChu(_NenB78Lo):
    """Máy chủ tính gợi ý cho bàn qua ky_nang_ds (cả qua hộp thư), chỉ từ việc và câu tìm của chính người đó."""

    def setUp(self):
        _NenB78Lo.setUp(self)
        self.sep('An')
        for x in TV:
            mc.ky_nang_tt.kenh('An', 'ky_nang_de_xuat', {'ten': x['ten'], 'tang': 'cong-ty', 'tep': ky(x['ten'], x['mo_ta'])})
        sd = so_do(('Binh', 'thuong'), ('Chi', 'thuong'), ('An', 'cao-nhat'),
                   loai=[{'ma': 'cong-no', 'ten': 'Công nợ', 'tu': ['công nợ', 'đối chiếu'], 'nguoi': ['Binh']}])
        p = mock.patch.object(mc.giao_nguoi, 'so_do', return_value=sd)
        p.start()
        self.addCleanup(p.stop)
        now = time.time()
        viec = {'gv-%d' % i: {'tu': 'An', 'den': 'Chi', 'noi_dung': t, 'luc': now - 3600 * i, 'tt': 'nhan'}
                for i, t in enumerate(['Soạn báo giá thép', 'Gửi báo giá nhôm', 'Làm lại báo giá đồng'])}
        viec['gv-cu'] = {'tu': 'An', 'den': 'Chi', 'noi_dung': 'Đọc phiếu cân', 'luc': now - 40 * 86400, 'tt': 'xong'}       # quá 30 ngày
        p2 = mock.patch.object(mc.giao_nguoi, '_doc', return_value={'v': 1, 'viec': viec, 'hoc': {}})
        p2.start()
        self.addCleanup(p2.stop)
        mc.ky_nang_tt._GOI_Y.clear()
        so_trong(self)
        p3 = mock.patch.object(mc.ky_nang_tt, 'ten_ban', return_value=['An', 'Binh', 'Chi'])
        p3.start()
        self.addCleanup(p3.stop)

    def ds(self, ban):
        return mc.ky_nang_tt.kenh(ban, 'ky_nang_ds', {})

    def test_ban_vai_cong_no(self):
        g = self.ds('Binh')['goi_y_tv']
        self.assertEqual((g[0]['khoa'], g[0]['ly_do']), ('ky-nang/thu-vien/doi-chieu-cong-no', 'Vì bạn làm công nợ.'))

    def test_ban_khong_vai_goi_y_tu_viec_duoc_giao(self):
        g = self.ds('Chi')['goi_y_tv']
        self.assertEqual((g[0]['khoa'], g[0]['ly_do']), ('ky-nang/thu-vien/bao-gia', 'Vì 3 việc gần đây nhắc báo giá.'))
        self.assertNotIn('ky-nang/thu-vien/phieu-can', [x['khoa'] for x in g])            # việc quá 30 ngày không tính

    def test_khong_lo_viec_cua_nguoi_khac(self):
        r = self.ds('Binh')
        self.assertNotIn('ky-nang/thu-vien/bao-gia', [x['khoa'] for x in r['goi_y_tv']])   # việc của Chi không gợi ý cho Binh
        self.assertNotIn('thép', json.dumps(r, ensure_ascii=False))

    def test_da_keo_thi_khong_goi_y(self):
        mc.ky_nang_tt.kenh('Binh', 'ky_nang_ds', {'keo': ['ky-nang/thu-vien/doi-chieu-cong-no']})
        self.assertNotIn('ky-nang/thu-vien/doi-chieu-cong-no', [x['khoa'] for x in self.ds('Binh')['goi_y_tv']])

    def test_cau_tim_cua_chinh_ban(self):
        so = so_trong(self)
        so.ghi('Binh', 'web', 'phiếu cân xe tải', 'tu', [])
        so.ghi('Binh', 'web', 'phiếu cân tháng 11', 'tu', [])
        so.ghi('Chi', 'web', 'gsap core', 'tu', [])
        g = {x['khoa']: x['ly_do'] for x in self.ds('Binh')['goi_y_tv']}
        self.assertEqual(g.get('ky-nang/thu-vien/phieu-can'), 'Vì bạn hay tìm “phiếu cân”.')
        self.assertNotIn('ky-nang/thu-vien/gsap-core', g)


class GoiYBanViec(_NenB78Lo):
    """Bàn Việc: nhóm gợi ý trong thẻ thư viện, bỏ gợi ý không hiện lại, và dòng nhắc sau một việc."""

    def setUp(self):
        _NenB78Lo.setUp(self)
        self.sep('An')
        for x in TV:
            mc.ky_nang_tt.kenh('An', 'ky_nang_de_xuat', {'ten': x['ten'], 'tang': 'cong-ty', 'tep': ky(x['ten'], x['mo_ta'])})
        sd = so_do(('Binh', 'thuong'), loai=[{'ma': 'cong-no', 'ten': 'Công nợ', 'tu': ['công nợ'], 'nguoi': ['Binh']}])
        p = mock.patch.object(mc.giao_nguoi, 'so_do', return_value=sd)
        p.start()
        self.addCleanup(p.stop)
        mc.ky_nang_tt._GOI_Y.clear()
        so_trong(self)
        self.binh = lkn.LuatKyNang(self.nha('Binh'), goc=os.path.join(self.tmp, 'Binh-cong-ty'), kenh=b78.mat_mang)
        self.binh.dong_bo()
        self.tick()
        self.binh.dong_bo()

    def kho_tv(self):
        return {x['ma']: x for x in self.binh.trang_thai()['kho']}

    def test_goi_y_va_bo_goi_y(self):
        k = self.kho_tv()
        self.assertEqual(k['ky-nang/thu-vien/doi-chieu-cong-no']['goi_y'], 'Vì bạn làm công nợ.')
        self.assertEqual(k['ky-nang/thu-vien/bao-gia']['goi_y'], '')
        self.assertTrue(self.binh.lenh('bo-goi-y', 'ky-nang/thu-vien/doi-chieu-cong-no')['ok'])
        self.assertEqual(self.kho_tv()['ky-nang/thu-vien/doi-chieu-cong-no']['goi_y'], '')
        self.tick()
        self.binh.dong_bo()
        self.assertEqual(self.kho_tv()['ky-nang/thu-vien/doi-chieu-cong-no']['goi_y'], '')        # không gợi ý lại

    def test_nhac_sau_mot_viec(self):
        self.assertEqual(self.binh.goi_y_viec('Soạn giúp tôi báo giá cho khách Hoà Phát'), [{'ma': 'ky-nang/thu-vien/bao-gia', 'ten': 'bao-gia'}])
        self.binh.lenh('keo', '', ds=['ky-nang/thu-vien/bao-gia'])
        self.assertEqual(self.binh.goi_y_viec('Soạn giúp tôi báo giá cho khách Hoà Phát'), [])     # đã kéo về thì không nhắc
        import tram
        self.assertEqual(tram.dong_goi_y([{'ma': 'ky-nang/thu-vien/bao-gia', 'ten': 'bao-gia'}]),
                         'Công ty có kỹ năng bao-gia hợp việc này. Muốn dùng thì vào màn Kỹ năng, thẻ Kho kỹ năng công ty, bấm Kéo về.')


if __name__ == '__main__':
    unittest.main()
