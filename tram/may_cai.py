# -*- coding: utf-8 -*-
"""Chỗ cài của Bàn Việc trên máy cài bằng tệp cài, các việc đụng máy Windows của tệp cài, và Syncthing đi kèm làm kênh tin nhắn (B49).

B43 (luật của chủ, 03/12/2026): chỉ người dùng được đẩy file lên Drive; hệ thống không tự lấy file nào. B49 (chủ, 04/12/2026): Syncthing đi kèm
trở lại nhưng chỉ chở tin nhắn hệ thống. Trước khi bật, Bàn Việc ghi .stignore danh sách trắng ở gốc thư mục làm việc (STIGNORE: chỉ .json, .md
trong _hop-thu; mọi thứ khác bị bỏ qua), nên file người dùng để trong thư mục làm việc không bao giờ được gửi. Ghi không được thì không bật.
Máy chủ đặt đúng tệp đó ở thư mục bàn của mình (van-phong/thienkhu/mien.py STIGNORE_BAN, kiểm thử giữ hai bản khớp).
Gỡ hai lối tắt "Gửi lên máy chủ" do Bàn Việc bản cũ đặt vẫn giữ (go_loi_tat_cu).
"""
import os
import socket
import subprocess
import threading
import xml.etree.ElementTree as ET

import ghi_an_toan as gat

import lo_drive

GOC_CAI = os.path.join(os.environ.get('LOCALAPPDATA') or os.path.join(os.path.expanduser('~'), 'AppData', 'Local'), 'BanViec')
ST_DIR = os.path.join(GOC_CAI, 'syncthing')
ST_EXE = os.path.join(ST_DIR, 'syncthing.exe')
ST_HOME = os.path.join(ST_DIR, 'cau-hinh')
CAI_TAM = os.path.join(GOC_CAI, 'cai-tam')
TEN_LOI_TAT = 'Bàn Việc.lnk'
LOI_TAT_CU = (('{B4BFCC3A-DB2C-424C-B029-7FE99A87C641}', 'Gửi lên máy chủ.url'), ('{8983036C-27C0-404B-8F08-102D10DCFD74}', 'Gửi lên máy chủ.lnk'))
AN, TACH, NHOM = 0x08000000, 0x00000008, 0x00000200     # CREATE_NO_WINDOW, DETACHED_PROCESS, CREATE_NEW_PROCESS_GROUP
RELAY = 'dynamic+https://relays.syncthing.net/endpoint'
# chỉ gọi ra (relay), không nghe cổng, không UPnP, không báo về, không tự nâng cấp
DAT = (('localAnnounceEnabled', 'false'), ('natEnabled', 'false'), ('relaysEnabled', 'true'), ('globalAnnounceEnabled', 'true'),
       ('startBrowser', 'false'), ('autoUpgradeIntervalH', '0'), ('urAccepted', '-1'), ('crashReportingEnabled', 'false'))
CHO_GIAY = 60
# B49: danh sách trắng ở gốc thư mục làm việc; phải khớp mien.STIGNORE_BAN của máy chủ. Mẫu đầu tiên khớp thì thắng; kenh.json (thẻ máy) ở lại máy này.
STIGNORE = ('// Bàn Việc tự ghi (B49), đừng sửa: thư mục này chỉ đồng bộ tin nhắn hệ thống. File của bạn đi qua Google Drive.\n'
            '/_hop-thu/kenh.json\n'
            '!/_hop-thu/cap-nhat/Tram.exe\n'                  # gói cập nhật máy chủ đặt (phiếu phien-ban.json đã khớp **.json)
            '!/_hop-thu/video/*.mp4\n'                        # B138: video hướng dẫn máy chủ đặt (phiếu video.json)
            '!/_hop-thu/**.json\n'
            '!/_hop-thu/**.md\n'
            '*\n')
HOP_DUOC = ('.json', '.md')                              # _hop-thu chỉ chứa tin nhắn: JSON, và tệp Việc .md của GIAO-THUC
GOI_CAP_NHAT = os.path.join('cap-nhat', 'Tram.exe')      # ngoại lệ duy nhất: bản mới máy chủ đặt, không phải file người dùng bỏ nhầm
BO_FILE_VAO_DRIVE = 'Hộp thư hệ thống chỉ nhận tin nhắn, không nhận file. Bỏ file vào Drive.'



def la_goc_cai(goc):
    """Đúng khi goc là gốc cố định của máy cài bằng tệp cài."""
    return bool(goc) and os.path.normcase(os.path.normpath(goc)) == os.path.normcase(os.path.normpath(GOC_CAI))


