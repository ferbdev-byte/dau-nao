# -*- coding: utf-8 -*-
"""B101: bài page Facebook là video Reel. Luật chống nhàm (2 kiến thức : 1 vui, không lặp chủ đề trong 10 bài, không lặp kiểu kể hai bài liền,
kiểu kém hai lần thì tạm bỏ, theo mùa chỉ trong mùa), đọc kịch bản Claude trả, sinh score.js và film.js, dựng lỗi thì bài nằm nháp có lý do
(không bao giờ thay bằng thẻ chữ), đăng dạng Reel hay video thường. Graph API, Claude và bộ dựng đều giả: không gọi mạng, không chạy Chrome."""
import re
import shutil
import subprocess

from khung import *  # noqa: F401,F403
import test_b95_truyen_thong as b95
from thienkhu import reels
from thienkhu.phong import facebook as fbm

NODE = shutil.which('node')
THANG7, THANG12 = time.mktime((2026, 6, 1, 9, 0, 0, 0, 0, -1)), time.mktime((2026, 12, 14, 9, 0, 0, 0, 0, -1))


def nk_tu(ds):
    return {'bai': [dict(x) for x in ds]}


def chay_luot(n, now, nk=None):
    """n lượt chọn liền nhau, mỗi lượt ghi vào nhật ký như máy chủ ghi."""
    nk = nk or {'bai': []}
    for i in range(n):
        lr = reels.chon_luot(nk, now + i * 2 * 86400)
        nk['bai'].append(dict(lr, ma='f%d' % (1000000 + i), tt='da-dang'))
    return nk['bai']


def dien_mau(loi, hook='Pin cũ để đâu mới đúng?'):
    """Claude giả: lấy mẫu JSON ở cuối lời dặn, điền chữ ngắn vào mọi chỗ "..."."""
    j = json.loads(loi[loi.rindex('\n{') + 1:])
    dem = [0]

    def chu(k):
        dem[0] += 1
        return {'vat': 'pin', 'gio': '7:30', 'thoai': 'Câu thoại vui thứ %d nè' % dem[0], 'chu': 'Dòng chữ trên màn thứ %d' % dem[0]}.get(k, '')
    j.update(tieu_de='Một mẹo nhỏ cho nhà gọn 🙂', chu_bai='Gom đồ cũ đúng chỗ cho nhà thoáng hơn.', hook=hook, ket='Gọn nhà hôm nay nha!')
    j['canh'] = [{k: chu(k) for k in o} for o in j['canh']]
    return json.dumps(j, ensure_ascii=False)


