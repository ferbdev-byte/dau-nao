# -*- coding: utf-8 -*-
"""Phòng Sao Lưu: chép kho ra Google Drive (luôn mã hoá) và ổ ngoài bằng rclone, thử khôi phục, giữ sổ từng lượt.

Đây là một toà có sẵn trên trang (mã `backup`): trang vẽ nó ở lô cố định, nên phòng này không nằm trong `server.PHONG`.
Vòng lặp chung của phòng ban chạy nó; sao lưu đêm là lịch hẹn giờ của chính phòng (`hen`), mỗi ngày một lần trong năm phút đầu của giờ đã đặt.
Sao lưu chỉ chép một chiều từ kho ra (`rclone copy`); bản cũ của file bị ghi đè được giữ trong `Kho-cu/<ngày-giờ>`.
Phòng không bao giờ xoá gì: không ở kho, không ở đích, kể cả khi gặp lỗi. Lệnh rclone phòng dùng: copy, copyto, check, cryptcheck, lsf,
listremotes, và config create/delete cho đúng mục cấu hình đăng nhập của nó (không đụng dữ liệu nào).

Google Drive chỉ nhận dữ liệu đã mã hoá: mọi lệnh chép, khôi phục và kiểm với cloud đi qua remote crypt (`remote_ma`), bọc thư mục
`<remote>:BaoLong-MaHoa`. Chưa có remote đó, hay có mà không phải loại crypt, thì cloud coi như chưa dùng được: không có đường nào chép bản rõ.
Khoá do người điều hành tự tạo bằng cong-cu/khoa-sao-luu.py và cất ngoài máy host; phòng không bao giờ thấy khoá.

Phạm vi chép: luật cố định (`bo_qua`, thêm `bo_qua_cloud` cho cloud), cộng một lượt quét kho ngay trước mỗi lượt chép: tệp hay thư mục nào
tên giống bí mật (`nhay_cam`, không phân biệt hoa thường, bỏ dấu, xét cả tên thư mục) thì bỏ theo đúng đường dẫn. Luật ghi ra một tệp lọc
cạnh nhật ký rclone, và lệnh kiểm toàn bộ dùng lại đúng tệp đó.

Mỗi nơi nhận (Google Drive `cloud`, ổ ngoài `ngoai`) có sổ riêng: lượt nào bắt đầu, kết thúc lúc nào, chép bao nhiêu file, đạt hay hỏng
và hỏng vì sao (mất mạng, hết chỗ, mất quyền, mất nơi nhận...). Đạt là rclone trả mã 0, không gì khác. Một nơi đạt không làm nơi kia đạt.
Sổ nằm trong `_DAU-NAO\\Nhat-ky\\sao-luu.json`, không có bí mật.

Thử khôi phục (`thu_khoi_phuc`): chép tệp kiểm tra (phòng tự ghi trước mỗi lượt) và điều lệ từ bản sao lưu về
`Cho-xoa\\thu-khoi-phuc\\<lúc>`, so mã băm SHA-256, đọc thử; rồi kiểm toàn bộ phạm vi đã chép (cryptcheck với Drive, check với ổ ngoài):
mọi tệp chưa sửa từ lúc sao lưu phải có ở đích và khớp mã băm. rclone đếm tệp không so được mã băm (chỉ so được cỡ) vào số "matching files"
và vẫn trả mã 0; phòng trừ chúng ra và coi lần thử là chưa xác minh, không đạt (ket_qua_thu). Với Drive còn kiểm: gốc Drive không có thư mục bản rõ (Kho, Kho-cu), và số
tệp trong thư mục mã hoá bằng số tệp giải mã được. Sao lưu tự động hằng đêm chỉ chạy khi người điều hành đã bật, và chỉ cho nơi nhận đã
thử khôi phục đạt.

Nối cloud: chỉ bằng ứng dụng Google riêng của công ty (google-oauth.json, loại Desktop app): ứng dụng chung của rclone đang bị Google ngừng,
và quyền drive.file gắn với ứng dụng đã tạo ra tệp. Phòng chỉ bảo rclone mở trang đăng nhập của Google trong trình duyệt trên máy chủ.
Người điều hành tự đăng nhập ở đó. Phòng không bao giờ thấy mật khẩu hay mã truy cập: rclone tự cất mã trong file cấu hình của nó, ngoài kho,
và phòng không đọc file đó. Mỗi ngày phòng hỏi Drive một lần (liệt kê gốc) để biết kết nối còn sống: ứng dụng để ở chế độ Testing thì
quyền tự hết sau 7 ngày, và lần hỏi đó báo ra trước khi tới lượt sao lưu.
"""
import datetime
import hashlib
import json
import os
import re
import threading
import time

from . import Phong, gio_chu, luc_truoc
from .. import ghi_an_toan as gat
from .. import mien

NHAN = {'cloud': 'Google Drive', 'ngoai': 'ổ ngoài'}
# Lý do hỏng, đọc từ đoạn nhật ký rclone của chính lượt đó. Xếp theo thứ tự ưu tiên khi một lượt có nhiều kiểu lỗi.
_LOAI = (
    ('het-cho', ('storagequotaexceeded', 'quota has been exceeded', 'quotaexceeded', 'not enough space', 'disk full', 'no space left')),
    ('quyen', ('invalid_grant', 'expired or revoked', 'cannot fetch token', "couldn't fetch token", 'unauthorized_client', 'invalid_client',
               'empty token', 'insufficientpermissions', 'insufficient permission', 'failed to configure token')),
    ('mat-dich', ('directory not found', 'cannot find the path', 'device is not ready', 'cannot find the drive')),
    ('gioi-han', ('ratelimitexceeded', 'rate limit exceeded', 'too many requests', 'dailylimitexceeded')),
    ('mang', ('no such host', 'dial tcp', 'connectex', 'i/o timeout', 'network is unreachable', 'tls handshake timeout', 'connection reset',
              'connection refused', 'no route to host', 'a connection attempt failed', 'wsarecv', 'context deadline exceeded')),
)
_DONG_LOI = ('ERROR', 'CRITICAL', 'NOTICE', 'Failed')      # chỉ đọc lý do ở dòng báo lỗi, không ở dòng tên file đã chép
CHU_LOI = {
    'het-cho': {'cloud': 'Google Drive của tài khoản sao lưu đã đầy', 'ngoai': 'Ổ ngoài đã đầy'},
    'quyen': {'cloud': 'Google Drive không còn cho phép (đăng nhập hết hạn hoặc bị gỡ quyền): ngắt rồi đăng nhập lại ở toà Cloud',
              'ngoai': 'Không ghi được vào ổ ngoài'},
    'mat-dich': {'cloud': 'Không thấy thư mục sao lưu trên Google Drive', 'ngoai': 'Không thấy ổ ngoài (bị rút ra giữa chừng?)'},
    'gioi-han': {'cloud': 'Google tạm giới hạn số lần gọi; lượt sau chạy lại', 'ngoai': 'Ổ ngoài báo bận'},
    'mang': {'cloud': 'Mất mạng hoặc không tới được Google lúc sao lưu', 'ngoai': 'Lỗi đọc ghi khi chép ra ổ ngoài'},
    'het-gio': {'cloud': 'Quá 6 giờ chưa chép xong nên máy chủ dừng lượt này', 'ngoai': 'Quá 6 giờ chưa chép xong nên máy chủ dừng lượt này'},
    'ngat': {'cloud': 'Lượt này bị ngắt giữa chừng khi máy chủ khởi động lại', 'ngoai': 'Lượt này bị ngắt giữa chừng khi máy chủ khởi động lại'},
}
# Ứng dụng Google ở chế độ Testing: quyền tự hết sau 7 ngày. Mất quyền quanh mốc đó thì nói thẳng cách sửa.
GOI_Y_TESTING = (' Mất quyền quanh ngày thứ 7 sau khi nối thường là vì ứng dụng Google còn ở chế độ Testing: vào Google Auth Platform, '
                 'mục Audience, bấm Publish app, rồi ngắt và đăng nhập lại.')
CHU_UNG_DUNG = {
    'dung': 'Đã thấy ứng dụng Google riêng của công ty (google-oauth.json), lần nối sẽ dùng ứng dụng này.',
    'thieu': 'Chưa có tệp ứng dụng Google riêng của công ty (%APPDATA%\\TrungTam\\google-oauth.json), nên chưa nối được.',
    'sai-loai': 'Tệp google-oauth.json không phải của loại ứng dụng Desktop app: tạo client loại Desktop app rồi tải lại JSON.',
    'hong': 'Tệp google-oauth.json đọc không được hoặc thiếu client_id, client_secret: tải lại JSON từ Google Auth Platform.',
}
CHU_LAC = {
    'ao-hoa': 'máy chủ đang đọc tệp cấu hình rclone trong vùng ảo hoá của một ứng dụng đóng gói (như ứng dụng Claude)',
    'msix': 'tệp cấu hình rclone nằm trong vùng ảo hoá của một ứng dụng đóng gói (như ứng dụng Claude)',
    'canh-rclone': 'tệp cấu hình rclone nằm cạnh rclone.exe',
    'nha': 'tệp cấu hình rclone nằm trong thư mục nhà',
    'remote-la': 'cấu hình rclone của máy chủ có một remote không phải của máy chủ',
}
_CHEP = re.compile(r': Copied \((?:new|replaced existing)\)')
_KIEM = re.compile(r'Checks:\s+(\d+)\s*/\s*(\d+)')
_LOI_SO = re.compile(r'Errors:\s+(\d+)')
_KHOP = re.compile(r'(\d+) matching files')
_LECH = re.compile(r'(\d+) differences found')
_THIEU = re.compile(r'(\d+) files missing')
# rclone (fs/operations/check.go, dùng chung cho check và cryptcheck): tệp cùng cỡ mà không so được mã băm vẫn được cộng vào "matching files",
# rồi đếm riêng ở "hashes could not be checked"; mã thoát chỉ khác 0 khi có tệp lệch hay thiếu. Số tệp đã so mã băm = khớp - không kiểm được.
_KHONG_KIEM = re.compile(r'(\d+) hashes could not be checked')
LENH_DUOC = frozenset(('copy', 'copyto', 'check', 'cryptcheck', 'lsf', 'lsd', 'listremotes', 'config'))   # mọi lệnh rclone phòng được chạy


def luat(ds):
    """Bộ lọc rclone theo thứ tự, luật đầu tiên khớp thì dùng: '+ mẫu' là chép, '- mẫu' là bỏ; mẫu không có dấu thì là bỏ."""
    return [x if x[:2] in ('+ ', '- ') else '- ' + x for x in (str(y) for y in ds) if x.strip()]


def thoat(duong):
    """Đường dẫn thật thành mẫu rclone khớp đúng nó: thoát các ký tự đặc biệt của mẫu (\\ * ? [ ] { })."""
    return re.sub(r'([\\*?\[\]{}])', r'\\\1', duong)


def _di(kho, vao):
    """Đi khắp phạm vi sao lưu của kho, sinh (các phần đường dẫn, là thư mục, mục scandir). Trong _DAU-NAO chỉ đi Nhat-ky, Bao-cao và tệp ở gốc
    (phần còn lại không chép). vao(phần, mục) → False thì không đi vào thư mục đó. Không đọc nội dung tệp nào, không theo lối tắt."""
    def con(thu_muc):
        try:
            return sorted(os.scandir(thu_muc), key=lambda e: e.name)
        except OSError:
            return []

    def di(thu_muc, phan):
        for e in con(thu_muc):
            try:
                la_tm = e.is_dir(follow_symlinks=False)
            except OSError:
                continue
            p = phan + [e.name]
            if la_tm and not phan and e.name.lower() == '_dau-nao':
                for e2 in con(e.path):
                    try:
                        la_tm2 = e2.is_dir(follow_symlinks=False)
                    except OSError:
                        continue
                    if la_tm2 and e2.name.lower() in ('nhat-ky', 'bao-cao'):
                        yield p + [e2.name], True, e2
                        if vao(p + [e2.name], e2):
                            yield from di(e2.path, p + [e2.name])
                    elif not la_tm2:
                        yield p + [e2.name], False, e2
                continue
            yield p, la_tm, e
            if la_tm and vao(p, e):
                yield from di(e.path, p)
    if os.path.isdir(kho):
        yield from di(kho, [])


