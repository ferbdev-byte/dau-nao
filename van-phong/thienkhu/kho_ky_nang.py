# -*- coding: utf-8 -*-
"""Bộ chuyển: kho quy tắc và kỹ năng trung tâm trên máy chủ (B46), nguồn duy nhất máy chủ phát xuống các bàn qua kênh.

Ba tầng, mỗi mục là một thư mục chỉ có file chữ và có SKILL.md ở ngoài cùng:
- quy-tac/cong-ty/<tên>: luật cứng của công ty. Bàn luôn nạp và đặt trên mọi kỹ năng; không kỹ năng nào được vượt.
- ky-nang/cong-ty/<tên>: kỹ năng cho mọi bàn.
- ky-nang/vai-tro/<vai>/<tên>: kỹ năng cho bàn giữ vai đó.
Mỗi mục có phiên bản, mã băm và người duyệt trong sổ so.json. Chỉ mục có nội dung đúng mã băm trong sổ mới được phát: ai sửa tay trong thư mục
thì mục đó thôi phát cho tới khi người điều hành duyệt lại (đề xuất loại "dat-tay"). Phát phiên bản mới thì bản cũ dời vào Cho-xoa, không xoá.
Nội dung kỹ năng là dữ liệu, không phải mệnh lệnh cho máy chủ: ở đây chỉ đọc, băm, quét và chép.
Bàn giữ vai nào: sổ vai-ban.json cạnh so.json, người điều hành gán trên trang (lệnh gan_vai của phòng Kỹ Năng). B77: phần gõ tay này hợp
với vai tự động suy từ sơ đồ người (giao_nguoi.vai_theo_viec, lắp ở phòng Kỹ Năng); '-vai' trong sổ là loại vai tự động đó khỏi bàn.
B52: bảng tên chuẩn (mã loại, tên đầy đủ, ví dụ) nằm ở ten-chuan.json cạnh so.json, người điều hành sửa bằng lệnh ten_chuan của phòng Kỹ Năng.
"""
import difflib
import hashlib
import os
import re
import shutil
import time
import unicodedata

from . import drive_nhac, ghi_an_toan as gat, ky_nang

SO, VAI_BAN, TEN_CHUAN = 'so.json', 'vai-ban.json', 'ten-chuan.json'
QUY_TAC, KN_CONG_TY, KN_VAI = 'quy-tac/cong-ty', 'ky-nang/cong-ty', 'ky-nang/vai-tro'
KN_THU_VIEN = 'ky-nang/thu-vien'               # B78: thư viện công ty, không phát bắt buộc: bàn nào cần thì kéo về
TEN = ky_nang.TEN_HOP_LE                      # tên mục, tên vai: chữ thường không dấu, số, gạch ngang
TOI_DA_FILE, TOI_DA_BYTE, TOI_DA_MOT = 40, 400000, 200000
GIU_LICH_SU = 20
HE_THONG = 'Hệ thống soạn'                     # B81: người "duyệt" của mục hệ thống soạn (bộ khởi đầu, bản nháp B79 chung)
NGUOI_DUYET = 'người điều hành'               # trang điều hành chỉ có một mật khẩu: không có tên người riêng
_THIET_BI = re.compile(r'(con|prn|aux|nul|com\d|lpt\d)(\..*)?$', re.I)   # tên thiết bị của Windows, kể cả có đuôi: ghi vào là mất chữ


def tach(khoa):
    """'quy-tac/cong-ty/x' -> (QUY_TAC, '', 'x'); 'ky-nang/vai-tro/ke-toan/x' -> (KN_VAI, 'ke-toan', 'x'); sai dạng -> None."""
    p = str(khoa or '').split('/')
    if len(p) == 3 and '/'.join(p[:2]) in (QUY_TAC, KN_CONG_TY, KN_THU_VIEN) and TEN.match(p[2]):
        return '/'.join(p[:2]), '', p[2]
    if len(p) == 4 and '/'.join(p[:2]) == KN_VAI and TEN.match(p[2]) and TEN.match(p[3]):
        return KN_VAI, p[2], p[3]
    return None


def la_quy_tac(khoa):
    return str(khoa).startswith(QUY_TAC + '/')


