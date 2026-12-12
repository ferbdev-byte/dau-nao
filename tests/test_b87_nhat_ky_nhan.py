# -*- coding: utf-8 -*-
"""B87: Nhật ký nhận trên máy chủ và theo dõi tài liệu đã đẩy lên.

Chạy thật toàn chuỗi của B57 (Drive giả, phòng Tài Liệu Drive thật, sổ mục lục thật): 11 tệp về thư mục bàn An → sổ nhận ghi từng tệp → bốn
bước chuyển đúng theo sổ mục lục; tệp lương chờ duyệt; bản nháp không vào mục lục; Claude hỏng thì lý do đúng; kéo ngay có giới hạn; bàn không
được kéo Drive có lời báo; bàn khác không thấy tệp của An; theo-doi.json nằm trong hộp thư (đi được cả khi khác mạng).
Chạy: python van-phong/test_server.py test_b87_nhat_ky_nhan"""
import sqlite3
import subprocess

from khung import *  # noqa: F401,F403
from unittest import mock

import test_b57_gia_lap as t57
from thienkhu import hop_thu, mien, nhat_ky_nhan as nkn  # noqa: E402

NK = mc.nhat_ky_nhan
NOI = 'Hợp đồng mua bán phế liệu giữa công ty và khách hàng, số lượng, đơn giá, thời hạn giao hàng và thanh toán.'
MUOI_MOT = ['Hop dong mua ban Tuan Phat 2026.docx', 'Bao gia thep Mien Nam thang 12.xlsx', 'Phieu can xe 51C 48217.pdf', 'Hoa don Tuan Phat 0457.pdf',
            'Bien ban giao nhan Tuan Phat.docx', 'Cong van gui So Tai nguyen.docx', 'Danh sach khach hang thang 12.xlsx', 'Bao cao kho thang 11.xlsx',
            'Ghi chu hop.txt', 'Bang luong thang 11.xlsx', '~$Hop dong mua ban Tuan Phat 2026.docx']


class _NenB87(unittest.TestCase):
    def setUp(self):
        popen = subprocess.Popen
        subprocess.Popen = lambda *a, **k: (_ for _ in ()).throw(AssertionError('không được mở tiến trình'))
        self.addCleanup(setattr, subprocess, 'Popen', popen)
        self.s = s = t57.Sim(self)
        so = tempfile.mkdtemp(dir=TMP)
        for k, v in (('NK_SO', nkn.So(so)), ('_phong', lambda: s.ph), ('KHO', s.kho), ('CLAUDE', os.path.join(so, 'khong-co-claude.exe'))):
            self.addCleanup(setattr, NK, k, getattr(NK, k))
            setattr(NK, k, v)
        for d in (NK.NK, NK.KEO, NK.TD_GHI, mc.tai_lieu.TL_DOT, mc.tai_lieu.TL_VONG):
            self.addCleanup(lambda d=d, cu=dict(d): (d.clear(), d.update(cu)))
        NK.NK.update(don='', xem=(None, None))
        NK.KEO.clear()
        NK.TD_GHI.clear()
        mc.tai_lieu.TL_DOT.update(loi=0, hong='')
        mc.tai_lieu.TL_VONG['cho_doc'] = 0     # lượt trước của bài khác còn hàng chờ đọc thì sổ chạy liền, không chờ TL_NGHI
        self.addCleanup(setattr, mc.tai_lieu, 'TL_GAN', mc.tai_lieu.TL_GAN)
        mc.tai_lieu.TL_GAN = True
        self.addCleanup(setattr, mc.ban, 'cung_nguoi', mc.ban.cung_nguoi)
        mc.ban.cung_nguoi = lambda: {}
        for ten in MUOI_MOT:      # An kéo 11 tệp vào thư mục 1_DangLam trên Drive (thẳng lên Drive giả, như kéo trên trang drive.google.com)
            viet(os.path.join(s.xa, t57.LAM, t57.BAN, '1_DangLam', ten), NOI + ' ' + ten)

    def keo(self):
        """Máy chủ kéo ngay một lượt và dựng lại danh sách theo bàn (ngan_xem ghi sổ nhận)."""
        s = self.s
        s.ph.xin_keo()
        with mock.patch.object(mc.tai_lieu, 'TL_NGHI', 10 ** 12):     # chỉ kéo: sổ mục lục chưa tới lượt đọc
            s.chay(65)
        mc.ban.NGAN['luc'] = 0
        mc.ban.NGAN['mt'] = None
        mc.ban.ngan_xem(s.t)

    def cho_ten(self, ten):
        """Tệp đã vào mục lục nhưng tên chưa rõ: máy không tự đặt được, chờ Claude đặt tên (gan=0)."""
        with sqlite3.connect(mc.tai_lieu.TL_DB) as db:
            db.execute("UPDATE tl SET gan=0, loai='', nhan='' WHERE ten=?", (ten,))

    def tt(self, ban='An'):
        return {x['ten']: x for x in NK.theo_doi(ban, ban, self.s.ph, self.s.t)['tep']}


