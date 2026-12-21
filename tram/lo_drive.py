# -*- coding: utf-8 -*-
"""Bàn Việc tự lo Google Drive cho nhân sự (bản 63): tự cài Google Drive for desktop chính thức, chờ nhân sự đăng nhập một lần, mở trang
thư mục bàn để nhân sự tự thêm lối tắt, chờ thư mục bàn hiện trên ổ, rồi báo "Sẵn sàng làm việc".

Bàn Việc không xin quyền Google nào, không giữ mã truy cập nào, không đọc dữ liệu riêng của Drive for desktop: chỉ nhìn dấu hiệu bên ngoài
(thư mục cài, tiến trình, ổ đĩa, tên thư mục). Ngoại lệ duy nhất (B46 phần B, luật bls. của chủ): để biết Drive đăng nhập bằng Gmail nào,
đọc tên thư mục tài khoản (chỉ là số), các nhật ký drive_fs*.txt và metadata_sqlite_db của Drive, chỉ giữ cặp email và số tài khoản
(doc_email_drive); email chỉ nằm trong bộ nhớ, trừ email bls.* ghi vào _hop-thu/chan-doan-drive.json cho máy chủ (sửa gấp bản 90). Lời trên trang theo đúng bảng chung ở specs/005-tram-lo-drive/contracts/tram-api-lo-drive.md.

Mọi chỗ đụng máy đi qua một đối tượng "máy" (MayWindows trên Windows; kiểm thử truyền máy giả), nên mô-đun nạp được trên mọi nền:
winreg và ctypes chỉ được nhập bên trong MayWindows. Không ghi tệp nào vào thư mục làm việc hay hộp thư (trừ chẩn đoán Drive ở trên): tiến độ nằm ở
%LOCALAPPDATA%\\BanViec\\lo-drive.json, bộ cài tạm ở %LOCALAPPDATA%\\BanViec\\tam\\ (dọn đầu mỗi lượt tải, xoá sau khi dùng).
"""
import collections
import hashlib
import json
import os
import re
import ssl
import stat
import subprocess
import tempfile
import threading
import time
import unicodedata
import urllib.parse
import urllib.request
import webbrowser

import ghi_an_toan as gat
import suc_khoe

URL_CAI = 'https://dl.google.com/drive-file-stream/GoogleDriveSetup.exe'   # viết cứng: không nhận địa chỉ từ trang hay hộp thư
URL_BAN = 'https://drive.google.com/drive/folders/'
BO_CAI, DRIVE_EXE = 'GoogleDriveSetup.exe', 'GoogleDriveFS.exe'
HOP_THU = '_hop-thu'
LOI_TAT = 'Thư mục của tôi.lnk'      # lối tắt Windows (.lnk) qua IShellLinkW: đường dẫn có dấu vẫn đúng (.url đọc theo bảng mã ANSI, sai chữ có dấu)
NGAN = ('1_DangLam', '2_ChoDuyet', '3_DaXong')
MY_DRIVE = ('My Drive', 'Drive của tôi')
MY_DRIVE_KHAC = ('Mon Drive', 'Mi unidad', 'Meine Ablage', 'Il mio Drive', 'Meu Drive', 'Mijn Drive')   # B68: Drive đặt tên theo ngôn ngữ máy
LOI_TAT_ID = '.shortcut-targets-by-id'
# B68: dấu của một gốc Drive khi chưa thấy My Drive (máy mới đăng nhập, ngôn ngữ lạ): thư mục ẩn của lối tắt, Bộ nhớ dùng chung, Được chia sẻ với tôi
DAU_GOC = (LOI_TAT_ID, 'Shared drives', 'Bộ nhớ dùng chung', 'Shared with me', 'Được chia sẻ với tôi')
LENH = ('thu-lai', 'mo-google-drive', 'mo-trang-ban', 'mo-thu-muc', 'tao-gmail', 'chon-thu-muc')

TAI_HAN, TAI_TOI_DA = 600, 600 * 1024 * 1024     # tải bộ cài: 10 phút, 600 MB
KY_HAN = 60                                      # kiểm chữ ký: 60 giây
CAI_HAN = 900                                    # chờ bộ cài thoát: 15 phút
CHO, NHIP = 600, 10                              # trong một lượt chạy: chờ gốc Drive và thư mục bàn 10 phút, kiểm 10 giây một lần
NHIP_TRANG = 3                                   # B63: màn Chuẩn bị máy đang mở mà bước Drive chưa xong: tự kiểm lại 3 giây một lần
NHANH = 600                                      # sau khi bấm Mở trang thư mục bàn hay Mở Google Drive: kiểm nhanh trong 10 phút
DINH_KY = 300                                    # lượt kiểm định kỳ (chỉ đọc): 5 phút
CHO_TRANG_THUA = 60                              # B53: cửa sổ chờ ở màn Chuẩn bị máy quá NHANH giây: kiểm thưa lại, một phút một lần
KHOI_DONG = 180                                  # máy đã Sẵn sàng: 3 phút đầu sau khi Bàn Việc mở không báo mất (ổ chưa kịp gắn)
CHUA_THAY_BAN = 86400                            # có gốc Drive mà quá một ngày chưa thấy thư mục bàn: kể về máy chủ
MA_XAC_MINH = 'ma-xac-minh.txt'                   # B36: tệp Apps Script tài khoản mẹ đặt trong thư mục bàn tự đăng ký
TEP_CHAN_DOAN = 'chan-doan-drive.json'          # sửa gấp bản 90: Bàn Việc ghi chẩn đoán đọc tài khoản Drive vào hộp thư cho máy chủ
HAN_GOC = 2                                      # mỗi gốc ổ dò tối đa 2 giây (ổ treo không làm treo lượt kiểm)
THU_LAI_DOC = (1, 2)                             # B69: gốc Drive lỗi đọc thì trong lượt thử lại sau 1 rồi 2 giây
CHO_UAC = 10                                     # giữ dòng dặn về hộp UAC tới khi trang đã lấy được nó (tối đa 10 giây) rồi mới hiện hộp UAC
TU_BAT = 60                                      # B68: Drive đã cài mà chưa chạy: Bàn Việc tự bật, hai lần cách nhau ít nhất 60 giây
TU_BAT_TOI_DA = 3                                # sau 3 lần bật mà Drive vẫn chưa chạy thì hiện nút Bật Google Drive và Gọi người điều hành

_MA = re.compile(r'^[A-Za-z0-9_-]{10,100}$')
_CAM = set('\\/:*?"<>|')
_RIENG = {'CON', 'PRN', 'AUX', 'NUL'} | {'COM%d' % i for i in range(1, 10)} | {'LPT%d' % i for i in range(1, 10)}
DANG = ('kiem', 'dang-tai', 'dang-kiem-ky', 'cho-uac', 'dang-cai')    # chỉ có thật khi một lượt đang chạy
_LAM_GI = {'thu-lai': 'bấm Thử lại', 'mo-google-drive': 'mở Google Drive', 'mo-trang-ban': 'mở trang thư mục bàn', 'mo-thu-muc': 'mở thư mục của tôi',
          'tao-gmail': 'mở trang tạo Gmail', 'chon-thu-muc': 'tự chọn thư mục Drive'}


class LoiTai(Exception):
    """Tải bộ cài không xong: mạng, chuyển hướng không phải HTTPS, quá cỡ, quá giờ."""


# ---------------------------------------------------------------- luật của khoá thu_muc_drive (data-model mục 1)

def ten_hop_le(t):
    """Tên thư mục bàn đã chuẩn NFC nếu đúng luật, hoặc None."""
    if not isinstance(t, str):
        return None
    t = unicodedata.normalize('NFC', t)
    if not 1 <= len(t) <= 80 or t in ('.', '..'):
        return None
    if any(c in _CAM or unicodedata.category(c) == 'Cc' for c in t):
        return None
    if t[0] == ' ' or t[-1] in ' .':
        return None
    if t.split('.', 1)[0].rstrip(' ').upper() in _RIENG:
        return None
    return t


def doc_thu_muc_drive(ban_nay):
    """Khoá thu_muc_drive của ban-nay.json: {'ma', 'ten'} khi cả hai trường đúng luật, hoặc None (sai một trường là coi như không có)."""
    td = ban_nay.get('thu_muc_drive') if isinstance(ban_nay, dict) else None
    if not isinstance(td, dict):
        return None
    ma, ten = td.get('ma'), ten_hop_le(td.get('ten'))
    if not isinstance(ma, str) or not _MA.fullmatch(ma) or not ten:
        return None
    return {'ma': ma, 'ten': ten}


def chua_chia_se(ban_nay):
    """B69: máy chủ báo thư mục bàn trên Drive chưa chia sẻ cho Gmail đăng ký của bàn (thu_muc_drive.chia_se là false)."""
    td = ban_nay.get('thu_muc_drive') if isinstance(ban_nay, dict) else None
    return isinstance(td, dict) and td.get('chia_se') is False


def doc_ban_nay(thu_muc):
    """Phần riêng máy chủ ghi cho bàn này (_hop-thu\\ban-nay.json), hoặc None."""
    p = os.path.join(thu_muc, HOP_THU, 'ban-nay.json')
    try:
        if os.path.getsize(p) > 500000:
            return None
        with open(p, encoding='utf-8') as f:
            j = json.load(f)
    except (OSError, ValueError):
        return None
    return j if isinstance(j, dict) else None


# ---------------------------------------------------------------- Gmail chuẩn của bàn (spec 018, research R8, data-model mục 1, 2, 5)

TIEN_TO_GMAIL = 'bls.'     # ngoại lệ có chủ ý của luật "không viết cứng tên công ty vào mã": tiền tố Gmail công ty chốt ở spec 018 QĐ-14
URL_TAO_GMAIL = 'https://accounts.google.com/signup'     # viết cứng: chỉ mở trang tạo Gmail của Google, không đăng nhập, không nhận địa chỉ từ trang
CHO_CHIA_SE = (' Đã dùng đúng %s mà vẫn chưa thấy thì có thể công ty chưa chia sẻ thư mục cho bạn. Việc này thường xong trong một giờ. '
               'Lâu hơn thì báo người điều hành. Bàn Việc tự kiểm lại.')


def url_ban(ma, gmail=''):
    """B69: trang thư mục bàn trên Drive web; kèm authuser=<Gmail đăng ký> để trình duyệt nhiều Gmail mở đúng tài khoản. Mã và Gmail đều đã
    kiểm luật (_MA, gmail_dang_ky) trước khi tới đây, vẫn mã hoá phần Gmail."""
    return URL_BAN + ma + ('?authuser=' + urllib.parse.quote(gmail, safe='@') if gmail else '')


def gmail_chuan(h):
    """'bls.' + họ tên viết thường, bỏ dấu, chỉ a-z 0-9 + '@gmail.com' khi phần tên dài 3-26; ngược lại ''."""
    if not isinstance(h, str):
        return ''
    import ngoai
    t = ngoai.khong_dau(h).replace(' ', '')
    return TIEN_TO_GMAIL + t + '@gmail.com' if 3 <= len(t) <= 26 else ''


def gmail_noi(g):
    """B36: Gmail công ty người dùng gõ khi nối máy: bỏ khoảng trắng hai đầu, viết thường; đúng mẫu bls.<tên>@gmail.com (tên 3-26 chữ a-z, số)
    thì trả lại, sai thì ''. Máy chủ kiểm lại đúng luật này (drive_nhac.gmail_tu_dang_ky); Bàn Việc không dùng chung mã với máy chủ."""
    g = g.strip().lower() if isinstance(g, str) else ''
    return g if len(g) <= 40 and re.fullmatch(re.escape(TIEN_TO_GMAIL) + r'(?!(?:con|prn|aux|nul|com[0-9]|lpt[0-9])@)[a-z0-9]{3,26}@gmail\.com', g) else ''


def gmail_rut_gon(e):
    """Dạng để so hai Gmail: viết thường, bỏ khoảng trắng hai đầu, với gmail.com bỏ mọi dấu chấm trước '@'."""
    if not isinstance(e, str):
        return ''
    e = e.strip().lower()
    ten, a, mien = e.rpartition('@')
    return ten.replace('.', '') + a + mien if a and mien == 'gmail.com' else e


def doc_tai_khoan_google(ban_nay):
    """Khoá tai_khoan_google của ban-nay.json: {'ho_ten', 'gmail'} khi họ tên đúng luật; gmail là bản tự tính (có dấu chấm) chỉ khi khớp
    Gmail máy chủ gửi theo dạng rút gọn, không khớp mà máy chủ gửi Gmail ngoại lệ (không bls., B55) thì Gmail đó, ngược lại ''.
    None khi không có hay họ tên sai luật (trừ khi có Gmail ngoại lệ: họ tên rỗng)."""
    tg = ban_nay.get('tai_khoan_google') if isinstance(ban_nay, dict) else None
    h = tg.get('ho_ten') if isinstance(tg, dict) else None
    dk = gmail_dang_ky(ban_nay)
    ngoai = dk if dk and not dk.startswith(TIEN_TO_GMAIL) else ''      # B55: Gmail ngoại lệ máy chủ đăng ký riêng cho bàn này (drive_ngoai_le)
    h = unicodedata.normalize('NFC', h).strip() if isinstance(h, str) else ''
    if not 1 <= len(h) <= 120 or any(unicodedata.category(c) in ('Cc', 'Cf', 'Zl', 'Zp') for c in h):   # Cf, Zl, Zp: ký tự ẩn, đảo chiều, xuống dòng
        return {'ho_ten': '', 'gmail': ngoai} if ngoai else None
    g = gmail_chuan(h)
    return {'ho_ten': h, 'gmail': g if g and gmail_rut_gon(g) == gmail_rut_gon(tg.get('gmail')) else ngoai}


_EMAIL = re.compile(r'[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9.\-]{1,190}\.[A-Za-z]{2,24}')


def gmail_dang_ky(ban_nay):
    """Gmail máy chủ đã đăng ký cho bàn (khoá tai_khoan_google.gmail của ban-nay.json, bảng nhân sự hay B36 tự vào bàn) khi đúng dạng email,
    ngược lại ''. Thường là bls.*; B55: máy chủ có thể đăng ký một Gmail ngoại lệ (không bls.) cho các bàn chủ chỉ định (drive_ngoai_le)."""
    tg = ban_nay.get('tai_khoan_google') if isinstance(ban_nay, dict) else None
    g = tg.get('gmail') if isinstance(tg, dict) else None
    g = g.strip().lower() if isinstance(g, str) else ''
    return g if len(g) <= 254 and _EMAIL.fullmatch(g) else ''


def khop_bls(email, dang_ky=''):
    """Luật bls. của chủ (bản 90): email bắt đầu bằng TIEN_TO_GMAIL (không phân biệt hoa thường) và, khi máy chủ đã đăng ký Gmail cho bàn,
    trùng Gmail đó (so theo gmail_rut_gon). Không so phần sau tiền tố với tên bàn. Tiền tố chỉ đặt ở một chỗ: TIEN_TO_GMAIL.
    B55: trùng Gmail máy chủ đăng ký cho bàn thì nhận cả khi không có tiền tố (Gmail ngoại lệ của chủ, chỉ máy chủ đăng ký được)."""
    e = str(email or '').strip()
    if len(e) > 254 or not _EMAIL.fullmatch(e):
        return False
    if dang_ky:
        return gmail_rut_gon(e) == gmail_rut_gon(dang_ky)
    return e.lower().startswith(TIEN_TO_GMAIL)


NHAT_KY_DOC = 8 * 1024 * 1024        # mỗi tệp nhật ký Drive chỉ đọc phần cuối này
NHAT_KY_TONG = 48 * 1024 * 1024      # cả thư mục Logs mỗi lượt đọc tối đa chừng này, tệp mới trước
CSDL_TOI_DA = 256 * 1024 * 1024      # cơ sở dữ liệu bị khoá thì chép ra bản tạm để đọc, chỉ khi nhỏ hơn mức này
_EMAIL_CUOI = re.compile(rb'([A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9.\-]{1,190}\.[A-Za-z]{2,24})\s*$')
_EMAIL_B = re.compile(rb'[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9.\-]{1,190}\.[A-Za-z]{2,24}')


def _email_truoc(chu, so):
    """Email đứng ngay trước "(<số>)" cuối cùng trong chu (bytes), như dòng "authorized as <email> (<số>)" của nhật ký Drive; '' khi không có."""
    mau, i = b'(' + so.encode('ascii') + b')', len(chu)
    while True:
        i = chu.rfind(mau, 0, i)
        if i < 0:
            return ''
        m = _EMAIL_CUOI.search(chu, max(0, i - 300), i)
        if m:
            return m.group(1).decode('ascii', 'replace')


def _email_nhat_ky(nk, ra, cd):
    """Điền email còn thiếu trong ra từ mọi tệp drive_fs*.txt dưới Logs (cả thư mục con, tệp đã xoay vòng), tệp mới trước: Drive chạy lâu thì
    dòng đăng nhập đã trôi khỏi các tệp mới nhất (sửa gấp bản 90)."""
    tep = []
    for d, _, fs in os.walk(nk):
        for f in fs:
            if f.lower().startswith('drive_fs') and f.lower().endswith('.txt'):
                try:
                    tep.append((os.path.getmtime(os.path.join(d, f)), os.path.join(d, f)))
                except OSError:
                    pass
    cd['nhat_ky_tep'] = len(tep)
    con, doc = NHAT_KY_TONG, 0
    for _, p in sorted(tep, reverse=True):
        thieu = [s for s, e in ra.items() if not e]
        if not thieu or con <= 0:
            break
        try:
            with open(p, 'rb') as f:
                n = min(NHAT_KY_DOC, con)
                f.seek(max(0, os.path.getsize(p) - n))
                chu = f.read(n)
        except OSError:
            continue
        con, doc = con - len(chu), doc + 1
        for s in thieu:
            e = _email_truoc(chu, s)
            if e:
                ra[s] = e
                cd['nguon'][s] = 'nhat-ky'
    cd['nhat_ky_da_doc'] = doc


