# -*- coding: utf-8 -*-
"""Đo bộ đề xuất người nhận việc của phòng Giao Việc (B73): tỉ lệ đúng loại việc, đúng người, và tỉ lệ máy nói "không biết".

    python cong-cu/do-de-xuat.py                 in số của cả bộ, phần dùng để sửa luật và phần giữ riêng; liệt kê câu sai của phần sửa
    python cong-cu/do-de-xuat.py --liet-ke-giu   liệt kê cả câu sai của phần giữ riêng (chỉ xem khi đã sửa luật xong)
    python cong-cu/do-de-xuat.py --so-do <tệp>   đo với sơ đồ người khác (mặc định: van-phong/so-do-nguoi.mau.json)

Bộ thử cong-cu/do-de-xuat/bo-thu.json: 150 câu giao việc kiểu người thật gõ (không dấu, viết tắt, sai chính tả, thông tin thừa, một câu
hai loại việc, câu không thuộc loại nào), do một người viết KHÔNG đọc mã luật; mỗi câu có đáp án: loai (các loại việc đúng, [] là không
thuộc loại nào) và nguoi (các người nhận đúng, người hợp nhất đứng đầu; [] là máy nên để người giao tự chọn).

Mỗi câu chạy qua đúng hai hàm máy chủ đang gọi khi người giao bấm Xem đề xuất (may_chu/giao_nguoi._doc_hieu): gn.doc_hieu rồi gn.chon.
Điều kiện đo: sổ việc trống (ngày đầu, chưa có lịch sử ai làm gì cho khách nào), mọi người trong sơ đồ đều có bàn đang mở, người giao là
Nhân viên A. Không gọi trợ lý AI: chỉ đo luật. Vì sổ trống, hai người cùng làm được một loại việc là ngang nhau nên máy hỏi lại thay vì
tự chọn; số "không biết" ở đây là mức cao nhất, có lịch sử thì giảm.

Phần giữ riêng: câu có id chia hết cho 3 và lớn hơn 14 (46 câu; 14 câu đầu người sửa luật đã nhìn thấy lúc xem thử tệp nên không tính là
giữ riêng). Không xem câu sai của phần này và không dùng nó để sửa luật; nó chỉ để báo số sau khi sửa."""
import argparse
import json
import os
import sys

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, 'van-phong'))
from thienkhu import giao_nguoi as gn  # noqa: E402

BO_THU = os.path.join(GOC, 'cong-cu', 'do-de-xuat', 'bo-thu.json')
SO_DO = os.path.join(GOC, 'van-phong', 'so-do-nguoi.mau.json')
NGUOI_GIAO = 'Nhân viên A'
NOW = 1765400000          # cố định (10/12/2026): "mai", "thứ 6" không làm số đổi theo ngày chạy


def giu_rieng(x):
    return x['id'] % 3 == 0 and x['id'] > 14


def so_do(duong=SO_DO):
    with open(duong, encoding='utf-8-sig') as f:
        sd = gn.doc_so_do(json.load(f))
    for i, p in enumerate(sd['nguoi']):
        p['ban'] = p['ban'] or ['ban-do-%d' % i]         # ai cũng có bàn đang mở: đo luật, không đo ai vắng
    return sd


def mot(sd, cau):
    """Một câu qua doc_hieu rồi chon, như máy chủ làm. Trả {'loai', 'chon' (người máy tự chọn, '' là hỏi lại), 'ds' (danh sách đề xuất)}."""
    so = gn.so_moi()
    doc = gn.doc_hieu(sd, so, cau, NOW)
    dx = gn.chon(sd, so, doc['khach'], doc['loai'], NGUOI_GIAO, {b: NOW for p in sd['nguoi'] for b in p['ban']}, NOW,
                 goi_ten=doc['goi_ten'], chac=doc['ro'])
    return {'loai': doc['loai'], 'chon': dx['chon'], 'ds': [u['ten'] for u in dx['ung_vien']]}


