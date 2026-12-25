# -*- coding: utf-8 -*-
"""Video Reel cho page Facebook (B101, chủ 14/12/2026): mọi bài page là video dọc 9:16, chủ đề đổi liên tục.
B243 (chủ 25/12/2026): mọi video theo kiểu giấy cắt dán của video mẫu chủ duyệt, 30 tới 40 giây, có giọng đọc nữ và phụ đề lớn.

- Quy tắc thuần (không đụng đĩa, mạng): chọn chủ đề và kiểu kể theo luật chống nhàm (2 kiến thức : 1 vui, không lặp chủ đề trong 10 bài gần nhất,
  không lặp kiểu kể hai bài liền, kiểu kém hai lần liền thì tạm bỏ 2 tuần; B115: màu, bối cảnh, nhân vật phụ, kiểu đùa, nhạc đổi theo từng video,
  cùng tổ hợp không lặp trong 14 ngày), lời dặn Claude viết kịch bản theo các cảnh xếp sẵn, đọc kịch bản Claude trả, xếp lịch cảnh theo giọng đọc.
- Bộ chuyển dựng (đụng đĩa, chạy giọng đọc, node, Chrome ẩn, ffmpeg): hàm dung() ở cuối tệp, trang cảnh ở van-phong/reels/giay.
Kho chủ đề, kiểu kể theo tệp luật chủ đưa (reels-chu-de.md, 14/12/2026). Không có dữ kiện công ty ở đây: tên, số liên hệ, logo truyền vào lúc dựng."""
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import time
import wave
from array import array

TUAN = 7 * 86400
GAN = 10                    # không lặp chủ đề trong chừng ấy bài gần nhất
TAM_BO = 14 * 86400         # kiểu kể kém hai lần liền: tạm bỏ chừng ấy
GAN_NGAY = 14 * 86400       # B115: cùng tổ hợp (chủ đề, kiểu kể, bối cảnh, màu, nhân vật phụ, kiểu đùa, nhạc) không lặp trong chừng ấy
GIAY_MIN, GIAY_MAX = 30, 40  # B243: độ dài video (giây)

# kho chủ đề: (mã, loại, đề tài, vật gợi ý, bối cảnh hợp)
# B214 (chủ 22/12/2026): page chỉ còn hai nhóm, tiêu hủy tài liệu, hồ sơ và chất thải y tế; không còn chủ đề phế liệu, đồ cũ.
# Chất thải: chỉ nói thu gom và kiến thức chung, không nói công ty xử lý hay tiêu hủy chất thải.
CHU_DE = (
    ('tieu-huy-ho-so', 'kien-thuc', 'hồ sơ, giấy tờ hết hạn: không vứt chung rác, không tự đốt; tiêu hủy đúng cách để giữ kín thông tin', ('giay', 'thung'), ('kho-xuong', 'phong-khach')),
    ('chat-thai-nguy-hai', 'kien-thuc', 'chất thải nguy hại là gì; phòng khám, nha khoa cần hợp đồng thu gom (nói chung, không dọa)', ('thung-y-te', 'chai-thuoc'), ('phong-kham', 'mat-tien-pk')),
    ('tai-lieu-mat', 'kien-thuc', 'giấy tờ có thông tin khách hàng: không bán giấy vụn, không bỏ thùng rác; hủy sao cho không ai đọc lại được', ('giay', 'thung'), ('kho-xuong', 'phong-khach')),
    ('kim-tiem', 'kien-thuc', 'kim tiêm, chai lọ y tế phải được thu gom đúng quy định (nói chung, không dọa)', ('kim-tiem', 'chai-thuoc', 'thung-y-te'), ('phong-kham', 'mat-tien-pk')),
    ('danh-muc-ho-so', 'kien-thuc', 'trước khi đem hủy hồ sơ cũ: gom riêng từng loại, lập danh mục, có người chứng kiến (nói chung, không nêu số năm hay điều luật)', ('giay', 'thung'), ('kho-xuong', 'phong-khach')),
    ('phan-loai-y-te', 'kien-thuc', 'phòng khám, nha khoa phân loại chất thải y tế: thùng riêng, hộp vật sắc nhọn, thu gom định kỳ (nói chung, không dọa)', ('thung-y-te', 'kim-tiem', 'chai-thuoc'), ('phong-kham', 'mat-tien-pk')),
    ('dot-giay-to', 'kien-thuc', 'tự đốt giấy tờ cũ: khói, tro bay và chữ còn đọc được; nên gom lại hủy kín', ('giay', 'thung'), ('san-nha', 'phong-khach')),
    ('luu-giu-y-te', 'kien-thuc', 'lưu giữ chất thải y tế tại phòng khám: thùng có nắp, để chỗ riêng, chờ ngày thu gom (nói chung, không dọa)', ('thung-y-te', 'chai-thuoc'), ('phong-kham', 'mat-tien-pk')),
    ('ban-giao-y-te', 'kien-thuc', 'mỗi lần thu gom chất thải y tế có giấy bàn giao: phòng khám giữ lại để đối chiếu (nói chung, không dọa)', ('thung-y-te', 'giay'), ('phong-kham', 'mat-tien-pk')),
    ('giay-to-than', 'vui', 'xấp giấy tờ cũ biết nói, sợ bị người lạ đọc lén, xin được đem đi hủy kín', ('giay', 'thung'), ('kho-xuong', 'phong-khach')),
    ('nui-ho-so', 'vui', 'núi hồ sơ cũ trong văn phòng cứ cao dần, ai cũng "để mai dọn"', ('giay', 'thung'), ('kho-xuong', 'phong-khach')),
    ('thung-y-te-nhac', 'vui', 'thùng rác y tế biết nói, nhắc mọi người bỏ đúng thùng, đúng ngăn', ('thung-y-te', 'kim-tiem', 'chai-thuoc'), ('phong-kham', 'mat-tien-pk')),
    ('tet-don-ho-so', 'vui', 'dọn văn phòng đón Tết: thùng hồ sơ cũ đi đâu', ('giay', 'thung'), ('kho-xuong', 'phong-khach')),
)
DA_LAM = set()
# B102 (chủ 14/12/2026): mỗi tuần một video kiến thức về chất thải y tế để kéo khách phòng khám, nha khoa; xoay trong các đề tài này
Y_TE = ('chat-thai-nguy-hai', 'kim-tiem', 'phan-loai-y-te', 'luu-giu-y-te', 'ban-giao-y-te')
# kiểu kể: (tên,). B243: các cảnh của từng kiểu kể nằm ở KHUNG_CANH
KIEU = {
    'hai-lap-3': ('Hài lặp 3 lần, lần sau to hơn',),
    'truoc-sau': ('Trước / sau',),
    'meo-3-buoc': ('Mẹo nhanh 3 bước',),
    'do-vui': ('Đố vui, đáp án ở cuối',),
    'hieu-lam': ('Hiểu lầm và sự thật',),
    'mot-ngay': ('Một ngày của Scrapoo',),
    'theo-mua': ('Theo mùa',),
}
DAI = {'tieu_de': 80, 'chu_bai': 300}
MUA = {1: 'tet', 2: 'tet', 8: 'tuu-truong', 9: 'mua-bao', 10: 'mua-bao', 11: 'mua-bao', 12: 'don-nha'}
TEN_MUA = {'tet': 'Tết', 'tuu-truong': 'tựu trường', 'mua-bao': 'mùa mưa bão', 'don-nha': 'dọn nhà cuối năm'}
# bảng màu: nền trên, nền dưới, màu nhấn, màu đậm, thẻ. B115: màu mực in giấy của kiểu Lemo Mid-century Cartoon. B243: bộ giấy cắt
# dùng màu thương hiệu, không dùng bảng này; giữ để lượt chọn và nhật ký không đổi.
BANG_MAU = {'kem-xanh': ('#F4EAD5', '#CBD08E', '#3E8C4A', '#2C6B39', '#FBF6EA'), 'troi-xanh': ('#E3ECF3', '#B5C8DE', '#5B789E', '#3B4766', '#FBF6EA'),
            'cam-chieu': ('#F6E2D0', '#F0917A', '#E4613F', '#B8452B', '#FBF6EA'), 'bac-ha': ('#E4F1EC', '#8ACFC6', '#3FA7A0', '#1B5753', '#FBF6EA'),
            'tim-nhat': ('#EDE4F0', '#C9B6D6', '#8E79A3', '#6E4A6B', '#FBF6EA'), 'vang-nang': ('#F7EBC8', '#F3D37F', '#E8B43A', '#7B4B2E', '#FBF6EA')}
