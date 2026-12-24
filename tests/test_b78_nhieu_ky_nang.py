# -*- coding: utf-8 -*-
"""B78 phần 2: thả nhiều kỹ năng một lần (tới 1.000 mục).

Bàn lưu từng mục (`them(..., gui=False)`: chưa gửi, ghi `nen_gui`), rồi `lenh('de-xuat-lo')` gửi các mục sạch đang bật theo lô (LO_GUI mục, tối đa
LO_BYTE byte một lô) bằng tin `ky_nang_de_xuat_lo` {lo, ds}; mất mạng nội bộ thì mỗi lô là một phiếu hộp thư. Máy chủ nhận từng mục đúng luật một đề
xuất (trùng, giống, quét, bàn sếp tự phát), các mục cùng một lần quét của một bàn mang chung một mã bộ, thẻ Host ghi bàn nào gửi, bao nhiêu mục."""
import math
import time
from unittest import mock

from khung import *  # noqa: F401,F403
import luat_ky_nang as lkn
from thienkhu import de_xuat as dx, kho_ky_nang as kkn
from test_b63_ky_nang import CHAN
import test_b78_hop_thu_ky_nang as b78


def ky(ten):
    """Một kỹ năng mẫu, mỗi tên một thân riêng."""
    w = ' '.join(hashlib.sha256(ten.encode('utf-8')).hexdigest()[i:i + 4] for i in range(0, 48, 4))
    return {'SKILL.md': '---\nname: %s\ndescription: Việc %s.\n---\n\nLàm từng bước %s.\n' % (ten, ten, w)}


class _NenB78Lo(unittest.TestCase):
    setUp, nha, hop, tick = b78.QuaHopThu.setUp, b78.QuaHopThu.nha, b78.QuaHopThu.hop, b78.QuaHopThu.tick

    def sep(self, *ten):
        p = mock.patch.object(mc.duyet, 'dv_quyen', return_value={t.lower() for t in ten})
        p.start()
        self.addCleanup(p.stop)

    def lo(self, ban, ds, lo='quet-1'):
        return mc.ky_nang_tt.kenh(ban, 'ky_nang_de_xuat_lo', {'lo': lo, 'ds': [{'ten': t, 'tang': 'cong-ty', 'tep': ky(t) if tep is None else tep}
                                                                                for t, tep in ds]})

    def cho(self):
        return dx.cho_duyet(dx.doc_hang(os.path.join(self.nk, dx.HANG)))


class MayChuNhanLo(_NenB78Lo):
    def test_30_muc_mot_ma_bo_the_ghi_ban_va_so_muc(self):
        self.sep()
        r = self.lo('Binh', [('k%02d' % i, None) for i in range(25)])
        self.assertEqual([x['tt'] for x in r['kq']], ['cho'] * 25, r)
        r2 = self.lo('Binh', [('k%02d' % i, None) for i in range(25, 30)])       # lô sau của cùng lần quét: cùng mã bộ
        self.assertEqual(r2['lo'], r['lo'])
        cho = self.cho()
        self.assertEqual((len(cho), {x['lo'] for x in cho}), (30, {r['lo']}))
        kn = mc.ky_nang_tt.KY_NANG
        w = [x for x in kn.can_de_y({'cho': cho}, time.time()) if r['lo'] in x['text']]
        self.assertTrue(w and 'Bàn Binh' in w[0]['text'] and '30 mục' in w[0]['text'], w)
        the = kn.the({'cho': cho}, time.time())                                    # thẻ phòng: một dòng cho cả bộ, kể bàn gửi
        self.assertIn('Bàn Binh gửi bộ kỹ năng [%s]: 30 mục chờ duyệt' % r['lo'], the['detail'])
        self.assertEqual(len(the['bang'][0]['dong']), 30)
        self.assertIn('Đã duyệt và phát 30 mục', kn.lam('duyet', {}, r['lo'])['msg'])       # một mã duyệt cả bộ

    def test_muc_bi_chan_o_giua_va_trung_trong_lo(self):
        self.sep()
        r = self.lo('Binh', [('a', None), ('xoa-het', CHAN), ('b', None), ('ban-sao-a', ky('a'))])
        self.assertEqual([x['tt'] for x in r['kq']], ['cho', 'chan', 'cho', 'loi'], r)
        self.assertEqual(r['kq'][3]['ly_do'], 'Trùng với kỹ năng a đã có.')
        self.assertEqual(r['kq'][1]['ten'], 'xoa-het')

    def test_ban_sep_gui_lo_thi_luu_ca_lo_vao_thu_vien(self):
        self.sep('An')
        r = self.lo('An', [('s%d' % i, None) for i in range(5)])
        self.assertEqual([x['tt'] for x in r['kq']], ['duyet'] * 5, r)
        self.assertEqual(sum(1 for k in kkn.tinh_trang(self.kn) if k.startswith('ky-nang/thu-vien/s')), 5)
        self.assertEqual(self.cho(), [])

    def test_lo_sai_dang(self):
        self.assertIn('error', mc.ky_nang_tt.kenh('Binh', 'ky_nang_de_xuat_lo', {'lo': 'x', 'ds': 'khong'}))
        r = mc.ky_nang_tt.kenh('Binh', 'ky_nang_de_xuat_lo', {'lo': 'x', 'ds': [{'ten': '../x', 'tang': 'cong-ty', 'tep': ky('x')}] * (dx.LO_TOI_DA + 5)})
        self.assertEqual(len(r['kq']), dx.LO_TOI_DA)
        self.assertEqual(r['kq'][0]['tt'], 'loi')

    def test_tran_du_cho_1000_muc(self):
        self.assertGreaterEqual(dx.KN_MOI_BAN, 1000)
        self.assertGreaterEqual(dx.TOI_DA_CHO, 2000)
        self.assertGreaterEqual(lkn.TOI_DA_TOI, 1000)


