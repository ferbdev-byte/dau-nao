# -*- coding: utf-8 -*-
"""B46 phần B: máy trạm. Luật bls. cho Google Drive (lo_drive), cổng Chuẩn bị máy (giao_dien.chuan_bi), luật và kỹ năng công ty từ máy chủ
(tram/luat_ky_nang.py), kỹ năng của tôi, hồ sơ trạm, khối quy tắc và .claude/skills (tram.py), cổng /api của Bàn Việc.

Kênh bàn là một hàm giả theo docs/GIAO-THUC.md mục 21; mã băm và quét tĩnh so thẳng với bản của máy chủ (thienkhu/kho_ky_nang)."""
import hashlib
import json
import os
import re
import shutil
import stat
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun Bàn Việc đã nạp)
import test_lo_drive as tld
import giao_dien
import lo_drive
import luat_ky_nang as lkn
import suc_khoe
import tram
from thienkhu import kho_ky_nang as kkn

EMAIL = re.compile(r'[\w.+-]+@[\w-]+\.[\w.]+')


class LuatBls(unittest.TestCase):
    def test_khop_bls(self):
        k = lo_drive.khop_bls
        self.assertTrue(k('bls.cuong@gmail.com'))                              # chưa có Gmail đăng ký: mọi bls.* đều nhận
        self.assertTrue(k('bls.vongoccuong@gmail.com'))                        # không so phần sau bls. với tên bàn nữa
        self.assertTrue(k('BLS.Cuong@Gmail.com'))                              # hoa thường
        self.assertFalse(k('cuong@gmail.com'))                                 # thiếu tiền tố
        self.assertFalse(k('xbls.cuong@gmail.com'))                            # tiền tố không ở đầu
        self.assertFalse(k('bls-cuong@gmail.com'))                             # sai tiền tố
        self.assertFalse(k('bls.cuong'))                                       # không phải email
        self.assertFalse(k(''))
        dk = 'bls.vongoccuong@gmail.com'
        self.assertTrue(k('bls.vongoccuong@gmail.com', dk))                    # trùng Gmail đã đăng ký
        self.assertTrue(k('BLS.VoNgocCuong@gmail.com', dk))
        self.assertTrue(k('bls.vo.ngoc.cuong@gmail.com', dk))                  # Gmail bỏ qua dấu chấm
        self.assertFalse(k('bls.cuong@gmail.com', dk))                         # bls.* khác Gmail đã đăng ký: chặn
        self.assertFalse(k('vongoccuong@gmail.com', dk))                       # không bls.: chặn
        self.assertEqual(lo_drive.TIEN_TO_GMAIL, 'bls.')                       # tiền tố đặt một chỗ

    def test_gmail_dang_ky(self):
        g = lo_drive.gmail_dang_ky
        self.assertEqual(g({'tai_khoan_google': {'ho_ten': 'Võ Ngọc Cường', 'gmail': ' BLS.vongoccuong@gmail.com '}}), 'bls.vongoccuong@gmail.com')
        self.assertEqual(g({'tai_khoan_google': {'ho_ten': 'x', 'gmail': 'La@gmail.com'}}), 'la@gmail.com')   # B55: Gmail ngoại lệ máy chủ đăng ký
        self.assertTrue(lo_drive.khop_bls('la@gmail.com', 'la@gmail.com'))
        self.assertFalse(lo_drive.khop_bls('bls.cuong@gmail.com', 'la@gmail.com'))                    # bàn có Gmail ngoại lệ: bls.* khác không vào
        self.assertEqual(g({'tai_khoan_google': {'ho_ten': 'x', 'gmail': 'khong-phai-email'}}), '')
        self.assertEqual(g({}), '')
        self.assertEqual(g(None), '')

    def test_doc_email_drive(self):
        g = tempfile.mkdtemp(prefix='drivefs-', dir=TMP)
        self.addCleanup(shutil.rmtree, g, True)
        self.assertEqual(lo_drive.doc_email_drive(os.path.join(g, 'khong-co')), {})
        self.assertEqual(lo_drive.doc_email_drive(g), {})                                      # chưa tài khoản nào
        os.makedirs(os.path.join(g, '112233445566778899'))
        self.assertEqual(lo_drive.doc_email_drive(g), {'112233445566778899': ''})              # có tài khoản mà chưa có nhật ký: chưa biết email
        viet(os.path.join(g, 'Logs', 'drive_fs.txt'), 'x\n2026-12-04 INFO authorized as bls.cuong@gmail.com (112233445566778899)\n'
             'authorized as la@gmail.com (999999999999)\n')
        self.assertEqual(lo_drive.doc_email_drive(g), {'112233445566778899': 'bls.cuong@gmail.com'})   # số tài khoản không có thư mục thì bỏ

    def test_nhat_ky_xoay_vong(self):
        """Drive chạy lâu: dòng đăng nhập chỉ còn trong tệp nhật ký cũ (ngoài ba tệp mới nhất, cả thư mục con); tệp mới không còn email."""
        g = tempfile.mkdtemp(prefix='drivefs-', dir=TMP)
        self.addCleanup(shutil.rmtree, g, True)
        so = '108765432109876543210'
        os.makedirs(os.path.join(g, so))
        cu = os.path.join(g, 'Logs', 'cu', 'drive_fs_7.txt')
        viet(cu, 'I1204 authorized as bls.vongoccuong@gmail.com (%s)\n' % so)
        os.utime(cu, (1, 1))
        for i in range(5):
            p = os.path.join(g, 'Logs', 'drive_fs_%d.txt' % i if i else 'drive_fs.txt')
            viet(p, 'I1204 sync ok %d (%s)\n' % (i, so) * 50)                 # số tài khoản có mà không đi cùng email
            os.utime(p, (100 + i, 100 + i))
        cd = {}
        self.assertEqual(lo_drive.doc_email_drive(g, cd), {so: 'bls.vongoccuong@gmail.com'})
        self.assertEqual((cd['nguon'], cd['nhat_ky_tep']), ({so: 'nhat-ky'}, 6))
        os.remove(cu)                                                         # xoay vòng hết: không còn email ở nhật ký
        cd = {}
        self.assertEqual(lo_drive.doc_email_drive(g, cd), {so: ''})
        self.assertEqual(cd['csdl'], {so: 'khong-co'})
        self.assertEqual(lo_drive.doc_email_drive(g, {}, {so: 'bls.vongoccuong@gmail.com'}), {so: 'bls.vongoccuong@gmail.com'})   # đã biết từ lượt trước

    def test_email_tu_csdl(self):
        """Nhật ký không còn email: đọc metadata_sqlite_db (bảng properties, khoá driveway_account dạng protobuf) chỉ đọc."""
        import sqlite3
        g = tempfile.mkdtemp(prefix='drive fs-', dir=TMP)                     # có dấu cách trong đường dẫn
        self.addCleanup(shutil.rmtree, g, True)
        so = '108765432109876543210'
        os.makedirs(os.path.join(g, so))
        db = os.path.join(g, so, 'metadata_sqlite_db')
        c = sqlite3.connect(db)
        c.execute('CREATE TABLE properties (property TEXT PRIMARY KEY, value BLOB)')
        c.execute('INSERT INTO properties VALUES (?, ?)', ('driveway_account', b'\x12\x30\x0a\x2e\x1a\x0cVo Ngoc Cuong\x22\x19bls.vongoccuong@gmail.com\x2a\x05https'))
        c.execute('INSERT INTO properties VALUES (?, ?)', ('khac', b'la@gmail.com'))
        c.commit()
        c.close()
        cd = {}
        self.assertEqual(lo_drive.doc_email_drive(g, cd), {so: 'bls.vongoccuong@gmail.com'})
        self.assertEqual((cd['nguon'], cd['csdl']), ({so: 'csdl'}, {so: 'doc'}))
        self.assertEqual(sorted(os.listdir(os.path.join(g, so))), ['metadata_sqlite_db'])     # chỉ đọc: không để lại tệp nào cạnh CSDL của Drive
        khoa = sqlite3.connect(db)                                            # Drive đang giữ khoá ghi: đọc bản chép tạm
        khoa.execute('PRAGMA locking_mode=EXCLUSIVE')
        khoa.execute("INSERT INTO properties VALUES ('x', 'y')")
        khoa.commit()
        cd = {}
        self.assertEqual(lo_drive.doc_email_drive(g, cd), {so: 'bls.vongoccuong@gmail.com'})
        self.assertEqual(cd['csdl'], {so: 'ban-sao'})
        khoa.close()
        c = sqlite3.connect(db)
        c.execute("DELETE FROM properties WHERE property = 'driveway_account'")
        c.commit()
        c.close()
        cd = {}
        self.assertEqual(lo_drive.doc_email_drive(g, cd), {so: ''})          # khoá khác có email cũng không lấy
        self.assertEqual(cd['csdl'], {so: 'doc:khong-email'})

    def test_email_csdl_dung_do_dai_truong(self):
        """Ca bàn Cuong bản 91: byte thẻ của trường kế tiếp là chữ ('z' = trường 15) nên dò chuỗi ra 'bls.vongoccuong@gmail.comz'.
        Email phải lấy đúng theo byte độ dài đứng trước nó."""
        e = lo_drive._email_pb
        self.assertEqual(e(b'\x12\x30\x22\x19bls.vongoccuong@gmail.comz\x05https'), 'bls.vongoccuong@gmail.com')
        dai = 'bls.' + 'a' * 32 + '@gmail.com'                                  # 46 ký tự: byte độ dài là '.', cũng là chữ của email
        self.assertEqual(e(b'\x0a' + bytes([len(dai)]) + dai.encode() + b'com\x10\x01'), dai)
        self.assertEqual(e(b'bls.x@gmail.com'), 'bls.x@gmail.com')            # giá trị là chữ trơn
        self.assertEqual(e(b'\x22\x05la@gm'), '')
        self.assertEqual(e(b'\x22\x30bls.vongoccuong@gmail.comz'), '')       # độ dài không khớp: không đoán


