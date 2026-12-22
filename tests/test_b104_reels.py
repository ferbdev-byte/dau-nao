# -*- coding: utf-8 -*-
"""B104: Reel đẹp hơn (2 bối cảnh, 1 nhân vật phụ, 2 kiểu chuyển cảnh mới), chia sẻ video đã lên page vào nhóm công ty (mỗi ngày tối đa một lần,
chỉ nhóm đã cài), học từ số liệu (biến thể cho kiểu kể tốt, thẻ Reel tuần này, tin nhắn mới theo ngày).
Phần trình duyệt chạy trên trang nhóm giả lập ở 127.0.0.1: không mở Facebook thật, không đăng gì vào nhóm thật."""
import calendar
import re
import subprocess
from unittest import mock

from khung import *  # noqa: F401,F403
import test_b101_reels as b101
import test_b95_truyen_thong as b95
import test_b96_duyet_nhom as b96
from thienkhu import chrome_nhom as cn
from thienkhu import duyet_nhom as dn
from thienkhu import reels
from thienkhu.phong import facebook as fbm
from thienkhu.phong import nhom_fb as nf

THANG12 = b101.THANG12


class PhanMoiCuaThuVien(unittest.TestCase):
    def test_boi_canh_nhan_vat_moi_co_trong_thu_vien(self):
        with open(os.path.join(reels.GOC_MAU, 'thu-vien.js'), encoding='utf-8') as f:
            tv = f.read()
        nen = tv[tv.index('  const NEN = {'):]
        for k in reels.BOI_CANH:
            self.assertIn("    '%s'(ctx, t) {" % k, nen, k)
        for k in reels.NHAN_VAT + ('co-chu-pk',):
            self.assertIn("    '%s': {" % k, tv, k)
        self.assertIn('XEM.cty', tv[tv.index("'bai-phe-lieu'(ctx, t)"):tv.index("'mat-tien-pk'(ctx, t)")])     # bảng tên bãi lấy từ cấu hình, không viết cứng
        dung = {b for c in reels.CHU_DE for b in c[4]}
        self.assertIn('mat-tien-pk', dung)
        self.assertNotIn('bai-phe-lieu', dung)          # B214: page không còn đề tài phế liệu; cảnh bãi vẫn có trong thư viện
        for c in reels.CHU_DE:
            if c[0] in reels.Y_TE:
                self.assertIn('mat-tien-pk', c[4], c[0])

    def test_de_tai_y_te_co_co_chu_phong_kham(self):
        self.assertEqual(reels.chon_luot({}, THANG12, chu_de='kim-tiem')['nhan_vat'], 'co-chu-pk')
        self.assertNotEqual(reels.chon_luot({}, THANG12, chu_de='tieu-huy-ho-so')['nhan_vat'], 'co-chu-pk')

    def kb(self, chu_de='kim-tiem'):
        lr = dict(reels.chon_luot({}, THANG12, chu_de=chu_de), cap=6, kieu='meo-3-buoc')
        return reels.doc_kich_ban(b101.dien_mau(reels.loi_dan_reel(lr, '')), lr)[0]

    def test_chuyen_canh_hoa_dan_va_nhung_mau(self):
        self.assertLessEqual({'fade', 'dip'}, set(reels.CHUYEN))
        kb, thay = self.kb(), set()
        for ten in ('a', 'ab', 'abc', 'abcd', 'abcde', 'abcdef', 'abcdefg'):       # vị trí trong vòng chuyển cảnh đổi theo độ dài mã chủ đề
            fm = reels.sinh_film(dict(kb, chu_de=ten))
            thay |= set(re.findall(r"in: '(\w+)'", fm))
            for mau in re.findall(r"in: \{ type: 'dip', color: '([^']*)' \}", fm):
                self.assertEqual(mau, reels.BANG_MAU[kb['bang_mau']][1])            # nhúng qua màu nhạt của bảng màu, không qua đen
                thay.add('dip')
        self.assertLessEqual({'fade', 'dip'}, thay)

    @unittest.skipUnless(b101.NODE, 'máy không có node')
    def test_node_doc_duoc_film_co_nhung_mau(self):
        d = tempfile.mkdtemp(dir=TMP)
        for ten in ('abc', 'abcd'):
            with open(os.path.join(d, 'film.js'), 'w', encoding='utf-8') as f:
                f.write(reels.sinh_film(dict(self.kb(), chu_de=ten)))
            r = subprocess.run([b101.NODE, '--check', 'film.js'], cwd=d, capture_output=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)