PHONG_CACH = 'giay-cat'      # B243: kiểu vẽ của reels/giay, ghi vào kịch bản để biết video dựng bằng bộ nào (trước là 'lemo-mid-century')
BOI_CANH = ('phong-khach', 'san-nha', 'kho-xuong', 'duong-pho', 'phong-kham', 'cong-trinh', 'bai-phe-lieu', 'mat-tien-pk', 'dong-que')     # mat-tien-pk, bai-phe-lieu: B104; dong-que: B119
AN_GIANG = 7                # B119: bậc cải tiến mở cảnh nền An Giang (dong-que) cho các đề tài không phải y tế
NHAC = (('chiptune', 136), ('afrobeats', 108), ('edm', 124), ('boombap', 92), ('orchestral', 100), ('lofi', 88))
NHAN_VAT = ('anh-ba', 'chi-tu', 'ba-noi', 'chu-tam', 'be-na')
# B115: kiểu câu đùa, xoay theo từng video; Claude viết thoại, chữ theo kiểu này
CAU_DUA = {'phong-dai': 'phóng đại: chuyện nhỏ nói quá lên cho buồn cười',
           'do-vat-than': 'đồ vật biết nói, tự than thở hoàn cảnh',
           'nguoc-doi': 'tình huống ngược: tưởng thế này, hoá ra thế khác',
           'van-ve': 'vần vè ngắn, chơi chữ nhẹ nhàng',
           'cau-cua-mieng': 'câu cửa miệng quen trong nhà ("để mai", "còn xài được mà")',
           'scrapoo-ho': 'Scrapoo tự tin quá rồi hớ nhẹ, cả nhà bật cười',
           'hoi-nhanh': 'hỏi nhanh đáp gọn, câu trả lời bất ngờ'}       # 7 kiểu: lệch nhịp với 6 màu, 6 nhạc để các thứ không đi thành cặp cố định
# cải tiến hình mở dần, mỗi tuần một bậc (nhật ký ghi tuần nào mở bậc nào). B243: bộ giấy cắt không đổi hình theo bậc; bậc chỉ còn
# quyết lượt chọn (bối cảnh An Giang từ bậc AN_GIANG) và dòng nhật ký, giữ nguyên để lịch và cách chọn đề tài không đổi.
CAI_TIEN = ('Bộ cảnh cơ bản: mở bằng câu hỏi, bong bóng thoại, linh vật, thẻ cuối.',
            'Máy quay đẩy gần ở cảnh mở đầu cho câu hỏi nổi hơn.',
            'Chuyển cảnh đa dạng: lau ngang, lật giấy, phóng to.',
            'Hạt lấp lánh ở cảnh "sau" và cảnh đáp án.',
            'Nhân vật phụ chớp mắt và nhún theo nhịp nhạc.',
            'Nền có lớp xa chuyển động: mây trôi, chim bay.',
            'Câu mở đầu hiện từng chữ theo phách nhạc.',
            'Cảnh nền An Giang: đồng lúa, hàng thốt nốt, núi xa.')     # B119
HOP_AM = {'C': (['E4', 'G4', 'C5'], 'C2'), 'Am': (['E4', 'A4', 'C5'], 'A1'), 'F': (['F4', 'A4', 'C5'], 'F2'), 'G': (['D4', 'G4', 'B4'], 'G2'),
          'Dm': (['D4', 'F4', 'A4'], 'D2'), 'Em': (['E4', 'G4', 'B4'], 'E2')}
VONG_HOP_AM = (('C', 'Am', 'F', 'G'), ('F', 'G', 'Em', 'Am'), ('C', 'G', 'Am', 'F'), ('Dm', 'G', 'C', 'Am'))
GIAI = ((('G5', 0, 1), ('E5', 1, 1), ('C5', 2, 2), ('D5', 4, 1), ('E5', 5, 1), ('G5', 6, 2)),
        (('C5', 0, 1), ('D5', 1, 1), ('E5', 2, 1), ('G5', 3, 3), ('E5', 6, 2)),
        (('E5', 0, 2), ('G5', 2, 1), ('A5', 3, 1), ('G5', 4, 2), ('C6', 6, 2)))


