# -*- coding: utf-8 -*-
"""B81 (chủ 11/12 15:38): kho kỹ năng công ty và kỹ năng riêng của sếp.

- Sếp thả kỹ năng, chọn "Chỉ máy tôi": kỹ năng bật trên máy sếp, không có trong thư nào gửi máy chủ (phiếu kn-hoi), máy chủ không lưu nội dung.
  Sau đó "Đưa vào kho" (lệnh dua-kho, chọn nhiều) mới gửi. "Gỡ khỏi kho" (chỉ sếp) ẩn mục khỏi kho; máy đã kéo về vẫn giữ.
- Hệ thống soạn: bộ khởi đầu theo 6 vai và việc mua phế liệu, cộng bản nháp B79 trùng kiểu việc của từ hai người, vào kho ở trạng thái chờ sếp
  xem. Sếp Giữ, Sửa hay Bỏ trên Bàn Việc; chỉ mục sếp Giữ mới hiện cho bàn khác."""
import time
from unittest import mock

from khung import *  # noqa: F401,F403
import luat_ky_nang as lkn
from thienkhu import kho_ky_nang as kkn, ky_nang_khoi_dau as kd, thoi_quen as tq
from test_b78_nhieu_ky_nang import _NenB78Lo, ky
import test_b78_hop_thu_ky_nang as b78

TV = 'ky-nang/thu-vien/'


class _NenB81(_NenB78Lo):
    def setUp(self):
        _NenB78Lo.setUp(self)
        self.sep('An')
        self.binh = lkn.LuatKyNang(self.nha('Binh'), goc=os.path.join(self.tmp, 'Binh-cong-ty'), kenh=b78.mat_mang)
        self.thu = []

    def gom(self):
        """Chép chữ mọi phiếu kn-hoi còn chờ của hai bàn (trước khi máy chủ nhận và bỏ phiếu)."""
        for ban in ('An', 'Binh'):
            d = os.path.join(self.kho, 'Nhan-vien', ban, hop_thu.TEN, 'kn-hoi')
            for f in os.listdir(d) if os.path.isdir(d) else []:
                self.thu.append(open(os.path.join(d, f), encoding='utf-8').read())

    def vong(self, n=2):
        for _ in range(n):
            self.an.dong_bo()
            self.binh.dong_bo()
            self.gom()
            self.tick()

    def ds(self, ban, d=None):
        return mc.ky_nang_tt.kenh(ban, 'ky_nang_ds', d or {})

    def tv(self, ban):
        return {x['khoa']: x for x in self.ds(ban)['thu_vien']}

    def toi(self, ban='an'):
        return {x['ten']: x for x in getattr(self, ban).trang_thai()['dang'] if x['nguon'] == 'toi'}


