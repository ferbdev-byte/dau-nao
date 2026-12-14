# -*- coding: utf-8 -*-
"""Hộp thư khách chung (B107), một phần của phòng Website & SEO (cạnh Truyền thông Facebook, Duyệt nhóm, Khách y tế, Khách hỏi).
Quy tắc thuần ở thienkhu/hop_thu_khach.py.

- Gom về một chỗ: bình luận trên page, form Nhận báo giá trên website, bài đã duyệt trong nhóm Facebook của công ty. Đọc sổ của ba phần kia,
  không gọi ra ngoài. Tin nhắn Messenger chưa đọc được: ứng dụng Facebook của công ty chưa có quyền pages_messaging.
- Mỗi khách một trạng thái: mới, đã trả lời, đã báo giá, đã chốt, không chốt. Đổi trạng thái khách form báo giá thì ghi luôn sang Khách y tế.
- Đo thời gian trả lời: từ lúc khách hỏi tới lần đầu rời Mới (sổ nhớ lần đầu đó).
- Máy chủ không nhắn, gọi hay gửi gì cho khách. Trạng thái kiem chỉ có số đếm và số phút; tên, chữ khách chỉ đi qua lệnh ht_xem.
Sổ: Nhat-ky\\hop-thu-khach.json."""
import threading
import time

from .. import ghi_an_toan as gat
from .. import hop_thu_khach as htk
from . import THAP

NHAN_TIN = 'Tin nhắn Messenger chưa vào hộp thư: ứng dụng Facebook của công ty chưa có quyền đọc tin nhắn page. Xem tin nhắn trong Meta Business Suite.'
TOI_DA = 500


class HopThuKhach:
    def __init__(self, tep, bl=lambda: [], ky=lambda: [], nhom=lambda: [], link_nhom=lambda: '', doi_ky=None):
        self.tep, self.bl, self.ky, self.nhom, self.link_nhom = tep, bl, ky, nhom, link_nhom
        self.doi_ky = doi_ky        # hàm (mã khách y tế, trạng thái Khách y tế) -> kết quả lệnh ky_tt; None thì không ghi sang
        self._khoa = threading.Lock()

    def _doc(self):
        so = gat.doc_json(self.tep, mac_dinh={})[0]
        so = so if isinstance(so, dict) else {}
        kh = so.get('kh') if isinstance(so.get('kh'), dict) else {}
        so['kh'] = {k: v for k, v in kh.items() if htk.MA.match(str(k)) and isinstance(v, dict)}
        return so

    def _ghi(self, so):
        gat.ghi_json(self.tep, so, bak=True, ma_hoa='utf-8', xuong_dong='\n', ensure_ascii=False)

    def _ds(self, so):
        return htk.gop(htk.nguon(self.bl(), self.ky(), self.nhom(), str(self.link_nhom() or '')), so['kh'])

    # ---------- khuôn phòng (phòng Website gọi) ----------
    def dau(self):
        return {'dem': {k: 0 for k in htk.TT}, 'tong': 0, 'tl_tb': None, 'tl_n': 0, 'cho_lau': 0, 'cho_lau_nhat': 0}

    def kiem(self, truoc, now):
        """Nhớ lúc trả lời đầu tiên của khách vừa rời Mới (nguồn đổi tiếp thì số đo không đổi), dọn sổ, trả số đếm."""
        with self._khoa:
            so = self._doc()
            ds = self._ds(so)
            moi = htk.nho_tra_loi(so['kh'], ds)
            gon = htk.don(so['kh'], ds, now)
            if moi or len(gon) != len(so['kh']):
                so['kh'] = gon
                self._ghi(so)
        return htk.thong_ke(ds, now)

    def can_de_y(self, tt, now):
        n = (tt or {}).get('cho_lau', 0)
        return [{'muc': THAP, 'ma': 'hop-thu-cho-lau', 'text': '%d khách chờ trả lời quá 1 giờ, lâu nhất %d phút' % (n, tt.get('cho_lau_nhat', 0)),
                 'goi_y': 'Mở Hộp thư khách, trả lời khách Mới rồi đổi trạng thái.'}] if n else []

    def bao_cao(self, tt):
        tt = tt or {}
        d = tt.get('dem') or {}
        if not tt.get('tong'):
            return ''
        tb = tt.get('tl_tb')
        return 'Hộp thư khách: %d mới, %d đã trả lời, %d đã báo giá, %d đã chốt, %d không chốt.%s' % (
            d.get('moi', 0), d.get('da-tl', 0), d.get('bao-gia', 0), d.get('chot', 0), d.get('khong', 0),
            ' Trả lời trung bình sau %d phút.' % tb if tb is not None else '')

    def hen(self, tt, now):
        return []

    def lenh(self, tt):
        return [('ht_xem', 'Xem hộp thư khách'), ('ht_tt', 'Đổi trạng thái khách trong hộp thư', 'Mã khách, dấu hai chấm, rồi trạng thái')]

    def lam(self, lenh, tt, gia_tri=''):
        if lenh == 'ht_xem':
            return {'msg': 'Đã lấy hộp thư khách.', 'ht': self.xem(time.time())}
        if lenh != 'ht_tt':
            return {'error': 'Phần Hộp thư khách không nhận lệnh đó.'}
        ma, _, tt_moi = str(gia_tri or '').strip().rpartition(':')
        if not htk.MA.match(ma):
            return {'error': 'Mã khách không đúng. Xem mã trên màn Hộp thư khách.'}
        if tt_moi not in htk.TT:
            return {'error': 'Trạng thái là một trong: ' + ', '.join(htk.TT) + '.'}
        now = time.time()
        with self._khoa:
            so = self._doc()
            x = next((y for y in self._ds(so) if y['ma'] == ma), None)
            if not x:
                return {'error': 'Không thấy khách đó.'}
            htk.doi(so['kh'], x, tt_moi, now)
            self._ghi(so)
        if x['nguon'] == 'web' and self.doi_ky and tt_moi in htk.VE_KY:       # khách form báo giá: màn Khách y tế cùng trạng thái
            try:
                self.doi_ky(ma.split(':', 1)[1], htk.VE_KY[tt_moi])
            except Exception:
                pass
        return {'msg': 'Đã ghi: %s.' % htk.TT[tt_moi].lower(), 'hoi_ngay': True}

    def xem(self, now):
        with self._khoa:
            ds = self._ds(self._doc())
        return {'ds': ds[:TOI_DA], 'tk': htk.thong_ke(ds, now), 'tt': htk.TT, 'nguon': htk.NGUON, 'nhan_tin': NHAN_TIN}
