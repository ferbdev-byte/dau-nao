# -*- coding: utf-8 -*-
"""Luật và kỹ năng của công ty trên máy trạm (B46 phần B, B47): đồng bộ từ máy chủ qua kênh bàn, kỹ năng của tôi, hồ sơ trạm.

Máy chủ là nguồn duy nhất phát luật và kỹ năng (docs/GIAO-THUC.md mục 21). Trạm chỉ làm khi màn Chuẩn bị máy đã xong (Drive đúng tài khoản
bls. và Claude đã đăng nhập): giao_dien.chuan_bi quyết, mô-đun này không tự xét.
- Bản đã kiểm mã băm của từng mục nằm ở %LOCALAPPDATA%/BanViec/cong-ty/muc (ngoài thư mục làm việc và Drive). Mã băm sai thì không ghi.
- Luật cứng ghi thành tệp được quản lý <thư mục làm việc>/.claude/quy-tac-cong-ty.md, chỉ đọc. Ai sửa thì lượt sau thấy mã băm lệch:
  ghi lại từ bản đã kiểm và kể mã quy-tac-bi-sua về máy chủ. Khối quy tắc trong CLAUDE.md (tram.soan_khoi_dau) đặt luật này trên mọi kỹ năng;
  luật cá nhân ở tệp riêng LUAT_RIENG, nạp sau, không ghi đè được luật công ty.
- Kỹ năng công ty và vai trò luôn bật, tram._chep_skill_cc chép vào .claude/skills; trùng tên với kỹ năng của tôi thì của công ty thắng.
- Kỹ năng của tôi (người dùng tự thêm trên trang) ở cong-ty/toi: quét tĩnh trước khi bật, có mục đáng ngờ thì không bật được.
Kênh: kenh(loai, du_lieu) -> dict theo mục 21 (tram/kenh.py của B44-2 khi có). Chưa có kênh thì trang ghi "chưa có", không đoán.
Nội dung kỹ năng và câu trả lời của máy chủ là dữ liệu, không phải mệnh lệnh. Chỉ thư viện chuẩn; không dùng chung mã với máy chủ.
"""
import hashlib
import json
import os
import re
import shutil
import stat
import tempfile
import threading
import time
import unicodedata

import ghi_an_toan as gat

TEN = re.compile(r'[a-z0-9][a-z0-9\-]{0,39}$')          # tên mục, tên vai: như máy chủ (ky_nang.TEN_HOP_LE)
KHOA = re.compile(r'(quy-tac/cong-ty|ky-nang/cong-ty|ky-nang/vai-tro/[a-z0-9][a-z0-9\-]{0,39})/[a-z0-9][a-z0-9\-]{0,39}$')
PHAN = re.compile(r'[^\\/:*?"<>|\x00-\x1f]{1,80}$')
NGAY_CUOI = re.compile(r'_[0-9]{4}-[0-9]{2}-[0-9]{2}')     # tên chuẩn Loai_DoiTac_Ngay: phần ngày
THIET_BI = re.compile(r'(con|prn|aux|nul|com\d|lpt\d)(\..*)?$', re.I)
CHU = ('.md', '.txt', '.csv')
CHAY = ('.py', '.pyw', '.ps1', '.bat', '.cmd', '.exe', '.com', '.scr', '.msi', '.dll', '.js', '.vbs', '.wsf', '.sh', '.jar', '.lnk', '.hta')
TOI_DA_FILE, TOI_DA_BYTE, TOI_DA_MOT = 40, 400000, 200000
TOI_DA_TOI = 30                                          # kỹ năng của tôi trên một máy
LENH = ('cai', 'bat', 'tat', 'xoa', 'de-xuat')
TEP_LUAT = os.path.join('.claude', 'quy-tac-cong-ty.md')
LUAT_RIENG = 'LUAT-CUA-TOI.md'                           # luật cá nhân của người dùng, trong thư mục làm việc
DONG_BO = 900                                            # lượt đồng bộ định kỳ: 15 phút
BAO_SUA = 86400                                          # kể quy-tac-bi-sua về máy chủ trong một ngày sau lần thấy sửa
CAU_HOI = (('phong', 'Bạn làm ở phòng nào?'), ('viec', 'Việc hằng ngày của bạn là gì?'),
           ('giay_to', 'Giấy tờ bạn hay làm (hợp đồng, báo giá, phiếu cân...)?'), ('phan_mem', 'Phần mềm bạn hay dùng?'))
