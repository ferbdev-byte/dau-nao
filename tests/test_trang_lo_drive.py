# -*- coding: utf-8 -*-
"""Trang Bàn Việc và hướng dẫn nhân sự cho luồng Trạm tự lo Google Drive (specs 005, nhóm W3: T012).

Trang đọc khoá `lo_drive` của /api/state theo hợp đồng `contracts/tram-api-lo-drive.md` (bảng trạng thái, bốn lệnh) và vẽ thẻ
"Chuẩn bị máy làm việc", chữ Drive ở chân màn hình và năm chỗ chỉ nơi để file. Kiểm trên `van-phong/ban-viec.html` đã dựng:
một phần đọc thẳng mã trang, một phần chạy mã trang bằng Node với DOM và fetch giả (không trình duyệt, không mạng; máy không có Node
thì phần đó bỏ qua). Hướng dẫn nhân sự kiểm trong `docs/HUONG-DAN-DRIVE-CHUAN-BI.md` mục "Nhân sự (một lần)"."""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRANG = os.path.join(GOC, 'van-phong', 'ban-viec.html')
HUONG_DAN = os.path.join(GOC, 'docs', 'HUONG-DAN-DRIVE-CHUAN-BI.md')
BUILD = os.path.join(GOC, 'van-phong', 'src', 'build.py')
NODE = shutil.which('node')                             # chạy đúng đường dẫn tìm được (Windows có thể chỉ có node.cmd)
LENH = ('thu-lai', 'mo-google-drive', 'mo-trang-ban', 'mo-thu-muc', 'tao-gmail')
DONG = ('Google Drive trên máy', 'Thư mục bàn trong Drive của tôi', 'Thư mục bàn trên máy')
NOI_LAM = 'G:\\My Drive\\Mẫu & Co\\1_DangLam'          # có "&" để thấy trang thoát chữ
NOI_LAM_ESC = 'G:\\My Drive\\NhanvienD &amp; Co\\1_DangLam'


