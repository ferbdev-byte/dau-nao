# -*- coding: utf-8 -*-
"""Khách hỏi (B105), một phần của phòng Website & SEO (cạnh Truyền thông Facebook và Khách y tế). Quy tắc thuần ở thienkhu/hoi_dap.py.

- Thẻ "Khách hỏi hôm nay": bình luận hỏi giá trên page và form Nhận báo giá từ 0 giờ hôm nay, kèm đã trả lời chưa.
- Mỗi ngày một lượt kiểm: MỘT lượt Claude không công cụ đọc lại các câu trả lời đã gửi (bình luận đã gửi, khách y tế đã liên hệ) chưa kiểm,
  chấm đạt, sai ý hay cứng nhắc, và đề xuất tối đa 3 lời dặn chỉnh mẫu. Lời dặn qua bộ lọc rồi vào lời dặn soạn trả lời của hai phần kia;
  chủ bỏ được từng lời dặn trên màn. Lượt kiểm ghi lần thử trước khi gọi: hỏng không lặp trong ngày.
- Trạng thái kiem chỉ có số đếm; chữ khách và câu trả lời chỉ đi qua lệnh hd_xem (trang có đăng nhập).
Sổ: Nhat-ky\\khach-hoi.json."""
import threading
import time

from .. import ghi_an_toan as gat
from .. import hoi_dap as hd
from . import THAP

NGAY = 20 * 3600        # lượt kiểm kế cách lượt trước chừng ấy (mỗi ngày một lượt, xê dịch theo giờ vòng chạy)