def cham(x, r):
    """Chấm một câu. None là câu không tính vào phép đo đó (câu không có người đúng thì không chấm đúng người)."""
    co = bool(x['nguoi'])
    return {'loai': r['loai'] in x['loai'] if x['loai'] else not r['loai'],          # câu hai loại: máy ra loại nào trong hai cũng tính đúng
            'dau': (bool(r['ds']) and r['ds'][0] in x['nguoi']) if co else None,       # người đứng đầu danh sách đề xuất là một người đúng
            'trong': (x['nguoi'][0] in r['ds']) if co else None,                       # người hợp nhất có trong danh sách đề xuất
            'khong_biet': not r['chon'],                                               # máy không tự chọn ai, hỏi lại người giao
            'chon_sai': bool(r['chon']) and r['chon'] not in x['nguoi']}               # máy tự chọn một người không đúng: lỗi nặng nhất


def do(bo, sd):
    return [(x, r, cham(x, r)) for x in bo for r in [mot(sd, x['cau'])]]


def _ti_le(kq, k):
    ds = [c[k] for _, _, c in kq if c[k] is not None]
    return (sum(ds), len(ds))


NHAN = (('loai', 'Đúng loại việc'), ('dau', 'Người đầu danh sách là người đúng'), ('trong', 'Người hợp nhất có trong danh sách đề xuất'),
        ('khong_biet', 'Máy nói không biết (không tự chọn ai)'), ('chon_sai', 'Máy tự chọn SAI người'))


def in_so(ten, kq):
    print('\n%s: %d câu' % (ten, len(kq)))
    for k, nhan in NHAN:
        a, n = _ti_le(kq, k)
        print('  %-44s %3d/%-3d = %5.1f%%' % (nhan, a, n, 100.0 * a / n if n else 0))


def in_theo_kieu(kq):
    print('\nĐúng loại việc theo kiểu câu (cả bộ):')
    for kieu in sorted({k for x, _, _ in kq for k in x['kieu']}):
        ds = [c['loai'] for x, _, c in kq if kieu in x['kieu']]
        print('  %-14s %3d/%-3d = %5.1f%%' % (kieu, sum(ds), len(ds), 100.0 * sum(ds) / len(ds)))


def in_sai(kq):
    for x, r, c in kq:
        loi = [n for k, n, sai in (('loai', 'sai loại', False), ('dau', 'sai người đầu', False), ('trong', 'thiếu người đúng', False),
                                   ('chon_sai', 'TỰ CHỌN SAI', True)) if c[k] is sai]
        if loi:
            print('  #%-3d %s\n       đáp án: %s / %s   máy: %s / chọn %s / đề xuất %s   [%s]' % (
                x['id'], x['cau'], ', '.join(x['loai']) or 'không loại', ', '.join(x['nguoi']) or 'không ai', r['loai'] or 'không rõ',
                r['chon'] or 'không', ', '.join(r['ds']) or 'không ai', '; '.join(loi)))


def main():
    ap = argparse.ArgumentParser(description='Đo bộ đề xuất người nhận việc.')
    ap.add_argument('--so-do', default=SO_DO)
    ap.add_argument('--liet-ke-giu', action='store_true', help='liệt kê cả câu sai của phần giữ riêng')
    a = ap.parse_args()
    with open(BO_THU, encoding='utf-8') as f:
        bo = json.load(f)
    kq = do(bo, so_do(a.so_do))
    sua, giu = [k for k in kq if not giu_rieng(k[0])], [k for k in kq if giu_rieng(k[0])]
    in_so('Cả bộ', kq)
    in_so('Phần dùng để sửa luật', sua)
    in_so('Phần giữ riêng', giu)
    in_theo_kieu(kq)
    print('\nCâu sai của phần dùng để sửa luật:')
    in_sai(sua)
    if a.liet_ke_giu:
        print('\nCâu sai của phần giữ riêng:')
        in_sai(giu)
    return 0


if __name__ == '__main__':
    sys.exit(main())