def doc(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


def ma_trang():
    """Mã ui.js trong trang đã dựng: khối <script> cuối cùng (build.py: canh.js rồi ui.js)."""
    ds = re.findall(r'<script>\n(.*?)</script>', doc(TRANG), re.S)
    return ds[-1]


def ld(buoc, tt, dong, nut=None, nut_phu=None, thu_lai=False, dang_chay=False, noi_lam='', theo=''):
    """Một giá trị lo_drive đúng dạng hợp đồng mục 1."""
    return {'tt': tt, 'buoc': buoc, 'dang_chay': dang_chay, 'dong': [{'ten': t, 'tt': d[0], 'cau': d[1]} for t, d in zip(DONG, dong)],
            'nut': nut, 'nut_phu': nut_phu, 'thu_lai': thu_lai, 'ten_ban': 'NhanvienD', 'noi_lam': noi_lam, 'theo': theo}


LOI_CAI = ld('loi-cai', 'chua', [('loi', 'Chưa cài được Google Drive: máy cần người có quyền quản trị bấm Có ở hộp của Windows.'), ('chua', ''), ('chua', '')], thu_lai=True)
CHO_LOI_TAT = ld('cho-loi-tat', 'dang', [('xong', 'Google Drive đã đăng nhập.'), ('cho', 'Bấm Mở trang thư mục bàn <b>x</b> rồi thêm lối tắt.'), ('dang', 'Chờ thư mục hiện trên máy.')],
                 nut={'lenh': 'mo-trang-ban', 'nhan': 'Mở trang thư mục bàn'})
CHUA_THAY = ld('chua-thay', 'chua-thay', [('xong', ''), ('loi', 'Chưa thấy thư mục bàn NhanvienD trên ổ Google Drive.'), ('loi', 'Chưa thấy.')],
               nut={'lenh': 'mo-trang-ban', 'nhan': 'Mở trang thư mục bàn'}, nut_phu={'lenh': 'mo-google-drive', 'nhan': 'Mở Google Drive'}, thu_lai=True)
SAN_SANG = ld('san-sang', 'san-sang', [('xong', ''), ('xong', ''), ('xong', 'Sẵn sàng làm việc.')], nut={'lenh': 'mo-thu-muc', 'nhan': 'Mở thư mục của tôi'},
              noi_lam=NOI_LAM, theo='ma')
SAN_SANG_TEN = dict(SAN_SANG, theo='ten')
HO = [{'ma': 'HS-001', 'ten': 'Hợp đồng khách A', 'kieu': 'duyet', 'tep': [], 'duyet': [], 'doi': [], 'goi': None}]


def trang_thai(lo_drive, ho=None):
    return {'name': 'Công ty mẫu', 'tram': {'giao_dien': 'moi', 'khoa': {'can': False}, 'ten': 'NhanvienD', 'nguoi_dung': 'NhanvienD', 'phien_ban': 63, 'noi': {'tt': 'noi'},
                                           'ho_so': {'ho': ho or [], 'le': [], 'ke': [], 'nhac': [], 'co_drive': True}, 'lo_drive': lo_drive}}


# Chạy ui.js trong Node: DOM giả đủ cho các hàm vẽ, fetch giả trả trạng thái của kịch bản và ghi lại mọi lời gọi.
CHAY = r"""
const fs = require('fs'), vm = require('vm');
const src = fs.readFileSync(process.argv[2], 'utf8'), kich = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const els = {}, nghe = {}, goi = [], chup = {}; let tick = null, cur = kich.dau;
function mk() { const cl = new Set(); return { innerHTML: '', textContent: '', className: '', hidden: false, value: '', disabled: false, dataset: {}, style: {}, childElementCount: 0, scrollTop: 0, scrollHeight: 0, offsetWidth: 400,
  classList: { add: (c) => cl.add(c), remove: (c) => cl.delete(c), toggle: (c, b) => { const v = b === undefined ? !cl.has(c) : !!b; if (v) cl.add(c); else cl.delete(c); return v; }, contains: (c) => cl.has(c) },
  setAttribute() {}, removeAttribute() {}, getAttribute() { return null; }, addEventListener() {}, querySelector() { return null; }, querySelectorAll() { return []; },
  insertAdjacentHTML(k, h) { this.innerHTML += h; }, focus() {}, blur() {}, click() {}, getBoundingClientRect() { return { top: 0, bottom: 0, left: 0, right: 0 }; } }; }
const $ = (s) => (/^#[\w-]+$/.test(s) ? els[s] || (els[s] = mk()) : null);
global.window = global;
global.document = { querySelector: $, querySelectorAll: () => [], addEventListener: (k, f) => { (nghe[k] = nghe[k] || []).push(f); }, body: mk(), documentElement: mk(), activeElement: null, title: '' };
global.addEventListener = () => {}; global.innerWidth = 1366; global.innerHeight = 768;
global.location = { replace: (u) => goi.push(['replace', u]), assign: (u) => goi.push(['assign', u]) };
global.sessionStorage = { removeItem() {} }; global.confirm = () => false;
global.setTimeout = () => 0; global.clearTimeout = () => {}; global.setInterval = (f) => { tick = f; return 1; }; global.clearInterval = () => {};
global.fetch = async (u, o) => { goi.push([u, o && o.body !== undefined ? String(o.body) : null]); const j = u === '/api/state' ? JSON.parse(JSON.stringify(cur)) : { ok: true }; return { json: async () => j }; };
const doi = async () => { for (let i = 0; i < 4; i++) await new Promise((r) => setImmediate(r)); };
async function bam(sel, ds) { const b = { dataset: ds || {}, disabled: false }, e = { target: { closest: (s) => (s === sel ? b : null) } }; for (const f of nghe.click || []) await f(e); await doi(); }
(async () => {
  vm.runInThisContext(src); await doi();
  for (const b of kich.buoc) {
    if (b.lam === 'tai') { cur = b.state; await tick(); await doi(); }
    else if (b.lam === 'bam') await bam(b.sel, b.ds);
    else if (b.lam === 'chup') chup[b.ten] = { nay: $('#m-nay').innerHTML, dau: $('#m-dau').innerHTML, hs: $('#m-hs').innerHTML, may: $('#may-cuoi').innerHTML, dr: $('#tt-dr').textContent, cham: $('#cham-dr').className };
  }
  process.stdout.write(JSON.stringify({ chup, goi }));
})().catch((e) => { process.stdout.write(JSON.stringify({ loi: String((e && e.stack) || e) })); process.exitCode = 1; });
"""


def tai(state):
    return {'lam': 'tai', 'state': state}


def chup(ten):
    return {'lam': 'chup', 'ten': ten}


def man(m):
    return {'lam': 'bam', 'sel': '[data-man]', 'ds': {'man': m}}


def bam_ld(lenh):
    return {'lam': 'bam', 'sel': '[data-ld]', 'ds': {'ld': lenh}}


class TrangLoDriveMa(unittest.TestCase):
    """Đọc thẳng mã trang đã dựng: những gì phải có dù không chạy được Node."""

    def test_trang_khop_voi_src(self):
        spec = importlib.util.spec_from_file_location('build_ban_viec', BUILD)
        b = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(b)
        self.assertEqual(doc(TRANG).replace('\r\n', '\n'), b.build_ban(), 'ban-viec.html không khớp src: chạy python van-phong/src/build.py')

    def test_the_doc_lo_drive_va_gui_dung_mot_khoa(self):
        js = ma_trang()
        self.assertIn('Chuẩn bị máy làm việc', js)
        self.assertIn('lo_drive', js)
        for k in ('nut_phu', 'thu_lai', 'noi_lam', 'theo', 'dong'):
            self.assertRegex(js, r'\.' + k + r'\b')
        self.assertRegex(js, r"post\('/api/lo-drive', \{ lenh(: [\w.]+)? \}\)")        # thân lệnh chỉ có khoá lenh
        self.assertEqual(len(re.findall(r'/api/lo-drive', js)), 1)
        for l in LENH:
            self.assertIn("'" + l + "'", js)
        self.assertRegex(js, r'(esc|cauLd)\([\w.]*\.cau\)')                              # lời của Trạm hiện qua esc (014: cauLd thoát từng phần, kiểm ở test_trang_moi_de_hieu)
        self.assertRegex(js, r'esc\([\w.]*\.nhan\)')
        self.assertRegex(js, r'esc\(([\w.]*noi_lam|noiLam\(\)|nl)\)')

    def test_dong_cho_to_mau_can_lam(self):
        """Review W2 NS7: dòng 'cho' tô màu như dòng cần làm ('loi'), không như dòng đang chạy."""
        css = re.search(r'<style>\n(.*?)</style>', doc(TRANG), re.S).group(1)
        m = re.search(r'([^{}]*)\{color:var\(--cam\)\}', css[css.index('.lo-dr'):])
        self.assertTrue(m and '.lo-dr li.cho .ld-dau' in m.group(1) and '.lo-dr li.loi .ld-dau' in m.group(1), m and m.group(1))
        self.assertNotRegex(css, r'li\.cho \.ld-dau[^{]*\{color:var\(--xanh2\)')

    def test_bon_chu_drive_o_chan_man_hinh(self):
        js = ma_trang()
        for c in ('Drive: chưa chuẩn bị', 'Drive: đang chuẩn bị', 'Drive: chưa thấy thư mục bàn', 'Drive: sẵn sàng'):
            self.assertIn(c, js)
        self.assertIn('Drive: máy chủ đã gửi', js)                                       # lo_drive null: giữ chữ cũ

    def test_tep_lon_chi_doi_cach_goi_ten(self):
        js = ma_trang()
        self.assertIn('Lưu thẳng file vào thư mục làm việc, máy tự đưa về máy chủ.', js)             # chưa Sẵn sàng: như cũ
        self.assertIn('Lưu thẳng file vào thư mục đồng bộ với máy chủ, máy tự đưa về máy chủ.', js)  # Sẵn sàng: chỉ đổi tên gọi (analyze F6)


def co_chu(css, chon):
    """Cỡ chữ (px) mà luật cuối cùng có bộ chọn `chon` đặt; None khi không luật nào đặt."""
    co = None
    for sel, than in re.findall(r'([^{}]+)\{([^{}]*)\}', css):
        m = re.search(r'font-size:\s*(\d+)px', than)
        if m and chon in [s.strip() for s in sel.split(',')]:
            co = int(m.group(1))
    return co


class TrangGmailCoChu(unittest.TestCase):
    """B16 PR-2 N2 (QĐ-25, research R19, contracts/ban-viec-gmail.md mục 6): Gmail trên thẻ "Tài khoản Google của bạn" chữ lớn 20-22px;
    dạng thu gọn giữ 16px. Kiểm cả src lẫn trang đã dựng."""

    def test_gmail_chu_lon_thu_gon_giu_16(self):
        src = doc(os.path.join(GOC, 'van-phong', 'src', 'ban-moi', 'kieu.css'))
        dung = re.search(r'<style>\n(.*?)</style>', doc(TRANG), re.S).group(1)
        for ten, css in (('src', src), ('ban-viec.html', dung)):
            self.assertTrue(20 <= (co_chu(css, '.tk-g .tk-mail b') or 0) <= 22, ten)
            self.assertEqual(co_chu(css, '.tk-g.gon b'), 16, ten)


@unittest.skipUnless(NODE, 'máy không có Node')
class TrangLoDriveChay(unittest.TestCase):
    """Chạy mã trang với DOM và fetch giả theo từng kịch bản."""

    def chay(self, dau, *buoc):
        with tempfile.TemporaryDirectory() as tam:
            p_js, p_ma, p_kich = (os.path.join(tam, t) for t in ('chay.js', 'ui.js', 'kich.json'))
            for p, s in ((p_js, CHAY), (p_ma, ma_trang()), (p_kich, json.dumps({'dau': dau, 'buoc': list(buoc)}, ensure_ascii=False))):
                with open(p, 'w', encoding='utf-8') as f:
                    f.write(s)
            r = subprocess.run([NODE, p_js, p_ma, p_kich], capture_output=True, timeout=60)
        ra = r.stdout.decode('utf-8', 'replace')
        self.assertEqual(r.returncode, 0, ra + r.stderr.decode('utf-8', 'replace'))
        return json.loads(ra)

    def test_the_ba_dong_dung_thu_tu_loi_qua_esc(self):
        kq = self.chay(trang_thai(CHO_LOI_TAT), chup('a'))['chup']['a']
        nay = kq['nay']
        self.assertIn('Chuẩn bị máy làm việc', nay)
        vi = [nay.find(t) for t in DONG]
        self.assertTrue(all(v >= 0 for v in vi) and vi == sorted(vi), vi)
        self.assertIn('Bấm Mở trang thư mục bàn &lt;b&gt;x&lt;/b&gt; rồi thêm lối tắt.', nay)
        self.assertNotIn('<b>x</b>', nay)
        self.assertIn('data-ld="mo-trang-ban"', nay)
        self.assertIn('Mở trang thư mục bàn', nay)
        self.assertNotIn('Chưa có hồ sơ nào', nay)                                       # thẻ thay thẻ trống khi chưa có hồ sơ
        self.assertNotIn('Thử lại', nay)
        self.assertEqual(kq['dr'], 'Drive: đang chuẩn bị')

    def test_nut_phu_va_thu_lai(self):
        nay = self.chay(trang_thai(CHUA_THAY), chup('a'))['chup']['a']['nay']
        for c in ('data-ld="mo-trang-ban"', 'data-ld="mo-google-drive"', 'Mở Google Drive', 'data-ld="thu-lai"', 'Thử lại'):
            self.assertIn(c, nay)
        nay = self.chay(trang_thai(LOI_CAI), chup('a'))['chup']['a']['nay']
        self.assertIn('data-ld="thu-lai"', nay)
        self.assertNotIn('data-ld="mo-', nay)

    def test_lenh_la_khong_ve_khong_gui(self):
        la = dict(CHO_LOI_TAT, nut={'lenh': 'xoa-het', 'nhan': 'Xoá hết'})
        kq = self.chay(trang_thai(la), chup('a'), bam_ld('xoa-het'))
        self.assertNotIn('xoa-het', kq['chup']['a']['nay'])
        self.assertFalse([g for g in kq['goi'] if g[0] == '/api/lo-drive'], kq['goi'])

    def test_bam_nut_gui_chi_khoa_lenh(self):
        kq = self.chay(trang_thai(CHUA_THAY), bam_ld('mo-trang-ban'), bam_ld('mo-google-drive'), bam_ld('thu-lai'))
        gui = [g[1] for g in kq['goi'] if g[0] == '/api/lo-drive']
        self.assertEqual([json.loads(x) for x in gui], [{'lenh': 'mo-trang-ban'}, {'lenh': 'mo-google-drive'}, {'lenh': 'thu-lai'}])

    def test_chu_drive_theo_tt_va_null_giu_chu_cu(self):
        kq = self.chay(trang_thai(LOI_CAI), chup('chua'), tai(trang_thai(CHO_LOI_TAT)), chup('dang'), tai(trang_thai(CHUA_THAY)), chup('thay'),
                       tai(trang_thai(SAN_SANG)), chup('san'), tai(trang_thai(None)), chup('null'))['chup']
        self.assertEqual([kq[k]['dr'] for k in ('chua', 'dang', 'thay', 'san', 'null')],
                         ['Drive: chưa chuẩn bị', 'Drive: đang chuẩn bị', 'Drive: chưa thấy thư mục bàn', 'Drive: sẵn sàng', 'Drive: máy chủ đã gửi'])
        self.assertIn('ok', kq['san']['cham'])
        self.assertNotIn('Chuẩn bị máy làm việc', kq['null']['nay'])
        self.assertIn('Chưa có hồ sơ nào', kq['null']['nay'])

    def test_sang_san_sang_thu_gon_mot_dong_toi_khi_roi_man(self):
        """Analyze E1: thấy tt chuyển sang san-sang thì một dòng "Sẵn sàng làm việc" + nút, giữ qua các lần hỏi trạng thái, mất khi rời Hôm nay."""
        kq = self.chay(trang_thai(CHO_LOI_TAT), tai(trang_thai(SAN_SANG)), chup('s1'), tai(trang_thai(SAN_SANG)), chup('s2'), man('dau'), man('nay'), chup('s3'))['chup']
        for k in ('s1', 's2'):
            self.assertIn('Sẵn sàng làm việc', kq[k]['nay'], k)
            self.assertIn('data-ld="mo-thu-muc"', kq[k]['nay'], k)
            self.assertIn('Mở thư mục của tôi', kq[k]['nay'], k)
            self.assertNotIn('Chuẩn bị máy làm việc', kq[k]['nay'], k)
        self.assertNotIn('Sẵn sàng làm việc', kq['s3']['nay'])
        self.assertNotIn('Chuẩn bị máy làm việc', kq['s3']['nay'])

    def test_mo_trang_luc_da_san_sang_khong_hien_the(self):
        nay = self.chay(trang_thai(SAN_SANG), tai(trang_thai(SAN_SANG)), chup('a'))['chup']['a']['nay']
        self.assertNotIn('Sẵn sàng làm việc', nay)
        self.assertNotIn('Chuẩn bị máy làm việc', nay)
        self.assertIn('Chưa có hồ sơ nào', nay)

    def test_co_ho_so_the_nam_tren_tiep_tuc_cong_viec(self):
        nay = self.chay(trang_thai(CHO_LOI_TAT, HO), chup('a'))['chup']['a']['nay']
        self.assertIn('Tiếp tục công việc', nay)
        self.assertIn('class="holo"', nay)
        self.assertLess(nay.find('Chào'), nay.find('Chuẩn bị máy làm việc'))
        self.assertLess(nay.find('Chuẩn bị máy làm việc'), nay.find('class="holo"'))
        self.assertLess(nay.find('Chuẩn bị máy làm việc'), nay.find('class="dai'))

    def test_san_sang_nam_cho_chi_toi_noi_lam(self):
        kq = self.chay(trang_thai(SAN_SANG), man('dau'), chup('dau'), man('hs'), chup('hs'), man('may'), chup('may'))['chup']
        self.assertIn(NOI_LAM_ESC, kq['dau']['dau'])
        self.assertIn('data-ld="mo-thu-muc"', kq['dau']['dau'])
        self.assertIn('Mở thư mục của tôi', kq['dau']['dau'])
        self.assertNotIn('báo người điều hành', kq['dau']['dau'])                        # theo mã: không cần câu báo
        self.assertIn('Lưu file của hồ sơ vào ' + NOI_LAM_ESC, kq['hs']['hs'])
        may = kq['may']['may']
        self.assertIn('Mở thư mục đồng bộ với máy chủ', may)
        self.assertNotIn('Mở thư mục làm việc', may)
        self.assertIn('không phải nơi làm việc', may)
        self.assertEqual(kq['may']['dr'], 'Drive: sẵn sàng')

    def test_theo_ten_bao_nguoi_dieu_hanh(self):
        dau = self.chay(trang_thai(SAN_SANG_TEN), man('dau'), chup('a'))['chup']['a']['dau']
        self.assertIn('báo người điều hành', dau)

    def test_lo_drive_sai_dang_coi_nhu_khong_co(self):
        """Review W3 NS2: lo_drive không có tt hợp lệ ({}, [], tt lạ) thì trang như bản cũ, không vẽ thẻ rỗng không nút, chữ Drive không lệch thẻ."""
        for ldv in ({}, [], dict(CHO_LOI_TAT, tt='la'), dict(CHO_LOI_TAT, tt=None)):
            kq = self.chay(trang_thai(ldv), chup('a'))['chup']['a']
            self.assertNotIn('Chuẩn bị máy làm việc', kq['nay'], ldv)
            self.assertIn('Chưa có hồ sơ nào', kq['nay'], ldv)
            self.assertEqual(kq['dr'], 'Drive: máy chủ đã gửi', ldv)

    def test_trang_thai_dong_co_chu_cho_trinh_doc_man_hinh(self):
        """Review W3 NS4: mỗi dòng của thẻ có chữ cho trình đọc màn hình, không chỉ có biểu tượng."""
        nay = self.chay(trang_thai(LOI_CAI), chup('a'), tai(trang_thai(CHO_LOI_TAT)), chup('b'))['chup']
        a, b = nay['a']['nay'], nay['b']['nay']
        self.assertEqual(re.findall(r'class="ld-dau" role="img" aria-label="([^"]*)"', a), ['Cần làm', 'Chưa tới', 'Chưa tới'])
        self.assertEqual(re.findall(r'class="ld-dau" role="img" aria-label="([^"]*)"', b), ['Đã xong', 'Cần làm', 'Đang làm'])
        self.assertIn('class="ld-dau" role="img" aria-label="Đang làm"', self.chay(trang_thai(dict(CHO_LOI_TAT, dong=[{'ten': 'x', 'tt': 'dang', 'cau': ''}])), chup('c'))['chup']['c']['nay'])

    def test_dong_cho_la_can_lam(self):
        """Review W2 NS7: tt 'cho' của một dòng là việc người dùng phải tự làm, hợp đồng mục 2 đánh "!": vẽ như 'loi', chữ "Cần làm"."""
        mot = lambda buoc, cau, nut=None: ld(buoc, 'dang', [('cho', cau), ('chua', ''), ('chua', '')], nut=nut)
        hang = {'cho-uac': (mot('cho-uac', 'Windows hỏi quyền cài Google Drive.'), 0),
                'chua-chay': (mot('chua-chay', 'Google Drive trên máy chưa chạy.', {'lenh': 'mo-google-drive', 'nhan': 'Mở Google Drive'}), 0),
                'cho-dang-nhap': (mot('cho-dang-nhap', 'Đăng nhập Google Drive.', {'lenh': 'mo-google-drive', 'nhan': 'Mở Google Drive'}), 0),
                'cho-loi-tat': (CHO_LOI_TAT, 1)}
        for buoc, (ldv, i) in hang.items():
            nay = self.chay(trang_thai(ldv), chup('a'))['chup']['a']['nay']
            li = re.findall(r'<li class="(\w+)"><span class="ld-dau" role="img" aria-label="([^"]*)">(.*?)</span>', nay)
            self.assertEqual(len(li), 3, buoc)
            self.assertEqual(li[i][1], 'Cần làm', buoc)
            self.assertIn('M12 6v8M12 18v.010', li[i][2], buoc)                       # dấu "!" như dòng lỗi, không phải ba chấm
            self.assertNotIn('M6 12h.010', li[i][2], buoc)

    def test_chua_san_sang_hay_null_giu_nhu_cu(self):
        for ldv in (CHO_LOI_TAT, None):
            kq = self.chay(trang_thai(ldv), man('dau'), chup('dau'), man('hs'), chup('hs'), man('may'), chup('may'))['chup']
            self.assertNotIn('data-ld="mo-thu-muc"', kq['dau']['dau'])
            self.assertNotIn('Lưu file của hồ sơ vào', kq['hs']['hs'])
            self.assertIn('Mở thư mục làm việc', kq['may']['may'])
            self.assertNotIn('Mở thư mục đồng bộ với máy chủ', kq['may']['may'])


# Thẻ "Tài khoản Google của bàn" (spec 018, contracts/ban-viec-gmail.md mục 4-5): lời nguyên văn.
HT = 'Trần Thị Mẫu'
GM = 'bls.tranthimau@gmail.com'
TK_TIEU_DE = 'Tài khoản Google của bàn'
TK_NHAC = ('Gmail này phải ĐÚNG Y HỆT tên trên, vì thư mục làm việc trên Google Drive của công ty chỉ chia sẻ cho đúng Gmail này. '
           'Dùng Gmail khác sẽ không thấy thư mục.')
TK_HD = ('Trên trang Google vừa mở, gõ đúng tên người dùng bls.tranthimau (có dấu chấm sau bls).',
         'Đặt mật khẩu của bạn. Bàn Việc không hỏi và không giữ mật khẩu này.',
         'Tạo xong thì quay lại đây bấm Tôi đã tạo xong.')
TK_THIEU = 'Quản trị chưa nhập họ và tên cho bàn này.'
TK_LOI = 'Họ và tên trên bảng nhân sự chưa tạo được Gmail chuẩn. Báo người điều hành.'
TK_KHOA = {'ho_ten': HT, 'gmail': GM, 'gmail_loi': False, 'thieu_ho_ten': False}
CO_GMAIL = dict(CHO_LOI_TAT, **TK_KHOA)
CHUA_THAY_GM = ('Chưa thấy thư mục bàn NhanvienD trên ổ Google Drive. Kiểm hai việc: đã thêm lối tắt vào Drive của tôi chưa; '
                'Google Drive trên máy có đang dùng ' + GM + ' không (đang dùng Gmail khác thì thêm ' + GM + ' làm tài khoản thứ hai, '
                'không cần đăng xuất). Nếu Google Drive trên máy đã dùng đúng ' + GM + ' thì thư mục có thể chưa được chia sẻ, đang chờ quản trị '
                '(thường dưới một giờ, lâu hơn thì báo người điều hành). Bàn Việc tự kiểm lại.')


def chu(h):
    """Chữ người đọc thấy: bỏ thẻ HTML, gộp khoảng trắng (chữ có thể nằm trong <b>, <span>)."""
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h)).replace(' :', ':').strip()


