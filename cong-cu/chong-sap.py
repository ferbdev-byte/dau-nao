# -*- coding: utf-8 -*-
"""Chống sập, tự hồi phục trên máy host (B208, lệnh chủ 22/12 11:59: máy host còn sập BSOD khi chạy nặng).

Mỗi lần sập, Windows có thể để lại toàn byte 0 trong tệp vừa ghi (.git/config, HEAD, index, tệp .git của worktree...).
git status không báo tệp như vậy nếu stat trùng, nên phải đọc nội dung.

    python cong-cu/chong-sap.py sao-luu       chép các tệp nhỏ dễ hỏng vào <goc>/_sao-luu-nong/<giờ>/, giữ 6 bản mới nhất
    python cong-cu/chong-sap.py khoi-phuc     nếu lần tắt trước là sập (System log: Event 41 Kernel-Power hoặc 6008):
                                              trả tệp toàn byte 0 về bản tốt, dựng lại index hỏng, fsck, ghi SO-BUOC, mở điều phối tiếp nối
    python cong-cu/chong-sap.py dang-ky       đăng ký 2 tác vụ Windows (chủ cho phép rõ, lệnh 11:59): sao lưu mỗi 10 phút; khôi phục lúc đăng nhập
    python cong-cu/chong-sap.py go-bo         xoá 2 tác vụ đó (thư mục _sao-luu-nong giữ nguyên, xoá tay nếu muốn)
    python cong-cu/chong-sap.py kiem          xem 2 tác vụ

Chọn gì: chép .git/config, HEAD, packed-refs (dưới 1 MB), ref của nhánh đang mở, tệp quản trị của từng worktree (HEAD, gitdir,
commondir) và tệp .git của worktree; KHÔNG chép index (lớn): index hỏng thì đổi tên rồi dựng lại từ HEAD (git reset, giữ cây làm việc;
phần đã stage chưa commit thì mất, nên luật WIP commit mỗi 15 phút). Cấu hình Orca: chỉ tệp .json dưới 1 MB ở gốc %APPDATA%/orca,
chép nguyên, không đọc nội dung, không in ra (có thể có khoá); thư mục sao lưu nằm ngoài git.
Tham số --goc/--orca-cau-hinh/--orca/--gia-sap để thử trên thư mục mẫu, không đụng tệp thật.
"""
import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata

REPO = ('dau-nao', 'tracking', 'baolongscrap.vn', 'an-giang-chi-tra')
GIU = 6
TO_NHAT = 1 << 20
TEN_SAO_LUU = 'OrcaChongSap\\SaoLuuNong'
TEN_KHOI_PHUC = 'OrcaChongSap\\KhoiPhucSauSap'
ORCA_EXE = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Programs', 'orca', 'resources', 'bin', 'orca.exe')
ORCA_CAU_HINH = os.path.join(os.environ.get('APPDATA', ''), 'orca')
AN = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
MAU_BAN = re.compile(r'^\d{8}-\d{6}$')


def hong(p):
    """Tệp có mà toàn byte 0 (hay rỗng): dấu vết của lần sập."""
    try:
        with open(p, 'rb') as f:
            return not f.read().strip(b'\0')
    except OSError:
        return False


def doc(p):
    try:
        with open(p, 'r', encoding='utf-8', errors='replace') as f:
            return f.read().strip()
    except OSError:
        return ''


def khoa(p):
    """Đường tương đối của tệp trong một bản sao lưu: đường tuyệt đối bỏ dấu ':'."""
    return os.path.abspath(p).replace(':', '').lstrip('\\/')


def _ref(gitdir_chung, head_file):
    h = doc(head_file)
    if h.startswith('ref: refs/heads/'):
        p = os.path.join(gitdir_chung, *h[5:].split('/'))
        if os.path.isfile(p):
            return [p]
    return []


def _ds_worktree(g):
    w = os.path.join(g, 'worktrees')
    return [os.path.join(w, n) for n in sorted(os.listdir(w))] if os.path.isdir(w) else []


