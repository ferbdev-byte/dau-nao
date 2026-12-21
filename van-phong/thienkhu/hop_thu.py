# -*- coding: utf-8 -*-
"""Bộ chuyển: đọc hộp thư _hop-thu của một người trên đĩa.

Hộp thư là không gian giao thức giữa trung tâm và Claude trên máy nhân viên, nên trung tâm được đọc nội dung
ở đây (có giới hạn kích thước). Hồ sơ của nhân viên nằm ngoài thư mục này và không bao giờ được đọc.
"""
import hashlib
import json
import os
import re

from . import ghi_an_toan as gat, mien

TEN = '_hop-thu'           # tên trung tính: mã giao thức không mang tên hệ thống, để đổi tên không đụng tới máy nhân viên
TEN_CU = ('_thien-khu',)   # tên thư mục thời trước; chỉ đọc, không bao giờ ghi
TOI_DA_FILE = 8000      # byte đọc từ mỗi file việc
TOI_DA_VIEC = 300       # số file việc đọc cho mỗi người
GIU_XONG = 20           # số việc đã xong gần nhất giữ lại để hiển thị
SONG = 600              # file trạng thái mới hơn chừng này giây thì coi Claude đó đang chạy


def _claude(base, now):
    ds = []
    try:
        d = os.path.join(base, 'trang-thai')
        for f in sorted(os.listdir(d))[:12]:
            if not f.lower().endswith('.json'):
                continue
            p = os.path.join(d, f)
            try:
                if os.path.getsize(p) > 4000:
                    continue
                with open(p, encoding='utf-8-sig') as fh:
                    j = json.load(fh)
                mt = os.path.getmtime(p)
            except Exception:
                continue
            j = j if isinstance(j, dict) else {}
            ban = j.get('tram')
            ds.append({'name': f[:-5][:30], 'viec': str(j.get('viec', ''))[:120], 't': mt, 'active': now - mt < SONG,
                       'tram': ban if isinstance(ban, int) and not isinstance(ban, bool) and 0 < ban < 100000 else 0,   # số bản Bàn Việc đang chạy ở bàn đó
                       'vai': re.sub(r'[^a-z0-9\-]', '', str(j.get('vai') or ''))[:40], 'nguon': re.sub(r'[^a-z0-9\-]', '', str(j.get('nguon') or 'claude'))[:20],
                       'ky_nang': [re.sub(r'[^a-z0-9\-]', '', str(k))[:40] for k in (j.get('ky_nang') if isinstance(j.get('ky_nang'), list) else [])[:12] if isinstance(k, str)]})
    except OSError:
        pass
    return ds


BO_FILE, BO_FILE_GIU = 'bo-file', 86400      # B57: Bàn Việc báo vừa bỏ file vào Drive (GIAO-THUC mục 17h); tin cũ hơn chừng này giây thì bỏ qua


def bo_file(kho, nguoi, now):
    """Tin "vừa bỏ file" còn mới của một bàn: [{'ten', 'luc'}], mới nhất trước, tối đa 50. Chỉ tên file và giờ: máy chủ không đọc file người dùng."""
    d = os.path.join(kho, 'Nhan-vien', nguoi, TEN, BO_FILE)
    try:
        ten = sorted((f for f in os.listdir(d) if f.lower().endswith('.json')), reverse=True)[:50]
    except OSError:
        return []
    ds = []
    for f in ten:
        try:
            if os.path.getsize(os.path.join(d, f)) > 2000:
                continue
            with open(os.path.join(d, f), encoding='utf-8-sig') as fh:
                j = json.load(fh)
        except (OSError, ValueError, RecursionError):
            continue
        luc = j.get('luc') if isinstance(j, dict) else None
        if isinstance(luc, (int, float)) and not isinstance(luc, bool) and now - BO_FILE_GIU < luc <= now + 600 and isinstance(j.get('ten'), str) and j['ten']:
            ds.append({'ten': j['ten'][:200], 'luc': int(luc)})      # -600: đồng hồ máy bàn nhanh hơn máy chủ vài phút vẫn nhận
    return sorted(ds, key=lambda x: -x['luc'])


