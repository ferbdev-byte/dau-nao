# -*- coding: utf-8 -*-
"""Linh canh cua Thien Khu: giu cho server.py song 24/24.

Moi 30 giay goi /api/ping. Hai lan lien tiep khong tra loi thi khoi dong lai server.py.
Neu cong van bi mot ban server.py treo giu thi dung ban do roi khoi dong ban moi.
Chi chay mot ban (khoa bang cong 127.0.0.1:8764). Ghi nhip vao canh-gac.beat, nhat ky vao canh-gac.log.
"""
import json, os, socket, subprocess, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get('DAUNAO_PORT', '8765'))
SERVER = os.path.join(HERE, 'server.py')
BEAT = os.path.join(HERE, 'canh-gac.beat')
LOG = os.path.join(HERE, 'canh-gac.log')
NOWIN = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


def log(msg):
    try:
        if os.path.exists(LOG) and os.path.getsize(LOG) > 200000:
            os.replace(LOG, LOG + '.1')
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(time.strftime('%Y-%m-%d %H:%M:%S ') + msg + '\n')
    except OSError:
        pass


def alive():
    try:
        with urllib.request.urlopen('http://127.0.0.1:%d/api/ping' % PORT, timeout=6) as r:
            return r.status == 200 and json.loads(r.read().decode('utf-8')).get('app') == 'thien-khu'
    except Exception:
        return False


def port_busy():
    s = socket.socket()
    s.settimeout(2)
    try:
        return s.connect_ex(('127.0.0.1', PORT)) == 0
    finally:
        s.close()


def stuck_pid():
    """PID cua ban server.py dang giu cong ma khong tra loi; None neu khong chac."""
    try:
        out = subprocess.run(['netstat', '-ano', '-p', 'TCP'], stdout=subprocess.PIPE, timeout=15,
                             creationflags=NOWIN).stdout.decode('ascii', 'replace')
        pid = None
        for line in out.splitlines():
            p = line.split()
            if len(p) >= 5 and p[1] == '127.0.0.1:%d' % PORT and p[3] == 'LISTENING':
                pid = int(p[4])
        if not pid:
            return None
        cmd = subprocess.run(['powershell', '-NoProfile', '-Command',
                              "(Get-CimInstance Win32_Process -Filter 'ProcessId=%d').CommandLine" % pid],
                             stdout=subprocess.PIPE, timeout=30, creationflags=NOWIN).stdout.decode('utf-8', 'replace')
        return pid if 'server.py' in cmd else None
    except Exception:
        return None


def start():
    exe = sys.executable
    w = os.path.join(os.path.dirname(exe), 'pythonw.exe')
    subprocess.Popen([w if os.path.exists(w) else exe, SERVER], cwd=HERE, close_fds=True,
                     creationflags=NOWIN | getattr(subprocess, 'DETACHED_PROCESS', 0)
                     | getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0))


if __name__ == '__main__':
    lock = socket.socket()
    try:
        lock.bind(('127.0.0.1', 8764))
        lock.listen(1)
    except OSError:
        sys.exit(0)  # da co linh canh khac
    log('Linh canh bat dau truc')
    fails = 0
    while True:
        try:
            with open(BEAT, 'w') as f:
                f.write(str(int(time.time())))
        except OSError:
            pass
        if alive():
            fails = 0
        else:
            fails += 1
            if fails >= 2:
                if port_busy():
                    pid = stuck_pid() if fails >= 4 else None
                    if pid:
                        log('May chu treo (PID %d), dung va khoi dong lai' % pid)
                        subprocess.run(['taskkill', '/PID', str(pid), '/F'], stdout=subprocess.DEVNULL,
                                       stderr=subprocess.DEVNULL, creationflags=NOWIN)
                        time.sleep(2)
                        start()
                        fails = 0
                else:
                    log('May chu khong chay, khoi dong lai')
                    start()
                    fails = 0
                    time.sleep(15)
        time.sleep(30)
