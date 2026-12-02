# -*- coding: utf-8 -*-
"""Trang mới Bàn Việc dễ hiểu hơn (specs 014, B12 bước A).

Lấy trang từ `van-phong/src/build.py` (`build_ban()`) trong bộ nhớ, không đọc `van-phong/ban-viec.html`, nên bài chạy thẳng trên `src`:
một phần đọc mã trang, một phần chạy `ui.js` bằng Node với DOM và fetch giả (khung chép từ tests/test_trang_lo_drive.py;
máy không có Node thì phần đó bỏ qua). Phần số bản đọc `tram/tram.py`."""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(GOC, 'van-phong', 'src', 'build.py')
NODE = shutil.which('node')
DONG = ('Google Drive trên máy', 'Thư mục bàn trong Drive của tôi', 'Thư mục bàn trên máy')
NOI_LAM = 'G:\\My Drive\\Mẫu & Co\\1_DangLam'
# Mọi cổng trang mới gọi trước bước này (ghi cứng, analyze N2: không dựa vào lịch sử git vì CI chỉ lấy một commit).
API_CU = {'/api/chon-chung', '/api/dang-xuat', '/api/drive', '/api/dung', '/api/gop-y', '/api/gui', '/api/ho-so', '/api/hop-gui',
          '/api/lay-lai', '/api/lo-drive', '/api/mo', '/api/state', '/api/tra', '/api/xin'}
# B34: thẻ khoá và thẻ cập nhật nằm trên trang mới (không còn đưa người dùng sang trang cũ)
API_B34 = {'/api/dang-nhap', '/api/doi-mat-khau', '/api/cap-nhat', '/api/ping'}
LD_LENH_CU = ['thu-lai', 'mo-google-drive', 'mo-trang-ban', 'mo-thu-muc']

_TRANG = []


def trang():
    """Trang Bàn Việc dựng từ src trong bộ nhớ (nạp build.py như test_trang_khop_voi_src)."""
    if not _TRANG:
        spec = importlib.util.spec_from_file_location('build_ban_viec_014', BUILD)
        b = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(b)
        _TRANG.append(b.build_ban())
    return _TRANG[0]


def ma_trang():
    """Mã ui.js: khối <script> cuối của trang (build_ban: canh.js rồi ui.js)."""
    return re.findall(r'<script>\n(.*?)</script>', trang(), re.S)[-1]


def css_trang():
    return re.search(r'<style>\n(.*?)</style>', trang(), re.S).group(1)


def ld(buoc, tt, dong, nut=None, nut_phu=None, thu_lai=False, dang_chay=False, noi_lam='', theo=''):
    """Một giá trị lo_drive đúng dạng hợp đồng 005 mục 1."""
    return {'tt': tt, 'buoc': buoc, 'dang_chay': dang_chay, 'dong': [{'ten': t, 'tt': d[0], 'cau': d[1]} for t, d in zip(DONG, dong)],
            'nut': nut, 'nut_phu': nut_phu, 'thu_lai': thu_lai, 'ten_ban': 'NhanvienD', 'noi_lam': noi_lam, 'theo': theo}


SAN_SANG = ld('san-sang', 'san-sang', [('xong', ''), ('xong', ''), ('xong', 'Sẵn sàng làm việc.')], nut={'lenh': 'mo-thu-muc', 'nhan': 'Mở thư mục của tôi'},
              noi_lam=NOI_LAM, theo='ma')
SAN_SANG_KHONG_NOI = dict(SAN_SANG, noi_lam='')
CHO_LOI_TAT = ld('cho-loi-tat', 'dang', [('xong', 'Google Drive đã đăng nhập.'), ('cho', 'Bấm Mở trang thư mục bàn.'), ('dang', 'Chờ thư mục hiện trên máy.')],
                 nut={'lenh': 'mo-trang-ban', 'nhan': 'Mở trang thư mục bàn'})
HO = [{'ma': 'HS-001', 'ten': 'Hợp đồng khách A', 'kieu': 'duyet', 'tep': [], 'duyet': [], 'doi': [], 'goi': None}]


def tep(ma, ten, o='lam'):
    return {'ma': ma, 'ten': ten, 'o': o, 'tu': 1700000000}


def trang_thai(lo_drive=SAN_SANG, ho=None, le=None, nhac=None, **tram):
    """Trạng thái /api/state đúng dạng bài B11 (tests/test_trang_lo_drive.py:57); khoá tram thêm tuỳ ý: nhac (lời nhắc), tac_nhan, song, tro_ly,
    lay_lai, hop_gui, gui, thay_doi, ban_da_xem, phien_ban, ban_moi."""
    t = {'giao_dien': 'moi', 'khoa': {'can': False}, 'ten': 'NhanvienD', 'nguoi_dung': 'NhanvienD', 'phien_ban': 63, 'noi': {'tt': 'noi'},
         'ho_so': {'ho': ho or [], 'le': le or [], 'ke': [], 'nhac': nhac or [], 'co_drive': True}, 'lo_drive': lo_drive}
    t.update(tram)
    return {'name': 'Công ty mẫu', 'tram': t}