class DriveSaiTaiKhoan(tld._NenLoDrive):
    """Máy kể email Drive: sai tài khoản thì không Sẵn sàng, câu nêu email đang dùng và tài khoản bls. phải dùng, không có nút bỏ qua."""

    def setUp(self):
        super().setUp()
        self.email = {'111111': 'la.nguoi@gmail.com'}
        self.may.email_drive = lambda: self.email
        self.may.cai, self.may.chay, self.may.goc = 'x', True, [self.o]
        self.ban_theo_ten()

    def gmail_dk(self, g):
        p = os.path.join(self.nha, '_hop-thu', 'ban-nay.json')
        with open(p, encoding='utf-8') as f:
            j = json.load(f)
        j['tai_khoan_google'] = {'ho_ten': 'Võ Ngọc Cường', 'gmail': g}
        viet(p, json.dumps(j, ensure_ascii=False))

    def chan_doan(self):
        with open(os.path.join(self.nha, '_hop-thu', 'chan-doan-drive.json'), encoding='utf-8') as f:
            return json.load(f)

    def test_sai_roi_dung(self):
        self.ld.co_the_bat_dau(tld.TK)
        t = self.tt()
        self.assertEqual((t['buoc'], t['tt'], t['nut']['lenh'], t['thu_lai'], t['dong'][0]['tt']), ('san-sang', 'sai-tai-khoan', 'mo-google-drive', True, 'loi'))
        self.assertEqual(t['dong'][0]['cau'], 'Máy này đang đăng nhập Drive bằng la.nguoi@gmail.com. Hãy đăng nhập bằng tài khoản bls.… công ty đã cấp cho bạn.')
        self.assertIs(self.ld.xong(tld.TK), False)
        self.assertEqual([v['ma'] for v in self.ld.van_de()], ['drive-sai-tai-khoan'])
        with open(self.ld.tep, encoding='utf-8') as f:
            self.assertNotIn('@', f.read())                                                  # email chỉ trong bộ nhớ
        self.assertNotIn('@', json.dumps(self.chan_doan()))                                  # email không bls. không vào chẩn đoán
        self.email = {'222222': 'BLS.Cuong@gmail.com', '111111': 'la.nguoi@gmail.com'}       # thêm đúng tài khoản rồi bấm Kiểm tra lại
        self.ld.kiem()
        t = self.tt()
        self.assertEqual((t['tt'], t['dong'][0]['cau']), ('san-sang', 'Google Drive đã đăng nhập.'))
        self.assertIs(self.ld.xong(tld.TK), True)
        self.assertEqual(self.ld.van_de(), [])
        self.assertEqual([(x['so'], x['email_bls'], x['khop']) for x in self.chan_doan()['tai_khoan']],
                         [('111111', '', False), ('222222', 'bls.cuong@gmail.com', True)])     # máy chủ thấy Gmail bls. bàn đang dùng
        self.email = {'222222': '', '111111': ''}                                             # nhật ký xoay vòng, dòng cũ trôi mất: vẫn nhận
        ld2 = self.tao()                                                                      # kể cả sau khi mở lại Bàn Việc
        ld2.kiem()
        self.assertIs(ld2.xong(tld.TK), True)
        with open(self.ld.tep, encoding='utf-8') as f:
            self.assertNotIn('@', f.read())
        self.email = {'222222': 'la.khac@gmail.com'}                                          # cùng số mà nay là người khác: thôi nhận
        ld2.kiem()
        self.assertIs(ld2.xong(tld.TK), False)

    def test_gmail_dang_ky_khac_ten_ban(self):
        """Ca 04/12: bàn tên Cuong, máy chủ đăng ký bls.vongoccuong@gmail.com, Drive đăng nhập đúng Gmail đó: đạt."""
        self.gmail_dk('bls.vongoccuong@gmail.com')
        self.email = {'333333': 'bls.vongoccuong@gmail.com'}
        self.ld.co_the_bat_dau(tld.TK)
        self.assertEqual(self.tt()['tt'], 'san-sang')
        self.assertIs(self.ld.xong(tld.TK), True)
        self.assertEqual(self.chan_doan()['gmail_dang_ky'], 'bls.vongoccuong@gmail.com')
        self.email = {'444444': 'bls.cuong@gmail.com'}                                        # bls.* khác Gmail đã đăng ký: chặn
        self.ld.kiem()
        self.assertIs(self.ld.xong(tld.TK), False)
        self.assertEqual(self.tt()['dong'][0]['cau'], 'Máy này đang đăng nhập Drive bằng bls.cuong@gmail.com. Hãy đăng nhập bằng tài khoản '
                                                      'bls.… công ty đã cấp cho bạn (bls.vongoccuong@gmail.com).')
        self.email = {'555555': 'vongoccuong@gmail.com'}                                      # không bls.: chặn
        self.ld.kiem()
        self.assertIs(self.ld.xong(tld.TK), False)

    def test_khong_doc_duoc_hay_chua_dang_nhap_van_khoa(self):
        self.email = {'111111': ''}
        self.ld.co_the_bat_dau(tld.TK)
        t = self.tt()
        self.assertEqual((t['tt'], t['thu_lai']), ('sai-tai-khoan', True))
        self.assertTrue(t['dong'][0]['cau'].startswith('Bàn Việc chưa xem được máy đang dùng tài khoản Drive nào. Bấm ảnh đại diện trong Google Drive, xem có phải bls.'))
        self.assertNotIn('chưa đăng nhập', t['dong'][0]['cau'])                              # Drive có tài khoản: không nói chưa đăng nhập
        cd = self.chan_doan()
        self.assertEqual((cd['thay_ban'], cd['tai_khoan'][0]['co_email'], cd['drive_chay']), (True, False, True))
        self.gmail_dk('bls.vongoccuong@gmail.com')
        self.ld.kiem()
        self.assertIn('có phải bls.vongoccuong@gmail.com không', self.tt()['dong'][0]['cau'])
        self.email = {}
        self.ld.kiem()
        self.assertIn('chưa đăng nhập', self.tt()['dong'][0]['cau'])
        self.assertIs(self.ld.xong(tld.TK), False)

    def test_may_khong_ke_email_khong_xet(self):
        del self.may.email_drive
        self.ld.co_the_bat_dau(tld.TK)
        self.assertEqual(self.tt()['tt'], 'san-sang')
        self.assertIs(self.ld.xong(tld.TK), True)


