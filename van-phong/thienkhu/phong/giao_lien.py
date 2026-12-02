# -*- coding: utf-8 -*-
"""Phòng Đồng Bộ: canh Syncthing. Máy nào đang nối với kho, thư mục nào đang đồng bộ, thư mục nào chia sẻ sai chỗ.

Đây là một toà có sẵn trên trang (mã `sync`): trang vẽ nó ở lô cố định, nên phòng này không nằm trong `server.PHONG`.
Vòng lặp chung của phòng ban chạy nó: gọi `kiem`, đưa trạng thái vào `/api/state` dưới khoá `sync` và thẻ dưới khoá `toa`,
ghi các dòng `su_kien` vào nhật ký với đúng loại sự kiện trang vẫn dùng (máy vừa nối, vừa ngắt).
Phòng chỉ đọc Syncthing, trừ một việc (người điều hành đồng ý ngày 17/11/2026): thư mục nhân viên nào trên máy chủ chưa giữ bản cũ thì phòng bật
giữ bản cũ 90 ngày (file bị xoá hay bị ghi đè từ máy nhân viên được máy chủ cất vào .stversions), và nếu thư mục đó chưa có danh sách bỏ qua
thì thêm danh sách bỏ qua file tạm của Office, để bản cũ không thành rác. Phòng không duyệt máy mới, không đổi gì khác.
"""
import datetime
import os
import re
import time
import urllib.parse

from . import VUA, Phong


GIU_BAN_CU = {'type': 'staggered', 'params': {'maxAge': str(90 * 86400)}, 'cleanupIntervalS': 3600, 'fsPath': '', 'fsType': 'basic'}
BO_QUA = ['~$*', '*.tmp', 'Thumbs.db', 'desktop.ini']     # file khoá tạm của Office và file hệ thống của Windows
THU_LAI = 600       # giây giữa hai lần thử bật giữ bản cũ cho cùng một thư mục, khi lần trước hỏng


_GIO = re.compile(r'(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.\d+)?(Z|[+-]\d\d:\d\d)?$')


def doc_gio(s):
    """Giờ kiểu Syncthing (2026-11-19T10:31:22.123456789+07:00) ra giây. 0 khi không có, không đọc được, hay là năm 1970 (chưa thấy bao giờ)."""
    m = _GIO.match(str(s or ''))
    if not m:
        return 0
    try:
        t = datetime.datetime.fromisoformat(m.group(1) + ('+00:00' if m.group(2) in (None, 'Z') else m.group(2))).timestamp()
    except ValueError:
        return 0
    return int(t) if t > 365 * 86400 else 0


