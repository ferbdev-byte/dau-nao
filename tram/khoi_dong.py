# -*- coding: utf-8 -*-
"""Lối vào của BanViec.exe: bấm đúp là chạy. Không cần gõ lệnh, không cần cài Python, bình thường không phải chọn gì.

Lần đầu chạy, Bàn Việc tự làm hết phần cài đặt:
1. Tìm Claude Code trên máy. Chưa có thì nói rõ cách cài rồi dừng.
2. Thư mục làm việc: máy cài bằng tệp cài dùng Ban-Viec trong thư mục riêng (B43: không còn đồng bộ); chép tay thì chọn. Thư mục Chung\\Claude nếu có.
3. Từ chối chạy trên máy chủ: thư mục kho của máy chủ chỉ để nhận file, Bàn Việc phải chạy trên máy làm việc.
4. Hỏi một câu có cho Bàn Việc tự chạy khi bật máy không (máy cài bằng tệp cài thì tự chạy luôn, không hỏi).
Lựa chọn lưu vào tram.json cạnh BanViec.exe; những lần sau chạy thẳng. Muốn cài lại thì xoá tram.json.

Nhiều tác nhân trên một máy: sửa danh sách "tac_nhan" trong tram.json, ví dụ
    "tac_nhan": [{"ten": "claude-1", "vai": "bao-gia"}, {"ten": "claude-2", "vai": "hop-dong"}, {"ten": "claude-3"}]
Mỗi tác nhân một tên riêng (claude-1 đến claude-5). Tác nhân có vai chỉ nhận việc của vai đó và chỉ làm theo kỹ năng của vai;
tác nhân không ghi vai nhận việc chung. Lúc vào ca, Bàn Việc nạp vai và kỹ năng; thiếu gì thì tác nhân đó không chạy và Bàn Việc nói rõ lý do.
Gõ lệnh như tram.py vẫn được: BanViec.exe "C:\\BaoLongScrap" --mot-lan
"""
import hashlib
import json
import os
import shutil
import subprocess
import re
import sys
import threading
import time


import drive_ban
import ghi_an_toan as gat
import giao_dien
import giao_viec
import giu_tam
import gop_y
import theo_doi
import tin_nhan
import video_dau
import xin_tai_lieu
import hop as htv
import khay
import hop_gui
import kenh
import lo_claude
import lo_drive
import luat_ky_nang
import mot_tien_trinh
import suc_khoe
import ngoai
import may_cai
import noi_xa
import tram

GOC = os.path.dirname(sys.executable if getattr(sys, 'frozen', False) else os.path.abspath(__file__))
_GOC_MA = GOC
TEN_EXE = os.path.basename(sys.executable) if getattr(sys, 'frozen', False) else 'BanViec.exe'   # tên file đang chạy: BanViec.exe, hoặc Tram.exe ở máy cài từ trước khi đổi tên
TEN_MOI = os.path.splitext(TEN_EXE)[0] + '.moi.exe'
CAU_HINH = os.path.join(GOC, 'tram.json')
THU_MUC_MAC_DINH = os.path.join(os.environ.get('USERPROFILE') or os.path.expanduser('~'), 'Ban-Viec')   # B43: thư mục làm việc của máy cài bằng tệp cài
KHOI_DONG = os.path.join(os.environ.get('APPDATA', ''), 'Microsoft', 'Windows', 'Start Menu', 'Programs', 'Startup', 'Tram Bao Long Scrap.cmd')
CHO_MO = 'Đang mở Bàn Việc, chờ vài giây.\nKhông cần bấm lại.'
LOI_CHO_LAU = 'Bàn Việc đang mở ở chế độ nền mà chưa xong. Chờ một phút rồi bấm đúp lại.'
_CHO = {'w': None}      # cửa sổ chờ của lần mở này (B28): đóng trước mọi cửa sổ kế


def dong_cho():
    w, _CHO['w'] = _CHO['w'], None
    if w:
        w.dong()


def _tk():
    dong_cho()
    try:
        import tkinter
        from tkinter import filedialog, messagebox
        r = tkinter.Tk()
        r.withdraw()
        r.attributes('-topmost', True)
        return r, filedialog, messagebox
    except Exception:
        return None, None, None


CHON_LOI = 'Chưa mở được cửa sổ chọn thư mục. Mở lại Bàn Việc bằng lối tắt trên Desktop; vẫn vậy thì báo người điều hành.'


def bao(chu):
    """Hộp báo tự vẽ (B24 M27, tram/hop.py)."""
    dong_cho()
    return htv.bao(chu)


def hoi_co(chu):
    """Hộp hỏi Có/Không tự vẽ (B24 M28); Tk hỏng thì là Không (hộp sau ghi rõ)."""
    dong_cho()
    return htv.hoi(chu)


def chon_thu_muc(tieu_de):
    """Hộp chọn thư mục chuẩn của Windows. Tk hỏng thì báo bằng hộp tự vẽ rồi trả rỗng: BanViec.exe không có dòng lệnh để hỏi."""
    r, fd, _ = _tk()
    if not r:
        bao(CHON_LOI)
        return ''
    d = fd.askdirectory(title=tieu_de, mustexist=True, parent=r)
    r.destroy()
    return os.path.normpath(d) if d else ''


def chon_mot(tieu_de, ds, dang_dung=''):
    """Chọn một trong vài thư mục bằng cửa sổ tự vẽ (B24 M29): chỉ các thư mục cho sẵn (P13); dang_dung là thư mục đã lưu (dòng
    "đang dùng"). Tk hỏng thì báo rồi dừng, không ghi cấu hình."""
    dong_cho()
    i = htv.chon(tieu_de, ds, dang_dung)
    if i is None and htv.vua_hong():
        bao(CHON_LOI)
    return '' if i is None else ds[i]



def chung_gan(thu_muc):
    """Thư mục Chung\\Claude nằm cạnh thư mục làm việc, nếu có.
    Chỉ nhận thư mục có dấu của máy chủ: bản trạng thái, hoặc thư mục tram, vai, ky-nang."""
    def la_chung(p):
        return os.path.isdir(p) and any(os.path.exists(os.path.join(p, x)) for x in ('trang-thai.json', 'tram', 'vai', 'ky-nang'))
    cha = os.path.dirname(os.path.normpath(thu_muc or ''))
    for goc in (cha, os.path.dirname(cha)):
        try:
            ten_ds = sorted(os.listdir(goc)) if goc else []
        except OSError:
            continue
        for t in ten_ds:
            if t.lower().startswith('chung'):
                for p in (os.path.join(goc, t, 'Claude'), os.path.join(goc, t)):
                    if la_chung(p):
                        return p
    return ''


_NHA = {'luc': 0.0, 'ds': []}


def chung_trong_nha():
    """Thư mục Chung\\Claude nằm trong thư mục riêng của người dùng máy này , tìm sâu hai tầng.
    Chỉ tìm trong thư mục riêng: đó là nơi chỉ người dùng này ghi được, nên một thư mục giả tên Chung ở chỗ khác trên ổ không lừa được Bàn Việc.
    Kết quả được nhớ năm phút, để lúc chưa thấy máy chủ Bàn Việc không quét ổ liên tục."""
    if time.time() - _NHA['luc'] < 300:
        return list(_NHA['ds'])
    def con(goc):
        try:
            return sorted(t for t in os.listdir(goc) if os.path.isdir(os.path.join(goc, t)))
        except OSError:
            return []
    nha, ra = os.path.expanduser('~'), []
    for goc in [nha] + [os.path.join(nha, t) for t in con(nha) if not t.startswith('.') and t.lower() != 'appdata'][:80]:
        for t in con(goc):
            if t.lower().startswith('chung'):
                for p in (os.path.join(goc, t, 'Claude'), os.path.join(goc, t)):
                    if os.path.isfile(os.path.join(p, 'trang-thai.json')) and p not in ra:
                        ra.append(p)
                        break
    _NHA.update(luc=time.time(), ds=ra[:6])
    return list(_NHA['ds'])


def nhan_chung(duong):
    """Người dùng tự chỉ chỗ thư mục Chung (dán đường dẫn). Trả về thư mục Chung\\Claude dùng được; ném ValueError kèm câu nói khi không phải."""
    s = str(duong or '').strip().strip('"').strip()
    p = os.path.normpath(os.path.expandvars(os.path.expanduser(s))) if s else ''
    if not p or not os.path.isabs(p) or not os.path.isdir(p):
        raise ValueError('Không thấy thư mục đó trên máy này. Nhờ người điều hành chỉ đúng đường dẫn thư mục Chung.')
    for q in (os.path.join(p, 'Claude'), p, os.path.join(p, 'Chung', 'Claude')):
        if os.path.isfile(os.path.join(q, 'trang-thai.json')):
            return q
    raise ValueError('Thư mục đó không phải thư mục Chung của công ty. Nhờ người điều hành chỉ đúng đường dẫn.')


def may_nay_gon(d):
    """Bản của d để ghi may-nay.json dưới 7500 byte UTF-8: rút phần chẩn đoán theo thứ tự nha, st.goc, st.thu_muc, canh, st
    (contracts/may-nay-claude.md mục 1). Không sửa d."""
    g = dict(d)
    if isinstance(g.get('st'), dict):
        g['st'] = dict(g['st'])
    for k in (('nha',), ('st', 'goc'), ('st', 'thu_muc'), ('canh',), ('st',)):
        if len(json.dumps(dict(g, v=1, luc=int(time.time())), ensure_ascii=False).encode('utf-8')) <= 7500:
            break
        (g.get('st') if len(k) == 2 and isinstance(g.get('st'), dict) else g if len(k) == 1 else {}).pop(k[-1], None)
    return g


def ghi_may_nay(thu_muc, d, truoc=None):
    """Kể tình trạng của máy này về máy chủ: một file nhỏ trong hộp thư (kênh tin nhắn hệ thống, B43). Người điều hành nhờ đó biết Bàn Việc ở bàn này chưa thấy thư mục Chung
    mà không phải tới tận máy. Chỉ ghi khi nội dung đổi hoặc đã quá mười phút. Trả về (nội dung, lúc ghi) để lượt sau so."""
    now = time.time()
    if truoc and truoc[0] == d and now - truoc[1] < 600:
        return truoc
    p = os.path.join(thu_muc, tram.HOP_THU, 'may-nay.json')
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        gat.ghi_json(p, dict(d, v=1, luc=int(now)), ma_hoa='utf-8', xuong_dong='\n', ensure_ascii=False)
    except OSError:
        return truoc
    return d, now


def _tuoi_chung(p):
    """Bản trạng thái máy chủ trong một thư mục Chung\\Claude đã cũ bao nhiêu giây; không có thì None."""
    try:
        return max(0.0, time.time() - os.path.getmtime(os.path.join(p, 'trang-thai.json'))) if p else None
    except OSError:
        return None


def tim_chung(thu_muc, dang_co=''):
    """Thư mục Chung\\Claude dùng được nhất lúc này: trong các chỗ tìm thấy (cấu hình đang ghi, cạnh thư mục làm việc, thư mục riêng), lấy chỗ có bản
    trạng thái máy chủ mới nhất."""
    ung = []
    for p in (dang_co, chung_gan(thu_muc)) + tuple(chung_trong_nha()):
        if p and os.path.isdir(p) and p not in ung:
            ung.append(p)
    if not ung:
        return ''
    return min(ung, key=lambda p: (_tuoi_chung(p) is None, _tuoi_chung(p) or 0, ung.index(p)))


_SK = {}          # suc_khoe nhớ giữa các lần kiểm


def bat_lo_drive(thu_muc, vong=True, **k):
    """Bản 63: dựng luồng tự lo Google Drive cho bàn này (lo_drive.LoDrive), đặt vào giao_dien.S['lo_drive'] và chạy vòng nền mỗi giây:
    lượt kiểm chỉ đọc 5 phút một lần (mười giây một lần sau khi người dùng bấm nút), tự bắt đầu khi có phiên hợp lệ và khoá thu_muc_drive vừa về."""
    ld = lo_drive.LoDrive(thu_muc, phien=giao_dien.phien_hop_le, ghi=lambda s: giao_dien.ghi('tram', s),
                          tai_khoan=lambda: giao_dien.khoa.doc(thu_muc), **k)     # bàn kế toán (theo tài khoản trên máy): luồng không làm gì
    giao_dien.S['lo_drive'] = ld
    if vong:
        threading.Thread(target=ld.vong, args=(giao_dien.phien_hop_le,), daemon=True).start()
        threading.Thread(target=giao_dien.vong_cho, args=(ld, giao_dien.phien_hop_le), daemon=True).start()     # B68 phần 2: file giữ trên máy chờ Drive
    return ld


def gop_van_de(vd):
    """Gộp mã vấn đề của luồng tự lo Drive vào danh sách của lượt tự kiểm mỗi phút (cùng dạng ma, text, lam, so của suc_khoe)."""
    ld = giao_dien.S.get('lo_drive')
    try:
        vd = list(vd) + (ld.van_de() if ld else [])
    except Exception:
        vd = list(vd)
    lk = giao_dien.S.get('luat_ky_nang')            # B46 phần B: tệp luật công ty bị sửa
    try:
        ma = lk.van_de() if lk else []
    except Exception:
        ma = []
    return vd + [{'ma': m, 'text': suc_khoe.LOI[m][0], 'lam': suc_khoe.LOI[m][1], 'so': 1, 'ten': []} for m in ma if m in suc_khoe.LOI]


def bat_luat_ky_nang(thu_muc, dat, vong=True, **k):
    """B46 phần B: luật và kỹ năng công ty từ máy chủ. Mỗi phút kiểm tệp luật được quản lý (bị sửa thì ghi lại); khi đủ Chuẩn bị máy
    (giao_dien.chuan_bi với phiên đang mở) thì 15 phút đồng bộ một lần rồi gọi dat() để khối quy tắc và .claude/skills theo bản mới."""
    lk = luat_ky_nang.LuatKyNang(thu_muc, ghi=lambda s: giao_dien.ghi('tram', s), **k)
    giao_dien.S['luat_ky_nang'] = lk
    tram.CONG_TY = lk
    if vong:
        threading.Thread(target=vong_luat_ky_nang, args=(lk, dat), daemon=True).start()
    return lk


