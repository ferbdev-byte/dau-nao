# -*- coding: utf-8 -*-
"""Nền của máy chủ: cấu hình (cau-hinh.json và biến môi trường), đường dẫn, khoá và trạng thái dùng chung (snap, events), ghi sự kiện (emit),
ghi lỗi (logerr), gửi tin (notify). Mọi phần khác lấy hết tên ở đây bằng `from thienkhu.may_chu.nen import *`.
"""
import collections, datetime, glob, hashlib, http.server, json, os, re, shutil, socketserver, ssl, subprocess, sys, threading, time, traceback
import ctypes, unicodedata, urllib.parse, urllib.request
from thienkhu import gop_y  # noqa: E402  (gop y cua cac ban gui nguoi dieu hanh)
from thienkhu import ghi_an_toan as gat  # noqa: E402  (ghi an toàn: tạm, fsync, thay một bước)
from thienkhu import doi_hinh, lich, hop_thu, ke_hoach, ke_toan, kinh_nghiem, ky_nang, mien, ngan_hang, phong, quan_ly, so_quy, tai_khoan, tai_lieu, vong  # noqa: E402  (mien: quy tac thuan tuy; hop_thu: doc hop thu; ke_toan: hoi he thong ke toan; ky_nang: danh muc ky nang; phong: phong ban la mo-dun)
from thienkhu.phong.ke_toan import KeToan  # noqa: E402
from thienkhu.phong.tay_may import TayMay  # noqa: E402
from thienkhu.phong.marketing import Marketing  # noqa: E402
from thienkhu.phong.thu_kho import ThuKho  # noqa: E402
from thienkhu.phong.thu_ky import ThuKy  # noqa: E402
from thienkhu.phong.so_sach import SoSach  # noqa: E402
from thienkhu.phong.ngan_hang import NganHang  # noqa: E402
from thienkhu.phong.drive import TaiLieuDrive  # noqa: E402

HOME = os.path.expanduser('~')
CONF_DIR = os.path.join(os.environ.get('APPDATA', HOME), 'TrungTam')  # ngoai kho va ngoai git
if not os.path.isdir(CONF_DIR) and os.path.isdir(os.path.join(os.environ.get('APPDATA', HOME), 'ThienKhu')):
    CONF_DIR = os.path.join(os.environ.get('APPDATA', HOME), 'ThienKhu')  # may da cau hinh tu thoi ten cu


def load_conf(path=None):
    try:
        with open(path or os.path.join(CONF_DIR, 'cau-hinh.json'), encoding='utf-8-sig') as f:
            c = json.load(f)
        return c if isinstance(c, dict) else {}
    except Exception:
        return {}


CONF = load_conf()


def conf(key, env, default):
    """Thu tu uu tien: bien moi truong, roi cau-hinh.json, roi mac dinh."""
    v = os.environ.get(env) if env else None
    return v if v not in (None, '') else CONF.get(key, default)


def hhmm(key, default):
    try:
        h, m = str(conf(key, None, default)).split(':')
        return int(h) % 24, int(m) % 60
    except Exception:
        h, m = default.split(':')
        return int(h), int(m)


