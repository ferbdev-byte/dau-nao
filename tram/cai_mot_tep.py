# -*- coding: utf-8 -*-
"""Lối vào của tệp cài Cai-Ban-Viec.exe: bấm đúp là cài Bàn Việc (và Syncthing đi kèm nếu máy chưa có Syncthing), rồi mở Bàn Việc.

Hàng gói nằm trong tệp cài dưới thư mục goi/ (contracts/hang-so.md mục 3). Thứ tự (data-model mục 2): kiểm máy chủ (mã 2) → kiểm hàng gói và
ghim.json (mã 3) → dọn chỗ cài tạm → phần còn lại. Mọi tệp chép qua tệp tạm cạnh đích, băm lại rồi mới thay; đích đã đúng mã thì để nguyên.
Chỉ ghi dưới %LOCALAPPDATA%\\BanViec và một lối tắt trên Desktop. Không đụng tram.json hay thư mục làm việc của Bàn Việc đã cài.
"""
import hashlib
import json
import os
import re
import shutil
import sys

import ghi_an_toan as gat
import mot_tien_trinh
import syncthing_kem as sk

BAN_GHIM = '2.1.7'        # contracts/hang-so.md mục 3 (A2): ghim.json phải ghi đúng bản Syncthing này
HANG = ('BanViec.exe', 'syncthing.exe', 'may-chu.txt', 'LICENSE-syncthing.txt', 'NGUON-syncthing.txt', 'ghim.json')
_HEX = re.compile(r'[0-9a-f]{64}')

LOI_MAY_CHU = 'Đây là máy chủ, không phải máy làm việc.\n\nGửi tệp cài này sang máy làm việc của nhân viên rồi bấm đúp nó ở đó.'
LOI_GOI = 'Tệp cài này bị hỏng hay không trọn, nên chưa cài gì. Xin người điều hành gửi lại tệp cài.'
LOI_GHI = 'Chưa chép được Bàn Việc vào máy (ổ đầy hay không có quyền ghi). Giải phóng chỗ trống rồi bấm đúp tệp cài lại.'
LOI_KHOA = 'Bàn Việc đang chạy nên chưa thay được. Đóng Bàn Việc (bấm Thoát Bàn Việc) rồi bấm đúp tệp cài lại.'
LOI_DONG_BO = 'Chưa cài xong phần đồng bộ của máy này. Bấm đúp tệp cài lại; vẫn vậy thì báo người điều hành.'
LOI_MO = 'Đã chép Bàn Việc vào máy nhưng chưa mở được. Bấm đúp lối tắt Bàn Việc trên Desktop, hay bấm đúp tệp cài lại.'
CHO_CAI = 'Đang cài Bàn Việc, chừng một phút.\nKhông cần bấm lại.'


