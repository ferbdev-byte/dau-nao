# -*- coding: utf-8 -*-
"""Đội hình: toàn bộ vai và việc định kỳ gói trong một file Markdown để lưu, chép sang máy khác hay sửa bằng tay.
File chỉ có chữ. Nhập không bao giờ ghi đè vai hay lịch đã có."""
import json
import os
import re

from . import ky_nang

TOI_DA_VAI = 30
TOI_DA_CHU = 20000
_KHOI = re.compile(r'^## Vai: ([a-z0-9][a-z0-9\-]{0,39})[ \t]*\n+~~~+vai[ \t]*\n(.*?)\n~~~+[ \t]*$', re.M | re.S)
_LICH = re.compile(r'^## Việc định kỳ[ \t]*\n+~~~+json[ \t]*\n(.*?)\n~~~+[ \t]*$', re.M | re.S)

MAU = {
    'thu-ky': ('Gom việc trong ngày, nhắc hạn, soạn báo cáo ngắn cho chủ',
               'Bạn giữ vai thư ký. Mỗi việc: đọc kỹ yêu cầu, gom thông tin từ giấy tờ trong thư mục được giao, viết kết quả ngắn gọn, có số liệu và tên file nguồn. Không tự gửi gì ra ngoài công ty.'),
    'bao-gia': ('Soạn báo giá thu mua và bán phế liệu theo mẫu công ty',
                'Bạn giữ vai soạn báo giá. Dùng mẫu báo giá của công ty nếu có trong thư mục Chung. Ghi rõ loại hàng, khối lượng, đơn giá, điều kiện giao nhận, hạn hiệu lực. Giá nào chưa có trong giấy tờ thì để trống và ghi chú cần chủ điền, không tự đoán giá.'),
    'hop-dong': ('Soạn và rà soát hợp đồng mua bán, vận chuyển',
                 'Bạn giữ vai soạn hợp đồng. Soạn theo mẫu công ty; khi rà soát, liệt kê điều khoản thiếu, sai tên, sai số, hạn thanh toán và trách nhiệm mỗi bên. Không ký, không gửi hợp đồng cho ai; chỉ để bản nháp cho người phụ trách.'),
    'cong-no': ('Đối chiếu công nợ, phiếu cân và hoá đơn',
                'Bạn giữ vai đối chiếu công nợ. So phiếu cân, hoá đơn và sổ công nợ; lập bảng chênh lệch có tên file nguồn cho từng dòng. Chỉ đọc và tổng hợp, không sửa sổ sách gốc, không liên hệ khách.'),
}


def van_ban_vai(mo_ta, noi_dung, kn=''):
    return '---\nmo-ta: %s\nky-nang: %s\n---\n\n%s\n' % (mo_ta, kn, noi_dung)


def xuat(goc_vai, lich_ds, ten_cong_ty):
    """Gói mọi vai (nguyên văn VAI.md) và việc định kỳ thành một văn bản Markdown."""
    ra = ['# Đội hình ' + ten_cong_ty, '', 'File này chứa vai của các tác nhân và việc định kỳ. Không chứa mật khẩu hay khoá nào.', '']
    n = 0
    for v in ky_nang.doc_vai(goc_vai):
        try:
            with open(os.path.join(goc_vai, v['name'], 'VAI.md'), encoding='utf-8-sig', errors='replace') as f:
                chu = f.read(TOI_DA_CHU).replace('\r\n', '\n').strip('\n')
        except OSError:
            continue
        if '\n~~~' in '\n' + chu:
            continue                                  # nội dung có dấu rào thì không gói được nguyên văn
        ra += ['## Vai: ' + v['name'], '', '~~~vai', chu, '~~~', '']
        n += 1
    giu = ('ten', 'viec', 'kieu', 'nhip', 'gio', 'thu', 'ngay', 'nguoi', 'vai')
    lich = [{k: l.get(k) for k in giu} for l in lich_ds]
    ra += ['## Việc định kỳ', '', '~~~json', json.dumps(lich, ensure_ascii=False, indent=1), '~~~', '']
    return '\n'.join(ra), n, len(lich)


def doc(chu):
    """Tách file đội hình thành ([(tên vai, nội dung VAI.md)], [lịch thô])."""
    chu = chu.replace('\r\n', '\n')
    vai = [(m.group(1), m.group(2).strip('\n') + '\n') for m in _KHOI.finditer(chu)][:TOI_DA_VAI]
    lich = []
    m = _LICH.search(chu)
    if m:
        try:
            lich = [x for x in json.loads(m.group(1)) if isinstance(x, dict)][:30]
        except ValueError:
            lich = []
    return vai, lich


def dat_vai(goc_vai, ds):
    """Tạo các vai chưa có. Trả về (tên đã tạo, tên bỏ qua vì đã có hoặc không hợp lệ)."""
    moi, bo = [], []
    for ten, chu in ds:
        d = os.path.join(goc_vai, ten)
        if not ky_nang.TEN_HOP_LE.match(ten) or len(chu) > TOI_DA_CHU or '\x00' in chu or os.path.lexists(d):
            bo.append(ten)
            continue
        os.makedirs(d)
        with open(os.path.join(d, 'VAI.md'), 'x', encoding='utf-8', newline='\n') as f:
            f.write(chu)
        moi.append(ten)
    return moi, bo
