# -*- coding: utf-8 -*-
"""Trang Bàn Việc mới (B45, van-phong/src/ban-viec): viết cho người ít dùng máy tính, vẽ bằng đúng bộ vẽ bản đồ của app Host.

BanViecMoiMa không cần trình duyệt: giao diện cũ đã gỡ hết, chỉ api.js gọi Bàn Việc trên máy, cổng màn nào gọi cũng nằm trong danh sách, bộ
chuyển động là một bản dùng chung với app Host, màn Chuẩn bị máy chặn đúng lúc, bộ đọc thư mục kỹ năng bỏ tệp lạ, tìm không dấu.
BanViecMoiTrinhDuyet mở trang thật một lần (bàn mẫu tạm của khung.ban_viec_thu) và đi như một người ít dùng máy tính: hướng dẫn ba bước lần
đầu, năm việc hay làm mỗi việc không quá hai lần bấm, nút Thêm đủ mục, mọi màn chữ từ 16 px và chỗ bấm từ 44 px, tắt hiệu ứng, mất kết nối,
màn Kỹ năng và màn Chuẩn bị máy (trạng thái chèn thêm ngay trong trình duyệt vì bàn mẫu chưa kể hai phần đó). Không có trình duyệt thì bỏ qua."""
import base64
import re
import subprocess

from khung import *  # noqa: F401,F403
import test_giao_dien as gd

SRC = os.path.join(HERE, 'src', 'ban-viec')
CU = ('canh.js', 'hop.js', 'kieu.css', 'than.html', 'man/hom-nay.js', 'man/gui.js', 'man/ho-so.js', 'man/van-phong.js', 'man/ban-do.js', 'man/de-file.js',
      'man/kho.js', 'man/tim.js', 'man/tro-ly.js', 'man/claude.js', 'man/chuan-bi.js', 'man/nguoi-dung.js', 'man/viec-giao.js', 'man/_man-con.js')
# chữ không được có trên trang của người ít dùng máy tính: chỗ gửi file lên, phím tắt, tên kỹ thuật, tên model, đường dẫn ổ đĩa
KY_THUAT = ('Syncthing', 'Claude', 'máy chủ', 'Máy chủ')      # B61, B66: tên công cụ chỉ ở dòng Kỹ thuật (thu gọn sẵn) và bảng từ ngữ; "máy chủ công ty" chỉ ở mục bảo mật và từ ngữ
CAM = ('Gửi giấy tờ lên', 'Chờ gửi', 'Thả file vào đây', 'Ctrl', 'Syncthing', 'Claude', 'Opus', 'Sonnet', 'C:\\', 'máy chủ', 'Máy chủ', 'đồng bộ')
CAM_HD = tuple(x for x in CAM if x not in KY_THUAT)      # màn Hướng dẫn: mục bảo mật và từ ngữ có tên công cụ; mục khác vẫn xét đủ CAM riêng
THEM = ['Việc', 'Tài liệu', 'Kỹ năng', 'Máy & bản', 'Hướng dẫn']       # B88: năm khu ai cũng thấy trong nút Thêm, đúng thứ tự
TIEU = ['Máy này', 'Kỹ năng của trợ lý', 'Phiên bản', 'Hướng dẫn']       # tên màn (tiêu đề) khi mở thẳng địa chỉ cũ
# B66: các mục của màn Hướng dẫn xếp theo việc, đúng thứ tự: việc của người duyệt, việc hằng ngày, khi trục trặc, tìm hiểu thêm (hệ thống và bảo mật ở cuối)
HD_MUC = ['duyet', 'sep-gui', 'giao-viec', 'quan-ly', 'bo-file', 'tai-lieu-cua-toi', 'tim', 'xin-tai-lieu', 'gui-duyet', 'viec', 'nhan-viec', 'hoi-tro-ly', 'nhan-tin', 'ky-nang', 'ten-chuan', 'bao-loi', 'mat-mang',
          'hoi-dap', 'la-gi', 'lan-dau', 'bao-mat', 'tu-ngu']
HD_SEP = ['duyet', 'sep-gui']                                 # chỉ bàn người duyệt thấy; 'gui-duyet' thì chỉ bàn nhân viên thấy
HD_QL = ['giao-viec', 'quan-ly']                                         # chỉ bàn có màn Giao việc (B65: giao.ds.cao_nhat) thấy
QUAN_LY = {'ds': {'bat': True, 'ten': 'An', 'cao_nhat': True}}
HD_SAU = ('bao-mat', 'tu-ngu')                                # hai mục giải thích hệ thống: được gọi "máy chủ công ty"


def doc(*p):
    with open(os.path.join(SRC, *p), encoding='utf-8') as f:
        return f.read()


def cac_tep(duoi):
    return [t for t in os.listdir(SRC) if t.endswith(duoi)] + ['man/' + t for t in sorted(os.listdir(os.path.join(SRC, 'man'))) if t.endswith(duoi)]


def node(tc, js, *tham):
    n = shutil.which('node')
    if not n:
        tc.skipTest('không có node')
    r = subprocess.run([n, '-e', js] + list(tham), capture_output=True, timeout=60)
    tc.assertEqual(r.returncode, 0, r.stderr.decode('utf-8', 'replace'))
    return json.loads(r.stdout.decode('utf-8'))


