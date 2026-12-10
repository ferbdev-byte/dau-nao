# -*- coding: utf-8 -*-
"""B68 phần 2: kỹ năng và kéo thả file không chờ bước Drive.

(1) Thêm, bật, tắt, xoá kỹ năng của tôi chạy ngay khi Bàn Việc có phiên và kênh máy chủ, kể cả Drive chưa sẵn sàng; kỹ năng bị quét giữ vẫn
gửi người điều hành xem được và máy chủ nhận được yêu cầu (hàng chờ phòng Kỹ Năng). Cài kỹ năng công ty vẫn chờ Chuẩn bị máy.
(2) Thả file khi Drive chưa sẵn sàng: Bàn Việc giữ file trong hàng chờ trên máy (%LOCALAPPDATA%\\BanViec\\cho-drive), không phải Drive;
Drive sẵn sàng thì tự bỏ vào (không đè), xoá bản giữ, báo như một lượt bỏ file. Trang nhận file thả ở mọi màn, không im lặng."""
import threading
import urllib.error
import urllib.parse
import urllib.request
from unittest import mock

from khung import *  # noqa: F401,F403
import giao_dien
import gui_duyet
import test_lo_drive as tld
from test_b63_ky_nang import _NenB63, CHAN, SACH, dx
import luat_ky_nang as lkn


def _may_chu(test):
    sv = giao_dien.Sv(('127.0.0.1', 0), giao_dien.H)
    threading.Thread(target=sv.serve_forever, daemon=True).start()
    test.addCleanup(lambda: (sv.shutdown(), sv.server_close()))
    return 'http://127.0.0.1:%d' % sv.server_address[1]


class KyNangKhongChoDrive(_NenB63):
    def setUp(self):
        super().setUp()
        cu, cu_tk = dict(giao_dien.S), giao_dien.H._tk
        self.addCleanup(lambda: (giao_dien.S.clear(), giao_dien.S.update(cu), setattr(giao_dien.H, '_tk', cu_tk)))
        giao_dien.H._tk = lambda s: {'quyen': []}
        self.lk = self.ban('An')
        giao_dien.S.update(thu_muc=self.goc, chung='', tac_nhan=[], luong=[], ten='An', ban_moi=False, luat_ky_nang=self.lk,
                           lo_drive=type('LD', (), {'xong': lambda s, tk: False, 'thu_muc_lam': lambda s, tk: None, 'du': lambda s, tk: None})(),
                           lo_claude=type('LC', (), {'trang_thai': lambda s, tk: {'buoc': 'san-sang'}, 'chan': lambda s: False})())
        self.goc_url = _may_chu(self)

    def gui(self, duong, than):
        rq = urllib.request.Request(self.goc_url + duong, data=json.dumps(than).encode('utf-8'), headers={'X-Tram': '1', 'Content-Type': 'application/json'})
        with urllib.request.urlopen(rq, timeout=10) as r:
            return json.loads(r.read().decode('utf-8'))

    def test_them_va_gui_xem_khi_drive_chua_san_sang(self):
        self.assertFalse(giao_dien.chuan_bi({'quyen': []})['du'])
        r = self.gui('/api/ky-nang-them', {'ten': 'Báo giá', 'tep': SACH})
        self.assertEqual((r['ok'], r['bat']), (True, True))
        self.assertEqual(self.gui('/api/ky-nang', {'lenh': 'tat', 'ma': 'toi/bao-gia'}), {'ok': True})
        self.assertEqual(self.gui('/api/ky-nang', {'lenh': 'bat', 'ma': 'toi/bao-gia'}), {'ok': True})
        r = self.gui('/api/ky-nang-them', {'ten': 'Thần số học', 'tep': CHAN})       # bị quét giữ: lưu mà không bật
        self.assertEqual((r['ok'], r['bat']), (True, False))
        self.assertEqual(self.gui('/api/ky-nang', {'lenh': 'xin-xem', 'ma': 'toi/than-so-hoc'}), {'ok': True, 'msg': lkn.CAU['cho-xem']})
        x = [y for y in dx.cho_duyet(dx.doc_hang(self.hang)) if y['loai'] == 'xem-ky-nang']     # máy chủ nhận được yêu cầu xem
        self.assertEqual(len(x), 1)
        self.assertIn('Remove-Item tam.txt', x[0]['chi_tiet'])
        # màn Kỹ năng: kỹ năng của tôi vẫn hiện, kỹ năng công ty chờ Chuẩn bị máy
        t = giao_dien._ky_nang(giao_dien.chuan_bi({'quyen': []}))
        self.assertEqual(([d['ma'] for d in t['dang']], t['kho'], t['cau']), (['toi/bao-gia', 'toi/than-so-hoc'], [], giao_dien.CHUA_CHUAN_BI_KN))
        self.assertEqual(self.gui('/api/ky-nang', {'lenh': 'cai', 'ma': 'cong-ty/bao-gia'}), {'loi': giao_dien.CHUA_CHUAN_BI})
        self.assertEqual(self.gui('/api/ho-so-tram', {'tra_loi': {'viec': 'cân hàng'}}), {'loi': giao_dien.CHUA_CHUAN_BI})
        self.assertEqual(self.gui('/api/ky-nang', {'lenh': 'xoa', 'ma': 'toi/bao-gia'}), {'ok': True})


