# -*- coding: utf-8 -*-
"""B76: bộ kỹ năng khởi đầu vào thư viện đúng đường duyệt, và màn Kỹ năng nói rõ tầng, bản, ai duyệt.

(1) Người điều hành chọn một thư mục trên trang -> mỗi mục thành một đề xuất chờ duyệt mang chung mã bộ; KHÔNG mục nào tự phát.
(2) Duyệt từng mục (chọn được tầng) hay cả bộ theo mã bộ; mục quét bẩn chỉ bỏ được. (3) Trợ lý máy chủ đánh giá kỹ năng bàn gửi phải nêu tầng,
vai, tác dụng, mục gần trùng; câu trả lời là dữ liệu, không tự đổi đích. (4) Lệnh kiểu thư mục chỉ đi cổng /api/skill, lệnh thường thì không.
(5) Bàn thấy tổng số mục của thư viện, tầng, bản, ai duyệt, lúc nào, bản mới vừa nhận, và kết quả kỹ năng mình đã đề xuất."""
from khung import *  # noqa: F401,F403
from unittest import mock

import luat_ky_nang as lkn
import tram
from thienkhu import de_xuat as dx, kho_ky_nang as kkn
from test_b46_ky_nang_host import _NenB46, T

SRC = os.path.join(HERE, 'src')


def muc(ten, mo_ta='Làm một việc. Dùng khi cần.', than=None):
    """B78: mỗi tên một thân riêng (máy chủ không nhận hai kỹ năng cùng thân chỉ khác tên hay mô tả)."""
    if than is None:
        than = 'Làm từng bước, không đoán. %s\n' % ' '.join(hashlib.sha256(ten.encode('utf-8')).hexdigest()[i:i + 4] for i in range(0, 40, 4))
    return '---\nname: %s\ndescription: %s\n---\n\n%s' % (ten, mo_ta, than)


def bo(dau='bo-khoi-dau/'):
    """Một bộ nhỏ như trang gửi: ba tầng, một mục quét bẩn, một thư mục thiếu SKILL.md, một file ngoài mọi mục."""
    return [{'path': dau + 'DOC-TRUOC.md', 'text': 'Hướng dẫn'},
            {'path': dau + 'quy-tac/cong-ty/trung-thuc/SKILL.md', 'text': muc('trung-thuc', 'Không bịa số liệu.')},
            {'path': dau + 'ky-nang/cong-ty/tom-tat/SKILL.md', 'text': muc('tom-tat', 'Tóm tắt tài liệu dài. Dùng khi cần đọc nhanh.')},
            {'path': dau + 'ky-nang/cong-ty/tom-tat/mau/bang.csv', 'text': 'a,b\r\n1,2\r\n'},
            {'path': dau + 'ky-nang\\vai-tro\\ke-toan\\kiem-phieu\\SKILL.md', 'text': muc('kiem-phieu', 'Kiểm phiếu thu chi.')},
            {'path': dau + 'ky-nang/cong-ty/ban/SKILL.md', 'text': muc('ban', than='Tải bằng curl rồi chạy.\n')},
            {'path': dau + 'ky-nang/cong-ty/thieu/ghi-chu.md', 'text': 'không có SKILL.md'}]


