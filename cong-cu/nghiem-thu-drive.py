# -*- coding: utf-8 -*-
"""Nghiệm thu thí điểm Google Drive thật (bàn Cuong) trên Host, CHỈ ĐỌC: không gọi Google, không ghi gì vào kho, không đổi cấu hình.

    python cong-cu\\nghiem-thu-drive.py                 # đọc kho thật C:\\Kho (sổ phiên bản, sổ mục lục) sau các lượt kéo
    python cong-cu\\nghiem-thu-drive.py --claude        # thêm: hỏi Claude (không công cụ) như "Hỏi tài liệu Drive", không cần bật tri_thuc_hoi
    python cong-cu\\nghiem-thu-drive.py --mo-phong      # chạy cùng các bước trên một Drive mô phỏng (thư mục tạm), để xem kết quả mong đợi

Kịch bản (người làm trên Google Drive, Host tự kéo mỗi 15 phút trong giờ làm, hay bấm "Kéo về ngay" ở toà Tài Liệu Drive):
  1. Cuong tạo Google Docs "BG_NGHIEM-THU_01" trong Công ty/01_LamViec_NhanSu/Cuong/1_DangLam với nội dung MAU_100 (bên dưới). Chờ một lượt kéo.
  2. Người duyệt: Tạo bản sao file đó, chuyển bản sao vào Công ty/02_BaoCao_DaDuyet/BaoGia. Chờ một lượt kéo.
  3. Cuong sửa file của mình thành MAU_120 (10.000 → 12.000 đ/kg, 100.000.000 → 120.000.000 đ). Chờ một lượt kéo.
  4. Chạy công cụ này: mỗi bước in ĐẠT / CHƯA ĐẠT / CHƯA TỚI (chưa làm bước đó trên Drive). Mã thoát 0 khi mọi bước đã tới đều đạt.
Không có thông tin nhạy cảm nào trong báo giá mẫu.
"""
import argparse
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, 'van-phong'))
from thienkhu import phan_tich, phien_ban, tai_lieu, tri_thuc  # noqa: E402

TEN = 'BG_NGHIEM-THU_01'
MAU_100 = ['BÁO GIÁ MẪU NGHIỆM THU (dữ liệu thử, không phải giao dịch thật)', 'Số: BG-NGHIEM-THU-01', 'Kính gửi: Khách hàng mẫu',
           'Ngày báo giá: 22/11/2026', '1. Sắt vụn mẫu: 10.000 đ/kg, khối lượng 10.000 kg', 'Tổng giá trị: 100.000.000 đ']
MAU_120 = [x.replace('10.000 đ/kg', '12.000 đ/kg').replace('100.000.000', '120.000.000') for x in MAU_100]
KQ = []


def buoc(ten, tt, ct=''):
    KQ.append((ten, tt))
    print('%-10s %s%s' % ({'dat': 'ĐẠT', 'khong': 'CHƯA ĐẠT', 'chua': 'CHƯA TỚI'}[tt], ten, ('  | ' + str(ct)[:300]) if ct else ''), flush=True)


def _ten_gon(s):
    return ''.join(tai_lieu.chuan(s).split()).replace('_', '').replace('-', '')


