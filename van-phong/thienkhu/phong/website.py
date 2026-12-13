# -*- coding: utf-8 -*-
"""Phòng Website & SEO (B94): canh website công khai của công ty, giữ bộ từ khoá khu vực, mỗi tuần viết hai bài blog nháp để chủ duyệt.

- Chỉ đọc website công khai (GET sitemap.xml và vài trang dịch vụ): không khoá, không đăng nhập. Địa chỉ ở cau-hinh.json (website_url).
- Mỗi bài là MỘT lượt Claude không công cụ nào (dau_nao_nghi với doc_kho=False), chỉ viết từ chữ lấy trên chính website. Lượt hỏng không thử lại
  trong ngày. Bài Claude trả về qua seo.doc_bai: sai dạng, có giá tiền, trỏ tới trang không có thì bỏ.
- Bài chỉ lên site khi chủ đăng trong trang quản trị website (bài viết nằm ở hệ thống quản trị của site, cần đăng nhập của chủ). Máy chủ không có
  khoá ghi và không ghi sang đó: bấm "Duyệt đăng" là bài vào hàng chờ chép; khi sitemap có đường dẫn của bài thì máy chủ tự ghi "đã lên site".
- Search Console chưa nối: thẻ "Chưa nối" và ba bước cho chủ. Máy chủ không tạo khoá hay OAuth nào.
Sổ bài nháp: một tệp JSON trong Nhat-ky (dữ liệu chạy, được sao lưu)."""
import json
import re
import threading
import time
import urllib.request

from .. import ghi_an_toan as gat
from .. import seo
from . import THAP, VUA, Phong

TAC_NHAN = {'User-Agent': 'Mozilla/5.0 (compatible; may-chu-noi-bo)'}
TRANG_TOI_DA = 2 * 1024 * 1024
TT_CHU = {'nhap': 'Chờ duyệt', 'duyet': 'Chờ chép sang trang quản trị', 'da-len': 'Đã lên site', 'bo': 'Đã bỏ'}