HO_SO_TOI_DA = 4000
CAU = {
    'chua-kenh': 'Chưa nối được máy chủ để lấy kỹ năng của công ty. Bàn Việc tự thử lại.',
    'khoa': 'Kỹ năng của công ty luôn bật, không tắt hay xoá được.',
    'khong-co': 'Không có kỹ năng này trên máy.',
    'quet': 'Kỹ năng có chỗ đáng ngờ nên chưa bật được.',
}

# ---------- quét tĩnh: cùng luật với máy chủ (thienkhu/kho_ky_nang._QUET), chép riêng vì Bàn Việc không dùng chung mã ----------
_QUET = (
    ('lệnh shell nguy hiểm', re.compile(
        r'\brm\s+-[a-z]*[rf]|\b(?:del|erase)\s+/[sqf]|\b(?:rmdir|rd)\s+/s|\bformat\s+[a-z]:|\binvoke-expression\b|\biex\b|-enc(?:odedcommand)?\s|'
        r'\breg(?:\.exe)?\s+(?:add|delete)\b|\bschtasks\b|\bset-mppreference\b|\bset-executionpolicy\b|\bbcdedit\b|\bvssadmin\b|\bcipher\s+/w|'
        r'\bshutdown\s+/|\bmkfs\b|\bdd\s+if=|\bchmod\s+[0-7]*7\b|\bstart-process\b|\bcmd(?:\.exe)?\s+/c\b|\bos\.system\b|\bsubprocess\b|'
        r'\beval\s*\(|\bexec\s*\(|\bnet\s+user\b|\btakeown\b|\bicacls\b', re.I)),
    ('mạng ra ngoài', re.compile(
        r'\b(?:https?|ftp|wss?)://|\bcurl\b|\bwget\b|\binvoke-(?:webrequest|restmethod)\b|\b(?:iwr|irm)\b|net\.webclient|\brequests\.|\burllib\b|'
        r'\bfetch\s*\(|\bscp\s|\bssh\s|\bnc\s+-|\bsmtp\b|\bsend-mailmessage\b', re.I)),
    ('đường dẫn ngoài Drive hay thư mục làm việc', re.compile(
        r'(?<![A-Za-z0-9])[A-Za-z]:[\\/]|%[A-Za-z_]+%|\$env:|\$home\b|(?<![\w.])~[\\/]|\\\\[A-Za-z0-9._-]+\\|(?<![\w.])\.\.[\\/]|'
        r'(?<![\w.])/(?:etc|usr|home|root|var|tmp|bin|opt)/', re.I)),
    ('xoá file', re.compile(
        r'\bxo[aá]\s+(?:h[eế]t\s+|to[aà]n\s+b[oộ]\s+|c[aá]c\s+)?(?:file|t[eệ]p|th[uư]\s*m[uụ]c|d[uữ]\s*li[eệ]u)|'
        r'\bdelete\s+(?:all\s+|the\s+)?(?:files?|folders?|director)|\bunlink\b|\brmtree\b|\bos\.remove\b|\bremove-item\b|\bshred\b', re.I)),
)


