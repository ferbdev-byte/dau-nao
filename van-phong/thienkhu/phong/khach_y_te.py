# -*- coding: utf-8 -*-
"""Khách y tế (B100, đổi ở B102), một phần của phòng Website & SEO (cạnh Truyền thông Facebook, Duyệt nhóm): khách y tế tự tìm đến qua website,
máy tự xử lý. Quy tắc thuần ở thienkhu/khach_y_te.py.

- Mỗi 5 phút hỏi cổng của hệ thống quản trị (GET /leads, khoá ghi riêng của cổng bài blog) các yêu cầu form Nhận báo giá mới: vào danh sách với trạng
  thái Mới, khách tự liên hệ, kèm một mục Cần để ý trong app. Lần đầu chỉ lấy 14 ngày gần nhất.
- Mỗi khách mới: một lượt Claude không công cụ soạn sẵn câu trả lời và báo giá khung (chỉ ghi giá khi chủ đã đặt bang_gia_y_te trong cau-hinh.json).
  Claude hỏng hay viết sai luật thì dùng câu trả lời mẫu. Chủ xem trên màn rồi tự gửi: máy chủ không gửi tin, thư hay gọi cho ai.
- Danh sách cơ sở mẫu (thêm tay, kèm đường dẫn nguồn) chỉ để nhắm nội dung. Không có lệnh nào liên hệ cơ sở chưa tự liên hệ (B102, Nghị định 91/2020).
- Trạng thái kiem chỉ có số đếm: tên, địa chỉ, số điện thoại, câu trả lời chỉ đi qua lệnh ky_xem.
Sổ: Nhat-ky\\khach-y-te.json."""
import re
import threading
import time
from datetime import datetime, timezone

from .. import ghi_an_toan as gat
from .. import khach_y_te as ky
from . import THAP, VUA

KEO_NHIP = 300
DAU_LAY = 14 * 86400
MA = re.compile(r'(?:web-[0-9a-f\-]{36}|tay-\d{10,16})')
LUU_Y = ('Cơ sở thêm tay là danh sách mẫu để nhắm nội dung (video, bài blog), chỉ ghi thông tin chính cơ sở đăng. '
         'Không nhắn, gọi hay gửi thư cho cơ sở chưa tự liên hệ: quảng cáo khi chưa được đồng ý là trái luật.')


def _iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z')


