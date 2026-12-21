# -*- coding: utf-8 -*-
"""B126: tự đăng tin tuyển dụng vào nhóm việc làm (luật chủ 18/12/2026). Tối đa 4 nhóm một ngày, cách nhau 15 phút, 7:30-10:30, mỗi nhóm một lần
mỗi 7 ngày; nhóm còn bài chờ duyệt thì bỏ qua; bài đã có trên Facebook thì không đăng trùng; bốn câu mở xoay vòng, kèm ảnh poster; Facebook chặn thì
dừng cả ngày và báo chủ. Phần trình duyệt chạy trên trang giả lập ở 127.0.0.1: không mở Facebook thật."""
import http.server
import threading
from unittest import mock

from khung import *  # noqa: F401,F403
from thienkhu import chrome_nhom as cn
from thienkhu import duyet_nhom as dn
from thienkhu import tuyen_dung as td
from thienkhu.phong import nhom_fb as nf

import test_b96_duyet_nhom as b96

NOW = time.mktime((2026, 12, 18, 8, 0, 0, 0, 0, -1))
NHOM = [{'id': '200', 'ten': 'Việc Làm Vùng A'}, {'id': '201', 'ten': 'TÌM VIỆC LÀM KHU B'}, {'id': '202', 'ten': 'Tuyển dụng gấp vùng C'},
        {'id': '300', 'ten': 'Mua bán đồ cũ vùng D'}, {'id': '123456789012', 'ten': 'Việc làm của nhóm đang duyệt'}]


def luc(h, m=0, ngay=18):
    return time.mktime((2026, 12, ngay, h, m, 0, 0, 0, -1))


class LuatTuyenDung(unittest.TestCase):
    def test_khung_gio_va_nhom_viec(self):
        self.assertEqual([td.trong_khung(luc(*x)) for x in ((7, 29), (7, 30), (10, 30), (10, 31))], [False, True, True, False])
        self.assertEqual([td.la_nhom_viec(g['ten']) for g in NHOM], [True, True, True, False, True])

    def test_gio_dang_gan_day(self):
        for gio, gan in (('2 giờ', True), ('Hôm qua', True), ('6 ngày', True), ('7 ngày', False), ('2 tuần', False), ('3 tháng', False), ('17 tháng 12 lúc 08:00', True),
                         ('10 tháng 12', False), ('December 17', True), ('December 1, 2026', False), ('', True), ('chữ lạ', True)):
            self.assertEqual(td.gan_day(gio, NOW), gan, gio)
        self.assertEqual([td.hom_nay_gio(g, NOW) for g in ('vừa xong', '20 phút', '2 giờ', '9 giờ', 'Hôm qua')], [True, True, True, False, False])

    def test_chon_nhom_va_han(self):
        ds = NHOM[:3]
        self.assertEqual(td.chon(ds, {}, NOW)[0]['id'], '200')
        t = {}
        td.ghi(t, luc=NOW - 6 * 86400, nhom='200', kq='ok')                 # 6 ngày trước: chưa đủ 7 ngày
        td.ghi(t, luc=NOW - 8 * 86400, nhom='201', kq='ok')                 # 8 ngày trước: được đăng lại
        td.ghi(t, luc=NOW - 86400, nhom='202', kq='cho')                    # còn bài chờ hôm qua: hôm nay xem lại
        self.assertEqual(td.chon(ds, t, NOW)[0]['id'], '202')                # nhóm chưa từng đăng đi trước nhóm đăng 8 ngày trước
        td.ghi(t, luc=NOW - 3600, nhom='202', kq='cho')
        self.assertEqual(td.chon(ds, t, NOW)[0]['id'], '201')
        td.ghi(t, luc=NOW - 600, nhom='x', kq='loi')
        self.assertIn('15 phút', td.chon(ds, t, NOW)[1])                     # lần thử lỗi cũng tính khoảng cách
        t = {}
        for i in range(4):
            td.ghi(t, luc=NOW - 7200 + i * 1000, nhom=str(i), kq='ok' if i < 3 else 'thay', hom_nay=True)
        self.assertIn('đủ 4', td.chon(ds, t, NOW)[1])                         # bài người khác đăng tay hôm nay cũng tính vào 4 nhóm
        self.assertIsNone(td.chon(ds, {'dung_ngay': td.ngay(NOW), 'dung_ly': 'x'}, NOW)[0])
        self.assertIsNotNone(td.chon(ds, {'dung_ngay': td.ngay(NOW - 86400)}, NOW)[0])
        self.assertIn('ngoài giờ', td.chon(ds, {}, luc(11))[1])

    def test_cau_mo_xoay_vong_va_chan(self):
        t = {}
        ra = []
        for _ in range(6):
            i = td.mo_ke(t, 4)
            ra.append(td.TEN_MO[i])
            t['mo_cuoi'] = i
        self.assertEqual(''.join(ra), 'ABCDAB')
        self.assertEqual(td.bai(' Mở ', 'Thân \n'), 'Mở\n\nThân')
        self.assertEqual(td.bi_chan('Bạn tạm thời bị chặn tính năng này'), 'tạm thời bị chặn')
        self.assertEqual(td.bi_chan('You’re Temporarily Blocked'), "you're temporarily blocked")
        self.assertEqual(td.bi_chan('Bài viết của bạn đang chờ quản trị viên phê duyệt'), '')


