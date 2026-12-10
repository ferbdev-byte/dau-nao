# -*- coding: utf-8 -*-
"""B73: nhắn tin trên Bàn Việc. Bàn không bao giờ nói thẳng với bàn khác: mọi tin qua máy chủ (docs/GIAO-THUC.md mục 24), chỉ chữ.

Không mất, không lặp: tin gõ xong được ghi ngay thành phiếu `_hop-thu/tin-gui/<mili giây>-<mã>.json` ({v, loai, d, luc}) rồi mới gửi.
- Kênh bàn (mạng nội bộ) nối được: gửi các phiếu theo thứ tự ghi; máy chủ trả số của tin thì bỏ phiếu.
- Không nối được: phiếu theo đồng bộ tới máy chủ; máy chủ trả lời trong `_hop-thu/tin-nhan.json` ({v, ds, tra, luc}), bàn thấy trả lời thì bỏ phiếu.
Phiếu có thể tới máy chủ bằng cả hai đường: máy chủ nhận ra mã tin đã có nên vẫn là một tin. Máy chủ từ chối hẳn (`tu_choi`, hay câu lỗi
trong `tra`) thì bàn bỏ phiếu và giữ tin trong mục hỏng kèm lý do cho người gõ; lỗi không đánh dấu là lỗi tạm, phiếu ở lại chờ lượt sau.
"""
import json
import os
import re
import secrets
import threading
import time

import ghi_an_toan as gat
from giao_viec import kenh_mac_dinh

GUI, NHAN = 'tin-gui', 'tin-nhan.json'
PHIEU = ('tin_gui', 'tin_doc')
CHU_DAI = 1000                                   # ký tự một tin khi máy chủ chưa cho biết giới hạn
NHIP = 6                                         # giây giữa hai lượt nền
TOI_DA = 3000000                                 # byte: tệp máy chủ đẩy về lớn hơn thì bỏ
_ID = re.compile(r'^[A-Za-z0-9_-]{8,40}$')
_PHIEU = re.compile(r'^(\d{13})-([A-Za-z0-9_-]{1,40})\.json$')
CHUA_GHI = 'Máy này chưa ghi được tin vào hộp thư. Thử lại sau ít phút.'


def _so(x):
    return x if isinstance(x, int) and not isinstance(x, bool) else 0


def _sach(ds):
    """Bản máy chủ gửi về, bỏ phần sai dạng (tệp hỏng dở, máy chủ bản khác): trang và tom() khỏi phải dò từng khoá."""
    hoi = [dict(h, tin=[t for t in h['tin'] if isinstance(t, dict) and _so(t.get('so')) and isinstance(t.get('chu'), str)], doc=_so(h.get('doc')))
           for h in (ds.get('hoi') if isinstance(ds.get('hoi'), list) else [])
           if isinstance(h, dict) and isinstance(h.get('ma'), str) and isinstance(h.get('tin'), list)]
    return dict(ds, hoi=hoi, nguoi=[p for p in (ds.get('nguoi') if isinstance(ds.get('nguoi'), list) else []) if isinstance(p, dict) and isinstance(p.get('ten'), str)])


def _lon(ds):
    return max([t['so'] for h in (ds or {}).get('hoi') or [] for t in h['tin']] or [0])


def _hoi(d):
    """Mã cuộc trò chuyện (như máy chủ gửi về) của một tin sắp gửi."""
    return 'n:%s' % d['den'] if d.get('den') else 'v:%s' % d['viec'] if d.get('viec') else 'c'


