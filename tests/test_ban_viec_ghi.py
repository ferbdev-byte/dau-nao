# -*- coding: utf-8 -*-
"""Bàn Việc ghi tệp an toàn (tram/ghi_an_toan.py): máy nhân viên tắt đột ngột giữa lúc ghi thì tệp vẫn là bản cũ hay bản mới nguyên vẹn.

Chạy riêng: python van-phong/test_server.py test_ban_viec_ghi"""
import random
import re
import stat
import subprocess
from unittest import mock

from khung import *  # noqa: F401,F403

import ghi_an_toan as gat   # bản của Bàn Việc (tram/), không phải thienkhu.ghi_an_toan của máy chủ

TRAM_DIR = os.path.join(GOC, 'tram')
MAU_TRAM = re.compile(r'^.+\.\d+(\.\d+)?\.tram$')


def thu_muc(ten):
    d = os.path.join(TMP, 'ban-ghi-' + ten)
    os.makedirs(d, exist_ok=True)
    return d


def tam_trong(d):
    return [t for t in os.listdir(d) if MAU_TRAM.match(t)]


def _chi_doc(p):
    os.chmod(p, stat.S_IREAD)


def _bo_chi_doc(goc):
    """Dọn bài: trả cờ ghi cho mọi tệp để thư mục tạm xoá được."""
    for d, _ds, ts in os.walk(goc):
        for t in ts:
            try:
                os.chmod(os.path.join(d, t), stat.S_IREAD | stat.S_IWRITE)
            except OSError:
                pass


def _tam_cay(goc):
    return [os.path.join(d, t) for d, _ds, ts in os.walk(goc) for t in ts + _ds if MAU_TRAM.match(t)]


class BanViecChiDoc(unittest.TestCase):
    """Tệp nguồn chỉ đọc (copy2, copytree chép cả cờ): vẫn chép tới được như cách cũ, không để lại tệp tạm không xoá được."""

    def setUp(self):
        self.d = tempfile.mkdtemp(prefix='ban-chi-doc-', dir=TMP)
        self.addCleanup(shutil.rmtree, self.d, True)
        self.addCleanup(_bo_chi_doc, self.d)
        self.nguon = os.path.join(self.d, 'Hoa don.pdf')
        with open(self.nguon, 'wb') as f:
            f.write(b'%PDF chi doc' * 100)
        _chi_doc(self.nguon)

    def test_chep_copy2_copytree_tu_nguon_chi_doc(self):
        dich = os.path.join(self.d, 'ra', 'a.pdf')
        os.makedirs(os.path.dirname(dich))
        gat.chep(self.nguon, dich, giu_gio=True)
        b = os.path.join(self.d, 'ra', 'b.pdf')
        tam = gat.ten_tam(b)
        shutil.copy2(self.nguon, tam)
        gat.thay_tam(tam, b)
        thu = os.path.join(self.d, 'thu')
        os.makedirs(thu)
        shutil.copy2(self.nguon, os.path.join(thu, 'c.pdf'))
        c = os.path.join(self.d, 'ra', 'thu')
        tam = gat.ten_tam(c, thu_muc=True)
        shutil.copytree(thu, tam)
        gat.thay_tam(tam, c, khong_de=True)
        for p in (dich, b, os.path.join(c, 'c.pdf')):
            with open(p, 'rb') as f:
                self.assertEqual(f.read(), b'%PDF chi doc' * 100, p)
            self.assertFalse(os.stat(p).st_mode & stat.S_IWRITE, p)     # giữ cờ chỉ đọc như copy2 cũ
        self.assertEqual(_tam_cay(self.d), [])

    def test_tam_chi_doc_bi_tu_choi_van_xoa_duoc(self):
        dich = os.path.join(self.d, 'co-roi.pdf')
        viet(dich, 'x')
        tam = gat.ten_tam(dich)
        shutil.copy2(self.nguon, tam)
        self.assertRaises(FileExistsError, gat.thay_tam, tam, dich, khong_de=True)
        thu = gat.ten_tam(os.path.join(self.d, 'goi'), thu_muc=True)
        os.makedirs(thu)
        shutil.copy2(self.nguon, os.path.join(thu, 'a.pdf'))
        viet(os.path.join(self.d, 'goi', 'x'), 'x')
        self.assertRaises(FileExistsError, gat.thay_tam, thu, os.path.join(self.d, 'goi'), khong_de=True)
        self.assertEqual(_tam_cay(self.d), [])

    def test_don_tam_xoa_tep_tam_chi_doc_cu(self):
        p = os.path.join(self.d, 'Hoa don.pdf.123.4.tram')
        shutil.copy2(self.nguon, p)
        cu = time.time() - 120
        os.utime(p, (cu, cu))
        self.assertEqual(gat.don_tam([self.d]), 1)
        self.assertFalse(os.path.exists(p))
        self.assertTrue(os.path.exists(self.nguon))                      # tệp không khớp mẫu thì không đụng, kể cả chỉ đọc

    def test_hop_gui_gui_tep_chi_doc_toi_gui_len_khong_sot_tam(self):
        import hop_gui
        tm, hop = os.path.join(self.d, 'lam-viec'), os.path.join(self.d, 'hop')
        os.makedirs(tm)
        hg = hop_gui.HopGui(tm, os.path.join(self.d, 'so', 'hop.json'), hop)
        p = os.path.join(hop, 'Hoa don chi doc.pdf')
        shutil.copy2(self.nguon, p)
        for i in range(3):
            hg.gui(time.time() + 60 + i)
        gl = os.path.join(tm, 'Gui-len')
        with open(os.path.join(gl, 'Hoa don chi doc.pdf'), 'rb') as f:
            self.assertEqual(f.read(), b'%PDF chi doc' * 100)
        self.assertEqual(_tam_cay(gl), [])


