# -*- coding: utf-8 -*-
"""Phòng Web quản lý (mã ketoan): web quản lý và hệ thống kế toán của công ty chạy ở nơi khác; trung tâm chỉ canh nó sống hay chết và đếm việc đang chờ.

B92: đo mỗi 15 phút, giữ sổ đo 7 ngày (một dòng JSON mỗi lần đo), máy chủ API ngủ thì nói là ngủ, chưa có khoá thì chỉ ba bước nối.
Hợp đồng với bên kế toán nằm trong docs/KET-NOI-KE-TOAN.md. Phần gọi mạng nằm trong thienkhu/ke_toan.py.
"""
import json
import time

from .. import ghi_an_toan as gat, ke_toan as cong
from ..mien import khoang
from . import CAO, THAP, VUA, Phong


GIU = 7 * 86400     # sổ đo giữ 7 ngày
CHAM_MS = 20000     # máy chủ API trả lời chậm hơn mức này: nó vừa thức dậy sau khi ngủ (gói miễn phí của nơi đặt máy chủ ngủ khi vắng người)
TEP_KHOA = 'hub-tracking-key.txt'
TEP_KHOA_GHI = 'hub-write-key.txt'      # B98: chưa có khoá đọc thì dùng khoá ghi bài blog (B97); bên kế toán nhận nó khi chưa đặt HUB_READ_TOKEN
BUOC_NOI = [['1', 'Trên máy host, nhấp đúp tệp Tao-khoa-ghi-blog.cmd ngoài Desktop. Đã chạy lần nào rồi thì bỏ qua bước này và bước 2.'],
            ['2', 'Vào Render, dịch vụ tracking-api, mục Environment: thêm biến HUB_WRITE_TOKEN, bấm Ctrl+V để dán khoá, lưu.'],
            ['3', 'Chờ Render chạy bản mới vài phút rồi bấm Hỏi lại ngay. Một khoá dùng cho cả tự đăng blog và đếm việc.']]


def _ngu(x):
    """Lần đo máy chủ API hỏng kiểu máy đang ngủ hay đang dậy: không nối được, hết giờ chờ, hay 502, 503, 504 của cổng trước nó."""
    return bool(x) and not x.get('ok') and x.get('code') in (None, 502, 503, 504)


def _o(x):
    """Một ô của bảng đo: mã HTTP và thời gian trả lời."""
    if not x:
        return 'không đo'
    ms = x.get('ms') or 0
    return '%s · %s' % (x.get('code') or 'không nối được', ('%d giây' % round(ms / 1000.0)) if ms >= 10000 else '%d ms' % ms)


def _dong(chu):
    """Một dòng sổ đo; dòng hỏng (sửa tay, ghi dở) thì None."""
    try:
        d = json.loads(chu)
    except ValueError:
        return None
    ok = isinstance(d, list) and len(d) == 5 and type(d[0]) is int and all(v is None or type(v) is int for v in d[1:])
    return d if ok else None


def bang_ngay(ls, now):
    """Bảng sức khoẻ 7 ngày từ sổ đo [lúc, mã web, ms web, mã API, ms API]: mỗi ngày số lần đo, lần hỏng, thời gian trả lời trung bình."""
    ngay = {}
    for d in ls:
        if d[0] >= now - GIU:
            ngay.setdefault(time.strftime('%d/%m', time.localtime(d[0])), []).append(d)
    tb = lambda v: ('%d ms' % (sum(v) / len(v))) if v else '—'      # noqa: E731
    ok = lambda c: c is not None and 200 <= c < 400                  # noqa: E731
    dong = []
    for k, ds in sorted(ngay.items(), key=lambda x: -x[1][0][0]):
        hong = sum(1 for d in ds if d[2] is not None and not ok(d[1]) or d[4] is not None and not ok(d[3]))     # ms trống: phần đó không đo
        dong.append([k, str(len(ds)), tb([d[2] for d in ds if ok(d[1])]), tb([d[4] for d in ds if ok(d[3])]), str(hong)])
    return dong


