# -*- coding: utf-8 -*-
"""Giữ quy tắc ghi an toàn của máy chủ và Bàn Việc (B22 T013, C1: phần van-phong và cong-cu/phat-hanh.py ở PR B22-1, phần tram/ ở PR B22-2).

1. Mọi chỗ mở tệp để ghi, đổi tên, chép, dời, liên kết, ghi zip trong mã máy chủ đi qua thienkhu/ghi_an_toan.py, trong mã Bàn Việc đi qua
   tram/ghi_an_toan.py (bộ chuyển riêng, không dùng chung mã với máy chủ); chỗ nào còn gọi thẳng phải
   nằm trong DUOC (tệp, hàm bao lời gọi, đúng chữ của LỜI GỌI theo ast.unparse, số lần trong hàm đó, lý do): chép vào tệp tạm rồi thay_tam, đổi
   tên một bước cùng ổ bằng os.replace / os.rename (hạng C), mã riêng của lính canh, hay nhật ký xoay vòng (hạng L) theo data-model.md §3. Xét
   từng lời gọi, không theo cả dòng: một lời gọi được phép không che lời gọi khác cùng dòng (review Codex gói 2 mục 10), không miễn được lời
   gọi giống hệt ở hàm khác hay lần thêm ở cùng hàm (Codex 2b mục 8). Chế độ mở không biết (biến) thì coi là ghi; lời gọi đọc kiểu đó nằm
   trong DOC_MO. Chỗ ghi mới chưa xếp hạng thì bài hỏng.
   Không bao giờ miễn: shutil.move (đổi tên hỏng thì nó chép vào tên đích rồi xoá nguồn: bị giết giữa chừng để lại đích dở) và chép đè thẳng
   lên đích thật (gói 2 mục 1, 2).
   Quét mọi tệp .py/.pyw của van-phong (trừ NGOAI, có lý do), cong-cu/phat-hanh.py và tram/ (FR-035).
2. Hằng đường dẫn sổ quan trọng (hạng Q) không còn bị open()/json.load thẳng: đọc qua doc_json (cả hai bộ chuyển).
3. Mọi sổ Q trong Nhat-ky có trong hằng TEP_Q của bước phục hồi; phuc_hoi.py không nhắc thư mục nhân viên.
Chỉ đọc mã nguồn (cây cú pháp ast, không dò theo dòng chữ), không chạy gì. Chạy riêng: python van-phong/test_server.py test_quy_tac_ghi"""
import re

from khung import *  # noqa: F401,F403

_HAM_GHI = {'os.replace', 'os.rename', 'os.renames', 'os.link', 'os.symlink', 'os.truncate',
            'shutil.copyfile', 'shutil.copy2', 'shutil.copy', 'shutil.move', 'shutil.copytree'}
_PHUONG_THUC_GHI = ('write_text', 'write_bytes', 'touch', 'hardlink_to', 'symlink_to', 'link_to')   # pathlib.Path
_HAM_MO = {'open', 'io.open', 'os.fdopen', 'codecs.open', 'gzip.open', 'bz2.open', 'lzma.open', 'tarfile.open'}   # chế độ ở đối số thứ hai
_CO_GHI = {'O_WRONLY', 'O_RDWR', 'O_CREAT', 'O_APPEND', 'O_TRUNC', 'O_EXCL'}
_LA_CHE_DO = re.compile(r'^[rwxabtU+]+$')


def _ten_ham(f):
    """Tên chấm của chỗ được gọi: open, os.replace, zf.open, zipfile.ZipFile; phần không phải tên thì là '?'."""
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute):
        return _ten_ham(f.value) + '.' + f.attr
    return '?'


def _hang(m):
    """Chế độ mở: chuỗi khi là hằng chuỗi, None khi không có hay là hằng khác chuỗi, '?' khi là biểu thức (không biết, coi là ghi)."""
    if m is None or (isinstance(m, ast.Constant) and not isinstance(m.value, str)):
        return None
    return m.value if isinstance(m, ast.Constant) else '?'


def _che_do(c, ten):
    """Chế độ mở của một lời gọi open: mode= trước; hàm mở của mô-đun (open, io.open, os.fdopen...) lấy đối số thứ hai; phương thức .open của
    đối tượng (Path.open có chế độ ở đối số đầu, ZipFile.open ở đối số thứ hai) lấy đối số đầu khi nó là hằng chuỗi dạng chế độ, '?' khi nó là
    biểu thức duy nhất (không biết là Path.open(chế độ) hay zf.open(tên): coi là ghi, lời gọi đọc kiểu đó phải nằm trong DOC_MO), không thì
    đối số thứ hai (review Codex 2b mục 8)."""
    k = next((k.value for k in c.keywords if k.arg == 'mode'), None)
    if k is not None:
        return _hang(k)
    if ten in _HAM_MO:
        return _hang(c.args[1]) if len(c.args) >= 2 else None
    a = c.args[0] if c.args else None
    if isinstance(a, ast.Constant) and isinstance(a.value, str) and _LA_CHE_DO.match(a.value):
        return a.value
    if len(c.args) == 1 and not isinstance(a, ast.Constant):
        return '?'
    return _hang(c.args[1]) if len(c.args) >= 2 else None


def _ghi_theo_che_do(m):
    return m is not None and (m == '?' or any(ch in m for ch in 'wax+'))


