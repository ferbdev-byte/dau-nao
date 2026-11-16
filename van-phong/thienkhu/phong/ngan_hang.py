# -*- coding: utf-8 -*-
"""Ngân Hàng: máy chủ tự ghi mọi khoản tiền vào, ra của tài khoản công ty, đưa từng khoản xuống bàn kế toán để giải trình, và canh ba điều
(quá hạn giải trình, việc riêng, số dư không nối liền). Cách làm và lý do nằm trong thienkhu/ngan_hang.py.

Phòng này chỉ làm việc khi người điều hành đã tự đặt khoá SePay vào file sepay.khoa ngoài kho. Chưa có khoá thì nó không gọi ra mạng.
Trạng thái và thẻ chỉ có số đếm (thẻ phòng ban đi cả về máy nhân viên). Số tiền, nội dung chuyển khoản và lời giải trình nằm trong
Luu-tru\\_Ke-toan\\_ngan-hang trên máy chủ; mỗi khoản chỉ đi thêm tới đúng bàn kế toán, nơi nó phải được giải trình.
"""
import json
import os
import time

from .. import hop_thu
from .. import ngan_hang as cong
from .. import so_quy
from ..mien import khoang
from . import THAP, VUA, Phong

SO = '_so.json'


class NganHang(Phong):
    ma, ten, mau, nhip = 'nganhang', 'Ngân Hàng', '#3d7be0', 180
    vai_tro = 'Tài khoản ngân hàng của công ty: máy chủ tự ghi mọi khoản tiền vào, ra; kế toán giải trình từng khoản trong Bàn Việc'

    def __init__(self, kho, doc_khoa=lambda: '', ban=lambda: [], mo=None, mo_khoa=None, goc=cong.GOC, tu='', ten_cong_ty=lambda: ''):
        self.kho, self.doc_khoa, self.ban, self.mo, self.mo_khoa = kho, doc_khoa, ban, mo, mo_khoa   # mo(đường dẫn), mo_khoa(): mở trên màn hình máy chủ
        self.goc, self.ten_cong_ty = cong.dia_chi(goc), ten_cong_ty
        self.tu = str(tu) if cong._NGAY.match(str(tu or '')) else ''        # ngày bắt đầu ghi do cấu hình ép; rỗng thì là ngày nối lần đầu
        self.thu = os.path.join(kho, 'Luu-tru', '_Ke-toan', cong.THU)
        self.thu_kiem = os.path.join(kho, 'Luu-tru', '_Ke-toan', so_quy.THU_KIEM)     # kết quả kiểm sổ quỹ của toà Sổ Sách: nguồn để so tiền mặt
        self._gd = self._gt = self._bd = None
        self._da_phat, self._da_doc = set(), {}

    def _bat_dau(self, now):
        """Ghi từ lúc nào: từ đầu ngày nối lần đầu. Không kéo lịch sử cũ về, để ngày đầu kế toán không phải giải trình cả tháng đã qua."""
        if self.tu:
            return self.tu + ' 00:00:00'
        if self._bd is None:
            p = os.path.join(self.thu, SO)
            try:
                with open(p, encoding='utf-8') as f:
                    bd = str(json.load(f).get('tu') or '')
            except (OSError, ValueError, AttributeError):
                bd = ''
            if not cong.giay(bd):
                bd = time.strftime('%Y-%m-%d 00:00:00', time.localtime(now))
                os.makedirs(self.thu, exist_ok=True)
                with open(p + '.tmp', 'w', encoding='utf-8', newline='\n') as f:
                    json.dump({'v': 1, 'tu': bd}, f)
                os.replace(p + '.tmp', p)
            self._bd = bd
        return self._bd

    def _ghi_trang(self, now, ket=(), dem=()):
        p = os.path.join(self.thu, cong.BAO_CAO)
        try:
            with open(p + '.tmp', 'w', encoding='utf-8', newline='\n') as f:
                f.write(cong.trang(self._gd, self._gt, now, self.ten_cong_ty(), ket, dem))
            os.replace(p + '.tmp', p)
        except OSError:
            pass                                  # trang đang bị một chương trình giữ: lượt sau ghi lại, số liệu trong kho không bị ảnh hưởng

    def kiem(self, truoc, now):
        khoa = self.doc_khoa()
        if self._gd is None:
            self._gd, self._gt = cong.doc(self.thu)
        dem_ds = cong.doc_kiem_ket(self.thu)
        if not khoa and not self._gd and not dem_ds:
            return {'noi': False, 'kiem': now}
        tt = {'noi': bool(khoa), 'ok': None, 'code': None, 'hong': 0, 'ngung_tu': None, 'tran': False, 'kiem': now, 'vua': 0, 'vua_gt': 0, 'ket': 0}
        if khoa:
            r = cong.lay(khoa, cong.tu_hoi(self._bat_dau(now), self._gd), self.goc)
            tt.update(ok=r['ok'], code=r['code'], tran=bool(r['ok'] and r['con']))
            if r['ds']:
                tt['vua'] = len(cong.them(self.thu, self._gd, r['ds'], now))
            if not r['ok']:
                tt.update(hong=((truoc or {}).get('hong') or 0) + 1, ngung_tu=(truoc or {}).get('ngung_tu') or now)
        ban = [str(b) for b in self.ban()]
        for ten in ban:
            nha = os.path.join(self.kho, 'Nhan-vien', ten)
            if not os.path.isdir(nha):
                continue
            hop = os.path.join(nha, hop_thu.TEN)
            for g in self._gd.values():                  # bàn nhận khoản chưa giải trình và khoản mới về ba ngày nay; khoản cũ đã xong thì không cần đưa lại
                if (ten, g['id']) in self._da_phat or (g['id'] in self._gt and (g.get('nhan') or 0) < now - 3 * 86400):
                    continue
                try:
                    cong.phat(hop, g)
                except OSError:
                    tt['ket'] += 1                       # ổ đầy hay tên quá dài: lượt sau thử lại
                    continue
                self._da_phat.add((ten, g['id']))
            tt['vua_gt'] += cong.ghi_giai_trinh(self.thu, self._gd, self._gt, cong.doc_giai_trinh(hop, ten, self._da_doc), now)
        tt.update(cong.tom(self._gd, self._gt, now), ban=len(ban))
        so_ds = so_quy.liet_ke(self.thu_kiem)                # sổ quỹ đã được toà Sổ Sách kiểm: chỉ đọc kết quả, không mở sổ
        ket, dem = cong.doi_chieu_ket(self._gd, self._gt, so_ds, now), cong.kiem_ket(dem_ds, so_ds)
        cuoi = dem[-1] if dem else None
        tt.update(ket_co=bool(ket), ket_lech=sum(len(k['lech']) for k in ket), dem_luc=cuoi['luc'] if cuoi else 0, dem_lech=bool(cuoi and cuoi['lech']),
                  dem_so=bool(cuoi and cuoi['so'] is not None))
        self._ghi_trang(now, ket, dem)
        return tt

    def nghi(self, tt):
        return 60 if not tt.get('noi') else 120 if tt.get('hong') else self.nhip

    def su_kien(self, truoc, tt, now):
        ra, cu = [], truoc or {}
        if tt.get('ok') and not cu.get('ok') and not cu.get('tong') and truoc is not None:
            ra.append('Ngân hàng: đã nối được SePay, máy bắt đầu ghi biến động của tài khoản công ty')
        if tt.get('vua'):
            ra.append('Ngân hàng: ghi thêm %d khoản vào kho của công ty' % tt['vua'])
        if tt.get('vua_gt'):
            ra.append('Ngân hàng: kế toán vừa giải trình %d khoản' % tt['vua_gt'])
        if tt.get('code') in (401, 403) and cu.get('code') != tt['code']:
            ra.append('Ngân hàng: SePay từ chối khoá của máy chủ')
        elif tt.get('hong') == 3:                        # ba lượt hỏng liên tiếp mới báo, để một lần mạng chập chờn không thành báo động
            ra.append('Ngân hàng: SePay không trả lời')
        elif tt.get('ok') and (cu.get('hong') or 0) >= 3:
            ra.append('Ngân hàng: SePay đã trả lời lại sau ' + khoang(now - (cu.get('ngung_tu') or now)))
        return ra

    def the(self, tt, now):
        kho = ' Từng khoản nằm trong Luu-tru\\_Ke-toan\\_ngan-hang trên máy chủ; kho đó chỉ thêm, không sửa, không xoá. Thẻ này chỉ có số đếm.'
        if not tt.get('noi') and not tt.get('tong'):
            return {'st': 'wait', 'off': False, 'pill': 'Chưa nối', 'text': 'Chưa nối tài khoản ngân hàng',     # không tắt hẳn toà: trang giấu nút của toà đã tắt, mà nút mở thư mục đặt khoá phải bấm được
                    'detail': 'Máy chủ chưa có khoá SePay nên chưa ghi biến động ngân hàng. Người điều hành lấy khoá API trong tài khoản SePay của công ty rồi tự đặt vào '
                              'file sepay.khoa trong thư mục cấu hình của máy host (file chỉ có một dòng là khoá). Máy chủ chỉ dùng khoá để đọc và không hiện khoá ở đâu cả. '
                              'Đặt xong chừng một phút là máy bắt đầu ghi, tính từ đầu ngày hôm đó. Xem docs\\KET-NOI-NGAN-HANG.md.'}
        cho, han = tt.get('cho') or 0, tt.get('qua_han') or 0
        dem = 'Tháng này đã ghi %d khoản. %s' % (tt.get('thang') or 0, ('%d khoản đang chờ kế toán giải trình%s.' % (cho, (', trong đó %d khoản quá hai ngày' % han) if han else ''))
                                                 if cho else 'Mọi khoản đã được giải trình.')
        ket = ''
        if tt.get('ket_co') or tt.get('dem_luc'):
            ket = ' Két tiền mặt: ' + ('rút, nộp không khớp với sổ quỹ ở %d chỗ' % tt['ket_lech'] if tt.get('ket_lech') else 'rút, nộp khớp với sổ quỹ') + (
                '; kiểm két lần cuối ngày %s, %s.' % (time.strftime('%d/%m', time.localtime(tt['dem_luc'])),
                                                     'lệch với sổ quỹ' if tt.get('dem_lech') else 'khớp với sổ quỹ' if tt.get('dem_so') else 'chưa có sổ quỹ để so')
                if tt.get('dem_luc') else '; chưa kiểm két lần nào.')
        them = ket + (' Số dư không nối liền ở %d chỗ trong bảy ngày qua.' % tt['lech'] if tt.get('lech') else '') + (
            ' %d khoản được ghi là việc riêng trong bảy ngày qua.' % tt['rieng'] if tt.get('rieng') else '') + (
            ' Chưa bàn nào là tài khoản kế toán nên chưa ai giải trình được.' if not tt.get('ban') else '')
        if not tt.get('noi'):
            return {'st': 'wait', 'off': False, 'pill': 'Đã ngắt', 'text': 'Không còn khoá SePay, máy ngừng ghi khoản mới',
                    'detail': 'File sepay.khoa không còn hoặc không đọc được nên máy chủ ngừng hỏi ngân hàng. Các khoản đã ghi vẫn nguyên, kế toán vẫn giải trình được. ' + dem + kho}
        if tt.get('code') in (401, 403):
            return {'st': 'off', 'off': False, 'pill': 'Khoá bị từ chối', 'text': 'SePay từ chối khoá của máy chủ',
                    'detail': 'SePay từ chối khoá trong file sepay.khoa, có thể khoá đã bị thu hồi hoặc chép thiếu. Người điều hành đặt lại khoá; máy tự thử lại mỗi hai phút. ' + dem + kho}
        if (tt.get('hong') or 0) >= 3:
            return {'st': 'off', 'off': False, 'pill': 'Không trả lời', 'text': 'SePay không trả lời, đã ' + khoang(now - (tt.get('ngung_tu') or now)),
                    'detail': 'Máy chủ không hỏi được SePay. Máy tự thử lại mỗi hai phút và lùi ba ngày mỗi lượt hỏi, nên nối lại là không sót khoản nào. ' + dem + kho}
        ket_xau = tt.get('ket_lech') or tt.get('dem_lech')
        return {'st': 'wait' if cho or tt.get('lech') or ket_xau else 'ready', 'off': False,
                'pill': 'Chờ giải trình' if cho else 'Số dư hở' if tt.get('lech') else 'Két lệch' if ket_xau else 'Đã khớp',
                'text': ('%d khoản chờ giải trình' % cho) if cho else 'Mọi khoản đã được giải trình',
                'detail': dem + them + (' Lượt vừa rồi còn khoản chưa đọc hết, máy đọc tiếp ở lượt sau.' if tt.get('tran') else '') + kho}

    def can_de_y(self, tt, now):
        W, xem = [], {'lenh': 'xem' if self.mo else '', 'nut': 'Xem biến động'}
        if not tt.get('noi') and not tt.get('tong'):
            return W
        if tt.get('noi') and tt.get('code') in (401, 403):
            W.append({'muc': VUA, 'ma': 'nganhang-khoa', 'text': 'SePay từ chối khoá của máy chủ nên biến động ngân hàng đang không được ghi.',
                      'goi_y': 'Vào tài khoản SePay của công ty tạo lại khoá API rồi tự đặt vào file sepay.khoa (xem docs\\KET-NOI-NGAN-HANG.md).'})
        elif tt.get('noi') and (tt.get('hong') or 0) >= 5:
            W.append({'muc': VUA, 'ma': 'nganhang-dung', 'text': 'Máy chủ không hỏi được SePay đã %s nên chưa ghi được khoản mới.' % khoang(now - (tt.get('ngung_tu') or now)),
                      'goi_y': 'Kiểm tra mạng của máy host. Nối lại là máy tự ghi bù các khoản trong lúc đứt.'})
        if tt.get('lech'):
            W.append(dict(xem, muc=VUA, ma='nganhang-lech', text='Số dư ngân hàng không nối liền ở %d chỗ trong bảy ngày qua.' % tt['lech'],
                          goi_y='Có thể có khoản tiền máy chưa ghi được. Xem biến động rồi so với sao kê của ngân hàng quanh lúc đó.'))
        if tt.get('ket_lech'):
            W.append(dict(xem, muc=VUA, ma='nganhang-ket', text='Tiền mặt rút, nộp qua ngân hàng không khớp với sổ quỹ ở %d chỗ.' % tt['ket_lech'],
                          goi_y='Rút tiền từ ngân hàng về két thì sổ quỹ phải có dòng "Rút ngân hàng" đúng số đó; nộp thì dòng "Nộp ngân hàng". Xem chỗ lệch rồi hỏi kế toán.'))
        if tt.get('dem_lech'):
            W.append(dict(xem, muc=VUA, ma='nganhang-dem', text='Lần kiểm két gần nhất lệch với sổ quỹ.',
                          goi_y='Nếu hôm đó còn khoản chưa ghi sổ thì kế toán ghi cho đủ, máy tự so lại. Còn lệch thì đếm lại và tìm khoản thiếu.'))
        if tt.get('qua_han'):
            W.append(dict(xem, muc=VUA, ma='nganhang-qua-han', text='Có %d khoản tiền qua ngân hàng quá hai ngày chưa được giải trình.' % tt['qua_han'],
                          goi_y='Nhắc kế toán mở Bàn Việc, thẻ Việc của bàn, chọn loại và ghi chú cho từng khoản.' if tt.get('ban') else
                          'Chưa bàn nào là tài khoản kế toán. Ở thẻ Quản lý, mục Tài khoản Bàn Việc, chọn loại Kế toán cho một bàn.'))
        if tt.get('rieng'):
            W.append(dict(xem, muc=THAP, ma='nganhang-rieng', text='Có %d khoản qua tài khoản công ty được ghi là việc riêng trong bảy ngày qua.' % tt['rieng'],
                          goi_y='Tài khoản là của công ty. Xem từng khoản và ghi chú của kế toán.'))
        if tt.get('ket'):
            W.append({'muc': THAP, 'ma': 'nganhang-chua-dua', 'text': 'Có %d khoản chưa đưa được xuống bàn kế toán.' % tt['ket'], 'goi_y': 'Thường do ổ đầy. Máy tự thử lại ở lượt sau.'})
        return W

    def lenh(self, tt):
        return ([('xem', 'Xem biến động và giải trình')] if (tt.get('tong') or tt.get('dem_luc')) and self.mo else []) + ([('hoi', 'Hỏi ngân hàng ngay')] if tt.get('noi') else []) + (
            [('kiem-ket', 'Ghi kiểm két', 'Đếm tiền mặt trong két rồi gõ số tiền đếm được, tính bằng đồng:')] if tt.get('tong') or tt.get('ket_co') or tt.get('dem_luc') else []) + (
            [('mo-khoa', 'Mở thư mục đặt khoá')] if not tt.get('noi') and self.mo_khoa else [])

    def lam(self, lenh, tt, gia_tri=''):
        if lenh == 'kiem-ket':
            dem = cong.so_tien(gia_tri)
            if dem is None:
                return {'error': 'Số tiền không đọc được. Gõ số tiền đếm được trong két, ví dụ 15.000.000.'}
            try:
                cong.ghi_kiem_ket(self.thu, dem, time.time())
            except OSError:
                return {'error': 'Không ghi được lần kiểm két vào kho.'}
            return {'msg': 'Đã ghi lần kiểm két. Máy so với tồn quỹ trong sổ quỹ tới hết hôm nay; kết quả hiện trên thẻ sau ít giây.', 'hoi_ngay': True}
        if lenh == 'hoi':
            return {'msg': 'Đang hỏi ngân hàng, kết quả hiện sau ít giây.', 'hoi_ngay': True}
        if lenh == 'mo-khoa' and self.mo_khoa:
            self.mo_khoa()
            return {'msg': 'Đã mở thư mục cấu hình trên màn hình máy host. Tạo trong đó file sepay.khoa, một dòng duy nhất là khoá API của SePay.', 'hoi_ngay': True}
        if lenh == 'xem' and self.mo:
            p = os.path.join(self.thu, cong.BAO_CAO)
            if not os.path.isfile(p):
                return {'error': 'Chưa có biến động nào được ghi.'}
            self.mo(p)
            return {'msg': 'Đã mở trang biến động ngân hàng trên màn hình máy host.'}
        return Phong.lam(self, lenh, tt)

    def bao_cao(self, tt):
        if not tt.get('tong'):
            return ''
        return 'Ngân hàng: hôm qua ghi %d khoản, %s' % (tt.get('hom_qua') or 0, ('%d khoản đang chờ giải trình' % tt['cho']) if tt.get('cho') else 'mọi khoản đã được giải trình')
