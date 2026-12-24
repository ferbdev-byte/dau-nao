# -*- coding: utf-8 -*-
"""B65: giao việc trên Bàn Việc. Nói với máy chủ bằng tin `giao_*` (docs/GIAO-THUC.md mục 23); máy chủ đọc hiểu, đề xuất người
nhận và làm trọng tài, bàn chỉ chở tin. Giữ danh sách việc mới nhất cho trang (/api/state `tram.giao`).

B71: mạng nào cũng phải chạy. Kênh bàn (mạng nội bộ, B44) nối được thì dùng nó (nhanh). Không nối được thì đi hộp thư đồng bộ:
- lệnh ghi một phiếu `_hop-thu/giao-hoi/<mili giây>-<mã>.json` ({v, loai, d, luc}); tên xếp theo lúc ghi nên giữ đúng thứ tự;
- máy chủ xử lý phiếu bằng đúng hàm kênh của mình, rồi đẩy `_hop-thu/giao-ds.json` ({v, ds, tra: {tên phiếu: trả lời}, luc}) và, cho
  bàn người quản lý, `_hop-thu/giao-ql.json` ({v, ql, luc}). Bàn đọc trả lời, bỏ phiếu đã có trả lời (phiếu là tệp của chính bàn này).
Còn phiếu lệnh chưa có trả lời thì lệnh mới cũng xếp sau thành phiếu; kênh bàn nối lại thì gửi phiếu theo thứ tự qua kênh, máy chủ thấy mã
đã làm thì không làm lại. Câu máy chủ trả cho lệnh đi chậm (ví dụ "Nhân viên D đã nhận trước") giữ lại cho trang báo một lần.
"""
import hashlib
import json
import os
import re
import secrets
import threading
import time

import ghi_an_toan as gat

HOI, DS_TEP, QL_TEP = 'giao-hoi', 'giao-ds.json', 'giao-ql.json'
TEP = 'giao-cho-gui.json'                       # hàng chờ cũ (tới bản 118), chỉ ở máy này: bản mới chuyển thành phiếu
LOAI = ('giao_ds', 'giao_doc', 'giao_gui', 'giao_bam', 'giao_ql')   # giao_ql: B70, bảng tổng quan của màn Quản lý
GHI = ('giao_gui', 'giao_bam')                  # lệnh có tác dụng: không nối được kênh thì thành phiếu, giữ thứ tự
NHIP = 15                                        # giây giữa hai lần hỏi danh sách
TOI_DA = 3000000                                 # byte: tệp máy chủ đẩy về lớn hơn thì bỏ
MOI = 1800                                       # giây: giao-ds.json mới hơn chừng này thì coi là đang nối qua hộp thư
_MA = re.compile(r'^[A-Za-z0-9_-]{1,40}$')
_PHIEU = re.compile(r'^(\d{13})-([A-Za-z0-9_-]{1,40})\.json$')
_MA_DRIVE = re.compile(r'^[A-Za-z0-9_-]{10,100}$')
CHUA_NOI = 'Chưa nối được với công ty.'
DANG_GUI = 'Đang gửi tới công ty. Có trả lời thì em báo ngay.'