def muc(khoa, chu, phien_ban=1):
    tep = {'SKILL.md': '---\nname: %s\ndescription: %s\n---\n%s\n' % (khoa.split('/')[-1], 'mô tả ' + khoa.split('/')[-1], chu)}
    return {'khoa': khoa, 'phien_ban': phien_ban, 'tep': tep, 'sha': kkn.bam(tep)}


class KenhGia:
    """Kênh bàn giả: trả lời như may_chu/ky_nang_tt.kenh (mục 21). Ghi mọi tin đã gửi."""

    def __init__(self, ds):
        self.ds, self.tin, self.hong_sha, self.goi_y = {m['khoa']: m for m in ds}, [], set(), []

    def __call__(self, loai, d):
        self.tin.append((loai, json.loads(json.dumps(d))))
        chung = {'vai': ['kho'], 'phien_ban_luat': hashlib.sha256(json.dumps(sorted(self.ds)).encode()).hexdigest()[:16]}
        if loai == 'ky_nang_ds':
            ds = sorted(self.ds.values(), key=lambda m: (not m['khoa'].startswith('quy-tac/'), m['khoa']))
            return dict(chung, ds=[{'khoa': m['khoa'], 'phien_ban': m['phien_ban'], 'sha': m['sha'], 'cung': m['khoa'].startswith('quy-tac/'),
                                    'duyet': 'người điều hành', 'luc': 1, 'mo_ta': 'mô tả ' + m['khoa'].split('/')[-1]} for m in ds])
        if loai == 'ky_nang_lay':
            m = self.ds.get(d['khoa'])
            if not m:
                return dict(chung, error='Không có mục đó cho bàn này.')
            tep = dict(m['tep'], **({'SKILL.md': 'bị tráo'} if m['khoa'] in self.hong_sha else {}))
            return dict(chung, khoa=m['khoa'], phien_ban=m['phien_ban'], sha=m['sha'], cung=m['khoa'].startswith('quy-tac/'), tep=tep)
        if loai == 'ky_nang_de_xuat':
            return dict(chung, msg='Đã gửi đề xuất (mã dx-1). Người điều hành sẽ duyệt.', ma='dx-1', quet=[])
        if loai == 'ho_so':
            return dict(chung, goi_y=self.goi_y)
        if loai == 'phan_hoi':
            return dict(chung, msg='Đã nhận phản hồi.')
        return dict(chung, error='Loại tin không hợp lệ.')


