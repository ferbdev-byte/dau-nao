# -*- coding: utf-8 -*-
"""Phòng Báo Cáo: báo cáo ngày của trung tâm.

Đây là một toà có sẵn trên trang (mã `report`): trang tự vẽ nó, nên phòng này không nằm trong `server.PHONG`.
Phòng chỉ soạn chữ từ bản trạng thái máy chủ đưa cho: tên, kích thước, thời gian sửa của file. Nó không đọc nội dung file nào.
Các đoạn cần hỏi nơi khác (dòng của từng phòng ban, sổ quyết định của quản lý, điều cần để ý) do máy chủ gom sẵn rồi đưa vào `them`.
"""
import datetime
import os

from . import Phong
from .. import mien


class ThuKy(Phong):
    ma, ten, mau, nhip, co_san = 'report', 'Báo Cáo', '#d1497a', 60, True
    vai_tro = 'Phòng Báo Cáo: lập báo cáo ngày cho người điều hành'

    def __init__(self, thu_muc, kho, ten_cong_ty, human, nhay_cam, sact):
        self.thu_muc, self.kho, self.ten_cong_ty = thu_muc, kho, ten_cong_ty
        self.human, self.nhay_cam, self.sact = human, nhay_cam, sact   # cỡ file thành chữ; tên file có nhạy cảm không; chữ cho trạng thái một phiên AI

    def dau(self):
        return {'last': None, 'last_t': None, 'today': False}

    def kiem(self, truoc, now):
        """Báo cáo ngày mới nhất trong thư mục báo cáo. Báo cáo cuối của kế hoạch (Ke-hoach-*.md) không phải báo cáo ngày."""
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
            return self.dau()
        mid = datetime.datetime.combine(datetime.date.fromtimestamp(now), datetime.time()).timestamp()
        return {'last': best[0], 'last_t': best[1], 'today': best[1] >= mid}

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
