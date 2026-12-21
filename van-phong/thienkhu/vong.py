# -*- coding: utf-8 -*-
"""Vòng lặp nền của máy chủ: chạy, ghi lỗi, báo khi một vòng hỏng lâu.

- chay(ten, ham, *thamso): chạy ham trong một luồng nền mang tên ten. Lỗi văng ra khỏi ham thì ghi lại rồi chạy lại,
  chờ lâu dần (5 giây, 10, 20... tối đa 5 phút); chạy được hơn 10 phút mới hỏng thì lại chờ từ 5 giây.
- ghi_loi(duong, ten=None): gọi trong khối except. Ghi traceback vào file log, trừ khi cùng lỗi (cùng vòng, cùng loại lỗi,
  cùng dòng mã) đã ghi trong giờ qua: khi đó chỉ đếm, lần ghi sau kèm số lần lặp lại. Một vòng hỏng không làm đầy ổ đĩa nữa.
- File log xoay vòng: quá LOG_TOI_DA thì đổi thành .1, .1 thành .2..., giữ LOG_GIU file kể cả file đang ghi.
- can_de_y(): vòng nào lỗi từ NGUONG lần trong một giờ, hay phải chạy lại trong giờ qua, thành một ghi chú cho mục Cần để ý.

Chỉ dùng thư viện chuẩn; không đọc gì ngoài lỗi của chính máy chủ."""
import collections
import os
import re
import sys
import threading
import time
import traceback

from . import ghi_an_toan as gat

LOG_TOI_DA = 5 * 1024 * 1024
LOG_GIU = 5
LAP_LAI = 3600            # cùng một lỗi chỉ ghi lại sau chừng này giây
NGUONG = 30               # từ chừng này lần lỗi trong một giờ thì báo lên Cần để ý
CHO_DAU, CHO_TOI_DA, CHAY_LAU = 5, 300, 600

_khoa = threading.Lock()
LOI = {}                  # khoá lỗi -> {'vong', 'chu', 'lan', 'bo_qua', 'ghi', 'gan'}
VONG = {}                 # tên vòng -> {'chay_lai': số lần, 'luc': lúc chạy lại gần nhất}
_LOG = {'duong': None}


def dat_log(duong):
    """File log mặc định cho các vòng chạy bằng chay()."""
    _LOG['duong'] = duong


def ten_vong(ten=None):
    """Tên vòng của luồng đang chạy. Luồng do threading đặt tên kiểu "Thread-12 (xu_ly)" thì bỏ số thứ tự,
    để lỗi của các luồng phục vụ trang (mỗi lần một luồng mới) vẫn gộp được vào một khoá."""
    t = ten or threading.current_thread().name
    m = re.match(r'^Thread-\d+(?: \((.*)\))?$', t)
    return (m.group(1) or 'luong') if m else t


def _xoay(duong):
    try:
        if os.path.getsize(duong) < LOG_TOI_DA:
            return
    except OSError:
        return
    def dich():
        for i in range(LOG_GIU - 1, -1, -1):
            cu = '%s.%d' % (duong, i)
            if os.path.exists(cu):
                if i + 1 >= LOG_GIU:
                    os.remove(cu)
                else:
                    os.replace(cu, '%s.%d' % (duong, i + 1))
    if os.path.exists(duong + '.0'):     # lần xoay trước dở dang (một tệp cũ đang bị giữ): dời .0 đi trước, không ghi đè
        dich()
    # B150: dời tệp chính trước rồi mới dời tệp cũ; tệp chính đang bị giữ (Windows) thì dừng ở đây, không mất tệp cũ nhất mỗi lần thử
    os.replace(duong, duong + '.0')
    dich()


