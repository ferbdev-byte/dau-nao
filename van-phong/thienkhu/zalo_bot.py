# -*- coding: utf-8 -*-
"""B265a: quy tắc thuần của cầu nối máy chủ với bot Zalo (bot chạy trên cùng máy, gọi /api/zalo). Không đụng đĩa, mạng.

Người dùng bot nhận theo Zalo uid, không theo tên Zalo (tên đổi được). Bảng nối uid -> người nằm ngoài git (zalo-nguoi.json cạnh
so-do-nguoi.json): {"nguoi": [{"uid": "<số>", "ten": "<tên trong sơ đồ người>", "ban": "<bàn, có thể trống>", "lay_tep": true,
"xem_tai_lieu": true, "duyet": false, "khong_gioi_han": false}]}. lay_tep: được bot gửi tệp ngay; không thì chỉ xin, người có "duyet" duyệt trên Bàn Việc.
khong_gioi_han: true thì người đó không bị giới hạn TRAN_NGAY lần mỗi ngày (chủ đặt cho người điều hành; ai không có cờ vẫn giữ giới hạn).
Quyền do mã này quyết, không do Claude: chữ trong tin nhắn hay trong tài liệu chỉ là chữ để tìm.
"""
import random
import re
import time
import unicodedata

ANH_MOT_DOT = 10                 # ảnh mỗi đợt gửi (Zalo cho tối đa chừng này ảnh một chùm); nhiều hơn thì chia đợt, không cắt
ANH_TOI_DA_LAN = 300             # ảnh tối đa cho một lần xin; nhiều hơn thì gửi tới mức này và BÁO còn bao nhiêu, không cắt im
NGHI_DOT = (8, 15)               # giây nghỉ giữa hai đợt, theo QUY-TAC-CHONG-BAN (gửi chậm vừa phải, không dồn dập)
TRAN_NGAY = 20                  # mỗi người tối đa chừng này lần gửi (tệp, hay một lần xin ảnh) mỗi ngày; vượt thì ngừng tới 0h hôm sau
CHON_TOI_DA = 5                  # danh sách 1-2-3 cho chọn khi nhiều tệp gần giống
CHON_SONG = 30 * 60              # giây danh sách chọn còn dùng được
GIAO = ('gui_tep', 'gui_anh')    # dòng sổ tính vào giới hạn ngày
_UID = re.compile(r'\d{5,25}')
_DEM = ('anh', 'em', 'chi', 'cho', 'xin', 'gui', 'lay', 'tim', 'giup', 'gium', 'voi', 'minh', 'toi', 'cai', 'file', 'tep', 'tap tin',
        'ban', 'di', 'nhe', 'nha', 'a', 'coi', 'xem', 'giao', 'mot', 'cai')


def _n(s):
    return ' '.join(unicodedata.normalize('NFC', str(s or '')).casefold().split())


def kd(s):
    """Chữ thường bỏ dấu."""
    s = unicodedata.normalize('NFD', _n(s)).replace('đ', 'd')
    return ''.join(c for c in s if unicodedata.category(c) != 'Mn')


def uid_hop_le(u):
    return isinstance(u, str) and bool(_UID.fullmatch(u))


def bo_zca(u):
    u = str(u or '').strip()
    return u[4:] if u.startswith('zca:') else u


def doc_nguoi(j):
    """Bảng nối đã lọc: uid phải là số, mỗi uid một dòng (trùng thì bỏ cả hai cho chắc), tên không trống."""
    ds = j.get('nguoi') if isinstance(j, dict) else None
    ra, dem = [], {}
    for x in ds if isinstance(ds, list) else []:
        if not isinstance(x, dict):
            continue
        uid = bo_zca(x.get('uid'))
        ten = ' '.join(str(x.get('ten') or '').split())[:80]
        if not uid_hop_le(uid) or not ten:
            continue
        dem[uid] = dem.get(uid, 0) + 1
        ra.append({'uid': uid, 'ten': ten, 'ban': ' '.join(str(x.get('ban') or '').split())[:80],
                   'lay_tep': x.get('lay_tep') is True, 'xem_tai_lieu': x.get('xem_tai_lieu') is True, 'duyet': x.get('duyet') is True,
                   'khong_gioi_han': x.get('khong_gioi_han') is True, 'xem_host': x.get('xem_host') if x.get('xem_host') in XEM_HOST else '',
                   'chu': x.get('chu') is True})
    return [x for x in ra if dem[x['uid']] == 1]


XEM_HOST = ('day_du', 'tom_tat')      # tệp zalo-nguoi.json, trường xem_host; thiếu hay sai là không được xem gì về Host