class BanViecVaoCa(unittest.TestCase):
    """Lúc vào ca dọn tệp tạm sót trong mọi thư mục Bàn Việc tự ghi (FR-024), kể cả dang-lam\\<tác nhân> nơi tra() ghi kết quả."""

    def test_thu_muc_vao_ca_va_don(self):
        import khoi_dong as kd
        d = tempfile.mkdtemp(prefix='vao-ca-', dir=TMP)
        self.addCleanup(shutil.rmtree, d, True)
        tm, nha = os.path.join(d, 'lam-viec'), os.path.join(d, 'nha')
        hop = os.path.join(tm, '_hop-thu')
        for x in ('dang-lam/claude-1', 'dang-lam/claude-1-huy', 'giai-trinh/2026-11', 'trang-thai', 'Hop dong/2026', 'Ke-toan/2026-11-26'):
            os.makedirs(os.path.join(hop if not x.startswith(('Hop', 'Ke')) else tm, *x.split('/')))
        os.makedirs(nha)
        with mock.patch.dict(os.environ, {'USERPROFILE': nha}), mock.patch.object(kd, 'GOC', os.path.join(d, 'cai')):
            ds = {os.path.normcase(os.path.abspath(x)) for x in kd.thu_muc_vao_ca(tm, None)}
            for x in (os.path.join(hop, 'dang-lam', 'claude-1'), os.path.join(hop, 'dang-lam', 'claude-1-huy'), os.path.join(hop, 'giai-trinh', '2026-11'),
                      os.path.join(hop, 'trang-thai'), hop, tm, os.path.join(tm, 'Gui-len'), os.path.join(nha, 'Gui-len-may-chu'),
                      os.path.join(tm, 'Ke-toan'), os.path.join(tm, 'Ke-toan', '2026-11-26'), os.path.dirname(kd.KHOI_DONG)):
                self.assertIn(os.path.normcase(os.path.abspath(x)), ds, x)
            self.assertNotIn(os.path.normcase(os.path.join(tm, 'Hop dong')), ds)      # thư mục tài liệu nhân viên: không đụng
            self.assertNotIn(os.path.normcase(os.path.join(tm, 'Hop dong', '2026')), ds)
            cu = time.time() - 120
            sot = os.path.join(hop, 'dang-lam', 'claude-1', 'viec.md.99.1.tram')
            giu = os.path.join(tm, 'Hop dong', 'x.docx.99.1.tram')
            for p in (sot, giu):
                viet(p, 'x')
                os.utime(p, (cu, cu))
            self.assertEqual(kd.don_tam_vao_ca(tm, None), 1)
        self.assertFalse(os.path.exists(sot))
        self.assertTrue(os.path.exists(giu))

    def test_tiep_quan_xoa_tam_bi_giu_van_thu_lai(self):
        """Máy đã có Bàn Việc (K44): bản cũ vừa dừng còn giữ BanViec.exe hai lượt, trình quét virus giữ bản chép .tram năm lần xoá liền.
        Vòng thử lại vẫn đi tiếp và thay được, như trước khi có ghi_an_toan."""
        import khoi_dong as kd
        d = tempfile.mkdtemp(prefix='tiep-quan-', dir=TMP)
        self.addCleanup(shutil.rmtree, d, True)
        dich, moi = os.path.join(d, 'BanViec.exe'), os.path.join(d, 'tai-ve', 'BanViec.exe')
        viet(dich, 'ban cu')
        viet(moi, 'ban moi')
        that_replace, that_remove = os.replace, os.remove
        dem = {'thay': 0, 'xoa': 0}

        def replace(a, b):
            if os.path.normcase(b) == os.path.normcase(dich) and dem['thay'] < 10:     # hai lượt, mỗi lượt _thay thử 5 lần
                dem['thay'] += 1
                raise PermissionError(32, 'bản cũ còn giữ tệp')
            return that_replace(a, b)

        def remove(p):
            if MAU_TRAM.match(os.path.basename(p)) and dem['xoa'] < 5:
                dem['xoa'] += 1
                raise PermissionError(32, 'trình quét virus đang giữ')
            return that_remove(p)

        chay = []
        with mock.patch.object(sys, 'frozen', True, create=True), mock.patch.object(sys, 'executable', moi), \
                mock.patch.object(kd, 'CAU_HINH', os.path.join(d, 'tai-ve', 'tram.json')), mock.patch.object(kd, 'ban_da_cai', lambda: [(dich, [])]), \
                mock.patch.object(kd, '_bam_toi', lambda: kd._bam(moi)), mock.patch.object(kd.subprocess, 'Popen', lambda *a, **k: chay.append(a)), \
                mock.patch.object(os, 'replace', replace), mock.patch.object(os, 'remove', remove), mock.patch.object(time, 'sleep', lambda s: None):
            self.assertTrue(kd.tiep_quan(True))
        with open(dich, encoding='utf-8') as f:
            self.assertEqual(f.read(), 'ban moi')
        self.assertEqual((dem['xoa'], len(chay)), (5, 1))

    def test_danh_sach_gui_len_va_so_sach_khong_hien_tep_tam(self):
        import ke_toan
        d = tempfile.mkdtemp(prefix='ds-tam-', dir=TMP)
        self.addCleanup(shutil.rmtree, d, True)
        for x in ('Gui-len/Bao gia.pdf', 'Gui-len/Bao gia.pdf.123.4.tram', 'Ke-toan/2026-11-26/So.xlsx', 'Ke-toan/2026-11-26/So.xlsx.123.4.tram'):
            viet(os.path.join(d, *x.split('/')), 'x')
        self.assertEqual([x[0].replace('\\', '/') for x in ke_toan.liet_ke(os.path.join(d, 'Ke-toan'))], ['2026-11-26/So.xlsx'])
        cu = dict(giao_dien.S)
        self.addCleanup(lambda: (giao_dien.S.clear(), giao_dien.S.update(cu)))
        giao_dien.S.update(thu_muc=d, tac_nhan=[], luong=[], bat_dau=time.time(), hop_gui=None)
        self.assertEqual([x['ten'] for x in giao_dien.trang_thai()['gui']], ['Bao gia.pdf'])

    def test_chep_vao_thu_muc_hong_giua_chung_khong_sot_thu_muc_tam(self):
        import hop_gui
        d = tempfile.mkdtemp(prefix='chep-vao-', dir=TMP)
        self.addCleanup(shutil.rmtree, d, True)
        self.addCleanup(_bo_chi_doc, d)
        nguon, hop = os.path.join(d, 'Ho so'), os.path.join(d, 'hop')
        viet(os.path.join(nguon, 'a chi doc.pdf'), 'a')
        _chi_doc(os.path.join(nguon, 'a chi doc.pdf'))
        viet(os.path.join(nguon, 'khoa', 'b.pdf'), 'b')
        os.makedirs(hop)
        that_scandir = os.scandir

        def scandir(p='.'):
            # Linux: rmtree đi _rmtree_safe_fd, gọi scandir(<số fd>); fd không có tên, chuyển thẳng cho scandir thật
            if not isinstance(p, int) and os.path.basename(os.fspath(p)) == 'khoa':
                raise PermissionError(13, 'thư mục không đọc được')
            return that_scandir(p)

        with mock.patch.object(os, 'scandir', scandir):
            n, loi = hop_gui.chep_vao(hop, [nguon])
        self.assertEqual((n, len(loi)), (0, 1))
        self.assertEqual(os.listdir(hop), [])                                    # không sót thư mục tạm, kể cả bản chép chỉ đọc

    def test_chep_hong_khong_coi_tam_do_cua_minh_la_ban_hong_da_co(self):
        d = thu_muc('hong-tam')
        p = os.path.join(d, 'so.json')
        with open(p, 'wb') as f:
            f.write(b'{')
        with open(p + '.hong-20261126-010101.%d.7.tram' % os.getpid(), 'wb') as f:     # tạm của bước a bị tắt ngang trước khi đổi tên
            f.write(b'{')
        bao = []
        gat.dat_bao(bao.append)
        self.addCleanup(gat.dat_bao, None)
        self.assertEqual(gat.doc_json(p, mac_dinh={})[1], 'hong')
        self.assertEqual([b['loai'] for b in bao], ['chua_lay_lai'])
        self.assertEqual(len([t for t in os.listdir(d) if '.hong-' in t and not MAU_TRAM.match(t)]), 1)

    def test_luu_gui_tu_choi_ten_giong_tep_tam(self):
        d = tempfile.mkdtemp(prefix='luu-gui-', dir=TMP)
        self.addCleanup(shutil.rmtree, d, True)
        with self.assertRaises(ValueError):
            giao_dien.luu_gui(d, 'Bao gia.docx.12.3.tram', io.BytesIO(b'abc').read, 3)
        self.assertEqual(giao_dien.luu_gui(d, 'Bao gia.docx', io.BytesIO(b'abc').read, 3), 'Bao gia.docx')
        self.assertEqual(_tam_cay(d), [])