def ghi_loi(duong=None, ten=None, bay_gio=None):
    """Ghi lỗi đang xử lý (trong khối except) vào duong. Trả về True khi đã ghi, False khi chỉ đếm vì lỗi trùng."""
    duong = duong or _LOG['duong']
    bay_gio = time.time() if bay_gio is None else bay_gio
    loai, gt, tb = sys.exc_info()
    vong = ten_vong(ten)
    cuoi = traceback.extract_tb(tb)[-1] if tb else None
    khoa = (vong, loai.__name__ if loai else '', cuoi.filename if cuoi else '', cuoi.lineno if cuoi else 0)
    chu = (('%s: %s' % (loai.__name__, gt)) if loai else 'lỗi không rõ')[:300]
    with _khoa:
        x = LOI.get(khoa)
        if x is None:
            x = LOI[khoa] = {'vong': vong, 'chu': chu, 'lan': 0, 'bo_qua': 0, 'ghi': None, 'gan': collections.deque(maxlen=NGUONG)}
        x['lan'] += 1
        x['chu'] = chu
        x['gan'].append(bay_gio)
        if x['ghi'] is not None and bay_gio - x['ghi'] < LAP_LAI:
            x['bo_qua'] += 1
            return False
        lap, x['bo_qua'], x['ghi'] = x['bo_qua'], 0, bay_gio
    if not duong:
        return False
    dong = (time.strftime('%Y-%m-%d %H:%M:%S ', time.localtime(bay_gio)) + '[' + vong + '] '
            + ('(lặp lại %d lần từ lần ghi trước) ' % lap if lap else '') + (traceback.format_exc()[-1500:] if loai else chu) + '\n')
    try:
        _xoay(duong)
        gat.noi_dong(duong, dong, dong_bo=False, ma_hoa='utf-8')
    except OSError:
        pass
    return True


def chay(ten, ham, *thamso):
    """Chạy ham(*thamso) trong luồng nền tên ten; văng lỗi thì ghi lại và chạy lại, chờ lâu dần."""
    def lap():
        cho = CHO_DAU
        while True:
            t0 = time.time()
            try:
                ham(*thamso)
                return
            except Exception:
                ghi_loi(None, ten)
                with _khoa:
                    v = VONG.setdefault(ten, {'chay_lai': 0, 'luc': 0})
                    v['chay_lai'] += 1
                    v['luc'] = time.time()
            if time.time() - t0 > CHAY_LAU:
                cho = CHO_DAU
            time.sleep(cho)
            cho = min(cho * 2, CHO_TOI_DA)
    th = threading.Thread(target=lap, name=ten, daemon=True)
    th.start()
    return th


def can_de_y(bay_gio=None):
    """Ghi chú cho mục Cần để ý: mỗi vòng đang lỗi liên tục hay vừa phải chạy lại một dòng (mức ghi nhận)."""
    bay_gio = time.time() if bay_gio is None else bay_gio
    ra, da = [], set()
    with _khoa:
        nang = sorted(LOI.values(), key=lambda x: -len(x['gan']))
        for x in nang:
            n = sum(1 for t in x['gan'] if bay_gio - t < 3600)
            if n >= NGUONG and x['vong'] not in da:
                da.add(x['vong'])
                ra.append({'muc': 'thap', 'ma': 'vong-' + x['vong'], 'ai': '',
                           'text': 'Vòng “%s” của máy chủ lỗi từ %d lần trong giờ qua: %s' % (x['vong'], n, x['chu'][:160]),
                           'goi_y': 'Máy chủ vẫn chạy. Lỗi này chỉ ghi vào server.log một lần mỗi giờ; gửi dòng này cho người sửa mã.'})
        for ten, v in VONG.items():
            if bay_gio - v['luc'] < 3600 and ten not in da:
                da.add(ten)
                ra.append({'muc': 'thap', 'ma': 'vong-' + ten, 'ai': '',
                           'text': 'Vòng “%s” của máy chủ bị dừng vì lỗi và đã được chạy lại %d lần.' % (ten, v['chay_lai']),
                           'goi_y': 'Chi tiết nằm trong server.log.'})
    return ra