def host_theo_quyen(d, muc):
    """Bản tóm tắt về Host cắt theo mức xem: 'day_du' giữ nguyên; 'tom_tat' chỉ số lượng và tình trạng chung (không tên skill, không tên
    kho hay nhánh đang chạy); mức khác thì None. d: kết quả host_tom_tat.ht_tom_tat() (phần nào đọc lỗi thì None)."""
    if muc == 'day_du':
        return dict(d, muc=muc)
    if muc != 'tom_tat':
        return None
    sk, tep, orca = d.get('skill'), d.get('tep'), d.get('orca')
    return {'muc': muc, 'luc': d.get('luc'), 'may': d.get('may'),
            'skill': sk and {'tong': sk['tong'], 'nhom': {k: v['so'] for k, v in sk['nhom'].items()}, 'quet_gan_nhat': sk['quet_gan_nhat']},
            'tep': tep and {'tong': tep['tong']}, 'orca': orca and {'so_kho': orca['so_kho'], 'so_dang_chay': orca['so_dang_chay']}}


# ---------- chi phí AI: chỉ chủ (chủ 01/01 22:11) ----------
CHI_PHI_TRA_LOI = 'Dạ, phần chi phí em không trả lời ạ.'
# Chi phí = tiền API/AI/Claude, token, credit, hạn mức, ngân sách API, gói Claude/Ultra, USD, chi phí trợ lý/máy chủ/vận hành. Tiền phiếu ứng, tiền chi cho ấp KHÔNG thuộc luật này.
_CP_RIENG = re.compile(r'\b(tokens?|credits?|usd|dollars?|do la|ultra|ai[- ]chi[- ]phi|han[- ]muc[- ]api|ngan[- ]sach[- ]\w+|goi claude|claude (max|pro)|tien (api|ai|claude))\b')
_CP_AI_MANH = re.compile(r'\b(claude|anthropic|openai|gpt|chatgpt|haiku|sonnet|opus|fable|gemini|llm|api)\b')
_CP_AI_YEU = re.compile(r'\b(tro ly|may chu|van hanh|host|bot|model|mo hinh)\b')
_CP_TIEN_MANH = re.compile(r'\b(chi phi|ngan sach|han muc|quota|billing|thanh toan|nap tien)\b')
_CP_TIEN_YEU = re.compile(r'\b(tien|gia|phi|ton|het bao nhieu|mat bao nhieu|bao nhieu tien)\b')
_CP_TON = re.compile(r'\b(tro ly|may chu|van hanh|bot|host)\b.{0,40}\b(ton|het|mat|toi)\b.{0,20}\b(bao nhieu|tien)\b|\b(ton|het|mat)\b.{0,20}\b(bao nhieu|tien)\b.{0,40}\b(tro ly|may chu|van hanh|bot|host)\b')


def la_hoi_chi_phi(q):
    """Câu hỏi về chi phí AI/vận hành (nghĩa rộng, không theo chữ "chi phí" trơn: "chi phí chi cho ấp" không có chữ AI thì qua). Quy tắc thuần, đọc chữ bỏ dấu.
    Chặn khi: chữ riêng của chi phí AI (token, credit, usd, đô la, ultra...), hay chữ tiền đi cùng chữ AI mạnh (Claude, API...), hay chữ tiền mạnh
    (chi phí, ngân sách, hạn mức) đi cùng chữ AI yếu (trợ lý, máy chủ, vận hành), hay "trợ lý/máy chủ tốn bao nhiêu"."""
    t = kd(q)
    if not t:
        return False
    return bool(_CP_RIENG.search(t) or (_CP_AI_MANH.search(t) and (_CP_TIEN_MANH.search(t) or _CP_TIEN_YEU.search(t)))
                or (_CP_AI_YEU.search(t) and _CP_TIEN_MANH.search(t)) or _CP_TON.search(t))


def tim(ds, uid):
    uid = bo_zca(uid)
    return next((x for x in ds if x['uid'] == uid), None) if uid_hop_le(uid) else None


def la_nguoi_duyet(ds, ten):
    return bool(ten) and any(x['duyet'] and _n(x['ten']) == _n(ten) for x in ds)


def nua_dem(now):
    t = time.localtime(now)
    return time.mktime((t.tm_year, t.tm_mon, t.tm_mday, 0, 0, 0, 0, 0, -1))


def dem_hom_nay(so, uid, now):
    """Số lần gửi hôm nay (giờ máy chủ) của một uid, tính từ lần gỡ chặn gần nhất hôm nay."""
    dau = nua_dem(now)
    n = 0
    for d in sorted((d for d in so if d.get('uid') == uid and dau <= d.get('luc', 0) <= now), key=lambda d: d['luc']):
        if d.get('viec') == 'mo_chan':
            n = 0
        elif d.get('viec') in GIAO:
            n += 1
    return n