class LuatChongLap(unittest.TestCase):
    def test_ti_le_hai_kien_thuc_mot_vui_va_khong_lap(self):
        ds = chay_luot(18, THANG7)
        self.assertEqual([b['loai'] for b in ds[:6]], ['kien-thuc', 'kien-thuc', 'vui'] * 2)
        self.assertEqual(sum(b['loai'] == 'vui' for b in ds), 6)
        for i in range(len(ds)):
            gan = [b['chu_de'] for b in ds[max(0, i - reels.GAN):i]]
            self.assertNotIn(ds[i]['chu_de'], gan, 'lặp chủ đề trong %d bài gần nhất' % reels.GAN)
        for a, b in zip(ds, ds[1:]):
            self.assertNotEqual(a['kieu'], b['kieu'], 'hai bài liền cùng kiểu kể')
        self.assertNotIn('de-mai', [b['chu_de'] for b in ds[:10]])      # chủ đề video mẫu đã làm: để sau
        self.assertGreaterEqual(len({b['kieu'] for b in ds}), 5)

    def test_theo_mua_chi_trong_mua(self):
        self.assertNotIn('theo-mua', [b['kieu'] for b in chay_luot(20, THANG7)])
        ds = [b for b in chay_luot(20, THANG12) if b['kieu'] == 'theo-mua']
        self.assertTrue(ds)
        self.assertEqual(ds[0]['mua'], 'don-nha')                         # tháng 12; 40 ngày sau là tháng 1 (Tết)
        self.assertLessEqual({b['mua'] for b in ds}, {'don-nha', 'tet'})
        self.assertIn('dọn nhà cuối năm', reels.loi_dan_reel(ds[0], ''))

    def test_kieu_kem_hai_lan_lien_thi_tam_bo_hai_tuan(self):
        now = THANG7
        ds = [{'kieu': k, 'chu_de': 'x%d' % i, 'loai': 'kien-thuc', 'luc_dang': now - (10 - i) * 86400, 'so': {'xem_3s': s, 'xem_het': 0, 'tuong_tac': 0}}
              for i, (k, s) in enumerate([('meo-3-buoc', 100), ('hieu-lam', 120), ('do-vui', 20), ('truoc-sau', 110), ('do-vui', 15), ('mot-ngay', 400)])]
        bo, tot = reels.danh_gia(nk_tu(ds), now)
        self.assertIn('do-vui', bo)
        self.assertAlmostEqual(bo['do-vui'], ds[4]['luc_dang'] + reels.TAM_BO)
        self.assertIn('mot-ngay', tot)
        nk = nk_tu(ds + [{'kieu': 'hai-lap-3', 'chu_de': 'y', 'loai': 'vui'}])
        self.assertEqual(reels.chon_luot(nk, now)['kieu'], 'mot-ngay')     # kiểu tốt được chọn lại (biến thể: chủ đề, màu, nhạc khác)
        for i in range(8):
            nk['bai'].append(dict(reels.chon_luot(nk, now), tt='nhap'))
            self.assertNotEqual(nk['bai'][-1]['kieu'], 'do-vui')
        self.assertEqual(reels.danh_gia(nk_tu(ds), now + reels.TAM_BO + 86400)[0], {})     # hết hai tuần thì dùng lại
        self.assertEqual(reels.danh_gia(nk_tu(ds[:2]), now), ({}, set()))                   # chưa đủ số liệu: không đánh giá

    def test_bai_bo_khong_tinh_va_cai_tien_mo_moi_tuan(self):
        ds = chay_luot(3, THANG7)
        ds[-1]['tt'] = 'bo'
        lr = reels.chon_luot({'bai': ds}, THANG7)
        self.assertEqual(lr['chu_de'], ds[-1]['chu_de'])        # bài đã bỏ không giữ chủ đề
        self.assertEqual(reels.chon_luot({}, THANG7, THANG7 - 3 * reels.TUAN)['cap'], 3)
        self.assertEqual(reels.chon_luot({}, THANG7, THANG7 - 40 * reels.TUAN)['cap'], len(reels.CAI_TIEN) - 1)
        tuan = [reels.chon_luot({}, THANG7 + i * reels.TUAN) for i in range(2)]
        self.assertNotEqual([(x['bang_mau'], x['nhac']['the_loai']) for x in tuan][0], [(x['bang_mau'], x['nhac']['the_loai']) for x in tuan][1])