def quet_bi_mat(kho, nhay_cam, he_thong=(), bo_thu_muc=('.stversions', '.stfolder', '.claude')):
    """Những gì trong phạm vi sao lưu có tên giống bí mật: [(đường dẫn kiểu a/b/c, là thư mục)]. Thư mục giống bí mật thì lấy cả thư mục,
    không đi vào trong. Thư mục hệ thống (he_thong: các cặp cha/con như _hop-thu/tai-khoan) có luật riêng nên bỏ qua."""
    bo = {x.lower() for x in bo_thu_muc}
    ht = {(a.lower(), b.lower()) for a, b in he_thong}

    def he(p):
        return len(p) > 1 and (p[-2].lower(), p[-1].lower()) in ht

    def vao(p, e):
        return p[-1].lower() not in bo and not he(p) and not nhay_cam(p[-1])
    return [('/'.join(p), la_tm) for p, la_tm, e in _di(kho, vao) if p[-1].lower() not in bo and not he(p) and nhay_cam(p[-1])]


# Hàng rào quyền của Claude (.claude\settings.json ở gốc kho và trong từng bàn) được chép vì không ở đâu khác. Thư mục bàn đồng bộ hai chiều
# nên máy nhân viên ghi được vào tệp đó: trước mỗi lượt, tệp nào có gì ngoài luật quyền (env, hooks, apiKeyHelper...) hay có chuỗi giống mã
# truy cập, mật khẩu thì không lên Google Drive, và người điều hành được báo. Ổ ngoài vẫn nhận như mọi tệp khác.
RAO_KHOA = frozenset(('permissions', '$schema'))
RAO_QUYEN = {'allow': list, 'deny': list, 'ask': list, 'additionalDirectories': list, 'defaultMode': str, 'disableBypassPermissionsMode': str}
_GIONG_MA = re.compile(r'sk-ant-|\bsk-[a-z0-9]{16}|\bgh[pousr]_|github_pat_|glpat-|\bxox[abprs]-|\bakia[0-9a-z]{12}|\baiza[0-9a-z_\-]{16}|\bya29\.'
                       r'|-----begin|\beyj[a-z0-9_\-]{8,}\.|bearer\s|authorization\s*:|(?:password|passwd|token|secret|api[_-]?key)\s*[=:]\s*\S'
                       r'|[a-z0-9+_\-]{40,}', re.I)


def rao_sach(duong, gioi_han=64 << 10):
    """Một tệp .claude\\settings.json chỉ có luật quyền và không chuỗi nào giống mã truy cập hay mật khẩu: (True, ''). Không thì (False, lý do);
    lý do chỉ nêu tên khoá, không chép lại giá trị nào trong tệp."""
    try:
        if os.path.getsize(duong) > gioi_han:
            return False, 'tệp lớn bất thường'
        with open(duong, encoding='utf-8-sig') as f:
            j = json.load(f)
    except (OSError, ValueError):
        return False, 'không đọc được như JSON'
    if not isinstance(j, dict):
        return False, 'không phải bảng cài đặt'
    la = sorted(str(k) for k in j if k not in RAO_KHOA)
    if la:
        return False, 'có khoá ngoài luật quyền: ' + ', '.join(la)[:120]
    q = j.get('permissions', {})
    if not isinstance(q, dict):
        return False, 'permissions không đúng dạng'
    la = sorted(str(k) for k in q if k not in RAO_QUYEN)
    if la:
        return False, 'permissions có khoá lạ: ' + ', '.join(la)[:120]
    chu = [j['$schema']] if '$schema' in j else []
    for k, kieu in RAO_QUYEN.items():
        if k in q:
            v = q[k]
            if not (isinstance(v, list) and all(isinstance(x, str) for x in v) if kieu is list else isinstance(v, str)):
                return False, 'permissions.%s không đúng dạng' % k
            chu += v if kieu is list else [v]
    if any(not isinstance(x, str) or _GIONG_MA.search(x) for x in chu):
        return False, 'có chuỗi giống mã truy cập hay mật khẩu'
    return True, ''


def _con(thu_muc, ten):
    """Các mục trong thu_muc tên ten, không phân biệt hoa thường (rclone chạy --ignore-case)."""
    try:
        return [os.path.join(thu_muc, x) for x in sorted(os.listdir(thu_muc)) if x.lower() == ten]
    except OSError:
        return []


def quet_rao(kho):
    """Hàng rào quyền trong phạm vi sao lưu (gốc kho và Nhan-vien\\<bàn>) không sạch: [(đường dẫn a/b/c, lý do)]."""
    noi = [kho] + [os.path.join(nv, b) for nv in _con(kho, 'nhan-vien') if os.path.isdir(nv) for b in sorted(os.listdir(nv))
                   if os.path.isdir(os.path.join(nv, b))]
    ra = []
    for d in noi:
        for p in (f for c in _con(d, '.claude') for f in _con(c, 'settings.json')):
            if os.path.isfile(p):
                ok, ly_do = rao_sach(p)
                if not ok:
                    ra.append((os.path.relpath(p, kho).replace(os.sep, '/'), ly_do))
    return ra


def tep_sua_tu(kho, moc, bo_thu_muc=('.stversions', '.stfolder')):
    """Các tệp trong phạm vi sao lưu sửa (hay tạo) từ lúc moc trở đi, dạng a/b/c: kiểm toàn bộ bỏ qua chúng, vì bản trên đích có thể là bản trước."""
    bo = {x.lower() for x in bo_thu_muc}
    ra = []
    for p, la_tm, e in _di(kho, lambda p, e: p[-1].lower() not in bo):
        if not la_tm:
            try:
                # chặt (>): trên Windows tệp kiểm tra ghi ngay trước lượt có thể mang đúng giờ moc (cùng một tích đồng hồ) mà vẫn là bản đã chép;
                # tệp sửa trong đúng tích đó thì vẫn được kiểm (lệch thì báo không đạt, không báo đạt nhầm)
                if e.stat(follow_symlinks=False).st_mtime > moc:
                    ra.append('/'.join(p))
            except OSError:
                continue
    return ra


def doc_nhat_ky(chu):
    """Đoạn nhật ký rclone của một lượt thành số đo: số file đã chép, số file kiểm (không đổi), số lỗi, kiểu lỗi nếu có."""
    thap = '\n'.join(d for d in chu.splitlines() if any(x in d for x in _DONG_LOI)).lower()
    kiem = _KIEM.findall(chu)
    loi = _LOI_SO.findall(chu)
    loai = ''
    for ten, dau in _LOAI:
        if any(d in thap for d in dau):
            loai = ten
            break
    return {'chep': len(_CHEP.findall(chu)), 'kiem': int(kiem[-1][1]) if kiem else None, 'loi': int(loi[-1]) if loi else None, 'loai': loai}


def doc_kiem(chu):
    """Đoạn nhật ký của một lệnh check/cryptcheck thành số đo: số tệp khớp, lệch, thiếu ở đích, không kiểm được mã băm."""
    def so(m):
        x = m.findall(chu)
        return int(x[-1]) if x else 0
    return {'khop': so(_KHOP), 'lech': so(_LECH), 'thieu': so(_THIEU), 'khong_kiem': so(_KHONG_KIEM), 'loai': doc_nhat_ky(chu)['loai']}


KET_QUA_THU = {'dat': 'đạt', 'chua-xac-minh': 'chưa xác minh', 'khong-dat': 'không đạt'}


def chua_xac_minh(thu):
    """Số tệp trong phạm vi kiểm toàn bộ của một lần thử khôi phục mà rclone chỉ so được cỡ, chưa so mã băm."""
    try:
        return max(int(((thu or {}).get('toan_bo') or {}).get('khong_kiem') or 0), 0)
    except (TypeError, ValueError, AttributeError):
        return 0


def ly_do_chua_xac_minh(n):
    return '%d tệp chỉ so được cỡ, chưa xác minh nội dung bằng mã băm' % n


XU_LY_CHUA_XAC_MINH = 'cách xử lý: docs\\SO-TAY-SU-CO.md, mục Sao lưu báo hỏng, quá hạn hay thử khôi phục không đạt'


THU_CHU = {'chua-xac-minh': 'thử khôi phục chưa xác minh', 'khong-dat': 'thử khôi phục không đạt',
           'dat': 'chưa thử khôi phục lại sau lần nối lại'}


def chu_thu_noi(thu_dat, thu_kq):
    """Trạng thái thử khôi phục của một nơi nhận chưa thử khôi phục đạt, cho dòng báo cáo sáng và thẻ trên trang. '' khi đã đạt."""
    return '' if thu_dat else THU_CHU.get(thu_kq, 'chưa thử khôi phục')


def ket_qua_thu(thu):
    """Kết quả một lần thử khôi phục: 'dat', 'chua-xac-minh' hay 'khong-dat'. Chỉ 'dat' khi sổ ghi đạt và mọi tệp trong phạm vi kiểm toàn bộ
    đã so mã băm. Bản ghi cũ (trước khi có khoá ket_qua) ghi đạt mà còn tệp chỉ so được cỡ thì là chưa xác minh, không tính là đạt."""
    if not thu:
        return 'khong-dat'
    if thu.get('dat') and not chua_xac_minh(thu):
        return 'dat'
    if thu.get('dat') or thu.get('ket_qua') == 'chua-xac-minh':
        return 'chua-xac-minh'
    return 'khong-dat'


def chu_loi(lan):
    """Một câu nói vì sao lượt đó hỏng, cho trang và tin nhắn."""
    d = 'cloud' if lan.get('dich') == 'cloud' else 'ngoai'
    if lan.get('loai') in CHU_LOI:
        return CHU_LOI[lan['loai']][d]
    return 'rclone báo lỗi (mã %s), xem C:\\rclone\\backup.log' % lan.get('ma')


def bam(duong):
    h = hashlib.sha256()
    with open(duong, 'rb') as f:
        for khuc in iter(lambda: f.read(1 << 20), b''):
            h.update(khuc)
    return h.hexdigest()


def doc_duoc(duong):
    """Tệp khôi phục về có mở và đọc được không: tệp chữ phải đọc được bằng UTF-8 và không rỗng."""
    try:
        with open(duong, 'rb') as f:
            b = f.read(4 << 20)
        return bool(b.decode('utf-8').strip())
    except (OSError, UnicodeDecodeError):
        return False


def gio_ke(gio, now, da_chay_hom_nay):
    """Lần tự động kế tiếp: hôm nay nếu chưa tới giờ (hoặc đang trong năm phút và chưa chạy), không thì ngày mai."""
    d = datetime.datetime.fromtimestamp(now)
    hom_nay = d.replace(hour=gio[0], minute=gio[1], second=0, microsecond=0)
    if (d.hour, d.minute) < (gio[0], gio[1] + 5) and not da_chay_hom_nay:
        return hom_nay.timestamp()
    return (hom_nay + datetime.timedelta(days=1)).timestamp()


def gio_ngay(t):
    return datetime.datetime.fromtimestamp(t).strftime('%H:%M %d/%m')


def hoa(s):
    return s[:1].upper() + s[1:]


def _tt_ung_dung(kq):
    """Kết quả oauth() thành (tình trạng, (client_id, client_secret) hay None). Nhận cả dạng cũ: cặp mã hoặc None."""
    if isinstance(kq, tuple) and len(kq) == 2 and kq[0] in CHU_UNG_DUNG:
        return kq[0], (kq[1] if kq[0] == 'dung' else None)
    if isinstance(kq, tuple) and len(kq) == 2 and all(isinstance(x, str) for x in kq):
        return 'dung', kq
    return 'thieu', None