def vong_luat_ky_nang(lk, dat, gio=time.time, mot_lan=False):
    lan_sau = 0
    while True:
        try:
            doi = lk.ap()
            lk.day_de_xuat()                      # B78: mục còn chờ gửi của một lần thả nhiều kỹ năng (Bàn Việc vừa chạy lại)
            if lk.nhan_hop():                     # B78: đi hộp thư: máy chủ vừa đẩy bộ mới thì đồng bộ ngay, không chờ 15 phút
                lan_sau = 0
            if gio() >= lan_sau and giao_dien.chuan_bi(giao_dien.phien_hop_le())['du']:
                lan_sau = gio() + luat_ky_nang.DONG_BO
                doi = lk.dong_bo() or doi
            if doi:
                dat()
        except Exception:
            pass
        if mot_lan:
            return
        cho_tra(lk, gio() + 60, gio)


def cho_tra(lk, het, gio=time.time):
    """B86: chờ tới lượt kế (het). Còn phiếu chờ trả lời (đi hộp thư) thì xem kn-ds.json mỗi NHIP_HOP giây, đọc khi tệp đổi; vừa ghi phiếu
    (lk.thuc) thì thức ngay. Trước đây chờ cả phút: một kỹ năng gửi qua hộp thư phải đợi tới một phút mới thấy công ty trả lời."""
    dau = None
    while gio() < het:
        lk.thuc.wait(luat_ky_nang.NHIP_HOP if lk.con_cho() else max(0.0, het - gio()))
        lk.thuc.clear()
        d = lk.con_cho()
        if d and d != dau:
            dau = d
            try:
                if lk.nhan_hop():                 # máy chủ vừa đẩy bộ mới: về vòng chính đồng bộ ngay
                    return
            except Exception:
                pass


def mo_lai():
    """Lời khi người dùng thôi chờ lúc cài lần đầu: Bàn Việc chưa chạy, mở lại bằng cách nào."""
    cach = 'Bấm đúp lối tắt Bàn Việc trên Desktop' if may_cai.la_goc_cai(GOC) else 'Bấm đúp tệp chương trình Bàn Việc'
    return 'Bàn Việc chưa chạy vì chưa cài xong.\n\n%s để mở lại và làm tiếp. Vẫn kẹt thì nhắn người điều hành.' % cach


def cai_tu_chay(duong=None):
    """Lối tự chạy lúc đăng nhập (contracts/tep-lenh-thay-ban.md mục 3): còn tệp lượt thì mở người canh từ bản trước, không thì Bàn Việc như cũ.
    Dòng start đầu giữ đúng dạng cũ để ban_da_cai vẫn dò ra <exe>; các dòng /b không khớp mẫu dò. Tên cố định, thuần ascii, ghi một bước."""
    duong = duong or KHOI_DONG
    ten = _ten()
    # gốc cố định nằm trong hồ sơ người dùng (tên có thể có dấu): ghi biến %LOCALAPPDATA% để tệp vẫn thuần ascii, cmd tự mở rộng
    goc, exe = (r'%LOCALAPPDATA%\BanViec', '%LOCALAPPDATA%\\BanViec\\' + ten + '.exe') if may_cai.la_goc_cai(GOC) else (GOC, os.path.join(GOC, ten + '.exe'))
    du = ('@echo off\r\ncd /d "%s"\r\nif exist "%s" goto luot\r\nstart "BanViec" "%s" --nen\r\ngoto :eof\r\n:luot\r\n'
          'if exist "%s.truoc.exe" (start "BanViec" /b "%s.truoc.exe" --canh --nen) else (start "BanViec" /b "%s.exe" --nen)\r\n'
          % (goc, LUOT, exe, ten, ten, ten)).encode('ascii', 'replace')
    try:
        os.makedirs(os.path.dirname(duong), exist_ok=True)
        try:
            with open(duong, 'rb') as f:
                if f.read() == du:
                    return True
        except OSError:
            pass
        gat.ghi_de(duong, du)
        return True
    except OSError:
        return False


def la_may_chu():
    """Máy này là máy chủ (có kho mã của trung tâm): không làm Bàn Việc, không tự cài Claude Code."""
    return os.path.isdir(r'C:\Kho\_DAU-NAO')


def bat_lo_claude():
    """Bật luồng tự lo Claude Code ngay khi chắc chỉ có một Bàn Việc trực (R3): tìm, cài khi máy chưa có, kiểm đăng nhập.
    Chạy ở luồng riêng: lượt cài lỗi hay treo không làm Bàn Việc thoát hay chậm khởi động. Máy chủ thì không bật (C9)."""
    if la_may_chu():
        return None
    try:
        lo = lo_claude.LoClaude(ghi=lambda s: giao_dien.ghi('tram', s))
        lo.bat_dau()
    except Exception as e:
        print('Không bật được phần tự lo Claude Code: %s' % e, flush=True)
        return None
    giao_dien.S['lo_claude'] = lo
    return lo


def cai_dat():
    """Lần chạy đầu: tự tìm mọi thứ, chỉ hỏi khi không tự quyết được."""
    if la_may_chu():
        bao('Đây là máy chủ, không phải máy làm việc.\n\nChép Bàn Việc sang máy làm việc của nhân viên rồi mở nó ở đó.')
        return None
    # B43: không còn đồng bộ, không ghép máy. Cài bằng tệp cài: thư mục làm việc cố định trong thư mục riêng; chép tay: người dùng chọn
    if may_cai.la_goc_cai(GOC):
        tm = THU_MUC_MAC_DINH
        try:
            os.makedirs(tm, exist_ok=True)
        except OSError:
            tm = ''
    else:
        tm = chon_thu_muc('Chọn thư mục làm việc của bạn')
    if not tm or not os.path.isdir(tm):
        return None
    c = {'thu_muc': tm, 'chung': chung_gan(tm), 'tac_nhan': [{'ten': 'claude-1'}]}
    co_dinh = may_cai.la_goc_cai(GOC)      # cài bằng tệp cài: tự chạy khi bật máy, không hỏi
    c['tu_chay'] = (co_dinh or hoi_co('Cho Bàn Việc tự chạy mỗi khi bật máy?\n\nNên chọn Có: như vậy việc người điều hành giao luôn có người nhận.')) and cai_tu_chay()
    luu = False
    try:
        gat.ghi_json(CAU_HINH, c, bak=True, ma_hoa='utf-8', ensure_ascii=False, indent=1)
        luu = (doc_cau_hinh() or {}).get('thu_muc') == tm          # B28 FR-008: chỉ báo xong khi đọc lại được đúng cái vừa ghi
    except OSError:
        pass
    if not luu:
        bao(('Bàn Việc chưa lưu được cài đặt vào máy này (ổ đầy, hay không có quyền ghi cạnh tệp chương trình Bàn Việc), nên lần mở sau sẽ hỏi lại.\n\n'
             'Lần này Bàn Việc vẫn chạy với thư mục làm việc: %s') % tm)
        return c
    bao('Đã cài xong Bàn Việc.\n\nThư mục làm việc: %s%s%s\n\nBàn Việc chạy ngầm, đóng cửa sổ của nó Bàn Việc vẫn trực. %s để mở lại cửa sổ; muốn Bàn Việc nghỉ thì bấm Thoát Bàn Việc (thẻ Máy này, hay bấm phải biểu tượng Bàn Việc cạnh đồng hồ).' % (
        tm, ('\nKỹ năng chung: ' + c['chung']) if c['chung'] else '',
        '\nTự chạy khi bật máy: có' if c['tu_chay'] else '\nTự chạy khi bật máy: chưa bật. Muốn bật thì nhờ người điều hành.',
        'Bấm đúp lối tắt Bàn Việc trên Desktop' if co_dinh else 'Bấm đúp tệp chương trình Bàn Việc'))
    return c


# ---------- Thông báo ở khay (B24 FR-030, research R-03, data-model "Thông báo khay") ----------
# Quy tắc thuần: không đụng đĩa. Nguồn là chính dữ liệu đã đọc cho trang (gop_y.xem, ngăn viec-xong của giao_dien._viec).
_KHAY = {}          # sổ của vòng thông báo khay trong tiến trình này
KHAY_GOM = 60       # giây: các sự việc trong một phút gộp thành một thông báo


def su_viec_khay(gy, xong, tin=None):
    """Ảnh chụp sự việc khay biết được: {khoá: (loại, tên việc ≤ 60 ký tự, màn)}. Chỉ loại và tên việc, không nội dung giấy tờ hay lời đáp.
    tin: tin_nhan.tom() (B73): tin nhắn mới nhất chưa đọc thành một sự việc mang tên người gửi, không có chữ của tin."""
    d = {}
    moi = (tin or {}).get('moi')
    if moi:
        d['tn:%s' % moi['so']] = ('tin_nhan', str(moi['tu'])[:60], 'tin-nhan')
    for g in (gy or {}).get('ds') or []:
        if isinstance(g, dict) and g.get('tra'):
            d['gy:%s' % g.get('ma')] = ('gop_y_dap', '', 'may-nay')
    for v in xong or []:
        if isinstance(v, dict):
            loai = 'viec_tra_lai' if str(v.get('ket_qua') or '').startswith(('Không làm', 'Chưa làm')) else 'viec_xong'   # ngoài vai, hay Claude làm hỏng (tram.py)
            d['vx:%s:%s' % (v.get('luc'), v.get('ten'))] = (loai, str(v.get('ten') or '')[:60], 'viec-giao')
    return d


def chu_khay(ds):
    """(tiêu đề, lời, màn) của một thông báo gộp từ các sự việc ds [(loại, tên, màn)]."""
    if len(ds) == 1:
        loai, ten, man = ds[0]
        if loai == 'gop_y_dap':
            return ('Người điều hành đã trả lời góp ý', 'Mở mục Góp ý ở Máy này để đọc lời đáp.', man)
        if loai == 'tin_nhan':
            return ('%s vừa nhắn tin cho bạn' % ten, 'Mở Bàn Việc để đọc tin nhắn.', man)
        return ('Việc bị trả lại' if loai == 'viec_tra_lai' else 'Việc được giao đã xong', ten, man)
    if all(l == 'tin_nhan' for l, _, _ in ds):
        return ('Bạn có %d tin nhắn mới' % len(ds), 'Từ %s. Mở Bàn Việc để đọc tin nhắn.' % ', '.join(dict.fromkeys(t for _, t, _ in ds)), 'tin-nhan')
    ten = next((t for l, t, _ in ds if t and l != 'tin_nhan'), '')
    man = 'may-nay' if all(l == 'gop_y_dap' for l, _, _ in ds) else 'viec-giao'
    return ('Bàn Việc có %d tin mới' % len(ds),
            '%s và %d việc khác' % (ten, len(ds) - 1) if ten else 'Mở mục Góp ý ở Máy này để đọc lời đáp.', man)


def vong_khay(st, nay, luc, tien_canh):
    """Một nhịp của vòng thông báo. st: sổ của vòng (giữ giữa các nhịp); nay: su_viec_khay lúc này; tien_canh: cửa sổ Bàn Việc đang ở tiền cảnh.
    Lần đầu chỉ ghi nhận. Sự việc mới chờ gộp tới KHAY_GOM giây rồi thành một thông báo (tiêu đề, lời, màn); tới giờ mà cửa sổ ở tiền cảnh thì
    bỏ (trang đã có chuông)."""
    truoc, st['truoc'] = st.get('truoc'), nay
    if truoc is None:
        return None
    cho = st.setdefault('cho', [])
    cho += [(luc, v) for k, v in nay.items() if k not in truoc]
    if not cho or luc - cho[0][0] < KHAY_GOM:
        return None
    st['cho'] = []
    return None if tien_canh else chu_khay([v for _, v in cho])


def khay_tt(thu_muc):
    """B54: trạng thái của biểu tượng khay lúc này. Kết nối: theo kênh mạng nội bộ; kênh chưa nối lần nào thì theo tuổi bản trạng thái của
    máy chủ (dưới 5 phút), như thanh trên của trang. Việc: số phiếu trong hai ngăn hộp thư, chỉ đếm, không mở phiếu."""
    noi = kenh.KT['noi']
    if not noi and not kenh.KT['luc']:
        tuoi = giao_dien.xem_may_chu()[1]
        noi = tuoi is not None and tuoi <= 300
    hop = os.path.join(thu_muc, tram.HOP_THU)
    return khay.trang_thai(noi, *(giao_dien._viec(os.path.join(hop, ngan), '', 0)[0] for ngan in ('dang-lam', 'viec-moi')))


def _tien_canh():
    """Cửa sổ Bàn Việc đang ở tiền cảnh (người dùng đang nhìn nó)."""
    h = giao_dien.tim_cua_so()
    if not h or os.name != 'nt':
        return False
    import ctypes
    return ctypes.windll.user32.GetForegroundWindow() == h


# ---------- Đọc các tệp B27 (canh.song, luot-*.json, da-len.json, so-ban.json) ----------
# Ghi đi qua ghi_an_toan (gat) như mọi tệp khác của Bàn Việc. Đọc thì không qua gat.doc_json: người canh đọc canh.song mỗi giây,
# tệp hỏng chỉ là "không có" chứ không cần chép bản hỏng ra hay lấy .bak thay bản chính.
def _doc_json(p, kiem=None, bak=False):
    """Đọc một tệp JSON; hỏng hay sai dạng (kiem) thì None, hay lấy <p>.bak khi bak."""
    for q in (p, p + '.bak') if bak else (p,):
        try:
            with open(q, encoding='utf-8') as f:
                j = json.load(f)
        except (OSError, ValueError):
            continue
        if kiem is None or kiem(j):
            return j
    return None


# ---------- Sổ bản cạnh BanViec.exe (data-model mục 5): bản đã hỏng, hết lượt, lượt mồ côi, lần quay về gần nhất ----------
SO_BAN = 'so-ban.json'
SO_TOI_DA = 20