def _la_ghi(c):
    ten = _ten_ham(c.func)
    cuoi = ten.rsplit('.', 1)[-1]
    la_pt = isinstance(c.func, ast.Attribute)
    if ten in _HAM_GHI or (la_pt and cuoi in _PHUONG_THUC_GHI):
        return True
    if ten == 'os.open':                           # cờ ghi trong đối số thứ hai; cờ không phải tên O_* (biến) thì coi là ghi
        co = c.args[1] if len(c.args) >= 2 else next((k.value for k in c.keywords if k.arg == 'flags'), None)
        ten_co = {n.attr if isinstance(n, ast.Attribute) else n.id for n in ast.walk(co) if isinstance(n, (ast.Attribute, ast.Name))} if co else set()
        return bool(ten_co & _CO_GHI) or not any(t.startswith('O_') for t in ten_co)
    if la_pt and cuoi in ('rename', 'replace') and len(c.args) == 1 and not c.keywords:
        return True                                # Path.rename(đích) / Path.replace(đích); str.replace cần hai đối số
    if cuoi in ('open', 'fdopen'):                 # open, io.open, os.fdopen, Path.open, zf.open, tarfile.open: ghi khi chế độ có w, a, x, +
        return _ghi_theo_che_do(_che_do(c, ten))
    if cuoi == 'ZipFile':
        m = _hang(c.args[1]) if len(c.args) >= 2 else _hang(next((k.value for k in c.keywords if k.arg == 'mode'), None))
        return m is not None and (m == '?' or m[:1] in ('w', 'a', 'x'))
    return False


def cho_ghi(nguon):
    """[(dòng, chỗ, chữ lời gọi theo ast.unparse)] của mọi lời gọi mở tệp để ghi, đổi tên, chép, dời, liên kết, ghi zip trong một mã nguồn;
    chỗ là vị trí logic: tên lớp và hàm bao lời gọi (Lop.ham, ham.ham_trong), '<mo-dun>' ở mức mô-đun."""
    ra = []

    def di(n, cho):
        for c in ast.iter_child_nodes(n):
            if isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                di(c, cho + [c.name])
                continue
            if isinstance(c, ast.Call) and _la_ghi(c):
                ra.append((c.lineno, '.'.join(cho) or '<mo-dun>', ast.unparse(c)))
            di(c, cho + ['<lambda>'] if isinstance(c, ast.Lambda) else cho)
    di(ast.parse(nguon), [])
    return sorted(ra)


def chua_xep(rel, nguon, duoc=None):
    """(['tệp:dòng: lời gọi trong chỗ, n lần' chưa xếp hạng], {chỉ số mục đã khớp}): các lời gọi cùng tệp, cùng chỗ, cùng chữ gộp lại; nhóm
    khớp một mục (tệp, chỗ, lời gọi, số lần, lý do) khi đúng cả bốn: thêm một lời gọi giống hệt ở hàm khác hay ở cùng hàm đều làm bài hỏng."""
    duoc = DUOC + DOC_MO if duoc is None else duoc
    nhom = {}
    for i, cho, goi in cho_ghi(nguon):
        nhom.setdefault((cho, goi), []).append(i)
    la, dung = [], set()
    for (cho, goi), dong in sorted(nhom.items(), key=lambda x: x[1][0]):
        k = [j for j, d in enumerate(duoc) if d[:3] == (rel, cho, goi)]
        if k and duoc[k[0]][3] == len(dong):
            dung.add(k[0])
        else:
            la.append('%s:%s: %s trong %s, %d lần%s' % (rel, ','.join(map(str, dong)), goi, cho, len(dong),
                                                       ' (mục ghi %d lần)' % duoc[k[0]][3] if k else ''))
    return la, dung