class KichBan(unittest.TestCase):
    def luot(self, kieu):
        return dict(reels.chon_luot({}, THANG12), kieu=kieu)

    def test_doc_kich_ban_moi_kieu(self):
        for kieu in reels.KIEU:
            lr = self.luot(kieu)
            kb, ly = reels.doc_kich_ban('Đây nè:\n' + dien_mau(reels.loi_dan_reel(lr, 'Tên page: Ví dụ')) + '\nhết', lr)
            self.assertEqual(ly, '', kieu)
            self.assertEqual(len(kb['canh']), len(reels.KIEU[kieu][2]))
            self.assertNotIn('vat_goi_y', kb)
            canh, bars, bpm = reels.dong_thoi_gian(kb)
            self.assertEqual((canh[0]['loai'], canh[-1]['loai']), ('hook', 'ket'))
            giay = 0.25 + bars * 4 * 60.0 / bpm + 0.4
            self.assertTrue(15 <= giay <= 30, '%s dài %.1f giây' % (kieu, giay))

    def test_tu_choi_kich_ban_sai(self):
        lr = self.luot('hai-lap-3')
        tot = json.loads(dien_mau(reels.loi_dan_reel(lr, '')))
        for sua, chu in ((dict(tot, canh=tot['canh'][:2]), 'cần đúng 4 ô'), (dict(tot, hook='x' * 61), '"hook" dài quá'), (dict(tot, ket=''), 'thiếu "ket"')):
            kb, ly = reels.doc_kich_ban(json.dumps(sua, ensure_ascii=False), lr)
            self.assertIsNone(kb)
            self.assertIn(chu, ly)
        self.assertEqual(reels.doc_kich_ban('không có gì', lr)[0], None)
        tot['canh'][0]['vat'] = 'may-bay'
        kb, _ = reels.doc_kich_ban(json.dumps(tot, ensure_ascii=False), lr)
        self.assertIn(kb['canh'][0]['vat'], reels.VAT)                          # vật lạ thì thay bằng vật gợi ý, không vẽ thứ không có
        lv = self.luot('do-vui')
        dv = json.loads(dien_mau(reels.loi_dan_reel(lv, '')))
        self.assertIn('dap_an', reels.doc_kich_ban(json.dumps(dict(dv, dap_an=5)), lv)[1])
        lm = self.luot('mot-ngay')
        mn = json.loads(dien_mau(reels.loi_dan_reel(lm, '')))
        mn['canh'][1]['gio'] = 'trưa'
        self.assertIn('giờ phải dạng', reels.doc_kich_ban(json.dumps(mn, ensure_ascii=False), lm)[1])

    def test_chu_bai_chi_co_so_va_zalo(self):
        lr = self.luot('meo-3-buoc')
        kb, _ = reels.doc_kich_ban(dien_mau(reels.loi_dan_reel(lr, '')), lr)
        chu = reels.chu_bai(kb, '0876789252')
        self.assertTrue(chu.startswith(kb['tieu_de']))
        self.assertIn('087.678.9252 · Zalo: zalo.me/0876789252', chu)
        self.assertEqual(reels.so_dep('+84 876 789 252'), '087.678.9252')
        self.assertEqual(reels.so_dep('123'), '')
        self.assertNotIn('Zalo', reels.chu_bai(kb, ''))
        loi = reels.loi_dan_reel(lr, '')
        self.assertIn('Không ghi giá', loi)
        self.assertIn('Không mở bằng tên công ty', loi)


class SinhScoreFilm(unittest.TestCase):
    def kb(self, kieu, cap=6):
        lr = dict(reels.chon_luot({}, THANG12), kieu=kieu, cap=cap)
        return reels.doc_kich_ban(dien_mau(reels.loi_dan_reel(lr, '')), lr)[0]

    def test_score_va_film_tu_kich_ban(self):
        kb = self.kb('hai-lap-3', cap=0)
        sc = reels.sinh_score(kb, 'Công ty mẫu', '0876789252')
        self.assertIn("FORMAT = '9:16'", sc)
        self.assertIn('"cty": "Công ty mẫu"', sc)
        self.assertIn('"so": "087.678.9252"', sc)
        self.assertIn(json.dumps(kb['hook'], ensure_ascii=False), sc)
        self.assertIn(json.dumps(reels.BANG_MAU[kb['bang_mau']][0]), sc)
        fm = reels.sinh_film(kb)
        self.assertEqual(fm.count('R.canh.'), len(reels.dong_thoi_gian(kb)[0]))
        self.assertIn('R.nhan(ctx)', fm)                                    # nhãn "Video minh họa" vẽ trên mọi khung
        self.assertNotIn('Shots.push', fm)                                  # bậc 0: chưa có máy quay đẩy
        self.assertIn('Shots.push', reels.sinh_film(self.kb('hai-lap-3', cap=1)))
        self.assertGreater(len(set(re.findall(r"in: '(\w+)'", reels.sinh_film(self.kb('meo-3-buoc', cap=2))))), 1)
        with open(os.path.join(reels.GOC_MAU, 'thu-vien.js'), encoding='utf-8') as f:
            tv = f.read()
        self.assertIn("'Video minh họa'", tv)
        hook = tv[tv.index('    hook(ctx, t, c) {'):tv.index('    chong(ctx, t, c) {')]
        self.assertNotIn('LOGO', hook)                                      # không mở video bằng logo
        for p in ('index.html', 'song.js', 'dung.js', 'thu-vien.js', 'assets/BalooBLS.ttf', 'assets/OFL-Baloo2.txt', 'engine/render.js'):
            self.assertTrue(os.path.isfile(os.path.join(reels.GOC_MAU, p)), p)
        self.assertFalse(os.path.exists(os.path.join(reels.GOC_MAU, 'score.js')))     # score.js, film.js sinh theo từng video

    @unittest.skipUnless(NODE, 'máy không có node')
    def test_node_doc_duoc_score_va_film_moi_kieu(self):
        d = tempfile.mkdtemp(dir=TMP)
        for kieu in reels.KIEU:
            kb = self.kb(kieu)
            with open(os.path.join(d, 'score.js'), 'w', encoding='utf-8') as f:
                f.write(reels.sinh_score(kb, 'Công ty mẫu', '0876789252'))
            with open(os.path.join(d, 'film.js'), 'w', encoding='utf-8') as f:
                f.write(reels.sinh_film(kb))
            if not os.path.isdir(os.path.join(d, 'engine')):
                shutil.copytree(os.path.join(reels.GOC_MAU, 'engine'), os.path.join(d, 'engine'))
            r = subprocess.run([NODE, '-e', 'const s=require("./score.js");console.log(JSON.stringify({d:s.DURATION,c:s.CANH.map(c=>[c.loai,c.t0]),n:s.SFX.length}))'],
                               cwd=d, capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)
            j = json.loads(r.stdout)
            self.assertTrue(15 <= j['d'] <= 30, '%s dài %s giây' % (kieu, j['d']))
            self.assertEqual(j['c'][0][0], 'hook')
            self.assertLess(j['c'][0][1], 0.5)                              # câu mở đầu hiện trong giây đầu
            self.assertGreater(j['n'], 3)
            self.assertEqual(subprocess.run([NODE, '--check', 'film.js'], cwd=d, capture_output=True, timeout=60).returncode, 0, kieu)
        for x in ('thu-vien.js', 'song.js', 'dung.js'):
            self.assertEqual(subprocess.run([NODE, '--check', os.path.join(reels.GOC_MAU, x)], capture_output=True, timeout=60).returncode, 0, x)

    def test_dung_thieu_cong_cu_thi_bao_loi_bang_chu(self):
        with self.assertRaises(reels.LoiDung) as e:
            reels.dung(self.kb('do-vui'), os.path.join(TMP, 'x'), 'A', '0876789252', chrome=os.path.join(TMP, 'khong-co-chrome.exe'))
        self.assertIn('Chrome', str(e.exception))


