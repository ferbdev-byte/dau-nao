# -*- coding: utf-8 -*-
"""Máy chủ chịu được Host sập: dấu chạy Nhat-ky\\may-chu.dau (dang-chay / tat-sach), vòng nhịp, bọc từng bước nạp lúc khởi động,
và bước phục hồi: dọn tệp tạm của chính máy chủ, kiểm và lấy lại sổ quan trọng trước mọi bước nạp, ghi phuc-hoi.json, báo lên trang.

Nạp mô-đun này không đụng đĩa: bản máy chủ thứ hai không giữ được cổng thì thoát trước khi gọi bat_dau(), nên không đọc, không ghi gì.
Bước phục hồi chỉ đụng thư mục .dang-ghi và Nhat-ky của máy chủ; không bao giờ đụng thư mục nhân viên, thư mục chung hay kho lưu trữ.
Hợp đồng: specs 023, contracts/dau-chay.md, contracts/api-ping-state.md.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
import ctypes  # noqa: E402
import itertools  # noqa: E402
import re  # noqa: E402
from thienkhu import ghi_an_toan as gat  # noqa: E402
from thienkhu.may_chu import nen as _nen  # noqa: E402  (đọc _nen.LOG lúc gọi như logerr: khung kiểm thử đổi đường nhật ký sau khi nạp)

DAU = os.path.join(LOG_DIR, 'may-chu.dau')
NHIP_GIAY = 60
HAN_DON = 30                          # giây cho bước dọn tệp tạm lúc khởi động; hết hạn thì phần còn lại chạy nền
# Sổ quan trọng trong Nhat-ky bước phục hồi kiểm (data-model §3b, mỗi tên đều có chỗ ghi bak=True trong mã); sổ ở chỗ khác được giữ ở
# lần đọc đầu tiên qua doc_json.
TEP_Q = ('an-giang.json', 'bao-thieu.json', 'chot-ngay.json', 'dieu-le-de-xuat.json', 'doi-may-chu.json', 'drive-chia-se.json', 'giao-dich.json', 'gmail-drive-ban.json',
         'goi-ai.json', 'gop-y-da-bao.json', 'hoc-tung-ban.json', 'kinh-nghiem.json', 'lay-lai.json', 'lich.json', 'quan-ly-hoi-chu.json',
         'sao-luu.json', 'tu-dang-ky.json', 'tu-phat-hanh.json', 'xin-tai-lieu.json')
_KHOA_DAU = threading.Lock()          # vòng nhịp và ghi_tat_sach() dùng chung: dấu cuối cùng luôn là tat-sach khi đã tắt sạch
DA_TAT_SACH = threading.Event()       # đặt bởi ghi_tat_sach(): từ đó vòng nhịp không ghi nữa
KQ = {'nap_loi': [], 'truoc': None, 'windows': 'khong-ro', 'nhip_cuoi': None, 'giay': 0.0, 'giay_san_sang': None, 'dang': False,
      'tam_don': 0, 'lay_bak': [], 'chua_lay_lai': [], 'loi': 0, 'luc_bao': None, 'cho_tam': None}   # kết quả lần khởi động này; luc_bao: lần báo lúc
# đang chạy gần nhất; cho_tam: False khi không tạo được .dang-ghi
BAN = {'ph': None}                    # nội dung phuc-hoi.json gần nhất (cho /api/state)
_LUC = {'bat': None, 'chay': None, 'dau_cu': None, 'khoi_dong': True, 'luc_bat': None}
_khoa_kq = threading.Lock()


def _nk():
    return os.path.dirname(DAU)


def _ghi_dau(trang, luc_bat, nhip):
    gat.ghi_json(DAU, {'v': 1, 'trang': trang, 'pid': os.getpid(), 'luc_bat': luc_bat, 'nhip': nhip}, ma_hoa='utf-8')


def _doc_dau():
    try:
        with open(DAU, 'rb') as f:
            d = json.loads(f.read())
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        d = None
    # dấu có mà đọc không được hay sai cấu trúc (kể cả có chữ tat-sach): coi như lần trước đang chạy (FR-013), để vẫn kiểm sổ và báo
    return d if _dau_dung(d) else {'v': 1, 'trang': 'dang-chay', 'hong': True}


def _dau_dung(d):
    def so(x):                            # giờ trong khoảng biểu diễn được (1970 tới năm 3000), không phải bool
        return isinstance(x, (int, float)) and not isinstance(x, bool) and 0 <= x < 32503680000
    return (isinstance(d, dict) and type(d.get('v')) is int and d.get('v') == 1 and d.get('trang') in ('dang-chay', 'tat-sach')
            and type(d.get('pid')) is int and so(d.get('luc_bat')) and so(d.get('nhip')))


def _luc_bat():
    """Giờ bắt đầu của lần chạy này, giữ trong bộ nhớ từ bat_dau: dấu trên đĩa hỏng giữa chừng không làm dấu tat-sach sai cấu trúc."""
    return _LUC.get('luc_bat') or (_doc_dau() or {}).get('luc_bat')


def bat_dau(t0, kho=None):
    """Gọi ngay sau khi giữ được cổng, trước mọi bước nạp: đặt chỗ tệp tạm trong <kho>\\_DAU-NAO\\.dang-ghi, nhớ dấu của lần chạy trước,
    rồi ghi dấu dang-chay. t0: time.monotonic() đo ở đầu server.py. Lỗi ghi dấu không làm máy chủ dừng."""
    kho = kho or KHO
    _LUC.update(bat=t0, chay=time.time() - (time.monotonic() - t0), dau_cu=_doc_dau(), khoi_dong=True)
    KQ.update(nap_loi=[], truoc=None, windows='khong-ro', nhip_cuoi=None, giay=0.0, giay_san_sang=None, dang=False, tam_don=0, lay_bak=[],
              chua_lay_lai=[], loi=0, luc_bao=None, cho_tam=None)
    try:
        gat.dat_cho_tam(kho, os.path.join(kho, '_DAU-NAO', '.dang-ghi'))
        KQ['cho_tam'] = True
    except OSError:                   # không tạo được .dang-ghi hay tệp trong đó: tạm nằm cạnh đích như lúc chưa đặt chỗ, máy chủ vẫn lên,
        logerr()                      # báo mức cao; bản chụp sổ mục lục (chưa lọc) thì không dựng (tai_lieu.chup xét can_cho_rieng)
        KQ['cho_tam'] = False
    gat.dat_bao(_nhan_bao)
    BAN['ph'] = None                  # trạng thái của lần chạy này; phuc-hoi.json cũ là lịch sử, không lên trang như "lần khởi động gần nhất"
    bay_gio = time.time()
    _LUC['luc_bat'] = bay_gio
    try:
        os.makedirs(_nk(), exist_ok=True)
        with _KHOA_DAU:
            _ghi_dau('dang-chay', bay_gio, bay_gio)
    except OSError:
        logerr()


def nhip_mot():
    """Một nhịp: cập nhật trường nhip của dấu chạy, trừ khi đã tắt sạch."""
    with _KHOA_DAU:
        if DA_TAT_SACH.is_set():
            return
        _ghi_dau('dang-chay', _luc_bat(), time.time())


def nhip_loop():
    while not DA_TAT_SACH.is_set():
        time.sleep(NHIP_GIAY)
        try:
            nhip_mot()
        except OSError:
            logerr()


def ghi_tat_sach():
    """Gọi ngay trước khi máy chủ tự thoát (cap_nhat: os._exit sau 2 giây). Sập, taskkill hay Stop-Process thì dấu giữ nguyên dang-chay."""
    with _KHOA_DAU:
        DA_TAT_SACH.set()
        try:
            _ghi_dau('tat-sach', _luc_bat(), time.time())
        except OSError:
            logerr()


def nap_buoc(ten, ham):
    """Chạy một bước nạp lúc khởi động; bước đó ném lỗi thì ghi server.log, nhớ tên vào nap_loi, và máy chủ vẫn lên (FR-038)."""
    try:
        ham()
    except Exception:
        logerr()
        KQ['nap_loi'].append(ten)


# ---------- bước phục hồi ----------
def _windows(nhip_cuoi):
    """Windows đã khởi động lại sau nhịp cuối của lần chạy trước không: 'khoi-dong-lai', 'chi-may-chu' hay 'khong-ro'."""
    try:
        if os.name == 'nt':
            giay = ctypes.windll.kernel32.GetTickCount64
            giay.restype = ctypes.c_ulonglong
            bat = time.time() - giay() / 1000.0
        else:
            with open('/proc/uptime') as f:
                bat = time.time() - float(f.read().split()[0])
    except Exception:
        return 'khong-ro'
    if not isinstance(nhip_cuoi, (int, float)):
        return 'khong-ro'
    return 'khoi-dong-lai' if nhip_cuoi < bat else 'chi-may-chu'


def _la_lien_ket(p):
    """Liên kết mềm hay junction: không bao giờ đi theo, không xoá qua nó (đích có thể là thư mục nhân viên)."""
    return os.path.islink(p) or os.path.isjunction(p)


_PID_TAM = re.compile(r'\.(\d+)\.\d+\.dang-ghi\.tmp$')   # trường PID trong tên tạm (gat.ten_tam)


def _song(pid):
    """Tiến trình pid còn chạy không. Không hỏi được thì coi như còn: thà để sót một tạm tới lần khởi động sau còn hơn xoá tạm đang dùng."""
    if pid == os.getpid():
        return True
    if os.name != 'nt':
        try:
            os.kill(pid, 0)               # POSIX: tín hiệu 0 chỉ hỏi (trên Windows os.kill sẽ giết tiến trình, nên không dùng ở đó)
            return True
        except ProcessLookupError:
            return False
        except OSError:
            return True
    try:
        k = ctypes.WinDLL('kernel32', use_last_error=True)
        h = k.OpenProcess(0x1000, False, pid)               # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return ctypes.get_last_error() != 87             # ERROR_INVALID_PARAMETER: không có tiến trình đó
        try:
            if k.GetProcessId(h) not in (0, pid):            # B220: Windows bỏ hai bit thấp, OpenProcess(4242) mở tiến trình 4240
                return False
            ma = ctypes.c_ulong()
            return not k.GetExitCodeProcess(h, ctypes.byref(ma)) or ma.value == 259   # STILL_ACTIVE
        finally:
            k.CloseHandle(h)
    except Exception:
        return True


def _tam_cua_minh(d, t, p):
    """Tên đúng MAU_TAM của một tiến trình đã chết: tạm mang giờ cũ (copy2, copystat) của chính máy chủ hay của phat-hanh.py đang chạy
    cùng .dang-ghi thì không dọn."""
    m = _PID_TAM.search(t)
    return bool(gat.MAU_TAM.match(t)) and not (m and _song(int(m.group(1))))


def _ds_tam():
    """Tệp tạm của chính máy chủ còn sót từ trước lúc tiến trình này chạy: trong .dang-ghi (đúng MAU_TAM, tệp hay thư mục) và tên tạm cũ
    <tên một tệp thường đang có>.tam / .tmp trong Nhat-ky (chỉ tệp thường, không bao giờ thư mục). Không đệ quy, không đi theo liên kết
    hay junction, không chỗ nào khác.
    Bộ duyệt lười (os.scandir): khâu liệt kê cũng nằm trong hạn dọn, phần chưa duyệt chạy nền cùng phần chưa xoá."""
    chay = _LUC['chay'] or time.time()
    cho, nk = gat._CHO['thu_muc'], _nk()

    def tam_cu(d, t, p):
        g = os.path.join(d, t[:-4])
        return t[-4:] in ('.tam', '.tmp') and os.path.isfile(p) and os.path.isfile(g) and not _la_lien_ket(g)
    for d, hop, kieu in ((cho, _tam_cua_minh, 'tam'), (nk, tam_cu, 'cu')):
        if not d or _la_lien_ket(d):      # gốc là liên kết hay junction: không duyệt vào (đích có thể là thư mục nhân viên)
            continue
        try:
            ds = os.scandir(d)
        except OSError:
            continue
        with ds:
            for e in ds:
                try:
                    khop = not _la_lien_ket(e.path) and hop(d, e.name, e.path) and os.path.getmtime(e.path) < chay
                except OSError:
                    khop = False
                yield (e.path, kieu) if khop else None   # None cho mục không khớp: _don xét hạn ở từng mục duyệt, không chỉ ở mục khớp


def _don(ds, het=None):
    """Xoá từng tệp tạm (ds: danh sách hay bộ duyệt); hết hạn (het, theo time.monotonic) thì trả phần còn lại, cả phần chưa liệt kê;
    xong hết thì []."""
    ds, hoan = iter(ds), []
    for x in ds:
        if het is not None and time.monotonic() > het:
            return itertools.chain(hoan, [x], ds)
        if x is None:
            continue
        p, kieu = x if isinstance(x, tuple) else (x, 'tam')
        if het is not None and kieu == 'tam' and _cay_lon(p):   # lúc khởi động: cây lớn dời sang nền (xoá cả cây có thể vượt hạn)
            hoan.append(x)
            continue
        try:
            if kieu == 'cu':                 # tên tạm cũ trong Nhat-ky: chỉ xoá tệp thường, xét lại lúc xoá (phần nền chạy sau lúc liệt kê)
                if not os.path.isfile(p) or _la_lien_ket(p):
                    continue
                os.remove(p)
            else:
                gat.xoa_tam(p)               # chịu được tạm chỉ đọc (copy2, liên kết cứng)
            with _khoa_kq:
                KQ['tam_don'] += 1
        except OSError as e:
            with _khoa_kq:
                KQ['loi'] += 1
            _ghi_log('không xoá được tệp tạm %s: %s' % (os.path.basename(p), e))
    return hoan


CAY_LON = 200


def _cay_lon(p):
    """Thư mục tạm có trên CAY_LON mục ở tầng đầu (đếm có giới hạn)."""
    if not os.path.isdir(p) or _la_lien_ket(p):
        return False
    try:
        with os.scandir(p) as it:
            return sum(1 for _ in itertools.islice(it, CAY_LON + 1)) > CAY_LON
    except OSError:
        return False


def _don_nen(con):
    _don(con)
    KQ['dang'] = False
    if BAN['ph'] is not None and BAN['ph'].get('luc') == KQ.get('luc'):
        _ghi_ph()


def khoi_dong(han=None):
    """Bước phục hồi, sau bat_dau() và trước mọi bước nạp. Dọn tệp tạm ở mọi lần khởi động (hạn HAN_DON giây, quá thì phần còn lại chạy nền);
    lần trước không tắt sạch thì kiểm từng sổ quan trọng qua doc_json (lấy .bak khi hỏng) — phần này không bao giờ hoãn. Không đụng
    sao-luu.dang-chay (cơ chế của phòng Sao Lưu tự gỡ)."""
    t = time.monotonic()
    han = HAN_DON if han is None else han
    cu = _LUC['dau_cu']
    trang = cu.get('trang') if cu else None
    truoc = 'sach' if trang == 'tat-sach' else 'khong-sach' if trang == 'dang-chay' else 'khong-ro'
    nhip = cu.get('nhip') if cu and isinstance(cu.get('nhip'), (int, float)) else None
    KQ.update(luc=time.time(), truoc=truoc, nhip_cuoi=nhip, windows=_windows(nhip) if truoc == 'khong-sach' else 'khong-ro')
    con = _don(_ds_tam(), t + han)
    if con:
        KQ['dang'] = True
        vong.chay('phuc_hoi', _don_nen, con)
    if truoc != 'sach':
        for ten in TEP_Q:
            p = os.path.join(_nk(), ten)
            if not os.path.exists(p):
                continue
            try:
                gat.doc_json(p)
            except OSError:                  # sổ có mà không mở đọc được: chưa kiểm được, báo mức cao đúng tên sổ (không phải "nguyên vẹn")
                logerr()
                with _khoa_kq:
                    KQ['loi'] += 1
                    if ten not in KQ['chua_lay_lai']:
                        KQ['chua_lay_lai'].append(ten)
    KQ['giay'] = round(time.monotonic() - t, 3)


def _co_tin():
    """Luật gửi tin (contracts/dau-chay.md): tắt không sạch, hay có lay_bak, chua_lay_lai, nap_loi, hay không tạo được .dang-ghi. loi không gửi tin."""
    return KQ['truoc'] == 'khong-sach' or bool(KQ['lay_bak'] or KQ['chua_lay_lai'] or KQ['nap_loi']) or KQ.get('cho_tam') is False


def _co_bao():
    """Luật ghi phuc-hoi.json: như luật gửi tin, cộng khi có lỗi của bước phục hồi."""
    return _co_tin() or bool(KQ['loi'])


def _ghi_log(chu):
    """Một dòng thông tin vào server.log (không phải lỗi)."""
    try:
        gat.noi_dong(_nen.LOG, time.strftime('%Y-%m-%d %H:%M:%S ') + '[phuc_hoi] ' + chu, dong_bo=False, ma_hoa='utf-8')
    except OSError:
        pass


def cau_bao(kq):
    """Một câu lời thường cho sự kiện, tin báo và mục Cần để ý (quy tắc thuần ở mien.phuc_hoi_cau)."""
    return mien.phuc_hoi_cau(kq)


_khoa_ph = threading.Lock()           # công bố kết quả phục hồi theo đúng thứ tự: chụp, ghi tệp, gán BAN['ph'] trong cùng một khoá


def _ghi_ph():
    with _khoa_ph:
        _ghi_ph_mot()


def _ghi_ph_mot():
    with _khoa_kq:
        ph = {'v': 1, 'luc': KQ.get('luc'), 'truoc': KQ['truoc'], 'windows': KQ['windows'], 'nhip_cuoi': KQ['nhip_cuoi'], 'giay': KQ['giay'],
              'giay_san_sang': KQ['giay_san_sang'], 'dang': KQ['dang'], 'tam_don': KQ['tam_don'], 'lay_bak': list(KQ['lay_bak']),
              'chua_lay_lai': list(KQ['chua_lay_lai']), 'nap_loi': list(KQ['nap_loi']), 'loi': KQ['loi'], 'luc_bao': KQ['luc_bao'],
              'cho_tam': KQ['cho_tam']}
    try:
        gat.ghi_json(os.path.join(_nk(), 'phuc-hoi.json'), ph, ma_hoa='utf-8', ensure_ascii=False)
    except OSError:
        logerr()
    BAN['ph'] = ph


def xong_khoi_dong(t0=None):
    """Gọi ngay trước khi máy chủ bắt đầu phục vụ trang: ghi giờ sẵn sàng; có gì để báo thì ghi phuc-hoi.json, một sự kiện, một tin báo."""
    t0 = _LUC['bat'] if t0 is None else t0
    KQ['giay_san_sang'] = round(time.monotonic() - t0, 3) if t0 is not None else None
    _LUC['khoi_dong'] = False
    if KQ['tam_don'] or KQ['loi']:
        _ghi_log('khởi động (lần trước: %s): dọn %d tệp tạm, %d lỗi' % (KQ['truoc'], KQ['tam_don'], KQ['loi']))
    if not _co_bao():
        return False
    _ghi_ph()
    if not _co_tin():                   # chỉ có lỗi riêng lẻ (đã vào server.log): không sự kiện, không tin
        return False
    c = cau_bao(KQ)
    emit('phuc_hoi', c)
    threading.Thread(target=notify, args=(c,), name='phuc_hoi_tin', daemon=True).start()   # không làm chậm lúc bắt đầu phục vụ
    return True


def _cau_luc_chay(loai, ten, sk):
    """Câu sự kiện cho một sổ hỏng lúc đang chạy."""
    if loai == 'lay_bak':
        return 'Đã lấy bản dự phòng cho sổ %s (bản lúc %s).' % (ten, mien._gio_ngan(sk.get('bak_luc')))
    if sk.get('khong_thay'):
        return ('Sổ %s bị hỏng, có bản dự phòng nhưng chưa thay được bản chính (%s); máy chủ dùng dữ liệu dự phòng trong bộ nhớ, lần ghi kế '
                'tiếp không đụng bản dự phòng.' % (ten, 'chưa chép giữ được bản hỏng' if sk.get('khong_giu') else 'tệp chỉ đọc hay đang bị giữ'))
    if sk.get('khong_giu'):
        return 'Sổ %s bị hỏng, không có bản dự phòng và chưa chép giữ được bản hỏng; máy chủ dùng dữ liệu mặc định cho phần đó.' % ten
    return 'Sổ %s bị hỏng và không có bản dự phòng; máy chủ dùng dữ liệu mặc định cho phần đó, bản hỏng giữ ở %s.hong-*.' % (ten, ten)


def _nhan_bao(sk):
    """Nơi nhận báo của ghi_an_toan. Lúc khởi động thì gom vào kết quả; lúc đang chạy thì ghi lại phuc-hoi.json và một sự kiện (luồng riêng,
    để không giữ khoá của người đang đọc sổ)."""
    loai = sk.get('loai')
    ten = os.path.basename(str(sk.get('tep') or ''))
    with _khoa_kq:
        khoi_dong = _LUC['khoi_dong']
        if loai in ('lay_bak', 'chua_lay_lai') and not khoi_dong:
            now = time.time()
            if all(not isinstance(t, (int, float)) or now - t > 86400 for t in (KQ.get('luc'), KQ['luc_bao'])):
                KQ['lay_bak'], KQ['chua_lay_lai'] = [], []     # báo cũ đã quá 24 giờ, không còn lên trang: mục mới chỉ nói lần báo này
            KQ['luc_bao'] = now     # Cần để ý và thẻ Máy chủ xét 24 giờ theo giờ này khi máy chủ đã chạy lâu
        if loai == 'lay_bak':
            KQ['lay_bak'].append({'tep': ten, 'bak_luc': sk.get('bak_luc')})
        elif loai == 'chua_lay_lai':
            KQ['chua_lay_lai'].append(ten)
        else:
            if khoi_dong:
                KQ['loi'] += 1      # lỗi ghi, .bak quá lớn, khác ổ: chỉ đếm vào kết quả khi đang trong bước khởi động
    if loai not in ('lay_bak', 'chua_lay_lai'):
        _ghi_log('%s %s: %s' % (loai, ten, str(sk.get('chu') or '')[:300]))   # bộ chuyển đã báo mỗi đích, mỗi loại lỗi một lần
        return None
    if khoi_dong:
        return None

    def bao():
        _ghi_ph()
        emit('phuc_hoi', _cau_luc_chay(loai, ten, sk))
    th = threading.Thread(target=bao, name='phuc_hoi_bao', daemon=True)
    th.start()
    return th


def ping():
    """Giá trị phuc_hoi của /api/ping: 'dang' (dọn tệp tạm còn chạy nền), 'xong' (lần này đã phục hồi), 'khong' (lần trước tắt sạch)."""
    if KQ['dang']:
        return 'dang'
    return 'xong' if KQ['truoc'] in ('khong-sach', 'khong-ro') else 'khong'


def trang_thai():
    """Khoá phuc_hoi của /api/state: kết quả phục hồi của lần chạy này cộng dang, chỉ các trường đúng kiểu (mien.phuc_hoi_sach), hoặc None
    khi lần chạy này không có gì để báo."""
    ph = BAN['ph']
    return mien.phuc_hoi_sach(dict(ph, dang=KQ['dang'])) if ph else None