BAO_TIM, _MA_TIN = 'tim', re.compile(r'^\d{8}-\d{6}-[0-9a-f]{4}\.json$')      # B72: Bàn Việc báo câu tìm ở ô Tìm (GIAO-THUC mục 25)
_MAN_TIN = re.compile(r'^[a-z0-9-]{1,24}$')


def bao_tim(kho, nguoi, now, sau=''):
    """Tin báo tìm còn mới của một bàn có mã lớn hơn `sau`, cũ trước: [{'ma', 'cau', 'ten', 'lay'}], 30 tin mới nhất (một người không tìm quá
    30 lần giữa hai lượt hỏi). Chỉ chữ người dùng gõ và tên file của chính bàn."""
    d = os.path.join(kho, 'Nhan-vien', nguoi, TEN, BAO_TIM)
    try:
        ten = sorted(f for f in os.listdir(d) if _MA_TIN.match(f) and f[:-5] > sau)[-30:]
    except OSError:
        return []
    ds = []
    for f in ten:
        try:
            if os.path.getsize(os.path.join(d, f)) > 8000:
                continue
            with open(os.path.join(d, f), encoding='utf-8-sig') as fh:
                j = json.load(fh)
        except (OSError, ValueError, RecursionError):
            continue
        luc = j.get('luc') if isinstance(j, dict) else None
        if not isinstance(luc, (int, float)) or isinstance(luc, bool) or not now - BO_FILE_GIU < luc <= now + 600:      # so thẳng, không trừ: số nguyên quá lớn không ném lỗi (B160)
            continue
        cau = ' '.join(j['cau'].split())[:80] if isinstance(j.get('cau'), str) else ''
        lay = j['lay'][:200] if isinstance(j.get('lay'), str) else ''
        man = j['man'] if isinstance(j.get('man'), str) and _MAN_TIN.match(j['man']) else ''     # B124: Bàn Việc 146 báo màn vừa mở
        if cau or lay or man:
            ds.append({'ma': f[:-5], 'cau': cau, 'lay': lay, 'man': man, 'luc': luc,
                       'ten': [t[:200] for t in (j['ten'] if isinstance(j.get('ten'), list) else ()) if isinstance(t, str) and t][:8]})
    return ds


def da_huy(kho, nguoi):
    """Mã các việc trung tâm đã rút lại (mỗi việc một tờ phiếu trong _hop-thu\\huy)."""
    try:
        return {f[:-3] for f in os.listdir(os.path.join(kho, 'Nhan-vien', nguoi, TEN, 'huy')) if f.lower().endswith('.md')}
    except OSError:
        return set()


def huy_viec(kho, nguoi, ma, ly_do, now_dt):
    """Trung tâm rút một việc chưa ai nhận: tạo đúng một tờ phiếu mới trong _hop-thu\\huy. File việc không bị sửa hay xoá;
    Bàn Việc thấy phiếu thì không nhận việc đó nữa và tự cất nó sang viec-xong. Trả về False nếu việc không còn chờ."""
    if not re.match(r'^[0-9A-Za-z\-]{6,60}$', ma or ''):
        return False
    base = os.path.join(kho, 'Nhan-vien', nguoi, TEN)
    if not os.path.isfile(os.path.join(base, 'viec-moi', ma + '.md')):
        return False
    os.makedirs(os.path.join(base, 'huy'), exist_ok=True)
    try:
        gat.tao_moi(os.path.join(base, 'huy', ma + '.md'),
                    '---\nid: %s\nluc: %s\n---\n%s\n' % (ma, now_dt.strftime('%Y-%m-%dT%H:%M:%S'), ' '.join(str(ly_do).split())[:300]),
                    ma_hoa='utf-8', xuong_dong='\n')
    except FileExistsError:
        pass
    return True


