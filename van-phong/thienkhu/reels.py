# -*- coding: utf-8 -*-
"""Video Reel cho page Facebook (B101, chủ 14/12/2026): mọi bài page là video dọc 9:16, 15 tới 30 giây, chủ đề đổi liên tục.

- Quy tắc thuần (không đụng đĩa, mạng): chọn chủ đề và kiểu kể theo luật chống nhàm (2 kiến thức : 1 vui, không lặp chủ đề trong 10 bài gần nhất,
  không lặp kiểu kể hai bài liền, kiểu kém hai lần liền thì tạm bỏ 2 tuần; B115: màu, bối cảnh, nhân vật phụ, kiểu đùa, nhạc đổi theo từng video,
  cùng tổ hợp không lặp trong 14 ngày), lời dặn Claude viết kịch bản, đọc kịch bản Claude trả, sinh score.js
  và film.js cho dự án dựng trong van-phong/reels.
- Bộ chuyển dựng (đụng đĩa, chạy node, Chrome ẩn, ffmpeg): hàm dung() ở cuối tệp.
Kho chủ đề, kiểu kể theo tệp luật chủ đưa (reels-chu-de.md, 14/12/2026). Không có dữ kiện công ty ở đây: tên, số liên hệ truyền vào lúc dựng."""
import json
import os
import re
import shutil
import subprocess
import tempfile
import time

TUAN = 7 * 86400
GAN = 10                    # không lặp chủ đề trong chừng ấy bài gần nhất
TAM_BO = 14 * 86400         # kiểu kể kém hai lần liền: tạm bỏ chừng ấy
GAN_NGAY = 14 * 86400       # B115: cùng tổ hợp (chủ đề, kiểu kể, bối cảnh, màu, nhân vật phụ, kiểu đùa, nhạc) không lặp trong chừng ấy
GIAY_MIN, GIAY_MAX = 16, 28  # độ dài video (giây), trong khung 15-30 của luật

