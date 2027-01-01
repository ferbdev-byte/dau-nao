# -*- coding: utf-8 -*-
"""Miền của trung tâm: khái niệm và quy tắc, không có vào ra.

Mọi hàm ở đây nhận dữ liệu và trả dữ liệu. Thời gian, ổ đĩa, trạng thái lính canh đều do nơi gọi đưa vào.
"""
import datetime
import hashlib
import json
import re

# ---------- đọc câu trả lời của AI ----------
_THOAT = re.compile(r'\\\\|\\u[0-9a-fA-F]{4}|\\["/nr]|\\')
_NGO = re.compile(r'\\[bft][0-9A-Za-z]')     # \b, \f, \t ngay trước chữ: gần như chắc là đường dẫn Windows (\bao-gia, \tai-lieu), không phải ký tự điều khiển



VAN_DE = {   # mã vấn đề Bàn Việc tự kể (tram/suc_khoe.py) -> (lời cho người điều hành, gợi ý)
    'dong-bo-tat': ('Syncthing trên máy đó không chạy', 'File của bàn đó không lên máy chủ. Nhờ người đó khởi động lại máy.'),
    'o-day': ('ổ đĩa máy đó sắp đầy', 'Nhờ người đó dọn bớt file (thùng rác, Tải về).'),
    'gui-ket': ('có file trong Gửi lên máy chủ chưa gửi được', 'Thường do file đang mở. Người đó đóng file rồi bấm Gửi ngay.'),
    'dong-bo-loi': ('có file không đồng bộ được', 'Thường do tên file có ký tự lạ hay đường dẫn quá dài. Người đó xem tên file ở thẻ Máy này.'),
    'cho-lau': ('file của máy đó chưa lên máy chủ hơn 30 phút', 'Kiểm máy đó còn nối mạng và Syncthing còn chạy.'),
    'dong-bo-ngoai': ('thư mục làm việc nằm trong OneDrive, Google Drive hay Dropbox cá nhân, giấy tờ công ty đang bị đồng bộ ra ngoài',
                      'Gấp: dời thư mục làm việc ra khỏi thư mục đồng bộ cá nhân (ví dụ C:\\BanViec), hay tắt đồng bộ của OneDrive cho thư mục đó.'),
    'trung-sua': ('có file bị sửa cùng lúc ở hai nơi, Syncthing giữ cả hai bản', 'Người đó mở cả hai bản (tên có sync-conflict), giữ bản đúng.'),
    # Bản 63: Bàn Việc tự cài Google Drive và chờ thư mục bàn hiện trên máy (docs/GIAO-THUC.md mục 14)
    'drive-can-quan-tri': ('chưa cài được Google Drive vì cần quyền quản trị máy', 'Nhờ người có quyền quản trị máy đó bấm Có khi Bàn Việc cài Google Drive.'),
    'drive-tai-hong': ('chưa tải được bộ cài Google Drive', 'Thường do mạng máy đó; nhờ người đó bấm Thử lại khi có mạng.'),
    'drive-bo-cai-hong': ('bộ cài Google Drive tải về không có chữ ký của Google hay cài lỗi',
                          'Đáng ngờ nếu lặp lại: kiểm máy đó có phần mềm lạ không; cài tay từ trang của Google.'),
    'drive-chua-thay-ban': ('Google Drive trên máy đó chưa có thư mục bàn (quá một ngày)',
                            'Nhờ người đó thêm lối tắt thư mục bàn, hay kiểm Drive for desktop đăng nhập đúng Gmail công ty cấp.'),
    'drive-loi-tat-lap': ('thư mục bàn trên Drive có lối tắt đặt nhầm bên trong, máy đó mở thư mục bị lặp vòng',
                          'Mở thư mục bàn trên Drive bằng tài khoản mẹ, xem ngay trong thư mục bàn và ba ngăn, tìm mục mang tên bàn. '
                          'Lối tắt có biểu tượng kèm mũi tên nhỏ ở góc: chỉ Chuyển vào thùng rác lối tắt đó, không xoá thư mục thật. '
                          'Là tệp hay thư mục thật thì nhờ người đó đổi tên, không xoá.'),
    # B46 phần B: luật bls. và tệp luật công ty được quản lý trên trạm
    'drive-sai-tai-khoan': ('Google Drive trên máy đó không đăng nhập bằng tài khoản bls.<tên> của bàn (hay chưa đọc được tài khoản), bàn bị khoá ở màn Chuẩn bị máy',
                            'Nhờ người đó đăng nhập Drive for desktop bằng tài khoản bls. của bàn. Mọi máy cùng báo thì có thể Drive đổi cách ghi nhật ký: báo người làm Bàn Việc.'),
    'quy-tac-bi-sua': ('tệp luật công ty trên máy đó bị sửa hay xoá; Bàn Việc đã ghi lại bản máy chủ phát',
                       'Hỏi người đó vì sao sửa. Cần luật riêng thì viết vào LUAT-CUA-TOI.md, không sửa tệp của công ty.'),
}
IM_LANG = 30 * 60      # Bàn Việc ở một bàn không kể gì quá chừng này giây trong giờ làm: có thể đã bị tắt

def sua_thoat(text):
    """Dấu \\ không thành cặp trong JSON do AI viết (đường dẫn Windows như Nhan-vien\\An, ...\\bao-gia.pdf) thành \\\\ để đọc đúng.
    Giữ nguyên cặp \\\\, \\", \\/, \\uXXXX và \\n, \\r (xuống dòng thật)."""
    return _THOAT.sub(lambda m: '\\\\' if m.group(0) == '\\' else m.group(0), text or '')


def khoi_json(text, mo, hop):
    """Khối JSON đầu tiên trong câu trả lời của AI, bắt đầu bằng dấu `mo` ('[' hay '{'), mà hop(khối) đúng; không có thì None.
    Chịu được chữ thừa quanh khối, kể cả chữ có dấu ngoặc, và dấu \\ chưa thoát: đọc lại sau sua_thoat khi lần đầu không đọc được,
    hay đọc được mà có dáng \\b, \\f, \\t đứng trước chữ (đường dẫn bị đọc nhầm thành ký tự điều khiển). Thử cả khối trước khối con bên trong."""
    text = text or ''
    i = text.find(mo)
    while i >= 0:
        s = text[i:]
        try:
            j = json.JSONDecoder().raw_decode(s)[0]
        except ValueError:
            j = None
        if j is None or not hop(j) or _NGO.search(s):
            try:
                k = json.JSONDecoder().raw_decode(sua_thoat(s))[0]
            except ValueError:
                k = None
            if k is not None and hop(k):
                return k
        if j is not None and hop(j):
            return j
        i = text.find(mo, i + 1)
    return None


def mang_json(text):
    """Danh sách JSON đầu tiên có đối tượng trong câu trả lời của AI: [đối tượng]; không có thì []. Xem khoi_json."""
    j = khoi_json(text, '[', lambda x: isinstance(x, list) and any(isinstance(y, dict) for y in x))
    return [x for x in j if isinstance(x, dict)] if j else []


# ---------- giao thức hộp thư ----------
GIAO_THUC = 1                       # phiên bản giao thức ghi trong đầu mỗi file việc
CHO, DANG_LAM, XONG = 'cho', 'dang-lam', 'xong'
THU_MUC = {'viec-moi': CHO, 'dang-lam': DANG_LAM, 'viec-xong': XONG}   # thư mục trong hộp thư -> trạng thái của việc

_KET_QUA = re.compile(r'^[ \t]*#{1,3}[ \t]*(kết quả|ket qua)[ \t]*:?[ \t]*$', re.I | re.M)
_MA = re.compile(r'^(\d{8})-(\d{6})')


def ma_viec(now, text):
    """Mã việc: thời điểm giao và bốn ký tự băm của nội dung. Cũng là tên file, không kể đuôi .md."""
    return now.strftime('%Y%m%d-%H%M%S') + '-' + hashlib.sha1(text.encode('utf-8')).hexdigest()[:4]


def tieu_de(text, n=90):
    for ln in text.splitlines():
        t = ln.strip().lstrip('#').strip()
        if t:
            return t if len(t) <= n else t[:n - 1] + '…'
    return 'Việc không có tiêu đề'


def ten_ngan(ten):
    """Tên gọi gọn của công ty: bỏ chữ 'Công ty' ở đầu. 'Công Ty Bảo Long Scrap' -> 'Bảo Long Scrap'."""
    t = ' '.join(str(ten).split())
    m = re.match(r'(?i)c[oô]ng\s*ty\s+(.+)', t)
    return (m.group(1) if m else t) or t