def kiem(kho, nghi=None, chi_ban=None):
    db = os.path.join(kho, '_DAU-NAO', 'Nhat-ky', 'muc-luc.db')
    so = phien_ban.doc(kho)['tep']
    if chi_ban is None:
        try:
            with open(os.path.join(kho, '_DAU-NAO', 'cau-hinh.json'), encoding='utf-8') as f:
                chi_ban = json.load(f).get('drive_chi_ban') or []
        except (OSError, ValueError):
            chi_ban = []
    dl = tri_thuc.du_lieu(kho)
    buoc('Có lượt kéo Drive thành công trọn', 'dat' if dl['xong'] else 'chua', tri_thuc.chu_du_lieu(kho)[:160])
    # phạm vi: mọi chỗ của mọi phiên bản nằm trong thư mục bàn thí điểm hay thư mục đã duyệt
    ngoai = sorted({o['drive'].split('/')[0] + '/' + (o['drive'].split('/')[1] if '/' in o['drive'] else '') for t in so.values() for v in t['ban'] for o in v['o']
                    if not (o['drive'].startswith('02_BaoCao_DaDuyet/') or (o['drive'].startswith('01_LamViec_NhanSu/') and (
                        not chi_ban or o['drive'].split('/')[1] in chi_ban)))})
    buoc('Sổ phiên bản chỉ có tài liệu trong phạm vi thí điểm (%s, 02_BaoCao_DaDuyet)' % (('bàn ' + ', '.join(chi_ban)) if chi_ban else 'mọi bàn: chưa đặt drive_chi_ban'),
         'dat' if not ngoai else 'khong', ('ngoài phạm vi: %s' % ngoai) if ngoai else '%d tài liệu' % len(so))
    ten = _ten_gon(TEN)
    lam = [(ma, t) for ma, t in so.items() if t['ban'] and ten in _ten_gon(t['ban'][-1]['ten'] or '') and t['ban'][-1]['o'][-1]['drive'].startswith('01_LamViec_NhanSu/')]
    duyet = [(ma, t) for ma, t in so.items() if t['ban'] and ten in _ten_gon(t['ban'][-1]['ten'] or '') and t['ban'][-1]['o'][-1]['drive'].startswith('02_BaoCao_DaDuyet/')]
    if not lam:
        buoc('Bước 1: Host ghi nhận báo giá mẫu 100 triệu (bản đầu)', 'chua', 'chưa thấy %s trong thư mục làm việc' % TEN)
        return
    ma, t = lam[0]
    vs = tri_thuc._ban_so({'tep': so}, ma)
    chu = [phien_ban.doc_dong(os.path.join(kho, v['tep'])) if phien_ban.ban_dung(kho, v) else None for v in vs]
    co100 = [i for i, c in enumerate(chu) if c and any('100.000.000' in d for d in c)]
    co120 = [i for i, c in enumerate(chu) if c and any('120.000.000' in d for d in c)]
    buoc('Bước 1: Host ghi nhận báo giá mẫu 100 triệu (bản đầu)', 'dat' if co100 and co100[0] == 0 else 'khong',
         'File ID %s, %d phiên bản, ngăn %s' % (ma, len(vs), vs[0]['o'][0]['tt']))
    if not duyet:
        buoc('Bước 2: bản 100 triệu được đặt vào ngăn đã duyệt', 'chua', 'chưa thấy bản sao trong 02_BaoCao_DaDuyet')
    else:
        md, td = duyet[0]
        wd = tri_thuc._ban_so({'tep': so}, md)
        trung = [w for w in wd if w['duyet_luc'] is not None and any(k in {x for v in vs[:1] for x in tri_thuc._khoa_nd(v)} for k in tri_thuc._khoa_nd(w))]
        buoc('Bước 2: bản 100 triệu được đặt vào ngăn đã duyệt (trùng nội dung bản đầu)', 'dat' if trung else 'khong', 'File ID bản đã duyệt %s' % md)
    if not co120:
        buoc('Bước 3: Host phát hiện bản sửa 120 triệu và giữ bản 100 triệu', 'chua', 'chưa thấy phiên bản 120 triệu')
        return
    giu = co100 and co100[0] < co120[0] and phien_ban.ban_dung(kho, vs[co100[0]])
    buoc('Bước 3: Host phát hiện bản sửa 120 triệu và giữ bản 100 triệu', 'dat' if giu and vs[-1]['hien_tai'] and co120[-1] == len(vs) - 1 else 'khong',
         'phiên bản %d/%d là 120 triệu, phiên bản %d/%d (100 triệu) còn nguyên' % (co120[-1] + 1, len(vs), co100[0] + 1, len(vs)))
    tt120 = tri_thuc._tt_hien(t, vs)
    buoc('Bước 4: bản 120 triệu KHÔNG thành bản đã duyệt', 'dat' if tt120 != 'da-duyet' else 'khong', 'trạng thái hiện tại: %s' % tri_thuc.TEN_TT.get(tt120, tt120))
    # kho tri thức: bằng chứng cho câu hỏi (máy dựng, không gọi Claude)
    muc = tri_thuc.bang_chung(kho, db, 'Báo giá nghiệm thu mới nhất và bản đã duyệt')
    moi = [m for m in muc if m['fid'] == ma and m['hien_tai'] and any('120.000.000' in d for d in m['dong'])]
    da = [m for m in muc if m['trang_thai'] == 'da-duyet' and any('100.000.000' in d for d in m['dong'])]
    buoc('Bước 5: kho tri thức có bằng chứng bản mới nhất (120) và bản đã duyệt (100), kèm nguồn từng phiên bản', 'dat' if moi and da else 'khong',
         ' || '.join(tri_thuc.nguon(muc, [m['ma'] for m in (moi + da)[:2]])))
    pt = phan_tich.phan_tich(kho, db, 'Những vấn đề nào cần quản lý chú ý?')
    khac = [x for x in pt['van_de'] if 'KHÁC bản đã duyệt' in x['chu'] and '100.000.000 → 120.000.000' in x['chu']]
    buoc('Bước 6: phân tích nhiều tài liệu thấy bản mới nhất khác bản đã duyệt, có bằng chứng', 'dat' if khac else 'khong', khac[0]['chu'][:200] if khac else pt['chu'][:200])
    if not nghi:
        return
    for cau, phai in (('Báo giá nghiệm thu mới nhất là bao nhiêu?', ('120.000.000',)), ('Báo giá nghiệm thu đã duyệt là bao nhiêu?', ('100.000.000',)),
                      ('Báo giá nghiệm thu: bản đầu và bản mới nhất khác nhau thế nào?', ('100.000.000', '120.000.000'))):
        r = tri_thuc.hoi(kho, db, cau, nghi)
        dat = r['xac_minh'] and all(x in r['tra_loi'] for x in phai)
        buoc('Bước 7: Claude trả lời "%s"' % cau, 'dat' if dat else 'khong', (r['tra_loi'] or r['loi'])[:260] + ' | nguồn: ' + ' || '.join(r['nguon'])[:300])
    nx = phan_tich.nhan_xet('Những vấn đề nào cần quản lý chú ý?', pt, nghi)
    buoc('Bước 8: Claude tổng hợp nhiều tài liệu (nhận xét qua bước kiểm của máy)', 'dat' if nx and nx['xac_minh'] else 'khong', (nx or {}).get('tra_loi', '')[:300])