def than_viec(kho, nguoi, ma):
    """Lời giao nguyên văn và vai của một việc đang chờ: (lời, vai), hoặc None nếu không còn trong viec-moi."""
    if not re.match(r'^[0-9A-Za-z\-]{6,60}$', ma or ''):
        return None
    try:
        with open(os.path.join(kho, 'Nhan-vien', nguoi, TEN, 'viec-moi', ma + '.md'), encoding='utf-8-sig', errors='replace') as f:
            text = f.read(TOI_DA_FILE)
    except OSError:
        return None
    loi, can, _kq = _tach(text)
    return loi, can


def _tach(text):
    """Tách một file việc thành (lời giao nguyên văn, vai, kết quả)."""
    can, dong = '', text.lstrip('\ufeff').split('\n')
    if dong and dong[0].strip() == '---':
        het = next((i for i in range(1, min(len(dong), 30)) if dong[i].strip() == '---'), None)
        if het:
            for ln in dong[1:het]:
                if ln.lower().startswith('can:'):
                    can = re.sub(r'[^a-z0-9\-]', '', ln.split(':', 1)[1].strip().lower())[:40]
            text = '\n'.join(dong[het + 1:])
    m = mien._KET_QUA.search(text)
    return (text[:m.start()] if m else text).strip(), can, (text[m.end():].strip() if m else '')


def than_xong(kho, nguoi, ma):
    """Lời giao nguyên văn, vai và kết quả của một việc đã xong: (lời, vai, kết quả), hoặc None nếu việc đó chưa xong hay không còn."""
    if not re.match(r'^[0-9A-Za-z\-]{6,60}$', ma or ''):
        return None
    goc = os.path.join(kho, 'Nhan-vien', nguoi, TEN, 'viec-xong')
    try:
        cho = [goc] + [os.path.join(goc, d) for d in sorted(os.listdir(goc)) if os.path.isdir(os.path.join(goc, d))]
    except OSError:
        return None
    for d in cho:
        try:
            with open(os.path.join(d, ma + '.md'), encoding='utf-8-sig', errors='replace') as f:
                return _tach(f.read(TOI_DA_FILE))
        except OSError:
            continue
    return None


def viec_xong(kho, nguoi, sau):
    """B79: việc trợ lý đã làm xong của một người, sửa lần cuối từ lúc `sau`: [{ma, tieu_de, loi, ket, luc}], mới nhất trước, tối đa TOI_DA_VIEC.
    Chỉ đọc hộp thư; việc trung tâm rút lại (kết quả "Đã huỷ") không tính."""
    goc, ra = os.path.join(kho, 'Nhan-vien', nguoi, TEN, 'viec-xong'), []
    for root, _, files in os.walk(goc):
        for f in files:
            p = os.path.join(root, f)
            try:
                mt = os.path.getmtime(p)
                if not f.lower().endswith('.md') or mt < sau:
                    continue
                with open(p, encoding='utf-8-sig', errors='replace') as fh:
                    loi, _can, ket = _tach(fh.read(TOI_DA_FILE))
            except OSError:
                continue
            if loi and not ket.startswith('Đã huỷ'):
                ra.append({'ma': f[:-3][:60], 'tieu_de': next(x.strip() for x in loi.split('\n') if x.strip())[:200], 'loi': loi, 'ket': ket, 'luc': mt})
    return sorted(ra, key=lambda x: -x['luc'])[:TOI_DA_VIEC]


VAN_DE = mien.VAN_DE     # mã vấn đề Bàn Việc tự kể; lời và gợi ý nằm ở mien


