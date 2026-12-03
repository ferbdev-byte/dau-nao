# -*- coding: utf-8 -*-
"""B49: Syncthing của máy chủ chỉ nhận tin nhắn từ bàn. Mỗi phút, máy chủ đặt .stignore danh sách trắng (mien.STIGNORE_BAN) ở gốc
thư mục mỗi bàn trong Nhan-vien; ai sửa thì ghi lại. Nhờ vậy cả Bàn Việc bản cũ (chưa tự đặt .stignore) có gửi file thì máy chủ cũng không nhận.

Đây là tệp duy nhất máy chủ ghi ở gốc thư mục bàn (chủ duyệt, brief B49). Không xoá, không dời tệp nào; tệp đã có mà nay bị bỏ qua vẫn để nguyên.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)

NHIP_STIGNORE = 60


def dat_tat_ca(kho=None):
    """Đặt .stignore cho mọi thư mục bàn (thư mục con của Nhan-vien, không ẩn). Trả danh sách bàn vừa ghi lại."""
    nv = os.path.join(kho or KHO, 'Nhan-vien')
    try:
        ds = sorted(os.listdir(nv))
    except OSError:
        return []
    ghi = []
    for ban in ds:
        d = os.path.join(nv, ban)
        if ban.startswith(('.', '_')) or os.path.islink(d) or not os.path.isdir(d):
            continue
        p = os.path.join(d, '.stignore')
        try:
            with open(p, encoding='utf-8-sig') as f:
                if f.read() == mien.STIGNORE_BAN:
                    continue
        except (OSError, UnicodeDecodeError):
            pass
        try:
            gat.ghi_de(p, mien.STIGNORE_BAN, ma_hoa='utf-8')
            ghi.append(ban)
        except OSError:
            logerr()
    return ghi


def stignore_loop():
    while True:
        try:
            for ban in dat_tat_ca():
                emit('sys', 'Đặt lại bộ lọc đồng bộ cho bàn %s: chỉ tin nhắn, không có file' % ban)
        except Exception:
            logerr()
        time.sleep(NHIP_STIGNORE)
