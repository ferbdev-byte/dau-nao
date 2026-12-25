# -*- coding: utf-8 -*-
"""B243 (chủ 25/12/2026): mọi video page theo kiểu giấy cắt của video mẫu, 30 tới 40 giây, giọng đọc nữ, phụ đề lớn, -14 LUFS, qua readcheck.
Máy chủ xếp các cảnh theo kiểu kể và nhóm đề tài, Claude chỉ viết chữ; lịch cảnh bám theo mốc câu của giọng đã đọc; video kiểu cũ không đăng.
Bộ dựng chạy với công cụ giả (không chạy giọng đọc, Chrome, ffmpeg thật); trang cảnh chỉ được kiểm cú pháp bằng node."""
import shutil
import subprocess
import wave

from khung import *  # noqa: F401,F403
import test_b101_reels as b101
from thienkhu import reels

GIAY = reels.GOC_GIAY
NODE = shutil.which('node')


def doc_tep(*p):
    with open(os.path.join(GIAY, *p), encoding='utf-8') as f:
        return f.read()


def luot(kieu='meo-3-buoc', chu_de='tieu-huy-ho-so'):
    return dict(reels.chon_luot({'bai': []}, b101.THANG12, chu_de=chu_de), kieu=kieu)


def kich_ban(kieu='meo-3-buoc', chu_de='tieu-huy-ho-so'):
    lr = luot(kieu, chu_de)
    kb, ly = reels.doc_kich_ban(b101.dien_mau(reels.loi_dan_reel(lr, 'Tên page: Ví dụ')), lr)
    assert not ly, ly
    return kb


def lich_mau(n=8, noi=2.6):
    """n cảnh, mỗi cảnh hai câu (thẻ kết một câu, không phụ đề); mốc tính từ đầu tệp giọng như doc-ban.py ghi (lặng 0,1 giây đầu)."""
    ds = [[(0.1, 0.1 + noi / 2, ['Câu một của cảnh'], 'một'), (0.38 + noi / 2, 0.38 + noi, ['Câu hai', 'hai dòng'], '')] for _ in range(n - 1)]
    return ds + [[(0.1, 2.0, [], '')]]


class KhungCanh(unittest.TestCase):
    def test_moi_kieu_ke_co_tam_canh_mo_bang_moc_dong_bang_ket(self):
        js = doc_tep('canh.js')
        for k in reels.MAU_CANH:
            self.assertIn('  MAU.%s = (p, G, am) =>' % k, js, k)              # mẫu nào máy chủ xếp cũng có hàm vẽ
        for v in reels.VAT_GIAY:
            self.assertIn("    '%s': {" % v, js, v)
        for kieu in reels.KIEU:
            for y_te in (False, True):
                lr = luot(kieu, 'kim-tiem' if y_te else 'tieu-huy-ho-so')
                self.assertEqual(reels.la_y_te(lr), y_te)
                k = reels.khung_canh(lr)
                self.assertEqual((len(k), k[0], k[-1]), (8, 'moc', 'ket'), kieu)
                self.assertLessEqual(set(k), set(reels.MAU_CANH))
        self.assertTrue(reels.la_y_te({'chu_de': 'hoi-dap', 'de_tai': 'khách hỏi: phòng khám nhỏ có cần hợp đồng thu gom không'}))
        self.assertFalse(reels.la_y_te({'chu_de': 'tu-khoa-seo', 'de_tai': 'hủy hồ sơ cũ ở đâu'}))

    def test_loi_dan_giu_luat_su_that_va_mau_json(self):
        lr = dict(luot('theo-mua'), mua='don-nha')
        loi = reels.loi_dan_reel(lr, 'Hồ sơ page: X' + 'y' * 7000, ['Bài cũ một'], sua=({'tieu_de': 'cũ'}, 'Ngắn lại'))
        for chu in ('30 tới 40 giây', 'không "nhà máy"', 'Chất thải: chỉ nói thu gom', 'không chữ số', 'Không mở bằng tên công ty', 'dọn nhà cuối năm',
                    '=== DỮ KIỆN ĐƯỢC PHÉP DÙNG ===', '=== YÊU CẦU CỦA CHỦ ===\nNgắn lại', 'Bài cũ một', 'hashtag'):
            self.assertIn(chu, loi)
        self.assertNotIn('y' * 6001, loi)                                    # dữ kiện cắt ở 6000 ký tự
        mau = json.loads(loi[loi.rindex('\n{') + 1:])
        self.assertEqual([x['mau'] for x in mau['canh']], list(reels.khung_canh(lr)))
        self.assertNotIn('cau', mau['canh'][-1])                             # thẻ kết: máy chủ tự đọc tên công ty
        self.assertEqual(mau['canh'][0]['vat'], '|'.join(reels.VAT_GIAY))


