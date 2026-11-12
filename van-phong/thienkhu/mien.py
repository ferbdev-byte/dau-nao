# -*- coding: utf-8 -*-
"""Miền của trung tâm: khái niệm và quy tắc, không có vào ra.

Mọi hàm ở đây nhận dữ liệu và trả dữ liệu. Thời gian, ổ đĩa, trạng thái lính canh đều do nơi gọi đưa vào.
"""
import datetime
import hashlib
import re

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


def soan_viec(ma, nguoi, text, now, tu='trung-tam'):
    """Nội dung một file việc: phần đầu máy đọc được, rồi tới lời giao việc nguyên văn."""
    dau = ['---', 'giao-thuc: %d' % GIAO_THUC, 'id: ' + ma, 'cho: ' + nguoi, 'tu: ' + tu,
           'luc: ' + now.strftime('%Y-%m-%dT%H:%M:%S'), '---', '']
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
            'created': _gio(meta.get('luc', ''), ma), 'title': tieu_de(than), 'ket_qua': ket_qua[:400]}


def chuyen_trang_thai(truoc, sau):
    """So hai lần đọc hộp thư của một người, trả về các việc vừa đổi trạng thái: [(việc, trạng thái cũ)]."""
    cu = {t['id']: t['state'] for t in truoc}
    return [(t, cu[t['id']]) for t in sau if t['id'] in cu and cu[t['id']] != t['state']]


# ---------- những điều cần để ý ----------
CAO, VUA, THAP = 'cao', 'vua', 'thap'
_THU_TU = {CAO: 0, VUA: 1, THAP: 2}