# Chạy ui.js trong Node. Khác khung của B11: $ trả phần tử giả cho mọi bộ chọn bắt đầu bằng "#" (cả "#m-ho .ct"), ghi lại focus() và confirm(),
# bấm nhận detail, chụp thêm các khu của màn phụ.
CHAY = r"""
const fs = require('fs'), vm = require('vm');
const src = fs.readFileSync(process.argv[2], 'utf8'), kich = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const els = {}, nghe = {}, goi = [], chup = {}; let tick = null, cur = kich.dau;
function mk(ten) { const cl = new Set(); return { innerHTML: '', textContent: '', className: '', hidden: false, value: '', disabled: false, dataset: {}, style: {}, childElementCount: 0, scrollTop: 0, scrollHeight: 0, offsetWidth: 400,
  classList: { add: (c) => cl.add(c), remove: (c) => cl.delete(c), toggle: (c, b) => { const v = b === undefined ? !cl.has(c) : !!b; if (v) cl.add(c); else cl.delete(c); return v; }, contains: (c) => cl.has(c) },
  setAttribute() {}, removeAttribute() {}, getAttribute() { return null; }, addEventListener() {}, querySelector() { return null; }, querySelectorAll() { return []; },
  insertAdjacentHTML(k, h) { this.innerHTML += h; }, focus() { goi.push(['focus', ten]); }, blur() {}, click() {}, getBoundingClientRect() { return { top: 0, bottom: 0, left: 0, right: 0 }; } }; }
const $ = (s) => (/^#/.test(s) ? els[s] || (els[s] = mk(s)) : null);
global.window = global;
global.document = { querySelector: $, querySelectorAll: () => [], addEventListener: (k, f) => { (nghe[k] = nghe[k] || []).push(f); }, body: mk('body'), documentElement: mk('html'), activeElement: null, title: '' };
global.addEventListener = () => {}; global.innerWidth = 1366; global.innerHeight = 768;
global.location = { replace: (u) => goi.push(['replace', u]), assign: (u) => goi.push(['assign', u]) };
global.sessionStorage = { removeItem() {} }; global.confirm = (c) => { goi.push(['confirm', c]); return !!kich.dong_y; };
global.setTimeout = () => 0; global.clearTimeout = () => {}; global.setInterval = (f) => { tick = f; return 1; }; global.clearInterval = () => {};
global.fetch = async (u, o) => { goi.push([u, o && o.body !== undefined ? String(o.body) : null]); const j = u === '/api/state' ? JSON.parse(JSON.stringify(cur)) : { ok: true }; return { json: async () => j }; };
const doi = async () => { for (let i = 0; i < 4; i++) await new Promise((r) => setImmediate(r)); };
async function bam(sel, ds, detail) { const b = { dataset: ds || {}, disabled: false }, e = { detail: detail === undefined ? 1 : detail, target: { closest: (s) => (s.split(',').includes(sel) ? b : null) } }; for (const f of nghe.click || []) await f(e); await doi(); }
const KHU = ['#m-nay', '#m-dau', '#m-hs', '#m-ho', '#may-cuoi', '#cl-ds', '#dr-nut', '#m-xoa', '#xoa-dau', '#xoa-ds', '#gui-hop', '#gui-da', '#may-tt', '#may-tl', '#may-moi', '#moi-ban',
  '#cua', '#cua-ten', '#cua-ban', '#cua-dan', '#cua-f', '#cua-l-ten', '#cua-l-mk2', '#cua-nut', '#cua-loi', '#cua-cn', '#cua-gi'];
(async () => {
  vm.runInThisContext(src); await doi();
  for (const b of kich.buoc) {
    if (b.lam === 'tai') { cur = b.state; await tick(); await doi(); }
    else if (b.lam === 'bam') await bam(b.sel, b.ds, b.detail);
    else if (b.lam === 'details') { const d = { open: b.open }; $(b.sel).querySelector = (q) => (q === 'details' ? d : null); }
    else if (b.lam === 'chup') { const c = { dr: $('#tt-dr').textContent, cham: $('#cham-dr').className, bao: $('#bao').textContent, so_goi: goi.length };
      for (const k of KHU) { c[k.slice(1)] = $(k).innerHTML; c[k.slice(1) + ':an'] = !!$(k).hidden; c[k.slice(1) + ':chu'] = $(k).textContent; }
      c.khoa = document.body.classList.contains('khoa'); chup[b.ten] = c; }
    else if (b.lam === 'go') $(b.sel).value = b.v;
    else if (b.lam === 'nop') { for (const f of nghe.submit || []) await f({ target: { id: b.id }, preventDefault() {} }); await doi(); }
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


def bam(sel, detail=1, **ds):
    return {'lam': 'bam', 'sel': sel, 'ds': ds, 'detail': detail}


def bam_ld(lenh):
    return bam('[data-ld]', ld=lenh)


class TrangMoiDeHieuMa(unittest.TestCase):
    """Đọc mã trang dựng từ src: những gì phải có dù không chạy được Node."""

    def test_trang_dung_duoc_tu_src(self):
        self.assertIn('<nav id="ben"', trang())
        self.assertIn("'use strict'", ma_trang())


class _ChayTrangMoi(unittest.TestCase):
    def chay(self, dau, *buoc, dong_y=False):
        with tempfile.TemporaryDirectory() as tam:
            p_js, p_ma, p_kich = (os.path.join(tam, t) for t in ('chay.js', 'ui.js', 'kich.json'))
            for p, s in ((p_js, CHAY), (p_ma, ma_trang()), (p_kich, json.dumps({'dau': dau, 'buoc': list(buoc), 'dong_y': dong_y}, ensure_ascii=False))):
                with open(p, 'w', encoding='utf-8') as f:
                    f.write(s)
            r = subprocess.run([NODE, p_js, p_ma, p_kich], capture_output=True, timeout=60)
        ra = r.stdout.decode('utf-8', 'replace')
        self.assertEqual(r.returncode, 0, ra + r.stderr.decode('utf-8', 'replace'))
        return json.loads(ra)

    def goi_toi(self, kq, u):
        return [g[1] for g in kq['goi'] if g[0] == u]


@unittest.skipUnless(NODE, 'máy không có Node')
class TrangMoiDeHieuChay(_ChayTrangMoi):
    """Chạy mã trang với DOM và fetch giả theo từng kịch bản."""

    def test_khoi_san_sang_ve_duoc_hom_nay(self):
        kq = self.chay(trang_thai(SAN_SANG), chup('a'))
        self.assertIn('Chào NhanvienD', kq['chup']['a']['m-nay'])
        self.assertEqual(kq['chup']['a']['dr'], 'Drive: sẵn sàng')


NHAC3 = [{'ma': 'f1', 'loai': 'cho', 'cau': 'HD_A chờ duyệt 5 ngày, nhắc người duyệt xem giúp.'},
         {'ma': 'f2', 'loai': 'ten', 'cau': 'Đổi tên file theo luật Loai_DoiTac_Ngay.'},
         {'ma': 'f3', 'loai': 'ngan', 'cau': 'Kéo file vào một trong ba ngăn trên Drive.'}]
LE3 = [tep('f1', 'HD_A_2026-11-01.docx', 'cho'), tep('f2', 'bao gia <moi>.xlsx', ''), tep('f3', 'ghi chu.txt', '')]


@unittest.skipUnless(NODE, 'máy không có Node')
class TrangMoiDeHieuHomNay(_ChayTrangMoi):
    """US1: chuông liệt kê đủ việc (DX-1), nút Mở thư mục ở chân thanh trái (DX-2), nút Sửa báo câu nhắc (DX-3), ô trợ lý (DX-5), dòng phụ (DX-15)."""

    def test_chuong_liet_ke_du_va_bam_lai_khong_lap(self):
        kq = self.chay(trang_thai(nhac=NHAC3, le=LE3), bam('#chuong'), chup('a'), bam('#chuong'), chup('b'))['chup']
        for k in ('a', 'b'):
            ds = kq[k]['cl-ds']
            for c in ('HD_A_2026-11-01.docx', 'bao gia &lt;moi&gt;.xlsx', 'ghi chu.txt'):
                self.assertIn(c, ds, k)
            self.assertNotIn('<moi>', ds, k)
            for n in NHAC3:
                self.assertEqual(ds.count(n['cau']), 1, (k, n['cau']))
            self.assertEqual(ds.count('data-lenh="mo-drive"'), 3, k)
            self.assertEqual(ds.count('Những việc cần xử lý'), 1, k)

    def test_chuong_qua_muoi_loi_nhac_va_ma_la(self):
        nhac = [{'ma': 'x%d' % i, 'loai': 'cho', 'cau': ''} for i in range(12)]
        ds = self.chay(trang_thai(nhac=nhac), bam('#chuong'), chup('a'))['chup']['a']['cl-ds']
        self.assertEqual(ds.count('data-lenh="mo-drive"'), 10)
        self.assertIn('Còn 2 lời nhắc nữa', ds)
        self.assertIn('Một file trên Drive', ds)
        self.assertIn('Chờ duyệt quá 3 ngày', ds)                                        # không có câu: hiện nhãn loại

    def test_nut_mo_thu_muc_o_chan_thanh_trai(self):
        kq = self.chay(trang_thai(SAN_SANG), chup('a'), man('hs'), man('nay'), chup('b'), tai(trang_thai(SAN_SANG)), chup('c'), bam_ld('mo-thu-muc'))
        for k in ('a', 'b', 'c'):
            self.assertIn('data-ld="mo-thu-muc"', kq['chup'][k]['dr-nut'], k)
            self.assertIn('Mở thư mục của tôi', kq['chup'][k]['dr-nut'], k)
        self.assertEqual([json.loads(x) for x in self.goi_toi(kq, '/api/lo-drive')], [{'lenh': 'mo-thu-muc'}])
        for ldv in (CHO_LOI_TAT, None):
            self.assertEqual(self.chay(trang_thai(ldv), chup('a'))['chup']['a']['dr-nut'], '', ldv)

    def test_nut_sua_bao_cau_nhac(self):
        kq = self.chay(trang_thai(nhac=NHAC3, le=LE3), chup('a'), bam('[data-lenh]', lenh='mo-drive', tep='f2', nhac='1'), chup('b'))
        self.assertIn('data-nhac="1"', kq['chup']['a']['m-nay'])
        self.assertEqual([json.loads(x) for x in self.goi_toi(kq, '/api/ho-so')], [{'lenh': 'mo-drive', 'tep': 'f2'}])
        self.assertEqual(kq['chup']['b']['bao'], NHAC3[1]['cau'])
        self.assertIn("'Sửa'", ma_trang())
        kq = self.chay(trang_thai(nhac=NHAC3, le=LE3), bam('[data-lenh]', lenh='mo-drive', tep='f2'), chup('b'))   # nút Mở trên Drive khác: như cũ
        self.assertEqual(kq['chup']['b']['bao'], 'Đã mở file trong trình duyệt.')

    def test_o_tro_ly_mot_va_nhieu(self):
        nay = self.chay(trang_thai(tac_nhan=[{'ten': 'claude-1', 'viec': 'Soạn báo giá'}]), chup('a'), bam('[data-cu]', cu='1'))
        m = nay['chup']['a']['m-nay']
        for c in ('Trợ lý của bàn', 'Xem việc', 'Soạn báo giá · mở ở giao diện cũ'):
            self.assertIn(c, m)
        self.assertNotIn('claude-1', m)
        self.assertIn(['assign', '/cu'], nay['goi'])
        m = self.chay(trang_thai(tac_nhan=[{'ten': 'claude-1', 'viec': 'a'}, {'ten': 'claude-2', 'viec': 'b'}]), chup('a'))['chup']['a']['m-nay']
        self.assertIn('Trợ lý claude-1', m)

    def test_o_tro_ly_co_lop_rieng(self):
        m = self.chay(trang_thai(tac_nhan=[{'ten': 'claude-1', 'viec': 'Soạn báo giá'}], nhac=NHAC3, le=LE3), chup('a'))['chup']['a']['m-nay']
        self.assertEqual(len(re.findall(r'<div class="phu tl"', m)), 1)
        self.assertEqual(len(re.findall(r'<div class="phu"', m)), 2)

    def test_o_phu_co_title_da_thoat(self):
        nhac = [{'ma': 'f9', 'loai': 'ten', 'cau': 'Đổi tên.'}]
        m = self.chay(trang_thai(nhac=nhac, le=[tep('f9', 'bao "gia".xlsx', '')]), chup('a'))['chup']['a']['m-nay']
        self.assertRegex(m, r'<div class="phu" title="bao &quot;gia&quot;\.xlsx[^"]*">')


class TrangMoiDeHieuKieu(unittest.TestCase):
    """DX-15: dòng phụ của dải dưới xuống tối đa hai dòng, chữ 12 px."""

    def test_dong_phu_hai_dong(self):
        m = re.search(r'\.dai \.phu \.nd span\{([^}]*)\}', css_trang())
        self.assertTrue(m, 'không thấy luật .dai .phu .nd span')
        for c in ('-webkit-line-clamp:2', 'font-size:12px', 'white-space:normal'):
            self.assertIn(c, m.group(1))
        self.assertNotIn('nowrap', m.group(1))

    def luat(self, chon):
        m = re.search(r'(?:^|[}\n])' + re.escape(chon) + r'\{([^}]*)\}', css_trang())
        self.assertTrue(m, 'không thấy luật ' + chon)
        return m.group(1)

    def test_hop_moi_nut_da_hieu_luon_thay(self):
        """Review vòng 1 C1: danh sách cuộn riêng, tiêu đề và nút Đã hiểu đứng yên; hộp không có trần cao cứng, dùng hết phần trống của thanh trái."""
        hop = self.luat('#moi-ban')
        for c in ('display:flex', 'flex-direction:column', 'flex:0 1 auto', 'min-height:0', 'overflow:hidden'):
            self.assertIn(c, hop)
        self.assertNotIn('max-height', hop)
        ds = self.luat('#moi-ban ul')
        for c in ('flex:1 1 auto', 'min-height:0', 'overflow:auto'):
            self.assertIn(c, ds)
        for chon in ('#moi-ban h2', '#ben #moi-ban .nut'):
            self.assertIn('flex:none', self.luat(chon), chon)

    def test_hop_moi_an_that_khi_hidden(self):
        """Review vòng 1 N2: luật [hidden] phải còn, vì #moi-ban đặt display riêng."""
        self.assertEqual(self.luat('#moi-ban[hidden]'), 'display:none')

    def test_nut_mo_thu_muc_sang_len_khi_re_chuot(self):
        """Review vòng 1 N1: #ben button:hover không được làm nút ở chân thanh tối đi."""
        self.assertIn('background:rgba(255,255,255,.18)', self.luat('#ben .day .nut:hover'))

    def test_ten_o_tro_ly_xuong_dong(self):
        """Review vòng 1 N3: tên ô trợ lý ("Trợ lý của bàn") không bị cắt còn "Trợ lý c...": cho xuống tối đa hai dòng."""
        b = self.luat('.dai .phu.tl .nd b')
        for c in ('white-space:normal', '-webkit-line-clamp:2', 'display:-webkit-box'):
            self.assertIn(c, b)


