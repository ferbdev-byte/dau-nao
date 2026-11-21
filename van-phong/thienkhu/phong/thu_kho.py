# -*- coding: utf-8 -*-
"""Phòng Sao Lưu: chép kho ra cloud và ổ ngoài bằng rclone, thử khôi phục, giữ sổ từng lượt.

Đây là một toà có sẵn trên trang (mã `backup`): trang vẽ nó ở lô cố định, nên phòng này không nằm trong `server.PHONG`.
Vòng lặp chung của phòng ban chạy nó; sao lưu đêm là lịch hẹn giờ của chính phòng (`hen`), mỗi ngày một lần trong năm phút đầu của giờ đã đặt.
Sao lưu chỉ chép một chiều từ kho ra (`rclone copy`); bản cũ của file bị ghi đè được giữ trong `Kho-cu/<ngày-giờ>`.
Phòng không bao giờ xoá gì: không ở kho, không ở đích, kể cả khi gặp lỗi.

Mỗi nơi nhận (Google Drive `cloud`, ổ ngoài `ngoai`) có sổ riêng: lượt nào bắt đầu, kết thúc lúc nào, chép bao nhiêu file, đạt hay hỏng
và hỏng vì sao (mất mạng, hết chỗ, mất quyền, mất nơi nhận...). Đạt là rclone trả mã 0, không gì khác. Một nơi đạt không làm nơi kia đạt.
Sổ nằm trong `_DAU-NAO\\Nhat-ky\\sao-luu.json`, không có bí mật.

Sao lưu tự động hằng đêm chỉ chạy khi người điều hành đã bật, và chỉ cho nơi nhận đã thử khôi phục đạt (`thu_khoi_phuc`):
chép tệp kiểm tra (phòng tự ghi trước mỗi lượt) và điều lệ từ bản sao lưu về `Cho-xoa\\thu-khoi-phuc\\<lúc>`, so mã băm SHA-256, đọc thử.

Nối cloud: phòng chỉ bảo rclone mở trang đăng nhập của Google trong trình duyệt trên máy chủ. Người điều hành tự đăng nhập ở đó.
Phòng không bao giờ thấy mật khẩu hay mã truy cập: rclone tự cất mã trong file cấu hình của nó, ngoài kho, và phòng không đọc file đó.
"""
import datetime
import hashlib
import json
import os
import re
import threading
import time

from . import Phong, gio_chu, luc_truoc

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
_CHEP = re.compile(r': Copied \((?:new|replaced existing)\)')
_KIEM = re.compile(r'Checks:\s+(\d+)\s*/\s*(\d+)')
_LOI_SO = re.compile(r'Errors:\s+(\d+)')


def luat(ds):
    """Bộ lọc rclone theo thứ tự, luật đầu tiên khớp thì dùng: '+ mẫu' là chép, '- mẫu' là bỏ; mẫu không có dấu thì là bỏ."""
    return [x if x[:2] in ('+ ', '- ') else '- ' + x for x in (str(y) for y in ds) if x.strip()]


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


