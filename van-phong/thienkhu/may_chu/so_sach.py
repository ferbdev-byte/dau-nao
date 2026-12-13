# -*- coding: utf-8 -*-
"""Sổ sách kế toán: khoá hệ thống kế toán, bàn kế toán, mở thư mục, cài và nâng quy trình sổ quỹ, máy soát sổ, khoá SePay.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (phần khác của máy chủ gọi theo tên phần: mc.ke_hoach.kh_tick)
from thienkhu.phong import facebook, website as phong_web  # noqa: E402


# ---------- Phong Ke toan: he thong ke toan cua cong ty chay o noi khac ----------
def kt_khoa():
    """Khoa doc do chu may dat vao file hub-tracking-key.txt (B92); chua co thi khoa ghi hub-write-key.txt (B98: ben ke toan nhan khoa ghi
    khi chua dat HUB_READ_TOKEN). Doc ca ban trong vung rieng cua ung dung Claude. May chu khong bao gio tao, ghi hay in khoa nay."""
    ds = facebook.thu_muc_khoa(os.path.dirname(KT_KHOA))
    for ten, mau in ((os.path.basename(KT_KHOA), KT_MAU), (phong_web.TEP_KHOA_GHI, phong_web.MA_KHOA_GHI)):
        k = facebook.doc_khoa(ten, ds, mau)[0]
        if k:
            return k
    return ''


KT_MAU = re.compile(r'[A-Za-z0-9_\-\.]{32,300}')   # ben ke toan chi mo cong khi khoa tu 32 ky tu


def mo_trang(url):
    os.startfile(url)


def ban_ke_toan():
    """Ten cac ban co tai khoan loai ke toan, theo quyen may chu tin (mc.ban.tk_xem: ban tu dang ky chi khi nguoi dieu hanh cap tren trang)."""
    with lock:
        ten = [u['name'] for u in snap.get('staff_base', [])]
    return [n for n in ten if 'ke-toan' in mc.ban.tk_xem(n)['quyen']]


def mo_thu_muc(p):
    try:
        os.startfile(p)
    except (OSError, AttributeError):
        logerr()


# ---------- Quy trinh so quy: to huong dan va file mau cua cong ty, may tu kiem so moi khi file ve ----------
# Quy trinh la mot ky nang chung (Chung\Claude\ky-nang\so-quy), nguoi dieu hanh cai bang mot lan bam o toa So Sach. Ban goc nam trong ma nguon,
# cai roi thi ban trong ky nang chung la ban dung: cong ty sua o do, ca nguoi lan may lam theo. Chua cai thi may chu khong mo so nao ra doc.
SQ_NGUON = os.path.join(HERE, 'quy-trinh', so_quy.MA)


def so_quy_cai():
    dich = os.path.join(KN_CHUNG, so_quy.MA)
    if os.path.exists(dich):
        return {'msg': 'Quy trình sổ quỹ đã có trong kỹ năng chung của công ty.'}
    try:
        os.makedirs(KN_CHUNG, exist_ok=True)
        ky_nang.chep(SQ_NGUON, dich)
    except (OSError, ValueError):
        logerr()
        return {'error': 'Không cài được quy trình sổ quỹ. Chi tiết nằm trong server.log.'}
    emit('sys', 'Người điều hành cài quy trình sổ quỹ vào kỹ năng chung của công ty: tờ hướng dẫn và file mẫu')
    return {'msg': 'Đã cài quy trình sổ quỹ. Bàn kế toán thấy file mẫu và tờ hướng dẫn trong Bàn Việc; sổ quỹ về tới máy chủ là máy tự kiểm. '
                   'Muốn đổi cách làm thì sửa SKILL.md trong Chung\\Claude\\ky-nang\\so-quy.'}


# Ban goc doi (them loai khoan, sua to huong dan) thi ban da cai chi duoc thay khi cong ty chua sua gi trong do: no con dung nguyen van mot ban goc cu.
# Ma bam tinh tren noi dung da bo dau xuong dong kieu Windows va dau BOM, de mot lan git doi dau dong khong lam ban cu thanh "da sua".
SQ_BAN_CU = {'SKILL.md': ('1fff3c46b72524173273212fe70b779d67792ce7d47c22a5044f02f894b11101',), 'mau-so-quy.csv': ('af5ada8447e912decb228f72035f449f30b296cc54b7bb98beb621338a4735c5',)}


def so_quy_nang():
    """Thay nhung file cua quy trinh so quy da cai ma con nguyen ban goc cu bang ban goc moi. File cong ty da sua thi de nguyen. Tra ve so file da thay."""
    dich, n = os.path.join(KN_CHUNG, so_quy.MA), 0
    chuan = lambda d: d.replace(b'\r\n', b'\n').lstrip(b'\xef\xbb\xbf')     # noqa: E731
    for ten, cu in SQ_BAN_CU.items():
        try:
            with open(os.path.join(dich, ten), 'rb') as f:
                da_cai = chuan(f.read(400000))
            with open(os.path.join(SQ_NGUON, ten), 'rb') as f:
                moi = chuan(f.read(400000))
            if da_cai == moi or hashlib.sha256(da_cai).hexdigest() not in cu:
                continue
            gat.ghi_de(os.path.join(dich, ten), moi)
            n += 1
        except OSError:
            continue
    if n:
        emit('sys', 'Quy trình sổ quỹ trong kỹ năng chung còn nguyên bản gốc cũ nên được thay bằng bản gốc mới (%d file). Bản công ty đã sửa thì không bị đụng tới' % n)
    return n


SO_SACH_PHONG = SoSach(KHO, ban=lambda: ban_ke_toan(), mo=lambda p: mo_thu_muc(p), kn=KN_CHUNG, cai=lambda: so_quy_cai())


def so_quy_soat_tick(now=None):
    """Nho tro ly doc nhung so quy vua duoc may kiem, theo dung to huong dan cua cong ty. Moi so moi ngay nhieu nhat mot lan, sau khi file dung yen.
    Tro ly chi nhan xet: moi con so da do ma tinh, va tro ly khong co cong cu nao de sua gi. Tra ve so so da doc."""
    hd = so_quy.huong_dan(os.path.join(KN_CHUNG, so_quy.MA))
    if not hd or not os.path.exists(CLAUDE):
        return 0
    n = 0
    for b in so_quy.cho_ai(SO_SACH_PHONG.thu_kiem, now or time.time()):
        try:
            hang = so_quy.doc_tep(b.get('nguon') or '')
        except ValueError as e:
            so_quy.ghi_ai(SO_SACH_PHONG.thu_kiem, b['khoa'], 'Không đọc lại được bản trong kho: %s.' % e, now or time.time(), hong=True)
            continue
        out, hong = mc.tro_ly.dau_nao_nghi(so_quy.loi_soat(hd, b, hang))
        so_quy.ghi_ai(SO_SACH_PHONG.thu_kiem, b['khoa'], hong or out, now or time.time(), hong=bool(hong))
        emit('phong', ('Trợ lý chưa đọc được sổ quỹ của bàn %s: %s' % (b['ban'], hong)) if hong else
             'Trợ lý đã đọc sổ quỹ của bàn %s theo tờ hướng dẫn của công ty; nhận xét nằm trong kết quả kiểm' % b['ban'], phong='sosach')
        n += 1
    return n


def so_quy_loop():
    time.sleep(40)
    try:
        so_quy_nang()
    except Exception:
        logerr()
    while True:
        try:
            so_quy_soat_tick()
        except Exception:
            logerr()
        time.sleep(60)


# ---------- Ngan hang: may chu tu ghi bien dong so du, ke toan giai trinh tung khoan trong Ban Viec ----------
def sepay_khoa():
    """Khoa SePay do nguoi dieu hanh tu dat vao file sepay.khoa (Notepad hay them duoi .txt nen nhan ca hai ten). May chu khong bao gio tao, ghi hay in khoa nay."""
    for p in (SEPAY_KHOA, SEPAY_KHOA + '.txt'):
        try:
            with open(p, 'rb') as f:
                d = f.read(1200)
        except OSError:
            continue
        k = d.decode('utf-16' if d[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig', 'ignore').strip()
        k = k[7:].strip() if k[:7].lower() == 'bearer ' else k
        if re.fullmatch(r'[A-Za-z0-9_\-\.\|:~+/=]{16,400}', k):
            return k
    return ''


def nh_mo_khoa():
    try:
        os.makedirs(CONF_DIR, exist_ok=True)
    except OSError:
        logerr()
    mo_thu_muc(CONF_DIR)