# kho chủ đề: (mã, loại, đề tài, vật gợi ý, bối cảnh hợp)
CHU_DE = (
    ('phan-loai', 'kien-thuc', 'phân loại phế liệu tại nhà: sắt, nhôm, đồng, inox, nhựa, giấy', ('sat', 'lon', 'dong', 'chai-nhua', 'giay'), ('phong-khach', 'san-nha')),
    ('nhan-biet-kim-loai', 'kien-thuc', 'cách nhận biết đồng và nhôm, inox có hút nam châm hay không', ('dong', 'lon', 'noi', 'nam-cham'), ('kho-xuong', 'san-nha', 'bai-phe-lieu')),
    ('dien-tu-cu', 'kien-thuc', 'đồ điện tử cũ: không tự đốt, không tự tháo pin', ('tv', 'dien-thoai', 'pin', 'quat'), ('phong-khach', 'kho-xuong')),
    ('ban-thay-vut', 'kien-thuc', 'vì sao nên bán đồ cũ thay vì vứt: môi trường, nhà gọn', ('thung', 'tv', 'quat', 'banh-xe'), ('san-nha', 'duong-pho', 'bai-phe-lieu')),
    ('cat-do-cu', 'kien-thuc', 'mẹo cất đồ cũ để không ẩm, không gỉ', ('thung', 'sat', 'noi'), ('kho-xuong', 'phong-khach')),
    ('chat-thai-nguy-hai', 'kien-thuc', 'chất thải nguy hại là gì; phòng khám, nha khoa cần hợp đồng thu gom (nói chung, không dọa)', ('thung-y-te', 'chai-thuoc'), ('phong-kham', 'mat-tien-pk')),
    ('kim-tiem', 'kien-thuc', 'kim tiêm, chai lọ y tế phải được thu gom đúng quy định (nói chung, không dọa)', ('kim-tiem', 'chai-thuoc', 'thung-y-te'), ('phong-kham', 'mat-tien-pk')),
    ('phan-loai-y-te', 'kien-thuc', 'phòng khám, nha khoa phân loại chất thải y tế: thùng riêng, hộp vật sắc nhọn, thu gom định kỳ (nói chung, không dọa)', ('thung-y-te', 'kim-tiem', 'chai-thuoc'), ('phong-kham', 'mat-tien-pk')),
    ('don-kho-xuong', 'kien-thuc', 'dọn kho xưởng hay công trình: nên gọi thu gom tận nơi', ('sat', 'ong', 'thung', 'banh-xe'), ('kho-xuong', 'cong-trinh', 'bai-phe-lieu')),
    ('pin-ac-quy', 'kien-thuc', 'pin và ắc quy cũ: để riêng, không bỏ chung rác', ('pin', 'ac-quy'), ('phong-khach', 'duong-pho')),
    ('tieu-huy-ho-so', 'kien-thuc', 'hồ sơ, giấy tờ hết hạn: không vứt chung rác, không tự đốt; tiêu hủy đúng cách để giữ kín thông tin', ('giay', 'thung'), ('kho-xuong', 'phong-khach')),
    ('giay-carton', 'kien-thuc', 'giấy và thùng carton: xếp phẳng cho gọn', ('giay', 'thung'), ('phong-khach', 'kho-xuong')),
    ('do-cu-biet-noi', 'vui', 'đồ cũ trong nhà biết nói, kể khổ vì bị bỏ xó', ('quat', 'tv', 'noi', 'banh-xe'), ('phong-khach', 'kho-xuong')),
    ('doi-tra-sua', 'vui', 'Scrapoo đổi đồ cũ lấy trà sữa', ('tra-sua', 'lon', 'chai-nhua', 'thung'), ('duong-pho', 'san-nha')),
    ('thi-do-cu', 'vui', 'thi xem nhà ai nhiều đồ cũ nhất', ('tv', 'thung', 'quat', 'banh-xe', 'noi'), ('san-nha', 'duong-pho')),
    ('me-thay-goc-sach', 'vui', 'phản ứng của mẹ khi thấy góc nhà sạch bong', ('thung', 'quat', 'tv'), ('phong-khach',)),
    ('tet-don-nha', 'vui', 'dọn nhà đón Tết, đồ cũ đi đâu', ('thung', 'tv', 'quat', 'giay'), ('phong-khach', 'san-nha')),
    ('de-mai', 'vui', '"Để mai..." mà đồ cũ cứ chất cao (đã làm, chỉ quay lại khi hết đề tài)', ('tv', 'thung', 'banh-xe', 'noi'), ('phong-khach',)),
)
DA_LAM = {'de-mai'}
# B102 (chủ 14/12/2026): mỗi tuần một video kiến thức về chất thải y tế để kéo khách phòng khám, nha khoa; xoay trong các đề tài này
Y_TE = ('chat-thai-nguy-hai', 'kim-tiem', 'phan-loai-y-te')
VAT = ('tv', 'thung', 'banh-xe', 'noi', 'lon', 'ong', 'quat', 'pin', 'ac-quy', 'giay', 'chai-nhua', 'dong', 'sat', 'nam-cham', 'dien-thoai',
       'kim-tiem', 'chai-thuoc', 'thung-y-te', 'tra-sua')

# cảnh: số ô nhịp và các phách có sự kiện (âm thanh và hình cùng lúc) tính từ đầu cảnh
CANH = {'hook': (2, (0,)), 'chong': (5, (1, 7, 13)), 'am': (1, (0,)), 'noi': (2, (0,)), 'buoc': (2, (0, 1)), 'chon': (3, (0, 1, 2, 8, 9, 10)),
        'dap_an': (2, (0, 1)), 'sai': (2, (0, 2)), 'dung': (2, (0, 2)), 'truoc': (2, (0,)), 'sau': (2, (0, 1)), 'gio': (2, (0,)), 'ket': (2, (0, 1, 2))}
