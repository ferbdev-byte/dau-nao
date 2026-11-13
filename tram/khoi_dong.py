# -*- coding: utf-8 -*-
"""Lối vào của Tram.exe: bấm đúp là chạy. Không cần gõ lệnh, không cần cài Python, bình thường không phải chọn gì.

Lần đầu chạy, Trạm tự làm hết phần cài đặt:
1. Tìm Claude Code trên máy. Chưa có thì nói rõ cách cài rồi dừng.
2. Đọc cấu hình Syncthing của máy này để biết thư mục làm việc đang đồng bộ về máy chủ, và thư mục Chung\\Claude nếu có.
   Chỉ có một thư mục làm việc thì chọn luôn; có nhiều thì hỏi; không tìm thấy thì mở cửa sổ chọn thư mục.
3. Từ chối chạy trên máy chủ: thư mục kho của máy chủ chỉ để nhận file, Trạm phải chạy trên máy làm việc.
4. Hỏi một câu có cho Trạm tự chạy khi bật máy không.
Lựa chọn lưu vào tram.json cạnh Tram.exe; những lần sau chạy thẳng. Muốn cài lại thì xoá tram.json.

Nhiều tác nhân trên một máy: sửa danh sách "tac_nhan" trong tram.json, ví dụ
    "tac_nhan": [{"ten": "claude-1", "vai": "bao-gia"}, {"ten": "claude-2", "vai": "hop-dong"}, {"ten": "claude-3"}]
Mỗi tác nhân một tên riêng (claude-1 đến claude-5). Tác nhân có vai chỉ nhận việc của vai đó và chỉ làm theo kỹ năng của vai;
tác nhân không ghi vai nhận việc chung. Lúc vào ca, Trạm nạp vai và kỹ năng; thiếu gì thì tác nhân đó không chạy và Trạm nói rõ lý do.
Gõ lệnh như tram.py vẫn được: Tram.exe "C:\\BaoLongScrap" --mot-lan
"""
import json
import os
import re
import sys
import threading
import time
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
    c = {'thu_muc': tm, 'chung': chung, 'tac_nhan': [{'ten': 'claude-1'}]}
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
    return chay_ca(c)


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


def chay_ca(c):
    """Cho từng tác nhân vào ca: nạp vai và kỹ năng, rồi mỗi tác nhân một luồng trực hộp thư."""
    claude = tram.tim_claude()
    if not claude:
        print('Không tìm thấy Claude Code trên máy này. Cài Claude Code, đăng nhập, rồi chạy lại.')
        input('Nhấn Enter để đóng.')
        return 2
    chung = c.get('chung') if c.get('chung') and os.path.isdir(c['chung']) else None
    khoa = threading.Lock()

    def ghi_cua(ten):
        def ghi(s):
            with khoa:
                print('[%s %s] %s' % (time.strftime('%H:%M'), ten, s), flush=True)
        return ghi
    luong, ds = [], danh_sach_tac_nhan(c)
    vai_ds = sorted({t['vai'] for t in ds if t['vai']})
    nha = tram.nha_may()
    try:   # đặt ngay khi đăng nhập, trước cả khi tác nhân vào ca: mọi trợ lý mở trên máy đều đọc quy tắc công ty trước
        if tram.dat_khoi_dau(c['thu_muc'], chung, vai_ds, nha):
            print('Đã đặt quy tắc công ty cho mọi trợ lý trên máy này (Claude, Codex, Gemini).', flush=True)
    except OSError as e:
        print('Không đặt được quy tắc công ty: %s' % e, flush=True)
    for t in ds:
        try:
            tram.vao_ca(c['thu_muc'], t['ten'], chung, t['vai'], t['nguon'])
        except ValueError as e:
            print('Tác nhân %s không vào ca: %s.' % (t['ten'], e))
            continue
        th = threading.Thread(target=tram.chay, daemon=True, args=(c['thu_muc'], t['ten'], claude),
                              kwargs={'ghi': ghi_cua(t['ten']), 'chung': chung, 'vai': t['vai'], 'vai_ds': vai_ds, 'nha': nha})
        th.start()
        luong.append(th)
    if not luong:
        print('Không tác nhân nào vào ca được. Sửa tram.json theo lời báo ở trên rồi chạy lại.')
        input('Nhấn Enter để đóng.')
        return 2
    print('Trạm đang trực cho thư mục %s với %d tác nhân. Để cửa sổ này mở; đóng cửa sổ là Trạm nghỉ.' % (c['thu_muc'], len(luong)))
    tram.don_phieu(c['thu_muc'])
    try:
        if not quay_tai_lieu(c['thu_muc'], luong):   # máy không mở được cửa sổ thì trực như cũ
            while any(th.is_alive() for th in luong):
                time.sleep(1)
    except KeyboardInterrupt:
        print('Trạm dừng.')
    return 0


