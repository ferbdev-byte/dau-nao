# -*- coding: utf-8 -*-
"""Cửa MCP của máy chủ cho MausBot (và trợ lý khác chạy ngay trên máy host): xem tình hình, giao việc lớn qua quản lý, xem kế hoạch.

Chạy theo stdio. Thêm vào MausBot ở Plugins → MCP servers → Add server: lệnh là python.exe, đối số là đường dẫn file này.
Chỉ gọi máy chủ ở 127.0.0.1 (cổng DAUNAO_PORT, mặc định 8765), không mở cổng nào.
Khi người điều hành đã đặt mật khẩu cho trang điều hành, lệnh giao việc lớn gửi kèm khoá máy: máy chủ tự sinh khoá đó vào
%APPDATA%\\TrungTam\\may.khoa lúc đặt mật khẩu, cửa đọc file mỗi lần gửi và không bao giờ in khoá ra. Khoá chỉ mở được lệnh plan.

Khuôn khổ: việc lớn đi qua đầu não lập kế hoạch rồi quản lý duyệt theo C:\\Kho\\DIEU-LE.md, như việc người điều hành giao.
Cửa này không giao thẳng cho bàn nào, không duyệt máy mới, không cấp mật khẩu Bàn Việc, không đọc nội dung giấy tờ,
không đọc kinh nghiệm riêng của các bàn.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

PORT = int(os.environ.get('DAUNAO_PORT') or 8765)
_APPDATA = os.environ.get('APPDATA', os.path.expanduser('~'))
CONF_DIR = os.path.join(_APPDATA, 'TrungTam')          # cùng chỗ máy chủ giữ cấu hình (thienkhu/may_chu/nen.py)
if not os.path.isdir(CONF_DIR) and os.path.isdir(os.path.join(_APPDATA, 'ThienKhu')):
    CONF_DIR = os.path.join(_APPDATA, 'ThienKhu')
GOC = 'http://127.0.0.1:%d' % PORT
PHIEN_BAN = ('2025-06-18', '2025-03-26', '2024-11-05')
_MO = urllib.request.build_opener(urllib.request.ProxyHandler({}))     # 127.0.0.1 không đi qua proxy nào
KH = {'cho-duyet': 'chờ quản lý duyệt', 'dang-chay': 'đang chạy', 'xong': 'xong', 'bo': 'đã bỏ', 'loi': 'lỗi'}
BUOC = {'cho': 'chưa giao', 'da-giao': 'đã giao', 'dang-lam': 'đang làm', 'xong': 'xong', 'tra-lai': 'bị trả lại'}
VIEC = {'cho': 'chờ nhận', 'dang-lam': 'đang làm', 'xong': 'xong'}
CONG_CU = [
    {'name': 'tinh_hinh',
     'description': 'Tình hình công ty trên máy chủ Bảo Long Scrap: các bàn và trợ lý đang chạy, việc đang chờ, đang làm, vừa xong, '
                    'kế hoạch, những điều cần để ý, và quản lý hôm nay đã quyết gì. Chỉ đọc.',
     'inputSchema': {'type': 'object', 'properties': {}, 'additionalProperties': False},
     'annotations': {'title': 'Xem tình hình', 'readOnlyHint': True, 'openWorldHint': False}},
    {'name': 'giao_viec_lon',
     'description': 'Giao một việc lớn cho đầu não của máy chủ. Đầu não chia thành các bước cho từng bàn, quản lý duyệt theo điều lệ công ty, '
                    'rồi máy chủ tự giao từng bước. Việc ngoài khuôn khổ (chuyển tiền, ký kết, gửi ra ngoài, xoá dữ liệu...) sẽ bị quản lý bỏ. '
                    'Trả về mã kế hoạch để xem lại bằng xem_ke_hoach; kế hoạch bị bỏ thì xem_ke_hoach cho biết lý do của quản lý, '
                    'sửa mục tiêu cho hợp điều lệ rồi giao lại.',
     'inputSchema': {'type': 'object', 'properties': {'muc_tieu': {
         'type': 'string', 'minLength': 15, 'maxLength': 1500,
         'description': 'Mục tiêu viết rõ bằng tiếng Việt: cần làm gì, cho ai, hạn khi nào.'}},
         'required': ['muc_tieu'], 'additionalProperties': False},
     'annotations': {'title': 'Giao việc lớn', 'readOnlyHint': False, 'destructiveHint': False, 'openWorldHint': False}},
    {'name': 'xem_ke_hoach',
     'description': 'Xem một kế hoạch theo mã (các bước, ai làm, đã tới đâu, kết quả báo về, quản lý quyết gì và vì sao). '
                    'Không ghi mã thì liệt kê các kế hoạch gần nhất. Chỉ đọc.',
     'inputSchema': {'type': 'object', 'properties': {'ma': {'type': 'string', 'description': 'Mã kế hoạch, ví dụ kh-20261117-090000'}},
                     'additionalProperties': False},
     'annotations': {'title': 'Xem kế hoạch', 'readOnlyHint': True, 'openWorldHint': False}},
]


def khoa_may():
    """Khoá máy của trang điều hành, hoặc chuỗi rỗng khi trang chưa có mật khẩu."""
    try:
        with open(os.path.join(CONF_DIR, 'may.khoa'), encoding='utf-8-sig') as f:
            k = json.load(f).get('khoa')
    except (OSError, ValueError, AttributeError):
        return ''
    return k if isinstance(k, str) else ''


def goi(duong, body=None):
    """Gọi máy chủ ở 127.0.0.1 như trang điều hành gọi."""
    h = {'Accept': 'application/json'}
    data = None
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode('utf-8')
        h.update({'Content-Type': 'application/json', 'X-DauNao': '1', 'Origin': GOC})
        k = khoa_may()
        if k:
            h['X-Khoa-May'] = k
    with _MO.open(urllib.request.Request(GOC + duong, data=data, headers=h, method='POST' if data is not None else 'GET'), timeout=30) as r:
        return json.loads(r.read().decode('utf-8'))


def gon(s, n):
    s = ' '.join(str(s or '').split())
    return s if len(s) <= n else s[:n - 1].rstrip() + '…'


def luc(t):
    return time.strftime('%d/%m %H:%M', time.localtime(t)) if isinstance(t, (int, float)) and t > 0 else '?'


def tinh_hinh(_a):
    s = goi('/api/state')
    q = s.get('quan_ly') or {}
    L = ['Máy chủ %s, lúc %s.' % (s.get('org') or s.get('name') or '', luc(s.get('now')))]
    hn = q.get('hom_nay') or [0, 0]
    L.append('Quản lý: %s%s. Hôm nay tự quyết %s việc, %s %s việc.' % (
        'đang trực' if q.get('bat') else 'đang tắt', ', tự quyết hết không chờ người duyệt' if q.get('tu_quyet') else '',
        hn[0], 'để nguyên' if q.get('tu_quyet') else 'chuyển lên người điều hành', hn[1]))
    L += ['', 'Các bàn:']
    doi = (s.get('doi_may') or {}).get('nguoi')
    for u in s.get('staff') or []:
        chay = [a.get('name', '') for a in u.get('agents') or [] if a.get('active')]
        noi = any(d.get('connected') for d in u.get('devices') or [])
        may = 'đội chạy ngay trên máy chủ' if doi and u.get('name') == doi else 'máy đang nối' if noi else 'máy chưa nối'   # đội máy chủ không có máy riêng để nối
        L.append('- %s: %s%s' % (u.get('name'), may, ', trợ lý đang chạy: ' + ', '.join(chay) if chay else ', không có trợ lý nào chạy'))
    viec = s.get('tasks') or []
    dem = {k: sum(1 for t in viec if t.get('state') == k) for k in VIEC}
    L += ['', 'Việc: %d chờ nhận, %d đang làm, %d vừa xong.' % (dem['cho'], dem['dang-lam'], dem['xong'])]
    for t in viec[:12]:
        L.append('- [%s] %s, %s%s' % (t.get('staff'), gon(t.get('title'), 90), VIEC.get(t.get('state'), t.get('state')),
                                     (': ' + gon(t.get('ket_qua'), 160)) if t.get('ket_qua') else ''))
    kh = s.get('ke_hoach') or []
    if kh:
        L += ['', 'Kế hoạch gần nhất:']
        for k in kh[:6]:
            b = k.get('buoc') or []
            q = k.get('quan_ly') or {}
            L.append('- %s “%s”: %s, %d/%d bước xong%s' % (k.get('id'), gon(k.get('muc_tieu'), 90), KH.get(k.get('tt'), k.get('tt')),
                                                         sum(1 for x in b if x.get('tt') == 'xong'), len(b),
                                                         ('. Lý do quản lý bỏ: ' + gon(q.get('ly_do'), 200)) if k.get('tt') == 'bo' and q.get('ly_do') else ''))
    w = s.get('watch') or []
    L += ['', 'Cần để ý:' if w else 'Cần để ý: không có gì.']
    L += ['- %s' % gon(x.get('text'), 200) for x in w[:12]]
    return '\n'.join(L), False


def giao_viec_lon(a):
    muc = ' '.join(str(a.get('muc_tieu') or '').split())[:1500]
    r = goi('/api/act', {'do': 'plan', 'muc_tieu': muc, 'nguon': 'mausbot'})
    if r.get('error'):
        return r['error'], True
    return '%s Mã kế hoạch: %s.' % (r.get('msg') or 'Đã giao.', r.get('id')), False


def xem_ke_hoach(a):
    ma = str(a.get('ma') or '').strip()
    ds = goi('/api/state').get('ke_hoach') or []
    if not ma:
        if not ds:
            return 'Chưa có kế hoạch nào.', False
        return '\n'.join('- %s “%s”: %s' % (k.get('id'), gon(k.get('muc_tieu'), 100), KH.get(k.get('tt'), k.get('tt'))) for k in ds[:10]), False
    k = next((x for x in ds if x.get('id') == ma), None)
    if not k:
        return 'Không có kế hoạch %s (máy chủ chỉ giữ các kế hoạch gần nhất).' % ma, True
    L = ['Kế hoạch %s “%s”: %s.' % (k.get('id'), gon(k.get('muc_tieu'), 300), KH.get(k.get('tt'), k.get('tt')))]
    for b in k.get('buoc') or []:
        L.append('- Bước %s, %s: %s. %s%s' % (b.get('so'), b.get('nguoi'), gon(b.get('viec'), 160), BUOC.get(b.get('tt'), b.get('tt')),
                                             ('. Kết quả: ' + gon(b.get('ket_qua'), 400)) if b.get('ket_qua') else ''))
    if k.get('ghi_chu'):
        L.append('Ghi chú của đầu não: ' + gon(k.get('ghi_chu'), 300))
    q = k.get('quan_ly') or {}
    if q.get('nghia'):
        L.append('Quản lý quyết gần nhất (%s): %s. Lý do: %s' % (luc(q.get('luc')), q['nghia'], gon(q.get('ly_do'), 300) or 'không ghi'))
    return '\n'.join(L), False


LAM = {'tinh_hinh': tinh_hinh, 'giao_viec_lon': giao_viec_lon, 'xem_ke_hoach': xem_ke_hoach}


def dung_cong_cu(ten, a):
    if ten not in LAM:
        return {'content': [{'type': 'text', 'text': 'Không có công cụ %s.' % ten}], 'isError': True}
    try:
        chu, loi = LAM[ten](a if isinstance(a, dict) else {})
    except urllib.error.HTTPError as e:
        chu, loi = ('Trang điều hành đã có mật khẩu mà cửa này chưa có khoá máy hợp lệ. Người điều hành đăng nhập trang điều hành '
                    'trên máy host một lần để máy chủ sinh lại khoá máy, rồi giao lại.' if e.code == 401 else
                    'Máy chủ từ chối yêu cầu (mã %d).' % e.code), True
    except (urllib.error.URLError, OSError, ValueError):
        chu, loi = 'Máy chủ không trả lời ở %s. Máy chủ Bảo Long Scrap có đang chạy trên máy host không?' % GOC, True
    return {'content': [{'type': 'text', 'text': chu}], 'isError': loi}


def tra(ma, ket_qua=None, loi=None):
    m = {'jsonrpc': '2.0', 'id': ma}
    if loi is None:
        m['result'] = ket_qua
    else:
        m['error'] = loi
    sys.stdout.buffer.write(json.dumps(m, ensure_ascii=False).encode('utf-8') + b'\n')
    sys.stdout.buffer.flush()


def mot_tin(m):
    if not isinstance(m, dict) or m.get('jsonrpc') != '2.0':
        return tra(m.get('id') if isinstance(m, dict) else None, loi={'code': -32600, 'message': 'Invalid Request'})
    if 'id' not in m:
        return None                                        # thông báo (notifications/initialized...): không trả lời
    viec, p = m.get('method'), m.get('params') or {}
    if viec == 'initialize':
        v = p.get('protocolVersion')
        return tra(m['id'], {'protocolVersion': v if v in PHIEN_BAN else PHIEN_BAN[0], 'capabilities': {'tools': {'listChanged': False}},
                             'serverInfo': {'name': 'bao-long-may-chu', 'title': 'Máy chủ Bảo Long Scrap', 'version': '1'},
                             'instructions': 'Dùng tinh_hinh để xem công ty, giao_viec_lon để giao việc qua quản lý (quản lý duyệt theo điều lệ), '
                                             'xem_ke_hoach để theo dõi và xem vì sao quản lý bỏ một kế hoạch. Không giao được việc ngoài khuôn khổ.'})
    if viec == 'ping':
        return tra(m['id'], {})
    if viec == 'tools/list':
        return tra(m['id'], {'tools': CONG_CU})
    if viec == 'tools/call':
        return tra(m['id'], dung_cong_cu(p.get('name'), p.get('arguments') or {}))
    return tra(m['id'], loi={'code': -32601, 'message': 'Method not found'})


def chay():
    while True:
        dong = sys.stdin.buffer.readline()
        if not dong:
            return
        dong = dong.strip()
        if not dong:
            continue
        try:
            m = json.loads(dong.decode('utf-8'))
        except ValueError:
            tra(None, loi={'code': -32700, 'message': 'Parse error'})
            continue
        mot_tin(m)


if __name__ == '__main__':
    chay()
