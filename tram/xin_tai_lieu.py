# -*- coding: utf-8 -*-
"""B80: xin xem tài liệu thuộc tầm người khác, trên Bàn Việc (docs/GIAO-THUC.md mục 26). Bàn chỉ chở: máy chủ tìm, quyết ai duyệt được, giữ sổ.

File chỉ đi qua Google Drive. Bàn Việc không có Google OAuth và không đổi quyền chia sẻ: người giữ bấm Mở hộp chia sẻ thì máy mở file trên
Drive bằng trình duyệt của chính họ và chép sẵn Gmail người xin vào bộ nhớ tạm; họ tự bấm Chia sẻ, dán Gmail, chọn Người xem.

Mỗi lệnh đi kênh bàn (mạng nội bộ) trước. Không nối được thì ghi phiếu `_hop-thu/xin-tl-gui/<mili giây>-<mã>.json` ({v, loai, d, luc}) cho
đồng bộ chở tới máy chủ; máy chủ trả lời trong `_hop-thu/xin-tl.json` ({v, ds, tra, luc}). Trang thấy câu trả lời qua xem()."""
import json
import os
import re
import secrets
import subprocess
import threading
import time
import webbrowser

import ghi_an_toan as gat
from giao_viec import kenh_mac_dinh

GUI, NHAN = 'xin-tl-gui', 'xin-tl.json'
LOAI = ('xin_ds', 'xin_tim', 'xin_gui', 'xin_bam')
NHIP = 15
TOI_DA = 1500000
_PHIEU = re.compile(r'^(\d{13})-([a-z0-9]{1,40})\.json$')
_TEP = re.compile(r'^[A-Za-z0-9_\-]{10,100}$')
_GMAIL = re.compile(r'^[a-z0-9.]{3,40}@[a-z0-9.\-]{3,60}$')
CHUA_GHI = 'Máy này chưa ghi được yêu cầu vào hộp thư. Thử lại sau ít phút.'


def _drive(tep):
    return 'https://drive.google.com/file/d/%s/view' % tep


