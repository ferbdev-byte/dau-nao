# -*- coding: utf-8 -*-
"""B73 phần 3: nhắn tin phía Bàn Việc (tram/tin_nhan.py) nối với máy chủ thử của bài kiểm (may_chu/nhan_tin.py). Thư mục bàn là chính thư
mục bàn trong kho thử (như Syncthing chở tức thì). Kiểm: hai bàn khác mạng nhắn qua lại chỉ bằng hộp thư, rớt mạng không mất không lặp,
mạng nội bộ nối lại thì gửi đúng thứ tự, một người hai máy, người chưa cài Bàn Việc, máy chủ bản cũ, tin dài quá, cổng /api/tin-nhan của
trang, thông báo khay không có chữ của tin, trợ lý không đọc được tin."""
from khung import *  # noqa: F401,F403
from unittest import mock

import test_b65_giao_viec as t65
import test_b73_nhan_tin as t73

sys.path.insert(0, os.path.join(GOC, 'tram'))
import giao_dien  # noqa: E402
import khoi_dong  # noqa: E402
import tin_nhan  # noqa: E402
import tram  # noqa: E402

from thienkhu import giao_nguoi as gn, nhan_tin as nt  # noqa: E402


class BanNhanTin(t73.TinQuaHopThu):
    def setUp(self):
        super().setUp()
        self.ban = {}

    def bv(self, ban):
        """Bàn Việc của một bàn; kênh bàn tắt (chỉ hộp thư) tới khi gọi noi()."""
        if ban not in self.ban:
            self.ban[ban] = tin_nhan.TinNhan(os.path.join(self.kho, 'Nhan-vien', ban), gui=None, gio=lambda: self.now)
        return self.ban[ban]

    def noi(self, ban, co=True):
        """Bật hay tắt mạng nội bộ của một bàn: bật thì tin đi thẳng vào hàm kênh của máy chủ."""
        self.bv(ban).gui = (lambda loai, d: mc.nhan_tin.kenh(ban, loai, json.loads(json.dumps(d)), self.now)) if co else None

    def vong(self):
        """Một nhịp: máy chủ xử lý phiếu rồi đẩy tin-nhan.json, các bàn làm một lượt nền."""
        self.tick()
        for b in self.ban.values():
            b.lam_moi()

    def chu_o(self, ban, m):
        return [x['chu'] for h in (self.bv(ban).xem()['ds'] or {}).get('hoi') or [] if h['ma'] == m for x in h['tin']]

    def phieu_con(self, ban):
        d = self.hop(ban, 'tin-gui')
        return sorted(os.listdir(d)) if os.path.isdir(d) else []

    def test_hai_ban_khac_mang_nhan_qua_lai(self):
        lan, cuong = self.bv('NhanvienD'), self.bv('NhanvienF')
        r = lan.hoi('tin_gui', {'den': 'Nhân viên F', 'chu': 'em đang ở kho Bình Dương', 'id': 'trang-0001'})
        self.assertEqual([(x['id'], x['hoi'], x['chu']) for x in r['cho']], [('trang-0001', 'n:Nhân viên F', 'em đang ở kho Bình Dương')])   # "đang gửi..."
        ten = self.phieu_con('NhanvienD')
        self.assertEqual(len(ten), 1)
        self.assertTrue(gn.ten_phieu(ten[0]))                                            # đúng dạng tên máy chủ nhận
        with open(self.hop('NhanvienD', 'tin-gui', ten[0]), encoding='utf-8') as f:
            j = json.load(f)
        self.assertEqual((j['v'], j['loai'], j['d'], j['luc']), (1, 'tin_gui', {'den': 'Nhân viên F', 'chu': 'em đang ở kho Bình Dương', 'id': 'trang-0001'}, int(self.now)))
        self.vong()
        self.assertEqual((lan.xem()['cho'], self.phieu_con('NhanvienD')), ([], []))            # có trả lời: bàn bỏ phiếu của mình, tin thành "đã gửi"
        self.assertEqual(self.chu_o('NhanvienD', 'n:Nhân viên F'), ['em đang ở kho Bình Dương'])
        self.assertEqual(self.chu_o('NhanvienF', 'n:Nhan vien D'), ['em đang ở kho Bình Dương'])
        self.assertEqual((cuong.xem()['kenh'], cuong.tom()['chua'], cuong.tom()['moi']['tu']), ('hop-thu', 1, 'Nhân viên D'))
        cuong.hoi('tin_gui', {'den': 'Nhân viên D', 'chu': 'anh ghi nhận'})                      # trang không gửi mã: bàn tự đặt
        self.vong()
        self.assertEqual(self.chu_o('NhanvienD', 'n:Nhân viên F'), ['em đang ở kho Bình Dương', 'anh ghi nhận'])
        so = lan.xem()['ds']['hoi'][0]['tin'][-1]['so']
        r = lan.hoi('tin_doc', {'hoi': 'n:Nhân viên F', 'so': so})
        self.assertEqual((r['ds']['hoi'][0]['doc'], lan.tom()['chua']), (so, 0))         # chấm số tắt ngay, không chờ máy chủ
        lan.lam_moi()                                                                    # tệp máy chủ đẩy còn mốc cũ: chấm số không bật lại
        self.assertEqual(lan.tom()['chua'], 0)
        self.vong()
        self.assertEqual(cuong.xem()['ds']['hoi'][0]['xem'], so)                         # "đã xem" cũng đi qua hộp thư
        self.assertEqual(self.phieu_con('NhanvienD') + self.phieu_con('NhanvienF'), [])

    def test_rot_mang_khong_mat_khong_lap_dung_thu_tu(self):
        lan = self.bv('NhanvienD')
        self.noi('NhanvienD')
        r = lan.hoi('tin_gui', {'den': 'Nhân viên F', 'chu': 'một'})
        self.assertEqual((r['cho'], self.phieu_con('NhanvienD'), r['kenh']), ([], [], 'lan'))  # mạng nội bộ: đi ngay
        self.noi('NhanvienD', False)
        lan.hoi('tin_gui', {'den': 'Nhân viên F', 'chu': 'hai'})
        lan.hoi('tin_gui', {'den': 'Nhân viên F', 'chu': 'ba'})
        self.assertEqual([x['chu'] for x in lan.xem()['cho']], ['hai', 'ba'])
        lan2 = tin_nhan.TinNhan(os.path.join(self.kho, 'Nhan-vien', 'NhanvienD'), gui=None, gio=lambda: self.now)   # tắt mở lại Bàn Việc: tin chờ còn nguyên
        self.assertEqual([x['chu'] for x in lan2.xem()['cho']], ['hai', 'ba'])

        def mat_tra_loi(loai, d):                                                        # máy chủ nhận được, lời trả mất giữa đường
            mc.nhan_tin.kenh('NhanvienD', loai, d, self.now)
            raise OSError('đứt mạng')
        lan.gui = mat_tra_loi
        lan.lam_moi()
        self.assertEqual(len(self.phieu_con('NhanvienD')), 2)                                  # chưa chắc đã tới: giữ phiếu
        self.noi('NhanvienD')
        lan.hoi('tin_gui', {'den': 'Nhân viên F', 'chu': 'bốn'})                               # tin mới xếp sau các tin đang chờ
        self.assertEqual((lan.xem()['cho'], self.phieu_con('NhanvienD')), ([], []))
        self.vong()                                                                      # phiếu cũ nếu đã theo đồng bộ tới máy chủ cũng không làm đôi
        self.assertEqual(self.chu_o('NhanvienD', 'n:Nhân viên F'), ['một', 'hai', 'ba', 'bốn'])
        self.assertEqual(self.chu_ve('NhanvienF', 'n:Nhan vien D'), ['một', 'hai', 'ba', 'bốn'])

    def test_tu_choi_thi_bo_va_noi_ly_do(self):
        lan = self.bv('NhanvienD')
        with mock.patch.object(mc.giao_nguoi, 'cac_ban', return_value=[b for b in t65.CAC_BAN if b != 'NhanvienE']):
            lan.hoi('tin_gui', {'den': 'Nhân viên E', 'chu': 'chị ơi', 'id': 'tin-minh-01'})
            lan.hoi('tin_gui', {'den': 'Nhân viên F', 'chu': 'tin sau vẫn đi'})
            self.vong()
            x = lan.xem()
            self.assertEqual([(e['id'], e['hoi'], e['chu']) for e in x['hong']], [('tin-minh-01', 'n:Nhân viên E', 'chị ơi')])   # chữ còn đó để gửi lại
            self.assertIn('chưa cài Bàn Việc', x['hong'][0]['loi'])
            self.assertEqual((x['cho'], self.phieu_con('NhanvienD')), ([], []))
            self.assertEqual(self.chu_o('NhanvienD', 'n:Nhân viên F'), ['tin sau vẫn đi'])
            self.noi('NhanvienD')                                                              # qua mạng nội bộ cũng vậy
            r = lan.hoi('tin_gui', {'den': 'Nhân viên E', 'chu': 'lần nữa', 'id': 'tin-minh-02'})
            self.assertEqual(([e['id'] for e in r['hong']], r['cho'], self.phieu_con('NhanvienD')), (['tin-minh-01', 'tin-minh-02'], [], []))
        self.assertEqual([e['id'] for e in lan.hoi('bo', {'id': 'tin-minh-01'})['hong']], ['tin-minh-02'])

    def test_loi_tam_va_may_chu_ban_cu_thi_giu_tin(self):
        lan = self.bv('NhanvienD')
        lan.gui = lambda loai, d: {'error': 'Máy chủ không nhận.'}                       # máy chủ chưa lên bản có nhắn tin: lỗi không đánh dấu
        r = lan.hoi('tin_gui', {'den': 'Nhân viên F', 'chu': 'chờ nhé'})
        self.assertEqual(([x['chu'] for x in r['cho']], r['hong'], len(self.phieu_con('NhanvienD'))), (['chờ nhé'], [], 1))
        lan.lam_moi()
        self.assertEqual((lan.xem()['ds'], lan.xem()['kenh'], len(self.phieu_con('NhanvienD'))), (None, 'chua-noi', 1))
        self.noi('NhanvienD')
        lan.lam_moi()
        self.assertEqual((self.chu_o('NhanvienD', 'n:Nhân viên F'), self.phieu_con('NhanvienD')), (['chờ nhé'], []))

    def test_ban_khong_lui_ve_ban_cu_hon(self):
        lan = self.bv('NhanvienD')
        self.vong()                                                                      # máy chủ đẩy tin-nhan.json (chưa có tin nào)
        self.noi('NhanvienD')
        lan.hoi('tin_gui', {'den': 'Nhân viên F', 'chu': 'mới nhất'})
        self.noi('NhanvienD', False)
        lan.lam_moi()                                                                    # tệp trong hộp thư ghi trước tin này: không lấy
        self.assertEqual(self.chu_o('NhanvienD', 'n:Nhân viên F'), ['mới nhất'])
        self.vong()                                                                      # máy chủ đẩy bản mới hơn: lấy
        self.assertEqual((self.chu_o('NhanvienD', 'n:Nhân viên F'), lan.xem()['kenh']), (['mới nhất'], 'hop-thu'))

    def test_mot_nguoi_hai_may(self):
        a, b = self.bv('Admin'), self.bv('NhanvienA')
        self.bv('NhanvienD').hoi('tin_gui', {'den': 'Nhân viên A', 'chu': 'báo cáo anh'})
        self.vong()
        self.assertEqual((a.tom()['chua'], b.tom()['chua']), (1, 1))
        so = a.xem()['ds']['hoi'][0]['tin'][0]['so']
        a.hoi('tin_doc', {'hoi': 'n:Nhan vien D', 'so': so})
        self.vong()
        self.assertEqual(b.tom(), {'chua': 0, 'moi': None})                              # đọc ở máy này là đã đọc ở máy kia

    def test_trong_va_dai_qua_khong_thanh_phieu(self):
        lan = self.bv('NhanvienD')
        self.assertIn('còn trống', lan.hoi('tin_gui', {'den': 'Nhân viên F', 'chu': '  \n '})['error'])
        self.assertIn('dài quá 1.000', lan.hoi('tin_gui', {'den': 'Nhân viên F', 'chu': 'ơ' * 1001})['error'])
        self.assertIn('gửi cho ai', lan.hoi('tin_gui', {'chu': 'không rõ ai'})['error'])
        self.assertEqual(lan.hoi('tin_x', {}), {'error': 'Lệnh không hợp lệ.'})
        for den in (['Nhân viên F'], {'a': 1}, 'x' * 201):                                      # người nhận phải là một tên ngắn, không phải thứ khác
            self.assertIn('gửi cho ai', lan.hoi('tin_gui', {'den': den, 'chu': 'chào'})['error'])
        self.assertEqual(lan.hoi('tin_doc', {'hoi': 'n:' + 'x' * 300, 'so': 1}), {'error': 'Lệnh không hợp lệ.'})
        self.assertEqual(self.phieu_con('NhanvienD'), [])
        lan.hoi('tin_gui', {'den': 'Nhân viên F', 'chu': '😀' * 1000, 'id': '../x'})            # mã trang gửi sai dạng: bàn đặt mã khác
        ten = self.phieu_con('NhanvienD')
        self.assertTrue(gn.ten_phieu(ten[0]))
        self.assertLessEqual(os.path.getsize(self.hop('NhanvienD', 'tin-gui', ten[0])), nt.PHIEU_CO)   # tin dài nhất vẫn vừa một phiếu
        self.vong()
        self.assertEqual(self.chu_ve('NhanvienF', 'n:Nhan vien D'), ['😀' * 1000])

    def test_tep_may_chu_day_hong_hay_qua_lon(self):
        lan = self.bv('NhanvienD')
        with open(self.hop('NhanvienD', 'tin-nhan.json'), 'w', encoding='utf-8') as f:
            f.write('{"v": 1, "ds": "không phải bảng", "tra": [1], "luc": "x"')
        lan.lam_moi()
        self.assertEqual((lan.xem()['ds'], lan.tom()), (None, {'chua': 0, 'moi': None}))
        with open(self.hop('NhanvienD', 'tin-nhan.json'), 'w', encoding='utf-8') as f:
            json.dump({'v': 1, 'ds': {'ten': 'Nhân viên D', 'bat': True, 'hoi': 'sai', 'nguoi': None}, 'tra': {'x': 1}, 'luc': 5}, f)
        lan.lam_moi()
        self.assertEqual(lan.tom(), {'chua': 0, 'moi': None})                            # dữ liệu lạ không làm vỡ bàn