class BanGuiLo(_NenB78Lo):
    def test_them_khong_gui_roi_gui_lo_qua_hop_thu(self):
        self.sep()
        binh = lkn.LuatKyNang(self.nha('Binh'), goc=os.path.join(self.tmp, 'Binh-cong-ty'), kenh=b78.mat_mang)
        for i in range(30):
            r = binh.them('m%02d' % i, ky('m%02d' % i), gui=False)
            self.assertEqual((r['bat'], r['dx']), (True, None))
        r = binh.lenh('de-xuat-lo', '')
        self.assertEqual((r['ok'], r['xep'], r['lo']), (True, 30, math.ceil(30 / lkn.LO_GUI)))
        hoi = os.path.join(self.kho, 'Nhan-vien', 'Binh', '_hop-thu', 'kn-hoi')
        self.assertEqual(len([f for f in os.listdir(hoi) if 'ky_nang_de_xuat_lo' in open(os.path.join(hoi, f), encoding='utf-8').read()]), 2)
        self.assertEqual(binh.lenh('de-xuat-lo', '')['xep'], 0)                    # đã xếp hết: bấm lại không gửi gì thêm
        self.tick()
        binh.dong_bo()
        tt = {x['ten']: x['dx']['tt'] for x in binh.trang_thai()['dang'] if x['nguon'] == 'toi'}
        self.assertEqual(set(tt.values()), {'cho'}, tt)
        self.assertEqual(len(self.cho()), 30)

    def test_them_lai_dung_noi_dung_la_giong_khong_len_ban(self):
        binh = lkn.LuatKyNang(self.nha('Binh'), goc=os.path.join(self.tmp, 'Binh-cong-ty'), kenh=b78.mat_mang)
        binh.them('m', ky('m'), gui=False)
        r = binh.them('m', ky('m'), gui=False)
        self.assertEqual((r.get('giong'), r['ban']), (True, 1))

    def test_gui_lai_cac_muc_loi(self):
        self.sep()
        binh = lkn.LuatKyNang(self.nha('Binh'), goc=os.path.join(self.tmp, 'Binh-cong-ty'), kenh=b78.mat_mang)
        with mock.patch.object(dx, 'KN_MOI_BAN', 0):
            for t in ('a', 'b'):
                binh.them(t, ky(t), gui=False)
            binh.lenh('de-xuat-lo', '')
            self.tick()
            binh.dong_bo()
        self.assertEqual({x['dx']['tt'] for x in binh.trang_thai()['dang'] if x['nguon'] == 'toi'}, {'loi'})
        self.assertEqual(binh.lenh('gui-lai', '')['xep'], 2)
        self.tick()
        binh.dong_bo()
        self.assertEqual({x['dx']['tt'] for x in binh.trang_thai()['dang'] if x['nguon'] == 'toi'}, {'cho'})

    def test_cho_gui_va_de_xuat_tat_ca(self):
        """Bảng trạng thái: mục chưa gửi ghi cho_gui; "Đề xuất tất cả cho công ty" gửi cả mục cũ chưa từng gửi, trừ mục bị chặn hay đang tắt."""
        self.sep()
        binh = lkn.LuatKyNang(self.nha('Binh'), goc=os.path.join(self.tmp, 'Binh-cong-ty'), kenh=b78.mat_mang)
        binh.them('moi', ky('moi'), gui=False)
        with binh._khoa:
            binh.so['toi']['moi'].pop('nen_gui')                 # mục cũ: chưa từng gửi, không chờ gửi
        binh.them('cho', ky('cho'), gui=False)
        binh.them('chan', CHAN, gui=False)
        binh.them('tat', ky('tat'), gui=False)
        binh.lenh('tat', 'toi/tat')
        tt = {x['ten']: x for x in binh.trang_thai()['dang'] if x['nguon'] == 'toi'}
        self.assertEqual((tt['cho']['cho_gui'], tt['moi']['cho_gui']), (True, False))
        r = binh.lenh('de-xuat-het', '')
        self.assertEqual((r['ok'], r['xep']), (True, 2), r)
        tt = {x['ten']: (x['dx'] or {}).get('tt') for x in binh.trang_thai()['dang'] if x['nguon'] == 'toi'}
        self.assertEqual(tt, {'moi': 'gui', 'cho': 'gui', 'chan': None, 'tat': None})

    def test_1000_thu_muc(self):
        """Đo thật: 1.000 kỹ năng giả qua hộp thư, bàn nhân viên. Số đo in ra (ghi vào báo cáo b78-xong.md)."""
        self.sep()
        binh = lkn.LuatKyNang(self.nha('Binh'), goc=os.path.join(self.tmp, 'Binh-cong-ty'), kenh=b78.mat_mang)
        t0 = time.time()
        for i in range(1000):
            binh.them('n%04d' % i, ky('n%04d' % i), gui=False)
        t1 = time.time()
        r = binh.lenh('de-xuat-lo', '')
        t2 = time.time()
        self.assertEqual(r['xep'], 1000)
        n, mc_giay = 0, 0.0
        while any(p['loai'] == 'ky_nang_de_xuat_lo' for _, p in binh._phieu()) and n < 20:     # máy chủ 20 phiếu mỗi bàn mỗi lượt (5 giây)
            a = time.time()
            self.tick()
            mc_giay += time.time() - a
            binh.dong_bo()
            n += 1
        t3 = time.time()
        binh.dong_bo()
        t4 = time.time()
        tt = [x['dx']['tt'] for x in binh.trang_thai()['dang'] if x['nguon'] == 'toi']
        self.assertEqual((len(tt), set(tt)), (1000, {'cho'}))
        self.assertEqual(len(self.cho()), 1000)
        print('\nB78 1000 muc: luu %.1fs, xep lo %.2fs (%d lo), may chu %.1fs (%d luot), ban nhan ket qua %.2fs' % (t1 - t0, t2 - t1, r['lo'], t3 - t2, n, t4 - t3))