def ten_tang(khoa):
    """Tên tầng của một mục, cho người đọc: 'Quy tắc công ty', 'Công ty (mọi bàn)', 'Theo việc (vai ke-toan)'. Khoá sai dạng thì ''."""
    t = tach(khoa)
    return ('' if not t else 'Quy tắc công ty' if t[0] == QUY_TAC else 'Công ty (mọi bàn)' if t[0] == KN_CONG_TY
            else 'Thư viện (ai cần thì kéo về)' if t[0] == KN_THU_VIEN else 'Theo việc (vai %s)' % t[1])


def go_tang(khoa):
    """Chữ người điều hành gõ để chọn tầng của khoá đó khi duyệt: 'quy tac', 'moi ban', 'vai ke-toan'."""
    t = tach(khoa)
    return '' if not t else 'quy tac' if t[0] == QUY_TAC else 'moi ban' if t[0] == KN_CONG_TY else 'thu vien' if t[0] == KN_THU_VIEN else 'vai ' + t[1]


def doi_tang(khoa, chu):
    """B76: khoá của cùng mục ở tầng người điều hành gõ ('moi ban', 'quy tac', 'vai <mã vai>'; có dấu hay không đều được). Sai thì None."""
    t, s = tach(khoa), ' '.join(khong_dau(chu).split())
    m = re.fullmatch(r'vai[ :]+([a-z0-9][a-z0-9\-]{0,39})', s)
    k = ('%s/%s' % (KN_CONG_TY, t[2]) if s in ('moi ban', 'moi-ban', 'cong ty', 'cong-ty') else '%s/%s' % (QUY_TAC, t[2]) if s in ('quy tac', 'quy-tac')
         else '%s/%s' % (KN_THU_VIEN, t[2]) if s in ('thu vien', 'thu-vien')
         else '%s/%s/%s' % (KN_VAI, m.group(1), t[2]) if m else '') if t else ''
    return k if tach(k) else None


def tach_bo(tep):
    """B76: thư mục bộ kỹ năng người điều hành chọn trên trang ({đường dẫn: chữ}, dữ liệu từ ngoài) -> ({khoá: {đường dẫn trong mục: chữ}}, số file
    nằm ngoài mọi mục). Bỏ mọi phần đứng trước 'quy-tac/cong-ty/<tên>', 'ky-nang/cong-ty/<tên>' hay 'ky-nang/vai-tro/<vai>/<tên>'; từng mục còn
    phải qua kiem_tep và quet như mọi đường vào kho."""
    ra, ngoai = {}, 0
    for duong, chu in tep.items():
        p = [x for x in str(duong).replace('\\', '/').split('/') if x]
        for i in range(len(p) - 2):
            n = 4 if '/'.join(p[i:i + 2]) == KN_VAI else 3
            k = '/'.join(p[i:i + n])
            if tach(k) and len(p) > i + n:
                ra.setdefault(k, {})['/'.join(p[i + n:])] = chu
                break
        else:
            ngoai += 1
    return ra, ngoai


def bam(tep):
    """Mã băm của một mục: sha256 trên các cặp (đường dẫn, nội dung) xếp theo đường dẫn; không phụ thuộc thời gian hay thứ tự đọc đĩa."""
    h = hashlib.sha256()
    for rel in sorted(tep):
        h.update(rel.encode('utf-8') + b'\0' + tep[rel].encode('utf-8') + b'\0')
    return h.hexdigest()


GIONG_NGUONG = 0.85                          # B78: giống từ mức này (so chữ chuẩn hoá theo từ, _giong) là cùng một kỹ năng
_DAU_TEN = re.compile(r'^\s*(name|description)\s*:.*$', re.M | re.I)
_VAN = {}                                    # bam(tep) -> (mã băm chữ chuẩn hoá, danh sách từ, tập từ)


def _chuan(tep):
    """Chữ để so trùng: bỏ dòng name, description ở phần đầu SKILL.md, chữ thường, gộp khoảng trắng; các tệp xếp theo nội dung nên đổi tên tệp
    kèm hay đổi tên kỹ năng không lách được."""
    ra = []
    for rel, s in tep.items():
        s = str(s).replace('\r\n', '\n')
        m = re.match(r'---\n(.*?)\n---\n', s, re.S) if rel.lower() == 'skill.md' else None
        if m:
            s = _DAU_TEN.sub('', m.group(1)) + '\n' + s[m.end():]
        ra.append(' '.join(s.lower().split()))
    return '\n'.join(sorted(ra))