for _t in [x for x in dir(t73.TinQuaHopThu) if x.startswith('test_')]:
    if _t not in BanNhanTin.__dict__:
        setattr(BanNhanTin, _t, None)                # mượn nền của bài máy chủ, không chạy lại bài của nó


class CongTinNhan(unittest.TestCase):
    def test_cong_tin_nhan(self):
        nha = tempfile.mkdtemp(prefix='b73bv-', dir=TMP)
        nhan = []

        def kenh(loai, d):
            nhan.append((loai, d))
            return {'bat': True, 'ten': 'An', 'cao_nhat': False, 'chu_dai': 1000, 'luc': 100, 'nguoi': [], 'hoi': [], **({'so': 7} if loai == 'tin_gui' else {})}
        tn = tin_nhan.TinNhan(nha, gui=kenh)
        cu = (dict(giao_dien.S), giao_dien.H._tk)
        giao_dien.S.update(thu_muc=nha, chung='', tac_nhan=[], luong=[], ten='An', tin_nhan=tn)
        giao_dien.H._tk = lambda self: {'quyen': []}
        sv = giao_dien.Sv(('127.0.0.1', 0), giao_dien.H)
        threading.Thread(target=sv.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (sv.shutdown(), sv.server_close(), giao_dien.S.clear(), giao_dien.S.update(cu[0]), setattr(giao_dien.H, '_tk', cu[1])))

        def gui(than):
            req = urllib.request.Request('http://127.0.0.1:%d/api/tin-nhan' % sv.server_address[1], data=json.dumps(than).encode('utf-8'),
                                         headers={'Content-Type': 'application/json', 'X-Tram': '1'}, method='POST')
            with urllib.request.urlopen(req, timeout=10) as r:
                return json.loads(r.read().decode('utf-8'))
        r = gui({'loai': 'tin_gui', 'd': {'den': 'Bình', 'chu': 'ơ' * 1000, 'id': 'trang-0001'}})     # tin dài nhất (chữ có dấu thoát JSON) vẫn qua cổng
        self.assertEqual((r['ok'], r['id'], r['cho'], r['ds']['ten']), (True, 'trang-0001', [], 'An'))
        self.assertEqual(nhan[-1], ('tin_gui', {'den': 'Bình', 'chu': 'ơ' * 1000, 'id': 'trang-0001'}))
        self.assertIn('còn trống', gui({'loai': 'tin_gui', 'd': {'den': 'Bình', 'chu': ''}})['loi'])
        self.assertTrue(gui({'loai': 'tin_ds'})['ok'])
        giao_dien.S['tin_nhan'] = None
        self.assertIn('chưa chạy', gui({'loai': 'tin_ds'})['loi'])
        giao_dien.S['tin_nhan'] = tn
        self.assertEqual(giao_dien.trang_thai()['tin'], {'chua': 0, 'moi': None})        # /api/state chỉ chở số đếm, không chở chữ của tin


