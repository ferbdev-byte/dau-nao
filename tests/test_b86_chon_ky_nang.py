# -*- coding: utf-8 -*-
"""B86: nút Chọn thư mục, Chọn tệp .zip của màn Kỹ năng không dùng ô chọn tệp của trình duyệt (input webkitdirectory bật hộp xám "Tải một tệp lên
trang web này?"). Trang gọi /api/chon-ky-nang, Bàn Việc trên máy mở hộp chọn của Windows (bài này thay bằng hộp giả: chon_ky_nang.HOP), đọc tệp
chữ ngay trên máy; trang hỏi bằng hộp của mình (Nhận, Thôi; bàn sếp chọn luôn nơi để). Kéo thả thư mục vẫn chạy như cũ."""
import glob
import threading
import time
from unittest import mock

from khung import *  # noqa: F401,F403
import chon_ky_nang as ck
import luat_ky_nang as lkn
import test_b78_hop_thu_ky_nang as b78
from test_b78_nhieu_ky_nang import _NenB78Lo, ky


def _anh(td, ten):
    """Ảnh cho báo cáo: chỉ khi đặt B86_ANH (thư mục ảnh)."""
    d = os.environ.get('B86_ANH')
    if d:
        import base64
        with open(os.path.join(d, 'b86-%s.png' % ten), 'wb') as f:
            f.write(base64.b64decode(td.gui('Page.captureScreenshot', format='png')['data']))