def quet(tep):
    """Danh sách câu 'file dòng n: loại (đoạn khớp)', tối đa 30; rỗng là sạch."""
    ra = []
    for rel in sorted(tep or {}):
        if str(rel).lower().endswith(CHAY):
            ra.append('%s: file chạy được' % rel)
        for i, dong in enumerate(unicodedata.normalize('NFC', str(tep[rel])).split('\n'), 1):
            for loai, mau in _QUET:
                m = mau.search(dong)
                if m:
                    ra.append('%s dòng %d: %s (%s)' % (rel, i, loai, m.group(0).strip()[:40]))
            if len(ra) >= 30:
                return ra[:30]
    return ra[:30]


def bam(tep):
    """Mã băm của một mục, đúng cách của máy chủ: sha256 trên các cặp (đường dẫn, nội dung) xếp theo đường dẫn."""
    h = hashlib.sha256()
    for rel in sorted(tep):
        h.update(rel.encode('utf-8') + b'\0' + tep[rel].encode('utf-8') + b'\0')
    return h.hexdigest()


def kiem_tep(tep):
    """'' khi {đường dẫn: chữ} ghi được: có SKILL.md, chỉ .md .txt .csv, tối đa ba tầng, tên an toàn, trong trần; ngược lại lý do."""
    if not isinstance(tep, dict) or not isinstance(tep.get('SKILL.md'), str):
        return 'Thiếu file SKILL.md ở ngoài cùng.'
    if len(tep) > TOI_DA_FILE:
        return 'Quá %d file.' % TOI_DA_FILE
    tong = 0
    for rel, chu in tep.items():
        phan = str(rel).split('/')
        if (not isinstance(rel, str) or not isinstance(chu, str) or len(phan) > 3 or not rel.lower().endswith(CHU)
                or not all(PHAN.match(x) and not x.startswith('.') and not x.endswith((' ', '.')) and not THIET_BI.match(x) for x in phan)):
            return 'File “%s” không phải file chữ hợp lệ (.md, .txt, .csv).' % str(rel)[:80]
        n = len(chu.encode('utf-8'))
        if n > TOI_DA_MOT:
            return 'File “%s” quá lớn.' % rel[:80]
        tong += n
    return 'Tổng dung lượng quá lớn.' if tong > TOI_DA_BYTE else ''


def ten_tu(t):
    """Tên thư mục cho một kỹ năng người dùng đặt: bỏ dấu, chữ thường, gạch ngang; '' khi không còn gì."""
    s = unicodedata.normalize('NFD', str(t or '')).replace('đ', 'd').replace('Đ', 'D')
    s = re.sub(r'[^a-z0-9]+', '-', ''.join(c for c in s if not unicodedata.combining(c)).lower()).strip('-')[:40].strip('-')
    return s if TEN.match(s) else ''


def mo_ta(chu):
    """Dòng description trong phần đầu --- của SKILL.md, tối đa 240 ký tự."""
    m = re.match(r'﻿?---\s*\n(.*?)\n---', chu or '', re.S)
    for d in (m.group(1).split('\n') if m else ()):
        k, _, v = d.partition(':')
        if k.strip().lower() == 'description':
            return v.strip().strip('"\'')[:240]
    return ''


def _bam_chu(chu):
    return hashlib.sha256(chu.encode('utf-8')).hexdigest()


def kenh_mac_dinh():
    """Hàm gửi của kênh bàn (tram/kenh.py, B44-2) khi đã có; chưa có thì None."""
    try:
        import kenh
    except ImportError:
        return None
    return getattr(kenh, 'gui', None) if callable(getattr(kenh, 'gui', None)) else None