# (tệp tính từ gốc repo, chỗ = hàm bao lời gọi, chữ lời gọi theo ast.unparse, số lần trong chỗ đó, lý do theo data-model.md §3)
DUOC = (
    ('van-phong/canh-gac.pyw', 'ghi_trang_thai', "open(tam, 'w', encoding='utf-8')", 1,
     'lính canh: tên tạm cố định tin-hieu-song.json.tmp, flush + fsync (mã riêng)'),
    ('van-phong/canh-gac.pyw', 'ghi_trang_thai', 'os.replace(tam, TRANG_THAI)', 1, 'lính canh: thay sau fsync'),
    ('van-phong/canh-gac.pyw', 'log', "os.replace(LOG, LOG + '.1')", 1, 'nhật ký lính canh xoay vòng (L)'),
    ('van-phong/canh-gac.pyw', 'log', "open(LOG, 'a', encoding='utf-8')", 1, 'nhật ký lính canh nối dòng (N, không đồng bộ đĩa)'),
    ('van-phong/canh-gac.pyw', 'mot_nhip', "open(BEAT, 'w')", 1, 'canh-gac.beat: chỉ xét giờ sửa (L)'),
    ('van-phong/thienkhu/khoi_phuc.py', 'lay_ban', "shutil.copy2(os.path.join(kho, v['tep']), tam)", 1, 'chép vào tệp tạm (tên ten_tam) rồi thay_tam'),
    ('van-phong/thienkhu/ky_nang.py', 'chep', 'shutil.copyfile(os.path.join(nguon, rel), d)', 1,
     'dựng trong thư mục tạm ten_tam(thu_muc=True) rồi thay_tam'),
    ('van-phong/thienkhu/ky_nang.py', 'nhan', "open(d, 'w', encoding='utf-8', newline='')", 1, 'dựng trong thư mục tạm rồi thay_tam'),
    ('van-phong/thienkhu/kho_ky_nang.py', 'phat_hanh', "open(p, 'w', encoding='utf-8', newline='')", 1, 'B46: dựng phiên bản mới trong thư mục tạm rồi thay_tam'),
    ('van-phong/thienkhu/lay_lai.py', '_dat', 'os.rename(tam, dich)', 2, 'đặt tên không đè cho bản chép đã fsync (C)'),
    ('van-phong/thienkhu/lay_lai.py', 'chep_lai', 'shutil.copy2(ban, tam)', 1,
     'chép vào tệp tạm (.dang-ghi, hay .stversions khi chưa đặt chỗ) rồi dong_bo'),
    ('van-phong/thienkhu/may_chu/an_giang.py', 'ag_nhap_cu', "os.replace(AG_CU, AG_CU[:-len('.json')] + '.da-nhap.json')", 1,
     'đổi tên dấu app cũ sau khi nhập (C)'),
    ('van-phong/thienkhu/may_chu/cap_nhat.py', '_so_kiem', "open(os.path.join(LOG_DIR, KIEM_LOG), 'wb')", 1,
     'nhật ký tiến trình con của lượt kiểm, mở lại mỗi lượt (L)'),
    ('van-phong/thienkhu/may_chu/cap_nhat.py', 'ghi_luot', "open(p, 'a', encoding='utf-8')", 1,
     'B125: sổ lượt tự cập nhật nối dòng JSONL (N, như nhật ký); quá 512 KB thì giữ 1000 dòng cuối bằng ghi_de'),
    ('van-phong/thienkhu/may_chu/phat_hanh.py', '_chay_phat_hanh', "open(os.path.join(LOG_DIR, SO_LOG), 'wb')", 1,
     'nhật ký tiến trình con của lượt phát hành, mở lại mỗi lượt (L)'),
    ('van-phong/thienkhu/may_chu/chia_se.py', '_tam_cua', 'os.link(nguon, tam)', 1, 'liên kết cứng vào tệp tạm rồi thay_tam'),
    ('van-phong/thienkhu/may_chu/chia_se.py', '_tam_cua', 'shutil.copy2(nguon, tam)', 1, 'chép vào tệp tạm rồi thay_tam'),
    ('van-phong/thienkhu/nhat_ky_nhan.py', 'So.ghi', "open(self._p(ngay), 'a', encoding='utf-8', newline='\\n')", 1,
     'B87: sổ nhận nối dòng JSONL mỗi ngày (N, như nhật ký); dòng cụt cuối tệp bị bỏ khi đọc'),
    ('van-phong/thienkhu/ocr.py', '_kin_hong', 'os.rename(NHO_KIN + duoi, ten + duoi)', 1, 'giữ ngăn kín hỏng dưới tên khác (C)'),
    ('van-phong/thienkhu/ocr.py', 'xep', 'os.replace(p, dich)', 1, 'dời tệp lạ khỏi ngăn nhớ, đã kiểm đích chưa có (C)'),
    ('van-phong/thienkhu/phien_ban.py', '_chep', 'shutil.copy2(p, tam)', 1, 'chép vào tệp tạm rồi so mã băm, thay_tam'),
    ('van-phong/thienkhu/phong/drive.py', 'TaiLieuDrive._rut', 'os.replace(os.path.join(goc, rel), den)', 1,
     'dời bản bị rút vào Rut: đổi tên một bước (C)'),
    ('van-phong/thienkhu/phong/so_sach.py', 'giu', 'shutil.copyfile(os.path.join(goc, rel), tam)', 1, 'chép vào tệp tạm rồi thay_tam'),
    ('van-phong/thienkhu/seo_plugin.py', 'chay', "open(ra_tep, 'wb')", 1,
     'B144: stdout của script kiểm nhỏ claude-seo vào Nhat-ky/seo/ngay (L: kết quả đọc lại được, hỏng thì lượt sau chạy lại; không phải sổ)'),
    ('van-phong/thienkhu/reels.py', '_ghep_giong', "wave.open(ra, 'wb')", 1, 'B243: voice.wav trong thư mục làm việc mkdtemp riêng của lượt dựng, xoá khi xong; không phải dữ liệu'),
    ('van-phong/thienkhu/reels.py', 'dung', 'shutil.copytree(goc, trang)', 1, 'B243: dựng trong thư mục làm việc mkdtemp riêng của lượt dựng, xoá khi xong; không phải dữ liệu'),
    ('van-phong/thienkhu/reels.py', 'dung', "shutil.copy2(p, os.path.join(trang, 'anh'))", 1, 'B243: dựng trong thư mục làm việc mkdtemp riêng của lượt dựng, xoá khi xong; không phải dữ liệu'),
    ('van-phong/thienkhu/reels.py', 'dung', "open(os.path.join(trang, tep_logo), 'wb')", 1, 'B243: dựng trong thư mục làm việc mkdtemp riêng của lượt dựng, xoá khi xong; không phải dữ liệu'),
    ('van-phong/thienkhu/reels.py', 'dung', 'os.link(ffmpeg, moi)', 1, 'B243: ffmpeg mang đúng tên "ffmpeg" trong thư mục làm việc mkdtemp (engine gọi theo tên), xoá khi xong'),
    ('van-phong/thienkhu/reels.py', 'dung', 'shutil.copy2(ffmpeg, moi)', 1, 'B243: như trên, khi không tạo được liên kết cứng thì chép'),
    ('van-phong/thienkhu/reels.py', 'dung', "open(os.path.join(tam, 'loi.json'), 'w', encoding='utf-8')", 1, 'B243: dựng trong thư mục làm việc mkdtemp riêng của lượt dựng, xoá khi xong; không phải dữ liệu'),
    ('van-phong/thienkhu/reels.py', 'dung', "open(os.path.join(trang, 'du-lieu.js'), 'w', encoding='utf-8', newline='\\n')", 1, 'B243: dựng trong thư mục làm việc mkdtemp riêng của lượt dựng, xoá khi xong; không phải dữ liệu'),
    ('van-phong/thienkhu/reels.py', 'dung', "open(os.path.join(tam, 'ev.json'), 'w', encoding='utf-8')", 1, 'B243: dựng trong thư mục làm việc mkdtemp riêng của lượt dựng, xoá khi xong; không phải dữ liệu'),
    ('van-phong/thienkhu/tai_lieu.py', 'xep', 'shutil.copyfile(nguon, tam)', 1, 'chép vào tệp tạm rồi so mã băm, thay_tam'),
    ('van-phong/thienkhu/tai_lieu.py', 'sua', 'os.replace(nguon, dich)', 1, 'xếp tài liệu vào mục: đổi tên một bước (C)'),
    ('van-phong/thienkhu/vong.py', '_xoay.dich', "os.replace(cu, '%s.%d' % (duong, i + 1))", 1, 'server.log xoay vòng (L)'),
    ('van-phong/thienkhu/vong.py', '_xoay', "os.replace(duong, duong + '.0')", 1, 'server.log xoay vòng (L); B150: dời tệp chính trước tệp cũ'),
    ('van-phong/server.py', '<mo-dun>', "open(os.path.join(mc.nen.HERE, 'server.log.sap'), 'a')", 1,
     'faulthandler ghi thêm dấu vết lúc máy chủ chết cứng, chỉ là nhật ký (L)'),
    ('cong-cu/phat-hanh.py', 'lay_syncthing', "open(dich, 'wb')", 1, 'bung zip Syncthing vào tệp tạm ten_tam rồi thay_tam'),   # B49: trở lại
    ('cong-cu/phat-hanh.py', 'phat', 'shutil.copyfile(exe, tam)', 1, 'chép Tram.exe vào tệp tạm, so mã băm, fsync'),
    ('cong-cu/phat-hanh.py', 'phat', "open(tam, 'r+b')", 1, 'mở để fsync bản chép tạm'),
    ('cong-cu/phat-hanh.py', 'phat', 'os.replace(tam, dich)', 1, 'thay Tram.exe bằng bản chép đã fsync'),
    ('cong-cu/phat-hanh.py', 'goi_tai_ve', 'shutil.copyfile(ra, tam)', 1, 'chép tệp cài vào tệp tạm, so mã băm, thay_tam'),
    # Bàn Việc (data-model.md §3 bảng "Bàn Việc" và Ghi chú B2): tạm là gat.ten_tam(...) cạnh đích, rồi gat.thay_tam
    ('tram/cai_mot_tep.py', '_chep', 'shutil.copyfile(nguon, moi)', 1, 'chép vào tệp tạm, so mã băm, thay_tam (C)'),
    ('tram/drive_ban.py', 'tim_rclone', 'shutil.copyfile(nguon, tam)', 1, 'chép rclone.exe vào tệp tạm, so mã băm, thay_tam (C)'),
    ('tram/giao_dien.py', 'luu_gui', "open(tam, 'xb')", 1, 'tệp người dùng gửi: tạo tệp tạm mới rồi thay_tam(khong_de=True) (C)'),
    ('tram/giu_tam.py', 'GiuTam._cat', "open(tam, 'xb')", 1, 'bản giữ: tạo tệp tạm mới, băm, rồi thay_tam (C)'),
    ('tram/giu_tam.py', 'GiuTam.lay', 'shutil.copyfile(self._ban(sha), tam)', 1, 'bản lấy ra: chép vào tệp tạm rồi thay_tam(khong_de=True) (M)'),
    ('tram/hop_gui.py', 'chep_vao', "shutil.copytree(p, tam, ignore=shutil.ignore_patterns('~$*', '*.lnk', '*.url', '*.tmp', 'desktop.ini', 'Thumbs.db'))",
     1, 'chép thư mục vào thư mục tạm ten_tam(thu_muc=True) rồi thay_tam(khong_de=True) (C)'),
    ('tram/hop_gui.py', 'HopGui.gui', 'shutil.copy2(nguon, tam)', 1, 'chép vào tệp tạm rồi thay_tam (C)'),
    ('tram/hop_gui.py', 'HopGui.xong_rut', 'os.rename(src, dst)', 1, 'cất bản đã rút từ Gui-len (thư mục làm việc) về _Đã rút lại (%USERPROFILE%): đổi tên một bước, đích chưa có (C); khác ổ thì gat.chep'),
    ('tram/kenh.py', 'goi', "open(ra_tep, 'wb')", 1, 'kênh bàn (B44): tệp máy chủ trả vào tệp tạm ten_tam, so mã băm rồi thay_tam (C)'),
    ('tram/khoi_dong.py', 'tiep_quan', 'shutil.copyfile(sys.executable, tam)', 1, 'chép BanViec.exe vào tệp tạm rồi thay_tam (C)'),
    # B27 (đường lui khi thay bản): tệp lượt đổi tên thành kết quả; tệp chờ đã fsync qua _chep_kiem thành tệp chính (hỏng thì giữ tệp chờ để thử lại)
    ('tram/khoi_dong.py', '_doi_ten', 'os.replace(_o(a), _o(b))', 1, 'luot-thay.json thành luot-hong/het/khong-lui cạnh BanViec.exe: đổi tên một bước (C)'),
    ('tram/khoi_dong.py', '_thay_chinh', 'os.replace(cho, exe)', 1, '<TEN>.moi.exe (đã chép tạm, băm khớp, fsync) thành tệp chính: đổi tên một bước (C)'),
    ('tram/khoi_dong.py', '_canh', 'shutil.copyfile(sys.executable, tam)', 1, 'người canh chép bản trước vào tệp tạm, so mã băm, thay_tam (C)'),
    ('tram/khoi_dong.py', '_chep_kiem', 'shutil.copyfile(nguon, tam)', 1, 'chép vào tệp tạm, so mã băm, thay_tam (C)'),
    ('tram/khoi_dong.py', 'ghi_tram_log', "os.replace(p, p + '.cu')", 1, 'tram.log xoay vòng (L)'),
    ('tram/khoi_dong.py', '_noi_cua_so_lenh', "open('CONOUT$', 'w', encoding='utf-8', errors='replace')", 1,
     'cửa sổ lệnh của Windows, không phải tệp (L)'),
    ('tram/lo_claude.py', 'MayClaudeWindows.tai', "open(dich, 'wb')", 1,
     'tải vào thư mục tạm tam-claude của lượt cài; kiểm cỡ, SHA-256, chữ ký rồi mới chạy, không phải đích thật (C)'),
    ('tram/lo_claude.py', 'MayClaudeWindows.con_chay', "open(p, 'r+b')", 1,
     'mở r+b chỉ để thử tệp còn bị tiến trình giữ, không ghi gì (L)'),
    ('tram/luat_ky_nang.py', 'LuatKyNang._ghi_thu', 'os.rename(d, cu)', 1,
     'B46 phần B: dời bản đã kiểm cũ của một mục (bản chép của Bàn Việc trong %LOCALAPPDATA%) sang .cu: đổi tên một bước cùng ổ (C)'),
    ('tram/luat_ky_nang.py', 'LuatKyNang._ghi_thu', 'os.rename(tam, d)', 1,
     'B46 phần B: đặt thư mục tạm đã ghi đủ (ghi_de từng tệp) vào chỗ mục: đổi tên một bước cùng ổ, đích vừa dời đi (C)'),
    ('tram/lo_drive.py', 'tai_https', "open(dich, 'wb')", 1, 'tải về tệp tạm do người gọi đưa (gat.ten_tam), người gọi thay_tam (C)'),
    ('tram/lo_drive.py', '_doc_properties', 'shutil.copyfile(p, q)', 1, 'bản chép tạm chỉ để đọc CSDL Drive bị khoá, trong mkdtemp riêng, xoá ngay'),
    ('tram/lo_drive.py', '_doc_properties', "shutil.copyfile(p + '-wal', q + '-wal')", 1, 'như trên: tệp -wal đi kèm bản chép tạm'),
    ('tram/lo_drive.py', '_doc_goc_guong', 'shutil.copyfile(p, q)', 1, 'B63: như _doc_properties, bản chép tạm để đọc bảng roots khi CSDL Drive bị khoá'),
    ('tram/lo_drive.py', '_doc_goc_guong', "shutil.copyfile(p + '-wal', q + '-wal')", 1, 'như trên: tệp -wal đi kèm bản chép tạm'),
    ('tram/mot_tien_trinh.py', 'lay', "open(tep, 'a+b')", 1, 'tệp khoá một tiến trình: mở a+b (không cắt, không ghi nội dung) chỉ để giữ khoá một byte (L)'),
    ('tram/ngoai.py', 'Ngoai.luot', 'shutil.copy2(p, tam)', 1, 'chép vào tệp tạm rồi thay_tam (C)'),
    ('tram/gui_duyet.py', 'chuyen', 'os.rename(p, os.path.join(cho, ten))', 1,
     'B59: người dùng bấm Gửi sếp duyệt, chuyển file của chính họ sang 2_ChoDuyet trong thư mục bàn trên ổ Drive: đổi tên một bước cùng ổ, đích chưa có (C); Drive giữ mã file'),
    ('tram/ngoai.py', 'don_sach', 'os.rename(p, d)', 1, 'dời bản chép cũ ra ban-chep-cu: đổi tên một bước, đích chưa có (C); khác ổ thì gat.chep'),
    ('tram/ngoai.py', 'don_sach', "os.replace(so_file, so_file + '.da-don')", 1, 'đổi sổ đã dọn sang .da-don: đổi tên một bước (C)'),
    ('tram/tram.py', 'don_huy', 'os.rename(os.path.join(moi, f), os.path.join(tam, f))', 1, 'chuyển phiếu trong hộp thư: đổi tên một bước (C)'),
    ('tram/tram.py', 'nhan', 'os.rename(os.path.join(moi, f), os.path.join(cua_toi, f))', 1, 'nhận phiếu: đổi tên một bước (C)'),
    ('tram/tram.py', 'tra', 'os.rename(p, dich)', 1, 'trả phiếu đã ghi kết quả an toàn: đổi tên một bước (R10)'),
    ('tram/tram.py', '_zip', "zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED)", 1, 'dựng zip trong bộ nhớ (io.BytesIO), không ghi đĩa (L)'),
    ('tram/tram.py', 'mot_viec', "os.rename(p, os.path.join(hop, 'viec-moi', os.path.basename(p)))", 2,
     'trả phiếu về hàng chờ (vai bị gỡ; Claude chưa đăng nhập, spec 025 Q4): đổi tên một bước (C)'),
    ('tram/tram.py', 'tra_lai', 'os.rename(p, dich)', 1, 'chuyển phiếu: đổi tên một bước (C)'),
    ('van-phong/thienkhu/phong/facebook.py', 'chup', "open(ten + '.html', 'w', encoding='utf-8')", 1,
     'B95: trang HTML dùng một lần cho trình duyệt ẩn chụp thành PNG, tên riêng mỗi lần trong thư mục tạm ngoài kho, xoá ở finally (L)'),
)
# Lời gọi .open(<biểu thức>) một đối số mà bộ quét không biết chế độ (coi là ghi) nhưng thật ra là đọc; cùng dạng mục với DUOC
DOC_MO = (
    ('cong-cu/phat-hanh.py', 'lay_syncthing', 'zf.open(muc)', 1, 'đọc: ZipFile.open(tên thành phần), chế độ mặc định r'),   # B49: trở lại
    ('van-phong/thienkhu/ocr_tho.py', 'doc_easy', 'Image.open(p)', 1, 'đọc: PIL Image.open(đường dẫn ảnh)'),
    ('van-phong/thienkhu/ngan_hang.py', 'lay', 'mo.open(req, timeout=het_gio)', 1, 'đọc: urllib OpenerDirector.open, yêu cầu GET, không mở tệp'),
    ('tram/giao_dien.py', 'H.do_POST', 'webbrowser.open(link)', 1, 'đọc: mở trang trong trình duyệt, không mở tệp'),
    ('tram/giao_dien.py', '_mo_url', 'webbrowser.open(url)', 1, 'đọc: mở trang trong trình duyệt, không mở tệp'),     # B34: mo_cua_so tách phần mở ra _mo_url
    ('tram/giao_dien.py', 'mo_drive', 'webbrowser.open(URL_DRIVE)', 1, 'đọc: mở trang Drive trong trình duyệt, không mở tệp'),   # B43: nút Mở Drive
    ('tram/giao_dien.py', 'H.do_POST', 'webbrowser.open(URL_THUNG_RAC)', 1, 'đọc: mở trang Thùng rác của Drive trong trình duyệt, không mở tệp'),   # B53: lỡ xoá file
    ('tram/giao_dien.py', 'H.do_POST', "webbrowser.open('https://drive.google.com/file/d/%s/view' % x['tep'])", 1, 'đọc: mở file sếp gửi trên Drive trong trình duyệt bằng quyền Drive của người dùng, không mở tệp'),   # B59 phần 2
    ('tram/giao_dien.py', 'H.do_POST', "webbrowser.open('https://drive.google.com/file/d/%s/view' % b['tep'])", 1, 'đọc: mở file của việc được giao trên Drive trong trình duyệt bằng quyền Drive của người dùng, không mở tệp'),   # B65
    ('tram/lo_claude.py', 'MayClaudeWindows.tai', "mo.open(urllib.request.Request(url, headers={'User-Agent': 'BanViec'}), timeout=min(60, het_gio))", 1,
     'đọc: urllib OpenerDirector.open, yêu cầu GET, không mở tệp'),
    ('tram/lo_drive.py', 'MayWindows.mo_web', 'webbrowser.open(url)', 1, 'đọc: mở trang trong trình duyệt, không mở tệp'),
    ('tram/lo_drive.py', 'tai_https', "mo.open(urllib.request.Request(url, headers={'User-Agent': 'BanViec'}), timeout=60)", 1,
     'đọc: urllib OpenerDirector.open, yêu cầu GET, không mở tệp'),
    ('tram/ngoai.py', 'chu_nhay', 'z.open(n)', 1, 'đọc: ZipFile.open(tên thành phần), chế độ mặc định r'),
    ('van-phong/thienkhu/tai_lieu.py', '_xml', 'z.open(tt)', 1, 'đọc: ZipFile.open(ZipInfo), chế độ mặc định r'),
)
# tệp .py/.pyw của van-phong không quét, kèm lý do
NGOAI = {
    'van-phong/test_server.py': 'chạy bộ kiểm thử, không phải mã vận hành',
    'van-phong/src/build.py': 'dựng index.html lúc phát triển; máy host chỉ chạy build.py --check (cap_nhat.py), không ghi',
}
GAT = ('van-phong/thienkhu/ghi_an_toan.py', 'tram/ghi_an_toan.py')   # chính hai bộ chuyển ghi an toàn: không xét chỗ ghi của chúng (bài sổ Q vẫn quét)
# Hằng đường dẫn sổ quan trọng (hạng Q) của máy chủ: chỉ đọc qua ghi_an_toan.doc_json
HANG_Q = ('AG_FILE', 'GY_BAO_FILE', 'CS_FILE', 'DOI_MAY_FILE', 'LL_FILE', 'GD_FILE', 'QL_FILE', 'BT_FILE', 'DL_FILE', 'TL_CHO_FILE', 'TL_CHOT_FILE',
          'AI_FILE', 'LICH_FILE', 'KN_FILE', 'HOC_FILE', 'DRIVE_SO',   # DRIVE_SO: Luu-tru\_Drive\_so.json (review M v2 PHẢI SỬA 3)
          'CAU_HINH')   # Bàn Việc: khoi_dong.CAU_HINH (tram.json); sổ Q khác của Bàn Việc là thuộc tính đối tượng, giữ bởi bài của T010