class DocKichBan(unittest.TestCase):
    def test_hashtag_va_khoa_kieu_cu(self):
        lr = dict(luot(), hook='câu mở cũ', ket='câu chốt cũ', dap_an=1)       # viết lại từ kịch bản kiểu cũ: bỏ ô cũ
        j = json.loads(b101.dien_mau(reels.loi_dan_reel(lr, '')))
        j['hashtag'] = ['#Hồ Sơ!', 'x', 'TiêuHủy', 'A1', 'B2', 'C3']
        kb, ly = reels.doc_kich_ban(json.dumps(j, ensure_ascii=False), lr)
        self.assertEqual(ly, '')
        self.assertEqual(kb['hashtag'], ['HồSơ', 'TiêuHủy', 'A1'])           # bỏ ký tự lạ, bỏ thẻ một ký tự, xét 4 mục đầu
        self.assertFalse({'hook', 'ket', 'dap_an'} & set(kb))

    def test_tu_choi_it_am_tiet_va_the_ket_co_so(self):
        lr = luot()
        j = json.loads(b101.dien_mau(reels.loi_dan_reel(lr, '')))
        ngan = json.loads(json.dumps(j))
        for c in ngan['canh'][:-1]:
            c['cau'] = [{'doc': 'Ngắn quá nè', 'hien': 'Ngắn quá nè', 'vang': ''}]
        self.assertIn('cần %d tới %d' % (reels.AM_MIN, reels.AM_MAX), reels.doc_kich_ban(json.dumps(ngan, ensure_ascii=False), lr)[1])
        j['canh'][-1]['nhan_manh'] = 'trong 24 giờ'
        self.assertIn('thẻ kết còn chữ số', reels.doc_kich_ban(json.dumps(j, ensure_ascii=False), lr)[1])

    def test_chu_tren_man_cho_cong_kiem(self):
        kb = kich_ban('hai-lap-3')                       # tài liệu: có cảnh đốt, niêm phong, máy hủy (bìa "HỒ SƠ" vẽ sẵn)
        chu = reels.chu_tren_man(kb).split('\n')
        self.assertIn('Cảnh này nói một điều nhỏ mà ai cũng nên nhớ nha', chu)    # lời đọc
        self.assertIn('Cảnh này nói một điều nhỏ', chu)                          # phụ đề
        self.assertIn('Chữ ngắn', chu)                                           # chữ trên hình (nhãn, dấu, tiêu đề)
        self.assertIn('HỒ SƠ', chu)
        for ma in ('giay', 'rac', 'vang', 'moc', 'ket'):
            self.assertNotIn(ma, chu)                                            # mã không phải chữ hiện ra
        y = kich_ban('hai-lap-3', 'kim-tiem')
        y['canh'][1]['mon'][0]['vat'] = 'bia-y-te'
        self.assertIn('HỒ SƠ\nBỆNH ÁN', reels.chu_tren_man(y))
        cu = {'hook': 'Mở cũ', 'ket': 'Chốt cũ', 'canh': [{'chu': 'Chữ cũ', 'thoai': 'Thoại cũ', 'vat': 'tv'}]}
        self.assertEqual(set(reels.chu_tren_man(cu).split('\n')) - {''}, {'Mở cũ', 'Chốt cũ', 'Chữ cũ', 'Thoại cũ'})

    def test_cau_doc_cho_blog_va_de_tai_hoi_dap(self):
        self.assertEqual(reels.cau_doc(kich_ban())[:2], ['Hồ sơ cũ để đâu mới đúng?', 'Cảnh này nói một điều nhỏ mà ai cũng nên nhớ nha'])
        self.assertEqual(len(reels.cau_doc(kich_ban())), 7)                              # thẻ kết không có câu đọc riêng
        self.assertEqual(reels.cau_doc({'canh': [{'thoai': 'Câu một'}, {'chu': 'x'}, 'lạ']}), ['Câu một'])     # kịch bản kiểu cũ
        from thienkhu import hoi_dap
        self.assertNotIn('hook', hoi_dap.de_tai('Có thu gom ở xa không?'))             # B243: kịch bản không còn ô "hook"

    def test_loi_doc_va_ten_hai_dong(self):
        d = reels.loi_doc(kich_ban(), 'Công Ty Ví Dụ')
        self.assertEqual([x['ma'] for x in d], ['c%d' % i for i in range(1, 9)])
        self.assertEqual(d[-1]['cau'], ['Công Ty Ví Dụ.', 'Tiêu hủy tài liệu kín và đúng cách.'])
        self.assertEqual(d[1]['cau'], ['Cảnh này nói một điều nhỏ mà ai cũng nên nhớ nha'])
        self.assertEqual(reels.ten_hai_dong('Ví Dụ Xanh'), ['Ví Dụ', 'Xanh'])
        self.assertEqual(reels.ten_hai_dong('Công Ty Ví Dụ Xanh'), ['Công Ty', 'Ví Dụ Xanh'])
        self.assertEqual(reels.ten_hai_dong('Mẫu'), ['Mẫu', ''])


