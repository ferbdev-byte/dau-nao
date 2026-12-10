# -*- coding: utf-8 -*-
"""Nghiệm thu (a) của phiếu "Host sập": giết server.py thật đúng lúc đang ghi, mở lại thì dữ liệu nguyên vẹn, 100 lần liên tiếp (B22, FR-039,
SC-001; research.md R15).

100 vòng nối tiếp trên một kho mẫu trong thư mục tạm, bản chép mã ở _DAU-NAO/van-phong (test_san_sang.MayChuThat: cổng riêng, môi trường con
dựng từ đầu, không gọi ra ngoài, dừng tiến trình theo số tiến trình, không bao giờ theo tên). Sáu sổ quan trọng mẫu (đều trong phuc_hoi.TEP_Q)
có dữ liệu đúng dạng của từng sổ và khác nhau từng sổ; trước mỗi lần khởi động, bài làm hỏng chúng bằng cùng byte mỗi vòng (nửa đầu bản tốt
của chính sổ đó); lúc khởi động, bước phục hồi chép bản hỏng sang .hong-* (lần đầu) và thay sổ bằng .bak qua tệp tạm trong .dang-ghi.

Mỗi vòng (và mỗi lượt mở đầy đủ) phải do bài giết tiến trình con còn sống: con tự thoát trước lệnh giết thì bài hỏng ngay, 100/100 vòng
(Codex 2b mục 2). Đếm riêng hai bằng chứng của FR-039 (review Codex gói 1 mục 14, gói 2 mục 5), không cái nào cộng thay cái nào:
  (a) ngay trước lệnh giết, bài thấy trong .dang-ghi một tệp tạm của đúng một sổ mẫu (hay bản .hong-* của nó, khớp nguyên tên) mang ĐÚNG số
      tiến trình của con đang chạy (so số nguyên theo mẫu tên <đích>.<pid>.<n>.dang-ghi.tmp, không so chuỗi con), tạo sau lúc con bắt đầu
      (lần dùng lại số tiến trình không lẫn được tệp cũ): ít nhất 80/100 vòng;
  (b) sau khi con đã chết hẳn, còn tệp tạm như thế: ít nhất 1 vòng.
Dòng kết quả in mã commit đã chạy, số vòng giết, số vòng thấy tạm, số vòng còn tạm.
Sau mỗi lần giết (kể cả lần giết sau lượt mở đầy đủ), trước khi làm hỏng lại, bài đối chiếu nguyên trạng đĩa (chỉ đọc, gói 2 mục 6):
  - mỗi sổ mẫu là bản cũ (bản hỏng của chính nó) hay bản mới (bản tốt của chính nó), so mã băm; bản hỏng thì .bak phải là bản tốt; .bak luôn là
    bản tốt; mọi .hong-* của sổ là đúng bản hỏng của sổ đó;
  - tệp đã có trong Nhat-ky ở lần kiểm trước không biến mất; tệp .json khác và dấu chạy đọc được;
  - nhật ký (su-kien-*.jsonl, server.log cạnh mã): phần đã ghi xong (tới dấu xuống dòng cuối) ở lần kiểm trước vẫn còn nguyên byte; dòng mới
    ghi xong phải đọc được, trừ đúng phần đuôi ghi dở của lần giết trước;
  - cây git của repo mẫu sạch (gói 2 mục 7).
Cứ 10 vòng: để máy chủ chạy tới /api/ping từ nguyên trạng sau lần giết vừa rồi (không làm hỏng lại), rồi kiểm mọi sổ và .bak là bản tốt,
phuc-hoi.json của chính lần mở đó (khác bản có trước lúc mở, giờ không sớm hơn lúc bài chạy con) và dấu chạy mang số tiến trình của nó, tệp
tạm của tiến trình cũ đã dọn, cây git sạch; rồi giết và đối chiếu như trên.
Bỏ qua trong lượt máy chủ tự cập nhật (bất biến 8); chạy riêng: python van-phong/test_server.py test_giet_may_chu"""
import re

