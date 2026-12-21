# -*- coding: utf-8 -*-
"""B73: nhắn tin giữa các Bàn Việc, quy tắc thuần (không đụng đĩa, mạng). Kho ở kho_tin.py, lắp ráp ở may_chu/nhan_tin.py, đặc tả ở mục 24
của docs/GIAO-THUC.md.

Tin đi theo NGƯỜI của sơ đồ người, không theo máy. Ba loại cuộc trò chuyện:
- một với một: mã '2:<a>\\n<b>' (hai tên đã chuẩn hoá, xếp thứ tự; tên người không bao giờ có dấu xuống dòng). Chỉ hai người đó đọc được,
  kể cả người quyền cao nhất cũng không.
- theo việc: mã 'v:<mã việc>'. Người giao, người làm (chính, phụ, người được gửi kiểu ai nhận trước, người đang được chuyển tới) và nhóm
  quyền cao nhất đọc và viết được. Cấp trên trực tiếp của người làm thấy việc nhưng KHÔNG đọc luồng tin (mặc định chủ chốt ở B73).
- thông báo chung: mã 'c'. Chỉ người quyền cao nhất gửi; gửi cho mọi người hay một nhóm (cột den của tin); người nhận chỉ đọc.
Chỉ chữ: không tệp, không ảnh. Tệp vẫn đi qua Google Drive; trong tin chỉ dán tên hay đường link."""
import re
import unicodedata

from thienkhu import giao_nguoi as gn

LOAI = ('tin_ds', 'tin_gui', 'tin_doc')
PHIEU_LOAI = ('tin_gui', 'tin_doc')      # hỏi danh sách không cần phiếu: máy chủ tự đẩy tin-nhan.json
CHU_DAI = 1000                           # ký tự tối đa một tin
TOC = (30, 60)                           # mỗi người: tối đa 30 tin mỗi 60 giây
PHIEU_CO = 8 * 1024                      # byte tối đa một phiếu bàn ghi vào tin-gui
PHIEU_TUOI = 2 * 86400                   # phiếu ghi quá chừng này giây thì không nhận
PHIEU_LUOT = 20                          # số phiếu xử lý cho mỗi bàn trong một lượt
HOI_GIU = (100, 50, 20, 5)               # số tin gần nhất mỗi cuộc trò chuyện trong bản gửi về bàn; bản quá cỡ thì lùi dần
DS_CO = 1500000                          # byte tối đa của bản gửi về bàn
CHUNG = 'c'
_ID = re.compile(r'^[A-Za-z0-9_-]{8,40}$')
_DK = re.compile(r'[\x00-\x09\x0b-\x1f\x7f]')      # ký tự điều khiển, trừ xuống dòng


def chu(s):
    """Chữ của một tin: bỏ ký tự điều khiển, gọn khoảng trắng cuối dòng, nhiều dòng trống liền thành một. Không phải chữ thì ''."""
    if not isinstance(s, str):
        return ''
    s = unicodedata.normalize('NFC', _DK.sub(' ', s.replace('\r\n', '\n').replace('\r', '\n')))
    return re.sub(r'\n{3,}', '\n\n', '\n'.join(x.rstrip() for x in s.split('\n'))).strip()


def id_ok(s):
    return isinstance(s, str) and bool(_ID.match(s))


def ma_doi(a, b):
    return '2:' + '\n'.join(sorted((gn._n(a), gn._n(b))))


def doi_cua(hoi):
    """Hai tên (đã chuẩn hoá) của một cuộc một với một, hay None."""
    ps = hoi[2:].split('\n') if hoi.startswith('2:') else []
    return ps if len(ps) == 2 else None


def trong_viec(sd, v, ten):
    """Người này đọc và viết được luồng tin của việc v."""
    return gn._n(ten) in {gn._n(x) for x in [v['tu']] + gn._lam(v)} or gn.cao_nhat(sd, ten)


def doc_phieu(j, now):
    """Phiếu bàn ghi vào tin-gui (dữ liệu từ máy nhân viên): (loai, d) hay câu lỗi cho người đọc."""
    if not isinstance(j, dict) or j.get('loai') not in PHIEU_LOAI or not isinstance(j.get('d'), dict):
        return 'Phiếu không đúng dạng.'
    luc = j.get('luc')
    if not isinstance(luc, (int, float)) or isinstance(luc, bool) or not 0 <= luc < 1e11 or now - luc > PHIEU_TUOI:     # NaN, vô cực, số quá lớn: không nhận (B160)
        return 'Tin này ghi đã quá hai ngày nên công ty không gửi. Gửi lại nếu vẫn cần.'
    return j['loai'], j['d']
