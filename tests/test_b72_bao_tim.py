# -*- coding: utf-8 -*-
"""Ô Tìm trên Bàn Việc báo câu tìm cho máy chủ (B72): Bàn Việc ghi một tin nhỏ vào _hop-thu/tim (GIAO-THUC mục 25), máy chủ đọc và ghi vào sổ học.
Chạy riêng: python van-phong/test_server.py test_b72_bao_tim"""
import sqlite3
from unittest import mock

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun máy chủ và Bàn Việc đã nạp)
import bo_file  # noqa: E402
import kenh  # noqa: E402
from thienkhu import hop_thu  # noqa: E402

T = 1796916600
MAU = os.path.join(GOC, 'tests', 'mau-hop-thu', '_hop-thu', 'tim')


class BaoTimBan(unittest.TestCase):
    """Phía Bàn Việc: tin báo chỉ có câu đã gõ và tên file của chính bàn, có giới hạn, tự dọn."""

    def doc(self, nha):
        d = os.path.join(nha, '_hop-thu', 'tim')
        ra = []
        for f in sorted(os.listdir(d)):
            with open(os.path.join(d, f), encoding='utf-8') as fh:
                j = json.load(fh)
            self.assertEqual(j['ma'] + '.json', f)
            ra.append(j)
        return ra

    def test_ghi_tin_tim_va_tin_mo(self):
        nha = tempfile.mkdtemp(dir=TMP)
        self.assertTrue(bo_file.bao_tim(nha, cau='  HĐMB Tuấn Phát ', ten=['a.docx', 'b.pdf'], now=T))
        self.assertTrue(bo_file.bao_tim(nha, lay='a.docx', now=T + 5))
        a, b = self.doc(nha)
        self.assertEqual({k: a[k] for k in ('v', 'cau', 'ten', 'lay', 'luc')}, {'v': 1, 'cau': 'HĐMB Tuấn Phát', 'ten': ['a.docx', 'b.pdf'], 'lay': '', 'luc': T})
        self.assertEqual((b['cau'], b['ten'], b['lay']), ('', [], 'a.docx'))
        self.assertTrue(bo_file._MA.match(a['ma'] + '.json'))

    def test_gioi_han_va_khong_co_gi_thi_khong_ghi(self):
        nha = tempfile.mkdtemp(dir=TMP)
        self.assertTrue(bo_file.bao_tim(nha, cau='x' * 300, ten=['t%d' % i for i in range(20)] + [5, 'y' * 500], now=T))
        j = self.doc(nha)[0]
        self.assertEqual((len(j['cau']), j['ten']), (80, ['t%d' % i for i in range(8)]))
        self.assertFalse(bo_file.bao_tim(nha, cau='  ', ten=['a.docx'], now=T + 1))        # không có câu, không mở file: không có gì để báo
        self.assertFalse(bo_file.bao_tim(nha, cau=None, lay=7, now=T + 2))
        self.assertEqual(len(self.doc(nha)), 1)

    def test_tin_cu_hon_mot_ngay_duoc_don(self):
        nha = tempfile.mkdtemp(dir=TMP)
        bo_file.bao_tim(nha, cau='cũ', now=T)
        bo_file.bao_tim(nha, cau='mới', now=T + 2 * 86400)
        self.assertEqual([j['cau'] for j in self.doc(nha)], ['mới'])