from khung import *  # noqa: F401,F403
from test_san_sang import HAN_SAN_SANG, MayChuThat, git_mau

VONG = 100
TEP = ('kinh-nghiem.json', 'quan-ly-hoi-chu.json', 'lay-lai.json', 'drive-chia-se.json', 'an-giang.json', 'goi-ai.json')
MAU_TAM = re.compile(r'^(?P<dich>.+)\.(?P<pid>\d+)\.(?P<n>\d+)\.dang-ghi\.tmp$')   # tên tạm của ghi_an_toan.ten_tam


def mau_so(ten, luc):
    """Bản tốt đúng dạng bước nạp của sổ ten đọc (thời điểm luc: còn trong hạn giữ), byte UTF-8; mỗi sổ khoá, mã và chữ riêng."""
    if ten == 'kinh-nghiem.json':        # kinh_nghiem.doc: {'v', 'ds': [{id, ban, chu}]}, ghi bằng indent=1
        return json.dumps({'v': 1, 'ds': [{'id': 'kn%05d' % i, 'ban': 'An', 'chu': 'Kinh nghiệm %d: báo giá ghi rõ đơn vị, mã hàng và hạn' % i}
                                          for i in range(30000)]}, ensure_ascii=False, indent=1).encode('utf-8')
    if ten == 'quan-ly-hoi-chu.json':    # quan_ly.ql_nap: {'v', 'hoi': {mã: lúc}, 'mo_ta': {mã: [bàn, việc, lúc]}}
        d = {'v': 1, 'hoi': {'ql%05d' % i: luc for i in range(20000)},
             'mo_ta': {'ql%05d' % i: ['Bình', 'Việc %d chờ chủ trả lời về giá phế liệu sắt' % i, luc] for i in range(20000)}}
    elif ten == 'lay-lai.json':          # lay_lai.ll_nap: {'tb', 'phieu', 'canh'} đều là dict
        d = {'tb': {'ll%05d' % i: {'ban': 'Chi', 'luc': luc, 'ds': [['Gui-len/Hop dong %d.docx' % i, 2000 + i, luc]], 'lay': {}}
                    for i in range(16000)}, 'phieu': {'pl%03d' % i: luc for i in range(50)}, 'canh': {}}
    elif ten == 'drive-chia-se.json':    # chia_se.cs_nap: {'muc', 'phieu', 'chon', 'sach', 'xong'} đều là dict
        d = {'muc': {'dr%05d' % i: {'ban': 'Dung', 'ten': 'Bảng kê cân xe %d.xlsx' % i, 'thay': luc} for i in range(25000)},
             'phieu': {}, 'chon': {}, 'sach': {}, 'xong': {}}
    elif ten == 'an-giang.json':         # an_giang.ag_nap: {'tt', 'phieu', 'giao', 'quyen'} là dict, 'ls' là list
        d = {'tt': {'xa%05d' % i: {'muc': 'da-den', 'ai': 'Em', 'luc': luc} for i in range(15000)},
             'ls': [{'ma': 'xa%05d' % i, 'ai': 'Em', 'luc': luc, 'chu': 'Đã ghé xã %d' % i} for i in range(5000)],
             'phieu': {}, 'giao': {}, 'quyen': {'Em': 'sua'}}
    elif ten == 'goi-ai.json':           # tro_ly.ai_nap: {'ngay', 'so', 'ten'}
        d = {'ngay': time.strftime('%Y-%m-%d', time.localtime(luc)), 'so': 17, 'ten': 4}
    else:
        raise KeyError(ten)
    return json.dumps(d, ensure_ascii=False).encode('utf-8')


_DICH = re.compile('^(?:%s)(?:\\.hong-\\d{8}-\\d{6}(?:-\\d+)?)?$' % '|'.join(re.escape(t) for t in TEP))   # sổ mẫu hay bản .hong-* của nó