def bam_tk(k):
    return {'lam': 'bam', 'sel': '[data-tk]', 'ds': {'tk': k}}


@unittest.skipUnless(NODE, 'máy không có Node')
class TrangLoDriveGmail(unittest.TestCase):
    """Thẻ "Tài khoản Google của bàn" ngay trên thẻ Chuẩn bị máy làm việc (spec 018 US1, T009)."""

    chay = TrangLoDriveChay.chay                                                         # cùng DOM giả, không chạy lại các bài của lớp kia

    def the_gm(self, nay):
        """Phần thẻ Gmail: từ tiêu đề tới hết section chứa nó."""
        i = nay.find(TK_TIEU_DE)
        self.assertGreaterEqual(i, 0, nay)
        return nay[nay.rfind('<section', 0, i):nay.find('</section>', i)]

    def test_the_day_du_dung_loi_va_nam_tren_the_chuan_bi(self):
        nay = self.chay(trang_thai(CO_GMAIL), chup('a'))['chup']['a']['nay']
        the = self.the_gm(nay)
        c = chu(the)
        self.assertIn('Tên trên bảng nhân sự: ' + HT, c)
        self.assertIn(GM, c)
        self.assertIn(TK_NHAC, c)
        for n in ('Chép', 'Tôi đã có Gmail này', 'Tạo Gmail này'):
            self.assertIn(n, c)
        self.assertNotIn('Gmail khác', c.replace(TK_NHAC, ''))                         # không có câu nào mời dùng Gmail khác
        self.assertNotIn(TK_HD[0], c)                                                    # hướng dẫn tạo chỉ hiện sau khi bấm Tạo Gmail này
        self.assertNotIn('Tôi đã tạo xong', c)
        self.assertIn('data-ld="tao-gmail"', the)
        self.assertLess(nay.find(TK_TIEU_DE), nay.find('Chuẩn bị máy làm việc'))

    def test_tao_gmail_gui_dung_lenh_roi_hien_huong_dan(self):
        kq = self.chay(trang_thai(CO_GMAIL), bam_ld('tao-gmail'), chup('a'))
        gui = [json.loads(g[1]) for g in kq['goi'] if g[0] == '/api/lo-drive']
        self.assertEqual(gui, [{'lenh': 'tao-gmail'}])
        c = chu(self.the_gm(kq['chup']['a']['nay']))
        vi = [c.find(x) for x in TK_HD]
        self.assertTrue(all(v >= 0 for v in vi) and vi == sorted(vi), (vi, c))
        self.assertIn('Tôi đã tạo xong', c)

    def test_da_co_hay_da_tao_xong_thi_thu_gon(self):
        for buoc in ((bam_tk('gon'),), (bam_ld('tao-gmail'), bam_tk('gon'))):
            kq = self.chay(trang_thai(CO_GMAIL), *buoc, chup('a'), tai(trang_thai(CO_GMAIL)), chup('b'))
            self.assertEqual([g for g in kq['goi'] if g[0] == '/api/lo-drive'], [g for g in kq['goi'] if g[0] == '/api/lo-drive' and g[1] == '{"lenh":"tao-gmail"}'])
            for k in ('a', 'b'):                                                         # giữ thu gọn qua các lần hỏi trạng thái
                c = chu(kq['chup'][k]['nay'])
                self.assertIn('Gmail của bàn: ' + GM, c, k)
                self.assertIn('Chép', c, k)
                self.assertNotIn(TK_NHAC, c, k)
                self.assertNotIn('Tạo Gmail này', c, k)
                self.assertNotIn(TK_HD[0], c, k)
                self.assertIn('Chuẩn bị máy làm việc', c, k)

    def test_bam_chep_khong_gui_lenh_khong_vo_trang(self):
        kq = self.chay(trang_thai(CO_GMAIL), bam_tk('chep'), chup('a'))
        self.assertFalse([g for g in kq['goi'] if g[0] == '/api/lo-drive'], kq['goi'])
        self.assertIn(GM, chu(kq['chup']['a']['nay']))

    def test_thieu_ho_ten_va_gmail_loi(self):
        for khoa, cau in (({'ho_ten': '', 'gmail': '', 'gmail_loi': False, 'thieu_ho_ten': True}, TK_THIEU),
                          ({'ho_ten': HT, 'gmail': '', 'gmail_loi': True, 'thieu_ho_ten': False}, TK_LOI)):
            c = chu(self.chay(trang_thai(dict(CHO_LOI_TAT, **khoa)), chup('a'))['chup']['a']['nay'])
            self.assertIn(cau, c, khoa)
            self.assertNotIn('Tạo Gmail này', c, khoa)
            self.assertNotIn('@gmail.com', c, khoa)
            self.assertIn('Chuẩn bị máy làm việc', c, khoa)

    def test_san_sang_hay_khong_co_khoa_thi_khong_hien(self):
        for dau, *buoc in ((trang_thai(dict(SAN_SANG, **TK_KHOA)),), (trang_thai(CO_GMAIL), tai(trang_thai(dict(SAN_SANG, **TK_KHOA))))):
            c = chu(self.chay(dau, *buoc, chup('a'))['chup']['a']['nay'])
            self.assertNotIn(TK_TIEU_DE, c)
            self.assertNotIn(GM, c)
        c = chu(self.chay(trang_thai(CHO_LOI_TAT), chup('a'))['chup']['a']['nay'])      # Bàn Việc bản cũ chưa có bốn khoá: như cũ
        self.assertNotIn(TK_TIEU_DE, c)
        self.assertNotIn(TK_THIEU, c)

    def test_ho_ten_va_gmail_duoc_thoat(self):
        nay = self.chay(trang_thai(dict(CO_GMAIL, ho_ten='Trần <b>NhanvienD</b> & Co', gmail='bls.a<i>@gmail.com')), bam_ld('tao-gmail'), chup('a'))['chup']['a']['nay']
        self.assertIn('Trần &lt;b&gt;NhanvienD&lt;/b&gt; &amp; Co', nay)
        self.assertIn('bls.a&lt;i&gt;@gmail.com', nay)
        self.assertIn('bls.a&lt;i&gt; (có dấu chấm sau bls)', nay)
        self.assertNotIn('<b>NhanvienD</b>', nay)
        self.assertNotIn('<i>@', nay)

    def test_chua_thay_da_ghep_ra_gach_dau_dong_roi_cau_cho_quan_tri(self):
        """L5: câu nối thêm không có ":" hay ";" nên đứng sau các gạch đầu dòng cũ."""
        d = dict(CHUA_THAY, dong=[{'ten': DONG[0], 'tt': 'xong', 'cau': ''}, {'ten': DONG[1], 'tt': 'loi', 'cau': CHUA_THAY_GM}, {'ten': DONG[2], 'tt': 'loi', 'cau': 'Chưa thấy.'}], **TK_KHOA)
        nay = self.chay(trang_thai(d), chup('a'))['chup']['a']['nay']
        m = re.search(r'<ul class="ld-y">(.*?)</ul>(.*?)</span></li>', nay)
        self.assertTrue(m, nay)
        self.assertEqual(len(re.findall(r'<li>', m.group(1))), 2, m.group(1))
        self.assertIn('Google Drive trên máy có đang dùng ' + GM + ' không', m.group(1))
        self.assertTrue(m.group(2).startswith('Nếu Google Drive trên máy đã dùng đúng ' + GM + ' thì thư mục có thể chưa được chia sẻ, đang chờ quản trị'), m.group(2))
        self.assertTrue(m.group(2).endswith('Bàn Việc tự kiểm lại.'), m.group(2))


