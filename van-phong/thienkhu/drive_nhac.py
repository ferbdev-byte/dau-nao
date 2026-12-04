# -*- coding: utf-8 -*-
"""Khuôn thư mục Drive của công ty (bản 60): host chỉ nhắc, không bao giờ di chuyển, đổi tên hay xoá file của nhân sự.

Khuôn:
    01_LamViec_NhanSu/<bàn>/1_DangLam | 2_ChoDuyet | 3_DaXong      (3_DaXong là việc đã xong, KHÔNG phải đã duyệt)
    02_BaoCao_DaDuyet/HopDong | BaoGia | HoaDon | BaoCao | Khac     (chỉ ở đây mới là bản đã duyệt)

Đầu vào là bảng mã Drive của lượt kéo gần nhất (phòng Tài Liệu Drive ghi _ma.json: mã file -> [thư mục ở kho, đường dẫn trong đó]).
Mốc thời gian không lấy từ tên hay giờ sửa của file (Drive không đổi giờ sửa khi kéo file sang ngăn khác): host ghi lúc lượt kéo ĐẦU TIÊN thấy
mã file ở một chỗ. Theo mã nên đổi tên file không mất mốc; kéo file ra khỏi ngăn rồi vào lại thì tính lại từ đầu.
"""
import re
import unicodedata

LAM, DUYET = '01_LamViec_NhanSu', '02_BaoCao_DaDuyet'
NGAN = ('1_DangLam', '2_ChoDuyet', '3_DaXong')
NHOM = ('HopDong', 'BaoGia', 'HoaDon', 'BaoCao', 'Khac')
CHO, HAN_CHO = '2_ChoDuyet', 3 * 86400
TEN = re.compile(r'^[^_\s][^_]*(_[^_]+)+_\d{4}-\d{2}-\d{2}')   # Loai_DoiTac_Ngay, cho thêm phần ở giữa: HD_KhachA_2026-11-20.docx, HD_KhachA_PL01_2026-11-20.docx
MAU_TEN = 'Loai_DoiTac_Ngay, ví dụ HD_KhachA_2026-11-20'
_NGAY = re.compile(r'^(\d{4})-(\d{2})-(\d{2})')


def tach_chu(s):
    """Tách chữ viết liền kiểu CamelCase và chữ dính số thành từ riêng: 'ThepTuanPhat' -> 'Thep Tuan Phat', 'PL01' -> 'PL 01'."""
    s, ra = unicodedata.normalize('NFC', str(s)), []
    for i, ch in enumerate(s):
        t = s[i - 1] if i else ''
        if t and ((ch.isdigit() != t.isdigit() and ch.isalnum() and t.isalnum()) or (ch.isupper() and t.islower())
                  or (ch.isupper() and t.isupper() and s[i + 1:i + 2].islower())):       # 'ABCCorp' -> 'ABC Corp'
            ra.append(' ')
        ra.append(ch)
    return ''.join(ra)


def tach_ten(ten, danh_muc=None):
    """Một tên file theo luật Loai_DoiTac_Ngay: {'ma', 'loai', 'doi_tac', 'ngay'}, hay None khi tên không theo luật.
    danh_muc: {mã: tên đầy đủ}; loai là tên đầy đủ của mã (không phân biệt hoa thường), rỗng khi mã không có trong danh mục.
    doi_tac: các phần giữa, chữ viết liền tách ra ('Thep Tuan Phat'). ngay: 'YYYY-MM-DD'."""
    goc = re.sub(r'\.[A-Za-z0-9]{1,5}$', '', str(ten or '').replace('\\', '/').split('/')[-1])
    if not TEN.match(goc):
        return None
    phan = goc.split('_')
    i = next((i for i in range(len(phan) - 1, 0, -1) if _NGAY.match(phan[i])), len(phan) - 1)
    muc = {str(k).lower(): v for k, v in (danh_muc or {}).items() if isinstance(v, str)} if isinstance(danh_muc, dict) else {}
    return {'ma': phan[0], 'loai': muc.get(phan[0].lower(), ''), 'doi_tac': ' '.join(tach_chu(p) for p in phan[1:i]), 'ngay': phan[i][:10]}

