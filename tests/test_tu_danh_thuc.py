# -*- coding: utf-8 -*-
"""B236: tu-danh-thuc.ps1 bền hơn sau khi máy sập. Orca không trả lời thì mở Orca rồi thử lại; tệp số hạn mức hỏng hay thiếu thì KHÔNG mở phiên
mới; .claude.json hỏng thì cất bản hỏng và chép bản sao mới nhất còn đọc được; hạn mức chung từ 80% thì người lập kế hoạch là Fable. Ba việc
không tự xử được ghi vào tệp canh ngoài, máy chủ đưa lên mục Cần để ý mức cao. Script đăng ký Orca tự mở chỉ đặt một lối tắt.
Mọi lượt chạy dùng Orca giả (tệp .cmd) và thư mục tạm: không mở phiên thật, không đụng .claude.json, Startup hay tệp hạn mức thật.
Chạy riêng: python van-phong/test_server.py test_tu_danh_thuc"""
import subprocess

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-dun và hàm dùng chung)

PS = shutil.which('powershell')
TEP = os.path.join(GOC, 'cong-cu', 'tu-danh-thuc.ps1')
DANG_KY = os.path.join(GOC, 'cong-cu', 'dang-ky-orca-tu-mo.ps1')
ORCA_GIA = '''@echo off
if not exist "%~dp0song.txt" exit /b 1
if "%1 %2"=="agent launch" goto mo
if "%1"=="agent" (echo {"ok":true,"result":{"agents":[]}}& exit /b 0)
echo {"ok":true,"result":{"workers":[]}}
exit /b 0
:mo
echo %6 %8>>"%~dp0goi.txt"
echo sessionId: gia-1
'''
NAY = 1798100000


