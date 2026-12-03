# -*- coding: utf-8 -*-
"""Phần đụng đĩa của kênh bàn (B44): bản kê một gốc, đọc, ghi tệp bàn gửi (giữ giờ sửa), bỏ tệp. Chỉ trong gốc được giao.

Đường dẫn đi qua mien.kenh_duong trước khi tới đây; tệp này còn kiểm lại đích nằm trong gốc và không đi theo liên kết hay junction.
"""
import hashlib
import os
import stat

from . import ghi_an_toan as gat
from . import mien

_BAM = {}       # (đường, cỡ, giờ sửa ns) -> sha: bản kê mỗi lượt không băm lại tệp lớn không đổi (Tram.exe, rclone.exe)


def _lien_ket(p):
    return os.path.islink(p) or getattr(os.path, 'isjunction', lambda _p: False)(p)


def bam(p, st=None):
    st = st or os.stat(p)
    k = (p, st.st_size, st.st_mtime_ns)
    if k not in _BAM:
        h = hashlib.sha256()
        with open(p, 'rb') as f:
            for b in iter(lambda: f.read(1 << 20), b''):
                h.update(b)
        if len(_BAM) > 20000:
            _BAM.clear()
        _BAM[k] = h.hexdigest()
    return _BAM[k]


def ke(goc_dir, goc, ben, chon=None, toi_da=5000):
    """{đường '/': [sha, giờ sửa (giây), cỡ]} của các tệp hợp lệ cho (goc, ben) trong goc_dir. chon: chỉ các mục đầu này."""
    ra = {}
    if not os.path.isdir(goc_dir) or _lien_ket(goc_dir):
        return ra
    for root, ds, fs in os.walk(goc_dir):
        rel = os.path.relpath(root, goc_dir)
        dau = '' if rel == '.' else rel.replace(os.sep, '/') + '/'
        ds[:] = sorted(d for d in ds if mien._phan_ok(d) and not _lien_ket(os.path.join(root, d))
                       and (dau or chon is None or d in chon) and dau.count('/') < 7)
        for f in sorted(fs):
            d = dau + f
            if (chon is not None and d.split('/')[0] not in chon) or mien.kenh_duong(goc, d, ben) is None:
                continue
            p = os.path.join(root, f)
            try:
                st = os.lstat(p)
                if not stat.S_ISREG(st.st_mode):
                    continue
                ra[d] = [bam(p, st), int(st.st_mtime), st.st_size]
            except OSError:
                continue
            if len(ra) >= toi_da:
                return ra
    return ra


def _dich(goc_dir, ps):
    p = os.path.join(goc_dir, *ps)
    goc = os.path.realpath(goc_dir)
    if os.path.commonpath([goc, os.path.realpath(p)]) != goc:
        raise ValueError('ngoài gốc')
    return p


def mo(goc_dir, ps):
    """Đường dẫn tệp để đọc, hoặc None khi không có hay không phải tệp thường."""
    try:
        p = _dich(goc_dir, ps)
        return p if stat.S_ISREG(os.lstat(p).st_mode) else None
    except (OSError, ValueError):
        return None


def ghi(goc_dir, ps, du_lieu, gio):
    """Ghi tệp bàn gửi, giữ giờ sửa của bàn (không quá lúc này: máy chủ dựa vào giờ sửa để biết trợ lý còn chạy)."""
    p = _dich(goc_dir, ps)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    gat.ghi_de(p, du_lieu)
    try:
        os.utime(p, (gio, gio))
    except OSError:
        pass


def bo(goc_dir, ps):
    """Bỏ một tệp (bàn đã xoá hay đã dời đi bản của nó). Không có thì thôi. Không bao giờ xoá thư mục."""
    try:
        p = _dich(goc_dir, ps)
        if stat.S_ISREG(os.lstat(p).st_mode):
            os.remove(p)
            return True
    except (OSError, ValueError):
        pass
    return False
