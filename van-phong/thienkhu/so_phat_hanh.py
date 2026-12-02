# -*- coding: utf-8 -*-
"""Bộ chuyển sổ phát hành (B26): sổ lượt thử, sổ riêng bản đang phát hành, chỗ giữ bản đang thử. Mọi đường đi theo kho được truyền
(<kho>\\_DAU-NAO\\Nhat-ky, <kho>\\_DAU-NAO\\app\\build\\ban-thu): bài kiểm và --kho của phat-hanh.py không đụng kho thật. Ghi và đọc qua
ghi_an_toan; quy tắc thuần nằm trong mien.

Chỉ tiến trình máy chủ ghi sổ lượt thử (sua_luot, doi_chieu_dang_mo). Tiến trình con phat-hanh.py --mo-ban-thu chỉ gọi doc_luot: đọc bản
chính, không lấy .bak, không ghi gì. Sổ riêng do phat() (tiến trình con) ghi sau khi ghi phiếu Chung, và do bước nhận lần đầu."""
import hashlib
import json
import os
import threading
import time

from . import ghi_an_toan as gat, hop_thu, mien

_KHOA = threading.RLock()        # mọi lần đọc-sửa-ghi sổ lượt thử trong tiến trình máy chủ
_MO = {'tai_cho': False}         # mo_ban_thu của chính tiến trình này đang chạy: doi_chieu_dang_mo bỏ qua
SO_TOI_DA = 64 * 1024


def duong_luot(kho):
    return os.path.join(kho, '_DAU-NAO', 'Nhat-ky', 'luot-thu.json')


def duong_so(kho):
    return os.path.join(kho, '_DAU-NAO', 'Nhat-ky', 'ban-dang-phat.json')


def cho_giu(kho):
    """Chỗ giữ bản đang thử: ngoài git (app/build), ngoài vùng sao lưu chép, ngoài mọi thư mục đồng bộ."""
    return os.path.join(kho, '_DAU-NAO', 'app', 'build', 'ban-thu')


def _chung(kho):
    return os.path.join(kho, 'Chung', 'Claude', 'tram')


def bam_tep(p):
    """SHA-256 hex thường của một tệp, đọc từng khúc 1 MB; None khi không mở hay không đọc được."""
    try:
        h = hashlib.sha256()
        with open(p, 'rb') as f:
            for k in iter(lambda: f.read(1 << 20), b''):
                h.update(k)
        return h.hexdigest()
    except OSError:
        return None


# ---------- sổ lượt thử ----------
def doc_luot(kho):
    """(lượt, nguồn) chỉ đọc bản chính: nguồn chinh, mac_dinh (chưa có: {}), hong (lượt None). Không bao giờ ghi, kể cả lấy .bak."""
    try:
        with open(duong_luot(kho), 'rb') as f:
            b = f.read(SO_TOI_DA + 1)
    except FileNotFoundError:
        return {}, 'mac_dinh'
    except OSError:
        return None, 'hong'
    try:
        d = json.loads(b) if len(b) <= SO_TOI_DA else None
    except (ValueError, RecursionError):
        d = None
    return (d, 'chinh') if mien.luot_thu_hop_le(d) else (None, 'hong')


def doc_luot_may_chu(kho):
    """(lượt, nguồn) cho máy chủ, dưới khoá: qua ghi_an_toan.doc_json (bản chính hỏng thì lấy .bak), kiểm đủ trường."""
    with _KHOA:
        try:
            return gat.doc_json(duong_luot(kho), mac_dinh={}, kiem=mien.luot_thu_hop_le)
        except OSError:
            return None, 'hong'


def sua_luot(kho, fn):
    """Đọc-sửa-ghi sổ lượt thử dưới khoá: fn(lượt hiện tại) trả lượt mới, hay None khi không đổi gì. Sổ hỏng (không lấy được .bak) thì
    không gọi fn, không ghi: trả (None, 'hong'). Trả (lượt sau cùng, nguồn đã đọc)."""
    with _KHOA:
        d, nguon = doc_luot_may_chu(kho)
        if nguon == 'hong':
            return None, 'hong'
        moi = fn(dict(d))
        if moi is None or moi == d:
            return d, nguon
        os.makedirs(os.path.dirname(duong_luot(kho)), exist_ok=True)
        gat.ghi_json(duong_luot(kho), moi, bak=True, ma_hoa='utf-8', ensure_ascii=False)
        return moi, nguon


# ---------- sổ riêng bản đang phát hành ----------
def doc_so(kho):
    """(sổ riêng, nguồn); sổ sai dạng thì doc_json coi như hỏng và lấy .bak."""
    try:
        return gat.doc_json(duong_so(kho), mac_dinh=None, kiem=mien.so_rieng_hop_le)
    except OSError:
        return None, 'hong'


def doc_so_chi_doc(kho):
    """(sổ riêng, nguồn) chỉ đọc bản chính, cho công cụ chạy tay (thu_cap_nhat): không lấy .bak, không chép bản hỏng, không ghi gì."""
    try:
        with open(duong_so(kho), 'rb') as f:
            b = f.read(SO_TOI_DA + 1)
    except FileNotFoundError:
        return None, 'mac_dinh'
    except OSError:
        return None, 'hong'
    try:
        d = json.loads(b) if len(b) <= SO_TOI_DA else None
    except (ValueError, RecursionError):
        d = None
    return (d, 'chinh') if mien.so_rieng_hop_le(d) else (None, 'hong')