def noi_dung(mo=('a', 'c'), than=True, anh=True):
    d = tempfile.mkdtemp(dir=TMP)
    for k in mo:
        viet(os.path.join(d, 'mo-%s.txt' % k), 'Câu mở %s' % k.upper())
    if than:
        viet(os.path.join(d, 'than.txt'), 'Phần thân giữ nguyên.\nGọi số trên poster.')
    if anh:
        with open(os.path.join(d, 'poster.png'), 'wb') as f:
            f.write(b96.png(40))
    return d


class _NhomGia:
    """NhomViec giả: danh sách nhóm, bài của tài khoản trong từng nhóm, các bài đã đăng."""
    def __init__(self, may, url):
        self.may, self.url = may, url

    def ds_nhom(self, goc):
        self.may['goi'].append('ds')
        return None if self.may.get('dang_nhap') else list(self.may['nhom'])

    def bai_toi(self, muc):
        ma = self.url.rsplit('/', 1)[-1]
        self.may['goi'].append((muc, ma))
        return None if self.may.get('dang_nhap') else list(self.may['cho' if muc == 'my_pending_content' else 'da'].get(ma, []))

    def vao(self):
        return 'ok'

    def dang(self, chu, thu=False, anh=''):
        ma = self.url.rsplit('/', 1)[-1]
        if self.may.get('chan') == ma:
            raise cn.ChanFB('Facebook báo "tạm thời bị chặn".')
        self.may['dang'].append((ma, chu, os.path.basename(anh)))
        return 'xong'


def phong_td(nd=None, them=(), **may):
    d = tempfile.mkdtemp(dir=TMP)
    m = dict({'nhom': NHOM, 'cho': {}, 'da': {}, 'goi': [], 'dang': []}, **may)
    nd = nd or noi_dung()
    p = nf.DuyetNhom(os.path.join(d, 'nhom.json'), os.path.join(d, 'nhom'), nhom='123456789012', chrome=lambda: mock.Mock(),
                     tuyen_dung=lambda: nf.doc_tuyen_dung(nd), nhom_viec=lambda c, url: _NhomGia(m, url), nhom_them=list(them))
    return p, m