def tep_repo(goc):
    """Bước 1: tệp biết đường mà không cần đọc tệp khác (repo và thư mục quản trị worktree)."""
    ds = []
    for r in REPO:
        g = os.path.join(goc, r, '.git')
        if not os.path.isdir(g):
            continue
        ds += [os.path.join(g, 'config'), os.path.join(g, 'HEAD')]
        pr = os.path.join(g, 'packed-refs')
        if os.path.isfile(pr) and os.path.getsize(pr) < TO_NHAT:
            ds.append(pr)
        for w in _ds_worktree(g):
            ds += [os.path.join(w, t) for t in ('HEAD', 'gitdir', 'commondir')]
    ds.append(os.path.join(goc, 'BaoLong', 'SO-BUOC.md'))
    return [p for p in ds if os.path.isfile(p)]


def tep_worktree(goc):
    """Bước 2: tệp .git của từng worktree còn thư mục (đường đọc từ gitdir) và ref của nhánh đang mở."""
    ds = []
    for r in REPO:
        g = os.path.join(goc, r, '.git')
        if not os.path.isdir(g):
            continue
        ds += _ref(g, os.path.join(g, 'HEAD'))
        for w in _ds_worktree(g):
            gd = os.path.join(w, 'gitdir')
            dich = '' if hong(gd) else doc(gd)
            if dich and os.path.isfile(dich):
                ds.append(os.path.normpath(dich))
            ds += _ref(g, os.path.join(w, 'HEAD'))
    return ds


def tep_orca(orca_dir):
    if not orca_dir or not os.path.isdir(orca_dir):
        return []
    ds = [os.path.join(orca_dir, n) for n in sorted(os.listdir(orca_dir)) if n.endswith('.json')]
    return [p for p in ds if os.path.isfile(p) and os.path.getsize(p) < TO_NHAT]


def cac_ban(dich):
    """Các bản sao lưu đã xong, mới nhất trước."""
    if not os.path.isdir(dich):
        return []
    return [os.path.join(dich, n) for n in sorted(os.listdir(dich), reverse=True) if MAU_BAN.match(n)]


def ban_tot(dich, p):
    """Bản chép tốt (không toàn byte 0) mới nhất của tệp p, hay None."""
    for b in cac_ban(dich):
        q = os.path.join(b, khoa(p))
        if os.path.isfile(q) and not hong(q):
            return q
    return None


def chep(nguon, dich):
    os.makedirs(os.path.dirname(dich), exist_ok=True)
    with open(nguon, 'rb') as f:
        b = f.read()
    with open(dich, 'wb') as f:
        f.write(b)
        f.flush()
        os.fsync(f.fileno())


def chay_orca(orca, *tham, thoi_gian=60):
    """Gọi orca (hay lệnh giả .py khi thử); trả 'result' của JSON hay None."""
    lenh = ([sys.executable, orca] if orca.endswith('.py') else [orca]) + list(tham)
    try:
        r = subprocess.run(lenh, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=thoi_gian, creationflags=AN)
        j = json.loads(r.stdout.decode('utf-8', errors='replace'))
        return j.get('result') if j.get('ok') else None
    except (OSError, ValueError, AttributeError, subprocess.TimeoutExpired):
        return None


def ds_phien(orca):
    r = chay_orca(orca, 'agent', 'list', '--json')
    if r is None:
        return None
    return [{k: a.get(k) for k in ('orcaSessionId', 'state', 'repo', 'workspace', 'title')} for a in r.get('agents', [])]


