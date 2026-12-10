# -*- coding: utf-8 -*-
"""Máy chủ nhắn tin mẫu (B73) cho bản xem thử (xem_quan_ly.py), ảnh hướng dẫn và bài kiểm trình duyệt: giữ tin trong bộ nhớ, trả lời
tin_ds / tin_gui / tin_doc đúng dạng may_chu/nhan_tin.kenh (docs/GIAO-THUC.md mục 24). Không đụng kho, không gọi mạng."""
import time

H = 3600
NGUOI = [('Bình', 'Kinh doanh', True, True), ('Chi', 'Kế toán', True, False), ('Dung', 'Văn phòng', True, True), ('Em', 'Bàn cân', True, True),
         ('Giang', 'Lái xe', False, False)]
CHUA_BAN = 'Người này chưa cài Bàn Việc nên chưa nhận tin nhắn được. Nhờ người điều hành cài Bàn Việc cho máy của họ.'


class MayChuMau:
    def __init__(self, ten='Nhân viên A', nguoi=NGUOI, cao_nhat=True, viec=None):
        self.ten, self.cao = ten, cao_nhat
        self.nguoi = [{'ten': t, 'vai_tro': v, 'co_ban': c, 'mo': m} for t, v, c, m in nguoi]
        self.viec = dict(viec or {})         # mã việc -> tên việc người này được nhắn
        self.hoi, self.so, self.id = {}, 0, {}
        self.tat = False                     # True: như mạng nội bộ rớt (kenh ném lỗi)

    def them(self, ma, tu, chu, luc=None, id_=''):
        """Thêm một tin vào cuộc trò chuyện `ma` ('n:<tên>', 'v:<mã việc>', 'c'). Trả số của tin."""
        self.so += 1
        h = self.hoi.setdefault(ma, {'tin': [], 'doc': 0, 'xem': 0 if ma.startswith('n:') else {}})
        h['tin'].append({'so': self.so, 'tu': tu, 'chu': chu, 'luc': int(luc or time.time()), 'id': id_ or 'mau-%06d' % self.so})
        if tu == self.ten:
            h['doc'] = self.so
        return self.so

    def kia_xem(self, ma, ai=None):
        """Phía bên kia đã xem tới tin mới nhất (ai: tên người, cho luồng theo việc và thông báo chung)."""
        h = self.hoi[ma]
        if ma.startswith('n:'):
            h['xem'] = h['tin'][-1]['so']
        else:
            h['xem'][ai] = h['tin'][-1]['so']

    def _ds(self):
        hoi = []
        for ma, h in sorted(self.hoi.items(), key=lambda x: -x[1]['tin'][-1]['so']):
            dau = {'ma': ma, 'loai': 'n', 'voi': ma[2:]} if ma.startswith('n:') else \
                {'ma': ma, 'loai': 'v', 'viec': ma[2:], 'ten': self.viec.get(ma[2:], 'Việc được giao')} if ma.startswith('v:') else {'ma': ma, 'loai': 'c'}
            hoi.append(dict(dau, tin=[dict(t) for t in h['tin'][-100:]], doc=h['doc'], xem=h['xem'] if ma.startswith('n:') else dict(h['xem'])))
        return {'bat': True, 'ten': self.ten, 'cao_nhat': self.cao, 'chu_dai': 1000, 'luc': int(time.time()), 'nguoi': [dict(p) for p in self.nguoi], 'hoi': hoi}

    def kenh(self, loai, d):
        if self.tat:
            raise OSError('mất mạng nội bộ')
        them = {}
        if loai == 'tin_gui':
            if d['id'] not in self.id:
                if d.get('den'):
                    p = next((x for x in self.nguoi if x['ten'] == d['den']), None)
                    if not p or not p['co_ban']:
                        return {'error': CHUA_BAN if p else 'Không thấy người này trong sơ đồ người.', 'tu_choi': True}
                    ma = 'n:' + d['den']
                elif d.get('viec'):
                    if d['viec'] not in self.viec:
                        return {'error': 'Bạn không ở trong việc này nên không nhắn ở đây được.', 'tu_choi': True}
                    ma = 'v:' + d['viec']
                else:
                    ma = 'c'
                self.id[d['id']] = self.them(ma, self.ten, d['chu'], id_=d['id'])
            them = {'so': self.id[d['id']]}
        elif loai == 'tin_doc' and d.get('hoi') in self.hoi:
            h = self.hoi[d['hoi']]
            h['doc'] = max(h['doc'], min(d['so'], h['tin'][-1]['so']))
        return dict(self._ds(), **them)


def mau(now=None):
    """Bộ mẫu cho bản xem thử và ảnh hướng dẫn: vài cuộc trò chuyện đủ ba loại, có tin chưa đọc, có tin đã xem."""
    now = now or time.time()
    m = MayChuMau(viec={'v01': 'Soạn hợp đồng mua phế liệu Thép Tuấn Phát'})
    m.them('c', 'Nhân viên A', 'Thứ bảy này công ty kiểm kho, mọi người chốt phiếu cân trước 16 giờ thứ sáu nhé.', now - 26 * H)
    for ai in ('Bình', 'Dung', 'Em'):
        m.kia_xem('c', ai)
    m.them('n:Chi', 'Nhân viên A', 'Chi gửi anh bảng công nợ tháng 11 trước 3 giờ chiều nhé.', now - 5 * H)
    m.them('n:Chi', 'Chi', 'Dạ, em đang đối chiếu với Thép Việt. Khoảng 2 giờ em bỏ vào Drive.', now - 5 * H + 240)
    m.them('n:Chi', 'Nhân viên A', 'Ok em. Tên file ghi rõ tháng giúp anh.', now - 5 * H + 400)
    m.kia_xem('n:Chi')
    m.them('v:v01', 'Nhân viên A', 'Hợp đồng này thêm điều khoản vận chuyển như lần trước nhé.', now - 3 * H)
    m.them('v:v01', 'Bình', 'Dạ, khách muốn giao tại kho Bình Dương. Em ghi theo địa chỉ đó được không anh?', now - 50 * 60)
    m.them('n:Bình', 'Nhân viên A', 'Chiều nay Bình gửi anh bản nháp hợp đồng Tuấn Phát được không?', now - 2 * H)
    m.them('n:Bình', 'Bình', 'Dạ được anh. Em đang chờ khách xác nhận số lượng, khoảng 4 giờ em gửi.', now - 40 * 60)
    return m
