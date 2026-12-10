# -*- coding: utf-8 -*-
"""Đo sức chịu tải của sổ mục lục và ô tìm khi kho phình to (B72): chạy cong-cu/thu-tai.py trên một kho giả lộn xộn như kho thật, rồi đo thêm phần tìm.

    python cong-cu/thu-tai-kho.py --so-tep 10000 [--ra kq.json] [--gia-claude] [--ocr-python <python có EasyOCR>] [--giu-so <tệp>] [--chu-kb 20] [mọi cờ khác của thu-tai.py]

--giu-so: chép sổ mục lục của kho giả ra tệp này trước khi dọn (để thử chỉ mục, cấu hình SQLite trên đúng sổ đó mà không phải dựng lại kho).
--chu-kb N: mỗi tệp có chữ dài thêm chừng N nghìn ký tự (mặc định tệp giả chỉ vài dòng): đo khi sổ nặng như sổ của tài liệu thật.

Khác thu-tai.py ở kho giả: tên file lộn xộn kiểu người dùng đặt (viết tắt, không dấu, Scan_..., IMG_..., "- Copy", "(1)", "final"), thêm txt, PDF scan
không có lớp chữ và file lạ (.dat, .dwg, .zip, .bak, không đuôi); chữ bên trong là tiếng Việt theo từng loại giấy tờ. Đo thêm, ghi vào khoá 'kho_lon':
  tim          thời gian tìm p50, p95 (mili giây) cho câu 1 từ, câu 3 từ, câu không ra và câu khúc giữa tên (bậc LIKE), kèm bậc đã ra kết quả
  tim_khi_ghi  tìm trong lúc một lượt quét đang ghi sổ (1% tệp vừa đổi): p50, p95, chậm nhất, số lần bị khoá
  tim_khi_doc_dau  tìm trong lúc sổ đang đọc lần đầu cả kho vào một sổ mới (vừa nối Drive, vừa khôi phục): mỗi lượt quét giữ một giao dịch ghi dài
  truy_van_nen các truy vấn máy chủ chạy theo nhịp hay theo từng tệp (thống kê cho trang, hàng chờ đặt tên, tìm bản giống hệt theo mã băm...), mili giây
  state_cham   sáu hàm của máy chủ tốn giờ nhất trong một lần dựng /api/state khi máy chủ đã nhớ tạm (mili giây)
  do_tre       một file mới vào kho bao lâu thì tìm được theo chữ bên trong: giây máy chạy, số lượt quét, và lúc chậm nhất (cộng giây nghỉ của vòng)
  ocr          số tệp phải OCR (ảnh, PDF scan) và số giờ ước lượng. Có --ocr-python thì đo thật trên --ocr-mau ảnh tự vẽ (một trang A4 dày chữ);
               không thì lấy số đã đo trên máy host ghi ở ocr.GIO_TRANG (15 giây một trang)
  so           số dòng, cỡ sổ mục lục (MB), chế độ ghi của sổ (journal_mode)
Luật an toàn của thu-tai.py giữ nguyên: chỉ chạy trong thư mục tạm, không đụng kho thật, không gọi Claude, không gọi Google. Chạy 30.000 tệp trở lên
trên máy host: giữ khoá bộ kiểm, chạy ở mức ưu tiên thấp, mỗi lúc một bản.
"""
import argparse, importlib.util, json, os, re, sqlite3, subprocess, sys, threading, time, unicodedata  # noqa: E401

_sp = importlib.util.spec_from_file_location('thu_tai', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'thu-tai.py'))
tt = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(tt)

GIAY = (    # (loại giấy tờ, cách viết tắt hay gặp trong tên file, một dòng chữ riêng của loại đó)
    ('Hợp đồng mua bán', 'HDMB', 'Bên bán giao hàng tại kho bên mua, thanh toán trong 30 ngày.'),
    ('Báo giá thu mua', 'BG', 'Báo giá có hiệu lực 7 ngày kể từ ngày gửi.'),
    ('Hoá đơn giá trị gia tăng', 'HDGTGT', 'Thuế suất 8%, tổng tiền thanh toán ghi bằng chữ.'),
    ('Phiếu cân xe', 'PC', 'Trọng lượng xe và hàng, trọng lượng xe, trọng lượng hàng.'),
    ('Biên bản giao nhận', 'BBGN', 'Hai bên xác nhận đã giao đủ hàng theo phiếu cân kèm theo.'),
    ('Đối chiếu công nợ', 'DCCN', 'Số dư đầu kỳ, phát sinh trong kỳ, số dư cuối kỳ.'),
    ('Công văn đề nghị', 'CV', 'Đề nghị quý công ty xem xét và phản hồi trước ngày cuối tháng.'),
    ('Báo cáo tồn kho', 'BCTK', 'Tồn đầu, nhập, xuất, tồn cuối theo từng mặt hàng.'))
