# -*- coding: utf-8 -*-
"""Bộ chuyển: đọc hộp thư _hop-thu của một người trên đĩa.

Hộp thư là không gian giao thức giữa trung tâm và Claude trên máy nhân viên, nên trung tâm được đọc nội dung
ở đây (có giới hạn kích thước). Hồ sơ của nhân viên nằm ngoài thư mục này và không bao giờ được đọc.
"""
import json
import os
import re

from . import mien

TEN = '_hop-thu'           # tên trung tính: mã giao thức không mang tên hệ thống, để đổi tên không đụng tới máy nhân viên
TEN_CU = ('_thien-khu',)   # tên thư mục thời trước; chỉ đọc, không bao giờ ghi
TOI_DA_FILE = 8000      # byte đọc từ mỗi file việc
TOI_DA_VIEC = 300       # số file việc đọc cho mỗi người
GIU_XONG = 20           # số việc đã xong gần nhất giữ lại để hiển thị
SONG = 600              # file trạng thái mới hơn chừng này giây thì coi Claude đó đang chạy


def _claude(base, now):
    ds = []
    try:
        d = os.path.join(base, 'trang-thai')
        for f in sorted(os.listdir(d))[:12]:
            if not f.lower().endswith('.json'):
                continue
            p = os.path.join(d, f)
            try:
                if os.path.getsize(p) > 4000:
                    continue
                with open(p, encoding='utf-8-sig') as fh:
                    j = json.load(fh)
                mt = os.path.getmtime(p)
            except Exception:
                continue
            j = j if isinstance(j, dict) else {}
            ds.append({'name': f[:-5][:30], 'viec': str(j.get('viec', ''))[:120], 't': mt, 'active': now - mt < SONG,
                       'vai': re.sub(r'[^a-z0-9\-]', '', str(j.get('vai') or ''))[:40], 'nguon': re.sub(r'[^a-z0-9\-]', '', str(j.get('nguon') or 'claude'))[:20],
                       'ky_nang': [re.sub(r'[^a-z0-9\-]', '', str(k))[:40] for k in (j.get('ky_nang') or [])[:12] if isinstance(k, str)]})
    except OSError:
        pass
    return ds


def da_huy(kho, nguoi):
    """Mã các việc trung tâm đã rút lại (mỗi việc một tờ phiếu trong _hop-thu\\huy)."""
    try:
        return {f[:-3] for f in os.listdir(os.path.join(kho, 'Nhan-vien', nguoi, TEN, 'huy')) if f.lower().endswith('.md')}
    except OSError:
        return set()


def huy_viec(kho, nguoi, ma, ly_do, now_dt):
    """Trung tâm rút một việc chưa ai nhận: tạo đúng một tờ phiếu mới trong _hop-thu\\huy. File việc không bị sửa hay xoá;
    Bàn Việc thấy phiếu thì không nhận việc đó nữa và tự cất nó sang viec-xong. Trả về False nếu việc không còn chờ."""
    if not re.match(r'^[0-9A-Za-z\-]{6,60}$', ma or ''):
        return False
    base = os.path.join(kho, 'Nhan-vien', nguoi, TEN)
    if not os.path.isfile(os.path.join(base, 'viec-moi', ma + '.md')):
        return False
    os.makedirs(os.path.join(base, 'huy'), exist_ok=True)
    try:
        with open(os.path.join(base, 'huy', ma + '.md'), 'x', encoding='utf-8', newline='\n') as f:
            f.write('---\nid: %s\nluc: %s\n---\n%s\n' % (ma, now_dt.strftime('%Y-%m-%dT%H:%M:%S'), ' '.join(str(ly_do).split())[:300]))
    except FileExistsError:
        pass
    return True


def than_viec(kho, nguoi, ma):
    """Lời giao nguyên văn và vai của một việc đang chờ: (lời, vai), hoặc None nếu không còn trong viec-moi."""
    if not re.match(r'^[0-9A-Za-z\-]{6,60}$', ma or ''):
        return None
    try:
        with open(os.path.join(kho, 'Nhan-vien', nguoi, TEN, 'viec-moi', ma + '.md'), encoding='utf-8-sig', errors='replace') as f:
            text = f.read(TOI_DA_FILE)
    except OSError:
        return None
    loi, can, _kq = _tach(text)
    return loi, can


def _tach(text):
    """Tách một file việc thành (lời giao nguyên văn, vai, kết quả)."""
    can, dong = '', text.lstrip('\ufeff').split('\n')
    if dong and dong[0].strip() == '---':
        het = next((i for i in range(1, min(len(dong), 30)) if dong[i].strip() == '---'), None)
        if het:
            for ln in dong[1:het]:
                if ln.lower().startswith('can:'):
                    can = re.sub(r'[^a-z0-9\-]', '', ln.split(':', 1)[1].strip().lower())[:40]
            text = '\n'.join(dong[het + 1:])
    m = mien._KET_QUA.search(text)
    return (text[:m.start()] if m else text).strip(), can, (text[m.end():].strip() if m else '')