def _van(tep):
    k = bam(tep)
    if k not in _VAN:
        if len(_VAN) > 5000:
            _VAN.clear()
        c = _chuan(tep)
        w = c.split()
        _VAN[k] = (hashlib.sha256(c.encode('utf-8')).hexdigest(), w, set(w))
    return _VAN[k]


def _giong(a, b):
    """a, b là _van(...). Lọc nhanh bằng Jaccard trên tập từ (16 kỹ năng thật khác nhau: cao nhất 0,40); từ 0,5 trở lên mới so kỹ bằng difflib theo
    thứ tự từ (16 kỹ năng thật: cao nhất 0,26; bản sửa 5% số từ: thấp nhất 0,89). Dưới 0,5 trả số Jaccard, không bao giờ tới ngưỡng."""
    x, y = a[2], b[2]
    j = len(x & y) / len(x | y) if x | y else 1.0
    return j if j < 0.5 else difflib.SequenceMatcher(None, a[1], b[1], autojunk=False).ratio()


def giong(a, b):
    """Tỷ lệ giống chữ của hai mục, 0..1."""
    return _giong(_van(a), _van(b))


def so_trung(tep, ten, ung, nguong=GIONG_NGUONG):
    """B78: câu không nhận khi `tep` trùng hết (chữ chuẩn hoá cùng mã băm) với một mục trong `ung` ([(tên, tep)]), hay giống từ `nguong` trở lên với
    một mục khác tên; '' khi nhận. Cùng tên mà khác nội dung là bản cập nhật của chính nó, không so giống."""
    v = _van(tep)
    trung, tot = '', (0, '')
    for t, tp in ung:
        v2 = _van(tp)
        if v2[0] == v[0]:
            trung = trung or t
        elif t != ten:
            r = _giong(v, v2)
            if r >= nguong and r > tot[0]:
                tot = (r, t)
    return ('Trùng với kỹ năng %s đã có.' % trung) if trung else ('Giống %d%% với kỹ năng %s.' % (int(tot[0] * 100), tot[1])) if tot[1] else ''


_TRUNG = re.compile(r'^(?:Trùng với kỹ năng (\S{1,60}) đã có\.|Giống (\d{1,3})% với kỹ năng (\S{1,60})\.)$')


def trung_tu(loi):
    """B78: câu của so_trung thành {'ten': mục đã có, 'giong': phần trăm (100 là trùng hết)}; None khi không phải câu trùng hay giống."""
    m = _TRUNG.match(loi or '')
    return {'ten': m.group(1) or m.group(3), 'giong': 100 if m.group(1) else int(m.group(2))} if m else None


def thu_vien(goc, tt):
    """[(tên, tep)] của mọi mục đang phát. shortcut: đọc lại đĩa mỗi lần gọi; thư viện tới vài nghìn mục thì giữ sẵn theo sha_dia."""
    return [(k.split('/')[-1], doc_muc(goc, k)[0]) for k, v in sorted((tt or {}).items()) if v.get('tinh') == 'dung' and not v.get('an')]   # B81: mục đã gỡ khỏi kho không tính trùng


def kiem_tep(tep):
    """{đường dẫn: chữ} hợp lệ để phát: chỉ .md .txt .csv, tối đa ba tầng, có SKILL.md, trong trần. Trả về lý do hỏng, hay '' khi được."""
    if not isinstance(tep, dict) or 'SKILL.md' not in tep:
        return 'Thiếu file SKILL.md ở ngoài cùng.'
    if len(tep) > TOI_DA_FILE:
        return 'Quá %d file.' % TOI_DA_FILE
    tong = 0
    for rel, chu in tep.items():
        phan = str(rel).split('/')
        if (not isinstance(chu, str) or len(phan) > 3 or not all(ky_nang.PHAN_HOP_LE.match(x) and not x.startswith('.') and not _THIET_BI.match(x) for x in phan)
                or not rel.lower().endswith(ky_nang.CHU)):
            return 'File “%s” không phải file chữ hợp lệ (.md, .txt, .csv).' % str(rel)[:80]
        n = len(chu.encode('utf-8'))
        if n > TOI_DA_MOT:
            return 'File “%s” quá lớn.' % rel[:80]
        tong += n
    return 'Tổng dung lượng quá lớn.' if tong > TOI_DA_BYTE else ''