class HocTuSoLieu(unittest.TestCase):
    def nk(self, now):
        ds = [{'ma': 'f%d' % i, 'kieu': k, 'chu_de': 'x%d' % i, 'loai': 'kien-thuc', 'luc_dang': now - (10 - i) * 86400, 'tieu_de': 'Video %d' % i,
               'bang_mau': 'kem-xanh', 'nhan_vat': 'anh-ba', 'so': {'xem_3s': s, 'xem_het': 0, 'tuong_tac': 0}}
              for i, (k, s) in enumerate([('meo-3-buoc', 100), ('hieu-lam', 120), ('do-vui', 20), ('truoc-sau', 110), ('do-vui', 15), ('mot-ngay', 400)])]
        return {'bai': ds}

    def test_kieu_tot_lam_bien_the_khac_mau_khac_nhan_vat(self):
        now = b101.THANG7
        nk = self.nk(now)
        nk['bai'].append({'kieu': 'hai-lap-3', 'chu_de': 'y', 'loai': 'vui'})
        nk['bai'][5]['bang_mau'] = list(reels.BANG_MAU)[reels.tuan(now) % len(reels.BANG_MAU)]       # video tốt trước dùng đúng màu, nhân vật của lượt này
        nk['bai'][5]['nhan_vat'] = reels.NHAN_VAT[len(nk['bai']) % len(reels.NHAN_VAT)]
        lr = reels.chon_luot(nk, now)
        self.assertEqual((lr['kieu'], lr['bien_the']), ('mot-ngay', True))
        self.assertNotEqual(lr['bang_mau'], nk['bai'][5]['bang_mau'])
        self.assertNotEqual(lr['nhan_vat'], nk['bai'][5]['nhan_vat'])
        self.assertIn('đang được xem nhiều', reels.loi_dan_reel(lr, ''))
        thuong = reels.chon_luot({}, now)
        self.assertFalse(thuong['bien_the'])
        self.assertNotIn('đang được xem nhiều', reels.loi_dan_reel(thuong, ''))

    def test_bang_tuan_xep_tot_kem_va_kieu_tam_bo(self):
        now = b101.THANG7
        nk = self.nk(now)
        nk['bai'][5]['so']['tin_moi'] = 3
        b = reels.bang_tuan(nk, now)
        self.assertTrue(b['du_so'])
        self.assertEqual([x['ma'] for x in b['bai']], ['f4', 'f5'])             # chỉ video đăng trong 7 ngày
        self.assertEqual([x['xep'] for x in b['bai']], ['kem', 'tot'])
        self.assertEqual(b['bai'][1]['tin_moi'], 3)
        self.assertEqual([x['kieu'] for x in b['tam_bo']], [reels.KIEU['do-vui'][0]])
        self.assertEqual(b['dang_tot'], [reels.KIEU['mot-ngay'][0]])
        it = reels.bang_tuan({'bai': nk['bai'][4:]}, now)                       # chưa đủ 3 video có số: không xếp
        self.assertEqual(([x['xep'] for x in it['bai']], it['du_so']), (['', ''], False))

    def test_tin_nhan_moi_theo_ngay_va_reel_tuan_trong_xem(self):
        p, g, _, _, d = b101.reel_moi()
        p.kiem(None, time.time())
        p.soan(time.time(), tay=True)
        b101.cho_dung(p)
        b101.toi_gio(p)
        self.assertIn('Đã đăng', p.dang_den_han(time.time()).get('msg', ''))
        ngay = time.strftime('%Y-%m-%d', time.localtime(b101.bai(p)['luc_dang']))
        # end_time của Meta: mốc cuối ngày; máy chủ lùi một ngày rồi lấy ngày theo giờ máy
        cuoi = time.strftime('%Y-%m-%dT%H:%M:%S+0000', time.gmtime(time.mktime(time.strptime(ngay + ' 12', '%Y-%m-%d %H')) + 86400))
        goc = g.goi

        def goi(ma, duong, tham=None, phuong='GET', truong=None, tep=None):
            if duong == '/%s/insights' % b95.PAGE and (tham or {}).get('metric') == 'page_messages_new_conversations_unique':
                g.goi_ds.append((phuong, duong, ma, tham, tep))
                return {'data': [{'values': [{'value': 4, 'end_time': cuoi}]}]}
            return goc(ma, duong, tham, phuong, truong, tep)
        g.goi = goi
        so = p._doc()
        so['ls_luc'] = 0
        p._ghi(so)
        p.kiem({}, time.time())
        self.assertEqual(b101.nk_cua(d)['bai'][0]['so'], {'xem_3s': 500, 'xem_het': 90, 'tuong_tac': 9, 'tin_moi': 4})
        rt = p.xem({})['reel_tuan']
        self.assertEqual([(x['xem_3s'], x['tin_moi'], x['xep']) for x in rt['bai']], [(500, 4, '')])
        self.assertEqual(p.reel_da_dang()[0]['link'], 'https://www.facebook.com/reel/777')
        self.assertEqual(p.reel_da_dang(time.time() + 4 * 86400), [])                  # chỉ video 3 ngày gần đây

    def test_meta_khong_cho_doc_tin_nhan_thi_bo_qua(self):
        p, g, _, _, _ = b101.reel_moi()
        p.kiem(None, time.time())
        g.loi[('GET', '/%s/insights' % b95.PAGE)] = fbm.LoiFB('Thiếu quyền', 10)
        self.assertEqual(p._tin_moi({'id': b95.PAGE}, time.time()), {})
        self.assertEqual(calendar.timegm((2026, 12, 15, 8, 0, 0)), fbm._luc('2026-12-15T08:00:00+0000'))

    def test_the_reel_tuan_nay_trong_app(self):
        with open(os.path.join(HERE, 'src', 'host-moi', 'man', 'truyen-thong.js'), encoding='utf-8') as f:
            js = f.read()
        self.assertIn("tieu:'Reel tuần này'", js)
        self.assertIn('reelTuan()', js)
        with open(os.path.join(HERE, 'src', 'host-moi', 'man', 'nhom-facebook.js'), encoding='utf-8') as f:
            self.assertIn("tieu:'Chia sẻ video vào nhóm'", f.read())
        with open(os.path.join(HERE, 'host-moi.html'), encoding='utf-8') as f:
            self.assertIn("tieu:'Reel tuần này'", f.read())