class SepDuyetTrenBanViec(_NenB78Lo):
    """Sếp (bàn nguoi_duyet) duyệt kỹ năng người khác gửi ngay trên Bàn Việc, qua hộp thư: danh sách chờ đi kèm ky_nang_ds (chỉ bàn sếp), quyết bằng
    phiếu ky_nang_quyet {ma, lenh: duyet | bo, tang, ly_do}. Không duyệt thì lý do về tới bàn đã gửi."""

    def setUp(self):
        _NenB78Lo.setUp(self)
        self.sep('An')
        self.binh = lkn.LuatKyNang(self.nha('Binh'), goc=os.path.join(self.tmp, 'Binh-cong-ty'), kenh=b78.mat_mang)

    def gui(self, *ten):
        for t in ten:
            if t == 'xoa-het':
                self.lo('Binh', [(t, CHAN)], lo='chan')       # Bàn Việc không gửi mục bị chặn; bàn cũ hay bàn khác vẫn có thể gửi: máy chủ giữ ở hàng chờ
            else:
                self.binh.them(t, ky(t), gui=False)
        self.binh.lenh('de-xuat-lo', '')
        self.tick()
        self.binh.dong_bo()
        self.an.dong_bo()
        return {x['ten']: x for x in self.an.trang_thai()['cho_duyet']}

    def ve(self):
        self.tick()
        self.binh.dong_bo()
        self.an.dong_bo()
        return {x['ten']: x['dx'] for x in self.binh.trang_thai()['dang'] if x['nguon'] == 'toi'}

    def test_sep_thay_ten_nguoi_gui_muc_dich_quet_va_chu(self):
        cho = self.gui('bao-cao-kho', 'xoa-het')
        x = cho['bao-cao-kho']
        self.assertEqual((x['nguon'], x['mo_ta'], x['quet']), ('Binh', 'Việc bao-cao-kho.', []))
        self.assertIn('Làm từng bước', x['skill'])
        self.assertTrue(cho['xoa-het']['quet'])
        self.assertIsNone(self.binh.trang_thai()['cho_duyet'])                 # bàn thường không thấy hàng chờ của người khác

    def test_duyet_cho_moi_ban(self):
        x = self.gui('bao-cao-kho')['bao-cao-kho']
        r = self.an.lenh('duyet', x['ma'], tang='moi ban')
        self.assertTrue(r['ok'], r)
        dx_ = self.ve()['bao-cao-kho']
        self.assertEqual((dx_['tt'], dx_['tang']), ('duyet', lkn.ten_tang('ky-nang/cong-ty/bao-cao-kho')))
        self.assertIn('ky-nang/cong-ty/bao-cao-kho', kkn.tinh_trang(self.kn))
        self.assertEqual(self.an.trang_thai()['cho_duyet'], [])

    def test_duyet_theo_vai(self):
        kkn.phat_hanh(self.kn, 'ky-nang/vai-tro/ke-toan/so-quy', ky('so-quy'), os.path.join(self.tmp, 'Cho-xoa'))
        x = self.gui('bao-cao-kho')['bao-cao-kho']
        self.assertIn('ke-toan', self.an.trang_thai()['vai_cong_ty'])
        self.assertTrue(self.an.lenh('duyet', x['ma'], tang='vai ke-toan')['ok'])
        self.ve()
        self.assertIn('ky-nang/vai-tro/ke-toan/bao-cao-kho', kkn.tinh_trang(self.kn))

    def test_khong_duyet_thi_ly_do_ve_nguoi_gui(self):
        x = self.gui('bao-cao-kho')['bao-cao-kho']
        self.assertTrue(self.an.lenh('khong-duyet', x['ma'], ly_do='Trùng việc với bao-gia.')['ok'])
        dx_ = self.ve()['bao-cao-kho']
        self.assertEqual((dx_['tt'], dx_['ly_do']), ('bo', 'Trùng việc với bao-gia.'))
        self.assertNotIn('ky-nang/cong-ty/bao-cao-kho', kkn.tinh_trang(self.kn))

    def test_muc_bi_chan_khong_duyet_duoc(self):
        x = self.gui('xoa-het')['xoa-het']
        r = mc.ky_nang_tt.kenh('An', 'ky_nang_quyet', {'ma': x['ma'], 'lenh': 'duyet', 'tang': 'moi ban'})
        self.assertIn('error', r)

    def test_ban_thuong_khong_quyet_duoc(self):
        x = self.gui('bao-cao-kho')['bao-cao-kho']
        r = mc.ky_nang_tt.kenh('Binh', 'ky_nang_quyet', {'ma': x['ma'], 'lenh': 'duyet', 'tang': 'moi ban'})
        self.assertIn('người duyệt', r['error'])
        self.assertIn('loi', self.binh.lenh('duyet', x['ma'], tang='moi ban'))
        self.assertEqual(len(self.cho()), 1)

    def test_sai_tang_hay_sai_lenh(self):
        x = self.gui('bao-cao-kho')['bao-cao-kho']
        self.assertIn('error', mc.ky_nang_tt.kenh('An', 'ky_nang_quyet', {'ma': x['ma'], 'lenh': 'duyet', 'tang': 'quy tac'}))
        self.assertIn('error', mc.ky_nang_tt.kenh('An', 'ky_nang_quyet', {'ma': x['ma'], 'lenh': 'xoa'}))
        self.assertEqual(len(self.cho()), 1)