class CanhNgoai(unittest.TestCase):
    def test_ma_da_biet_len_muc_cao_ma_la_va_muc_cu_qua_24_gio_thi_bo(self):
        ban = {'muc': {'orca-khong-mo': {'luc': NAY - 1800, 'moi': NAY - 60, 'chi_tiet': 'x'},
                       'ma-la': {'luc': NAY, 'moi': NAY, 'chi_tiet': '<b>lệnh lạ</b>'},
                       'han-muc-khong-doc-duoc': {'luc': NAY - 200000, 'moi': NAY - 90000}}}
        r = mien.canh_ngoai_can_de_y(ban, NAY)
        self.assertEqual([(x['muc'], x['ma']) for x in r], [(mien.CAO, 'canh-ngoai-orca-khong-mo')])
        self.assertNotIn('lệnh lạ', json.dumps(r, ensure_ascii=False))
        for hong in (None, [], {'muc': 3}, {'muc': {'orca-khong-mo': 'x'}}, {'muc': {'orca-khong-mo': {'luc': 'a', 'moi': NAY}}}):
            self.assertEqual(mien.canh_ngoai_can_de_y(hong, NAY), [])

    def test_tep_cai_dat_hong_noi_ro_da_chep_ban_sao_hay_chua(self):
        def goi_y(chi_tiet):
            return mien.canh_ngoai_can_de_y({'muc': {'claude-json-hong': {'luc': NAY, 'moi': NAY, 'chi_tiet': chi_tiet}}}, NAY)[0]['goi_y']
        self.assertIn('đã chép bản sao', goi_y('da chep .claude.json.backup.2'))
        self.assertIn('bằng tay', goi_y('khong co ban sao doc duoc'))

    def test_tro_ly_zalo_gui_lech_so_anh_len_muc_cao(self):
        r = mien.canh_ngoai_can_de_y({'muc': {'zalo-lech-anh': {'luc': NAY - 60, 'moi': NAY - 60, 'chi_tiet': 'bao 2 gui 4'}}}, NAY)
        self.assertEqual([(x['muc'], x['ma']) for x in r], [(mien.CAO, 'canh-ngoai-zalo-lech-anh')])
        self.assertIn('nhat-ky.log', r[0]['goi_y'])
        self.assertNotIn('bao 2', r[0]['text'] + r[0]['goi_y'])   # chi tiết là dữ liệu, không lên màn
        self.assertEqual(mien.canh_ngoai_can_de_y({'muc': {'zalo-lech-anh': {'luc': NAY - 90000, 'moi': NAY - 90000}}}, NAY), [])   # quá 24 giờ thì bỏ

    def test_tro_ly_zalo_khong_chay_len_muc_cao_voi_gio_mat_va_cach_chay_lai(self):
        r = mien.canh_ngoai_can_de_y({'muc': {'zalo-khong-chay': {'luc': NAY - 600, 'moi': NAY, 'chi_tiet': 'ngoai: khong co tien trinh chay.mjs'}}}, NAY)
        self.assertEqual([(x['muc'], x['ma']) for x in r], [(mien.CAO, 'canh-ngoai-zalo-khong-chay')])
        self.assertRegex(r[0]['text'], r'không chạy từ \d\d:\d\d \d\d/\d\d')
        self.assertIn('chay-an.vbs', r[0]['goi_y'])
        self.assertNotIn('tien trinh', r[0]['text'] + r[0]['goi_y'])   # chi tiết là dữ liệu, không lên màn
        self.assertLessEqual(max(len(c.split()) for c in (r[0]['text'] + ' ' + r[0]['goi_y']).split('. ')), 20)

    def test_kiem_dem_tro_ly_zalo_nhan_thieu_tep_len_muc_cao(self):
        r = mien.canh_ngoai_can_de_y({'muc': {'zalo-nhan-thieu': {'luc': NAY - 60, 'moi': NAY, 'chi_tiet': 'con thieu 2/40 tep anh, da lay lai 3'}}}, NAY)
        self.assertEqual([(x['muc'], x['ma']) for x in r], [(mien.CAO, 'canh-ngoai-zalo-nhan-thieu')])
        self.assertIn('kiem-dem.log', r[0]['goi_y'])
        self.assertNotIn('con thieu', r[0]['text'] + r[0]['goi_y'])   # chi tiết là dữ liệu, không lên màn
        self.assertLessEqual(max(len(c.split()) for c in (r[0]['text'] + ' ' + r[0]['goi_y']).split('. ')), 20)
        self.assertEqual(mien.canh_ngoai_can_de_y({'muc': {'zalo-nhan-thieu': {'luc': NAY - 90000, 'moi': NAY - 90000}}}, NAY), [])   # quá 24 giờ thì bỏ

    def test_tro_ly_zalo_dong_phien_hay_cho_quet_qr_len_muc_cao_chi_dan_toi_tep_qr(self):
        ban = {'muc': {'zalo-dong-phien': {'luc': NAY - 600, 'moi': NAY, 'chi_tiet': '3003 KICKOUT_BY_WORKER'},
                       'zalo-can-quet-qr': {'luc': NAY, 'moi': NAY}}}
        r = mien.canh_ngoai_can_de_y(ban, NAY)
        self.assertEqual([(x['muc'], x['ma']) for x in r], [(mien.CAO, 'canh-ngoai-zalo-dong-phien'), (mien.CAO, 'canh-ngoai-zalo-can-quet-qr')])
        for x in r:
            self.assertIn('qr.png', x['goi_y'])
            self.assertNotIn('KICKOUT', x['text'] + x['goi_y'])   # chi tiết do trợ lý ghi là dữ liệu, không lên màn
            self.assertLessEqual(max(len(c.split()) for c in (x['text'] + ' ' + x['goi_y']).split('. ')), 20)

    def test_tong_sai_roi_trong_ngay_cua_tro_ly_zalo(self):
        def mot(so, moi=NAY):
            return [x for x in mien.canh_ngoai_can_de_y({'muc': {'zalo-bao-sai': {'luc': NAY - 3600, 'moi': moi, 'so': so}}}, NAY) if x['ma'] == 'canh-ngoai-zalo-bao-sai']
        r = mot({'bao': 3, 'da_sua': 1, 'cho': 2})
        self.assertEqual([(x['muc'], x['text']) for x in r], [(mien.VUA, 'Hôm nay có 3 lần báo "sai rồi" với trợ lý Zalo: đã sửa 1, còn chờ 2.')])
        self.assertIn('bao-sai.jsonl', r[0]['goi_y'])
        xong = mot({'bao': 2, 'da_sua': 2, 'cho': 0})
        self.assertEqual(xong[0]['muc'], mien.THAP)
        for x in r + xong:
            self.assertLessEqual(max(len(c.split()) for c in (x['text'] + ' ' + x['goi_y']).split('. ')), 20)
        # Số không khớp, số không, chữ thay số, số âm, lần ghi từ hôm trước: không có mục.
        for hong in ({'bao': 3, 'da_sua': 1, 'cho': 1}, {'bao': 0, 'da_sua': 0, 'cho': 0}, {'bao': '3', 'da_sua': 1, 'cho': 2}, {'bao': True, 'da_sua': 1, 'cho': 0},
                     {'bao': -1, 'da_sua': 0, 'cho': -1}, None, 'x'):
            self.assertEqual(mot(hong), [], hong)
        self.assertEqual(mot({'bao': 1, 'da_sua': 0, 'cho': 1}, moi=NAY - 90000), [])

    def test_cham_dem_tro_ly_zalo_len_muc_cao_voi_cau_ngan_va_chi_dan_toi_tep_ket_qua(self):
        ma = ('cham-dem-tut-yeu-to', 'cham-dem-bia', 'cham-dem-sai-lai', 'cham-dem-loi')
        r = mien.canh_ngoai_can_de_y({'muc': {m: {'luc': NAY - 600, 'moi': NAY, 'chi_tiet': 'yeu to 2 <b>lenh la</b>'} for m in ma}}, NAY)
        self.assertEqual([(x['muc'], x['ma']) for x in r], [(mien.CAO, 'canh-ngoai-' + m) for m in ma])
        for x in r:
            self.assertRegex(x['text'], r'\d\d:\d\d \d\d/\d\d')
            self.assertIn('cham-dem', x['goi_y'])
            self.assertNotIn('lenh la', x['text'] + x['goi_y'])   # chi tiết do công cụ ngoài ghi là dữ liệu, không lên màn
            self.assertLessEqual(max(len(c.split()) for c in (x['text'] + ' ' + x['goi_y']).split('. ')), 20)
        self.assertEqual(mien.canh_ngoai_can_de_y({'muc': {'cham-dem-bia': {'luc': NAY - 200000, 'moi': NAY - 100000}}}, NAY), [])   # cũ quá 24 giờ thì bỏ
        tien = ('cham-dem-het-tran', 'han-muc-api-sap-het', 'han-muc-api-het')   # luật chủ 01/01: dòng nói về tiền API chỉ anh Cường xem
        r = mien.canh_ngoai_can_de_y({'muc': {m: {'luc': NAY - 600, 'moi': NAY} for m in ma + tien}}, NAY)
        self.assertEqual({x['ma']: mien.la_muc_chi_phi(x) for x in r}, {'canh-ngoai-' + m: m in tien for m in ma + tien})

    def test_may_chu_doc_tep_canh_ngoai_va_bo_tep_hong_hay_qua_lon(self):
        cu = mc.bao_cao.CANH_NGOAI
        d = tempfile.mkdtemp(dir=TMP)
        mc.bao_cao.CANH_NGOAI = p = os.path.join(d, 'canh-ngoai.json')
        try:
            self.assertIsNone(mc.bao_cao.doc_canh_ngoai())
            for chu in ('{hong', '{"muc": {}}' + ' ' * 70000):
                with open(p, 'w', encoding='utf-8') as f:
                    f.write(chu)
                self.assertIsNone(mc.bao_cao.doc_canh_ngoai())
            with open(p, 'w', encoding='utf-8') as f:
                json.dump({'muc': {'orca-khong-mo': {'luc': time.time() - 60, 'moi': time.time(), 'chi_tiet': ''}}}, f)
            self.assertEqual([x['ma'] for x in mien.canh_ngoai_can_de_y(mc.bao_cao.doc_canh_ngoai(), time.time())], ['canh-ngoai-orca-khong-mo'])
        finally:
            mc.bao_cao.CANH_NGOAI = cu


