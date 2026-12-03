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
import gop_y
import hop as htv
import kieu_moi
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
    if kieu_moi.BAT:         # B24 M27: hộp báo tự vẽ (tram/hop.py)
        dong_cho()
        return htv.bao(chu)
    r, _, mb = _tk()
    if r:
        mb.showinfo('Bàn Việc', chu, parent=r)
        r.destroy()


def hoi_co(chu):
    if kieu_moi.BAT:         # B24 M28: hộp hỏi Có/Không tự vẽ; Tk hỏng thì là Không (hộp sau ghi rõ)
        dong_cho()
        return htv.hoi(chu)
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


def chon_mot(tieu_de, ds, dang_dung=''):
    """Chọn một trong vài thư mục bằng cửa sổ có danh sách. dang_dung: thư mục đã lưu (cửa sổ mới ghi "đang dùng" ở dòng đó)."""
    if kieu_moi.BAT:         # B24 M29: chỉ thư mục máy đang đồng bộ (P13); Tk hỏng thì báo rồi dừng, không ghi cấu hình
        dong_cho()
        i = htv.chon(tieu_de, ds, dang_dung)
        if i is None and htv.vua_hong():
            bao(kieu_moi.chu('', 'Chưa mở được cửa sổ chọn thư mục. Mở lại Bàn Việc bằng lối tắt trên Desktop; vẫn vậy thì báo người điều hành.'))
        return '' if i is None else ds[i]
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
        raise ValueError(kieu_moi.chu('Không thấy thư mục đó trên máy này. Chép đúng dòng Đường dẫn của thư mục Chung trong Syncthing.',
                                      'Không thấy thư mục đó trên máy này. Nhờ người điều hành chỉ đúng đường dẫn thư mục Chung.'))
    for q in (os.path.join(p, 'Claude'), p, os.path.join(p, 'Chung', 'Claude')):
        if os.path.isfile(os.path.join(q, 'trang-thai.json')):
            return q
    raise ValueError(kieu_moi.chu('Thư mục đó không phải thư mục Chung của công ty: trong đó không có Claude\\trang-thai.json. Xem lại đường dẫn của thư mục Chung trong Syncthing.',
                                  'Thư mục đó không phải thư mục Chung của công ty. Nhờ người điều hành chỉ đúng đường dẫn.'))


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
    cach = 'Bấm đúp lối tắt Bàn Việc trên Desktop' if syncthing_kem.la_goc_cai(GOC) else kieu_moi.chu('Bấm đúp BanViec.exe', 'Bấm đúp tệp chương trình Bàn Việc')
    return 'Bàn Việc chưa chạy vì chưa cài xong.\n\n%s để mở lại và làm tiếp. Vẫn kẹt thì nhắn người điều hành.' % cach


def dat_ten_may(gmail):
    """B36: đặt tên máy này trong Syncthing bằng Gmail công ty người dùng gõ (lo_drive.gmail_noi). Máy chủ đọc tên đó ở máy xin nối để tự nối bàn
    bls.<tên>; tên đi theo lời chào lúc nối, nên ngắt rồi nối lại với máy chủ. False khi Gmail sai dạng; Syncthing lỗi thì ném."""
    g = lo_drive.gmail_noi(gmail)
    if not g:
        return False
    toi = st_may_nay('/rest/system/status')['myID']
    d = st_may_nay('/rest/config/devices/' + toi)
    d['name'] = g
    st_may_nay('/rest/config/devices/' + toi, d, 'PUT')
    mc = ma_may_chu()
    if mc:
        st_may_nay('/rest/system/pause?device=' + mc, method='POST')
        st_may_nay('/rest/system/resume?device=' + mc, method='POST')
    return True


def ten_cong_ty(chung):
    """Tên công ty cho cửa sổ nối máy: org trong bản trạng thái chung (Chung\\Claude\\trang-thai.json) khi máy đã có, không thì rỗng (C10)."""
    try:
        p = os.path.join(chung, 'trang-thai.json')
        if not chung or os.path.getsize(p) > 500000:
            return ''
        with open(p, encoding='utf-8') as f:
            j = json.load(f)
    except (OSError, ValueError):
        return ''
    return j['org'][:80] if isinstance(j, dict) and isinstance(j.get('org'), str) else ''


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

    def gui_gmail(g):        # B36: lời báo sau khi gửi Gmail công ty (dat_ten_may), chung cho hai cửa sổ
        try:
            ok = dat_ten_may(g)
        except Exception:
            return 'Chưa gửi được Gmail, thử lại sau ít giây.'
        return ('Đã gửi Gmail %s. Máy chủ tự nối máy này trong ít phút.' % lo_drive.gmail_noi(g)) if ok else 'Gmail chưa đúng dạng bls.tên@gmail.com.'
    if kieu_moi.BAT:         # B24 M30: cửa sổ nối máy tự vẽ; tên công ty chỉ từ bản trạng thái chung, không viết cứng
        kq, bat_dau = {'lam': []}, time.monotonic()

        def xong():
            kq['lam'] = thu_muc_syncthing()[0]
            return bool(kq['lam'])
        d = htv.noi_may(toi[:7], xong, ten_cong_ty(thu_muc_syncthing()[1]), lambda: loi_cho_duyet(toi[:7], time.monotonic() - bat_dau),
                        {'nhan': 'Gmail công ty của bạn, dạng bls.tên@gmail.com. Có Gmail này thì máy chủ tự nối máy, không phải chờ duyệt:',
                         'nut': 'Gửi Gmail', 'gui': gui_gmail},
                        'Đã gửi yêu cầu nối máy này tới máy chủ',
                        kieu_moi.chu('', 'Bấm Thôi, để sau thì cửa sổ này đóng. Khi nào cần, bấm đúp lối tắt Bàn Việc trên Desktop, cửa sổ này sẽ hiện lại.'),
                        'Thôi, để sau')
        return None if d is None else kq['lam'] if d else []
    try:
        import tkinter
        r = tkinter.Tk()
    except Exception:
        return None
    r.title('Bàn Việc Bảo Long Scrap')
    r.geometry('520x340')
    r.attributes('-topmost', True)
    tkinter.Label(r, text='Đã gửi yêu cầu nối máy này tới máy chủ', font=('Segoe UI', 13, 'bold'), anchor='w').pack(fill='x', padx=18, pady=(16, 6))
    nhan = tkinter.Label(r, justify='left', anchor='w', wraplength=480, font=('Segoe UI', 10), text=loi_cho_duyet(toi[:7], 0))
    nhan.pack(fill='x', padx=18)
    # B36: có Gmail công ty bls.<tên> thì máy chủ tự nối máy này, không phải chờ người điều hành duyệt
    tkinter.Label(r, justify='left', anchor='w', wraplength=480, font=('Segoe UI', 10),
                  text='Gmail công ty của bạn, dạng bls.tên@gmail.com. Có Gmail này thì máy chủ tự nối máy, không phải chờ duyệt:').pack(fill='x', padx=18, pady=(10, 2))
    hang = tkinter.Frame(r)
    hang.pack(fill='x', padx=18)
    o = tkinter.Entry(hang, font=('Segoe UI', 10))
    o.pack(side='left', fill='x', expand=True)
    bao = tkinter.Label(r, justify='left', anchor='w', wraplength=480, font=('Segoe UI', 10))
    bao.pack(fill='x', padx=18, pady=(2, 0))

    tkinter.Button(hang, text='Gửi Gmail', font=('Segoe UI', 10), command=lambda: bao.config(text=gui_gmail(o.get()))).pack(side='left', padx=(8, 0))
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
    kq = {'len': False, 'xong': False, 'dang_thu': False}

    def kiem():          # luồng riêng: hỏi đồng bộ có thể chờ tới tám giây, cửa sổ không được đứng
        while not kq['xong']:
            time.sleep(3)
            if kq['xong']:
                return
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

    def chu():
        return THIEU_MAY_CHU if not ma_may_chu() else DONG_BO_CU if _DONG_BO['kq'] == 'co-ban-khac-khong-chay' else CHO_DONG_BO
    if kieu_moi.BAT:         # B24 M27: cửa sổ chờ tự vẽ; Thử lại không đóng cửa sổ
        threading.Thread(target=kiem, daemon=True).start()
        d = htv.cho(chu, lambda: kq['len'], 'Đang chờ đường đồng bộ của máy này', [('Thử lại', thu_lai)], ['Thôi, để sau'], 500)
        kq['xong'] = True
        return bool(d)
    try:
        import tkinter
        r = tkinter.Tk()
    except Exception:
        return False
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
        nhan.config(text=chu())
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


