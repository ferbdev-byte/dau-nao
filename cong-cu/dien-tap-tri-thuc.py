# -*- coding: utf-8 -*-
"""Diễn tập luồng tri thức trên dữ liệu mẫu: nhân sự làm trên Drive → máy chủ kéo về → sổ phiên bản theo File ID → sổ mục lục →
Hỏi Claude trên trang (POST /api/ask của một máy chủ diễn tập) trả lời có dẫn nguồn đúng tài liệu, đúng phiên bản.

    python cong-cu\\dien-tap-tri-thuc.py [--thu-muc D:\\DienTapTriThuc] [--khong-ai]

Mọi thứ nằm trong một thư mục riêng: "Google Drive" là một thư mục mẫu (rclone alias, cấu hình rclone tạm), kho là một kho mẫu, máy chủ diễn tập
chạy trong chính tiến trình này ở một cổng trống với APPDATA, LOCALAPPDATA riêng (không vòng nền nào, không sao lưu, không tự cập nhật).
Không đụng kho thật, không gọi Google, không đọc cấu hình rclone của máy. rclone alias không có File ID nên công cụ gắn cho mỗi file một mã
cố định đi theo file khi file bị kéo sang ngăn khác hay đổi tên, như Drive thật. Kéo về bằng đúng mã của phòng Tài Liệu Drive
(thienkhu/phong/drive.py, ghi sổ phiên bản thienkhu/phien_ban.py), lập chỉ mục bằng sổ mục lục (thienkhu/tai_lieu.py), hỏi bằng
thienkhu/tri_thuc.py. --khong-ai: chỉ dựng bằng chứng, không gọi đầu não, không dựng máy chủ diễn tập.
Máy không có rclone: Drive mẫu được đọc qua cửa giả lập Drive trong chính tiến trình này (cong-cu/drive_gia.py), không viết cấu hình rclone;
khi đó thư mục diễn tập phải nằm trong thư mục tạm của hệ điều hành (bỏ --thu-muc là được), thư mục ngoài đó thì công cụ dừng, không tạo gì.

Câu chuyện mẫu (báo giá cho Công ty TNHH Cơ khí Minh Long, file BG_MinhLong_2026-11-10.docx của bàn An):
  10/11 15:20 An soạn bản 1 trong 1_DangLam; máy chủ kéo lúc 17:00.
  11/11 08:30 An kéo file sang 2_ChoDuyet (không sửa); máy chủ kéo lúc 09:00.
  12/11 08:45 người duyệt chép bản 1 sang 02_BaoCao_DaDuyet (bản chép khác byte, cùng chữ, như Google Docs "Tạo bản sao"); máy chủ kéo 21:30.
  18/11 09:30 An sửa giá nhôm (bản 2); máy chủ kéo 12:00. 18/11 15:10 An sửa giá sắt, hiệu lực, vận chuyển (bản 3); máy chủ kéo 21:30.
  19/11 10:00 An kéo file sang 3_DaXong và đổi tên thành BG_MinhLong_BG-2026-118.docx; máy chủ kéo 21:30.
  20/11 người duyệt rút bản đã duyệt khỏi 02_BaoCao_DaDuyet (xoá trên Drive), ngăn đó có một báo cáo khác; An soạn hợp đồng mới
  HD_MinhLong_2026-11-20.docx; máy chủ kéo 21:30. Bằng chứng xét trước và sau khi sổ mục lục quét lại.
Thư mục An còn một bảng lương (giấy tờ nhạy cảm). Hỏi với tư cách người điều hành, rồi với tư cách bàn Binh (chỉ được xem mục Hợp đồng và
thư mục chung đã duyệt). In ĐẠT/KHÔNG ĐẠT từng bước, ghi ket-qua.json và ket-qua.md vào thư mục diễn tập. Mã thoát 0 khi mọi bước đạt.
"""
import argparse
import datetime
import glob
import html
import importlib.util
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import zipfile

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, 'van-phong'))
from thienkhu import phien_ban, tai_lieu, tri_thuc  # noqa: E402
from thienkhu.phong.drive import TaiLieuDrive  # noqa: E402

_sp = importlib.util.spec_from_file_location('drive_gia_dien_tap', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'drive_gia.py'))
drive_gia = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(drive_gia)          # cửa giả lập Drive cạnh công cụ, nạp theo đường dẫn tệp (không thêm cong-cu vào sys.path)
MaDrive = drive_gia.MaDrive                # File ID giả cho Drive mẫu, đi theo file khi file đổi chỗ hay đổi tên

