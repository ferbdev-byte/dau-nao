# -*- coding: utf-8 -*-
"""B64: chuyến đi cầm tay lần đầu của Bàn Việc, mỗi máy một lần (thay hộp hướng dẫn ba bước có nút Bỏ qua).

CamTayMay không cần trình duyệt: Bàn Việc nhớ bước theo máy (tệp cạnh BanViec.exe), cổng /api/cam-tay chỉ nhận một số và chỉ tiến, máy chủ lọc
khoá cam_tay của may-nay.json và huong_dan của can-giup.json (dữ liệu từ máy nhân viên), dòng Cần để ý nêu bước đang kẹt, trang không còn hộp cũ.
CamTayTrinhDuyet mở trang thật một lần, đi đủ tám bước như một người mới: chưa tự tay làm thì không sang bước sau, tạm dừng rồi mở lại đi tiếp
đúng bước, bàn thường và bàn có quyền duyệt khác nhau ở bước 7, xong thì máy nhớ và không hiện lại, xem lại được ở nút Thêm.
Trạng thái máy chưa chuẩn bị (Drive, trợ lý, bỏ thử file) chèn ngay trong trình duyệt như test_ban_viec_moi. Không có trình duyệt thì bỏ qua."""
from unittest import mock

from khung import *  # noqa: F401,F403
import test_giao_dien as gd
import test_b24_api as b24

SRC = os.path.join(HERE, 'src', 'ban-viec')
MAU = os.path.join(GOC, 'tests', 'mau-hop-thu', '_hop-thu')