class ManChiaThuMuc(unittest.TestCase):
    """Màn Kỹ năng (ky-nang.js, chia): một lần thả nhiều thư mục và zip thành từng kỹ năng; thư mục không có SKILL.md ghi bỏ qua."""

    def test_chia_nhieu_thu_muc_va_zip(self):
        import base64
        import io
        import zipfile
        from test_ban_viec_moi import doc, node
        b = io.BytesIO()
        with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('dat-ten/SKILL.md', 'Đặt tên.')
            z.writestr('ghi-chu/SKILL.md', 'Ghi chú.')
            z.writestr('anh/a.txt', 'không phải kỹ năng')
        m = doc('man', 'ky-nang.js')
        js = 'globalThis.window=globalThis;const HM={bv:{kd:s=>String(s).toLowerCase().replace(/[^a-z0-9]+/g," ").trim()}};' + m[m.index('const DUOI'):m.index('HM.dangKy(')] + r'''
(async()=>{const buf=Buffer.from(process.argv[1],'base64'),ab=buf.buffer.slice(buf.byteOffset,buf.byteOffset+buf.length),T=t=>({size:t.length,text:async()=>t});
 const c=await chia([['kho/bao-gia/SKILL.md',T('a')],['kho/bao-gia/mau/bang.csv',T('b')],['kho/bao-gia/chay.exe',T('x')],['kho/nhac-no/SKILL.md',T('c')],
   ['kho/hinh/logo.txt',T('d')],['kho/rong/sau/x.md',T('e')],['bo.zip',{size:buf.length,arrayBuffer:async()=>ab}],['hong.zip',{size:5,arrayBuffer:async()=>new ArrayBuffer(5)}]]);
 const k=await docNhom(c.nhom.find(g=>g.ten==='bao-gia'));
 console.log(JSON.stringify({ten:c.nhom.map(g=>g.ten).sort(),bo:c.bo.map(x=>x[0]+': '+x[1]).sort(),tep:Object.keys(k.tep).sort()}))})()'''
        kq = node(self, js, base64.b64encode(b.getvalue()).decode())
        self.assertEqual(kq['ten'], ['bao-gia', 'dat-ten', 'ghi-chu', 'nhac-no'])
        self.assertEqual(kq['bo'], ['bo/anh: không có tệp SKILL.md', 'hong.zip: không đọc được tệp zip này', 'kho/hinh: không có tệp SKILL.md',
                                    'kho/rong: không có tệp SKILL.md'])
        self.assertEqual(kq['tep'], ['SKILL.md', 'mau/bang.csv'])

    def test_khong_con_tran_400_tep(self):
        from test_ban_viec_moi import doc
        m = doc('man', 'ky-nang.js')
        self.assertNotIn('ra.length>400', m)
        self.assertIn('TRAN_MUC=1000', m)