def tam_cua(thu_muc, pid, luc):
    """Tệp tạm trong thu_muc của đúng một sổ mẫu (hay bản .hong-* của nó; không nhận tên chỉ bắt đầu bằng tên sổ, Codex 2b mục 2) mang đúng
    số tiến trình pid (so số nguyên, không so chuỗi con), tạo từ giờ luc trở đi (theo đồng hồ của tệp: tệp sót của một tiến trình cũ trùng
    số không lọt)."""
    try:
        ds = os.listdir(thu_muc)
    except OSError:
        return []
    ra = []
    for t in ds:
        k = MAU_TAM.match(t)
        if not k or int(k.group('pid')) != pid or not _DICH.match(k.group('dich')):
            continue
        try:
            st = os.stat(os.path.join(thu_muc, t))
        except OSError:
            continue                              # vừa được thay hay dọn: không còn là bằng chứng
        if getattr(st, 'st_birthtime', st.st_ctime) >= luc:   # con khởi động Python > 60 ms sau luc: nhịp thô ~15,6 ms của giờ tệp không lọt
            ra.append(t)
    return ra


def _bam(b):
    return hashlib.sha256(b).hexdigest()


def _doc(p):
    with open(p, 'rb') as f:
        return f.read()


class NhanTamCuaChinhTienTrinh(unittest.TestCase):
    """Tự kiểm bộ nhận bằng chứng (a)/(b) (review Codex gói 2 mục 5): không chạy máy chủ, chạy cả trong lượt tự cập nhật."""

    def test_chi_nhan_dung_so_tien_trinh_va_tep_moi(self):
        d = tempfile.mkdtemp(dir=TMP)
        pid = 4321
        cu = ['kinh-nghiem.json.%d.7.dang-ghi.tmp' % pid,        # đúng số nhưng tạo trước lúc con bắt đầu (số tiến trình dùng lại)
              'lay-lai.json.9999.%d.dang-ghi.tmp' % pid,         # số tiến trình nằm ở trường số thứ tự của tiến trình khác
              'an-giang.json.14321.2.dang-ghi.tmp',              # số tiến trình khác chứa số này
              'lich.json.%d.3.dang-ghi.tmp' % pid,               # không phải sổ mẫu
              'goi-ai.json-khac.%d.4.dang-ghi.tmp' % pid,        # chỉ bắt đầu bằng tên sổ mẫu
              'kinh-nghiem.json.bak.%d.5.dang-ghi.tmp' % pid,    # tên phụ khác .hong-*
              'lay-lai.json.hong-x.%d.6.dang-ghi.tmp' % pid]     # .hong- không đúng dạng giờ
        for t in cu:
            viet(os.path.join(d, t), 'x')
        time.sleep(0.05)
        luc = time.time()
        self.assertEqual(tam_cua(d, pid, luc), [])
        time.sleep(0.05)       # giờ tạo tệp trên Windows theo nhịp đồng hồ thô (~15,6 ms): tệp tạo ngay sau luc có thể mang giờ sớm hơn luc
        viet(os.path.join(d, 'goi-ai.json.%d.12.dang-ghi.tmp' % pid), 'x')
        viet(os.path.join(d, 'kinh-nghiem.json.hong-20261126-050000.%d.13.dang-ghi.tmp' % pid), 'x')
        viet(os.path.join(d, 'an-giang.json.hong-20261126-050000-2.%d.14.dang-ghi.tmp' % pid), 'x')
        viet(os.path.join(d, 'goi-ai.json-khac.%d.15.dang-ghi.tmp' % pid), 'x')       # tạo sau luc nhưng không phải sổ mẫu
        self.assertEqual(sorted(tam_cua(d, pid, luc)), ['an-giang.json.hong-20261126-050000-2.%d.14.dang-ghi.tmp' % pid,
                                                        'goi-ai.json.%d.12.dang-ghi.tmp' % pid,
                                                        'kinh-nghiem.json.hong-20261126-050000.%d.13.dang-ghi.tmp' % pid])