def cai_tu_chay(duong=None):
    """Lối tự chạy lúc đăng nhập (contracts/tep-lenh-thay-ban.md mục 3): còn tệp lượt thì mở người canh từ bản trước, không thì Bàn Việc như cũ.
    Dòng start đầu giữ đúng dạng cũ để ban_da_cai vẫn dò ra <exe>; các dòng /b không khớp mẫu dò. Tên cố định, thuần ascii, ghi một bước."""
    duong = duong or KHOI_DONG
    ten = _ten()
    # gốc cố định nằm trong hồ sơ người dùng (tên có thể có dấu): ghi biến %LOCALAPPDATA% để tệp vẫn thuần ascii, cmd tự mở rộng
    goc, exe = (r'%LOCALAPPDATA%\BanViec', '%LOCALAPPDATA%\\BanViec\\' + ten + '.exe') if syncthing_kem.la_goc_cai(GOC) else (GOC, os.path.join(GOC, ten + '.exe'))
    du = ('@echo off\r\ncd /d "%s"\r\nif exist "%s" goto luot\r\nstart "BanViec" "%s" --nen\r\ngoto :eof\r\n:luot\r\n'
          'if exist "%s.truoc.exe" (start "BanViec" /b "%s.truoc.exe" --canh --nen) else (start "BanViec" /b "%s.exe" --nen)\r\n'
          % (goc, LUOT, exe, ten, ten, ten)).encode('ascii', 'replace')
    try:
        os.makedirs(os.path.dirname(duong), exist_ok=True)
        try:
            with open(duong, 'rb') as f:
                if f.read() == du:
                    return True
        except OSError:
            pass
        gat.ghi_de(duong, du)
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
        bao(kieu_moi.chu('Đây là máy chủ, không phải máy làm việc.\n\nChép thư mục chứa BanViec.exe sang máy làm việc của nhân viên rồi bấm đúp BanViec.exe ở đó.',
                         'Đây là máy chủ, không phải máy làm việc.\n\nChép Bàn Việc sang máy làm việc của nhân viên rồi mở nó ở đó.'))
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
            bao(kieu_moi.chu('Không tìm thấy thư mục làm việc nào đang đồng bộ về máy chủ.\n\nNếu máy đã đồng bộ, chọn thư mục làm việc ở cửa sổ tiếp theo. Nếu chưa, bấm đúp tệp cài Cai-Ban-Viec.exe người điều hành gửi: nó cài sẵn mọi thứ.',
                             'Không tìm thấy thư mục làm việc nào đang đồng bộ về máy chủ.\n\nNếu máy đã đồng bộ, chọn thư mục làm việc ở cửa sổ tiếp theo. Nếu chưa, bấm đúp tệp cài Bàn Việc người điều hành gửi: nó cài sẵn mọi thứ.'))
            tm = chon_thu_muc('Chọn thư mục làm việc đang đồng bộ về máy chủ')
            break
        if not cho_dong_bo():                     # B28: máy cài bằng tệp cài không bao giờ hỏi chọn thư mục; chờ đồng bộ lên rồi xin nối lại
            bao(mo_lai())
            return None
        lam, chung = thu_muc_syncthing()
    if lam:
        tm = lam[0] if len(lam) == 1 else chon_mot('Máy này đồng bộ nhiều thư mục. Chọn thư mục làm việc của bạn:', lam,
                                                   (doc_cau_hinh() or {}).get('thu_muc', '') if kieu_moi.BAT else '')
    if not tm or not os.path.isdir(tm):
        return None
    c = {'thu_muc': tm, 'chung': chung or chung_gan(tm), 'tac_nhan': [{'ten': 'claude-1'}]}
    co_dinh = syncthing_kem.la_goc_cai(GOC)      # cài bằng tệp cài: tự chạy khi bật máy, không hỏi
    c['tu_chay'] = (co_dinh or hoi_co(kieu_moi.chu('Cho Bàn Việc tự chạy mỗi khi bật máy?\n\nNên chọn Yes: như vậy việc người điều hành giao luôn có người nhận.',
                                                  'Cho Bàn Việc tự chạy mỗi khi bật máy?\n\nNên chọn Có: như vậy việc người điều hành giao luôn có người nhận.'))) and cai_tu_chay()
    luu = False
    try:
        gat.ghi_json(CAU_HINH, c, bak=True, ma_hoa='utf-8', ensure_ascii=False, indent=1)
        luu = (doc_cau_hinh() or {}).get('thu_muc') == tm          # B28 FR-008: chỉ báo xong khi đọc lại được đúng cái vừa ghi
    except OSError:
        pass
    if not luu:
        bao(kieu_moi.chu('Bàn Việc chưa lưu được cài đặt vào máy này (ổ đầy, hay không có quyền ghi cạnh BanViec.exe), nên lần mở sau sẽ hỏi lại.\n\n'
                         'Lần này Bàn Việc vẫn chạy với thư mục làm việc: %s',
                         'Bàn Việc chưa lưu được cài đặt vào máy này (ổ đầy, hay không có quyền ghi cạnh tệp chương trình Bàn Việc), nên lần mở sau sẽ hỏi lại.\n\n'
                         'Lần này Bàn Việc vẫn chạy với thư mục làm việc: %s') % tm)
        return c
    bao('Đã cài xong Bàn Việc.\n\nThư mục làm việc: %s%s%s\n\nBàn Việc chạy ngầm, đóng cửa sổ của nó Bàn Việc vẫn trực. %s để mở lại cửa sổ; muốn Bàn Việc nghỉ thì bấm Thoát Bàn Việc (thẻ Máy này, hay bấm phải biểu tượng Bàn Việc cạnh đồng hồ).' % (
        tm, ('\nKỹ năng chung: ' + chung) if chung else '',
        '\nTự chạy khi bật máy: có' if c['tu_chay'] else kieu_moi.chu('', '\nTự chạy khi bật máy: chưa bật. Muốn bật thì nhờ người điều hành.'),
        'Bấm đúp lối tắt Bàn Việc trên Desktop' if co_dinh else kieu_moi.chu('Bấm đúp BanViec.exe', 'Bấm đúp tệp chương trình Bàn Việc')))
    return c


# ---------- Thông báo ở khay (B24 FR-030, research R-03, data-model "Thông báo khay") ----------
# Quy tắc thuần: không đụng đĩa. Nguồn là chính dữ liệu đã đọc cho trang (gop_y.xem, ngăn viec-xong của giao_dien._viec). Chỉ chạy khi cờ bật.
_KHAY = {}          # sổ của vòng thông báo khay trong tiến trình này
KHAY_GOM = 60       # giây: các sự việc trong một phút gộp thành một thông báo


def su_viec_khay(gy, xong):
    """Ảnh chụp sự việc khay biết được: {khoá: (loại, tên việc ≤ 60 ký tự, màn)}. Chỉ loại và tên việc, không nội dung giấy tờ hay lời đáp."""
    d = {}
    for g in (gy or {}).get('ds') or []:
        if isinstance(g, dict) and g.get('tra'):
            d['gy:%s' % g.get('ma')] = ('gop_y_dap', '', 'may-nay')
    for v in xong or []:
        if isinstance(v, dict):
            loai = 'viec_tra_lai' if str(v.get('ket_qua') or '').startswith(('Không làm', 'Chưa làm')) else 'viec_xong'   # ngoài vai, hay Claude làm hỏng (tram.py)
            d['vx:%s:%s' % (v.get('luc'), v.get('ten'))] = (loai, str(v.get('ten') or '')[:60], 'viec-giao')
    return d


def chu_khay(ds):
    """(tiêu đề, lời, màn) của một thông báo gộp từ các sự việc ds [(loại, tên, màn)]."""
    if len(ds) == 1:
        loai, ten, man = ds[0]
        if loai == 'gop_y_dap':
            return (kieu_moi.chu('', 'Người điều hành đã trả lời góp ý'), kieu_moi.chu('', 'Mở mục Góp ý ở Máy này để đọc lời đáp.'), man)
        return (kieu_moi.chu('', 'Việc bị trả lại') if loai == 'viec_tra_lai' else kieu_moi.chu('', 'Việc được giao đã xong'), ten, man)
    ten = next((t for _, t, _ in ds if t), '')
    man = 'may-nay' if all(l == 'gop_y_dap' for l, _, _ in ds) else 'viec-giao'
    return (kieu_moi.chu('', 'Bàn Việc có %d tin mới') % len(ds),
            kieu_moi.chu('', '%s và %d việc khác') % (ten, len(ds) - 1) if ten else kieu_moi.chu('', 'Mở mục Góp ý ở Máy này để đọc lời đáp.'), man)


