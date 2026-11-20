# -*- coding: utf-8 -*-
"""Khuôn thư mục Drive của công ty (bản 60): host chỉ nhắc, không bao giờ di chuyển, đổi tên hay xoá file của nhân sự.

Khuôn:
    01_LamViec_NhanSu/<bàn>/1_DangLam | 2_ChoDuyet | 3_DaXong      (3_DaXong là việc đã xong, KHÔNG phải đã duyệt)
    02_BaoCao_DaDuyet/HopDong | BaoGia | HoaDon | BaoCao | Khac     (chỉ ở đây mới là bản đã duyệt)

Đầu vào là bảng mã Drive của lượt kéo gần nhất (phòng Tài Liệu Drive ghi _ma.json: mã file -> [thư mục ở kho, đường dẫn trong đó]).
Mốc thời gian không lấy từ tên hay giờ sửa của file (Drive không đổi giờ sửa khi kéo file sang ngăn khác): host ghi lúc lượt kéo ĐẦU TIÊN thấy
mã file ở một chỗ. Theo mã nên đổi tên file không mất mốc; kéo file ra khỏi ngăn rồi vào lại thì tính lại từ đầu.
"""
import re

LAM, DUYET = '01_LamViec_NhanSu', '02_BaoCao_DaDuyet'
NGAN = ('1_DangLam', '2_ChoDuyet', '3_DaXong')
NHOM = ('HopDong', 'BaoGia', 'HoaDon', 'BaoCao', 'Khac')
CHO, HAN_CHO = '2_ChoDuyet', 3 * 86400
TEN = re.compile(r'^[^_\s][^_]*(_[^_]+)+_\d{4}-\d{2}-\d{2}')   # Loai_DoiTac_Ngay, cho thêm phần ở giữa: HD_KhachA_2026-11-20.docx, HD_KhachA_PL01_2026-11-20.docx
MAU_TEN = 'Loai_DoiTac_Ngay, ví dụ HD_KhachA_2026-11-20'


def _gon(s):
    return re.sub(r'[^0-9a-z]', '', str(s).lower())


def la_lam(dich):
    return _gon(dich).endswith(_gon(LAM))


def la_duyet(dich):
    return _gon(dich).endswith(_gon(DUYET))


def quet(ma, cu, now):
    """ma: {mã: [thư mục ở kho, đường dẫn]}; cu: sổ lần trước {'thay': {mã: [chỗ, lúc thấy lần đầu ở chỗ đó]}}.
    Trả về (sổ mới, [vấn đề]); mỗi vấn đề {'ma', 'dich', 'thu' (thư mục nhân sự), 'duong', 'ten', 'loai': 'cho'|'ngan'|'ten', 'luc'}.
    Bản đã duyệt: sổ mới có 'duyet' = {đường dẫn tương đối của file ở kho: lúc thấy lần đầu trong 02}."""
    thay_cu = (cu or {}).get('thay') or {}
    thay, ds, duyet = {}, [], {}
    for m, (dich, rel) in sorted(ma.items()):
        phan = [p for p in str(rel).replace('\\', '/').split('/') if p]
        if not phan:
            continue
        cho = '%s/%s' % (dich, '/'.join(phan[:-1]))
        x = thay_cu.get(m)
        luc = x[1] if isinstance(x, list) and len(x) == 2 and x[0] == cho else now
        thay[m] = [cho, luc]
        if la_duyet(dich):
            duyet['%s/%s' % (dich, '/'.join(phan))] = luc
            continue
        if not la_lam(dich) or len(phan) < 2:
            continue                                   # file nằm ngay trong 01 (không thuộc ai): phòng Drive đã báo người điều hành
        thu, ten = phan[0], phan[-1]
        vd = {'ma': m, 'dich': dich, 'thu': thu, 'duong': '/'.join(phan[1:]), 'ten': ten, 'luc': luc}
        if len(phan) < 3 or phan[1] not in NGAN:
            ds.append(dict(vd, loai='ngan'))
            continue
        if phan[1] in (CHO, '3_DaXong') and not TEN.match(ten):
            ds.append(dict(vd, loai='ten'))
        if phan[1] == CHO and now - luc > HAN_CHO:
            ds.append(dict(vd, loai='cho'))
    return {'v': 1, 'thay': thay, 'duyet': duyet}, ds


