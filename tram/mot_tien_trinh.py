# -*- coding: utf-8 -*-
"""Khoá "chỉ một tiến trình" theo người dùng Windows, dùng chung cho tệp cài và Bàn Việc (B28, specs/029 research R1, R2).

Khoá là một byte của tệp %LOCALAPPDATA%\\BanViec\\mot-tien-trinh.khoa, giữ tới khi tiến trình thoát: hệ điều hành tự nhả khi tiến trình chết,
nên không có khoá mồ côi. Số tiến trình đang giữ ghi ở tệp .pid bên cạnh (byte bị khoá không đọc được trên Windows), để bên đến sau đưa
cửa sổ của bên giữ lên. Không mở được tệp khoá thì trả KHONG_GIU: chạy như trước khi có khoá, không bao giờ chặn người dùng vì khoá.
"""
import os
import sys
import threading

import ghi_an_toan as gat
import kieu_moi

CHO_GIAY = 120          # bên đến sau chờ bên giữ nhả khoá hay mở cửa sổ tối đa chừng này
_GIU = {}               # tệp khoá -> tệp đang mở của chính tiến trình này


class _KhongGiu:
    def __bool__(self):
        return True

    def close(self):
        pass


KHONG_GIU = _KhongGiu()


def tep_khoa():
    import syncthing_kem
    return os.path.join(syncthing_kem.GOC_CAI, 'mot-tien-trinh.khoa')


def tep_khoa_cai():
    """Khoá riêng của tệp cài: hai tệp cài không chạy cùng lúc, kể cả khi Bàn Việc bản cũ hơn đang giữ khoá chung (đường thay bản)."""
    return os.path.join(os.path.dirname(tep_khoa()), 'cai.khoa')


def lay(tep=None):
    """Giữ khoá: trả tệp đang mở (giữ tới tha() hay tới khi tiến trình thoát), None khi tiến trình khác đang giữ, KHONG_GIU khi không mở được tệp."""
    tep = tep or tep_khoa()
    if tep in _GIU:
        return _GIU[tep]
    try:
        os.makedirs(os.path.dirname(tep), exist_ok=True)
        f = open(tep, 'a+b')
    except OSError:
        return KHONG_GIU
    try:
        if os.name == 'nt':
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)       # khoá được cả khi tệp rỗng (Windows cho khoá quá cuối tệp)
        else:
            import fcntl
            fcntl.lockf(f, fcntl.LOCK_EX | fcntl.LOCK_NB, 1, 0)
    except OSError:
        f.close()
        return None
    _GIU[tep] = f
    try:
        gat.ghi_de(tep + '.pid', str(os.getpid()), ma_hoa='ascii')     # bên đến sau đọc .pid: thấy bản cũ hay bản mới nguyên vẹn
    except OSError:
        pass
    return f


def tha(k):
    """Nhả khoá trước khi giao chỗ cho tiến trình khác (tệp cài mở Bàn Việc). Không giữ gì thì thôi."""
    for tep, f in list(_GIU.items()):
        if f is k:
            del _GIU[tep]
    try:
        k.close()
    except (OSError, AttributeError):
        pass


def ai_giu(tep=None):
    """Số tiến trình đang giữ khoá (theo tệp .pid), hay None."""
    try:
        with open((tep or tep_khoa()) + '.pid', encoding='ascii') as g:
            s = g.read(20).strip()
        return int(s) if s.isdigit() else None
    except OSError:
        return None


def cua_so_cua(pid):
    """Cửa sổ đang hiện của tiến trình pid (cửa sổ chờ, hộp báo, cửa sổ chờ duyệt), hay None. Chỉ Windows."""
    if os.name != 'nt' or not pid:
        return None
    try:
        import ctypes
        from ctypes import wintypes as w
        u32 = ctypes.WinDLL('user32')
        ra = []

        def xem(h, _l):
            p = w.DWORD()
            u32.GetWindowThreadProcessId(h, ctypes.byref(p))
            if p.value == pid and u32.IsWindowVisible(h) and u32.GetWindowTextLengthW(h) > 0:
                ra.append(h)
                return False
            return True
        u32.EnumWindows(ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)(xem), 0)
        return ra[0] if ra else None
    except Exception:
        return None


def cho(may, nen=False, het=CHO_GIAY):
    """Tiến trình khác đang giữ khoá. Trả ('ban', (cổng, bản)) khi Bàn Việc đã trả lời ở cổng, ('cua-so', None) khi đã đưa cửa sổ của bên giữ
    lên, ('khoa', k) khi bên kia nhả khoá trong lúc chờ (giao chỗ: tệp cài mở Bàn Việc, Bàn Việc tự cập nhật), ('het', None) khi hết giờ.
    nen (tự chạy lúc bật máy): không đưa cửa sổ nào lên."""
    toi = may.dong_ho() + het
    while True:
        ban = may.ban_viec_tra_loi()
        if ban:
            return 'ban', ban
        if not nen and may.dua_len_ben_kia():
            return 'cua-so', None
        if may.dong_ho() >= toi:
            return 'het', None
        may.ngu(1)
        k = may.lay_khoa()
        if k:
            return 'khoa', k


class CuaSoCho:
    """Cửa sổ nhỏ "đang làm gì" (B28 FR-005): tkinter ở luồng riêng, luồng chính vẫn làm việc dài. dong() chờ cửa sổ đóng hẳn rồi mới trả,
    để luồng chính mở cửa sổ kế (hai trình thông dịch Tcl không cùng sống). Không mở được cửa sổ (không màn hình) thì bỏ qua im lặng."""

    def __init__(self, chu):
        self.chu, self._dong, self._xong = chu, False, threading.Event()
        threading.Thread(target=self._chay, daemon=True).start()

    def doi(self, chu):
        self.chu = chu

    def dong(self):
        self._dong = True
        self._xong.wait(3)

    def _chay(self):
        if kieu_moi.BAT:     # B24 M27: cửa sổ chờ tự vẽ (tram/hop.py), tự đóng khi dong() được gọi
            try:
                import hop
                hop.cho(lambda: self.chu, lambda: self._dong)
            finally:
                self._xong.set()
            return
        try:
            import tkinter
            r = tkinter.Tk()
        except Exception:
            self._xong.set()
            return
        try:
            r.title('Bàn Việc')
            r.geometry('440x110')
            r.resizable(False, False)
            r.attributes('-topmost', True)
            nhan = tkinter.Label(r, text=self.chu, justify='left', anchor='w', wraplength=400, font=('Segoe UI', 11))
            nhan.pack(fill='both', expand=True, padx=18, pady=14)

            def nhip():
                if self._dong:
                    r.destroy()
                    return
                if nhan.cget('text') != self.chu:
                    nhan.config(text=self.chu)
                r.after(200, nhip)
            r.after(200, nhip)
            r.mainloop()
        except Exception:
            pass
        finally:
            self._xong.set()


class _ChoIm:
    """Bản không đóng gói (chạy mã nguồn, bài kiểm): không hiện cửa sổ chờ."""

    def doi(self, chu):
        pass

    def dong(self):
        pass


def cua_so_cho(chu):
    return CuaSoCho(chu) if getattr(sys, 'frozen', False) else _ChoIm()