def vong_khay(st, nay, luc, tien_canh):
    """Một nhịp của vòng thông báo. st: sổ của vòng (giữ giữa các nhịp); nay: su_viec_khay lúc này; tien_canh: cửa sổ Bàn Việc đang ở tiền cảnh.
    Lần đầu chỉ ghi nhận. Sự việc mới chờ gộp tới KHAY_GOM giây rồi thành một thông báo (tiêu đề, lời, màn); tới giờ mà cửa sổ ở tiền cảnh thì
    bỏ (trang đã có chuông). Cờ tắt: không báo gì."""
    if not kieu_moi.BAT:
        return None
    truoc, st['truoc'] = st.get('truoc'), nay
    if truoc is None:
        return None
    cho = st.setdefault('cho', [])
    cho += [(luc, v) for k, v in nay.items() if k not in truoc]
    if not cho or luc - cho[0][0] < KHAY_GOM:
        return None
    st['cho'] = []
    return None if tien_canh else chu_khay([v for _, v in cho])


def _tien_canh():
    """Cửa sổ Bàn Việc đang ở tiền cảnh (người dùng đang nhìn nó)."""
    h = giao_dien.tim_cua_so()
    if not h or os.name != 'nt':
        return False
    import ctypes
    return ctypes.windll.user32.GetForegroundWindow() == h


# ---------- Đọc các tệp B27 (canh.song, luot-*.json, da-len.json, so-ban.json) ----------
# Ghi đi qua ghi_an_toan (gat) như mọi tệp khác của Bàn Việc. Đọc thì không qua gat.doc_json: người canh đọc canh.song mỗi giây,
# tệp hỏng chỉ là "không có" chứ không cần chép bản hỏng ra hay lấy .bak thay bản chính.
def _doc_json(p, kiem=None, bak=False):
    """Đọc một tệp JSON; hỏng hay sai dạng (kiem) thì None, hay lấy <p>.bak khi bak."""
    for q in (p, p + '.bak') if bak else (p,):
        try:
            with open(q, encoding='utf-8') as f:
                j = json.load(f)
        except (OSError, ValueError):
            continue
        if kiem is None or kiem(j):
            return j
    return None


# ---------- Sổ bản cạnh BanViec.exe (data-model mục 5): bản đã hỏng, hết lượt, lượt mồ côi, lần quay về gần nhất ----------
SO_BAN = 'so-ban.json'
SO_TOI_DA = 20


def doc_so_ban():
    """Sổ bản, chỉ các khoá đã biết đúng kiểu. Sổ hỏng thì lấy .bak; không có thì sổ rỗng."""
    j = _doc_json(os.path.join(GOC, SO_BAN), kiem=lambda j: isinstance(j, dict), bak=True) or {}
    s = {'hong': [], 'het_luot': [], 'mo_coi': [], 'quay_ve': None}
    for k in ('hong', 'het_luot', 'mo_coi'):
        for x in (j.get(k) if isinstance(j.get(k), list) else [])[-SO_TOI_DA:]:
            if isinstance(x, dict) and _la_bam(x.get('bam')) and _la_so(x.get('ban')) and _la_so(x.get('luc')) and (k != 'mo_coi' or _la_so(x.get('lan'))):
                s[k].append({t: x[t] for t in ('bam', 'ban', 'lan', 'luc') if t in x and (k == 'mo_coi' or t != 'lan')})
    q = j.get('quay_ve')
    if isinstance(q, dict) and all(_la_so(q.get(t)) for t in ('tu', 've', 'luc')) and q['tu'] > q['ve']:
        s['quay_ve'] = {t: q[t] for t in ('tu', 've', 'luc')}
    return s


def _ghi_so_ban(s):
    try:
        gat.ghi_json(os.path.join(GOC, SO_BAN), dict(s, v=1), bak=True, ma_hoa='utf-8', ensure_ascii=False)
    except OSError as e:
        ghi_tram_log('so-ban: không ghi được (%s)' % e)


def nho_ban(loai, bam, ban, quay_ve=None):
    """Ghi một mã băm vào 'hong' hay 'het_luot' (mỗi danh sách tối đa 20 mục, đầy thì bỏ mục cũ nhất); quay_ve: lần quay về vừa xong."""
    s = doc_so_ban()
    s[loai] = ([x for x in s[loai] if x['bam'] != bam] + [{'bam': bam, 'ban': ban, 'luc': int(time.time())}])[-SO_TOI_DA:]
    if quay_ve:
        s['quay_ve'] = dict(quay_ve)
    _ghi_so_ban(s)


def quay_ve_hien():
    """quay_ve cho may-nay.json (data-model mục 7): chỉ khi lần quay về gần nhất về đúng bản đang chạy; khác thì bỏ khỏi sổ (D2)."""
    s = doc_so_ban()
    q = s['quay_ve']
    if q and q['ve'] != tram.PHIEN_BAN:
        s['quay_ve'] = None
        _ghi_so_ban(s)
        return None
    return q


def dem_mo_coi(bam, ban):
    """Một lần bỏ lượt mồ côi hay người canh không báo sống (FR-031). Đủ 2 lần cùng mã băm thì thôi hẳn bản đó (het_luot). Trả số lần."""
    s = doc_so_ban()
    lan = next((x['lan'] for x in s['mo_coi'] if x['bam'] == bam), 0) + 1
    s['mo_coi'] = [x for x in s['mo_coi'] if x['bam'] != bam]
    if lan >= 2:
        s['het_luot'] = ([x for x in s['het_luot'] if x['bam'] != bam] + [{'bam': bam, 'ban': ban, 'luc': int(time.time())}])[-SO_TOI_DA:]
        ghi_tram_log('so-ban: bản %s (%s) hai lần không xong lượt thay, thôi bản đó trên máy này' % (ban, bam[:12]))
    else:
        s['mo_coi'] = (s['mo_coi'] + [{'bam': bam, 'ban': ban, 'lan': lan, 'luc': int(time.time())}])[-SO_TOI_DA:]
    _ghi_so_ban(s)
    return lan


def _bi_chan(bam):
    s = doc_so_ban()
    return any(x['bam'] == bam for x in s['hong'] + s['het_luot'])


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


def _la_so(x):
    """Số nguyên dương thật (không phải True/False)."""
    return isinstance(x, int) and not isinstance(x, bool) and x > 0


def _la_bam(x):
    return isinstance(x, str) and re.fullmatch(r'[0-9a-f]{64}', x) is not None


def _phieu(d):
    """Phiếu phien-ban.json của một thư mục bản mới, đã kiểm kiểu (contracts/buoc-dung-va-phieu.md mục Phiếu): (số bản, mã băm, cỡ) hay None.
    Phiếu là dữ liệu: không lấy đường dẫn hay lệnh nào từ đó. Cả hai đường đều đòi số lớn hơn hẳn bản đang chạy."""
    try:
        with open(os.path.join(d, 'phien-ban.json'), encoding='utf-8') as f:
            j = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(j, dict):
        return None
    so, bam, co = j.get('phien_ban'), j.get('sha256'), j.get('size')
    if not (_la_so(so) and so > tram.PHIEN_BAN and isinstance(bam, str) and _la_bam(bam.lower()) and isinstance(co, int) and not isinstance(co, bool)):
        return None
    return so, bam.lower(), co


def _ban_trong(d):
    """Bản BanViec.exe trong một thư mục (Tram.exe kèm phien-ban.json): (đường dẫn, số bản), hoặc None. Chỉ nhận khi phiếu đúng kiểu, số bản lớn hơn hẳn
    bản đang chạy, file đã về trọn, đúng mã băm máy chủ ghi, và mã băm đó chưa bị máy này nhớ là hỏng hay hết lượt (so-ban.json)."""
    try:
        ph = _phieu(d)
        if not ph:
            return None
        so, bam, co = ph
        p = os.path.join(d, TEP_BAN_MOI)
        if os.path.getsize(p) != co or _bam_toi() == bam or _bi_chan(bam) or _bam(p) != bam:
            return None
        return p, so
    except (OSError, ValueError, TypeError, AttributeError, KeyError):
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
        if _bam(dich) != _bam_toi() and not da_len_hon(dich, tram.PHIEN_BAN):    # bản đã cài tự lên số lớn hơn: không chép đè, chỉ mở nó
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
                       (_ban_trong(os.path.join(thu_muc, tram.HOP_THU, CAP_NHAT)) if thu_muc else None)) if x]
    return max(ung, key=lambda x: x[1])[0] if ung else None


def ban_moi_gi(p):
    """Bản mới có gì so với bản đang chạy: những dòng trong phiếu nằm cạnh file cài mới. Không đọc được thì danh sách rỗng."""
    try:
        with open(os.path.join(os.path.dirname(p), 'phien-ban.json'), encoding='utf-8') as f:
            return tram.thay_doi_sach(json.load(f).get('thay_doi'), tram.PHIEN_BAN)
    except (OSError, ValueError, AttributeError, TypeError):
        return []