class KhayVaHangRao(unittest.TestCase):
    def test_khay_bao_co_tin_khong_co_chu(self):
        st = {}
        self.assertIsNone(khoi_dong.vong_khay(st, khoi_dong.su_viec_khay(None, [], {'chua': 0, 'moi': None}), 0, False))
        nay = khoi_dong.su_viec_khay(None, [], {'chua': 2, 'moi': {'so': 9, 'tu': 'Nhân viên D', 'hoi': 'n:Nhan vien D'}})
        khoi_dong.vong_khay(st, nay, 10, False)
        tb = khoi_dong.vong_khay(st, nay, 10 + khoi_dong.KHAY_GOM, False)
        self.assertEqual(tb, ('Nhân viên D vừa nhắn tin cho bạn', 'Mở Bàn Việc để đọc tin nhắn.', 'tin-nhan'))
        nay2 = khoi_dong.su_viec_khay(None, [], {'chua': 3, 'moi': {'so': 12, 'tu': 'Nhân viên F', 'hoi': 'c'}})
        nay3 = khoi_dong.su_viec_khay(None, [], {'chua': 4, 'moi': {'so': 13, 'tu': 'Nhân viên D', 'hoi': 'n:Nhan vien D'}})
        khoi_dong.vong_khay(st, nay2, 100, False)
        khoi_dong.vong_khay(st, nay3, 101, False)
        tb = khoi_dong.vong_khay(st, nay3, 101 + khoi_dong.KHAY_GOM, False)
        self.assertEqual(tb, ('Bạn có 2 tin nhắn mới', 'Từ Nhân viên F, Nhân viên D. Mở Bàn Việc để đọc tin nhắn.', 'tin-nhan'))

    def test_tro_ly_khong_doc_duoc_tin(self):
        nha = tempfile.mkdtemp(prefix='b73q-', dir=TMP)
        cam, g = tram.quyen(nha)[1], tram.quy_tac(nha)
        self.assertIn('Read(%s/%s/tin-nhan.json)' % (g, tram.HOP_THU), cam)
        self.assertIn('Read(%s/%s/tin-gui/**)' % (g, tram.HOP_THU), cam)


