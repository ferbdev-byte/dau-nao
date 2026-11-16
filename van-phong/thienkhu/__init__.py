# -*- coding: utf-8 -*-
"""Gói lõi của trung tâm (tên gói thienkhu là mã cũ, giữ nguyên).

    mien.py     Miền: khái niệm và quy tắc thuần tuý (việc, giao thức hộp thư, những điều cần để ý).
                Không đụng tới đĩa, mạng hay đồng hồ, nên kiểm thử được mà không cần dựng gì.
    hop_thu.py  Bộ chuyển: đọc hộp thư _hop-thu trên đĩa và trả về dữ liệu của miền.

    may_chu/    Phần lắp ráp của máy chủ: vòng lặp, lệnh từ trang, /api, mỗi việc một file. server.py chỉ nạp các phần rồi chạy.

Chức năng mới viết vào gói này: quy tắc vào mien.py, đụng đĩa hay mạng thì một bộ chuyển riêng, phần lắp ráp gọi tới.
Xem docs/KIEN-TRUC.md, mục "Cấu trúc mã".
"""
