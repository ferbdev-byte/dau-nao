# -*- coding: utf-8 -*-
"""Cửa giả lập Drive: làm thay rclone `copy` và `lsjson` trên một thư mục mẫu trong thư mục tạm, cắm vào phòng Tài Liệu Drive qua `chay`, `chay_ra`.
DriveGhiGia (cuối tệp): Drive giả nhận tệp cài cho link tải Bàn Việc (copyto giữ mã tệp, lsjson --stat --hash, link).

Chỉ bài kiểm và cong-cu/dien-tap-tri-thuc.py dùng, nạp theo đường dẫn tệp; máy chủ không nạp. Không mở tiến trình, không mạng, không đọc cấu hình.
Mọi đường dẫn đọc hay ghi phải nằm dưới thư mục tạm của hệ điều hành (tempfile.gettempdir()); Drive giả chỉ được đọc.

    cua = DriveGia(goc)
    TaiLieuDrive(kho, rclone=lambda: 'rclone', co_remote=lambda: True, remote='tailieu', chay=cua.chay, chay_ra=cua.chay_ra)

Cần `thienkhu` trên sys.path (thư mục van-phong), như mọi nơi đang dựng phòng Tài Liệu Drive.
"""
import hashlib
import json
import os
import shutil
import tempfile

from thienkhu import tai_lieu
from thienkhu.phong.drive import ma_hoa_ten


def duoi(cha, x):
    """Đúng khi x nằm dưới (hay chính là) thư mục cha, so theo thành phần đường dẫn sau realpath: thư mục cạnh có tên bắt đầu giống,
    hay .../cha/../ngoai, đều trượt."""
    try:
        t = os.path.normcase(os.path.realpath(os.path.abspath(cha)))
        return os.path.commonpath([t, os.path.normcase(os.path.realpath(os.path.abspath(x)))]) == t
    except (TypeError, ValueError, OSError):        # khác ổ đĩa, đường dẫn hỏng: coi là ngoài
        return False


def trong_tam(x):
    """Đúng khi x nằm dưới thư mục tạm của hệ điều hành."""
    return duoi(tempfile.gettempdir(), x)


def lien_ket(p):
    """Symlink hay thư mục nối (junction, Windows): cửa không đi theo, như rclone không có -L."""
    return os.path.islink(p) or getattr(os.path, 'isjunction', lambda _p: False)(p)


def ten_xa(ten):
    """Tên thật trên Drive của một file giả. Drive cho đặt tên có dấu hai chấm, dấu hỏi; ổ Windows thì không, nên file giả ghi chúng là %3A, %3F."""
    return ten.replace('%3A', ':').replace('%3F', '?')


def qua_loc(lenh, rel):
    """Luật --filter '+ /X/**' ... '- **' của rclone: chỉ file, thư mục con có phần đầu đường dẫn là một X mới qua; không có luật thì mọi thứ qua."""
    if '--filter' not in lenh:
        return True
    cho = [lenh[i + 1][3:-3] for i, x in enumerate(lenh[:-1]) if x == '--filter' and lenh[i + 1].startswith('+ /')]
    return rel.replace(os.sep, '/').split('/')[0] in cho


# Cờ cửa nhận: đúng những cờ phòng Tài Liệu Drive (thienkhu/phong/drive.py) gửi kèm copy, lsjson; công cụ diễn tập đi qua phòng đó.
# Cờ khác (--dry-run, --checksum, --max-depth...) là lệnh ngoài hợp đồng: cửa không làm được đúng nên từ chối, không giả là đã làm.
CO_GIA_TRI = {'--drive-export-formats', '--exclude', '--filter', '--log-file', '--log-level', '--drive-root-folder-id', '--drive-team-drive'}
CO_COPY = (CO_GIA_TRI | {'--backup-dir', '--files-from-raw', '--transfers'}, {'--drive-skip-shortcuts', '--ignore-case', '--no-traverse', '--drive-shared-with-me'})
CO_LSJSON = (CO_GIA_TRI, {'-R', '--files-only', '--dirs-only', '--no-mimetype', '--no-modtime', '--drive-skip-shortcuts', '--ignore-case', '--drive-shared-with-me'})


def dung_co(lenh, vi_tri, co):
    """Đúng khi từ `vi_tri` về sau chỉ có cờ trong co = (cờ kèm giá trị, cờ đứng một mình), và cờ kèm giá trị có đủ giá trị."""
    kem, mot = co
    i = vi_tri
    while i < len(lenh):
        if lenh[i] in kem and i + 1 < len(lenh):
            i += 2
        elif lenh[i] in mot:
            i += 1
        else:
            return False
    return True