def lay_trang(url, het_gio=20):
    """GET một trang công khai, trả chữ (cắt ở TRANG_TOI_DA) hay None khi không lấy được."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=TAC_NHAN), timeout=het_gio) as r:
            return r.read(TRANG_TOI_DA).decode('utf-8', 'replace') if r.status == 200 else None
    except Exception:
        return None


class Website(Phong):
    ma, ten, mau, nhip = 'website', 'Website & SEO', '#2f9e8f', 3600
    vai_tro = 'Phòng Website & SEO: canh website công ty, bộ từ khoá theo khu vực, mỗi tuần hai bài blog nháp để chủ duyệt'
    icon = 'tim'

    def __init__(self, tep, goc=lambda: '', nghi=lambda loi: ('', 'Chưa nối Claude.'), lay=lay_trang, ten_cong_ty=lambda: '', quan_tri=lambda: '', fb=None, nhom=None):
        self.tep, self.goc, self.nghi_ai, self.lay, self.ten_cong_ty, self.quan_tri = tep, goc, nghi, lay, ten_cong_ty, quan_tri
        self.nhom = nhom        # B96: duyệt bài chờ nhóm Facebook (phong/nhom_fb.py); None thì không có
        self.fb = fb            # B95: phần Truyền thông Facebook (phong/facebook.py) chạy trong vòng của phòng này; None thì không có
        self._trang = []        # đường dẫn trên website theo sitemap lượt trước (phần Facebook dẫn link bài blog)
        self._khoa = threading.Lock()

    # ---------- sổ bài nháp ----------
    def _doc(self):
        so = gat.doc_json(self.tep, mac_dinh={})[0]
        so = so if isinstance(so, dict) else {}
        so['nhap'] = [n for n in so.get('nhap') or [] if isinstance(n, dict) and n.get('ma')]
        so['thu'] = [x for x in so.get('thu') or [] if isinstance(x, (int, float))][-20:]
        return so

    def _ghi(self, so):
        giu = sorted(so['nhap'], key=lambda n: (n.get('tt') in ('nhap', 'duyet'), n.get('luc', 0)), reverse=True)[:seo.GIU_NHAP]
        so['nhap'] = sorted(giu, key=lambda n: n.get('luc', 0), reverse=True)
        gat.ghi_json(self.tep, so, bak=True, ma_hoa='utf-8', xuong_dong='\n', ensure_ascii=False)

    # ---------- hỏi thăm ----------
    def dau(self):
        return dict({'goc': '', 'nhap': [], 'thu': [], 'trang': [], 'loi_site': ''}, **({'fb': self.fb.dau()} if self.fb else {}),
                    **({'nhom': self.nhom.dau()} if self.nhom else {}))

    def kiem(self, truoc, now):
        tt = self._kiem_web(truoc, now)
        if self.fb:
            tt['fb'] = self.fb.kiem((truoc or {}).get('fb') if truoc else None, now)
        if self.nhom:
            tt['nhom'] = self.nhom.kiem((truoc or {}).get('nhom'), now)
        return tt

    def nghi(self, tt):
        return min(self.nhip, self.fb.nghi(tt.get('fb'), time.time())) if self.fb else self.nhip

    def blog(self):
        """Địa chỉ đầy đủ các bài blog đã có trên website (theo sitemap lượt trước), cho phần Facebook dẫn link về web."""
        goc = self.goc()
        return [goc + p for p in self._trang if p.startswith('/blogs/')] if goc else []

    def _kiem_web(self, truoc, now):
        goc = self.goc()
        tt = {'goc': goc, 'nhap': [], 'thu': [], 'trang': [], 'loi_site': '', 'luc': now}
        with self._khoa:
            so = self._doc()
            if goc:
                xml = self.lay(goc + '/sitemap.xml')
                if xml is None:
                    tt['loi_site'] = 'Không đọc được sitemap.xml của website.'
                    tt['trang'] = list((truoc or {}).get('trang') or [])
                else:
                    tt['trang'] = self._trang = seo.doc_sitemap(xml, goc)
                    doi = False
                    for n in so['nhap']:            # bài chưa bỏ mà đường dẫn của nó đã có trên site: chủ đã đăng
                        if n.get('tt') in ('nhap', 'duyet') and '/blogs/' + n.get('slug', '') in tt['trang']:
                            n['tt'], n['luc_len'], doi = 'da-len', now, True
                    if doi:
                        self._ghi(so)
            tt['nhap'], tt['thu'] = so['nhap'], so['thu']
        return tt

    def _su_kien_web(self, truoc, tt, now):
        cu = {n['ma']: n.get('tt') for n in (truoc or {}).get('nhap') or []}
        return ['Bài "%s" đã lên website' % n['tieu_de'][:60] for n in tt.get('nhap') or [] if n.get('tt') == 'da-len' and cu.get(n['ma']) in ('nhap', 'duyet')]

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
        chi_tiet = ('Website có %d trang, %d bài blog. Bài nháp: %d chờ duyệt, %d chờ chép sang trang quản trị, %d đã lên site. '
                    'Mỗi thứ Hai và thứ Năm máy chủ viết một bài nháp. Search Console: chưa nối. Mở màn Website & SEO để đọc, duyệt hay bỏ bài.'
                    % (n_trang, bai, cho, chep, da_len))
        if tt.get('loi_site'):
            return {'st': 'wait', 'off': False, 'pill': 'Không đọc được', 'text': tt['loi_site'], 'detail': chi_tiet}
        if cho or chep:
            return {'st': 'wait', 'off': False, 'pill': 'Chờ chủ', 'text': '%d bài nháp chờ duyệt, %d chờ chép' % (cho, chep), 'detail': chi_tiet}
        return {'st': 'ready', 'off': False, 'pill': '', 'text': 'Website %d trang, %d bài blog' % (n_trang, bai), 'detail': chi_tiet}

    def _can_de_y_web(self, tt, now):
        cu = [n for n in tt.get('nhap') or [] if n.get('tt') in ('nhap', 'duyet') and now - n.get('luc', now) > 3 * 86400]
        if not cu:
            return []
        return [{'muc': VUA if len(cu) > 2 else THAP, 'ma': 'website-cho', 'text': '%d bài blog nháp chờ quá 3 ngày' % len(cu),
                 'goi_y': 'Mở màn Website & SEO, đọc rồi duyệt hay bỏ từng bài.'}]

    def _bao_cao_web(self, tt):
        if not tt.get('goc'):
            return ''
        return 'Website & SEO: %d bài nháp chờ duyệt, %d chờ chép, %d đã lên site.' % self._dem(tt)

    def _hen_web(self, tt, now):
        return ['seo_viet'] if tt.get('goc') and seo.den_gio_viet(tt.get('nhap'), tt.get('thu'), now) else []

    def _lenh_web(self, tt):
        if not tt.get('goc'):
            return []
        return [('seo_xem', 'Xem bài nháp và từ khoá'), ('seo_viet', 'Viết một bài nháp ngay'),
                ('seo_dang', 'Duyệt đăng', 'Mã bài nháp muốn duyệt đăng'), ('seo_bo', 'Bỏ bài nháp', 'Mã bài nháp muốn bỏ'),
                ('seo_sua', 'Nhờ viết lại', 'Mã bài, dấu hai chấm, rồi điều cần sửa. Ví dụ: b123456: bỏ đoạn cuối, nói thêm về Phú Quốc')]

    # ---------- gộp phần Facebook (B95) vào thẻ, mục Cần để ý, báo cáo, lịch và lệnh của phòng ----------
    def su_kien(self, truoc, tt, now):
        return self._su_kien_web(truoc, tt, now) + (self.fb.su_kien((truoc or {}).get('fb'), tt.get('fb'), now) if self.fb else []) \
            + (self.nhom.su_kien((truoc or {}).get('nhom'), tt.get('nhom'), now) if self.nhom else [])

    def the(self, tt, now):
        w = self._the_mot(tt, now)
        n = self.nhom.the(tt.get('nhom'), now) if self.nhom else None
        if not n:
            return w
        w = dict(w, detail=w['detail'] + ' ' + n['detail'])
        return dict(w, st='wait', pill=n['pill'], text=n['text'], off=False) if n['st'] == 'wait' and w['st'] != 'wait' else w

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
        return self._can_de_y_web(tt, now) + (self.fb.can_de_y(tt.get('fb'), now) if self.fb else []) + (self.nhom.can_de_y(tt.get('nhom'), now) if self.nhom else [])

    def bao_cao(self, tt):
        return ' '.join(x for x in (self._bao_cao_web(tt), self.fb.bao_cao(tt.get('fb')) if self.fb else '', self.nhom.bao_cao(tt.get('nhom')) if self.nhom else '') if x)

    def hen(self, tt, now):
        return self._hen_web(tt, now) + (self.fb.hen(tt.get('fb'), now) if self.fb else []) + (self.nhom.hen(tt.get('nhom'), now) if self.nhom else [])

    def lenh(self, tt):
        return self._lenh_web(tt) + (self.fb.lenh(tt.get('fb')) if self.fb else []) + (self.nhom.lenh(tt.get('nhom')) if self.nhom else [])

    # ---------- lệnh ----------
    def lam(self, lenh, tt, gia_tri=''):
        if self.fb and str(lenh).startswith('fb_'):
            return self.fb.lam(lenh, tt.get('fb') or {}, gia_tri)
        if self.nhom and str(lenh).startswith('nh_'):
            return self.nhom.lam(lenh, tt.get('nhom') or {}, gia_tri)
        if lenh == 'seo_xem':
            return {'msg': 'Đã lấy bài nháp và bộ từ khoá.', 'seo': self.xem(tt)}
        if not tt.get('goc'):
            return {'error': 'Chưa đặt địa chỉ website trong cau-hinh.json.'}
        if lenh == 'seo_viet':
            return self.viet(tt)
        if lenh not in ('seo_dang', 'seo_bo', 'seo_sua'):
            return {'error': 'Phòng này không nhận lệnh đó.'}
        ma, _, them = str(gia_tri or '').partition(':')
        ma = ma.strip()
        if not re.fullmatch(r'b\d{6,16}', ma):
            return {'error': 'Mã bài nháp không đúng. Mã có dạng b và một dãy số, xem trên màn Website & SEO.'}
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
                if n.get('tt') == 'da-len':
                    return {'error': 'Bài này đã lên site. Gỡ bài trong trang quản trị website.'}
                n['tt'] = 'bo'
                self._ghi(so)
                return {'msg': 'Đã bỏ bài "%s". Cụm từ khoá này chỉ được viết lại khi các cụm khác đã có bài.' % n['tieu_de'][:60], 'hoi_ngay': True}
            if n.get('tt') not in ('nhap', 'duyet'):
                return {'error': 'Chỉ viết lại được bài chưa lên site.'}
            if n.get('sua', 0) >= seo.SUA_TOI_DA:
                return {'error': 'Bài này đã viết lại %d lần. Sửa thẳng trong trang quản trị website khi chép sang.' % seo.SUA_TOI_DA}
            them = them.strip()
            if len(them) < 4:
                return {'error': 'Ghi điều cần sửa sau dấu hai chấm.'}
            cu = dict(n)
        return self.viet(tt, sua=(cu, them))

    def _nguon(self, goc, trang):
        """Chữ và ảnh lấy từ website cho lời dặn: trang chủ, giới thiệu, liên hệ và các trang dịch vụ (không lấy blog, chuyên mục, tuyển dụng)."""
        chon = [p for p in trang if p == '/' or not re.match(r'/(?:blogs?|categories|careers|chinh-sach)', p)][:8] or ['/']
        chu, anh = [], []
        for p in chon:
            t = self.lay(goc + ('' if p == '/' else p))
            if t:
                chu.append('--- Trang %s ---\n%s' % (p, seo.chu_trang(t)[:5000]))
                anh += seo.anh_trong(t)
        return '\n\n'.join(chu), list(dict.fromkeys(anh))

    def viet(self, tt, sua=None):
        """Một lượt Claude: viết một bài nháp mới, hay viết lại bài `sua` = (bài cũ, yêu cầu). Bài mới ghi lần thử trước khi gọi, nên lượt hỏng không lặp."""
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
        cum = next((c for c in seo.bo_tu_khoa() if c['ma'] == cu.get('cum_ma')), None) if cu else seo.chon_cum(seo.bo_tu_khoa(), nhap)
        if not cum:
            return {'error': 'Không còn cụm từ khoá nào cho bài này.'}
        chu, loi = self.nghi_ai(seo.loi_dan(cum, su_that, trang, anh, sua=(cu, yeu_cau) if cu else None))
        if loi:
            return {'error': loi}
        slug_cu = [p[len('/blogs/'):] for p in trang if p.startswith('/blogs/')] + [n.get('slug') for n in nhap if not cu or n['ma'] != cu['ma']]
        bai, ly = seo.doc_bai(chu, trang, anh, slug_cu)
        if not bai:
            return {'error': ('Bản viết lại chưa dùng được: %s' % ly) if cu else ('Bài Claude viết chưa dùng được: %s Lần sau máy chủ viết lại cụm này.' % ly)}
        with self._khoa:
            so = self._doc()
            if cu:
                n = next((x for x in so['nhap'] if x['ma'] == cu['ma']), None)
                if not n or n.get('tt') not in ('nhap', 'duyet'):
                    return {'error': 'Bài đó vừa đổi trạng thái, bản viết lại không được ghi.'}
                n.update(bai, sua=n.get('sua', 0) + 1, tt='nhap', luc_sua=time.time())
            else:
                so['nhap'].append(dict(bai, ma='b%d' % int(now * 1000), cum_ma=cum['ma'], cum=cum['cum'], luc=now, tt='nhap', sua=0, tu_dong=True))
            self._ghi(so)
        return {'msg': '%s bài nháp "%s" cho cụm "%s".' % ('Đã viết lại' if cu else 'Đã viết', bai['tieu_de'], cum['cum']), 'hoi_ngay': True}

    def xem(self, tt):
        """Dữ liệu cho màn Website & SEO: bài nháp (kèm schema Article), bộ từ khoá theo dịch vụ, Search Console, việc ngoài site."""
        goc, ten = tt.get('goc') or '', self.ten_cong_ty()
        nhap = [dict(n, tt_chu=TT_CHU.get(n.get('tt'), ''), schema=json.dumps(seo.schema_bai(n, goc, ten), ensure_ascii=False, indent=2))
                for n in tt.get('nhap') or []]
        dem = {}
        for n in tt.get('nhap') or []:
            dem[n.get('cum_ma')] = dem.get(n.get('cum_ma'), 0) + 1
        bo = seo.bo_tu_khoa()
        nhom = [{'dich_vu': cum, 'cum': [dict(c, bai=dem.get(c['ma'], 0)) for c in bo if c['dich_vu'] == cum]} for _, cum in seo.DICH_VU]
        return {'goc': goc, 'quan_tri': self.quan_tri(), 'trang': len(tt.get('trang') or []),
                'bai_site': sum(1 for x in tt.get('trang') or [] if x.startswith('/blogs/')), 'loi_site': tt.get('loi_site', ''),
                'nhap': nhap, 'tu_khoa': nhom, 'ke': (seo.chon_cum(bo, tt.get('nhap')) or {}).get('cum', ''),
                'gsc': {'noi': False, 'buoc': list(seo.GSC_BUOC)}, 'ngoai_site': [{'ma': m, 'ten': t, 'chu': c} for m, t, c in seo.NGOAI_SITE],
                'lich': 'Thứ Hai và thứ Năm, từ %dh, mỗi lần một bài (tối đa %d bài một tuần).' % (seo.GIO_VIET, seo.BAI_TUAN)}