def _doc_properties(p):
    """Giá trị các khoá driveway_account, account trong bảng properties của metadata_sqlite_db (chỉ đọc). Bị khoá thì đọc bản chép tạm."""
    import shutil
    import sqlite3
    import urllib.parse

    def doc(q):
        c = sqlite3.connect('file:%s?mode=ro' % urllib.parse.quote(q.replace('\\', '/'), safe='/:'), uri=True, timeout=1)
        try:
            return [r[0] for r in c.execute("SELECT value FROM properties WHERE property IN ('driveway_account', 'account')")], 'doc'
        finally:
            c.close()
    try:
        return doc(p)
    except sqlite3.Error:
        pass
    if os.path.getsize(p) > CSDL_TOI_DA:
        return [], 'khoa-qua-lon'
    tam = tempfile.mkdtemp(prefix='drivefs-')
    try:
        q = os.path.join(tam, 'csdl')
        shutil.copyfile(p, q)
        if os.path.isfile(p + '-wal'):
            shutil.copyfile(p + '-wal', q + '-wal')
        return doc(q)[0], 'ban-sao'
    finally:
        shutil.rmtree(tam, True)


def _email_pb(v):
    """Email trong một giá trị của properties (bytes): cả giá trị là một email, hay một trường protobuf có byte độ dài đứng ngay trước và
    đúng bằng độ dài email. Không dò chuỗi tự do: byte thẻ của trường kế tiếp có thể là chữ ('z' = trường 15), ra '...@gmail.comz' (bản 94).
    shortcut: chỉ đọc độ dài một byte (< 128), email dài hơn thì bỏ qua; gặp tài khoản như vậy thì đọc varint đủ."""
    if _EMAIL_B.fullmatch(v.strip()):
        return v.strip().decode('ascii')
    for i in range(len(v) - 1):
        n = v[i]
        if 6 <= n < 128 and i + 1 + n <= len(v) and _EMAIL_B.fullmatch(v, i + 1, i + 1 + n):
            return v[i + 1:i + 1 + n].decode('ascii')
    return ''


def _email_csdl(goc, ra, cd):
    """Điền email còn thiếu từ <goc>/<số>/metadata_sqlite_db, bảng properties, khoá driveway_account (rồi account): giá trị là protobuf của
    tài khoản; chỉ dò chuỗi email trong đó, không giải gì khác."""
    for s in [s for s, e in ra.items() if not e]:
        p = os.path.join(goc, s, 'metadata_sqlite_db')
        if not os.path.isfile(p):
            cd['csdl'][s] = 'khong-co'
            continue
        try:
            gt, cach = _doc_properties(p)
        except Exception as x:          # sqlite3 thiếu, tệp hỏng, hết chỗ chép: ghi loại lỗi, không ghi nội dung
            cd['csdl'][s] = 'loi:' + type(x).__name__
            continue
        for v in gt:
            e = _email_pb(v if isinstance(v, bytes) else str(v or '').encode('utf-8', 'replace'))
            if e:
                ra[s] = e
                cd['nguon'][s] = 'csdl'
                break
        cd['csdl'][s] = cach + ('' if ra[s] else ':khong-email')


def doc_email_drive(goc, cd=None, biet=None):
    """Các tài khoản đang đăng nhập Google Drive for desktop: {số tài khoản: email, '' khi không nguồn nào còn email của nó}; {} khi chưa
    tài khoản nào. goc: %LOCALAPPDATA%/Google/DriveFS; mỗi tài khoản là một thư mục tên số. Hai nguồn, chỉ đọc: (1) mọi nhật ký
    Logs/**/drive_fs*.txt có dòng "... <email> (<số>)" (cách DriveFS Sleuth dùng); (2) metadata_sqlite_db của từng tài khoản. Chỉ lấy email
    đi cùng số tài khoản, không giữ gì khác. cd (dict, tuỳ chọn): điền chẩn đoán đã thử nguồn nào, thấy gì (không có email, không mã).
    biet: {số: email} đã đọc ở lượt trước (số tài khoản Google không đổi email): khỏi dò lại."""
    cd = {} if cd is None else cd
    cd.update(goc_co=os.path.isdir(goc), nguon={}, csdl={}, nhat_ky_tep=0, nhat_ky_da_doc=0)
    try:
        so = {x for x in os.listdir(goc) if x.isdigit() and os.path.isdir(os.path.join(goc, x))}
    except OSError:
        return {}
    ra = {s: (biet or {}).get(s) or '' for s in so}
    cd['nguon'].update({s: 'nho' for s, e in ra.items() if e})
    if so:
        _email_nhat_ky(os.path.join(goc, 'Logs'), ra, cd)
        _email_csdl(goc, ra, cd)
    return ra


def _co_gmail(cau, gmail, buoc):
    """Lời bước buoc nêu đúng Gmail của bàn (contracts/ban-viec-gmail.md mục 4); chưa có Gmail thì giữ lời cũ."""
    if not gmail:
        return cau
    if buoc == 'cho-dang-nhap':
        return 'Đăng nhập Google Drive: bấm Đăng nhập bằng trình duyệt rồi đăng nhập %s.' % gmail
    if buoc in ('cho-loi-tat', 'chua-thay', 'ngoai-goc'):
        cau = cau.replace('Gmail công ty cấp', gmail)
        return cau + CHO_CHIA_SE % gmail if buoc == 'chua-thay' else cau
    return cau


# ---------------------------------------------------------------- tải và kiểm chữ ký (research R1, R2)

class ChiHttps(urllib.request.HTTPRedirectHandler):
    """Chỉ theo chuyển hướng sang https://, tối đa 5 lần; sang http:// hay giao thức khác là tải hỏng."""
    max_redirections = 5

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not str(newurl).startswith('https://'):
            raise LoiTai('chuyển hướng không an toàn')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def tai_https(url, dich, het_gio=TAI_HAN, toi_da=TAI_TOI_DA):
    """Tải url (chỉ https, kiểm chứng chỉ và tên máy) vào tệp dich. Hỏng thì xoá phần đã tải và nêu LoiTai."""
    if not str(url).startswith('https://'):
        raise LoiTai('địa chỉ không phải https')
    han = time.monotonic() + het_gio
    mo = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl.create_default_context()), ChiHttps())
    try:
        with mo.open(urllib.request.Request(url, headers={'User-Agent': 'BanViec'}), timeout=60) as r, open(dich, 'wb') as f:
            if not str(r.geturl()).startswith('https://'):
                raise LoiTai('chuyển hướng không an toàn')
            n = 0
            while True:
                b = r.read(1 << 20)
                if not b:
                    break
                n += len(b)
                if n > toi_da:
                    raise LoiTai('bộ cài quá cỡ')
                if time.monotonic() > han:
                    raise LoiTai('tải quá giờ')
                f.write(b)
        if not n:
            raise LoiTai('tệp tải về trống')
    except LoiTai:
        _xoa(dich)
        raise
    except Exception as e:
        _xoa(dich)
        raise LoiTai(type(e).__name__)


def tach_ten(dn):
    """Các thành phần (khoá, giá trị) của một tên phân biệt X.500 như .NET in ra (CN=..., O="a, b", C=US): dấu phẩy trong ngoặc kép
    không tách, "" trong ngoặc kép là một dấu ngoặc kép, \\ thoát một ký tự. None khi ngoặc kép không đóng."""
    ra, cur, q, i = [], [], False, 0
    while i < len(dn):
        c = dn[i]
        if q:
            if c == '"' and dn[i + 1:i + 2] == '"':
                cur.append('"')
                i += 1
            elif c == '"':
                q = False
            else:
                cur.append(c)
        elif c == '"':
            q = True
        elif c == '\\' and i + 1 < len(dn):
            cur.append(dn[i + 1])
            i += 1
        elif c == ',':
            ra.append(''.join(cur))
            cur = []
        else:
            cur.append(c)
        i += 1
    if q:
        return None
    ra.append(''.join(cur))
    return [(k.strip().upper(), v.strip()) for k, _, v in (x.partition('=') for x in ra)]


def danh_gia_ky(ra, to_chuc='Google LLC'):
    """Kết quả kiểm chữ ký (JSON {"s": Status, "n": Subject}) đạt khi Status là Valid và tổ chức (O) của người ký là đúng một
    giá trị to_chuc (Google LLC cho Drive, Anthropic, PBC cho Claude Code). Subject tách có xét ngoặc kép: tên chung chứa chuỗi ", O=Google LLC," không lừa được (review vòng 1 NS9)."""
    try:
        j = json.loads(str(ra).strip().splitlines()[-1])
    except (ValueError, IndexError):
        return False
    if not isinstance(j, dict) or j.get('s') != 'Valid' or not isinstance(j.get('n'), str):
        return False
    tp = tach_ten(j['n'])
    return tp is not None and [v for k, v in tp if k == 'O'] == [to_chuc]


def _xoa(p):
    try:
        os.remove(p)
    except OSError:
        pass


def la_diem_noi(p):
    """p là điểm nối (junction, symlink, mọi reparse point) hay không xem được: đường dẫn qua nó có thể bị đổi đích bất cứ lúc nào.
    Chưa có thì không phải."""
    try:
        st = os.lstat(p)
    except FileNotFoundError:
        return False
    except OSError:
        return True
    return os.path.islink(p) or bool(getattr(st, 'st_file_attributes', 0) & 0x400)     # FILE_ATTRIBUTE_REPARSE_POINT


def bo_tien_to(p):
    """Bỏ tiền tố \\\\?\\ (và \\\\?\\UNC\\) mà GetFinalPathNameByHandleW trả về."""
    p = str(p or '')
    if p.startswith('\\\\?\\UNC\\'):
        return '\\\\' + p[8:]
    return p[4:] if p.startswith('\\\\?\\') else p


def cung_duong(a, b):
    return bool(a) and bool(b) and os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def _co_han(ham, han):
    """Chạy ham() trong luồng phụ, chờ tối đa han giây: (True, kết quả) hay (False, None) khi quá hạn hoặc lỗi."""
    kq = []

    def chay():
        try:
            kq.append(ham())
        except Exception:
            pass
    th = threading.Thread(target=chay, daemon=True)
    th.start()
    th.join(han)
    return (True, kq[0]) if kq else (False, None)


_la_thu_muc = os.path.isdir        # kiểm thử thay được để giả ổ treo


def _loai(p):
    """Một lần đọc loại mục (spec 021 data-model mục 0): 'thu-muc', 'tep', '' (loại khác) hay None (không có). Lỗi khác "không có"
    (từ chối truy cập, I/O) nêu ra để lượt dò thành chưa kiểm được: không dùng isfile/isdir vì chúng trả False cả khi lỗi."""
    try:
        m = os.stat(p).st_mode
    except (FileNotFoundError, NotADirectoryError):
        return None
    except OSError as e:
        if getattr(e, 'winerror', None) in KHONG_QUYEN:      # B69: chỉ lỗi thiếu quyền của ổ Drive; lỗi khác vẫn là chưa kiểm được (R-B20-2 mục 5)
            return _loai_liet_ke(p, e)
        raise
    return 'thu-muc' if stat.S_ISDIR(m) else 'tep' if stat.S_ISREG(m) else ''


KHONG_QUYEN = (1314,)                       # ERROR_PRIVILEGE_NOT_HELD: máy sếp bản 116, os.stat trên G:\.shortcut-targets-by-id\<mã>
DU_PHONG = collections.deque(maxlen=10)     # B69: lần os.stat bị từ chối mà liệt kê thư mục cha đọc được (cho chẩn đoán), không đường dẫn


def _loai_cha(p):
    """B69: loại mục p hỏi qua liệt kê thư mục cha (FindFirstFileW: chỉ đọc tên và thuộc tính, không mở chính mục, không đi theo điểm nối).
    None khi cha đọc được mà không có tên đó. Lỗi đọc cha thì nêu ra."""
    cha, ten = os.path.split(os.path.normpath(p))
    c = _chuan(ten)
    with os.scandir(cha) as it:
        x = next((x for x in it if _chuan(x.name) == c), None)
        a = x.stat(follow_symlinks=False) if x is not None else None     # Windows: thuộc tính có sẵn từ lần liệt kê
    if a is None:
        return None
    if getattr(a, 'st_file_attributes', 0) & 0x10 or stat.S_ISDIR(a.st_mode):      # FILE_ATTRIBUTE_DIRECTORY, cả khi là điểm nối
        return 'thu-muc'
    return 'tep' if stat.S_ISREG(a.st_mode) else ''


def _loai_liet_ke(p, e):
    """B69 (máy sếp bản 116: WinError 1314 trên ổ Google Drive): os.stat mở chính mục bằng CreateFileW và bị ổ Drive từ chối; hỏi lại qua
    _loai_cha. Đọc được thì ghi một dòng vào DU_PHONG cho chẩn đoán. Cha cũng lỗi thì nêu lỗi gốc, lời gọi đã hỏng ở e.goi ('stat+scandir')."""
    if not getattr(e, 'buoc', ''):
        e.buoc = 'theo-ma' if LOI_TAT_ID in p else 'khac'
    try:
        kq = _loai_cha(p)
    except (FileNotFoundError, NotADirectoryError):
        kq = None
    except OSError:
        e.goi = 'stat+scandir'
        raise e
    DU_PHONG.append(mo_ta_loi(e, 'stat') + '>scandir-ok')
    return kq


def _co_muc(cho, ten):
    """Ở thư mục cho có mục của bàn: tệp <tên>.lnk hay thư mục <tên>\\1_DangLam (hai dạng lối tắt Drive, spec 021 research R1).
    Chỉ hỏi hai đường ghép từ tên đã kiểm luật, mỗi đường một lần đọc: không liệt kê, không mở tệp, không đọc đích lối tắt."""
    return _loai(os.path.join(cho, ten + '.lnk')) == 'tep' or _loai(os.path.join(cho, ten, NGAN[0])) == 'thu-muc'


def _do_lap(duong, ten):
    """Lối tắt lặp (spec 021 data-model mục 2): mục của bàn nằm ngay trong thư mục bàn hay một ngăn. Tối đa 8 đường, dừng ở khớp đầu."""
    return any(_co_muc(os.path.join(duong, *x), ten) for x in ((),) + tuple((n,) for n in NGAN))


def _chuan(t):
    """B63: so tên thư mục theo NFC, không phân hoa thường: Drive tiếng Việt có thể đặt "Drive của tôi" ở dạng tổ hợp (NFD)."""
    return unicodedata.normalize('NFC', str(t)).casefold().strip()


def _ten_that(cha, ten):
    """Tên thật trên đĩa của mục ten trong cha: chính ten nếu có, không thì mục cùng tên khi so theo _chuan (chỉ xem tên), không thấy thì ten."""
    if os.path.lexists(os.path.join(cha, ten)):
        return ten
    try:
        ds = os.listdir(cha)
    except OSError:
        return ten
    c = _chuan(ten)
    return next((x for x in ds if _chuan(x) == c), ten)


def _ten_md(goc):
    """B63: tên các thư mục My Drive / Drive của tôi ngay dưới gốc, kể cả khi tên trên đĩa khác dạng Unicode hay hoa thường. Không lỗi."""
    ra = [x for x in MY_DRIVE if _la_thu_muc(os.path.join(goc, x))]
    if ra:
        return ra
    try:
        ds = os.listdir(goc)
    except OSError:
        return []
    md = {_chuan(x) for x in MY_DRIVE + MY_DRIVE_KHAC}
    ra = [x for x in ds if _chuan(x) in md and _la_thu_muc(os.path.join(goc, x))]
    if ra:
        return ra
    for x in ds:      # B69: isdir nuốt lỗi; hỏi lại bằng _loai, chỉ lỗi thiếu quyền (1314) mới được đọc qua liệt kê thư mục cha
        try:
            if _chuan(x) in md and _loai(os.path.join(goc, x)) == 'thu-muc':
                ra.append(x)
        except OSError:
            pass
    return ra


def _o_goc(goc, ten):
    """Gốc "Drive của tôi" của ổ goc có mục của bàn (spec 021 data-model mục 1). Lỗi đọc nêu ra (o_goc chưa biết)."""
    return any(_co_muc(os.path.join(goc, x), ten) for x in MY_DRIVE + tuple(_ten_md(goc)) if _loai(os.path.join(goc, x)) == 'thu-muc')


def _co_md(goc):
    """Gốc có thư mục My Drive (hay Drive của tôi theo ngôn ngữ) ngay dưới."""
    return any(_loai(os.path.join(goc, x)) == 'thu-muc' for x in MY_DRIVE + tuple(_ten_md(goc)))


VUNG_DRIVE = MY_DRIVE +(LOI_TAT_ID, 'Shared drives', 'Bộ nhớ dùng chung', 'Other computers', 'Máy tính khác')
# tên tiếng Việt của Shared drives và Other computers: CHƯA XÁC MINH trên máy thật