@unittest.skipUnless(PS and os.name == 'nt', 'chỉ chạy trên Windows có PowerShell')
class TuDanhThuc(unittest.TestCase):
    def setUp(self):
        self.d = d = tempfile.mkdtemp(dir=TMP)
        for ten, chu in (('orca.cmd', ORCA_GIA), ('mo-orca.cmd', '@echo x>"%~dp0song.txt"\n'), ('khong-mo.cmd', '@exit /b 0\n'), ('song.txt', 'x'),
                         ('SO-BUOC.md', '- 24/12 10:00 LENH ANH: lam tiep\n'), ('lenh-de-xuat.txt', 'lenh'),
                         ('claude.json', '{"projects": {"C:/x": 1, "c:/x": 2}}')):   # khoá chỉ khác hoa thường: vẫn là JSON tốt
            with open(os.path.join(d, ten), 'w', encoding='utf-8', newline='\r\n') as f:
                f.write(chu)
        os.makedirs(os.path.join(d, 'sao'))
        self.han_muc(61, 81)

    def han_muc(self, chung, fable):
        xa = int(time.time()) + 86400
        with open(os.path.join(self.d, 'han-muc.json'), 'w', encoding='utf-8') as f:
            json.dump({'version': 1, 'series': {'local|claude|default|weekly': {'points': [[1, 5, xa], [2, chung, xa]]},
                                                'local|claude|default|fableWeekly': {'points': [[2, fable, xa]]}}}, f)

    def chay(self, app='mo-orca.cmd'):
        d = self.d
        r = subprocess.run([PS, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', TEP, '-SoBuoc', d + '\\SO-BUOC.md', '-TrangThai', d + '\\tt', '-Goc', d,
                            '-Orca', d + '\\orca.cmd', '-OrcaApp', os.path.join(d, app), '-ChoOrcaGiay', '6', '-HanMucTep', d + '\\han-muc.json',
                            '-CanhNgoai', d + '\\canh-ngoai.json', '-ClaudeJson', d + '\\claude.json', '-SaoDir', d + '\\sao', '-HongDir', d + '\\hong'],
                           capture_output=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])

    def doc(self, ten):
        try:
            with open(os.path.join(self.d, ten), encoding='utf-8-sig') as f:
                return f.read()
        except OSError:
            return ''

    def canh(self):
        return sorted((json.loads(self.doc('canh-ngoai.json') or '{}').get('muc') or {}))

    def test_han_muc_thap_mo_nguoi_lap_ke_hoach_goc_va_khong_dung_toi_claude_json_tot(self):
        self.chay()
        self.assertEqual(self.doc('goi.txt').split(), ['claude-opus-5-5', 'high'])
        self.assertEqual(self.canh(), [])
        self.assertFalse(os.path.exists(os.path.join(self.d, 'hong')))

    def test_han_muc_chung_tu_80_thi_doi_sang_fable_va_fable_du_100_thi_khong_mo(self):
        self.han_muc(82, 81)
        self.chay()
        self.assertEqual(self.doc('goi.txt').split(), ['claude-fable-5-2', 'high'])
        os.remove(os.path.join(self.d, 'goi.txt'))
        os.remove(os.path.join(self.d, 'tt'))
        self.han_muc(82, 100)
        self.chay()
        self.assertEqual(self.doc('goi.txt'), '')
        self.assertEqual(self.canh(), [])          # dừng theo luật, không phải sự cố

    def test_tep_han_muc_thieu_hong_hay_khong_co_so_do_thi_khong_mo_phien_va_bao(self):
        p = os.path.join(self.d, 'han-muc.json')
        for chu in (None, '{hong', '{"version": 1, "series": {}}'):
            os.remove(p)
            if chu is not None:
                with open(p, 'w', encoding='utf-8') as f:
                    f.write(chu)
            self.chay()
            self.assertEqual(self.doc('goi.txt'), '', chu)
            self.assertEqual(self.canh(), ['han-muc-khong-doc-duoc'], chu)
            self.assertIn('KHONG mo phien moi', self.doc('tu-danh-thuc.log'))
            if chu is None:
                open(p, 'w').close()
        self.han_muc(61, 81)                       # đọc lại được thì mục tự hết và phiên được mở
        self.chay()
        self.assertEqual(self.canh(), [])
        self.assertEqual(self.doc('goi.txt').split(), ['claude-opus-5-5', 'high'])

    def test_orca_khong_tra_loi_thi_mo_orca_roi_lam_tiep(self):
        os.remove(os.path.join(self.d, 'song.txt'))
        self.chay()
        self.assertIn('Orca da tra loi sau khi mo lai', self.doc('tu-danh-thuc.log'))
        self.assertEqual(self.doc('goi.txt').split(), ['claude-opus-5-5', 'high'])
        self.assertEqual(self.canh(), [])

    def test_mo_orca_van_khong_tra_loi_thi_bao_va_khong_mo_phien_roi_tu_het_khi_orca_song(self):
        os.remove(os.path.join(self.d, 'song.txt'))
        self.chay('khong-mo.cmd')
        self.assertEqual(self.canh(), ['orca-khong-mo'])
        self.assertEqual(self.doc('goi.txt'), '')
        self.chay()
        self.assertEqual(self.canh(), [])

    def test_claude_json_hong_thi_cat_ban_hong_va_chep_ban_sao_moi_nhat_con_doc_duoc(self):
        sao = os.path.join(self.d, 'sao')
        for i, chu in enumerate(('{"ban": "cu"}', '{"ban": "moi"}', '\0' * 40)):   # bản mới nhất cũng bị xoá trắng
            p = os.path.join(sao, '.claude.json.backup.%d' % i)
            with open(p, 'w', encoding='utf-8') as f:
                f.write(chu)
            os.utime(p, (NAY + i * 60, NAY + i * 60))
        with open(os.path.join(self.d, 'claude.json'), 'w', encoding='utf-8') as f:
            f.write('\0' * 64)
        self.chay()
        self.assertEqual(json.loads(self.doc('claude.json')), {'ban': 'moi'})
        hong = os.listdir(os.path.join(self.d, 'hong'))
        self.assertEqual(len(hong), 1)
        self.assertEqual(os.path.getsize(os.path.join(self.d, 'hong', hong[0])), 64)
        self.assertEqual(self.canh(), ['claude-json-hong'])
        self.assertEqual(self.doc('goi.txt').split(), ['claude-opus-5-5', 'high'])   # sửa xong vẫn đánh thức như thường

    def test_claude_json_hong_ma_khong_co_ban_sao_doc_duoc_thi_de_nguyen_va_bao(self):
        with open(os.path.join(self.d, 'claude.json'), 'w', encoding='utf-8') as f:
            f.write('{"dang do":')
        self.chay()
        self.assertEqual(self.doc('claude.json'), '{"dang do":')
        self.assertFalse(os.path.exists(os.path.join(self.d, 'hong')))
        self.assertEqual(self.canh(), ['claude-json-hong'])

    def test_dang_ky_orca_tu_mo_chi_dat_mot_loi_tat_kiem_va_go_duoc(self):
        chu = open(DANG_KY, encoding='utf-8-sig').read().lower()
        for cam in ('schtasks', 'scheduledtask', 'hklm', 'hkcu', 'currentversion\\run', 'autoadminlogon'):
            self.assertNotIn(cam, chu)
        tm = os.path.join(self.d, 'startup')
        os.makedirs(tm)

        def goi(*them):
            return subprocess.run([PS, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', DANG_KY, '-ThuMuc', tm, *them], capture_output=True, timeout=60).returncode
        self.assertEqual(goi('-OrcaApp', self.d + '\\khong-co.exe'), 2)
        self.assertEqual(goi('-Kiem'), 1)
        self.assertEqual(goi('-OrcaApp', self.d + '\\mo-orca.cmd'), 0)
        self.assertEqual(os.listdir(tm), ['Orca.lnk'])
        self.assertEqual(goi('-Kiem'), 0)
        self.assertEqual(goi('-Go'), 0)
        self.assertEqual(os.listdir(tm), [])