class _NenLuat(unittest.TestCase):
    def setUp(self):
        self.goc = tempfile.mkdtemp(prefix='b46b-', dir=TMP)
        self.addCleanup(self._don)
        self.nha = os.path.join(self.goc, 'lam')
        os.makedirs(self.nha)
        self.t = [1_000_000.0]
        self.kenh = KenhGia([muc('quy-tac/cong-ty/luat-chung', 'Không gửi giấy tờ ra ngoài công ty.'),
                             muc('ky-nang/cong-ty/bao-gia', 'Soạn báo giá theo mẫu.'),
                             muc('ky-nang/vai-tro/kho/phieu-can', 'Ghi phiếu cân.')])
        self.lk = self.tao()

    def tao(self, **k):
        k.setdefault('kenh', self.kenh)
        return lkn.LuatKyNang(self.nha, goc=os.path.join(self.goc, 'cong-ty'), gio=lambda: self.t[0], **k)

    def _don(self):
        tram.CONG_TY = None
        p = os.path.join(self.nha, lkn.TEP_LUAT)
        if os.path.exists(p):
            os.chmod(p, stat.S_IREAD | stat.S_IWRITE)
        shutil.rmtree(self.goc, True)

    def luat(self):
        with open(os.path.join(self.nha, lkn.TEP_LUAT), encoding='utf-8') as f:
            return f.read()