class ThuKho(Phong):
    ma, ten, mau, nhip, co_san = 'backup', 'Sao Lưu', '#e3a008', 3, True
    vai_tro = 'Phòng Sao Lưu: chép kho ra Google Drive (mã hoá) và ổ ngoài'
    icon = 'sao_luu'
    HAN_DANG_NHAP = 300      # giây chờ người điều hành đăng nhập Google trong trình duyệt
    HAN_CHEP = 6 * 3600      # một lượt chép quá sáu giờ thì dừng
    HAN_KIEM = 3600          # lệnh kiểm toàn bộ khi thử khôi phục
    QUA_HAN = 26 * 3600      # lịch hằng đêm: quá 26 giờ chưa có lượt đạt là quá hạn
    KIEM_NOI = 24 * 3600     # hỏi Drive một lần mỗi ngày để biết kết nối còn sống
    CHUAN_BI_LAN, CHUAN_BI_CACH = 3, 3600      # tự chuẩn bị: mỗi bước thử tối đa 3 lần, cách nhau một giờ
    GIU_LAN, GIU_THU = 60, 20
    # tệp thử khôi phục, theo đường dẫn trong kho: tệp kiểm tra phòng tự ghi trước mỗi lượt (so với mã băm lúc sao lưu), và điều lệ (không nhạy cảm)
    MAU = ('_DAU-NAO/Nhat-ky/kiem-sao-luu.txt', 'DIEU-LE.md')
    MAU_BAM = '_DAU-NAO/Nhat-ky/kiem-sao-luu.sha256'      # mã băm của tệp kiểm tra, đi cùng nó: máy khác chỉ có khoá vẫn tự so được

    def __init__(self, kho, dich, nhat_ky, remote, bo_qua, chay, bao, nhan, bao_loi, chay_noi=None, gio=(22, 0), so=None, bo_qua_cloud=(),
                 chay_chep=None, con_song=None, noi_thu=None, remote_ma='', co_remote=None, oauth=None, ten_cong_ty='',
                 ds_remote=None, chay_ra=None, nhay_cam=None, he_thong=(), truoc=None, lac=None, remote_khac=(), thu_muc_ma='BaoLong-MaHoa',
                 tu_chuan_bi=False, doc_so_ngay=True):
        self.kho, self.dich, self.nhat_ky, self.remote = kho, dich, nhat_ky, remote
        self.loc, self.loc_cloud = luat(bo_qua), luat(bo_qua_cloud) + luat(bo_qua)    # nơi nhận cloud bỏ thêm những gì không được lên mạng
        self.chay, self.bao, self.nhan, self.bao_loi = chay, bao, nhan, bao_loi
        # dich() → (đường dẫn rclone hoặc None, đã nối remote cloud gốc chưa, (gốc ổ ngoài, nhãn) hoặc None)
        # chay(lệnh, hết giờ) → mã thoát; bao(loại, chữ) ghi nhật ký; nhan(chữ) báo người điều hành; bao_loi() ghi lỗi
        # chay_chep(lệnh, hết giờ, khi_chay) → mã thoát, gọi khi_chay(pid) ngay khi rclone chạy; ném TimeoutExpired khi quá giờ
        # chay_ra(lệnh, hết giờ) → (mã thoát, chữ rclone in ra): liệt kê để kiểm, không lệnh nào in mã truy cập
        self.chay_chep = chay_chep or (lambda lenh, het_gio, khi_chay=None: self.chay(lenh, het_gio))
        self.chay_ra = chay_ra                              # không có thì không hỏi Drive hằng ngày (máy chủ luôn có)
        self.con_song = con_song or (lambda pid: False)     # con_song(pid): rclone của lượt trước (trước khi máy chủ khởi động lại) còn chạy không
        self.khoa = threading.Lock()            # mỗi lúc chỉ một lượt sao lưu hay thử khôi phục
        # chay_noi(lệnh, hết giờ, thay_link) → mã thoát; ném TimeoutExpired khi quá giờ. thay_link(đường link) được gọi khi rclone in ra link đăng nhập
        self.chay_noi, self.khoa_noi, self._khoa_kiem_noi = chay_noi, threading.Lock(), threading.Lock()
        self._noi = {'tt': '', 'loi': '', 'link': ''}   # tt: rỗng, 'dang-cho', 'xong' hoặc 'loi'
        self._dich, self._dich_luc, self._remotes = (None, False, None), 0, {}
        self._ung_dung, self._lac, self._thu_muc = 'thieu', [], []
        self._thu_lai_luc = 0.0                         # lần gần nhất hen gọi thử lại lượt đêm hỏng: không gọi lại mỗi nhịp khi chưa có kết quả
        self.gio, self._tu_dong = tuple(gio), None     # giờ sao lưu tự động mỗi đêm; ngày đã tới lượt tự động gần nhất
        self._no = self._no_bao = None                  # ngày mà lượt tự động gặp khoá bận nên chưa chép (_ban); ngày đã báo việc đó
        self.so_tep = so                                # sổ sao lưu (JSON); None thì chỉ giữ trong bộ nhớ
        self.tep_chay = os.path.join(os.path.dirname(nhat_ky), 'sao-luu.dang-chay') if nhat_ky else ''   # dấu lượt đang chạy: {pid, dich, bat_dau}
        self.noi_thu = noi_thu or os.path.join(kho, '_DAU-NAO', 'Cho-xoa', 'thu-khoi-phuc')
        self.remote_ma, self.co_remote, self.oauth, self.ten_cong_ty = remote_ma, co_remote, oauth, ten_cong_ty
        # ds_remote() → {tên remote: loại} trong cấu hình rclone (chỉ tên và loại). nhay_cam(tên) → tên giống bí mật; he_thong: cặp thư mục có luật riêng
        # truoc() → chữ: việc làm ngay trước mỗi lượt chép (chụp sổ mục lục). lac() → [{'duong', 'loai'}]: tệp cấu hình rclone nằm sai chỗ
        self.ds_remote, self.nhay_cam, self.he_thong, self.truoc, self.lac = ds_remote, nhay_cam, tuple(he_thong), truoc, lac
        self.remote_khac, self.thu_muc_ma = tuple(remote_khac), thu_muc_ma
        self.tu_chuan_bi = tu_chuan_bi     # tự chuẩn bị Google Drive: lượt đầu, thử khôi phục, bật tự động (buoc_chuan_bi)
        self._so_khoa, self._dau_khoa, self._ngoai = threading.Lock(), threading.Lock(), False
        self._so = self._doc_so() if doc_so_ngay else None   # doc_so_ngay=False: không mở sổ lúc dựng (nạp mô-đun); đọc ở lần dùng đầu tiên

    # ---------- sổ ----------
    @property
    def so(self):
        """Sổ sao lưu; chưa đọc (doc_so_ngay=False) thì đọc qua doc_json ở lần dùng đầu tiên: máy chủ, công cụ hay diễn tập nạp server.py
        như mô-đun đều thấy sổ đã lưu mà bản máy chủ thứ hai (không dùng sổ) vẫn không mở tệp nào (hồi quy K36 của 83d94ac)."""
        if self._so is None:
            self._so = self._doc_so()
        return self._so

    @so.setter
    def so(self, gia_tri):
        self._so = gia_tri

    def nap_so(self):
        """Đọc lại sổ qua doc_json (sổ hỏng thì lấy .bak): máy chủ gọi ở bước nạp sau bước phục hồi."""
        with self._so_khoa:
            self.so = self._doc_so()

    def _doc_so(self, doc=True):
        so = {'v': 1, 'tu_dong': False, 'lan': [], 'thu': [], 'noi_voi': '', 'noi_luc': 0.0, 'truy_cap_ok': 0.0, 'noi_kiem': {},
              'tat_tay': False, 'chuan_bi': {}}    # tat_tay: người điều hành đã tự tắt sao lưu tự động; chuan_bi: bước tự chuẩn bị, số lần, lúc
        if self.so_tep and doc:
            try:
                d, _ = gat.doc_json(self.so_tep)
                if isinstance(d, dict):
                    for k in so:
                        kieu = (int, float) if isinstance(so[k], float) else type(so[k])
                        if k in d and isinstance(d[k], kieu) and not (kieu is not bool and isinstance(d[k], bool)):
                            so[k] = d[k]
            except (OSError, ValueError):
                pass
        return so

    def _ghi_so(self):
        if not self.so_tep:
            return
        try:
            os.makedirs(os.path.dirname(self.so_tep), exist_ok=True)
            gat.ghi_json(self.so_tep, self.so, bak=True, ma_hoa='utf-8', ensure_ascii=False)
        except OSError:
            self.bao_loi()

    def _them(self, khoa, ban_ghi, giu):
        with self._so_khoa:
            self.so[khoa] = (self.so[khoa] + [ban_ghi])[-giu:]
            if ban_ghi.get('dich') == 'cloud' and ban_ghi.get('dat'):
                self.so['truy_cap_ok'] = ban_ghi.get('ket_thuc') or ban_ghi.get('luc') or time.time()
            self._ghi_so()

    def _gan_nhat(self, ds, key, dat=None):
        for x in reversed(self.so[ds]):
            if x.get('dich') == key and (dat is None or bool(x.get('dat')) == dat):
                return x
        return None

    def thu_dat(self, key):
        """Lần thử khôi phục gần nhất từ nơi nhận này đạt chưa. Chưa đạt thì nơi đó chưa vào lịch tự động.
        Với Drive, lần đạt phải sau lần nối gần nhất: nối lại (máy host dựng lại có sổ khôi phục từ bản sao lưu, hay đổi tài khoản) thì
        thử lại rồi mới tự động chép tiếp."""
        t = self._gan_nhat('thu', key)
        if key == 'cloud' and t and (t.get('luc') or 0) < (self.so.get('noi_luc') or 0):
            return False
        return ket_qua_thu(t) == 'dat'        # còn tệp chỉ so được cỡ (chưa xác minh) thì không tính là đạt, kể cả bản ghi cũ

    # ---------- lượt đang chạy, kể cả lượt có từ trước khi máy chủ khởi động lại ----------
    def _ghi_dau(self, key, bat_dau, auto):
        def ghi(pid):
            try:
                os.makedirs(os.path.dirname(self.tep_chay), exist_ok=True)
                gat.ghi_json(self.tep_chay, {'pid': int(pid), 'dich': key, 'bat_dau': bat_dau, 'tu_dong': bool(auto)}, ma_hoa='utf-8')
            except (OSError, ValueError, TypeError):
                pass
        return ghi

    def _xoa_dau(self):
        try:
            os.remove(self.tep_chay)
        except OSError:
            pass

    def ngoai_dang_chay(self):
        """rclone của một lượt bắt đầu trước khi máy chủ khởi động lại còn chạy không. Hết chạy thì ghi lượt đó là bị ngắt (không biết kết quả)."""
        if not self.tep_chay or self.khoa.locked() or not os.path.exists(self.tep_chay):
            return False
        with self._dau_khoa:
            try:
                with open(self.tep_chay, encoding='utf-8') as f:
                    d = json.load(f)
                pid = int(d.get('pid'))
            except FileNotFoundError:
                return False
            except (OSError, ValueError, TypeError, AttributeError):
                self._xoa_dau()
                return False
            if self.con_song(pid):
                return True
            self._xoa_dau()
            if any(x.get('bat_dau') == d.get('bat_dau') and x.get('dich') == d.get('dich') for x in self.so['lan']):
                return False                    # lượt đó đã xong và đã vào sổ, chỉ còn sót dấu
        key = d.get('dich') if d.get('dich') in NHAN else 'cloud'
        lan = {'dich': key, 'bat_dau': float(d.get('bat_dau') or 0), 'ket_thuc': time.time(), 'ma': None, 'dat': False, 'loai': 'ngat',
               'chep': 0, 'kiem': None, 'loi': None, 'tu_dong': bool(d.get('tu_dong'))}
        self._them('lan', lan, self.GIU_LAN)
        self.bao('backup', 'Phòng Sao Lưu: lượt chép lên %s bắt đầu %s bị ngắt khi máy chủ khởi động lại, không biết kết quả' % (NHAN[key], gio_ngay(lan['bat_dau'])))
        return False

    def ban(self):
        """Đang chép hay đang thử khôi phục (máy chủ cập nhật thì chờ)."""
        return self.khoa.locked() or self.ngoai_dang_chay()

    # ---------- remote, ứng dụng Google, cấu hình lạc chỗ ----------
    def _doc_remote(self):
        if self.ds_remote:
            try:
                return dict(self.ds_remote() or {})
            except Exception:
                self.bao_loi()
                return {}
        if self.co_remote:          # dạng cũ: chỉ biết có hay không
            return {t: ('crypt' if t == self.remote_ma else 'drive') for t in (self.remote, self.remote_ma) if t and self.co_remote(t)}
        return {}

    def _ma_tt(self, goc):
        """Tình trạng remote mã hoá khi đã nối Drive: 'ok', 'thieu' (chưa có), 'sai-loai' (có mà không phải crypt)."""
        if not goc:
            return ''
        loai = self._remotes.get(self.remote_ma, '') if self.remote_ma else ''
        return 'ok' if loai == 'crypt' else ('sai-loai' if loai else 'thieu')

    def _cloud_dung(self, goc):
        """Cloud dùng được để chép: đã nối Drive và có remote crypt. Không có đường nào chép bản rõ lên cloud."""
        return bool(goc) and self._ma_tt(True) == 'ok'

    def _oauth_tt(self):
        if not self.oauth:
            return 'thieu', None
        try:
            return _tt_ung_dung(self.oauth())
        except Exception:
            self.bao_loi()
            return 'hong', None

    def _tim_lac(self):
        ds = []
        if self.lac:
            try:
                ds = [dict(x) for x in (self.lac() or []) if isinstance(x, dict) and x.get('loai') in CHU_LAC]
            except Exception:
                self.bao_loi()
        cua_minh = {self.remote, self.remote_ma} | set(self.remote_khac)
        ds += [{'duong': t, 'loai': 'remote-la', 'kieu': k} for t, k in sorted(self._remotes.items()) if t not in cua_minh]
        return ds

    # ---------- trạng thái và thẻ ----------
    def dau(self):
        return {'installed': False, 'last': None, 'goc': False, 'cloud': False, 'ext': None, 'running': False, 'noi': '', 'noi_loi': '', 'noi_link': '',
                'tu_dong': False, 'tiep': None, 'dich': {}, 'thu': None, 'ma_hoa': True, 'ma_tt': '', 'ma_hoa_thieu': False, 'noi_voi': '',
                'ung_dung': 'thieu', 'noi_luc': None, 'truy_cap_ok': None, 'noi_kiem': None, 'ban_ro': [], 'lac': [], 'dem': None, 'thu_muc': []}

    def _luot_dem(self, now):
        """Lượt đêm còn hỏng (mien.sao_luu_dem) cho trạng thái: số lượt, đã tới giờ thôi thử lại chưa, nơi hỏng, lỗi bằng lời. None khi không hỏng."""
        d = mien.sao_luu_dem(self.so['lan'], self.gio, now)
        if not d:
            return None
        return {'lan': d['lan'], 'het': d['het'], 'thu_lai': d['thu_lai'], 'dich': [x.get('dich') for x in d['hong']],
                'loi': '; '.join('%s: %s' % (NHAN.get(x.get('dich'), ''), chu_loi(x)) for x in d['hong'])}

    def _ds_thu_muc(self):
        """Tên các thư mục cấp cao của kho (không đọc gì bên trong), cho mục Cần để ý khi chưa có bản sao nào."""
        try:
            return sorted(e.name for e in os.scandir(self.kho) if e.is_dir(follow_symlinks=False) and not e.name.startswith('.'))
        except OSError:
            return []

    def kiem(self, truoc, now):
        if now - self._dich_luc > 60:           # dò rclone, remote và ổ ngoài mỗi phút một lần là đủ
            self._dich_luc, self._dich = now, self.dich()
            self._remotes = self._doc_remote() if self._dich[0] else {}
            self._ngoai = self.ngoai_dang_chay()
            self._ung_dung = self._oauth_tt()[0]
            self._lac = self._tim_lac()
            self._thu_muc = self._ds_thu_muc()
        tg = self._dich
        goc = bool(tg[1])
        ma_tt = self._ma_tt(goc)
        cloud = goc and ma_tt == 'ok'
        co = {k: v for k, v in (('cloud', cloud), ('ngoai', bool(tg[2]))) if v}
        dich = {k: self._tom_tat(k, now) for k in co}
        oks = [d['ok'] for d in dich.values() if d['ok']]
        thu = self.so['thu'][-1] if self.so['thu'] else None
        lich = [k for k in dich if dich[k]['lich']]
        tiep = gio_ke(self.gio, now, self._tu_dong == datetime.datetime.fromtimestamp(now).date()) if lich else None
        nk = self.so.get('noi_kiem') or {}
        if goc and tg[0] and self.chay_ra and not self.khoa.locked() and now - float(nk.get('luc') or 0) >= self.KIEM_NOI \
                and self._khoa_kiem_noi.acquire(blocking=False):
            threading.Thread(target=self._kiem_noi, args=(tg[0],), daemon=True).start()
        return {'installed': bool(tg[0]), 'last': max(oks) if oks else None, 'goc': goc, 'cloud': cloud, 'ext': tg[2][1] if tg[2] else None,
                'running': self.khoa.locked() or self._ngoai,
                'noi': self._noi['tt'], 'noi_loi': self._noi['loi'], 'noi_link': self._noi['link'],
                'tu_dong': bool(self.so['tu_dong']), 'tiep': tiep, 'dich': dich,
                'thu': {'luc': thu['luc'], 'dich': thu['dich'], 'dat': ket_qua_thu(thu) == 'dat', 'ket_qua': ket_qua_thu(thu),
                        'chu': self._chu_thu(thu)} if thu else None,
                'ma_hoa': True, 'ma_tt': ma_tt, 'ma_hoa_thieu': goc and ma_tt != 'ok', 'noi_voi': self.so.get('noi_voi', ''),
                'ung_dung': self._ung_dung, 'noi_luc': self.so.get('noi_luc') or None, 'truy_cap_ok': self.so.get('truy_cap_ok') or None,
                'noi_kiem': {k: nk.get(k) for k in ('luc', 'dat', 'loai')} if nk else None, 'ban_ro': list(nk.get('ban_ro') or []) if goc else [],
                'lac': self._lac, 'dem': self._luot_dem(now), 'thu_muc': list(self._thu_muc)}

    def _tom_tat(self, key, now):
        ok, hong = self._gan_nhat('lan', key, True), self._gan_nhat('lan', key, False)
        moi = self._gan_nhat('lan', key)
        loi = chu_loi(hong) if hong else ''
        nl = float(self.so.get('noi_luc') or 0)
        if key == 'cloud' and hong and hong.get('loai') == 'quyen' and nl and 6 * 86400 <= hong['ket_thuc'] - nl <= 9 * 86400:
            loi += GOI_Y_TESTING
        thu, thu_dat = self._gan_nhat('thu', key), self.thu_dat(key)
        thu_kq = ket_qua_thu(thu) if thu else ''
        return {'nhan': NHAN[key], 'ok': ok['ket_thuc'] if ok else None, 'chep': ok.get('chep', 0) if ok else 0, 'kiem': ok.get('kiem') if ok else None,
                'loi': hong['ket_thuc'] if hong else None, 'chu_loi': loi, 'hong_gan_nhat': bool(moi and not moi.get('dat')),
                'thu_dat': thu_dat, 'thu_kq': thu_kq, 'thu_chu': chu_thu_noi(thu_dat, thu_kq), 'lich': bool(self.so['tu_dong']) and thu_dat,
                'qua_han': bool(ok) and now - ok['ket_thuc'] > self.QUA_HAN, 'giu_lai': (moi or {}).get('giu_lai', 0)}

    def _chu_thu(self, t):
        """Kết quả một lần thử khôi phục bằng lời: số tệp đã so mã băm và số tệp chưa so được; không bao giờ nói đạt khi còn tệp chưa xác minh.
        Chỉ có số đếm và lý do do phòng tự viết, không có tên tệp."""
        tep = t.get('tep', [])
        khop = sum(1 for x in tep if x.get('khop'))
        chua_so = [x for x in tep if x.get('ve') and x.get('khop') is None]
        chu = KET_QUA_THU[ket_qua_thu(t)] + ' (%d/%d tệp mẫu khớp mã băm SHA-256' % (khop, len(tep))
        if chua_so:
            vi = sorted({x.get('ghi') or 'không có mã băm gốc để so' for x in chua_so})
            chu += ', %d tệp mẫu chưa so mã băm: %s' % (len(chua_so), '; '.join(vi))
        tb = t.get('toan_bo')
        kk = chua_xac_minh(t)
        if tb:
            chu += '; kiểm toàn bộ: %d tệp khớp mã băm, %d tệp chưa xác minh' % (max(int(tb.get('khop') or 0) - kk, 0), kk) + ''.join(
                ', %d %s' % (tb[k], ten) for k, ten in (('lech', 'tệp lệch'), ('thieu', 'tệp thiếu')) if tb.get(k))
        sau = t.get('sua_sau')
        if isinstance(sau, int) and sau > 0:          # ngoài phép so, không tính vào điều kiện đạt: nói ra, không giấu
            chu += ', tối đa %d tệp sửa sau lúc lượt sao lưu bắt đầu nên chưa so mã băm (đếm cả tệp bộ lọc vốn không chép)' % sau
        chu += ')'
        ly_do = list(t.get('ly_do') or [])
        if kk and ly_do_chua_xac_minh(kk) not in ly_do:      # bản ghi cũ: sổ ghi đạt mà còn tệp chỉ so được cỡ
            ly_do.append(ly_do_chua_xac_minh(kk))
        if kk:
            ly_do.append(XU_LY_CHUA_XAC_MINH)
        if ly_do:
            chu += ': ' + '; '.join(ly_do)
        return chu

    def _chu_ket_noi(self, tt, now):
        """Một câu về độ bền của kết nối Drive: nối từ bao giờ, lần gần nhất vào được Drive, đã qua mốc 7 ngày của chế độ Testing chưa."""
        nl, ok = tt.get('noi_luc'), tt.get('truy_cap_ok')
        if not nl:
            return ''
        chu = 'Nối Google Drive từ %s' % gio_ngay(nl)
        if ok:
            chu += ', vào được Drive lần gần nhất %s' % gio_ngay(ok)
            if ok - nl >= 7.25 * 86400:          # quyền của chế độ Testing hết đúng 7 ngày sau khi cấp
                chu += ' (đã qua mốc 7 ngày: ứng dụng Google không ở chế độ Testing)'
            else:
                chu += ' (chưa qua mốc 7 ngày của chế độ Testing)'
        nk = tt.get('noi_kiem') or {}
        if nk.get('luc') and not nk.get('dat'):
            chu += '; lần hỏi Drive hằng ngày lúc %s không đạt: %s' % (gio_ngay(nk['luc']), chu_loi({'dich': 'cloud', 'loai': nk.get('loai'), 'ma': '?'}))
        return chu + '.'

    def the(self, tt, now):
        if not tt.get('installed'):
            return {'st': 'off', 'off': True, 'text': 'Chưa cài rclone',
                    'detail': 'Chưa cài rclone nên kho chưa được sao lưu. Xem docs\\HUONG-DAN-SAO-LUU.md.'}
        dich = tt.get('dich') or {}
        if tt.get('ban_ro'):
            st, chu = 'wait', 'Có thư mục bản rõ (không mã hoá) trên Google Drive'
        elif tt.get('ma_tt') == 'sai-loai':
            st, chu = 'wait', 'Remote %s không phải loại mã hoá, chưa chép gì lên Drive' % self.remote_ma
        elif tt.get('ma_tt') == 'thieu' and not dich:
            st, chu = 'wait', 'Đã nối Google Drive, chưa tạo khoá mã hoá'
        elif not dich:
            st, chu = 'wait', 'Đã cài rclone, chưa có nơi nhận bản sao lưu'
        elif any(d['hong_gan_nhat'] for d in dich.values()):
            k = next(k for k, d in dich.items() if d['hong_gan_nhat'])
            st, chu = 'wait', 'Lần sao lưu gần nhất lên %s hỏng: %s' % (NHAN[k], dich[k]['chu_loi'])
        elif not tt.get('last'):
            st, chu = 'wait', 'Đã có nơi nhận, chưa có bản sao lưu nào'
        elif not any(d['thu_dat'] for d in dich.values()):
            # chưa nơi nào thử khôi phục đạt: nói trạng thái nặng nhất, cùng chữ với báo cáo sáng, không nói là đã có bản sao lưu
            kq = next((k for k in ('khong-dat', 'chua-xac-minh', 'dat') if any(d.get('thu_kq') == k for d in dich.values())), '')
            st, chu = 'wait', 'Đã chép xong, %s, chưa tính là có bản sao lưu' % chu_thu_noi(False, kq)
        elif not tt.get('tu_dong'):
            st, chu = 'wait', 'Thử khôi phục đạt, sao lưu tự động chưa bật'
        elif any(d['qua_han'] for d in dich.values() if d['lich']):
            st, chu = 'wait', 'Bản sao lưu đã cũ: ' + luc_truoc(tt['last'], now)
        else:
            st, chu = 'ready', 'Sao lưu gần nhất ' + luc_truoc(tt['last'], now)
        if tt.get('running'):
            chu = 'Đang sao lưu'
        ct = []
        for k in ('cloud', 'ngoai'):
            d = dich.get(k)
            if not d:
                if k == 'ngoai':
                    chua = 'chưa cắm ổ nhãn SAOLUU'
                elif tt.get('ma_tt') == 'thieu':
                    chua = ('đã nối nhưng chưa có khoá mã hoá (remote %s) nên chưa chép gì lên: người điều hành bấm đúp '
                            'cong-cu\\Tao-khoa-sao-luu.cmd trên máy host (hay chạy cong-cu\\khoa-sao-luu.py tao trong cửa sổ cmd thường)%s'
                            % (self.remote_ma, '; có khoá rồi thì phòng tự chép lượt đầu, thử khôi phục, và chỉ bật sao lưu tự động khi thử '
                                               'khôi phục đạt' if self.tu_chuan_bi else ''))
                elif tt.get('ma_tt') == 'sai-loai':
                    chua = 'đã nối nhưng remote %s không phải loại crypt nên không chép gì lên' % self.remote_ma
                else:
                    x = CHU_UNG_DUNG.get(tt.get('ung_dung'), CHU_UNG_DUNG['thieu'])
                    chua = 'chưa nối; ' + x[:1].lower() + x[1:-1]
                ct.append('%s: %s.' % (hoa(NHAN[k]), chua))
                continue
            ten = NHAN[k] + (' (mã hoá)' if k == 'cloud' else '') + ((' ' + tt['ext']) if k == 'ngoai' and tt.get('ext') else '')
            ct.append('%s: %s%s%s%s.' % (hoa(ten),
                                          ('đạt gần nhất %s, chép %d tệp' % (gio_ngay(d['ok']), d['chep'])) if d['ok'] else 'chưa có lượt đạt',
                                          ('; hỏng gần nhất %s: %s' % (gio_ngay(d['loi']), d['chu_loi'])) if d['loi'] else '',
                                          ('; ' + chu_thu_noi(d['thu_dat'], d.get('thu_kq'))) if not d['thu_dat'] else '',
                                          ('; %d tệp hay thư mục tên giống bí mật không được chép' % d['giu_lai']) if d.get('giu_lai') else ''))
        if tt.get('cloud') or tt.get('goc'):
            kn = self._chu_ket_noi(tt, now)
            if kn:
                ct.append(kn)
        if tt.get('ban_ro'):
            ct.append('Gốc Google Drive có thư mục %s chép không mã hoá (không phải do bản này của máy chủ): xem docs\\SO-TAY-SU-CO.md.'
                      % ', '.join(tt['ban_ro']))
        thu = tt.get('thu')
        if thu:
            ct.append('Thử khôi phục gần nhất %s từ %s: %s.' % (gio_ngay(thu['luc']), NHAN.get(thu['dich'], ''), thu['chu']))
        if tt.get('tiep'):
            ct.append('Lần tự động kế tiếp: %s.' % gio_ngay(tt['tiep']))
        elif tt.get('tu_dong'):
            ct.append('Sao lưu tự động đang bật, nhưng chưa nơi nhận nào đang nối đã thử khôi phục đạt.')
        else:
            ct.append('Sao lưu tự động lúc %s đang tắt: %s.' % (gio_chu(self.gio), self._chu_chuan_bi(tt) or (
                'bấm Bật sao lưu tự động' if any(d['thu_dat'] for d in dich.values()) else 'bật được sau khi thử khôi phục đạt')))
        if tt.get('goc') and tt.get('noi_voi') == 'chung':
            ct.append('Google Drive đang nối qua ứng dụng chung của rclone, sắp bị ngừng: nên nối lại bằng ứng dụng Google riêng của công ty.')
        for x in tt.get('lac') or []:
            ct.append('Để ý: %s (%s).' % (CHU_LAC.get(x.get('loai'), 'cấu hình rclone lạc chỗ'), x.get('duong', '')))
        ct.append('Bản cũ của file bị sửa nằm trong Kho-cu. Không bao giờ xoá gì. Nhật ký: C:\\rclone\\backup.log.')
        return {'st': st, 'off': False, 'text': chu, 'detail': ' '.join(ct)}

    def _chu_chuan_bi(self, tt):
        """Một câu về việc tự chuẩn bị Google Drive cho thẻ, khi sao lưu tự động còn tắt. '' khi không có gì để nói."""
        if self.so.get('tat_tay') and any(d.get('thu_dat') for d in (tt.get('dich') or {}).values()):
            return 'người điều hành đã tắt, phòng không tự bật lại; bấm Bật sao lưu tự động khi muốn'
        b = self.buoc_chuan_bi(tt)
        if b not in ('sao-luu', 'thu-khoi-phuc'):
            return ''
        viec = 'chép lượt đầu lên Google Drive' if b == 'sao-luu' else 'thử khôi phục từ Google Drive'
        cb = self.so.get('chuan_bi') or {}
        if cb.get('buoc') == b and cb.get('lan', 0) >= self.CHUAN_BI_LAN:
            return 'phòng đã tự %s %d lần không đạt nên dừng, chờ người điều hành xem lỗi rồi bấm %s' % (
                viec, cb['lan'], 'Sao lưu ngay' if b == 'sao-luu' else 'Thử khôi phục')
        return 'phòng đang tự chuẩn bị (%s), chỉ bật sao lưu tự động khi thử khôi phục từ Google Drive đạt' % viec

    def buoc_chuan_bi(self, tt):
        """Bước tự chuẩn bị kế tiếp cho Google Drive: 'sao-luu' (lượt đầu), 'thu-khoi-phuc', 'bat-tu-dong', hay '' khi không còn gì để tự làm.
        Chỉ khi nơi nhận đã được người điều hành chọn và khoá đã tạo: Drive đã nối (tài khoản do người điều hành đăng nhập) và có remote mã hoá.
        Sao lưu tự động chỉ bật sau lần thử khôi phục từ Drive đạt; người điều hành đã tự tắt thì không tự bật lại. Không tự làm gì với ổ ngoài
        (bản trên ổ ngoài không mã hoá: người điều hành tự quyết). Sao lưu tự động đang bật mà Drive chưa thử khôi phục đạt (vừa nối lại Drive)
        thì lịch đêm chưa chép lên Drive: phòng cũng tự thử khôi phục cho Drive vào lại lịch."""
        d = (tt.get('dich') or {}).get('cloud')
        if not self.tu_chuan_bi or not tt.get('cloud') or not d or tt.get('running') or tt.get('ban_ro') or self.so.get('tat_tay'):
            return ''
        if d.get('thu_dat'):
            return '' if self.so['tu_dong'] else 'bat-tu-dong'
        return 'thu-khoi-phuc' if d.get('ok') else 'sao-luu'

    def _chuan_bi(self, tt, now):
        """Lệnh tự chuẩn bị đến lượt. Mỗi bước thử tối đa CHUAN_BI_LAN lần, cách nhau CHUAN_BI_CACH giây; quá số lần thì dừng chờ người điều hành.
        Drive thử khôi phục đạt thì đếm lại từ đầu cho lần chuẩn bị sau (nối lại Drive)."""
        if ((tt.get('dich') or {}).get('cloud') or {}).get('thu_dat') and self.so.get('chuan_bi'):
            with self._so_khoa:
                self.so['chuan_bi'] = {}
                self._ghi_so()
        b = self.buoc_chuan_bi(tt)
        if b == 'bat-tu-dong':
            return ['chuan-bi-bat-tu-dong']
        if not b:
            return []
        cb = dict(self.so.get('chuan_bi') or {})
        if cb.get('buoc') != b:
            cb = {'buoc': b, 'lan': 0, 'luc': 0}
        if cb.get('lan', 0) >= self.CHUAN_BI_LAN or now - float(cb.get('luc') or 0) < self.CHUAN_BI_CACH:
            return []
        with self._so_khoa:
            self.so['chuan_bi'] = {'buoc': b, 'lan': cb.get('lan', 0) + 1, 'luc': now}
            self._ghi_so()
        return ['chuan-bi-' + b]

    def hen(self, tt, now):
        """Tự chuẩn bị Google Drive (buoc_chuan_bi), và sao lưu tự động: một lần mỗi ngày, trong năm phút đầu của giờ đã đặt, khi sao lưu tự
        động đang bật và có nơi nhận đã thử khôi phục đạt."""
        ds = self._chuan_bi(tt, now)
        d = datetime.datetime.fromtimestamp(now)
        den_gio = self.gio <= (d.hour, d.minute) < (self.gio[0], self.gio[1] + 5) and d.date() not in (self._tu_dong, self._no)
        # _no: lượt đêm gặp khoá bận (_ban). Món nợ đó chờ lượt kia xong rồi mới gọi lại, qua nửa đêm cũng chờ; đang chạy thì không gọi,
        # vì mỗi lần gọi sao_luu là hai lần hỏi rclone.
        if not den_gio and (self._no is None or tt.get('running')):
            return ds + self._thu_lai(tt, now)
        self._tu_dong, self._no = (d.date() if den_gio else self._no), None
        return ds + (['sao-luu-tu-dong'] if any(x.get('lich') for x in (tt.get('dich') or {}).values()) else [])

    def _thu_lai(self, tt, now):
        """Lượt đêm hỏng: cứ hai giờ sau lượt hỏng gần nhất thì chạy lại lượt tự động, tới 06:00 (mien.sao_luu_dem). Đi đúng đường của lượt đêm
        (sao_luu(auto=True), giữ khoá một lượt), nên không bao giờ có hai lượt chồng nhau; đang chạy thì không gọi."""
        if tt.get('running') or not any(x.get('lich') for x in (tt.get('dich') or {}).values()):
            return []
        d = mien.sao_luu_dem(self.so['lan'], self.gio, now)
        if not d.get('thu_lai') or now - self._thu_lai_luc < mien.SAO_LUU_THU_LAI_CACH:
            return []
        self._thu_lai_luc = now
        self.bao('backup', 'Phòng Sao Lưu thử lại lượt đêm vì lượt trước hỏng (đã chạy %d lần)' % d['lan'])
        return ['sao-luu-tu-dong']

    def lenh(self, tt):
        ds = [('sao-luu', 'Sao lưu ngay')]
        if any(d.get('ok') for d in (tt.get('dich') or {}).values()):
            ds.append(('thu-khoi-phuc', 'Thử khôi phục'))
        if tt.get('tu_dong'):
            ds.append(('tat-tu-dong', 'Tắt sao lưu tự động'))
        elif any(d.get('thu_dat') for d in (tt.get('dich') or {}).values()):
            ds.append(('bat-tu-dong', 'Bật sao lưu tự động'))
        if tt.get('goc') or tt.get('cloud'):
            return ds + [('ngat-drive', 'Ngắt Google Drive')]
        return ds + ([('noi-drive', 'Đăng nhập Google Drive')] if tt.get('ung_dung') == 'dung' else [])

    def lam(self, lenh, tt, gia_tri=''):
        lam = {'sao-luu': self.sao_luu, 'noi-drive': self.noi_drive, 'ngat-drive': self.ngat_drive, 'sao-luu-tu-dong': lambda: self.sao_luu(True),
               'thu-khoi-phuc': self.thu_khoi_phuc, 'bat-tu-dong': lambda: self.dat_tu_dong(True), 'tat-tu-dong': lambda: self.dat_tu_dong(False),
               'chuan-bi-sao-luu': lambda: self._tu_lam('chép lượt đầu', self.sao_luu(chi='cloud')),
               'chuan-bi-thu-khoi-phuc': lambda: self._tu_lam('thử khôi phục', self.thu_khoi_phuc('cloud')),
               'chuan-bi-bat-tu-dong': lambda: self.dat_tu_dong(True, may=True)}.get(lenh)
        return lam() if lam else Phong.lam(self, lenh, tt)

    def _tu_lam(self, viec, kq):
        self.bao('backup', 'Phòng Sao Lưu tự chuẩn bị Google Drive, %s (lần %d/%d): %s' % (
            viec, (self.so.get('chuan_bi') or {}).get('lan', 0), self.CHUAN_BI_LAN, kq.get('msg') or kq.get('error') or ''))
        return kq

    # ---------- nối, ngắt và hỏi thăm Google Drive ----------
    def noi_drive(self):
        """Nối Google Drive làm nơi nhận bản sao lưu, chỉ bằng ứng dụng Google riêng của công ty. rclone mở trang đăng nhập của Google
        trong trình duyệt trên máy chủ.

        Phạm vi xin là drive.file: rclone thấy và sửa được mọi file do chính ứng dụng (client OAuth) đó tạo trong tài khoản, không thấy
        phần còn lại của Drive. Quyền không gói trong một thư mục; vì vậy sao lưu dùng một tài khoản Google riêng chỉ để sao lưu.
        Không nối bằng ứng dụng chung của rclone: Google đang ngừng nó, và các bản đã chép gắn với ứng dụng đã chép chúng."""
        rc, goc, _ext = self.dich()
        if not rc:
            return {'error': 'Chưa cài rclone trên máy host.'}
        if goc:
            return {'msg': 'Google Drive đã nối rồi. Muốn đổi tài khoản thì ngắt trước rồi đăng nhập lại.'}
        tt, ung_dung = self._oauth_tt()
        if tt != 'dung':
            return {'error': CHU_UNG_DUNG[tt] + ' Cách làm: docs\\HUONG-DAN-SAO-LUU.md, mục Chuẩn bị.'}
        if any(x.get('loai') == 'ao-hoa' for x in self._tim_lac()):
            return {'error': 'Máy chủ đang chạy trong vùng ảo hoá của một ứng dụng đóng gói, nên lần đăng nhập sẽ bị cất lạc chỗ. '
                             'Tắt máy chủ rồi mở lại bằng lính canh từ Explorer (hoặc khởi động lại máy host), rồi đăng nhập.'}
        if not self.chay_noi or not self.khoa_noi.acquire(blocking=False):
            return {'error': 'Đang chờ đăng nhập Google trong trình duyệt trên máy host. Đăng nhập cho xong, hoặc chờ %d phút rồi bấm lại.' % (self.HAN_DANG_NHAP // 60)}
        self._noi = {'tt': 'dang-cho', 'loi': '', 'link': ''}
        lenh = [rc, 'config', 'create', self.remote, 'drive', 'scope=drive.file', 'client_id=' + ung_dung[0], 'client_secret=' + ung_dung[1]]

        def thay_link(u):
            self._noi = dict(self._noi, link=str(u)[:200])

        def work():
            loi = ''
            try:
                ma = self.chay_noi(lenh, self.HAN_DANG_NHAP, thay_link)
                if ma != 0:
                    loi = 'rclone không nối được Google Drive (mã %d).' % ma
                elif self.chay([rc, 'lsd', self.remote + ':'], 60) != 0:      # hỏi Drive một lần: mã truy cập dùng được thật
                    loi = 'Đăng nhập xong nhưng chưa đọc được Google Drive. Thử đăng nhập lại.'
            except Exception as e:
                if type(e).__name__ == 'TimeoutExpired':
                    loi = 'Quá %d phút chưa đăng nhập xong nên máy chủ dừng chờ. Bấm đăng nhập lại khi sẵn sàng.' % (self.HAN_DANG_NHAP // 60)
                else:
                    self.bao_loi()
                    loi = 'Gặp lỗi khi nối Google Drive, xem server.log.'
            if loi:
                try:
                    self.chay([rc, 'config', 'delete', self.remote], 30)      # dọn mục cấu hình dở dang, để lần sau bắt đầu sạch
                except Exception:
                    pass
            else:
                with self._so_khoa:
                    self.so.update(noi_voi='rieng', noi_luc=time.time(), truy_cap_ok=time.time(), noi_kiem={})
                    self._ghi_so()
            self._dich_luc = 0
            self._noi = {'tt': 'loi' if loi else 'xong', 'loi': loi, 'link': ''}
            self.khoa_noi.release()
            self.bao('backup', ('Nối Google Drive chưa xong: ' + loi) if loi else
                     'Phòng Sao Lưu đã nối Google Drive bằng ứng dụng Google riêng của công ty. Chưa chép gì: tạo khoá mã hoá bằng '
                     'cong-cu\\khoa-sao-luu.py tao, rồi bấm Sao lưu ngay và Thử khôi phục')

        threading.Thread(target=work, daemon=True).start()
        return {'msg': 'Trình duyệt trên máy host đang mở trang đăng nhập của Google. Chọn đúng tài khoản Google dành riêng cho sao lưu, '
                       'rồi bấm cho phép; xong thì trang này tự báo.'}

    def ngat_drive(self):
        """Gỡ lần đăng nhập Google Drive khỏi rclone trên máy chủ. Không xoá gì trên Drive; remote mã hoá (khoá) vẫn giữ để nối lại là dùng tiếp."""
        rc, goc, _ext = self.dich()
        if not rc or not goc:
            return {'error': 'Chưa nối Google Drive nào.'}
        if self.ban():
            return {'error': 'Phòng Sao Lưu đang chép hay đang thử khôi phục, chờ xong lượt này rồi ngắt.'}
        try:
            ma = self.chay([rc, 'config', 'delete', self.remote], 30)
        except Exception:
            self.bao_loi()
            ma = 1
        self._dich_luc, self._noi = 0, {'tt': '', 'loi': '', 'link': ''}
        if ma != 0:
            return {'error': 'Không ngắt được Google Drive, xem server.log.'}
        with self._so_khoa:
            self.so.update(noi_luc=0.0, noi_kiem={})
            self._ghi_so()
        self.bao('backup', 'Người điều hành ngắt Google Drive khỏi máy chủ. Các bản sao lưu đã có trên Drive vẫn nằm đó')
        return {'msg': 'Đã ngắt Google Drive. Các bản sao lưu đã có trên Drive vẫn nằm đó; máy chủ không còn vào được. '
                       'Muốn thu hồi hẳn quyền thì gỡ ứng dụng trong phần bảo mật của tài khoản Google.'}

    def _kiem_noi(self, rc):
        """Hỏi Drive một lần (liệt kê gốc, chỉ thư mục do máy chủ tạo): kết nối còn sống không, và gốc Drive có thư mục bản rõ không."""
        try:
            tu = self._co_nhat_ky()
            ma, ra = self._ra([rc, 'lsf', self.remote + ':', '--max-depth', '1', '--dirs-only', '--log-file', self.nhat_ky, '--log-level', 'NOTICE'], 300)
            ten = [x.strip().rstrip('/') for x in (ra or b'').decode('utf-8', 'replace').splitlines() if x.strip()]
            ban_ro = [x for x in ten if x.lower() in ('kho', 'kho-cu')] if ma == 0 else []
            ghi = {'luc': time.time(), 'dat': ma == 0, 'loai': '' if ma == 0 else doc_nhat_ky(self._doc_nhat_ky(tu))['loai'], 'ban_ro': ban_ro}
            with self._so_khoa:
                self.so['noi_kiem'] = ghi
                if ma == 0:
                    self.so['truy_cap_ok'] = ghi['luc']
                self._ghi_so()
            if ma != 0:
                chu = 'Hỏi Google Drive hằng ngày không đạt: ' + chu_loi({'dich': 'cloud', 'loai': ghi['loai'], 'ma': ma})
                nl = float(self.so.get('noi_luc') or 0)
                if ghi['loai'] == 'quyen' and nl and 6 * 86400 <= ghi['luc'] - nl <= 9 * 86400:
                    chu += GOI_Y_TESTING
                self.bao('backup', chu)
                self.nhan(chu)
            if ban_ro:
                chu = 'Gốc Google Drive sao lưu có thư mục chép không mã hoá: %s. Xem docs\\SO-TAY-SU-CO.md' % ', '.join(ban_ro)
                self.bao('backup', chu)
                self.nhan(chu)
        except Exception:
            self.bao_loi()
        finally:
            self._khoa_kiem_noi.release()

    # ---------- sao lưu ----------
    def _goc(self, key, ext):
        """Gốc bản sao lưu ở một nơi nhận, dạng rclone hiểu. Cloud luôn là remote mã hoá."""
        if key == 'cloud':
            return self.remote_ma + ':'
        return ext[0] + 'SaoLuu\\'

    def _viec(self, cloud, ext):
        ra = []
        if cloud and self.remote_ma:
            g = self._goc('cloud', ext)
            ra.append(('cloud', g + 'Kho', g + 'Kho-cu/', self.loc_cloud))
        if ext:
            g = self._goc('ngoai', ext)
            ra.append(('ngoai', g + 'Kho', g + 'Kho-cu\\', self.loc))
        return ra

    def _luat_bi_mat(self):
        """Luật bỏ theo đúng đường dẫn cho những gì trong kho tên giống bí mật, quét ngay lúc này."""
        if not self.nhay_cam:
            return []
        return ['- /' + thoat(p) + ('/**' if la_tm else '') for p, la_tm in quet_bi_mat(self.kho, self.nhay_cam, self.he_thong)]

    def _luat_rao(self):
        """Hàng rào quyền không sạch, quét ngay lúc này: ([(đường dẫn, lý do)], luật bỏ chúng khỏi Google Drive)."""
        ds = quet_rao(self.kho)
        return ds, ['- /' + thoat(p) for p, _ in ds]

    def _viet_loc(self, key, ds):
        """Ghi luật lọc của một nơi nhận ra tệp cạnh nhật ký rclone (chỉ có đường dẫn và mẫu, không có bí mật). Trả về đường dẫn tệp."""
        p = os.path.join(os.path.dirname(self.nhat_ky), 'sao-luu-%s.loc' % key)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        gat.ghi_de(p, '\n'.join(ds) + '\n', ma_hoa='utf-8', xuong_dong='\n')
        return p

    def _ghi_mau(self):
        """Ghi tệp kiểm tra trước mỗi lượt (không có gì riêng tư) và mã băm của nó: thử khôi phục so tệp này với mã băm lúc sao lưu."""
        p = os.path.join(self.kho, *self.MAU[0].split('/'))
        if not os.path.isdir(self.kho):
            return None
        try:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            gat.ghi_de(p, 'Tệp kiểm tra sao lưu%s. Ghi lúc %s. Mã kiểm tra: %s.\n'
                       % ((' của ' + self.ten_cong_ty) if self.ten_cong_ty else '', datetime.datetime.now().strftime('%H:%M:%S %d/%m/%Y'), os.urandom(8).hex()),
                       ma_hoa='utf-8')
            h = bam(p)
            gat.ghi_de(os.path.join(self.kho, *self.MAU_BAM.split('/')), '%s  %s\n' % (h, self.MAU[0].rsplit('/', 1)[-1]), ma_hoa='utf-8', xuong_dong='\n')
            return h
        except OSError:
            self.bao_loi()
            return None

    def _co_nhat_ky(self):
        try:
            return os.path.getsize(self.nhat_ky)
        except OSError:
            return 0

    def _doc_nhat_ky(self, tu):
        try:
            with open(self.nhat_ky, 'rb') as f:
                f.seek(max(tu, os.path.getsize(self.nhat_ky) - (8 << 20)))
                return f.read().decode('utf-8', 'replace')
        except OSError:
            return ''

    def sao_luu(self, auto=False, chi=None):
        """chi: chỉ chép ra một nơi nhận (tự chuẩn bị chỉ chép lên Google Drive, không ra ổ ngoài)."""
        rc, goc, ext = self.dich()
        self._remotes = self._doc_remote() if rc else {}
        cloud = self._cloud_dung(goc)
        if not rc:
            return {'error': 'Chưa cài rclone trên máy host.'}
        if not cloud and not ext:
            if goc:
                return {'error': 'Đã nối Google Drive nhưng chưa có khoá mã hoá (remote %s loại crypt), nên không chép gì lên Drive. '
                                 'Tạo khoá: cong-cu\\khoa-sao-luu.py tao (docs\\HUONG-DAN-SAO-LUU.md, mục Mã hoá).' % self.remote_ma}
            return {'error': 'Chưa có nơi nhận bản sao lưu: chưa nối Google Drive và chưa cắm ổ ngoài có nhãn SAOLUU. Xem docs\\HUONG-DAN-SAO-LUU.md.'}
        viec = [v for v in self._viec(cloud, ext) if not chi or v[0] == chi]
        if not viec:
            return {'error': 'Chưa dùng được %s để chép.' % NHAN.get(chi, chi)}
        if auto:        # lịch hằng đêm chỉ chép ra nơi nhận đã thử khôi phục đạt, và chỉ khi người điều hành đã bật
            viec = [v for v in viec if self.so['tu_dong'] and self.thu_dat(v[0])]
            if not viec:
                return {'error': 'Sao lưu tự động chưa bật cho nơi nhận nào.'}
        if self.ngoai_dang_chay():
            return self._ban(auto, 'Lượt sao lưu bắt đầu trước khi máy chủ khởi động lại vẫn đang chạy; chờ nó xong.')
        if not self.khoa.acquire(blocking=False):
            return self._ban(auto, 'Phòng Sao Lưu đang chép dở hay đang thử khôi phục, chờ xong lượt này đã.')
        threading.Thread(target=self._chay_luot, args=(rc, viec, auto), daemon=True).start()
        return {'msg': 'Phòng Sao Lưu bắt đầu chép kho ra ' + ' và '.join(NHAN[v[0]] + ((' ' + ext[1]) if v[0] == 'ngoai' else '') for v in viec) + '.'}

    def _ban(self, auto, loi):
        """Một lượt khác đang giữ chỗ. Lượt đêm thì ghi nợ (_no) để hen gọi lại khi lượt kia xong, kể cả sau năm phút đầu, và báo một
        lần: trước B160 đêm đó không có bản sao lưu mà không ai hay."""
        if auto and self._tu_dong:
            self._no, self._tu_dong = self._tu_dong, None
            if self._no_bao != self._no:
                self._no_bao = self._no
                self.bao('backup', 'Phòng Sao Lưu chưa chép được lượt đêm nay vì một lượt khác đang chạy. Lượt đó xong thì phòng tự chép')
        return {'error': loi}

    def _chay_luot(self, rc, viec, auto):
        res, hong, canh = [], [], []
        try:
            os.makedirs(os.path.dirname(self.nhat_ky), exist_ok=True)       # rclone không tự tạo thư mục nhật ký
            truoc, bo = '', []
            if self.truoc:
                try:
                    kq = self.truoc()
                    if isinstance(kq, tuple):       # (chữ, [đường dẫn tính từ gốc kho, viết bằng /]): lượt này không chép những gì đó
                        kq, ds = kq
                        for p in ds or ():
                            try:
                                if isinstance(p, str):
                                    p = p.replace('\\', '/')        # đường dẫn Windows: rclone chỉ so đường dẫn viết bằng /
                                # ký tự xuống dòng sẽ thành một luật lọc mới; rclone cắt khoảng trắng hai đầu dòng nên luật sẽ khác thứ được nêu;
                                # rclone không chuẩn hoá mẫu nên đoạn rỗng (a//b, / cuối) hay đoạn '.' làm luật không khớp gì
                                if (not isinstance(p, str) or not p or p != p.strip() or ':' in p or p[0] == '/'
                                        or any(d in ('', '.', '..') for d in p.split('/')) or any(c < ' ' for c in p)):
                                    raise ValueError('bước trước lượt chép đưa ra một đường dẫn không hợp lệ; bỏ qua đường dẫn đó')
                                bo.append(p)
                            except ValueError:
                                self.bao_loi()
                    truoc = str(kq or '')
                except Exception:
                    self.bao_loi()
                    truoc = 'chưa chụp được sổ mục lục, xem server.log'
            if bo:      # báo ngay, để lỗi về sau trong lượt không làm mất lời này; lời chỉ có số mục và chữ của bước trước lượt chép
                canh.append('Lượt này không chép %d mục theo bước trước lượt chép: %s' % (len(bo), truoc))
                res.append(canh[-1])
            truoc = truoc[:200]
            luat_bo = [x for p in bo for x in ('- /' + thoat(p), '- /' + thoat(p) + '/**')]   # tệp hay thư mục đều khớp
            mau = self._ghi_mau()
            giu = self._luat_bi_mat()
            rao, luat_rao = self._luat_rao()
            ngay = datetime.datetime.now().strftime('%Y-%m-%d-%H%M%S')   # tới giây: hai lượt cùng phút không ghi đè bản cũ của nhau trong Kho-cu
            for key, dst, cu, loc in viec:
                bat_dau, tu = time.time(), self._co_nhat_ky()
                ma, loai = None, ''
                try:
                    tep_loc = self._viet_loc(key, giu + luat_bo + (luat_rao if key == 'cloud' else []) + loc)
                    lenh = [rc, 'copy', self.kho, dst, '--backup-dir', cu + ngay, '--log-file', self.nhat_ky, '--log-level', 'INFO', '--transfers', '4',
                            '--ignore-case', '--filter-from', tep_loc]
                    ma = self.chay_chep(lenh, self.HAN_CHEP, self._ghi_dau(key, bat_dau, auto))   # chỉ chép một chiều; bản cũ của file bị ghi đè vào Kho-cu
                except Exception as e:
                    if type(e).__name__ == 'TimeoutExpired':
                        loai = 'het-gio'
                    else:
                        self.bao_loi()
                finally:
                    self._xoa_dau()
                so = doc_nhat_ky(self._doc_nhat_ky(tu))
                lan = {'dich': key, 'bat_dau': bat_dau, 'ket_thuc': time.time(), 'ma': ma, 'dat': ma == 0, 'loai': '' if ma == 0 else (loai or so['loai']),
                       'chep': so['chep'], 'kiem': so['kiem'], 'loi': so['loi'], 'tu_dong': bool(auto), 'mau_sha': mau, 'cu': cu + ngay,
                       'giu_lai': len(giu), 'truoc': truoc, 'rao_giu': [p for p, _ in rao] if key == 'cloud' else []}
                self._them('lan', lan, self.GIU_LAN)
                ten = NHAN[key]
                if lan['dat']:
                    res.append('%s xong (%s đến %s, chép %d tệp%s)' % (ten, gio_ngay(bat_dau)[:5], gio_ngay(lan['ket_thuc'])[:5], lan['chep'],
                                                                      (', %d tệp đã có' % lan['kiem']) if lan['kiem'] is not None else ''))
                else:
                    hong.append('%s LỖI: %s' % (ten, chu_loi(lan)))
                    res.append(hong[-1])
            if giu:
                res.append('%d tệp hay thư mục tên giống bí mật không được chép' % len(giu))
            if rao and any(v[0] == 'cloud' for v in viec):
                canh.append('%d tệp .claude\\settings.json không lên Google Drive vì có gì ngoài luật quyền (%s); xem và gỡ phần đó khỏi tệp'
                            % (len(rao), '; '.join('%s: %s' % x for x in rao)))
                res.append(canh[-1])
        except Exception:
            self.bao_loi()
            hong.append('gặp lỗi, xem server.log')
            res.append(hong[-1])
        finally:
            self.khoa.release()
        self.bao('backup', 'Phòng Sao Lưu chép kho' + (' tự động %s' % gio_chu(self.gio) if auto else '') + ': ' + '; '.join(res))
        if hong:
            self.nhan('Sao lưu có lỗi: ' + '; '.join(hong))
        if canh:
            self.nhan('Sao lưu: ' + '; '.join(canh))

    # ---------- thử khôi phục ----------
    def thu_khoi_phuc(self, key=None):
        """Chép tệp kiểm tra và điều lệ từ bản sao lưu về một thư mục mới trong Cho-xoa, so mã băm SHA-256 và đọc thử; rồi kiểm toàn bộ
        phạm vi đã chép. Không ghi đè gì, không chép gì lên đích."""
        rc, goc, ext = self.dich()
        self._remotes = self._doc_remote() if rc else {}
        cloud = self._cloud_dung(goc)
        if not rc:
            return {'error': 'Chưa cài rclone trên máy host.'}
        co = {'cloud': cloud, 'ngoai': bool(ext)}
        if key not in co:       # không nói nơi nào: thử nơi đã có bản sao lưu mà chưa thử đạt trước (Google Drive trước ổ ngoài)
            cho = [k for k in ('cloud', 'ngoai') if co[k] and self._gan_nhat('lan', k, True)]
            key = next((k for k in cho if not self.thu_dat(k)), cho[0] if cho else ('cloud' if cloud else 'ngoai' if ext else ''))
        if not key or not co[key]:
            return {'error': 'Chưa có nơi nhận nào để thử khôi phục.'}
        lan = self._gan_nhat('lan', key, True)
        if not lan:
            return {'error': 'Chưa có lượt sao lưu đạt nào lên %s để thử khôi phục. Bấm Sao lưu ngay trước.' % NHAN[key]}
        if self.ngoai_dang_chay():
            return {'error': 'Lượt sao lưu bắt đầu trước khi máy chủ khởi động lại vẫn đang chạy; chờ nó xong.'}
        if not self.khoa.acquire(blocking=False):
            return {'error': 'Phòng Sao Lưu đang chép dở hay đang thử khôi phục, chờ xong lượt này đã.'}
        threading.Thread(target=self._thu, args=(rc, key, ext, lan), daemon=True).start()
        return {'msg': 'Đang thử khôi phục %d tệp từ %s về %s, rồi kiểm toàn bộ bản sao lưu.' % (len(self.MAU), NHAN[key], self.noi_thu)}

    def _thu(self, rc, key, ext, lan):
        try:
            self._thu_lam(rc, key, ext, lan)
        finally:
            self.khoa.release()

    def _thu_tep(self, rc, key, ext, lan, noi):
        tep = []
        goc = self._goc(key, ext) + 'Kho'
        for i, rel in enumerate(self.MAU):
            ve = os.path.join(noi, rel.rsplit('/', 1)[-1])
            nguon = goc + ('/' + rel if key == 'cloud' else '\\' + rel.replace('/', '\\'))
            t = {'ten': rel, 've': False, 'sha_ve': '', 'sha_goc': '', 'khop': None, 'doc_duoc': False, 'ghi': ''}
            try:
                ma = self.chay_chep([rc, 'copyto', nguon, ve, '--log-file', self.nhat_ky, '--log-level', 'INFO'], 600, None)
            except Exception as e:
                ma = None
                if type(e).__name__ != 'TimeoutExpired':
                    self.bao_loi()
            t['ve'] = ma == 0 and os.path.isfile(ve)
            if t['ve']:
                t['sha_ve'], t['doc_duoc'] = bam(ve), doc_duoc(ve)
                goc_tep = os.path.join(self.kho, *rel.split('/'))
                if i == 0:
                    t['sha_goc'] = lan.get('mau_sha') or ''      # mã băm của tệp kiểm tra lúc sao lưu
                    moi = self._mau_lan_sau(rc, goc, key, noi, ve, lan) if t['sha_goc'] and t['sha_goc'] != t['sha_ve'] else None
                    if moi:
                        t['sha_goc'], t['ghi'] = moi, 'tệp kiểm tra của một lượt sau lượt sổ ghi (sổ vừa khôi phục từ bản sao lưu): so với mã băm đi cùng nó'
                elif os.path.isfile(goc_tep) and os.path.getmtime(goc_tep) <= lan['bat_dau']:
                    t['sha_goc'] = bam(goc_tep)                  # tệp gốc chưa sửa từ lúc sao lưu
                else:
                    t['ghi'] = 'tệp gốc đã sửa sau lượt sao lưu, không so được'
                if i == 0 and not t['sha_goc']:
                    t['ghi'] = 'sổ không có mã băm của tệp kiểm tra lúc sao lưu, không so được'
                t['khop'] = (t['sha_goc'] == t['sha_ve']) if t['sha_goc'] else None
            else:
                t['ghi'] = 'không chép về được'
            tep.append(t)
        return tep

    def _mau_lan_sau(self, rc, goc, key, noi, ve, lan):
        """Tệp kiểm tra ở đích khác mã băm sổ ghi cho lượt gần nhất. Sổ nằm trong chính bản sao lưu nên luôn chậm một lượt: máy host dựng lại
        từ bản sao lưu có sổ không biết lượt cuối. Nhận là đạt khi tệp ở đích ghi SAU lúc lượt đó bắt đầu và khớp mã băm đi cùng nó (tải về
        cùng đích). Trả về mã băm đó, hay None (tệp cũ hơn, hỏng, hay không tải được mã băm)."""
        m = re.search(r'Ghi lúc (\d\d:\d\d:\d\d \d\d/\d\d/\d{4})', open(ve, encoding='utf-8', errors='replace').read())
        try:
            luc = datetime.datetime.strptime(m.group(1), '%H:%M:%S %d/%m/%Y').timestamp() if m else 0
        except ValueError:
            luc = 0
        if luc <= (lan.get('bat_dau') or 0) + 1:
            return None
        p = os.path.join(noi, self.MAU_BAM.rsplit('/', 1)[-1])
        try:
            ma = self.chay_chep([rc, 'copyto', goc + ('/' + self.MAU_BAM if key == 'cloud' else '\\' + self.MAU_BAM.replace('/', '\\')), p,
                                 '--log-file', self.nhat_ky, '--log-level', 'INFO'], 600, None)
            h = open(p, encoding='utf-8').read().split()[0].lower() if ma == 0 and os.path.isfile(p) else ''
        except Exception:
            return None
        return h if h and h == bam(ve) else None

    def _kiem_toan_bo(self, rc, key, ext, lan):
        """Kiểm mọi tệp trong phạm vi đã chép, chưa sửa từ lúc lượt đó bắt đầu: phải có ở đích và khớp nội dung (kể cả tệp kiểm tra và bản chụp
        sổ mục lục ghi ngay trước lượt).
        Drive (mã hoá): cryptcheck, so mã băm của bản mã hoá mà không cần tải về. Ổ ngoài: check, so mã băm hai bên."""
        sau = ['- /' + thoat(p) for p in tep_sua_tu(self.kho, lan['bat_dau'])]       # tệp sửa từ lúc lượt đó bắt đầu: bản trên đích có thể là bản trước
        tep_loc = self._viet_loc(key + '-kiem', sau + self._luat_bi_mat() + (self._luat_rao()[1] + self.loc_cloud if key == 'cloud' else self.loc))
        lenh = [rc, 'cryptcheck' if key == 'cloud' else 'check', self.kho, self._goc(key, ext) + 'Kho', '--one-way',
                '--ignore-case', '--filter-from', tep_loc, '--log-file', self.nhat_ky, '--log-level', 'INFO']
        tu = self._co_nhat_ky()
        try:
            ma = self.chay_chep(lenh, self.HAN_KIEM, None)
        except Exception as e:
            ma = None
            if type(e).__name__ != 'TimeoutExpired':
                self.bao_loi()
        return dict(doc_kiem(self._doc_nhat_ky(tu)), ma=ma, sua_sau=len(sau))

    def _ra(self, lenh, het_gio):
        return self.chay_ra(lenh, het_gio) if self.chay_ra else (self.chay(lenh, het_gio), b'')

    def _dem(self, rc, duong):
        ma, ra = self._ra([rc, 'lsf', '-R', '--files-only', '--fast-list', duong], self.HAN_KIEM)
        return len([x for x in (ra or b'').decode('utf-8', 'replace').splitlines() if x.strip()]) if ma == 0 else None

    def _thu_lam(self, rc, key, ext, lan):
        luc, tep, noi, ly_do, tb, ban_ro, dem, sua_sau = time.time(), [], '', [], None, [], None, None
        try:
            os.makedirs(os.path.dirname(self.nhat_ky), exist_ok=True)
            ten = os.path.join(self.noi_thu, datetime.datetime.fromtimestamp(luc).strftime('%Y-%m-%d-%H%M%S') + '-' + key)
            for i in range(1, 100):               # thư mục mới mỗi lần: không bao giờ ghi đè, không đụng file gốc
                noi = ten if i == 1 else '%s-%d' % (ten, i)
                try:
                    os.makedirs(noi)
                    break
                except FileExistsError:
                    continue
            tep = self._thu_tep(rc, key, ext, lan, noi)
            tb = self._kiem_toan_bo(rc, key, ext, lan)
            sua_sau = tb.pop('sua_sau', None)      # số tệp trong kho sửa sau lúc lượt đó bắt đầu, bị bỏ khỏi phép so (tối đa: có thể gồm tệp bộ lọc vốn bỏ)
            if tb['ma'] != 0 or tb['lech'] or tb['thieu']:
                ly_do.append('kiểm toàn bộ không đạt (%d lệch, %d thiếu%s)' % (tb['lech'], tb['thieu'], (', ' + chu_loi({'dich': key, 'loai': tb['loai'], 'ma': tb['ma']}))
                                                                            if tb['loai'] or tb['ma'] not in (0, 1) else ''))
            elif not tb['khop']:
                ly_do.append('kiểm toàn bộ không thấy tệp nào để so')
            if tb.get('khong_kiem'):         # rclone chỉ so được cỡ (đã tính vào số khớp, vẫn trả mã 0): chưa xác minh, không đạt
                ly_do.append(ly_do_chua_xac_minh(tb['khong_kiem']))
            if key == 'cloud':
                ma, ra = self._ra([rc, 'lsf', self.remote + ':', '--max-depth', '1', '--dirs-only'], 300)
                ten_goc = [x.strip().rstrip('/') for x in (ra or b'').decode('utf-8', 'replace').splitlines() if x.strip()]
                ban_ro = [x for x in ten_goc if x.lower() in ('kho', 'kho-cu')]
                if ma != 0:
                    ly_do.append('không liệt kê được gốc Google Drive')
                elif ban_ro:
                    ly_do.append('gốc Google Drive có thư mục bản rõ: ' + ', '.join(ban_ro))
                dem = [self._dem(rc, self.remote + ':' + self.thu_muc_ma), self._dem(rc, self.remote_ma + ':')]
                if None in dem or not dem[0] or dem[0] != dem[1]:
                    ly_do.append('số tệp trong %s:%s và số tệp giải mã được không khớp (%s / %s): remote %s phải bọc đúng %s:%s'
                                 % (self.remote, self.thu_muc_ma, dem[0], dem[1], self.remote_ma, self.remote, self.thu_muc_ma))
                with self._so_khoa:
                    if ma == 0:
                        self.so['noi_kiem'] = {'luc': time.time(), 'dat': True, 'loai': '', 'ban_ro': ban_ro}
                    self._ghi_so()
        except Exception:
            self.bao_loi()
            ly_do.append('gặp lỗi, xem server.log')
        # Tệp mẫu: tệp nào cũng phải về, đọc được, không lệch mã băm, và ít nhất một tệp khớp mã băm. Tệp mẫu không có mã băm gốc (khop None:
        # tệp gốc đã sửa sau lượt sao lưu) nằm ngoài phạm vi so, như kiểm toàn bộ bỏ tệp sửa sau lượt đó; chữ nói rõ tệp đó chưa so mã băm.
        mau_dat = bool(tep) and all(t['ve'] and t['doc_duoc'] and t['khop'] is not False for t in tep) and any(t['khop'] for t in tep)
        dat = mau_dat and not ly_do
        kk = chua_xac_minh({'toan_bo': tb})
        ket_qua = 'dat' if dat else ('chua-xac-minh' if mau_dat and kk and ly_do == [ly_do_chua_xac_minh(kk)] else 'khong-dat')
        thu = {'luc': luc, 'dich': key, 'dat': dat, 'noi': noi, 'tu_lan': lan['bat_dau'], 'tep': tep, 'toan_bo': tb, 'ban_ro': ban_ro, 'dem': dem,
               'ly_do': ly_do, 'ket_qua': ket_qua, 'chua_xac_minh': kk, 'sua_sau': sua_sau}
        self._them('thu', thu, self.GIU_THU)
        chu = 'Thử khôi phục từ %s (bản %s) %s; tệp về nằm ở %s' % (NHAN[key], gio_ngay(lan['ket_thuc']), self._chu_thu(thu), noi)
        self.bao('backup', chu)
        if not dat:
            self.nhan(chu)

    def dat_tu_dong(self, bat, may=False):
        """Bật hay tắt sao lưu tự động hằng đêm. Chỉ bật được khi đã có lần thử khôi phục đạt. may: phòng tự bật khi tự chuẩn bị xong
        (thử khôi phục từ Google Drive đạt); người điều hành tự tắt thì phòng không tự bật lại."""
        if bat and not any(self.thu_dat(k) for k in NHAN):
            return {'error': 'Chưa có lần thử khôi phục nào đạt. Sao lưu ngay, thử khôi phục cho đạt rồi mới bật sao lưu tự động.'}
        if may and (not bat or self.so.get('tat_tay')):
            return {'error': 'Người điều hành đã tắt sao lưu tự động: phòng không tự bật lại.'}
        if may and not self.thu_dat('cloud'):
            return {'error': 'Chưa thử khôi phục từ Google Drive đạt: phòng không tự bật sao lưu tự động.'}
        with self._so_khoa:
            self.so['tu_dong'] = bool(bat)
            if not may:
                self.so['tat_tay'] = not bat
            self._ghi_so()
        if may:
            chu = ('Phòng Sao Lưu đã tự bật sao lưu tự động lúc %s hằng đêm: thử khôi phục từ Google Drive đạt. Tắt được ở toà Sao Lưu.'
                   % gio_chu(self.gio))
            self.bao('backup', chu)
            self.nhan(chu)
            return {'msg': chu}
        self.bao('backup', 'Người điều hành %s sao lưu tự động lúc %s' % ('bật' if bat else 'tắt', gio_chu(self.gio)))
        return {'msg': ('Đã bật sao lưu tự động lúc %s hằng đêm cho nơi nhận đã thử khôi phục đạt.' if bat else 'Đã tắt sao lưu tự động lúc %s.') % gio_chu(self.gio)}

    def bao_cao(self, tt):
        dich = tt.get('dich') or {}
        if not tt.get('installed'):
            return 'Sao lưu: chưa cài rclone, kho chưa được sao lưu'
        if not dich:
            return 'Sao lưu: chưa có nơi nhận' + ('; đã nối Google Drive nhưng chưa có khoá mã hoá' if tt.get('ma_tt') == 'thieu' else '')
        # Báo cáo ngày cắt mỗi dòng ở 300 ký tự (phòng Báo Cáo): trạng thái của mọi nơi nhận đứng trước, lý do hỏng (có thể dài) đứng cuối cùng.
        ds = list(dich.values())
        return 'Sao lưu: ' + '; '.join(self._bao_cao_noi(d, tt.get('tu_dong')) for d in ds) \
            + ('' if tt.get('tu_dong') else '; sao lưu tự động đang tắt') \
            + ''.join('; %s hỏng %s: %s' % (d['nhan'], gio_ngay(d['loi']), d['chu_loi']) for d in ds if d.get('hong_gan_nhat'))

    @staticmethod
    def _bao_cao_noi(d, tu_dong):
        """Một nơi nhận trong dòng báo cáo sáng. Nơi đã thử khôi phục đạt giữ chữ cũ; nơi chưa thì "đạt" của lượt chép không được đọc là có bản
        sao lưu: nói chép xong, trạng thái thử khôi phục (chưa xác minh, không đạt, chưa thử), và lịch đêm có chép ra đó không."""
        if d.get('thu_dat') or not d.get('ok'):
            chu = '%s %s' % (d['nhan'], ('đạt ' + gio_ngay(d['ok'])) if d.get('ok') else 'chưa có lượt đạt')
        else:
            chu = '%s chép xong %s, %s, chưa tính là có bản sao lưu' % (d['nhan'], gio_ngay(d['ok']), chu_thu_noi(False, d.get('thu_kq')))
        if tu_dong and not d.get('lich'):
            chu += ', lịch đêm không chép ra đây'
        return chu
