# -*- coding: utf-8 -*-
"""Tài khoản của Bàn Việc: mỗi bàn một tài khoản, do người điều hành đặt trên máy chủ.

Máy chủ không gọi được máy nhân viên, nên tài khoản đi bằng file như mọi thứ khác: máy chủ ghi một file JSON vào
Nhan-vien\\<Tên>\\_hop-thu\\tai-khoan\\ của đúng bàn đó. Syncthing chỉ đưa thư mục của bàn nào về máy bàn đó, nên máy này không giữ
mã băm của bàn khác. File chỉ có muối và mã băm PBKDF2 của mật khẩu; mật khẩu không được lưu hay ghi vào nhật ký ở đâu cả.

Mật khẩu máy chủ cấp là mật khẩu TẠM, sinh ngẫu nhiên, chỉ hiện một lần cho người điều hành để đưa cho người dùng. Lần đầu mở Bàn Việc,
người dùng buộc phải đặt tên của mình và một mật khẩu mới; Bàn Việc ghi mã băm của mật khẩu mới vào _hop-thu\\mat-khau (do Bàn Việc ghi,
máy chủ chỉ đọc tên người dùng ở đó). Bản của người dùng gắn với một lần cấp (khoá 'cap'): cấp lại mật khẩu tạm thì bản đó hết hiệu lực.

Cấp lại, khoá, mở khoá, đổi quyền: máy chủ ghi THÊM một file mới, không sửa file cũ. File có tên lớn nhất là bản đang dùng.
Bàn Việc đọc file đó để kiểm mật khẩu (tram/khoa.py); định dạng ở hai nơi phải khớp nhau.
"""
import hashlib
import json
import os
import secrets

try:
    from . import ghi_an_toan as gat
except ImportError:          # cong-cu/dien-tap-phuc-hoi.py nạp tệp này như mô-đun đứng riêng (thư mục thienkhu trong sys.path)
    import ghi_an_toan as gat

THU_MUC = 'tai-khoan'
RIENG = 'mat-khau'               # trong _hop-thu: bản mật khẩu người dùng tự đặt, do Bàn Việc ghi
CHU_MK = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'   # bỏ các chữ dễ nhầm khi đọc cho nhau: I, O, 0, 1
KIEU = 'pbkdf2-sha256'
VONG = 600000
QUYEN = ('ke-toan',)            # loại tài khoản: có ke-toan là tài khoản kế toán (Bàn Việc mở ra màn hình bỏ sổ sách), rỗng là văn phòng
NGAN_NHAT, DAI_NHAT = 8, 200


def bam(mat_khau, muoi_hex, vong):
    return hashlib.pbkdf2_hmac('sha256', mat_khau.encode('utf-8'), bytes.fromhex(muoi_hex), int(vong)).hex()


def loi_mat_khau(mat_khau):
    """Lời báo khi mật khẩu không dùng được, hoặc chuỗi rỗng khi được."""
    if not isinstance(mat_khau, str) or len(mat_khau) < NGAN_NHAT:
        return 'Mật khẩu cần ít nhất %d ký tự.' % NGAN_NHAT
    if len(mat_khau) > DAI_NHAT:
        return 'Mật khẩu dài quá %d ký tự.' % DAI_NHAT
    if mat_khau.strip() != mat_khau:
        return 'Mật khẩu không bắt đầu hay kết thúc bằng dấu cách.'
    return ''


def sinh_mat_khau():
    """Mật khẩu tạm ngẫu nhiên, dạng ABCD-EFGH-JKLM: mười hai ký tự, khoảng 60 bit."""
    return '-'.join(''.join(secrets.choice(CHU_MK) for _ in range(4)) for _ in range(3))


def _quyen(ds):
    return sorted({q for q in (ds or []) if q in QUYEN})


def soan(nguoi, mat_khau, quyen, now):
    """Nội dung file tài khoản cho một lần cấp mật khẩu tạm. 'cap' là mốc của lần cấp này: bản mật khẩu người dùng tự đặt gắn vào nó."""
    muoi, vong = secrets.token_hex(16), VONG
    return {'v': 1, 'nguoi': nguoi, 'kieu': KIEU, 'vong': vong, 'muoi': muoi, 'bam': bam(mat_khau, muoi, vong), 'quyen': _quyen(quyen), 'khoa': False,
            'tam': True, 'cap': now, 'luc': now}


def soan_tu_dat(nguoi, now):
    """B36: tài khoản văn phòng cho bàn tự đăng ký. Không có mật khẩu tạm nào để trao: mã băm là của một chuỗi ngẫu nhiên bỏ ngay;
    'tu_dat' cho Bàn Việc mở phiên đầu không cần mật khẩu, và phiên đó phải đặt tên và mật khẩu mới (như mật khẩu tạm)."""
    return dict(soan(nguoi, secrets.token_urlsafe(24), [], now), tu_dat=True)


def _thu_muc(kho, nguoi):
    return os.path.join(kho, 'Nhan-vien', nguoi, '_hop-thu', THU_MUC)


