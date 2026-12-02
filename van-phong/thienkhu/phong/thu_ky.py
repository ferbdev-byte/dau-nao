# -*- coding: utf-8 -*-
"""Phòng Báo Cáo: báo cáo ngày của trung tâm.

Đây là một toà có sẵn trên trang (mã `report`): trang vẽ nó ở lô cố định, nên phòng này không nằm trong `server.PHONG`.
Vòng lặp chung của phòng ban chạy nó; báo cáo sáng và nhắc việc chiều là lịch hẹn giờ của chính phòng (`hen`).
Phòng chỉ soạn chữ từ bản trạng thái máy chủ đưa cho: tên, kích thước, thời gian sửa của file. Nó không đọc nội dung file nào.
Các đoạn cần hỏi nơi khác (dòng của từng phòng ban, sổ quyết định của quản lý, điều cần để ý) do máy chủ gom sẵn rồi đưa vào `them`.
"""
import datetime
import os

from . import Phong, gio_chu, luc_truoc
from .. import mien


class ThuKy(Phong):
    ma, ten, mau, nhip, co_san = 'report', 'Báo Cáo', '#d1497a', 60, True
    vai_tro = 'Phòng Báo Cáo: lập báo cáo ngày cho người điều hành'
    icon = 'bao_cao'

    def __init__(self, thu_muc, kho, ten_cong_ty, human, nhay_cam, sact, gio=(7, 35), gio_nhac=(17, 0), lap=None, nhac=None, san_sang=None, thong_bao=None):
        self.thu_muc, self.kho, self.ten_cong_ty = thu_muc, kho, ten_cong_ty
        self.human, self.nhay_cam, self.sact = human, nhay_cam, sact   # cỡ file thành chữ; tên file có nhạy cảm không; chữ cho trạng thái một phiên AI
        self.gio, self.gio_nhac, self._nhac = tuple(gio), tuple(gio_nhac), None   # giờ báo cáo sáng, giờ nhắc việc; ngày đã nhắc gần nhất
        self.lap = lap or (lambda auto: '')             # lap(auto): máy chủ lập báo cáo ngày, trả về tên file
        self.nhac = nhac or (lambda: None)              # nhac(): máy chủ nhắc mọi người gửi nốt hồ sơ
        self.san_sang = san_sang or (lambda: True)      # máy chủ đã chạy đủ lâu để số liệu trong báo cáo là thật chưa
        self.thong_bao = thong_bao or (lambda: False)   # đã nối kênh thông báo chưa

    def dau(self):
        return {'last': None, 'last_t': None, 'today': False, 'tu_dong': False, 'thong_bao': False}

    def kiem(self, truoc, now):
        """Báo cáo ngày mới nhất trong thư mục báo cáo. Báo cáo cuối của kế hoạch (Ke-hoach-*.md) không phải báo cáo ngày."""
        tu_dong = os.path.exists(os.path.join(self.thu_muc, self.ten_file(datetime.datetime.fromtimestamp(now), True)))
        best = None
        try:
            for n in os.listdir(self.thu_muc):
                if n.lower().endswith('.md') and n.lower().startswith('bao-cao-'):
                    m = os.path.getmtime(os.path.join(self.thu_muc, n))
                    if best is None or m > best[1]:
                        best = (n, m)
        except OSError:
            pass
        if not best:
            return dict(self.dau(), thong_bao=self.thong_bao())
        mid = datetime.datetime.combine(datetime.date.fromtimestamp(now), datetime.time()).timestamp()
        return {'last': best[0], 'last_t': best[1], 'today': best[1] >= mid, 'tu_dong': tu_dong, 'thong_bao': self.thong_bao()}

    def the(self, tt, now):
        return {'st': 'ready' if tt.get('today') else 'wait', 'off': False,
                'text': ('Đã có báo cáo hôm nay' if tt.get('today') else 'Chưa có báo cáo hôm nay') + (', Telegram đã nối' if tt.get('thong_bao') else ', chưa nối Telegram'),
                'detail': ('Báo cáo gần nhất: %s (%s).' % (tt['last'], luc_truoc(tt['last_t'], now))) if tt.get('last')
                else 'Chưa có báo cáo nào trong _DAU-NAO\\Bao-cao. Phòng Báo Cáo tự lập báo cáo sau %s mỗi sáng, hoặc bấm Lập báo cáo ngay.' % gio_chu(self.gio)}

    def hen(self, tt, now):
        """Báo cáo sáng: sau giờ đã đặt mà hôm nay chưa có bản tự động thì lập. Nhắc việc: thứ hai tới thứ sáu, trong năm phút đầu của giờ nhắc,
        mỗi ngày một lần."""
        d = datetime.datetime.fromtimestamp(now)
        ra = []
        if (d.hour, d.minute) >= self.gio and not tt.get('tu_dong') and self.san_sang():
            ra.append('lap-bao-cao')
        if d.weekday() < 5 and self.gio_nhac <= (d.hour, d.minute) < (self.gio_nhac[0], self.gio_nhac[1] + 5) and self._nhac != d.date():
            self._nhac = d.date()
            ra.append('nhac-viec')
        return ra

    def lam(self, lenh, tt, gia_tri=''):
        if lenh == 'lap-bao-cao':
            return {'msg': 'Phòng Báo Cáo đã lập ' + self.lap(True)}
        if lenh == 'nhac-viec':
            self.nhac()
            return {'msg': 'Đã nhắc việc.'}
        return Phong.lam(self, lenh, tt, gia_tri)

    def ten_file(self, now, auto):
        return 'Bao-cao-' + now.strftime('%Y-%m-%d') + ('' if auto else now.strftime('-%H%M')) + '.md'

    def soan(self, now, auto, s, recent, them):
        """Chữ của báo cáo ngày. s là bản trạng thái; recent là [(giờ sửa, đường dẫn, cỡ)] của 24 giờ qua, mới trước;
        them là các dòng máy chủ gom sẵn: he_thong, phong, quan_ly, can_de_y."""
        L = ['# Báo cáo ' + self.ten_cong_ty + ' · ' + now.strftime('%d/%m/%Y %H:%M'), '',
             'Do phòng Báo Cáo lập ' + ('tự động lúc 7h35' if auto else 'theo lệnh của người điều hành') + '. Chỉ dựa trên tên, kích thước và thời gian sửa của file, không đọc nội dung.', '',
             '## Kho ' + self.kho, '',
             '- Tổng số file giấy tờ: %d (%s)' % (s['kho']['files'], self.human(s['kho']['bytes'])),
             '- Thêm hoặc sửa trong hôm nay: %d' % s['kho']['today'],
             '- Thêm hoặc sửa trong 24 giờ qua: %d' % len(recent),
             '- Ổ đĩa còn trống: ' + self.human(s['kho']['free']), '', '## Theo từng người', '']
        if s['staff_base']:
            L += ['| Người | Số file | Dung lượng | Hôm nay | File mới nhất |', '|---|---|---|---|---|']
            for u in s['staff_base']:
                last = datetime.datetime.fromtimestamp(u['last']).strftime('%d/%m %H:%M') if u['last'] else 'chưa có'
                L.append('| %s | %d | %s | %d | %s |' % (u['name'], u['files'], self.human(u['bytes']), u['today'], last))
            L += ['', '| Người | Claude đang chạy | Việc chờ | Đang làm | Đã xong |', '|---|---|---|---|---|']
            mo = [t for u in s['staff_base'] for t in u.get('tasks', []) if t['state'] != mien.XONG]
            for u in s['staff_base']:
                L.append('| %s | %d | %d | %d | %d |' % (u['name'], sum(1 for a in u.get('agents', []) if a['active']), u.get('inbox', 0), u.get('doing', 0), u.get('done', 0)))
            if mo:
                L += ['', '### Việc đang mở', '']
                for t in sorted(mo, key=lambda t: t['created']):
                    L.append('- %s · %s%s · giao %s · “%s”' % ('đang làm' if t['state'] == mien.DANG_LAM else 'chờ nhận', t['staff'],
                             (' (' + t['agent'] + ')') if t['agent'] else '', datetime.datetime.fromtimestamp(t['created']).strftime('%d/%m %H:%M'), t['title']))
        else:
            L.append('Chưa có thư mục nào trong Nhan-vien.')
        L += ['', '## File mới hoặc vừa sửa trong 24 giờ', '']
        hidden = 0
        shown = 0
        for mt, rel, sz in recent:
            if self.nhay_cam(os.path.basename(rel)):
                hidden += 1
                continue
            if shown < 40:
                L.append('- %s · %s · %s' % (datetime.datetime.fromtimestamp(mt).strftime('%d/%m %H:%M'), rel, self.human(sz)))
                shown += 1
        if not shown:
            L.append('Không có file nào.')
        if len(recent) - hidden > shown:
            L.append('- … và %d file khác' % (len(recent) - hidden - shown))
        if hidden:
            L.append('- %d file có tên liên quan cookie hoặc mật khẩu không được liệt kê. Nên chuyển sang kho mật khẩu riêng.' % hidden)
        L += ['', '## Hệ thống', ''] + ['- ' + str(d)[:300] for d in them.get('he_thong', [])] + [
              '- Máy chủ chạy liên tục từ ' + datetime.datetime.fromtimestamp(s['started']).strftime('%d/%m %H:%M')]
        L += ['- ' + str(d)[:300] for d in them.get('phong', [])]
        kn = ['%s %d' % (u['name'], len(u['skills'])) for u in s['staff_base'] if u.get('skills')]
        if kn or s.get('skills'):
            L.append('- Kỹ năng: riêng của từng người: %s; chung của công ty: %d' % (', '.join(kn) or 'chưa có', len(s.get('skills') or [])))
        L.append('')
        L += list(them.get('quan_ly', []))
        L += list(them.get('can_de_y', [])) + ['', '## AI Lab: các model', '']
        if s['models']:
            for m in s['models']:
                st = {'authorized': 'sẵn sàng', 'unknown': 'chưa cài'}.get(m['auth'], 'đã cài, chưa xác nhận đăng nhập')
                L.append('- %s: %s, %d phiên đang mở' % (m['label'], st, len(m['sessions'])))
                for x in m['sessions']:
                    L.append('  - “%s”: %s%s' % (x['name'], self.sact.get(x['activity'], x['activity']), (' · PR #%s' % x['pr']) if x['pr'] else ''))
        else:
            L.append('Không lấy được danh sách model từ Agent Orchestrator.')
        return '\n'.join(L) + '\n'