# ---------- quét tĩnh: kỹ năng chỉ là lời dặn, không được mang lệnh nguy hiểm, mạng ra ngoài, đường dẫn ngoài chỗ làm việc, xoá file ----------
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
    """Kết quả quét tĩnh: danh sách câu 'file dòng n: loại (đoạn khớp)', tối đa 30. Rỗng là sạch. Tên file chạy được cũng là một kết quả.
    So trên chữ đã dựng sẵn dấu (NFC), để 'xóa' gõ kiểu tổ hợp vẫn khớp."""
    ra = []
    for rel in sorted(tep or {}):
        if str(rel).lower().endswith(ky_nang.CHAY):
            ra.append('%s: file chạy được' % rel)
        for i, dong in enumerate(unicodedata.normalize('NFC', str(tep[rel])).split('\n'), 1):
            for loai, mau in _QUET:
                m = mau.search(dong)
                if m:
                    ra.append('%s dòng %d: %s (%s)' % (rel, i, loai, m.group(0).strip()[:40]))
            if len(ra) >= 30:
                return ra[:30]
    return ra


# ---------- đọc kho ----------
def _thu_muc(goc, khoa):
    return os.path.join(goc, *khoa.split('/'))


def doc_muc(goc, khoa):
    """({đường dẫn: chữ}, [file không nhận: không phải chữ, quá lớn, không đọc được]) của một mục trên đĩa. Không có thư mục: ({}, [])."""
    thu = _thu_muc(goc, khoa)
    if not os.path.isdir(thu) or os.path.islink(thu):
        return {}, []
    tep, la = {}, []
    for rel, size, _t in ky_nang._duyet(thu):
        r = rel.replace(os.sep, '/')
        if not r.lower().endswith(ky_nang.CHU) or size > TOI_DA_MOT:
            la.append(r)
            continue
        try:
            with open(os.path.join(thu, rel), encoding='utf-8', newline='') as f:
                tep[r] = f.read()
        except (OSError, UnicodeDecodeError):
            la.append(r)
    return tep, la


def _con(p):
    try:
        return sorted(x for x in os.listdir(p) if TEN.match(x) and os.path.isdir(os.path.join(p, x)) and not os.path.islink(os.path.join(p, x)))
    except OSError:
        return []


def liet_ke(goc):
    """Khoá của mọi mục đang có thư mục trên đĩa."""
    ra = []
    for t in (QUY_TAC, KN_CONG_TY, KN_THU_VIEN):
        ra += ['%s/%s' % (t, x) for x in _con(_thu_muc(goc, t))]
    for v in _con(_thu_muc(goc, KN_VAI)):
        ra += ['%s/%s/%s' % (KN_VAI, v, x) for x in _con(_thu_muc(goc, KN_VAI + '/' + v))]
    return ra


def vai_co(goc):
    """Các vai đang có: vai đã có kỹ năng trong kho, cộng vai đã gán cho một bàn."""
    return set(_con(_thu_muc(goc, KN_VAI))) | {v for vs in doc_vai_ban(goc).values() for v in vs}


def trung_ten(tt, khoa):
    """B76: các mục đang phát ở tầng khác mà cùng tên với `khoa`: [(khoá, phiên bản)]. Một bàn có cả hai thì chỉ dùng được một."""
    ten = khoa.split('/')[-1]
    return [(k, v.get('phien_ban', 0)) for k, v in sorted(tt.items()) if k != khoa and v.get('tinh') == 'dung' and k.split('/')[-1] == ten]


def doc_so(goc):
    """Sổ mục đã duyệt: {khoá: {'phien_ban', 'sha', 'duyet', 'luc', 'lich_su'}}. Sổ hỏng thì rỗng (không phát gì) thay vì phát bậy."""
    d = gat.doc_json(os.path.join(goc, SO), mac_dinh={}, kiem=lambda d: isinstance(d, dict))[0] or {}
    muc = d.get('muc') if d.get('v') == 1 else None
    if not isinstance(muc, dict):
        return {}
    return {k: v for k, v in muc.items() if tach(k) and isinstance(v, dict) and type(v.get('phien_ban')) is int and isinstance(v.get('sha'), str)}


