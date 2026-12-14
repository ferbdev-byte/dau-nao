# -*- coding: utf-8 -*-
"""Khách y tế (B100), một phần của phòng Website & SEO (cạnh Truyền thông Facebook, Duyệt nhóm): danh sách cơ sở y tế trong tỉnh để chào hợp đồng
thu gom chất thải y tế. Quy tắc thuần ở thienkhu/khach_y_te.py.

- Mỗi giờ hỏi cổng của hệ thống quản trị (GET /leads, khoá ghi riêng của cổng bài blog) các yêu cầu form Nhận báo giá mới: vào danh sách với trạng thái
  Mới, khách tự liên hệ, kèm một mục Cần để ý trong app. Lần đầu chỉ lấy 14 ngày gần nhất.
- Nút Tìm thêm cơ sở: một lần hỏi dữ liệu bản đồ mở OpenStreetMap, thêm tối đa 50 cơ sở mới, mỗi ngày một đợt. Không lách chặn: lỗi thì báo, chờ đợt sau.
- Không gửi tin cho ai: lệnh ky_mau chỉ soạn mẫu tin để người trong công ty tự gửi.
- Lịch nạp theo tuần (B102): mỗi tuần một khu trong tỉnh (khach_y_te.LICH_KHU), 30 tới 50 cơ sở do chính cơ sở đăng, nạp qua nap() (công cụ
  cong-cu/nap-khach-y-te.py). Tuần nào khu đến lượt chưa nạp thì có một mục Cần để ý nhắc.
- Trạng thái kiem chỉ có số đếm: tên, địa chỉ, số điện thoại chỉ đi qua lệnh ky_xem.
Sổ: Nhat-ky\\khach-y-te.json."""
import json
import re
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

from .. import ghi_an_toan as gat
from .. import khach_y_te as ky
from . import THAP, VUA

KEO_NHIP = 3600
DAU_LAY = 14 * 86400
MA = re.compile(r'(?:osm-[nwr]-\d{1,15}|web-[0-9a-f\-]{36}|tay-\d{10,16})')
LUU_Y_OSM = ('Danh sách tìm tự động lấy từ dữ liệu bản đồ mở OpenStreetMap: thông tin do người dùng bản đồ góp, không phải do cơ sở tự đăng. '
             'Trước khi gọi, mở Google Maps hay trang của cơ sở để xem lại tên và số điện thoại.')


def hoi_osm(het_gio=120):
    """Một lần hỏi Overpass (OpenStreetMap). Trả JSON hay None. Tác nhân chung, không kèm thông tin công ty."""
    du = urllib.parse.urlencode({'data': ky.HOI_OSM}).encode()
    rq = urllib.request.Request(ky.OVERPASS, data=du, headers={'User-Agent': 'may-chu-noi-bo/1.0', 'Content-Type': 'application/x-www-form-urlencoded'})
    try:
        with urllib.request.urlopen(rq, timeout=het_gio) as r:
            return json.loads(r.read(8000000).decode('utf-8'))
    except Exception:
        return None


def _iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z')