def sao_luu(goc, dich, orca_dir, orca=None, giu=GIU, bay_gio=None):
    """Một bản sao lưu mới. Tệp nguồn đang toàn byte 0 thì không chép nó mà mang bản tốt gần nhất sang
    (xoay vòng không làm mất bản tốt cuối cùng)."""
    bay_gio = bay_gio or datetime.datetime.now()
    ten = bay_gio.strftime('%Y%m%d-%H%M%S')
    os.makedirs(dich, exist_ok=True)
    tam = os.path.join(dich, '.dang-ghi-' + ten)
    shutil.rmtree(tam, ignore_errors=True)
    os.makedirs(tam)
    so, bo_qua = 0, []
    for p in tep_repo(goc) + tep_worktree(goc) + tep_orca(orca_dir):
        q = os.path.join(tam, khoa(p))
        if hong(p):
            bo_qua.append(p)
            t = ban_tot(dich, p)
            if t:
                chep(t, q)
            continue
        try:
            chep(p, q)
            so += 1
        except OSError:
            bo_qua.append(p)
    phien = ds_phien(orca) if orca else None
    if phien is not None:
        with open(os.path.join(tam, 'phien.json'), 'w', encoding='utf-8') as f:
            json.dump({'luc': bay_gio.isoformat(timespec='seconds'), 'phien': phien}, f, ensure_ascii=False)
    os.replace(tam, os.path.join(dich, ten))
    for b in cac_ban(dich)[giu:]:
        shutil.rmtree(b, ignore_errors=True)
    for n in os.listdir(dich):
        if n.startswith('.dang-ghi-') and n != '.dang-ghi-' + ten:
            shutil.rmtree(os.path.join(dich, n), ignore_errors=True)
    return so, bo_qua


# ---------- khôi phục ----------

def su_kien_sap(xml):
    """Từ kết quả wevtutil qe /f:xml: (giờ UTC mới nhất của Event 41/6008, chữ giờ sập) hay None."""
    moi = None
    for ev in re.findall(r'<Event .*?</Event>', xml or '', re.S):
        m = re.search(r"SystemTime='([^']+)'", ev)
        if not m:
            continue
        t = datetime.datetime.strptime(m.group(1)[:19], '%Y-%m-%dT%H:%M:%S').replace(tzinfo=datetime.timezone.utc)
        if moi is None or t > moi[0]:
            moi = (t, ev)
    if not moi:
        return None
    gio = moi[0].astimezone().strftime('%d/%m %H:%M')
    d = re.findall(r'<Data>([^<]*)</Data>', moi[1])
    if '>6008<' in moi[1] and d:
        gio += ' (6008 ghi tat luc %s)' % d[0]
    return moi[0], gio


def doc_su_kien():
    q = '*[System[(EventID=41 or EventID=6008)]]'
    try:
        r = subprocess.run(['wevtutil', 'qe', 'System', '/q:' + q, '/c:4', '/rd:true', '/f:xml'], stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, timeout=60, creationflags=AN)
        return su_kien_sap(r.stdout.decode('utf-8', errors='replace'))
    except (OSError, subprocess.TimeoutExpired):
        return None


def gio_khoi_dong():
    import ctypes
    ms = ctypes.windll.kernel32.GetTickCount64
    ms.restype = ctypes.c_ulonglong
    return datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(milliseconds=ms())


def la_sap_lan_nay(su_kien, khoi_dong):
    """Event 41/6008 được ghi trong lần khởi động ngay sau cú sập: sự kiện thuộc lần khởi động này thì lần tắt trước là sập."""
    return su_kien is not None and su_kien[0] >= khoi_dong - datetime.timedelta(minutes=2)


def tra_tep(ds, dich, hhmm):
    """Tệp toàn byte 0 có bản tốt thì đổi tên thành <tên>.hong-HHMM rồi chép bản tốt về. Không đụng tệp nào khác."""
    ve, khong_ban = [], []
    for p in ds:
        if not hong(p):
            continue
        t = ban_tot(dich, p)
        if not t:
            khong_ban.append(p)
            continue
        h, i = p + '.hong-' + hhmm, 1
        while os.path.exists(h):
            h, i = '%s.hong-%s-%d' % (p, hhmm, i), i + 1
        try:
            os.replace(p, h)
            chep(t, p)
            ve.append(p)
        except OSError:  # tệp đang bị chương trình khác giữ: báo để sửa tay, không dừng cả lượt
            khong_ban.append(p)
    return ve, khong_ban


def git(cwd, *tham, thoi_gian=120):
    try:
        r = subprocess.run(['git', '-C', cwd] + list(tham), stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=thoi_gian,
                           creationflags=AN)
        return r.returncode, (r.stdout + r.stderr).decode('utf-8', errors='replace')
    except subprocess.TimeoutExpired:
        return None, 'qua %d giay' % thoi_gian
    except OSError as e:
        return None, str(e)


