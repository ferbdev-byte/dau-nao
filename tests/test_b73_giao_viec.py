# -*- coding: utf-8 -*-
"""B73: màn Giao việc nói rõ giao cho ai. Máy chủ kể cho người giao từng người nhận được việc (máy đang mở hay tắt, chưa có Bàn Việc, mảng
phụ trách, loại việc làm được) và ghi dấu "đã xem" khi Bàn Việc của người nhận bày việc lên màn Việc của tôi (lệnh `thay` của giao_bam,
GIAO-THUC mục 23). Dấu đi im lặng: không vào lịch sử việc, không dòng báo, không dòng nhật ký. Giao cho người chưa có Bàn Việc thì câu trả
lời nói rõ việc phải chờ."""
from khung import *  # noqa: F401,F403
from unittest import mock

from thienkhu import giao_nguoi as gn
import test_b65_giao_viec as b65
from test_b65_giao_viec import T0
import test_b71_moi_mang as b71
import test_giao_dien as gd
from test_ban_viec_moi import BOC
from test_b62_responsive import GIAO_QL, HAI_KHUNG

sys.path.insert(0, os.path.join(GOC, 'tram'))
import giao_viec  # noqa: E402


class DaXem(b65.Nen):
    """Lệnh `thay`: người được giao đã thấy việc trên màn của họ."""

    def thay(self, ban, ma):
        return gn.tra_loi(self.so, self.sd, ban, {}, ma, 'thay', {}, self.now)

    def test_nguoi_nhan_thay_thi_nguoi_giao_biet(self):
        ma = self.g(den='Nhân viên D')
        self.assertEqual(self.dg('Nhân viên A', ma)['thay'], {})
        self.now += 300
        v, loi, doi = self.thay('NhanvienD', ma)
        self.assertEqual((loi, doi), ('', True))
        self.assertEqual(self.dg('Nhân viên A', ma)['thay'], {'Nhân viên D': T0 + 300})
        self.assertEqual(self.so['viec'][ma]['tt'], 'cho')                          # xem chưa phải là nhận

    def test_lan_hai_khong_doi_va_khong_vao_lich_su(self):
        ma = self.g(den='Nhân viên D')
        lich = list(self.so['viec'][ma]['lich'])
        self.thay('NhanvienD', ma)
        self.now += 600
        v, loi, doi = self.thay('NhanvienD', ma)
        self.assertEqual((loi, doi, v['thay']), ('', False, {'Nhân viên D': T0}))
        self.assertEqual(self.so['viec'][ma]['lich'], lich)

    def test_nguoi_khong_duoc_giao_khong_ghi_dau(self):
        ma = self.g(den='Nhân viên D')
        for ban in ('Admin', 'NhanvienB'):                                              # người giao, và người quyền cao nhìn thấy việc
            v, loi, doi = self.thay(ban, ma)
            self.assertEqual((doi, v['thay']), (False, {}), ban)

    def test_gui_nhieu_nguoi_thi_ghi_tung_nguoi(self):
        ma = self.g(kieu='ai_truoc', ung=['Nhân viên D', 'Nhân viên E'])
        self.thay('NhanvienE', ma)
        self.assertEqual(list(self.dg('Nhân viên A', ma)['thay']), ['Nhân viên E'])

    def test_giao_lai_thi_xoa_dau_cua_nguoi_cu(self):
        ma = self.g(den='Nhân viên D')
        self.thay('NhanvienD', ma)
        self.b('Admin', ma, 'giao_lai', cho='Nhân viên E')
        self.assertEqual(self.dg('Nhân viên A', ma)['thay'], {})

    def test_viec_ghi_tu_ban_truoc_chua_co_dau(self):
        ma = self.g(den='Nhân viên D')
        del self.so['viec'][ma]['thay']                                             # sổ ghi trước khi có dấu
        self.assertEqual(self.dg('Nhân viên A', ma)['thay'], {})
        self.thay('NhanvienD', ma)
        self.assertEqual(list(self.dg('Nhân viên A', ma)['thay']), ['Nhân viên D'])