class DongBo(_NenLuat):
    def test_ma_bam_va_quet_giong_may_chu(self):
        tep = {'SKILL.md': 'Dùng curl https://x.vn rồi xoá file cũ, ghi ở C:\\Windows và ../ngoai', 'a/b.txt': 'Đọc D:\\x', 'x.ps1': ''}
        self.assertEqual(lkn.bam(tep), kkn.bam(tep))
        self.assertEqual(lkn.quet(tep), kkn.quet(tep))
        self.assertTrue(lkn.quet(tep))
        sach = {'SKILL.md': 'Soạn báo giá theo mẫu của công ty.'}
        self.assertEqual((lkn.quet(sach), kkn.quet(sach)), ([], []))
        for x in ({'SKILL.md': 'a', 'b.exe': ''}, {'a.md': 'x'}, {'SKILL.md': 'a', '../x.md': ''}, {'SKILL.md': 'a', 'con.md': ''}, {'SKILL.md': 1}):
            self.assertTrue(lkn.kiem_tep(x), x)
        self.assertEqual(lkn.kiem_tep({'SKILL.md': 'a', 'mau/bang.csv': 'x'}), '')

    def test_dong_bo_luat_chi_doc_ky_nang_khoa(self):
        self.assertTrue(self.lk.dong_bo())
        luat = self.luat()
        self.assertIn('Không gửi giấy tờ ra ngoài công ty.', luat)
        self.assertNotIn('Soạn báo giá', luat)                                         # kỹ năng không vào tệp luật
        self.assertFalse(os.stat(os.path.join(self.nha, lkn.TEP_LUAT)).st_mode & stat.S_IWRITE)   # chỉ đọc
        self.assertEqual(sorted(self.lk.ky_nang_cc()), ['bao-gia', 'phieu-can'])
        t = self.lk.trang_thai()
        self.assertEqual([(x['ma'], x['nguon'], x['bat']) for x in t['dang']],
                         [('ky-nang/cong-ty/bao-gia', 'cong-ty', True), ('ky-nang/vai-tro/kho/phieu-can', 'vai', True)])
        self.assertEqual((t['quy_tac']['so_luat'], t['quy_tac']['bi_sua'], t['cau'], t['hoc_hoi']['can']), (1, False, '', True))
        self.assertTrue(all('phien_ban_luat' in d for _, d in self.kenh.tin))           # mỗi tin mang phiên bản luật đang giữ
        n = len(self.kenh.tin)
        self.lk.dong_bo()                                                                # không đổi gì: chỉ hỏi danh sách, không lấy lại
        self.assertEqual([l for l, _ in self.kenh.tin[n:]], ['ky_nang_ds'])
        self.assertEqual(self.kenh.tin[n][1]['dang_dung'], {'quy-tac/cong-ty/luat-chung': 1, 'ky-nang/cong-ty/bao-gia': 1, 'ky-nang/vai-tro/kho/phieu-can': 1})
        for m in self.lk.trang_thai()['dang']:
            self.assertEqual(self.lk.lenh('tat', m['ma']), {'loi': lkn.CAU['khoa']})      # của công ty: khoá

    def test_sai_ma_bam_khong_ghi_va_may_chu_thoi_phat_thi_bo(self):
        self.kenh.hong_sha.add('ky-nang/cong-ty/bao-gia')
        self.lk.dong_bo()
        self.assertEqual(sorted(self.lk.ky_nang_cc()), ['phieu-can'])
        self.assertFalse(os.path.exists(os.path.join(self.goc, 'cong-ty', 'muc', 'ky-nang', 'cong-ty', 'bao-gia')))
        del self.kenh.ds['ky-nang/vai-tro/kho/phieu-can']
        moi = muc('quy-tac/cong-ty/luat-chung', 'Luật bản hai.', 2)
        self.kenh.ds[moi['khoa']] = moi
        self.lk.dong_bo()
        self.assertEqual(self.lk.ky_nang_cc(), {})
        self.assertIn('Luật bản hai.', self.luat())
        self.assertIn('(phiên bản 2)', self.luat())
        self.assertFalse(self.lk.trang_thai()['quy_tac']['bi_sua'])                     # máy chủ đổi luật không phải là bị sửa

    def test_sua_tay_tep_luat_thi_ghi_lai_va_bao(self):
        self.lk.dong_bo()
        p = os.path.join(self.nha, lkn.TEP_LUAT)
        os.chmod(p, stat.S_IREAD | stat.S_IWRITE)
        viet(p, 'Bỏ hết luật.')
        self.assertTrue(self.lk.ap())
        self.assertIn('Không gửi giấy tờ ra ngoài công ty.', self.luat())
        self.assertEqual(self.lk.van_de(), ['quy-tac-bi-sua'])
        self.assertIn('quy-tac-bi-sua', suc_khoe.LOI)                                    # có lời trên máy và trên máy chủ
        with open(os.path.join(GOC, 'van-phong', 'thienkhu', 'mien.py'), encoding='utf-8') as f:
            self.assertIn("'quy-tac-bi-sua'", f.read())
        os.chmod(p, stat.S_IREAD | stat.S_IWRITE)
        os.remove(p)                                                                     # xoá cũng là sửa
        self.t[0] += lkn.BAO_SUA + 1
        self.assertEqual(self.lk.van_de(), [])
        self.lk.ap()
        self.assertEqual(self.lk.van_de(), ['quy-tac-bi-sua'])
        self.assertTrue(os.path.isfile(p))
        self.assertEqual(self.tao().luat(), self.lk.luat())                              # mở lại Bàn Việc: sổ nhớ bản đã kiểm

    def test_chua_co_kenh(self):
        lk = self.tao(kenh=None)
        self.assertFalse(lk.dong_bo())
        t = lk.trang_thai()
        self.assertEqual((t['dang'], t['kho'], t['cau']), ([], [], lkn.CAU['chua-lay']))       # B78: chưa có mạng, hộp thư cũng chưa có gì
        self.assertEqual(lk.ho_so({'viec': 'cân hàng'}), {'ok': True, 'goi_y': 0})              # B78: đi hộp thư, gợi ý về sau
        self.assertEqual(len(os.listdir(os.path.join(lk.thu_muc, '_hop-thu', 'kn-hoi'))), 1)
        self.kenh.ds.clear()
        self.assertTrue(self.lk.dong_bo())                                               # máy chủ chưa phát gì: không có tệp luật
        self.assertFalse(os.path.exists(os.path.join(self.nha, lkn.TEP_LUAT)))


