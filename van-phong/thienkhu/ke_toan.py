# -*- coding: utf-8 -*-
"""Bộ chuyển: nối trung tâm với hệ thống kế toán của công ty (Bảo Long Hub, kho mã tracking).

Trung tâm chỉ hỏi hai điều: hệ thống đó có sống không, và có bao nhiêu việc kế toán đang chờ.
Chỉ đọc. Không lấy số tiền, tên người hay nội dung hồ sơ; những thứ đó ở lại bên hệ thống kế toán.
Ngoại lệ duy nhất (B97, chủ đồng ý 13/12/2026): bai_blog ghi bài blog của website qua cổng ghi riêng, không đụng sổ sách.
Hợp đồng giữa hai bên nằm trong docs/KET-NOI-KE-TOAN.md.
"""
import json
import re
import time
import urllib.error
import urllib.request

TAC_NHAN = {'User-Agent': 'TrungTam/2', 'Accept': 'application/json, text/html;q=0.5'}


def dia_chi(url):
    """Chỉ nhận địa chỉ https; http chỉ cho máy này (để thử). Địa chỉ không hợp lệ thì coi như chưa cấu hình."""
    u = str(url or '').strip().rstrip('/')
    return u if re.fullmatch(r'https://[A-Za-z0-9.\-]+(:\d+)?(/[^\s?#]*)?', u) or re.fullmatch(r'http://(127\.0\.0\.1|localhost)(:\d+)?(/[^\s?#]*)?', u) else ''


def song(url, het_gio=30):
    """Hỏi thăm một địa chỉ. Trả về {'ok', 'ms', 'code'}; code là None khi không nối được."""
    t0 = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=TAC_NHAN), timeout=het_gio) as r:
            r.read(2000)
            code = r.status
    except urllib.error.HTTPError as e:
        code = e.code
    except Exception:
        code = None
    return {'ok': code is not None and 200 <= code < 400, 'ms': int((time.time() - t0) * 1000), 'code': code}


def viec(api, khoa, het_gio=30):
    """Số việc kế toán đang chờ, theo nhóm. Trả về {'ok', 'code', 'groups': [{'id', 'title', 'total'}], 'total'}.

    Chỉ giữ mã nhóm, tên nhóm và số đếm. Mọi trường khác trong câu trả lời bị bỏ đi.
    """
    hong = {'ok': False, 'code': None, 'groups': [], 'total': 0}
    try:
        req = urllib.request.Request(api + '/api/v1/hub/accounting', headers=dict(TAC_NHAN, Authorization='Bearer ' + khoa))
        with urllib.request.urlopen(req, timeout=het_gio) as r:
            code, data = r.status, r.read(200000)
    except urllib.error.HTTPError as e:
        return dict(hong, code=e.code)
    except Exception:
        return hong
    try:
        j = json.loads(data.decode('utf-8'))
    except ValueError:
        return dict(hong, code=code)
    nhom = []
    for g in (j.get('groups') if isinstance(j, dict) else None) or []:
        if not isinstance(g, dict) or not re.fullmatch(r'[A-Za-z0-9_\-]{1,40}', str(g.get('id', ''))):
            continue
        try:
            n = int(g.get('total', 0))
        except (TypeError, ValueError):
            continue
        if 0 < n < 100000:
            nhom.append({'id': str(g['id']), 'title': ' '.join(str(g.get('title') or g['id']).split())[:80], 'total': n})
    nhom = nhom[:20]
    return {'ok': True, 'code': code, 'groups': nhom, 'total': sum(g['total'] for g in nhom)}


CONG_BAI = re.compile(r'/posts(?:/[0-9a-f\-]{36}(?:/status)?)?')
CONG_KHACH = re.compile(r'/leads\?since=\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,3})?Z')     # B100: chỉ GET, yêu cầu form Nhận báo giá mới


def bai_blog(api, khoa, phuong, duong, than=None, het_gio=75):
    """B97 (chủ 13/12/2026 "tự làm hết đi"): lời gọi ghi DUY NHẤT sang hệ thống kế toán, và chỉ vào cổng bài blog /api/v1/hub/website
    (khoá ghi riêng, docs/HUB_WEBSITE_GATE.md trong kho mã tracking). Không đường nào khác, không chạm sổ sách. Trả (mã HTTP, JSON hay None);
    mã None khi không nối được. Khoá chỉ đi trong header, không vào địa chỉ, câu trả lời hay nhật ký."""
    if not ((phuong in ('GET', 'POST', 'PATCH') and CONG_BAI.fullmatch(duong or '')) or (phuong == 'GET' and CONG_KHACH.fullmatch(duong or ''))):
        raise ValueError('đường gọi không được phép')
    du = None if than is None else json.dumps(than, ensure_ascii=False).encode('utf-8')
    h = dict(TAC_NHAN, Authorization='Bearer ' + khoa, **({'Content-Type': 'application/json'} if du else {}))
    try:
        with urllib.request.urlopen(urllib.request.Request(api + '/api/v1/hub/website' + duong, data=du, headers=h, method=phuong), timeout=het_gio) as r:
            code, data = r.status, r.read(400000)
    except urllib.error.HTTPError as e:
        code, data = e.code, e.read(20000)
    except Exception:
        return None, None
    try:
        j = json.loads(data.decode('utf-8'))
    except ValueError:
        j = None
    return code, j if isinstance(j, dict) else None


def kiem(web, api, khoa, truoc=None, now=None):
    """Một lượt kiểm tra. truoc là kết quả lượt trước, để giữ mốc hệ thống ngừng từ lúc nào và số lượt hỏng liên tiếp."""
    now = time.time() if now is None else now
    k = {'configured': bool(web or api), 'url': web, 'key': bool(khoa), 'web': None, 'api': None, 'tasks': None, 'checked': now, 'down_since': None, 'fails': 0}
    if not k['configured']:
        return k
    if web:
        k['web'] = song(web + '/login')
    if api:
        k['api'] = song(api + '/health', 75)   # máy chủ ngủ khi vắng người, đánh thức mất gần một phút
        if khoa and k['api']['ok']:
            k['tasks'] = viec(api, khoa)
    if any(x and not x['ok'] for x in (k['web'], k['api'])):
        k['fails'] = ((truoc or {}).get('fails') or 0) + 1
        k['down_since'] = (truoc or {}).get('down_since') or now
    return k