class LichCanh(unittest.TestCase):
    def test_xep_theo_moc_giong(self):
        dur, cut, pd, noi = reels.xep_lich(lich_mau())
        self.assertEqual(cut[0], 0)
        dai = [b - a for a, b in zip(cut, cut[1:] + [dur])]
        for i, d in enumerate(dai):
            self.assertLess(abs(d * reels.FPS - round(d * reels.FPS)), 0.01)             # mỗi cảnh tròn khung hình
            self.assertGreaterEqual(round(d, 3), 3.2 if i == 0 else 3.5)
            self.assertAlmostEqual(noi[i], cut[i] + (0.12 if i == 0 else 0.18) - 0.1, places=3)   # lời bắt đầu sau quãng lặng đầu cảnh
        self.assertEqual({q['c'] for q in pd}, set(range(7)))                            # thẻ kết không có phụ đề
        for q, r in zip(pd, pd[1:]):
            self.assertLess(q['s'], q['e'])
            self.assertLessEqual(q['e'], r['s'])                                         # phụ đề không chồng nhau
        cuoi = [q for q in pd if q['c'] == 0][-1]
        self.assertAlmostEqual(cuoi['e'], cut[1] - 0.06, places=3)                       # câu cuối giữ tới hết cảnh
        self.assertEqual(pd[0], {'c': 0, 's': 0.07, 'e': pd[0]['e'], 'l': ['Câu một của cảnh'], 'k': 'một'})

    def test_keo_cho_du_30_giay_va_chan_qua_dai(self):
        dur = reels.lich_video(lich_mau(noi=1.0))[0]
        self.assertGreaterEqual(dur, reels.GIAY_MIN)
        self.assertLessEqual(dur, reels.GIAY_MIN + 0.5)
        with self.assertRaises(reels.LoiDung) as e:
            reels.lich_video(lich_mau(noi=5.5))
        self.assertIn('dài quá', str(e.exception))
        with self.assertRaises(reels.LoiDung) as e:
            reels.lich_video(lich_mau(n=3, noi=1.0))
        self.assertIn('ngắn quá', str(e.exception))

    def test_du_lieu_js(self):
        js = reels.du_lieu_js(dict(kich_ban(), tieu_de='a</script>b'), reels.xep_lich(lich_mau()), ['Ví Dụ', 'Xanh'], 'anh/logo.png')
        self.assertNotIn('</script>', js)
        for k in ('DUR', 'CUT', 'PHU_DE', 'KB', 'XEM'):
            self.assertIn('export const %s = ' % k, js)
        self.assertNotIn('"cau"', js)                                                   # trang không cần lời đọc
        self.assertIn('"ten": ["Ví Dụ", "Xanh"], "logo": "anh/logo.png"', js)


