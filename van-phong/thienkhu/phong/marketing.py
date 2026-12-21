# -*- coding: utf-8 -*-
"""Phòng Marketing: một vai trong đội máy chủ, làm việc theo bộ kỹ năng marketing đặt riêng cho đội.

Bộ kỹ năng (chỉ phần chữ) nằm trong thư mục kỹ năng riêng của đội máy chủ, không nằm trong kỹ năng chung của cả công ty,
nên chỉ trợ lý giữ vai marketing dùng tới. Phòng này chỉ đọc đĩa: vai đã lập chưa, kỹ năng vai ghi đã đủ chưa, trợ lý có đang trực không.
Nó không tự giao việc và không gửi gì ra ngoài.
"""
import os

from . import Phong


class Marketing(Phong):
    ma, ten, mau, nhip = 'marketing', 'Marketing', '#e8548f', 30
    vai_tro = 'Phòng Marketing: soạn nội dung, thư chào hàng, tài liệu bán hàng và ý tưởng tiếp thị theo bộ kỹ năng marketing'
    icon = 'nguoi'

    def __init__(self, kn_dirs=(), doc_vai=lambda: [], doi=lambda: {}, vai='marketing'):
        self.kn_dirs, self.doc_vai, self.doi, self.vai = list(kn_dirs), doc_vai, doi, vai

    def _co(self, d):
        try:   # trợ lý chỉ đọc 30 kỹ năng đầu của một thư mục, xếp theo tên; kỹ năng đứng sau đó coi như chưa có
            return sorted(t for t in os.listdir(d) if os.path.isfile(os.path.join(d, t, 'SKILL.md')))[:30]
        except OSError:
            return []

    def kiem(self, truoc, now):
        v = next((x for x in self.doc_vai() if x.get('name') == self.vai), None)
        co = [self._co(d) for d in self.kn_dirs]
        kn = list(v.get('skills') or []) if v else []
        d = self.doi() or {}
        truc, thieu, bat = self.vai in (d.get('vai') or []), [k for k in kn if not any(k in c for c in co)], bool(d.get('bat'))
        # B150: chỉ lần mở lại trợ lý ngay sau khi máy chủ lên (đội đã bật, đủ kỹ năng, chưa trực) mới không phải tin mới;
        # đội tắt, thiếu kỹ năng hay trợ lý đã vào ca thì hết chờ, lần vào ca sau đó vẫn ghi
        cho = (truoc is None or bool(truoc.get('cho_mo'))) and bat and not truc and not thieu
        return {'vai': bool(v), 'kn': kn, 'thieu': thieu, 'kho': len(co[0]) if co else 0,
                'doi': bat, 'truc': truc, 'nguoi': str(d.get('nguoi') or '')[:40], 'cho_mo': cho}

    def su_kien(self, truoc, tt, now):
        # B91: máy chủ vừa lên thì đội mở lại trợ lý sau vài giây; lần vào ca đó không phải tin mới (trước đây mỗi lần khởi động một dòng)
        if truoc and truoc.get('vai') and tt.get('truc') != truoc.get('truc') and not (tt.get('truc') and truoc.get('cho_mo')):
            return ['Trợ lý marketing vào ca' if tt.get('truc') else 'Trợ lý marketing rời ca']
        return []

    def the(self, tt, now):
        if not tt.get('vai'):
            return {'st': 'off', 'off': True, 'pill': 'Chưa lập', 'text': 'Chưa có vai marketing',
                    'detail': 'Chưa có vai "marketing" trong Chung\\Claude\\vai. Lập vai này và ghi các kỹ năng của nó thì phòng Marketing mới có trợ lý.'}
        n, thieu = len(tt.get('kn') or []), tt.get('thieu') or []
        if thieu:
            return {'st': 'wait', 'off': False, 'pill': 'Thiếu kỹ năng', 'text': 'Vai marketing thiếu %d kỹ năng' % len(thieu),
                    'detail': 'Vai marketing ghi các kỹ năng chưa có trên máy chủ: %s. Trợ lý chưa vào ca được cho tới khi đủ.' % ', '.join(thieu[:8])}
        kho = 'Vai đang dùng %d kỹ năng; thư mục kỹ năng riêng của đội có %d kỹ năng, đổi danh sách ở dòng ky-nang của vai (tối đa 12).' % (n, tt.get('kho') or 0)
        if not tt.get('doi'):
            return {'st': 'wait', 'off': False, 'pill': 'Đội đang tắt', 'text': 'Đội máy chủ đang tắt',
                    'detail': 'Đội máy chủ đang tắt nên chưa có trợ lý marketing. Bật đội ở thẻ Định kỳ, mục Đội hình. ' + kho}
        if not tt.get('truc'):
            return {'st': 'wait', 'off': False, 'pill': 'Chưa trực', 'text': 'Trợ lý marketing chưa vào ca',
                    'detail': 'Đội máy chủ đang bật nhưng trợ lý giữ vai marketing chưa chạy. Máy chủ tự mở lại sau ít phút. ' + kho}
        return {'st': 'ready', 'off': False, 'pill': '', 'text': 'Trợ lý marketing đang trực, %d kỹ năng' % n,
                'detail': 'Giao việc cho phòng này: ở ô giao việc chọn "Giao một người", người %s, vai marketing; hoặc để quản lý chia việc. '
                          'Kết quả là bản nháp để người điều hành duyệt, trợ lý không tự gửi gì ra ngoài. %s' % (tt.get('nguoi') or 'đội máy chủ', kho)}