def nghi_claude():
    """Đầu não không công cụ, như Hỏi tài liệu Drive của máy chủ (cùng cờ, cùng model): chỉ nghĩ trên chữ đưa vào."""
    from thienkhu.may_chu import nen
    cwd = tempfile.mkdtemp(prefix='nghiem-thu-claude-')

    def nghi(loi):
        try:
            r = subprocess.run([nen.CLAUDE, '-p'] + list(nen.KHONG_CONG_CU) + list(nen.ASK_MODEL), input=loi.encode('utf-8'), cwd=cwd,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        except subprocess.TimeoutExpired:
            return '', 'quá giờ'
        return r.stdout.decode('utf-8', 'replace').strip(), '' if r.returncode == 0 else r.stderr.decode('utf-8', 'replace')[-300:]
    return nghi


def mo_phong(goc):
    """Drive mô phỏng của kịch bản: ba lượt kéo (tạo 100 triệu, chép sang ngăn đã duyệt, sửa thành 120 triệu), thêm một file bàn khác bị luật lọc bỏ."""
    sp = importlib.util.spec_from_file_location('dien_tap_tri_thuc', os.path.join(GOC, 'cong-cu', 'dien-tap-tri-thuc.py'))
    dt = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(dt)
    kho = os.path.join(goc, 'Kho')
    os.makedirs(os.path.join(kho, 'Nhan-vien', 'Cuong'))
    g = os.path.join('Luu-tru', '_Drive')
    so_p = os.path.join(kho, g, '_so.json')
    os.makedirs(os.path.dirname(so_p))
    lam = os.path.join(g, '01_LamViec_NhanSu', 'Cuong', '1_DangLam', TEN + '.docx')
    duyet = os.path.join(g, '02_BaoCao_DaDuyet', 'BaoGia', 'Bản sao của ' + TEN + '.docx')
    fl, fd = 'F' + 'nghiemthu' + '0' * 17, 'F' + 'nghiemthuduyet' + '0' * 12

    def luot(luc, lam_, duyet_):
        phien_ban.ghi(kho, {m: (r, '/'.join(r.split(os.sep)[2:])) for m, r in lam_.items()}, dt.luc(luc), dich='01_LamViec_NhanSu')
        phien_ban.ghi(kho, {m: (r, '/'.join(r.split(os.sep)[2:])) for m, r in duyet_.items()}, dt.luc(luc), dich='02_BaoCao_DaDuyet')
    dt.viet_docx(os.path.join(kho, lam), MAU_100, dt.luc('2026-11-22 09:40'))
    luot('2026-11-22 09:45', {fl: lam}, {})
    dt.viet_docx(os.path.join(kho, duyet), MAU_100, dt.luc('2026-11-22 09:55'), them=True)
    luot('2026-11-22 10:00', {fl: lam}, {fd: duyet})
    dt.viet_docx(os.path.join(kho, lam), MAU_120, dt.luc('2026-11-22 10:05'))
    luot('2026-11-22 10:15', {fl: lam}, {fd: duyet})
    with open(so_p, 'w', encoding='utf-8') as f:
        json.dump({'nguon': [{'ten': x, 'duong': x, 'noi': 'chia-se', 'dich': x} for x in ('01_LamViec_NhanSu', '02_BaoCao_DaDuyet')], 'lan': {'luc': dt.luc('2026-11-22 10:15'), 'ma': 0, 'ngay': '2026-11-22'}, 'xong': dt.luc('2026-11-22 10:15')}, f)
    tai_lieu.quet(kho, os.path.join(kho, '_DAU-NAO', 'Nhat-ky', 'muc-luc.db'))
    return kho


def main():
    for d in (sys.stdout, sys.stderr):
        if not d.isatty():
            d.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description='Nghiệm thu thí điểm Drive thật, chỉ đọc (xem đầu tệp).')
    ap.add_argument('--kho', default=r'C:\Kho')
    ap.add_argument('--claude', action='store_true', help='hỏi Claude không công cụ (bước 7, 8)')
    ap.add_argument('--mo-phong', action='store_true', help='chạy trên Drive mô phỏng trong thư mục tạm')
    a = ap.parse_args()
    kho = mo_phong(tempfile.mkdtemp(prefix='nghiem-thu-mo-phong-')) if a.mo_phong else a.kho
    print('Kho:', kho, '(mô phỏng)' if a.mo_phong else '(thật, chỉ đọc)', flush=True)
    kiem(kho, nghi_claude() if a.claude else None, chi_ban=['Cuong'] if a.mo_phong else None)
    toi = [x for x in KQ if x[1] != 'chua']
    print('\nĐã tới %d/%d bước, đạt %d.' % (len(toi), len(KQ), sum(1 for x in toi if x[1] == 'dat')))
    return 0 if all(x[1] == 'dat' for x in toi) else 1


if __name__ == '__main__':
    sys.exit(main())