def dang_lam_viec(thu_muc):
    """Có trợ lý nào đang làm dở một việc không (việc .md trong dang-lam\\*). Đang làm thì chưa cập nhật, để không cắt ngang.
    None khi không đọc được dang-lam (bước dừng coi là chưa rảnh, hoãn); chưa có dang-lam là không việc."""
    d = os.path.join(thu_muc, tram.HOP_THU, 'dang-lam')
    try:
        ds = os.listdir(d)
    except FileNotFoundError:
        return False
    except OSError:
        return None
    for x in ds:
        try:
            if any(f.endswith('.md') for f in os.listdir(os.path.join(d, x))):
                return True
        except (FileNotFoundError, NotADirectoryError):   # tệp lẻ, hay thư mục của trợ lý vừa dọn
            continue
        except OSError:
            return None
    return False


# ---------- B27: lượt thay bản có đường lui (contracts/tep-lenh-thay-ban.md; data-model mục 0-4) ----------
# Bản trước (<TEN>.truoc.exe) là người canh: đổi tệp, mở bản mới, chờ dấu "đã lên"; bản mới không lên trong 120 giây thì dừng đúng nó và đặt lại bản trước.
LUOT, LUOT_HONG, LUOT_HET, LUOT_KHONG_LUI = 'luot-thay.json', 'luot-hong.json', 'luot-het.json', 'luot-khong-lui.json'
CANH, DA_LEN = 'canh.song', 'da-len.json'


def _o(ten):
    return os.path.join(GOC, ten)


def _ten():
    """<TEN>: tên tệp chính bỏ đuôi; người canh chạy từ <TEN>.truoc.exe thì bỏ thêm hậu tố .truoc (data-model mục 1)."""
    t = os.path.splitext(TEN_EXE)[0]
    return t[:-6] if t.lower().endswith('.truoc') else t


def _tep(hau=''):
    return _o(_ten() + hau + '.exe')


def _cung_tep(a, b):
    return bool(a) and os.path.normcase(os.path.normpath(a)) == os.path.normcase(os.path.normpath(b))


def _bam_an(p):
    try:
        return _bam(p)
    except OSError:
        return None


def _hai(x):
    return isinstance(x, dict) and _la_so(x.get('ban')) and _la_bam(x.get('bam'))


def _luot_dung(j):
    return (isinstance(j, dict) and j.get('v') == 1 and _la_so(j.get('luc')) and isinstance(j.get('nen'), bool) and isinstance(j.get('doi'), bool)
            and _hai(j.get('moi')) and _hai(j.get('truoc')))


def doc_luot():
    """('khong', None), ('hong', None) hay ('co', tệp lượt). Hỏng, sai kiểu hay v khác 1 đều là 'hong' (data-model mục 0)."""
    if not os.path.exists(_o(LUOT)):
        return 'khong', None
    l = _doc_json(_o(LUOT), kiem=_luot_dung)
    return ('co', l) if l else ('hong', None)


def _doi_ten(a, b):
    try:
        os.replace(_o(a), _o(b))
    except OSError as e:
        ghi_tram_log('canh: không đổi được %s thành %s (%s)' % (a, b, e))


def _bo_luot(dau=None):
    for p in (_o(LUOT), _tep('.moi'), _o(CANH)):
        gat.xoa_tam(p)
    if isinstance(dau, dict):           # bản đang chạy sống tiếp: trả lại dấu "đã lên" đã xoá lúc bắt đầu lượt (FR-016, FR-017)
        try:
            gat.ghi_json(_o(DA_LEN), dau, ma_hoa='utf-8', ensure_ascii=False)
        except OSError as e:
            ghi_tram_log('da-len: không trả lại được (%s)' % e)


def doc_canh():
    """(số tiến trình, tuổi theo giờ sửa tệp) của canh.song; không có, hỏng hay v khác 1 thì None."""
    try:
        tuoi = time.time() - os.path.getmtime(_o(CANH))
    except OSError:
        return None
    j = _doc_json(_o(CANH), kiem=lambda j: isinstance(j, dict) and j.get('v') == 1 and isinstance(j.get('pid'), int) and not isinstance(j.get('pid'), bool) and j['pid'] >= 0)
    return (j['pid'], tuoi) if j else None


def ghi_canh(pid):
    gat.ghi_json(_o(CANH), {'v': 1, 'pid': pid, 'luc': int(time.time())}, ma_hoa='utf-8', ensure_ascii=False)


def co_nguoi_canh(m):
    """Luật số 0 (data-model mục 3), nhìn từ ngoài: số khác 0 còn sống và dấu mới hơn 15 giây, số 0 và dấu mới hơn 60 giây, hay có tiến trình chạy
    từ <TEN>.truoc.exe. Dấu hỏng là dấu cũ; truy vấn tiến trình hỏng thì chỉ dùng hai vế dấu sống (L2)."""
    d = doc_canh()
    if d and ((d[0] and d[1] < 15 and m.song(d[0])) or (not d[0] and d[1] < 60)):
        return True
    try:
        return bool(m.chay_truoc(_tep('.truoc')))
    except Exception as e:
        ghi_tram_log('canh: không xem được tiến trình bản trước (%s), chỉ xét dấu sống' % type(e).__name__)
        return False


def da_len_hon(exe, so):
    """Bản exe đã tự ghi dấu "đã lên" (da-len.json cạnh nó) với số lớn hơn so; chỉ tin số khi mã băm trong dấu khớp tệp (FR-016)."""
    j = _doc_json(os.path.join(os.path.dirname(exe), DA_LEN))
    try:
        return isinstance(j, dict) and _la_so(j.get('ban')) and j['ban'] > so and j.get('bam') == _bam(exe)
    except OSError:
        return False


def ghi_da_len():
    """Dấu "đã lên" (data-model mục 4): sau khi giao diện trả một cổng, ở mọi lần mở mà dấu chưa đúng bản đang chạy (FR-002)."""
    if not getattr(sys, 'frozen', False):
        return False
    bam, p = _bam_toi(), _o(DA_LEN)
    j = _doc_json(p)
    if isinstance(j, dict) and j.get('v') == 1 and j.get('ban') == tram.PHIEN_BAN and j.get('bam') == bam:
        return True
    try:
        gat.ghi_json(p, {'v': 1, 'ban': tram.PHIEN_BAN, 'bam': bam, 'luc': int(time.time())}, ma_hoa='utf-8', ensure_ascii=False)
        return True
    except OSError as e:
        ghi_tram_log('da-len: không ghi được (%s)' % e)
        return False


def _xoa_luot():
    """Bản mới đã lên: xoá tệp lượt, thử lại vài lần trong vài giây (L1). Đã mất (người canh xoá) cũng là xong."""
    for _ in range(5):
        try:
            os.remove(_o(LUOT))
            return True
        except FileNotFoundError:
            return True
        except OSError:
            time.sleep(0.5)
    return False


def doc_ket_qua_luot():
    """Kết quả người canh để lại (contracts mục 4 bước 3): luot-hong vào sổ 'hong' kèm quay_ve, luot-het vào 'het_luot', luot-khong-lui chỉ ghi tram.log."""
    for ten, loai in ((LUOT_HONG, 'hong'), (LUOT_HET, 'het_luot'), (LUOT_KHONG_LUI, '')):
        p = _o(ten)
        if not os.path.exists(p):
            continue
        l = _doc_json(p, kiem=_luot_dung)
        if l and loai:
            nho_ban(loai, l['moi']['bam'], l['moi']['ban'],
                    quay_ve={'tu': l['moi']['ban'], 've': l['truoc']['ban'], 'luc': int(time.time())} if loai == 'hong' else None)
        ghi_tram_log('luot: %s, bản %s' % (ten, l['moi']['ban'] if l else 'không đọc được'))
        gat.xoa_tam(p)


def chot_luot(nen, luot_co, m=None):
    """Chốt main() khi còn tệp lượt (contracts mục 4 bước 5): 'thoat' (đã có người canh), tệp lượt (bản mới của lượt) hay '' (chạy như thường)."""
    trang, l = doc_luot()
    if trang == 'khong':
        return ''
    m = m or May()
    if luot_co:                          # người canh mở mình: không thoát êm, không mở người canh, không bỏ lượt
        return l if l and _bam_toi() == l['moi']['bam'] else ''
    if co_nguoi_canh(m):
        ghi_tram_log('luot: đã có người canh, thoát êm')
        return 'thoat'
    if not l or _bam_toi() != l['moi']['bam']:
        ghi_tram_log('luot: lượt mồ côi (%s), bỏ lượt' % ('tệp lượt hỏng' if not l else 'đang chạy bản cũ'))
        _bo_luot()
        if l:
            dem_mo_coi(l['moi']['bam'], l['moi']['ban'])
        return ''
    ghi_canh(0)                          # bản mới đã ở chỗ chính mà không người canh sống: mở người canh chỉ canh (--pid)
    if os.path.exists(_tep('.truoc')):
        m.mo([_tep('.truoc'), '--canh', '--pid', str(os.getpid())] + (['--nen'] if nen else []))
    return l