KIEU = ['docx'] * 28 + ['xlsx'] * 22 + ['pdf'] * 20 + ['txt'] * 12 + ['jpg'] * 8 + ['scan'] * 4 + ['la'] * 6     # phần trăm; scan: PDF không có lớp chữ
LA = ('.dat', '.dwg', '.zip', '.bak', '.xyz', '')
DUOI_THEM = ('', '', '', ' (1)', ' - Copy', ' final', ' FINAL sua lan 2', '_ky')
TEP = []            # tệp ở kho (không tính Drive) của lượt sinh vừa rồi: phần đo thêm lấy tên và chỗ đặt file mới từ đây
THEM = argparse.Namespace(ocr_python=None, ocr_mau=3, giu_so=None, chu_kb=0)
OCR_GIAY_TRANG = 15     # giây một trang A4 dày chữ, EasyOCR chạy CPU, đo trên máy host 23/11/2026 (ghi ở ocr.GIO_TRANG)


def khong_dau(s):
    return unicodedata.normalize('NFKD', s.replace('đ', 'd').replace('Đ', 'D')).encode('ascii', 'ignore').decode()


def ten(r, i, g, khach, kieu):
    """Tên file kiểu người dùng đặt. Số i có trong mọi tên để hai file cùng thư mục không đè nhau."""
    if kieu == 'jpg':
        return r.choice(('IMG_%05d', 'Zalo_17%08d', 'anh phieu can %d')) % i
    if kieu == 'scan':
        return r.choice(('Scan_2026%04d', 'CCF_%06d', 'scan0%d')) % i
    t = ('%s %s số %d' % (g[0], khach, i), khong_dau('%s %s %d' % (g[0], khach, i)).lower(), '%s_%s_%d' % (g[1], khong_dau(khach).replace(' ', ''), i),
         '%s-%d-2026 %s' % (g[1], i, khach.upper()), 'New Microsoft Word Document (%d)' % i,
         '%s %d' % (r.choice(('tai lieu moi', 'Untitled', 'gui anh xem', 'file')), i))[r.randrange(6)]
    return t + r.choice(DUOI_THEM)


_viet = tt.viet


AM = 'b c ch d đ g gi h kh l m n ng nh ph qu s t th tr v x'.split()
VAN = 'a an anh ao ay ăn âu e em ên i iêu inh o oa ôi ông ơ u ua uy ưa ương ươi yên'.split()


def don(r, kb):
    """Chừng `kb` nghìn ký tự chữ giống tiếng Việt, thỉnh thoảng có số hiệu: tệp giả dài cỡ một tài liệu thật, sổ tìm có nhiều từ khác nhau."""
    ra, n = [], 0
    while n < kb * 1000:
        d = ' '.join(r.choice(AM) + r.choice(VAN) if r.random() > 0.03 else 'so%d' % r.randint(1, 10 ** 7) for _ in range(14))
        ra.append(d)
        n += len(d) + 1
    return ra


def viet(p, kieu, dong, r, kich=0):
    if THEM.chu_kb and kieu in ('docx', 'xlsx', 'pdf', 'txt'):
        dong = list(dong) + don(r, THEM.chu_kb)
    if kieu in ('docx', 'xlsx', 'pdf', 'jpg'):
        return _viet(p, kieu, dong, r, kich)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'wb') as f:        # txt: chữ thật; file lạ: byte bất kỳ
        f.write('\n'.join(dong).encode('utf-8') if kieu == 'txt' else r.randbytes(r.randint(200, 4000)))


