# -*- coding: utf-8 -*-
"""Phòng Website & SEO (B94): canh website công khai của công ty, giữ bộ từ khoá khu vực, mỗi tuần viết hai bài blog nháp để chủ duyệt.

- Chỉ đọc website công khai (GET sitemap.xml và vài trang dịch vụ): không khoá, không đăng nhập. Địa chỉ ở cau-hinh.json (website_url).
- Mỗi bài là MỘT lượt Claude không công cụ nào (dau_nao_nghi với doc_kho=False), chỉ viết từ chữ lấy trên chính website. Lượt hỏng không thử lại
  trong ngày. Bài Claude trả về qua seo.doc_bai: sai dạng, có giá tiền, trỏ tới trang không có thì bỏ.
- Chưa nối cổng ghi: bài chỉ lên site khi chủ đăng trong trang quản trị website. Bấm "Duyệt đăng" là bài vào hàng chờ chép; khi sitemap có
  đường dẫn của bài thì máy chủ tự ghi "đã lên site".
- B97 (chủ 13/12/2026 "tự làm hết đi"): nối được cổng ghi của hệ thống quản trị (khoá hub-write-key.txt, ke_toan.bai_blog) thì bài nháp nằm trên màn
  ít nhất 24 giờ để sửa hay bỏ, không ai đụng thì tự đăng, sau cổng kiểm seo.kiem_dang. Tối đa 2 bài một tuần, nút Tạm dừng tự đăng blog, bài đã đăng
  ẩn hay hiện lại được (không xoá). Đăng xong máy chủ kiểm bài có trong sitemap và trang bài mở được, rồi đưa bài lên đầu danh sách cho phần Facebook.
- B98: Search Console nối bằng ứng dụng Google sẵn có của công ty (thienkhu/search_console.py): nút Nối Search Console mở trang đồng ý của Google
  trên Chrome của máy host, mỗi ngày kéo vị trí, lượt hiển thị, nhấp theo bộ từ khoá và theo trang. Không có ứng dụng thì vẫn là ba bước cho chủ.
- B98: thẻ Hồ sơ Google: thông tin soạn sẵn từ JSON-LD của trang chủ, mỗi mục một nút Chép. Không tự đăng ký hay xác minh hồ sơ;
  chưa có hồ sơ thì nhắc mỗi tuần một lần, tới khi chủ bấm Đã có hồ sơ Google.
- B99: vòng SEO hằng ngày (lệnh seo_ngay, chạy khi đã nối Search Console): bản đồ từ khoá toàn tỉnh (seo-ban-do.json, mỗi cụm một trang đích),
  luật chống ăn thịt từ khoá khi viết, trước khi đăng và trên bài nháp đang chờ; mỗi ngày chọn một việc theo số liệu (viết bài cho cụm chưa có trang
  đích thì tự làm, sửa tiêu đề, nội dung, schema của trang thì soạn đề xuất cho chủ), ghi số đo trước và sau 7 ngày, báo cáo tuần seo-tuan.json.
Sổ bài nháp: một tệp JSON trong Nhat-ky (dữ liệu chạy, được sao lưu)."""
import glob
import json
import os
import re
import threading
import time
import urllib.request
import uuid

from .. import bao_cao_tuan as bct
from .. import ghi_an_toan as gat
from .. import seo
from .. import seo_ngay as sn
from . import THAP, VUA, Phong

TAC_NHAN = {'User-Agent': 'Mozilla/5.0 (compatible; may-chu-noi-bo)'}
TRANG_TOI_DA = 2 * 1024 * 1024
TT_CHU = {'nhap': 'Chờ duyệt', 'duyet': 'Chờ chép sang trang quản trị', 'da-len': 'Đã lên site', 'bo': 'Đã bỏ',
          'dang-dang': 'Đang đăng', 'da-dang': 'Đã đăng, chờ hiện trên site', 'truot': 'Không đăng', 'khong-ro': 'Không rõ đã lên site chưa',
          'an': 'Đã ẩn khỏi site'}
TRANG_Y_TE = '/thu-gom-chat-thai-y-te-an-giang'     # B100: trang dịch vụ thu gom chất thải y tế trên website (mẫu tin dẫn về đây)
CHO = ('nhap', 'duyet')                 # bài chưa lên site, còn sửa hay bỏ được
TEP_KHOA_GHI = 'hub-write-key.txt'      # B97: khoá cổng ghi bài, trong %APPDATA%\\TrungTam (đọc cả vùng riêng của ứng dụng Claude)
MA_KHOA_GHI = re.compile(r'[A-Za-z0-9_\-]{32,200}')
RENDER = 'https://dashboard.render.com'
TAO_GBP = 'https://business.google.com/create'
NHAC_GBP = 7 * 86400
GSC_CHU = {'ok': 'Đã nối', 'dang-cho': 'Đang chờ Google', 'loi': 'Cần làm thêm', 'chua-noi': 'Chưa nối'}
NOI_CHU = {'ok': 'Đã nối', 'chua-khoa': 'Chưa nối', 'chua-dan': 'Chưa nối', 'sai-khoa': 'Khoá bị từ chối', 'mat-mang': 'Không gọi được', 'tat': 'Chưa nối'}


def lay_trang(url, het_gio=20):
    """GET một trang công khai, trả chữ (cắt ở TRANG_TOI_DA) hay None khi không lấy được."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=TAC_NHAN), timeout=het_gio) as r:
            return r.read(TRANG_TOI_DA).decode('utf-8', 'replace') if r.status == 200 else None
    except Exception:
        return None


def lay_day(url, het_gio=20):
    """B143: GET một trang công khai kèm địa chỉ cuối (sau chuyển hướng) và header X-Robots-Tag: {url, xr, chu}; không lấy được thì None."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=TAC_NHAN), timeout=het_gio) as r:
            return {'url': r.geturl(), 'xr': r.headers.get('X-Robots-Tag') or '', 'chu': r.read(TRANG_TOI_DA).decode('utf-8', 'replace')} if r.status == 200 else None
    except Exception:
        return None


