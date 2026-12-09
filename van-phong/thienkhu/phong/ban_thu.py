# -*- coding: utf-8 -*-
"""Phòng phát hành thử: bản Bàn Việc mới tới bàn thử trước, đủ 24 giờ ổn mới mở cho mọi bàn (contracts/phat-hanh-thu.md mục 2).

Phòng không biết kho, trạng thái chung hay máy chủ: mọi việc đụng đĩa đi qua hàm tiêm từ may_chu/phong.py, chỉ gọi trong kiem và lam.
"""
import re
import time

from thienkhu import mien
from thienkhu.phong import Phong


class BanThu(Phong):
    ma = 'ban-thu'
    ten = 'Phát hành thử'
    vai_tro = 'Đưa bản Bàn Việc mới tới bàn thử trước, đủ 24 giờ ổn mới mở cho mọi bàn.'
    icon = 'mui'
    nhip = 300
    noi = 'brain'

    def __init__(self, quan_sat, doc_luot_may_chu, sua_luot, tep_cai_lech, dat_lai, mo, tu_mo_bat, chon, kiem_so, nhan, doi_chieu,
                 thu_truoc=lambda: True):
        self.quan_sat, self.doc_luot_may_chu, self.sua_luot = quan_sat, doc_luot_may_chu, sua_luot
        self.tep_cai_lech, self.dat_lai, self.mo, self.tu_mo_bat = tep_cai_lech, dat_lai, mo, tu_mo_bat
        self.chon, self.kiem_so, self.nhan, self.doi_chieu = chon, kiem_so, nhan, doi_chieu
        self.thu_truoc = thu_truoc
        self._da_doi_chieu = False

    def dau(self):
        return mien.luot_thu_trang_thai({}, 'mac_dinh', 0, '', '', False, False)

    def kiem(self, truoc, now):
        dc = None
        if not self._da_doi_chieu:              # lượt dang-mo mồ côi: đúng một lần sau khi máy chủ khởi động (CHK025)
            self._da_doi_chieu = True
            dc = self.doi_chieu()
        bat = self.tu_mo_bat()
        luot, nguon = self.doc_luot_may_chu()
        qs = None
        if luot and luot.get('tt') in mien.LT_CHUA_XONG and luot['tt'] != 'dang-mo':
            qs = self.quan_sat(now)
            if qs is not None:
                ma, viec = (luot['ban'], luot['giu_luc']), []

                def buoc(d):
                    if (d.get('ban'), d.get('giu_luc')) != ma:      # sổ đã sang lượt khác sau lần quan sát
                        return None
                    L, v = mien.luot_thu_buoc(d, qs, now, bat)
                    viec[:] = v
                    return L
                luot, nguon = self.sua_luot(buoc)
                if 'dat-lai' in viec:
                    kq = self.dat_lai()
                    luot, nguon = self.sua_luot(lambda d: mien.luot_thu_dat(d, kq, now) if (d.get('ban'), d.get('giu_luc')) == ma else None)
        tl = bool(luot and luot.get('tt') == 'da-mo' and luot.get('ly_do') == 'mo-tep-cai-hong' and self.tep_cai_lech())
        _ten, cb = self.chon()
        tt = mien.luot_thu_trang_thai(luot, nguon, now, self.kiem_so(), cb, bat, tl, self.thu_truoc())
        tt['cho_mo'] = bool(qs and qs.get('cho_mo'))       # B60: bàn thử có bản mới mà đang mở cửa sổ Bàn Việc, chờ cập nhật
        vua_mo = isinstance(truoc, dict) and truoc.get('tt') in mien.LT_CHUA_XONG and (truoc.get('ban'), truoc.get('g')) == (tt['ban'], tt['g'])
        if tt['tt'] == 'da-mo' and (dc == 'da-mo' or vua_mo):
            self.nhan(self._da_mo(tt))
        return tt

    @staticmethod
    def _da_mo(tt):
        vi = {'tu-mo': ' sau 24 giờ ổn ở bàn thử %s' % tt['ban_thu'], 'lenh-mo': ' theo lệnh người điều hành'}.get(tt['ly_do'], '')
        them = ' Tệp cài cho máy mới chưa làm lại; máy chủ làm lại ở lượt tự phát hành sau.' if tt['ly_do'] == 'mo-tep-cai-hong' else ''
        return 'Máy chủ đã mở Bàn Việc %s cho mọi bàn%s; các bàn tự lên bản này.%s' % (mien.ban_chu(tt['ban']), vi, them)

    def can_de_y(self, tt, now):
        return mien.luot_thu_can_de_y(tt, self.ten)

    _XONG = {'da-mo': 'Bàn Việc %s đã mở cho mọi bàn.', 'thoi': 'Đã thôi Bàn Việc %s: máy chủ không đưa bản này tới các bàn khác.',
             'thay-bang-ban-moi': 'Lượt thử Bàn Việc %s kết thúc: mã trên máy chủ đã có bản mới hơn.',
             'phat-tay': 'Lượt thử Bàn Việc %s kết thúc: bản đang phát hành đã được phát hành tay.'}

    def su_kien(self, truoc, tt, now):
        """Một dòng khi lượt thử đổi trạng thái (bắt đầu, dừng, trở lại, mở, thôi, thay, phát tay). Lần hỏi thăm đầu sau khởi động: không."""
        if not isinstance(truoc, dict) or type(tt.get('ban')) is not int:
            return []
        k = ('ban', 'g', 'tt', 'ly_do')
        if tuple(truoc.get(x) for x in k) == tuple(tt.get(x) for x in k):
            return []
        if tt['tt'] == 'thay-bang-ban-moi' and tt.get('ly_do') == 'phat-thang':
            return ['Lượt thử Bàn Việc %s kết thúc: máy chủ thôi thử trước, phát thẳng bản mới nhất tới mọi bàn.' % mien.ban_chu(tt['ban'])]
        if tt['tt'] in self._XONG:
            return [self._XONG[tt['tt']] % mien.ban_chu(tt['ban'])]
        return ['Bàn Việc %s.' % mien.luot_thu_the(tt, self.ten)['text']]

    def nghi(self, tt):
        return 30 if tt.get('tt') == 'dang-mo' else self.nhip

    def hen(self, tt, now):
        return ['tu-mo'] if tt.get('tt') == 'dang-thu' and tt.get('con_giay') == 0 and tt.get('tu_mo_bat') else []

    def the(self, tt, now):
        return mien.luot_thu_the(tt, self.ten)

    def lenh(self, tt):
        return mien.luot_thu_lenh(tt)

    def bao_cao(self, tt):
        return ('Phòng %s: %s.' % (self.ten, mien.luot_thu_the(tt, self.ten)['text'])) if self.lenh(tt) or tt.get('tt') == 'dang-mo' else ''

    def lam(self, lenh, tt, gia_tri=''):
        if lenh == 'tu-mo' and tt.get('tt') == 'dang-thu' and type(tt.get('ban')) is int and type(tt.get('g')) is int:
            return self.mo(tt['ban'], tt['g'], 'tu-mo')
        m = _LENH.match(lenh)               # mã lệnh đã khớp lenh() ở cửa trang; N, g lấy lại từ mã, không từ trang
        if not m:
            return Phong.lam(self, lenh, tt, gia_tri)
        n, g = int(m.group(2)), int(m.group(3))
        return self.mo(n, g, 'lenh-mo') if m.group(1) == 'mo' else self._thoi(n, g)

    def _thoi(self, n, g):
        ra = {}

        def sua(d):
            if d and (d.get('ban'), int(d.get('giu_luc') or 0)) == (n, g) and d.get('tt') in mien.LT_CHUA_XONG and d['tt'] != 'dang-mo':
                return dict(d, tt='thoi', ly_do='lenh-thoi', xong_luc=time.time())
            ra['loi'] = 'Lượt thử %s không còn (sổ đang ở %s); xem thẻ mới.' % (
                mien.ban_chu(n), ('%s, %s' % (mien.ban_chu(d.get('ban')), d.get('tt'))) if d else 'không có lượt thử')
            return None
        _moi, nguon = self.sua_luot(sua)
        if nguon == 'hong':
            return {'error': 'Sổ lượt thử hỏng: không thôi được; xem mục Cần để ý.', 'hoi_ngay': True}
        if 'loi' in ra:
            return {'error': ra['loi'], 'hoi_ngay': True}
        return {'msg': 'Đã thôi %s: máy chủ không đưa bản này tới các bàn khác. Bàn thử chưa lên %s vẫn có thể tự lên khi mở máy.'
                % (mien.ban_chu(n), mien.ban_chu(n)), 'hoi_ngay': True}


_LENH = re.compile(r'(mo|thoi)-([0-9]{1,6})-([0-9]{1,12})$')
