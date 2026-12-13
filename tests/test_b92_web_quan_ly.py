# -*- coding: utf-8 -*-
"""B92: trang Web quản lý của Host (phòng mã ketoan). Sổ đo 7 ngày, máy chủ API ngủ không thành báo sập, chưa có khoá thì ba bước nối,
401/404 nói bằng lời thường, nút Mở trang quản lý. Không gọi mạng thật: lượt đo được giả bằng mock."""
from unittest import mock

from khung import *  # noqa: F401,F403

WEB = 'https://admin.example.vn'
NOW = 1_800_000_000.0


def do(web=(200, 300), api=(200, 400), tasks=None, key=True):
    """Một lượt đo giả như ke_toan.kiem trả về."""
    x = lambda c, ms: {'ok': c is not None and 200 <= c < 400, 'code': c, 'ms': ms}      # noqa: E731
    return lambda w, a, k, truoc=None, now=None: {
        'configured': True, 'url': w, 'key': key, 'web': x(*web), 'api': x(*api), 'tasks': tasks, 'checked': now,
        'fails': 0 if x(*web)['ok'] and x(*api)['ok'] else ((truoc or {}).get('fails') or 0) + 1,
        'down_since': None if x(*web)['ok'] and x(*api)['ok'] else (truoc or {}).get('down_since') or now}