def cau(v, now):
    """Câu nhắc cho nhân sự, kèm việc cần làm. Chỉ nhắc: host không tự sửa gì."""
    if v['loai'] == 'ngan':
        return '%s nằm ngoài 3 ngăn. Kéo vào 1_DangLam, 2_ChoDuyet hay 3_DaXong.' % v['duong']
    if v['loai'] == 'ten':
        return '%s chưa đặt tên theo luật %s. Đổi tên trên Drive.' % (v['duong'], MAU_TEN)
    return '%s chờ duyệt đã %d ngày. Báo người duyệt, hoặc kéo về 1_DangLam nếu còn sửa.' % (v['duong'], int((now - v['luc']) // 86400))


TEN_NGAN = {'1_DangLam': 'lam', '2_ChoDuyet': 'cho', '3_DaXong': 'xong'}
TOI_DA = 300                 # mỗi bàn nhận nhiều nhất chừng này file của mình và chừng này bản trên kệ (mới nhất trước), để ban-nay.json luôn nhỏ


def cua_ban(ma, so, vd, chu, chung, now):
    """Phần gửi cho từng bàn qua ban-nay.json (bản 60). chu(đường dẫn) -> bàn chủ của file, '' khi không của ai; chung(đường dẫn) -> True khi
    file nằm trong thư mục cấu hình ghi là chung của công ty. Trả ({bàn: {'tep': [...], 'nhac': [...]}}, kệ đã duyệt [...]).
    Mỗi file của bàn: mã Drive, tên, ngăn ('lam' | 'cho' | 'xong', '' khi nằm ngoài ba ngăn), đường dẫn trong thư mục của bàn, lúc host thấy nó
    ở chỗ này lần đầu. Kệ đã duyệt chỉ gồm file trong 02 mà cấu hình ghi là chung; host không suy ra bản nào đang có hiệu lực."""
    thay = (so or {}).get('thay') or {}
    ban, ke = {}, []
    for m, (dich, rel) in sorted(ma.items()):
        phan = [p for p in str(rel).replace('\\', '/').split('/') if p]
        if not phan:
            continue
        duong = '%s/%s' % (dich, '/'.join(phan))
        x = thay.get(m)
        luc = int(x[1]) if isinstance(x, list) and len(x) == 2 else int(now)
        if la_duyet(dich):
            if chung(duong):
                ke.append({'ma': m, 'ten': phan[-1], 'nhom': phan[0] if len(phan) > 1 else '', 'tu': luc})
            continue
        if not la_lam(dich) or len(phan) < 2:
            continue
        b = chu(duong)
        if b:
            ban.setdefault(b, {'tep': [], 'nhac': []})['tep'].append(
                {'ma': m, 'ten': phan[-1], 'ngan': TEN_NGAN.get(phan[1], '') if len(phan) > 2 else '', 'duong': '/'.join(phan[1:]), 'tu': luc})
    for v in vd:
        b = chu('%s/%s/%s' % (v.get('dich') or LAM, v['thu'], v['duong']))
        if b:
            ban.setdefault(b, {'tep': [], 'nhac': []})['nhac'].append({'ma': v['ma'], 'loai': v['loai'], 'cau': cau(v, now)})
    for x in ban.values():
        x['tep'] = sorted(x['tep'], key=lambda t: (-t['tu'], t['ten']))[:TOI_DA]
        x['nhac'] = x['nhac'][:TOI_DA]
    return ban, sorted(ke, key=lambda t: (-t['tu'], t['ten']))[:TOI_DA]