def doc_so_ban():
    """Sổ bản, chỉ các khoá đã biết đúng kiểu. Sổ hỏng thì lấy .bak; không có thì sổ rỗng."""
    j = _doc_json(os.path.join(GOC, SO_BAN), kiem=lambda j: isinstance(j, dict), bak=True) or {}
    s = {'hong': [], 'het_luot': [], 'mo_coi': [], 'quay_ve': None}
    for k in ('hong', 'het_luot', 'mo_coi'):
        for x in (j.get(k) if isinstance(j.get(k), list) else [])[-SO_TOI_DA:]:
            if isinstance(x, dict) and _la_bam(x.get('bam')) and _la_so(x.get('ban')) and _la_so(x.get('luc')) and (k != 'mo_coi' or _la_so(x.get('lan'))):
                s[k].append({t: x[t] for t in ('bam', 'ban', 'lan', 'luc') if t in x and (k == 'mo_coi' or t != 'lan')})
    q = j.get('quay_ve')
    if isinstance(q, dict) and all(_la_so(q.get(t)) for t in ('tu', 've', 'luc')) and q['tu'] > q['ve']:
        s['quay_ve'] = {t: q[t] for t in ('tu', 've', 'luc')}
    return s


def _ghi_so_ban(s):
    try:
        gat.ghi_json(os.path.join(GOC, SO_BAN), dict(s, v=1), bak=True, ma_hoa='utf-8', ensure_ascii=False)
    except OSError as e:
        ghi_tram_log('so-ban: không ghi được (%s)' % e)


def nho_ban(loai, bam, ban, quay_ve=None):
    """Ghi một mã băm vào 'hong' hay 'het_luot' (mỗi danh sách tối đa 20 mục, đầy thì bỏ mục cũ nhất); quay_ve: lần quay về vừa xong."""
    s = doc_so_ban()
    s[loai] = ([x for x in s[loai] if x['bam'] != bam] + [{'bam': bam, 'ban': ban, 'luc': int(time.time())}])[-SO_TOI_DA:]
    if quay_ve:
        s['quay_ve'] = dict(quay_ve)
    _ghi_so_ban(s)


def quay_ve_hien():
    """quay_ve cho may-nay.json (data-model mục 7): chỉ khi lần quay về gần nhất về đúng bản đang chạy; khác thì bỏ khỏi sổ (D2)."""
    s = doc_so_ban()
    q = s['quay_ve']
    if q and q['ve'] != tram.PHIEN_BAN:
        s['quay_ve'] = None
        _ghi_so_ban(s)
        return None
    return q


def dem_mo_coi(bam, ban):
    """Một lần bỏ lượt mồ côi hay người canh không báo sống (FR-031). Đủ 2 lần cùng mã băm thì thôi hẳn bản đó (het_luot). Trả số lần."""
    s = doc_so_ban()
    lan = next((x['lan'] for x in s['mo_coi'] if x['bam'] == bam), 0) + 1
    s['mo_coi'] = [x for x in s['mo_coi'] if x['bam'] != bam]
    if lan >= 2:
        s['het_luot'] = ([x for x in s['het_luot'] if x['bam'] != bam] + [{'bam': bam, 'ban': ban, 'luc': int(time.time())}])[-SO_TOI_DA:]
        ghi_tram_log('so-ban: bản %s (%s) hai lần không xong lượt thay, thôi bản đó trên máy này' % (ban, bam[:12]))
    else:
        s['mo_coi'] = (s['mo_coi'] + [{'bam': bam, 'ban': ban, 'lan': lan, 'luc': int(time.time())}])[-SO_TOI_DA:]
    _ghi_so_ban(s)
    return lan


def _bi_chan(bam):
    s = doc_so_ban()
    return any(x['bam'] == bam for x in s['hong'] + s['het_luot'])


# ---------- Bàn Việc tự cập nhật: máy chủ đặt bản mới vào Chung\Claude\tram, Bàn Việc tự thay mình khi thấy bản mới ----------
BAN_MOI = 'tram'   # thư mục con của Chung\Claude chứa bản mới và phien-ban.json
TEP_BAN_MOI = 'Tram.exe'   # bản mới trong thư mục đó giữ tên cũ, để máy cài từ trước khi đổi tên vẫn tìm thấy


