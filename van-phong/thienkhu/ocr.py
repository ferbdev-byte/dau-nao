# -*- coding: utf-8 -*-
"""Đọc chữ trong ảnh chụp và bản scan cho sổ tài liệu. Việc nặng nằm ở tiến trình thợ (ocr_tho.py); ở đây chỉ gọi và canh giờ.

Máy không có PaddleOCR thì co() trả False và sổ chạy như cũ. Thợ treo hoặc chết thì bị dừng, lần gọi sau mở thợ mới."""
import importlib.util
import json
import os
import queue
import subprocess
import sys
import threading
import time

DUOI_ANH = ('.jpg', '.jpeg', '.png', '.bmp', '.tif', '.tiff', '.webp')
TOI_DA_ANH = 25 * 1024 * 1024
GIO_NAP = 300          # giây cho lần đọc đầu (nạp mô hình, lần đầu tiên còn phải tải mô hình về)
GIO_DOC = 120          # giây cho mỗi file sau đó
GIO_RANH = 300         # thợ không có việc chừng này giây thì tự nghỉ, trả lại bộ nhớ (mô hình chiếm gần 500 MB)
THO = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ocr_tho.py')
# Môi trường Python riêng cho EasyOCR tiếng Việt (app\ocr-vi, ngoài git). Có nó thì dùng nó; không thì dùng PaddleOCR cài trong Python chính.
PY_VIET = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'app', 'ocr-vi', 'Scripts', 'python.exe')


def tieng_viet():
    """Máy này có bộ đọc đúng dấu tiếng Việt không."""
    return os.path.isfile(PY_VIET)
_khoa = threading.Lock()
_tt = {'p': None, 'q': None, 'nong': False, 'co': None, 'luc': 0.0, 'canh': False}


def co():
    """Máy này có PaddleOCR không. Chỉ dò xem gói có đó không, không nạp nó vào máy chủ."""
    if tieng_viet():
        return True
    if _tt['co'] is None:
        try:
            _tt['co'] = bool(importlib.util.find_spec('paddleocr') and importlib.util.find_spec('paddle'))
        except Exception:
            _tt['co'] = False
    return _tt['co']


def _mo():
    exe = sys.executable
    if os.path.basename(exe).lower() == 'pythonw.exe':
        exe = os.path.join(os.path.dirname(exe), 'python.exe')
    may = 'paddle'
    if tieng_viet():
        exe, may = PY_VIET, 'easy'
    p = subprocess.Popen([exe, '-X', 'utf8', THO, may], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                         creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    q = queue.Queue()

    def doc_dong():
        for dong in p.stdout:
            q.put(dong)
        q.put(None)
    threading.Thread(target=doc_dong, daemon=True).start()
    _tt.update(p=p, q=q, nong=False, luc=time.time())
    if not _tt['canh']:
        _tt['canh'] = True
        threading.Thread(target=_canh_ranh, daemon=True).start()


def _canh_ranh():
    while True:
        time.sleep(30)
        with _khoa:
            if _tt['p'] is not None and time.time() - _tt['luc'] > GIO_RANH:
                dung()


def dung():
    p = _tt['p']
    _tt.update(p=None, q=None, nong=False)
    if p:
        for dong_lai in (p.kill, p.stdin.close, p.stdout.close):
            try:
                dong_lai()
            except OSError:
                pass


def doc(duong, trang=3):
    """Chữ đọc được trong một ảnh hoặc PDF scan; rỗng nếu không đọc được."""
    if not co():
        return ''
    try:
        if os.path.getsize(duong) > TOI_DA_ANH:
            return ''
    except OSError:
        return ''
    with _khoa:
        try:
            if _tt['p'] is None or _tt['p'].poll() is not None:
                _mo()
            _tt['p'].stdin.write((json.dumps({'p': duong, 'trang': trang}) + '\n').encode('utf-8'))
            _tt['p'].stdin.flush()
            dong = _tt['q'].get(timeout=GIO_DOC if _tt['nong'] else GIO_NAP)
            if dong is None:
                dung()
                return ''
            _tt['nong'] = True
            _tt['luc'] = time.time()
            return str(json.loads(dong.decode('utf-8', 'replace')).get('chu') or '')
        except Exception:
            dung()
            return ''