class Ban(_NenB87):
    def test_muoi_mot_tep_qua_bon_buoc(self):
        s = self.s
        self.keo()
        ds = NK.NK_SO.doc(nkn.ngay_cua(s.t))
        self.assertEqual(sorted(r['ten'] for r in ds if r['ban'] == 'An'), sorted(MUOI_MOT))
        self.assertTrue(all(r['thu'] == '1_DangLam' and r['co'] > 0 for r in ds if r['ban'] == 'An'))
        x = self.tt()
        self.assertEqual(len(x), 11)
        self.assertEqual({x[t]['tt'] for t in MUOI_MOT[:10]}, {'nhan'})                          # ① máy chủ đã nhận, chờ mục lục
        self.assertEqual(x[MUOI_MOT[0]]['buoc'], 1)
        self.assertIn('lượt đọc kế tiếp', x[MUOI_MOT[0]]['ly'])
        self.assertEqual((x[MUOI_MOT[10]]['tt'], x[MUOI_MOT[10]]['ly']), ('bo', 'Bản nháp hay tệp tạm, không vào mục lục'))
        s.quet(s.t)                                                                              # ② vào mục lục, ③ tên rõ thì máy tự đặt
        x = self.tt()
        self.assertEqual((x[MUOI_MOT[0]]['tt'], x[MUOI_MOT[0]]['buoc'], x[MUOI_MOT[0]]['loai']), ('tim', 4, 'Hợp đồng'))   # ④ tìm được
        self.assertTrue(x[MUOI_MOT[0]]['ten_moi'] and x[MUOI_MOT[0]]['ml_luc'] > 0)
        self.assertEqual(sum(v['tt'] == 'tim' for v in x.values()), 9)
        self.assertEqual(x['Bang luong thang 11.xlsx']['tt'], 'cho_duyet')                       # tệp lương: chờ người điều hành duyệt
        self.assertIn('chờ người điều hành duyệt', x['Bang luong thang 11.xlsx']['ly'])
        self.assertEqual(x[MUOI_MOT[10]]['tt'], 'bo')                                            # bản nháp vẫn không vào mục lục
        self.cho_ten('Ghi chu hop.txt')
        x = self.tt()['Ghi chu hop.txt']
        self.assertEqual((x['tt'], x['buoc'], x['ly']), ('ml', 2, 'Việc đặt tên đang tắt trên máy chủ'))     # máy này không có Claude

    def test_claude_hong_ly_do_dung(self):
        s = self.s
        self.keo()
        s.quet(s.t)
        self.cho_ten('Ghi chu hop.txt')
        with mock.patch.object(NK, 'CLAUDE', __file__):          # máy có Claude, lần gọi vừa rồi hỏng
            for hong, cau in (('loi', 'Claude trên máy chủ đang lỗi, sẽ làm khi có lại'), ('tran', 'Claude trên máy chủ hết lượt hôm nay, sẽ làm khi có lại'),
                              ('', 'Đang xếp hàng chờ đặt tên')):
                mc.tai_lieu.TL_DOT.update(loi=1 if hong else 0, hong=hong)
                self.assertEqual(self.tt()['Ghi chu hop.txt']['ly'], cau, hong)

    def test_ban_khac_khong_thay_tep_cua_an_va_hop_thu_co_tep(self):
        s = self.s
        self.keo()
        self.assertEqual(set(self.tt('Binh')), {'BG_ThepMienNam_2026-12-01.xlsx'})                # Binh chỉ thấy tệp của mình
        NK.td_ghi(s.t, ['An', 'Binh'])
        p = os.path.join(s.kho, 'Nhan-vien', 'An', hop_thu.TEN, NK.TD_TEN)
        with open(p, encoding='utf-8') as f:
            j = json.load(f)
        self.assertEqual(sorted(t['ten'] for t in j['tep']), sorted(MUOI_MOT))
        self.assertTrue(j['keo']['duoc'] and j['keo']['lan'] > 0)
        with open(os.path.join(s.kho, 'Nhan-vien', 'Binh', hop_thu.TEN, NK.TD_TEN), encoding='utf-8') as f:
            b = json.load(f)
        self.assertFalse({t['ten'] for t in b['tep']} & set(MUOI_MOT))
        self.assertIn(NK.TD_TEN, mien.KENH_HOP_H)                                  # kênh bàn chở tệp này; hộp thư đồng bộ chở mọi .json trong _hop-thu
        self.assertIn(NK.KEO_THU, mien.KENH_HOP_B)
        cu = os.path.getmtime(p)
        os.utime(p, (cu - 100, cu - 100))
        NK.td_ghi(s.t + 30, ['An'])
        self.assertEqual(os.path.getmtime(p), cu - 100)                            # không có gì đổi: không ghi lại

    def test_ban_khong_duoc_keo_co_loi_bao(self):
        s = self.s
        with mock.patch.object(s.ph, 'chi_ban', lambda: ['Binh']):
            j = NK.theo_doi('An', 'An', s.ph, s.t)
            self.assertFalse(j['keo']['duoc'])
            self.assertEqual(j['keo']['ly'], 'Máy chủ chưa được cài để kéo Drive của bàn này. Nhờ người điều hành bật.')
            self.assertEqual(j['tep'], [])
            self.assertTrue(NK.theo_doi('Binh', 'Binh', s.ph, s.t)['keo']['duoc'])

    def test_keo_ngay_moi_hai_phut_mot_lan(self):
        s = self.s
        d = os.path.join(s.kho, 'Nhan-vien', 'An', hop_thu.TEN, NK.KEO_THU)
        xin, n = [], [0]

        def phieu(t):
            n[0] += 1
            viet(os.path.join(d, time.strftime('%Y%m%d-%H%M%S', time.localtime(t)) + '-%04x.json' % n[0]), '{}')
        with mock.patch.object(s.ph, 'xin_keo', lambda: xin.append(1)):
            phieu(s.t - 30)
            NK._keo_ngay('An', 'An', s.ph, True, s.t)          # lượt đầu sau khi máy chủ chạy: chỉ đặt mốc
            self.assertEqual(xin, [])
            phieu(s.t + 1)
            NK._keo_ngay('An', 'An', s.ph, True, s.t + 2)
            self.assertEqual(len(xin), 1)
            phieu(s.t + 40)
            NK._keo_ngay('An', 'An', s.ph, True, s.t + 41)      # dưới hai phút: bỏ, ghi lúc bỏ để bàn báo
            self.assertEqual(len(xin), 1)
            self.assertEqual(NK.KEO['An']['bo'], int(s.t + 41))
            phieu(s.t + 130)
            NK._keo_ngay('An', 'An', s.ph, False, s.t + 131)    # bàn không được kéo: không kéo
            self.assertEqual(len(xin), 1)
            phieu(s.t + 140)
            NK._keo_ngay('An', 'An', s.ph, True, s.t + 141)
            self.assertEqual(len(xin), 2)

    def test_nhat_ky_nhan_tren_trang(self):
        s = self.s
        self.keo()
        s.quet(s.t)
        NK.ghi_kn('An', 'ky_nang_de_xuat_lo', {'lo': 'ab12cd', 'kq': [{'tt': 'duyet'}, {'tt': 'cho'}, {'tt': 'loi', 'trung': {'ten': 'x'}}, {'tt': 'chan'}]}, s.t)
        NK.ghi_kn('An', 'ky_nang_de_xuat_lo', {'lo': 'ab12cd', 'kq': [{'tt': 'cho'}]}, s.t + 5)
        NK.ghi_kn('An', 'ky_nang_de_xuat', {'error': 'Trùng với kỹ năng đã có.'}, s.t + 6)
        NK.ghi_kn('An', 'ky_nang_ds', {'ds': []}, s.t + 7)                       # không phải lần gửi: không ghi
        with mock.patch.object(NK.time, 'time', lambda: s.t + 10), mock.patch.dict(NK.snap, {'staff_base': [{'name': 'An'}, {'name': 'Binh'}, {'name': 'Admin'}]}):
            j = NK.nkn_act('nkn_xem', {})
            an = next(y for y in j['tong'] if y['nguoi'] == 'An')
            self.assertEqual((an['tl'], an['kn'], an['cho_duyet'], an['hong']), (11, 6, 3, 1))     # 5 kỹ năng của bộ + 1 lẻ; 2 kỹ năng + 1 tệp lương chờ duyệt
            self.assertGreater(an['co'], 0)
            self.assertEqual(an['tien']['nhan'], 11)
            kn = [x for x in j['ds'] if x['k'] == 'kn']
            self.assertEqual([(x['ten'], x['so'], x['tt']) for x in kn], [('Một kỹ năng', 1, 'trung'), ('Bộ ab12cd', 5, 'cho_duyet')])
            self.assertEqual(kn[1]['ly'], '1 tự phát, 2 chờ duyệt, 1 bị chặn, 1 trùng')
            self.assertEqual(j['bo_qua'], [])
            self.assertEqual(NK.nkn_act('nkn_xem', {'nguoi': 'An', 'tt': 'cho_duyet'})['so_dong'], 2)
            self.assertEqual([x['ten'] for x in NK.nkn_act('nkn_xem', {'loai': 'tl', 'q': 'bang luong'})['ds']], ['Bang luong thang 11.xlsx'])
            self.assertEqual(NK.nkn_act('nkn_xem', {'tt': 'bo'})['ds'][0]['ten'], MUOI_MOT[10])
            c = NK.nkn_act('nkn_csv', {})
            self.assertTrue(c['csv'].startswith('﻿Giờ,Người,Loại,Tên'))
            self.assertIn('Bang luong thang 11.xlsx', c['csv'])
            r = nkn.dong_drive('mx', t57.LAM, 'An/1_DangLam/=HYPERLINK(1).xlsx', 'An', time.time(), 10)      # tên tệp không thành công thức Excel
            self.assertIn(",'=HYPERLINK(1).xlsx,", nkn.csv_ngay([nkn.xem_tl(r, None, {})]))
            with mock.patch.object(s.ph, 'chi_ban', lambda: ['An']):
                self.assertEqual(NK.nkn_act('nkn_xem', {})['bo_qua'], ['Binh', 'Admin'])
            self.assertEqual(NK.nkn_act('nkn_xem', {'ngay': '../x'})['error'], 'Ngày không đúng dạng.')

    def test_lo_tam_nghin_tep_chia_trang_va_tien_trinh(self):
        """Một bàn đẩy 8.000 tệp: sổ ghi đủ, máy chủ chia trang (không gửi hết về trang), tiến trình có tốc độ và dự kiến xong, cảnh báo nhiều bất thường."""
        now = time.time()
        rs = [nkn.dong_drive('m%05d' % i, t57.LAM, 'An/1_DangLam/Phieu can %05d.pdf' % i, 'An', now - 3000 + i * 0.3, 20000) for i in range(8000)]
        so = nkn.So(tempfile.mkdtemp(dir=TMP))
        self.assertEqual(so.ghi(rs), 8000)
        self.assertEqual(so.ghi(rs[:10]), 0)                           # ghi lại không trùng
        hang = {NK._duong_kho(r): {'gan': 1, 'loai': 'Phiếu cân', 'nhan': r['ten'], 'them': r['luc'] + 60, 'gan_luc': now - 600 + i * 0.1, 'sua': 0, 'khu': 'drive',
                                   'duong': NK._duong_kho(r), 'n_bam': 1}
                for i, r in enumerate(rs[:3000])}
        ctx = {'con': None, 'cho_doc': 5000, 'nghi': '', 'tri': None}
        ngay = {nkn.ngay_cua(r['luc']) for r in rs}
        ds = sorted([nkn.xem_tl(r, hang.get(NK._duong_kho(r)), ctx) for n in ngay for r in so.doc(n)], key=lambda x: -x['luc'])
        t = nkn.tien_trinh(ds, now)
        self.assertEqual((t['nhan'], t['xong'], t['con']), (8000, 3000, 5000))
        self.assertEqual(t['toc'], 200.0)                              # 3.000 tệp xong trong 15 phút gần nhất
        self.assertEqual(t['du_kien'], int(now + 5000 / 200.0 * 60))
        dong, so_trang, so_ = nkn.trang(ds, 3)
        self.assertEqual((len(dong), so_trang, so_), (50, 160, 3))
        self.assertIn('Chờ vào mục lục, máy chủ còn 5000 tệp phải đọc trước', {x['ly'] for x in ds})
        self.assertTrue(nkn.canh_bao(nkn.tong_nguoi(ds))[0].startswith('An đẩy 8000 tệp trong ngày'))
        self.assertIn('Ổ đĩa máy chủ còn 2.0 GB trống', nkn.canh_bao([], 2 * 1024 ** 3, 500 * 1024 ** 3)[0])

    def test_ten_giong_bi_mat_khong_vao_so(self):
        r = nkn.dong_drive('m1', t57.LAM, 'An/1_DangLam/mat khau ngan hang.txt', 'An', time.time(), 10)
        self.assertEqual(r['ten'], '(tên ẩn).txt')
        self.assertEqual(nkn.trang_thai(r, None, {})[0], 'chan')

    def test_lan_keo_toi(self):
        t = time.mktime((2026, 12, 12, 10, 0, 0, 0, 0, -1))
        g = lambda now, lan, lap: time.strftime('%d %H:%M', time.localtime(nkn.lan_keo_toi(now, lan, lap, (21, 30), ((7, 0), (19, 0)))))   # noqa: E731
        self.assertEqual(g(t, t - 300, 900), '12 10:11')               # trong giờ: 15 phút sau lần trước
        self.assertEqual(g(t + 10 * 3600, t + 9 * 3600, 900), '13 21:31')     # 20:00 thứ Bảy, hôm nay đã kéo, ngoài giờ chỉ kéo đêm: mai Chủ nhật (B90)
        self.assertEqual(g(t, 0, 0), '12 21:31')                       # chỉ kéo đêm, chưa kéo hôm nay
        self.assertEqual(g(t + 12 * 3600, t + 11.6 * 3600, 0), '13 21:31')