def _anh(td, ten):
    """Ảnh màn cho báo cáo: chỉ khi đặt B78_ANH (thư mục ảnh), bài thường không ghi ra ngoài thư mục tạm."""
    d = os.environ.get('B78_ANH')
    if d:
        import base64
        with open(os.path.join(d, 'b78-%s.png' % ten), 'wb') as f:
            f.write(base64.b64decode(td.gui('Page.captureScreenshot', format='png')['data']))


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
class ManThaNhieuTrinhDuyet(_NenB78Lo):
    """Trang thật: chọn một tệp .zip chứa 200 kỹ năng, một kỹ năng bị chặn, một thư mục không có SKILL.md. Thanh tiến độ, bảng kết quả, bàn gửi
    theo lô qua hộp thư; máy chủ nhận thì bảng Của tôi ghi "Công ty đã nhận, chờ duyệt" (B221: không chữ "Host"); lọc Lỗi đưa mục bị chặn lên."""

    def test_tha_zip_nhieu_ky_nang(self):
        import io
        import zipfile
        import giao_dien
        import test_giao_dien as gd
        if not gd.TRINH_DUYET:
            self.skipTest('không có Chrome, Chromium hay Edge trên máy này')
        self.sep()
        url = ban_viec_thu(self, 'du-man')
        binh = lkn.LuatKyNang(self.nha('Binh'), goc=os.path.join(self.tmp, 'Binh-cong-ty'), kenh=b78.mat_mang)
        giao_dien.S['luat_ky_nang'] = binh
        b = io.BytesIO()
        with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as z:
            for i in range(200):
                for k, v in ky('kn-%03d' % i).items():
                    z.writestr('bo/kn-%03d/%s' % (i, k), v)
            for k, v in CHAN.items():
                z.writestr('bo/xoa-het/' + k, v)
            z.writestr('bo/anh-chup/logo.txt', 'không phải kỹ năng')
        td = TrinhDuyet('thuong', '1366x768')
        self.addCleanup(td.dong)
        td.den(url + '#/man/ky-nang')
        T = td.tinh
        het = time.time() + 20
        while not T("!!document.querySelector('#kn-tha [data-kieu=zip]')&&!document.getElementById('kn-them').hidden"):
            self.assertLess(time.time(), het, 'màn Kỹ năng chưa mở')
            time.sleep(0.1)
        T("(function(){var x=document.querySelector('dialog.bv-hd [value=bo]');x&&x.click();return 1})()")      # bỏ hướng dẫn lần đầu
        zp = os.path.join(self.tmp, 'bo.zip')
        with open(zp, 'wb') as f:
            f.write(b.getvalue())
        chon_ky_nang_gia(self, T, [zp], nhan=None)          # B86: hộp chọn của Windows giả trả một tệp .zip
        het = time.time() + 30
        while not T("!!document.querySelector('dialog.m-kn-hoi[open]')"):
            self.assertLess(time.time(), het, 'chưa có hộp Nhận của Bàn Việc')
            time.sleep(0.05)
        self.assertEqual(T("document.getElementById('kn-hoi-t').textContent"), 'Nhận 201 kỹ năng?')
        self.assertIn('(từ 1 tệp .zip)', T("document.querySelector('dialog.m-kn-hoi summary').textContent"))
        self.assertFalse(T("!!document.querySelector('dialog.m-kn-hoi [name=kn-noi]')"))      # bàn thường không có chọn nơi để
        T("document.querySelector('dialog.m-kn-hoi [value=nhan]').click()")
        het, giua = time.time() + 180, False
        while not T("!!document.querySelector('#kn-kq .m-kn-tong')"):
            self.assertLess(time.time(), het, 'chưa xong 201 kỹ năng')
            if not giua and T("(function(){var p=document.getElementById('kn-lo-tien');return !!p&&p.value>40})()"):
                giua = True
                T("document.getElementById('kn-kq').scrollIntoView({block:'center'})")
                self.assertRegex(T("document.getElementById('kn-lo-so').textContent"), r'^Đã rà \d+/201 trên máy bạn \(\d+%\)$')
                self.assertRegex(T("document.getElementById('kn-lo-chu').textContent"), r'^Đang rà: (kn-\d{3}|xoa-het)$')
                _anh(td, 'tien-do')
            time.sleep(0.05)
        kq = T("document.getElementById('kn-kq').innerText")
        self.assertIn('Đã rà xong 201/201 trên máy bạn, đã bật 200 kỹ năng cho bạn dùng.', kq)      # B86: dùng được ngay, không chờ công ty
        self.assertIn('Đã lên công ty 0 - Trùng bỏ qua 0 - Lỗi 0', kq)
        self.assertIn('Gửi lên công ty: đang gửi… Công ty đã nhận 0/200.', kq)
        nhom = "JSON.stringify([].map.call(document.querySelectorAll('#kn-kq .m-kn-mo'),function(b){return [b.textContent,b.getAttribute('aria-expanded')]}))"
        self.assertEqual(json.loads(T(nhom)), [['Lỗi (0)', 'false'], ['Bị chặn (1)', 'true'], ['Trùng bỏ qua (0)', 'false'], ['Đang gửi (200)', 'false'],
                                               ['Đã lên công ty (0)', 'false'], ['Bỏ qua, không phải kỹ năng (1)', 'false']])   # chỉ nhóm cần làm gì mới tự mở
        self.assertEqual(T("document.querySelectorAll('#kn-kq .m-kn-dong1').length"), 1)           # nhóm đóng không vẽ dòng nào
        self.assertRegex(T("document.querySelector('#kn-kq .m-kn-dong1').textContent"), r'^xoa-het → Kỹ năng này bị chặn vì .*có lệnh xoá file trên máy\. Bàn Việc chặn để bảo vệ dữ liệu của bạn\.Xoá kỹ năng nàyNhờ người duyệt xem$')
        T("document.querySelector('#kn-kq [data-nhom=\"kq:dang\"]').click()")
        het = time.time() + 10
        while T("document.querySelectorAll('#kn-kq .m-kn-dong1').length") != 51:          # mở nhóm thì từng 50 dòng
            self.assertLess(time.time(), het, 'mở nhóm Đang gửi chưa ra 50 dòng')
            time.sleep(0.1)
        self.assertEqual(T("document.querySelector('#kn-kq [data-lam=them-nhom]').textContent"), 'Xem thêm 50 mục (còn 150)')
        T("document.querySelector('#kn-kq [data-lam=them-nhom]').click()")
        time.sleep(0.2)
        self.assertEqual(T("document.querySelectorAll('#kn-kq .m-kn-dong1').length"), 101)
        T("(function(){var o=document.getElementById('kn-kq-tim');o.value='kn-19';o.dispatchEvent(new Event('input',{bubbles:true}));return 1})()")
        time.sleep(0.2)
        self.assertEqual(json.loads(T("JSON.stringify([].map.call(document.querySelectorAll('#kn-kq .m-kn-dong1'),function(x){return x.textContent}))")),
                         ['kn-%03d' % i for i in range(190, 200)])                                 # ô tìm trong kết quả
        T("(function(){var o=document.getElementById('kn-kq-tim');o.value='';o.dispatchEvent(new Event('input',{bubbles:true}));return 1})()")
        T("document.querySelector('#kn-kq [data-nhom=\"kq:dang\"]').click()")
        time.sleep(0.2)
        T("document.getElementById('kn-kq').scrollIntoView({block:'start'})")
        _anh(td, 'ket-qua')
        for _ in range(12):           # máy chủ nhận 20 phiếu mỗi bàn mỗi lượt; 8 lô
            self.tick()
            binh.dong_bo()
        T("HM.api.hoiNgay().then(function(){return 1})")
        het = time.time() + 20
        T("document.getElementById('kn-t-toi').click()")                      # thả xong màn ở thẻ Thêm; bảng Của tôi ở thẻ Của tôi
        while 'Công ty đã nhận, chờ duyệt' not in T("document.getElementById('kn-noi').innerText"):
            self.assertLess(time.time(), het, 'bảng Của tôi chưa ghi trạng thái ở công ty')
            time.sleep(0.1)
        noi = T("document.getElementById('kn-noi').innerText")
        self.assertIn('Đã lên công ty (200)', noi)
        self.assertIn('Ở công ty', noi)                     # tiêu đề cột như mục Hướng dẫn (10-ky-nang.md)
        self.assertNotIn('Host', noi)                       # B221: chữ trên màn nhân viên không gọi máy chủ là Host
        self.assertIn('Đã lên công ty 200 - Trùng bỏ qua 0 - Lỗi 0', T("document.getElementById('kn-kq').innerText"))      # bảng kết quả theo câu trả lời
        self.assertEqual(T("document.querySelectorAll('#kn-noi .m-kn-bang tbody tr').length"), 50)        # mỗi trang 50 mục
        self.assertIn('Trang 1/5', T("document.getElementById('kn-noi').innerText"))
        T("document.getElementById('kn-kq').innerHTML=''")
        T("document.querySelector('[data-lam=loc][data-loc=loi]').click()")
        het = time.time() + 10
        while T("document.querySelectorAll('#kn-noi .m-kn-bang tbody tr').length") != 1:
            self.assertLess(time.time(), het, 'lọc Lỗi chưa còn một mục')
            time.sleep(0.1)
        dong = T("document.querySelector('#kn-noi .m-kn-bang tbody tr').innerText")
        self.assertIn('Bị chặn', dong)
        self.assertIn('Không gửi khi còn bị chặn', dong)
        T("document.querySelector('#kn-noi .m-kn-bang').closest('section').scrollIntoView({block:'start'})")
        _anh(td, 'loc-loi')
        T("document.querySelector('[data-lam=loc][data-loc=tat]').click()")
        time.sleep(0.2)
        T("document.querySelector('#kn-noi .m-kn-bang').closest('section').scrollIntoView({block:'start'})")
        time.sleep(0.3)
        _anh(td, 'bang-cua-toi')