class DangGia:
    """DangNhom giả: ghi url nhóm và câu đăng."""
    def __init__(self, url, dang_nhap=False, loi=None):
        self.url, self.dang_nhap, self.loi, self.da = url, dang_nhap, loi, []

    def vao(self):
        return 'dang-nhap' if self.dang_nhap else 'ok'

    def dang(self, chu, thu=False):
        if self.loi:
            raise cn.LoiChrome(self.loi)
        self.da.append(chu)
        return 'xong'


def chia(reel_ds, bat=True, **kw):
    d = tempfile.mkdtemp(dir=TMP)
    trang = []

    def dn_(c, url):
        trang.append(DangGia(url, **kw))
        return trang[-1]
    p = nf.DuyetNhom(os.path.join(d, 'nhom.json'), os.path.join(d, 'nhom'), nhom='123456789012', chrome=lambda: mock.Mock(),
                     reel=lambda: list(reel_ds), dang_nhom=dn_)
    if bat:                                     # chủ 14/12: mặc định tắt, chỉ chạy khi chủ bật công tắc
        p.lam('nh_chia_se_bat', {})
    return p, trang


def doi(p):
    for _ in range(500):
        if not p.dang:
            return
        time.sleep(0.01)
    raise AssertionError('lượt nền không xong')


REEL = {'ma': 'f1', 'link': 'https://www.facebook.com/reel/777', 'tieu_de': 'Hồ sơ hết hạn: đừng tự đốt! 📁', 'luc_dang': 1}


