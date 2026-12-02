# -*- coding: utf-8 -*-
"""Thử tải "rất nhiều tài liệu": dựng một kho giả N tệp trong thư mục tạm rồi đo từng khâu của máy chủ bằng chính hàm Python của nó.

    python cong-cu/thu-tai.py --so-tep 5000 [--goc <thư mục trong thư mục tạm>] [--ban 20] [--ti-le-drive 0.2] [--kich-thuoc 0] [--ra kq.json] [--giu]

Không mở cổng, không gọi Claude, không gọi rclone hay Google: Drive là cửa giả lập cong-cu/drive_gia.py trên một thư mục mẫu. Kho giả, APPDATA,
LOCALAPPDATA đều nằm trong --goc, và --goc phải nằm trong thư mục tạm của hệ điều hành (như Drive giả); kho thật không bao giờ bị đụng.
OCR tắt khi đo (một ảnh chừng 15 giây trên máy host: ghi thành ước tính), markitdown, pypdf dùng nếu máy có. Kho giả: docx, xlsx, pdf, ảnh,
thư mục sâu 5-8 cấp, tên tiếng Việt có dấu, chia cho --ban bàn; --ti-le-drive phần tệp nằm trên Drive giả. --khong-markitdown: tắt markitdown
(từ B33d máy chủ đọc docx, xlsx thẳng từ tệp nén, markitdown chỉ dự phòng; trước đó nó chiếm gần hết nhân máy cho mỗi tệp). --kich-thuoc B: ảnh nở tới B byte
(tệp thưa trên Linux; trên Windows là byte 0 thật, tốn đĩa). Đo xong xoá kho giả, trừ khi --giu. In và ghi JSON kết quả (--ra).
Chạy nặng (30.000 tệp trở lên) trên máy host: giữ khoá bộ kiểm và chạy ở mức ưu tiên thấp (start /low /wait).
"""
import argparse, gc, hashlib, importlib.util, json, math, os, random, shutil, statistics, sys, tempfile, time, zipfile  # noqa: E401

GOC_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAU_MOC = '.thu-tai'      # tệp đánh dấu thư mục do công cụ này tạo: chỉ thư mục có nó mới được xoá
BAN = ['An', 'Bình', 'Cường', 'Dũng', 'Giang', 'Hà', 'Nhân viên C', 'Hạnh', 'Hoà', 'Hùng', 'Khánh', 'NhanvienD', 'Linh', 'Long', 'Mai', 'NhanvienE', 'Nam', 'Ngọc',
       'Phúc', 'Quang', 'Sơn', 'Tâm', 'Thảo', 'Trang', 'Tuấn', 'Vân', 'Việt', 'Yến']
KHACH = ['Cơ khí Minh Long', 'Thép Hoà Phát Đông Nam', 'Nhựa Bình Minh', 'Giấy Sài Gòn', 'Đồng Tiến Phát', 'Nhôm Việt Nhật', 'Phế liệu Thành Đạt',
         'Xây dựng Phú Mỹ', 'Vận tải Hùng Vương', 'Điện cơ Thống Nhất', 'Bao bì Tân Tiến', 'Môi trường Xanh']
THU = ['Năm 2026', 'Tháng %02d', 'Khách hàng', 'Hồ sơ đã ký', 'Bản gốc', 'Lưu tạm', 'Đối chiếu', 'Chứng từ', 'Gửi phòng mua', 'Bản scan']
LOAI = [('docx', 35, 'Hợp đồng mua bán phế liệu'), ('xlsx', 25, 'Báo giá thu mua'), ('pdf', 25, 'Biên bản giao nhận'), ('jpg', 15, 'Ảnh phiếu cân')]
TEN_LOAI = {k: t for k, _, t in LOAI}
KIEU = [k for k, w, _ in LOAI for _ in range(w)]