def con_luot(so, uid, now, khong_gioi_han=False):
    """khong_gioi_han: người có cờ này trong bảng nối (chủ duyệt) không bị giới hạn ngày; sổ vẫn ghi từng lần gửi."""
    return khong_gioi_han or dem_hom_nay(so, uid, now) < TRAN_NGAY


def bi_chan(so, now, khong_han=()):
    """uid -> số lần đã gửi hôm nay, cho người đã chạm giới hạn và đã bị từ chối vì thế (người vừa chạm mà chưa xin thêm thì không báo).
    khong_han: các uid không bị giới hạn (không bao giờ là người bị chặn, kể cả khi sổ còn dòng từ chối cũ)."""
    dau = nua_dem(now)
    ra = {}
    for d in so:
        uid = d.get('uid')
        if d.get('viec') == 'tu_choi' and d.get('ly') == 'qua_han_muc' and dau <= d.get('luc', 0) <= now and uid not in khong_han and not con_luot(so, uid, now):
            ra[uid] = dem_hom_nay(so, uid, now)
    return ra


def cau_tim(q):
    """Phần tên tệp trong câu xin: bỏ chữ đệm ở đầu và cuối ("gửi anh file ...", "... giúp em nhé")."""
    tu = ' '.join(str(q or '').split())[:200].strip(' .!?').split(' ')
    while tu and kd(tu[0]) in _DEM:
        tu.pop(0)
    while tu and kd(tu[-1]) in _DEM:
        tu.pop()
    return ' '.join(tu)


def so_chon(chu):
    """Tin "2", "số 2", "chọn 2", "lấy số 2": số thứ tự trong danh sách vừa gửi; không phải thì None."""
    m = re.fullmatch(r'(?:(?:chon|lay|gui|so|file|tep)\s+)*(\d{1,2})', kd(chu).strip(' .!'))
    return int(m.group(1)) if m else None


def dong_chon(i, d):
    noi = 'Drive công ty' if d.get('khu') == 'drive' else 'kho lưu trữ'
    return '%d. %s · %s · %s' % (i, d['ten_hien'], d.get('ngay') or '', noi)


def chu_chon(ds, q):
    dau = 'Có %d tệp gần giống "%s"' % (len(ds), q) if len(ds) > 1 else 'Không có tệp khớp đủ "%s". Tệp gần nhất' % q
    return (dau + '. Nhắn số để chọn:\n' + '\n'.join(dong_chon(i + 1, d) for i, d in enumerate(ds))
            + '\nKhông có tệp cần tìm thì gõ tên rõ hơn.')


def so_dot(n):
    """Số đợt để gửi n ảnh, mỗi đợt tối đa ANH_MOT_DOT ảnh."""
    return -(-int(n) // ANH_MOT_DOT)


def xep_dot(gui, nghi=random.randint):
    """Mỗi ảnh trong danh sách gửi thêm: dot (đợt thứ mấy), so_dot (tổng đợt), nghi_truoc (giây bot chờ trước khi gửi ảnh đầu của đợt;
    0 ở đợt đầu và ở các ảnh còn lại trong đợt). Máy chủ không tự gửi: bot gửi và giữ nhịp nghỉ này (QUY-TAC-CHONG-BAN, gửi chậm vừa phải)."""
    d = so_dot(len(gui))
    return [dict(x, dot=i // ANH_MOT_DOT + 1, so_dot=d, nghi_truoc=nghi(*NGHI_DOT) if i and i % ANH_MOT_DOT == 0 else 0) for i, x in enumerate(gui)]


def chu_dot(n, bo_qua=0, con=0):
    """Tin báo đi kèm danh sách ảnh: tổng số ảnh và số đợt khi n vượt một đợt; ảnh chưa gửi vì quá mức một lần (con) hay không còn
    trong kho (bo_qua) cũng nói rõ. Rỗng khi n vừa một đợt và không thiếu gì: không bao giờ bớt ảnh mà không báo."""
    cau = []
    if n > ANH_MOT_DOT:
        cau.append('Có %d ảnh, gửi làm %d đợt, mỗi đợt tối đa %d ảnh, nghỉ vài giây giữa các đợt.' % (n, so_dot(n), ANH_MOT_DOT))
    if con:
        cau.append('Mỗi lần chỉ gửi tối đa %d ảnh, còn %d ảnh chưa gửi. Hỏi rõ hơn (xã, ngày) để lấy phần còn lại.' % (ANH_TOI_DA_LAN, con))
    if bo_qua:
        cau.append('%d ảnh không còn trong kho nên bỏ qua.' % bo_qua)
    return ' '.join(cau)