class GiaoChoAiQuaKenh(unittest.TestCase):
    setUp, k, dien_ban = b65.QuaKenh.setUp, b65.QuaKenh.k, b65.QuaKenh.dien_ban

    def test_nguoi_giao_thay_tung_nguoi_nhan_duoc_viec(self):
        """Người quyền cao nhất: mỗi người kèm máy đang mở, mảng phụ trách, loại việc làm được. Người thường không nhận phần đó."""
        self.dien_ban()
        mc.giao_nguoi.sua('sua_nguoi', 'Nhân viên D: khách=Thép A')
        mc.giao_nguoi.sua('sua_nguoi', 'Nhân viên F: bàn=')                                # Nhân viên F chưa có bàn
        with mock.patch.object(mc.nhan_tin, '_dang_mo', return_value=frozenset(['Nhân viên D'])):
            r = {p['ten']: p for p in self.k('Admin', 'giao_ds')['nguoi']}
            thuong = self.k('NhanvienD', 'giao_ds')['nguoi']
        self.assertEqual((r['Nhân viên D']['co_ban'], r['Nhân viên D']['mo'], r['Nhân viên E']['mo'], r['Nhân viên F']['co_ban'], r['Nhân viên F']['mo']), (True, True, False, False, False))
        self.assertEqual(r['Nhân viên D']['phu_trach']['khach'], ['Thép A'])
        sd = mc.giao_nguoi.so_do()
        self.assertEqual(r['Nhân viên D']['lam_duoc'], [x['ten'] for x in sd['loai_viec'] if 'Nhân viên D' in x['nguoi']])
        self.assertTrue(r['Nhân viên D']['lam_duoc'])
        self.assertEqual({k for p in thuong for k in p}, {'ten', 'co_ban', 'vai_tro'})

    def test_dau_da_xem_qua_kenh_khong_len_nhat_ky(self):
        self.dien_ban()
        ma = self.k('Admin', 'giao_gui', noi_dung='soạn hợp đồng xyz', den='Nhân viên D')['ma']
        n = len(list(mc.nen.events))
        r = self.k('NhanvienD', 'giao_bam', ma=ma, lenh='thay')
        self.assertNotIn('error', r)
        self.assertEqual(list(self.k('NhanvienA', 'giao_ds')['da_giao'][0]['thay']), ['Nhân viên D'])
        self.assertEqual(list(self.k('NhanvienD', 'giao_ds')['cua_toi'][0]['thay']), ['Nhân viên D'])      # bàn người nhận biết đã báo, không báo lại
        self.assertEqual(len(list(mc.nen.events)), n)

    def test_giao_cho_nguoi_chua_co_ban_viec_thi_noi_ro_viec_cho(self):
        self.dien_ban()
        mc.giao_nguoi.sua('sua_nguoi', 'Nhân viên F: bàn=')
        r = self.k('Admin', 'giao_gui', noi_dung='sửa máy in phòng kế toán', den='Nhân viên F')
        self.assertIn('Nhân viên F chưa có Bàn Việc', r['msg'])
        self.assertIn('chờ', r['msg'])
        self.assertEqual(mc.giao_nguoi._doc()['viec'][r['ma']]['tt'], 'cho')
        self.assertNotIn('chưa có Bàn Việc', self.k('Admin', 'giao_gui', noi_dung='soạn hợp đồng xyz', den='Nhân viên D')['msg'])