KHO = str(conf('kho', 'DAUNAO_KHO', r'C:\Kho'))
# Cau hinh khong bi mat con duoc doc o _DAU-NAO\cau-hinh.json trong kho (ngoai git): gio, ten, dia chi. File trong %APPDATA% thang.
# Ly do co noi thu hai: mot chuong trinh dong goi kieu MSIX (nhu ung dung Claude) ghi vao %APPDATA% thi file roi vao vung rieng cua no, may chu khong thay.
# Bi mat (khoa doc ke toan, token thong bao) khong bao gio dat o day: chung chi nam trong %APPDATA%\TrungTam.
CONF_KHO = os.path.join(KHO, '_DAU-NAO', 'cau-hinh.json')
CONF = dict(load_conf(CONF_KHO), **CONF)
# Ten la thu HIEN THI va doi duoc qua cau hinh. Ma (app 'thien-khu', goi thienkhu, bien THIENKHU_*, DAUNAO_*) la ma, khong phai ten: khong doi.
TEN_CONG_TY_MD = 'Công Ty Bảo Long Scrap'
TEN_CONG_TY = ' '.join(str(conf('ten_cong_ty', 'THIENKHU_TEN_CONG_TY', TEN_CONG_TY_MD)).split())[:60] or TEN_CONG_TY_MD
TEN_NGAN = ' '.join(str(conf('ten_ngan', None, mien.ten_ngan(TEN_CONG_TY))).split())[:40] or TEN_CONG_TY  # ten goi gon: bo chu 'Cong ty' o dau
PORT = int(conf('cong', 'DAUNAO_PORT', 8765))
REPORT_AT = hhmm('gio_bao_cao', '07:35')
BACKUP_AT = hhmm('gio_sao_luu', '22:00')
REMIND_AT = hhmm('gio_nhac_viec', '17:00')
HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # thư mục van-phong
CLAUDE = os.path.join(HOME, '.local', 'bin', 'claude.exe')
PROJECT = os.path.join(HOME, '.claude', 'projects', KHO.replace(':', '-').replace('\\', '-').replace('/', '-'))
NOTIFY_CFG = os.path.join(CONF_DIR, 'thong-bao.json')  # ngoai kho: khong dong bo, khong sao luu
REMOTE = str(conf('remote_sao_luu', 'THIENKHU_REMOTE', 'saoluu'))
EXT_LABELS = ('saoluu', 'sao-luu', 'sao luu', 'backup')
RCLONE_LOG = str(conf('nhat_ky_rclone', 'THIENKHU_RCLONE_LOG', r'C:\rclone\backup.log'))   # đổi được để diễn tập một máy chủ thứ hai trên cùng máy
# Tai lieu Google Docs cua cong ty keo ve kho moi dem (thienkhu/phong/drive.py). Lan dang nhap rieng, chi doc, cat duoi mot ten remote khac voi remote sao luu.
REMOTE_TL = str(conf('remote_tai_lieu', 'THIENKHU_REMOTE_TL', 'tailieu'))
REMOTE_TL = REMOTE_TL if re.fullmatch(r'[A-Za-z0-9_\-]{1,40}', REMOTE_TL) and REMOTE_TL != REMOTE else 'tailieu'
# Mã hoá bản sao lưu cloud (rclone crypt) là BẮT BUỘC: mọi thứ lên Google Drive đi qua remote crypt này, bọc "<REMOTE>:BaoLong-MaHoa".
# Người điều hành tạo nó bằng cong-cu/khoa-sao-luu.py (khoá sinh ngẫu nhiên, chỉ hiện trên màn hình của người điều hành). Không có cách tắt:
# đặt rỗng hay sai dạng thì dùng tên mặc định, và chưa có remote crypt mang tên đó thì không có gì được chép lên cloud.
REMOTE_MA = str(conf('remote_sao_luu_ma', 'THIENKHU_REMOTE_MA', 'saoluu-ma'))
REMOTE_MA = REMOTE_MA if re.fullmatch(r'[A-Za-z0-9_\-]{1,40}', REMOTE_MA) and REMOTE_MA not in (REMOTE, REMOTE_TL) else 'saoluu-ma'
THU_MUC_MA = 'BaoLong-MaHoa'     # thư mục trên Drive (của remote sao lưu) chứa dữ liệu đã mã hoá
DRIVE_AT = hhmm('gio_keo_drive', '21:30')
try:
    # B265a-3: file moi tren Drive phai co trong danh muc trong 5 phut. Tre toi da = nhip + 60 giay (luot kiem moi phut) + ~15 giay keo + vai giay quet va OCR
    DRIVE_LAP = max(0, min(720, int(conf('drive_lap_phut', 'THIENKHU_DRIVE_LAP', 3)))) * 60     # trong gio lam keo lai moi chung nay phut; 0 thi chi keo moi dem
except (TypeError, ValueError):
    DRIVE_LAP = 3 * 60
try:
    DRIVE_LAP_NGOAI = max(0, min(720, int(conf('drive_lap_ngoai_phut', 'THIENKHU_DRIVE_LAP_NGOAI', 5)))) * 60     # B90: ngoai gio lam va Chu nhat keo moi chung nay phut; 0 thi chi keo moi dem
except (TypeError, ValueError):
    DRIVE_LAP_NGOAI = 5 * 60
DRIVE_GIO_LAM = (hhmm('drive_gio_lam_tu', '07:00'), hhmm('drive_gio_lam_den', '19:00'))
AO = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Programs', 'agent-orchestrator', 'resources', 'daemon', 'ao.exe')
AO_PROJECT = str(conf('du_an_ao', 'THIENKHU_AO_PROJECT', 'dau-nao'))
# He thong ke toan cua cong ty chay o noi khac (Bao Long Hub). Dia chi la cau hinh, khong viet trong ma; khoa doc nam trong file rieng ngoai kho.
KT_WEB = ke_toan.dia_chi(conf('ke_toan_web', 'THIENKHU_KE_TOAN_WEB', ''))
KT_API = ke_toan.dia_chi(conf('ke_toan_api', 'THIENKHU_KE_TOAN_API', ''))
KT_TRANG = str(conf('ke_toan_trang', None, '/accounting'))
KT_TRANG = KT_TRANG if re.fullmatch(r'/[A-Za-z0-9_\-/]{0,80}', KT_TRANG) else ''
KT_KHOA = os.path.join(CONF_DIR, 'hub-tracking-key.txt')   # B92: chu tu tao va tu dan, cung chuoi voi HUB_READ_TOKEN tren Render
try:
    KT_NHIP = max(120, min(3600, int(conf('ke_toan_nhip', 'THIENKHU_KE_TOAN_NHIP', 900))))   # giay giua hai lan hoi tham (B92: 15 phut)
except (TypeError, ValueError):
    KT_NHIP = 900
