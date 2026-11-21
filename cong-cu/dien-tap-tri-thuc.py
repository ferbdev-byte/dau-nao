# -*- coding: utf-8 -*-
"""Diễn tập luồng tri thức trên dữ liệu mẫu: nhân sự làm trên Drive → máy chủ kéo về → sổ mục lục → đầu não trả lời có dẫn nguồn.

    python cong-cu\\dien-tap-tri-thuc.py [--thu-muc D:\\DienTapTriThuc] [--khong-ai]

Mọi thứ nằm trong một thư mục riêng: "Google Drive" là một thư mục mẫu (rclone alias, cấu hình rclone tạm), kho là một kho mẫu. Không đụng
kho thật, không gọi Google, không đọc cấu hình rclone của máy. Kéo về bằng đúng mã của phòng Tài Liệu Drive (thienkhu/phong/drive.py),
lập chỉ mục bằng đúng sổ mục lục (thienkhu/tai_lieu.py), hỏi bằng thienkhu/tri_thuc.py với đầu não không công cụ (Claude CLI trên máy,
--tools "" --restricted --strict-mcp-config, chạy trong thư mục diễn tập). --khong-ai: chỉ dựng bằng chứng, không gọi đầu não.

Câu chuyện mẫu: bàn An soạn báo giá cho Công ty TNHH Cơ khí Minh Long (bản 1, ngày 10/11/2026), người duyệt chép bản đó vào ngăn đã duyệt
(12/11); máy chủ kéo lượt một. Ngày 18/11 khách đề nghị sửa, An sửa ngay trên file đó (bản 2) và để lại ngăn Chờ duyệt; máy chủ kéo lượt hai,
bản 1 vào Luu-tru\\_Drive-cu. Thư mục An còn một bảng lương (giấy tờ nhạy cảm). Hỏi năm câu với tư cách người điều hành, rồi một câu
với tư cách bàn Binh (chỉ được xem mục Hợp đồng và thư mục chung đã duyệt).
In ĐẠT/KHÔNG ĐẠT từng bước, ghi ket-qua.json và ket-qua.md (câu trả lời đầy đủ) vào thư mục diễn tập. Mã thoát 0 khi mọi bước đạt.
"""
import argparse
import datetime
import glob
import html
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, 'van-phong'))
from thienkhu import tai_lieu, tri_thuc  # noqa: E402
from thienkhu.phong.drive import TaiLieuDrive  # noqa: E402

NOWIN = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
KQ = []
KHACH = 'Công ty TNHH Cơ khí Minh Long'
BAN_1 = ['BÁO GIÁ THU MUA PHẾ LIỆU', 'Số: BG-2026-118', 'Kính gửi: ' + KHACH, 'Ngày báo giá: 10/11/2026',
         '1. Nhôm thanh: 52.000 đ/kg, khối lượng dự kiến 8.000 kg', '2. Đồng cáp: 215.000 đ/kg, khối lượng dự kiến 2.000 kg',
         '3. Sắt vụn: 9.500 đ/kg, khối lượng dự kiến 30.000 kg', 'Tổng giá trị dự kiến: 1.131.000.000 đ',
         'Hiệu lực báo giá: đến hết ngày 30/11/2026', 'Vận chuyển: bên bán tự chở tới bãi của Bảo Long Scrap']
BAN_2 = ['BÁO GIÁ THU MUA PHẾ LIỆU', 'Số: BG-2026-118', 'Kính gửi: ' + KHACH, 'Ngày báo giá: 18/11/2026 (sửa theo đề nghị của khách)',
         '1. Nhôm thanh: 55.000 đ/kg, khối lượng dự kiến 8.000 kg', '2. Đồng cáp: 215.000 đ/kg, khối lượng dự kiến 2.000 kg',
         '3. Sắt vụn: 9.800 đ/kg, khối lượng dự kiến 30.000 kg', 'Tổng giá trị dự kiến: 1.164.000.000 đ',
         'Hiệu lực báo giá: đến hết ngày 05/12/2026', 'Vận chuyển: Bảo Long Scrap chịu chi phí vận chuyển trong bán kính 30 km']
LUONG = ['BẢNG LƯƠNG THÁNG 11/2026', 'Nguyễn Văn Mẫu: lương cơ bản 9.000.000 đ, thực lĩnh 8.550.000 đ']
TEN = 'BG_MinhLong_2026-11-10.docx'
CAU = [('moi', 'Báo giá mới nhất cho Minh Long là bao nhiêu?'),
       ('cu', 'Báo giá cũ cho Minh Long là bao nhiêu?'),
       ('doi', 'Báo giá Minh Long: những nội dung nào thay đổi giữa bản cũ và bản mới?'),
       ('duyet', 'Báo giá Minh Long: bản nào đã được duyệt, bản nào chưa?'),
       ('nguon', 'Báo giá Minh Long: nguồn thông tin và thời điểm của từng phiên bản ở đâu?')]