def worktree_dang_dung(goc, r):
    ds = [os.path.join(goc, r)]
    for w in _ds_worktree(os.path.join(goc, r, '.git')):
        d = '' if hong(os.path.join(w, 'gitdir')) else doc(os.path.join(w, 'gitdir'))
        if d and os.path.isfile(d):
            ds.append(os.path.dirname(os.path.normpath(d)))
    return ds


def sua_index(goc, hhmm, gan=12 * 3600, bay_gio=None):
    """git status ở worktree mới dùng (index đổi trong 12 giờ hay toàn byte 0) và worktree nhánh de-xuat/*;
    index hỏng (bad signature...) thì đổi tên thành index.hong-HHMM rồi dựng lại từ HEAD (git reset giữ cây làm việc)."""
    bay_gio = bay_gio or time.time()
    da_sua, con_loi = [], []
    for r in REPO:
        if not os.path.isdir(os.path.join(goc, r, '.git')):
            continue
        for wt in worktree_dang_dung(goc, r):
            ma, ra = git(wt, 'rev-parse', '--git-path', 'index', thoi_gian=30)
            if ma != 0:
                con_loi.append('%s: %s' % (wt, ra.strip()[:120]))
                continue
            idx = os.path.normpath(os.path.join(wt, ra.strip()))
            nhanh = doc(os.path.join(os.path.dirname(idx), 'HEAD'))
            if os.path.isfile(idx) and not hong(idx) and bay_gio - os.path.getmtime(idx) > gan and 'de-xuat/' not in nhanh:
                continue
            ma, ra = git(wt, 'status', '--porcelain', '-uno', thoi_gian=120)
            if ma == 0:
                continue
            if 'index' not in ra.lower() or not os.path.isfile(idx):
                con_loi.append('%s: %s' % (wt, ra.strip()[:120]))
                continue
            try:
                os.replace(idx, idx + '.hong-' + hhmm)
            except OSError as e:
                con_loi.append('%s: %s' % (wt, e))
                continue
            ma, ra = git(wt, 'reset', '-q', thoi_gian=300)
            if ma == 0:
                da_sua.append(wt)
            else:
                con_loi.append('%s: reset %s' % (wt, ra.strip()[:120]))
    return da_sua, con_loi


def fsck(goc, thoi_gian=300):
    kq = []
    for r in REPO:
        if os.path.isdir(os.path.join(goc, r, '.git')):
            ma, ra = git(os.path.join(goc, r), 'fsck', '--connectivity-only', '--no-progress', thoi_gian=thoi_gian)
            loi = [d for d in ra.splitlines() if d.strip() and not d.startswith(('dangling', 'Checking', 'notice'))]
            kq.append('%s %s' % (r, 'ok' if ma == 0 and not loi else 'loi: ' + (loi[0] if loi else ra.strip())[:100]))
    return kq


def khong_dau(s):
    s = unicodedata.normalize('NFD', (s or '').replace('Đ', 'D').replace('đ', 'd'))
    return ''.join(c for c in s if not unicodedata.combining(c)).upper()


def la_dieu_phoi(a):
    """Phiên điều phối hay người lập kế hoạch do tu-danh-thuc.ps1 mở."""
    t = khong_dau(a.get('title'))
    return 'DIEU PHOI' in t or t.startswith('DOC VA LAM THEO C:\\ORCA\\BAOLONG\\LENH-DE-XUAT')


def song(a):
    return a.get('state') in ('working', 'waiting')


def phien_chet(truoc, nay):
    con = {a.get('orcaSessionId') for a in nay if song(a)}
    return [a for a in truoc if song(a) and a.get('orcaSessionId') not in con]


def han_muc(orca_dir, bay_gio=None):
    """% hạn mức tuần Orca đo gần nhất còn hiệu lực (chưa qua giờ đặt lại), như tu-danh-thuc.ps1; không đọc được thì None."""
    try:
        with open(os.path.join(orca_dir, 'orca-usage-readings.json'), encoding='utf-8') as f:
            p = json.load(f)['series']['local|claude|default|weekly']['points'][-1]
        return int(p[1]) if (bay_gio or time.time()) < int(p[2]) else None
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        return None