class DocTrenMay(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(dir=TMP)
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_nhieu_thu_muc_va_zip(self):
        a, b = os.path.join(self.tmp, 'ky-a'), os.path.join(self.tmp, 'goc', 'ky-b')
        viet(os.path.join(a, 'SKILL.md'), '﻿A dặn')                       # BOM bỏ đi, như File.text()
        viet(os.path.join(a, 'tham-khao', 'bang.csv'), 'x,y')
        viet(os.path.join(a, 'anh.png'), 'không phải chữ')
        viet(os.path.join(a, 'to.md'), 'x' * (ck.TRAN + 1))                    # quá TRAN: bỏ
        viet(os.path.join(b, 'SKILL.md'), 'B')
        viet_zip(b, 'con.zip', {'con/SKILL.md': 'C', 'con/x.exe': 'MZ'})       # zip trong thư mục cũng bung
        z = viet_zip(self.tmp, 'ngoai.zip', {'d/SKILL.md': 'D', 'd/../thoat.md': 'E'})
        with open(os.path.join(self.tmp, 'hong.zip'), 'wb') as f:
            f.write(b'PK khong phai zip')
        r = ck.doc([a, b, z, os.path.join(self.tmp, 'hong.zip'), os.path.join(self.tmp, 'khong-co')])
        self.assertEqual(r['muc'], 5)
        self.assertEqual(dict(r['tep']), {'ky-a/SKILL.md': 'A dặn', 'ky-a/tham-khao/bang.csv': 'x,y', 'ky-b/SKILL.md': 'B', 'ky-b/con/con/SKILL.md': 'C',
                                          'ngoai/d/SKILL.md': 'D', 'ngoai/d/../thoat.md': 'E'})   # ".." trang và luat_ky_nang lọc, như khi thả
        self.assertEqual(r['bo'], [['hong.zip', 'không đọc được tệp zip này']])

    def test_zip_nen_manh_khong_bung_qua_tran(self):
        z = viet_zip(self.tmp, 'bom.zip', {'b/%04d.md' % i: '0' * ck.TRAN for i in range(400)})      # 120 MB chữ, tệp zip chỉ vài trăm KB
        self.assertLess(os.path.getsize(z), ck.TRAN_ZIP)
        with mock.patch.object(ck, 'TRAN_TONG', 10 * ck.TRAN):
            r = ck.doc([z])
        self.assertLessEqual(sum(len(x[1]) for x in r['tep']), 11 * ck.TRAN)

    def test_chon_thoi_loi_va_mot_hop_moi_luc(self):
        self.addCleanup(setattr, ck, 'HOP', ck.HOP)
        viet(os.path.join(self.tmp, 'k', 'SKILL.md'), 'K')
        goi = []
        ck.HOP = lambda kieu, cha=None: goi.append((kieu, cha)) or []
        self.assertEqual(ck.chon('muc', 7), {'ok': True, 'thoi': True})        # đóng hộp của Windows: không đọc gì
        self.assertEqual(goi, [('muc', 7)])
        self.assertEqual(ck.chon('../x'), {'loi': 'Yêu cầu không đọc được.'})
        self.assertEqual(len(goi), 1)
        ck.HOP = lambda kieu, cha=None: [os.path.join(self.tmp, 'k'), os.path.join(self.tmp, 'k', 'SKILL.md')]
        self.assertEqual(ck.chon('zip'), {'ok': True, 'muc': 0, 'tep': [], 'bo': []})    # hộp zip chỉ nhận tệp .zip
        self.assertEqual(ck.chon('muc')['tep'], [['k/SKILL.md', 'K']])

        def hong(kieu, cha=None):
            raise OSError('COM')
        ck.HOP = hong
        self.assertIn('Chưa mở được hộp chọn của Windows', ck.chon('muc')['loi'])
        mo, tha = threading.Event(), threading.Event()
        ck.HOP = lambda kieu, cha=None: (mo.set(), tha.wait(5), [])[2]
        t = threading.Thread(target=ck.chon, args=('muc',))
        t.start()
        self.assertTrue(mo.wait(5))
        self.assertIn('đang mở', ck.chon('muc')['loi'])                        # một hộp mỗi lúc
        tha.set()
        t.join(5)
        self.assertEqual(ck.chon('muc'), {'ok': True, 'thoi': True})

    def test_khong_con_o_chon_tep_cua_trinh_duyet(self):
        for p in glob.glob(os.path.join(GOC, 'van-phong', 'src', 'ban-viec', '**', '*.*'), recursive=True):
            if not p.endswith(('.js', '.css', '.html')):
                continue
            with open(p, encoding='utf-8') as f:
                s = f.read()
            for cam in ('webkitdirectory', 'type="file"', 'confirm(', 'alert(', 'prompt('):
                if p.endswith('chinh.js') and cam == 'type="file"':
                    continue        # B50: ô Chọn file bỏ vào Drive chọn tệp, không chọn thư mục: trình duyệt không hỏi gì
                self.assertNotIn(cam, s, p)
        with open(os.path.join(GOC, 'van-phong', 'ban-viec.html'), encoding='utf-8') as f:
            self.assertNotIn('webkitdirectory', f.read())
        with open(os.path.join(GOC, 'van-phong', 'src', 'ban-viec', 'api.js'), encoding='utf-8') as f:
            self.assertIn("'chon-ky-nang'", f.read())
        self.assertIn(tram.PHIEN_BAN, tram.THAY_DOI)
        self.assertGreaterEqual(tram.PHIEN_BAN, 141)


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
class ChonTrenTrang(_NenB78Lo):
    """Trang thật của bàn Bình: đóng hộp Windows thì không có gì; chọn hai thư mục thì hộp của Bàn Việc ghi số thư mục, số kỹ năng; Thôi thì không
    nhận gì; Nhận thì hai kỹ năng vào máy; kéo thả một thư mục thật (CDP, đường dẫn trên đĩa) vẫn nhận như cũ, không hỏi."""

    def test_chon_nhieu_thu_muc_thoi_nhan_va_keo_tha(self):
        import giao_dien
        import test_giao_dien as gd
        if not gd.TRINH_DUYET:
            self.skipTest('không có Chrome, Chromium hay Edge trên máy này')
        url = ban_viec_thu(self, 'du-man')
        binh = lkn.LuatKyNang(self.nha('Binh'), goc=os.path.join(self.tmp, 'Binh-cong-ty'), kenh=b78.mat_mang)
        binh.video(0, het=True)
        giao_dien.S['luat_ky_nang'] = binh
        ds = []
        for t in ('ky-a', 'ky-b', 'ky-c'):
            for k, v in ky(t).items():
                viet(os.path.join(self.tmp, 'chon', t, k), v)
            ds.append(os.path.join(self.tmp, 'chon', t))
        toi = lambda: sorted(x['ten'] for x in binh.trang_thai()['dang'] if x['nguon'] == 'toi')      # noqa: E731
        td = TrinhDuyet('thuong', '1366x768')
        self.addCleanup(td.dong)
        td.den(url + '#/man/ky-nang')
        T = td.tinh

        def cho(js, bao, giay=30):
            het = time.time() + giay
            while not T(js):
                self.assertLess(time.time(), het, bao + ': ' + str(T("(document.getElementById('kn-kq')||{}).innerText")))
                time.sleep(0.05)
        cho("!!document.querySelector('#kn-tha [data-kieu=muc]')&&!document.getElementById('kn-them').hidden", 'màn Kỹ năng chưa mở')
        T("(function(){var x=document.querySelector('dialog.bv-hd [value=bo]');x&&x.click();return 1})()")
        self.assertFalse(T("!!document.querySelector('.m-kn input[type=file],input[webkitdirectory]')"))
        _anh(td, 'them')
        chon_ky_nang_gia(self, T, [], kieu='muc', nhan=None)                   # đóng hộp của Windows
        cho("document.getElementById('kn-kq').innerText===''&&!document.querySelector('[data-kieu=muc]').disabled", 'đóng hộp mà trang còn chờ')
        self.assertFalse(T("!!document.querySelector('dialog[open]')"))
        chon_ky_nang_gia(self, T, ds[:2], kieu='muc', nhan=None)
        cho("!!document.querySelector('dialog.m-kn-hoi[open]')", 'chưa có hộp Nhận của Bàn Việc')
        hop = T("document.querySelector('dialog.m-kn-hoi').innerText")
        self.assertIn('Nhận 2 kỹ năng?', hop)
        self.assertIn('Bàn Việc rà trên máy bạn trước, không gửi đi đâu cho tới khi bạn chọn.', hop)
        self.assertIn('Xem tên 2 kỹ năng (từ 2 thư mục)', hop)
        T("document.querySelector('dialog.m-kn-hoi details').open=true")
        self.assertEqual(T("[].map.call(document.querySelectorAll('dialog.m-kn-hoi li'),function(x){return x.textContent}).join()"), 'ky-a,ky-b')
        self.assertFalse(T("!!document.querySelector('dialog.m-kn-hoi [name=kn-noi]')"))      # bàn thường: không chọn nơi để
        self.assertEqual(T("document.activeElement.textContent"), 'Nhận')
        time.sleep(0.4)                                                        # hộp hiện hẳn rồi mới chụp
        _anh(td, 'hop-nhan')
        T("document.querySelector('dialog.m-kn-hoi [value=\"\"]').click()")    # Thôi
        cho("document.getElementById('kn-kq').innerText.indexOf('Đã thôi')>=0", 'Thôi chưa báo')
        self.assertEqual(toi(), [])
        chon_ky_nang_gia(self, T, ds[:2], kieu='muc')                          # lần này Nhận
        cho("!!document.querySelector('#kn-kq .m-kn-tong')", 'chưa xong hai kỹ năng', 60)
        self.assertIn('Đã rà xong 2/2 trên máy bạn, đã bật cho bạn dùng.', T("document.getElementById('kn-kq').innerText"))
        self.assertEqual(toi(), ['ky-a', 'ky-b'])
        _anh(td, 'ket-qua')
        # kéo thả một thư mục thật lên ô thả: như cũ, bàn thường không bị hỏi
        x, y = T("(function(){var r=document.getElementById('kn-tha').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")
        keo = {'items': [], 'files': [ds[2]], 'dragOperationsMask': 1}
        for loai in ('dragEnter', 'dragOver', 'drop'):
            td.gui('Input.dispatchDragEvent', type=loai, x=x, y=y, data=keo)
        cho("document.getElementById('kn-kq').innerText.indexOf('ky-c')>=0", 'kéo thả chưa nhận')
        self.assertFalse(T("!!document.querySelector('dialog[open]')"))
        self.assertIn('Đã thêm và bật kỹ năng "ky-c"', T("document.getElementById('kn-kq').innerText"))
        self.assertEqual(toi(), ['ky-a', 'ky-b', 'ky-c'])