def _k32():
    import ctypes
    from ctypes import wintypes
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.OpenProcess.restype, k.OpenProcess.argtypes = wintypes.HANDLE, (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    k.CloseHandle.argtypes = (wintypes.HANDLE,)
    k.WaitForSingleObject.restype, k.WaitForSingleObject.argtypes = wintypes.DWORD, (wintypes.HANDLE, wintypes.DWORD)
    k.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
    k.QueryFullProcessImageNameW.argtypes = (wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD))
    k.GetProcessTimes.argtypes = (wintypes.HANDLE,) + (ctypes.POINTER(wintypes.FILETIME),) * 4
    return ctypes, wintypes, k


class _TayNam:
    """Tay nắm Windows tới một tiến trình: còn giữ thì số tiến trình không bị cấp lại (CHK047)."""

    def __init__(self, k, h, pid):
        self.k, self.h, self.pid = k, h, pid

    def poll(self):
        return None if self.k.WaitForSingleObject(self.h, 0) == 0x102 else 0      # 0x102: chờ hết hạn, tiến trình còn chạy

    def __del__(self):
        self.k.CloseHandle(self.h)


class May:
    """Những gì lượt thay cần từ máy thật. Bài kiểm thay bằng máy giả có đồng hồ ảo."""

    def gio(self):
        return time.time()          # đồng hồ treo tường: máy ngủ dậy thì nhảy, _cho_thuc nhờ đó đếm lại hạn

    def ngu(self, s):
        time.sleep(s)

    def mo(self, args):
        """Mở một bản Bàn Việc: không cửa sổ, tách khỏi tiến trình này, môi trường sạch (không thừa hưởng thư mục giải nén của bản đóng gói đang chạy)."""
        moi_truong = {k: v for k, v in os.environ.items() if not k.upper().startswith(('_MEI', '_PYI'))}
        moi_truong['PYINSTALLER_RESET_ENVIRONMENT'] = '1'
        return subprocess.Popen(list(args), cwd=GOC, env=moi_truong, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                creationflags=0x08000000 | 0x00000008, close_fds=True)

    def nam(self, pid, exe, sau):
        """Tay nắm tới pid nếu nó chạy đúng tệp exe và bắt đầu sau lúc sau (giây); không thì None (contracts mục 2 bước 5)."""
        if os.name != 'nt':
            return None
        ctypes, wintypes, k = _k32()
        h = k.OpenProcess(0x1000 | 0x00100000, False, int(pid))         # đọc thông tin, chờ
        if not h:
            return None
        buf, n, t = ctypes.create_unicode_buffer(32768), wintypes.DWORD(32768), [wintypes.FILETIME() for _ in range(4)]
        if (k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)) and _cung_tep(buf.value, exe) and k.GetProcessTimes(h, *[ctypes.byref(x) for x in t])
                and ((t[0].dwHighDateTime << 32) | t[0].dwLowDateTime) / 1e7 - 11644473600 >= sau):
            return _TayNam(k, h, int(pid))
        k.CloseHandle(h)
        return None

    def song(self, pid):
        if os.name != 'nt':
            try:
                os.kill(pid, 0)
                return True
            except PermissionError:
                return True
            except OSError:
                return False
        ctypes, wintypes, k = _k32()
        h = k.OpenProcess(0x1000, False, int(pid))
        if not h:
            return False
        try:
            ma = wintypes.DWORD()
            return bool(k.GetExitCodeProcess(h, ctypes.byref(ma))) and ma.value == 259    # STILL_ACTIVE
        finally:
            k.CloseHandle(h)

    def _ds(self, loc):
        """[(số, số cha, đường dẫn)] theo bộ lọc WMI (chỉ số hay tên cố định). Hỏng thì ném lỗi."""
        out = subprocess.run([lo_drive.duong_he_thong('powershell'), '-NoProfile', '-Command', "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-CimInstance Win32_Process -Filter \"%s\" | "
                              "ForEach-Object { $_.ProcessId.ToString() + '|' + $_.ParentProcessId.ToString() + '|' + $_.ExecutablePath }" % loc],
                             stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=30, creationflags=0x08000000, check=True).stdout.decode('utf-8', 'replace')
        ra = []
        for ln in out.splitlines():
            a = ln.strip().split('|', 2)
            if len(a) == 3 and a[0].isdigit() and a[1].isdigit():
                ra.append((int(a[0]), int(a[1]), a[2]))
        return ra

    def con(self, pid):
        return [(p, duong) for p, _cha, duong in self._ds('ParentProcessId=%d' % int(pid))]

    def cha(self, pid):
        return next((cha for _p, cha, _d in self._ds('ProcessId=%d' % int(pid))), None)

    def chay_truoc(self, exe):
        ten = os.path.basename(exe)
        if not re.fullmatch(r'[A-Za-z0-9._-]+', ten):
            raise ValueError('tên tệp lạ')
        return [p for p, _cha, duong in self._ds("Name='%s'" % ten) if _cung_tep(duong, exe)]

    def dung(self, pid):
        subprocess.run([os.path.join(lo_drive.thu_muc_he_thong(), 'taskkill.exe'), '/F', '/PID', str(int(pid))], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=20, creationflags=0x08000000)

    def cong(self):
        return any(giao_dien.dang_chay(c) for c in (giao_dien.CONG, giao_dien.CONG + 1, giao_dien.CONG + 2))


def _cho_thuc(m, han, xong, nhip=None):
    """Chờ tối đa han giây máy thức cho tới khi xong() đúng, xem mỗi giây. Hai lần xem cách nhau quá 15 giây là máy vừa thức: hạn đếm lại (U6).
    Hết hạn thì xem xong() lần cuối, sát giây cuối."""
    dau = xem = m.gio()
    while True:
        if xong():
            return True
        now = m.gio()
        thuc = now - xem > 15
        if thuc:
            ghi_tram_log('canh: máy vừa thức sau %d giây, hạn %d giây đếm lại' % (now - xem, han))
            dau = now
        xem = now
        if nhip:
            nhip(thuc)
        if now - dau >= han:
            return xong()
        m.ngu(1)


class _Nhuong(Exception):
    """Người canh khác đã giữ chỗ (L3): thôi, không làm bước nào nữa."""


class _Canh:
    """Dấu sống của người canh (data-model mục 3)."""

    def __init__(self, m):
        self.m, self.pid, self.lam_moi = m, os.getpid(), m.gio()

    def nhan(self):
        """Bước 1: số khác 0 của người canh khác còn sống và dấu mới hơn 15 giây thì không nhận; số 0 hay dấu cũ thì ghi số mình."""
        d = doc_canh()
        if d and d[0] and d[0] != self.pid and d[1] < 15 and self.m.song(d[0]):
            return False
        self.ghi()
        return True

    def ghi(self):
        try:
            ghi_canh(self.pid)
        except OSError as e:
            ghi_tram_log('canh: không ghi được dấu sống (%s)' % e)
        self.lam_moi = self.m.gio()

    def giu(self, ghi=False):
        """Đọc lại dấu trước mỗi bước có tác dụng (I4): đọc được mà mang số khác 0, khác số mình thì nhường; đọc không được hay hỏng thì ghi lại số mình (G3)."""
        j = _doc_json(_o(CANH))
        if isinstance(j, dict) and j.get('v') == 1 and _la_so(j.get('pid')) and j['pid'] != self.pid:
            raise _Nhuong()
        if ghi or not (isinstance(j, dict) and j.get('v') == 1 and j.get('pid') == self.pid):
            self.ghi()

    def nhip(self, thuc=False):
        if thuc or self.m.gio() - self.lam_moi >= 5:      # 5 giây một lần, và ngay khi máy vừa thức
            self.giu(ghi=True)

    def cho(self, han, xong):
        return _cho_thuc(self.m, han, xong, self.nhip)


def _thay_chinh(cho, exe):
    os.replace(cho, exe)


def canh(cho=None, pid=None, nen=False, may=None):
    """Người canh (contracts/tep-lenh-thay-ban.md mục 2): bản trước chạy ở chế độ chờ. Không mở giao diện, không vào ca. Trả một chữ ngắn cho tram.log."""
    m = may or May()
    try:
        return _canh(m, _Canh(m), cho, pid, nen)
    except _Nhuong:
        return 'nhuong'