class TrangCanh(unittest.TestCase):
    def test_tep_trang_va_phong_kem_giay_phep(self):
        for x in ('index.html', 'chung.js', 'canh.js', 'soat.mjs', 'tron.py', 'fonts/BalooBLS.ttf', 'fonts/OFL-Baloo2.txt', 'fonts/OFL-BeVietnamPro.txt'):
            self.assertTrue(os.path.isfile(os.path.join(GIAY, x)), x)
        self.assertIn("import * as L from './du-lieu.js';", doc_tep('index.html'))
        self.assertFalse(os.path.exists(os.path.join(GIAY, 'du-lieu.js')))           # sinh theo từng video
        chung = doc_tep('chung.js')
        self.assertIn('const DANG = %s;' % json.dumps(list(reels.DANG_LINH_VAT)).replace('"', "'"), chung)
        self.assertIn("'Video minh họa'", chung)
        self.assertIn('huyHieu(A.logo, 962, 167, 46)', chung)                         # logo góc phải trên, trừ thẻ kết
        for x in ('chung.js', 'canh.js'):
            self.assertNotIn('Math.random(', doc_tep(x))                             # mọi hình là hàm của thời gian

    @unittest.skipUnless(NODE, 'máy không có node')
    def test_node_doc_duoc_cac_tep(self):
        d = tempfile.mkdtemp(dir=TMP)
        for x, ra in (('chung.js', 'chung.mjs'), ('canh.js', 'canh.mjs'), ('soat.mjs', 'soat.mjs')):
            shutil.copy2(os.path.join(GIAY, x), os.path.join(d, ra))         # .mjs: node đọc như mô-đun ES ở mọi bản
            r = subprocess.run([NODE, '--check', os.path.join(d, ra)], capture_output=True, timeout=60)
            self.assertEqual(r.returncode, 0, (x, r.stderr[-400:]))
        with open(os.path.join(d, 'du-lieu.mjs'), 'w', encoding='utf-8') as f:
            f.write(reels.du_lieu_js(kich_ban(), reels.xep_lich(lich_mau()), ['A', 'B'], 'anh/logo.png'))
        r = subprocess.run([NODE, '--input-type=module', '-e', "const m = await import('./du-lieu.mjs'); console.log(JSON.stringify([m.CUT.length, m.KB.canh.length, m.XEM.ten]))"],
                           cwd=d, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-400:])
        self.assertEqual(json.loads(r.stdout), [8, 8, ['A', 'B']])