class Website(Phong):
    ma, ten, mau, nhip = 'website', 'Website & SEO', '#2f9e8f', 3600
    vai_tro = 'Phòng Website & SEO: canh website công ty, bộ từ khoá theo khu vực, mỗi tuần hai bài blog nháp để chủ duyệt'
    icon = 'tim'

    def __init__(self, tep, goc=lambda: '', nghi=lambda loi: ('', 'Chưa nối Claude.'), lay=lay_trang, ten_cong_ty=lambda: '', quan_tri=lambda: '', fb=None, nhom=None,
                 ghi=None, gsc=None, ky=None, hd=None, ht=None, sk=None, rh=None, hop=None, lay_day=lay_day, chay_kiem=None, sm=None):
        self.sm = sm            # B146: giữ hạng Google Maps (phong/seo_map.py), mỗi ngày 07:00; None thì không có
        # B143: hop(): thư mục _hop-thu của bàn nhận cảnh báo SEO ('' khi chưa có); None thì không chạy cảnh báo
        self.hop, self.lay_day, self._xml = hop, lay_day, None
        # B144: chay_kiem(script, tham số, tệp ra) -> mã thoát (seo_plugin.chay); None thì không có việc kiểm nhỏ hằng ngày. Bản tin SEO tuần dùng chung hop
        self.chay_kiem = chay_kiem
        self.rh = rh            # B140: Repo hot hằng tuần (phong/repo_hot.py), Chủ nhật 20:17; None thì không có
        self.sk = sk            # B127: Sức khoẻ Facebook (phong/suc_khoe_fb.py), mỗi ngày 06:00; None thì không có
        self.gsc = gsc          # B98: Search Console (thienkhu/search_console.py); None thì chỉ hiện ba bước cho chủ
        self._gbp, self._gbp_luc = [], 0.0      # B98: thông tin soạn sẵn cho hồ sơ Google, đọc trang chủ mỗi ngày một lần
        self.tep, self.goc, self.nghi_ai, self.lay, self.ten_cong_ty, self.quan_tri = tep, goc, nghi, lay, ten_cong_ty, quan_tri
        # B97: ghi(phương, đường, thân) -> (mã HTTP, JSON); mã 0 khi chưa có tệp khoá, None khi không gọi được. None: chưa cấu hình hệ thống quản trị
        self.ghi = ghi
        self._noi, self._noi_luc = 'tat', 0.0     # kết quả hỏi cổng ghi lần trước: hỏi mỗi giờ một lần (Render ngủ, hỏi là đánh thức)
        self._moi = []          # đường dẫn bài máy chủ tự đăng đã lên site, mới nhất trước
        self.ht = ht            # B107: Hộp thư khách chung (phong/hop_thu_khach.py); None thì không có
        self.hd = hd            # B105: Khách hỏi hôm nay, kiểm câu trả lời đã gửi (phong/khach_hoi.py); None thì không có
        self.ky = ky            # B100: Khách y tế (phong/khach_y_te.py); None thì không có
        self.nhom = nhom        # B96: duyệt bài chờ nhóm Facebook (phong/nhom_fb.py); None thì không có
        self.fb = fb            # B95: phần Truyền thông Facebook (phong/facebook.py) chạy trong vòng của phòng này; None thì không có
        self._trang = []        # đường dẫn trên website theo sitemap lượt trước (phần Facebook dẫn link bài blog)
        self._da_doc = set()   # B144: trang đọc được ở lần dựng bản đồ gần nhất (đọc hỏng thì không kết luận hết thiếu schema)
        self._bd, self._thieu, self._bd_luc = [], {}, 0.0      # B99: bản đồ từ khoá, trang thiếu schema; dựng lại mỗi ngày
        self._khoa = threading.Lock()

    # ---------- sổ bài nháp ----------
    def _doc(self):
        so = gat.doc_json(self.tep, mac_dinh={})[0]
        so = so if isinstance(so, dict) else {}
        so['nhap'] = [n for n in so.get('nhap') or [] if isinstance(n, dict) and n.get('ma')]
        so['thu'] = [x for x in so.get('thu') or [] if isinstance(x, (int, float))][-20:]
        so['tam_dung'] = bool(so.get('tam_dung'))
        return so

    def _ghi(self, so):
        giu = sorted(so['nhap'], key=lambda n: (n.get('tt') in ('nhap', 'duyet'), n.get('luc', 0)), reverse=True)[:seo.GIU_NHAP]
        so['nhap'] = sorted(giu, key=lambda n: n.get('luc', 0), reverse=True)
        gat.ghi_json(self.tep, so, bak=True, ma_hoa='utf-8', xuong_dong='\n', ensure_ascii=False)

    # ---------- hỏi thăm ----------
    def dau(self):
        return dict({'goc': '', 'nhap': [], 'thu': [], 'trang': [], 'loi_site': '', 'noi': 'tat', 'tam_dung': False, 'gsc': {}, 'gbp': []}, **({'fb': self.fb.dau()} if self.fb else {}),
                    **({'nhom': self.nhom.dau()} if self.nhom else {}), **({'ky': self.ky.dau()} if self.ky else {}), **({'hd': self.hd.dau()} if self.hd else {}),
                    **({'ht': self.ht.dau()} if self.ht else {}), **({'sk': self.sk.dau()} if self.sk else {}), **({'rh': self.rh.dau()} if self.rh else {}), **({'sm': self.sm.dau()} if self.sm else {}))

    def kiem(self, truoc, now):
        tt = self._kiem_web(truoc, now)
        if self.gsc and tt.get('goc'):
            tt['gsc'] = self.gsc.kiem(now)
        if self.fb:
            tt['fb'] = self.fb.kiem((truoc or {}).get('fb') if truoc else None, now)
        if self.nhom:
            tt['nhom'] = self.nhom.kiem((truoc or {}).get('nhom'), now)
        if self.ky:
            tt['ky'] = self.ky.kiem((truoc or {}).get('ky'), now)
        if self.hd:
            tt['hd'] = self.hd.kiem((truoc or {}).get('hd'), now)
        if self.ht:
            tt['ht'] = self.ht.kiem((truoc or {}).get('ht'), now)
        if self.sk:
            tt['sk'] = self.sk.kiem((truoc or {}).get('sk'), now)
        if self.rh:
            tt['rh'] = self.rh.kiem((truoc or {}).get('rh'), now)
        if self.sm:
            tt['sm'] = self.sm.kiem((truoc or {}).get('sm'), now)
        moi = (self._bc_ds() or [{}])[0]
        tt['bc_den'], tt['bc_luc'] = moi.get('den', 0), moi.get('luc', 0)
        if self.hop and tt.get('goc'):
            self.canh(tt, now)
        return tt

    def canh(self, tt, now):
        """B143: cảnh báo SEO bằng luật (không gọi Claude). Search Console mỗi lần có số liệu mới; toàn vẹn site (noindex, robots.txt, chuyển hướng,
        sitemap, trang chủ) mỗi CANH_NHIP. Cảnh báo mới (chưa gửi trong 7 ngày) thành một tệp .md trong _hop-thu/canh-bao-seo của bàn người duyệt.
        Chỉ đọc website và báo, không sửa gì. Trả số cảnh báo đã gửi."""
        tep = self._tep('canh-bao-seo.json')
        so = gat.doc_json(tep, mac_dinh={})[0]
        so = so if isinstance(so, dict) else {}
        ds, g = [], tt.get('gsc') or {}
        if g.get('tt') == 'ok' and g.get('luc_keo') and g['luc_keo'] != so.get('gsc_luc'):
            ds += sn.canh_gsc(g.get('bang'))
            so['gsc_luc'] = g['luc_keo']
        if now - so.get('luc', 0) >= sn.CANH_NHIP and tt.get('trang'):
            goc = tt['goc'].rstrip('/')
            chinh = ['/'] + [p for p in tt['trang'] if p != '/' and sn.hang(p) == 0 and not sn.NGOAI_TRANG.search(p)][:8]
            trang = {p: self.lay_day(goc + p) for p in chinh}
            if trang.get('/'):      # trang chủ không mở được: mất mạng hay site sập, không xét gì để khỏi báo nhầm
                rb = self.lay_day(goc + '/robots.txt')
                moi, so['site'] = sn.canh_site(goc, trang, rb['chu'] if rb else None, self._xml, so.get('site'))
                ds += moi
            so['luc'] = now
        gui = so['gui'] = {k: v for k, v in (so.get('gui') or {}).items() if now - v < sn.KHONG_BAO_LAI}
        ds = sn.loc_moi(ds, gui, now)
        hop = self.hop() if ds else ''
        if hop:
            try:
                p = os.path.join(hop, 'canh-bao-seo')
                os.makedirs(p, exist_ok=True)
                gat.ghi_de(os.path.join(p, 'canh-bao-seo-%s.md' % time.strftime('%Y-%m-%d-%H%M', time.localtime(now))), sn.ban_tin_canh(ds, now), ma_hoa='utf-8')
                gui.update({c['ma']: now for c in ds})
                so['cuoi'] = [dict(c, luc=now) for c in ds][-20:]
            except OSError:
                ds = []
        gat.ghi_json(tep, so, ma_hoa='utf-8', xuong_dong='\n', ensure_ascii=False)
        return len(ds) if hop else 0

    def nghi(self, tt):
        return min(self.nhip, self.fb.nghi(tt.get('fb'), time.time())) if self.fb else self.nhip

    def blog(self):
        """Địa chỉ đầy đủ các bài blog đã có trên website (theo sitemap lượt trước), cho phần Facebook dẫn link về web."""
        goc = self.goc()
        return list(dict.fromkeys(goc + p for p in self._moi + [p for p in self._trang if p.startswith('/blogs/')])) if goc else []

    # ---------- B97: tự đăng qua cổng ghi ----------
    def _hoi_noi(self, now, ep=False):
        """Hỏi cổng ghi còn nhận khoá không (GET danh sách bài). Trả (trạng thái nối, danh sách bài hay None)."""
        if self.ghi is None:
            return 'tat', None
        if not ep and now - self._noi_luc < 3600:
            return self._noi, None
        code, j = self.ghi('GET', '/posts')
        self._noi_luc = now
        self._noi = {0: 'chua-khoa', 200: 'ok', 404: 'chua-dan', 401: 'sai-khoa', 429: 'sai-khoa'}.get(code, 'mat-mang')
        return self._noi, (j or {}).get('posts') if code == 200 else None

    @staticmethod
    def _hen(n):
        return n.get('hen') or n.get('luc', 0) + seo.CHO_DANG

    @staticmethod
    def _da_tuan(so, now, video=False):
        """Bài đã đăng tuần này, bài SEO và bài video (B109) đếm riêng."""
        return sum(1 for n in so['nhap'] if n.get('luc_dang', 0) >= seo.dau_tuan(now) and bool(n.get('video')) == video)

    def _du_tuan(self, so, now, n):
        return self._da_tuan(so, now, bool(n.get('video'))) >= (seo.VIDEO_TUAN if n.get('video') else seo.BAI_TUAN)

    def _cho_dang(self, so, now, ma=None, ca_du=False):
        """Bài tới lượt đăng: chưa lên site, tới giờ hẹn (hay đúng mã chủ bấm Đăng ngay); bài kẹt ở Đang đăng quá 15 phút được thử lại.
        Bài loại đã đủ số tuần này (bài SEO, bài video) không tới lượt, trừ khi ca_du."""
        ds = [n for n in so['nhap'] if (n.get('tt') in CHO or (n.get('tt') == 'dang-dang' and now - n.get('luc_thu', 0) > 900))
              and (n['ma'] == ma if ma else self._hen(n) <= now) and (ca_du or not self._du_tuan(so, now, n))]
        return min(ds, key=self._hen) if ds else None

    def _than(self, n):
        return {'id': str(uuid.uuid5(uuid.NAMESPACE_URL, 'may-chu-blog:' + n['ma'])), 'slug': n['slug'], 'title': n['tieu_de'], 'description': n['mo_ta'],
                'content': n['noi_dung'], 'image': n['anh'], 'author': self.ten_cong_ty() or 'Ban biên tập', 'tags': (n.get('the') or [])[:12], 'status': 'PUBLISHED'}

    def dang(self, tt, ma=None):
        """Đăng một bài lên site qua cổng ghi. Mã bài trên site sinh từ mã bài nháp: gửi lại sau lỗi mạng không ra bài thứ hai."""
        now = time.time()
        if tt.get('noi') != 'ok':
            return {'error': 'Chưa nối cổng ghi bài. Làm ba bước trên thẻ Tự đăng blog.'}
        bd = self._ban_do_lam(tt, now)
        with self._khoa:
            so = self._doc()
            if so['tam_dung'] and not ma:
                return {'error': 'Tự đăng blog đang tạm dừng.'}
            n = self._cho_dang(so, now, ma)
            du = None if n else self._cho_dang(so, now, ma, ca_du=True)
            if du:
                return {'error': 'Tuần này đã đăng đủ %d bài%s. Bài còn lại đăng tuần sau.' % ((seo.VIDEO_TUAN, ' video') if du.get('video') else (seo.BAI_TUAN, ''))}
            if not n:
                return {'error': 'Chưa có bài nào tới giờ đăng.' if not ma else 'Bài này không còn chờ đăng.'}
            ly = seo.kiem_dang(n, tt.get('trang') or []) or self._an_thit_ly(n, bd)
            if ly:
                n.update(tt='truot', ly=ly, luc_truot=now)
                self._ghi(so)
                return {'error': 'Không đăng bài "%s": %s' % (n['tieu_de'][:60], ly), 'hoi_ngay': True}
            n.update(tt='dang-dang', luc_thu=now)
            self._ghi(so)
            than = self._than(n)
        code, j = self.ghi('POST', '/posts', than)
        with self._khoa:
            so = self._doc()
            ma = n['ma']
            n = next((x for x in so['nhap'] if x['ma'] == ma), None)
            if not n:
                return {'error': 'Bài vừa bị đổi trên sổ.'}
            if code in (200, 201):
                n.update(tt='da-dang', ma_web=than['id'], luc_dang=time.time(), ly='')
                msg = 'Đã đăng bài "%s". Máy chủ kiểm lại khi bài hiện trên site.' % n['tieu_de'][:60]
            elif code in (400, 409):
                n.update(tt='truot', luc_truot=now, ly='Hệ thống quản trị không nhận bài: %s' % str((j or {}).get('error') or code)[:160])
                msg = None
            else:
                n['thu_dang'] = n.get('thu_dang', 0) + 1
                n.update(tt='nhap' if n['thu_dang'] < seo.THU_DANG else 'khong-ro', ly='Không gọi được hệ thống quản trị (lần %d).' % n['thu_dang'])
                msg = None
            self._ghi(so)
        self._noi_luc = 0
        return {'msg': msg, 'hoi_ngay': True} if msg else {'error': n['ly'], 'hoi_ngay': True}

    def an_hien(self, tt, ma, an):
        """Ẩn (ARCHIVED) hay hiện lại (PUBLISHED) một bài máy chủ đã đăng. Không xoá bài nào."""
        with self._khoa:
            n = next((x for x in self._doc()['nhap'] if x['ma'] == ma), None)
        if not n or not n.get('ma_web') or n.get('tt') not in (('da-dang', 'da-len', 'khong-ro') if an else ('an',)):
            return {'error': 'Bài này không %s được.' % ('ẩn' if an else 'hiện lại')}
        if tt.get('noi') != 'ok':
            return {'error': 'Chưa nối cổng ghi bài.'}
        code, j = self.ghi('GET', '/posts')
        bai = next((b for b in (j or {}).get('posts') or [] if b.get('id') == n['ma_web']), None) if code == 200 else None
        if not bai:
            return {'error': 'Không đọc được bài này trên hệ thống quản trị. Thử lại sau.'}
        code, j = self.ghi('POST', '/posts/%s/status' % n['ma_web'], {'status': 'ARCHIVED' if an else 'PUBLISHED', 'version': bai.get('version')})
        if code != 200:
            return {'error': 'Hệ thống quản trị chưa nhận: %s' % str((j or {}).get('error') or code)[:160]}
        with self._khoa:
            so = self._doc()
            x = next((x for x in so['nhap'] if x['ma'] == ma), None)
            if x:
                x.update(tt='an', luc_an=time.time()) if an else x.update(tt='da-dang')
                self._ghi(so)
        return {'msg': ('Đã ẩn bài "%s" khỏi site. Bấm Hiện lại khi muốn.' if an else 'Đã hiện lại bài "%s".') % n['tieu_de'][:60], 'hoi_ngay': True}

    def _kiem_web(self, truoc, now):
        goc = self.goc()
        tt = {'goc': goc, 'nhap': [], 'thu': [], 'trang': [], 'loi_site': '', 'luc': now}
        tt['noi'] = self._hoi_noi(now)[0] if goc else 'tat'
        with self._khoa:
            so = self._doc()
            if goc:
                xml = self._xml = self.lay(goc + '/sitemap.xml')
                if xml is None:
                    tt['loi_site'] = 'Không đọc được sitemap.xml của website.'
                    tt['trang'] = list((truoc or {}).get('trang') or [])
                else:
                    tt['trang'] = self._trang = seo.doc_sitemap(xml, goc)
                    doi = False
                    for n in so['nhap']:            # bài chưa bỏ mà đường dẫn của nó đã có trên site: chủ hay máy chủ đã đăng
                        if n.get('tt') in CHO + ('da-dang', 'khong-ro') and '/blogs/' + n.get('slug', '') in tt['trang'] \
                                and (n.get('tt') in CHO or self.lay(goc + '/blogs/' + n['slug']) is not None):     # bài máy chủ đăng: trang bài phải mở được
                            n['tt'], n['luc_len'], doi = 'da-len', now, True
                    if doi:
                        self._ghi(so)
            tt['nhap'], tt['thu'], tt['tam_dung'] = so['nhap'], so['thu'], so['tam_dung']
            tt['gbp_co'], tt['ngay_seo'] = bool(so.get('gbp_co')), so.get('ngay_seo', '')
            tt['thu_video'], tt['reel_thu'] = list(so.get('thu_video') or []), list(so.get('reel_thu') or [])     # B109
            if goc and not tt['gbp_co'] and now - so.get('gbp_nhac', 0) >= NHAC_GBP:     # chưa có hồ sơ Google: nhắc mỗi tuần một lần
                so['gbp_nhac'], tt['gbp_nhac'] = now, True
                self._ghi(so)
            self._moi = ['/blogs/' + n['slug'] for n in sorted(so['nhap'], key=lambda n: -n.get('luc_dang', 0)) if n.get('tt') == 'da-len' and n.get('luc_dang')]
        if goc and now - self._gbp_luc >= 86400:
            trang_chu = self.lay(goc + '/')
            self._gbp_luc = now
            self._gbp = seo.ho_so_google(trang_chu, goc) if trang_chu else self._gbp
        tt['gbp'] = self._gbp
        return tt

    def _su_kien_web(self, truoc, tt, now):
        cu = {n['ma']: n.get('tt') for n in (truoc or {}).get('nhap') or []}
        return ['Bài "%s" đã lên website' % n['tieu_de'][:60] for n in tt.get('nhap') or [] if n.get('tt') == 'da-len' and cu.get(n['ma']) in CHO + ('da-dang', 'khong-ro')] \
            + (['Công ty chưa có hồ sơ Google. Thông tin soạn sẵn ở thẻ Hồ sơ Google trên màn Website & SEO.'] if tt.get('gbp_nhac') else [])

    @staticmethod
    def _gsc_cau(g):
        """Một câu về Search Console cho thẻ phòng."""
        g = g or {}
        b = g.get('bang') or {}
        if g.get('tt') == 'ok' and b:
            return 'Search Console: %d lượt hiển thị, %d lượt nhấp trong 28 ngày, %d/%d cụm từ khoá đã có lượt hiển thị.' % (
                b.get('hien', 0), b.get('nhap', 0), b.get('co_so', 0), len(b.get('tu_khoa') or []))
        return 'Search Console: %s.' % GSC_CHU.get(g.get('tt'), 'chưa nối').lower()

    def _dem(self, tt):
        ds = tt.get('nhap') or []
        return tuple(sum(1 for n in ds if n.get('tt') == k) for k in ('nhap', 'duyet', 'da-len'))

    def _the_web(self, tt, now):
        if not tt.get('goc'):
            return {'st': 'off', 'off': True, 'pill': 'Chưa đặt', 'text': 'Chưa đặt địa chỉ website',
                    'detail': 'Thêm dòng "website_url": "https://..." vào cau-hinh.json rồi khởi động lại máy chủ. Máy chủ chỉ đọc trang công khai của website.'}
        cho, chep, da_len = self._dem(tt)
        n_trang = len(tt.get('trang') or [])
        bai = sum(1 for x in tt.get('trang') or [] if x.startswith('/blogs/'))
        noi = tt.get('noi') == 'ok'
        chi_tiet = ('Website có %d trang, %d bài blog. Bài nháp: %d chờ %s, %d chờ chép sang trang quản trị, %d đã lên site. '
                    'Mỗi thứ Hai và thứ Năm máy chủ viết một bài nháp. %s %s Mở màn Website & SEO để đọc, sửa hay bỏ bài.'
                    % (n_trang, bai, cho, 'tới giờ tự đăng' if noi else 'duyệt', chep, da_len,
                       ('Tự đăng blog: %s, tối đa %d bài một tuần.' % ('đang tạm dừng' if tt.get('tam_dung') else 'đang bật', seo.BAI_TUAN)) if noi
                       else 'Tự đăng blog: %s.' % NOI_CHU.get(tt.get('noi'), 'chưa nối').lower(), self._gsc_cau(tt.get('gsc'))))
        tuan = self._seo_tuan()
        chi_tiet += (' ' + tuan) if tuan else ''
        if tt.get('loi_site'):
            return {'st': 'wait', 'off': False, 'pill': 'Không đọc được', 'text': tt['loi_site'], 'detail': chi_tiet}
        if noi and cho and not chep:
            return {'st': 'ready', 'off': False, 'pill': '', 'text': '%d bài nháp chờ tới giờ tự đăng' % cho, 'detail': chi_tiet}
        if cho or chep:
            return {'st': 'wait', 'off': False, 'pill': 'Chờ chủ', 'text': '%d bài nháp chờ duyệt, %d chờ chép' % (cho, chep), 'detail': chi_tiet}
        return {'st': 'ready', 'off': False, 'pill': '', 'text': 'Website %d trang, %d bài blog' % (n_trang, bai), 'detail': chi_tiet}

    def _ban_ghi_tuan(self):
        """B117: bản ghi cuối của seo/tom-tat.jsonl (van-phong/seo-tuan.ps1 ghi mỗi thứ Hai), {} khi chưa có hay hỏng. Chỉ đọc 16 KB cuối tệp."""
        try:
            with open(self._tep(os.path.join('seo', 'tom-tat.jsonl')), 'rb') as f:
                f.seek(max(0, f.seek(0, 2) - 16384))
                dong = [d for d in f.read().decode('utf-8', 'replace').splitlines() if d.strip()]
            b = json.loads(dong[-1]) if dong else {}
            return b if isinstance(b, dict) else {}
        except (OSError, ValueError):
            return {}

    def _seo_tuan(self):
        b = self._ban_ghi_tuan()
        return sn.dong_seo_tuan(b) if b else ''

    def _can_de_y_web(self, tt, now):
        ds = tt.get('nhap') or []
        ra = []
        cu = [n for n in ds if n.get('tt') in CHO and now - n.get('luc', now) > 3 * 86400]
        if cu and tt.get('noi') != 'ok':
            ra.append({'muc': VUA if len(cu) > 2 else THAP, 'ma': 'website-cho', 'text': '%d bài blog nháp chờ quá 3 ngày' % len(cu),
                       'goi_y': 'Mở màn Website & SEO, đọc rồi duyệt hay bỏ từng bài.'})
        for n in ds:
            if n.get('tt') == 'truot' and now - n.get('luc_truot', 0) < 3 * 86400:
                ra.append({'muc': THAP, 'ma': 'website-truot-' + n['ma'], 'text': 'Bài blog "%s" không được đăng' % n['tieu_de'][:50],
                           'goi_y': (n.get('ly') or '') + ' Mở màn Website & SEO để xem bài.'})
            elif n.get('tt') == 'khong-ro' or (n.get('tt') == 'da-dang' and now - n.get('luc_dang', now) > 6 * 3600):
                ra.append({'muc': VUA, 'ma': 'website-chua-hien-' + n['ma'], 'text': 'Bài blog "%s" đã gửi đi nhưng chưa thấy trên site' % n['tieu_de'][:50],
                           'goi_y': 'Mở trang quản trị website xem bài có ở đó không. Máy chủ không tự đăng lại bài này.'})
        g = tt.get('gsc') or {}
        if g.get('tt') == 'loi' and g.get('ma_loi') != 'mat-mang':
            ra.append({'muc': THAP, 'ma': 'website-gsc', 'text': 'Search Console chưa lấy được số liệu', 'goi_y': g.get('ly', '') + ' Xem thẻ Search Console trên màn Website & SEO.'})
        if tt.get('noi') == 'sai-khoa':
            ra.append({'muc': VUA, 'ma': 'website-khoa', 'text': 'Hệ thống quản trị từ chối khoá ghi bài blog',
                       'goi_y': 'Khoá trong hub-write-key.txt và biến HUB_WRITE_TOKEN trên Render phải giống hệt nhau. Làm lại ba bước trên thẻ Tự đăng blog.'})
        return ra

    def _bao_cao_web(self, tt):
        if not tt.get('goc'):
            return ''
        return 'Website & SEO: %d bài nháp chờ duyệt, %d chờ chép, %d đã lên site.' % self._dem(tt) + (
            ' Tự đăng blog: %d bài tuần này%s.' % (sum(1 for n in tt.get('nhap') or [] if n.get('luc_dang', 0) >= seo.dau_tuan(time.time())),
                                                  ', đang tạm dừng' if tt.get('tam_dung') else '') if tt.get('noi') == 'ok' else '')

    def _hen_web(self, tt, now):
        ra = ['seo_ngay'] if tt.get('goc') and (tt.get('gsc') or {}).get('tt') == 'ok' and time.localtime(now).tm_hour >= seo.GIO_VIET \
            and tt.get('ngay_seo') != time.strftime('%Y-%m-%d', time.localtime(now)) else []      # B99: trước lượt viết và lượt đăng
        ra += ['seo_viet'] if tt.get('goc') and seo.den_gio_viet(tt.get('nhap'), tt.get('thu'), now) else []
        if tt.get('noi') == 'ok' and not tt.get('tam_dung'):
            so = {'nhap': list(tt.get('nhap') or [])}
            if self._cho_dang(so, now):
                ra.append('seo_tu_dang')
        if self._reel_cho(tt, now):
            ra.append('vd_viet')
        return ra

    def _lenh_web(self, tt):
        if not tt.get('goc'):
            return []
        return [('seo_xem', 'Xem bài nháp và từ khoá'), ('seo_viet', 'Viết một bài nháp ngay'),
                ('seo_dang', 'Duyệt đăng', 'Mã bài nháp muốn duyệt đăng'), ('seo_bo', 'Bỏ bài nháp', 'Mã bài nháp muốn bỏ'),
                ('seo_sua', 'Nhờ viết lại', 'Mã bài, dấu hai chấm, rồi điều cần sửa. Ví dụ: b123456: bỏ đoạn cuối, nói thêm về Phú Quốc'),
                ('seo_kiem', 'Kiểm lại kết nối tự đăng blog'), ('seo_ngay', 'Chạy vòng SEO hằng ngày ngay')] + (
            [('vd_viet', 'Viết bài blog cho video Reel mới')] if self.fb else []) + (
            [('seo_tam_dung', 'Bật lại tự đăng blog' if tt.get('tam_dung') else 'Tạm dừng tự đăng blog'),
             ('seo_an', 'Ẩn bài blog khỏi site', 'Mã bài đã đăng muốn ẩn'), ('seo_hien', 'Hiện lại bài blog', 'Mã bài đã ẩn')] if tt.get('noi') == 'ok' else []) + (
            [('gsc_noi', 'Nối Search Console')] + ([('gsc_keo', 'Lấy số liệu Search Console ngay')] if (tt.get('gsc') or {}).get('co_ma') else []) if self.gsc else []) + [
            ('gbp_co', 'Chưa có hồ sơ Google' if tt.get('gbp_co') else 'Đã có hồ sơ Google')]

    # ---------- gộp phần Facebook (B95) vào thẻ, mục Cần để ý, báo cáo, lịch và lệnh của phòng ----------
    def su_kien(self, truoc, tt, now):
        return (['Báo cáo tuần mới ở màn Báo cáo tuần trong app.'] if truoc and tt.get('bc_den') and tt['bc_den'] != truoc.get('bc_den') else []) \
            + self._su_kien_web(truoc, tt, now) + (self.fb.su_kien((truoc or {}).get('fb'), tt.get('fb'), now) if self.fb else []) \
            + (self.nhom.su_kien((truoc or {}).get('nhom'), tt.get('nhom'), now) if self.nhom else []) \
            + (self.ky.su_kien((truoc or {}).get('ky'), tt.get('ky'), now) if self.ky else []) \
            + (self.sk.su_kien((truoc or {}).get('sk'), tt.get('sk'), now) if self.sk else []) \
            + (self.rh.su_kien((truoc or {}).get('rh'), tt.get('rh'), now) if self.rh else []) \
            + (self.sm.su_kien((truoc or {}).get('sm'), tt.get('sm'), now) if self.sm else [])

    def the(self, tt, now):
        w = self._the_mot(tt, now)
        for n in (self.nhom.the(tt.get('nhom'), now) if self.nhom else None, self.ky.the(tt.get('ky'), now) if self.ky else None):
            if n:
                w = dict(w, detail=w['detail'] + ' ' + n['detail'])
                w = dict(w, st='wait', pill=n['pill'], text=n['text'], off=False) if n['st'] == 'wait' and w['st'] != 'wait' else w
        return w

    def _the_mot(self, tt, now):
        w = self._the_web(tt, now)
        if not self.fb:
            return w
        f = self.fb.the(tt.get('fb'), now)
        if w.get('off'):            # chưa đặt website: thẻ nói phần Facebook, chữ website xuống phần chi tiết
            return dict(f, off=f['st'] == 'off', detail=f['detail'] + ' ' + w['detail'])
        w = dict(w, detail=w['detail'] + ' ' + f['detail'])
        return dict(w, st=f['st'], pill=f['pill'], text=f['text']) if f['st'] == 'wait' and w['st'] == 'ready' else w

    def can_de_y(self, tt, now):
        bc = [{'muc': THAP, 'ma': 'bao-cao-tuan', 'text': 'Báo cáo tuần mới đã có', 'goi_y': 'Mở màn Báo cáo tuần trong app: một trang số liệu tuần trước và ba việc cho tuần này.'}] \
            if tt.get('bc_luc') and now - tt['bc_luc'] < 86400 else []
        return bc + self._can_de_y_web(tt, now) + (self.fb.can_de_y(tt.get('fb'), now) if self.fb else []) + (self.nhom.can_de_y(tt.get('nhom'), now) if self.nhom else []) \
            + (self.ky.can_de_y(tt.get('ky'), now) if self.ky else []) + (self.hd.can_de_y(tt.get('hd'), now) if self.hd else []) \
            + (self.ht.can_de_y(tt.get('ht'), now) if self.ht else []) + (self.sk.can_de_y(tt.get('sk'), now) if self.sk else []) \
            + (self.sm.can_de_y(tt.get('sm'), now) if self.sm else [])

    def bao_cao(self, tt):
        return ' '.join(x for x in (self._bao_cao_web(tt), self.fb.bao_cao(tt.get('fb')) if self.fb else '', self.nhom.bao_cao(tt.get('nhom')) if self.nhom else '',
                                    self.ky.bao_cao(tt.get('ky')) if self.ky else '', self.hd.bao_cao(tt.get('hd')) if self.hd else '',
                                    self.ht.bao_cao(tt.get('ht')) if self.ht else '', self.sk.bao_cao(tt.get('sk')) if self.sk else '', self.sm.bao_cao(tt.get('sm')) if self.sm else '') if x)

    def hen(self, tt, now):
        return self._hen_web(tt, now) + (self.fb.hen(tt.get('fb'), now) if self.fb else []) + (self.nhom.hen(tt.get('nhom'), now) if self.nhom else []) \
            + (self.ky.hen(tt.get('ky'), now) if self.ky else []) + (self.hd.hen(tt.get('hd'), now) if self.hd else []) \
            + (self.sk.hen(tt.get('sk'), now) if self.sk else []) + (self.rh.hen(tt.get('rh'), now) if self.rh else []) + (self.sm.hen(tt.get('sm'), now) if self.sm else []) \
            + (['bc_tuan'] if self._co_bc() and time.localtime(now).tm_wday == 0 and bct.den_gio(now, self._bc_ds()) else [])

    def hom_nay(self, tt, now):
        """B106: việc chủ cần bấm hôm nay trong khu Website & SEO. Chỉ số đếm và giờ; mỗi việc mở đúng màn xử lý nó."""
        tt, ra = tt or {}, []
        f, k = tt.get('fb') or {}, tt.get('ky') or {}
        moi = ((k.get('dem') or {}).get('moi') or 0) if self.ky else 0
        if moi:
            ra.append({'nhom': 'khach', 'ma': 'khach-y-te-moi', 'text': '%d khách y tế mới hỏi báo giá qua website' % moi, 'nut': 'Trả lời khách', 'man': 'khach-y-te',
                       'luc': k.get('moi_luc') or 0})
        if self.fb and f.get('khach_hoi'):
            ra.append({'nhom': 'khach', 'ma': 'facebook-khach', 'text': '%d khách hỏi trên Facebook chờ trả lời' % f['khach_hoi'], 'nut': 'Trả lời khách', 'man': 'truyen-thong',
                       'luc': f.get('khach_luc') or 0})
        if self.fb and (f.get('bl_moi') or 0) > (f.get('khach_hoi') or 0):
            ra.append({'nhom': 'duyet', 'ma': 'facebook-bl', 'text': '%d bình luận có câu trả lời soạn sẵn chờ gửi' % (f['bl_moi'] - (f.get('khach_hoi') or 0)),
                       'nut': 'Xem và gửi', 'man': 'truyen-thong'})
        cho = [n for n in tt.get('nhap') or [] if n.get('tt') == 'nhap']
        if cho:
            ra.append({'nhom': 'duyet', 'ma': 'seo-nhap', 'text': '%d bài blog nháp chờ duyệt' % len(cho), 'nut': 'Đọc và duyệt', 'man': 'website-seo'})
        if self.fb and f.get('noi') and not f.get('tam_dung') and now < (f.get('ke') or 0) <= now + 86400:
            ra.append({'nhom': 'dang', 'ma': 'facebook-ke', 'text': 'Bài Facebook tự đăng lúc %s %s' % (time.strftime('%H:%M', time.localtime(f['ke'])),
                       'hôm nay' if time.localtime(f['ke']).tm_mday == time.localtime(now).tm_mday else 'ngày mai'), 'nut': 'Xem bài', 'man': 'truyen-thong'})
        hen = [self._hen(n) for n in tt.get('nhap') or [] if n.get('tt') in CHO and tt.get('noi') == 'ok' and not tt.get('tam_dung')]
        hen = [x for x in hen if now < x <= now + 86400]
        if hen:
            ra.append({'nhom': 'dang', 'ma': 'seo-hen', 'text': 'Bài blog tự đăng lúc %s' % time.strftime('%H:%M %d/%m', time.localtime(min(hen))), 'nut': 'Xem bài',
                       'man': 'website-seo'})
        if self.fb and f.get('can_noi'):
            ra.append({'nhom': 'loi', 'ma': 'facebook-noi', 'text': 'Cần nối lại Facebook: chưa đăng bài và chưa đọc bình luận được', 'nut': 'Nối lại', 'man': 'truyen-thong'})
        if self.fb and f.get('truot'):
            ra.append({'nhom': 'loi', 'ma': 'facebook-truot', 'text': '%d bài Facebook không đăng được' % len(f['truot']), 'nut': 'Xem lý do', 'man': 'truyen-thong'})
        if self.ky and k.get('loi'):
            ra.append({'nhom': 'loi', 'ma': 'khach-y-te-loi', 'text': 'Chưa lấy được khách mới từ website', 'nut': 'Xem lỗi', 'man': 'khach-y-te'})
        return ra

    def lenh(self, tt):
        return ([('bc_xem', 'Xem báo cáo tuần'), ('bc_lap', 'Lập lại báo cáo tuần trước ngay')] if self._co_bc() else []) + self._lenh_web(tt) + (self.fb.lenh(tt.get('fb')) if self.fb else []) + (self.nhom.lenh(tt.get('nhom')) if self.nhom else []) \
            + (self.ky.lenh(tt.get('ky')) if self.ky else []) + (self.hd.lenh(tt.get('hd')) if self.hd else []) \
            + (self.ht.lenh(tt.get('ht')) if self.ht else []) + (self.sk.lenh(tt.get('sk')) if self.sk else []) + (self.sm.lenh(tt.get('sm')) if self.sm else [])

    # ---------- lệnh ----------
    def lam(self, lenh, tt, gia_tri=''):
        if lenh in ('bc_tuan', 'bc_lap'):
            return self.bao_tuan(tt)
        if lenh == 'bc_xem':
            return {'msg': 'Đã lấy báo cáo tuần.', 'bc': self._bc_ds()}
        if self.rh and str(lenh).startswith('rh_'):
            return self.rh.lam(lenh, tt.get('rh') or {}, gia_tri)
        if self.sm and str(lenh).startswith('sm_'):
            return self.sm.lam(lenh, tt.get('sm') or {}, gia_tri)
        if self.sk and str(lenh).startswith('sk_'):
            return self.sk.lam(lenh, tt.get('sk') or {}, gia_tri)
        if self.fb and str(lenh).startswith('fb_'):
            kq = self.fb.lam(lenh, tt.get('fb') or {}, gia_tri)
            if lenh == 'fb_xem' and self.sk and isinstance(kq.get('fb'), dict):
                kq['fb']['suc_khoe'] = self.sk.xem()        # B127: thẻ Sức khoẻ Facebook ở màn Truyền thông
            return kq
        if self.nhom and str(lenh).startswith('nh_'):
            return self.nhom.lam(lenh, tt.get('nhom') or {}, gia_tri)
        if self.ht and str(lenh).startswith('ht_'):
            return self.ht.lam(lenh, tt.get('ht') or {}, gia_tri)
        if self.hd and str(lenh).startswith('hd_'):
            return self.hd.lam(lenh, tt.get('hd') or {}, gia_tri)
        if self.ky and str(lenh).startswith('ky_'):
            return self.ky.lam(lenh, tt.get('ky') or {}, gia_tri, lien_he=self._lien_he(tt))
        if lenh == 'seo_xem':
            return {'msg': 'Đã lấy bài nháp và bộ từ khoá.', 'seo': self.xem(tt)}
        if not tt.get('goc'):
            return {'error': 'Chưa đặt địa chỉ website trong cau-hinh.json.'}
        if lenh == 'seo_viet':
            return self.viet(tt)
        if lenh == 'seo_ngay':
            return self.ngay(tt)
        if lenh == 'vd_viet':
            return self.viet_video(tt)
        if lenh == 'seo_kiem':
            noi = self._hoi_noi(time.time(), ep=True)[0]
            return {'msg': 'Tự đăng blog: %s.' % NOI_CHU.get(noi, '').lower(), 'hoi_ngay': True}
        if lenh == 'seo_tu_dang':
            return self.dang(tt)
        if lenh in ('gsc_noi', 'gsc_keo'):
            if not self.gsc:
                return {'error': 'Máy chủ này chưa nối phần Search Console.'}
            return self.gsc.noi() if lenh == 'gsc_noi' else self.gsc.keo()
        if lenh == 'gbp_co':
            with self._khoa:
                so = self._doc()
                so['gbp_co'] = not so.get('gbp_co')
                self._ghi(so)
            return {'msg': 'Đã ghi: công ty đã có hồ sơ Google. Máy chủ thôi nhắc.' if so['gbp_co'] else 'Đã ghi: công ty chưa có hồ sơ Google. Máy chủ nhắc mỗi tuần một lần.',
                    'hoi_ngay': True}
        if lenh == 'seo_tam_dung':
            with self._khoa:
                so = self._doc()
                so['tam_dung'] = not so['tam_dung']
                self._ghi(so)
            return {'msg': 'Đã tạm dừng tự đăng blog. Máy chủ không đăng bài nào tới khi bật lại.' if so['tam_dung'] else 'Đã bật lại tự đăng blog.', 'hoi_ngay': True}
        if lenh not in ('seo_dang', 'seo_bo', 'seo_sua', 'seo_an', 'seo_hien'):
            return {'error': 'Phòng này không nhận lệnh đó.'}
        ma, _, them = str(gia_tri or '').partition(':')
        ma = ma.strip()
        if not re.fullmatch(r'b\d{6,16}', ma):
            return {'error': 'Mã bài nháp không đúng. Mã có dạng b và một dãy số, xem trên màn Website & SEO.'}
        if lenh in ('seo_an', 'seo_hien'):
            return self.an_hien(tt, ma, lenh == 'seo_an')
        if lenh == 'seo_dang' and tt.get('noi') == 'ok':      # đã nối cổng ghi: Duyệt đăng là đăng ngay (vẫn qua cổng kiểm và trần mỗi tuần)
            return self.dang(tt, ma)
        with self._khoa:
            so = self._doc()
            n = next((x for x in so['nhap'] if x['ma'] == ma), None)
            if not n:
                return {'error': 'Không thấy bài nháp đó.'}
            if lenh == 'seo_dang':
                if n.get('tt') != 'nhap':
                    return {'error': 'Bài này không còn chờ duyệt (%s).' % TT_CHU.get(n.get('tt'), '').lower()}
                n['tt'], n['luc_duyet'] = 'duyet', time.time()
                self._ghi(so)
                return {'msg': 'Đã duyệt bài "%s". Chép bài sang trang quản trị website rồi đăng ở đó. Bài lên site thì máy chủ tự ghi đã lên.'
                        % n['tieu_de'][:60], 'hoi_ngay': True}
            if lenh == 'seo_bo':
                if n.get('tt') in ('da-len', 'da-dang', 'dang-dang', 'khong-ro', 'an'):
                    return {'error': 'Bài này đã gửi lên site. Dùng Ẩn bài, hay gỡ trong trang quản trị website.'}
                n['tt'] = 'bo'
                self._ghi(so)
                return {'msg': 'Đã bỏ bài "%s". Cụm từ khoá này chỉ được viết lại khi các cụm khác đã có bài.' % n['tieu_de'][:60], 'hoi_ngay': True}
            if n.get('tt') not in CHO:
                return {'error': 'Chỉ viết lại được bài chưa lên site.'}
            if n.get('sua', 0) >= seo.SUA_TOI_DA:
                return {'error': 'Bài này đã viết lại %d lần. Sửa thẳng trong trang quản trị website khi chép sang.' % seo.SUA_TOI_DA}
            them = them.strip()
            if len(them) < 4:
                return {'error': 'Ghi điều cần sửa sau dấu hai chấm.'}
            cu = dict(n)
        return self.viet(tt, sua=(cu, them))

    # ---------- B108: báo cáo tuần một trang ----------
    def _co_bc(self):
        return bool(self.fb or self.ky)       # số liệu chính của báo cáo (Reel, khách hỏi) đến từ hai phần này

    def _bc_ds(self):
        ds = gat.doc_json(self._tep('bao-cao-tuan.json'), mac_dinh=[])[0]
        return [b for b in ds if isinstance(b, dict)] if isinstance(ds, list) else []

    def bao_tuan(self, tt):
        """Lập báo cáo tuần trước từ số liệu đã có (Reel, khách hỏi, Search Console, nhóm, sitemap), ghi bao-cao-tuan.json. Lập lại thì thay bản cùng tuần."""
        now = time.time()
        bc = bct.lap(now, self.fb._nk() if self.fb else {}, self.fb.binh_luan() if self.fb else [], self.ky.ds() if self.ky else [],
                     (tt.get('gsc') or {}).get('bang') if (tt.get('gsc') or {}).get('tt') == 'ok' else {},
                     self.nhom.xem()['bai'] if self.nhom else None, tt.get('trang') or self._trang)
        with self._khoa:
            gat.ghi_json(self._tep('bao-cao-tuan.json'), bct.them(self._bc_ds(), bc), ma_hoa='utf-8', xuong_dong='\n', ensure_ascii=False)
        return {'msg': 'Đã lập báo cáo tuần %s tới %s. Xem ở màn Báo cáo tuần.' % (time.strftime('%d/%m', time.localtime(bc['tu'])),
                                                                                   time.strftime('%d/%m', time.localtime(bc['den'] - 1))), 'hoi_ngay': True}

    def _lien_he(self, tt):
        """B100: tên công ty, số điện thoại trên website, trang dịch vụ thu gom chất thải y tế (có trên site thì dẫn trang đó, chưa có thì trang chủ)."""
        goc = tt.get('goc') or ''
        trang = (goc + TRANG_Y_TE) if TRANG_Y_TE in self._trang else goc
        return {'cong_ty': self.ten_cong_ty(), 'sdt': next((x['chu'] for x in tt.get('gbp') or [] if x.get('ma') == 'sdt'), ''), 'trang': trang}

    def _nguon(self, goc, trang):
        """Chữ và ảnh lấy từ website cho lời dặn: trang chủ, giới thiệu, liên hệ và các trang dịch vụ (không lấy blog, chuyên mục, tuyển dụng)."""
        chon = [p for p in trang if p == '/' or not re.match(r'/(?:blogs?|categories|careers|chinh-sach)', p)]
        chon = (sorted(chon, key=lambda p: p != TRANG_Y_TE)[:8]) or ['/']     # B102: trang chất thải y tế luôn được đọc (bài hỏi đáp y tế viết từ trang đó)
        chu, anh = [], []
        for p in chon:
            t = self.lay(goc + ('' if p == '/' else p))
            if t:
                chu.append('--- Trang %s ---\n%s' % (p, seo.chu_trang(t)[:5000]))
                anh += seo.anh_trong(t)
        return '\n\n'.join(chu), list(dict.fromkeys(anh))

    # ---------- B99: bản đồ từ khoá và vòng SEO hằng ngày ----------
    def _tep(self, ten):
        return os.path.join(os.path.dirname(self.tep), ten)

    def _ban_do_lam(self, tt, now):
        """Bản đồ từ khoá theo sitemap: tiêu đề của trang chủ và các trang dịch vụ (đọc mỗi ngày một lần), bài blog nhận diện theo đường dẫn.
        Ghi seo-ban-do.json. Chưa có sitemap thì trả bản đồ lần trước (rỗng: không chặn gì)."""
        trang = list(tt.get('trang') or [])
        if not trang or not tt.get('goc') or (self._bd and now - self._bd_luc < 86400):
            return self._bd
        tieu, thieu, da_doc = {}, {}, set()
        for p in trang:
            if p.startswith('/blogs/'):
                tieu[p] = ''
            elif not sn.NGOAI_TRANG.search(p):
                t = self.lay(tt['goc'] + ('/' if p == '/' else p)) or ''
                m = re.search(r'<title[^>]*>(.*?)</title>', t, re.S | re.I)
                tieu[p] = m.group(1) if m else ''
                loai = sn.loai_ld(seo._ld(t))
                if t:
                    da_doc.add(p)
                if t and p != '/' and [k for k in sn.SCHEMA_CAN if k not in loai]:
                    thieu[p] = [k for k in sn.SCHEMA_CAN if k not in loai]
        self._bd, self._thieu, self._bd_luc, self._da_doc = sn.ban_do(tieu, (tt.get('gsc') or {}).get('bang')), thieu, now, da_doc
        gat.ghi_json(self._tep('seo-ban-do.json'), {'luc': now, 'goc': tt['goc'], 'cum': self._bd, 'thieu_schema': thieu},
                     ma_hoa='utf-8', xuong_dong='\n', ensure_ascii=False)
        return self._bd

    @staticmethod
    def _an_thit_ly(n, bd):
        x = sn.an_thit(n.get('tieu_de', ''), n.get('slug', ''), n.get('cum_ma'), bd)
        return ('Bài ăn thịt từ khoá "%s" của trang %s: hai trang cùng nhắm một cụm thì cả hai cùng tụt. Máy chủ viết bài khác cho cụm chưa có trang.'
                % (x[1], x[0])) if x else ''

    def ngay(self, tt):
        """Vòng SEO một ngày: giữ lại bài nháp ăn thịt từ khoá, đo lại việc cũ, chọn một việc tác động lớn nhất rồi làm (viết bài) hay
        ghi đề xuất cho chủ, cập nhật báo cáo tuần. Mỗi ngày một lần (lệnh tay chạy lại được)."""
        now = time.time()
        hom_nay = time.strftime('%Y-%m-%d', time.localtime(now))
        bd = self._ban_do_lam(dict(tt, gsc=tt.get('gsc') or {}), now)
        if not bd:
            return {'error': 'Chưa đọc được sitemap của website nên chưa lập được bản đồ từ khoá.'}
        bang = (tt.get('gsc') or {}).get('bang') or {}
        dau_ngay = time.mktime(time.localtime(now)[:3] + (0, 0, 0, 0, 0, -1))
        with self._khoa:
            so = self._doc()
            viec = [v for v in so.get('viec') or [] if isinstance(v, dict)]
            sn.chuyen_cu(viec)
            sn.danh_xong(viec, self._ban_ghi_tuan())
            sn.het_thieu(viec, self._thieu, self._da_doc)
            for n in so['nhap']:
                ly = self._an_thit_ly(n, bd) if n.get('tt') in CHO else ''
                if ly:
                    n.update(tt='truot', ly=ly, luc_truot=now)
                    viec.append({'luc': now, 'ngay': hom_nay, 'loai': 'an-thit', 'muc': '/blogs/' + n['slug'], 'cum': n.get('cum', ''), 'tu_dong': True,
                                 'chu': 'Giữ bài nháp "%s" lại, không đăng.' % n['tieu_de'][:80], 'kq': ly, 'truoc': {}, 'sau': {}})
            sn.do_lai(viec, bd, bang, now)
            viet_duoc = not any(x >= dau_ngay for x in so['thu']) and sum(
                1 for n in so['nhap'] if n.get('tu_dong') and n.get('luc', 0) >= seo.dau_tuan(now)) < seo.BAI_TUAN
            u = sn.chon(sn.ung_vien(bd, bang, self._thieu, viet_duoc), viec, now)
            if u:
                u = dict(u, luc=now, ngay=hom_nay, truoc=sn.do(u, bd, bang), sau=None, kq=sn.kq_dau(u))
                viec.append(u)
            so['viec'], so['ngay_seo'] = viec[-sn.GIU_VIEC:], hom_nay
            self._ghi(so)
            self._ghi_seo('hang-sua.json', {'luc': now, 'viec': sn.hang_sua(so['viec'])})
        if u and u['loai'] == 'bai-moi':
            r = self.viet(tt, cum_ma=u['ma_cum'])
            with self._khoa:
                so = self._doc()
                v = next((v for v in so.get('viec') or [] if v.get('luc') == now and v.get('loai') == 'bai-moi'), None)
                if v:
                    v['kq'] = r.get('msg') or r.get('error') or ''
                    self._ghi(so)
        kiem = self._kiem_nho(tt, bd, now)
        self._gui_tuan(tt)
        self._bao_tuan(tt, now)
        return {'msg': 'Vòng SEO hôm nay: %s%s' % (u['chu'] if u else 'không còn việc nào mới.', (' ' + kiem) if kiem else ''), 'hoi_ngay': True}

    def _ghi_seo(self, ten, du_lieu):
        os.makedirs(self._tep('seo'), exist_ok=True)
        gat.ghi_json(self._tep(os.path.join('seo', ten)), du_lieu, ma_hoa='utf-8', xuong_dong='\n', ensure_ascii=False)

    def _kiem_nho(self, tt, bd, now):
        """B144: việc kiểm nhỏ hôm nay bằng script luật của plugin claude-seo (không tốn lượt Claude). Kết quả ở seo/ngay, lượt tuần đọc và sửa.
        Ghi một việc 'kiem-nho' vào sổ; trả câu cho người đọc ('' khi hôm nay không có việc kiểm)."""
        lt = time.localtime(now)
        ngay = time.strftime('%Y-%m-%d', lt)
        crawl = sorted(glob.glob(self._tep(os.path.join('seo', '20*', 'audit', 'raw', 'crawl-summary.json'))))
        ds = sn.lenh_nho(lt.tm_wday, tt.get('goc', '').rstrip('/'), sorted({c['dich'] for c in bd if c.get('dich') and sn.hang(c['dich']) == 0}),
                         crawl[-1] if crawl else '')
        if not self.chay_kiem or not ds:
            return ''
        loi = []
        os.makedirs(self._tep(os.path.join('seo', 'ngay')), exist_ok=True)
        for i, (ten, ts) in enumerate(ds):
            ma = self.chay_kiem(ten, ts, self._tep(os.path.join('seo', 'ngay', '%s-%s%s.json' % (ngay, ten, '-%d' % i if len(ds) > 1 else ''))))
            if ma != 0:
                loi.append(str(ma))
        viec = sn.VIEC_NHO[lt.tm_wday][1]
        kq = 'Xong, kết quả ở Nhat-ky\\seo\\ngay, lượt SEO tuần sẽ sửa.' if not loi else 'Có %d/%d lần chạy hỏng (mã %s).' % (len(loi), len(ds), ', '.join(loi))
        with self._khoa:
            so = self._doc()
            so['viec'] = (list(so.get('viec') or []) + [{'luc': now, 'ngay': ngay, 'loai': 'kiem-nho', 'muc': ds[0][0], 'cum': '', 'tu_dong': True,
                                                        'chu': viec + '.', 'kq': kq, 'truoc': {}, 'sau': {}}])[-sn.GIU_VIEC:]
            self._ghi(so)
        return 'Kiểm nhỏ: %s. %s' % (viec.lower(), kq)

    def _gui_tuan(self, tt):
        """B144: bản tin SEO tuần vào hộp thư bàn người duyệt (_hop-thu\\seo-tuan), mỗi lượt tuần một lần. Chỉ ghi, không đọc lại."""
        b, hop = self._ban_ghi_tuan(), self.hop() if self.hop else ''
        chu = sn.tin_tuan(b, self.ten_cong_ty())
        if not chu or not hop:
            return
        with self._khoa:
            so = self._doc()
            if so.get('tin_tuan') == b.get('thu_muc', b['ngay']):
                return
            try:
                os.makedirs(os.path.join(hop, 'seo-tuan'), exist_ok=True)
                gat.ghi_de(os.path.join(hop, 'seo-tuan', 'seo-tuan-%s.md' % b['ngay']), chu, ma_hoa='utf-8')
            except OSError:
                return
            so['tin_tuan'] = b.get('thu_muc', b['ngay'])
            self._ghi(so)

    def _viec_chu(self, tt, so, now):
        """Việc chủ cần làm: đề xuất 14 ngày qua, tên và số điện thoại lệch giữa page Facebook và website, việc trên hồ sơ Google."""
        ra = [v['chu'] for v in so.get('viec') or [] if not v.get('tu_dong') and not v.get('sua_site') and now - v.get('luc', 0) < sn.KHONG_LAP]
        f = tt.get('fb') or {}
        ra += sn.nap_lech(tt.get('gbp'), f.get('page'), f.get('sdt'))
        gbp = {x['ma'] for x in tt.get('gbp') or []}
        ra.append('Hồ sơ Google Maps do một tài khoản khác giữ: nhờ người giữ hồ sơ thêm chủ sở hữu, rồi chép từ thẻ Hồ sơ Google (màn Website & SEO trong app) các mục '
                  + ', '.join(t for m, t in (('danh_muc', 'danh mục'), ('gio', 'giờ mở cửa'), ('mo_ta', 'mô tả'), ('dich_vu', 'dịch vụ')) if m in gbp)
                  + '. Có link hồ sơ thật thì gửi để nhúng bản đồ vào website.')
        return ra

    def _bao_tuan(self, tt, now):
        with self._khoa:
            so = self._doc()
        tep = self._tep('seo-tuan.json')
        cu = gat.doc_json(tep, mac_dinh={})[0]
        gat.ghi_json(tep, sn.tuan(cu if isinstance(cu, dict) else {}, self._bd, (tt.get('gsc') or {}).get('bang'), so.get('viec'), self._viec_chu(tt, so, now), now),
                     ma_hoa='utf-8', xuong_dong='\n', ensure_ascii=False)

    def _xem_ngay(self, tt):
        """Thẻ SEO hằng ngày: bản đồ từ khoá, báo cáo tuần mới nhất, việc gần đây, gợi ý chữ cho video Reel."""
        t = gat.doc_json(self._tep('seo-tuan.json'), mac_dinh={})[0]
        tuan = ((t if isinstance(t, dict) else {}).get('tuan') or [{}])[0]
        with self._khoa:
            viec = list(self._doc().get('viec') or [])[-10:][::-1]
        return {'chay': (tt.get('gsc') or {}).get('tt') == 'ok', 'ngay': tt.get('ngay_seo', ''), 'tuan': tuan, 'viec': viec,
                'ban_do': [[c['cum'], c['dich'] or ('chưa có, máy chủ viết bài' if c['co_trang'] else 'chưa có trang dịch vụ'), ', '.join(c['trung']) or '—',
                            seo._vt(c['vt28']), str(c['hien'])] for c in self._bd],
                'reel': sn.reel(self._bd, tt.get('gbp')) if self._bd else []}

    def viet(self, tt, sua=None, cum_ma=None):
        """Một lượt Claude: viết một bài nháp mới, hay viết lại bài `sua` = (bài cũ, yêu cầu). Bài mới ghi lần thử trước khi gọi, nên lượt hỏng không lặp.
        B99: bài mới chỉ nhắm cụm chưa có trang đích (cum_ma: cụm vòng hằng ngày chọn), và qua luật chống ăn thịt từ khoá."""
        goc, now = tt.get('goc'), time.time()
        trang = list(tt.get('trang') or [])
        if not trang:
            return {'error': 'Chưa đọc được sitemap của website nên chưa biết trang nào có sẵn. Thử lại sau.'}
        with self._khoa:
            so = self._doc()
            if not sua:
                so['thu'].append(now)
                self._ghi(so)
            nhap = so['nhap']
        su_that, anh = self._nguon(goc, trang)
        if len(su_that) < 500:
            return {'error': 'Không đọc được chữ trên các trang của website.'}
        cu, yeu_cau = sua if sua else (None, '')
        bd = self._ban_do_lam(tt, now)
        trong = sn.cum_trong(bd) if bd else None
        bo = [c for c in seo.bo_tu_khoa() if trong is None or c['ma'] in trong]
        # B102: khi site có trang dịch vụ chất thải y tế, hai bài hỏi đáp y tế được viết trước (mỗi bài một lần), rồi mới tới vòng cụm khu vực
        y_te = next((c for c in seo.BAI_Y_TE if c['ma'] not in {n.get('cum_ma') for n in nhap}), None) if TRANG_Y_TE in trang else None
        cum = next((c for c in seo.bo_tu_khoa() + list(seo.BAI_Y_TE) if c['ma'] == cu.get('cum_ma')), None) if cu else \
            next((c for c in bo if c['ma'] == cum_ma), None) if cum_ma else y_te or seo.chon_cum(bo, nhap)
        if not cum:
            return {'error': 'Không còn cụm từ khoá nào chưa có trang đích. Máy chủ không viết bài trùng cụm của trang đang có.'}
        dich = TRANG_Y_TE if cum['ma'].startswith('y-te-') else sn.trang_dv(bd, cum['ma'])
        chu, loi = self.nghi_ai(seo.loi_dan(cum, su_that, trang, anh, sua=(cu, yeu_cau) if cu else None, dich=dich))
        if loi:
            return {'error': loi}
        slug_cu = [p[len('/blogs/'):] for p in trang if p.startswith('/blogs/')] + [n.get('slug') for n in nhap if not cu or n['ma'] != cu['ma']]
        bai, ly = seo.doc_bai(chu, trang, anh, slug_cu)
        ly = ly or self._an_thit_ly(dict(bai, cum_ma=cum['ma']), bd)
        if ly:
            return {'error': ('Bản viết lại chưa dùng được: %s' % ly) if cu else ('Bài Claude viết chưa dùng được: %s Lần sau máy chủ viết lại cụm này.' % ly)}
        with self._khoa:
            so = self._doc()
            if cu:
                n = next((x for x in so['nhap'] if x['ma'] == cu['ma']), None)
                if not n or n.get('tt') not in CHO:
                    return {'error': 'Bài đó vừa đổi trạng thái, bản viết lại không được ghi.'}
                n.update(bai, sua=n.get('sua', 0) + 1, tt='nhap', luc_sua=time.time())
            else:
                so['nhap'].append(dict(bai, ma='b%d' % int(now * 1000), cum_ma=cum['ma'], cum=cum['cum'], luc=now, tt='nhap', sua=0, tu_dong=True))
            self._ghi(so)
        return {'msg': '%s bài nháp "%s" cho cụm "%s".' % ('Đã viết lại' if cu else 'Đã viết', bai['tieu_de'], cum['cum']), 'hoi_ngay': True}

    # ---------- B109: một nội dung, nhiều nơi: mỗi video Reel thêm một bài blog ngắn có thẻ Video ----------
    def _reel_cho(self, tt, now, ep=False):
        """Video Reel lên page trong 7 ngày chưa có bài blog đi kèm (và chưa thử), cũ trước; None khi chưa tới lượt: từ GIO_VIET giờ, mỗi ngày
        thử một lần, tuần này chưa viết đủ VIDEO_TUAN bài. ep: lệnh tay, bỏ qua giờ và lượt trong ngày."""
        if not self.fb or not tt.get('goc') or not tt.get('trang'):
            return None
        nhap = tt.get('nhap') or []
        if not ep:
            dau_ngay = time.mktime(time.localtime(now)[:3] + (0, 0, 0, 0, 0, -1))
            if time.localtime(now).tm_hour < seo.GIO_VIET or any(x >= dau_ngay for x in tt.get('thu_video') or []):
                return None
        if sum(1 for n in nhap if n.get('video') and n.get('luc', 0) >= seo.dau_tuan(now)) >= seo.VIDEO_TUAN:
            return None
        xong = {n.get('reel_ma') for n in nhap} | set(tt.get('reel_thu') or [])
        return next((r for r in self.fb.reel_da_dang(now, ngay=7) if r['ma'] not in xong), None)

    def viet_video(self, tt):
        """Một lượt Claude: bài blog ngắn cho video Reel kế, nhắm chủ đề video kèm một địa danh (lần lượt theo bộ địa danh), qua cùng cổng kiểm
        và luật chống ăn thịt từ khoá như bài SEO. Ghi lần thử (và mã video) trước khi gọi: mỗi video chỉ thử một lần."""
        now, goc = time.time(), tt.get('goc') or ''
        r = self._reel_cho(tt, now, ep=True)
        if not r:
            return {'error': 'Không có video Reel nào mới lên page trong 7 ngày mà chưa có bài blog, hay tuần này đã đủ %d bài video.' % seo.VIDEO_TUAN}
        trang = list(tt.get('trang') or [])
        with self._khoa:
            so = self._doc()
            so['thu_video'] = ([x for x in so.get('thu_video') or [] if isinstance(x, (int, float))] + [now])[-20:]
            so['reel_thu'] = ([x for x in so.get('reel_thu') or [] if isinstance(x, str)] + [r['ma']])[-50:]
            self._ghi(so)
            dia = seo.DIA_DANH[sum(1 for n in so['nhap'] if n.get('video')) % len(seo.DIA_DANH)][0]
            nhap = so['nhap']
        su_that, anh = self._nguon(goc, trang)
        if len(su_that) < 500:
            return {'error': 'Không đọc được chữ trên các trang của website.'}
        bd = self._ban_do_lam(tt, now)
        giu = [c['cum'] for c in bd if c.get('dich')]
        chu, loi = self.nghi_ai(seo.loi_dan_video(r, dia, su_that, trang, anh, giu))
        if loi:
            return {'error': loi}
        slug_cu = [p[len('/blogs/'):] for p in trang if p.startswith('/blogs/')] + [n.get('slug') for n in nhap]
        bai, ly = seo.doc_bai(chu, trang, anh, slug_cu)
        bai = seo.chen_video(bai, r['link'], r['tieu_de'], goc) if bai else None
        ly = ly or ('' if bai else 'Đường dẫn video trên page không đúng dạng.')
        ly = ly or seo.kiem_dang(bai, trang) or self._an_thit_ly(dict(bai, cum_ma='video-' + r['ma']), bd)
        if ly:
            return {'error': 'Bài blog cho video "%s" chưa dùng được: %s Máy chủ không viết lại bài cho video này.' % (r['tieu_de'][:60], ly)}
        with self._khoa:
            so = self._doc()
            so['nhap'].append(dict(bai, ma='b%d' % int(now * 1000), cum_ma='video-' + r['ma'], cum='Video: %s (%s)' % (r['tieu_de'][:60], dia),
                                   luc=now, tt='nhap', sua=0, tu_dong=True, video=r['link'], reel_ma=r['ma']))
            self._ghi(so)
        return {'msg': 'Đã viết bài blog "%s" cho video "%s". Bài có thẻ Video nên lên trang Video của website.' % (bai['tieu_de'], r['tieu_de'][:60]), 'hoi_ngay': True}

    def xem(self, tt):
        """Dữ liệu cho màn Website & SEO: bài nháp (kèm schema Article), bộ từ khoá theo dịch vụ, Search Console, việc ngoài site."""
        goc, ten = tt.get('goc') or '', self.ten_cong_ty()
        noi = tt.get('noi') == 'ok'
        nhap = [dict(n, tt_chu='Tự đăng khi tới giờ' if noi and n.get('tt') in CHO else TT_CHU.get(n.get('tt'), ''), hen=self._hen(n) if noi and n.get('tt') in CHO else 0,
                     schema=json.dumps(seo.schema_bai(n, goc, ten), ensure_ascii=False, indent=2))
                for n in tt.get('nhap') or []]
        dem = {}
        for n in tt.get('nhap') or []:
            dem[n.get('cum_ma')] = dem.get(n.get('cum_ma'), 0) + 1
        bo = seo.bo_tu_khoa()
        nhom = [{'dich_vu': cum, 'cum': [dict(c, bai=dem.get(c['ma'], 0)) for c in bo if c['dich_vu'] == cum]} for _, cum in seo.DICH_VU]
        return {'goc': goc, 'quan_tri': self.quan_tri(), 'trang': len(tt.get('trang') or []),
                'bai_site': sum(1 for x in tt.get('trang') or [] if x.startswith('/blogs/')), 'loi_site': tt.get('loi_site', ''),
                'nhap': nhap, 'tu_khoa': nhom, 'ke': (seo.chon_cum(bo, tt.get('nhap')) or {}).get('cum', ''),
                'gsc': dict(tt.get('gsc') or {}, noi=(tt.get('gsc') or {}).get('tt') == 'ok', chu=GSC_CHU.get((tt.get('gsc') or {}).get('tt'), 'Chưa nối'),
                            buoc=list(seo.GSC_BUOC), co_nut=bool(self.gsc)),
                'ngay': self._xem_ngay(tt),
                'gbp': {'muc': list(tt.get('gbp') or []), 'co': bool(tt.get('gbp_co')), 'tao': TAO_GBP}, 'ngoai_site': [{'ma': m, 'ten': t, 'chu': c} for m, t, c in seo.NGOAI_SITE],
                'blog': {'noi': tt.get('noi', 'tat'), 'chu': NOI_CHU.get(tt.get('noi'), 'Chưa nối'), 'tam_dung': bool(tt.get('tam_dung')), 'buoc': list(seo.BUOC_NOI_BLOG),
                         'render': RENDER, 'tuan': self._da_tuan({'nhap': tt.get('nhap') or []}, time.time()), 'toi_da': seo.BAI_TUAN},
                'lich': 'Thứ Hai và thứ Năm, từ %dh, mỗi lần một bài (tối đa %d bài một tuần). Mỗi video Reel mới trên page thêm một bài ngắn có thẻ Video, tối đa %d bài một tuần.' % (seo.GIO_VIET, seo.BAI_TUAN, seo.VIDEO_TUAN),
                'fb_hs': self.fb.ho_so_ra() if self.fb else None, 'hd': self.hd.xem(time.time()) if self.hd else None}     # B105