class TinNhan:
    def __init__(self, thu_muc, gui='mac-dinh', gio=time.time):
        self.hop = os.path.join(thu_muc, '_hop-thu')
        self.gui = kenh_mac_dinh() if gui == 'mac-dinh' else gui
        self.gio = gio
        self.ds, self.luc, self.kenh = None, 0, 'chua-noi'      # bản máy chủ gửi lần cuối, lúc (giờ máy chủ), đường đang dùng (lan | hop-thu | chua-noi)
        self.hong = []                                          # tin máy chủ từ chối: [{id, hoi, chu, loi, luc}], giữ tới khi người gõ bỏ
        self.moc = {}                                           # mốc đã xem người dùng vừa bấm, chưa chắc máy chủ đã ghi: chấm số tắt ngay
        self._ms, self._hoi_luc = 0, 0
        self._lk, self._gui_lk = threading.RLock(), threading.Lock()

    # ---- phiếu trong hộp thư
    def _ke(self):
        """[(tên tệp, nội dung)] các phiếu còn trong tin-gui, theo thứ tự ghi."""
        d = os.path.join(self.hop, GUI)
        try:
            ten = sorted(f for f in os.listdir(d) if _PHIEU.match(f))
        except OSError:
            return []
        ra = []
        for f in ten:
            try:
                with open(os.path.join(d, f), encoding='utf-8') as fh:
                    j = json.load(fh)
            except (OSError, ValueError):
                continue
            if isinstance(j, dict) and j.get('loai') in PHIEU and isinstance(j.get('d'), dict):
                ra.append((f, j))
        return ra

    def _viet(self, loai, d, ma):
        os.makedirs(os.path.join(self.hop, GUI), exist_ok=True)
        ms = max([int(self.gio() * 1000), self._ms + 1] + [int(f[:13]) + 1 for f, _ in self._ke()])
        self._ms = ms
        gat.ghi_json(os.path.join(self.hop, GUI, '%013d-%s.json' % (ms, ma)), {'v': 1, 'loai': loai, 'd': d, 'luc': int(self.gio())},
                     ma_hoa='utf-8', ensure_ascii=False)

    def _bo(self, f):
        try:
            os.remove(os.path.join(self.hop, GUI, f))
        except OSError:
            pass

    def _xong(self, f, j, r):
        """Máy chủ đã trả lời phiếu này (nhận, hay từ chối hẳn): ghi lý do nếu là tin bị từ chối, rồi bỏ phiếu."""
        if r.get('error') and j['loai'] == 'tin_gui':
            d = j['d']
            self.hong = (self.hong + [{'id': d.get('id'), 'hoi': _hoi(d), 'chu': d.get('chu'), 'loi': str(r['error'])[:300], 'luc': int(self.gio())}])[-20:]
        self._bo(f)

    def _dat(self, ds, luc):
        ds = _sach(ds)
        for h in ds['hoi']:
            h['doc'] = max(h['doc'], self.moc.get(h['ma'], 0))
        self.ds, self.luc = ds, luc

    def nap_hop(self):
        """Đọc tin-nhan.json máy chủ đẩy về: nhận trả lời cho các phiếu đang chờ. Trả nội dung tệp hay None."""
        p = os.path.join(self.hop, NHAN)
        try:
            if os.path.getsize(p) > TOI_DA:
                return None
            with open(p, encoding='utf-8') as f:
                j = json.load(f)
        except (OSError, ValueError):
            return None
        if not isinstance(j, dict):
            return None
        tra = j.get('tra') if isinstance(j.get('tra'), dict) else {}
        for f, x in self._ke() if tra else []:
            if isinstance(tra.get(f[:-5]), dict):
                self._xong(f, x, tra[f[:-5]])
        return j

    def doc_ds(self):
        """Bản máy chủ đẩy qua hộp thư (khi kênh bàn không nối được). Không lùi về bản cũ hơn bản đang có."""
        j = self.nap_hop()
        if not j or not isinstance(j.get('ds'), dict):
            self.kenh = 'chua-noi'
            return
        ds, luc = _sach(j['ds']), _so(j.get('luc'))
        if (luc, _lon(ds)) >= (self.luc, _lon(self.ds)):
            self._dat(ds, luc)
        self.kenh = 'hop-thu'

    # ---- kênh bàn
    def _goi(self, loai, d):
        if not self.gui:
            raise OSError('Chưa nối được với công ty.')
        r = self.gui(loai, d)                     # kenh.gui ném LoiKenh khi chưa nối
        if not isinstance(r, dict):
            raise OSError('Chưa nối được với công ty.')
        if 'error' not in r and 'bat' in r:       # mọi câu trả lời không lỗi đều kèm bản mới nhất
            with self._lk:
                self._dat({k: v for k, v in r.items() if k != 'so'}, _so(r.get('luc')))
                self.kenh = 'lan'
        return r

    def gui_lai(self):
        """Gửi các phiếu còn chờ qua kênh bàn, theo thứ tự ghi; dừng ở phiếu đầu tiên chưa gửi được. Trả số phiếu đã xong."""
        with self._gui_lk:
            n = 0
            for f, j in self._ke():
                try:
                    r = self._goi(j['loai'], j['d'])
                except Exception:
                    break
                if r.get('error') and not r.get('tu_choi'):
                    break                         # lỗi tạm (gửi nhanh quá, máy chủ bản cũ): giữ phiếu, giữ thứ tự
                with self._lk:
                    self._xong(f, j, r)
                n += 1
            return n

    def lam_moi(self):
        """Một lượt nền: nhận trả lời phiếu, gửi phiếu chờ, rồi lấy bản mới nhất qua kênh bàn; không được thì lấy bản trong hộp thư."""
        with self._lk:
            self.nap_hop()
        self.gui_lai()
        try:
            with self._gui_lk:
                if 'error' not in self._goi('tin_ds', {}):
                    return
        except Exception:
            pass
        with self._lk:
            self.doc_ds()

    # ---- trang gọi
    def hoi(self, loai, d):
        """Một lệnh từ trang: tin_ds (lấy bản mới), tin_gui, tin_doc, bo (bỏ một tin hỏng). Trả xem(), hay {'error'}."""
        d = d if isinstance(d, dict) else {}
        r = {}
        if loai == 'tin_gui':
            r = self._gui_tin(d)
        elif loai == 'tin_doc':
            r = self._da_doc(d)
        elif loai == 'bo':
            with self._lk:
                self.hong = [x for x in self.hong if x['id'] != d.get('id')]
        elif loai == 'tin_ds':
            if not 0 <= self.gio() - self._hoi_luc < 2:        # trang hỏi dồn dập thì không gọi máy chủ mỗi lần
                self._hoi_luc = self.gio()
                self.lam_moi()
        else:
            return {'error': 'Lệnh không hợp lệ.'}
        return r if r.get('error') else dict(self.xem(), **r)

    def _gui_tin(self, d):
        chu = d['chu'].strip() if isinstance(d.get('chu'), str) else ''
        dai = _so((self.ds or {}).get('chu_dai')) or CHU_DAI
        if not chu:
            return {'error': 'Tin nhắn còn trống.'}
        if len(chu) > dai:
            return {'error': 'Tin nhắn dài quá %s ký tự. Chia làm hai tin.' % '{:,}'.format(dai).replace(',', '.')}
        x = {k: d[k] for k in ('den', 'viec', 'chung', 'nhom') if d.get(k)}
        if len([k for k in ('den', 'viec', 'chung') if k in x]) != 1 or any(not isinstance(x.get(k, ''), str) or len(x.get(k, '')) > 200 for k in ('den', 'viec')):
            return {'error': 'Chưa rõ tin này gửi cho ai.'}
        x.update(chu=chu, id=d['id'] if isinstance(d.get('id'), str) and _ID.match(d['id']) else secrets.token_hex(8))
        try:
            with self._lk:
                self._viet('tin_gui', x, x['id'])
        except OSError:
            return {'error': CHUA_GHI}
        self.gui_lai()
        return {'id': x['id']}

    def _da_doc(self, d):
        hoi, so = d.get('hoi'), _so(d.get('so'))
        if not isinstance(hoi, str) or not 0 < len(hoi) <= 200 or so < 1:
            return {'error': 'Lệnh không hợp lệ.'}
        try:
            with self._lk:
                self.moc[hoi] = max(so, self.moc.get(hoi, 0))
                if self.ds:
                    self._dat(self.ds, self.luc)
                for f, j in self._ke():           # mốc mới thay mốc cũ còn chờ của cùng cuộc trò chuyện
                    if j['loai'] == 'tin_doc' and j['d'].get('hoi') == hoi:
                        self._bo(f)
                self._viet('tin_doc', {'hoi': hoi, 'so': self.moc[hoi]}, 'doc' + secrets.token_hex(6))
        except OSError:
            return {}                             # mốc đã xem không ghi được thì lần mở sau gửi lại
        self.gui_lai()
        return {}

    def xem(self):
        """Cho trang: bản máy chủ gửi lần cuối, tin còn chờ gửi (đang gửi...), tin bị từ chối kèm lý do, đường đang dùng."""
        with self._lk:
            da = {t.get('id') for h in (self.ds or {}).get('hoi') or [] for t in h['tin']}
            cho = [{'id': j['d'].get('id'), 'hoi': _hoi(j['d']), 'chu': j['d'].get('chu'), 'luc': j.get('luc', 0)}
                   for _, j in self._ke() if j['loai'] == 'tin_gui' and j['d'].get('id') not in da]
            return {'ds': self.ds, 'cho': cho, 'hong': list(self.hong), 'kenh': self.kenh, 'luc': self.luc}

    def tom(self):
        """Cho /api/state và khay: số tin chưa đọc và tin mới nhất chưa đọc ({so, tu, hoi}). Không có chữ của tin."""
        ds = self.ds or {}
        chua, moi = 0, None
        for h in ds.get('hoi') or []:
            for t in h['tin']:
                if t.get('tu') != ds.get('ten') and t['so'] > h['doc']:
                    chua += 1
                    if not moi or t['so'] > moi['so']:
                        moi = {'so': t['so'], 'tu': str(t.get('tu') or '')[:60], 'hoi': h['ma']}
        return {'chua': chua, 'moi': moi}


def vong(tn, ngu=time.sleep):
    while True:
        try:
            tn.lam_moi()
        except Exception:
            pass
        ngu(NHIP)