# Bien dong ngan hang doc qua SePay (thienkhu/ngan_hang.py). Khoa do nguoi dieu hanh tu dat vao file rieng ngoai kho; chua co file thi may chu khong goi ra mang.
SEPAY_KHOA = os.path.join(CONF_DIR, 'sepay.khoa')
NH_GOC = ngan_hang.dia_chi(conf('sepay_api', 'THIENKHU_SEPAY_API', ngan_hang.GOC))
NH_TU = str(conf('ngan_hang_tu', None, ''))   # 'YYYY-MM-DD': ep ngay bat dau ghi; de trong thi ghi tu dau ngay noi lan dau
WALL = ('claude-code', 'agy', 'codex', 'gemini')
BAOCAO = os.path.join(KHO, '_DAU-NAO', 'Bao-cao')
BEAT = os.path.join(HERE, 'canh-gac.beat')
LOG = os.path.join(HERE, 'server.log')   # nhật ký lỗi logerr() ghi; khung kiểm thử trỏ nó vào thư mục tạm
# Tình trạng tín hiệu sống do lính canh ghi (specs/002-tin-hieu-song/contracts/tep-trang-thai.md). Không có địa chỉ; máy chủ chỉ đọc, lọc như dữ liệu.
TIN_HIEU_SONG = os.path.join(HERE, 'tin-hieu-song.json')
_TSH_LY_DO = ('chua-dat', 'sai-cho', 'khong-hop-le')
_TSH_LOI = ('tu-choi', 'qua-gio', 'ten-mien', 'ma-tra-ve', 'chua-xong', 'khac')


def _so_nguyen(v):
    return v if isinstance(v, int) and not isinstance(v, bool) else None


def doc_tin_hieu_song():
    """Tệp tình trạng tín hiệu sống: None khi không có tệp, False khi có mà không đọc được (lỗi đọc, quá 4 KB, không phải JSON object,
    phien_ban khác 1), không thì dict chỉ gồm các khoá của hợp đồng, giá trị lạ thay bằng giá trị an toàn. Đọc tên TIN_HIEU_SONG lúc gọi."""
    p = TIN_HIEU_SONG
    try:
        with open(p, 'rb') as f:
            raw = f.read(4097)
    except FileNotFoundError:
        return None
    except Exception:
        return False
    try:
        if len(raw) > 4096:
            return False
        d = json.loads(raw.decode('utf-8-sig'))
    except Exception:
        return False
    if not isinstance(d, dict) or _so_nguyen(d.get('phien_ban')) != 1:
        return False
    lc = d.get('lan_cuoi')
    if isinstance(lc, dict):
        ma = _so_nguyen(lc.get('ma'))
        loi = lc.get('loi')
        lc = {'luc': _so_nguyen(lc.get('luc')),
              'loai': lc.get('loai') if lc.get('loai') in ('song', 'hong') else 'song',
              'ket_qua': lc.get('ket_qua') if lc.get('ket_qua') in ('duoc', 'loi') else 'loi',
              'loi': None if loi is None else (loi if loi in _TSH_LOI else 'khac'),
              'ma': ma if ma is not None and 100 <= ma <= 599 else None}
    else:
        lc = None
    return {'phien_ban': 1, 'bat': d.get('bat') if isinstance(d.get('bat'), bool) else False,
            'ly_do': d.get('ly_do') if d.get('ly_do') in _TSH_LY_DO else None,
            'bat_dau': _so_nguyen(d.get('bat_dau')), 'bat_tu': _so_nguyen(d.get('bat_tu')), 'cap_nhat': _so_nguyen(d.get('cap_nhat')),
            'lan_cuoi': lc, 'lan_duoc': _so_nguyen(d.get('lan_duoc'))}


def tin_hieu_song_dat():
    """True khi tệp cau-hinh.json riêng (trong CONF_DIR) có tin_hieu_song_url là chuỗi khác rỗng. Đọc tệp mỗi lần gọi, chỉ trả có hay không:
    máy chủ không giữ, không trả, không ghi địa chỉ."""
    v = load_conf().get('tin_hieu_song_url')
    return isinstance(v, str) and bool(v.strip())
NOWIN = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
SKIP_DIRS = {'.stversions', '.stfolder', '.claude', '.git', '__pycache__', 'Nhat-ky', hop_thu.TEN, ky_nang.TEN, '_so-quy', '_Ke-toan', '_Drive', '_Drive-cu', '_Drive-rut', '_Drive-ban', '_Khoi-phuc'}   # _so-quy: thu muc cua ban thu so thu chi da bo; _Ke-toan: kho so sach cua cong ty trong Luu-tru (phong/so_sach.py), khong thanh ho so
SO_SACH = 'Ke-toan'   # trong thu muc cua tung nguoi: so sach ke toan bo vao cuoi ngay. Khong phai ho so chung: khong lap muc luc, khong dua cho ban khac (thienkhu/phong/so_sach.py) | set(hop_thu.TEN_CU)
# Tay May: cong cu dieu khien ung dung tren may host (agent-desktop). May chu chi xem da cai chua va lan dung gan nhat, khong bao gio chay no.
# Hai noi co the cai: thu muc rieng trong .local (noi moi chuong trinh deu thay) va thu muc npm toan may.
AD_GOI_DS = [os.path.join(HOME, '.local', 'agent-desktop-cli', 'node_modules', 'agent-desktop', 'package.json'),
             os.path.join(os.environ.get('APPDATA', ''), 'npm', 'node_modules', 'agent-desktop', 'package.json')]