class KhachYTe:
    def __init__(self, tep, leads=None, osm=hoi_osm):
        self.tep = tep
        self.leads = leads      # hàm (since ISO) -> (mã HTTP, JSON); mã 0 khi chưa có khoá. None: chưa cấu hình hệ thống quản trị
        self.osm = osm
        self._khoa = threading.Lock()
        self.dang = False

    # ---------- sổ ----------
    def _doc(self):
        so = gat.doc_json(self.tep, mac_dinh={})[0]
        so = so if isinstance(so, dict) else {}
        so['ds'] = [c for c in so.get('ds') or [] if isinstance(c, dict) and MA.fullmatch(str(c.get('ma', ''))) and c.get('tt') in ky.TT]
        nap = so.get('nap') if isinstance(so.get('nap'), dict) else {}
        so['nap'] = {k: v for k, v in nap.items() if k in ky.LICH_KHU + (ky.KHU_DAU,) and isinstance(v, (int, float))}
        return so

    def _sua(self, ham, ghi=True):
        with self._khoa:
            so = self._doc()
            r = ham(so)
            if ghi:
                so['ds'] = so['ds'][-ky.GIU:]
                gat.ghi_json(self.tep, so, bak=True, ma_hoa='utf-8', xuong_dong='\n', ensure_ascii=False)
            return r

    # ---------- khuôn phòng (phòng Website gọi) ----------
    def dau(self):
        return {'co': True, 'dem': {k: 0 for k in ky.TT}, 'tong': 0}

    def kiem(self, truoc, now):
        so = self._sua(lambda so: so, ghi=False)
        return {'co': True, 'dem': ky.dem(so['ds']), 'tong': len(so['ds']), 'keo_luc': so.get('keo_luc') or 0, 'tim_luc': so.get('tim_luc') or 0,
                'loi': str(so.get('loi') or '')[:200], 'noi': self.leads is not None, 'dang': self.dang,
                'khu': ky.khu_tuan(now), 'nap_tuan': so['nap'].get(ky.khu_tuan(now), 0) >= ky.lich(now, 1)[0]['tu']}

    def su_kien(self, truoc, tt, now):
        a, b = ((truoc or {}).get('dem') or {}).get('moi'), ((tt or {}).get('dem') or {}).get('moi', 0)
        if a is None or b <= a:
            return []
        return ['Khách y tế: có %d khách mới tự liên hệ qua form Nhận báo giá trên website. Mở màn Khách y tế để gọi lại.' % (b - a)]

    def the(self, tt, now):
        d = (tt or {}).get('dem') or {}
        moi = d.get('moi', 0)
        ct = 'Khách y tế: %d cơ sở, %d khách mới, %d đã báo giá, %d đã ký.' % ((tt or {}).get('tong', 0), moi, d.get('bao-gia', 0), d.get('ky', 0))
        return {'st': 'wait' if moi else 'ready', 'pill': 'Khách mới' if moi else '', 'text': '%d khách mới tự liên hệ' % moi, 'detail': ct}

    def can_de_y(self, tt, now):
        moi = ((tt or {}).get('dem') or {}).get('moi', 0)
        ra = [{'muc': VUA, 'ma': 'khach-y-te-moi', 'text': '%d khách mới tự liên hệ qua website' % moi,
               'goi_y': 'Mở màn Khách y tế, gọi lại cho khách rồi đổi trạng thái sang Đã liên hệ.'}] if moi else []
        if (tt or {}).get('loi'):
            ra.append({'muc': THAP, 'ma': 'khach-y-te-loi', 'text': 'Khách y tế: ' + tt['loi'], 'goi_y': 'Mở màn Khách y tế xem lại. Máy chủ tự thử lại sau.'})
        if tt and tt.get('khu') not in (None, ky.KHU_DAU) and tt.get('nap_tuan') is False:      # đợt đầu nạp tay, nhắc từ tuần đầu của lịch
            ra.append({'muc': THAP, 'ma': 'khach-y-te-nap-tuan', 'text': 'Tuần này đến lượt nạp thêm cơ sở y tế ở ' + tt['khu'],
                       'goi_y': 'Tìm 30 tới 50 cơ sở ở khu này trên Google Maps, website hay trang Facebook của chính cơ sở, rồi thêm vào màn Khách y tế.'})
        return ra

    def bao_cao(self, tt):
        d = (tt or {}).get('dem') or {}
        if not (tt or {}).get('tong'):
            return ''
        return 'Khách y tế: %d cơ sở, %d khách mới tự liên hệ, %d đã ký.' % (tt['tong'], d.get('moi', 0), d.get('ky', 0))

    def hen(self, tt, now):
        return ['ky_keo'] if self.leads is not None and now - ((tt or {}).get('keo_luc') or 0) >= KEO_NHIP else []

    def lenh(self, tt):
        return [('ky_xem', 'Xem khách y tế'), ('ky_keo', 'Lấy khách mới từ website ngay'), ('ky_tim', 'Tìm thêm cơ sở y tế (tối đa %d)' % ky.DOT),
                ('ky_them', 'Thêm một cơ sở y tế', 'Tên | Loại | Địa chỉ | SĐT | Đường dẫn nguồn'),
                ('ky_tt', 'Đổi trạng thái khách y tế', 'Mã:trạng thái'), ('ky_mau', 'Soạn mẫu tin cho một cơ sở', 'Mã cơ sở')]

    # ---------- lệnh ----------
    def lam(self, lenh, tt, gia_tri='', lien_he=None):
        gt = str(gia_tri or '').strip()
        lh = lien_he or {}
        if lenh == 'ky_xem':
            return {'msg': 'Đã lấy danh sách khách y tế.', 'ky': self.xem()}
        if lenh == 'ky_keo':
            return self.keo(time.time())
        if lenh == 'ky_tim':
            return self.tim()
        if lenh == 'ky_them':
            now = time.time()
            c, ly = ky.tu_tay(gt, now)
            if not c:
                return {'error': ly}
            n = self._sua(lambda so: ky.them_dot(so['ds'], [c], now))
            return {'msg': 'Đã thêm "%s".' % c['ten'][:60] if n else 'Cơ sở này đã có trong danh sách.', 'hoi_ngay': True}
        ma, _, gt2 = gt.partition(':')
        ma = ma.strip()
        if not MA.fullmatch(ma):
            return {'error': 'Mã cơ sở không đúng. Xem mã trên màn Khách y tế.'}
        if lenh == 'ky_tt':
            if gt2 not in ky.TT or gt2 == 'moi':
                return {'error': 'Trạng thái là một trong: ' + ', '.join(k for k in ky.TT if k != 'moi') + '.'}

            def doi(so):
                c = next((x for x in so['ds'] if x['ma'] == ma), None)
                if c:
                    c['tt'], c['luc_tt'] = gt2, time.time()
                return c
            c = self._sua(doi)
            return {'msg': 'Đã ghi "%s": %s.' % (c['ten'][:60], ky.TT[gt2].lower()), 'hoi_ngay': True} if c else {'error': 'Không thấy cơ sở đó.'}
        if lenh == 'ky_mau':
            c = self._sua(lambda so: next((x for x in so['ds'] if x['ma'] == ma), None), ghi=False)
            if not c:
                return {'error': 'Không thấy cơ sở đó.'}
            return {'msg': 'Đã soạn mẫu tin. Chép rồi tự gửi qua Zalo hay thư; máy chủ không gửi gì.',
                    'mau': ky.mau_tin(c, lh.get('cong_ty', ''), lh.get('sdt', ''), lh.get('trang', ''))}
        return {'error': 'Phần Khách y tế không nhận lệnh đó.'}

    def nap(self, chu, khu, now):
        """Một đợt nạp theo lịch tuần: các dòng "Tên | Loại | Địa chỉ | SĐT | Đường dẫn nguồn", lọc trùng, tối đa DOT cơ sở, trạng thái Chưa liên hệ.
        Trả (số đã thêm, [(số dòng, lý do)] các dòng không nhận)."""
        if khu not in ky.LICH_KHU + (ky.KHU_DAU,):
            return 0, [(0, 'Khu không có trong lịch nạp.')]
        ds, loi = ky.tu_nap(chu, now)

        def ghi(so):
            so['nap'][khu] = now
            return ky.them_dot(so['ds'], [dict(c, khu=khu) for c in ds], now)
        return self._sua(ghi), loi

    def keo(self, now):
        """Lấy yêu cầu form Nhận báo giá mới từ cổng của hệ thống quản trị."""
        if self.leads is None:
            return {'error': 'Chưa cấu hình hệ thống quản trị website.'}
        moc = self._sua(lambda so: so.get('moc') or _iso(now - DAU_LAY), ghi=False)
        code, j = self.leads(moc)

        def ghi(so):
            so['keo_luc'] = now
            if code == 0:
                so['loi'] = ''
                return {'msg': 'Chưa có khoá cổng ghi của website, chưa lấy được khách.'}
            if code == 404:
                so['loi'] = 'cổng lấy khách của hệ thống quản trị chưa mở (chờ bản cập nhật của hệ thống đó, hay khoá cổng ghi trên Render).'
                return {'error': 'Cổng lấy khách của hệ thống quản trị chưa mở.'}
            if code != 200 or not isinstance((j or {}).get('leads'), list):
                so['loi'] = 'chưa lấy được khách mới từ website (mã %s).' % code
                return {'error': 'Chưa lấy được khách mới từ website. Máy chủ thử lại sau một giờ.'}
            so['loi'] = ''
            moi = [c for c in (ky.tu_khach(x) for x in j['leads'][:100]) if c]
            n = ky.them_dot(so['ds'], moi, now, toi_da=100)
            moc_moi = max((str(x.get('createdAt') or '') for x in j['leads'] if isinstance(x, dict)), default='')
            if re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,3})?Z', moc_moi) and moc_moi > moc:
                so['moc'] = moc_moi
            return {'msg': 'Có %d khách mới tự liên hệ.' % n if n else 'Chưa có khách mới.', 'hoi_ngay': True}
        return self._sua(ghi)

    def tim(self):
        """Một đợt tìm cơ sở trên bản đồ mở, chạy nền. Mỗi ngày một đợt."""
        now = time.time()
        truoc = self._sua(lambda so: so.get('tim_luc') or 0, ghi=False)
        if self.dang:
            return {'error': 'Đợt tìm trước đang chạy.'}
        if now - truoc < ky.CACH_DOT:
            return {'error': 'Mỗi ngày chỉ tìm một đợt cho chậm. Đợt kế mở sau %d giờ nữa.' % max(1, int((ky.CACH_DOT - (now - truoc)) / 3600 + 0.99))}
        self.dang = True
        threading.Thread(target=self._tim_nen, daemon=True).start()
        return {'msg': 'Đang tìm cơ sở y tế trên bản đồ mở. Xong thì danh sách tự có thêm, tối đa %d cơ sở.' % ky.DOT, 'hoi_ngay': True}

    def _tim_nen(self):
        try:
            j = self.osm()
            now = time.time()

            def ghi(so):
                so['tim_luc'] = now
                if j is None:
                    so['tim_kq'] = 'Đợt tìm lúc này không lấy được dữ liệu bản đồ. Thử lại ngày mai.'
                    return
                n = ky.them_dot(so['ds'], ky.tu_osm(j), now)
                so['tim_kq'] = 'Đợt tìm thêm %d cơ sở mới.' % n
            self._sua(ghi)
        finally:
            self.dang = False

    def xem(self):
        so = self._sua(lambda so: so, ghi=False)
        thu_tu = list(ky.TT)
        ds = sorted(so['ds'], key=lambda c: (thu_tu.index(c['tt']), -(c.get('luc_tt') or 0)))
        return {'ds': ds, 'dem': ky.dem(so['ds']), 'tt': ky.TT, 'loai': list(ky.LOAI), 'tim_luc': so.get('tim_luc') or 0, 'tim_kq': so.get('tim_kq') or '',
                'keo_luc': so.get('keo_luc') or 0, 'loi': so.get('loi') or '', 'noi': self.leads is not None, 'dang': self.dang, 'dot': ky.DOT, 'luu_y': LUU_Y_OSM,
                'lich': ky.lich(time.time()), 'nap': so['nap']}