def _trong_drive(dt, goc_o):
    """Đường thật của thư mục dt nằm trong vùng Drive của một gốc ứng viên có My Drive hay Drive của tôi ngay dưới (spec 021 data-model
    mục 5, điều phối B20): gốc là gốc ổ (G:\\) thì cả ổ; gốc là thư mục (chế độ gương ở thư mục người dùng, điểm gắn là thư mục) thì chỉ
    các thư mục con biết của Drive (VUNG_DRIVE), để Desktop cạnh My Drive vẫn có lối tắt như bản trước. My Drive ở gốc đọc chặt (mục 0):
    gốc lỗi đọc thì cả gốc đó là vùng Drive, nên chỉ chặn khi Desktop nằm dưới chính nó (ổ khác không đọc được, như ổ khoá BitLocker,
    không chặn; review-gop-v2 PHẢI SỬA 1). Phía Desktop (ổ máy) realpath chặt: lỗi thì nêu ra (chưa xác nhận). Phía Drive realpath không
    chặt, lỗi thì so bằng đường gốc nguyên (review-gop-v1 NÊN SỬA 2 ý 1); Desktop so cả đường nguyên lẫn đường thật."""
    that = {os.path.normcase(os.path.abspath(dt)), os.path.normcase(os.path.realpath(dt, strict=True))}
    for g in goc_o:
        try:
            md = tuple(_ten_md(g))
            la = any(_loai(os.path.join(g, x)) == 'thu-muc' for x in MY_DRIVE + md)
        except OSError:          # không đọc được gốc này: coi cả gốc là vùng Drive
            la = None
        if la is False:
            continue
        vung = [g] if la is None or os.path.splitdrive(os.path.abspath(g))[1] in (os.sep, '') else [os.path.join(g, x) for x in VUNG_DRIVE + md]
        for v in vung:
            ds = {os.path.normcase(os.path.abspath(v))}
            try:
                ds.add(os.path.normcase(os.path.realpath(v)))
            except OSError:
                pass
            if any(t == x or t.startswith(x.rstrip(os.sep) + os.sep) for t in that for x in ds):
                return True
    return False


def _tim_trong_goc(goc, ma, ten):
    """Một gốc ứng viên: (có phải gốc Drive, thư mục bàn ứng viên hay None, 'ma'/'ten' khi thấy mà chưa đủ ngăn).
    Theo tên thì o_goc luôn True; theo mã thì _nhan_biet dò o_goc trong hạn riêng (treo ở gốc không làm mất ứng viên). Ứng viên giữ cả
    khi chưa có mục ở gốc (spec 021 data-model mục 1). Chỉ xem tên thư mục, không mở tệp nào. Mã và tên đã kiểm luật: ghép chỉ một mức dưới gốc."""
    md = [os.path.join(goc, x) for x in _ten_md(goc)]
    if not md and not any(_la_thu_muc(os.path.join(goc, x)) for x in DAU_GOC):     # B68: chưa có My Drive mà có dấu Drive vẫn là gốc Drive
        return False, None, ''
    thieu = ''
    loi = None
    d = os.path.join(goc, LOI_TAT_ID, ma)
    # gốc đã có My Drive thì đọc chặt: lỗi đọc khác "không có" nêu ra, lượt thành chưa kiểm được (R-B20-2 mục 3, review-a-v3)
    try:
        if _loai(d) == 'thu-muc':
            try:
                con = sorted(os.listdir(d))
            except (FileNotFoundError, NotADirectoryError):
                con = []
            except OSError as e:
                e.goi = 'listdir'
                raise
            for x in con:
                duong = os.path.join(d, x)
                if _loai(os.path.join(duong, NGAN[0])) == 'thu-muc':
                    return True, {'goc': goc, 'duong': duong, 'lam': os.path.join(duong, NGAN[0]), 'theo': 'ma'}, ''   # o_goc: _nhan_biet
            if any(_loai(os.path.join(d, x)) == 'thu-muc' for x in con):
                thieu = 'ma'
    except OSError as e:          # B69: lỗi ở đường theo mã không che đường theo tên trong My Drive; không thấy ở đâu thì mới nêu lỗi
        loi = e
        loi.buoc = 'theo-ma'
    for m in md:
        try:
            duong = os.path.join(m, _ten_that(m, ten))
            if _loai(duong) == 'thu-muc':
                if all(_loai(os.path.join(duong, n)) == 'thu-muc' for n in NGAN):
                    return True, {'goc': goc, 'duong': duong, 'lam': os.path.join(duong, NGAN[0]), 'theo': 'ten', 'o_goc': True}, ''
                thieu = thieu or 'ten'
        except OSError as e:
            if loi is None:
                loi = e
                loi.buoc = 'theo-ten'
    if loi is not None:
        raise loi
    return True, None, thieu


def che_do(goc_drive):
    """B63, cho chẩn đoán: 'o-ao' khi My Drive nằm ở gốc một ổ (chế độ stream), 'guong' khi ở một thư mục (chế độ gương), '' khi chưa thấy."""
    if any(os.path.splitdrive(g)[1] in (os.sep, '/', '') for g in goc_drive):
        return 'o-ao'
    return 'guong' if goc_drive else ''


def dich_lnk_ban(dich, ma, ten):
    """B68 phần 3: đích một lối tắt .lnk là thư mục bàn khi đường có đúng hai mức .shortcut-targets-by-id\\<mã> của Drive (chỗ Drive
    đặt thư mục được chia sẻ mà người dùng thêm lối tắt), tên cuối trùng tên bàn. Trả ('hop-le', đường), ('chua-mo', đường) khi đúng mã mà
    chưa thấy 1_DangLam (Drive chưa mở được thư mục đó trên máy), ('sai', '') khi trỏ chỗ khác: không nhận thư mục ngoài Drive."""
    p = os.path.normpath(str(dich or ''))
    phan = p.split(os.sep)
    if not ma or not any(_chuan(phan[i]) == _chuan(LOI_TAT_ID) and phan[i + 1] == ma for i in range(len(phan) - 1)) \
            or _chuan(phan[-1]) != _chuan(ten):
        return 'sai', ''
    return ('hop-le' if _loai(os.path.join(p, NGAN[0])) == 'thu-muc' else 'chua-mo'), p


def tim_lnk_ban(cac_md, ma, ten, doc, toi_da=60):
    """B68 phần 3, Drive chế độ Gương: lối tắt tới thư mục được chia sẻ nằm trong My Drive gương thành tệp .lnk trỏ vào ổ ảo của Drive
    (X:\\.shortcut-targets-by-id\\<mã>\\<tên>), không thành thư mục thật. Đọc đích các .lnk ở My Drive và một mức thư mục con (tối đa toi_da
    tệp), nhận theo mã ở đích, tên tệp nào cũng được. doc(p): đích lối tắt. Trả (đường thư mục bàn hay '', [{tep, kq}] cho chẩn đoán,
    lối tắt nằm ngay trong My Drive hay không)."""
    thay, n = [], 0
    for md in cac_md:
        try:
            muc = [(md, x) for x in os.listdir(md)]
            muc += [(os.path.join(md, x), y) for x in os.listdir(md) if _la_thu_muc(os.path.join(md, x))
                    for y in os.listdir(os.path.join(md, x)) if y.lower().endswith('.lnk')]
        except OSError:
            continue
        for d, f in muc:
            if not f.lower().endswith('.lnk') or n >= toi_da:
                continue
            n += 1
            try:
                kq, p = dich_lnk_ban(doc(os.path.join(d, f)), ma, ten)
            except Exception:
                kq, p = 'khong-doc', ''
            if kq != 'sai' or _chuan(f[:-4]) == _chuan(ten):
                thay.append({'tep': f[:80], 'kq': kq})
            if kq == 'hop-le':
                return p, thay, d == md
    return '', thay, False


def mo_ta_loi(e, goi=''):
    """B69: lý do lỗi đọc cụ thể cho chẩn đoán, không đường dẫn: 'OSError/1314@theo-ma:stat+scandir' (loại lỗi, mã lỗi Windows hay errno,
    chỗ lỗi, lời gọi đã hỏng)."""
    so = getattr(e, 'winerror', None) or getattr(e, 'errno', None) or ''
    goi = goi or getattr(e, 'goi', '')
    return ('%s/%s@%s%s' % (type(e).__name__, so, getattr(e, 'buoc', '') or '?', ':' + goi if goi else ''))[:80]


def _tim_goc_drive(goc, ma, ten, loi=None):
    """_tim_trong_goc, mà lỗi đọc thì gốc vẫn là gốc Drive, chưa kiểm được (thieu None; review-gop-v2 NÊN SỬA 1). _tim_trong_goc chỉ nêu
    lỗi sau khi đã thấy My Drive (phép hỏi My Drive ở gốc là isdir, không nêu lỗi), nên gốc Drive ở đây là chắc. loi: danh sách nhận lý do."""
    try:
        return _tim_trong_goc(goc, ma, ten)
    except OSError as e:
        if loi is not None:
            loi.append(mo_ta_loi(e))
        return True, None, None


def la_nhan_drive(nhan):
    """Nhãn ổ là của Google Drive (B63: so không phân hoa thường, chấp nhận nhãn có thêm chữ như "Google Drive (G:)")."""
    return 'google drive' in _chuan(nhan or '')


def _duong_goc(v):
    """Chuỗi cấu hình thành đường gốc: chữ cái ổ (G, G:, G:\\) thành G:\\; đường tuyệt đối giữ nguyên (bỏ tiền tố \\?\\); khác thì ''."""
    v = bo_tien_to(str(v or '').strip().strip('"'))
    if re.match(r'^[A-Za-z]:?\\?$', v):
        return v[0].upper() + ':\\'
    return v if v and os.path.isabs(v) and ':' in v[:3] else ''


def _duong_json(o, ra, sau=0):
    """Mọi chuỗi trong JSON o nằm dưới khoá có chữ path, mount, mirror, root hay folder (B63: không đoán đúng tên khoá của từng bản Drive)."""
    if sau > 8:
        return
    if isinstance(o, dict):
        for k, v in o.items():
            if isinstance(v, str) and re.search(r'path|mount|mirror|root|folder', str(k), re.I):
                ra.append(v)
            else:
                _duong_json(v, ra, sau + 1)
    elif isinstance(o, list):
        for v in o[:50]:
            _duong_json(v, ra, sau + 1)


def _doc_goc_guong(p):
    """root_path, last_seen_absolute_path của bảng roots trong root_preference_sqlite.db (định dạng theo DriveFS Sleuth); chỉ đọc, bị khoá thì
    bản chép tạm. Cột thiếu thì bỏ qua cột đó."""
    import sqlite3
    import shutil
    import urllib.parse

    def doc(q):
        c = sqlite3.connect('file:%s?mode=ro' % urllib.parse.quote(q.replace('\\', '/'), safe='/:'), uri=True, timeout=1)
        try:
            cot = [r[1] for r in c.execute('PRAGMA table_info(roots)')]
            chon = [x for x in ('root_path', 'last_seen_absolute_path') if x in cot]
            if not chon:
                return []
            return [v for r in c.execute('SELECT %s FROM roots LIMIT 50' % ', '.join(chon)) for v in r if isinstance(v, str)]
        finally:
            c.close()
    try:
        return doc(p)
    except sqlite3.Error:
        pass
    if os.path.getsize(p) > CSDL_TOI_DA:
        return []
    tam = tempfile.mkdtemp(prefix='drivefs-')
    try:
        q = os.path.join(tam, 'csdl')
        shutil.copyfile(p, q)
        if os.path.isfile(p + '-wal'):
            shutil.copyfile(p + '-wal', q + '-wal')
        return doc(q)
    finally:
        shutil.rmtree(tam, True)


def goc_cau_hinh(tuy_chon, csdl):
    """B63: gốc ứng viên đọc từ cấu hình thật của Google Drive for desktop: (1) tuy_chon, chuỗi JSON PerAccountPreferences ở
    HKCU\\Software\\Google\\DriveFS (mount_point_path là chữ cái ổ ảo khi chọn ổ khác G:); (2) csdl, root_preference_sqlite.db, bảng roots
    (các thư mục gương). Mỗi đường thêm cả chính nó lẫn thư mục cha (gốc gương có thể chính là thư mục My Drive). Lỗi thì bỏ qua nguồn đó."""
    tho = []
    try:
        _duong_json(json.loads(tuy_chon), tho) if tuy_chon else None
    except (ValueError, TypeError, RecursionError):
        pass
    try:
        if os.path.isfile(csdl):
            tho += _doc_goc_guong(csdl)
    except Exception:
        pass
    ra = []
    for v in tho:
        d = _duong_goc(v)
        if not d:
            continue
        for x in (d, os.path.dirname(d.rstrip('\\/')) if os.path.splitdrive(d)[1].strip('\\/') else ''):
            if x and x not in ra:
                ra.append(x)
    return ra[:20]


# ---------------------------------------------------------------- B68: tự tìm chương trình Google Drive bằng mọi đường (luật chủ 10/12)

def _so_ban(x):
    return tuple(int(p) if p.isdigit() else -1 for p in re.split(r'[.\-]', x))


def ban_lon_nhat(goc):
    """GoogleDriveFS.exe trong goc\\<bản lớn nhất>\\ (cách Drive for desktop cài cạnh launch.bat), hoặc ''."""
    try:
        ds = [x for x in os.listdir(goc) if os.path.isfile(os.path.join(goc, x, DRIVE_EXE))]
    except OSError:
        return ''
    return os.path.join(goc, max(ds, key=_so_ban), DRIVE_EXE) if ds else ''


def exe_tu(p):
    """GoogleDriveFS.exe suy từ một dấu vết: chính tệp exe; tệp khác (launch.bat, uninstall.exe, biểu tượng, đích lối tắt) hay thư mục thì tìm
    exe ngay trong thư mục đó hay thư mục bản lớn nhất bên dưới, rồi ở thư mục cha. Nhận cả dạng registry "C:\\...\\x.exe",0 và "x.exe" --cờ.
    '' khi không thấy."""
    p = str(p or '').strip()
    p = p[1:].split('"', 1)[0] if p.startswith('"') else p.split(',')[0].strip()
    if not p or not os.path.isabs(p):
        return ''
    if os.path.basename(p).lower() == DRIVE_EXE.lower() and os.path.isfile(p):
        return p
    d = p if os.path.isdir(p) else os.path.dirname(p)
    for x in (d, os.path.dirname(d)):
        if os.path.isfile(os.path.join(x, DRIVE_EXE)):
            return os.path.join(x, DRIVE_EXE)
        b = ban_lon_nhat(x)
        if b:
            return b
    return ''


def tim_drive(nguon):
    """GoogleDriveFS.exe theo các nguồn [(tên, hàm trả các dấu vết)] lần lượt, dừng ở nguồn đầu tiên thấy: (đường hay '', [{'nguon', 'thay'}]).
    Nguồn lỗi thì ghi 'loi:<loại>' rồi sang nguồn sau."""
    thu = []
    for ten, ham in nguon:
        try:
            ds = [x for x in (ham() or []) if x][:30]
        except Exception as e:
            thu.append({'nguon': ten, 'thay': 'loi:' + type(e).__name__})
            continue
        p = next((y for y in map(exe_tu, ds) if y), '')
        thu.append({'nguon': ten, 'thay': p})
        if p:
            return p, thu
    return '', thu


def lnk_drive(cac_thu_muc, doc_lnk):
    """Đích các lối tắt .lnk có chữ Google Drive trong tên, trong các thư mục Start Menu\\Programs (tới hai mức thư mục con)."""
    ra = []
    for goc in cac_thu_muc:
        if not goc or not os.path.isdir(goc):
            continue
        for d, con, fs in os.walk(goc):
            if os.path.relpath(d, goc).count(os.sep) >= 1:
                con[:] = []
            for f in fs:
                if f.lower().endswith('.lnk') and 'google drive' in _chuan(f):
                    try:
                        ra.append(doc_lnk(os.path.join(d, f)) or '')
                    except Exception:
                        pass
    return ra


_GO_CAI = r'Software\Microsoft\Windows\CurrentVersion\Uninstall'
_KHOA_DRIVE = ((r'Software\Microsoft\Windows\CurrentVersion\App Paths\GoogleDriveFS.exe', 'app'), (_GO_CAI, 'go'),
               (r'Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall', 'go'), (r'Software\Google\DriveFS', 'drive'))


def reg_drive(mo):
    """Dấu vết Drive trong registry (HKLM rồi HKCU): App Paths của GoogleDriveFS.exe; mục gỡ cài đặt (Uninstall, cả WOW6432Node) tên có chữ
    Google Drive (InstallLocation, DisplayIcon, UninstallString); chuỗi trong Software\\Google\\DriveFS có tên exe hay thư mục cài.
    mo(hive, khoá): ({tên giá trị: giá trị}, [tên khoá con]) hay None. Chỉ đọc."""
    ra = []
    for h in ('HKLM', 'HKCU'):
        for k, loai in _KHOA_DRIVE:
            x = mo(h, k)
            if not x:
                continue
            gt, con = x
            if loai == 'app':
                ra += [gt.get(''), gt.get('Path')]
            elif loai == 'drive':
                ra += [v for v in gt.values() if isinstance(v, str) and ('drive file stream' in v.lower() or DRIVE_EXE.lower() in v.lower())]
            else:
                for c in list(con)[:800]:
                    y = mo(h, k + '\\' + c)
                    if y and 'google drive' in _chuan(y[0].get('DisplayName') or ''):
                        ra += [y[0].get(v) for v in ('InstallLocation', 'DisplayIcon', 'UninstallString')]
    return [str(x) for x in ra if isinstance(x, str) and x]


def pid_tasklist(chu, ten):
    """Số tiến trình của ten trong kết quả tasklist /FO CSV /NH."""
    import csv
    import io
    return [int(d[1]) for d in csv.reader(io.StringIO(chu)) if len(d) >= 2 and d[0].lower() == ten.lower() and d[1].isdigit()]