class GraphReel(b95.GraphGia):
    def __init__(self):
        b95.GraphGia.__init__(self)
        self.tai = []

    def goi(self, ma, duong, tham=None, phuong='GET', truong=None, tep=None):
        if duong.endswith(('/video_reels', '/videos', '/video_insights')):
            self.goi_ds.append((phuong, duong, ma, truong, tep))
            if (phuong, duong) in self.loi:
                raise self.loi[(phuong, duong)]
            if duong.endswith('/videos'):
                return {'id': '888'}
            if duong.endswith('/video_insights'):
                v = {'total_video_views': 500, 'total_video_complete_views': 90, 'post_video_social_actions': {'like': 7, 'share': 2}}.get(tham['metric'])
                if v is None:
                    raise fbm.LoiFB('chỉ số không có', 100)
                return {'data': [{'values': [{'value': v}]}]}
            if truong.get('upload_phase') == 'start':
                return {'video_id': '777', 'upload_url': 'https://rupload.facebook.com/video-upload/v24.0/777'}
            return {'success': True}
        return b95.GraphGia.goi(self, ma, duong, tham, phuong, truong, tep)

    def tai_len(self, ma, url, du_lieu):
        self.tai.append((ma, url, du_lieu))


def dung_tot(kb, ra, cty='', sdt='', logo=b'', chrome='', web=''):
    for duoi, d in (('.mp4', b'\x00\x00\x00 ftypisom' + b'\x00' * 64), ('.png', b95.PNG)):
        with open(ra + duoi, 'wb') as f:
            f.write(d)
    return 21.5