def _bam(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


CAP_NHAT = 'cap-nhat'   # trong _hop-thu của thư mục làm việc: máy chủ đặt bản mới vào đây cho bàn chưa tự cập nhật được qua thư mục Chung


def _la_so(x):
    """Số nguyên dương thật (không phải True/False)."""
    return isinstance(x, int) and not isinstance(x, bool) and x > 0


def _la_bam(x):
    return isinstance(x, str) and re.fullmatch(r'[0-9a-f]{64}', x) is not None


def _phieu(d):
    """Phiếu phien-ban.json của một thư mục bản mới, đã kiểm kiểu (contracts/buoc-dung-va-phieu.md mục Phiếu): (số bản, mã băm, cỡ) hay None.
    Phiếu là dữ liệu: không lấy đường dẫn hay lệnh nào từ đó. Cả hai đường đều đòi số lớn hơn hẳn bản đang chạy."""
    try:
        with open(os.path.join(d, 'phien-ban.json'), encoding='utf-8') as f:
            j = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(j, dict):
        return None
    so, bam, co = j.get('phien_ban'), j.get('sha256'), j.get('size')
    if not (_la_so(so) and so > tram.PHIEN_BAN and isinstance(bam, str) and _la_bam(bam.lower()) and isinstance(co, int) and not isinstance(co, bool)):
        return None
    return so, bam.lower(), co


def _ban_trong(d):
    """Bản BanViec.exe trong một thư mục (Tram.exe kèm phien-ban.json): (đường dẫn, số bản), hoặc None. Chỉ nhận khi phiếu đúng kiểu, số bản lớn hơn hẳn
    bản đang chạy, file đã về trọn, đúng mã băm máy chủ ghi, và mã băm đó chưa bị máy này nhớ là hỏng hay hết lượt (so-ban.json)."""
    try:
        ph = _phieu(d)
        if not ph:
            return None
        so, bam, co = ph
        p = os.path.join(d, TEP_BAN_MOI)
        if os.path.getsize(p) != co or _bam_toi() == bam or _bi_chan(bam) or _bam(p) != bam:
            return None
        return p, so
    except (OSError, ValueError, TypeError, AttributeError, KeyError):
        return None


_TOI = {}


def _bam_toi():
    """Mã băm của file BanViec.exe đang chạy. File đang chạy không đổi được, nên chỉ băm một lần."""
    if _TOI.get('tep') != sys.executable:
        _TOI.update(tep=sys.executable, bam=_bam(sys.executable))
    return _TOI['bam']


def ban_da_cai():
    """Những BanViec.exe khác đã cài trên máy này (đang chạy, hoặc được đặt tự chạy lúc bật máy), không tính chính file này: [(đường dẫn, [số tiến trình])].
    Chỉ nhận chỗ có tram.json nằm cạnh: đó mới là một Bàn Việc đã cài."""
    toi, ra = os.path.normcase(os.path.normpath(sys.executable)), {}
    try:
        out = subprocess.run([lo_drive.duong_he_thong('powershell'), '-NoProfile', '-Command', "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-CimInstance Win32_Process -Filter \"Name='BanViec.exe' OR Name='Tram.exe'\" | "
                              "ForEach-Object { $_.ProcessId.ToString() + '|' + $_.ExecutablePath }"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             timeout=30, creationflags=0x08000000).stdout.decode('utf-8', 'replace')
    except Exception:
        out = ''
    for ln in out.splitlines():
        pid, _, p = ln.strip().partition('|')
        if pid.isdigit() and p and os.path.normcase(os.path.normpath(p)) != toi:
            ra.setdefault(os.path.normpath(p), []).append(int(pid))
    try:
        with open(KHOI_DONG, encoding='ascii', errors='replace') as f:
            m = re.search(r'start "[^"]*" "([^"]+)"', f.read(2000))
        p = m.group(1) if m else ''
        if p.upper().startswith('%LOCALAPPDATA%\\'):          # chỉ dạng cai_tu_chay ghi cho máy cài bằng tệp cài
            p = os.environ.get('LOCALAPPDATA', '') + p[len('%LOCALAPPDATA%'):]
        p = os.path.normpath(p) if p else ''
        if p and os.path.normcase(p) != toi:
            ra.setdefault(p, [])
    except OSError:
        pass
    return [(p, pid) for p, pid in ra.items() if os.path.isfile(p) and os.path.isfile(os.path.join(os.path.dirname(p), 'tram.json'))]


def tiep_quan(nen=False):
    """File này vừa được tải về và bấm chạy ở một chỗ khác chỗ đã cài (cạnh nó không có tram.json, mà máy đã có một Bàn Việc cài sẵn): dừng bản đã cài,
    chép chính mình đè lên nó, rồi chạy bản ở chỗ đã cài. Người dùng chỉ tải một file và bấm đúp; không phải tìm thư mục cũ, không phải cài lại.
    Trả về True khi đã chuyển giao xong (file này thoát)."""
    if not getattr(sys, 'frozen', False) or os.path.exists(CAU_HINH):
        return False
    try:
        ds = ban_da_cai()
        if not ds:
            return False
        dich, pid_ds = ds[0]
        if _bam(dich) != _bam_toi() and not da_len_hon(dich, tram.PHIEN_BAN):    # bản đã cài tự lên số lớn hơn: không chép đè, chỉ mở nó
            for pid in pid_ds:
                subprocess.run([os.path.join(lo_drive.thu_muc_he_thong(), 'taskkill.exe'), '/F', '/PID', str(pid)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20, creationflags=0x08000000)
            for _ in range(40):                 # bản cũ vừa dừng, Windows nhả file chậm vài giây
                tam = gat.ten_tam(dich)
                try:
                    shutil.copyfile(sys.executable, tam)
                    gat.thay_tam(tam, dich)
                    break
                except OSError:
                    gat.xoa_tam(tam)               # chép hỏng giữa chừng: không để mỗi lần thử một bản exe; xoá không được cũng thử tiếp
                    time.sleep(0.5)
            else:
                return False
        moi_truong = {k: v for k, v in os.environ.items() if not k.upper().startswith(('_MEI', '_PYI'))}
        moi_truong['PYINSTALLER_RESET_ENVIRONMENT'] = '1'
        subprocess.Popen([dich] + (['--nen'] if nen else []), cwd=os.path.dirname(dich), env=moi_truong, creationflags=0x08000000 | 0x00000008, close_fds=True)
        return True
    except Exception:
        return False


def ban_moi(chung, thu_muc=''):
    """Đường dẫn bản BanViec.exe mới hơn bản đang chạy, hoặc None. Hai nơi: thư mục Chung\\Claude\\tram (đường chính), và hộp thư của chính thư mục làm việc
    (máy chủ đặt bản mới vào đó khi thấy bàn này chạy bản cũ quá lâu, thường vì máy chưa thấy thư mục Chung). Có cả hai thì lấy bản số lớn hơn."""
    if not getattr(sys, 'frozen', False):
        return None
    # B137: thêm chỗ kênh bàn chép thư mục Chung về (cạnh thư mục làm việc, kenh.thu_muc_goc): máy có c['chung'] trỏ vào chỗ cũ (thư mục Syncthing bỏ dở) vẫn thấy bản mới
    kc = os.path.join(os.path.dirname(os.path.normpath(thu_muc)), 'Chung', 'Claude') if thu_muc else ''
    ung = [x for x in ((_ban_trong(os.path.join(chung, BAN_MOI)) if chung else None),
                       (_ban_trong(os.path.join(kc, BAN_MOI)) if kc and os.path.normcase(kc) != os.path.normcase(os.path.normpath(chung or '.')) else None),
                       (_ban_trong(os.path.join(thu_muc, tram.HOP_THU, CAP_NHAT)) if thu_muc else None)) if x]
    return max(ung, key=lambda x: x[1])[0] if ung else None


def ban_bat_buoc(p):
    """B78: phiếu nằm cạnh bản mới ở p ghi 'toi_thieu' lớn hơn bản đang chạy: bàn này phải lên ngay, không chờ cửa sổ rảnh."""
    try:
        with open(os.path.join(os.path.dirname(p), 'phien-ban.json'), encoding='utf-8') as f:
            tt = json.load(f).get('toi_thieu')
    except (OSError, ValueError, AttributeError, TypeError):
        return False
    return type(tt) is int and tt > tram.PHIEN_BAN


def ban_moi_gi(p):
    """Bản mới có gì so với bản đang chạy: những dòng trong phiếu nằm cạnh file cài mới. Không đọc được thì danh sách rỗng."""
    try:
        with open(os.path.join(os.path.dirname(p), 'phien-ban.json'), encoding='utf-8') as f:
            return tram.thay_doi_sach(json.load(f).get('thay_doi'), tram.PHIEN_BAN)
    except (OSError, ValueError, AttributeError, TypeError):
        return []


def ban_moi_so(p):
    """Số bản (nội bộ) của bản mới ở p theo phiếu nằm cạnh, để màn cập nhật ghi "Phiên bản mới: N" (B58); không lớn hơn bản đang chạy hay hỏng thì 0."""
    try:
        with open(os.path.join(os.path.dirname(p), 'phien-ban.json'), encoding='utf-8') as f:
            so = json.load(f).get('phien_ban')
    except (OSError, ValueError, AttributeError):
        return 0
    return so if type(so) is int and so > tram.PHIEN_BAN else 0


def dang_lam_viec(thu_muc):
    """Có trợ lý nào đang làm dở một việc không (việc .md trong dang-lam\\*). Đang làm thì chưa cập nhật, để không cắt ngang.
    None khi không đọc được dang-lam (bước dừng coi là chưa rảnh, hoãn); chưa có dang-lam là không việc."""
    d = os.path.join(thu_muc, tram.HOP_THU, 'dang-lam')
    try:
        ds = os.listdir(d)
    except FileNotFoundError:
        return False
    except OSError:
        return None
    for x in ds:
        try:
            if any(f.endswith('.md') for f in os.listdir(os.path.join(d, x))):
                return True
        except (FileNotFoundError, NotADirectoryError):   # tệp lẻ, hay thư mục của trợ lý vừa dọn
            continue
        except OSError:
            return None
    return False


def viec_dang_lam(thu_muc):
    """B83: tên việc trợ lý đang làm dở (tệp .md đầu tiên trong dang-lam\\*), để màn Đang cập nhật ghi "chờ việc X xong"; không có thì rỗng."""
    d = os.path.join(thu_muc, tram.HOP_THU, 'dang-lam')
    try:
        for x in sorted(os.listdir(d)):
            md = sorted(f for f in os.listdir(os.path.join(d, x)) if f.endswith('.md')) if os.path.isdir(os.path.join(d, x)) else []
            if md:
                return re.sub(r'[\x00-\x1f]+', ' ', md[0][:-3])[:80]
    except OSError:
        pass
    return ''


# ---------- B27: lượt thay bản có đường lui (contracts/tep-lenh-thay-ban.md; data-model mục 0-4) ----------
# Bản trước (<TEN>.truoc.exe) là người canh: đổi tệp, mở bản mới, chờ dấu "đã lên"; bản mới không lên trong 120 giây thì dừng đúng nó và đặt lại bản trước.
LUOT, LUOT_HONG, LUOT_HET, LUOT_KHONG_LUI = 'luot-thay.json', 'luot-hong.json', 'luot-het.json', 'luot-khong-lui.json'
CANH, DA_LEN = 'canh.song', 'da-len.json'


def _o(ten):
    return os.path.join(GOC, ten)


def _ten():
    """<TEN>: tên tệp chính bỏ đuôi; người canh chạy từ <TEN>.truoc.exe thì bỏ thêm hậu tố .truoc (data-model mục 1)."""
    t = os.path.splitext(TEN_EXE)[0]
    return t[:-6] if t.lower().endswith('.truoc') else t


def _tep(hau=''):
    return _o(_ten() + hau + '.exe')


def _cung_tep(a, b):
    return bool(a) and os.path.normcase(os.path.normpath(a)) == os.path.normcase(os.path.normpath(b))


def _bam_an(p):
    try:
        return _bam(p)
    except OSError:
        return None


def _hai(x):
    return isinstance(x, dict) and _la_so(x.get('ban')) and _la_bam(x.get('bam'))


def _luot_dung(j):
    return (isinstance(j, dict) and j.get('v') == 1 and _la_so(j.get('luc')) and isinstance(j.get('nen'), bool) and isinstance(j.get('doi'), bool)
            and _hai(j.get('moi')) and _hai(j.get('truoc')))


def doc_luot():
    """('khong', None), ('hong', None) hay ('co', tệp lượt). Hỏng, sai kiểu hay v khác 1 đều là 'hong' (data-model mục 0)."""
    if not os.path.exists(_o(LUOT)):
        return 'khong', None
    l = _doc_json(_o(LUOT), kiem=_luot_dung)
    return ('co', l) if l else ('hong', None)


def _doi_ten(a, b):
    try:
        os.replace(_o(a), _o(b))
    except OSError as e:
        ghi_tram_log('canh: không đổi được %s thành %s (%s)' % (a, b, e))


def _bo_luot(dau=None):
    for p in (_o(LUOT), _tep('.moi'), _o(CANH)):
        gat.xoa_tam(p)
    if isinstance(dau, dict):           # bản đang chạy sống tiếp: trả lại dấu "đã lên" đã xoá lúc bắt đầu lượt (FR-016, FR-017)
        try:
            gat.ghi_json(_o(DA_LEN), dau, ma_hoa='utf-8', ensure_ascii=False)
        except OSError as e:
            ghi_tram_log('da-len: không trả lại được (%s)' % e)


def doc_canh():
    """(số tiến trình, tuổi theo giờ sửa tệp) của canh.song; không có, hỏng hay v khác 1 thì None."""
    try:
        tuoi = time.time() - os.path.getmtime(_o(CANH))
    except OSError:
        return None
    j = _doc_json(_o(CANH), kiem=lambda j: isinstance(j, dict) and j.get('v') == 1 and isinstance(j.get('pid'), int) and not isinstance(j.get('pid'), bool) and j['pid'] >= 0)
    return (j['pid'], tuoi) if j else None


def ghi_canh(pid):
    gat.ghi_json(_o(CANH), {'v': 1, 'pid': pid, 'luc': int(time.time())}, ma_hoa='utf-8', ensure_ascii=False)


def co_nguoi_canh(m):
    """Luật số 0 (data-model mục 3), nhìn từ ngoài: số khác 0 còn sống và dấu mới hơn 15 giây, số 0 và dấu mới hơn 60 giây, hay có tiến trình chạy
    từ <TEN>.truoc.exe. Dấu hỏng là dấu cũ; truy vấn tiến trình hỏng thì chỉ dùng hai vế dấu sống (L2)."""
    d = doc_canh()
    if d and ((d[0] and d[1] < 15 and m.song(d[0])) or (not d[0] and d[1] < 60)):
        return True
    try:
        return bool(m.chay_truoc(_tep('.truoc')))
    except Exception as e:
        ghi_tram_log('canh: không xem được tiến trình bản trước (%s), chỉ xét dấu sống' % type(e).__name__)
        return False


def da_len_hon(exe, so):
    """Bản exe đã tự ghi dấu "đã lên" (da-len.json cạnh nó) với số lớn hơn so; chỉ tin số khi mã băm trong dấu khớp tệp (FR-016)."""
    j = _doc_json(os.path.join(os.path.dirname(exe), DA_LEN))
    try:
        return isinstance(j, dict) and _la_so(j.get('ban')) and j['ban'] > so and j.get('bam') == _bam(exe)
    except OSError:
        return False


def ghi_da_len():
    """Dấu "đã lên" (data-model mục 4): sau khi giao diện trả một cổng, ở mọi lần mở mà dấu chưa đúng bản đang chạy (FR-002)."""
    if not getattr(sys, 'frozen', False):
        return False
    bam, p = _bam_toi(), _o(DA_LEN)
    j = _doc_json(p)
    if isinstance(j, dict) and j.get('v') == 1 and j.get('ban') == tram.PHIEN_BAN and j.get('bam') == bam:
        return True
    try:
        gat.ghi_json(p, {'v': 1, 'ban': tram.PHIEN_BAN, 'bam': bam, 'luc': int(time.time())}, ma_hoa='utf-8', ensure_ascii=False)
        return True
    except OSError as e:
        ghi_tram_log('da-len: không ghi được (%s)' % e)
        return False


def _xoa_luot():
    """Bản mới đã lên: xoá tệp lượt, thử lại vài lần trong vài giây (L1). Đã mất (người canh xoá) cũng là xong."""
    for _ in range(5):
        try:
            os.remove(_o(LUOT))
            return True
        except FileNotFoundError:
            return True
        except OSError:
            time.sleep(0.5)
    return False


def doc_ket_qua_luot():
    """Kết quả người canh để lại (contracts mục 4 bước 3): luot-hong vào sổ 'hong' kèm quay_ve, luot-het vào 'het_luot', luot-khong-lui chỉ ghi tram.log."""
    for ten, loai in ((LUOT_HONG, 'hong'), (LUOT_HET, 'het_luot'), (LUOT_KHONG_LUI, '')):
        p = _o(ten)
        if not os.path.exists(p):
            continue
        l = _doc_json(p, kiem=_luot_dung)
        if l and loai:
            nho_ban(loai, l['moi']['bam'], l['moi']['ban'],
                    quay_ve={'tu': l['moi']['ban'], 've': l['truoc']['ban'], 'luc': int(time.time())} if loai == 'hong' else None)
        ghi_tram_log('luot: %s, bản %s' % (ten, l['moi']['ban'] if l else 'không đọc được'))
        gat.xoa_tam(p)


def chot_luot(nen, luot_co, m=None):
    """Chốt main() khi còn tệp lượt (contracts mục 4 bước 5): 'thoat' (đã có người canh), tệp lượt (bản mới của lượt) hay '' (chạy như thường)."""
    trang, l = doc_luot()
    if trang == 'khong':
        return ''
    m = m or May()
    if luot_co:                          # người canh mở mình: không thoát êm, không mở người canh, không bỏ lượt
        return l if l and _bam_toi() == l['moi']['bam'] else ''
    if co_nguoi_canh(m):
        ghi_tram_log('luot: đã có người canh, thoát êm')
        return 'thoat'
    if not l or _bam_toi() != l['moi']['bam']:
        ghi_tram_log('luot: lượt mồ côi (%s), bỏ lượt' % ('tệp lượt hỏng' if not l else 'đang chạy bản cũ'))
        _bo_luot()
        if l:
            dem_mo_coi(l['moi']['bam'], l['moi']['ban'])
        return ''
    ghi_canh(0)                          # bản mới đã ở chỗ chính mà không người canh sống: mở người canh chỉ canh (--pid)
    if os.path.exists(_tep('.truoc')):
        m.mo([_tep('.truoc'), '--canh', '--pid', str(os.getpid())] + (['--nen'] if nen else []))
    return l


def _k32():
    import ctypes
    from ctypes import wintypes
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.OpenProcess.restype, k.OpenProcess.argtypes = wintypes.HANDLE, (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    k.CloseHandle.argtypes = (wintypes.HANDLE,)
    k.WaitForSingleObject.restype, k.WaitForSingleObject.argtypes = wintypes.DWORD, (wintypes.HANDLE, wintypes.DWORD)
    k.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
    k.QueryFullProcessImageNameW.argtypes = (wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD))
    k.GetProcessTimes.argtypes = (wintypes.HANDLE,) + (ctypes.POINTER(wintypes.FILETIME),) * 4
    return ctypes, wintypes, k


class _TayNam:
    """Tay nắm Windows tới một tiến trình: còn giữ thì số tiến trình không bị cấp lại (CHK047)."""

    def __init__(self, k, h, pid):
        self.k, self.h, self.pid = k, h, pid

    def poll(self):
        return None if self.k.WaitForSingleObject(self.h, 0) == 0x102 else 0      # 0x102: chờ hết hạn, tiến trình còn chạy

    def __del__(self):
        self.k.CloseHandle(self.h)


class May:
    """Những gì lượt thay cần từ máy thật. Bài kiểm thay bằng máy giả có đồng hồ ảo."""

    def gio(self):
        return time.time()          # đồng hồ treo tường: máy ngủ dậy thì nhảy, _cho_thuc nhờ đó đếm lại hạn

    def ngu(self, s):
        time.sleep(s)

    def mo(self, args):
        """Mở một bản Bàn Việc: không cửa sổ, tách khỏi tiến trình này, môi trường sạch (không thừa hưởng thư mục giải nén của bản đóng gói đang chạy)."""
        moi_truong = {k: v for k, v in os.environ.items() if not k.upper().startswith(('_MEI', '_PYI'))}
        moi_truong['PYINSTALLER_RESET_ENVIRONMENT'] = '1'
        return subprocess.Popen(list(args), cwd=GOC, env=moi_truong, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                creationflags=0x08000000 | 0x00000008, close_fds=True)

    def nam(self, pid, exe, sau):
        """Tay nắm tới pid nếu nó chạy đúng tệp exe và bắt đầu sau lúc sau (giây); không thì None (contracts mục 2 bước 5)."""
        if os.name != 'nt':
            return None
        ctypes, wintypes, k = _k32()
        h = k.OpenProcess(0x1000 | 0x00100000, False, int(pid))         # đọc thông tin, chờ
        if not h:
            return None
        buf, n, t = ctypes.create_unicode_buffer(32768), wintypes.DWORD(32768), [wintypes.FILETIME() for _ in range(4)]
        if (k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)) and _cung_tep(buf.value, exe) and k.GetProcessTimes(h, *[ctypes.byref(x) for x in t])
                and ((t[0].dwHighDateTime << 32) | t[0].dwLowDateTime) / 1e7 - 11644473600 >= sau):
            return _TayNam(k, h, int(pid))
        k.CloseHandle(h)
        return None

    def song(self, pid):
        if os.name != 'nt':
            try:
                os.kill(pid, 0)
                return True
            except PermissionError:
                return True
            except OSError:
                return False
        ctypes, wintypes, k = _k32()
        h = k.OpenProcess(0x1000, False, int(pid))
        if not h:
            return False
        try:
            ma = wintypes.DWORD()
            return bool(k.GetExitCodeProcess(h, ctypes.byref(ma))) and ma.value == 259    # STILL_ACTIVE
        finally:
            k.CloseHandle(h)

    def _ds(self, loc):
        """[(số, số cha, đường dẫn)] theo bộ lọc WMI (chỉ số hay tên cố định). Hỏng thì ném lỗi."""
        out = subprocess.run([lo_drive.duong_he_thong('powershell'), '-NoProfile', '-Command', "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-CimInstance Win32_Process -Filter \"%s\" | "
                              "ForEach-Object { $_.ProcessId.ToString() + '|' + $_.ParentProcessId.ToString() + '|' + $_.ExecutablePath }" % loc],
                             stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=30, creationflags=0x08000000, check=True).stdout.decode('utf-8', 'replace')
        ra = []
        for ln in out.splitlines():
            a = ln.strip().split('|', 2)
            if len(a) == 3 and a[0].isdigit() and a[1].isdigit():
                ra.append((int(a[0]), int(a[1]), a[2]))
        return ra

    def con(self, pid):
        return [(p, duong) for p, _cha, duong in self._ds('ParentProcessId=%d' % int(pid))]

    def cha(self, pid):
        return next((cha for _p, cha, _d in self._ds('ProcessId=%d' % int(pid))), None)

    def chay_truoc(self, exe):
        ten = os.path.basename(exe)
        if not re.fullmatch(r'[A-Za-z0-9._-]+', ten):
            raise ValueError('tên tệp lạ')
        return [p for p, _cha, duong in self._ds("Name='%s'" % ten) if _cung_tep(duong, exe)]

    def dung(self, pid):
        subprocess.run([os.path.join(lo_drive.thu_muc_he_thong(), 'taskkill.exe'), '/F', '/PID', str(int(pid))], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=20, creationflags=0x08000000)

    def cong(self):
        return any(giao_dien.dang_chay(c) for c in (giao_dien.CONG, giao_dien.CONG + 1, giao_dien.CONG + 2))


def _cho_thuc(m, han, xong, nhip=None):
    """Chờ tối đa han giây máy thức cho tới khi xong() đúng, xem mỗi giây. Hai lần xem cách nhau quá 15 giây là máy vừa thức: hạn đếm lại (U6).
    Hết hạn thì xem xong() lần cuối, sát giây cuối."""
    dau = xem = m.gio()
    while True:
        if xong():
            return True
        now = m.gio()
        thuc = now - xem > 15
        if thuc:
            ghi_tram_log('canh: máy vừa thức sau %d giây, hạn %d giây đếm lại' % (now - xem, han))
            dau = now
        xem = now
        if nhip:
            nhip(thuc)
        if now - dau >= han:
            return xong()
        m.ngu(1)


class _Nhuong(Exception):
    """Người canh khác đã giữ chỗ (L3): thôi, không làm bước nào nữa."""


class _Canh:
    """Dấu sống của người canh (data-model mục 3)."""

    def __init__(self, m):
        self.m, self.pid, self.lam_moi = m, os.getpid(), m.gio()

    def nhan(self):
        """Bước 1: số khác 0 của người canh khác còn sống và dấu mới hơn 15 giây thì không nhận; số 0 hay dấu cũ thì ghi số mình."""
        d = doc_canh()
        if d and d[0] and d[0] != self.pid and d[1] < 15 and self.m.song(d[0]):
            return False
        self.ghi()
        return True

    def ghi(self):
        try:
            ghi_canh(self.pid)
        except OSError as e:
            ghi_tram_log('canh: không ghi được dấu sống (%s)' % e)
        self.lam_moi = self.m.gio()

    def giu(self, ghi=False):
        """Đọc lại dấu trước mỗi bước có tác dụng (I4): đọc được mà mang số khác 0, khác số mình thì nhường; đọc không được hay hỏng thì ghi lại số mình (G3)."""
        j = _doc_json(_o(CANH))
        if isinstance(j, dict) and j.get('v') == 1 and _la_so(j.get('pid')) and j['pid'] != self.pid:
            raise _Nhuong()
        if ghi or not (isinstance(j, dict) and j.get('v') == 1 and j.get('pid') == self.pid):
            self.ghi()

    def nhip(self, thuc=False):
        if thuc or self.m.gio() - self.lam_moi >= 5:      # 5 giây một lần, và ngay khi máy vừa thức
            self.giu(ghi=True)

    def cho(self, han, xong):
        return _cho_thuc(self.m, han, xong, self.nhip)


def _thay_chinh(cho, exe):
    os.replace(cho, exe)


def canh(cho=None, pid=None, nen=False, may=None):
    """Người canh (contracts/tep-lenh-thay-ban.md mục 2): bản trước chạy ở chế độ chờ. Không mở giao diện, không vào ca. Trả một chữ ngắn cho tram.log."""
    m = may or May()
    try:
        return _canh(m, _Canh(m), cho, pid, nen)
    except _Nhuong:
        return 'nhuong'


def _canh(m, k, cho, pid, nen):
    if not k.nhan():
        return 'co-nguoi-canh'
    exe, tep_cho = _tep(), _tep('.moi')
    trang, l = doc_luot()
    if trang == 'khong':
        return 'khong-luot'

    def mo_lai():
        k.giu()
        m.mo([exe] + (['--nen'] if nen else []))

    def khong_lui(mo=True):
        _doi_ten(LUOT, LUOT_KHONG_LUI)            # không nhớ hỏng, không quay_ve
        if mo and not m.cong():
            mo_lai()
        return 'khong-lui'
    if trang == 'hong':
        return khong_lui(pid is None)
    if cho:
        k.cho(60, lambda: not m.song(cho))
    if os.path.exists(tep_cho) and not l['doi']:    # bước 4: đổi tệp
        if _bam_an(tep_cho) != l['moi']['bam']:
            gat.xoa_tam(tep_cho)
            return khong_lui()
        for _ in range(40):
            k.giu()
            try:
                _thay_chinh(tep_cho, exe)
                break
            except OSError:
                k.nhip()
                m.ngu(1)
        else:
            _doi_ten(LUOT, LUOT_HET)
            mo_lai()
            return 'het-luot'
        l['doi'] = True
        try:
            gat.ghi_json(_o(LUOT), l, ma_hoa='utf-8', ensure_ascii=False)
        except OSError as e:
            ghi_tram_log('canh: không ghi được doi: true (%s)' % e)
    if _bam_an(exe) != l['moi']['bam']:              # tệp chờ đã mất mà chưa đổi, hay tệp cài vừa đè giữa lượt (U1)
        return khong_lui()
    k.giu()                                          # bước 5
    if pid is None:
        tt = m.mo([exe, '--luot'] + (['--nen'] if nen else []))
    else:
        tt = m.nam(pid, exe, l['luc'])
        if tt is None:
            ghi_tram_log('canh: tiến trình %d không chạy bản mới của lượt, chỉ chờ tệp lượt' % pid)
    da_len = _o(DA_LEN)

    def xong():
        """Lượt xong: tệp lượt mất, hay dấu "đã lên" mang moi.bam và mới hơn tệp lượt (bản mới không xoá được tệp lượt, L1: người canh xoá)."""
        if not os.path.exists(_o(LUOT)):
            return True
        d = _doc_json(da_len, kiem=lambda j: isinstance(j, dict) and j.get('v') == 1 and j.get('bam') == l['moi']['bam'])
        try:
            if d and os.path.getmtime(da_len) >= os.path.getmtime(_o(LUOT)):
                gat.xoa_tam(_o(LUOT))
                return True
        except OSError:
            return not os.path.exists(_o(LUOT))
        return False
    # bước 6: bản mới thoát sớm thì thôi chờ, chỉ khi không Bàn Việc nào trả lời cổng (CHK049)
    k.cho(120, lambda: xong() or (tt is not None and tt.poll() is not None and not m.cong()))
    if xong():                                       # bước 7
        return 'xong'
    if _bam_an(sys.executable) != l['truoc']['bam']:     # bước 8
        _doi_ten(LUOT, LUOT_KHONG_LUI)
        ghi_tram_log('canh: bản trước lệch mã, không quay về, không dừng bản mới')
        return 'khong-lui'
    if _bam_an(exe) != l['moi']['bam']:
        return khong_lui()
    if xong():                                       # bước 9: xem lại ngay trước khi dừng (U7)
        return 'xong'
    k.giu()
    if tt is not None and tt.poll() is None:
        try:
            ds = m.con(tt.pid)
        except Exception as e:
            ds = []
            ghi_tram_log('canh: không xem được tiến trình con (%s)' % type(e).__name__)
        for p, duong in ds:                          # chỉ tiến trình ứng dụng cùng tệp; không bao giờ dừng theo tên
            if _cung_tep(duong, exe):
                m.dung(p)
            else:
                ghi_tram_log('canh: tiến trình con %d chạy %s, không dừng' % (p, os.path.basename(duong or '?')))
        m.dung(tt.pid)
    tong, i, loi = 0, 0, ''
    while True:                                      # bước 10: đặt lại bản trước
        if xong():
            if not m.cong():                         # đã dừng bản mới: luôn mở lại một bản (U7)
                mo_lai()
            return 'xong-sau-dung'
        if _bam_an(exe) != l['moi']['bam']:
            return khong_lui()
        k.giu()
        tam = gat.ten_tam(exe)
        try:
            shutil.copyfile(sys.executable, tam)
            if _bam(tam) != l['truoc']['bam']:
                raise OSError('bản chép ra lệch mã')
            gat.thay_tam(tam, exe)
            _doi_ten(LUOT, LUOT_HONG)
            ghi_tram_log('canh: bản %s không lên trong 120 giây, đã quay về bản %s' % (l['moi']['ban'], l['truoc']['ban']))
            mo_lai()
            return 'quay-ve'
        except OSError as e:
            loi = e
        finally:
            gat.xoa_tam(tam)
        nghi = (2, 4, 8, 16, 32)[i] if i < 5 else 60     # B1
        i += 1
        if tong + nghi > 600:
            ghi_tram_log('canh: đặt lại bản trước không được sau %d giây (%s), giữ tệp lượt' % (tong, loi))
            return 'khong-dat-lai'
        tong += nghi
        k.cho(nghi, lambda: False)


def _main_canh(ds):
    """<TEN>.truoc.exe --canh [--cho <số> | --pid <số>] [--nen]: chỉ đúng các tham số này, không đường dẫn hay chuỗi nào khác (FR-024)."""
    so, i = {}, 0
    while i < len(ds):
        a = ds[i]
        if a in ('--canh', '--nen'):
            i += 1
        elif a in ('--cho', '--pid') and a not in so and i + 1 < len(ds) and re.fullmatch(r'[0-9]{1,10}', ds[i + 1]):
            so[a] = int(ds[i + 1])
            i += 2
        else:
            return 2
    ghi_tram_log('canh: %s' % canh(so.get('--cho'), so.get('--pid'), '--nen' in ds))
    return 0


def _chep_kiem(nguon, dich, ma):
    """Chép nguon sang tệp tạm cạnh dich, băm lại khớp ma rồi mới thay vào dich; lỗi thì ném OSError, không để lại tệp tạm."""
    tam = gat.ten_tam(dich)
    try:
        shutil.copyfile(nguon, tam)
        if _bam(tam) != ma:
            raise OSError('%s chép ra lệch mã' % os.path.basename(dich))
        gat.thay_tam(tam, dich)
    finally:
        gat.xoa_tam(tam)


def _thoat():
    threading.Timer(0.5, lambda: (khay.tat(), os._exit(0))).start()     # gỡ biểu tượng ở khay trước: bản mới gắn cái của nó


def cap_nhat(p, nen=True, may=None):
    """Bắt đầu một lượt thay bản (contracts/tep-lenh-thay-ban.md mục 1, thứ tự U1, I4): cất bản trước, số 0, tệp lượt, tệp chờ, mở người canh, bắt tay.
    Trả False (không thoát, nhả mọi thứ) khi không làm được; True khi người canh đã nhận lượt và tiến trình này sắp thoát."""
    m = may or May()
    ph = _phieu(os.path.dirname(p))
    if not ph or os.path.exists(_o(LUOT)):         # còn tệp lượt: không bắt đầu lượt mới ở đường nào (FR-012)
        return False
    so, bam, _co = ph
    truoc, cho, da_ghi = _tep('.truoc'), _tep('.moi'), False
    dau = _doc_json(_o(DA_LEN))                     # bỏ lượt thì trả lại, kẻo tiep_quan và tệp cài hạ bản đang chạy (SC-006)
    try:
        _chep_kiem(sys.executable, truoc, _bam_toi())   # cất bản trước (FR-001); không cất được thì không thay
        da_ghi = True
        ghi_canh(0)                                  # số 0 trước tệp lượt (I4)
        gat.xoa_tam(_o(DA_LEN))
        gat.ghi_json(_o(LUOT), {'v': 1, 'luc': int(time.time()), 'nen': bool(nen), 'doi': False, 'moi': {'ban': so, 'bam': bam},
                             'truoc': {'ban': tram.PHIEN_BAN, 'bam': _bam_toi()}}, ma_hoa='utf-8', ensure_ascii=False)
        _chep_kiem(p, cho, bam)                      # tệp chờ sau tệp lượt (U1), băm lại khớp phiếu (FR-007)
        ghi_canh(0)                                  # chép, băm chừng 40 MB có thể lâu: làm mới số 0
        giao_dien.khoa.cat_phien(_o('phien.tam'))    # người đang dùng khỏi đăng nhập lại khi bản sau lên trong 180 giây
        tt = m.mo([truoc, '--canh', '--cho', str(os.getpid())] + (['--nen'] if nen else []))
    except OSError as e:
        print('Không cập nhật được Bàn Việc: %s' % e)
        if da_ghi:
            _bo_luot(dau)
        return False
    bd, da_hoi = m.gio(), {}

    def bat_tay():
        d = doc_canh()
        if not d or not d[0]:
            return False
        if d[0] not in da_hoi:      # bản đóng gói một tệp: số trong dấu là tiến trình ứng dụng, con của tiến trình mồi tt
            try:
                da_hoi[d[0]] = d[0] == tt.pid or m.cha(d[0]) == tt.pid
            except Exception:
                da_hoi[d[0]] = False
        return da_hoi[d[0]]
    if not _cho_thuc(m, 60, bat_tay):
        ghi_tram_log('cap-nhat: người canh không báo sống sau %d giây, bỏ lượt' % (m.gio() - bd))
        try:
            for p2, duong in m.con(tt.pid) or []:
                if _cung_tep(duong, truoc):
                    m.dung(p2)
        except Exception as e:
            ghi_tram_log('cap-nhat: không xem được tiến trình con của người canh (%s)' % type(e).__name__)
        if tt.poll() is None:
            m.dung(tt.pid)
        _bo_luot(dau)
        dem_mo_coi(bam, so)
        return False
    ghi_tram_log('cap-nhat: người canh báo sống sau %d giây' % (m.gio() - bd))
    print('Bàn Việc cập nhật lên bản mới rồi chạy lại.')
    _thoat()
    return True


class _ChuaLen(Exception):
    """Bản mới của lượt chưa ghi được dấu "đã lên": chưa bật Gửi, Drive, việc nền dài (B7)."""


# ---------- B27: bước dừng trước lượt thay của bản đang chạy (contracts/buoc-dung-va-phieu.md; data-model mục 6) ----------
class _LuotDung:
    def __init__(self):
        self.xong, self.ket_qua = threading.Event(), False      # buoc_dung.xong cho các lần bấm nhập lượt, buoc_dung.ket_qua


_DUNG_KHOA, _DUNG = threading.Lock(), [None]                    # buoc_dung.dang: một lượt (FR-012)


def da_ranh(thu_muc):
    """Lúc xét đã rảnh chưa, không giữ gì (đường tự cập nhật, CHK026): không việc dở, không lượt gửi, không lượt Drive."""
    hg, dv = giao_dien.S.get('hop_gui'), giao_dien.S.get('drive')
    return dang_lam_viec(thu_muc) is False and not (hg and hg.khoa.locked()) and not (dv and dv.tt.get('dang'))


def _giu_drive(dv):
    with dv.khoa:                       # giữ chỗ từ ngoài (research R4): vong và _nen thấy tt['dang'] khác rỗng thì không kéo mới
        if dv.tt.get('dang'):
            return False
        dv.tt['dang'] = 'cap-nhat'
        return True


def _tha_drive(dv):
    with dv.khoa:
        if dv.tt.get('dang') == 'cap-nhat':
            dv.tt['dang'] = ''


def _nha(giu):
    """Nhả những gì bước dừng đang giữ (buoc_dung.giu), ngược thứ tự đã lấy."""
    while giu:
        giu.pop()()


def buoc_dung(thu_muc, giu, han=600, nhip=2):
    """Bước dừng (FR-010): ngừng nhận việc mới, chờ việc dở, lượt gửi, lượt Drive xong rồi giữ cả ba (cách nhả ghi vào giu), trả True.
    Quá han giây hay không đọc được dang-lam: nhả hết, trả False. Phần gửi hay Drive không bật thì coi là rảnh (CHK022)."""
    tram.NGUNG_NHAN.set()
    giu.append(tram.NGUNG_NHAN.clear)
    hg, dv = giao_dien.S.get('hop_gui'), giao_dien.S.get('drive')
    het, co_dv, lan = time.monotonic() + han, not dv, 0
    while True:
        dl = dang_lam_viec(thu_muc)
        if dl is None:
            ghi_tram_log('cap-nhat: không đọc được dang-lam, hoãn')
            break
        if not co_dv and _giu_drive(dv):
            co_dv = True
            giu.append(lambda: _tha_drive(dv))
        dc = giao_dien.S.get('dang_cap')
        if isinstance(dc, dict):        # B83: màn Đang cập nhật ghi đang chờ gì
            dc['cho'] = ('việc “%s”' % (viec_dang_lam(thu_muc) or 'trợ lý đang làm')) if dl else '' if co_dv else 'lượt lấy file từ Drive'
            if not dc['cho'] and hg and hg.khoa.locked():
                dc['cho'] = 'lượt gửi file'
        # lan > 0: trợ lý vừa qua chỗ xét cờ trước khi cờ bật kịp chuyển việc vào dang-lam sau một nhịp
        if lan and not dl and co_dv and (not hg or hg.khoa.acquire(blocking=False)):
            if hg:
                giu.append(hg.khoa.release)
            return True
        if time.monotonic() >= het:
            ghi_tram_log('cap-nhat: chờ việc dở, lượt gửi, lượt Drive quá %d giây, hoãn' % han)
            break
        lan += 1
        time.sleep(nhip)
    _nha(giu)
    return False


def lam_cap_nhat(tim, thu_muc, han=600, nhip=2, may=None, lai=1800):
    """Một lượt cập nhật của bản đang chạy (bấm Cập nhật, tự cập nhật): tim() trả bản mới hợp lệ → bước dừng → cap_nhat.
    Đang có lượt thì nhập lượt đó, trả cùng kết quả (FR-012). Không có bản mới thì không tạm ngừng gì (CHK020).
    Hỏng sau bước dừng: nhả cả ba, mời lại sau lai giây (30 phút; bản bắt buộc B78 thì 5 phút), ghi tram.log (CHK023)."""
    with _DUNG_KHOA:
        l, moi = _DUNG[0], _DUNG[0] is None
        if moi:
            l = _DUNG[0] = _LuotDung()
    if not moi:
        l.xong.wait()
        return l.ket_qua
    giu = []
    try:
        p = None if os.path.exists(_o(LUOT)) else tim()     # còn tệp lượt (bản mới chưa có dấu): không bắt đầu, không đụng cờ ngừng nhận
        if p:
            dc = giao_dien.S['dang_cap'] = {'so': ban_moi_so(p), 'cho': '', 'buoc': 'cho'}     # B83: trang khoá thao tác, hiện màn Đang cập nhật
            ranh = False
            try:
                if buoc_dung(thu_muc, giu, han, nhip):
                    ranh = True
                    dc.update(buoc='thay', cho='')
                    l.ket_qua = cap_nhat(p, True, may)
            except Exception as e:
                ghi_tram_log('cap-nhat: lỗi %s' % type(e).__name__)
            if not l.ket_qua:
                _nha(giu)
                giao_dien.S.pop('dang_cap', None)
                if ranh:            # bản mới hỏng khi thay: đếm hỏng, mời lại sau lai giây
                    giao_dien.S['hong'] = giao_dien.S.get('hong', 0) + 1          # B83: kể về máy chủ; 3 lần hỏng thì thôi khoá, nửa giờ sau mới thử
                else:               # B137: chỉ là máy đang bận (việc dở, lượt Drive, lượt gửi): không tính hỏng, một phút sau thử lại
                    lai = 60
                giao_dien.S.update(ban_moi=False, ban_moi_tu=time.time() + lai)
                ghi_tram_log('cap-nhat: chưa thay được (%s), trợ lý nhận việc lại, %d phút sau mời lại' % ('bản mới hỏng' if ranh else 'máy đang bận', lai // 60))
    finally:
        if not l.ket_qua:               # đã thay thì giữ lượt tới khi tiến trình thoát: lần bấm sau cũng nhận True
            with _DUNG_KHOA:
                _DUNG[0] = None
        l.xong.set()
    return l.ket_qua


RANH_GIAY, DE_SAU_GIAY, GIO_LAM = 600, 86400, (7, 19)


def duoc_tu_khi_mo(now, S):
    """B60: cửa sổ đang mở mà vẫn được tự cập nhật không. Không bao giờ khi trang đang bỏ file, đang có ô nhập hay hộp hỏi chưa gửi,
    hay vừa bấm Để sau, Huỷ (hoan_toi). Được khi không ai bấm phím, chuột trong cửa sổ 10 phút, khi Để sau đã quá 24 giờ, hay ngoài giờ làm."""
    if now - S.get('ban_luc', 0) < 15 or now < S.get('hoan_toi', 0):
        return False
    gio = time.localtime(now).tm_hour
    return bool(now - S.get('thao_tac_luc', now) >= RANH_GIAY or (S.get('de_sau_luc') and now - S['de_sau_luc'] >= DE_SAU_GIAY)
                or not GIO_LAM[0] <= gio < GIO_LAM[1])


def tu_cap_nhat(p, thu_muc):
    """Đường tự cập nhật (vòng mỗi phút): đã tới giờ mời lại và lúc xét đã rảnh thì đi qua bước dừng; chưa rảnh thì không tạm ngừng gì,
    phút sau xét lại (CHK026). Không ai mở cửa sổ quá 30 giây thì thay ngay; cửa sổ đang mở (B60) thì chỉ khi duoc_tu_khi_mo, và báo trước
    một phút (dem_tu: trang đếm ngược, có nút Huỷ); phút sau vẫn được mới thay."""
    S, now = giao_dien.S, time.time()
    if p and ban_bat_buoc(p):          # B78, B83: phiếu ghi toi_thieu = số bản vừa phát, nên mọi bản mới đều lên ngay; bước dừng vẫn chờ việc đang chạy xong
        if now < S.get('ban_moi_tu', 0):
            S['dem_tu'] = 0
            return False
        if now - S.get('xem_luc', 0) <= 30 and now - S.get('mo_luc', 0) > 90:     # cửa sổ mở từ trước khi bản mới tới: đếm ngược 60 giây, không có Để sau
            S['dem_tu'] = S.get('dem_tu') or now
            if now - S['dem_tu'] < 60:
                return False
        S['dem_tu'] = 0
        return lam_cap_nhat(lambda: p, thu_muc, lai=60 if S.get('hong', 0) < 2 else 1800)     # hỏng thì thử lại sau 1 phút; lần hỏng thứ ba thì nửa giờ
    if not (p and now >= S.get('ban_moi_tu', 0) and da_ranh(thu_muc)):
        S['dem_tu'] = 0
        return False
    if now - S.get('xem_luc', 0) > 30:
        S['dem_tu'] = 0
        return lam_cap_nhat(lambda: p, thu_muc)
    if not duoc_tu_khi_mo(now, S):
        S['dem_tu'] = 0
        return False
    if not S.get('dem_tu'):
        S['dem_tu'] = now
        return False
    if now - S['dem_tu'] < 50:
        return False
    S['dem_tu'] = 0
    return lam_cap_nhat(lambda: p, thu_muc)


TAI_KHOA = 600      # B83: bản mới đang tải về thì khoá trang tối đa chừng này giây, quá thì cho dùng tiếp


def xet_ban(S, dem, now):
    """B83: lượt này có xét bản mới không: mỗi phút một lần; ngay khi cửa sổ vừa mở (xet_ngay); khi đếm ngược 60 giây đã hết;
    và 10 giây một lần khi biết có bản mới đang tải về."""
    return bool(dem % 60 == 20 or S.pop('xet_ngay', False) or (S.get('dem_tu') and now - S['dem_tu'] >= 60) or (S.get('dang_tai') and dem % 10 == 0))


def dang_tai(S, p, moi, now):
    """B83: máy chủ kể (qua kênh) đã phát bản moi mà bản đó chưa về trọn máy này: ghi S['dang_tai'] = số bản, S['tai_tu'] = lúc bắt đầu thấy."""
    so = moi if type(moi) is int and moi > tram.PHIEN_BAN and not p else 0
    S['tai_tu'] = (S.get('tai_tu') or now) if so else 0
    S['dang_tai'] = so


def ly_chua_len(S):
    """B83: bàn chưa lên bản mới vì sao, kể về máy chủ trong may-nay.json: {'ly', 'hong', 'moi'} hay None khi không có bản mới nào đang chờ."""
    moi = S.get('ban_moi_so') or S.get('dang_tai') or 0
    if not moi:
        return None
    dc = S.get('dang_cap') or {}
    ly = (('cho-viec' if dc.get('cho') else 'dang-thay') if dc else 'dang-tai' if S.get('dang_tai') else 'dem-nguoc' if S.get('dem_tu')
          else 'hong' if S.get('hong') else 'cho-xet')
    return {'ly': ly, 'hong': S.get('hong', 0), 'moi': moi}


DA_XEM = os.path.join(GOC, 'ban-da-xem.json')


def ban_da_xem(vua_cai=False):
    """Bản Bàn Việc mà người dùng máy này đã được báo là có gì mới. Nhớ trong một file cạnh BanViec.exe, không nhớ trong trình duyệt:
    cửa sổ Bàn Việc có thể mở bằng trình duyệt khác, và bản tự thay ngầm lúc không ai mở cửa sổ vẫn phải được báo ở lần mở sau.
    Chưa có file: máy vừa cài thì coi như đã xem bản đang chạy; máy cài từ trước (lên từ bản chưa biết ghi file này) thì coi như mới xem tới bản liền trước."""
    try:
        with open(DA_XEM, encoding='utf-8') as f:
            b = json.load(f).get('ban')
        if isinstance(b, int) and not isinstance(b, bool) and 0 < b <= tram.PHIEN_BAN:
            return b
    except (OSError, ValueError, AttributeError):
        pass
    b = tram.PHIEN_BAN if vua_cai else tram.PHIEN_BAN - 1
    ghi_da_xem(b)
    return b


def ghi_da_xem(ban=None):
    try:
        gat.ghi_json(DA_XEM, {'ban': tram.PHIEN_BAN if ban is None else ban}, ma_hoa='utf-8')
        return True
    except OSError:
        return False


def doc_cau_hinh():
    try:
        c = gat.doc_json(CAU_HINH)[0]
        if isinstance(c, dict) and os.path.isdir(c.get('thu_muc', '')):
            return c
    except Exception:
        pass
    return None


class _SoGhi:
    """BanViec.exe không còn cửa sổ lệnh: mọi dòng in ra đi vào nhật ký trên giao diện và file tram.log cạnh BanViec.exe."""

    def __init__(self):
        self.dong = ''

    def write(self, t):
        self.dong += str(t)
        while '\n' in self.dong:
            d, self.dong = self.dong.split('\n', 1)
            if d.strip():
                giao_dien.ghi('tram', d)
                ghi_tram_log(d)
        return len(str(t))

    def flush(self):
        pass


def _con(d):
    try:
        return [os.path.join(d, x) for x in os.listdir(d) if os.path.isdir(os.path.join(d, x))]
    except OSError:
        return []


def thu_muc_vao_ca(thu_muc, kho):
    """Các thư mục Bàn Việc tự ghi tệp (FR-024): thư mục cài, hộp thư và các ngăn của nó (kể cả dang-lam\\<tác nhân> nơi tra() ghi kết quả,
    giai-trinh\\<tháng>), Ke-toan\\<ngày>, Gửi lên máy chủ, kho giữ tạm. Không lấy thư mục con nào của tài liệu nhân viên."""
    hop = os.path.join(thu_muc, tram.HOP_THU)
    ds = [GOC, drive_ban._goc(), os.path.join(drive_ban._goc(), 'tam'), thu_muc, hop, os.path.join(thu_muc, giao_dien.GUI_LEN), hop_gui.mac_dinh(),
          os.path.dirname(KHOI_DONG)] + _con(hop)
    for ngan in ('dang-lam', 'giai-trinh'):
        ds += _con(os.path.join(hop, ngan))
    kt = os.path.join(thu_muc, giao_dien.ke_toan.THU_MUC)         # sổ sách kế toán: luu_gui và lay_so ghi tạm trong Ke-toan\<ngày>
    ds += [kt] + _con(kt)
    if kho:
        ds += [kho, os.path.join(os.path.dirname(os.path.dirname(kho)), 'ngoai'), os.path.join(os.path.dirname(os.path.dirname(kho)), 'hop-gui')]
    return ds


def don_tam_vao_ca(thu_muc, kho):
    """Lúc vào ca: xoá tệp tạm *.<pid>.<n>.tram sót lại (máy tắt ngang giữa lúc ghi), chỉ trong các thư mục Bàn Việc tự ghi, không đệ quy."""
    return gat.don_tam(thu_muc_vao_ca(thu_muc, kho))


def ghi_tram_log(d):
    """Một dòng vào tram.log cạnh BanViec.exe, không lên nhật ký trên giao diện (mã máy, chữ cho người gỡ lỗi)."""
    try:
        g = GOC
        if g == _GOC_MA and os.environ.get('TRAM_LOG_KIEM'):     # B152: bộ kiểm đặt; luồng nền còn sống sau bài không ghi vào tram.log thật cạnh mã
            g = os.environ['TRAM_LOG_KIEM']
        p = os.path.join(g, 'tram.log')
        if os.path.exists(p) and os.path.getsize(p) > 1024 * 1024:
            os.replace(p, p + '.cu')
        gat.noi_dong(p, ('%s %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), d)).replace('\n', os.linesep), dong_bo=False, ma_hoa='utf-8')
    except OSError:
        pass


def _noi_cua_so_lenh():
    """Gõ lệnh (BanViec.exe --lay ...) từ một cửa sổ lệnh thì in kết quả ra chính cửa sổ đó."""
    try:
        import ctypes
        if ctypes.windll.kernel32.AttachConsole(-1):
            sys.stdout = sys.stderr = open('CONOUT$', 'w', encoding='utf-8', errors='replace')
            return True
    except Exception:
        pass
    return False


def gui_len_tu_menu(ds):
    """Chuột phải file > Gửi tới > Gửi lên máy chủ: chép (không dời) các file đã chọn vào thư mục Gửi lên máy chủ, rồi mở thư mục đó
    cho người dùng thấy file đã vào. File gốc (trong Zalo, Tải về, Desktop...) để nguyên. Gửi như mọi file trong đó: 16:30 hay bấm Gửi ngay."""
    hop = hop_gui.mac_dinh()
    _n, loi = hop_gui.chep_vao(hop, ds)
    if loi:
        bao('Có file chưa bỏ vào Gửi lên máy chủ được:\n\n%s' % '\n'.join(loi[:10]))
    try:
        os.startfile(hop)
    except (OSError, AttributeError):
        pass
    return 1 if loi else 0


def main():
    if sys.argv[1:2] == [hop_gui.THAM_SO]:         # menu chuột phải Gửi tới > Gửi lên máy chủ: chép file rồi thôi, không mở thêm một Bàn Việc
        return gui_len_tu_menu(sys.argv[2:])
    if '--canh' in sys.argv[1:]:                   # B27: bản trước chạy làm người canh của một lượt thay (không giao diện, không vào ca)
        return _main_canh(sys.argv[1:])
    nen, luot_co = '--nen' in sys.argv[1:], '--luot' in sys.argv[1:]     # --luot: "tôi là bản mới do người canh của lượt này mở" (CHK046)
    tham_so = [a for a in sys.argv[1:] if a not in ('--nen', '--luot')]
    if sys.stdout is None or sys.stderr is None:   # bản không cửa sổ lệnh
        if not (tham_so and _noi_cua_so_lenh()):
            sys.stdout = sys.stderr = _SoGhi()
    for luong in (sys.stdout, sys.stderr):   # cửa sổ lệnh Windows mặc định không in được chữ có dấu
        try:
            luong.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass
    if tham_so:   # gõ lệnh như tram.py
        return tram.main(tham_so)
    gat.dat_bao(lambda sk: ghi_tram_log('ghi-an-toan: %s %s' % (sk.get('loai'), sk.get('tep'))))   # lấy bản dự phòng, thay lỗi...
    # B28: giữ khoá "chỉ một tiến trình" (chung với tệp cài) trước mọi việc khác; bấm lặp thì chỉ đưa cửa sổ đang có lên
    may = may_cai.May()
    if not nen:
        _CHO['w'] = may.cua_so_cho(CHO_MO)
    k = may.lay_khoa()
    if not k and getattr(sys, 'frozen', False) and not os.path.exists(CAU_HINH) and tiep_quan(nen):
        return 0                        # tải bản mới về bấm đúp trong lúc bản đã cài giữ khoá: thay bản đó như trước
    if not k:
        kq, gt = mot_tien_trinh.cho(may, nen or luot_co)   # bản mới của lượt không nhường cửa sổ chờ của lần bấm khác: chỉ chờ khoá
        if kq != 'khoa':
            dong_cho()
            if kq == 'ban' and not nen:
                may.mo_cua_so(gt[0])
            elif kq == 'het' and not nen:
                bao(LOI_CHO_LAU)
            return 0
        k = gt
    try:
        return _main_giu_khoa(nen, luot_co)
    finally:
        dong_cho()
        may.tha_khoa(k)


def _main_giu_khoa(nen, luot_co=False):
    doc_ket_qua_luot()
    if not os.path.exists(_o(LUOT)):    # dọn dấu vết của lần cập nhật trước; còn tệp lượt thì tệp chờ là của lượt đó (FR-009)
        gat.xoa_tam(_tep('.moi'))
    if tiep_quan(nen):                  # file vừa tải về, máy đã có Bàn Việc cài sẵn: thay bản đó rồi nhường chỗ
        return 0
    for cong in (giao_dien.CONG, giao_dien.CONG + 1, giao_dien.CONG + 2):
        if giao_dien.dang_chay(cong):   # Bàn Việc đang trực rồi: bấm đúp lần nữa chỉ mở lại cửa sổ
            if not nen:
                giao_dien.mo_cua_so(cong)
            return 0
    luot = chot_luot(nen, luot_co)
    if luot == 'thoat':
        return 0
    if not luot:                        # sớm nhất có thể, trước cả lúc chờ duyệt máy mới (R3); chạy nền, im lặng tới khi có trang
        bat_lo_claude()                 # bản mới của một lượt thay: bật sau dấu "đã lên" ở chay_ca (FR-035 B7: trước dấu không tự cài)
    if os.name == 'nt' and not la_may_chu():    # gỡ lối tắt "Gửi lên máy chủ" của bản cũ; chạy nền, không chặn lúc mở
        threading.Thread(target=lambda: ghi_tram_log('go-loi-tat-cu: %s' % may_cai.go_loi_tat_cu()), daemon=True).start()
    c = doc_cau_hinh()
    vua_cai = not c
    c = c or cai_dat()
    if not c:
        return 2
    if os.name == 'nt' and not la_may_chu():    # B49: .stignore danh sách trắng trước, rồi mới bật Syncthing đi kèm (chỉ chở tin nhắn)
        threading.Thread(target=lambda: ghi_tram_log('dong-bo-kem: %s' % may_cai.bat_dong_bo(c['thu_muc'])), daemon=True).start()
    if not vua_cai and c.get('tu_chay'):                     # B27: lối tự chạy theo nội dung mới (mở người canh khi còn tệp lượt)
        cai_tu_chay()
    ch = tim_chung(c['thu_muc'], c.get('chung') or '')       # cấu hình trỏ vào chỗ cũ: lấy chỗ có bản trạng thái mới nhất
    if ch and ch != c.get('chung'):
        c['chung'] = ch
        try:
            gat.ghi_json(CAU_HINH, c, bak=True, ma_hoa='utf-8', ensure_ascii=False, indent=1)
        except OSError:
            pass
    p = None if os.path.exists(_o(LUOT)) else ban_moi(c.get('chung') or '', c['thu_muc'])
    if p and cap_nhat(p, nen):   # có bản mới thì thay trước khi vào ca (lượt lúc mở: không có bước dừng)
        time.sleep(3)
        return 0
    return chay_ca(c, nen, vua_cai, luot=luot or None)


def danh_sach_tac_nhan(c):
    """Đọc danh sách tác nhân trong tram.json; không ghi gì thì một tác nhân claude-1 làm việc chung."""
    ds, ten_da = [], set()
    for t in (c.get('tac_nhan') or [{'ten': 'claude-1'}])[:5]:
        if not isinstance(t, dict):
            continue
        ten = str(t.get('ten') or '').strip().lower()
        if not re.fullmatch(r'[a-z0-9][a-z0-9\-]{0,23}', ten) or ten in ten_da:
            print('Bỏ qua tác nhân "%s": tên trùng hoặc không hợp lệ.' % ten)
            continue
        ten_da.add(ten)
        ds.append({'ten': ten, 'vai': str(t.get('vai') or '').strip().lower(), 'nguon': str(t.get('nguon') or 'claude').strip().lower()})
    return ds


def nhip_tro_ly(st, c, ds, chung, vai_ds, nha, ghi_cua, lo):
    """Cho trợ lý vào ca khi Claude sẵn sàng, kể cả khi Bàn Việc vừa tự cài xong (FR-007). Gọi mỗi giây; vào ca một lần.
    Không trợ lý nào vào ca được thì Bàn Việc vẫn chạy, trang có thanh nhắc (FR-030). lo: LoClaude, None thì tìm Claude như cũ."""
    if st['da_vao']:
        return
    claude = (lo.duong if lo.co else None) if lo is not None else tram.tim_claude()
    if not claude:
        giao_dien.S['tro_ly'] = False                                   # chưa có Claude: trang nói chưa có trợ lý, không nói trợ lý đã dừng
        return
    st['da_vao'] = True
    kw = {'duoc_nhan': lo.duoc_nhan, 'sau_loi': lo.sau_loi} if lo is not None else {}
    for t in ds:
        try:
            tram.vao_ca(c['thu_muc'], t['ten'], chung, t['vai'], t['nguon'])
        except Exception as e:     # ValueError: vai, kỹ năng, nguồn sai (FR-030); lỗi khác cũng không làm Bàn Việc thoát, kể cả bản mới của lượt sau dấu
            if not isinstance(e, ValueError):
                ghi_tram_log('vao-ca: %s %s: %s' % (t['ten'], type(e).__name__, e))
            print('Tác nhân %s không vào ca: %s.' % (t['ten'], e))
            st['loi_ca'].append('%s: %s' % (t['ten'], e))
            continue
        th = threading.Thread(target=tram.chay, daemon=True, args=(c['thu_muc'], t['ten'], claude),
                              kwargs=dict(ghi=ghi_cua(t['ten']), chung=chung, vai=t['vai'], vai_ds=vai_ds, nha=nha, **kw))
        th.start()
        st['luong'].append(th)
        st['vao'].append(t)
    if lo is not None and not st['luong']:
        lo.loi_ca = '; '.join(st['loi_ca'])[:300]
    giao_dien.S['tro_ly'] = bool(st['luong'])


def chay_ca(c, nen=False, vua_cai=False, luot=None):
    """Cho từng tác nhân vào ca (khi Claude sẵn sàng, xem nhip_tro_ly), rồi trực: giao diện, gửi, Drive, kể về máy chủ, cập nhật.
    luot: tệp lượt khi đây là bản mới của một lượt thay (contracts/tep-lenh-thay-ban.md mục 4 bước 6-7, giao ước FR-034, FR-035):
    trước dấu "đã lên" không nhận việc nào; lượt tự lo Claude và trợ lý vào ca chỉ sau dấu (vào ca sớm hay muộn không thuộc bất biến, X1)."""
    if luot:
        tram.NGUNG_NHAN.set()       # trước dấu "đã lên" không nhận việc nào (B7)
    lo = giao_dien.S.get('lo_claude')       # không có Claude Code thì Bàn Việc vẫn chạy: gửi, lấy giấy tờ, sổ sách, cập nhật đều không cần trợ lý
    if lo is not None:
        lo.dat_thu_muc(c['thu_muc'])
    chung = c.get('chung') if c.get('chung') and os.path.isdir(c['chung']) else None
    khoa = threading.Lock()

    def ghi_cua(ten):
        def ghi(s):
            with khoa:
                giao_dien.ghi(ten, s)
        return ghi
    ds = danh_sach_tac_nhan(c)
    st = {'luong': [], 'vao': [], 'loi_ca': [], 'da_vao': False}
    luong, vao = st['luong'], st['vao']
    vai_ds = sorted({t['vai'] for t in ds if t['vai']})
    nha = tram.nha_may()
    try:
        bat_luat_ky_nang(c['thu_muc'], lambda: tram.dat_khoi_dau(c['thu_muc'], chung, vai_ds, nha))
    except Exception as e:
        print('Không bật được phần luật và kỹ năng công ty: %s' % e, flush=True)
    try:                       # B65: giao việc qua kênh bàn (máy chủ quyết, bàn chỉ chở tin)
        giao_dien.S['giao_viec'] = gv = giao_viec.GiaoViec(c['thu_muc'])
        threading.Thread(target=giao_viec.vong, args=(gv,), daemon=True).start()
    except Exception as e:
        print('Không bật được phần giao việc: %s' % e, flush=True)
    try:                       # B73: nhắn tin giữa các bàn, luôn qua máy chủ
        giao_dien.S['tin_nhan'] = tn = tin_nhan.TinNhan(c['thu_muc'])
        threading.Thread(target=tin_nhan.vong, args=(tn,), daemon=True).start()
    except Exception as e:
        print('Không bật được phần nhắn tin: %s' % e, flush=True)
    try:                       # B133: video hướng dẫn lần đầu mở Bàn Việc (máy chủ chọn video, giữ sổ xem xong)
        giao_dien.S['video_dau'] = vd = video_dau.VideoDau(thu_muc=c['thu_muc'])
        threading.Thread(target=video_dau.vong, args=(vd,), daemon=True).start()
    except Exception as e:
        print('Không bật được phần video hướng dẫn: %s' % e, flush=True)
    try:                       # B80: xin xem tài liệu thuộc bộ phận khác, luôn qua máy chủ
        giao_dien.S['xin_tl'] = xt = xin_tai_lieu.XinTaiLieu(c['thu_muc'])
        threading.Thread(target=xin_tai_lieu.vong, args=(xt,), daemon=True).start()
    except Exception as e:
        print('Không bật được phần xin tài liệu: %s' % e, flush=True)
    try:                       # B87: theo dõi tài liệu đã đẩy lên Drive (máy chủ ghi theo-doi.json, bàn chỉ đọc)
        giao_dien.S['theo_doi'] = theo_doi.TheoDoi(c['thu_muc'])
    except Exception as e:
        print('Không bật được phần theo dõi tài liệu: %s' % e, flush=True)
    try:   # đặt ngay khi đăng nhập, trước cả khi tác nhân vào ca: mọi trợ lý mở trên máy đều đọc quy tắc công ty trước
        if tram.dat_khoi_dau(c['thu_muc'], chung, vai_ds, nha):
            print('Đã đặt quy tắc công ty cho mọi trợ lý trên máy này (Claude, Codex, Gemini).', flush=True)
    except OSError as e:
        print('Không đặt được quy tắc công ty: %s' % e, flush=True)
    if not luot:                    # bản mới của lượt: trợ lý vào ca sau dấu, ở vòng mỗi giây
        nhip_tro_ly(st, c, ds, chung, vai_ds, nha, ghi_cua, lo)
    print('Bàn Việc đang trực cho thư mục %s với %d trợ lý.' % (c['thu_muc'], len(luong)))
    tram.don_phieu(c['thu_muc'])
    giao_dien.S['ban_da_xem'] = ban_da_xem(vua_cai)

    def da_hieu():
        if ghi_da_xem():
            giao_dien.S['ban_da_xem'] = tram.PHIEN_BAN
    giao_dien.S['da_hieu'] = da_hieu
    giao_dien.khoa.NHO['goc'] = GOC                 # B34: nhận lại phiên nhớ trước khi mở cửa sổ, để cửa sổ đầu tiên vào thẳng
    giao_dien.khoa.nap_nho(c['thu_muc'])
    giao_dien.S['co_khay'] = os.path.join(GOC, 'da-bao-khay')    # B34: đã nhắc "Bàn Việc vẫn chạy ở đây" một lần trên máy này
    cong = giao_dien.bat(c['thu_muc'], vao, luong, chung or '')
    dong_cho()
    if not cong:
        print('Không mở được giao diện: chỗ Bàn Việc dùng trên máy này đang bị chương trình khác giữ. Bàn Việc vẫn trực.')
    elif not nen:   # tự chạy lúc bật máy thì trực ngầm; bấm đúp BanViec.exe để mở cửa sổ
        giao_dien.mo_cua_so(cong)
    if cong:
        ghi_da_len()
        if luot and not _xoa_luot():
            ghi_tram_log('luot: đã lên nhưng không xoá được luot-thay.json, vẫn nhận việc (G2)')
    if luot and not cong:
        ghi_tram_log('luot: giao diện không lên, không ghi dấu; người canh quay về bản trước')
    elif luot:
        tram.NGUNG_NHAN.clear()
        lo = bat_lo_claude()        # sau dấu: lượt tự lo Claude (B23-1) như lần mở thường; chưa đăng nhập Claude không chặn dấu (B8)
        if lo is not None:
            lo.dat_thu_muc(c['thu_muc'])
    if quay_ve_hien():
        giao_dien.ghi('tram', 'Bản mới chưa chạy được trên máy này, đã báo người điều hành.')
    giao_dien.S['tim_chung'] = lambda: tim_chung(c['thu_muc'], giao_dien.S.get('chung') or '')

    def luu_chung(duong):
        """Người dùng chỉ chỗ thư mục Chung bằng tay: kiểm, dùng ngay, và ghi vào tram.json để lần mở sau khỏi chỉ lại."""
        p = nhan_chung(duong)
        c['chung'] = p
        try:
            gat.ghi_json(CAU_HINH, c, bak=True, ma_hoa='utf-8', ensure_ascii=False, indent=1)
        except OSError:
            pass
        return p
    giao_dien.S['luu_chung'] = luu_chung
    may_nay = None
    giao_dien.khoa.nhan_phien(os.path.join(GOC, 'phien.tam'))       # vừa tự thay bản mới: người đang dùng không phải đăng nhập lại

    def cap_nhat_ngay():
        """Người dùng bấm Cập nhật: qua bước dừng rồi thay bản mới, chạy lại ngầm; trang đang mở tự tải lại khi bản mới lên.
        Lời đáp giữ tới khi bước dừng xong; lần bấm khi đang có lượt thì nhập lượt đó."""
        return lam_cap_nhat(lambda: ban_moi(giao_dien.S.get('chung') or chung, c['thu_muc']), c['thu_muc'])
    giao_dien.S['cap_nhat'] = cap_nhat_ngay
    kho = giu_tam.kho_tam(c['thu_muc']) if not luot or cong else None     # bản mới của lượt chưa có dấu: không Gửi, không Drive, không việc nền dài (B7)
    n = don_tam_vao_ca(c['thu_muc'], kho)
    if n:
        ghi_tram_log('don-tam: %d tệp tạm sót của lần tắt ngang trước' % n)
    if kho:   # giữ tạm mỗi file vừa lưu trên chính máy này: lỡ xoá trước khi kịp về máy chủ vẫn lấy lại được
        try:
            gt = giao_dien.S['giu_tam'] = giu_tam.GiuTam(c['thu_muc'], kho)
            threading.Thread(target=gt.vong, daemon=True, kwargs={'on': lambda: (giao_dien.xem_may_chu()[1] or 10 ** 9) < 900,
                                                                   'ghi': lambda s: giao_dien.ghi('tram', s)}).start()
        except Exception as e:
            print('Không bật được giữ tạm file trên máy này: %s' % e, flush=True)
        try:   # bản 40: thôi tự chép file ngoài thư mục làm việc (lấy nhầm giấy tờ riêng); bỏ các bản đã chép, gốc để nguyên
            n = ngoai.don_sach(c['thu_muc'], os.path.join(os.path.dirname(os.path.dirname(kho)), 'ngoai', os.path.basename(kho) + '.json'))
            if n:
                giao_dien.ghi('tram', 'Đã bỏ %d bản chép file ngoài thư mục làm việc (Ngoai-thu-muc); file gốc để nguyên' % n)
        except Exception as e:
            print('Không dọn được Ngoai-thu-muc: %s' % e, flush=True)
    # B43: không còn thư mục "Gửi lên máy chủ" (hop_gui) hay kéo Drive về thư mục làm việc (drive_ban): hệ thống không tự lấy file của
    # người dùng. Người dùng tự đẩy file lên thư mục Drive của mình (nút Mở Drive); máy chủ chỉ kéo từ Drive.
    if not luot or cong:   # B44: kênh mạng nội bộ chở hộp thư, Chung\Claude và Tai-lieu-nhan; không chở file người dùng
        dd = {'doi_duong': lambda lan: may_cai.chon_duong(c['thu_muc'], lan)} if os.name == 'nt' and not la_may_chu() else {}   # B155: LAN thông thì dừng Syncthing đi kèm
        threading.Thread(target=kenh.chay, args=(c['thu_muc'],), kwargs={'ghi': ghi_tram_log, **dd}, daemon=True).start()
        if os.name == 'nt' and not la_may_chu():   # B264: bàn chưa có tài khoản nối từ xa bằng mã máy qua Syncthing đi kèm, người điều hành duyệt
            threading.Thread(target=noi_xa.vong, args=(c['thu_muc'], lambda: giao_dien.khoa.doc(c['thu_muc'])),
                             kwargs={'ghi': ghi_tram_log}, daemon=True).start()
    try:      # bản 63: tự cài Google Drive for desktop, chờ đăng nhập một lần, chờ thư mục bàn hiện trên ổ (thẻ Chuẩn bị máy làm việc)
        if luot and not cong:
            raise _ChuaLen()
        bat_lo_drive(c['thu_muc'])
    except _ChuaLen:
        pass
    except Exception as e:
        print('Không bật được phần chuẩn bị máy làm việc: %s' % e, flush=True)
    if cong:  # biểu tượng ở khay cạnh đồng hồ: bấm là mở cửa sổ Bàn Việc
        def thoat():    # menu bấm phải ở khay: thoát hẳn, không chạy nền nữa (mở lại BanViec.exe là chạy lại)
            giao_dien.ghi('tram', 'Thoát Bàn Việc từ biểu tượng ở khay')
            khay.tat()
            os._exit(0)
        khay.bat('Bàn Việc ' + (giao_dien.S.get('ten') or ''), lambda man='': giao_dien.mo_cua_so(cong, man), bao_nen=bool(nen), thoat=thoat)
        giao_dien.S['tat_khay'] = khay.tat
    dem, d_cu, ke_cu, tt_khay, noi_cu = 0, None, None, 'thuong', True
    try:
        while True:
            time.sleep(1)
            dem += 1
            if cong:    # B54: biểu tượng khay theo tình hình, xét lại 5 giây một lần; nhịp mỗi giây để bản "đang làm" nhấp nhẹ
                try:
                    if dem % 5 == 1:
                        tt_khay = khay_tt(c['thu_muc'])
                    khay.nhip(tt_khay)
                except Exception:
                    pass
            if not luot or cong:    # bản mới của lượt mà giao diện không lên: không dấu, không trợ lý; người canh quay về
                nhip_tro_ly(st, c, ds, chung, vai_ds, nha, ghi_cua, lo)
            ke = lo.ke() if lo is not None else None
            if ke != ke_cu and d_cu is not None:      # trạng thái Claude đổi: kể về máy chủ ngay, không chờ lượt mỗi phút
                try:
                    may_nay = ghi_may_nay(c['thu_muc'], may_nay_gon(dict(d_cu, claude=ke)), may_nay)
                except Exception:
                    pass
            ke_cu = ke
            if cong and os.name == 'nt' and dem % 3 == 0:    # B34: bấm X chỉ đóng cửa sổ, Bàn Việc ở lại khay; lần đầu nhắc một dòng
                try:
                    giao_dien.canh_cua_so(giao_dien.tim_cua_so() is not None, lambda: khay.bao(*giao_dien.BAO_KHAY))
                except Exception:
                    pass
            if cong and dem % 5 == 4:    # B24 FR-030: thông báo khay khi góp ý được trả lời, việc xong, việc bị trả lại
                try:
                    xong = giao_dien._viec(os.path.join(c['thu_muc'], tram.HOP_THU, 'viec-xong'), 'xong')[1]
                    tn = giao_dien.S.get('tin_nhan')
                    tb = vong_khay(_KHAY, su_viec_khay(gop_y.xem(c['thu_muc']), xong, tn.tom() if tn else None), time.time(), _tien_canh())
                    if tb:
                        khay.bao(*tb)
                except Exception:
                    pass
            if dem % 60 == 3:    # B49: ai sửa .stignore thì ghi lại; tệp không phải tin nhắn trong _hop-thu thì không gửi, báo bỏ vào Drive
                try:
                    if may_cai.dat_stignore(c['thu_muc']) != 'dung':
                        ghi_tram_log('stignore: da-ghi-lai')
                    la = may_cai.tep_la_hop(c['thu_muc'])
                    if la and la != _SK.get('hop_la'):
                        giao_dien.ghi('tram', '%s (%s)' % (may_cai.BO_FILE_VAO_DRIVE, ', '.join(la[:3])))
                    _SK['hop_la'] = la
                except Exception:
                    pass
            if dem % 60 == 5:    # mỗi phút: kể về máy chủ máy này đang thấy gì (đã thấy thư mục Chung chưa, vì sao chưa)
                try:
                    duong, tuoi, ly_do = giao_dien.xem_may_chu()
                    vd = gop_van_de(suc_khoe.kiem(c['thu_muc'], None, tuoi is not None, nho=_SK))
                    giao_dien.S['van_de'] = vd
                    d = {'phien_ban': tram.PHIEN_BAN, 'may': os.environ.get('COMPUTERNAME', '')[:40], 'thu_muc': c['thu_muc'][:200], 'chung': duong[:200], 'thay': tuoi is not None, 'ly_do': ly_do[:80],
                         'van_de': suc_khoe.ma_gui(vd)}
                    ld = giao_dien.S.get('lo_drive')
                    x = ld.ma_xac_minh() if ld else ''
                    if x:           # B36: mã xác minh Gmail đọc được trong thư mục bàn trên ổ Drive (bàn tự đăng ký, máy chủ so với mã băm)
                        d['xac_minh'] = x
                    gv = giao_dien.S.get('giao_viec')
                    if gv:          # B71: giao việc đang đi đường nào (lan / hop-thu / chua-noi), lần cuối nhận danh sách việc
                        d['giao'] = dict(gv.chan_doan(), mo=time.time() - giao_dien.S.get('xem_luc', 0) <= 90)   # cửa sổ đang mở: màn Quản lý ghi máy đang mở
                    qv = quay_ve_hien()
                    if qv:          # B27: vừa quay về bản cũ, kể về máy chủ (FR-015, contracts/may-nay-quay-ve.md)
                        d['quay_ve'] = qv
                    if giao_dien.S.get('ban_moi_so') and time.time() - giao_dien.S.get('xem_luc', 0) <= 30:
                        d['cho_cap_nhat'] = True     # B60: có bản mới mà cửa sổ đang mở: kể để phòng phát hành thử nói "chờ cập nhật vì đang mở"
                    cn = ly_chua_len(giao_dien.S)
                    if cn:          # B83: chưa lên bản mới vì sao, cho thẻ bàn và mục Cần để ý ở trang điều hành
                        d['cap_nhat'] = cn
                    d_cu = dict(d, **({} if d['thay'] else {'canh': chung_gan(c['thu_muc'])[:200], 'nha': [p[:200] for p in chung_trong_nha()]}))
                    may_nay = ghi_may_nay(c['thu_muc'], may_nay_gon(dict(d_cu, **({'claude': ke} if ke is not None else {}))), may_nay)
                except Exception:
                    pass
            noi = bool(kenh.KT.get('noi'))
            if xet_ban(giao_dien.S, dem, time.time()) or (noi and not noi_cu):   # B83: cửa sổ vừa mở hay vừa nối lại công ty thì xét ngay
                p = ban_moi(giao_dien.S.get('chung') or chung, c['thu_muc'])
                giao_dien.S['ban_moi'] = bool(p) and time.time() >= giao_dien.S.get('ban_moi_tu', 0)
                giao_dien.S['ban_moi_gi'] = ban_moi_gi(p) if p else []
                giao_dien.S['ban_moi_so'] = ban_moi_so(p) if p else 0
                giao_dien.S['bat_buoc'] = bool(p) and ban_bat_buoc(p)
                dang_tai(giao_dien.S, p, kenh.KT.get('ban_moi'), time.time())
                # không ai mở cửa sổ và đã rảnh: tự thay qua bước dừng. Cửa sổ đang mở thì trang hiện dải Cập nhật ngay / Để sau (B60, tu_cap_nhat)
                if p:
                    tu_cap_nhat(p, c['thu_muc'])
            noi_cu = noi
    except KeyboardInterrupt:
        print('Bàn Việc dừng.')
    return 0




if __name__ == '__main__':
    sys.exit(main())
