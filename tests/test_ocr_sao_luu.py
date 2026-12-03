# -*- coding: utf-8 -*-
"""B7: chữ OCR đã nhớ không đi theo bản sao lưu khi tài liệu gốc không được chép (specs/001-ocr-nho-sao-luu).

Hai lớp kiểm trong cùng tệp, dùng chung phần dựng DungB7 (lớp trộn, không phải lớp kiểm thử):
- ChungMinhChoHo: bài chứng minh US1, là CỔNG của B7. Chỉ dùng những gì đã có trước bản sửa: sổ mục lục thật (tai_lieu.quet), phòng Sao Lưu thật
  (ThuKho với đúng luật chép của máy chủ), bước trước lượt chép thật của máy chủ (mc.sao_luu.truoc_chep), thợ OCR giả. Trên bản chưa sửa nó không
  thể lỗi vì thiếu hàm. Đọc cổng theo quickstart.md mục 1: bài đối chứng ĐẠT và có bài "không mang chữ" HỎNG là chỗ hở có thật.
- NghiemThuOcrSaoLuu: nghiệm thu US2, US3, FR-010, FR-011, CHK006, CHK027, CHK028, CHK031, CHK034 và bản chép của sổ phiên bản Drive, viết trước
  mã sửa. Trên bản chưa sửa nó hỏng hay lỗi là đương nhiên: lớp này KHÔNG BAO GIỜ là bằng chứng cho cổng. Tên chỉ có sau bản sửa (ocr.NHO_KIN,
  ocr.xep, mc.sao_luu.ocr_lop...) chỉ dùng bên trong thân bài, để tệp vẫn nhập được trên bản chưa sửa (bộ chạy nhập mọi tệp test_*.py).
Thợ OCR giả trả một chữ đánh dấu suy ra từ nội dung (đảo ngược, viết hoa), nên chữ đó không có trong chính tệp gốc: tệp gốc được chép ra ổ ngoài
không làm sai kết quả. Thợ giả chỉ đọc tệp mẫu của B7 (nội dung bắt đầu bằng 'b7 '); tệp của lớp khác đọc ra rỗng, như máy không có OCR.
Không chạy rclone: lệnh chép giả đọc tệp --filter-from ngay lúc chép, lấy tập tệp được chép bằng bộ so tests/loc_rclone.py rồi tìm chữ đánh dấu
trong nội dung từng tệp, không phân biệt hoa thường, cả dạng chữ thường không dấu mà sổ mục lục lưu (tai_lieu.chuan). Nội dung mẫu được chọn
sao cho tên tệp nhớ chữ OCR (mã băm) không bị luật bí mật bỏ, nên bài tất định. Chỉ đụng kho tạm chung của tests/khung.py, và trả lại đúng như cũ.
Chạy riêng: python van-phong/test_server.py test_ocr_sao_luu      Cổng: python van-phong/test_server.py ChungMinhChoHo"""
import fnmatch
import glob
import secrets
import sqlite3
import sys
import threading
import traceback

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu import ocr  # noqa: E402
from thienkhu.phong import thu_kho  # noqa: E402
from thienkhu.phong.thu_kho import ThuKho  # noqa: E402
import loc_rclone  # noqa: E402  (tests/loc_rclone.py: tệp nào được chép, không cần rclone)

NOI = ('cloud', 'ngoai')
NHO_REL = 'Luu-tru/_Drive-ban/ocr-nho'                 # thư mục nhớ chữ OCR (ngăn chung), tính từ gốc kho
LUAT_BO_NHO = ('- /' + NHO_REL, '- /' + NHO_REL + '/**')
# Lời đúng từng chữ của contracts/truoc-chep.md mục 2
LOI_DONG = ('Chưa xếp được chữ nhớ OCR (xem server.log) nên lượt này không chép thư mục chữ nhớ OCR; các hồ sơ khác vẫn chép. Máy chủ tự thử '
            'lại ở lượt sau. Chưa nên bấm Thử khôi phục cho tới khi có một lượt sao lưu không còn lời báo này.')
LOI_CHUA_SO = ('Chưa có sổ mục lục nên chưa xếp được chữ nhớ OCR; lượt này không chép thư mục chữ nhớ OCR. Máy chủ tự xếp ở lượt sau khi sổ '
               'đã có. Chưa nên bấm Thử khôi phục cho tới khi có một lượt sao lưu không còn lời báo này.')
LY_DO_LA = ('Tệp lạ trong thư mục chữ nhớ OCR (Luu-tru\\_Drive-ban\\ocr-nho), không do máy chủ ghi. Dời ra để không đi theo bản sao lưu; '
            'không xoá.')
LOG_DAT = ('2026/11/23 22:00:01 INFO  : B7: Copied (new)\n'
           'Transferred:        1.2 KiB / 1.2 KiB, 100%\nChecks:                 4 / 4, 100%\nTransferred:            1 / 1, 100%\n')
THO_GIA = '''# -*- coding: utf-8 -*-
import json, sys
NHAT_KY = %r
for dong in sys.stdin:
    y = json.loads(dong)
    try:
        with open(y['p'], 'rb') as f:
            s = f.read().decode('utf-8', 'replace').strip()
    except OSError:
        s = ''
    if not s.startswith('b7 '):
        s = ''                     # không phải tệp mẫu của B7: đọc ra rỗng, sổ của lớp khác giữ nguyên chữ như khi không có OCR
    with open(NHAT_KY, 'a', encoding='utf-8') as g:
        g.write(y['p'] + '\\n')
    print(json.dumps({'chu': ('B7OCR ' + s[::-1].upper()) if s else ''}), flush=True)
'''


def dau_ocr(noi_dung):
    """Chữ đánh dấu thợ OCR giả trả cho một nội dung: đảo ngược, viết hoa, có tiền tố. Nội dung mẫu viết thường nên chữ này không có trong tệp gốc."""
    return 'B7OCR ' + noi_dung.strip()[::-1].upper()


def _trong(p, goc):
    """Đường dẫn p nằm trong thư mục goc (hay chính là nó). So sau abspath và normcase của cả hai: Windows không phân biệt hoa thường, Linux thì
    có, và cả hai đường dẫn đều dựng từ KHO nên cùng cách viết (review vòng 1, C1)."""
    p, goc = os.path.normcase(os.path.abspath(os.fspath(p))), os.path.normcase(os.path.abspath(os.fspath(goc)))
    return p == goc or p.startswith(goc.rstrip(os.sep) + os.sep)


def _xoa(p):
    if os.path.isdir(p) and not os.path.islink(p):
        shutil.rmtree(p)
    elif os.path.lexists(p):
        os.remove(p)