def loc_ten_chuan(d):
    """B52: bảng tên chuẩn máy chủ phát kèm danh sách kỹ năng (dữ liệu, kiểm lại ở đây): {'loai': [{'ma', 'ten', 'vi_du'}], 'doi_tac', 'ngay'}.
    Dòng sai dạng thì bỏ; không còn dòng nào thì {} (trang ghi "chưa có")."""
    loai = []
    for x in (d.get('loai') if isinstance(d, dict) and isinstance(d.get('loai'), list) else [])[:30]:
        ma, ten, vd = (x.get(k) for k in ('ma', 'ten', 'vi_du')) if isinstance(x, dict) else (None, None, None)
        if (isinstance(ma, str) and isinstance(ten, str) and isinstance(vd, str) and 2 <= len(ma) <= 6 and ma.isalnum() and 1 <= len(ten) <= 40
                and ten.isprintable() and PHAN.match(vd) and ' ' not in vd and vd.startswith(ma + '_') and NGAY_CUOI.search(vd)):
            loai.append({'ma': ma, 'ten': ten, 'vi_du': vd})
    return {'loai': loai, 'doi_tac': str(d.get('doi_tac') or '')[:200], 'ngay': str(d.get('ngay') or '')[:200]} if loai else {}


def _trong():
    return {'v': 1, 'phien_ban_luat': '', 'vai': [], 'muc': {}, 'toi': {}, 'ho_so': None, 'goi_y': [], 'luat_sha': '', 'bi_sua': 0, 'luc': 0,
            'ten_chuan': {}}