class ChiMayToi(_NenB81):
    def test_chi_may_toi_khong_roi_may_roi_dua_vao_kho(self):
        ten = ['rieng-%d' % i for i in range(3)]
        for t in ten:
            r = self.an.them(t, ky(t), gui=False, rieng=True)
            self.assertEqual((r['ok'], r['bat'], r['dx']), (True, True, None), r)
        self.assertEqual(self.an.lenh('de-xuat-lo', '')['xep'], 0)
        self.assertEqual(self.an.lenh('de-xuat-het', '')['xep'], 0)                     # "Đề xuất tất cả" không kéo theo mục chỉ máy tôi
        self.assertTrue(self.an.ho_so({'phong': 'Kế toán'})['ok'])
        self.vong()
        x = self.toi()['rieng-0']
        self.assertEqual((x['rieng'], x['bat'], x['dx'], x['cho_gui']), (True, True, None, False))
        self.assertIn('rieng-0', self.an.ky_nang_cc())                                   # trợ lý trên máy sếp vẫn dùng
        dau = [ky(t)['SKILL.md'].split('Làm từng bước ')[1].split()[0] for t in ten]
        thu = '\n'.join(self.thu)
        self.assertTrue(self.thu)                                                        # có phiếu đi (danh sách, hồ sơ) mà không mang mục riêng
        for t, d in zip(ten, dau):
            self.assertNotIn(t, thu)
            self.assertNotIn(d, thu)
        tren_host = ''.join(open(os.path.join(r, f), encoding='utf-8', errors='replace').read() for g in (self.kn, self.nk)
                            for r, _, fs in os.walk(g) for f in fs)
        for t, d in zip(ten, dau):
            self.assertNotIn(t, tren_host)
            self.assertNotIn(d, tren_host)
        r = self.an.lenh('dua-kho', '', ds=['toi/rieng-0', 'toi/rieng-1', 'toi/khong-co'])
        self.assertEqual((r['ok'], r['xep']), (True, 2), r)
        self.vong()
        self.assertEqual(set(self.tv('Binh')) & {TV + t for t in ten}, {TV + 'rieng-0', TV + 'rieng-1'})
        x = self.toi()
        self.assertEqual((x['rieng-0']['rieng'], x['rieng-0']['dx']['tt'], x['rieng-2']['rieng']), (False, 'duyet', True))

    def test_ban_thuong_khong_co_chi_may_toi_mac_dinh(self):
        r = self.binh.them('mau-tin', ky('mau-tin'), gui=False)
        self.assertEqual(r['dx'], None)
        self.assertFalse(self.toi('binh')['mau-tin']['rieng'])
        self.assertEqual(self.binh.lenh('de-xuat-lo', '')['xep'], 1)

    def test_go_khoi_kho_khong_xoa_o_may_da_keo(self):
        self.an.them('doi-chieu', ky('doi-chieu'), gui=False, rieng=True)
        self.an.lenh('dua-kho', '', ds=['toi/doi-chieu'])
        self.vong()
        self.assertIn(TV + 'doi-chieu', self.tv('Binh'))
        self.assertTrue(self.binh.lenh('cai', TV + 'doi-chieu')['ok'])
        self.vong()
        self.assertIn('doi-chieu', self.binh.ky_nang_cc())
        self.assertIn('error', mc.ky_nang_tt.kenh('Binh', 'ky_nang_go_kho', {'khoa': TV + 'doi-chieu'}))      # bàn thường không gỡ được
        r = self.an.lenh('go-kho', 'toi/doi-chieu')
        self.assertTrue(r.get('ok'), r)
        self.vong()
        self.assertNotIn(TV + 'doi-chieu', self.tv('Binh'))                             # khỏi kho
        self.assertNotIn(TV + 'doi-chieu', self.tv('An'))
        self.assertIn('doi-chieu', self.binh.ky_nang_cc())                              # máy đã kéo về vẫn giữ
        self.assertIn(TV + 'doi-chieu', [x['khoa'] for x in self.ds('Binh')['ds']])
        x = self.toi()['doi-chieu']
        self.assertEqual((x['rieng'], x['dx'], x['bat']), (True, None, True))           # về lại Chỉ máy tôi trên máy sếp
        self.an.lenh('dua-kho', '', ds=['toi/doi-chieu'])                              # đưa lại vào kho thì hiện lại
        self.vong()
        self.assertIn(TV + 'doi-chieu', self.tv('Binh'))

    def test_go_kho_tu_the_kho(self):
        mc.ky_nang_tt.kenh('An', 'ky_nang_de_xuat', {'ten': 'so-quy', 'tang': 'cong-ty', 'tep': ky('so-quy')})
        self.vong()
        self.assertTrue(self.an.lenh('go-kho', TV + 'so-quy').get('ok'))
        self.tick()                                                                     # máy chủ nhận phiếu của bàn
        self.assertNotIn(TV + 'so-quy', self.tv('An'))
        self.assertIn('error', mc.ky_nang_tt.kenh('An', 'ky_nang_go_kho', {'khoa': TV + 'so-quy'}))        # gỡ rồi thì không gỡ lại
        self.assertIn('error', mc.ky_nang_tt.kenh('An', 'ky_nang_go_kho', {'khoa': 'ky-nang/cong-ty/bao-gia'}))   # chỉ mục trong kho
        self.assertEqual(self.binh.lenh('go-kho', TV + 'so-quy').get('loi'), 'Chỉ sếp mới gỡ được kỹ năng khỏi kho.')