def quay_tai_lieu(thu_muc, luong):
    """Cửa sổ lấy tài liệu: gõ một câu, máy chủ tra sổ rồi đưa file về thư mục Tai-lieu-nhan. Trả về False nếu không mở được cửa sổ."""
    try:
        import tkinter
        r = tkinter.Tk()
    except Exception:
        return False
    r.title('Trạm Bảo Long Scrap: lấy tài liệu')
    r.geometry('640x430')
    r.minsize(480, 360)
    F = ('Segoe UI', 11)
    tkinter.Label(r, text='Cần tài liệu gì?', font=('Segoe UI', 15, 'bold'), anchor='w').pack(fill='x', padx=14, pady=(12, 2))
    tkinter.Label(r, text='Ví dụ: hợp đồng Nguyễn Văn A, hoặc báo giá công ty ABC phường Tân Định. Gõ không dấu cũng được.',
                  font=('Segoe UI', 9), fg='#586981', anchor='w', justify='left', wraplength=600).pack(fill='x', padx=14)
    hang = tkinter.Frame(r)
    hang.pack(fill='x', padx=14, pady=8)
    o = tkinter.Entry(hang, font=F)
    o.pack(side='left', fill='x', expand=True, ipady=4)
    nut = tkinter.Button(hang, text='Tìm', font=F, width=9)
    nut.pack(side='left', padx=(8, 0))
    tt = tkinter.Label(r, text='Trạm đang trực. Tài liệu lấy về nằm trong thư mục %s.' % tram.NHAN, font=('Segoe UI', 10), anchor='w', justify='left', wraplength=600)
    tt.pack(fill='x', padx=14)
    lb = tkinter.Listbox(r, font=F, activestyle='none')
    lb.pack(fill='both', expand=True, padx=14, pady=8)
    duoi = tkinter.Frame(r)
    duoi.pack(fill='x', padx=14, pady=(0, 12))
    lay = tkinter.Button(duoi, text='Lấy tài liệu đã chọn', font=F, state='disabled')
    lay.pack(side='left')
    mo = tkinter.Button(duoi, text='Mở thư mục tài liệu đã lấy', font=F)
    mo.pack(side='right')
    S = {'ma': None, 'het': 0, 'ds': []}

    def gui(hoi=None, chon=None):
        try:
            S['ma'] = tram.xin_tai_lieu(thu_muc, hoi, chon)
        except OSError as e:
            tt.config(text='Không ghi được phiếu xin: %s' % e)
            return
        S['het'] = time.time() + 180
        nut.config(state='disabled')
        lay.config(state='disabled')
        tt.config(text='Đã gửi về máy chủ, đang chờ trả lời (thường 10 đến 30 giây)...')

    def tim(_e=None):
        hoi = o.get().strip()
        if len(hoi) < 2:
            tt.config(text='Viết tên khách, số hợp đồng hoặc địa chỉ của tài liệu cần lấy.')
            return
        lb.delete(0, 'end')
        S['ds'] = []
        gui(hoi=hoi)

    def chon(_e=None):
        i = lb.curselection()
        if i and S['ds'] and S['ma'] is None:
            gui(chon=S['ds'][i[0]][0])

    def mo_thu_muc():
        d = os.path.join(thu_muc, tram.NHAN)
        os.makedirs(d, exist_ok=True)
        try:
            os.startfile(d)
        except Exception:
            tt.config(text='Thư mục tài liệu đã lấy: %s' % d)

    def nhip():
        if S['ma']:
            j = tram.doc_tra(thu_muc, S['ma'])
            if j:
                chinh, ds = tram.noi_tra(j)
                S['ma'], S['ds'] = None, ds if j.get('tt') == 'chon' else []
                lb.delete(0, 'end')
                for _so, dong in ds:
                    lb.insert('end', dong)
                tt.config(text=chinh)
                nut.config(state='normal')
                lay.config(state='normal' if S['ds'] else 'disabled')
                if j.get('tt') == 'da-giao':
                    o.delete(0, 'end')
            elif time.time() > S['het']:
                S['ma'] = None
                nut.config(state='normal')
                tt.config(text='Máy chủ chưa trả lời. Kiểm tra Syncthing đang chạy và máy chủ đang bật, rồi thử lại.')
        if not any(th.is_alive() for th in luong):
            tt.config(text='Các trợ lý đã dừng. Đóng cửa sổ rồi mở lại Trạm.')
        r.after(1000, nhip)

    nut.config(command=tim)
    lay.config(command=chon)
    mo.config(command=mo_thu_muc)
    o.bind('<Return>', tim)
    lb.bind('<Double-Button-1>', chon)
    o.focus_set()
    r.after(1000, nhip)
    r.mainloop()
    return True


if __name__ == '__main__':
    sys.exit(main())
