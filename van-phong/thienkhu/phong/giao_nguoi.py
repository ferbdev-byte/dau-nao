# -*- coding: utf-8 -*-
"""B65: phòng Giao Việc trên trang điều hành. Thẻ nêu sơ đồ người (ai, bàn nào, quyền, làm được loại việc nào, cấp trên) và bảng năng lực;
người điều hành sửa sơ đồ bằng lệnh gõ (thêm, sửa, bỏ người; sửa bảng năng lực) và duyệt đề xuất học "khách X do Y phụ trách".
Không có nội dung việc trên thẻ: chỉ số việc đang mở, chờ nhận, chờ xem. Mọi việc đụng đĩa đi qua hai hàm máy chủ tiêm vào."""
from thienkhu.phong import Phong, THAP, VUA


class GiaoViec(Phong):
    ma, ten, mau, noi, nhip = 'giao-viec', 'Giao Việc', '#c27a2c', 'brain', 60
    vai_tro = 'Phòng Giao Việc: sơ đồ người và bảng năng lực; máy chủ đề xuất người nhận khi người quyền cao nhất giao việc'

    def __init__(self, tinh_trang, sua):
        self._tt, self._sua = tinh_trang, sua

    def dau(self):
        return {'bat': False, 'so_nguoi': 0, 'co_ban': 0, 'dong': [], 'loai': [], 'mo': 0, 'cho_nhan': 0, 'cho_xem': 0, 'hoc': []}

    def kiem(self, truoc, now):
        return self._tt(now)

    @staticmethod
    def _tin(t):
        """B73: nhắn tin giữa các bàn, chỉ số đếm và độ trễ của đường hộp thư. Không bao giờ có chữ của tin."""
        return 'Tin nhắn giữa các bàn: %d tin đang giữ, hôm nay %d tin. Qua hộp thư đồng bộ: trễ trung bình %d giây, lâu nhất %d giây.' % (
            t.get('tong', 0), t.get('hom_nay', 0), t.get('tre_tb', 0), t.get('tre_max', 0))

    def the(self, tt, now):
        detail = '\n'.join(['Sơ đồ người:'] + ['- ' + x for x in tt.get('dong') or []] + ['', 'Bảng năng lực (loại việc: người làm được):'] +
                           ['- ' + x for x in tt.get('loai') or []] +
                           (['', 'Đề xuất học chờ duyệt:'] + ['- Khách %s do %s phụ trách (đã giao %d lần)' % (x['khach'], x['nguoi'], x['n'])
                                                               for x in tt['hoc']] if tt.get('hoc') else []) +
                           ['', self._tin(tt.get('tin') or {})])
        if not tt.get('bat'):
            return {'st': 'wait', 'off': False, 'pill': 'Chưa bật',
                    'text': 'Sơ đồ có %d người, %d người có bàn. Cần ít nhất hai người có bàn mới bật giao việc.' % (tt.get('so_nguoi', 0), tt.get('co_ban', 0)),
                    'detail': detail}
        return {'st': 'ready', 'off': False, 'pill': '%d việc mở' % tt.get('mo', 0) if tt.get('mo') else '',
                'text': '%d việc đang mở: %d chờ nhận, %d chờ người giao xem.' % (tt.get('mo', 0), tt.get('cho_nhan', 0), tt.get('cho_xem', 0)),
                'detail': detail}

    def can_de_y(self, tt, now):
        ra = [{'muc': THAP, 'ma': 'giao-hoc-' + x['khach'][:30],
               'text': 'Giao việc: khách %s nên ghi là do %s phụ trách? (đã giao %d lần)' % (x['khach'], x['nguoi'], x['n']),
               'goi_y': 'Bấm "Duyệt đề xuất học" hay "Bỏ đề xuất học" trên thẻ phòng Giao Việc rồi gõ tên khách %s.' % x['khach']}
              for x in (tt.get('hoc') or [])[:5]]
        if tt.get('so_nguoi') and not tt.get('bat'):
            ra.append({'muc': VUA, 'ma': 'giao-chua-bat', 'text': 'Giao việc chưa bật: sơ đồ người mới có %d người có bàn.' % tt.get('co_ban', 0),
                       'goi_y': 'Bấm "Sửa người" trên thẻ phòng Giao Việc, gõ tên rồi bàn=<tên bàn>.'})
        return ra

    def lenh(self, tt):
        ra = [('sua_nguoi', 'Sửa người', 'Gõ tên, dấu hai chấm, rồi các ô cách nhau bằng dấu chấm phẩy (ví dụ: NhanvienD: bàn=NhanvienD-VP; vai trò=Văn phòng; '
               'cấp trên=Nhân viên A, Nhân viên C; quyền=thuong; khách=Thép Tuấn Phát). Ô có: bàn, vai trò, cấp trên, quyền (cao-nhat hay thuong), khách, '
               'giấy tờ, khu vực. Để trống sau dấu bằng là xoá ô đó. Tên mới là thêm người.'),
              ('bo_nguoi', 'Bỏ người khỏi sơ đồ', 'Gõ đúng tên người. Việc họ đang giữ quay về người giao.'),
              ('sua_loai', 'Sửa bảng năng lực', 'Gõ mã loại, dấu hai chấm, tên loại, rồi người=... và từ=... (ví dụ: cong-no: Công nợ; '
               'người=NhanvienD, Nhân viên E; từ=công nợ, thu tiền). Chỉ gõ "mã:" là bỏ loại đó.')]
        if tt.get('hoc'):
            ra += [('hoc_ok', 'Duyệt đề xuất học', 'Gõ tên khách có trên thẻ.'), ('hoc_bo', 'Bỏ đề xuất học', 'Gõ tên khách có trên thẻ.')]
        return ra

    def lam(self, lenh, tt, gia_tri=''):
        if lenh not in ('sua_nguoi', 'bo_nguoi', 'sua_loai', 'hoc_ok', 'hoc_bo'):
            return {'error': 'Phòng này không nhận lệnh đó.'}
        return self._sua(lenh, gia_tri)

    def bao_cao(self, tt):
        if not tt.get('bat'):
            return ''
        return 'Giao việc: %d việc đang mở, %d chờ nhận, %d chờ người giao xem' % (tt.get('mo', 0), tt.get('cho_nhan', 0), tt.get('cho_xem', 0))