def _doc_may_nay(base, now, cho_cu=False, toi_da=None):
    """(nội dung, lúc sửa) của may-nay.json, hay (None, 0) khi chưa có, đã cũ quá nửa giờ (hay quá toi_da giây), quá 8000 byte hay hỏng (kể cả JSON lồng quá sâu).
    Một lần mở: tuổi lấy từ chính tệp đã mở, đọc tối đa 8001 byte nên trần tính trên dữ liệu thực đọc, không trên cỡ của đường dẫn.
    cho_cu: nhận cả tệp đã cũ (đường cơ sở của bàn thử, B26); mọi giới hạn khác giữ nguyên."""
    try:
        with open(os.path.join(base, 'may-nay.json'), 'rb') as f:
            mt = os.fstat(f.fileno()).st_mtime
            b = f.read(8001) if cho_cu or (mien.loi_ke_con_moi(mt, now) if toi_da is None else now - mt <= toi_da) else b''
        if not b or len(b) > 8000:
            return None, 0
        j = json.loads(b.decode('utf-8-sig'))
    except (OSError, ValueError, RecursionError):
        return None, 0
    return (j, mt) if isinstance(j, dict) else (None, 0)


def may_nay_claude(base, now):
    """Khoá claude của may-nay.json đã lọc (mien.loc_claude), cùng trần và tuổi với may_nay; None khi không có. Email Claude chỉ đi đường này."""
    return mien.loc_claude(_doc_may_nay(base, now)[0])


def may_nay_xac_minh(base, now):
    """B36: mã xác minh Gmail Bàn Việc đọc được trong thư mục bàn trên ổ Drive (khoá xac_minh của may-nay.json), cùng trần và tuổi với
    may_nay; đúng 32 chữ hex thường thì trả lại, không thì ''. Chỉ để so với mã băm của sổ tự đăng ký; không vào may_nay, nhật ký hay trang."""
    j = _doc_may_nay(base, now)[0]
    x = j.get('xac_minh') if j else None
    return x if isinstance(x, str) and mien.MA_XAC_MINH.fullmatch(x) else ''


def chan_doan(base):
    """chan-doan-drive.json của bàn (GIAO-THUC Chẩn đoán Drive): dict, hay None khi thiếu, quá 8000 byte hay hỏng. Dữ liệu từ máy nhân viên:
    người gọi chỉ lấy khoá mình cần và tự xét kiểu."""
    try:
        with open(os.path.join(base, 'chan-doan-drive.json'), 'rb') as f:
            b = f.read(8001)
        j = json.loads(b.decode('utf-8-sig')) if len(b) <= 8000 else None
    except (OSError, ValueError, RecursionError):
        return None
    return j if isinstance(j, dict) else None


def gmail_drive(base):
    """Các Gmail công ty Bàn Việc thấy đang đăng nhập Google Drive (khoá tai_khoan[].email_bls của chan-doan-drive.json, GIAO-THUC Chẩn đoán
    Drive): set, chỉ giữ chuỗi đúng mẫu Gmail công ty (drive_nhac.gmail_tu_dang_ky, chữ thường, không chuẩn hoá hộ). Tệp từ máy nhân viên,
    tối đa 8000 byte; thiếu, quá cỡ hay hỏng thì set rỗng."""
    from .drive_nhac import gmail_tu_dang_ky
    j = chan_doan(base)
    tk = j.get('tai_khoan') if isinstance(j, dict) else None
    return {x['email_bls'] for x in (tk if isinstance(tk, list) else [])[:20]
            if isinstance(x, dict) and isinstance(x.get('email_bls'), str) and gmail_tu_dang_ky(x['email_bls'])}


CAN_GIUP_TUOI = 2 * 86400     # B63: lời gọi người điều hành từ màn Chuẩn bị máy giữ trên Cần để ý tối đa 2 ngày
_THIEU_GIUP = ('drive', 'claude', 'thu-bo', 'phien')


