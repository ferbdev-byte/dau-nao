# -*- coding: utf-8 -*-
"""B85: số đo của chính máy host cho màn Sức khoẻ: CPU, GPU, nhiệt độ (bộ đếm hiệu năng PDH của Windows), RAM, thời gian máy chạy, ổ đĩa,
màn hình xanh và máy chủ sập (sổ sự kiện Windows), Internet, CI GitHub, đăng nhập Claude (claude auth status, không tốn lượt).

Chỉ đọc, không cần quyền quản trị, không cài thêm gì: ctypes và các lệnh có sẵn (wevtutil, gh, claude). Không phải Windows, hay bộ đếm
không có, thì số đó là None và trang ghi "không đọc được". Quy tắc đọc kết quả nằm trong mien (gpu_pt, su_kien_xml, ci_tom).
"""
import ctypes
import json
import os
import shutil
import socket
import subprocess
import sys
import time

from . import mien

WIN = sys.platform == 'win32'
NOWIN = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
DEM = {'cpu': r'\Processor Information(_Total)\% Processor Utility',      # như Task Manager
       'gpu': r'\GPU Engine(*engtype_3D)\Utilization Percentage',
       'nhiet': r'\Thermal Zone Information(*)\Temperature'}               # độ Kelvin; vùng nhiệt ACPI, đọc không cần quyền quản trị
PDH_FMT_DOUBLE, PDH_FMT_NOCAP100, PDH_MORE_DATA = 0x200, 0x8000, 0x800007D2


class _Gt(ctypes.Structure):
    _fields_ = [('tt', ctypes.c_ulong), ('so', ctypes.c_double)]


class _Muc(ctypes.Structure):
    _fields_ = [('ten', ctypes.c_wchar_p), ('gt', _Gt)]


class Pdh:
    """Một truy vấn PDH giữ suốt đời máy chủ: mỗi lần doc() là số trung bình từ lần đọc trước tới giờ."""

    def __init__(self):
        self.q, self.c = None, {}
        if not WIN:
            return
        try:
            self.pdh = ctypes.windll.pdh
            q = ctypes.c_void_p()
            if self.pdh.PdhOpenQueryW(None, None, ctypes.byref(q)):
                return
            for k, p in DEM.items():
                h = ctypes.c_void_p()
                if self.pdh.PdhAddEnglishCounterW(q, p, None, ctypes.byref(h)) == 0:
                    self.c[k] = h
            self.q = q
            self.pdh.PdhCollectQueryData(q)
        except (OSError, AttributeError):
            self.q = None

    def _mang(self, h):
        n, so = ctypes.c_ulong(0), ctypes.c_ulong(0)
        f = self.pdh.PdhGetFormattedCounterArrayW
        if f(h, PDH_FMT_DOUBLE | PDH_FMT_NOCAP100, ctypes.byref(n), ctypes.byref(so), None) & 0xFFFFFFFF != PDH_MORE_DATA:
            return []
        buf = ctypes.create_string_buffer(n.value)
        if f(h, PDH_FMT_DOUBLE | PDH_FMT_NOCAP100, ctypes.byref(n), ctypes.byref(so), buf):
            return []
        ds = ctypes.cast(buf, ctypes.POINTER(_Muc))
        return [(ds[i].ten or '', ds[i].gt.so) for i in range(so.value) if ds[i].gt.tt in (0, 1)]

    def doc(self):
        """{'cpu': %, 'gpu': %, 'nhiet': độ C}; số nào không đọc được thì None."""
        ra = dict.fromkeys(DEM)
        if not self.q or self.pdh.PdhCollectQueryData(self.q):
            return ra
        for k, h in self.c.items():
            ds = self._mang(h)
            if not ds:
                continue
            if k == 'cpu':
                ra[k] = round(min(100.0, ds[0][1]), 1)
            elif k == 'gpu':
                ra[k] = mien.gpu_pt(ds)
            elif max(v for _, v in ds) > 200:          # Kelvin hợp lý; 0 là vùng nhiệt giả
                ra[k] = round(max(v for _, v in ds) - 273.15, 1)
        return ra


class _Ram(ctypes.Structure):
    _fields_ = [('dai', ctypes.c_ulong), ('tai', ctypes.c_ulong), ('tong', ctypes.c_ulonglong), ('trong', ctypes.c_ulonglong),
                ('a', ctypes.c_ulonglong), ('b', ctypes.c_ulonglong), ('c', ctypes.c_ulonglong), ('d', ctypes.c_ulonglong), ('e', ctypes.c_ulonglong)]


def ram():
    """(byte đang dùng, byte tổng) hay None."""
    if not WIN:
        return None
    try:
        m = _Ram()
        m.dai = ctypes.sizeof(_Ram)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
            return None
        return m.tong - m.trong, m.tong
    except (OSError, AttributeError):
        return None