def sinh(goc, n, so_ban, ti_le_drive, kich, r):
    """Như thu-tai.sinh (cùng cây thư mục, cùng phần trên Drive giả), khác ở tên file và kiểu tệp."""
    kho, dg = os.path.join(goc, 'Kho'), os.path.join(goc, 'Drive-mau')
    ban = tt.BAN[:so_ban] + ['Bàn %02d' % i for i in range(len(tt.BAN), so_ban)]
    for b in ban:
        os.makedirs(os.path.join(kho, 'Nhan-vien', b), exist_ok=True)
    os.makedirs(os.path.join(kho, '_DAU-NAO', 'Bao-cao'), exist_ok=True)
    nd, tk, td = int(n * ti_le_drive), [], []
    for i in range(n):
        kieu, g, b = KIEU[i % len(KIEU)], GIAY[r.randrange(len(GIAY))], ban[i % len(ban)]
        khach, dong = tt.viec_chu(r, i)
        dong = ['%s SỐ %s-%d/2026' % (g[0].upper(), g[1], i)] + dong[1:] + [g[2]]
        duoi = r.choice(LA) if kieu == 'la' else '.pdf' if kieu == 'scan' else '.' + kieu
        t, sau = ten(r, i, g, khach, kieu) + duoi, r.randint(5, 8)
        if i < nd:
            p = os.path.join(dg, 'Cong ty', '01_LamViec_NhanSu', b, r.choice(('1_DangLam', '2_ChoDuyet', '3_DaXong')), *tt.thu_muc_sau(r, sau - 4), t)
            td.append(p)
        else:
            p = os.path.join(kho, 'Luu-tru', 'Chung' if i % 7 == 0 else b, *tt.thu_muc_sau(r, sau - (2 if i % 7 == 0 else 3)), t)
            tk.append(p)
        viet(p, 'pdf' if kieu == 'scan' else kieu, [] if kieu == 'scan' else dong, r, kich)
    TEP[:] = tk
    return kho, dg, tk, td


