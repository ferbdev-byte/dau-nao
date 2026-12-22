# -*- coding: utf-8 -*-
"""Giữ hạng Google Maps (B146), chạy trong phòng Website & SEO như Sức khoẻ Facebook. Mỗi ngày 07:00:
1. Hạng Maps của các cụm từ khoá (seo_map.CUM: từ khoá chính, rồi từ khoá phụ), đọc bằng một Chrome ẩn hồ sơ riêng, không đăng nhập (nhìn như khách lạ ở Rạch Giá).
   Sổ Nhat-ky/seo-map.json giữ 60 lượt. Cụm nào tụt hạng hay rơi khỏi 20 kết quả đầu: báo chủ qua kênh thông báo (B118) và mục Cần để ý.
2. Đối chiếu tên, địa chỉ, số điện thoại, giờ giữa Maps, website và page Facebook. Lệch thì báo chủ một lần cho mỗi bộ lệch; không tự sửa gì.
3. Mỗi tuần (thứ Hai) soạn sẵn một bài cập nhật hồ sơ Google từ bài blog mới nhất chưa dùng, kèm ảnh có sẵn trên site (og:image), không nêu giá.
Câu trả lời đánh giá: lệnh sm_tl nhận chữ đánh giá chủ dán vào, soạn câu trả lời khác các câu đã dùng.

Maps chỉ cho khách chưa đăng nhập xem bản rút gọn (không có đánh giá), và đăng bài, trả lời đánh giá cần tài khoản quản lý hồ sơ:
máy chủ soạn sẵn chữ, chủ dán vào hồ sơ. Không đổi tên doanh nghiệp, không đánh giá giả, không báo cáo đối thủ."""
import json
import threading
import time

from .. import ghi_an_toan as gat
from .. import seo_map as sm
from .. import seo
from . import CAO, VUA, THAP

GIO = 7
GIU = 60
TUAN = 7 * 86400
JS_DS = r'''JSON.stringify([...document.querySelectorAll('[role=feed] a[href*="/maps/place/"]')].map(a=>a.getAttribute('aria-label')||'').slice(0,%d))'''
JS_HS = r'''(function(){const q=s=>document.querySelector(s);const p=q('[data-item-id^="phone:tel:"]');return JSON.stringify({ten:(q('h1')||{}).textContent||'',
 dia_chi:((q('[data-item-id=address]')||{}).ariaLabel||'').replace(/^Địa chỉ:\s*/,'').trim(), sdt:p?p.getAttribute('data-item-id').replace('phone:tel:',''):'',
 gio:[...document.querySelectorAll('[aria-label]')].map(e=>e.getAttribute('aria-label')).filter(s=>/Mở cửa|Đóng cửa/i.test(s)).slice(0,10),
 sao:(q('div.F7nice')||{}).innerText||''})})()'''


class MapsChrome:
    """Bộ chuyển đọc Google Maps qua một Chrome ẩn (thienkhu.chrome_nhom.Chrome, headless). Chỉ đọc trang công khai, không bấm gì."""

    def __init__(self, chrome):
        self.chrome = chrome            # () -> chrome_nhom.Chrome
        self.c = None

    def __enter__(self):
        self.c = self.chrome()
        self.c.mo('about:blank')
        return self

    def __exit__(self, *a):
        try:
            self.c.gui('Browser.close', het_gio=10)      # Chrome headless không cần giữ phiên: đóng hẳn
        except Exception:
            pass
        self.c.dong()

    def _den(self, url):
        self.c.den(url)
        time.sleep(3)                   # danh sách kết quả nạp sau khi trang tải xong

    def tim(self, cum):
        self._den(sm.url_tim(cum))
        if '/maps/place/' in (self.c.js('location.href') or ''):       # Maps nhảy thẳng vào một nơi: kết quả duy nhất
            return [self.c.js("(document.querySelector('h1')||{}).textContent") or '']
        return self.c.jj(JS_DS % sm.TOI_DA) or []

    def ho_so(self, ten):
        self._den(sm.url_tim(ten))
        if '/maps/place/' not in (self.c.js('location.href') or ''):
            href = self.c.js(r'''(function(){const t=%s;const a=[...document.querySelectorAll('[role=feed] a[href*="/maps/place/"]')]
              .find(a=>(a.getAttribute('aria-label')||'').toLowerCase().includes(t));return a?a.href:''})()''' % json.dumps(ten.split()[-1].lower()))
            if not href:
                return {}
            self._den(href)
        return dict(self.c.jj(JS_HS) or {}, ftid=sm.ftid(self.c.js('location.href')))