# ---------- B52: bảng tên chuẩn. Một nguồn trên máy chủ (người điều hành sửa ở phòng Kỹ Năng), phát xuống mọi bàn qua kênh ----------
TC_MAU = 'Loai_DoiTac_Ngay'
TC_MAC_DINH = (('HD', 'Hợp đồng', 'HD_ThepTuanPhat_2026-11-05'), ('BG', 'Báo giá', 'BG_KhachB_2026-12-01'), ('PC', 'Phiếu cân', 'PC_0457_2026-12-03'))
TC_DOI_TAC = 'Tên khách hay đối tác viết liền, không dấu, viết hoa chữ đầu mỗi từ. Ví dụ: ThepTuanPhat.'
TC_NGAY = 'Ngày viết năm trước, rồi tháng, rồi ngày, cách nhau bằng gạch ngang. Ví dụ: 2026-11-05.'
TC_TOI_DA = 30
_TC_TEP = re.compile(r'[^\\/:*?"<>|\x00-\x1f\s]{1,80}')      # ví dụ là một tên file: không dấu cách, không ký tự Windows cấm


def _tc_dong(ma, ten, vi_du):
    """Một dòng của bảng {'ma', 'ten', 'vi_du'}, hay None khi sai luật: mã 2-6 chữ hoa hay số viết liền; tên 1-40 ký tự;
    ví dụ là tên file đúng luật TEN và bắt đầu bằng chính mã đó."""
    if not all(isinstance(x, str) for x in (ma, ten, vi_du)):
        return None
    ma, ten, vi_du = (unicodedata.normalize('NFC', x).strip() for x in (ma, ten, vi_du))
    if not (2 <= len(ma) <= 6 and ma.isalnum() and ma == ma.upper()):
        return None
    if not 1 <= len(ten) <= 40 or any(unicodedata.category(c)[0] == 'C' for c in ten):
        return None
    if not (_TC_TEP.fullmatch(vi_du) and vi_du.startswith(ma + '_') and TEN.match(vi_du)):
        return None
    return {'ma': ma, 'ten': ten, 'vi_du': vi_du}


def ten_chuan(loai=None):
    """Bảng tên chuẩn phát cho bàn: {'v', 'mau', 'loai': [{'ma', 'ten', 'vi_du'}], 'doi_tac', 'ngay'}. loai là danh sách đã lưu (dữ liệu
    trên đĩa: dòng sai luật hay trùng mã thì bỏ); không còn dòng nào thì dùng bảng mặc định."""
    ds, co = [], set()
    for x in (loai if isinstance(loai, list) else [])[:TC_TOI_DA * 4]:
        d = _tc_dong(x.get('ma'), x.get('ten'), x.get('vi_du')) if isinstance(x, dict) else None
        if d and d['ma'] not in co and len(ds) < TC_TOI_DA:
            co.add(d['ma'])
            ds.append(d)
    return {'v': 1, 'mau': TC_MAU, 'loai': ds or [_tc_dong(*x) for x in TC_MAC_DINH], 'doi_tac': TC_DOI_TAC, 'ngay': TC_NGAY}