class NoiDungTuyenDung(unittest.TestCase):
    def test_doc_noi_dung_va_phan_thieu(self):
        r = nf.doc_tuyen_dung(noi_dung())
        self.assertEqual(([k for k, _ in r['mo']], r['than'][:9], os.path.basename(r['anh']), r['thieu']), (['A', 'C'], 'Phần thân', 'poster.png', ''))
        r = nf.doc_tuyen_dung(noi_dung(mo=(), than=False, anh=False))
        self.assertEqual(r['thieu'], 'câu mở (mo-a.txt tới mo-d.txt), phần thân (than.txt), ảnh poster (.png hay .jpg)')
        d = noi_dung()
        viet(os.path.join(d, 'than.txt'), 'x' * (nf.TD_CHU_TOI_DA + 1))         # chữ dài quá: coi như thiếu
        self.assertIn('phần thân', nf.doc_tuyen_dung(d)['thieu'])
        self.assertIn('ảnh poster', nf.doc_tuyen_dung(os.path.join(TMP, 'khong-co-thu-muc'))['thieu'])


class LuotTuyenDung(unittest.TestCase):
    def luot(self, p, now):
        with mock.patch('time.time', return_value=now):
            p.luot('tuyen_dung')

    def test_mot_ngay_dang_bo_qua_va_khoang_cach(self):
        p, m = phong_td(them=['https://www.facebook.com/groups/555555'], cho={'555555': [{'gio': '2 giờ'}]}, da={'200': [{'gio': '3 giờ'}]})
        tt = p.kiem(None, NOW)
        self.assertEqual((tt['td']['bat'], tt['td']['cho'], tt['td']['thieu']), (True, True, ''))
        self.assertEqual(p.hen(tt, NOW), ['nh_td_hen'])                      # khung đăng đi trước lượt duyệt
        self.assertEqual(p.hen(p.kiem(None, luc(7, 29)), luc(7, 29)), ['nh_luot_hen'])
        self.luot(p, NOW)
        self.assertEqual(m['dang'], [('201', 'Câu mở A\n\nPhần thân giữ nguyên.\nGọi số trên poster.', 'poster.png')])
        self.assertEqual(m['goi'][0], 'ds')
        so = p._sua(lambda so: so, ghi=False)['td']
        self.assertEqual([(x['nhom'], x['kq'], x['mo']) for x in so['dang']], [('201', 'ok', 'A'), ('200', 'thay', ''), ('555555', 'cho', '')])
        self.assertNotIn('123456789012', [g['id'] for g in so['nhom']])        # nhóm công ty đang duyệt không bao giờ nhận tin tuyển dụng
        self.assertNotIn('300', [g['id'] for g in so['nhom']])                 # nhóm không phải việc làm
        self.assertTrue(so['dang'][1]['hom_nay'])
        tt2 = p.kiem(tt, NOW + 600)
        self.assertEqual((tt2['td']['cho'], tt2['td']['hom_nay']), (False, 2))
        self.assertNotIn('nh_td_hen', p.hen(tt2, NOW + 600))                  # chưa đủ 15 phút
        su = p.su_kien(tt, tt2, NOW + 600)
        self.assertIn('Tin tuyển dụng, nhóm TÌM VIỆC LÀM KHU B: Đã đăng (câu mở A). Đã đăng tin tuyển dụng kèm ảnh poster.', su)
        self.assertEqual(sum('Tin tuyển dụng' in x for x in su), 3)
        self.luot(p, NOW + 16 * 60)
        self.assertEqual([(x[0], x[1][:8]) for x in m['dang']], [('201', 'Câu mở A'), ('202', 'Câu mở C')])     # câu mở kế tiếp trong các câu chủ có
        self.assertEqual(m['goi'].count('ds'), 1)                              # danh sách nhóm đọc lại mỗi ngày, không mỗi lượt
        self.luot(p, NOW + 32 * 60)
        self.assertEqual(len(m['dang']), 2)                                    # mọi nhóm đã có bài hay đã xem hôm nay
        self.assertFalse(p.kiem(None, NOW + 32 * 60)['td']['cho'])
        self.assertIn('nh_td_bat', [x[0] for x in p.lenh(tt)])

    def test_facebook_chan_thi_dung_ca_ngay(self):
        p, m = phong_td(nhom=NHOM[:2], chan='200')
        self.luot(p, NOW)
        tt = p.kiem(None, NOW + 20 * 60)
        self.assertIn('tạm thời bị chặn', tt['td']['dung'])
        self.assertEqual(p.can_de_y(tt, NOW)[0]['ma'], 'nhom-fb-td-chan')
        self.assertEqual(p.can_de_y(tt, NOW)[0]['muc'], 'cao')
        self.assertNotIn('nh_td_hen', p.hen(tt, NOW + 20 * 60))
        self.luot(p, NOW + 20 * 60)
        self.assertEqual(m['dang'], [])
        self.assertTrue(p.kiem(None, NOW + 86400)['td']['cho'])                # hôm sau chạy lại

    def test_thieu_noi_dung_tat_tam_dung_dang_nhap(self):
        p, m = phong_td(nd=noi_dung(mo=(), anh=False))
        tt = p.kiem(None, NOW)
        self.assertFalse(tt['td']['cho'])
        w = p.can_de_y(tt, NOW)[0]
        self.assertEqual((w['ma'], w['muc']), ('nhom-fb-td-thieu', 'vua'))
        self.assertIn('ảnh poster', w['text'])
        self.luot(p, NOW)
        self.assertEqual(m['goi'], [])                                         # thiếu nội dung: không mở Chrome
        p, m = phong_td()
        self.assertIn('Đã tắt', p.lam('nh_td_bat', {})['msg'])
        self.assertEqual((p.kiem(None, NOW)['td']['bat'], p.kiem(None, NOW)['td']['cho']), (False, False))
        p.lam('nh_td_bat', {})
        p.lam('nh_tam_dung', {})
        self.assertIn('tạm dừng', p.lam('nh_td_hen', {})['error'])
        p, m = phong_td(dang_nhap=True)
        self.luot(p, NOW)
        self.assertTrue(p.kiem(None, NOW)['dang_nhap'])
        self.assertEqual(m['dang'], [])

    def test_the_tren_man_nhom_facebook(self):
        for tep in (os.path.join(HERE, 'src', 'host-moi', 'man', 'nhom-facebook.js'), os.path.join(HERE, 'host-moi.html')):
            with open(tep, encoding='utf-8') as f:
                js = f.read()
            self.assertIn("tieu:'Tin tuyển dụng vào nhóm việc làm'", js)
            self.assertIn("td:['nh_td_bat']", js)
        x = phong_td()[0].xem()['td']
        self.assertEqual((x['bat'], x['toi_da'], x['dang'], x['nhom']), (True, 4, [], []))

    def test_khong_co_noi_dung_thi_phong_nhu_cu(self):
        p = nf.DuyetNhom(os.path.join(tempfile.mkdtemp(dir=TMP), 'n.json'), TMP, nhom='123456789012')
        self.assertEqual(p.kiem(None, NOW)['td'], {})
        self.assertNotIn('nh_td_bat', [x[0] for x in p.lenh({'co': True})])
        self.assertIsNone(p.xem()['td'])


