# -*- coding: utf-8 -*-
"""Lối vào của BanViec.exe: bấm đúp là chạy. Không cần gõ lệnh, không cần cài Python, bình thường không phải chọn gì.

Lần đầu chạy, Bàn Việc tự làm hết phần cài đặt:
1. Tìm Claude Code trên máy. Chưa có thì nói rõ cách cài rồi dừng.
2. Đọc cấu hình Syncthing của máy này để biết thư mục làm việc đang đồng bộ về máy chủ, và thư mục Chung\\Claude nếu có.
   Chỉ có một thư mục làm việc thì chọn luôn; có nhiều thì hỏi; không tìm thấy thì mở cửa sổ chọn thư mục.
3. Từ chối chạy trên máy chủ: thư mục kho của máy chủ chỉ để nhận file, Bàn Việc phải chạy trên máy làm việc.
4. Hỏi một câu có cho Bàn Việc tự chạy khi bật máy không (máy cài bằng tệp cài thì tự chạy luôn, không hỏi).
Lựa chọn lưu vào tram.json cạnh BanViec.exe; những lần sau chạy thẳng. Muốn cài lại thì xoá tram.json.

Nhiều tác nhân trên một máy: sửa danh sách "tac_nhan" trong tram.json, ví dụ
    "tac_nhan": [{"ten": "claude-1", "vai": "bao-gia"}, {"ten": "claude-2", "vai": "hop-dong"}, {"ten": "claude-3"}]
Mỗi tác nhân một tên riêng (claude-1 đến claude-5). Tác nhân có vai chỉ nhận việc của vai đó và chỉ làm theo kỹ năng của vai;
tác nhân không ghi vai nhận việc chung. Lúc vào ca, Bàn Việc nạp vai và kỹ năng; thiếu gì thì tác nhân đó không chạy và Bàn Việc nói rõ lý do.
Gõ lệnh như tram.py vẫn được: BanViec.exe "C:\\BaoLongScrap" --mot-lan
"""
import hashlib
import json
import os
import shutil
import subprocess
import re
import sys
import threading
import time
import xml.etree.ElementTree as ET

import drive_ban
import ghi_an_toan as gat
import giao_dien
import giu_tam
import khay
import hop_gui
import lo_claude
import lo_drive
import mot_tien_trinh
import suc_khoe
import ngoai
import syncthing_kem
import tram

GOC = os.path.dirname(sys.executable if getattr(sys, 'frozen', False) else os.path.abspath(__file__))
TEN_EXE = os.path.basename(sys.executable) if getattr(sys, 'frozen', False) else 'BanViec.exe'   # tên file đang chạy: BanViec.exe, hoặc Tram.exe ở máy cài từ trước khi đổi tên
TEN_MOI = os.path.splitext(TEN_EXE)[0] + '.moi.exe'
CAU_HINH = os.path.join(GOC, 'tram.json')
KHOI_DONG = os.path.join(os.environ.get('APPDATA', ''), 'Microsoft', 'Windows', 'Start Menu', 'Programs', 'Startup', 'Tram Bao Long Scrap.cmd')
CHO_MO = 'Đang mở Bàn Việc, chờ vài giây.\nKhông cần bấm lại.'
LOI_CHO_LAU = 'Bàn Việc đang mở ở chế độ nền mà chưa xong. Chờ một phút rồi bấm đúp lại.'
_CHO = {'w': None}      # cửa sổ chờ của lần mở này (B28): đóng trước mọi cửa sổ kế


def dong_cho():
    w, _CHO['w'] = _CHO['w'], None
    if w:
        w.dong()


def _tk():
    dong_cho()
    try:
        import tkinter
        from tkinter import filedialog, messagebox
        r = tkinter.Tk()
        r.withdraw()
        r.attributes('-topmost', True)
        return r, filedialog, messagebox
    except Exception:
        return None, None, None


def bao(chu):
    r, _, mb = _tk()
    if r:
        mb.showinfo('Bàn Việc', chu, parent=r)
        r.destroy()


def hoi_co(chu):
    r, _, mb = _tk()
    if not r:
        return input(chu + ' (c/k): ').strip().lower().startswith('c')
    kq = mb.askyesno('Bàn Việc', chu, parent=r)
    r.destroy()
    return kq


def chon_thu_muc(tieu_de):
    r, fd, _ = _tk()
    if not r:
        return input(tieu_de + ': ').strip().strip('"')
    d = fd.askdirectory(title=tieu_de, mustexist=True, parent=r)
    r.destroy()
    return os.path.normpath(d) if d else ''


def chon_mot(tieu_de, ds):
    """Chọn một trong vài thư mục bằng cửa sổ có danh sách."""
    r, _, _ = _tk()
    if not r:
        for i, d in enumerate(ds, 1):
            print('%d. %s' % (i, d))
        n = input(tieu_de + ' (gõ số): ').strip()
        return ds[int(n) - 1] if n.isdigit() and 0 < int(n) <= len(ds) else ''
    import tkinter
    kq = {'d': ''}
    w = tkinter.Toplevel(r)
    w.title('Bàn Việc')
    w.attributes('-topmost', True)
    tkinter.Label(w, text=tieu_de, padx=12, pady=8, anchor='w', justify='left').pack(fill='x')
    lb = tkinter.Listbox(w, width=70, height=min(8, len(ds)))
    for d in ds:
        lb.insert('end', d)
    lb.selection_set(0)
    lb.pack(padx=12)

    def xong():
        s = lb.curselection()
        kq['d'] = ds[s[0]] if s else ''
        w.destroy()
    tkinter.Button(w, text='Chọn', width=12, command=xong).pack(pady=10)
    w.protocol('WM_DELETE_WINDOW', w.destroy)
    r.wait_window(w)
    r.destroy()
    return kq['d']


def st_tep():
    """Những chỗ Syncthing có thể để file cấu hình trên máy này, chỗ thường gặp trước. Cài kiểu khác (SyncTrayzor, cài cho cả máy) thì file nằm chỗ khác."""
    e, ra = os.environ.get, []
    for goc, phan in (('LOCALAPPDATA', ('Syncthing',)), ('APPDATA', ('Syncthing',)), ('STCONFDIR', ()), ('STHOMEDIR', ()), ('LOCALAPPDATA', ('SyncTrayzor', 'syncthing')),
                      ('APPDATA', ('SyncTrayzor', 'syncthing')), ('USERPROFILE', ('.config', 'syncthing')), ('USERPROFILE', ('.local', 'state', 'syncthing')), ('PROGRAMDATA', ('Syncthing',))):
        p = os.path.join(e(goc), *(phan + ('config.xml',))) if e(goc) else ''
        if p and p not in ra:
            ra.append(p)
    if syncthing_kem.cau_hinh_kem() not in ra:     # Syncthing đi kèm của máy cài bằng tệp cài: xét sau cùng, máy cài tay chạy như cũ
        ra.append(syncthing_kem.cau_hinh_kem())
    return ra


_ST_GOC = {'luc': 0.0, 'ds': []}
_ST_DA = {}


