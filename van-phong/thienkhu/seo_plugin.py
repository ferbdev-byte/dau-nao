# -*- coding: utf-8 -*-
"""B144: bộ chuyển chạy script luật của plugin claude-seo (cài trong ~/.claude/plugins/cache/agricidaniel-claude-seo) cho việc kiểm nhỏ hằng ngày.
Chỉ chạy script đọc website công khai (seo_ngay.VIEC_NHO), qua runtime.py của plugin, có giới hạn thời gian; kết quả ghi vào một tệp JSON.
Không gọi Claude, không cần khoá. Plugin chưa cài thì trả mã lỗi, không cài gì."""
import glob
import os
import re
import subprocess
import sys

GOC = os.path.join(os.path.expanduser('~'), '.claude', 'plugins', 'cache', 'agricidaniel-claude-seo', 'claude-seo')
HET_GIO = 300               # mỗi lần chạy; vòng ngày chạy tối đa 5 lần (page_checks)


def _ban(p):
    return tuple(int(x) for x in re.findall(r'\d+', os.path.basename(p))[:3])


def runtime(goc=GOC):
    """runtime.py của bản plugin mới nhất, '' khi chưa cài."""
    ds = [d for d in glob.glob(os.path.join(goc, '*')) if os.path.isfile(os.path.join(d, 'scripts', 'runtime.py'))]
    return os.path.join(max(ds, key=_ban), 'scripts', 'runtime.py') if ds else ''


def _python():
    # máy chủ chạy bằng pythonw: script con cần python.exe cạnh nó để có stdout
    p = os.path.join(os.path.dirname(sys.executable), 'python.exe')
    return p if os.path.isfile(p) else sys.executable


def chay(ten, tham_so, ra_tep, goc=GOC):
    """Chạy scripts/<ten>.py qua runtime.py, stdout vào ra_tep. Trả mã thoát (-1 hết giờ, -2 chưa cài plugin, -3 không chạy được)."""
    rt = runtime(goc)
    if not rt:
        return -2
    os.makedirs(os.path.dirname(ra_tep), exist_ok=True)
    si = None
    if os.name == 'nt':
        si = subprocess.STARTUPINFO()
        si.dwFlags, si.wShowWindow = subprocess.STARTF_USESHOWWINDOW, 0
    # máy chủ mở từ một phiên Claude mang CLAUDE_PLUGIN_DATA của plugin khác: runtime sẽ tìm sai chỗ cài
    env = {k: v for k, v in os.environ.items() if k != 'CLAUDE_PLUGIN_DATA'}
    try:
        with open(ra_tep, 'wb') as f:
            return subprocess.run([_python(), rt, 'run', ten + '.py'] + list(tham_so), cwd=os.path.dirname(ra_tep), stdout=f,
                                  stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, timeout=HET_GIO, startupinfo=si, env=env).returncode
    except subprocess.TimeoutExpired:
        return -1
    except OSError:
        return -3