class ChiaSeVaoNhom(unittest.TestCase):
    def gio(self, h):
        return time.mktime((2026, 12, 15, h, 0, 0, 0, 0, -1))

    def test_moi_ngay_toi_da_mot_lan_chi_nhom_da_cai(self):
        r2 = dict(REEL, ma='f2', link='https://www.facebook.com/reel/778')
        p, trang = chia([REEL, r2])
        so = p._doc()
        so['lan_cuoi'] = self.gio(10)            # lượt duyệt vừa chạy: hẹn kế là chia sẻ
        p._ghi(so)
        tt = p.kiem(None, self.gio(10))
        self.assertTrue(tt['chia_se_cho'])
        self.assertEqual(p.hen(tt, self.gio(10)), ['nh_chia_se_hen'])
        self.assertEqual(p.hen(tt, self.gio(22)), [])                              # ngoài 7h-21h
        self.assertIn('Đang chia sẻ', p.lam('nh_chia_se_hen', tt)['msg'])
        doi(p)
        self.assertEqual(trang[0].url, 'https://www.facebook.com/groups/123456789012')
        self.assertEqual(trang[0].da, ['Video mới trên page: Hồ sơ hết hạn: đừng tự đốt! Mời cả nhóm xem.\nhttps://www.facebook.com/reel/777'])
        self.assertEqual([(x['ma'], x['kq']) for x in p.xem()['chia_se']], [('f1', 'ok')])
        self.assertIsNone(p._reel_cho(p._doc(), time.time()))                       # hôm nay đã chia sẻ: video thứ hai chờ ngày mai
        self.assertEqual(p._reel_cho(p._doc(), time.time() + 86400)['ma'], 'f2')
        self.assertIn('error', p.lam('nh_chia_se_hen', tt))
        tt2 = p.kiem(tt, time.time())
        self.assertEqual(p.su_kien(tt, tt2, time.time()), ['Nhóm Facebook: đã chia sẻ video mới vào nhóm'])
        self.assertNotIn('nh_chia_se_hen', [x[0] for x in p.lenh(tt2)])            # trang không gửi được lệnh này
        self.assertIsNone(nf.DuyetNhom(os.path.join(TMP, 'x.json'), TMP, nhom='', reel=lambda: [REEL])._reel_cho({}, time.time()))

    def test_loi_tinh_mot_lan_dang_nhap_khong_tinh(self):
        p, _ = chia([REEL], loi='Không thấy ô viết bài trên trang nhóm.')
        p.lam('nh_chia_se_hen', {})
        doi(p)
        cs = p.xem()['chia_se'][0]
        self.assertEqual((cs['kq'], cs['ly']), ('loi', 'Không thấy ô viết bài trên trang nhóm.'))
        self.assertIsNone(p._reel_cho(p._doc(), time.time() + 86400))              # video lỗi không thử lại; không có video khác
        self.assertIn('không được', p.su_kien({'co': True}, p.kiem({'co': True}, time.time()), time.time())[0])
        p2, _ = chia([REEL], dang_nhap=True)
        p2.lam('nh_chia_se_hen', {})
        doi(p2)
        so = p2._doc()
        self.assertEqual((so.get('chia_se'), so['dang_nhap']), (None, True))
        self.assertEqual(p2.hen(p2.kiem(None, self.gio(10)), self.gio(10)), [])     # chờ chủ đăng nhập lại

    def test_tam_dung_va_link_la_khong_chia_se(self):
        p, _ = chia([dict(REEL, link='https://evil.example/reel/1'), dict(REEL, ma='f3', link='https://www.facebook.com/groups/9/posts/1')])
        self.assertIsNone(p._reel_cho(p._doc(), time.time()))
        p, _ = chia([REEL])
        p.lam('nh_tam_dung', {})
        tt = p.kiem(None, self.gio(10))
        self.assertEqual(p.hen(tt, self.gio(10)), [])
        self.assertIn('tạm dừng', p.lam('nh_chia_se_hen', tt)['error'])

    def test_mac_dinh_tat_chi_chu_bat_moi_chia_se(self):
        p, trang = chia([REEL], bat=False)
        tt = p.kiem(None, self.gio(10))
        self.assertEqual((tt['chia_se_bat'], tt['chia_se_cho'], p.xem()['chia_se_bat']), (False, False, False))
        so = p._doc()
        so['lan_cuoi'] = self.gio(10)
        p._ghi(so)
        self.assertEqual(p.hen(p.kiem(None, self.gio(10)), self.gio(10)), [])
        self.assertIn('error', p.lam('nh_chia_se_hen', tt))
        self.assertEqual(trang, [])                                                 # không mở Chrome tới nhóm
        self.assertIn('nh_chia_se_bat', [x[0] for x in p.lenh(tt)])               # công tắc có trên màn
        self.assertIn('Đã bật', p.lam('nh_chia_se_bat', tt)['msg'])
        self.assertEqual(p.hen(p.kiem(None, self.gio(10)), self.gio(10)), ['nh_chia_se_hen'])
        self.assertIn('chỉ đăng lên page', p.lam('nh_chia_se_bat', tt)['msg'])
        self.assertFalse(p.kiem(None, self.gio(10))['chia_se_cho'])
        with open(os.path.join(HERE, 'src', 'host-moi', 'man', 'nhom-facebook.js'), encoding='utf-8') as f:
            self.assertIn("'chia-se':['nh_chia_se_bat']", f.read())

    def test_cau_dan_ngan_khong_bieu_tuong(self):
        self.assertEqual(nf.cau_dan({'tieu_de': 'Phân loại phế liệu tại nhà', 'link': 'https://www.facebook.com/reel/1'}),
                         'Video mới trên page: Phân loại phế liệu tại nhà. Mời cả nhóm xem.\nhttps://www.facebook.com/reel/1')
        self.assertEqual(nf.cau_dan({'tieu_de': '📁', 'link': 'https://www.facebook.com/reel/1'}), 'Video mới trên page, mời cả nhóm xem.\nhttps://www.facebook.com/reel/1')

    def test_lap_vao_may_chu(self):
        with open(os.path.join(HERE, 'thienkhu', 'may_chu', 'phong.py'), encoding='utf-8') as f:
            self.assertIn('reel=TRUYEN_THONG.reel_da_dang', f.read())