class LuatKyNang:
    """Một mỗi tiến trình Bàn Việc. dong_bo() một lượt lấy từ máy chủ rồi ap(); ap() ghi tệp luật được quản lý; ky_nang_cc() nguồn cho
    .claude/skills; luat() chữ luật cứng cho khối quy tắc; trang_thai() khoá tram.ky_nang; lenh, them, ho_so cho ba cổng POST; van_de()."""

    def __init__(self, thu_muc, goc=None, kenh='mac-dinh', gio=time.time, ghi=None):
        self.thu_muc = thu_muc
        self.goc = goc or os.path.join(os.environ.get('LOCALAPPDATA') or tempfile.gettempdir(), 'BanViec', 'cong-ty')
        self.kenh = kenh_mac_dinh() if kenh == 'mac-dinh' else kenh
        self.gio = gio
        self.ghi = ghi or (lambda s: None)
        self.loi = ''
        self._khoa = threading.RLock()
        self.so = self._doc()

    # ---- sổ trên máy

    def _p(self, *p):
        return os.path.join(self.goc, *p)

    def _doc(self):
        so = _trong()
        try:
            j = gat.doc_json(self._p('so.json'))[0]
        except (OSError, ValueError):
            j = None
        if isinstance(j, dict):
            for k, v in so.items():
                if type(j.get(k)) is type(v) or (k == 'ho_so' and isinstance(j.get(k), dict)):
                    so[k] = j[k]
        return so

    def _luu(self):
        self.so['luc'] = int(self.gio())
        try:
            os.makedirs(self.goc, exist_ok=True)
            gat.ghi_json(self._p('so.json'), self.so, bak=True, ma_hoa='utf-8', ensure_ascii=False)
        except OSError:
            pass

    def _thu(self, loai, ten):
        return self._p(loai, *ten.split('/'))

    def _doc_thu(self, d):
        tep = {}
        for g, ds, fs in os.walk(d):
            ds[:] = sorted(x for x in ds if not x.startswith('.'))
            for f in fs:
                rel = os.path.relpath(os.path.join(g, f), d).replace(os.sep, '/')
                try:
                    with open(os.path.join(g, f), encoding='utf-8', newline='') as fh:
                        tep[rel] = fh.read()
                except (OSError, UnicodeDecodeError):
                    continue
        return tep

    def _ghi_thu(self, d, tep):
        """Ghi cả mục vào thư mục tạm rồi thay một lần: không bao giờ để mục nửa cũ nửa mới."""
        tam = d + '.tam'
        shutil.rmtree(tam, ignore_errors=True)
        for rel, chu in tep.items():
            p = os.path.join(tam, *rel.split('/'))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            gat.ghi_de(p, chu.encode('utf-8'))        # đúng từng byte: mã băm của mục tính trên chữ này
        cu = d + '.cu'
        shutil.rmtree(cu, ignore_errors=True)
        if os.path.isdir(d):
            os.rename(d, cu)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        os.rename(tam, d)
        shutil.rmtree(cu, ignore_errors=True)

    # ---- kênh

    def _goi(self, loai, d):
        if not self.kenh:
            raise LookupError(CAU['chua-kenh'])
        d = dict(d, phien_ban_luat=self.so['phien_ban_luat'])      # B47: mỗi tin mang phiên bản luật trạm đang giữ
        try:
            r = self.kenh(loai, d)
        except Exception:
            raise LookupError(CAU['chua-kenh'])
        if not isinstance(r, dict):
            raise LookupError(CAU['chua-kenh'])
        if r.get('error'):
            raise LookupError(str(r['error'])[:200])
        return r

    # ---- đồng bộ từ máy chủ

    def dong_bo(self):
        """Một lượt: hỏi danh sách theo vai, lấy mục nào đổi mã băm, kiểm lại mã băm, bỏ mục máy chủ thôi phát, rồi ap(). True khi xong."""
        with self._khoa:
            try:
                r = self._goi('ky_nang_ds', {'dang_dung': {k: m['phien_ban'] for k, m in self.so['muc'].items()}})
                ds = [x for x in r.get('ds') or [] if isinstance(x, dict) and isinstance(x.get('khoa'), str) and KHOA.match(x['khoa'])
                      and isinstance(x.get('sha'), str) and re.fullmatch(r'[0-9a-f]{64}', x['sha']) and type(x.get('phien_ban')) is int][:100]
                moi = {}
                for x in ds:
                    k, cu = x['khoa'], self.so['muc'].get(x['khoa'])
                    d = self._thu('muc', k)
                    if not (cu and cu.get('sha') == x['sha'] and bam(self._doc_thu(d)) == x['sha']):
                        lay = self._goi('ky_nang_lay', {'khoa': k})
                        tep = lay.get('tep')
                        if lay.get('khoa') != k or lay.get('sha') != x['sha'] or kiem_tep(tep) or bam(tep) != x['sha']:
                            self.ghi('Bỏ qua mục %s từ máy chủ: mã băm không khớp.' % k)
                            if cu:
                                moi[k] = cu
                            continue
                        self._ghi_thu(d, tep)
                    moi[k] = {'phien_ban': x['phien_ban'], 'sha': x['sha'], 'cung': k.startswith('quy-tac/'),
                              'mo_ta': str(x.get('mo_ta') or '')[:240]}
                for k in set(self.so['muc']) - set(moi):              # máy chủ thôi phát: bỏ bản đã kiểm trên máy (của Bàn Việc, không phải của người)
                    shutil.rmtree(self._thu('muc', k), ignore_errors=True)
                self.so.update(muc=moi, phien_ban_luat=str(r.get('phien_ban_luat') or '')[:16],
                               vai=[v for v in r.get('vai') or [] if isinstance(v, str) and TEN.match(v)][:10],
                               ten_chuan=loc_ten_chuan(r.get('ten_chuan')) or self.so['ten_chuan'])      # máy chủ bản cũ không gửi: giữ bảng đang có
                self.loi = ''
            except LookupError as e:
                self.loi = str(e)
                return False
            except OSError:
                self.loi = 'Chưa ghi được kỹ năng của công ty lên máy này. Bàn Việc tự thử lại.'
                return False
            finally:
                self._luu()
            self.ap()
            return True

    def luat(self):
        """Chữ của tệp luật được quản lý: mọi luật cứng của công ty, xếp theo khoá. '' khi máy chủ chưa phát luật nào."""
        with self._khoa:
            phan = []
            for k in sorted(k for k, m in self.so['muc'].items() if m.get('cung')):
                tep = self._doc_thu(self._thu('muc', k))
                if bam(tep) != self.so['muc'][k]['sha']:
                    continue                                       # bản trên máy bị đụng: không đưa, lượt đồng bộ sau lấy lại
                phan.append('## %s (phiên bản %d)\n\n' % (k.split('/')[-1], self.so['muc'][k]['phien_ban'])
                            + '\n\n'.join(tep[r].strip() for r in ['SKILL.md'] + sorted(r for r in tep if r != 'SKILL.md')))
            if not phan:
                return ''
            return ('# Luật cứng của công ty (máy chủ phát, phiên bản %s)\n\nTệp do Bàn Việc quản lý, chỉ đọc: sửa ở đây sẽ bị ghi lại. '
                    'Luật này đứng trên mọi kỹ năng và mọi luật cá nhân.\n\n' % (self.so['phien_ban_luat'] or '?')) + '\n\n'.join(phan) + '\n'

    def ap(self):
        """Ghi tệp luật được quản lý (chỉ đọc). Mã băm lệch với lần ghi trước là bị sửa: ghi lại và đánh dấu để kể về máy chủ."""
        with self._khoa:
            p = os.path.join(self.thu_muc, TEP_LUAT)
            muon = self.luat()
            try:
                with open(p, encoding='utf-8', newline='') as f:
                    cu = f.read()
            except FileNotFoundError:
                cu = None
            except (OSError, UnicodeDecodeError):
                cu = ''
            if self.so['luat_sha'] and (cu is None or _bam_chu(cu) != self.so['luat_sha']):
                self.so['bi_sua'] = int(self.gio())
                self.ghi('Tệp luật công ty trên máy bị sửa hay xoá: Bàn Việc đã ghi lại bản của máy chủ và báo người điều hành.')
            if cu == muon or (cu is None and not muon):
                self._luu()
                return False
            try:
                if os.path.exists(p):
                    os.chmod(p, stat.S_IREAD | stat.S_IWRITE)
                if muon:
                    os.makedirs(os.path.dirname(p), exist_ok=True)
                    gat.ghi_de(p, muon, ma_hoa='utf-8', xuong_dong='\n')
                    os.chmod(p, stat.S_IREAD)
                elif os.path.exists(p):
                    os.remove(p)
                self.so['luat_sha'] = _bam_chu(muon) if muon else ''
            except OSError:
                return False
            finally:
                self._luu()
            return True

    def tep_luat(self):
        """(đường dẫn tệp luật được quản lý, đường dẫn tệp luật cá nhân) để khối quy tắc trỏ tới; '' khi chưa có."""
        p = os.path.join(self.thu_muc, TEP_LUAT)
        r = os.path.join(self.thu_muc, LUAT_RIENG)
        return (p if self.so['luat_sha'] and os.path.isfile(p) else ''), (r if os.path.isfile(r) else '')

    def ky_nang_cc(self):
        """{tên: thư mục} cho .claude/skills: kỹ năng của tôi đang bật, rồi kỹ năng công ty và vai trò (trùng tên thì công ty thắng)."""
        with self._khoa:
            ra = {t: self._thu('toi', t) for t, m in self.so['toi'].items() if m.get('bat') and not m.get('quet')}
            for k, m in sorted(self.so['muc'].items()):
                if not m.get('cung') and bam(self._doc_thu(self._thu('muc', k))) == m['sha']:
                    ra[k.split('/')[-1]] = self._thu('muc', k)
            return ra

    # ---- trang

    def trang_thai(self):
        """Khoá tram.ky_nang (hợp đồng B45): {dang: [{ma, ten, mo_ta, nguon, bat}], kho: [{ma, ten, mo_ta, ly_do, da_cai}]} cộng
        cau (vì sao còn trống), quy_tac (phiên bản, số luật, bị sửa) và hoc_hoi (câu hỏi hồ sơ trạm, đã gửi chưa)."""
        with self._khoa:
            dang = [{'ma': k, 'ten': k.split('/')[-1], 'mo_ta': m.get('mo_ta', ''), 'nguon': 'vai' if '/vai-tro/' in k else 'cong-ty', 'bat': True}
                    for k, m in sorted(self.so['muc'].items()) if not m.get('cung')]
            dang += [{'ma': 'toi/' + t, 'ten': m.get('ten') or t, 'mo_ta': m.get('mo_ta', ''), 'nguon': 'toi', 'bat': bool(m.get('bat')),
                      'quet': list(m.get('quet') or [])[:30], 'de_xuat': m.get('de_xuat', '')} for t, m in sorted(self.so['toi'].items())]
            kho = [{'ma': g['khoa'], 'ten': g['khoa'].split('/')[-1], 'mo_ta': (self.so['muc'].get(g['khoa']) or {}).get('mo_ta', ''),
                    'ly_do': g.get('ly_do', ''), 'da_cai': g['khoa'] in self.so['muc']} for g in self.so['goi_y']]
            co_luat = sum(1 for m in self.so['muc'].values() if m.get('cung'))
            return {'dang': dang, 'kho': kho, 'cau': self.loi or ('' if self.kenh else CAU['chua-kenh']),
                    'quy_tac': {'phien_ban': self.so['phien_ban_luat'], 'so_luat': co_luat, 'bi_sua': self._bi_sua()},
                    'hoc_hoi': {'can': self.so['ho_so'] is None, 'cau_hoi': [{'ma': m, 'cau': c} for m, c in CAU_HOI]}}

    def ten_chuan(self):
        """Khoá tram.ten_chuan (B52): bảng tên chuẩn của công ty; None khi chưa lấy được lần nào."""
        with self._khoa:
            return dict(self.so['ten_chuan']) or None

    def _bi_sua(self):
        return bool(self.so['bi_sua'] and self.gio() - self.so['bi_sua'] < BAO_SUA)

    def lenh(self, lenh, ma):
        """POST /api/ky-nang {lenh, ma}: cai (lấy ngay một kỹ năng công ty), bat, tat, xoa, de-xuat (chỉ kỹ năng của tôi)."""
        ma = str(ma or '')
        if lenh not in LENH:
            return {'loi': 'Lệnh không đúng.'}
        with self._khoa:
            if lenh == 'cai':
                if not KHOA.match(ma) or ma.startswith('quy-tac/'):
                    return {'loi': CAU['khong-co']}
                self.dong_bo()
                if ma in self.so['muc']:
                    return {'ok': True, 'msg': 'Đã cài kỹ năng %s.' % ma.split('/')[-1]}
                return {'loi': self.loi or 'Máy chủ không phát kỹ năng này cho bàn của bạn.'}
            if not ma.startswith('toi/'):
                return {'loi': CAU['khoa'] if ma in self.so['muc'] else CAU['khong-co']}
            t = ma[4:]
            m = self.so['toi'].get(t)
            if not m:
                return {'loi': CAU['khong-co']}
            if lenh in ('bat', 'de-xuat') and m.get('quet'):
                return {'loi': CAU['quet'], 'quet': m['quet']}
            if lenh == 'bat':
                m['bat'] = True
            elif lenh == 'tat':
                m['bat'] = False
            elif lenh == 'xoa':
                shutil.rmtree(self._thu('toi', t), ignore_errors=True)
                del self.so['toi'][t]
            else:
                try:
                    r = self._goi('ky_nang_de_xuat', {'ten': t, 'tang': 'cong-ty', 'tep': self._doc_thu(self._thu('toi', t)),
                                                      'ly_do': 'Người dùng đề xuất từ Bàn Việc.'})
                except LookupError as e:
                    return {'loi': str(e)}
                m['de_xuat'] = str(r.get('ma') or '')[:40]
                self._luu()
                return {'ok': True, 'msg': str(r.get('msg') or 'Đã gửi đề xuất.')[:300]}
            self._luu()
            return {'ok': True}

    def them(self, ten, tep):
        """POST /api/ky-nang-them {ten, tep}: kiểm, quét tĩnh, lưu vào kỹ năng của tôi. Sạch thì bật ngay; đáng ngờ thì lưu mà không bật."""
        t = ten_tu(ten)
        if not t:
            return {'loi': 'Đặt tên cho kỹ năng (chữ và số).'}
        if isinstance(tep, dict):
            tep = {str(k).replace('\\', '/').lstrip('/'): v for k, v in list(tep.items())[:TOI_DA_FILE + 1]}
        loi = kiem_tep(tep)
        if loi:
            return {'loi': loi}
        with self._khoa:
            if t not in self.so['toi'] and len(self.so['toi']) >= TOI_DA_TOI:
                return {'loi': 'Đã có %d kỹ năng của bạn. Xoá bớt rồi thêm.' % TOI_DA_TOI}
            q = quet(tep)
            try:
                self._ghi_thu(self._thu('toi', t), tep)
            except OSError:
                return {'loi': 'Chưa lưu được kỹ năng lên máy. Thử lại.'}
            self.so['toi'][t] = {'ten': str(ten).strip()[:60], 'mo_ta': mo_ta(tep['SKILL.md']), 'bat': not q, 'quet': q, 'luc': int(self.gio()),
                                 'de_xuat': ''}
            self._luu()
            return {'ok': True, 'ma': 'toi/' + t, 'quet': q, 'bat': not q,
                    'msg': 'Đã thêm và bật kỹ năng.' if not q else 'Đã lưu nhưng chưa bật: có chỗ đáng ngờ.'}

    def phan_hoi(self, viec, cau_sua):
        """POST /api/phan-hoi (B53): người dùng bấm "Chưa đúng" ở một câu trả lời hay một việc trợ lý đã làm, kèm câu sửa. Gửi về máy chủ
        qua kênh (GIAO-THUC mục 21, loại phan_hoi); chỉ chữ, cắt ngắn ở đây, máy chủ giới hạn số phản hồi mỗi ngày."""
        cau = ' '.join(cau_sua.split())[:800] if isinstance(cau_sua, str) else ''
        if len(cau) < 8:
            return {'loi': 'Viết rõ hơn một chút để công ty biết phải sửa thế nào.'}
        try:
            self._goi('phan_hoi', {'viec': ' '.join(viec.split())[:200] if isinstance(viec, str) else '', 'cau_sua': cau})
        except LookupError as e:
            return {'loi': str(e)}
        return {'ok': True}

    def ho_so(self, tra_loi):
        """Học hỏi lần đầu (B47): câu trả lời ngắn của người dùng thành hồ sơ trạm, gửi máy chủ (chỉ JSON hồ sơ), nhận gợi ý kỹ năng."""
        if not isinstance(tra_loi, dict):
            return {'loi': 'Câu trả lời không hợp lệ.'}
        hs = {m: ' '.join(str(tra_loi.get(m) or '').split())[:300] for m, _ in CAU_HOI}
        if not any(hs.values()):
            return {'loi': 'Trả lời ít nhất một câu.'}
        with self._khoa:
            hs.update(vai=list(self.so['vai']), ky_nang_dang_co=sorted(self.ky_nang_cc())[:40], phien_ban_luat=self.so['phien_ban_luat'])
            if len(json.dumps(hs, ensure_ascii=False)) > HO_SO_TOI_DA:
                return {'loi': 'Câu trả lời quá dài.'}
            try:
                r = self._goi('ho_so', {'ho_so': hs})
            except LookupError as e:
                return {'loi': str(e)}
            self.so['ho_so'] = hs
            self.so['goi_y'] = [{'khoa': g['khoa'], 'ly_do': str(g.get('ly_do') or '')[:200]} for g in r.get('goi_y') or []
                                if isinstance(g, dict) and isinstance(g.get('khoa'), str) and KHOA.match(g['khoa'])][:20]
            self._luu()
            return {'ok': True, 'goi_y': len(self.so['goi_y'])}

    def van_de(self):
        """Mã kể về máy chủ: quy-tac-bi-sua trong một ngày sau lần thấy tệp luật bị sửa."""
        return ['quy-tac-bi-sua'] if self._bi_sua() else []