class CamTayMay(unittest.TestCase):

    def test_loc_va_tien(self):
        loc = giao_dien.cam_tay_loc
        self.assertEqual(loc({'buoc': 3, 'xong': 99}), {'buoc': 3, 'xong': 0})              # chưa đủ bước thì chưa có lúc xong
        self.assertEqual(loc({'v': 1, 'buoc': 8, 'xong': 1700000000.5}), {'buoc': 8, 'xong': 1700000000})
        for hong in (None, [], {}, {'buoc': '3'}, {'buoc': True}, {'buoc': -1}, {'buoc': 9}, {'buoc': 2.0}):
            self.assertIsNone(loc(hong), hong)
        cu = dict(giao_dien.S)
        self.addCleanup(lambda: (giao_dien.S.clear(), giao_dien.S.update(cu)))
        da_ghi, duoc = [], [True]
        giao_dien.S.update(cam_tay={'buoc': 2, 'xong': 0}, ghi_cam_tay=lambda d: (da_ghi.append(dict(d)), duoc[0])[1])
        tien = giao_dien.cam_tay_tien
        for hong in (None, '3', True, 2.0, -1, 9, [3], {'buoc': 3}):
            self.assertIn('loi', tien(hong), hong)
        self.assertEqual(tien(1), {'ok': True, 'buoc': 2})                                      # chỉ tiến, không lùi
        self.assertEqual(da_ghi, [])
        duoc[0] = False
        self.assertIn('loi', tien(4))                                                           # không ghi được vào máy: báo lỗi, không nhớ giả
        self.assertEqual(giao_dien.S['cam_tay'], {'buoc': 2, 'xong': 0})
        duoc[0] = True
        self.assertEqual(tien(4), {'ok': True, 'buoc': 4})
        truoc = int(time.time())
        self.assertEqual(tien(8), {'ok': True, 'buoc': 8})
        self.assertGreaterEqual(giao_dien.S['cam_tay']['xong'], truoc)                          # đủ tám bước: ghi lúc xong
        self.assertEqual(da_ghi[-1], giao_dien.S['cam_tay'])
        xong = dict(giao_dien.S['cam_tay'])
        self.assertEqual(tien(8), {'ok': True, 'buoc': 8})                                      # gửi lại không đổi lúc xong
        self.assertEqual(giao_dien.S['cam_tay'], xong)
        giao_dien.S['cam_tay'] = None                                                           # máy không nhớ được: không nhận
        self.assertIn('loi', tien(1))

    def test_nho_theo_may_canh_file_cai(self):
        import khoi_dong as kd
        goc = tempfile.mkdtemp(prefix='b64-')
        self.addCleanup(shutil.rmtree, goc, True)
        self.assertEqual(os.path.dirname(kd.CAM_TAY), os.path.dirname(kd.DA_XEM))               # cùng chỗ với ban-da-xem.json: theo máy, không theo trình duyệt
        with mock.patch.object(kd, 'CAM_TAY', os.path.join(goc, 'cam-tay.json')):
            self.assertEqual(kd.doc_cam_tay(), {'buoc': 0, 'xong': 0})                          # chưa có tệp: máy chưa đi bước nào, lần mở đầu sẽ hiện
            self.assertTrue(kd.ghi_cam_tay({'buoc': 5, 'xong': 0}))
            self.assertEqual(kd.doc_cam_tay(), {'buoc': 5, 'xong': 0})                          # tạm dừng: lần mở sau đi tiếp từ đây
            self.assertTrue(kd.ghi_cam_tay({'buoc': 8, 'xong': 1700000000}))
            self.assertEqual(kd.doc_cam_tay(), {'buoc': 8, 'xong': 1700000000})
            for hong in ('{hong', '[1]', json.dumps({'buoc': 99}), ''):
                viet(kd.CAM_TAY, hong)
                self.assertEqual(kd.doc_cam_tay(), {'buoc': 0, 'xong': 0})
        with mock.patch.object(kd, 'CAM_TAY', os.path.join(goc, 'khong-co', 'cam-tay.json')):
            self.assertFalse(kd.ghi_cam_tay({'buoc': 1, 'xong': 0}))

    def test_cong_cam_tay_va_trang_thai(self):
        url = ban_viec_thu(self, 'da-len-drive', trang=False)
        self.assertIsNone(b24.goi(url, 'GET', '/api/state')[1]['tram']['cam_tay'])             # máy không kể: trang không mở chuyến đi
        self.assertIn('loi', b24.goi(url, 'POST', '/api/cam-tay', {'buoc': 1})[1])
        giao_dien.S.update(cam_tay={'buoc': 0, 'xong': 0}, ghi_cam_tay=lambda d: True)
        self.assertEqual(b24.goi(url, 'POST', '/api/cam-tay', {'buoc': 3, 'xong': 5, 'ten': '../x'})[1], {'ok': True, 'buoc': 3})    # trường khác bỏ qua
        self.assertIn('loi', b24.goi(url, 'POST', '/api/cam-tay', {'buoc': '8'})[1])
        self.assertEqual(b24.goi(url, 'GET', '/api/state')[1]['tram']['cam_tay'], {'buoc': 3, 'xong': 0})
        self.assertEqual(b24.goi(url, 'POST', '/api/cam-tay', {'buoc': 3}, dau={'Content-Type': 'application/json'})[0], 403)     # như mọi lệnh: phải từ trang
        self.assertIn('/api/cam-tay', giao_dien.MIEN_CHAN)                                      # ba bước đầu diễn ra ở màn Chuẩn bị máy

    def test_goi_dieu_hanh_ke_buoc_dang_ket(self):
        nha = tempfile.mkdtemp(prefix='b64-')
        self.addCleanup(shutil.rmtree, nha, True)
        hop = os.path.join(nha, 'Nhan-vien', 'NhanvienD', hop_thu.TEN)
        os.makedirs(hop)
        cu = dict(giao_dien.S)
        self.addCleanup(lambda: (giao_dien.S.clear(), giao_dien.S.update(cu)))
        giao_dien.S.update(thu_muc=os.path.dirname(hop), lo_drive=None, cam_tay={'buoc': 4, 'xong': 0})
        self.assertEqual(giao_dien.goi_dieu_hanh(mock.Mock()), {'ok': True})
        self.assertEqual(hop_thu.can_giup(hop, time.time())['huong_dan'], 5)                    # đã xong 4 bước: đang kẹt ở bước 5
        with mock.patch.object(mc.ban, 'KHO', nha):
            w = mc.ban.cg_can_de_y(time.time())
        self.assertEqual(len(w), 1)
        self.assertIn('hướng dẫn cầm tay lần đầu (bước 5/8)', w[0]['text'])
        for hong in (0, 9, '5', True, 5.0, None):
            viet(os.path.join(hop, 'can-giup.json'), json.dumps({'luc': time.time(), 'thieu': [], 'huong_dan': hong}))
            self.assertEqual(hop_thu.can_giup(hop, time.time())['huong_dan'], 0, hong)
        giao_dien.S['cam_tay'] = {'buoc': 8, 'xong': 1700000000}                                # đi xong rồi thì lời gọi không kể bước
        giao_dien.goi_dieu_hanh(mock.Mock())
        self.assertEqual(hop_thu.can_giup(hop, time.time())['huong_dan'], 0)

    def test_may_chu_loc_khoa_cam_tay(self):
        with open(os.path.join(MAU, 'may-nay-cam-tay.json'), encoding='utf-8') as f:
            mau = json.load(f)
        with open(os.path.join(MAU, 'may-nay.json'), encoding='utf-8') as f:
            cu = json.load(f)
        self.assertEqual(dict(mau, cam_tay=None), dict(cu, cam_tay=None))                       # giao thức chỉ thêm: mẫu mới là mẫu cũ thêm một khoá
        loc = hop_thu.loc_cam_tay
        self.assertEqual(loc(mau), {'buoc': 4, 'xong': 0})
        self.assertIsNone(loc(cu))                                                              # bản Bàn Việc cũ không kể
        self.assertEqual(loc({'cam_tay': {'buoc': 8, 'xong': 1700000000, 'ten': 'Nguyễn Văn A', 'duong': 'C:\\x'}}), {'buoc': 8, 'xong': 1700000000})
        self.assertEqual(loc({'cam_tay': {'buoc': 3, 'xong': 1700000000}}), {'buoc': 3, 'xong': 0})
        for hong in (None, [], {'cam_tay': None}, {'cam_tay': [8]}, {'cam_tay': {'buoc': '8'}}, {'cam_tay': {'buoc': True}}, {'cam_tay': {'buoc': 9}},
                     {'cam_tay': {'buoc': -1}}, {'cam_tay': {'buoc': 8.0}}):
            self.assertIsNone(loc(hong), hong)
        self.assertEqual(loc({'cam_tay': {'buoc': 8, 'xong': '<b>'}})['xong'], 0)
        self.assertEqual(loc({'cam_tay': {'buoc': 8, 'xong': 10 ** 12}})['xong'], 0)
        kho = tempfile.mkdtemp(prefix='b64-')
        self.addCleanup(shutil.rmtree, kho, True)
        hop = os.path.join(kho, 'Nhan-vien', 'NhanvienD', hop_thu.TEN)
        os.makedirs(hop)
        shutil.copyfile(os.path.join(MAU, 'may-nay-cam-tay.json'), os.path.join(hop, 'may-nay.json'))
        d = hop_thu.doc(kho, 'NhanvienD', time.time())
        self.assertEqual(d['cam_tay'], {'buoc': 4, 'xong': 0})                                  # lên /api/state của từng bàn (quet.py chép nguyên kết quả doc)
        self.assertNotIn('cam_tay', d['may_nay'])

    def test_trang_khong_con_hop_ba_buoc(self):
        with open(os.path.join(HERE, 'ban-viec.html'), encoding='utf-8') as f:
            h = f.read()
        for x in ('Bỏ qua', 'bv-hop bv-hd', 'Bước 1 trong 3', 'HM.huongDan'):
            self.assertNotIn(x, h, x)
        with open(os.path.join(SRC, 'man', 'cam-tay.js'), encoding='utf-8') as f:
            js = f.read()
        self.assertIn('const SO=%d,' % giao_dien.CAM_TAY_BUOC, js)                              # trang, Bàn Việc và máy chủ cùng một số bước
        self.assertEqual(giao_dien.CAM_TAY_BUOC, hop_thu.CAM_TAY_BUOC)
        self.assertEqual(len(re.findall(r'^\s+\{ten:', js, re.M)), giao_dien.CAM_TAY_BUOC)
        # chủ dặn (09/12): lời thường, mỗi câu không quá chừng 20 chữ, chỉ rõ nút nào; không tên kỹ thuật (tên file chèn vào câu không tính)
        cau = [c for c in re.findall(r"'([^']*)'", js[js.index('const B=['):]) if ' ' in c and re.search(r'[à-ỹ]', c) and not c.startswith('<')]
        self.assertGreater(len(cau), 20)
        for c in cau:
            for k in re.split(r'(?<=[.:;]) ', c):
                self.assertLessEqual(len(k.split()), 20, k)
            for x in ('Host', 'máy chủ', 'Syncthing', 'Claude', 'click', 'upload', 'login', 'cam-tay', 'JSON', 'API'):
                self.assertNotIn(x, c, c)
        for x in ('localStorage', 'sessionStorage', 'HM.nho'):                                   # nhớ theo máy, không nhớ trong trình duyệt
            self.assertNotIn(x, js, x)
        with open(os.path.join(SRC, 'man', 'cam-tay.css'), encoding='utf-8') as f:
            css = f.read()
        self.assertRegex(css, r'\.ct-roi\{[^}]*pointer-events:none')                             # vùng rọi sáng không chặn bấm
        with open(os.path.join(HERE, 'host-moi.html'), encoding='utf-8') as f:
            self.assertIn('Hướng dẫn lần đầu: đang ở bước ', f.read())                          # app Host kể từng bàn đang ở bước mấy


