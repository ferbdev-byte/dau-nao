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
B78: mạng nào cũng phải chạy (cùng cách B71 làm cho giao việc). Kênh bàn (mạng nội bộ) nối được thì dùng nó. Không nối được thì đi hộp thư đồng bộ:
tin có tác dụng ghi phiếu _hop-thu/kn-hoi/<mili giây>-<mã>.json; danh sách theo vai và trả lời các phiếu đọc ở _hop-thu/kn-ds.json, chữ các mục
ở _hop-thu/kn-muc/<n>.json (máy chủ đẩy sẵn, may_chu/ky_nang_hop.py). Mục nào cũng kiểm lại mã băm như đi mạng. Phiếu đã có trả lời thì bỏ.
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
KHOA = re.compile(r'(quy-tac/cong-ty|ky-nang/cong-ty|ky-nang/thu-vien|ky-nang/vai-tro/[a-z0-9][a-z0-9\-]{0,39})/[a-z0-9][a-z0-9\-]{0,39}$')
PHAN = re.compile(r'[^\\/:*?"<>|\x00-\x1f]{1,80}$')
NGAY_CUOI = re.compile(r'_[0-9]{4}-[0-9]{2}-[0-9]{2}')     # tên chuẩn Loai_DoiTac_Ngay: phần ngày
THIET_BI = re.compile(r'(con|prn|aux|nul|com\d|lpt\d)(\..*)?$', re.I)
CHU = ('.md', '.txt', '.csv')
CHAY = ('.py', '.pyw', '.ps1', '.bat', '.cmd', '.exe', '.com', '.scr', '.msi', '.dll', '.js', '.vbs', '.wsf', '.sh', '.jar', '.lnk', '.hta')
TOI_DA_FILE, TOI_DA_BYTE, TOI_DA_MOT = 40, 400000, 200000
TOI_DA_TOI = 2000                                        # kỹ năng của tôi trên một máy (B78: thả một lần tới 1.000 mục)
LO_GUI, LO_BYTE = 25, 900000                             # B78: mục và byte tối đa một lô gửi công ty (ky_nang_de_xuat_lo)
LENH = ('cai', 'bat', 'tat', 'xoa', 'de-xuat', 'xin-xem', 'de-xuat-lo', 'gui-lai', 'de-xuat-het', 'duyet', 'khong-duyet', 'keo', 'bo-keo', 'doi-tang', 'bo-goi-y', 'dua-kho', 'go-kho', 'he-thong')
TEP_LUAT = os.path.join('.claude', 'quy-tac-cong-ty.md')
LUAT_RIENG = 'LUAT-CUA-TOI.md'                           # luật cá nhân của người dùng, trong thư mục làm việc
DONG_BO = 900                                            # lượt đồng bộ định kỳ: 15 phút
NHIP_HOP = 3                                             # B86: giây giữa hai lần xem kn-ds.json khi còn phiếu chờ trả lời (trước: mỗi phút)
BAO_SUA = 86400                                          # kể quy-tac-bi-sua về máy chủ trong một ngày sau lần thấy sửa
CAU_HOI = (('phong', 'Bạn làm ở phòng nào?'), ('viec', 'Việc hằng ngày của bạn là gì?'),
           ('giay_to', 'Giấy tờ bạn hay làm (hợp đồng, báo giá, phiếu cân...)?'), ('phan_mem', 'Phần mềm bạn hay dùng?'))
HO_SO_TOI_DA = 4000
CAU = {
    'chua-kenh': 'Chưa nối được máy chủ để lấy kỹ năng của công ty. Bàn Việc tự thử lại.',
    'khoa': 'Kỹ năng của công ty luôn bật, không tắt hay xoá được.',
    'khong-co': 'Không có kỹ năng này trên máy.',
    'quet': 'Kỹ năng có chỗ đáng ngờ nên chưa bật được. Sửa SKILL.md rồi thêm lại, hay bấm Gửi người điều hành xem.',
    'cho-xem': 'Đã gửi người điều hành xem. Có kết quả thì hiện ở kỹ năng này (Bàn Việc hỏi máy chủ mỗi 15 phút).',
    'dang-gui': 'Đã gửi lên công ty qua hộp thư. Công ty nhận xong thì màn này báo.',
    'chua-lay': 'Chưa lấy được kỹ năng từ công ty. Bàn Việc đang thử lại.',
}
HOP, HOP_HOI, HOP_DS, HOP_MUC = '_hop-thu', 'kn-hoi', 'kn-ds.json', 'kn-muc'      # B78: đường hộp thư
HOP_GHI = ('ky_nang_ds', 'ky_nang_de_xuat', 'ky_nang_xin_xem', 'phan_hoi', 'ho_so', 'ky_nang_de_xuat_lo', 'ky_nang_quyet', 'ky_nang_doi_tang', 'tu_tao_bam', 'ky_nang_he_thong', 'ky_nang_go_kho')
VIDEO_BAN = 1                                             # B81: số bản video hướng dẫn màn Kỹ năng; nội dung video đổi thì tăng, mọi bàn phải xem hết lại một lần
HOP_CO = 3000000                                         # byte: tệp máy chủ đẩy về lớn hơn thì bỏ
_PHIEU = re.compile(r'^(\d{13})-([A-Za-z0-9_-]{1,40})\.json$')
XEM = ('cho', 'duyet', 'tu-choi')                        # B63: kết quả người điều hành xem một kỹ năng bị chặn
DX = ('cho', 'duyet', 'bo')                              # B76: kết quả một kỹ năng đã đề xuất cho công ty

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


_DOAN = re.compile(r': (.+?) \((.*)\)$')
_O = re.compile(r'^([A-Za-z]):[\\/]')
_Y = (('đường dẫn ngoài', 'đọc hay ghi vào chỗ ngoài thư mục làm việc', 'bỏ đường dẫn tới ổ khác hay thư mục hệ thống, chỉ dùng thư mục làm việc', 'đụng vào ổ máy ngoài Drive'),
      ('xoá file', 'xoá file', 'bỏ lệnh xoá file, để người dùng tự xoá', 'có lệnh xoá file trên máy'),
      ('mạng ra ngoài', 'gửi hay lấy dữ liệu qua mạng', 'bỏ phần gửi, lấy dữ liệu qua mạng', 'gửi hay lấy dữ liệu qua mạng'),
      ('lệnh shell', 'chạy lệnh hệ thống', 'bỏ lệnh hệ thống', 'có lệnh điều khiển máy'))
_BAO_VE = ' Bàn Việc chặn để bảo vệ dữ liệu của bạn.'


def giai_thich(q):
    """B63: lời thường cho người dùng từ kết quả quet(), hai bước trên màn Kỹ năng: {'vi_sao': kỹ năng muốn làm gì (nêu ổ, lệnh cụ thể),
    'sua': sửa SKILL.md thế nào để bật được ngay}. B86: 'chan' là câu đầu của khung bị chặn, không có chữ kỹ thuật (lệnh, ổ, đường dẫn);
    vi_sao và sua vào phần "Chi tiết cho người rành máy". Ba chuỗi rỗng khi sạch."""
    ngan = ['có tệp chương trình chạy được'] if any(str(x).endswith(': file chạy được') for x in q or ()) else []
    doan = {}
    for x in q or ():
        m = _DOAN.search(str(x))
        if m:
            doan.setdefault(m.group(1), []).append(m.group(2))
    muon, sua = [], []
    for khoa, cau, cach, de in _Y:
        ds = [d for k, v in doan.items() if k.startswith(khoa) for d in v]
        if not ds:
            continue
        ngan.append(de)
        o = sorted({m.group(1).upper() + ':' for m in map(_O.match, ds) if m})
        khac = sorted({d for d in ds if not _O.match(d)})[:3]
        if khoa == 'đường dẫn ngoài' and o:
            cau = 'đọc hay ghi vào ổ %s (ngoài Drive)' % ', '.join(o) + (' và chỗ khác ngoài thư mục làm việc (%s)' % ', '.join(khac) if khac else '')
        else:
            cau += ' (%s)' % ', '.join(sorted(set(ds))[:3])
        muon.append(cau)
        sua.append(cach)
    noi = lambda ds: ds[0] if len(ds) == 1 else ', '.join(ds[:-1]) + ' và ' + ds[-1]     # noqa: E731
    chan = ('Kỹ năng này bị chặn vì %s.' % noi(ngan) if ngan else 'Kỹ năng này bị chặn vì có chỗ cần người duyệt xem trước.') + _BAO_VE if q else ''
    if not muon:
        return {'vi_sao': 'Kỹ năng này có chỗ cần người điều hành xem trước.' if q else '', 'chan': chan,
                'sua': 'Mở tệp SKILL.md bằng Notepad, bỏ những dòng được nêu ở trên. Lưu lại, rồi thêm lại kỹ năng.' if q else ''}
    return {'vi_sao': 'Kỹ năng này muốn %s.' % noi(muon), 'chan': chan,
            'sua': 'Mở tệp SKILL.md bằng Notepad, %s. Lưu lại, rồi bấm Thêm bản đã sửa. Kỹ năng vẫn cần đúng những việc đó thì sang bước 3.' % noi(sua)}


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