class ChiDangLenPage(unittest.TestCase):
    """Luật chủ 14/12/2026: máy chỉ đăng lên page công ty. Page được ghim: mã trong cấu hình, không có thì page đã nối trước."""
    def g(self, ds):
        g = b95.GraphGia()
        goc = g.goi

        def goi(ma, duong, tham=None, phuong='GET', truong=None, tep=None):
            if duong == '/me/accounts':
                g.goi_ds.append((phuong, duong, ma, truong, tep))
                return {'data': [{'id': i, 'name': 'Page ' + i, 'access_token': 'EA' + i * 20} for i in ds]}
            return goc(ma, duong, tham, phuong, truong, tep)
        g.goi = goi
        return g

    def test_nhieu_page_khong_ghim_thi_khong_doan(self):
        p, _, _, _ = b95.tt_moi(graph=self.g(['111', '222']))
        page, loi = p.noi(ep=True)
        self.assertIsNone(page)
        self.assertIn('facebook_page_id', loi)

    def test_page_da_noi_duoc_ghim_khi_doi_ma(self):
        p, _, _, d = b95.tt_moi(graph=self.g(['222']))
        self.assertEqual(p.noi(ep=True)[0]['id'], '222')                     # một page: nhận
        p.g = self.g(['111', '222'])
        p.doc_ma = lambda: (b95.MA_NGUOI, 2.0)                                 # mã mới quản lý thêm page khác, page khác xếp trước
        self.assertEqual(p.noi()[0]['id'], '222')
        q = fbm.TruyenThong(os.path.join(d, 'so.json'), os.path.join(d, 'anh'), os.path.join(d, 'facebook-page.khoa'), doc_ma=lambda: (b95.MA_NGUOI, 3.0),
                            graph=self.g(['111']), bao_ve=b95.BoBoc.bao, mo_bao_ve=b95.BoBoc.mo)
        self.assertEqual(q.noi(ep=True)[0]['id'], '222')                     # khởi động lại, mã chỉ có page khác: vẫn page cũ, không đổi sang page lạ
        r = fbm.TruyenThong(os.path.join(d, 'so.json'), os.path.join(d, 'anh'), os.path.join(d, 'facebook-page.khoa'), doc_ma=lambda: (b95.MA_NGUOI, 3.0),
                            graph=self.g(['111', '222']), page_id='111', bao_ve=b95.BoBoc.bao, mo_bao_ve=b95.BoBoc.mo)
        self.assertEqual(r.noi(ep=True)[0]['id'], '111')                     # cấu hình ghi page nào thì đúng page đó


TRANG_NHOM = '''<!DOCTYPE html><html><head><meta charset="utf-8"><title>Nhóm</title></head><body style="margin:0">
<div style="padding:40px"><div role="button" tabindex="0" id="soan" style="padding:20px;width:400px"><span>Bạn viết gì đi...</span></div></div>
<script>
window.daDang=[];
document.getElementById('soan').onclick=()=>{const d=document.createElement('div');d.setAttribute('role','dialog');
  d.innerHTML='<h2>Tạo bài viết</h2><div contenteditable="true" role="textbox" id="o" style="min-height:80px;width:500px"></div>'
    +'<div role="button" aria-label="Đăng" aria-disabled="true" id="dang" style="padding:10px;width:200px">Đăng</div>';
  const v=document.createElement('div');v.setAttribute('role','dialog');v.setAttribute('aria-label','Tạo bài viết');v.innerHTML='<div role="button">Đóng</div>';
  document.body.appendChild(d);document.body.appendChild(v);const o=d.querySelector('#o'),b=d.querySelector('#dang');if(!window.khongTro)o.focus();
  o.addEventListener('input',()=>b.setAttribute('aria-disabled',o.innerText.trim()?'false':'true'));
  b.onclick=()=>{if(b.getAttribute('aria-disabled')==='true')return;daDang.push(o.innerText);d.remove();v.remove()};
  addEventListener('keydown',e=>{if(e.key==='Escape'&&d.isConnected){daDang.push('Esc');d.remove();v.remove()}})};
</script></body></html>'''