AD_NHA = os.path.join(HOME, '.agent-desktop')
KN_CHUNG = os.path.join(KHO, 'Chung', 'Claude', 'ky-nang')
VAI_CHUNG = os.path.join(KHO, 'Chung', 'Claude', 'vai')   # vai cua tac nhan, cong ty soan san; Tram tren may nhan vien doc o day   # ky nang chung cua ca cong ty; chi chu dua ky nang vao day
LOG_DIR = os.path.join(KHO, '_DAU-NAO', 'Nhat-ky')  # nhat ky ben: moi su kien mot dong, nam trong kho de duoc sao luu
HUB = hop_thu.TEN  # hop thu giua trung tam va Claude cua tung nguoi: viec-moi, dang-lam, viec-xong, trang-thai
KHO_RULE = '//' + KHO[0].lower() + KHO[2:].replace('\\', '/').rstrip('/')
# Tên giống bí mật: so sau khi bỏ dấu và về chữ thường (sensitive), nên "Mật Khẩu", "MAT-KHAU", "mật_khẩu" là một. Một danh sách dùng chung
# cho cảnh báo trên trang, bộ lọc sao lưu và hàng rào đọc của Claude.
SENS = ('cookie', 'password', 'passwd', 'mat khau', 'mat-khau', 'matkhau', 'mat_khau', 'token', 'secret', 'credential',
        'session', '.env', 'id_rsa', '.pem', '.pfx', '.kdbx', '2fa', 'private key', 'private-key', 'private_key', 'privatekey',
        'api key', 'api-key', 'api_key', 'apikey', 'rclone.conf', 'id_ed25519', 'id_ecdsa', 'id_dsa', 'google-oauth', 'netrc')
SENS_DUOI = ('.khoa', '.key', '.p12', '.ppk', '.keystore', '.jks')      # đuôi của tệp khoá
# Thư mục hệ thống giữ mã băm mật khẩu Bàn Việc (_hop-thu\tai-khoan do máy chủ cấp, _hop-thu\mat-khau do Bàn Việc ghi): không phải tệp lạ
# tên giống bí mật nên không cảnh báo; sao lưu có luật riêng cho chúng (cloud không chép, ổ ngoài chép).
SENS_HE_THONG = (('_hop-thu', 'tai-khoan'), ('_hop-thu', 'mat-khau'))
_SENS_VIET = ('mật khẩu', 'mật-khẩu', 'mật_khẩu', 'mậtkhẩu')


def _hoa_thuong(k):
    return {k, k.lower(), k.upper(), k.capitalize(), k.title()}


# Dạng glob của cùng danh sách, cho nơi chỉ so được theo mẫu: hàng rào đọc của Claude (phân biệt hoa thường nên kê đủ dạng) và luật rclone
# (rclone chạy --ignore-case). Glob không bỏ dấu được và chỉ xét tên tệp, nên sao lưu còn tự quét kho bằng sensitive_path trước mỗi lượt.
SENS_GLOBS = tuple(sorted({'*%s*' % b for k in SENS + _SENS_VIET for b in _hoa_thuong(k)} | {'*' + b for d in SENS_DUOI for b in _hoa_thuong(d)}))
# Sao lưu chép gì (bộ lọc rclone theo thứ tự: luật đầu tiên khớp thì dùng, không khớp luật nào thì chép; không phân biệt hoa thường).
# Bỏ: thư mục riêng của Syncthing và của Claude Code (trừ .claude\settings.json: hàng rào quyền của Claude trong kho, không ở đâu khác), tệp tạm; thứ dựng lại được bằng cong-cu/phat-hanh.py (Bàn Việc, rclone cho các bàn, bản
# cập nhật trong hộp thư từng bàn); tệp mục lục đang mở (chép bản chụp muc-luc-anh.db thay vào); tệp tên giống bí mật; trong _DAU-NAO chỉ chép
# dữ liệu chạy (Nhat-ky, Bao-cao, tệp ở gốc như cau-hinh.json): mã đã nằm trên GitHub, app (OCR, bản dựng) và Cho-xoa không phải hồ sơ.
# Phân loại đầy đủ và lý do: docs/PHUC-HOI-HOST.md.
BK_TAI_TAO = ('/Chung/Claude/tram/**', '/Chung/Claude/cong-cu/**', '_hop-thu/cap-nhat/**')
BK_LOC = ('.stversions/**', '.stfolder/**', '+ /.claude/settings.json', '+ /Nhan-vien/*/.claude/settings.json', '.claude/**', '*.partial', '~$*') + BK_TAI_TAO + ('/_DAU-NAO/Nhat-ky/muc-luc.db*',) + SENS_GLOBS \
    + ('+ /_DAU-NAO/Nhat-ky/**', '+ /_DAU-NAO/Bao-cao/**', '+ /_DAU-NAO/*', '- /_DAU-NAO/**')