def moi_truong_ban_viec():
    """BanViec.exe là bản đóng gói một tệp: bật nó với môi trường sạch, không thừa hưởng thư mục giải nén của tệp cài (R19)."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('_MEI', '_PYI'))}
    env['PYINSTALLER_RESET_ENVIRONMENT'] = '1'
    return env


def go_loi_tat_cu(thu_muc=None):
    """Gỡ lối tắt "Gửi lên máy chủ" do Bàn Việc bản cũ đặt. thu_muc(mã Known Folder) -> đường dẫn; mặc định hỏi Windows. Trả một chữ ngắn để ghi nhật ký."""
    ra = []
    if thu_muc is None:
        import ngoai
        thu_muc = ngoai._thu_muc_windows
    for ma, ten in LOI_TAT_CU:
        try:
            d = thu_muc(ma)
            p = os.path.join(d, ten) if d else ''
            if p and os.path.lexists(p):
                os.remove(p)
                ra.append('go-' + ten)
        except Exception:
            pass
    return ' '.join(ra) or 'khong-co'


def dat_stignore(thu_muc):
    """Đặt .stignore danh sách trắng ở gốc thư mục làm việc; ai sửa thì ghi lại. Trả 'dung' (đã đúng) hay 'da-ghi'. Hỏng thì ném OSError."""
    p = os.path.join(thu_muc, '.stignore')
    try:
        with open(p, encoding='utf-8-sig') as f:
            if f.read() == STIGNORE:
                return 'dung'
    except (OSError, UnicodeDecodeError):
        pass
    gat.ghi_de(p, STIGNORE, ma_hoa='utf-8')
    return 'da-ghi'


def hop_duoc(ten):
    """Tên tệp được nằm trong _hop-thu: tin nhắn (.json, .md) hay tệp tạm khi ghi chúng."""
    t = ten.lower()
    return t.endswith(HOP_DUOC) or t.endswith(('.json.tmp', '.tram'))


def tep_la_hop(thu_muc, toi_da=20):
    """Tệp không phải tin nhắn nằm trong _hop-thu (người dùng bỏ nhầm): Syncthing không gửi chúng (STIGNORE), Bàn Việc báo BO_FILE_VAO_DRIVE."""
    goc, ra = os.path.join(thu_muc, '_hop-thu'), []
    for root, _ds, fs in os.walk(goc):
        ra += [r for r in (os.path.relpath(os.path.join(root, f), goc) for f in fs if not hop_duoc(f)) if r != GOI_CAP_NHAT and not (os.path.dirname(r) == 'video' and r.lower().endswith('.mp4'))]      # B138: video máy chủ đặt
        if len(ra) >= toi_da:
            break
    return ra[:toi_da]


def moi_truong_st():
    """Môi trường cho syncthing.exe đi kèm: bỏ biến Syncthing của máy, tắt nâng cấp và thư mục mặc định."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STHOME', 'STCONF', 'STDATA', 'STGUI'))}
    env.update(STNOUPGRADE='1', STNODEFAULTFOLDER='1')
    return env


def cau_hinh_kem():
    return os.path.join(ST_HOME, 'config.xml')


def _cong(tep):
    try:
        cong = (ET.parse(tep).getroot().find('gui').findtext('address') or '').strip().rsplit(':', 1)[-1]
    except (ET.ParseError, OSError, AttributeError):
        return None
    return int(cong) if cong.isdigit() else None


def cau_hinh_dung(tep):
    """Cấu hình đi kèm đủ các điều không được thiếu: giao diện chỉ 127.0.0.1, chỉ gọi ra qua relay, LAN và NAT/UPnP tắt, không tự nâng cấp."""
    try:
        goc = ET.parse(tep).getroot()
        o, dc = goc.find('options'), (goc.find('gui').findtext('address') or '').strip()
        return (dc.startswith('127.0.0.1:') and dc[10:].isdigit() and [x.text for x in o.findall('listenAddress')] == [RELAY]
                and o.findtext('localAnnounceEnabled') == 'false' and o.findtext('natEnabled') == 'false' and o.findtext('autoUpgradeIntervalH') == '0')
    except (ET.ParseError, OSError, AttributeError):
        return False


