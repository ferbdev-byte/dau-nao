# -*- coding: utf-8 -*-
"""Các phần của máy chủ, mỗi phần một việc. van-phong/server.py chỉ nạp các phần theo thứ tự PHAN rồi chạy các vòng lặp và trang.

Mã trong một phần dùng thẳng mọi tên của nen (from thienkhu.may_chu.nen import *: cấu hình, khoá, snap, emit, logerr...);
tên của phần khác thì gọi qua tên phần: mc.ke_hoach.kh_tick(), mc.tai_lieu.TL. Không phần nào gán lại tên của nen lúc chạy,
chỉ sửa tại chỗ (snap.update, events.append), vì mỗi phần giữ bản chép của các tên đó.
Giữ đúng thứ tự nạp: có phần dùng tên của phần đứng trước ngay lúc nạp (phong cần doi_may và so_sach, bao_cao cần ao).
"""
PHAN = ('nen', 'suc_khoe', 'han_muc_api', 'su_kien_tram', 'phuc_hoi', 'quet', 'cap_nhat', 'phat_hanh', 'sao_luu', 'tai_ban_viec', 'tro_ly', 'ke_hoach', 'tai_lieu', 'lay_lai', 'chia_se', 'an_giang', 'claude_cap', 'ban', 'duyet', 'sep_day', 'quan_ly', 'lich', 'doi_may', 'so_sach', 'ky_nang_tt', 'giao_nguoi', 'giao_hop', 'ky_nang_hop', 'nhan_tin', 'xin_tai_lieu', 'zalo_bot', 'host_tom_tat', 'giu_render','video_dau', 'nhat_ky_nhan', 'tro_ly_zalo', 'kenh_ban', 'stignore', 'noi_xa', 'canh_syncthing', 'vercel_dung', 'phong', 'chinh_sach_google', 'ao',
        'bao_cao', 'giam_sat', 'dang_nhap', 'web')