class HeThongSoan(_NenB81):
    def soan(self):
        return mc.ky_nang_tt.KY_NANG._he_thong(time.time())

    def test_bo_khoi_dau_sach_va_dung_luat(self):
        self.assertEqual(sorted(kd.VAI), ['bao-cao', 'cong-no', 'giay-to', 'hoa-don', 'hop-dong', 'ke-toan'])
        bo = kd.bo()
        self.assertEqual(len(bo), 7)
        self.assertIn('mua-phe-lieu', ' '.join(t for t, _ in bo))
        for t, tep in bo:
            self.assertEqual((kkn.kiem_tep(tep), kkn.quet(tep), kd.cam(tep)), ('', [], ''), t)
            self.assertIn('[CẦN CUNG CẤP', tep['SKILL.md'], t)
        self.assertTrue(kd.cam({'SKILL.md': 'Tính lương tháng cho nhân viên.'}))
        self.assertTrue(kd.cam({'SKILL.md': 'Xoá file cũ trong thư mục.'}))
        self.assertTrue(kd.cam({'SKILL.md': 'Soạn hợp đồng lao động.'}))

    def test_cho_sep_xem_roi_giu_sua_bo(self):
        self.assertEqual(self.soan(), 7)
        self.assertEqual(self.soan(), 0)                                                # soạn một lần
        tvb, tva = self.tv('Binh'), self.tv('An')
        self.assertFalse([k for k in tvb if tvb[k].get('he_thong')])                    # chưa Giữ thì bàn khác không thấy
        cho = sorted(k for k in tva if tva[k].get('he_thong') == 'cho')
        self.assertEqual(len(cho), 7)
        self.assertIn('[CẦN CUNG CẤP', tva[cho[0]]['skill'])
        k0, k1, k2 = cho[:3]
        self.assertIn('error', mc.ky_nang_tt.kenh('Binh', 'ky_nang_lay', {'khoa': k0}))     # kéo thẳng cũng không được
        self.assertNotIn(k0, [x['khoa'] for x in self.ds('Binh', {'keo': [k0]})['ds']])
        self.assertIn('error', mc.ky_nang_tt.kenh('Binh', 'ky_nang_he_thong', {'khoa': k0, 'lenh': 'giu'}))
        self.vong()
        kho = {x['ma']: x for x in self.an.trang_thai()['kho']}
        self.assertEqual((kho[k0]['he_thong'], kho[k0]['cho_sep']), (True, True))
        self.assertTrue(self.an.lenh('he-thong', k0, hanh='giu').get('ok'))
        moi = kho[k1]['skill'].replace('[CẦN CUNG CẤP', 'Theo mẫu công ty. [CẦN CUNG CẤP', 1)
        self.assertTrue(self.an.lenh('he-thong', k1, hanh='sua', chu=moi).get('ok'))
        self.assertTrue(self.an.lenh('he-thong', k2, hanh='bo').get('ok'))
        self.tick()
        self.assertIn('error', mc.ky_nang_tt.kenh('An', 'ky_nang_he_thong', {'khoa': k0, 'lenh': 'bo'}))     # Giữ rồi thì không còn chờ
        tvb = self.tv('Binh')
        self.assertEqual((tvb[k0]['he_thong'], tvb[k1]['he_thong']), ('giu', 'giu'))
        self.assertNotIn(k2, tvb)
        self.assertNotIn('skill', tvb[k0])
        self.assertEqual(mc.ky_nang_tt.kenh('Binh', 'ky_nang_lay', {'khoa': k1})['tep']['SKILL.md'], moi)
        self.assertEqual(self.soan(), 0)                                                # bỏ rồi không soạn lại
        r = mc.ky_nang_tt.kenh('An', 'ky_nang_he_thong', {'khoa': cho[3], 'lenh': 'sua', 'chu': 'Xoá file cũ.\n'})
        self.assertIn('error', r)

    def test_ban_nhap_b79_cua_hai_nguoi_vao_kho(self):
        tep = {'SKILL.md': '---\nname: doi-chieu-phieu-can\ndescription: Đối chiếu phiếu cân với phiếu mua.\n---\n\nLàm từng bước. [CẦN CUNG CẤP: mẫu phiếu]\n'}
        mot = {'SKILL.md': tep['SKILL.md'].replace('doi-chieu-phieu-can', 'tom-tat-ngay').replace('Đối chiếu phiếu cân với phiếu mua', 'Tóm tắt ngày')}

        def dat(d):
            for ban, core, t, tp in (('An', ['can', 'phieu'], 'doi-chieu-phieu-can', tep), ('Binh', ['can', 'phieu'], 'doi-chieu-phieu-can', tep),
                                     ('Binh', ['ngay', 'tom'], 'tom-tat-ngay', mot)):
                d['ds'].append({'ma': ban + t[:4], 'ban': ban, 'core': core, 'viec': t, 'n': 4, 'luc': 1, 'tt': 'moi', 'ten': t, 'mo_ta': '', 'tep': tp})
        mc.ky_nang_tt.KY_NANG.sua_tu_tao(dat)
        self.assertEqual(tq.chung(mc.ky_nang_tt.KY_NANG._so_tu_tao()), [('doi-chieu-phieu-can', tep)])
        self.soan()
        tva = self.tv('An')
        self.assertEqual(tva[TV + 'doi-chieu-phieu-can']['he_thong'], 'cho')
        self.assertNotIn(TV + 'tom-tat-ngay', tva)                                       # việc của một người: vẫn riêng người đó