def moc(now, gio):
    t = time.localtime(now)
    return time.mktime((t.tm_year, t.tm_mon, t.tm_mday, gio, 0, 0, 0, 0, -1))


class SeoMap:
    def __init__(self, tep, maps, ten, web=lambda: [], fb=lambda: {}, blog=lambda: [], goc=lambda: '', lay=lambda url: None,
                 nghi=lambda loi: ('', 'Chưa nối Claude.'), bao=lambda chu: False, gio=GIO, ten_cho=lambda: '', link=lambda: ''):
        self.tep, self.maps, self.ten, self.web, self.fb, self.blog, self.goc, self.lay, self.nghi, self.bao, self.gio = \
            tep, maps, ten, web, fb, blog, goc, lay, nghi, bao, gio
        self.ten_cho = ten_cho      # tên chủ đã gửi Google duyệt (maps_ten_cho trong cau-hinh.json); '' là không chờ
        self.link = link            # link Yêu cầu đánh giá chủ chép từ hồ sơ (maps_link_danh_gia); '' thì máy chủ tự dựng từ mã nơi trên Maps
        self._chay, self._khoa = threading.Lock(), threading.Lock()

    # ---------- sổ ----------
    def _doc(self):
        so = gat.doc_json(self.tep, mac_dinh={})[0]
        so = so if isinstance(so, dict) else {}
        so['luot'] = [x for x in so.get('luot') or [] if isinstance(x, dict)][:GIU]
        so['bai'] = [x for x in so.get('bai') or [] if isinstance(x, dict)][:20]
        so['tl'] = [x for x in so.get('tl') or [] if isinstance(x, str)][-30:]
        return so

    def _ghi(self, so):
        gat.ghi_json(self.tep, so, ma_hoa='utf-8', ensure_ascii=False)

    # ---------- khuôn (phòng Website gọi) ----------
    def dau(self):
        return {'luc': 0, 'hang': {}, 'tut': [], 'nap': [], 'dang': False}

    def kiem(self, truoc, now):
        with self._khoa:
            so = self._doc()
        l = (so['luot'] or [{}])[0]
        t = so.get('ten') or {}
        return {'luc': l.get('luc', 0), 'hang': l.get('hang') or {}, 'tut': l.get('tut') or [], 'nap': l.get('nap') or [], 'loi': l.get('loi', ''),
                'ten': {k: t.get(k) for k in ('cho', 'hien', 'kq', 'tu', 'luc')} if t.get('cho') == self.ten_cho() and t.get('cho') else {},
                'dang': self._chay.locked()}

    def hen(self, tt, now):
        tt = tt or {}
        if tt.get('dang'):
            return []
        luc, t = tt.get('luc') or 0, tt.get('ten') or {}
        if not luc or now >= moc(now, self.gio) > luc:
            return ['sm_chay']
        cho = self.ten_cho() and t.get('kq') not in ('len', 'qua_han')       # tên đang chờ duyệt: xem lại mỗi giờ để báo ngay khi có kết quả
        return ['sm_ten'] if cho and now - (t.get('luc') or 0) >= 3600 else []

    def danh_gia(self):
        """Cho Bàn Việc (khoá danh_gia của ban-nay.json): link viết đánh giá và lời nhắn mẫu. {} khi chưa có link."""
        with self._khoa:
            so = self._doc()
        m = next((l.get('maps') for l in so['luot'] if (l.get('maps') or {}).get('ftid')), {}) or {}
        ten = m.get('ten') or self.ten()
        link = self.link() or sm.link_danh_gia(ten, m.get('ftid'))
        return {'link': link, 'loi': sm.loi_nhan(ten, link)} if link else {}

    def _xet_ten(self, so, hien, now):
        """Ghi kết quả chờ tên mới vào sổ (trong khoá); báo anh Cường một lần khi tên lên hay quá 24 giờ chưa lên. Trả (chữ cần báo hay '', kết quả cũ)."""
        cho = self.ten_cho()
        t = so.get('ten') if (so.get('ten') or {}).get('cho') == cho else {}
        if not cho:
            so.pop('ten', None)
            return '', None
        t = dict(t or {'cho': cho, 'tu': int(now)}, hien=hien or (t or {}).get('hien', ''), luc=int(now))
        kq = sm.xet_ten(cho, hien, t['tu'], now) if hien else t.get('kq') or 'cho'
        bao, cu = '', t.get('kq')
        if kq != t.get('kq') and kq == 'len':
            bao = 'Tên mới đã lên Google Maps: %s.' % cho
        elif kq != t.get('kq') and kq == 'qua_han':
            bao = ('Tên mới gửi Google duyệt đã quá 24 giờ mà chưa lên Maps (có thể bị từ chối). Maps vẫn hiện: %s. Tên chờ: %s. '
                   'Mở hồ sơ doanh nghiệp xem thông báo của Google.' % (hien, cho))
        t['kq'] = kq
        so['ten'] = t
        return bao, cu

    def _ten_bao(self, so, hien, now):
        bao, cu = self._xet_ten(so, hien, now)
        if bao and not self.bao(bao):
            so['ten']['kq'] = cu        # báo chưa tới anh Cường: lượt sau (một giờ) báo lại

    def kiem_ten(self, now):
        """Lượt nhỏ mỗi giờ khi có tên chờ duyệt: chỉ đọc tên trên hồ sơ Maps."""
        try:
            with self.maps() as m:
                hien = (m.ho_so(self.ten()) or {}).get('ten', '')
        except Exception:
            hien = ''               # Chrome lỗi: vẫn ghi giờ xem để không mở lại liên tục; quá hạn vẫn tính theo giờ gửi
        with self._khoa:
            so = self._doc()
            self._ten_bao(so, hien, now)
            self._ghi(so)

    @staticmethod
    def _tut_chu(x):
        return '%s%s từ hạng %d xuống %s' % (x[0], ' (từ khoá phụ)' if x[0] in sm.PHU else '', x[1], ('hạng %d' % x[2]) if x[2] else 'ngoài top %d' % sm.TOI_DA)

    def su_kien(self, truoc, tt, now):
        if not truoc or not tt or not tt.get('luc') or tt.get('luc') == truoc.get('luc'):
            return []
        h = tt.get('hang') or {}
        hc = lambda ds: ', '.join('%s %s' % (c, ('hạng %d' % h[c]) if h.get(c) else 'ngoài top %d' % sm.TOI_DA) for c in ds if c in h)      # noqa: E731
        ra = [x for x in ('Hạng Google Maps, từ khoá chính: ' + hc(sm.CHINH) + '.' if hc(sm.CHINH) else '',
                          'Hạng Google Maps, từ khoá phụ (chỉ theo dõi): ' + hc(sm.PHU) + '.' if hc(sm.PHU) else '') if x] if h else []
        # ('khan', chữ): máy chủ ghi nhật ký và đẩy ngay qua kênh thông báo tới anh Cường (may_chu/phong.phong_luot)
        return ra + ([('khan', 'Google Maps tụt hạng: ' + '; '.join(self._tut_chu(x) for x in tt['tut']) + '.')] if tt.get('tut') else [])

    def can_de_y(self, tt, now):
        tt, ra = tt or {}, []
        if tt.get('tut'):
            ra.append({'muc': VUA, 'ma': 'maps-tut', 'text': 'Google Maps tụt hạng: ' + '; '.join(self._tut_chu(x) for x in tt['tut']),
                       'goi_y': 'Trả lời đánh giá mới, đăng bài cập nhật tuần này (lệnh "Soạn bài hồ sơ Google"), giữ tên, địa chỉ, số điện thoại giống nhau mọi nơi.'})
        if tt.get('nap'):
            ra.append({'muc': VUA, 'ma': 'maps-nap', 'text': 'Thông tin công ty lệch giữa Maps, website, Facebook: ' + ' '.join(tt['nap']),
                       'goi_y': 'Anh Cường chọn thông tin đúng rồi sửa bên sai. Máy chủ không tự đổi tên hay giờ trên Maps.'})
        t = tt.get('ten') or {}
        if t.get('kq') == 'qua_han':
            ra.append({'muc': CAO, 'ma': 'maps-ten', 'text': 'Tên mới gửi Google duyệt quá 24 giờ chưa lên Maps: ' + str(t.get('cho') or ''),
                       'goi_y': 'Mở hồ sơ doanh nghiệp trên Google xem thông báo duyệt tên. Maps vẫn hiện: ' + str(t.get('hien') or '')})
        if tt.get('loi'):
            ra.append({'muc': THAP, 'ma': 'maps-loi', 'text': 'Chưa đọc được Google Maps: ' + tt['loi'], 'goi_y': 'Bấm "Kiểm hạng Google Maps ngay" để thử lại.'})
        return ra

    def bao_cao(self, tt):
        h = (tt or {}).get('hang') or {}
        t1 = lambda ds: '%d/%d' % (sum(1 for c in ds if h.get(c) == 1), len(ds))      # noqa: E731
        return ('Google Maps: top 1 ở %s từ khoá chính, %s từ khoá phụ.' % (t1(sm.CHINH), t1(sm.PHU))) if h else ''

    def lenh(self, tt):
        return [('sm_chay', 'Kiểm hạng Google Maps ngay'), ('sm_xem', 'Xem hạng Google Maps'), ('sm_bai', 'Soạn bài hồ sơ Google'),
                ('sm_tl', 'Soạn câu trả lời đánh giá Google', 'Dán đánh giá: số sao, dấu hai chấm, rồi chữ của khách (ví dụ: 5: Thu mua nhanh, cân đúng).')]

    def lam(self, lenh, tt, gia_tri=''):
        if lenh == 'sm_xem':
            return {'msg': 'Đã lấy hạng Google Maps.', 'maps': self.xem()}
        if lenh == 'sm_tl':
            return self.tra_loi(gia_tri)
        if lenh not in ('sm_chay', 'sm_bai', 'sm_ten'):
            return {'error': 'Lệnh lạ.'}
        if not self._chay.acquire(blocking=False):
            return {'error': 'Đang làm việc Google Maps, chờ lượt đó xong.'}

        def chay():
            try:
                {'sm_chay': self.chay, 'sm_ten': self.kiem_ten}.get(lenh, lambda n: self.soan_bai(n, ep=True))(time.time())
            finally:
                self._chay.release()
        threading.Thread(target=chay, name='seo-map', daemon=True).start()
        return {'msg': 'Đang kiểm Google Maps, chừng năm phút.' if lenh == 'sm_chay' else 'Đang soạn bài hồ sơ Google, chừng một phút.', 'hoi_ngay': True}

    def xem(self):
        with self._khoa:
            so = self._doc()
        return {'cum': list(sm.CUM), 'phu': list(sm.PHU), 'luot': so['luot'][:14], 'bai': so['bai'][:4], 'dich_vu': [c[0].upper() + c[1:] for _, c in seo.DICH_VU]}

    # ---------- một lượt ----------
    def chay(self, now):
        hang, dau, hs, loi = {}, {}, {}, ''
        try:
            with self.maps() as m:
                for c in sm.CUM:
                    ds = m.tim(c)
                    hang[c], dau[c] = sm.hang(ds, self.ten()), (ds[0] if ds else '')[:80]
                hs = m.ho_so(self.ten()) or {}
        except Exception as e:          # Chrome không mở, Google đổi trang: ghi lượt có lỗi để lịch không chạy lại liên tục, mai thử lại
            loi = str(e)[:200] or 'lỗi lạ'
        maps = dict(hs, gio=sm.gio_maps(hs.get('gio'))) if hs else {}
        fb = self.fb() or {}
        lech = sm.nap(maps, self.web(), {'page': fb.get('page'), 'sdt': fb.get('sdt')})
        with self._khoa:
            so = self._doc()
            cu = next((l.get('hang') for l in so['luot'] if l.get('hang')), {})
            moi = {'luc': int(now), 'hang': hang, 'dau': dau, 'nap': lech, 'maps': {k: maps.get(k) for k in ('ten', 'dia_chi', 'sdt', 'gio', 'sao', 'ftid')} if maps else {},
                   'tut': sm.tut(cu, hang) if hang else []}
            if loi:
                moi['loi'] = loi
            so['luot'] = ([moi] + so['luot'])[:GIU]
            khoa = '|'.join(lech)
            if lech and khoa != so.get('nap_bao') and self.bao('Thông tin công ty lệch giữa Maps, website, Facebook: ' + ' '.join(lech)):
                so['nap_bao'] = khoa        # cùng bộ lệch không báo lại; báo chưa tới thì lượt sau báo lại
            elif not lech and maps:
                so.pop('nap_bao', None)
            if maps:
                self._ten_bao(so, maps.get('ten', ''), now)
            self._ghi(so)
        if time.localtime(now).tm_wday == 0:
            self.soan_bai(now)
        return moi

    def soan_bai(self, now, ep=False):
        """Bài cập nhật hồ sơ Google của tuần: một lần mỗi tuần (ep: chủ bấm thì soạn ngay). Trả bài hay None."""
        with self._khoa:
            so = self._doc()
        if not ep and so['bai'] and now - so['bai'][0].get('luc', 0) < TUAN - 3600:
            return None
        url = sm.chon_bai(self.blog(), [b.get('url') for b in so['bai'] if b.get('chu')])
        if not url:
            return None
        trang, goc = self.lay(url) or '', self.goc()
        m = sm.meta(trang)
        khung = set(sm.anh_trang(self.lay(goc.rstrip('/') + '/') or '', goc))     # ảnh có trên trang chủ (chân trang, đối tác): không phải ảnh của bài
        rieng = [x for x in sm.anh_trang(trang, goc) if x not in khung]
        chung = [] if rieng else [x for x in sm.anh_trang(self.lay(goc.rstrip('/') + '/blog') or '', goc) if x not in khung]
        anh = sm.chon_anh(rieng, chung, [b.get('anh') for b in so['bai']])
        sdt = next((x.get('chu') for x in self.web() or [] if isinstance(x, dict) and x.get('ma') == 'sdt'), '')
        chu, loi = self.nghi(sm.loi_bai(m, url, self.ten(), sdt)) if m['title'] else ('', 'Bài web không có tiêu đề.')
        loi = loi or sm.kiem_bai(chu)
        bai = {'luc': int(now), 'url': url, 'anh': anh, 'chu': '' if loi else chu.strip(), 'loi': loi or ''}
        with self._khoa:
            so = self._doc()
            so['bai'] = ([bai] + so['bai'])[:20]
            self._ghi(so)
        if not loi:
            self.bao('Bài hồ sơ Google tuần này đã soạn sẵn. Mở hồ sơ doanh nghiệp trên Google, bấm Thêm nội dung cập nhật, dán chữ dưới đây'
                     + (', thêm ảnh %s' % anh if anh else '') + ', nút Tìm hiểu thêm trỏ về %s.\n\n%s' % (url, bai['chu']))
        return bai

    def tra_loi(self, gia_tri):
        sao, _, chu = str(gia_tri or '').partition(':')
        sao = sao.strip()
        if not sao.isdigit() or not 1 <= int(sao) <= 5:
            return {'error': 'Gõ số sao (1 đến 5), dấu hai chấm, rồi chữ của khách.'}
        with self._khoa:
            cu = self._doc()['tl']
        dv = [c for _, c in seo.DICH_VU]
        tl, loi = '', ''
        for _ in range(2):              # lặp ý câu cũ thì soạn lại một lần
            tl, loi = self.nghi(sm.loi_tra_loi(sao, chu.strip()[:1500], dv, cu))
            loi = loi or sm.kiem_tl(tl, cu)
            if not loi:
                break
        if loi:
            return {'error': 'Chưa soạn được câu trả lời: ' + loi}
        with self._khoa:
            so = self._doc()
            so['tl'] = (so['tl'] + [tl.strip()])[-30:]
            self._ghi(so)
        return {'msg': 'Câu trả lời đã soạn. Chép rồi dán vào ô Trả lời của đánh giá đó trên Google: ' + tl.strip(), 'chu': tl.strip()}
