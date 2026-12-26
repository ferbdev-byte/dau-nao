# -*- coding: utf-8 -*-
"""Giám sát hệ thống và gom lỗi app (B249): quy tắc thuần, không mạng, không tệp. Máy chủ đo, ghi và gửi (may_chu/giam_sat.py).

Sức khoẻ: một mục hỏng NGUONG lần đo liền thì báo một tin, chạy lại thì báo một tin nữa; không báo lặp mỗi lượt.
Lỗi app: nhóm lỗi màn chưa gặp trong 7 ngày, hay đã có từ NGUOI người gặp, thành một đầu việc cần sửa. Bản tin sáng: một dòng.
"""
import time
import unicodedata

TEN = {'api': 'máy chủ API', 'db': 'cơ sở dữ liệu', 'web': 'web quản lý', 'site': 'website'}
LOAI = {'user-BUG': 'Lỗi', 'user-FEEDBACK': 'Góp ý', 'user-ACCOUNT': 'Tài khoản', 'user-OTHER': 'Khác'}
NGUONG = 3          # số lần đo hỏng liền thì báo
NGUOI = 3           # số người gặp cùng một lỗi thì giao sửa dù lỗi đã biết
NHO = 7 * 86400     # nhớ nhóm lỗi đã thấy trong 7 ngày


def gio(t):
    return time.strftime('%H:%M', time.localtime(t))


def buoc(tt, do, now):
    """Một lượt đo; do = {mã: True | False | None}, None là không đo được (không tính). Trả về (trạng thái mới, tin cần gửi hay '')."""
    hong, tu, bao, qua = dict(tt.get('hong') or {}), dict(tt.get('tu') or {}), list(tt.get('bao') or []), list(tt.get('qua') or [])
    moi, lai = [], []
    for ma, ok in do.items():
        if ok is None:
            continue
        if not ok:
            hong[ma] = hong.get(ma, 0) + 1
            tu.setdefault(ma, now)
            if hong[ma] >= NGUONG and ma not in bao:
                bao.append(ma)
                moi.append('%s từ %s' % (TEN.get(ma, ma), gio(tu[ma])))
            continue
        if ma in bao:
            bao.remove(ma)
            qua.append([ma, tu.get(ma, now), now])
            lai.append('%s sau %d phút' % (TEN.get(ma, ma), max(1, round((now - tu.get(ma, now)) / 60))))
        hong.pop(ma, None)
        tu.pop(ma, None)
    tin = ['Đang hỏng: %s (%d lần đo liền). Chưa tự sửa được, cần người xem' % (', '.join(moi), NGUONG)] if moi else []
    tin += ['Đã chạy lại: ' + ', '.join(lai)] if lai else []
    return dict(tt, hong=hong, tu=tu, bao=bao, qua=qua[-20:]), '. '.join(tin)


def loi_moi(da_thay, nhom, now, ngay):
    """Nhóm lỗi cần giao sửa: (bản nhớ mới, [(nhóm, 'moi' | 'nguoi')]). Lỗi màn tự gửi: lần đầu gặp trong 7 ngày, rồi một lần nữa khi đủ
    NGUOI người gặp. Báo lỗi người dùng tự viết (loại Lỗi) chỉ có số đếm, nên mỗi ngày là một nhóm. Góp ý, tài khoản, loại khác thì không."""
    da = {k: v for k, v in (da_thay or {}).items() if isinstance(v, dict) and now - v.get('luc', 0) < NHO}
    viec = []
    for g in nhom:
        if g['kind'] != 'auto' and g['id'] != 'user-BUG':
            continue
        k = g['id'] if g['kind'] == 'auto' else g['id'] + '@' + ngay
        cu = da.get(k)
        if cu is None:
            viec.append((g, 'moi'))
        elif g['users'] >= NGUOI and not cu.get('nguoi'):
            viec.append((g, 'nguoi'))
        da[k] = {'luc': now, 'nguoi': bool(cu and cu.get('nguoi')) or g['users'] >= NGUOI}
    return da, viec


