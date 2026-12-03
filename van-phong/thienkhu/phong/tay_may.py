# -*- coding: utf-8 -*-
"""Phòng Tự Động: công cụ điều khiển ứng dụng trên máy host (agent-desktop).

Trung tâm chỉ xem công cụ đã cài chưa và lần gần nhất nó đọc màn hình là khi nào. Trung tâm không bao giờ chạy công cụ này.
"""
import json
import os
import re

from . import Phong


class TayMay(Phong):
    ma, ten, mau, nhip = 'screen', 'Tự Động', '#a98bff', 6
    vai_tro = 'Phòng Tự Động: điều khiển màn hình các app'
    icon = 'tay'

    def __init__(self, goi_ds=(), nha=''):
        self.goi_ds, self.nha, self._bao = list(goi_ds), nha, 0.0

    def dau(self):
        return self.kiem(None, 0)   # chỉ đọc hai file nhỏ, không cần chờ lượt đầu

    def kiem(self, truoc, now):
        ver = None
        for p in self.goi_ds:
            try:
                with open(p, encoding='utf-8') as f:
                    ver = re.sub(r'[^0-9A-Za-z.\-]', '', str(json.load(f).get('version', '')))[:20]
                break
            except Exception:
                continue
        if ver is None:
            return {'installed': False, 'version': '', 'last': None}
        try:
            last = os.path.getmtime(os.path.join(self.nha, 'latest_snapshot_id'))
        except OSError:
            last = None
        return {'installed': True, 'version': ver, 'last': last}

    def su_kien(self, truoc, tt, now):
        # mỗi lần phòng Tự Động đọc màn hình đều để lại dấu trong nhật ký, nhưng không quá một dòng mỗi mười phút
        cu = (truoc or {}).get('last')
        if tt.get('last') and cu and tt['last'] > cu + 1 and now - self._bao > 600:
            self._bao = now
            return ['Phòng Tự Động vừa đọc màn hình một ứng dụng trên máy host']
        return []

    def the(self, tt, now):
        if not tt.get('installed'):
            return {'st': 'off', 'off': True, 'pill': 'Chưa cài', 'text': 'Chưa cài công cụ điều khiển ứng dụng',
                    'detail': 'Chưa thấy agent-desktop trên máy host. Khi chưa có, điều khiển màn hình chỉ chạy theo lệnh trong chat Claude và trang này không đo được.'}
        last = tt.get('last')
        if last:
            g = max(0, now - last)
            luc = 'vừa xong' if g < 90 else '%d phút trước' % (g // 60) if g < 3600 else '%d giờ trước' % (g // 3600) if g < 86400 else '%d ngày trước' % (g // 86400)
        return {'st': 'ready', 'off': False, 'pill': '', 'text': 'Vừa đọc màn hình một ứng dụng' if last and now - last < 300 else 'Chờ lệnh',
                'detail': 'Công cụ điều khiển ứng dụng (agent-desktop %s) đã cài trên máy host: đọc và bấm ứng dụng qua cây trợ năng của Windows, không cần chụp màn hình. %s Chỉ phiên do anh giao việc mới được dùng; Bàn Việc và khung hỏi đáp không có công cụ này.'
                          % (tt.get('version', ''), ('Lần gần nhất đọc màn hình: %s.' % luc) if last else 'Chưa dùng lần nào.')}