class _May(b96._May):
    def do_GET(self):
        if self.path.startswith('/groups/125'):                         # nhóm chuyển hướng sang trang khác
            self.send_response(302)
            self.send_header('Location', '/groups/123/pending_posts')
            self.send_header('Content-Length', '0')
            self.end_headers()
            return
        if self.path.rstrip('/') in ('/groups/123', '/groups/124'):
            b = (TRANG_NHOM if self.path.startswith('/groups/123') else TRANG_NHOM.replace('Bạn viết gì đi...', 'Tham gia nhóm')).encode()
            self.send_response(200)
            self.send_header('Set-Cookie', 'c_user=1; Path=/')
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(b)))
            self.end_headers()
            self.wfile.write(b)
            return
        b96._May.do_GET(self)


@unittest.skipUnless(trinh_duyet(), 'máy này không có Chrome/Edge')
class DangNhomGiaLap(unittest.TestCase):
    """Chrome thật (ẩn, hồ sơ tạm) trên trang nhóm giả lập: mở ô viết bài, gõ câu dẫn, bấm Đăng; thử thì Esc; trang lạ thì không đăng."""

    @classmethod
    def setUpClass(cls):
        cls.may = http.server.ThreadingHTTPServer(('127.0.0.1', 0), _May)
        cls.may.handle_error = lambda *a: None
        threading.Thread(target=cls.may.serve_forever, daemon=True).start()
        cls.goc = 'http://127.0.0.1:%d' % cls.may.server_address[1]
        co = ['--headless=new', '--no-proxy-server', '--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1', '--disable-background-networking',
              '--disable-extensions', '--window-size=1200,900'] + (['--no-sandbox'] if sys.platform.startswith('linux') else [])
        cls.c = cn.Chrome(trinh_duyet(), tempfile.mkdtemp(), ngu=lambda a, b: time.sleep(0.05), them_co=co)

    @classmethod
    def tearDownClass(cls):
        cls.c.dong()
        if cls.c.tt:
            cls.c.tt.kill()
            cls.c.tt.wait(10)
        cls.may.shutdown()
        cls.may.server_close()

    def trang(self, nhom='123'):
        self.c.mo(self.goc + '/groups/' + nhom)
        t = cn.DangNhom(self.c, self.goc + '/groups/' + nhom)
        self.assertEqual(t.vao(), 'ok')
        return t

    def test_dang_that_va_thu(self):
        t = self.trang()
        chu = 'Video mới trên page: Phân loại phế liệu. Mời cả nhóm xem.\nhttps://www.facebook.com/reel/777'
        self.assertEqual(t.dang(chu, thu=True), 'thu')
        self.assertEqual(self.c.jj('JSON.stringify(window.daDang)'), ['Esc'])
        self.assertEqual(t.dang(chu), 'xong')
        da = self.c.jj('JSON.stringify(window.daDang)')
        self.assertEqual((len(da), dn.chuan(da[-1])), (2, dn.chuan(chu)))
        self.assertIsNone(self.c.js('window.__bam'))
        self.c.js('window.khongTro=true')                                  # ô chữ chưa có con trỏ: máy chủ bấm vào ô trước
        self.assertEqual(t.dang('Câu thứ hai\nhttps://www.facebook.com/reel/778'), 'xong')
        self.assertEqual(len(self.c.jj('JSON.stringify(window.daDang)')), 3)
        self.c.dong()

    def test_khong_co_o_viet_bai_thi_khong_dang(self):
        t = self.trang('124')
        with self.assertRaisesRegex(cn.LoiChrome, 'Không thấy ô viết bài'):
            t.dang('x\nhttps://www.facebook.com/reel/1')
        self.assertEqual(self.c.jj('JSON.stringify(window.daDang)'), [])
        self.c.dong()

    def test_trang_khac_nhom_thi_dung(self):
        self.c.mo(self.goc + '/groups/125')
        with self.assertRaisesRegex(cn.LoiChrome, 'trang chính của nhóm'):
            cn.DangNhom(self.c, self.goc + '/groups/125').vao()
        self.c.dong()


if __name__ == '__main__':
    unittest.main()
