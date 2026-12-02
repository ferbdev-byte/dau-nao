# -*- coding: utf-8 -*-
"""ĐÃ TẮT từ bản 40: chép tự động lấy nhầm cả giấy tờ riêng. Bàn Việc chỉ còn gọi don_sach() để bỏ các bản đã chép.
Trạm chỉ lấy file người dùng tự để vào thư mục làm việc.

(Mô tả cũ) Tài liệu nằm ngoài thư mục làm việc: người dùng lưu ra Desktop, Tài liệu (Documents) hay Tải về (Downloads) rồi quên kéo vào.

Bàn Việc tự chép một bản vào <thư mục làm việc>\\Ngoai-thu-muc\\<Desktop|Tai-lieu|Tai-ve>\\<đường dẫn cũ>, Syncthing đưa về máy chủ như mọi
file. File gốc để nguyên chỗ cũ: không sửa, không dời, không xoá. Gốc sửa thì bản chép nhận bản mới;
gốc lỡ xoá thì bản chép vẫn còn (lấy ở Ngoai-thu-muc, hay trên máy chủ).

Chỉ chép tài liệu làm việc: Word, Excel, PowerPoint, PDF, CSV, RTF, OpenDocument; không quá 100 MB; không file tạm của Office, không file tên
như mật khẩu hay cookie, không thư mục ẩn hay của hệ thống, không file chỉ nằm trên mây (OneDrive chưa tải về: đọc vào là kéo cả file về máy).
Không trùng: thư mục làm việc đã có đúng nội dung đó (người dùng đã tự kéo vào) thì không chép; gốc được dời vào thư mục làm việc sau khi đã
chép thì bỏ bản chép. Người dùng xoá bản chép trong Ngoai-thu-muc thì thôi chép file đó, tới khi gốc được sửa lại.
Mỗi lượt chép tối đa 300 MB, ổ còn dưới 2 GB thì thôi. Sổ nằm ở %LOCALAPPDATA%\\BanViec, ngoài thư mục làm việc.

File nhạy cảm không chép, thà sót còn hơn lấy nhầm (cần cho công việc thì người dùng tự kéo vào thư mục làm việc):
- thư mục tên Riêng, Riêng tư, Cá nhân, Mật, Bí mật, Gia đình, Private, Personal, Confidential, Không lấy (ở tầng nào cũng vậy);
- tên file mang dấu giấy tờ tuỳ thân (CCCD, CMND, căn cước, hộ chiếu, hộ khẩu, khai sinh, kết hôn), tiền riêng (sao kê, thẻ tín dụng,
  sổ tiết kiệm), lương (bảng lương, phiếu lương), sức khoẻ (bệnh án, xét nghiệm, đơn thuốc), lý lịch, mật khẩu;
- bảng tính, văn bản có chữ của bảng lương bên trong (thực lĩnh, lương cơ bản, tổng lương) dù tên file là gì.
Người dùng bấm Không lấy (một file hay cả thư mục) thì bản chép bị bỏ và không bao giờ chép lại. Bản đã chép mà nay thành nhạy cảm cũng bị bỏ.
"""
import errno
import hashlib
import os
import re
import shutil
import threading
import time
import unicodedata
import zipfile

import ghi_an_toan as gat
import giu_tam

THU_MUC = 'Ngoai-thu-muc'
# (tên thư mục con trong Ngoai-thu-muc, mã thư mục của Windows, tên mặc định trong thư mục người dùng, số tầng thư mục con được đi xuống)
NGUON = (('Desktop', '{B4BFCC3A-DB2C-424C-B029-7FE99A87C641}', 'Desktop', 3),
         ('Tai-lieu', '{FDD39AD0-238F-46AF-ADB4-6C85480369C7}', 'Documents', 3),
         ('Tai-ve', '{374DE290-123F-4565-9164-39C4925E467B}', 'Downloads', 1))
DUOI = {'.doc', '.docx', '.docm', '.dot', '.dotx', '.xls', '.xlsx', '.xlsm', '.xlsb', '.csv', '.ppt', '.pptx', '.pptm', '.pdf',
        '.odt', '.ods', '.odp', '.rtf'}
BO_THU_MUC = {'my music', 'my pictures', 'my videos', 'custom office templates', 'onenote notebooks', 'outlook files', 'node_modules',
              '__pycache__', 'appdata', '$recycle.bin', 'windowspowershell', 'powershell'}