TD = {'64': ['Dòng a: chuông liệt kê đủ việc.'], '63': ['Dòng b: Drive tự cài <x>.'], '62': ['Dòng c của bản cũ.']}


def moi(**k):
    return trang_thai(**dict({'phien_ban': 64, 'ban_da_xem': 62, 'thay_doi': TD}, **k))


@unittest.skipUnless(NODE, 'máy không có Node')
class TrangMoiDeHieuBanMoi(_ChayTrangMoi):
    """US2 (DX-4): hộp "vừa lên bản" trong thanh trái, không lấy tiêu điểm; Đã hiểu gọi /api/da-hieu một lần; mục Có gì mới ở Máy này."""

    def test_hop_hien_dung_dong_va_da_hieu(self):
        kq = self.chay(moi(), chup('a'), bam('[data-moi]', moi='1'), chup('b'), tai(moi()), chup('c'),
                       tai(moi(nhac=[{'ma': 'f1', 'loai': 'cho', 'cau': 'x'}])), chup('d'))     # analyze N5: trạng thái có đổi mà bản đã xem vẫn 62
        a = kq['chup']['a']
        self.assertFalse(a['moi-ban:an'])
        h = a['moi-ban']
        self.assertIn('Bàn Việc vừa lên bản 64', h)
        self.assertIn('data-moi="1"', h)
        self.assertIn('Đã hiểu', h)
        self.assertLess(h.index('Dòng a'), h.index('Dòng b'))
        self.assertNotIn('Dòng c', h)
        self.assertIn('Dòng b: Drive tự cài &lt;x&gt;.', h)
        self.assertRegex(h, r'</ul><button [^>]*data-moi="1"')                          # nút ngoài vùng cuộn của danh sách
        self.assertNotIn('<x>', h)
        self.assertFalse([g for g in kq['goi'] if g[0] == 'focus'], kq['goi'])
        self.assertEqual(self.goi_toi(kq, '/api/da-hieu'), ['{}'])
        for k in ('b', 'c', 'd'):
            self.assertTrue(kq['chup'][k]['moi-ban:an'], k)

    def test_khong_hop_khi_thieu_hay_sai_du_lieu(self):
        for st in (trang_thai(), moi(thay_doi=['x']), moi(thay_doi='abc'), moi(thay_doi=None), moi(ban_da_xem=64), moi(ban_da_xem=None)):
            kq = self.chay(st, chup('a'), man('may'), chup('m'))['chup']
            self.assertTrue(kq['a']['moi-ban:an'], st['tram'])
            self.assertNotIn('vừa lên bản', kq['a']['moi-ban'])
            self.assertIn('Bàn NhanvienD', kq['m']['may-tt'])                                  # Máy này vẫn vẽ được
        kq = self.chay(moi(ban_moi=True), chup('a'))
        self.assertNotIn(['replace', '/cu'], kq['goi'])                                   # B34: thẻ cập nhật ngay trên trang mới
        self.assertFalse(kq['chup']['a']['cua:an'])
        self.assertEqual(kq['chup']['a']['cua-ten:chu'], 'Có bản Bàn Việc mới')
        self.assertNotIn('vừa lên bản', kq['chup']['a']['moi-ban'])

    def test_ban_lon_hon_ban_dang_chay_va_cat_muoi(self):
        td = dict(TD, **{'65': ['Dòng bản sau chưa chạy.'], '63': ['Dòng %d của bản 63.' % i for i in range(12)]})
        kq = self.chay(moi(thay_doi=td), chup('a'), man('may'), chup('m'))['chup']
        h = kq['a']['moi-ban']
        self.assertNotIn('bản sau chưa chạy', h)
        self.assertEqual(h.count('<li>'), 10)
        self.assertNotIn('bản sau chưa chạy', kq['m']['may-moi'])

    def test_co_gi_moi_o_may_nay(self):
        m = self.chay(moi(), man('may'), chup('m'))['chup']['m']['may-moi']
        self.assertRegex(m, r'<details(?![^>]*\bopen)[^>]*>')
        self.assertIn('Có gì mới', m)
        vi = [m.index(c) for c in ('Bản 64', 'Bản 63', 'Bản 62')]
        self.assertEqual(vi, sorted(vi))
        for c in ('Dòng a', 'Dòng b: Drive tự cài &lt;x&gt;.', 'Dòng c'):
            self.assertIn(c, m)
        self.assertEqual(self.chay(trang_thai(), man('may'), chup('m'))['chup']['m']['may-moi'], '')