class BanViecMoiMa(unittest.TestCase):

    def test_giao_dien_cu_da_go(self):
        for t in CU:
            self.assertFalse(os.path.exists(os.path.join(SRC, *t.split('/'))), t)
        with open(os.path.join(HERE, 'ban-viec.html'), encoding='utf-8') as f:
            h = f.read()
        self.assertIn('<meta name="ban-viec-giao-dien" content="3">', h)
        self.assertNotRegex(h, r'<script[^>]+src=|<link[^>]+stylesheet')        # một tệp: không thư viện, không cảnh 3D
        for x in ('THREE.', 'OrbitControls', 'id="ben"', 'id="hm-lenh"') + CAM[:3]:
            self.assertNotIn(x, h, x)

    def test_chi_api_goi_ban_viec(self):
        for t in cac_tep('.js'):
            if t != 'api.js':
                for x in ('fetch(', 'XMLHttpRequest', 'sendBeacon', 'WebSocket(', 'EventSource('):
                    self.assertNotIn(x, doc(*t.split('/')), t)

    def test_cong_man_goi_deu_trong_danh_sach(self):
        a = doc('api.js')
        cong = set(re.findall(r"'([a-z/-]+)'", re.search(r'const CONG=\[(.*?)\];', a, re.S).group(1)))
        dc = set(re.findall(r"'([a-z/-]+)'", re.search(r'const DOC=\[(.*?)\];', a, re.S).group(1)))
        self.assertTrue({'mo-drive', 'gop-y', 'ky-nang', 'ky-nang-them'} <= cong)
        for x in ('xin', 'lay-lai', 'lay-chung', 'tra', 'tra-chung', 'thu-muc-chung'):    # B43 đã bỏ đường lấy file về: trang không gọi cổng chết
            self.assertNotIn(x, cong | dc)
        for x in ('gui', 'nhan', 'tai-len', 'tha'):                             # trang không có cổng gửi giấy tờ lên
            self.assertNotIn(x, cong)
        thay = 0
        for t in cac_tep('.js'):
            m = doc(*t.split('/'))
            for c in re.findall(r"(?:api\.lam|HM\.api\.lam)\('([a-z/-]+)'", m) + re.findall(r"HM\.lam\([^,()]+(?:\([^()]*\))?,'([a-z/-]+)'", m):
                self.assertIn(c, cong, t)
                thay += 1
            for c in re.findall(r"api\.doc\('([a-z/-]+)'", m):
                self.assertIn(c, dc, t)
                thay += 1
        self.assertGreater(thay, 15)

    def test_chuyen_dong_mot_ban_dung_chung(self):
        """Trang Bàn Việc không có bộ vẽ riêng: cùng host-moi/chuyen-dong.js với app Host, một vòng requestAnimationFrame, mặc định bật."""
        for t in ('ban-viec.html', 'host-moi.html'):
            with open(os.path.join(HERE, t), encoding='utf-8') as f:
                self.assertEqual(f.read().count('HM.cd={'), 1, t)
        ch = doc('man', '_chung.js')                                                # cảnh dùng chung của trang chính và màn Chuẩn bị máy
        self.assertEqual(ch.count('requestAnimationFrame('), 2)                    # mở vòng và tự gọi lại: chỉ một vòng
        for x in ('HM.cd.tho(', 'HM.cd.veHat(', 'document.hidden', 'HM.cd.bat()'):
            self.assertIn(x, ch, x)
        for t in ('chinh.js', 'cai-dat.js'):
            c = doc('man', t)
            for x in ('requestAnimationFrame(', 'setInterval('):
                self.assertNotIn(x, c, t)
            for x in ('HM.cd.svgNut(', 'HM.cd.gan(', 'HM.cd.ban(', 'HM.bv.canh('):
                self.assertIn(x, c, t)
        for t in cac_tep('.js'):
            self.assertNotIn('prefers-reduced-motion', doc(*t.split('/')), t)      # người điều hành chọn: không tắt theo Windows, tắt bằng nút Thêm
        self.assertIn("data-lam=\"hieu-ung\"", doc('vo.js'))
        self.assertIn('.bv.tinh *', doc('vo.css'))

    def test_may_cham_tu_bot_hat(self):
        """B53: khung hình thấp kéo dài thì cảnh tự hạ mức hạt (D.muc 3 xuống 1) và giữ vậy; máy nhanh thì không đổi; vài lần khựng dài (đổi cửa sổ)
        hay một đoạn chậm ngắn thì không tính."""
        m = doc('man', '_chung.js')
        js = ('let cb=null;const requestAnimationFrame=f=>{cb=f;return 1},cancelAnimationFrame=()=>{},document={hidden:false};'
              'const HM={bv:{},cd:{bat:()=>true,tho(){},veHat(){}}};Object.assign(HM.bv,{'
              + m[m.index('  canh(goc,D,k,nghi)'):m.index('  /* dòng chữ dưới mỗi nút là HTML')].rstrip().rstrip(',') + '});' + r'''
const chay=(buoc,n)=>{const goc={isConnected:true,offsetParent:{},dataset:{},firstElementChild:{classList:{toggle(){}}},querySelector:()=>null},D={muc:3};
  HM.bv.canh(goc,D,{W:1,H:1,CX:0,CY:0}).chay();let t=1000;for(let i=0;i<n;i++){const f=cb;cb=null;t+=typeof buoc==='function'?buoc(i):buoc;f(t)}return[D.muc,goc.dataset.hat||'']};
console.log(JSON.stringify([chay(16,200),chay(70,40),chay(i=>i%10?16:900,200),chay(70,10),chay(i=>i%2?16:70,200)]))''')
        self.assertEqual(node(self, js), [[3, ''], [1, 'giam'], [3, ''], [3, ''], [3, '']])

    def test_khong_viet_cung_ten(self):
        for t in cac_tep('.js') + cac_tep('.css') + ['vo.html']:
            m = doc(*t.split('/'))
            for x in ('Bảo Long', 'Thiên Khu'):
                self.assertNotIn(x, m, t)

    def test_duong_toi_bai_huong_dan_con_dung(self):
        """B75: mọi đường #/man/huong-dan/<mã> trong mã trang (dấu ? trên các thẻ, nút Thêm, màn cài đặt) và trong các bài hướng dẫn đều tới một bài
        có thật, hay một mã cũ màn còn đổi được (xoa, ten-file), hay trang góp ý. Thẻ nào ở trang chính có dấu ? thì bài của nó phải còn."""
        co = set(HD_MUC) | {'xoa', 'ten-file', 'gop-y'}
        thay = {}
        for goc, duoi in ((SRC, ('.js', '.html')), (os.path.join(GOC, 'docs', 'huong-dan-ban-viec'), ('.md',))):
            for thu_muc, _, tep in os.walk(goc):
                for t in tep:
                    if t.endswith(duoi):
                        with open(os.path.join(thu_muc, t), encoding='utf-8') as f:
                            for ma in re.findall(r"#/man/huong-dan/([a-z][a-z-]*)", f.read()):
                                thay.setdefault(ma, t)
        self.assertGreaterEqual(len(thay), 8, thay)                                 # có đọc được các đường thật, không phải kiểm rỗng
        self.assertEqual({m: t for m, t in thay.items() if m not in co}, {})
        chinh = doc('man', 'chinh.js')
        hoi = set(re.findall(r"HOI\('([a-z-]+)'", chinh)) | set(re.findall(r"'([a-z-]+)'", re.search(r"const MUC=\[([^\]]*)\]", chinh).group(1)))
        self.assertTrue(len(hoi) >= 4 and hoi <= co, hoi)                          # dấu ? của các thẻ trang chính (bài ghép từ mã lúc chạy)

    def test_huong_dan_mot_nguon(self):
        """B56: chữ và ảnh của màn Hướng dẫn chỉ nằm ở docs/huong-dan-ban-viec; build.py dựng thành HM.hdMuc trong trang. Mỗi danh sách
        không quá sáu bước, ảnh nào cũng có tệp, không chữ cấm, không tên công ty. B66: mục nào cũng là một việc ("Tôi muốn..."), có nhóm; mục
        của người duyệt đứng đầu; tên công cụ chỉ nằm ở dòng Kỹ thuật (dựng thành khối thu gọn sẵn) hay bảng từ ngữ; câu ngoài lớp đó không quá 20 từ."""
        import importlib.util
        sp = importlib.util.spec_from_file_location('dung_trang', os.path.join(HERE, 'src', 'build.py'))
        b = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(b)
        tep = sorted(t for t in os.listdir(str(b.HD)) if t.endswith('.md'))
        self.assertEqual([t[3:-3] for t in tep], HD_MUC)
        with open(os.path.join(HERE, 'ban-viec.html'), encoding='utf-8') as f:
            trang = f.read()
        hd = json.loads(trang[trang.index('HM.hdMuc=') + 9:].split(';\n', 1)[0])
        self.assertEqual([m['ma'] for m in hd], HD_MUC)
        self.assertEqual([m['ma'] for m in hd if m['vai'] == 'sep'], HD_SEP)        # đứng đầu thư mục nên lên đầu danh sách của người duyệt
        self.assertEqual([m['ma'] for m in hd if m['vai'] == 'nhan-vien'], ['gui-duyet'])
        self.assertEqual([m['ma'] for m in hd if m['vai'] == 'quan-ly'], HD_QL)
        self.assertEqual(set(m['vai'] for m in hd), {'', 'sep', 'nhan-vien', 'quan-ly'})      # vai lạ thì màn không biết ẩn hiện theo ai
        nhom = [m['nhom'] for m in hd]
        self.assertEqual(len(set(nhom)), 4, nhom)
        self.assertEqual(nhom, sorted(nhom, key=nhom.index))                        # mục cùng nhóm nằm liền nhau
        self.assertEqual(nhom[0], 'Dành cho người duyệt và giao việc')
        self.assertEqual([m['nhom'] for m in hd if m['ma'] in HD_SAU], [nhom[-1]] * 2)      # hệ thống và bảo mật nằm ở nhóm cuối
        for m in hd:
            if m['nhom'] in nhom[:4]:                                              # việc của người duyệt và việc hằng ngày: tên mục là điều người dùng muốn làm
                self.assertTrue(m['ten'].startswith('Tôi muốn '), m['ten'])
            self.assertNotIn('<details open', m['html'], m['ma'])                   # lớp Kỹ thuật thu gọn sẵn
            ngoai = re.sub(r'<details class="m-hd-kt">.*?</details>', '', m['html'], flags=re.S)
            for x in KY_THUAT[:2] if m['ma'] != 'tu-ngu' else ():
                self.assertNotIn(x, ngoai, m['ma'])
            self.assertNotIn('Kỹ thuật:', ngoai, m['ma'])
        self.assertGreaterEqual(next(m for m in hd if m['ma'] == 'bao-mat')['html'].count('<details class="m-hd-kt">'), 8)
        anh = set()
        with open(os.path.join(GOC, 'docs', 'HUONG-DAN-NHAN-VIEN.md'), encoding='utf-8') as f:
            nv = f.read()
        for t in tep:
            self.assertIn('(huong-dan-ban-viec/%s)' % t, nv)                    # tài liệu cho nhân viên dẫn tới đúng nguồn này, không chép lại
            with open(os.path.join(str(b.HD), t), encoding='utf-8') as f:
                md = f.read()
            ten, h = b.md_html(md)
            self.assertTrue(ten, t)
            self.assertIn('"ten": %s' % json.dumps(ten, ensure_ascii=False), trang, t)
            self.assertRegex(md, r'(?m)^nhom: .+$', t)
            dong = md.split('\n')
            ngoai = '\n'.join(d for d in dong if not d.startswith(b.KT_MD))        # lớp thường: phần ai cũng đọc
            for x in CAM + ('Bảo Long', 'Thiên Khu', 'hồ sơ', 'Hồ sơ'):
                if x not in KY_THUAT:
                    self.assertNotIn(x, md, t)
                elif t[3:-3] not in HD_SAU:                                     # ngoài hai mục giải thích hệ thống: lớp thường không nói "máy chủ"
                    self.assertNotIn(x, ngoai, t)
            for x in ('Host', 'Syncthing', 'Claude'):
                if t[3:-3] != 'tu-ngu':                                         # bảng từ ngữ là chỗ duy nhất giải nghĩa các tên này ngoài lớp Kỹ thuật
                    self.assertNotIn(x, ngoai, t)
            for d in dong:                                                      # câu ngắn: ngoài lớp Kỹ thuật và bảng, không câu nào quá 20 từ
                if d and not d.startswith((b.KT_MD, '|', '![', 'nhom: ', 'vai: ')):
                    for cau in re.split(r'(?<=[.?!:;]) ', re.sub(r'^(?:- |\d+\. |#+ )|\[([^\]]+)\]\([^)]+\)', r'\1', d).replace('**', '')):
                        self.assertLessEqual(len(cau.split()), 20, '%s: %s' % (t, cau))
            for ds in re.findall(r'<ol class="m-hd-buoc">(.*?)</ol>', h, re.S):
                self.assertLessEqual(ds.count('<li>'), 6, t)
            for a in re.findall(r'!\[[^\]]*\]\(([^)]+)\)', md):
                self.assertTrue(os.path.isfile(os.path.join(str(b.HD), *a.split('/'))), a)
                anh.add(a)
            for x in ('![', '](', '**'):                                        # không sót cú pháp nào chưa đổi thành thẻ
                self.assertNotIn(x, h, t)
        self.assertEqual(anh, set('anh/' + x for x in os.listdir(os.path.join(str(b.HD), 'anh'))))      # không ảnh thừa trong kho
        with open(os.path.join(str(b.HD), '14-hoi-dap.md'), encoding='utf-8') as f:
            self.assertTrue(10 <= len(re.findall(r'^## ', f.read(), re.M)) <= 15)
        # bộ chuyển chữ: bước, chữ đậm, gạch đầu dòng, bảng, nút của màn, liên kết trong trang; chữ lạ là chữ thường, không thành thẻ
        ten, h = b.md_html('# Tên mục\n\nMở đầu <b>.\n\n1. Bấm **A**.\n2. Xong.\n\n## Hỏi?\n\n- một\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n'
                           '[Mở thùng rác](#lam:thung-rac) [Tới mục](#/man/huong-dan/tim) [lạ](https://vi-du.invalid)\n')
        self.assertEqual(ten, 'Tên mục')
        self.assertEqual(h, '<p>Mở đầu &lt;b&gt;.</p><ol class="m-hd-buoc"><li>Bấm <b>A</b>.</li><li>Xong.</li></ol><div class="m-hd-doan"><h3>Hỏi?</h3>'
                            '<ul class="m-tg-ds"><li>một</li></ul><table class="m-hd-bang"><thead><tr><th scope="col">a</th><th scope="col">b</th></tr></thead><tbody>'
                            '<tr><td>1</td><td>2</td></tr></tbody></table><p><button type="button" class="dna-nut" data-lam="thung-rac">Mở thùng rác</button> '
                            '<a class="bv-lien" href="#/man/huong-dan/tim">Tới mục</a> [lạ](https://vi-du.invalid)</p></div>')
        # B66: dòng nhom, vai không ra chữ; dòng Kỹ thuật thành khối thu gọn sẵn, ngay sau một bước hay một gạch đầu dòng thì nằm trong dòng đó
        ten, h = b.md_html('# T\nnhom: N\nvai: sep\n\nÝ thường.\n\nKỹ thuật: tên **công cụ**.\n\n- một\nKỹ thuật: của một.\n\n1. Bấm.\nKỹ thuật: của bước.\n')
        kt = '<details class="m-hd-kt"><summary>Kỹ thuật</summary><p>%s</p></details>'
        self.assertEqual(h, '<p>Ý thường.</p>' + kt % 'tên <b>công cụ</b>.' + '<ul class="m-tg-ds"><li>một' + kt % 'của một.' + '</li></ul>'
                            '<ol class="m-hd-buoc"><li>Bấm.' + kt % 'của bước.' + '</li></ol>')
        m = doc('man', '_chung.js')
        kq = node(self, 'const HM={bv:{}};Object.assign(HM.bv,{' + m[m.index('  kd:s=>'):m.rindex('};')] + '});' + r"""
const tc={loai:[{ma:'HD',ten:'Hợp đồng',vi_du:'HD_A_2026-11-05'}]};
console.log(JSON.stringify([!!HM.bv.tc({ten_chuan:tc}),!!HM.bv.tc({ten_chuan:tc,ten_chuan_hien:true}),HM.bv.tc({ten_chuan:tc,ten_chuan_hien:false}),HM.bv.tc({})]));""")
        self.assertEqual(kq, [True, True, None, None])                          # công tắc ten_chuan_hien tắt thì cả trang coi như không có bảng tên chuẩn

    def test_man_chuan_bi_may_chan_dung_luc(self):
        """Chỉ chặn khi Bàn Việc trên máy có báo và chưa đủ; trợ lý nghỉ, không kiểm được hay máy không hỗ trợ thì không khoá người dùng ở ngoài."""
        m = doc('man', 'cai-dat.js')
        js = m[m.index('const xongDrive'):m.index('HM.bv.cai=')] + r'''
const xong=t=>xongDrive(t.lo_drive)&&xongTL(t.claude),S={tt:'san-sang'},kq={};
kq.chua_bao=xong({});kq.null=xong({lo_drive:null,claude:null});
kq.drive_chua=xong({lo_drive:{tt:'chua'}});kq.drive_dang=xong({lo_drive:{tt:'dang'}});kq.drive_xong=xong({lo_drive:S});
kq.tl={};['san-sang','tro-ly-nghi','chua-kiem-duoc','khong-ho-tro','chua-dang-nhap','tim','tai','cai','loi-cai','dang-dang-nhap','kiem-dang-nhap'].forEach(b=>kq.tl[b]=xong({lo_drive:S,claude:{buoc:b}}));
kq.ca_hai=xong({lo_drive:{tt:'chua-thay'},claude:{buoc:'san-sang'}});
console.log(JSON.stringify(kq));'''
        kq = node(self, js)
        self.assertEqual((kq['chua_bao'], kq['null'], kq['drive_chua'], kq['drive_dang'], kq['drive_xong'], kq['ca_hai']), (True, True, False, False, True, False), kq)
        self.assertEqual(sorted(b for b, v in kq['tl'].items() if v), ['chua-kiem-duoc', 'khong-ho-tro', 'san-sang', 'tro-ly-nghi'], kq)
        self.assertNotRegex(m, r'>\s*Bỏ qua')                                    # không có nút bỏ qua

    def test_doc_thu_muc_ky_nang(self):
        """Màn Kỹ năng chỉ gửi tệp chữ nằm cùng thư mục với SKILL.md: bỏ tệp chạy được, bỏ đường dẫn thoát ra ngoài, không có SKILL.md thì từ chối."""
        b = io.BytesIO()
        with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('bao-gia/SKILL.md', '---\nname: bao-gia\n---\nSoạn báo giá theo mẫu.\n' * 20)
            z.writestr('bao-gia/mau/bang.csv', 'a,b\n1,2\n')
            z.writestr('bao-gia/chay.ps1', 'Remove-Item x')
            z.writestr('bao-gia/../../ngoai.md', 'thoat')
            z.writestr(zipfile.ZipInfo('bao-gia/ghi.txt'), 'để nguyên')         # kiểu nén 0
        m = doc('man', 'ky-nang.js')
        js = 'globalThis.window=globalThis;const HM={bv:{kd:s=>String(s).toLowerCase().replace(/[^a-z0-9]+/g," ").trim()}};' + m[m.index('const DUOI'):m.index('HM.dangKy(')] + r'''
(async()=>{const buf=Buffer.from(process.argv[1],'base64'),ab=buf.buffer.slice(buf.byteOffset,buf.byteOffset+buf.length),T=t=>({size:t.length,text:async()=>t}),kq={};
 const k=await gom([['Bao Gia.zip',{size:buf.length,arrayBuffer:async()=>ab}]]);kq.zip={ten:k.ten,tep:Object.keys(k.tep).sort(),dai:k.tep['SKILL.md'].length,ghi:k.tep['ghi.txt']};
 const k2=await gom([['kn/SKILL.md',T('x')],['kn/a.txt',T('y')],['kn/b.exe',T('z')],['kn/sub/c.csv',T('1')],['kn/to.md',T('x'.repeat(400000))]]);kq.muc={ten:k2.ten,tep:Object.keys(k2.tep).sort()};
 const loi=async ds=>{try{await gom(ds);return''}catch(e){return e.message}};
 kq.thieu=await loi([['kn/a.txt',T('y')]]);kq.hong=await loi([['x.zip',{size:5,arrayBuffer:async()=>new ArrayBuffer(5)}]]);
 kq.dai=await loi([['kn/SKILL.md',T('x'.repeat(200000))],['kn/a.md',T('x'.repeat(200000))]]);
 console.log(JSON.stringify(kq))})()'''
        kq = node(self, js, base64.b64encode(b.getvalue()).decode())
        self.assertEqual(kq['zip'], {'ten': 'bao-gia', 'tep': ['SKILL.md', 'ghi.txt', 'mau/bang.csv'], 'dai': 900, 'ghi': 'để nguyên'})
        self.assertEqual(kq['muc'], {'ten': 'kn', 'tep': ['SKILL.md', 'a.txt', 'sub/c.csv']})
        self.assertIn('SKILL.md', kq['thieu'])
        self.assertIn('zip', kq['hong'])
        self.assertIn('dài quá', kq['dai'])

    def test_tim_khong_dau(self):
        m = doc('man', '_chung.js')
        js = 'const HM={bv:{}};Object.assign(HM.bv,{' + m[m.index('  kd:s=>'):m.rindex('};')] + '});' + r'''
const K=HM.bv.khop;console.log(JSON.stringify([K('hop dong khach a','HD_KhachA_2026-11-20.docx'),K('hợp đồng','Hop-dong-mua-ban-Nguyen-Van-A.docx'),K('bao gia','BG_KhachB_2026-12-01.txt'),
 K('phieu can 0457','PC_0457_2026-12-03.pdf'),K('hop dong','BG_KhachB_2026-12-01.txt'),K('','x.txt')]))'''
        self.assertEqual(node(self, js), [True, True, True, True, False, False])

    def test_loi_bao_khong_lo_duong_dan(self):
        """Lời báo từ Bàn Việc trên máy đi qua HM.loiDoc: đường dẫn ổ đĩa, đường mạng và đường tuyệt đối kiểu /a/b bị cắt; ngày tháng và địa chỉ web giữ nguyên."""
        m = doc('vo.js')
        i = m.index('HM.loiDoc=')
        js = 'const HM={};' + m[i:m.index('\n', i)] + r'''
console.log(JSON.stringify(['Không mở được. Thư mục: C:\\Kho\\Nhan-vien\\NhanvienD\\Tai-lieu-nhan','Không mở được. Thư mục: /tmp/t-1/Nhan-vien/NhanvienD/Tai-lieu-nhan','Lỗi ở \\\\may\\chung\\a.txt rồi',
 'Hẹn lại ngày 3/12/2026 nhé','Xem https://vi.du/huong-dan/a nhé','',null].map(HM.loiDoc)))'''
        self.assertEqual(node(self, js), ['Không mở được.', 'Không mở được.', 'Lỗi ở rồi', 'Hẹn lại ngày 3/12/2026 nhé', 'Xem https://vi.du/huong-dan/a nhé',
                                          'Chưa làm được. Thử lại sau vài giây.', 'Chưa làm được. Thử lại sau vài giây.'])