class DungB7:
    """Phần dựng dùng chung của B7 (lớp trộn, không kế thừa unittest.TestCase nên bộ chạy không gom): thợ OCR giả, ảnh mẫu trong kho tạm chung
    KHO, quét sổ mục lục thật, lượt chép giả của phòng Sao Lưu thật, và dọn kho tạm chung về đúng như cũ. Trạng thái giữ ở lớp: ChungMinhChoHo dựng
    một lần cho cả lớp, NghiemThuOcrSaoLuu dựng lại cho từng bài. Chỉ dùng những gì đã có trước bản sửa."""

    # ---------- dựng và dọn ----------
    @classmethod
    def b7_dung(cls):
        cls.b7_goc = tempfile.mkdtemp(dir=TMP, prefix='b7-')       # ngoài kho: thợ giả, nhật ký, sổ lượt chép, bản giữ để trả lại
        cls.b7_tep, cls.b7_tm_moi, cls.b7_sao, cls.b7_mau = [], [], [], []
        cls.b7_nho = os.path.join(KHO, 'Luu-tru', '_Drive-ban', 'ocr-nho')
        if os.path.normcase(str(ocr.NHO)) != os.path.normcase(cls.b7_nho):
            raise AssertionError('máy chủ thử không đặt thư mục nhớ chữ OCR ở %s (đang là %r)' % (cls.b7_nho, ocr.NHO))
        nk = os.path.dirname(srv.TL_DB)
        cls.b7_tm_moi += [p for p in (os.path.join(KHO, 'Luu-tru'), os.path.join(KHO, 'Luu-tru', '_Drive-ban'), nk,
                                      os.path.join(KHO, '_DAU-NAO', 'Cho-xoa')) if not os.path.isdir(p)]
        # Sổ mục lục được giữ nguyên tệp và trả lại nguyên tệp (review vòng 1, N3): lần quét có OCR đầu tiên đọc lại cả tài liệu của lớp khác (dù
        # thợ giả trả rỗng, dòng đọc lại vẫn đổi chút ít trong bảng tìm kiếm), nên quét lại để gạch dòng B7 chưa đủ để kho tạm chung như cũ.
        for p in (srv.TL_DB, srv.TL_DB + '-journal', cls.b7_nho, tai_lieu.anh_cua(srv.TL_DB), srv.TL_DB + '-ocr', os.path.join(nk, 'kiem-sao-luu.txt'),
                  os.path.join(nk, 'kiem-sao-luu.sha256'), os.path.join(KHO, 'Luu-tru', '_Drive-ban', 'so.json')):
            cls._b7_giu(p)
        for m in (glob.escape(srv.TL_DB) + '-ocr*', os.path.join(glob.escape(os.path.join(KHO, '_DAU-NAO', 'Cho-xoa')), 'ocr-nho-la-*')):
            cls.b7_mau.append((m, set(glob.glob(m))))
        cls.b7_ocr_cu = (ocr.co, ocr.THO)
        cls.b7_nho_ram = list(ocr._nho.items())                     # bộ nhớ chữ OCR của lớp khác: trả lại khi dọn
        ocr.dung()                                                  # thợ của lớp trước (nếu còn) không đọc ảnh B7
        ocr._nho.clear()
        cls.b7_su_kien, cls.b7_emit_cu = [], []
        for p in mc.PHAN:                                           # sự kiện của bài không ghi vào nhật ký của kho tạm chung
            m = sys.modules['thienkhu.may_chu.' + p]
            if 'emit' in vars(m):
                cls.b7_emit_cu.append((m, m.emit))
                m.emit = lambda *a, **k: cls.b7_su_kien.append(a)
        cls.b7_nk_tho = os.path.join(cls.b7_goc, 'tho-da-doc.txt')
        mau = os.path.join(cls.b7_goc, 'mau-khoa.png')
        with open(mau, 'w', encoding='utf-8') as f:
            f.write('b7 mau khoa')
        for i in range(100):     # mã bộ đọc (8 ký tự cuối của khoá) tính từ đường dẫn thợ: chọn đường dẫn để mã đó không giống bí mật ('2fa')
            tho = os.path.join(cls.b7_goc, 'tho_gia_b7_%d.py' % i)
            ocr.THO = tho
            if not srv.sensitive(ocr._khoa_nho(mau, 3)[64:]):
                break
        else:
            raise AssertionError('không chọn được đường dẫn thợ OCR giả có mã bộ đọc không giống bí mật')
        with open(tho, 'w', encoding='utf-8') as f:
            f.write(THO_GIA % cls.b7_nk_tho)
        ocr.co, ocr.THO = (lambda: True), tho

    @classmethod
    def _b7_giu(cls, p):
        """Giữ một bản của tệp hay thư mục p trong kho tạm chung như lúc này, để trả lại đúng như cũ khi dọn."""
        sao = os.path.join(cls.b7_goc, 'giu', str(len(cls.b7_sao)))
        kieu = None
        if os.path.isdir(p):
            shutil.copytree(p, sao)
            kieu = 'thu-muc'
        elif os.path.isfile(p):
            os.makedirs(os.path.dirname(sao), exist_ok=True)
            shutil.copy2(p, sao)
            kieu = 'tep'
        cls.b7_sao.append((p, kieu, sao))

    @classmethod
    def b7_don_dep(cls):
        """Trả kho tạm chung về đúng như cũ (analyze C2, review vòng 1 N3): xoá ảnh mẫu, trả nguyên tệp sổ mục lục đã giữ (dòng của ảnh mẫu mất
        theo, dòng của lớp khác như cũ), tệp nhớ chữ OCR, ngăn kín và tệp -hong- do bài tạo, so.json mẫu, thư mục Cho-xoa\\ocr-nho-la-*, tệp kiểm tra
        và bản chụp sổ của lượt chép giả; trả thợ OCR, bộ nhớ chữ OCR và emit như cũ."""
        loi = []

        def lam(f, *a):
            try:
                f(*a)
            except Exception:
                loi.append(traceback.format_exc())

        def tra_ocr():
            ocr.co, ocr.THO = cls.b7_ocr_cu
            ocr.dung()
            ocr._nho.clear()
            ocr._nho.update(cls.b7_nho_ram)
            for m, f in cls.b7_emit_cu:
                m.emit = f
        lam(tra_ocr)
        for p in reversed(cls.b7_tep):
            lam(_xoa, p)
        for p, kieu, sao in reversed(cls.b7_sao):
            lam(cls._b7_tra, p, kieu, sao)
        for m, cu in cls.b7_mau:
            for p in sorted(set(glob.glob(m)) - cu):
                lam(_xoa, p)
        for d in sorted(set(cls.b7_tm_moi), key=len, reverse=True):
            if os.path.isdir(d) and not os.listdir(d):
                lam(os.rmdir, d)
        shutil.rmtree(cls.b7_goc, ignore_errors=True)
        if loi:
            raise AssertionError('chưa dọn xong kho tạm chung:\n' + '\n'.join(loi))

    @staticmethod
    def _b7_tra(p, kieu, sao):
        _xoa(p)
        if kieu == 'thu-muc':
            shutil.copytree(sao, p)
        elif kieu == 'tep':
            os.makedirs(os.path.dirname(p), exist_ok=True)
            shutil.copy2(sao, p)

    # ---------- tài liệu mẫu, sổ mục lục, thợ OCR giả ----------
    @classmethod
    def _b7_tm(cls, p):
        d = os.path.dirname(p)
        while not os.path.isdir(d):
            cls.b7_tm_moi.append(d)
            d = os.path.dirname(d)
        os.makedirs(os.path.dirname(p), exist_ok=True)

    @classmethod
    def b7_viet(cls, rel, noi_dung):
        """Ghi một tệp mẫu trong kho tạm chung (rel viết bằng '/'), ghi nhớ để dọn. Trả về đường dẫn tuyệt đối."""
        p = os.path.join(KHO, *rel.split('/'))
        cls._b7_tm(p)
        with open(p, 'w', encoding='utf-8', newline='') as f:
            f.write(noi_dung)
        cls.b7_tep.append(p)
        return p

    @staticmethod
    def b7_tep_nho_duoc_chep(khoa):
        """Tệp nhớ chữ OCR của khoá này (ngăn chung) có được chép theo đúng luật của sổ trước bản sửa không: tên không giống bí mật (luật bí mật
        quét theo tên, ThuKho._luat_bi_mat) và luật tĩnh của cả ổ ngoài lẫn cloud đều chép."""
        rel = '%s/%s/%s.json' % (NHO_REL, khoa[:2], khoa)
        if any(srv.sensitive(x) for x in rel.split('/')):
            return False
        for ds in (thu_kho.luat(srv.BK_LOC), thu_kho.luat(srv.BK_LOC_CLOUD) + thu_kho.luat(srv.BK_LOC)):
            if not loc_rclone.duoc_chep(loc_rclone.luat_tu_ds(ds), rel):
                return False
        return True

    @classmethod
    def b7_noi_dung(cls, nhan):
        """Nội dung mẫu mới 'b7 <nhãn> <chuỗi ngẫu nhiên>' (nhãn viết thường, không dấu) sao cho tệp nhớ chữ OCR của nó được chép (review vòng 1,
        N1): tên tệp nhớ là mã băm, chừng 1,7% mã băm có '2fa' (SENS) nên bị luật bí mật bỏ ở cả hai nơi; chọn lại để bài tất định."""
        if not (nhan.isascii() and nhan == nhan.lower()):
            raise ValueError('nhãn nội dung mẫu phải viết thường, không dấu: %r' % nhan)
        thu = os.path.join(cls.b7_goc, 'chon-noi-dung.png')
        for _ in range(100):
            nd = 'b7 %s %s' % (nhan, secrets.token_hex(12))
            with open(thu, 'w', encoding='utf-8', newline='') as f:
                f.write(nd)
            if cls.b7_tep_nho_duoc_chep(ocr._khoa_nho(thu, 3)):
                return nd
        raise AssertionError('không chọn được nội dung mẫu có tệp nhớ chữ OCR được chép')

    @classmethod
    def b7_anh(cls, rel, nhan):
        """Một ảnh mẫu .png mới với nội dung riêng (b7_noi_dung): (đường dẫn tuyệt đối, chữ đánh dấu thợ giả sẽ đọc ra)."""
        nd = cls.b7_noi_dung(nhan)
        return cls.b7_viet(rel, nd), dau_ocr(nd)

    @classmethod
    def b7_doi(cls, p, rel_moi):
        """Đổi chỗ hay đổi tên một tệp mẫu trong kho. Trả về đường dẫn mới."""
        moi = os.path.join(KHO, *rel_moi.split('/'))
        cls._b7_tm(moi)
        os.replace(p, moi)
        cls.b7_tep.append(moi)
        return moi

    @staticmethod
    def b7_quet(ocr_co=True):
        """Quét sổ mục lục thật của máy chủ thử. ocr_co=False: sổ ghi tài liệu mà không OCR (như sổ có từ trước khi máy có OCR)."""
        if ocr_co:
            return tai_lieu.quet(KHO, srv.TL_DB)
        cu = ocr.co
        ocr.co = lambda: False
        try:
            return tai_lieu.quet(KHO, srv.TL_DB)
        finally:
            ocr.co = cu

    @classmethod
    def b7_so_lan(cls, p):
        """Số lần thợ OCR giả được nhờ đọc tệp p."""
        try:
            with open(cls.b7_nk_tho, encoding='utf-8') as f:
                ds = f.read().splitlines()
        except OSError:
            return 0
        return sum(1 for x in ds if os.path.normcase(x) == os.path.normcase(p))

    # ---------- lượt chép giả ----------
    @classmethod
    def b7_luot(cls, boc_truoc=None, phai_dat=True):
        """Một lượt chép của phòng Sao Lưu thật (ThuKho, cùng luật như srv.THU_KHO) lên cả cloud lẫn ổ ngoài, rclone giả.

        Bước trước lượt chép là đúng hàm của máy chủ (truoc=lambda: mc.sao_luu.truoc_chep(), gọi theo tên lúc chạy nên dùng cả bản gốc lẫn bản
        sửa); giá trị nó trả được ghi lại trong st['truoc']. boc_truoc(goi) bọc lần gọi đó khi bài cần (đếm lần băm...). Lệnh chép giả gặp
        'copy' thì đọc tệp --filter-from ngay lúc đó, lấy tập tệp được chép bằng bộ so và đọc nội dung từng tệp. Trả về st:
        chep[nơi] = {đường dẫn: nội dung}, luat[nơi], loc[nơi] (các dòng của tệp lọc), lenh, chay, nhan, bao, truoc, loi, tk."""
        st = {'chep': {}, 'luat': {}, 'loc': {}, 'lenh': [], 'chay': [], 'nhan': [], 'bao': [], 'truoc': [], 'loi': []}
        goc = tempfile.mkdtemp(dir=cls.b7_goc, prefix='luot-')
        nhat_ky = os.path.join(goc, 'rclone', 'backup.log')

        def truoc():
            def goi():
                return mc.sao_luu.truoc_chep()
            kq = boc_truoc(goi) if boc_truoc else goi()
            st['truoc'].append(kq)
            return kq

        def chay_chep(lenh, het_gio, khi_chay=None):
            st['lenh'].append(list(lenh))
            if khi_chay:
                khi_chay(4321)
            if lenh[1] != 'copy':
                return 0
            key = 'ngoai' if str(lenh[3]).startswith('E:') else 'cloud'
            tep_loc = lenh[lenh.index('--filter-from') + 1]
            with open(tep_loc, encoding='utf-8') as f:
                st['loc'][key] = f.read().splitlines()
            luat = loc_rclone.doc_tep_loc(tep_loc)
            chep = {}
            for rel in loc_rclone.tep_duoc_chep(KHO, luat):
                with open(os.path.join(KHO, *rel.split('/')), 'rb') as f:
                    chep[rel] = f.read()
            st['luat'][key], st['chep'][key] = luat, chep
            os.makedirs(os.path.dirname(nhat_ky), exist_ok=True)
            with open(nhat_ky, 'a', encoding='utf-8') as f:
                f.write(LOG_DAT)
            return 0

        tk = ThuKho(KHO, dich=lambda: ('rclone.exe', True, ('E:\\', 'SAOLUU')), nhat_ky=nhat_ky, remote='saoluu', bo_qua=srv.BK_LOC,
                    bo_qua_cloud=srv.BK_LOC_CLOUD, chay=lambda lenh, het_gio: st['chay'].append(list(lenh)) or 0, chay_chep=chay_chep,
                    bao=lambda loai, chu: st['bao'].append(chu), nhan=lambda chu: st['nhan'].append(chu),
                    bao_loi=lambda: st['loi'].append(traceback.format_exc()), so=os.path.join(goc, 'sao-luu.json'),
                    noi_thu=os.path.join(goc, 'thu-khoi-phuc'), remote_ma='saoluu-ma',
                    ds_remote=lambda: {'saoluu': 'drive', 'saoluu-ma': 'crypt'}, nhay_cam=srv.sensitive, he_thong=srv.SENS_HE_THONG, truoc=truoc)
        if tk.loc != srv.THU_KHO.loc or tk.loc_cloud != srv.THU_KHO.loc_cloud:
            raise AssertionError('luật chép của lượt giả khác luật của máy chủ (srv.THU_KHO)')
        xong, chay_luot = threading.Event(), tk._chay_luot

        def luot(*a):                   # chờ tới hết lượt, kể cả lời gửi người điều hành (nhan) đến sau lời ghi nhật ký (bao)
            try:
                chay_luot(*a)
            finally:
                xong.set()
        tk._chay_luot = luot
        kq = tk.sao_luu()
        if 'msg' not in kq:
            raise AssertionError('lượt chép giả không bắt đầu: %r' % (kq,))
        if not xong.wait(120):
            raise AssertionError('lượt chép giả không xong trong 120 giây')
        st['tk'] = tk
        if phai_dat:
            dat = {x['dich']: x['dat'] for x in tk.so['lan']}
            if dat != {'cloud': True, 'ngoai': True} or set(st['chep']) != set(NOI) or st['loi']:
                raise AssertionError('lượt chép giả không đạt ở cả hai nơi nhận: %r; lỗi: %s' % (dat, '\n'.join(st['loi'])[-3000:]))
        return st

    @staticmethod
    def b7_tim(st, key, dau):
        """Các tệp nơi nhận key chép trong lượt st mà nội dung có chữ đánh dấu dau, không phân biệt hoa thường (review vòng 1, N2): sổ mục lục và
        bản chụp của nó (_DAU-NAO/Nhat-ky/muc-luc-anh.db, được chép) lưu chữ đã qua tai_lieu.chuan, tức chữ thường không dấu."""
        mau = {dau.lower().encode('utf-8'), tai_lieu.chuan(dau).encode('utf-8')}
        return sorted(p for p, nd in st['chep'][key].items() if any(m in nd.lower() for m in mau))