class KeToan(Phong):
    ma, ten, mau, noi = 'ketoan', 'Web quản lý', '#e3a008', 'report'
    vai_tro = 'Web quản lý của công ty (sổ sách, thu chi, công nợ): trung tâm đo sức khoẻ mỗi 15 phút và đếm việc kế toán đang chờ'
    icon = 'ke_toan'

    def __init__(self, web='', api='', trang='/accounting', nhip=900, doc_khoa=lambda: '', mo_trang=None, so=''):
        self.web, self.api = cong.dia_chi(web), cong.dia_chi(api)
        self.trang, self.nhip, self.doc_khoa, self.mo_trang, self.so = trang, nhip, doc_khoa, mo_trang, so

    def dau(self):
        return {'configured': bool(self.web or self.api), 'checked': 0}

    def kiem(self, truoc, now):
        k = cong.kiem(self.web, self.api, self.doc_khoa(), truoc, now)
        if k['configured']:
            k['ls'] = self._ghi_so(k, now, (truoc or {}).get('ls') or [])
        return k

    def _ghi_so(self, k, now, cu):
        """Thêm lần đo này vào sổ, bỏ dòng cũ hơn 7 ngày. Sổ hỏng hay không ghi được thì vẫn giữ sổ trong bộ nhớ."""
        ls = cu
        if self.so:
            try:
                with open(self.so, encoding='utf-8') as f:
                    ls = [d for d in map(_dong, f) if d]
            except OSError:
                pass
        dong = [int(now)] + [v for x in (k.get('web'), k.get('api')) for v in ((x['code'], x['ms']) if x else (None, None))]
        ls = [d for d in ls if d[0] >= now - GIU][-2000:] + [dong]
        if self.so:
            try:
                gat.ghi_de(self.so, ''.join(json.dumps(d) + '\n' for d in ls), ma_hoa='utf-8')
            except OSError:
                pass
        return ls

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

    @staticmethod
    def _viec(v, co_khoa):
        """Câu về phần đếm việc, bằng lời thường: đếm được, chưa nối, hay vì sao bị từ chối."""
        if v and v.get('ok'):
            return ('Việc đang chờ: ' + ', '.join('%s (%d)' % (g['title'], g['total']) for g in v['groups']) + '.') if v['total'] else 'Không có việc kế toán nào đang chờ.'
        if not co_khoa:
            return 'Chưa đếm việc đang chờ: máy host chưa có tệp %s hay %s. Làm ba bước ở bảng Cách nối bên dưới.' % (TEP_KHOA, TEP_KHOA_GHI)
        code = (v or {}).get('code')
        if code in (401, 403):
            return ('Web quản lý từ chối khoá: tệp khoá trên máy host không giống biến trên Render (HUB_READ_TOKEN, hay HUB_WRITE_TOKEN khi chưa đặt HUB_READ_TOKEN). '
                    'Dán lại đúng một chuỗi ở cả hai nơi.')
        if code == 404:
            return ('Cổng đếm việc chưa mở: Render chưa chạy bản mới, chưa đặt biến HUB_WRITE_TOKEN hay HUB_READ_TOKEN (từ 32 ký tự), '
                    'hoặc chưa chọn công ty bằng biến HUB_ORG_ID.')
        if code == 429:
            return 'Web quản lý tạm chặn vì nhận khoá sai nhiều lần. Sửa khoá rồi chờ 15 phút.'
        return 'Chưa đếm được việc đang chờ%s. Trung tâm sẽ hỏi lại lượt sau.' % (' (mã %s)' % code if code else '')

    def _bang(self, tt, now):
        """Các bảng dưới thẻ: việc đang chờ hay cách nối, sức khoẻ 7 ngày, các lần đo gần nhất."""
        v, ls, ra = tt.get('tasks') or {}, tt.get('ls') or [], []
        if v.get('ok'):
            ra.append({'ten': 'Việc kế toán đang chờ', 'cot': ['Nhóm', 'Số việc'],
                       'dong': [[g['title'], str(g['total'])] for g in v['groups']] + [['Tổng', str(v['total'])]]})
        elif not tt.get('key'):
            ra.append({'ten': 'Cách nối', 'cot': ['Bước', 'Làm gì'], 'dong': BUOC_NOI})
        if ls:
            o = lambda c, ms: _o({'code': c, 'ms': ms} if ms is not None else None)      # noqa: E731
            ra.append({'ten': 'Sức khoẻ 7 ngày', 'cot': ['Ngày', 'Lần đo', 'Trang web', 'Máy chủ API', 'Lần hỏng'], 'dong': bang_ngay(ls, now)})
            ra.append({'ten': 'Các lần đo gần nhất', 'cot': ['Lúc', 'Trang web', 'Máy chủ API'],
                       'dong': [[time.strftime('%d/%m %H:%M', time.localtime(d[0])), o(d[1], d[2]), o(d[3], d[4])] for d in ls[-12:][::-1]]})
        return ra

    def the(self, tt, now):
        if not tt.get('configured'):
            return {'st': 'off', 'off': True, 'pill': 'Chưa nối', 'text': 'Chưa nối web quản lý',
                    'detail': 'Chưa có địa chỉ web quản lý trong cấu hình của máy host (khoá ke_toan_web và ke_toan_api, xem docs\\KET-NOI-KE-TOAN.md).'}
        if not tt.get('checked'):
            return {'st': 'wait', 'off': False, 'pill': '', 'text': 'Đang hỏi thăm web quản lý', 'detail': 'Đang hỏi thăm web quản lý lần đầu…'}
        hong, v, api, bang = self._hong(tt), tt.get('tasks'), tt.get('api') or {}, self._bang(tt, now)
        if hong:
            nang = (tt.get('fails') or 0) >= 2
            if not nang and hong == ['máy chủ'] and _ngu(api):
                return {'st': 'wait', 'off': False, 'pill': 'Đang thức dậy', 'text': 'Máy chủ API đang ngủ hoặc khởi động chậm', 'bang': bang,
                        'detail': 'Trang web trả lời, máy chủ API chưa trả lời. Máy chủ API ở Render ngủ khi vắng người và mất chừng một phút để dậy. '
                                  'Trung tâm hỏi lại sau một phút; hai lần liền không trả lời mới báo sập.'}
            return {'st': 'off' if nang else 'wait', 'off': False, 'pill': 'Không trả lời' if nang else 'Đang hỏi lại', 'bang': bang,
                    'text': 'Không trả lời: %s, đã %s' % (' và '.join(hong), khoang(now - (tt.get('down_since') or now))),
                    'detail': 'Web quản lý không trả lời (%s). Trung tâm đang hỏi lại mỗi phút. Trung tâm chỉ đọc số đếm, không lấy số tiền hay nội dung sổ sách.' % ' và '.join(hong)}
        if v and v.get('ok'):
            text = '%d việc kế toán đang chờ' % v['total'] if v['total'] else 'Đang chạy, không có việc nào chờ'
        else:
            text = 'Đang chạy, chưa nối phần đếm việc' if not tt.get('key') else 'Đang chạy'
        ms = api.get('ms')
        cham = ' Máy chủ API vừa thức dậy nên trả lời chậm (%d giây).' % round(ms / 1000.0) if api.get('ok') and ms and ms >= CHAM_MS else ''
        return {'st': 'ready', 'off': False, 'pill': '' if tt.get('key') else 'Chưa nối', 'text': text, 'bang': bang,
                'detail': 'Trang web và máy chủ API đều trả lời%s, đo lần cuối %s trước, 15 phút đo một lần.%s %s Trung tâm chỉ đọc số đếm, không lấy số tiền hay nội dung sổ sách.'
                          % ((' (máy chủ API %d ms)' % ms) if ms is not None else '', khoang(now - tt['checked']), cham, self._viec(v, tt.get('key')))}

    def can_de_y(self, tt, now):
        if not tt.get('configured'):
            return []
        W, hong, v = [], self._hong(tt), tt.get('tasks') or {}
        if hong and (tt.get('fails') or 0) >= 2:
            W.append({'muc': CAO, 'ma': 'ke-toan-dung', 'text': 'Web quản lý không trả lời (%s), đã %s.' % (' và '.join(hong), khoang(now - (tt.get('down_since') or now))),
                      'goi_y': 'Kế toán và nhân viên ngoài hiện trường đang không dùng được. Mở thử trang, rồi xem trạng thái dịch vụ trên Vercel và Render.',
                      'lenh': 'quan_ly', 'nut': 'Mở thử'})
        if v.get('ok') and v.get('total'):
            nhom = sorted(v.get('groups') or [], key=lambda g: -g['total'])
            ke = ', '.join('%s (%d)' % (g['title'], g['total']) for g in nhom[:3]) + (' và nhóm khác' if len(nhom) > 3 else '')
            W.append({'muc': VUA, 'ma': 'ke-toan-viec', 'text': 'Kế toán có %d việc đang chờ: %s.' % (v['total'], ke), 'lenh': 'mo', 'nut': 'Mở Kế toán'})
        elif v.get('code') in (401, 403, 404, 429):
            W.append({'muc': THAP, 'ma': 'ke-toan-khoa', 'text': 'Web quản lý chưa cho trung tâm đếm việc đang chờ.', 'goi_y': self._viec(v, True)})
        return W

    def lenh(self, tt):
        return [('quan_ly', 'Mở trang quản lý'), ('mo', 'Mở Kế toán trên máy host'), ('hoi', 'Hỏi lại ngay')] if tt.get('configured') else []

    def lam(self, lenh, tt):
        if not (self.web or self.api):
            return {'error': 'Chưa cấu hình địa chỉ web quản lý (xem docs\\KET-NOI-KE-TOAN.md).'}
        if lenh == 'hoi':
            return {'msg': 'Đang hỏi lại web quản lý, kết quả hiện sau ít giây.', 'hoi_ngay': True}
        if lenh in ('mo', 'quan_ly'):
            if not self.web or not self.mo_trang:
                return {'error': 'Chưa cấu hình địa chỉ web quản lý (khoá ke_toan_web).'}
            self.mo_trang(self.web + (self.trang if lenh == 'mo' else '/'))   # địa chỉ lấy từ cấu hình của máy host, không nhận từ trang
            return {'msg': 'Đã mở %s trên trình duyệt của máy host.' % ('trang Kế toán' if lenh == 'mo' else 'trang quản lý')}
        return Phong.lam(self, lenh, tt)

    def bao_cao(self, tt):
        if not tt.get('configured') or not tt.get('checked'):
            return ''
        hong, v = self._hong(tt), tt.get('tasks') or {}
        return 'Kế toán: ' + ('hệ thống kế toán không trả lời (%s)' % ' và '.join(hong) if hong else 'hệ thống kế toán đang chạy') \
            + (', %d việc đang chờ' % v['total'] if v.get('ok') and not hong else '')
