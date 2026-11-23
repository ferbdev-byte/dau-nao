# -*- coding: utf-8 -*-
"""Phòng Sao Lưu (thienkhu/phong/thu_kho.py, ThuKho._chay_luot): bước làm ngay trước mỗi lượt chép, truoc(), theo
specs/001-ocr-nho-sao-luu/contracts/truoc-chep.md mục 1.
- truoc() trả chuỗi: như cũ, chữ vào trường truoc của mỗi lượt, cắt 200 ký tự.
- truoc() trả (chuỗi, [đường dẫn tính từ gốc kho]): mỗi đường dẫn thêm hai luật bỏ vào bộ lọc của mọi nơi nhận, trước luật phạm vi;
  người điều hành nhận lời có số mục và chuỗi đầy đủ; đường dẫn không hợp lệ (kể cả có khoảng trắng ở đầu hay cuối) bị bỏ qua và ghi lỗi;
  dấu \\ được đổi thành / trước khi kiểm (review vòng 1, NS-1, NS-2); đoạn rỗng hay đoạn '.' là không hợp lệ (review vòng 2, NS-4).
- truoc() ném lỗi: như cũ. Lượt vẫn đạt hay hỏng theo mã thoát của rclone.
truoc() ở đây là bản giả trả đúng kiểu của hợp đồng; truoc_chep() của máy chủ kiểm ở tệp khác.
rclone được giả lập: không chạy rclone thật, không gọi mạng. Chạy riêng: python van-phong/test_server.py test_sao_luu_truoc"""
import shutil
import sys
import tempfile
import threading

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu.phong.thu_kho import ThuKho  # noqa: E402

NOI = ('cloud', 'ngoai')
LOG_DAT = ('2026/11/23 22:00:01 INFO  : Nhan-vien/An/Hop dong 01.docx: Copied (new)\n'
           'Transferred:        1.2 KiB / 1.2 KiB, 100%\nChecks:                 2 / 2, 100%\nTransferred:            1 / 1, 100%\n')
LOG_DAY = '2026/11/23 22:00:05 ERROR : a.docx: Failed to copy: There is not enough space on the disk.\nErrors:                 1\n'
# Lời thất bại thì đóng của contracts/truoc-chep.md mục 2 nối với lời chụp sổ: dài hơn 200 ký tự, để thấy người điều hành nhận đủ chuỗi
CHU_DAI = ('Chưa xếp được chữ nhớ OCR (xem server.log) nên lượt này không chép thư mục chữ nhớ OCR; các hồ sơ khác vẫn chép. Máy chủ tự thử '
           'lại ở lượt sau. Chưa nên bấm Thử khôi phục cho tới khi có một lượt sao lưu không còn lời báo này.; đã chụp sổ mục lục (3 tài liệu)')
LOI_BAO = 'Lượt này không chép %d mục theo bước trước lượt chép: %s'     # contracts/truoc-chep.md mục 1
NHO_REL = 'Luu-tru/_Drive-ban/ocr-nho'