_KHOI = re.compile(r'[>|][+-]?$')


def doc_dau(text, toi_da=80):
    """(phần đầu dạng dict, phần thân) của một tệp có phần đầu --- như SKILL.md. Bộ đọc chung của Bàn Việc (tram.tach, ke_toan, mo_ta).
    Chỉ khoá ở đầu dòng; giá trị khối nhiều dòng của YAML (`key: >`, `|`, `>-`, `|-`...) gom các dòng thụt vào ngay bên dưới: dạng `>` nối
    bằng dấu cách (dòng trống thành xuống dòng), dạng `|` giữ xuống dòng (B63). Viết hỏng thì coi cả tệp là phần thân, không vỡ."""
    dong = str(text or '').lstrip('﻿').replace('\r\n', '\n').split('\n')
    j = next((j for j in range(1, min(len(dong), toi_da)) if dong[j].strip() == '---'), 0) if dong[0].strip() == '---' else 0
    if not j:
        return {}, str(text or '').strip()
    meta, i = {}, 1
    while i < j:
        ln = dong[i]
        i += 1
        k, s, v = ln.partition(':')
        if not s or ln[:1] in (' ', '\t'):
            continue
        v = v.strip()
        if _KHOI.match(v):
            khoi = []
            while i < j and (dong[i][:1] in (' ', '\t') or not dong[i].strip()):
                khoi.append(dong[i].strip())
                i += 1
            if v[0] == '|':
                v = '\n'.join(khoi).strip('\n')
            else:
                v = '\n'.join(' '.join(d.split()) for d in '\n'.join(khoi).split('\n\n') if d.strip())
        meta[k.strip().lower()] = v
    return meta, '\n'.join(dong[j + 1:]).strip()


def mo_ta(chu):
    """Mô tả (description) trong phần đầu --- của SKILL.md trên một dòng, tối đa 240 ký tự."""
    return ' '.join(str(doc_dau(chu)[0].get('description') or '').strip('"\'').split())[:240]


def ten_tang(khoa):
    """B76: tên tầng của một mục công ty phát, cho người đọc: 'Quy tắc công ty', 'Công ty', 'Theo việc: vai ke-toan'. Khoá lạ thì ''."""
    p = str(khoa).split('/')
    return '' if not KHOA.match(str(khoa)) else 'Quy tắc công ty' if p[0] == 'quy-tac' else 'Công ty' if p[1] == 'cong-ty' else 'Thư viện công ty' if p[1] == 'thu-vien' else 'Theo việc: vai ' + p[2]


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
            'ten_chuan': {}, 'tong': -1, 'nhan_luc': 0,        # tong: số mục cả thư viện công ty đang phát; -1 là chưa hỏi được lần nào
            'keo': [], 'thu_vien': [],                         # B78: mục thư viện bàn đã kéo về; danh mục thư viện công ty (Lấy từ công ty)
            'goi_y_tv': [], 'bo_goi_y': [],                    # B78: gợi ý hợp việc máy chủ tính cho bàn; gợi ý người dùng đã bỏ (không hiện lại)
            'tu_tao': [], 'tu_tao_tat': False,                  # B79: kỹ năng trợ lý soạn sẵn cho riêng người này, công tắc của họ
            'video': {'xong': 0, 'ban': 0, 'vi_tri': 0}}         # B81: bản video Kỹ năng đã xem hết; bản đang xem dở và giây đang xem


TV = 'ky-nang/thu-vien/'
KEO_TOI_DA = 3000


HQ = ('truoc', 'sai_truoc', 'sau', 'sai_sau', 'du', 'tot', 'giam')


def loc_tu_tao(ds):
    """B79: đề xuất máy chủ gửi kèm ky_nang_ds (dữ liệu): giữ mục đúng dạng, kỹ năng hợp lệ (tên, tệp chữ); kết quả đo chỉ lấy số và đúng sai."""
    ra = []
    for x in (ds if isinstance(ds, list) else [])[:20]:
        if not (isinstance(x, dict) and isinstance(x.get('ma'), str) and re.fullmatch(r'[0-9a-f]{6}', x['ma']) and isinstance(x.get('ten'), str)
                and TEN.match(x['ten']) and x.get('tt') in ('moi', 'dung-thu', 'luu') and not kiem_tep(x.get('tep'))):
            continue
        hq = x.get('hq') if isinstance(x.get('hq'), dict) else {}
        ra.append({'ma': x['ma'], 'ten': x['ten'], 'tt': x['tt'], 'tep': x['tep'], 'n': x['n'] if type(x.get('n')) is int else 0,
                   'viec': ' '.join(str(x.get('viec') or '').split())[:120], 'mo_ta': ' '.join(str(x.get('mo_ta') or '').split())[:240],
                   'hq': {k: hq[k] for k in HQ if type(hq.get(k)) in (int, bool)} or None})
    return ra


def _dx_moi(r):
    """B78: trạng thái đề xuất theo câu trả lời của máy chủ (dữ liệu): duyet (bàn sếp, đã phát cho mọi bàn), chan (quét chặn, chờ sếp xem), còn lại cho."""
    tt = r.get('tt') if r.get('tt') in ('duyet', 'chan') else 'cho'
    return {'tt': tt, 'khoa': r['khoa'] if isinstance(r.get('khoa'), str) and KHOA.match(r['khoa']) else '', 'phien_ban': 0, 'ly_do': ' '.join(str(r.get('msg') or '').split())[:200] if tt == 'chan' else ''}


_TRUNG = re.compile(r'^(?:Trùng với kỹ năng (\S{1,60}) đã có\.|Giống (\d{1,3})% với kỹ năng (\S{1,60})\.)$')


def _dx_loi(ly, tr=None):
    """B78: máy chủ không nhận một mục. Câu trùng hay giống (của máy chủ, dữ liệu) thành tt 'trung' kèm mục đã có: màn xếp vào nhóm "Trùng, bỏ qua",
    không gửi lại. `tr` là trường trung máy chủ mới gửi kèm (nơi mục đã có, mô tả); máy chủ cũ không có thì chỉ lấy tên và phần trăm từ câu."""
    m = _TRUNG.match(ly)
    if not m:
        return {'tt': 'loi', 'ly_do': ly, 'khoa': '', 'phien_ban': 0}
    tr = tr if isinstance(tr, dict) else {}
    return {'tt': 'trung', 'ly_do': ly, 'khoa': '', 'phien_ban': 0,
            'trung': {'ten': m.group(1) or m.group(3), 'giong': 100 if m.group(1) else int(m.group(2)), 'o': tr.get('o') if tr.get('o') in ('cong-ty', 'cho') else '',
                      'mo_ta': ' '.join(str(tr.get('mo_ta') or '').split())[:240]}}


_DEM = frozenset('cua cho va la cac nhung mot trong voi de khi thi nay do ban toi duoc co khong nhu theo tu ra vao len xuong nao gi ai sau truoc '
                 'moi hay se da dang roi cung lai giup minh anh chi em ong ba'.split())