def tu_chon_hop_le(p, ten, thu_muc=''):
    """B68, lối thoát cuối "Tự chọn thư mục Drive": thư mục người dùng chọn là thư mục bàn khi tên trùng tên thư mục bàn (chọn nhầm một ngăn
    thì lấy thư mục cha), có ngăn 1_DangLam, nằm dưới một thư mục của Google Drive (Drive của tôi, lối tắt, Bộ nhớ dùng chung, Được chia sẻ
    với tôi) và không nằm trong thư mục làm việc của Bàn Việc: file vẫn chỉ đi qua Drive của chính người dùng. Đường thư mục hay ''."""
    p = os.path.normpath(str(p or ''))
    if not p or not os.path.isabs(p):
        return ''
    if os.path.basename(p) in NGAN:
        p = os.path.dirname(p)
    try:
        if _chuan(os.path.basename(p)) != _chuan(ten) or _loai(os.path.join(p, NGAN[0])) != 'thu-muc':
            return ''
    except OSError:
        return ''
    if thu_muc:
        a, b = os.path.normcase(os.path.abspath(p)), os.path.normcase(os.path.abspath(thu_muc)).rstrip(os.sep)
        if a == b or a.startswith(b + os.sep) or b.startswith(a + os.sep):
            return ''
    dau = {_chuan(x) for x in MY_DRIVE + MY_DRIVE_KHAC + DAU_GOC}
    d = p
    while os.path.dirname(d) != d:
        d = os.path.dirname(d)
        if _chuan(os.path.basename(d)) in dau:
            return p
    return ''


def duong_tien_trinh(pid):
    """Đường exe của tiến trình pid (QueryFullProcessImageNameW, quyền hỏi tối thiểu), hay ''."""
    import ctypes
    from ctypes import wintypes
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.OpenProcess.restype = wintypes.HANDLE
    k.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    k.QueryFullProcessImageNameW.argtypes = (wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD))
    k.CloseHandle.argtypes = (wintypes.HANDLE,)
    h = k.OpenProcess(0x1000, False, pid)            # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return ''
    try:
        b, n = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
        return b.value if k.QueryFullProcessImageNameW(h, 0, b, ctypes.byref(n)) else ''
    finally:
        k.CloseHandle(h)


# ---------------------------------------------------------------- máy Windows thật (research R0–R5)

def thu_muc_he_thong():
    """Thư mục hệ thống của Windows lấy bằng GetSystemDirectoryW (không tin biến môi trường)."""
    import ctypes
    b = ctypes.create_unicode_buffer(520)
    n = ctypes.WinDLL('kernel32').GetSystemDirectoryW(b, 520)
    if not n or n >= 520:
        raise OSError('không lấy được thư mục hệ thống')
    return b.value


def duong_he_thong(ten):
    """Đường dẫn tuyệt đối của powershell.exe hay tasklist.exe trong thư mục hệ thống: Windows không tìm tệp trùng tên ở chỗ khác trước."""
    return os.path.join(thu_muc_he_thong(), *{'powershell': ('WindowsPowerShell', 'v1.0', 'powershell.exe'), 'tasklist': ('tasklist.exe',)}[ten])


LENH_KY = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8; $s=Get-AuthenticodeSignature -LiteralPath $env:BV_TEP; "
           "@{s=[string]$s.Status; n=[string]$s.SignerCertificate.Subject} | ConvertTo-Json -Compress")


class TayCam:
    """Tay cầm CreateFileW chỉ quyền đọc, chỉ chia sẻ đọc: trong lúc giữ, chương trình khác không ghi, xoá, đổi tên hay thay được tệp."""

    def __init__(self, p):
        import ctypes
        from ctypes import wintypes
        self._c, self._w = ctypes, wintypes
        k = self._k = ctypes.WinDLL('kernel32', use_last_error=True)
        k.CreateFileW.restype = wintypes.HANDLE
        k.CreateFileW.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
        k.ReadFile.argtypes = (wintypes.HANDLE, wintypes.LPVOID, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), wintypes.LPVOID)
        k.SetFilePointerEx.argtypes = (wintypes.HANDLE, ctypes.c_longlong, wintypes.LPVOID, wintypes.DWORD)
        k.CloseHandle.argtypes = (wintypes.HANDLE,)
        h = k.CreateFileW(p, 0x80000000, 0x1, None, 3, 0x80, None)      # GENERIC_READ, FILE_SHARE_READ, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL
        if not h or h == wintypes.HANDLE(-1).value:
            raise OSError(ctypes.get_last_error(), 'không giữ được tệp')
        self.h = h

    def bam(self):
        """SHA-256 của tệp, đọc qua chính tay cầm này."""
        c, w, k = self._c, self._w, self._k
        if not k.SetFilePointerEx(self.h, 0, None, 0):
            raise OSError(c.get_last_error(), 'không đọc được tệp')
        s, b, n = hashlib.sha256(), c.create_string_buffer(1 << 20), w.DWORD(0)
        while True:
            if not k.ReadFile(self.h, b, len(b), c.byref(n), None):
                raise OSError(c.get_last_error(), 'không đọc được tệp')
            if not n.value:
                return s.hexdigest()
            s.update(b.raw[:n.value])

    def duong(self):
        """Đường dẫn cuối của chính tệp tay cầm này đang giữ (GetFinalPathNameByHandleW): điểm nối đổi đích sau lúc mở cũng không đổi được nó."""
        c, w, k = self._c, self._w, self._k
        k.GetFinalPathNameByHandleW.argtypes = (w.HANDLE, w.LPWSTR, w.DWORD, w.DWORD)
        n = 1024
        while True:
            b = c.create_unicode_buffer(n)
            r = k.GetFinalPathNameByHandleW(self.h, b, n, 0)        # FILE_NAME_NORMALIZED, VOLUME_NAME_DOS
            if not r:
                raise OSError(c.get_last_error(), 'không lấy được đường dẫn của tệp')
            if r < n:
                return b.value
            n = r + 1

    def dong(self):
        if self.h:
            self._k.CloseHandle(self.h)
            self.h = None