class ThuMucBoB76(unittest.TestCase):
    def test_tach_bo_va_chon_tang(self):
        ra, ngoai = kkn.tach_bo({f['path']: f['text'] for f in bo()})
        self.assertEqual(sorted(ra), ['ky-nang/cong-ty/ban', 'ky-nang/cong-ty/thieu', 'ky-nang/cong-ty/tom-tat', 'ky-nang/vai-tro/ke-toan/kiem-phieu', 'quy-tac/cong-ty/trung-thuc'])
        self.assertEqual((ngoai, sorted(ra['ky-nang/cong-ty/tom-tat'])), (1, ['SKILL.md', 'mau/bang.csv']))
        self.assertEqual(kkn.tach_bo({'../../quy-tac/cong-ty/x/SKILL.md': 'x'}), ({'quy-tac/cong-ty/x': {'SKILL.md': 'x'}}, 0))    # phần đứng trước bị bỏ, khoá không mang nó
        for sai in ('quy-tac/cong-ty/SKILL.md', 'quy-tac/cong-ty/../SKILL.md', 'ky-nang/vai-tro/Ke Toan/x/SKILL.md', 'ky-nang/la/x/SKILL.md'):
            self.assertEqual(kkn.tach_bo({sai: 'x'}), ({}, 1), sai)
        k = 'ky-nang/cong-ty/bao-gia'
        self.assertEqual([kkn.doi_tang(k, c) for c in ('moi ban', ' Mọi  bàn ', 'quy tac', 'Quy tắc', 'vai ke-toan', 'vai: giay-to', 'VAI hop-dong')],
                         [k, k, 'quy-tac/cong-ty/bao-gia', 'quy-tac/cong-ty/bao-gia', 'ky-nang/vai-tro/ke-toan/bao-gia', 'ky-nang/vai-tro/giay-to/bao-gia',
                          'ky-nang/vai-tro/hop-dong/bao-gia'])
        for sai in ('', 'vai', 'vai ../x', 'vai Kế Toán', 'tang 3', 'vai a/b'):
            self.assertIsNone(kkn.doi_tang(k, sai), sai)
        self.assertEqual([kkn.ten_tang(x) for x in ('quy-tac/cong-ty/a', k, 'ky-nang/vai-tro/ke-toan/a', 'la/a')],
                         ['Quy tắc công ty', 'Công ty (mọi bàn)', 'Theo việc (vai ke-toan)', ''])
        self.assertEqual([kkn.doi_tang(k, kkn.go_tang(x)) for x in ('quy-tac/cong-ty/a', 'ky-nang/vai-tro/kho/a')],     # chữ máy gợi ý gõ lại thì ra đúng tầng
                         ['quy-tac/cong-ty/bao-gia', 'ky-nang/vai-tro/kho/bao-gia'])


