# -*- coding: utf-8 -*-
"""Máy chủ chịu được Host sập: dấu chạy Nhat-ky\\may-chu.dau (dang-chay / tat-sach), vòng nhịp, bọc từng bước nạp lúc khởi động.

Nạp mô-đun này không đụng đĩa: bản máy chủ thứ hai không giữ được cổng thì thoát trước khi gọi bat_dau(), nên không đọc, không ghi gì.
Hợp đồng: specs 023, contracts/dau-chay.md.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import ghi_an_toan as gat  # noqa: E402

DAU = os.path.join(LOG_DIR, 'may-chu.dau')
NHIP_GIAY = 60
_KHOA_DAU = threading.Lock()          # vòng nhịp và ghi_tat_sach() dùng chung: dấu cuối cùng luôn là tat-sach khi đã tắt sạch
DA_TAT_SACH = threading.Event()       # đặt bởi ghi_tat_sach(): từ đó vòng nhịp không ghi nữa
KQ = {'nap_loi': []}                  # kết quả lần khởi động này (bước nạp nào ném lỗi)
_LUC = {'bat': None}


def _ghi_dau(trang, luc_bat, nhip):
    gat.ghi_json(DAU, {'v': 1, 'trang': trang, 'pid': os.getpid(), 'luc_bat': luc_bat, 'nhip': nhip}, ma_hoa='utf-8')


def _luc_bat():
    try:
        with open(DAU, 'rb') as f:
            return json.loads(f.read()).get('luc_bat')
    except (OSError, ValueError, AttributeError):
        return None


def bat_dau(t0, kho=None):
    """Gọi ngay sau khi giữ được cổng, trước mọi bước nạp: đặt chỗ tệp tạm trong <kho>\\_DAU-NAO\\.dang-ghi, rồi ghi dấu dang-chay.
    t0: time.monotonic() đo ở đầu server.py. Lỗi ghi dấu không làm máy chủ dừng."""
    kho = kho or KHO
    _LUC['bat'] = t0
    gat.dat_cho_tam(kho, os.path.join(kho, '_DAU-NAO', '.dang-ghi'))
    bay_gio = time.time()
    try:
        os.makedirs(os.path.dirname(DAU), exist_ok=True)
        with _KHOA_DAU:
            _ghi_dau('dang-chay', bay_gio, bay_gio)
    except OSError:
        logerr()


def nhip_mot():
    """Một nhịp: cập nhật trường nhip của dấu chạy, trừ khi đã tắt sạch."""
    with _KHOA_DAU:
        if DA_TAT_SACH.is_set():
            return
        _ghi_dau('dang-chay', _luc_bat(), time.time())


def nhip_loop():
    while not DA_TAT_SACH.is_set():
        time.sleep(NHIP_GIAY)
        try:
            nhip_mot()
        except OSError:
            logerr()


def ghi_tat_sach():
    """Gọi ngay trước khi máy chủ tự thoát (cap_nhat: os._exit sau 2 giây). Sập, taskkill hay Stop-Process thì dấu giữ nguyên dang-chay."""
    with _KHOA_DAU:
        DA_TAT_SACH.set()
        try:
            _ghi_dau('tat-sach', _luc_bat(), time.time())
        except OSError:
            logerr()


def nap_buoc(ten, ham):
    """Chạy một bước nạp lúc khởi động; bước đó ném lỗi thì ghi server.log, nhớ tên vào nap_loi, và máy chủ vẫn lên (FR-038)."""
    try:
        ham()
    except Exception:
        logerr()
        KQ['nap_loi'].append(ten)
