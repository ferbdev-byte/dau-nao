# -*- coding: utf-8 -*-
"""B49-2: cổng /api/up-drive của Bàn Việc. File người dùng tự chọn trong trang đi thẳng vào ngăn làm việc của thư mục bàn trên Drive của
chính họ (lo_drive.LoDrive.thu_muc_lam, máy giả của test_lo_drive), không chỗ nào khác. Gọi thật qua HTTP như trang (api.js HM.api.up)."""
import io
import threading
import urllib.error
import urllib.parse
import urllib.request
from unittest import mock

from khung import *  # noqa: F401,F403  (kho tạm, các mô-đun Bàn Việc đã nạp)
import test_lo_drive as tld
import giao_dien


class UpDriveCong(tld._NenLoDrive):

    def setUp(self):
        super().setUp()
        self.may.cai, self.may.chay, self.may.goc = 'x', True, [self.o]
        self.lam = self.ban_theo_ten()
        cu, cu_tk, cu_up = dict(giao_dien.S), giao_dien.H._tk, list(giao_dien.UP_DRIVE)
        self.tk = [tld.TK]
        giao_dien.H._tk = lambda s: self.tk[0]
        giao_dien.S.update(thu_muc=self.nha, chung='', tac_nhan=[], luong=[], ten='Cuong', ban_moi=False, lo_drive=self.ld, lo_claude=None)
        giao_dien.UP_DRIVE.clear()
        sv = giao_dien.Sv(('127.0.0.1', 0), giao_dien.H)
        threading.Thread(target=sv.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (sv.shutdown(), sv.server_close(), setattr(giao_dien.H, '_tk', cu_tk), giao_dien.S.clear(), giao_dien.S.update(cu),
                                 giao_dien.UP_DRIVE.clear(), giao_dien.UP_DRIVE.extend(cu_up)))
        self.url = 'http://127.0.0.1:%d/api/up-drive' % sv.server_address[1]

    def up(self, ten, than=b'noi dung', **dau):
        h = dict({'X-Tram': '1', 'X-Ten': urllib.parse.quote(ten), 'Content-Type': 'application/octet-stream'}, **dau)
        rq = urllib.request.Request(self.url, data=than, headers={k: v for k, v in h.items() if v is not None}, method='POST')
        try:
            with urllib.request.urlopen(rq, timeout=10) as r:
                return r.status, json.loads(r.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode('utf-8'))

    def cay(self):
        """Mọi tệp dưới thư mục tạm của ca (ổ Drive giả, thư mục làm việc, Desktop), trừ tệp của luồng Chuẩn bị máy."""
        return sorted(os.path.relpath(os.path.join(d, f), self.goc) for d, _c, ds in os.walk(self.goc) for f in ds
                      if not d.startswith((os.path.join(self.goc, 'LocalAppData'), os.path.join(self.nha, '_hop-thu'), self.dt)))

    def test_chua_co_drive(self):
        giu = (200, {'ok': True, 'ten': 'a.pdf', 'tt': 'cho-drive', 'cau': giao_dien.CHO_GIU})
        cho = os.path.join(giao_dien.cho_drive(self.ld), 'lam')

        def da_giu():          # B68 phần 2: bàn có bước Drive mà Drive chưa sẵn sàng: máy giữ file trong hàng chờ trên máy, không phải Drive
            ds = [os.path.basename(p) for _l, p in giao_dien.ds_cho(self.ld)]
            shutil.rmtree(cho)
            return ds
        self.assertEqual(self.up('a.pdf'), giu)            # chưa có lượt kiểm nào thấy thư mục bàn
        self.assertEqual(da_giu(), ['a.pdf'])
        giao_dien.S['lo_drive'] = None
        self.assertEqual(self.up('a.pdf'), (200, {'loi': giao_dien.CHUA_DRIVE, 'cho': True}))
        giao_dien.S['lo_drive'] = self.ld
        self.ld.co_the_bat_dau(tld.TK)
        self.tk[0] = {'quyen': ['ke-toan']}                                           # bàn kế toán không có bước Drive
        self.assertEqual(self.up('a.pdf'), (200, {'loi': giao_dien.CHUA_DRIVE, 'cho': True}))
        self.tk[0] = tld.TK
        self.may.email_drive = lambda: {'111111': 'la.nguoi@gmail.com'}               # Drive trên máy đang đăng nhập tài khoản khác bls.cuong
        self.ld.kiem()
        self.assertEqual(self.up('a.pdf', b'x' * 3000000), giu)                       # thân hơn 2 MB: giữ đủ trên máy
        self.assertEqual(da_giu(), ['a.pdf'])
        del self.may.email_drive
        self.ld.kiem()
        shutil.rmtree(self.lam)                                                       # ngăn làm việc vừa mất: không tạo lại trên Drive
        self.assertEqual(self.up('a.pdf'), giu)
        self.assertEqual(da_giu(), ['a.pdf'])
        self.assertEqual([x for x in self.cay() if x.endswith('a.pdf')], [])

    def test_chep_vao_drive_ten_trung_khong_de(self):
        self.ld.co_the_bat_dau(tld.TK)
        c, r = self.up('Báo giá 0457.pdf', b'ban 1')
        self.assertEqual((c, r['ok'], r['ten'], r['tt']), (200, True, 'Báo giá 0457.pdf', 'xong'))
        self.assertRegex(r['ma'], r'^[0-9a-f]{12}$')
        c, r2 = self.up('Báo giá 0457.pdf', b'ban 2')                                 # cùng tên: thêm (2), file trước còn nguyên
        self.assertEqual((r2['ten'], r2['tt']), ('Báo giá 0457 (2).pdf', 'xong'))
        self.assertNotEqual(r['ma'], r2['ma'])
        for ten, b in (('Báo giá 0457.pdf', b'ban 1'), ('Báo giá 0457 (2).pdf', b'ban 2')):
            with open(os.path.join(self.lam, ten), 'rb') as f:
                self.assertEqual(f.read(), b)
        self.assertEqual(sorted(os.listdir(self.lam)), ['Báo giá 0457 (2).pdf', 'Báo giá 0457.pdf'])   # không sót tệp tạm
        s = giao_dien.trang_thai_chung(tld.TK)['tram']['up_drive']                    # /api/state kể từng lượt kèm mã, trang khớp theo mã
        self.assertEqual([(x['ma'], x['ten'], x['tt'], x['chang']) for x in s], [(r['ma'], 'Báo giá 0457.pdf', 'xong', 'drive'), (r2['ma'], 'Báo giá 0457 (2).pdf', 'xong', 'drive')])
        self.assertIn('đang chờ công ty nhận', s[0]['cau'])                           # B57: chặng của từng file; máy chủ chưa nhận thì nói đang chờ
        tin = sorted(os.listdir(os.path.join(self.nha, '_hop-thu', 'bo-file')))       # B57: mỗi lượt một tin để máy chủ kéo ngay, chỉ tên và giờ
        self.assertEqual(len(tin), 2)
        with open(os.path.join(self.nha, '_hop-thu', 'bo-file', tin[0]), encoding='utf-8') as f:
            self.assertEqual(sorted(json.load(f)), ['luc', 'ma', 'ten', 'v'])
        self.assertNotIn('up_drive', giao_dien.trang_thai_chung(None)['tram'])        # màn khoá không kể gì

    def test_ten_doc(self):
        self.ld.co_the_bat_dau(tld.TK)
        for ten, can in (('../../tram.py', 'tram.py'), ('..\\..\\Windows\\win.ini', 'win.ini'), ('C:\\Kho\\a.txt', 'a.txt'), ('/etc/passwd', 'passwd'),
                         ('a<b>:c|d?*"e.txt', 'abcde.txt'), ('x\x01y.txt', 'xy.txt'), ('bao gia. . ', 'bao gia'), ('.an', 'an'),
                         ('a' * 160 + '.pdf', None)):                                  # tên dài: cắt phần tên, giữ đuôi (xét riêng dưới)
            c, r = self.up(ten)
            if can:
                self.assertEqual((c, r.get('ten')), (200, can), ten)
        self.assertRegex(r['ten'], r'^a{1,146}\.pdf$')
        if os.name == 'nt':
            self.assertLess(len(os.path.join(self.lam, r['ten'])), 240)               # Windows: cả đường dưới 260 ký tự
        for ten in ('CON', 'nul.txt', 'Com1.pdf', 'LPT9', '..', '', ' . ', 'a.pdf.12.3.tram', 'Hop dong.gdoc', 'lt.lnk'):
            c, r = self.up(ten)
            self.assertEqual((c, list(r)), (200, ['loi']), ten)
        ngoai = [x for x in self.cay() if not x.startswith(os.path.relpath(self.lam, self.goc) + os.sep)]
        self.assertEqual(ngoai, [], 'không tệp nào ra ngoài ngăn làm việc của thư mục bàn')

    def test_qua_co_rong_va_gui_do(self):
        self.ld.co_the_bat_dau(tld.TK)
        with mock.patch.object(giao_dien, 'GUI_TOI_DA', 10):
            self.assertEqual(self.up('lon.bin', b'x' * 20), (200, {'loi': 'File lớn hơn 0 MB. Bấm "Mở Drive của tôi" rồi kéo file vào đó.'}))
            self.assertEqual(self.up('vua.bin', b'x' * 10)[1]['ten'], 'vua.bin')
        self.assertEqual(self.up('rong.txt', b'')[1], {'loi': 'File rỗng (0 byte), không có gì để gửi.'})
        self.assertEqual(os.listdir(self.lam), ['vua.bin'])

    def test_ghi_tam_roi_doi_ten(self):
        self.ld.co_the_bat_dau(tld.TK)
        thay, goc_thay = [], giao_dien.gat.thay_tam

        def ghi_lai(tam, dich, khong_de=False):
            with open(tam, 'rb') as f:
                thay.append((os.path.dirname(tam), os.path.basename(tam), dich, f.read(), os.path.exists(dich), khong_de))
            return goc_thay(tam, dich, khong_de=khong_de)
        with mock.patch.object(giao_dien.gat, 'thay_tam', ghi_lai):
            self.assertTrue(self.up('a.pdf', b'du noi dung')[1]['ok'])
        (d, tam, dich, b, co, kd), = thay
        self.assertEqual((d, dich, b, co, kd), (self.lam, os.path.join(self.lam, 'a.pdf'), b'du noi dung', False, True))   # tạm cạnh đích, đủ rồi mới đổi tên
        self.assertRegex(tam, giao_dien.gat.MAU_TAM)
        # đĩa hỏng giữa chừng (Drive đầy, ổ treo): không để lại gì, trả lời câu dễ hiểu, không lộ đường dẫn
        log = []
        with mock.patch.object(giao_dien.gat, '_fsync', side_effect=OSError(28, 'No space left', self.lam)), mock.patch.object(giao_dien.hop, '_log', log.append):
            self.assertEqual(self.up('b.pdf', b'x' * 5000), (200, {'loi': giao_dien.KHONG_CHEP}))
        self.assertEqual(log, ['up-drive: OSError'])                                 # tram.log không ghi đường dẫn hay tên file
        self.assertEqual(os.listdir(self.lam), ['a.pdf'])
        hong = io.BytesIO(b'x' * 10)
        with self.assertRaises(ValueError):                                          # thân ngắn hơn Content-Length: bỏ tệp tạm
            giao_dien.luu_gui(self.lam, 'c.pdf', hong.read, 20, con='')
        self.assertEqual(os.listdir(self.lam), ['a.pdf'])

    def test_chi_trang_cua_may_nay_va_phien_hop_le(self):
        self.ld.co_the_bat_dau(tld.TK)
        self.assertEqual(self.up('a.pdf', **{'X-Tram': None}), (403, {'loi': 'Không được phép.'}))     # trang lạ không gửi được đầu X-Tram
        self.assertEqual(self.up('a.pdf', Host='evil.example:8766'), (403, {'loi': 'Không được phép.'}))   # đổi tên miền sang 127.0.0.1
        self.tk[0] = None
        self.assertEqual(self.up('a.pdf')[0], 401)                                    # chưa đăng nhập Bàn Việc
        self.assertEqual(os.listdir(self.lam), [])


class UpDriveLuuGui(unittest.TestCase):
    def test_ten_thiet_bi_windows(self):
        d = tempfile.mkdtemp(dir=TMP)
        self.addCleanup(shutil.rmtree, d, True)
        for ten in ('CON', 'aux.txt', 'NUL .pdf', 'com9', 'Lpt1.docx', 'COM¹.txt', 'lpt³'):
            with self.assertRaises(ValueError):
                giao_dien.luu_gui(d, ten, io.BytesIO(b'abc').read, 3, con='')
        self.assertEqual(giao_dien.luu_gui(d, 'CONG van.pdf', io.BytesIO(b'abc').read, 3, con=''), 'CONG van.pdf')
        self.assertEqual(os.listdir(d), ['CONG van.pdf'])
