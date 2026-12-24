# -*- coding: utf-8 -*-
"""B69 phần 3 (chủ 10/12 17:28): thư mục bàn NhanvienA chưa từng được chia sẻ cho Gmail của bàn, cả tuần máy báo "chưa thấy thư mục" mà hệ thống
không nói "chưa chia sẻ". Máy chủ đọc quyền các thư mục bàn cùng lượt đọc bảng nhân sự (rclone lsjson -M --drive-metadata-permissions read,
chỉ đọc), so với Gmail đăng ký của bàn, thiếu thì Cần để ý màu đỏ và báo xuống Bàn Việc. Máy giả, không đụng Drive thật.
Chạy riêng: python van-phong/test_server.py test_b69_chia_se."""
import csv
import importlib.util
from unittest import mock

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu import bang_quan_ly as bql

TEN, MA_BANG, MA01 = 'Bảng nhân sự', '11CUx9iRsoIuG9koGnTJBBc6Z7PNhP-sqlV9ZgZ44Gug', 'MaThuMuc01xxxxxx'
COT = ['Bàn', 'Gmail nhân sự', 'Mã thư mục bàn', 'Trạng thái', 'Lúc kiểm', 'Dấu (máy dùng)', 'Họ và tên']
MA_NVA, MA_NVD = 'MaNhanvienA000001', 'MaNhanvienD00000000001'


def quyen(*cap):
    return {'permissions': json.dumps([{'emailAddress': e, 'role': r} for e, r in cap])}


class DocQuyen(unittest.TestCase):
    def test_quyen_sua(self):
        q = phong_drive.quyen_sua
        self.assertEqual(q({'Metadata': quyen(('baolongscrap@gmail.com', 'owner'), ('Nhan.Vien.A@Gmail.com', 'writer'), ('xem@gmail.com', 'reader'))}),
                         {'baolongscrap@gmail.com', 'nhanviena@gmail.com'})       # chỉ vai sửa được; Gmail rút gọn (bỏ chấm, chữ thường)
        self.assertEqual(q({'Metadata': quyen(('baolongscrap@gmail.com', 'owner'))}), {'baolongscrap@gmail.com'})
        for x in ({}, {'Metadata': {}}, {'Metadata': {'permissions': '[1'}}, {'Metadata': 'x'}, {'Metadata': {'permissions': '{}'}}):
            self.assertIsNone(q(x), repr(x))                                      # rclone không trả phần quyền: chưa biết, không phải "không ai"

    def phong(self, thu_muc):
        kho = tempfile.mkdtemp(dir=TMP)
        self.addCleanup(shutil.rmtree, kho, True)
        self.lenh = []

        def ra(lenh, het_gio):
            self.lenh.append(lenh)
            if lenh[1] == 'cat':
                s = io.StringIO()
                csv.writer(s).writerows([COT, ['NhanvienA', '', MA_NVA, 'ĐỦ', '', '', ''], ['NhanvienD', 'nhanviend@gmail.com', MA_NVD, 'ĐỦ', '', '', '']])
                return 0, s.getvalue().encode('utf-8')
            if lenh[1] == 'lsjson' and '--files-only' in lenh:
                return 0, json.dumps([{'Name': TEN + '.csv', 'IsDir': False, 'ID': MA_BANG}], ensure_ascii=False).encode('utf-8')
            if lenh[1] == 'lsjson' and '--dirs-only' in lenh:
                return 0, json.dumps(thu_muc, ensure_ascii=False).encode('utf-8')
            return 3, b''
        cf = {'bang': MA_BANG, 'ten': TEN, 'thu_muc': MA01}
        ph = phong_drive.TaiLieuDrive(kho, rclone=lambda: 'rclone', chay_ra=ra, bang_nhan_su=lambda: cf)
        return ph, ph.cau_hinh_bang()

    def test_cung_luot_doc_bang_chi_doc(self):
        ph, cf = self.phong([{'Name': 'NhanvienA', 'IsDir': True, 'ID': MA_NVA, 'Metadata': quyen(('baolongscrap@gmail.com', 'owner'))},
                             {'Name': 'NhanvienD', 'IsDir': True, 'ID': MA_NVD, 'Metadata': quyen(('nhanviend@gmail.com', 'writer'))}])
        self.assertIsNone(ph.quyen_ban('NhanvienA'))                               # chưa đọc bảng: chưa biết
        ph._dong_bo_bang('rclone', cf, 1000)
        self.assertEqual(ph.quyen_ban('NhanvienA'), {'baolongscrap@gmail.com'})
        self.assertEqual(ph.quyen_ban('nhanviend'), {'nhanviend@gmail.com'})
        con = [x for x in self.lenh if '--dirs-only' in x][0]
        self.assertEqual(con[con.index('-M'):con.index('-M') + 3], ['-M', '--drive-metadata-permissions', 'read'])
        self.assertFalse({'copy', 'sync', 'move', 'delete', 'purge'} & {x[1] for x in self.lenh})   # chỉ đọc
        self.assertNotIn('nhanviend@gmail.com', json.dumps(ph._doc_so(), ensure_ascii=False))           # Gmail không vào sổ của phòng

    def test_hai_thu_muc_cung_ten_hay_khong_co_quyen_la_chua_biet(self):
        ph, cf = self.phong([{'Name': 'NhanvienA', 'IsDir': True, 'ID': MA_NVA, 'Metadata': quyen(('a@gmail.com', 'writer'))},
                             {'Name': 'NhanvienA', 'IsDir': True, 'ID': 'MaKhac0000000001', 'Metadata': quyen(('a@gmail.com', 'writer'))},
                             {'Name': 'NhanvienD', 'IsDir': True, 'ID': MA_NVD}])
        ph._dong_bo_bang('rclone', cf, 1000)
        self.assertIsNone(ph.quyen_ban('NhanvienA'))
        self.assertIsNone(ph.quyen_ban('NhanvienD'))

    def test_cua_gia_nhan_co(self):
        sp = importlib.util.spec_from_file_location('drive_gia_b69', os.path.join(GOC, 'cong-cu', 'drive_gia.py'))
        dg = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(dg)
        self.assertTrue(dg.dung_co(['rclone', 'lsjson', 'x:', '--dirs-only', '-M', '--drive-metadata-permissions', 'read'], 3, dg.CO_LSJSON))