class GiaoLien(Phong):
    ma, ten, mau, nhip, co_san = 'sync', 'Đồng Bộ', '#1fa463', 4, True
    vai_tro = 'Phòng Đồng Bộ: canh Syncthing, máy nào đang nối với kho và thư mục nào đang đồng bộ'
    icon = 'dong_bo'
    TAT = {'running': False, 'devices': [], 'folders': [], 'syncing': 0, 'by_staff': {}, 'unsafe': [], 'thieu_giu': [], 'chung_kieu': None}

    def __init__(self, kho, mo, sua=None, bao=None, bao_loi=None):
        self.kho, self.mo = kho, mo     # mo() trả về hàm hoi(đường dẫn) → JSON của Syncthing cho một lượt hỏi thăm; ném lỗi khi Syncthing không trả lời
        # sua(đường dẫn, body, method) gọi API Syncthing để đổi cấu hình; None thì phòng chỉ đọc. bao(loại, chữ) ghi nhật ký; bao_loi() ghi lỗi
        self.sua, self.bao, self.bao_loi = sua, bao or (lambda loai, chu: None), bao_loi or (lambda: None)
        self._noi = None                # tên các máy đang nối ở lượt hỏi thăm được gần nhất
        self._thu = {}                  # mã thư mục -> lúc thử bật giữ bản cũ gần nhất

    def dau(self):
        return dict(self.TAT)

    def kiem(self, truoc, now):
        try:
            hoi = self.mo()
            me = hoi('/rest/system/status')['myID']
            conns = hoi('/rest/system/connections').get('connections', {})
            try:
                thay = hoi('/rest/stats/device') or {}       # lần cuối máy chủ thấy từng máy (bản 59: mỗi máy một lần liên lạc cuối)
            except Exception:
                thay = {}

            def lien_lac(did):
                return int(now) if conns.get(did, {}).get('connected') else doc_gio((thay.get(did) or {}).get('lastSeen'))
            devs = {d['deviceID']: (d.get('name') or d['deviceID'][:7]) for d in hoi('/rest/config/devices') if d['deviceID'] != me}
            folders = hoi('/rest/config/folders')
            out_f, by_staff, syncing, unsafe, thieu_giu, chung_kieu = [], {}, 0, [], [], None
            kho_l = os.path.normpath(self.kho).lower()
            chung_l = os.path.join(kho_l, 'chung')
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
                if pl == chung_l:               # kiểu thư mục Chung (B26): chỉ chữ thường a-z, tối đa 20 ký tự lên trạng thái
                    chung_kieu = re.sub(r'[^a-z]', '', str(f.get('type') or '').lower())[:20] or None
                if p.lower().startswith(nv + os.sep):
                    if f.get('type') in ('sendreceive', 'receiveonly') and not (f.get('versioning') or {}).get('type'):
                        thieu_giu.append({'id': f['id'], 'nhan': f.get('label') or f['id']})     # file xoá từ máy nhân viên sẽ mất hẳn trên máy chủ
                    staff = p[len(nv) + 1:].split(os.sep)[0].lower()
                    for d in f.get('devices', []):
                        did = d['deviceID']
                        if did in devs:
                            by_staff.setdefault(staff, []).append(
                                {'name': devs[did], 'connected': bool(conns.get(did, {}).get('connected')), 'lien_lac': lien_lac(did)})
            dl = [{'name': n, 'connected': bool(conns.get(i, {}).get('connected'))} for i, n in devs.items()]
            return {'running': True, 'devices': dl, 'folders': out_f, 'syncing': syncing, 'by_staff': by_staff, 'unsafe': unsafe, 'thieu_giu': thieu_giu,
                    'chung_kieu': chung_kieu}
        except Exception:
            return dict(self.TAT)

    def can_de_y(self, tt, now):
        """Thư mục Chung trên máy chủ chưa ở kiểu "chỉ gửi": bàn nào cũng ghi được vào Chung, kể cả bản Bàn Việc mọi bàn tải (B26, FR-022).
        Máy chủ chỉ nêu, không tự đổi cấu hình Syncthing."""
        k = tt.get('chung_kieu')
        if not tt.get('running') or not k or k == 'sendonly':
            return []
        return [{'muc': VUA, 'ma': 'chung-chua-chi-gui',
                 'text': 'Thư mục Chung trên máy chủ chưa ở kiểu "chỉ gửi" trong Syncthing (đang là %s): bàn nào cũng ghi được vào Chung, '
                         'kể cả bản Bàn Việc mọi bàn tải về.' % k,
                 'goi_y': 'Mở Syncthing trên máy chủ, sửa thư mục Chung, thẻ Nâng cao, Kiểu thư mục: Chỉ gửi (Send Only), rồi Lưu. '
                          'Máy chủ không tự đổi cấu hình Syncthing. Xem docs\\SO-TAY-SU-CO.md, mục Phát hành thử theo bàn.'}]

    def the(self, tt, now):
        dv = tt.get('devices') or []
        noi = sum(1 for d in dv if d.get('connected'))
        if not tt.get('running'):
            return {'st': 'off', 'off': True, 'text': 'Syncthing không chạy', 'detail': 'Không gọi được Syncthing trên máy host. Mở Syncthing để đồng bộ chạy lại.'}
        if tt.get('unsafe'):
            return {'st': 'wait', 'off': False, 'text': 'NGUY HIỂM: đang chia sẻ nhầm cả kho hoặc mã',
                    'detail': 'Thư mục Syncthing “%s” chia sẻ cả kho, cả Nhan-vien hoặc mã của trung tâm. Máy nhân viên có thể sửa được mã máy chủ. '
                              'Chỉ chia sẻ từng thư mục Nhan-vien\\<Tên> và Chung\\<Phòng-ban>.' % ', '.join(tt['unsafe'])}
        chu = ('Đang đồng bộ %d thư mục' % tt['syncing']) if tt.get('syncing') else ('%d/%d máy nhân viên đang kết nối' % (noi, len(dv))) if dv \
            else 'Syncthing chạy, chưa ghép máy nhân viên nào'
        return {'st': 'ready' if noi else 'wait', 'off': False, 'text': chu,
                'detail': 'Syncthing đang chạy với %d thư mục đồng bộ, %d/%d máy nhân viên kết nối.%s' % (
                    len(tt.get('folders') or []), noi, len(dv), '' if dv else ' Cần Device ID của một máy nhân viên để ghép.')}

    def hen(self, tt, now):
        """Thư mục nhân viên chưa giữ bản cũ thì bật ngay ở lượt hỏi thăm này (hỏng thì mười phút sau thử lại)."""
        if self.sua and any(now - self._thu.get(x['id'], 0) > THU_LAI for x in tt.get('thieu_giu') or []):
            return ['giu-ban-cu']
        return []

    def lam(self, lenh, tt, gia_tri=''):
        if lenh != 'giu-ban-cu' or not self.sua:
            return Phong.lam(self, lenh, tt, gia_tri)
        xong, now = [], time.time()
        for x in tt.get('thieu_giu') or []:
            if now - self._thu.get(x['id'], 0) <= THU_LAI:
                continue
            self._thu[x['id']] = now
            ma = urllib.parse.quote(x['id'], safe='')
            try:
                self.sua('/rest/config/folders/' + ma, {'versioning': dict(GIU_BAN_CU)}, 'PATCH')
                if not (self.mo()('/rest/db/ignores?folder=' + ma) or {}).get('ignore'):      # đã có danh sách bỏ qua thì để nguyên
                    self.sua('/rest/db/ignores?folder=' + ma, {'ignore': list(BO_QUA)}, 'POST')
            except Exception:
                self.bao_loi()
                continue
            xong.append(x['nhan'])
            self.bao('device_giu', 'Phòng Đồng Bộ bật giữ bản cũ 90 ngày cho thư mục %s: file bị xoá hay bị ghi đè từ máy nhân viên '
                                   'được máy chủ giữ lại trong .stversions' % x['nhan'])
        return {'msg': 'Đã bật giữ bản cũ cho ' + ', '.join(xong) + '.'} if xong else {'error': 'Chưa bật được giữ bản cũ.'}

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
            return 'Đồng bộ: Syncthing không chạy'
        return 'Đồng bộ: Syncthing đang chạy, %d/%d máy nhân viên kết nối, %d thư mục' % (
            sum(1 for d in tt['devices'] if d['connected']), len(tt['devices']), len(tt['folders']))
