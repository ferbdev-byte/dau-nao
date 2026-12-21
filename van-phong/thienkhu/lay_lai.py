# -*- coding: utf-8 -*-
"""Lấy lại file xoá nhầm từ bản cũ Syncthing giữ trên máy chủ. Quy tắc thuần, không biết gì về máy chủ đang chạy.

Thư mục của mỗi bàn bật giữ bản cũ 90 ngày (phong/giao_lien.py). File bị xoá trên máy nhân viên thì Syncthing trên máy chủ chuyển bản cuối
của nó vào <gốc thư mục>\\.stversions\\<thư mục con>\\<tên>~<năm tháng ngày-giờ phút giây><đuôi>, giữ nguyên giờ sửa và cỡ.
Ở đây: tìm đúng bản của lần xoá đó, viết phiếu báo cho bàn, và chép bản đó trở lại khi bàn xin.
Chỉ đọc .stversions và tạo file mới. Không bao giờ đè file đang có, không sửa gì của Syncthing.
Hợp đồng với Bàn Việc: docs/GIAO-THUC.md, mục 16.
"""
import datetime
import json
import os
import re
import secrets
import shutil
import time

from . import ghi_an_toan as gat

BAN = '.stversions'
DA_XOA, XIN, TRA = 'da-xoa', 'lay-lai', 'lay-lai-tra'   # ngăn trong hộp thư: phiếu báo xoá, phiếu xin lấy lại, câu trả lời
RUT, RUT_TRA = 'rut-lai', 'rut-lai-tra'                # phiếu rút lại file gửi nhầm (bản 48), câu trả lời
NHIEU, CUA_SO = 20, 600        # một bàn mất từ chừng này file trong mười phút: xoá hàng loạt
GIU = 30 * 86400               # phiếu báo xoá sống ba mươi ngày
GIU_PHIEU = 2 * 86400          # phiếu xin cũ hơn hai ngày thì thôi làm (Bàn Việc dọn nó)
TOI_DA = 1000                  # số file ghi vào một phiếu báo; quá thì phiếu chỉ ghi tổng
MOI = 600                      # bản cũ tạo chừng này giây trước lúc thấy file mất vẫn tính là bản của lần xoá đó
_MA = re.compile(r'\d{8}-\d{6}-[0-9a-f]{4}$')
_NHAN = re.compile(r'~(\d{8}-\d{6})$')


def la_ma(ma):
    return isinstance(ma, str) and bool(_MA.match(ma))


def ma_moi(now):
    return '%s-%s' % (time.strftime('%Y%m%d-%H%M%S', time.localtime(now)), secrets.token_hex(2))


def _luc(nhan):
    try:
        return time.mktime(datetime.datetime.strptime(nhan, '%Y%m%d-%H%M%S').timetuple())
    except ValueError:
        return None


def luc_ma(ma):
    """Lúc tạo của một mã phiếu (giờ máy), hoặc None."""
    return _luc(ma[:15]) if la_ma(ma) else None


def tach_ten(ten):
    """Tên và đuôi theo đúng cách Syncthing cắt khi đặt tên bản cũ (filepath.Ext của Go): đuôi bắt đầu từ dấu chấm cuối cùng."""
    i = ten.rfind('.')
    return (ten[:i], ten[i:]) if i >= 0 else (ten, '')


def goc_ban(thu_muc, rel):
    """Gốc Syncthing chứa file rel (đường dẫn trong thư mục của bàn): thư mục nông nhất từ thư mục bàn đi xuống có .stversions.
    Trả về (gốc, đường dẫn của file tính từ gốc) hoặc (None, None) khi không chỗ nào giữ bản cũ."""
    phan = rel.split(os.sep)
    for i in range(len(phan)):
        g = os.path.join(thu_muc, *phan[:i])
        if os.path.isdir(os.path.join(g, BAN)):
            return g, os.path.join(*phan[i:])
    return None, None


def _chi_muc(thu):
    """Các bản cũ trong một thư mục của .stversions, xếp theo (tên, đuôi) của file gốc: {(tên, đuôi): [(nhãn giờ cất, tên bản)]}."""
    try:
        ten_ds = os.listdir(thu)
    except OSError:
        return {}
    ra = {}
    for f in ten_ds:
        t, du = tach_ten(f)
        m = _NHAN.search(t)
        if m:
            ra.setdefault((os.path.normcase(t[:m.start()]), os.path.normcase(du)), []).append((m.group(1), f))
    return ra


def cac_ban(goc, rel, nho=None):
    """Các bản cũ của file rel trong .stversions của gốc: [(lúc cất, đường dẫn đủ, giờ sửa, cỡ)], mới cất nhất đứng trước.
    nho: chỗ giữ mục lục từng thư mục bản cũ, khi tìm cho nhiều file một lượt (xoá hàng loạt) thì mỗi thư mục chỉ đọc một lần."""
    d, ten = os.path.split(rel)
    than, duoi = tach_ten(ten)
    thu = os.path.join(goc, BAN, d)
    cm = nho.get(thu) if nho is not None else None
    if cm is None:
        cm = _chi_muc(thu)
        if nho is not None:
            nho[thu] = cm
    ra = []
    for nhan, f in cm.get((os.path.normcase(than), os.path.normcase(duoi)), ()):
        luc, p = _luc(nhan), os.path.join(thu, f)
        try:
            st = os.stat(p)
        except OSError:
            continue
        if luc is not None and os.path.isfile(p):
            ra.append((luc, p, st.st_mtime, st.st_size))
    ra.sort(key=lambda b: -b[0])
    return ra