# kiểu kể: tên, các cảnh, các ô Claude điền cho từng cảnh (mỗi ô một dict trong "canh")
KIEU = {
    'hai-lap-3': ('Hài lặp 3 lần, lần sau to hơn', ('hook', 'chong', 'am', 'noi', 'ket'),
                  ({'thoai', 'vat'},) * 3 + ({'thoai'},)),
    'truoc-sau': ('Trước / sau', ('hook', 'truoc', 'sau', 'noi', 'ket'), ({'chu', 'thoai', 'vat'}, {'chu', 'thoai'}, {'thoai'})),
    'meo-3-buoc': ('Mẹo nhanh 3 bước', ('hook', 'buoc', 'buoc', 'buoc', 'ket'), ({'chu', 'vat'},) * 3),
    'do-vui': ('Đố vui, đáp án ở cuối', ('hook', 'chon', 'dap_an', 'ket'), ({'chu', 'vat'},) * 3 + ({'chu'},)),
    'hieu-lam': ('Hiểu lầm và sự thật', ('hook', 'sai', 'dung', 'noi', 'ket'), ({'chu'}, {'chu'}, {'thoai'})),
    'mot-ngay': ('Một ngày của Scrapoo', ('hook', 'gio', 'gio', 'gio', 'ket'), ({'gio', 'chu', 'vat'},) * 3),
    'theo-mua': ('Theo mùa', ('hook', 'noi', 'buoc', 'buoc', 'ket'), ({'thoai'}, {'chu', 'vat'}, {'chu', 'vat'})),
}
DAI = {'hook': 60, 'thoai': 44, 'chu': 70, 'tieu_de': 80, 'chu_bai': 300, 'ket': 40}
MUA = {1: 'tet', 2: 'tet', 8: 'tuu-truong', 9: 'mua-bao', 10: 'mua-bao', 11: 'mua-bao', 12: 'don-nha'}
TEN_MUA = {'tet': 'Tết', 'tuu-truong': 'tựu trường', 'mua-bao': 'mùa mưa bão', 'don-nha': 'dọn nhà cuối năm'}
# bảng màu: nền trên, nền dưới, màu nhấn, màu đậm, thẻ. B115: màu mực in giấy của kiểu Lemo Mid-century Cartoon (lemo/toon.js PAL)
BANG_MAU = {'kem-xanh': ('#F4EAD5', '#CBD08E', '#3E8C4A', '#2C6B39', '#FBF6EA'), 'troi-xanh': ('#E3ECF3', '#B5C8DE', '#5B789E', '#3B4766', '#FBF6EA'),
            'cam-chieu': ('#F6E2D0', '#F0917A', '#E4613F', '#B8452B', '#FBF6EA'), 'bac-ha': ('#E4F1EC', '#8ACFC6', '#3FA7A0', '#1B5753', '#FBF6EA'),
            'tim-nhat': ('#EDE4F0', '#C9B6D6', '#8E79A3', '#6E4A6B', '#FBF6EA'), 'vang-nang': ('#F7EBC8', '#F3D37F', '#E8B43A', '#7B4B2E', '#FBF6EA')}
PHONG_CACH = 'lemo-mid-century'      # B115: kiểu vẽ của thu-vien.js, ghi vào kịch bản để biết video dựng bằng bộ nào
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
# cải tiến hình mở dần, mỗi tuần một bậc (nhật ký ghi tuần nào mở bậc nào). Thêm bậc mới: viết trong thu-vien.js, ghi một dòng ở đây.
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


# ---------- lời dặn và đọc kịch bản ----------
MO_TA_O = {'thoai': 'câu thoại trong bong bóng, tối đa %d ký tự' % DAI['thoai'], 'chu': 'dòng chữ trên màn, tối đa %d ký tự' % DAI['chu'],
           'vat': 'một vật để vẽ, chọn đúng một mã trong danh sách vật', 'gio': 'giờ trong ngày dạng 7:00'}
Y_O = {'hai-lap-3': ('Ô 1-3: nhân vật phụ viện cớ, mỗi lần một câu (lần sau gấp hơn), kèm vật bị vứt thêm vào đống. Ô 4: Scrapoo nói giải pháp.'),
       'truoc-sau': 'Ô 1: cảnh TRƯỚC (bừa bộn), nhân vật phụ than. Ô 2: cảnh SAU (gọn gàng), Scrapoo nói. Ô 3: Scrapoo chốt một mẹo.',
       'meo-3-buoc': 'Ba ô là ba bước làm, mỗi bước một vật minh họa.',
       'do-vui': 'Ô 1-3: ba lựa chọn A, B, C (chữ ngắn, mỗi lựa chọn một vật). Ô 4: chữ giải thích đáp án. Thêm khoá "dap_an": 0, 1 hay 2.',
       'hieu-lam': 'Ô 1: điều nhiều người hiểu lầm. Ô 2: sự thật. Ô 3: Scrapoo chốt một câu.',
       'mot-ngay': 'Ba ô là ba lúc trong một ngày làm việc của Scrapoo (minh họa, không giả là việc thật của công ty nào).',
       'theo-mua': 'Ô 1: Scrapoo nói về dịp %s. Ô 2-3: hai mẹo cho dịp đó.'}


