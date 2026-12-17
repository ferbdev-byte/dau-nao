# -*- coding: utf-8 -*-
"""B124: nhật ký sử dụng Bàn Việc trên máy chủ, cho người điều hành biết chỗ nào cần sửa trước khi đưa vào vận hành.

Một sổ JSONL duy nhất `Nhat-ky/muc-luc.db-su-dung.jsonl`: tên bắt đầu bằng muc-luc.db nên luật sao lưu đang có (muc-luc.db*) không chép nó đi đâu
và Hỏi hệ thống không đọc được (HT_CAM `Nhat-ky/muc-luc*`), như sổ học tìm: câu người dùng gõ và tên tệp họ mở chỉ nằm trên máy chủ.
Mỗi dòng {luc, ban, k, ...}: k 'tim' (cau, so: số tệp hiện ra, ten: tên các tệp hiện ra), 'mo' (ten: tệp mở từ kết quả tìm), 'man' (man: mã màn mở).
Nguồn duy nhất là tin _hop-thu\\tim của Bàn Việc (GIAO-THUC mục 25) mà máy chủ đã đọc. Lần tìm ở Xin tài liệu và trợ lý lấy từ sổ học (hoc_tim.nk),
lần máy chủ giao tài liệu lấy từ sổ lấy (so_lay): tong_hop gộp ba nguồn, không ghi lại lần nữa.
"""
import json
import os
import re
import time

from . import ghi_an_toan as gat

TEN = 'muc-luc.db-su-dung.jsonl'
GIU = 7 * 86400                    # dòng cũ hơn chừng này thì bỏ khi dọn
TOI_DA_BYTE = 4 * 1024 * 1024      # sổ lớn hơn thì dọn ngay lần ghi kế tiếp
MO_SAU = 1800                      # giây: mở một tệp trong ngần này sau lần tìm đưa ra nó thì tính là lần tìm đó đã được dùng (như hoc_tim.LAY_SAU)
MAN = re.compile(r'^[a-z0-9-]{1,24}$')


def duong(log_dir):
    return os.path.join(log_dir, TEN)


def dong_tu_tin(ban, x, luc):
    """Một tin báo tìm đã lọc (hop_thu.bao_tim) thành các dòng sổ. Tin sai kiểu thì không ra dòng nào."""
    ra = []
    if x.get('cau'):
        ra.append({'luc': int(luc), 'ban': ban, 'k': 'tim', 'cau': x['cau'], 'so': len(x.get('ten') or []), 'ten': list(x.get('ten') or [])})
    if x.get('lay'):
        ra.append({'luc': int(luc), 'ban': ban, 'k': 'mo', 'ten': x['lay']})
    if isinstance(x.get('man'), str) and MAN.match(x['man']):
        ra.append({'luc': int(luc), 'ban': ban, 'k': 'man', 'man': x['man']})
    return ra


def ghi(log_dir, dong, now=None):
    """Nối các dòng vào sổ. Sổ quá lớn thì giữ lại đúng 7 ngày gần nhất (ghi an toàn cả tệp)."""
    if not dong:
        return 0
    now = time.time() if now is None else now
    p = duong(log_dir)
    os.makedirs(log_dir, exist_ok=True)
    try:
        lon = os.path.getsize(p) > TOI_DA_BYTE
    except OSError:
        lon = False
    chu = ''.join(json.dumps(d, ensure_ascii=False) + '\n' for d in dong)
    if lon:
        cu = ''.join(json.dumps(d, ensure_ascii=False) + '\n' for d in doc(log_dir, now - GIU, now + 600))
        gat.ghi_de(p, cu + chu, ma_hoa='utf-8')
    else:
        gat.noi_dong(p, chu.rstrip('\n'), ma_hoa='utf-8')
    return len(dong)


def doc(log_dir, tu, den):
    """Các dòng có lúc trong [tu, den], cũ trước. Dòng hỏng thì bỏ."""
    ra = []
    for s in gat.doc_dong(duong(log_dir), toi_da_byte=TOI_DA_BYTE * 2):
        try:
            d = json.loads(s)
        except ValueError:
            continue
        if isinstance(d, dict) and isinstance(d.get('luc'), (int, float)) and tu <= d['luc'] <= den and isinstance(d.get('ban'), str):
            ra.append(d)
    return ra