def _anh(td, ten):
    """Ảnh màn cho báo cáo: chỉ khi đặt B81_ANH (thư mục ảnh)."""
    d = os.environ.get('B81_ANH')
    if d:
        import base64
        with open(os.path.join(d, 'b81-%s.png' % ten), 'wb') as f:
            f.write(base64.b64decode(td.gui('Page.captureScreenshot', format='png')['data']))


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
class ManKhoTrinhDuyet(_NenB81):
    """Trang thật của bàn sếp An: thả .zip ba kỹ năng, hộp hỏi một lần (mặc định Chỉ máy tôi), kết quả nhóm Chỉ trên máy tôi, không phiếu nào
    lên công ty; thẻ Của tôi chọn hai mục, Đưa các mục đã chọn vào kho; thẻ Kho kỹ năng công ty ba nhóm gập, Giữ một mục hệ thống soạn, Gỡ khỏi kho."""

    def test_sep_tha_chi_may_toi_roi_dua_vao_kho(self):
        import giao_dien
        import test_giao_dien as gd
        if not gd.TRINH_DUYET:
            self.skipTest('không có Chrome, Chromium hay Edge trên máy này')
        mc.ky_nang_tt.kenh('An', 'ky_nang_de_xuat', {'ten': 'so-quy', 'tang': 'cong-ty', 'tep': ky('so-quy')})
        mc.ky_nang_tt.KY_NANG._he_thong(time.time())
        self.vong()
        url = ban_viec_thu(self, 'du-man')
        giao_dien.S['luat_ky_nang'] = self.an
        self.an.video(0, het=True)      # B81: bàn mẫu đã xem hết video bắt buộc của màn Kỹ năng
        ten = ['bao-gia-%d' % i for i in range(3)]
        zp = viet_zip(self.tmp, 'bo.zip', {'bo/%s/%s' % (t, k): v for t in ten for k, v in ky(t).items()})
        td = TrinhDuyet('thuong', '1366x768')
        self.addCleanup(td.dong)
        td.den(url + '#/man/ky-nang')
        T = td.tinh

        def cho(js, bao, giay=30):
            het = time.time() + giay
            while not T(js):
                self.assertLess(time.time(), het, bao)
                time.sleep(0.1)

        def moi():
            self.vong()
            T("HM.api.hoiNgay().then(function(){return 1})")
        cho("!!document.querySelector('#kn-tha [data-kieu=zip]')&&!document.getElementById('kn-them').hidden", 'màn Kỹ năng chưa mở')
        T("(function(){var x=document.querySelector('dialog.bv-hd [value=bo]');x&&x.click();return 1})()")
        self.assertEqual(T("document.getElementById('kn-video').getAttribute('href')"), '#/man/xem-video/ky-nang')
        self.assertEqual(T("document.getElementById('kn-t-kho').textContent").split(' (')[0], 'Kho kỹ năng công ty')
        self.assertEqual(T("document.querySelector('.m-kn-the [role=tab]:nth-child(2)').id"), 'kn-t-kho')       # ngay sau Của tôi
        chon_ky_nang_gia(self, T, [zp], nhan=None)                                            # B86: hộp chọn của Windows giả
        cho("!!document.querySelector('dialog.m-kn-hoi[open]')", 'chưa hỏi Chỉ máy tôi hay Đưa vào kho')
        hop = T("document.querySelector('dialog.m-kn-hoi').innerText")
        for can in ('Nhận 3 kỹ năng?', 'Xem tên 3 kỹ năng (từ 1 tệp .zip)', 'không gửi đi đâu cho tới khi bạn chọn.', 'Để ở đâu?', 'Chỉ máy tôi', 'Đưa vào kho công ty'):
            self.assertIn(can, hop)                                                            # B86: một hộp, gộp luôn lựa chọn của sếp
        self.assertEqual(T("document.querySelector('dialog.m-kn-hoi [name=kn-noi]:checked').value"), 'rieng')   # mặc định Chỉ máy tôi
        self.assertEqual(T("document.activeElement.value"), 'nhan')
        _anh(td, 'hoi-sep')
        T("document.querySelector('dialog.m-kn-hoi [value=nhan]').click()")
        cho("!!document.querySelector('#kn-kq .m-kn-tong')", 'chưa xong lần thả')
        self.assertIn('Chỉ trên máy tôi 3 - Trùng bỏ qua 0 - Lỗi 0', T("document.getElementById('kn-kq').innerText"))
        self.assertNotIn('Đã xếp', T("document.getElementById('kn-kq').innerText"))
        moi()
        for t in ten:                                                                          # không phiếu nào mang tên hay chữ kỹ năng
            self.assertFalse([x for x in self.thu if t in x], t)
        T("document.getElementById('kn-t-toi').click()")
        cho("document.querySelectorAll('[data-chon-toi]').length===3", 'Của tôi chưa có ô chọn cho ba mục chỉ máy tôi')
        self.assertEqual(T("[].filter.call(document.querySelectorAll('.m-kn-bang td'),function(x){return x.textContent==='Chỉ máy tôi'}).length"), 3)
        for i in (0, 1):
            T("document.querySelectorAll('[data-chon-toi]')[%d].click()" % i)
        cho("document.querySelector('[data-lam=dua-chon]').textContent==='Đưa các mục đã chọn vào kho (2)'", 'chưa đếm hai mục đã chọn')
        T("document.querySelector('[data-lam=dua-chon]').click()")
        cho("document.querySelectorAll('[data-chon-toi]').length===1", 'hai mục chưa rời Chỉ máy tôi')
        moi()
        moi()
        self.assertEqual(sorted(k[len(TV):] for k in self.tv('Binh') if k[len(TV):].startswith('bao-gia')), ten[:2])
        cho("!!document.querySelector('#kn-noi [data-lam=xem-kho][data-ma=\"%s%s\"]')" % (TV, ten[0]), 'Của tôi chưa có nút Xem trong kho')
        T("document.querySelector('#kn-noi [data-lam=xem-kho][data-ma=\"%s%s\"]').click()" % (TV, ten[0]))      # B86: mở thẻ Kho, cuộn tới mục
        nhom = "JSON.stringify([].map.call(document.querySelectorAll('#kn-noi .m-kn-mo'),function(b){return [b.textContent,b.getAttribute('aria-expanded')]}))"
        cho("document.querySelectorAll('#kn-noi .m-kn-mo').length>=3", 'thẻ kho chưa có nhóm')
        self.assertEqual(T("document.getElementById('kn-t-kho').getAttribute('aria-selected')"), 'true')
        self.assertEqual(T("document.querySelector('.m-kn-den').dataset.ma"), TV + ten[0])
        self.assertEqual(T("document.querySelector('.m-kn-tv [data-loc=tat]').getAttribute('aria-pressed')"), 'true')      # B86: mặc định Tất cả
        self.assertEqual(json.loads(T(nhom)), [['Bạn vừa đưa lên (2)', 'true'], ['Hệ thống soạn (7)', 'false'], ['Sếp đưa lên (1)', 'false']])     # B86: mục vừa đưa lên đứng đầu
        self.assertEqual(T("[].map.call(document.querySelectorAll('[data-nhom=\"tv:vua\"]~* .m-kn-dong b,.m-kn-dong b'),function(b){return b.textContent}).slice(0,2).sort().join()"), ','.join(ten[:2]))
        self.assertIn('7 chờ bạn xem', T("document.getElementById('kn-noi').innerText"))
        T("document.querySelector('#kn-noi [data-nhom=\"tv:he-thong\"]').click()")
        cho("document.querySelectorAll('#kn-noi [data-lam=ht][data-hanh=giu]').length===7", 'chưa có nút Giữ')
        k0 = T("document.querySelector('#kn-noi [data-lam=ht][data-hanh=giu]').dataset.ma")
        _anh(td, 'kho')
        T("document.querySelector('#kn-noi [data-lam=ht][data-hanh=giu]').click()")
        cho("document.querySelectorAll('#kn-noi [data-lam=ht][data-hanh=giu]').length===7&&!document.querySelector('[data-lam=ht][data-hanh=giu]').disabled", 'nút Giữ chưa xong')
        moi()
        cho("document.querySelectorAll('#kn-noi [data-lam=ht][data-hanh=giu]').length===6", 'Giữ chưa về trang')
        self.assertEqual(self.tv('Binh')[k0]['he_thong'], 'giu')
        T("document.querySelector('#kn-noi [data-nhom=\"tv:sep\"]').click()")
        cho("!!document.querySelector('#kn-noi [data-lenh=go-kho][data-ma=\"%sso-quy\"]')" % TV, 'chưa có nút Gỡ khỏi kho: ' + T("document.getElementById('kn-noi').innerHTML").split('tv:sep')[-1][:1500])
        T("document.querySelector('#kn-noi [data-lenh=go-kho][data-ma=\"%sso-quy\"]').click()" % TV)
        cho("!!document.querySelector('dialog.bv-hop [value=co]')", 'chưa hỏi lại trước khi gỡ')
        T("document.querySelector('dialog.bv-hop [value=co]').click()")
        time.sleep(0.5)
        moi()
        cho("!document.querySelector('#kn-noi [data-ma=\"%sso-quy\"]')" % TV, 'so-quy chưa rời kho')
        self.assertNotIn(TV + 'so-quy', self.tv('Binh'))


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
class NghinMucKho(unittest.TestCase):
    def test_kho_1000_muc_van_nhe(self):
        import test_giao_dien as gd
        from test_ban_viec_moi import BOC
        if not gd.TRINH_DUYET:
            self.skipTest('không có Chrome, Chromium hay Edge trên máy này')
        kho = [{'ma': TV + 'nhom-%02d-kn-%04d' % (i % 20, i), 'ten': 'nhom-%02d-kn-%04d' % (i % 20, i), 'mo_ta': 'Việc số %d.' % i, 'thu_vien': True,
                'phien_ban': 1, 'goi_y': 'Vì bạn làm việc %d.' % i if i < 5 else '', 'goi_y_hang': i, 'he_thong': i >= 990, 'cho_sep': False} for i in range(1000)]
        KN = {'dang': [], 'luat': [], 'kho': kho, 'tong': 1000, 'vai': [], 'duong': {'kenh': 'lan', 'luc': 0}}
        url = ban_viec_thu(self, 'du-man')
        td = TrinhDuyet('thuong', '1366x768')
        self.addCleanup(td.dong)
        td.den(url + '#/man/ky-nang')
        T = td.tinh
        T(BOC)
        T('window.__them=%s;HM.api.hoiNgay().then(function(){return 1})' % json.dumps({'ky_nang': KN}, ensure_ascii=False))
        het = time.time() + 20
        while not T("/Kho kỹ năng công ty \\(1000\\)/.test(document.getElementById('kn-t-kho').textContent)"):
            self.assertLess(time.time(), het, 'chưa nhận 1.000 mục')
            time.sleep(0.1)
        T("(function(){var x=document.querySelector('dialog.bv-hd [value=bo]');x&&x.click();return 1})()")
        t0 = T("performance.now()")
        T("document.getElementById('kn-t-kho').click()")
        self.assertLess(T("performance.now()") - t0, 1000)                                  # vẽ thẻ kho 1.000 mục dưới 1 giây
        nhom = json.loads(T("JSON.stringify([].map.call(document.querySelectorAll('#kn-noi .m-kn-mo'),function(b){return [b.textContent,b.getAttribute('aria-expanded')]}))"))
        self.assertEqual(nhom, [['Hợp với việc của bạn (5)', 'false'], ['Hệ thống soạn (10)', 'false'], ['Sếp đưa lên (990)', 'false']])
        self.assertEqual(T("document.querySelectorAll('#kn-noi .m-kn-dong').length"), 0)       # nhóm đóng không vẽ dòng nào
        T("document.querySelector('#kn-noi [data-nhom=\"tv:sep\"]').click()")
        self.assertEqual(T("document.querySelectorAll('#kn-noi .m-kn-nhom-con .m-kn-mo').length"), 20)
        self.assertEqual(T("document.querySelectorAll('#kn-noi .m-kn-dong').length"), 0)