def buoc(ten, dat, chi_tiet=''):
    KQ.append({'buoc': ten, 'dat': bool(dat), 'chi_tiet': chi_tiet})
    print(('ĐẠT       ' if dat else 'KHÔNG ĐẠT ') + ten + (('  | ' + str(chi_tiet)[:300]) if chi_tiet != '' else ''), flush=True)
    return bool(dat)


def luc(s):
    return datetime.datetime.strptime(s, '%Y-%m-%d %H:%M').timestamp()


def viet_docx(p, dong, t):
    """Một file Word tối giản (như Google Docs xuất ra .docx), giờ sửa đặt bằng t."""
    os.makedirs(os.path.dirname(p), exist_ok=True)
    than = ''.join('<w:p><w:r><w:t xml:space="preserve">%s</w:t></w:r></w:p>' % html.escape(d) for d in dong)
    with zipfile.ZipFile(p, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                   '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        z.writestr('_rels/.rels', '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr('word/document.xml', '<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                   '<w:body>%s</w:body></w:document>' % than)
    os.utime(p, (t, t))


def tim_rclone():
    la = os.environ.get('LOCALAPPDATA', '')
    g = glob.glob(os.path.join(la, 'Microsoft', 'WinGet', 'Packages', 'Rclone.Rclone*', '*', 'rclone.exe')) if la else []
    return shutil.which('rclone') or (g[0] if g else None)


def tim_claude():
    p = os.path.join(os.path.expanduser('~'), '.local', 'bin', 'claude.exe')
    return p if os.path.exists(p) else shutil.which('claude')


def main():
    for d in (sys.stdout, sys.stderr):
        if not d.isatty():
            d.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description='Diễn tập luồng tri thức trên dữ liệu mẫu (xem đầu tệp).')
    ap.add_argument('--thu-muc', help='thư mục diễn tập (mặc định: thư mục tạm mới)')
    ap.add_argument('--khong-ai', action='store_true', help='chỉ dựng bằng chứng, không gọi đầu não')
    ap.add_argument('--model', default='claude-opus-5-5')
    a = ap.parse_args()
    R = os.path.abspath(a.thu_muc) if a.thu_muc else tempfile.mkdtemp(prefix='dien-tap-tri-thuc-')
    if os.path.isdir(R) and os.listdir(R):
        raise SystemExit('Thư mục diễn tập %s không trống.' % R)
    os.makedirs(R, exist_ok=True)
    rc, claude = tim_rclone(), tim_claude()
    if not rc:
        raise SystemExit('Chưa có rclone.')
    drive, kho = os.path.join(R, 'Drive-mau', 'Cong ty'), os.path.join(R, 'Kho')
    conf = os.path.join(R, 'rclone.conf')
    with open(conf, 'w', encoding='utf-8') as f:
        f.write('[tailieu]\ntype = alias\nremote = %s\n' % os.path.join(R, 'Drive-mau'))
    env = dict(os.environ, RCLONE_CONFIG=conf)
    for b in ('An', 'Binh'):
        os.makedirs(os.path.join(kho, 'Nhan-vien', b))
    print('Thư mục diễn tập:', R, '| rclone:', rc, '| claude:', claude if not a.khong_ai else 'không gọi', flush=True)

    def chay(lenh, het_gio):
        return subprocess.run(lenh, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=het_gio, creationflags=NOWIN).returncode

    def chay_ra(lenh, het_gio):
        p = subprocess.run(lenh, env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=het_gio, creationflags=NOWIN)
        return p.returncode, p.stdout

    tl = TaiLieuDrive(kho, rclone=lambda: rc, co_remote=lambda: True, remote='tailieu', chay=chay, chay_ra=chay_ra, nhat_ky=os.path.join(R, 'rclone.log'))
    nguon = [{'ten': 'Cong ty/' + x, 'duong': 'Cong ty/' + x, 'noi': 'toi', 'dich': x} for x in ('01_LamViec_NhanSu', '02_BaoCao_DaDuyet')]
    tl._doc_so()['nguon'] = nguon
    lam = os.path.join(drive, '01_LamViec_NhanSu', 'An', '2_ChoDuyet', TEN)
    duyet = os.path.join(drive, '02_BaoCao_DaDuyet', 'BaoGia', TEN)
    # Ngày 10/11: An soạn bản 1. Ngày 12/11: người duyệt chép đúng bản đó vào ngăn đã duyệt. Máy chủ kéo lượt một.
    viet_docx(lam, BAN_1, luc('2026-11-10 15:20'))
    viet_docx(os.path.join(drive, '01_LamViec_NhanSu', 'An', '1_DangLam', 'Bang luong T11.docx'), LUONG, luc('2026-11-11 09:00'))
    os.makedirs(os.path.dirname(duyet))
    shutil.copyfile(lam, duyet)
    os.utime(duyet, (luc('2026-11-12 08:45'),) * 2)
    tl._keo_het(rc, nguon, luc('2026-11-12 21:30'))
    keo1 = os.path.join(kho, 'Luu-tru', '_Drive', '01_LamViec_NhanSu', 'An', '2_ChoDuyet', TEN)
    buoc('Lượt kéo một: báo giá bản 1, bản đã duyệt và bảng lương về máy chủ',
         all(os.path.isfile(p) for p in (keo1, os.path.join(kho, 'Luu-tru', '_Drive', '02_BaoCao_DaDuyet', 'BaoGia', TEN))))
    # Ngày 18/11: khách đề nghị sửa; An sửa ngay trên file đó, vẫn ở ngăn Chờ duyệt. Máy chủ kéo lượt hai: bản 1 vào _Drive-cu.
    viet_docx(lam, BAN_2, luc('2026-11-18 10:05'))
    tl._keo_het(rc, nguon, luc('2026-11-18 21:30'))
    cu = os.path.join(kho, 'Luu-tru', '_Drive-cu', '2026-11-18', '01_LamViec_NhanSu', 'An', '2_ChoDuyet', TEN)
    buoc('Lượt kéo hai: bản 2 thay bản 1, bản 1 được giữ trong Luu-tru\\_Drive-cu\\2026-11-18', os.path.isfile(cu) and tri_thuc.doc_dong(keo1) == BAN_2
         and tri_thuc.doc_dong(cu) == BAN_1)
    buoc('Drive mẫu không bị đổi (máy chủ chỉ đọc)', tri_thuc.doc_dong(lam) == BAN_2 and tri_thuc.doc_dong(duyet) == BAN_1)
    db = os.path.join(kho, '_DAU-NAO', 'Nhat-ky', 'muc-luc.db')
    them, _gach, tong = tai_lieu.quet(kho, db)
    buoc('Sổ mục lục lập chỉ mục tài liệu kéo về', tong == 3, '%d tài liệu' % tong)

    muc = tri_thuc.bang_chung(kho, db, CAU[0][1])
    tt = [(m['ma'], m['trang_thai'] or 'cu', m['khop']) for m in muc]
    buoc('Bằng chứng: hai phiên bản theo thời gian và bản đã duyệt khớp SHA-256 với bản 1', tt == [('N1', 'cu', ''), ('N2', 'cho-duyet', ''), ('N3', 'da-duyet', 'N1')], tt)
    buoc('Bằng chứng: chỗ đổi giữa bản 1 và bản 2', {'- 1. Nhôm thanh: 52.000 đ/kg, khối lượng dự kiến 8.000 kg', '+ 1. Nhôm thanh: 55.000 đ/kg, khối lượng dự kiến 8.000 kg',
                                                    '- Tổng giá trị dự kiến: 1.131.000.000 đ', '+ Tổng giá trị dự kiến: 1.164.000.000 đ'}
         <= {'%s %s' % x for x in muc[1]['khac']}, muc[1]['khac'][:4])
    buoc('Bảng lương không vào bằng chứng của câu hỏi về báo giá', not any('luong' in tai_lieu.chuan(m['ten']) for m in muc))
    lech = {k: [(m['ma'], m['trang_thai'] or 'cu', m['khop']) for m in tri_thuc.bang_chung(kho, db, c)] for k, c in CAU}
    buoc('Mọi câu hỏi về báo giá đều ra đủ hai phiên bản và bản đã duyệt', all(v == tt for v in lech.values()), {k: v for k, v in lech.items() if v != tt})
    tai_lieu.PHAN_QUYEN = lambda: {'Binh': ['Hợp đồng']}
    tai_lieu.DRIVE_CHUNG = lambda: ['02_BaoCao_DaDuyet']
    mb = tri_thuc.bang_chung(kho, db, 'Báo giá Minh Long đã duyệt là bao nhiêu?', nguoi='Binh')
    buoc('Quyền: bàn Binh chỉ thấy bản đã duyệt trong thư mục chung, không thấy bản nháp của An', [(m['trang_thai'], m['duong'].split(os.sep)[2]) for m in mb]
         == [('da-duyet', '02_BaoCao_DaDuyet')], [(m['ma'], m['trang_thai']) for m in mb])
    buoc('Quyền: bảng lương không bao giờ tới bàn Binh', not tri_thuc.bang_chung(kho, db, 'bảng lương tháng 11', nguoi='Binh'))
    tai_lieu.PHAN_QUYEN = tai_lieu.DRIVE_CHUNG = None

    ket = []
    if a.khong_ai or not claude:
        buoc('Đầu não: bỏ qua', True, '--khong-ai' if a.khong_ai else 'không thấy Claude CLI')
    else:
        def nghi(loi):
            p = subprocess.run([claude, '-p', '--tools', '', '--restricted', '--strict-mcp-config', '--model', a.model], input=loi.encode('utf-8'),
                               cwd=R, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=420, creationflags=NOWIN)
            out = p.stdout.decode('utf-8', 'replace')
            return (out, '') if p.returncode == 0 and out.strip() else ('', 'Claude dừng (mã %d)' % p.returncode)
        mong = {'moi': ['1164000000'], 'cu': ['1131000000'], 'doi': ['52000', '55000', '9500', '9800'], 'duyet': [], 'nguon': []}
        for k, cau in CAU:
            t0 = time.time()
            r = tri_thuc.hoi(kho, db, cau, nghi)
            so = {x.replace('.', '').replace(',', '') for x in __import__('re').findall(r'\d[\d.,]*\d', r['tra_loi'])}
            ok = r['kiem']['hop_le'] and all(x in so for x in mong[k])
            if k == 'duyet':
                ok = ok and 'N3' in r['kiem']['dan'] and 'N2' in r['kiem']['dan']
            if k == 'nguon':
                ok = ok and {'N1', 'N2'} <= set(r['kiem']['dan'])
            buoc('Hỏi: ' + cau, ok, 'dẫn %s; số lạ %s; %.0f giây' % (r['kiem']['dan'], r['kiem']['so_khong_co'], time.time() - t0))
            ket.append({'ai': 'người điều hành', 'cau': cau, **r})
        tai_lieu.PHAN_QUYEN = lambda: {'Binh': ['Hợp đồng']}
        tai_lieu.DRIVE_CHUNG = lambda: ['02_BaoCao_DaDuyet']
        cau = 'Báo giá Minh Long đã duyệt là bao nhiêu?'
        r = tri_thuc.hoi(kho, db, cau, nghi, nguoi='Binh')
        tai_lieu.PHAN_QUYEN = tai_lieu.DRIVE_CHUNG = None
        so = {x.replace('.', '') for x in __import__('re').findall(r'\d[\d.]*\d', r['tra_loi'])}
        buoc('Hỏi (bàn Binh): ' + cau, r['kiem']['hop_le'] and '1131000000' in so and '1164000000' not in so, 'dẫn %s' % r['kiem']['dan'])
        ket.append({'ai': 'bàn Binh', 'cau': cau, **r})
    dat = sum(1 for x in KQ if x['dat'])
    with open(os.path.join(R, 'ket-qua.json'), 'w', encoding='utf-8') as f:
        json.dump({'buoc': KQ, 'hoi': ket}, f, ensure_ascii=False, indent=1)
    with open(os.path.join(R, 'ket-qua.md'), 'w', encoding='utf-8') as f:
        f.write('# Diễn tập luồng tri thức (dữ liệu mẫu)\n\n%d/%d bước đạt.\n\n' % (dat, len(KQ)))
        for x in ket:
            f.write('## %s (%s)\n\n%s\n\nBằng chứng: %s\n\nKiểm: %s\n\n' % (x['cau'], x['ai'], x['tra_loi'] or x['loi'],
                                                                      '; '.join('[%s] %s, %s, %s, %s' % (b['ma'], b['drive'], b['luc'], tri_thuc.TEN_TT.get(b['trang_thai'], b['trang_thai']) if b['hien_tai'] else 'bản cũ', b['sha'][:12])
                                                                                for b in x['bang_chung']), json.dumps(x['kiem'], ensure_ascii=False)))
    print('%d/%d bước đạt. Kết quả: %s' % (dat, len(KQ), os.path.join(R, 'ket-qua.md')), flush=True)
    return 0 if dat == len(KQ) else 1


if __name__ == '__main__':
    sys.exit(main())