def viec_chu(r, i):
    k = r.choice(KHACH)
    return k, ['%s SỐ HĐ-%d/2026' % (LOAI[i % 3][2].upper(), i), 'Kính gửi: Công ty TNHH %s' % k,
               'Ngày %d/%d/2026, hai bên thống nhất khối lượng %d kg, đơn giá %d đ/kg.' % (r.randint(1, 28), r.randint(1, 12), r.randint(100, 90000), r.randint(5, 250) * 1000),
               'Dự án: Thu gom kho số %d' % r.randint(1, 60)]


def _x(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


CT = ('<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>%s</Types>')
REL = ('<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
       '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="%s"/></Relationships>')
OX = 'application/vnd.openxmlformats-officedocument.'


def viet_docx(p, dong):
    with zipfile.ZipFile(p, 'w') as z:
        z.writestr('[Content_Types].xml', CT % ('<Override PartName="/word/document.xml" ContentType="%swordprocessingml.document.main+xml"/>' % OX))
        z.writestr('_rels/.rels', REL % 'word/document.xml')
        z.writestr('word/document.xml', '<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
                   + ''.join('<w:p><w:r><w:t>%s</w:t></w:r></w:p>' % _x(d) for d in dong) + '</w:body></w:document>')


def viet_xlsx(p, dong):
    with zipfile.ZipFile(p, 'w') as z:
        z.writestr('[Content_Types].xml', CT % ('<Override PartName="/xl/workbook.xml" ContentType="%sspreadsheetml.sheet.main+xml"/>'
                                                '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="%sspreadsheetml.worksheet+xml"/>'
                                                '<Override PartName="/xl/sharedStrings.xml" ContentType="%sspreadsheetml.sharedStrings+xml"/>' % (OX, OX, OX)))
        z.writestr('_rels/.rels', REL % 'xl/workbook.xml')
        z.writestr('xl/workbook.xml', '<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                   'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels', '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
                   '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/sharedStrings" Target="sharedStrings.xml"/></Relationships>')
        z.writestr('xl/sharedStrings.xml', '<?xml version="1.0" encoding="UTF-8"?><sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                   + ''.join('<si><t>%s</t></si>' % _x(d) for d in dong) + '</sst>')
        z.writestr('xl/worksheets/sheet1.xml', '<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
                   + ''.join('<row r="%d"><c r="A%d" t="s"><v>%d</v></c></row>' % (i + 1, i + 1, i) for i in range(len(dong))) + '</sheetData></worksheet>')


def viet_pdf(p, dong):
    """PDF một trang có lớp chữ (không dấu: phông chuẩn của PDF không có chữ Việt)."""
    import unicodedata
    tho = [unicodedata.normalize('NFKD', d.replace('đ', 'd').replace('Đ', 'D')).encode('ascii', 'ignore').decode().replace('(', '').replace(')', '').replace('\\', '')
           for d in dong]
    noi = 'BT /F1 11 Tf 40 780 Td ' + ' '.join('(%s) Tj 0 -16 Td' % d for d in tho) + ' ET'
    obj = ['<< /Type /Catalog /Pages 2 0 R >>', '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
           '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>',
           '<< /Length %d >>\nstream\n%s\nendstream' % (len(noi), noi), '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
    b, vt = b'%PDF-1.4\n', []
    for i, o in enumerate(obj):
        vt.append(len(b))
        b += ('%d 0 obj\n%s\nendobj\n' % (i + 1, o)).encode('latin-1')
    x = len(b)
    b += ('xref\n0 %d\n0000000000 65535 f \n' % (len(obj) + 1) + ''.join('%010d 00000 n \n' % v for v in vt)
          + 'trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(obj) + 1, x)).encode('latin-1')
    with open(p, 'wb') as f:
        f.write(b)


def viet_anh(p, r, kich):
    with open(p, 'wb') as f:
        f.write(b'\xff\xd8\xff\xe0\x00\x10JFIF\x00' + r.randbytes(200) + b'\xff\xd9')
        if kich > f.tell():
            f.truncate(kich)


def viet(p, kieu, dong, r, kich=0):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if kieu == 'docx':
        viet_docx(p, dong)
    elif kieu == 'xlsx':
        viet_xlsx(p, dong)
    elif kieu == 'pdf':
        viet_pdf(p, dong)
    else:
        viet_anh(p, r, kich)


def thu_muc_sau(r, sau):
    """`sau` thư mục con lồng nhau, tên tiếng Việt có dấu."""
    ra = []
    for j in range(sau):
        t = THU[(j + r.randint(0, 3)) % len(THU)]
        ra.append(t % r.randint(1, 12) if '%' in t else t + (' %d' % r.randint(1, 9) if j >= 2 else ''))
    return ra


def sinh(goc, n, so_ban, ti_le_drive, kich, r):
    """Dựng kho giả và Drive giả. Trả về (kho, gốc Drive giả, tệp ở kho, tệp trên Drive, mã phiếu Gửi lên)."""
    kho, dg = os.path.join(goc, 'Kho'), os.path.join(goc, 'Drive-mau')
    ban = BAN[:so_ban] + ['Bàn %02d' % i for i in range(len(BAN), so_ban)]
    for b in ban:
        os.makedirs(os.path.join(kho, 'Nhan-vien', b), exist_ok=True)
    os.makedirs(os.path.join(kho, '_DAU-NAO', 'Bao-cao'), exist_ok=True)
    nd = int(n * ti_le_drive)
    tk, td, gl = [], [], []
    for i in range(n):
        kieu = KIEU[i % len(KIEU)]
        khach, dong = viec_chu(r, i)
        b = ban[i % len(ban)]
        sau = r.randint(5, 8)                    # tổng số cấp dưới gốc kho (hay gốc Drive)
        if i < nd:      # Drive: Cong ty/01_LamViec_NhanSu/<bàn>/<ngăn>/... như cây Drive của công ty
            p = os.path.join(dg, 'Cong ty', '01_LamViec_NhanSu', b, r.choice(('1_DangLam', '2_ChoDuyet', '3_DaXong')), *thu_muc_sau(r, sau - 4),
                             '%s %s %s số %d.%s' % (TEN_LOAI[kieu], b, khach, i, kieu))
            td.append(p)
        elif i % 7 == 0:
            p = os.path.join(kho, 'Chung', *thu_muc_sau(r, sau - 1), '%s chung %s số %d.%s' % (TEN_LOAI[kieu], khach, i, kieu))
            tk.append(p)
        elif i % 5 == 1:    # bàn đổ lên qua "Gửi lên máy chủ" của Bàn Việc: tệp vào Gui-len, kèm phiếu giao dịch trong _hop-thu\gui-len
            con = thu_muc_sau(r, sau - 3)
            ten = '%s %s số %d.%s' % (TEN_LOAI[kieu], khach, i, kieu)
            p = os.path.join(kho, 'Nhan-vien', b, 'Gui-len', *con, ten)
            tk.append(p)
            viet(p, kieu, dong, r, kich)
            ma = '%s-%08x' % (time.strftime('%Y%m%d-%H%M%S'), i)
            with open(p, 'rb') as f:
                sha = hashlib.sha256(f.read()).hexdigest()
            ph = os.path.join(kho, 'Nhan-vien', b, '_hop-thu', 'gui-len', ma + '.json')
            os.makedirs(os.path.dirname(ph), exist_ok=True)
            with open(ph, 'w', encoding='utf-8') as f:
                json.dump({'ma': ma, 'duong': '/'.join(con + [ten]), 'sha256': sha, 'size': os.path.getsize(p), 'luc': time.time()}, f, ensure_ascii=False)
            gl.append(ma)
            continue
        else:
            p = os.path.join(kho, 'Nhan-vien', b, *thu_muc_sau(r, sau - 2), '%s %s số %d.%s' % (TEN_LOAI[kieu], khach, i, kieu))
            tk.append(p)
        viet(p, kieu, dong, r, kich)
    return kho, dg, tk, td, gl


def bo_nho():
    """(bộ nhớ đang dùng, đỉnh) của tiến trình, byte. Windows: GetProcessMemoryInfo; nơi khác: /proc và getrusage."""
    if os.name == 'nt':
        import ctypes
        from ctypes import wintypes

        class PMC(ctypes.Structure):
            _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD)] + [(t, ctypes.c_size_t) for t in (
                'PeakWorkingSetSize', 'WorkingSetSize', 'QuotaPeakPagedPoolUsage', 'QuotaPagedPoolUsage', 'QuotaPeakNonPagedPoolUsage',
                'QuotaNonPagedPoolUsage', 'PagefileUsage', 'PeakPagefileUsage')]
        c = PMC()
        c.cb = ctypes.sizeof(c)
        k32 = ctypes.WinDLL('kernel32')
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        ps = ctypes.WinDLL('psapi')
        ps.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
        ps.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(c), c.cb)
        return c.WorkingSetSize, c.PeakWorkingSetSize
    import resource
    try:
        with open('/proc/self/statm') as f:
            dang = int(f.read().split()[1]) * os.sysconf('SC_PAGE_SIZE')
    except OSError:
        dang = 0
    return dang, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == 'darwin' else 1024)


