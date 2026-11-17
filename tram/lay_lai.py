# -*- coding: utf-8 -*-
"""File đã xoá của bàn này mà máy chủ còn giữ bản cũ: xem và xin lấy lại.

Một file trong thư mục làm việc bị xoá thì Syncthing đưa lần xoá về máy chủ; máy chủ cất bản cuối của file và ghi một phiếu báo vào
_hop-thu\\da-xoa. Bàn Việc bày các file đó trong mục File đã xoá. Bấm Lấy lại: Bàn Việc ghi một phiếu xin vào _hop-thu\\lay-lai, máy chủ chép
bản cũ về đúng chỗ cũ (chỗ đó đã có file thì thêm "(lấy lại)" vào tên, không đè) và trả lời trong _hop-thu\\lay-lai-tra. File về máy này qua Syncthing.
Bàn Việc không sửa file máy chủ đặt xuống; nó chỉ dọn phiếu cũ: phiếu báo sau ba mươi ngày, phiếu xin và câu trả lời sau hai ngày.
Đường dẫn trong phiếu báo là dữ liệu: chỉ dùng để xem file đã có lại chưa, sau khi đã kiểm nó nằm trong thư mục làm việc.
Hợp đồng nằm trong docs/GIAO-THUC.md, mục 16; hai bên không dùng chung mã.
"""
import datetime
import json
import os
import re
import secrets
import time

HOP_THU, DA_XOA, XIN, TRA = '_hop-thu', 'da-xoa', 'lay-lai', 'lay-lai-tra'
GIU_BAO, GIU_PHIEU = 30 * 86400, 2 * 86400
NHIEU, CUA_SO = 20, 600      # từ chừng này file mất trong mười phút là một loạt: bày nút Lấy lại cả loạt
HIEN, VUA = 60, 600          # số file bày ra (còn lại thì đếm); câu trả lời mới hơn chừng này giây thì kể là vừa lấy lại
_MA = re.compile(r'\d{8}-\d{6}-[0-9a-f]{4}$')
_DON = [0.0]
_NHO = {}


def _luc(ma):
    try:
        return time.mktime(datetime.datetime.strptime(ma[:15], '%Y%m%d-%H%M%S').timetuple())
    except ValueError:
        return None


def _doc(p, toi_da):
    try:
        if os.path.islink(p) or not 0 < os.path.getsize(p) <= toi_da:
            return None
        with open(p, encoding='utf-8-sig') as f:
            j = json.load(f)
    except (OSError, ValueError):
        return None
    return j if isinstance(j, dict) else None


def _duong(v):
    """Đường dẫn trong thư mục làm việc như máy chủ ghi trong phiếu (gạch xuôi), đã kiểm: không tuyệt đối, không '..', không ổ đĩa. Sai thì None."""
    if not isinstance(v, str) or not v or len(v) > 400 or '\x00' in v or ':' in v:
        return None
    phan = re.split(r'[\\/]', v)
    if any(x in ('', '.', '..') for x in phan):
        return None
    return os.path.join(*phan)


def _cac(thu_muc, con, toi_da):
    """Các phiếu trong một ngăn của hộp thư: {mã: nội dung}."""
    d = os.path.join(thu_muc, HOP_THU, con)
    try:
        ten = [f for f in os.listdir(d) if f.endswith('.json') and _MA.match(f[:-5])]
    except OSError:
        return {}
    ra = {}
    for f in ten:
        j = _doc(os.path.join(d, f), toi_da)
        if j is not None:
            ra[f[:-5]] = j
    return ra