def tao_cau_hinh(may):
    """Lần đầu: Syncthing tự sinh cấu hình (khoá, danh tính của máy này), rồi đặt các mục trên. Đã có cấu hình đúng thì không sửa.
    Hỏng thì xoá config.xml vừa sinh rồi ném lỗi: không để cấu hình mặc định (nghe mọi mạng) nằm lại. Cấu hình có sẵn thì chỉ sửa tại chỗ."""
    tep = cau_hinh_kem()
    co_san = os.path.isfile(tep)
    if co_san and cau_hinh_dung(tep):
        return True
    os.makedirs(ST_HOME, exist_ok=True)
    tam = None
    try:
        if not co_san and may.chay_cho([ST_EXE, 'generate', '--home=' + ST_HOME], moi_truong_st(), 120) != 0:
            raise OSError('sinh cấu hình hỏng')
        cay = ET.parse(tep)
        goc = cay.getroot()
        o = goc.find('options')
        if o is None:
            o = ET.SubElement(goc, 'options')
        for x in o.findall('listenAddress'):
            o.remove(x)
        ET.SubElement(o, 'listenAddress').text = RELAY
        for ten, gia_tri in DAT:
            x = o.find(ten)
            (x if x is not None else ET.SubElement(o, ten)).text = gia_tri
        gui = goc.find('gui')
        if gui is None:
            gui = ET.SubElement(goc, 'gui')
        dc = gui.find('address')
        if dc is None:
            dc = ET.SubElement(gui, 'address')
        cong = (dc.text or '').strip().rsplit(':', 1)[-1]
        dc.text = '127.0.0.1:' + (cong if cong.isdigit() else '8384')
        tam = gat.ten_tam(tep)
        cay.write(tam, encoding='utf-8', xml_declaration=True)
        gat.thay_tam(tam, tep)                  # tệp của Syncthing, có phần không dựng lại được: chỉ ghi an toàn, không .bak
        if not cau_hinh_dung(tep):
            raise OSError('cấu hình sinh ra chưa đủ')
    except Exception:
        for p in ((tam,) if tam else ()) + (() if co_san else (tep,)):
            try:
                os.remove(p)
            except OSError:
                pass
        raise
    return True


_LK_ST = threading.Lock()      # B155: lúc mở và kênh LAN có thể cùng bật/dừng Syncthing: một việc một lúc, không sinh hai cấu hình hay hai serve


def _mot_luc(ham):
    def boc(*a, **k):
        with _LK_ST:
            return ham(*a, **k)
    return boc


@_mot_luc
def bat_dong_bo(thu_muc, may=None):
    """Đặt .stignore danh sách trắng rồi mới bật Syncthing đi kèm. Trả một chữ ngắn để ghi nhật ký.
    Không đặt được .stignore thì không bật (không để Syncthing nào chở cả thư mục làm việc). Đã có Syncthing chạy (đi kèm hay người dùng
    tự cài) thì không bật thêm: .stignore vừa đặt đã giữ thư mục làm việc."""
    may = may or May()
    if may.la_may_chu():
        return 'may-chu'
    try:
        dat = dat_stignore(thu_muc)
    except OSError as e:
        return 'loi-stignore-' + type(e).__name__
    if not os.path.isfile(ST_EXE):
        return 'chua-cai ' + dat
    if may.syncthing_dang_chay():
        return 'dang-chay ' + dat
    tep = cau_hinh_kem()
    try:
        tao_cau_hinh(may)
    except Exception:
        return 'loi-cau-hinh'
    may.chay_ngam([ST_EXE, 'serve', '--home=' + ST_HOME, '--no-browser', '--no-console', '--no-upgrade'], ST_DIR, moi_truong_st(), AN | NHOM, im=True)
    cong, het = _cong(tep), may.dong_ho() + CHO_GIAY
    while may.dong_ho() < het:
        if cong and may.cong_tra_loi(cong):
            return 'da-bat ' + dat
        may.ngu(1)
    return 'chua-tra-loi ' + dat


@_mot_luc
def dung_dong_bo(may=None):
    """B155: kênh LAN thông thì dừng Syncthing đi kèm (chỉ bản ở ST_EXE; Syncthing người dùng tự cài để yên). Trả một chữ ngắn để ghi nhật ký.
    Dừng bằng lệnh cli của chính Syncthing: nó tự đọc cấu hình của mình, Bàn Việc không đọc khoá giao diện."""
    may = may or May()
    if may.la_may_chu():
        return 'may-chu'
    kem = os.path.normcase(os.path.normpath(ST_EXE))
    if not any(os.path.normcase(os.path.normpath(d)) == kem for _p, d in may.syncthing_dang_chay()):
        return 'khong-kem'
    try:
        ma = may.chay_cho([ST_EXE, 'cli', '--home=' + ST_HOME, 'operations', 'shutdown'], moi_truong_st(), 30)
    except Exception:
        return 'loi-dung'
    return 'da-dung' if ma == 0 else 'loi-dung'