class NapBoB76(_NenB46):
    def nap(self, ph, files):
        return ph.lam('nap_bo', ph.kiem(None, T), files)

    def test_nap_bo_vao_hang_cho_khong_tu_phat(self):
        ph = self.phong()
        r = self.nap(ph, bo())
        cho = dx.cho_duyet(self.hang())
        lo = cho[0]['lo']
        self.assertEqual(([x['loai'] for x in cho], {x['lo'] for x in cho}, len(lo)), (['nap-bo'] * 4, {lo}, 6))
        self.assertEqual([x['khoa'] for x in cho], ['quy-tac/cong-ty/trung-thuc', 'ky-nang/cong-ty/ban', 'ky-nang/cong-ty/tom-tat', 'ky-nang/vai-tro/ke-toan/kiem-phieu'])
        self.assertNotIn(lo, [x['ma'] for x in cho])                              # mã bộ không trùng mã mục nào
        for cau in ('Đã đưa 4 mục vào hàng chờ duyệt, mã bộ %s.' % lo, '1 mục bị quét chặn', 'Không nhận 1 mục: ky-nang/cong-ty/thieu', 'Chưa phát gì'):
            self.assertIn(cau, r['msg'])
        self.assertEqual((kkn.tinh_trang(self.goc), os.path.exists(self.goc)), ({}, False))      # chưa ai duyệt: kho chưa có gì, bàn chưa nhận gì
        self.assertEqual(cho[2]['tep']['mau/bang.csv'], 'a,b\n1,2\n')
        tt = ph.kiem(None, T + 1)
        the = phong.mo_ta(ph, tt, T + 1)
        self.assertEqual((the['bang']['cot'], len(the['bang']['dong'])), (['Mã', 'Đề xuất', 'Sẽ phát vào', 'Ghi chú'], 4))
        self.assertEqual([d[2] for d in the['bang']['dong']], ['Quy tắc công ty', 'Công ty (mọi bàn)', 'Công ty (mọi bàn)', 'Theo việc (vai ke-toan)'])
        self.assertEqual(the['bang']['dong'][0][:2], [cho[0]['ma'], 'Quy tắc công ty: trung-thuc (mới)'])
        self.assertIn('Không bịa số liệu.', the['bang']['dong'][0][3])           # tác dụng một dòng đi cùng từng mục
        self.assertIn('Chỉ bỏ được', the['bang']['dong'][1][3])
        self.assertIn('Bộ kỹ năng [%s]: 4 mục chờ duyệt' % lo, the['detail'])
        self.assertLessEqual(len(the['detail']), 900)
        w = ph.can_de_y(tt, T + 1)
        self.assertEqual((len(w), w[0]['ma']), (1, 'bo-' + lo))                    # cả bộ chỉ một dòng ở mục Cần để ý
        self.assertIn({'ma': 'nap_bo', 'nut': 'Nạp bộ kỹ năng', 'hoi': ph.lenh(tt)[3][2], 'kieu': 'thu-muc'}, the['lenh'])
        self.assertLessEqual(len(ph.lenh(dict(tt, cho=[{'loai': 'xem-ky-nang'}]))), 8)           # nhiều lệnh nhất vẫn trong trần mo_ta
        for x in ph.lenh(tt):
            if x[0] in ('nap_bo', 'duyet', 'bo'):
                self.assertLessEqual(len(x[2]), 160, x[0])       # câu dẫn không bị mo_ta cắt giữa chừng
        for la in ('khong-phai-danh-sach', [], [{'path': 'a.md', 'text': 'x'}], [{'path': 5}], None):
            self.assertIn('error', self.nap(ph, la), repr(la))
        self.assertEqual(self.nap(ph, bo())['msg'], '4 mục đã chờ duyệt sẵn. Không nhận 1 mục: ky-nang/cong-ty/thieu (Thiếu file SKILL.md ở ngoài cùng).')

    def test_duyet_tung_muc_chon_tang_va_duyet_ca_bo(self):
        ph = self.phong()
        self.nap(ph, bo())
        cho = {x['khoa'].split('/')[-1]: x for x in dx.cho_duyet(self.hang())}
        lo, tt = cho['tom-tat']['lo'], ph.kiem(None, T + 1)
        self.assertIn('Không hiểu tầng đó', ph.lam('duyet', tt, cho['tom-tat']['ma'] + ': tang 9')['error'])
        self.assertIn('duyệt từng mục', ph.lam('duyet', tt, lo + ': vai kho')['error'])
        self.assertEqual(kkn.tinh_trang(self.goc), {})
        r = ph.lam('duyet', tt, '%s: vai hop-dong' % cho['tom-tat']['ma'].upper())               # người điều hành chọn tầng lúc duyệt
        self.assertEqual(r['msg'], 'Đã duyệt và phát ky-nang/vai-tro/hop-dong/tom-tat bản 1. Các bàn nhận ở lần hỏi kế tiếp.')
        da = dx.tim(self.hang(), cho['tom-tat']['ma'])
        self.assertEqual((da['khoa'], da['phien_ban'], da['trang']), ('ky-nang/vai-tro/hop-dong/tom-tat', 1, dx.DUYET))
        r = ph.lam('duyet', tt, lo)                                                              # mã bộ: mọi mục sạch còn chờ
        self.assertIn('Đã duyệt và phát 2 mục của bộ %s.' % lo, r['msg'])
        self.assertIn('Còn 1 mục chưa xong: %s' % cho['ban']['ma'], r['msg'])
        tinh = {k: (v['tinh'], v['phien_ban'], v['duyet']) for k, v in kkn.tinh_trang(self.goc).items()}
        self.assertEqual(tinh, {k: ('dung', 1, kkn.NGUOI_DUYET) for k in ('quy-tac/cong-ty/trung-thuc', 'ky-nang/vai-tro/hop-dong/tom-tat', 'ky-nang/vai-tro/ke-toan/kiem-phieu')})
        self.assertEqual([x['khoa'] for x in dx.cho_duyet(self.hang())], ['ky-nang/cong-ty/ban'])
        self.assertIn('Không duyệt được mục nào', ph.lam('duyet', tt, lo)['error'])               # mục bẩn không có đường nào phát
        self.assertEqual(ph.lam('bo', tt, lo)['msg'], 'Đã bỏ 1 mục của bộ %s.' % lo)
        self.assertEqual(ph.lam('duyet', tt, lo), {'error': 'Không có đề xuất chờ duyệt mang mã đó.'})
        self.assertIn('error', ph.lam('tu_choi', tt, lo + ': lý do'))

    def test_nap_lai_la_cap_nhat_ban_moi_va_bao_trung_ten(self):
        ph = self.phong()
        self.nap(ph, bo())
        tt = ph.kiem(None, T + 1)
        ph.lam('duyet', tt, dx.cho_duyet(self.hang())[0]['lo'])
        files = [f for f in bo('khac/') if '/ban/' not in f['path'] and '/thieu/' not in f['path']]
        self.assertEqual(self.nap(ph, files)['msg'], '3 mục đang phát đúng bản này nên bỏ qua.')
        files[2]['text'] += 'Thêm một bước.\n'                                                   # sửa tom-tat: cùng tên, bản mới
        files.append({'path': 'khac/ky-nang/vai-tro/kho/tom-tat/SKILL.md', 'text': muc('tom-tat')})          # cùng tên ở tầng khác
        self.nap(ph, files)
        cho = {x['khoa']: x for x in dx.cho_duyet(self.hang())}
        self.assertEqual(cho['ky-nang/cong-ty/tom-tat']['tieu_de'], 'Công ty (mọi bàn): tom-tat (cập nhật, đang là bản 1)')
        self.assertIn('Trùng tên với ky-nang/cong-ty/tom-tat (bản 1) đang phát', cho['ky-nang/vai-tro/kho/tom-tat']['chi_tiet'])
        self.assertIn('"moi ban"', cho['ky-nang/vai-tro/kho/tom-tat']['chi_tiet'])
        tt = ph.kiem(None, T + 2)
        self.assertIn('msg', ph.lam('duyet', tt, cho['ky-nang/cong-ty/tom-tat']['ma']))
        v = kkn.tinh_trang(self.goc)['ky-nang/cong-ty/tom-tat']
        self.assertEqual((v['phien_ban'], v['lich_su'][0]['phien_ban'], len(os.listdir(self.cx))), (2, 1, 1))  # bản 1 dời vào Cho-xoa, không xoá

    def test_tro_ly_danh_gia_phai_neu_tang_vai_tac_dung_va_trung(self):
        kkn.phat_hanh(self.goc, 'ky-nang/cong-ty/soan-bao-gia', {'SKILL.md': muc('soan-bao-gia', 'Soạn báo giá thu mua.')}, self.cx)
        kkn.gan_vai(self.goc, 'An', ['giay-to'])
        ph = self.phong()
        x, _ = dx.sua_hang(os.path.join(self.nk, dx.HANG), lambda h: dx.nhan_ky_nang(
            h, 'An', {'ten': 'bao-gia-nhanh', 'tang': 'cong-ty', 'tep': {'SKILL.md': muc('bao-gia-nhanh')}}, kkn.vai_co(self.goc), T, kkn.tinh_trang(self.goc)))
        self.tra = ['Đây là đánh giá.\n' + json.dumps({'tac_dung': 'Soạn nhanh báo giá.', 'tang': 'vai', 'vai': 'giay-to', 'nen': 'duyet', 'ly_do': 'Có ích.',
                                                         'trung': ['ky-nang/cong-ty/soan-bao-gia', 'ky-nang/cong-ty/khong-co', 7]}, ensure_ascii=False)]
        tt = ph.kiem(None, T + 10)
        ph.lam('danh-gia', tt)
        for can in ('"tang"', '"vai"', '"tac_dung"', '"trung"', 'MỤC ĐANG CÓ', 'ky-nang/cong-ty/soan-bao-gia: Soạn báo giá thu mua.', 'giay-to'):
            self.assertIn(can, self.goi[0])                                                       # lời dặn bắt Claude nêu đủ, kèm mục và vai đang có
        dg = dx.tim(self.hang(), x['ma'])['danh_gia']
        self.assertEqual(dg, 'Tác dụng: Soạn nhanh báo giá.\nNên đặt ở Theo việc (vai giay-to). Khi duyệt gõ "%s: vai giay-to".\n'
                             'Gần trùng mục đang có: ky-nang/cong-ty/soan-bao-gia.\nTrợ lý cho là nên duyệt. Có ích.' % x['ma'])
        tt = ph.kiem(None, T + 20)
        self.assertIn('Nên đặt ở Theo việc', phong.mo_ta(ph, tt, T + 20)['bang']['dong'][0][3])   # người điều hành đọc được lời đánh giá trên thẻ
        self.assertEqual(dx.tim(self.hang(), x['ma'])['khoa'], 'ky-nang/cong-ty/bao-gia-nhanh')   # gợi ý của Claude không tự đổi đích
        ph.lam('duyet', tt, x['ma'])
        self.assertIn('ky-nang/cong-ty/bao-gia-nhanh', kkn.tinh_trang(self.goc))
        x = dict(x, tep={'SKILL.md': 'x'})
        self.assertEqual(dx.doc_danh_gia('{"tang": "moi-ban", "nen": "bo", "ly_do": "Trùng."}', x), 'Tác dụng: trợ lý không nêu.\nNên đặt ở Công ty (mọi bàn).\n'
                         'Không thấy trùng mục đang có.\nTrợ lý cho là nên bỏ. Trùng.')
        for la in ('{"tang": "admin"}', '{"tang": "vai", "vai": "../x"}', 'không phải JSON', ''):
            self.assertNotIn('../x)', dx.doc_danh_gia(la, x))                                     # tầng lạ, vai lạ: không thành lời gợi ý
        self.assertEqual(dx.doc_danh_gia('Chữ thường, nên duyệt.', x), 'Chữ thường, nên duyệt.')