def ten_chuan_sua(ds, gia_tri):
    """Người điều hành gõ "MÃ: tên đầy đủ" (thêm hay sửa; muốn ví dụ riêng thì thêm ": tên file mẫu"), hay "MÃ:" (bỏ mã đó).
    Trả (danh sách mới, câu báo); sai thì ValueError mang câu cho người đọc."""
    ma, s, sau = str(gia_tri).partition(':')
    ma = unicodedata.normalize('NFC', ma).strip().upper()
    ten, _, vi_du = sau.partition(':')
    if not s or not ma:
        raise ValueError('Gõ mã loại rồi dấu hai chấm, ví dụ HD: Hợp đồng.')
    if not ten.strip():
        con = [x for x in ds if x['ma'] != ma]
        if len(con) == len(ds):
            raise ValueError('Bảng không có mã %s.' % ma[:10])
        if not con:
            raise ValueError('Bảng phải còn ít nhất một mã loại.')
        return con, 'Đã bỏ mã %s khỏi bảng tên chuẩn.' % ma
    d = _tc_dong(ma, ten, vi_du.strip() or '%s_KhachA_2026-11-20' % ma)
    if not d:
        raise ValueError('Mã loại gồm 2-6 chữ hoa hay số viết liền; tên đầy đủ tối đa 40 ký tự; ví dụ phải có dạng %s_KhachA_2026-11-20.' % (ma[:6] or 'HD'))
    if any(x['ma'] == ma for x in ds):
        return [d if x['ma'] == ma else x for x in ds], 'Đã sửa mã %s: %s.' % (ma, d['ten'])
    if len(ds) >= TC_TOI_DA:
        raise ValueError('Bảng đã có %d mã loại. Bỏ bớt rồi thêm.' % TC_TOI_DA)
    return ds + [d], 'Đã thêm mã %s: %s.' % (ma, d['ten'])


def _gon(s):
    return re.sub(r'[^0-9a-z]', '', str(s).lower())


def la_lam(dich):
    return _gon(dich).endswith(_gon(LAM))


def la_duyet(dich):
    return _gon(dich).endswith(_gon(DUYET))


def quet(ma, cu, now):
    """ma: {mã: [thư mục ở kho, đường dẫn]}; cu: sổ lần trước {'thay': {mã: [chỗ, lúc thấy lần đầu ở chỗ đó]}}.
    Trả về (sổ mới, [vấn đề]); mỗi vấn đề {'ma', 'dich', 'thu' (thư mục nhân sự), 'duong', 'ten', 'loai': 'cho'|'ngan'|'ten', 'luc'}.
    Bản đã duyệt: sổ mới có 'duyet' = {đường dẫn tương đối của file ở kho: lúc thấy lần đầu trong 02}."""
    thay_cu = (cu or {}).get('thay') or {}
    thay, ds, duyet = {}, [], {}
    for m, (dich, rel) in sorted(ma.items()):
        phan = [p for p in str(rel).replace('\\', '/').split('/') if p]
        if not phan:
            continue
        cho = '%s/%s' % (dich, '/'.join(phan[:-1]))
        x = thay_cu.get(m)
        luc = x[1] if isinstance(x, list) and len(x) == 2 and x[0] == cho else now
        thay[m] = [cho, luc]
        if la_duyet(dich):
            duyet['%s/%s' % (dich, '/'.join(phan))] = luc
            continue
        if not la_lam(dich) or len(phan) < 2:
            continue                                   # file nằm ngay trong 01 (không thuộc ai): phòng Drive đã báo người điều hành
        thu, ten = phan[0], phan[-1]
        vd = {'ma': m, 'dich': dich, 'thu': thu, 'duong': '/'.join(phan[1:]), 'ten': ten, 'luc': luc}
        if len(phan) < 3 or phan[1] not in NGAN:
            ds.append(dict(vd, loai='ngan'))
            continue
        if phan[1] in (CHO, '3_DaXong') and not TEN.match(ten):
            ds.append(dict(vd, loai='ten'))
        if phan[1] == CHO and now - luc > HAN_CHO:
            ds.append(dict(vd, loai='cho'))
    return {'v': 1, 'thay': thay, 'duyet': duyet}, ds