def _tinh(thu_muc, now):
    """Như _tinh_moi, nhớ trong nửa phút. Trang hỏi mỗi giây, mà sau một lần xoá hàng loạt mỗi lần tính phải xem cả nghìn file đã có lại chưa:
    chỉ tính lại khi một ngăn của hộp thư đổi (thư mục đổi giờ sửa khi có file thêm, bớt) hay đã quá nửa phút."""
    khoa = [thu_muc, int(now // 30)]
    for con in (DA_XOA, XIN, TRA):
        try:
            khoa.append(os.stat(os.path.join(thu_muc, HOP_THU, con)).st_mtime_ns)
        except OSError:
            khoa.append(None)
    if _NHO.get('khoa') != khoa:
        _NHO.update(khoa=khoa, ra=_tinh_moi(thu_muc, now))
    return _NHO['ra']


def _tinh_moi(thu_muc, now):
    """Mọi file còn lấy lại được (mới xoá nhất trước), các loạt xoá hàng loạt, và các câu trả lời mới của máy chủ."""
    bao, xin, tra = _cac(thu_muc, DA_XOA, 400000), _cac(thu_muc, XIN, 64000), _cac(thu_muc, TRA, 400000)
    da, loi, dang, dang_ca, vua = set(), {}, set(), set(), []
    for ma in sorted(tra):
        j = tra[ma]
        for x in j.get('ds') if isinstance(j.get('ds'), list) else []:
            if isinstance(x, dict):
                da.add((str(x.get('bao')), str(x.get('duong'))))
                f = _duong(x.get('file'))
                if f and isinstance(j.get('luc'), int) and abs(now - j['luc']) < VUA:     # giờ máy chủ: lệch giờ với máy này một chút vẫn tính
                    vua.append({'ma': ma, 'ten': os.path.basename(f), 'cho': os.path.dirname(f).replace('\\', '/'), 'luc': j['luc']})
        for x in j.get('loi_ds') if isinstance(j.get('loi_ds'), list) else []:
            if isinstance(x, dict):
                loi[(str(x.get('bao')), str(x.get('duong')))] = ' '.join(str(x.get('loi') or '').split())[:200]
    for ma, j in xin.items():
        if ma in tra:
            continue
        for x in j.get('ds') if isinstance(j.get('ds'), list) else []:
            if isinstance(x, dict) and x.get('duong') is None:
                dang_ca.add(str(x.get('bao')))
            elif isinstance(x, dict):
                dang.add((str(x.get('bao')), str(x.get('duong'))))
    muc, luc_bao = [], {}
    for ma in sorted(bao, reverse=True):
        j = bao[ma]
        luc = j.get('luc') if isinstance(j.get('luc'), int) else int(_luc(ma) or 0)
        if j.get('ma') != ma or now - luc > GIU_BAO or not isinstance(j.get('ds'), list):
            continue
        luc_bao[ma] = luc
        for x in j['ds'][:2000]:
            d = _duong(x.get('duong')) if isinstance(x, dict) else None
            if not d:
                continue
            k = (ma, x['duong'])
            if k in da or os.path.exists(os.path.join(thu_muc, d)):     # đã lấy lại, hay file đã có lại ở chỗ cũ
                continue
            tt = 'dang' if ma in dang_ca or k in dang else 'loi' if k in loi else ''
            muc.append({'bao': ma, 'duong': x['duong'], 'ten': os.path.basename(d), 'cho': os.path.dirname(d).replace('\\', '/'), 'luc': luc,
                        'kb': x['kb'] if isinstance(x.get('kb'), int) and not isinstance(x.get('kb'), bool) else 0, 'tt': tt, 'loi': loi.get(k, '') if tt == 'loi' else ''})
    nhom, dem = [], {}
    for m in muc:
        dem[m['bao']] = dem.get(m['bao'], 0) + 1
    for ma in sorted(dem, key=lambda b: luc_bao[b]):        # phiếu báo cách nhau dưới mười phút là cùng một loạt
        if nhom and luc_bao[ma] - nhom[-1]['den'] <= CUA_SO:
            nhom[-1]['bao'].append(ma)
            nhom[-1]['den'] = luc_bao[ma]
            nhom[-1]['so'] += dem[ma]
        else:
            nhom.append({'bao': [ma], 'tu': luc_bao[ma], 'den': luc_bao[ma], 'so': dem[ma]})
    for g in nhom:
        g['dang'] = all(m['tt'] == 'dang' for m in muc if m['bao'] in g['bao'])
    return muc, [g for g in nhom if g['so'] >= NHIEU], vua


def xem(thu_muc, now=None):
    """Mục File đã xoá của trang: {ds: file bày ra, so: tổng số file, hom_nay: số file xoá hôm nay, loat: các loạt xoá hàng loạt, vua: vừa lấy lại}.
    File đã có lại ở chỗ cũ và file đã lấy lại thì không bày. tt: 'dang' là đang chờ máy chủ chép, 'loi' là máy chủ không lấy được (kèm loi)."""
    now = time.time() if now is None else now
    if now - _DON[0] > 3600:
        _DON[0] = now
        don(thu_muc, now)
    muc, loat, vua = _tinh(thu_muc, now)
    nua_dem = time.mktime(datetime.date.fromtimestamp(now).timetuple())
    return {'ds': muc[:HIEN], 'so': len(muc), 'hom_nay': sum(1 for m in muc if m['luc'] >= nua_dem), 'loat': loat[-3:],
            'vua': sorted(vua, key=lambda v: -v['luc'])[:10]}


def xin(thu_muc, bao=None, duong=None, loat=None, tat_ca=False, now=None):
    """Ghi một phiếu xin lấy lại: một file (bao và duong như trong phiếu báo), cả một loạt (loat: mã một phiếu báo trong loạt), hoặc tất cả.
    Trả về (mã phiếu, số file xin). Ném ValueError kèm câu nói cho người dùng khi không có gì để xin."""
    now = time.time() if now is None else now
    muc, nhom, _vua = _tinh(thu_muc, now)
    cho = [m for m in muc if m['tt'] != 'dang']
    if bao is not None:
        dong = [{'bao': m['bao'], 'duong': m['duong']} for m in cho if m['bao'] == bao and m['duong'] == duong][:1]
        so = len(dong)
    else:
        if loat is not None:
            g = next((g for g in nhom if loat in g['bao']), None)
            bs = set(g['bao']) if g else set()
        else:
            bs = {m['bao'] for m in cho} if tat_ca else set()
        dong, so = [{'bao': b} for b in sorted(bs)], sum(1 for m in cho if m['bao'] in bs)   # cả phiếu: máy chủ tự bỏ file đã có lại ở chỗ cũ
    if not so:
        raise ValueError('Không còn file nào chờ lấy lại ở đây: file đã về máy này, hoặc máy chủ đang chép.')
    ma = '%s-%s' % (time.strftime('%Y%m%d-%H%M%S', time.localtime(now)), secrets.token_hex(2))
    d = os.path.join(thu_muc, HOP_THU, XIN)
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, ma + '.json')
    with open(p + '.tam', 'w', encoding='utf-8', newline='\n') as f:
        json.dump({'v': 1, 'ma': ma, 'ds': dong, 'luc': int(now)}, f, ensure_ascii=False)
    os.replace(p + '.tam', p)
    return ma, so


def don(thu_muc, now=None):
    """Dọn phiếu cũ: phiếu báo quá ba mươi ngày, phiếu xin và câu trả lời quá hai ngày, file tạm bỏ dở quá một giờ."""
    now = time.time() if now is None else now
    for con, giu in ((DA_XOA, GIU_BAO), (XIN, GIU_PHIEU), (TRA, GIU_PHIEU)):
        d = os.path.join(thu_muc, HOP_THU, con)
        try:
            ten = os.listdir(d)
        except OSError:
            continue
        for f in ten:
            p = os.path.join(d, f)
            try:
                if f.endswith('.json') and _MA.match(f[:-5]):
                    luc = _luc(f)
                    if luc is not None and now - luc > giu:
                        os.remove(p)
                elif f.endswith('.tam') and now - os.path.getmtime(p) > 3600:
                    os.remove(p)
            except OSError:
                continue