def chon_duong(thu_muc, lan, may=None):
    """B155: một đường chở hộp thư. lan: kênh LAN vừa thông thì dừng Syncthing đi kèm, không thì bật lại (bat_dong_bo, như lúc mở)."""
    return dung_dong_bo(may) if lan else bat_dong_bo(thu_muc, may)


class May(lo_drive.MayWindows):
    """Các việc đụng máy Windows thật của tệp cài và của Bàn Việc (data-model mục 4). Bài thay bằng máy giả."""

    def la_may_chu(self):
        return os.path.isdir(r'C:\Kho\_DAU-NAO')

    def syncthing_dang_chay(self):
        """Những Syncthing đang chạy trên máy này: [(số tiến trình, đường dẫn syncthing.exe)]."""
        if os.name != 'nt':
            return []
        try:
            out = subprocess.run([lo_drive.duong_he_thong('powershell'), '-NoProfile', '-Command',
                                  "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-CimInstance Win32_Process -Filter \"Name='syncthing.exe'\" | "
                                  "ForEach-Object { $_.ProcessId.ToString() + '|' + $_.ExecutablePath }"],
                                 stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=30, creationflags=AN).stdout.decode('utf-8', 'replace')
        except Exception:
            return []
        return [(int(a), b.strip()) for a, _, b in (ln.strip().partition('|') for ln in out.splitlines()) if a.isdigit()][:6]

    def chay_cho(self, argv, env, het_gio):
        return subprocess.run(argv, env=env, timeout=het_gio, creationflags=AN,
                              stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode

    def cong_tra_loi(self, cong, het_gio=2):
        try:
            socket.create_connection(('127.0.0.1', int(cong)), timeout=het_gio).close()
            return True
        except OSError:
            return False

    def ban_viec_da_cai(self):
        import khoi_dong
        return khoi_dong.ban_da_cai()

    def chay_ngam(self, argv, cwd, env, co, im=False):
        """im: ba luồng vào ra là DEVNULL. Không im (BanViec.exe): không truyền luồng nào, đúng như tiep_quan (khoi_dong.py:724),
        để bản không cửa sổ lệnh thấy mình không có luồng ra và tự ghi nhật ký vào tram.log (contracts mục 5)."""
        luong = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) if im else {}
        subprocess.Popen(argv, cwd=cwd, env=env, creationflags=co, close_fds=True, **luong)

    def bao(self, chu):
        import khoi_dong
        khoi_dong.bao(chu)

    # ---- khoá một tiến trình và cửa sổ chờ (B28): tệp cài và Bàn Việc dùng chung, bài thay bằng máy giả
    def lay_khoa(self, tep=None):
        import mot_tien_trinh
        return mot_tien_trinh.lay(tep)

    def tha_khoa(self, k):
        import mot_tien_trinh
        mot_tien_trinh.tha(k)

    def ban_viec_tra_loi(self):
        """(cổng, bản) của Bàn Việc đang trực trên máy này (trả lời /api/ping ở 8766-8768), hay None. Bản cũ không ghi bản thì là 0."""
        import json
        import urllib.request
        for cong in (8766, 8767, 8768):
            try:
                j = json.loads(urllib.request.urlopen('http://127.0.0.1:%d/api/ping' % cong, timeout=1.5).read().decode('utf-8'))
            except Exception:
                continue
            if isinstance(j, dict) and j.get('tram'):
                b = j.get('phien_ban')
                return cong, b if isinstance(b, int) and not isinstance(b, bool) else 0
        return None

    def dua_len_ben_kia(self, tep=None):
        import giao_dien
        import mot_tien_trinh
        h = mot_tien_trinh.cua_so_cua(mot_tien_trinh.ai_giu(tep))
        return bool(h) and (giao_dien.dua_len(h) or True)

    def mo_cua_so(self, cong):
        import giao_dien
        giao_dien.mo_cua_so(cong)

    def cua_so_cho(self, chu):
        import mot_tien_trinh
        return mot_tien_trinh.cua_so_cho(chu)

    def dong_ho(self):
        import time
        return time.monotonic()

    def ngu(self, giay):
        import time
        time.sleep(giay)