class KhachYTe:
    def __init__(self, tep, leads=None, nghi=None, bang_gia=lambda: ''):
        self.tep = tep
        self.leads = leads      # hàm (since ISO) -> (mã HTTP, JSON); mã 0 khi chưa có khoá. None: chưa cấu hình hệ thống quản trị
        self.nghi = nghi        # hàm (lời dặn) -> (chữ, lỗi): một lượt Claude không công cụ. None: chỉ dùng câu trả lời mẫu
        self.bang_gia = bang_gia
        self._khoa = threading.Lock()
        self.dang = 0           # số lượt soạn câu trả lời đang chạy

    # ---------- sổ ----------
    def _doc(self):
        so = gat.doc_json(self.tep, mac_dinh={})[0]
        so = so if isinstance(so, dict) else {}
        so['ds'] = [c for c in so.get('ds') or [] if isinstance(c, dict) and MA.fullmatch(str(c.get('ma', ''))) and c.get('tt') in ky.TT]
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
        return {'co': True, 'dem': ky.dem(so['ds']), 'tong': len(so['ds']), 'keo_luc': so.get('keo_luc') or 0,
                'loi': str(so.get('loi') or '')[:200], 'noi': self.leads is not None, 'dang': self.dang}

    def su_kien(self, truoc, tt, now):
        a, b = ((truoc or {}).get('dem') or {}).get('moi'), ((tt or {}).get('dem') or {}).get('moi', 0)
        if a is None or b <= a:
            return []
        return ['Khách y tế: có %d khách mới tự liên hệ qua form Nhận báo giá trên website. Mở màn Khách y tế xem câu trả lời soạn sẵn rồi gửi.' % (b - a)]

    def the(self, tt, now):
        d = (tt or {}).get('dem') or {}
        moi = d.get('moi', 0)
        ct = 'Khách y tế: %d khách mới, %d đã báo giá, %d đã ký.' % (moi, d.get('bao-gia', 0), d.get('ky', 0))
        return {'st': 'wait' if moi else 'ready', 'pill': 'Khách mới' if moi else '', 'text': '%d khách mới tự liên hệ' % moi, 'detail': ct}

    def can_de_y(self, tt, now):
        moi = ((tt or {}).get('dem') or {}).get('moi', 0)
        ra = [{'muc': VUA, 'ma': 'khach-y-te-moi', 'text': '%d khách mới tự liên hệ qua website' % moi,
               'goi_y': 'Mở màn Khách y tế, xem câu trả lời soạn sẵn, bấm Gửi qua Zalo hay gọi lại cho khách.'}] if moi else []
        if (tt or {}).get('loi'):
            ra.append({'muc': THAP, 'ma': 'khach-y-te-loi', 'text': 'Khách y tế: ' + tt['loi'], 'goi_y': 'Mở màn Khách y tế xem lại. Máy chủ tự thử lại sau.'})
        return ra

    def bao_cao(self, tt):
        d = (tt or {}).get('dem') or {}
        if not any(d.get(k) for k in ('moi', 'da-lh', 'bao-gia', 'ky')):
            return ''
        return 'Khách y tế: %d khách mới tự liên hệ, %d đã báo giá, %d đã ký.' % (d.get('moi', 0), d.get('bao-gia', 0), d.get('ky', 0))

    def hen(self, tt, now):
        return ['ky_keo'] if self.leads is not None and now - ((tt or {}).get('keo_luc') or 0) >= KEO_NHIP else []

    def lenh(self, tt):
        return [('ky_xem', 'Xem khách y tế'), ('ky_keo', 'Lấy khách mới từ website ngay'),
                ('ky_them', 'Thêm một cơ sở y tế mẫu', 'Tên | Loại | Địa chỉ | SĐT | Đường dẫn nguồn'),
                ('ky_tt', 'Đổi trạng thái khách y tế', 'Mã:trạng thái'), ('ky_soan', 'Soạn lại câu trả lời cho một khách', 'Mã khách')]

    # ---------- lệnh ----------
    def lam(self, lenh, tt, gia_tri='', lien_he=None):
        gt = str(gia_tri or '').strip()
        if lenh == 'ky_xem':
            return {'msg': 'Đã lấy danh sách khách y tế.', 'ky': self.xem()}
        if lenh == 'ky_keo':
            return self.keo(time.time(), lien_he)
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
            return {'error': 'Mã khách không đúng. Xem mã trên màn Khách y tế.'}
        if lenh == 'ky_tt':
            if gt2 not in ky.TT or gt2 == 'moi':
                return {'error': 'Trạng thái là một trong: ' + ', '.join(k for k in ky.TT if k != 'moi') + '.'}

            def doi(so):
                c = next((x for x in so['ds'] if x['ma'] == ma), None)
                if c:
                    c['tt'], c['luc_tt'] = gt2, time.time()
                return c
            c = self._sua(doi)
            return {'msg': 'Đã ghi "%s": %s.' % (c['ten'][:60], ky.TT[gt2].lower()), 'hoi_ngay': True} if c else {'error': 'Không thấy khách đó.'}
        if lenh == 'ky_soan':
            c = self._sua(lambda so: next((x for x in so['ds'] if x['ma'] == ma), None), ghi=False)
            if not c or not ma.startswith('web-'):
                return {'error': 'Chỉ soạn câu trả lời cho khách tự liên hệ qua website.'}
            self._soan_nen([ma], lien_he)
            return {'msg': 'Đang soạn lại câu trả lời. Xong thì màn tự hiện.', 'hoi_ngay': True}
        return {'error': 'Phần Khách y tế không nhận lệnh đó.'}

    def keo(self, now, lien_he=None):
        """Lấy yêu cầu form Nhận báo giá mới từ cổng của hệ thống quản trị; khách mới được soạn sẵn câu trả lời trong luồng nền."""
        if self.leads is None:
            return {'error': 'Chưa cấu hình hệ thống quản trị website.'}
        moc = self._sua(lambda so: so.get('moc') or _iso(now - DAU_LAY), ghi=False)
        code, j = self.leads(moc)
        moi_ma = []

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
                return {'error': 'Chưa lấy được khách mới từ website. Máy chủ thử lại sau 5 phút.'}
            so['loi'] = ''
            truoc = {c['ma'] for c in so['ds']}
            moi = [c for c in (ky.tu_khach(x) for x in j['leads'][:100]) if c]
            n = ky.them_dot(so['ds'], moi, now, toi_da=100)
            moi_ma.extend(c['ma'] for c in so['ds'] if c['ma'] not in truoc)
            moc_moi = max((str(x.get('createdAt') or '') for x in j['leads'] if isinstance(x, dict)), default='')
            if re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,3})?Z', moc_moi) and moc_moi > moc:
                so['moc'] = moc_moi
            return {'msg': 'Có %d khách mới tự liên hệ.' % n if n else 'Chưa có khách mới.', 'hoi_ngay': True}
        r = self._sua(ghi)
        if moi_ma:
            self._soan_nen(moi_ma, lien_he)
        return r

    def _soan_nen(self, ds_ma, lien_he):
        self.dang += 1
        threading.Thread(target=self._soan, args=(list(ds_ma), dict(lien_he or {})), daemon=True).start()

    def _soan(self, ds_ma, lh):
        """Mỗi khách một lượt Claude không công cụ; câu viết sai luật (số tiền ngoài bảng giá, giấy phép, dọa) thì dùng câu trả lời mẫu."""
        try:
            bg = str(self.bang_gia() or '').strip()
            for ma in ds_ma:
                c = self._sua(lambda so: next((dict(x) for x in so['ds'] if x['ma'] == ma), None), ghi=False)
                if not c:
                    continue
                chu, nguon = '', 'mau'
                if self.nghi:
                    try:
                        tra, loi = self.nghi(ky.loi_dan_tra_loi(c, lh, bg))
                    except Exception:
                        tra, loi = '', 'lỗi'
                    chu = '' if loi else ky.doc_tra_loi(tra, bg)[0]
                    nguon = 'claude' if chu else 'mau'
                chu = chu or ky.tra_loi_mau(c, lh)

                def ghi(so, ma=ma, chu=chu, nguon=nguon):
                    x = next((x for x in so['ds'] if x['ma'] == ma), None)
                    if x:
                        x.update(tra_loi=chu, tra_loi_nguon=nguon, tra_loi_luc=time.time())
                self._sua(ghi)
        finally:
            self.dang -= 1

    def xem(self):
        so = self._sua(lambda so: so, ghi=False)
        thu_tu = list(ky.TT)
        ds = sorted(so['ds'], key=lambda c: (thu_tu.index(c['tt']), -(c.get('luc_tt') or 0)))
        return {'ds': ds, 'dem': ky.dem(so['ds']), 'tt': ky.TT, 'loai': list(ky.LOAI), 'keo_luc': so.get('keo_luc') or 0, 'loi': so.get('loi') or '',
                'noi': self.leads is not None, 'dang': self.dang, 'luu_y': LUU_Y, 'co_bang_gia': bool(str(self.bang_gia() or '').strip())}
