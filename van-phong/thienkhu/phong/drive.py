# -*- coding: utf-8 -*-
"""Tài Liệu Drive: kéo tài liệu của công ty trên Google Drive về kho thành file thật, để các bàn gõ tên hay dán link là lấy được.

Vì sao. Google Docs, Sheets chỉ là đường link: không phải file trên máy nên không bỏ vào thư mục để đồng bộ được, và ai có quyền trên Drive
cũng xoá hay sửa được. Phòng này kéo các thư mục Drive của công ty về Luu-tru\\_Drive trên máy chủ; Docs thành .docx, Sheets thành .xlsx,
Slides thành .pptx. Chỉ kéo một chiều và không bao giờ xoá ở đây: file bị sửa thì bản cũ được chuyển vào Luu-tru\\_Drive-cu\\<ngày>\\<thư mục>
trước khi bản mới vào (mỗi ngày giữ một bản cũ). Sau mỗi lượt liệt kê, sổ phiên bản theo File ID (thienkhu/phien_ban.py) chép riêng mỗi nội dung
mới vào Luu-tru\\_Drive-ban và ghi ngăn của từng phiên bản: sửa nhiều lần một ngày, đổi chỗ, đổi tên vẫn chung một lịch sử (kho tri thức đọc sổ này).

Kho đã rút. Kho trên máy chủ theo đúng những gì đang có trên Drive: file bị xoá, đổi tên, chuyển ra khỏi thư mục đã chọn (ví dụ người duyệt xoá
bản đã duyệt vì hết dùng) thì sau lượt kéo kế máy chuyển bản đã kéo về sang Luu-tru\\_Drive-rut\\<ngày>\\<thư mục>: vẫn giữ, nhưng không còn trong
mục lục nên không bàn nào tìm ra. Chỉ rút khi lượt kéo và lượt liệt kê đều xong. Một lượt mà số file định rút từ RUT_TOI_THIEU trở lên và chiếm từ
RUT_TI_LE số file máy đang giữ của thư mục đó (hay Drive trả về thư mục rỗng) thì không rút gì: có thể tài khoản mất quyền hay Drive trả sai.
Người điều hành xem Drive rồi bấm Rút theo Drive nếu đúng là đã dọn.

Chọn thư mục. Người điều hành gõ tên một hay vài thư mục, cách nhau bằng dấu chấm phẩy. Máy tự tìm mỗi tên ở ba chỗ, lần lượt: Drive của tôi,
Được chia sẻ với tôi, Drive dùng chung (phần đầu đường dẫn là tên Drive dùng chung). Gõ đúng "Được chia sẻ với tôi" thì kéo mọi thứ đã được
chia sẻ cho tài khoản này. Lối tắt trên Drive không được đi theo: chỉ file nằm thật trong thư mục đã chọn mới được kéo.

Nhịp. Trong giờ làm máy kéo lại mỗi vài phút (rclone chỉ tải file mới hoặc vừa sửa), ngoài giờ thì mỗi đêm một lần. Sau mỗi lượt máy ghi mã
của từng file trên Drive (mã nằm trong link) vào _ma.json. Ai dán link một file thì máy lấy riêng file đó về ngay, để bản giao là bản mới nhất.
Link của file nằm ngoài các thư mục đã chọn thì không lấy, kể cả khi tài khoản đăng nhập đọc được: người dán link không thấy được gì rộng hơn
những gì công ty đã để trong thư mục chung.

Quyền. Phần sao lưu của phòng Sao Lưu đăng nhập Google với quyền hẹp nhất (chỉ thấy file do chính nó tạo), nên không đọc được tài liệu của công ty.
Phòng này dùng một lần đăng nhập riêng, chỉ đọc (scope drive.readonly), cất dưới một tên remote khác, và chỉ bằng ứng dụng Google riêng của công ty
cho phần đọc tài liệu (%APPDATA%\\TrungTam\\google-oauth-tai-lieu.json, loại Desktop app, project khác với ứng dụng sao lưu; cùng client_id với
ứng dụng sao lưu thì không nhận). Không dùng ứng dụng chung của rclone. Tài khoản vừa đăng nhập mà có thư mục bản sao lưu mã hoá ở gốc Drive là
tài khoản sao lưu: phòng bỏ lần đăng nhập đó. Người điều hành tự đăng nhập trong trình duyệt trên máy chủ; phòng không thấy mật khẩu hay mã truy cập
(rclone tự cất trong file cấu hình của nó, ngoài kho) và không đọc file đó. Hướng dẫn: docs/HUONG-DAN-DRIVE-TAI-LIEU.md.

Nhân sự làm trên Drive. Mỗi người một thư mục con trong thư mục công ty (công ty làm chủ, chia sẻ quyền sửa cho Gmail của người đó). Tài khoản
Gmail thường thì người tạo file vẫn xoá được file của mình, nên mỗi lượt máy so mã Drive với lượt trước: thư mục con nào mất từ NGUONG_MAT file
trong một ngày (bị xoá hay chuyển ra ngoài) thì báo người điều hành; bản đã kéo về vẫn còn trên máy chủ. File trong thư mục con trùng tên một bàn
(hay ghi trong drive_ban của cau-hinh.json) là của bàn đó trong mục lục.

Tên không phải bằng chứng. Người có quyền sửa một thư mục thì đổi được tên nó, nên trước mỗi lượt kéo máy liệt kê các thư mục con kèm mã Drive và
ghim tên lúc thấy mỗi mã lần đầu. Thư mục bị đổi tên thì file trong đó vẫn tính theo tên đã ghim (vẫn của bàn cũ) và người điều hành được báo; chính
họ đổi có chủ ý thì bấm Nhận tên mới. Hai thư mục cùng tên thì file trong đó không của bàn nào cho tới khi đổi tên một cái.

File chạy được (.exe, .bat, .js, .msi... theo tai_lieu.DUOI_CHAY) không được kéo về: không nằm trên máy chủ, không ai lấy được.

Thí điểm theo bàn. cau-hinh.json có drive_chi_ban (ví dụ ["Cuong"]) thì trong thư mục làm việc của nhân sự (01_LamViec_NhanSu) máy chỉ kéo, chỉ liệt kê
các thư mục bàn đó (luật lọc của rclone): file của bàn khác không bao giờ được tải về, không vào sổ mã, sổ phiên bản hay mục lục, link của chúng không
lấy được. Thư mục đã duyệt (02_BaoCao_DaDuyet) vẫn kéo trọn. Tên bàn không viết thành luật lọc an toàn được thì không kéo gì từ thư mục làm việc.

Thư mục bàn theo mã. Chọn "01_LamViec_NhanSu/<bàn>" thì máy tìm MÃ của đúng thư mục bàn đó: trong thư mục cha nếu tài khoản thấy được, không thì trong
Được chia sẻ với tôi (tài khoản đọc chỉ được chia sẻ riêng thư mục bàn, không thấy thư mục cha hay bàn khác). Không thấy, hay thấy từ hai thư mục
cùng tên, thì báo lỗi và không chọn gì. Từ đó máy kéo theo mã (--drive-root-folder-id), đặt file ở Luu-tru\\_Drive\\01_LamViec_NhanSu\\<bàn> như khuôn
nên ngăn của từng phiên bản, bàn chủ trong mục lục vẫn đúng. Mất quyền thì lượt kéo hỏng và thẻ báo; máy không bao giờ tự kéo rộng hơn thư mục đó.

Theo bảng điều khiển nhân sự. cau-hinh.json có drive_bang_nhan_su ({"bang": mã Google Sheet, "ten": tên Sheet, "thu_muc": mã 01_LamViec_NhanSu}) thì
trước mỗi lượt kéo máy đọc bảng đó (chỉ đọc, cùng lần đăng nhập drive.readonly; Sheet nằm ở gốc Drive của tôi, đúng tên và đúng mã) và tự đặt các thư
mục bàn theo mã: chỉ dòng có trạng thái ĐỦ hay ĐÃ LÀM (script cong-cu/drive-chuan-bi đã tạo đủ thư mục và cấp quyền), và chỉ khi mã ghi trong bảng
đúng là thư mục con trực tiếp, duy nhất mang tên bàn đó trong 01_LamViec_NhanSu. drive_chi_ban (nếu có) là trần: bàn ngoài trần không kéo. Bảng không
đọc được thì giữ nguyên các thư mục đang kéo và báo; chưa đọc được lần nào, hay bảng không còn bàn nào, thì không kéo gì từ 01_LamViec_NhanSu. Máy không
đọc hay giữ Gmail trong bảng.

Mục lục. File kéo về vào sổ mục lục (thienkhu/tai_lieu.py, khu 'drive') và không đi qua đầu não: tên là tên file trên Drive, mục đoán từ tên.
File lương, chấm công, nhân sự, kế toán, giấy tờ pháp lý thì người điều hành duyệt mới đưa. Thẻ chỉ có số đếm, không tên file hay tên thư mục:
thẻ đi cả về máy nhân viên.
"""
import csv
import io
import json
import os
import re
import threading
import time
import unicodedata

from . import THAP, VUA, Phong
from .. import drive_nhac, ghi_an_toan as gat, phien_ban, vong
from ..nhat_ky_nhan import nhip_keo
from ..tai_lieu import DRIVE_GOC, DRIVE_MA, DRIVE_SO, DUOI_CHAY, _gon_ten, chuan

GOC, CU, SO, MA = DRIVE_GOC, '_Drive-cu', DRIVE_SO, DRIVE_MA
HAN_DANG_NHAP = 300          # giây chờ người điều hành đăng nhập Google trong trình duyệt
TRE = 2 * 86400              # đã đủ điều kiện mà quá hai ngày không kéo được lần nào thì báo
TOI_DA_NGUON = 8
NGUONG_MAT = 5               # một thư mục con mất từ chừng này file trên Drive trong 24 giờ thì báo
GIU_MAT = 7 * 86400          # giữ dấu các lần mất file trong sổ chừng này giây
XUAT = 'docx,xlsx,pptx'
NOI_TEN = {'toi': 'Drive của tôi', 'chia-se': 'Được chia sẻ với tôi', 'chung': 'Drive dùng chung', 'ma': 'thư mục bàn theo mã Drive'}
CHIA_SE = ('duoc chia se voi toi', 'chia se voi toi', 'shared with me')     # gõ đúng tên này: kéo mọi thứ đã được chia sẻ cho tài khoản
MOI = 60                     # file vừa lấy riêng về trong ngần này giây thì dán link lần nữa không lấy lại
LINK_GIU = 120               # kết quả một lần lấy theo link dùng lại được trong ngần này giây
_MA_DRIVE = re.compile(r'^[A-Za-z0-9_\-]{10,100}$')
_DAC_BIET = '<>:"|?*\\'
RUT = '_Drive-rut'
UNG_DUNG = 'google-oauth-tai-lieu.json'
CHU_UNG_DUNG = {     # lời trên thẻ theo tình trạng ứng dụng Google riêng cho phần đọc tài liệu (không bao giờ có mã hay tên tài khoản)
    'dung': 'Đã thấy ứng dụng Google riêng cho phần đọc tài liệu (%s).' % UNG_DUNG,
    'thieu': 'Chưa có ứng dụng Google riêng cho phần đọc tài liệu (%%APPDATA%%\\TrungTam\\%s), nên chưa đăng nhập được. Xem docs\\HUONG-DAN-DRIVE-TAI-LIEU.md.' % UNG_DUNG,
    'sai-loai': 'Tệp %s không phải loại Desktop app: tạo client loại Desktop app rồi tải lại JSON.' % UNG_DUNG,
    'hong': 'Tệp %s đọc không được hoặc thiếu client_id, client_secret: tải lại JSON từ Google Auth Platform.' % UNG_DUNG,
    'trung': 'Tệp %s đang là ứng dụng của phần sao lưu. Phần đọc tài liệu phải dùng một ứng dụng riêng, ở project khác.' % UNG_DUNG}
RUT_TOI_THIEU = 20           # một lượt định rút từ chừng này file ...
RUT_TI_LE = 0.2              # ... và chiếm từ chừng này phần số file đang giữ của thư mục đó: dừng, chờ người điều hành
GIU_TOI_DA = 5000            # giữ mã khi rút chưa chạy: tối đa chừng này mã mỗi thư mục, cả trong bảng mã lẫn sổ giu_ma; mã vượt trần ra khỏi bảng mã như trước khi có sổ giữ
QUA_TAI = re.compile(r'(?i)ratelimitexceeded|quotaexceeded|error 429|too many requests')      # rclone ghi vào nhật ký khi Drive API từ chối vì quá tải
LUI_DAU, LUI_TOI_DA = 15 * 60, 4 * 3600
BO_CHAY = ['--exclude', '*.{%s}' % ','.join(DUOI_CHAY), '--ignore-case']      # file chạy được: không kéo, không liệt kê
_TEN_BAN = re.compile(r'[^\\/*?\[\]{}:"<>|!#\x00-\x1f]{1,80}')    # tên thư mục bàn viết thành luật lọc rclone được (không ký tự đặc biệt của luật lọc)
TOI_DA_BAN = 64              # thư mục bàn theo mã giữ trong sổ (lấy theo bảng điều khiển nhân sự); các nguồn khác vẫn tối đa TOI_DA_NGUON
BANG_COT = ('Bàn', 'Gmail nhân sự', 'Mã thư mục bàn', 'Trạng thái')     # bốn cột đầu của bảng điều khiển nhân sự (cong-cu/drive-chuan-bi)
BANG_XONG = ('ĐỦ', 'ĐÃ LÀM')  # trạng thái script trong tài khoản mẹ ghi khi thư mục bàn đã đủ: chỉ những dòng này được kéo
BANG_HO_TEN = 'Họ và tên'     # spec 018: cột tìm theo tiêu đề (không có thì thôi); chỉ giữ trong bộ nhớ, không vào sổ, thẻ hay nhật ký
BANG_NHIP = 600              # khi chưa có nguồn nào: đọc lại bảng điều khiển nhiều nhất mỗi chừng này giây


def ten_thu_muc(chuoi):
    """Tên (hoặc đường dẫn) thư mục trên Drive do người điều hành gõ, đã làm gọn; None khi không dùng được."""
    s = ' '.join(str(chuoi if chuoi is not None else '').replace('\\', '/').split()).strip('/ ')
    phan = [p.strip() for p in s.split('/')]
    if not s or len(s) > 200 or any(ord(c) < 32 for c in s) or any(p in ('', '.', '..') for p in phan):
        return None
    return '/'.join(phan)