sys.path.insert(0, os.path.join(GOC, 'cong-cu', 'do-b24'))
import tin_mau  # noqa: E402
import test_giao_dien as gd  # noqa: E402
from test_ban_viec_moi import BOC, CAM, DO  # noqa: E402

# các bong bóng của cuộc trò chuyện đang mở: [của tôi?, chữ, dòng trạng thái]
BONG = ("JSON.stringify([].map.call(document.querySelectorAll('#tn-tin .m-tn-b'),function(b){return [b.classList.contains('toi'),"
        "b.querySelector('.m-tn-chu').textContent,(b.querySelector('.m-tn-tt')||{}).textContent||'']}))")
DONG = ("JSON.stringify([].map.call(document.querySelectorAll('#tn-ds .m-tn-dong'),function(b){return [b.dataset.ma,"
        "b.querySelector('.m-tn-vai').textContent,(b.querySelector('.m-tn-dem')||{}).textContent||'']}))")


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class ManTinNhan(unittest.TestCase):
    """Màn Tin nhắn trong trình duyệt thật: trang gọi cổng /api/tin-nhan của Bàn Việc thử, Bàn Việc thử nối với máy chủ nhắn tin mẫu."""

    def cho(self, js, han=12):
        het = time.time() + han
        while not self.td.tinh('!!(' + js + ')'):
            if time.time() > het:
                self.fail('chờ quá %d giây: %s' % (han, js))
            time.sleep(0.05)

    def mo(self, tham=None, kich='1366x768'):
        url = ban_viec_thu(self, 'du-man')
        self.mau = tin_mau.mau()
        giao_dien.S['tin_nhan'] = self.tn = tin_nhan.TinNhan(giao_dien.S['thu_muc'], gui=self.mau.kenh)
        self.tn.lam_moi()
        td = self.td = TrinhDuyet('thuong', kich)
        self.addCleanup(td.dong)
        td.den(url)
        td.tinh("localStorage.setItem('bv-hd','1');localStorage.removeItem('hm-hieu-ung')")
        td.tai_lai()
        self.cho("document.querySelector('#bd-sao .bd-nut')")
        if tham is not False:
            td.tinh("location.hash=%s" % json.dumps('#/man/tin-nhan' + ('/' + urllib.parse.quote(tham, safe='') if tham else '')))
            self.cho("document.querySelector('#tn-ds .m-tn-dong')")
            self.cho("!document.getElementById('hm-man').getAnimations().some(function(a){return a.playState==='running'})")
        return td

    def go(self, chu):
        self.td.tinh("(function(){var o=document.getElementById('tn-o');o.focus();o.value=%s;o.dispatchEvent(new Event('input',{bubbles:true}))})()" % json.dumps(chu))

    def bong(self):
        return json.loads(self.td.tinh(BONG))

    def test_danh_sach_nguoi_trang_thai_va_cham_so(self):
        td = self.mo()
        d = {x[0]: x for x in json.loads(td.tinh(DONG))}
        self.assertEqual((d['n:Bình'][1], d['n:Bình'][2]), ('Kinh doanh · Đang mở', '1'))
        self.assertEqual((d['n:Chi'][1], d['n:Chi'][2]), ('Kế toán · Đang tắt', ''))
        self.assertEqual(d['n:Giang'][1], 'Lái xe · Chưa có Bàn Việc')
        self.assertEqual(d['v:v01'][2], '1')
        self.assertIn('c', d)
        self.assertEqual(td.tinh("document.getElementById('bv-them').dataset.dem"), '2')          # chấm số trên nút Thêm
        td.tinh("document.getElementById('bv-them').click()")
        self.assertEqual(td.tinh("document.querySelector('#bv-them-bang a[href=\"#/man/tin-nhan\"] .bv-dem').textContent"), '2')
        r = json.loads(td.tinh(DO + "('#hm-man')"))
        self.assertEqual((r['nho'], r['thap']), ([], []))                                          # chữ từ 16 px, chỗ bấm từ 44 px
        for x in CAM:
            self.assertNotIn(x, r['chu'])

    def test_enter_gui_roi_dang_gui_da_gui_da_xem(self):
        td = self.mo('n:Chi')
        self.assertEqual(self.bong()[-1], [True, 'Ok em. Tên file ghi rõ tháng giúp anh.', 'Đã xem'])
        self.mau.tat = True                                                                       # mạng nội bộ rớt: tin nằm chờ
        self.go('dòng một')
        td.tinh("document.getElementById('tn-o').dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',shiftKey:true,bubbles:true,cancelable:true}))")
        time.sleep(0.3)
        self.assertEqual(len(self.bong()), 3)                                                     # Shift + Enter không gửi
        self.go('em gửi anh bảng giá')
        td.phim('Enter')
        self.cho("/Đang gửi/.test((document.querySelector('#tn-tin .m-tn-b:last-child .m-tn-tt')||{}).textContent)")
        self.assertEqual((self.bong()[-1][:2], td.tinh("document.getElementById('tn-o').value")), ([True, 'em gửi anh bảng giá'], ''))
        self.mau.tat = False                                                                      # có mạng lại: trang tự hỏi lại, tin đi
        self.cho("/Đã gửi/.test(document.querySelector('#tn-tin .m-tn-b:last-child .m-tn-tt').textContent)")
        self.assertEqual([t['chu'] for t in self.mau.hoi['n:Chi']['tin']][-1], 'em gửi anh bảng giá')
        self.mau.kia_xem('n:Chi')
        self.cho("/Đã xem/.test(document.querySelector('#tn-tin .m-tn-b:last-child .m-tn-tt').textContent)")
        self.assertEqual(len([b for b in self.bong() if b[2]]), 1)                                # chỉ tin cuối của mình mang dòng trạng thái

    def test_mo_cuoc_tro_chuyen_la_da_doc(self):
        td = self.mo('n:Bình')
        self.cho("!document.querySelector('#tn-ds .m-tn-dong[data-ma=\"n:Bình\"] .m-tn-dem')")
        self.assertEqual(self.mau.hoi['n:Bình']['doc'], self.mau.hoi['n:Bình']['tin'][-1]['so'])
        self.cho("document.getElementById('bv-them').dataset.dem==='1'", 15)                      # còn một tin chưa đọc ở luồng theo việc

    def test_nguoi_chua_co_ban_viec_khong_nhan_duoc(self):
        td = self.mo('n:Giang')
        self.assertIn('chưa cài Bàn Việc', td.tinh("document.getElementById('tn-khong').textContent"))
        self.assertTrue(td.tinh("!document.getElementById('tn-o')"))
        self.assertNotIn('ô bên dưới', td.tinh("document.getElementById('tn-tin').textContent"))           # không có ô gõ thì không bảo gõ

    def test_the_viec_co_duong_nhan_ve_viec(self):
        """Người làm và người giao hỏi lại ngay từ thẻ việc (màn Việc của tôi, màn Giao việc). Người chỉ theo dõi không ở trong luồng
        của việc (máy chủ từ chối), việc đã đóng không mời nhắn."""
        td = self.mo(False)
        the = lambda vai, tt='nhan': td.tinh("HM.gv.the({ma:'v 9',tu:'An',den:'Bình',tt:%s,nhan:{},luc:1,noi_dung:'Soạn báo giá'},'Bình',%s)" % (json.dumps(tt), json.dumps(vai)))
        for vai, chu in (('cua_toi', 'Hỏi lại người giao'), ('cung_lam', 'Hỏi lại người giao'), ('da_giao', 'Nhắn về việc này')):      # B73: người làm thì gọi là hỏi lại người giao
            self.assertIn('<a class="bv-lien" href="#/man/tin-nhan/v%%3Av%%209">%s</a>' % chu, the(vai), vai)
        self.assertNotIn('tin-nhan', the('theo_doi'))
        self.assertNotIn('tin-nhan', the('cua_toi', 'xong'))

    def test_mo_ra_thay_tin_cuoi(self):
        """Mở một cuộc trò chuyện dài hơn khung: tin mới nhất nằm trong khung, không phải cuộn mới thấy (ô gõ chèn vào sau không đẩy nó xuống)."""
        td = self.mo('n:Chi', kich='phong-200')
        self.cho("document.getElementById('tn-o')")
        r = json.loads(td.tinh("(function(){var l=document.querySelector('#tn-tin .m-tn-b:last-child').getBoundingClientRect(),o=document.getElementById('tn-tin'),c=o.getBoundingClientRect();"
                               "return JSON.stringify([o.scrollHeight>o.clientHeight+1,l.bottom<=c.bottom+1&&l.top>=c.top-1])})()"))
        self.assertEqual(r, [True, True])

    def test_bi_tu_choi_hien_ly_do_gui_lai_hay_bo(self):
        td = self.mo('v:viec-la')
        self.go('cho em hỏi việc này')
        td.phim('Enter')
        self.cho("document.querySelector('#tn-tin .m-tn-b.hong')")
        self.assertIn('không ở trong việc này', td.tinh("document.querySelector('#tn-tin .m-tn-b.hong').textContent"))
        td.tinh("document.querySelector('#tn-tin .m-tn-b.hong [data-lam=tn-lai]').click()")       # Gửi lại: chữ quay về ô gõ, tin hỏng biến mất
        self.cho("!document.querySelector('#tn-tin .m-tn-b.hong')")
        self.assertEqual(td.tinh("document.getElementById('tn-o').value"), 'cho em hỏi việc này')

    def test_doi_cuoc_tro_chuyen_khong_dung_lai_man(self):
        td = self.mo('n:Chi')
        td.tinh("window.__man=document.querySelector('#hm-man-noi>div');window.__ds=document.getElementById('tn-ds')")
        td.tinh("document.querySelector('#tn-ds .m-tn-dong[data-ma=\"n:Bình\"]').click()")
        self.cho("document.getElementById('tn-ten').textContent==='Bình'")
        self.assertTrue(td.tinh("window.__man===document.querySelector('#hm-man-noi>div')&&window.__ds===document.getElementById('tn-ds')"))
        self.assertEqual(td.tinh("document.getElementById('hm-man').getAnimations().filter(function(a){return a.playState==='running'}).length"), 0)
        self.assertEqual(td.tinh("decodeURIComponent(location.hash)"), '#/man/tin-nhan/n:Bình')
        self.assertEqual(td.tinh("document.querySelector('#tn-ds [aria-current]').dataset.ma"), 'n:Bình')

    def test_tin_moi_bao_ngay_trong_trang(self):
        td = self.mo(False)
        self.cho("document.getElementById('bv-them').dataset.dem==='2'")
        self.mau.them('n:Dung', 'Dung', 'nội dung riêng không được lộ ra dòng báo')
        self.tn.lam_moi()
        td.tinh("HM.api.hoiNgay().then(function(){return 1})")
        self.cho("document.getElementById('bv-bao').classList.contains('mo')&&/Dung vừa nhắn tin/.test(document.getElementById('bv-bao').textContent)")
        self.assertNotIn('nội dung riêng', td.tinh("document.getElementById('bv-bao').textContent"))
        self.assertEqual(td.tinh("document.getElementById('bv-them').dataset.dem"), '3')

    def test_man_hep_moi_luc_mot_khung(self):
        td = self.mo(kich='phong-200')
        thay = "(function(i){var e=document.getElementById(i);return !!(e&&e.offsetParent)})"
        self.assertEqual((td.tinh(thay + "('tn-ds')"), td.tinh(thay + "('tn-hoi')")), (True, False))
        td.tinh("document.querySelector('#tn-ds .m-tn-dong[data-ma=\"n:Chi\"]').click()")
        self.cho(thay + "('tn-hoi')")
        self.assertFalse(td.tinh(thay + "('tn-ds')"))
        self.assertEqual(td.tinh("Math.max(0,document.documentElement.scrollWidth-innerWidth)"), 0)   # không tràn ngang
        td.tinh("document.querySelector('[data-lam=tn-ve]').click()")
        self.cho(thay + "('tn-ds')")