def moi_nhat(kho, nguoi):
    """Bản tài khoản đang dùng của một bàn, hoặc None. Chỉ xét file có tên lớn nhất: nó hỏng thì coi như chưa có tài khoản, không lùi về bản cũ."""
    d = _thu_muc(kho, nguoi)
    try:
        ten = sorted(f for f in os.listdir(d) if f.endswith('.json') and f[:-5].isdigit())
    except OSError:
        return None
    if not ten:
        return None
    try:
        with open(os.path.join(d, ten[-1]), encoding='utf-8') as f:
            tk = json.load(f)
    except (OSError, ValueError, RecursionError):       # RecursionError: JSON lồng quá sâu (B160)
        return None
    return tk if isinstance(tk, dict) and tk.get('kieu') == KIEU and tk.get('muoi') and tk.get('bam') else None


def ghi(kho, nguoi, tk):
    """Ghi một bản tài khoản mới. Chỉ tạo file mới, không bao giờ sửa file đã có."""
    d = _thu_muc(kho, nguoi)
    os.makedirs(d, exist_ok=True)
    so = int(tk['luc'] * 1000)
    while True:
        p = os.path.join(d, '%015d.json' % so)
        try:
            gat.tao_moi(p, json.dumps(tk, ensure_ascii=False), ma_hoa='utf-8', xuong_dong='\n')
            return p
        except FileExistsError:
            so += 1


def doi(kho, nguoi, now, khoa=None, quyen=None):
    """Khoá, mở khoá hoặc đổi quyền mà không đổi mật khẩu: chép bản đang dùng sang một bản mới. Trả về bản mới, hoặc None nếu bàn chưa có tài khoản."""
    tk = moi_nhat(kho, nguoi)
    if not tk:
        return None
    tk = dict(tk, luc=now)
    if khoa is not None:
        tk['khoa'] = bool(khoa)
    if quyen is not None:
        tk['quyen'] = _quyen(quyen)
    ghi(kho, nguoi, tk)
    return tk


def rieng(kho, nguoi, cap):
    """Tên người dùng đã đặt và lúc họ đặt mật khẩu riêng, cho đúng lần cấp `cap`: (tên, lúc) hoặc ('', None). Máy chủ không đọc mã băm ở đây."""
    d = os.path.join(kho, 'Nhan-vien', nguoi, '_hop-thu', RIENG)
    try:
        ten = sorted(f for f in os.listdir(d) if f.endswith('.json') and f[:-5].isdigit())
        with open(os.path.join(d, ten[-1]), encoding='utf-8') as f:
            r = json.loads(f.read(4000))
        if cap is None or r.get('goc') != cap:
            return '', None
        luc = float(r.get('luc') or 0)
        return ' '.join(str(r.get('ten') or '').split())[:40], luc if 0 < luc < 1e11 else None      # NaN, vô cực không lên /api/state (B160)
    except (OSError, ValueError, IndexError, AttributeError, TypeError, RecursionError, OverflowError):     # B160: JSON lồng quá sâu, số quá lớn
        return '', None


def xem(kho, nguoi):
    """Phần cho trang điều hành: có tài khoản chưa, đang khoá không, quyền gì, cấp lúc nào, người dùng đã đặt tên và mật khẩu riêng chưa. Không có muối hay mã băm."""
    tk = moi_nhat(kho, nguoi)
    ten, doi_luc = rieng(kho, nguoi, tk.get('cap')) if tk else ('', None)
    return {'co': bool(tk), 'khoa': bool(tk and tk.get('khoa')), 'quyen': _quyen((tk or {}).get('quyen')), 'luc': (tk or {}).get('cap') or (tk or {}).get('luc'),
            'tam': bool(tk) and doi_luc is None, 'ten': ten, 'doi_luc': doi_luc}


def kiem(kho, nguoi, mat_khau):
    """B44, kênh bàn: mật khẩu có đúng của bàn này không, theo đúng luật của Bàn Việc (tram/khoa.dang_nhap): đã đặt mật khẩu riêng cho lần cấp
    đang dùng thì chỉ mật khẩu đó, chưa thì mật khẩu tạm; tài khoản bị khoá thì không. Trả bản tài khoản khi đúng, None khi sai.
    Khác Bàn Việc một chỗ: tài khoản bàn tự đăng ký (tu_dat) chưa đặt mật khẩu thì không vào được kênh, vì không có gì để kiểm."""
    tk = moi_nhat(kho, nguoi)
    if not tk or tk.get('khoa') or not isinstance(mat_khau, str) or not 0 < len(mat_khau) <= 200:
        return None
    r = None
    d = os.path.join(kho, 'Nhan-vien', nguoi, '_hop-thu', RIENG)
    try:
        ten = sorted(f for f in os.listdir(d) if f.endswith('.json') and f[:-5].isdigit())
        with open(os.path.join(d, ten[-1]), encoding='utf-8') as f:
            x = json.loads(f.read(4000))
        if isinstance(x, dict) and x.get('kieu') == KIEU and x.get('goc') == tk.get('cap') and tk.get('cap') is not None:
            r = x
    except (OSError, ValueError, IndexError, RecursionError):
        pass
    ban = r or (None if tk.get('tu_dat') is True else tk)
    try:
        if ban and 100000 <= int(ban.get('vong') or 0) <= 5000000 and secrets.compare_digest(bam(mat_khau, ban['muoi'], ban['vong']), str(ban['bam'])):
            return tk
    except (KeyError, ValueError, TypeError, OverflowError):     # OverflowError: vong vô cực (B160)
        pass
    return None