def than_xong(kho, nguoi, ma):
    """Lời giao nguyên văn, vai và kết quả của một việc đã xong: (lời, vai, kết quả), hoặc None nếu việc đó chưa xong hay không còn."""
    if not re.match(r'^[0-9A-Za-z\-]{6,60}$', ma or ''):
        return None
    goc = os.path.join(kho, 'Nhan-vien', nguoi, TEN, 'viec-xong')
    try:
        cho = [goc] + [os.path.join(goc, d) for d in sorted(os.listdir(goc)) if os.path.isdir(os.path.join(goc, d))]
    except OSError:
        return None
    for d in cho:
        try:
            with open(os.path.join(d, ma + '.md'), encoding='utf-8-sig', errors='replace') as f:
                return _tach(f.read(TOI_DA_FILE))
        except OSError:
            continue
    return None


def doc(kho, nguoi, now):
    """Trả về các Claude đang báo về, danh sách việc và số đếm theo trạng thái của một người."""
    nha = os.path.join(kho, 'Nhan-vien', nguoi)
    base = os.path.join(nha, TEN)
    viec = []
    for thu_muc, trang_thai in [(os.path.join(b, k), v) for b in (TEN,) + TEN_CU for k, v in mien.THU_MUC.items()]:
        goc = os.path.join(nha, thu_muc)
        for root, _, files in os.walk(goc):
            for f in sorted(files):
                if not f.lower().endswith('.md') or len(viec) >= TOI_DA_VIEC:
                    continue
                p = os.path.join(root, f)
                try:
                    mt = os.path.getmtime(p)
                    with open(p, encoding='utf-8-sig', errors='replace') as fh:
                        text = fh.read(TOI_DA_FILE)
                except OSError:
                    continue
                t = mien.doc_viec(f, text)
                rel = os.path.relpath(root, goc)
                t.update(staff=nguoi, state=trang_thai, updated=mt,
                         agent=rel.split(os.sep)[0][:30] if trang_thai != mien.CHO and rel != '.' else '')
                if t['created'] is None:
                    t['created'] = mt
                viec.append(t)
    rut = da_huy(kho, nguoi)
    if rut:
        viec = [t for t in viec if not (t['state'] == mien.CHO and t['id'] in rut)]   # việc đã rút lại không còn là việc chờ
    cho = [t for t in viec if t['state'] == mien.CHO]
    lam = [t for t in viec if t['state'] == mien.DANG_LAM]
    xong = sorted((t for t in viec if t['state'] == mien.XONG), key=lambda t: t['updated'], reverse=True)
    return {'agents': _claude(base, now), 'tasks': sorted(cho + lam, key=lambda t: t['created']) + xong[:GIU_XONG],
            'inbox': len(cho), 'doing': len(lam), 'done': len(xong),
            'inbox_old': min((t['updated'] for t in cho), default=None),
            'doing_old': min((t['updated'] for t in lam), default=None)}


def dat_viec(kho, nguoi, text, now_dt, can=''):
    """Trung tâm giao một việc: tạo đúng một file mới trong viec-moi. Đây là thao tác ghi duy nhất vào thư mục nhân viên."""
    base = os.path.join(kho, 'Nhan-vien', nguoi, TEN)
    for sub in ('viec-moi', 'dang-lam', 'viec-xong', 'trang-thai'):
        os.makedirs(os.path.join(base, sub), exist_ok=True)
    ma = mien.ma_viec(now_dt, text)
    p = os.path.join(base, 'viec-moi', ma + '.md')
    with open(p, 'x', encoding='utf-8', newline='\n') as f:     # 'x': không bao giờ ghi đè file đã có
        f.write(mien.soan_viec(ma, nguoi, text, now_dt, can=can))
    return ma


def tim_viec(kho, nguoi, ma):
    """Tìm một việc theo mã trong hộp thư của một người: viec-moi, dang-lam/<trạm>, viec-xong/<trạm>.

    Trả về dict của mien.doc_viec kèm 'state' và 'ket_qua' đầy đủ hơn (tới TOI_DA_FILE byte), hoặc None nếu không thấy."""
    if not ma or not re.match(r'^[0-9A-Za-z\-]{6,60}$', ma):
        return None
    nha = os.path.join(kho, 'Nhan-vien', nguoi, TEN)
    ten = ma + '.md'
    for k, trang_thai in mien.THU_MUC.items():
        goc = os.path.join(nha, k)
        cho = [goc] + ([os.path.join(goc, d) for d in sorted(os.listdir(goc)) if os.path.isdir(os.path.join(goc, d))] if os.path.isdir(goc) else [])
        for d in cho:
            p = os.path.join(d, ten)
            if not os.path.isfile(p):
                continue
            try:
                with open(p, encoding='utf-8-sig', errors='replace') as fh:
                    text = fh.read(TOI_DA_FILE)
            except OSError:
                continue
            t = mien.doc_viec(ten, text)
            m = mien._KET_QUA.search(text)
            t.update(state=trang_thai, ket_qua=text[m.end():].strip()[:4000] if m else '', agent=os.path.basename(d) if d != goc else '')
            return t
    return None