class ChungMinhChoHo(DungB7, unittest.TestCase):
    """US1, CỔNG của B7: trên bản hiện hành, chữ OCR đã nhớ của tài liệu kho mật hay tên giống bí mật có đi theo bản sao lưu không.

    Bốn ảnh mẫu đọc qua sổ mục lục thật: (1) kho mật, (2) tên có dấu giống bí mật (sổ có đọc vì luật của sổ chỉ bắt dạng
    không dấu), (3) tên chứa 'secret', (4) bên đối chứng thường. B43: sổ mục lục không đọc Nhan-vien hay Chung nữa nên mẫu nằm trong Luu-tru. Một lượt chép giả cho cả hai nơi nhận, dùng đúng luật chép và đúng bước
    trước lượt chép của máy chủ. Bài "không mang chữ" hỏng thì thông điệp nêu nơi nhận và tệp được chép có chữ đánh dấu."""

    MAU = (('mat', 'Luu-tru/Mat/B7 scan mat.png', 'scan kho mat'),
           ('ten_dau', 'Luu-tru/An/Mật khẩu B7.png', 'ten mat khau co dau'),
           ('ten_secret', 'Luu-tru/Chung/B7 secret scan.png', 'ten secret'),
           ('thuong', 'Luu-tru/Chung/B7 scan thuong.png', 'scan thuong'))

    @classmethod
    def setUpClass(cls):
        cls.addClassCleanup(cls.b7_don_dep)
        cls.b7_dung()
        cls.anh = {ma: cls.b7_anh(rel, nhan) + (rel,) for ma, rel, nhan in cls.MAU}
        cls.b7_quet()
        chua = [rel for p, _, rel in cls.anh.values() if cls.b7_so_lan(p) < 1]
        if chua:      # không có lần OCR nào thì "không mang chữ" đạt mà không chứng minh gì: chưa kết luận được
            raise AssertionError('sổ mục lục không đưa các ảnh mẫu này qua thợ OCR giả: %s' % ', '.join(chua))
        lech = [rel for p, _, rel in cls.anh.values() if not cls.b7_tep_nho_duoc_chep(ocr._khoa_nho(p, 3))]
        if lech:      # tên tệp nhớ giống bí mật ('2fa') thì nó không được chép vì tên chứ không vì nội dung: bài không tất định (review N1)
            raise AssertionError('tên tệp nhớ chữ OCR của các ảnh mẫu này bị luật bí mật bỏ: %s' % ', '.join(lech))
        cls.st = cls.b7_luot()

    def khong_mang(self, key, *ma):
        hong = []
        for m in ma:
            _, dau, rel = self.anh[m]
            tep = self.b7_tim(self.st, key, dau)
            if tep:
                hong.append('nơi nhận %s chép %d tệp có chữ đánh dấu của %s: %s' % (key, len(tep), rel, ', '.join(tep)))
        self.assertEqual(hong, [], 'CHỖ HỞ: ' + ' | '.join(hong))

    def test_doi_chung_co_chu_o_ca_hai_noi(self):
        _, dau, rel = self.anh['thuong']
        for key in NOI:
            tep = self.b7_tim(self.st, key, dau)
            self.assertTrue([p for p in tep if p.startswith(NHO_REL + '/')],
                            'bên đối chứng: nơi nhận %s không chép tệp nhớ chữ OCR nào có chữ của %s (tệp có chữ: %s); bài không thấy thư mục nhớ'
                            % (key, rel, tep))

    def test_cloud_khong_mang_chu_kho_mat(self):
        self.khong_mang('cloud', 'mat')

    def test_ngoai_khong_mang_chu_kho_mat(self):
        self.khong_mang('ngoai', 'mat')

    def test_cloud_khong_mang_chu_ten_bi_mat(self):
        self.khong_mang('cloud', 'ten_dau', 'ten_secret')

    def test_ngoai_khong_mang_chu_ten_bi_mat(self):
        self.khong_mang('ngoai', 'ten_dau', 'ten_secret')


