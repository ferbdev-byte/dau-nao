# -*- coding: utf-8 -*-
"""Đọc chữ trong ảnh chụp và bản scan cho sổ tài liệu. Việc nặng nằm ở tiến trình thợ (ocr_tho.py); ở đây chỉ gọi, canh giờ và nhớ kết quả.

Máy không có PaddleOCR thì co() trả False và sổ chạy như cũ. Thợ treo hoặc chết thì bị dừng, lần gọi sau mở thợ mới.
Chữ đã đọc được nhớ theo SHA-256 nội dung tệp, số trang và bộ đọc (trong bộ nhớ, và trên đĩa khi máy chủ đặt NHO): cùng một bản scan nằm ở kho,
ở bản chép của sổ phiên bản, hay được hỏi lại nhiều lần thì chỉ OCR một lần."""
import collections
import hashlib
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
TRANG_PDF = 10         # số trang đầu đọc với PDF scan: hợp đồng, biên bản scan thường dài hơn 3 trang
GIO_TRANG = 20         # giây thêm cho mỗi trang quá 3 trang (đo trên máy host 23/11/2026: EasyOCR CPU chừng 15 giây một trang A4 dày chữ)
NHO = None             # thư mục nhớ chữ OCR trên đĩa (máy chủ đặt, nằm trong Luu-tru\_Drive-ban nên sổ mục lục không quét); None: chỉ nhớ trong bộ nhớ
NHO_RAM = 200          # số kết quả nhớ trong bộ nhớ
_nho = collections.OrderedDict()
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
    """Chữ đọc được trong một ảnh hoặc trong trang số trang đầu của PDF scan; rỗng nếu không đọc được."""
    return doc_kem(duong, trang)[0]


def doc_kem(duong, trang=3):
    """(chữ, số trang đầu thật sự đã đọc). Đọc nhiều trang mà quá giờ thì đọc lại 3 trang đầu, để một PDF dài hay một trang khó không làm mất cả
    phần đầu; khi đó số trang đã đọc là 3, để sổ báo đúng là chỉ đọc một phần. Không đọc được: ('', 0)."""
    if not co():
        return '', 0
    try:
        if os.path.getsize(duong) > TOI_DA_ANH:
            return '', 0
    except OSError:
        return '', 0
    try:
        k = _khoa_nho(duong, trang)
    except OSError:
        return '', 0
    x = _nho_doc(k)
    if x is not None:
        return x
    chu, da = _doc(duong, trang), trang
    if chu is None and trang > 3:
        chu, da = _doc(duong, 3), 3
    if chu is None:                         # thợ không chạy được: không nhớ, lần sau đọc lại
        return '', 0
    _nho_ghi(k, (chu, da))                  # thợ có trả lời (kể cả rỗng): nhớ
    return chu, da


def _khoa_nho(duong, trang):
    h = hashlib.sha256()
    with open(duong, 'rb') as f:
        for k in iter(lambda: f.read(1 << 20), b''):
            h.update(k)
    may = hashlib.sha256((('easy' if tieng_viet() else 'paddle') + '|' + os.path.normcase(THO)).encode('utf-8')).hexdigest()[:8]
    return '%s-%d-%s' % (h.hexdigest(), trang, may)


def _nho_doc(k):
    """(chữ, số trang đã đọc) đã nhớ, hay None."""
    if k in _nho:
        _nho.move_to_end(k)
        return _nho[k]
    if NHO:
        try:
            with open(os.path.join(NHO, k[:2], k + '.json'), encoding='utf-8') as f:
                j = json.load(f)
            x = (str(j['chu']), int(j['da']))
        except (OSError, ValueError, KeyError, TypeError):
            return None
        _nho_ghi(k, x, dia=False)
        return x
    return None


def _nho_ghi(k, x, dia=True):
    _nho[k] = x
    _nho.move_to_end(k)
    while len(_nho) > NHO_RAM:
        _nho.popitem(last=False)
    if dia and NHO:
        try:
            p = os.path.join(NHO, k[:2], k + '.json')
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p + '.tam', 'w', encoding='utf-8') as f:
                json.dump({'chu': x[0], 'da': x[1]}, f, ensure_ascii=False)
            os.replace(p + '.tam', p)
        except OSError:
            pass


def _doc(duong, trang):
    """Một lần nhờ thợ đọc; None khi thợ quá giờ hay chết (thợ đã bị dừng, lần gọi sau mở thợ mới)."""
    with _khoa:
        try:
            if _tt['p'] is None or _tt['p'].poll() is not None:
                _mo()
            _tt['p'].stdin.write((json.dumps({'p': duong, 'trang': trang}) + '\n').encode('utf-8'))
            _tt['p'].stdin.flush()
            dong = _tt['q'].get(timeout=(GIO_DOC if _tt['nong'] else GIO_NAP) + GIO_TRANG * max(0, trang - 3))
            if dong is None:
                dung()
                return None
            _tt['nong'] = True
            _tt['luc'] = time.time()
            return str(json.loads(dong.decode('utf-8', 'replace')).get('chu') or '')
        except Exception:
            dung()
            return None