def cum_tu(s):
    """B78: các cụm hai tiếng (bỏ dấu, chữ thường) của một đoạn; gạch nối trong tên kỹ năng là dấu cách. Như máy chủ (goi_y_kn.cum), viết lại vì
    Bàn Việc không dùng chung mã với máy chủ."""
    t = []
    for w in re.findall(r'\w+', unicodedata.normalize('NFC', str(s or '').replace('-', ' ')).lower()):
        k = ''.join(c for c in unicodedata.normalize('NFD', w.replace('đ', 'd')) if unicodedata.category(c) != 'Mn')
        if k.isascii() and k.isalnum():
            t.append(k)
    return {a + ' ' + b for a, b in zip(t, t[1:]) if not (a in _DEM and b in _DEM) and not (a.isdigit() or b.isdigit())}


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
        self.duong = 'chua-noi'                   # B78: đường lần cuối nói được với máy chủ: lan | hop-thu | chua-noi
        self._muc_hop = None                      # B78: chữ các mục đọc từ kn-muc trong một lượt đồng bộ
        self._ms = 0
        self.cho_duyet = None                     # B78: bàn sếp: kỹ năng các bàn khác gửi đang chờ duyệt (máy chủ gửi kèm ky_nang_ds); None: bàn thường
        self.vai_co = []
        self._da_quyet = set()                    # mã sếp vừa bấm, chờ máy chủ làm (đi hộp thư): không hiện lại
        self._keo_gui = None
        self.thuc = threading.Event()             # B86: vừa ghi phiếu: vòng nền (khoi_dong.vong_luat_ky_nang) thức dậy xem trả lời ngay
        self._cum = {}                            # B78: cụm chữ của tên mục thư viện (nhắc kỹ năng hợp việc), tính một lần mỗi tên                      # danh sách kéo về đã ghi vào phiếu hộp thư gần nhất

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
        d = dict(d, phien_ban_luat=self.so['phien_ban_luat'])      # B47: mỗi tin mang phiên bản luật trạm đang giữ
        try:
            r = self.kenh(loai, d) if self.kenh else None
        except Exception:
            r = None
        if not isinstance(r, dict):
            return self._qua_hop(loai, d)         # B78: không nối được mạng nội bộ: đi hộp thư
        self.duong = 'lan'
        if loai == 'ky_nang_ds' and not r.get('error'):
            self.so['nhan_luc'] = int(self.gio())
        if r.get('error'):
            raise LookupError(str(r['error'])[:200])
        return r

    # ---- B78: đường hộp thư
    def _hop(self, *p):
        return os.path.join(self.thu_muc, HOP, *p)

    def _doc_hop(self, *p):
        try:
            if os.path.getsize(self._hop(*p)) > HOP_CO:
                return None
            with open(self._hop(*p), encoding='utf-8-sig') as f:
                j = json.load(f)
        except (OSError, ValueError, RecursionError):
            return None
        return j if isinstance(j, dict) else None

    def _phieu(self):
        """[(tên tệp, nội dung)] phiếu của bàn này còn trong kn-hoi, theo thứ tự ghi."""
        try:
            ten = sorted(f for f in os.listdir(self._hop(HOP_HOI)) if _PHIEU.match(f))
        except OSError:
            return []
        ra = []
        for f in ten:
            j = self._doc_hop(HOP_HOI, f)
            if j and j.get('loai') in HOP_GHI and isinstance(j.get('d'), dict):
                ra.append((f, j))
        return ra

    def _qua_hop(self, loai, d):
        if loai == 'ky_nang_ds':
            j = self._doc_hop(HOP_DS)
            if not j or not isinstance(j.get('ds'), dict):
                self.duong = 'chua-noi'
                loi = j.get('loi') if j and isinstance(j.get('loi'), str) else ''      # máy chủ nêu lý do chưa lập được danh sách (chữ của máy chủ)
                raise LookupError(CAU['chua-lay'] + (' Công ty báo: ' + loi[:200] if loi else ''))
            self._nhan_tra(j.get('tra'))
            self.duong, self._muc_hop = 'hop-thu', None
            self.so['nhan_luc'] = j['luc'] if type(j.get('luc')) is int else int(self.gio())
            return j['ds']
        if loai == 'ky_nang_lay':                 # chữ mục nằm sẵn trong kn-muc; không có hay sai mã băm thì dong_bo bỏ qua mục đó
            if self._muc_hop is None:
                self._muc_hop = {}
                try:
                    ten = sorted(f for f in os.listdir(self._hop(HOP_MUC)) if re.fullmatch(r'\d{1,4}\.json', f))
                except OSError:
                    ten = []
                for f in ten[:200]:
                    m = (self._doc_hop(HOP_MUC, f) or {}).get('muc')
                    if isinstance(m, dict):
                        self._muc_hop.update((k, v) for k, v in m.items() if isinstance(v, dict))
            x = self._muc_hop.get(d.get('khoa'))
            return dict(x, khoa=d['khoa']) if x else {}
        if loai not in HOP_GHI:
            raise LookupError(CAU['chua-kenh'])
        try:
            f = self._viet(loai, {k: v for k, v in d.items() if k != 'phien_ban_luat'})
        except OSError:
            raise LookupError(CAU['chua-kenh'])
        return {'cho_hop': True, 'phieu': f, 'msg': CAU['dang-gui']}

    def _viet(self, loai, d):
        os.makedirs(self._hop(HOP_HOI), exist_ok=True)
        ms = max([int(self.gio() * 1000), self._ms + 1] + [int(f[:13]) + 1 for f, _ in self._phieu()])
        self._ms = ms
        f = '%013d-%s.json' % (ms, hashlib.sha1(('%s|%d' % (loai, ms)).encode('utf-8')).hexdigest()[:12])
        gat.ghi_json(self._hop(HOP_HOI, f), {'v': 1, 'loai': loai, 'd': d, 'luc': int(self.gio())}, ma_hoa='utf-8', ensure_ascii=False)
        self.thuc.set()
        return f

    def con_cho(self):
        """B86: dấu (lúc sửa, cỡ) của kn-ds.json khi bàn còn phiếu chờ trả lời, để vòng nền chỉ đọc lại khi tệp đổi; None khi không chờ gì."""
        try:
            if not any(_PHIEU.match(f) for f in os.listdir(self._hop(HOP_HOI))):
                return None
        except OSError:
            return None
        try:
            st = os.stat(self._hop(HOP_DS))
        except OSError:
            return (0, 0)
        return (st.st_mtime_ns, st.st_size)

    def _nhan_tra(self, tra):
        """Trả lời máy chủ cho các phiếu của bàn này (dữ liệu): đề xuất đã vào hàng chờ (mã), xin xem đã gửi, hay lỗi; rồi bỏ phiếu đã có trả lời."""
        tra = tra if isinstance(tra, dict) else {}
        for f, p in self._phieu():
            r = tra.get(f[:-5])
            if not isinstance(r, dict):
                continue
            loi = ' '.join(str(r.get('error') or '').split())[:200]
            ma = str(r.get('ma') or '')[:40]
            for m in self.so['toi'].values():
                if p['loai'] == 'ky_nang_de_xuat' and (m.get('dx') or {}).get('phieu') == f:
                    m['dx'] = dict(_dx_loi(loi, r.get('trung')) if loi else _dx_moi(r), luc=int(self.gio()))     # B86: lúc công ty trả lời (Bạn vừa đưa lên)
                    m['de_xuat'] = '' if loi else ma
                if p['loai'] == 'ky_nang_xin_xem' and (m.get('xem') or {}).get('phieu') == f:
                    m['xem'] = {'tt': 'loi', 'sha': '', 'ly_do': loi, 'ma': ''} if loi else dict(m['xem'], ma=ma, phieu='')
            if p['loai'] == 'ky_nang_de_xuat_lo':         # B78: trả lời một lô: từng mục theo tên
                self._nhan_lo(f, r.get('kq'), loi)
            if p['loai'] == 'ho_so' and not loi:
                self._goi_y(r)
            if loi:
                self.ghi('Công ty chưa nhận tin của Bàn Việc: %s' % loi)
            try:
                os.remove(self._hop(HOP_HOI, f))
            except OSError:
                pass

    def _nhan_lo(self, f, kq, loi=''):
        """B78: kết quả từng mục của một lô (phiếu f, hay f rỗng khi đi mạng nội bộ thì các mục trong `goi`) theo tên: đã phát, chờ, bị chặn, lỗi."""
        theo = {str(y.get('ten')): y for y in (kq if isinstance(kq, list) else []) if isinstance(y, dict)}
        for t, m in self.so['toi'].items():
            if (m.get('dx') or {}).get('phieu') != f:
                continue
            y = theo.get(t) or {'tt': 'loi', 'ly_do': loi or 'Công ty chưa trả lời mục này.'}
            ly = ' '.join(str(y.get('ly_do') or '').split())[:200]
            m['dx'] = dict(_dx_loi(ly, y.get('trung')) if y.get('tt') == 'loi' else _dx_moi(y), luc=int(self.gio()))
            m['de_xuat'] = '' if y.get('tt') == 'loi' else str(y.get('ma') or '')[:40]

    def _day_lo(self):
        """B78: gửi mọi kỹ năng của tôi đang chờ gửi (nen_gui), sạch và đang bật, theo lô LO_GUI mục, LO_BYTE byte. Mọi lô của một lần bấm mang
        chung một mã lần quét: máy chủ gom thành một bộ. Đi hộp thư thì mỗi lô một phiếu. Trả {'ok', 'xep': số mục đã xếp, 'lo': số lô}."""
        cho = [(t, m) for t, m in sorted(self.so['toi'].items()) if m.get('nen_gui') and m.get('bat') and not m.get('quet')]
        lo_id, xep, n, i = 'q%d' % int(self.gio() * 1000), 0, 0, 0
        while i < len(cho):
            goi, co = [], 0
            while i < len(cho) and len(goi) < LO_GUI:
                t, m = cho[i]
                tep = self._doc_thu(self._thu('toi', t))
                b = len(json.dumps(tep, ensure_ascii=False).encode('utf-8'))
                if goi and co + b > LO_BYTE:
                    break
                goi.append((t, m, tep))
                co, i = co + b, i + 1
            try:
                r = self._goi('ky_nang_de_xuat_lo', {'lo': lo_id, 'ds': [{'ten': t, 'tang': 'cong-ty', 'tep': tep, 'ly_do': 'Người dùng thả từ Bàn Việc.'}
                                                                         for t, _, tep in goi]})
            except LookupError as e:
                r = {'kq': [{'ten': t, 'tt': 'loi', 'ly_do': str(e)} for t, _, _ in goi]}
            f = r['phieu'] if r.get('cho_hop') else ''
            for t, m, tep in goi:
                m.pop('nen_gui', None)
                m['sha_gui'], m['de_xuat'], m['dx'] = bam(tep), '', {'tt': 'gui', 'khoa': '', 'phien_ban': 0, 'phieu': f}
            if not f:
                self._nhan_lo('', r.get('kq'))
            xep, n = xep + len(goi), n + 1
        self._luu()
        return {'ok': True, 'xep': xep, 'lo': n}

    def day_de_xuat(self):
        """B78: vòng nền gửi tiếp các mục còn chờ gửi (Bàn Việc vừa chạy lại giữa chừng một lần thả nhiều kỹ năng)."""
        with self._khoa:
            if any(m.get('nen_gui') for m in self.so['toi'].values()):
                self._day_lo()

    def _goi_y(self, r):
        self.so['goi_y'] = [{'khoa': g['khoa'], 'ly_do': str(g.get('ly_do') or '')[:200]} for g in r.get('goi_y') or []
                            if isinstance(g, dict) and isinstance(g.get('khoa'), str) and KHOA.match(g['khoa'])][:20]

    def nhan_hop(self):
        """Vòng mỗi phút: còn phiếu chờ thì đọc kn-ds.json để báo kết quả sớm (không chờ lượt đồng bộ 15 phút). True khi máy chủ đã đẩy
        bộ luật và kỹ năng khác bản đang giữ (vòng gọi dong_bo ngay)."""
        j = self._doc_hop(HOP_DS)
        if not j:
            return False
        with self._khoa:
            if self._phieu():
                self._nhan_tra(j.get('tra'))
                self._luu()
            ds = j.get('ds') if isinstance(j.get('ds'), dict) else {}
            return bool(ds.get('phien_ban_luat')) and ds.get('phien_ban_luat') != self.so['phien_ban_luat']

    # ---- đồng bộ từ máy chủ

    def dong_bo(self):
        """Một lượt: hỏi danh sách theo vai, lấy mục nào đổi mã băm, kiểm lại mã băm, bỏ mục máy chủ thôi phát, rồi ap(). True khi xong."""
        with self._khoa:
            try:
                r = self._goi('ky_nang_ds', {'dang_dung': {k: m['phien_ban'] for k, m in self.so['muc'].items()}, 'keo': list(self.so['keo']),
                                             'video': self._video_xong()})
                ds = [x for x in r.get('ds') or [] if isinstance(x, dict) and isinstance(x.get('khoa'), str) and KHOA.match(x['khoa'])
                      and isinstance(x.get('sha'), str) and re.fullmatch(r'[0-9a-f]{64}', x['sha']) and type(x.get('phien_ban')) is int][:2000]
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
                              'mo_ta': str(x.get('mo_ta') or '')[:240],
                              # B76: ai duyệt, lúc nào; cap_nhat là lúc máy này nhận một bản mới hơn bản đang giữ (trang ghi "đã cập nhật lên bản n")
                              'duyet': ' '.join(str(x.get('duyet') or '').split())[:40], 'luc': x['luc'] if type(x.get('luc')) is int else 0,
                              'cap_nhat': int(self.gio()) if cu and cu.get('phien_ban') != x['phien_ban'] else (cu or {}).get('cap_nhat', 0)}
                for k in set(self.so['muc']) - set(moi):              # máy chủ thôi phát: bỏ bản đã kiểm trên máy (của Bàn Việc, không phải của người)
                    shutil.rmtree(self._thu('muc', k), ignore_errors=True)
                self._nhan_xem(r.get('xem'))
                self._nhan_de_xuat(r.get('de_xuat'))
                if 'tu_tao' in r:                     # máy chủ bản cũ không gửi: giữ đề xuất đang có
                    self.so.update(tu_tao=loc_tu_tao(r['tu_tao']), tu_tao_tat=r.get('tu_tao_tat') is True)
                self._nhan_cho_duyet(r)
                if isinstance(r.get('thu_vien'), list):         # máy chủ bản cũ không gửi: giữ danh mục đang có
                    self.so['thu_vien'] = [{'khoa': y['khoa'], 'mo_ta': str(y.get('mo_ta') or '')[:240], 'duyet': ' '.join(str(y.get('duyet') or '').split())[:60],
                                            'phien_ban': y['phien_ban'] if type(y.get('phien_ban')) is int else 0,
                                            'he_thong': y['he_thong'] if y.get('he_thong') in ('cho', 'giu') else '',          # B81: hệ thống soạn; cho: chờ sếp xem
                                            **({'skill': y['skill'][:6000]} if y.get('he_thong') == 'cho' and isinstance(y.get('skill'), str) else {})}
                                           for y in r['thu_vien'][:KEO_TOI_DA] if isinstance(y, dict) and isinstance(y.get('khoa'), str)
                                           and y['khoa'].startswith(TV) and KHOA.match(y['khoa'])]
                if type(r.get('video_xem')) is int and r['video_xem'] > self._video_xong():     # B81: cài lại máy: công ty nhớ bàn đã xem hết video bản nào
                    self.so['video']['xong'] = min(r['video_xem'], VIDEO_BAN)
                if isinstance(r.get('goi_y_tv'), list):       # B78: gợi ý hợp việc (dữ liệu của máy chủ): khoá thư viện và một câu lý do
                    self.so['goi_y_tv'] = [{'khoa': y['khoa'], 'ly_do': ' '.join(str(y.get('ly_do') or '').split())[:200]} for y in r['goi_y_tv'][:60]
                                           if isinstance(y, dict) and isinstance(y.get('khoa'), str) and y['khoa'].startswith(TV) and KHOA.match(y['khoa'])]
                self.so.update(muc=moi, phien_ban_luat=str(r.get('phien_ban_luat') or '')[:16],
                               tong=r['tong'] if type(r.get('tong')) is int and r['tong'] >= 0 else self.so['tong'],      # máy chủ bản cũ không gửi: giữ số đang có
                               vai=[v for v in r.get('vai') or [] if isinstance(v, str) and TEN.match(v)][:10],
                               ten_chuan=loc_ten_chuan(r.get('ten_chuan')) or self.so['ten_chuan'])      # máy chủ bản cũ không gửi: giữ bảng đang có
                self.loi = ''
                if self.duong == 'hop-thu':
                    cu = [f for f, p in self._phieu() if p['loai'] == 'ky_nang_ds']
                    if not cu or self._keo_gui != self.so['keo']:          # B78: vừa kéo về hay bỏ kéo: phiếu mới thay phiếu chưa gửi
                        for f in cu:
                            try:
                                os.remove(self._hop(HOP_HOI, f))
                            except OSError:
                                pass
                        self._viet('ky_nang_ds', {'dang_dung': {k: m['phien_ban'] for k, m in moi.items()}, 'keo': list(self.so['keo']),   # bàn báo đang giữ gì, như đi mạng
                                                  'video': self._video_xong()})
                        self._keo_gui = list(self.so['keo'])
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

    def _nhan_xem(self, ds):
        """B63: kết quả người điều hành xem kỹ năng bị chặn (máy chủ gửi kèm ky_nang_ds). Chỉ nhận khi đúng mã băm bản bàn đã gửi; duyệt thì bật."""
        for y in (ds if isinstance(ds, list) else [])[:60]:
            if not (isinstance(y, dict) and isinstance(y.get('ten'), str) and y.get('kq') in XEM and isinstance(y.get('sha'), str)):
                continue
            m = self.so['toi'].get(y['ten'])
            if m and m.get('quet') and not isinstance(m.get('xem'), dict) and bam(self._doc_thu(self._thu('toi', y['ten']))) == y['sha']:
                m['xem'] = {'tt': '', 'sha': y['sha'], 'ly_do': '', 'ma': ''}     # bàn cùng người (cung_nguoi) xin xem đúng bản này
            x = (m or {}).get('xem')
            if not isinstance(x, dict) or x.get('sha') != y['sha'] or x.get('tt') == y['kq']:
                continue
            x.update(tt=y['kq'], ly_do=' '.join(str(y.get('ly_do') or '').split())[:200])
            if y['kq'] == 'duyet':
                m['bat'] = True
            self.ghi('Người điều hành %s kỹ năng %s.' % ('đã cho bật' if y['kq'] == 'duyet' else 'không cho bật', m.get('ten') or y['ten']))

    def _nhan_de_xuat(self, ds):
        """B76: kết quả các kỹ năng đã đề xuất cho công ty (máy chủ gửi kèm ky_nang_ds, là dữ liệu): đang chờ, đã phát vào tầng nào bản mấy, hay
        không nhận. Chỉ khớp theo mã đề xuất máy này đã giữ lúc gửi."""
        for y in (ds if isinstance(ds, list) else [])[:1200]:
            if not (isinstance(y, dict) and isinstance(y.get('ma'), str) and y['ma'] and y.get('kq') in DX):
                continue
            for m in self.so['toi'].values():
                if m.get('de_xuat') == y['ma'] and not (y['kq'] == 'cho' and (m.get('dx') or {}).get('tt') == 'chan'):
                    cu = m.get('dx') or {}
                    m['dx'] = {'tt': y['kq'], 'khoa': y['khoa'] if isinstance(y.get('khoa'), str) and KHOA.match(y['khoa']) else '',
                               'phien_ban': y['phien_ban'] if type(y.get('phien_ban')) is int else 0,
                               'ly_do': ' '.join(str(y.get('ly_do') or '').split())[:200] if y['kq'] == 'bo' else ''}     # B78: lý do sếp không duyệt
                    giu = (cu.get('tt'), cu.get('khoa')) == (m['dx']['tt'], m['dx']['khoa']) and type(cu.get('luc')) is int
                    m['dx']['luc'] = cu['luc'] if giu else int(self.gio())     # B86: lúc vào trạng thái này (sếp vừa duyệt vào kho: Bạn vừa đưa lên)

    def _nhan_cho_duyet(self, r):
        """B78: hàng chờ sếp duyệt (chỉ máy chủ gửi cho bàn sếp; dữ liệu do bàn khác viết, trang chỉ hiện như chữ)."""
        ds = r.get('cho_duyet')
        if not isinstance(ds, list):
            self.cho_duyet, self.vai_co = None, []
            return
        chu = lambda v, n: str(v if isinstance(v, (str, int)) else '')[:n]     # noqa: E731
        self.cho_duyet = [{'ma': chu(y.get('ma'), 40), 'ten': chu(y.get('ten'), 60), 'nguon': chu(y.get('nguon'), 80), 'mo_ta': chu(y.get('mo_ta'), 240),
                           'ly_do': chu(y.get('ly_do'), 600), 'quet': [chu(q, 300) for q in y.get('quet') or [] if isinstance(q, str)][:5],
                           'luc': y['luc'] if type(y.get('luc')) is int else 0, 'so_tep': y['so_tep'] if type(y.get('so_tep')) is int else 0,
                           'skill': chu(y.get('skill'), 6000)} for y in ds[:30] if isinstance(y, dict) and isinstance(y.get('ma'), str) and y['ma']]
        self.vai_co = [v for v in r.get('vai_co') or [] if isinstance(v, str) and TEN.match(v)][:100]
        self._da_quyet &= {y['ma'] for y in self.cho_duyet}

    def _duyet(self, t, m):
        """Kỹ năng của tôi bị chặn mà người điều hành đã cho bật, và nội dung trên máy vẫn đúng bản đã gửi xem (sửa sau đó là phải xin lại)."""
        x = m.get('xem') or {}
        return x.get('tt') == 'duyet' and x.get('sha') == bam(self._doc_thu(self._thu('toi', t)))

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
            ra = {t: self._thu('toi', t) for t, m in self.so['toi'].items() if m.get('bat') and (not m.get('quet') or self._duyet(t, m))}
            for k, m in sorted(self.so['muc'].items()):
                if not m.get('cung') and bam(self._doc_thu(self._thu('muc', k))) == m['sha']:
                    ra[k.split('/')[-1]] = self._thu('muc', k)
            return ra

    # ---- trang

    def trang_thai(self):
        """Khoá tram.ky_nang (hợp đồng B45): {dang: [{ma, ten, mo_ta, nguon, bat}], kho: [{ma, ten, mo_ta, ly_do, da_cai}]} cộng
        cau (vì sao còn trống), quy_tac (phiên bản, số luật, bị sửa) và hoc_hoi (câu hỏi hồ sơ trạm, đã gửi chưa)."""
        with self._khoa:
            # B76: mỗi mục công ty phát kèm tầng, bản, ai duyệt, lúc nào, và lúc máy này nhận bản mới; luật cứng nằm riêng ở 'luat'
            muc = lambda k, m, nguon: {'ma': k, 'ten': k.split('/')[-1], 'mo_ta': m.get('mo_ta', ''), 'nguon': nguon, 'bat': True, 'tang': ten_tang(k),   # noqa: E731
                                       'phien_ban': m.get('phien_ban', 0), 'nguoi_duyet': m.get('duyet', ''), 'luc': m.get('luc', 0), 'cap_nhat': m.get('cap_nhat', 0)}
            dang = [muc(k, m, 'vai' if '/vai-tro/' in k else 'thu-vien' if k.startswith(TV) else 'cong-ty') for k, m in sorted(self.so['muc'].items()) if not m.get('cung')]
            luat = [muc(k, m, 'quy-tac') for k, m in sorted(self.so['muc'].items()) if m.get('cung')]
            dx = lambda m: {'tt': m['dx'].get('tt', ''), 'tang': ten_tang(m['dx'].get('khoa')), 'phien_ban': m['dx'].get('phien_ban', 0), 'khoa': m['dx'].get('khoa', ''),   # noqa: E731
                            'ly_do': m['dx'].get('ly_do', ''), **({'trung': m['dx']['trung']} if m['dx'].get('trung') else {})} if isinstance(m.get('dx'), dict) else None      # B78: tt gui (đang gửi qua hộp thư), loi (kèm lý do)
            dang += [{'ma': 'toi/' + t, 'ten': m.get('ten') or t, 'mo_ta': m.get('mo_ta', ''), 'nguon': 'toi', 'bat': bool(m.get('bat')),
                      'quet': list(m.get('quet') or [])[:30], 'de_xuat': m.get('de_xuat', ''), 'duyet': bool(m.get('quet')) and self._duyet(t, m),
                      'giai_thich': giai_thich(m.get('quet')), 'xem': {k: (m.get('xem') or {}).get(k, '') for k in ('tt', 'ly_do')} if m.get('xem') else None,
                      'ban': m.get('ban', 1), 'dx': dx(m), 'cho_gui': bool(m.get('nen_gui')),        # B76: bản thứ mấy của tôi (thả lại cùng tên là bản mới), kết quả đề xuất cho công ty
                      'tro_ly': bool(m.get('tro_ly')), 'hq': (self._tu_tao_cua(m.get('tro_ly')) or {}).get('hq'),     # B79: trợ lý đề xuất, kết quả đo
                      'rieng': bool(m.get('rieng'))}                     # B81: chỉ máy tôi: không gửi lên công ty
                     for t, m in sorted(self.so['toi'].items())]
            tu_tao = [dict({k: x[k] for k in ('ma', 'ten', 'viec', 'n', 'mo_ta', 'tt', 'hq')}, chu=x['tep']['SKILL.md'],
                           da_dung=(self.so['toi'].get(x['ten']) or {}).get('tro_ly') == x['ma']) for x in self.so['tu_tao']]
            gy, bo_gy = {y['khoa']: (i, y['ly_do']) for i, y in enumerate(self.so['goi_y_tv'])}, set(self.so['bo_goi_y'])
            toi_kh = {}         # khoá trong kho của các kỹ năng bàn này đã đẩy lên -> lúc công ty nhận (B86: Bạn vừa đưa lên)
            for m in self.so['toi'].values():
                if isinstance(m.get('dx'), dict) and m['dx'].get('khoa'):
                    toi_kh[m['dx']['khoa']] = max(toi_kh.get(m['dx']['khoa'], 0), m['dx'].get('luc') if type(m['dx'].get('luc')) is int else 0)
            kho = [{'ma': g['khoa'], 'ten': g['khoa'].split('/')[-1], 'mo_ta': (self.so['muc'].get(g['khoa']) or {}).get('mo_ta', ''),
                    'ly_do': g.get('ly_do', ''), 'da_cai': g['khoa'] in self.so['muc']} for g in self.so['goi_y']]
            co = {x['ma'] for x in kho}
            kho += [{'ma': y['khoa'], 'ten': y['khoa'].split('/')[-1], 'mo_ta': y['mo_ta'], 'ly_do': '', 'nguoi': y['duyet'], 'phien_ban': y['phien_ban'],
                     'thu_vien': True, 'da_cai': y['khoa'] in self.so['muc'], 'keo': y['khoa'] in self.so['keo'],      # B78: thư viện công ty, bàn chọn kéo về
                     'goi_y': '' if y['khoa'] in bo_gy or y['khoa'] in self.so['muc'] else gy.get(y['khoa'], (0, ''))[1],   # B78: gợi ý hợp việc kèm lý do
                     'goi_y_hang': gy.get(y['khoa'], (-1,))[0],                                                          # thứ tự gợi ý (hợp nhất trước)
                     'cua_toi': y['khoa'] in toi_kh, 'dua_luc': toi_kh.get(y['khoa'], 0),                                 # B78: bàn này đã đẩy lên (Của tôi); B86: lúc nào
                     'he_thong': bool(y.get('he_thong')), 'cho_sep': y.get('he_thong') == 'cho', 'skill': y.get('skill', '')}   # B81: hệ thống soạn, chờ sếp xem
                    for y in self.so['thu_vien'] if y['khoa'] not in co]
            co_luat = sum(1 for m in self.so['muc'].values() if m.get('cung'))
            return {'dang': dang, 'kho': kho, 'luat': luat, 'tong': self.so['tong'], 'cau': self.loi if self.so['tong'] < 0 else '',
                    'duong': {'kenh': self.duong, 'luc': self.so['nhan_luc']},      # B78: mạng nội bộ hay hộp thư, lần nhận cuối
                    'tu_tao': tu_tao, 'tu_tao_tat': self.so['tu_tao_tat'],         # B79: trợ lý thấy bạn hay làm việc gì, kỹ năng soạn sẵn
                    'cho_duyet': None if self.cho_duyet is None else [y for y in self.cho_duyet if y['ma'] not in self._da_quyet],   # B78: chỉ bàn sếp
                    'vai_cong_ty': list(self.vai_co),
                    'vai': list(self.so['vai']),      # B77: các vai công ty đang chọn cho bàn này (gõ tay hay tự gán theo việc), màn Kỹ năng ghi ra
                    'quy_tac': {'phien_ban': self.so['phien_ban_luat'], 'so_luat': co_luat, 'bi_sua': self._bi_sua()},
                    'hoc_hoi': {'can': self.so['ho_so'] is None, 'cau_hoi': [{'ma': m, 'cau': c} for m, c in CAU_HOI]},
                    'video': self._video_tt()}      # B81: lần đầu phải xem hết video mới dùng được màn Kỹ năng

    # ---- B81: video hướng dẫn màn Kỹ năng bắt buộc xem hết một lần mỗi bản

    def _video_xong(self):
        v = self.so['video'].get('xong')
        return v if type(v) is int and v >= 0 else 0

    def _video_tt(self):
        v = self.so['video']
        dang = v.get('ban') == VIDEO_BAN and isinstance(v.get('vi_tri'), (int, float))
        return {'ban': VIDEO_BAN, 'xong': self._video_xong() >= VIDEO_BAN, 'vi_tri': float(v['vi_tri']) if dang else 0.0}

    def video(self, vi_tri, het=False):
        """POST /api/ky-nang {lenh: video, vi_tri, het}: ghi giây đang xem (lần sau mở xem tiếp từ đó), hay đã xem hết bản VIDEO_BAN.
        Công ty biết ở lượt hỏi danh sách sau (khoá video của ky_nang_ds), nên cài lại Bàn Việc không phải xem lại."""
        with self._khoa:
            if het:
                self.so['video'] = {'xong': max(VIDEO_BAN, self._video_xong()), 'ban': VIDEO_BAN, 'vi_tri': 0}
                self._luu()
                return {'ok': True, 'msg': 'Đã xem hết video. Màn Kỹ năng đã mở.'}
            if isinstance(vi_tri, bool) or not isinstance(vi_tri, (int, float)) or not 0 <= vi_tri <= 36000:
                return {'loi': 'Giây đang xem không đúng.'}
            self.so['video'] = dict(self.so['video'], ban=VIDEO_BAN, vi_tri=round(float(vi_tri), 1))
            self._luu()
            return {'luu': True}

    def ten_chuan(self):
        """Khoá tram.ten_chuan (B52): bảng tên chuẩn của công ty; None khi chưa lấy được lần nào."""
        with self._khoa:
            return dict(self.so['ten_chuan']) or None

    def _bi_sua(self):
        return bool(self.so['bi_sua'] and self.gio() - self.so['bi_sua'] < BAO_SUA)

    def lenh(self, lenh, ma, tang='', ly_do='', ds=None, hanh='', chu=None):
        """POST /api/ky-nang {lenh, ma}: cai (lấy ngay một kỹ năng công ty), bat, tat, xoa, de-xuat (chỉ kỹ năng của tôi).
        B78: duyet {ma, tang: moi ban | vai <mã>}, khong-duyet {ma, ly_do}: bàn sếp quyết kỹ năng bàn khác gửi; máy chủ xét lại quyền."""
        ma = str(ma or '')
        if lenh not in LENH:
            return {'loi': 'Lệnh không đúng.'}
        with self._khoa:
            if lenh in ('duyet', 'khong-duyet'):
                if not any(y['ma'] == ma for y in self.cho_duyet or []):
                    return {'loi': 'Kỹ năng này không còn chờ duyệt, hoặc bàn này không có quyền duyệt.'}
                d = {'ma': ma, 'lenh': 'duyet', 'tang': str(tang or '')[:60]} if lenh == 'duyet' else {'ma': ma, 'lenh': 'bo', 'ly_do': str(ly_do or '')[:200]}
                try:
                    r = self._goi('ky_nang_quyet', d)
                except LookupError as e:
                    return {'loi': str(e)}
                self._da_quyet.add(ma)
                return {'ok': True, 'msg': str(r.get('msg') or '')[:300]}
            if lenh in ('go-kho', 'he-thong'):      # B81: sếp gỡ kỹ năng khỏi kho; sếp xem kỹ năng hệ thống soạn (giu, sua, bo). Máy chủ xét lại quyền
                if self.cho_duyet is None:
                    return {'loi': 'Chỉ sếp mới gỡ được kỹ năng khỏi kho.' if lenh == 'go-kho' else 'Chỉ sếp mới xem được kỹ năng hệ thống soạn.'}
                toi = self.so['toi'].get(ma[4:]) if ma.startswith('toi/') else None
                khoa = ((toi or {}).get('dx') or {}).get('khoa', '') if toi else ma
                if not str(khoa).startswith(TV) or not KHOA.match(str(khoa)):
                    return {'loi': CAU['khong-co']}
                try:
                    r = self._goi('ky_nang_go_kho', {'khoa': khoa}) if lenh == 'go-kho' else self._goi(
                        'ky_nang_he_thong', {'khoa': khoa, 'lenh': str(hanh or '')[:10], **({'chu': chu} if isinstance(chu, str) else {})})
                except LookupError as e:
                    return {'loi': str(e)}
                if lenh == 'go-kho':                # kỹ năng của sếp trong kho về lại Chỉ máy tôi
                    for m in self.so['toi'].values():
                        if isinstance(m.get('dx'), dict) and m['dx'].get('khoa') == khoa:
                            for k in ('dx', 'de_xuat', 'sha_gui', 'nen_gui'):
                                m.pop(k, None)
                            m['rieng'] = True
                    self._luu()
                self.dong_bo()
                return {'ok': True, 'msg': str(r.get('msg') or ('Đã gửi. Công ty làm trong vài phút.' if r.get('cho_hop') else ''))[:300]}
            if lenh == 'dua-kho':                   # B81: đưa các kỹ năng chỉ máy tôi (chọn nhiều) lên công ty theo lô
                for x in ds if isinstance(ds, list) else []:
                    m = self.so['toi'].get(x[4:]) if isinstance(x, str) and x.startswith('toi/') else None
                    if m and m.get('bat') and not m.get('quet') and (m.get('dx') or {}).get('tt') not in ('gui', 'cho', 'duyet'):
                        m.pop('rieng', None)
                        m['nen_gui'] = True
                return self._day_lo()
            if lenh == 'bo-goi-y':                  # B78: người dùng bỏ một gợi ý: không hiện lại (chỉ trên máy này)
                if not ma.startswith(TV) or not KHOA.match(ma):
                    return {'loi': CAU['khong-co']}
                self.so['bo_goi_y'] = sorted(set(self.so['bo_goi_y']) | {ma})[-KEO_TOI_DA:]
                self._luu()
                return {'ok': True, 'msg': 'Đã bỏ gợi ý %s.' % ma.split('/')[-1]}
            if lenh in ('keo', 'bo-keo') or lenh == 'cai' and ma.startswith(TV):     # B78: kéo về (một hay nhiều mục thư viện), bỏ kéo
                chon = [x for x in ([ma] if lenh != 'keo' else ds if isinstance(ds, list) else [])[:KEO_TOI_DA] if isinstance(x, str) and x.startswith(TV) and KHOA.match(x)]
                if not chon:
                    return {'loi': CAU['khong-co']}
                cu = set(self.so['keo'])
                self.so['keo'] = sorted(cu - set(chon)) if lenh == 'bo-keo' else sorted(cu | set(chon))[:KEO_TOI_DA]
                self._luu()
                self.dong_bo()
                if lenh == 'bo-keo':
                    return {'ok': True, 'msg': 'Đã bỏ kỹ năng %s khỏi máy này.' % ma.split('/')[-1]}
                if lenh == 'cai' and ma in self.so['muc']:
                    return {'ok': True, 'msg': 'Đã kéo về kỹ năng %s.' % ma.split('/')[-1]}
                return {'ok': True, 'them': len(set(chon) - cu), 'msg': 'Đã gửi yêu cầu kéo về. Kỹ năng về máy trong vài phút.'}
            if lenh == 'doi-tang':                  # B78: sếp chuyển kỹ năng thư viện sang mọi bàn hay một vai; máy chủ xét lại quyền
                if not ma.startswith(TV) or not KHOA.match(ma):
                    return {'loi': CAU['khong-co']}
                try:
                    r = self._goi('ky_nang_doi_tang', {'khoa': ma, 'tang': str(tang or '')[:60]})
                except LookupError as e:
                    return {'loi': str(e)}
                return {'ok': True, 'msg': str(r.get('msg') or '')[:300]}
            if lenh == 'cai':
                if not KHOA.match(ma) or ma.startswith('quy-tac/'):
                    return {'loi': CAU['khong-co']}
                self.dong_bo()
                if ma in self.so['muc']:
                    return {'ok': True, 'msg': 'Đã cài kỹ năng %s.' % ma.split('/')[-1]}
                return {'loi': self.loi or 'Máy chủ không phát kỹ năng này cho bàn của bạn.'}
            if lenh in ('de-xuat-lo', 'gui-lai', 'de-xuat-het'):     # B78: gửi theo lô các mục vừa thả; gửi lại các mục lỗi; đề xuất mọi mục chưa gửi
                for m in self.so['toi'].values():
                    tt = (m.get('dx') or {}).get('tt')
                    if m.get('bat') and not m.get('quet') and (lenh == 'gui-lai' and tt == 'loi' or lenh == 'de-xuat-het' and not m.get('dx') and not m.get('tro_ly') and not m.get('rieng')):   # B79: kỹ năng trợ lý chỉ lên bằng nút Lưu lên thư viện
                        m['nen_gui'] = True
                return self._day_lo()
            if not ma.startswith('toi/'):
                return {'loi': CAU['khoa'] if ma in self.so['muc'] else CAU['khong-co']}
            t = ma[4:]
            m = self.so['toi'].get(t)
            if not m:
                return {'loi': CAU['khong-co']}
            # B63: không có đường bỏ qua quét ở bàn, kể cả bàn có quyền duyệt: chỉ người điều hành trên máy chủ cho bật (xin-xem)
            if m.get('quet') and (lenh == 'de-xuat' or (lenh == 'bat' and not self._duyet(t, m))):
                return {'loi': CAU['quet'], 'quet': m['quet'], 'giai_thich': giai_thich(m['quet'])}
            if lenh == 'xin-xem':
                if not m.get('quet'):
                    return {'loi': 'Kỹ năng này không bị chặn: bấm Bật.'}
                tep = self._doc_thu(self._thu('toi', t))
                try:
                    r = self._goi('ky_nang_xin_xem', {'ten': t, 'tep': tep})
                except LookupError as e:
                    return {'loi': str(e)}
                m['xem'] = {'tt': 'cho', 'sha': bam(tep), 'ly_do': '', 'ma': str(r.get('ma') or '')[:40], 'phieu': r.get('phieu', '')}
                self._luu()
                return {'ok': True, 'msg': r['msg'] if r.get('cho_hop') else CAU['cho-xem']}
            if lenh == 'bat':
                m['bat'] = True
            elif lenh == 'tat':
                m['bat'] = False
            elif lenh == 'xoa':
                shutil.rmtree(self._thu('toi', t), ignore_errors=True)
                del self.so['toi'][t]
            else:
                m.pop('rieng', None)                # B81: tự bấm Đề xuất (hay Đưa vào kho) là thôi chỉ máy tôi
                try:
                    r = self._de_xuat(t, m)
                except LookupError as e:
                    return {'loi': str(e)}
                self._luu()
                return {'ok': True, 'msg': str(r.get('msg') or 'Đã gửi đề xuất.')[:300]}
            self._luu()
            return {'ok': True}

    def _de_xuat(self, t, m):
        """Gửi kỹ năng của tôi `t` cho công ty. Đi mạng: máy chủ trả mã ngay. Đi hộp thư: phiếu cũ chưa gửi của kỹ năng này thay bằng phiếu mới."""
        f = (m.get('dx') or {}).get('phieu') if isinstance(m.get('dx'), dict) else None
        d = {'ten': t, 'tang': 'cong-ty', 'tep': self._doc_thu(self._thu('toi', t)), 'ly_do': 'Người dùng đề xuất từ Bàn Việc.'}
        if m.get('tro_ly'):
            d['tu_tao'] = m['tro_ly']             # B79: kỹ năng trợ lý soạn: máy chủ đếm là đã lưu lên thư viện
        r = self._goi('ky_nang_de_xuat', d)
        if r.get('cho_hop'):
            if f and f != r['phieu']:
                try:
                    os.remove(self._hop(HOP_HOI, f))      # phiếu cũ chưa gửi của bản trước: chỉ giữ phiếu mới nhất
                except OSError:
                    pass
            m['de_xuat'], m['dx'] = '', {'tt': 'gui', 'khoa': '', 'phien_ban': 0, 'phieu': r['phieu']}
        else:
            m['de_xuat'] = str(r.get('ma') or '')[:40]
            m['dx'] = _dx_moi(r)        # B76: chờ duyệt (hay đã phát, bị chặn: B78); kết quả về ở lượt hỏi kỹ năng kế
        return r

    # ---- B79: kỹ năng trợ lý soạn theo thói quen của người dùng

    def _tu_tao_cua(self, ma):
        return next((x for x in self.so['tu_tao'] if ma and x['ma'] == ma), None)

    def tu_tao(self, lenh, ma, chu=None):
        """POST /api/ky-nang-tro-ly {lenh, ma, chu?}: dung (Dùng thử, chu là bản người dùng đã Sửa), bo, tat, bat (công tắc của riêng người này).
        Dùng thử là bật cho riêng máy này trong nhóm Của tôi, không gửi công ty. Không có đường nào bật khi người dùng chưa bấm."""
        with self._khoa:
            if lenh in ('tat', 'bat'):
                try:
                    self._goi('tu_tao_bam', {'lenh': lenh})
                except LookupError as e:
                    return {'loi': str(e)}
                self.so['tu_tao_tat'] = lenh == 'tat'
                self._luu()
                return {'ok': True}
            x = self._tu_tao_cua(str(ma or ''))
            if lenh not in ('dung', 'bo'):
                return {'loi': 'Lệnh không đúng.'}
            if not x:
                return {'loi': 'Đề xuất này không còn. Mở lại màn Kỹ năng.'}
            if lenh == 'dung':
                tep = dict(x['tep'], **({'SKILL.md': chu} if isinstance(chu, str) else {}))
                loi = kiem_tep(tep)
                if loi:
                    return {'loi': loi}
                q = quet(tep)
                if q:
                    return {'loi': 'Bản này có chỗ đáng ngờ nên chưa bật. Sửa lại chỗ đó.', 'quet': q, 'giai_thich': giai_thich(q)}
                t, cu = x['ten'], self.so['toi'].get(x['ten'])
                if cu and cu.get('tro_ly') != x['ma']:
                    return {'loi': 'Bạn đã có kỹ năng tên %s. Xoá hay đổi tên kỹ năng đó rồi thử lại.' % t}
                if not cu and len(self.so['toi']) >= TOI_DA_TOI:
                    return {'loi': 'Đã có %d kỹ năng của bạn. Xoá bớt rồi thêm.' % TOI_DA_TOI}
                try:
                    self._ghi_thu(self._thu('toi', t), tep)
                except OSError:
                    return {'loi': 'Chưa lưu được kỹ năng lên máy. Thử lại.'}
                self.so['toi'][t] = {'ten': t, 'mo_ta': mo_ta(tep['SKILL.md']), 'bat': True, 'quet': [], 'luc': int(self.gio()), 'de_xuat': '',
                                     'ban': (cu or {}).get('ban', 0) + 1, 'tro_ly': x['ma']}
            try:
                self._goi('tu_tao_bam', {'ma': x['ma'], 'lenh': lenh})
            except LookupError:
                pass                              # máy chủ không còn đề xuất này: trên máy vẫn làm theo ý người dùng
            if lenh == 'bo':
                self.so['tu_tao'] = [y for y in self.so['tu_tao'] if y is not x]
            else:
                x['tt'] = 'dung-thu'
            self._luu()
            return {'ok': True, 'msg': 'Đã bật kỹ năng %s cho riêng bạn.' % x['ten'] if lenh == 'dung' else 'Đã bỏ đề xuất này.'}

    def _cum_ten(self, khoa):
        c = self._cum.get(khoa)
        if c is None:
            c = self._cum[khoa] = cum_tu(khoa.split('/')[-1])
        return c

    def goi_y_viec(self, viec, toi_da=2):
        """B78: kỹ năng thư viện có tên khớp chữ của một việc mà bàn chưa kéo về: [{'ma', 'ten'}], cho dòng nhắc sau việc (không tự kéo)."""
        c = cum_tu(viec)
        if not c:
            return []
        with self._khoa:
            co = set(self.so['muc']) | set(self.so['keo']) | set(self.so['bo_goi_y'])
            ds = [(len(self._cum_ten(y['khoa']) & c), y['khoa']) for y in self.so['thu_vien'] if y['khoa'] not in co]
        return [{'ma': k, 'ten': k.split('/')[-1]} for n, k in sorted(ds, key=lambda x: (-x[0], x[1])) if n][:toi_da]

    def them(self, ten, tep, gui=True, rieng=False):
        """POST /api/ky-nang-them {ten, tep, gui}: kiểm, quét tĩnh, lưu vào kỹ năng của tôi. Sạch thì bật ngay; đáng ngờ thì lưu mà không bật.
        B78: gui False (thả nhiều kỹ năng) thì chưa gửi, ghi nen_gui để lenh('de-xuat-lo') gửi theo lô. Đúng nội dung đã có thì không lên bản (giong)."""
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
            q, sha = quet(tep), bam(tep)
            cu = self.so['toi'].get(t)
            if cu and cu.get('sha') == sha:            # B78: thả lại đúng bản đang có (quét lại một thư mục lớn): không ghi, không lên bản
                dx_m = cu.get('dx') if isinstance(cu.get('dx'), dict) else None
                return {'ok': True, 'giong': True, 'ma': 'toi/' + t, 'quet': cu.get('quet') or [], 'bat': bool(cu.get('bat')), 'ban': cu.get('ban', 1),
                        'giai_thich': giai_thich(cu.get('quet')), 'dx': {k: dx_m.get(k, '') for k in ('tt', 'ly_do')} if dx_m else None,
                        'msg': 'Kỹ năng này đã có đúng bản này trên máy.'}
            try:
                self._ghi_thu(self._thu('toi', t), tep)
            except OSError:
                return {'loi': 'Chưa lưu được kỹ năng lên máy. Thử lại.'}
            ban = (cu.get('ban', 1) + 1) if cu else 1          # B76: thả lại cùng tên là bản mới của tôi; bản mới chưa gửi công ty
            m = self.so['toi'][t] = {'ten': str(ten).strip()[:60], 'mo_ta': mo_ta(tep['SKILL.md']), 'bat': not q, 'quet': q, 'luc': int(self.gio()),
                                     'de_xuat': '', 'ban': ban, 'sha': sha}
            if not q and cu and bam(tep) == cu.get('sha_gui') and (cu.get('dx') or {}).get('tt') in ('gui', 'cho', 'duyet'):
                m.update(de_xuat=cu.get('de_xuat', ''), dx=cu['dx'], sha_gui=cu['sha_gui'])     # đúng bản đã gửi: không gửi lại
            elif rieng:                           # B81: sếp chọn Chỉ máy tôi: bật trên máy này, không gửi gì lên công ty
                m['rieng'] = True
            elif not q and not gui:
                m['nen_gui'] = True
            elif not q:                           # B78: sạch thì tự gửi lên công ty làm đề xuất, người dùng không phải bấm thêm
                try:
                    self._de_xuat(t, m)
                    m['sha_gui'] = bam(tep)
                except LookupError as e:
                    m['dx'] = _dx_loi(str(e)[:200])
            self._luu()
            dx_m = m.get('dx') if isinstance(m.get('dx'), dict) else None
            return {'ok': True, 'ma': 'toi/' + t, 'quet': q, 'bat': not q, 'giai_thich': giai_thich(q), 'ban': ban,
                    'dx': {k: dx_m.get(k, '') for k in ('tt', 'ly_do')} if dx_m else None,
                    'msg': 'Đã lưu nhưng chưa bật: có chỗ đáng ngờ.' if q else ('Đã cập nhật kỹ năng lên bản %d.' % ban) if cu else 'Đã thêm và bật kỹ năng.'}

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
        return {'ok': True}      # đi hộp thư: phiếu đã ghi, máy chủ nhận ở lượt đồng bộ kế

    def ho_so(self, tra_loi):
        """Học hỏi lần đầu (B47): câu trả lời ngắn của người dùng thành hồ sơ trạm, gửi máy chủ (chỉ JSON hồ sơ), nhận gợi ý kỹ năng."""
        if not isinstance(tra_loi, dict):
            return {'loi': 'Câu trả lời không hợp lệ.'}
        hs = {m: ' '.join(str(tra_loi.get(m) or '').split())[:300] for m, _ in CAU_HOI}
        if not any(hs.values()):
            return {'loi': 'Trả lời ít nhất một câu.'}
        with self._khoa:
            hs.update(vai=list(self.so['vai']), ky_nang_dang_co=sorted(t for t in self.ky_nang_cc() if not (self.so['toi'].get(t) or {}).get('rieng'))[:40],   # B81: không kể kỹ năng chỉ máy tôi
                      phien_ban_luat=self.so['phien_ban_luat'])
            if len(json.dumps(hs, ensure_ascii=False)) > HO_SO_TOI_DA:
                return {'loi': 'Câu trả lời quá dài.'}
            try:
                r = self._goi('ho_so', {'ho_so': hs})
            except LookupError as e:
                return {'loi': str(e)}
            self.so['ho_so'] = hs
            if not r.get('cho_hop'):              # đi hộp thư: gợi ý về sau, theo trả lời phiếu
                self._goi_y(r)
            self._luu()
            return {'ok': True, 'goi_y': len(self.so['goi_y'])}

    def van_de(self):
        """Mã kể về máy chủ: quy-tac-bi-sua trong một ngày sau lần thấy tệp luật bị sửa."""
        return ['quy-tac-bi-sua'] if self._bi_sua() else []