def khong_dau(s):
    s = str(s).replace('đ', 'd').replace('Đ', 'D').replace('…', '...')
    return ' '.join(unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode('ascii').split())


def dong_so_buoc(g, ly_do, now, tep):
    """Một dòng việc cho sổ bước của người điều phối: chữ không dấu, một dòng, tối đa 300 ký tự."""
    dau = time.strftime('- %d/%m %H:%M CAN SUA LOI APP ', time.localtime(now))
    mo_ta = khong_dau('man %s: %s' % (g['screen'], g['error']) if g['kind'] == 'auto' else 'nguoi dung tu bao loi trong Toi > Ho tro & bao loi')
    duoi = khong_dau('(%s; %d bao, %d nguoi%s). B249 tu dong, so loi %s' % (
        'loi moi' if ly_do == 'moi' else 'tu %d nguoi gap' % NGUOI, g['reports'], g['users'], ', ban ' + '/'.join(g['versions']) if g['versions'] else '', tep))
    return (dau + mo_ta[:max(20, 299 - len(dau) - len(duoi))] + ' ' + duoi)[:300]


def so_ngay(nhom, ngay, now):
    """Sổ lỗi app của một ngày (markdown). Chỉ có nhóm, số đếm, giờ và bản cài; không tên người, không nội dung báo."""
    n, t, d = ngay.split('-')
    dong = ['# Lỗi app ngày %s/%s/%s' % (d, t, n), '',
            'Cập nhật %s. Gom từ báo lỗi app gửi về: lỗi màn tự gửi, và báo lỗi người dùng tự viết (chỉ đếm theo loại).' % gio(now), '']
    if not nhom:
        return '\n'.join(dong + ['Chưa có báo lỗi nào trong ngày.', ''])
    dong += ['| Loại | Nơi lỗi | Lỗi | Số báo | Số người | Bản cài | Lần đầu | Lần cuối |', '|---|---|---|---|---|---|---|---|']
    for g in nhom:
        loai, noi, loi = ('Màn tự gửi', g['screen'], g['error']) if g['kind'] == 'auto' else ('Người dùng báo', LOAI.get(g['id'], g['id']), '')
        dong.append('| %s | %s | %s | %d | %d | %s | %s | %s |' % (loai, noi, loi, g['reports'], g['users'], ', '.join(g['versions']), gio(g['first']), gio(g['last'])))
    return '\n'.join(dong + [''])


def den_gio(tt, now, luc):
    """Bản tin sáng: một lần mỗi ngày, từ giờ hẹn tới 3 tiếng sau. Máy chủ bật muộn hơn thì bỏ, không gửi bản tin sáng lúc chiều."""
    lt = time.localtime(now)
    phut = lt.tm_hour * 60 + lt.tm_min - (luc[0] * 60 + luc[1])
    return tt.get('ngay_tin') != time.strftime('%Y-%m-%d', lt) and 0 <= phut < 180


def ban_tin(tt, now):
    """Một dòng cho chủ: hệ thống ổn hay đang hỏng, sự cố đã qua từ bản tin trước, số lỗi app cần sửa mới."""
    dang = [TEN.get(m, m) for m in tt.get('bao') or []]
    qua = ['%s hỏng %s-%s' % (TEN.get(m, m), gio(a), gio(b)) for m, a, b in tt.get('qua') or []]
    n = int(tt.get('loi_moi') or 0)
    return 'Bản tin sáng: %s%s. Lỗi app cần sửa từ bản tin trước: %d%s.' % (
        ('đang hỏng ' + ', '.join(dang)) if dang else 'hệ thống ổn', ('; đã qua: ' + ', '.join(qua)) if qua else '', n, ' (xem Nhat-ky/loi-app)' if n else '')