class _PhongGia:
    def __init__(self, q, gmail_bang=()):
        self.q, self.g = q, set(gmail_bang)

    def quyen_ban(self, ten):
        return self.q.get(ten)

    def bang_dong(self):
        return {'ban': set(), 'gmail': self.g, 'thu_muc': set(), 'luc': 1}

    def cau_hinh_bang(self):
        return {'bang': MA_BANG, 'ten': TEN, 'thu_muc': MA01, 'trang_ghi': ''}


class MayChu(unittest.TestCase):
    def setUp(self):
        mc.ban.CHIA_SE.clear()
        self.addCleanup(mc.ban.CHIA_SE.clear)

    def dat(self, ph, cung=None):
        for p in (mock.patch.object(mc.ban, '_phong_drive', lambda: ph), mock.patch.object(mc.ban, 'cung_nguoi', lambda: cung or {})):
            p.start()
            self.addCleanup(p.stop)

    def test_thieu_quyen_can_de_y_do_va_nut_mo_bang(self):
        self.dat(_PhongGia({'NhanvienA': {'baolongscrap@gmail.com'}}))
        self.assertIs(mc.ban.chia_se('NhanvienA', 'NhanvienA', 'nhanvienaonedrive@gmail.com'), False)
        w = mc.ban.cs_can_de_y()
        self.assertEqual([(x['muc'], x['ma'], x['do'], x['nut']) for x in w], [('cao', 'chia-se-NhanvienA', {'do': 'mo_bang_ns'}, 'Mở bảng nhân sự')])
        self.assertIn('chưa chia sẻ cho nhanvienaonedrive@gmail.com', w[0]['text'])
        self.assertIn('điền Gmail này vào dòng NhanvienA', w[0]['goi_y'])            # bảng chưa có Gmail: bảo điền
        with mock.patch.object(mc.so_sach, 'mo_trang') as mo:
            self.assertIn('msg', mc.ban.mo_bang_ns())
        mo.assert_called_once_with('https://docs.google.com/spreadsheets/d/%s/edit' % MA_BANG)

    def test_du_quyen_thi_het_bao(self):
        ph = _PhongGia({'NhanvienA': {'baolongscrap@gmail.com'}})
        self.dat(ph)
        mc.ban.chia_se('NhanvienA', 'NhanvienA', 'nhanvienaonedrive@gmail.com')
        ph.q['NhanvienA'] = {'baolongscrap@gmail.com', 'nhanvienaonedrive@gmail.com'}
        self.assertIs(mc.ban.chia_se('NhanvienA', 'NhanvienA', 'Nhan.Vien.A.OneDrive@gmail.com'), True)    # Gmail bỏ chấm, không phân hoa thường
        self.assertEqual(mc.ban.cs_can_de_y(), [])

    def test_chua_biet_thi_khong_bao(self):
        self.dat(_PhongGia({}))
        self.assertIsNone(mc.ban.chia_se('NhanvienA', 'NhanvienA', 'nhanvienaonedrive@gmail.com'))      # chưa đọc được quyền
        self.dat(_PhongGia({'NhanvienA': set()}))
        self.assertIsNone(mc.ban.chia_se('NhanvienA', 'NhanvienA', ''))                               # chưa có Gmail đăng ký
        self.assertEqual(mc.ban.cs_can_de_y(), [])

    def test_gmail_ngoai_le_da_co_trong_bang(self):
        self.dat(_PhongGia({'NhanvienA': {'baolongscrap@gmail.com'}}, ['nhanvienaonedrive@gmail.com']))
        mc.ban.chia_se('NhanvienA', 'NhanvienA', 'nhanvienaonedrive@gmail.com')
        self.assertIn('script chưa cấp quyền', mc.ban.cs_can_de_y()[0]['goi_y'])

    def test_ban_phu_theo_ban_chinh(self):
        self.dat(_PhongGia({'NhanvienA': {'baolongscrap@gmail.com'}}), {'Admin': 'NhanvienA'})
        mc.ban.chia_se('NhanvienA', 'NhanvienA', 'nhanvienaonedrive@gmail.com')
        for b in ('Admin', 'NhanvienA'):
            hop = os.path.join(KHO, 'Nhan-vien', b, hop_thu.TEN)
            os.makedirs(hop, exist_ok=True)
            self.addCleanup(shutil.rmtree, os.path.dirname(hop), True)
            viet(os.path.join(hop, 'chan-doan-drive.json'), json.dumps({'drive_cai': True, 'drive_chay': True, 'tai_khoan': [{'khop': True}],
                                                                       'buoc': 'cho-loi-tat', 'luc': 1700}))
            self.assertEqual(mc.ban.drive_ban(b), {'nac': 3, 'nac6': 3, 'ket': 'chia-se', 'luc': 1700})
        self.assertEqual(len(mc.ban.cs_can_de_y()), 1)                                              # một thư mục, một mục

    def test_xac_nhan_gmail_noi_ngay_khi_bang_chua_co(self):
        self.dat(_PhongGia({}))
        with mock.patch.object(mc.ban, 'gdk_so', lambda: {'NhanvienD': {'gmail': 'bls.nhanviend@gmail.com', 'luc': 1, 'xn': False}}), \
                mock.patch.object(mc.ban, '_gdk_luu', lambda so: None):
            self.assertIn('Bảng nhân sự chưa có Gmail này', mc.ban.gdk_act({'ban': 'NhanvienD'})['msg'])