def can_giup(base, now):
    """B63: _hop-thu/can-giup.json Bàn Việc ghi khi người dùng kẹt ở màn Chuẩn bị máy và bấm Gọi người điều hành. Dữ liệu từ máy nhân viên:
    tối đa 4000 byte; chỉ giữ luc (số, không ở tương lai, không quá CAN_GIUP_TUOI), thieu (trong danh sách cố định), drive (mã bước ngắn), cau và
    thay (chữ, bỏ ký tự điều khiển, cắt ngắn). Thiếu, hỏng, quá cỡ hay quá cũ thì None."""
    try:
        with open(os.path.join(base, 'can-giup.json'), 'rb') as f:
            b = f.read(4001)
        j = json.loads(b.decode('utf-8-sig')) if len(b) <= 4000 else None
    except (OSError, ValueError, RecursionError):
        return None
    if not isinstance(j, dict) or not isinstance(j.get('luc'), (int, float)) or isinstance(j.get('luc'), bool):
        return None
    if not now - CAN_GIUP_TUOI <= j['luc'] <= now + 600:        # viết bằng một phép so kép: NaN cũng bị loại (B160)
        return None

    def chu(x, n):
        return re.sub(r'[\x00-\x1f\x7f]+', ' ', x).strip()[:n] if isinstance(x, str) else ''
    th = j.get('thieu') if isinstance(j.get('thieu'), list) else []
    return {'luc': int(j['luc']), 'thieu': [x for x in th[:4] if x in _THIEU_GIUP], 'drive': chu(j.get('drive'), 30) if re.fullmatch(r'[a-z0-9-]{0,30}', str(j.get('drive') or '')) else '',
            'cau': chu(j.get('cau'), 400), 'thay': chu(j.get('thay'), 300)}


QUAY_VE_TOI_DA = 7 * 86400    # dòng Cần để ý đọc quay_ve tới 7 ngày: máy bàn tắt qua đêm thì dòng không mất rồi bị báo lại mỗi sáng


def may_nay_cho_mo(base, now):
    """B60: Bàn Việc kể đã có bản mới mà cửa sổ đang mở nên chưa tự thay (khoá cho_cap_nhat của may-nay.json, đúng true mới nhận),
    cùng trần và tuổi với may_nay. Chỉ cho phòng phát hành thử nói "chờ cập nhật vì đang mở"."""
    j = _doc_may_nay(base, now)[0]
    return bool(j) and j.get('cho_cap_nhat') is True


def may_nay_quay_ve(base, now, toi_da=mien.LOI_KE_TUOI):
    """Khoá quay_ve của may-nay.json đã lọc (mien.loc_quay_ve): {'tu', 've'} hay None. Cùng trần 8000 byte với may_nay; tuổi tệp tối đa toi_da giây
    (mặc định còn mới như may_nay, cho lượt thử; dòng Cần để ý gọi với QUAY_VE_TOI_DA)."""
    return mien.loc_quay_ve(_doc_may_nay(base, now, toi_da=toi_da)[0])


def may_nay(base, now, cho_cu=False):
    """Lời Bàn Việc trên máy nhân viên tự kể (file may-nay.json trong hộp thư): máy tên gì, bản mấy, đã thấy thư mục Chung của công ty chưa.
    Trả về {'may', 'ban', 'thay', 'luc'} hoặc None khi chưa có hay đã cũ quá nửa giờ (cho_cu: nhận cả tệp cũ). Đường dẫn trên máy nhân viên
    ở lại trong file, không lên trang."""
    return _loc_may_nay(*_doc_may_nay(base, now, cho_cu))