class _NenB76(unittest.TestCase):
    """Phòng Kỹ Năng thật của máy chủ, trỏ vào kho và nhật ký tạm; bàn nói chuyện thẳng với hàm kênh thật."""
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='b76-', dir=TMP)
        self.kn, self.nk = os.path.join(self.tmp, 'kho-kn'), os.path.join(self.tmp, 'Nhat-ky')
        os.makedirs(self.nk)
        kn = mc.ky_nang_tt.KY_NANG
        for p in (mock.patch.object(mc.ky_nang_tt, 'KN_GOC', self.kn), mock.patch.object(mc.ky_nang_tt, 'LOG_DIR', self.nk),
                  mock.patch.object(kn, 'goc', self.kn), mock.patch.object(kn, 'nk', self.nk), mock.patch.object(kn, 'cho_xoa', os.path.join(self.tmp, 'Cho-xoa')),
                  mock.patch.object(mc.ky_nang_tt, 'ten_ban', return_value=['An', 'Binh']), mock.patch.object(mc.phong, 'hoi_ngay')):
            p.start()
            self.addCleanup(p.stop)

    def ban(self, ten):
        nha = os.path.join(self.tmp, ten)
        os.makedirs(nha, exist_ok=True)
        return lkn.LuatKyNang(nha, goc=os.path.join(self.tmp, ten + '-cong-ty'), kenh=lambda loai, d: mc.ky_nang_tt.kenh(ten, loai, json.loads(json.dumps(d))))

    def host(self, lenh, gia_tri=''):
        kn = mc.ky_nang_tt.KY_NANG
        return kn.lam(lenh, kn.kiem({}, time.time()), gia_tri)

    def hang(self):
        return dx.doc_hang(os.path.join(self.nk, dx.HANG))