class MayWindows:
    """Các việc đụng máy Windows thật. Không cần quyền quản trị để nhận biết; chỉ bộ cài chạy qua hộp UAC của chính người dùng."""
    _AN = 0x08000000                     # CREATE_NO_WINDOW

    def tai(self, url, dich, het_gio, toi_da):
        tai_https(url, dich, het_gio, toi_da)

    def khoa_tep(self, p):
        return TayCam(p)

    def chu_ky(self, p):
        """(Status, Subject) theo Get-AuthenticodeSignature. Lệnh cố định; đường dẫn đi qua biến môi trường BV_TEP, không ghép vào lệnh."""
        r = subprocess.run([duong_he_thong('powershell'), '-NoProfile', '-NonInteractive', '-Command', LENH_KY], env=dict(os.environ, BV_TEP=p),
                           capture_output=True, timeout=KY_HAN, creationflags=self._AN)
        if r.returncode:
            return '', ''
        try:
            j = json.loads(r.stdout.decode('utf-8', 'replace').strip().splitlines()[-1])
        except (ValueError, IndexError):
            return '', ''
        return (str(j.get('s') or ''), str(j.get('n') or '')) if isinstance(j, dict) else ('', '')

    def ky(self, p):
        try:
            s, n = self.chu_ky(p)
        except Exception:
            return False
        return danh_gia_ky(json.dumps({'s': s, 'n': n}))

    def chay_quyen(self, p, tham_so, het_gio, khi_chay=None):
        """Chạy p với quyền quản trị qua hộp UAC (ShellExecuteExW, runas) rồi chờ nó thoát. Mã thoát; 1223 khi người dùng bấm Không; None khi quá giờ."""
        import ctypes
        from ctypes import wintypes

        class SEI(ctypes.Structure):
            _fields_ = [('cbSize', wintypes.DWORD), ('fMask', ctypes.c_ulong), ('hwnd', wintypes.HWND), ('lpVerb', wintypes.LPCWSTR),
                        ('lpFile', wintypes.LPCWSTR), ('lpParameters', wintypes.LPCWSTR), ('lpDirectory', wintypes.LPCWSTR), ('nShow', ctypes.c_int),
                        ('hInstApp', wintypes.HINSTANCE), ('lpIDList', wintypes.LPVOID), ('lpClass', wintypes.LPCWSTR), ('hkeyClass', wintypes.HKEY),
                        ('dwHotKey', wintypes.DWORD), ('hIconOrMonitor', wintypes.HANDLE), ('hProcess', wintypes.HANDLE)]
        s32 = ctypes.WinDLL('shell32', use_last_error=True)
        k = ctypes.WinDLL('kernel32', use_last_error=True)
        k.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
        k.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
        k.CloseHandle.argtypes = (wintypes.HANDLE,)
        e = SEI(cbSize=ctypes.sizeof(SEI), fMask=0x40 | 0x100, lpVerb='runas', lpFile=p, lpParameters=' '.join(tham_so), nShow=1)  # NOCLOSEPROCESS, NOASYNC
        if not s32.ShellExecuteExW(ctypes.byref(e)):
            return ctypes.get_last_error() or 1223
        if not e.hProcess:
            return 0
        try:
            if khi_chay:
                khi_chay()
            if k.WaitForSingleObject(e.hProcess, int(het_gio * 1000)) != 0:
                return None
            ma = wintypes.DWORD(0)
            k.GetExitCodeProcess(e.hProcess, ctypes.byref(ma))
            return int(ma.value)
        finally:
            k.CloseHandle(e.hProcess)

    def dang_chay(self, ten):
        try:
            r = subprocess.run([duong_he_thong('tasklist'), '/FI', 'IMAGENAME eq %s' % ten, '/FO', 'CSV', '/NH'], capture_output=True, timeout=15,
                               creationflags=self._AN)
        except Exception:
            return False
        return ('"%s"' % ten.lower()) in r.stdout.decode('mbcs', 'replace').lower()

    def ban_cai(self):
        """B68: GoogleDriveFS.exe tìm bằng mọi đường, theo thứ tự: tiến trình đang chạy; Program Files (cả x86) và LOCALAPPDATA; lối tắt
        Google Drive trong Start Menu (của máy và của người dùng); registry (App Paths, Uninstall, Software\\Google\\DriveFS). Đường đã thấy
        nhớ trong bộ nhớ, tệp còn thì khỏi dò lại. Nguồn đã thử và thấy gì để ở self.tim_cai cho chẩn đoán. '' khi máy thật sự không có."""
        nho = getattr(self, '_exe', '')
        if nho and os.path.isfile(nho):
            self.tim_cai = [{'nguon': 'nho', 'thay': nho}]
            return nho
        e = os.environ.get
        pf = [e('ProgramW6432'), e('ProgramFiles'), e('ProgramFiles(x86)'), r'C:\Program Files', r'C:\Program Files (x86)']
        cho = [os.path.join(x, 'Google', 'Drive File Stream') for x in pf if x]
        cho += [os.path.join(e('LOCALAPPDATA') or '', x, 'Google', 'Drive File Stream') for x in ('', 'Programs')]
        sm = [os.path.join(e('ProgramData') or r'C:\ProgramData', 'Microsoft', 'Windows', 'Start Menu', 'Programs'),
              os.path.join(e('APPDATA') or '', 'Microsoft', 'Windows', 'Start Menu', 'Programs')]
        self._exe, self.tim_cai = tim_drive([('tien-trinh', self.exe_chay), ('cai-dat', lambda: list(dict.fromkeys(cho))),
                                             ('start-menu', lambda: lnk_drive(sm, self.doc_loi_tat)), ('registry', lambda: reg_drive(self._mo_reg))])
        return self._exe

    def exe_chay(self):
        """Đường exe của các tiến trình GoogleDriveFS.exe đang chạy (tasklist lấy số tiến trình, QueryFullProcessImageNameW lấy đường)."""
        r = subprocess.run([duong_he_thong('tasklist'), '/FI', 'IMAGENAME eq %s' % DRIVE_EXE, '/FO', 'CSV', '/NH'], capture_output=True, timeout=15,
                           creationflags=self._AN)
        return [duong_tien_trinh(p) for p in pid_tasklist(r.stdout.decode('mbcs', 'replace'), DRIVE_EXE)[:5]]

    @staticmethod
    def _mo_reg(h, k):
        """({tên giá trị: giá trị}, [tên khoá con]) của một khoá registry, chỉ đọc; None khi không có."""
        import winreg
        try:
            with winreg.OpenKey({'HKLM': winreg.HKEY_LOCAL_MACHINE, 'HKCU': winreg.HKEY_CURRENT_USER}[h], k) as x:
                n_con, n_gt, _ = winreg.QueryInfoKey(x)
                gt = {}
                for i in range(min(n_gt, 200)):
                    t, v, _ = winreg.EnumValue(x, i)
                    gt[t] = v
                return gt, [winreg.EnumKey(x, i) for i in range(min(n_con, 1000))]
        except OSError:
            return None

    def chon_thu_muc(self, tieu_de):
        """Hộp chọn thư mục chuẩn của Windows (dùng lại khoi_dong.chon_thu_muc); '' khi người dùng bỏ."""
        import khoi_dong
        return khoi_dong.chon_thu_muc(tieu_de)

    def chan_doan_may(self):
        """B68: những gì máy đang có cho chẩn đoán Drive: user Windows đang chạy Bàn Việc, chỗ đã tìm chương trình Drive, thư mục DriveFS và
        số thư mục tài khoản, các ổ (loại, nhãn), điểm gắn trong registry và gốc đọc từ cấu hình Drive. Không email, không mã."""
        df = os.path.join(os.environ.get('LOCALAPPDATA') or '', 'Google', 'DriveFS')
        try:
            so_tk = sum(1 for x in os.listdir(df) if x.isdigit())
        except OSError:
            so_tk = -1
        try:      # B69: Bàn Việc chạy nâng quyền (user Administrator có sẵn luôn chạy nâng quyền) có thể bị ổ Drive của phiên từ chối
            nang = bool(__import__('ctypes').windll.shell32.IsUserAnAdmin())
        except Exception:
            nang = None
        return {'user_windows': (os.environ.get('USERNAME') or '')[:64], 'nang_quyen': nang, 'tim_cai': list(getattr(self, 'tim_cai', []))[:8],
                'drivefs': os.path.isdir(df), 'so_thu_muc_tai_khoan': so_tk, 'o': list(getattr(self, 'ds_o', []))[:26],
                'dang_ky': list(getattr(self, 'dang_ky', []))[:6], 'cau_hinh_goc': list(getattr(self, 'cau_hinh_goc', []))[:10]}

    def email_drive(self):
        cd = {}
        ra = doc_email_drive(os.path.join(os.environ.get('LOCALAPPDATA') or '', 'Google', 'DriveFS'), cd, getattr(self, '_email_biet', None))
        self.chan_doan, self._email_biet = cd, {s: e for s, e in ra.items() if e}     # chỉ trong bộ nhớ
        return ra

    def goc_o(self):
        """Gốc ứng viên (B63: kèm nguồn ở self.nguon_goc cho chẩn đoán): chữ cái ổ (bỏ CD; ổ rời, ổ mạng chỉ khi nhãn có chữ Google Drive),
        DefaultMountPoint ở ba khoá registry, đường trong PerAccountPreferences, gốc gương trong root_preference_sqlite.db, thư mục người dùng."""
        import ctypes
        k = ctypes.WinDLL('kernel32')
        ra, ng = [], {}

        def them(p, n):
            if p and p not in ra:
                ra.append(p)
                ng[p] = n
        mat = k.GetLogicalDrives()
        ds_o = []                         # B68: mọi ổ, loại và nhãn, cho chẩn đoán
        for i in range(26):
            if not mat >> i & 1:
                continue
            o = '%s:\\' % chr(65 + i)
            loai = k.GetDriveTypeW(o)
            xong, nhan = (True, '') if loai == 5 else _co_han(lambda o=o: self._nhan_o(o), HAN_GOC)
            ds_o.append({'o': o, 'loai': loai, 'nhan': (nhan or '')[:40] if xong else '?'})
            if loai == 5:
                continue
            if loai in (2, 4) and (not xong or not la_nhan_drive(nhan)):   # ổ rời, ổ mạng: chỉ khi nhãn là của Google Drive (ổ ảo của Drive có máy báo là ổ rời)
                continue
            them(o, 'o-drive' if xong and la_nhan_drive(nhan) else 'o')     # 'o-drive': nhãn Google Drive, là gốc Drive cả khi chưa thấy My Drive
        self.ds_o = ds_o
        self.dang_ky = self._mount()
        for p in self.dang_ky:
            them(p, 'dang-ky')
        df = os.path.join(os.environ.get('LOCALAPPDATA') or '', 'Google', 'DriveFS')
        self.cau_hinh_goc = goc_cau_hinh(self._tuy_chon(), os.path.join(df, 'root_preference_sqlite.db'))
        for p in self.cau_hinh_goc:
            them(p, 'cau-hinh')
        h = os.environ.get('USERPROFILE')
        them(h, 'nguoi-dung')
        self.nguon_goc = ng
        return ra

    @staticmethod
    def _tuy_chon():
        """Giá trị PerAccountPreferences (chuỗi JSON) ở HKCU\\Software\\Google\\DriveFS, hay ''."""
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Google\DriveFS') as h:
                return str(winreg.QueryValueEx(h, 'PerAccountPreferences')[0] or '')
        except OSError:
            return ''

    @staticmethod
    def _nhan_o(o):
        import ctypes
        b = ctypes.create_unicode_buffer(261)
        return b.value if ctypes.WinDLL('kernel32').GetVolumeInformationW(o, b, 261, None, None, None, None, 0) else ''

    @staticmethod
    def _mount():
        import winreg
        ra = []
        for goc, k in ((winreg.HKEY_CURRENT_USER, r'Software\Google\DriveFS'), (winreg.HKEY_LOCAL_MACHINE, r'Software\Google\DriveFS'),
                       (winreg.HKEY_LOCAL_MACHINE, r'Software\Policies\Google\DriveFS')):
            try:
                with winreg.OpenKey(goc, k) as h:
                    v = str(winreg.QueryValueEx(h, 'DefaultMountPoint')[0] or '').strip()
            except OSError:
                continue
            v = _duong_goc(v)
            if v:
                ra.append(v)
        return ra

    def mo_web(self, url):
        webbrowser.open(url)

    def mo_thu_muc(self, p):
        os.startfile(p)

    def mo_drive(self, p):
        subprocess.Popen([p], close_fds=True, creationflags=0x00000008)   # DETACHED_PROCESS: Drive for desktop chạy tiếp khi Bàn Việc tắt

    def desktop(self):
        import ngoai
        return ngoai._thu_muc_windows(ngoai.NGUON[0][1])

    def viet_loi_tat(self, p, dich):
        """Lối tắt Windows p mở thư mục dich: dùng lại hàm viết lối tắt của hop_gui (IShellLinkW, chữ Unicode)."""
        import hop_gui
        hop_gui.lnk(p, dich)

    def doc_loi_tat(self, p):
        """Đích của lối tắt p qua IShellLinkW; None khi chưa có tệp; '' khi tệp không đọc được như một lối tắt."""
        if not os.path.lexists(p):
            return None
        import ctypes
        from ctypes import wintypes
        try:
            ole = ctypes.OleDLL('ole32')

            class GUID(ctypes.Structure):
                _fields_ = [('a', ctypes.c_ulong), ('b', ctypes.c_ushort), ('c', ctypes.c_ushort), ('d', ctypes.c_ubyte * 8)]

            def guid(x):
                g = GUID()
                ole.CLSIDFromString(ctypes.c_wchar_p(x), ctypes.byref(g))
                return g

            def goi(obj, i, *args, kieu=()):
                vt = ctypes.cast(ctypes.cast(obj, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
                return ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, *kieu)(vt[i])(obj, *args)
            try:
                ole.CoInitialize(None)
                mo = True
            except OSError:
                mo = False
            sl, pf = ctypes.c_void_p(), ctypes.c_void_p()
            try:
                ole.CoCreateInstance(ctypes.byref(guid('{00021401-0000-0000-C000-000000000046}')), None, 1,
                                     ctypes.byref(guid('{000214F9-0000-0000-C000-000000000046}')), ctypes.byref(sl))     # ShellLink, IShellLinkW
                goi(sl, 0, ctypes.byref(guid('{0000010b-0000-0000-C000-000000000046}')), ctypes.byref(pf), kieu=(ctypes.c_void_p, ctypes.c_void_p))
                goi(pf, 5, p, 0, kieu=(ctypes.c_wchar_p, wintypes.DWORD))                    # IPersistFile::Load, STGM_READ
                b, fd = ctypes.create_unicode_buffer(1024), ctypes.create_string_buffer(1024)
                goi(sl, 3, b, 1024, fd, 0x4, kieu=(ctypes.c_wchar_p, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD))   # GetPath, SLGP_RAWPATH
                return b.value
            finally:
                for x in (pf, sl):
                    if x.value:
                        goi(x, 2)
                if mo:
                    ole.CoUninitialize()
        except Exception:
            return ''


# ---------------------------------------------------------------- lời trên trang: bảng chung (contracts/tram-api-lo-drive.md mục 2)

D = ('Google Drive trên máy', 'Thư mục bàn trong Drive của tôi', 'Thư mục bàn trên máy')
CAU = {
    'kiem': 'Đang kiểm máy này.',
    'dang-tai': 'Đang tải bộ cài Google Drive của Google.',
    'dang-kiem-ky': 'Đang kiểm bộ cài đúng của Google.',
    'cho-uac': 'Windows hiện hộp hỏi có cho cài Google Drive không. Thấy dòng Nhà phát hành đã xác minh ghi Google LLC thì bấm Có.',
    'dang-cai': 'Đang cài Google Drive. Việc này mất vài phút.',
    'can-quan-tri': 'Chưa cài được Google Drive. Hộp của Windows cần người giữ mật khẩu quản lý máy bấm Có. Nhờ người đó, hay báo người điều hành.',
    'tai-hong': 'Chưa tải được bộ cài Google Drive. Kiểm mạng rồi bấm Thử lại.',
    'bo-cai-hong': 'Tệp cài vừa tải không phải của Google, hoặc cài bị lỗi. Bàn Việc đã bỏ tệp đó. Bấm Thử lại; vẫn vậy thì báo người điều hành.',
    'het-gio': 'Cài Google Drive quá lâu chưa xong. Bấm Thử lại.',
    'thieu-cai': 'Chưa cài xong Google Drive trên máy này. Bấm Thử lại để Bàn Việc cài tiếp.',
    'chua-chay': 'Google Drive trên máy chưa chạy. Bấm Mở Google Drive.',
    'cho-dang-nhap': 'Đăng nhập Google Drive: bấm Đăng nhập bằng trình duyệt rồi đăng nhập Gmail công ty cấp cho bạn.',
    'da-dang-nhap': 'Google Drive đã đăng nhập.',
    # bước thêm lối tắt ghi kèm nhãn tiếng Anh của Google Drive (B24, plan P11)
    'cho-loi-tat': ('Bấm Mở trang thư mục bàn. Được hỏi thì đăng nhập Gmail công ty cấp. Trên trang đó, bấm tên thư mục ở đầu trang → '
                    'Sắp xếp (Organize) → Thêm lối tắt (Add shortcut) → Tất cả vị trí (All locations) → Drive của tôi (My Drive) '
                    '(đừng chọn thư mục bàn hay thư mục con đang mở) → Thêm (Add). Google báo không có quyền thì đổi sang Gmail công ty cấp.'),
    'cho-hien': 'Chờ thư mục hiện trên máy.',
    'chua-thay': ('Chưa thấy thư mục bàn %s trên ổ Google Drive. Kiểm hai việc. Một: đã thêm lối tắt vào Drive của tôi chưa. '
                  'Hai: Google Drive trên máy có đang dùng Gmail công ty cấp không. Đang dùng Gmail khác thì thêm Gmail công ty cấp làm tài khoản thứ hai, '
                  'không cần đăng xuất.'),
    'chua-thay-3': 'Chưa thấy.',
    'ngan-ma': 'Đã thấy thư mục bàn nhưng bên trong chưa có thư mục 1_DangLam. Chờ ít phút; lâu vẫn vậy thì báo người điều hành.',
    'ngan-ten': 'Đã thấy thư mục %s nhưng bên trong chưa đủ ba thư mục 1_DangLam, 2_ChoDuyet, 3_DaXong. Chờ ít phút; lâu vẫn vậy thì báo người điều hành.',
    'san-sang': 'Sẵn sàng làm việc.',
    'kiem-tai-khoan': 'Đang kiểm tài khoản đăng nhập Google Drive.',
    'sai-tai-khoan': 'Máy này đang đăng nhập Drive bằng %s. Hãy đăng nhập bằng tài khoản ' + TIEN_TO_GMAIL + '… công ty đã cấp cho bạn%s.',
    'chua-tai-khoan': 'Google Drive trên máy chưa đăng nhập. Hãy đăng nhập bằng tài khoản ' + TIEN_TO_GMAIL + '… công ty đã cấp cho bạn%s.',
    'chua-doc-tai-khoan': ('Bàn Việc chưa xem được máy đang dùng tài khoản Drive nào. Bấm ảnh đại diện trong Google Drive, xem có phải %s không. '
                           'Rồi bấm Kiểm tra lại; vẫn vậy thì báo người điều hành.'),
    'theo-ten': ' Nếu đây không phải thư mục công ty chia sẻ cho bạn, báo người điều hành.',
    'loi-tat-lap': ('Trong thư mục bàn có một lối tắt trùng tên với chính thư mục bàn, nên mở thư mục ra thì bị lặp vòng. Đừng xoá nó trên máy, '
                    'vì Google Drive sẽ trả lại. Hãy báo người điều hành gỡ. Nếu đó là tệp hay thư mục chính bạn chép vào thì đổi tên nó, đừng xoá. '
                    'Bàn Việc tạm gỡ lối tắt Thư mục của tôi trên Desktop, xong thì tạo lại. Trong lúc chờ, bạn vẫn làm việc được trong thư mục bàn '
                    'trên ổ Google Drive. Gỡ xong mà Drive của tôi chưa có thư mục bàn thì thêm lối tắt ở đó: '
                    'Thêm lối tắt (Add shortcut) → Tất cả vị trí (All locations) → Drive của tôi (My Drive) → Thêm (Add).'),
    'ngoai-goc': 'Chưa thấy lối tắt thư mục bàn nằm ngay trong Drive của tôi. Có thể nó đang nằm trong thư mục khác, hay đã bị đổi tên. ',
    # B68: câu nói đúng vì sao chưa thấy thư mục bàn trên máy, theo từng trường hợp (LoDrive.ly_do); không bắt người dùng đi tìm ổ hay thư mục
    'ld-dang-kiem': 'Bàn Việc đang tìm Google Drive trên máy này, chờ vài giây.',
    'ld-chua-cai': 'Máy này chưa có Google Drive. Bấm Thử lại để Bàn Việc cài Google Drive của Google.',
    'ld-dang-bat': 'Google Drive đã cài trên máy nhưng chưa chạy. Bàn Việc đang tự bật Google Drive, chờ chừng một phút, xong tự kiểm lại.',
    'ld-bat-hong': ('Google Drive đã cài trên máy nhưng chưa chạy, Bàn Việc bật %d lần chưa được. Bấm Bật Google Drive; vẫn vậy thì bấm '
                    'Gọi người điều hành.'),
    'ld-chua-o': ('Google Drive đang chạy nhưng ổ Google Drive chưa hiện trên máy. Bàn Việc tự kiểm lại; chờ một phút vẫn vậy thì bấm '
                  'Gọi người điều hành.'),
    'ld-chua-ban': ('Google Drive đang chạy nhưng chưa có thư mục %s trong Drive của tôi. Bấm Mở trang thư mục bàn, rồi Thêm lối tắt vào '
                    'Drive của tôi (hay trên trang Drive: Được chia sẻ với tôi → thư mục %s → Thêm lối tắt vào Drive của tôi). '
                    'Bàn Việc tự kiểm lại vài giây một lần.'),
    # B68 phần 3: Drive chế độ Gương chỉ chép My Drive về máy; thư mục công ty chia sẻ chỉ hiện qua lối tắt trong My Drive
    # B69 (luật chủ 10/12 14:33): thêm lối tắt chỉ tài khoản của người dùng làm được, nên thành đúng một lần bấm
    'ld-guong': ('Google Drive trên máy này đang ở chế độ Gương nên chưa thấy thư mục công ty. Còn đúng 1 bước: bấm Mở trang thư mục bàn, '
                 'rồi Thêm lối tắt. File bạn thả vào được giữ trên máy, thấy thư mục là tự bỏ vào.'),
    'mot-buoc': 'Còn đúng 1 bước: cho thư mục công ty hiện trên máy này.',
    'mot-buoc-phu': ('Bấm nút dưới đây. Trang thư mục %s mở ra trên Google Drive. Bấm Thêm lối tắt, chọn Drive của tôi, bấm Thêm. '
                     'Bàn Việc tự thấy thư mục sau đó.'),
    'mot-buoc-doc': 'Ổ Google Drive chưa đọc được. Bàn Việc đang thử lại.',
    'chua-chia-se': 'Công ty chưa cấp thư mục cho bạn. Bàn Việc đã báo người điều hành. Bạn không cần làm gì.',
    'ld-chua-chia-se': ('Công ty chưa cấp thư mục %s cho Gmail của bạn. Bàn Việc đã báo người điều hành. '
                        'Bạn không cần làm gì: được cấp xong, máy tự thấy thư mục.'),
    'ld-loi-doc': ('Google Drive đang chạy nhưng Bàn Việc chưa đọc được ổ Google Drive trên máy này. Bàn Việc tự thử lại. '
                   'Vẫn vậy thì bấm Gọi người điều hành.'),
    'chon-sai': ('Thư mục vừa chọn không phải thư mục %s trong Google Drive (cần đúng tên %s, có thư mục 1_DangLam bên trong, nằm trong '
                 'Google Drive của bạn). Chọn lại, hay bấm Gọi người điều hành.'),
}


TT = {'kiem': 'dang', 'dang-tai': 'dang', 'dang-kiem-ky': 'dang', 'cho-uac': 'dang', 'dang-cai': 'dang', 'chua-chay': 'dang', 'cho-dang-nhap': 'dang',
      'cho-loi-tat': 'dang', 'loi-cai': 'chua', 'thieu-cai': 'chua', 'chua-thay': 'chua-thay', 'chua-du-ngan': 'chua-thay', 'san-sang': 'san-sang',
      'loi-tat-lap': 'chua-thay', 'ngoai-goc': 'chua-thay'}
SAU_DANG_NHAP = ('cho-loi-tat', 'chua-thay', 'chua-du-ngan', 'loi-tat-lap', 'ngoai-goc', 'san-sang')    # các bước đã có Drive đăng nhập
NUT_DRIVE = {'lenh': 'mo-google-drive', 'nhan': 'Mở Google Drive'}
NUT_BAN = {'lenh': 'mo-trang-ban', 'nhan': 'Mở trang thư mục bàn'}
NUT_MOT = {'lenh': 'mo-trang-ban', 'nhan': 'Mở trang, bấm Thêm lối tắt'}     # B69: nút lớn của thẻ một lần bấm
BUOC_MOT = ('cho-loi-tat', 'chua-thay')                                        # B69: các bước hiện thẻ một lần bấm
NUT_LAM = {'lenh': 'mo-thu-muc', 'nhan': 'Mở thư mục của tôi'}
NUT_BAT = {'lenh': 'mo-google-drive', 'nhan': 'Bật Google Drive'}
NUT_GOI = {'lenh': 'goi-dieu-hanh', 'nhan': 'Gọi người điều hành'}             # giao_dien xử lý lệnh này trước LoDrive.lenh (B63)
NUT_CHON = {'lenh': 'chon-thu-muc', 'nhan': 'Vẫn không được? Tự chọn thư mục Drive'}     # B68: lối thoát cuối, không phải bước thường
VAN_DE = {'can-quan-tri': 'drive-can-quan-tri', 'tai-hong': 'drive-tai-hong', 'bo-cai-hong': 'drive-bo-cai-hong'}
TRUONG = ('v', 'ma', 'buoc', 'loi', 'luc_cai', 'luc_san_sang', 'luc_co_o', 'loi_tat', 'luc', 'tk_ok', 'thu_bo', 'tu_chon')


def _trong():
    return {'v': 1, 'ma': '', 'buoc': '', 'loi': '', 'luc_cai': 0, 'luc_san_sang': 0, 'luc_co_o': 0, 'loi_tat': '', 'luc': 0,
            'tk_ok': [],     # B46 phần B: số tài khoản Drive đã thấy khớp bls.<tên> của bàn này (không có email)
            'thu_bo': '',    # B63: mã thư mục bàn mà công ty đã nhận được một file bỏ từ máy này (bước Thử bỏ 1 file của màn Chuẩn bị máy)
            'tu_chon': ''}   # B68: thư mục bàn người dùng tự chọn (lối thoát cuối), đã kiểm tu_chon_hop_le; mất khi mã thư mục đổi


class LoDrive:
    """Luồng tự lo Drive của một bàn. kiem() chỉ đọc; co_the_bat_dau(tk) tự bắt đầu một lượt chạy khi đủ điều kiện; lenh(ten, tk) năm lệnh
    của trang; trang_thai(tk) dựng khoá lo_drive của /api/state; van_de() cho lượt tự kiểm mỗi phút; nhip() gọi mỗi giây từ vòng nền.

    may: đối tượng máy (MayWindows trên Windows; None trên nền khác là luồng không chạy). phien(): tài khoản của một phiên hợp lệ hay None
    (mất phiên giữa lượt thì không vào bước mới). gio, ngu: đồng hồ và hàm chờ (kiểm thử tiêm vào). nen(f): chạy lượt ở nền."""

    def __init__(self, thu_muc, may='mac-dinh', goc=None, gio=time.time, ngu=time.sleep, nen=None, phien=None, han_goc=HAN_GOC, ghi=None,
                 tai_khoan=None):
        self.thu_muc = thu_muc
        self.may = (MayWindows() if os.name == 'nt' else None) if may == 'mac-dinh' else may
        self.goc = goc or os.path.join(os.environ.get('LOCALAPPDATA') or tempfile.gettempdir(), 'BanViec')
        self.tep = os.path.join(self.goc, 'lo-drive.json')
        self.gio, self.ngu, self.han_goc = gio, ngu, han_goc
        self.nen = nen or (lambda f: threading.Thread(target=f, daemon=True).start())
        self.phien = phien or (lambda: None)
        self.ghi = ghi or (lambda s: None)
        self.tai_khoan = tai_khoan or (lambda: None)     # tài khoản của bàn trên máy này (khoa.doc): bàn kế toán thì luồng không chạy
        self._khoa = threading.Lock()
        self._dem_lay = 0                 # số lần trang đã lấy trạng thái (cho dòng dặn UAC kịp hiện)
        self.dang_chay = False
        self.da_tu_chay = set()
        self.mo_luc = self.gio()
        self.nhanh_den = 0
        self.mat_lien = 0
        self.ban = None                   # {goc, duong, lam, theo, o_goc}: thư mục bàn trên máy khi Sẵn sàng, chỉ trong bộ nhớ
        self.da_don = set()               # B152: thư mục bàn đã dọn tệp tạm .tram sót trong lần chạy này
        self.thieu = ''                   # 'ma' / 'ten': thấy thư mục mà chưa đủ ngăn
        self.lap_truoc = False            # lượt chạy bắt đầu từ loi-tat-lap và chưa có kết quả dò mới: van_de() vẫn kể mã (Codex 5)
        self._kiem_toi = 0
        self._cho_tu = self._cho_luc = 0  # B53 cho_trang: đợt trang đang chờ ở màn Chuẩn bị máy bắt đầu lúc nào, lần hỏi gần nhất
        self._bat_toi = 0
        self.email = False                # {số tài khoản: email} đang đăng nhập Drive (doc_email_drive); False chưa kiểm; chỉ trong bộ nhớ
        self.bat_lan, self.bat_luc = 0, float('-inf')     # B68: số lần đã tự bật Drive (về 0 khi thấy Drive chạy), lần bật gần nhất
        self.tt = self._doc()

    # ---- tiến độ trên máy

    def _doc(self):
        tt = _trong()
        try:
            j = gat.doc_json(self.tep)[0]
            if isinstance(j, dict):
                for k in TRUONG[1:]:
                    if isinstance(j.get(k), type(tt[k])) and not isinstance(j.get(k), bool):
                        tt[k] = j[k]
        except (OSError, ValueError):
            pass
        tt['tk_ok'] = [i for i in tt['tk_ok'] if isinstance(i, str) and i.isdigit()][:20]
        return tt

    def _luu(self):
        self.tt['luc'] = int(self.gio())
        try:
            os.makedirs(self.goc, exist_ok=True)
            gat.ghi_json(self.tep, {k: self.tt[k] for k in TRUONG}, bak=True, ma_hoa='utf-8', ensure_ascii=False)
        except OSError:
            pass

    def _dat(self, buoc):
        self.tt['buoc'] = buoc
        self._luu()

    # ---- điều kiện (FR-001)

    def thu_muc_ban(self):
        return doc_thu_muc_drive(doc_ban_nay(self.thu_muc))

    def ma_xac_minh(self):
        """B36: mã xác minh tài khoản mẹ đặt trong thư mục bàn trên ổ Drive (tệp MA_XAC_MINH), để máy chủ biết máy này đúng là của Gmail đó.
        '' khi chưa Sẵn sàng, chưa có tệp, ổ treo quá han_goc, tệp quá 100 byte hay không đúng 32 chữ hex thường."""
        b = self.ban
        if not b:
            return ''

        def doc():
            with open(os.path.join(b['duong'], MA_XAC_MINH), 'rb') as f:
                return f.read(101)
        xong, t = _co_han(doc, self.han_goc)
        t = t.decode('ascii', 'replace').strip() if xong and t and len(t) <= 100 else ''
        return t if re.fullmatch(r'[0-9a-f]{32}', t) else ''

    def du_ban(self):
        """Phần của FR-001 không cần phiên: có máy, giao diện mới, khoá thu_muc_drive đúng luật, không phải bàn kế toán. Không đủ thì
        luồng không làm gì cả: không dò ổ, không đặt lối tắt, không kể mã (review vòng 1 NS6)."""
        if self.may is None:
            return None
        bn = doc_ban_nay(self.thu_muc)
        if not bn or bn.get('giao_dien') != 'moi':
            return None
        try:
            tk = self.tai_khoan()
        except Exception:
            tk = None
        if isinstance(tk, dict) and 'ke-toan' in (tk.get('quyen') or []):
            return None
        return doc_thu_muc_drive(bn)

    def du(self, tk):
        """Đủ FR-001: phiên hợp lệ không phải bàn kế toán, và du_ban()."""
        if not isinstance(tk, dict) or 'ke-toan' in (tk.get('quyen') or []):
            return None
        return self.du_ban()

    def _con_phien(self):
        try:
            return bool(self.du(self.phien()))
        except Exception:
            return False

    # ---- nhận biết thực tế trên máy (chỉ đọc)

    def _nhan_biet(self, td):
        m = self.may
        ma, ten = td['ma'], td['ten']
        nb = {'cai': m.ban_cai() or '', 'chay': False, 'goc': False, 'ban': None, 'thieu': '', 'lap': False, 'chua_xong': False}
        nb['chay'] = bool(m.dang_chay(DRIVE_EXE))       # B68: tiến trình Drive chạy là Drive có, cả khi không tìm ra chỗ cài
        if hasattr(m, 'email_drive'):                    # máy không kể email (máy giả cũ): không xét luật bls. B68: đọc cả khi chưa thấy chỗ cài
            xong, e = _co_han(m.email_drive, max(self.han_goc, 15))     # bản 90: đọc mọi nhật ký và CSDL, lượt đầu có thể lâu
            if xong and isinstance(e, dict):
                self.email = e
                dk = self._gmail_dk()
                ok = set(self.tt['tk_ok']) & set(e)          # nhớ số tài khoản đã khớp: dòng nhật ký trôi đi vẫn nhận (không lưu email)
                ok = (ok | {i for i, x in e.items() if x and khop_bls(x, dk)}) - {i for i, x in e.items() if x and not khop_bls(x, dk)}
                if sorted(ok) != self.tt['tk_ok']:
                    self.tt['tk_ok'] = sorted(ok)
                    self._luu()
        ung = {'ma': [], 'ten': []}
        goc_drive, thu = [], []
        nb['loi_doc'] = 0
        DU_PHONG.clear()                                 # B69: chẩn đoán chỉ kể lượt này
        for g in m.goc_o() or []:
            loi, lan = [], 0
            while True:      # B69: gốc lỗi đọc (ổ Drive vừa bật, chưa sẵn sàng) thì thử lại, giãn 1 rồi 2 giây, rồi mới ghi loi-doc
                lan += 1
                xong, kq = _co_han(lambda g=g: _tim_goc_drive(g, ma, ten, loi), self.han_goc)
                if not xong or kq[2] is not None or lan > len(THU_LAI_DOC):
                    break
                self.ngu(THU_LAI_DOC[lan - 1])
            nguon = (getattr(m, 'nguon_goc', None) or {}).get(g, '')
            if not xong:                                 # gốc quá hạn hay lỗi: không thấy lặp thì lượt này chưa kiểm được (R-B20-2 mục 3)
                nb['chua_xong'] = True
                thu.append({'goc': g, 'nguon': nguon, 'kq': 'qua-han'})
                continue
            la_goc, ban, thieu = kq
            la_goc = la_goc or nguon == 'o-drive'      # B68: ổ mang nhãn Google Drive là gốc Drive cả khi My Drive chưa hiện
            thu.append({'goc': g, 'nguon': nguon, 'kq': 'co-ban' if ban else 'loi-doc' if thieu is None else 'co-drive' if la_goc else 'khong-co-my-drive'})
            if thieu is None:
                nb['loi_doc'] += 1
                thu[-1].update(loi=loi[-1] if loi else '?', lan=lan)
            if la_goc:
                goc_drive.append(g)
            nb['goc'] = nb['goc'] or la_goc
            nb['chua_xong'] = nb['chua_xong'] or thieu is None     # gốc Drive mà lỗi đọc bên trong: vẫn là gốc Drive, chưa kiểm được
            if ban:
                ung[ban['theo']].append(ban)
            if thieu and not nb['thieu']:
                nb['thieu'] = thieu
        nb['guong'] = []
        if not ung['ma'] and hasattr(m, 'doc_loi_tat'):     # B68 phần 3: Drive gương: thư mục bàn qua tệp .lnk trong My Drive gương
            for g in [g for g in goc_drive if os.path.splitdrive(g)[1] not in (os.sep, '/', '')]:
                xong, kq = _co_han(lambda g=g: tim_lnk_ban([os.path.join(g, x) for x in _ten_md(g)], ma, ten, m.doc_loi_tat),
                                   max(self.han_goc, 10))
                p, thay, tren_goc = kq if xong else ('', [{'tep': '', 'kq': 'qua-han'}], False)
                nb['guong'] += thay
                nb['chua_xong'] = nb['chua_xong'] or not xong
                if p:
                    ung['ma'].append({'goc': g, 'duong': p, 'lam': os.path.join(p, NGAN[0]), 'theo': 'ma', 'o_goc': tren_goc})
                    break
        ds = ung['ma'] or ung['ten']        # có ứng viên theo mã ở gốc nào thì không nhận theo tên ở gốc khác (CHK011)
        if ds:
            nb['thieu'] = ''
            chua_lap = False
            for b in ds:                     # dò lặp mọi ứng viên cùng mức, mỗi lần dò một hạn riêng: gốc nào thấy lặp thì báo (R-B20-2 mục 4)
                if b['theo'] == 'ma' and not b.get('o_goc'):      # B68 phần 3: lối tắt .lnk ngay trong My Drive gương là có ở gốc
                    # ổ ảo của Drive gương không có My Drive (My Drive ở thư mục gương): không xét được ở đó, nên không đòi (B68 phần 3)
                    xong, o = _co_han(lambda g=b['goc']: _o_goc(g, ten) or not _co_md(g), self.han_goc)
                    b['o_goc'] = bool(o) if xong else None
                    nb['chua_xong'] = nb['chua_xong'] or not xong
                xong, lap = _co_han(lambda d=b['duong']: _do_lap(d, ten), self.han_goc)
                if xong and lap:
                    nb['ban'], nb['lap'] = b, True
                    break
                chua_lap = chua_lap or not xong
            else:                            # cùng mã ở hai gốc: chọn ứng viên có mục ở gốc, không theo thứ tự gốc (review-gop-v1 NÊN SỬA 2 ý 3)
                nb['ban'] = next((b for b in ds if b['o_goc']), ds[0])
                nb['lap'] = None if chua_lap else False     # quá hạn hay lỗi đọc là chưa kiểm được (None), không đoán (research R2)
        tc = (getattr(self, 'tt', None) or {}).get('tu_chon')
        if not ds and tc:                    # B68: không dò ra mà người dùng đã tự chọn thư mục bàn: dùng nó khi nó vẫn đúng luật
            xong, p = _co_han(lambda: tu_chon_hop_le(tc, ten, self.thu_muc), self.han_goc)
            thu.append({'goc': tc, 'nguon': 'tu-chon', 'kq': 'co-ban' if xong and p else 'qua-han' if not xong else 'sai'})
            if xong and p:
                nb.update(ban={'goc': os.path.dirname(p), 'duong': p, 'lam': os.path.join(p, NGAN[0]), 'theo': 'tu-chon', 'o_goc': True},
                          goc=True, thieu='', lap=False)
        self.thay_cuoi = {'chay': nb['chay'], 'so_goc': len(thu), 'goc_drive': len(goc_drive), 'che_do': che_do(goc_drive), 'ban': bool(nb['ban']),
                          'cai': bool(nb['cai']), 'goc': bool(nb['goc']), 'loi_doc': nb['loi_doc']}
        self._cd_cuoi = (nb, getattr(m, 'chan_doan', None), goc_drive, thu)
        if hasattr(m, 'email_drive'):        # B68: ghi cả khi chưa tìm ra chỗ cài Drive (máy giả cũ không có phần chẩn đoán)
            self._ghi_chan_doan(*self._cd_cuoi)
        return nb

    def _ghi_chan_doan(self, nb, cd, goc_drive, thu=()):
        """Sửa gấp bản 90: _hop-thu/chan-doan-drive.json để máy chủ thấy Bàn Việc đã thử đọc tài khoản Drive ở đâu, thấy gì. Không mật khẩu,
        không mã; email chỉ ghi khi là tài khoản công ty (bls.*) để người điều hành gắn Gmail cho bàn, tài khoản khác chỉ ghi có hay không có
        email. Chỉ ghi khi nội dung đổi."""
        e = self.email if isinstance(self.email, dict) else {}
        cd = cd if isinstance(cd, dict) else {}
        tk = []
        for s in sorted(e):
            x = e[s] if isinstance(e[s], str) else ''
            tk.append({'so': s, 'co_email': bool(x), 'nguon': (cd.get('nguon') or {}).get(s, ''), 'csdl': (cd.get('csdl') or {}).get(s, ''),
                       'email_bls': x.strip().lower() if khop_bls(x) else '', 'khop': s in self.tt['tk_ok']})
        d = {'v': 1, 'drive_cai': bool(nb['cai']), 'drive_chay': bool(nb['chay']), 'goc_drivefs': bool(cd.get('goc_co')),
             'nhat_ky_tep': cd.get('nhat_ky_tep', 0), 'nhat_ky_da_doc': cd.get('nhat_ky_da_doc', 0), 'tai_khoan': tk,
             'gmail_dang_ky': self._gmail_dk(), 'o_drive': goc_drive[:10], 'thay_ban': bool(nb['ban']),
             'thu_muc_ban': (nb['ban'] or {}).get('duong', ''), 'che_do': che_do(goc_drive), 'goc_thu': list(thu)[:15],
             'loi_tat_guong': [dict(x, tep=x['tep'][:40]) for x in list(nb.get('guong') or [])[:5]],
             'du_phong': list(dict.fromkeys(DU_PHONG))[-5:]}     # B69: os.stat bị từ chối, đọc qua liệt kê thư mục cha thì được    # B68 phần 3: .lnk đã đọc; tệp dưới 8000 byte
        try:                                 # B68: máy đang có gì, bước đang kẹt và câu đang hiện cho người dùng
            d['may'] = self.may.chan_doan_may() if hasattr(self.may, 'chan_doan_may') else {}
        except Exception as x:
            d['may'] = {'loi': type(x).__name__}
        d.update(drive_exe=str(nb['cai'] or '')[:300], buoc=self.tt.get('buoc', ''), tu_bat=getattr(self, 'bat_lan', 0),
                 tu_chon=self.tt.get('tu_chon', ''), cau=self.ly_do((self.du_ban() or {}).get('ten', ''))[0] if hasattr(self, 'thu_muc') else '')
        if d == getattr(self, '_chan_doan_truoc', None):
            return
        try:
            gat.ghi_json(os.path.join(self.thu_muc, HOP_THU, TEP_CHAN_DOAN), dict(d, luc=int(self.gio())), ma_hoa='utf-8', ensure_ascii=False)
            self._chan_doan_truoc = d
        except (OSError, ValueError):
            pass

    def _tinh(self, nb, trong_luot, truoc=''):
        """Bước còn thiếu từ kết quả nhận biết (data-model mục 3; spec 021 data-model mục 3). None: chưa kiểm được (đã thấy thư mục bàn
        mà còn gốc hay ứng viên chưa dò xong). truoc: bước có trước lượt chạy (trong lượt, tt['buoc'] tạm là kiem)."""
        if nb['lap']:                                    # xét trước mọi thứ: ca 24/11 là lặp và gốc trống; gốc khác quá hạn cũng không che
            return 'loi-tat-lap'
        # chưa kiểm được (R-B20-2 mục 3) chỉ khi có ứng viên hay đã từng thấy thư mục bàn; bàn mới thì bỏ qua gốc treo như main
        # (review-gop-v1 NÊN SỬA 1: không ghi "Google Drive đã đăng nhập." khi chưa đăng nhập)
        thay = nb['ban'] or {self.tt['buoc'], truoc} & {'san-sang', 'loi-tat-lap', 'ngoai-goc'}
        if nb['lap'] is None or nb['chua_xong'] and thay:
            return None
        if nb['ban']:
            return 'san-sang' if nb['ban']['o_goc'] else 'ngoai-goc'
        if nb['thieu']:
            return 'chua-du-ngan'
        if nb['goc']:     # ngoài lượt chạy: còn hướng dẫn thêm lối tắt; quá 10 phút từ lúc thấy gốc Drive (hay lượt đã hết giờ) thì nêu việc cần kiểm
            if trong_luot:
                return 'cho-loi-tat'
            if nb.get('loi_doc'):                       # B69: còn gốc Drive chưa đọc được thì chưa kết luận "chưa thấy"
                return 'cho-loi-tat'
            lau = self.tt['luc_co_o'] and self.gio() - self.tt['luc_co_o'] >= CHO
            return 'chua-thay' if self.tt['buoc'] == 'chua-thay' or lau else 'cho-loi-tat'
        if not nb['cai'] and not nb['chay']:            # B68: tiến trình Drive đang chạy là đã có Drive, dù chưa tìm ra chỗ cài
            return 'loi-cai' if self.tt['loi'] and not trong_luot else 'thieu-cai'
        return 'chua-chay' if not nb['chay'] else 'cho-dang-nhap'

    def _ap(self, nb, buoc):
        """Ghi kết quả một lần nhận biết: thư mục bàn, mốc thời gian, bước; lối tắt Desktop: tạo hay sửa khi Sẵn sàng, gỡ khi lối tắt lặp."""
        now = self.gio()
        self.ban = nb['ban'] if buoc == 'san-sang' else None
        if self.ban and self.ban['duong'] not in self.da_don:   # B152: lần đầu thấy thư mục bàn: dọn tệp tạm của lần tắt ngang giữa lúc chép (/api/up-drive)
            self.da_don.add(self.ban['duong'])
            gat.don_tam([os.path.join(self.ban['duong'], n) for n in NGAN[:2]])   # chỉ *.<pid>.<n>.tram cũ hơn 1 phút, ngăn Làm và Chờ duyệt
        self.thieu = nb['thieu']
        if nb['cai']:
            self.tt['loi'] = ''
        # đồng hồ 24 giờ (spec 021 data-model mục 4): về 0 khi gốc đã có mục của bàn; chạy khi chưa (cả ngoai-goc và lặp mà gốc trống);
        # không đặt ở lượt mất áp khi chưa kiểm được (giu_dong_ho: thư mục bàn vẫn thấy, đừng để người điều hành nhận drive-chua-thay-ban sai)
        if nb['ban'] and nb['ban']['o_goc']:
            self.tt['luc_co_o'] = 0
        elif nb['goc'] and not self.tt['luc_co_o'] and not nb.get('giu_dong_ho'):
            self.tt['luc_co_o'] = int(now)
        if buoc == 'san-sang' and not self.tt['luc_san_sang']:
            self.tt['luc_san_sang'] = int(now)
        self._dat(buoc)
        self.lap_truoc = False           # hạ sau khi bước mới đã ghi: bản tin tự kiểm không rơi vào khe bước còn là kiem
        if buoc == 'san-sang':           # bước phụ: lỗi của lối tắt không bao giờ chặn trạng thái
            try:
                self.loi_tat()
            except Exception:
                pass
            self._luu()
        elif buoc == 'loi-tat-lap':      # lối tắt Desktop đang mở vào chỗ lặp: gỡ, chỉ khi đúng tệp Bàn Việc ghi; tt['loi_tat'] giữ để tạo lại
            try:                         # kiểm vùng Drive trước (có hạn), rồi đọc đích và xoá liền (R-B20-2 mục 2, 6; FR-008, FR-010)
                dt = self.may.desktop()
                if dt and self._ngoai_drive(dt):
                    co = self.may.doc_loi_tat(os.path.join(dt, LOI_TAT))
                    if co and cung_duong(co, self.tt['loi_tat']):
                        os.remove(os.path.join(dt, LOI_TAT))
            except Exception:
                pass

    def _ngoai_drive(self, dt):
        """Đã xác nhận thư mục Desktop dt nằm ngoài vùng Drive (spec 021 data-model mục 5). goc_o() lỗi hay rỗng, lỗi đọc, realpath lỗi
        hay quá hạn đều là chưa xác nhận: Bàn Việc không tạo, không trỏ lại, không gỡ lối tắt Desktop."""
        try:
            goc = list(self.may.goc_o() or [])
        except Exception:
            return False
        if not goc:
            return False
        xong, trong = _co_han(lambda: _trong_drive(dt, goc), self.han_goc)
        return xong and trong is False

    def _doi_ma(self, td):
        if td['ma'] != self.tt['ma']:
            keep = self.tt['loi_tat']
            self.tt = dict(_trong(), ma=td['ma'], luc_cai=self.tt['luc_cai'], loi_tat=keep)
            self.mat_lien = 0

    def kiem(self):
        """Lượt kiểm chỉ đọc (mở Bàn Việc, định kỳ, kiểm nhanh): không cài, không mở cửa sổ nào; cập nhật trạng thái và mã vấn đề."""
        td = self.du_ban()
        if not td:
            self._ghi_khong_chay()
            return
        if self.dang_chay:
            return
        with self._khoa:
            if self.dang_chay:
                return
            self._doi_ma(td)
            nb = self._nhan_biet(td)
            try:
                self._kiem_tiep(nb)
            finally:
                if hasattr(self.may, 'email_drive') and getattr(self, '_cd_cuoi', None):
                    self._ghi_chan_doan(*self._cd_cuoi)       # B68: bước và câu sau lượt kiểm này

    def _ghi_khong_chay(self):
        """B68: luồng Drive không chạy trên máy này (khoá giao_dien, thu_muc_drive, bàn kế toán): ghi lý do vào chẩn đoán để máy chủ thấy,
        thay vì im lặng. Không dò ổ, không đọc gì của Drive. Chỉ ghi khi lý do đổi."""
        if self.may is None or not hasattr(self.may, 'email_drive'):
            return
        bn = doc_ban_nay(self.thu_muc)
        try:
            tk = self.tai_khoan()
        except Exception:
            tk = None
        ly = ('chua-ban-nay' if not bn else 'ke-toan' if isinstance(tk, dict) and 'ke-toan' in (tk.get('quyen') or [])
              else 'chua-giao-dien-moi' if bn.get('giao_dien') != 'moi' else 'chua-thu-muc-drive')
        d = {'v': 1, 'luong': 'khong-chay', 'ly_do': ly}
        if d == getattr(self, '_chan_doan_truoc', None) or not os.path.isdir(os.path.join(self.thu_muc, HOP_THU)):
            return
        try:
            gat.ghi_json(os.path.join(self.thu_muc, HOP_THU, TEP_CHAN_DOAN), dict(d, luc=int(self.gio())), ma_hoa='utf-8', ensure_ascii=False)
            self._chan_doan_truoc = d
        except (OSError, ValueError):
            pass

    def _tu_bat(self, nb, ep=False):
        """B68 (luật chủ 10/12): Drive đã cài mà chưa chạy, chưa thấy thư mục bàn: Bàn Việc tự bật Drive, không hỏi, không cần bấm. Lần đầu
        ngay lượt kiểm đầu sau khi Bàn Việc mở; sau đó cách TU_BAT giây, tối đa TU_BAT_TOI_DA lần tới khi thấy Drive chạy (ep: người dùng
        bấm, bật ngay). Bật xong thì kiểm nhanh: ổ Drive hiện là nhận thư mục bàn. Không đổi cài đặt nào của Drive hay của Windows."""
        if nb['chay']:
            self.bat_lan = 0
            return False
        if not nb['cai'] or nb['ban']:
            return False
        now = self.gio()
        if not ep and (self.bat_lan >= TU_BAT_TOI_DA or now - self.bat_luc < TU_BAT):
            return False
        self.bat_lan, self.bat_luc = self.bat_lan + 1, now
        self.nhanh_den = max(self.nhanh_den, now + NHANH)
        try:
            self.may.mo_drive(nb['cai'])
        except Exception:
            return False
        self.ghi('Google Drive chưa chạy: Bàn Việc đã tự bật Google Drive.')
        return True

    def _kiem_tiep(self, nb):
        """Phần sau lúc nhận biết của kiem(): tự bật Drive khi cần (B68), rồi tính và áp bước."""
        self._tu_bat(nb)
        moi = self._tinh(nb, False)
        if moi is None:                              # chưa dò lặp xong: giữ bước đang có; riêng Sẵn sàng tính là một lượt mất
            if self.tt['buoc'] != 'san-sang':
                return
            nb = dict(nb, ban=None, lap=False, chua_xong=False, giu_dong_ho=True)
            moi = self._tinh(nb, False)
        if self.tt['buoc'] == 'san-sang' and moi not in ('san-sang', 'loi-tat-lap'):    # thấy lặp là thấy tận nơi: áp ngay (R4)
            if self.gio() - self.mo_luc < KHOI_DONG:            # ổ chưa kịp gắn sau khi bật máy: chưa tính
                return
            self.mat_lien += 1
            if self.mat_lien < 2:
                return
        self.mat_lien = 0
        self._ap(nb, moi)

    # ---- lượt chạy

    def co_the_bat_dau(self, tk, luon=False):
        """Tự bắt đầu một lượt chạy (nền) khi đủ FR-001, chưa Sẵn sàng, không có lượt đang chạy, mã này chưa tự bắt đầu trong lần chạy
        Bàn Việc này, và máy chưa từng Sẵn sàng với mã này (đã từng thì chỉ người dùng bấm mới làm). luon: Thử lại, bỏ qua hai điều sau."""
        td = self.du(tk)
        if not td:
            return False
        if not self._khoa.acquire(timeout=10 if luon else 0.5):    # lượt kiểm đang dò ổ: không giữ câu trả lời của trang lâu, lần hỏi sau xét lại
            return False
        try:
            if self.dang_chay:
                return False
            cung = td['ma'] == self.tt['ma']
            if not luon:
                if td['ma'] in self.da_tu_chay or (cung and (self.tt['buoc'] == 'san-sang' or self.tt['luc_san_sang'])):
                    return False
                self.da_tu_chay.add(td['ma'])
            self.dang_chay = True
        finally:
            self._khoa.release()
        try:
            self.nen(self._luot)
        except Exception:
            self.dang_chay = False
            return False
        return True

    def _luot(self):
        try:
            self._chay()
        except Exception as e:
            self.ghi('Chuẩn bị máy làm việc dừng giữa chừng. Bấm Thử lại.')
        finally:
            if self.tt['buoc'] in DANG:
                self.tt['buoc'] = 'thieu-cai'
            self.lap_truoc = False
            self.dang_chay = False
            self._luu()

    def _chay(self):
        td = self.du_ban()
        if not td:
            return
        self._doi_ma(td)
        truoc = self.tt['buoc']
        self.lap_truoc = truoc == 'loi-tat-lap'
        self.tt['loi'] = ''
        self._dat('kiem')
        nb = self._nhan_biet(td)
        if not nb['cai'] and not nb['chay'] and not nb['ban']:     # thư mục bàn đã có trên ổ, hay Drive đang chạy, thì không cài gì
            if not self._con_phien() or not self._cai():
                return
            nb = self._nhan_biet(td)
        if nb['cai'] and not nb['chay'] and not nb['ban']:
            if not self._con_phien():
                return
            self.may.mo_drive(nb['cai'])
        bat = self.gio()
        da_ap = False
        try:
            while True:
                buoc = self._tinh(nb, True, truoc)
                if buoc is not None:                     # None: chưa dò lặp xong, lượt này không áp, dò lại sau NHIP
                    self._ap(nb, buoc)
                    da_ap = True
                    if buoc in ('san-sang', 'thieu-cai'):    # thieu-cai: bộ cài báo xong mà chưa thấy Drive for desktop; Thử lại sẽ cài lại
                        return
                if self.gio() - bat >= CHO:
                    if self.tt['buoc'] == 'cho-loi-tat' and not nb.get('loi_doc'):
                        self._dat('chua-thay')
                    return
                if not self._con_phien():
                    return
                self.ngu(NHIP)
                nb = self._nhan_biet(td)
        finally:
            if not da_ap:                                # mọi lần dò đều chưa xong: trả bước có trước lượt, không để thành thieu-cai (U1)
                self._dat(truoc if truoc and truoc not in DANG else 'cho-loi-tat')

    def _cai(self):
        """Cài Drive for desktop (research R1–R3). True khi xong; False khi dừng (lỗi ghi trong tt['loi'], hay mất phiên)."""
        m = self.may
        if m.dang_chay(BO_CAI):                         # bộ cài lần trước còn chạy: không chạy lần hai, chờ nó thoát
            self._dat('dang-cai')
            bat = self.gio()
            while m.dang_chay(BO_CAI):
                if self.gio() - bat >= CAI_HAN:
                    return self._loi('het-gio')
                self.ngu(NHIP)
            if m.ban_cai():
                return True
            if not self._con_phien():
                return False
        # C1 (review vòng 1): BanViec hay tam là điểm nối (junction, symlink) thì đường dẫn có thể bị đổi đích sau lúc kiểm: không tải, không chạy
        if la_diem_noi(self.goc) or la_diem_noi(os.path.join(self.goc, 'tam')):
            return self._loi('bo-cai-hong')
        try:
            os.makedirs(self.goc, exist_ok=True)
            tam = os.path.join(os.path.realpath(self.goc), 'tam')
        except OSError:
            return self._loi('bo-cai-hong')
        self._don(tam)
        if la_diem_noi(tam) or not os.path.isdir(tam):
            return self._loi('bo-cai-hong')
        self._dat('dang-tai')
        p = os.path.join(tam, BO_CAI)                 # đúng tên tasklist hỏi: lần sau thấy bộ cài này còn chạy thì không chạy lần hai (NS2)
        tai = gat.ten_tam(p)
        try:
            m.tai(URL_CAI, tai, TAI_HAN, TAI_TOI_DA)
            gat.thay_tam(tai, p)
        except (LoiTai, OSError):
            self._don(tam)
            return self._loi('tai-hong')
        h = None
        try:
            if not self._con_phien():
                return False
            # Giữ tệp bằng tay cầm chỉ chia sẻ đọc từ trước lúc băm tới khi bộ cài thoát: chương trình khác không ghi, xoá, đổi tên được tệp, cũng
            # không đổi tên được tam hay BanViec. Đường dẫn cuối của chính tay cầm phải là đường mong đợi (tam không bị thay bằng điểm nối giữa
            # lúc kiểm và lúc mở); ký và chạy đều theo đường đã xác nhận đó. Giới hạn còn lại ghi ở bằng chứng sửa vòng 1 (C1).
            h = m.khoa_tep(p)
            xac = bo_tien_to(h.duong())
            if not cung_duong(xac, p):
                return self._loi('bo-cai-hong')
            bam = h.bam()
            self._dat('dang-kiem-ky')
            if not m.ky(xac):
                return self._loi('bo-cai-hong')
            if not self._con_phien():
                return False
            self._dat('cho-uac')
            self._cho_trang_lay()
            ma = m.chay_quyen(xac, ['--silent'], CAI_HAN, khi_chay=lambda: self._dat('dang-cai'))
            if ma == 1223:
                return self._loi('can-quan-tri')
            if ma is None:
                return self._loi('het-gio')
            if ma != 0 or h.bam() != bam:
                return self._loi('bo-cai-hong')
            self.tt['luc_cai'] = int(self.gio())
            self.ghi('Đã cài Google Drive trên máy này')
            return True
        finally:
            if h is not None:
                h.dong()
            self._don(tam)

    def _cho_trang_lay(self):
        """Giữ cho-uac tới khi trang đã lấy trạng thái ít nhất một lần sau lúc đặt (hộp UAC che cả màn hình, nên dòng dặn phải hiện trước),
        tối đa CHO_UAC giây."""
        dem, bat = self._dem_lay, self.gio()
        while self._dem_lay == dem and self.gio() - bat < CHO_UAC:
            self.ngu(0.5)

    def _loi(self, loi):
        self.tt['loi'] = loi
        self._dat('loi-cai')
        return False

    @staticmethod
    def _don(tam):
        """Xoá tệp trong tam. tam là điểm nối thì không đụng gì (không dọn thư mục đích của nó)."""
        try:
            if la_diem_noi(tam):
                return
            os.makedirs(tam, exist_ok=True)
            for f in os.listdir(tam):
                _xoa(os.path.join(tam, f))
        except OSError:
            pass

    # ---- lối tắt Desktop (research R12)

    def loi_tat(self):
        """Lối tắt "Thư mục của tôi" trên Desktop mở thẳng 1_DangLam (ghi và đọc qua máy: .lnk của Windows). Chưa có thì tạo; có mà trỏ
        đúng chỗ Bàn Việc ghi lần trước thì sửa; khác (hay không đọc được) thì để nguyên. Hàm này không xoá; gỡ chỉ ở _ap khi lối tắt lặp
        (spec 021 data-model mục 5). Lối tắt "Gửi lên máy chủ" không đụng."""
        if not self.ban:
            return
        try:
            dt = self.may.desktop()
        except Exception:
            dt = None
        if not dt or not os.path.isdir(dt) or not self._ngoai_drive(dt):     # Desktop trong ổ Drive: không ghi gì lên Drive (FR-010)
            return
        p, lam = os.path.join(dt, LOI_TAT), self.ban['lam']
        try:
            co = self.may.doc_loi_tat(p)
        except Exception:                # tệp trùng tên mà không đọc được: không phải của Bàn Việc, để nguyên
            return
        if co and cung_duong(co, lam):
            self.tt['loi_tat'] = lam
        elif co is None or (co and self.tt['loi_tat'] and cung_duong(co, self.tt['loi_tat'])):
            try:
                self.may.viet_loi_tat(p, lam)
                self.tt['loi_tat'] = lam
            except Exception:
                pass

    # ---- lệnh của trang (contracts mục 4)

    def lenh(self, ten, tk):
        """Một trong năm lệnh cố định. Không nhận đường dẫn, địa chỉ hay mã từ trang. {'ok': True} hay {'loi': lời cố định}."""
        if not isinstance(ten, str) or ten not in LENH:
            return {'loi': 'Lệnh không hợp lệ.'}
        td = self.du(tk)
        if not td:
            return {'loi': 'Bàn này chưa được chuẩn bị máy làm việc.'}
        if ten == 'tao-gmail':                           # chỉ mở trang tạo Gmail của Google: không điền gì, không kiểm nhanh
            try:
                self.may.mo_web(URL_TAO_GMAIL)
            except Exception:
                return {'loi': 'Không mở được. Bấm lại sau ít phút.'}
            return {'ok': True}
        if ten == 'thu-lai':
            if self.dang_chay:
                return {'loi': 'Bàn Việc đang chuẩn bị máy, chờ một chút.'}
            return {'ok': True} if self.co_the_bat_dau(tk, luon=True) else {'loi': 'Bàn Việc đang chuẩn bị máy, chờ một chút.'}
        if ten == 'chon-thu-muc':
            return self._chon_thu_muc(td)
        if ten == 'mo-thu-muc':
            if self.tt['buoc'] != 'san-sang' or not self.ban:      # B68: không im lặng: Drive đã cài mà chưa chạy thì bật ngay, nói rõ vì sao
                now = self.gio()
                cd = getattr(self, '_cd_cuoi', None)
                if cd:
                    self._tu_bat(cd[0], ep=now - self.bat_luc >= NHIP)
                self.nhanh_den = max(self.nhanh_den, now + NHANH)
                self._kiem_toi = min(self._kiem_toi, now + NHIP_TRANG)
                return {'loi': self.ly_do(td['ten'])[0] or 'Chưa thấy thư mục của bạn trên máy này. Bàn Việc đang kiểm lại.'}
            try:
                self.may.mo_thu_muc(self.ban['lam'])
            except Exception:
                return {'loi': 'Không mở được thư mục của bạn.'}
            return {'ok': True}
        try:
            if ten == 'mo-google-drive':
                cai = self.may.ban_cai()
                if not cai:
                    return {'loi': 'Máy này chưa cài Google Drive. Bấm Thử lại.'}
                self.may.mo_drive(cai)
            else:
                if not _MA.fullmatch(td['ma']):
                    return {'loi': 'Bàn này chưa được chuẩn bị máy làm việc.'}
                self.may.mo_web(url_ban(td['ma'], self._gmail_dk()))
        except Exception:
            return {'loi': 'Không mở được. Bấm lại sau ít phút.'}
        now = self.gio()
        self.nhanh_den = now + NHANH
        self._cho_tu = now                # B69: vừa bấm thì kiểm lại 3 giây một lần thêm NHANH giây (cho_trang)
        self._kiem_toi = min(self._kiem_toi, now + (NHIP_TRANG if ten == 'mo-trang-ban' else NHIP))
        return {'ok': True}

    def cho_trang(self):
        """B53: trang đang hỏi trạng thái mà bước Drive chưa xong: lượt kiểm chạy theo nhịp kiểm nhanh (NHIP giây) để người dùng làm
        xong là vòng sáng, không phải bấm Kiểm tra lại. Một đợt chờ dài hơn NHANH giây thì kiểm thưa lại (máy chậm, cửa sổ bỏ quên qua đêm).
        Vẫn là kiem(): không cài, không mở cửa sổ; đang có lượt chạy thì kiem() tự bỏ qua."""
        now = self.gio()
        if now - self._cho_luc > 2 * CHO_TRANG_THUA:     # trang vừa mở lại màn này: đợt chờ mới
            self._cho_tu = now
        self._cho_luc = now
        self._kiem_toi = min(self._kiem_toi, now + (NHIP_TRANG if now - self._cho_tu < NHANH else CHO_TRANG_THUA))

    @staticmethod
    def ghi_lenh(ten):
        """Một dòng nhật ký cho lệnh vừa làm: không đường dẫn, không mã."""
        return 'Chuẩn bị máy làm việc: ' + _LAM_GI.get(ten, 'lệnh')

    # ---- vòng nền

    def nhip(self, lay_tk=None):
        """Gọi mỗi giây: lượt kiểm chỉ đọc 5 phút một lần (10 giây một lần trong lúc kiểm nhanh); 5 phút một lần xét tự bắt đầu khi có phiên."""
        now = self.gio()
        if now >= self._kiem_toi:
            self.kiem()
            now = self.gio()
            self._kiem_toi = now + (NHIP if now < self.nhanh_den else DINH_KY)
        if lay_tk is not None and now >= self._bat_toi:
            self._bat_toi = now + DINH_KY
            tk = lay_tk() if callable(lay_tk) else lay_tk
            if tk:
                self.co_the_bat_dau(tk)

    def vong(self, lay_tk=None):
        while True:
            try:
                self.nhip(lay_tk)
            except Exception:
                pass
            time.sleep(1)

    # ---- trạng thái cho trang và mã vấn đề

    def trang_thai(self, tk):
        """Khoá lo_drive của /api/state, đúng bảng chung; None khi luồng không chạy được (FR-001)."""
        td = self.du(tk)
        if not td:
            return None
        self._dem_lay += 1
        buoc, loi, dang = self.tt['buoc'] or ('kiem' if self.dang_chay else 'thieu-cai'), self.tt['loi'], self.dang_chay
        if buoc in DANG and not dang:
            buoc = 'thieu-cai'
        if buoc == 'loi-cai' and not loi:
            buoc = 'thieu-cai'
        if td['ma'] != self.tt['ma'] and not dang:      # mã vừa đổi, chưa kiểm lại: kết quả cũ không còn là của thư mục này
            buoc = 'thieu-cai'
        ten = td['ten']
        bn = doc_ban_nay(self.thu_muc)
        tg = doc_tai_khoan_google(bn)      # chỉ trong bộ nhớ: không vào lo-drive.json, nhật ký hay hộp thư
        cs = chua_chia_se(bn) and buoc in ('cho-loi-tat', 'chua-thay', 'ngoai-goc')
        gm = tg['gmail'] if tg else ''
        xong1 = ('xong', CAU['da-dang-nhap'])
        chua = ('chua', '')
        nut = nut_phu = None
        thu_lai = False
        if buoc in DANG:
            d1, d2, d3 = (('cho' if buoc == 'cho-uac' else 'dang'), CAU[buoc]), chua, chua
        elif buoc == 'loi-cai':
            d1, d2, d3, thu_lai = ('loi', CAU[loi] if loi in CAU else CAU['thieu-cai']), chua, chua, True
        elif buoc == 'thieu-cai':
            d1, d2, d3, thu_lai = ('loi', CAU['thieu-cai']), chua, chua, True
        elif buoc == 'chua-chay' and not dang and self.bat_lan:      # B68: Bàn Việc đã tự bật Drive; bật mãi chưa được mới có nút
            c, n1, n2 = self.ly_do(ten)
            if n1 is None:
                d1, d2, d3 = ('dang', CAU['ld-dang-bat']), chua, chua
            else:
                d1, d2, d3, nut, nut_phu, thu_lai = ('loi', c), chua, chua, n1, n2, True
        elif buoc in ('chua-chay', 'cho-dang-nhap'):
            d1, d2, d3, nut, thu_lai = ('cho', _co_gmail(CAU[buoc], gm, buoc)), chua, chua, dict(NUT_DRIVE), not dang
        elif cs:                                         # B69: công ty chưa chia sẻ thư mục: người dùng không có gì để làm
            d1, d2, d3 = xong1, ('cho', CAU['chua-chia-se']), ('dang', CAU['cho-hien'])
        elif buoc == 'cho-loi-tat' and (getattr(self, 'thay_cuoi', None) or {}).get('loi_doc'):     # B69: chưa đọc được ổ: không nói chắc là thiếu lối tắt
            d1, d2, d3, nut = xong1, ('dang', CAU['mot-buoc-doc']), ('dang', CAU['cho-hien']), dict(NUT_GOI)
        elif buoc == 'cho-loi-tat':
            d1, d2, d3, nut = xong1, ('cho', _co_gmail(CAU['cho-loi-tat'], gm, buoc)), ('dang', CAU['cho-hien']), dict(NUT_BAN)
        elif buoc == 'chua-thay':
            d1, d2, d3 = xong1, ('loi', _co_gmail(CAU['chua-thay'], gm, buoc) % ten), ('loi', CAU['chua-thay-3'])
            nut, nut_phu, thu_lai = dict(NUT_BAN), dict(NUT_CHON), True     # B68: Drive đã chạy và có gốc: lối thoát cuối thay nút Mở Google Drive
        elif buoc == 'loi-tat-lap':                      # dòng 3 để trống: thư mục có thể đã ở gốc (spec 021 contracts mục 1, CHK008)
            d1, d2, d3, thu_lai = xong1, ('loi', CAU['loi-tat-lap']), chua, True
        elif buoc == 'ngoai-goc':
            d1, d2, d3 = xong1, ('loi', _co_gmail(CAU['ngoai-goc'] + CAU['cho-loi-tat'], gm, buoc)), ('dang', CAU['cho-hien'])
            nut, thu_lai = dict(NUT_BAN), True
        elif buoc == 'chua-du-ngan':
            d1, d2, d3, thu_lai = xong1, ('xong', ''), ('loi', CAU['ngan-ma'] if self.thieu == 'ma' else CAU['ngan-ten'] % ten), True
        else:                                            # san-sang
            theo = (self.ban or {}).get('theo', '')
            d1, d2, d3, nut = xong1, ('xong', ''), ('xong', CAU['san-sang'] + (CAU['theo-ten'] if theo == 'ten' else '')), dict(NUT_LAM)
        tt = TT[buoc]
        ok, cau_tk = self.tai_khoan_drive()
        if ok is not True and buoc in SAU_DANG_NHAP:     # luật bls.: Drive đăng nhập sai tài khoản thì không mở khoá, không có nút bỏ qua
            d1, nut, nut_phu, thu_lai = ('dang' if ok is False else 'loi', cau_tk), dict(NUT_DRIVE), None, True
            if buoc == 'san-sang':                       # buoc giữ nguyên (bảng chung); tt mới 'sai-tai-khoan' là chưa xong
                d3, tt = ('chua', ''), 'sai-tai-khoan'
        san = tt == 'san-sang'
        ly, ly_nut, ly_nut_phu = ('', None, None) if san and self.ban else self.ly_do(ten)
        mot = None
        x = getattr(self, 'thay_cuoi', None) or {}
        # B69: thẻ một lần bấm chỉ khi đã đọc được mọi gốc Drive mà thật sự chưa có thư mục bàn (còn gốc lỗi đọc thì chưa biết)
        if buoc in BUOC_MOT and ok is True and _MA.fullmatch(td['ma']) and not x.get('loi_doc') and not cs:
            mot = {'cau': CAU['mot-buoc'], 'phu': CAU['mot-buoc-phu'] % ten, 'nut': dict(NUT_MOT), 'gmail': self._gmail_dk(), 'doc': ''}
        return {'tt': tt, 'buoc': buoc, 'dang_chay': bool(dang), 'ly_do': ly, 'ly_nut': ly_nut, 'ly_nut_phu': ly_nut_phu, 'mot_buoc': mot,
                'dong': [{'ten': D[i], 'tt': d[0], 'cau': d[1]} for i, d in enumerate((d1, d2, d3))],
                'nut': nut, 'nut_phu': nut_phu, 'thu_lai': bool(thu_lai), 'ten_ban': ten,
                'noi_lam': (self.ban or {}).get('lam', '') if san else '', 'theo': (self.ban or {}).get('theo', '') if san else '',
                'ho_ten': tg['ho_ten'] if tg else '', 'gmail': gm, 'gmail_loi': bool(tg) and not gm, 'thieu_ho_ten': not tg,
                'thay': self.cau_thay(ten, gm, ok is True)}

    def cau_thay(self, ten, gm, dung_tk):
        """B63: một câu kể lượt kiểm gần nhất đang thấy gì trên máy (người dùng và người điều hành biết máy đã dò tới đâu). '' khi chưa kiểm."""
        x = getattr(self, 'thay_cuoi', None)
        if not x:
            return ''
        cau = 'Bàn Việc đang thấy: Google Drive ' + ('đang chạy' if x['chay'] else 'chưa chạy')
        if x['chay'] and dung_tk and gm:
            cau += ' bằng tài khoản ' + gm
        cau += '; đã dò %d chỗ trên máy, ' % x['so_goc']
        cau += ('%d chỗ có Drive của tôi (%s)' % (x['goc_drive'], {'o-ao': 'ổ Google Drive', 'guong': 'thư mục trên máy'}.get(x['che_do'], ''))
                if x['goc_drive'] else 'chưa chỗ nào có Drive của tôi')
        if x.get('loi_doc'):
            cau += ', %d chỗ chưa đọc được (đang thử lại)' % x['loi_doc']
        return cau + ('; đã thấy thư mục %s.' if x['ban'] else '; chưa thấy thư mục %s.') % ten

    def ly_do(self, ten):
        """B68: (câu, nút, nút phụ) nói đúng vì sao chưa thấy thư mục bàn trên máy, theo lượt kiểm gần nhất: chưa có Drive / đã cài chưa
        chạy (đang tự bật, hay bật mãi chưa được) / chưa đăng nhập hay sai tài khoản / ổ Drive chưa hiện / chưa có thư mục bàn trong Drive
        của tôi. ('', None, None) khi đã thấy thư mục bàn (bước khác của bảng chung nói tiếp). Không bắt người dùng đi tìm ổ hay thư mục."""
        x = getattr(self, 'thay_cuoi', None)
        if not x:
            return CAU['ld-dang-kiem'], None, None
        if x['ban']:
            return '', None, None
        if not x['cai'] and not x['chay']:
            return CAU['ld-chua-cai'], None, None
        if not x['chay']:
            if self.bat_lan < TU_BAT_TOI_DA:
                return CAU['ld-dang-bat'], None, None
            return CAU['ld-bat-hong'] % self.bat_lan, dict(NUT_BAT), dict(NUT_GOI)
        ok, cau = self.tai_khoan_drive()
        if ok is None:
            return cau, dict(NUT_DRIVE), dict(NUT_GOI)
        if ok is False:
            return cau, None, None
        if not x['goc']:
            return CAU['ld-chua-o'], dict(NUT_DRIVE), dict(NUT_GOI)
        if chua_chia_se(doc_ban_nay(self.thu_muc)):     # B69: máy chủ thấy thư mục bàn chưa chia sẻ cho Gmail của bàn
            return CAU['ld-chua-chia-se'] % ten, None, None
        if x.get('loi_doc'):                # B69: ổ Drive từ chối đọc: chưa biết có thư mục hay chưa, không bảo người dùng thêm lối tắt
            return CAU['ld-loi-doc'], None, dict(NUT_GOI)
        if x.get('che_do') == 'guong':      # B68 phần 3: nói đúng nguyên nhân; B69: kèm đúng một nút của thẻ một lần bấm
            return CAU['ld-guong'], dict(NUT_BAN), dict(NUT_CHON)
        return CAU['ld-chua-ban'] % (ten, ten), dict(NUT_BAN), dict(NUT_CHON)

    def _chon_thu_muc(self, td):
        """B68, lối thoát cuối: người dùng tự chọn thư mục bàn trong Google Drive. Đúng luật (tu_chon_hop_le) thì nhớ; bước Thử bỏ 1 file
        phải làm lại để công ty xác nhận nhận được file từ đúng thư mục này (B63 bước 3). Sai thì nói rõ cần thư mục nào."""
        ten = td['ten']
        try:
            p = self.may.chon_thu_muc('Chọn thư mục %s trong Google Drive' % ten)
        except Exception:
            return {'loi': 'Không mở được hộp chọn thư mục. Bấm lại sau ít phút.'}
        if not p:
            return {'loi': 'Chưa chọn thư mục nào.'}
        xong, ok = _co_han(lambda: tu_chon_hop_le(p, ten, self.thu_muc), self.han_goc)
        if not (xong and ok):
            return {'loi': CAU['chon-sai'] % (ten, ten)}
        with self._khoa:
            self._doi_ma(td)                 # tiến độ theo đúng mã này trước, không thì lượt kiểm sau xoá mất thư mục vừa chọn
            self.tt['tu_chon'], self.tt['thu_bo'] = ok, ''
            self._luu()
        self.ghi('Người dùng tự chọn thư mục Drive của bàn.')
        self.nhanh_den = max(self.nhanh_den, self.gio() + NHANH)
        self._kiem_toi = 0
        return {'ok': True}

    def thu_bo_xong(self):
        """B63: công ty đã nhận được một file bỏ từ máy này vào đúng thư mục bàn hiện tại."""
        return bool(self.tt['thu_bo']) and self.tt['thu_bo'] == self.tt['ma']

    def dat_thu_bo(self):
        if self.tt['ma'] and self.tt['thu_bo'] != self.tt['ma']:
            self.tt['thu_bo'] = self.tt['ma']
            self._luu()

    def tai_khoan_drive(self):
        """(ok, câu): ok True khi một tài khoản đang đăng nhập Drive khớp bls.<tên bàn>; False chưa kiểm xong; None sai hay không đọc được.
        Máy không kể email (hasattr) thì True: luật chỉ xét được trên máy thật."""
        if not hasattr(self.may, 'email_drive'):
            return True, ''
        e = self.email
        if e is False:
            return False, CAU['kiem-tai-khoan']
        if set(self.tt['tk_ok']) & set(e):
            return True, ''
        dk = self._gmail_dk()
        cap = ' (%s)' % dk if dk else ''
        if not e:
            return None, CAU['chua-tai-khoan'] % cap
        sai = sorted(x for x in e.values() if x)
        # có thư mục tài khoản là Drive đã đăng nhập: không đọc được email thì không nói "chưa đăng nhập" (sửa gấp bản 90)
        return None, CAU['sai-tai-khoan'] % (sai[0], cap) if sai else CAU['chua-doc-tai-khoan'] % (dk or TIEN_TO_GMAIL + '<tên của bạn>')

    def _gmail_dk(self):
        return gmail_dang_ky(doc_ban_nay(self.thu_muc))

    def thu_muc_lam(self, tk):
        """B49-2: chỗ duy nhất cổng /api/up-drive được chép file vào: ngăn làm việc của thư mục bàn trên Drive mà lượt kiểm đã nhận ra
        (như lệnh mo-thu-muc), chỉ khi bước Drive đã xong (đúng tài khoản bls.). None khi chưa."""
        b = self.ban
        return b['lam'] if b and self.xong(tk) else None

    def xong(self, tk):
        """Bước Google Drive của màn Chuẩn bị máy đã xong chưa (cổng chặn B46 phần B). None: bàn này không có bước Drive."""
        if not self.du(tk):
            return None
        return self.tt['buoc'] == 'san-sang' and not self.dang_chay and self.tai_khoan_drive()[0] is True

    def van_de(self):
        """Mã vấn đề cho lượt tự kiểm mỗi phút: [{'ma', 'text', 'lam', 'so', 'ten'}]; về máy chủ chỉ đi mã và số đếm (suc_khoe.ma_gui)."""
        if not self.du_ban():
            return []
        ra = []
        if self.tt['buoc'] == 'loi-cai' and self.tt['loi'] in VAN_DE:
            ra.append(VAN_DE[self.tt['loi']])
        if self.tt['buoc'] == 'loi-tat-lap' or self.lap_truoc:     # kể ngay, cả giữa lượt chạy; hết lặp thì thôi (data-model mục 3, 4)
            ra.append('drive-loi-tat-lap')
        if self.tt['buoc'] != 'san-sang' and self.tt['luc_co_o'] and self.gio() - self.tt['luc_co_o'] >= CHUA_THAY_BAN:
            ra.append('drive-chua-thay-ban')
        if self.tt['buoc'] == 'san-sang' and self.tai_khoan_drive()[0] is None:
            ra.append('drive-sai-tai-khoan')
        return [{'ma': m, 'text': suc_khoe.LOI[m][0], 'lam': suc_khoe.LOI[m][1], 'so': 1, 'ten': []} for m in ra if m in suc_khoe.LOI]
