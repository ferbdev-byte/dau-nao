# -*- coding: utf-8 -*-
"""Ứng dụng Windows của trung tâm (tên file là mã cũ, giữ nguyên): mở trang của máy chủ trong một cửa sổ riêng, không cần trình duyệt.

Bấm đúp app\\ThienKhu.pyw. Ứng dụng tự gọi lính canh và máy chủ nếu chưa chạy.
Chưa dựng file exe. Khi cần: pip install pywebview pyinstaller, rồi python app\\build_app.py
"""
import ctypes, glob, json, os, re, shutil, socket, subprocess, sys, time, urllib.request, webbrowser

PORT = int(os.environ.get('DAUNAO_PORT', '8765'))
URL = 'http://127.0.0.1:%d/' % PORT
TITLE = 'Công Ty Bảo Long Scrap'  # tên mặc định; máy chủ báo tên thật qua /api/ping
NOWIN = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
DETACH = NOWIN | getattr(subprocess, 'DETACHED_PROCESS', 0) | getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0)


def alive():
    global TITLE
    try:
        with urllib.request.urlopen(URL + 'api/ping', timeout=4) as r:
            d = json.loads(r.read().decode('utf-8'))
        if d.get('app') != 'thien-khu':  # mã nhận diện máy chủ, không phải tên hiển thị
            return False
        TITLE = str(d.get('org') or TITLE)[:80]
        return True
    except Exception:
        return False


def server_dir():
    """Thư mục van-phong chứa server.py: cạnh file này, cạnh file exe, hoặc chỗ mặc định trong kho."""
    here = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, 'frozen', False) else __file__))
    for d in (os.path.join(here, 'van-phong'), os.path.join(os.path.dirname(here), 'van-phong'),
              os.path.join(os.environ.get('DAUNAO_KHO', r'C:\Kho'), '_DAU-NAO', 'van-phong')):
        if os.path.exists(os.path.join(d, 'server.py')):
            return d
    return None


def pythonw():
    p = shutil.which('pythonw')
    if p:
        return p
    g = sorted(glob.glob(os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Programs', 'Python', 'Python3*', 'pythonw.exe')))
    return g[-1] if g else None


def port_free(port):
    s = socket.socket()
    try:
        s.bind(('127.0.0.1', port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def start_backend():
    d, py = server_dir(), pythonw()
    if not d or not py:
        return False
    if port_free(8764) and os.path.exists(os.path.join(d, 'canh-gac.pyw')):  # lính canh chưa trực
        subprocess.Popen([py, os.path.join(d, 'canh-gac.pyw')], cwd=d, close_fds=True, creationflags=DETACH)
    subprocess.Popen([py, os.path.join(d, 'server.py')], cwd=d, close_fds=True, creationflags=DETACH)  # tự thoát nếu đã có bản khác
    return True


def message(text):
    try:
        ctypes.windll.user32.MessageBoxW(0, text, TITLE, 0x30)
    except Exception:
        pass


def edge_app():
    for base in (os.environ.get('ProgramFiles(x86)', ''), os.environ.get('ProgramFiles', '')):
        e = os.path.join(base, 'Microsoft', 'Edge', 'Application', 'msedge.exe')
        if os.path.exists(e):
            subprocess.Popen([e, '--app=' + URL, '--window-size=1400,920'], close_fds=True)
            return True
    return False


LINK_NGOAI = re.compile(r'https://[^\s"<>]{1,2000}|http://127\.0\.0\.1:53682/auth\?state=[A-Za-z0-9_-]+')    # trang ngoài, và trang đồng ý của rclone trên máy này


class CauNoi:
    """B100: cầu nối cho trang trong cửa sổ pywebview (window.pywebview.api). Nút mở trang ngoài (Google, Render, Facebook...) mở bằng trình duyệt
    hệ thống thay vì làm nút chết. Chỉ nhận địa chỉ https (và trang đồng ý rclone ở 127.0.0.1:53682); không chạy lệnh, không mở tệp."""
    def mo(self, url):
        u = str(url or '')
        if not LINK_NGOAI.fullmatch(u):
            return False
        webbrowser.open(u)
        return True


def main():
    lock = socket.socket()
    try:
        lock.bind(('127.0.0.1', 8763))  # chỉ một cửa sổ
        lock.listen(1)
    except OSError:
        return
    if not alive():
        if not start_backend():
            message('Không tìm thấy máy chủ (van-phong\\server.py) hoặc Python trên máy này.')
            return
        for _ in range(40):
            if alive():
                break
            time.sleep(1)
        else:
            message('Máy chủ không lên sau 40 giây. Xem van-phong\\server.log và docs\\SO-TAY-SU-CO.md.')
            return
    try:
        import webview
        webview.create_window(TITLE, URL, width=1400, height=920, min_size=(900, 600), background_color='#0b1322', js_api=CauNoi())
        webview.start()
    except Exception:
        if not edge_app():
            message('Không mở được cửa sổ ứng dụng. Mở ' + URL + ' bằng trình duyệt.')


if __name__ == '__main__':
    main()