XONG_DRIVE = {'tt': 'san-sang', 'buoc': 'san-sang', 'dang_chay': False, 'thu_lai': False, 'nut': None, 'nut_phu': None,
              'dong': [{'ten': 'Sẵn sàng', 'tt': 'xong', 'cau': 'Sẵn sàng làm việc.'}]}
CHUA_DRIVE = {'tt': 'chua', 'buoc': 2, 'dang_chay': False, 'thu_lai': True, 'nut': {'lenh': 'mo-google-drive', 'nhan': 'Mở Google Drive để đăng nhập'}, 'nut_phu': None,
              'dong': [{'ten': 'Đăng nhập', 'tt': 'cho', 'cau': 'Chưa đăng nhập Google Drive bằng email công ty cấp.'}]}
XONG_TL = {'buoc': 'san-sang', 'cau': 'Trợ lý đã sẵn sàng.', 'nhac': '', 'loi': '', 'nut': []}
CHUA_TL = {'buoc': 'chua-dang-nhap', 'cau': 'Trợ lý đã cài nhưng chưa đăng nhập.', 'nhac': '', 'loi': '', 'nut': ['dang-nhap']}
CHUA_THU = {'xong': False, 'cau': 'Bỏ một file thật của bạn vào Drive.', 'nut': {'lenh': 'tep-thu', 'nhan': 'Bỏ tệp thử'}, 'chang': ''}
LEN_DRIVE = {'xong': False, 'cau': 'Đã lên Drive. Đang chờ công ty nhận.', 'nut': None, 'chang': 'drive'}
XONG_THU = {'xong': True, 'cau': 'Công ty đã nhận file bạn bỏ vào Drive.', 'nut': None, 'chang': 'nhan'}
MAY_MOI = {'lo_drive': CHUA_DRIVE, 'claude': CHUA_TL, 'thu_bo': CHUA_THU}
# chèn trường vào tram của /api/state từ lúc trang vừa mở (giữ qua lần tải lại bằng sessionStorage của trình duyệt thử)
CHEN = ("(function(){var K='b64-them',doc=function(){try{return JSON.parse(sessionStorage.getItem(K)||'null')}catch(e){return null}};"
        "window.__them=doc()||%s;window.__dat=function(v){sessionStorage.setItem(K,JSON.stringify(v));window.__them=v};"
        "var F=window.fetch;window.fetch=function(u){return F.apply(this,arguments).then(function(r){if(String(u).indexOf('/api/state')<0||!r.ok)return r;"
        "return r.json().then(function(j){if(j.tram&&!(j.tram.khoa&&j.tram.khoa.can))Object.assign(j.tram,window.__them);"
        "return new Response(JSON.stringify(j),{status:200,headers:{'Content-Type':'application/json'}})})})}})()")