def _loc_may_nay(j, mt):
    if j is None:
        return None
    ban = j.get('phien_ban')
    vd = [{'ma': x['ma'], 'so': x['so'] if isinstance(x.get('so'), int) and not isinstance(x.get('so'), bool) else 1}
          for x in (j.get('van_de') if isinstance(j.get('van_de'), list) else [])[:10] if isinstance(x, dict) and isinstance(x.get('ma'), str) and x['ma'] in VAN_DE]
    ra = {'may': re.sub(r'[^A-Za-z0-9_\-]', '', str(j.get('may') or ''))[:40], 'ban': ban if isinstance(ban, int) and not isinstance(ban, bool) and 0 < ban < 100000 else 0,
          'thay': j.get('thay') is True, 'luc': mt, 'van_de': vd}
    g = j.get('giao')                    # B71: giao việc đang đi đường nào, lần cuối bàn nhận danh sách việc
    if isinstance(g, dict) and g.get('kenh') in ('lan', 'hop-thu', 'chua-noi'):
        so = lambda x: int(x) if isinstance(x, (int, float)) and not isinstance(x, bool) and 0 <= x < 1e11 else 0
        ra['giao'] = {'kenh': g['kenh'], 'luc': so(g.get('luc')), 'cho': so(g.get('cho')), 'mo': g.get('mo') is True}
    cn = j.get('cap_nhat')               # B83: chưa lên bản mới vì sao (bàn tự kể)
    if isinstance(cn, dict) and isinstance(cn.get('ly'), str) and cn['ly'] in mien.LY_CHUA_LEN:
        h, m = cn.get('hong'), cn.get('moi')
        ra['cap_nhat'] = {'ly': cn['ly'], 'hong': h if type(h) is int and 0 <= h < 1000 else 0, 'moi': m if type(m) is int and 0 < m < 100000 else 0}
    return ra


CAP_NHAT, CHO_TU_CAP_NHAT = 'cap-nhat', 900      # thư mục trong hộp thư; và số giây cho bàn tự cập nhật qua thư mục Chung trước khi máy chủ đặt bản mới vào hộp thư


def ban_phat_hanh(thu_muc):
    """Bản Bàn Việc máy chủ đang phát hành trong Chung\\Claude\\tram: {'sha256', 'size', 'luc', 'phien_ban'} hoặc None khi chưa có hay phiếu chưa ghi số bản."""
    try:
        with open(os.path.join(thu_muc, 'phien-ban.json'), encoding='utf-8') as f:
            j = json.load(f)
        so, bam = j.get('phien_ban'), str(j.get('sha256', '')).lower()
        if not isinstance(so, int) or isinstance(so, bool) or so <= 0 or len(bam) != 64 or os.path.getsize(os.path.join(thu_muc, 'Tram.exe')) != int(j.get('size', -1)):
            return None
        td, tt = j.get('thay_doi'), j.get('toi_thieu')
        return {'sha256': bam, 'size': int(j['size']), 'luc': float(j.get('luc') or 0), 'phien_ban': so,
                'toi_thieu': tt if type(tt) is int and 0 < tt <= so else 0,          # B78: bàn dưới số này phải lên ngay
                'thay_doi': td if isinstance(td, dict) and len(json.dumps(td)) < 8000 else {}}       # bản mới có gì, để Bàn Việc bày cho người dùng trước khi họ bấm cập nhật
    except (OSError, ValueError, TypeError, AttributeError):
        return None


def can_bu(agents, phat_hanh, now, thay=None, ban_ke=0):
    """Bàn này có cần máy chủ đặt bản mới vào hộp thư không: có Bàn Việc đang trực, chạy bản cũ hơn bản phát hành, và bản phát hành đã ra đủ lâu
    để nó tự cập nhật qua thư mục Chung mà vẫn chưa. Bàn không trực thì thôi: mở lên nó tự cập nhật theo đường chính trước."""
    if not phat_hanh:
        return False
    ban = [a.get('tram') or 0 for a in agents or [] if a.get('active')] or ([ban_ke] if isinstance(ban_ke, int) and ban_ke > 0 else [])   # bàn không có trợ lý (máy chưa có Claude Code) thì theo số bản Bàn Việc tự kể
    if not ban or not 0 < max(ban) < phat_hanh['phien_ban']:
        return False
    # bàn tự kể là chưa thấy thư mục Chung (thay là False), hay đang dưới mức tối thiểu (B78), thì khỏi chờ đường chính
    return thay is False or max(ban) < phat_hanh.get('toi_thieu', 0) or now - phat_hanh['luc'] >= CHO_TU_CAP_NHAT