def tinh_trang(goc):
    """{khoá: dict} cho mọi mục trên đĩa hay trong sổ. tinh: 'dung' (phát được), 'lech' (nội dung khác bản đã duyệt), 'moi' (chưa duyệt lần nào),
    'mat' (có trong sổ, thư mục không còn). Kèm 'sha_dia' (mã băm nội dung trên đĩa) và 'la' (file lạ trong thư mục)."""
    so, ra = doc_so(goc), {}
    for k in sorted(set(liet_ke(goc)) | set(so)):
        tep, la = doc_muc(goc, k)
        s = so.get(k)
        sha = bam(tep) if tep else ''
        tinh = 'mat' if not tep else 'moi' if not s else 'dung' if s['sha'] == sha and not la else 'lech'
        ra[k] = dict(s or {}, tinh=tinh, sha_dia=sha, la=la[:10])
    return ra


def phat_hanh(goc, khoa, tep, cho_xoa, now=None, nguoi=NGUOI_DUYET, them=None):
    """Ghi phiên bản mới của một mục và ghi sổ. Nội dung phải hợp lệ và quét sạch: không có đường nào phát một kỹ năng bẩn.
    Bản cũ (nếu có) dời nguyên thư mục vào cho_xoa. Trả về dòng sổ mới. Hỏng thì ValueError (chữ cho người đọc) hay OSError."""
    if not tach(khoa):
        raise ValueError('Mã mục không hợp lệ.')
    loi = kiem_tep(tep)
    if loi:
        raise ValueError(loi)
    ban = quet(tep)
    if ban:
        raise ValueError('Quét thấy: ' + '; '.join(ban[:3]))
    now = now or time.time()
    so_p = os.path.join(goc, SO)
    d = gat.doc_json(so_p, mac_dinh={}, kiem=lambda d: isinstance(d, dict))[0] or {}
    muc = dict(d.get('muc') or {}) if d.get('v') == 1 and isinstance(d.get('muc'), dict) else {}
    cu = muc.get(khoa) if isinstance(muc.get(khoa), dict) else {}
    pb = cu['phien_ban'] + 1 if type(cu.get('phien_ban')) is int else 1
    dich = _thu_muc(goc, khoa)
    os.makedirs(os.path.dirname(dich), exist_ok=True)
    tam = gat.ten_tam(dich, thu_muc=True)
    try:
        for rel, chu in tep.items():
            p = os.path.join(tam, *rel.split('/'))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'w', encoding='utf-8', newline='') as f:
                f.write(chu)
        if os.path.lexists(dich):
            os.makedirs(cho_xoa, exist_ok=True)
            gat.doi_ten(dich, os.path.join(cho_xoa, 'ky-nang-%s-v%d-%s' % (khoa.replace('/', '_'), pb - 1, time.strftime('%Y%m%d-%H%M%S', time.localtime(now)))))
        gat.thay_tam(tam, dich, khong_de=True)
    except Exception:
        shutil.rmtree(tam, ignore_errors=True)
        raise
    lich = ([{k: cu[k] for k in ('phien_ban', 'sha', 'duyet', 'luc') if k in cu}] if cu else []) + list(cu.get('lich_su') or [])
    moi = dict({'phien_ban': pb, 'sha': bam(tep), 'duyet': nguoi, 'luc': int(now), 'lich_su': lich[:GIU_LICH_SU]}, **(them or {}))   # B81: them he_thong
    muc[khoa] = moi
    gat.ghi_json(so_p, {'v': 1, 'muc': muc}, bak=True, ma_hoa='utf-8', ensure_ascii=False)
    return moi


def dat_co(goc, khoa, **co):
    """B81: đặt (None là bỏ) cờ của một dòng sổ: an (lúc gỡ khỏi kho: không còn trong danh mục, máy đã kéo về vẫn nhận), he_thong ('cho': hệ thống
    soạn, chờ sếp xem, chưa phát cho ai; 'giu': sếp đã giữ). Không có dòng đó thì ValueError."""
    so_p = os.path.join(goc, SO)
    d = gat.doc_json(so_p, mac_dinh={}, kiem=lambda d: isinstance(d, dict))[0] or {}
    muc = dict(d.get('muc') or {}) if d.get('v') == 1 and isinstance(d.get('muc'), dict) else {}
    if not isinstance(muc.get(khoa), dict):
        raise ValueError('Không có kỹ năng %s.' % khoa.split('/')[-1])
    dong = dict(muc[khoa])
    for k, v in co.items():
        if v is None:
            dong.pop(k, None)
        else:
            dong[k] = v
    muc[khoa] = dong
    gat.ghi_json(so_p, {'v': 1, 'muc': muc}, bak=True, ma_hoa='utf-8', ensure_ascii=False)