KQ = {}


def _ghi_do(ten, t, c):
    dang, dinh = bo_nho()
    KQ[ten] = {'giay': round(t, 3), 'cpu': round(c, 3), 'ram_mb': round(dang / 2**20, 1), 'dinh_mb': round(dinh / 2**20, 1)}
    print('%-36s %9.2f s  cpu %8.2f s  ram %7.1f MB  dinh %7.1f MB' % (ten, t, c, dang / 2**20, dinh / 2**20), flush=True)


def do(ten, f):
    """Đo một khâu: giây đồng hồ, giây CPU, bộ nhớ sau khâu và đỉnh tới lúc đó (MB). Ghi vào KQ[ten]; trả về kết quả của f."""
    gc.collect()
    t0, c0 = time.perf_counter(), time.process_time()
    ra = f()
    _ghi_do(ten, time.perf_counter() - t0, time.process_time() - c0)
    return ra


def doi_1pt(r, ds, k):
    """Thêm k tệp mới cạnh các tệp có sẵn và sửa k tệp có sẵn (nội dung khác, giờ sửa mới). Trả về (thêm, sửa)."""
    them = []
    for j in range(k):
        cu = ds[r.randrange(len(ds))]
        kieu = os.path.splitext(cu)[1][1:]
        p = os.path.join(os.path.dirname(cu), 'Bổ sung %d mới.%s' % (j, kieu))
        viet(p, kieu, viec_chu(r, 10**7 + j)[1], r)
        them.append(p)
    sua = r.sample(ds, min(k, len(ds)))
    sau = time.time() + 5
    for p in sua:
        viet(p, os.path.splitext(p)[1][1:], viec_chu(r, r.randint(10**8, 10**9))[1] + ['Sửa lại lần hai'], r)
        os.utime(p, (sau, sau))
    return them, sua