class BaoTimMayChu(unittest.TestCase):
    """Phía máy chủ: đọc tin có giới hạn, đổi tên file thành mã trong sổ mục lục, ghi vào sổ học."""

    def test_hop_thu_chi_nhan_tin_dung_dang(self):
        kho = tempfile.mkdtemp(dir=TMP)
        d = os.path.join(kho, 'Nhan-vien', 'An', hop_thu.TEN, hop_thu.BAO_TIM)
        shutil.copytree(MAU, d)                                                  # mẫu hộp thư (GIAO-THUC mục 25)
        viet(os.path.join(d, '20261210-213030-0001.json'), 'x' * 9000)           # quá cỡ
        viet(os.path.join(d, 'la.json'), json.dumps({'cau': 'x', 'luc': T}))     # tên tệp không đúng dạng
        viet(os.path.join(d, '20261208-213000-0002.json'), json.dumps({'cau': 'cũ', 'ten': [], 'lay': '', 'luc': T - 2 * 86400}))
        viet(os.path.join(d, '20261210-213040-0003.json'), json.dumps({'cau': 5, 'ten': 'a', 'lay': None, 'luc': T + 40}))      # sai kiểu: không còn gì để ghi
        viet(os.path.join(d, '20261210-213050-0004.json'), json.dumps({'cau': 'y' * 300, 'ten': ['a.docx', 9] + ['t'] * 20, 'lay': '', 'luc': T + 50}))
        ds = hop_thu.bao_tim(kho, 'An', T + 60)
        self.assertEqual([x['ma'] for x in ds], ['20261210-213000-ab12', '20261210-213020-cd34', '20261210-213050-0004'])      # cũ trước, mới sau
        self.assertEqual({k: v for k, v in ds[0].items() if k != 'luc'}, {'ma': '20261210-213000-ab12', 'cau': 'hđmb tuấn phát', 'man': '',
                                 'ten': ['HDMB_TuanPhat_2026-12-01.docx', 'BG_ThepTuanPhat_2026-12-04.xlsx'], 'lay': ''})
        self.assertEqual((ds[1]['cau'], ds[1]['lay']), ('', 'HDMB_TuanPhat_2026-12-01.docx'))
        self.assertEqual((len(ds[2]['cau']), len(ds[2]['ten'])), (80, 8))
        self.assertEqual(hop_thu.bao_tim(kho, 'Khong-co', T), [])
        # máy chủ hỏi 1,5 giây một lần: chỉ mở tin mới hơn mốc đã xét, không đọc lại cả thư mục
        self.assertEqual([x['ma'] for x in hop_thu.bao_tim(kho, 'An', T + 60, sau='20261210-213020-cd34')], ['20261210-213050-0004'])

    def test_ma_theo_ten_chi_file_drive_cua_chinh_ban(self):
        db = os.path.join(tempfile.mkdtemp(dir=TMP), 'muc-luc.db')
        c = tai_lieu.mo(db)
        for i, (duong, ten, khu, chu) in enumerate((('d/An/a.docx', 'a.docx', 'drive', 'An'), ('d/Binh/a.docx', 'a.docx', 'drive', 'Binh'),
                                                    ('r/An/b.pdf', 'b.pdf', 'rieng', 'An'), ('d/An/c.xlsx', 'c.xlsx', 'drive', 'An'))):
            c.execute('INSERT INTO tl(id, duong, ten, khu, chu) VALUES(?,?,?,?,?)', (i + 1, duong, ten, khu, chu))
        c.commit()
        c.close()
        self.assertEqual(tai_lieu.ma_theo_ten(db, 'An', ['c.xlsx', 'b.pdf', 'a.docx', 'khong co']), {'c.xlsx': 4, 'a.docx': 1})
        self.assertEqual(tai_lieu.ma_theo_ten(db, 'An', []), {})

    def setUp(self):
        self.tl = mc.tai_lieu
        self.assertIsNotNone(tai_lieu.HOC)
        os.makedirs(os.path.dirname(self.tl.TL_HOC), exist_ok=True)     # chạy riêng bài này thì máy chủ tạm chưa ghi gì vào Nhat-ky
        self.don()
        self.addCleanup(self.don)

    def don(self):
        self.tl.BT.pop('An', None)
        for p in (self.tl.TL_HOC, self.tl.TL_HOC + '-wal', self.tl.TL_HOC + '-shm'):
            if os.path.exists(p):
                os.remove(p)

    def nk(self, sql='SELECT ban, kenh, cau, bac, ids, lay FROM nk ORDER BY id'):
        c = sqlite3.connect(self.tl.TL_HOC)
        try:
            return c.execute(sql).fetchall()
        finally:
            c.close()

    def test_may_chu_ghi_vao_so_hoc_va_hoc_duoc_cap_tu(self):
        ten = 'HDMB_TuanPhat_2026-12-01.docx'
        ds = [{'ma': '20261210-200000-0000', 'cau': 'tin có từ trước', 'ten': [], 'lay': ''}]
        with mock.patch.object(hop_thu, 'bao_tim', lambda kho, n, now, sau='': [x for x in ds if x['ma'] > sau]), \
                mock.patch.object(tai_lieu, 'ma_theo_ten', lambda db, chu, tens: {t: 501 for t in tens if t == ten}):
            self.tl.tl_bao_tim('An', T)                         # lượt đầu sau khi máy chủ chạy: tin có sẵn có thể đã ghi rồi, không ghi lại
            self.assertFalse(os.path.exists(self.tl.TL_HOC) and self.nk())
            ds += [{'ma': '20261210-213000-ab12', 'cau': 'HĐMB', 'ten': [], 'lay': ''},                     # gõ tắt: không thấy file nào
                   {'ma': '20261210-213010-ab13', 'cau': 'hợp đồng mua bán', 'ten': [ten], 'lay': ''},     # gõ lại đủ chữ: ra
                   {'ma': '20261210-213020-cd34', 'cau': '', 'ten': [], 'lay': ten},                        # mở file đó
                   {'ma': '20261210-213030-cd35', 'cau': 'file lạ', 'ten': ['khong co trong so.docx'], 'lay': ''}]    # có kết quả mà sổ không biết: bỏ qua
            self.tl.tl_bao_tim('An', T + 60)
            self.tl.tl_bao_tim('An', T + 120)                   # đọc lại cùng những tin đó: không ghi trùng
        self.assertEqual(self.nk(), [('An', 'ban-viec', 'hdmb', 'khong-ra', '[]', None), ('An', 'ban-viec', 'hop dong mua ban', 'ten', '[501]', 501)])
        self.assertEqual(self.nk('SELECT a, b, ban FROM ung'), [('hdmb', 'hop dong mua ban', 'An')])       # một bằng chứng cho cặp từ cùng nghĩa

    def test_tat_phan_hoc_thi_khong_ghi_so_hoc(self):
        # B124: máy chủ vẫn đọc tin để ghi sổ sử dụng Bàn Việc (test_b124_su_dung), nhưng sổ học không có dòng nào
        with mock.patch.object(tai_lieu, 'HOC', None), mock.patch.object(hop_thu, 'bao_tim', lambda *a, **k: []):
            self.tl.tl_bao_tim('An', T)
        self.assertFalse(os.path.exists(self.tl.TL_HOC))


class BaoTimNoi(unittest.TestCase):
    """Chỗ nối hai bên: bảng kênh, trang Bàn Việc."""

    def test_kenh_ban_cho_tin_bao_tim(self):
        self.assertIn('tim', mien.KENH_HOP_B)
        self.assertEqual(kenh.HOP_B, mien.KENH_HOP_B)
        self.assertEqual((bo_file.CON_TIM, hop_thu.BAO_TIM), ('tim', 'tim'))

    def test_trang_bao_khi_tim_va_khi_mo_file(self):
        with open(os.path.join(GOC, 'van-phong', 'src', 'ban-viec', 'man', 'chinh.js'), encoding='utf-8') as f:
            chinh = f.read()
        self.assertEqual(chinh.count("lenh:'bao-tim'"), 1)                       # một chỗ gửi, dùng cho cả lúc tìm và lúc mở
        self.assertEqual(chinh.count('baoTim({cau:'), 1)
        self.assertEqual(chinh.count('baoLay(b.dataset.tep)'), 2)                # nút Mở và nút Hỏi trợ lý về file này