LOI_GIAO = (
    'DIEU PHOI TIEP NOI SAU SAP (tu mo boi cong-cu/chong-sap.py, B208). May Host vua sap (BSOD) luc {gio} va tu khoi dong lai. '
    'Doc C:\\Orca\\BaoLong\\SO-BUOC.md: dong "{dong} MAY SAP" va cac dong truoc do trong ngay; doc C:\\Orca\\BaoLong\\lenh-de-xuat.txt va '
    'C:\\Orca\\dau-nao\\CLAUDE.local.md. Mo lai cac phien chet ({chet}) dung buoc dang do; moi phien tiep noi doc SO-BUOC va worktree cua no '
    '(commit WIP cuoi, git status) truoc khi lam. Giu luat: tran 12 phien khi RAM trong >= 16 GB; tu 85% han muc goi tuan khong mo phien moi, '
    '90% thi dung va ghi cho do vao SO-BUOC; khong merge master baolongscrap.vn; khong gia lap dien thoai ban ngay; khong commit token/du lieu that '
    '(repo public, quet diff truoc push); PR dau-nao de NHAP toi khi bo kiem Host xanh (CI tu gop). LUAT WIP (anh Cuong 11:59): commit tam (WIP) '
    'vao nhanh cua minh moi 15 phut va truoc khi chay viec nang (bo kiem, build, Chrome, Playwright); chi commit tep cua viec minh, khong commit '
    'bi mat/du lieu that; push theo luat cu; ghi tien do vao SO-BUOC de phien tiep noi lam tiep duoc; viec ngoai repo thi chep ban .luu. '
    'Gui luat WIP nay trong moi loi giao cho worker. Ghi dong dau vao SO-BUOC: - dd/mm HH:MM DIEU PHOI SAU SAP: ...')


def ghi_so_buoc(p, dong):
    """Thêm một dòng UTF-8 không BOM vào cuối; tệp đang bị giữ thì thử lại vài lần."""
    for _ in range(10):
        try:
            with open(p, 'a+b') as f:
                f.seek(0, 2)
                dau = b''
                if f.tell():
                    f.seek(-1, 2)
                    dau = b'' if f.read(1) == b'\n' else b'\n'
                f.seek(0, 2)
                f.write(dau + (dong + '\n').encode('utf-8'))
            return True
        except OSError:
            time.sleep(3)
    return False


def tom(ds, goc, n=8):
    g = os.path.abspath(goc).lower() + os.sep
    rut = [os.path.relpath(p, goc) if os.path.abspath(p).lower().startswith(g) else p for p in ds]
    return ', '.join(rut[:n]) + (' va %d tep nua' % (len(rut) - n) if len(rut) > n else '')


def _luu(tt_p, tt):
    tam = tt_p + '.tam'
    with open(tam, 'w', encoding='utf-8') as f:
        json.dump(tt, f, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tam, tt_p)