class DauDiImLang(unittest.TestCase):
    """Bàn Việc chở lệnh `thay` qua hộp thư như mọi lệnh, nhưng người dùng không bấm gì nên trang không được báo gì."""
    setUp, bv, tick, hop = b71.GiaoQuaHopThu.setUp, b71.GiaoQuaHopThu.bv, b71.GiaoQuaHopThu.tick, b71.GiaoQuaHopThu.hop

    def test_di_hop_thu_khong_dong_bao_nao(self):
        sep, lan = self.bv('Admin'), self.bv('NhanvienD')
        self.tick()
        sep.hoi('giao_gui', {'noi_dung': 'soạn hợp đồng xyz', 'den': 'Nhân viên D'})
        self.tick()
        ma = sep.xem()['ds']['da_giao'][0]['ma']
        self.assertTrue(lan.hoi('giao_bam', {'ma': ma, 'lenh': 'thay'})['cho_gui'])
        self.assertEqual(lan.xem()['cho_gui'], [])                                  # trang không ghi "đang gửi 1 lệnh"
        lan.hoi('giao_bam', {'ma': ma, 'lenh': 'thay'})                             # mở lại trang lúc chưa gửi được: không chất thêm phiếu
        self.assertEqual(lan.chan_doan()['cho'], 1)                                 # chẩn đoán vẫn đếm đủ phiếu
        self.tick()
        self.assertEqual(lan.xem()['tra'], [])                                      # không dòng "đã gửi"
        self.assertEqual(os.listdir(self.hop('NhanvienD', 'giao-hoi')), [])
        self.tick()
        self.assertEqual(list(sep.xem()['ds']['da_giao'][0]['thay']), ['Nhân viên D'])

    def test_may_chu_ban_cu_tu_choi_cung_khong_bao(self):
        lan = self.bv('NhanvienD')
        lan.hoi('giao_bam', {'ma': 'gv-1', 'lenh': 'thay'})
        lan.hoi('giao_bam', {'ma': 'gv-1', 'lenh': 'nhan'})
        lan.gui = lambda loai, d: {'error': 'Lệnh không hợp lệ.'}                   # kênh bàn nối lại, máy chủ chưa biết lệnh thay
        self.assertEqual(lan.gui_lai(), 2)
        self.assertEqual([x['loi'] for x in lan.xem()['tra']], ['Lệnh không hợp lệ.'])      # chỉ lệnh người dùng bấm mới được báo

    def test_lenh_im_lang(self):
        self.assertTrue(giao_viec.im('giao_bam', {'lenh': 'thay'}))
        for loai, d in (('giao_bam', {'lenh': 'nhan'}), ('giao_gui', {'lenh': 'thay'}), ('giao_bam', None)):
            self.assertFalse(giao_viec.im(loai, d), (loai, d))


# thẻ xác nhận mẫu của lệnh đọc việc (giao_doc): máy đề xuất Bình
DOC = {'doc': {'tieu_de': 'Soạn báo giá nhôm', 'khach': '', 'loai': '', 'han': '', 'ghi_chu': '', 'ro': True},
       'de_xuat': {'chon': 'Bình', 'ung_vien': [{'ten': 'Bình', 'ly_do': 'Đang có 2 việc'}], 'khac': []}, 'trung': []}
# Bàn Việc giả ngay trong trình duyệt cho cổng giao-viec: đọc việc trả thẻ mẫu, lệnh gửi và bấm ghi vào window.__gui
GIA = ("window.__gui=[];(function(){var F=window.fetch,R=function(s){return Promise.resolve(new Response(s,{status:200,headers:{'Content-Type':'application/json'}}))};"
       "window.fetch=function(u,o){var b=String((o||{}).body||'');if(String(u).indexOf('/api/giao-viec')<0)return F.apply(this,arguments);"
       "if(b.indexOf('giao_doc')>=0)return R(%s);window.__gui.push(JSON.parse(b));return R('{\"ok\":true,\"msg\":\"Đã giao.\"}')}})()"
       % json.dumps(json.dumps(DOC, ensure_ascii=False), ensure_ascii=False))