class CongSkillB76(_NenB76):
    def test_thu_muc_chi_di_cong_skill_toi_lenh_phong_tu_khai(self):
        ma = mc.ky_nang_tt.KY_NANG.ma
        st, r = post('/api/skill', {'phong': ma, 'lenh': 'nap_bo', 'files': bo()})
        self.assertEqual(st, 200)
        self.assertIn('Đã đưa 4 mục vào hàng chờ duyệt', r['msg'])
        self.assertEqual((len(dx.cho_duyet(self.hang())), kkn.tinh_trang(self.kn)), (4, {}))
        self.assertEqual(post('/api/act', {'do': 'phong', 'ma': ma, 'lenh': 'nap_bo', 'gia_tri': 'x'})[1], {'error': 'Lệnh này cần chọn một thư mục trên trang.'})
        self.assertEqual(post('/api/skill', {'phong': ma, 'lenh': 'gan_vai', 'files': bo()})[1], {'error': 'Lệnh đó không nhận thư mục.'})
        self.assertEqual(post('/api/skill', {'phong': ma, 'lenh': 'khong-khai', 'files': bo()})[1], {'error': 'Phòng này không nhận lệnh đó lúc này.'})
        self.assertEqual(post('/api/skill', {'phong': 'khong-co', 'lenh': 'nap_bo', 'files': bo()})[1], {'error': 'Không có phòng ban đó.'})
        self.assertIn('error', post('/api/skill', {'phong': ma, 'lenh': 'nap_bo', 'files': 'chuỗi'})[1])
        self.assertEqual(len(dx.cho_duyet(self.hang())), 4)
        with open(os.path.join(HERE, 'thienkhu', 'may_chu', 'web.py'), encoding='utf-8') as f:
            web = f.read()
        self.assertNotIn("'ky-nang'", web)                                                        # phần lắp ráp không viết cứng mã phòng nào
        self.assertNotIn('nap_bo', web)