def khoang(giay):
    """Một khoảng thời gian bằng chữ, làm tròn xuống: 'chưa đầy một phút', '12 phút', '3 giờ', '2 ngày'."""
    g = max(0, int(giay))
    if g < 60:
        return 'chưa đầy một phút'
    if g < 3600:
        return '%d phút' % (g // 60)
    if g < 86400:
        return '%d giờ' % (g // 3600)
    return '%d ngày' % (g // 86400)


def soan_viec(ma, nguoi, text, now, tu='trung-tam', can=''):
    """Nội dung một file việc: phần đầu máy đọc được, rồi tới lời giao việc nguyên văn. can: vai phải nhận việc này (tuỳ chọn)."""
    dau = ['---', 'giao-thuc: %d' % GIAO_THUC, 'id: ' + ma, 'cho: ' + nguoi, 'tu: ' + tu,
           'luc: ' + now.strftime('%Y-%m-%dT%H:%M:%S')] + (['can: ' + can] if can else []) + ['---', '']
    return '\n'.join(dau) + text.strip() + '\n'


def _gio(luc, ma):
    """Thời điểm giao, tính bằng giây: lấy từ dòng luc, không có thì lấy từ mã việc."""
    for s, f in ((luc, '%Y-%m-%dT%H:%M:%S'), (luc, '%d/%m/%Y %H:%M')):
        try:
            return datetime.datetime.strptime(s.strip(), f).timestamp()
        except (ValueError, AttributeError):
            pass
    m = _MA.match(ma or '')
    if m:
        try:
            return datetime.datetime.strptime(m.group(1) + m.group(2), '%Y%m%d%H%M%S').timestamp()
        except ValueError:
            pass
    return None


_KHOI = re.compile(r'^```[ \t]*(bang|bieu-do|bảng|biểu đồ)[ \t]*\n(.*?)\n```[ \t]*$', re.M | re.S | re.I)
_NGAN = re.compile(r'[\s|:\-]+')


def _o(s):
    return ' '.join(s.split())[:80]


def doc_so(s):
    """Đọc một con số viết kiểu Việt (1.200,5) hay kiểu Anh (1,200.5), bỏ đơn vị đi kèm. Không đọc được thì None."""
    s = re.sub(r'[^\d.,\-]', '', s)
    if not re.search(r'\d', s):
        return None
    if ',' in s and '.' in s:
        s = s.replace('.', '').replace(',', '.') if s.rfind(',') > s.rfind('.') else s.replace(',', '')
    elif ',' in s:
        s = s.replace(',', '') if re.fullmatch(r'-?\d{1,3}(,\d{3})+', s) else s.replace(',', '.')
    elif re.fullmatch(r'-?\d{1,3}(\.\d{3})+', s):
        s = s.replace('.', '')
    try:
        v = float(s)
    except ValueError:
        return None
    return v if abs(v) < 1e15 else None


def trinh_bay(text):
    """Bảng và biểu đồ trợ lý ghi trong kết quả, dạng khối ```bang hoặc ```bieu-do. Trả về dữ liệu đã kiểm (tối đa 2 khối);
    trang tự dựng bảng, biểu đồ từ dữ liệu này nên trợ lý không đưa được mã nào lên trang."""
    ra = []
    for m in _KHOI.finditer(text or ''):
        dong = [ln.strip().strip('|') for ln in m.group(2).split('\n') if ln.strip()]
        ten = ''
        if dong and dong[0].lower().startswith(('tiêu đề:', 'tieu de:')):
            ten = _o(dong.pop(0).split(':', 1)[1])
        hang = [[_o(c) for c in ln.split('|')] for ln in dong if not _NGAN.fullmatch(ln)]
        if m.group(1).lower() in ('bang', 'bảng'):
            if len(hang) < 2:
                continue
            n = min(max(len(h) for h in hang), 8)
            hang = [(h + [''] * n)[:n] for h in hang[:41]]
            ra.append({'kieu': 'bang', 'ten': ten, 'cot': hang[0], 'dong': hang[1:]})
        else:
            diem = [(h[0], doc_so(h[1])) for h in hang if len(h) >= 2]
            diem = [d for d in diem if d[1] is not None][:24]
            if len(diem) < 2:
                continue
            ra.append({'kieu': 'cot', 'ten': ten, 'nhan': [d[0] for d in diem], 'so': [d[1] for d in diem]})
        if len(ra) >= 2:
            break
    return ra


def bo_khoi(text):
    """Phần chữ của kết quả, đã bỏ các khối bảng và biểu đồ."""
    return _KHOI.sub('', text or '').strip()


def doc_viec(ten_file, text):
    """Đọc một file việc. Hiểu cả file có phần đầu (giao thức 1) lẫn file kiểu cũ chỉ có 'Giao cho:', 'Giao lúc:'."""
    meta, than = {}, text.lstrip('﻿')
    dong = than.split('\n')
    if dong and dong[0].strip() == '---':
        het = next((i for i in range(1, min(len(dong), 30)) if dong[i].strip() == '---'), None)
        if het:
            for ln in dong[1:het]:
                if ':' in ln:
                    k, v = ln.split(':', 1)
                    meta[k.strip().lower()] = v.strip()
            than = '\n'.join(dong[het + 1:])
    else:
        giu = []
        for ln in dong:
            s = ln.strip()
            if s.lower().startswith('giao cho:'):
                meta['cho'] = s.split(':', 1)[1].strip()
            elif s.lower().startswith('giao lúc:'):
                meta['luc'] = s.split(':', 1)[1].strip()
            elif s != '# Việc từ Thiên Khu':   # dòng đầu của file kiểu cũ, viết từ thời hệ thống còn tên Thiên Khu
                giu.append(ln)
        than = '\n'.join(giu)
    m = _KET_QUA.search(than)
    ket_qua = than[m.end():].strip() if m else ''
    if m:
        than = than[:m.start()]
    goc = ten_file[:-3] if ten_file.lower().endswith('.md') else ten_file
    ma = meta.get('id') or goc
    v = meta.get('giao-thuc') or meta.get('thien-khu', '')   # 'thien-khu' là tên cũ của khoá này
    return {'id': ma[:60], 'v': int(v) if v.isdigit() else 0, 'cho': meta.get('cho', ''), 'tu': meta.get('tu', 'trung-tam'),
            'created': _gio(meta.get('luc', ''), ma), 'title': tieu_de(than), 'ket_qua': bo_khoi(ket_qua)[:400], 'hien': trinh_bay(ket_qua)}


def chuyen_trang_thai(truoc, sau):
    """So hai lần đọc hộp thư của một người, trả về các việc vừa đổi trạng thái: [(việc, trạng thái cũ)]."""
    cu = {t['id']: t['state'] for t in truoc}
    return [(t, cu[t['id']]) for t in sau if t['id'] in cu and cu[t['id']] != t['state']]


# ---------- sao lưu thử lại trong đêm ----------
SAO_LUU_THU_LAI_CACH, SAO_LUU_THU_LAI_HET = 2 * 3600, (6, 0)


def sao_luu_dem(lan, gio, now, cach=SAO_LUU_THU_LAI_CACH, het=SAO_LUU_THU_LAI_HET):
    """Đêm sao lưu đang xét: từ giờ tự động (gio) gần nhất đã qua tới het (06:00) sáng hôm sau. Chỉ xét nơi nhận có lượt tự động trong đêm;
    lượt gần nhất của mọi nơi đó đạt (kể cả lượt chép tay) thì {}. Không thì {'lan': số lượt của nơi chạy nhiều nhất, 'hong': bản ghi hỏng
    gần nhất mỗi nơi, 'thu_lai': đủ `cach` giây sau lượt hỏng gần nhất và chưa tới het, 'het': đã tới het}. lan: sổ lượt, giờ tính bằng giây."""
    if not any(isinstance(x, dict) and x.get('tu_dong') for x in lan):
        return {}
    try:
        d = datetime.datetime.fromtimestamp(now)
        dau = d.replace(hour=gio[0], minute=gio[1], second=0, microsecond=0)
        if dau > d:
            dau -= datetime.timedelta(days=1)
        cuoi = dau.replace(hour=het[0], minute=het[1])
        if cuoi <= dau:
            cuoi += datetime.timedelta(days=1)
        a, b = dau.timestamp(), cuoi.timestamp()
    except (OSError, OverflowError, ValueError):     # đồng hồ trước 1970 (Windows không đổi được)
        return {}
    dem = [x for x in lan if isinstance(x, dict) and a <= float(x.get('bat_dau') or 0) <= b]
    lich = {x.get('dich') for x in dem if x.get('tu_dong')}
    gan = {}
    for x in dem:
        if x.get('dich') in lich:
            gan[x.get('dich')] = x
    hong = [x for x in gan.values() if not x.get('dat')]
    if not hong:
        return {}
    xong = max(float(x.get('ket_thuc') or 0) for x in hong)
    return {'lan': max(sum(1 for x in dem if x.get('dich') == k) for k in gan), 'hong': hong,
            'thu_lai': now < b and now - xong >= cach, 'het': now >= b}


# ---------- những điều cần để ý ----------
CAO, VUA, THAP = 'cao', 'vua', 'thap'
_THU_TU = {CAO: 0, VUA: 1, THAP: 2}


def _sao_luu_can_de_y(sao_luu, them):
    """Điều cần để ý của sao lưu, riêng từng nơi nhận (Google Drive, ổ ngoài): một nơi đạt không che nơi kia hỏng.
    Thứ tự: lần gần nhất hỏng, chưa có bản nào, chưa thử khôi phục, quá hạn; cuối cùng là sao lưu tự động còn tắt."""
    dich = sao_luu.get('dich') or {}
    dem = sao_luu.get('dem') or {}
    dem_hong = dem.get('het') and not sao_luu.get('running')     # đang chép lại thì chờ kết quả
    if dem_hong:
        them(CAO, 'sao-luu-dem-hong', 'Sao lưu đêm qua hỏng cả %d lần, máy đã tự thử lại tới %02d:%02d. Lỗi: %s.'
             % (dem.get('lan', 0), SAO_LUU_THU_LAI_HET[0], SAO_LUU_THU_LAI_HET[1], dem.get('loi', '')),
             'Sửa nguyên nhân rồi bấm Sao lưu lại. Nhật ký: C:\\rclone\\backup.log.', {'do': 'backup'}, 'Sao lưu lại')
    for k in ('cloud', 'ngoai'):
        d = dich.get(k)
        if not d:
            continue
        ten, duoi = d.get('nhan', k) + ((' ' + sao_luu['ext']) if k == 'ngoai' and sao_luu.get('ext') else ''), '' if k == 'cloud' else '-ngoai'
        if d.get('hong_gan_nhat') and dem_hong and k in (dem.get('dich') or ()):
            continue        # đã nói ở mục đêm qua, kèm số lần thử
        if d.get('hong_gan_nhat'):
            them(CAO, 'sao-luu-hong' + duoi, 'Lần sao lưu gần nhất lên %s hỏng: %s.' % (ten, d.get('chu_loi', '')),
                 'Sửa nguyên nhân rồi bấm Sao lưu lại. Nhật ký: C:\\rclone\\backup.log.', {'do': 'backup'}, 'Sao lưu lại')
        elif not d.get('ok'):
            them(VUA, 'chua-co-ban-sao' + duoi, 'Đã nối %s nhưng chưa có bản sao lưu nào.' % ten, 'Bấm Sao lưu ngay, xong thì thử khôi phục.',
                 {'do': 'backup'}, 'Sao lưu ngay')
        elif not d.get('thu_dat'):
            them(VUA, 'chua-thu-khoi-phuc' + duoi, 'Chưa thử khôi phục được từ %s nên chưa tính là có bản sao lưu.' % ten,
                 'Bấm Thử khôi phục: máy chép hai tệp từ bản sao lưu về Cho-xoa, so mã băm SHA-256, rồi kiểm toàn bộ bản sao lưu với kho.', {'do': 'backup_thu', 'dich': k}, 'Thử khôi phục')
        elif d.get('lich') and d.get('qua_han'):
            them(VUA, 'sao-luu-cu' + duoi, 'Đã hơn một ngày chưa sao lưu được lên %s.' % ten, '', {'do': 'backup'}, 'Sao lưu ngay')
    if any(d.get('thu_dat') for d in dich.values()) and not sao_luu.get('tu_dong'):
        them(VUA, 'sao-luu-tu-dong-tat', 'Sao lưu tự động hằng đêm đang tắt.', 'Đã thử khôi phục đạt: bấm Bật sao lưu tự động.',
             {'do': 'backup_tu_dong', 'bat': True}, 'Bật sao lưu tự động')


def can_de_y(s, now, ngay_lam_viec, linh_canh, o_dia, sau_gio_bao_cao=True, cua_phong=()):
    """Từ ảnh chụp trạng thái, rút ra danh sách điều cần để ý, nặng trước nhẹ sau.

    s: trạng thái của máy chủ. now: giây. ngay_lam_viec(t): số ngày làm việc từ t tới nay.
    linh_canh: lính canh có đang chạy. o_dia: (trống, tổng) hoặc None.
    Mỗi mục: muc, ma, text, goi_y; có thể kèm do (lệnh cho /api/act), nut (chữ trên nút), ai (tên người).
    cua_phong: các mục cùng hình dạng do phòng ban tự nêu, được xếp chung theo mức.
    """
    W = []

    def them(muc, ma, text, goi_y='', do=None, nut='', ai=''):
        W.append({'muc': muc, 'ma': ma, 'text': text, 'goi_y': goi_y, 'do': do, 'nut': nut, 'ai': ai})

    sao_luu = s['backup']
    if s['cookie']['count']:
        them(CAO, 'ten-nhay-cam', 'Có %d file tên nghi chứa cookie, mật khẩu hoặc token trong kho giấy tờ.' % s['cookie']['count'],
             'Xem tên file trong nhật ký, báo người gửi chuyển sang kho mật khẩu riêng.')
    if o_dia and o_dia[0] < o_dia[1] * 0.1:
        them(CAO, 'o-day', 'Ổ chứa kho chỉ còn trống dưới 10%.', 'Dọn ổ hoặc chuyển kho sang ổ lớn hơn (xem docs\\SO-TAY-SU-CO.md).')
    khoa = ('Trên máy host mở cửa sổ cmd thường (không mở trong ứng dụng Claude), vào C:\\Kho\\_DAU-NAO và chạy: python cong-cu\\khoa-sao-luu.py tao. '
            'Chép khoá ra giấy và vào trình quản lý mật khẩu, rồi bấm Sao lưu ngay. Chi tiết: docs\\HUONG-DAN-SAO-LUU.md, mục Mã hoá.')
    tm = [str(x) for x in sao_luu.get('thu_muc') or []]       # chỉ tên thư mục cấp cao của kho, không tên tệp
    chua = (' Chưa thư mục nào có bản sao: %s%s.' % (', '.join(tm[:8]), (' và %d thư mục khác' % (len(tm) - 8)) if len(tm) > 8 else '')) if tm else ''
    if not sao_luu['installed']:
        them(CAO, 'chua-sao-luu', 'Hồ sơ trong kho chưa được sao lưu ở đâu cả.' + chua, 'Máy host chưa cài công cụ sao lưu (rclone). Cách cài: docs\\HUONG-DAN-SAO-LUU.md.')
    elif not sao_luu['cloud'] and not sao_luu['ext']:
        if sao_luu.get('goc') and sao_luu.get('ma_tt') == 'thieu':
            them(CAO, 'chua-sao-luu', 'Hồ sơ trong kho chưa được sao lưu ở đâu cả: đã nối Google Drive nhưng chưa có khoá mã hoá, nên chưa chép gì lên.' + chua, khoa)
        elif sao_luu.get('goc'):
            pass     # remote mã hoá sai loại: mục riêng ở dưới
        elif sao_luu.get('ung_dung', 'dung') == 'dung':
            them(CAO, 'chua-sao-luu', 'Hồ sơ trong kho chưa được sao lưu ở đâu cả.' + chua,
                 'Đăng nhập Google Drive ở toà Cloud bằng tài khoản Google riêng cho sao lưu, rồi tạo khoá mã hoá; hoặc cắm một ổ cứng ngoài đặt tên SAOLUU. '
                 'Chi tiết: docs\\HUONG-DAN-SAO-LUU.md.', {'do': 'cloud_noi'}, 'Đăng nhập Google Drive')
        else:
            them(CAO, 'chua-sao-luu', 'Hồ sơ trong kho chưa được sao lưu ở đâu cả.' + chua,
                 'Tạo ứng dụng Google riêng của công ty và lưu tệp JSON thành %APPDATA%\\TrungTam\\google-oauth.json (docs\\HUONG-DAN-SAO-LUU.md, mục Chuẩn bị), '
                 'rồi đăng nhập Google Drive ở toà Cloud; hoặc cắm một ổ cứng ngoài đặt tên SAOLUU.')
    elif sao_luu.get('dich') is None:     # trạng thái kiểu cũ: chỉ biết lần sao lưu gần nhất
        if not sao_luu['last'] or now - sao_luu['last'] > 26 * 3600:
            them(VUA, 'sao-luu-cu', 'Đã hơn một ngày chưa sao lưu hồ sơ.', '', {'do': 'backup'}, 'Sao lưu ngay')
    else:
        _sao_luu_can_de_y(sao_luu, them)
    if sao_luu.get('ma_tt') == 'sai-loai':
        them(CAO, 'sao-luu-ma-hoa', 'Remote mã hoá của sao lưu không phải loại crypt, nên máy chủ không chép gì lên Google Drive.',
             'Remote đó do người khác tạo hoặc tạo nhầm. Kiểm trong cửa sổ cmd thường bằng rclone listremotes --long; tạo đúng bằng '
             'python cong-cu\\khoa-sao-luu.py tao (docs\\HUONG-DAN-SAO-LUU.md, mục Mã hoá).')
    elif sao_luu.get('ma_tt') == 'thieu' and sao_luu['ext']:
        them(VUA, 'sao-luu-chua-khoa', 'Đã nối Google Drive nhưng chưa có khoá mã hoá, nên chỉ ổ ngoài có bản sao lưu.', khoa)
    if sao_luu.get('ban_ro'):
        them(CAO, 'sao-luu-ban-ro', 'Gốc Google Drive sao lưu có thư mục chép KHÔNG mã hoá: %s.' % ', '.join(sao_luu['ban_ro']),
             'Không phải do máy chủ bản này (mọi thứ máy chủ chép lên đều mã hoá). Xem docs\\SO-TAY-SU-CO.md, mục Bản rõ trên Drive.')
    lac = sao_luu.get('lac') or []
    if any(x.get('loai') == 'ao-hoa' for x in lac):
        them(CAO, 'may-chu-ao-hoa', 'Máy chủ đang chạy trong vùng ảo hoá của một ứng dụng đóng gói (như ứng dụng Claude): đăng nhập Google sẽ bị cất lạc chỗ.',
             'Tắt máy chủ rồi mở lại bằng lính canh từ Explorer (hoặc khởi động lại máy host). Không mở máy chủ từ cửa sổ lệnh của ứng dụng Claude.')
    khac = [x for x in lac if x.get('loai') != 'ao-hoa']
    if khac:
        them(VUA, 'rclone-lac', 'Có %d chỗ giữ cấu hình rclone không phải của máy chủ, có thể còn mã truy cập Google: %s.'
             % (len(khac), '; '.join(('remote %s (%s)' % (x.get('duong'), x.get('kieu', ''))) if x.get('loai') == 'remote-la' else str(x.get('duong')) for x in khac[:4])),
             'Máy chủ không đọc, không xoá chúng. Người điều hành: thu hồi quyền ứng dụng "rclone" ở myaccount.google.com/permissions của tài khoản đã dùng, '
             'rồi tự xoá tệp (remote lạ: rclone config delete <tên> trong cửa sổ cmd thường). docs\\SO-TAY-SU-CO.md, mục Cấu hình rclone lạc chỗ.')
    if not linh_canh:
        them(VUA, 'linh-canh', 'Lính canh không chạy: nếu máy chủ tắt thì sẽ không tự bật lại.',
             'Chạy pythonw van-phong\\canh-gac.pyw, và tạo lối tắt trong Startup để nó tự chạy.')
    for u in s['staff_base']:
        mn = u.get('may_nay')
        if mn and not mn.get('thay'):        # Bàn Việc ở bàn đó tự kể: nó đang chạy mà chưa thấy thư mục Chung của công ty
            them(VUA, 'ban-viec-chua-thay-chung', 'Bàn Việc ở bàn %s%s đang chạy nhưng chưa thấy thư mục Chung của công ty.' % (u['name'], (' (máy %s)' % mn['may']) if mn.get('may') else ''),
                 'Người ngồi bàn đó chưa thấy văn phòng, việc của bàn và mẫu sổ. Trên máy đó: mở Bàn Việc, thẻ Máy này, dán đường dẫn thư mục Chung lấy trong Syncthing. '
                 'Chi tiết máy đó tự kể nằm trong file may-nay.json trong hộp thư của bàn.', ai=u['name'])
        luc = u.get('may_nay_luc') or 0
        t = datetime.datetime.fromtimestamp(now)
        if luc and now - luc > IM_LANG and t.weekday() < 6 and 7 <= t.hour < 18:   # bàn đã từng chạy Bàn Việc mà giờ im lặng trong giờ làm
            them(VUA, 'ban-viec-im-%s' % u['name'], 'Bàn Việc ở bàn %s im lặng từ %s: có thể đã bị tắt hay máy đang tắt.' % (
                u['name'], datetime.datetime.fromtimestamp(luc).strftime('%H:%M ngày %d/%m')),
                 'Khi Bàn Việc tắt, máy đó không gửi file, không tự cập nhật và không báo lỗi được. Nhờ người đó mở Bàn Việc (biểu tượng trên Desktop hay menu Start).',
                 ai=u['name'])
        qv = u.get('quay_ve')                    # Bàn Việc ở bàn đó vừa quay về bản cũ; chữ không có giờ để đường báo mục mới chỉ báo một lần
        if qv:
            them(VUA, 'ban-viec-quay-ve-%s-%d' % (u['name'], qv['tu']), 'Bàn %s đã quay về %s (%s chưa chạy được trên máy đó).' % (u['name'], ban_chu(qv['ve']), ban_chu(qv['tu'])),
                 'Bàn Việc ở bàn đó vẫn chạy bằng bản cũ. Xem docs\\SO-TAY-SU-CO.md, mục Bàn quay về bản cũ.', ai=u['name'])
        for x in (mn or {}).get('van_de') or []:     # Bàn Việc ở bàn đó tự kiểm thấy vấn đề (chỉ mã và số đếm, không có tên file)
            loi, goi_y = VAN_DE.get(x['ma'], ('', ''))
            if loi:
                them(VUA, 'van-de-%s-%s' % (x['ma'], u['name']), 'Bàn %s: %s%s.' % (u['name'], loi, (' (%d)' % x['so']) if x.get('so', 1) > 1 else ''), goi_y, ai=u['name'])
        if u.get('inbox_old') and now - u['inbox_old'] > 86400 and ngay_lam_viec(u['inbox_old']) >= 1:
            them(VUA, 'viec-cho-lau', '%s có việc chờ trong hộp thư hơn một ngày mà chưa Claude nào nhận.' % u['name'],
                 'Nhắc %s mở Claude trong thư mục làm việc đã đồng bộ.' % u['name'], ai=u['name'])
        if u.get('doing_old') and now - u['doing_old'] > 2 * 86400:
            them(VUA, 'viec-ket', '%s có việc ở trạng thái đang làm hơn hai ngày.' % u['name'], 'Hỏi %s việc đó tới đâu rồi.' % u['name'], ai=u['name'])
    cn = s.get('update') or {}
    if cn.get('ok'):
        if cn.get('branch') and cn['branch'] != 'main':   # xét nhánh trước: đang ở nhánh khác thì nút cập nhật không làm được gì
            them(THAP, 'khac-nhanh', 'Máy host đang chạy bản thử (%s) nên chưa tự cập nhật.' % cn['branch'], 'Khi bản thử được duyệt, máy host tự cập nhật.')
        elif cn.get('behind'):
            them(THAP, 'co-ban-moi', 'Có bản cập nhật mới (%d thay đổi).' % cn['behind'], '', {'do': 'update'}, 'Cập nhật ngay')
        elif cn.get('dirty'):
            them(THAP, 'ma-dang-sua', 'Phần mềm trên máy host đang được sửa tay nên tạm không tự cập nhật.')
    if sau_gio_bao_cao and not (s.get('report') or {}).get('today'):
        them(THAP, 'chua-bao-cao', 'Hôm nay chưa có báo cáo.', '', {'do': 'report'}, 'Lập báo cáo')
    if not (s.get('ao') or {}).get('ok'):
        them(THAP, 'ao-dung', 'Chưa giao việc cho AI được vì ứng dụng điều phối đang tắt.', 'Mở ứng dụng Agent Orchestrator trên máy host.')
    # B43: máy chủ không còn quét thư mục bàn nên không biết ai gửi file khi nào: bỏ nhắc "chưa gửi file" và "vắng".
    W.extend(cua_phong)   # điều cần để ý do các phòng ban tự nêu (thienkhu/phong)
    W.sort(key=lambda w: _THU_TU[w['muc']])
    return W


# ---------- Claude Code của từng bàn (khoá claude của may-nay.json; spec 025, contracts/may-nay-claude.md mục 1) ----------
# Không có mã nào trong VAN_DE cho Claude: dòng Cần để ý về Claude suy từ khoá claude và dấu "đã cấp Claude" (can_de_y_claude).
CLAUDE_BUOC = ('tim', 'kiem-may', 'tai', 'kiem-tep', 'cai', 'kiem-sau-cai', 'kiem-dang-nhap', 'dang-dang-nhap', 'san-sang', 'chua-dang-nhap',
               'chua-kiem-duoc', 'tro-ly-nghi', 'loi-cai', 'khong-ho-tro')
CLAUDE_DANG_CAI = ('kiem-may', 'tai', 'kiem-tep', 'cai', 'kiem-sau-cai')
CLAUDE_LOI = ('mat-mang', 'bi-chan', 'mang-cham', 'sai-tep', 'o-day', 'cai-hong')
CLAUDE_CACH = ('none', 'claude.ai', 'oauth_token', 'api_key', 'api_key_helper', 'third_party', 'khong-ro')
CLAUDE_KHONG_TK = ('oauth_token', 'api_key', 'api_key_helper', 'third_party')     # Claude chạy bằng khoá hay dịch vụ khác, không phải tài khoản Claude
_CLAUDE_EMAIL = re.compile(r'[!#-&(-;=?A-\[\]-~]{1,64}@[A-Za-z0-9.-]{1,100}')     # trước @: ASCII in được trừ khoảng trắng " ' < > \ @


def loc_claude(j):
    """Khoá claude của may-nay.json đã lọc theo luật trường (chỉ 8 trường đã biết, giá trị lạ thành rỗng); None khi không có hay co không phải bool."""
    c = j.get('claude') if isinstance(j, dict) else None
    if not isinstance(c, dict) or not isinstance(c.get('co'), bool):
        return None

    def chon(k, ds, lai=''):
        v = c.get(k)
        return v if isinstance(v, str) and v in ds else lai
    ban, email = c.get('ban'), c.get('email')
    ok_email = isinstance(email, str) and 3 <= len(email) <= 120 and _CLAUDE_EMAIL.fullmatch(email) and '.' in email.split('@')[1]
    return {'co': c['co'], 'ban': ban if isinstance(ban, str) and re.fullmatch(r'[0-9]{1,4}\.[0-9]{1,4}\.[0-9]{1,6}', ban) else '',
            'dang_nhap': chon('dang_nhap', ('co', 'khong', 'khong-ro'), 'khong-ro'), 'cach': chon('cach', CLAUDE_CACH, 'khong-ro'),
            'email': email if ok_email else '', 'xac_minh': chon('xac_minh', ('da', 'chua')), 'buoc': chon('buoc', CLAUDE_BUOC), 'loi': chon('loi', CLAUDE_LOI)}


def tt_claude(loc, con_moi):
    """Trạng thái Claude của bàn theo bảng ánh xạ (contracts/may-chu-claude.md, xét từ trên xuống)."""
    if not loc or not con_moi:
        return 'khong-ro'
    if loc['buoc'] == 'khong-ho-tro':
        return 'khong-ho-tro'
    if loc['loi']:
        return 'loi-cai'
    if not loc['co']:
        return 'dang-cai' if loc['buoc'] in CLAUDE_DANG_CAI else 'chua-cai'
    if loc['buoc'] == 'tro-ly-nghi':
        return 'tro-ly-nghi'
    return {'khong': 'chua-dang-nhap', 'co': 'da-dang-nhap'}.get(loc['dang_nhap'], 'chua-kiem-duoc')


def so_gmail_claude(email, gmail_chuan):
    """'khop' | 'lech' | 'khong-so' (thiếu một bên). So như Gmail: không phân biệt hoa thường, bỏ dấu chấm trước @gmail.com."""
    from thienkhu import drive_nhac
    a, b = drive_nhac.gmail_rut_gon(email), drive_nhac.gmail_rut_gon(gmail_chuan)
    return 'khong-so' if not a or not b else 'khop' if a == b else 'lech'


def canh_bao_claude(loc, gmail_khop):
    """Cảnh báo không chặn: lech-gmail; khong-phai-tai-khoan-claude khi Claude chạy bằng khoá hay dịch vụ khác."""
    return (['lech-gmail'] if gmail_khop == 'lech' else []) + (['khong-phai-tai-khoan-claude'] if loc and loc['cach'] in CLAUDE_KHONG_TK else [])


LOI_KE_TUOI = 1800   # lời kể của Bàn Việc (may-nay.json) còn mới khi mốc sửa cách bây giờ không quá 30 phút


def loi_ke_con_moi(luc, now):
    """Một luật tuổi cho cả may-nay.json (may_nay và khoá claude), đúng luật của main: mốc sửa không cũ quá 30 phút.
    shortcut: mốc ở tương lai (đồng hồ máy lệch) vẫn tính là mới như main; siết phía tương lai phải làm cho cả tệp, ở đợt sau."""
    return isinstance(luc, (int, float)) and not isinstance(luc, bool) and now - luc <= LOI_KE_TUOI


def _so_ban(x):
    return isinstance(x, int) and not isinstance(x, bool) and 0 < x < 100000


def loc_quay_ve(j):
    """Khoá quay_ve của may-nay.json (contracts/may-nay-quay-ve.md): {'tu', 've'} khi tu > ve, ve bằng phien_ban của cùng tệp và luc là số nguyên > 0;
    sai bất kỳ điều nào thì None. luc không so với đồng hồ máy chủ (research R2); không đọc khoá nào khác của quay_ve."""
    q = j.get('quay_ve') if isinstance(j, dict) else None
    if not isinstance(q, dict) or not (_so_ban(q.get('tu')) and _so_ban(q.get('ve')) and q['tu'] > q['ve'] and q['ve'] == j.get('phien_ban')
                                       and _so_ban(j.get('phien_ban')) and isinstance(q.get('luc'), int) and not isinstance(q['luc'], bool) and q['luc'] > 0):
        return None
    return {'tu': q['tu'], 've': q['ve']}


TAI_KHOAN_CO_THE_DUNG = ('da-dang-nhap', 'chua-kiem-duoc', 'tro-ly-nghi')   # Claude Code đã cài và chưa chắc đã đăng xuất


def claude_ban(loc, con_moi, gmail_chuan, da_cap):
    """staff[i].claude của /api/state (data-model mục 8). Có email thì kèm email; /api/state bỏ email khi yêu cầu không có phiên người điều hành.
    Thông tin tài khoản đang dùng (email, so Gmail, hai cảnh báo) chỉ suy khi Claude Code đã cài và lời kể không nói chắc đã đăng xuất:
    lời kể tự mâu thuẫn (đã đăng xuất hay chưa cài mà còn email, cách đăng nhập của phiên cũ) không sinh cảnh báo tài khoản."""
    tt = tt_claude(loc, con_moi)
    if tt == 'khong-ro':
        return {'tt': tt, 'da_cap': da_cap, 'co_email': False, 'gmail_khop': 'khong-so', 'canh_bao': []}
    dung = tt in TAI_KHOAN_CO_THE_DUNG and loc['dang_nhap'] != 'khong'
    email = loc['email'] if dung else ''
    khop = so_gmail_claude(email, gmail_chuan)
    c = {'tt': tt, 'da_cap': da_cap, 'ban': loc['ban'], 'xac_minh': loc['xac_minh'], 'loi': loc['loi'], 'cach': loc['cach'],
         'co_email': bool(email), 'gmail_khop': khop, 'canh_bao': canh_bao_claude(loc, khop) if dung else []}
    if email:
        c['email'] = email
    return c


def can_de_y_claude(ten_ban, tt, da_cap, gmail_khop, canh_bao):
    """Dòng Cần để ý về Claude của một bàn, mức thấp (không ra thông báo ngoài), chỉ nêu tên bàn, không email.
    Chưa đăng nhập chỉ nêu ở bàn đã đánh dấu "đã cấp Claude": bàn chưa được cấp tài khoản thì chưa đăng nhập là thường."""
    W = []

    def them(ma, text, goi_y):
        W.append({'muc': THAP, 'ma': ma + '-' + ten_ban, 'text': text, 'goi_y': goi_y, 'do': None, 'nut': '', 'ai': ten_ban})
    if tt == 'loi-cai':
        them('claude-loi-cai', 'Máy ở bàn %s chưa cài được Claude Code.' % ten_ban,
             'Bàn Việc sẽ tự thử lại. Vẫn chưa được thì xem lý do trên thẻ tài khoản bàn (mất mạng, ổ đĩa đầy...) rồi xử lý theo đó.')
    elif tt == 'khong-ho-tro':
        them('claude-khong-ho-tro', 'Máy ở bàn %s không chạy được Claude Code.' % ten_ban,
             'Claude Code cần Windows 10 bản 1809 trở lên, loại 64 bit. Nhờ người lo máy tính kiểm tra hay nâng cấp máy.')
    elif tt == 'chua-dang-nhap' and da_cap:
        them('claude-chua-dang-nhap', 'Bàn %s đã được cấp tài khoản Claude nhưng Claude Code trên máy chưa đăng nhập.' % ten_ban,
             'Nhắc người ở bàn đó mở Bàn Việc và bấm nút “Đăng nhập Claude”.')
    elif tt == 'tro-ly-nghi' and da_cap:
        them('claude-chua-dang-nhap', 'Bàn %s đã được cấp tài khoản Claude nhưng Claude Code trên máy bị lỗi khi chạy, trợ lý tạm nghỉ.' % ten_ban,
             'Nhắc người ở bàn đó bấm nút “Đăng nhập Claude” trong Bàn Việc để đăng nhập lại; vẫn vậy thì xem máy đó.')
    if gmail_khop == 'lech':
        them('claude-lech-gmail', 'Claude ở bàn %s đang đăng nhập bằng email khác Gmail chuẩn của bàn.' % ten_ban,
             'Đây chỉ là lưu ý, bàn vẫn dùng bình thường. Xem email đang đăng nhập trên thẻ tài khoản bàn.')
    if 'khong-phai-tai-khoan-claude' in canh_bao:
        them('claude-khong-phai-tk', 'Claude Code ở bàn %s đang chạy bằng mã khoá riêng hay dịch vụ khác, không dùng tài khoản Claude.' % ten_ban,
             'Nhắc người ở bàn đó đăng nhập lại bằng tài khoản Claude công ty cấp.')
    return W


def cap_claude_hop_le(ban, ds_ban):
    """Tên bàn của lệnh đánh dấu "đã cấp Claude" có trong danh sách bàn của kho."""
    return isinstance(ban, str) and ban in ds_ban


# ---------- tín hiệu sống của máy host (specs/002-tin-hieu-song/contracts/api-state.md) ----------
TSH_LY_DO = {
    'linh-canh': 'lính canh không chạy',
    'chua-doc-duoc': 'chưa đọc được tình trạng lính canh ghi',
    'chua-dat': 'chưa đặt địa chỉ',
    'sai-cho': 'khoá đặt sai chỗ (trong tệp cấu hình của kho)',
    'khong-hop-le': 'địa chỉ không hợp lệ',
    'ban-cu': 'lính canh đang chạy là bản cũ, chưa gửi tín hiệu sống',
    'chua-gui-duoc': 'đã bật hơn 10 phút mà chưa gửi được lần nào',
}
TSH_LOI = {'tu-choi': 'không kết nối được', 'qua-gio': 'quá 10 giây không trả lời', 'ten-mien': 'không tìm được địa chỉ máy',
           'chua-xong': 'lần gửi trước chưa xong', 'khac': 'lỗi khác'}
TSH_CHUA_GUI = 600     # bật quá chừng này giây mà chưa lần nào gửi được thì báo
_TSH_HD = ' Xem docs\\HUONG-DAN-TIN-HIEU-SONG.md.'


def _so(v):
    return v if isinstance(v, int) and not isinstance(v, bool) else None


def _tsh_lan(lc):
    """Lần gửi gần nhất của tệp thành dạng cho trang: {luc, loai, duoc, loi}; loi là lời thường từ bảng cố định, không lấy chuỗi nào của tệp."""
    if not isinstance(lc, dict):
        return None
    duoc = lc.get('ket_qua') == 'duoc'
    loi = None
    if not duoc:
        ma = _so(lc.get('ma'))
        if lc.get('loi') == 'ma-tra-ve' and ma is not None and 100 <= ma <= 599:
            loi = 'dịch vụ trả mã %d' % ma
        else:
            loi = TSH_LOI.get(lc.get('loi'), TSH_LOI['khac']) if isinstance(lc.get('loi'), str) else TSH_LOI['khac']
    return {'luc': _so(lc.get('luc')), 'loai': 'hong' if lc.get('loai') == 'hong' else 'song', 'duoc': duoc, 'loi': loi}


def tin_hieu_song(tep, now, khoa_dat, linh_canh):
    """Tình trạng tín hiệu sống cho trang. tep: None (không có tệp), False (không đọc được) hoặc dict đã lọc; khoa_dat: tệp cấu hình riêng có
    khoá; linh_canh: lính canh đang chạy. Bảng quyết định bảy dòng, xét từ trên xuống. Trả {tt, ly_do, lan_cuoi, lan_duoc}."""
    co = isinstance(tep, dict)
    lan_cuoi = _tsh_lan(tep.get('lan_cuoi')) if co else None
    lan_duoc = _so(tep.get('lan_duoc')) if co else None

    def ra(tt, ma):
        return {'tt': tt, 'ly_do': TSH_LY_DO[ma] if ma else None, 'lan_cuoi': lan_cuoi, 'lan_duoc': lan_duoc}
    if not linh_canh:
        return ra('tat', 'linh-canh')
    if tep is False or (tep is not None and not co):
        return ra('chua-biet', 'chua-doc-duoc')
    if tep is None:
        return ra('chua-chay', 'ban-cu') if khoa_dat else ra('tat', 'chua-dat')
    if tep.get('bat') is not True:
        ly_do = tep.get('ly_do')
        return ra('tat', ly_do if ly_do in ('chua-dat', 'sai-cho', 'khong-hop-le') else 'chua-dat')
    bat_tu = _so(tep.get('bat_tu'))
    if lan_duoc is None and bat_tu is not None and now - bat_tu > TSH_CHUA_GUI:
        return ra('gui-loi', 'chua-gui-duoc')
    return ra('bat', None)


def tin_hieu_song_can_de_y(tsh):
    """Mục Cần để ý cho bốn ca cần chủ làm gì đó (chưa chạy, gửi lỗi, khoá sai chỗ, địa chỉ không hợp lệ); còn lại []. Câu cố định, không có địa chỉ."""
    if not isinstance(tsh, dict):
        return []
    tt, ly_do = tsh.get('tt'), tsh.get('ly_do')
    if tt == 'chua-chay':
        text = 'Đã đặt địa chỉ tín hiệu sống nhưng lính canh đang chạy là bản cũ: nếu máy host tắt sẽ không ai được báo.'
        goi_y = ('Chạy lại lính canh: tắt tiến trình pythonw đang chạy canh-gac.pyw rồi mở lại van-phong\\canh-gac.pyw từ Explorer '
                 '(không mở từ cửa sổ của ứng dụng Claude), hoặc đăng xuất rồi đăng nhập lại Windows.' + _TSH_HD)
    elif tt == 'gui-loi':
        lc = tsh.get('lan_cuoi')
        loi = lc.get('loi') if isinstance(lc, dict) and isinstance(lc.get('loi'), str) else None
        text = 'Tín hiệu sống đã bật hơn 10 phút mà chưa gửi được lần nào: dịch vụ canh ngoài sẽ báo nhầm là máy host im lặng.'
        goi_y = (('Lỗi lần cuối: %s. ' % loi) if loi else '') + \
            'Kiểm địa chỉ đã dán (đúng địa chỉ ping lấy trên dịch vụ ngoài) và mạng của máy host.' + _TSH_HD
    elif tt == 'tat' and ly_do == TSH_LY_DO['sai-cho']:
        text = 'Địa chỉ tín hiệu sống đang nằm trong tệp cấu hình của kho nên chưa được dùng.'
        goi_y = ('Chuyển khoá tin_hieu_song_url sang %APPDATA%\\TrungTam\\cau-hinh.json (tự mở bằng Notepad) và xoá khỏi '
                 'C:\\Kho\\_DAU-NAO\\cau-hinh.json: tệp của kho đi theo bản sao lưu.' + _TSH_HD)
    elif tt == 'tat' and ly_do == TSH_LY_DO['khong-hop-le']:
        text = 'Địa chỉ tín hiệu sống không hợp lệ nên chưa gửi gì.'
        goi_y = 'Địa chỉ phải bắt đầu bằng https:// và không có dấu ? hay #. Chép lại đúng địa chỉ ping từ dịch vụ ngoài.' + _TSH_HD
    else:
        return []
    return [{'muc': VUA, 'ma': 'tin-hieu-song', 'text': text, 'goi_y': goi_y, 'do': None, 'nut': '', 'ai': ''}]


# ---------- máy chủ tự phát hành Bàn Việc (specs/015-tu-phat-hanh: contracts/phat-hanh-tu-dong.md, data-model.md mục 2) ----------
_PHIEN_BAN = re.compile(r'PHIEN_BAN\s*=\s*(\d+)\s*(#.*)?')
# B58: số phiên bản người dùng thấy = PHIEN_BAN (tram/tram.py) trừ mốc này: bản 96 là Phiên bản 1. Chỉ đổi chữ hiển thị; cập nhật, ghim mã băm,
# lượt thử vẫn so số nội bộ. Chỗ duy nhất của mốc: van-phong/src/build.py đọc dòng này để điền vào trang Bàn Việc và các trang Host.
GOC_HIEN_THI = 95


def ban_chu(n):
    """Bàn Việc bản n viết cho người điều hành: 'phiên bản 1 (mã 96)', bản trước mốc thì 'bản cũ (mã 79)'; mã nội bộ để đối chiếu nhật ký."""
    if type(n) is not int or n <= 0:
        return 'bản %s' % n
    return '%s (mã %d)' % ('phiên bản %d' % (n - GOC_HIEN_THI) if n > GOC_HIEN_THI else 'bản cũ', n)
TPH_HONG_DA_CHAY = ('kiem-hong', 'thieu-may-chu', 'dung-hong', 'thu-chua-dat', 'dat-hong', 'qua-gio', 'loi-khac', 'tep-cai-hong',
                    'giu-hong')   # tính lượt, tối đa 3 cho một (commit, bản)
TPH_PHAT = ('da-phat-hanh', 'goi-hong', 'phat-do', 'bam-lech', 'nguon-lech', 'tep-cai-cham-ban')      # kết quả của lần phát hành: ghi cả luot lẫn phat
TPH_LAN_TOI_DA = 3
_TPH_TEN = re.compile(r'^[\w.]+$')
_TPH_SO = ' Chi tiết trong Nhat-ky\\tu-phat-hanh.log trên máy chủ.'
_TPH_CHAY_TAY = 'python cong-cu/phat-hanh.py'
# kq của luot -> (lý do nói sau "chưa tự phát hành được", gợi ý). Mọi mục ở đây mức VUA.
_TPH_LUOT = {
    'ma-hong': ('không đọc được số bản PHIEN_BAN trong tram/tram.py',
                'Mã trên máy chủ thiếu dòng PHIEN_BAN = <số> trong tram/tram.py hay dòng đó sai dạng. Sửa trong mã (qua PR) rồi máy chủ tự xét lại.'),
    'chua-co-ban': ('kho chưa có bản Bàn Việc nào đang phát hành',
                    'Máy chủ không tự phát hành bản đầu tiên. Chạy tay một lần trên máy chủ, trong thư mục mã: ' + _TPH_CHAY_TAY + '. Từ bản sau máy chủ tự làm.'),
    'phieu-hong': ('phiếu phien-ban.json ở Chung\\Claude\\tram hỏng hay không khớp cỡ Tram.exe',
                   'Máy chủ không đọc được bản đang phát hành nên không làm gì. Xem tệp phien-ban.json cạnh Tram.exe; muốn phát hành lại từ đầu thì gỡ phiếu đó rồi chạy tay '
                   + _TPH_CHAY_TAY + ' trên máy chủ.'),
    'kiem-hong': ('mã trên máy chủ không qua các bước kiểm',
                  'Không phát hành bản chưa qua kiểm. Đầu ra các bước kiểm: Nhat-ky\\cap-nhat-kiem-hong.log trên máy chủ. Sửa lỗi trong mã (qua PR); máy chủ thử lại ở lượt sau.'),
    'thieu-may-chu': ('chưa có mã thiết bị Syncthing của máy chủ cho tệp cài cho máy mới',
                      'Mở Syncthing của máy chủ, Actions > Show ID, chép mã đó vào app\\may-chu.txt trong thư mục mã. Máy chủ thử lại ở lượt sau.'),
    'dung-hong': ('dựng BanViec.exe hỏng',
                  'Thường do Python chạy máy chủ chưa có PyInstaller: cài cho đúng Python đó bằng <python> -m pip install --user pyinstaller.' + _TPH_SO),
    'thu-chua-dat': ('bước thử cập nhật chưa đạt',
                     'Nếu có một Bàn Việc đang chạy trên chính máy chủ (cổng 8766-8768) thì bước thử không chạy được: tắt Bàn Việc đó, máy chủ thử lại ở lượt sau.' + _TPH_SO),
    'dat-hong': ('chưa đặt được bản mới vào Chung\\Claude\\tram',
                 'Bản đang phát hành còn nguyên, máy nhân sự vẫn chạy bản đó. Máy chủ thử lại ở lượt sau.' + _TPH_SO),
    'qua-gio': ('bước phát hành chạy quá giờ nên máy chủ đã dừng nó',
                'Bản đang phát hành còn nguyên. Máy chủ thử lại ở lượt sau.' + _TPH_SO),
    'loi-khac': ('bước phát hành dừng vì một lỗi khác',
                 'Phiếu phát hành vẫn ghi bản cũ nên máy nhân sự vẫn chạy bản đó. Máy chủ thử lại ở lượt sau.' + _TPH_SO),
    'giu-hong': ('chưa giữ được bản mới ở chỗ giữ bản đang thử',
                 'Bản đang phát hành còn nguyên, chưa bàn nào nhận bản mới. Máy chủ thử lại ở lượt sau.' + _TPH_SO),
}


# Trạng thái thứ cài cho máy mới (specs/020-b12-mot-tep-cai, contracts/hang-so.md mục 9): mã trong buoc -> lời.
_TPH_TEP_CAI = {
    'co': 'tệp cài cũ còn nguyên và còn dùng được: máy mới cài bằng nó rồi tự lên bản mới.',
    'chua-xac-minh': 'có tệp cài nhưng chưa xác minh được (khác mã băm ghi trong sổ, sổ vắng hay không đọc được): đừng gửi tệp này cho máy mới.',
    'chi-zip': 'chưa có tệp cài nào; máy mới tạm cài bằng gói zip cũ (cách cũ: cài Syncthing tay, giải nén) rồi tự lên bản mới.',
    'khong': 'chưa có tệp cài nào và không còn gói cũ: chưa cài được máy mới.',
}
_TPH_TEP_CAI_LAI = (' Máy chủ tự làm lại tệp cài ở các lượt tự phát hành sau (tối đa 3 lượt cho mỗi commit; có commit mới thì máy chủ thử lại).'
                    + _TPH_SO)
_HEX64 = re.compile(r'[0-9a-f]{64}')


def tep_cai_lech(so, co_exe, co_that, sha_phieu, bam_that):
    """True khi tệp cài cho máy mới phải làm lại (contracts mục 7, xét rẻ trước): không có exe; sổ (đã đọc thành đối tượng hay None)
    vắng, sai dạng, v khác 1, ban_viec_sha256 hay sha256 không phải 64 hex thường; ban_viec_sha256 khác mã băm của phiếu; cỡ exe co_that
    khác co của sổ; cuối cùng mã băm thật bam_that() khác sha256 của sổ hay là None (không băm được). Cùng cỡ không đủ để coi là khớp.
    bam_that: hàm không đối số do nơi gọi đưa vào (quy tắc này không đụng đĩa); chỉ gọi khi hết lý do rẻ, nhiều nhất một lần."""
    if not co_exe or not isinstance(so, dict) or type(so.get('v')) is not int or so['v'] != 1:
        return True
    h, sha, co = so.get('ban_viec_sha256'), so.get('sha256'), so.get('co')
    if not (isinstance(h, str) and _HEX64.fullmatch(h) and h == sha_phieu and isinstance(sha, str) and _HEX64.fullmatch(sha)):
        return True
    if not (type(co) is int and co == co_that):
        return True
    return bam_that() != sha


def ket_qua_tep_cai(ma_thoat, qua_gio, nguon_khop, ban_doi, van_lech=False):
    """Kết quả một lượt chỉ làm lại tệp cài (contracts mục 10). Mọi ca không đạt, kể cả mã 10, là tep-cai-hong (tính lượt).
    van_lech: sau lượt máy chủ xét lại mà tệp cài vẫn lệch sổ hay phiếu thì mã 0 cũng không đạt (review vòng 1, N1)."""
    if ban_doi:
        return 'tep-cai-cham-ban'
    return 'tep-cai-dat' if ma_thoat == 0 and not qua_gio and nguon_khop and not van_lech else 'tep-cai-hong'


def tep_cai_nguyen(so, co_that, bam_that):
    """True khi tệp cài gửi cho máy mới được (data-model mục 6 bản 6): có tệp (co_that không None), sổ đúng dạng (v là 1, sha256 64 hex
    thường, co bằng cỡ thật) và mã băm thật bam_that() bằng sha256 của sổ. Không xét ban_viec_sha256: tệp nguyên của bản cũ vẫn nguyên.
    Rẻ trước; bam_that (do nơi gọi đưa vào, quy tắc này không đụng đĩa) gọi nhiều nhất một lần; None là chưa xác minh."""
    if co_that is None or not isinstance(so, dict) or type(so.get('v')) is not int or so['v'] != 1:
        return False
    sha, co = so.get('sha256'), so.get('co')
    if not (isinstance(sha, str) and _HEX64.fullmatch(sha) and type(co) is int and co == co_that):
        return False
    return bam_that() == sha


def trang_thai_tep_cai(co_exe, co_zip, nguyen):
    """Trạng thái thứ cài cho máy mới, xét lúc báo: 'co' (có tệp và nguyên), 'chua-xac-minh' (có tệp mà không nguyên), 'chi-zip' hay
    'khong' (contracts mục 9 bản 6). nguyen bắt buộc: chỗ gọi quên nó thì vỡ, không lặng lẽ nói "còn nguyên"."""
    if co_exe:
        return 'co' if nguyen else 'chua-xac-minh'
    return 'chi-zip' if co_zip else 'khong'


def _tph_tep_cai(buoc):
    """(lời theo trạng thái, lý do) từ buoc 'tep-cai:<trạng thái>; <lý do>'. Trống hay lạ thì lời trung tính, không bao giờ "còn nguyên"."""
    buoc = buoc[:80] if isinstance(buoc, str) else ''
    tt, _, ly = buoc.partition(';')
    tt = tt.strip()
    chu = _TPH_TEP_CAI.get(tt[8:]) if tt.startswith('tep-cai:') else None
    return chu or 'tệp cài cho máy mới chưa làm lại được.', ly.strip() if chu else ''


def _tph_goi_y_tep_cai(chu, lan):
    """Gợi ý của mục tệp cài: hứa tự làm lại khi còn lượt; hết lượt (FR-018) thì nói đã thôi thử, không hứa nữa."""
    if isinstance(lan, int) and not isinstance(lan, bool) and lan >= TPH_LAN_TOI_DA:
        return 'Hiện %s Đã thử %d lượt cho bản này: máy chủ thôi thử tới khi có commit mới.%s' % (chu, TPH_LAN_TOI_DA, _TPH_SO)
    return 'Hiện ' + chu + _TPH_TEP_CAI_LAI


def _tph_goi_y_goi_hong(luot, phat, chu, moi):
    """Gợi ý mục goi-hong. Chỉ hứa tự làm lại khi lượt kế thật sự vào nhánh làm lại tệp cài: lượt mới nhất chính là lần phát hành đó
    (hay không có), hoặc là một lượt của nhánh (moi; hết lượt thì nói thôi thử). Các ca khác nói vì sao máy chủ không làm lại."""
    l = luot if isinstance(luot, dict) else {}
    if moi:
        return _tph_goi_y_tep_cai(chu, l.get('lan'))
    if not l.get('kq') or (l.get('kq') == 'goi-hong' and l.get('ma') == phat.get('ma')):
        return _tph_goi_y_tep_cai(chu, 0)
    if l.get('kq') == 'tat':
        ly = ' (%s)' % l['buoc'][:80] if isinstance(l.get('buoc'), str) and l['buoc'] else ''
        vi = ('Tự phát hành Bàn Việc đang tắt%s nên máy chủ không làm lại tệp cài; bật lại thì máy chủ làm lại ở lượt tự phát hành sau.' % ly)
    elif l.get('kq') == 'khong-can' and l.get('ma') == l.get('dang') == phat.get('ma'):
        vi = ('Máy chủ không tự làm lại tệp cài vì Tram.exe ở Chung\\Claude\\tram không trùng mã băm ghi trong phiếu phát hành (hay không '
              'đọc được). Khớp lại thì máy chủ làm lại ở lượt tự phát hành sau.')
    elif l.get('kq') == 'khong-can':
        vi = 'Bản trong mã nhỏ hơn bản đang phát hành nên máy chủ không làm lại tệp cài cho bản này.'
    else:
        vi = 'Lượt tự phát hành gần nhất không làm lại tệp cài (xem mục tự phát hành còn lại); máy chủ chỉ làm lại khi một lượt sau qua được chỗ đó.'
    return 'Hiện ' + chu + ' ' + vi + _TPH_SO


def phien_ban_trong_ma(chu):
    """Số bản Bàn Việc ghi trong chữ của tram/tram.py: dòng đầu tiên khớp ^PHIEN_BAN\\s*=\\s*(\\d+)\\s*(#.*)?$. Số nguyên dương, hay None."""
    if not isinstance(chu, str):
        return None
    for dong in chu.splitlines():
        m = _PHIEN_BAN.fullmatch(dong)
        if m:
            so = int(m.group(1))
            return so if so > 0 else None
    return None


def xet_tu_phat_hanh(ma, dang):
    """Trước khi chạy gì: ma là bản trong mã (None khi không đọc được), dang là bản đang phát hành (0 khi chưa có phiếu, None khi phiếu hỏng)."""
    if ma is None:
        return 'ma-hong'
    if dang is None:
        return 'phieu-hong'
    if dang == 0:
        return 'chua-co-ban'
    if ma <= dang:
        return 'khong-can'
    return 'di-tiep'


def ket_qua_phat_hanh(ma_thoat, qua_gio, ma, phieu_sau, bam_khop, nguon_khop=True):
    """Mã kết quả sau khi tiến trình con phat-hanh.py --tu-dong dừng (bảng 13 dòng của contracts/phat-hanh-tu-dong.md, dòng đầu khớp thắng).
    phieu_sau: None khi phiếu vắng, -1 khi phiếu hỏng, còn lại là số bản của phiếu. bam_khop: chỉ True khi máy chủ tự băm Tram.exe và trùng phiếu.
    nguon_khop: HEAD và cây làm việc sau khi tiến trình con dừng vẫn đúng commit đã kiểm; sai thì bản đã đặt không xác minh được nguồn:
    nguon-lech thay cho da-phat-hanh và goi-hong (review cuối vòng 1, C2)."""
    if not qua_gio and ma_thoat == 10:
        return 'khong-can'
    if phieu_sau == ma and bam_khop is True:
        if not nguon_khop:
            return 'nguon-lech'
        return 'da-phat-hanh' if ma_thoat == 0 and not qua_gio else 'goi-hong'
    if phieu_sau == ma or phieu_sau == -1:
        return 'bam-lech'
    if phieu_sau is None:
        return 'phat-do'
    if qua_gio:
        return 'qua-gio'
    return _TPH_MA.get(ma_thoat, 'loi-khac')


_TPH_MA = {11: 'chua-co-ban', 12: 'thieu-may-chu', 13: 'dung-hong', 14: 'thu-chua-dat', 17: 'dat-hong', 18: 'giu-hong', 19: 'giu-lech'}


def ket_qua_giu(ma_thoat, qua_gio, giu_khop, nguon_khop):
    """Kết quả lượt tự phát hành ở nhánh có bàn thử (phat-hanh.py --tu-dong --giu-thu; contracts/phat-hanh-thu.md mục 1). Chung không bị
    đụng nên không xét phiếu: mã 0 chỉ là giu-xong khi chỗ giữ khớp mã băm và nguồn vẫn đúng commit đã kiểm, không thì giu-lech."""
    if ma_thoat == 0 and not qua_gio:
        return 'giu-xong' if giu_khop and nguon_khop else 'giu-lech'
    if not qua_gio and ma_thoat == 10:
        return 'khong-can'
    return 'qua-gio' if qua_gio else _TPH_MA.get(ma_thoat, 'loi-khac')


def _tph_dau(d):
    """'phiên bản 1 (mã 96) (commit a1b2c3d)' từ một khoá luot hay phat; giá trị lạ thì bỏ."""
    ma, c = d.get('ma'), d.get('commit')
    ban = ban_chu(ma) if isinstance(ma, int) and not isinstance(ma, bool) and ma > 0 else 'bản mới'
    c = c if isinstance(c, str) and re.fullmatch(r'[0-9a-f]{7,12}', c) else ''
    return ban + ((' (commit %s)' % c) if c else '')


LY_CHUA_LEN = {'cho-viec': 'chờ trợ lý làm xong việc đang dở', 'dang-thay': 'đang thay bản mới', 'dang-tai': 'bản mới đang tải về máy',
               'dem-nguoc': 'đang đếm ngược để tự cập nhật', 'hong': 'thay bản mới chưa được', 'cho-xet': 'chờ lượt xét bản mới'}   # B83, khoá cap_nhat của may-nay.json
CAP_HONG_TOI_DA = 3          # B83: Bàn Việc thay hỏng chừng này lần thì thôi khoá trang; trang điều hành báo đỏ


def ban_viec_dong(mn, moi):
    """B83: một dòng cho thẻ bàn ở trang điều hành: Bàn Việc bản mấy, chưa lên bản mới nhất (moi) vì sao. mn là may_nay đã lọc (None khi bàn chưa kể hay đã cũ)."""
    so = (mn or {}).get('ban') or 0
    if not so:
        return 'Bàn Việc chưa kể bản đang chạy: máy tắt, hay chưa mở Bàn Việc.'
    if type(moi) is not int or so >= moi:
        return 'Bàn Việc %s, bản mới nhất.' % ban_chu(so)
    cn = mn.get('cap_nhat') or {}
    ly = LY_CHUA_LEN.get(cn.get('ly')) or 'chưa thấy bản mới về máy'
    return 'Bàn Việc %s, chưa lên %s vì %s%s.' % (ban_chu(so), ban_chu(moi), ly, (', hỏng %d lần' % cn['hong']) if cn.get('hong') else '')


def duoi_toi_thieu_can_de_y(staff, toi_thieu, moi_ra=False):
    """B78: bàn nào còn chạy Bàn Việc dưới bản tối thiểu của phiếu phát hành (theo may_nay.ban bàn tự kể). Bàn đó tự lên ngay khi thấy bản mới;
    còn nằm đây nghĩa là chưa thấy hay thay hỏng. B83: phiếu ghi tối thiểu = số bản vừa phát, nên bản vừa ra (moi_ra, chưa đủ 10 phút)
    chỉ báo bàn đã thay hỏng từ CAP_HONG_TOI_DA lần. Cùng hình dạng can_de_y."""
    if type(toi_thieu) is not int or toi_thieu <= 0:
        return []
    W = []
    for u in staff or []:
        mn = u.get('may_nay') or {}
        so, hong = mn.get('ban'), (mn.get('cap_nhat') or {}).get('hong') or 0
        if type(so) is int and 0 < so < toi_thieu and (not moi_ra or hong >= CAP_HONG_TOI_DA):
            W.append({'muc': CAO if hong >= CAP_HONG_TOI_DA else VUA, 'ma': 'duoi-toi-thieu-%s' % u['name'], 'ai': u['name'], 'do': None, 'nut': '',
                      'text': 'Bàn %s: %s' % (u['name'], ban_viec_dong(mn, toi_thieu)),
                      'goi_y': ('Bàn Việc ở đó thay bản mới hỏng %d lần nên cho dùng tiếp bản cũ. Nhờ người ngồi bàn đó thoát hẳn Bàn Việc ở khay rồi mở lại.' % hong)
                      if hong >= CAP_HONG_TOI_DA else 'Bàn Việc ở đó tự cập nhật khi thấy bản mới. Mục này còn lâu thì nhờ người ngồi bàn đó mở Bàn Việc.'})
    return W


BAN_CU_GIAY = 24 * 3600      # B171: bàn còn chạy bản cũ quá chừng này giây kể từ lúc bản mới nhất phát hành thì nhắc sếp


def ban_cu_lau(ban, moi, luc_moi, now):
    """B171: bàn nào chạy Bàn Việc dưới bản mới nhất (moi) khi bản đó đã phát hành quá BAN_CU_GIAY. ban: {tên bàn: số bản bàn tự kể, 0 khi chưa kể}.
    Trả [{'ai', 'ban', 'moi', 'gio'}] theo tên bàn; gio là số giờ từ lúc bản mới phát hành, tức bàn đã lệch ít nhất chừng đó."""
    if type(moi) is not int or moi <= 0 or not isinstance(luc_moi, (int, float)) or isinstance(luc_moi, bool) or now - luc_moi < BAN_CU_GIAY:
        return []
    return [{'ai': b, 'ban': so, 'moi': moi, 'gio': int((now - luc_moi) // 3600)}
            for b, so in sorted((ban or {}).items()) if type(so) is int and 0 < so < moi]


def ban_cu_can_de_y(cu, duoi):
    """B171: mục Cần để ý cho bàn chạy bản cũ quá 24 giờ (cu = ban_cu_lau), thay mục mức vừa của B78 (duoi = duoi_toi_thieu_can_de_y) cho cùng bàn.
    Bàn đã có mục mức nặng của B78 (thay hỏng nhiều lần) thì giữ mục đó. Chữ không chứa số giờ để vòng báo chỉ báo một lần."""
    nang = {w['ai'] for w in duoi if w['muc'] == CAO}
    cu = [x for x in cu if x['ai'] not in nang]
    bo = {x['ai'] for x in cu}
    return [w for w in duoi if w['ai'] not in bo] + [
        {'muc': VUA, 'ma': 'ban-cu-%s' % x['ai'], 'ai': x['ai'], 'do': None, 'nut': '',
         'text': 'Bàn %s còn chạy Bàn Việc %s quá 24 giờ, chưa lên %s.' % (x['ai'], ban_chu(x['ban']), ban_chu(x['moi'])),
         'goi_y': 'Nhờ người ngồi bàn đó thoát hẳn Bàn Việc ở khay rồi mở lại. Dòng bản trên thẻ bàn nói vì sao chưa lên.'} for x in cu]


def tu_phat_hanh_can_de_y(tt):
    """Mục Cần để ý của việc tự phát hành, cùng hình dạng can_de_y. tt là snap['tu_phat_hanh'] = {'luot': {...}, 'phat': {...}}.
    Kết quả nhóm phát hành (phat-do, bam-lech, goi-hong) chỉ dựng từ 'phat', nên còn qua các lượt sau tới khi 'phat' đổi;
    các kết quả hỏng khác dựng từ 'luot', lượt sau khác thì mất. Sai dạng thì []."""
    if not isinstance(tt, dict):
        return []
    W = []

    def them(muc, kq, text, goi_y):
        W.append({'muc': muc, 'ma': 'tu-phat-hanh-' + kq, 'text': text, 'goi_y': goi_y, 'do': None, 'nut': '', 'ai': ''})

    luot, phat = tt.get('luot'), tt.get('phat')
    if isinstance(luot, dict) and luot.get('kq') in _TPH_LUOT:
        kq = luot['kq']
        ly_do, goi_y = _TPH_LUOT[kq]
        if kq == 'kiem-hong':
            buoc = luot.get('buoc') if isinstance(luot.get('buoc'), str) else ''
            bai = [b for b in (luot.get('bai') if isinstance(luot.get('bai'), list) else []) if isinstance(b, str) and len(b) <= 120 and _TPH_TEN.match(b)][:10]
            ly_do += (' (%s)' % buoc[:80] if buoc else '') + ('; bài hỏng: %s' % ', '.join(bai) if bai else '')
        lan = luot.get('lan')
        if kq in TPH_HONG_DA_CHAY and isinstance(lan, int) and lan >= TPH_LAN_TOI_DA:
            goi_y += ' Đã thử %d lượt cho bản này: máy chủ thôi thử tới khi có commit mới.' % TPH_LAN_TOI_DA
        lam_tep_cai = kq == 'kiem-hong' and luot.get('ma') is not None and luot.get('ma') == luot.get('dang')   # ca mồi của nhánh làm lại tệp cài
        them(VUA, kq, 'Bàn Việc %s %s: %s.' % (_tph_dau(luot), 'chưa làm lại được tệp cài cho máy mới' if lam_tep_cai else 'chưa tự phát hành được',
                                               ly_do), goi_y)
    if isinstance(luot, dict) and luot.get('kq') == 'giu-lech':
        them(CAO, 'giu-lech', 'Bàn Việc %s đã dựng nhưng chưa xác minh được, chưa đưa tới bàn thử.' % _tph_dau(luot),
             'Bản ở chỗ giữ lệch mã băm hay mã trên máy chủ đổi trong lúc dựng. Chưa bàn nào nhận bản này; bản đang phát hành còn nguyên. '
             'Máy chủ dựng lại khi có commit mới.' + _TPH_SO)
    phat_kq = phat.get('kq') if isinstance(phat, dict) else None
    # S2: đã có bản mới hơn bản của goi-hong đang phát hành (phát hành tay) thì mục goi-hong đã cũ; tep-cai-hong chỉ ẩn khi cùng bản.
    goi_hong_cu = (phat_kq == 'goi-hong' and isinstance(luot, dict) and type(luot.get('dang')) is int and type(phat.get('ma')) is int
                   and luot['dang'] > phat['ma'])
    if (isinstance(luot, dict) and luot.get('kq') == 'tep-cai-hong'
            and not (phat_kq == 'goi-hong' and luot.get('ma') == phat.get('ma'))):     # goi-hong cùng bản đã nói việc này
        chu, ly = _tph_tep_cai(luot.get('buoc'))
        them(THAP, 'tep-cai-hong', 'Bàn Việc %s đã phát hành, nhưng tệp cài cho máy mới chưa làm lại được%s.' % (_tph_dau(luot), (' (%s)' % ly) if ly else ''),
             _tph_goi_y_tep_cai(chu, luot.get('lan')))
    if isinstance(phat, dict):
        kq, dau = phat.get('kq'), _tph_dau(phat)
        if kq == 'phat-do':
            them(CAO, kq, 'Bàn Việc %s phát hành dở: phiếu phát hành đã gỡ mà bản mới chưa đặt xong, máy nhân sự chưa nhận được bản nào.' % dau,
                 'Máy chủ không tự làm lại. Xem Nhat-ky\\tu-phat-hanh.log trên máy chủ, sửa nguyên nhân, rồi chạy tay ' + _TPH_CHAY_TAY +
                 ' trên máy chủ (lúc này chưa có bản đang phát hành nên lệnh bỏ bước thử).')
        elif kq == 'bam-lech':
            them(CAO, kq, 'Bàn Việc %s: lệch mã băm, chưa xác minh. Tram.exe ở Chung\\Claude\\tram không trùng mã băm ghi trong phiếu phát hành.' % dau,
                 'Máy nhân sự tự so mã băm nên sẽ không chạy tệp này. Cách sửa: trên máy chủ gỡ tệp phien-ban.json trong Chung\\Claude\\tram, rồi chạy tay '
                 + _TPH_CHAY_TAY + ' (khi đó chưa có bản đang phát hành nên lệnh phát hành lại mà không qua bước thử); hoặc chờ bản kế.' + _TPH_SO)
        elif kq == 'nguon-lech':
            them(CAO, kq, 'Bàn Việc %s đã đặt vào Chung\\Claude\\tram nhưng chưa xác minh nguồn: mã trên máy chủ đổi (commit khác hay sửa tay) '
                          'trong lúc dựng, nên không chắc bản đã đặt dựng từ đúng commit đã kiểm.' % dau,
                 'Máy nhân sự sẽ nhận bản này vì mã băm khớp phiếu. Nếu không chắc bản đó đúng: đưa mã trên máy chủ về đúng main sạch, gỡ tệp '
                 'phien-ban.json trong Chung\\Claude\\tram, rồi chạy tay ' + _TPH_CHAY_TAY + ' (khi đó chưa có bản đang phát hành nên lệnh phát hành '
                 'lại mà không qua bước thử); hoặc chờ bản kế.' + _TPH_SO)
        elif kq == 'goi-hong' and not goi_hong_cu:
            # Các lượt làm lại sau đó của cùng bản (tep-cai-hong, hay kiem-hong ở ca mồi của nhánh: ma == dang) chỉ nói qua mục này:
            # lấy số lượt của lượt mới nhất (P1, S3), trạng thái và lý do khi đó là tep-cai-hong.
            moi = (isinstance(luot, dict) and luot.get('kq') in ('tep-cai-hong', 'kiem-hong')
                   and luot.get('ma') == luot.get('dang') == phat.get('ma'))
            chu, ly = _tph_tep_cai((luot if moi and luot.get('kq') == 'tep-cai-hong' else phat).get('buoc'))
            them(THAP, kq, 'Đã phát hành Bàn Việc %s cho các máy đang dùng, nhưng tệp cài cho máy mới chưa làm lại được%s.'
                 % (dau, (' (%s)' % ly) if ly else ''), _tph_goi_y_goi_hong(luot, phat, chu, moi))
        elif kq == 'tep-cai-cham-ban':
            them(CAO, kq, 'Bàn Việc %s: phiếu phát hành hay Tram.exe ở Chung\\Claude\\tram đã đổi trong lượt máy chủ làm lại tệp cài cho máy mới, '
                          'lượt chỉ được đọc hai tệp đó.' % dau,
                 'Máy chủ không tự sửa. Xem Nhat-ky\\tu-phat-hanh.log trên máy chủ và kiểm Tram.exe còn trùng mã băm ghi trong phien-ban.json. '
                 'Nếu không chắc: gỡ tệp phien-ban.json trong Chung\\Claude\\tram, rồi chạy tay ' + _TPH_CHAY_TAY + ' (khi đó chưa có bản đang '
                 'phát hành nên lệnh phát hành lại mà không qua bước thử); hoặc chờ bản kế.' + _TPH_SO)
    return W


# ---------- Phát hành thử theo bàn (B26, specs/026-b26-phat-hanh-thu-theo-ban): lượt thử, sổ riêng, chọn bàn thử ----------
TEN_BAN = re.compile(r'^[A-Za-z0-9][A-Za-z0-9\-]{1,29}$')     # tên bàn (thư mục trong Nhan-vien) máy chủ nhận


# B36 đổi luồng 03/12 03:10: máy báo Gmail bls.<tên> thì tự vào bàn <tên>, bị bó tới khi khớp mã xác minh (specs/036 plan.md QĐ-10..15)
TDK_GIO, TDK_NGAY = 5, 20           # trần toàn cục: số bàn tự nối trong một giờ, trong một ngày; vượt thì người điều hành xử lý tay
TDK_HAN = 7 * 86400                 # bàn chưa xác minh quá hạn này thì gỡ nối; cũng là hạn của mã
TDK_SAI = 5                         # khai sai mã từng ấy lần (mã khác nhau) thì khoá bàn
TDK_XAC_NHAN = 15 * 60              # đã mở trang ghi ngần này mà bảng nhân sự đọc sau đó chưa có dòng của bàn: mở lại đúng mã đó
TDK_MO_LAI = 3                      # mở trang ghi tối đa ngần ấy lần cho một lượt đăng ký; hết thì Cần để ý mức cao
MA_XAC_MINH = re.compile(r'[0-9a-f]{32}')


def tdk_vuot_tran(lich, now):
    """lich: các lúc đã tự nối. True khi giờ qua đã đủ TDK_GIO hay ngày qua đã đủ TDK_NGAY."""
    return sum(0 <= now - t < 3600 for t in lich) >= TDK_GIO or sum(0 <= now - t < 86400 for t in lich) >= TDK_NGAY


THU_GIAY = 86400         # đủ chừng này giây ổn ở bàn thử thì mở cho mọi bàn
CHUA_LEN_GIAY = 7200      # bàn thử sống chừng này giây mà còn báo bản cũ: dừng tạm
HOI_GIAY = 259200         # quá chừng này giây kể từ lúc đặt (hay lúc giữ) mà chưa mở, chưa thôi: hỏi người điều hành
QS_TOI_DA = 900           # hai lần quan sát cách nhau hơn chừng này giây thì khoảng đó không cộng
LT_CHUA_XONG = ('giu', 'da-dat', 'dang-thu', 'dung-chua-len', 'dung-loi', 'dung-bam', 'dang-mo')
LT_XONG = ('da-mo', 'thoi', 'thay-bang-ban-moi', 'phat-tay')
LT_LY_DO = ('', 'ban-thu-bao-loi', 'chua-len', 'giu-lech', 'giu-mat', 'mo-hong', 'lenh-thoi', 'lenh-mo', 'tu-mo', 'ban-moi-hon', 'phat-tay',
            'mo-tep-cai-hong', 'ban-thu-quay-ve', 'phat-thang')
_LT_TRUONG = frozenset(('v', 'ban', 'commit', 'sha256', 'size', 'ban_thu', 'giu_luc', 'dat_luc', 'on', 'chua_len', 'qs_luc', 'qs_ok', 'qs_cu',
                        'co_so', 'tt', 'ly_do', 'ma_loi', 'xong_luc'))
_SO_NGUON = ('tu-dong', 'mo', 'phat-tay', 'nhan-lan-dau')
_MUOI_NAM = 10 * 365 * 86400
_HEX_COMMIT = re.compile(r'[0-9a-f]{7,12}')
_LT_LY_DO_CHU = {'ban-thu-bao-loi': 'bàn thử báo lỗi', 'chua-len': 'bàn thử chưa lên bản mới', 'giu-lech': 'lệch mã băm',
                 'giu-mat': 'chỗ giữ bản đang thử mất tệp', 'mo-hong': 'mở cho mọi bàn chưa được', 'ban-thu-quay-ve': 'bàn thử quay về bản cũ'}


def _lt_so(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0


def _lt_nguyen(v):
    return type(v) is int and v > 0


def _lt_ds_ma(v):
    return isinstance(v, list) and len(v) <= 10 and all(isinstance(m, str) and m in VAN_DE for m in v)


def luot_thu_hop_le(d):
    """Sổ lượt thử đọc được có đúng dạng không (data-model mục 1, "Quy tắc kiểm khi đọc"): {} là không có lượt; còn lại đủ đúng các trường,
    đúng kiểu. Sai một trường là hỏng: không sửa, không đoán."""
    if d == {}:
        return True
    if not isinstance(d, dict) or set(d) != _LT_TRUONG:
        return False
    return bool(type(d['v']) is int and d['v'] == 1 and _lt_nguyen(d['ban']) and isinstance(d['commit'], str) and _HEX_COMMIT.fullmatch(d['commit'])
                and isinstance(d['sha256'], str) and _HEX64.fullmatch(d['sha256']) and _lt_nguyen(d['size'])
                and isinstance(d['ban_thu'], str) and TEN_BAN.match(d['ban_thu']) and _lt_so(d['giu_luc']) and d['giu_luc'] > 0
                and all(d[k] is None or _lt_so(d[k]) for k in ('dat_luc', 'qs_luc', 'xong_luc'))
                and all(_lt_so(d[k]) and d[k] <= _MUOI_NAM for k in ('on', 'chua_len'))
                and type(d['qs_ok']) is bool and type(d['qs_cu']) is bool and (d['co_so'] is None or _lt_ds_ma(d['co_so']))
                and d['tt'] in LT_CHUA_XONG + LT_XONG and d['ly_do'] in LT_LY_DO and _lt_ds_ma(d['ma_loi']))


def so_rieng_hop_le(d):
    """Sổ riêng bản đang phát hành đúng dạng (data-model mục 2)."""
    return bool(isinstance(d, dict) and type(d.get('v')) is int and d['v'] == 1 and _lt_nguyen(d.get('phien_ban'))
                and isinstance(d.get('sha256'), str) and _HEX64.fullmatch(d['sha256']) and _lt_nguyen(d.get('size')) and _lt_so(d.get('luc'))
                and d.get('nguon') in _SO_NGUON)


def luot_thu_moi(ban, commit, sha256, size, ban_thu, now):
    """Lượt thử vừa giữ xong bản `ban` ở chỗ giữ (trạng thái giu)."""
    return {'v': 1, 'ban': ban, 'commit': commit, 'sha256': sha256, 'size': size, 'ban_thu': ban_thu, 'giu_luc': float(now), 'dat_luc': None,
            'on': 0, 'chua_len': 0, 'qs_luc': None, 'qs_ok': False, 'qs_cu': False, 'co_so': None, 'tt': 'giu', 'ly_do': '', 'ma_loi': [],
            'xong_luc': None}


def luot_thu_buoc(luot, qs, now, tu_mo_bat):
    """Một lần quan sát bàn thử (qs, data-model mục 3) -> (lượt mới, việc ⊂ {'dat-lai', 'tu-mo'}). Bảng chuyển: data-model mục 1.
    Không bao giờ đổi dang-mo hay lượt đã kết thúc; dung-loi, dung-bam chỉ đổi bằng lệnh (hay phat-tay từ sổ riêng)."""
    L = dict(luot)
    tt, n = L.get('tt'), L.get('ban')
    if tt not in LT_CHUA_XONG or tt == 'dang-mo':
        return L, []
    sr = qs.get('so_rieng')
    if sr and sr[1] == 'phat-tay' and type(sr[0]) is int and sr[0] >= n and _lt_so(sr[2]) and sr[2] > L['giu_luc']:
        L.update(tt='phat-tay', ly_do='phat-tay', xong_luc=float(now))
        return L, []
    if tt in ('dung-loi', 'dung-bam'):
        return L, []
    if qs.get('giu_khop') is False:
        L.update(tt='dung-bam', ly_do='giu-mat')
        return L, []
    song = bool(qs.get('song')) and _lt_so(qs.get('luc')) and qs['luc'] <= now + 120     # giờ sửa tệp ở tương lai: không tin
    ban = qs.get('ban') if song and type(qs.get('ban')) is int else 0
    dt = now - L['qs_luc'] if _lt_so(L['qs_luc']) and 0 < now - L['qs_luc'] <= QS_TOI_DA else 0
    L['qs_luc'] = float(now)
    if song and tt in ('da-dat', 'dang-thu', 'dung-chua-len') and type(qs.get('quay_ve_tu')) is int and qs['quay_ve_tu'] == n:
        L.update(tt='dung-loi', ly_do='ban-thu-quay-ve', ma_loi=[])          # bàn thử vừa quay về bản cũ từ đúng bản đang thử: dừng chờ lệnh (B27)
        return L, []
    if ban > n:                                    # bàn báo bản mới hơn N: lần quan sát không dùng được
        L.update(qs_ok=False, qs_cu=False)
        return L, []
    cu = qs.get('cu')
    if isinstance(cu, dict) and type(cu.get('ban')) is int and 0 < cu['ban'] < n:   # đường cơ sở: lần báo gần nhất ở bản cũ, kể cả đã cũ
        L['co_so'] = sorted({x['ma'] for x in cu.get('van_de') or [] if isinstance(x, dict) and x.get('ma') in VAN_DE})[:10]
    o_n = song and ban == n
    nang = sorted({m for m in qs.get('van_de') or [] if m in VAN_DE and (L['co_so'] is None or m not in L['co_so'])})[:10] if o_n else []
    ok, cu_now = o_n and not nang, song and 0 < ban < n
    if nang:
        L.update(tt='dung-loi', ly_do='ban-thu-bao-loi', ma_loi=nang)
    elif ok and tt in ('giu', 'da-dat', 'dung-chua-len'):
        L.update(tt='dang-thu', on=0, ly_do='')
    elif tt == 'dang-thu' and ok and L['qs_ok']:
        L['on'] += dt
    elif tt == 'da-dat' and cu_now:
        L['chua_len'] += dt if L['qs_cu'] else 0
        if L['chua_len'] >= CHUA_LEN_GIAY:
            L.update(tt='dung-chua-len', ly_do='chua-len')
    L.update(qs_ok=ok, qs_cu=cu_now)
    viec = []
    if L['tt'] == 'giu' or (L['tt'] in ('da-dat', 'dung-chua-len') and not o_n and not qs.get('hop_thu_dung')):
        viec.append('dat-lai')
    if L['tt'] == 'dang-thu' and L['on'] >= THU_GIAY and tu_mo_bat:
        viec.append('tu-mo')
    return L, viec


def luot_thu_dat(luot, kq, now):
    """Áp kết quả một lần đặt bản đang thử vào hộp thư bàn thử ('da-dung', 'vua-dat', 'lech', 'loi'). vua-dat chỉ có khi bản vừa đặt đã
    băm khớp sổ (CHK009); lech: chỗ giữ hay bản vừa đặt lệch mã băm."""
    L = dict(luot)
    if L.get('tt') not in LT_CHUA_XONG or L.get('tt') == 'dang-mo':
        return L
    if kq == 'lech':
        L.update(tt='dung-bam', ly_do='giu-lech')
    elif kq in ('vua-dat', 'da-dung') and L['tt'] == 'giu':
        L.update(tt='da-dat', dat_luc=float(now))
    return L


def thu_truoc_bat(v):
    """B67: khoá thu_truoc_khi_phat. Mặc định tắt: bản mới qua bộ thử tự động là tới thẳng mọi bàn; chỉ "1" (hay true) mới thử ở bàn thử trước."""
    return str(v).strip().lower() in ('1', 'true')


def xet_luot_thu(ma, luot, nguon, thu_truoc=True):
    """Trước xet_tu_phat_hanh, khi có bàn thử: 'so-hong' (sổ lượt thử hỏng: bỏ lượt, không tạo lượt mới, không phát thẳng), 'bo-qua'
    (đang thử hay đã thôi đúng bản trong mã, hay đang mở), 'thay' (lượt bản cũ hơn chưa kết thúc: kết thúc thay-bang-ban-moi rồi đi tiếp),
    'di-tiep'. thu_truoc False (B67): mọi lượt chưa kết thúc, kể cả đúng bản trong mã, là 'thay' để phát thẳng, không để kẹt."""
    if nguon == 'hong':
        return 'so-hong'
    if not luot:
        return 'di-tiep'
    tt, n = luot.get('tt'), luot.get('ban')
    if tt == 'dang-mo':
        return 'bo-qua'
    if not thu_truoc and tt in LT_CHUA_XONG:
        return 'thay'
    if n == ma:
        return 'bo-qua' if tt in LT_CHUA_XONG or tt == 'thoi' else 'di-tiep'
    if type(ma) is int and type(n) is int and n < ma and tt in LT_CHUA_XONG:
        return 'thay'
    return 'di-tiep'


def chon_ban_thu(khoa, chi_ban, ds_ban, doi_nguoi):
    """(tên bàn thử hay None, lời cảnh báo hay ''). Khoá ban_thu_phat_hanh hợp lệ thì dùng; không thì bàn thí điểm đầu tiên (drive_chi_ban[0]).
    Hợp lệ: đúng mẫu tên bàn, có trong danh sách bàn máy chủ biết, không phải bàn đội máy. Lời không chép nguyên chuỗi khoá sai."""
    def ok(t):
        return isinstance(t, str) and bool(TEN_BAN.match(t)) and t in ds_ban and t != doi_nguoi
    dau = chi_ban[0] if isinstance(chi_ban, (list, tuple)) and chi_ban else None
    if ok(khoa):
        return khoa, ''
    if ok(dau):
        return dau, ('Tên bàn trong khoá ban_thu_phat_hanh không dùng được, đang dùng bàn %s làm bàn thử.' % dau) if khoa not in (None, '') else ''
    return None, 'Chưa có bàn thử: bản Bàn Việc mới tới mọi bàn cùng lúc.'


def ban_thu_them(khoa, ds_ban, doi_nguoi, ban_thu):
    """B55: các bàn nhận bản đang thử cùng bàn thử (khoá ban_thu_them, danh sách tên bàn), không đổi cách chọn bàn thử chính. Chỉ giữ tên
    đúng mẫu, có trong danh sách bàn máy chủ biết, không phải bàn đội máy hay chính bàn thử; bỏ trùng, giữ thứ tự. Khoá sai kiểu: []."""
    if not isinstance(khoa, list):
        return []
    ra = []
    for t in khoa:
        if isinstance(t, str) and TEN_BAN.match(t) and t in ds_ban and t not in (doi_nguoi, ban_thu) and t not in ra:
            ra.append(t)
    return ra


def so_rieng_xet(so, nguon_so, phieu, bam_tep):
    """So phiếu Chung với sổ riêng của máy chủ (data-model mục 2, dòng đầu khớp thắng). bam_tep None: không băm (chế độ ban_viec_bu)
    hay không băm được; sổ vắng thì chỉ nhận lần đầu khi băm được và khớp phiếu."""
    if not isinstance(phieu, dict):
        return 'khong-co-ban'
    if nguon_so == 'hong' or (nguon_so in ('chinh', 'bak') and not so_rieng_hop_le(so)):
        return 'so-hong'
    if nguon_so == 'mac_dinh' or so is None:
        return 'nhan-lan-dau' if bam_tep is not None and bam_tep == phieu.get('sha256') else 'lech'
    if so['sha256'] != phieu.get('sha256') or (bam_tep is not None and bam_tep != so['sha256']):
        return 'lech'
    return 'khop'


def luot_thu_trang_thai(luot, nguon, now, so, canh_bao, tu_mo_bat, tep_cai_lech, thu_truoc=True):
    """Trạng thái phòng phát hành thử lên trang (data-model mục 5): đúng các khoá này, không đường dẫn, không mã băm."""
    l = luot if isinstance(luot, dict) and luot else {}
    tt = l.get('tt', '')
    moc = l.get('dat_luc') or l.get('giu_luc') or 0
    return {'ban': l.get('ban'), 'g': int(l['giu_luc']) if l else None, 'ban_thu': l.get('ban_thu'), 'tt': tt, 'ly_do': l.get('ly_do', ''),
            'con_giay': int(max(0, THU_GIAY - l.get('on', 0))) if l else 0,
            'qua_72': bool(tt in ('giu', 'da-dat', 'dang-thu') and now - moc >= HOI_GIAY), 'ma_loi': list(l.get('ma_loi') or []),
            'so': so, 'so_luot': nguon, 'canh_bao_ban_thu': canh_bao or '', 'tu_mo_bat': bool(tu_mo_bat), 'tep_cai_lech': bool(tep_cai_lech),
            'thu_truoc': bool(thu_truoc), 'cho_mo': False}      # B60: phong/ban_thu.py đặt theo lần quan sát bàn thử


def _lt_chua_xong(tt):
    return isinstance(tt, dict) and tt.get('tt') in LT_CHUA_XONG and type(tt.get('ban')) is int and type(tt.get('g')) is int


def _lt_ly_do(tt):
    ly = _LT_LY_DO_CHU.get(tt.get('ly_do'), 'dừng')
    ma = [VAN_DE[m][0] for m in tt.get('ma_loi') or [] if m in VAN_DE]
    return ly + (' (%s)' % '; '.join(ma) if ma and tt.get('ly_do') == 'ban-thu-bao-loi' else '')


def luot_thu_lenh(tt):
    """Hai lệnh của phòng khi lượt thử chưa kết thúc và chưa đang mở; mã lệnh mang mã lượt (ban, g) do phòng tự đặt (CHK016)."""
    if not _lt_chua_xong(tt) or tt['tt'] == 'dang-mo':
        return []
    return [('mo-%d-%d' % (tt['ban'], tt['g']), 'Mở cho mọi bàn ngay'), ('thoi-%d-%d' % (tt['ban'], tt['g']), 'Thôi bản này')]


def luot_thu_the(tt, ten):
    """Thẻ của phòng (contracts mục 2): một dòng "bản N ..." khi có lượt thử chưa kết thúc; không thì chỉ trạng thái phòng."""
    if not _lt_chua_xong(tt) and tt.get('thu_truoc') is False:
        return {'st': 'ready', 'off': False, 'pill': 'Phát thẳng', 'text': 'Đang phát thẳng tới mọi bàn (không thử trước)',
                'detail': 'Bản Bàn Việc mới qua bộ thử tự động là tới mọi bàn ngay. Muốn thử ở một bàn trước thì đặt khoá thu_truoc_khi_phat '
                          'là "1" trong cau-hinh.json.'}
    if not _lt_chua_xong(tt):
        return {'st': 'ready', 'off': False, 'pill': 'Rảnh', 'text': 'Không có bản nào đang thử',
                'detail': 'Phòng %s đưa bản Bàn Việc mới tới bàn thử trước; đủ 24 giờ ổn mới mở cho mọi bàn.' % ten}
    n, x, t = ban_chu(tt['ban']), tt.get('ban_thu') or '?', tt['tt']
    if t == 'dang-thu':
        h = -(-tt.get('con_giay', 0) // 3600)
        text = ('%s đang thử ở bàn %s, còn %d giờ' % (n, x, h)) if h else ('%s đã đủ 24 giờ ổn ở bàn %s, chờ mở cho mọi bàn' % (n, x))
        pill = 'Đang thử'
    elif t == 'giu':
        text, pill = '%s đã dựng, chưa đặt được cho bàn %s' % (n, x), 'Chờ đặt'
    elif t == 'da-dat' and tt.get('cho_mo'):
        text, pill = '%s đã đặt cho bàn %s, bàn đang mở Bàn Việc nên chờ cập nhật' % (n, x), 'Chờ cập nhật'
    elif t == 'da-dat':
        text, pill = '%s đã đặt cho bàn %s, chờ bàn %s lên bản mới' % (n, x, x), 'Chờ lên'
    elif t == 'dang-mo':
        text, pill = '%s đang được mở cho mọi bàn' % n, 'Đang mở'
    else:
        text, pill = '%s dừng thử ở bàn %s: %s%s' % (n, x, _lt_ly_do(tt), ', chờ cập nhật vì đang mở Bàn Việc' if t == 'dung-chua-len' and tt.get('cho_mo') else ''), 'Dừng'
    detail = 'Chỉ bàn %s nhận %s; các bàn khác vẫn chạy bản đang phát hành.' % (x, n)
    if tt.get('qua_72'):
        detail += ' Đã quá 3 ngày mà chưa mở, chưa thôi.'
    return {'st': 'wait', 'off': False, 'pill': pill, 'text': text, 'detail': detail}


_SO_TAY = ' Xem docs\\SO-TAY-SU-CO.md, mục Phát hành thử theo bàn.'


def luot_thu_can_de_y(tt, ten):
    """Mục Cần để ý của phòng (contracts mục 2, research R7): tối đa một mục cho lượt thử (một nút), cộng mục sổ riêng, sổ lượt thử,
    bàn thử. Chữ mục không chứa số đổi theo giờ, để vòng báo (so theo chữ) báo đúng một lần."""
    if not isinstance(tt, dict) or not tt:
        return []
    W = []

    def them(muc, ma, text, goi_y, lenh=None, nut=''):
        w = {'muc': muc, 'ma': ma, 'text': text, 'goi_y': goi_y[:400]}
        if lenh:
            w.update(lenh=lenh, nut=nut)
        W.append(w)
    lenh = dict((k.split('-')[0], (k, nut)) for k, nut in luot_thu_lenh(tt))
    n, x, t, ly = ban_chu(tt.get('ban')), tt.get('ban_thu'), tt.get('tt'), tt.get('ly_do')
    con = ' Lệnh còn lại ở thẻ phòng %s.' % ten
    if t == 'dung-loi':
        them(CAO, 'ban-thu-luot', 'Bàn Việc %s dừng thử: %s; chưa bàn nào khác nhận bản này.' % (n, _lt_ly_do(tt)),
             'Xem máy bàn %s. Bấm Thôi bản này để không đưa %s tới các bàn khác.%s' % (x, n, con), *lenh['thoi'])
    elif t == 'dung-bam':
        them(CAO, 'ban-thu-luot', 'Bàn Việc %s dừng thử: %s; chưa bàn nào khác nhận bản này.' % (n, _lt_ly_do(tt)),
             'Máy chủ không tự mở bản chưa xác minh được. Bấm Thôi bản này; bản sau máy chủ dựng và thử lại từ đầu.%s' % con, *lenh['thoi'])
    elif t == 'dung-chua-len' and tt.get('cho_mo'):
        them(VUA, 'ban-thu-luot', 'Bàn Việc %s dừng thử tạm: bàn %s chờ cập nhật vì đang mở Bàn Việc.' % (n, x),
             'Bàn %s tự cập nhật khi người dùng rời máy 10 phút hay hết giờ làm; muốn nhanh thì nhờ họ bấm Cập nhật ngay ở dải trên cùng '
             'cửa sổ Bàn Việc. Tự hết khi bàn lên %s.%s' % (x, n, con))
    elif t == 'dung-chua-len':
        them(VUA, 'ban-thu-luot', 'Bàn Việc %s dừng thử tạm: bàn %s còn chạy bản cũ, chưa lên bản mới.' % (n, x),
             'Tự hết khi bàn %s lên %s (đồng hồ đếm lại từ đầu). Nhờ người ở bàn đó mở Bàn Việc và bấm cập nhật.%s' % (x, n, con))
    elif t == 'da-mo' and ly == 'mo-tep-cai-hong' and tt.get('tep_cai_lech'):
        them(VUA, 'ban-thu-luot', 'Bàn Việc %s đã mở cho mọi bàn, tệp cài cho máy mới chưa làm lại.' % n,
             'Máy chủ làm lại tệp cài ở lượt tự phát hành sau; mục này tự hết khi tệp cài khớp bản đang phát hành.' + _TPH_SO)
    elif tt.get('qua_72') and t == 'dang-thu':
        them(VUA, 'ban-thu-luot', 'Bàn Việc %s đã thử ở bàn %s quá 3 ngày mà chưa đủ 24 giờ ổn.' % (n, x),
             'Bàn thử ít bật máy hay hay tắt Bàn Việc. Bấm Mở cho mọi bàn ngay nếu bản này đã đủ tin.%s' % con, *lenh['mo'])
    elif tt.get('qua_72') and t in ('giu', 'da-dat'):
        them(VUA, 'ban-thu-luot', ('Máy chủ chưa đặt được %s cho bàn %s sau 3 ngày.' if t == 'giu' else
                                   'Bàn %s chưa chạy %s sau 3 ngày kể từ lúc đặt.') % ((n, x) if t == 'giu' else (x, n)),
             'Bấm Thôi bản này để bỏ lượt thử; bản sau máy chủ thử lại từ đầu.%s' % con, *lenh['thoi'])
    so = tt.get('so')
    if so == 'lech':
        them(CAO, 'ban-thu-so', 'Bản Bàn Việc trong thư mục Chung không phải bản máy chủ đã đặt; máy chủ không chạy, không chép bản đó.',
             'Sửa: trên máy chủ gỡ phien-ban.json trong Chung\\Claude\\tram rồi chạy tay python cong-cu/phat-hanh.py; lệnh này đưa thẳng bản '
             'trong mã tới mọi bàn, không qua bàn thử.' + _SO_TAY)
    elif so == 'so-hong':
        them(CAO, 'ban-thu-so', 'Sổ riêng bản đang phát hành của máy chủ hỏng; máy chủ không chạy, không chép bản Bàn Việc trong thư mục Chung.',
             'Chuyển Nhat-ky\\ban-dang-phat.json và .bak sang Cho-xoa; máy chủ sẽ nhận lại bản đang có trong Chung nếu phiếu và tệp khớp nhau.'
             + _SO_TAY)
    if tt.get('so_luot') == 'hong':
        them(CAO, 'ban-thu-so-luot', 'Sổ lượt thử phát hành hỏng: máy chủ không tự đưa bản mới tới bàn nào.',
             'Chuyển Nhat-ky\\luot-thu.json (và .bak nếu có) sang Cho-xoa; lượt tự phát hành sau bắt đầu lại từ đầu.' + _SO_TAY)
    elif tt.get('so_luot') == 'bak':
        them(VUA, 'ban-thu-so-luot', 'Sổ lượt thử phát hành vừa lấy từ bản dự phòng: có thể mất quyết định gần nhất.',
             'Xem lại thẻ phòng %s; bấm lại lệnh nếu cần.' % ten)
    if tt.get('canh_bao_ban_thu'):
        them(VUA, 'ban-thu-chon', tt['canh_bao_ban_thu'][:200],
             'Đặt khoá ban_thu_phat_hanh trong cau-hinh.json là tên một bàn có thật (không phải bàn đội máy), hay thêm bàn vào drive_chi_ban.'
             + _SO_TAY)
    return W


# ---------- Phục hồi sau khi Host sập (B22): một câu và mục Cần để ý từ nội dung phuc-hoi.json ----------
def _ds_chu(v):
    return [x for x in v if isinstance(x, str)] if isinstance(v, list) else []


# Sổ mang quyết định của người điều hành: .bak (thế hệ trước) có thể chưa có quyết định mới nhất (Codex gói 1 mục 10)
_SO_QUYET_DINH = {'sao-luu.json': 'tắt sao lưu tự động', 'drive-chia-se.json': 'thu hồi chia sẻ Drive'}


def _quyet_dinh(kq):
    """Quyết định cần kiểm lại: sổ mang quyết định đã lấy .bak, hay chưa lấy lại được (dùng .bak trong bộ nhớ hay dữ liệu mặc định)."""
    bak = kq.get('lay_bak') if isinstance(kq.get('lay_bak'), list) else []
    ten = [x.get('tep') for x in bak if isinstance(x, dict)] + _ds_chu(kq.get('chua_lay_lai'))
    return list(dict.fromkeys(_SO_QUYET_DINH[t] for t in ten if isinstance(t, str) and t in _SO_QUYET_DINH))


def _gio_ngan(t):
    try:
        return datetime.datetime.fromtimestamp(t).strftime('%H:%M %d/%m') if isinstance(t, (int, float)) and not isinstance(t, bool) else 'không rõ giờ'
    except (OverflowError, OSError, ValueError):     # giờ ngoài khoảng biểu diễn được (dấu hay sổ hỏng): không làm mất sự kiện, tin báo
        return 'không rõ giờ'


def _cau_bak(bak):
    """'lấy bản dự phòng cho 2 sổ (lich.json, bản lúc 10:00 26/11; ...)': tên sổ và giờ của bản dự phòng đã dùng."""
    ten = ['%s, bản lúc %s' % (x['tep'], _gio_ngan(x.get('bak_luc'))) for x in bak if isinstance(x, dict) and isinstance(x.get('tep'), str)][:50]   # mọi sổ (phuc_hoi_sach giữ tối đa 50)
    return 'lấy bản dự phòng cho %d sổ%s' % (len(bak), (' (%s)' % '; '.join(ten)) if ten else '')


_GOI_Y_HONG = ('Bản hỏng giữ ở <tên sổ>.hong-* cạnh sổ đó (sổ của máy chủ trong _DAU-NAO\\Nhat-ky, SO-TAY.md ở gốc kho); máy chủ vẫn chạy với '
               'dữ liệu mặc định hay dự phòng cho phần đó.')


def _cau_quyet_dinh(qd):
    return ' Bản dự phòng hay dữ liệu mặc định đang dùng có thể chưa có quyết định %s gần nhất.' % ' và '.join(qd) if qd else ''


_GOI_Y_SO_TAY = ('SO-TAY.md vừa được thay bằng bản dự phòng; bản trước đó (có thể là bản vừa sửa tay mà lưu sai bảng mã) giữ ở '
                 'SO-TAY.md.hong-* ở gốc kho: mở ra, lưu lại bằng UTF-8 nếu cần giữ.')


def _goi_y_so_tay(kq, goi_y):
    """Sổ tay do người điều hành tự sửa: lấy .bak có thể thay mất bản vừa sửa, nên chỉ tới bản .hong-* thay vì "Không cần làm gì."."""
    bak = kq.get('lay_bak') if isinstance(kq.get('lay_bak'), list) else []
    if not any(isinstance(x, dict) and x.get('tep') == 'SO-TAY.md' for x in bak):
        return goi_y
    return _GOI_Y_SO_TAY if goi_y == 'Không cần làm gì.' else goi_y + ' ' + _GOI_Y_SO_TAY


def _goi_y_quyet_dinh(qd, goi_y):
    if not qd:
        return goi_y
    g = 'Mở trang và kiểm lại quyết định %s gần nhất.' % ' và '.join(qd)
    return g if goi_y == 'Không cần làm gì.' else g + ' ' + goi_y


def phuc_hoi_cau(kq):
    """Một câu lời thường cho sự kiện, tin báo, báo cáo sáng và trang. kq: nội dung phuc-hoi.json (contracts/dau-chay.md)."""
    if kq.get('truoc') == 'khong-sach':
        n = kq.get('nhip_cuoi')
        luc = _gio_ngan(n)
        s = 'Máy chủ tắt không sạch lúc %s%s.' % (luc, ' (Windows đã khởi động lại)' if kq.get('windows') == 'khoi-dong-lai' else '')
    else:
        s = 'Máy chủ vừa khởi động lại.'
    sua, tam, bak = [], kq.get('tam_don'), kq.get('lay_bak')
    if isinstance(tam, int) and tam > 0:
        sua.append('dọn %d tệp tạm' % tam)
    if isinstance(bak, list) and bak:
        sua.append(_cau_bak(bak))
    chua, nap = _ds_chu(kq.get('chua_lay_lai')), _ds_chu(kq.get('nap_loi'))
    if sua:
        s += ' Đã tự phục hồi: ' + ', '.join(sua) + '.'
    elif kq.get('truoc') == 'khong-sach' and not (chua or nap or kq.get('loi')):   # bước nạp hay bước phục hồi có lỗi: không khẳng định nguyên vẹn
        s += ' Dữ liệu nguyên vẹn, không phải sửa gì.'
    if chua:
        s += ' Chưa lấy lại được: %s.' % ', '.join(chua)
    if nap:
        s += ' Không nạp được %s lúc khởi động; máy chủ chạy với dữ liệu mặc định cho phần đó.' % ', '.join(nap)
    if kq.get('cho_tam') is False:
        s += ' Không tạo được thư mục tạm _DAU-NAO\\.dang-ghi: tệp tạm nằm cạnh tệp đích, bản chụp sổ mục lục tạm dừng.'
    return s + _cau_quyet_dinh(_quyet_dinh(kq))


def _la_gio(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


_PH_CHU = {'truoc': ('sach', 'khong-sach', 'khong-ro'), 'windows': ('khoi-dong-lai', 'chi-may-chu', 'khong-ro')}


_GOI_Y_QR = 'Mở tệp qr.png trong thư mục zalo-ca-nhan trên máy chủ, quét bằng Zalo trên điện thoại. Mã đổi chừng hai phút một lần.'
_GOI_Y_CHAM_DEM = 'Mở tệp mới nhất trong thư mục cham-dem (b265\\danh-gia) trên máy chủ. Tệp ghi câu nào sai.'
_CANH_NGOAI = {   # mã: (câu báo có %s là giờ bắt đầu, gợi ý, gợi ý khi chi tiết bắt đầu bằng 'da chep')
    'orca-khong-mo': ('Orca trên máy chủ không mở lại được từ %s.', 'Mở Orca bằng tay trên máy chủ. Orca còn đóng thì các phiên Claude không tự chạy tiếp.', None),
    'han-muc-khong-doc-duoc': ('Không đọc được số hạn mức Claude từ %s nên máy không mở phiên mới.',
                               'Mở Orca trên máy chủ để nó ghi lại số hạn mức. Có số rồi máy tự mở phiên lại.', None),
    'claude-json-hong': ('Tệp cài đặt Claude trên máy chủ bị hỏng lúc %s.', 'Máy không có bản sao nào đọc được. Cần người chép lại tệp .claude.json bằng tay.',
                         'Máy đã chép bản sao gần nhất vào thay. Bản hỏng được cất riêng, chưa xoá.'),
    # Trợ lý Zalo ghi khi Zalo đóng phiên hay đang chờ quét mã; tự gỡ khi đăng nhập lại được.
    'zalo-dong-phien': ('Zalo đã đóng phiên của trợ lý lúc %s. Trợ lý chưa nhận được tin.', _GOI_Y_QR, None),
    'zalo-can-quet-qr': ('Trợ lý Zalo đang chờ quét mã QR từ %s.', _GOI_Y_QR, None),
    # Bộ canh ngoài (canh-dang-nhap.mjs, mỗi phút) ghi khi không còn tiến trình trợ lý quá hai phút.
    # Trợ lý ghi khi số ảnh nói trong tin khác số ảnh đã gửi tới người hỏi, hay máy chủ trả ảnh ngoài danh sách xin.
    'zalo-lech-anh': ('Trợ lý Zalo gửi số ảnh khác số đã báo lúc %s.',
                      'Xem dòng "đã báo, đã gửi" trong tệp nhat-ky.log của trợ lý, rồi hỏi người nhận đã đủ ảnh chưa.', None),
    'zalo-khong-chay': ('Trợ lý Zalo không chạy từ %s. Trợ lý chưa nhận được tin.',
                        'Mở tệp chay-an.vbs trong thư mục zalo-ca-nhan trên máy chủ để chạy lại. Vẫn không lên thì xem tệp nhat-ky.log.', None),
    # Kiểm đêm của trợ lý (kiem-dem.mjs ngoài git, 02:40): tin có tệp / ảnh Zalo đã gửi tới mà chỉ mục chưa có, lấy lại không được, hay không đối chiếu được.
    'zalo-nhan-thieu': ('Kiểm đêm thấy trợ lý Zalo chưa lưu đủ tệp, ảnh đã nhận, hoặc chưa kiểm được, từ %s.',
                        'Máy đã tự lấy lại những tệp lấy được. Xem tệp kiem-dem.log trong thư mục _tam trên máy chủ.', None),
    # Chấm đêm bản trợ lý đang chạy (B265a, cham-dem.mjs ngoài git, 02:30 mỗi đêm): ghi khi tụt yếu tố, có câu bịa, câu trước đúng nay sai, hay lượt chấm hỏng.
    'cham-dem-tut-yeu-to': ('Chấm thử đêm: trợ lý Zalo tụt dưới mức đạt ở một yếu tố, từ %s.', _GOI_Y_CHAM_DEM, None),
    'cham-dem-bia': ('Chấm thử đêm: trợ lý Zalo trả lời bịa ít nhất một câu, từ %s.', _GOI_Y_CHAM_DEM, None),
    'cham-dem-sai-lai': ('Chấm thử đêm: có câu trước đây trả lời đúng nay lại sai, từ %s.', _GOI_Y_CHAM_DEM, None),
    'cham-dem-loi': ('Chấm thử đêm không chạy xong lúc %s.', 'Xem tệp cham-dem.log trong thư mục cham-dem (b265\\danh-gia) trên máy chủ để biết vì sao.', None),
    # Hai mã dưới nói về tiền: mien.la_muc_chi_phi bỏ chúng khỏi /api/state cho người chưa đăng nhập (chủ 01/01 22:11).
    'cham-dem-het-tran': ('Chấm thử đêm đã dùng hết 30 USD của cả đợt, nên dừng từ %s.', 'Muốn chấm tiếp thì anh Cường quyết định tăng trần. Chưa có lệnh thì máy không tự chạy lại.', None),
    'han-muc-api-sap-het': ('Tiền Claude API còn dưới 10 USD, từ %s.', 'Xem thẻ Hạn mức API ở màn Bàn Việc của anh Cường. Từ 3 USD trở xuống trợ lý ngừng gọi Claude.', None),
    'han-muc-api-het': ('Tiền Claude API còn dưới 3 USD, từ %s. Trợ lý đã ngừng gọi Claude.', 'Nạp thêm tiền ở trang Billing của Anthropic. Có tiền thì trợ lý tự chạy lại.', None),
}


def canh_ngoai_can_de_y(ban, now):
    """Mục Cần để ý mức cao từ tệp canh ngoài (B236): công cụ chạy ngoài máy chủ ghi mã của việc nó không tự xử được. Nội dung tệp là dữ liệu:
    chỉ nhận mã đã biết, chữ do máy chủ soạn. Mục không được ghi lại trong 24 giờ thì bỏ (công cụ tự gỡ mã khi việc đã ổn)."""
    muc = ban.get('muc') if isinstance(ban, dict) else None
    r = []
    for ma, (text, goi_y, da_chep) in _CANH_NGOAI.items():
        x = muc.get(ma) if isinstance(muc, dict) else None
        if not isinstance(x, dict) or not _la_gio(x.get('luc')) or not _la_gio(x.get('moi')) or not 0 <= now - x['moi'] <= 86400:
            continue
        try:
            luc = datetime.datetime.fromtimestamp(x['luc']).strftime('%H:%M %d/%m')
        except (OverflowError, OSError, ValueError):
            continue
        chep = da_chep and str(x.get('chi_tiet') or '').startswith('da chep')
        r.append({'muc': CAO, 'ma': 'canh-ngoai-' + ma, 'text': text % luc, 'goi_y': da_chep if chep else goi_y, 'do': None, 'nut': '', 'ai': ''})
    bs = _bao_sai_hom_nay(muc.get('zalo-bao-sai') if isinstance(muc, dict) else None, now)
    return r + ([bs] if bs else [])


def _bao_sai_hom_nay(x, now):
    """Tổng "sai rồi" trong ngày của trợ lý Zalo: trợ lý ghi số đếm, máy chủ soạn chữ. Chỉ nhận số nguyên không âm khớp nhau,
    lần ghi cuối cùng ngày với bây giờ. Còn câu chờ sửa thì mức vừa, đã sửa hết thì mức thấp."""
    so = x.get('so') if isinstance(x, dict) and _la_gio(x.get('moi')) else None
    if not isinstance(so, dict):
        return None
    dem = [so.get(k) for k in ('bao', 'da_sua', 'cho')]
    if not all(isinstance(v, int) and not isinstance(v, bool) and 0 <= v < 100000 for v in dem) or not dem[0] or dem[1] + dem[2] != dem[0]:
        return None
    try:
        if not 0 <= now - x['moi'] <= 86400 or datetime.datetime.fromtimestamp(x['moi']).date() != datetime.datetime.fromtimestamp(now).date():
            return None
    except (OverflowError, OSError, ValueError):
        return None
    bao, da, cho = dem
    goi_y = ('Câu còn chờ nằm trong tệp bao-sai.jsonl, thư mục zalo-ca-nhan trên máy chủ. Người sửa mã xem mỗi ngày.' if cho
             else 'Lỗi dữ liệu đã sửa ngay. Lịch sử sửa và hoàn tác nằm trong tệp anh-sua-tay.jsonl.')
    return {'muc': VUA if cho else THAP, 'ma': 'canh-ngoai-zalo-bao-sai', 'text': 'Hôm nay có %d lần báo "sai rồi" với trợ lý Zalo: đã sửa %d, còn chờ %d.' % (bao, da, cho),
            'goi_y': goi_y, 'do': None, 'nut': '', 'ai': ''}


# ---------- thẻ Hạn mức API (B265a-2) và màn Trợ lý Zalo của Bàn Việc (B265b): quy tắc thuần. Đọc tệp ở may_chu/han_muc_api.py, may_chu/tro_ly_zalo.py ----------
_VIEC_HAN_MUC = (('tro_ly', 'Trợ lý'), ('cham_dem', 'Chấm đêm'), ('doc_hop_dong', 'Đọc hợp đồng'), ('thu', 'Thử'), ('khac', 'Khác'))


def _gio_iso(s):
    """Giờ ISO (đuôi Z hay lệch múi) -> giây epoch; không đọc được thì None."""
    try:
        return int(datetime.datetime.fromisoformat(str(s).replace('Z', '+00:00')).timestamp())
    except (ValueError, OverflowError, OSError):
        return None


def han_muc_api_sach(j):
    """Thẻ Hạn mức API (B265a-2): chỉ số tiền và nhãn từ han-muc-api.json do công cụ chấm và trợ lý ghi (ngoài máy chủ).
    Không phải dict, thiếu số dư hay còn lại, hay số không hữu hạn thì {'mau': False, 'co': False}. Khoá lạ bị bỏ; mức lạ coi là 'ok'.
    Giờ là giây epoch. Không có khoá, token hay tên người trong tệp này.
    B265b thêm hom_nay_viec (tiền hôm nay theo việc) và het_han (ngày số dư hết hạn; tệp chưa ghi thì None)."""
    if not isinstance(j, dict):
        return {'mau': False, 'co': False}

    def tien(x, mac=None):
        return round(float(x), 2) if isinstance(x, (int, float)) and not isinstance(x, bool) and x == x and abs(x) < 1e9 else mac

    so_du, con_lai, da_dung, moc = tien(j.get('so_du_moc')), tien(j.get('con_lai')), tien(j.get('da_dung_tu_moc')), _gio_iso(j.get('gio_moc'))
    if None in (so_du, con_lai, da_dung, moc):
        return {'mau': False, 'co': False}
    nay = j.get('hom_nay') if isinstance(j.get('hom_nay'), dict) else {}
    nay_viec = nay.get('theo_viec') if isinstance(nay.get('theo_viec'), dict) else {}
    theo = j.get('theo_viec') if isinstance(j.get('theo_viec'), dict) else {}
    muc = j.get('muc') if j.get('muc') in ('ok', 'bao', 'ngung_het') else 'ok'
    ngay, het = tien(j.get('du_bao_het_sau_ngay')), j.get('het_han')
    # Khoá thử (B265a-1 31/12): sổ riêng, không trừ vào khoá vận hành. Thiếu hay sai thì None, trang chỉ hiện khoá vận hành.
    kt = j.get('khoa_thu') if isinstance(j.get('khoa_thu'), dict) else None
    kt_dung = tien(kt.get('da_dung')) if kt else None
    khoa_thu = None if kt_dung is None else {
        'so_du_dau': tien(kt.get('so_du_dau')), 'da_dung': kt_dung, 'con_lai': tien(kt.get('con_lai')), 'hom_nay': tien(kt.get('hom_nay'), 0),
        'so_loi_goi': kt['so_loi_goi'] if isinstance(kt.get('so_loi_goi'), int) and not isinstance(kt.get('so_loi_goi'), bool) and kt['so_loi_goi'] >= 0 else 0,
        'muc': kt.get('muc') if kt.get('muc') in ('ok', 'bao', 'ngung_het') else 'ok', 'bao_duoi': tien(kt.get('bao_duoi')), 'ngung_duoi': tien(kt.get('ngung_duoi'))}
    return {'mau': False, 'co': True, 'khoa_thu': khoa_thu, 'so_du_moc': so_du, 'gio_moc': moc, 'da_dung_tu_moc': da_dung, 'con_lai': con_lai,
            'chi_thang_luc_moc': tien(j.get('chi_thang_luc_moc'), 0), 'chi_thang': tien(j.get('chi_thang_uoc'), 0), 'muc': muc,
            'bao_duoi': tien(j.get('bao_duoi'), 10), 'ngung_duoi': tien(j.get('ngung_duoi'), 3), 'hom_nay': tien(nay.get('usd'), 0),
            'viec': [{'ten': ten, 'usd': tien(theo.get(k), 0)} for k, ten in _VIEC_HAN_MUC],
            'hom_nay_viec': [{'ten': ten, 'usd': tien(nay_viec.get(k), 0)} for k, ten in _VIEC_HAN_MUC],
            'toc_do_7_ngay': tien(j.get('toc_do_7_ngay'), 0), 'du_bao_het_sau_ngay': ngay if ngay is not None and ngay >= 0 else None,
            'het_han': int(het) if _la_gio(het) and 0 < het < 1e11 else _gio_iso(het) if isinstance(het, str) else None,
            'luc': _gio_iso(j.get('cap_nhat'))}


TLZ_TEN = 'tro-ly-zalo.json'     # tệp máy chủ ghi vào hộp thư của bàn người điều hành (GIAO-THUC mục 32)
TLZ_KHOA = (('chinh', 'Khoá chính chủ'), ('thu', 'Khoá thử'))
TLZ_LOI = {'du_lieu': 'Dữ liệu ghi sai', 'thieu_du_lieu': 'Kho thiếu dữ liệu', 'cach_hieu': 'Trợ lý hiểu sai câu hỏi'}
TLZ_LAM = {'mat': 'Cần quét mã QR bằng Zalo trên điện thoại của trợ lý.', 'tat': 'Cần chạy lại trợ lý trên máy của công ty.', '': 'Máy công ty chưa kiểm được trợ lý.'}
TLZ_CANH_CU = 300                # phần canh trợ lý chạy mỗi phút; bản ghi cũ hơn chừng này thì không kết luận gì
TLZ_DS = 60                      # số dòng mới nhất của mỗi danh sách gửi sang bàn
_VN = 7 * 3600                   # trợ lý tính ngày theo giờ Việt Nam, không theo giờ máy
_TLZ_DONG = re.compile(r'^(\d{4}-\d\d-\d\dT[\d:.]+Z)\s+(.*)$')
_TLZ_MUC = re.compile(r'^(?:anh|giay):[\w-]{1,24}$')


def _ngay_vn(t):
    return int((t + _VN) // 86400)


def tlz_che(s, dai=60):
    """Chữ máy chủ đưa sang màn Trợ lý Zalo: bỏ ký tự điều khiển, che chuỗi giống khoá API và dãy từ 9 chữ số (số điện thoại, số định danh;
    chỉ còn ba số cuối), rồi cắt ngắn. Ngày viết dd/mm/yyyy và số cân ngắn hơn nên còn nguyên."""
    s = re.sub(r'sk-[\w-]{8,}', '(khoá đã che)', re.sub(r'[\x00-\x1f\x7f]+', ' ', str(s)))
    return re.sub(r'\d(?:[ .-]?\d){8,}', lambda m: '••• ' + re.sub(r'\D', '', m.group(0))[-3:], s).strip()[:dai]


def tlz_khoa_hom_nay(dong, now):
    """Dòng sổ ai-chi-phi.jsonl (dict) -> [{ten, lan, usd}] của hôm nay theo giờ Việt Nam: khoá chính chủ rồi khoá thử.
    Cùng luật với sổ của trợ lý: dòng ước lượng (uoc), dòng thiếu giờ hay tiền không hữu hạn thì bỏ; khoá 'thu', 'test' là khoá thử,
    còn lại (kể cả dòng cũ không ghi khoá) là khoá chính chủ. Dòng có 'lan' là một dòng gộp nhiều lần gọi."""
    nay, ra = _ngay_vn(now), {'chinh': [0, 0.0], 'thu': [0, 0.0]}
    for d in dong:
        if not isinstance(d, dict) or d.get('uoc'):
            continue
        t, usd, lan = _gio_iso(d.get('t')), d.get('usd'), d.get('lan')
        if t is None or _ngay_vn(t) != nay or not _la_gio(usd) or usd != usd or abs(usd) >= 1e9:
            continue
        x = ra['thu' if d.get('khoa') in ('thu', 'test') else 'chinh']
        x[0] += lan if isinstance(lan, int) and not isinstance(lan, bool) and 0 < lan < 10 ** 7 else 1
        x[1] += usd
    return [{'ten': ten, 'lan': ra[k][0], 'usd': round(ra[k][1], 2)} for k, ten in TLZ_KHOA]


def tlz_tinh_trang(j, now):
    """trang-thai-dang-nhap.json của phần canh trợ lý -> {tt: nghe | mat | tat | '' (chưa rõ), tu (giây, 0: không rõ), kiem, lam}.
    Bản ghi thiếu, sai dạng hay cũ hơn TLZ_CANH_CU giây thì chưa rõ: không nói trợ lý đang nghe khi không ai vừa kiểm."""
    kiem = _gio_iso(j.get('kiem_luc')) if isinstance(j, dict) else None
    if kiem is None or abs(now - kiem) > TLZ_CANH_CU:
        return {'tt': '', 'tu': 0, 'kiem': kiem or 0, 'lam': TLZ_LAM['']}

    def tu(x):
        return int(x) if _la_gio(x) and 0 < x <= now else 0
    if j.get('dang_nghe') is True:
        return {'tt': 'nghe', 'tu': 0, 'kiem': kiem, 'lam': ''}
    if j.get('trang_thai') == 'KHONG_CHAY':
        return {'tt': 'tat', 'tu': tu(j.get('khong_chay_tu')), 'kiem': kiem, 'lam': TLZ_LAM['tat']}
    if j.get('dang_mat') is True:
        return {'tt': 'mat', 'tu': tu(j.get('mat_tu_giay')), 'kiem': kiem, 'lam': TLZ_LAM['mat']}
    return {'tt': '', 'tu': 0, 'kiem': kiem, 'lam': TLZ_LAM['']}


def tlz_sap(moc, dong, now):
    """Những lần máy công ty sập và trợ lý tắt bao lâu -> [{luc, phut}] mới nhất trước.
    moc: đầu ra tlz_su_kien, [(mốc giây máy bật lại, giây Windows ghi là máy còn chạy lần cuối hay None)] của các sự kiện 41 và 6008 (hai sự kiện
    của một lần cách nhau vài giây, gộp trong 10 phút). dong: các dòng nhat-ky.log của trợ lý.
    Trợ lý tắt từ lúc muộn nhất còn biết chắc máy chạy trước lần sập (dòng nhật ký cuối của trợ lý, dấu của Windows, lúc máy bật lại sau lần sập
    trước) tới mốc DANG_NGHE đầu tiên sau khi máy bật lại. Chưa nghe lại mà máy đã sập tiếp thì tới lần sập đó, chưa có gì thì tới bây giờ:
    hai lần sập không tính chung phút nào. Máy sập sau lúc biết chắc ấy một quãng, nên số phút dài hơn thật nhiều nhất một quãng giữa hai dấu
    của Windows. Nhật ký không còn dòng nào trước lần sập (nhật ký không phủ tới đó) thì không ghi phut."""
    gio = []
    for d in dong:
        m = _TLZ_DONG.match(d)
        t = _gio_iso(m.group(1)) if m else None
        if t is not None:
            gio.append((t, m.group(2).startswith('DANG_NGHE')))
    lan = []      # từng lần sập, cũ trước: [mốc máy bật lại, lúc muộn nhất Windows cho biết máy còn chạy trước đó (0: không biết)]
    for b, song in sorted(moc, key=lambda x: x[0]):
        if not lan or b - lan[-1][0] >= 600:
            lan.append([b, lan[-1][0] if lan else 0])      # máy còn chạy lúc nó bật lại sau lần sập trước
        if song is not None and lan[-1][1] < song < lan[-1][0]:
            lan[-1][1] = song
    tat = []      # lúc trợ lý bắt đầu tắt ở mỗi lần; None: nhật ký của trợ lý không phủ tới lần đó
    for b, song in lan:
        truoc = [t for t, _ in gio if t < b]
        tat.append(max(truoc + [song]) if truoc else None)
    ra = []
    for i, (b, _) in enumerate(lan):
        if tat[i] is None:
            ra.append({'luc': int(b)})
            continue
        het = min([t for t, nghe in gio if nghe and t >= b] + [now] + tat[i + 1:i + 2])
        ra.append({'luc': int(tat[i]), 'phut': max(0, round((het - tat[i]) / 60))})
    return ra[::-1]


def _tlz_dk(dk):
    """Điều kiện trợ lý đã tách từ một câu hỏi (dk của một dòng nghi-sot.jsonl) -> vài chuỗi ngắn đã che: nơi, loại, ngày, số.
    Chữ người hỏi gõ cho tên nơi (go) chỉ lấy khi không khớp được xã nào; không có trường nào là nguyên văn câu hỏi."""
    if not isinstance(dk, dict):
        return []

    def chu(k):
        return tlz_che(dk[k], 40) if isinstance(dk.get(k), str) else ''

    def ds(k):
        return ', '.join(x for x in (tlz_che(v, 24) for v in dk[k][:4] if isinstance(v, (str, int)) and not isinstance(v, bool)) if x) if isinstance(dk.get(k), list) else ''
    ngay = re.fullmatch(r'(\d{4})-(\d\d)-(\d\d)', dk['ngay']) if isinstance(dk.get('ngay'), str) else None
    ra = [chu('xa') or (chu('go') and 'nơi gõ “%s”' % chu('go')), chu('ap'), ds('loai') and 'loại ' + ds('loai'),
          ngay and 'ngày %s/%s/%s' % ngay.group(3, 2, 1), ds('so') and 'số ' + ds('so')]
    return [x for x in ra if x]


def tlz_chat_luong(nghi_sot, bao_sai, sap, now):
    """Thẻ Chất lượng trợ lý -> {ngay, tuan}; mỗi kỳ {so, cau, loi, sap} (ngay: từ 0 giờ hôm nay giờ Việt Nam; tuan: 7 ngày qua).
    nghi_sot: dòng nghi-sot.jsonl; bao_sai: dòng bao-sai.jsonl; sap: đầu ra tlz_sap. Mỗi cái là None khi không có nguồn: trợ lý chưa tạo sổ đó,
    hay không đọc được sổ sự kiện Windows.
    Chỉ có số đo được: nguồn nào là None thì số đếm lấy từ nguồn đó vắng, không ghi 0 (nghi_sot; sai_roi, loi_mo, loi_sua; may_sap, phut_tat).
    Có lần sập không rõ số phút thì phut_tat cũng vắng. Trợ lý chưa ghi từng câu trả lời nên không có cau_hoi, tra_dung, chua_co.
    loi_mo là mọi lần báo sai chưa sửa xong, kể cả báo từ trước kỳ; loi_sua là số lần sửa xong trong kỳ.
    Danh sách chỉ mang điều kiện đã tách, loại lỗi, mã mục và giờ. uid, tên người, câu hỏi, câu trả lời, đáp án trong hai sổ không được đọc ra;
    mã một lần báo sai là phần giờ của id, bỏ bốn số cuối uid."""
    cau, bs = [], {}
    for d in nghi_sot or ():
        t = _gio_iso(d.get('luc')) if isinstance(d, dict) else None
        if t is None:
            continue
        ma = [m for m in d['ma'] if isinstance(m, str) and _TLZ_MUC.match(m)] if isinstance(d.get('ma'), list) else []
        them = max(len(ma), d['so_ung_vien'] if isinstance(d.get('so_ung_vien'), int) and not isinstance(d.get('so_ung_vien'), bool) else 0) - 5
        cau.append({'luc': t, 'kq': 'nghi_sot', 'dk': _tlz_dk(d.get('dk')), 'ma': ', '.join(ma[:5]) + (' và %d mục nữa' % them if them > 0 else '')})
    for d in bao_sai or ():
        if not isinstance(d, dict) or not isinstance(d.get('id'), str):
            continue
        t = _gio_iso(d.get('luc'))
        if d.get('loai') == 'bao_sai' and t is not None:
            bs[d['id']] = {'mo': t, 'loai': '', 'sua': t if d.get('trang_thai') == 'da_sua' else 0}
        elif d.get('loai') == 'dap_an' and d['id'] in bs:
            x = bs[d['id']]
            if isinstance(d.get('loai_loi'), str) and d['loai_loi'] in TLZ_LOI:
                x['loai'] = d['loai_loi']
            if d.get('trang_thai'):
                x['sua'] = (t or x['mo']) if d['trang_thai'] == 'da_sua' else 0
    loi = []
    for i, x in bs.items():
        m = re.fullmatch(r'(\d{10,16})-\w{1,12}', i)
        loi.append({'ma': m.group(1) if m else tlz_che(i, 24), 'dk': [TLZ_LOI.get(x['loai'], 'Chưa phân loại')], 'mo': x['mo'], 'sua': x['sua']})
    loi.sort(key=lambda r: -r['mo'])
    cau = sorted(cau + [{'luc': r['mo'], 'kq': 'sai_roi', 'dk': r['dk'], 'ma': r['ma']} for r in loi], key=lambda r: -r['luc'])

    def ky(tu):
        c = [r for r in cau if r['luc'] >= tu]
        so = {}
        if nghi_sot is not None:
            so['nghi_sot'] = sum(r['kq'] == 'nghi_sot' for r in c)
        if bao_sai is not None:
            so.update(sai_roi=sum(r['kq'] == 'sai_roi' for r in c), loi_mo=sum(not r['sua'] for r in loi), loi_sua=sum(r['sua'] >= tu for r in loi if r['sua']))
        ra = {'so': so, 'cau': c[:TLZ_DS], 'loi': [r for r in loi if not r['sua'] or r['sua'] >= tu][:TLZ_DS]}
        if sap is not None:
            s = [x for x in sap if x['luc'] >= tu]
            so['may_sap'] = len(s)
            if all('phut' in x for x in s):      # có lần không rõ số phút thì không có tổng: không cộng thiếu
                so['phut_tat'] = sum(x['phut'] for x in s)
            ra['sap'] = s[:TLZ_DS]
        return ra
    return {'ngay': ky(_ngay_vn(now) * 86400 - _VN), 'tuan': ky(now - 7 * 86400)}


def phuc_hoi_sach(ph):
    """Khoá phuc_hoi cho /api/state: chỉ các trường của contracts/dau-chay.md, đúng kiểu (Codex gói 1 mục 12). Khoá lạ, dữ liệu lồng bị bỏ;
    sai kiểu thì None, rỗng hay 0. Không phải dict thì None."""
    if not isinstance(ph, dict):
        return None

    def gio(x):
        return x if _la_gio(x) else None

    def dem(x):
        return x if isinstance(x, int) and not isinstance(x, bool) and x >= 0 else 0

    def ten(v):
        return [x[:200] for x in _ds_chu(v)][:50]
    bak = ph.get('lay_bak') if isinstance(ph.get('lay_bak'), list) else []
    r = {'v': 1, 'luc': gio(ph.get('luc')), 'nhip_cuoi': gio(ph.get('nhip_cuoi')), 'giay': gio(ph.get('giay')), 'giay_san_sang': gio(ph.get('giay_san_sang')),
         'luc_bao': gio(ph.get('luc_bao')), 'dang': ph.get('dang') is True, 'tam_don': dem(ph.get('tam_don')), 'loi': dem(ph.get('loi')),
         'cho_tam': ph.get('cho_tam') if isinstance(ph.get('cho_tam'), bool) else None, 'chua_lay_lai': ten(ph.get('chua_lay_lai')),
         'nap_loi': ten(ph.get('nap_loi')),
         'lay_bak': [{'tep': x['tep'][:200], 'bak_luc': gio(x.get('bak_luc'))} for x in bak if isinstance(x, dict) and isinstance(x.get('tep'), str)][:50]}
    for k, ds in _PH_CHU.items():
        r[k] = ph.get(k) if ph.get(k) in ds else None
    return r


def phuc_hoi_can_de_y(kq, now):
    """Mục Cần để ý của lần khởi động có phục hồi gần nhất, cùng hình dạng can_de_y: [] khi không có, quá 24 giờ, hay không rõ lần trước mà
    không sửa gì; mức vừa, mức cao khi còn sổ chưa lấy lại được hay một bước nạp đã hỏng (FR-038).
    24 giờ xét theo giờ mới hơn trong lúc khởi động (luc) và lần báo lúc đang chạy gần nhất (luc_bao): máy chủ đã chạy quá 24 giờ mà một sổ
    hỏng lúc đang chạy thì mục chỉ nói phần lúc đang chạy, không nhắc lại tắt không sạch hay bước nạp của lần khởi động cũ (FR-037)."""
    if not isinstance(kq, dict):
        return []
    luc, bao = kq.get('luc'), kq.get('luc_bao')
    moc = max([t for t in (luc, bao) if _la_gio(t)], default=None)
    if moc is None or now - moc > 86400:
        return []
    if not _la_gio(luc) or now - luc > 86400:
        chua = _ds_chu(kq.get('chua_lay_lai'))
        if not (kq.get('lay_bak') or chua):
            return []
        s = 'Lúc đang chạy (%s), máy chủ gặp sổ hỏng.' % _gio_ngan(bao)
        if kq.get('lay_bak'):
            s += ' Đã tự phục hồi: %s.' % _cau_bak(kq['lay_bak'])
        if chua:
            s += ' Chưa lấy lại được: %s.' % ', '.join(chua)
        qd = _quyet_dinh(kq)
        s += _cau_quyet_dinh(qd)
        goi_y = _goi_y_so_tay(kq, _GOI_Y_HONG if chua else 'Không cần làm gì.')
        return [{'muc': CAO if chua or qd else VUA, 'ma': 'phuc-hoi', 'text': s, 'goi_y': _goi_y_quyet_dinh(qd, goi_y), 'do': None, 'nut': '',
                 'ai': ''}]
    chua, nap = _ds_chu(kq.get('chua_lay_lai')), _ds_chu(kq.get('nap_loi'))
    thieu_cho = kq.get('cho_tam') is False
    if kq.get('truoc') != 'khong-sach' and not (kq.get('lay_bak') or chua or nap or thieu_cho):   # sau tắt sạch: dọn tạm, lỗi lẻ chỉ ở server.log (SC-003)
        return []
    if chua:
        goi_y = _GOI_Y_HONG
    elif nap:
        goi_y = 'Xem server.log; máy chủ vẫn chạy với dữ liệu mặc định cho phần đó.'
    elif thieu_cho:
        goi_y = 'Xem server.log: bỏ tệp chiếm tên _DAU-NAO\\.dang-ghi hay mở quyền ghi thư mục _DAU-NAO, rồi khởi động lại máy chủ.'
    else:
        goi_y = 'Không cần làm gì.'
    goi_y = _goi_y_so_tay(kq, goi_y)
    qd = _quyet_dinh(kq)
    return [{'muc': CAO if chua or nap or thieu_cho or qd else VUA, 'ma': 'phuc-hoi', 'text': phuc_hoi_cau(kq), 'goi_y': _goi_y_quyet_dinh(qd, goi_y),
             'do': None, 'nut': '', 'ai': ''}]


# ---------- luồng sự kiện bàn ⇄ máy chủ (B44, cho hình động B45) ----------
SKT_LOAI = ('tram-gui', 'host-gui')
SKT_VIEC = ('hoi', 'tim', 'drive', 'phan-hoi', 'ky-nang', 'giao-viec', 'tra-loi', 'tin-nhan')
SKT_NHAN = 80


def su_kien_tram(loai, ban, viec, nhan, luc):
    """Một sự kiện của /api/su-kien-tram: {loai, ban, viec, nhan, luc}, hoặc None khi loại hay việc không nằm trong danh mục.
    nhan là câu ngắn máy chủ tự soạn (một dòng, tối đa 80 ký tự): không bao giờ đưa nội dung file hay nguyên câu hỏi vào đây."""
    if loai not in SKT_LOAI or viec not in SKT_VIEC or not isinstance(ban, str) or not ban.strip():
        return None
    return {'loai': loai, 'ban': ban.strip()[:40], 'viec': viec, 'nhan': ' '.join(str(nhan or '').split())[:SKT_NHAN], 'luc': int(luc)}


# ---------- Syncthing chỉ chở tin nhắn (B49) ----------
# .stignore danh sách trắng ở gốc thư mục mỗi bàn, cả máy chủ lẫn Bàn Việc (tram/may_cai.py STIGNORE giữ bản chép, kiểm thử giữ khớp).
# Mẫu đầu tiên khớp thì thắng: chỉ .json, .md trong _hop-thu được đồng bộ, thêm gói cập nhật máy chủ đặt (hop_thu.dat_ban_moi: cap-nhat\Tram.exe,
# phiếu phien-ban.json đã khớp **.json); kenh.json (thẻ máy của kênh LAN) ở lại máy bàn; còn lại bỏ qua hết.
STIGNORE_BAN = ('// Bàn Việc tự ghi (B49), đừng sửa: thư mục này chỉ đồng bộ tin nhắn hệ thống. File của bạn đi qua Google Drive.\n'
                '/_hop-thu/kenh.json\n'
                '!/_hop-thu/cap-nhat/Tram.exe\n'
                '!/_hop-thu/video/*.mp4\n'
                '!/_hop-thu/**.json\n'
                '!/_hop-thu/**.md\n'
                '*\n')

# B236: Syncthing của máy chủ chết (không trả lời) hay mất nối (có máy đã ghép mà không nối được máy nào) liên tục quá ST_XAU giây thì báo.
ST_XAU = 900


def syncthing_do_moi(truoc, do, now):
    """Trạng thái canh Syncthing sau một số đo (syncthing_tai_cho.do: None là chết). Lúc bắt đầu xấu giữ qua các lượt xấu, kể cả khi đổi loại."""
    xau = do is None or bool(do.get('co_may')) and do.get('noi') == 0
    if not xau:
        return {'xau_tu': None, 'loai': '', 'luot': 0, 'luc': now}
    t = truoc if isinstance(truoc, dict) else {}
    return {'xau_tu': t.get('xau_tu') or now, 'loai': 'chet' if do is None else 'mat-noi', 'luot': (t.get('luot') or 0) + 1, 'luc': now}


def syncthing_can_de_y(tt, now):
    """Mục Cần để ý khi Syncthing xấu quá ST_XAU giây và đã đo xấu từ hai lượt (máy chủ mới chạy không báo oan)."""
    if not isinstance(tt, dict) or not tt.get('xau_tu') or (tt.get('luot') or 0) < 2 or now - tt['xau_tu'] <= ST_XAU:
        return []
    tu = _gio_ngan(tt['xau_tu'])
    if tt.get('loai') == 'chet':
        text, goi_y = 'Syncthing trên máy chủ không chạy từ %s.' % tu, 'Tin nhắn với các bàn đang dừng. Mở lại Syncthing trên máy chủ, hay khởi động lại máy.'
    else:
        t = datetime.datetime.fromtimestamp(now)
        if not (t.weekday() < 6 and 7 <= t.hour < 18):   # ngoài giờ làm các bàn tắt máy: không nối được máy nào là chuyện thường (như ban-viec-im)
            return []
        text, goi_y = 'Syncthing trên máy chủ không nối được máy nào từ %s.' % tu, 'Kiểm mạng của máy chủ. Mạng vẫn tốt thì mở lại Syncthing trên máy chủ.'
    return [{'muc': VUA, 'ma': 'syncthing', 'text': text, 'goi_y': goi_y, 'do': None, 'nut': '', 'ai': ''}]


# ---------- kênh bàn qua mạng nội bộ (B44): quy tắc thuần, máy chủ dùng; Bàn Việc giữ bản chép riêng trong tram/kenh.py ----------
KENH_CONG = 8770                 # cổng riêng của kênh bàn; 8765 điều hành (không bao giờ mở ra mạng), 8766-8768 trang Bàn Việc trên máy
KENH_PHIEN = 900                 # giây sống của một phiên bàn
KENH_TOC = (240, 60)             # mỗi địa chỉ: tối đa 240 yêu cầu mỗi 60 giây
KENH_SAI = (5, 300)              # mỗi địa chỉ: tối đa 5 lần vào sai mỗi 300 giây
KENH_GOC = ('hop', 'chung', 'nhan')      # hộp thư của bàn; Chung\Claude; Tai-lieu-nhan của bàn
KENH_HOP_H = ('viec-moi', 'huy', 'ban-nay.json', 'tai-khoan', 'cap-nhat', 'video', 'gop-y-tra', 'ngan-hang', 'quy-trinh', 'duyet.json', 'duyet-tra',
              'an-giang-tt.json', 'tra', 'sep-day.json', 'giao-ds.json', 'giao-ql.json', 'tin-nhan.json', 'kn-ds.json', 'kn-muc', 'xin-tl.json', 'theo-doi.json', 'tro-ly-zalo.json')                 # trong hộp thư: máy chủ ghi, bàn nhận
KENH_HOP_B = ('dang-lam', 'viec-xong', 'trang-thai', 'may-nay.json', 'mat-khau', 'gop-y', 'giai-trinh', 'duyet-gui', 'an-giang', 'xin', 'bo-file', 'sep-day', 'giao-hoi', 'kn-hoi',
              'tin-gui', 'tim', 'xin-tl-gui', 'keo-ngay')   # bàn ghi
KENH_HOP_HAI = ('viec-moi',)     # của máy chủ, nhưng bàn được trả việc về đây (tram.tra_lai)
KENH_HOP_BO = ('viec-moi', 'tra')   # bàn dùng xong (nhận việc, đọc câu trả lời) thì báo, máy chủ bỏ bản của mình
KENH_TEP_B = 512 * 1024          # tệp bàn gửi lên tối đa (chỉ .json, .md)
_TEN_CAM = {'CON', 'PRN', 'AUX', 'NUL'} | {'COM%d' % i for i in range(1, 10)} | {'LPT%d' % i for i in range(1, 10)}
_DAI_NOI_BO = []


def ip_noi_bo(ip):
    """Địa chỉ trong mạng nội bộ (10/8, 172.16/12, 192.168/16) hay chính máy này. Kênh bàn từ chối mọi địa chỉ khác."""
    import ipaddress
    if not _DAI_NOI_BO:
        _DAI_NOI_BO.extend(ipaddress.ip_network(x) for x in ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16'))
    try:
        a = ipaddress.ip_address(str(ip).split('%')[0])
    except ValueError:
        return False
    if a.version == 6 and a.ipv4_mapped:
        a = a.ipv4_mapped
    return a.is_loopback or (a.version == 4 and any(a in n for n in _DAI_NOI_BO))


def cho_qua(so, khoa, now, toi_da, cua_so):
    """Giới hạn tần suất kiểu cửa sổ trượt. so: dict khoá -> mốc gần đây (sửa tại chỗ). True: còn được, đã tính lần này."""
    ds = [t for t in so.get(khoa, ()) if now - t < cua_so]
    if len(ds) >= toi_da:
        so[khoa] = ds
        return False
    so[khoa] = ds + [now]
    return True


def _phan_ok(p):
    return (isinstance(p, str) and 0 < len(p) <= 120 and p == p.strip() and not p.startswith(('.', '~$')) and not p.endswith('.')
            and not any(c in p for c in '\\/:*?"<>|') and all(ord(c) >= 32 for c in p) and p.split('.')[0].upper() not in _TEN_CAM)


def kenh_duong(goc, duong, ben):
    """Đường dẫn tương đối (nối bằng '/') có hợp lệ cho gốc và bên ghi không ('H' máy chủ, 'B' bàn). Trả danh sách phần, hoặc None.
    Bàn chỉ được ghi trong hộp thư, đúng các mục của bàn (và trả việc về viec-moi), chỉ tệp .json hay .md."""
    if goc not in KENH_GOC or not isinstance(duong, str) or len(duong) > 400:
        return None
    ps = duong.split('/')
    if not 1 <= len(ps) <= 8 or not all(_phan_ok(p) for p in ps):
        return None
    if goc != 'hop':
        return ps if ben == 'H' else None
    if len(ps) > 4:
        return None
    if ben == 'H':
        return ps if ps[0] in KENH_HOP_H else None
    if ps[0] not in KENH_HOP_B + KENH_HOP_HAI or not ps[-1].lower().endswith(('.json', '.md')):
        return None
    return ps


def kenh_gui_len(may_chu, ban):
    """Bàn gửi bản kê các tệp bàn ghi {đường: sha}; máy chủ có {đường: sha} trong các mục của bàn. Trả (cần gửi, máy chủ bỏ).
    Việc trả về viec-moi không bao giờ bị bỏ theo bản kê (bàn báo riêng theo KENH_HOP_BO), để không xoá việc máy chủ vừa giao."""
    can = sorted(d for d, s in ban.items() if may_chu.get(d) != s)
    bo = sorted(d for d in may_chu if d not in ban and d.split('/')[0] in KENH_HOP_B)
    return can, bo


def cung_nguoi(gt):
    """B63: khoá cung_nguoi của cau-hinh.json = {"<bàn phụ>": "<bàn chính>"}: một người dùng hai máy. Trả {phụ: chính} đã lọc: tên đúng
    luật TEN_BAN, phụ khác chính, chính không phải phụ của bàn khác (không nối chuỗi),
    bỏ dòng sai. Bàn phụ dùng chung thư mục Drive, danh sách file, hàng chờ duyệt và Gmail của bàn chính."""
    if not isinstance(gt, dict):
        return {}
    ra = {}
    for p, c in list(gt.items())[:50]:
        if not (isinstance(p, str) and isinstance(c, str)):
            continue
        p, c = p.strip(), c.strip()
        if p == c or not all(TEN_BAN.fullmatch(x) for x in (p, c)):
            continue
        ra[p] = c
    return {p: c for p, c in ra.items() if c not in ra}


def nhom_nguoi(ban, cn):
    """Các bàn của cùng một người với `ban` (gồm chính nó) theo bảng {phụ: chính} của cung_nguoi."""
    chinh = cn.get(ban, ban)
    return {chinh, ban} | {p for p, c in cn.items() if c == chinh}


# B72: mức sổ mục lục đã đo thử bằng cong-cu/thu-tai-kho.py (số đo ở docs/SUC-CHIU-TAI-KHO.md). Vượt thì trang báo: quá mức này chưa ai đo.
SO_NGUONG = {'tong': 100000, 'so_mb': 150, 'tre': 600}     # số tài liệu; cỡ tệp sổ (MB); giây một file mới chờ tới lúc tìm được


def so_qua_nguong(tl):
    """Những số của sổ mục lục đã vượt mức đã đo, theo thứ tự của SO_NGUONG. Số chưa đo được (thiếu, None) thì không tính."""
    return [k for k, n in SO_NGUONG.items() if (tl.get(k) or 0) > n]


# ---------- B85: bảng sức khoẻ Host (màn Sức khoẻ của trang điều hành) ----------
LOI_CLAUDE = {   # loại lỗi khi máy chủ gọi Claude -> lời cho người điều hành
    'qua-gio': 'Claude trả lời quá lâu nên máy chủ dừng lượt đó',
    'het-luot': 'gói Claude của máy chủ đã chạm giới hạn dùng',
    'dang-nhap': 'phiên đăng nhập Claude trên máy chủ hết hạn hay chưa đăng nhập',
    'mang': 'máy chủ không nối được tới Claude (mạng)',
    'khong-chay': 'không chạy được Claude trên máy chủ',
    'khac': 'Claude dừng giữa chừng',
}
_LOI_MAU = (('qua-gio', re.compile(r'quá lâu|nghĩ quá|quá \d+ phút', re.I)),
            ('het-luot', re.compile(r'usage limit|rate.?limit|limit reached|quota|\b429\b', re.I)),
            ('dang-nhap', re.compile(r'log ?in|auth|oauth|token|credential|api key|\b40[13]\b|unauthori|đăng nhập', re.I)),
            ('mang', re.compile(r'network|econn|enotfound|eai_again|connection|socket|dns|timed? ?out|offline|mạng', re.I)),
            ('khong-chay', re.compile(r'không chạy được|không tìm thấy claude', re.I)))
GIAN_GOI = (0, 0, 0, 900, 3600)   # B85: hỏng liền 0, 1, 2 lần: gọi theo nhịp thường (5 phút); 3 lần: chờ 15 phút; từ 4 lần: chờ 60 phút


def loai_loi_claude(chu):
    """Lời báo lỗi khi gọi Claude -> một mã trong LOI_CLAUDE. Không lưu nguyên văn lời báo."""
    for ma, m in _LOI_MAU:
        if m.search(chu or ''):
            return ma
    return 'khac'


def gian_goi_lai(lien_hong):
    """Giây phải chờ từ lần hỏng gần nhất tới lượt gọi Claude tự động kế tiếp."""
    return GIAN_GOI[min(max(0, int(lien_hong)), len(GIAN_GOI) - 1)]


def _cua_so(w):
    """Một cửa sổ giới hạn trong rate_limit_info -> {'pt': % đã dùng, 'reset': lúc làm mới, 'tt': trạng thái}; sai dạng thì None."""
    if not isinstance(w, dict):
        return None
    u, r = w.get('utilization'), w.get('resetsAt')
    ra = {'reset': int(r) if type(r) in (int, float) else 0, 'tt': str(w.get('status') or '')[:20]}
    if type(u) in (int, float):
        ra['pt'] = round(u * 100 if u <= 1.5 else u, 1)   # shortcut: Claude Code ghi phần (0-1); số lớn hơn 1,5 coi là đã ra %, đổi khi Claude Code ghi rõ thang
    return ra


def doc_gioi_han(info):
    """rate_limit_info của Claude Code (sự kiện rate_limit_event, đọc từ đầu trả lời của chính lượt gọi) -> {'five_hour': ..., 'seven_day': ...}.
    Cửa sổ nào lượt đó không kèm thì không có khoá đó (trang ghi chưa đọc được %)."""
    ra = {}
    if not isinstance(info, dict):
        return ra
    for k, w in (info.get('unifiedWindows') or {}).items() if isinstance(info.get('unifiedWindows'), dict) else ():
        if k in ('five_hour', 'seven_day') and _cua_so(w):
            ra[k] = _cua_so(w)
    k = info.get('rateLimitType')
    if k in ('five_hour', 'seven_day') and k not in ra and _cua_so(info):
        ra[k] = _cua_so(info)
    return ra


def doc_sj(chu):
    """Đầu ra 'claude -p --output-format stream-json --verbose' -> (chữ trả lời, thông tin). Thông tin: 'loi' (lời báo khi Claude tự báo hỏng),
    'gioi_han' (doc_gioi_han), 'het_han' (lúc phiên đăng nhập hết hạn, chữ ISO), 'nguon_khoa' (apiKeySource: Claude Code đăng nhập bằng gì).
    Không dòng nào là JSON (Claude Code cũ in chữ thường) thì chữ trả lời là nguyên đầu ra."""
    tt, ra, co = {}, None, False
    for d in (chu or '').splitlines():
        if not d.startswith('{'):
            continue
        try:
            j = json.loads(d)
        except ValueError:
            continue
        if not isinstance(j, dict):
            continue
        co = True
        k = j.get('type')
        if k == 'system' and j.get('subtype') == 'init' and isinstance(j.get('apiKeySource'), str):
            tt['nguon_khoa'] = j['apiKeySource'][:40]
        elif k == 'rate_limit_event':
            tt['gioi_han'] = dict(tt.get('gioi_han') or {}, **doc_gioi_han(j.get('rate_limit_info')))
        elif k == 'result':
            ra = j.get('result') if isinstance(j.get('result'), str) else ''
            if j.get('is_error'):
                tt['loi'] = (ra or str(j.get('subtype') or ''))[:300]
            if isinstance(j.get('credential_expires_at'), str):
                tt['het_han'] = j['credential_expires_at'][:40]
    return (ra if ra is not None else ('' if co else (chu or ''))), tt


def gop_gioi_han(cu, moi, now):
    """Gộp % vừa đọc vào bản đã lưu, từng cửa sổ một, kèm lúc đọc ('luc'): lượt chỉ kèm cửa sổ tuần thì giữ số 5 giờ cũ cùng lúc đọc của nó."""
    ra = {k: dict(v) for k, v in (cu or {}).items() if k in ('five_hour', 'seven_day') and isinstance(v, dict)}
    for k, v in (moi or {}).items():
        ra[k] = dict(v, luc=int(now))
    return ra


def thong_ke_luot(dong, now, hom_nay):
    """Các dòng của claude-host-luot.jsonl -> {'hom_nay': ..., 'tuan': ...}, mỗi phần: tong, ok, hong, chu_vao, chu_ra, viec {việc: [được, hỏng]}.
    Hôm nay theo ngày ghi trong dòng (hom_nay: YYYY-MM-DD); tuần là 7 ngày tính tới now."""
    def rong():
        return {'tong': 0, 'ok': 0, 'hong': 0, 'chu_vao': 0, 'chu_ra': 0, 'viec': {}}
    ra = {'hom_nay': rong(), 'tuan': rong()}
    for d in dong:
        if not isinstance(d, dict) or type(d.get('luc')) not in (int, float):
            continue
        for k, vao in (('hom_nay', d.get('ngay') == hom_nay), ('tuan', d['luc'] >= now - 7 * 86400)):
            if not vao:
                continue
            x, ok = ra[k], bool(d.get('ok'))
            x['tong'] += 1
            x['ok' if ok else 'hong'] += 1
            x['chu_vao'] += int(d.get('chu_vao') or 0)
            x['chu_ra'] += int(d.get('chu_ra') or 0)
            v = x['viec'].setdefault(str(d.get('viec') or 'khac')[:30], [0, 0])
            v[0 if ok else 1] += 1
    return ra


def gpu_pt(ds):
    """Bộ đếm GPU Engine(*engtype_3D): [(tên phiên bản, %)] -> % GPU như Task Manager: cộng các tiến trình trên cùng một engine, lấy engine bận nhất.
    Không có số nào thì None."""
    eng = {}
    for ten, v in ds:
        k = ten.split('_luid_', 1)[-1]
        eng[k] = eng.get(k, 0.0) + v
    return round(min(100.0, max(eng.values())), 1) if eng else None


_SU_KIEN = re.compile(r"<Event[ >].*?</Event>", re.S)
_GIO_SK = re.compile(r"SystemTime=['\"](\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)")


def su_kien_xml(chu, can=''):
    """Đầu ra 'wevtutil qe ... /f:xml' -> các mốc giây (UTC) của sự kiện; can: chỉ lấy sự kiện có chữ này (ví dụ pythonw.exe)."""
    ra = []
    for e in _SU_KIEN.findall(chu or ''):
        m = _GIO_SK.search(e)
        if m and (not can or can.lower() in e.lower()):
            ra.append(datetime.datetime.strptime(m.group(1), '%Y-%m-%dT%H:%M:%S').replace(tzinfo=datetime.timezone.utc).timestamp())
    return sorted(ra)


_BIN_SK = re.compile(r'<Binary>([0-9A-Fa-f]{64})')


def tlz_su_kien(chu):
    """Đầu ra 'wevtutil qe ... /f:xml' của các sự kiện 41 và 6008 -> [(mốc giây máy bật lại, giây Windows ghi là máy còn chạy lần cuối hay None)].
    Sự kiện 6008 mang trong <Binary> hai giờ dạng SYSTEMTIME, mỗi giờ tám số 16 bit byte thấp trước (năm, tháng, thứ, ngày, giờ, phút, giây,
    mili giây): giờ máy rồi giờ UTC của dấu "còn chạy" Windows ghi lần cuối trước khi máy tắt không sạch. Hàm lấy giờ UTC. Sự kiện 41 không có
    dữ liệu này; dữ liệu thiếu hay không phải một giờ hợp lệ thì None."""
    ra = []
    for e in _SU_KIEN.findall(chu or ''):
        m, h = _GIO_SK.search(e), _BIN_SK.search(e)
        if not m:
            continue
        song = None
        if h:
            w = [int(h.group(1)[i + 2:i + 4] + h.group(1)[i:i + 2], 16) for i in range(32, 64, 4)]
            try:
                song = datetime.datetime(w[0], w[1], w[3], w[4], w[5], w[6], tzinfo=datetime.timezone.utc).timestamp()
            except ValueError:
                pass
        ra.append((datetime.datetime.strptime(m.group(1), '%Y-%m-%dT%H:%M:%S').replace(tzinfo=datetime.timezone.utc).timestamp(), song))
    return ra


def canh_bat_lai(dong):
    """Các dòng canh-gac.log -> các mốc giây (giờ máy) lính canh phải bật lại hay dừng rồi bật lại máy chủ."""
    ra = []
    for d in dong:
        if 'khoi dong lai' not in d:
            continue
        try:
            ra.append(datetime.datetime.strptime(d[:19], '%Y-%m-%d %H:%M:%S').timestamp())
        except ValueError:
            pass
    return sorted(ra)


def dem_moc(ds, now):
    """Mốc giây -> {'ngay': số trong 24 giờ, 'tuan': số trong 7 ngày, 'cuoi': mốc gần nhất hay None}."""
    return {'ngay': sum(1 for t in ds if t >= now - 86400), 'tuan': sum(1 for t in ds if t >= now - 7 * 86400), 'cuoi': max(ds) if ds else None}


def ci_tom(runs, jobs):
    """gh run list (mới trước) và jobs của lượt xong gần nhất -> {'tt': 'chay-duoc' | 'khong-chay' | 'hong' | 'chua-co', 'luc', 'nhanh'}.
    'khong-chay': lượt hỏng mà job không chạy bước nào (GitHub không cấp máy: hết phút, chưa trả tiền) nên đang kiểm trên máy host."""
    xong = [r for r in runs or [] if isinstance(r, dict) and r.get('status') == 'completed']
    if not xong:
        return {'tt': 'chua-co', 'luc': '', 'nhanh': ''}
    r = xong[0]
    if r.get('conclusion') == 'success':
        tt = 'chay-duoc'
    elif jobs and all(isinstance(j, dict) and not j.get('steps') for j in jobs):
        tt = 'khong-chay'
    else:
        tt = 'hong'
    return {'tt': tt, 'luc': str(r.get('createdAt') or '')[:20], 'nhanh': str(r.get('headBranch') or '')[:80]}


def can_de_y_claude_host(lien_hong, loi, thu_lai):
    """B85: Claude trên máy chủ hỏng từ ba lần liền thì một mục đỏ, chỉ trên trang điều hành của Host (không vào báo cáo, không xuống bàn).
    Gọi lại được (lien_hong về 0) thì tự hết."""
    if lien_hong < 3:
        return []
    return [{'muc': CAO, 'ma': 'claude-host-hong', 'text': 'Claude trên máy chủ hỏng %d lần liền: %s.' % (lien_hong, LOI_CLAUDE.get(loi, LOI_CLAUDE['khac'])),
             'goi_y': 'Trên máy host mở cửa sổ cmd, chạy claude auth login (hay claude setup-token để có mã đăng nhập dài hạn). '
                      'Máy chủ tự gọi lại lúc %s; gọi được là mục này tự hết.' % datetime.datetime.fromtimestamp(thu_lai).strftime('%H:%M'),
             'do': None, 'nut': '', 'ai': ''}]


MA_CHI_PHI = ('han-muc-', 'ai-chi-phi', 'ngan-sach')      # mã dòng Cần để ý nói về tiền API/AI (chủ 01/01 22:11: chỉ anh Cường được xem chi phí)
_TIEN_AI = re.compile(r'\b(usd|token|credit)\b|đô la|tiền (claude|api|ai)\b', re.I)


def la_muc_chi_phi(w):
    """Dòng Cần để ý nói về chi phí AI/API (hạn mức, USD, token): bản /api/state cho người chưa đăng nhập bỏ các dòng này."""
    if not isinstance(w, dict):
        return False
    return str(w.get('ma') or '').startswith(MA_CHI_PHI) or bool(_TIEN_AI.search('%s %s' % (w.get('text') or '', w.get('goi_y') or '')))