def _bam(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


def doc_ghim(goi):
    """ghim.json đúng dạng (contracts mục 3) và khớp hai tệp trong hàng, hoặc None."""
    if not all(os.path.isfile(os.path.join(goi, t)) for t in HANG):
        return None
    try:
        with open(os.path.join(goi, 'ghim.json'), encoding='utf-8') as f:
            g = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(g, dict) or not {'v', 'syncthing_ban', 'syncthing_sha256', 'ban_viec_sha256', 'phien_ban'} <= set(g):
        return None
    so = lambda x: isinstance(x, int) and not isinstance(x, bool)    # noqa: E731
    if not (so(g['v']) and g['v'] == 1 and g['syncthing_ban'] == BAN_GHIM and so(g['phien_ban']) and g['phien_ban'] > 0):
        return None
    if not all(isinstance(g[k], str) and _HEX.fullmatch(g[k]) for k in ('syncthing_sha256', 'ban_viec_sha256')):
        return None
    try:
        if _bam(os.path.join(goi, 'syncthing.exe')) != g['syncthing_sha256'] or _bam(os.path.join(goi, 'BanViec.exe')) != g['ban_viec_sha256']:
            return None
    except OSError:
        return None
    return g


def _da_len_hon(exe, so):
    """Bàn Việc đã cài ở exe đã tự ghi dấu "đã lên" (da-len.json cạnh nó) với số lớn hơn so và mã băm khớp tệp (FR-017). Không đọc so-ban.json."""
    try:
        with open(os.path.join(os.path.dirname(exe), 'da-len.json'), encoding='utf-8') as f:
            j = json.load(f)
        ban = j.get('ban') if isinstance(j, dict) else None
        return isinstance(ban, int) and not isinstance(ban, bool) and ban > so and j.get('bam') == _bam(exe)
    except (OSError, ValueError):
        return False


class _DangChay(PermissionError):
    """Windows từ chối thay một tệp có sẵn mà thuộc tính vẫn cho ghi: tệp đang chạy (Bàn Việc chưa thoát)."""


def _chep(nguon, dich, bam=None):
    """Chép nguon vào dich qua một tệp tạm cạnh đích, so mã băm trước khi thay. Đích đã đúng mã thì bỏ qua (ví dụ syncthing.exe đang chạy bị khoá)."""
    bam = bam or _bam(nguon)
    if os.path.isfile(dich) and _bam(dich) == bam:
        return
    os.makedirs(os.path.dirname(dich), exist_ok=True)
    moi = gat.ten_tam(dich)
    try:
        shutil.copyfile(nguon, moi)
        if _bam(moi) != bam:
            raise OSError('tệp chép ra lệch mã')
        try:
            gat.thay_tam(moi, dich)
        except PermissionError as e:
            # đo trên Windows: thay exe đang chạy và thay tệp chỉ đọc cùng ra winerror 5, nên phân biệt bằng thuộc tính của đích
            if os.path.isfile(dich) and os.access(dich, os.W_OK):
                raise _DangChay(*e.args) from e
            raise
    except OSError:
        try:
            os.remove(moi)
        except OSError:
            pass
        raise


def cai(may, goi):
    """Cài từ hàng gói goi trên máy may. Trả mã thoát của contracts mục 6.
    B28: sau hai bước chỉ đọc, hiện cửa sổ chờ, giữ khoá riêng của tệp cài rồi khoá một tiến trình (chung với Bàn Việc) tới ngay trước khi mở Bàn Việc."""
    if may.la_may_chu():
        may.bao(LOI_MAY_CHU)
        return 2
    g = doc_ghim(goi)
    if not g:
        may.bao(LOI_GOI)
        return 3
    cho = may.cua_so_cho(CHO_CAI)
    kc = may.lay_khoa(mot_tien_trinh.tep_khoa_cai())        # khoá riêng của tệp cài, trước khoá chung và trước đường thay bản không khoá chung
    if not kc:
        cho.dong()                                         # tệp cài khác đang chạy: chỉ đưa cửa sổ của nó lên, không ghi gì
        may.dua_len_ben_kia(mot_tien_trinh.tep_khoa_cai())
        return 0
    try:
        return _cai_giu_khoa_cai(may, goi, g, cho, kc)
    finally:
        may.tha_khoa(kc)


def _cai_giu_khoa_cai(may, goi, g, cho, kc):
    """Phần của cai() chạy trong lúc giữ khoá riêng của tệp cài."""
    k = may.lay_khoa()
    if not k:
        kq, gt = mot_tien_trinh.cho(may)
        if kq == 'khoa':
            k = gt
        elif not (kq == 'ban' and gt[1] < g['phien_ban']):
            cho.dong()                                         # bấm lặp: chỉ đưa cửa sổ đang có lên, không hộp lỗi
            if kq == 'ban':
                may.mo_cua_so(gt[0])
            return 0
        # Bàn Việc bản cũ hơn đang chạy (giữ khoá chung): thay bản không khoá chung như trước B28; khoá riêng của tệp cài chặn tệp cài thứ hai
    try:
        ma, exe = _cai_giu_khoa(may, goi, g, cho)
    finally:
        cho.dong()
        if k:
            may.tha_khoa(k)                                    # nhả trước khi mở: Bàn Việc vừa mở lấy được khoá ngay
    if ma:
        return ma
    may.tha_khoa(kc)                                       # khoá riêng cũng nhả trước khi mở (tha lần hai ở cai() không làm gì)
    try:
        may.chay_ngam([exe], os.path.dirname(exe), sk.moi_truong_ban_viec(), sk.AN | sk.TACH)
    except OSError:
        may.bao(LOI_MO)
        return 4
    return 0


def _cai_giu_khoa(may, goi, g, cho):
    """Phần ghi của cai(), chạy trong lúc giữ khoá. Trả (mã, exe cần mở). Mọi hộp báo đóng cửa sổ chờ trước."""
    def bao(chu):
        cho.dong()
        may.bao(chu)
    # lần trước tiep_quan hỏng, bản ở cai-tam đã tự cài và đang được dùng (B28 FR-009): đó là chỗ cài, thay bản ở đó và mở nó;
    # không đụng tram.json (giữ thư mục làm việc), không dọn exe của nó
    dang_dung_tam = os.path.exists(os.path.join(sk.CAI_TAM, 'tram.json'))
    try:
        for t in ('BanViec.exe.moi',) if dang_dung_tam else ('BanViec.exe', 'BanViec.exe.moi'):
            if os.path.lexists(os.path.join(sk.CAI_TAM, t)):
                os.remove(os.path.join(sk.CAI_TAM, t))
        # tệp tạm sót của lần cài trước bị tắt ngang; bản ở cai-tam đang dùng thì có thể đang ghi tram.json: chỉ xoá tạm chắc chắn mồ côi
        gat.don_tam([sk.CAI_TAM], cu_hon=60 if dang_dung_tam else 0)
        da_cai = [] if dang_dung_tam else may.ban_viec_da_cai()
        if da_cai and _da_len_hon(da_cai[0][0], g['phien_ban']):   # bản đã cài tự lên số lớn hơn tệp cài: không đè, chỉ mở nó
            exe = da_cai[0][0]
        elif dang_dung_tam and _da_len_hon(os.path.join(sk.CAI_TAM, 'BanViec.exe'), g['phien_ban']):   # FR-017 ở chỗ cài cai-tam
            exe = os.path.join(sk.CAI_TAM, 'BanViec.exe')
        elif dang_dung_tam or da_cai:                              # máy đã có Bàn Việc: bản mới tự thay bản cũ ở chỗ cũ (tiep_quan)
            exe = os.path.join(sk.CAI_TAM, 'BanViec.exe')
            _chep(os.path.join(goi, 'BanViec.exe'), exe, g['ban_viec_sha256'])
        else:
            exe = os.path.join(sk.GOC_CAI, 'BanViec.exe')
            if not _da_len_hon(exe, g['phien_ban']):
                _chep(os.path.join(goi, 'BanViec.exe'), exe, g['ban_viec_sha256'])
            _chep(os.path.join(goi, 'may-chu.txt'), os.path.join(sk.GOC_CAI, 'may-chu.txt'))
        # máy mới, hay máy cài bằng tệp cài mà người dùng đã tự xoá phần đồng bộ đi kèm (spec Edge Cases): cài từ chính tệp cài
        if not dang_dung_tam and (not da_cai or (sk.la_goc_cai(os.path.dirname(da_cai[0][0])) and not os.path.isfile(sk.ST_EXE))) and not sk.co_syncthing_khac(may):
            _chep(os.path.join(goi, 'syncthing.exe'), sk.ST_EXE, g['syncthing_sha256'])
            for t in ('LICENSE-syncthing.txt', 'NGUON-syncthing.txt'):
                _chep(os.path.join(goi, t), os.path.join(sk.ST_DIR, t))
            try:
                sk.tao_cau_hinh(may)                               # hỏng thì đã xoá cấu hình dở (hay giữ tệp có sẵn); lần chạy sau làm tiếp
            except Exception:
                bao(LOI_DONG_BO)
                return 4, None
        if not (da_cai or dang_dung_tam):
            try:                                                   # thiếu lối tắt thì Bàn Việc vẫn chạy và vẫn tự chạy khi bật máy
                desk = may.desktop()
                loi_tat = os.path.join(desk, sk.TEN_LOI_TAT) if desk else ''
                if loi_tat and not os.path.lexists(loi_tat):
                    may.viet_loi_tat(loi_tat, exe)
            except Exception:
                pass
    except _DangChay:                                              # đích đang chạy, bị khoá
        bao(LOI_KHOA)
        return 4, None
    except OSError:
        bao(LOI_GHI)
        return 4, None
    return 0, exe


def main():
    goc = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return cai(sk.May(), os.path.join(goc, 'goi'))


if __name__ == '__main__':
    sys.exit(main())