class BoDung(unittest.TestCase):
    """dung() với công cụ giả: _chay giả làm phần việc của từng bước (giọng đọc ghi wav và mốc từ; soát ghi tiếng động; đo tiếng trả số)."""
    def setUp(self):
        d = self.d = tempfile.mkdtemp(dir=TMP)
        os.makedirs(os.path.join(d, 'eng'))
        os.makedirs(os.path.join(d, 'lv'))
        for x in reels.DANG_LINH_VAT:
            with open(os.path.join(d, 'lv', 'linh-vat-%s.jpg' % x), 'wb') as f:
                f.write(b'\xff\xd8\xff jpg')
        with open(os.path.join(d, 'doc-ban.py'), 'w') as f:
            f.write('#')
        self.cc = {'explainer': os.path.join(d, 'eng'), 'python': sys.executable, 'giong': sys.executable, 'doc_giong': os.path.join(d, 'doc-ban.py'),
                   'linh_vat': os.path.join(d, 'lv'), 'node': sys.executable, 'ffmpeg': sys.executable}
        self.lenh, self.trang, self.rc, self.lufs, self.sai_loi = [], {}, '{"passed": true}', ['-14.4', '-14.0'], False
        self.cu = reels._chay
        reels._chay = self.chay

    def tearDown(self):
        reels._chay = self.cu

    def chay(self, lenh, cwd, env, het_gio):
        self.lenh.append(lenh)
        if len(lenh) > 8 and str(lenh[4]).endswith('doc-ban.py'):          # giọng: mỗi đoạn một wav (48 kHz, 2 kênh, 16 bit) và json mốc từng từ
            with open(lenh[6], encoding='utf-8') as f:
                loi = json.load(f)
            os.makedirs(lenh[7])
            for x in loi:
                t, w = 0.1, []
                for c in x['cau']:
                    for tu in c.split():
                        w.append({'text': tu, 'start': round(t, 3), 'end': round(t + 0.26, 3)})
                        t += 0.26
                    t += 0.28
                with open(os.path.join(lenh[7], x['ma'] + '.json'), 'w', encoding='utf-8') as f:
                    json.dump({'engine': 'vieneu', 'text': ' '.join(x['cau']) + (' sai' if self.sai_loi else ''), 'words': w}, f, ensure_ascii=False)
                with wave.open(os.path.join(lenh[7], x['ma'] + '.wav'), 'wb') as f:
                    f.setnchannels(2)
                    f.setsampwidth(2)
                    f.setframerate(48000)
                    f.writeframes(b'\x01\x00' * 2 * int((t + 0.1) * 48000))
        elif str(lenh[1]).endswith('soat.mjs'):
            tr = os.path.dirname(lenh[1])
            self.trang = {x: os.path.isfile(os.path.join(tr, x)) for x in ('du-lieu.js', 'anh/logo.png', 'anh/linh-vat-quyet.jpg', 'fonts/BalooBLS.ttf')}
            with open(os.path.join(tr, 'du-lieu.js'), encoding='utf-8') as f:
                self.du_lieu = f.read()
            with open(lenh[3], 'w', encoding='utf-8') as f:
                json.dump({'duration': 33.0, 'events': [{'t': 0.5, 'sfx': 'pop', 'gain': 0.6}], 'chu': [], 'loi': []}, f)
        elif str(lenh[1]).endswith('readcheck.mjs'):
            return self.rc
        elif 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json' in lenh:
            return 'x\n{\n "input_i" : "%s", "input_tp" : "-2.0", "input_lra" : "3.1", "input_thresh" : "-24.6", "target_offset" : "0.1"\n}\n' % self.lufs.pop(0)
        return ''

    def dung(self, logo=b'\x89PNG\r\n\x1a\n...'):
        return reels.dung(kich_ban(), os.path.join(self.d, 'video'), 'Công Ty Ví Dụ', '0900000000', logo=logo, chrome=sys.executable, cong_cu=self.cc)

    def test_dung_du_buoc(self):
        giay = self.dung()
        self.assertTrue(reels.GIAY_MIN <= giay <= reels.GIAY_MAX, giay)
        self.assertTrue(all(self.trang.values()), self.trang)
        self.assertIn('"ten": ["Công Ty", "Ví Dụ"]', self.du_lieu)
        self.assertEqual(len(self.lenh), 9)              # giọng, soát, readcheck, trộn, dựng hình, đo tiếng, ghép, đo lại, ảnh đầu
        tts, soat, rc, tron, hinh, _, ghep, _, anh = self.lenh
        self.assertEqual((tts[5], tts[-1]), ('Mỹ Duyên', '1.2'))                         # giọng Mỹ Duyên, tốc độ 1,2 lần
        self.assertTrue(soat[1].endswith('soat.mjs') and rc[1].endswith('readcheck.mjs') and hinh[1].endswith('render-video.mjs'))
        self.assertTrue(tron[4].endswith('tron.py'))
        self.assertIn(tron[-1], set(reels.NHAC_NEN.values()))
        self.assertIn(reels.MAU_BT709, ghep)
        af = ghep[ghep.index('-af') + 1]
        self.assertTrue(af.startswith('loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=-14.4:') and af.endswith(':linear=true'), af)
        self.assertEqual((ghep[-1], anh[-1]), (os.path.join(self.d, 'video.mp4'), os.path.join(self.d, 'video.png')))

    def test_readcheck_truot_hay_tieng_lech_thi_dung(self):
        self.rc = '{"passed": false}'
        with self.assertRaises(reels.LoiDung) as e:
            self.dung()
        self.assertIn('readcheck', str(e.exception))
        self.rc, self.lufs = '{"passed": true}', ['-14.4', '-20.0']
        with self.assertRaises(reels.LoiDung) as e:
            self.dung()
        self.assertIn('LUFS', str(e.exception))

    def test_giong_khong_khop_loi_va_thieu_cong_cu(self):
        self.sai_loi = True
        with self.assertRaises(reels.LoiDung) as e:
            self.dung()
        self.assertIn('không khớp lời', str(e.exception))
        with self.assertRaises(reels.LoiDung) as e:
            self.dung(logo=b'')
        self.assertIn('logo', str(e.exception))
        os.remove(os.path.join(self.d, 'lv', 'linh-vat-lo.jpg'))
        with self.assertRaises(reels.LoiDung) as e:
            self.dung()
        self.assertIn('linh-vat-lo.jpg', str(e.exception))
        with self.assertRaises(reels.LoiDung) as e:
            reels.dung(kich_ban(), os.path.join(self.d, 'v'), 'A', '', logo=b'x', chrome=os.path.join(TMP, 'khong-co-chrome.exe'), cong_cu={})
        self.assertIn('Máy chủ thiếu', str(e.exception))
        self.assertIn('reels_cong_cu', str(e.exception))