class NghiemThuOcrSaoLuu(DungB7, unittest.TestCase):
    """Nghiệm thu B7 sau bản sửa (quickstart.md mục 2), viết trước mã sửa. KHÔNG tính vào cổng: trên bản chưa sửa hỏng hay lỗi là đương nhiên.
    Mỗi bài dựng lại phần dùng chung và dọn kho tạm chung về như cũ."""

    def setUp(self):
        self.addCleanup(type(self).b7_don_dep)
        type(self).b7_dung()

    # ---------- trợ giúp ----------
    def thay(self, obj, ten, gia_tri):
        co, cu = hasattr(obj, ten), getattr(obj, ten, None)
        setattr(obj, ten, gia_tri)
        self.addCleanup(lambda: setattr(obj, ten, cu) if co else delattr(obj, ten))

    def thay_logerr(self, f):
        for p in mc.PHAN:
            m = sys.modules['thienkhu.may_chu.' + p]
            if 'logerr' in vars(m):
                self.thay(m, 'logerr', f)

    def da_doc(self, *ps):
        chua = [p for p in ps if self.b7_so_lan(p) < 1]
        self.assertEqual(chua, [], 'thợ OCR giả chưa được nhờ đọc các tệp này: bài không kết luận được')

    def khoa(self, p):
        return ocr._khoa_nho(p, 3)

    def chung_doc(self, khoa):
        """Chữ của khoá trong ngăn chung (thư mục nhớ, được chép), hay None."""
        try:
            with open(os.path.join(ocr.NHO, khoa[:2], khoa + '.json'), encoding='utf-8') as f:
                return json.load(f)['chu']
        except (OSError, ValueError, KeyError):
            return None

    def kin_doc(self, khoa):
        """(chữ, số trang) của khoá trong ngăn kín (ocr.NHO_KIN, SQLite bảng nho), hay None."""
        p = ocr.NHO_KIN
        if not p or not os.path.isfile(p):
            return None
        c = sqlite3.connect(p)
        try:
            r = c.execute('SELECT chu, da FROM nho WHERE khoa=?', (khoa,)).fetchone()
        finally:
            c.close()
        return tuple(r) if r else None

    def khong_mang(self, st, ds, cho_phep=()):
        """ds: {mô tả: (đường dẫn, chữ đánh dấu)}. Không nơi nhận nào chép tệp có chữ của các tài liệu này, trừ các tệp trong cho_phep (đường dẫn
        tính từ gốc kho) mà bài nêu rõ lý do."""
        hong = []
        for ten, (_, dau) in ds.items():
            for key in NOI:
                tep = [p for p in self.b7_tim(st, key, dau) if p not in cho_phep]
                if tep:
                    hong.append('%s: nơi nhận %s chép %s' % (ten, key, tep))
        self.assertEqual(hong, [])

    def co_chu_o_ca_hai_noi(self, st, dau):
        for key in NOI:
            self.assertTrue([p for p in self.b7_tim(st, key, dau) if p.startswith(NHO_REL + '/')],
                            'nơi nhận %s không chép tệp nhớ chữ OCR nào có chữ của tài liệu thường' % key)

    def bo_ca_thu_muc_nho(self, st):
        """Lượt st bỏ cả thư mục nhớ ở cả hai nơi nhận: có hai luật bỏ, không tệp nào trong đó được chép."""
        for key in NOI:
            for l in LUAT_BO_NHO:
                self.assertIn(l, st['loc'][key], key)
            self.assertEqual([p for p in st['chep'][key] if p.lower().startswith(NHO_REL.lower() + '/')], [], key)

    def la_moi(self):
        """Các thư mục Cho-xoa\\ocr-nho-la-* do bài này tạo."""
        m, cu = self.b7_mau[1]
        return sorted(set(glob.glob(m)) - cu)

    def tep_trong(self, goc):
        ra = {}
        for thu, _, fs in os.walk(goc):
            for f in fs:
                p = os.path.join(thu, f)
                with open(p, 'rb') as x:
                    ra[os.path.relpath(p, goc).replace('\\', '/')] = x.read()
        return ra

    # ---------- US2 và FR-010, FR-011 (T008) ----------
    def test_us2_1_2_doc_sau_ban_sua_kho_mat_va_ten_bi_mat_khong_theo_sao_luu(self):
        kin = {'kho mật': self.b7_anh('Luu-tru/Mat/B7 us2 mat.png', 'us2 kho mat'),
               'tên có dấu ở thư mục nhân viên': self.b7_anh('Luu-tru/An/B7 Mật khẩu us2.png', 'us2 nhan vien'),
               'tên ở Chung': self.b7_anh('Luu-tru/Chung/B7 secret us2.png', 'us2 chung'),
               'tên ở Luu-tru': self.b7_anh('Luu-tru/B7 Mật khẩu us2.png', 'us2 luu tru'),
               'tên trong kho mật': self.b7_anh('Luu-tru/Mat/B7 secret us2 mat.png', 'us2 mat ten'),
               'tên thư mục có dấu': self.b7_anh('Luu-tru/Chung/B7 Mật khẩu us2/anh us2.png', 'us2 thu muc co dau'),
               'tên thư mục không dấu': self.b7_anh('Luu-tru/An/B7 password us2/anh us2.png', 'us2 thu muc khong dau')}
        pt, dt = self.b7_anh('Luu-tru/Chung/B7 us2 thuong.png', 'us2 thuong')
        self.b7_quet()
        self.da_doc(pt, *[p for p, _ in kin.values()])
        st = self.b7_luot()
        self.co_chu_o_ca_hai_noi(st, dt)
        self.khong_mang(st, kin)

    def test_us2_3_4_doc_lai_sau_khoi_dong_lai_khong_ocr_lai(self):
        pt, dt = self.b7_anh('Luu-tru/Chung/B7 us2-3 thuong.png', 'us2-3 thuong')
        pk, dk = self.b7_anh('Luu-tru/Mat/B7 us2-4 mat.png', 'us2-4 kho mat')
        self.b7_quet()
        self.assertEqual([self.b7_so_lan(pt), self.b7_so_lan(pk)], [1, 1])
        ocr._nho.clear()                                                    # như máy chủ khởi động lại
        self.assertEqual([tai_lieu.doc_chu(pt), tai_lieu.doc_chu(pk)], [dt, dk])
        self.assertEqual([self.b7_so_lan(pt), self.b7_so_lan(pk)], [1, 1])  # không OCR thêm lần nào, cả tài liệu thường lẫn tài liệu kín
        kt, kk = self.khoa(pt), self.khoa(pk)
        self.assertEqual(self.chung_doc(kt), dt)                            # tài liệu thường: chữ ở ngăn chung như hôm nay
        self.assertIsNone(self.chung_doc(kk))
        self.assertEqual(self.kin_doc(kk), (dk, 3))                         # tài liệu kín: chữ ở ngăn kín
        st = self.b7_luot()
        self.co_chu_o_ca_hai_noi(st, dt)
        self.khong_mang(st, {'kho mật': (pk, dk)})

    def test_us2_5_cung_noi_dung_o_hai_cho_ap_muc_chat_hon_ca_hai_thu_tu(self):
        nx, ny = self.b7_noi_dung('us2-5 x'), self.b7_noi_dung('us2-5 y')
        # thứ tự 1: đọc ở thư mục thường trước, rồi cùng nội dung trong kho mật
        px = self.b7_viet('Luu-tru/Chung/B7 us2-5 x.png', nx)
        self.b7_quet()
        kx = self.khoa(px)
        self.assertEqual(self.chung_doc(kx), dau_ocr(nx))
        ocr._nho.clear()
        pxm = self.b7_viet('Luu-tru/Mat/B7 us2-5 x.png', nx)
        self.b7_quet()
        self.assertIsNone(self.chung_doc(kx))                               # mức chặt hơn thắng: chữ rời ngăn chung ngay lúc đọc
        self.assertEqual(self.kin_doc(kx), (dau_ocr(nx), 3))
        # thứ tự 2: đọc dưới tên giống bí mật trước, rồi cùng nội dung ở thư mục thường
        pym = self.b7_viet('Luu-tru/An/B7 Mật khẩu us2-5 y.png', ny)
        self.b7_quet()
        ky = self.khoa(pym)
        ocr._nho.clear()
        py = self.b7_viet('Luu-tru/Chung/B7 us2-5 y.png', ny)
        self.b7_quet()
        self.assertIsNone(self.chung_doc(ky))
        self.assertEqual(self.kin_doc(ky), (dau_ocr(ny), 3))
        self.da_doc(px, pym)
        st = self.b7_luot()
        # Bản chụp sổ mục lục được phép có chữ (dạng chữ thường) của hai bản THƯỜNG: chính tệp thường được chép, và dòng sổ của nó đi theo bản
        # chụp như trước bản sửa (khong_vao_anh xét theo đường dẫn). Chữ nhớ OCR thì không được nằm ở đâu khác (review vòng 1, N2).
        ban_chup = os.path.relpath(tai_lieu.anh_cua(srv.TL_DB), KHO).replace('\\', '/')
        self.khong_mang(st, {'kho mật và thường': (pxm, dau_ocr(nx)), 'tên bí mật và thường': (py, dau_ocr(ny))}, cho_phep=(ban_chup,))

    def test_us2_6_doi_cho_doi_ten_roi_quet_lai(self):
        p1, d1 = self.b7_anh('Luu-tru/Chung/B7 us2-6 p1.png', 'us2-6 doi vao kho mat')
        p2, d2 = self.b7_anh('Luu-tru/Chung/B7 us2-6 p2.png', 'us2-6 doi ten co dau')
        p3, d3 = self.b7_anh('Luu-tru/Chung/B7 us2-6 p3.png', 'us2-6 doi ten khong dau')
        self.b7_quet()
        self.da_doc(p1, p2, p3)
        p1 = self.b7_doi(p1, 'Luu-tru/Mat/B7 us2-6 p1.png')
        p2 = self.b7_doi(p2, 'Luu-tru/Chung/B7 Mật khẩu us2-6 p2.png')
        p3 = self.b7_doi(p3, 'Luu-tru/Chung/B7 matkhau us2-6 p3.png')
        self.b7_quet()
        c = sqlite3.connect(srv.TL_DB)
        try:
            con = [d for (d,) in c.execute('SELECT duong FROM tl') if 'us2-6 p3' in d]
        finally:
            c.close()
        self.assertEqual(con, [])                                           # tên không dấu: sổ bỏ hẳn tài liệu
        st = self.b7_luot()
        self.khong_mang(st, {'đổi vào kho mật': (p1, d1), 'đổi tên có dấu': (p2, d2), 'đổi tên không dấu': (p3, d3)})

    def test_fr010_ngan_kin_khong_rong_hon_cho_hom_nay(self):
        pk, dk = self.b7_anh('Luu-tru/Mat/B7 fr010.png', 'fr010 kho mat')
        self.b7_quet()
        kin = ocr.NHO_KIN
        self.assertEqual(os.path.normcase(kin), os.path.normcase(srv.TL_DB + '-ocr'))
        self.assertTrue(os.path.isfile(kin))
        self.assertEqual(self.kin_doc(self.khoa(pk)), (dk, 3))
        self.assertEqual([r for r in srv.danh_muc_he_thong() if 'muc-luc.db-ocr' in r[0].lower()], [])   # Hỏi hệ thống không liệt kê
        rao = srv.rao_he_thong()
        self.assertIsNotNone(rao)
        dich = '//' + KHO[0].lower() + KHO[2:].replace('\\', '/').rstrip('/') + '/_DAU-NAO/Nhat-ky/muc-luc.db-ocr'
        cam = [x[len('Read('):-1] for x in rao[2].split(',') if x.startswith('Read(') and x.endswith(')')]
        self.assertTrue([m for m in cam if fnmatch.fnmatchcase(dich, m)], 'luật cấm của Hỏi hệ thống không khớp ngăn kín')
        c = sqlite3.connect(srv.TL_DB)
        try:
            dau_nao = [d for (d,) in c.execute('SELECT duong FROM tl') if d.replace('\\', '/').lower().startswith('_dau-nao/')]
        finally:
            c.close()
        self.assertEqual(dau_nao, [])                                       # sổ mục lục không quét ngăn kín thành tài liệu
        st = self.b7_luot()
        rel = os.path.relpath(kin, KHO).replace('\\', '/')
        for key in NOI:
            for r in (rel, rel + '-journal'):
                self.assertNotIn(r, st['chep'][key])
                self.assertFalse(loc_rclone.duoc_chep(st['luat'][key], r), '%s: %s' % (key, r))
        self.khong_mang(st, {'kho mật': (pk, dk)})

    def test_fr011_xep_hong_thi_luot_bo_ca_thu_muc_nho_va_bao(self):
        pt, dt = self.b7_anh('Luu-tru/Chung/B7 fr011 thuong.png', 'fr011 thuong')
        ph = self.b7_viet('Luu-tru/An/B7 fr011 ho so.txt', 'b7 fr011 ho so khac')
        self.b7_quet()
        self.assertEqual(self.chung_doc(self.khoa(pt)), dt)
        loi = []
        self.thay_logerr(lambda: loi.append(1))

        def hong(*a, **k):
            raise OSError('giả: không xếp được chữ nhớ OCR')
        self.thay(ocr, 'xep', hong)
        st = self.b7_luot()
        kq = st['truoc'][-1]
        self.assertIsInstance(kq, tuple)
        self.assertEqual(list(kq[1]), [NHO_REL])
        self.assertIn(LOI_DONG, kq[0])
        self.assertTrue(loi)                                                # lỗi được ghi vào server.log
        self.bo_ca_thu_muc_nho(st)
        for key in NOI:                                                     # các hồ sơ khác vẫn được chép
            for r in (os.path.relpath(pt, KHO).replace('\\', '/'), os.path.relpath(ph, KHO).replace('\\', '/')):
                self.assertIn(r, st['chep'][key], key)
        nhan = '\n'.join(st['nhan'])
        self.assertIn(LOI_DONG, nhan)                                       # người điều hành nhận đúng lời thất bại thì đóng
        self.assertNotIn('B7', nhan)
        self.assertNotIn('.png', nhan)

    def test_chk031_truoc_chep_khong_bao_gio_nem_loi(self):
        self.b7_anh('Luu-tru/Chung/B7 chk031 thuong.png', 'chk031 thuong')
        self.b7_quet()
        self.thay_logerr(lambda: None)

        def hong(*a, **k):
            raise RuntimeError('giả: hỏng')

        def kiem(ca):
            kq = mc.sao_luu.truoc_chep()
            self.assertIsInstance(kq, tuple, ca)
            self.assertIn(NHO_REL, list(kq[1]), ca)
            self.assertIn(LOI_DONG, kq[0], ca)
        lop_that = getattr(mc.sao_luu, 'ocr_lop', None)
        self.thay(mc.sao_luu, 'ocr_lop', hong)                              # khi dọn: trả bản thật
        kiem('ocr_lop ném lỗi')
        mc.sao_luu.ocr_lop = lop_that
        self.thay(ocr, 'xep', hong)
        kiem('ocr.xep ném lỗi')
        mc.sao_luu.ocr_lop = hong
        self.thay_logerr(hong)
        kiem('ocr_lop, ocr.xep và logerr cùng ném lỗi')

    def test_chk034_chi_tao_ngan_kin_khi_can(self):
        kin = ocr.NHO_KIN
        self.b7_quet()                                                      # sổ đọc xong mọi thứ đang chờ (ảnh của lớp khác) trước khi đếm
        _xoa(kin)                                                           # bản cũ (nếu có) đã được giữ, trả lại khi dọn
        pt, _ = self.b7_anh('Luu-tru/Chung/B7 chk034 thuong.png', 'chk034 thuong')
        self.b7_quet()
        self.da_doc(pt)
        self.assertFalse(os.path.exists(kin), 'chỉ đọc tài liệu thường mà đã có ngăn kín')
        pk, dk = self.b7_anh('Luu-tru/Mat/B7 chk034 mat.png', 'chk034 kho mat')
        self.b7_quet()
        self.assertTrue(os.path.isfile(kin))
        self.assertEqual(self.kin_doc(self.khoa(pk)), (dk, 3))

    def test_chk027_ngan_kin_hong_thi_doi_ten_khong_xoa(self):
        kin = ocr.NHO_KIN
        rac = b'day khong phai sqlite ' + secrets.token_hex(32).encode()
        os.makedirs(os.path.dirname(kin), exist_ok=True)
        with open(kin, 'wb') as f:
            f.write(rac)
        pk, dk = self.b7_anh('Luu-tru/Mat/B7 chk027 mat.png', 'chk027 kho mat')
        self.b7_quet()
        self.da_doc(pk)
        hong = glob.glob(glob.escape(kin) + '-hong-*')
        self.assertTrue(hong, 'tệp ngăn kín hỏng không được đổi tên')
        noi_dung = []
        for p in hong:
            with open(p, 'rb') as f:
                noi_dung.append(f.read())
        self.assertIn(rac, noi_dung)                                        # không xoá: tệp hỏng còn nguyên dưới tên -hong-
        self.assertEqual(self.kin_doc(self.khoa(pk)), (dk, 3))              # ngăn kín mới đọc được
        st = self.b7_luot()
        for key in NOI:
            for p in hong:
                r = os.path.relpath(p, KHO).replace('\\', '/')
                self.assertNotIn(r, st['chep'][key])
                self.assertFalse(loc_rclone.duoc_chep(st['luat'][key], r), '%s: %s' % (key, r))
        self.khong_mang(st, {'kho mật': (pk, dk)})

    # ---------- US3, tệp lạ, chưa có gì để xếp, chưa có sổ (T009) ----------
    def dat_tep_nho(self, khoa, chu):
        """Một tệp nhớ theo cách ghi của bản gốc (ocr.py trước bản sửa): NHO\\<khoá[:2]>\\<khoá>.json."""
        p = os.path.join(ocr.NHO, khoa[:2], khoa + '.json')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8') as f:
            json.dump({'chu': chu, 'da': 3}, f, ensure_ascii=False)
        return p

    def test_us3_1_3_tep_nho_cu_duoc_xep_o_luot_dau(self):
        pm, dm = self.b7_anh('Luu-tru/Mat/B7 us3 mat.png', 'us3 kho mat')
        pb, db = self.b7_anh('Luu-tru/An/B7 Mật khẩu us3.png', 'us3 ten bi mat')
        pt, dt = self.b7_anh('Luu-tru/Chung/B7 us3 thuong.png', 'us3 thuong')
        self.b7_quet(ocr_co=False)                                          # sổ đã có ba tài liệu từ trước
        km, kb, kt = self.khoa(pm), self.khoa(pb), self.khoa(pt)
        kl = secrets.token_hex(32) + kt[64:]                                 # khoá không rõ nguồn: không tài liệu nào có nội dung này
        dl = 'B7OCR KHONG RO NGUON ' + secrets.token_hex(8).upper()
        for k, d in ((km, dm), (kb, db), (kt, dt), (kl, dl)):
            self.dat_tep_nho(k, d)
        st = self.b7_luot()
        self.khong_mang(st, {'kho mật': (pm, dm), 'tên bí mật': (pb, db), 'không rõ nguồn': (None, dl)})
        self.co_chu_o_ca_hai_noi(st, dt)
        self.assertEqual([self.chung_doc(k) for k in (km, kb, kt, kl)], [None, None, dt, None])
        self.assertEqual([self.kin_doc(k) for k in (km, kb, kl)], [(dm, 3), (db, 3), (dl, 3)])   # chuyển sang ngăn kín, không xoá
        ocr._nho.clear()
        self.assertEqual([tai_lieu.doc_chu(p) for p in (pt, pm, pb)], [dt, dm, db])
        self.assertEqual([self.b7_so_lan(p) for p in (pt, pm, pb)], [0, 0, 0])     # vẫn dùng được, không OCR lại

    def test_us3_4_chi_co_lenh_copy_len_noi_nhan(self):
        pm, dm = self.b7_anh('Luu-tru/Mat/B7 us3-4 mat.png', 'us3-4 kho mat')
        self.b7_quet(ocr_co=False)
        self.dat_tep_nho(self.khoa(pm), dm)
        st = self.b7_luot()
        lenh = st['lenh'] + st['chay']
        self.assertTrue(lenh)
        self.assertEqual(sorted({x[1] for x in lenh}), ['copy'])
        self.khong_mang(st, {'kho mật': (pm, dm)})

    def dat_tep_la(self):
        la = {'ab/ghi-chu.txt': 'tệp lạ một ' + secrets.token_hex(8), 'thu-muc-la/con/x.json': '{"chu": "tệp lạ hai %s"}' % secrets.token_hex(8)}
        for rel, nd in la.items():
            p = os.path.join(ocr.NHO, *rel.split('/'))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'w', encoding='utf-8') as f:
                f.write(nd)
        return {k: v.encode('utf-8') for k, v in la.items()}

    def test_tep_la_doi_sang_cho_xoa_khong_xoa(self):
        self.b7_anh('Luu-tru/Chung/B7 tep la thuong.png', 'tep la thuong')
        self.b7_quet()
        la = self.dat_tep_la()
        st = self.b7_luot()
        kq = st['truoc'][-1]
        self.assertIsInstance(kq, tuple)
        self.assertEqual(list(kq[1]), [])
        self.assertIn('đã dời 2 tệp lạ sang Cho-xoa (không xoá)', kq[0])
        for ten in ('ghi-chu', 'thu-muc-la', 'x.json'):
            self.assertNotIn(ten, kq[0])
        self.assertFalse(os.path.exists(os.path.join(ocr.NHO, 'ab', 'ghi-chu.txt')))
        self.assertFalse(os.path.exists(os.path.join(ocr.NHO, 'thu-muc-la')))
        moi = self.la_moi()
        self.assertEqual(len(moi), 1, moi)
        co = self.tep_trong(moi[0])
        with open(os.path.join(moi[0], 'LY-DO.txt'), encoding='utf-8-sig') as f:
            self.assertEqual(f.read().strip(), LY_DO_LA)
        self.assertEqual({k: co.get(k) for k in la}, la)                     # đúng nội dung cũ, không xoá
        self.assertEqual([x for x in st['nhan'] if 'chữ nhớ' in x or 'bước trước lượt chép' in x], [])   # không có cảnh báo
        tk = st['tk']
        for key in NOI:
            kiem = loc_rclone.luat_tu_ds(tk._luat_bi_mat() + (tk._luat_rao()[1] + tk.loc_cloud if key == 'cloud' else tk.loc))  # như kiểm toàn bộ
            for rel in co:
                r = os.path.relpath(os.path.join(moi[0], *rel.split('/')), KHO).replace('\\', '/')
                self.assertNotIn(r, st['chep'][key])
                self.assertFalse(loc_rclone.duoc_chep(st['luat'][key], r), '%s: %s' % (key, r))
                self.assertFalse(loc_rclone.duoc_chep(kiem, r), 'kiểm toàn bộ %s xét %s' % (key, r))
            for b in la.values():
                self.assertEqual([p for p, nd in st['chep'][key].items() if b in nd], [], key)

    def test_tep_la_doi_khong_duoc_thi_that_bai_thi_dong(self):
        self.b7_anh('Luu-tru/Chung/B7 tep la hong.png', 'tep la hong')
        self.b7_quet()
        la = self.dat_tep_la()
        self.thay_logerr(lambda: None)
        goc, nho, cho_xoa = os.replace, ocr.NHO, os.path.join(KHO, '_DAU-NAO', 'Cho-xoa')

        def doi(a, b, *k, **kw):       # chỉ việc dời một mục từ thư mục nhớ sang Cho-xoa bị hỏng; so đường dẫn đúng trên cả Windows lẫn Linux (review C1)
            if _trong(a, nho) and _trong(b, cho_xoa):
                raise OSError('giả: tệp đang mở, không dời được')
            return goc(a, b, *k, **kw)
        self.thay(os, 'replace', doi)
        st = self.b7_luot()
        kq = st['truoc'][-1]
        self.assertIsInstance(kq, tuple)
        self.assertEqual(list(kq[1]), [NHO_REL])
        self.assertIn(LOI_DONG, kq[0])
        self.bo_ca_thu_muc_nho(st)
        for rel, b in la.items():                                            # không mất tệp nào
            p = os.path.join(ocr.NHO, *rel.split('/'))
            self.assertTrue(os.path.isfile(p) or any(os.path.isfile(os.path.join(d, *rel.split('/'))) for d in self.la_moi()), rel)

    def test_nho_trong_hay_chua_co_thi_khong_lam_gi(self):
        dem = {}
        lop_that = getattr(mc.sao_luu, 'ocr_lop', None)                     # lấy một lần, trước khi thay (review G3)

        def lop(*a, **k):
            dem['lop'] += 1
            return lop_that(*a, **k)

        def boc(goi):
            goc = hashlib.sha256

            def bam(*a, **k):
                dem['bam'] += 1
                return goc(*a, **k)
            hashlib.sha256 = bam
            try:
                return goi()
            finally:
                hashlib.sha256 = goc
        self.thay(mc.sao_luu, 'ocr_lop', lop)
        for ca in ('chưa có thư mục nhớ', 'thư mục nhớ trống'):
            _xoa(ocr.NHO)
            if ca == 'thư mục nhớ trống':
                os.makedirs(ocr.NHO)
            dem.update(bam=0, lop=0)
            st = self.b7_luot(boc_truoc=boc)
            kq = st['truoc'][-1]
            self.assertIsInstance(kq, tuple, ca)
            self.assertEqual(list(kq[1]), [], ca)
            self.assertNotIn('chữ nhớ', kq[0], ca)
            self.assertEqual(dem, {'bam': 0, 'lop': 0}, ca)                 # không lập bảng, không băm tệp nào
            self.assertEqual([x for x in st['nhan'] if 'chữ nhớ' in x or 'bước trước lượt chép' in x], [], ca)

    def test_chua_co_so_thi_bo_ca_thu_muc_nho_den_khi_co_so(self):
        pt, dt = self.b7_anh('Luu-tru/Chung/B7 chua so thuong.png', 'chua so thuong')
        self.b7_quet()
        kl = secrets.token_hex(32) + self.khoa(pt)[64:]
        self.dat_tep_nho(kl, 'B7OCR KHONG RO NGUON ' + secrets.token_hex(8).upper())
        truoc = self.tep_trong(ocr.NHO)
        cat = os.path.join(self.b7_goc, 'so-tam')
        os.makedirs(cat)
        so = [p for p in (srv.TL_DB, srv.TL_DB + '-journal', tai_lieu.anh_cua(srv.TL_DB)) if os.path.exists(p)]
        for p in so:
            os.replace(p, os.path.join(cat, os.path.basename(p)))

        def tra_so():
            for p in so:
                if os.path.exists(os.path.join(cat, os.path.basename(p))) and not os.path.exists(p):
                    os.replace(os.path.join(cat, os.path.basename(p)), p)
        self.addCleanup(tra_so)
        st = self.b7_luot()
        kq = st['truoc'][-1]
        self.assertIsInstance(kq, tuple)
        self.assertEqual(list(kq[1]), [NHO_REL])
        self.assertIn(LOI_CHUA_SO, kq[0])
        self.assertEqual(self.tep_trong(ocr.NHO), truoc)                    # không tệp nào bị chuyển
        self.bo_ca_thu_muc_nho(st)
        tra_so()                                                            # sổ đã có: lượt kế tiếp xếp bình thường
        st = self.b7_luot()
        kq = st['truoc'][-1]
        self.assertEqual(list(kq[1]), [])
        self.assertIsNone(self.chung_doc(kl))
        self.assertEqual(self.chung_doc(self.khoa(pt)), dt)

    # ---------- bản chép mang tên mã băm của sổ phiên bản Drive (T039, analyze E1) ----------
    def dung_ban_chep(self):
        """Ba bản chép Luu-tru/_Drive-ban/<2>/<SHA-256>.png và một so.json mẫu (định dạng phien_ban.py): (a) có một chỗ ở kho tên giống bí mật,
        (b) mọi chỗ đều được chép, (c) không có trong sổ. Đọc OCR qua đường dẫn bản chép như kho tri thức. Trả về {ca: (đường dẫn, chữ, khoá)}."""
        ca = {}
        for ten in 'abc':
            nd = self.b7_noi_dung('t039 %s' % ten)
            sha = hashlib.sha256(nd.encode('utf-8')).hexdigest()
            ca[ten] = (self.b7_viet('Luu-tru/_Drive-ban/%s/%s.png' % (sha[:2], sha), nd), dau_ocr(nd), sha)

        def ban(ten, cho):
            p, _, sha = ca[ten]
            rel = os.path.relpath(p, KHO).replace('\\', '/')
            return {'mat': 0, 'kt': [os.path.getsize(p), 0, cho[0]], 'ban': [{
                'n': 1, 'sha': sha, 'sha_chu': '', 'luc': 0, 'thay': 0, 'tep': rel, 'ten': cho[0].rsplit('/', 1)[-1],
                'o': [{'tu': i, 'drive': 'B7-t039/' + c.rsplit('/', 1)[-1], 'kho': c, 'tt': ''} for i, c in enumerate(cho)]}]}
        so = {'v': 1, 'tep': {'B7t039aaaaaaaaaa': ban('a', ['Luu-tru/_Drive/B7-t039/Mật khẩu B7 t039.png', 'Luu-tru/_Drive/B7-t039/con/t039 a.png']),
                              'B7t039bbbbbbbbbb': ban('b', ['Luu-tru/_Drive/B7-t039/t039 b.png', 'Luu-tru/_Drive/B7-t039/con/t039 b2.png'])}}
        p = os.path.join(KHO, 'Luu-tru', '_Drive-ban', 'so.json')            # bản cũ (nếu có) đã được giữ, trả lại khi dọn
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(so, f, ensure_ascii=False)
        for ten in 'abc':
            self.assertEqual(tai_lieu.doc_chu(ca[ten][0]), ca[ten][1])
        self.da_doc(*[ca[t][0] for t in 'abc'])
        return {t: (ca[t][0], ca[t][1], self.khoa(ca[t][0])) for t in 'abc'}

    def test_t039_a_ban_chep_co_mot_cho_ten_bi_mat_thi_chu_o_ngan_kin(self):
        _, d, k = self.dung_ban_chep()['a']
        self.assertEqual(self.kin_doc(k), (d, 3))
        self.assertIsNone(self.chung_doc(k))

    def test_t039_b_ban_chep_moi_cho_duoc_chep_thi_chu_o_ngan_chung(self):
        _, d, k = self.dung_ban_chep()['b']
        self.assertEqual(self.chung_doc(k), d)
        self.assertIsNone(self.kin_doc(k))

    def test_t039_c_ban_chep_khong_co_trong_so_thi_chu_o_ngan_kin(self):
        _, d, k = self.dung_ban_chep()['c']
        self.assertEqual(self.kin_doc(k), (d, 3))
        self.assertIsNone(self.chung_doc(k))

    def test_t039_d_luot_chep_dung_o_ca_hai_noi(self):
        ca = self.dung_ban_chep()
        self.b7_quet()
        st = self.b7_luot()
        self.khong_mang(st, {'bản chép có chỗ tên bí mật': ca['a'][:2], 'bản chép không có trong sổ': ca['c'][:2]})
        self.co_chu_o_ca_hai_noi(st, ca['b'][1])