def reel_moi(dung=dung_tot, graph=None, tra=None, d=None):
    d = d or tempfile.mkdtemp(dir=TMP)          # B231: cùng thư mục = máy chủ chạy lại trên sổ cũ
    g, goi, the = graph or GraphReel(), [], []

    def nghi(loi):
        goi.append(loi)
        return (tra or dien_mau)(loi), ''
    p = fbm.TruyenThong(os.path.join(d, 'so.json'), os.path.join(d, 'anh'), os.path.join(d, 'facebook-page.khoa'), doc_ma=lambda: (b95.MA_NGUOI, 1.0),
                        graph=g, nghi=nghi, chup=lambda html, kho=None: the.append(html) or b95.PNG, lien_he='Mr. Ví Dụ', linh_vat='Scrapoo', web='https://vi-du.vn',
                        bao_ve=b95.BoBoc.bao, mo_bao_ve=b95.BoBoc.mo, lay=lambda u: b95.PNG, media='video', nhat_ky_reel=os.path.join(d, 'reels-nhat-ky.json'),
                        dung_video=dung, chrome=lambda: 'chrome.exe')
    return p, g, goi, the, d


def cho_dung(p):
    for _ in range(500):
        if not p._dang_dung.locked():
            return
        time.sleep(0.01)
    raise AssertionError('luồng dựng không xong')


def bai(p, ma=None):
    return next(b for b in p._doc()['bai'] if ma is None or b['ma'] == ma)


def nk_cua(d):
    with open(os.path.join(d, 'reels-nhat-ky.json'), encoding='utf-8') as f:
        return json.load(f)


def toi_gio(p):
    so = p._doc()
    for x in so['bai']:
        x['cho_luc'] = time.time() - 60
    p._ghi(so)