class GiuFileChoDrive(tld._NenLoDrive):
    def setUp(self):
        super().setUp()
        self.may.cai, self.may.chay, self.may.goc = 'x', True, [self.o]
        self.lam = self.ban_theo_ten()
        cu, cu_tk, cu_up = dict(giao_dien.S), giao_dien.H._tk, list(giao_dien.UP_DRIVE)
        self.tk = [tld.TK]
        giao_dien.H._tk = lambda s: self.tk[0]
        giao_dien.S.update(thu_muc=self.nha, chung='', tac_nhan=[], luong=[], ten='Cuong', ban_moi=False, lo_drive=self.ld, lo_claude=None)
        giao_dien.UP_DRIVE.clear()
        self.addCleanup(lambda: (setattr(giao_dien.H, '_tk', cu_tk), giao_dien.S.clear(), giao_dien.S.update(cu),
                                 giao_dien.UP_DRIVE.clear(), giao_dien.UP_DRIVE.extend(cu_up)))
        self.url = _may_chu(self) + '/api/up-drive'

    def up(self, ten, than=b'noi dung', duyet=False):
        h = {'X-Tram': '1', 'X-Ten': urllib.parse.quote(ten), 'Content-Type': 'application/octet-stream'}
        if duyet:
            h['X-Gui-Duyet'] = '1'
        with urllib.request.urlopen(urllib.request.Request(self.url, data=than, headers=h, method='POST'), timeout=10) as r:
            return json.loads(r.read().decode('utf-8'))

    def doc(self, *p):
        with open(os.path.join(*p), 'rb') as f:
            return f.read()

    def test_giu_roi_tu_bo_vao_drive(self):
        giao_dien.NHAT.clear()
        with mock.patch.object(self.ld, 'cho_trang') as nhanh:
            self.assertEqual(self.up('Phiếu cân.pdf', b'ban 1'), {'ok': True, 'ten': 'Phiếu cân.pdf', 'tt': 'cho-drive', 'cau': giao_dien.CHO_GIU})
            self.assertEqual(self.up('Phiếu cân.pdf', b'ban 2')['ten'], 'Phiếu cân.pdf')           # cùng tên trong hàng chờ: mỗi file một chỗ, không đè
            self.assertTrue(nhanh.called)                                                           # lượt kiểm nhanh, tự bật Drive
        self.assertEqual(os.listdir(self.lam), [])                                                  # chưa có gì trên Drive
        self.assertTrue(giao_dien.cho_drive(self.ld).startswith(self.ld.goc))                       # giữ trên máy, không ở Drive
        bf = giao_dien.trang_thai_chung(tld.TK)['tram']['bo_file']
        self.assertEqual((bf['san'], bf['giu'], bf['cho']), (False, True, 2))
        self.assertEqual(giao_dien.day_cho(self.ld, tld.TK), 0)                                     # Drive chưa sẵn sàng: còn giữ
        with open(os.path.join(self.lam, 'Phiếu cân.pdf'), 'wb') as f:
            f.write(b'da co')
        self.ld.co_the_bat_dau(tld.TK)                                                              # Drive sẵn sàng
        self.assertEqual(giao_dien.day_cho(self.ld, tld.TK), 2)
        self.assertEqual(self.doc(self.lam, 'Phiếu cân.pdf'), b'da co')                             # file có sẵn trên Drive còn nguyên
        self.assertEqual(sorted(os.listdir(self.lam)), ['Phiếu cân (2).pdf', 'Phiếu cân (3).pdf', 'Phiếu cân.pdf'])
        self.assertEqual({self.doc(self.lam, 'Phiếu cân (2).pdf'), self.doc(self.lam, 'Phiếu cân (3).pdf')}, {b'ban 1', b'ban 2'})
        self.assertEqual((giao_dien.ds_cho(self.ld), os.listdir(os.path.join(giao_dien.cho_drive(self.ld), 'lam'))), ([], []))   # dọn cả thư mục mã
        self.assertEqual(giao_dien.trang_thai_chung(tld.TK)['tram']['bo_file'], {'san': True})
        self.assertEqual([x['tt'] for x in giao_dien.UP_DRIVE], ['xong', 'xong'])
        self.assertEqual(len([l for _g, _a, l in giao_dien.NHAT if l.startswith('Drive đã sẵn sàng: đã bỏ file')]), 2)
        self.assertEqual(len(os.listdir(os.path.join(self.nha, '_hop-thu', 'bo-file'))), 2)        # báo máy chủ kéo ngay như lượt thường

    def test_gui_duyet_vao_cho_duyet(self):
        self.assertEqual(self.up('Hợp đồng.pdf', duyet=True)['tt'], 'cho-drive')
        self.ld.co_the_bat_dau(tld.TK)
        cho = os.path.join(os.path.dirname(self.lam), gui_duyet.CHO)
        os.rename(cho, cho + '-tam')
        self.assertEqual(giao_dien.day_cho(self.ld, tld.TK), 0)          # chưa có ngăn Chờ duyệt: giữ lại, không tạo thư mục trên Drive
        self.assertEqual((len(giao_dien.ds_cho(self.ld)), os.path.exists(cho)), (1, False))
        os.rename(cho + '-tam', cho)
        self.assertEqual(giao_dien.day_cho(self.ld, tld.TK), 1)
        self.assertEqual((os.listdir(cho), os.listdir(self.lam)), (['Hợp đồng.pdf'], []))

    def test_vong_va_gioi_han(self):
        with mock.patch.object(self.ld, 'cho_trang') as nhanh:
            giao_dien.vong_cho(self.ld, lambda: tld.TK, mot_lan=True)        # hàng chờ trống: không làm gì
            self.assertFalse(nhanh.called)
            with mock.patch.object(giao_dien, 'CHO_TOI_DA', 1):
                self.assertEqual(self.up('a.pdf')['tt'], 'cho-drive')
                self.assertIn('Đã giữ 1 file', self.up('b.pdf')['loi'])
            with mock.patch.object(giao_dien, 'CHO_TONG', 12):                    # tổng dung lượng cũng có trần
                self.assertIn('Đã giữ 1 file', self.up('b.pdf', b'12345')['loi'])
            self.assertIn('rỗng', self.up('c.pdf', b'')['loi'])                 # lỗi của file thì nói rõ
            self.ld.co_the_bat_dau(tld.TK)
            giao_dien.vong_cho(self.ld, lambda: tld.TK, mot_lan=True)
            self.assertTrue(nhanh.called)
        self.assertEqual((os.listdir(self.lam), giao_dien.ds_cho(self.ld)), (['a.pdf'], []))

    def test_ban_ke_toan_khong_giu(self):
        self.tk[0] = {'quyen': ['ke-toan']}
        self.assertEqual(self.up('a.pdf'), {'loi': giao_dien.CHUA_DRIVE, 'cho': True})
        self.assertEqual(giao_dien.ds_cho(self.ld), [])


class Trang(unittest.TestCase):
    def doc(self, *p):
        with open(os.path.join(GOC, 'van-phong', 'src', 'ban-viec', *p), encoding='utf-8') as f:
            return f.read()

    def test_trang_nhan_file_o_moi_man(self):
        vo = self.doc('vo.js')
        self.assertNotIn("e.dataTransfer.dropEffect='none'}}));", vo)        # không còn bỏ qua im lặng mọi lần thả
        self.assertIn('voThaFile(', vo)
        self.assertIn("r.tt==='cho-drive'", vo)
        self.assertIn("ten:'ky-nang',nhan:'Kỹ năng của trợ lý',them:true,thu:30,luon:true", self.doc('man', 'ky-nang.js'))   # mở được khi đang ở Chuẩn bị máy
        self.assertIn('href="#/man/ky-nang"', self.doc('man', 'cai-dat.js'))
        chinh = self.doc('man', 'chinh.js')
        self.assertIn('bf.san===false&&!bf.giu', chinh)
        self.assertIn("r.tt==='cho-drive'", chinh)


if __name__ == '__main__':
    unittest.main()