class TruocLuotChep(unittest.TestCase):
    """Một lượt chép ra Google Drive (mã hoá) và ổ ngoài với truoc() cho sẵn. Lệnh chép giả đọc bộ lọc của từng nơi nhận đúng lúc nó chạy."""

    def setUp(self):
        self.goc = tempfile.mkdtemp(dir=TMP)
        self.addCleanup(shutil.rmtree, self.goc, True)
        self.kho = os.path.join(self.goc, 'Kho')
        os.makedirs(os.path.join(self.kho, '_DAU-NAO', 'Nhat-ky'))
        viet(os.path.join(self.kho, 'DIEU-LE.md'), '# Điều lệ thử\nChỉ làm việc giấy tờ.\n')
        viet(os.path.join(self.kho, 'Nhan-vien', 'An', 'Hop dong 01.docx'), 'x' * 50)
        self.log = os.path.join(self.goc, 'rclone', 'backup.log')
        self.st = {'lenh': [], 'loc': {}, 'ma': {'cloud': 0, 'ngoai': 0}, 'log': {}, 'bao': [], 'nhan': [], 'loi': []}

    def chay_chep(self, lenh, het_gio, khi_chay=None):
        self.st['lenh'].append(list(lenh))
        if lenh[1] != 'copy':
            return 0
        key = 'ngoai' if lenh[3].startswith('E:') else 'cloud'
        with open(lenh[lenh.index('--filter-from') + 1], encoding='utf-8') as f:
            self.st['loc'][key] = f.read().splitlines()
        os.makedirs(os.path.dirname(self.log), exist_ok=True)
        with open(self.log, 'a', encoding='utf-8') as f:
            f.write(self.st['log'].get(key, LOG_DAT))
        return self.st['ma'][key]

    def luot(self, truoc, sua=None, chep=True):
        """Chạy một lượt với truoc() cho sẵn và chờ lượt xong hẳn (cả lời gửi người điều hành). sua(tk) đổi ThuKho trước khi chạy;
        chep=False khi bài làm lượt hỏng trước lúc chép. Trả về ThuKho."""
        tk = ThuKho(self.kho, dich=lambda: ('rclone.exe', True, ('E:\\', 'SAOLUU')), nhat_ky=self.log, remote='saoluu',
                    bo_qua=srv.BK_LOC, bo_qua_cloud=srv.BK_LOC_CLOUD, chay=lambda lenh, het_gio: 0, chay_chep=self.chay_chep,
                    bao=lambda loai, chu: self.st['bao'].append(chu), nhan=lambda chu: self.st['nhan'].append(chu),
                    bao_loi=lambda: self.st['loi'].append(sys.exc_info()[0]), so=os.path.join(self.goc, 'sao-luu.json'),
                    noi_thu=os.path.join(self.goc, 'Cho-xoa', 'thu-khoi-phuc'), remote_ma='saoluu-ma',
                    ds_remote=lambda: {'saoluu': 'drive', 'saoluu-ma': 'crypt'}, nhay_cam=srv.sensitive, he_thong=srv.SENS_HE_THONG,
                    truoc=truoc)
        if sua:
            sua(tk)
        co = set(threading.enumerate())
        self.assertIn('Google Drive và ổ ngoài SAOLUU', tk.sao_luu()['msg'])
        for t in threading.enumerate():
            if t not in co and '_chay_luot' in t.name:
                t.join(10)
        for _ in range(250):
            if self.st['bao'] and not tk.khoa.locked():
                break
            time.sleep(0.02)
        else:
            self.fail('phòng Sao Lưu không làm xong')
        self.assertEqual(len(self.st['bao']), 1)
        self.assertEqual(sorted(self.st['loc']), sorted(NOI) if chep else [])     # chép ra cả hai nơi nhận
        return tk

    def dau_loc(self, tk, key):
        """Phần bộ lọc của một nơi nhận đứng trước luật phạm vi. Luật phạm vi (loc) phải còn nguyên và đứng cuối."""
        loc = tk.loc_cloud if key == 'cloud' else tk.loc
        ds = self.st['loc'][key]
        self.assertEqual(ds[len(ds) - len(loc):], loc, key)
        return ds[:len(ds) - len(loc)]

    def lan(self, tk, *truong):
        return [tuple(x[t] for t in truong) for x in tk.so['lan']]

    def test_truoc_tra_chuoi_thi_nhu_ban_goc(self):
        chu = 'đã chụp sổ mục lục (3 tài liệu) ' + 'x' * 300
        tk = self.luot(lambda: chu)
        for key in NOI:
            self.assertEqual(self.dau_loc(tk, key), [], key)                     # không có luật bỏ thêm
        self.assertEqual(self.lan(tk, 'dich', 'dat', 'truoc'), [('cloud', True, chu[:200]), ('ngoai', True, chu[:200])])
        self.assertEqual(self.st['nhan'], [])
        self.assertEqual(self.st['loi'], [])
        self.assertNotIn('bước trước lượt chép', self.st['bao'][0])

    def test_truoc_tra_bo_doi_thi_bo_them_o_moi_noi_nhan_va_bao_nguoi_dieu_hanh(self):
        viet(os.path.join(self.kho, 'Nhan-vien', 'An', 'Mật khẩu', 'gmail.txt'), 'bí mật')   # có luật bí mật: luật bỏ theo lượt đứng cùng chỗ
        self.assertGreater(len(CHU_DAI), 200)
        tk = self.luot(lambda: (CHU_DAI, ['a/b', 'c/d.json']))
        bon = ['- /a/b', '- /a/b/**', '- /c/d.json', '- /c/d.json/**']
        for key in NOI:
            dau = self.dau_loc(tk, key)
            self.assertEqual(sorted(dau), sorted(['- /Nhan-vien/An/Mật khẩu/**'] + bon), key)   # đủ bốn luật, trước luật phạm vi
            self.assertTrue(all(x.startswith('- ') for x in dau), key)          # không luật nào làm bộ lọc chép thêm
        self.assertEqual(self.lan(tk, 'dich', 'dat', 'truoc'), [('cloud', True, CHU_DAI[:200]), ('ngoai', True, CHU_DAI[:200])])   # sổ lượt cắt 200
        self.assertEqual(self.st['nhan'], ['Sao lưu: ' + LOI_BAO % (2, CHU_DAI)])           # người điều hành nhận chuỗi đầy đủ
        self.assertIn(LOI_BAO % (2, CHU_DAI), self.st['bao'][0])
        for chu in self.st['nhan'] + self.st['bao']:
            self.assertNotIn('a/b', chu)                                         # lời chỉ có số mục, không có đường dẫn
            self.assertNotIn('c/d.json', chu)
        self.assertEqual(self.st['loi'], [])

    def test_duong_dan_khong_hop_le_bi_bo_qua_va_ghi_loi(self):
        sai = ['', None, 7, 'x/../y', '..\\y', 'x\\..', '..', 'C:/Kho/x', 'a:b', '/goc/x', '\\goc\\x']     # None, số: không phải đường dẫn
        tk = self.luot(lambda: ('chữ trước lượt', sai + ['a..b/c']))
        for key in NOI:
            self.assertEqual(sorted(self.dau_loc(tk, key)), ['- /a..b/c', '- /a..b/c/**'], key)   # chỉ phần tử hợp lệ có luật bỏ
        self.assertEqual(len(self.st['loi']), len(sai))                          # mỗi phần tử bị bỏ qua đều được ghi lỗi
        self.assertEqual(self.st['nhan'], ['Sao lưu: ' + LOI_BAO % (1, 'chữ trước lượt')])
        self.assertEqual(self.lan(tk, 'dat', 'truoc'), [(True, 'chữ trước lượt')] * 2)

    def test_ca_danh_sach_sai_thi_khong_bo_them_va_khong_bao(self):
        sai = ['', '/goc/x', 'x/../y']
        tk = self.luot(lambda: ('chữ trước lượt', sai))
        for key in NOI:
            self.assertEqual(self.dau_loc(tk, key), [], key)                     # không có phần tử hợp lệ: không bỏ thêm gì
        self.assertEqual(len(self.st['loi']), len(sai))                          # lỗi vẫn lên server.log
        self.assertEqual(self.st['nhan'], [])                                    # không có lời "không chép 0 mục"
        self.assertEqual(self.lan(tk, 'dat', 'truoc'), [(True, 'chữ trước lượt')] * 2)

    def test_loi_ve_sau_trong_luot_khong_lam_mat_loi_bao(self):
        def hong():
            raise OSError('giả: quét hàng rào quyền hỏng')

        def sua(tk):
            tk._luat_rao = hong                                                  # lượt hỏng sau bước trước lượt chép, trước lúc chép
        self.luot(lambda: (CHU_DAI, [NHO_REL]), sua=sua, chep=False)
        self.assertEqual(self.st['loi'], [OSError])
        self.assertEqual(self.st['nhan'], ['Sao lưu có lỗi: gặp lỗi, xem server.log', 'Sao lưu: ' + LOI_BAO % (1, CHU_DAI)])

    def test_duong_dan_co_ky_tu_xuong_dong_khong_lam_bo_loc_chep_them(self):
        sai = ['x\n+ /**', 'y\r\n+ /**', 'z\r+ /**']
        tk = self.luot(lambda: ('chữ trước lượt', sai + [NHO_REL]))
        for key in NOI:
            self.assertEqual(sorted(self.dau_loc(tk, key)), ['- /' + NHO_REL, '- /' + NHO_REL + '/**'], key)
            self.assertFalse([x for x in self.st['loc'][key] if x.startswith('+ ') and x not in (tk.loc_cloud if key == 'cloud' else tk.loc)], key)
        self.assertEqual(len(self.st['loi']), len(sai))
        self.assertEqual(self.st['nhan'], ['Sao lưu: ' + LOI_BAO % (1, 'chữ trước lượt')])

    def test_duong_dan_co_khoang_trang_o_dau_hay_cuoi_bi_bo_qua(self):
        # rclone cắt khoảng trắng hai đầu mỗi dòng của tệp lọc: '- / ' thành '- /' (bỏ mọi thứ), '- /a/ ' thành '- /a/' (bỏ cả thư mục a)
        sai = [' ', '   ', '\xa0', 'a/b ', 'a/ ', ' a/b', 'a/b\xa0', '\u3000a/b']
        tk = self.luot(lambda: ('chữ trước lượt', sai + [NHO_REL]))
        for key in NOI:
            self.assertEqual(sorted(self.dau_loc(tk, key)), ['- /' + NHO_REL, '- /' + NHO_REL + '/**'], key)
        self.assertEqual(len(self.st['loi']), len(sai))
        self.assertEqual(self.st['nhan'], ['Sao lưu: ' + LOI_BAO % (1, 'chữ trước lượt')])

    def test_gach_cheo_nguoc_doi_thanh_gach_cheo_roi_moi_kiem(self):
        # đường dẫn Windows (os.path.join, relpath): rclone chỉ so đường dẫn viết bằng /, luật có \\ không khớp gì
        sai = ['x\\..\\y', '\\\\may\\chia-se\\x', 'C:\\Kho\\x', 'a\\b ']
        tk = self.luot(lambda: ('chữ trước lượt', sai + ['Luu-tru\\_Drive-ban\\ocr-nho', 'Chung\\x [1].png']))
        mau = '- /Chung/x \\[1\\].png'
        for key in NOI:
            self.assertEqual(sorted(self.dau_loc(tk, key)), sorted(['- /' + NHO_REL, '- /' + NHO_REL + '/**', mau, mau + '/**']), key)
        self.assertEqual(len(self.st['loi']), len(sai))                          # sau khi đổi vẫn kiểm '..', ':', dấu đầu
        self.assertEqual(self.st['nhan'], ['Sao lưu: ' + LOI_BAO % (2, 'chữ trước lượt')])

    def test_doan_rong_hay_doan_cham_bi_bo_qua(self):
        # rclone so mẫu theo từng ký tự, không chuẩn hoá: '- /./a', '- /a//b' không khớp gì, thứ được nêu vẫn bị chép (review vòng 2, NS-4)
        sai = ['./' + NHO_REL, '.\\Luu-tru\\_Drive-ban\\ocr-nho', 'Luu-tru/./_Drive-ban/ocr-nho', 'Luu-tru//_Drive-ban/ocr-nho',
               'Luu-tru\\\\_Drive-ban\\ocr-nho', '.', 'a/.', NHO_REL + '/', 'Luu-tru\\_Drive-ban\\ocr-nho\\']
        hop_le = [NHO_REL, 'Nhan-vien/An/.claude', 'a.b/...']                 # tên bắt đầu hay chỉ gồm dấu chấm (không phải '.', '..') vẫn nhận
        tk = self.luot(lambda: ('chữ trước lượt', sai + hop_le))
        for key in NOI:
            self.assertEqual(sorted(self.dau_loc(tk, key)), sorted(x for p in hop_le for x in ('- /' + p, '- /' + p + '/**')), key)
        self.assertEqual(len(self.st['loi']), len(sai))
        self.assertEqual(self.st['nhan'], ['Sao lưu: ' + LOI_BAO % (len(hop_le), 'chữ trước lượt')])   # phần tử bị bỏ qua không tính

    def test_duong_dan_duoc_thoat_ky_tu_dac_biet_cua_mau(self):
        tk = self.luot(lambda: ('chữ trước lượt', ['Chung/x [1] {a}*?.json']))
        mau = '- /Chung/x \\[1\\] \\{a\\}\\*\\?.json'
        for key in NOI:
            self.assertEqual(sorted(self.dau_loc(tk, key)), [mau, mau + '/**'], key)
        self.assertEqual(self.st['loi'], [])

    def test_truoc_nem_loi_thi_nhu_ban_goc(self):
        def hong():
            raise RuntimeError('giả: bước trước lượt chép hỏng')
        tk = self.luot(hong)
        for key in NOI:
            self.assertEqual(self.dau_loc(tk, key), [], key)                     # không có luật bỏ thêm
        self.assertEqual(self.st['loi'], [RuntimeError])
        self.assertEqual(self.lan(tk, 'dich', 'dat', 'truoc'), [('cloud', True, 'chưa chụp được sổ mục lục, xem server.log'),
                                                               ('ngoai', True, 'chưa chụp được sổ mục lục, xem server.log')])
        self.assertEqual(self.st['nhan'], [])

    def test_bo_doi_danh_sach_rong_thi_khong_them_gi(self):
        tk = self.luot(lambda: ('chữ trước lượt', []))
        for key in NOI:
            self.assertEqual(self.dau_loc(tk, key), [], key)
        self.assertEqual(self.lan(tk, 'dat', 'truoc'), [(True, 'chữ trước lượt')] * 2)
        self.assertEqual(self.st['nhan'], [])                                    # không có cảnh báo
        self.assertEqual(self.st['loi'], [])

    def test_luot_van_dat_hay_hong_theo_ma_thoat(self):
        self.st['ma']['ngoai'] = 1
        self.st['log']['ngoai'] = LOG_DAY
        tk = self.luot(lambda: ('chữ trước lượt', [NHO_REL]))
        self.assertEqual(self.lan(tk, 'dich', 'dat', 'ma', 'truoc'), [('cloud', True, 0, 'chữ trước lượt'), ('ngoai', False, 1, 'chữ trước lượt')])
        for key in NOI:
            self.assertEqual(sorted(self.dau_loc(tk, key)), ['- /' + NHO_REL, '- /' + NHO_REL + '/**'], key)
        self.assertEqual(self.st['nhan'], ['Sao lưu có lỗi: ổ ngoài LỖI: Ổ ngoài đã đầy', 'Sao lưu: ' + LOI_BAO % (1, 'chữ trước lượt')])