class ReelTrongTruyenThong(unittest.TestCase):
    def test_dung_loi_thi_giu_nhap_co_ly_do_khong_dang_the_chu(self):
        def hong(kb, ra, *a, **k):
            raise reels.LoiDung('Máy chủ thiếu ffmpeg để dựng video.')
        p, g, goi, the, d = reel_moi(dung=hong)
        p.kiem(None, time.time())
        r = p.soan(time.time(), tay=True)
        self.assertIn('Video đang dựng', r.get('msg', ''), r)
        cho_dung(p)
        b = bai(p)
        self.assertEqual((b['tt'], b['media'], b['video']['tt'], b['anh']), ('nhap', 'video', 'loi', None))
        self.assertIn('thiếu ffmpeg', b['ly'])
        self.assertIn('Dựng video không được', ' '.join(b['kiem']))
        self.assertEqual(the, [])                                           # không dựng thẻ chữ thay video
        toi_gio(p)
        r = p.dang_den_han(time.time())
        self.assertIn('không được đăng', r.get('error', ''))
        self.assertEqual(bai(p)['tt'], 'truot')
        self.assertFalse([x for x in g.goi_ds if x[0] == 'POST'])          # không gửi gì lên page
        self.assertIn('Dựng không được', p.xem({})['cho'][0]['anh']['ghi_chu'])

    def test_loi_la_cua_bo_dung_cung_ve_nhap(self):
        def no(kb, ra, *a, **k):
            raise RuntimeError('hỏng')
        p, _, _, the, _ = reel_moi(dung=no)
        p.kiem(None, time.time())
        p.soan(time.time(), tay=True)
        cho_dung(p)
        self.assertEqual((bai(p)['tt'], bai(p)['video']['tt'], the), ('nhap', 'loi', []))
        self.assertIn('RuntimeError', bai(p)['ly'])

    def test_soan_dung_dang_reel_va_ghi_nhat_ky(self):
        p, g, goi, the, d = reel_moi()
        p.kiem(None, time.time())
        p.soan(time.time(), tay=True)
        cho_dung(p)
        self.assertEqual(len(goi), 1)                                       # một lượt Claude
        self.assertIn('Kiểu kể:', goi[0])
        b = bai(p)
        self.assertEqual(b['video']['tt'], 'xong')
        self.assertTrue(os.path.isfile(os.path.join(d, 'anh', b['video']['tep'])))
        self.assertEqual(b['anh']['nguon'], 'video')
        self.assertEqual(b['kiem'], [], b['kiem'])
        self.assertEqual(the, [])
        nk = nk_cua(d)
        for k in ('chu_de', 'kieu', 'bang_mau', 'boi_canh', 'nhac', 'nhan_vat', 'cap', 'luc'):
            self.assertIn(k, nk['bai'][0])
        self.assertEqual(nk['cai_tien'][0]['cap'], 0)
        toi_gio(p)
        r = p.dang_den_han(time.time())
        self.assertIn('Đã đăng', r.get('msg', ''), r)
        b = bai(p)
        self.assertEqual((b['tt'], b['video_id'], b['dang_kieu'], b['link']), ('da-dang', '777', 'reel', 'https://www.facebook.com/reel/777'))
        st = [x for x in g.goi_ds if x[1].endswith('/video_reels')]
        self.assertEqual([x[3]['upload_phase'] for x in st], ['start', 'finish'] * 2)       # B103: lượt thử nháp sau video đầu, rồi đăng thật
        self.assertEqual([st[1][3]['video_state'], st[3][3]['video_state']], ['DRAFT', 'PUBLISHED'])
        self.assertEqual(st[3][3]['description'], b['chu'])
        self.assertEqual(g.tai[0][:2], (b95.MA_PAGE, 'https://rupload.facebook.com/video-upload/v24.0/777'))
        self.assertTrue(g.tai[0][2].startswith(b'\x00\x00\x00 ftyp'))
        self.assertEqual(nk_cua(d)['bai'][0]['tt'], 'da-dang')
        so = p._doc()                                                       # số liệu video đọc lại vào nhật ký (luật bỏ, nhân kiểu kể)
        so['ls_luc'] = 0
        p._ghi(so)
        p.kiem({}, time.time())
        self.assertEqual(nk_cua(d)['bai'][0]['so'], {'xem_3s': 500, 'xem_het': 90, 'tuong_tac': 9})
        self.assertIn('Đã gỡ', p.lam('fb_go', {}, b['ma'])['msg'])
        self.assertIn(('DELETE', '/777'), [x[:2] for x in g.goi_ds])
        self.assertEqual(nk_cua(d)['bai'][0]['tt'], 'go')

    def test_may_chu_tat_luc_cong_bo_reel_thi_khong_ro(self):
        """B231: máy chủ chết đúng lúc gọi Facebook công bố Reel: lần chạy sau bài và dòng nhật ký Reel thành không rõ, không tải lại."""
        class Tat(BaseException):
            pass
        p, g, _, _, d = reel_moi()
        p.kiem(None, time.time())
        p.soan(time.time(), tay=True)
        cho_dung(p)
        toi_gio(p)
        goc = g.goi

        def goi(ma, duong, tham=None, phuong='GET', truong=None, tep=None):
            if (truong or {}).get('video_state') == 'PUBLISHED':
                raise Tat()
            return goc(ma, duong, tham, phuong, truong, tep)
        g.goi = goi
        with self.assertRaises(Tat):
            p.dang_den_han(time.time())
        g.goi = goc
        p2, _, _, _, _ = reel_moi(graph=g, d=d)
        p2.kiem(None, time.time())
        self.assertEqual(bai(p2)['tt'], 'khong-ro')
        self.assertEqual(nk_cua(d)['bai'][0]['tt'], 'khong-ro')
        n = len(g.goi_ds)
        self.assertEqual(p2.dang_den_han(time.time())['msg'], 'Không có bài nào tới giờ.')
        self.assertEqual(len(g.goi_ds), n)

    def test_meta_khong_cho_reel_thi_dang_video_thuong(self):
        g = GraphReel()
        g.loi[('POST', '/%s/video_reels' % b95.PAGE)] = fbm.LoiFB('Reels chưa mở cho page này', 100)
        p, g, _, _, _ = reel_moi(graph=g)
        p.kiem(None, time.time())
        p.soan(time.time(), tay=True)
        cho_dung(p)
        toi_gio(p)
        p.dang_den_han(time.time())
        b = bai(p)
        self.assertEqual((b['tt'], b['video_id'], b['dang_kieu'], b['link']), ('da-dang', '888', 'video', 'https://www.facebook.com/watch/?v=888'))
        v = [x for x in g.goi_ds if x[1].endswith('/videos')][0]
        self.assertEqual((v[3]['description'], v[4][0]), (b['chu'], 'video.mp4'))
        self.assertEqual(g.tai, [])

    def test_mot_luot_dung_mot_luc_va_tao_anh_khac_doi_mau(self):
        dang, cao = [0], [0]

        def cham(kb, ra, *a, **k):
            dang[0] += 1
            cao[0] = max(cao[0], dang[0])
            time.sleep(0.05)
            dang[0] -= 1
            return dung_tot(kb, ra)
        p, g, goi, _, d = reel_moi(dung=cham)
        p.kiem(None, time.time())
        p.soan(time.time(), tay=True)
        p.soan(time.time(), tay=True)
        p._dung_nen()
        cho_dung(p)
        so = p._doc()
        self.assertEqual(len(so['bai']), 2)
        self.assertTrue(all(b['video']['tt'] == 'xong' for b in so['bai']))
        self.assertEqual(cao[0], 1)
        self.assertNotEqual(so['bai'][0]['kich_ban']['kieu'], so['bai'][1]['kich_ban']['kieu'])
        b = so['bai'][0]
        mau = b['kich_ban']['bang_mau']
        r = p.lam('fb_anh_khac', {}, b['ma'])
        self.assertIn('bảng màu khác', r.get('msg', ''), r)
        cho_dung(p)
        b2 = bai(p, b['ma'])
        self.assertNotEqual(b2['kich_ban']['bang_mau'], mau)
        self.assertEqual(b2['video']['tt'], 'xong')
        self.assertEqual(len(goi), 2)                                       # đổi màu không gọi Claude lại
        self.assertEqual(next(x for x in nk_cua(d)['bai'] if x['ma'] == b['ma'])['bang_mau'], b2['kich_ban']['bang_mau'])

    def test_bo_bai_reel_thi_nhat_ky_ghi_bo(self):
        p, _, _, _, d = reel_moi()
        p.kiem(None, time.time())
        p.soan(time.time(), tay=True)
        cho_dung(p)
        self.assertIn('Đã bỏ', p.lam('fb_bo', {}, bai(p)['ma'])['msg'])
        self.assertEqual(nk_cua(d)['bai'][0]['tt'], 'bo')

    def test_xem_video_trong_app(self):
        p, _, _, _, d = reel_moi()
        p.kiem(None, time.time())
        p.soan(time.time(), tay=True)
        self.assertIn('fb_video', [x[0] for x in p.lenh({})])
        cho_dung(p)
        b = bai(p)
        r = p.lam('fb_video', {}, b['ma'])
        self.assertTrue(r.get('video', '').startswith('data:video/mp4;base64,AAAAIGZ0eXBpc29t'), r)
        self.assertEqual(p.xem({})['cho'][0]['video_tt'], 'xong')
        os.remove(os.path.join(d, 'anh', b['video']['tep']))               # tệp đã dọn sau 3 ngày
        self.assertIn('đã được dọn', p.lam('fb_video', {}, b['ma'])['error'])
        self.assertIn('chưa có video', p.lam('fb_video', {}, 'f999')['error'])

    def test_chu_trong_video_cung_qua_cong_kiem(self):
        p, _, _, _, _ = reel_moi(tra=lambda loi: dien_mau(loi, hook='Giá chỉ 5.000đ một ký nè!'))
        p.kiem(None, time.time())
        p.soan(time.time(), tay=True)
        cho_dung(p)
        self.assertIn('Bài có giá hay số tiền.', bai(p)['kiem'])
        self.assertNotIn('zalo.me', ' '.join(bai(p)['kiem']))


class GraphTaiLen(unittest.TestCase):
    def test_chi_gui_toi_rupload_va_ma_trong_header(self):
        thay = []

        def mo(req, timeout=0):
            thay.append(req)
            return io.BytesIO(b'{"success": true}')
        g = fbm.Graph(mo=mo)
        for url in ('https://vi-du.test/up', 'http://rupload.facebook.com/x', ''):
            with self.assertRaises(fbm.LoiFB):
                g.tai_len('MA', url, b'abc')
        self.assertEqual(thay, [])
        g.tai_len('MA', 'https://rupload.facebook.com/video-upload/v24.0/1', b'abc')
        h = {k.lower(): v for k, v in thay[0].header_items()}
        self.assertEqual((h['authorization'], h['offset'], h['file_size']), ('OAuth MA', '0', '3'))
        self.assertNotIn('MA', thay[0].full_url)
        self.assertIn(b'Content-Type: video/mp4', fbm.nhieu_phan({'description': 'x'}, ('video.mp4', b'1'))[0])
        self.assertIn(b'Content-Type: image/png', fbm.nhieu_phan({}, ('anh.png', b'1'))[0])


if __name__ == '__main__':
    unittest.main()