# Riêng cloud bỏ thêm, trước mọi luật khác: kho mật và mã băm mật khẩu Bàn Việc (cả bản máy chủ cấp lẫn bản người dùng tự đặt) không lên mạng.
# Ổ ngoài vẫn giữ.
BK_LOC_CLOUD = ('/Luu-tru/Mat/**', '_hop-thu/tai-khoan/**', '_hop-thu/mat-khau/**')
# Claude tra loi cau hoi chi duoc doc trong kho, va khong duoc doc file co ten giong bi mat
# Khong cap Grep: Grep doc duoc noi dung file ngoai kho
ASK_ALLOW = 'Read(%s/**),Glob' % KHO_RULE
# Hang rao cung cho Claude tra loi cau hoi: chi hai cong cu doc; --restricted bo qua cai dat rieng cua may va nhot cong cu file
# trong thu muc lam viec; --strict-mcp-config khong nap connector hay plugin nao (neu khong, phien nay thay ca Gmail, co so du lieu...)
ASK_RAO = ('--tools', 'Read,Glob', '--restricted', '--strict-mcp-config')
# Phien chi nghi tren chu dua vao (vi du quan ly xem lai viec mot ban da lam xong): khong co cong cu nao, khong mo duoc file nao trong kho
KHONG_CONG_CU = ('--tools', '', '--restricted', '--strict-mcp-config')
# Model cho moi lan may chu goi Claude. Ghim han mot model de chi phi va chat luong khong doi theo mac dinh cua tai khoan dang dang nhap.
# Doi bang khoa "model" trong cau-hinh.json; ghi sai dang thi dung mac dinh nay.
AI_MODEL_MAC_DINH = 'claude-opus-5-5'
AI_MODEL = str(conf('model', 'DAUNAO_MODEL', AI_MODEL_MAC_DINH)).strip()
if not re.fullmatch(r'[a-z0-9][a-z0-9.\-]{2,63}', AI_MODEL):
    AI_MODEL = AI_MODEL_MAC_DINH
ASK_MODEL = ('--model', AI_MODEL)
ASK_DENY = ','.join(['Read(%s/**/%s)' % (KHO_RULE, g) for g in SENS_GLOBS] + ['Read(%s/_DAU-NAO/.dang-ghi/**)' % KHO_RULE] +   # .dang-ghi: tệp tạm của mọi lần ghi (phiếu, tài khoản, bản chụp chưa lọc)
                    ['Read(%s/%s)' % (KHO_RULE, x) for x in ('**/_hop-thu/tin-nhan.json', '**/_hop-thu/tin-gui/**', '_DAU-NAO/Nhat-ky/nhan-tin*', '**/_hop-thu/xin-tl.json', '_DAU-NAO/Nhat-ky/xin-tai-lieu*',
                                                           '**/_hop-thu/theo-doi.json', '_DAU-NAO/Nhat-ky/nhan-tep/**', '**/_hop-thu/tro-ly-zalo.json',   # B265b: tiền API và lỗi của trợ lý Zalo chỉ cho bàn người điều hành
                                                           '**/_hop-thu/tim/**', '_DAU-NAO/Nhat-ky/muc-luc.db-*')])   # B124: câu tìm, tệp mở, màn mở của từng bàn   # B87: tên tệp từng bàn đã đẩy lên   # B73: tin nhắn giữa các bàn là chuyện riêng, trợ lý không đọc
# Hỏi hệ thống (/api/ask, che_do 'he-thong'): Claude chỉ đọc được vùng hệ thống của Host (_DAU-NAO: nhật ký, báo cáo, tài liệu và mã hệ thống);
# KHÔNG đọc được tài liệu công việc: thư mục nhân sự, Chung, Luu-tru (cả bản kéo từ Drive và sổ phiên bản), mọi mục khác ở gốc kho, file chờ xoá,
# sổ mục lục (giữ chữ của mọi tài liệu). Tài liệu chỉ hỏi qua kho tri thức (che_do 'tai-lieu'), có kiểm quyền và dẫn nguồn.
# Hàng rào do máy chủ đặt khi gọi Claude, không dựa vào lời dặn trong câu hỏi: hai lớp. (1) Thư mục làm việc là _DAU-NAO và --restricted: công cụ
# đọc chỉ dùng được bên trong thư mục làm việc. (2) Luật cấm của Claude CLI cho mọi mục khác ở gốc kho, file chờ xoá, sổ mục lục, tệp tên giống bí mật.
HT_THU_MUC = '_DAU-NAO'
HT_TEP_GOC = ()                                                # --restricted không cho Claude đọc ngoài thư mục làm việc: không cấp thêm tệp nào ở gốc kho
HT_CAM = ('Cho-xoa', 'Cho-xoa/**', '**/Cho-xoa', '**/Cho-xoa/**', 'Nhat-ky/muc-luc*', 'Nhat-ky/nhan-tin*', 'Nhat-ky/xin-tai-lieu*', 'Nhat-ky/nhan-tep', 'Nhat-ky/nhan-tep/**',        # trong _DAU-NAO; Cho-xoa ở mọi tầng; nhan-tin*: kho tin nhắn (B73)
          '.dang-ghi', '.dang-ghi/**')                                                       # tệp tạm của ghi an toàn: có thể là chữ chưa lọc