def _nem(loi):
    raise loi


def _co(lenh, ten):
    return lenh[lenh.index(ten) + 1] if ten in lenh[:-1] else None


def _doc(p):
    with open(p, 'rb') as f:
        return f.read()


class MaDrive:
    """File ID giả cho Drive mẫu: mỗi file một mã cố định, đi theo file khi file đổi chỗ hay đổi tên (keo); thư mục theo đường dẫn."""

    def __init__(self):
        self.tep = {}

    def ma(self, duong):
        if duong not in self.tep:
            self.tep[duong] = 'F' + hashlib.sha1(('%s|%d' % (duong, len(self.tep))).encode('utf-8')).hexdigest()[:32]
        return self.tep[duong]

    def keo(self, cu, moi):
        self.tep[moi] = self.tep.pop(cu)

    def gan(self, lenh, ra):
        """Gắn mã vào kết quả rclone lsjson như Drive thật trả về."""
        if 'lsjson' not in lenh:
            return ra
        goc = next((x.split(':', 1)[1] for x in lenh if isinstance(x, str) and x.startswith('tailieu:')), '').strip('/')
        try:
            j = json.loads(ra.decode('utf-8'))
        except ValueError:
            return ra
        for x in j if isinstance(j, list) else []:
            duong = (goc + '/' + x.get('Path', '')).strip('/')
            x['ID'] = ('D' + hashlib.sha1(duong.encode('utf-8')).hexdigest()[:32]) if x.get('IsDir') else self.ma(duong)
        return json.dumps(j, ensure_ascii=False).encode('utf-8')