class TramTheoDoi(unittest.TestCase):
    """Bàn Việc: đọc theo-doi.json máy chủ ghi (lọc, cắt, đổi chữ cho người dùng), nút Kéo ngay ghi phiếu hai phút một lần."""

    def setUp(self):
        import theo_doi
        self.m = theo_doi
        self.ban = tempfile.mkdtemp(dir=TMP)
        self.td = theo_doi.TheoDoi(self.ban)
        self.p = os.path.join(self.ban, '_hop-thu', theo_doi.TEN)

    def ghi(self, j):
        viet(self.p, json.dumps(j, ensure_ascii=False))

    def test_chua_co_tep_thi_none_va_loc_du_lieu(self):
        self.assertIsNone(self.td.xem())
        self.ghi({'v': 1, 'luc': 5, 'keo': {'lan': 1, 'toi': 2, 'duoc': True, 'ly': '', 'xin': 'x', 'la': 1},
                  'tep': [{'ten': 'Hop dong.docx', 'tt': 'ml', 'ly': 'Claude trên máy chủ đang lỗi, sẽ làm khi có lại' + 'x' * 400, 'buoc': 2, 'luc': 9, 'la': 'y'},
                          {'ten': 'A.pdf', 'tt': 'gi-do'}, 'rac', {'tt': 'tim'}]})
        x = self.td.xem()
        self.assertEqual(x['keo']['xin'], 0)
        self.assertNotIn('la', x['keo'])
        self.assertEqual(len(x['tep']), 1)
        t = x['tep'][0]
        self.assertNotIn('la', t)
        self.assertTrue(t['ly'].startswith('Trợ lý của công ty đang lỗi'))
        self.assertLessEqual(len(t['ly']), 300)
        for cam in ('Claude', 'máy chủ', 'Máy chủ'):
            self.assertNotIn(cam, json.dumps(x, ensure_ascii=False))
        self.ghi('[1, 2]')
        self.assertIsNone(self.td.xem())

    def test_keo_ngay_hai_phut_mot_lan_va_may_chu_doc_duoc_phieu(self):
        self.ghi({'v': 1, 'luc': 1, 'keo': {'duoc': True}, 'tep': []})
        now = time.time()
        self.assertEqual(self.td.keo(now), {'ok': True})
        d = os.path.join(self.ban, '_hop-thu', self.m.THU)
        ds = os.listdir(d)
        self.assertEqual(len(ds), 1)
        self.assertRegex(ds[0], NK._PHIEU)                                   # máy chủ nhận ra phiếu của bàn
        self.assertEqual(self.td.keo(now + 50), {'con': 70})
        self.assertEqual(len(os.listdir(d)), 1)
        self.assertEqual(self.td.keo(now + 121), {'ok': True})
        self.ghi({'v': 1, 'luc': 2, 'keo': {'duoc': False, 'ly': 'Máy chủ chưa được cài để kéo Drive của bàn này. Nhờ người điều hành bật.'}, 'tep': []})
        self.assertEqual(self.td.keo(now + 400), {'loi': 'Công ty chưa cài để lấy file từ Drive của bạn. Nhờ người điều hành bật.'})