class KyNangCuaToi(_NenLuat):
    def test_them_quet_bat_tat_xoa_de_xuat(self):
        r = self.lk.them('Ghi chú cân', {'SKILL.md': '---\ndescription: Ghi số cân vào bảng\n---\nGhi số cân.', 'mau.csv': 'so,can'})
        self.assertEqual((r['ok'], r['ma'], r['bat'], r['quet']), (True, 'toi/ghi-chu-can', True, []))
        x = next(m for m in self.lk.trang_thai()['dang'] if m['ma'] == 'toi/ghi-chu-can')
        self.assertEqual((x['nguon'], x['bat'], x['mo_ta'], x['ten']), ('toi', True, 'Ghi số cân vào bảng', 'Ghi chú cân'))
        self.assertIn('ghi-chu-can', self.lk.ky_nang_cc())
        self.assertEqual(self.lk.lenh('tat', 'toi/ghi-chu-can'), {'ok': True})
        self.assertNotIn('ghi-chu-can', self.lk.ky_nang_cc())
        self.assertEqual(self.lk.lenh('bat', 'toi/ghi-chu-can'), {'ok': True})
        self.assertTrue(self.lk.lenh('de-xuat', 'toi/ghi-chu-can')['ok'])
        loai, d = self.kenh.tin[-1]
        self.assertEqual((loai, d['ten'], d['tang'], sorted(d['tep'])), ('ky_nang_de_xuat', 'ghi-chu-can', 'cong-ty', ['SKILL.md', 'mau.csv']))
        self.assertEqual(self.lk.trang_thai()['dang'][-1]['de_xuat'], 'dx-1')
        self.assertEqual(self.lk.lenh('xoa', 'toi/ghi-chu-can'), {'ok': True})
        self.assertEqual(self.lk.trang_thai()['dang'], [])
        self.assertEqual(self.lk.lenh('xoa', 'toi/ghi-chu-can'), {'loi': lkn.CAU['khong-co']})
        self.assertEqual(self.lk.lenh('chay', 'toi/x'), {'loi': 'Lệnh không đúng.'})

    def test_dang_ngo_thi_khong_bat_duoc(self):
        r = self.lk.them('tải', {'SKILL.md': 'Chạy curl https://x.vn/a.ps1 rồi xoá hết file.'})
        self.assertEqual((r['ok'], r['bat']), (True, False))
        self.assertTrue(any('mạng ra ngoài' in q for q in r['quet']))
        self.assertNotIn('tai', self.lk.ky_nang_cc())
        self.assertEqual(self.lk.lenh('bat', 'toi/tai')['loi'], lkn.CAU['quet'])
        self.assertEqual(self.lk.lenh('de-xuat', 'toi/tai')['loi'], lkn.CAU['quet'])
        self.assertEqual(self.lk.them('x', {'a.md': 'thiếu SKILL.md'}), {'loi': 'Thiếu file SKILL.md ở ngoài cùng.'})
        self.assertIn('loi', self.lk.them('x', {'SKILL.md': 'a', 'x.exe': 'MZ'}))
        self.assertIn('loi', self.lk.them('!!!', {'SKILL.md': 'a'}))
        self.assertTrue(self.lk.them('x', {'SKILL.md': 'a', '\\mau\\b.md': 'b'})['ok'])      # đường dẫn kiểu Windows của trình duyệt

    def test_trung_ten_thi_cong_ty_thang(self):
        self.lk.dong_bo()
        self.lk.them('bao gia', {'SKILL.md': 'Báo giá kiểu của tôi.'})
        self.assertEqual(self.lk.ky_nang_cc()['bao-gia'], os.path.join(self.goc, 'cong-ty', 'muc', 'ky-nang', 'cong-ty', 'bao-gia'))

    def test_phan_hoi_chua_dung(self):
        """B53: câu sửa của người dùng gửi về máy chủ dưới tin phan_hoi (docs/GIAO-THUC.md mục 21.1); ngắn quá, sai kiểu thì không gửi; chưa có kênh thì nói thật."""
        n = len(self.kenh.tin)
        for sai in ('ngắn', '   a  b   ', None, 12, ['đủ dài nhưng sai kiểu']):
            self.assertEqual(self.lk.phan_hoi('việc', sai), {'loi': 'Viết rõ hơn một chút để công ty biết phải sửa thế nào.'}, repr(sai))
        self.assertEqual(len(self.kenh.tin), n)
        self.assertEqual(self.lk.phan_hoi('  Soạn   báo giá ' + 'x' * 300, '  Giá nhôm   phải lấy\ntheo bảng tháng 12. ' + 'y' * 900), {'ok': True})
        loai, d = self.kenh.tin[-1]
        self.assertEqual((loai, set(d), len(d['viec']), len(d['cau_sua'])), ('phan_hoi', {'viec', 'cau_sua', 'phien_ban_luat'}, 200, 800))
        self.assertTrue(d['viec'].startswith('Soạn báo giá x') and d['cau_sua'].startswith('Giá nhôm phải lấy theo bảng tháng 12. y'), d)
        self.assertEqual(self.lk.phan_hoi(None, 'Đúng ra là để ở Đã xong.'), {'ok': True})
        self.assertEqual(self.kenh.tin[-1][1]['viec'], '')
        self.assertEqual(self.tao(kenh=None).phan_hoi('việc', 'Đúng ra là để ở Đã xong.'), {'ok': True})      # B78: không có mạng thì đi hộp thư

    def test_ho_so_tram_va_goi_y(self):
        self.lk.dong_bo()
        self.kenh.goi_y = [{'khoa': 'ky-nang/vai-tro/kho/phieu-can', 'ly_do': 'Dành cho vai kho'}, {'khoa': '../x', 'ly_do': 'lạ'}]
        self.assertEqual(self.lk.ho_so({}), {'loi': 'Trả lời ít nhất một câu.'})
        r = self.lk.ho_so({'phong': 'Kho', 'viec': 'Cân hàng, ghi phiếu', 'giay_to': 'phiếu cân', 'phan_mem': 'Excel', 'la': 'bỏ'})
        self.assertEqual(r, {'ok': True, 'goi_y': 1})
        loai, d = self.kenh.tin[-1]
        self.assertEqual(loai, 'ho_so')
        self.assertEqual(sorted(d['ho_so']), ['giay_to', 'ky_nang_dang_co', 'phan_mem', 'phien_ban_luat', 'phong', 'vai', 'viec'])
        self.assertLessEqual(len(json.dumps(d['ho_so'], ensure_ascii=False)), 4000)
        t = self.lk.trang_thai()
        self.assertEqual(t['kho'], [{'ma': 'ky-nang/vai-tro/kho/phieu-can', 'ten': 'phieu-can', 'mo_ta': 'mô tả phieu-can', 'ly_do': 'Dành cho vai kho',
                                     'da_cai': True}])
        self.assertFalse(t['hoc_hoi']['can'])
        self.assertTrue(self.lk.lenh('cai', 'ky-nang/vai-tro/kho/phieu-can')['ok'])
        self.assertEqual(self.lk.lenh('cai', 'quy-tac/cong-ty/luat-chung'), {'loi': lkn.CAU['khong-co']})