def chep(chu):
    """Chép một Gmail (chữ ASCII) vào bộ nhớ tạm của Windows bằng clip.exe có sẵn. Không được thì thôi: trang vẫn bày Gmail để chép tay."""
    try:
        subprocess.run(['clip'], input=chu.encode('ascii'), timeout=5, check=False, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        return True
    except (OSError, ValueError, subprocess.SubprocessError):
        return False


class XinTaiLieu:
    def __init__(self, thu_muc, gui='mac-dinh', gio=time.time, mo=webbrowser.open, chep=chep):
        self.hop = os.path.join(thu_muc, '_hop-thu')
        self.gui = kenh_mac_dinh() if gui == 'mac-dinh' else gui
        self.gio, self.mo, self.chep = gio, mo, chep
        self.ds, self.luc, self.kenh = None, 0, 'chua-noi'
        self.tra = {}                                      # mã phiếu -> câu trả lời máy chủ (tìm, xin, bấm) đã nhận qua hộp thư
        self._ms = 0
        self._lk = threading.RLock()

    # ---- hộp thư
    def _ke(self):
        d = os.path.join(self.hop, GUI)
        try:
            return sorted(f for f in os.listdir(d) if _PHIEU.match(f))
        except OSError:
            return []

    def _viet(self, loai, d):
        os.makedirs(os.path.join(self.hop, GUI), exist_ok=True)
        ms = max([int(self.gio() * 1000), self._ms + 1] + [int(f[:13]) + 1 for f in self._ke()])
        self._ms = ms
        ten = '%013d-%s' % (ms, secrets.token_hex(4))
        gat.ghi_json(os.path.join(self.hop, GUI, ten + '.json'), {'v': 1, 'loai': loai, 'd': d, 'luc': int(self.gio())}, ma_hoa='utf-8', ensure_ascii=False)
        return ten

    def nap_hop(self):
        """Đọc xin-tl.json máy chủ đẩy về: bản mới nhất và câu trả lời cho phiếu; phiếu đã có trả lời thì bỏ."""
        p = os.path.join(self.hop, NHAN)
        try:
            if os.path.getsize(p) > TOI_DA:
                return
            with open(p, encoding='utf-8') as f:
                j = json.load(f)
        except (OSError, ValueError):
            return
        if not isinstance(j, dict):
            return
        luc = j.get('luc') if isinstance(j.get('luc'), int) and not isinstance(j.get('luc'), bool) else 0
        with self._lk:
            if isinstance(j.get('ds'), dict) and luc >= self.luc:
                self.ds, self.luc = j['ds'], luc
                if self.kenh != 'lan':
                    self.kenh = 'hop-thu'
            tra = j.get('tra') if isinstance(j.get('tra'), dict) else {}
            for f in self._ke():
                if isinstance(tra.get(f[:-5]), dict):
                    self.tra[f[:-5]] = tra[f[:-5]]
                    try:
                        os.remove(os.path.join(self.hop, GUI, f))
                    except OSError:
                        pass
            self.tra = dict(list(self.tra.items())[-30:])

    # ---- kênh bàn
    def _goi(self, loai, d):
        if not self.gui:
            raise OSError('Chưa nối được với công ty.')
        r = self.gui(loai, d)
        if not isinstance(r, dict):
            raise OSError('Chưa nối được với công ty.')
        if 'error' not in r and 'bo_phan' in r:
            with self._lk:
                self.ds, self.luc, self.kenh = {k: v for k, v in r.items() if k not in ('ma', 'tt', 'gop')}, int(self.gio()), 'lan'
        return r

    def lam(self, loai, d):
        """Một lệnh tới máy chủ: kênh bàn trước; không nối được thì ghi phiếu và trả {'phieu': mã phiếu} (trang chờ câu trả lời trong xem())."""
        if loai not in LOAI:
            return {'error': 'Lệnh không hợp lệ.'}
        try:
            r = self._goi(loai, d)
            if 'error' not in r or r.get('tu_choi'):
                return r
        except Exception:
            pass
        if loai == 'xin_ds':
            self.nap_hop()
            return {}
        try:
            with self._lk:
                return {'phieu': self._viet(loai, d)}
        except OSError:
            return {'error': CHUA_GHI}

    def lam_moi(self):
        self.nap_hop()
        try:
            self._goi('xin_ds', {})
        except Exception:
            pass

    # ---- trang gọi
    def hoi(self, lenh, b):
        """Lệnh từ trang: ds, tim {q, bp}, gui {k, ly}, bam {ma, q, ly}, mo {ma} (mở file trên Drive), chep {ma} (chép Gmail người xin)."""
        b = b if isinstance(b, dict) else {}
        if lenh == 'ds':
            self.lam_moi()
            return {}
        if lenh == 'tim':
            return self.lam('xin_tim', {'q': str(b.get('q') or '')[:120], 'bp': str(b.get('bp') or '')[:24]})
        if lenh == 'gui':
            ly = ' '.join(str(b.get('ly') or '').split())[:200]
            if len(ly) < 3:
                return {'error': 'Ghi lý do xin xem (một dòng, ít nhất 3 chữ).'}
            return self.lam('xin_gui', {'k': str(b.get('k') or '')[:24], 'ly': ly})
        if lenh == 'bam':
            if b.get('q') not in ('dong-y', 'tu-choi', 'da-chia', 'da-go', 'huy'):
                return {'error': 'Lệnh không hợp lệ.'}
            return self.lam('xin_bam', {'ma': str(b.get('ma') or '')[:40], 'q': b['q'], 'ly': ' '.join(str(b.get('ly') or '').split())[:200]})
        if lenh in ('mo', 'chep'):
            x = self._muc(b.get('ma'), lenh)
            if not x:
                return {'error': 'Tài liệu này chưa mở được: chờ người giữ chia sẻ, hay yêu cầu đã hết hạn.'}
            if lenh == 'mo':
                self.mo(_drive(x['tep']))
            return {'gmail': x['gmail'], 'da_chep': bool(x['gmail']) and lenh == 'chep' and bool(self.chep(x['gmail']))}
        return {'error': 'Lệnh không hợp lệ.'}

    def _muc(self, ma, lenh):
        """Yêu cầu có mã Drive máy chủ đã ghi cho bàn này: của tôi đã được đồng ý (chỉ mở), hay tôi giữ và cần chia sẻ hoặc gỡ chia sẻ."""
        ds = self.ds or {}
        for k in (['cua_toi'] if lenh == 'mo' else []) + ['can_chia', 'can_go']:
            for x in ds.get(k) or []:
                if isinstance(x, dict) and x.get('ma') == ma and isinstance(x.get('tep'), str) and _TEP.match(x['tep']):
                    g = x.get('gmail') if isinstance(x.get('gmail'), str) and _GMAIL.match(x['gmail']) else ''
                    return dict(x, gmail=g)
        return None

    def xem(self):
        with self._lk:
            return {'ds': self.ds, 'tra': dict(self.tra), 'cho': [f[:-5] for f in self._ke()], 'kenh': self.kenh}

    def tom(self):
        """Cho /api/state: số yêu cầu chờ mình duyệt, cần mình chia sẻ hay gỡ, và trạng thái các yêu cầu của mình. Không có tên hồ sơ."""
        ds = self.ds or {}
        return {'duyet': sum(1 for x in ds.get('can_duyet') or [] if isinstance(x, dict) and x.get('tt') == 'cho'),
                'chia': len(ds.get('can_chia') or []), 'go': len(ds.get('can_go') or []),
                'cua': [[x.get('ma'), x.get('tt')] for x in (ds.get('cua_toi') or [])[:20] if isinstance(x, dict)]}


def vong(x, ngu=time.sleep):
    while True:
        try:
            x.lam_moi()
        except Exception:
            pass
        ngu(NHIP)