NOWIN = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
KQ = []
KHACH = 'Công ty TNHH Cơ khí Minh Long'
DAU = ['BÁO GIÁ THU MUA PHẾ LIỆU', 'Số: BG-2026-118', 'Kính gửi: ' + KHACH]
BAN_1 = DAU + ['Ngày báo giá: 10/11/2026', '1. Nhôm thanh: 52.000 đ/kg, khối lượng dự kiến 8.000 kg', '2. Đồng cáp: 215.000 đ/kg, khối lượng dự kiến 2.000 kg',
               '3. Sắt vụn: 9.500 đ/kg, khối lượng dự kiến 30.000 kg', 'Tổng giá trị dự kiến: 1.131.000.000 đ',
               'Hiệu lực báo giá: đến hết ngày 30/11/2026', 'Vận chuyển: bên bán tự chở tới bãi của Bảo Long Scrap']
BAN_2 = DAU + ['Ngày báo giá: 18/11/2026 (sửa lần 1 theo đề nghị của khách)', '1. Nhôm thanh: 55.000 đ/kg, khối lượng dự kiến 8.000 kg',
               '2. Đồng cáp: 215.000 đ/kg, khối lượng dự kiến 2.000 kg', '3. Sắt vụn: 9.500 đ/kg, khối lượng dự kiến 30.000 kg',
               'Tổng giá trị dự kiến: 1.155.000.000 đ', 'Hiệu lực báo giá: đến hết ngày 30/11/2026', 'Vận chuyển: bên bán tự chở tới bãi của Bảo Long Scrap']
BAN_3 = DAU + ['Ngày báo giá: 18/11/2026 (sửa lần 2 theo đề nghị của khách)', '1. Nhôm thanh: 55.000 đ/kg, khối lượng dự kiến 8.000 kg',
               '2. Đồng cáp: 215.000 đ/kg, khối lượng dự kiến 2.000 kg', '3. Sắt vụn: 9.800 đ/kg, khối lượng dự kiến 30.000 kg',
               'Tổng giá trị dự kiến: 1.164.000.000 đ', 'Hiệu lực báo giá: đến hết ngày 05/12/2026',
               'Vận chuyển: Bảo Long Scrap chịu chi phí vận chuyển trong bán kính 30 km']
LUONG = ['BẢNG LƯƠNG THÁNG 11/2026', 'Nguyễn Văn Mẫu: lương cơ bản 9.000.000 đ, thực lĩnh 8.550.000 đ']
TEN, TEN_MOI = 'BG_MinhLong_2026-11-10.docx', 'BG_MinhLong_BG-2026-118.docx'
CAU = [('moi', 'Báo giá mới nhất cho Minh Long là bao nhiêu?', ['1164000000']),
       ('cu', 'Báo giá cũ nhất cho Minh Long là bao nhiêu?', ['1131000000']),
       ('doi', 'Báo giá Minh Long: những nội dung nào thay đổi giữa bản đầu tiên và bản mới nhất?', ['52000', '55000', '9500', '9800']),
       ('trong-ngay', 'Báo giá Minh Long ngày 18/11 được sửa mấy lần, mỗi lần đổi gì?', ['1155000000', '1164000000']),
       ('duyet', 'Báo giá Minh Long: bản nào đã được duyệt, bản nào chưa?', []),
       ('hieu-luc', 'Bản báo giá Minh Long nào đang có hiệu lực?', []),
       ('nguon', 'Báo giá Minh Long: nguồn thông tin và thời điểm của từng phiên bản ở đâu?', [])]
CAU_BINH = 'Báo giá Minh Long đã duyệt là bao nhiêu?'
BC = ('02_BaoCao_DaDuyet', 'BaoCao', 'Bao cao san luong T10.docx')
BAO_CAO = ['BÁO CÁO SẢN LƯỢNG THÁNG 10/2026', 'Sản lượng thu mua: 412 tấn', 'Người lập: phòng kinh doanh']
HD = ('01_LamViec_NhanSu', 'An', '1_DangLam', 'HD_MinhLong_2026-11-20.docx')
HOP_DONG = ['HỢP ĐỒNG MUA BÁN PHẾ LIỆU', 'Số: HĐ-2026-031', 'Bên bán: ' + KHACH, 'Bên mua: Công ty Bảo Long Scrap', 'Ngày lập: 20/11/2026 (bản nháp)',
            'Giá trị hợp đồng tạm tính: 1.160.000.000 đ', 'Thời hạn giao hàng: trước ngày 15/12/2026']
CAU_B = [('rut', 'Báo giá Minh Long hiện có bản nào đã duyệt không?', []),
         ('moi-sau-rut', 'Báo giá mới nhất cho Minh Long là bao nhiêu?', ['1164000000']),
         ('hop-dong', 'Hợp đồng mua bán phế liệu với Minh Long có giá trị bao nhiêu?', ['1160000000'])]


def buoc(ten, dat, chi_tiet=''):
    KQ.append({'buoc': ten, 'dat': bool(dat), 'chi_tiet': chi_tiet})
    print(('ĐẠT       ' if dat else 'KHÔNG ĐẠT ') + ten + (('  | ' + str(chi_tiet)[:300]) if chi_tiet != '' else ''), flush=True)
    return bool(dat)