class BanViecGhiAnToan(unittest.TestCase):
    def setUp(self):
        self.bao = []
        gat.dat_bao(self.bao.append)
        self.addCleanup(gat.dat_bao, None)

    def test_khong_nap_ma_may_chu(self):
        with open(os.path.join(TRAM_DIR, 'ghi_an_toan.py'), encoding='utf-8') as f:
            ma = f.read()
        self.assertNotIn('thienkhu', ma)
        self.assertEqual(os.path.dirname(os.path.abspath(gat.__file__)), os.path.abspath(TRAM_DIR))

    def test_ten_tam_canh_dich_dung_mau(self):
        d = thu_muc('ten')
        p = os.path.join(d, 'so.json')
        a, b = gat.ten_tam(p), gat.ten_tam(p)
        self.assertNotEqual(a, b)
        for t in (a, b, gat.ten_tam(p, thu_muc=True)):
            self.assertEqual(os.path.dirname(t), d)
            self.assertTrue(os.path.basename(t).startswith('so.json.%d.' % os.getpid()))
            self.assertTrue(MAU_TRAM.match(os.path.basename(t)), t)
            self.assertFalse(os.path.exists(t))

    def test_ghi_de_giu_dung_byte_nhu_cach_cu(self):
        d = thu_muc('byte')
        for chu, ma_hoa in (('Dòng một\nDòng hai có dấu ò\n', 'utf-8'), ('Dòng một\nhai\n', 'utf-8-sig'), ('ascii\nhai\n', 'ascii')):
            for xd in (None, '', '\n', '\r\n'):
                cu, moi = os.path.join(d, 'cu.txt'), os.path.join(d, 'moi.txt')
                with open(cu, 'w', encoding=ma_hoa, newline=xd) as f:
                    f.write(chu)
                gat.ghi_de(moi, chu, ma_hoa=ma_hoa, xuong_dong=xd)
                with open(cu, 'rb') as f1, open(moi, 'rb') as f2:
                    self.assertEqual(f1.read(), f2.read(), (ma_hoa, xd))
        obj = {'ten': 'NhanvienD', 'so': [1, 2], 'chu': 'ô'}
        for kw in ({'ensure_ascii': False}, {'ensure_ascii': False, 'indent': 1}, {}):
            cu, moi = os.path.join(d, 'cu.json'), os.path.join(d, 'moi.json')
            with open(cu, 'w', encoding='utf-8') as f:
                json.dump(obj, f, **kw)
            gat.ghi_json(moi, obj, ma_hoa='utf-8', **kw)
            with open(cu, 'rb') as f1, open(moi, 'rb') as f2:
                self.assertEqual(f1.read(), f2.read(), kw)
        gat.ghi_de(os.path.join(d, 'b.bin'), b'\x00\xff')
        with open(os.path.join(d, 'b.bin'), 'rb') as f:
            self.assertEqual(f.read(), b'\x00\xff')

    def test_chu_khong_co_ma_hoa_la_loi(self):
        d = thu_muc('mahoa')
        for goi in (lambda: gat.ghi_de(os.path.join(d, 'a'), 'x'), lambda: gat.ghi_json(os.path.join(d, 'a'), {}),
                    lambda: gat.tao_moi(os.path.join(d, 'a'), 'x'), lambda: gat.noi_dong(os.path.join(d, 'a'), 'x')):
            self.assertRaises(ValueError, goi)
        self.assertEqual(tam_trong(d), [])

    def test_thu_tu_ghi_flush_fsync_bak_roi_thay(self):
        d = thu_muc('thutu')
        p = os.path.join(d, 'so.json')
        gat.ghi_json(p, {'v': 1}, ma_hoa='utf-8')
        nhat = []
        that_open, that_fsync, that_replace = open, os.fsync, os.replace

        class Tep:
            def __init__(self, f):
                self.f = f

            def __enter__(self):
                return self

            def __exit__(self, *a):
                self.f.close()

            def write(self, b):
                nhat.append(('write',))
                return self.f.write(b)

            def flush(self):
                nhat.append(('flush',))
                return self.f.flush()

            def __getattr__(self, k):
                return getattr(self.f, k)

        def mo(ten, che_do='r', *a, **k):
            f = that_open(ten, che_do, *a, **k)
            return Tep(f) if ('w' in che_do or 'x' in che_do) else f

        def fsync(fd):
            nhat.append(('fsync',))
            return that_fsync(fd)

        def replace(a, b):
            nhat.append(('replace', os.path.basename(a), os.path.basename(b)))
            return that_replace(a, b)

        with mock.patch.object(gat, 'open', mo, create=True), mock.patch.object(gat.os, 'fsync', fsync), mock.patch.object(gat.os, 'replace', replace):
            gat.ghi_json(p, {'v': 2}, bak=True, ma_hoa='utf-8')
        loai = [n[0] for n in nhat]
        # tệp tạm của bản mới: write → flush → fsync trước mọi replace; rồi .bak xong (replace vào so.json.bak); cuối cùng thay so.json
        self.assertEqual(loai[:3], ['write', 'flush', 'fsync'])
        thay = [n for n in nhat if n[0] == 'replace']
        self.assertEqual([t[2] for t in thay], ['so.json.bak', 'so.json'])
        i_bak = nhat.index(thay[0])
        self.assertIn('fsync', loai[3:i_bak])            # bản dự phòng cũng fsync trước khi thay
        self.assertEqual(nhat[-1], thay[1])
        self.assertTrue(MAU_TRAM.match(thay[1][1]))
        with open(p + '.bak', encoding='utf-8') as f:
            self.assertEqual(json.load(f), {'v': 1})
        with open(p, encoding='utf-8') as f:
            self.assertEqual(json.load(f), {'v': 2})

    def test_bak_chi_tu_ban_chinh_doc_duoc(self):
        d = thu_muc('bakhong')
        p = os.path.join(d, 'so.json')
        with open(p, 'wb') as f:
            f.write(b'{"v": ')                       # bản chính hỏng: không bao giờ thành .bak
        gat.ghi_json(p, {'v': 3}, bak=True, ma_hoa='utf-8')
        self.assertFalse(os.path.exists(p + '.bak'))
        open(p, 'wb').close()                         # rỗng 0 byte cũng là hỏng
        gat.ghi_json(p, {'v': 4}, bak=True, ma_hoa='utf-8')
        self.assertFalse(os.path.exists(p + '.bak'))
        gat.ghi_json(p, {'v': 5}, bak=True, ma_hoa='utf-8')
        self.assertEqual(gat.doc_json(p + '.bak'), ({'v': 4}, 'chinh'))
        gat.ghi_json(p, {'v': 6}, ma_hoa='utf-8')    # không bak: .bak giữ nguyên
        self.assertEqual(gat.doc_json(p + '.bak'), ({'v': 4}, 'chinh'))

    def test_thay_that_bai_ban_chinh_nguyen_byte_va_co_bao(self):
        d = thu_muc('thayloi')
        p = os.path.join(d, 'so.json')
        gat.ghi_json(p, {'v': 1}, ma_hoa='utf-8')
        with open(p, 'rb') as f:
            truoc = f.read()

        def hong(a, b):
            raise PermissionError(13, 'đích bị giữ')

        with mock.patch.object(gat.os, 'replace', hong), mock.patch.object(gat.time, 'sleep', lambda s: None):
            self.assertRaises(OSError, gat.ghi_json, p, {'v': 2}, ma_hoa='utf-8')
        with open(p, 'rb') as f:
            self.assertEqual(f.read(), truoc)
        self.assertEqual(tam_trong(d), [])
        self.assertTrue(any(b.get('loai') == 'thay_loi' for b in self.bao), self.bao)

    def test_tao_moi_khong_bao_gio_de(self):
        d = thu_muc('taomoi')
        p = os.path.join(d, 'phieu.json')
        gat.tao_moi(p, '{"a": 1}', ma_hoa='utf-8')
        self.assertRaises(FileExistsError, gat.tao_moi, p, '{"a": 2}', ma_hoa='utf-8')
        with open(p, encoding='utf-8') as f:
            self.assertEqual(f.read(), '{"a": 1}')
        self.assertEqual(tam_trong(d), [])

    def test_thay_tam_thu_muc_va_chep(self):
        d = thu_muc('thaytm')
        dich = os.path.join(d, 'goi')
        tam = gat.ten_tam(dich, thu_muc=True)
        os.makedirs(os.path.join(tam, 'con'))
        viet(os.path.join(tam, 'con', 'a.txt'), 'a')
        gat.thay_tam(tam, dich, khong_de=True)
        self.assertTrue(os.path.isfile(os.path.join(dich, 'con', 'a.txt')))
        tam2 = gat.ten_tam(dich, thu_muc=True)
        os.makedirs(tam2)
        self.assertRaises(FileExistsError, gat.thay_tam, tam2, dich, khong_de=True)
        self.assertFalse(os.path.exists(tam2))
        nguon = os.path.join(d, 'nguon.bin')
        with open(nguon, 'wb') as f:
            f.write(b'abc' * 1000)
        gat.chep(nguon, os.path.join(d, 'ban.bin'))
        with open(os.path.join(d, 'ban.bin'), 'rb') as f:
            self.assertEqual(f.read(), b'abc' * 1000)
        self.assertEqual(tam_trong(d), [])

    def test_noi_dong_va_doc_dong_chiu_dong_cat_do(self):
        d = thu_muc('noi')
        p = os.path.join(d, 'tram.log')
        with open(p, 'wb') as f:
            f.write('dòng một\nđang ghi d'.encode('utf-8') + 'ò'.encode('utf-8')[:1])   # sập giữa chữ "ò"
        dong = gat.doc_dong(p)
        self.assertEqual(dong[0], 'dòng một')
        self.assertEqual(len(dong), 2)
        gat.noi_dong(p, 'dòng ba', ma_hoa='utf-8')
        dong = gat.doc_dong(p)
        self.assertEqual(dong[-1], 'dòng ba')        # có \n trước nên dòng mới không dính vào dòng dở
        self.assertEqual(len(dong), 3)
        self.assertEqual(gat.doc_dong(os.path.join(d, 'khong-co.log')), [])
        self.assertEqual(gat.doc_dong(p, toi_da_byte=9)[-1], 'dòng ba')

    def test_doc_json_hong_co_bak_thi_lay_bak_va_bao_moi_lan_thay(self):
        d = thu_muc('docbak')
        p = os.path.join(d, 'so.json')
        gat.ghi_json(p, {'v': 1}, ma_hoa='utf-8')
        gat.ghi_json(p, {'v': 2}, bak=True, ma_hoa='utf-8')
        with open(p, 'wb') as f:
            f.write(b'{"v": 2')
        self.assertEqual(gat.doc_json(p, mac_dinh={}), ({'v': 1}, 'bak'))
        self.assertEqual(gat.doc_json(p, mac_dinh={}), ({'v': 1}, 'chinh'))   # bản chính đã được thay bằng .bak
        hong = [t for t in os.listdir(d) if '.hong-' in t]
        self.assertEqual(len(hong), 1)
        with open(os.path.join(d, hong[0]), 'rb') as f:
            self.assertEqual(f.read(), b'{"v": 2')   # bản chép để xem, không đổi
        self.assertEqual([b['loai'] for b in self.bao], ['lay_bak'])
        self.assertEqual(tam_trong(d), [])

    def test_doc_json_da_co_hong_trung_ma_bam_van_lay_bak(self):
        # giết giữa "chép .hong" và "thay bằng .bak": lần sau bỏ bước chép, vẫn lấy .bak
        d = thu_muc('dochong')
        p = os.path.join(d, 'so.json')
        with open(p + '.bak', 'w', encoding='utf-8') as f:
            json.dump({'v': 1}, f)
        with open(p, 'wb') as f:
            f.write(b'xx')
        with open(p + '.hong-20261126-010101', 'wb') as f:
            f.write(b'xx')
        self.assertEqual(gat.doc_json(p), ({'v': 1}, 'bak'))
        self.assertEqual(len([t for t in os.listdir(d) if '.hong-' in t]), 1)
        self.assertEqual([b['loai'] for b in self.bao], ['lay_bak'])

    def test_doc_json_tep_rong_lap_lai_van_lay_bak(self):
        d = thu_muc('docrong')
        p = os.path.join(d, 'so.json')
        with open(p + '.bak', 'w', encoding='utf-8') as f:
            json.dump([1], f)
        for _ in range(3):
            open(p, 'wb').close()
            self.assertEqual(gat.doc_json(p, mac_dinh=[]), ([1], 'bak'))
        self.assertEqual(len([t for t in os.listdir(d) if '.hong-' in t]), 1)
        self.assertEqual([b['loai'] for b in self.bao], ['lay_bak'] * 3)

    def test_doc_json_khong_bak_bao_mot_lan(self):
        d = thu_muc('docmat')
        p = os.path.join(d, 'so.json')
        with open(p, 'wb') as f:
            f.write(b'{')
        self.assertEqual(gat.doc_json(p, mac_dinh={'x': 0}), ({'x': 0}, 'hong'))
        self.assertEqual(gat.doc_json(p, mac_dinh={'x': 0}), ({'x': 0}, 'hong'))
        self.assertEqual([b['loai'] for b in self.bao], ['chua_lay_lai'])
        with open(p, 'rb') as f:
            self.assertEqual(f.read(), b'{')          # bản hỏng không bị xoá
        # .bak hỏng cũng không dùng; kiem() loại dạng sai
        with open(p + '.bak', 'wb') as f:
            f.write(b'[')
        self.assertEqual(gat.doc_json(p, mac_dinh=1)[1], 'hong')
        with open(p + '.bak', 'w', encoding='utf-8') as f:
            json.dump([1], f)
        self.assertEqual(gat.doc_json(p, mac_dinh=1, kiem=lambda o: isinstance(o, dict))[1], 'hong')

    def test_chi_bao_lay_bak_khi_da_thay_ban_chinh(self):
        d = thu_muc('baothay')
        p = os.path.join(d, 'so.json')
        with open(p + '.bak', 'w', encoding='utf-8') as f:
            json.dump({'v': 1}, f)
        with open(p, 'wb') as f:
            f.write(b'{')

        def hong(a, b):
            raise PermissionError(13, 'đích bị giữ')

        with mock.patch.object(gat.os, 'replace', hong), mock.patch.object(gat.time, 'sleep', lambda s: None):
            self.assertEqual(gat.doc_json(p), ({'v': 1}, 'bak'))      # vẫn dùng bản dự phòng cho lần này
        self.assertNotIn('lay_bak', [b['loai'] for b in self.bao])     # nhưng chưa thay được bản chính thì không báo đã lấy
        self.assertIn('thay_loi', [b['loai'] for b in self.bao])
        self.assertEqual(gat.doc_json(p), ({'v': 1}, 'bak'))          # lần sau thay được: báo
        self.assertEqual([b['loai'] for b in self.bao].count('lay_bak'), 1)

    def test_doc_json_ban_chinh_khong_co_thi_khong_lay_bak(self):
        d = thu_muc('docko')
        p = os.path.join(d, 'so.json')
        with open(p + '.bak', 'w', encoding='utf-8') as f:
            json.dump({'v': 1}, f)
        self.assertEqual(gat.doc_json(p, mac_dinh=None), (None, 'mac_dinh'))
        self.assertFalse(os.path.exists(p))
        self.assertEqual(self.bao, [])

    def test_doc_chu_giai_ma_chat(self):
        d = thu_muc('docchu')
        p = os.path.join(d, 'SO-TAY.md')
        gat.ghi_de(p, 'Sổ tay\n', ma_hoa='utf-8')
        gat.ghi_de(p, 'Sổ tay mới\n', bak=True, ma_hoa='utf-8')
        with open(p, 'wb') as f:
            f.write('Sổ'.encode('cp1258', errors='replace') + b'\xff')
        self.assertEqual(gat.doc_chu(p, ma_hoa='utf-8'), ('Sổ tay\n', 'bak'))
        self.assertRaises(ValueError, gat.doc_chu, p)

    def test_doc_hong_roi_ghi_hai_lan_khong_mat_bak(self):
        d = thu_muc('dochai')
        p = os.path.join(d, 'so.json')
        gat.ghi_json(p, {'v': 1}, ma_hoa='utf-8')
        gat.ghi_json(p, {'v': 2}, bak=True, ma_hoa='utf-8')
        with open(p, 'wb') as f:
            f.write(b'\x00\x00')
        self.assertEqual(gat.doc_json(p), ({'v': 1}, 'bak'))
        gat.ghi_json(p, {'v': 3}, bak=True, ma_hoa='utf-8')
        gat.ghi_json(p, {'v': 4}, bak=True, ma_hoa='utf-8')
        self.assertEqual(gat.doc_json(p + '.bak'), ({'v': 3}, 'chinh'))
        self.assertEqual(gat.doc_json(p), ({'v': 4}, 'chinh'))
        # không .bak: bản hỏng không bao giờ thành .bak qua hai lần ghi sau
        q = os.path.join(d, 'moi.json')
        with open(q, 'wb') as f:
            f.write(b'{')
        self.assertEqual(gat.doc_json(q, mac_dinh={})[1], 'hong')
        gat.ghi_json(q, {'v': 1}, bak=True, ma_hoa='utf-8')
        self.assertFalse(os.path.exists(q + '.bak'))
        gat.ghi_json(q, {'v': 2}, bak=True, ma_hoa='utf-8')
        self.assertEqual(gat.doc_json(q + '.bak'), ({'v': 1}, 'chinh'))

    def test_don_tam_chi_xoa_tep_tam_cu_khong_de_quy(self):
        d = thu_muc('don')
        con = os.path.join(d, 'con')
        os.makedirs(con, exist_ok=True)
        cu = time.time() - 120
        ten = {'so.json.123.4.tram': True, 'so.json.123.tram': True, 'so.json.tram': False, 'so.json.abc.tram': False,
               'so.json.123.4.tram.txt': False, 'so.json': False, 'moi.json.123.4.tram': False}
        for t in ten:
            viet(os.path.join(d, t), 'x')
            if t != 'moi.json.123.4.tram':
                os.utime(os.path.join(d, t), (cu, cu))
        viet(os.path.join(con, 'a.json.1.2.tram'), 'x')
        os.utime(os.path.join(con, 'a.json.1.2.tram'), (cu, cu))
        self.assertEqual(gat.don_tam([d, os.path.join(d, 'khong-co')]), 2)
        for t, xoa in ten.items():
            self.assertEqual(os.path.exists(os.path.join(d, t)), not xoa, t)
        self.assertTrue(os.path.exists(os.path.join(con, 'a.json.1.2.tram')))

    def test_tra_bi_giet_giua_chung_khong_bao_gio_hai_khoi_ket_qua(self):
        """Máy tắt giữa lúc tra() ghi kết quả: lần sau Bàn Việc làm tiếp việc dở, phiếu cuối cùng có đúng một khối "## Kết quả" đầy đủ."""
        import builtins
        kq = 'Đã soạn xong, file là 2026-11-13 Bao gia.md.'
        that_open = builtins.open

        class Sap(BaseException):
            """Máy tắt: không khối except Exception nào bắt được."""

        for cat in (3, 8, 20, 40):          # số chữ (hay byte) kịp xuống đĩa trước khi máy tắt
            kho = os.path.join(TMP, 'tra-giet-%d' % cat)
            nha = os.path.join(kho, 'Nhan-vien', 'NhanvienD')
            os.makedirs(nha)
            ma = hop_thu.dat_viec(kho, 'NhanvienD', 'Soạn báo giá cho công ty A', datetime.datetime(2026, 11, 13, 9, 0, 0))
            with open(os.path.join(nha, '_hop-thu', 'viec-moi', ma + '.md'), 'rb') as f:
                goc = f.read()
            cu = tram.chay_claude
            tram.chay_claude = lambda claude, thu_muc, loi, het_gio: (True, kq)
            self.addCleanup(setattr, tram, 'chay_claude', cu)
            sap = [True]

            class Tep:
                def __init__(self, f):
                    self.f = f

                def __enter__(self):
                    return self

                def __exit__(self, *a):
                    self.f.close()

                def write(self, d):
                    self.f.write(d[:cat])
                    self.f.flush()
                    self.f.close()
                    sap[0] = False
                    raise Sap()

                def __getattr__(self, k):
                    return getattr(self.f, k)

            def mo(ten, che_do='r', *a, **k):
                f = that_open(ten, che_do, *a, **k)
                if sap[0] and 'dang-lam' in str(ten) and any(c in che_do for c in 'awx'):
                    return Tep(f)
                return f

            with mock.patch.object(builtins, 'open', mo):
                with self.assertRaises(Sap):
                    tram.chay(nha, 'claude-1', 'claude', mot_lan=True, ghi=lambda s: None)
            self.assertFalse(sap[0], 'không có lần ghi nào vào dang-lam')
            tram.chay(nha, 'claude-1', 'claude', mot_lan=True, ghi=lambda s: None)     # bật lại máy: làm tiếp việc dở
            xong = os.path.join(nha, '_hop-thu', 'viec-xong', 'claude-1')
            self.assertEqual(os.listdir(xong), [ma + '.md'], cat)
            with open(os.path.join(xong, ma + '.md'), 'rb') as f:
                self.assertEqual(f.read(), goc + ('\n\n## Kết quả\n' + kq + '\n').encode('utf-8'), cat)

    def test_rut_dien_100_vong(self):
        """Tiến trình con ghi liên tục (ghi_de có .bak khoảng 200 KB, tao_moi, noi_dong); mẹ chờ dòng bat-dau rồi giết ở lúc ngẫu nhiên.
        Sửa CI PR #242 (Ubuntu 73/100), như 7268063 của bài máy chủ: sau khoảng chờ ngẫu nhiên, 4/5 số vòng chờ tới khi thấy tạm của con
        (đúng PID trong tên) rồi mới giết, nên 80 vòng trúng lúc ghi không còn tuỳ tốc độ máy; 1/5 số vòng giữ giết ngẫu nhiên thuần."""
        d = thu_muc('rutdien')
        p, nk = os.path.join(d, 'so.json'), os.path.join(d, 'nhat-ky.log')
        con = ('import json, os, sys\n'
               'sys.path.insert(0, %r)\n'
               'import ghi_an_toan as g\n'
               'd = %r\n'
               'p, nk = os.path.join(d, "so.json"), os.path.join(d, "nhat-ky.log")\n'
               'i = 0\n'
               'sys.stdout.write("bat-dau\\n"); sys.stdout.flush()\n'
               'while True:\n'
               '    i += 1\n'
               '    g.ghi_json(p, {"i": i, "dem": "x" * 200000}, bak=True, ma_hoa="utf-8")\n'
               '    try:\n'
               '        g.tao_moi(os.path.join(d, "phieu-%%d-%%d.json" %% (os.getpid(), i)), json.dumps({"i": i, "dem": "y" * 5000}), ma_hoa="utf-8")\n'
               '    except FileExistsError:\n'
               '        pass\n'
               '    g.noi_dong(nk, json.dumps({"i": i, "dem": "z" * 300}), ma_hoa="utf-8")\n') % (TRAM_DIR, d)
        ngau = random.Random(22)
        trung = 0
        for vong in range(100):
            pr = subprocess.Popen([sys.executable, '-I', '-c', con], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            try:
                self.assertEqual(pr.stdout.readline().strip(), b'bat-dau')
                time.sleep(ngau.uniform(0, 0.03))
                cua_con = re.compile(r'\.%d(\.\d+)?\.tram$' % pr.pid)
                co_tam, han = any(cua_con.search(t) for t in tam_trong(d)), time.time() + 10
                while vong % 5 and not co_tam and pr.poll() is None and time.time() < han:   # 4/5 số vòng: chờ thấy tạm của con rồi giết
                    co_tam = any(cua_con.search(t) for t in tam_trong(d))
                self.assertTrue(co_tam or not vong % 5, 'vòng %d: 10 giây không thấy tạm của con' % vong)
                self.assertIsNone(pr.poll(), 'vòng %d: con tự chết trước khi bị giết' % vong)
                pr.kill()
                pr.wait(10)
            finally:
                if pr.poll() is None:
                    pr.kill()
                pr.stdout.close()
                pr.stderr.close()
            sot = tam_trong(d)
            if co_tam or sot:
                trung += 1
            # nguyên vẹn: sổ và .bak đọc được, đúng cỡ; phiếu tạo mới luôn đủ; nhật ký chỉ có thể dở ở dòng cuối
            for q in (p, p + '.bak'):
                if os.path.exists(q):
                    with open(q, encoding='utf-8') as f:
                        self.assertEqual(len(json.load(f)['dem']), 200000, (vong, q))
            for t in os.listdir(d):
                if t.startswith('phieu-') and t.endswith('.json'):
                    with open(os.path.join(d, t), encoding='utf-8') as f:
                        self.assertEqual(len(json.load(f)['dem']), 5000, (vong, t))
            dong = gat.doc_dong(nk)
            for x in dong[:-1]:
                if x:
                    self.assertEqual(len(json.loads(x)['dem']), 300, vong)
            for t in sot:
                os.remove(os.path.join(d, t))
        self.assertTrue(os.path.exists(p))
        print('\nrút điện Bàn Việc: %d/100 vòng trúng lúc ghi, 100/100 nguyên vẹn' % trung, file=sys.stderr)
        self.assertGreaterEqual(trung, 80)