class DriveGia:
    """Drive giả trên thư mục `goc`. ma_tep(rel): mã file theo đường dẫn dấu '/' tính từ gốc hiệu lực (mặc định MaDrive().ma, giữ ở cua.ma);
    ma_thu(p): mã thư mục theo đường dẫn tuyệt đối trên đĩa (mặc định 'D' + sha1 của đường dẫn dấu '/' tính từ gốc hiệu lực, như MaDrive.gan);
    goc_cua(lenh): gốc theo cờ --drive-root-folder-id, --drive-shared-with-me, --drive-team-drive, hay None là `goc`. Lệnh lạ ghi vào cua.la."""

    def __init__(self, goc, remote='tailieu', ma_tep=None, goc_cua=None, ma_thu=None):
        if not trong_tam(goc):
            raise ValueError('Drive giả phải nằm trong thư mục tạm: %s' % goc)
        self.goc, self.remote, self.goc_cua, self.la = goc, remote, goc_cua, []
        if ma_tep is None:
            self.ma = MaDrive()
            ma_tep = self.ma.ma
        self.ma_tep, self.ma_thu = ma_tep, ma_thu

    def _la_lenh(self, lenh, ten):
        """Đúng khi lệnh không phải `rclone <ten> <remote>:…` với đúng cờ của hợp đồng (copy: nguồn, đích; lsjson: nguồn, rồi
        -R --files-only hay --dirs-only): lệnh lạ, ghi vào cua.la."""
        if lenh[1:2] == [ten] and len(lenh) > 2 and str(lenh[2]).startswith(self.remote + ':'):
            if ten == 'copy' and len(lenh) > 3 and not str(lenh[3]).startswith('-') and dung_co(lenh, 4, CO_COPY):     # cờ ở chỗ đích: lệnh lạ
                return False
            dang = {x for x in lenh if x in ('-R', '--files-only', '--dirs-only')}
            if ten == 'lsjson' and dung_co(lenh, 3, CO_LSJSON) and dang in ({'-R', '--files-only'}, {'--dirs-only'}):
                return False
        self.la.append(lenh[1] if len(lenh) > 1 else '')
        return True

    def _nguon(self, lenh):
        """(gốc hiệu lực, thư mục nguồn) của một lệnh, hay None khi gốc ra ngoài thư mục tạm, hay nguồn thực (sau realpath, kể cả khi
        chính thư mục nguồn là liên kết) ra ngoài gốc hiệu lực: cây mẫu bên cạnh không được đọc."""
        goc = (self.goc_cua(lenh) if self.goc_cua else None) or self.goc
        nguon = os.path.join(goc, lenh[2].split(':', 1)[1])
        return (goc, nguon) if trong_tam(goc) and duoi(goc, nguon) else None

    @staticmethod
    def _tep(lenh, nguon):
        """(file trên đĩa, đường dẫn tính từ nguồn) của mọi file qua lọc --filter và --exclude (tai_lieu.CHAY, như --ignore-case); bỏ liên kết.
        Không đọc được một thư mục con thì ném OSError (os.walk mặc định bỏ qua lặng lẽ): rclone thật dừng với mã 6, không trả danh sách thiếu."""
        for d, con, tep in os.walk(nguon, onerror=_nem):
            con[:] = [c for c in con if not lien_ket(os.path.join(d, c))]     # os.walk đi theo junction: tự bỏ
            for f in tep:
                rel = os.path.relpath(os.path.join(d, f), nguon)
                if not lien_ket(os.path.join(d, f)) and qua_loc(lenh, rel) and not ('--exclude' in lenh and tai_lieu.CHAY.search(f)):
                    yield os.path.join(d, f), rel

    def chay(self, lenh, het_gio=None):
        """rclone copy --backup-dir: chép file mới và file đã đổi (giữ giờ sửa), bản bị thay chuyển vào --backup-dir, không xoá gì ở đích."""
        if self._la_lenh(lenh, 'copy'):
            return 1
        ng, dich, cu, ds = self._nguon(lenh), lenh[3], _co(lenh, '--backup-dir'), _co(lenh, '--files-from-raw')
        if ng is None or not trong_tam(dich) or not all(trong_tam(x) for x in (cu, ds) if x is not None):
            return 2
        if any(duoi(g, x) for g in (ng[0], self.goc) for x in (dich, cu) if x is not None):      # Drive giả chỉ được đọc
            return 2
        nguon = ng[1]
        if not os.path.isdir(nguon):
            return 3
        chi = None
        if ds is not None:
            with open(ds, encoding='utf-8') as f:
                chi = {x.strip() for x in f if x.strip()}
        try:
            viec = [(p, os.path.join(*[ma_hoa_ten(ten_xa(x)) for x in rel.split(os.sep)])) for p, rel in self._tep(lenh, nguon)
                    if chi is None or ten_xa(rel.replace(os.sep, '/')) in chi]
        except OSError:             # không duyệt hết phạm vi: như rclone, mã 6, trước lần ghi đầu
            return 6
        for _p, ghi in viec:        # mọi chỗ sẽ ghi, tính hết trước lần ghi đầu: thư mục con là liên kết ra ngoài đích, hay vào Drive giả, thì dừng
            for cha, x in ((dich, os.path.join(dich, ghi)), (cu, os.path.join(cu, ghi) if cu else None)):
                if x is not None and (not duoi(cha, x) or any(duoi(g, x) for g in (ng[0], self.goc))):
                    return 2
        for p, ghi in viec:
            den = os.path.join(dich, ghi)
            khac = os.path.exists(den) and _doc(den) != _doc(p)
            if khac and cu:
                os.makedirs(os.path.dirname(os.path.join(cu, ghi)), exist_ok=True)
                os.replace(den, os.path.join(cu, ghi))
            if khac or not os.path.exists(den):
                os.makedirs(os.path.dirname(den), exist_ok=True)
                shutil.copy2(p, den)
            elif os.stat(den).st_mtime_ns != os.stat(p).st_mtime_ns:       # cùng byte, giờ sửa mới: rclone đặt lại giờ ở đích
                shutil.copystat(p, den)
        return 0

    def chay_ra(self, lenh, het_gio=None):
        """rclone lsjson: --dirs-only thì thư mục con ngay dưới kèm mã thư mục; không thì mọi file (đệ quy) qua lọc, kèm mã file."""
        if self._la_lenh(lenh, 'lsjson'):
            return 1, b''
        ng = self._nguon(lenh)
        if ng is None:
            return 2, b''
        goc, nguon = ng
        if not os.path.isdir(nguon):
            return 3, b''
        try:
            return 0, json.dumps(self._liet(lenh, goc, nguon), ensure_ascii=False).encode('utf-8')
        except OSError:             # không đọc được một thư mục: như rclone, mã 6
            return 6, b''

    def _liet(self, lenh, goc, nguon):
        if '--dirs-only' in lenh:
            ma_thu = self.ma_thu or (lambda p: 'D' + hashlib.sha1(os.path.relpath(p, goc).replace(os.sep, '/').encode('utf-8')).hexdigest()[:32])
            ds = [{'Path': n, 'Name': n, 'Size': -1, 'IsDir': True, 'ID': ma_thu(os.path.join(nguon, n))}
                  for n in sorted(os.listdir(nguon))
                  if os.path.isdir(os.path.join(nguon, n)) and not lien_ket(os.path.join(nguon, n)) and qua_loc(lenh, n)]
        else:
            ds = [{'Path': ten_xa(rel.replace(os.sep, '/')), 'Name': ten_xa(os.path.basename(p)), 'Size': -1, 'IsDir': False,
                   'ID': self.ma_tep(os.path.relpath(p, goc).replace(os.sep, '/'))} for p, rel in self._tep(lenh, nguon)]
        return ds


