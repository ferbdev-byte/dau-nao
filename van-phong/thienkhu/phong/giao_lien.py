# -*- coding: utf-8 -*-
"""Giao Liên: canh Syncthing. Máy nào đang nối với kho, thư mục nào đang đồng bộ, thư mục nào chia sẻ sai chỗ.

Đây là một toà có sẵn trên trang (mã `sync`): trang tự vẽ nó, nên phòng này không nằm trong `server.PHONG`.
Máy chủ chỉ chạy vòng lặp: gọi `kiem`, đưa trạng thái vào `/api/state` dưới khoá `sync`, ghi các dòng `su_kien` vào nhật ký.
Phòng chỉ đọc Syncthing; nó không đổi cấu hình, không duyệt máy mới.
"""
import os
import urllib.parse

from . import Phong


class GiaoLien(Phong):
    ma, ten, mau, nhip, co_san = 'sync', 'Giao Liên', '#1fa463', 4, True
    vai_tro = 'Giao Liên: canh Syncthing, máy nào đang nối với kho và thư mục nào đang đồng bộ'
    TAT = {'running': False, 'devices': [], 'folders': [], 'syncing': 0, 'by_staff': {}, 'unsafe': []}

    def __init__(self, kho, mo):
        self.kho, self.mo = kho, mo     # mo() trả về hàm hoi(đường dẫn) → JSON của Syncthing cho một lượt hỏi thăm; ném lỗi khi Syncthing không trả lời
        self._noi = None                # tên các máy đang nối ở lượt hỏi thăm được gần nhất

    def dau(self):
        return dict(self.TAT)

    def kiem(self, truoc, now):
        try:
            hoi = self.mo()
            me = hoi('/rest/system/status')['myID']
            conns = hoi('/rest/system/connections').get('connections', {})
            devs = {d['deviceID']: (d.get('name') or d['deviceID'][:7]) for d in hoi('/rest/config/devices') if d['deviceID'] != me}
            folders = hoi('/rest/config/folders')
            out_f, by_staff, syncing, unsafe = [], {}, 0, []
            kho_l = os.path.normpath(self.kho).lower()
            repo_l = os.path.join(kho_l, '_dau-nao')
            nv = os.path.normpath(os.path.join(self.kho, 'Nhan-vien')).lower()
            for f in folders:
                try:
                    s = hoi('/rest/db/status?folder=' + urllib.parse.quote(f['id']))
                except Exception:
                    s = {}
                state_, need = s.get('state', '?'), s.get('needBytes', 0)
                if state_ in ('syncing', 'sync-preparing') or need:
                    syncing += 1
                out_f.append({'label': f.get('label') or f['id'], 'state': state_, 'need': need})
                p = os.path.normpath(f.get('path', ''))
                pl = p.lower()
                # chia sẻ cả kho, cả kho mã, hay cả thư mục Nhan-vien là chia sẻ sai chỗ: máy nhận sẽ thấy hồ sơ của mọi người
                if pl == kho_l or kho_l.startswith(pl + os.sep) or pl == repo_l or pl.startswith(repo_l + os.sep) \
                        or pl == os.path.join(kho_l, 'nhan-vien'):
                    unsafe.append(f.get('label') or f['id'])
                if p.lower().startswith(nv + os.sep):
                    staff = p[len(nv) + 1:].split(os.sep)[0].lower()
                    for d in f.get('devices', []):
                        did = d['deviceID']
                        if did in devs:
                            by_staff.setdefault(staff, []).append(
                                {'name': devs[did], 'connected': bool(conns.get(did, {}).get('connected'))})
            dl = [{'name': n, 'connected': bool(conns.get(i, {}).get('connected'))} for i, n in devs.items()]
            return {'running': True, 'devices': dl, 'folders': out_f, 'syncing': syncing, 'by_staff': by_staff, 'unsafe': unsafe}
        except Exception:
            return dict(self.TAT)

    def su_kien(self, truoc, tt, now):
        """Máy vừa nối, vừa ngắt, so với lượt hỏi thăm được gần nhất. Trả về các cặp (loại sự kiện, chữ)."""
        if not tt.get('running'):
            return []
        nay = {d['name'] for d in tt['devices'] if d['connected']}
        cu, self._noi = self._noi, nay
        if cu is None:
            return []
        return [('device_on', 'Máy ' + n + ' vừa kết nối với kho') for n in sorted(nay - cu)] \
            + [('device_off', 'Máy ' + n + ' vừa ngắt kết nối') for n in sorted(cu - nay)]

    def bao_cao(self, tt):
        if not tt.get('running'):
            return 'Đồng bộ (Giao Liên): Syncthing không chạy'
        return 'Đồng bộ (Giao Liên): Syncthing đang chạy, %d/%d máy nhân viên kết nối, %d thư mục' % (
            sum(1 for d in tt['devices'] if d['connected']), len(tt['devices']), len(tt['folders']))