class VideoKyNang(unittest.TestCase):
    """Video màn Kỹ năng (cong-cu/video-ky-nang): tệp MP4 không quá 8 MB, phục vụ ở /huong-dan-ky-nang.mp4, đóng vào exe, chương khớp phim nguồn."""
    TEN = 'huong-dan-ky-nang.mp4'

    def test_tep_duong_va_goi(self):
        import re
        import giao_dien
        tep = os.path.join(GOC, 'van-phong', 'vendor', self.TEN)
        with open(tep, 'rb') as f:
            self.assertEqual(f.read(12)[4:8], b'ftyp')
        self.assertLessEqual(os.path.getsize(tep), 8 * 1024 * 1024)
        self.assertEqual(giao_dien.TEP['/' + self.TEN], ('vendor/' + self.TEN, 'video/mp4'))
        with open(os.path.join(GOC, 'tram', 'dong_goi.py'), encoding='utf-8') as f:
            self.assertRegex(f.read(), r"'vendor', '%s'\) \+ os\.pathsep \+ 'web/vendor'" % re.escape(self.TEN))

    def _doc(self, *duong):
        with open(os.path.join(GOC, *duong), encoding='utf-8') as f:
            return f.read()

    def test_chuong_khop_phim_nguon(self):
        """Chủ 16:37 và 16:39: phim dựng cùng cách video bỏ file (B74), bảy chương bấm được; chương 7 chỉ cho người duyệt."""
        import re
        bat_dau, t = {}, 0
        for c in json.loads(self._doc('cong-cu', 'video-ky-nang', 'src', 'scenes.json'))['scenes']:
            bat_dau[c['id']] = t
            t += c['dur']
        js = self._doc('van-phong', 'src', 'ban-viec', 'man', 'video.js')
        ch = re.findall(r"\[(\d+),'([^']+)'\]", re.search(r'const CHUONG_KN=(\[.*?\]);', js).group(1))
        self.assertEqual([int(g) for g, _ in ch], [bat_dau[i] for i in ('mo', 'the', 'tha', 'noi', 'kho', 'loi', 'sep')])
        self.assertEqual([x for _, x in ch], ['Kỹ năng là gì', 'Năm thẻ trên màn Kỹ năng', 'Cách thả kỹ năng', 'Chỉ máy tôi hay Đưa vào kho',
                                              'Kho kỹ năng công ty', 'Lỗi hay gặp', 'Dành cho người duyệt'])
        het = int(re.search(r'const HET_KN=(\d+);', js).group(1))
        self.assertEqual(het, bat_dau['sep'])          # người không duyệt dừng đúng trước đoạn của người duyệt
        self.assertTrue(150 <= t <= 185, t)            # cả phim chừng 2,5 tới 3 phút
        self.assertTrue(20 <= t - het <= 30, t - het)

    def test_tieng_bam_khop_giay_bam_cua_hinh(self):
        """Tiếng bấm trong score.js khớp từng lần con trỏ bấm (mảng bấm của W.tro trong mỗi cảnh), không thừa không thiếu."""
        import re
        bam = json.loads(re.sub(r'(\w+):', r'"\1":', re.search(r'const BAM = (\{.*?\});', self._doc('cong-cu', 'video-ky-nang', 'src', 'score.js')).group(1)))
        hinh = {}
        for ten in os.listdir(os.path.join(GOC, 'cong-cu', 'video-ky-nang', 'src')):
            m = re.match(r'scene-(\w+)\.js$', ten)
            giay = [float(x) for g in re.findall(r'\]\], \[([\d., ]+)\]\);', self._doc('cong-cu', 'video-ky-nang', 'src', ten)) for x in g.split(',')] if m else []
            if giay:
                hinh[m.group(1)] = sorted(giay)
        self.assertEqual(bam, hinh)

    def test_bo_ban_quay_man(self):
        """Chủ 16:37: bỏ bản quay màn (quay.py), chỉ còn nguồn phim trong src/."""
        for ten in ('quay.py', 'buoc.json'):
            self.assertFalse(os.path.exists(os.path.join(GOC, 'cong-cu', 'video-ky-nang', ten)), ten)