# Sổ Q trong Nhat-ky (data-model.md §3b): mỗi tên một chỗ ghi bak=True
Q_NHAT_KY = ('an-giang.json', 'bao-thieu.json', 'chot-ngay.json', 'dieu-le-de-xuat.json', 'doi-may-chu.json', 'drive-chia-se.json', 'giao-dich.json', 'gmail-drive-ban.json',
             'goi-ai.json', 'gop-y-da-bao.json', 'hoc-tung-ban.json', 'kinh-nghiem.json', 'lay-lai.json', 'lich.json', 'quan-ly-hoi-chu.json',
             'sao-luu.json', 'tu-dang-ky.json', 'tu-phat-hanh.json', 'xin-tai-lieu.json')


def _rel(p):
    return os.path.relpath(p, GOC).replace(os.sep, '/')


def _cac_tep():
    ds = [os.path.join(GOC, 'cong-cu', 'phat-hanh.py')]
    for thu in (HERE, os.path.join(GOC, 'tram')):
        for goc, dirs, fs in os.walk(thu):
            dirs[:] = [d for d in dirs if d not in ('__pycache__', 'vendor')]
            ds += [os.path.join(goc, f) for f in fs if f.endswith(('.py', '.pyw'))]
    return sorted(p for p in ds if _rel(p) not in NGOAI)


