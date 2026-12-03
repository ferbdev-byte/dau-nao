# -*- coding: utf-8 -*-
"""Chỗ cài của Bàn Việc trên máy cài bằng tệp cài, các việc đụng máy Windows của tệp cài, và việc gỡ đường đồng bộ cũ (B43).

B43 (luật của chủ, 03/12/2026): chỉ người dùng được đẩy file lên Drive; hệ thống không tự lấy file nào. Bàn Việc không còn cài, bật, cấu hình
hay ghép cặp Syncthing. Bản trước có cài Syncthing đi kèm ở ST_DIR; mỗi lần mở, Bàn Việc dừng đúng tiến trình chạy từ ST_EXE (không đụng
Syncthing người dùng tự cài ở chỗ khác), và gỡ hai lối tắt "Gửi lên máy chủ" do chính Bàn Việc đặt. Không xoá thư mục dữ liệu nào, không
đụng file của người dùng. Bàn Việc bản cũ tự bật Syncthing lúc mở, không có tác vụ khởi động riêng, nên dừng tiến trình là đủ.
"""
import os
import subprocess

import lo_drive

GOC_CAI = os.path.join(os.environ.get('LOCALAPPDATA') or os.path.join(os.path.expanduser('~'), 'AppData', 'Local'), 'BanViec')
ST_EXE = os.path.join(GOC_CAI, 'syncthing', 'syncthing.exe')     # chỉ để nhận ra bản cũ do Bàn Việc cài mà dừng nó
CAI_TAM = os.path.join(GOC_CAI, 'cai-tam')
TEN_LOI_TAT = 'Bàn Việc.lnk'
LOI_TAT_CU = (('{B4BFCC3A-DB2C-424C-B029-7FE99A87C641}', 'Gửi lên máy chủ.url'), ('{8983036C-27C0-404B-8F08-102D10DCFD74}', 'Gửi lên máy chủ.lnk'))
AN, TACH, NHOM = 0x08000000, 0x00000008, 0x00000200     # CREATE_NO_WINDOW, DETACHED_PROCESS, CREATE_NEW_PROCESS_GROUP
# dừng đúng tiến trình chạy từ BV_ST; đường dẫn đi qua biến môi trường, không ghép vào lệnh
LENH_DUNG = ("$n=0; Get-CimInstance Win32_Process -Filter \"Name='syncthing.exe'\" | Where-Object { $_.ExecutablePath -and "
             "$_.ExecutablePath.ToLower() -eq $env:BV_ST.ToLower() } | ForEach-Object { Invoke-CimMethod -InputObject $_ -MethodName Terminate | Out-Null; $n++ }; $n")


def la_goc_cai(goc):
    """Đúng khi goc là gốc cố định của máy cài bằng tệp cài."""
    return bool(goc) and os.path.normcase(os.path.normpath(goc)) == os.path.normcase(os.path.normpath(GOC_CAI))


def moi_truong_ban_viec():
    """BanViec.exe là bản đóng gói một tệp: bật nó với môi trường sạch, không thừa hưởng thư mục giải nén của tệp cài (R19)."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('_MEI', '_PYI'))}
    env['PYINSTALLER_RESET_ENVIRONMENT'] = '1'
    return env


def go_dong_bo_cu(chay=subprocess.run, thu_muc=None):
    """Dừng Syncthing do Bàn Việc bản cũ cài (chỉ tiến trình chạy từ ST_EXE) và gỡ lối tắt "Gửi lên máy chủ" của Bàn Việc.
    Trả một chữ ngắn để ghi nhật ký. thu_muc(mã Known Folder) -> đường dẫn; mặc định hỏi Windows. Không có gì để gỡ thì không gọi PowerShell."""
    ra = []
    if os.path.isfile(ST_EXE):
        try:
            r = chay([lo_drive.duong_he_thong('powershell'), '-NoProfile', '-NonInteractive', '-Command', LENH_DUNG],
                     env=dict(os.environ, BV_ST=ST_EXE), capture_output=True, text=True, timeout=30, creationflags=AN)
            ra.append('dung-%s' % ((r.stdout or '').strip() or '0'))
        except Exception as e:
            ra.append('dung-loi-' + type(e).__name__)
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


class May(lo_drive.MayWindows):
    """Các việc đụng máy Windows thật của tệp cài và của Bàn Việc (data-model mục 4). Bài thay bằng máy giả."""

    def la_may_chu(self):
        return os.path.isdir(r'C:\Kho\_DAU-NAO')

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