def _anh(td, ten):
    """Ảnh màn cho báo cáo: chỉ khi đặt B87_ANH (thư mục ảnh)."""
    d = os.environ.get('B87_ANH')
    if d:
        import base64
        with open(os.path.join(d, 'b87-%s.png' % ten), 'wb') as f:
            f.write(base64.b64decode(td.gui('Page.captureScreenshot', format='png')['data']))


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
class ManTrinhDuyet(_NenB87):
    """Trang thật, cỡ 1366x768: màn Nhật ký nhận của trang điều hành và màn Tài liệu của tôi của Bàn Việc, không cuộn ngang, chữ thường."""

    def setUp(self):
        import test_giao_dien as gd
        if not gd.TRINH_DUYET:
            self.skipTest('không có Chrome, Chromium hay Edge trên máy này')
        self.td = TrinhDuyet('thuong', '1366x768')       # mở trước: _NenB87 cấm mở tiến trình
        self.addCleanup(self.td.dong)
        super().setUp()
        self.keo()
        self.s.quet(self.s.t)
        NK.ghi_kn('An', 'ky_nang_de_xuat_lo', {'lo': 'ab12cd', 'kq': [{'tt': 'duyet'}, {'tt': 'cho'}, {'tt': 'chan'}]}, self.s.t)

    def cho(self, js, bao, giay=30):
        het = time.time() + giay
        while not self.td.tinh(js):
            self.assertLess(time.time(), het, bao)
            time.sleep(0.1)

    def test_man_nhat_ky_nhan_tren_trang_dieu_hanh(self):
        T, now = self.td.tinh, self.s.t
        with mock.patch.object(NK.time, 'time', lambda: now + 10), mock.patch.dict(NK.snap, {'staff_base': [{'name': 'An'}, {'name': 'Binh'}]}):
            self.td.den(BASE + '/host-moi#/man/nhat-ky-nhan')
            self.cho("document.querySelectorAll('.cv-nhan tbody tr[data-nguoi]').length>=2", 'bảng từng người chưa hiện')
            self.assertLessEqual(T("document.documentElement.scrollWidth"), T("innerWidth"), 'màn cuộn ngang ở 1366x768')
            self.assertEqual(T("[...document.querySelectorAll('.cv-nhan tbody td')].filter(function(t){return getComputedStyle(t).display!=='table-cell'}).length"), 0,
                             'ô bảng không còn là ô (lớp chung dna-so là flex)')
            chu = T("document.querySelector('.cv-nhan').textContent")
            for x in ('Theo người trong ngày', 'An', 'Bộ ab12cd'):
                self.assertIn(x, chu)
            _anh(self.td, 'host-nhat-ky-nhan')
            T("document.querySelector('.cv-nhan tbody tr[data-nguoi=\"An\"]').click()")
            self.cho("[...document.querySelectorAll('.cv-nhan td')].some(function(t){return t.textContent.indexOf('Bang luong thang 11.xlsx')>=0})", 'chi tiết của An chưa hiện')
            self.assertLessEqual(T("document.documentElement.scrollWidth"), T("innerWidth"))
            _anh(self.td, 'host-chi-tiet')

    def test_man_tai_lieu_cua_toi_tren_ban_viec(self):
        import giao_dien
        import test_ban_viec_moi as bvm
        import theo_doi
        url = ban_viec_thu(self, 'du-man')
        nha, T = giao_dien.S['thu_muc'], self.td.tinh
        giao_dien.S['theo_doi'] = theo_doi.TheoDoi(nha)
        nd = NK.theo_doi('An', 'An', self.s.ph, self.s.t)
        lech = int(time.time() - self.s.t) - 120      # đồng hồ giả của Drive giả lùi về giờ thật: trang tính "hôm nay" theo đồng hồ máy
        for x in nd['tep']:
            x['luc'] += lech
        nd['keo']['lan'] += lech
        viet(os.path.join(nha, '_hop-thu', theo_doi.TEN), json.dumps(dict(nd, v=1, luc=int(self.s.t)), ensure_ascii=False))
        self.td.den(url + '#/man/tai-lieu-cua-toi')
        T("localStorage.setItem('bv-hd','1');localStorage.setItem('bv-video-bo-file','xong');1")     # tắt lớp hướng dẫn lần đầu cho ảnh
        self.td.tai_lai()
        self.cho("document.querySelectorAll('.m-td-dong').length===11", 'danh sách 11 file chưa hiện')
        self.assertLessEqual(T("document.documentElement.scrollWidth"), T("innerWidth"), 'màn cuộn ngang ở 1366x768')
        chu = T("document.getElementById('hm-man').textContent")
        self.assertIn('đã nhận 11 tệp của bạn', chu)
        self.assertIn('Chờ duyệt', chu)
        self.assertIn('Không vào mục lục', chu)
        for x in bvm.CAM:
            self.assertNotIn(x, chu)
        self.assertEqual(T("document.getElementById('td-t-ls').getAttribute('aria-selected')"), 'true')    # không còn file đang xử lý: mở thẳng Lịch sử
        self.assertEqual(T("document.querySelectorAll('details.m-td-lg').length"), 1)                         # 11 file cùng một lần gửi, gập sẵn
        T("document.querySelector('details.m-td-lg').open=true;1")
        _anh(self.td, 'ban-viec-lich-su')
        T("var o=document.getElementById('td-q');o.value='luong';o.dispatchEvent(new Event('input',{bubbles:true}));1")
        self.cho("document.querySelectorAll('.m-td-dong').length===1", 'tìm theo tên không lọc')
        T("var o=document.getElementById('td-q');o.value='';o.dispatchEvent(new Event('input',{bubbles:true}));document.querySelector('[data-loc=duyet]').click();1")
        self.cho("document.querySelectorAll('.m-td-dong').length===1&&document.querySelector('.m-td-dong b').textContent==='Bang luong thang 11.xlsx'", 'lọc Chờ duyệt sai')
        T("document.querySelector('[data-loc=\"\"]').click();1")
        T("document.querySelector('[data-lam=td-keo]').click()")
        keo, het = os.path.join(nha, '_hop-thu', theo_doi.THU), time.time() + 15
        while not (os.path.isdir(keo) and os.listdir(keo)):
            self.assertLess(time.time(), het, 'bấm Kéo ngay mà không có phiếu')
            time.sleep(0.1)
        self.cho("document.querySelector('[data-lam=td-keo]').disabled&&document.getElementById('td-tom').textContent.indexOf('Bấm lại được sau')>=0",
                 'nút Kéo ngay không mờ sau khi bấm')
        self.assertEqual(len(os.listdir(keo)), 1)
        T("localStorage.setItem('bv-td-cho',String(%d));location.hash='#/';1" % (min(x['luc'] for x in nd['tep']) - 30))
        self.cho("((document.getElementById('c-nhan')||{}).textContent||'').indexOf(': 11 tệp · 9 tìm được, 2 dừng ở bước khác')>0",
                 'trang chính chưa có dòng tóm tắt lần gửi')
        self.assertEqual(T("document.querySelectorAll('#c-nhan li,#c-nhan .m-td-dong').length"), 0)       # không liệt kê từng file ở trang chính
        _anh(self.td, 'ban-viec-trang-chinh')
        nd['keo'].update(duoc=False, ly='Máy chủ chưa được cài để kéo Drive của bàn này. Nhờ người điều hành bật.')
        nd['tep'] = []
        viet(os.path.join(nha, '_hop-thu', theo_doi.TEN), json.dumps(dict(nd, v=1, luc=int(self.s.t) + 1), ensure_ascii=False))
        T("location.hash='#/man/tai-lieu-cua-toi';1")
        self.cho("(document.querySelector('.m-td')||{}).textContent&&document.querySelector('.m-td').textContent.indexOf('Công ty chưa cài để lấy file từ Drive của bạn')>=0",
                 'bàn không được kéo chưa có lời báo')
        _anh(self.td, 'ban-viec-chua-keo')