def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding='utf-8', errors='replace')     # cửa sổ cmd cp1252 không in được chữ Việt
        except (AttributeError, ValueError):
            pass
    a = argparse.ArgumentParser(description='Thử tải kho giả nhiều tài liệu (chỉ trong thư mục tạm).')
    a.add_argument('--so-tep', type=int, required=True)
    a.add_argument('--goc')
    a.add_argument('--ban', type=int, default=20)
    a.add_argument('--ti-le-drive', type=float, default=0.2)
    a.add_argument('--kich-thuoc', type=int, default=0)
    a.add_argument('--ra')
    a.add_argument('--giu', action='store_true')
    a.add_argument('--khong-markitdown', action='store_true')
    a.add_argument('--gia-claude', action='store_true')
    a.add_argument('--hat', type=int, default=33)
    a = a.parse_args(argv)
    goc = os.path.realpath(os.path.abspath(a.goc or os.path.join(tempfile.gettempdir(), 'thu-tai-kho-%d' % a.so_tep)))
    tam = os.path.realpath(tempfile.gettempdir())
    nc = os.path.normcase
    if os.path.splitdrive(goc)[0].lower() != os.path.splitdrive(tam)[0].lower() or os.path.commonpath([nc(tam), nc(goc)]) != nc(tam) or nc(goc) == nc(tam):
        raise SystemExit('--goc phải là thư mục con trong thư mục tạm %s' % tam)
    if os.path.exists(goc):
        if not os.path.isfile(os.path.join(goc, DAU_MOC)):
            raise SystemExit('%s đã có mà không do công cụ này tạo: không đụng' % goc)
        shutil.rmtree(goc)
    os.makedirs(goc)
    open(os.path.join(goc, DAU_MOC), 'w').close()
    try:
        return chay(a, goc, random.Random(a.hat))
    finally:
        if not a.giu:
            shutil.rmtree(goc, ignore_errors=True)


