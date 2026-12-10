# -*- coding: utf-8 -*-
"""B65: giao việc trên Bàn Việc. Nói với máy chủ bằng tin `giao_*` qua kênh bàn (docs/GIAO-THUC.md mục 23); máy chủ đọc hiểu, đề xuất người
nhận và làm trọng tài, bàn chỉ chở tin. Giữ danh sách việc mới nhất cho trang (/api/state `tram.giao`).

Mất mạng: lệnh giao và bấm trên thẻ việc xếp hàng trong `_hop-thu/giao-cho-gui.json` (chỉ ở máy này, kênh không chở tệp ở gốc hộp thư),
mỗi lệnh mang một mã riêng; nối lại thì gửi theo đúng thứ tự, máy chủ thấy mã đã làm thì không làm lại. Câu máy chủ trả cho lệnh trong hàng
(ví dụ "NhanvienD đã nhận trước") giữ lại cho trang báo một lần.
"""
import json
import os
import re
import secrets
import threading
import time

import ghi_an_toan as gat

TEP = 'giao-cho-gui.json'
LOAI = ('giao_ds', 'giao_doc', 'giao_gui', 'giao_bam', 'giao_ql')   # giao_ql: B70, bảng tổng quan của màn Quản lý
GHI = ('giao_gui', 'giao_bam')                  # lệnh có tác dụng: mất mạng thì xếp hàng
NHIP = 15                                        # giây giữa hai lần hỏi danh sách
_MA = re.compile(r'^[A-Za-z0-9_-]{1,40}$')
_MA_DRIVE = re.compile(r'^[A-Za-z0-9_-]{10,100}$')
CHUA_NOI = 'Chưa nối được với công ty.'


def kenh_mac_dinh():
    try:
        import kenh
    except ImportError:
        return None
    return getattr(kenh, 'gui', None)


class GiaoViec:
    def __init__(self, thu_muc, gui='mac-dinh', gio=time.time):
        self.hop = os.path.join(thu_muc, '_hop-thu')
        self.gui = kenh_mac_dinh() if gui == 'mac-dinh' else gui
        self.gio = gio
        self.ds, self.luc, self.tra = None, 0, []
        self.ql = None                             # B70: bảng tổng quan máy chủ trả lần cuối (chỉ bàn người quản lý)
        self._lk, self._gui_lk = threading.Lock(), threading.Lock()

    # ---- hàng chờ gửi
    def cho(self):
        try:
            with open(os.path.join(self.hop, TEP), encoding='utf-8') as f:
                j = json.load(f)
        except (OSError, ValueError):
            return []
        return [x for x in j if isinstance(x, dict) and x.get('loai') in GHI and isinstance(x.get('d'), dict)] if isinstance(j, list) else []

    def _luu(self, ds):
        os.makedirs(self.hop, exist_ok=True)
        gat.ghi_json(os.path.join(self.hop, TEP), ds, ma_hoa='utf-8', ensure_ascii=False)

    def _goi(self, loai, d):
        if not self.gui:
            raise OSError(CHUA_NOI)
        r = self.gui(loai, d)                     # kenh.gui ném LoiKenh khi chưa nối
        if not isinstance(r, dict):
            raise OSError(CHUA_NOI)
        if loai in ('giao_ds', 'giao_bam') and 'cua_toi' in r:
            self.ds, self.luc = {k: v for k, v in r.items() if k not in ('msg', 'error')}, self.gio()
        if loai == 'giao_ql':
            self.ql = r if 'can' in r else None
        return r

    # ---- trang gọi
    def hoi(self, loai, d):
        """Một tin từ trang. Trả câu máy chủ trả; lệnh có tác dụng mà chưa nối được thì xếp hàng: {'cho_gui': True, 'msg'}."""
        if loai not in LOAI:
            return {'error': 'Lệnh không hợp lệ.'}
        d = dict(d) if isinstance(d, dict) else {}
        if loai in GHI and not (isinstance(d.get('id'), str) and _MA.match(d['id'])):
            d['id'] = secrets.token_hex(8)
        if loai in GHI:
            with self._lk:
                if self.cho():                    # đã có lệnh chờ: xếp sau để giữ thứ tự
                    self._luu(self.cho() + [{'loai': loai, 'd': d, 'luc': int(self.gio())}])
                    return {'cho_gui': True, 'msg': CHUA_NOI + ' Em giữ lại và tự gửi khi nối được.'}
        try:
            with self._gui_lk:
                return self._goi(loai, d)
        except Exception:
            if loai not in GHI:
                return {'error': CHUA_NOI + ' Thử lại sau ít phút.'}
            with self._lk:
                self._luu(self.cho() + [{'loai': loai, 'd': d, 'luc': int(self.gio())}])
            return {'cho_gui': True, 'msg': CHUA_NOI + ' Em giữ lại và tự gửi khi nối được.'}

    def gui_lai(self):
        """Gửi các lệnh chờ theo thứ tự; dừng ở lệnh đầu tiên còn chưa nối được. Trả số lệnh đã gửi."""
        with self._gui_lk:
            with self._lk:
                ds = self.cho()
            n = 0
            for x in ds:
                try:
                    r = self._goi(x['loai'], x['d'])
                except Exception:
                    break
                n += 1
                if r.get('error'):
                    self.tra = (self.tra + [{'luc': int(self.gio()), 'loi': str(r['error'])[:300]}])[-10:]
            if n:
                with self._lk:
                    self._luu(self.cho()[n:])
            return n

    def lam_moi(self):
        """Một lượt nền: gửi lệnh chờ rồi hỏi danh sách việc. Chưa nối được thì giữ danh sách cũ."""
        self.gui_lai()
        try:
            with self._gui_lk:
                self._goi('giao_ds', {})
                if (self.ds or {}).get('quan_ly'):
                    self._goi('giao_ql', {})
                else:
                    self.ql = None
        except Exception:
            pass

    def tep_duoc_mo(self, tep):
        """Mã Drive có nằm trong việc bàn này đang thấy không (trang chỉ mở được file đó, không mở địa chỉ tự do)."""
        if not isinstance(tep, str) or not _MA_DRIVE.match(tep) or not self.ds:
            return False
        for k in ('cua_toi', 'cung_lam', 'da_giao', 'theo_doi'):
            for v in self.ds.get(k) or []:
                if tep in [v.get('tep')] + [(v.get('ket') or {}).get('tep')] + [p.get('tep') for p in (v.get('phan') or {}).values() if isinstance(p, dict)]:
                    return True
        return False

    def xem(self):
        """Phần cho /api/state: danh sách việc máy chủ trả lần cuối, lệnh còn chờ gửi, câu trả lời của lệnh đã gửi lại."""
        cho = self.cho()
        return {'ds': self.ds, 'luc': self.luc, 'cho_gui': [{'loai': x['loai'], 'ma': x['d'].get('ma', ''), 'lenh': x['d'].get('lenh', ''),
                                                              'tieu_de': str(x['d'].get('tieu_de') or x['d'].get('noi_dung') or '')[:80],
                                                              'luc': x.get('luc', 0)} for x in cho],
                'tra': list(self.tra), 'ql': self.ql}


def vong(gv, ngu=time.sleep):
    while True:
        try:
            gv.lam_moi()
        except Exception:
            pass
        ngu(NHIP)