def tim_ban(goc, rel, mt, co, now, moi=MOI, nho=None):
    """Bản cũ giữ đúng nội dung file vừa mất: cùng cỡ, cùng giờ sửa với lần quét trước (Syncthing giữ nguyên giờ sửa khi cất).
    Không có thì lấy bản cất trong mười phút qua (Syncthing tỉa bản mới khi hai bản cách nhau dưới nửa phút).
    None: file không bị xoá từ máy nhân viên (máy chủ tự dời, hay thư mục chưa giữ bản cũ), không có gì để lấy lại."""
    ds = cac_ban(goc, rel, nho)
    for b in ds:
        if b[3] == co and abs(b[2] - mt) <= 2:
            return b
    for b in ds:
        if now - moi <= b[0] <= now + 120:
            return b
    return None


def ban_truoc(goc, rel, luc):
    """Bản cất muộn nhất mà không sau lúc xoá (cộng một phút), khi bản đúng lần xoá đã bị tỉa. None khi không còn bản nào."""
    for b in cac_ban(goc, rel):
        if b[0] <= luc + 60:
            return b
    return None


def xoa_moi_ban(thu_muc, rel):
    """Rút lại file gửi nhầm: bỏ mọi bản cũ của file rel mà máy chủ đang giữ trong .stversions. Trả về số bản đã bỏ."""
    g, rg = goc_ban(thu_muc, rel)
    n = 0
    for b in cac_ban(g, rg) if g else []:
        try:
            os.remove(b[1])
            n += 1
        except OSError:
            pass
    return n


BAN_TOI_DA = 30                # số bản cũ kể ra cho mỗi file trong phiếu báo, mới nhất trước


def cac_ban_ke(ds):
    """Các bản cũ của một file viết vào phiếu báo để bàn chọn: [{"luc": lúc cất, "kb": cỡ}], mới cất nhất trước. ds: kết quả cac_ban."""
    return [{'luc': int(b[0]), 'kb': (b[3] + 1023) // 1024} for b in ds[:BAN_TOI_DA]]


def phieu_bao(ma, ds, now):
    """Phiếu báo xoá gửi bàn. ds: [(đường dẫn trong thư mục bàn, cỡ)] hay [(đường dẫn, cỡ, các bản cũ)].
    Có từ hai bản cũ trở lên thì phiếu kể ra (ban) để người dùng chọn bản muốn lấy, không chỉ bản lúc xoá."""
    ra = []
    for x in ds[:TOI_DA]:
        d, c = x[0], x[1]
        m = {'duong': d.replace(os.sep, '/'), 'ten': d.split(os.sep)[-1], 'kb': (c + 1023) // 1024}
        if len(x) > 2 and len(x[2]) > 1:
            m['ban'] = x[2]
        ra.append(m)
    return {'v': 1, 'ma': ma, 'luc': int(now), 'so': len(ds), 'ds': ra}


def ghi_moi(thu_muc, ten, j):
    """Tạo một file JSON mới qua file tạm. Không đè file đang có (FileExistsError)."""
    os.makedirs(thu_muc, exist_ok=True)
    gat.tao_moi(os.path.join(thu_muc, ten), json.dumps(j, ensure_ascii=False), ma_hoa='utf-8', xuong_dong='\n')


def doc(p, toi_da=64000):
    try:
        if os.path.islink(p) or not 0 < os.path.getsize(p) <= toi_da:
            return None
        with open(p, encoding='utf-8-sig') as f:
            j = json.load(f)
    except (OSError, ValueError, RecursionError):       # RecursionError: JSON lồng quá sâu (B160)
        return None
    return j if isinstance(j, dict) else None


def _dat(tam, dich):
    if os.name == 'nt':
        os.rename(tam, dich)        # Windows không cho đổi tên đè lên file đang có
    elif os.path.exists(dich):
        raise FileExistsError(dich)
    else:
        os.rename(tam, dich)


def chep_lai(ban, dich):
    """Chép bản cũ `ban` về chỗ `dich` (đường dẫn đủ). Chỗ đó đã có file thì thêm "(lấy lại)" vào tên, không đè. Trả về đường dẫn đã ghi.
    Chép dở nằm ở chỗ tạm của ghi an toàn (_DAU-NAO\\.dang-ghi khi máy chủ đã đặt chỗ; chưa đặt thì .stversions), chỗ Syncthing không đồng bộ,
    rồi mới đổi tên vào chỗ: máy nhân viên không bao giờ nhận nửa file. Bản cũ chỉ đọc vẫn lấy lại được; không sót bản chép tạm nào."""
    d, ten = os.path.split(dich)
    than, duoi = tach_ten(ten)
    os.makedirs(d, exist_ok=True)
    if gat.cho_rieng(dich):
        tam = gat.ten_tam(dich)                     # giữ chỗ trong .dang-ghi
    else:                                           # chưa đặt chỗ tạm (bài kiểm, công cụ chạy tay): không để tạm trong thư mục đồng bộ
        tam = os.path.join(os.path.dirname(ban), os.path.basename(gat.ten_tam(dich, giu=False)))
    try:
        shutil.copy2(ban, tam)
        gat.dong_bo(tam)                          # bản chép đã xuống đĩa trước khi mang tên thật (chịu được tệp chỉ đọc)
        for i in range(60):
            p = os.path.join(d, ten if i == 0 else '%s (lấy lại)%s' % (than, duoi) if i == 1 else '%s (lấy lại %d)%s' % (than, i, duoi))
            if os.path.exists(p):
                continue
            try:
                _dat(tam, p)
                return p
            except FileExistsError:
                continue
        raise OSError('Không còn tên trống cho ' + ten)
    finally:
        if os.path.lexists(tam):
            gat._xoa(tam)                         # chịu được tạm chỉ đọc