class B92WebQuanLy(unittest.TestCase):
    def setUp(self):
        self.so = os.path.join(TMP, 'b92-web-quan-ly.jsonl')
        if os.path.exists(self.so):
            os.remove(self.so)
        self.mo = []
        self.ph = PhongKeToan(WEB, 'https://api.example.vn', doc_khoa=lambda: 'k' * 40, mo_trang=self.mo.append, so=self.so)

    def luot(self, truoc, now, **kw):
        with mock.patch.object(ke_toan, 'kiem', do(**kw)):
            return self.ph.kiem(truoc, now)

    def test_so_do_giu_bay_ngay_bo_dong_hong_va_khong_co_khoa(self):
        with open(self.so, 'w', encoding='utf-8') as f:
            f.write(json.dumps([int(NOW - 8 * 86400), 200, 100, 200, 100]) + '\n')     # cũ hơn 7 ngày
            f.write('dòng hỏng\n[1, "x"]\n')
            f.write(json.dumps([int(NOW - 86400), 200, 250, 503, 75000]) + '\n')
        k = self.luot(None, NOW)
        self.assertEqual(k['ls'], [[int(NOW - 86400), 200, 250, 503, 75000], [int(NOW), 200, 300, 200, 400]])
        with open(self.so, encoding='utf-8') as f:
            t = f.read()
        self.assertEqual([json.loads(d) for d in t.splitlines()], k['ls'])
        self.assertNotIn('k' * 40, t)                                   # sổ chỉ có mã HTTP và thời gian
        the = phong.mo_ta(self.ph, k, NOW)
        bang = [the['bang']] + the.get('bang_them', [])
        ngay = next(b for b in bang if b['ten'] == 'Sức khoẻ 7 ngày')
        self.assertEqual(ngay['dong'][0][1:], ['1', '300 ms', '400 ms', '0'])
        self.assertEqual(ngay['dong'][1][1:], ['1', '250 ms', '—', '1'])    # lần API hỏng không vào trung bình, được đếm là hỏng
        gan = next(b for b in bang if b['ten'] == 'Các lần đo gần nhất')
        self.assertEqual(gan['dong'][1][1:], ['200 · 250 ms', '503 · 75 giây'])
        self.assertNotIn('k' * 40, json.dumps(the, ensure_ascii=False))

    def test_khong_ghi_duoc_so_thi_van_giu_trong_bo_nho(self):
        self.ph.so = os.path.join(TMP, 'khong-co-thu-muc', 'x', 'so.jsonl')
        k1 = self.luot(None, NOW)
        k2 = self.luot(k1, NOW + 900)
        self.assertEqual([d[0] for d in k2['ls']], [int(NOW), int(NOW + 900)])

    def test_may_chu_api_ngu_khong_bao_sap_hai_lan_lien_moi_bao(self):
        k1 = self.luot(None, NOW, api=(None, 75000))
        the = self.ph.the(k1, NOW)
        self.assertEqual((the['st'], the['pill'], the['text']), ('wait', 'Đang thức dậy', 'Máy chủ API đang ngủ hoặc khởi động chậm'))
        self.assertEqual((phong.dieu_can_de_y(self.ph, k1, NOW), self.ph.nghi(k1)), ([], 60))
        k2 = self.luot(k1, NOW + 60, api=(503, 400))
        W = phong.dieu_can_de_y(self.ph, k2, NOW + 60)
        self.assertEqual([(w['ma'], w['muc'], w['do']['lenh']) for w in W], [('ke-toan-dung', 'cao', 'quan_ly')])   # mục cao: thẻ Sức khoẻ đỏ theo
        self.assertEqual(self.ph.the(k2, NOW + 60)['pill'], 'Không trả lời')
        k3 = self.luot(k2, NOW + 120, api=(200, 41000))
        self.assertIn('vừa thức dậy nên trả lời chậm (41 giây)', self.ph.the(k3, NOW + 120)['detail'])
        self.assertEqual(self.ph.nghi(k3), 900)                         # 15 phút một lần khi ổn
        k4 = self.luot(None, NOW, web=(500, 200), api=(None, 75000))    # trang web cũng hỏng: không phải chuyện ngủ
        self.assertEqual(self.ph.the(k4, NOW)['pill'], 'Đang hỏi lại')

    def test_chua_co_tep_khoa_thi_the_chua_noi_va_ba_buoc(self):
        k = self.luot(None, NOW, key=False)
        the = phong.mo_ta(self.ph, k, NOW)
        self.assertEqual((the['st'], the['pill']), ('ready', 'Chưa nối'))
        self.assertIn('hub-tracking-key.txt', the['detail'])
        self.assertEqual(the['bang']['ten'], 'Cách nối')
        buoc = ' '.join(d[1] for d in the['bang']['dong'])
        self.assertEqual(len(the['bang']['dong']), 3)
        for chu in ('Tao-khoa-ghi-blog.cmd', 'HUB_WRITE_TOKEN', 'Render', 'Hỏi lại ngay'):     # B98: một khoá ghi dùng chung, chủ không tự tạo khoá đọc
            self.assertIn(chu, buoc)

    def test_viec_dang_cho_theo_nhom_kem_tong_va_loi_khoa_noi_ro(self):
        v = {'ok': True, 'code': 200, 'groups': [{'id': 'A', 'title': 'Chờ duyệt', 'total': 4}, {'id': 'B', 'title': 'Công nợ', 'total': 2}], 'total': 6}
        the = phong.mo_ta(self.ph, self.luot(None, NOW, tasks=v), NOW)
        self.assertEqual(the['bang'], {'ten': 'Việc kế toán đang chờ', 'cot': ['Nhóm', 'Số việc'], 'dong': [['Chờ duyệt', '4'], ['Công nợ', '2'], ['Tổng', '6']]})
        for code, chu in ((401, 'không giống biến trên Render'), (404, 'chưa đặt biến HUB_WRITE_TOKEN hay HUB_READ_TOKEN'), (429, 'chờ 15 phút')):
            k = self.luot(None, NOW, tasks={'ok': False, 'code': code, 'groups': [], 'total': 0})
            self.assertIn(chu, self.ph.the(k, NOW)['detail'], code)
            self.assertEqual([(w['ma'], chu in w['goi_y']) for w in phong.dieu_can_de_y(self.ph, k, NOW)], [('ke-toan-khoa', True)], code)

    def test_nut_mo_trang_quan_ly_chi_mo_dia_chi_cau_hinh(self):
        k = self.luot(None, NOW)
        self.assertEqual([x['nut'] for x in phong.mo_ta(self.ph, k, NOW)['lenh']][0], 'Mở trang quản lý')
        self.assertIn('msg', self.ph.lam('quan_ly', k))
        self.assertEqual(self.mo, [WEB + '/'])
        self.assertIn('error', self.ph.lam('mo-tuy-y', k))


if __name__ == '__main__':
    unittest.main()
