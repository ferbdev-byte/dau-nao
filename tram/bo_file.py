# -*- coding: utf-8 -*-
"""B57: file người dùng vừa bỏ vào Drive qua Bàn Việc đang ở chặng nào, và báo máy chủ kéo ngay.

Ba chặng: Đã lên Drive (Bàn Việc chép xong vào thư mục bàn trên ổ Drive; Google Drive for desktop tự đẩy lên) → Công ty đã nhận (máy chủ kéo
về, file có trong danh sách file của bàn máy chủ ghi ở ban-nay.json, nên ô Tìm thấy) → Tìm được (máy chủ đã đưa file vào mục lục, cờ tim, nên
trợ lý cũng thấy). Người dùng không phải đoán: tìm sớm thì trang nói file đang chờ công ty nhận, không nói "không thấy".

Bỏ file xong, Bàn Việc ghi một tin nhỏ vào _hop-thu\\bo-file (tên file và giờ, không có nội dung file); máy chủ thấy tin thì kéo Drive ngay, kể cả
ngoài giờ (GIAO-THUC mục 17h). Bàn Việc không biết mã Drive của file vừa chép vào ổ Drive, nên khớp theo tên file trong ngăn Đang làm và giờ.
"""
import os
import re
import secrets
import time

import ghi_an_toan as gat

HOP_THU, CON = '_hop-thu', 'bo-file'
CHO_PHUT = 5            # thường công ty nhận trong ngần này phút (bài giả lập B57: cong-cu/gia_lap_b57.py)
TRE_PHUT = 15           # quá ngần này phút mà công ty chưa nhận thì nói rõ nguyên do có thể và cách xem
LECH = 600              # giây: đồng hồ máy bàn và máy chủ lệch nhau tới chừng này vẫn khớp
GIU = 86400             # tin cũ hơn chừng này giây thì dọn
_MA = re.compile(r'^\d{8}-\d{6}-[0-9a-f]{4}\.json$')
_XUNG_DOT = re.compile(r' \(\d{1,3}\)(?=\.[^.]*$|$)')


CON_TIM = 'tim'         # B72: tin báo câu tìm ở ô Tìm (GIAO-THUC mục 25)
MAN = re.compile(r'^[a-z0-9-]{1,24}$')     # B124: mã màn Bàn Việc báo khi mở (GIAO-THUC mục 25)


def bao(thu_muc, ten, now=None):
    """Ghi tin "vừa bỏ file" cho máy chủ. Dọn tin cũ. Hỏng thì thôi: file đã nằm trong Drive, máy chủ vẫn kéo theo nhịp thường."""
    return _ghi(thu_muc, CON, {'ten': str(ten)[:200]}, now)


def bao_tim(thu_muc, cau='', ten=(), lay='', now=None, man=''):
    """B72: báo máy chủ một lần tìm ở ô Tìm (câu đã gõ, tên các file của bàn vừa hiện ra) hay một lần mở file từ kết quả (lay). Chỉ có chữ người
    dùng gõ và tên file của chính bàn, không có nội dung file. Không có gì để báo thì không ghi; hỏng thì thôi, việc tìm không phụ thuộc tin này."""
    cau = ' '.join(cau.split())[:80] if isinstance(cau, str) else ''
    lay = lay[:200] if isinstance(lay, str) else ''
    man = man if isinstance(man, str) and MAN.match(man) else ''      # B124: một lần mở màn (mã màn của trang, không có gì khác)
    if not (cau or lay or man):
        return False
    ten = [t[:200] for t in (ten if isinstance(ten, (list, tuple)) else ()) if isinstance(t, str) and t][:8] if cau else []
    return _ghi(thu_muc, CON_TIM, dict({'cau': cau, 'ten': ten, 'lay': lay}, **({'man': man} if man else {})), now)