def _canh(m, k, cho, pid, nen):
    if not k.nhan():
        return 'co-nguoi-canh'
    exe, tep_cho = _tep(), _tep('.moi')
    trang, l = doc_luot()
    if trang == 'khong':
        return 'khong-luot'

    def mo_lai():
        k.giu()
        m.mo([exe] + (['--nen'] if nen else []))

    def khong_lui(mo=True):
        _doi_ten(LUOT, LUOT_KHONG_LUI)            # không nhớ hỏng, không quay_ve
        if mo and not m.cong():
            mo_lai()
        return 'khong-lui'
    if trang == 'hong':
        return khong_lui(pid is None)
    if cho:
        k.cho(60, lambda: not m.song(cho))
    if os.path.exists(tep_cho) and not l['doi']:    # bước 4: đổi tệp
        if _bam_an(tep_cho) != l['moi']['bam']:
            gat.xoa_tam(tep_cho)
            return khong_lui()
        for _ in range(40):
            k.giu()
            try:
                _thay_chinh(tep_cho, exe)
                break
            except OSError:
                k.nhip()
                m.ngu(1)
        else:
            _doi_ten(LUOT, LUOT_HET)
            mo_lai()
            return 'het-luot'
        l['doi'] = True
        try:
            gat.ghi_json(_o(LUOT), l, ma_hoa='utf-8', ensure_ascii=False)
        except OSError as e:
            ghi_tram_log('canh: không ghi được doi: true (%s)' % e)
    if _bam_an(exe) != l['moi']['bam']:              # tệp chờ đã mất mà chưa đổi, hay tệp cài vừa đè giữa lượt (U1)
        return khong_lui()
    k.giu()                                          # bước 5
    if pid is None:
        tt = m.mo([exe, '--luot'] + (['--nen'] if nen else []))
    else:
        tt = m.nam(pid, exe, l['luc'])
        if tt is None:
            ghi_tram_log('canh: tiến trình %d không chạy bản mới của lượt, chỉ chờ tệp lượt' % pid)
    da_len = _o(DA_LEN)

    def xong():
        """Lượt xong: tệp lượt mất, hay dấu "đã lên" mang moi.bam và mới hơn tệp lượt (bản mới không xoá được tệp lượt, L1: người canh xoá)."""
        if not os.path.exists(_o(LUOT)):
            return True
        d = _doc_json(da_len, kiem=lambda j: isinstance(j, dict) and j.get('v') == 1 and j.get('bam') == l['moi']['bam'])
        try:
            if d and os.path.getmtime(da_len) >= os.path.getmtime(_o(LUOT)):
                gat.xoa_tam(_o(LUOT))
                return True
        except OSError:
            return not os.path.exists(_o(LUOT))
        return False
    # bước 6: bản mới thoát sớm thì thôi chờ, chỉ khi không Bàn Việc nào trả lời cổng (CHK049)
    k.cho(120, lambda: xong() or (tt is not None and tt.poll() is not None and not m.cong()))
    if xong():                                       # bước 7
        return 'xong'
    if _bam_an(sys.executable) != l['truoc']['bam']:     # bước 8
        _doi_ten(LUOT, LUOT_KHONG_LUI)
        ghi_tram_log('canh: bản trước lệch mã, không quay về, không dừng bản mới')
        return 'khong-lui'
    if _bam_an(exe) != l['moi']['bam']:
        return khong_lui()
    if xong():                                       # bước 9: xem lại ngay trước khi dừng (U7)
        return 'xong'
    k.giu()
    if tt is not None and tt.poll() is None:
        try:
            ds = m.con(tt.pid)
        except Exception as e:
            ds = []
            ghi_tram_log('canh: không xem được tiến trình con (%s)' % type(e).__name__)
        for p, duong in ds:                          # chỉ tiến trình ứng dụng cùng tệp; không bao giờ dừng theo tên
            if _cung_tep(duong, exe):
                m.dung(p)
            else:
                ghi_tram_log('canh: tiến trình con %d chạy %s, không dừng' % (p, os.path.basename(duong or '?')))
        m.dung(tt.pid)
    tong, i, loi = 0, 0, ''
    while True:                                      # bước 10: đặt lại bản trước
        if xong():
            if not m.cong():                         # đã dừng bản mới: luôn mở lại một bản (U7)
                mo_lai()
            return 'xong-sau-dung'
        if _bam_an(exe) != l['moi']['bam']:
            return khong_lui()
        k.giu()
        tam = gat.ten_tam(exe)
        try:
            shutil.copyfile(sys.executable, tam)
            if _bam(tam) != l['truoc']['bam']:
                raise OSError('bản chép ra lệch mã')
            gat.thay_tam(tam, exe)
            _doi_ten(LUOT, LUOT_HONG)
            ghi_tram_log('canh: bản %s không lên trong 120 giây, đã quay về bản %s' % (l['moi']['ban'], l['truoc']['ban']))
            mo_lai()
            return 'quay-ve'
        except OSError as e:
            loi = e
        finally:
            gat.xoa_tam(tam)
        nghi = (2, 4, 8, 16, 32)[i] if i < 5 else 60     # B1
        i += 1
        if tong + nghi > 600:
            ghi_tram_log('canh: đặt lại bản trước không được sau %d giây (%s), giữ tệp lượt' % (tong, loi))
            return 'khong-dat-lai'
        tong += nghi
        k.cho(nghi, lambda: False)


def _main_canh(ds):
    """<TEN>.truoc.exe --canh [--cho <số> | --pid <số>] [--nen]: chỉ đúng các tham số này, không đường dẫn hay chuỗi nào khác (FR-024)."""
    so, i = {}, 0
    while i < len(ds):
        a = ds[i]
        if a in ('--canh', '--nen'):
            i += 1
        elif a in ('--cho', '--pid') and a not in so and i + 1 < len(ds) and re.fullmatch(r'[0-9]{1,10}', ds[i + 1]):
            so[a] = int(ds[i + 1])
            i += 2
        else:
            return 2
    ghi_tram_log('canh: %s' % canh(so.get('--cho'), so.get('--pid'), '--nen' in ds))
    return 0


def _chep_kiem(nguon, dich, ma):
    """Chép nguon sang tệp tạm cạnh dich, băm lại khớp ma rồi mới thay vào dich; lỗi thì ném OSError, không để lại tệp tạm."""
    tam = gat.ten_tam(dich)
    try:
        shutil.copyfile(nguon, tam)
        if _bam(tam) != ma:
            raise OSError('%s chép ra lệch mã' % os.path.basename(dich))
        gat.thay_tam(tam, dich)
    finally:
        gat.xoa_tam(tam)


def _thoat():
    threading.Timer(0.5, lambda: (khay.tat(), os._exit(0))).start()     # gỡ biểu tượng ở khay trước: bản mới gắn cái của nó


def cap_nhat(p, nen=True, may=None):
    """Bắt đầu một lượt thay bản (contracts/tep-lenh-thay-ban.md mục 1, thứ tự U1, I4): cất bản trước, số 0, tệp lượt, tệp chờ, mở người canh, bắt tay.
    Trả False (không thoát, nhả mọi thứ) khi không làm được; True khi người canh đã nhận lượt và tiến trình này sắp thoát."""
    m = may or May()
    ph = _phieu(os.path.dirname(p))
    if not ph or os.path.exists(_o(LUOT)):         # còn tệp lượt: không bắt đầu lượt mới ở đường nào (FR-012)
        return False
    so, bam, _co = ph
    truoc, cho, da_ghi = _tep('.truoc'), _tep('.moi'), False
    dau = _doc_json(_o(DA_LEN))                     # bỏ lượt thì trả lại, kẻo tiep_quan và tệp cài hạ bản đang chạy (SC-006)
    try:
        _chep_kiem(sys.executable, truoc, _bam_toi())   # cất bản trước (FR-001); không cất được thì không thay
        da_ghi = True
        ghi_canh(0)                                  # số 0 trước tệp lượt (I4)
        gat.xoa_tam(_o(DA_LEN))
        gat.ghi_json(_o(LUOT), {'v': 1, 'luc': int(time.time()), 'nen': bool(nen), 'doi': False, 'moi': {'ban': so, 'bam': bam},
                             'truoc': {'ban': tram.PHIEN_BAN, 'bam': _bam_toi()}}, ma_hoa='utf-8', ensure_ascii=False)
        _chep_kiem(p, cho, bam)                      # tệp chờ sau tệp lượt (U1), băm lại khớp phiếu (FR-007)
        ghi_canh(0)                                  # chép, băm chừng 40 MB có thể lâu: làm mới số 0
        giao_dien.khoa.cat_phien(_o('phien.tam'))    # người đang dùng khỏi đăng nhập lại khi bản sau lên trong 180 giây
        tt = m.mo([truoc, '--canh', '--cho', str(os.getpid())] + (['--nen'] if nen else []))
    except OSError as e:
        print('Không cập nhật được Bàn Việc: %s' % e)
        if da_ghi:
            _bo_luot(dau)
        return False
    bd, da_hoi = m.gio(), {}

    def bat_tay():
        d = doc_canh()
        if not d or not d[0]:
            return False
        if d[0] not in da_hoi:      # bản đóng gói một tệp: số trong dấu là tiến trình ứng dụng, con của tiến trình mồi tt
            try:
                da_hoi[d[0]] = d[0] == tt.pid or m.cha(d[0]) == tt.pid
            except Exception:
                da_hoi[d[0]] = False
        return da_hoi[d[0]]
    if not _cho_thuc(m, 60, bat_tay):
        ghi_tram_log('cap-nhat: người canh không báo sống sau %d giây, bỏ lượt' % (m.gio() - bd))
        try:
            for p2, duong in m.con(tt.pid) or []:
                if _cung_tep(duong, truoc):
                    m.dung(p2)
        except Exception as e:
            ghi_tram_log('cap-nhat: không xem được tiến trình con của người canh (%s)' % type(e).__name__)
        if tt.poll() is None:
            m.dung(tt.pid)
        _bo_luot(dau)
        dem_mo_coi(bam, so)
        return False
    ghi_tram_log('cap-nhat: người canh báo sống sau %d giây' % (m.gio() - bd))
    print('Bàn Việc cập nhật lên bản mới rồi chạy lại.')
    _thoat()
    return True