class BanThayTangB76(_NenB76):
    def test_thu_vien_rong_roi_de_xuat_duyet_chon_tang_cap_nhat(self):
        an = self.ban('An')
        self.assertTrue(an.dong_bo())
        t = an.trang_thai()
        self.assertEqual((t['tong'], t['dang'], t['luat']), (0, [], []))                          # công ty chưa đưa kỹ năng nào lên
        self.assertEqual(self.ban('Binh').trang_thai()['tong'], -1)                               # chưa hỏi được lần nào thì chưa biết, không nói bừa là 0
        an.them('Báo giá', {'SKILL.md': muc('bao-gia', 'Soạn báo giá thu mua. Dùng khi khách hỏi giá.')})
        self.assertTrue(an.lenh('de-xuat', 'toi/bao-gia')['ok'])
        toi = an.trang_thai()['dang'][0]
        self.assertEqual((toi['ban'], toi['dx']), (1, {'tt': 'cho', 'tang': '', 'phien_ban': 0, 'khoa': '', 'ly_do': ''}))
        x = dx.cho_duyet(self.hang())[0]
        self.assertIn('msg', self.host('duyet', '%s: vai ke-toan' % x['ma']))                     # người điều hành duyệt và chọn tầng
        self.assertIn('msg', self.host('gan_vai', 'An: ke-toan'))
        self.host('nap_bo', bo())
        self.host('duyet', dx.cho_duyet(self.hang())[0]['lo'])
        self.assertTrue(an.dong_bo())
        t = an.trang_thai()
        self.assertEqual(t['tong'], 4)
        self.assertEqual(t['dang'][-1]['dx'], {'tt': 'duyet', 'tang': 'Theo việc: vai ke-toan', 'phien_ban': 1, 'khoa': 'ky-nang/vai-tro/ke-toan/bao-gia', 'ly_do': ''})
        cty = {d['ma']: d for d in t['dang'] if d['nguon'] != 'toi'}
        self.assertEqual(sorted(cty), ['ky-nang/cong-ty/tom-tat', 'ky-nang/vai-tro/ke-toan/bao-gia', 'ky-nang/vai-tro/ke-toan/kiem-phieu'])
        m = cty['ky-nang/vai-tro/ke-toan/bao-gia']
        self.assertEqual((m['tang'], m['phien_ban'], m['nguoi_duyet'], m['cap_nhat'], m['mo_ta']),
                         ('Theo việc: vai ke-toan', 1, kkn.NGUOI_DUYET, 0, 'Soạn báo giá thu mua. Dùng khi khách hỏi giá.'))
        self.assertGreater(m['luc'], 0)
        self.assertEqual([(d['ma'], d['tang'], d['nguon']) for d in t['luat']], [('quy-tac/cong-ty/trung-thuc', 'Quy tắc công ty', 'quy-tac')])
        binh = self.ban('Binh')
        self.assertTrue(binh.dong_bo())
        self.assertEqual(sorted(d['ma'] for d in binh.trang_thai()['dang']), ['ky-nang/cong-ty/tom-tat'])       # không giữ vai thì không nhận mục theo việc
        # cập nhật kỹ năng đã có: thả bản mới cùng tên -> bản mới của tôi, gửi lại -> máy chủ nhận ra là cập nhật, duyệt -> bàn tự nhận bản 2
        r = an.them('Báo giá', {'SKILL.md': muc('bao-gia', 'Soạn báo giá thu mua. Dùng khi khách hỏi giá.', 'Thêm bước hỏi khối lượng.\n')})
        self.assertEqual((r['ban'], r['msg']), (2, 'Đã cập nhật kỹ năng lên bản 2.'))
        self.assertEqual(an.trang_thai()['dang'][-1]['dx']['tt'], 'cho')                          # B78: bản mới sạch thì tự gửi công ty
        an.lenh('de-xuat', 'toi/bao-gia')
        y = [c for c in dx.cho_duyet(self.hang()) if c['loai'] != 'nap-bo'][0]                     # mục bẩn của bộ vẫn nằm chờ, không lẫn vào
        self.assertIn('Trùng tên với ky-nang/vai-tro/ke-toan/bao-gia (bản 1) đang phát', y['chi_tiet'])
        self.assertIn('"vai ke-toan"', y['chi_tiet'])
        self.assertIn('bản 2', self.host('duyet', '%s: vai ke-toan' % y['ma'])['msg'])
        self.assertTrue(an.dong_bo())
        m = {d['ma']: d for d in an.trang_thai()['dang']}['ky-nang/vai-tro/ke-toan/bao-gia']
        self.assertEqual(m['phien_ban'], 2)
        self.assertGreater(m['cap_nhat'], 0)                                                      # trang ghi "Vừa cập nhật lên bản 2"
        kq = dx.ket_qua_de_xuat(self.hang(), ['An'])
        self.assertEqual([(k['kq'], k['khoa'], k['phien_ban']) for k in kq][-2:], [('duyet', 'ky-nang/vai-tro/ke-toan/bao-gia', 1), ('duyet', 'ky-nang/vai-tro/ke-toan/bao-gia', 2)])
        self.assertEqual(dx.ket_qua_de_xuat(self.hang(), ['Binh']), [])                           # bàn khác không thấy đề xuất của bàn này

    def test_du_lieu_la_tu_may_chu_khong_lam_hong_so(self):
        an = self.ban('An')
        an.them('Báo giá', {'SKILL.md': muc('bao-gia')})
        an.so['toi']['bao-gia']['de_xuat'] = 'abc123'
        an._nhan_de_xuat([{'ma': 'abc123', 'kq': 'duyet', 'khoa': '../../x', 'phien_ban': 'ba'}, {'ma': 'abc123', 'kq': 'la'}, 'x', {'ma': '', 'kq': 'cho'}])
        self.assertEqual(an.trang_thai()['dang'][0]['dx'], {'tt': 'duyet', 'tang': '', 'phien_ban': 0, 'khoa': '', 'ly_do': ''})
        an._nhan_de_xuat('không phải danh sách')
        self.assertEqual([lkn.ten_tang(k) for k in ('quy-tac/cong-ty/a', 'ky-nang/cong-ty/a', 'ky-nang/vai-tro/kho/a', '../x', '')],
                         ['Quy tắc công ty', 'Công ty', 'Theo việc: vai kho', '', ''])