def cau(v, now):
    """Câu nhắc cho nhân sự, kèm việc cần làm. Chỉ nhắc: host không tự sửa gì."""
    if v['loai'] == 'ngan':
        return '%s nằm ngoài 3 ngăn. Kéo vào 1_DangLam, 2_ChoDuyet hay 3_DaXong.' % v['duong']
    if v['loai'] == 'ten':
        return '%s chưa đặt tên theo luật %s. Đổi tên trên Drive.' % (v['duong'], MAU_TEN)
    return '%s chờ duyệt đã %d ngày. Báo người duyệt, hoặc kéo về 1_DangLam nếu còn sửa.' % (v['duong'], int((now - v['luc']) // 86400))


TEN_NGAN = {'1_DangLam': 'lam', '2_ChoDuyet': 'cho', '3_DaXong': 'xong'}
TOI_DA = 300                 # mỗi bàn nhận nhiều nhất chừng này file của mình và chừng này bản trên kệ (mới nhất trước), để ban-nay.json luôn nhỏ


def cua_ban(ma, so, vd, chu, chung, now):
    """Phần gửi cho từng bàn qua ban-nay.json (bản 60). chu(đường dẫn) -> bàn chủ của file, '' khi không của ai; chung(đường dẫn) -> True khi
    file nằm trong thư mục cấu hình ghi là chung của công ty. Trả ({bàn: {'tep': [...], 'nhac': [...]}}, kệ đã duyệt [...]).
    Mỗi file của bàn: mã Drive, tên, ngăn ('lam' | 'cho' | 'xong', '' khi nằm ngoài ba ngăn), đường dẫn trong thư mục của bàn, lúc host thấy nó
    ở chỗ này lần đầu. Kệ đã duyệt chỉ gồm file trong 02 mà cấu hình ghi là chung; host không suy ra bản nào đang có hiệu lực."""
    thay = (so or {}).get('thay') or {}
    ban, ke = {}, []
    for m, (dich, rel) in sorted(ma.items()):
        phan = [p for p in str(rel).replace('\\', '/').split('/') if p]
        if not phan:
            continue
        duong = '%s/%s' % (dich, '/'.join(phan))
        x = thay.get(m)
        luc = int(x[1]) if isinstance(x, list) and len(x) == 2 else int(now)
        if la_duyet(dich):
            if chung(duong):
                ke.append({'ma': m, 'ten': phan[-1], 'nhom': phan[0] if len(phan) > 1 else '', 'tu': luc})
            continue
        if not la_lam(dich) or len(phan) < 2:
            continue
        b = chu(duong)
        if b:
            ban.setdefault(b, {'tep': [], 'nhac': []})['tep'].append(
                {'ma': m, 'ten': phan[-1], 'ngan': TEN_NGAN.get(phan[1], '') if len(phan) > 2 else '', 'duong': '/'.join(phan[1:]), 'tu': luc})
    for v in vd:
        b = chu('%s/%s/%s' % (v.get('dich') or LAM, v['thu'], v['duong']))
        if b:
            ban.setdefault(b, {'tep': [], 'nhac': []})['nhac'].append({'ma': v['ma'], 'loai': v['loai'], 'cau': cau(v, now)})
    for x in ban.values():
        x['tep'] = sorted(x['tep'], key=lambda t: (-t['tu'], t['ten']))[:TOI_DA]
        x['nhac'] = x['nhac'][:TOI_DA]
    return ban, sorted(ke, key=lambda t: (-t['tu'], t['ten']))[:TOI_DA]


# ---------- Bản 63: mã thư mục bàn gửi cho đúng bàn (khoá thu_muc_drive của ban-nay.json) ----------
# Trạm tìm thư mục bàn trên ổ Google Drive của máy nhân sự theo mã này. Luật trường giống hệt bên Trạm đọc (docs/GIAO-THUC.md mục 17c).
MA_DRIVE = re.compile(r'[A-Za-z0-9_\-]{10,100}')
_KY_CAM = set('\\/:*?"<>|')
_DANH_RIENG = {'CON', 'PRN', 'AUX', 'NUL'} | {'COM%d' % i for i in range(1, 10)} | {'LPT%d' % i for i in range(1, 10)}


def ma_hop_le(m):
    """Mã thư mục Drive: 10-100 ký tự chữ, số, _ hay -."""
    return isinstance(m, str) and bool(MA_DRIVE.fullmatch(m))


def ten_hop_le(t):
    """Tên thư mục bàn: NFC; 1-80 ký tự; không ký tự điều khiển, không \\ / : * ? " < > |; không phải . hay ..; không bắt đầu hay kết thúc
    bằng dấu cách, không kết thúc bằng dấu chấm; không phải tên dành riêng của Windows (CON, PRN, AUX, NUL, COM1-COM9, LPT1-LPT9, kể cả khi có đuôi)."""
    if not isinstance(t, str) or not 1 <= len(t) <= 80 or unicodedata.normalize('NFC', t) != t:
        return False
    if any(c in _KY_CAM or unicodedata.category(c) == 'Cc' for c in t):
        return False
    if t in ('.', '..') or t[0] == ' ' or t[-1] in ' .':
        return False
    return t.split('.')[0].rstrip(' ').upper() not in _DANH_RIENG


def thu_muc_ban(so, ban, drive_ban, tran):
    """Mã và tên thư mục bàn trên Drive của từng bàn, để gửi riêng cho bàn đó: {bàn: {'ma', 'ten'}}.

    so: sổ Luu-tru\\_Drive\\_so.json của phòng Drive đã đọc; chỉ dùng nguồn thư mục bàn theo mã (noi='ma', trong 01_LamViec_NhanSu): đó là bàn
    có dòng ĐỦ/ĐÃ LÀM trong bảng điều khiển nhân sự (hay người điều hành chọn theo mã) và nằm trong trần lúc phòng Drive ghi sổ.
    ban: các bàn trong Nhan-vien. drive_ban: drive_ban của cau-hinh.json ({tên thư mục con trên Drive: bàn}).
    tran: trần drive_chi_ban hiện hành đã đọc theo luật của phòng Drive: [] không giới hạn, None hỏng (không bàn nào).
    Ghép thư mục con -> bàn như mục lục (drive_ban, rồi tên gọn không dấu). Một bàn ghép được hai thư mục hay hai mã, một mã ghép vào hai bàn,
    hay một thư mục ghép vào hai bàn: không ghi cho bàn nào trong đó. Trường sai luật thì không ghi. Không bao giờ có Gmail hay trường nào khác của sổ.
    Nguồn nào phòng Drive bỏ khi đọc sổ thì ở đây cũng bỏ: dùng chính luật của nó (phong/drive.py _nguon_hop_le; _doc_so chỉ giữ TOI_DA_BAN nguồn
    theo mã đầu), không viết luật thứ hai."""
    from .phong.drive import TOI_DA_BAN, _nguon_hop_le      # nạp lúc gọi: phong/drive.py nạp mô-đun này
    from .tai_lieu import _gon_ten
    if tran is None or not isinstance(so, dict) or not isinstance(so.get('nguon'), list):
        return {}
    ban = [b for b in (ban if isinstance(ban, (list, tuple, set)) else []) if isinstance(b, str) and b]
    theo_ten = {}
    for b in ban:
        theo_ten.setdefault(_gon_ten(b), set()).add(b)
    tay = {_gon_ten(k): v for k, v in (drive_ban.items() if isinstance(drive_ban, dict) else ()) if isinstance(k, str) and isinstance(v, str) and v in ban}
    tran = {unicodedata.normalize('NFC', str(x)) for x in tran}
    gap, cua_ma, dem = {}, {}, 0
    for x in so['nguon']:
        ng = _nguon_hop_le(x)
        if not ng or ng['noi'] != 'ma':
            continue
        if dem >= TOI_DA_BAN:
            break
        dem += 1
        ma, con = ng['folder_id'], unicodedata.normalize('NFC', ng['con'])
        if not ma_hop_le(ma) or (tran and con not in tran):
            continue
        k = _gon_ten(con)
        b = tay.get(k) or (next(iter(theo_ten[k])) if len(theo_ten.get(k, ())) == 1 else '')
        if b:
            gap.setdefault(b, set()).add((ma, con))
            cua_ma.setdefault(ma, set()).add(b)
    kq = {}
    for b, x in sorted(gap.items()):
        if len(x) == 1:
            ma, ten = next(iter(x))
            if len(cua_ma[ma]) == 1 and ten_hop_le(ten):
                kq[b] = {'ma': ma, 'ten': ten}
    return kq


# ---------- Spec 018: Gmail chuẩn của bàn, tính từ họ và tên trên bảng nhân sự (khoá tai_khoan_google của ban-nay.json) ----------
# Ngoại lệ có chủ ý của luật "mã mới không chứa tên công ty" (spec QĐ-14): tiền tố là quy ước Gmail công ty đã chốt, phải khớp từng chữ
# với Bàn Việc (tram/lo_drive.py) và Apps Script (chuan-bi-thu-muc.gs); ba bên không dùng chung mã nên mỗi bên giữ một hằng.
TIEN_TO_GMAIL = 'bls.'
_GMAIL_TU_DK = re.compile(re.escape(TIEN_TO_GMAIL) + r'(?!(?:con|prn|aux|nul|com[0-9]|lpt[0-9])@)([a-z0-9]{3,26})@gmail\.com')   # trừ tên dành riêng của Windows


def ho_ten_hop_le(h):
    """Họ và tên đọc từ bảng (dữ liệu ngoài): chuỗi; NFC, bỏ khoảng trắng hai đầu; 1-120 ký tự; không ký tự điều khiển, định dạng (đảo chiều,
    độ rộng 0) hay ngắt dòng, đoạn (Cc, Cf, Zl, Zp). Sai luật thì None."""
    if not isinstance(h, str):
        return None
    h = unicodedata.normalize('NFC', h).strip()
    if not 1 <= len(h) <= 120 or any(unicodedata.category(c) in ('Cc', 'Cf', 'Zl', 'Zp') for c in h):
        return None
    return h


def gmail_tu_dang_ky(g):
    """B36: Gmail máy nhân viên tự báo (tên thiết bị Syncthing) để tự vào bàn. Dữ liệu không tin: phải đúng mẫu chữ thường
    bls.<3-26 chữ a-z, 0-9>@gmail.com, không chuẩn hoá hộ (chữ hoa, dấu chấm thêm, khoảng trắng đều sai). Trả tên bàn (phần sau bls.) hay ''.
    Cùng luật với gmail_noi của Bàn Việc và gmailTuDangKy_ của Apps Script; gmail_chuan(tên bàn) đúng là Gmail đó (spec 018)."""
    m = _GMAIL_TU_DK.fullmatch(g) if isinstance(g, str) and len(g) <= 40 else None
    return m.group(1) if m else ''


_TRANG_GHI = re.compile(r'https://script\.google\.com/macros/s/[A-Za-z0-9_-]{10,200}/exec')


def trang_ghi_hop_le(u):
    """B36: địa chỉ trang xác nhận (ứng dụng web Apps Script của tài khoản mẹ) trong cau-hinh.json; đúng mẫu /exec thì trả lại, không thì ''."""
    u = u.strip() if isinstance(u, str) else ''
    return u if _TRANG_GHI.fullmatch(u) else ''


def gmail_chuan(ho_ten):
    """bls.<họ và tên viết thường, bỏ dấu, đ -> d, chỉ a-z 0-9>@gmail.com; '' khi phần tên ngoài 3-26 ký tự hay không phải chuỗi."""
    from .tai_lieu import _gon_ten          # nạp lúc gọi, như thu_muc_ban
    if not isinstance(ho_ten, str):
        return ''
    g = _gon_ten(ho_ten)
    return TIEN_TO_GMAIL + g + '@gmail.com' if 3 <= len(g) <= 26 else ''


_EMAIL = re.compile(r'[a-z0-9._%+\-]{1,64}@[a-z0-9.\-]{1,190}\.[a-z]{2,24}')


def gmail_ngoai_le(v, ban):
    """B55: Gmail ngoại lệ luật bls. của các bàn chủ chỉ định, từ khoá drive_ngoai_le của cau-hinh.json = {"<email>": "<tên bàn>"}
    hay {"<email>": ["<tên bàn>", ...]} (một người nhiều máy, mỗi máy một bàn; chủ đặt). Email viết thường, so tên bàn không phân biệt
    hoa thường (NFC). '' khi khoá sai kiểu, bàn không có trong danh sách, hay hai email cho cùng một bàn (không đoán)."""
    if not isinstance(v, dict) or not isinstance(ban, str):
        return ''
    k = unicodedata.normalize('NFC', ban).casefold()
    def co(b):
        return any(isinstance(x, str) and unicodedata.normalize('NFC', x.strip()).casefold() == k for x in ([b] if isinstance(b, str) else b))
    ds = {e.strip().lower() for e, b in v.items() if isinstance(e, str) and isinstance(b, (str, list)) and len(e.strip()) <= 254
          and _EMAIL.fullmatch(e.strip().lower()) and co(b)}
    return ds.pop() if len(ds) == 1 else ''


def gmail_rut_gon(email):
    """Dạng so sánh của một địa chỉ: viết thường, bỏ khoảng trắng hai đầu; Gmail thì bỏ mọi dấu chấm trước @ (Gmail không phân biệt chấm)."""
    if not isinstance(email, str):
        return ''
    e = email.strip().lower()
    ten, a, mien = e.rpartition('@')
    return ten.replace('.', '') + '@' + mien if a and mien == 'gmail.com' else e


def ban_trung_gmail(cap):
    """Spec 019 M1: cap là [(nhãn, ô họ tên)] của mọi dòng bảng nhân sự. Trả set các nhãn thuộc một nhóm có từ hai nhãn khác nhau cùng
    Gmail chuẩn (so theo gmail_rut_gon); một nhãn hai dòng không tự trùng, ô không ra Gmail chuẩn thì không vào nhóm. Không ghi nhật ký."""
    nhom = {}
    for nhan, ho_ten in cap:
        g = gmail_rut_gon(gmail_chuan(ho_ten))
        if g:
            nhom.setdefault(g, set()).add(nhan)
    return {n for ds in nhom.values() if len(ds) > 1 for n in ds}


def giao_dien_moi_cho(cau_hinh, tran, ke_toan):
    """Các bàn được máy chủ ghi giao_dien "moi" vào ban-nay.json: tập tên bàn NFC (specs 015, data-model mục 4).

    cau_hinh: giao_dien_moi của cau-hinh.json. Danh sách: mỗi chuỗi trong đó là bật (nghĩa cũ, kể cả bàn kế toán, bàn ngoài trần).
    Đối tượng {"<bàn>": true | false}: true là bật, false là ghi rõ tắt, giá trị khác bỏ qua. Dạng khác: không bật bàn nào.
    tran: trần drive_chi_ban đã đọc theo luật của phòng Drive (_chi_ban_cau_hinh): danh sách khác rỗng thì mỗi bàn trong đó cũng bật,
    trừ bàn ghi rõ tắt và bàn kế toán; [] (không giới hạn) hay None (hỏng) thì không bật thêm bàn nào.
    ke_toan: tên các bàn kế toán; None khi không biết được, lúc đó không bật bàn nào nhờ trần. Mọi phép so theo NFC."""
    def n(x):
        return unicodedata.normalize('NFC', x)
    bat, tat = set(), set()
    if isinstance(cau_hinh, list):
        bat = {n(x) for x in cau_hinh if isinstance(x, str) and x}
    elif isinstance(cau_hinh, dict):
        bat = {n(k) for k, v in cau_hinh.items() if isinstance(k, str) and k and v is True}
        tat = {n(k) for k, v in cau_hinh.items() if isinstance(k, str) and k and v is False}
    if isinstance(tran, (list, tuple)) and tran and ke_toan is not None:
        kt = {n(t) for t in ke_toan if isinstance(t, str)}
        bat |= {n(t) for t in tran if isinstance(t, str) and t} - tat - kt
    return bat