def _ghi(thu_muc, con, tin, now):
    now = time.time() if now is None else now
    d = os.path.join(thu_muc, HOP_THU, con)
    try:
        os.makedirs(d, exist_ok=True)
        ma = '%s-%s' % (time.strftime('%Y%m%d-%H%M%S', time.localtime(now)), secrets.token_hex(2))
        gat.ghi_json(os.path.join(d, ma + '.json'), dict({'v': 1, 'ma': ma}, **tin, luc=int(now)), ma_hoa='utf-8', ensure_ascii=False)
        for f in os.listdir(d):
            if _MA.match(f) and now - time.mktime(time.strptime(f[:15], '%Y%m%d-%H%M%S')) > GIU:
                os.remove(os.path.join(d, f))
        return True
    except (OSError, ValueError):
        return False


def _gio(luc):
    return time.strftime('%H:%M', time.localtime(luc))


def _goc_ten(ten):
    """Tên bỏ phần " (1)" Drive thêm khi đẩy lên trùng tên một file đang có (bản xung đột)."""
    return _XUNG_DOT.sub('', str(ten))


def chang(ds, drive, now, con=None):
    """Mỗi lượt bỏ file {ma, ten, tt, luc} thêm 'chang' ('drive' | 'nhan' | 'tim' | 'mat'), 'cau' (lời cho người dùng) và 'tep' (mã Drive khi công ty đã nhận). drive: phần Drive của
    ban-nay.json (None khi máy chủ chưa ghi). con(tên): file còn trong ngăn Đang làm trên ổ Drive không (None: không xem được). Lượt lỗi giữ nguyên.
    Khớp theo tên (kể cả bản xung đột "tên (1)") ở mọi ngăn, chỉ với file máy chủ thấy từ lúc bỏ trở về sau: người dùng đã kéo file sang Chờ duyệt vẫn khớp."""
    tep = [t for t in ((drive or {}).get('tep') or []) if isinstance(t, dict) and isinstance(t.get('tu'), (int, float))]
    ra, cua_ta = [], {x.get('ten') for x in ds}
    for x in ds:
        if x.get('tt') != 'xong' or not x.get('luc'):
            ra.append(x)
            continue
        moi = [t for t in tep if t['tu'] >= x['luc'] - LECH]
        t = next((t for t in moi if t.get('ten') == x['ten']), None) or next(       # bản xung đột: tên khác, không phải tên một lượt bỏ khác
            (t for t in moi if t.get('ten') not in cua_ta and _goc_ten(t.get('ten')) == x['ten']), None)
        if t and t.get('tim'):
            c, cau = 'tim', 'Tìm được: ô Tìm và trợ lý đều thấy file này.'
        elif t:
            c, cau = 'nhan', 'Công ty đã nhận. Gõ tên vào ô Tìm là ra; trợ lý thấy sau ít phút.'
        elif con is not None and not con(x['ten']):
            c, cau = 'mat', 'File không còn trong thư mục Đang làm trên Drive của bạn (đã đổi tên, chuyển đi hay xoá). Tìm theo tên mới, hay bấm "Mở Drive của tôi" để xem.'
        elif now - x['luc'] < TRE_PHUT * 60:
            c, cau = 'drive', 'Bỏ lúc %s, đang chờ công ty nhận (thường dưới %d phút).' % (_gio(x['luc']), CHO_PHUT)
        else:
            c, cau = 'drive', ('Bỏ lúc %s mà công ty chưa nhận. Bấm "Mở Drive của tôi" xem file đã lên Drive chưa. Google Drive trên máy phải đang chạy, '
                               'không tạm dừng, đúng tài khoản công ty và còn dung lượng. Cách xử lý: xem Hướng dẫn, mục Máy báo lỗi.') % _gio(x['luc'])
        ra.append(dict(x, chang=c, cau=cau, **({'tep': t['ma']} if t and t.get('ma') else {})))     # B59: mã Drive để trang có nút Gửi sếp duyệt
    return ra