LAY_LAI = {'ds': [{'ten': 'bao-cao.docx', 'bao': 'b1', 'bao_chu': 'b1', 'duong': 'bao-cao.docx', 'luc': 1700000000, 'cho': '', 'tt': '', 'ban': []}], 'so': 1, 'loat': [], 'vua': []}
HOP_GUI = {'so_cho': 0, 'luc': 0, 'tu_gui': False, 'gio': '17:00', 'so': 0, 'cho': [], 'da_gui': [{'ten': 'x.pdf', 'luc': 1700000000, 'tt': 'da-nhan'}]}


@unittest.skipUnless(NODE, 'máy không có Node')
class TrangMoiDeHieuManPhu(_ChayTrangMoi):
    """US3: File đã xoá (DX-8), Gửi file (DX-12), Máy này khi trợ lý dừng (DX-6), câu hỏi Thoát (DX-10)."""

    def xoa(self, ldv):
        c = self.chay(trang_thai(ldv, lay_lai=LAY_LAI), man('xoa'), chup('x'))['chup']['x']
        return c['xoa-dau'], c['xoa-ds']

    def test_file_da_xoa_khi_drive_san_sang(self):
        dau, ds = self.xoa(SAN_SANG)
        self.assertIn('File bạn xoá trong thư mục đồng bộ với máy chủ mà máy chủ còn giữ bản.', dau)
        self.assertIn('File xoá trên Google Drive: mở Thùng rác của Google Drive, hay báo người điều hành (máy chủ giữ bản đã lấy về).', dau)
        self.assertIn('ở thư mục đồng bộ', ds)
        self.assertNotIn('thư mục làm việc', dau + ds)

    def test_file_da_xoa_chua_san_sang_giu_chu_cu(self):
        for ldv in (SAN_SANG_KHONG_NOI, CHO_LOI_TAT, None):
            dau, ds = self.xoa(ldv)
            self.assertIn('File bạn xoá trong thư mục làm việc', dau, ldv)
            self.assertIn('ở thư mục làm việc', ds, ldv)
            self.assertNotIn('Thùng rác', dau + ds, ldv)

    def test_gui_file_noi_ro_thu_muc(self):
        c = self.chay(trang_thai(hop_gui=HOP_GUI, gui=[{'ten': 'x.pdf', 'luc': 1700000000}]), man('gui'), chup('g'))['chup']['g']
        self.assertIn('Thư mục Gửi lên máy chủ: không có file nào chờ gửi', c['gui-hop'])
        self.assertIn('chưa tự gửi lần nào', c['gui-hop'])
        self.assertNotIn('Chưa gửi lần nào.', c['gui-hop'])
        self.assertIn('Đã gửi gần đây (1)', c['gui-da'])
        c = self.chay(trang_thai(hop_gui=dict(HOP_GUI, so_cho=2)), man('gui'), chup('g'))['chup']['g']
        self.assertIn('Thư mục Gửi lên máy chủ: 2 file chờ gửi', c['gui-hop'])
        self.assertNotIn('đang chờ gửi', c['gui-hop'])

    def test_may_nay_tro_ly_dung(self):
        tn = [{'ten': 'claude-1', 'viec': 'Đang chờ việc'}]
        c = self.chay(trang_thai(song=0, tac_nhan=tn), man('may'), chup('m'))['chup']['m']
        self.assertIn('Đã dừng', c['may-tl'])
        self.assertNotIn('Đang chờ việc', c['may-tl'])
        self.assertIn('Bấm Thoát Bàn Việc ở cuối trang, rồi mở lại Bàn Việc như lúc bật máy.', c['may-tt'])
        self.assertNotIn('BanViec.exe', c['may-tt'])
        c = self.chay(trang_thai(song=1, tac_nhan=tn), man('may'), chup('m'))['chup']['m']
        self.assertIn('Đang chờ việc', c['may-tl'])

    def test_hoi_thoat_noi_drive_van_dong_bo(self):
        kq = self.chay(trang_thai(), man('may'), bam('[data-may]', may='dung'), chup('t'), dong_y=True)
        hoi = [g[1] for g in kq['goi'] if g[0] == 'confirm']
        self.assertEqual(hoi, ['Thoát Bàn Việc? Máy này sẽ thôi giữ tạm file và trợ lý thôi nhận việc cho tới khi mở lại Bàn Việc. Google Drive trên máy và file đã lưu vẫn đồng bộ như thường.'])
        self.assertEqual(self.goi_toi(kq, '/api/dung'), ['{}'])
        self.assertEqual(kq['chup']['t']['bao'], 'Bàn Việc đã thoát. Mở lại Bàn Việc khi cần, như lúc bật máy.')
        self.assertNotIn('BanViec.exe', ma_trang())