def loi_dan_reel(luot, su_that, gan_day=(), sua=None):
    """Lời dặn MỘT lượt Claude viết kịch bản video. su_that: hồ sơ page và bài cũ (dữ kiện được phép); gan_day: tiêu đề bài gần đây để né trùng."""
    ten, _, o = KIEU[luot['kieu']]
    y = Y_O[luot['kieu']] % TEN_MUA.get(luot.get('mua'), 'theo mùa') if '%s' in Y_O[luot['kieu']] else Y_O[luot['kieu']]
    mau = {'chu_de': luot['chu_de'], 'kieu': luot['kieu'], 'tieu_de': '...', 'chu_bai': '...', 'hook': '...',
           'canh': [{k: '...' for k in sorted(x)} for x in o], 'ket': '...'}
    if luot['kieu'] == 'do-vui':
        mau['dap_an'] = 1
    return ('Bạn viết kịch bản cho MỘT video Reel 9:16 dài chừng 20 giây trên page Facebook của một công ty thu mua phế liệu, xử lý chất thải.\n'
            'Linh vật là Scrapoo (tròn, vàng, đội mũ xanh). Video không có giọng đọc: chỉ có nhạc, tiếng động và bong bóng thoại, chữ trên màn.\n\n'
            'Đề tài: %s (loại: %s).\nKiểu kể: %s. %s%s\n%s%s\n'
            'Danh sách vật được vẽ: %s. Vật gợi ý cho đề tài: %s.\n\n'
            'Luật:\n'
            '- "hook" là câu mở đầu hiện ngay giây đầu: câu hỏi, điều bất ngờ hay hình ảnh gây tò mò, tối đa %d ký tự. Không mở bằng tên công ty.\n'
            '- Tiếng Việt có dấu, lời thường, vui, ngắn. Mỗi câu phải đọc kịp trong 2 giây.\n'
            '- Không ghi giá, số tiền, giấy phép, chứng nhận, địa chỉ, số điện thoại, tên người thật. Không cam kết, không "rẻ nhất", "số 1".\n'
            '- Chỉ nói điều chung, đúng, có trong hiểu biết phổ thông hay trong dữ kiện dưới đây. Không bịa số liệu.\n'
            '- "tieu_de": tiêu đề bài, tối đa %d ký tự, có thể có 1 biểu tượng cảm xúc. "chu_bai": 1-2 câu cho phần chữ của bài, tối đa %d ký tự.\n'
            '- "ket": câu chốt trên thẻ cuối, tối đa %d ký tự (máy chủ tự thêm số liên hệ).\n'
            '- Không trùng ý với các bài gần đây: %s\n\n'
            '=== DỮ KIỆN ĐƯỢC PHÉP DÙNG ===\n%s\n\n'
            '%s'
            'Chỉ trả về đúng một khối JSON theo mẫu, không giải thích:\n%s'
            % (luot['de_tai'], 'kiến thức' if luot['loai'] == 'kien-thuc' else 'vui', ten, y,
               ' Kiểu kể này đang được xem nhiều: giữ nhịp kể, đổi tình huống và câu mở đầu cho mới.' if luot.get('bien_the') else '',
               ('Kiểu đùa cho thoại và chữ: %s.\n' % CAU_DUA[luot['cau_dua']]) if luot.get('cau_dua') in CAU_DUA else '',
               '\n'.join('- %s: %s' % (k, MO_TA_O[k]) for k in ('thoai', 'chu', 'vat', 'gio')), ', '.join(VAT), ', '.join(luot.get('vat_goi_y') or []),
               DAI['hook'], DAI['tieu_de'], DAI['chu_bai'], DAI['ket'], '; '.join(gan_day) or '(chưa có)', (su_that or '')[:6000],
               ('=== YÊU CẦU CỦA CHỦ ===\n%s\n\n=== KỊCH BẢN CŨ ===\n%s\n\n' % (sua[1], json.dumps(sua[0], ensure_ascii=False)[:3000])) if sua else '',
               json.dumps(mau, ensure_ascii=False, indent=1)))


