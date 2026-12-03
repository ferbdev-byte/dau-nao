# -*- coding: utf-8 -*-
"""Hộp tự vẽ của Bàn Việc (B24 M27 đến M30, contracts/hop-tu-ve.md): hộp báo, hộp hỏi Có/Không, cửa sổ chọn thư mục, cửa sổ nối máy và cửa sổ
chờ, vẽ bằng tkinter theo màu DNA chung (van-phong/src/css/dna.css), thay messagebox, askyesno và MessageBoxW. Chỉ gọi khi kieu_moi.BAT bật;
cờ tắt thì khoi_dong, khay, mot_tien_trinh đi đúng đường cũ.

Mọi cửa sổ đi qua MỘT hàm _ve(loai, o); bài kiểm thay nó (và _mb, _log) trong tiến trình, chỉ tests/ được gán (bài quét chứng minh).
Tk không mở được: ghi tram.log trước (không phải Windows thì in ra), rồi bao dùng hộp Windows MỘT nút cùng lời, hoi trả Không, chon và noi_may
trả None. Không cổng nghe, không trình duyệt, không đường dẫn hay tham số tự do từ người dùng.
"""
import os

import kieu_moi

# màu lấy đúng token của dna.css (bài test_b24_hop so từng mã); viền dùng --dna-tat vì Tk không có màu trong suốt
MAU = {'nen': '#0b0b0e', 'the': '#15151b', 'the2': '#1b1b23', 'chu': '#f3f2ef', 'chu2': '#b4b3b8', 'mo': '#7c7b84', 'tat': '#4a4a55',
       'ok': '#3ddc97', 'loi': '#ff5a4e'}
_HONG = [False]      # lần gọi gần nhất hỏng vì Tk (chỗ gọi phân biệt "người dùng đóng" với "không mở được")


def tieu_de():
    """Tiêu đề mọi cửa sổ của hộp: không bắt đầu bằng "Bàn Việc" (H-032). Chỉ gọi khi cờ bật."""
    return kieu_moi.chu('Bàn Việc', 'Thông báo của Bàn Việc')


def _log(chu):
    try:
        import khoi_dong
        khoi_dong.ghi_tram_log(chu)
    except Exception:
        pass
    if os.name != 'nt':
        print(chu, flush=True)


def _mb(chu):
    """Dự phòng của bao khi Tk hỏng: hộp Windows MỘT nút cùng lời (ngoại lệ loại (b)). Không phải Windows thì in ra."""
    if os.name != 'nt':
        print(chu, flush=True)
        return
    import ctypes
    ctypes.windll.user32.MessageBoxW(None, chu, tieu_de(), 0x40 | 0x40000 | 0x10000)    # MB_ICONINFORMATION | MB_TOPMOST | MB_SETFOREGROUND


def _goi(loai, o):
    _HONG[0] = False
    try:
        return _ve(loai, o)
    except Exception as e:
        _HONG[0] = True
        _log('Không mở được cửa sổ %s của Bàn Việc: %s' % (loai, e))
        return None


def vua_hong():
    return _HONG[0]


def bao(chu, nut=''):
    _goi('bao', {'tieu_de': tieu_de(), 'chu': chu, 'nut': [nut or kieu_moi.chu('OK', 'Đã hiểu')], 'mac_dinh': 0, 'esc': 0})
    if _HONG[0]:
        _mb(chu)


def hoi(chu, co='', khong='', mac_dinh='khong', dam=''):
    """True khi bấm Có; False khi bấm Không, Esc, đóng hộp, hay Tk hỏng (không hỏi bằng hộp Windows)."""
    nut = [co or kieu_moi.chu('Yes', 'Có'), khong or kieu_moi.chu('No', 'Không')]
    return _goi('hoi', {'tieu_de': tieu_de(), 'dam': dam, 'chu': chu, 'nut': nut, 'mac_dinh': 0 if mac_dinh == 'co' else 1, 'esc': 1}) == 0


def chon(tieu_de_, ds, dang_dung=''):
    """Chỉ số dòng chọn trong ds, hay None (đóng cửa sổ, hay Tk hỏng: xem vua_hong). Dòng dang_dung mang nhãn "đang dùng"."""
    ds = list(ds)
    kq = _goi('chon', {'tieu_de': tieu_de(), 'chu': tieu_de_, 'ds': ds, 'dang_dung': ds.index(dang_dung) if dang_dung in ds else None,
                       'nhan_dang_dung': kieu_moi.chu('', 'đang dùng'), 'nut': [kieu_moi.chu('OK', 'Chọn')], 'mac_dinh': 0})
    return kq if type(kq) is int and 0 <= kq < len(ds) else None