def _doc(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


class QuyTacGhiMayChu(unittest.TestCase):
    def test_bo_quet_bat_moi_dang_ghi(self):
        """Tự kiểm bộ quét: các dạng ghi bị bắt, mỗi dạng một lời gọi; mở để đọc thì không (review M v2 PHẢI SỬA 1, Codex gói 2 mục 10)."""
        ghi = ["with open(os.path.join(a, 'b'), 'w') as f:", "f = open(p + '.tam', 'w')", "open(_p(kho) + '.tmp', mode='a')", "open(x, 'r+b')",
               "open(p, che_do)", "io.open(os.path.join(a, b), 'xb')", "os.fdopen(fd, 'wb')", "os.replace(a, b)", "os.rename(a, b)", "os.link(a, b)",
               "shutil.copy2(a, b)", "shutil.copyfile(a, b)", "shutil.move(a, b)", "shutil.copytree(a, b)", "zipfile.ZipFile(z, 'w')",
               "ZipFile(os.path.join(a, b), mode='a')", "pathlib.Path(p).write_text(s)", "x = [open(os.path.join(d, n), 'ab') for n in ds]",
               "with Path(p).open('wb') as f:", "p.open('a', encoding='utf-8')", "p.open(mode='w')", "zf.open(muc, 'w')", "gzip.open(p, 'wt')",
               "os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL)", "os.open(p, co)", "p.touch()", "p.rename(q)", "p.replace(q)",
               "p.hardlink_to(q)", "os.symlink(a, b)", "os.truncate(p, 0)", "os.renames(a, b)",
               "p.open(che_do)", "with Path(p).open(che_do) as f:", "zf.open(muc)", "Image.open(p)"]   # chế độ qua biến: không biết, coi là ghi
        doc = ["open(p)", "open(os.path.join(a, 'b'), 'rb')", "open(p, encoding='utf-8')", "zipfile.ZipFile(z)",
               "zipfile.ZipFile(z, 'r')", "os.path.join(a, 'w')", "f.write(s)", "Path(p).open()", "p.open('rb')", "p.open(encoding='utf-8')",
               "s.replace('a', 'b')", "d.replace(year=2020)", "os.open(p, os.O_RDONLY | os.O_BINARY)", "webbrowser.open(url, 2)", "zf.open('a.txt')"]
        for s in ghi:
            self.assertEqual(len(cho_ghi(s + '\n    pass' if s.endswith(':') else s)), 1, s)
        for s in doc:
            self.assertEqual(cho_ghi(s), [], s)
        self.assertEqual([i for i, _, _ in cho_ghi("x = 1\nwith open(\n    os.path.join(a, 'b'),\n    'w') as f:\n    pass\n")], [2])
        # vị trí logic: lớp và hàm bao lời gọi, lambda, mức mô-đun
        self.assertEqual([c for _, c, _ in cho_ghi("os.replace(a, b)\nclass K:\n    def f(self):\n        os.replace(a, b)\n"
                                                    "def g():\n    def h():\n        os.replace(a, b)\n    k = lambda: os.replace(a, b)\n")],
                         ['<mo-dun>', 'K.f', 'g.h', 'g.<lambda>'])

    def test_xet_theo_tung_loi_goi(self):
        """Một lời gọi được phép không che lời gọi ghi khác cùng dòng; mục phải đúng chữ cả lời gọi, không phải một đoạn của nó; mục gắn với
        đúng hàm bao lời gọi và đúng số lần: lời gọi giống hệt ở hàm khác, hay thêm một lần ở cùng hàm, đều làm bài hỏng (Codex 2b mục 8)."""
        duoc = (('a.py', '<mo-dun>', 'os.replace(tam, dich)', 1, 'thử'),)
        self.assertEqual(chua_xep('a.py', "os.replace(tam, dich); f = open(x, 'w')\n", duoc), (["a.py:1: open(x, 'w') trong <mo-dun>, 1 lần"], {0}))
        self.assertEqual(chua_xep('a.py', 'os.replace(tam, dich + "x")\n', duoc)[0], ["a.py:1: os.replace(tam, dich + 'x') trong <mo-dun>, 1 lần"])
        self.assertEqual(chua_xep('b.py', 'os.replace(tam, dich)\n', duoc)[0], ['b.py:1: os.replace(tam, dich) trong <mo-dun>, 1 lần'])
        self.assertEqual(chua_xep('a.py', 'os.replace(tam,\n           dich)\n', duoc), ([], {0}))
        duoc = (('a.py', 'a', "open(dich, 'wb')", 1, 'thử: dich là tạm trong a'),)
        hai_ham = "def a():\n    f = open(dich, 'wb')\n\n\ndef b():\n    f = open(dich, 'wb')\n"
        self.assertEqual(chua_xep('a.py', hai_ham, duoc), (["a.py:6: open(dich, 'wb') trong b, 1 lần"], {0}))
        hai_lan = "def a():\n    f = open(dich, 'wb')\n    g = open(dich, 'wb')\n"
        self.assertEqual(chua_xep('a.py', hai_lan, duoc), (["a.py:2,3: open(dich, 'wb') trong a, 2 lần (mục ghi 1 lần)"], set()))

    def test_duoc_khong_mien_dang_ghi_cam(self):
        """shutil.move không bao giờ là đổi tên một bước; chép đè Tram.exe lên đích thật không được miễn (Codex gói 2 mục 1, 2)."""
        self.assertEqual([d[:3] for d in DUOC + DOC_MO if d[2].startswith('shutil.move(')], [])
        self.assertNotIn(('cong-cu/phat-hanh.py', 'shutil.copyfile(tam, dich)'), [(d[0], d[2]) for d in DUOC + DOC_MO])
        self.assertEqual([d[:3] for d in DOC_MO if not d[4].startswith('đọc:')], [], 'DOC_MO chỉ cho lời gọi đọc')

    def test_quet_du_mo_dun_van_hanh(self):
        """Mọi tệp .py/.pyw của van-phong và tram/ được quét, trừ NGOAI (FR-035); mục NGOAI phải còn tồn tại."""
        co = {_rel(p) for p in _cac_tep()}
        for t in ('van-phong/server.py', 'van-phong/canh-gac.pyw', 'van-phong/doi_tho.py', 'cong-cu/phat-hanh.py',
                  'van-phong/thienkhu/may_chu/nen.py', 'tram/tram.py', 'tram/khoi_dong.py', 'tram/giao_dien.py', 'tram/ghi_an_toan.py'):
            self.assertIn(t, co)
        self.assertEqual([t for t in NGOAI if not os.path.isfile(os.path.join(GOC, *t.split('/')))], [])

    def test_moi_cho_ghi_thang_deu_da_xep_hang(self):
        la, dung = [], set()
        for p in _cac_tep():
            if _rel(p) in GAT:
                continue
            a, b = chua_xep(_rel(p), _doc(p))
            la += a
            dung |= b
        self.assertEqual(la, [], 'chỗ ghi thẳng chưa xếp hạng (dùng ghi_an_toan, hay thêm vào DUOC kèm lý do theo data-model.md §3)')
        muc = DUOC + DOC_MO
        self.assertEqual([muc[j][:4] for j in range(len(muc)) if j not in dung], [], 'mục DUOC/DOC_MO không còn khớp lời gọi nào: bỏ đi')

    def test_so_quan_trong_chi_doc_qua_doc_json(self):
        """Không lời gọi open nào có hằng sổ Q (tên trơn hay mo_dun.TEN) trong đường dẫn: đọc qua doc_json."""
        la = []
        for p in _cac_tep():
            nguon = _doc(p)
            dong = nguon.splitlines()
            for n in ast.walk(ast.parse(nguon)):
                if isinstance(n, ast.Call) and _ten_ham(n.func).rsplit('.', 1)[-1] in ('open', 'load') and n.args and any(
                        (isinstance(x, ast.Name) and x.id in HANG_Q) or (isinstance(x, ast.Attribute) and x.attr in HANG_Q) for x in ast.walk(n.args[0])):
                    la.append('%s:%d: %s' % (_rel(p), n.lineno, dong[n.lineno - 1].strip()))
        self.assertEqual(la, [])

    def test_so_q_trong_nhat_ky_deu_duoc_kiem_luc_khoi_dong(self):
        from thienkhu.may_chu import phuc_hoi
        self.assertEqual(sorted(phuc_hoi.TEP_Q), sorted(Q_NHAT_KY))
        # hằng NAME = os.path.join(LOG_DIR, '<tên>.json') mà mã ghi bằng ghi_json(NAME, ..., bak=True): tên đó phải có trong TEP_Q
        hang = {}
        for p in _cac_tep():
            for m in re.finditer(r"^(\w+)\s*=\s*os\.path\.join\(LOG_DIR,\s*'([\w.-]+\.json)'\)", _doc(p), re.M):
                hang[m.group(1)] = m.group(2)
        thieu = []
        for p in _cac_tep():
            for dong in _doc(p).splitlines():
                m = re.search(r'ghi_json\((\w+),.*bak=True', dong)
                if m and m.group(1) in hang and hang[m.group(1)] not in phuc_hoi.TEP_Q:
                    thieu.append(hang[m.group(1)])
        self.assertEqual(thieu, [])

    def test_phuc_hoi_khong_nhac_thu_muc_nhan_vien(self):
        self.assertNotIn('Nhan-vien', _doc(os.path.join(HERE, 'thienkhu', 'may_chu', 'phuc_hoi.py')))