# chèn thêm trường vào tram của /api/state ngay trong trình duyệt (window.__them), rồi hỏi lại trạng thái
BOC = ("window.__them={};(function(){var F=window.fetch;window.fetch=function(u){return F.apply(this,arguments).then(function(r){"
       "if(String(u).indexOf('/api/state')<0||!r.ok)return r;return r.json().then(function(j){Object.assign(j.tram,window.__them);"
       "return new Response(JSON.stringify(j),{status:200,headers:{'Content-Type':'application/json'}})})})}})()")
# đo màn đang mở: chữ nhỏ hơn 16 px (trừ nhãn IN HOA trang trí) và chỗ bấm thấp hơn 44 px (offsetHeight: không lệch khi bảng còn đang phóng ra)
DO = r"""(function(goc){var hien=function(e){return e.offsetParent&&getComputedStyle(e).visibility!=='hidden'},g=document.querySelector(goc);
return JSON.stringify({chu:g.innerText,nho:[].filter.call(g.querySelectorAll('*'),function(e){return hien(e)&&!e.closest('.dna-nhan,.m-chinh-nhan,svg,[hidden]')&&
  [].some.call(e.childNodes,function(n){return n.nodeType===3&&n.textContent.trim()})&&parseFloat(getComputedStyle(e).fontSize)<16}).map(function(e){return e.tagName+'.'+e.className+':'+e.textContent.trim().slice(0,24)}),
 thap:[].filter.call(g.querySelectorAll('button,a,input:not([type=file]),select,textarea,summary'),function(e){return hien(e)&&!e.closest('[hidden]')&&e.offsetHeight<44}).map(function(e){return e.tagName+'.'+e.className+':'+(e.textContent||e.placeholder||'').trim().slice(0,24)})})})"""
# B50: Bàn Việc trên máy giả lập ngay trong trình duyệt cho cổng /api/up-drive: ghi lại lời gọi vào window.__up, trả window.__upTra
# (mặc định: đã chép, tên thêm "(2)", Drive đang đẩy). Chỉ có trong bài kiểm; trang thật không có chế độ giả lập.
UP_GIA = ("window.__up=[];window.XMLHttpRequest=function(){var x=this,h={};x.upload={};x.open=function(m,u){x.u=m+' '+u};x.setRequestHeader=function(k,v){h[k]=v};"
          "x.send=function(f){window.__up.push([x.u,decodeURIComponent(h['X-Ten']),h['X-Tram'],f.size]);setTimeout(function(){"
          "x.upload.onprogress({lengthComputable:true,loaded:1,total:2});var r=window.__upTra||{ok:true,ten:decodeURIComponent(h['X-Ten']).replace('.',' (2).'),ma:'m'+window.__up.length,tt:'dang'};"
          "x.status=r.http||200;x.responseText=JSON.stringify(r);x.onload()},30)}}")
# B52: bảng tên chuẩn như máy chủ phát, và vài file của bàn (ba file đúng chuẩn, một file tên tự do)
TEN_CHUAN = {'loai': [{'ma': 'HD', 'ten': 'Hợp đồng', 'vi_du': 'HD_ThepTuanPhat_2026-11-05'}, {'ma': 'BG', 'ten': 'Báo giá', 'vi_du': 'BG_KhachB_2026-12-01'},
                      {'ma': 'PC', 'ten': 'Phiếu cân', 'vi_du': 'PC_0457_2026-12-03'}],
             'doi_tac': 'Tên khách hay đối tác viết liền, không dấu. Ví dụ: ThepTuanPhat.', 'ngay': 'Ngày viết năm trước, rồi tháng, rồi ngày. Ví dụ: 2026-11-05.'}
TEP_CHUAN = {'le': [{'ma': 'f1', 'ten': 'HD_ThepTuanPhat_2026-11-05.docx', 'o': 'xong'}, {'ma': 'f2', 'ten': 'HD_<b>HoaPhat_2026-12-01.docx', 'o': 'cho'},
                    {'ma': 'f3', 'ten': 'BG_ThepTuanPhat_2026-10-02.xlsx', 'o': 'lam'}, {'ma': 'f4', 'ten': 'hop dong thep tuan phat cu.docx', 'o': 'lam'}]}
KY_NANG = {'dang': [{'ma': 'soan-bao-gia', 'ten': 'Soạn báo giá', 'mo_ta': 'Lập báo giá theo mẫu.', 'nguon': 'cong-ty', 'bat': True},
                    {'ma': 'doi-chieu', 'ten': 'Đối chiếu phiếu cân', 'mo_ta': '', 'nguon': 'vai', 'bat': True},
                    {'ma': 'nhac-no', 'ten': 'Viết thư nhắc nợ <b>', 'mo_ta': '', 'nguon': 'toi', 'bat': True}],
           'kho': [{'ma': 'ra-hop-dong', 'ten': 'Rà hợp đồng', 'mo_ta': '', 'ly_do': 'bạn hay làm hợp đồng', 'da_cai': False},
                   {'ma': 'soan-bao-gia', 'ten': 'Soạn báo giá', 'mo_ta': '', 'ly_do': '', 'da_cai': True}]}
CAU_BLS = 'Máy này đang đăng nhập Drive bằng nhanviend@gmail.com. Hãy đăng nhập bằng tài khoản bls.nhanviend của công ty.'
DRIVE_SAI = {'tt': 'chua', 'buoc': 2, 'dang_chay': False, 'thu_lai': True, 'nut': {'lenh': 'mo-google-drive', 'nhan': 'Mở Google Drive để đăng nhập'}, 'nut_phu': None,
             'dong': [{'ten': 'Cài Google Drive', 'tt': 'xong', 'cau': 'Google Drive đã cài.'}, {'ten': 'Đăng nhập', 'tt': 'loi', 'cau': CAU_BLS}]}
# B69: bước chờ lối tắt, Drive đúng tài khoản: máy kèm thẻ một lần bấm (lo_drive.trang_thai mot_buoc)
DRIVE_MOT = {'tt': 'dang', 'buoc': 'cho-loi-tat', 'dang_chay': False, 'thu_lai': False, 'ten_ban': 'NhanvienA',
             'nut': {'lenh': 'mo-trang-ban', 'nhan': 'Mở trang thư mục bàn'}, 'nut_phu': None,
             'dong': [{'ten': 'Google Drive trên máy', 'tt': 'xong', 'cau': 'Google Drive đã đăng nhập.'},
                      {'ten': 'Thư mục bàn trong Drive của tôi', 'tt': 'cho', 'cau': 'Bấm Mở trang thư mục bàn.'}],
             'mot_buoc': {'cau': 'Còn đúng 1 bước: cho thư mục công ty hiện trên máy này.',
                          'phu': 'Bấm nút dưới đây. Trang thư mục NhanvienA mở ra trên Google Drive. Bấm Thêm lối tắt, chọn Drive của tôi, bấm Thêm. '
                                 'Bàn Việc tự thấy thư mục sau đó.',
                          'nut': {'lenh': 'mo-trang-ban', 'nhan': 'Mở trang, bấm Thêm lối tắt'}, 'gmail': 'bls.nhanviena@gmail.com', 'doc': ''}}