def noi_may(ma, xong, ten_cong_ty='', loi=None, gmail=None, dam='', ghi_duoi='', nut=''):
    """Cửa sổ nối máy M30. xong(): máy chủ đã duyệt chưa (hỏi ba giây một lần). loi: chữ (hay hàm trả chữ) dưới dòng đậm. gmail: {nhan, nut, gui}
    với gui(chữ gõ) trả lời báo. True khi đã duyệt; False khi bấm nút đóng hay đóng cửa sổ; None khi Tk hỏng."""
    kq = _goi('noi_may', {'tieu_de': tieu_de(), 'dong_dau': ten_cong_ty or '', 'dam': dam, 'chu': loi or '', 'ma': ma,
                          'chep': (kieu_moi.chu('', 'Chép mã máy'), kieu_moi.chu('', 'Đã chép mã máy')), 'gmail': gmail, 'nut': [nut],
                          'mac_dinh': None, 'esc': 0, 'ghi_duoi': ghi_duoi, 'xong': xong, 'nhip': 3000})
    return None if _HONG[0] else kq is True


def cho(chu, xong, dam='', lam=(), nut=(), nhip=200):
    """Cửa sổ chờ: tự đóng khi xong() đúng (trả True). lam: nút (nhãn, hàm) bấm không đóng cửa sổ; nut: nút đóng (trả False). Tk hỏng: None."""
    kq = _goi('cho', {'tieu_de': tieu_de(), 'dam': dam, 'chu': chu, 'lam': list(lam), 'nut': list(nut), 'mac_dinh': None,
                      'esc': 0 if nut else None, 'xong': xong, 'nhip': nhip})
    return None if _HONG[0] else kq is True


def _ve(loai, o):
    """Bộ chuyển duy nhất ra màn hình. Trả chỉ số nút bấm (chon: chỉ số dòng đang chọn), True khi o['xong']() đúng, None khi đóng.
    Ném lỗi khi Tk không mở được."""
    import tkinter as tk
    r = tk.Tk()
    kq = {'v': None}
    try:
        _dung(tk, r, loai, o, kq)
        r.mainloop()
    finally:
        try:
            r.destroy()
        except Exception:
            pass
        # gỡ vòng nhip -> kq -> nhip: Tk phải được giải phóng ngay ở luồng này; nằm trong vòng thì bộ thu gom ở luồng khác giải phóng nó
        # và Tcl dừng cả tiến trình (Tcl_AsyncDelete, 0x80000003)
        kq.pop('nhip', None)
    return kq['v']