def phan_vi(ls):
    ls = sorted(ls) or [0.0]
    ms = lambda x: round(x * 1000, 1)     # noqa: E731
    return {'so': len(ls), 'p50_ms': ms(ls[len(ls) // 2]), 'p95_ms': ms(ls[min(len(ls) - 1, int(len(ls) * 0.95))]), 'max_ms': ms(ls[-1])}


def cau_mau(r):
    """Bốn nhóm câu tìm, mỗi nhóm 20 câu trở lên."""
    khuc = []
    for p in r.sample(TEP, min(len(TEP), 200)):       # khúc giữa một chữ dài trong tên: chỉ mục theo từ không bắt được, chỉ bậc LIKE bắt được
        dai = re.findall('[0-9A-Za-z]{8,}', os.path.basename(p))
        if dai and len(khuc) < 20:
            khuc.append(dai[0][1:])
    return {'1_tu': ['thép', 'nhôm', 'giấy', 'nhựa', 'đồng', 'cân', 'scan', 'hdmb', 'bbgn', 'kho', 'long', 'phát', 'xanh', 'tiến', 'vận', 'điện', 'bao', 'tồn', 'thuế', 'nợ'],
            '3_tu': ['%s %s' % (' '.join(GIAY[j % len(GIAY)][0].split()[:2]), k.split()[-1 - j // len(tt.KHACH)])
                     for j, k in enumerate(tt.KHACH * 2)],
            'khong_ra': [' '.join(''.join(r.choice('qwzxjk') for _ in range(7)) for _ in range(2)) for _ in range(20)],
            'khuc_ten': khuc}


def do_tim(tai_lieu, db, cau, lap=2):
    ls, bac = [], {}
    for h in cau * lap:
        k = {}
        t0 = time.perf_counter()
        tai_lieu.tim(db, h, ket=k)
        ls.append(time.perf_counter() - t0)
        bac[k['bac']] = bac.get(k['bac'], 0) + 1
    return dict(phan_vi(ls), bac=bac)


def tim_khi_ghi(tai_lieu, db, kho, r, han):
    """Tìm liên tục trong lúc một lượt quét đọc lại 1% tệp vừa đổi và ghi sổ (như vòng nền của máy chủ chạy cạnh người đang tìm)."""
    tt.doi_1pt(r, TEP, max(1, len(TEP) // 100))
    ra = {}
    th = threading.Thread(target=lambda: ra.update(quet=tai_lieu.quet(kho, db, han)))
    ls, khoa, t0 = [], 0, time.perf_counter()
    th.start()
    while th.is_alive() or not ls:
        b = time.perf_counter()
        try:
            tai_lieu.tim(db, 'hợp đồng minh long')
        except sqlite3.OperationalError:        # sổ đang bị lượt ghi khoá quá giờ chờ
            khoa += 1
        ls.append(time.perf_counter() - b)
    th.join()
    return dict(phan_vi(ls), bi_khoa=khoa, quet_giay=round(time.perf_counter() - t0, 2), doc_lai=ra.get('quet', (0,))[0])


def tim_khi_doc_dau(tai_lieu, kho, goc, han):
    """Một luồng đọc cả kho vào sổ mới theo đúng nhịp của máy chủ (mỗi lượt tối đa `han` giây đọc), luồng này tìm 5 lần mỗi giây trên sổ đó."""
    db, ra = os.path.join(goc, 'muc-luc-doc-dau.db'), {'luot': 0, 'loi': ''}

    def vong():
        try:
            cho = 1
            while cho and ra['luot'] < 100000:
                cho = tai_lieu.quet(kho, db, han)[3]
                ra['luot'] += 1
        except Exception as e:      # noqa: BLE001  (luồng đo: ghi lại lỗi để báo, không để im)
            ra['loi'] = '%s: %s' % (type(e).__name__, e)
    th = threading.Thread(target=vong)
    ls, khoa, t0 = [], 0, time.perf_counter()
    th.start()
    while th.is_alive():
        b = time.perf_counter()
        try:
            tai_lieu.tim(db, 'hợp đồng minh long')
        except sqlite3.OperationalError:
            khoa += 1
        ls.append(time.perf_counter() - b)
        time.sleep(0.2)
    th.join()
    return dict(phan_vi(ls), bi_khoa=khoa, luot=ra['luot'], loi_quet=ra['loi'], giay=round(time.perf_counter() - t0, 1))


def truy_van_nen(tai_lieu, db, kho):
    """Mili giây (giữa của 3 lần) cho từng truy vấn nền của máy chủ trên sổ này."""
    now = time.time()
    c = sqlite3.connect(db)
    bam, duong = (c.execute("SELECT bam, duong FROM tl WHERE bam != '' ORDER BY id DESC LIMIT 1").fetchone() or ('', ''))
    c.close()
    viec = (('thong_ke', lambda: tai_lieu.thong_ke(db)), ('can_gan', lambda: tai_lieu.can_gan(db)), ('theo_loai', lambda: tai_lieu.theo_loai(db, 'Hợp đồng')),
            ('luu_cung_bam', lambda: tai_lieu.luu_cung_bam(db, bam)), ('ban_chep', lambda: tai_lieu.ban_chep(db, duong)),
            ('drive_moi', lambda: tai_lieu.drive_moi(kho, db, now - 86400)), ('chot_ngay', lambda: tai_lieu.chot_ngay(db, now - 86400, now)),
            ('ke_thua', lambda: tai_lieu.ke_thua(db)))
    ra = {}
    for ten, f in viec:
        ls = []
        for _ in range(3):
            t0 = time.perf_counter()
            f()
            ls.append(time.perf_counter() - t0)
        ra[ten] = round(sorted(ls)[1] * 1000, 1)
    return ra


def do_tre(tai_lieu, db, kho, han, nghi):
    p = os.path.join(os.path.dirname(TEP[0]), 'Giấy mới vào kho.txt')
    with open(p, 'w', encoding='utf-8') as f:
        f.write('Biên bản họp giao ban đầu tuần, từ khoá riêng zzqvangbac.')
    t0, luot = time.perf_counter(), 0
    while luot < 50 and not tai_lieu.tim(db, 'zzqvangbac')[0]:
        tai_lieu.quet(kho, db, han)
        luot += 1
    g = time.perf_counter() - t0
    # sổ đã sạch thì vòng nghỉ `nghi` giây giữa hai lượt: file vào ngay sau khi một lượt bắt đầu phải chờ trọn nhịp đó rồi mới tới lượt quét thấy nó
    return {'luot': luot, 'giay_may': round(g, 2), 'giay_cham_nhat': round(g + nghi, 1)}


VE_ANH = ('import sys\nfrom PIL import Image, ImageDraw, ImageFont\nf = ImageFont.truetype("arial.ttf", 26)\n'
          'for k, p in enumerate(sys.argv[1:]):\n    a = Image.new("RGB", (1240, 1754), "white")\n    d = ImageDraw.Draw(a)\n'
          '    for i in range(42):\n        d.text((60, 50 + i * 40), "Dòng %d trang %d: hai bên thống nhất giao nhận phế liệu thép, nhôm, đồng theo phiếu cân." % (i, k), fill="black", font=f)\n'
          '    a.save(p)\n')


def do_ocr(ocr, goc, py, so):
    """Giây OCR thật cho một trang: vẽ `so` ảnh A4 dày chữ bằng PIL của chính bộ OCR, đọc từng ảnh. Ảnh đầu gánh cả giây nạp mô hình nên tính riêng."""
    mau = [os.path.join(goc, 'ocr-mau', 'trang-%d.png' % i) for i in range(so + 1)]
    os.makedirs(os.path.dirname(mau[0]), exist_ok=True)
    subprocess.run([py, '-X', 'utf8', '-c', VE_ANH] + mau, check=True, timeout=120)
    cu, ocr.PY_VIET = ocr.PY_VIET, py
    try:
        ls = []
        for p in mau:
            t0 = time.perf_counter()
            chu = ocr._doc(p, 3)
            ls.append((time.perf_counter() - t0, len(chu or '')))
    finally:
        ocr.dung()
        ocr.PY_VIET = cu
    sau = sorted(g for g, _ in ls[1:])
    return {'nap_va_trang_dau_giay': round(ls[0][0], 1), 'giay_trang': round(sau[len(sau) // 2], 1), 'ky_tu_doc_duoc': [n for _, n in ls]}


def state_cham(mc):
    """Phần nào của /api/state tốn giờ nhất trên kho này: 6 hàm của máy chủ có tổng mili giây lớn nhất trong một lần dựng (cProfile).
    Đo lần dựng thứ hai liền sau lần đầu: lần đầu sau một phút nghỉ phải nạp lại các phần máy chủ nhớ tạm (bước 5 của thu-tai.py đo lần đó),
    còn trang hỏi vài giây một lần nên hầu hết các lần là lần đã nhớ."""
    import cProfile
    import pstats
    mc.web.snapshot(0)
    p = cProfile.Profile()
    p.runcall(mc.web.snapshot, 0)
    ds = sorted(((v[3], '%s:%s' % (os.path.basename(k[0]), k[2])) for k, v in pstats.Stats(p).stats.items() if 'thienkhu' in k[0]), reverse=True)[:6]
    return [[ten, round(g * 1000, 1)] for g, ten in ds]


def do_them(a, goc, r):
    from thienkhu import may_chu as mc, ocr, tai_lieu
    db, kho = mc.tai_lieu.TL_DB, os.environ['DAUNAO_KHO']
    han, nghi = mc.tai_lieu.TL_HAN, mc.tai_lieu.TL_NGHI
    ra = {'tim': {k: do_tim(tai_lieu, db, v) for k, v in cau_mau(r).items()}}
    ra['tim_khi_ghi'] = tim_khi_ghi(tai_lieu, db, kho, r, han)
    ra['do_tre'] = do_tre(tai_lieu, db, kho, han, nghi)
    ra['truy_van_nen'] = truy_van_nen(tai_lieu, db, kho)
    ra['state_cham'] = state_cham(mc)
    ra['tim_khi_doc_dau'] = tim_khi_doc_dau(tai_lieu, kho, goc, han)
    c = sqlite3.connect(db)
    dong = c.execute('SELECT COUNT(*) FROM tl').fetchone()[0]
    can = c.execute("SELECT COUNT(*) FROM tl JOIN tim ON tim.rowid = tl.id WHERE lower(tl.duong) LIKE '%.jpg' "
                    "OR (lower(tl.duong) LIKE '%.pdf' AND length(trim(tim.chu)) < 40)").fetchone()[0]
    che_do = c.execute('PRAGMA journal_mode').fetchone()[0]
    c.close()
    ra['so'] = {'dong': dong, 'db_mb': round(sum(os.path.getsize(db + d) for d in ('', '-wal') if os.path.isfile(db + d)) / 2**20, 1), 'journal_mode': che_do}
    if THEM.giu_so:
        nguon, dich = sqlite3.connect(db), sqlite3.connect(THEM.giu_so)
        try:
            nguon.backup(dich)
        finally:
            nguon.close()
            dich.close()
    that = do_ocr(ocr, goc, THEM.ocr_python, THEM.ocr_mau) if THEM.ocr_python else None
    gt = that['giay_trang'] if that else OCR_GIAY_TRANG
    ra['ocr'] = dict(that or {}, tep=can, do_that=bool(that), giay_trang=gt, gio_uoc=round(can * gt / 3600, 1))   # mỗi tệp giả một trang; PDF scan thật đọc tới ocr.TRANG_PDF trang
    return ra


_chay = tt.chay


def chay(a, goc, r):
    TT = _chay(a, goc, r)
    TT['kho_lon'] = do_them(a, goc, r)
    print(json.dumps({'kho_lon': TT['kho_lon']}, ensure_ascii=False, indent=1), flush=True)
    if a.ra:
        with open(a.ra, 'w', encoding='utf-8') as f:
            json.dump(TT, f, ensure_ascii=False, indent=1)
    return TT


def main(argv=None):
    a = argparse.ArgumentParser(add_help=False)
    a.add_argument('--ocr-python')
    a.add_argument('--ocr-mau', type=int, default=3)
    a.add_argument('--giu-so')
    a.add_argument('--chu-kb', type=int, default=0)
    them, con = a.parse_known_args(argv)
    THEM.__dict__.update(vars(them))
    tt.sinh, tt.viet, tt.chay = sinh, viet, chay
    return tt.main(con)


if __name__ == '__main__':
    main()