def chay_giay():
    """Giây từ lần khởi động máy cuối, hay None."""
    if not WIN:
        return None
    try:
        f = ctypes.windll.kernel32.GetTickCount64
        f.restype = ctypes.c_ulonglong
        return f() / 1000.0
    except (OSError, AttributeError):
        return None


def o_dia(duong):
    """{'o': tên ổ, 'trong', 'tong'} hay None."""
    try:
        d = shutil.disk_usage(duong)
        return {'o': os.path.splitdrive(os.path.abspath(duong))[0] or duong, 'trong': d.free, 'tong': d.total}
    except OSError:
        return None


def _lenh(args, het_gio=30, cwd=None):
    """Chạy một lệnh có sẵn, trả chữ in ra; lệnh không có, quá giờ hay mã lỗi khác 0 thì None."""
    try:
        r = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, timeout=het_gio, cwd=cwd,
                           creationflags=NOWIN, env=dict(os.environ, GH_PROMPT_DISABLED='1', NO_COLOR='1'))
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.decode('utf-8', 'replace') if r.returncode == 0 else None


TUAN_MS = 7 * 86400 * 1000


def su_kien():
    """Màn hình xanh (System, sự kiện 1001 BugCheck) và máy chủ sập (Application Error của pythonw.exe) trong 7 ngày: hai danh sách mốc giây,
    hay None khi không đọc được sổ sự kiện."""
    if not WIN:
        return None
    gan = 'TimeCreated[timediff(@SystemTime) <= %d]' % TUAN_MS
    xanh = _lenh(['wevtutil', 'qe', 'System', "/q:*[System[(Provider[@Name='Microsoft-Windows-WER-SystemErrorReporting'] or Provider[@Name='BugCheck'])"
                  " and (EventID=1001) and %s]]" % gan, '/f:xml', '/c:200'])
    sap = _lenh(['wevtutil', 'qe', 'Application', "/q:*[System[Provider[@Name='Application Error'] and (EventID=1000) and %s]]" % gan, '/f:xml', '/c:500'])
    if xanh is None or sap is None:
        return None
    return mien.su_kien_xml(xanh), mien.su_kien_xml(sap, 'pythonw.exe')


def internet(dich=('github.com', 443), het_gio=3):
    """Mở được một kết nối TCP ra ngoài không (không gửi gì)."""
    try:
        socket.create_connection(dich, het_gio).close()
        return True
    except OSError:
        return False


def ci(repo):
    """Lượt CI GitHub gần nhất của kho mã, qua gh đã đăng nhập sẵn trên máy (chỉ đọc). Không có gh hay không đọc được thì None."""
    gh = shutil.which('gh')
    if not gh:
        return None
    out = _lenh([gh, 'run', 'list', '-L', '5', '--json', 'databaseId,status,conclusion,createdAt,headBranch'], cwd=repo)
    try:
        runs = json.loads(out) if out else None
    except ValueError:
        runs = None
    if not isinstance(runs, list):
        return None
    xong = [r for r in runs if isinstance(r, dict) and r.get('status') == 'completed']
    jobs = []
    if xong and xong[0].get('conclusion') != 'success':
        try:
            jobs = json.loads(_lenh([gh, 'run', 'view', str(int(xong[0].get('databaseId'))), '--json', 'jobs'], cwd=repo) or '{}').get('jobs') or []
        except (ValueError, TypeError, AttributeError):
            jobs = []
    return mien.ci_tom(runs, jobs)


def dang_nhap_claude(claude):
    """claude auth status --json (không gọi model, không tốn lượt): chỉ giữ đã đăng nhập chưa, cách đăng nhập, lúc hết hạn, loại gói.
    Bỏ email, tổ chức và mọi thứ khác. Không chạy được thì None."""
    if not os.path.exists(claude):
        return None
    try:
        j = json.loads(_lenh([claude, 'auth', 'status', '--json'], het_gio=30) or '')
    except ValueError:
        return None
    if not isinstance(j, dict):
        return None
    return {'co': bool(j.get('loggedIn')), 'cach': str(j.get('authMethod') or '')[:30], 'het_han': str(j.get('loginExpiresAt') or '')[:40],
            'goi': str(j.get('subscriptionType') or '')[:20]}


if __name__ == '__main__':      # thử tay trên máy host: python -m thienkhu.may_tinh
    p = Pdh()
    time.sleep(2)
    print(p.doc(), ram(), chay_giay(), o_dia('C:\\'), internet())
    print(su_kien(), ci(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
    print(dang_nhap_claude(os.path.join(os.path.expanduser('~'), '.local', 'bin', 'claude.exe')))
