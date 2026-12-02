# -*- coding: utf-8 -*-
"""Syncthing đi kèm Bàn Việc trên máy cài bằng tệp cài: chỗ cài, cấu hình lần đầu, và bật ẩn khi cần (specs 020, contracts/hang-so.md mục 4-5).

Chỉ đường đồng bộ của máy làm việc. Giao diện chỉ ở 127.0.0.1, không nghe cổng nào ra mạng, không tự nâng cấp. Không cần quyền quản trị,
không dịch vụ, không đổi tường lửa. Không bao giờ bật trên máy chủ, hay khi máy đã có một Syncthing khác (đang chạy, hay có cấu hình ở chỗ khác).
"""
import os
import socket
import subprocess
import xml.etree.ElementTree as ET

import ghi_an_toan as gat

import lo_drive

GOC_CAI = os.path.join(os.environ.get('LOCALAPPDATA') or os.path.join(os.path.expanduser('~'), 'AppData', 'Local'), 'BanViec')
ST_DIR = os.path.join(GOC_CAI, 'syncthing')
ST_EXE = os.path.join(ST_DIR, 'syncthing.exe')
ST_HOME = os.path.join(ST_DIR, 'cau-hinh')
CAI_TAM = os.path.join(GOC_CAI, 'cai-tam')
TEN_LOI_TAT = 'Bàn Việc.lnk'

AN, TACH, NHOM = 0x08000000, 0x00000008, 0x00000200     # CREATE_NO_WINDOW, DETACHED_PROCESS, CREATE_NEW_PROCESS_GROUP
RELAY = 'dynamic+https://relays.syncthing.net/endpoint'
# research.md R4: chỉ gọi ra (relay), không nghe cổng, không UPnP, không báo về, không tự nâng cấp
DAT = (('localAnnounceEnabled', 'false'), ('natEnabled', 'false'), ('relaysEnabled', 'true'), ('globalAnnounceEnabled', 'true'),
       ('startBrowser', 'false'), ('autoUpgradeIntervalH', '0'), ('urAccepted', '-1'), ('crashReportingEnabled', 'false'))
CHO_GIAY = 60


def la_goc_cai(goc):
    """Đúng khi goc là gốc cố định của máy cài bằng tệp cài."""
    return bool(goc) and os.path.normcase(os.path.normpath(goc)) == os.path.normcase(os.path.normpath(GOC_CAI))


def cau_hinh_kem():
    return os.path.join(ST_HOME, 'config.xml')


def moi_truong_st():
    """Môi trường cho syncthing.exe đi kèm: bỏ biến Syncthing của máy, tắt nâng cấp và thư mục mặc định."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STHOME', 'STCONF', 'STDATA', 'STGUI'))}
    env.update(STNOUPGRADE='1', STNODEFAULTFOLDER='1')
    return env


def moi_truong_ban_viec():
    """BanViec.exe là bản đóng gói một tệp: bật nó với môi trường sạch, không thừa hưởng thư mục giải nén của tệp cài (R19)."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('_MEI', '_PYI'))}
    env['PYINSTALLER_RESET_ENVIRONMENT'] = '1'
    return env


def cau_hinh_khac():
    """Cấu hình Syncthing có thật trên máy này ngoài cấu hình đi kèm."""
    import khoi_dong
    rieng = os.path.normcase(cau_hinh_kem())
    return [p for p in khoi_dong.st_tep() if os.path.normcase(p) != rieng and os.path.isfile(p)]


def co_syncthing_khac(may):
    """Máy đã có Syncthing khác: cấu hình ở chỗ khác, hay một syncthing.exe đang chạy ngoài ST_DIR."""
    if cau_hinh_khac():
        return True
    rieng = os.path.normcase(os.path.normpath(ST_DIR)) + os.sep
    return any(not os.path.normcase(os.path.normpath(exe or '')).startswith(rieng) for _pid, exe in may.syncthing_dang_chay())


def _cong(tep):
    try:
        cong = (ET.parse(tep).getroot().find('gui').findtext('address') or '').strip().rsplit(':', 1)[-1]
    except (ET.ParseError, OSError, AttributeError):
        return None
    return int(cong) if cong.isdigit() else None


def cau_hinh_dung(tep):
    """Cấu hình đi kèm đủ các điều không được thiếu của R4: giao diện chỉ 127.0.0.1, chỉ gọi ra qua relay, LAN và NAT/UPnP tắt, không tự nâng cấp."""
    try:
        goc = ET.parse(tep).getroot()
        o, dc = goc.find('options'), (goc.find('gui').findtext('address') or '').strip()
        return (dc.startswith('127.0.0.1:') and dc[10:].isdigit() and [x.text for x in o.findall('listenAddress')] == [RELAY]
                and o.findtext('localAnnounceEnabled') == 'false' and o.findtext('natEnabled') == 'false' and o.findtext('autoUpgradeIntervalH') == '0')
    except (ET.ParseError, OSError, AttributeError):
        return False