class KhachHoi:
    def __init__(self, tep, bl=lambda: [], ky=lambda: [], nghi=None):
        self.tep, self.bl, self.ky, self.nghi = tep, bl, ky, nghi     # nghi: (lời dặn) -> (chữ, lỗi), một lượt Claude không công cụ; None thì không kiểm
        self._khoa = threading.Lock()

    def _doc(self):
        so = gat.doc_json(self.tep, mac_dinh={})[0]
        so = so if isinstance(so, dict) else {}
        for k in ('luot', 'cham'):
            so[k] = [x for x in so.get(k) or [] if isinstance(x, dict)]
        for k in ('da_kiem', 'loi_dan'):
            so[k] = [str(x) for x in so.get(k) or [] if isinstance(x, str)]
        return so

    def _ghi(self, so):
        so['luot'], so['cham'], so['da_kiem'] = so['luot'][-30:], so['cham'][-200:], so['da_kiem'][-500:]
        gat.ghi_json(self.tep, so, bak=True, ma_hoa='utf-8', xuong_dong='\n', ensure_ascii=False)

    def loi_dan(self):
        with self._khoa:
            return list(self._doc()['loi_dan'])

    def _chua_kiem(self, so):
        da = set(so['da_kiem'])
        return [m for m in hd.da_gui(self.bl(), self.ky()) if m['ma'] not in da]

    # ---------- khuôn phòng (phòng Website gọi) ----------
    def dau(self):
        return {'hom_nay': 0, 'cho': 0, 'kiem_luc': 0, 'can': False, 'sai': 0}

    def kiem(self, truoc, now):
        with self._khoa:
            so = self._doc()
        hn = hd.hom_nay(self.bl(), self.ky(), now)
        cuoi = so['luot'][-1] if so['luot'] else {}
        return {'hom_nay': len(hn), 'cho': sum(1 for x in hn if x['cho']), 'kiem_luc': so.get('kiem_luc') or 0, 'sai': int(cuoi.get('sai-y') or 0),
                'can': bool(self.nghi) and now - (so.get('thu') or 0) >= NGAY and bool(self._chua_kiem(so))}

    def hen(self, tt, now):
        return ['hd_kiem'] if (tt or {}).get('can') else []

    def can_de_y(self, tt, now):
        n = (tt or {}).get('sai', 0)
        return [{'muc': THAP, 'ma': 'khach-hoi-sai-y', 'text': 'Lượt kiểm câu trả lời: %d câu đã gửi bị chấm sai ý' % n,
                 'goi_y': 'Mở Website & SEO, thẻ Khách hỏi hôm nay, xem câu nào và lời dặn chỉnh mẫu.'}] if n else []

    def bao_cao(self, tt):
        n = (tt or {}).get('hom_nay', 0)
        return 'Khách hỏi hôm nay: %d, còn %d chờ trả lời.' % (n, (tt or {}).get('cho', 0)) if n else ''

    def lenh(self, tt):
        return [('hd_xem', 'Xem khách hỏi hôm nay'), ('hd_kiem', 'Kiểm lại câu trả lời đã gửi ngay'),
                ('hd_bo_dan', 'Bỏ một lời dặn chỉnh mẫu', 'Số thứ tự lời dặn, đếm từ 1')]

    def lam(self, lenh, tt, gia_tri=''):
        if lenh == 'hd_xem':
            return {'msg': 'Đã lấy khách hỏi hôm nay.', 'hd': self.xem(time.time())}
        if lenh == 'hd_kiem':
            return self.kiem_ngay(time.time())
        if lenh == 'hd_bo_dan':
            try:
                i = int(str(gia_tri).strip()) - 1
            except ValueError:
                return {'error': 'Ghi số thứ tự lời dặn, đếm từ 1.'}
            with self._khoa:
                so = self._doc()
                if not 0 <= i < len(so['loi_dan']):
                    return {'error': 'Không có lời dặn số đó.'}
                so['loi_dan'].pop(i)
                self._ghi(so)
            return {'msg': 'Đã bỏ lời dặn. Lần soạn sau không dùng lời dặn đó nữa.', 'hoi_ngay': True}
        return {'error': 'Phần Khách hỏi không nhận lệnh đó.'}

    def kiem_ngay(self, now):
        """MỘT lượt Claude chấm tối đa KIEM_MOI_LUOT câu đã gửi chưa kiểm. Ghi lần thử trước khi gọi."""
        if not self.nghi:
            return {'error': 'Chưa nối Claude nên chưa kiểm được.'}
        with self._khoa:
            so = self._doc()
            muc = self._chua_kiem(so)[:hd.KIEM_MOI_LUOT]
            so['thu'] = now
            self._ghi(so)
        if not muc:
            return {'msg': 'Không có câu trả lời mới để kiểm.'}
        try:
            chu, loi = self.nghi(hd.loi_dan_kiem(muc))
        except Exception:
            chu, loi = '', 'lỗi'
        if loi:
            return {'error': 'Claude chưa kiểm được. Máy chủ thử lại ngày mai.'}
        cham, dan = hd.doc_kiem(chu, {m['ma'] for m in muc})
        if not cham:
            return {'error': 'Claude trả kết quả không đúng dạng. Máy chủ thử lại ngày mai.'}
        with self._khoa:
            so = self._doc()
            for m in muc:
                if m['ma'] in cham:
                    so['cham'].append({'ma': m['ma'], 'nguon': m['nguon'], 'danh_gia': cham[m['ma']][0], 'ly': cham[m['ma']][1], 'luc': now,
                                       'cau': (m.get('gui') or m.get('nhap') or '')[:300]})
                    so['da_kiem'].append(m['ma'])
            dem = {k: sum(1 for v in cham.values() if v[0] == k) for k in hd.DANH_GIA}
            so['luot'].append(dict(dem, luc=now, so=len(cham), dan=dan))
            so['loi_dan'] = hd.gop_dan(so['loi_dan'], dan)
            so['kiem_luc'] = now
            self._ghi(so)
        return {'msg': 'Đã kiểm %d câu trả lời: %d đạt, %d sai ý, %d cứng nhắc.%s' % (
            len(cham), dem['dat'], dem['sai-y'], dem['cung'], ' Thêm %d lời dặn chỉnh mẫu.' % len(dan) if dan else ''), 'hoi_ngay': True}

    def xem(self, now):
        with self._khoa:
            so = self._doc()
        return {'hom_nay': hd.hom_nay(self.bl(), self.ky(), now), 'kiem_luc': so.get('kiem_luc') or 0, 'luot': so['luot'][-1] if so['luot'] else None,
                'cham': [dict(x, danh_gia_chu=hd.DANH_GIA.get(x.get('danh_gia'), '')) for x in so['cham'][-20:][::-1]],
                'loi_dan': so['loi_dan'], 'co_claude': bool(self.nghi), 'chua_kiem': len(self._chua_kiem(so))}