class DriveGhiGia:
    """Drive giả nhận MỘT loại ghi: tệp cài lên link tải cố định (thienkhu/may_chu/tai_ban_viec.py). Ba lệnh, đúng hình dạng máy chủ gửi:
    `copyto <tệp trên đĩa> <remote>:<đường>` (tệp đã có thì thay nội dung, GIỮ mã tệp như Drive thật), `lsjson --stat --hash --hash-type sha256
    <remote>:<đường>` (mã tệp và SHA-256), `link <remote>:<đường>` (ghi mã vào cua.chia_se). Lệnh khác ghi vào cua.la và trả mã khác 0.
    cua.hong = True: lần chép sau làm hỏng nội dung trên Drive (thử bước kiểm mã băm). cua.xoa(đường): tệp mất trên Drive, lần chép sau có mã mới.
    Gốc phải nằm trong thư mục tạm; tệp nguồn của copyto cũng vậy."""

    def __init__(self, goc, remote='saoluu'):
        if not trong_tam(goc):
            raise ValueError('Drive giả phải nằm trong thư mục tạm: %s' % goc)
        self.goc, self.remote, self.ma, self.chia_se, self.la, self.hong, self._dem = goc, remote, {}, set(), [], False, 0

    def _duong(self, x):
        """(đường tính từ gốc, tệp trên đĩa) của `<remote>:<đường>`, hay None khi sai remote hay ra ngoài gốc."""
        if not (isinstance(x, str) and x.startswith(self.remote + ':')):
            return None
        rel = x.split(':', 1)[1].strip('/')
        p = os.path.join(self.goc, *rel.split("/"))
        return (rel, p) if rel and duoi(self.goc, p) else None

    def xoa(self, rel):
        os.remove(os.path.join(self.goc, *rel.split('/')))
        self.ma.pop(rel, None)

    def chay(self, lenh, het_gio=None):
        d = self._duong(lenh[-1]) if len(lenh) in (3, 4) else None
        if d and lenh[1:2] == ['copyto'] and len(lenh) == 4 and trong_tam(lenh[2]) and os.path.isfile(lenh[2]):
            os.makedirs(os.path.dirname(d[1]), exist_ok=True)
            shutil.copyfile(lenh[2], d[1])
            if self.hong:
                with open(d[1], 'ab') as f:
                    f.write(b'hong')
            if d[0] not in self.ma:
                self._dem += 1
                self.ma[d[0]] = 'F' + hashlib.sha1(('%s|%d' % (d[0], self._dem)).encode('utf-8')).hexdigest()[:32]
            return 0
        if d and lenh[1:2] == ['link'] and len(lenh) == 3 and d[0] in self.ma:
            self.chia_se.add(self.ma[d[0]])
            return 0
        self.la.append(lenh[1] if len(lenh) > 1 else '')
        return 1

    def chay_ra(self, lenh, het_gio=None):
        d = self._duong(lenh[-1]) if len(lenh) == 7 else None
        if d and lenh[1:6] == ['lsjson', '--stat', '--hash', '--hash-type', 'sha256']:
            if d[0] not in self.ma or not os.path.isfile(d[1]):
                return 3, b''
            return 0, json.dumps({'Path': d[0], 'Name': os.path.basename(d[1]), 'Size': os.path.getsize(d[1]), 'IsDir': False,
                                  'ID': self.ma[d[0]], 'Hashes': {'sha256': hashlib.sha256(_doc(d[1])).hexdigest()}}).encode('utf-8')
        self.la.append(lenh[1] if len(lenh) > 1 else '')
        return 1, b''