def ds_thu_muc(chuoi):
    """Các thư mục người điều hành gõ, cách nhau bằng dấu chấm phẩy hoặc xuống dòng: danh sách tên đã làm gọn, hoặc None khi có tên không dùng được."""
    phan = [p for p in re.split(r'[;\n]+', str(chuoi if chuoi is not None else '')) if p.strip()]
    if not phan or len(phan) > TOI_DA_NGUON:
        return None
    ra = []
    for p in phan:
        t = ten_thu_muc(p)
        if not t:
            return None
        if t not in ra:
            ra.append(t)
    return ra


def ten_dich(thu_muc):
    """Tên thư mục trên máy chủ cho một thư mục Drive: phần cuối của đường dẫn, bỏ ký tự Windows không nhận."""
    t = ''.join('_' if c in '<>:"|?*' else c for c in thu_muc.split('/')[-1]).rstrip('. ')
    return t[:80] or 'Drive'


def dem_tep(goc, toi_da=200000):
    n = 0
    for _d, _con, tep in os.walk(goc):
        n += len(tep)
        if n > toi_da:
            break
    return n


def ma_hoa_ten(ten):
    """Tên một file hay thư mục trên Drive thành tên rclone ghi xuống ổ Windows: ký tự Windows không nhận đổi sang dạng chữ rộng,
    ký tự điều khiển sang ký hiệu của nó, dấu cách hay dấu chấm cuối tên cũng vậy."""
    s = ''.join(chr(ord(c) + 0xFEE0) if c in _DAC_BIET else chr(0x2400 + ord(c)) if ord(c) < 32 else c for c in str(ten))
    if s.endswith(' '):
        s = s[:-1] + '␠'
    elif s.endswith('.'):
        s = s[:-1] + '．'
    return s


def _so_ten(ten):
    """Dạng để so hai tên khi cách ghi khác nhau: bỏ cách đổi ký tự của rclone, cùng một kiểu dựng chữ có dấu, chữ thường."""
    s = unicodedata.normalize('NFC', str(ten)).replace('‛', '')
    s = ''.join(chr(ord(c) - 0xFEE0) if 0xFF01 <= ord(c) <= 0xFF5E else ' ' if c == '␠' else '' if 0x2400 <= ord(c) < 0x2420 else c for c in s)
    return s.lower()


def tim_tep(goc, duong):
    """Đường dẫn thật trên ổ của một file Drive nằm dưới `goc` (đường dẫn kiểu rclone, ngăn bằng '/'), hoặc None."""
    p = goc
    for phan in [x for x in str(duong).split('/') if x]:
        if phan in ('.', '..'):
            return None
        try:
            ten = os.listdir(p)
        except OSError:
            return None
        dung = ma_hoa_ten(phan)
        khop = [x for x in ten if x == dung] or [x for x in ten if _so_ten(x) == _so_ten(phan)]
        if not khop:
            return None
        p = os.path.join(p, khop[0])
    return p if p != goc and os.path.isfile(p) else None


SUA = ('owner', 'organizer', 'fileOrganizer', 'writer')     # vai trên Drive sửa được thư mục


def quyen_sua(x):
    """B69: một mục lsjson -M --drive-metadata-permissions read -> set Gmail rút gọn có quyền sửa; None khi không có phần quyền.
    rclone ghi Metadata.permissions là chuỗi JSON [{emailAddress, role, ...}]."""
    p = (x.get('Metadata') or {}).get('permissions') if isinstance(x.get('Metadata'), dict) else None
    try:
        ds = json.loads(p) if isinstance(p, str) else p
    except ValueError:
        return None
    if not isinstance(ds, list):
        return None
    return {drive_nhac.gmail_rut_gon(q.get('emailAddress')) for q in ds if isinstance(q, dict) and q.get('role') in SUA and q.get('emailAddress')}


def _nguon_hop_le(x):
    """Một nguồn đọc từ sổ, đã kiểm; None khi hỏng."""
    if not isinstance(x, dict) or x.get('noi') not in NOI_TEN:
        return None
    if x['noi'] == 'ma':                    # thư mục bàn theo mã: luôn nằm trong khuôn 01_LamViec_NhanSu\<bàn> ở kho
        fid, con = str(x.get('folder_id') or ''), str(x.get('con') or '')
        if not _MA_DRIVE.match(fid) or not con or ten_dich(con) != con or con.startswith(('_', '.')) or x.get('dich') != drive_nhac.LAM or x.get('duong'):
            return None
        return {'ten': ten_thu_muc(x.get('ten')) or drive_nhac.LAM + '/' + con, 'duong': '', 'noi': 'ma', 'dich': drive_nhac.LAM, 'con': con, 'folder_id': fid}
    duong = ten_thu_muc(x.get('duong')) if x.get('duong') else ''
    if (x.get('duong') and not duong) or (not duong and x['noi'] == 'toi'):     # cả Drive của tôi thì không kéo: phải chọn một thư mục
        return None
    dich = str(x.get('dich') or '')
    if not dich or ten_dich(dich) != dich or dich.startswith(('_', '.')):
        return None
    ng = {'ten': ten_thu_muc(x.get('ten')) or duong, 'duong': duong, 'noi': x['noi'], 'dich': dich}
    if x['noi'] == 'chung':
        if not _MA_DRIVE.match(str(x.get('drive_id') or '')):
            return None
        ng['drive_id'] = x['drive_id']
    return ng