def luc(s):
    return datetime.datetime.strptime(s, '%Y-%m-%d %H:%M').timestamp()


def viet_docx(p, dong, t, them=False):
    """Một file Word tối giản (như Google Docs xuất ra .docx), giờ sửa đặt bằng t. them: thêm docProps/core.xml (bản chép khác byte, cùng chữ)."""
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
        if them:
            z.writestr('docProps/core.xml', '<?xml version="1.0" encoding="UTF-8"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties">'
                       '<cp:lastModifiedBy>nguoi duyet</cp:lastModifiedBy></cp:coreProperties>')
    os.utime(p, (t, t))


def tim_rclone():
    la = os.environ.get('LOCALAPPDATA', '')
    g = glob.glob(os.path.join(la, 'Microsoft', 'WinGet', 'Packages', 'Rclone.Rclone*', '*', 'rclone.exe')) if la else []
    return shutil.which('rclone') or (g[0] if g else None)


def tim_claude():
    p = os.path.join(os.path.expanduser('~'), '.local', 'bin', 'claude.exe')
    return p if os.path.exists(p) else shutil.which('claude')


def may_chu_dien_tap(R, kho):
    """Máy chủ diễn tập trong tiến trình này: nạp van-phong/server.py như kiểm thử (khung.py), cổng trống, APPDATA riêng, kho tri thức bật."""
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    cong = s.getsockname()[1]
    s.close()
    app = os.path.join(R, 'appdata')
    os.makedirs(app, exist_ok=True)
    os.environ.update(DAUNAO_KHO=kho, DAUNAO_PORT=str(cong), APPDATA=app, LOCALAPPDATA=app, DAUNAO_TRI_THUC='1', THIENKHU_AUTO_UPDATE='0')
    spec = importlib.util.spec_from_file_location('server_dien_tap', os.path.join(GOC, 'van-phong', 'server.py'))
    srv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(srv)
    from thienkhu.may_chu import nen
    nen.LOG = os.path.join(R, 'server.log')   # lỗi của máy chủ diễn tập nằm trong thư mục diễn tập, không vào van-phong/server.log
    httpd = srv.S(('127.0.0.1', cong), srv.H)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return srv, httpd, 'http://127.0.0.1:%d' % cong


def hoi_trang(goc, q, het_gio=420):
    req = urllib.request.Request(goc + '/api/ask', data=json.dumps({'q': q, 'che_do': 'tai-lieu'}).encode('utf-8'),     # Hỏi tài liệu Drive
                                 headers={'Content-Type': 'application/json', 'X-DauNao': '1'}, method='POST')
    with urllib.request.urlopen(req, timeout=het_gio) as r:
        return r.status, json.loads(r.read().decode('utf-8'))


def so_trong(chu):
    return {x.replace('.', '').replace(',', '') for x in re.findall(r'\d[\d.,]*\d', chu or '')}


