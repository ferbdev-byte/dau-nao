# -*- coding: utf-8 -*-
"""B44: luồng sự kiện bàn ⇄ máy chủ GET /api/su-kien-tram (SSE) cho hình động B45. Chỉ loại, bàn, việc, câu ngắn, giờ;
không bao giờ nội dung file hay nguyên câu hỏi."""
from khung import *  # noqa: F401,F403
import http.client
from unittest import mock

skt = mc.su_kien_tram


def doc_khung(r, n, het=10):
    """Đọc n khung data: từ luồng SSE, trả về danh sách (id, dict)."""
    ra, id_, cuoi = [], None, time.time() + het
    while len(ra) < n and time.time() < cuoi:
        dong = r.readline().decode('utf-8')
        if not dong:
            break
        if dong.startswith('id: '):
            id_ = int(dong[4:])
        elif dong.startswith('data: '):
            ra.append((id_, json.loads(dong[6:])))
    return ra


class SuKienTram(unittest.TestCase):
    def test_mien_chi_giu_nam_truong_va_cau_ngan(self):
        e = mien.su_kien_tram('tram-gui', ' An ', 'hoi', 'Hỏi máy chủ\nmột câu ' + 'x' * 200, 1764800000.7)
        self.assertEqual(sorted(e), ['ban', 'loai', 'luc', 'nhan', 'viec'])
        self.assertEqual((e['ban'], e['luc']), ('An', 1764800000))
        self.assertLessEqual(len(e['nhan']), mien.SKT_NHAN)
        self.assertNotIn('\n', e['nhan'])
        for sai in (('ra-ngoai', 'An', 'hoi'), ('host-gui', 'An', 'xoa'), ('host-gui', '', 'hoi'), ('host-gui', None, 'hoi')):
            self.assertIsNone(mien.su_kien_tram(*sai, nhan='x', luc=0), sai)
        self.assertEqual(set(mien.SKT_VIEC), {'hoi', 'tim', 'drive', 'phan-hoi', 'ky-nang', 'giao-viec', 'tra-loi'})

    def test_phat_sai_thi_bo_noi_lai_thi_bat_kip(self):
        self.assertIsNone(skt.phat('host-gui', 'An', 'khong-co', 'x'))
        a = skt.phat('host-gui', 'An', 'giao-viec', 'Máy chủ giao một việc')
        b = skt.phat('tram-gui', 'An', 'tra-loi', 'Bàn trả kết quả')
        self.assertEqual([i for i, _ in skt.sau(a - 1)], [a, b])
        self.assertEqual(skt.tu_dau(None), b)              # kết nối mới không vẽ lại chuyện cũ
        self.assertEqual(skt.tu_dau(str(a)), a)            # nối lại thì bắt kịp
        self.assertEqual(skt.tu_dau('999999999'), b)       # số của lần chạy trước của máy chủ
        self.assertEqual(skt.tu_dau('abc'), b)
        ra = []
        skt.phuc_vu(ra.append, a, song=0.3, nhip=0.1)
        chu = b''.join(ra).decode('utf-8')
        self.assertTrue(chu.startswith('retry: '))
        self.assertIn('id: %d\ndata: ' % b, chu)
        self.assertNotIn('id: %d\n' % a, chu)
        self.assertIn(': nhip', chu)                       # không có gì thì vẫn gửi nhịp giữ kết nối

    def test_het_cho_nghe_thi_tu_choi(self):
        giu = 0
        try:
            while skt.nhan_cho():
                giu += 1
            self.assertEqual(giu, skt.TOI_DA_NGHE)
            c = http.client.HTTPConnection('127.0.0.1', PORT, timeout=10)
            c.request('GET', '/api/su-kien-tram')
            self.assertEqual(c.getresponse().status, 503)
            c.close()
        finally:
            for _ in range(giu):
                skt.tra_cho()

    @mock.patch.object(skt, 'SONG', 10)                  # khung.py đặt 0 cho bài trình duyệt; bài này cần luồng mở
    def test_trang_nghe_duoc_qua_may_chu(self):
        c = http.client.HTTPConnection('127.0.0.1', PORT, timeout=10)
        c.request('GET', '/api/su-kien-tram')
        r = c.getresponse()
        try:
            self.assertEqual(r.status, 200)
            self.assertTrue(r.getheader('Content-Type').startswith('text/event-stream'))
            self.assertEqual(r.readline(), b'retry: 3000\n')
            skt.phat('host-gui', 'Binh', 'ky-nang', 'Máy chủ gửi một kỹ năng')
            (_, e), = doc_khung(r, 1)
            self.assertEqual((e['loai'], e['ban'], e['viec']), ('host-gui', 'Binh', 'ky-nang'))
        finally:
            c.close()
        c = http.client.HTTPConnection('127.0.0.1', PORT, timeout=10)
        c.request('GET', '/api/su-kien-tram', headers={'Host': 'ke-la.example:%d' % PORT})
        self.assertEqual(c.getresponse().status, 403)      # chỉ trang của chính máy host
        c.close()

    def test_giao_viec_len_luong_khong_kem_noi_dung(self):
        dau = skt.tu_dau(None)
        os.makedirs(os.path.join(KHO, 'Nhan-vien', 'An'), exist_ok=True)
        mc.tro_ly.giao_viec('An', 'Đối chiếu hợp đồng số 77 với khách Lâm', datetime.datetime.now())
        moi = [e for _, e in skt.sau(dau)]
        self.assertEqual([(e['loai'], e['ban'], e['viec']) for e in moi], [('host-gui', 'An', 'giao-viec')])
        chu = json.dumps(moi, ensure_ascii=False)
        self.assertNotIn('77', chu)
        self.assertNotIn('Lâm', chu)


if __name__ == '__main__':
    unittest.main()