class ThuKho(Phong):
    ma, ten, mau, nhip, co_san = 'backup', 'Sao Lưu', '#e3a008', 3, True
    vai_tro = 'Phòng Sao Lưu: chép kho ra cloud và ổ ngoài'
    HAN_DANG_NHAP = 300      # giây chờ người điều hành đăng nhập Google trong trình duyệt
    HAN_CHEP = 6 * 3600      # một lượt chép quá sáu giờ thì dừng
    QUA_HAN = 26 * 3600      # lịch hằng đêm: quá 26 giờ chưa có lượt đạt là quá hạn
    GIU_LAN, GIU_THU = 60, 20
    # tệp thử khôi phục, theo đường dẫn trong kho: tệp kiểm tra phòng tự ghi trước mỗi lượt (so với mã băm lúc sao lưu), và điều lệ (không nhạy cảm)
    MAU = ('_DAU-NAO/Nhat-ky/kiem-sao-luu.txt', 'DIEU-LE.md')

    def __init__(self, kho, dich, nhat_ky, remote, bo_qua, chay, bao, nhan, bao_loi, chay_noi=None, gio=(22, 0), so=None, bo_qua_cloud=(),
                 chay_chep=None, con_song=None, noi_thu=None, remote_ma='', co_remote=None, oauth=None, ten_cong_ty=''):
        self.kho, self.dich, self.nhat_ky, self.remote = kho, dich, nhat_ky, remote
        self.loc, self.loc_cloud = luat(bo_qua), luat(bo_qua_cloud) + luat(bo_qua)    # nơi nhận cloud bỏ thêm những gì không được lên mạng
        self.chay, self.bao, self.nhan, self.bao_loi = chay, bao, nhan, bao_loi
        # dich() → (đường dẫn rclone hoặc None, có remote cloud không, (gốc ổ ngoài, nhãn) hoặc None)
        # chay(lệnh, hết giờ) → mã thoát; bao(loại, chữ) ghi nhật ký; nhan(chữ) báo người điều hành; bao_loi() ghi lỗi
        # chay_chep(lệnh, hết giờ, khi_chay) → mã thoát, gọi khi_chay(pid) ngay khi rclone chạy; ném TimeoutExpired khi quá giờ
        self.chay_chep = chay_chep or (lambda lenh, het_gio, khi_chay=None: self.chay(lenh, het_gio))
        self.con_song = con_song or (lambda pid: False)     # con_song(pid): rclone của lượt trước (trước khi máy chủ khởi động lại) còn chạy không
        self.khoa = threading.Lock()            # mỗi lúc chỉ một lượt sao lưu hay thử khôi phục
        # chay_noi(lệnh, hết giờ, thay_link) → mã thoát; ném TimeoutExpired khi quá giờ. thay_link(đường link) được gọi khi rclone in ra link đăng nhập
        self.chay_noi, self.khoa_noi = chay_noi, threading.Lock()
        self._noi = {'tt': '', 'loi': '', 'link': ''}   # tt: rỗng, 'dang-cho', 'xong' hoặc 'loi'
        self._dich, self._dich_luc, self._ma_ok = (None, False, None), 0, True
        self._ung_dung = False                          # đã có tệp ứng dụng Google riêng của công ty (chỉ biết có hay không, không giữ bí mật)
        self.gio, self._tu_dong = tuple(gio), None     # giờ sao lưu tự động mỗi đêm; ngày đã tới lượt tự động gần nhất
        self.so_tep = so                                # sổ sao lưu (JSON); None thì chỉ giữ trong bộ nhớ
        self.tep_chay = os.path.join(os.path.dirname(nhat_ky), 'sao-luu.dang-chay') if nhat_ky else ''   # dấu lượt đang chạy: {pid, dich, bat_dau}
        self.noi_thu = noi_thu or os.path.join(kho, '_DAU-NAO', 'Cho-xoa', 'thu-khoi-phuc')
        self.remote_ma, self.co_remote, self.oauth, self.ten_cong_ty = remote_ma, co_remote, oauth, ten_cong_ty
        self._so_khoa, self._dau_khoa, self._ngoai = threading.Lock(), threading.Lock(), False
        self.so = self._doc_so()

    # ---------- sổ ----------
    def _doc_so(self):
        so = {'v': 1, 'tu_dong': False, 'lan': [], 'thu': [], 'noi_voi': ''}
        if self.so_tep:
            try:
                with open(self.so_tep, encoding='utf-8') as f:
                    d = json.load(f)
                if isinstance(d, dict):
                    so.update({k: d[k] for k in so if k in d and isinstance(d[k], type(so[k]))})
            except (OSError, ValueError):
                pass
        return so

    def _ghi_so(self):
        if not self.so_tep:
            return
        try:
            os.makedirs(os.path.dirname(self.so_tep), exist_ok=True)
            with open(self.so_tep + '.tam', 'w', encoding='utf-8') as f:
                json.dump(self.so, f, ensure_ascii=False)
            os.replace(self.so_tep + '.tam', self.so_tep)
        except OSError:
            self.bao_loi()

    def _them(self, khoa, ban_ghi, giu):
        with self._so_khoa:
            self.so[khoa] = (self.so[khoa] + [ban_ghi])[-giu:]
            self._ghi_so()

    def _gan_nhat(self, ds, key, dat=None):
        for x in reversed(self.so[ds]):
            if x.get('dich') == key and (dat is None or bool(x.get('dat')) == dat):
                return x
        return None

    def thu_dat(self, key):
        """Lần thử khôi phục gần nhất từ nơi nhận này đạt chưa. Chưa đạt thì nơi đó chưa vào lịch tự động."""
        t = self._gan_nhat('thu', key)
        return bool(t and t.get('dat'))

    # ---------- lượt đang chạy, kể cả lượt có từ trước khi máy chủ khởi động lại ----------
    def _ghi_dau(self, key, bat_dau, auto):
        def ghi(pid):
            try:
                os.makedirs(os.path.dirname(self.tep_chay), exist_ok=True)
                with open(self.tep_chay, 'w', encoding='utf-8') as f:
                    json.dump({'pid': int(pid), 'dich': key, 'bat_dau': bat_dau, 'tu_dong': bool(auto)}, f)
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

    # ---------- trạng thái và thẻ ----------
    def dau(self):
        return {'installed': False, 'last': None, 'cloud': False, 'ext': None, 'running': False, 'noi': '', 'noi_loi': '', 'noi_link': '',
                'tu_dong': False, 'tiep': None, 'dich': {}, 'thu': None, 'ma_hoa': bool(self.remote_ma), 'ma_hoa_thieu': False, 'noi_voi': '', 'ung_dung': False}

    def _cloud_dung(self, cloud):
        """Remote cloud dùng được để chép: đã nối, và nếu đã bật mã hoá thì remote mã hoá cũng phải có."""
        if not cloud:
            return False
        if self.remote_ma and self.co_remote:
            self._ma_ok = bool(self.co_remote(self.remote_ma))
        return self._ma_ok

    def kiem(self, truoc, now):
        if now - self._dich_luc > 60:           # dò rclone và ổ ngoài mỗi phút một lần là đủ
            self._dich_luc, self._dich = now, self.dich()
            self._cloud_dung(bool(self._dich[1]))
            self._ngoai = self.ngoai_dang_chay()
            self._ung_dung = bool(self.oauth and self.oauth())
        tg = self._dich
        cloud = bool(tg[1]) and self._ma_ok
        co = {k: v for k, v in (('cloud', cloud), ('ngoai', bool(tg[2]))) if v}
        dich = {k: self._tom_tat(k, now) for k in co}
        oks = [d['ok'] for d in dich.values() if d['ok']]
        thu = self.so['thu'][-1] if self.so['thu'] else None
        lich = [k for k in dich if dich[k]['lich']]
        tiep = gio_ke(self.gio, now, self._tu_dong == datetime.datetime.fromtimestamp(now).date()) if lich else None
        return {'installed': bool(tg[0]), 'last': max(oks) if oks else None, 'cloud': cloud, 'ext': tg[2][1] if tg[2] else None,
                'running': self.khoa.locked() or self._ngoai,
                'noi': self._noi['tt'], 'noi_loi': self._noi['loi'], 'noi_link': self._noi['link'],
                'tu_dong': bool(self.so['tu_dong']), 'tiep': tiep, 'dich': dich,
                'thu': {'luc': thu['luc'], 'dich': thu['dich'], 'dat': bool(thu['dat']), 'chu': self._chu_thu(thu)} if thu else None,
                'ma_hoa': bool(self.remote_ma), 'ma_hoa_thieu': bool(tg[1]) and not self._ma_ok, 'noi_voi': self.so.get('noi_voi', ''),
                'ung_dung': self._ung_dung}

    def _tom_tat(self, key, now):
        ok, hong = self._gan_nhat('lan', key, True), self._gan_nhat('lan', key, False)
        moi = self._gan_nhat('lan', key)
        return {'nhan': NHAN[key], 'ok': ok['ket_thuc'] if ok else None, 'chep': ok.get('chep', 0) if ok else 0, 'kiem': ok.get('kiem') if ok else None,
                'loi': hong['ket_thuc'] if hong else None, 'chu_loi': chu_loi(hong) if hong else '', 'hong_gan_nhat': bool(moi and not moi.get('dat')),
                'thu_dat': self.thu_dat(key), 'lich': bool(self.so['tu_dong']) and self.thu_dat(key),
                'qua_han': bool(ok) and now - ok['ket_thuc'] > self.QUA_HAN}

    def _chu_thu(self, t):
        khop = sum(1 for x in t.get('tep', []) if x.get('khop'))
        return ('đạt' if t.get('dat') else 'không đạt') + ' (%d/%d tệp khớp mã băm SHA-256)' % (khop, len(t.get('tep', [])))

    def the(self, tt, now):
        if not tt.get('installed'):
            return {'st': 'off', 'off': True, 'text': 'Chưa cài rclone',
                    'detail': 'Chưa cài rclone nên kho chưa được sao lưu. Xem docs\\HUONG-DAN-SAO-LUU.md.'}
        dich = tt.get('dich') or {}
        if tt.get('ma_hoa_thieu'):
            st, chu = 'wait', 'Đã bật mã hoá nhưng chưa có remote mã hoá'
        elif not dich:
            st, chu = 'wait', 'Đã cài rclone, chưa có nơi nhận bản sao lưu'
        elif any(d['hong_gan_nhat'] for d in dich.values()):
            k = next(k for k, d in dich.items() if d['hong_gan_nhat'])
            st, chu = 'wait', 'Lần sao lưu gần nhất lên %s hỏng: %s' % (NHAN[k], dich[k]['chu_loi'])
        elif not tt.get('last'):
            st, chu = 'wait', 'Đã có nơi nhận, chưa có bản sao lưu nào'
        elif not any(d['thu_dat'] for d in dich.values()):
            st, chu = 'wait', 'Có bản sao lưu, chưa thử khôi phục'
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
                elif tt.get('ma_hoa_thieu'):
                    chua = 'đã nối nhưng chưa có remote mã hoá nên chưa chép gì lên'
                else:
                    chua = 'chưa nối; ' + ('đã thấy ứng dụng Google riêng của công ty (google-oauth.json), lần nối sẽ dùng ứng dụng này' if tt.get('ung_dung')
                                          else 'chưa thấy tệp google-oauth.json nên lần nối sẽ dùng ứng dụng chung của rclone, sắp bị ngừng')
                ct.append('%s: %s.' % (hoa(NHAN[k]), chua))
                continue
            ten = NHAN[k] + (' (mã hoá)' if k == 'cloud' and tt.get('ma_hoa') else '') + ((' ' + tt['ext']) if k == 'ngoai' and tt.get('ext') else '')
            ct.append('%s: %s%s%s.' % (hoa(ten),
                                        ('đạt gần nhất %s, chép %d tệp' % (gio_ngay(d['ok']), d['chep'])) if d['ok'] else 'chưa có lượt đạt',
                                        ('; hỏng gần nhất %s: %s' % (gio_ngay(d['loi']), d['chu_loi'])) if d['loi'] else '',
                                        '' if d['thu_dat'] else '; chưa thử khôi phục'))
        thu = tt.get('thu')
        if thu:
            ct.append('Thử khôi phục gần nhất %s từ %s: %s.' % (gio_ngay(thu['luc']), NHAN.get(thu['dich'], ''), thu['chu']))
        if tt.get('tiep'):
            ct.append('Lần tự động kế tiếp: %s.' % gio_ngay(tt['tiep']))
        elif tt.get('tu_dong'):
            ct.append('Sao lưu tự động đang bật, nhưng chưa nơi nhận nào đang nối đã thử khôi phục đạt.')
        else:
            ct.append('Sao lưu tự động lúc %s đang tắt: %s.' % (gio_chu(self.gio), 'bấm Bật sao lưu tự động' if any(d['thu_dat'] for d in dich.values())
                                                                else 'bật được sau khi thử khôi phục đạt'))
        if tt.get('cloud') and tt.get('noi_voi') == 'chung':
            ct.append('Google Drive đang nối qua ứng dụng chung của rclone, sắp bị ngừng: nên nối lại bằng ứng dụng Google riêng của công ty.')
        ct.append('Bản cũ của file bị sửa nằm trong Kho-cu. Không bao giờ xoá gì. Nhật ký: C:\\rclone\\backup.log.')
        return {'st': st, 'off': False, 'text': chu, 'detail': ' '.join(ct)}

    def hen(self, tt, now):
        """Sao lưu tự động: một lần mỗi ngày, trong năm phút đầu của giờ đã đặt, khi người điều hành đã bật và có nơi nhận đã thử khôi phục đạt."""
        d = datetime.datetime.fromtimestamp(now)
        if not self.gio <= (d.hour, d.minute) < (self.gio[0], self.gio[1] + 5) or self._tu_dong == d.date():
            return []
        self._tu_dong = d.date()
        return ['sao-luu-tu-dong'] if any(x.get('lich') for x in (tt.get('dich') or {}).values()) else []

    def lenh(self, tt):
        ds = [('sao-luu', 'Sao lưu ngay')]
        if any(d.get('ok') for d in (tt.get('dich') or {}).values()):
            ds.append(('thu-khoi-phuc', 'Thử khôi phục'))
        if tt.get('tu_dong'):
            ds.append(('tat-tu-dong', 'Tắt sao lưu tự động'))
        elif any(d.get('thu_dat') for d in (tt.get('dich') or {}).values()):
            ds.append(('bat-tu-dong', 'Bật sao lưu tự động'))
        return ds + ([('ngat-drive', 'Ngắt Google Drive')] if tt.get('cloud') else [('noi-drive', 'Đăng nhập Google Drive')])

    def lam(self, lenh, tt, gia_tri=''):
        lam = {'sao-luu': self.sao_luu, 'noi-drive': self.noi_drive, 'ngat-drive': self.ngat_drive, 'sao-luu-tu-dong': lambda: self.sao_luu(True),
               'thu-khoi-phuc': self.thu_khoi_phuc, 'bat-tu-dong': lambda: self.dat_tu_dong(True), 'tat-tu-dong': lambda: self.dat_tu_dong(False)}.get(lenh)
        return lam() if lam else Phong.lam(self, lenh, tt)

    # ---------- nối và ngắt Google Drive ----------
    def noi_drive(self):
        """Nối Google Drive làm nơi nhận bản sao lưu. rclone mở trang đăng nhập của Google trong trình duyệt trên máy chủ.

        Phạm vi xin là drive.file: rclone thấy và sửa được mọi file do chính ứng dụng (client OAuth) đó tạo trong tài khoản, không thấy
        phần còn lại của Drive. Quyền không gói trong một thư mục; vì vậy sao lưu nên dùng một tài khoản Google riêng chỉ để sao lưu.
        Có tệp ứng dụng Google riêng của công ty (oauth()) thì nối bằng ứng dụng đó: ứng dụng chung của rclone đang bị Google ngừng."""
        rc, cloud, _ext = self.dich()
        if not rc:
            return {'error': 'Chưa cài rclone trên máy host.'}
        if cloud:
            return {'msg': 'Google Drive đã nối rồi. Muốn đổi tài khoản thì ngắt trước rồi đăng nhập lại.'}
        if not self.chay_noi or not self.khoa_noi.acquire(blocking=False):
            return {'error': 'Đang chờ đăng nhập Google trong trình duyệt trên máy host. Đăng nhập cho xong, hoặc chờ %d phút rồi bấm lại.' % (self.HAN_DANG_NHAP // 60)}
        self._noi = {'tt': 'dang-cho', 'loi': '', 'link': ''}
        ung_dung = self.oauth() if self.oauth else None
        lenh = [rc, 'config', 'create', self.remote, 'drive', 'scope=drive.file']
        if ung_dung:
            lenh += ['client_id=' + ung_dung[0], 'client_secret=' + ung_dung[1]]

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
                    self.so['noi_voi'] = 'rieng' if ung_dung else 'chung'
                    self._ghi_so()
            self._dich_luc = 0
            self._noi = {'tt': 'loi' if loi else 'xong', 'loi': loi, 'link': ''}
            self.khoa_noi.release()
            self.bao('backup', ('Nối Google Drive chưa xong: ' + loi) if loi else
                     'Phòng Sao Lưu đã nối Google Drive (%s). Chưa sao lưu gì: bấm Sao lưu ngay rồi thử khôi phục' %
                     ('ứng dụng Google riêng của công ty' if ung_dung else 'ứng dụng chung của rclone'))

        threading.Thread(target=work, daemon=True).start()
        return {'msg': 'Trình duyệt trên máy host đang mở trang đăng nhập của Google. Chọn đúng tài khoản Google dành riêng cho sao lưu, '
                       'rồi bấm cho phép; xong thì trang này tự báo.'}

    def ngat_drive(self):
        """Gỡ Google Drive khỏi rclone trên máy chủ. Không xoá gì trên Drive."""
        rc, cloud, _ext = self.dich()
        if not rc or not cloud:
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
        self.bao('backup', 'Người điều hành ngắt Google Drive khỏi máy chủ. Các bản sao lưu đã có trên Drive vẫn nằm đó')
        return {'msg': 'Đã ngắt Google Drive. Các bản sao lưu đã có trên Drive vẫn nằm đó; máy chủ không còn vào được. '
                       'Muốn thu hồi hẳn quyền thì gỡ ứng dụng trong phần bảo mật của tài khoản Google.'}

    # ---------- sao lưu ----------
    def _goc(self, key, ext):
        """Gốc bản sao lưu ở một nơi nhận, dạng rclone hiểu."""
        if key == 'cloud':
            return (self.remote_ma or self.remote) + ':'
        return ext[0] + 'SaoLuu\\'

    def _viec(self, cloud, ext):
        ra = []
        if cloud:
            g = self._goc('cloud', ext)
            ra.append(('cloud', g + 'Kho', g + 'Kho-cu/', self.loc_cloud))
        if ext:
            g = self._goc('ngoai', ext)
            ra.append(('ngoai', g + 'Kho', g + 'Kho-cu\\', self.loc))
        return ra

    def _ghi_mau(self):
        """Ghi tệp kiểm tra trước mỗi lượt (không có gì riêng tư): thử khôi phục so tệp này với mã băm lúc sao lưu."""
        p = os.path.join(self.kho, *self.MAU[0].split('/'))
        if not os.path.isdir(self.kho):
            return None
        try:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'w', encoding='utf-8') as f:
                f.write('Tệp kiểm tra sao lưu%s. Ghi lúc %s. Mã kiểm tra: %s.\n'
                        % ((' của ' + self.ten_cong_ty) if self.ten_cong_ty else '', datetime.datetime.now().strftime('%H:%M:%S %d/%m/%Y'), os.urandom(8).hex()))
            return bam(p)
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

    def sao_luu(self, auto=False):
        rc, cloud, ext = self.dich()
        cloud = self._cloud_dung(cloud)
        if not rc:
            return {'error': 'Chưa cài rclone trên máy host.'}
        if not cloud and not ext:
            return {'error': 'Chưa có nơi nhận bản sao lưu: rclone chưa có remote tên "%s" và chưa cắm ổ ngoài có nhãn SAOLUU. Xem docs\\HUONG-DAN-SAO-LUU.md.' % self.remote}
        viec = self._viec(cloud, ext)
        if auto:        # lịch hằng đêm chỉ chép ra nơi nhận đã thử khôi phục đạt, và chỉ khi người điều hành đã bật
            viec = [v for v in viec if self.so['tu_dong'] and self.thu_dat(v[0])]
            if not viec:
                return {'error': 'Sao lưu tự động chưa bật cho nơi nhận nào.'}
        if self.ngoai_dang_chay():
            return {'error': 'Lượt sao lưu bắt đầu trước khi máy chủ khởi động lại vẫn đang chạy; chờ nó xong.'}
        if not self.khoa.acquire(blocking=False):
            return {'error': 'Phòng Sao Lưu đang chép dở hay đang thử khôi phục, chờ xong lượt này đã.'}
        threading.Thread(target=self._chay_luot, args=(rc, viec, auto), daemon=True).start()
        return {'msg': 'Phòng Sao Lưu bắt đầu chép kho ra ' + ' và '.join(NHAN[v[0]] + ((' ' + ext[1]) if v[0] == 'ngoai' else '') for v in viec) + '.'}

    def _chay_luot(self, rc, viec, auto):
        res, hong = [], []
        try:
            os.makedirs(os.path.dirname(self.nhat_ky), exist_ok=True)       # rclone không tự tạo thư mục nhật ký
            mau = self._ghi_mau()
            ngay = datetime.datetime.now().strftime('%Y-%m-%d-%H%M')
            for key, dst, cu, loc in viec:
                bat_dau, tu = time.time(), self._co_nhat_ky()
                ma, loai = None, ''
                lenh = [rc, 'copy', self.kho, dst, '--backup-dir', cu + ngay, '--log-file', self.nhat_ky, '--log-level', 'INFO', '--transfers', '4',
                        '--ignore-case'] + [x for r in loc for x in ('--filter', r)]
                try:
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
                       'chep': so['chep'], 'kiem': so['kiem'], 'loi': so['loi'], 'tu_dong': bool(auto), 'mau_sha': mau, 'cu': cu + ngay}
                self._them('lan', lan, self.GIU_LAN)
                ten = NHAN[key]
                if lan['dat']:
                    res.append('%s xong (%s đến %s, chép %d tệp%s)' % (ten, gio_ngay(bat_dau)[:5], gio_ngay(lan['ket_thuc'])[:5], lan['chep'],
                                                                      (', %d tệp đã có' % lan['kiem']) if lan['kiem'] is not None else ''))
                else:
                    hong.append('%s LỖI: %s' % (ten, chu_loi(lan)))
                    res.append(hong[-1])
        except Exception:
            self.bao_loi()
            hong.append('gặp lỗi, xem server.log')
            res.append(hong[-1])
        finally:
            self.khoa.release()
        self.bao('backup', 'Phòng Sao Lưu chép kho' + (' tự động %s' % gio_chu(self.gio) if auto else '') + ': ' + '; '.join(res))
        if hong:
            self.nhan('Sao lưu có lỗi: ' + '; '.join(hong))

    # ---------- thử khôi phục ----------
    def thu_khoi_phuc(self, key=None):
        """Chép tệp kiểm tra và điều lệ từ bản sao lưu về một thư mục mới trong Cho-xoa, so mã băm SHA-256 và đọc thử. Không ghi đè gì."""
        rc, cloud, ext = self.dich()
        cloud = self._cloud_dung(cloud)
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
        return {'msg': 'Đang thử khôi phục %d tệp từ %s về %s.' % (len(self.MAU), NHAN[key], self.noi_thu)}

    def _thu(self, rc, key, ext, lan):
        try:
            self._thu_lam(rc, key, ext, lan)
        finally:
            self.khoa.release()

    def _thu_lam(self, rc, key, ext, lan):
        luc, tep, noi = time.time(), [], ''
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
                    elif os.path.isfile(goc_tep) and os.path.getmtime(goc_tep) <= lan['bat_dau']:
                        t['sha_goc'] = bam(goc_tep)                  # tệp gốc chưa sửa từ lúc sao lưu
                    else:
                        t['ghi'] = 'tệp gốc đã sửa sau lượt sao lưu, không so được'
                    t['khop'] = (t['sha_goc'] == t['sha_ve']) if t['sha_goc'] else None
                else:
                    t['ghi'] = 'không chép về được'
                tep.append(t)
        except Exception:
            self.bao_loi()
        dat = bool(tep) and all(t['ve'] and t['doc_duoc'] and t['khop'] is not False for t in tep) and any(t['khop'] for t in tep)
        thu = {'luc': luc, 'dich': key, 'dat': dat, 'noi': noi, 'tu_lan': lan['bat_dau'], 'tep': tep}
        self._them('thu', thu, self.GIU_THU)
        chu = 'Thử khôi phục từ %s (bản %s) %s; tệp về nằm ở %s' % (NHAN[key], gio_ngay(lan['ket_thuc']), self._chu_thu(thu), noi)
        self.bao('backup', chu)
        if not dat:
            self.nhan(chu)

    def dat_tu_dong(self, bat):
        """Bật hay tắt sao lưu tự động hằng đêm. Chỉ bật được khi đã có lần thử khôi phục đạt."""
        if bat and not any(self.thu_dat(k) for k in NHAN):
            return {'error': 'Chưa có lần thử khôi phục nào đạt. Sao lưu ngay, thử khôi phục cho đạt rồi mới bật sao lưu tự động.'}
        with self._so_khoa:
            self.so['tu_dong'] = bool(bat)
            self._ghi_so()
        self.bao('backup', 'Người điều hành %s sao lưu tự động lúc %s' % ('bật' if bat else 'tắt', gio_chu(self.gio)))
        return {'msg': ('Đã bật sao lưu tự động lúc %s hằng đêm cho nơi nhận đã thử khôi phục đạt.' if bat else 'Đã tắt sao lưu tự động lúc %s.') % gio_chu(self.gio)}

    def bao_cao(self, tt):
        dich = tt.get('dich') or {}
        if not tt.get('installed'):
            return 'Sao lưu: chưa cài rclone, kho chưa được sao lưu'
        if not dich:
            return 'Sao lưu: chưa có nơi nhận'
        return 'Sao lưu: ' + '; '.join('%s %s' % (d['nhan'], ('đạt ' + gio_ngay(d['ok'])) if d['ok'] else 'chưa có lượt đạt')
                                       + ((', hỏng ' + gio_ngay(d['loi']) + ': ' + d['chu_loi']) if d['hong_gan_nhat'] else '') for d in dich.values()) \
            + ('' if tt.get('tu_dong') else '; sao lưu tự động đang tắt')