TOI_DA_TEP, TOI_DA_LUOT, CON_TRONG, TOI_DA_SO = 100 * 2 ** 20, 300 * 2 ** 20, 2 * 2 ** 30, 50000
_AN = 0x2 | 0x4 | 0x1000 | 0x40000 | 0x400000      # ẩn, hệ thống, ngoại tuyến, chỉ nằm trên mây (mở ra hay đọc vào là tải về)
# File nhạy cảm (so trên chữ đã bỏ dấu, chữ thường, chỉ còn chữ và số). Thư mục: tên đúng bằng, hay bắt đầu bằng, một cụm dưới đây.
THU_MUC_RIENG = ('rieng', 'rieng tu', 'ca nhan', 'bi mat', 'gia dinh', 'private', 'personal', 'confidential', 'khong lay', 'khong dong bo')
TEN_NHAY = re.compile(r'(^| )(cccd|cmnd|can cuoc|chung minh nhan dan|ho chieu|passport|ho khau|khai sinh|ket hon|ly hon|sao ke|bank statement|'
                      r'the tin dung|credit card|so tiet kiem|bang luong|phieu luong|luong thang|tien luong|ung luong|quy luong|payslip|salary|'
                      r'benh an|xet nghiem|don thuoc|ket qua kham|so yeu ly lich|ly lich|resume|rieng tu|private|personal|mat khau|password)( |$)')
CHU_NHAY = ('thuc linh', 'thuc lanh', 'luong co ban', 'tong luong', 'luong thuc nhan', 'tam ung luong')     # chữ của bảng lương bên trong file
_ZIP = {'.docx', '.docm', '.dotx', '.xlsx', '.xlsm', '.pptx', '.pptm', '.odt', '.ods', '.odp'}


def khong_dau(s):
    s = unicodedata.normalize('NFD', str(s)).replace('đ', 'd').replace('Đ', 'D')
    s = ''.join(c for c in s if not unicodedata.combining(c)).lower()
    return ' '.join(re.findall(r'[0-9a-z]+', s))


def thu_muc_rieng(ten):
    t = khong_dau(ten)
    return t == 'mat' or any(t == p or t.startswith(p + ' ') for p in THU_MUC_RIENG)


def ten_nhay(ten):
    return bool(TEN_NHAY.search(khong_dau(os.path.splitext(ten)[0])))


def chu_nhay(p):
    """Đọc chữ bên trong (Word, Excel, PowerPoint, OpenDocument, CSV, RTF; không đọc PDF): có chữ của bảng lương thì là nhạy cảm."""
    duoi = os.path.splitext(p)[1].lower()
    chu = []
    try:
        if duoi in _ZIP:
            with zipfile.ZipFile(p) as z:
                con = 3 * 2 ** 20
                for n in z.namelist():
                    if n.endswith('.xml') and (n.startswith(('word/', 'ppt/slides/')) or n in ('xl/sharedStrings.xml', 'content.xml')):
                        with z.open(n) as f:
                            b = f.read(con)
                        con -= len(b)
                        chu.append(re.sub(r'<[^>]+>', ' ', b.decode('utf-8', 'ignore')))
                        if con <= 0:
                            break
        elif duoi in ('.csv', '.rtf'):
            with open(p, 'rb') as f:
                b = f.read(2 ** 20)
            chu.append(b.decode('utf-8', 'ignore'))
    except (OSError, zipfile.BadZipFile, RuntimeError, ValueError):
        return False
    t = ' %s ' % khong_dau(' '.join(chu))
    return any(' %s ' % c in t for c in CHU_NHAY)


def _thu_muc_windows(ma):
    try:
        import ctypes
        from ctypes import wintypes
        import uuid
        g = uuid.UUID(ma)
        guid = (ctypes.c_byte * 16).from_buffer_copy(g.bytes_le)
        p = ctypes.c_wchar_p()
        s32 = ctypes.WinDLL('shell32')
        if s32.SHGetKnownFolderPath(ctypes.byref(guid), 0, None, ctypes.byref(p)) != 0:
            return None
        try:
            return p.value
        finally:
            ctypes.WinDLL('ole32').CoTaskMemFree(ctypes.cast(p, wintypes.LPVOID))
    except Exception:
        return None


def nguon_mac_dinh():
    """[(tên, thư mục thật, số tầng)] Desktop, Tài liệu, Tải về của người đang dùng máy (theo Windows; đã dời sang ổ khác hay OneDrive cũng tìm ra)."""
    if os.name != 'nt':
        return []
    ra = []
    for ten, ma, mac_dinh, tang in NGUON:
        p = _thu_muc_windows(ma) or os.path.join(os.environ.get('USERPROFILE') or os.path.expanduser('~'), mac_dinh)
        if p and os.path.isdir(p):
            ra.append((ten, p, tang))
    return ra