class TaiLieuDrive(Phong):
    ma, ten, mau, noi, nhip = 'drive', 'Tài Liệu Drive', '#2f9aa0', 'cloud', 60
    vai_tro = ('Tài liệu Google Docs, Sheets của công ty: kéo về kho thành file Word, Excel thật để các bàn gõ tên hay dán link là lấy được; '
               'file bị xoá hay sửa trên Drive thì công ty vẫn còn bản')
    icon = 'tep'

    def __init__(self, kho, rclone=lambda: None, co_remote=lambda: False, remote='tailieu', chay=None, chay_noi=None, chay_ra=None, gio=(21, 30), lap=0,
                 gio_lam=((7, 0), (19, 0)), lap_ngoai=0, mo=None, nhat_ky='', bao_loi=None, xong=lambda: False, oauth=None, thu_muc_sao_luu='', sau_keo=None,
                 chi_ban=lambda: (), bang_nhan_su=lambda: None, da_duyet=lambda: (), chan=lambda: (), cung_nguoi=lambda: {}):
        # chi_ban(): các thư mục bàn được kéo trong 01_LamViec_NhanSu (thí điểm; rỗng: mọi bàn), đọc lại từ cau-hinh.json mỗi lượt
        # da_duyet(): B36, tên các bàn có máy đã duyệt trên máy chủ; bàn nào vừa có trong đó vừa có dòng ĐỦ đúng mã trên bảng thì vào trần
        # chan(): B36, bàn tự đăng ký chưa xác minh Gmail hay đang khoá: không bao giờ kéo, kể cả khi trần không giới hạn
        self.chi_ban, self.da_duyet, self.chan = chi_ban, da_duyet, chan
        self.cung_nguoi = cung_nguoi        # B90: {bàn phụ: bàn chính} (một người hai máy): bàn phụ dùng chung thư mục Drive của bàn chính
        self._bang_ma = {}                                  # B36: {bàn: mã thư mục} mọi dòng ĐỦ đúng mã của lần đọc bảng thành công gần nhất
        # bang_nhan_su(): drive_bang_nhan_su trong cau-hinh.json ({'bang', 'ten', 'thu_muc'}) hay None: thư mục bàn lấy theo bảng điều khiển nhân sự
        self.bang_nhan_su = bang_nhan_su
        self._bang_ds, self._bang_thu = None, 0.0           # các bàn của lần đọc bảng thành công gần nhất (trước trần drive_chi_ban); lúc thử đọc gần nhất
        self._bang_tt = {'luc': 0, 'ban': [], 'ngoai': 0, 'loi': ''}
        self._bang_ho_ten, self._doc_ho_ten = {}, {}        # {bàn: họ tên} của lần đọc bảng thành công gần nhất (như _bang_ds); của lần đọc đang làm
        # spec 019 M1: nhãn ('ban', tên) hay ('dong', N) có họ tên ra cùng Gmail chuẩn với nhãn khác, như hai thuộc tính trên; None: chặn hết (lỗi khi tính)
        self._bang_trung, self._doc_trung = set(), set()
        self._cap_khoa = threading.Lock()                   # giữ cặp (_bang_ho_ten, _bang_trung) của cùng một lần đọc bảng, cả lúc gán lẫn lúc đọc
        # B36: {'ban': tên gọn, 'gmail': Gmail rút gọn} của mọi dòng bảng (mọi trạng thái), như hai thuộc tính trên; None: chưa đọc được lần nào
        self._bang_dong, self._doc_dong = None, None
        self._bang_quyen, self._doc_quyen = None, {}        # B69: {tên thư mục gọn: set Gmail rút gọn có quyền sửa hay None}, xem quyen_ban
        self._som = None                                    # luồng đọc bảng sớm sau khởi động (chỉ đọc bảng, không kéo tệp), xem kiem
        # sau_keo(): gọi sau mỗi lượt kéo hay mỗi lần lấy riêng một file, để sổ mục lục quét lại ngay (không chờ tới lượt quét mỗi phút)
        self.sau_keo = sau_keo
        # oauth(): (tình trạng, (client_id, client_secret) hay None) của ứng dụng Google riêng cho phần đọc tài liệu: 'dung', 'thieu', 'sai-loai', 'hong',
        # 'trung' (trùng ứng dụng sao lưu). Chỉ 'dung' mới đăng nhập được. thu_muc_sao_luu: tên thư mục bản sao lưu mã hoá ở gốc Drive của tài khoản sao lưu.
        self.oauth, self.thu_muc_sao_luu = oauth, thu_muc_sao_luu
        # rclone(): đường dẫn rclone hoặc None; co_remote(): đã đăng nhập phần đọc tài liệu chưa; chay(lệnh, hết giờ) → mã thoát;
        # chay_ra(lệnh, hết giờ) → (mã thoát, chữ rclone in ra): đọc danh sách file kèm mã Drive, danh sách Drive dùng chung;
        # chay_noi(lệnh, hết giờ, thay_link) → mã thoát, gọi thay_link(đường link) khi rclone in link đăng nhập; mo(đường dẫn hoặc link): mở trên màn hình máy chủ
        # lap: số giây giữa hai lượt kéo trong giờ làm (0: chỉ kéo mỗi đêm); gio_lam: ((giờ, phút) bắt đầu, (giờ, phút) kết thúc)
        self.kho, self.rclone, self.co_remote, self.remote, self.chay, self.chay_noi, self.chay_ra = kho, rclone, co_remote, remote, chay, chay_noi, chay_ra
        self.gio, self.lap, self.gio_lam, self.mo, self.nhat_ky, self.bao_loi = gio, int(lap or 0), gio_lam, mo, nhat_ky, bao_loi or (lambda: None)
        # lap_ngoai (B90): số giây giữa hai lượt kéo ngoài giờ làm và ngày Chủ nhật (0: ngoài giờ chỉ kéo lúc gio)
        self.lap_ngoai, self._lui, self._goi = int(lap_ngoai or 0), 0, {'ngay': '', 'so': 0}
        self.xong = xong          # xong(): đã chuyển trọn Drive lên máy chủ thì thôi kéo, link chỉ giao bản đã có
        self.goc, self.cu, self.rut = os.path.join(kho, 'Luu-tru', GOC), os.path.join(kho, 'Luu-tru', CU), os.path.join(kho, 'Luu-tru', RUT)
        self._rut_duoc = False      # người điều hành vừa bấm Rút theo Drive: lượt kéo kế rút cả khi nhiều
        self._so, self._dem, self._ngay, self._ban_ma, self._bang = None, None, '', None, None
        self._keo, self._noi_khoa, self._link_khoa, self._so_khoa = threading.Lock(), threading.Lock(), threading.Lock(), threading.RLock()
        self._noi = {'tt': '', 'loi': '', 'link': ''}       # tt: rỗng, 'dang-cho', 'loi'
        self._xin_keo, self._da_noi, self._xong_keo = False, False, 0.0
        self._link, self._moi = {}, {}                     # mã file -> {'luc', 'xong'} của một lần lấy theo link; mã file -> lúc vừa lấy riêng về

    # ---------- sổ nhỏ của phòng: các thư mục đã chọn, lần kéo gần nhất, mã Drive của từng file ----------
    def _doc_so(self):
        if self._so is None:
            try:
                j, _ = gat.doc_json(os.path.join(self.goc, SO), mac_dinh={})
            except OSError:
                j = {}
            j = j if isinstance(j, dict) else {}
            lan = j.get('lan') if isinstance(j.get('lan'), dict) else {}
            nguon, dem = [], {True: 0, False: 0}
            for ng in (_nguon_hop_le(x) for x in (j.get('nguon') if isinstance(j.get('nguon'), list) else [])):
                if ng and dem[ng['noi'] == 'ma'] < (TOI_DA_BAN if ng['noi'] == 'ma' else TOI_DA_NGUON):
                    dem[ng['noi'] == 'ma'] += 1
                    nguon.append(ng)
            cu = ten_thu_muc(j.get('thu_muc'))
            if not nguon and cu:        # sổ của bản trước: một thư mục trong Drive của tôi
                nguon = [{'ten': cu, 'duong': cu, 'noi': 'toi', 'dich': ten_dich(cu)}]
            mat = [x for x in (j.get('mat') if isinstance(j.get('mat'), list) else []) if isinstance(x, dict) and isinstance(x.get('so'), int)
                   and isinstance(x.get('luc'), (int, float)) and isinstance(x.get('thu'), str) and isinstance(x.get('dich'), str)]
            ghim = {}
            for dich, bang in (j.get('ghim') if isinstance(j.get('ghim'), dict) else {}).items():
                if isinstance(bang, dict):
                    ghim[str(dich)] = {k: {'goc': v['goc'], 'ten': v['ten']} for k, v in bang.items() if _MA_DRIVE.match(str(k)) and isinstance(v, dict)
                                       and isinstance(v.get('goc'), str) and isinstance(v.get('ten'), str) and v['goc'] and v['ten']}
            rc = j.get('rut_cho') if isinstance(j.get('rut_cho'), dict) else {}
            rc = {str(k): {'so': v['so'], 'tong': v['tong'], 'luc': v['luc']} for k, v in rc.items() if isinstance(v, dict)
                  and all(isinstance(v.get(x), (int, float)) for x in ('so', 'tong', 'luc'))}
            rl = j.get('rut_lan') if isinstance(j.get('rut_lan'), dict) else {}
            gi = j.get('goc_id') if isinstance(j.get('goc_id'), dict) else {}
            gm = j.get('giu_ma') if isinstance(j.get('giu_ma'), dict) else {}       # sổ của bản trước không có khoá này
            gm = {str(k): [m for m in v if isinstance(m, str) and _MA_DRIVE.match(m)][:GIU_TOI_DA] for k, v in gm.items() if isinstance(v, list)}
            self._so = {'nguon': nguon, 'lan': {'luc': lan.get('luc') or 0, 'ma': lan.get('ma'), 'ngay': str(lan.get('ngay') or '')}, 'mat': mat[-500:],
                        'xong': j['xong'] if isinstance(j.get('xong'), (int, float)) else 0,      # lượt kéo thành công trọn gần nhất (xem _keo_het)
                        'ghim': ghim, 'rut_cho': rc, 'rut_lan': {'luc': rl.get('luc') if isinstance(rl.get('luc'), (int, float)) else 0,
                                                                 'so': rl.get('so') if isinstance(rl.get('so'), int) else 0},
                        'goc_id': {str(k): v for k, v in gi.items() if isinstance(v, str) and _MA_DRIVE.match(v)},
                        'giu_ma': {k: v for k, v in gm.items() if v}}      # {phạm vi: mã đang giữ vì rút chưa chạy}, xem _keo_het
        return self._so

    def _ghi_so(self):
        with self._so_khoa:
            os.makedirs(self.goc, exist_ok=True)
            gat.ghi_json(os.path.join(self.goc, SO), dict(self._so, v=2), bak=True, ma_hoa='utf-8', xuong_dong='\n', ensure_ascii=False)

    # ---------- ghim thư mục con theo mã Drive ----------
    def ghim(self):
        """{thư mục ở kho: {tên thư mục con đã gọn: tên ghim, hay None khi hai thư mục đang trùng tên}} theo lượt liệt kê gần nhất.
        Mục lục (tai_lieu.DRIVE_GHIM) gọi cho mỗi file nên giữ sẵn, chỉ dựng lại khi bảng ghim đổi."""
        b = self._bang
        if b is None:
            b = {}
            with self._so_khoa:
                for dich, bang in self._doc_so()['ghim'].items():
                    m = {}
                    for x in bang.values():
                        k = _gon_ten(x['ten'])
                        m[k] = None if k in m else x['goc']
                    b[dich] = m
            self._bang = b
        return b

    def doi_ten(self):
        """Thư mục con đang mang tên khác tên đã ghim: [(thư mục ở kho, mã, tên ghim, tên hiện giờ)]."""
        return [(dich, i, x['goc'], x['ten']) for dich, bang in sorted(self._doc_so()['ghim'].items()) for i, x in sorted(bang.items())
                if _gon_ten(x['ten']) != _gon_ten(x['goc'])]

    def trung_ten(self):
        """Tên thư mục con đang có hai thư mục trở lên mang: [(thư mục ở kho, tên)]."""
        ra = []
        for dich, bang in sorted(self._doc_so()['ghim'].items()):
            dem = {}
            for x in bang.values():
                dem.setdefault(_gon_ten(x['ten']), []).append(x['ten'])
            ra += [(dich, v[0]) for _k, v in sorted(dem.items()) if len(v) > 1]
        return ra

    def ma_cong_ty(self):
        """Mã Drive của mọi thứ phòng này kéo về kho công ty: thư mục đã chọn, thư mục con, file. Bàn Việc không được kéo lại những mục này
        (chia_se.cs_chia): không có bản thứ hai, và tài liệu đã rút không quay lại qua lối khác."""
        so = self._doc_so()
        with self._so_khoa:
            ra = set(so['goc_id'].values())
            for bang in so['ghim'].values():
                ra.update(bang)
        return ra | set(self._doc_ma())

    def _ma_goc(self, rc, ng):
        """Mã Drive của chính thư mục đã chọn: liệt kê thư mục cha rồi tìm đúng tên. Thư mục ở gốc Drive dùng chung thì không có."""
        if ng['noi'] == 'ma':
            with self._so_khoa:
                self._so['goc_id'][self._pv(ng)] = ng['folder_id']
            return
        if not ng.get('duong') or ng['noi'] == 'chung' and '/' not in ng['duong']:
            return
        cha, _, ten = ng['duong'].rpartition('/')
        ma, ra = self._chay_ra(self.lenh_thu_muc(rc, dict(ng, duong=cha)), 300)
        j = self._json(ra) if ma == 0 else None
        if not isinstance(j, list):
            return
        ids = [x['ID'] for x in j if isinstance(x, dict) and x.get('IsDir') and x.get('Name') == ten and _MA_DRIVE.match(str(x.get('ID') or ''))]
        if len(ids) == 1:
            with self._so_khoa:
                self._so['goc_id'][ng['dich']] = ids[0]

    def _ghim_thu_muc(self, rc, ng):
        """Liệt kê các thư mục con của một thư mục đã chọn kèm mã Drive; mã mới thì ghim tên đang có, mã cũ giữ tên đã ghim.
        Thư mục bàn theo mã: ghim chính nó (mã đã biết, tên bàn), không liệt kê gì."""
        if ng['noi'] == 'ma':
            with self._so_khoa:
                bang = self._doc_so()['ghim'].setdefault(ng['dich'], {})
                bang[ng['folder_id']] = {'goc': (bang.get(ng['folder_id']) or {}).get('goc') or ng['con'], 'ten': ng['con']}
                self._bang = None
            return
        ma, ra = self._chay_ra(self.lenh_thu_muc(rc, ng), 300)
        j = self._json(ra) if ma == 0 else None
        if not isinstance(j, list):
            return
        moi = {x['ID']: x['Name'] for x in j if isinstance(x, dict) and x.get('IsDir') and _MA_DRIVE.match(str(x.get('ID') or ''))
               and isinstance(x.get('Name'), str) and x['Name']}
        with self._so_khoa:
            cu = self._doc_so()['ghim'].get(ng['dich'], {})
            self._so['ghim'][ng['dich']] ={i: {'goc': cu[i]['goc'] if i in cu else ten, 'ten': ten} for i, ten in moi.items()}
            self._bang = None

    # ---------- kho đã rút: file không còn trên Drive thì ra khỏi mục lục, không xoá ----------
    def _rut(self, ng, ds, now, duoc):
        """Chuyển các file ở kho của một thư mục đã chọn mà lượt liệt kê `ds` ({mã: [thư mục ở kho, đường dẫn trên Drive]}) không còn thấy
        sang Luu-tru\\_Drive-rut\\<ngày>\\<thư mục>. Trả về số file đã chuyển; None khi dừng vì quá nhiều (ghi vào rut_cho để báo)."""
        goc, dich, pre = self._kho_ng(ng), self._pv(ng), (ng['con'] + '/') if ng.get('con') else ''
        if not os.path.isdir(goc):
            return 0
        con = {'/'.join(_so_ten(p) for p in v[1][len(pre):].split('/')) for v in ds.values() if v[1].startswith(pre)}
        bo, tong = [], 0
        for d, _thu, tep in os.walk(goc):
            for f in tep:
                tong += 1
                rel = os.path.relpath(os.path.join(d, f), goc)
                if '/'.join(_so_ten(p) for p in rel.split(os.sep)) not in con:
                    bo.append(rel)
        nhieu = bool(bo) and (not ds or (len(bo) >= RUT_TOI_THIEU and len(bo) >= RUT_TI_LE * tong))
        if nhieu and not duoc:
            self._so['rut_cho'][dich] = {'so': len(bo), 'tong': tong, 'luc': int(now)}
            return None
        self._so['rut_cho'].pop(dich, None)
        den_goc, n = self._kho_ng(ng, os.path.join(self.rut, time.strftime('%Y-%m-%d', time.localtime(now)))), 0
        for rel in bo:
            den = os.path.join(den_goc, rel)
            k, goc_ten, duoi = 1, *os.path.splitext(den)
            while os.path.exists(den):
                k += 1
                den = '%s (%d)%s' % (goc_ten, k, duoi)
            try:
                os.makedirs(os.path.dirname(den), exist_ok=True)
                os.replace(os.path.join(goc, rel), den)
                n += 1
            except OSError:
                self.bao_loi()
        return n

    def _nhan_ten(self):
        """Người điều hành nhận tên mới của các thư mục bị đổi tên: ghim lại theo tên đang có."""
        n = 0
        with self._so_khoa:
            for bang in self._doc_so()['ghim'].values():
                for x in bang.values():
                    if _gon_ten(x['ten']) != _gon_ten(x['goc']):
                        x['goc'] = x['ten']
                        n += 1
            self._bang = None
            if n:
                self._ghi_so()
        return n

    def _doc_ma(self):
        if self._ban_ma is None:
            try:
                with open(os.path.join(self.goc, MA), encoding='utf-8') as f:
                    j = json.load(f)
                m = j.get('ma') if isinstance(j, dict) else None
            except (OSError, ValueError):
                m = None
            self._ban_ma = {k: v for k, v in m.items() if _MA_DRIVE.match(str(k)) and isinstance(v, list) and len(v) == 2
                            and all(isinstance(s, str) for s in v)} if isinstance(m, dict) else {}
        return dict(self._ban_ma)

    def _ghi_ma(self, ban):
        os.makedirs(self.goc, exist_ok=True)
        gat.ghi_json(os.path.join(self.goc, MA), {'v': 1, 'ma': ban}, ma_hoa='utf-8', xuong_dong='\n', ensure_ascii=False)
        self._ban_ma = dict(ban)

    # ---------- lệnh rclone ----------
    def _nk(self):
        return ['--log-file', self.nhat_ky, '--log-level', 'NOTICE'] if self.nhat_ky else []

    @staticmethod
    def _co(ng):
        return {'chia-se': ['--drive-shared-with-me'], 'chung': ['--drive-team-drive', ng.get('drive_id', '')],
                'ma': ['--drive-root-folder-id', ng.get('folder_id', '')]}.get(ng['noi'], [])

    def _o(self, ng):
        return '%s:%s' % (self.remote, ng['duong'])

    @staticmethod
    def _pv(ng):
        """Phạm vi của một nguồn trong kho: "<thư mục ở kho>", hay "<thư mục ở kho>/<bàn>" với thư mục bàn theo mã."""
        return ng['dich'] + ('/' + ng['con'] if ng.get('con') else '')

    def _kho_ng(self, ng, goc=None):
        """Chỗ trên ổ của một nguồn: <goc>\\<thư mục ở kho>, thêm \\<bàn> với thư mục bàn theo mã."""
        return os.path.join(goc or self.goc, *self._pv(ng).split('/'))

    @staticmethod
    def _trong(ng, v):
        """Một mục của sổ mã ([thư mục ở kho, đường dẫn]) thuộc nguồn này."""
        return v[0] == ng['dich'] and (not ng.get('con') or v[1].split('/')[0] == ng['con'])

    def _chi_ban_cau_hinh(self, bang=None):
        """Trần kéo hiệu lực: drive_chi_ban trong cau-hinh.json ([] khi không giới hạn; None khi hỏng), cộng (B36) các bàn có máy đã duyệt
        mà bảng nhân sự có dòng ĐỦ/ĐÃ LÀM đúng mã. bang: tên bàn các dòng đó của lần đọc đang làm; mặc định lần đọc thành công gần nhất.
        [] và None giữ nguyên nghĩa: không thêm bàn nào vào đó. Mọi chỗ dùng trần (kéo, lọc, thu_muc_drive, giao_dien_moi) đi qua đây."""
        try:
            v = self.chi_ban() or []
        except Exception:
            self.bao_loi()
            return None
        v = [v] if isinstance(v, str) else v
        if not isinstance(v, (list, tuple)):
            return None
        ds = [unicodedata.normalize('NFC', str(x)) for x in v]
        if not all(_TEN_BAN.fullmatch(x) and x.strip(' .') == x for x in ds):
            return None
        bang = getattr(self, '_bang_ds', None) if bang is None else bang
        if not ds or not bang:
            return ds
        try:
            them = set(self.da_duyet() or ()) & set(bang)
        except Exception:
            self.bao_loi()
            return ds
        return ds + sorted(b for b in them if b not in ds)

    def ds_chi_ban(self):
        """Các thư mục bàn được kéo trong thư mục làm việc: [] khi không giới hạn; None khi không kéo bàn nào (cấu hình hỏng, hay theo bảng điều
        khiển nhân sự mà bảng chưa đọc được lần nào hoặc không còn bàn nào). Theo bảng: các bàn của bảng, trong trần drive_chi_ban nếu có."""
        tran, cf = self._chi_ban_cau_hinh(), self.cau_hinh_bang()
        if cf is None:
            return tran
        if cf is False or tran is None or self._bang_ds is None:
            return None
        return [b for b in self._bang_ds if not tran or b in tran] or None

    def cau_hinh_bang(self):
        """drive_bang_nhan_su: {'bang', 'ten', 'thu_muc'}; None khi không bật; False khi hỏng (không kéo bàn nào)."""
        try:
            v = self.bang_nhan_su()
        except Exception:
            self.bao_loi()
            return False
        if not v:
            return None
        if not isinstance(v, dict):
            return False
        b, t, m = str(v.get('bang') or ''), unicodedata.normalize('NFC', str(v.get('ten') or '')), str(v.get('thu_muc') or '')
        if not (_MA_DRIVE.match(b) and _MA_DRIVE.match(m) and _TEN_BAN.fullmatch(t) and t.strip(' .') == t):
            return False
        # B36: trang_ghi (tuỳ chọn) là địa chỉ trang xác nhận của tài khoản mẹ; sai mẫu thì '' (chỉ mất nút, không hỏng phần kéo)
        return {'bang': b, 'ten': t, 'thu_muc': m, 'trang_ghi': drive_nhac.trang_ghi_hop_le(v.get('trang_ghi'))}

    def lenh_bang(self, rc, cf):
        """Ba lệnh chỉ đọc cho bảng điều khiển nhân sự: tìm Sheet ở gốc Drive của tôi (đúng tên, để so mã), đọc trang đầu thành CSV,
        liệt kê thư mục con ngay dưới 01_LamViec_NhanSu theo mã (để so mã thư mục bàn)."""
        ten = cf['ten'] + '.csv'
        loc = ['--filter', '+ /' + ten, '--filter', '- **']
        return ([rc, 'lsjson', self.remote + ':', '--files-only', '--max-depth', '1', '--no-mimetype', '--drive-export-formats', 'csv', '--drive-skip-shortcuts']
                + loc + self._nk(),
                [rc, 'cat', '%s:%s' % (self.remote, ten), '--drive-export-formats', 'csv'] + self._nk(),
                [rc, 'lsjson', self.remote + ':', '--dirs-only', '--no-mimetype', '--no-modtime', '--drive-skip-shortcuts', '--drive-root-folder-id', cf['thu_muc'],
                 '-M', '--drive-metadata-permissions', 'read'] + self._nk())      # B69: kèm quyền của từng thư mục bàn (chỉ đọc)

    def _doc_bang(self, rc, cf):
        """Đọc bảng điều khiển nhân sự: ([(bàn, mã thư mục)], None), hay (None, lý do). Chỉ nhận dòng có trạng thái ĐỦ hay ĐÃ LÀM, tên bàn dùng
        được, và mã đúng là thư mục con trực tiếp, duy nhất mang tên đó trong 01_LamViec_NhanSu. Không giữ Gmail."""
        tim, doc, con = self.lenh_bang(rc, cf)
        ma, ra = self._chay_ra(tim, 120)
        j = self._json(ra) if ma == 0 else None
        if not isinstance(j, list):
            return None, 'không liệt kê được gốc Drive (mã %s)' % ma
        ids = [x.get('ID') for x in j if isinstance(x, dict) and not x.get('IsDir') and unicodedata.normalize('NFC', str(x.get('Name') or '')) == cf['ten'] + '.csv']
        if ids != [cf['bang']]:
            return None, 'không thấy đúng bảng điều khiển ở gốc Drive (tên hay mã không khớp)'
        ma, ra = self._chay_ra(doc, 120)
        if ma != 0:
            return None, 'không đọc được bảng (mã %s)' % ma
        dong = list(csv.reader(io.StringIO((ra or b'').decode('utf-8-sig', 'replace') if isinstance(ra, (bytes, bytearray)) else str(ra or ''))))
        if not dong or tuple(unicodedata.normalize('NFC', c.strip()) for c in dong[0][:len(BANG_COT)]) != BANG_COT:
            return None, 'bảng không đúng mẫu (tiêu đề cột)'
        cot_ht = next((i for i, c in enumerate(dong[0]) if unicodedata.normalize('NFC', c.strip()) == BANG_HO_TEN), None)
        ma, ra = self._chay_ra(con, 120)
        j = self._json(ra) if ma == 0 else None
        if not isinstance(j, list):
            return None, 'không liệt kê được 01_LamViec_NhanSu theo mã (mã %s)' % ma
        theo_ten, quyen = {}, {}
        for x in j:
            if isinstance(x, dict) and x.get('IsDir') and _MA_DRIVE.match(str(x.get('ID') or '')):
                n = unicodedata.normalize('NFC', str(x.get('Name') or ''))
                theo_ten.setdefault(n, []).append(x['ID'])
                quyen[n] = quyen_sua(x)
        self._doc_quyen = {_gon_ten(n): q for n, q in quyen.items() if len(theo_ten[n]) == 1}   # B69: hai thư mục cùng tên thì không biết
        chon, ho_ten, so_trung = {}, {}, []
        co_ban, co_gmail = set(), set()                                      # B36: mọi dòng, mọi trạng thái (data-model mục 4)
        for n, r in enumerate(dong[1:], 2):                                 # n: số dòng trên trang tính (tiêu đề là dòng 1)
            ht = drive_nhac.ho_ten_hop_le(r[cot_ht]) if cot_ht is not None and cot_ht < len(r) else None
            o = unicodedata.normalize('NFC', r[cot_ht]).strip() if cot_ht is not None and cot_ht < len(r) else ''   # ô thô để so trùng, như Apps Script
            r = (r + [''] * len(BANG_COT))[:len(BANG_COT)]
            ban, fid, tt =unicodedata.normalize('NFC', r[0].strip()), r[2].strip(), unicodedata.normalize('NFC', r[3].strip())
            ten_dung = bool(_TEN_BAN.fullmatch(ban)) and ban.strip(' .') == ban and not ban.startswith(('_', '.'))
            if o:                                                            # mọi dòng có họ tên, mọi trạng thái, kể cả ô Bàn trống hay sai luật
                so_trung.append((('ban', ban) if ten_dung else ('dong', n), o))
            if _gon_ten(ban):
                co_ban.add(_gon_ten(ban))
            co_gmail.update(g for g in (drive_nhac.gmail_rut_gon(r[1]), drive_nhac.gmail_rut_gon(drive_nhac.gmail_chuan(o))) if '@' in g)
            if not ban and not fid:
                continue
            if not tt.startswith(BANG_XONG) or not ten_dung or not _MA_DRIVE.match(fid):
                continue
            if theo_ten.get(ban) != [fid]:
                continue
            chon[ban] = None if ban in chon and chon[ban] != fid else fid       # một bàn hai mã khác nhau: không nhận
            if ht:
                ho_ten.setdefault(ban, ht)
        ds = sorted((b, m) for b, m in chon.items() if m)
        self._doc_ho_ten = {b: ho_ten[b] for b, _m in ds if b in ho_ten}     # trả kèm ngoài chữ ký cũ; _dong_bo_bang giữ lại khi đọc thành công
        self._doc_dong = {'ban': co_ban, 'gmail': co_gmail, 'thu_muc': {_gon_ten(n) for n in theo_ten}}   # F4: thư mục con có sẵn
        try:
            self._doc_trung = drive_nhac.ban_trung_gmail(so_trung)
        except Exception:
            self.bao_loi()
            self._doc_trung = None                                           # chiều đóng: không gửi Gmail chuẩn cho bàn nào; Drive vẫn kéo
        return ds, None

    def ho_ten_ban(self):
        """Spec 018: {tên thư mục bàn: họ và tên} của lần đọc bảng thành công gần nhất, bản chép. Chỉ cho máy chủ tính Gmail chuẩn của bàn."""
        return dict(self._bang_ho_ten)

    def ho_ten_va_trung(self):
        """Spec 019: (ho_ten_ban(), ban_trung_gmail()) cho gmail_ban, cùng của một lần đọc bảng: đọc cả cặp trong _cap_khoa, như _dong_bo_bang
        gán cả cặp trong khoá đó. Không có khoá thì bàn vừa đổi họ tên có thể nhận họ tên cũ kèm tập trùng mới, tức Gmail chuẩn bàn khác đang giữ."""
        with self._cap_khoa:
            bang, t = dict(self._bang_ho_ten), self._bang_trung
        return bang, None if t is None else set(t)

    def bang_dong(self):
        """B36: {'ban': set tên bàn gọn, 'gmail': set Gmail rút gọn (ô Gmail và Gmail chuẩn từ ô Họ và tên)} của mọi dòng bảng, mọi trạng thái,
        ở lần đọc bảng thành công gần nhất, bản chép; None khi chưa đọc được lần nào. Chỉ để máy chủ biết bàn nào bảng chưa có dòng."""
        d = self._bang_dong
        return None if d is None else {'ban': set(d['ban']), 'gmail': set(d['gmail']), 'thu_muc': set(d.get('thu_muc') or ()), 'luc': self._bang_tt.get('luc') or 0}

    def quyen_ban(self, ten):
        """B69: set Gmail rút gọn có quyền sửa thư mục bàn `ten` ở lần đọc bảng thành công gần nhất; None khi chưa biết (chưa đọc được,
        rclone không trả quyền, không có hay trùng tên thư mục). Chỉ trong bộ nhớ: không vào sổ, thẻ hay nhật ký."""
        return (self._bang_quyen or {}).get(_gon_ten(ten))

    def ma_ban(self):
        """B36: {bàn: mã thư mục bàn} mọi dòng ĐỦ/ĐÃ LÀM đúng mã của lần đọc bảng thành công gần nhất (cả bàn bị chặn kéo), bản chép.
        Để máy chủ gửi riêng cho bàn tự đăng ký chưa xác minh mã thư mục của chính nó (Bàn Việc tìm thư mục trên ổ Drive theo mã)."""
        return dict(self._bang_ma)

    def ban_trung_gmail(self):
        """Spec 019: set nhãn ('ban', tên) hay ('dong', N) trùng Gmail chuẩn của lần đọc bảng thành công gần nhất, bản chép; None: chặn hết."""
        t = self._bang_trung
        return None if t is None else set(t)

    @staticmethod
    def _khoa_ng(ng):
        return ng['noi'], ng['duong'], ng.get('drive_id'), ng.get('con'), ng.get('folder_id')

    def _dong_bo_bang(self, rc, cf, now):
        """Đặt các thư mục bàn theo mã đúng như bảng điều khiển nhân sự (trong trần drive_chi_ban); các nguồn khác giữ nguyên.
        Bảng không đọc được: giữ nguyên, ghi lý do. Gọi khi đang giữ khoá kéo."""
        self._bang_thu = now
        ds, loi = self._doc_bang(rc, cf)
        if ds is None:
            self._bang_tt = dict(self._bang_tt, loi=loi)
            return
        tran = self._chi_ban_cau_hinh([b for b, _ in ds])
        try:
            chan = set(self.chan() or ())
        except Exception:                       # không biết bàn nào bị chặn: lượt này không kéo bàn nào theo bảng
            self.bao_loi()
            chan = {b for b, _ in ds}
        duoc = [(b, m) for b, m in ds if tran is not None and (not tran or b in tran) and b not in chan][:TOI_DA_BAN]
        moi = [{'ten': drive_nhac.LAM + '/' + b, 'duong': '', 'noi': 'ma', 'dich': drive_nhac.LAM, 'con': b, 'folder_id': m} for b, m in duoc]
        with self._so_khoa:
            so = self._doc_so()
            giu = [ng for ng in so['nguon'] if ng['noi'] != 'ma']
            if any(drive_nhac._gon(ten_dich(ng['duong'] or ng['ten'])) == drive_nhac._gon(drive_nhac.LAM) for ng in giu):
                self._bang_tt = dict(self._bang_tt, loi='đang chọn cả thư mục 01_LamViec_NhanSu; bỏ chọn thư mục đó thì máy mới kéo thư mục bàn theo bảng')
                return
            kq = giu + moi
            if [self._khoa_ng(x) for x in so['nguon']] != [self._khoa_ng(x) for x in kq]:
                so['nguon'] = kq
                self._dem = None
                try:
                    self._ghi_so()
                except OSError:
                    self.bao_loi()
        self._bang_ds = [b for b, _ in ds]
        self._bang_ma = dict(ds)
        self._bang_quyen = self._doc_quyen
        self._bang_dong = self._doc_dong
        with self._cap_khoa:                    # cặp họ tên, tập trùng đổi cùng lúc (xem ho_ten_va_trung)
            self._bang_trung = None if self._doc_trung is None else set(self._doc_trung)
            self._bang_ho_ten = dict(self._doc_ho_ten)
        self._bang_tt ={'luc': int(now), 'ban': [b for b, _ in duoc], 'ngoai': len(ds) - len(duoc), 'loi': ''}

    def _loc(self, ng):
        """Luật lọc rclone cho một thư mục đã chọn: chỉ thư mục làm việc của nhân sự (01_LamViec_NhanSu) bị giới hạn theo drive_chi_ban.
        Thư mục bàn theo mã: bàn không thuộc drive_chi_ban (hay cấu hình hỏng) thì không kéo gì."""
        if ng.get('con'):
            ds = self.ds_chi_ban()
            return [] if ds == [] or (ds and ng['con'] in ds) else ['--filter', '- **']
        if drive_nhac._gon(ten_dich(ng.get('duong') or ng.get('dich') or '')) != drive_nhac._gon(drive_nhac.LAM):
            return []
        ds = self.ds_chi_ban()
        if ds == []:
            return []
        return [a for x in (ds or []) for a in ('--filter', '+ /%s/**' % x)] + ['--filter', '- **']

    @staticmethod
    def _nguon_cu(ng):
        """Bản trước gọi lệnh kéo bằng tên một thư mục trong Drive của tôi: vẫn nhận."""
        return ng if isinstance(ng, dict) else {'ten': ng, 'duong': ng, 'noi': 'toi', 'dich': ten_dich(ng)}

    def lenh_keo(self, rc, ng, ngay):
        """Lệnh rclone cho một lượt kéo một thư mục. `copy` không xoá gì ở đích; bản bị thay được chuyển vào thư mục của ngày hôm đó trước khi bản mới vào."""
        ng = self._nguon_cu(ng)
        return [rc, 'copy', self._o(ng), self._kho_ng(ng), '--backup-dir', self._kho_ng(ng, os.path.join(self.cu, ngay)),
                '--drive-export-formats', XUAT, '--drive-skip-shortcuts', '--transfers', '4'] + BO_CHAY + self._loc(ng) + self._co(ng) + self._nk()

    def lenh_liet_ke(self, rc, ng):
        """Danh sách mọi file của một thư mục, kèm mã Drive của từng file (mã nằm trong link)."""
        return [rc, 'lsjson', self._o(ng), '-R', '--files-only', '--no-mimetype', '--drive-export-formats', XUAT, '--drive-skip-shortcuts'] + BO_CHAY + self._loc(ng) + self._co(ng) + self._nk()

    def lenh_thu_muc(self, rc, ng):
        """Các thư mục con ngay dưới một thư mục đã chọn, kèm mã Drive (mã không đổi khi thư mục bị đổi tên)."""
        return [rc, 'lsjson', self._o(ng), '--dirs-only', '--no-mimetype', '--no-modtime', '--drive-skip-shortcuts'] + self._loc(ng) + self._co(ng) + self._nk()

    def lenh_lay_mot(self, rc, ng, ds, ngay):
        """Lấy riêng vài file của một thư mục (đường dẫn ghi trong file `ds`), không đi hết thư mục. Chỉ lấy file có mã trong _ma.json,
        mà lệnh liệt kê đã bỏ file chạy được, nên không cần lọc thêm ở đây."""
        return [rc, 'copy', self._o(ng), self._kho_ng(ng), '--files-from-raw', ds, '--no-traverse', '--backup-dir', self._kho_ng(ng, os.path.join(self.cu, ngay)),
                '--drive-export-formats', XUAT, '--drive-skip-shortcuts'] + self._co(ng) + self._nk()

    def lenh_tim(self, rc, ng):
        """Hỏi Drive xem thư mục có ở đó không: mã thoát 0 là có, 3 là không thấy."""
        return [rc, 'lsf', self._o(ng), '--dirs-only', '--max-depth', '1'] + self._co(ng)

    def _dem_goi(self):
        nay = time.strftime('%Y-%m-%d')
        self._goi = {'ngay': nay, 'so': (self._goi['so'] if self._goi['ngay'] == nay else 0) + 1}

    def _chay(self, lenh, het_gio):
        self._dem_goi()
        try:
            return self.chay(lenh, het_gio)
        except Exception as e:
            if type(e).__name__ == 'TimeoutExpired':
                return -2
            self.bao_loi()
            return -1

    def _chay_ra(self, lenh, het_gio):
        if not self.chay_ra:
            return -1, b''
        self._dem_goi()
        try:
            return self.chay_ra(lenh, het_gio)
        except Exception as e:
            if type(e).__name__ != 'TimeoutExpired':
                self.bao_loi()
            return -1, b''

    @staticmethod
    def _json(ra):
        try:
            return json.loads(ra.decode('utf-8', 'replace') if isinstance(ra, (bytes, bytearray)) else (ra or ''))
        except ValueError:
            return None

    # ---------- chọn thư mục: tự tìm ở Drive của tôi, Được chia sẻ với tôi, Drive dùng chung ----------
    def _drives(self, rc):
        ma, ra = self._chay_ra([rc, 'backend', 'drives', self.remote + ':'], 60)
        j = self._json(ra) if ma == 0 else None
        return [{'id': x['id'], 'name': str(x.get('name') or '')} for x in j if isinstance(x, dict) and _MA_DRIVE.match(str(x.get('id') or ''))] if isinstance(j, list) else []

    def _tim_nguon(self, rc, ten, drives):
        if chuan(ten).strip() in CHIA_SE:
            return {'ten': ten, 'duong': '', 'noi': 'chia-se'}
        for noi in ('toi', 'chia-se'):
            ng = {'ten': ten, 'duong': ten, 'noi': noi}
            if self._chay(self.lenh_tim(rc, ng), 60) == 0:
                return ng
        dau, _, sau = ten.partition('/')
        if not drives:
            drives.extend(self._drives(rc) or [None])        # None: đã hỏi, tài khoản không có Drive dùng chung nào
        for d in drives:
            if d and chuan(d['name']).strip() == chuan(dau).strip():
                ng = {'ten': ten, 'duong': sau, 'noi': 'chung', 'drive_id': d['id']}
                if self._chay(self.lenh_tim(rc, ng), 60) == 0:
                    return ng
        return None

    @staticmethod
    def la_ban(ten):
        """Tên gõ vào là một thư mục bàn: "<...>/01_LamViec_NhanSu/<bàn>"."""
        p = ten.split('/')
        return len(p) >= 2 and drive_nhac._gon(p[-2]) == drive_nhac._gon(drive_nhac.LAM)

    def _tim_ban(self, rc, ten):
        """Mã Drive của đúng thư mục bàn "<...>/01_LamViec_NhanSu/<bàn>": trong thư mục cha nếu tài khoản thấy được, không thì trong Được chia sẻ với
        tôi (tài khoản chỉ được chia sẻ riêng thư mục bàn). Danh sách chỉ hỏi đúng tên bàn (luật lọc), không ghi tên thư mục nào khác.
        Thư mục cha có trong Drive của tôi (tài khoản chủ, gõ đủ đường dẫn) mà không thấy đúng một thư mục bàn trong đó thì báo lỗi, không tìm
        thư mục cùng tên ở Được chia sẻ với tôi.
        Trả về (nguồn, None) hay (None, lời báo): không thấy, trùng tên, ngoài drive_chi_ban thì không chọn gì, không tự mở rộng."""
        cha, _, ban = ten.rpartition('/')
        ban = unicodedata.normalize('NFC', ban)
        if not _TEN_BAN.fullmatch(ban) or ban.strip(' .') != ban or ban.startswith(('_', '.')):
            return None, 'Tên thư mục bàn “%s” không dùng được.' % ban
        chi = self.ds_chi_ban()
        if chi is None:
            return None, 'drive_chi_ban trong cau-hinh.json không dùng được: sửa trước khi chọn thư mục bàn.'
        if chi and ban not in chi:
            return None, 'Thư mục bàn “%s” không thuộc phạm vi thí điểm (drive_chi_ban: %s).' % (ban, ', '.join(chi))
        loc = ['--filter', '+ /%s/**' % ban, '--filter', '- **']
        hoi = [[rc, 'lsjson', '%s:%s' % (self.remote, cha), '--dirs-only', '--no-mimetype', '--no-modtime', '--drive-skip-shortcuts'] + loc + them + self._nk()
               for them in ([], ['--drive-shared-with-me'])]
        hoi.append([rc, 'lsjson', self.remote + ':', '--dirs-only', '--no-mimetype', '--no-modtime', '--drive-skip-shortcuts', '--drive-shared-with-me'] + loc + self._nk())
        for i, lenh in enumerate(hoi):
            ma, ra = self._chay_ra(lenh, 120)
            j = self._json(ra) if ma == 0 else None
            ids = sorted({x['ID'] for x in j if isinstance(x, dict) and x.get('IsDir') and unicodedata.normalize('NFC', str(x.get('Name') or '')) == ban
                          and _MA_DRIVE.match(str(x.get('ID') or ''))}) if isinstance(j, list) else []
            if len(ids) > 1:
                return None, ('Thấy %d thư mục tên “%s” mà tài khoản đọc tài liệu xem được. Chỉ chia sẻ đúng một thư mục bàn cho tài khoản này, '
                              'hay đổi tên thư mục kia.' % (len(ids), ban))
            if ids:
                return {'ten': drive_nhac.LAM + '/' + ban, 'duong': '', 'noi': 'ma', 'dich': drive_nhac.LAM, 'con': ban, 'folder_id': ids[0]}, None
            if i == 0 and isinstance(j, list):         # thư mục cha có trong Drive của tôi: chỉ tìm trong đó
                return None, ('Không thấy thư mục bàn “%s” trong “%s” (Drive của tôi). Kiểm lại tên trên Drive rồi chọn lại; máy không tìm thư mục '
                              'cùng tên ở Được chia sẻ với tôi.' % (ban, cha))
        return None, ('Không thấy thư mục bàn “%s” mà tài khoản đọc tài liệu xem được. Chủ thư mục chia sẻ quyền Người xem thư mục '
                      '01_LamViec_NhanSu/%s cho tài khoản này rồi chọn lại.' % (ban, ban))

    def _dat_cho(self, nguon):
        """Thư mục ở kho cho từng nguồn: nguồn đã chọn từ trước giữ chỗ cũ, nguồn mới lấy tên không trùng với thư mục nào đang có."""
        cu = self._doc_so()['nguon']
        try:
            co = {x.lower() for x in os.listdir(self.goc)}
        except OSError:
            co = set()
        dung = set()
        for ng in nguon:
            if ng.get('con'):                    # thư mục bàn theo mã: chỗ cố định 01_LamViec_NhanSu\<bàn>
                continue
            c = next((x for x in cu if (x['noi'], x['duong'], x.get('drive_id')) == (ng['noi'], ng['duong'], ng.get('drive_id'))), None)
            if c and c['dich'].lower() not in dung:
                ng['dich'] = c['dich']
                dung.add(c['dich'].lower())
        giu = {x['dich'].lower() for x in nguon if x.get('dich')}
        for ng in nguon:
            if ng.get('dich'):
                continue
            goc = ten_dich(ng['duong']) if ng['duong'] else ('Chia se voi toi' if ng['noi'] == 'chia-se' else ten_dich(ng['ten'].split('/')[0]))
            goc = ('Drive ' + goc) if goc.startswith(('_', '.')) else goc
            ten, k = goc, 1
            while ten.lower() in dung or ten.lower() in giu or ten.lower() in co:
                k += 1
                ten = '%s (%d)' % (goc, k)
            ng['dich'] = ten
            dung.add(ten.lower())
        return nguon

    # ---------- kéo về ----------
    def _liet_ke(self, rc, ng):
        """Mã Drive của từng file trong một thư mục đã chọn: {mã: [thư mục ở kho, đường dẫn]}, hoặc None khi rclone không liệt kê được."""
        ma, ra = self._chay_ra(self.lenh_liet_ke(rc, ng), 900)
        j = self._json(ra) if ma == 0 else None
        if not isinstance(j, list):
            return None
        pre = (ng['con'] + '/') if ng.get('con') else ''
        return {x['ID']: [ng['dich'], pre + x['Path']] for x in j if isinstance(x, dict) and not x.get('IsDir') and _MA_DRIVE.match(str(x.get('ID') or ''))
                and isinstance(x.get('Path'), str) and x['Path']}

    def _chup_kho(self, ng):
        """{đường dẫn từ thư mục ở kho, so theo _so_ten: (cỡ, giờ sửa)} của mọi tệp ở kho thuộc một thư mục đã chọn: chụp trước và sau lệnh chép."""
        goc, ra = os.path.join(self.goc, ng['dich']), {}
        for d, _con, tep in os.walk(self._kho_ng(ng)):
            for f in tep:
                p = os.path.join(d, f)
                try:
                    st = os.stat(p)
                except OSError:
                    continue
                ra['/'.join(map(_so_ten, os.path.relpath(p, goc).split(os.sep)))] = (st.st_size, st.st_mtime_ns)
        return ra

    def _keo_het(self, rc, nguon, now):
        """Một lượt kéo mọi thư mục đã chọn, rồi ghi lại mã Drive của từng file. Gọi khi đang giữ khoá kéo."""
        ngay = time.strftime('%Y-%m-%d', time.localtime(now))
        if self.nhat_ky:
            try:
                os.makedirs(os.path.dirname(self.nhat_ky), exist_ok=True)       # rclone không tự tạo thư mục của file nhật ký; thiếu là nó dừng ngay
            except OSError:
                pass
        ma_chung, ban, duoc, rut = 0, self._doc_ma(), self._rut_duoc, 0
        self._rut_duoc = False
        tron = bool(nguon)          # lượt thành công trọn: mọi thư mục kéo xong, liệt kê được, và sổ phiên bản ghi được (kho tri thức tính tới lúc này)
        # rút không chạy (chờ người điều hành hay chép hỏng): mã lượt trước của file còn ở kho được giữ trong bảng mã, ghi vào giu_ma để "mất" chỉ đếm một lần
        da_giu = self._doc_so()['giu_ma']
        cu, giu_ma, ung, thay = dict(ban), dict(da_giu), {}, set()
        for ng in nguon:
            if self.chay_ra:
                self._ghim_thu_muc(rc, ng)          # trước khi kéo: file vào kho thì thư mục con đã có tên ghim
                self._ma_goc(rc, ng)
            chup = self._chup_kho(ng) if self.chay_ra else None
            ma = self._chay(self.lenh_keo(rc, ng, ngay), 3600)
            ma_chung = ma_chung or ma
            ds = self._liet_ke(rc, ng) if self.chay_ra else None
            tron = tron and ma == 0 and ds is not None
            if ds is None and chup is not None:
                # liệt kê hỏng (lệnh kéo trả 0 hay hỏng giữa chừng sau khi đã chép xong vài tệp): tệp ở kho vừa đổi hay mất trong lượt này có thể
                # là file khác cùng tên trên Drive, nên mã cũ trỏ tới nó
                # ra khỏi bảng mã và giu_ma (dán link mã đó thì lấy lại từ Drive như mã chưa có, không giao bản ở kho); tệp không đổi thì mã giữ như cũ
                sau = self._chup_kho(ng)
                doi = {p for p in set(chup) | set(sau) if chup.get(p) != sau.get(p)}
                bo_ma = {k for k, v in ban.items() if self._trong(ng, v) and '/'.join(map(_so_ten, v[1].split('/'))) in doi}
                ban = {k: v for k, v in ban.items() if k not in bo_ma}
                pv = self._pv(ng)
                if bo_ma and pv in giu_ma:
                    giu_ma[pv] = [k for k in giu_ma[pv] if k not in bo_ma]
                    if not giu_ma[pv]:
                        del giu_ma[pv]
            if ds is not None:
                pv = self._pv(ng)
                bo = set(da_giu.get(pv, ()))        # đã ghi "mất" ở lượt bắt đầu giữ: không đếm lại
                truoc = [v[1] for k, v in ban.items() if self._trong(ng, v) and k not in ds and k not in bo]     # lượt trước có, giờ không còn trên Drive
                if truoc and len(truoc) < len(ds) + len(truoc):           # cả thư mục biến mất (sai quyền, đổi tên gốc) thì đã có báo kéo hỏng
                    dem = {}
                    for p in truoc:
                        t = p.split('/')[0] if '/' in p else ''
                        dem[t] = dem.get(t, 0) + 1
                    self._so.setdefault('mat', []).extend({'luc': int(now), 'dich': ng['dich'], 'thu': t, 'so': n} for t, n in sorted(dem.items()))
                ban = {k: v for k, v in ban.items() if not self._trong(ng, v)}
                ban.update(ds)
                tron = self._ghi_ban(ng, ds, now, tron=True, ep=duoc and ma == 0) and tron
                n = self._rut(ng, ds, now, duoc) if ma == 0 else None
                rut += n or 0
                giu_ma.pop(pv, None)
                thay.update(ds)
                if n is None:           # file còn ở kho, đường dẫn chưa có mã nào trong danh sách mới chiếm
                    co = {'/'.join(map(_so_ten, v[1].split('/'))) for v in ds.values()}
                    if chup is not None:            # tệp ở kho vừa đổi trong lượt (lệnh kéo chép file khác vào chỗ cũ): không giữ mã cũ cho nó
                        sau = self._chup_kho(ng)
                        co |= {p for p in set(chup) | set(sau) if chup.get(p) != sau.get(p)}
                    ung[pv] = {k: v for k, v in cu.items() if self._trong(ng, v) and k not in ds and '/'.join(map(_so_ten, v[1].split('/'))) not in co
                               and tim_tep(os.path.join(self.goc, v[0]), v[1])}
        for pv, g in ung.items():       # sau vòng các nguồn: mã có trong danh sách của nguồn nào cùng lượt thì theo danh sách đó, không theo thứ tự nguồn
            g = dict(sorted((k, v) for k, v in g.items() if k not in thay)[:GIU_TOI_DA])     # bảng mã giữ đúng những mã sổ giữ ghi: mã nào cũng chỉ đếm "mất" một lần
            ban.update(g)
            if g:
                giu_ma[pv] = sorted(g)
        giu, giu_pv = {ng['dich'] for ng in nguon}, {self._pv(ng) for ng in nguon}
        try:
            self._ghi_ma({k: v for k, v in ban.items() if v[0] in giu and (v[0] + '/' + v[1].split('/')[0] in giu_pv or v[0] in giu_pv)})
        except OSError:
            self.bao_loi()
        with self._so_khoa:
            self._so['ghim'] = {k: v for k, v in self._so['ghim'].items() if k in giu}
            for d in {ng['dich'] for ng in nguon if ng.get('con')} - {ng['dich'] for ng in nguon if not ng.get('con')}:      # chỉ thư mục bàn theo mã: chỉ ghim chúng
                ma_ban = {ng['folder_id'] for ng in nguon if ng.get('con') and ng['dich'] == d}
                self._so['ghim'][d] = {k: v for k, v in self._so['ghim'].get(d, {}).items() if k in ma_ban}
            self._bang = None
        self._so['rut_cho'] = {k: v for k, v in self._so['rut_cho'].items() if k in giu_pv}
        self._so['giu_ma'] = {k: v for k, v in giu_ma.items() if k in giu_pv}
        with self._so_khoa:
            self._so['goc_id'] = {k: v for k, v in self._so['goc_id'].items() if k in giu_pv}
        if rut:
            self._so['rut_lan'] = {'luc': int(now), 'so': rut}
        self._so['lan'] = {'luc': int(now), 'ma': ma_chung, 'ngay': ngay}
        if tron:
            self._so['xong'] = int(now)
        self._so['mat'] = [x for x in self._so.get('mat') or [] if now - x['luc'] < GIU_MAT][-500:]
        self._dem, self._xong_keo = None, time.time()
        try:
            self._ghi_so()
        except OSError:
            self.bao_loi()
        self._bao_sau_keo()

    def _bao_sau_keo(self):
        try:
            if self.sau_keo:
                self.sau_keo()
        except Exception:
            self.bao_loi()

    def _ghi_ban(self, ng, ds, now, tron, ep=False):
        """Sổ phiên bản theo File ID (thienkhu/phien_ban.py) cho các file một lượt vừa thấy: ds {mã: [thư mục ở kho, đường dẫn trên Drive]}.
        tron: ds là trọn thư mục đã chọn; ep: người điều hành đã bấm Rút theo Drive. Hỏng thì báo lỗi, lượt kéo vẫn xong như cũ.
        Trả về True khi sổ đã ghi được."""
        try:
            goc = os.path.join(self.goc, ng['dich'])
            vao = {}
            for ma, (dich, duong) in ds.items():
                p = tim_tep(goc, duong)
                vao[ma] = (os.path.relpath(p, self.kho) if p else None, dich + '/' + duong)
            phien_ban.ghi(self.kho, vao, now, dich=self._pv(ng) if tron else None, ep=ep)
            return True
        except Exception:
            self.bao_loi()
            return False

    def _co_lo(self):
        try:
            return os.path.getsize(self.nhat_ky) if self.nhat_ky else -1
        except OSError:
            return 0

    def _qua_tai(self, tu):
        """B90: lượt vừa rồi Google có báo quá tải không (429, rateLimitExceeded, 403 quota): đọc phần nhật ký rclone ghi thêm từ byte `tu`."""
        if tu < 0:
            return False
        try:
            with open(self.nhat_ky, 'rb') as f:
                f.seek(tu if tu <= os.path.getsize(self.nhat_ky) else 0)
                return bool(QUA_TAI.search(f.read(4 << 20).decode('utf-8', 'replace')))
        except OSError:
            return False

    def _lam_keo(self, rc, nguon, now):
        if self.nhat_ky:            # B91: rclone chỉ ghi thêm, nhật ký kéo chưa bao giờ xoay (3,8 MB sau ba tuần); quá 5 MB thì thành .1, giữ 5 tệp
            try:
                vong._xoay(self.nhat_ky)
            except OSError:         # một lời gọi rclone khác đang ghi tệp: để lượt sau
                pass
        tu = self._co_lo()
        try:
            cf = self.cau_hinh_bang()
            if cf:                                  # thư mục bàn theo bảng điều khiển nhân sự: đọc bảng trước, kéo theo danh sách mới
                self._dong_bo_bang(rc, cf, now)
                nguon = list(self._doc_so()['nguon'])
            if nguon:
                self._keo_het(rc, nguon, now)
            # Google báo quá tải: lượt theo nhịp kế lùi thêm, gấp đôi mỗi lần, tối đa LUI_TOI_DA; lượt sạch thì về nhịp thường. Kéo ngay không bị lùi.
            self._lui = min(LUI_TOI_DA, max(LUI_DAU, self._lui * 2)) if self._qua_tai(tu) else 0
        except Exception:
            self.bao_loi()
        finally:
            self._keo.release()                 # nhả khoá sau khi kết quả đã ghi xong, để lượt hỏi thăm kế thấy đúng kết quả của lượt kéo này

    def _doc_bang_som(self, rc, cf, now):
        try:
            self._dong_bo_bang(rc, cf, now)
        except Exception:
            self.bao_loi()
        finally:
            self._keo.release()

    def kiem(self, truoc, now):
        so, rc = self._doc_so(), self.rclone()
        co = bool(rc) and bool(self.co_remote())
        self._da_noi = co
        lt = time.localtime(now)
        nay, hm = time.strftime('%Y-%m-%d', lt), (lt.tm_hour, lt.tm_min)
        den_gio = hm >= tuple(self.gio) and so['lan']['ngay'] != nay
        nhip = nhip_keo(now, self.lap, self.lap_ngoai, self.gio_lam)
        trong_gio = bool(nhip) and now - (so['lan']['luc'] or 0) >= nhip + self._lui      # B90: 15 phút trong giờ làm, 60 phút ngoài giờ; lùi thêm khi Google báo quá tải
        cf = self.cau_hinh_bang()
        can = bool(so['nguon']) or (bool(cf) and (self._xin_keo or now - self._bang_thu >= BANG_NHIP))     # chưa có nguồn: vẫn đọc bảng, thưa
        keo = co and can and (self._xin_keo or den_gio or trong_gio) and self.chay and not self.xong()
        if keo and self._som is not None:
            self._som.join(150)                 # lượt đọc bảng sớm đang giữ khoá kéo: chờ nó xong rồi kéo, không bỏ lượt kéo (người điều hành vừa bấm)
        if keo and self._keo.acquire(blocking=False):
            self._xin_keo = False
            threading.Thread(target=self._lam_keo, args=(rc, list(so['nguon']), now), daemon=True).start()
        elif co and cf and self._bang_ds is None and now - self._bang_thu >= 60 and self._keo.acquire(blocking=False):
            # vừa khởi động, chưa đọc được bảng lần nào: chỉ đọc bảng (không kéo tệp) để có họ tên ngay, không chờ giờ kéo
            self._som = threading.Thread(target=self._doc_bang_som, args=(rc, cf, now), daemon=True)
            self._som.start()
        if self._dem is None or self._ngay != nay:
            dich = sorted({self._kho_ng(ng) for ng in so['nguon']})
            hom_nay = os.path.join(self.cu, nay)
            self._dem = (sum(dem_tep(d) for d in dich if os.path.isdir(d)), dem_tep(hom_nay) if os.path.isdir(hom_nay) else 0)
            self._ngay = nay
        lan = so['lan']
        return {'rclone': bool(rc), 'noi': co, 'ung_dung': self._oauth_tt()[0], 'cho_noi': self._noi['tt'] == 'dang-cho', 'loi_noi': self._noi['loi'][:200],
                'chon': bool(so['nguon']),
                'so_nguon': len(so['nguon']), 'dang': self._keo.locked(), 'lan': lan['luc'], 'ma': lan['ma'], 'xong': so['xong'], 'tong': self._dem[0], 'cu': self._dem[1],
                'co_dich': self._dem[0] > 0, 'kiem': now, 'doi_ten': len(self.doi_ten()), 'rut_cho': len(so['rut_cho']),
                'rut_luc': so['rut_lan']['luc'], 'rut_so': so['rut_lan']['so'],
                'tu': (truoc or {}).get('tu') or now if (co and so['nguon']) else 0,      # tu: đủ điều kiện để kéo từ lúc nào, để biết đã trễ bao lâu
                'chi_ban': self.ds_chi_ban(), 'lui': self._lui, 'goi': self._goi['so'] if self._goi['ngay'] == nay else 0,
                'bang': (dict(self._bang_tt, ban=list(self._bang_tt['ban'])) if cf else ('hong' if cf is False else None))}

    def xin_keo(self):
        """B57: một bàn vừa bỏ file qua Bàn Việc. Lượt hỏi thăm kế (mỗi phút) kéo ngay, kể cả ngoài giờ, như dán link một file chưa có mã:
        Bàn Việc không biết mã Drive của file vừa chép vào ổ Drive, nên kéo lại các thư mục đã chọn (rclone chỉ tải file mới hay vừa sửa)."""
        self._xin_keo = True

    # ---------- lấy theo link ----------
    def tim_ma(self, ma):
        """File Drive mang mã này nằm ở đâu trong kho (đường dẫn tương đối từ kho), hoặc None: chưa kéo về, hay không nằm trong thư mục đã chọn."""
        x = self._doc_ma().get(str(ma))
        if not x or x[0] not in {ng['dich'] for ng in self._doc_so()['nguon']}:
            return None
        p = tim_tep(os.path.join(self.goc, x[0]), x[1])
        return os.path.relpath(p, self.kho) if p else None

    def theo_link(self, ma, now=None):
        """Một bàn dán link một file Drive. Trả về ('chua', None) khi máy chủ chưa nối Drive hay chưa chọn thư mục; ('cho', None) khi đang lấy
        file về; ('co', đường dẫn trong kho) khi đã có bản mới; ('khong', None) khi file không nằm trong các thư mục đã chọn."""
        rc, so = self.rclone(), self._doc_so()
        if not (rc and so['nguon'] and self._da_noi and self.chay):
            return 'chua', None
        ma, t = str(ma), time.time()
        if self.xong():                    # đã chuyển trọn lên máy chủ: không lấy từ Drive nữa, chỉ giao bản đã có
            rel = self.tim_ma(ma)
            return ('co', rel) if rel else ('khong', None)
        with self._link_khoa:
            j = self._link.get(ma)
            if j and not j['xong']:
                return 'cho', None
            rel = self.tim_ma(ma)
            # mã đang giữ mà lượt kéo đang chạy: tệp ở chỗ cũ có thể vừa bị file khác cùng tên thay, chờ lượt xong rồi _lay_link xét lại
            giu = any(ma in v for v in so['giu_ma'].values())
            dang_giu = self._keo.locked() and giu
            if j and t - j['xong'] < LINK_GIU and not dang_giu:
                return ('co', rel) if rel else ('khong', None)
            # mã đang giữ không đi lối tắt "đang kéo / vừa kéo": _lay_link so tệp ở kho với bản cuối của sổ phiên bản rồi mới giao
            if rel and not giu and (self._keo.locked() or t - max(self._moi.get(ma, 0), self._xong_keo) < MOI):
                return 'co', rel            # đang có lượt kéo cả thư mục thì giao bản đang có; vừa kéo hay vừa lấy riêng về thì khỏi lấy lại
            for k in [k for k, v in self._link.items() if v['xong'] and t - v['xong'] > LINK_GIU]:
                del self._link[k]
            self._link[ma] = {'luc': t, 'xong': 0}
        threading.Thread(target=self._lay_link, args=(rc, ma, rel, now or t), daemon=True).start()
        return 'cho', None

    def _lay_link(self, rc, ma, rel, now):
        bat_dau = time.time()
        try:
            with self._keo:
                so = self._doc_so()
                x = self._doc_ma().get(ma)
                ng = next((n for n in so['nguon'] if x and self._trong(n, x)), None)
                giu = ng and ma in so['giu_ma'].get(self._pv(ng), ())        # theo bảng lúc đã giữ khoá, không theo rel lúc dán (tệp có thể chưa có)
                if giu and self._con_ban(ma, x):
                    pass                # mã đang giữ (lượt trước Drive không liệt kê nó), tệp còn đúng bản cuối của sổ: giao bản ở kho, sổ giữ nguyên dấu "mất"
                elif giu:
                    # tệp ở kho đã khác bản cuối sổ ghi cho mã (lượt kéo dở dang vì máy chủ dừng sau khi chép file khác cùng tên vào chỗ cũ),
                    # hay không có sổ: bỏ mã như luật bản 4b rồi lấy lại từ Drive như mã chưa có
                    self._bo_ma(ma)
                    if self._xong_keo < bat_dau:
                        self._keo_het(rc, list(so['nguon']), now)
                elif rel and ng:
                    self._lay_mot(rc, ng, x[1], now)
                    self._ghi_ban(ng, {ma: x}, now, tron=False)
                    self._bao_sau_keo()
                    self._moi[ma] = time.time()
                elif self._xong_keo < bat_dau and so['nguon']:      # chưa có mã này: kéo lại mọi thư mục (có lượt kéo vừa xong sau lúc dán link thì thôi)
                    self._keo_het(rc, list(so['nguon']), now)
        except Exception:
            self.bao_loi()
        finally:
            with self._link_khoa:
                if ma in self._link:
                    self._link[ma]['xong'] = time.time()

    def _con_ban(self, ma, x):
        """Tệp ở kho của mã còn đúng bản cuối mà sổ phiên bản đã ghi cho mã đó (SHA-256). Không có tệp, không có sổ, đọc sổ hỏng: False."""
        try:
            p = tim_tep(os.path.join(self.goc, x[0]), x[1])
            b = (phien_ban.doc(self.kho)['tep'].get(ma) or {}).get('ban') or []
            return bool(p and b) and phien_ban.sha256(p) == b[-1]['sha']
        except Exception:
            return False

    def _bo_ma(self, ma):
        """Bỏ một mã khỏi bảng mã và giu_ma rồi ghi lại (đang giữ khoá kéo)."""
        ban = self._doc_ma()
        ban.pop(ma, None)
        self._ghi_ma(ban)
        so = self._doc_so()
        with self._so_khoa:
            so['giu_ma'] = {k: [m for m in v if m != ma] for k, v in so['giu_ma'].items() if [m for m in v if m != ma]}
        self._ghi_so()

    def _lay_mot(self, rc, ng, duong, now):
        ngay = time.strftime('%Y-%m-%d', time.localtime(now))
        tam = os.path.join(self.goc, '_tam')
        ds = os.path.join(tam, 'mot-%d.txt' % threading.get_ident())
        try:
            os.makedirs(tam, exist_ok=True)
            pre = (ng['con'] + '/') if ng.get('con') else ''
            gat.ghi_de(ds, (duong[len(pre):] if duong.startswith(pre) else duong) + '\n', ma_hoa='utf-8', xuong_dong='\n')
            return self._chay(self.lenh_lay_mot(rc, ng, ds, ngay), 300)
        except OSError:
            self.bao_loi()
            return -1
        finally:
            try:
                os.remove(ds)
            except OSError:
                pass

    # ---------- chữ cho trang ----------
    def _nhip(self):
        gio = '%02d:%02d' % tuple(self.gio)
        if not self.lap and not self.lap_ngoai:
            return 'Mỗi đêm lúc %s máy tự kéo.' % gio
        lam = '%02d:%02d đến %02d:%02d' % (tuple(self.gio_lam[0]) + tuple(self.gio_lam[1]))
        trong = ('máy chủ kéo mỗi %d phút' % max(1, self.lap // 60)) if self.lap else 'máy chủ không kéo theo nhịp'
        ngoai = ('mỗi %d phút' % max(1, self.lap_ngoai // 60)) if self.lap_ngoai else 'lúc %s mỗi đêm' % gio
        lui = (' Google vừa báo quá tải nên lượt kế lùi thêm %d phút.' % (self._lui // 60)) if self._lui else ''
        return 'Giờ làm từ %s, thứ Hai tới thứ Bảy: %s. Ngoài giờ: %s.%s' % (lam, trong, ngoai, lui)

    def the(self, tt, now):
        gio = '%02d:%02d' % tuple(self.gio)
        chung = (' Kéo một chiều, chỉ đọc Drive, không xoá gì ở kho: file bị sửa thì bản cũ nằm trong Luu-tru\\_Drive-cu; file bị xoá hay chuyển đi trên Drive '
                 'thì máy cất vào Luu-tru\\_Drive-rut và không còn ra khi tìm. '
                 'File kéo về vào mục lục: các bàn gõ tên hay dán link là lấy được; file lương, chấm công, nhân sự, kế toán, giấy tờ pháp lý thì chờ người điều hành duyệt.')
        bang = tt.get('bang')
        if bang == 'hong':
            chung += ' drive_bang_nhan_su trong cau-hinh.json không dùng được: không kéo thư mục bàn nào cho tới khi sửa.'
        elif isinstance(bang, dict):
            if not bang.get('luc'):
                chung += ' Thư mục bàn lấy theo bảng điều khiển nhân sự: chưa đọc được bảng%s, nên chưa kéo thư mục bàn nào.' % (
                    (' (%s)' % bang['loi']) if bang.get('loi') else '')
            else:
                chung += ' Thư mục bàn lấy theo bảng điều khiển nhân sự: đang kéo %s.' % (
                    ('%d bàn (%s)' % (len(bang['ban']), ', '.join(bang['ban']))) if bang.get('ban') else 'không bàn nào')
                try:
                    phu = sorted((p, c) for p, c in (self.cung_nguoi() or {}).items() if c in bang.get('ban') or ())
                except Exception:
                    self.bao_loi()
                    phu = []
                chung += ''.join(' Bàn %s dùng chung thư mục của %s (một người hai máy), nên không có dòng riêng.' % pc for pc in phu)
                if bang.get('ngoai'):
                    chung += ' %d bàn khác trong bảng chưa kéo vì ngoài drive_chi_ban.' % bang['ngoai']
                if bang.get('loi'):
                    chung += ' Lần đọc bảng gần nhất không được (%s): giữ nguyên danh sách đang kéo.' % bang['loi']
        elif tt.get('chi_ban') is None and 'chi_ban' in tt:
            chung += ' drive_chi_ban trong cau-hinh.json không dùng được: không kéo gì từ 01_LamViec_NhanSu cho tới khi sửa.'
        elif tt.get('chi_ban'):
            chung += ' Thí điểm: trong 01_LamViec_NhanSu chỉ kéo thư mục bàn %s (drive_chi_ban); file của bàn khác không về máy chủ.' % ', '.join(tt['chi_ban'])
        if not tt.get('rclone'):
            return {'st': 'off', 'off': True, 'pill': 'Chưa cài', 'text': 'Máy chủ chưa có rclone', 'detail': 'Chưa cài rclone trên máy host nên chưa kéo được tài liệu từ Google Drive. Xem docs\\HUONG-DAN-SAO-LUU.md.'}
        if not tt.get('noi'):
            cho, ud = tt.get('cho_noi'), tt.get('ung_dung') or 'thieu'
            if ud != 'dung' and not cho:
                return {'st': 'wait', 'off': False, 'pill': 'Chưa đăng nhập', 'text': 'Chưa có ứng dụng Google riêng để đọc tài liệu',
                        'detail': ((tt.get('loi_noi') + ' ') if tt.get('loi_noi') else '') + CHU_UNG_DUNG.get(ud, CHU_UNG_DUNG['thieu']) + chung}
            return {'st': 'wait', 'off': False, 'pill': 'Chờ đăng nhập' if cho else 'Chưa đăng nhập', 'text': 'Đang chờ đăng nhập Google trong trình duyệt trên máy host' if cho else 'Chưa đăng nhập Google để đọc tài liệu',
                    'detail': ((tt.get('loi_noi') + ' ') if tt.get('loi_noi') else '') + CHU_UNG_DUNG['dung'] + ' Phần sao lưu chỉ thấy file do chính nó tạo, nên đọc tài liệu '
                              'của công ty cần một lần đăng nhập riêng, chỉ đọc. Bấm nút đăng nhập, trình duyệt trên máy host mở trang của Google; người điều hành tự đăng nhập bằng '
                              'tài khoản đọc tài liệu của công ty (không dùng tài khoản sao lưu). Máy chủ không thấy mật khẩu.' + chung}
        if not tt.get('chon'):
            return {'st': 'wait', 'off': False, 'pill': 'Chưa chọn thư mục', 'text': 'Chưa chọn thư mục Drive của công ty',
                    'detail': 'Đã đăng nhập Google. Bấm "Chọn thư mục Drive" rồi gõ tên thư mục chứa tài liệu của công ty; nhiều thư mục thì cách nhau bằng dấu chấm phẩy. '
                              'Máy tự tìm trong Drive của tôi, Được chia sẻ với tôi và Drive dùng chung, rồi kéo về ngay. ' + self._nhip() + chung}
        dem = 'Đang giữ %d file từ %d thư mục Drive%s.' % (tt.get('tong') or 0, tt.get('so_nguon') or 1, (', hôm nay giữ thêm %d bản cũ của file bị sửa' % tt['cu']) if tt.get('cu') else '')
        if tt.get('dang'):
            return {'st': 'wait', 'off': False, 'pill': 'Đang kéo', 'text': 'Đang kéo tài liệu từ Drive về', 'detail': dem + ' Lần đầu có thể lâu.' + chung}
        if not tt.get('lan'):
            return {'st': 'wait', 'off': False, 'pill': 'Chờ tới giờ', 'text': 'Sẽ kéo tài liệu về lúc %s' % gio, 'detail': 'Chưa kéo lần nào. Bấm "Kéo về ngay" nếu không muốn chờ.' + chung}
        luc = time.strftime('%H:%M ngày %d/%m', time.localtime(tt['lan']))
        if tt.get('ma') != 0:
            vi = {3: 'không thấy thư mục đó trên Drive; chọn lại thư mục cho đúng tên', -2: 'quá một giờ chưa xong; lượt sau kéo tiếp phần còn lại'}.get(tt.get('ma'), 'rclone báo mã %s' % tt.get('ma'))
            return {'st': 'off', 'off': False, 'pill': 'Kéo hỏng', 'text': 'Lần kéo lúc %s không xong' % luc, 'detail': 'Lần kéo gần nhất không xong: %s. %s' % (vi, dem) + chung}
        if tt.get('xong') is not None and tt['xong'] < tt['lan']:      # file về đủ nhưng chưa liệt kê được hay chưa ghi được sổ phiên bản
            tinh = ('lượt kéo thành công lúc %s' % time.strftime('%H:%M ngày %d/%m', time.localtime(tt['xong']))) if tt['xong'] else 'chưa có lượt kéo thành công nào'
            return {'st': 'wait', 'off': False, 'pill': 'Chưa ghi sổ', 'text': 'Đã kéo file về lúc %s nhưng chưa ghi được sổ phiên bản' % luc,
                    'detail': 'Lượt kéo lúc %s chưa liệt kê được danh sách file trên Drive hay chưa ghi được sổ phiên bản, nên kho tri thức vẫn tính tới %s. %s %s'
                              % (luc, tinh, dem, self._nhip()) + chung}
        return {'st': 'ready', 'off': False, 'pill': 'Đã kéo', 'text': 'Đã kéo tài liệu về lúc %s' % luc, 'detail': dem + ' ' + self._nhip() + chung}

    def su_kien(self, truoc, tt, now):
        cu = truoc or {}
        rut = ['Tài liệu Drive: rút %d file khỏi tìm kiếm vì không còn trên Drive (cất trong Luu-tru\\_Drive-rut, không xoá)' % tt['rut_so']] if (
            truoc is not None and tt.get('rut_luc') and tt.get('rut_luc') != cu.get('rut_luc') and tt.get('rut_so')) else []
        return rut + self._su_kien_keo(truoc, tt)

    def _su_kien_keo(self, truoc, tt):
        cu = truoc or {}
        if truoc is None or not tt.get('lan') or tt['lan'] == cu.get('lan'):
            return ['Tài liệu Drive: đã đăng nhập Google, phần đọc tài liệu'] if tt.get('noi') and truoc is not None and not cu.get('noi') else []
        if tt.get('ma') == 0 and cu.get('ma') == 0 and cu.get('tong') == tt.get('tong'):
            return []                           # kéo lại trong giờ làm mà không có gì mới: khỏi ghi nhật ký mỗi mười lăm phút
        return ['Tài liệu Drive: kéo về xong, đang giữ %d file' % (tt.get('tong') or 0) if tt.get('ma') == 0 else 'Tài liệu Drive: lần kéo vừa rồi không xong (mã %s)' % tt.get('ma')]

    def mat_trong_ngay(self, now):
        """{(thư mục đã chọn, thư mục con): số file mất trên Drive trong 24 giờ qua}."""
        ra = {}
        for x in self._doc_so().get('mat') or []:
            if now - x['luc'] < 86400:
                k = (x['dich'], x['thu'])
                ra[k] = ra.get(k, 0) + x['so']
        return ra

    def _dieu_gmail_trung(self):
        """Spec 019, contracts C3, C3b: chỉ nêu nhãn (tên bàn đúng luật hay "dòng N"), không bao giờ họ tên, Gmail hay chữ ô Bàn sai luật."""
        trung = self.ban_trung_gmail()
        if trung is None:
            return [{'muc': VUA, 'ma': 'drive-gmail-trung-loi',
                     'text': 'Máy chủ chưa so được Gmail chuẩn trùng ở lần đọc bảng nhân sự gần nhất (lỗi, xem server.log). '
                             'Tạm thời máy chủ không gửi Gmail chuẩn cho bàn nào.',
                     'goi_y': 'Lần đọc bảng sau tính được thì tự hết. Còn mãi thì báo người phụ trách kỹ thuật.'}]
        if not trung:
            return []
        nhan = ['“%s”' % x for x in sorted(v if k == 'ban' else 'dòng %d' % v for k, v in trung)]
        for k in range(min(10, len(nhan)), 0, -1):                          # tối đa 10 nhãn, và chữ không quá 400 ký tự (mục Cần để ý cắt ở 400)
            con = len(nhan) - k
            text = ('Trên bảng nhân sự, các bàn %s có họ và tên ra cùng một Gmail chuẩn. Máy chủ không gửi Gmail chuẩn cho các bàn này.'
                    % (', '.join(nhan[:k]) + (' và %d bàn khác' % con if con else '')))
            if len(text) <= 400:
                break
        return [{'muc': VUA, 'ma': 'drive-gmail-trung', 'text': text,
                 'goi_y': 'Gõ tay vào cột B (Gmail nhân sự) một Gmail riêng cho từng dòng trùng, rồi báo từng nhân sự Gmail đó; bàn đang dùng Gmail từ trước '
                          'thì báo nhân sự cứ dùng Gmail đang có (docs\\HUONG-DAN-DRIVE-CHUAN-BI.md, mục Trùng họ và tên). Điều này và lời "chưa tạo được '
                          'Gmail chuẩn" trên Bàn Việc còn hiện tới khi họ và tên trên bảng hết trùng.'}]

    def can_de_y(self, tt, now):
        gm = self._dieu_gmail_trung()                                        # trước return sớm: vẫn hiện khi phòng chưa nối hay chưa chọn thư mục
        if tt.get('noi') and self.oauth and self._oauth_tt()[0] != 'dung':
            # B69: phòng chỉ đăng nhập bằng ứng dụng riêng; đã nối mà chưa có ứng dụng riêng là lần đăng nhập làm tay, thường bằng ứng dụng chung
            # của rclone. Chỉ cảnh báo: máy chủ không đọc rclone.conf, không tự tạo hay đổi lần đăng nhập.
            gm = gm + [{'muc': VUA, 'ma': 'drive-ung-dung-chung', 'text': 'Phần đọc tài liệu đang nối Google Drive mà chưa có ứng dụng Google riêng của công ty. '
                        'Nhiều khả năng lần đăng nhập này dùng ứng dụng chung của rclone, Google có thể giới hạn hay ngừng nó.',
                        'goi_y': 'Việc của chủ: tạo client_id riêng (loại Desktop app) theo docs\\HUONG-DAN-DRIVE-TAI-LIEU.md, đặt %s vào %%APPDATA%%\\TrungTam, '
                                 'rồi bấm Ngắt phần đọc tài liệu và đăng nhập lại trên thẻ phòng.' % UNG_DUNG}]
        if not (tt.get('noi') and tt.get('chon')):
            return gm
        mat = gm + [{'muc': VUA, 'ma': 'drive-mat-%s-%s' % (d, t), 'text': 'Trên Google Drive, thư mục %s mất %d file trong 24 giờ qua (bị xoá hay chuyển ra ngoài).'
                % ('“%s”' % (t or d) if t else '“%s” (thư mục gốc)' % d, n),
                'goi_y': 'Máy chủ vẫn giữ bản đã kéo về (đã rút thì trong Luu-tru\\_Drive-rut). Hỏi người làm trong thư mục đó; xoá nhầm thì lấy lại từ thùng rác Drive hay từ máy chủ.'}
               for (d, t), n in sorted(self.mat_trong_ngay(now).items()) if n >= NGUONG_MAT]
        mat += [{'muc': VUA, 'ma': 'drive-ten-%s' % i, 'text': 'Trên Google Drive, thư mục “%s” bị đổi tên thành “%s”. Máy chủ vẫn tính file trong đó theo tên cũ “%s”.'
                 % (goc, ten, goc), 'lenh': 'nhan-ten', 'nut': 'Nhận tên mới',
                 'goi_y': 'Người điều hành đổi có chủ ý (ví dụ đặt cho trùng tên bàn) thì bấm Nhận tên mới. Không thì đổi lại tên cũ trên Drive và hỏi người làm trong thư mục đó.'}
                for _d, i, goc, ten in self.doi_ten()]
        mat += [{'muc': VUA, 'ma': 'drive-trung-%s' % _gon_ten(d + '-' + t)[-26:], 'text': 'Trên Google Drive có hai thư mục cùng tên “%s” trong “%s”. File trong đó chưa tính là của bàn nào.' % (t, d),
                 'goi_y': 'Đổi tên một trong hai thư mục trên Drive. Trong lúc chờ, các bàn không thấy file trong thư mục này.'}
                for d, t in self.trung_ten()]
        mat += [{'muc': VUA, 'ma': 'drive-rut-%s' % _gon_ten(d)[-28:], 'lenh': 'rut', 'nut': 'Rút theo Drive',
                 'text': 'Lượt kéo lúc %s thấy %d trên %d file máy chủ đang giữ của “%s” không còn trên Google Drive. Nhiều bất thường nên máy chủ chưa rút file nào: các bàn vẫn tìm thấy chúng.'
                 % (time.strftime('%H:%M %d/%m', time.localtime(x['luc'])), x['so'], x['tong'], d),
                 'goi_y': 'Mở Drive xem có ai xoá hay chuyển hàng loạt, hay tài khoản máy chủ đăng nhập mất quyền xem thư mục. Đúng là đã dọn trên Drive thì bấm Rút theo Drive: '
                          'máy chủ cất các file đó vào Luu-tru\\_Drive-rut, không xoá.'}
                for d, x in sorted(self._doc_so()['rut_cho'].items())]
        bang = tt.get('bang')
        if bang == 'hong' or (isinstance(bang, dict) and bang.get('loi')):
            mat.append({'muc': VUA, 'ma': 'drive-bang', 'text': 'Không đọc được bảng điều khiển nhân sự%s.' % (
                (': ' + bang['loi']) if isinstance(bang, dict) else ' (drive_bang_nhan_su trong cau-hinh.json không dùng được)'),
                'goi_y': 'Máy chủ giữ nguyên các thư mục bàn đang kéo%s. Kiểm Sheet "Bảo Long - Thư mục nhân sự (quản trị)" còn ở gốc Drive của tài khoản mẹ, '
                         'đúng tên, tiêu đề cột không bị sửa.' % ('' if isinstance(bang, dict) and bang.get('luc') else ' (chưa có thư mục bàn nào)')})
        if tt.get('lan') and tt.get('ma') != 0:
            return mat + [{'muc': VUA, 'ma': 'drive-hong', 'text': 'Lần kéo tài liệu từ Google Drive gần nhất không xong.',
                     'goi_y': 'Mã 3 là sai tên thư mục: chọn lại. Mã khác thường do mạng; bấm kéo lại, còn hỏng thì xem nhật ký rclone.', 'lenh': 'keo', 'nut': 'Kéo lại'}]
        if not tt.get('dang') and now - max(tt.get('lan') or 0, tt.get('tu') or now) > TRE:
            return mat + [{'muc': THAP, 'ma': 'drive-tre', 'text': 'Đã quá hai ngày chưa kéo tài liệu từ Google Drive về.', 'goi_y': 'Máy host có bật vào giờ kéo không? Bấm kéo ngay.', 'lenh': 'keo', 'nut': 'Kéo ngay'}]
        return mat

    def lenh(self, tt):
        if not tt.get('rclone'):
            return []
        if not tt.get('noi'):
            return ([('noi', 'Đăng nhập Google để đọc tài liệu')] if self.chay_noi and tt.get('ung_dung') == 'dung' else []) + (
                [('mo-link', 'Mở lại trang đăng nhập')] if tt.get('cho_noi') and self.mo else [])
        chon = [('chon', 'Chọn thư mục Drive', 'Gõ tên thư mục trên Google Drive chứa tài liệu của công ty (nhiều thư mục thì cách nhau bằng dấu ;):')]
        return ([('keo', 'Kéo về ngay')] if tt.get('chon') and not tt.get('dang') else []) + ([('mo', 'Mở thư mục đã kéo về')] if tt.get('co_dich') and self.mo else []) + (
            [('nhan-ten', 'Nhận tên mới của thư mục Drive')] if tt.get('doi_ten') else []) + ([('rut', 'Rút theo Drive')] if tt.get('rut_cho') else []) + chon + [('ngat', 'Ngắt phần đọc tài liệu')]

    def _oauth_tt(self):
        """(tình trạng, (client_id, client_secret) hay None) của ứng dụng Google riêng cho phần đọc tài liệu; không có hàm oauth thì như chưa có tệp."""
        try:
            kq = self.oauth() if self.oauth else None
        except Exception:
            self.bao_loi()
            return 'hong', None
        if isinstance(kq, tuple) and len(kq) == 2 and kq[0] in CHU_UNG_DUNG:
            return (kq[0], kq[1]) if kq[0] != 'dung' or (isinstance(kq[1], tuple) and len(kq[1]) == 2) else ('hong', None)
        return 'thieu', None

    def _dang_nhap(self, rc, ung_dung):
        loi = ''
        try:
            ma = self.chay_noi([rc, 'config', 'create', self.remote, 'drive', 'scope=drive.readonly', 'client_id=' + ung_dung[0], 'client_secret=' + ung_dung[1]],
                               HAN_DANG_NHAP, lambda u: self._noi.update(link=str(u)[:200]))
            if ma != 0:
                loi = 'rclone không nối được Google Drive (mã %d).' % ma
            elif self.chay_ra:                  # hỏi Drive một lần: mã truy cập dùng được thật, và đây không phải tài khoản sao lưu
                ma, ra = self._chay_ra(self.lenh_thu_muc(rc, {'duong': '', 'noi': 'toi'}), 60)
                j = self._json(ra) if ma == 0 else None
                if not isinstance(j, list):
                    loi = 'Đăng nhập xong nhưng chưa đọc được Google Drive. Thử đăng nhập lại.'
                elif self.thu_muc_sao_luu and any(isinstance(x, dict) and x.get('IsDir') and x.get('Name') == self.thu_muc_sao_luu for x in j):
                    self.chay([rc, 'config', 'delete', self.remote], 60)       # chỉ bỏ mục đăng nhập vừa tạo của phòng này
                    loi = ('Tài khoản vừa đăng nhập là tài khoản sao lưu (gốc Drive có thư mục %s). Phần đọc tài liệu không dùng tài khoản sao lưu nên máy đã bỏ '
                           'lần đăng nhập này. Đăng nhập lại bằng tài khoản đọc tài liệu của công ty.' % self.thu_muc_sao_luu)
            elif self.chay([rc, 'lsd', self.remote + ':'], 60) != 0:
                loi = 'Đăng nhập xong nhưng chưa đọc được Google Drive. Thử đăng nhập lại.'
        except Exception as e:
            if type(e).__name__ == 'TimeoutExpired':
                loi = 'Quá %d phút chưa đăng nhập xong nên máy chủ dừng chờ. Bấm đăng nhập lại khi sẵn sàng.' % (HAN_DANG_NHAP // 60)
            else:
                self.bao_loi()
                loi = 'Gặp lỗi khi nối Google Drive, xem server.log.'
        finally:
            self._noi_khoa.release()
        self._noi = {'tt': 'loi' if loi else '', 'loi': loi, 'link': ''}

    def lam(self, lenh, tt, gia_tri=''):
        rc = self.rclone()
        if not rc:
            return {'error': 'Máy chủ chưa có rclone.'}
        if lenh == 'noi' and self.chay_noi:
            ud, cap = self._oauth_tt()
            if ud != 'dung':
                return {'error': CHU_UNG_DUNG.get(ud, CHU_UNG_DUNG['thieu'])}
            if not self._noi_khoa.acquire(blocking=False):
                return {'error': 'Đang chờ đăng nhập Google trong trình duyệt trên máy host. Đăng nhập cho xong, hoặc chờ %d phút rồi bấm lại.' % (HAN_DANG_NHAP // 60)}
            self._noi = {'tt': 'dang-cho', 'loi': '', 'link': ''}
            threading.Thread(target=self._dang_nhap, args=(rc, cap), daemon=True).start()
            return {'msg': 'Trình duyệt trên máy host đang mở trang đăng nhập của Google. Đăng nhập bằng tài khoản đọc tài liệu của công ty (không dùng tài khoản sao lưu); '
                           'phần này chỉ xin quyền đọc.', 'hoi_ngay': True}
        if lenh == 'mo-link' and self.mo:
            if not self._noi.get('link'):
                return {'error': 'Chưa có trang đăng nhập nào đang chờ. Bấm đăng nhập lại.'}
            self.mo(self._noi['link'])
            return {'msg': 'Đã mở lại trang đăng nhập trên màn hình máy host.'}
        if lenh == 'chon':
            ds = ds_thu_muc(gia_tri)
            if not ds:
                return {'error': 'Tên thư mục không dùng được. Gõ đúng tên thư mục trên Drive, ví dụ: Tai lieu cong ty. Nhiều thư mục thì cách nhau bằng dấu chấm phẩy.'}
            if not self.chay:
                return {'error': 'Máy chủ chưa chạy được rclone.'}
            drives, nguon, khong = [], [], []
            for ten in ds:
                if self.la_ban(ten):
                    ng, loi = self._tim_ban(rc, ten)
                    if loi:
                        return {'error': loi}
                    nguon.append(ng)
                    continue
                ng = self._tim_nguon(rc, ten, drives)
                (nguon if ng else khong).append(ng or ten)
            if any(ng.get('con') for ng in nguon) and any(not ng.get('con') and drive_nhac._gon(ten_dich(ng['duong'] or ng['ten'])) == drive_nhac._gon(drive_nhac.LAM)
                                                       for ng in nguon if isinstance(ng, dict)):
                return {'error': 'Chọn cả thư mục 01_LamViec_NhanSu hay từng thư mục bàn, không chọn cả hai cùng lúc.'}
            if khong:
                return {'error': 'Không thấy %s trên Drive (đã tìm trong Drive của tôi, Được chia sẻ với tôi và Drive dùng chung). Gõ đúng tên, có dấu; thư mục con thì gõ cả đường dẫn, '
                                 'ví dụ: Cong ty/Hop dong. Thư mục người khác chia sẻ thì tài khoản đã đăng nhập phải được chia sẻ trước.' % ', '.join('thư mục “%s”' % x for x in khong)}
            self._doc_so()['nguon'] = self._dat_cho(nguon)
            self._dem, self._xin_keo = None, True
            try:
                self._ghi_so()
            except OSError:
                return {'error': 'Không ghi được lựa chọn vào kho.'}
            return {'msg': 'Đã chọn %s. Máy bắt đầu kéo về ngay; lần đầu có thể lâu. %s' % ('; '.join('“%s” (%s)' % (ng['ten'], NOI_TEN[ng['noi']]) for ng in nguon), self._nhip()),
                    'hoi_ngay': True}
        if lenh == 'keo':
            if not (tt.get('noi') and (tt.get('chon') or isinstance(tt.get('bang'), dict))):
                return {'error': 'Cần đăng nhập Google và chọn thư mục Drive trước.'}
            self._xin_keo = True
            return {'msg': 'Bắt đầu kéo tài liệu từ Drive về. Lần đầu có thể lâu; kết quả hiện trên thẻ.', 'hoi_ngay': True}
        if lenh == 'mo' and self.mo:
            if not any(os.path.isdir(self._kho_ng(ng)) for ng in self._doc_so()['nguon']):
                return {'error': 'Chưa kéo được file nào về.'}
            self.mo(self.goc)
            return {'msg': 'Đã mở thư mục tài liệu kéo về trên màn hình máy host.'}
        if lenh == 'rut':
            if not self._doc_so()['rut_cho']:
                return {'error': 'Không có thư mục nào đang chờ rút.'}
            self._rut_duoc, self._xin_keo = True, True
            return {'msg': 'Lượt kéo ngay sau đây sẽ cất các file không còn trên Drive vào Luu-tru\\_Drive-rut (không xoá), các bàn không tìm thấy chúng nữa.', 'hoi_ngay': True}
        if lenh == 'nhan-ten':
            n = self._nhan_ten()
            return {'msg': 'Đã nhận tên mới cho %d thư mục. File trong đó tính theo tên mới từ lượt quét mục lục kế.' % n} if n else {'error': 'Không còn thư mục nào bị đổi tên.'}
        if lenh == 'ngat':
            ma = self._chay([rc, 'config', 'delete', self.remote], 30)
            return {'msg': 'Đã gỡ lần đăng nhập đọc tài liệu khỏi máy host. File đã kéo về vẫn nguyên. Muốn thu hồi hẳn quyền thì vào tài khoản Google, mục ứng dụng có quyền truy cập, gỡ rclone.',
                    'hoi_ngay': True} if ma == 0 else {'error': 'Không gỡ được lần đăng nhập (mã %s).' % ma}
        return Phong.lam(self, lenh, tt)

    def bao_cao(self, tt):
        if not (tt.get('noi') and tt.get('chon') and tt.get('lan')):
            return ''
        return 'Tài liệu Drive: %s, đang giữ %d file' % ('lần kéo gần nhất xong' if tt.get('ma') == 0 else 'lần kéo gần nhất không xong', tt.get('tong') or 0)