class SauNac(unittest.TestCase):
    def test_chua_chia_se_la_nac_rieng(self):
        cd = {'drive_cai': True, 'drive_chay': True, 'tai_khoan': [{'khop': True}], 'buoc': 'cho-loi-tat'}
        self.assertEqual(bql.drive_nac(cd), {'nac': 3, 'nac6': 4, 'ket': 'thu-muc', 'luc': 0})
        self.assertEqual(bql.drive_nac(cd, False)['ket'], 'chia-se')
        self.assertEqual(bql.drive_nac(dict(cd, buoc='chua-chia-se'))['ket'], 'chia-se')
        self.assertEqual(bql.drive_nac(dict(cd, luc=True))['luc'], 0)                                 # dữ liệu từ máy: sai kiểu thì 0
        self.assertEqual((len(bql.NAC6), len(bql.NAC)), (6, 5))
        self.assertEqual(bql.drive_nac(cd, False)['nac'], 3)                                         # Bàn Việc cũ: kẹt ở Thấy thư mục, không đổi nghĩa


class CanhBaoUngDungChung(unittest.TestCase):
    def phong(self, tt_ud):
        kho = tempfile.mkdtemp(dir=TMP)
        self.addCleanup(shutil.rmtree, kho, True)
        return phong_drive.TaiLieuDrive(kho, oauth=lambda: (tt_ud, ('id', 'bi-mat') if tt_ud == 'dung' else None))

    def test_da_noi_ma_chua_co_ung_dung_rieng(self):
        w = self.phong('thieu').can_de_y({'noi': True}, time.time())
        self.assertEqual([x['ma'] for x in w], ['drive-ung-dung-chung'])
        self.assertIn('client_id riêng', w[0]['goi_y'])
        self.assertEqual(self.phong('dung').can_de_y({'noi': True}, time.time()), [])
        self.assertEqual(self.phong('thieu').can_de_y({}, time.time()), [])                       # chưa nối thì thẻ đã nói thiếu ứng dụng


if __name__ == '__main__':
    unittest.main()
