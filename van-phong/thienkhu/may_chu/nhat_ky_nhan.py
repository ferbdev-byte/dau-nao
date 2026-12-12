# -*- coding: utf-8 -*-
"""B87: Nhật ký nhận và theo dõi tài liệu đã đẩy lên.

- Ghi: mỗi lượt kéo Drive (ban.ngan_xem), tệp nào máy chủ thấy ở chỗ mới trong hôm nay thì thêm một dòng vào sổ Nhat-ky\\nhan-tep\\<ngày>.jsonl
  (ai, thư mục, lúc, dung lượng). Mỗi lần một bàn gửi kỹ năng (kenh_ban.bao_tin, cả đường mạng nội bộ lẫn hộp thư) thêm một dòng số đếm.
- Màn Nhật ký nhận trên trang điều hành: lệnh nkn_xem (một ngày: tổng theo người, một trang chi tiết, tiến trình, cảnh báo) và nkn_csv.
  Trạng thái từng tệp tính lúc xem từ sổ mục lục (nhat_ky_nhan.trang_thai), không đọc nội dung tệp.
- Bàn Việc (GIAO-THUC mục 27): máy chủ ghi _hop-thu\\theo-doi.json cho từng bàn, chỉ tệp Drive của chính bàn đó, chỉ khi có gì đổi;
  bàn xin kéo ngay bằng phiếu _hop-thu\\keo-ngay\\<giờ>-<mã>.json, mỗi bàn một lần mỗi KEO_CACH giây.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402
from thienkhu import nhat_ky_nhan as nkn  # noqa: E402

NK_SO = nkn.So(os.path.join(LOG_DIR, 'nhan-tep'))
NK = {'don': '', 'xem': (None, None)}      # ngày đã dọn sổ; (khoá, các dòng) của lần dựng một ngày gần nhất
nk_lock = threading.Lock()
TD_TEN, KEO_THU = 'theo-doi.json', 'keo-ngay'
TD_TOI_DA = 200                            # tệp gần nhất mỗi bàn nhận
KEO_CACH = 120                             # giây giữa hai lần kéo ngay của một bàn
TD_GHI = {}                                # bàn -> khoá nội dung theo-doi.json lần ghi gần nhất
KEO = {}                                   # bàn -> {'moc': phiếu mới nhất đã xét, 'xin': lúc nhận xin kéo gần nhất, 'bo': lúc bỏ một lần xin vì quá dày}
_PHIEU = re.compile(r'^(\d{8}-\d{6})-[0-9a-f]{4}\.json$')


def _goc():
    return os.path.join(KHO, tai_lieu.LUU_TRU, tai_lieu.DRIVE_GOC)


def ghi_drive(ma, so, chu, now):
    """Sau một lượt kéo: tệp máy chủ thấy ở một chỗ mới trong hôm nay (so['thay'] của drive_nhac.quet) chưa có trong sổ thì ghi một dòng.
    Chạy lại nhiều lần trong ngày vẫn không ghi trùng; lần đầu sau khi lên bản này ghi bù các tệp đã thấy từ đầu hôm nay."""
    nay = nkn.ngay_cua(now)
    kh = NK_SO.khoa(nay)
    ds = []
    for m, x in (so.get('thay') or {}).items():
        if not (isinstance(x, list) and len(x) == 2) or nkn.ngay_cua(x[1]) != nay or 'tl|%s|%s' % (m, x[0]) in kh or m not in ma:
            continue
        dich, rel = ma[m]
        try:
            co = os.path.getsize(os.path.join(_goc(), dich, *[p for p in rel.replace('\\', '/').split('/') if p]))
        except OSError:
            co = 0
        ds.append(nkn.dong_drive(m, dich, rel, chu('%s/%s' % (dich, rel)), x[1], co))
    with nk_lock:
        n = NK_SO.ghi(ds)
        if NK['don'] != nay:
            NK_SO.don(now)
            NK['don'] = nay
    return n


def ghi_kn(ban, loai, ra, now=None):
    """Một lần bàn gửi kỹ năng: chỉ số đếm (tự phát, chờ duyệt, bị chặn, trùng, không nhận), không có tên hay chữ của kỹ năng."""
    if loai not in ('ky_nang_de_xuat', 'ky_nang_de_xuat_lo') or not isinstance(ra, dict):
        return 0
    dem = {'phat': 0, 'cho': 0, 'chan': 0, 'trung': 0, 'loi': 0}
    kq = ra.get('kq') if loai == 'ky_nang_de_xuat_lo' else [ra]
    if not isinstance(kq, list):
        return 0
    for y in kq:
        if not isinstance(y, dict):
            continue
        tt = y.get('tt')
        k = 'trung' if y.get('trung') or str(y.get('error') or y.get('ly_do') or '').startswith(('Trùng', 'Giống')) else \
            {'duyet': 'phat', 'cho': 'cho', 'chan': 'chan'}.get(tt, 'loi')
        dem[k] += 1
    if not sum(dem.values()):
        return 0
    with nk_lock:
        return NK_SO.ghi([dict(dem, k='kn', ban=str(ban)[:80], luc=int(now or time.time()), lo=str(ra.get('lo') or '')[:12], so=sum(dem.values()))])


def _ctx():
    """Bối cảnh để tính trạng thái: tệp còn ở chỗ đó không, hàng chờ đọc, việc đặt tên, chỉ mục tri thức."""
    tl = mc.tai_lieu
    thay = mc.ban.NGAN.get('thay')
    nghi = 'tat' if not tl.TL_GAN or not os.path.exists(CLAUDE) else tl.TL_DOT['hong'] if tl.TL_DOT['loi'] else ''
    return {'con': (lambda m, cho: (thay.get(m) or [None])[0] == cho) if isinstance(thay, dict) else None,
            'cho_doc': tl.TL_VONG['cho_doc'], 'nghi': nghi, 'tri': tl.TL_VONG['tri'] if mc.tro_ly.tri_thuc_bat() else None}


def _duong_kho(r):
    return os.path.join(tai_lieu.LUU_TRU, tai_lieu.DRIVE_GOC, r['dich'], *[p for p in r['duong'].split('/') if p])


def xem_dong(rs):
    """Dòng sổ -> dòng cho trang, có trạng thái theo sổ mục lục lúc này."""
    tl = [r for r in rs if r['k'] == 'tl' and isinstance(r.get('dich'), str) and isinstance(r.get('duong'), str)]
    row = tai_lieu.theo_duong(mc.tai_lieu.TL_DB, [_duong_kho(r) for r in tl])
    ctx = _ctx()
    ra = [nkn.xem_tl(r, row.get(_duong_kho(r)), ctx) for r in tl]
    ra += [nkn.xem_kn(r) for r in nkn.gop_kn([r for r in rs if r['k'] == 'kn'])]
    return sorted(ra, key=lambda x: -x['luc'])


def _ngay(ngay, now):
    """Mọi dòng của một ngày đã có trạng thái; dựng lại tối đa mỗi 5 giây (trang lật trang, lọc liên tục không hỏi sổ mục lục mỗi lần)."""
    rs = NK_SO.doc(ngay)
    try:
        moc = os.stat(mc.tai_lieu.TL_DB).st_mtime_ns
    except OSError:
        moc = 0
    khoa = (ngay, len(rs), moc, mc.ban.NGAN.get('mt'), int(now // 5))
    if NK['xem'][0] == khoa:
        return NK['xem'][1]
    ds = xem_dong(rs)
    NK['xem'] = (khoa, ds)
    return ds


def _phong():
    return mc.ban._phong_drive()


def keo_tt(ph, now):
    """Lần kéo Drive gần nhất, lần tới (ước tính theo nhịp), đang kéo không. ph None: chưa có phòng Drive."""
    if not ph:
        return {'lan': 0, 'toi': 0, 'dang': False, 'noi': False, 'lich': ''}
    lan = int((ph._doc_so().get('lan') or {}).get('luc') or 0)
    toi = nkn.lan_keo_toi(now, lan, ph.lap, tuple(ph.gio), tuple(map(tuple, ph.gio_lam)), ph.lap_ngoai, ph._lui)
    return {'lan': lan, 'toi': toi if toi - now > 90 else 0, 'dang': ph._keo.locked(),      # toi 0: sắp kéo (đã tới lượt); không trôi theo giờ nên theo-doi.json không đổi mỗi lượt
            'noi': bool(getattr(ph, '_da_noi', False)), 'lich': ph._nhip()}


def duoc_keo(ph, ban):
    """Máy chủ có kéo thư mục Drive của bàn này không: (đúng sai, lý do cho người đọc khi không)."""
    if not ph:
        return False, 'Máy chủ chưa nối Google Drive của công ty.'
    try:
        if ban in mc.ban.tdk_chan():
            return False, 'Bàn này chưa xác minh xong nên máy chủ chưa kéo Drive của bàn.'
    except Exception:
        logerr()
    ds = ph.ds_chi_ban()
    nf = unicodedata.normalize('NFC', ban)
    if ds is None or (ds and nf not in {unicodedata.normalize('NFC', x) for x in ds}):
        bd = ph.bang_dong() if ph.cau_hinh_bang() else None       # B90: theo bảng nhân sự thì nói rõ dòng của bàn thiếu hay chưa đủ
        if bd is not None and nf not in {unicodedata.normalize('NFC', x) for x in (ph._bang_ds or ())}:
            if tai_lieu._gon_ten(nf) not in bd['ban']:
                return False, 'Bảng nhân sự trên Drive chưa có dòng của bàn này. Nhờ người điều hành thêm.'
            return False, 'Dòng của bàn này trong bảng nhân sự chưa đủ: cần đúng mã thư mục bàn và trạng thái ĐỦ.'
        return False, 'Máy chủ chưa được cài để kéo Drive của bàn này. Nhờ người điều hành bật.'
    return True, ''


def nkn_act(do, b):
    """Lệnh của màn Nhật ký nhận: nkn_xem {ngay, nguoi, loai, tt, q, trang}, nkn_csv {ngay}."""
    now = time.time()
    ngay = str(b.get('ngay') or '') or nkn.ngay_cua(now)
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', ngay):
        return {'error': 'Ngày không đúng dạng.'}
    ds = _ngay(ngay, now)
    if do == 'nkn_csv':
        return {'msg': 'Đã xuất %d dòng của ngày %s.' % (len(ds), ngay), 'csv': nkn.csv_ngay(ds), 'ten': 'nhat-ky-nhan-%s.csv' % ngay}
    if do != 'nkn_xem':
        return {'error': 'Lệnh không có.'}
    tong = nkn.tong_nguoi(ds)
    ph = _phong()
    k = keo_tt(ph, now)
    for y in tong:
        y['tien'] = nkn.tien_trinh([x for x in ds if (x['ban'] or nkn.CHUNG) == y['nguoi']], now, k['dang'])
    loc = nkn.loc(ds, str(b.get('nguoi') or '')[:80], str(b.get('loai') or '')[:4], str(b.get('tt') or '')[:12], str(b.get('q') or '')[:100])
    dong, so_trang, so = nkn.trang(loc, b.get('trang'))
    try:
        dia = shutil.disk_usage(KHO)
        free, tong_dia = dia.free, dia.total
    except OSError:
        free = tong_dia = None
    with lock:
        names = [u['name'] for u in snap['staff_base']]
    cung = mc.ban.cung_nguoi()
    bo_qua = [n for n in names if n != mc.doi_may.DOI_NGUOI and not duoc_keo(ph, cung.get(n, n))[0]]     # B90: bàn của đội máy chủ không có Drive
    return {'ngay': ngay, 'ngays': sorted(set(NK_SO.cac_ngay()) | {nkn.ngay_cua(now)}, reverse=True)[:nkn.GIU_NGAY], 'tong': tong, 'ds': dong,
            'so_dong': len(loc), 'trang': so, 'so_trang': so_trang, 'tien': nkn.tien_trinh(loc, now, k['dang']), 'canh': nkn.canh_bao(tong, free, tong_dia),
            'keo': k, 'bo_qua': bo_qua, 'tt_ten': nkn.TT}


# ---------- Bàn Việc: theo-doi.json và kéo ngay ----------
def _keo_ngay(ban, nguon, ph, duoc, now):
    """Phiếu xin kéo ngay mới nhất của bàn (chỉ đọc tên tệp). Lượt đầu sau khi máy chủ chạy chỉ đặt mốc. Quá dày (dưới KEO_CACH giây) thì bỏ."""
    x = KEO.setdefault(ban, {'moc': None, 'xin': 0, 'bo': 0})
    try:
        ten = sorted(f for f in os.listdir(os.path.join(KHO, 'Nhan-vien', ban, hop_thu.TEN, KEO_THU)) if _PHIEU.match(f))
    except OSError:
        ten = []
    moi = ten[-1] if ten else ''
    if x['moc'] is None or moi <= x['moc']:
        x['moc'] = max(x['moc'] or '', moi)
        return
    x['moc'] = moi
    try:
        luc = time.mktime(time.strptime(_PHIEU.match(moi).group(1), '%Y%m%d-%H%M%S'))
    except ValueError:
        return
    if abs(now - luc) > 3600 or not duoc:
        return
    if now - max(x['xin'], KEO.get(nguon, x)['xin']) < KEO_CACH:
        x['bo'] = int(now)
        return
    ph.xin_keo()
    x['xin'] = int(now)
    emit('doc', 'Bàn %s xin máy chủ kéo Drive ngay' % ban, owner=ban)


def theo_doi(ban, nguon, ph, now, ctx=None):
    """Nội dung theo-doi.json của một bàn: lượt kéo, có được kéo không, các tệp Drive của chính bàn (bàn phụ: của bàn chính) mới nhất trước."""
    duoc, ly = duoc_keo(ph, nguon)
    k = keo_tt(ph, now)
    k.update(duoc=duoc, ly=ly, xin=KEO.get(ban, {}).get('xin', 0), bo=KEO.get(ban, {}).get('bo', 0), cach=KEO_CACH)
    tep = []
    if duoc:
        ma = mc.ban.NGAN.get('ma') or {}
        rs = [nkn.dong_drive(t['ma'], ma[t['ma']][0], ma[t['ma']][1], nguon, t.get('tu') or now, 0)
              for t in ((mc.ban.NGAN.get('ban') or {}).get(nguon) or {}).get('tep') or [] if t.get('ma') in ma][:TD_TOI_DA]
        row = tai_lieu.theo_duong(mc.tai_lieu.TL_DB, [_duong_kho(r) for r in rs])
        ctx = ctx or _ctx()
        for r in rs:
            x = nkn.xem_tl(r, row.get(_duong_kho(r)), ctx)
            tep.append(dict({c: x[c] for c in x if c not in ('k', 'ban', 'co')}, ma=r['ma']))
    return {'keo': k, 'tep': tep}


def td_ghi(now=None, names=None):
    """Mỗi lượt: xét phiếu kéo ngay, ghi theo-doi.json cho bàn nào có gì đổi (không ghi lại khi không đổi)."""
    now = time.time() if now is None else now
    if names is None:
        with lock:
            names = [u['name'] for u in snap['staff_base']]
    ph, cung = _phong(), mc.ban.cung_nguoi()
    ctx = _ctx()
    for n in names:
        hop = os.path.join(KHO, 'Nhan-vien', n, hop_thu.TEN)
        if not os.path.isdir(hop):
            continue
        nguon = cung.get(n, n)
        try:
            _keo_ngay(n, nguon, ph, duoc_keo(ph, nguon)[0], now)
            nd = theo_doi(n, nguon, ph, now, ctx)
            khoa = json.dumps(nd, sort_keys=True, ensure_ascii=False)
            if TD_GHI.get(n) == khoa and os.path.exists(os.path.join(hop, TD_TEN)):
                continue
            gat.ghi_json(os.path.join(hop, TD_TEN), dict(nd, v=1, luc=int(now)), ma_hoa='utf-8', ensure_ascii=False)
            TD_GHI[n] = khoa
        except Exception:
            logerr()


def td_loop():
    time.sleep(15)
    while True:
        try:
            td_ghi()
        except Exception:
            logerr()
        time.sleep(10)
