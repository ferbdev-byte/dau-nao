# -*- coding: utf-8 -*-
"""B87: theo dõi tài liệu bàn này đã đẩy lên Drive (docs/GIAO-THUC.md mục 27). Bàn chỉ đọc và chở.

Máy chủ ghi `_hop-thu/theo-doi.json` ({v, luc, keo, tep}) khi có gì đổi: kênh bàn chở tệp này khi cùng mạng, đồng bộ chở khi khác mạng.
Bàn chỉ thấy tệp của chính mình: máy chủ không ghi tệp bàn khác vào đây. Nút Kéo ngay ghi phiếu `_hop-thu/keo-ngay/<giờ>-<mã>.json`;
máy chủ chỉ đọc tên phiếu và giữ giới hạn hai phút một lần, bàn cũng giữ giới hạn đó để khỏi ghi phiếu thừa."""
import json
import os

import bo_file

TEN, THU = 'theo-doi.json', 'keo-ngay'
CACH = 120
TOI_DA = 600000
TT = ('nhan', 'ml', 'ten', 'tim', 'cho_duyet', 'chan', 'bo', 'loi', 'mat', 'nhap')
_CHU = {'ten': 200, 'ly': 300, 'ten_moi': 200, 'loai': 60, 'thu': 200, 'ma': 80}
_SO = ('luc', 'buoc', 'ml_luc', 'ten_luc')
_KEO_SO = ('lan', 'toi', 'xin', 'bo', 'cach')
# Lý do máy chủ ghi là chữ cho người điều hành; trang Bàn Việc nói "công ty", "trợ lý", không nói tên công cụ (tests/test_ban_viec_moi.CAM).
DOI_CHU = (('Máy chủ chưa được cài để kéo Drive của bàn này', 'Công ty chưa cài để lấy file từ Drive của bạn'),
           ('Bàn này chưa xác minh xong nên máy chủ chưa kéo Drive của bàn', 'Máy này chưa xác minh xong nên công ty chưa lấy file từ Drive của bạn'),
           ('Máy chủ chưa nối Google Drive của công ty', 'Công ty chưa nối Google Drive'),
           ('Claude trên máy chủ', 'Trợ lý của công ty'), (' trên máy chủ', ' ở công ty'), ('Claude', 'Trợ lý'), ('máy chủ', 'công ty'), ('Máy chủ', 'Công ty'))


def doi_chu(s):
    for a, b in DOI_CHU:
        s = s.replace(a, b)
    return s


def _so(v):
    return int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v < 10 ** 11 else 0


def _tep(x):
    if not isinstance(x, dict) or x.get('tt') not in TT or not isinstance(x.get('ten'), str):
        return None
    r = {k: x[k][:n] for k, n in _CHU.items() if isinstance(x.get(k), str)}
    if 'ly' in r:
        r['ly'] = doi_chu(r['ly'])
    r.update({k: _so(x.get(k)) for k in _SO}, tt=x['tt'], trung=bool(x.get('trung')))
    return r


class TheoDoi:
    def __init__(self, thu_muc):
        self.hop = os.path.join(thu_muc, bo_file.HOP_THU)
        self.thu_muc = thu_muc
        self._doc = (None, None)
        self._keo = 0

    def xem(self):
        """Bản máy chủ ghi gần nhất, đã lọc: chỉ khoá đã biết, chữ cắt ngắn. None khi máy chủ chưa ghi (bản máy chủ cũ, chưa nối)."""
        p = os.path.join(self.hop, TEN)
        try:
            st = os.stat(p)
            if st.st_size > TOI_DA:
                return None
            if self._doc[0] == (st.st_mtime, st.st_size):
                return self._doc[1]
            with open(p, encoding='utf-8') as f:
                j = json.load(f)
        except (OSError, ValueError):
            return None
        if not isinstance(j, dict) or not isinstance(j.get('keo'), dict) or not isinstance(j.get('tep'), list):
            return None
        k = j['keo']
        keo = {c: _so(k.get(c)) for c in _KEO_SO}
        keo.update(dang=bool(k.get('dang')), noi=bool(k.get('noi')), duoc=bool(k.get('duoc')), ly=doi_chu(k['ly'][:300]) if isinstance(k.get('ly'), str) else '',
                   lich=doi_chu(k['lich'][:300]) if isinstance(k.get('lich'), str) else '')
        r = {'luc': _so(j.get('luc')), 'keo': keo, 'tep': [t for t in map(_tep, j['tep'][:300]) if t]}
        self._doc = ((st.st_mtime, st.st_size), r)
        return r

    def keo(self, now):
        """Nút Kéo ngay: ghi một phiếu cho máy chủ. Hai phút một lần (máy chủ cũng giữ giới hạn này): còn sớm thì trả {'con': số giây}."""
        x = self.xem() or {}
        k = x.get('keo') or {}
        if x and not k.get('duoc'):
            return {'loi': k.get('ly') or 'Máy chủ chưa kéo Drive của bàn này.'}
        con = int(CACH - (now - max(self._keo, k.get('xin') or 0)))
        if con > 0:
            return {'con': con}
        if not bo_file._ghi(self.thu_muc, THU, {}, now):
            return {'loi': 'Máy này chưa ghi được vào hộp thư. Thử lại sau ít phút.'}
        self._keo = now
        return {'ok': True}