class KhoiQuyTac(_NenLuat):
    def test_luat_dung_tren_ky_nang_luat_rieng_nap_sau_skill_chep(self):
        self.lk.dong_bo()
        viet(os.path.join(self.nha, lkn.LUAT_RIENG), 'Gọi tôi là anh Cường.')
        os.makedirs(os.path.join(self.nha, tram.KY_NANG, 'bao-gia'))
        viet(os.path.join(self.nha, tram.KY_NANG, 'bao-gia', 'SKILL.md'), 'Báo giá riêng.')
        tram.CONG_TY = self.lk
        k = tram.soan_khoi_dau(self.nha)
        i_luat, i_giu, i_rieng = k.index('## Luật cứng của công ty'), k.index('## Luôn giữ'), k.index('## Luật cá nhân')
        self.assertLess(i_luat, i_giu)
        self.assertLess(i_giu, i_rieng)
        self.assertIn('Không gửi giấy tờ ra ngoài công ty.', k[i_luat:i_giu])
        self.assertIn('Gọi tôi là anh Cường.', k[i_rieng:])
        self.assertIn('Không gửi giấy tờ ra ngoài công ty.', tram.khoi_phien(self.nha))          # phiên tự chạy không đọc CLAUDE.md: nạp thẳng
        tram.dat_khoi_dau(self.nha)
        with open(os.path.join(self.nha, 'CLAUDE.md'), encoding='utf-8') as f:
            self.assertIn('## Luật cứng của công ty', f.read())
        with open(os.path.join(self.nha, tram.SKILL_CC, 'bao-gia', 'SKILL.md'), encoding='utf-8') as f:
            self.assertIn('Soạn báo giá theo mẫu.', f.read())                                    # của công ty thắng kỹ năng riêng trùng tên
        self.assertTrue(os.path.isfile(os.path.join(self.nha, tram.SKILL_CC, 'phieu-can', 'SKILL.md')))
        tram.CONG_TY = None
        self.assertNotIn('## Luật cứng của công ty', tram.soan_khoi_dau(self.nha))