def main():
    for d in (sys.stdout, sys.stderr):
        if not d.isatty():
            d.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description='Diễn tập luồng tri thức trên dữ liệu mẫu (xem đầu tệp).')
    ap.add_argument('--thu-muc', help='thư mục diễn tập (mặc định: thư mục tạm mới)')
    ap.add_argument('--khong-ai', action='store_true', help='chỉ dựng bằng chứng, không gọi đầu não')
    ap.add_argument('--model', default='claude-opus-5-5')
    a = ap.parse_args()
    rc, claude = tim_rclone(), tim_claude()
    R = os.path.abspath(a.thu_muc) if a.thu_muc else None
    if not rc and R and not drive_gia.trong_tam(R):          # Drive giả lập chỉ chạy trong thư mục tạm: dừng trước khi tạo gì
        raise SystemExit('Chưa có rclone, nên chỉ diễn tập được với Drive giả lập, mà Drive giả lập chỉ chạy trong thư mục tạm (%s). '
                         'Bỏ --thu-muc, chọn một thư mục trong thư mục tạm, hoặc cài rclone. Chưa tạo gì ở %s.' % (tempfile.gettempdir(), R))
    R = R or tempfile.mkdtemp(prefix='dien-tap-tri-thuc-')
    if os.path.isdir(R) and os.listdir(R):
        raise SystemExit('Thư mục diễn tập %s không trống.' % R)
    os.makedirs(R, exist_ok=True)
    drive, kho = os.path.join(R, 'Drive-mau', 'Cong ty'), os.path.join(R, 'Kho')
    for b in ('An', 'Binh'):
        os.makedirs(os.path.join(kho, 'Nhan-vien', b))
    print('Thư mục diễn tập:', R, '| rclone:', rc or 'không có (Drive giả lập trong tiến trình)', '| claude:', claude if not a.khong_ai else 'không gọi',
          flush=True)
    ma_drive = MaDrive()
    if rc:
        conf = os.path.join(R, 'rclone.conf')
        with open(conf, 'w', encoding='utf-8') as f:
            f.write('[tailieu]\ntype = alias\nremote = %s\n' % os.path.join(R, 'Drive-mau'))
        env = dict(os.environ, RCLONE_CONFIG=conf)

        def chay(lenh, het_gio):
            return subprocess.run(lenh, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=het_gio, creationflags=NOWIN).returncode

        def chay_ra(lenh, het_gio):
            p = subprocess.run(lenh, env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=het_gio, creationflags=NOWIN)
            return p.returncode, ma_drive.gan(lenh, p.stdout) if p.returncode == 0 else p.stdout
    else:
        cua = drive_gia.DriveGia(os.path.join(R, 'Drive-mau'), ma_tep=ma_drive.ma)
        chay, chay_ra, rc = cua.chay, cua.chay_ra, 'rclone'          # lệnh rclone phòng Drive dựng ra đi vào cửa giả, không chạy chương trình nào
        buoc('Drive giả lập trong tiến trình, không qua rclone', True, 'máy này không có rclone')

    da_bao = []
    tl = TaiLieuDrive(kho, rclone=lambda: rc, co_remote=lambda: True, remote='tailieu', chay=chay, chay_ra=chay_ra, nhat_ky=os.path.join(R, 'rclone.log'),
                      sau_keo=lambda: da_bao.append(1))
    nguon = [{'ten': 'Cong ty/' + x, 'duong': 'Cong ty/' + x, 'noi': 'toi', 'dich': x} for x in ('01_LamViec_NhanSu', '02_BaoCao_DaDuyet')]
    tl._doc_so()['nguon'] = nguon

    def dr(*p):
        return os.path.join(drive, *p)

    def keo_tren_drive(cu, moi):
        """Nhân sự kéo một file sang chỗ khác trên Drive: cùng File ID, giờ sửa không đổi."""
        os.makedirs(os.path.dirname(dr(*moi)), exist_ok=True)
        os.replace(dr(*cu), dr(*moi))
        ma_drive.keo('/'.join(('Cong ty',) + cu), '/'.join(('Cong ty',) + moi))

    LAM = ('01_LamViec_NhanSu', 'An')
    p1, p2, p3 = LAM + ('1_DangLam', TEN), LAM + ('2_ChoDuyet', TEN), LAM + ('3_DaXong', TEN_MOI)
    viet_docx(dr(*p1), BAN_1, luc('2026-11-10 15:20'))
    viet_docx(dr(*(LAM + ('1_DangLam', 'Bang luong T11.docx'))), LUONG, luc('2026-11-11 09:00'))
    tl._keo_het(rc, nguon, luc('2026-11-10 17:00'))
    keo_tren_drive(p1, p2)
    tl._keo_het(rc, nguon, luc('2026-11-11 09:00'))
    viet_docx(dr('02_BaoCao_DaDuyet', 'BaoGia', TEN), BAN_1, luc('2026-11-12 08:45'), them=True)
    tl._keo_het(rc, nguon, luc('2026-11-12 21:30'))
    viet_docx(dr(*p2), BAN_2, luc('2026-11-18 09:30'))
    tl._keo_het(rc, nguon, luc('2026-11-18 12:00'))
    viet_docx(dr(*p2), BAN_3, luc('2026-11-18 15:10'))
    tl._keo_het(rc, nguon, luc('2026-11-18 21:30'))
    keo_tren_drive(p2, p3)
    tl._keo_het(rc, nguon, luc('2026-11-19 21:30'))

    so = phien_ban.doc(kho)
    fid = ma_drive.tep['/'.join(('Cong ty',) + p3)]
    t = so['tep'].get(fid) or {'ban': []}
    bs = t['ban']
    buoc('Sổ phiên bản theo File ID: một file, ba phiên bản (10/11, 18/11 09:30, 18/11 15:10) dù đã đổi chỗ hai lần và đổi tên',
         [tri_thuc.doc_dong(os.path.join(kho, v['tep'])) for v in bs] == [BAN_1, BAN_2, BAN_3], '%s: %d phiên bản' % (fid, len(bs)))
    buoc('Hai lần sửa trong cùng ngày 18/11 đều còn (hai bản chép khác nhau, SHA-256 khớp sổ)',
         len(bs) == 3 and bs[1]['sha'] != bs[2]['sha'] and all(phien_ban.ban_dung(kho, v) for v in bs))
    cu18 = os.path.join(kho, 'Luu-tru', '_Drive-cu', '2026-11-18', *p2)
    buoc('Để so: Luu-tru\\_Drive-cu\\2026-11-18 chỉ còn một bản cũ cho đường dẫn đó', os.path.isfile(cu18),
         'bản trong _Drive-cu: %s' % ('bản 2' if os.path.isfile(cu18) and tri_thuc.doc_dong(cu18) == BAN_2 else 'bản 1' if os.path.isfile(cu18) else 'không có'))
    ngan = [[(o['tt'], o['kho'].split(os.sep)[-1]) for o in v['o']] for v in bs]
    buoc('Ngăn theo từng phiên bản: bản 1 Đang làm → Chờ duyệt; bản 3 Chờ duyệt → Đã xong (tên mới)',
         ngan == [[('dang-lam', TEN), ('cho-duyet', TEN)], [('cho-duyet', TEN)], [('cho-duyet', TEN), ('da-xong', TEN_MOI)]], ngan)
    buoc('Drive mẫu không bị đổi (máy chủ chỉ đọc)', tri_thuc.doc_dong(dr(*p3)) == BAN_3 and tri_thuc.doc_dong(dr('02_BaoCao_DaDuyet', 'BaoGia', TEN)) == BAN_1
         and not os.path.exists(dr(*p1)) and not os.path.exists(dr(*p2)))
    db = os.path.join(kho, '_DAU-NAO', 'Nhat-ky', 'muc-luc.db')
    _them, _gach, tong = tai_lieu.quet(kho, db)
    buoc('Sổ mục lục lập chỉ mục tài liệu đang có (báo giá ở ngăn mới, bản đã duyệt, bảng lương)', tong == 3, '%d tài liệu' % tong)

    muc = tri_thuc.bang_chung(kho, db, CAU[0][1])
    tt = [(m['ma'], m['fid'] == fid, '%d/%d' % (m['n'], m['tong']), m['trang_thai'], m['khop'], m['kieu_khop'], m['duyet']) for m in muc]
    buoc('Bằng chứng: ba phiên bản cùng File ID, trạng thái từng bản, bản đã duyệt trùng chữ bản 1 (khác byte)',
         tt == [('N1', True, '1/3', 'cho-duyet', '', '', ['N4']), ('N2', True, '2/3', 'cho-duyet', '', '', []), ('N3', True, '3/3', 'da-xong', '', '', []),
                ('N4', False, '1/1', 'da-duyet', 'N1', 'chu', [])], tt)
    buoc('Bằng chứng: chỗ đổi giữa từng cặp phiên bản liền nhau', {'- Tổng giá trị dự kiến: 1.131.000.000 đ', '+ Tổng giá trị dự kiến: 1.155.000.000 đ'}
         <= {'%s %s' % x for x in muc[1]['khac']} and {'- 3. Sắt vụn: 9.500 đ/kg, khối lượng dự kiến 30.000 kg', '+ 3. Sắt vụn: 9.800 đ/kg, khối lượng dự kiến 30.000 kg'}
         <= {'%s %s' % x for x in muc[2]['khac']})
    buoc('Bảng lương không vào bằng chứng của câu hỏi về báo giá', not any('luong' in tai_lieu.chuan(m['ten']) for m in muc))
    lech = {k: [(m['ma'], m['n'], m['trang_thai'], m['khop']) for m in tri_thuc.bang_chung(kho, db, c)] for k, c, _s in CAU}
    goc_tt = [(m['ma'], m['n'], m['trang_thai'], m['khop']) for m in muc]
    buoc('Mọi câu hỏi về báo giá ra cùng bộ bằng chứng', all(v == goc_tt for v in lech.values()), {k: v for k, v in lech.items() if v != goc_tt})
    loi = tri_thuc.loi_hoi(CAU[0][1], muc)
    buoc('Lời cho đầu não ghi File ID, phiên bản n/tổng, trạng thái từng bản, Đã xong không phải đã duyệt',
         fid in loi and 'Phiên bản: 3/3' in loi and 'Đã xong (chưa phải đã duyệt)' in loi and 'cùng chữ bên trong' in loi and 'thực lĩnh' not in loi)
    tai_lieu.PHAN_QUYEN = lambda: {'Binh': ['Hợp đồng']}
    tai_lieu.DRIVE_CHUNG = lambda: ['02_BaoCao_DaDuyet']
    mb = tri_thuc.bang_chung(kho, db, CAU_BINH, nguoi='Binh')
    loi_b = tri_thuc.loi_hoi(CAU_BINH, mb)
    buoc('Quyền: bàn Binh chỉ thấy bản đã duyệt trong thư mục chung; không phiên bản nào của An vào lời cho đầu não',
         [(m['trang_thai'], m['drive']) for m in mb] == [('da-duyet', 'Drive: 02_BaoCao_DaDuyet/BaoGia')] and '1.164.000.000' not in loi_b
         and '1.155.000.000' not in loi_b and fid not in loi_b, [(m['ma'], m['trang_thai'], m['drive']) for m in mb])
    buoc('Quyền: bảng lương không bao giờ tới bàn Binh', not tri_thuc.bang_chung(kho, db, 'bảng lương tháng 11', nguoi='Binh'))
    tai_lieu.PHAN_QUYEN = tai_lieu.DRIVE_CHUNG = None

    ket = []
    ai = not a.khong_ai and bool(claude)
    nghi = httpd = goc = None
    if not ai:
        buoc('Đầu não: bỏ qua', True, '--khong-ai' if a.khong_ai else 'không thấy Claude CLI')
    else:
        def nghi(loi):
            p = subprocess.run([claude, '-p', '--tools', '', '--restricted', '--strict-mcp-config', '--model', a.model], input=loi.encode('utf-8'),
                               cwd=R, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=420, creationflags=NOWIN)
            out = p.stdout.decode('utf-8', 'replace')
            return (out, '') if p.returncode == 0 and out.strip() else ('', 'Claude dừng (mã %d)' % p.returncode)
        # bàn Binh trước, khi các hàm quyền còn là của diễn tập; máy chủ diễn tập nạp sau sẽ đặt lại các hàm đó theo cấu hình của nó
        tai_lieu.PHAN_QUYEN = lambda: {'Binh': ['Hợp đồng']}
        tai_lieu.DRIVE_CHUNG = lambda: ['02_BaoCao_DaDuyet']
        r = tri_thuc.hoi(kho, db, CAU_BINH, nghi, nguoi='Binh')
        tai_lieu.PHAN_QUYEN = tai_lieu.DRIVE_CHUNG = None
        so = so_trong(r['tra_loi'])
        buoc('Hỏi (bàn Binh): ' + CAU_BINH, r['xac_minh'] and '1131000000' in so and not so & {'1164000000', '1155000000'},
             'dẫn %s; kiểm %s; %d lần' % (r['kiem']['dan'], {k: v for k, v in r['kiem'].items() if v and k not in ('hop_le', 'dan')}, r['lan']))
        ket.append({'ai': 'bàn Binh (gọi thẳng tri_thuc.hoi)', 'cau': CAU_BINH, 'tra_loi': r['tra_loi'] or r['loi'], 'kiem': r['kiem'], 'nguon': r['nguon']})
        srv, httpd, goc = may_chu_dien_tap(R, kho)
        buoc('Máy chủ diễn tập: kho mẫu, sổ mục lục của nó là sổ vừa lập, kho tri thức bật', os.path.normcase(srv.KHO) == os.path.normcase(kho)
             and os.path.normcase(srv.TL_DB) == os.path.normcase(db) and srv.tri_thuc_bat(), goc)
        by = {m['ma']: m for m in muc}
        for k, cau, mong in CAU:
            t0 = time.time()
            ma, j = hoi_trang(goc, cau)
            tl_j = j.get('tri_thuc') or {}
            kiem = tl_j.get('kiem') or {}
            chu = j.get('answer') or j.get('error') or ''
            phan = chu.split('\n\nNguồn (máy ghi theo mã bằng chứng):\n')
            so = so_trong(phan[0].split('\n\nMáy kiểm chưa đạt')[0])
            ok = (ma == 200 and tl_j.get('xac_minh') is True and kiem.get('hop_le') and all(x in so for x in mong) and len(phan) == 2 and fid in phan[1]
                  and 'Dữ liệu Drive tính tới lượt kéo thành công lúc 19/11/2026 21:30.' in chu)
            if k == 'duyet':
                ok = ok and {'N1', 'N4'} <= set(kiem.get('dan', []))
            if k in ('nguon', 'trong-ngay'):
                ok = ok and {'N2', 'N3'} <= set(kiem.get('dan', []))
            if k == 'hieu-luc':
                ok = ok and not re.search(r'(đang có hiệu lực là|là bản đang có hiệu lực|bản có hiệu lực là)', phan[0], re.I)
            buoc('Hỏi Claude trên trang: ' + cau, ok, 'dẫn %s; kiểm %s; %.0f giây' % (kiem.get('dan'), {x: v for x, v in kiem.items() if v and x not in ('hop_le', 'dan')},
                                                                                     time.time() - t0))
            ket.append({'ai': 'người điều hành (POST /api/ask)', 'cau': cau, 'tra_loi': chu, 'kiem': kiem, 'nguon': phan[1].split('\n') if len(phan) == 2 else []})
        _ = by

    # Giai đoạn B (20/11): người duyệt rút bản đã duyệt khỏi ngăn đã duyệt, An soạn một hợp đồng mới, phòng kế toán đưa một báo cáo đã duyệt khác lên
    viet_docx(dr(*BC), BAO_CAO, luc('2026-11-20 07:30'))
    os.remove(dr('02_BaoCao_DaDuyet', 'BaoGia', TEN))
    viet_docx(dr(*HD), HOP_DONG, luc('2026-11-20 10:15'))
    tl._keo_het(rc, nguon, luc('2026-11-20 21:30'))
    so = phien_ban.doc(kho)
    fduyet, fhd = ma_drive.tep['Cong ty/02_BaoCao_DaDuyet/BaoGia/' + TEN], ma_drive.tep['/'.join(('Cong ty',) + HD)]
    td, th = so['tep'].get(fduyet) or {'ban': []}, so['tep'].get(fhd) or {'ban': []}
    buoc('Sổ phiên bản: bản đã duyệt bị rút ghi là không còn trên Drive lúc 20/11 21:30, phiên bản cũ vẫn giữ nguyên; hợp đồng mới có phiên bản 1 ở Đang làm',
         td.get('mat') == int(luc('2026-11-20 21:30')) and len(td['ban']) == 1 and phien_ban.ban_dung(kho, td['ban'][0]) and len(so['tep'][fid]['ban']) == 3
         and [[o['tt'] for o in v['o']] for v in th['ban']] == [['dang-lam']] and tri_thuc.doc_dong(os.path.join(kho, th['ban'][0]['tep'])) == HOP_DONG,
         'mất lúc %s; hợp đồng %d phiên bản' % (td.get('mat'), len(th['ban'])))
    rut = glob.glob(os.path.join(kho, 'Luu-tru', '_Drive-rut', '*', '02_BaoCao_DaDuyet', 'BaoGia', TEN))
    buoc('Kho: bản đã duyệt bị rút được chuyển sang Luu-tru\\_Drive-rut (không xoá), không còn trong ngăn đã duyệt của kho',
         len(rut) == 1 and tri_thuc.doc_dong(rut[0]) == BAN_1 and not os.path.exists(os.path.join(kho, td['ban'][0]['o'][-1]['kho'])) if td['ban'] else False, rut)
    buoc('Sau mỗi lượt kéo, phòng Tài Liệu Drive báo sổ mục lục quét lại ngay (7 lượt kéo, 7 lần báo)', len(da_bao) == 7, len(da_bao))
    buoc('Lượt kéo gần nhất ghi đúng lúc và xong (câu trả lời ghi tài liệu tính tới lúc nào)', tri_thuc.lan_keo(kho) == (luc('2026-11-20 21:30'), 0), tri_thuc.lan_keo(kho))

    def rut_dung(ms):
        md, mb = [m for m in ms if m['fid'] == fduyet], [m for m in ms if m['fid'] == fid]
        return (len(md) == 1 and md[0]['trang_thai'] == 'da-rut' and (md[0]['rut'] or ('', ''))[1] == 'xoa' and md[0]['mat'] == int(luc('2026-11-20 21:30'))
                and [m['trang_thai'] for m in mb] == ['cho-duyet', 'cho-duyet', 'da-xong'] and mb[0]['tung_duyet'] == [md[0]['ma']]
                and not any(m['duyet'] or m['trang_thai'] == 'da-duyet' for m in ms) and 'KHÔNG còn là bản đã duyệt' in tri_thuc.chu_bang_chung(ms))

    def tom(ms):
        return [(m['ma'], m['fid'][:9], m['trang_thai'], m['duyet'], m['tung_duyet'], (m['rut'] or ('', ''))[1]) for m in ms]
    CAU_RUT, CAU_HD = CAU_B[0][1], CAU_B[2][1]
    m_truoc = tri_thuc.bang_chung(kho, db, CAU_RUT)
    buoc('Trước khi sổ mục lục quét lại: bản đã duyệt bị rút hiện là "đã bị rút", không còn bản nào được tính là đã duyệt', rut_dung(m_truoc), tom(m_truoc))
    _them, _gach, tong = tai_lieu.quet(kho, db)
    buoc('Sổ mục lục quét lại: bỏ bản đã rút, thêm hợp đồng mới và báo cáo mới', tong == 4, '%d tài liệu' % tong)
    m_sau = tri_thuc.bang_chung(kho, db, CAU_RUT)
    buoc('Sau khi quét lại: vẫn đúng như trên (lịch sử phiên bản không mất, không dùng bản cũ như bản đã duyệt)', rut_dung(m_sau), tom(m_sau))
    mh = [m for m in tri_thuc.bang_chung(kho, db, CAU_HD) if m['fid'] == fhd]
    buoc('Tài liệu mới vào bằng chứng: hợp đồng phiên bản 1/1, Đang làm, không phải bản đã duyệt',
         [(m['n'], m['tong'], m['trang_thai'], m['duyet']) for m in mh] == [(1, 1, 'dang-lam', [])], [(m['ma'], m['n'], m['tong'], m['trang_thai']) for m in mh])
    quyen_cu = (tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_CHUNG)
    tai_lieu.PHAN_QUYEN = lambda: {'Binh': ['Hợp đồng']}
    tai_lieu.DRIVE_CHUNG = lambda: ['02_BaoCao_DaDuyet']
    mb2 = tri_thuc.bang_chung(kho, db, CAU_BINH, nguoi='Binh')
    loi_b2 = tri_thuc.loi_hoi(CAU_BINH, mb2) if mb2 else ''
    buoc('Quyền sau khi rút: bàn Binh không thấy bản nào là đã duyệt, không thấy phiên bản báo giá nào của An, không thấy bảng lương '
         '(hợp đồng thì thấy: bàn Binh được giao mục Hợp đồng)',
         not any(m['trang_thai'] == 'da-duyet' or m['fid'] == fid for m in mb2) and '1.164.000.000' not in loi_b2 and 'thực lĩnh' not in loi_b2,
         [(m['ma'], m['fid'][:9], m['trang_thai'], m['drive']) for m in mb2])
    tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_CHUNG = quyen_cu

    if ai:
        for k, cau, mong in CAU_B:
            t0 = time.time()
            ma, j = hoi_trang(goc, cau)
            kiem = (j.get('tri_thuc') or {}).get('kiem') or {}
            bc = {m['fid']: m['ma'] for m in (j.get('tri_thuc') or {}).get('bang_chung') or []}
            chu = j.get('answer') or j.get('error') or ''
            phan = chu.split('\n\nNguồn (máy ghi theo mã bằng chứng):\n')
            than = phan[0].split('\n\nMáy kiểm chưa đạt')[0]
            ok = (ma == 200 and (j.get('tri_thuc') or {}).get('xac_minh') is True and kiem.get('hop_le') and all(x in so_trong(than) for x in mong) and len(phan) == 2
                  and 'Dữ liệu Drive tính tới lượt kéo thành công lúc 20/11/2026 21:30.' in chu)
            if k == 'rut':
                ok = ok and bc.get(fduyet) in kiem.get('dan', []) and 'rút' in than.lower()
            if k == 'hop-dong':
                ok = ok and fhd in phan[1] and bc.get(fhd) in kiem.get('dan', [])
            buoc('Hỏi Claude trên trang sau khi rút và có tài liệu mới: ' + cau, ok,
                 'dẫn %s; kiểm %s; %.0f giây' % (kiem.get('dan'), {x: v for x, v in kiem.items() if v and x not in ('hop_le', 'dan')}, time.time() - t0))
            ket.append({'ai': 'người điều hành (POST /api/ask), giai đoạn B', 'cau': cau, 'tra_loi': chu, 'kiem': kiem,
                        'nguon': phan[1].split('\n') if len(phan) == 2 else []})
        tai_lieu.PHAN_QUYEN = lambda: {'Binh': ['Hợp đồng']}
        tai_lieu.DRIVE_CHUNG = lambda: ['02_BaoCao_DaDuyet']
        try:
            r = tri_thuc.hoi(kho, db, CAU_BINH, nghi, nguoi='Binh')
        finally:
            tai_lieu.PHAN_QUYEN, tai_lieu.DRIVE_CHUNG = quyen_cu
        so_b = so_trong(r['tra_loi'])
        ok = not so_b & {'1164000000', '1155000000'} and (not r['bang_chung'] or r['xac_minh'])
        if any(m['fid'] == fduyet for m in mb2):
            ok = ok and bool(r['tra_loi']) and 'rút' in r['tra_loi'].lower()
        buoc('Hỏi (bàn Binh) sau khi rút: ' + CAU_BINH, ok, 'dẫn %s; %d lần; %s' % (r['kiem'].get('dan') if r['kiem'] else None, r['lan'], (r['tra_loi'] or r['loi'] or '')[:160]))
        ket.append({'ai': 'bàn Binh (gọi thẳng tri_thuc.hoi), giai đoạn B', 'cau': CAU_BINH, 'tra_loi': r['tra_loi'] or r['loi'], 'kiem': r['kiem'], 'nguon': r['nguon']})
        httpd.shutdown()
    dat = sum(1 for x in KQ if x['dat'])
    with open(os.path.join(R, 'ket-qua.json'), 'w', encoding='utf-8') as f:
        json.dump({'buoc': KQ, 'hoi': ket, 'bang_chung': [{x: m[x] for x in ('ma', 'ten', 'fid', 'n', 'tong', 'drive', 'trang_thai', 'khop', 'kieu_khop', 'duyet', 'sha')}
                                                          for m in muc]}, f, ensure_ascii=False, indent=1)
    with open(os.path.join(R, 'ket-qua.md'), 'w', encoding='utf-8') as f:
        f.write('# Diễn tập luồng tri thức (dữ liệu mẫu)\n\n%d/%d bước đạt.\n\n' % (dat, len(KQ)))
        for x in KQ:
            f.write('- %s %s%s\n' % ('ĐẠT' if x['dat'] else 'KHÔNG ĐẠT', x['buoc'], ('  | ' + str(x['chi_tiet'])[:300]) if x['chi_tiet'] != '' else ''))
        for x in ket:
            f.write('\n## %s (%s)\n\n%s\n\nKiểm: %s\n' % (x['cau'], x['ai'], x['tra_loi'], json.dumps(x['kiem'], ensure_ascii=False)))
    print('%d/%d bước đạt. Kết quả: %s' % (dat, len(KQ), os.path.join(R, 'ket-qua.md')), flush=True)
    return 0 if dat == len(KQ) else 1


if __name__ == '__main__':
    sys.exit(main())