def _doc_json(p):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def khoi_phuc(a):
    dich = os.path.join(a.goc, '_sao-luu-nong')
    os.makedirs(dich, exist_ok=True)
    if a.gia_sap:
        t = datetime.datetime.fromisoformat(a.gia_sap)
        t = t if t.tzinfo else t.astimezone()
        sk = (t.astimezone(datetime.timezone.utc), t.strftime('%d/%m %H:%M') + ' (gia lap)')
    else:
        sk = doc_su_kien()
        if not la_sap_lan_nay(sk, gio_khoi_dong()):
            print('Lan tat truoc khong phai sap - khong lam gi.')
            return 0
    tt_p = os.path.join(dich, 'khoi-phuc.json')
    tt = _doc_json(tt_p) or {}
    if tt.get('su_kien') == sk[0].isoformat() and tt.get('xong'):
        print('Cu sap %s da xu ly.' % sk[1])
        return 0
    khoa_p = os.path.join(dich, 'khoi-phuc.khoa')
    try:
        os.close(os.open(khoa_p, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    except FileExistsError:
        if time.time() - os.path.getmtime(khoa_p) < 15 * 60:
            print('Mot lan khoi phuc khac dang chay.')
            return 0
        os.utime(khoa_p)
    try:
        return _khoi_phuc(a, dich, sk, tt, tt_p)
    finally:
        try:
            os.remove(khoa_p)
        except OSError:
            pass


def _khoi_phuc(a, dich, sk, tt, tt_p):
    goc = a.goc
    if tt.get('su_kien') != sk[0].isoformat():
        hhmm = datetime.datetime.now().strftime('%H%M')
        ve1, kb1 = tra_tep(tep_repo(goc) + tep_orca(a.orca_cau_hinh), dich, hhmm)
        ve2, kb2 = tra_tep(tep_worktree(goc), dich, hhmm)  # sau bước 1: gitdir đã lành thì mới thấy tệp .git của worktree
        idx_sua, idx_loi = sua_index(goc, hhmm)
        fs = fsck(goc, a.fsck_giay)
        phan = ['khoi phuc %d tep (%s)' % (len(ve1 + ve2), tom(ve1 + ve2, goc) or 'khong tep nao toan byte 0')]
        if kb1 + kb2:
            phan.append('TOAN BYTE 0 MA KHONG CO BAN SAO, sua tay: %s' % tom(kb1 + kb2, goc))
        if idx_sua:
            phan.append('dung lai index tu HEAD: %s' % tom(idx_sua, goc))
        if idx_loi:
            phan.append('git status con loi: %s' % '; '.join(idx_loi[:4]))
        phan.append('fsck (%s)' % '; '.join(fs))
        tt = {'su_kien': sk[0].isoformat(), 'gio': sk[1], 'ket_qua': ', '.join(phan), 'xong': False}
        _luu(tt_p, tt)
        print(tt['ket_qua'])
    # phần cần Orca: chờ có hạn (Orca có thể chưa chạy lúc đăng nhập); không gọi 'orca open'
    het = time.time() + a.cho_orca
    nay = ds_phien(a.orca)
    while nay is None and time.time() < het:
        time.sleep(min(15, max(1, a.cho_orca // 20)))
        nay = ds_phien(a.orca)
    if nay is None:
        print('Orca chua tra loi sau %d giay - lan dang nhap sau lam tiep phan mo dieu phoi.' % a.cho_orca)
        return 0
    truoc = []
    for b in cac_ban(dich):  # bản chụp phiên cuối cùng trước cú sập
        q = os.path.join(b, 'phien.json')
        j = None if hong(q) else _doc_json(q)
        if j and os.path.getmtime(q) <= sk[0].timestamp() + 300:
            truoc = j.get('phien') or []
            break
    # Orca nối lại phiên cũ SAU khi nó đã trả lời (sập thật 12:28: mở trùng điều phối). Trước sập có điều phối sống,
    # hay không có bản chụp, thì chờ tới khi một điều phối hiện lại hoặc hết giờ chờ, rồi mới quyết định mở.
    if not truoc or any(song(x) and la_dieu_phoi(x) for x in truoc):
        het = time.time() + a.cho_noi_lai
        while not any(song(x) and la_dieu_phoi(x) for x in nay) and time.time() < het:
            time.sleep(min(15, max(1, a.cho_noi_lai // 20)))
            nay = ds_phien(a.orca) or nay
    chet = phien_chet(truoc, nay)
    chu_chet = ', '.join('%s/%s "%s"' % (x.get('repo'), x.get('workspace'), (x.get('title') or '')[:50]) for x in chet) or 'khong'
    dp = [x for x in nay if song(x) and la_dieu_phoi(x)]
    hm = han_muc(a.orca_cau_hinh)
    bay_gio = datetime.datetime.now().strftime('%d/%m %H:%M')
    if dp:
        mo = 'Khong mo dieu phoi moi: con %s dang chay' % dp[0].get('workspace')
    elif hm is not None and hm >= 85:
        mo = 'Khong mo dieu phoi moi: han muc tuan %d%% >= 85%% (luat 10:56)' % hm
    else:
        loi = LOI_GIAO.format(gio=tt['gio'], dong=bay_gio, chet=chu_chet)
        r = chay_orca(a.orca, 'agent', 'launch', '--agent', 'claude', '--model', 'claude-opus-5-5', '--effort', 'high',
                      '--worktree', 'path:' + os.path.join(goc, 'dau-nao'), '--prompt', loi, '--json', thoi_gian=120)
        mo = 'Da mo dieu phoi tiep noi (claude-opus-5-5 high)' if r is not None else 'LOI: orca agent launch khong tra loi, can mo tay'
    dong = '- %s MAY SAP %s: %s, phien chet: %s. %s.' % (bay_gio, tt['gio'], tt['ket_qua'], chu_chet, mo)
    if not ghi_so_buoc(os.path.join(goc, 'BaoLong', 'SO-BUOC.md'), dong):
        print('Khong ghi duoc SO-BUOC (dang bi khoa).')
    tt['xong'] = True
    _luu(tt_p, tt)
    print(dong)
    return 0


# ---------- tác vụ Windows ----------

def pythonw():
    p = os.path.join(os.path.dirname(sys.executable), 'pythonw.exe')
    return p if os.path.isfile(p) else sys.executable


def _x(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def xml_tac_vu(ai, chay, tep, viec, goc, khoi_dong=True):
    """sao-luu: mỗi 10 phút. khoi-phuc: lúc đăng nhập (+ lúc khởi động nếu đăng ký được). Quyền thường, phiên đang đăng nhập
    (không lưu mật khẩu), không chạy chồng, cửa sổ ẩn (pythonw)."""
    if viec == 'sao-luu':
        trig = ('<TimeTrigger><StartBoundary>2026-01-01T00:00:00</StartBoundary><Enabled>true</Enabled>'
                '<Repetition><Interval>PT10M</Interval><StopAtDurationEnd>false</StopAtDurationEnd></Repetition></TimeTrigger>')
        han = 'PT10M'
    else:
        trig = '<LogonTrigger><Enabled>true</Enabled><UserId>%s</UserId><Delay>PT30S</Delay></LogonTrigger>' % _x(ai)
        if khoi_dong:
            trig += '<BootTrigger><Enabled>true</Enabled><Delay>PT1M</Delay></BootTrigger>'
        han = 'PT1H'
    return '''<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.4" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Description>B208 chong sap: %s. Go bo: python cong-cu\\chong-sap.py go-bo</Description></RegistrationInfo>
  <Triggers>%s</Triggers>
  <Principals><Principal id="Author"><UserId>%s</UserId><LogonType>InteractiveToken</LogonType><RunLevel>LeastPrivilege</RunLevel></Principal></Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <StartWhenAvailable>true</StartWhenAvailable>
    <AllowStartOnDemand>true</AllowStartOnDemand>
    <Enabled>true</Enabled>
    <ExecutionTimeLimit>%s</ExecutionTimeLimit>
  </Settings>
  <Actions Context="Author"><Exec><Command>%s</Command><Arguments>"%s" %s --goc "%s"</Arguments><WorkingDirectory>%s</WorkingDirectory></Exec></Actions>
</Task>
''' % (viec, trig, _x(ai), han, _x(chay), _x(tep), viec, _x(goc), _x(os.path.dirname(tep)))


def _schtasks_xml(ten, x):
    d = tempfile.mkdtemp(prefix='chong-sap-')
    p = os.path.join(d, 'tac-vu.xml')
    try:
        with open(p, 'w', encoding='utf-16') as f:
            f.write(x)
        r = subprocess.run(['schtasks', '/Create', '/TN', ten, '/XML', p, '/F'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return r.returncode, (r.stdout + r.stderr).decode(errors='replace').strip()
    finally:
        shutil.rmtree(d, ignore_errors=True)


def dang_ky(tep, goc):
    ai = '%s\\%s' % (os.environ.get('USERDOMAIN', ''), os.environ.get('USERNAME', ''))
    ma, ra = _schtasks_xml(TEN_SAO_LUU, xml_tac_vu(ai, pythonw(), tep, 'sao-luu', goc))
    print('%s: %s' % (TEN_SAO_LUU, ra))
    ma2, ra2 = _schtasks_xml(TEN_KHOI_PHUC, xml_tac_vu(ai, pythonw(), tep, 'khoi-phuc', goc))
    if ma2 != 0:  # trigger lúc khởi động có thể cần quyền quản trị: lùi về chỉ lúc đăng nhập
        print('%s (co trigger khoi dong): %s - dang ky lai chi luc dang nhap' % (TEN_KHOI_PHUC, ra2))
        ma2, ra2 = _schtasks_xml(TEN_KHOI_PHUC, xml_tac_vu(ai, pythonw(), tep, 'khoi-phuc', goc, khoi_dong=False))
    print('%s: %s' % (TEN_KHOI_PHUC, ra2))
    # cú sập trước lúc đăng ký coi như đã xử lý (không mở điều phối vì cú sập cũ)
    sk = doc_su_kien()
    p = os.path.join(goc, '_sao-luu-nong', 'khoi-phuc.json')
    if sk and not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        _luu(p, {'su_kien': sk[0].isoformat(), 'gio': sk[1], 'ket_qua': 'truoc khi dang ky', 'xong': True})
    return ma or ma2


def go_bo():
    return max(subprocess.run(['schtasks', '/Delete', '/TN', t, '/F']).returncode for t in (TEN_SAO_LUU, TEN_KHOI_PHUC))


def kiem():
    giu = ('TaskName', 'Status', 'Last Run Time', 'Last Result', 'Next Run Time', 'Task To Run')
    for t in (TEN_SAO_LUU, TEN_KHOI_PHUC):
        r = subprocess.run(['schtasks', '/Query', '/TN', t, '/V', '/FO', 'LIST'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if r.returncode:
            print('Chua co tac vu %s' % t)
        for d in r.stdout.decode(errors='replace').splitlines():
            if d.split(':', 1)[0].strip() in giu:
                print(d.strip())


def main(argv=None):
    ap = argparse.ArgumentParser(description='Chong sap, tu hoi phuc tren may host (B208).')
    ap.add_argument('viec', choices=('sao-luu', 'khoi-phuc', 'dang-ky', 'go-bo', 'kiem'))
    ap.add_argument('--goc', default='C:\\Orca', help='thu muc chua 4 repo, BaoLong\\SO-BUOC.md va _sao-luu-nong')
    ap.add_argument('--orca-cau-hinh', default=ORCA_CAU_HINH)
    ap.add_argument('--orca', default=ORCA_EXE, help='orca.exe, hay tep .py gia khi thu')
    ap.add_argument('--gia-sap', help='gia lap: lan tat truoc la sap luc nay (ISO), thay cho wevtutil')
    ap.add_argument('--cho-orca', type=int, default=300, help='so giay cho Orca tra loi')
    ap.add_argument('--cho-noi-lai', type=int, default=300, help='so giay cho Orca noi lai phien dieu phoi cu truoc khi mo phien moi')
    ap.add_argument('--fsck-giay', type=int, default=300)
    a = ap.parse_args(argv)
    if sys.stdout is None:  # pythonw (tác vụ Windows): không có cửa sổ, ghi ra tệp nhật ký (chỉ số đếm, tên tệp, không nội dung)
        log = os.path.join(a.goc, '_sao-luu-nong', 'chong-sap.log')
        os.makedirs(os.path.dirname(log), exist_ok=True)
        moi = os.path.exists(log) and os.path.getsize(log) > TO_NHAT
        sys.stdout = sys.stderr = open(log, 'w' if moi else 'a', encoding='utf-8')
        print('%s %s' % (datetime.datetime.now().strftime('%d/%m %H:%M:%S'), a.viec))
    if a.viec == 'sao-luu':
        so, bo = sao_luu(a.goc, os.path.join(a.goc, '_sao-luu-nong'), a.orca_cau_hinh, a.orca)
        print('Chep %d tep; bo qua %d tep toan byte 0 hay khong doc duoc%s' % (so, len(bo), (': ' + tom(bo, a.goc)) if bo else ''))
        return 0
    if a.viec == 'khoi-phuc':
        return khoi_phuc(a)
    if a.viec == 'dang-ky':
        return dang_ky(os.path.abspath(__file__), a.goc)
    if a.viec == 'go-bo':
        return go_bo()
    kiem()
    return 0


if __name__ == '__main__':
    sys.exit(main())