def _so(ph, nguon):
    return {'v': 1, 'phien_ban': ph['phien_ban'], 'sha256': ph['sha256'], 'size': ph['size'], 'luc': time.time(), 'nguon': nguon}


def ghi_so(kho, ph, nguon):
    """Ghi sổ riêng sau khi một bản đã đặt vào Chung (phat(), hay bước đối chiếu ghi bù). ph: phien_ban, sha256, size."""
    os.makedirs(os.path.dirname(duong_so(kho)), exist_ok=True)
    gat.ghi_json(duong_so(kho), _so(ph, nguon), bak=True, ma_hoa='utf-8', ensure_ascii=False)


def kiem_chung(kho, bam=True, tep=None, chi_doc=False):
    """(kết quả, sổ) với kết quả ∈ khop, lech, nhan-lan-dau, so-hong, khong-co-ban (mien.so_rieng_xet). bam: băm tep (mặc định Tram.exe
    của Chung) để so; bam=False chỉ so phiếu với sổ (ban_viec_bu). tep: bản chép đã lấy ra khỏi Chung (thu_cap_nhat), băm đúng tệp sẽ chạy.
    chi_doc: đọc sổ bằng doc_so_chi_doc (công cụ chạy tay không ghi gì vào Nhat-ky)."""
    phieu = hop_thu.ban_phat_hanh(_chung(kho))
    so, nguon = doc_so_chi_doc(kho) if chi_doc else doc_so(kho)
    h = bam_tep(tep or os.path.join(_chung(kho), 'Tram.exe')) if bam and phieu else None
    kq = 'lech' if bam and phieu and h is None else mien.so_rieng_xet(so, nguon, phieu, h)   # phải băm mà không băm được: đóng, không khớp
    return kq, (so if nguon in ('chinh', 'bak') else None)


def nhan_lan_dau(kho):
    """Chỉ tiến trình máy chủ: sổ riêng vắng mà Tram.exe của Chung khớp phiếu thì tạo sổ (không đè, nguồn nhan-lan-dau). Băm chỉ khi sổ
    vắng. Trả kết quả của kiem_chung."""
    kq, _ = kiem_chung(kho, bam=False)
    if kq != 'lech' or os.path.lexists(duong_so(kho)):
        return kq
    kq, _ = kiem_chung(kho, bam=True)
    if kq == 'nhan-lan-dau':
        ph = hop_thu.ban_phat_hanh(_chung(kho))
        try:
            os.makedirs(os.path.dirname(duong_so(kho)), exist_ok=True)
            gat.tao_moi(duong_so(kho), json.dumps(_so(ph, 'nhan-lan-dau'), ensure_ascii=False), ma_hoa='utf-8')
        except FileExistsError:
            return kiem_chung(kho, bam=False)[0]
    return kq


# ---------- chỗ giữ bản đang thử ----------
def giu(kho, exe, ph):
    """Chép exe vào chỗ giữ kèm phiếu cùng dạng phiếu Chung, rồi so mã băm bản đã giữ. Trả mã băm; lệch thì ValueError, hỏng đĩa thì OSError."""
    d = cho_giu(kho)
    os.makedirs(d, exist_ok=True)
    try:
        os.remove(os.path.join(d, 'phien-ban.json'))       # gỡ phiếu trước: phiếu không bao giờ đi cùng một tệp chép dở
    except FileNotFoundError:
        pass
    gat.chep(exe, os.path.join(d, 'Tram.exe'))
    h = bam_tep(os.path.join(d, 'Tram.exe'))
    if h != ph['sha256']:
        raise ValueError('bản ở chỗ giữ lệch mã băm với bản vừa dựng')
    gat.ghi_json(os.path.join(d, 'phien-ban.json'), ph, ma_hoa='utf-8', ensure_ascii=False)
    return h


def doc_giu(kho):
    """Phiếu chỗ giữ (cùng cách đọc phiếu Chung, có so cỡ Tram.exe), hay None."""
    return hop_thu.ban_phat_hanh(cho_giu(kho))


# ---------- đối chiếu lượt đang mở dở ----------
def doi_chieu_dang_mo(kho, now=None):
    """Chỉ máy chủ gọi rõ (phòng phát hành thử, lần hỏi thăm đầu sau khởi động): sổ lượt thử còn dang-mo mà không có lượt mở nào đang chạy
    tại chỗ (tiến trình con đã chết giữa chừng). Phiếu Chung = N và Tram.exe Chung khớp mã băm lượt: ghi bù sổ riêng (nguồn mo) nếu thiếu,
    rồi da-mo; còn lại dung-bam. Trả trạng thái mới, hay None khi không làm gì."""
    if _MO['tai_cho']:
        return None
    now = time.time() if now is None else now
    ra = {}

    def sua(d):
        if not d or d.get('tt') != 'dang-mo' or _MO['tai_cho']:
            return None
        ph = hop_thu.ban_phat_hanh(_chung(kho))
        if ph and ph['phien_ban'] == d['ban'] and ph['sha256'] == d['sha256'] and bam_tep(os.path.join(_chung(kho), 'Tram.exe')) == d['sha256']:
            so, _ = doc_so(kho)
            if not (so and so['phien_ban'] == d['ban'] and so['sha256'] == d['sha256']):
                ghi_so(kho, ph, 'mo')
            ra['tt'] = 'da-mo'
            return dict(d, tt='da-mo', xong_luc=float(now))
        ra['tt'] = 'dung-bam'
        return dict(d, tt='dung-bam', ly_do='mo-hong')
    sua_luot(kho, sua)
    return ra.get('tt')