def dat_ban_moi(kho, nguoi, thu_muc, phat_hanh):
    """Đặt bản Bàn Việc đang phát hành vào hộp thư của một bàn (_hop-thu\\cap-nhat). Đã có đúng bản đó thì không làm gì. Trả về True khi vừa đặt.
    Phiếu được gỡ trước và ghi sau cùng, để Bàn Việc không bao giờ nhận một file exe về dở."""
    d = os.path.join(kho, 'Nhan-vien', nguoi, TEN, CAP_NHAT)
    phieu, dich = os.path.join(d, 'phien-ban.json'), os.path.join(d, 'Tram.exe')
    try:
        with open(phieu, encoding='utf-8') as f:
            if str(json.load(f).get('sha256', '')).lower() == phat_hanh['sha256'] and os.path.getsize(dich) == phat_hanh['size']:
                return False
    except (OSError, ValueError, AttributeError):
        pass
    os.makedirs(d, exist_ok=True)
    try:
        os.remove(phieu)
    except OSError:
        pass
    gat.chep(os.path.join(thu_muc, 'Tram.exe'), dich)
    gat.ghi_json(phieu, {'sha256': phat_hanh['sha256'], 'size': phat_hanh['size'], 'luc': phat_hanh['luc'], 'phien_ban': phat_hanh['phien_ban'],
                         'toi_thieu': phat_hanh.get('toi_thieu', 0), 'thay_doi': phat_hanh.get('thay_doi') or {}}, ma_hoa='utf-8', xuong_dong='\n', ensure_ascii=False)
    return True


def phieu_cap_nhat(kho, nguoi):
    """Bản đang nằm trong _hop-thu\\cap-nhat của một bàn: {'phien_ban', 'sha256'} theo phiếu (≤ 8000 byte), hay None."""
    try:
        with open(os.path.join(kho, 'Nhan-vien', nguoi, TEN, CAP_NHAT, 'phien-ban.json'), 'rb') as f:
            b = f.read(8001)
        j = json.loads(b.decode('utf-8-sig')) if len(b) <= 8000 else None
        so, bam = j.get('phien_ban'), str(j.get('sha256', '')).lower()
        return {'phien_ban': so, 'sha256': bam} if type(so) is int and so > 0 and len(bam) == 64 else None
    except (OSError, ValueError, AttributeError, RecursionError):
        return None


def bam_cap_nhat(kho, nguoi):
    """SHA-256 của Tram.exe vừa đặt trong _hop-thu\\cap-nhat của một bàn (B26: xác minh bản đặt cho bàn thử, CHK009), hay None."""
    try:
        h = hashlib.sha256()
        with open(os.path.join(kho, 'Nhan-vien', nguoi, TEN, CAP_NHAT, 'Tram.exe'), 'rb') as f:
            for k in iter(lambda: f.read(1 << 20), b''):
                h.update(k)
        return h.hexdigest()
    except OSError:
        return None


