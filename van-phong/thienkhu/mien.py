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


# ---------- những điều cần để ý ----------
CAO, VUA, THAP = 'cao', 'vua', 'thap'
_THU_TU = {CAO: 0, VUA: 1, THAP: 2}


def _sao_luu_can_de_y(sao_luu, them):
    """Điều cần để ý của sao lưu, riêng từng nơi nhận (Google Drive, ổ ngoài): một nơi đạt không che nơi kia hỏng.
    Thứ tự: lần gần nhất hỏng, chưa có bản nào, chưa thử khôi phục, quá hạn; cuối cùng là sao lưu tự động còn tắt."""
    dich = sao_luu.get('dich') or {}
    for k in ('cloud', 'ngoai'):
        d = dich.get(k)
        if not d:
            continue
        ten, duoi = d.get('nhan', k) + ((' ' + sao_luu['ext']) if k == 'ngoai' and sao_luu.get('ext') else ''), '' if k == 'cloud' else '-ngoai'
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


def can_de_y(s, now, ngay_lam_viec, linh_canh, o_dia, sau_gio_bao_cao=True, cua_phong=(), khong_gui=()):
    """Từ ảnh chụp trạng thái, rút ra danh sách điều cần để ý, nặng trước nhẹ sau.

    s: trạng thái của máy chủ. now: giây. ngay_lam_viec(t): số ngày làm việc từ t tới nay.
    linh_canh: lính canh có đang chạy. o_dia: (trống, tổng) hoặc None.
    Mỗi mục: muc, ma, text, goi_y; có thể kèm do (lệnh cho /api/act), nut (chữ trên nút), ai (tên người).
    cua_phong: các mục cùng hình dạng do phòng ban tự nêu, được xếp chung theo mức.
    """
    W = []

    def them(muc, ma, text, goi_y='', do=None, nut='', ai=''):
        W.append({'muc': muc, 'ma': ma, 'text': text, 'goi_y': goi_y, 'do': do, 'nut': nut, 'ai': ai})

    dong_bo, sao_luu = s['sync'], s['backup']
    for n in dong_bo.get('unsafe', []):
        them(CAO, 'chia-se-nham', 'NGUY HIỂM: thư mục Syncthing “%s” chia sẻ cả kho, cả Nhan-vien hoặc mã của trung tâm.' % n,
             'Vào Syncthing bỏ chia sẻ thư mục đó ngay. Chỉ chia sẻ từng thư mục Nhan-vien\\<Tên> và Chung\\<Phòng-ban>.')
    if s['cookie']['count']:
        them(CAO, 'ten-nhay-cam', 'Có %d file tên nghi chứa cookie, mật khẩu hoặc token trong kho giấy tờ.' % s['cookie']['count'],
             'Xem tên file trong nhật ký, báo người gửi chuyển sang kho mật khẩu riêng.')
    if not dong_bo['running']:
        them(CAO, 'dong-bo-dung', 'Syncthing không chạy nên không máy nào đồng bộ được.', 'Mở Syncthing trên máy host.')
    if o_dia and o_dia[0] < o_dia[1] * 0.1:
        them(CAO, 'o-day', 'Ổ chứa kho chỉ còn trống dưới 10%.', 'Dọn ổ hoặc chuyển kho sang ổ lớn hơn (xem docs\\SO-TAY-SU-CO.md).')
    khoa = ('Trên máy host mở cửa sổ cmd thường (không mở trong ứng dụng Claude), vào C:\\Kho\\_DAU-NAO và chạy: python cong-cu\\khoa-sao-luu.py tao. '
            'Chép khoá ra giấy và vào trình quản lý mật khẩu, rồi bấm Sao lưu ngay. Chi tiết: docs\\HUONG-DAN-SAO-LUU.md, mục Mã hoá.')
    if not sao_luu['installed']:
        them(CAO, 'chua-sao-luu', 'Hồ sơ trong kho chưa được sao lưu ở đâu cả.', 'Máy host chưa cài công cụ sao lưu (rclone). Cách cài: docs\\HUONG-DAN-SAO-LUU.md.')
    elif not sao_luu['cloud'] and not sao_luu['ext']:
        if sao_luu.get('goc') and sao_luu.get('ma_tt') == 'thieu':
            them(CAO, 'chua-sao-luu', 'Hồ sơ trong kho chưa được sao lưu ở đâu cả: đã nối Google Drive nhưng chưa có khoá mã hoá, nên chưa chép gì lên.', khoa)
        elif sao_luu.get('goc'):
            pass     # remote mã hoá sai loại: mục riêng ở dưới
        elif sao_luu.get('ung_dung', 'dung') == 'dung':
            them(CAO, 'chua-sao-luu', 'Hồ sơ trong kho chưa được sao lưu ở đâu cả.',
                 'Đăng nhập Google Drive ở toà Cloud bằng tài khoản Google riêng cho sao lưu, rồi tạo khoá mã hoá; hoặc cắm một ổ cứng ngoài đặt tên SAOLUU. '
                 'Chi tiết: docs\\HUONG-DAN-SAO-LUU.md.', {'do': 'cloud_noi'}, 'Đăng nhập Google Drive')
        else:
            them(CAO, 'chua-sao-luu', 'Hồ sơ trong kho chưa được sao lưu ở đâu cả.',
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
    for u in s['staff_base']:
        if u['name'] in khong_gui:      # đội máy chủ làm ngay trên máy host, không có máy nào phải gửi file về
            continue
        if not u['last']:
            them(THAP, 'chua-gui', '%s chưa gửi file nào về kho.' % u['name'], ai=u['name'])
        elif ngay_lam_viec(u['last']) > 3:
            them(THAP, 'vang', '%s không có file mới trong %d ngày làm việc.' % (u['name'], ngay_lam_viec(u['last'])), ai=u['name'])
    W.extend(cua_phong)   # điều cần để ý do các phòng ban tự nêu (thienkhu/phong)
    W.sort(key=lambda w: _THU_TU[w['muc']])
    return W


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