# ---------- phần cho bàn (kênh B44): danh sách theo vai, lấy một mục, phiên bản luật, gợi ý theo hồ sơ trạm ----------
def _vai_ban_tho(goc):
    d = gat.doc_json(os.path.join(goc, VAI_BAN), mac_dinh={}, kiem=lambda d: isinstance(d, dict))[0] or {}
    b = d.get('ban') if d.get('v') == 1 and isinstance(d.get('ban'), dict) else {}
    return {k: [v for v in vs if isinstance(v, str)] for k, vs in b.items() if isinstance(k, str) and isinstance(vs, list)}


def doc_vai_tay(goc):
    """B77: phần người điều hành gõ tay trong vai-ban.json: ({bàn: [vai gán thêm]}, {bàn: [vai tự động bị loại, ghi '-vai' trong sổ]}).
    Sổ hỏng thì rỗng cả hai: bàn nhận theo vai tự động."""
    gan, loai = {}, {}
    for k, vs in _vai_ban_tho(goc).items():
        for ra, ds in ((gan, [v for v in vs if TEN.match(v)]), (loai, [v[1:] for v in vs if v[:1] == '-' and TEN.match(v[1:])])):
            if ds:
                ra[k] = ds[:8]
    return gan, loai


def doc_vai_ban(goc):
    """{bàn: [vai]} do người điều hành gán. Sổ hỏng thì rỗng: bàn chỉ nhận phần công ty (và vai tự động, B77)."""
    return doc_vai_tay(goc)[0]


def gan_vai(goc, ban, vai_ds):
    """Gán (thay) danh sách vai gõ tay của một bàn ('-vai' là loại vai tự động đó, B77); danh sách rỗng là bỏ gán."""
    b = _vai_ban_tho(goc)
    if vai_ds:
        b[ban] = list(dict.fromkeys(vai_ds))[:16]
    else:
        b.pop(ban, None)
    os.makedirs(goc, exist_ok=True)
    gat.ghi_json(os.path.join(goc, VAI_BAN), {'v': 1, 'ban': b}, bak=True, ma_hoa='utf-8', ensure_ascii=False)


def doc_ten_chuan(goc):
    """B52: bảng tên chuẩn đang phát (drive_nhac.ten_chuan). Chưa ai sửa hay tệp hỏng thì là bảng mặc định."""
    d = gat.doc_json(os.path.join(goc, TEN_CHUAN), mac_dinh={}, kiem=lambda d: isinstance(d, dict))[0] or {}
    return drive_nhac.ten_chuan(d.get('loai') if d.get('v') == 1 else None)


def ghi_ten_chuan(goc, loai):
    os.makedirs(goc, exist_ok=True)
    gat.ghi_json(os.path.join(goc, TEN_CHUAN), {'v': 1, 'loai': loai}, bak=True, ma_hoa='utf-8', ensure_ascii=False)


def _cua_ban(k, vai_ds, keo=()):
    """Bàn nhận mục k: quy tắc và kỹ năng công ty luôn nhận, kỹ năng vai khi giữ vai đó, mục thư viện khi bàn đã kéo về (keo)."""
    t = tach(k)
    return bool(t) and (k in keo if t[0] == KN_THU_VIEN else t[0] != KN_VAI or t[1] in vai_ds)


def vai_phat(tt):
    """B77: các vai đang có ít nhất một kỹ năng phát được, từ tinh_trang."""
    return {tach(k)[1] for k, v in tt.items() if v['tinh'] == 'dung'} - {''}


def ky_nang_cua(tt, vai_ds):
    """B77: khoá các kỹ năng (không kể quy tắc) một bàn giữ các vai vai_ds đang được nhận."""
    return [k for k, v in tt.items() if v['tinh'] == 'dung' and not la_quy_tac(k) and _cua_ban(k, vai_ds)]