def im(loai, d):
    """B73: lệnh `thay` (Bàn Việc tự báo "người này đã thấy việc") không do người dùng bấm: đi như mọi lệnh nhưng trang không báo gì về nó."""
    return loai == 'giao_bam' and isinstance(d, dict) and d.get('lenh') == 'thay'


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
        self.kenh, self.tu = 'chua-noi', int(gio())   # B71: đường đang dùng (lan | hop-thu | chua-noi), lúc bắt đầu chờ dữ liệu
        self.doc_kq = {}                           # B71: mã phiếu đọc hiểu -> trả lời máy chủ đã gửi về qua hộp thư
        self._ms = 0
        self._lk, self._gui_lk = threading.RLock(), threading.Lock()

    # ---- phiếu trong hộp thư
    def _ke(self):
        """[(tên tệp, mã, nội dung)] các phiếu còn trong giao-hoi, theo thứ tự ghi."""
        d = os.path.join(self.hop, HOI)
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
            if isinstance(j, dict) and j.get('loai') in LOAI and isinstance(j.get('d'), dict):
                ra.append((f, _PHIEU.match(f).group(2), j))
        return ra

    def cho(self):
        """Lệnh có tác dụng còn chờ trả lời: [{'loai', 'd', 'luc', 'ten'}] theo thứ tự."""
        return [dict(j, ten=f) for f, _, j in self._ke() if j['loai'] in GHI]

    def _viet(self, loai, d, ma):
        os.makedirs(os.path.join(self.hop, HOI), exist_ok=True)
        ms = max([int(self.gio() * 1000), self._ms + 1] + [int(f[:13]) + 1 for f, _, _ in self._ke()])
        self._ms = ms
        gat.ghi_json(os.path.join(self.hop, HOI, '%013d-%s.json' % (ms, ma)), {'v': 1, 'loai': loai, 'd': d, 'luc': int(self.gio())},
                     ma_hoa='utf-8', ensure_ascii=False)

    def _bo(self, f):
        try:
            os.remove(os.path.join(self.hop, HOI, f))
        except OSError:
            pass

    def _doc(self, ten):
        p = os.path.join(self.hop, ten)
        try:
            if os.path.getsize(p) > TOI_DA:
                return None
            with open(p, encoding='utf-8') as f:
                j = json.load(f)
        except (OSError, ValueError):
            return None
        return j if isinstance(j, dict) else None

    def _chuyen_cu(self):
        """Hàng chờ của bản cũ (giao-cho-gui.json) thành phiếu, giữ thứ tự, rồi bỏ tệp cũ."""
        p = os.path.join(self.hop, TEP)
        try:
            with open(p, encoding='utf-8') as f:
                j = json.load(f)
        except (OSError, ValueError):
            return
        for x in j if isinstance(j, list) else []:
            if isinstance(x, dict) and x.get('loai') in GHI and isinstance(x.get('d'), dict):
                d = dict(x['d'])
                if not (isinstance(d.get('id'), str) and _MA.match(d['id'])):
                    d['id'] = secrets.token_hex(8)
                self._viet(x['loai'], d, d['id'])
        os.remove(p)

    def _ghi_tra(self, r):
        x = {'luc': int(self.gio())}
        if r.get('error'):
            x['loi'] = str(r['error'])[:300]
        else:
            x['ok'] = str(r.get('msg') or 'Đã gửi.')[:300]
        self.tra = (self.tra + [x])[-10:]

    def nap_hop(self):
        """Đọc giao-ds.json máy chủ đẩy về: nhận trả lời cho các phiếu đang chờ (bỏ phiếu đã có trả lời). Trả nội dung tệp hay None."""
        j = self._doc(DS_TEP)
        tra = j.get('tra') if j and isinstance(j.get('tra'), dict) else {}
        if tra:
            for f, ma, p in self._ke():
                r = tra.get(f[:-5])
                if not isinstance(r, dict):
                    continue
                if p['loai'] in GHI:
                    if not im(p['loai'], p['d']):
                        self._ghi_tra(r)
                else:
                    self.doc_kq[ma] = r
                    for k in list(self.doc_kq)[:-20]:
                        self.doc_kq.pop(k, None)
                self._bo(f)
        return j

    # ---- kênh bàn
    def _goi(self, loai, d):
        if not self.gui:
            raise OSError(CHUA_NOI)
        r = self.gui(loai, d)                     # kenh.gui ném LoiKenh khi chưa nối
        if not isinstance(r, dict):
            raise OSError(CHUA_NOI)
        self.kenh = 'lan'
        if loai in ('giao_ds', 'giao_bam') and 'cua_toi' in r:
            self.ds, self.luc = {k: v for k, v in r.items() if k not in ('msg', 'error')}, self.gio()
        if loai == 'giao_ql':
            self.ql = r if 'can' in r else None
        return r

    # ---- trang gọi
    def hoi(self, loai, d):
        """Một tin từ trang. Trả câu máy chủ trả. Lệnh có tác dụng đi đường hộp thư thì {'cho_gui': True, 'msg'}; đọc hiểu đi đường hộp
        thư mà chưa có trả lời thì {'cho_hop': True, 'msg'} (trang hỏi lại sau ít giây, cùng nội dung là cùng phiếu)."""
        if loai not in LOAI:
            return {'error': 'Lệnh không hợp lệ.'}
        d = dict(d) if isinstance(d, dict) else {}
        if loai in GHI and not (isinstance(d.get('id'), str) and _MA.match(d['id'])):
            d['id'] = secrets.token_hex(8)
        if loai in GHI:
            with self._lk:
                cho = self.cho()
                if im(loai, d) and any(im(x['loai'], x['d']) and x['d'].get('ma') == d.get('ma') for x in cho):
                    return {'cho_gui': True, 'msg': DANG_GUI}      # dấu của việc này đang chờ rồi: mở lại trang không chất thêm phiếu
                if cho:                           # đã có lệnh chờ: xếp sau để giữ thứ tự
                    return self._phieu(loai, d)
        try:
            with self._gui_lk:
                return self._goi(loai, d)
        except Exception:
            pass
        if loai in GHI:
            with self._lk:
                return self._phieu(loai, d)
        if loai == 'giao_doc':
            return self._doc_hop(d)
        with self._lk:
            self.doc_ds()
        r = self.ds if loai == 'giao_ds' else self.ql
        return dict(r) if r else {'error': 'Đang lấy dữ liệu từ công ty. Thử lại sau ít phút.'}

    def _phieu(self, loai, d):
        try:
            self._viet(loai, d, d['id'])
        except OSError:
            return {'error': CHUA_NOI + ' Máy này cũng chưa ghi được vào hộp thư. Thử lại sau ít phút.'}
        return {'cho_gui': True, 'msg': DANG_GUI}

    def _doc_hop(self, d):
        ma = 'd' + hashlib.sha256(json.dumps(d, sort_keys=True, ensure_ascii=False).encode('utf-8')).hexdigest()[:16]
        with self._lk:
            self.nap_hop()
            if ma in self.doc_kq:
                return self.doc_kq.pop(ma)
            if not any(m == ma for _, m, _ in self._ke()):
                try:
                    self._viet('giao_doc', d, ma)
                except OSError:
                    return {'error': CHUA_NOI + ' Thử lại sau ít phút.'}
        return {'cho_hop': True, 'msg': DANG_GUI}

    def gui_lai(self):
        """Kênh bàn nối được thì gửi các phiếu lệnh còn chờ qua kênh, theo thứ tự; dừng ở lệnh đầu tiên chưa gửi được. Trả số lệnh đã gửi."""
        with self._gui_lk:
            with self._lk:
                try:
                    self._chuyen_cu()
                except OSError:
                    pass
                ds = self.cho()
            n = 0
            for x in ds:
                try:
                    r = self._goi(x['loai'], x['d'])
                except Exception:
                    break
                n += 1
                if r.get('error') and not im(x['loai'], x['d']):
                    self._ghi_tra(r)
                with self._lk:
                    self._bo(x['ten'])
            return n

    def doc_ds(self):
        """Danh sách việc và bảng tổng quan máy chủ đẩy qua hộp thư (khi kênh bàn không nối được)."""
        j = self.nap_hop()
        if j and isinstance(j.get('ds'), dict):
            luc = j.get('luc') if isinstance(j.get('luc'), (int, float)) and not isinstance(j.get('luc'), bool) else 0
            if luc >= self.luc or self.kenh != 'lan':
                self.ds, self.luc = j['ds'], luc
            self.kenh = 'hop-thu' if self.gio() - luc < MOI else 'chua-noi'
        else:
            self.kenh = 'chua-noi'
        q = self._doc(QL_TEP) if (self.ds or {}).get('quan_ly') else None
        self.ql = q['ql'] if q and isinstance(q.get('ql'), dict) and 'can' in q['ql'] else None

    def lam_moi(self):
        """Một lượt nền: nhận trả lời phiếu, gửi lệnh chờ, rồi hỏi danh sách việc qua kênh bàn; không được thì lấy bản máy chủ đẩy qua hộp thư."""
        with self._lk:
            self.nap_hop()
        self.gui_lai()
        try:
            with self._gui_lk:
                self._goi('giao_ds', {})
                if (self.ds or {}).get('quan_ly'):
                    self._goi('giao_ql', {})
                else:
                    self.ql = None
            return
        except Exception:
            pass
        with self._lk:
            self.doc_ds()

    def tep_duoc_mo(self, tep):
        """Mã Drive có nằm trong việc bàn này đang thấy không (trang chỉ mở được file đó, không mở địa chỉ tự do)."""
        if not isinstance(tep, str) or not _MA_DRIVE.match(tep) or not self.ds:
            return False
        for k in ('cua_toi', 'cung_lam', 'da_giao', 'theo_doi'):
            for v in self.ds.get(k) or []:
                if tep in [v.get('tep')] + [(v.get('ket') or {}).get('tep')] + [p.get('tep') for p in (v.get('phan') or {}).values() if isinstance(p, dict)]:
                    return True
        return False

    def chan_doan(self):
        """Cho may-nay.json (B71): đường đang dùng, lần cuối nhận danh sách việc, số lệnh còn chờ trả lời."""
        return {'kenh': self.kenh, 'luc': int(self.luc or 0), 'cho': len(self.cho())}

    def xem(self):
        """Phần cho /api/state: danh sách việc lần cuối, lệnh còn chờ trả lời, câu trả lời của lệnh đi chậm, đường đang dùng."""
        cho = [x for x in self.cho() if not im(x['loai'], x['d'])]
        return {'ds': self.ds, 'luc': self.luc, 'cho_gui': [{'loai': x['loai'], 'ma': x['d'].get('ma', ''), 'lenh': x['d'].get('lenh', ''),
                                                              'tieu_de': str(x['d'].get('tieu_de') or x['d'].get('noi_dung') or '')[:80],
                                                              'luc': x.get('luc', 0)} for x in cho],
                'tra': list(self.tra), 'ql': self.ql, 'kenh': self.kenh, 'tu': self.tu}


def vong(gv, ngu=time.sleep):
    while True:
        try:
            gv.lam_moi()
        except Exception:
            pass
        ngu(NHIP)