def can_de_y(s, now, ngay_lam_viec, linh_canh, o_dia, sau_gio_bao_cao=True):
    """Từ ảnh chụp trạng thái, rút ra danh sách điều cần để ý, nặng trước nhẹ sau.

    s: trạng thái của máy chủ. now: giây. ngay_lam_viec(t): số ngày làm việc từ t tới nay.
    linh_canh: lính canh có đang chạy. o_dia: (trống, tổng) hoặc None.
    Mỗi mục: muc, ma, text, goi_y; có thể kèm do (lệnh cho /api/act), nut (chữ trên nút), ai (tên người).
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
        them(CAO, 'o-day', 'Ổ chứa kho chỉ còn trống dưới 10%.', 'Dọn ổ hoặc chuyển kho sang ổ lớn hơn (xem SO-TAY-SU-CO.md).')
    if not sao_luu['installed']:
        them(CAO, 'chua-sao-luu', 'Kho chưa có bản sao lưu nào: rclone chưa cài.', 'Xem HUONG-DAN-SAO-LUU.md.')
    elif not sao_luu['cloud'] and not sao_luu['ext']:
        them(CAO, 'chua-sao-luu', 'Kho chưa có bản sao lưu nào: rclone đã cài nhưng chưa có nơi nhận (chưa nối cloud, chưa cắm ổ ngoài nhãn SAOLUU).',
             'Xem HUONG-DAN-SAO-LUU.md.')
    elif not sao_luu['last'] or now - sao_luu['last'] > 26 * 3600:
        them(VUA, 'sao-luu-cu', 'Bản sao lưu gần nhất đã cũ hơn 26 giờ.', '', {'do': 'backup'}, 'Sao lưu ngay')
    if not linh_canh:
        them(VUA, 'linh-canh', 'Lính canh không chạy: máy chủ chết sẽ không tự lên lại.',
             'Chạy pythonw van-phong\\canh-gac.pyw, và tạo lối tắt trong Startup để nó tự chạy.')
    for u in s['staff_base']:
        if u.get('inbox_old') and now - u['inbox_old'] > 86400 and ngay_lam_viec(u['inbox_old']) >= 1:
            them(VUA, 'viec-cho-lau', '%s có việc chờ trong hộp thư hơn một ngày mà chưa Claude nào nhận.' % u['name'],
                 'Nhắc %s mở Claude trong thư mục làm việc đã đồng bộ.' % u['name'], ai=u['name'])
        if u.get('doing_old') and now - u['doing_old'] > 2 * 86400:
            them(VUA, 'viec-ket', '%s có việc ở trạng thái đang làm hơn hai ngày.' % u['name'], 'Hỏi %s việc đó tới đâu rồi.' % u['name'], ai=u['name'])
    kt = s.get('ketoan') or {}
    if kt.get('configured'):
        hong = [n for n, x in (('trang web', kt.get('web')), ('máy chủ', kt.get('api'))) if x and not x.get('ok')]
        if hong and (kt.get('fails') or 0) >= 2:   # một lượt hỏng lẻ thì chưa báo
            them(CAO, 'ke-toan-dung', 'Hệ thống kế toán không trả lời (%s), đã %s.' % (' và '.join(hong), khoang(now - (kt.get('down_since') or now))),
                 'Kế toán và nhân viên ngoài hiện trường đang không dùng được. Mở thử trang, rồi xem trạng thái dịch vụ ở nơi đặt máy chủ.',
                 {'do': 'open', 'target': 'ketoan'}, 'Mở thử')
        v = kt.get('tasks') or {}
        if v.get('ok') and v.get('total'):
            nhom = sorted(v.get('groups') or [], key=lambda g: -g['total'])
            ke = ', '.join('%s (%d)' % (g['title'], g['total']) for g in nhom[:3]) + (' và nhóm khác' if len(nhom) > 3 else '')
            them(VUA, 'ke-toan-viec', 'Kế toán có %d việc đang chờ: %s.' % (v['total'], ke), '', {'do': 'open', 'target': 'ketoan'}, 'Mở Kế toán')
        elif v and v.get('code') in (401, 403):
            them(THAP, 'ke-toan-khoa', 'Hệ thống kế toán từ chối khoá đọc của trung tâm nên chưa đếm được việc đang chờ.',
                 'Khoá trong file ke-toan.khoa trên máy host phải khớp với khoá đặt bên hệ thống kế toán (xem KET-NOI-KE-TOAN.md).')
    cn = s.get('update') or {}
    if cn.get('ok'):
        if cn.get('branch') and cn['branch'] != 'main':   # xét nhánh trước: đang ở nhánh khác thì nút cập nhật không làm được gì
            them(THAP, 'khac-nhanh', 'Máy host đang ở nhánh %s nên chưa tự cập nhật.' % cn['branch'], 'Gộp nhánh này vào main thì máy host tự về main và cập nhật.')
        elif cn.get('behind'):
            them(THAP, 'co-ban-moi', 'Có %d thay đổi mới trên main chưa lên máy host.' % cn['behind'], '', {'do': 'update'}, 'Cập nhật ngay')
        elif cn.get('dirty'):
            them(THAP, 'ma-dang-sua', 'Mã trên máy host có sửa đổi chưa lưu vào git nên không tự cập nhật.')
    if sau_gio_bao_cao and not (s.get('report') or {}).get('today'):
        them(THAP, 'chua-bao-cao', 'Hôm nay chưa có báo cáo.', '', {'do': 'report'}, 'Lập báo cáo')
    if not (s.get('ao') or {}).get('ok'):
        them(THAP, 'ao-dung', 'Agent Orchestrator không chạy nên chưa giao việc cho model trong AI Lab được.', 'Mở ứng dụng Orchestrator trên máy host.')
    for u in s['staff_base']:
        if not u['last']:
            them(THAP, 'chua-gui', '%s chưa gửi file nào về kho.' % u['name'], ai=u['name'])
        elif ngay_lam_viec(u['last']) > 3:
            them(THAP, 'vang', '%s không có file mới trong %d ngày làm việc.' % (u['name'], ngay_lam_viec(u['last'])), ai=u['name'])
    W.sort(key=lambda w: _THU_TU[w['muc']])
    return W