def chay(a, goc, r):
    n = a.so_tep
    print('Kho giả %d tệp tại %s' % (n, goc), flush=True)
    kho, dg, tk, td, gl = do('0 sinh kho giả', lambda: sinh(goc, n, a.ban, a.ti_le_drive, a.kich_thuoc, r))
    # máy chủ đọc cấu hình lúc nạp: trỏ mọi thứ vào thư mục tạm trước khi nạp (như tests/khung.py)
    for d in ('appdata', 'local'):
        os.makedirs(os.path.join(goc, d), exist_ok=True)
    os.environ.update(DAUNAO_KHO=kho, APPDATA=os.path.join(goc, 'appdata'), LOCALAPPDATA=os.path.join(goc, 'local'), DAUNAO_PORT='1')
    sys.path.insert(0, os.path.join(GOC_REPO, 'van-phong'))
    sp = importlib.util.spec_from_file_location('server', os.path.join(GOC_REPO, 'van-phong', 'server.py'))
    srv = importlib.util.module_from_spec(sp)
    do('0 nạp máy chủ', lambda: sp.loader.exec_module(srv))
    from thienkhu import may_chu as mc, ocr, tai_lieu, chi_muc, phien_ban, drive_nhac, hop_thu
    from thienkhu.phong.drive import TaiLieuDrive
    mc.nen.LOG = os.path.join(goc, 'server.log')
    mc.sao_luu.find_rclone = lambda: None
    mc.dong_bo.st_day = lambda *a, **k: None     # không gọi Syncthing
    ocr.co = lambda: False                 # OCR tắt: ước tính riêng (chừng 15 giây một trang trên máy host)
    if a.khong_markitdown:
        tai_lieu._MID[:] = [None]           # không cả đường dự phòng markitdown
    sp2 = importlib.util.spec_from_file_location('drive_gia_thu_tai', os.path.join(GOC_REPO, 'cong-cu', 'drive_gia.py'))
    drive_gia = importlib.util.module_from_spec(sp2)
    sp2.loader.exec_module(drive_gia)
    cua = drive_gia.DriveGia(dg, ma_tep=drive_gia.MaDrive().ma)
    tl = TaiLieuDrive(kho, rclone=lambda: 'rclone', co_remote=lambda: True, remote='tailieu', chay=cua.chay, chay_ra=cua.chay_ra,
                      nhat_ky=os.path.join(goc, 'rclone.log'))
    nguon = [{'ten': 'Cong ty/01_LamViec_NhanSu', 'duong': 'Cong ty/01_LamViec_NhanSu', 'noi': 'toi', 'dich': '01_LamViec_NhanSu'}]
    tl._doc_so()['nguon'] = nguon
    TT = {'so_tep': n, 'kho': len(tk), 'drive': len(td), 'ban': a.ban, 'ocr': 'tắt khi đo', 'markitdown': bool(tai_lieu._mid()), 'pypdf': tai_lieu._co_pdf(),
          'byte_kho_gia_mb': round(sum(os.path.getsize(p) for p in tk + td) / 2**20, 1)}

    # (1) phía máy chủ của "Gửi lên máy chủ": đọc phiếu gửi (vòng thật 10 giây một lần, tối đa 500 phiếu) và ký biên nhận (5 giây, tối đa 500)
    ll, t_now = mc.lay_lai, time.time()

    def phieu():
        k = 0
        while k < 10000 and len(ll.GD['gd']) < len(gl):
            ll.gd_phieu(t_now)
            k += 1
        return k

    def nhan():
        k = 0
        while k < 10000 and any(not v.get('bn') for v in ll.GD['gd'].values()):
            ll.gd_nhan(t_now)
            k += 1
        return k
    kp = do('1a máy chủ đọc phiếu Gửi lên', phieu)
    kn = do('1b máy chủ ký biên nhận', nhan)
    TT['gui_len'] = {'phieu': len(gl), 'luot_doc': kp, 'luot_ky': kn, 'da_ky': sum(1 for v in ll.GD['gd'].values() if v.get('bn') == 'nhan'),
                     'het_hang_giay_uoc': round(max(kp * 10, kn * 5) + KQ['1a máy chủ đọc phiếu Gửi lên']['giay'] + KQ['1b máy chủ ký biên nhận']['giay']),
                     'so_json_kb': round(os.path.getsize(ll.GD_FILE) / 1024, 1) if os.path.isfile(ll.GD_FILE) else 0}

    # (7) kéo Drive lần đầu (cửa giả: chép trên đĩa, không có mạng)
    do('7a kéo Drive lần đầu', lambda: tl._keo_het('rclone', nguon, time.time()))
    so_p = os.path.join(phien_ban.goc(kho), phien_ban.SO)
    TT['so_phien_ban'] = {'tep': len(phien_ban.doc(kho).get('tep', {})), 'json_kb': round(os.path.getsize(so_p) / 1024, 1) if os.path.isfile(so_p) else 0}

    # (2) quét kho của máy chủ
    cur = do('2a quét kho lần đầu (walk)', mc.quet.walk)
    do('2b thống kê theo bàn (stats)', lambda: mc.quet.stats(cur))
    TT['quet'] = {'tep': len(cur), 'chu_ky_giay': round(max(2.0, KQ['2a quét kho lần đầu (walk)']['giay'] * 8), 1)}

    # (3) sổ mục lục: đọc hết một lần (không giới hạn giờ) = tổng việc; rồi một lượt không đổi gì = phí cố định mỗi lượt
    db = mc.tai_lieu.TL_DB
    thay = do('3a sổ mục lục đọc hết', lambda: tai_lieu.quet(kho, db, None))
    do('3b sổ mục lục lượt không đổi', lambda: tai_lieu.quet(kho, db, 20))
    w, o = KQ['3a sổ mục lục đọc hết']['giay'], KQ['3b sổ mục lục lượt không đổi']['giay']

    # vòng thật (tl_luot): lượt TL_HAN giây đọc, còn tệp chờ thì lượt kế chạy liền; đo trên một sổ mới, cộng 1,5 giây nghỉ của vòng mỗi lượt
    db2 = os.path.join(goc, 'muc-luc-vong.db')

    def vong():
        k, cho = 0, 1
        while cho and k < 100000:
            cho = tai_lieu.quet(kho, db2, mc.tai_lieu.TL_HAN)[3]
            k += 1
        return k, cho
    luot, cho = do('3f sổ mục lục vòng thật hết hàng', vong)
    TT['so_muc_luc'] = {'thay': thay[0], 'tong': thay[2], 'db_mb': round(os.path.getsize(db) / 2**20, 1), 'tep_moi_giay': round(thay[0] / w, 1) if w else None,
                        'luot_vong': luot, 'cho_doc_cuoi': cho, 'het_hang_giay': round(KQ['3f sổ mục lục vòng thật hết hàng']['giay'] + luot * 1.5)}

    # (3) chỉ mục tri thức: lượt TOI_DA_GIAY cho tới khi hết hàng (chạy liền ở đây; vòng thật mỗi lượt cách nhau chừng 80 giây)
    gc.collect()
    luot_cm, t0, c0, kq = 0, time.perf_counter(), time.process_time(), {'con': 0}
    while luot_cm < 2000:
        kq = chi_muc.cap_nhat(kho, cho=True)
        luot_cm += 1
        if kq['con'] <= 0:
            break
    _ghi_do('3c chỉ mục tri thức hết hàng', time.perf_counter() - t0, time.process_time() - c0)
    cm_p = chi_muc._p(kho)
    TT['chi_muc'] = {'luot': luot_cm, 'con': kq['con'], 'het_hang_giay_uoc': round(luot_cm * (chi_muc.TOI_DA_GIAY + max(20, o) + 60 + 1.5)),
                     'json_kb': round(os.path.getsize(cm_p) / 1024, 1) if os.path.isfile(cm_p) else 0}

    # (4) tìm kiếm "Cần lấy giấy gì" (chỉ phần tìm, không gọi Claude)
    tg = {}
    for h in ('hợp đồng Minh Long', 'báo giá Nhựa Bình Minh tháng 11', 'HĐ-%d' % (n // 2), 'biên bản giao nhận Đồng Tiến Phát', 'thu gom kho số 17', 'xyzqk gõ bừa không có'):
        ls, ds = [], []
        for _ in range(3):
            t0 = time.perf_counter()
            ds, _chac = tai_lieu.tim(db, h, tai_lieu.SO_KET_QUA * 5)
            ls.append(time.perf_counter() - t0)
        tg[h] = {'giay': round(statistics.median(ls), 3), 'ket_qua': len(ds)}
    TT['tim'] = tg
    do('4 xử lý một phiếu xin (xu_ly)', lambda: tai_lieu.xu_ly(kho, db, BAN[0], {'hoi': 'hợp đồng Minh Long'}))

    # (5) /api/state
    s = do('5 dựng /api/state', lambda: mc.web.snapshot(0))
    TT['state_kb'] = round(len(json.dumps(s, ensure_ascii=False).encode('utf-8')) / 1024, 1)

    # thêm 1%, sửa 1% ở kho và trên Drive, rồi đo lượt sau
    them, sua = doi_1pt(r, tk, max(1, len(tk) // 100))
    kd = max(1, len(td) // 100) if td else 0
    if td:
        doi_1pt(r, td, kd)
    cur2 = do('2c quét kho lần sau (walk)', mc.quet.walk)
    TT['quet'].update(them=len(them), sua=len(sua), thay_moi=sum(1 for x in cur2 if x not in cur),
                      thay_doi=sum(1 for x in cur2 if x in cur and cur[x] != cur2[x]))
    do('2d so hai lần quét (diff)', lambda: mc.quet.diff(cur, cur2))
    do('7b kéo Drive lần sau (1% đổi)', lambda: tl._keo_het('rclone', nguon, time.time()))
    TT['drive_doi'] = kd
    TT['so_muc_luc']['luot_sau_thay'] = do('3d sổ mục lục lượt sau 1% đổi', lambda: tai_lieu.quet(kho, db, 20))[0]
    TT['chi_muc']['luot_sau'] = do('3e chỉ mục lượt sau 1% đổi', lambda: chi_muc.cap_nhat(kho, cho=True))

    # (8) đặt tên bằng Claude: đếm tệp sẽ phải gửi theo đúng luật của tai_lieu.can_gan (không gọi Claude)
    import sqlite3
    c = sqlite3.connect(db)
    can = kin = 0
    for duong, chu, khu in c.execute('SELECT tl.duong, tim.chu, tl.khu FROM tl JOIN tim ON tim.rowid = tl.id WHERE tl.gan = 0'):
        loai = tai_lieu.nhay_cam(duong, khu, chu or '') or (len((chu or '').strip()) < 40 and tai_lieu.loai_ten_duong(duong))
        kin += bool(loai)
        can += not loai
    c.close()
    tran = mc.tro_ly.TL_TRAN
    TT['dat_ten'] = {'can_claude': can, 'xep_khong_can': kin, 'goi': math.ceil(can / tai_lieu.GAN_MOI_LAN), 'goi_ca_dem': math.ceil(can / tai_lieu.GAN_CA_DEM),
                     'tran_goi_ngay': tran, 'ngay_het_hang': round(can / (tran * tai_lieu.GAN_MOI_LAN), 2) if tran else None}
    if a.gia_claude:        # chạy đúng vòng đặt tên của máy chủ (tl_gan) tới hết hàng, đầu não thay bằng hàm giả trả lời ngay
        import re as _re
        mc.tai_lieu.CLAUDE = sys.executable          # tl_gan chỉ chạy khi có tệp claude.exe

        def gia(loi, quy='so', doc_kho=True, het_gio=420):
            if not mc.tro_ly.ai_xin(quy):           # trần gọi trong ngày giữ như thật
                return '', 'chạm trần'
            return json.dumps([{'so': int(i), 'muc': 'Hợp đồng', 'ten': 'Hợp đồng giả lập số %s' % i, 'tu': 'gia lap'}
                               for i in _re.findall(r'--- Tài liệu số (\d+),', loi)], ensure_ascii=False), ''
        mc.tro_ly.dau_nao_nghi = gia
        mc.tai_lieu.TL_HONG.clear()

        def dat_ten():
            k = 0
            while k < 100000 and mc.tai_lieu.tl_gan():
                k += 1
            return k
        goi = do('8 đặt tên (Claude giả lập) hết hàng', dat_ten)
        c = sqlite3.connect(db)
        con = c.execute('SELECT COUNT(*) FROM tl WHERE gan = 0').fetchone()[0]
        c.close()                                    # Windows khoá tệp sổ đang mở: không đóng thì không dọn được kho giả
        t0 = time.perf_counter()
        ds, _chac = tai_lieu.tim(db, 'Hợp đồng giả lập số 1', tai_lieu.SO_KET_QUA * 5)
        TT['dat_ten'].update(goi_gia=goi, con_cho=con, cham_tran=mc.tro_ly.ai_xem()['ten'] >= tran if tran else False,
                             het_hang_giay_uoc_30s_moi_goi=round(goi * (30 + 15)), tim_theo_ten_moi_giay=round(time.perf_counter() - t0, 3), tim_theo_ten_moi_kq=len(ds))
    TT['gioi_han'] = {'drive_nhac_TOI_DA': drive_nhac.TOI_DA, 'hop_thu_TOI_DA_VIEC': hop_thu.TOI_DA_VIEC, 'chi_muc_TOI_DA_GIAY': chi_muc.TOI_DA_GIAY,
                      'tep_moi_ban': math.ceil(n / a.ban), 'drive_lap_giay': mc.nen.DRIVE_LAP}
    TT['ram_dinh_mb'] = round(bo_nho()[1] / 2**20, 1)
    TT['do'] = KQ
    print(json.dumps(TT, ensure_ascii=False, indent=1), flush=True)
    if a.ra:
        with open(a.ra, 'w', encoding='utf-8') as f:
            json.dump(TT, f, ensure_ascii=False, indent=1)
    return TT


if __name__ == '__main__':
    main()