class ManSepDuyetTrinhDuyet(_NenB78Lo):
    """Trang thật của bàn sếp (An): thẻ "Chờ bạn duyệt" kể tên, bàn gửi, mục đích, kết quả rà và chữ SKILL.md; chọn tầng rồi Duyệt, hay gõ lý do rồi
    Không duyệt. Lý do về tới bàn Binh."""

    def test_sep_duyet_va_khong_duyet(self):
        import giao_dien
        import test_giao_dien as gd
        if not gd.TRINH_DUYET:
            self.skipTest('không có Chrome, Chromium hay Edge trên máy này')
        self.sep('An')
        kkn.phat_hanh(self.kn, 'ky-nang/vai-tro/ke-toan/so-quy', ky('so-quy'), os.path.join(self.tmp, 'Cho-xoa'))
        binh = lkn.LuatKyNang(self.nha('Binh'), goc=os.path.join(self.tmp, 'Binh-cong-ty'), kenh=b78.mat_mang)
        for t in ('bao-cao-kho', 'nhac-cong-no'):
            binh.them(t, ky(t), gui=False)
        binh.lenh('de-xuat-lo', '')
        self.tick()
        binh.dong_bo()
        self.an.dong_bo()
        url = ban_viec_thu(self, 'du-man')
        giao_dien.S['luat_ky_nang'] = self.an
        td = TrinhDuyet('thuong', '1366x768')
        self.addCleanup(td.dong)
        td.den(url + '#/man/ky-nang')
        T = td.tinh
        het = time.time() + 20
        while not T("!!document.querySelector('.m-kn-duyet li[data-ma]')"):
            self.assertLess(time.time(), het, 'chưa có thẻ Chờ bạn duyệt')
            time.sleep(0.1)
        T("(function(){var x=document.querySelector('dialog.bv-hd [value=bo]');x&&x.click();return 1})()")
        the = T("document.querySelector('.m-kn-duyet').textContent")
        for chu in ('Chờ bạn duyệt', 'bao-cao-kho', 'Bàn Binh gửi.', 'Dùng để: Việc bao-cao-kho.', 'Bàn Việc rà không thấy gì lạ.'):
            self.assertIn(chu, the)
        self.assertEqual(json.loads(T("JSON.stringify([].map.call(document.querySelectorAll('.m-kn-duyet li select option'),function(o){return o.textContent}).slice(0,2))")),
                         ['Kho công ty (ai cần thì kéo về)', 'Mọi bàn'])
        T("document.querySelector('.m-kn-duyet details').open=true")
        T("document.querySelector('.m-kn-duyet').scrollIntoView({block:'start'})")
        time.sleep(0.3)
        _anh(td, 'sep-duyet')
        T("(function(){var li=document.querySelectorAll('.m-kn-duyet li[data-ma]')[1];li.querySelector('[data-ly-do]').value='Trùng việc với bao-gia.';"
          "li.querySelector('[data-lenh=khong-duyet]').click();return 1})()")
        T("(function(){var li=document.querySelectorAll('.m-kn-duyet li[data-ma]')[0];li.querySelector('select').value='vai ke-toan';"
          "li.querySelector('[data-lenh=duyet]').click();return 1})()")
        het = time.time() + 20
        while len([p for _, p in self.an._phieu() if p['loai'] == 'ky_nang_quyet']) < 2:
            self.assertLess(time.time(), het, 'Bàn Việc chưa ghi hai phiếu quyết')
            time.sleep(0.1)
        self.tick()
        binh.dong_bo()
        self.an.dong_bo()
        self.assertIn('ky-nang/vai-tro/ke-toan/bao-cao-kho', kkn.tinh_trang(self.kn))
        dx_ = {x['ten']: x['dx'] for x in binh.trang_thai()['dang'] if x['nguon'] == 'toi'}
        self.assertEqual((dx_['bao-cao-kho']['tt'], dx_['nhac-cong-no']['tt'], dx_['nhac-cong-no']['ly_do']), ('duyet', 'bo', 'Trùng việc với bao-gia.'))
        T("HM.api.hoiNgay().then(function(){return 1})")
        het = time.time() + 20
        while 'Không có kỹ năng nào chờ bạn duyệt.' not in T("document.querySelector('.m-kn-duyet').innerText"):
            self.assertLess(time.time(), het, 'thẻ Chờ bạn duyệt chưa trống')
            time.sleep(0.1)


if __name__ == '__main__':
    unittest.main()