def tong_hop(dong, nk, giao, che=lambda t: t, ten_man=None):
    """Thẻ "Sử dụng Bàn Việc hôm nay", hàm thuần.
    dong: các dòng sổ này trong ngày. nk: các lần tìm khác trong ngày từ sổ học [{luc, ban, kenh, cau, so, lay}] (kenh 'ban' Xin tài liệu, 'hoi' trợ lý).
    giao: lượt máy chủ giao tài liệu trong ngày từ sổ lấy [{luc, ban, ten}]. che: che tên giống bí mật. ten_man: {mã màn: tên đọc được}.
    Trả {'ban': [{ban, tim, khong_ra, ra_khong_mo, mo, giao, man: [[tên màn, lần]], mo_nhieu: [[tên tệp, lần]], cuoi}],
          'khong_ra': [{ban, cau, luc, noi}], 'ra_khong_mo': [{ban, cau, so, luc, noi}]} (mới nhất trước, mỗi danh sách 30 dòng)."""
    ten_man = ten_man or {}
    bang, kr, rkm = {}, [], []

    def b(ten):
        return bang.setdefault(ten, {'ban': ten, 'tim': 0, 'khong_ra': 0, 'ra_khong_mo': 0, 'mo': 0, 'giao': 0, '_man': {}, '_tep': {}, 'cuoi': 0})

    mo = [d for d in dong if d.get('k') == 'mo' and isinstance(d.get('ten'), str)]
    for d in sorted(dong, key=lambda d: d['luc']):
        x = b(d['ban'])
        x['cuoi'] = max(x['cuoi'], int(d['luc']))
        if d.get('k') == 'tim' and isinstance(d.get('cau'), str):
            x['tim'] += 1
            ten = d.get('ten') if isinstance(d.get('ten'), list) else []
            if not d.get('so'):
                x['khong_ra'] += 1
                kr.append({'ban': d['ban'], 'cau': d['cau'], 'luc': int(d['luc']), 'noi': 'Ô Tìm'})
            elif not any(m['ban'] == d['ban'] and m['ten'] in ten and 0 <= m['luc'] - d['luc'] <= MO_SAU for m in mo):
                x['ra_khong_mo'] += 1
                rkm.append({'ban': d['ban'], 'cau': d['cau'], 'so': int(d['so']), 'luc': int(d['luc']), 'noi': 'Ô Tìm'})
        elif d.get('k') == 'mo' and isinstance(d.get('ten'), str):
            x['mo'] += 1
            t = che(d['ten'])
            x['_tep'][t] = x['_tep'].get(t, 0) + 1
        elif d.get('k') == 'man' and isinstance(d.get('man'), str):
            t = ten_man.get(d['man'], d['man'])
            x['_man'][t] = x['_man'].get(t, 0) + 1
    noi = {'ban': 'Xin tài liệu', 'hoi': 'Hỏi trợ lý'}
    for r in nk:
        if not isinstance(r.get('ban'), str) or not r['ban']:
            continue
        x = b(r['ban'])
        x['cuoi'] = max(x['cuoi'], int(r['luc']))
        x['tim'] += 1
        if not r.get('so'):
            x['khong_ra'] += 1
            kr.append({'ban': r['ban'], 'cau': r['cau'], 'luc': int(r['luc']), 'noi': noi.get(r.get('kenh'), 'Tìm')})
        elif r.get('lay') is None:
            x['ra_khong_mo'] += 1
            rkm.append({'ban': r['ban'], 'cau': r['cau'], 'so': int(r['so']), 'luc': int(r['luc']), 'noi': noi.get(r.get('kenh'), 'Tìm')})
    for g in giao:
        if not isinstance(g.get('ban'), str) or not g['ban']:
            continue
        x = b(g['ban'])
        x['cuoi'] = max(x['cuoi'], int(g['luc']))
        x['giao'] += 1
        t = che(g.get('ten') or '')
        x['_tep'][t] = x['_tep'].get(t, 0) + 1
    ra = []
    for x in sorted(bang.values(), key=lambda x: -x['cuoi']):
        x['man'] = sorted(([k, n] for k, n in x.pop('_man').items()), key=lambda kn: (-kn[1], kn[0]))[:8]
        x['mo_nhieu'] = sorted(([k, n] for k, n in x.pop('_tep').items() if k), key=lambda kn: (-kn[1], kn[0]))[:5]
        ra.append(x)
    return {'ban': ra, 'khong_ra': sorted(kr, key=lambda d: -d['luc'])[:30], 'ra_khong_mo': sorted(rkm, key=lambda d: -d['luc'])[:30]}