@unittest.skipUnless(NODE, 'máy không có Node')
class TrangMoiDeHieuHoSo(_ChayTrangMoi):
    """US4 (DX-11): hồ sơ chưa có file mở sẵn mục Gắn thêm file; hồ sơ đã có file thì mục đó gập như cũ."""

    def test_ho_so_trong_mo_san_gan_file(self):
        m = self.chay(trang_thai(ho=HO), bam('[data-ho]', ho='HS-001'), chup('a'))['chup']['a']['m-ho']
        self.assertIn('<details open', m)
        ho1 = [dict(HO[0], tep=[tep('t1', 'HD_KhachA_2026-11-20.docx', 'lam')])]
        m = self.chay(trang_thai(ho=ho1), bam('[data-ho]', ho='HS-001'), chup('a'))['chup']['a']['m-ho']
        self.assertIn('<details', m)
        self.assertNotIn('<details open', m)

    def test_giu_trang_thai_nguoi_dung_tu_mo_gap(self):
        """Review vòng 1 N2: sau lần vẽ đầu, mục Gắn thêm file giữ đúng trạng thái người dùng vừa mở hay gập khi trang vẽ lại."""
        ho1 = [dict(HO[0], tep=[tep('t1', 'HD_KhachA_2026-11-20.docx', 'lam')])]
        doi = lambda ho: trang_thai(ho=ho, le=[tep('x9', 'moi.txt', '')])                # trạng thái mới về: có thêm file lẻ, trang vẽ lại
        kq = self.chay(trang_thai(ho=HO), bam('[data-ho]', ho='HS-001'), {'lam': 'details', 'sel': '#m-ho .ct', 'open': False}, tai(doi(HO)), chup('a'))['chup']
        self.assertIn('<details', kq['a']['m-ho'])
        self.assertNotIn('<details open', kq['a']['m-ho'])                               # hồ sơ trống, người dùng đã gập: giữ gập
        kq = self.chay(trang_thai(ho=ho1), bam('[data-ho]', ho='HS-001'), {'lam': 'details', 'sel': '#m-ho .ct', 'open': True}, tai(doi(ho1)), chup('a'))['chup']
        self.assertIn('<details open', kq['a']['m-ho'])                                  # hồ sơ có file, người dùng đã mở: giữ mở


