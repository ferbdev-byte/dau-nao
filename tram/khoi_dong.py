# -*- coding: utf-8 -*-
"""Lối vào của Tram.exe: bấm đúp là chạy. Không cần gõ lệnh, không cần cài Python, bình thường không phải chọn gì.

Lần đầu chạy, Trạm tự làm hết phần cài đặt:
1. Tìm Claude Code trên máy. Chưa có thì nói rõ cách cài rồi dừng.
2. Đọc cấu hình Syncthing của máy này để biết thư mục làm việc đang đồng bộ về máy chủ, và thư mục Chung\\Claude nếu có.
   Chỉ có một thư mục làm việc thì chọn luôn; có nhiều thì hỏi; không tìm thấy thì mở cửa sổ chọn thư mục.
3. Từ chối chạy trên máy chủ: thư mục kho của máy chủ chỉ để nhận file, Trạm phải chạy trên máy làm việc.
4. Hỏi một câu có cho Trạm tự chạy khi bật máy không.
Lựa chọn lưu vào tram.json cạnh Tram.exe; những lần sau chạy thẳng. Muốn cài lại thì xoá tram.json.
Gõ lệnh như tram.py vẫn được: Tram.exe "C:\\BaoLongScrap" --mot-lan
"""
import json
import os
import sys
import xml.etree.ElementTree as ET

import tram

GOC = os.path.dirname(sys.executable if getattr(sys, 'frozen', False) else os.path.abspath(__file__))
CAU_HINH = os.path.join(GOC, 'tram.json')
KHOI_DONG = os.path.join(os.environ.get('APPDATA', ''), 'Microsoft', 'Windows', 'Start Menu', 'Programs', 'Startup', 'Tram Bao Long Scrap.cmd')


def _tk():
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
        mb.showinfo('Trạm', chu, parent=r)
        r.destroy()


def hoi_co(chu):
    r, _, mb = _tk()
    if not r:
        return input(chu + ' (c/k): ').strip().lower().startswith('c')
    kq = mb.askyesno('Trạm', chu, parent=r)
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
    w.title('Trạm')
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


def thu_muc_syncthing():
    """Các thư mục Syncthing đang đồng bộ trên máy này: (thư mục làm việc, thư mục Chung\\Claude)."""
    lam, chung = [], ''
    for goc in (os.environ.get('LOCALAPPDATA', ''), os.environ.get('APPDATA', '')):
        p = os.path.join(goc, 'Syncthing', 'config.xml')
        try:
            root = ET.parse(p).getroot()
        except Exception:
            continue
        for f in root.findall('folder'):
            duong = os.path.normpath(os.path.expandvars(os.path.expanduser(f.get('path', ''))))
            nhan = (f.get('label') or f.get('id') or '').lower()
            if not os.path.isdir(duong):
                continue
            ten = duong.replace('/', '\\').rstrip('\\').lower()
            if ten.endswith('\\chung\\claude') or ten.endswith('\\chung') or nhan.startswith('chung'):
                chung = chung or (duong if ten.endswith('claude') else (os.path.join(duong, 'Claude') if os.path.isdir(os.path.join(duong, 'Claude')) else duong))
            elif duong not in lam:
                lam.append(duong)
        if lam or chung:
            break
    return lam, chung


def cai_tu_chay():
    try:
        os.makedirs(os.path.dirname(KHOI_DONG), exist_ok=True)
        with open(KHOI_DONG, 'w', encoding='ascii', errors='replace') as f:
            f.write('@echo off\r\ncd /d "%s"\r\nstart "Tram" "%s"\r\n' % (GOC, os.path.join(GOC, 'Tram.exe')))
        return True
    except OSError:
        return False


def cai_dat():
    """Lần chạy đầu: tự tìm mọi thứ, chỉ hỏi khi không tự quyết được."""
    if os.path.isdir(r'C:\Kho\_DAU-NAO'):
        bao('Đây là máy chủ, không phải máy làm việc.\n\nChép thư mục chứa Tram.exe sang máy làm việc của nhân viên rồi bấm đúp Tram.exe ở đó.')
        return None
    if not tram.tim_claude():
        bao('Máy này chưa có Claude Code.\n\nCài Claude Code từ claude.com/download, đăng nhập bằng tài khoản Claude của bạn, rồi bấm đúp Tram.exe lại.')
        return None
    lam, chung = thu_muc_syncthing()
    if len(lam) == 1:
        tm = lam[0]
    elif len(lam) > 1:
        tm = chon_mot('Máy này đồng bộ nhiều thư mục. Chọn thư mục làm việc của bạn:', lam)
    else:
        bao('Không tìm thấy thư mục nào đang đồng bộ bằng Syncthing.\n\nNếu máy đã cài Syncthing, chọn thư mục làm việc ở cửa sổ tiếp theo. Nếu chưa, nhờ anh Cường cài Syncthing trước.')
        tm = chon_thu_muc('Chọn thư mục làm việc đang đồng bộ về máy chủ')
    if not tm or not os.path.isdir(tm):
        return None
    c = {'thu_muc': tm, 'chung': chung}
    c['tu_chay'] = hoi_co('Cho Trạm tự chạy mỗi khi bật máy?\n\nNên chọn Yes: như vậy việc anh Cường giao luôn có người nhận.') and cai_tu_chay()
    try:
        with open(CAU_HINH, 'w', encoding='utf-8') as f:
            json.dump(c, f, ensure_ascii=False, indent=1)
    except OSError:
        pass
    bao('Đã cài xong Trạm.\n\nThư mục làm việc: %s%s%s\n\nĐể cửa sổ đen của Trạm mở; đóng nó là Trạm nghỉ.' % (
        tm, ('\nKỹ năng chung: ' + chung) if chung else '', '\nTự chạy khi bật máy: có' if c['tu_chay'] else ''))
    return c


def doc_cau_hinh():
    try:
        with open(CAU_HINH, encoding='utf-8') as f:
            c = json.load(f)
        if isinstance(c, dict) and os.path.isdir(c.get('thu_muc', '')):
            return c
    except Exception:
        pass
    return None


def main():
    for luong in (sys.stdout, sys.stderr):   # cửa sổ lệnh Windows mặc định không in được chữ có dấu
        try:
            luong.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass
    if len(sys.argv) > 1:   # gõ lệnh như tram.py
        return tram.main(sys.argv[1:])
    c = doc_cau_hinh() or cai_dat()
    if not c:
        print('Trạm chưa cài xong. Đóng cửa sổ này, làm theo lời nhắn rồi bấm đúp Tram.exe lại.')
        input('Nhấn Enter để đóng.')
        return 2
    print('Trạm đang trực cho thư mục %s. Để cửa sổ này mở; đóng cửa sổ là Trạm nghỉ.' % c['thu_muc'])
    a = [c['thu_muc']] + (['--chung', c['chung']] if c.get('chung') and os.path.isdir(c['chung']) else [])
    ma = tram.main(a)
    if ma:
        input('Nhấn Enter để đóng.')
    return ma


if __name__ == '__main__':
    sys.exit(main())