def _chu(x, k):
    s = re.sub(r'\s+', ' ', str(x or '')).strip()
    if not s:
        raise ValueError('thiếu "%s"' % k)
    if len(s) > DAI.get(k, 70):
        raise ValueError('"%s" dài quá %d ký tự' % (k, DAI.get(k, 70)))
    return s


def doc_kich_ban(chu, luot):
    """Kịch bản Claude trả, đối chiếu với khung của kiểu kể. Trả (kịch bản đủ để dựng, '') hay (None, lý do)."""
    m = re.search(r'\{[\s\S]*\}', chu or '')
    try:
        j = json.loads(m.group(0)) if m else None
        if not isinstance(j, dict):
            raise ValueError('không có JSON')
        o = KIEU[luot['kieu']][2]
        canh = j.get('canh')
        if not isinstance(canh, list) or len(canh) != len(o):
            raise ValueError('cần đúng %d ô trong "canh"' % len(o))
        ra = []
        for i, (x, can) in enumerate(zip(canh, o)):
            if not isinstance(x, dict):
                raise ValueError('ô %d không đúng dạng' % (i + 1))
            d = {}
            for k in sorted(can):
                if k == 'vat':
                    v = str(x.get('vat') or '').strip()
                    d['vat'] = v if v in VAT else (luot.get('vat_goi_y') or ['thung'])[i % len(luot.get('vat_goi_y') or ['thung'])]
                elif k == 'gio':
                    if not re.fullmatch(r'\d{1,2}:\d{2}', str(x.get('gio') or '').strip()):
                        raise ValueError('ô %d: giờ phải dạng 7:00' % (i + 1))
                    d['gio'] = str(x['gio']).strip()
                else:
                    d[k] = _chu(x.get(k), k)
            ra.append(d)
        kb = dict(luot, tieu_de=_chu(j.get('tieu_de'), 'tieu_de'), chu_bai=_chu(j.get('chu_bai'), 'chu_bai'), hook=_chu(j.get('hook'), 'hook'),
                  ket=_chu(j.get('ket'), 'ket'), canh=ra, phong_cach=PHONG_CACH)
        if luot['kieu'] == 'do-vui':
            if j.get('dap_an') not in (0, 1, 2):
                raise ValueError('"dap_an" phải là 0, 1 hay 2')
            kb['dap_an'] = j['dap_an']
        kb.pop('vat_goi_y', None)
        return kb, ''
    except (ValueError, TypeError, KeyError) as e:
        return None, 'Kịch bản chưa dùng được: %s.' % e


def chu_tren_man(kb):
    """Mọi chữ sẽ hiện trong video (cho cổng kiểm)."""
    return '\n'.join([kb.get('hook', ''), kb.get('ket', '')] + [x.get(k, '') for x in kb.get('canh') or [] for k in ('chu', 'thoai')])


def so_dep(sdt):
    """0876789252 thành 087.678.9252; không đủ 10 chữ số thì chuỗi rỗng."""
    s = re.sub(r'\D', '', sdt or '')
    s = '0' + s[2:] if s.startswith('84') and len(s) == 11 else s
    return '%s.%s.%s' % (s[:3], s[3:6], s[6:]) if len(s) == 10 else ''


def chu_bai(kb, sdt):
    """Phần chữ của bài Reel: tiêu đề, 1-2 câu, dòng liên hệ (chỉ số điện thoại và Zalo, luật chủ)."""
    so = so_dep(sdt)
    lh = ('📞 %s · Zalo: zalo.me/%s' % (so, so.replace('.', ''))) if so else ''
    return '\n\n'.join(x for x in (kb['tieu_de'], kb['chu_bai'], lh) if x)