def doc(kho, nguoi, now):
    """Trả về các Claude đang báo về, danh sách việc và số đếm theo trạng thái của một người."""
    nha = os.path.join(kho, 'Nhan-vien', nguoi)
    base = os.path.join(nha, TEN)
    viec = []
    for thu_muc, trang_thai in [(os.path.join(b, k), v) for b in (TEN,) + TEN_CU for k, v in mien.THU_MUC.items()]:
        goc = os.path.join(nha, thu_muc)
        for root, _, files in os.walk(goc):
            for f in sorted(files):
                if not f.lower().endswith('.md') or len(viec) >= TOI_DA_VIEC:
                    continue
                p = os.path.join(root, f)
                try:
                    mt = os.path.getmtime(p)
                    with open(p, encoding='utf-8-sig', errors='replace') as fh:
                        text = fh.read(TOI_DA_FILE)
                except OSError:
                    continue
                t = mien.doc_viec(f, text)
                rel = os.path.relpath(root, goc)
                t.update(staff=nguoi, state=trang_thai, updated=mt,
                         agent=rel.split(os.sep)[0][:30] if trang_thai != mien.CHO and rel != '.' else '')
                if t['created'] is None:
                    t['created'] = mt
                viec.append(t)
    rut = da_huy(kho, nguoi)
    if rut:
        viec = [t for t in viec if not (t['state'] == mien.CHO and t['id'] in rut)]   # việc đã rút lại không còn là việc chờ
    cho = [t for t in viec if t['state'] == mien.CHO]
    lam = [t for t in viec if t['state'] == mien.DANG_LAM]
    xong = sorted((t for t in viec if t['state'] == mien.XONG), key=lambda t: t['updated'], reverse=True)
    try:
        mn_luc = os.path.getmtime(os.path.join(base, 'may-nay.json'))     # Bàn Việc ở bàn này kể lần cuối lúc nào, kể cả khi đã cũ
    except OSError:
        mn_luc = 0
    j7, mt7 = _doc_may_nay(base, now, toi_da=QUAY_VE_TOI_DA)                    # một lần mở cho cả ba: quay_ve đọc tới 7 ngày, phần còn lại chỉ khi còn mới
    j, mt = (j7, mt7) if mien.loi_ke_con_moi(mt7, now) else (None, 0)       # may_nay và claude_loc lọc từ cùng một lần đọc, claude_luc là mốc của lần mở đó
    return {'agents': _claude(base, now), 'may_nay': _loc_may_nay(j, mt), 'claude_loc': mien.loc_claude(j), 'claude_luc': mt, 'may_nay_luc': mn_luc,
            'quay_ve': mien.loc_quay_ve(j7), 'tasks': sorted(cho + lam, key=lambda t: t['created']) + xong[:GIU_XONG],
            'inbox': len(cho), 'doing': len(lam), 'done': len(xong),
            'inbox_old': min((t['updated'] for t in cho), default=None),
            'doing_old': min((t['updated'] for t in lam), default=None)}


def dat_viec(kho, nguoi, text, now_dt, can=''):
    """Trung tâm giao một việc: tạo đúng một file mới trong viec-moi. Đây là thao tác ghi duy nhất vào thư mục nhân viên."""
    base = os.path.join(kho, 'Nhan-vien', nguoi, TEN)
    for sub in ('viec-moi', 'dang-lam', 'viec-xong', 'trang-thai'):
        os.makedirs(os.path.join(base, sub), exist_ok=True)
    ma = mien.ma_viec(now_dt, text)
    p = os.path.join(base, 'viec-moi', ma + '.md')
    gat.tao_moi(p, mien.soan_viec(ma, nguoi, text, now_dt, can=can), ma_hoa='utf-8', xuong_dong='\n')   # không bao giờ ghi đè file đã có
    return ma


def tim_viec(kho, nguoi, ma):
    """Tìm một việc theo mã trong hộp thư của một người: viec-moi, dang-lam/<trạm>, viec-xong/<trạm>.

    Trả về dict của mien.doc_viec kèm 'state' và 'ket_qua' đầy đủ hơn (tới TOI_DA_FILE byte), hoặc None nếu không thấy."""
    if not ma or not re.match(r'^[0-9A-Za-z\-]{6,60}$', ma):
        return None
    nha = os.path.join(kho, 'Nhan-vien', nguoi, TEN)
    ten = ma + '.md'
    for k, trang_thai in mien.THU_MUC.items():
        goc = os.path.join(nha, k)
        cho = [goc] + ([os.path.join(goc, d) for d in sorted(os.listdir(goc)) if os.path.isdir(os.path.join(goc, d))] if os.path.isdir(goc) else [])
        for d in cho:
            p = os.path.join(d, ten)
            if not os.path.isfile(p):
                continue
            try:
                with open(p, encoding='utf-8-sig', errors='replace') as fh:
                    text = fh.read(TOI_DA_FILE)
            except OSError:
                continue
            t = mien.doc_viec(ten, text)
            m = mien._KET_QUA.search(text)
            t.update(state=trang_thai, ket_qua=text[m.end():].strip()[:4000] if m else '', agent=os.path.basename(d) if d != goc else '')
            return t
    return None
