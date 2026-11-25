# -*- coding: utf-8 -*-
"""Nghiệm thu (a) của phiếu "Host sập": giết server.py thật đúng lúc đang ghi, mở lại thì dữ liệu nguyên vẹn, 100 lần liên tiếp (B22, FR-039,
SC-001; research.md R15).

100 vòng nối tiếp trên một kho mẫu trong thư mục tạm, bản chép mã (test_san_sang.MayChuThat: cổng riêng, APPDATA/HOME tạm, không gọi ra ngoài,
dừng tiến trình theo số tiến trình, không bao giờ theo tên). Trước mỗi lần khởi động, bài làm hỏng một sổ quan trọng lớn mẫu (kinh-nghiem.json,
khoảng 2 MB) bằng cùng byte mỗi vòng; lúc khởi động, bước phục hồi chép bản hỏng sang .hong-* (lần đầu) và thay sổ bằng .bak qua tệp tạm trong
.dang-ghi. Bài quét .dang-ghi liên tục và giết ngay khi thấy tệp tạm của sổ đó. Sau mỗi lần giết: kiểm đĩa (chỉ đọc). Cứ 10 vòng và ở vòng cuối:
để máy chủ chạy tới /api/ping và kiểm sổ đã lấy lại, phuc-hoi.json, tệp tạm cũ đã dọn. _DAU-NAO của kho mẫu là một repo git tạm: sau các vòng,
git status phải sạch (tệp máy chủ sinh ra đều bị .gitignore bỏ qua).
Ngưỡng: >= 80/100 vòng trúng lúc ghi, >= 1 vòng còn tệp tạm sau giết, 100/100 nguyên vẹn. Bỏ qua trong lượt máy chủ tự cập nhật (bất biến 8);
chạy riêng: python van-phong/test_server.py test_giet_may_chu"""
import subprocess

from khung import *  # noqa: F401,F403
from test_san_sang import HAN_SAN_SANG, MayChuThat
from thienkhu import ghi_an_toan as gat

VONG = 100
# sổ quan trọng mẫu bị làm hỏng mỗi vòng (đều trong phuc_hoi.TEP_Q; bước nạp của chúng bỏ qua các khoá lạ của dạng mẫu này)
TEP = ('kinh-nghiem.json', 'quan-ly-hoi-chu.json', 'lay-lai.json', 'drive-chia-se.json', 'an-giang.json', 'goi-ai.json')


def _git(cwd, *a):
    return subprocess.run(['git', '-c', 'user.name=kiem-thu', '-c', 'user.email=kiem-thu@example.invalid', '-c', 'core.autocrlf=false', *a],
                          cwd=cwd, capture_output=True, text=True)