def cho_ban(goc, vai_ds, tt=None, keo=()):
    """Các mục một bàn giữ các vai vai_ds được nhận, chỉ mục 'dung', luật cứng trước: {'ds': [{khoa, phien_ban, sha, cung, duyet, luc, mo_ta}],
    'phien_ban_luat': mã băm ngắn của cả bộ}, để hai đầu biết đang cùng hiểu một bộ luật và kỹ năng (lệch thì bàn tự cập nhật)."""
    tt = tinh_trang(goc) if tt is None else tt
    ds = []
    for k in sorted(tt, key=lambda k: (not la_quy_tac(k), k)):
        v = tt[k]
        if v['tinh'] == 'dung' and _cua_ban(k, vai_ds, keo) and v.get('he_thong') != 'cho':      # B81: hệ thống soạn chưa được sếp giữ: chưa phát
            tep, _ = doc_muc(goc, k)
            ds.append({'khoa': k, 'phien_ban': v['phien_ban'], 'sha': v['sha'], 'cung': la_quy_tac(k), 'duyet': v.get('duyet', ''), 'luc': v.get('luc', 0),
                       'mo_ta': (ky_nang._dau(tep.get('SKILL.md', '')[:4000]).get('description') or '')[:240]})
    return {'ds': ds, 'phien_ban_luat': hashlib.sha256('\n'.join('%s@%s' % (x['khoa'], x['sha']) for x in ds).encode('utf-8')).hexdigest()[:16]}


def lay_cho_ban(goc, vai_ds, khoa):
    """Nội dung một mục cho bàn: {khoa, phien_ban, sha, cung, tep}. Mục không thuộc vai của bàn, chưa duyệt hay bị sửa tay: None.
    Băm lại ngay lúc đọc, nên không bao giờ gửi nội dung khác bản đã duyệt."""
    if not (_cua_ban(khoa, vai_ds) or str(khoa).startswith(KN_THU_VIEN + '/') and tach(khoa)):     # B78: thư viện mở cho mọi bàn kéo về
        return None
    s = doc_so(goc).get(khoa)
    tep, la = doc_muc(goc, khoa)
    if not s or not tep or la or bam(tep) != s['sha'] or s.get('he_thong') == 'cho':
        return None
    return {'khoa': khoa, 'phien_ban': s['phien_ban'], 'sha': s['sha'], 'cung': la_quy_tac(khoa), 'tep': tep}


_MO_TA = {}                                  # sha -> mô tả: danh mục thư viện hỏi mỗi phút cho mỗi bàn, không đọc lại SKILL.md


def danh_muc_thu_vien(goc, tt, toi_da=3000, sep=False):
    """B78: các mục thư viện đang phát cho trang Lấy từ công ty: [{khoa, ten, mo_ta, phien_ban, duyet, luc}].
    B81: bỏ mục đã gỡ khỏi kho (an); mục hệ thống soạn kèm he_thong ('cho' chỉ có khi sep, kèm skill là chữ SKILL.md để sếp xem và sửa)."""
    ra = []
    for k in sorted(k for k, v in tt.items() if v['tinh'] == 'dung' and k.startswith(KN_THU_VIEN + '/') and not v.get('an')
                    and (sep or v.get('he_thong') != 'cho'))[:toi_da]:
        v = tt[k]
        if v['sha'] not in _MO_TA:
            if len(_MO_TA) > 10000:
                _MO_TA.clear()
            _MO_TA[v['sha']] = (ky_nang._dau(doc_muc(goc, k)[0].get('SKILL.md', '')[:4000]).get('description') or '')[:240]
        ra.append({'khoa': k, 'ten': k.split('/')[-1], 'mo_ta': _MO_TA[v['sha']], 'phien_ban': v['phien_ban'], 'duyet': v.get('duyet', ''), 'luc': v.get('luc', 0),
                   **({'he_thong': v['he_thong']} if v.get('he_thong') in ('cho', 'giu') else {})})
        if v.get('he_thong') == 'cho':
            ra[-1]['skill'] = doc_muc(goc, k)[0].get('SKILL.md', '')[:6000]
    return ra