SOAN = '''<!DOCTYPE html><html><head><meta charset="utf-8"><title>Nhóm</title></head><body style="margin:0">
<div style="padding:40px"><div role="button" tabindex="0" id="soan" style="padding:20px;width:400px"><span>Bạn viết gì đi...</span></div></div>
<script>
const NUT=%s,CHAN=%s,KIEU=%s;window.daDang=[];window.chon=0;
document.getElementById('soan').onclick=()=>{const d=document.createElement('div');d.setAttribute('role','dialog');
  d.innerHTML='<h2>Tạo bài viết</h2><div contenteditable="true" role="textbox" id="o" style="min-height:80px;width:500px"></div>'
    +(NUT?'<div role="button" aria-label="Ảnh/video" id="nutanh" style="padding:10px;width:200px">Ảnh</div>':'<input type="file" accept="image/*,video/*" multiple style="display:none">')
    +'<div role="button" aria-label="Đăng" aria-disabled="true" id="dang" style="padding:10px;width:200px">Đăng</div>';
  document.body.appendChild(d);const o=d.querySelector('#o'),b=d.querySelector('#dang');o.focus();
  const gan=i=>i.addEventListener('change',()=>{window.chon++;if(KIEU==='khong'||(KIEU==='bo1'&&window.chon===1))return;
    for(const f of i.files){const u=URL.createObjectURL(f);window.tep=f.name;
      if(KIEU==='nen')setTimeout(()=>{const n=document.createElement('div');n.style.cssText='width:300px;height:200px;background-image:url('+u+')';d.insertBefore(n,b)},600);
      else{const im=document.createElement('img');im.src=u;im.width=100;d.insertBefore(im,b)}}});
  const i0=d.querySelector('input[type=file]');if(i0)gan(i0);
  const na=d.querySelector('#nutanh');if(na)na.onclick=()=>{const i=document.createElement('input');i.type='file';i.accept='image/*';i.style.display='none';d.appendChild(i);gan(i);na.remove()};
  o.addEventListener('input',()=>b.setAttribute('aria-disabled',o.innerText.trim()?'false':'true'));
  b.onclick=()=>{if(b.getAttribute('aria-disabled')==='true')return;daDang.push({chu:o.innerText,anh:d.querySelectorAll('img,[style*="background-image"]').length,tep:window.tep||''});d.remove();
    if(CHAN){const a=document.createElement('div');a.setAttribute('role','dialog');a.innerText='Bạn tạm thời bị chặn. Chúng tôi giới hạn tần suất đăng bài.';document.body.appendChild(a)}};
  addEventListener('keydown',e=>{if(e.key==='Escape'&&d.isConnected){daDang.push('Esc');d.remove()}})};
</script></body></html>'''
TRANG = {
    '/groups/joins/': '<div role="main"><a href="/groups/200/"><div>Việc Làm Vùng A</div><div>3 bài mới</div></a><a href="https://www.facebook.com/groups/feed/">Bảng tin</a>'
                      '<a href="/groups/201">TÌM VIỆC LÀM KHU B</a><a href="/groups/201/members">Thành viên</a><a href="/groups/200/"><img alt=""></a></div>',
    '/groups/200/my_pending_content': '<div role="main"><div role="article"><a href="#">2 giờ</a><div>Bài đang chờ</div></div></div>',
    '/groups/201/my_posted_content': '<div role="main"><div role="article"><span>17 tháng 12 lúc 08:00</span><div role="article"><span>1 giờ</span>bình luận</div></div></div>',
    '/groups/205/my_pending_content': '<div role="main"><span>Không có bài viết nào</span></div>',
    '/groups/202': SOAN % ('false', 'false', '""'), '/groups/203': SOAN % ('false', 'true', '""'), '/groups/204': SOAN % ('true', 'false', '""'),
    '/groups/206': SOAN % ('true', 'false', '"nen"'), '/groups/207': SOAN % ('false', 'false', '"bo1"'), '/groups/208': SOAN % ('true', 'false', '"khong"'),
}