def _dung(tk, r, loai, o, kq):
    m, f = MAU, 'Segoe UI'
    r.title(o.get('tieu_de') or tieu_de())
    r.configure(bg=m['nen'], padx=22, pady=18)
    r.resizable(False, False)
    r.attributes('-topmost', True)
    r.minsize(440, 0)

    def nhan(chu, co=10, dam=False, mau='chu', pady=0):
        x = tk.Label(r, text=chu, bg=m['nen'], fg=m[mau], font=(f, co, 'bold' if dam else 'normal'), justify='left', anchor='w', wraplength=460)
        x.pack(fill='x', anchor='w', pady=pady)
        return x

    def nut_ve(cha, chu, lenh, chinh=False):
        return tk.Button(cha, text=chu, command=lenh, font=(f, 10, 'bold' if chinh else 'normal'), relief='flat', bd=0, padx=14, pady=6, cursor='hand2',
                         bg=m['chu'] if chinh else m['the2'], fg=m['nen'] if chinh else m['chu'], activebackground=m['chu2'] if chinh else m['the'],
                         activeforeground=m['nen'] if chinh else m['chu'], highlightthickness=1, highlightbackground=m['tat'], highlightcolor=m['chu'])

    def xong(v):
        kq['v'] = v
        r.quit()

    if o.get('dong_dau'):
        nhan(o['dong_dau'], 9, mau='chu2')
    if o.get('dam'):
        nhan(o['dam'], 13, dam=True, pady=4)
    chu = o.get('chu')
    o_chu = nhan(chu() if callable(chu) else (chu or ''), 10, pady=4)
    ds = None
    if loai == 'chon':
        dd = o.get('dang_dung')
        ds = tk.Listbox(r, height=min(8, max(1, len(o['ds']))), width=64, font=(f, 10), bg=m['the'], fg=m['chu'], selectbackground=m['tat'],
                        selectforeground=m['chu'], highlightthickness=1, highlightbackground=m['tat'], highlightcolor=m['chu'], relief='flat',
                        activestyle='none', exportselection=False)
        for i, d in enumerate(o['ds']):
            ds.insert('end', d + ('   · ' + o.get('nhan_dang_dung', '') if i == dd else ''))
        ds.selection_set(dd if dd is not None else 0)
        ds.pack(fill='x', pady=(6, 4))
        ds.bind('<Double-Button-1>', lambda e: bam(0))
    if o.get('ma'):
        hang = tk.Frame(r, bg=m['nen'])
        hang.pack(fill='x', pady=(8, 4))
        tk.Label(hang, text=o['ma'], bg=m['the'], fg=m['chu'], font=('Consolas', 14, 'bold'), padx=12, pady=4).pack(side='left')
        if o.get('chep'):
            b_chep = nut_ve(hang, o['chep'][0], None)

            def chep():
                r.clipboard_clear()
                r.clipboard_append(o['ma'])
                r.update()
                b_chep.config(text=o['chep'][1])
            b_chep.config(command=chep)
            b_chep.pack(side='left', padx=(8, 0))
    g = o.get('gmail')
    if g:
        nhan(g.get('nhan', ''), 10, mau='chu2', pady=(10, 2))
        hang = tk.Frame(r, bg=m['nen'])
        hang.pack(fill='x')
        e = tk.Entry(hang, font=(f, 10), bg=m['the'], fg=m['chu'], insertbackground=m['chu'], relief='flat', highlightthickness=1,
                     highlightbackground=m['tat'], highlightcolor=m['chu'])
        e.pack(side='left', fill='x', expand=True, ipady=4)
        loi_g = nhan('', 10, mau='chu2')

        def gui(_e=None):
            loi_g.config(text=g['gui'](e.get()))
            return 'break'
        e.bind('<Return>', gui)
        nut_ve(hang, g.get('nut', ''), gui).pack(side='left', padx=(8, 0))
    hang = tk.Frame(r, bg=m['nen'])
    hang.pack(fill='x', pady=(14, 0))

    def bam(i):
        if loai == 'chon':
            s = ds.curselection()
            return xong(s[0] if s else None)
        xong(i)
    md, ds_nut = o.get('mac_dinh'), {}
    for i, ten in reversed(list(enumerate(o.get('nut') or ()))):     # xếp từ phải: nút đầu (Có) đứng trước nút sau (Không)
        b = nut_ve(hang, ten, lambda i=i: bam(i), chinh=(i == md))
        b.pack(side='right', padx=(8, 0))
        ds_nut[i] = b
    for ten, ham in o.get('lam') or ():
        nut_ve(hang, ten, ham).pack(side='right', padx=(8, 0))
    if o.get('ghi_duoi'):
        nhan(o['ghi_duoi'], 9, mau='chu2', pady=(10, 0))
    if md is not None:
        r.bind('<Return>', lambda e: bam(md))
        (ds or ds_nut[md]).focus_set()
    esc = o.get('esc')
    r.bind('<Escape>', lambda e: bam(esc) if esc is not None else xong(None))
    r.protocol('WM_DELETE_WINDOW', lambda: xong(None))

    def nhip():
        if callable(o.get('xong')) and o['xong']():
            return xong(True)
        if callable(chu):
            moi = chu()
            if o_chu.cget('text') != moi:
                o_chu.config(text=moi)
        r.after(o.get('nhip') or 500, kq['nhip'])     # không gọi tên nhip trong chính nó: tự tham chiếu giữ Tk trong vòng
    kq['nhip'] = nhip
    if callable(o.get('xong')) or callable(chu):
        r.after(o.get('nhip') or 500, nhip)
    r.update_idletasks()
    r.geometry('+%d+%d' % (max(0, (r.winfo_screenwidth() - r.winfo_reqwidth()) // 2), max(0, (r.winfo_screenheight() - r.winfo_reqheight()) // 3)))
    r.focus_force()