class _ChuaLen(Exception):
    """Bản mới của lượt chưa ghi được dấu "đã lên": chưa bật Gửi, Drive, việc nền dài (B7)."""


# ---------- B27: bước dừng trước lượt thay của bản đang chạy (contracts/buoc-dung-va-phieu.md; data-model mục 6) ----------
class _LuotDung:
    def __init__(self):
        self.xong, self.ket_qua = threading.Event(), False      # buoc_dung.xong cho các lần bấm nhập lượt, buoc_dung.ket_qua


_DUNG_KHOA, _DUNG = threading.Lock(), [None]                    # buoc_dung.dang: một lượt (FR-012)


def da_ranh(thu_muc):
    """Lúc xét đã rảnh chưa, không giữ gì (đường tự cập nhật, CHK026): không việc dở, không lượt gửi, không lượt Drive."""
    hg, dv = giao_dien.S.get('hop_gui'), giao_dien.S.get('drive')
    return dang_lam_viec(thu_muc) is False and not (hg and hg.khoa.locked()) and not (dv and dv.tt.get('dang'))


def _giu_drive(dv):
    with dv.khoa:                       # giữ chỗ từ ngoài (research R4): vong và _nen thấy tt['dang'] khác rỗng thì không kéo mới
        if dv.tt.get('dang'):
            return False
        dv.tt['dang'] = 'cap-nhat'
        return True


def _tha_drive(dv):
    with dv.khoa:
        if dv.tt.get('dang') == 'cap-nhat':
            dv.tt['dang'] = ''


def _nha(giu):
    """Nhả những gì bước dừng đang giữ (buoc_dung.giu), ngược thứ tự đã lấy."""
    while giu:
        giu.pop()()


def buoc_dung(thu_muc, giu, han=600, nhip=2):
    """Bước dừng (FR-010): ngừng nhận việc mới, chờ việc dở, lượt gửi, lượt Drive xong rồi giữ cả ba (cách nhả ghi vào giu), trả True.
    Quá han giây hay không đọc được dang-lam: nhả hết, trả False. Phần gửi hay Drive không bật thì coi là rảnh (CHK022)."""
    tram.NGUNG_NHAN.set()
    giu.append(tram.NGUNG_NHAN.clear)
    hg, dv = giao_dien.S.get('hop_gui'), giao_dien.S.get('drive')
    het, co_dv, lan = time.monotonic() + han, not dv, 0
    while True:
        dl = dang_lam_viec(thu_muc)
        if dl is None:
            ghi_tram_log('cap-nhat: không đọc được dang-lam, hoãn')
            break
        if not co_dv and _giu_drive(dv):
            co_dv = True
            giu.append(lambda: _tha_drive(dv))
        # lan > 0: trợ lý vừa qua chỗ xét cờ trước khi cờ bật kịp chuyển việc vào dang-lam sau một nhịp
        if lan and not dl and co_dv and (not hg or hg.khoa.acquire(blocking=False)):
            if hg:
                giu.append(hg.khoa.release)
            return True
        if time.monotonic() >= het:
            ghi_tram_log('cap-nhat: chờ việc dở, lượt gửi, lượt Drive quá %d giây, hoãn' % han)
            break
        lan += 1
        time.sleep(nhip)
    _nha(giu)
    return False


def lam_cap_nhat(tim, thu_muc, han=600, nhip=2, may=None):
    """Một lượt cập nhật của bản đang chạy (bấm Cập nhật, tự cập nhật): tim() trả bản mới hợp lệ → bước dừng → cap_nhat.
    Đang có lượt thì nhập lượt đó, trả cùng kết quả (FR-012). Không có bản mới thì không tạm ngừng gì (CHK020).
    Hỏng sau bước dừng: nhả cả ba, mời lại sau 30 phút, ghi tram.log (CHK023)."""
    with _DUNG_KHOA:
        l, moi = _DUNG[0], _DUNG[0] is None
        if moi:
            l = _DUNG[0] = _LuotDung()
    if not moi:
        l.xong.wait()
        return l.ket_qua
    giu = []
    try:
        p = None if os.path.exists(_o(LUOT)) else tim()     # còn tệp lượt (bản mới chưa có dấu): không bắt đầu, không đụng cờ ngừng nhận
        if p:
            try:
                l.ket_qua = buoc_dung(thu_muc, giu, han, nhip) and cap_nhat(p, True, may)
            except Exception as e:
                ghi_tram_log('cap-nhat: lỗi %s' % type(e).__name__)
            if not l.ket_qua:
                _nha(giu)
                giao_dien.S.update(ban_moi=False, ban_moi_tu=time.time() + 1800)
                ghi_tram_log('cap-nhat: chưa thay được, trợ lý nhận việc lại, nửa giờ sau mời lại')
    finally:
        if not l.ket_qua:               # đã thay thì giữ lượt tới khi tiến trình thoát: lần bấm sau cũng nhận True
            with _DUNG_KHOA:
                _DUNG[0] = None
        l.xong.set()
    return l.ket_qua


def tu_cap_nhat(p, thu_muc):
    """Đường tự cập nhật (vòng mỗi phút): không ai mở cửa sổ quá 30 giây, đã tới giờ mời lại và lúc xét đã rảnh thì đi qua bước dừng;
    chưa rảnh thì không tạm ngừng gì, phút sau xét lại (CHK026)."""
    now = time.time()
    if p and now - giao_dien.S.get('xem_luc', 0) > 30 and now >= giao_dien.S.get('ban_moi_tu', 0) and da_ranh(thu_muc):
        return lam_cap_nhat(lambda: p, thu_muc)
    return False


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
    if '--canh' in sys.argv[1:]:                   # B27: bản trước chạy làm người canh của một lượt thay (không giao diện, không vào ca)
        return _main_canh(sys.argv[1:])
    nen, luot_co = '--nen' in sys.argv[1:], '--luot' in sys.argv[1:]     # --luot: "tôi là bản mới do người canh của lượt này mở" (CHK046)
    tham_so = [a for a in sys.argv[1:] if a not in ('--nen', '--luot')]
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
        kq, gt = mot_tien_trinh.cho(may, nen or luot_co)   # bản mới của lượt không nhường cửa sổ chờ của lần bấm khác: chỉ chờ khoá
        if kq != 'khoa':
            dong_cho()
            if kq == 'ban' and not nen:
                may.mo_cua_so(gt[0])
            elif kq == 'het' and not nen:
                bao(LOI_CHO_LAU)
            return 0
        k = gt
    try:
        return _main_giu_khoa(nen, luot_co)
    finally:
        dong_cho()
        may.tha_khoa(k)