@unittest.skipIf(trong_luot_cap_nhat(), 'lượt tự cập nhật trên máy host: bài giết server.py thật chạy riêng (test_giet_may_chu)')
class GietMayChuThat(unittest.TestCase):
    def setUp(self):
        self.m = MayChuThat()
        self.addCleanup(self.m.giet)
        m = self.m
        self.tot = json.dumps({'v': 1, 'ds': [{'id': 'k%d' % i, 'ban': 'An', 'chu': 'Báo giá ghi rõ đơn vị, mã hàng và hạn %d' % i}
                                              for i in range(36000)]}, ensure_ascii=False, indent=1).encode('utf-8')   # khoảng 3 MB
        self.hong = self.tot[:len(self.tot) // 2]                                                    # cùng byte mỗi vòng
        for t in TEP:
            for ten in (t + '.bak', t):
                with open(os.path.join(m.nk, ten), 'wb') as f:
                    f.write(self.tot)
        viet(os.path.join(m.nk, 'lich.json'), '[]')
        self.git = False
        try:
            if _git(m.dn, 'init', '-q').returncode == 0:
                shutil.copy2(os.path.join(GOC, '.gitignore'), m.dn)
                viet(os.path.join(m.dn, 'GHI-CHU.md'), 'kho mẫu\n')
                _git(m.dn, 'add', '-A')
                self.git = _git(m.dn, 'commit', '-q', '-m', 'mau').returncode == 0
        except OSError:
            pass

    def tam_cua(self, pid=None):
        try:
            ten = os.listdir(self.m.tam)
        except OSError:
            return []
        return [t for t in ten if t.endswith('.dang-ghi.tmp') and (pid is None or '.%d.' % pid in t)]

    def lam_hong(self):
        for ten in TEP:
            with open(os.path.join(self.m.nk, ten), 'wb') as f:
                f.write(self.hong)

    def kiem_dia(self, n):
        """Chỉ đọc, theo đúng luật doc_json: sổ lớn đọc được, hoặc hỏng mà .bak đọc được (lần mở sau lấy về); không bao giờ biến mất."""
        nk = self.m.nk
        for ten in TEP:
            p = os.path.join(nk, ten)
            self.assertTrue(os.path.isfile(p), 'vòng %d: %s biến mất' % (n, ten))
            with open(p, 'rb') as f:
                b = f.read()
            if b != self.hong and ten == TEP[0]:
                self.assertEqual(b, self.tot, 'vòng %d: %s dở mang tên thật' % (n, ten))
            elif b != self.hong:
                json.loads(b)                     # vòng trượt (máy chủ đã chạy tới phục vụ) có thể đã ghi lại sổ này: phải đọc được
            with open(p + '.bak', 'rb') as f:
                self.assertEqual(f.read(), self.tot, 'vòng %d: %s.bak hỏng' % (n, ten))
        for t in os.listdir(nk):
            if t.endswith('.json') and t not in TEP or t == 'may-chu.dau':
                with open(os.path.join(nk, t), 'rb') as f:
                    json.loads(f.read())
            elif t.startswith('su-kien-') and t.endswith('.jsonl'):
                for ln in gat.doc_dong(os.path.join(nk, t))[:-1]:
                    json.loads(ln)

    def mo_day_du(self, n):
        """Để máy chủ chạy tới /api/ping (và xong dọn nền), kiểm đã lấy lại; không giết giữa chừng."""
        m = self.m
        self.lam_hong()
        t = m.bat()
        luc = time.time()
        r = m.cho_ping(HAN_SAN_SANG)
        self.assertIsNotNone(r, 'vòng %d: mở lại không trả lời trong %d giây' % (n, HAN_SAN_SANG))
        het = time.monotonic() + 60
        while r.get('phuc_hoi') == 'dang' and time.monotonic() < het:
            time.sleep(0.1)
            r = m.ping()
        self.assertNotEqual(r.get('phuc_hoi'), 'dang')
        for ten in TEP:       # đã lấy lại; máy chủ đang chạy có thể đã ghi lại sổ của nó sau khi nạp, nên ngoài kinh-nghiem chỉ đòi đọc được
            with open(os.path.join(m.nk, ten), 'rb') as f:
                b = f.read()
            if ten == TEP[0]:
                self.assertEqual(b, self.tot, 'vòng %d: chưa lấy lại %s' % (n, ten))
            else:
                json.loads(b)
        p, kq, het = os.path.join(m.nk, 'phuc-hoi.json'), {}, time.monotonic() + 30
        while (kq.get('luc') or 0) < luc - 2 and time.monotonic() < het:      # phuc-hoi.json của chính lần mở này
            try:
                with open(p, encoding='utf-8') as f:
                    kq = json.load(f)
            except (OSError, ValueError):
                pass
            time.sleep(0.05)
        self.assertGreaterEqual(kq.get('luc') or 0, luc - 2, n)
        self.assertEqual(kq['truoc'], 'khong-sach', n)
        for x in self.tam_cua():
            self.assertGreaterEqual(os.path.getmtime(os.path.join(m.tam, x)), luc - 2, 'vòng %d: tệp tạm cũ chưa dọn: %s' % (n, x))
        m.giet()
        return time.monotonic() - t

    def test_giet_100_vong_du_lieu_nguyen_ven(self):
        m = self.m
        bat_dau = time.monotonic()
        trung = sot = 0
        mo = []
        for n in range(1, VONG + 1):
            self.lam_hong()
            m.bat()
            pid = m.con.pid
            thay = False
            het = time.monotonic() + HAN_SAN_SANG
            hoi = time.monotonic() + 0.5
            while time.monotonic() < het and m.con.poll() is None:
                if any(t.startswith(TEP) for t in self.tam_cua(pid)):              # quét liên tục: cửa sổ ghi chỉ vài chục mili giây
                    thay = True
                    break
                if time.monotonic() > hoi:                                           # thỉnh thoảng hỏi: Windows chờ trọn hạn khi cổng chưa phục vụ
                    hoi = time.monotonic() + 0.5
                    try:
                        if m.ping(timeout=0.05):
                            break                                                           # đã xong phục hồi mà không thấy tạm: trượt
                    except OSError:
                        pass
            m.giet()
            con_sot = bool(self.tam_cua(pid))
            trung += thay or con_sot
            sot += con_sot
            self.kiem_dia(n)
            if n % 10 == 0:
                mo.append(self.mo_day_du(n))
        giay = time.monotonic() - bat_dau
        print('\n  giết server.py thật: %d/%d vòng trúng lúc ghi, %d vòng còn tạm sót, 100/100 nguyên vẹn; %d lần mở đầy đủ (%.1f-%.1f giây);'
              ' tổng %.0f giây' % (trung, VONG, sot, len(mo), min(mo), max(mo), giay), file=sys.stderr)
        self.assertGreaterEqual(trung, 80)
        self.assertGreaterEqual(sot, 1)
        if self.git:
            r = _git(m.dn, 'status', '--porcelain', '--untracked-files=all')
            self.assertEqual(r.stdout.strip(), '', 'cây làm việc của kho mẫu không sạch')
        else:
            print('  (máy không có git: bỏ phần kiểm cây làm việc sạch)', file=sys.stderr)