def tao_cau_hinh(may):
    """Lần đầu: Syncthing tự sinh cấu hình (khoá, danh tính của máy này), rồi đặt các mục của R4. Đã có cấu hình đủ R4 thì không sửa.
    Đặt R4 hỏng thì xoá config.xml vừa sinh rồi ném lỗi: không để cấu hình mặc định (nghe mọi mạng) nằm lại; lần sau sinh lại.
    Có sẵn cấu hình thiếu R4 (lần trước xoá cũng hỏng) thì chỉ đặt lại các mục R4 trên chính tệp đó, không sinh lại; hỏng thì ném lỗi, giữ tệp."""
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
            raise OSError('cấu hình sinh ra chưa đủ R4')
    except Exception:
        for p in ((tam,) if tam else ()) + (() if co_san else (tep,)):
            try:
                os.remove(p)
            except OSError:
                pass
        raise
    return True


def bat_neu_can(may=None):
    """Bật Syncthing đi kèm khi đủ năm điều của data-model mục 3. Trả về một chữ ngắn nói đã làm gì (để ghi nhật ký)."""
    may = may or May()
    if not os.path.isfile(ST_EXE):
        return 'chua-cai'
    if may.la_may_chu():
        return 'may-chu'
    if cau_hinh_khac():                                # B28 FR-007: cấu hình cũ mà không Syncthing nào chạy thì nói rõ, không im lặng bỏ qua
        return 'co-ban-khac' if may.syncthing_dang_chay() else 'co-ban-khac-khong-chay'
    if may.syncthing_dang_chay():
        return 'dang-chay'
    tep = cau_hinh_kem()
    if os.path.isfile(tep):
        cong = _cong(tep)
        if cong and may.cong_tra_loi(cong):           # A1: bản đi kèm đang chạy mà danh sách tiến trình không thấy
            return 'dang-chay'
    else:
        try:
            tao_cau_hinh(may)
        except Exception:
            return 'loi-cau-hinh'
    if not cau_hinh_dung(tep):                         # thiếu một điều R4 thì không bật, không tự sửa
        return 'cau-hinh-sai'
    may.chay_ngam([ST_EXE, 'serve', '--home=' + ST_HOME, '--no-browser', '--no-console', '--no-upgrade'], ST_DIR, moi_truong_st(), AN | NHOM, im=True)
    het = may.dong_ho() + CHO_GIAY                     # chờ theo đồng hồ, tính cả thời gian các lần ping (data-model mục 3 điều 5)
    while True:
        con = het - may.dong_ho()
        if con <= 0:
            return 'chua-tra-loi'
        if may.ping(con):
            return 'da-bat'
        may.ngu(min(1, max(0, het - may.dong_ho())))


class May(lo_drive.MayWindows):
    """Các việc đụng máy Windows thật của tệp cài và của Bàn Việc khi bật Syncthing đi kèm (data-model mục 4). Bài thay bằng máy giả."""

    def la_may_chu(self):
        return os.path.isdir(r'C:\Kho\_DAU-NAO')

    def syncthing_dang_chay(self):
        import khoi_dong
        return khoi_dong._st_dang_chay()

    def ban_viec_da_cai(self):
        import khoi_dong
        return khoi_dong.ban_da_cai()

    def chay_ngam(self, argv, cwd, env, co, im=False):
        """im (Syncthing): ba luồng vào ra là DEVNULL. Không im (BanViec.exe): không truyền luồng nào, đúng như tiep_quan (khoi_dong.py:724),
        để bản không cửa sổ lệnh thấy mình không có luồng ra và tự ghi nhật ký vào tram.log (contracts mục 5)."""
        luong = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) if im else {}
        subprocess.Popen(argv, cwd=cwd, env=env, creationflags=co, close_fds=True, **luong)

    def chay_cho(self, argv, env, het_gio):
        return subprocess.run(argv, env=env, timeout=het_gio, creationflags=AN,
                              stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode

    def bao(self, chu):
        import khoi_dong
        khoi_dong.bao(chu)

    def cong_tra_loi(self, cong, het_gio=2):
        try:
            socket.create_connection(('127.0.0.1', int(cong)), timeout=het_gio).close()
            return True
        except OSError:
            return False

    def ping(self, het_gio=8):
        """Syncthing đi kèm trả lời /rest/system/ping. Cổng giao diện chưa mở (chưa lên) thì thôi trong het_gio giây, không chờ hết hạn nối."""
        import khoi_dong
        cong = _cong(cau_hinh_kem())
        if not cong or not self.cong_tra_loi(cong, min(2, het_gio)):
            return False
        try:
            # shortcut: cổng đã mở mà /rest chậm thì st_may_nay còn chờ tới 8 giây quá het_gio; đổi khi st_may_nay nhận hạn chờ
            khoi_dong.st_may_nay('/rest/system/ping')
            return True
        except Exception:
            return False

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
