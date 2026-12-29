# -*- coding: utf-8 -*-
"""B264 (chủ chốt 29/12/2026): máy mới xin nối Bàn Việc từ xa bằng mã máy, người điều hành duyệt ở mục Cần để ý.

Máy cài bằng tệp cài ở đâu cũng được: Syncthing đi kèm của máy đó gọi máy chủ qua discovery/relay toàn cầu (tram/noi_xa.py), nên máy
hiện ở danh sách chờ của Syncthing máy chủ. Màn khoá của máy đó hiện mã máy (7 ký tự đầu mã Syncthing); người dùng gửi mã cho người
điều hành. Người điều hành gõ tên bàn rồi bấm Duyệt: máy chủ thêm máy, chia thư mục bàn (chỉ tin nhắn, .stignore B49) và thư mục Chung,
và cấp tài khoản kiểu tự đặt (B36: lần đầu mở không cần mật khẩu, phải đặt tên và mật khẩu mới), nên không có mật khẩu tạm phải chuyển tay.

Đây là chỗ duy nhất máy chủ ghi vào Syncthing (B43 đã bỏ mọi lệnh ghi; B264 mở lại đúng ba việc: thêm máy, thêm máy vào thư mục bàn
và Chung, tạo thư mục bàn mới). Chỉ 127.0.0.1, khoá API đọc lúc gọi, không vào trạng thái, nhật ký hay trang.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402
from thienkhu import syncthing_tai_cho as stc, tai_khoan  # noqa: E402
import ssl  # noqa: E402

MAY = {'cho': [], 'luc': 0.0, 'loi': ''}     # máy đang chờ duyệt (lần hỏi gần nhất), lúc hỏi, lỗi hỏi gần nhất
QUET_GIAY = 15                                # trang hỏi trạng thái liên tục: Syncthing chỉ bị hỏi chừng này giây một lần
_KHOA = threading.Lock()


def st_goi(duong, body=None, method=None, het_gio=6):
    """Gọi Syncthing của máy chủ ở 127.0.0.1. Trả JSON (None khi thân rỗng). Không nối được hay Syncthing báo lỗi: OSError."""
    goc, khoa = stc.dia_chi()
    if urllib.parse.urlsplit(goc).hostname != '127.0.0.1':
        raise ValueError('chỉ gọi Syncthing tại chỗ')
    q = urllib.request.Request(goc + duong, data=json.dumps(body).encode('utf-8') if body is not None else None,
                               headers={'X-API-Key': khoa, 'Content-Type': 'application/json'},
                               method=method or ('POST' if body is not None else 'GET'))
    ctx = ssl._create_unverified_context() if goc.startswith('https') else None     # chứng chỉ tự ký của Syncthing, chỉ ở 127.0.0.1
    with urllib.request.urlopen(q, timeout=het_gio, context=ctx) as r:
        t = r.read().decode('utf-8')
    return json.loads(t) if t.strip() else None


def _q(s):
    return urllib.parse.quote(s, safe='')


def quet(now=None):
    """Hỏi Syncthing máy chủ danh sách máy đang chờ duyệt."""
    ds = st_goi('/rest/cluster/pending/devices') or {}
    MAY['cho'] = [{'id': i, 'ten': ' '.join(str((v or {}).get('name') or '').split())[:60], 'luc': str((v or {}).get('time') or '')[:40]}
                  for i, v in sorted(ds.items()) if isinstance(i, str) and len(i) >= 7]
    MAY['luc'], MAY['loi'] = now or time.time(), ''
    return MAY['cho']


def _cho_moi(now):
    if now - MAY['luc'] < QUET_GIAY:
        return
    with _KHOA:
        if now - MAY['luc'] < QUET_GIAY:
            return
        try:
            quet(now)
        except Exception as e:      # Syncthing máy chủ chưa chạy: không có máy chờ, không làm trang chậm
            MAY.update(cho=[], luc=now, loi=type(e).__name__)


def goi_y_ten(ten_may):
    """Gợi ý tên bàn cho ô nhập: bàn đã có trùng tên máy (máy cài lại) thì tên bàn đó, không thì để trống cho người điều hành gõ."""
    t = str(ten_may or '').lower()
    for b in mc.ban.ban_da_duyet():
        if b.lower() in t:
            return b
    return ''


def nx_can_de_y(now=None):
    """Mục Cần để ý: mỗi máy đang chờ một thẻ, kèm ô gõ tên bàn và nút Duyệt máy này."""
    now = time.time() if now is None else now
    _cho_moi(now)
    co = ', '.join(mc.ban.ban_da_duyet()[:12])
    return [{'muc': 'cao', 'ma': 'noi-xa-' + m['id'][:7], 'ai': '', 'nut': 'Duyệt máy này', 'do': {'do': 'may_duyet', 'id': m['id']},
             'nhap': goi_y_ten(m['ten']), 'nhap_ten': 'Tên bàn',
             'text': 'Máy “%s” xin nối Bàn Việc, mã máy %s.' % (m['ten'] or m['id'][:7], m['id'][:7]),
             'goi_y': ('Chỉ duyệt khi người dùng gửi đúng mã %s. Gõ tên bàn (chữ không dấu, số, gạch ngang) rồi bấm Duyệt: bàn đã có '
                       '(%s) thì máy này vào bàn đó; tên mới thì máy chủ tạo bàn mới. Người dùng tự đặt tên và mật khẩu lần đầu mở.'
                       % (m['id'][:7], co or 'chưa có bàn nào'))} for m in MAY['cho'][:10]]


def _cung(a, b):
    return os.path.normcase(os.path.normpath(str(a or '').rstrip('\\/'))) == os.path.normcase(os.path.normpath(str(b or '').rstrip('\\/')))


def _them_may(tm, mid):
    """Thêm máy vào một thư mục Syncthing (PUT cả thư mục); đã có thì thôi. True khi vừa thêm."""
    if any(d.get('deviceID') == mid for d in tm.get('devices') or []):
        return False
    tm['devices'] = list(tm.get('devices') or []) + [{'deviceID': mid}]
    st_goi('/rest/config/folders/' + _q(tm['id']), tm, 'PUT')
    return True


def duyet(b):
    """Lệnh may_duyet: {'id': mã Syncthing đầy đủ của máy chờ, 'ten': tên bàn}. Trả {'msg'} hay {'error'}."""
    mid, ten = str(b.get('id') or ''), str(b.get('ten') or '').strip()
    try:
        cho = quet()
    except Exception:
        logerr()
        return {'error': 'Syncthing trên máy chủ không trả lời. Kiểm tra Syncthing đang chạy rồi thử lại.'}
    m = next((x for x in cho if x['id'] == mid), None)
    if not m:
        return {'error': 'Máy này không còn trong danh sách chờ duyệt.'}
    if not mien.TEN_BAN.match(ten):
        return {'error': 'Tên bàn chỉ gồm chữ không dấu, số và gạch ngang, từ 2 đến 30 ký tự. Ví dụ: Lan, Hung-ke-toan.'}
    if ten.lower() == mc.doi_may.DOI_NGUOI.lower():
        return {'error': 'Đội máy chủ làm ngay trên máy host, không nối máy khác vào được.'}
    co_san = next((x for x in mc.ban.ban_da_duyet() if x.lower() == ten.lower()), None)
    ten = co_san or ten
    nha = os.path.join(KHO, 'Nhan-vien', ten)
    now = time.time()
    try:
        toi = st_goi('/rest/system/status')['myID']
        tm_ds = st_goi('/rest/config/folders') or []
        ban = next((f for f in tm_ds if _cung(f.get('path'), nha)), None)
        ma_moi = 'nv-' + ten.lower()
        if ban is None and any(f.get('id') == ma_moi for f in tm_ds):
            return {'error': 'Syncthing máy chủ đã có thư mục %s ở chỗ khác. Chọn tên bàn khác.' % ma_moi}
        if not any(d.get('deviceID') == mid for d in st_goi('/rest/config/devices') or []):
            d = st_goi('/rest/config/defaults/device') or {}
            d.update(deviceID=mid, name='%s (%s)' % (ten, m['ten'] or mid[:7]), introducer=False, autoAcceptFolders=False)
            st_goi('/rest/config/devices', d)
        if ban is None:
            os.makedirs(os.path.join(nha, '_hop-thu'), exist_ok=True)
            gat.ghi_de(os.path.join(nha, '.stignore'), mien.STIGNORE_BAN, ma_hoa='utf-8')   # danh sách trắng B49 có trước khi thư mục bàn vào Syncthing
            f = st_goi('/rest/config/defaults/folder') or {}
            f.update(id=ma_moi, label=ten, path=nha, type='sendreceive', devices=[{'deviceID': toi}, {'deviceID': mid}])
            st_goi('/rest/config/folders', f)
        else:
            _them_may(ban, mid)
        chung = next((f for f in tm_ds if _cung(f.get('path'), os.path.join(KHO, 'Chung'))), None)
        if chung:
            _them_may(chung, mid)
        cap = not tai_khoan.moi_nhat(KHO, ten)
        if cap:
            tai_khoan.ghi(KHO, ten, tai_khoan.soan_tu_dat(ten, now))
    except (OSError, ValueError, KeyError, TypeError):
        logerr()
        return {'error': 'Syncthing trên máy chủ không làm được việc này. Xem server.log.'}
    try:
        quet()
    except Exception:
        pass
    emit('device', 'Người điều hành duyệt máy “%s” (mã %s) nối Bàn Việc từ xa vào bàn %s%s'
         % (m['ten'] or mid[:7], mid[:7], ten, '' if co_san else ' (bàn mới)'), owner=ten)
    return {'msg': ('Đã duyệt máy %s vào bàn %s. Vài phút nữa máy đó nhận thư mục bàn và thư mục Chung; %s'
                    % (mid[:7], ten, 'người dùng bấm Vào rồi tự đặt tên và mật khẩu.' if cap else 'người dùng vào bằng mật khẩu đang có của bàn.'))
            + ('' if chung else ' Syncthing máy chủ chưa có thư mục Chung nên chưa chia được.')}