def ten_mien(web):
    """https://www.vi-du.vn/ thành vi-du.vn cho thẻ cuối video (B119). Chuỗi không phải tên miền thì rỗng."""
    m = re.match(r'(?:https?://)?(?:www\.)?([a-z0-9-]+(?:\.[a-z0-9-]+)+)(?::\d+)?(?:[/?#]\S*)?$', str(web or '').strip().lower())
    return m.group(1) if m else ''


# ---------- B119: chủ đề từ từ khoá SEO, số liệu theo ngày, bộ hiệu ứng ----------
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


def bo_hieu_ung(nk):
    """Bộ hiệu ứng đang dùng: phiên bản (bậc cải tiến cao nhất đã mở, đếm từ 1), dòng mô tả, lúc mở, số bậc làm sẵn còn lại."""
    ct = [x for x in nk.get('cai_tien') or [] if isinstance(x.get('cap'), int) and 0 <= x['cap'] < len(CAI_TIEN)]
    x = max(ct, key=lambda x: x['cap']) if ct else {'cap': 0, 'luc': None}
    return {'phien_ban': x['cap'] + 1, 'cap': x['cap'], 'mo_ta': CAI_TIEN[x['cap']], 'luc': x.get('luc'), 'con': len(CAI_TIEN) - 1 - x['cap']}


# ---------- sinh score.js và film.js ----------
def dong_thoi_gian(kb):
    """Các cảnh theo thứ tự với ô nhịp bắt đầu, kết thúc, phách sự kiện và dữ liệu của cảnh; tổng số ô nhịp; nhịp độ (bpm) đã kẹp cho video
    dài GIAY_MIN tới GIAY_MAX giây."""
    _, loai, o = KIEU[kb['kieu']]
    canh, bar, i = [], 0, 0
    for c in loai:
        so_o, nhip = CANH[c]
        d = {'loai': c, 'bar0': bar, 'bar1': bar + so_o, 'nhip': list(nhip)}
        if c == 'hook':
            d['chu'] = kb['hook']
        elif c == 'ket':
            d['chu'] = kb['ket']
        elif c == 'chong':
            d['thoai'], d['vat'] = [x['thoai'] for x in kb['canh'][:3]], [x['vat'] for x in kb['canh'][:3]]
            i = 3
        elif c == 'chon':
            d['lua'] = [{'chu': x['chu'], 'vat': x['vat']} for x in kb['canh'][:3]]
            i = 3
        elif c == 'dap_an':
            d['lua'], d['dap_an'], d['chu'] = [{'chu': x['chu'], 'vat': x['vat']} for x in kb['canh'][:3]], kb.get('dap_an', 0), kb['canh'][3]['chu']
            i = 4
        elif c != 'am':
            d.update(kb['canh'][i])
            i += 1
        if c == 'buoc':
            d['so'] = sum(1 for x in canh if x['loai'] == 'buoc') + 1
        canh.append(d)
        bar += so_o
    beat = 4 * bar
    bpm = max(beat * 60.0 / GIAY_MAX, min(beat * 60.0 / GIAY_MIN, float(kb['nhac']['tempo'])))
    return canh, bar, round(bpm, 2)


def _js(x):
    return json.dumps(x, ensure_ascii=False).replace('</', '<\\/')