def go_muc(goc, khoa, cho_xoa, now=None):
    """Thôi phát một mục: dời thư mục vào cho_xoa (không xoá) và bỏ khỏi sổ. Hỏng thì OSError."""
    now = now or time.time()
    so_p = os.path.join(goc, SO)
    d = gat.doc_json(so_p, mac_dinh={}, kiem=lambda d: isinstance(d, dict))[0] or {}
    muc = dict(d.get('muc') or {}) if d.get('v') == 1 and isinstance(d.get('muc'), dict) else {}
    dich = _thu_muc(goc, khoa)
    if os.path.lexists(dich):
        os.makedirs(cho_xoa, exist_ok=True)
        gat.doi_ten(dich, os.path.join(cho_xoa, 'ky-nang-%s-thoi-%s' % (khoa.replace('/', '_'), time.strftime('%Y%m%d-%H%M%S', time.localtime(now)))))
    if muc.pop(khoa, None) is not None:
        gat.ghi_json(so_p, {'v': 1, 'muc': muc}, bak=True, ma_hoa='utf-8', ensure_ascii=False)


def doi_tang_muc(goc, khoa, chu, cho_xoa, now=None):
    """B78: chuyển một mục thư viện đang phát sang tầng chữ `chu` (mọi bàn, hay vai <mã>): phát ở khoá mới (giữ người đã đẩy), rồi thôi khoá cũ.
    Trả khoá mới; không được thì ValueError (chữ cho người đọc)."""
    if not str(khoa).startswith(KN_THU_VIEN + '/') or not tach(khoa):
        raise ValueError('Chỉ đổi tầng được kỹ năng trong thư viện công ty.')
    moi = doi_tang(khoa, chu)
    if not moi or moi == khoa or la_quy_tac(moi):
        raise ValueError('Chọn tầng: moi ban, hay vai kèm mã vai (ví dụ: vai ke-toan).')
    so = doc_so(goc)
    tep, la = doc_muc(goc, khoa)
    if khoa not in so or not tep or la or bam(tep) != so[khoa]['sha']:
        raise ValueError('Kỹ năng %s không còn trong thư viện, hoặc đang bị sửa tay.' % khoa.split('/')[-1])
    if os.path.lexists(_thu_muc(goc, moi)) or moi in so:
        raise ValueError('Tầng đó đã có kỹ năng tên %s.' % moi.split('/')[-1])
    phat_hanh(goc, moi, tep, cho_xoa, now, nguoi=so[khoa].get('duyet') or NGUOI_DUYET)
    go_muc(goc, khoa, cho_xoa, now)
    return moi


def khong_dau(s):
    s = unicodedata.normalize('NFD', str(s).lower().replace('đ', 'd'))
    return ''.join(c for c in s if not unicodedata.combining(c))


def _phang(x, sau=0):
    if isinstance(x, dict) and sau < 3:
        return [y for v in list(x.values())[:30] for y in _phang(v, sau + 1)]
    if isinstance(x, list) and sau < 3:
        return [y for v in x[:30] for y in _phang(v, sau + 1)]
    return [str(x)[:300]] if isinstance(x, (str, int, float)) and not isinstance(x, bool) else []


def goi_y(ds, ho_so, toi_da=8):
    """Gợi ý kỹ năng cho một hồ sơ trạm (B47): [{khoa, ly_do}] từ danh sách cho_ban (đã lọc theo vai). Luật cứng không phải gợi ý: bàn luôn nạp.
    Điểm là số từ trùng giữa mô tả kỹ năng và hồ sơ (việc chính, loại giấy tờ, phần mềm); kỹ năng của vai bàn đang giữ cộng thêm."""
    tu = set(re.findall(r'[0-9a-z]{3,}', khong_dau(' '.join(_phang(ho_so)))))
    ra = []
    for x in ds:
        if x['cung']:
            continue
        chung = sorted(tu & set(re.findall(r'[0-9a-z]{3,}', khong_dau(x['mo_ta'] + ' ' + x['khoa'].split('/')[-1].replace('-', ' ')))))
        vai = tach(x['khoa'])[1]
        diem = len(chung) + (3 if vai else 0)
        ly = ('Dành cho vai %s' % vai if vai else 'Kỹ năng chung của công ty') + ('; khớp: ' + ', '.join(chung[:4]) if chung else '')
        ra.append((diem, x['khoa'], ly))
    ra.sort(key=lambda r: (-r[0], r[1]))
    return [{'khoa': k, 'ly_do': ly} for d, k, ly in ra[:toi_da] if d > 0]