# Hỏi hệ thống chỉ có công cụ Read, không có Glob: Glob liệt kê cả tên tệp trong thư mục bị cấm đọc (luật cấm của Claude CLI không lọc kết quả
# liệt kê trong thư mục làm việc). Tệp nào đọc được thì máy chủ tự liệt kê (danh_muc_he_thong), không bao giờ có Cho-xoa hay sổ mục lục.
HT_RAO = ('--tools', 'Read', '--restricted', '--strict-mcp-config')
HT_DANH_MUC = (('', 20), ('Bao-cao', 30), ('Nhat-ky', 60), ('Nhat-ky/ke-hoach', 20), ('Nhat-ky/nhan-xet', 20), ('docs', 60))   # (thư mục, số tệp mới nhất)
# Hai tài liệu hệ thống ở gốc kho mà Hỏi hệ thống được tham chiếu: máy chủ tự đọc ĐÚNG hai tệp này (sau khi kiểm) rồi đưa nội dung vào lời hỏi.
# Claude không được thêm quyền đọc nào, nên không có đường dẫn nào (tương đối, đổi hoa thường, lối tắt, liên kết) mở rộng được phạm vi.
HT_THAM_CHIEU = ('DIEU-LE.md', 'SO-TAY.md')
HT_THAM_CHIEU_TOI_DA = 64 * 1024
_BI_MAT_ND = re.compile(r'(?:mật\s*khẩu|mat\s*khau|password|passwd|token|api[\s_-]?key|secret|client_secret|cookie)\s*[:=]\s*(?:(?=\S*\d)\S{4,}|\S{12,})'
                        r'|-----BEGIN [A-Z ]*PRIVATE KEY-----|(?<![A-Za-z0-9])[A-Za-z0-9+/_\-]{40,}(?![A-Za-z0-9])', re.I)


