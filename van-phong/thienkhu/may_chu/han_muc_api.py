# -*- coding: utf-8 -*-
"""B265a-2: số của thẻ "Hạn mức API". Máy chủ không tính tiền: chỉ đọc han-muc-api.json do công cụ chấm và trợ lý Zalo ghi
(C:\\Orca\\zalo-ca-nhan), lọc qua mien.han_muc_api_sach rồi trả. Tệp thiếu hay hỏng thì {'mau': False, 'co': False}.
Luật chủ 01/01/2027 (chỉ chủ xem chi phí): không có cổng web nào trả số này. Chỉ may_chu/tro_ly_zalo.py gọi, để ghi vào tệp của bàn được xem chi phí."""
import json

from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, conf, mien)

HM_TEP = str(conf('han_muc_api_tep', 'DAUNAO_HAN_MUC_API', r'C:\Orca\zalo-ca-nhan\han-muc-api.json'))
HM_TOI_DA = 64 * 1024


def hm_api():      # không đặt tên api: tên công khai của hai phần máy chủ không được trùng (suc_khoe đã có api)
    try:
        with open(HM_TEP, 'rb') as f:
            b = f.read(HM_TOI_DA + 1)
        if len(b) > HM_TOI_DA:
            return mien.han_muc_api_sach(None)
        return mien.han_muc_api_sach(json.loads(b.decode('utf-8-sig')))
    except (OSError, ValueError):
        return mien.han_muc_api_sach(None)