SO = "document.getElementById('ct-so').textContent"
CAU = "document.getElementById('ct-cau').textContent"
HIEN = "(!!document.getElementById('ct')&&!document.getElementById('ct').hidden)"
# vùng rọi sáng ôm đúng phần tử, và bấm vào giữa vùng đó là bấm trúng phần tử (không bị lớp mờ chặn)
ROI = ("(function(q){var e=document.querySelector(q),o=document.getElementById('ct-roi');if(!e||o.hidden)return false;var r=e.getBoundingClientRect(),"
       "s=o.style,l=parseFloat(s.left),t=parseFloat(s.top),p=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);"
       "return Math.abs(l+6-r.left)<2&&Math.abs(t+6-r.top)<2&&Math.abs(parseFloat(s.width)-12-r.width)<2&&!!p&&(e===p||e.contains(p))})")


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class CamTayTrinhDuyet(unittest.TestCase):

    def cho(self, js, han=10):
        het = time.time() + han
        while not self.td.tinh('!!(' + js + ')'):
            if time.time() > het:
                self.fail('chờ quá %d giây: %s | đang: %s' % (han, js, self.td.tinh(
                    "JSON.stringify({so:(document.getElementById('ct-so')||{}).textContent,cau:(document.getElementById('ct-cau')||{}).textContent,"
                    "an:(document.getElementById('ct')||{}).hidden,hash:location.hash,loi:HM.loi})")))
            time.sleep(0.05)

    def dat(self, them):
        self.td.tinh('window.__dat(%s);HM.api.hoiNgay().then(function(){return 1})' % json.dumps(them, ensure_ascii=False))

    def buoc(self, n):
        """Thanh đang chỉ bước n và đã qua lúc báo ✓ của bước trước."""
        self.cho(HIEN + "&&%s==='Bước %d/8'&&!document.getElementById('ct-thanh').classList.contains('vua')" % (SO, n), 15)

    def van_o(self, n, giay=1.0):
        """Chưa tự tay làm thì không sang bước sau: chờ một lúc vẫn ở bước n, máy chưa nhớ bước này."""
        time.sleep(giay)
        self.assertEqual(self.td.tinh(SO), 'Bước %d/8' % n)
        self.assertLess(giao_dien.S['cam_tay']['buoc'], n)

    def nho(self, n):
        """Bàn Việc trên máy đã nhớ tới bước n (trang gửi cổng cam-tay sau mỗi bước)."""
        het = time.time() + 8
        while giao_dien.S['cam_tay']['buoc'] < n and time.time() < het:
            time.sleep(0.05)
        self.assertEqual(giao_dien.S['cam_tay']['buoc'], n)

    def test_di_du_tam_buoc(self):
        url = ban_viec_thu(self, 'da-len-drive')
        da_ghi = []
        giao_dien.S.update(cam_tay={'buoc': 0, 'xong': 0}, ghi_cam_tay=lambda d: (da_ghi.append(dict(d)), True)[1])
        td = self.td = TrinhDuyet('thuong', '1366x768')
        self.addCleanup(td.dong)
        td.gui('Page.addScriptToEvaluateOnNewDocument', source=CHEN % json.dumps(MAY_MOI, ensure_ascii=False))
        td.den(url)
        T = td.tinh

        # --- bước 1: máy chưa có Drive. Thanh "Bước 1/8" luôn thấy, rọi đúng nút của thẻ Drive, không có nút Bỏ qua, không còn hộp ba bước ---
        self.buoc(1)
        self.assertFalse(T("!!document.querySelector('dialog.bv-hd')"))
        self.assertNotIn('Bỏ qua', T("document.getElementById('bv').innerText"))
        self.assertEqual(T("document.getElementById('ct-dung').textContent"), 'Tạm dừng, làm sau')
        self.assertTrue(T("document.getElementById('ct-goi').hidden"))                          # chưa kẹt 5 phút: chưa mời gọi người điều hành
        self.assertEqual(T("document.querySelectorAll('#ct-cham li').length+':'+document.querySelectorAll('#ct-cham li.nay').length"), '8:1')
        self.cho(ROI + "('#cd-the0 .hm-nut-chinh')")
        self.van_o(1)
        self.dat(dict(MAY_MOI, lo_drive=XONG_DRIVE))
        self.cho("document.getElementById('ct-thanh').classList.contains('vua')&&/^✓ Xong bước 1/.test(%s)" % CAU)
        self.assertEqual(T("document.querySelectorAll('#ct-no i').length"), 12)                 # dấu ✓ và một loạt hạt
        self.buoc(2)
        self.nho(1)

        # --- tạm dừng ở bước 2: thanh ẩn; mở lại Bàn Việc thì đi tiếp đúng bước 2, không về bước 1 ---
        T("document.getElementById('ct-dung').click()")
        self.cho("document.getElementById('ct').hidden")
        self.assertIn('Đã tạm dừng ở bước 2/8', T("document.body.innerText"))
        td.tai_lai()
        self.buoc(2)
        self.cho(ROI + "('#cd-the1 .hm-nut-chinh')")
        self.van_o(2, 0.6)
        self.dat(dict(MAY_MOI, lo_drive=XONG_DRIVE, claude=XONG_TL))

        # --- bước 3: bỏ một file thật. Nút Chọn file được rọi; file lên Drive thì câu đổi, công ty nhận mới xong ---
        self.buoc(3)
        self.cho(ROI + "('#cd-the2 [data-lam=\"chon-thu\"]')")
        self.assertEqual(T("document.querySelector('#cd-the2 [data-lam=\"chon-thu\"]').textContent"), 'Chọn file')
        self.dat(dict(lo_drive=XONG_DRIVE, claude=XONG_TL, thu_bo=LEN_DRIVE))
        self.cho("/File đã lên Drive/.test(%s)" % CAU)
        self.van_o(3, 0.6)
        vua_bo = [{'ma': 'u1', 'ten': 'Phieu-can-0457.pdf', 'tt': 'xong', 'chang': 'nhan', 'luc': time.time(), 'cau': 'Công ty đã nhận.'}]
        ho_so = {'le': [{'ma': 'f1', 'ten': 'HD_ThepTuanPhat_2026-11-05.docx', 'o': 'xong', 'tu': time.time() - 86400},
                        {'ma': 'f2', 'ten': 'Phieu-can-0457.pdf', 'o': 'lam', 'tu': time.time()}]}
        xong3 = dict(lo_drive=XONG_DRIVE, claude=XONG_TL, thu_bo=XONG_THU, up_drive=vua_bo, ho_so=ho_so)
        self.dat(xong3)

        # --- bước 4: tìm đúng file vừa bỏ. Tìm ra file khác thì chưa tính ---
        self.buoc(4)
        self.cho(ROI + "('#hm-chinh form[data-f=\"tim\"] .m-chinh-fh')")
        self.assertIn('Phieu-can-0457.pdf', T(CAU))
        T("var o=document.getElementById('c-tim-o');o.value='tuan phat';o.form.requestSubmit()")
        self.cho("!document.getElementById('c-tra').hidden")
        self.van_o(4)
        T("var o=document.getElementById('c-tim-o');o.value='phieu can 0457';o.form.requestSubmit()")

        # --- bước 5: hỏi trợ lý một câu và nhận trả lời ---
        self.buoc(5)
        self.cho(ROI + "('#bv-hoi')")
        self.van_o(5, 0.6)
        # kẹt một bước quá 5 phút: thanh có nút Gọi người điều hành; lời gọi kể đúng bước đang kẹt
        T("window.__D=Date.now;Date.now=function(){return window.__D()+360000}")
        self.cho("!document.getElementById('ct-goi').hidden")
        T("document.getElementById('ct-goi').click()")
        hop = os.path.join(giao_dien.S['thu_muc'], hop_thu.TEN)
        het = time.time() + 8
        while not os.path.exists(os.path.join(hop, 'can-giup.json')) and time.time() < het:
            time.sleep(0.05)
        self.assertEqual(hop_thu.can_giup(hop, time.time())['huong_dan'], 5)
        T("Date.now=window.__D")
        T("document.getElementById('bv-hoi-o').click()")
        self.cho("!document.getElementById('bv-goi').hidden")
        T("document.querySelector('#bv-goi button[data-lam=goi]').click()")

        # --- bước 6: mở Việc của tôi ---
        self.buoc(6)
        self.cho(ROI + "('#hm-chinh a[href=\"#/man/viec\"]')")
        T("document.querySelector('#hm-chinh a[href=\"#/man/viec\"]').click()")

        # --- bước 7: đang ở màn Việc thì chỉ nút Về trang chính. Bàn thường: phải gửi sếp duyệt một file; bàn có quyền duyệt: mở màn Duyệt ---
        self.buoc(7)
        self.cho("/^Bấm nút Về trang chính/.test(%s)" % CAU)
        self.cho(ROI + "('#hm-man [data-hm-ve]')")
        self.dat(dict(xong3, duyet=None))
        T("document.querySelector('#hm-man [data-hm-ve]').click()")
        self.cho("document.getElementById('hm-man').hidden&&document.getElementById('ct-ten').textContent==='Gửi sếp duyệt'")
        self.van_o(7, 0.6)
        self.dat(dict(xong3))                                                                    # bàn có quyền duyệt (bàn mẫu NhanvienD)
        self.cho("document.getElementById('ct-ten').textContent==='Màn Duyệt'")
        self.cho(ROI + "('#hm-chinh a[href=\"#/man/duyet\"]')")
        self.nho(6)
        T("document.querySelector('#hm-chinh a[href=\"#/man/duyet\"]').click()")

        # --- bước 8: mở Hướng dẫn rồi nút Thêm. Xong: "Bạn đã sẵn sàng", máy nhớ lúc xong ---
        self.buoc(8)
        self.cho(ROI + "('#bv-hd')")
        T("document.getElementById('bv-hd').click()")
        self.cho("/nút Thêm/.test(%s)" % CAU)
        self.van_o(8, 0.6)
        T("document.getElementById('bv-them').click()")
        self.cho("document.querySelector('dialog.ct-ket[open]')")
        self.assertIn('Bạn đã sẵn sàng', T("document.querySelector('dialog.ct-ket').textContent"))
        self.assertTrue(T("document.getElementById('ct').hidden"))
        self.nho(8)
        self.assertGreater(giao_dien.S['cam_tay']['xong'], 0)
        self.assertEqual([d['buoc'] for d in da_ghi], sorted(set(d['buoc'] for d in da_ghi)))    # ghi về máy chỉ tiến
        T("document.querySelector('dialog.ct-ket button').click()")

        # --- máy đã đi xong: mở lại không hiện nữa; xem lại được ở nút Thêm, không ghi gì về máy ---
        td.tai_lai()
        self.cho("document.querySelector('#bd-sao .bd-nut')")
        time.sleep(1.2)
        self.assertFalse(T(HIEN + "||!!document.querySelector('dialog.ct-ket')"))
        so_ghi = len(da_ghi)
        T("document.getElementById('bv-them').click()")
        self.assertEqual(T("document.querySelector('#bv-them-bang [data-lam=\"cam-tay\"]').textContent"), 'Xem lại hướng dẫn')
        T("document.querySelector('#bv-them-bang [data-lam=\"cam-tay\"]').click()")
        self.cho(HIEN + "&&/máy này đã làm xong từ trước/.test(%s)" % CAU)                           # bước máy đã đạt sẵn: tự đánh dấu, lướt qua có báo
        self.buoc(4)
        self.assertEqual(T("document.getElementById('ct-dung').textContent"), 'Thoát hướng dẫn')
        T("document.getElementById('ct-dung').click()")
        self.cho("document.getElementById('ct').hidden")
        self.assertEqual(len(da_ghi), so_ghi)
        self.assertEqual(T("JSON.stringify(HM.loi)"), '[]')


if __name__ == '__main__':
    unittest.main()
