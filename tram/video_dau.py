# -*- coding: utf-8 -*-
"""B133: video hướng dẫn bắt buộc xem lần đầu mở Bàn Việc, phần Bàn Việc (docs/GIAO-THUC.md mục 22).

Máy chủ chọn video cho bàn (bản đầy đủ, bản nhân viên, hay không cần) và giữ sổ bàn nào xem xong lúc nào. Bàn Việc chỉ:
- hỏi qua kênh bàn (tin video_tt), tải tệp về %LOCALAPPDATA%\\BanViec\\video (POST /ban/video), kiểm mã băm rồi mới dùng;
- cho trang phát tệp đó ở /huong-dan-ban-viec.mp4 và biết trạng thái qua xem();
- báo máy chủ khi xem hết (video_xong) hay khi video lỗi (video_loi). Lỗi, chưa tải xong, mất kênh: không khoá trang.
Máy chủ đã ghi xong thì cài lại máy cũng không phải xem lại."""
import hashlib
import os
import tempfile
import threading
import time

import ghi_an_toan as gat

NHIP = 60                  # giây giữa hai lần hỏi máy chủ khi chưa xong
TOI_DA = 300 * 1024 * 1024


def _kenh():
    try:
        import kenh
        return kenh
    except ImportError:
        return None


class VideoDau:
    def __init__(self, goc=None, kenh=None, thu_muc=''):
        self.goc = goc or os.path.join(os.environ.get('LOCALAPPDATA') or tempfile.gettempdir(), 'BanViec', 'video')
        self.hop = os.path.join(thu_muc, '_hop-thu', 'video') if thu_muc else ''      # B138: máy chủ đặt video ở đây (Syncthing chở, như Tram.exe)
        self._bam = {}         # đường -> (giờ sửa, cỡ, sha256): băm tệp hộp thư một lần
        self.k = kenh or _kenh()
        self.lk = threading.Lock()
        self.so = gat.doc_json(self._p('so.json'))[0] if os.path.exists(self._p('so.json')) else {}
        if not isinstance(self.so, dict):
            self.so = {}
        self.tt = {'can': '', 'loai': '', 'sha': '', 'xong': False}     # lần hỏi máy chủ gần nhất; can: phải xem, loai: video để tải (B135)
        self.loi = ''
        self.tai = 0           # số byte của lượt tải đang chạy (0: không tải)

    def _p(self, *p):
        return os.path.join(self.goc, *p)

    def _sha_hop(self, loai):
        """Mã băm của _hop-thu/video/<loai>.mp4 khi có (băm lại chỉ khi tệp đổi), không thì ''."""
        if not self.hop or loai not in ('day-du', 'nhan-vien'):
            return ''
        p = os.path.join(self.hop, loai + '.mp4')
        try:
            st = os.stat(p)
        except OSError:
            return ''
        k = (st.st_mtime, st.st_size)
        if self._bam.get(p, (None,))[:2] != k:
            h = hashlib.sha256()
            with open(p, 'rb') as f:
                for b in iter(lambda: f.read(1 << 20), b''):
                    h.update(b)
            self._bam[p] = k + (h.hexdigest(),)
        return self._bam[p][2]

    def _tu_hop(self, loai, sha):
        """Tệp video trong hộp thư khớp sha, không thì None."""
        try:
            return os.path.join(self.hop, loai + '.mp4') if sha and self._sha_hop(loai) == sha else None
        except OSError:
            return None

    def tep(self):
        """Tệp video khớp mã băm máy chủ kể: bản hộp thư (B138) hay bản đã tải qua kênh; không thì None."""
        h = self._tu_hop(self.tt['loai'], self.tt['sha'])
        if h:
            return h
        p = self._p('video.mp4')
        return p if self.tt['sha'] and self.so.get('sha') == self.tt['sha'] and os.path.isfile(p) else None

    def _luu(self):
        os.makedirs(self.goc, exist_ok=True)
        gat.ghi_json(self._p('so.json'), self.so, ma_hoa='utf-8', ensure_ascii=False)

    def xem(self):
        """Cho trang: can ('' là không khoá), loai (video của bàn), co (tệp sẵn sàng), xong (đã xem hết), vi_tri (giây đang xem dở),
        tai (phần trăm đang tải, None khi không tải), loi (vì sao chưa có video, lời cho người đọc)."""
        with self.lk:
            tai = None
            if self.tai:
                try:
                    tam = self._p('video.tai') if os.path.exists(self._p('video.tai')) else self._p('thu.tai')
                    tai = min(99, int(os.path.getsize(tam) * 100 / self.tai))
                except OSError:
                    tai = 0
            xong = bool(self.tt['xong'] or (self.so.get('xong') and self.so.get('xong') == self.tt['sha']))
            hong = bool(self.so.get('loi')) and self.so.get('loi') == self.tt['sha']      # tệp này đã báo lỗi phát: không khoá lại
            return {'can': self.tt['can'], 'loai': self.tt['loai'], 'co': bool(self.tep()) and not hong, 'xong': xong,
                    'vi_tri': float(self.so.get('vi_tri') or 0), 'tai': tai, 'loi': '' if self.tep() else self.loi,
                    'thu': {l: bool(self.tep_thu(l)) for l in (self.tt.get('thu') or {})}}      # B136: bản xem thử nào đã sẵn trên máy

    def _gui(self, loai, d):
        try:
            return self.k.gui(loai, d) if self.k else {'error': 'Không có kênh.'}
        except Exception as e:      # kênh chưa nối (LoiKenh), rớt mạng: thử lại lượt sau
            return {'error': str(e)}

    def luot(self):
        """Một lượt: hỏi máy chủ, tải tệp khi cần. Trả True khi không còn việc (đã xong hay bàn không cần video)."""
        r = self._gui('video_tt', {})
        if r.get('error'):      # B138: ngoài mạng công ty: theo phiếu máy chủ đặt trong hộp thư cùng tệp video
            r = gat.doc_json(os.path.join(self.hop, 'video.json'), {})[0] if self.hop else {}
            r = r if isinstance(r, dict) and r.get('sha') else {}
            if not r:
                self.loi = 'Video hướng dẫn đang về máy, chờ vài phút. Bàn Việc tự kiểm lại mỗi phút.'
                return False
            r = dict(r, hop=True)
        ok = ('day-du', 'nhan-vien')
        with self.lk:
            can = r.get('can') if r.get('can') in ok else ''
            self.tt = {'can': can, 'loai': r.get('loai') if r.get('loai') in ok else can, 'sha': str(r.get('sha') or ''), 'xong': r.get('xong') is True}
        if self.so.get('bao') and not self.tt['xong'] and self._gui('video_xong', {'sha': self.so.get('xong')}).get('ok'):
            with self.lk:           # xem hết lúc mất kênh: lượt này mới báo được
                self.so.pop('bao', None)
                self.tt['xong'] = True
                self._luu()
        if self.tt['loai'] and not self.tt['sha']:
            self.loi = 'Công ty chưa có video hướng dẫn. Báo người điều hành.'
        if not self.tt['loai'] or not self.tt['sha'] or self.tep():
            return (bool(self.tep()) or not self.tt['loai']) and self._tai_thu(r.get('thu'), r.get('hop'))
        co = r.get('co')
        kc = self.k._K.get('k') if self.k else None
        if r.get('hop') or not isinstance(co, int) or not 0 < co <= TOI_DA or not kc or not kc.phien:
            self.loi = 'Video hướng dẫn đang về máy, chờ vài phút. Bàn Việc tự kiểm lại mỗi phút.'
            return False
        os.makedirs(self.goc, exist_ok=True)
        tam = self._p('video.tai')
        self.tai, self.loi = co, ''
        try:
            code, _ = kc._goi('/ban/video', {}, ra_tep=tam, het_gio=600)
            h = hashlib.sha256()
            with open(tam, 'rb') as f:
                for b in iter(lambda: f.read(1 << 20), b''):
                    h.update(b)
            if code != 200 or h.hexdigest() != self.tt['sha']:
                raise OSError('Tệp video tải về bị lỗi giữa đường (mã %s). Bàn Việc tự tải lại sau một phút.' % code)
            gat.thay_tam(tam, self._p('video.mp4'))
            with self.lk:
                self.so = {'sha': self.tt['sha'], 'vi_tri': 0}
                self._luu()
        except Exception as e:
            self.loi = str(e)[:200] if isinstance(e, OSError) and 'giữa đường' in str(e) else 'Tải video chưa được: %s. Bàn Việc tự thử lại sau một phút.' % str(e)[:150]
            try:
                os.remove(tam)
            except OSError:
                pass
        finally:
            self.tai = 0
        return False

    # ---- B136: bàn người điều hành xem thử như sếp, như nhân viên: máy chủ kể {loại: {sha, co}}, máy tải cả hai ----
    def tep_thu(self, loai):
        """Tệp video xem thử của loại đó khi đã có, không thì None. Trùng video chính của bàn thì dùng luôn tệp đó, không tải hai lần."""
        x = (self.tt.get('thu') or {}).get(loai) or {}
        if x.get('sha') and x['sha'] == self.tt['sha'] and self.tep():
            return self.tep()
        h = self._tu_hop(loai, x.get('sha'))
        if h:
            return h
        p = self._p('thu-%s.mp4' % loai)
        return p if loai in ('day-du', 'nhan-vien') and x.get('sha') and (self.so.get('thu') or {}).get(loai) == x['sha'] and os.path.isfile(p) else None

    def _tai_thu(self, thu, hop=False):
        """Tải một bản xem thử còn thiếu mỗi lượt. True khi không còn bản nào phải tải."""
        thu = {l: x for l, x in (thu.items() if isinstance(thu, dict) else []) if l in ('day-du', 'nhan-vien') and isinstance(x, dict)
               and isinstance(x.get('sha'), str) and isinstance(x.get('co'), int) and 0 < x['co'] <= TOI_DA}
        with self.lk:
            self.tt['thu'] = thu
        for l, x in thu.items():
            if self.tep_thu(l):
                continue
            kc = self.k._K.get('k') if self.k else None
            if hop:
                return False       # ngoài mạng công ty: chờ bản trong hộp thư
            if not kc or not kc.phien:
                return False
            tam = self._p('thu.tai')
            self.tai = x['co']
            try:
                code, _ = kc._goi('/ban/video', {'loai': l}, ra_tep=tam, het_gio=600)
                h = hashlib.sha256()
                with open(tam, 'rb') as f:
                    for b in iter(lambda: f.read(1 << 20), b''):
                        h.update(b)
                if code != 200 or h.hexdigest() != x['sha']:
                    raise OSError('mã băm không khớp')
                gat.thay_tam(tam, self._p('thu-%s.mp4' % l))
                with self.lk:
                    self.so['thu'] = dict(self.so.get('thu') or {}, **{l: x['sha']})
                    self._luu()
            except Exception:
                try:
                    os.remove(tam)
                except OSError:
                    pass
            finally:
                self.tai = 0
            return False
        return True

    def ghi(self, vi_tri=None, het=False, loi=None):
        """Trang báo: giây đang xem, đã xem hết, hay video lỗi. Lỗi thì báo máy chủ, không khoá."""
        if loi:
            with self.lk:
                self.so['loi'] = self.so.get('sha') or self.tt['sha']
                self._luu()
            self._gui('video_loi', {'loi': str(loi)[:200]})
            return {'ok': True}
        with self.lk:
            if het:
                self.so.update(xong=self.so.get('sha') or self.tt['sha'], vi_tri=0, bao=True)
            elif isinstance(vi_tri, (int, float)) and not isinstance(vi_tri, bool) and 0 <= vi_tri < 86400:
                self.so['vi_tri'] = round(float(vi_tri), 1)
            self._luu()
        if het and self._gui('video_xong', {'sha': self.so.get('xong')}).get('ok'):
            with self.lk:
                self.so.pop('bao', None)
                self.tt['xong'] = True
                self._luu()
        return {'ok': True, 'msg': 'Đã xem hết video. Mời bạn vào Bàn Việc.' if het else ''}


def vong(v, dung=None):
    """Hỏi tới khi xong; sau đó 30 phút hỏi lại một lần (máy chủ có thể đổi video)."""
    while not (dung and dung.is_set()):
        try:
            xong = v.luot()
        except Exception:
            xong = False
        time.sleep(1800 if xong else NHIP)