class VideoKieuCu(unittest.TestCase):
    def reel(self):
        p, g, goi, _, _ = b101.reel_moi()
        p.kiem(None, time.time())
        p.soan(time.time(), tay=True)
        b101.cho_dung(p)
        return p, g, goi

    def doi(self, p, bai=None, **k):
        so = p._doc()
        b = so['bai'][0]
        b.update(bai or {})
        b['kich_ban'] = dict(b['kich_ban'], **k)
        p._ghi(so)
        return b['ma']

    def test_kieu_cu_khong_dang(self):
        p, g, _ = self.reel()
        self.assertEqual(b101.bai(p)['kiem'], [])
        self.doi(p, phong_cach='lemo-mid-century')
        so = p._doc()
        self.assertTrue(p._kiem(so, so['bai'][0], time.time())[0].startswith('Video kiểu cũ, không đăng nữa. Gần giờ đăng'))
        b101.toi_gio(p)
        r = p.dang_den_han(time.time())
        self.assertIn('Video kiểu cũ', r.get('error', ''), r)
        self.assertEqual(b101.bai(p)['tt'], 'truot')
        self.assertFalse([x for x in g.goi_ds if x[0] == 'POST' and (x[3] or {}).get('video_state') == 'PUBLISHED'])
        self.assertFalse(reels.kieu_cu({'media': 'video', 'kich_ban': {'phong_cach': 'giay-cat-dan'}}))      # giấy cắt làm tay (B235) vẫn đăng
        self.assertTrue(reels.kieu_cu({'media': 'video', 'kich_ban': {'phong_cach': '3d-bong-bay'}}))
        self.assertFalse(reels.kieu_cu({'media': 'anh'}))

    def test_lam_lai_kieu_cu_gan_gio_dang(self):
        p, _, goi = self.reel()
        now = time.time()
        ma = self.doi(p, bai={'cho_luc': now + 3 * 86400}, phong_cach='lemo-mid-century')
        self.assertIsNone(p._can_doi(p._doc(), now))                                  # còn xa giờ đăng: chưa làm lại
        self.doi(p, bai={'cho_luc': now + 86400}, kieu='seri')
        self.assertIsNone(p._can_doi(p._doc(), now))                                  # video làm tay: không làm lại
        self.doi(p, kieu='hieu-lam')
        self.assertEqual(p._can_doi(p._doc(), now)['ma'], ma)
        r = p.soan(now)
        self.assertIn('Đã làm lại thành video', r.get('msg', ''), r)
        b101.cho_dung(p)
        b = b101.bai(p, ma)
        self.assertEqual((b['kich_ban']['phong_cach'], b['cho_luc'], b['doi_lan'], b['video']['tt'], b['kiem']),
                         (reels.PHONG_CACH, now + 86400, 1, 'xong', []))
        self.assertEqual(len(goi), 2)
        self.assertIsNone(p._can_doi(p._doc(), now))

    def test_may_chu_noi_cong_cu_tu_cau_hinh(self):
        with open(os.path.join(HERE, 'thienkhu', 'may_chu', 'phong.py'), encoding='utf-8') as f:
            src = f.read()
        self.assertIn("dung_video=lambda *a, **k: reels.dung(*a, cong_cu=conf('reels_cong_cu', None, {}) or {}, **k)", src)


if __name__ == '__main__':
    unittest.main()