TL_CHUA = {'buoc': 'chua-dang-nhap', 'cau': 'Trợ lý đã cài nhưng chưa đăng nhập.', 'nhac': '', 'loi': '', 'nut': ['dang-nhap']}


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class BanViecMoiTrinhDuyet(unittest.TestCase):

    def cho(self, js, han=8):
        """Đợi tới khi biểu thức đúng (trang vẽ theo trạng thái, màn mở có hiệu ứng): không ngủ cứng."""
        het = time.time() + han
        while not self.td.tinh('!!(' + js + ')'):
            if time.time() > het:
                self.fail('chờ quá %d giây: %s' % (han, js))
            time.sleep(0.05)

    def dat(self, them):
        self.td.tinh('window.__them=%s;HM.api.hoiNgay().then(function(){return 1})' % json.dumps(them, ensure_ascii=False))

    def do(self, goc, ten, cam=CAM):
        kq = json.loads(self.td.tinh(DO + '(%s)' % json.dumps(goc)))
        self.assertEqual(kq['nho'], [], ten + ': chữ nhỏ hơn 16 px')
        self.assertEqual(kq['thap'], [], ten + ': chỗ bấm thấp hơn 44 px')
        for x in cam:
            self.assertNotIn(x, kq['chu'], ten)
        return kq['chu']

    def test_nguoi_it_dung_may_tinh(self):
        url = ban_viec_thu(self, 'chua-chuyen')
        td = self.td = TrinhDuyet('thuong', '1366x768')
        self.addCleanup(td.dong)
        td.den(url)
        T = td.tinh

        # --- lần đầu mở: hướng dẫn ba bước, có nút Bỏ qua; lần sau không hiện lại ---
        self.cho("document.querySelector('dialog.bv-hd[open]')")
        self.assertIn('Bước 1 trong 3', T("document.querySelector('dialog.bv-hd').textContent"))
        T("document.querySelector('dialog.bv-hd [value=tiep]').click()")
        self.assertIn('Bước 2 trong 3', T("document.querySelector('dialog.bv-hd').textContent"))
        self.assertEqual(T("document.querySelector('dialog.bv-hd [value=bo]').textContent"), 'Bỏ qua')
        T("document.querySelector('dialog.bv-hd [value=bo]').click()")
        self.cho("!document.querySelector('dialog.bv-hd')")
        td.tai_lai()
        self.cho("document.querySelector('#bd-sao .bd-nut')")
        self.assertFalse(T("!!document.querySelector('dialog.bv-hd')"))
        T(BOC)

        # --- trang chính: bản đồ của bàn. Lõi, ba nút tròn lớn và nút Công ty, ba thẻ bên; không thanh bên, không băng đỏ ---
        kq = json.loads(T(r"""JSON.stringify({nut:document.querySelectorAll('#bd-sao .bd-nut').length,the:document.querySelectorAll('.m-chinh .bd-cot li[data-i]').length,
          nhan:[].map.call(document.querySelectorAll('.m-chinh-nhan'),function(e){return e.textContent.replace(/\s*\(\d+\)/,'')}),chao:document.getElementById('c-chao').textContent,
          noi:document.getElementById('bv-noi-chu').textContent,lau:document.getElementById('bv-lau').hidden,ben:document.querySelectorAll('aside:not(#c-tra),nav:not(#bv-them-bang):not(#bv-khu),#ben').length,
          loi:document.getElementById('hm-loi').hidden,can:document.querySelectorAll('#c-can>*').length,cho:document.getElementById('bv-hoi-o').placeholder,
          cd:document.querySelector('#hm-chinh>div').dataset.chuyenDong,nutChinh:[].map.call(document.querySelectorAll('.m-chinh .dna-the'),function(e){return e.querySelectorAll('.hm-nut-chinh').length})})"""))
        self.assertEqual((kq['nut'], kq['the'], kq['ben']), (4, 3, 0), kq)
        self.assertEqual(kq['nhan'], ['BỎ FILE VÀO DRIVE', 'TÌM TÀI LIỆU', 'VIỆC CỦA TÔI', 'CÔNG TY', 'MẪU'], kq)
        self.assertEqual(kq['chao'], 'Chào anh/chị NhanvienD')
        self.assertIn(kq['noi'], ('Đã kết nối', 'Đang kết nối lại…'))                # việc 5: biết máy có kết nối không, không cần bấm
        self.assertTrue(kq['lau'] and kq['loi'], kq)
        self.assertLessEqual(kq['can'], 3)
        self.assertIn('Hỏi trợ lý', kq['cho'])
        self.assertEqual(kq['cd'], 'chay', kq)                                      # chuyển động mặc định bật
        self.assertLessEqual(max(kq['nutChinh'] or [0]), 1, kq)                     # mỗi khối nhiều nhất một nút chính
        chu = self.do('#bv', 'trang chính')
        for x in ('File đi thẳng vào Drive của bạn. Hệ thống không tự lấy file.', 'Chọn file', 'Mở Drive của tôi'):
            self.assertIn(x, chu)
        # B56: nút Hướng dẫn luôn thấy ở thanh trên; mỗi khối có dấu ? nhỏ mở đúng mục; chưa có bảng tên chuẩn thì không mời xem cách đặt tên
        hd = json.loads(T("JSON.stringify([].map.call(document.querySelectorAll('#bv-hd,.m-chinh .bv-hoi-nho'),function(a){return a.offsetParent?a.getAttribute('href'):''}))"))
        self.assertEqual(hd[0], '#/man/huong-dan', hd)
        self.assertTrue({'#/man/huong-dan/' + x for x in ('bo-file', 'tim', 'viec')} <= set(hd), hd)
        self.assertTrue(all(x.rsplit('/', 1)[1] in HD_MUC for x in hd[1:] if x), hd)       # B75: dấu ? nào đang thấy cũng tới một bài có thật
        self.assertTrue(T("document.getElementById('c-ten-file').hidden"))
        self.assertTrue(T("!!document.querySelector('.m-chinh [data-lam=mo-drive]')"))  # việc 1: bỏ file, một lần bấm, nút nằm ngay trang chính

        # --- B50: bỏ file vào Drive ngay trong trang. Kéo thả: gọi đúng một cổng, thân là file; máy trả "dang" thì vạch chạy và chốt sáng ra vòng Drive ---
        # B63: bộ chua-chuyen không có thư mục Drive nên ô Bỏ file chặn trước khi gửi; bài này giả cổng up-drive nên cho ô coi như đã có
        T('(function(a){var f=a.ban;a.ban=function(){var t=f();t.bo_file={san:true};return t}})(HM.api)')
        T('window.__XHR=window.XMLHttpRequest;' + UP_GIA)
        tha = "var d=new DataTransfer();%s.forEach(function(t){d.items.add(new File(['x'],t))});document.getElementById('bd').dispatchEvent(new DragEvent('drop',{bubbles:true,cancelable:true,dataTransfer:d}))"
        up = "document.getElementById('c-up').textContent"
        T(tha % json.dumps(['PC_<b>0457.pdf']))
        self.cho(up + "==='Đang đưa lên Drive: PC_<b>0457 (2).pdf'&&document.querySelector('#c-up .m-chinh-tt.cho')")      # tên máy đã lưu; tên file là dữ liệu, không thành thẻ HTML
        self.assertEqual(json.loads(T("JSON.stringify(window.__up)")), [['POST /api/up-drive', 'PC_<b>0457.pdf', '1', 1]])
        self.assertEqual(T("document.querySelectorAll('#c-up b').length"), 0)
        self.assertTrue(T("document.querySelector('#bd-sao .bd-nut[data-i=\"0\"]').classList.contains('dong')"))
        self.dat({'up_drive': [{'ma': 'cu', 'ten': 'PC_<b>0457 (2).pdf', 'tt': 'xong'}]})   # file cùng tên của lượt khác đã lên: lượt này vẫn đang chờ
        self.assertEqual(T(up), 'Đang đưa lên Drive: PC_<b>0457 (2).pdf')
        self.dat({'up_drive': [{'ma': 'm1', 'ten': 'PC_<b>0457 (2).pdf', 'tt': 'xong'}]})   # đúng mã lượt: vòng sáng xanh có dấu ✓
        self.cho(up + "==='✓ Đã lên Drive: PC_<b>0457 (2).pdf'&&document.querySelector('#bd-sao .bd-nut.xong[data-i=\"0\"]')")
        self.assertEqual(T("document.querySelector('#bd-sao .bd-nut[data-i=\"0\"] .bd-so-nut').textContent"), '✓')
        self.do('#bv', 'đã lên Drive')
        # hai file một lần: một file Drive không đẩy được thì thấy lỗi của đúng file đó, không báo đã xong
        T(tha % json.dumps(['a.txt', 'b.txt']))
        self.cho(up + "==='Đang đưa lên Drive: 2 file'")
        self.dat({'up_drive': [{'ma': 'm3', 'tt': 'xong'}]})
        self.assertEqual(T(up), 'Đang đưa lên Drive: 2 file')                         # còn một file chờ: chưa báo xong
        self.dat({'up_drive': [{'ma': 'm2', 'tt': 'loi', 'cau': 'Google Drive trên máy đang tắt.'}, {'ma': 'm3', 'tt': 'xong'}]})
        self.assertEqual(T(up), 'a (2).txt: Google Drive trên máy đang tắt.')
        self.assertFalse(T("!!document.querySelector('#bd-sao .bd-nut.xong')"))
        # đang gửi một file thì lượt chọn tiếp bị từ chối (không ghi lẫn hai lượt): chỉ một lời gọi tới máy
        T(tha % json.dumps(['c.txt']) + ';' + tha % json.dumps(['d.txt']))
        self.cho(up + "==='Đang đưa lên Drive: c (2).txt'")
        self.assertEqual(T("window.__up.length"), 4)
        # máy nhận mà không cấp mã lượt: không có gì để khớp, trang nói chưa rõ; dòng up_drive thiếu mã không làm lượt nào thành "đã lên"
        T("window.__upTra={ok:true,ten:'e.txt',tt:'dang'};" + tha % json.dumps(['e.txt']))
        self.cho("document.querySelector('#c-up .bv-loi')")
        self.assertEqual(T(up), 'e.txt: Chưa rõ file đã lên Drive chưa. Bấm "Mở Drive của tôi" để xem.')
        self.dat({'up_drive': [{'ten': 'e.txt', 'tt': 'xong'}, {'ma': None, 'tt': 'xong'}]})
        self.assertFalse(T("!!document.querySelector('#bd-sao .bd-nut.xong')"))
        # bấm Chọn file đi cùng đường; máy chưa có cổng (mã 404) thì báo lỗi thật và chỉ lối Mở Drive, không bao giờ báo đã xong
        T("window.__upTra={http:404,ok:true,tt:'xong'};var d=new DataTransfer();d.items.add(new File(['xy'],'BG.txt'));var o=document.getElementById('c-up-o');o.files=d.files;o.dispatchEvent(new Event('change',{bubbles:true}))")
        self.cho("document.querySelector('#c-up .bv-loi')")
        self.assertIn('BG.txt: Chưa đưa được file vào Drive. Bấm "Mở Drive của tôi"', T(up))
        self.assertFalse(T("!!document.querySelector('#bd-sao .bd-nut.xong,#bd-sao .bd-nut.dong[data-i=\"0\"]')"))
        self.assertEqual(T("window.__up.length"), 6)
        # B53: kéo file tới bất cứ đâu trên trang chính (cả thanh trên) thì cả trang hiện khung "thả ra"; thả là đưa lên như thả vào bản đồ, trình duyệt không mở file thay cho trang
        keo = "var d=new DataTransfer();d.items.add(new File(['x'],'f.txt'));var e=new DragEvent('%s',{bubbles:true,cancelable:true,dataTransfer:d});document.getElementById('bv-hoi').dispatchEvent(e);e.defaultPrevented"
        self.assertTrue(T(keo % 'dragover'))
        self.assertTrue(T("document.getElementById('bd').classList.contains('keo')&&getComputedStyle(document.getElementById('bd'),'::after').content.indexOf('Thả ra để bỏ file vào Drive của bạn')>=0"))
        self.assertTrue(T(keo % 'drop'))
        self.assertFalse(T("document.getElementById('bd').classList.contains('keo')"))
        self.cho("window.__up.length===7&&" + up + ".indexOf('f.txt: Chưa đưa được file vào Drive.')===0")      # đi cùng một đường với Chọn file (máy giả vẫn trả 404)
        self.assertFalse(T("var e=new DragEvent('drop',{bubbles:true,cancelable:true,dataTransfer:new DataTransfer()});document.getElementById('bv-hoi').dispatchEvent(e);e.defaultPrevented"))   # kéo chữ thì để yên
        # B49-2: không giả lập nữa. Kéo thả đi qua Bàn Việc thật (tram/giao_dien.py /api/up-drive) vào thư mục bàn trên "Drive" giả của bàn mẫu,
        # tên có ký tự Windows cấm thì máy làm sạch, cùng tên lần hai thì thêm (2), tới "Đã lên Drive"
        drive = tempfile.mkdtemp(dir=TMP)
        self.addCleanup(shutil.rmtree, drive, True)
        cu_ld, cu_up = giao_dien.S.get('lo_drive'), list(giao_dien.UP_DRIVE)
        self.addCleanup(lambda: (giao_dien.S.__setitem__('lo_drive', cu_ld), giao_dien.UP_DRIVE.clear(), giao_dien.UP_DRIVE.extend(cu_up)))
        giao_dien.S['lo_drive'] = LoDriveThu(drive)
        self.dat({'up_drive': [{'ma': 'm4', 'tt': 'xong'}]})                           # lượt giả c.txt ở trên còn chờ Drive: cho xong trước
        T("window.XMLHttpRequest=window.__XHR;window.__them={}")
        for ten in ('Phieu can 0457.pdf', 'Phieu can 0457 (2).pdf'):
            T(tha % json.dumps(['Phieu can <0457>.pdf']))
            self.cho(up + "===%s&&document.querySelector('#bd-sao .bd-nut.xong[data-i=\"0\"]')" % json.dumps('✓ Đã lên Drive: ' + ten))
        self.assertEqual(sorted(os.listdir(drive)), ['Phieu can 0457 (2).pdf', 'Phieu can 0457.pdf'])
        with open(os.path.join(drive, 'Phieu can 0457.pdf'), 'rb') as f:
            self.assertEqual(f.read(), b'x')
        giao_dien.S['lo_drive'] = cu_ld

        # --- việc 2: tìm hợp đồng. Gõ rồi bấm Tìm (một lần bấm): thẻ trả lời trượt vào ---
        T("var o=document.getElementById('c-tim-o');o.value='hop dong';o.form.requestSubmit()")
        self.cho("!document.getElementById('c-tra').hidden")
        self.assertIn('hop dong', T("document.getElementById('c-tra').innerText"))
        self.do('#c-tra', 'thẻ trả lời khi tìm')
        T("document.querySelector('[data-lam=dong-tra]').click()")

        # --- B52: tìm theo tên chuẩn. Chưa có bảng của công ty thì không bày gì; có bảng thì ba ô chọn nhanh (chip loại, khách, tháng) ---
        self.assertTrue(T("document.getElementById('c-tc').hidden"))
        self.dat({'ten_chuan': TEN_CHUAN, 'ho_so': TEP_CHUAN})
        self.cho("!document.getElementById('c-tc').hidden&&document.querySelectorAll('#c-tc-loai button').length===3")
        self.assertEqual(T("var a=document.getElementById('c-ten-file');a.hidden?'':a.getAttribute('href')"), '#/man/huong-dan/ten-chuan')   # B56: có bảng thì mời xem cách đặt tên
        kq = json.loads(T(r"""JSON.stringify({chip:[].map.call(document.querySelectorAll('#c-tc-loai button'),function(b){return b.textContent}),
          khach:[].map.call(document.querySelectorAll('#c-tc-ds option'),function(o){return o.value}),thang:[].map.call(document.querySelectorAll('#c-tc-tu option'),function(o){return o.textContent})})"""))
        self.assertEqual(kq, {'chip': ['Hợp đồng', 'Báo giá', 'Phiếu cân'], 'khach': ['<b>Hoa Phat', 'Thep Tuan Phat'], 'thang': ['Từ tháng', '12/2026', '11/2026', '10/2026']})
        ds = r"""JSON.stringify([].map.call(document.querySelectorAll('#c-tra .bv-ds li'),function(li){var t=li.querySelector('.bv-tc');return[li.querySelector('span').firstChild.textContent,
          t?[].map.call(t.querySelectorAll('b'),function(b){return b.className+'='+b.textContent}).join(' '):'',li.querySelector('small').textContent]}))"""
        T("document.querySelector('#c-tc-loai [data-ma=HD]').click()")                  # bấm chip là tìm ngay
        self.cho("!document.getElementById('c-tra').hidden")
        self.assertEqual(T("document.querySelector('#c-tc-loai [data-ma=HD]').getAttribute('aria-pressed')"), 'true')
        self.assertEqual(T("document.querySelector('#c-tra .m-chinh-cau').textContent"), 'Hợp đồng')
        self.assertEqual(json.loads(T(ds)), [                                            # đúng chuẩn trước (mới nhất trước), tách ba phần có màu; tên tự do sau
            ['HD_<b>HoaPhat_2026-12-01.docx', 'l=HD d=<b>HoaPhat n=2026-12-01', 'Hợp đồng · <b>Hoa Phat · 01/12/2026 · Chờ duyệt'],
            ['HD_ThepTuanPhat_2026-11-05.docx', 'l=HD d=ThepTuanPhat n=2026-11-05', 'Hợp đồng · Thep Tuan Phat · 05/11/2026 · Đã xong'],
            ['hop dong thep tuan phat cu.docx', '', 'Đang làm']])
        self.assertEqual(T("document.querySelectorAll('#c-tra .bv-ds b b,#c-tc-ds b').length"), 0)       # tên file là dữ liệu, không thành thẻ HTML
        self.assertEqual(len({T("getComputedStyle(document.querySelector('#c-tra .bv-tc .%s')).color" % k) for k in 'ldn'}), 3)     # ba phần ba màu
        self.do('#bv', 'tìm theo tên chuẩn')
        # B53: mỗi dòng kết quả là một bản xem trước: thêm đường dẫn ngắn, hai nút "Mở" và "Hỏi trợ lý về file này"
        self.assertEqual(json.loads(T("JSON.stringify([].map.call(document.querySelectorAll('#c-tra .bv-ds li:first-child button'),function(b){return b.textContent}))")), ['Mở', 'Hỏi trợ lý về file này'])
        self.assertEqual(T("document.querySelectorAll('#c-tra .bv-ds li:first-child small')[1].textContent"), 'Drive của bạn › Chờ duyệt')
        T("document.querySelector('#c-tra .bv-ds li:first-child [data-lam=hoi-tep]').click()")       # hỏi về một file: kể đúng điều máy biết, nói thật là không đọc nội dung
        self.cho("document.querySelector('#c-tra .m-chinh-tl')")
        self.assertEqual(T("document.querySelector('#c-tra .m-chinh-tl').textContent"), 'Theo tên thì đây là hợp đồng của <b>Hoa Phat, ngày 01/12/2026. File đang nằm ở thư mục Chờ duyệt trên Drive của bạn. '
                         'Em chỉ biết tên và chỗ để file, không đọc nội dung bên trong. Bấm Mở để xem.')
        self.assertEqual(T("document.querySelector('#c-tra .m-chinh-nguon').textContent"), 'Nguồn: tên và chỗ để file trên Drive của bạn.')
        self.assertEqual(T("document.querySelectorAll('#c-tra .bv-ds li [data-lam=mo-tep]').length"), 1)
        self.assertEqual(T("document.querySelectorAll('#c-tra b b').length"), 0)
        self.do('#bv', 'hỏi trợ lý về một file')
        T("var o=document.getElementById('c-tc-doi');o.value='tuấn phát';o.dispatchEvent(new Event('change',{bubbles:true}));"
          "o=document.getElementById('c-tc-tu');o.value='2026-11';o.dispatchEvent(new Event('change',{bubbles:true}))")
        self.assertEqual(T("document.querySelector('#c-tra .m-chinh-cau').textContent"), 'Hợp đồng · tuấn phát · từ tháng 11/2026')      # ba ô ghép thành một câu tìm
        self.assertEqual([x[0] for x in json.loads(T(ds))], ['HD_ThepTuanPhat_2026-11-05.docx'])
        T("var o=document.getElementById('c-tim-o');o.value='hoa phat';o.form.requestSubmit()")       # ô gõ tự do vẫn dùng được, ghép với ba ô
        self.assertIn('Không thấy file nào', T("document.getElementById('c-tra').innerText"))
        self.assertIn('công ty chưa nhận', T("document.getElementById('c-tra').innerText"))      # B57: còn file vừa bỏ chưa về thì nhắc
        self.assertEqual((T("document.querySelectorAll('#c-tra .m-chinh-thu li').length"), T("document.querySelector('#c-tra [data-lam=hoi-o]').textContent")), (3, 'Hỏi trợ lý'))   # B53: không ra thì chỉ cách gõ khác và lối sang ô hỏi
        T("document.querySelector('#c-tra [data-lam=hoi-o]').click()")
        self.assertEqual(T("document.activeElement.id"), 'bv-hoi-o')
        T("document.getElementById('c-tc-doi').value='';document.getElementById('c-tc-tu').value='';document.querySelector('#c-tc-loai [data-ma=HD]').click()")
        self.cho("document.getElementById('c-tra').hidden")                                # bỏ hết lựa chọn: thẻ kết quả đóng
        T("var o=document.getElementById('c-tim-o');o.value='phieu can 0457';o.form.requestSubmit()")   # B57: tìm đúng file vừa bỏ: nói đang tới, không "không thấy"
        self.assertIn('đang chờ công ty nhận (thường dưới 5 phút)', T("document.getElementById('c-tra').innerText"))
        self.assertNotIn('Không thấy file nào', T("document.getElementById('c-tra').innerText"))
        self.assertRegex(T("document.getElementById('c-nhan').innerText"), r'Lần gửi \d\d:\d\d: (\d+) tệp · 0 tìm được, \1 đang xử lý\nXem lịch sử')   # B87: thẻ Bỏ file chỉ còn một dòng tóm tắt
        self.assertIn('✓ Đã lên Drive', T("HM.td.dong(HM.api.ban()).map(function(x){return(x.buoc>=1?'✓ ':'')+'Đã lên Drive '+x.ten}).join('|')"))   # B57: chặng từng file ở màn Tài liệu của tôi
        T("document.getElementById('c-tim-o').value='';document.querySelector('#c-tra [data-lam=dong-tra]').click()")
        # bỏ file tên chưa chuẩn vào Drive: trang gợi ý tên chuẩn và hỏi; bấm "Dùng tên này" mới đổi, "Giữ tên cũ" thì giữ; tên đã chuẩn hay không đoán được thì không hỏi
        T(UP_GIA + ";window.__upTra={ok:true,tt:'xong',ma:'x'}")
        hop = "document.querySelector('dialog.bv-hop[open]')"
        for bam, ten in (('co', 'BG_ThepTuanPhat_2026-11-05.pdf'), ('khong', 'báo giá Thép Tuấn Phát 05-11-2026.pdf')):
            T(tha % json.dumps(['báo giá Thép Tuấn Phát 05-11-2026.pdf'], ensure_ascii=False))
            self.cho(hop)
            self.assertIn('Tên gợi ý: BG_ThepTuanPhat_2026-11-05.pdf', T(hop + ".textContent"))
            self.assertEqual(T("[].map.call(%s.querySelectorAll('button'),function(b){return b.textContent}).join('|')" % hop), 'Giữ tên cũ|Dùng tên này')
            self.assertEqual(T("window.__up.length"), 0 if bam == 'co' else 1)             # chưa bấm thì chưa đưa lên
            self.do('dialog.bv-hop', 'hỏi tên chuẩn')
            T(hop + ".querySelector('[value=%s]').click()" % bam)
            self.cho("window.__up.length===%d&&!%s" % (1 if bam == 'co' else 2, hop))
            self.assertEqual(T("window.__up[window.__up.length-1][1]"), ten)
            self.cho(up + "===%s" % json.dumps('✓ Đã lên Drive: ' + ten, ensure_ascii=False))
        T(tha % json.dumps(['HD_KhachA_2026-11-20.docx', 'scan_0012.pdf']))
        self.cho("window.__up.length===4")
        self.assertFalse(T("!!document.querySelector('dialog.bv-hop')"))
        T("window.XMLHttpRequest=window.__XHR;window.__upTra=null")
        self.dat({})

        # --- việc 4: hỏi trợ lý. Bấm ô hỏi, bấm một câu gợi ý (hai lần bấm) ---
        T("var o=document.getElementById('bv-hoi-o');o.focus();o.click()")
        self.assertEqual(T("document.querySelectorAll('#bv-goi button[data-lam=goi]').length"), 4)
        self.assertEqual(T("document.querySelectorAll('#bv-goi button[data-lam=goi]')[3].textContent"), 'Tôi lỡ xoá file, lấy lại thế nào?')    # B53: việc 8, tìm lại file đã xoá
        self.assertTrue(T("!!document.querySelector('#bv-goi a[href=\"#/man/ky-nang\"]')"))
        self.do('#bv-goi', 'câu gợi ý')
        T("document.querySelector('#bv-goi button[data-lam=goi]').click()")
        self.cho("!document.getElementById('c-tra').hidden")
        # B53: câu trả lời có đủ chữ trong trang ngay (hiện dần chỉ là hiệu ứng CSS), có dòng Nguồn, có nút "Chưa đúng" đưa câu sửa về công ty (vòng học B46)
        self.assertTrue(T("var p=document.querySelector('#c-tra .m-chinh-tl');p.textContent.length>20&&p.textContent.indexOf('  ')<0&&p.querySelectorAll('span').length>3"))
        self.assertEqual(T("document.querySelector('#c-tra .m-chinh-nguon').textContent"), 'Nguồn: việc của bạn trên máy này.')
        # B53: máy chưa trả lời thì báo dịu; chỉ lệnh làm hai lần cũng không sao mới tự thử lại một lần, góp ý thì không bao giờ gửi hai lần
        kq = json.loads(T("(function(){var F=window.fetch,n={};window.fetch=function(u){var m=/api\\/(mo-thung-rac|gop-y)$/.exec(String(u));if(!m)return F.apply(this,arguments);"
                          "n[m[1]]=(n[m[1]]||0)+1;return Promise.reject(new TypeError('mat'))};"
                          "return Promise.all([HM.api.lam('mo-thung-rac'),HM.api.lam('gop-y',{})]).then(function(r){window.fetch=F;"
                          "return JSON.stringify([n,r[0].mang,r[1].mang,r[0].loi.indexOf('thử lại một lần')>=0,r[1].loi.indexOf('thử lại một lần')>=0])})})()"))
        self.assertEqual(kq, [{'mo-thung-rac': 2, 'gop-y': 1}, True, True, True, False])
        T("window.__goi=[];var l0=HM.api.lam;HM.api.lam=function(c,t){if(c==='phan-hoi'||c==='mo-thung-rac'||c==='ho-so'){window.__goi.push([c,t]);return Promise.resolve({ok:true})}return l0(c,t)}")
        T("document.querySelector('#c-tra [data-lam=chua-dung]').click()")
        cd = "document.querySelector('dialog.bv-cd[open]')"
        self.cho(cd)
        self.do('dialog.bv-cd', 'hộp Chưa đúng')
        T(cd + ".querySelector('textarea').value='sai';" + cd + ".querySelector('form').requestSubmit()")
        self.assertIn('Viết rõ hơn', T(cd + ".querySelector('[role=alert]').textContent"))
        self.assertEqual(T("window.__goi.length"), 0)                                   # câu sửa quá ngắn: chưa gửi, hộp còn đó
        T(cd + ".querySelector('textarea').value='Việc gấp nhất là phiếu cân.';" + cd + ".querySelector('form').requestSubmit()")
        self.cho("!%s&&window.__goi.length===1" % cd)
        kq = json.loads(T("JSON.stringify(window.__goi[0])"))
        self.assertEqual((kq[0], kq[1]['cau_sua'], kq[1]['viec'].startswith('Hỏi trợ lý: Hôm nay tôi nên làm gì trước? | Trả lời: '), len(kq[1]['viec']) <= 200), ('phan-hoi', 'Việc gấp nhất là phiếu cân.', True, True), kq)
        self.assertIn('Đã gửi cho công ty', T("document.getElementById('bv-bao').textContent"))
        T("document.querySelector('[data-lam=dong-tra]').click()")
        # B53: file đã mở thì có lối "Gần đây đã mở" ngay trong thẻ Tìm tài liệu (nhớ theo máy, chỉ file còn thật)
        self.assertTrue(T("document.getElementById('c-gan').hidden"))
        self.dat({'ho_so': TEP_CHUAN})
        T("var o=document.getElementById('c-tim-o');o.value='tuan phat';o.form.requestSubmit()")
        self.cho("document.querySelector('#c-tra [data-lam=mo-tep]')")
        T("document.querySelector('#c-tra [data-lam=mo-tep]').click()")
        self.cho("!document.getElementById('c-gan').hidden&&document.getElementById('c-gan').textContent==='Gần đây đã mở (1)'")
        T("document.getElementById('c-gan').click()")
        self.cho("document.querySelector('#c-tra h2').textContent==='Gần đây đã mở'&&document.querySelectorAll('#c-tra .bv-ds li').length===1")
        self.do('#bv', 'gần đây đã mở')
        T("document.querySelector('[data-lam=dong-tra]').click()")
        self.dat({})
        self.assertTrue(T("document.getElementById('c-gan').hidden"))                    # file không còn trong danh sách thật thì không kể
        # B53: công ty vừa giao việc mới: một dòng báo nhẹ ở đáy trang, không hộp chặn
        self.dat({'viec': {'cho': {'so': 60, 'ds': []}, 'lam': {'so': 0, 'ds': []}, 'xong': {'so': 0, 'ds': []}}})
        self.cho("document.getElementById('bv-bao').classList.contains('mo')&&document.getElementById('bv-bao').textContent.indexOf('Công ty vừa giao việc mới')===0")
        self.assertFalse(T("!!document.querySelector('dialog[open]')"))
        self.dat({})
        self.assertEqual(T("document.getElementById('bv-noi').getAttribute('href')"), '#/man/may-nay')     # B53: bấm chip kết nối là tới màn Máy này

        # --- việc 3: xem việc được giao. Bấm nút tròn, nhãn hay thẻ đều mở cùng một màn (một lần bấm) ---
        for sel in ("#bd-sao .bd-nut[data-i='2']", ".m-chinh-nhan[data-i='2']", ".m-chinh .bd-cot li[data-i='2'] .bd-pb"):
            T("document.querySelector(%s).dispatchEvent(new MouseEvent('click',{bubbles:true}))" % json.dumps(sel))
            self.cho("!document.getElementById('hm-man').hidden&&document.getElementById('hm-man-t').textContent==='Việc của tôi'")
            self.cho("document.querySelector('#hm-chinh>div').dataset.chuyenDong==='dung'")                # màn phủ mở: vòng vẽ nghỉ
            if sel.startswith('#bd-sao'):                                           # B53: việc đã xong có nút "Chưa đúng" mở cùng hộp báo công ty
                self.cho("document.querySelector('#v-p-xong [data-lam=v-menu]')")     # B73: nút nằm trong menu ba chấm của thẻ việc, ở tab Đã xong
                T("document.querySelector('#hm-man [data-lam=v-tab][data-k=xong]').click();document.querySelector('#v-p-xong [data-lam=v-menu]').click()")
                self.cho("document.querySelector('#hm-man [data-lam=chua-dung]')")
                T("document.querySelector('#hm-man [data-lam=chua-dung]').click()")
                self.cho(cd)
                T(cd + ".querySelector('[value=thoi]').click()")
                self.cho("!" + cd)
            td.phim('Escape')
            self.cho("document.getElementById('hm-man').hidden")

        # --- nút Thêm: đủ mục, đúng thứ tự; mỗi màn mở được, chữ đủ lớn, chỗ bấm đủ cao ---
        T("document.getElementById('bv-them').click()")
        muc = json.loads(T("JSON.stringify([].map.call(document.querySelectorAll('#bv-them-bang a,#bv-them-bang button'),function(e){var b=e.querySelector('b');return b&&e.classList.contains('bv-khu-vao')?b.textContent:e.textContent}))"))
        self.assertEqual([m for m in muc if m in THEM], THEM, muc)
        self.assertEqual(muc[-5:-1], ['Chữ to hơn', 'Tắt hiệu ứng chuyển động', 'Đăng xuất', 'Thoát Bàn Việc'], muc)
        self.assertRegex(muc[-1], r'^Bàn Việc phiên bản \d+ \(mã \d+\)$')          # B137: dòng cuối cho biết máy đang chạy bản nào
        self.assertEqual(T("document.querySelector('#bv-them-bang a[href=\"#/man/huong-dan/bao-mat\"]').textContent"), 'Bảo mật & dữ liệu')    # B61
        for x in ('Sổ sách', 'An Giang', 'Hồ sơ', 'Gửi lên', 'File đã xoá', 'chia sẻ'):                       # bàn không có quyền thì không thấy mục theo quyền; mục đã bỏ thì không còn
            self.assertFalse([m for m in muc if x in m], muc)
        self.do('#bv-them-bang', 'bảng Thêm')
        vao = json.loads(T("JSON.stringify([].map.call(document.querySelectorAll('#bv-them-bang a.bv-khu-vao'),function(a){return a.getAttribute('href')}))"))
        self.assertEqual(len(vao), len(THEM), vao)                                           # B88: mỗi khu một lối vào, tới một màn của khu
        ML = "[].map.call(document.querySelectorAll('#hd-ml .m-hd-nhom li[data-ma]'),function(s){return s.dataset.ma})"       # các thẻ bài trong các nhóm của màn Hướng dẫn (B75: dựng theo vai, bài ẩn thì không có thẻ)
        DS = "!document.getElementById('hd-trang').hidden&&document.getElementById('hd-bai').hidden"                      # đang ở trang đầu (danh sách)
        BAI = "document.getElementById('hd-trang').hidden&&!document.getElementById('hd-bai').hidden"                     # đang ở trang một bài
        MUC = "[].map.call(document.querySelectorAll('.m-hd-muc:not([hidden])'),function(s){return s.dataset.ma})"      # các mục đang mở
        CHI = "!document.getElementById('hm-man').hidden&&" + MUC + ".join()==='%s'"                                      # đang mở đúng một mục
        for ten, nhan in zip(('may-nay', 'ky-nang', 'phien-ban', 'huong-dan'), TIEU):
            T("location.hash='#/man/%s'" % ten)
            self.cho("!document.getElementById('hm-man').hidden&&document.getElementById('hm-man-t').textContent===%s" % json.dumps(nhan))
            the = json.loads(T("JSON.stringify(document.getElementById('bv-khu').hidden?null:[].map.call(document.querySelectorAll('#bv-khu a'),function(a){return [a.getAttribute('href'),a.getAttribute('aria-current')]}))"))
            if ten == 'ky-nang':
                self.assertIsNone(the)                                                       # khu một thẻ: không có hàng thẻ
            else:
                self.assertIn(['#/man/%s' % ten, 'page'], the)                               # địa chỉ cũ vào đúng khu, đúng thẻ
            chu = self.do('#hm-man', nhan, () if ten == 'phien-ban' else CAM_HD if ten == 'huong-dan' else CAM)      # lời kể các bản cũ là dữ liệu của Bàn Việc trên máy, viết từ trước
            if ten == 'ky-nang':
                self.assertIn('Chưa có', chu)                                       # bàn mẫu chưa kể kỹ năng: ghi "chưa có", không bịa
            if ten == 'phien-ban':
                self.assertIn('Phiên bản %d' % (tram.PHIEN_BAN - mien.GOC_HIEN_THI), chu)     # B58: số hiển thị, không số nội bộ
                self.assertNotIn(str(tram.PHIEN_BAN), chu)
            if ten == 'huong-dan':
                # B66: trang đầu là danh sách các việc xếp theo nhóm, chưa mục nào mở. Bàn nhân viên không thấy phần của người duyệt; mục đặt tên file
                # ẩn khi chưa có bảng tên chuẩn; mỗi danh sách không quá sáu bước; ảnh nào cũng vẽ được; lớp Kỹ thuật thu gọn sẵn
                self.dat({'duyet': None})
                nv = [m for m in HD_MUC if m not in HD_SEP + HD_QL + ['ten-chuan']] + ['gop-y']
                self.cho(ML + ".join()===%s" % json.dumps(','.join(nv)))
                self.cho("[].every.call(document.querySelectorAll('#hm-man img'),function(i){return i.complete})")
                kq = json.loads(T("JSON.stringify({muc:%s,nhom:[].map.call(document.querySelectorAll('.m-hd-nhom:not([hidden]) h3'),function(h){return h.textContent}),"
                                  "ve:%s,kt:document.querySelectorAll('details.m-hd-kt').length,ktMo:document.querySelectorAll('details.m-hd-kt[open]').length,"
                                  "buoc:Math.max.apply(0,[].map.call(document.querySelectorAll('.m-hd-buoc'),function(o){return o.children.length})),"
                                  "anh:[].map.call(document.querySelectorAll('#hm-man img'),function(i){return i.naturalWidth>0&&!!i.alt})})" % (MUC, DS)))
                self.assertEqual((kq['muc'], kq['ve'], kq['ktMo']), ([], True, 0), kq)
                self.assertEqual(kq['nhom'], ['Việc hằng ngày', 'Khi gặp trục trặc', 'Mới dùng và tìm hiểu thêm', 'Chưa thấy điều bạn cần'], kq)
                self.assertGreaterEqual(kq['kt'], 8, kq)
                self.assertLessEqual(kq['buoc'], 6, kq)
                self.assertTrue(len(kq['anh']) >= 20 and all(kq['anh']), kq)
                for ma, chu in json.loads(T("JSON.stringify([].map.call(document.querySelectorAll('#hm-man .m-hd-muc'),function(s){var c=s.cloneNode(true);"
                                            "[].forEach.call(c.querySelectorAll('details'),function(d){d.remove()});return[s.dataset.ma,c.textContent]}))")):
                    for x in CAM:                                                   # ngoài lớp Kỹ thuật: tên công cụ chỉ ở bảng từ ngữ, "máy chủ công ty" chỉ ở hai mục cuối
                        if not (x in KY_THUAT and ma == 'tu-ngu' or x in KY_THUAT[2:] and ma == 'bao-mat'):
                            self.assertNotIn(x, chu, ma)
                self.assertGreaterEqual(T("document.querySelectorAll('#hd-loai option').length"), 2)
                T("location.hash='#/man/huong-dan/duyet'")                         # nhân viên gõ thẳng địa chỉ mục của người duyệt: về danh sách
                self.cho("!document.getElementById('hm-man').hidden&&%s&&%s.length===0" % (DS, MUC))
                # B75: thẻ có biểu tượng, một câu mô tả, số bước hay thời gian đọc; nhóm trục trặc mang màu cảnh báo, bài máy báo lỗi là thẻ lớn có nút;
                # ba bài "Bắt đầu từ đây" đúng thứ tự; chưa đọc bài nào thì chưa có nhãn Đã đọc, chưa có "Xem gần đây"
                the = json.loads(T("JSON.stringify([].map.call(document.querySelectorAll('#hd-ml .m-hd-nhom li[data-ma]>a'),function(a){return[!!a.querySelector('.m-hd-bt svg'),"
                                   "a.querySelector('.m-hd-the-c>.bv-phu').textContent.length>10,/bước|mục|phút/.test(a.querySelector('.m-hd-the-d').textContent)||a.parentNode.dataset.ma==='gop-y']}))"))
                self.assertTrue(the and all(all(x) for x in the), the)
                self.assertTrue(T("!!document.querySelector('.m-hd-nhom.khan li.m-hd-sos[data-ma=bao-loi] .m-hd-sos-nut')&&document.querySelectorAll('.m-hd-nhom.khan').length===1"))
                self.assertEqual(T("[].map.call(document.querySelectorAll('.m-hd-dau ol a'),function(a){return a.getAttribute('href').split('/').pop()})"), ['la-gi', 'lan-dau', 'bo-file'])
                self.assertEqual(T("document.querySelectorAll('#hd-ml .m-hd-n.da,#hd-ml .m-hd-gan,#hd-ml .m-hd-dau a.da').length"), 0)
                # bấm một việc: chỉ mục đó mở, danh sách nhường chỗ, có nút quay về; chữ đủ lớn, chỗ bấm (kể cả dòng Kỹ thuật) đủ cao.
                # B75: vào bài không dựng lại màn (vẫn đúng phần tử .m-hd cũ, vỏ không chạy lại hiệu ứng mở)
                T("document.querySelector('#hm-man .m-hd').__cu=1;document.getElementById('hm-man').scrollTop=260")
                T("document.querySelector('#hd-ml [data-ma=bao-mat] a').click()")
                self.cho(CHI % 'bao-mat' + "&&" + BAI)
                self.assertEqual(T("[document.querySelector('#hm-man .m-hd').__cu,document.getElementById('hm-man').scrollTop,document.activeElement.textContent,"
                                   "document.getElementById('hd-o-nhom').textContent,!document.getElementById('hd-mluc').hidden,document.querySelectorAll('#hd-mluc button').length>2,"
                                   "document.querySelector('#hd-ke .truoc').getAttribute('href'),document.querySelector('#hd-ke .sau').getAttribute('href'),"
                                   "document.querySelectorAll('#hd-lq li[data-ma]').length>0,localStorage.getItem('bv-hd-doc'),localStorage.getItem('bv-hd-gan')]"),      # đã đọc và xem gần đây nhớ ngay trên máy
                                 [1, 0, 'Công ty thấy gì ở máy tôi? Dữ liệu của tôi đi đâu?', 'Mới dùng và tìm hiểu thêm', True, True,
                                  '#/man/huong-dan/lan-dau', '#/man/huong-dan/tu-ngu', True, '["bao-mat"]', '["bao-mat"]'])
                chu = self.do('#hm-man', 'một mục hướng dẫn', CAM_HD)
                self.assertIn('Máy chủ công ty', chu)
                self.assertNotIn('rclone', chu)                                     # lớp Kỹ thuật đang đóng: chữ trong đó chưa bày ra
                T("document.querySelector('#hd-bao-mat details.m-hd-kt summary').click()")
                self.assertEqual(T("document.querySelectorAll('#hd-bao-mat details.m-hd-kt[open]').length"), 1)
                self.do('#hm-man', 'lớp Kỹ thuật đang mở', ())
                # B75: "Bài này có giúp bạn không?": Có thì ghi nhớ trên máy; Chưa thì mở ô viết, gửi qua đúng cổng góp ý kèm tên bài
                T("var l1=HM.api.lam;HM.api.lam=function(c,t){if(c==='gop-y'){window.__goi.push([c,t]);return Promise.resolve({ok:true})}return l1(c,t)};"
                  "document.querySelector('#hd-giup [value=chua]').click()")
                self.cho("!document.getElementById('hd-giup-f').hidden&&document.activeElement.id==='hd-giup-nd'")
                T("document.getElementById('hd-giup-nd').value='chưa rõ bước 2';document.querySelector('#hd-giup-f [type=submit]').click()")
                self.cho("window.__goi.some(function(x){return x[0]==='gop-y'&&x[1].loai==='Khác'&&x[1].noi_dung.indexOf('Công ty thấy gì ở máy tôi')>0&&/chưa rõ bước 2$/.test(x[1].noi_dung)})"
                         "&&document.getElementById('hd-giup-f').hidden&&document.getElementById('hd-giup-kq').textContent.indexOf('Đã gửi')===0")
                self.assertEqual(T("JSON.parse(localStorage.getItem('bv-hd-giup'))['bao-mat']"), 'gui')
                # ảnh bấm để phóng to: mở hộp phủ, Esc đóng hộp (không rời bài), tiêu điểm về lại ảnh
                T("document.querySelector('#hd-bao-mat .m-hd-anh img').click()")
                self.cho("document.querySelector('dialog.m-hd-phong[open] img')")
                T("document.querySelector('dialog.m-hd-phong').close()")
                self.cho("!document.querySelector('dialog.m-hd-phong')&&document.activeElement.tagName==='IMG'&&" + BAI)
                T("document.querySelector('#hm-man [data-lam=ve]').click()")
                self.cho("%s&&%s.length===0" % (DS, MUC))
                # B75: về danh sách thì giữ đúng chỗ đang cuộn, tiêu điểm về thẻ vừa mở, thẻ mang nhãn Đã đọc, có dòng Xem gần đây; màn vẫn không dựng lại
                self.assertEqual(T("[document.querySelector('#hm-man .m-hd').__cu,document.getElementById('hm-man').scrollTop,document.activeElement.parentNode.dataset.ma,"
                                   "document.querySelector('#hd-ml [data-ma=bao-mat] .m-hd-n.da').textContent,"
                                   "[].map.call(document.querySelectorAll('#hd-ml .m-hd-gan a'),function(a){return a.getAttribute('href')}).join()]"),
                                 [1, 260, 'bao-mat', 'Đã đọc', '#/man/huong-dan/bao-mat'])
                # B75: bàn phím: / tới ô tìm; mũi tên xuống đi sang thẻ đầu; Esc trong bài (đã vào từ danh sách) thì về danh sách
                PHIM = "document.activeElement.dispatchEvent(new KeyboardEvent('keydown',{key:%s,bubbles:true,cancelable:true}))"
                T("document.activeElement.blur();document.body.dispatchEvent(new KeyboardEvent('keydown',{key:'/',bubbles:true,cancelable:true}))")
                self.assertEqual(T("document.activeElement.id"), 'hd-o')
                T(PHIM % "'ArrowDown'")
                self.assertTrue(T("document.activeElement.tagName==='A'&&document.getElementById('hd-trang').contains(document.activeElement)"))
                T(PHIM % "'ArrowUp'")
                self.assertEqual(T("document.activeElement.id"), 'hd-o')
                T("document.querySelector('#hd-ml [data-ma=tim] a').click()")
                self.cho(CHI % 'tim')
                T(PHIM % "'Escape'")
                self.cho("%s&&%s.length===0" % (DS, MUC))
                # máy người duyệt: phần "Dành cho người duyệt và giao việc" lên đầu, không còn mục gửi sếp duyệt; địa chỉ cũ của mục đó tới mục duyệt
                self.dat({'duyet': {'ds': [], 'so_lay': []}})
                self.cho(ML + ".join()===%s" % json.dumps(','.join([m for m in HD_MUC if m not in ['gui-duyet', 'ten-chuan'] + HD_QL] + ['gop-y'])))
                self.assertEqual(T("document.querySelector('.m-hd-nhom:not([hidden]) h3').textContent"), 'Dành cho người duyệt và giao việc')
                self.do('#hm-man', 'Hướng dẫn của người duyệt', CAM_HD)
                # máy được giao việc (có màn Giao việc) mà không duyệt: thêm đúng mục giao việc, không thấy hai mục của người duyệt
                self.dat({'duyet': None, 'giao': QUAN_LY})
                self.cho(ML + ".join()===%s" % json.dumps(','.join([m for m in HD_MUC if m not in HD_SEP + ['ten-chuan']] + ['gop-y'])))
                T("location.hash='#/man/huong-dan/giao-viec'")
                self.cho(CHI % 'giao-viec')
                self.do('#hm-man', 'Hướng dẫn giao việc', CAM_HD)
                self.dat({'duyet': {'ds': [], 'so_lay': []}})                      # thôi được giao việc: mục đang mở ẩn đi, về danh sách
                self.cho("%s&&%s.length===0" % (DS, MUC))
                T("location.hash='#/man/huong-dan/gui-duyet'")
                self.cho(CHI % 'duyet')
                self.dat({'duyet': None})
                self.cho(CHI % 'gui-duyet')
                T("location.hash='#/man/huong-dan/xoa'")                           # B53: việc 8, lấy lại file lỡ xoá từ Thùng rác Drive của chính người dùng
                self.cho(CHI % 'hoi-dap')
                T("document.querySelector('#hd-hoi-dap [data-lam=thung-rac]').click()")
                self.cho("window.__goi.some(function(x){return x[0]==='mo-thung-rac'})&&document.getElementById('bv-bao').textContent.indexOf('Đã mở Thùng rác')===0")
        # B56: ô tìm của hướng dẫn bỏ dấu, lọc tới từng câu hỏi; không có thì nói thật. B66: tìm theo vai; chữ nằm trong lớp Kỹ thuật thì lớp đó tự mở
        # B75: ô tìm nằm ở trang đầu; kết quả là các thẻ bài (#hd-kq), mục con khớp hiện dưới thẻ; bấm mục con là tới đúng mục con đó của bài
        GO = "var o=document.getElementById('hd-o');o.value=%s;o.dispatchEvent(new Event('input',{bubbles:true}))"
        KQ = "[].map.call(document.querySelectorAll('#hd-kq>ul>li'),function(s){return s.dataset.ma})"
        T("location.hash='#/man/huong-dan'")
        self.cho(DS)
        T(GO % "'quen mat khau'")
        kq = json.loads(T("JSON.stringify([%s,[].map.call(document.querySelectorAll('#hd-kq .m-hd-kq-doan a'),function(a){return a.textContent}),"
                          "document.getElementById('hd-ml').hidden,document.getElementById('hd-dem').textContent])" % KQ))
        self.assertEqual((kq[0], kq[2], kq[3]), (['hoi-dap'], True, 'Có 1 bài khớp.'), kq)
        self.assertTrue(len(kq[1]) == 2 and all('Quên mật khẩu' in x for x in kq[1]), kq)
        self.do('#hm-man', 'kết quả tìm của màn Hướng dẫn', CAM_HD)
        T("document.querySelectorAll('#hd-kq .m-hd-kq-doan a')[1].click()")
        self.cho(CHI % 'hoi-dap' + "&&document.activeElement.tagName==='H3'")
        self.assertIn('Quên mật khẩu tài khoản', T("document.activeElement.textContent"))
        self.assertGreater(T("document.getElementById('hm-man').scrollTop"), 100)            # đã cuộn tới mục con, không đứng ở đầu bài
        T("location.hash='#/man/huong-dan'")
        self.cho(DS + "&&document.getElementById('hd-o').value==='quen mat khau'&&%s.join()==='hoi-dap'" % KQ)      # về danh sách: chữ đang tìm và kết quả còn nguyên
        T(GO % "'duyet'")
        kq = T(KQ)
        self.assertTrue('gui-duyet' in kq and not set(kq) & set(HD_SEP), kq)
        self.assertEqual(kq[0], 'gui-duyet', kq)                                      # bài khớp ngay ở tên đứng trước bài chỉ khớp trong nội dung
        T(GO % "'syncthing'")
        self.assertEqual(T(KQ), ['bao-mat', 'tu-ngu'])
        T("document.querySelector('#hd-kq [data-ma=bao-mat]>a').click()")
        self.cho(CHI % 'bao-mat')
        self.assertGreaterEqual(T("document.querySelectorAll('#hd-bao-mat details.m-hd-kt[open]').length"), 1)
        T("location.hash='#/man/huong-dan'")
        self.cho(DS)
        self.assertEqual(T("document.querySelectorAll('details.m-hd-kt[open]').length"), 0)      # rời bài: lớp Kỹ thuật đóng lại
        T(GO % "'zzzz'")
        self.assertEqual(T("[document.getElementById('hd-rong').hidden,document.getElementById('hd-kq').hidden,document.querySelector('#hd-rong a').getAttribute('href')]"),
                         [False, True, '#/man/huong-dan/gop-y'])                           # không thấy: mời góp ý cho người điều hành
        self.do('#hm-man', 'màn Hướng dẫn khi tìm không thấy', CAM_HD)
        T("document.getElementById('hd-o').focus();document.getElementById('hd-o').dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true,cancelable:true}))")
        self.assertEqual(T("[document.getElementById('hd-o').value,document.getElementById('hd-rong').hidden,document.getElementById('hd-ml').hidden,"
                           "document.getElementById('hm-man').hidden]"), ['', True, False, False])      # Esc trong ô tìm: xoá chữ tìm, màn vẫn mở
        # dấu ? nhỏ của một khối mở thẳng mục của khối đó; mục đặt tên file đang ẩn thì tới mục gửi file cho công ty
        T("location.hash='#/man/huong-dan/tim'")
        self.cho(CHI % 'tim')
        self.assertTrue(T("document.getElementById('hd-ten-chuan').hidden"))
        T("location.hash='#/man/huong-dan/ten-chuan'")
        self.cho(CHI % 'bo-file')
        # B52: bảng hướng dẫn tên chuẩn về rồi thì mục hiện: mã | nghĩa | ví dụ | Chép mẫu, ba ví dụ sai kèm cách viết đúng
        self.dat({'ten_chuan': TEN_CHUAN})
        self.cho("!document.getElementById('hd-ten-chuan').hidden&&document.querySelectorAll('#hd-tc tbody tr').length===3")
        T("location.hash='#/man/huong-dan/ten-file'")                              # đường dẫn của màn Trợ giúp cũ vẫn tới đúng mục
        self.cho("document.querySelectorAll('#hd-tc tbody tr').length===3&&" + CHI % 'ten-chuan')
        self.assertEqual(json.loads(T("JSON.stringify([].map.call(document.querySelectorAll('#hd-tc tbody tr'),function(r){return[].map.call(r.cells,function(c){return c.textContent})}))")),
                         [[x['ma'], x['ten'], x['vi_du'], 'Chép mẫu'] for x in TEN_CHUAN['loai']])
        chu = self.do('#hm-man', 'màn Hướng dẫn có bảng tên chuẩn', CAM_HD)
        for x in (TEN_CHUAN['doi_tac'], TEN_CHUAN['ngay'], 'Sai: hop dong thep tuan phat (thiếu ngày, có dấu cách). Đúng: HD_ThepTuanPhat_2026-11-05',
                  'Sai: HD_ThepTuanPhat_05-11-2026 (ngày viết ngược)', 'Sai: HD_2026-11-05 (thiếu tên khách)'):
            self.assertIn(x, chu)
        T("navigator.clipboard.writeText=function(c){window.__chep=c;return Promise.resolve()};document.querySelectorAll('#hd-tc [data-lam=chep]')[1].click()")
        self.cho("window.__chep==='BG_KhachB_2026-12-01'&&document.getElementById('bv-bao').textContent.indexOf('Đã chép mẫu BG_KhachB_2026-12-01')===0")
        self.dat({'ten_chuan': TEN_CHUAN, 'ten_chuan_hien': False})                 # B56: công ty tắt tên chuẩn thì mục này thôi hiện, dù bảng còn trên máy
        self.cho("!document.querySelector('#hd-ml [data-ma=ten-chuan]')&&" + CHI % 'bo-file')

        # --- màn Kỹ năng (B78 làm gọn): một dòng tóm tắt, năm thẻ, chỉ thẻ đang chọn; mỗi kỹ năng một dòng, bấm mở chi tiết ---
        self.dat({'ky_nang': KY_NANG})
        T("location.hash='#/man/ky-nang'")
        self.cho("document.querySelectorAll('#kn-noi details[data-ct]').length===1")
        THE = "JSON.stringify([].map.call(document.querySelectorAll('.m-kn-the [role=tab]'),function(b){return b.textContent}))"
        self.assertEqual(json.loads(T(THE)), ['Của tôi (1)', 'Kho kỹ năng công ty (1)', 'Công ty (1)', 'Theo việc (1)', 'Thêm'])
        self.assertEqual(T("document.querySelector('.m-kn-the [aria-selected=true]').id"), 'kn-t-toi')          # mặc định Của tôi
        self.assertTrue(T("document.getElementById('kn-p-them').hidden&&!document.getElementById('kn-them').hidden"))   # khối Thêm chỉ ở thẻ Thêm
        self.assertEqual(T("document.querySelectorAll('#kn-canh').length"), 0)                                 # bỏ bản đồ đầu màn
        self.assertEqual((T("document.querySelectorAll('#bd-sao').length"), T("document.querySelectorAll('#bd-hat').length")), (1, 1))
        self.assertEqual(T("document.querySelector('#kn-noi details[data-ct] summary').innerText.replace(/\\s+/g,' ')"), 'Viết thư nhắc nợ <b> Đang bật')
        T("document.querySelector('#kn-noi details[data-ct] summary').click()")
        BTN = "JSON.stringify([].map.call(document.querySelectorAll('#kn-noi button'),function(b){return b.textContent+':'+b.dataset.ma}))"
        self.assertEqual(json.loads(T(BTN)), ['Tắt:nhac-no', 'Đề xuất cho công ty:nhac-no', 'Xoá:nhac-no'])
        self.assertEqual(T("document.querySelectorAll('#kn-noi b').length"), 0)     # tên kỹ năng là dữ liệu, không thành thẻ HTML
        self.do('#hm-man', 'Kỹ năng có dữ liệu')
        T("document.getElementById('kn-t-cong-ty').click()")
        self.assertIn('Soạn báo giá', T("document.querySelector('#kn-noi .m-kn-ct summary').innerText"))        # ít mục thì nhóm mở sẵn
        self.assertIn('Luôn bật', T("document.querySelector('#kn-noi .m-kn-ct summary').innerText"))
        T("document.getElementById('kn-t-vai').click()")
        self.assertIn('Đối chiếu phiếu cân', T("document.getElementById('kn-noi').innerText"))
        T("document.getElementById('kn-t-kho').click()")
        T("document.querySelector('#kn-noi [data-nhom=\"tv:goi-y\"]').click()")        # B81: gợi ý theo vai nằm trong nhóm Hợp với việc của bạn, gập sẵn
        self.assertEqual([b for b in json.loads(T(BTN)) if b.startswith('Cài')], ['Cài:ra-hop-dong'])
        self.assertIn('Hợp với bạn vì: bạn hay làm hợp đồng', T("document.getElementById('kn-noi').innerText"))
        T("document.getElementById('kn-t-them').click()")
        self.assertTrue(T("!document.getElementById('kn-p-them').hidden&&document.getElementById('kn-noi').hidden"))
        self.assertIn('Thả một thư mục chứa nhiều kỹ năng, hoặc chọn nhiều thư mục cùng lúc. Không cần nén zip.', T("document.getElementById('kn-p-them').innerText"))

        # --- B76: quy tắc công ty đứng đầu thẻ Công ty; mỗi mục ghi tác dụng, tầng, bản, ai duyệt; kỹ năng của tôi có ba bước kèm trạng thái; thư viện rỗng thì nói rõ ---
        self.dat({'ky_nang': {'tong': 3, 'kho': [], 'luat': [
            {'ma': 'q', 'ten': 'Trung thực số liệu', 'mo_ta': 'Không bịa số. Dùng cho mọi việc.', 'nguon': 'quy-tac', 'bat': True, 'tang': 'Quy tắc công ty', 'phien_ban': 1,
             'nguoi_duyet': 'người điều hành', 'luc': 1765000000, 'cap_nhat': 0}], 'dang': [
            {'ma': 'v', 'ten': 'Kiểm phiếu', 'mo_ta': 'Kiểm phiếu thu chi.', 'nguon': 'vai', 'bat': True, 'tang': 'Theo việc: vai ke-toan', 'phien_ban': 2,
             'nguoi_duyet': 'người điều hành', 'luc': 1765000000, 'cap_nhat': int(time.time())},
            {'ma': 'toi/a', 'ten': 'Nhắc nợ', 'mo_ta': '', 'nguon': 'toi', 'bat': True, 'ban': 2, 'dx': {'tt': 'cho', 'tang': '', 'phien_ban': 0}},
            {'ma': 'toi/b', 'ten': 'Báo giá <b>', 'mo_ta': '', 'nguon': 'toi', 'bat': False, 'ban': 1, 'dx': {'tt': 'duyet', 'tang': 'Công ty', 'phien_ban': 3}},
            {'ma': 'toi/c', 'ten': 'Ghi chú', 'mo_ta': '', 'nguon': 'toi', 'bat': True, 'ban': 1, 'dx': None}]}})
        T("document.getElementById('kn-t-toi').click()")
        self.cho("document.querySelectorAll('#kn-noi details[data-ct]').length===3")
        MO = "document.querySelectorAll('#kn-noi details[data-ct]').forEach(function(d){d.open=true})"
        T(MO)
        chu = T("document.getElementById('kn-noi').innerText")
        for x in ('Bản 2 của bạn.', 'Công ty đã nhận, chờ sếp duyệt.', 'Công ty đã nhận và đã phát bản 3, tầng Công ty. Các bàn tự nhận.', 'Chưa gửi. Muốn cả công ty dùng'):
            self.assertIn(x, chu)
        self.assertEqual(json.loads(T(BTN)), ['Tắt:toi/a', 'Xoá:toi/a', 'Bật:toi/b', 'Xoá:toi/b', 'Tắt:toi/c', 'Đề xuất cho công ty:toi/c', 'Xoá:toi/c'])   # đã gửi rồi thì thôi nút đề xuất
        self.assertEqual(json.loads(T("JSON.stringify([].map.call(document.querySelectorAll('#kn-noi .m-kn-tb li:last-child'),function(x){return x.className}))")), ['cho', 'xong', ''])
        self.assertEqual(T("document.querySelectorAll('#kn-noi b').length"), 0)
        self.do('#hm-man', 'Kỹ năng B76')
        T("document.getElementById('kn-t-cong-ty').click()")
        T(MO)
        chu = T("document.getElementById('kn-noi').innerText")
        for x in ('Quy tắc công ty', 'Luôn theo', 'Không bịa số.', 'Tầng: Quy tắc công ty. Bản 1, người điều hành duyệt'):
            self.assertIn(x, chu)
        self.assertNotIn('Dùng cho mọi việc.', chu)                                 # tác dụng chỉ một dòng: câu đầu của mô tả
        T("document.getElementById('kn-t-vai').click()")
        self.assertIn('ke-toan', T("document.querySelector('#kn-noi .m-kn-mo').textContent"))     # nhóm theo vai
        T(MO)
        chu = T("document.getElementById('kn-noi').innerText")
        for x in ('Tầng: Theo việc: vai ke-toan. Bản 2, người điều hành duyệt ngày 06/12/2025.', 'Vừa cập nhật lên bản 2.'):
            self.assertIn(x, chu)
        self.dat({'ky_nang': {'dang': [], 'kho': [], 'luat': [], 'tong': 0}})
        T("document.getElementById('kn-t-cong-ty').click()")
        self.cho("document.querySelector('#kn-noi p').textContent==='Công ty chưa đưa kỹ năng nào lên.'&&!document.getElementById('kn-them').hidden")
        T("document.getElementById('kn-t-kho').click()")
        self.assertIn('Kho chưa có kỹ năng nào. Cách thêm:', T("document.getElementById('kn-noi').innerText"))
        self.do('#hm-man', 'Kỹ năng B76, thư viện rỗng')

        # --- tắt hiệu ứng trong nút Thêm: trang đứng yên; bật lại thì chạy ---
        T("location.hash='#/'")
        self.cho("document.querySelector('#hm-chinh>div').dataset.chuyenDong==='chay'")
        T("document.getElementById('bv-them').click();document.querySelector('#bv-them-bang [data-lam=hieu-ung]').click()")
        self.cho("document.getElementById('bv').classList.contains('tinh')&&document.querySelector('#hm-chinh>div').dataset.chuyenDong!=='chay'")
        T("document.getElementById('bv-them').click();document.querySelector('#bv-them-bang [data-lam=hieu-ung]').click()")
        self.cho("!document.getElementById('bv').classList.contains('tinh')&&document.querySelector('#hm-chinh>div').dataset.chuyenDong==='chay'")

        # --- B53: chữ to hơn trong nút Thêm: phóng cả trang, nhớ theo máy; bấm lần nữa thì về cỡ thường ---
        T("document.getElementById('bv-them').click();document.querySelector('#bv-them-bang [data-lam=chu-to]').click()")
        self.assertTrue(T("document.getElementById('bv').classList.contains('chu-to')&&localStorage.getItem('bv-chu-to')==='1'&&+getComputedStyle(document.getElementById('bv')).zoom===1.15"))
        self.do('#bv', 'chữ to hơn')
        T("document.getElementById('bv-them').click()")
        self.assertEqual(T("document.querySelector('#bv-them-bang [data-lam=chu-to]').textContent"), 'Chữ cỡ thường')
        T("document.querySelector('#bv-them-bang [data-lam=chu-to]').click()")
        self.assertFalse(T("document.getElementById('bv').classList.contains('chu-to')"))

        # --- mất kết nối: chip xám, không băng đỏ; quá 30 phút mới có một dòng nhờ báo người điều hành ---
        self.dat({'noi': {'tt': 'mat'}, 'tuoi': 600})
        self.assertEqual(T("document.getElementById('bv-noi-chu').textContent"), 'Đang kết nối lại…')
        self.assertTrue(T("document.getElementById('bv-lau').hidden"))
        self.dat({'noi': {'tt': 'mat'}, 'tuoi': 4000})
        self.assertFalse(T("document.getElementById('bv-lau').hidden"))
        self.assertIn('Báo người điều hành giúp em', T("document.getElementById('bv-lau').textContent"))

        # --- màn Chuẩn bị máy: Drive sai tài khoản hay trợ lý chưa đăng nhập thì chặn trang chính, vẽ đúng câu Bàn Việc trên máy gửi, không có nút bỏ qua ---
        self.dat({'lo_drive': DRIVE_SAI, 'claude': dict(TL_CHUA, nhac='Claude chưa đăng nhập: trợ lý tạm nghỉ. Bấm Đăng nhập Claude để bật lại.')})
        self.cho("document.querySelector('#hm-chinh .m-cai')")
        chu = self.do('#hm-chinh', 'Chuẩn bị máy')
        self.assertIn(CAU_BLS, chu)
        # B53: trang tự kiểm lại (không bắt bấm Kiểm tra lại); mỗi bước đang chờ có hình chỉ đúng chỗ bấm; câu của máy gọi trợ lý khớp chữ trên nút
        self.assertIn('Bàn Việc tự kiểm lại sau mỗi vài giây', chu)
        self.assertIn('Trợ lý chưa đăng nhập: trợ lý tạm nghỉ. Bấm Đăng nhập trợ lý để bật lại.', chu)
        hinh = json.loads(T("JSON.stringify([].map.call(document.querySelectorAll('#hm-chinh .m-cai-hinh'),function(f){return[f.querySelectorAll('svg .dich').length,f.querySelector('figcaption').textContent]}))"))
        self.assertEqual([h[0] for h in hinh], [1, 1], hinh)
        self.assertIn('bấm ảnh đại diện ở góc phải trên của Google Drive', hinh[0][1])
        self.assertIn('bấm nút Authorize', hinh[1][1])
        nut = json.loads(T("JSON.stringify([].map.call(document.querySelectorAll('#hm-chinh button'),function(b){return b.textContent}))"))
        self.assertEqual(nut, ['Kiểm tra lại', 'Mở Google Drive để đăng nhập', 'Đăng nhập trợ lý'], nut)
        self.assertEqual(json.loads(T("JSON.stringify([].map.call(document.querySelectorAll('#bd-sao .bd-nut'),function(n){return n.classList.contains('xong')}))")), [False, False, True])   # B63: máy chưa báo bước 3 thì vòng 3 coi như xong
        self.assertTrue(T("document.getElementById('bv-hoi').hidden&&document.getElementById('bv-them-o').hidden"))
        T("location.hash='#/man/viec'")                                             # đang bị chặn thì không mở được màn nào khác
        self.assertTrue(T("new Promise(function(r){setTimeout(function(){r(document.getElementById('hm-man').hidden)},150)})"))
        # B56: riêng màn Hướng dẫn mở được cả khi đang chặn (chữ "Xem hướng dẫn"), tới thẳng mục Lần đầu; nút về ghi "Quay lại" và về đúng màn Chuẩn bị máy
        self.assertEqual(T("document.querySelector('#hm-chinh .m-cai a.bv-lien').getAttribute('href')"), '#/man/huong-dan/lan-dau')
        self.assertEqual(T("document.querySelectorAll('#hm-chinh .m-cai a.bv-lien')[1].textContent"), 'Công ty thấy gì ở máy tôi?')    # B61; B66 đổi chữ theo tên mục
        self.assertEqual(T("document.querySelectorAll('#hm-chinh .m-cai a.bv-lien')[1].getAttribute('href')"), '#/man/huong-dan/bao-mat')
        T("document.querySelector('#hm-chinh .m-cai a.bv-lien').click()")
        self.cho("document.getElementById('hm-ve-chu').textContent==='Quay lại'&&" + CHI % 'lan-dau')
        self.do('#hm-man', 'màn Hướng dẫn mở từ Chuẩn bị máy', CAM_HD)
        T("document.querySelector('#hm-man [data-hm-ve]').click()")
        self.cho("document.getElementById('hm-man').hidden&&document.querySelector('#hm-chinh .m-cai')")
        self.dat({'lo_drive': dict(DRIVE_SAI, tt='san-sang'), 'claude': TL_CHUA})   # mới xong một bước: vẫn chặn
        self.assertEqual(json.loads(T("JSON.stringify([].map.call(document.querySelectorAll('#hm-chinh .m-cai #bd-sao .bd-nut'),function(n){return n.classList.contains('xong')}))")), [True, False, True])   # vòng Drive đã sáng xanh
        self.assertEqual(T("document.querySelectorAll('#hm-chinh .m-cai-hinh').length"), 1)       # bước đã xong thì hình của nó cũng thôi
        self.dat({'lo_drive': dict(DRIVE_SAI, tt='san-sang'), 'claude': dict(TL_CHUA, buoc='san-sang')})
        # B53: xong cả hai: lời chào ngắn (hai vòng đều sáng), rồi trang chính tự mở. Một biểu thức, vì lời chào chỉ đứng 2,6 giây
        self.cho("(function(){var c=document.querySelector('#hm-chinh .m-cai .m-cai-chao'),n=document.querySelectorAll('#hm-chinh .m-cai #bd-sao .bd-nut.xong');"
                 "return !!c&&c.textContent.indexOf('Máy đã sẵn sàng')>=0&&n.length===3})()")
        self.cho("document.querySelector('#hm-chinh .m-chinh:not(.m-cai)')&&!document.getElementById('bv-hoi').hidden")

        self.assertEqual(td.loi, [])
        self.assertEqual(T("HM.loi.length"), 0)


if __name__ == '__main__':
    unittest.main()