def cau_drive():
    """Lời thật của thẻ Chuẩn bị máy (tram/lo_drive.py CAU), để bài tách câu chạy trên đúng chữ Bàn Việc gửi."""
    p = os.path.join(GOC, 'tram')
    if p not in sys.path:
        sys.path.insert(0, p)
    import lo_drive
    return lo_drive.CAU


def bo_the(s):
    return re.sub(r'<[^>]+>', '', s).replace('&lt;', '<').replace('&gt;', '>').replace('&quot;', '"').replace('&amp;', '&')


def gon(s):
    return re.sub(r'\s+', ' ', s).strip()


@unittest.skipUnless(NODE, 'máy không có Node')
class TrangMoiDeHieuTheDrive(_ChayTrangMoi):
    """US5: chữ Drive khi thư mục bàn chưa đủ ngăn (DX-16); câu "kiểm hai việc" của thẻ vẽ thành gạch đầu dòng, chữ không đổi (DX-17)."""

    def test_chu_drive_chua_du_ngan(self):
        dong = [('xong', ''), ('loi', 'Thấy thư mục.'), ('chua', '')]
        kq = self.chay(trang_thai(ld('chua-du-ngan', 'chua-thay', dong)), chup('a'), tai(trang_thai(ld('chua-thay', 'chua-thay', dong))), chup('b'))['chup']
        self.assertEqual(kq['a']['dr'], 'Drive: thư mục bàn chưa đủ ngăn')
        self.assertEqual(kq['b']['dr'], 'Drive: chưa thấy thư mục bàn')

    def o_dong_hai(self, cau):
        """Chữ của dòng thứ hai trên thẻ (sau tên dòng, tới dòng kế)."""
        nay = self.chay(trang_thai(ld('chua-thay', 'chua-thay', [('xong', ''), ('loi', cau), ('chua', '')])), chup('a'))['chup']['a']['m-nay']
        i = nay.index('<b>' + DONG[1] + '</b>') + len('<b>' + DONG[1] + '</b>')
        o = nay[i:nay.index('<li class="', i)]
        self.assertTrue(o.endswith('</span></li>'), o)
        return o[:-len('</span></li>')]

    def test_cau_kiem_hai_viec_thanh_gach_dau_dong(self):
        CAU = cau_drive()
        for ten in ('An', 'B' + 'a' * 29):
            cau = CAU['chua-thay'] % ten
            o = self.o_dong_hai(cau)
            y = re.findall(r'<li>(.*?)</li>', o)
            self.assertEqual(len(y), 2, o)
            m = re.match(r'<span>(.*?)</span><ul class="ld-y">(.*)</ul>(.*)$', o, re.S)
            self.assertTrue(m, o)
            ghep = bo_the(m.group(1)) + ' ' + '; '.join(bo_the(x) for x in y) + (' ' + bo_the(m.group(3)) if m.group(3) else '')
            self.assertEqual(gon(ghep), gon(cau))
            self.assertTrue(bo_the(m.group(1)).endswith(':'))

    def test_cau_khac_giu_mot_dong(self):
        CAU = cau_drive()
        for k in ('ngan-ten', 'ngan-ma', 'bo-cai-hong'):
            for ten in ('An', 'B' + 'a' * 29):
                cau = CAU[k] % ten if '%s' in CAU[k] else CAU[k]
                o = self.o_dong_hai(cau)
                self.assertNotIn('<li>', o, k)
                self.assertEqual(o, '<span>' + cau.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;') + '</span>', k)

    def test_cau_tach_van_thoat_chu(self):
        o = self.o_dong_hai(cau_drive()['chua-thay'] % '<b>x</b>')
        self.assertIn('&lt;b&gt;x&lt;/b&gt;', o)
        self.assertNotIn('<b>x</b>', o)


def so_ban():
    """PHIEN_BAN và THAY_DOI đọc thẳng từ tram/tram.py (hai giá trị viết sẵn, không cần nạp cả Bàn Việc)."""
    import ast
    with open(os.path.join(GOC, 'tram', 'tram.py'), encoding='utf-8') as f:
        cay = ast.parse(f.read())
    gt = {}
    for n in cay.body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id in ('PHIEN_BAN', 'THAY_DOI'):
            gt[n.targets[0].id] = ast.literal_eval(n.value)
    return gt['PHIEN_BAN'], gt['THAY_DOI']


class TrangMoiDeHieuSoBan(unittest.TestCase):
    """FR-018: bước này lên một bản mới có dòng thay đổi cho người dùng. Không khoá số (analyze N1): bước sau tăng bản thì bài vẫn đúng."""

    def test_co_ban_moi_voi_dong_cua_buoc_nay(self):
        pb, td = so_ban()
        self.assertGreaterEqual(pb, 64)
        self.assertIn(pb, td)
        cua_014 = [b for b in td if b >= 64 and all(any(c in d for d in td[b]) for c in ('chuông', 'Mở thư mục của tôi', 'Có gì mới'))]
        self.assertTrue(cua_014, 'không bản nào từ 64 trở lên có dòng nói chuông, Mở thư mục của tôi và Có gì mới')
        for d in td[cua_014[0]]:
            self.assertTrue(10 <= len(d) <= 200, d)
        self.assertEqual(td[63], ['Bàn Việc tự cài Google Drive, mở trang thư mục bàn để bạn thêm lối tắt, và báo khi máy sẵn sàng làm việc.'])


def khoa_tt(**khoa):
    """Trạng thái lúc bàn đang khoá: Bàn Việc chỉ đưa văn phòng trống và khoá 'khoa' (giao_dien.trang_thai_chung nhánh chưa vào)."""
    k = dict({'can': True, 'co_tk': True, 'bi_khoa': False, 'ten': 'NhanvienD', 'doi': False}, **khoa)
    return {'name': '', 'tram': {'ten': 'NhanvienD', 'may': 'MAY-NHANVIEND', 'phien_ban': 70, 'trang': 'moi', 'ban_moi': False, 'khoa': k}}


def go(sel, v):
    return {'lam': 'go', 'sel': sel, 'v': v}


def nop(i):
    return {'lam': 'nop', 'id': i}


class TrangMoiCuaMaB34(unittest.TestCase):
    """B34 mục 4: thẻ khoá và thẻ cập nhật nằm trong trang mới, cùng biến màu và khung kính với màn Hôm nay."""

    def test_the_khoa_co_trong_trang_va_dung_bien_cua_trang_moi(self):
        h = trang()
        for i in ('cua', 'cua-f', 'cua-mk', 'cua-mk2', 'cua-ten-o', 'cua-loi', 'cua-cn'):
            self.assertIn('id="%s"' % i, h)
        self.assertRegex(h, r'<p id="cua-loi" role="alert" hidden>')
        for i in ('cua-mk', 'cua-mk2', 'cua-ten-o'):                                   # ô nhập nằm trong nhãn của nó
            self.assertRegex(h, r'<label[^>]*>[^<]*(<span[^>]*>[^<]*</span>)?<input[^>]*id="%s"' % i)
        css = '\n'.join(d for d in css_trang().splitlines() if '#cua' in d or 'body.khoa' in d)
        self.assertTrue(css)
        self.assertEqual(re.findall(r'#[0-9a-fA-F]{3,8}\b(?![\w-])|rgba?\(', re.sub(r'#cua[\w-]*', '', css)), [])   # chỉ var(--...) của :root
        self.assertNotIn('--bg', css)
        for v in set(re.findall(r'var\((--[\w-]+)\)', css)):
            self.assertRegex(css_trang(), r':root\{[^}]*%s:' % re.escape(v))


@unittest.skipUnless(NODE, 'máy không có Node')
class TrangMoiCuaB34(_ChayTrangMoi):
    """B34 mục 4-5: chưa đăng nhập, phải đặt mật khẩu mới, chưa có tài khoản, bị khoá, có bản mới: thẻ trên trang mới, không bao giờ sang /cu."""

    def khong_ve_cu(self, kq):
        self.assertFalse([g for g in kq['goi'] if g[0] in ('replace', 'assign') and g[1] != '/'], kq['goi'])

    def test_dang_nhap_tren_trang_moi(self):
        kq = self.chay(khoa_tt(), chup('a'), go('#cua-mk', 'mat-khau-cua-lan'), nop('cua-f'), tai(trang_thai()), chup('b'))
        a, b = kq['chup']['a'], kq['chup']['b']
        self.assertTrue(a['khoa'] and not a['cua:an'] and not a['cua-f:an'])
        self.assertTrue(a['cua-l-ten:an'] and a['cua-l-mk2:an'])
        self.assertEqual((a['cua-ten:chu'], a['cua-ban:chu'], a['cua-nut:chu']), ('Bàn Việc của NhanvienD', 'Bàn NhanvienD, máy MAY-NHANVIEND', 'Đăng nhập'))
        self.assertIn('nhớ đăng nhập 30 ngày', a['cua-dan:chu'])
        self.assertIn(['focus', '#cua-mk'], kq['goi'])
        self.assertEqual(self.goi_toi(kq, '/api/dang-nhap'), ['{"mat_khau":"mat-khau-cua-lan"}'])
        self.assertTrue(b['cua:an'] and not b['khoa'])                                  # vào rồi: thẻ khoá biến, Hôm nay hiện
        self.assertIn('Chào NhanvienD', b['m-nay'])
        self.khong_ve_cu(kq)

    def test_dat_ten_va_mat_khau_moi(self):
        kq = self.chay(khoa_tt(doi=True), chup('a'), go('#cua-ten-o', 'NhanvienD'), go('#cua-mk', 'ngan'), nop('cua-f'), chup('b'),
                       go('#cua-mk', 'mat-khau-moi-1'), go('#cua-mk2', 'mat-khau-moi-2'), nop('cua-f'), chup('c'),
                       go('#cua-mk', 'mat-khau-moi-1'), go('#cua-mk2', 'mat-khau-moi-1'), nop('cua-f'))
        a = kq['chup']['a']
        self.assertFalse(a['cua-l-ten:an'] or a['cua-l-mk2:an'])
        self.assertEqual((a['cua-ten:chu'], a['cua-nut:chu']), ('Đặt tên và mật khẩu của bạn', 'Lưu và vào'))
        self.assertIn(['focus', '#cua-ten-o'], kq['goi'])
        self.assertEqual((kq['chup']['b']['cua-loi:chu'], kq['chup']['b']['cua-loi:an']), ('Mật khẩu mới cần ít nhất 8 ký tự.', False))
        self.assertEqual(kq['chup']['c']['cua-loi:chu'], 'Hai lần gõ mật khẩu mới chưa giống nhau.')
        self.assertEqual(self.goi_toi(kq, '/api/doi-mat-khau'), ['{"ten":"NhanvienD","mat_khau":"mat-khau-moi-1"}'])   # chỉ lần đúng mới gửi
        self.khong_ve_cu(kq)

    def test_chua_co_tai_khoan_va_bi_khoa_khong_co_o_mat_khau(self):
        for k, chu in (({'co_tk': False, 'ten': ''}, 'chưa có tài khoản'), ({'bi_khoa': True}, 'đang bị khoá')):
            kq = self.chay(khoa_tt(**k), chup('a'))
            a = kq['chup']['a']
            self.assertTrue(a['cua-f:an'] and not a['cua:an'] and a['khoa'], k)
            self.assertIn(chu, a['cua-dan:chu'])
            self.khong_ve_cu(kq)

    def test_ban_moi_cap_nhat_ngay_tren_trang_moi(self):
        kq = self.chay(trang_thai(ban_moi=True, ban_moi_gi=['Bấm X không thoát <b>']), chup('a'), bam('#cua-cn'), chup('b'))
        a, b = kq['chup']['a'], kq['chup']['b']
        self.assertTrue(a['khoa'] and a['cua-f:an'] and not a['cua-cn:an'])
        self.assertIn('Bấm X không thoát &lt;b&gt;', a['cua-gi'])
        self.assertEqual(self.goi_toi(kq, '/api/cap-nhat'), ['{}'])
        self.assertEqual(b['cua-ten:chu'], 'Đang cập nhật Bàn Việc')
        self.khong_ve_cu(kq)

    def test_ban_ke_toan_ve_trang_dau_cua_no(self):
        kq = self.chay(trang_thai(trang='cu'), chup('a'))
        self.assertIn(['replace', '/'], kq['goi'])                                       # máy chủ trả trang cũ (sổ sách) ở /
        self.khong_ve_cu(kq)

    def test_het_phien_khi_dang_dung_thi_tai_lai_sach(self):
        kq = self.chay(trang_thai(), chup('a'), tai(khoa_tt()))
        self.assertIn(['replace', '/'], kq['goi'])
        self.khong_ve_cu(kq)


class TrangMoiDeHieuCong(unittest.TestCase):
    """FR-017: trang chỉ gọi thêm đúng /api/da-hieu, không thêm lệnh Drive, hộp không phải hộp thoại."""

    def test_chi_them_api_da_hieu(self):
        js = ma_trang()
        # spec 025 them dung mot cong /api/claude (contracts/ban-viec-api-claude.md): nut man Claude chi gui ten lenh; B35 them /api/duyet (phieu duyet)
        self.assertEqual(set(re.findall(r"'(/api/[\w-]+)", js)), API_CU | {'/api/da-hieu', '/api/claude'} | API_B34 | {'/api/duyet'})
        # spec 018 them dung mot lenh tao-gmail (contracts/ban-viec-gmail.md muc 3)
        self.assertEqual(json.loads(re.search(r"const LD_LENH = (\[[^\]]*\])", js).group(1).replace("'", '"')), LD_LENH_CU + ['tao-gmail'])
        self.assertNotIn('role="dialog"', trang())


if __name__ == '__main__':
    unittest.main()