class VideoBatBuoc(_NenB81):
    """Chủ 16:34: lần đầu phải xem hết video màn Kỹ năng. Bàn nhớ chỗ đang xem; xem hết thì ghi theo số bản video, công ty nhớ theo bàn (cài lại
    không phải xem lại); video đổi bản thì phải xem lại một lần."""

    def test_nho_cho_dang_xem_roi_xem_het(self):
        self.assertEqual(self.binh.trang_thai()['video'], {'ban': lkn.VIDEO_BAN, 'xong': False, 'vi_tri': 0.0})
        self.assertEqual(self.binh.video(42.36), {'luu': True})
        self.assertEqual(self.binh.trang_thai()['video']['vi_tri'], 42.4)
        for sai in ('12', None, -1, 10 ** 6, True):
            self.assertIn('loi', self.binh.video(sai))
        lai = lkn.LuatKyNang(self.nha('Binh'), goc=os.path.join(self.tmp, 'Binh-cong-ty'), kenh=b78.mat_mang)     # tắt Bàn Việc mở lại
        self.assertEqual(lai.trang_thai()['video']['vi_tri'], 42.4)
        self.assertTrue(lai.video(0, het=True)['ok'])
        self.assertEqual(lai.trang_thai()['video'], {'ban': lkn.VIDEO_BAN, 'xong': True, 'vi_tri': 0.0})

    def test_doi_ban_video_phai_xem_lai(self):
        self.binh.video(0, het=True)
        with mock.patch.object(lkn, 'VIDEO_BAN', lkn.VIDEO_BAN + 1):
            self.assertFalse(self.binh.trang_thai()['video']['xong'])
            self.binh.video(0, het=True)
            self.assertTrue(self.binh.trang_thai()['video']['xong'])

    def test_cai_lai_lay_lai_tu_cong_ty_qua_hop_thu(self):
        self.binh.video(0, het=True)
        self.vong()
        self.assertTrue(any('"video": %d' % lkn.VIDEO_BAN in x for x in self.thu))           # phiếu hỏi danh sách mang bản đã xem
        self.assertEqual(self.ds('Binh')['video_xem'], lkn.VIDEO_BAN)
        self.assertEqual(self.ds('Binh', {'video': 0})['video_xem'], lkn.VIDEO_BAN)          # bàn báo nhỏ hơn: công ty giữ số lớn nhất
        self.assertEqual(self.ds('An')['video_xem'], 0)                                       # theo từng bàn
        moi = lkn.LuatKyNang(self.nha('Binh'), goc=os.path.join(self.tmp, 'Binh-cai-lai'), kenh=b78.mat_mang)
        self.assertFalse(moi.trang_thai()['video']['xong'])
        self.tick()
        moi.dong_bo()
        self.assertTrue(moi.trang_thai()['video']['xong'])


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
class VideoBatBuocTrenTrang(_NenB81):
    """Trang thật của bàn Binh chưa xem video: màn xem-video nằm trên màn Kỹ năng, màn dưới khoá (bấm chuột thật không đổi thẻ), xem tiếp từ chỗ đã
    lưu, không tua tới được, đoạn chưa xem không bấm được; xem hết thì mở khoá và ghi đã xem; xem lại thì tua thoải mái."""

    def test_khoa_den_khi_xem_het(self):
        import giao_dien
        import test_giao_dien as gd
        if not gd.TRINH_DUYET:
            self.skipTest('không có Chrome, Chromium hay Edge trên máy này')
        url = ban_viec_thu(self, 'du-man')
        web = os.path.join(os.environ['TRAM_WEB'], 'vendor', VideoKyNang.TEN)       # thư mục trang thử chỉ chép vài tệp vendor
        if not os.path.exists(web):
            shutil.copyfile(os.path.join(GOC, 'van-phong', 'vendor', VideoKyNang.TEN), web)
        giao_dien.S['luat_ky_nang'] = self.binh
        self.binh.video(20)
        td = TrinhDuyet('thuong', '1366x768')
        self.addCleanup(td.dong)
        td.den(url + '#/man/ky-nang')
        T = td.tinh

        def cho(js, bao, giay=20):
            het = time.time() + giay
            while not T(js):
                self.assertLess(time.time(), het, bao)
                time.sleep(0.1)
        cho("!!document.querySelector('.m-kn-bat video')", 'video bắt buộc chưa hiện trên màn Kỹ năng')
        self.assertTrue(T("document.querySelector('.m-kn').inert"))
        chon = "(document.querySelector('.m-kn-the [aria-selected=true]')||{}).id"
        truoc = T(chon)
        r = json.loads(T("JSON.stringify(document.getElementById('kn-t-kho').getBoundingClientRect())"))
        for k in ('mousePressed', 'mouseReleased'):
            td.gui('Input.dispatchMouseEvent', type=k, x=r['x'] + r['width'] / 2, y=r['y'] + r['height'] / 2, button='left', clickCount=1)
        time.sleep(0.5)
        self.assertEqual(T(chon), truoc, 'màn Kỹ năng chưa xem video mà vẫn bấm được')
        V = "document.querySelector('.m-kn-bat video')"
        cho(V + ".readyState>=1||!document.querySelector('.m-kn-bat')", 'video chưa nạp')
        if T("!!document.querySelector('.m-kn-bat')"):
            self.assertEqual(round(T(V + '.currentTime')), 20)                         # xem tiếp từ chỗ đã lưu
            ch = json.loads(T("JSON.stringify([].map.call(document.querySelectorAll('.m-kn-bat [data-lam=v-nhay]'),function(b){return [+b.dataset.t,b.disabled]}))"))
            self.assertGreater(len(ch), 2)
            self.assertEqual([d for _, d in ch], [g > 21 for g, _ in ch])                 # đoạn chưa xem không bấm được
            T(V + '.currentTime=50')
            cho(V + '.currentTime<22&&!' + V + '.seeking', 'tua tới lần đầu chưa bị chặn')
            T(V + ".dispatchEvent(new Event('ended'))")
        cho("!document.querySelector('.m-kn-bat')&&!document.querySelector('.m-kn').inert", 'xem hết mà màn chưa mở khoá')
        if T("!!document.querySelector('.m-kn-the')"):
            self.assertTrue(self.binh.trang_thai()['video']['xong'])
        T("location.hash='#/man/xem-video/ky-nang'")
        cho("!!document.querySelector('.m-video video')&&document.querySelector('.m-video video').readyState>=1", 'màn xem lại chưa mở')
        self.assertFalse(T("[].some.call(document.querySelectorAll('[data-lam=v-nhay]'),function(b){return b.disabled})"))
        T("document.querySelector('.m-video video').currentTime=50")
        cho("!document.querySelector('.m-video video').seeking", 'chưa tua xong')
        self.assertGreater(T("document.querySelector('.m-video video').currentTime"), 45)    # xem lại thì tua thoải mái


if __name__ == '__main__':
    unittest.main()