def sinh_score(kb, cty, sdt, web=''):
    """score.js: dòng thời gian của video (engine đọc FPS, DURATION, clock; film.js và song.js đọc KB, CANH, SFX)."""
    canh, bars, bpm = dong_thoi_gian(kb)
    vong = VONG_HOP_AM[kb['nhac'].get('hop_am', 0) % len(VONG_HOP_AM)]
    rows = [[b, 0, 4, vong[b % 4]] for b in range(bars + 1)]
    xem = {'cty': cty, 'so': so_dep(sdt), 'web': ten_mien(web), 'mau': BANG_MAU[kb['bang_mau']]}
    return ('// Sinh tự động từ kịch bản JSON (B101, thienkhu/reels.py). Không sửa tay.\n'
            '(function () {\n'
            '  const node = typeof require !== \'undefined\';\n'
            '  const U = node ? require(\'./engine/util\') : globalThis.U;\n'
            '  const MU = node ? require(\'./engine/music\') : globalThis.MUSIC;\n'
            '  const { m, makeClock, makeChords, placeBar } = MU;\n'
            '  const FPS = 30, FORMAT = \'9:16\', STYLE = \'flat\';\n'
            '  const [W, H] = U.formatSize(FORMAT);\n'
            '  const SAFE = U.safeArea(W, H);\n'
            '  const KB = %s;\n'
            '  const XEM = %s;\n'
            '  const clock = makeClock({ bpm: %s, offset: 0.25 });\n'
            '  const { T, BEAT } = clock;\n'
            '  const CANH = %s.map((c) => Object.assign(c, { t0: T(c.bar0), t1: T(c.bar1), nhip: c.nhip.map((b) => T(c.bar0, b)) }));\n'
            '  const DURATION = T(%d) + 0.4;\n'
            '  const HOP = %s;\n'
            '  const { chords, chordAt } = makeChords(clock, Object.fromEntries(Object.entries(HOP).map(([k, v]) => [k, { notes: v[0], bass: v[1] }])), %s);\n'
            '  const hook = %s;\n'
            '  const SFX = [];\n'
            '  for (const c of CANH) c.nhip.forEach((t, i) => SFX.push({ t, k: c.loai, i }));\n'
            '  const S = Object.fromEntries(CANH.map((c, i) => [c.loai + i, [c.t0, c.t1]]));\n'
            '  const markers = Object.fromEntries(CANH.map((c, i) => [c.loai + i, c.t0]));\n'
            '  const SCORE = { FPS, FORMAT, STYLE, W, H, SAFE, DURATION, clock, T, BEAT, S, m, placeBar, chords, chordAt, KB, XEM, CANH, SFX, hook, markers, lines: [], subtitles: [] };\n'
            '  if (node) module.exports = SCORE; else globalThis.SCORE = SCORE;\n'
            '})();\n'
            % (_js(kb), _js(xem), bpm, _js(canh), bars, _js({k: list(v) for k, v in HOP_AM.items()}), _js(rows), _js([list(x) for x in GIAI[kb['nhac'].get('giai', 0) % len(GIAI)]])))


CHUYEN = ('whip', 'wipe', 'paper', 'zoom', 'push', 'fade', 'dip')   # không dùng 'iris': giữa chuyển cảnh có khung đen trọn màn. B104: hoà dần, nhúng màu


def sinh_film(kb):
    """film.js: danh sách cảnh (cảnh nào vẽ bằng hàm nào trong thu-vien.js, chuyển cảnh, máy quay) rồi gọi Studio.film."""
    canh, _, _ = dong_thoi_gian(kb)
    cap = int(kb.get('cap') or 0)
    dong = []
    for i, c in enumerate(canh):
        vao = '' if i == 0 else ('flash' if c['loai'] in ('am', 'dap_an') else CHUYEN[(i + len(kb['chu_de'])) % len(CHUYEN)] if cap >= 2 else 'whip')
        vao = "{ type: 'dip', color: '%s' }" % BANG_MAU[kb['bang_mau']][1] if vao == 'dip' else "'%s'" % vao if vao else ''      # nhúng qua màu nhạt của bảng màu, không qua đen
        cam = 'Shots.push(1, 1.08)' if c['loai'] == 'hook' and cap >= 1 else 'Shots.shake(30, S.CANH[%d].t0, 5)' % i if c['loai'] == 'am' else ''
        dong.append('    { at: S.CANH[%d].t0, draw: (ctx, t) => R.canh.%s(ctx, t, S.CANH[%d])%s%s },'
                    % (i, c['loai'], i, ', in: ' + vao if vao else '', ', cam: ' + cam if cam else ''))
    return ('// Sinh tự động từ kịch bản JSON (B101, thienkhu/reels.py). Không sửa tay. Hàm vẽ cảnh nằm trong thu-vien.js.\n'
            '(function () {\n'
            '  const S = globalThis.SCORE, Shots = globalThis.Shots, Studio = globalThis.Studio, R = globalThis.REEL;\n'
            '  const film = Shots.film([\n%s\n  ]);\n'
            '  Studio.film({\n'
            '    post: { vignette: 0, grain: 0, paper: 0 },\n'      # B115: hạt giấy do thu-vien.js phủ (paperFinish của kiểu Lemo)
            '    fadeOut: 0.3,\n'
            '    init: R.init,\n'
            '    draw(ctx, t) { film(ctx, t); R.nhan(ctx); },\n'
            '  });\n'
            '})();\n' % '\n'.join(dong))