# ---------- chọn lượt ----------
def tuan(now):
    return int(now // TUAN)


def diem(so):
    """Một con số so các video với nhau: xem 3 giây, cộng xem hết nhân 3, cộng tương tác nhân 10. None khi chưa có số liệu."""
    so = so or {}
    if not any(isinstance(so.get(k), int) for k in ('xem_3s', 'xem_het', 'tuong_tac')):
        return None
    return int(so.get('xem_3s') or 0) + 3 * int(so.get('xem_het') or 0) + 10 * int(so.get('tuong_tac') or 0)


def danh_gia(nk, now):
    """Kiểu kể tạm bỏ (kém hai lần liền: điểm dưới 60% trung vị của các video có số liệu trong 60 ngày) tới lúc nào, và kiểu đang tốt
    (video gần nhất của kiểu đó từ 150% trung vị). Cần ít nhất 3 video có số liệu mới đánh giá."""
    ds = [b for b in nk.get('bai') or [] if b.get('luc_dang') and diem(b.get('so')) is not None and now - b['luc_dang'] < 60 * 86400]
    if len(ds) < 3:
        return {}, set()
    d = sorted(diem(b['so']) for b in ds)
    return _xet(ds, d[len(d) // 2], 'kieu', KIEU, now)


def chu_de_tam_bo(nk, now):
    """B119: chủ đề kém hai lần liền cũng tạm bỏ 2 tuần, cùng luật với kiểu kể. {mã chủ đề: tạm bỏ tới lúc nào}."""
    ds = [b for b in nk.get('bai') or [] if b.get('luc_dang') and diem(b.get('so')) is not None and now - b['luc_dang'] < 60 * 86400]
    if len(ds) < 3:
        return {}
    d = sorted(diem(b['so']) for b in ds)
    return _xet(ds, d[len(d) // 2], 'chu_de', [c[0] for c in CHU_DE], now)[0]


def _xet(ds, tv, khoa, cac, now):
    bo, tot = {}, set()
    for k in cac:
        cua = sorted((b for b in ds if b.get(khoa) == k), key=lambda b: b['luc_dang'])
        if len(cua) >= 2 and all(diem(b['so']) < 0.6 * tv for b in cua[-2:]) and now < cua[-1]['luc_dang'] + TAM_BO:
            bo[k] = cua[-1]['luc_dang'] + TAM_BO
        elif cua and diem(cua[-1]['so']) >= 1.5 * tv:
            tot.add(k)
    return bo, tot


def bang_tuan(nk, now):
    """B104, thẻ "Reel tuần này": video đăng trong 7 ngày, số liệu, xếp tốt (từ 150% trung vị), kém (dưới 60%) hay vừa; kiểu kể đang tạm bỏ, đang tốt.
    Trung vị lấy trên các video có số liệu trong 60 ngày như danh_gia; dưới 3 video thì chưa xếp."""
    co = [diem(b.get('so')) for b in nk.get('bai') or [] if b.get('luc_dang') and diem(b.get('so')) is not None and now - b['luc_dang'] < 60 * 86400]
    tv = sorted(co)[len(co) // 2] if len(co) >= 3 else None
    bo, tot = danh_gia(nk, now)
    hang = []
    for b in sorted((b for b in nk.get('bai') or [] if b.get('luc_dang') and 0 <= now - b['luc_dang'] < 7 * 86400), key=lambda b: b['luc_dang']):
        d, so = diem(b.get('so')), b.get('so') or {}
        hang.append({'ma': b.get('ma'), 'tieu_de': b.get('tieu_de', ''), 'kieu': KIEU.get(b.get('kieu'), ('',))[0], 'luc_dang': b['luc_dang'], 'diem': d,
                     'xep': '' if d is None or tv is None else 'tot' if d >= 1.5 * tv else 'kem' if d < 0.6 * tv else 'vua',
                     **{k: so.get(k) for k in ('xem_3s', 'xem_het', 'xem_tb', 'tuong_tac', 'tin_moi')}})
    return {'bai': hang, 'tam_bo': [{'kieu': KIEU[k][0], 'den': t} for k, t in sorted(bo.items(), key=lambda x: x[1])],
            'dang_tot': [KIEU[k][0] for k in KIEU if k in tot], 'du_so': tv is not None}


def chon_luot(nk, now, bat_dau=None, chu_de=''):
    """Chủ đề, kiểu kể và phong cách cho video kế. nk: nhật ký Reel ({'bai': [...]}, theo thứ tự soạn). Luật ở đầu tệp.
    chu_de: giữ đúng chủ đề này (đổi bài ảnh đã soạn thành video); kiểu kể, màu, nhạc vẫn theo luật."""
    ds = [b for b in nk.get('bai') or [] if b.get('tt') != 'bo']
    gan = ds[-GAN:]
    loai = 'vui' if [b.get('loai') for b in ds[-2:]] == ['kien-thuc'] * 2 else 'kien-thuc'
    dung = {b.get('chu_de'): i for i, b in enumerate(ds)}
    kem = chu_de_tam_bo(nk, now)
    ung = [c for c in CHU_DE if c[1] == loai and c[0] not in {b.get('chu_de') for b in gan}]
    ung = [c for c in ung if c[0] not in kem] or ung
    ung = [c for c in ung if c[0] not in DA_LAM] or ung or [c for c in CHU_DE if c[1] == loai]
    cd = min(ung, key=lambda c: (dung.get(c[0], -1), CHU_DE.index(c)))      # chưa dùng trước, rồi dùng lâu nhất
    y_te = [c for c in ung if c[0] in Y_TE]          # luật không lặp trong GAN bài vẫn đứng trên: hết đề tài y tế chưa lặp thì tuần đó thôi
    if y_te and not any(b.get('chu_de') in Y_TE and tuan(b.get('luc') or 0) == tuan(now) for b in ds):
        cd = min(y_te, key=lambda c: (dung.get(c[0], -1), CHU_DE.index(c)))     # tuần này chưa có video y tế
    cd = next((c for c in CHU_DE if c[0] == chu_de), cd)
    mua = MUA.get(time.localtime(now).tm_mon, '')
    bo, tot = danh_gia(nk, now)
    truoc = ds[-1] if ds else {}
    gan14 = [b for b in ds if now - (b.get('luc') or 0) < GAN_NGAY]
    kd = [k for k in KIEU if k != truoc.get('kieu') and k not in bo and (k != 'theo-mua' or mua)] or [k for k in KIEU if k != truoc.get('kieu')]
    kd = [k for k in kd if (cd[0], k) not in {(b.get('chu_de'), b.get('kieu')) for b in gan14}] or kd      # B115: cặp chủ đề + kiểu kể không lặp trong 14 ngày
    lan = {b.get('kieu'): i for i, b in enumerate(ds)}
    kieu = min(kd, key=lambda k: (k not in tot, lan.get(k, -1), list(KIEU).index(k)))
    w = tuan(now)
    cap = max(0, min(len(CAI_TIEN) - 1, w - tuan(bat_dau if bat_dau else now)))
    cu = next((b for b in reversed(ds) if b.get('kieu') == kieu), None) if kieu in tot else None
    # B115: màu, bối cảnh, nhân vật phụ, kiểu đùa, nhạc đổi theo từng video (trước đây màu và nhạc đổi theo tuần): lấy cái lâu chưa dùng nhất,
    # khác video ngay trước. B104: kiểu đang tốt thì làm biến thể, khác màu và nhân vật phụ so với video tốt gần nhất của kiểu đó.
    mau = _it_dung(list(BANG_MAU), ds, 'bang_mau', w, (truoc.get('bang_mau'), (cu or {}).get('bang_mau')))
    nv = 'co-chu-pk' if cd[0] in Y_TE else _it_dung(list(NHAN_VAT), ds, 'nhan_vat', w, (truoc.get('nhan_vat'), (cu or {}).get('nhan_vat')))      # B104: y tế có cô chủ phòng khám
    boi = _it_dung(list(cd[4]) + (['dong-que'] if cap >= AN_GIANG and cd[0] not in Y_TE else []), ds, 'boi_canh', w, (truoc.get('boi_canh'),))
    dua = _it_dung(list(CAU_DUA), ds, 'cau_dua', w, (truoc.get('cau_dua'),))
    nhac = _it_dung(['%s %d' % x for x in NHAC], ds, 'nhac', w, [_nhac(truoc.get('nhac'))] + [_nhac(b.get('nhac')) for b in gan14 if b.get('bang_mau') == mau])
    da = {to_hop(b) for b in gan14}
    for mau in [mau] + [m for m in BANG_MAU if m != mau]:        # cả tổ hợp không lặp trong 14 ngày: còn trùng thì đổi màu
        if to_hop({'chu_de': cd[0], 'kieu': kieu, 'boi_canh': boi, 'bang_mau': mau, 'nhan_vat': nv, 'cau_dua': dua, 'nhac': nhac}) not in da:
            break
    tl, tempo = nhac.rsplit(' ', 1)
    return {'chu_de': cd[0], 'loai': cd[1], 'de_tai': cd[2], 'vat_goi_y': list(cd[3]), 'kieu': kieu, 'mua': mua if kieu == 'theo-mua' else '',
            'bang_mau': mau, 'boi_canh': boi, 'cau_dua': dua,
            'nhac': {'the_loai': tl, 'tempo': int(tempo), 'giai': len(ds) % len(GIAI), 'hop_am': (w + len(ds)) % len(VONG_HOP_AM)},
            'nhan_vat': nv, 'cap': cap, 'bien_the': bool(cu)}


def _it_dung(ds_chon, ds, khoa, w, tranh=()):
    """Cái lâu chưa dùng nhất trong ds_chon theo nhật ký ds (chưa dùng bao giờ đứng trước, hoà thì xoay theo tuần w), tránh các giá trị trong tranh."""
    lan = {_nhac(b.get(khoa)) if khoa == 'nhac' else b.get(khoa): i for i, b in enumerate(ds)}
    ung = [x for x in ds_chon if x not in tranh] or ds_chon
    return min(ung, key=lambda x: (lan.get(x, -1), (ds_chon.index(x) - w) % len(ds_chon)))


def _nhac(n):
    """Nhạc dạng "thể loại nhịp" như nhật ký Reel ghi; lượt chọn giữ dạng dict."""
    return '%s %s' % (n.get('the_loai'), n.get('tempo')) if isinstance(n, dict) else n


def to_hop(b):
    """Tổ hợp của một video để so lặp (B115). b: dòng nhật ký Reel hay lượt chọn."""
    return tuple(str(x) for x in (b.get('chu_de'), b.get('kieu'), b.get('boi_canh'), b.get('bang_mau'), b.get('nhan_vat'), b.get('cau_dua'), _nhac(b.get('nhac'))))


# ---------- B243: cảnh giấy cắt, lời dặn và đọc kịch bản ----------
VAT_GIAY = ('giay', 'bia', 'bia-y-te', 'thung', 'kim-tiem', 'bong-bang', 'chai-thuoc', 'hop-vang')
TEN_VAT = {'giay': 'xấp giấy tờ', 'bia': 'bìa hồ sơ', 'bia-y-te': 'bìa hồ sơ bệnh án', 'thung': 'thùng hồ sơ', 'kim-tiem': 'kim tiêm đã dùng',
           'bong-bang': 'bông băng', 'chai-thuoc': 'chai lọ thuốc', 'hop-vang': 'hộp vàng đựng vật sắc nhọn'}
CHU_VAT = {'bia': 'HỒ SƠ', 'bia-y-te': 'HỒ SƠ\nBỆNH ÁN'}      # chữ in sẵn trên hình đồ vật (reels/giay/canh.js)
CO_BIA = ('dot', 'niem_phong', 'may_huy')                     # các cảnh có vẽ sẵn bìa "HỒ SƠ"
# Mẫu cảnh của reels/giay/canh.js: hình của cảnh (cho lời dặn) và các ô tham số. Ô: số n là chữ tối đa n ký tự (số âm: được để trống);
# tuple là một mã trong đó (mã lạ thì lấy mã đầu, không vẽ thứ không có); [ít nhất, nhiều nhất, ô con] là danh sách.
MAU_CANH = {
    'moc': ('một món bị bỏ nhầm vào sọt rác ("noi": rac) hay bao giấy vụn (bao) rồi bật ngược ra, dấu đỏ đóng lên, Scrapoo giật mình. '
            '"nhan": nhãn dưới sọt hay bao; "dau": chữ trên dấu đỏ, viết hoa', {'vat': VAT_GIAY, 'noi': ('rac', 'bao'), 'nhan': 16, 'dau': 18}),
    'ba_mon': ('ba món hiện trên ba đĩa giấy, mỗi món một nhãn, rồi rơi vào một hộp riêng ("hop": vang là hộp vàng, thung là thùng giấy)',
               {'mon': [3, 3, {'vat': VAT_GIAY, 'ten': 14}], 'hop': ('vang', 'thung')}),
    'co_so': ('hai hay ba cơ sở mọc lên, mỗi nơi nhận một tờ hợp đồng nhỏ. "kieu": cong là chữ thập xanh (cơ sở y tế), sao, giay là văn phòng',
              {'nha': [2, 3, {'ten': 14, 'kieu': ('cong', 'sao', 'giay')}]}),
    'xe': ('xe thu gom chạy tới, ba món ("hang") nhảy lên thùng xe, cửa cuốn kéo xuống, băng chữ "chu" hiện trên cửa', {'chu': 16, 'hang': ('hop-vang', 'thung')}),
    'hop_dong': ('một tờ giấy lớn có tiêu đề, từng dòng được tích theo lời đọc, hai bên ký', {'tieu_de': 20, 'dong': [2, 3, 18]}),
    'lich': ('tờ lịch treo tường có tiêu đề, các ô định kỳ được tích, điện thoại reo để hẹn thêm', {'tieu_de': 16}),
    'bien_ban': ('biên bản trên bìa kẹp có hai dòng được tích, một món ("vat") được đặt lên cân', {'tieu_de': 20, 'dong': [2, 2, 16], 'vat': ('hop-vang', 'thung')}),
    'dot': ('đốt giấy tờ trong thùng phuy: khói bụi bay lên, một tờ giấy chỉ còn nét đứt có chữ "chu" bị gạch chéo đỏ', {'chu': 12}),
    'niem_phong': ('thùng hồ sơ trên xe đẩy được đậy nắp, dán băng, đóng dấu "dau"; máy hủy giấy đứng chờ', {'dau': 14}),
    'may_huy': ('máy hủy giấy công nghiệp cắt hồ sơ thành sợi, kính lúp phóng to một sợi, nhãn "nhan" dưới kính (được để trống)', {'nhan': -14}),
    'chuan': ('một hay hai thẻ lớn, mỗi thẻ có hình ("hinh": khoa là ổ khóa, la là chiếc lá, tich là dấu tích), dòng "ten" và dòng "mo"',
              {'the': [1, 2, {'ten': 22, 'mo': -22, 'hinh': ('khoa', 'la', 'tich')}]}),
    'luu': ('biên bản ký xong bay vào hộp lưu hồ sơ có nhãn "hop"', {'tieu_de': 20, 'hop': 14}),
    'ket': ('thẻ kết: logo, tên công ty, dòng "dich_vu", cụm "nhan_manh" trên vệt bút vàng chanh. Máy chủ tự đọc tên công ty rồi hai dòng này',
            {'dich_vu': 28, 'nhan_manh': 24}),
}
# kiểu kể -> các cảnh giữa (sau 'moc', trước 'ket'): cho đề tài tài liệu, rồi cho đề tài y tế
KHUNG_CANH = {
    'hai-lap-3': (('ba_mon', 'dot', 'niem_phong', 'xe', 'may_huy', 'luu'), ('ba_mon', 'co_so', 'xe', 'hop_dong', 'lich', 'bien_ban')),
    'truoc-sau': (('dot', 'co_so', 'niem_phong', 'may_huy', 'chuan', 'luu'), ('ba_mon', 'hop_dong', 'xe', 'lich', 'bien_ban', 'luu')),
    'meo-3-buoc': (('ba_mon', 'niem_phong', 'xe', 'may_huy', 'bien_ban', 'luu'), ('ba_mon', 'co_so', 'hop_dong', 'xe', 'lich', 'bien_ban')),
    'do-vui': (('ba_mon', 'dot', 'may_huy', 'chuan', 'hop_dong', 'luu'), ('ba_mon', 'co_so', 'xe', 'bien_ban', 'lich', 'luu')),
    'hieu-lam': (('dot', 'ba_mon', 'xe', 'may_huy', 'chuan', 'luu'), ('co_so', 'ba_mon', 'hop_dong', 'xe', 'bien_ban', 'luu')),
    'mot-ngay': (('lich', 'co_so', 'xe', 'niem_phong', 'may_huy', 'bien_ban'), ('lich', 'co_so', 'xe', 'ba_mon', 'bien_ban', 'luu')),
    'theo-mua': (('ba_mon', 'co_so', 'niem_phong', 'xe', 'may_huy', 'luu'), ('ba_mon', 'co_so', 'xe', 'hop_dong', 'lich', 'bien_ban')),
}
Y_KE = {'hai-lap-3': 'Một tình huống lặp ba lần, lần sau gấp hơn (ví dụ ba lần định bỏ chung), rồi Scrapoo chỉ cách đúng.',
        'truoc-sau': 'Nửa đầu là cách làm chưa đúng và điều có thể xảy ra, nửa sau là cách làm đúng.',
        'meo-3-buoc': 'Ba bước làm đúng, đọc rõ "Bước một", "Bước hai", "Bước ba" ở ba cảnh giữa.',
        'do-vui': 'Cảnh đầu đặt câu đố, các cảnh sau gợi ý, cảnh gần cuối nói đáp án.',
        'hieu-lam': 'Nêu một điều nhiều người hiểu lầm, rồi nói sự thật.',
        'mot-ngay': 'Theo chân Scrapoo qua các lúc trong một ngày làm việc (minh họa, không giả là việc thật của công ty nào).',
        'theo-mua': 'Gắn với dịp %s.'}
VAT_Y_TE = {'thung-y-te', 'kim-tiem', 'chai-thuoc'}
AM_CANH, AM_MIN, AM_MAX = 16, 70, 125     # âm tiết đọc tối đa mỗi cảnh; cả video trừ thẻ kết (Mỹ Duyên x1,2 đọc chừng 4 âm tiết mỗi giây)
DONG_PD = 26                              # ký tự tối đa mỗi dòng phụ đề
MA_O = {'mau', 'vat', 'noi', 'hop', 'hang', 'kieu', 'hinh', 'gio'}     # ô là mã, không phải chữ hiện ra


def la_y_te(luot):
    """Đề tài y tế (chất thải, kim tiêm, phòng khám) hay tài liệu: chọn bộ cảnh."""
    return (luot.get('chu_de') in Y_TE or bool(VAT_Y_TE & set(luot.get('vat_goi_y') or ()))
            or bool(re.search(r'y tế|chất thải|kim tiêm|phòng khám|nha khoa', str(luot.get('de_tai') or ''), re.I)))


def khung_canh(luot):
    """Các mẫu cảnh của video theo kiểu kể và nhóm đề tài: mở bằng 'moc', đóng bằng 'ket'."""
    return ('moc',) + KHUNG_CANH.get(luot.get('kieu'), KHUNG_CANH['meo-3-buoc'])[1 if la_y_te(luot) else 0] + ('ket',)


def _mau_o(o):
    if isinstance(o, int):
        return '...'
    if isinstance(o, tuple):
        return '|'.join(o)
    if isinstance(o, list):
        return [_mau_o(o[2])] * o[0]
    return {k: _mau_o(v) for k, v in o.items()}


def mau_kich_ban(luot):
    """Khối JSON mẫu ở cuối lời dặn: đúng các cảnh xếp sẵn, mọi chỗ Claude điền là "..." hay "mã|mã"."""
    canh = []
    for m in khung_canh(luot):
        x = {'mau': m}
        if m != 'ket':
            x['cau'] = [{'doc': '...', 'hien': ['...', '...'], 'vang': '...'}]
        x.update(_mau_o(MAU_CANH[m][1]))
        canh.append(x)
    return {'tieu_de': '...', 'chu_bai': '...', 'hashtag': ['...', '...'], 'canh': canh}


def loi_dan_reel(luot, su_that, gan_day=(), sua=None):
    """Lời dặn MỘT lượt Claude viết kịch bản video theo các cảnh xếp sẵn. su_that: hồ sơ page và bài cũ (dữ kiện được phép);
    gan_day: tiêu đề bài gần đây để né trùng; sua: (kịch bản cũ, yêu cầu của chủ) khi viết lại."""
    y = Y_KE[luot['kieu']]
    y = y % TEN_MUA.get(luot.get('mua'), 'theo mùa') if '%s' in y else y
    khung = khung_canh(luot)
    return ('Bạn viết kịch bản cho MỘT video Reel dọc 9:16 dài 30 tới 40 giây trên page Facebook của một công ty tiêu hủy tài liệu và thu gom chất thải y tế.\n'
            'Hình là giấy cắt dán, có linh vật Scrapoo (tròn, vàng, đội mũ xanh). Video có giọng đọc nữ; phụ đề lớn hiện đúng lời đọc, một cụm tô vàng chanh.\n\n'
            'Đề tài: %s (loại: %s).\nKiểu kể: %s. %s%s\n%s\n'
            'Các cảnh đã xếp sẵn, giữ đúng thứ tự và mã "mau":\n%s\n'
            'Đồ vật có thể chọn cho ô "vat": %s.\n\n'
            'Luật:\n'
            '- Mỗi cảnh trừ "ket" có "cau": 1 hay 2 câu đọc liền. Mỗi câu có "doc" (câu cho máy đọc), "hien" (phụ đề của chính câu đó, 1 hay 2 dòng, '
            'mỗi dòng tối đa %d ký tự) và "vang" (một cụm chép đúng từ một dòng của "hien" để tô vàng chanh, được để "").\n'
            '- "doc" viết bằng chữ, không chữ số, không viết tắt: 2 cm đọc là "hai xăng ti mét", ISO đọc là "i xô". "hien" được viết số như thường.\n'
            '- Mỗi cảnh đọc tối đa %d âm tiết, chừng 4 giây. Cả video chừng 85 tới 110 âm tiết.\n'
            '- Câu đầu tiên là câu hỏi, điều bất ngờ hay hình ảnh gây tò mò. Không mở bằng tên công ty.\n'
            '- Lời đọc khớp hình của từng cảnh. Chữ trên hình (nhãn, dấu, tiêu đề, dòng) ngắn, không quá số ký tự ghi trong luật này.\n'
            '- Tiếng Việt có dấu, lời thường, ngắn, dễ nghe.\n'
            '- Không ghi giá, số tiền, giấy phép, chứng nhận, địa chỉ, số điện thoại, tên người thật. Không cam kết, không "rẻ nhất", "số 1", không "nhà máy".\n'
            '- Chỉ nói điều chung, đúng, có trong hiểu biết phổ thông hay trong dữ kiện dưới đây. Không bịa số liệu.\n'
            '- Chất thải: chỉ nói thu gom. Không nói công ty xử lý hay tiêu hủy chất thải. Không nói về phế liệu, đồ cũ.\n'
            '- "tieu_de": tiêu đề bài, tối đa %d ký tự, có thể có 1 biểu tượng cảm xúc. "chu_bai": 1-2 câu ngắn cho phần chữ của bài, tối đa 200 ký tự '
            '(máy chủ tự thêm số liên hệ). "hashtag": 2 tới 4 hashtag viết liền, có dấu, không có dấu #.\n'
            '- Không trùng ý với các bài gần đây: %s\n\n'
            '=== DỮ KIỆN ĐƯỢC PHÉP DÙNG ===\n%s\n\n'
            '%s'
            'Chỉ trả về đúng một khối JSON theo mẫu (ô "mã|mã" là chọn một mã), không giải thích:\n%s'
            % (luot['de_tai'], 'kiến thức' if luot['loai'] == 'kien-thuc' else 'vui', KIEU[luot['kieu']][0], y,
               ' Kiểu kể này đang được xem nhiều: giữ nhịp kể, đổi tình huống và câu mở đầu cho mới.' if luot.get('bien_the') else '',
               ('Kiểu đùa cho thoại và chữ: %s.\n' % CAU_DUA[luot['cau_dua']]) if luot.get('cau_dua') in CAU_DUA else '',
               '\n'.join('%d. %s: %s; ô %s' % (i + 1, m, MAU_CANH[m][0], ', '.join('"%s"%s' % (k, ' tối đa %d ký tự' % abs(v) if isinstance(v, int) else '')
                                                                                for k, v in MAU_CANH[m][1].items())) for i, m in enumerate(khung)),
               ', '.join('%s (%s)' % (k, TEN_VAT[k]) for k in VAT_GIAY), DONG_PD, AM_CANH,
               DAI['tieu_de'], '; '.join(gan_day) or '(chưa có)', (su_that or '')[:6000],
               ('=== YÊU CẦU CỦA CHỦ ===\n%s\n\n=== KỊCH BẢN CŨ ===\n%s\n\n' % (sua[1], json.dumps(sua[0], ensure_ascii=False)[:3000])) if sua else '',
               json.dumps(mau_kich_ban(luot), ensure_ascii=False, indent=1)))


def _chu(x, k):
    s = re.sub(r'\s+', ' ', str(x or '')).strip()
    if not s:
        raise ValueError('thiếu "%s"' % k)
    if len(s) > DAI.get(k, 70):
        raise ValueError('"%s" dài quá %d ký tự' % (k, DAI.get(k, 70)))
    return s


def _o(x, o, ten):
    """Một ô tham số của mẫu cảnh theo khuôn o (xem MAU_CANH)."""
    if isinstance(o, int):
        s = re.sub(r'\s+', ' ', str(x or '')).strip()
        if not s and o > 0:
            raise ValueError('%s: thiếu chữ' % ten)
        if len(s) > abs(o):
            raise ValueError('%s: dài quá %d ký tự' % (ten, abs(o)))
        return s
    if isinstance(o, tuple):
        s = str(x or '').strip()
        return s if s in o else o[0]
    if isinstance(o, list):
        if not isinstance(x, list) or not o[0] <= len(x) <= o[1]:
            raise ValueError('%s: cần %d tới %d mục' % (ten, o[0], o[1]))
        return [_o(v, o[2], ten) for v in x]
    if not isinstance(x, dict):
        raise ValueError('%s: không đúng dạng' % ten)
    return {k: _o(x.get(k), v, '%s "%s"' % (ten, k)) for k, v in o.items()}


def _gap(s):
    """Chia một câu phụ đề thành các dòng tối đa DONG_PD ký tự."""
    dong = []
    for t in s.split():
        if dong and len(dong[-1]) + 1 + len(t) <= DONG_PD:
            dong[-1] += ' ' + t
        else:
            dong.append(t)
    return dong


def _cau(x, i):
    if not isinstance(x, dict):
        raise ValueError('cảnh %d: câu không đúng dạng' % i)
    doc = re.sub(r'\s+', ' ', str(x.get('doc') or '')).strip()
    if not doc:
        raise ValueError('cảnh %d: thiếu lời đọc' % i)
    if re.search(r'\d', doc):
        raise ValueError('cảnh %d: lời đọc còn chữ số, phải viết bằng chữ' % i)
    h = x.get('hien')
    hien = _gap(re.sub(r'\s+', ' ', h).strip()) if isinstance(h, str) else [re.sub(r'\s+', ' ', str(d)).strip() for d in h if str(d).strip()] if isinstance(h, list) else []
    if not 1 <= len(hien) <= 2 or any(len(d) > DONG_PD for d in hien):
        raise ValueError('cảnh %d: phụ đề cần 1 hay 2 dòng, mỗi dòng tối đa %d ký tự' % (i, DONG_PD))
    vang = re.sub(r'\s+', ' ', str(x.get('vang') or '')).strip()
    return {'doc': doc, 'hien': hien, 'vang': vang if vang and any(vang in d for d in hien) else ''}


def doc_kich_ban(chu, luot):
    """Kịch bản Claude trả, đối chiếu với các cảnh xếp sẵn. Trả (kịch bản đủ để dựng, '') hay (None, lý do)."""
    m = re.search(r'\{[\s\S]*\}', chu or '')
    try:
        j = json.loads(m.group(0)) if m else None
        if not isinstance(j, dict):
            raise ValueError('không có JSON')
        khung = khung_canh(luot)
        canh = j.get('canh')
        if not isinstance(canh, list) or len(canh) != len(khung):
            raise ValueError('cần đúng %d cảnh trong "canh"' % len(khung))
        ra, tong = [], 0
        for i, (x, mau) in enumerate(zip(canh, khung), 1):
            if not isinstance(x, dict):
                raise ValueError('cảnh %d không đúng dạng' % i)
            d = dict(_o(x, MAU_CANH[mau][1], 'cảnh %d' % i), mau=mau)
            if mau == 'ket':
                if re.search(r'\d', d['dich_vu'] + d['nhan_manh']):
                    raise ValueError('thẻ kết còn chữ số, máy đọc sẽ đọc sai')
            else:
                if not isinstance(x.get('cau'), list) or not 1 <= len(x['cau']) <= 2:
                    raise ValueError('cảnh %d cần 1 hay 2 câu' % i)
                d['cau'] = [_cau(c, i) for c in x['cau']]
                am = sum(len(c['doc'].split()) for c in d['cau'])
                if am > AM_CANH:
                    raise ValueError('cảnh %d đọc %d âm tiết, tối đa %d' % (i, am, AM_CANH))
                tong += am
            ra.append(d)
        if not AM_MIN <= tong <= AM_MAX:
            raise ValueError('cả video đọc %d âm tiết, cần %d tới %d' % (tong, AM_MIN, AM_MAX))
        the = [re.sub(r'[^\wÀ-ỹ]', '', str(x)) for x in (j.get('hashtag') if isinstance(j.get('hashtag'), list) else [])][:4]
        kb = dict(luot, tieu_de=_chu(j.get('tieu_de'), 'tieu_de'), chu_bai=_chu(j.get('chu_bai'), 'chu_bai'),
                  hashtag=[x for x in the if 2 <= len(x) <= 40], canh=ra, phong_cach=PHONG_CACH)
        for k in ('vat_goi_y', 'hook', 'ket', 'dap_an'):      # hook, ket, dap_an: ô của kịch bản kiểu cũ khi viết lại
            kb.pop(k, None)
        return kb, ''
    except (ValueError, TypeError, KeyError) as e:
        return None, 'Kịch bản chưa dùng được: %s.' % e


def _chu_o(x):
    if isinstance(x, str):
        return [x]
    if isinstance(x, list):
        return [s for v in x for s in _chu_o(v)]
    if isinstance(x, dict):
        return [s for k, v in x.items() if k not in MA_O for s in _chu_o(v)]
    return []


def chu_tren_man(kb):
    """Mọi chữ sẽ hiện hay được đọc trong video (cho cổng kiểm). Kịch bản kiểu cũ: câu mở, câu chốt, chữ và thoại từng ô."""
    canh = [x for x in kb.get('canh') or [] if isinstance(x, dict)]
    vat = {x.get('vat') for x in canh} | {m.get('vat') for x in canh for m in x.get('mon') or [] if isinstance(m, dict)}
    them = [CHU_VAT[v] for v in sorted(vat & set(CHU_VAT))] + ([CHU_VAT['bia']] if any(x.get('mau') in CO_BIA for x in canh) else [])
    return '\n'.join([kb.get('hook', ''), kb.get('ket', '')] + _chu_o(canh) + them)


def _cau_ket(s):
    s = re.sub(r'\s+', ' ', s or '').strip().rstrip('.!?,;:')
    return s + '.' if s else ''


def loi_doc(kb, cty):
    """Lời cho bộ đọc giọng (loi.json): mỗi cảnh một đoạn, mỗi câu một phần tử để mốc đầu, cuối từng câu là mốc thật.
    Thẻ kết đọc tên công ty rồi dòng dịch vụ với cụm nhấn."""
    ra = []
    for i, x in enumerate(kb['canh']):
        cau = [c['doc'] for c in x.get('cau') or []]
        if x['mau'] == 'ket':
            cau = [s for s in (_cau_ket(cty), _cau_ket('%s %s' % (x['dich_vu'], x['nhan_manh']))) if s]
        if not cau:
            raise ValueError('cảnh %d không có lời đọc' % (i + 1))
        ra.append({'ma': 'c%d' % (i + 1), 'cau': cau})
    return ra


def cau_doc(kb):
    """Lời trong video theo thứ tự cảnh, cho bài blog đi kèm video (B109): câu đọc của cảnh giấy cắt, thoại của kịch bản kiểu cũ."""
    ra = []
    for c in kb.get('canh') or []:
        if isinstance(c, dict):
            ra += [q['doc'] for q in c.get('cau') or [] if isinstance(q, dict) and q.get('doc')] or ([c['thoai']] if c.get('thoai') else [])
    return [str(x) for x in ra]


def so_dep(sdt):
    """0876789252 thành 087.678.9252; không đủ 10 chữ số thì chuỗi rỗng."""
    s = re.sub(r'\D', '', sdt or '')
    s = '0' + s[2:] if s.startswith('84') and len(s) == 11 else s
    return '%s.%s.%s' % (s[:3], s[3:6], s[6:]) if len(s) == 10 else ''


def chu_bai(kb, sdt):
    """Phần chữ của bài Reel: tiêu đề, 1-2 câu, dòng liên hệ (chỉ số điện thoại và Zalo, luật chủ), vài hashtag (B243, chủ 25/12/2026)."""
    so = so_dep(sdt)
    lh = ('📞 %s · Zalo: zalo.me/%s' % (so, so.replace('.', ''))) if so else ''
    return '\n\n'.join(x for x in (kb['tieu_de'], kb['chu_bai'], lh, ' '.join('#' + x for x in kb.get('hashtag') or [])) if x)


# ---------- B119: chủ đề từ từ khoá SEO, số liệu theo ngày ----------
def chon_tu_khoa(cum, da_dung):
    """Cụm từ khoá cho video kiến thức tuần này. cum: bản đồ từ khoá ([{'cum', 'hien'}] hay chuỗi); da_dung: cụm đã làm video, cũ trước.
    Cụm chưa làm có nhiều lượt hiển thị trước (người đang tìm thật), rồi cụm làm lâu nhất. '' khi không có cụm."""
    ds = [(str(c.get('cum') if isinstance(c, dict) else c or '').strip(), int((c.get('hien') if isinstance(c, dict) else 0) or 0)) for c in cum or []]
    ds = [x for x in ds if 4 <= len(x[0]) <= 80]
    if not ds:
        return ''
    cuoi = {c: i for i, c in enumerate(da_dung or [])}
    moi = [x for x in ds if x[0] not in cuoi]
    return max(moi, key=lambda x: x[1])[0] if moi else min(ds, key=lambda x: cuoi[x[0]])[0]


def de_tai_seo(cum):
    return ('kiến thức chung cho người đang tìm "%s": điều người dân hay thắc mắc khi cần việc này. Đưa cụm "%s" vào tiêu đề cho tự nhiên. '
            'Chỉ nói điều chung, đúng; không nêu giá, không hứa, không bịa số liệu hay quy định' % (cum, cum))


def dong_so_lieu(b, ngay):
    """Một dòng của Nhat-ky\\reels-so-lieu.jsonl cho một video có số liệu: ngày đọc, video, kiểu kể, số liệu (xem_tb tính bằng mili giây)."""
    so = b.get('so') or {}
    return dict({k: b.get(k) for k in ('ma', 'chu_de', 'kieu', 'cap', 'luc_dang')}, ngay=ngay,
                **{k: so[k] for k in ('xem_3s', 'xem_het', 'xem_tb', 'tuong_tac', 'tin_moi') if isinstance(so.get(k), int)})


# ---------- B243: xếp lịch cảnh theo giọng đọc ----------
FPS, SR = 30, 48000
KIEU_DANG = (PHONG_CACH, 'giay-cat-dan')      # kiểu vẽ được đăng: bộ dựng này và video giấy cắt làm tay (B235). Kiểu khác là kiểu cũ (chủ 25/12/2026)


def xep_lich(canh, them=0.0):
    """Xếp các cảnh lên trục thời gian theo giọng đã đọc. canh: mỗi cảnh một danh sách câu (đầu, cuối, dòng phụ đề, cụm vàng), mốc tính
    từ đầu tệp giọng của cảnh; câu không có dòng phụ đề thì không hiện chữ (thẻ kết). them: giây thêm vào cuối mỗi cảnh.
    Trả (DUR, CUT, PHU_DE, NOI): độ dài, lúc mỗi cảnh bắt đầu, phụ đề {c, s, e, l, k}, lúc đặt tệp giọng của mỗi cảnh trong voice.wav."""
    t, cut, pd, noi = 0.0, [], [], []
    for i, cau in enumerate(canh):
        s, e = cau[0][0], cau[-1][1]
        truoc = 0.12 if i == 0 else 0.18                     # im trước khi nói
        sau = 0.8 if i == len(canh) - 1 else 0.36            # im sau khi nói; thẻ kết giữ lâu hơn
        dai = max(3.2 if i == 0 else 3.5, truoc + (e - s) + sau)
        tam = [(truoc + a - s, l, k) for a, _, l, k in cau]
        if tam[-1][1]:                                        # câu cuối giữ tới hết cảnh, không quá 15 ký tự mỗi giây
            dai = max(dai, tam[-1][0] - 0.05 + sum(len(x) for x in tam[-1][1]) / 15 + 0.06)
        dai = math.ceil(round((dai + them) * FPS, 3)) / FPS   # làm tròn lên theo khung hình
        cut.append(math.floor(t * 10000 + 1e-6) / 10000)     # cắt xuống: bộ dựng tua tới f/FPS, khung đầu của cảnh phải thuộc cảnh mới
        noi.append(round(t + truoc - s, 4))
        for n, (bd, l, k) in enumerate(tam):
            if l:
                het = tam[n + 1][0] - 0.05 if n + 1 < len(tam) else dai - 0.06      # câu sau hiện thì câu trước tắt
                pd.append({'c': i, 's': round(t + bd - 0.05, 3), 'e': round(t + het, 3), 'l': l, 'k': k})
        t += dai
    return round(t, 4), cut, pd, noi


def lich_video(canh):
    """xep_lich đủ GIAY_MIN tới GIAY_MAX giây: ngắn thì thêm đều vào mỗi cảnh (tối đa 1,5 giây một cảnh)."""
    lich = xep_lich(canh)
    if lich[0] < GIAY_MIN:
        them = (GIAY_MIN - lich[0]) / len(canh) + 0.01
        if them > 1.5:
            raise LoiDung('Lời đọc ngắn quá: video chỉ được %.1f giây, cần ít nhất %d giây.' % (lich[0], GIAY_MIN))
        lich = xep_lich(canh, them)
    if lich[0] > GIAY_MAX:
        raise LoiDung('Lời đọc dài quá: video %.1f giây, tối đa %d giây.' % (lich[0], GIAY_MAX))
    return lich


def ten_hai_dong(cty):
    """Tên công ty thành hai dòng cho thẻ kết: ba từ trở xuống thì từ cuối xuống dòng, dài hơn thì ngắt gần giữa."""
    t = (cty or '').split()
    if len(t) < 2:
        return [' '.join(t), '']
    k = len(t) - 1 if len(t) <= 3 else min(range(1, len(t)), key=lambda k: abs(len(' '.join(t[:k])) - len(' '.join(t[k:]))))
    return [' '.join(t[:k]), ' '.join(t[k:])]


def _js(x):
    return json.dumps(x, ensure_ascii=False).replace('</', '<\\/')


def du_lieu_js(kb, lich, ten, logo):
    """du-lieu.js cho trang cảnh reels/giay: lịch, phụ đề, các cảnh (không kèm lời đọc), tên hai dòng, tệp logo."""
    dur, cut, pd, _ = lich
    canh = [{k: v for k, v in x.items() if k != 'cau'} for x in kb['canh']]
    return ('// Sinh tự động lúc dựng (thienkhu/reels.py). Không sửa tay.\n'
            + ''.join('export const %s = %s;\n' % (k, _js(v)) for k, v in (('DUR', dur), ('CUT', cut), ('PHU_DE', pd),
                                                                           ('KB', {'tieu_de': kb['tieu_de'], 'canh': canh}), ('XEM', {'ten': ten, 'logo': logo}))))


def dung_duoc(kb):
    """Kịch bản có dựng được bằng bộ giấy cắt không (B115: video làm tay, kịch bản kiểu cũ khác khung: dựng lại là hỏng)."""
    try:
        canh = kb['canh']
        if kb.get('phong_cach') != PHONG_CACH or canh[0]['mau'] != 'moc' or canh[-1]['mau'] != 'ket':
            return False
        for i, x in enumerate(canh, 1):
            _o(x, MAU_CANH[x['mau']][1], 'cảnh %d' % i)
            if x['mau'] != 'ket' and not [_cau(c, i) for c in x['cau']]:
                return False
        return bool(kb['tieu_de'])
    except (KeyError, TypeError, IndexError, ValueError, AttributeError):
        return False


def kieu_cu(b):
    """Bài video vẽ theo kiểu cũ (không phải giấy cắt): không đăng nữa (chủ 25/12/2026)."""
    return b.get('media') == 'video' and (b.get('kich_ban') or {}).get('phong_cach') not in KIEU_DANG


# ---------- dựng (đụng đĩa, chạy chương trình ngoài) ----------
GOC_GIAY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'reels', 'giay')
DANG_LINH_VAT = ('cuoi', 'giat', 'lo', 'quyet')       # reels/giay/chung.js nạp anh/linh-vat-<dáng>.jpg
NHAC_NEN = {'chiptune': 'bento_warm', 'afrobeats': 'bento_warm', 'edm': 'bento_warm', 'boombap': 'editorial_pulse', 'orchestral': 'minimal_pad', 'lofi': 'minimal_pad'}
# engine ghi khung JPEG dải đầy (bt601): đổi về dải hẹp bt709 và ghi rõ nhãn màu, không thì máy xem tự đoán, màu lệch
MAU_BT709 = ('scale=in_range=pc:in_color_matrix=bt601:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p,'
             'setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709')


class LoiDung(Exception):
    pass


def tim_ffmpeg():
    """ffmpeg của gói pip imageio-ffmpeg (chủ cài 14/12/2026), không có thì ffmpeg trên PATH. '' khi không có."""
    try:
        import imageio_ffmpeg            # gói ngoài, chỉ để lấy đường dẫn tệp ffmpeg đi kèm
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return shutil.which('ffmpeg') or ''


def _chay(lenh, cwd, env, het_gio):
    """Chạy một chương trình, trả chữ nó in ra (cả lỗi). Quá giờ hay mã thoát khác 0 thì LoiDung."""
    try:
        p = subprocess.Popen(lenh, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    except OSError as e:
        raise LoiDung('Không chạy được %s (%s).' % (os.path.basename(lenh[0]), type(e).__name__))
    try:
        ra, _ = p.communicate(timeout=het_gio)
    except subprocess.TimeoutExpired:
        # node mở Chrome con: dừng cả cây, không để Chrome chạy mồ côi
        if os.name == 'nt':
            subprocess.run(['taskkill', '/T', '/F', '/PID', str(p.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        p.kill()
        p.communicate()
        raise LoiDung('Dựng quá %d phút.' % (het_gio // 60))
    ra = ra.decode('utf-8', 'replace')
    if p.returncode != 0:
        cuoi = ra.strip().splitlines()[-1:] or ['']
        raise LoiDung('%s dừng với mã %d: %s' % (' '.join(os.path.basename(x) for x in lenh[:3]), p.returncode, cuoi[0][:200]))
    return ra


def _do_am(ffmpeg, tep, cwd, env, het_gio):
    """Số đo độ to (loudnorm, EBU R128) của tiếng trong tệp: dict input_i, input_tp, input_lra, input_thresh, target_offset."""
    ra = _chay([ffmpeg, '-hide_banner', '-nostats', '-i', tep, '-map', '0:a:0', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json',
                '-f', 'null', '-'], cwd, env, het_gio)
    m = re.findall(r'\{[^{}]*"input_i"[^{}]*\}', ra)
    if not m:
        raise LoiDung('Không đo được độ to của tiếng.')
    return json.loads(m[-1])


def _doc_giong(thu_muc, doan):
    """Mốc đầu, cuối từng câu trong tệp giọng của mỗi đoạn (doc-ban.py ghi <mã>.json). Tệp không khớp lời thì LoiDung."""
    ra = []
    for d in doan:
        try:
            with open(os.path.join(thu_muc, d['ma'] + '.json'), encoding='utf-8') as f:
                j = json.load(f)
        except (OSError, ValueError):
            raise LoiDung('Bộ đọc giọng không ghi ra đoạn %s.' % d['ma'])
        w, dem = j.get('words') or [], [len(c.split()) for c in d['cau']]
        if j.get('engine') != 'vieneu' or j.get('text') != ' '.join(d['cau']) or len(w) != sum(dem):
            raise LoiDung('Giọng đọc đoạn %s không khớp lời.' % d['ma'])
        moc, k = [], 0
        for n in dem:
            moc.append((float(w[k]['start']), float(w[k + n - 1]['end'])))
            k += n
        ra.append(moc)
    return ra


def _ghep_giong(thu_muc, doan, noi, dai, ra):
    """voice.wav dài dai giây: tệp giọng của mỗi đoạn đặt ở lúc noi của nó. Các đoạn không chồng nhau (mỗi đoạn nằm trọn trong cảnh)."""
    buf = array('h', bytes(int(round(dai * SR)) * 4))
    for d, luc in zip(doan, noi):
        with wave.open(os.path.join(thu_muc, d['ma'] + '.wav'), 'rb') as wf:
            if (wf.getframerate(), wf.getnchannels(), wf.getsampwidth()) != (SR, 2, 2):
                raise LoiDung('Tệp giọng đoạn %s không đúng dạng.' % d['ma'])
            a = array('h', wf.readframes(wf.getnframes()))
        b = int(round(luc * SR)) * 2
        if b < 0:                                             # đầu tệp là khoảng lặng: bỏ phần lọt ra trước cảnh
            a, b = a[-b:], 0
        n = max(0, min(len(a), len(buf) - b))
        buf[b:b + n] = a[:n]
    with wave.open(ra, 'wb') as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(buf.tobytes())


def dung(kb, ra, cty, sdt='', logo=b'', chrome='', web='', cong_cu=None, goc=GOC_GIAY, het_gio=900):
    """Dựng kịch bản kb thành video MP4 và ảnh đầu video. ra: đường dẫn gốc không đuôi (ghi ra.mp4, ra.png). Trả số giây video.
    cong_cu (cấu hình reels_cong_cu): explainer (thư mục engine explainer-video), python (Python có numpy, scipy, PIL để trộn tiếng, soát hình),
    giong (Python của bộ đọc VieNeu), doc_giong (doc-ban.py), linh_vat (thư mục ảnh linh-vat-<dáng>.jpg), ten_giong, toc; ffmpeg, node nếu
    không lấy trên PATH. Số liên hệ (sdt) và website (web) không hiện trong video: chúng nằm ở chữ bài. Lỗi gì cũng nêu LoiDung bằng chữ."""
    cc = dict(cong_cu or {})
    node = cc.get('node') or shutil.which('node') or ''
    ffmpeg = cc.get('ffmpeg') or tim_ffmpeg()
    eng, py, giong, doc, lv = (str(cc.get(k) or '') for k in ('explainer', 'python', 'giong', 'doc_giong', 'linh_vat'))
    for ten, p, tm in (('node', node, 0), ('ffmpeg', ffmpeg, 0), ('Chrome', chrome, 0), ('bộ dựng explainer-video', eng, 1), ('Python trộn tiếng', py, 0),
                       ('bộ đọc giọng', giong, 0), ('tệp doc-ban.py', doc, 0), ('thư mục ảnh linh vật', lv, 1)):
        if not p or not (os.path.isdir(p) if tm else os.path.isfile(p)):
            raise LoiDung('Máy chủ thiếu %s để dựng video (cấu hình reels_cong_cu).' % ten)
    if not logo:
        raise LoiDung('Chưa có logo của page để dựng video.')
    tam = tempfile.mkdtemp(prefix='dung-reel-')
    try:
        trang = os.path.join(tam, 'trang')
        shutil.copytree(goc, trang)
        os.makedirs(os.path.join(trang, 'anh'), exist_ok=True)
        for d in DANG_LINH_VAT:
            p = os.path.join(lv, 'linh-vat-%s.jpg' % d)
            if not os.path.isfile(p):
                raise LoiDung('Thiếu ảnh linh vật %s.' % os.path.basename(p))
            shutil.copy2(p, os.path.join(trang, 'anh'))
        tep_logo = 'anh/logo.' + ('png' if logo[:4] == b'\x89PNG' else 'jpg')
        with open(os.path.join(trang, tep_logo), 'wb') as f:
            f.write(logo)
        if os.path.splitext(os.path.basename(ffmpeg))[0].lower() != 'ffmpeg':     # engine và doc-ban.py gọi đúng tên "ffmpeg" trên PATH
            os.makedirs(os.path.join(tam, 'bin'))
            moi = os.path.join(tam, 'bin', 'ffmpeg' + os.path.splitext(ffmpeg)[1])
            try:
                os.link(ffmpeg, moi)
            except OSError:
                shutil.copy2(ffmpeg, moi)
            ffmpeg = moi
        env = dict(os.environ, PATH=os.pathsep.join([os.path.dirname(ffmpeg), os.path.dirname(node), os.environ.get('PATH', '')]),
                   CHROME_PATH=chrome, EXPLAINER_ROOT=eng, EXPLAINER_PYTHON=py, PYTHONIOENCODING='utf-8')
        # 1. giọng đọc: mỗi cảnh một đoạn, mốc từng câu là mốc thật
        doan, tm_giong = loi_doc(kb, cty), os.path.join(tam, 'giong')
        with open(os.path.join(tam, 'loi.json'), 'w', encoding='utf-8') as f:
            json.dump(doan, f, ensure_ascii=False)
        _chay([giong, '-I', '-X', 'utf8', doc, str(cc.get('ten_giong') or 'Mỹ Duyên'), os.path.join(tam, 'loi.json'), tm_giong, str(cc.get('toc') or 1.2)],
              tam, env, het_gio)
        canh = [[(a, b, c.get('hien') or [], c.get('vang') or '') for (a, b), c in zip(m, x.get('cau') or [{}] * len(m))]
                for m, x in zip(_doc_giong(tm_giong, doan), kb['canh'])]
        lich = lich_video(canh)
        _ghep_giong(tm_giong, doan, lich[3], lich[0] - 0.7, os.path.join(tam, 'voice.wav'))      # bộ trộn kéo dài 0,6 giây sau tệp giọng
        with open(os.path.join(trang, 'du-lieu.js'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(du_lieu_js(kb, lich, ten_hai_dong(cty), tep_logo))
        # 2. soát chữ mỗi 0,1 giây và readcheck của engine: chữ sát mép, chữ đè chữ, trang lỗi thì không dựng tiếp
        html = os.path.join(trang, 'index.html')
        _chay([node, os.path.join(trang, 'soat.mjs'), html, os.path.join(tam, 'soat.json')], tam, env, het_gio)
        if not re.search(r'"passed"\s*:\s*true', _chay([node, os.path.join(eng, 'core', 'render', 'readcheck.mjs'), html, '--aspect', '9:16'], tam, env, het_gio)):
            raise LoiDung('Soát chữ của engine (readcheck) chưa đạt.')
        with open(os.path.join(tam, 'soat.json'), encoding='utf-8') as f:
            su_kien = json.load(f)['events']
        with open(os.path.join(tam, 'ev.json'), 'w', encoding='utf-8') as f:
            json.dump({'duration': lich[0], 'events': su_kien}, f)
        # 3. tiếng: giọng + nhạc nền + tiếng động; hình: khung từ Chrome ẩn
        _chay([py, '-I', '-X', 'utf8', os.path.join(trang, 'tron.py'), eng, os.path.join(tam, 'ev.json'), os.path.join(tam, 'voice.wav'),
               os.path.join(tam, 'tron.wav'), NHAC_NEN.get((kb.get('nhac') or {}).get('the_loai'), 'bento_warm')], tam, env, het_gio)
        _chay([node, os.path.join(eng, 'core', 'render', 'render-video.mjs'), html, '--aspect', '9:16', '--fps', str(FPS), '--out', os.path.join(tam, 'hinh.mp4')],
              tam, env, het_gio)
        # 4. ghép, chuẩn màu bt709, đưa tiếng về -14 LUFS (đo trước, chỉnh một lần), nén cho nhẹ; ảnh đầu video ở giây 3
        m = _do_am(ffmpeg, os.path.join(tam, 'tron.wav'), tam, env, het_gio)
        _chay([ffmpeg, '-v', 'error', '-y', '-i', os.path.join(tam, 'hinh.mp4'), '-i', os.path.join(tam, 'tron.wav'), '-map', '0:v:0', '-map', '1:a:0',
               '-vf', MAU_BT709, '-c:v', 'libx264', '-preset', 'medium', '-crf', '21', '-maxrate', '3M', '-bufsize', '6M', '-pix_fmt', 'yuv420p',
               '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
               '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s:linear=true'
               % (m['input_i'], m['input_tp'], m['input_lra'], m['input_thresh'], m['target_offset']),
               '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', '-movflags', '+faststart', ra + '.mp4'], tam, env, het_gio)
        do = float(_do_am(ffmpeg, ra + '.mp4', tam, env, het_gio)['input_i'])
        if abs(do + 14) > 0.5:
            raise LoiDung('Tiếng video to %.1f LUFS, cần -14.' % do)
        _chay([ffmpeg, '-v', 'error', '-y', '-ss', '3', '-i', ra + '.mp4', '-frames:v', '1', ra + '.png'], tam, env, het_gio)
        return round(lich[0], 1)
    finally:
        shutil.rmtree(tam, ignore_errors=True)