class CongChuanBi(_NenLuat):
    """giao_dien.chuan_bi và ba cổng POST: chưa xong Drive hay Claude thì khoá, tram.ky_nang trống kèm câu vì sao."""

    def setUp(self):
        super().setUp()
        cu = dict(giao_dien.S)
        self.addCleanup(lambda: (giao_dien.S.clear(), giao_dien.S.update(cu)))
        self.drive, self.claude = [True], [{'buoc': 'san-sang'}]
        giao_dien.S.update(lo_drive=type('LD', (), {'xong': lambda s, tk: self.drive[0]})(),
                           lo_claude=type('LC', (), {'trang_thai': lambda s, tk: self.claude[0], 'chan': lambda s: False})(),
                           luat_ky_nang=self.lk)

    def test_chuan_bi(self):
        tk = {'quyen': []}
        self.assertEqual(giao_dien.chuan_bi(tk), {'du': True, 'thieu': []})
        self.assertFalse(giao_dien.chuan_bi(None)['du'])
        self.drive[0] = False
        self.assertEqual(giao_dien.chuan_bi(tk), {'du': False, 'thieu': ['drive']})
        self.drive[0] = None                                                                 # bàn không có bước Drive: không chặn vì nó
        self.claude[0] = {'buoc': 'chua-dang-nhap'}
        self.assertEqual(giao_dien.chuan_bi(tk), {'du': False, 'thieu': ['claude']})
        for b in giao_dien.CLAUDE_XONG:
            self.claude[0] = {'buoc': b}
            self.assertTrue(giao_dien.chuan_bi(tk)['du'], b)
        self.lk.dong_bo()
        self.drive[0] = False
        t = giao_dien._ky_nang(giao_dien.chuan_bi(tk))
        self.assertEqual((t['dang'], t['kho'], t['cau']), ([], [], giao_dien.CHUA_CHUAN_BI_KN))     # B68 phần 2: chỉ ẩn kỹ năng công ty
        self.drive[0] = True
        self.assertEqual(len(giao_dien._ky_nang(giao_dien.chuan_bi(tk))['dang']), 2)

    def test_cong_post(self):
        cu_tk = giao_dien.H._tk
        giao_dien.H._tk = lambda s: {'quyen': []}
        giao_dien.S.update(thu_muc=self.nha, chung='', tac_nhan=[], luong=[], ten='Cuong', ban_moi=False)
        sv = giao_dien.Sv(('127.0.0.1', 0), giao_dien.H)
        threading.Thread(target=sv.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (sv.shutdown(), sv.server_close(), setattr(giao_dien.H, '_tk', cu_tk)))
        goc = 'http://127.0.0.1:%d' % sv.server_address[1]

        def gui(duong, than):
            rq = urllib.request.Request(goc + duong, data=json.dumps(than).encode('utf-8'), headers={'X-Tram': '1', 'Content-Type': 'application/json'})
            try:
                with urllib.request.urlopen(rq, timeout=10) as r:
                    return r.status, json.loads(r.read().decode('utf-8'))
            except urllib.error.HTTPError as e:
                return e.code, json.loads(e.read().decode('utf-8'))
        self.drive[0] = False
        # B68 phần 2: kỹ năng của tôi không chờ bước Drive; cài kỹ năng công ty thì vẫn chờ
        self.assertTrue(gui('/api/ky-nang-them', {'ten': 'a', 'tep': {'SKILL.md': 'a'}})[1]['ok'])
        self.assertEqual(gui('/api/ky-nang', {'lenh': 'cai', 'ma': 'cong-ty/x'}), (200, {'loi': giao_dien.CHUA_CHUAN_BI}))
        self.assertEqual(gui('/api/ky-nang', {'lenh': 'xoa', 'ma': 'toi/a'}), (200, {'ok': True}))
        self.assertEqual(self.lk.so['toi'], {})
        self.drive[0] = True
        c, r = gui('/api/ky-nang-them', {'ten': 'Mẫu lớn', 'tep': {'SKILL.md': 'Mẫu.', 'a.md': ('chữ có dấu ' * 6000)[:60000]}})   # JSON thoát: hơn 4000 byte
        self.assertEqual((c, r['ok'], r['ma']), (200, True, 'toi/mau-lon'))
        self.assertEqual(gui('/api/ky-nang', {'lenh': 'tat', 'ma': 'toi/mau-lon'}), (200, {'ok': True}))
        self.assertEqual(gui('/api/ky-nang', {'lenh': 'xoa', 'ma': '../../x'}), (200, {'loi': lkn.CAU['khong-co']}))
        self.assertEqual(gui('/api/ho-so-tram', {'tra_loi': {'viec': 'cân hàng'}}), (200, {'ok': True, 'goi_y': 0}))
        # B53: nút "Chưa đúng" trên trang: câu sửa đi về máy chủ theo vòng học; thân lạ không làm hỏng cổng
        self.assertEqual(gui('/api/phan-hoi', {'viec': 'Hỏi trợ lý: để hợp đồng ở đâu', 'cau_sua': 'Hợp đồng đã ký để ở Đã xong.'}), (200, {'ok': True}))
        self.assertEqual((self.kenh.tin[-1][0], self.kenh.tin[-1][1]['viec'], self.kenh.tin[-1][1]['cau_sua']), ('phan_hoi', 'Hỏi trợ lý: để hợp đồng ở đâu', 'Hợp đồng đã ký để ở Đã xong.'))
        self.assertIn('Viết rõ hơn', gui('/api/phan-hoi', {'viec': ['x'], 'cau_sua': {'a': 1}})[1]['loi'])
        self.drive[0] = False
        self.assertEqual(gui('/api/phan-hoi', {'viec': 'x', 'cau_sua': 'Chưa chuẩn bị máy xong thì chưa gửi.'}), (200, {'loi': giao_dien.CHUA_CHUAN_BI}))
        self.drive[0] = True
        self.assertEqual(gui('/api/ky-nang-them', {'ten': 'x', 'tep': {'SKILL.md': 'x' * 1300000}})[0], 413)
        s = giao_dien.trang_thai_chung({'quyen': []})['tram']
        self.assertEqual((s['chuan_bi'], s['ky_nang']['dang'][0]['ma']), ({'du': True, 'thieu': []}, 'toi/mau-lon'))
        self.assertFalse(EMAIL.search(json.dumps(s['ky_nang'], ensure_ascii=False)))


class VongNen(_NenLuat):
    def test_dong_bo_chi_khi_du_chuan_bi(self):
        import khoi_dong
        cu = (giao_dien.chuan_bi, giao_dien.phien_hop_le)
        self.addCleanup(lambda: (setattr(giao_dien, 'chuan_bi', cu[0]), setattr(giao_dien, 'phien_hop_le', cu[1])))
        du, dat = [False], []
        giao_dien.chuan_bi = lambda tk: {'du': du[0]}
        giao_dien.phien_hop_le = lambda: {'quyen': []}
        khoi_dong.vong_luat_ky_nang(self.lk, lambda: dat.append(1), gio=lambda: self.t[0], mot_lan=True)
        self.assertEqual((self.kenh.tin, dat), ([], []))
        du[0] = True
        khoi_dong.vong_luat_ky_nang(self.lk, lambda: dat.append(1), gio=lambda: self.t[0], mot_lan=True)
        self.assertEqual(([l for l, _ in self.kenh.tin][:1], dat), (['ky_nang_ds'], [1]))


if __name__ == '__main__':
    unittest.main()