def dung_duoc(kb):
    """Kịch bản có dựng lại được bằng bộ này không (B115: video làm tay theo kiểu Lemo có kịch bản khác khung, dựng lại là hỏng)."""
    try:
        sinh_score(kb, '', '')
        sinh_film(kb)
        return True
    except (KeyError, TypeError, IndexError, ValueError, AttributeError):
        return False


# ---------- dựng (đụng đĩa, chạy chương trình ngoài) ----------
GOC_MAU = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'reels')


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
    if p.returncode != 0:
        cuoi = ra.decode('utf-8', 'replace').strip().splitlines()[-1:] or ['']
        raise LoiDung('%s dừng với mã %d: %s' % (' '.join(os.path.basename(x) for x in lenh[:3]), p.returncode, cuoi[0][:200]))


def dung(kb, ra, cty, sdt, logo=b'', chrome='', node='', ffmpeg='', goc=GOC_MAU, luong=4, het_gio=900, web=''):
    """Dựng kịch bản kb thành video MP4 và ảnh đầu video. ra: đường dẫn gốc không đuôi (ghi ra.mp4, ra.png). Trả số giây video.
    Lỗi gì cũng nêu LoiDung với lý do bằng chữ."""
    node = node or shutil.which('node') or ''
    ffmpeg = ffmpeg or tim_ffmpeg()
    for ten, p in (('node', node), ('Chrome', chrome), ('ffmpeg', ffmpeg)):
        if not p or not os.path.isfile(p):
            raise LoiDung('Máy chủ thiếu %s để dựng video.' % ten)
    tam = tempfile.mkdtemp(prefix='dung-reel-')
    try:
        for x in ('engine', 'assets', 'lemo'):
            shutil.copytree(os.path.join(goc, x), os.path.join(tam, x))
        for x in ('index.html', 'song.js', 'thu-vien.js', 'dung.js'):
            shutil.copy2(os.path.join(goc, x), tam)
        if logo:
            with open(os.path.join(tam, 'assets', 'logo.png'), 'wb') as f:
                f.write(logo)
        with open(os.path.join(tam, 'score.js'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(sinh_score(kb, cty, sdt, web))
        with open(os.path.join(tam, 'film.js'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(sinh_film(kb))
        env = dict(os.environ, FFMPEG_PATH=ffmpeg, FFMPEG=ffmpeg, CHROME_PATH=chrome, PATH=os.path.dirname(ffmpeg) + os.pathsep + os.environ.get('PATH', ''))
        _chay([node, 'song.js'], tam, env, het_gio)
        _chay([node, 'dung.js', 'video', str(luong)], tam, env, het_gio)
        _chay([node, 'dung.js', 'mux', 'reel'], tam, env, het_gio)
        goc_mp4 = os.path.join(tam, 'out', 'reel.mp4')
        # nén lại cho nhẹ (Facebook tự nén lần nữa); ảnh đầu video lấy ở giây 3 (câu mở đầu đã hiện đủ)
        _chay([ffmpeg, '-v', 'error', '-y', '-i', goc_mp4, '-c:v', 'libx264', '-preset', 'medium', '-crf', '23', '-pix_fmt', 'yuv420p',
               '-movflags', '+faststart', '-c:a', 'aac', '-b:a', '160k', ra + '.mp4'], tam, env, het_gio)
        _chay([ffmpeg, '-v', 'error', '-y', '-ss', '3', '-i', ra + '.mp4', '-frames:v', '1', ra + '.png'], tam, env, het_gio)
        canh, bars, bpm = dong_thoi_gian(kb)
        return round(0.25 + bars * 4 * 60.0 / bpm + 0.4, 1)
    finally:
        shutil.rmtree(tam, ignore_errors=True)