class _MayTD(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        p = self.path.split('?')[0]
        b = TRANG.get(p) or TRANG.get(p.rstrip('/'))
        if b is None:
            self.send_error(404)
            return
        b = (b if b.startswith('<!DOCTYPE') else '<!DOCTYPE html><html><head><meta charset="utf-8"></head><body>%s</body></html>' % b).encode()
        self.send_response(200)
        self.send_header('Set-Cookie', 'c_user=1; Path=/')
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)


@unittest.skipUnless(trinh_duyet(), 'máy này không có Chrome/Edge')
class TuyenDungGiaLap(unittest.TestCase):
    """Chrome thật (ẩn, hồ sơ tạm) trên trang giả lập: đọc nhóm đã tham gia, bài của tài khoản, gắn ảnh vào hộp soạn rồi đăng, nhận ra hộp chặn."""

    @classmethod
    def setUpClass(cls):
        cls.may = http.server.ThreadingHTTPServer(('127.0.0.1', 0), _MayTD)
        cls.may.handle_error = lambda *a: None
        threading.Thread(target=cls.may.serve_forever, daemon=True).start()
        cls.goc = 'http://127.0.0.1:%d' % cls.may.server_address[1]
        co = ['--headless=new', '--no-proxy-server', '--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1', '--disable-background-networking',
              '--disable-extensions', '--window-size=1200,900'] + (['--no-sandbox'] if sys.platform.startswith('linux') else [])
        cls.c = cn.Chrome(trinh_duyet(), tempfile.mkdtemp(), ngu=lambda a, b: time.sleep(0.05), them_co=co)
        cls.anh = os.path.join(noi_dung(), 'poster.png')

    @classmethod
    def tearDownClass(cls):
        cls.c.dong()
        if cls.c.tt:
            cls.c.tt.kill()
            cls.c.tt.wait(10)
        cls.may.shutdown()
        cls.may.server_close()

    def test_doc_nhom_va_bai_cua_toi(self):
        self.c.mo(self.goc + '/groups/joins/')
        ds = cn.NhomViec(self.c, self.goc).ds_nhom(self.goc)
        self.assertEqual(ds, [{'id': '200', 'ten': 'Việc Làm Vùng A'}, {'id': '201', 'ten': 'TÌM VIỆC LÀM KHU B'}])
        self.assertEqual(cn.NhomViec(self.c, self.goc + '/groups/200').bai_toi('my_pending_content'), [{'gio': '2 giờ'}])
        self.assertEqual(cn.NhomViec(self.c, self.goc + '/groups/201').bai_toi('my_posted_content'), [{'gio': '17 tháng 12 lúc 08:00'}])
        self.assertEqual(cn.NhomViec(self.c, self.goc + '/groups/205').bai_toi('my_pending_content'), [])
        self.c.dong()

    def dang(self, nhom):
        self.c.mo(self.goc + '/groups/' + nhom)
        t = cn.NhomViec(self.c, self.goc + '/groups/' + nhom)
        self.assertEqual(t.vao(), 'ok')
        return t

    def test_dang_kem_anh(self):
        for nhom in ('202', '204'):                                          # ô chọn tệp có sẵn trong hộp soạn, hay phải bấm nút Ảnh/video trước
            t = self.dang(nhom)
            self.assertEqual(t.dang('Câu mở A\n\nPhần thân', anh=self.anh), 'xong')
            da = self.c.jj('JSON.stringify(window.daDang)')               # ô soạn có thể thêm dòng trống: mã so chữ đã chuẩn hoá, bài kiểm cũng vậy
            self.assertEqual([(dn.chuan(x['chu']), x['anh'], x['tep']) for x in da], [('câu mở a phần thân', 1, 'poster.png')])
            self.assertIsNone(self.c.js('window.__bam'))
        self.c.dong()

    def test_anh_hien_cham_hay_can_chon_lai(self):
        # B141: ảnh xem trước là nền ảnh hiện sau 0,6 giây; Facebook bỏ qua lần chọn tệp đầu
        for nhom, chon in (('206', 1), ('207', 2)):
            t = self.dang(nhom)
            self.assertEqual(t.dang('Câu mở C\n\nPhần thân', anh=self.anh), 'xong')
            da = self.c.jj('JSON.stringify(window.daDang)')
            self.assertEqual([(x['anh'], x['tep']) for x in da], [(1, 'poster.png')])
            self.assertEqual(self.c.js('window.chon'), chon)
        self.c.dong()

    def test_anh_khong_hien_thi_khong_dang(self):
        t = self.dang('208')
        with self.assertRaisesRegex(cn.LoiChrome, 'Ảnh chưa hiện trong hộp soạn .đã thử 3 lần'):
            t.dang('Câu mở D\n\nPhần thân', anh=self.anh)
        self.assertEqual(self.c.jj('JSON.stringify(window.daDang)'), ['Esc'])
        self.assertEqual(self.c.js('window.chon'), cn.ANH_THU)
        self.c.dong()

    def test_facebook_chan_sau_khi_bam_dang(self):
        t = self.dang('203')
        with self.assertRaisesRegex(cn.ChanFB, 'tạm thời bị chặn'):
            t.dang('Câu mở B\n\nPhần thân', anh=self.anh)
        self.c.dong()


if __name__ == '__main__':
    unittest.main()