def _bam(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def _an(st):
    return bool(getattr(st, 'st_file_attributes', 0) & _AN)


class Ngoai:
    def __init__(self, thu_muc, so_file, nguon=None):
        self.thu_muc, self.so_file = thu_muc, so_file
        self.nguon = nguon if nguon is not None else nguon_mac_dinh
        self.khoa = threading.Lock()
        self.bo_qua = self._bo_qua = 0
        self.so = {'v': 1, 'tep': {}, 'bo': {}, 'moi': [], 'chan': [], 'nhay': {}}
        # tep: khoá -> [giờ sửa, cỡ, lúc chép]; bo: khoá -> [giờ sửa, cỡ] thôi chép; chan: khoá file hay thư mục người dùng bấm Không lấy;
        # nhay: khoá -> [giờ sửa, cỡ] đã đọc thấy là nhạy cảm (khỏi đọc lại)
        try:
            j = gat.doc_json(so_file, kiem=lambda o: isinstance(o, dict) and isinstance(o.get('tep'), dict) and isinstance(o.get('bo'), dict))[0]
            if isinstance(j, dict) and isinstance(j.get('tep'), dict) and isinstance(j.get('bo'), dict):
                self.so.update(tep=j['tep'], bo=j['bo'], moi=j.get('moi') if isinstance(j.get('moi'), list) else [],
                               chan=[x for x in j.get('chan') or [] if isinstance(x, str)], nhay=j.get('nhay') if isinstance(j.get('nhay'), dict) else {})
        except (OSError, ValueError):
            pass

    def _luu(self):
        os.makedirs(os.path.dirname(self.so_file), exist_ok=True)
        gat.ghi_json(self.so_file, self.so, bak=True, ma_hoa='utf-8', ensure_ascii=False)

    def _trong(self, p):
        tm = os.path.join(os.path.normcase(os.path.abspath(self.thu_muc)), '')
        return os.path.join(os.path.normcase(os.path.abspath(p)), '').startswith(tm)

    def _di(self, ten, goc, tang):
        """File tài liệu trong một nguồn: {đường dẫn gạch xuôi: (đường dẫn thật, giờ sửa, cỡ)}. Bỏ qua thư mục làm việc nếu nó nằm trong nguồn."""
        ra = {}
        goc = os.path.abspath(goc)
        for thu, ds, fs in os.walk(goc):
            sau = 0 if thu == goc else os.path.relpath(thu, goc).count(os.sep) + 1
            giu = []
            for d in ds:
                p = os.path.join(thu, d)
                try:
                    st = os.stat(p, follow_symlinks=False)
                except OSError:
                    continue
                if (sau < tang and not d.startswith(('.', '$', '~')) and d.lower() not in BO_THU_MUC and not _an(st)
                        and not os.path.islink(p) and not self._trong(p)):
                    if thu_muc_rieng(d):
                        self._bo_qua += 1
                        continue
                    giu.append(d)
            ds[:] = giu
            for f in fs:
                if os.path.splitext(f)[1].lower() not in DUOI or giu_tam.bo_qua(f):
                    continue
                if ten_nhay(f):
                    self._bo_qua += 1
                    continue
                p = os.path.join(thu, f)
                try:
                    st = os.stat(p, follow_symlinks=False)
                except OSError:
                    continue
                if 0 < st.st_size <= TOI_DA_TEP and not _an(st) and not self._trong(p):
                    ra[ten + '/' + os.path.relpath(p, goc).replace(os.sep, '/')] = (p, int(st.st_mtime), st.st_size)
                if len(ra) >= TOI_DA_SO:
                    return ra
        return ra

    def _co_san(self):
        """Cỡ -> [đường dẫn] các file đang có trong thư mục làm việc, trừ Ngoai-thu-muc: để biết người dùng đã tự kéo vào chưa."""
        ra, n = {}, 0
        for thu, ds, fs in os.walk(self.thu_muc):
            ds[:] = [d for d in ds if d not in giu_tam.BO_QUA and d != THU_MUC and not d.startswith('.')]
            for f in fs:
                try:
                    ra.setdefault(os.path.getsize(os.path.join(thu, f)), []).append(os.path.join(thu, f))
                except OSError:
                    continue
                n += 1
                if n >= TOI_DA_SO:
                    return ra
        return ra

    def luot(self, now=None):
        """Một lượt: chép tài liệu mới hay vừa sửa ngoài thư mục làm việc vào Ngoai-thu-muc. Trả về số file vừa chép."""
        now = time.time() if now is None else now
        cac = [(ten, goc, tang) for ten, goc, tang in self.nguon() if os.path.isdir(goc)]
        self._bo_qua = 0
        thay, da_di = {}, {ten for ten, _g, _t in cac}
        for ten, goc, tang in cac:
            thay.update(self._di(ten, goc, tang))
        dich_goc = os.path.join(self.thu_muc, THU_MUC)
        co_san, bam = None, {}

        def da_co(p, co):            # đúng nội dung này đã có trong thư mục làm việc (ngoài Ngoai-thu-muc)
            nonlocal co_san
            if co_san is None:
                co_san = self._co_san()
            if not co_san.get(co):
                return False
            if p not in bam:
                bam[p] = _bam(p)
            for q in co_san[co]:
                try:
                    if q not in bam:
                        bam[q] = _bam(q)
                except OSError:
                    continue
                if bam[q] == bam[p]:
                    return True
            return False

        chep, dem, doi = 0, 0, False
        with self.khoa:
            chan = tuple(self.so['chan'])
            for k in list(thay):            # người dùng bấm Không lấy; hay chữ bên trong là của bảng lương: không chép, bản đã chép thì bỏ
                p, mt, co = thay[k]
                nh = self.so['nhay'].get(k)
                if nh is None or nh[:2] != [mt, co]:
                    nh = self.so['nhay'][k] = [mt, co, chu_nhay(p)]
                    doi = True
                if any(k == c or k.startswith(c + '/') for c in chan):
                    del thay[k]
                elif nh[2]:
                    del thay[k]
                    self._bo_qua += 1
            goc_cua = {t: g for t, g, _n in cac}
            for k in [k for k in self.so['tep'] if k not in thay and k.split('/')[0] in goc_cua]:
                if os.path.exists(os.path.join(goc_cua[k.split('/')[0]], *k.split('/')[1:])):
                    self._bo(k)             # gốc còn đó mà nay không được chép (nhạy cảm, Không lấy): bỏ bản chép, gốc để nguyên
                    doi = True
            for k, (p, mt, co) in sorted(thay.items()):
                dich = os.path.join(dich_goc, *k.split('/'))
                r = self.so['tep'].get(k)
                if r and r[:2] == [mt, co]:
                    if not os.path.exists(dich):          # người dùng xoá bản chép: thôi chép, tới khi gốc được sửa lại
                        self.so['bo'][k] = [mt, co]
                        del self.so['tep'][k]
                        doi = True
                    continue
                if self.so['bo'].get(k) == [mt, co]:
                    continue
                try:
                    if not r and da_co(p, co):              # người dùng đã tự kéo vào thư mục làm việc: không chép thêm
                        self.so['bo'][k] = [mt, co]
                        doi = True
                        continue
                    if chep + co > TOI_DA_LUOT or shutil.disk_usage(self.thu_muc).free < CON_TRONG:
                        break
                    os.makedirs(os.path.dirname(dich), exist_ok=True)
                    tam = gat.ten_tam(dich)
                    try:
                        shutil.copy2(p, tam)
                        gat.thay_tam(tam, dich)
                    finally:
                        gat.xoa_tam(tam)
                except OSError:
                    continue
                chep += co
                dem += 1
                self.so['tep'][k] = [mt, co, int(now)]
                self.so['bo'].pop(k, None)
                self.so['moi'] = ([{'k': k, 'ten': k.split('/')[-1], 'cho': k.rsplit('/', 1)[0], 'luc': int(now)}] + [x for x in self.so['moi'] if x.get('k') != k])[:20]
                doi = True
            # gốc không còn ở chỗ cũ: được dời vào thư mục làm việc (đúng nội dung) thì bỏ bản chép cho khỏi trùng; xoá hay dời đi chỗ khác thì giữ
            for k in [k for k in self.so['tep'] if k not in thay and k.split('/')[0] in da_di]:
                dich = os.path.join(dich_goc, *k.split('/'))
                try:
                    if os.path.isfile(dich) and da_co(dich, os.path.getsize(dich)):
                        os.remove(dich)
                except OSError:
                    pass
                del self.so['tep'][k]
                doi = True
            for k in [k for k in self.so['bo'] if k not in thay and k.split('/')[0] in da_di]:
                del self.so['bo'][k]
                doi = True
            for k in [k for k in self.so['nhay'] if k.split('/')[0] in goc_cua and not os.path.exists(os.path.join(goc_cua[k.split('/')[0]], *k.split('/')[1:]))]:
                del self.so['nhay'][k]
                doi = True
            self.bo_qua = self._bo_qua
            if doi:
                self._luu()
        return dem

    def _bo(self, k):          # gọi khi đang giữ khoa: bỏ bản chép của một file (chỉ bản trong Ngoai-thu-muc; gốc để nguyên)
        goc = os.path.join(self.thu_muc, THU_MUC)
        p = os.path.join(goc, *k.split('/'))
        try:
            os.remove(p)
        except OSError:
            pass
        d = os.path.dirname(p)
        while os.path.normcase(d) != os.path.normcase(goc) and os.path.normcase(d).startswith(os.path.normcase(goc)):
            try:
                os.rmdir(d)                 # thư mục chỉ còn trống thì bỏ; còn file thì thôi
            except OSError:
                break
            d = os.path.dirname(d)
        self.so['tep'].pop(k, None)
        self.so['moi'] = [x for x in self.so['moi'] if x.get('k') != k]

    def khong_lay(self, k, ca_thu_muc=False):
        """Người dùng bấm Không lấy: bỏ bản chép, không bao giờ chép lại file đó (hay cả thư mục chứa nó)."""
        k = str(k).strip('/')
        if not k or '..' in k.split('/') or k.split('/')[0] not in {t for t, _m, _d, _s in NGUON}:
            raise ValueError('Không rõ file nào.')
        c = k.rsplit('/', 1)[0] if ca_thu_muc and k.count('/') >= 2 else k      # cả thư mục: thư mục chứa file, không bao giờ cả Desktop
        with self.khoa:
            if c not in self.so['chan']:
                self.so['chan'].append(c)
            for x in [x for x in self.so['tep'] if x == c or x.startswith(c + '/')]:
                self._bo(x)
            self._luu()
        return c

    def xem(self):
        with self.khoa:
            return {'so': len(self.so['tep']), 'moi': [x for x in self.so['moi'] if x.get('k')][:8], 'thu_muc': THU_MUC, 'bo_qua': self.bo_qua,
                    'chan': len(self.so['chan'])}

    def vong(self, ghi=lambda s: None):
        loi = ''
        while True:
            t0 = time.time()
            try:
                n = self.luot(t0)
                if n:
                    ghi('Đã chép %d file nằm ngoài thư mục làm việc vào %s để lên máy chủ' % (n, THU_MUC))
                loi = ''
            except Exception as e:
                if str(e) != loi:
                    loi = str(e)
                    ghi('Chép file ngoài thư mục làm việc gặp lỗi: %s' % loi[:200])
            time.sleep(max(60.0, (time.time() - t0) * 20))


def don_sach(thu_muc, so_file):
    """Bản 40: đưa mọi bản đã chép trong Ngoai-thu-muc (chỉ những file có trong sổ, tức do Bàn Việc chép; gốc ở Desktop, Tài liệu, Tải về
    để nguyên) ra khỏi thư mục làm việc, sang %LOCALAPPDATA%\\BanViec\\ngoai\\ban-chep-cu trên chính máy này: không đồng bộ đi đâu nữa,
    và không xoá file nào trên máy nhân viên. File người dùng tự để vào Ngoai-thu-muc thì giữ nguyên chỗ. Trả về số file đã đưa ra."""
    try:
        tep = gat.doc_json(so_file, mac_dinh={})[0].get('tep') or {}
    except (OSError, ValueError, AttributeError):
        tep = {}
    goc = os.path.join(thu_muc, THU_MUC)
    cat = os.path.join(os.path.dirname(so_file), 'ban-chep-cu')
    n = 0
    for k in list(tep) if isinstance(tep, dict) else []:
        if not isinstance(k, str) or not k or '..' in k.split('/'):
            continue
        p = os.path.join(goc, *k.split('/'))
        if not os.path.isfile(p):
            continue
        d = os.path.join(cat, *k.split('/'))
        try:
            os.makedirs(os.path.dirname(d), exist_ok=True)
            if os.path.exists(d):
                d = '%s (%d)%s' % (os.path.splitext(d)[0], int(time.time()), os.path.splitext(d)[1])
            try:
                os.rename(p, d)                      # cùng ổ: đổi tên một bước
            except OSError as e:
                if e.errno != errno.EXDEV:
                    raise
                gat.chep(p, d, giu_gio=True)         # thư mục làm việc khác ổ: chép đủ (tạm rồi thay) rồi mới bỏ bản trong thư mục làm việc
                os.remove(p)
            n += 1
        except OSError:
            pass
    for d, _ds, _fs in sorted(os.walk(goc), key=lambda x: -len(x[0])) if os.path.isdir(goc) else []:
        try:
            os.rmdir(d)              # chỉ bỏ thư mục đã trống
        except OSError:
            pass
    if os.path.exists(so_file):
        try:
            os.replace(so_file, so_file + '.da-don')       # sổ cũ để lại, lần sau khỏi làm lại
        except OSError:
            pass
    return n