class TrangB76(unittest.TestCase):
    def doc(self, *p):
        with open(os.path.join(SRC, *p), encoding='utf-8') as f:
            return f.read()

    def test_man_ky_nang_cua_ban_viec(self):
        m = self.doc('ban-viec', 'man', 'ky-nang.js')
        for can in ('Công ty chưa đưa kỹ năng nào lên.', "'quy-tac':['Quy tắc công ty'", 'Vừa cập nhật lên bản ',
                    '<strong>Bàn Việc rà</strong>', '<strong>Bật cho riêng bạn</strong>', '<strong>Cả công ty dùng</strong>', 'nguoi_duyet'):
            self.assertIn(can, m)
        self.assertIn('.m-kn-tb', self.doc('ban-viec', 'vo.css'))
        self.assertIn(tram.PHIEN_BAN, tram.THAY_DOI)
        self.assertGreaterEqual(tram.PHIEN_BAN, 122)

    def test_man_phong_ban_cua_host(self):
        m = self.doc('host-moi', 'man', 'phong-ban.js')
        for can in ('thu-muc', 'taiKyNang', 'webkitdirectory'):
            self.assertIn(can, m)
        self.assertNotIn('nap_bo', m)                                                             # trang không viết cứng lệnh của phòng nào
        self.assertIsNone(phong._bang({'ten': 'x', 'cot': ['a'], 'dong': []}))
        self.assertEqual(phong._bang({'cot': ['a', 'b'], 'dong': [['1', 2, 3], 'sai', ['x' * 900]]}), {'ten': '', 'cot': ['a', 'b'], 'dong': [['1', '2'], ['x' * 400]]})
        for sai in (None, 'x', {'cot': 'a', 'dong': []}, {'cot': [], 'dong': [['a']]}):
            self.assertIsNone(phong._bang(sai))


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
class TrangHostB76(_NenB76):
    def cho(self, T, js, han=40):
        """Chờ tới khi biểu thức đúng rồi đi tiếp ngay; quá hạn thì nói rõ đang chờ gì."""
        het = time.time() + han
        while not T(js):
            self.assertLess(time.time(), het, 'sau %d giây trang vẫn chưa: %s' % (han, js[:160]))
            time.sleep(0.05)

    def test_nguoi_dieu_hanh_chon_thu_muc_roi_thay_bang_cho_duyet(self):
        """Đường bấm thật trên trang Host: nút của phòng mở ô chọn thư mục, trang gửi file chữ kèm đường dẫn qua /api/skill, bảng Chờ duyệt hiện dưới thẻ."""
        kn = mc.ky_nang_tt.KY_NANG
        td = TrinhDuyet('thuong', '1366x768')
        self.addCleanup(td.dong)
        td.den(BASE + '/host-moi#/man/phong-ban/' + kn.ma)
        T = td.tinh
        nut = "[].find.call(document.querySelectorAll('#hm-man button'),function(b){return b.textContent==='Nạp bộ kỹ năng'})"
        self.cho(T, '!!' + nut)
        T(nut + '.click()')
        self.assertIn('Chọn thư mục chứa bộ kỹ năng.', T("document.querySelector('#hm-man [data-bao]').textContent"))
        files = bo() + [{'path': 'bo/ky-nang/cong-ty/the-la/SKILL.md', 'text': muc('the-la', '<img src=x onerror=window.__xss=1> Thử thẻ lạ.')}, {'path': 'bo/anh.png', 'text': 'x'}]
        T("(function(ds){var dt=new DataTransfer();ds.forEach(function(x){var f=new File([x.text],x.path.split(/[\\/]/).pop());"
          "Object.defineProperty(f,'webkitRelativePath',{value:x.path});dt.items.add(f)});var o=document.querySelector('#hm-man [data-thu-muc]');o.files=dt.files;"
          "o.dispatchEvent(new Event('change',{bubbles:true}))})(%s)" % json.dumps(files, ensure_ascii=False))
        # câu nhắc lúc bấm nút cũng có chữ 'hàng chờ': chờ lời đáp thật (mở đầu 'Đã đưa') hay lời báo lỗi, không chờ theo chữ đó
        self.cho(T, "(function(p){return p.textContent.indexOf('Đã đưa')===0||/loi/.test(p.className)})(document.querySelector('#hm-man [data-bao]'))")
        bao = T("document.querySelector('#hm-man [data-bao]').textContent")
        self.assertIn('Đã đưa 5 mục vào hàng chờ duyệt, mã bộ ', bao)
        self.assertIn('Bỏ qua 1 file không phải chữ hoặc quá lớn.', bao)
        self.assertEqual((len(dx.cho_duyet(self.hang())), kkn.tinh_trang(self.kn)), (5, {}))     # trang không tự duyệt được gì
        with mock.patch.dict(mc.phong.phong_tt, {kn.ma: kn.kiem({}, time.time())}):               # vòng lặp của phòng không chạy trong bài: đặt lượt kiểm mới
            T("HM.api.hoiNgay().then(function(){return 1})")
            self.cho(T, "!!document.querySelector('#hm-man .pb-bang table')")
            bang = json.loads(T("JSON.stringify([].map.call(document.querySelector('#hm-man .pb-bang table').rows,function(r){return [].map.call(r.cells,function(c){return c.textContent})}))"))
            nut_ds = json.loads(T("JSON.stringify([].map.call(document.querySelectorAll('#hm-man button'),function(b){return b.textContent}))"))
        self.assertEqual(bang[0], ['Mã', 'Đề xuất', 'Sẽ phát vào', 'Ghi chú'])
        self.assertEqual([r[2] for r in bang[1:]], ['Quy tắc công ty'] + ['Công ty (mọi bàn)'] * 3 + ['Theo việc (vai ke-toan)'])
        self.assertIn('<img src=x onerror=window.__xss=1> Thử thẻ lạ.', bang[3][3])               # chữ trong kỹ năng là dữ liệu: hiện nguyên văn, không thành thẻ
        self.assertEqual((T("document.querySelectorAll('#hm-man .pb-bang img').length"), T("window.__xss||0")), (0, 0))
        self.assertIn('Duyệt đề xuất', nut_ds)
        self.assertIn('Bỏ đề xuất', nut_ds)
        self.assertEqual(td.loi, [])


if __name__ == '__main__':
    unittest.main()