@unittest.skipIf(trong_luot_cap_nhat(), 'lượt tự cập nhật trên máy host: bài giết server.py thật chạy riêng (test_giet_may_chu)')
class GietMayChuThat(unittest.TestCase):
    def setUp(self):
        self.m = MayChuThat()
        self.addCleanup(self.m.giet)
        m = self.m
        luc = int(time.time())
        self.tot = {t: mau_so(t, luc) for t in TEP}
        self.hong = {t: b[:len(b) // 2] for t, b in self.tot.items()}         # cùng byte mỗi vòng, nửa đầu bản tốt của chính sổ đó
        self.bam_tot = {t: _bam(b) for t, b in self.tot.items()}
        self.bam_hong = {t: _bam(b) for t, b in self.hong.items()}
        assert len(set(self.bam_tot.values()) | set(self.bam_hong.values())) == 2 * len(TEP), 'dữ liệu mẫu trùng giữa các sổ'
        for t in TEP:
            for ten in (t + '.bak', t):
                with open(os.path.join(m.nk, ten), 'wb') as f:
                    f.write(self.tot[t])
        viet(os.path.join(m.nk, 'lich.json'), '[]')
        m.lam_repo()                              # mã ở _DAU-NAO/van-phong đã commit; git hỏng thì bài hỏng, không bỏ qua
        self.da_co = set(os.listdir(m.nk))        # tệp trong Nhat-ky đã thấy: không được biến mất
        self.xong = {}                            # nhật ký -> byte đã ghi xong (tới '\n' cuối) ở lần kiểm trước
        self.duoi = {}                            # nhật ký -> phần đuôi chưa có '\n' ở lần kiểm trước (ghi dở khi bị giết)

    def tam_cua(self, pid, luc):
        return tam_cua(self.m.tam, pid, luc)

    def lam_hong(self):
        for ten in TEP:
            with open(os.path.join(self.m.nk, ten), 'wb') as f:
                f.write(self.hong[ten])

    def _kiem_nhat_ky(self, p, la_json, n):
        try:
            b = _doc(p)
        except FileNotFoundError:
            self.assertNotIn(p, self.xong, 'lần %s: nhật ký %s biến mất' % (n, os.path.basename(p)))
            return
        cu, duoi = self.xong.get(p, b''), self.duoi.get(p, b'')
        self.assertTrue(b.startswith(cu), 'lần %s: dòng đã ghi xong của %s bị mất hay bị đổi' % (n, os.path.basename(p)))
        moi = b[len(cu):]
        cat = moi.rfind(b'\n') + 1
        if la_json:
            for i, d in enumerate(moi[:cat].split(b'\n')[:-1]):
                if i == 0 and duoi:
                    self.assertTrue(d.startswith(duoi), 'lần %s: %s' % (n, os.path.basename(p)))
                    continue                      # đúng phần đuôi ghi dở của lần giết trước, nay đã được xuống dòng
                json.loads(d)
        self.xong[p], self.duoi[p] = cu + moi[:cat], moi[cat:]

    def kiem_sau_giet(self, n):
        """Nguyên trạng đĩa ngay sau một lần giết, chỉ đọc, trước khi làm hỏng lại."""
        m = self.m
        for ten in TEP:
            p = os.path.join(m.nk, ten)
            self.assertTrue(os.path.isfile(p), 'lần %s: %s biến mất' % (n, ten))
            h = _bam(_doc(p))
            self.assertIn(h, (self.bam_hong[ten], self.bam_tot[ten]), 'lần %s: %s không phải bản cũ hay bản mới đã biết' % (n, ten))
            self.assertEqual(_bam(_doc(p + '.bak')), self.bam_tot[ten], 'lần %s: %s.bak không còn là bản tốt' % (n, ten))
            for x in os.listdir(m.nk):
                if x.startswith(ten + '.hong-') and not MAU_TAM.match(x):
                    self.assertEqual(_bam(_doc(os.path.join(m.nk, x))), self.bam_hong[ten], 'lần %s: %s không đúng bản hỏng' % (n, x))
        co = set(os.listdir(m.nk))
        # tệp phụ của SQLite (-journal, -wal, -shm) không tính: bị giết giữa một lượt ghi sổ mục lục thì -journal nằm lại, lần mở sau SQLite
        # hoàn tác lượt ghi dở rồi tự xoá nó. Mất tệp đó là phục hồi đúng, không phải mất dữ liệu (CI của B72 gặp ở lượt mở đầy đủ)
        self.assertEqual(sorted(x for x in self.da_co - co if not x.endswith(('-journal', '-wal', '-shm'))), [], 'lần %s: tệp trong Nhat-ky biến mất' % n)
        self.da_co = co
        for t in sorted(co):
            p = os.path.join(m.nk, t)
            if (t.endswith('.json') and t not in TEP) or t == 'may-chu.dau':
                json.loads(_doc(p))
            elif t.startswith('su-kien-') and t.endswith('.jsonl'):
                self._kiem_nhat_ky(p, True, n)
        self._kiem_nhat_ky(os.path.join(m.ma, 'server.log'), False, n)
        self.assertIsInstance(json.loads(_doc(os.path.join(m.nk, 'may-chu.dau'))), dict, n)
        self.assertEqual(m.cay_ban(), '', 'lần %s: ngay sau giết, cây làm việc của kho mẫu không sạch' % n)

    def mo_day_du(self, n):
        """Mở lại từ nguyên trạng sau lần giết vừa rồi (không làm hỏng lại), chạy tới /api/ping, kiểm đã lấy lại; rồi giết và đối chiếu."""
        m = self.m
        ph = os.path.join(m.nk, 'phuc-hoi.json')
        try:
            truoc = _doc(ph)                      # kết quả của lần mở trước: không được nhận nhầm là của lần này
        except FileNotFoundError:
            truoc = None
        t = m.bat()
        luc = m.luc_bat
        r = m.cho_ping(HAN_SAN_SANG)
        self.assertIsNotNone(r, 'vòng %d: mở lại không trả lời trong %d giây' % (n, HAN_SAN_SANG))
        het = time.monotonic() + 60
        while r.get('phuc_hoi') == 'dang' and time.monotonic() < het:
            time.sleep(0.1)
            r = m.ping()
        self.assertNotEqual(r.get('phuc_hoi'), 'dang')
        for ten in TEP:                           # đã lấy lại đúng bản tốt của chính sổ đó, .bak vẫn là bản tốt
            p = os.path.join(m.nk, ten)
            self.assertEqual(_bam(_doc(p)), self.bam_tot[ten], 'vòng %d: chưa lấy lại %s' % (n, ten))
            self.assertEqual(_bam(_doc(p + '.bak')), self.bam_tot[ten], 'vòng %d: %s.bak sau khi mở lại' % (n, ten))
        b, het = truoc, time.monotonic() + 30
        while b == truoc and time.monotonic() < het:      # chờ chính lần mở này ghi phuc-hoi.json (Codex 2b NÊN SỬA)
            try:
                b = _doc(ph)
            except FileNotFoundError:
                pass
            time.sleep(0.05)
        self.assertNotEqual(b, truoc, 'vòng %d: lần mở này chưa ghi phuc-hoi.json' % n)
        kq = json.loads(b)
        self.assertGreaterEqual(kq.get('luc') or 0, luc, 'vòng %d: phuc-hoi.json không phải của lần mở này' % n)   # giờ của con > giờ bài chạy nó
        self.assertEqual(kq['truoc'], 'khong-sach', n)
        pid = m.con.pid
        self.assertEqual(json.loads(_doc(os.path.join(m.nk, 'may-chu.dau'))).get('pid'), pid, 'vòng %d: dấu chạy không phải của lần mở này' % n)
        try:
            con = os.listdir(m.tam)
        except FileNotFoundError:
            con = []
        cu = [x for x in con if MAU_TAM.match(x) and int(MAU_TAM.match(x).group('pid')) != pid]
        self.assertEqual(cu, [], 'vòng %d: tệp tạm của tiến trình cũ chưa dọn' % n)
        self.assertEqual(m.cay_ban(), '', 'vòng %d: sau phục hồi, cây làm việc của kho mẫu không sạch' % n)
        self.giet_con_song('mở đầy đủ %d' % n)
        self.kiem_sau_giet('mở đầy đủ %d' % n)
        return time.monotonic() - t

    def giet_con_song(self, n):
        """Bài giết đúng tiến trình con khi nó còn sống; con đã tự thoát trước lệnh giết thì bài hỏng ngay (Codex 2b mục 2: vòng không do
        bài giết không được tính, kể cả khi đĩa trông vẫn ổn)."""
        m = self.m
        rc = m.con.poll()
        if rc is not None:
            self.fail('lần %s: server.py tự thoát (mã %s) trước lệnh giết của bài' % (n, rc))
        m.con.kill()
        m.giet()                                                                     # chờ con thoát hẳn

    def test_giet_100_vong_du_lieu_nguyen_ven(self):
        m = self.m
        bat_dau = time.monotonic()
        giet = trung = sot = 0
        mo = []
        for n in range(1, VONG + 1):
            self.lam_hong()
            m.bat()
            pid, luc = m.con.pid, m.luc_bat
            thay = False
            het = time.monotonic() + HAN_SAN_SANG
            hoi = time.monotonic() + 0.5
            while time.monotonic() < het and m.con.poll() is None:
                if self.tam_cua(pid, luc):                                           # quét liên tục: cửa sổ ghi chỉ vài chục mili giây
                    thay = True
                    break
                if time.monotonic() > hoi:                                           # thỉnh thoảng hỏi: Windows chờ trọn hạn khi cổng chưa phục vụ
                    hoi = time.monotonic() + 0.5
                    try:
                        if m.ping(timeout=0.05):
                            break                                                           # đã xong phục hồi mà không thấy tạm: trượt
                    except OSError:
                        pass
            self.giet_con_song(n)                                                    # hỏng ngay nếu con đã tự chết: (a) chỉ đếm khi con còn sống
            giet += 1
            trung += thay
            sot += bool(self.tam_cua(pid, luc))                                      # (b): còn sót sau khi con đã chết
            self.kiem_sau_giet(n)
            if n % 10 == 0:
                mo.append(self.mo_day_du(n))
        giay = time.monotonic() - bat_dau
        r = git_mau(GOC, 'rev-parse', '--short', 'HEAD')
        sua = git_mau(GOC, 'status', '--porcelain', '--untracked-files=no').stdout.strip()
        print('\n  giết server.py thật trên %s%s: %d/%d vòng bài giết tiến trình con còn sống; (a) %d vòng thấy tệp tạm của chính tiến trình đó'
              ' ngay trước lệnh giết; (b) %d vòng còn tạm sót sau giết; %d/%d lần giết nguyên vẹn; %d lần mở đầy đủ (%.1f-%.1f giây); tổng %.0f giây'
              % (r.stdout.strip() or '?', ' (có sửa chưa commit)' if sua else '', giet, VONG, trung, sot, VONG + len(mo), VONG + len(mo), len(mo),
                 min(mo or [0]), max(mo or [0]), giay), file=sys.stderr)
        self.assertEqual(giet, VONG)
        self.assertGreaterEqual(trung, 80)
        self.assertGreaterEqual(sot, 1)