# chữ của ba bước gửi, xem, nhận trên thẻ một việc đã giao, kèm bước nào đã xong
BUOC = ("(function(ma){return [].map.call(document.querySelectorAll('#g-ds .m-giao-the[data-ma='+ma+'] .m-giao-buoc li'),"
        "function(e){return (e.classList.contains('xong')?'+':e.classList.contains('canh')?'!':'-')+e.textContent}).join('|')})")


def viec_mau(ma, **o):
    x = {'ma': ma, 'tu': 'Nhân viên A', 'kieu': 'mot', 'den': 'Nhân viên D', 'phu': [], 'ung': [], 'nhan': {}, 'chiu': 'Nhân viên D', 'tieu_de': 'Soạn hợp đồng ' + ma,
         'noi_dung': 'Soạn hợp đồng ' + ma, 'ghi_chu': '', 'khach': '', 'sdt': '', 'loai': '', 'han': '', 'tep': '', 'ten_tep': '', 'luc': int(time.time()) - 600,
         'tt': 'cho', 'ly_do': '', 'doi': 0, 'nhac': {}, 'ket': None, 'ket_cu': [], 'lan': 0, 'chuyen': None, 'so_chuyen': 0, 'sua': 0, 'phai_xem': False,
         'bo_sung': [], 'phan': {}, 'lich': [], 'xem': [], 'chuyen_nhieu': '', 'uu_tien': '', 'nhac_tay': None, 'thay': {}}
    x.update(o)
    return x


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class ManGiaoViec(unittest.TestCase):
    """Màn Giao việc trong trình duyệt thật: trước khi gõ đã thấy giao cho ai, chọn thẳng được người, người chưa có Bàn Việc thì nói rõ,
    việc đã giao kể đã gửi tới ai, ai đã xem, ai đã nhận."""

    def cho(self, js, han=10):
        het = time.time() + han
        while not self.td.tinh('!!(' + js + ')'):
            if time.time() > het:
                self.fail('chờ quá %d giây: %s' % (han, js))
            time.sleep(0.05)

    def mo(self, man='giao', giao=GIAO_QL, kich='1366x768', thay="document.getElementById('g-ng')&&document.querySelector('#g-ng [data-ng]')"):
        url = ban_viec_thu(self, 'du-man')
        td = self.td = TrinhDuyet('thuong', kich)
        self.addCleanup(td.dong)
        td.den(url)
        td.tinh("localStorage.setItem('bv-hd','1');localStorage.removeItem('hm-hieu-ung')")
        td.tai_lai()
        self.cho("document.querySelector('#bd-sao .bd-nut')")
        td.tinh(BOC)
        td.tinh(GIA)
        td.tinh('window.__them=%s;HM.api.hoiNgay().then(function(){return 1})' % json.dumps({'giao': giao}, ensure_ascii=False))
        td.tinh("location.hash='#/man/%s'" % man)
        self.cho(thay)
        self.cho("!document.getElementById('hm-man').getAnimations().some(function(a){return a.playState==='running'})")
        return td

    def bam_nguoi(self, ten):
        self.td.tinh("document.querySelector('#g-ng [data-ng=%s]').click();%s" % (json.dumps(ten, ensure_ascii=False), HAI_KHUNG))

    def go(self, chu='Soạn báo giá nhôm'):
        self.td.tinh("document.getElementById('g-chu').value=%s;1" % json.dumps(chu, ensure_ascii=False))

    def gui(self):
        return json.loads(self.td.tinh("JSON.stringify(window.__gui)"))

    def test_truoc_khi_go_da_thay_giao_cho_ai(self):
        td = self.mo()
        self.assertEqual(td.tinh("[].map.call(document.querySelectorAll('#g-ng .m-giao-co [data-ng]'),function(e){return e.dataset.ng}).join('|')"), 'Bình|Dung|Em|Chi')      # máy đang mở đứng trước
        self.assertEqual(td.tinh("[].map.call(document.querySelectorAll('#g-ng .m-giao-chua [data-ng]'),function(e){return e.dataset.ng}).join('|')"), 'Giang')
        chu = lambda ten: ' '.join(td.tinh("document.querySelector('#g-ng [data-ng=%s]').innerText" % json.dumps(ten, ensure_ascii=False)).split())
        for ten, co in (('Bình', ('Kinh doanh', 'Đang mở', 'Hợp đồng', 'Thép Tuấn Phát')), ('Chi', ('Kế toán', 'Đang tắt', 'Báo giá, Công nợ', 'Nhôm Tân Á')), ('Giang', ('Lái xe', 'Chưa có Bàn Việc'))):
            for x in co:
                self.assertIn(x, chu(ten), ten)
        cach = td.tinh("[].map.call(document.querySelectorAll('#g-moi .m-giao-cach li'),function(e){return e.textContent}).join('|')")
        self.assertEqual(len(cach.split('|')), 4, cach)
        for x in ('gõ việc', 'đề xuất người hợp mảng', 'đổi người', 'Giao', 'Việc của tôi', 'Nhận'):
            self.assertIn(x, cach)
        self.assertIn('Chưa chọn ai', td.tinh("document.getElementById('g-cho').textContent"))
        self.assertTrue(td.tinh("document.querySelector('[data-lam=g-thang]').hidden"))
        self.assertEqual(td.loi, [], td.loi)

    def test_chon_thang_nguoi_nhan(self):
        """Bấm một người rồi bấm Giao cho <tên>: việc đi thẳng tới người đó, không buộc qua thẻ đề xuất. Giao xong thì ô gõ và lựa chọn về trống."""
        td = self.mo()
        self.bam_nguoi('Chi')
        self.assertEqual(td.tinh("document.querySelector('#g-ng [data-ng=Chi]').getAttribute('aria-pressed')+'|'+document.querySelector('[data-lam=g-thang]').hidden"
                                 "+'|'+document.querySelector('[data-lam=g-thang]').textContent"), 'true|false|Giao cho Chi')
        self.assertIn('Giao cho Chi', td.tinh("document.getElementById('g-cho').textContent"))
        self.go()
        td.tinh("document.querySelector('[data-lam=g-thang]').click()")
        self.cho("window.__gui.length")
        g = self.gui()
        self.assertEqual(len(g), 1, g)
        self.assertEqual((g[0]['loai'], g[0]['d']['den'], g[0]['d']['noi_dung'], g[0]['d']['de_xuat'], g[0]['d']['kieu']), ('giao_gui', 'Chi', 'Soạn báo giá nhôm', 'Bình', 'mot'))
        self.cho("document.getElementById('g-chu').value===''&&document.getElementById('g-the').hidden")
        self.assertEqual(td.tinh("document.querySelectorAll('#g-ng [aria-pressed=true]').length+'|'+document.querySelector('[data-lam=g-thang]').hidden"), '0|true')
        self.assertEqual(td.loi, [], td.loi)

    def test_doi_nguoi_o_buoc_de_xuat(self):
        """Thẻ xác nhận đang mở: bấm một người ở danh sách là đổi người nhận (ô tròn nếu máy cũng đề xuất họ, không thì ô Hay người khác)."""
        td = self.mo()
        self.go()
        td.tinh("document.querySelector('[data-lam=g-doc]').click()")
        self.cho("document.querySelector('#g-the [name=den]')")
        self.assertEqual(td.tinh("document.querySelector('#g-the [name=den]:checked').value+'|'+document.querySelector('#g-the [name=khac]').value"), 'Bình|')
        self.assertIn('Giang (chưa có Bàn Việc)', td.tinh("[].map.call(document.querySelector('#g-the [name=khac]').options,function(o){return o.textContent}).join('|')"))
        self.bam_nguoi('Dung')
        self.assertEqual(td.tinh("document.querySelector('#g-the [name=khac]').value"), 'Dung')
        self.bam_nguoi('Bình')
        self.assertEqual(td.tinh("document.querySelector('#g-the [name=den]:checked').value+'|'+document.querySelector('#g-the [name=khac]').value"), 'Bình|')
        self.bam_nguoi('Dung')
        td.tinh("document.querySelector('[data-lam=g-giao]').click()")
        self.cho("window.__gui.length")
        d = self.gui()[0]['d']
        self.assertEqual((d['den'], d['de_xuat']), ('Dung', 'Bình'))
        self.assertGreaterEqual(d['doi'], 1)                                        # máy chủ học từ lần đổi người
        self.assertEqual(td.loi, [], td.loi)

    def test_nguoi_chua_co_ban_viec_phai_noi_ro(self):
        """Không giao âm thầm: chọn người chưa cài Bàn Việc là thấy ngay câu cảnh báo; bấm giao thì hỏi lại, nói rõ việc phải chờ."""
        td = self.mo()
        self.bam_nguoi('Giang')
        self.assertIn('chưa cài Bàn Việc nên chưa nhận được trên máy', td.tinh("document.getElementById('g-cho').textContent"))
        self.go()
        td.tinh("document.querySelector('[data-lam=g-thang]').click()")
        self.cho("document.querySelector('dialog.bv-hop[open]')")
        hoi = td.tinh("document.querySelector('dialog.bv-hop[open]').textContent")
        for x in ('Giang chưa cài Bàn Việc', 'chờ tới khi'):
            self.assertIn(x, hoi)
        self.assertEqual(self.gui(), [])
        td.tinh("document.querySelector('dialog.bv-hop[open] button[value=co]').click()")
        self.cho("window.__gui.length")
        self.assertEqual(self.gui()[0]['d']['den'], 'Giang')
        self.assertEqual(td.loi, [], td.loi)

    def test_viec_da_giao_noi_ro_gui_xem_nhan(self):
        g = json.loads(json.dumps(GIAO_QL))
        dg = {v['ma']: v for v in g['ds']['da_giao']}
        del dg['v02']['thay']                                                       # việc ghi từ máy chủ bản trước: chưa có dấu đã xem
        dg['v03'].update(den='Giang', chiu='Giang')                                 # giao cho người chưa có Bàn Việc
        dg['v11'].update(tt='cho', nhan={}, thay={})
        td = self.mo(giao=g)
        b = lambda ma: td.tinh("%s('%s')" % (BUOC, ma))
        self.assertEqual(b('v11'), '+Đã gửi tới Dung|-Dung chưa xem|-Dung chưa nhận')
        self.assertEqual(b('v12'), '+Đã gửi tới Em, Dung|+Em đã xem, Dung chưa xem|-Chưa ai nhận')
        self.assertEqual(b('v01'), '+Đã gửi tới Bình|+Bình đã xem|+Bình đã nhận lúc ' + td.tinh("HM.gv.gio(%d)" % dg['v01']['nhan']['Bình']))
        self.assertEqual(b('v02').split('|')[0], '+Đã gửi tới Chi')
        self.assertEqual(len(b('v02').split('|')), 2)                               # không có dữ liệu thì không bịa bước "đã xem"
        self.assertEqual(b('v03'), '+Đã ghi việc cho Giang|!Giang chưa có Bàn Việc nên chưa nhận được. Việc chờ tới khi Giang cài Bàn Việc.')
        self.assertEqual(b('v06') + b('v04'), '')                                   # việc đã xong, việc bị trả về: không còn chờ ai
        self.assertEqual(td.loi, [], td.loi)

    LUOI = ("JSON.stringify((function(){var B=function(s){return document.querySelector(s).getBoundingClientRect()},t=B('#g-than'),m=B('#g-moi'),a=B('#g-ai'),d=B('#g-ds');"
            "return {canh:a.left>=m.right&&Math.abs(a.top-m.top)<1,bang:Math.round(Math.abs(a.bottom-m.bottom)),duoi:a.top>=m.bottom,ho:Math.round(t.right-a.right),"
            "ds:Math.round(Math.abs(d.left-t.left)+Math.abs(d.right-t.right)),rong:Math.round(t.width),ngang:Math.max(0,document.documentElement.scrollWidth-innerWidth)}})())")

    def test_luoi_day_man_va_chon_nguoi_khong_ve_lai(self):
        """Hai thẻ đầu nằm cạnh nhau, cao bằng nhau, phủ hết bề ngang; chọn người hay có trạng thái mới không dựng lại nút nào, chữ đang gõ còn nguyên."""
        td = self.mo()
        r = json.loads(td.tinh(self.LUOI))
        self.assertGreater(r['rong'], 1200, r)
        self.assertEqual((r['canh'], r['bang'], r['ho'], r['ds'], r['ngang']), (True, 0, 0, 0, 0), r)
        self.go('đang gõ dở')
        td.tinh("window.__nut=[].slice.call(document.querySelectorAll('#g-than *'));window.__hc=new Set(document.getAnimations());1")
        self.assertGreater(td.tinh("window.__nut.length"), 60)
        self.bam_nguoi('Chi')
        td.tinh("HM.api.hoiNgay().then(function(){return 1})")
        td.tinh(HAI_KHUNG)
        r = json.loads(td.tinh("JSON.stringify({mat:window.__nut.filter(function(e){return !e.isConnected}).length,chu:document.getElementById('g-chu').value,"
                               "moi:document.getAnimations().filter(function(a){return !window.__hc.has(a)&&a.playState==='running'&&a.animationName}).map(function(a){return a.animationName})})"))
        self.assertEqual(r, {'mat': 0, 'chu': 'đang gõ dở', 'moi': []})
        self.assertEqual(td.loi, [], td.loi)

    def test_man_hep_xep_doc(self):
        td = self.mo(kich='phong-200')
        r = json.loads(td.tinh(self.LUOI))
        self.assertEqual((r['duoi'], r['ho'], r['ngang']), (True, 0, 0), r)
        self.assertEqual(td.loi, [], td.loi)

    def test_viec_cua_toi_bao_da_thay_mot_lan(self):
        """Màn Việc của tôi bày việc lên là Bàn Việc tự báo "đã thấy", mỗi việc một lần; việc đã báo, việc người khác đã nhận trước và việc từ
        máy chủ bản cũ (chưa có dấu) thì không gửi gì."""
        cu = viec_mau('gv-cu')
        del cu['thay']
        ds = {'bat': True, 'ten': 'Nhân viên D', 'cao_nhat': False, 'quan_ly': False, 'tu_giao': False, 'claude': False, 'loai_viec': [], 'nguoi': [], 'luc': int(time.time()),
              'cua_toi': [viec_mau('gv-moi'), viec_mau('gv-roi', thay={'Nhân viên D': 5}), cu,
                          viec_mau('gv-khac', kieu='ai_truoc', den='Nhân viên E', ung=['Nhân viên D', 'Nhân viên E'], nhan={'Nhân viên E': 9}, tt='nhan')],
              'cung_lam': [viec_mau('gv-phu', den='Nhân viên E', phu=['Nhân viên D'], kieu='cung')], 'da_giao': [], 'theo_doi': []}
        td = self.mo('viec', {'ds': ds, 'cho_gui': [], 'tra': []}, thay="document.querySelector('.m-viec .m-v-the')")
        self.cho("window.__gui.length>=2")
        td.tinh("HM.api.hoiNgay().then(function(){return HM.api.hoiNgay()}).then(function(){return 1})")
        td.tinh(HAI_KHUNG)
        g = self.gui()
        self.assertEqual(sorted((x['loai'], x['d']['lenh'], x['d']['ma']) for x in g), [('giao_bam', 'thay', 'gv-moi'), ('giao_bam', 'thay', 'gv-phu')], g)
        self.assertEqual(td.loi, [], td.loi)


if __name__ == '__main__':
    unittest.main()
