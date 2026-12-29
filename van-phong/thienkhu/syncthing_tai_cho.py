# -*- coding: utf-8 -*-
"""B236: hỏi Syncthing trên chính máy chủ còn sống không và còn nối được máy nào không. Bộ chuyển duy nhất được gọi Syncthing.

Chỉ GET, chỉ 127.0.0.1: không đổi cấu hình, không bảo Syncthing làm gì (B43 bỏ mọi lệnh ghi; B49 chỉ đặt .stignore bằng tệp).
Khoá API đọc từ config.xml lúc gọi, chỉ nằm trong biến cục bộ: không vào trạng thái, nhật ký hay trang.
Quy tắc 15 phút nằm ở mien.syncthing_do_moi; ở đây chỉ trả số đo."""
import json
import os
import re
import ssl
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

CAU_HINH = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Syncthing', 'config.xml')
MAC_DINH = 'http://127.0.0.1:8384'


def dia_chi(tep=None):
    """(gốc http(s)://127.0.0.1:cổng, khoá API) đọc từ config.xml của Syncthing; không đọc được thì cổng mặc định, khoá rỗng
    (hỏi sống chết vẫn được, kết nối thì không rõ)."""
    try:
        gui = ET.parse(tep or CAU_HINH).getroot().find('gui')
        cong = int((gui.findtext('address') or '').strip().rsplit(':', 1)[-1])
        return ('https' if gui.get('tls') == 'true' else 'http') + '://127.0.0.1:%d' % cong, (gui.findtext('apikey') or '').strip()
    except (OSError, ET.ParseError, AttributeError, ValueError):
        return MAC_DINH, ''


def _get(goc, duong, khoa, het_gio):
    q = urllib.request.Request(goc + duong, headers={'X-API-Key': khoa} if khoa else {})
    ctx = ssl._create_unverified_context() if goc.startswith('https') else None     # chứng chỉ tự ký của Syncthing, chỉ ở 127.0.0.1
    with urllib.request.urlopen(q, timeout=het_gio, context=ctx) as r:
        return json.loads(r.read().decode('utf-8'))


def ma_may(goc=None, khoa=None, het_gio=8):
    """B264: mã Syncthing của chính máy chủ (GET /rest/system/status ở 127.0.0.1), để tệp cài mang theo. Không hỏi được thì ''."""
    if goc is None:
        goc, khoa = dia_chi()
    if urllib.parse.urlsplit(goc).hostname != '127.0.0.1':
        raise ValueError('chỉ hỏi Syncthing tại chỗ')
    try:
        ma = str(_get(goc, '/rest/system/status', khoa, het_gio).get('myID') or '')
    except (OSError, ValueError, AttributeError):
        return ''
    return ma if re.fullmatch(r'[A-Z2-7]{7}(?:-[A-Z2-7]{7}){7}', ma) else ''


def do(goc=None, khoa=None, het_gio=4):
    """None khi Syncthing không trả lời; {'co_may': số máy đã ghép (trừ chính máy chủ), 'noi': số máy đang nối} khi còn sống,
    hai số là None khi không hỏi được kết nối (thiếu hay sai khoá)."""
    if goc is None:
        goc, khoa = dia_chi()
    if urllib.parse.urlsplit(goc).hostname != '127.0.0.1':
        raise ValueError('chỉ hỏi Syncthing tại chỗ')
    try:
        _get(goc, '/rest/noauth/health', '', het_gio)
    except (OSError, ValueError):
        return None
    try:
        toi = _get(goc, '/rest/system/status', khoa, het_gio).get('myID')
        ds = {k: v for k, v in (_get(goc, '/rest/system/connections', khoa, het_gio).get('connections') or {}).items() if k != toi}
        return {'co_may': len(ds), 'noi': sum(1 for v in ds.values() if isinstance(v, dict) and v.get('connected'))}
    except (OSError, ValueError, AttributeError):
        return {'co_may': None, 'noi': None}