def _st_dang_chay():
    """Những Syncthing đang chạy trên máy này: [(số tiến trình, đường dẫn syncthing.exe)]."""
    if os.name != 'nt':
        return []
    try:
        out = subprocess.run([lo_drive.duong_he_thong('powershell'), '-NoProfile', '-Command', "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-CimInstance Win32_Process -Filter \"Name='syncthing.exe'\" | "
                              "ForEach-Object { $_.ProcessId.ToString() + '|' + $_.ExecutablePath }"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             timeout=30, creationflags=0x08000000).stdout.decode('utf-8', 'replace')
    except Exception:
        return []
    return [(int(a), b.strip()) for a, _, b in (ln.strip().partition('|') for ln in out.splitlines()) if a.isdigit()][:6]


def _thu_muc_hien_hanh(pid):
    """Thư mục hiện hành của một tiến trình khác của cùng người dùng (Windows 64 bit), hoặc ''. Chỉ đọc, đúng cách các trình xem tiến trình vẫn làm:
    hỏi Windows chỗ để khối thông tin của tiến trình, rồi đọc dòng thư mục hiện hành trong đó."""
    if os.name != 'nt':
        return ''
    try:
        import ctypes
        from ctypes import wintypes
        if ctypes.sizeof(ctypes.c_void_p) != 8:
            return ''
        k, nt = ctypes.WinDLL('kernel32', use_last_error=True), ctypes.WinDLL('ntdll')
        k.OpenProcess.restype, k.OpenProcess.argtypes = wintypes.HANDLE, [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        k.ReadProcessMemory.restype = wintypes.BOOL
        k.ReadProcessMemory.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
        k.CloseHandle.argtypes = [wintypes.HANDLE]
        nt.NtQueryInformationProcess.restype = ctypes.c_long
        nt.NtQueryInformationProcess.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p]
        h = k.OpenProcess(0x0400 | 0x0010, False, int(pid))      # chỉ hỏi thông tin và đọc
        if not h:
            return ''
        try:
            def doc(dia_chi, n):
                b, da = ctypes.create_string_buffer(n), ctypes.c_size_t(0)
                if not k.ReadProcessMemory(h, ctypes.c_void_p(dia_chi), b, n, ctypes.byref(da)) or da.value != n:
                    raise OSError('không đọc được')
                return b.raw
            tt = (ctypes.c_void_p * 6)()
            if nt.NtQueryInformationProcess(h, 0, ctypes.byref(tt), ctypes.sizeof(tt), None) != 0 or not tt[1]:
                return ''
            tham_so = int.from_bytes(doc(tt[1] + 0x20, 8), 'little')
            u = doc(tham_so + 0x38, 16)
            dai, vung = int.from_bytes(u[:2], 'little'), int.from_bytes(u[8:], 'little')
            if not 0 < dai <= 2080 or dai % 2 or not vung:
                return ''
            return doc(vung, dai).decode('utf-16-le', 'replace')
        finally:
            k.CloseHandle(h)
    except Exception:
        return ''


def st_goc(tep=''):
    """Những chỗ mà một đường dẫn tương đối trong cấu hình Syncthing có thể được tính từ đó, chỗ chắc nhất trước: thư mục hiện hành của Syncthing đang chạy
    (Syncthing tính đường dẫn tương đối từ đúng chỗ này), thư mục chứa syncthing.exe, thư mục chứa file cấu hình, thư mục riêng của người dùng.
    Danh sách Syncthing đang chạy được nhớ năm phút: hỏi Windows mất cả giây."""
    if time.time() - _ST_GOC['luc'] >= 300:
        ds, ra = _st_dang_chay(), []
        for p in [_thu_muc_hien_hanh(pid) for pid, _exe in ds] + [os.path.dirname(exe) for _pid, exe in ds if exe]:
            if p and os.path.isabs(p) and os.path.normpath(p) not in ra:
                ra.append(os.path.normpath(p))
        _ST_GOC.update(luc=time.time(), ds=ra[:8])
    ra = list(_ST_GOC['ds'])
    for p in (os.path.dirname(tep) if tep else '', os.path.expanduser('~')):
        if p and p != '~' and os.path.isabs(p) and os.path.normpath(p) not in ra:
            ra.append(os.path.normpath(p))
    return ra


def st_duong(duong, tep=''):
    """Chỗ thật trên máy của một thư mục ghi trong cấu hình Syncthing, hoặc '' khi không biết nó nằm đâu.
    Syncthing cho ghi đường dẫn tương đối: thư mục được nhận lúc ô đường dẫn mặc định để trống thì chỉ còn mỗi cái tên ("Chung"). Thư mục đó nằm dưới chỗ
    Syncthing đang chạy, không phải dưới chỗ Bàn Việc chạy. Chỉ nhận chỗ có dấu .stfolder mà Syncthing đặt trong mọi thư mục nó đồng bộ."""
    p = os.path.expandvars(os.path.expanduser(str(duong or '').strip()))
    if not p:
        return ''
    if os.path.isabs(p):
        return os.path.normpath(p)
    da = _ST_DA.get((tep, p))
    if da and os.path.isdir(os.path.join(da, '.stfolder')):
        return da
    for goc in st_goc(tep):
        q = os.path.normpath(os.path.join(goc, p))
        if os.path.isdir(os.path.join(q, '.stfolder')):
            _ST_DA[(tep, p)] = q
            return q
    return ''


def thu_muc_syncthing():
    """Các thư mục Syncthing đang đồng bộ trên máy này: (thư mục làm việc, thư mục Chung\\Claude)."""
    lam, chung = [], ''
    mc = ma_may_chu()   # biết mã máy chủ thì chỉ tính thư mục đang chia sẻ với máy chủ: thư mục mặc định của Syncthing hay thư mục riêng của người dùng không phải thư mục làm việc
    for p in st_tep():
        try:
            root = ET.parse(p).getroot()
        except Exception:
            continue
        for f in root.findall('folder'):
            nhan = (f.get('label') or f.get('id') or '').lower()
            if mc and mc not in [str(d.get('id', '')).upper() for d in f.findall('device')]:
                continue
            duong = st_duong(f.get('path', ''), p)
            if not duong or not os.path.isdir(duong):
                continue
            ten = duong.replace('/', '\\').rstrip('\\').lower()
            if ten.endswith('\\chung\\claude') or ten.endswith('\\chung') or nhan.startswith('chung'):
                chung = chung or (duong if ten.endswith('claude') else (os.path.join(duong, 'Claude') if os.path.isdir(os.path.join(duong, 'Claude')) else duong))
            elif duong not in lam:
                lam.append(duong)
        if lam or chung:
            break
    return lam, chung


def chung_gan(thu_muc):
    """Thư mục Chung\\Claude nằm cạnh thư mục làm việc, khi không đọc được cấu hình Syncthing của máy (Syncthing cài kiểu khác, chạy bằng tài khoản khác).
    Chỉ nhận thư mục có dấu của máy chủ: bản trạng thái, hoặc thư mục tram, vai, ky-nang."""
    def la_chung(p):
        return os.path.isdir(p) and any(os.path.exists(os.path.join(p, x)) for x in ('trang-thai.json', 'tram', 'vai', 'ky-nang'))
    cha = os.path.dirname(os.path.normpath(thu_muc or ''))
    for goc in (cha, os.path.dirname(cha)):
        try:
            ten_ds = sorted(os.listdir(goc)) if goc else []
        except OSError:
            continue
        for t in ten_ds:
            if t.lower().startswith('chung'):
                for p in (os.path.join(goc, t, 'Claude'), os.path.join(goc, t)):
                    if la_chung(p):
                        return p
    return ''


_NHA = {'luc': 0.0, 'ds': []}


def chung_trong_nha():
    """Thư mục Chung\\Claude nằm trong thư mục riêng của người dùng máy này (Syncthing tự nhận thư mục thì đặt ở đó), tìm sâu hai tầng.
    Chỉ tìm trong thư mục riêng: đó là nơi chỉ người dùng này ghi được, nên một thư mục giả tên Chung ở chỗ khác trên ổ không lừa được Bàn Việc.
    Kết quả được nhớ năm phút, để lúc chưa thấy máy chủ Bàn Việc không quét ổ liên tục."""
    if time.time() - _NHA['luc'] < 300:
        return list(_NHA['ds'])
    def con(goc):
        try:
            return sorted(t for t in os.listdir(goc) if os.path.isdir(os.path.join(goc, t)))
        except OSError:
            return []
    nha, ra = os.path.expanduser('~'), []
    for goc in [nha] + [os.path.join(nha, t) for t in con(nha) if not t.startswith('.') and t.lower() != 'appdata'][:80]:
        for t in con(goc):
            if t.lower().startswith('chung'):
                for p in (os.path.join(goc, t, 'Claude'), os.path.join(goc, t)):
                    if os.path.isfile(os.path.join(p, 'trang-thai.json')) and p not in ra:
                        ra.append(p)
                        break
    _NHA.update(luc=time.time(), ds=ra[:6])
    return list(_NHA['ds'])


def nhan_chung(duong):
    """Người dùng tự chỉ chỗ thư mục Chung (dán đường dẫn lấy trong Syncthing). Trả về thư mục Chung\\Claude dùng được; ném ValueError kèm câu nói khi không phải."""
    s = str(duong or '').strip().strip('"').strip()
    p = os.path.normpath(os.path.expandvars(os.path.expanduser(s))) if s else ''
    if not p or not os.path.isabs(p) or not os.path.isdir(p):
        raise ValueError('Không thấy thư mục đó trên máy này. Chép đúng dòng Đường dẫn của thư mục Chung trong Syncthing.')
    for q in (os.path.join(p, 'Claude'), p, os.path.join(p, 'Chung', 'Claude')):
        if os.path.isfile(os.path.join(q, 'trang-thai.json')):
            return q
    raise ValueError('Thư mục đó không phải thư mục Chung của công ty: trong đó không có Claude\\trang-thai.json. Xem lại đường dẫn của thư mục Chung trong Syncthing.')


def chan_doan(thu_muc):
    """Máy này thấy gì: file cấu hình Syncthing nào đọc được, trong đó có những thư mục nào, và những chỗ đã thử tìm thư mục Chung. Không có khoá hay mật khẩu nào trong này."""
    mc, st = ma_may_chu(), {'tep': '', 'thu_muc': []}
    for p in st_tep():
        try:
            root = ET.parse(p).getroot()
        except Exception:
            continue
        st['tep'] = p
        for f in root.findall('folder')[:8]:
            ghi = f.get('path', '')
            duong = st_duong(ghi, p)
            st['thu_muc'].append({'nhan': (f.get('label') or f.get('id') or '')[:40], 'duong': (duong or ghi)[:200], 'co': bool(duong) and os.path.isdir(duong),
                                  'may_chu': bool(mc) and mc in [str(d.get('id', '')).upper() for d in f.findall('device')]})
        if not all(x['co'] for x in st['thu_muc']):
            st['goc'] = [g[:200] for g in st_goc(p)][:8]      # những chỗ đã thử tính đường dẫn tương đối từ đó
        break
    return {'st': st, 'canh': chung_gan(thu_muc)[:200], 'nha': [p[:200] for p in chung_trong_nha()], 'co_ma_may_chu': bool(mc)}


def may_nay_gon(d):
    """Bản của d để ghi may-nay.json dưới 7500 byte UTF-8: rút phần chẩn đoán theo thứ tự nha, st.goc, st.thu_muc, canh, st
    (contracts/may-nay-claude.md mục 1). Không sửa d."""
    g = dict(d)
    if isinstance(g.get('st'), dict):
        g['st'] = dict(g['st'])
    for k in (('nha',), ('st', 'goc'), ('st', 'thu_muc'), ('canh',), ('st',)):
        if len(json.dumps(dict(g, v=1, luc=int(time.time())), ensure_ascii=False).encode('utf-8')) <= 7500:
            break
        (g.get('st') if len(k) == 2 and isinstance(g.get('st'), dict) else g if len(k) == 1 else {}).pop(k[-1], None)
    return g


def ghi_may_nay(thu_muc, d, truoc=None):
    """Kể tình trạng của máy này về máy chủ: một file nhỏ trong hộp thư, tự đồng bộ về. Người điều hành nhờ đó biết Bàn Việc ở bàn này chưa thấy thư mục Chung
    mà không phải tới tận máy. Chỉ ghi khi nội dung đổi hoặc đã quá mười phút. Trả về (nội dung, lúc ghi) để lượt sau so."""
    now = time.time()
    if truoc and truoc[0] == d and now - truoc[1] < 600:
        return truoc
    p = os.path.join(thu_muc, tram.HOP_THU, 'may-nay.json')
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        gat.ghi_json(p, dict(d, v=1, luc=int(now)), ma_hoa='utf-8', xuong_dong='\n', ensure_ascii=False)
    except OSError:
        return truoc
    return d, now


def _tuoi_chung(p):
    """Bản trạng thái máy chủ trong một thư mục Chung\\Claude đã cũ bao nhiêu giây; không có thì None."""
    try:
        return max(0.0, time.time() - os.path.getmtime(os.path.join(p, 'trang-thai.json'))) if p else None
    except OSError:
        return None


def tim_chung(thu_muc, dang_co=''):
    """Thư mục Chung\\Claude dùng được nhất lúc này: trong các chỗ tìm thấy (cấu hình đang ghi, Syncthing của máy, cạnh thư mục làm việc), lấy chỗ có bản
    trạng thái máy chủ mới nhất. Cấu hình trỏ vào một thư mục cũ không còn đồng bộ thì chỗ đang đồng bộ thật sẽ thắng."""
    ung = []
    for p in (dang_co, thu_muc_syncthing()[1], chung_gan(thu_muc)) + tuple(chung_trong_nha()):
        if p and os.path.isdir(p) and p not in ung:
            ung.append(p)
    if not ung:
        return ''
    return min(ung, key=lambda p: (_tuoi_chung(p) is None, _tuoi_chung(p) or 0, ung.index(p)))


# ---------- máy mới xin nối vào kho: Bàn Việc tự thêm máy chủ vào Syncthing của máy này, rồi chờ người điều hành duyệt trên trang điều hành ----------
_MA_MAY = re.compile(r'\b([A-Z2-7]{7}(?:-[A-Z2-7]{7}){7})\b')


def ma_may_chu():
    """Mã Syncthing của máy chủ, ghi trong file may-chu.txt đi cùng BanViec.exe."""
    try:
        with open(os.path.join(GOC, 'may-chu.txt'), encoding='utf-8-sig') as f:
            m = _MA_MAY.search(f.read(2000).upper())
        return m.group(1) if m else ''
    except OSError:
        return ''


def st_may_nay(duong, body=None, method=None):
    """Gọi Syncthing đang chạy trên máy này. Khoá lấy từ file cấu hình của chính nó, không in ra đâu.
    Bản ở một cấu hình không nối được (đã tắt) thì thử cấu hình kế; bản đã trả lời mà báo lỗi (HTTPError) thì ném ngay, không gửi sang bản khác."""
    import ssl
    import urllib.error
    import urllib.request
    loi = None
    for tep in st_tep():
        try:
            gui = ET.parse(tep).getroot().find('gui')
        except Exception:
            continue
        cong = (gui.findtext('address') or '127.0.0.1:8384').strip().rsplit(':', 1)[-1]
        goc_url = ('https' if gui.get('tls') == 'true' else 'http') + '://127.0.0.1:' + cong
        q = urllib.request.Request(goc_url + duong, data=json.dumps(body).encode('utf-8') if body is not None else None,
                                   headers={'X-API-Key': gui.findtext('apikey') or '', 'Content-Type': 'application/json'},
                                   method=method or ('POST' if body is not None else 'GET'))
        ctx = ssl._create_unverified_context() if goc_url.startswith('https') else None
        try:
            r = urllib.request.urlopen(q, timeout=8, context=ctx)
        except urllib.error.HTTPError:
            raise
        except OSError as e:          # URLError (không nối được) cũng là OSError
            loi = e
            continue
        with r:
            t = r.read().decode('utf-8')
        return json.loads(t) if t.strip() else None
    raise loi or OSError('Máy này chưa có Syncthing.')


_ST_MA = {}
_SK = {}          # suc_khoe nhớ giữa các lần kiểm


def bat_lo_drive(thu_muc, vong=True, **k):
    """Bản 63: dựng luồng tự lo Google Drive cho bàn này (lo_drive.LoDrive), đặt vào giao_dien.S['lo_drive'] và chạy vòng nền mỗi giây:
    lượt kiểm chỉ đọc 5 phút một lần (mười giây một lần sau khi người dùng bấm nút), tự bắt đầu khi có phiên hợp lệ và khoá thu_muc_drive vừa về."""
    ld = lo_drive.LoDrive(thu_muc, phien=giao_dien.phien_hop_le, ghi=lambda s: giao_dien.ghi('tram', s),
                          tai_khoan=lambda: giao_dien.khoa.doc(thu_muc), **k)     # bàn kế toán (theo tài khoản trên máy): luồng không làm gì
    giao_dien.S['lo_drive'] = ld
    if vong:
        threading.Thread(target=ld.vong, args=(giao_dien.phien_hop_le,), daemon=True).start()
    return ld


def gop_van_de(vd):
    """Gộp mã vấn đề của luồng tự lo Drive vào danh sách của lượt tự kiểm mỗi phút (cùng dạng ma, text, lam, so của suc_khoe)."""
    ld = giao_dien.S.get('lo_drive')
    try:
        return list(vd) + (ld.van_de() if ld else [])
    except Exception:
        return list(vd)


def st_ma(thu_muc):
    """Mã Syncthing của thư mục làm việc trên máy này (đọc từ cấu hình Syncthing), hoặc None."""
    ma = _ST_MA.get(thu_muc)
    if not ma:
        dich = os.path.normcase(os.path.normpath(thu_muc))
        for tep in st_tep():
            try:
                root = ET.parse(tep).getroot()
            except Exception:
                continue
            for f in root.findall('folder'):
                if os.path.normcase(st_duong(f.get('path', ''), tep)) == dich and f.get('id'):
                    ma = _ST_MA[thu_muc] = f.get('id')
                    break
            if ma:
                break
    return ma


def st_chan_xoa(thu_muc):
    """Máy chủ xoá bản của nó thì file trên máy này không được mất theo: bật ignoreDelete cho thư mục làm việc trong Syncthing của máy này.
    Máy này vẫn nhận file mới và bản sửa từ máy chủ; xoá trên máy này vẫn báo về máy chủ như cũ (máy chủ giữ bản cũ). Thư mục Chung không đổi.
    Trả về True khi chặn đang bật."""
    import urllib.parse
    try:
        ma = st_ma(thu_muc)
        if not ma:
            return False
        duong = '/rest/config/folders/' + urllib.parse.quote(ma, safe='')
        f = st_may_nay(duong)
        if isinstance(f, dict) and f.get('ignoreDelete') is not True:
            st_may_nay(duong, {'ignoreDelete': True}, 'PATCH')
            f = st_may_nay(duong)
        return isinstance(f, dict) and f.get('ignoreDelete') is True
    except Exception:
        return False


def st_quet_ngay(thu_muc, con=()):
    """Bảo Syncthing trên máy này quét ngay vài thư mục con của thư mục làm việc, thay vì chờ nó tự thấy (mặc định mười giây).
    Gọi sau khi Bàn Việc vừa ghi một phiếu hay một file: thứ vừa ghi lên đường về máy chủ liền. Chạy nền, hỏng thì thôi: Syncthing vẫn tự thấy như cũ."""
    import urllib.parse

    def lam():
        try:
            ma = st_ma(thu_muc)
            if ma:
                st_may_nay('/rest/db/scan?folder=' + urllib.parse.quote(ma, safe='') + ''.join('&sub=' + urllib.parse.quote(c, safe='') for c in con), {}, 'POST')
        except Exception:
            pass
    threading.Thread(target=lam, daemon=True).start()


def st_cho_thu_muc_moi():
    """Syncthing trên Windows để trống ô "đường dẫn mặc định": thư mục máy chủ chia sẻ được nhận với đường dẫn chỉ là cái tên, tức nằm ngay trong chỗ cài Syncthing.
    Trước khi xin nối, đặt ô đó về thư mục riêng của người dùng, để thư mục làm việc và thư mục Chung nằm ở chỗ người dùng tìm thấy được.
    Chỉ đặt khi ô đang trống; người dùng đã chọn chỗ khác thì giữ nguyên. Trả về True khi vừa đặt."""
    try:
        d = st_may_nay('/rest/config/defaults/folder')
        if isinstance(d, dict) and not str(d.get('path') or '').strip():
            d['path'] = '~'
            st_may_nay('/rest/config/defaults/folder', d, 'PUT')
            return True
    except Exception:
        pass
    return False


CHO_DUYET_LAU = 600     # giây: chờ duyệt quá chừng này thì đổi lời (B28 FR-010)


def loi_cho_duyet(ma, da_cho):
    """Lời của cửa sổ chờ duyệt. Quá mười phút: người điều hành chưa duyệt, cứ để máy bật."""
    if da_cho > CHO_DUYET_LAU:
        return ('Người điều hành chưa duyệt máy này. Cứ để máy bật và cửa sổ này mở; được duyệt là Bàn Việc tự chạy tiếp.\n\n'
                'Mã máy này: %s\n\nNhắn người điều hành mở trang điều hành, mục Cần để ý, rồi bấm "Duyệt máy này".' % ma)
    return 'Báo người điều hành mở trang điều hành, mục Cần để ý, rồi bấm "Duyệt máy này".\n\nMã máy này: %s\n\nCứ để cửa sổ này mở. Được duyệt là Bàn Việc tự chạy tiếp, thường sau một hai phút.' % ma


def mo_lai():
    """Lời khi người dùng thôi chờ lúc cài lần đầu: Bàn Việc chưa chạy, mở lại bằng cách nào."""
    cach = 'Bấm đúp lối tắt Bàn Việc trên Desktop' if syncthing_kem.la_goc_cai(GOC) else 'Bấm đúp BanViec.exe'
    return 'Bàn Việc chưa chạy vì chưa cài xong.\n\n%s để mở lại và làm tiếp. Vẫn kẹt thì nhắn người điều hành.' % cach


def xin_noi():
    """Máy chưa đồng bộ thư mục nào: thêm máy chủ vào Syncthing của máy này (tự nhận thư mục máy chủ chia sẻ), rồi chờ được duyệt.

    Trả về danh sách thư mục làm việc khi đã được duyệt, [] nếu người dùng thôi chờ, None nếu không tự làm được (thiếu may-chu.txt hay Syncthing)."""
    mc = ma_may_chu()
    if not mc:
        return None
    st_cho_thu_muc_moi()
    try:
        toi = st_may_nay('/rest/system/status')['myID']
        cu = next((d for d in st_may_nay('/rest/config/devices') if d.get('deviceID') == mc), None)
        if cu is None:
            d = st_may_nay('/rest/config/defaults/device')
            d.update(deviceID=mc, name='May chu Bao Long Scrap', autoAcceptFolders=True)
            st_may_nay('/rest/config/devices', d)
        elif not cu.get('autoAcceptFolders'):
            cu['autoAcceptFolders'] = True
            st_may_nay('/rest/config/devices/' + mc, cu, 'PUT')
    except Exception:
        return None
    dong_cho()
    try:
        import tkinter
        r = tkinter.Tk()
    except Exception:
        return None
    r.title('Bàn Việc Bảo Long Scrap')
    r.geometry('520x250')
    r.attributes('-topmost', True)
    tkinter.Label(r, text='Đã gửi yêu cầu nối máy này tới máy chủ', font=('Segoe UI', 13, 'bold'), anchor='w').pack(fill='x', padx=18, pady=(16, 6))
    nhan = tkinter.Label(r, justify='left', anchor='w', wraplength=480, font=('Segoe UI', 10), text=loi_cho_duyet(toi[:7], 0))
    nhan.pack(fill='x', padx=18)
    kq, bat_dau = {'lam': []}, time.monotonic()

    def nhip():
        lam, _chung = thu_muc_syncthing()
        if lam:
            kq['lam'] = lam
            r.destroy()
        else:
            nhan.config(text=loi_cho_duyet(toi[:7], time.monotonic() - bat_dau))
            r.after(3000, nhip)
    tkinter.Button(r, text='Thôi, để sau', font=('Segoe UI', 10), command=r.destroy).pack(side='bottom', pady=14)
    r.after(3000, nhip)
    r.mainloop()
    return kq['lam']


CHO_DONG_BO = ('Đường đồng bộ của máy này chưa lên, nên Bàn Việc chưa nối được với máy chủ.\n\n'
               'Bàn Việc đang tự thử lại, cứ để cửa sổ này mở. Chờ quá mười phút mà vẫn vậy thì nhắn người điều hành.')
DONG_BO_CU = ('Máy này còn cài đặt đồng bộ của một lần cài trước, mà phần đó đang không chạy, nên Bàn Việc chưa nối được với máy chủ.\n\n'
              'Nhắn người điều hành để được giúp. Cứ để cửa sổ này mở: phần đó chạy lại là Bàn Việc tự đi tiếp.')
THIEU_MAY_CHU = 'Tệp cài thiếu thông tin máy chủ, nên Bàn Việc chưa nối được với máy chủ.\n\nNhắn người điều hành gửi lại tệp cài.'
_DONG_BO = {'kq': ''}   # chữ ngắn bat_neu_can trả lần gần nhất (main, nút Thử lại)


def cho_dong_bo():
    """B28 FR-006: máy cài bằng tệp cài mà đồng bộ chưa trả lời nên chưa xin nối được. Không hỏi chọn thư mục: chờ tiếp, tự kiểm lại
    ba giây một lần, nút Thử lại bật lại phần đồng bộ đi kèm. True khi đồng bộ đã lên (gọi lại xin_noi), False khi người dùng thôi."""
    dong_cho()
    try:
        import tkinter
        r = tkinter.Tk()
    except Exception:
        return False
    kq = {'len': False, 'xong': False, 'dang_thu': False}

    def kiem():          # luồng riêng: hỏi đồng bộ có thể chờ tới tám giây, cửa sổ không được đứng
        while not kq['xong']:
            time.sleep(3)
            try:
                if thu_muc_syncthing()[0] or (ma_may_chu() and st_may_nay('/rest/config/devices') is not None):
                    kq['len'] = True
                    return
            except Exception:
                pass

    def thu_lai():
        if kq['dang_thu']:
            return
        kq['dang_thu'] = True

        def lam():
            try:
                _DONG_BO['kq'] = syncthing_kem.bat_neu_can()
            except Exception:
                pass
            kq['dang_thu'] = False
        threading.Thread(target=lam, daemon=True).start()
    r.title('Bàn Việc')
    r.geometry('520x240')
    r.attributes('-topmost', True)
    tkinter.Label(r, text='Đang chờ đường đồng bộ của máy này', font=('Segoe UI', 13, 'bold'), anchor='w').pack(fill='x', padx=18, pady=(16, 6))
    nhan = tkinter.Label(r, justify='left', anchor='w', wraplength=480, font=('Segoe UI', 10))
    nhan.pack(fill='x', padx=18)
    hang = tkinter.Frame(r)
    hang.pack(side='bottom', pady=14)
    tkinter.Button(hang, text='Thử lại', font=('Segoe UI', 10), width=12, command=thu_lai).pack(side='left', padx=6)
    tkinter.Button(hang, text='Thôi, để sau', font=('Segoe UI', 10), width=12, command=r.destroy).pack(side='left', padx=6)

    def nhip():
        if kq['len']:
            r.destroy()
            return
        nhan.config(text=THIEU_MAY_CHU if not ma_may_chu() else DONG_BO_CU if _DONG_BO['kq'] == 'co-ban-khac-khong-chay' else CHO_DONG_BO)
        r.after(500, nhip)
    nhip()
    threading.Thread(target=kiem, daemon=True).start()
    r.mainloop()
    kq['xong'] = True
    return kq['len']


def ten_nhan_vien(thu_muc):
    """Tên nhân viên của thư mục làm việc: máy chủ đặt nhãn thư mục là Kho-<tên>. Thư mục trên máy có thể mang tên khác hẳn."""
    dich = os.path.normcase(os.path.normpath(thu_muc))
    for tep in st_tep():
        try:
            root = ET.parse(tep).getroot()
        except Exception:
            continue
        for f in root.findall('folder'):
            nhan = (f.get('label') or f.get('id') or '').strip()
            if nhan.lower().startswith('kho-') and len(nhan) > 4 and os.path.normcase(st_duong(f.get('path', ''), tep)) == dich:
                return nhan[4:]
    return ''


def nhan_tu_may_chu():
    """Cho Syncthing của máy này tự nhận thư mục máy chủ chia sẻ (thư mục Chung), để người dùng khỏi phải mở Syncthing bấm nhận."""
    mc = ma_may_chu()
    if not mc:
        return False
    try:
        cu = next((d for d in st_may_nay('/rest/config/devices') if d.get('deviceID') == mc), None)
        if cu is not None and not cu.get('autoAcceptFolders'):
            cu['autoAcceptFolders'] = True
            st_may_nay('/rest/config/devices/' + mc, cu, 'PUT')
        return cu is not None
    except Exception:
        return False


def _ascii(chu):
    """Byte đúng như open(p, 'w', encoding='ascii', errors='replace') vẫn ghi trước nay (xuống dòng theo hệ điều hành), để ghi qua ghi_an_toan."""
    return chu.replace('\n', os.linesep).encode('ascii', 'replace')


def cai_tu_chay():
    # gốc cố định nằm trong hồ sơ người dùng (tên có thể có dấu): ghi biến %LOCALAPPDATA% để tệp vẫn thuần ascii, cmd tự mở rộng
    goc, exe = (r'%LOCALAPPDATA%\BanViec', '%LOCALAPPDATA%\\BanViec\\' + TEN_EXE) if syncthing_kem.la_goc_cai(GOC) else (GOC, os.path.join(GOC, TEN_EXE))
    try:
        os.makedirs(os.path.dirname(KHOI_DONG), exist_ok=True)
        gat.ghi_de(KHOI_DONG, _ascii('@echo off\r\ncd /d "%s"\r\nstart "BanViec" "%s" --nen\r\n' % (goc, exe)))
        return True
    except OSError:
        return False


def la_may_chu():
    """Máy này là máy chủ (có kho mã của trung tâm): không làm Bàn Việc, không tự cài Claude Code."""
    return os.path.isdir(r'C:\Kho\_DAU-NAO')


def bat_lo_claude():
    """Bật luồng tự lo Claude Code ngay khi chắc chỉ có một Bàn Việc trực (R3): tìm, cài khi máy chưa có, kiểm đăng nhập.
    Chạy ở luồng riêng: lượt cài lỗi hay treo không làm Bàn Việc thoát hay chậm khởi động. Máy chủ thì không bật (C9)."""
    if la_may_chu():
        return None
    try:
        lo = lo_claude.LoClaude(ghi=lambda s: giao_dien.ghi('tram', s))
        lo.bat_dau()
    except Exception as e:
        print('Không bật được phần tự lo Claude Code: %s' % e, flush=True)
        return None
    giao_dien.S['lo_claude'] = lo
    return lo


def cai_dat():
    """Lần chạy đầu: tự tìm mọi thứ, chỉ hỏi khi không tự quyết được."""
    if la_may_chu():
        bao('Đây là máy chủ, không phải máy làm việc.\n\nChép thư mục chứa BanViec.exe sang máy làm việc của nhân viên rồi bấm đúp BanViec.exe ở đó.')
        return None
    lam, chung = thu_muc_syncthing()
    tm = ''
    while not lam:
        moi = xin_noi()   # máy mới: tự xin nối, chờ người điều hành duyệt trên trang điều hành
        if moi == []:
            bao(mo_lai())
            return None
        if moi:
            lam, chung = thu_muc_syncthing()
            break
        if not syncthing_kem.la_goc_cai(GOC):     # Bàn Việc chép tay: hỏi chọn thư mục như trước
            bao('Không tìm thấy thư mục làm việc nào đang đồng bộ về máy chủ.\n\nNếu máy đã đồng bộ, chọn thư mục làm việc ở cửa sổ tiếp theo. Nếu chưa, bấm đúp tệp cài Cai-Ban-Viec.exe người điều hành gửi: nó cài sẵn mọi thứ.')
            tm = chon_thu_muc('Chọn thư mục làm việc đang đồng bộ về máy chủ')
            break
        if not cho_dong_bo():                     # B28: máy cài bằng tệp cài không bao giờ hỏi chọn thư mục; chờ đồng bộ lên rồi xin nối lại
            bao(mo_lai())
            return None
        lam, chung = thu_muc_syncthing()
    if lam:
        tm = lam[0] if len(lam) == 1 else chon_mot('Máy này đồng bộ nhiều thư mục. Chọn thư mục làm việc của bạn:', lam)
    if not tm or not os.path.isdir(tm):
        return None
    c = {'thu_muc': tm, 'chung': chung or chung_gan(tm), 'tac_nhan': [{'ten': 'claude-1'}]}
    co_dinh = syncthing_kem.la_goc_cai(GOC)      # cài bằng tệp cài: tự chạy khi bật máy, không hỏi
    c['tu_chay'] = (co_dinh or hoi_co('Cho Bàn Việc tự chạy mỗi khi bật máy?\n\nNên chọn Yes: như vậy việc người điều hành giao luôn có người nhận.')) and cai_tu_chay()
    luu = False
    try:
        gat.ghi_json(CAU_HINH, c, bak=True, ma_hoa='utf-8', ensure_ascii=False, indent=1)
        luu = (doc_cau_hinh() or {}).get('thu_muc') == tm          # B28 FR-008: chỉ báo xong khi đọc lại được đúng cái vừa ghi
    except OSError:
        pass
    if not luu:
        bao('Bàn Việc chưa lưu được cài đặt vào máy này (ổ đầy, hay không có quyền ghi cạnh BanViec.exe), nên lần mở sau sẽ hỏi lại.\n\n'
            'Lần này Bàn Việc vẫn chạy với thư mục làm việc: %s' % tm)
        return c
    bao('Đã cài xong Bàn Việc.\n\nThư mục làm việc: %s%s%s\n\nBàn Việc chạy ngầm, đóng cửa sổ của nó Bàn Việc vẫn trực. %s để mở lại cửa sổ; muốn Bàn Việc nghỉ thì bấm Thoát Bàn Việc (thẻ Máy này, hay bấm phải biểu tượng Bàn Việc cạnh đồng hồ).' % (
        tm, ('\nKỹ năng chung: ' + chung) if chung else '', '\nTự chạy khi bật máy: có' if c['tu_chay'] else '',
        'Bấm đúp lối tắt Bàn Việc trên Desktop' if co_dinh else 'Bấm đúp BanViec.exe'))
    return c


# ---------- Bàn Việc tự cập nhật: máy chủ đặt bản mới vào Chung\Claude\tram, Syncthing đưa về, Bàn Việc tự thay mình ----------
BAN_MOI = 'tram'   # thư mục con của Chung\Claude chứa bản mới và phien-ban.json
TEP_BAN_MOI = 'Tram.exe'   # bản mới trong thư mục đó giữ tên cũ, để máy cài từ trước khi đổi tên vẫn tìm thấy


def _bam(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


CAP_NHAT = 'cap-nhat'   # trong _hop-thu của thư mục làm việc: máy chủ đặt bản mới vào đây cho bàn chưa tự cập nhật được qua thư mục Chung


def _ban_trong(d, phai_moi_hon=False):
    """Bản BanViec.exe trong một thư mục (Tram.exe kèm phien-ban.json) nếu nó khác bản đang chạy: (đường dẫn, số bản), hoặc None.
    Chỉ nhận khi file đã về trọn và đúng mã băm máy chủ ghi. Không bao giờ nhận bản có số nhỏ hơn bản đang chạy; `phai_moi_hon` thì số bản phải lớn hơn hẳn."""
    try:
        with open(os.path.join(d, 'phien-ban.json'), encoding='utf-8') as f:
            j = json.load(f)
        p = os.path.join(d, TEP_BAN_MOI)
        bam = str(j.get('sha256', '')).lower()
        so = j.get('phien_ban')
        so = so if isinstance(so, int) and not isinstance(so, bool) else 0
        if len(bam) != 64 or os.path.getsize(p) != int(j.get('size', -1)):
            return None
        if (so and so < tram.PHIEN_BAN) or (phai_moi_hon and so <= tram.PHIEN_BAN):
            return None
        if _bam_toi() == bam or _bam(p) != bam:
            return None
        return p, so
    except (OSError, ValueError, TypeError):
        return None


_TOI = {}


def _bam_toi():
    """Mã băm của file BanViec.exe đang chạy. File đang chạy không đổi được, nên chỉ băm một lần."""
    if _TOI.get('tep') != sys.executable:
        _TOI.update(tep=sys.executable, bam=_bam(sys.executable))
    return _TOI['bam']


def ban_da_cai():
    """Những BanViec.exe khác đã cài trên máy này (đang chạy, hoặc được đặt tự chạy lúc bật máy), không tính chính file này: [(đường dẫn, [số tiến trình])].
    Chỉ nhận chỗ có tram.json nằm cạnh: đó mới là một Bàn Việc đã cài."""
    toi, ra = os.path.normcase(os.path.normpath(sys.executable)), {}
    try:
        out = subprocess.run([lo_drive.duong_he_thong('powershell'), '-NoProfile', '-Command', "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-CimInstance Win32_Process -Filter \"Name='BanViec.exe' OR Name='Tram.exe'\" | "
                              "ForEach-Object { $_.ProcessId.ToString() + '|' + $_.ExecutablePath }"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             timeout=30, creationflags=0x08000000).stdout.decode('utf-8', 'replace')
    except Exception:
        out = ''
    for ln in out.splitlines():
        pid, _, p = ln.strip().partition('|')
        if pid.isdigit() and p and os.path.normcase(os.path.normpath(p)) != toi:
            ra.setdefault(os.path.normpath(p), []).append(int(pid))
    try:
        with open(KHOI_DONG, encoding='ascii', errors='replace') as f:
            m = re.search(r'start "[^"]*" "([^"]+)"', f.read(2000))
        p = m.group(1) if m else ''
        if p.upper().startswith('%LOCALAPPDATA%\\'):          # chỉ dạng cai_tu_chay ghi cho máy cài bằng tệp cài
            p = os.environ.get('LOCALAPPDATA', '') + p[len('%LOCALAPPDATA%'):]
        p = os.path.normpath(p) if p else ''
        if p and os.path.normcase(p) != toi:
            ra.setdefault(p, [])
    except OSError:
        pass
    return [(p, pid) for p, pid in ra.items() if os.path.isfile(p) and os.path.isfile(os.path.join(os.path.dirname(p), 'tram.json'))]


def tiep_quan(nen=False):
    """File này vừa được tải về và bấm chạy ở một chỗ khác chỗ đã cài (cạnh nó không có tram.json, mà máy đã có một Bàn Việc cài sẵn): dừng bản đã cài,
    chép chính mình đè lên nó, rồi chạy bản ở chỗ đã cài. Người dùng chỉ tải một file và bấm đúp; không phải tìm thư mục cũ, không phải cài lại.
    Trả về True khi đã chuyển giao xong (file này thoát)."""
    if not getattr(sys, 'frozen', False) or os.path.exists(CAU_HINH):
        return False
    try:
        ds = ban_da_cai()
        if not ds:
            return False
        dich, pid_ds = ds[0]
        if _bam(dich) != _bam_toi():
            for pid in pid_ds:
                subprocess.run([os.path.join(lo_drive.thu_muc_he_thong(), 'taskkill.exe'), '/F', '/PID', str(pid)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20, creationflags=0x08000000)
            for _ in range(40):                 # bản cũ vừa dừng, Windows nhả file chậm vài giây
                tam = gat.ten_tam(dich)
                try:
                    shutil.copyfile(sys.executable, tam)
                    gat.thay_tam(tam, dich)
                    break
                except OSError:
                    gat.xoa_tam(tam)               # chép hỏng giữa chừng: không để mỗi lần thử một bản exe; xoá không được cũng thử tiếp
                    time.sleep(0.5)
            else:
                return False
        moi_truong = {k: v for k, v in os.environ.items() if not k.upper().startswith(('_MEI', '_PYI'))}
        moi_truong['PYINSTALLER_RESET_ENVIRONMENT'] = '1'
        subprocess.Popen([dich] + (['--nen'] if nen else []), cwd=os.path.dirname(dich), env=moi_truong, creationflags=0x08000000 | 0x00000008, close_fds=True)
        return True
    except Exception:
        return False


def ban_moi(chung, thu_muc=''):
    """Đường dẫn bản BanViec.exe mới hơn bản đang chạy, hoặc None. Hai nơi: thư mục Chung\\Claude\\tram (đường chính), và hộp thư của chính thư mục làm việc
    (máy chủ đặt bản mới vào đó khi thấy bàn này chạy bản cũ quá lâu, thường vì máy chưa thấy thư mục Chung). Có cả hai thì lấy bản số lớn hơn."""
    if not getattr(sys, 'frozen', False):
        return None
    ung = [x for x in ((_ban_trong(os.path.join(chung, BAN_MOI)) if chung else None),
                       (_ban_trong(os.path.join(thu_muc, tram.HOP_THU, CAP_NHAT), True) if thu_muc else None)) if x]
    return max(ung, key=lambda x: x[1])[0] if ung else None


def ban_moi_gi(p):
    """Bản mới có gì so với bản đang chạy: những dòng trong phiếu nằm cạnh file cài mới. Không đọc được thì danh sách rỗng."""
    try:
        with open(os.path.join(os.path.dirname(p), 'phien-ban.json'), encoding='utf-8') as f:
            return tram.thay_doi_sach(json.load(f).get('thay_doi'), tram.PHIEN_BAN)
    except (OSError, ValueError, AttributeError):
        return []


def dang_lam_viec(thu_muc):
    """Có trợ lý nào đang làm dở một việc không. Đang làm thì chưa cập nhật, để không cắt ngang."""
    d = os.path.join(thu_muc, tram.HOP_THU, 'dang-lam')
    try:
        return any(f.endswith('.md') for x in os.listdir(d) if os.path.isdir(os.path.join(d, x)) for f in os.listdir(os.path.join(d, x)))
    except OSError:
        return False


def cap_nhat(p, nen=True):
    """Thay BanViec.exe bằng bản mới rồi chạy lại. Một file lệnh nhỏ chờ Bàn Việc thoát, đổi file, mở lại. Trả về False nếu không làm được."""
    moi = os.path.join(GOC, TEN_MOI)
    lenh = os.path.join(GOC, 'cap-nhat.cmd')
    try:
        gat.chep(p, moi)
        gat.ghi_de(lenh, _ascii(('@echo off\r\ncd /d "%~dp0"\r\nset n=0\r\n:lap\r\nping -n 2 127.0.0.1 >nul\r\nmove /y "{m}" "{e}" >nul 2>&1 && goto xong\r\n'
                     'set /a n+=1\r\nif %n% lss 40 goto lap\r\ndel "{m}" >nul 2>&1\r\n:xong\r\nstart "" "{e}"').format(m=TEN_MOI, e=TEN_EXE) + (' --nen' if nen else '') + '\r\ndel "%~f0"\r\n'))
        # BanViec.exe là bản đóng gói một file: bản mới phải khởi động với môi trường sạch, không thừa hưởng thư mục giải nén của bản cũ
        moi_truong = {k: v for k, v in os.environ.items() if not k.upper().startswith(('_MEI', '_PYI'))}
        moi_truong['PYINSTALLER_RESET_ENVIRONMENT'] = '1'
        subprocess.Popen([os.path.join(lo_drive.thu_muc_he_thong(), 'cmd.exe'), '/c', lenh], cwd=GOC, env=moi_truong, creationflags=0x08000000 | 0x00000008, close_fds=True)   # không cửa sổ, tách khỏi Bàn Việc
    except OSError as e:
        print('Không cập nhật được Bàn Việc: %s' % e)
        return False
    print('Bàn Việc cập nhật lên bản mới rồi chạy lại.')
    threading.Timer(0.5, lambda: (khay.tat(), os._exit(0))).start()     # gỡ biểu tượng ở khay trước: bản mới gắn cái của nó
    return True


DA_XEM = os.path.join(GOC, 'ban-da-xem.json')


def ban_da_xem(vua_cai=False):
    """Bản Bàn Việc mà người dùng máy này đã được báo là có gì mới. Nhớ trong một file cạnh BanViec.exe, không nhớ trong trình duyệt:
    cửa sổ Bàn Việc có thể mở bằng trình duyệt khác, và bản tự thay ngầm lúc không ai mở cửa sổ vẫn phải được báo ở lần mở sau.
    Chưa có file: máy vừa cài thì coi như đã xem bản đang chạy; máy cài từ trước (lên từ bản chưa biết ghi file này) thì coi như mới xem tới bản liền trước."""
    try:
        with open(DA_XEM, encoding='utf-8') as f:
            b = json.load(f).get('ban')
        if isinstance(b, int) and not isinstance(b, bool) and 0 < b <= tram.PHIEN_BAN:
            return b
    except (OSError, ValueError, AttributeError):
        pass
    b = tram.PHIEN_BAN if vua_cai else tram.PHIEN_BAN - 1
    ghi_da_xem(b)
    return b


def ghi_da_xem(ban=None):
    try:
        gat.ghi_json(DA_XEM, {'ban': tram.PHIEN_BAN if ban is None else ban}, ma_hoa='utf-8')
        return True
    except OSError:
        return False


def doc_cau_hinh():
    try:
        c = gat.doc_json(CAU_HINH)[0]
        if isinstance(c, dict) and os.path.isdir(c.get('thu_muc', '')):
            return c
    except Exception:
        pass
    return None


class _SoGhi:
    """BanViec.exe không còn cửa sổ lệnh: mọi dòng in ra đi vào nhật ký trên giao diện và file tram.log cạnh BanViec.exe."""

    def __init__(self):
        self.dong = ''

    def write(self, t):
        self.dong += str(t)
        while '\n' in self.dong:
            d, self.dong = self.dong.split('\n', 1)
            if d.strip():
                giao_dien.ghi('tram', d)
                ghi_tram_log(d)
        return len(str(t))

    def flush(self):
        pass


def _con(d):
    try:
        return [os.path.join(d, x) for x in os.listdir(d) if os.path.isdir(os.path.join(d, x))]
    except OSError:
        return []


def thu_muc_vao_ca(thu_muc, kho):
    """Các thư mục Bàn Việc tự ghi tệp (FR-024): thư mục cài, hộp thư và các ngăn của nó (kể cả dang-lam\\<tác nhân> nơi tra() ghi kết quả,
    giai-trinh\\<tháng>), Ke-toan\\<ngày>, Gửi lên máy chủ, kho giữ tạm. Không lấy thư mục con nào của tài liệu nhân viên."""
    hop = os.path.join(thu_muc, tram.HOP_THU)
    ds = [GOC, drive_ban._goc(), os.path.join(drive_ban._goc(), 'tam'), thu_muc, hop, os.path.join(thu_muc, giao_dien.GUI_LEN), hop_gui.mac_dinh(),
          os.path.dirname(KHOI_DONG)] + _con(hop)
    for ngan in ('dang-lam', 'giai-trinh'):
        ds += _con(os.path.join(hop, ngan))
    kt = os.path.join(thu_muc, giao_dien.ke_toan.THU_MUC)         # sổ sách kế toán: luu_gui và lay_so ghi tạm trong Ke-toan\<ngày>
    ds += [kt] + _con(kt)
    if kho:
        ds += [kho, os.path.join(os.path.dirname(os.path.dirname(kho)), 'ngoai'), os.path.join(os.path.dirname(os.path.dirname(kho)), 'hop-gui')]
    return ds


def don_tam_vao_ca(thu_muc, kho):
    """Lúc vào ca: xoá tệp tạm *.<pid>.<n>.tram sót lại (máy tắt ngang giữa lúc ghi), chỉ trong các thư mục Bàn Việc tự ghi, không đệ quy."""
    return gat.don_tam(thu_muc_vao_ca(thu_muc, kho))


def ghi_tram_log(d):
    """Một dòng vào tram.log cạnh BanViec.exe, không lên nhật ký trên giao diện (mã máy, chữ cho người gỡ lỗi)."""
    try:
        p = os.path.join(GOC, 'tram.log')
        if os.path.exists(p) and os.path.getsize(p) > 1024 * 1024:
            os.replace(p, p + '.cu')
        gat.noi_dong(p, ('%s %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), d)).replace('\n', os.linesep), dong_bo=False, ma_hoa='utf-8')
    except OSError:
        pass


def _noi_cua_so_lenh():
    """Gõ lệnh (BanViec.exe --lay ...) từ một cửa sổ lệnh thì in kết quả ra chính cửa sổ đó."""
    try:
        import ctypes
        if ctypes.windll.kernel32.AttachConsole(-1):
            sys.stdout = sys.stderr = open('CONOUT$', 'w', encoding='utf-8', errors='replace')
            return True
    except Exception:
        pass
    return False


def gui_len_tu_menu(ds):
    """Chuột phải file > Gửi tới > Gửi lên máy chủ: chép (không dời) các file đã chọn vào thư mục Gửi lên máy chủ, rồi mở thư mục đó
    cho người dùng thấy file đã vào. File gốc (trong Zalo, Tải về, Desktop...) để nguyên. Gửi như mọi file trong đó: 16:30 hay bấm Gửi ngay."""
    hop = hop_gui.mac_dinh()
    _n, loi = hop_gui.chep_vao(hop, ds)
    if loi:
        bao('Có file chưa bỏ vào Gửi lên máy chủ được:\n\n%s' % '\n'.join(loi[:10]))
    try:
        os.startfile(hop)
    except (OSError, AttributeError):
        pass
    return 1 if loi else 0


def main():
    if sys.argv[1:2] == [hop_gui.THAM_SO]:         # menu chuột phải Gửi tới > Gửi lên máy chủ: chép file rồi thôi, không mở thêm một Bàn Việc
        return gui_len_tu_menu(sys.argv[2:])
    nen = '--nen' in sys.argv[1:]
    tham_so = [a for a in sys.argv[1:] if a != '--nen']
    if sys.stdout is None or sys.stderr is None:   # bản không cửa sổ lệnh
        if not (tham_so and _noi_cua_so_lenh()):
            sys.stdout = sys.stderr = _SoGhi()
    for luong in (sys.stdout, sys.stderr):   # cửa sổ lệnh Windows mặc định không in được chữ có dấu
        try:
            luong.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass
    if tham_so:   # gõ lệnh như tram.py
        return tram.main(tham_so)
    gat.dat_bao(lambda sk: ghi_tram_log('ghi-an-toan: %s %s' % (sk.get('loai'), sk.get('tep'))))   # lấy bản dự phòng, thay lỗi...
    # B28: giữ khoá "chỉ một tiến trình" (chung với tệp cài) trước mọi việc khác; bấm lặp thì chỉ đưa cửa sổ đang có lên
    may = syncthing_kem.May()
    if not nen:
        _CHO['w'] = may.cua_so_cho(CHO_MO)
    k = may.lay_khoa()
    if not k and getattr(sys, 'frozen', False) and not os.path.exists(CAU_HINH) and tiep_quan(nen):
        return 0                        # tải bản mới về bấm đúp trong lúc bản đã cài giữ khoá: thay bản đó như trước
    if not k:
        kq, gt = mot_tien_trinh.cho(may, nen)
        if kq != 'khoa':
            dong_cho()
            if kq == 'ban' and not nen:
                may.mo_cua_so(gt[0])
            elif kq == 'het' and not nen:
                bao(LOI_CHO_LAU)
            return 0
        k = gt
    try:
        return _main_giu_khoa(nen)
    finally:
        dong_cho()
        may.tha_khoa(k)


def _main_giu_khoa(nen):
    try:   # dọn dấu vết của lần cập nhật trước
        os.remove(os.path.join(GOC, TEN_MOI))
    except OSError:
        pass
    if tiep_quan(nen):                  # file vừa tải về, máy đã có Bàn Việc cài sẵn: thay bản đó rồi nhường chỗ
        return 0
    for cong in (giao_dien.CONG, giao_dien.CONG + 1, giao_dien.CONG + 2):
        if giao_dien.dang_chay(cong):   # Bàn Việc đang trực rồi: bấm đúp lần nữa chỉ mở lại cửa sổ
            if not nen:
                giao_dien.mo_cua_so(cong)
            return 0
    bat_lo_claude()                     # sớm nhất có thể, trước cả lúc chờ duyệt máy mới (R3); chạy nền, im lặng tới khi có trang
    try:                                # máy cài bằng tệp cài: bật Syncthing đi kèm nếu nó chưa chạy (lần bật máy, hay mở lại Bàn Việc)
        kq = syncthing_kem.bat_neu_can()
    except Exception as e:
        kq = 'loi-' + type(e).__name__
    _DONG_BO['kq'] = kq
    if kq != 'chua-cai':
        ghi_tram_log('dong-bo-kem: %s' % kq)
    if kq not in ('chua-cai', 'may-chu', 'co-ban-khac', 'dang-chay', 'da-bat'):
        print('Chưa bật được đường đồng bộ của máy này. Bàn Việc thử lại ở lần mở sau; vẫn vậy thì báo người điều hành.')
    c = doc_cau_hinh()
    vua_cai = not c
    c = c or cai_dat()
    if not c:
        return 2
    if not (c.get('chung') and os.path.isdir(c['chung'])):   # thư mục Chung được chia sẻ sau lúc cài: tự nhận, khỏi phải cài lại
        nhan_tu_may_chu()
    ch = tim_chung(c['thu_muc'], c.get('chung') or '')       # cấu hình trỏ vào chỗ cũ, hay Syncthing của máy không đọc được: lấy chỗ đang đồng bộ thật
    if ch and ch != c.get('chung'):
        c['chung'] = ch
        try:
            gat.ghi_json(CAU_HINH, c, bak=True, ma_hoa='utf-8', ensure_ascii=False, indent=1)
        except OSError:
            pass
    p = ban_moi(c.get('chung') or '', c['thu_muc'])
    if p and cap_nhat(p, nen):   # có bản mới thì thay trước khi vào ca
        time.sleep(3)
        return 0
    return chay_ca(c, nen, vua_cai)


def danh_sach_tac_nhan(c):
    """Đọc danh sách tác nhân trong tram.json; không ghi gì thì một tác nhân claude-1 làm việc chung."""
    ds, ten_da = [], set()
    for t in (c.get('tac_nhan') or [{'ten': 'claude-1'}])[:5]:
        if not isinstance(t, dict):
            continue
        ten = str(t.get('ten') or '').strip().lower()
        if not re.fullmatch(r'[a-z0-9][a-z0-9\-]{0,23}', ten) or ten in ten_da:
            print('Bỏ qua tác nhân "%s": tên trùng hoặc không hợp lệ.' % ten)
            continue
        ten_da.add(ten)
        ds.append({'ten': ten, 'vai': str(t.get('vai') or '').strip().lower(), 'nguon': str(t.get('nguon') or 'claude').strip().lower()})
    return ds


def nhip_tro_ly(st, c, ds, chung, vai_ds, nha, ghi_cua, lo):
    """Cho trợ lý vào ca khi Claude sẵn sàng, kể cả khi Bàn Việc vừa tự cài xong (FR-007). Gọi mỗi giây; vào ca một lần.
    Không trợ lý nào vào ca được thì Bàn Việc vẫn chạy, trang có thanh nhắc (FR-030). lo: LoClaude, None thì tìm Claude như cũ."""
    if st['da_vao']:
        return
    claude = (lo.duong if lo.co else None) if lo is not None else tram.tim_claude()
    if not claude:
        giao_dien.S['tro_ly'] = False                                   # chưa có Claude: trang nói chưa có trợ lý, không nói trợ lý đã dừng
        return
    st['da_vao'] = True
    kw = {'duoc_nhan': lo.duoc_nhan, 'sau_loi': lo.sau_loi} if lo is not None else {}
    for t in ds:
        try:
            tram.vao_ca(c['thu_muc'], t['ten'], chung, t['vai'], t['nguon'])
        except ValueError as e:
            print('Tác nhân %s không vào ca: %s.' % (t['ten'], e))
            st['loi_ca'].append('%s: %s' % (t['ten'], e))
            continue
        th = threading.Thread(target=tram.chay, daemon=True, args=(c['thu_muc'], t['ten'], claude),
                              kwargs=dict(ghi=ghi_cua(t['ten']), chung=chung, vai=t['vai'], vai_ds=vai_ds, nha=nha, **kw))
        th.start()
        st['luong'].append(th)
        st['vao'].append(t)
    if lo is not None and not st['luong']:
        lo.loi_ca = '; '.join(st['loi_ca'])[:300]
    giao_dien.S['tro_ly'] = bool(st['luong'])


def chay_ca(c, nen=False, vua_cai=False):
    """Cho từng tác nhân vào ca (khi Claude sẵn sàng, xem nhip_tro_ly), rồi trực: giao diện, gửi, Drive, kể về máy chủ, cập nhật."""
    lo = giao_dien.S.get('lo_claude')       # không có Claude Code thì Bàn Việc vẫn chạy: gửi, lấy giấy tờ, sổ sách, cập nhật đều không cần trợ lý
    if lo is not None:
        lo.dat_thu_muc(c['thu_muc'])
    chung = c.get('chung') if c.get('chung') and os.path.isdir(c['chung']) else None
    khoa = threading.Lock()

    def ghi_cua(ten):
        def ghi(s):
            with khoa:
                giao_dien.ghi(ten, s)
        return ghi
    ds = danh_sach_tac_nhan(c)
    st = {'luong': [], 'vao': [], 'loi_ca': [], 'da_vao': False}
    luong, vao = st['luong'], st['vao']
    vai_ds = sorted({t['vai'] for t in ds if t['vai']})
    nha = tram.nha_may()
    try:   # đặt ngay khi đăng nhập, trước cả khi tác nhân vào ca: mọi trợ lý mở trên máy đều đọc quy tắc công ty trước
        if tram.dat_khoi_dau(c['thu_muc'], chung, vai_ds, nha):
            print('Đã đặt quy tắc công ty cho mọi trợ lý trên máy này (Claude, Codex, Gemini).', flush=True)
    except OSError as e:
        print('Không đặt được quy tắc công ty: %s' % e, flush=True)
    nhip_tro_ly(st, c, ds, chung, vai_ds, nha, ghi_cua, lo)
    print('Bàn Việc đang trực cho thư mục %s với %d trợ lý.' % (c['thu_muc'], len(luong)))
    tram.don_phieu(c['thu_muc'])
    giao_dien.S['quet_ngay'] = lambda *con: st_quet_ngay(c['thu_muc'], con)
    giao_dien.S['ban_da_xem'] = ban_da_xem(vua_cai)

    def da_hieu():
        if ghi_da_xem():
            giao_dien.S['ban_da_xem'] = tram.PHIEN_BAN
    giao_dien.S['da_hieu'] = da_hieu
    giao_dien.khoa.NHO['goc'] = GOC                 # B34: nhận lại phiên nhớ trước khi mở cửa sổ, để cửa sổ đầu tiên vào thẳng
    giao_dien.khoa.nap_nho(c['thu_muc'])
    giao_dien.S['co_khay'] = os.path.join(GOC, 'da-bao-khay')    # B34: đã nhắc "Bàn Việc vẫn chạy ở đây" một lần trên máy này
    cong = giao_dien.bat(c['thu_muc'], vao, luong, chung or '')
    dong_cho()
    if not cong:
        print('Không mở được giao diện: các cổng 8766 đến 8768 trên máy này đang bận. Bàn Việc vẫn trực.')
    elif not nen:   # tự chạy lúc bật máy thì trực ngầm; bấm đúp BanViec.exe để mở cửa sổ
        giao_dien.mo_cua_so(cong)
    giao_dien.S['tim_chung'] = lambda: tim_chung(c['thu_muc'], giao_dien.S.get('chung') or '')

    def luu_chung(duong):
        """Người dùng chỉ chỗ thư mục Chung bằng tay: kiểm, dùng ngay, và ghi vào tram.json để lần mở sau khỏi chỉ lại."""
        p = nhan_chung(duong)
        c['chung'] = p
        try:
            gat.ghi_json(CAU_HINH, c, bak=True, ma_hoa='utf-8', ensure_ascii=False, indent=1)
        except OSError:
            pass
        return p
    giao_dien.S['luu_chung'] = luu_chung
    may_nay = None
    giao_dien.S['ten'] = ten_nhan_vien(c['thu_muc'])
    giao_dien.khoa.nhan_phien(os.path.join(GOC, 'phien.tam'))       # vừa tự thay bản mới: người đang dùng không phải đăng nhập lại

    def cap_nhat_ngay():
        """Người dùng bấm Cập nhật: thay bản mới rồi chạy lại ngầm; trang đang mở tự tải lại khi bản mới lên."""
        p = ban_moi(giao_dien.S.get('chung') or chung, c['thu_muc'])
        if not p:
            return False
        giao_dien.khoa.cat_phien(os.path.join(GOC, 'phien.tam'))
        return cap_nhat(p, True)
    giao_dien.S['cap_nhat'] = cap_nhat_ngay
    kho = giu_tam.kho_tam(c['thu_muc'])
    n = don_tam_vao_ca(c['thu_muc'], kho)
    if n:
        ghi_tram_log('don-tam: %d tệp tạm sót của lần tắt ngang trước' % n)
    if kho:   # giữ tạm mỗi file vừa lưu trên chính máy này: lỡ xoá trước khi kịp về máy chủ vẫn lấy lại được
        try:
            gt = giao_dien.S['giu_tam'] = giu_tam.GiuTam(c['thu_muc'], kho)
            threading.Thread(target=gt.vong, daemon=True, kwargs={'on': lambda: (giao_dien.xem_may_chu()[1] or 10 ** 9) < 900,
                                                                   'ghi': lambda s: giao_dien.ghi('tram', s)}).start()
        except Exception as e:
            print('Không bật được giữ tạm file trên máy này: %s' % e, flush=True)
        try:   # bản 40: thôi tự chép file ngoài thư mục làm việc (lấy nhầm giấy tờ riêng); bỏ các bản đã chép, gốc để nguyên
            n = ngoai.don_sach(c['thu_muc'], os.path.join(os.path.dirname(os.path.dirname(kho)), 'ngoai', os.path.basename(kho) + '.json'))
            if n:
                giao_dien.ghi('tram', 'Đã bỏ %d bản chép file ngoài thư mục làm việc (Ngoai-thu-muc); file gốc để nguyên' % n)
        except Exception as e:
            print('Không dọn được Ngoai-thu-muc: %s' % e, flush=True)
        try:   # thư mục Gửi lên máy chủ: người dùng tự bỏ file vào; tự gửi lúc 16:30 (tắt được) hay bấm Gửi ngay
            hg = giao_dien.S['hop_gui'] = hop_gui.HopGui(c['thu_muc'], os.path.join(os.path.dirname(os.path.dirname(kho)), 'hop-gui', os.path.basename(kho) + '.json'))
            hg.loi_tat(ngoai._thu_muc_windows(ngoai.NGUON[0][1]) if os.name == 'nt' else None, (os.path.join(c['thu_muc'], giao_dien.GUI_LEN),))
            if os.name == 'nt' and getattr(sys, 'frozen', False):    # menu chuột phải Gửi tới > Gửi lên máy chủ
                hg.menu_gui_toi(ngoai._thu_muc_windows(hop_gui.SENDTO), os.path.join(GOC, TEN_EXE))
            threading.Thread(target=hg.vong, daemon=True, kwargs={'ghi': lambda s: giao_dien.ghi('tram', s),
                                                                   'day': lambda: st_quet_ngay(c['thu_muc'], (giao_dien.GUI_LEN, hop_gui.HOP_THU))}).start()
        except Exception as e:
            print('Không bật được thư mục Gửi lên máy chủ: %s' % e, flush=True)
    try:      # Google Drive của người dùng: tự đăng nhập trên máy này, Drive về thư mục làm việc rồi về máy chủ
        dv = giao_dien.S['drive'] = drive_ban.DriveBan(c['thu_muc'], lambda: giao_dien.S.get('chung') or chung or '')
        dv.day = lambda: st_quet_ngay(c['thu_muc'], (tram.HOP_THU,))
        threading.Thread(target=dv.vong, daemon=True).start()
    except Exception as e:
        print('Không bật được phần Google Drive: %s' % e, flush=True)
    try:      # bản 63: tự cài Google Drive for desktop, chờ đăng nhập một lần, chờ thư mục bàn hiện trên ổ (thẻ Chuẩn bị máy làm việc)
        bat_lo_drive(c['thu_muc'])
    except Exception as e:
        print('Không bật được phần chuẩn bị máy làm việc: %s' % e, flush=True)
    if cong:  # biểu tượng ở khay cạnh đồng hồ: bấm là mở cửa sổ Bàn Việc
        def thoat():    # menu bấm phải ở khay: thoát hẳn, không chạy nền nữa (mở lại BanViec.exe là chạy lại)
            giao_dien.ghi('tram', 'Thoát Bàn Việc từ biểu tượng ở khay')
            khay.tat()
            os._exit(0)
        khay.bat('Bàn Việc ' + (giao_dien.S.get('ten') or ''), lambda: giao_dien.mo_cua_so(cong), bao_nen=bool(nen), thoat=thoat)
        giao_dien.S['tat_khay'] = khay.tat
    dem, d_cu, ke_cu = 0, None, None
    try:
        while True:
            time.sleep(1)
            dem += 1
            nhip_tro_ly(st, c, ds, chung, vai_ds, nha, ghi_cua, lo)
            ke = lo.ke() if lo is not None else None
            if ke != ke_cu and d_cu is not None:      # trạng thái Claude đổi: kể về máy chủ ngay, không chờ lượt mỗi phút
                try:
                    may_nay = ghi_may_nay(c['thu_muc'], may_nay_gon(dict(d_cu, claude=ke)), may_nay)
                except Exception:
                    pass
            ke_cu = ke
            if cong and os.name == 'nt' and dem % 3 == 0:    # B34: bấm X chỉ đóng cửa sổ, Bàn Việc ở lại khay; lần đầu nhắc một dòng
                try:
                    giao_dien.canh_cua_so(giao_dien.tim_cua_so() is not None, lambda: khay.bao(*giao_dien.BAO_KHAY))
                except Exception:
                    pass
            if dem % 15 == 2:    # bản 59: máy này nối máy chủ không, hỏi thẳng Syncthing mười lăm giây một lần (trang không đoán theo tuổi bản chung)
                try:
                    giao_dien.S['noi'] = suc_khoe.noi_may_chu(st_may_nay, ma_may_chu())
                except Exception:
                    pass
            if dem % 60 == 5:    # mỗi phút: kể về máy chủ máy này đang thấy gì (đã thấy thư mục Chung chưa, vì sao chưa)
                try:
                    duong, tuoi, ly_do = giao_dien.xem_may_chu()
                    vd = gop_van_de(suc_khoe.kiem(c['thu_muc'], giao_dien.S.get('hop_gui'), st_may_nay, st_ma(c['thu_muc']), ma_may_chu(), tuoi is not None, nho=_SK))
                    giao_dien.S['van_de'] = vd
                    d = {'phien_ban': tram.PHIEN_BAN, 'may': os.environ.get('COMPUTERNAME', '')[:40], 'thu_muc': c['thu_muc'][:200], 'chung': duong[:200], 'thay': tuoi is not None, 'ly_do': ly_do[:80],
                         'chan_xoa': st_chan_xoa(c['thu_muc']), 'van_de': suc_khoe.ma_gui(vd)}
                    d_cu = dict(d, **({} if d['thay'] else chan_doan(c['thu_muc'])))
                    may_nay = ghi_may_nay(c['thu_muc'], may_nay_gon(dict(d_cu, **({'claude': ke} if ke is not None else {}))), may_nay)
                except Exception:
                    pass
            if dem % 60 == 20:   # mỗi phút xem một lần có bản mới chưa (ở thư mục Chung, hoặc trong hộp thư của chính bàn này)
                p = ban_moi(giao_dien.S.get('chung') or chung, c['thu_muc'])
                giao_dien.S['ban_moi'] = bool(p) and time.time() >= giao_dien.S.get('ban_moi_tu', 0)
                giao_dien.S['ban_moi_gi'] = ban_moi_gi(p) if p else []
                # không ai mở cửa sổ và không trợ lý nào đang làm dở: tự thay luôn. Đang có người dùng thì trang che màn hình bằng nút Cập nhật, bấm một lần là xong
                if p and time.time() - giao_dien.S.get('xem_luc', 0) > 30 and not dang_lam_viec(c['thu_muc']):
                    giao_dien.khoa.cat_phien(os.path.join(GOC, 'phien.tam'))
                    cap_nhat(p, True)
    except KeyboardInterrupt:
        print('Bàn Việc dừng.')
    return 0




if __name__ == '__main__':
    sys.exit(main())
