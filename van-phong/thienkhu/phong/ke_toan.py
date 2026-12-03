# -*- coding: utf-8 -*-
"""Phòng Kế toán: hệ thống kế toán của công ty chạy ở nơi khác; trung tâm chỉ canh nó sống hay chết và đếm việc đang chờ.

Hợp đồng với bên kế toán nằm trong docs/KET-NOI-KE-TOAN.md. Phần gọi mạng nằm trong thienkhu/ke_toan.py.
"""
from .. import ke_toan as cong
from ..mien import khoang
from . import CAO, THAP, VUA, Phong


class KeToan(Phong):
    ma, ten, mau, noi = 'ketoan', 'Kế Toán', '#e3a008', 'report'
    vai_tro = 'Phòng Kế toán: sổ sách, thu chi và công nợ nằm trên hệ thống kế toán riêng của công ty'
    icon = 'ke_toan'

    def __init__(self, web='', api='', trang='/accounting', nhip=300, doc_khoa=lambda: '', mo_trang=None):
        self.web, self.api = cong.dia_chi(web), cong.dia_chi(api)
        self.trang, self.nhip, self.doc_khoa, self.mo_trang = trang, nhip, doc_khoa, mo_trang

    def dau(self):
        return {'configured': bool(self.web or self.api), 'checked': 0}

    def kiem(self, truoc, now):
        return cong.kiem(self.web, self.api, self.doc_khoa(), truoc, now)

    def nghi(self, tt):
        return 3600 if not tt.get('configured') else 60 if tt.get('fails') else self.nhip

    @staticmethod
    def _hong(tt):
        return [n for n, x in (('trang web', tt.get('web')), ('máy chủ', tt.get('api'))) if x and not x.get('ok')]

    def su_kien(self, truoc, tt, now):
        if not tt.get('configured'):
            return []
        ra = []
        if tt.get('fails') == 2:   # hai lượt hỏng liên tiếp mới báo, để một lần mạng chập chờn không thành báo động
            ra.append('Hệ thống kế toán không trả lời (%s)' % ', '.join(self._hong(tt)))
        elif not tt.get('fails') and truoc and (truoc.get('fails') or 0) >= 2:
            ra.append('Hệ thống kế toán đã trả lời lại sau ' + khoang(now - (truoc.get('down_since') or now)))
        moi, cu = (tt.get('tasks') or {}).get('total'), ((truoc or {}).get('tasks') or {}).get('total')
        if (tt.get('tasks') or {}).get('ok') and truoc is not None and moi != cu and moi:
            ra.append('Kế toán có %d việc đang chờ' % moi)
        return ra

    def the(self, tt, now):
        if not tt.get('configured'):
            return {'st': 'off', 'off': True, 'pill': 'Chưa nối', 'text': 'Chưa nối hệ thống kế toán',
                    'detail': 'Chưa có địa chỉ hệ thống kế toán trong cấu hình của máy host (khoá ke_toan_web và ke_toan_api, xem docs\\KET-NOI-KE-TOAN.md).'}
        if not tt.get('checked'):
            return {'st': 'wait', 'off': False, 'pill': '', 'text': 'Đang hỏi thăm hệ thống kế toán', 'detail': 'Đang hỏi thăm hệ thống kế toán lần đầu…'}
        hong, v = self._hong(tt), tt.get('tasks')
        if hong:
            nang = (tt.get('fails') or 0) >= 2
            return {'st': 'off' if nang else 'wait', 'off': False, 'pill': 'Không trả lời' if nang else 'Đang hỏi lại',
                    'text': 'Không trả lời: %s, đã %s' % (' và '.join(hong), khoang(now - (tt.get('down_since') or now))),
                    'detail': 'Hệ thống kế toán không trả lời (%s). Trung tâm đang hỏi lại mỗi phút. Trung tâm chỉ đọc số đếm, không lấy số tiền hay nội dung sổ sách.' % ' và '.join(hong)}
        if v and v.get('ok'):
            viec = ('Việc đang chờ: ' + ', '.join('%s (%d)' % (g['title'], g['total']) for g in v['groups']) + '.') if v['total'] else 'Không có việc kế toán nào đang chờ.'
            text = '%d việc kế toán đang chờ' % v['total'] if v['total'] else 'Đang chạy, không có việc nào chờ'
        elif v and v.get('code') in (401, 403):
            viec, text = 'Hệ thống kế toán từ chối khoá đọc của trung tâm nên chưa đếm được việc đang chờ.', 'Đang chạy'
        elif v and v.get('code') == 404:
            viec, text = 'Đã có khoá đọc, nhưng bên hệ thống kế toán chưa mở cổng đếm việc cho trung tâm.', 'Đang chạy'
        else:
            viec, text = ('Chưa đếm được việc đang chờ.' if tt.get('key') else 'Chưa đếm việc đang chờ: máy host chưa có khoá đọc (xem docs\\KET-NOI-KE-TOAN.md).'), 'Đang chạy'
        ms = (tt.get('api') or {}).get('ms')
        return {'st': 'ready', 'off': False, 'pill': '', 'text': text,
                'detail': 'Trang web và máy chủ của hệ thống kế toán đều trả lời%s, hỏi thăm lần cuối %s trước. %s Trung tâm chỉ đọc số đếm, không lấy số tiền hay nội dung sổ sách.'
                          % ((' (máy chủ %d ms)' % ms) if ms is not None else '', khoang(now - tt['checked']), viec)}

    def can_de_y(self, tt, now):
        if not tt.get('configured'):
            return []
        W, hong, v = [], self._hong(tt), tt.get('tasks') or {}
        if hong and (tt.get('fails') or 0) >= 2:
            W.append({'muc': CAO, 'ma': 'ke-toan-dung', 'text': 'Hệ thống kế toán không trả lời (%s), đã %s.' % (' và '.join(hong), khoang(now - (tt.get('down_since') or now))),
                      'goi_y': 'Kế toán và nhân viên ngoài hiện trường đang không dùng được. Mở thử trang, rồi xem trạng thái dịch vụ ở nơi đặt máy chủ.',
                      'lenh': 'mo', 'nut': 'Mở thử'})
        if v.get('ok') and v.get('total'):
            nhom = sorted(v.get('groups') or [], key=lambda g: -g['total'])
            ke = ', '.join('%s (%d)' % (g['title'], g['total']) for g in nhom[:3]) + (' và nhóm khác' if len(nhom) > 3 else '')
            W.append({'muc': VUA, 'ma': 'ke-toan-viec', 'text': 'Kế toán có %d việc đang chờ: %s.' % (v['total'], ke), 'lenh': 'mo', 'nut': 'Mở Kế toán'})
        elif v.get('code') in (401, 403):
            W.append({'muc': THAP, 'ma': 'ke-toan-khoa', 'text': 'Hệ thống kế toán từ chối khoá đọc của trung tâm nên chưa đếm được việc đang chờ.',
                      'goi_y': 'Khoá trong file ke-toan.khoa trên máy host phải khớp với khoá đặt bên hệ thống kế toán (xem docs\\KET-NOI-KE-TOAN.md).'})
        return W

    def lenh(self, tt):
        return [('mo', 'Mở Kế toán trên máy host'), ('hoi', 'Hỏi lại ngay')] if tt.get('configured') else []

    def lam(self, lenh, tt):
        if not (self.web or self.api):
            return {'error': 'Chưa cấu hình địa chỉ hệ thống kế toán (xem docs\\KET-NOI-KE-TOAN.md).'}
        if lenh == 'hoi':
            return {'msg': 'Đang hỏi lại hệ thống kế toán, kết quả hiện sau ít giây.', 'hoi_ngay': True}
        if lenh == 'mo':
            if not self.web or not self.mo_trang:
                return {'error': 'Chưa cấu hình địa chỉ trang kế toán (khoá ke_toan_web).'}
            self.mo_trang(self.web + self.trang)   # địa chỉ lấy từ cấu hình của máy host, không nhận từ trang
            return {'msg': 'Đã mở trang Kế toán trên màn hình máy host.'}
        return Phong.lam(self, lenh, tt)

    def bao_cao(self, tt):
        if not tt.get('configured') or not tt.get('checked'):
            return ''
        hong, v = self._hong(tt), tt.get('tasks') or {}
        return 'Kế toán: ' + ('hệ thống kế toán không trả lời (%s)' % ' và '.join(hong) if hong else 'hệ thống kế toán đang chạy') \
            + (', %d việc đang chờ' % v['total'] if v.get('ok') and not hong else '')