class TrangLoDriveHuongDan(unittest.TestCase):
    """docs/HUONG-DAN-DRIVE-CHUAN-BI.md mục "Nhân sự (một lần)": đúng ba việc, cú bấm bắt buộc, cách cũ chỉ là dự phòng (FR-020)."""

    def muc(self):
        m = re.search(r'^## Nhân sự \(một lần\)\n(.*?)(?=^## )', doc(HUONG_DAN), re.S | re.M)
        self.assertTrue(m, 'không thấy mục Nhân sự (một lần)')
        return m.group(1)

    def test_dung_ba_viec(self):
        m = self.muc()
        dau = m.split('\n### ')[0]                                                        # phần trước các mục con
        viec = re.findall(r'^(\d+)\. (.*)$', dau, re.M)
        self.assertEqual([v[0] for v in viec], ['1', '2', '3'], viec)
        for (_, cau), can in zip(viec, (r'^\*\*Tải Trạm', r'^\*\*Đăng nhập Trạm', r'^\*\*Đăng nhập Google một lần')):
            self.assertRegex(cau, can)

    def test_cu_bam_bat_buoc_va_dieu_kien(self):
        m = self.muc()
        for c in ('Google LLC', 'Đăng nhập bằng trình duyệt', 'Thêm lối tắt', 'drive_chi_ban', 'giao_dien_moi', 'CHƯA XÁC MINH', 'OAuth'):
            self.assertIn(c, m)

    def test_cach_cu_chi_la_du_phong(self):
        m = self.muc()
        self.assertIn('dự phòng', m)
        self.assertGreater(m.find('Mở email Google'), m.find('dự phòng'))
        self.assertNotIn('Luồng này không cần Bàn Việc, Syncthing hay Trạm', m)
        self.assertIn('không đi qua Trạm', m)                                             # analyze F9: Trạm chỉ chuẩn bị máy một lần

    def test_dieu_kien_dong_bo_va_syncthing(self):
        """Review W3 NS1: Trạm nhận mã thư mục bàn qua hộp thư đồng bộ, nên máy phải ghép đồng bộ; tài liệu hằng ngày không đi qua Trạm hay Syncthing."""
        m = self.muc()
        self.assertIn('Tài liệu hằng ngày không đi qua Trạm hay Syncthing', m)
        self.assertNotIn('không cần Syncthing', m)
        self.assertRegex(m, r'(?m)^- Máy nhân sự đã ghép đồng bộ với máy chủ.*thư mục làm việc đã về máy')
        self.assertIn('docs/HUONG-DAN-NHAN-VIEN.md', m)

    def test_dieu_kien_dong_du_hay_da_lam(self):
        """Converge T018: máy chủ kéo dòng ĐỦ hay ĐÃ LÀM (van-phong/thienkhu/phong/drive.py BANG_XONG), nên điều kiện thứ hai nêu cả hai."""
        m = self.muc()
        self.assertRegex(m, r'(?m)^- Bàn nằm trong trần `drive_chi_ban` và có dòng `ĐỦ` hay `ĐÃ LÀM` trên trang Nhân sự')


if __name__ == '__main__':
    unittest.main()