def tham_chieu_he_thong(kho=None):
    """[(tên, chữ hay None, lý do)] cho từng tài liệu trong HT_THAM_CHIEU. Chỉ đưa chữ khi tệp an toàn: tệp thường (không phải lối tắt, liên kết, điểm
    nối), chỉ một liên kết cứng, nằm đúng ở gốc kho với đúng tên, không quá HT_THAM_CHIEU_TOI_DA, là chữ UTF-8, không có dạng bí mật (khoá: giá trị,
    khoá riêng, chuỗi mã dài). Không an toàn thì không đưa chữ, kèm lý do."""
    import stat
    kho = kho or KHO
    try:
        goc = os.path.realpath(kho)
        co = {x.lower(): x for x in os.listdir(kho)}
    except OSError:
        return [(t, None, 'không đọc được gốc kho') for t in HT_THAM_CHIEU]
    ra = []
    for ten in HT_THAM_CHIEU:
        p = os.path.join(kho, ten)
        try:
            st = os.lstat(p)
        except OSError:
            ra.append((ten, None, 'không có tệp'))
            continue
        if co.get(ten.lower()) != ten:
            ly = 'tên khác hoa thường'
        elif not stat.S_ISREG(st.st_mode) or getattr(st, 'st_file_attributes', 0) & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0x400):
            ly = 'không phải tệp thường (lối tắt, liên kết hay điểm nối)'
        elif st.st_nlink != 1:
            ly = 'tệp có liên kết cứng thứ hai'
        elif os.path.normcase(os.path.dirname(os.path.realpath(p))) != os.path.normcase(goc):
            ly = 'không nằm ở gốc kho'
        elif st.st_size > HT_THAM_CHIEU_TOI_DA:
            ly = 'lớn quá %d KB' % (HT_THAM_CHIEU_TOI_DA // 1024)
        else:
            try:
                with open(p, 'rb') as f:
                    chu = f.read(HT_THAM_CHIEU_TOI_DA + 1).decode('utf-8')
            except (OSError, UnicodeDecodeError):
                chu, ly = None, 'không đọc được như chữ UTF-8'
            else:
                ly = 'có dạng bí mật' if _BI_MAT_ND.search(chu) else ''
                if not ly:
                    ra.append((ten, chu.lstrip('\ufeff').replace('\r\n', '\n'), ''))
                    continue
        ra.append((ten, None, ly))
    return ra


_TEN_LA = re.compile(r'[,()]')                                 # tên có dấu phẩy, dấu ngoặc làm vỡ luật quyền của Claude CLI


def rao_he_thong(kho=None):
    """Hàng rào cho Hỏi hệ thống: (thư mục làm việc, allowedTools, disallowedTools), hay None khi không dựng được hàng rào kín (gốc kho có mục tên
    lạ không viết thành luật cấm được): khi đó không gọi Claude. Danh sách cấm dựng lúc hỏi, nên thư mục mới tạo ở gốc kho cũng bị cấm ngay."""
    kho = kho or KHO
    luat = '//' + kho[0].lower() + kho[2:].replace('\\', '/').rstrip('/')
    try:
        goc = sorted(os.listdir(kho))
    except OSError:
        return None
    cam = []
    for x in goc:
        if x == HT_THU_MUC or x in HT_TEP_GOC:
            continue
        if _TEN_LA.search(x):
            return None
        cam += ['Read(%s/%s)' % (luat, x), 'Read(%s/%s/**)' % (luat, x)]
    cam += ['Read(%s/%s/%s)' % (luat, HT_THU_MUC, x) for x in HT_CAM]
    cam += ['Read(%s/**/%s)' % (luat, g) for g in SENS_GLOBS]          # như ASK_DENY: tệp tên giống bí mật
    cho = ['Read(%s/%s/**)' % (luat, HT_THU_MUC)] + ['Read(%s/%s)' % (luat, x) for x in HT_TEP_GOC]
    return os.path.join(kho, HT_THU_MUC), ','.join(cho), ','.join(cam)


def danh_muc_he_thong(kho=None):
    """Các tệp Hỏi hệ thống được đọc, máy chủ tự liệt kê vì Claude không có công cụ liệt kê: [(đường dẫn tính từ _DAU-NAO, lúc sửa, cỡ)], mới nhất
    trước trong từng thư mục của HT_DANH_MUC (gốc _DAU-NAO thì chỉ tệp .md). Chỉ tệp thường, không lối tắt; không bao giờ có tệp trong Cho-xoa,
    sổ mục lục, tệp tên giống bí mật."""
    goc = os.path.join(kho or KHO, HT_THU_MUC)
    ra = []
    for thu, toi_da in HT_DANH_MUC:
        d = os.path.join(goc, *[x for x in thu.split('/') if x])
        try:
            ten = os.listdir(d)
        except OSError:
            continue
        tep = []
        for x in ten:
            p = os.path.join(d, x)
            if (not os.path.isfile(p) or os.path.islink(p) or x.lower().startswith(('muc-luc', 'nhan-tin', 'nhan-tep', 'xin-tai-lieu')) or 'cho-xoa' in x.lower() or '.dang-ghi' in x.lower() or sensitive(x)
                    or (not thu and not x.lower().endswith('.md'))):
                continue
            try:
                st = os.stat(p)
            except OSError:
                continue
            tep.append((st.st_mtime, st.st_size, '\\'.join([y for y in thu.split('/') if y] + [x])))
        tep.sort(reverse=True)
        ra += [(rel, luc, co) for luc, co, rel in tep[:toi_da]]
    return ra


def sensitive(name):
    """Một tên (tệp hay thư mục) có giống tên chứa bí mật không: không phân biệt hoa thường, bỏ dấu tiếng Việt."""
    n = unicodedata.normalize('NFD', name.lower())
    n = ''.join(c for c in n if unicodedata.category(c) != 'Mn').replace('đ', 'd')
    return any(k in n for k in SENS) or n.endswith(SENS_DUOI)


def sensitive_path(parts):
    """Một đường dẫn trong kho (danh sách các phần) có phần nào tên giống bí mật không: cả tên thư mục, vì "Mật khẩu\\gmail.txt" cũng là bí mật.
    Thư mục hệ thống của Bàn Việc (SENS_HE_THONG) thì không tính: chúng có luật sao lưu riêng."""
    thap = [str(p).lower() for p in parts]
    if any((thap[i], thap[i + 1]) in SENS_HE_THONG for i in range(len(thap) - 1)):
        return False
    return any(sensitive(str(p)) for p in parts)


lock = threading.Lock()
asking = threading.Lock()
snap = {'kho': {'files': 0, 'bytes': 0, 'today': 0, 'free': 0}, 'staff_base': [], 'hourly': [0] * 24,
        'brain': {'cli': os.path.exists(CLAUDE), 'active': False, 'busy': False, 'last': None},
        'backup': {'installed': False, 'last': None, 'cloud': False, 'ext': None, 'running': False}, 'report': {'last': None, 'last_t': None, 'today': False},
        'update': {'ok': False, 'branch': None, 'head': None, 'behind': 0, 'dirty': False, 'merged': False, 'checked': 0, 'auto': True},
        'cookie': {'count': 0}, 'skills': [], 'models': [], 'ao': {'installed': os.path.exists(AO), 'ok': False, 'project': AO_PROJECT, 'projects': []}, 'started': time.time()}
last_cur = {}
last_task = [0.0]
events = collections.deque(maxlen=400)
_ev = 0


def logerr():
    """Ghi lỗi đang xử lý vào server.log. Cùng một lỗi của cùng một vòng chỉ ghi một lần mỗi giờ; file tự xoay vòng (thienkhu/vong.py)."""
    try:
        vong.ghi_loi(LOG)
    except Exception:
        pass


def phien_nen():
    """True khi máy chủ chạy trong phiên nền của Windows (session 0): tác vụ tự khởi động cùng Windows (cong-cu/tu-khoi-dong.py), kể cả khi
    chưa ai đăng nhập. Cửa sổ mở ra từ phiên đó không hiện lên màn hình nào."""
    if os.name != 'nt':
        return False
    try:
        s = ctypes.c_ulong()
        return bool(ctypes.windll.kernel32.ProcessIdToSessionId(os.getpid(), ctypes.byref(s))) and s.value == 0
    except (AttributeError, OSError):
        return False


def mo_tren_host(p, ten=None):
    """Mở thư mục hay tệp trên màn hình máy host. Máy chủ chạy nền thì không có màn hình để mở: báo đường dẫn để mở bằng File Explorer."""
    if phien_nen():
        return {'msg': 'Máy chủ đang chạy nền (tự khởi động cùng Windows) nên không mở cửa sổ được. Mở bằng File Explorer trên máy host: ' + p}
    os.startfile(p)
    return {'msg': 'Đã mở ' + (ten or p) + ' trên màn hình máy host.'}


_khoa_tep_su_kien = threading.Lock()   # riêng cho tệp sự kiện: fsync không giữ khoá chung (R9)


def emit(kind, text, **kw):
    global _ev
    with lock:
        _ev += 1
        e = {'id': _ev, 't': time.time(), 'kind': kind, 'text': text}
        e.update(kw)
        events.append(e)
        dong = json.dumps(e, ensure_ascii=False)
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        with _khoa_tep_su_kien:      # hai luồng cùng ghi thì thứ tự dòng trên đĩa có thể khác id; restore_events sắp lại theo id
            gat.noi_dong(os.path.join(LOG_DIR, time.strftime('su-kien-%Y-%m.jsonl', time.localtime(e['t']))), dong, ma_hoa='utf-8')
    except OSError:
        pass


def restore_events():
    """Doc lai cac su kien gan nhat sau khi may chu khoi dong lai, de nhat ky tren trang khong mat. Dòng ghi dở (mất điện giữa lúc nối, kể cả
    cắt giữa một chữ có dấu) thì bỏ, không làm máy chủ chết lúc khởi động."""
    global _ev
    try:
        files = sorted(f for f in os.listdir(LOG_DIR) if f.startswith('su-kien-') and f.endswith('.jsonl'))
        lines = []
        for fn in files[-2:]:
            lines += gat.doc_dong(os.path.join(LOG_DIR, fn), toi_da_byte=2 * 1024 * 1024)[-400:]   # chỉ phần đuôi: đủ cho 400 sự kiện
    except OSError:
        return
    ds = []
    for ln in lines[-300:]:
        try:
            e = json.loads(ln)
            if isinstance(e, dict) and 'id' in e and 'text' in e:
                ds.append((int(e['id']), e))
        except (ValueError, TypeError):
            continue
    for i, e in sorted(ds, key=lambda x: x[0]):
        events.append(e)
        _ev = max(_ev, i)


def nen_su_kien_cu(giu=2):
    """B274: nhật ký sự kiện theo tháng (su-kien-AAAA-TT.jsonl) cũ hơn `giu` tháng gần nhất thì nén thành .jsonl.gz; bản thô chỉ bỏ khi bản nén
    giải ra khớp từng byte và đã ghi an toàn. restore_events chỉ đọc hai tháng gần nhất nên không ai cần bản thô. Trả số tệp đã nén."""
    import gzip
    try:
        cu = sorted(f for f in os.listdir(LOG_DIR) if re.fullmatch(r'su-kien-\d{4}-\d{2}\.jsonl', f))[:-giu]
    except OSError:
        return 0
    n = 0
    for fn in cu:
        p = os.path.join(LOG_DIR, fn)
        try:
            with open(p, 'rb') as f:
                raw = f.read()
            z = gzip.compress(raw, 9)
            if gzip.decompress(z) != raw:
                continue
            gat.ghi_de(p + '.gz', z)
            with open(p + '.gz', 'rb') as f:
                if gzip.decompress(f.read()) != raw:         # đọc lại từ đĩa trước khi bỏ bản thô
                    continue
            os.remove(p)
            n += 1
        except (OSError, ValueError, EOFError):
            logerr()
    return n


def human(n):
    for unit in ('B', 'KB', 'MB', 'GB'):
        if n < 1024 or unit == 'GB':
            return ('%d %s' % (n, unit)) if unit == 'B' else ('%.1f %s' % (n, unit))
        n /= 1024.0


# ---------- Bao tin cho nguoi dieu hanh qua Telegram (thong-bao.json) ----------
def notify_cfg():
    try:
        with open(NOTIFY_CFG, encoding='utf-8-sig') as f:
            c = json.load(f)
        tok, chat = str(c.get('telegram_token', '')).strip(), str(c.get('telegram_chat_id', '')).strip()
        return (tok, chat) if ':' in tok and chat.lstrip('-').isdigit() else None
    except Exception:
        return None


def notify(text):
    """Gui tin qua Telegram neu nguoi dieu hanh da dien thong-bao.json. Khong bao gio ghi token ra nhat ky."""
    c = notify_cfg()
    if not c:
        return False
    try:
        data = urllib.parse.urlencode({'chat_id': c[1], 'text': (TEN_NGAN + ' · ' + text)[:3500]}).encode('utf-8')
        with urllib.request.urlopen('https://api.telegram.org/bot%s/sendMessage' % c[0], data=data, timeout=15) as r:
            return r.status == 200
    except Exception:
        return False