def _main_giu_khoa(nen, luot_co=False):
    doc_ket_qua_luot()
    if not os.path.exists(_o(LUOT)):    # dọn dấu vết của lần cập nhật trước; còn tệp lượt thì tệp chờ là của lượt đó (FR-009)
        gat.xoa_tam(_tep('.moi'))
    if tiep_quan(nen):                  # file vừa tải về, máy đã có Bàn Việc cài sẵn: thay bản đó rồi nhường chỗ
        return 0
    for cong in (giao_dien.CONG, giao_dien.CONG + 1, giao_dien.CONG + 2):
        if giao_dien.dang_chay(cong):   # Bàn Việc đang trực rồi: bấm đúp lần nữa chỉ mở lại cửa sổ
            if not nen:
                giao_dien.mo_cua_so(cong)
            return 0
    luot = chot_luot(nen, luot_co)
    if luot == 'thoat':
        return 0
    if not luot:                        # sớm nhất có thể, trước cả lúc chờ duyệt máy mới (R3); chạy nền, im lặng tới khi có trang
        bat_lo_claude()                 # bản mới của một lượt thay: bật sau dấu "đã lên" ở chay_ca (FR-035 B7: trước dấu không tự cài)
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
    if not vua_cai and c.get('tu_chay'):                     # B27: lối tự chạy theo nội dung mới (mở người canh khi còn tệp lượt)
        cai_tu_chay()
    if not (c.get('chung') and os.path.isdir(c['chung'])):   # thư mục Chung được chia sẻ sau lúc cài: tự nhận, khỏi phải cài lại
        nhan_tu_may_chu()
    ch = tim_chung(c['thu_muc'], c.get('chung') or '')       # cấu hình trỏ vào chỗ cũ, hay Syncthing của máy không đọc được: lấy chỗ đang đồng bộ thật
    if ch and ch != c.get('chung'):
        c['chung'] = ch
        try:
            gat.ghi_json(CAU_HINH, c, bak=True, ma_hoa='utf-8', ensure_ascii=False, indent=1)
        except OSError:
            pass
    p = None if os.path.exists(_o(LUOT)) else ban_moi(c.get('chung') or '', c['thu_muc'])
    if p and cap_nhat(p, nen):   # có bản mới thì thay trước khi vào ca (lượt lúc mở: không có bước dừng)
        time.sleep(3)
        return 0
    return chay_ca(c, nen, vua_cai, luot=luot or None)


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
        except Exception as e:     # ValueError: vai, kỹ năng, nguồn sai (FR-030); lỗi khác cũng không làm Bàn Việc thoát, kể cả bản mới của lượt sau dấu
            if not isinstance(e, ValueError):
                ghi_tram_log('vao-ca: %s %s: %s' % (t['ten'], type(e).__name__, e))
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


def chay_ca(c, nen=False, vua_cai=False, luot=None):
    """Cho từng tác nhân vào ca (khi Claude sẵn sàng, xem nhip_tro_ly), rồi trực: giao diện, gửi, Drive, kể về máy chủ, cập nhật.
    luot: tệp lượt khi đây là bản mới của một lượt thay (contracts/tep-lenh-thay-ban.md mục 4 bước 6-7, giao ước FR-034, FR-035):
    trước dấu "đã lên" không nhận việc nào; lượt tự lo Claude và trợ lý vào ca chỉ sau dấu (vào ca sớm hay muộn không thuộc bất biến, X1)."""
    if luot:
        tram.NGUNG_NHAN.set()       # trước dấu "đã lên" không nhận việc nào (B7)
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
    if not luot:                    # bản mới của lượt: trợ lý vào ca sau dấu, ở vòng mỗi giây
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
        print(kieu_moi.chu('Không mở được giao diện: các cổng 8766 đến 8768 trên máy này đang bận. Bàn Việc vẫn trực.',
                           'Không mở được giao diện: chỗ Bàn Việc dùng trên máy này đang bị chương trình khác giữ. Bàn Việc vẫn trực.'))
    elif not nen:   # tự chạy lúc bật máy thì trực ngầm; bấm đúp BanViec.exe để mở cửa sổ
        giao_dien.mo_cua_so(cong)
    if cong:
        ghi_da_len()
        if luot and not _xoa_luot():
            ghi_tram_log('luot: đã lên nhưng không xoá được luot-thay.json, vẫn nhận việc (G2)')
    if luot and not cong:
        ghi_tram_log('luot: giao diện không lên, không ghi dấu; người canh quay về bản trước')
    elif luot:
        tram.NGUNG_NHAN.clear()
        lo = bat_lo_claude()        # sau dấu: lượt tự lo Claude (B23-1) như lần mở thường; chưa đăng nhập Claude không chặn dấu (B8)
        if lo is not None:
            lo.dat_thu_muc(c['thu_muc'])
    if quay_ve_hien():
        giao_dien.ghi('tram', 'Bản mới chưa chạy được trên máy này, đã báo người điều hành.')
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
        """Người dùng bấm Cập nhật: qua bước dừng rồi thay bản mới, chạy lại ngầm; trang đang mở tự tải lại khi bản mới lên.
        Lời đáp giữ tới khi bước dừng xong; lần bấm khi đang có lượt thì nhập lượt đó."""
        return lam_cap_nhat(lambda: ban_moi(giao_dien.S.get('chung') or chung, c['thu_muc']), c['thu_muc'])
    giao_dien.S['cap_nhat'] = cap_nhat_ngay
    kho = giu_tam.kho_tam(c['thu_muc']) if not luot or cong else None     # bản mới của lượt chưa có dấu: không Gửi, không Drive, không việc nền dài (B7)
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
        if luot and not cong:
            raise _ChuaLen()
        dv = giao_dien.S['drive'] = drive_ban.DriveBan(c['thu_muc'], lambda: giao_dien.S.get('chung') or chung or '')
        dv.day = lambda: st_quet_ngay(c['thu_muc'], (tram.HOP_THU,))
        threading.Thread(target=dv.vong, daemon=True).start()
    except _ChuaLen:
        pass
    except Exception as e:
        print('Không bật được phần Google Drive: %s' % e, flush=True)
    try:      # bản 63: tự cài Google Drive for desktop, chờ đăng nhập một lần, chờ thư mục bàn hiện trên ổ (thẻ Chuẩn bị máy làm việc)
        if luot and not cong:
            raise _ChuaLen()
        bat_lo_drive(c['thu_muc'])
    except _ChuaLen:
        pass
    except Exception as e:
        print('Không bật được phần chuẩn bị máy làm việc: %s' % e, flush=True)
    if cong:  # biểu tượng ở khay cạnh đồng hồ: bấm là mở cửa sổ Bàn Việc
        def thoat():    # menu bấm phải ở khay: thoát hẳn, không chạy nền nữa (mở lại BanViec.exe là chạy lại)
            giao_dien.ghi('tram', 'Thoát Bàn Việc từ biểu tượng ở khay')
            khay.tat()
            os._exit(0)
        khay.bat('Bàn Việc ' + (giao_dien.S.get('ten') or ''), lambda man='': giao_dien.mo_cua_so(cong, man), bao_nen=bool(nen), thoat=thoat)
        giao_dien.S['tat_khay'] = khay.tat
    dem, d_cu, ke_cu = 0, None, None
    try:
        while True:
            time.sleep(1)
            dem += 1
            if not luot or cong:    # bản mới của lượt mà giao diện không lên: không dấu, không trợ lý; người canh quay về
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
            if cong and kieu_moi.BAT and dem % 5 == 4:    # B24 FR-030: thông báo khay khi góp ý được trả lời, việc xong, việc bị trả lại
                try:
                    xong = giao_dien._viec(os.path.join(c['thu_muc'], tram.HOP_THU, 'viec-xong'), 'xong')[1]
                    tb = vong_khay(_KHAY, su_viec_khay(gop_y.xem(c['thu_muc']), xong), time.time(), _tien_canh())
                    if tb:
                        khay.bao(*tb)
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
                    ld = giao_dien.S.get('lo_drive')
                    x = ld.ma_xac_minh() if ld else ''
                    if x:           # B36: mã xác minh Gmail đọc được trong thư mục bàn trên ổ Drive (bàn tự đăng ký, máy chủ so với mã băm)
                        d['xac_minh'] = x
                    qv = quay_ve_hien()
                    if qv:          # B27: vừa quay về bản cũ, kể về máy chủ (FR-015, contracts/may-nay-quay-ve.md)
                        d['quay_ve'] = qv
                    d_cu = dict(d, **({} if d['thay'] else chan_doan(c['thu_muc'])))
                    may_nay = ghi_may_nay(c['thu_muc'], may_nay_gon(dict(d_cu, **({'claude': ke} if ke is not None else {}))), may_nay)
                except Exception:
                    pass
            if dem % 60 == 20:   # mỗi phút xem một lần có bản mới chưa (ở thư mục Chung, hoặc trong hộp thư của chính bàn này)
                p = ban_moi(giao_dien.S.get('chung') or chung, c['thu_muc'])
                giao_dien.S['ban_moi'] = bool(p) and time.time() >= giao_dien.S.get('ban_moi_tu', 0)
                giao_dien.S['ban_moi_gi'] = ban_moi_gi(p) if p else []
                # không ai mở cửa sổ và đã rảnh: tự thay qua bước dừng. Đang có người dùng thì trang che màn hình bằng nút Cập nhật, bấm một lần là xong
                if p:
                    tu_cap_nhat(p, c['thu_muc'])
    except KeyboardInterrupt:
        print('Bàn Việc dừng.')
    return 0




if __name__ == '__main__':
    sys.exit(main())
