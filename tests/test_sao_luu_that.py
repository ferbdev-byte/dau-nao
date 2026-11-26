# -*- coding: utf-8 -*-
"""Sao lưu với rclone THẬT trên dữ liệu mẫu không nhạy cảm (tự sinh trong thư mục tạm, không đụng kho thật, không ra mạng).

"Google Drive" ở đây là một thư mục: remote saoluu kiểu alias trỏ vào nó, remote saoluu-ma kiểu crypt bọc saoluu:BaoLong-MaHoa, đúng như
cong-cu/khoa-sao-luu.py tạo trên máy host. Mọi lệnh rclone chạy với RCLONE_CONFIG là một tệp cấu hình tạm: không bao giờ đọc hay ghi cấu
hình rclone của máy. Kiểm:
- phạm vi chép: đúng những gì cần để phục hồi; bí mật (kể cả tên có dấu, chữ hoa, tên thư mục), thứ dựng lại được và tệp tạm không ra đâu;
- dữ liệu trên "Drive" toàn là bản mã hoá: không tên, không nội dung nào đọc được; thử khôi phục và kiểm toàn bộ (cryptcheck) đạt;
- bản cũ trong Kho-cu giải mã được và đúng mã băm SHA-256 của bản trước khi sửa;
- một máy khác chỉ có khoá (cong-cu/khoa-sao-luu.py kiem): giải mã, so SHA-256, khôi phục toàn bộ; khoá sai thì không đạt;
- diễn tập phục hồi Host: kho dựng lại từ bản sao lưu đọc được như kho gốc (hộp thư một bàn, sổ mục lục kể cả việc người điều hành tự xếp);
- không lệnh nào xoá gì hay chạm bản rõ trên Drive; kho nguồn không đổi.
Không có rclone thì bỏ qua (máy chạy CI không cài). Chạy riêng: python van-phong/test_server.py test_sao_luu_that"""
import csv
import glob
import hashlib
import re
import shutil
import subprocess
import tempfile

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)
from thienkhu.phong import thu_kho  # noqa: E402
from thienkhu.phong.thu_kho import ThuKho  # noqa: E402


def tim_rclone():
    p = shutil.which('rclone')
    if p:
        return p
    g = glob.glob(os.path.join(os.path.expanduser('~'), 'AppData', 'Local', 'Microsoft', 'WinGet', 'Packages', 'Rclone.Rclone*', '*', 'rclone.exe'))
    return g[0] if g else None


RC = tim_rclone()
KHOA = '7K2Q-M9XH-4TRE-W8NB-C3PD-J6VA-0FGY-5SZE'           # khoá mẫu của kiểm thử, đúng dạng khoa-sao-luu.py sinh ra
KHOA_SAI = '7K2Q-M9XH-4TRE-W8NB-C3PD-J6VA-0FGY-5SZF'
CONG_CU = os.path.join(GOC, 'cong-cu', 'khoa-sao-luu.py')
DOI_CHIEU = os.path.join(GOC, 'cong-cu', 'doi-chieu-khoi-phuc.py')
DAU = 'MAU-NOI-DUNG-'                                       # mọi tệp mẫu có chuỗi này: bản mã hoá không được chứa nó

# Phân loại của docs/PHUC-HOI-HOST.md, mỗi loại vài tệp đúng chỗ như trên máy host
NGHIEP_VU = ('Nhan-vien/An/Hop dong 01.docx', 'Nhan-vien/An/Ke-toan/so-quy-11.xlsx', 'Nhan-vien/An/Gui-len/Báo giá thép.pdf',
             'Nhan-vien/An/_hop-thu/viec-moi/20261120-090000-aaaa.md', 'Nhan-vien/An/_hop-thu/ngan-hang/2026-11/gd1.json',
             'Nhan-vien/An/_hop-thu/trang-thai/claude-1.json', 'Nhan-vien/An/_ky-nang/bao-gia/SKILL.md', 'Nhan-vien/An/Hop dong [02] {b}.docx',
             'Chung/Kien-thuc/quy-trinh.md', 'Chung/Claude/vai/thu-ky/VAI.md', 'Chung/Claude/ky-nang/so-quy/SKILL.md', 'Chung/Claude/trang-thai.json',
             'Chung/Claude/CLAUDE.md', 'Chung/Claude/tram.py', 'Luu-tru/_Drive/Cong ty/HĐ mua bán phế liệu.docx', 'Luu-tru/_Ke-toan/An/so.xlsx',
             'Luu-tru/_Drive-ban/ocr-nho/ab/' + 'ab' + '0' * 62 + '-3-0a1b2c3d.json',       # chữ nhớ OCR của tài liệu thường: được chép
             'DIEU-LE.md', 'SO-TAY.md', '_MausBot/CLAUDE.md', '_DAU-NAO/Nhat-ky/su-kien-2026-11.jsonl', '_DAU-NAO/Nhat-ky/ke-hoach/kh1.json',
             '_DAU-NAO/Nhat-ky/quyet-dinh.jsonl', '_DAU-NAO/Nhat-ky/an-giang.json', '_DAU-NAO/Bao-cao/Bao-cao-2026-11-20.md', '_DAU-NAO/cau-hinh.json',
             '_DAU-NAO/doi-hinh.md', '.claude/settings.json', 'Nhan-vien/An/.claude/settings.json')     # settings.json: hàng rào quyền của Claude trong kho
CHI_O_NGOAI = ('Luu-tru/Mat/hop-dong-rieng.pdf', 'Nhan-vien/An/_hop-thu/tai-khoan/0001.json', 'Nhan-vien/An/_hop-thu/mat-khau/0001.json')
TAI_TAO = ('Chung/Claude/tram/Tram.exe', 'Chung/Claude/tram/phien-ban.json', 'Chung/Claude/cong-cu/rclone.exe', 'Chung/Claude/cong-cu/rclone.json',
           'Nhan-vien/An/_hop-thu/cap-nhat/Tram.exe', '_DAU-NAO/van-phong/server.py', '_DAU-NAO/app/ocr-vi/x.py', '_DAU-NAO/.git/HEAD',
           '_DAU-NAO/Nhat-ky/muc-luc.db', '_DAU-NAO/Nhat-ky/muc-luc.db-ocr', '_DAU-NAO/Nhat-ky/muc-luc.db-ocr-hong-20261123-000000',  # ngăn kín chữ OCR
           'Nhan-vien/An/.claude/settings.local.json', 'Nhan-vien/An/.claude/skills/bao-gia/SKILL.md',
           '.claude/skills/so-quy/SKILL.md')
BI_MAT = ('Nhan-vien/An/Mật Khẩu/gmail.txt', 'Nhan-vien/An/MẬT-KHẨU ngân hàng.txt', 'Nhan-vien/An/mat_khau.txt', 'Nhan-vien/An/TOKEN.TXT',
          'Nhan-vien/An/Cookies.json', 'Nhan-vien/An/sepay.KHOA', 'Nhan-vien/An/Private Key.pem', 'Chung/rclone.conf', 'Chung/id_ed25519',
          'Luu-tru/_Drive/x/API-KEY.txt', '_DAU-NAO/Nhat-ky/cookie-cu.json', 'Nhan-vien/An/google-oauth.json')
TAM = ('Nhan-vien/An/~$Hop dong 01.docx', 'Nhan-vien/An/x.partial', 'Nhan-vien/An/.stversions/a~20261120.docx', 'Chung/.stfolder/dau',
       '_DAU-NAO/Cho-xoa/a.txt', '_DAU-NAO/Cho-xoa/wt/.claude/settings.json')
HE_THONG = ('_DAU-NAO/Nhat-ky/kiem-sao-luu.txt', '_DAU-NAO/Nhat-ky/kiem-sao-luu.sha256', '_DAU-NAO/Nhat-ky/muc-luc-anh.db',
            '_DAU-NAO/Nhat-ky/sao-luu.json')      # phòng tự ghi mỗi lượt: có trong bản sao lưu


def bam(p):
    with open(p, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


@unittest.skipUnless(RC, 'máy này không có rclone')
@unittest.skipIf(trong_luot_cap_nhat(), LY_DO_CAP_NHAT)
class SaoLuuThat(unittest.TestCase):
    def setUp(self):
        self.goc = tempfile.mkdtemp(dir=TMP)
        self.kho, self.drive = os.path.join(self.goc, 'Kho'), os.path.join(self.goc, 'Drive')
        self.conf = os.path.join(self.goc, 'rclone.conf')
        self.env = dict(os.environ, RCLONE_CONFIG=self.conf)
        os.makedirs(self.drive)
        self.lenh = []
        self.viet_conf(True)
        self.st = {'bao': [], 'nhan': []}
        for i, p in enumerate(NGHIEP_VU + CHI_O_NGOAI + TAI_TAO + BI_MAT + TAM):
            if p.endswith('.claude/settings.json'):                          # hàng rào quyền đúng dạng: chỉ luật quyền
                chu = json.dumps({'permissions': {'deny': ['Bash', 'Read(//c/Kho/Luu-tru/Mat/**)', 'Edit(%s%d)' % (DAU, i)]}})
            else:
                chu = '%s%d %s\nnội dung mẫu, không nhạy cảm\n' % (DAU, i, p)
            viet(os.path.join(self.kho, *p.split('/')), chu)
        db = os.path.join(self.kho, '_DAU-NAO', 'Nhat-ky', 'muc-luc.db')
        os.remove(db)
        c = tai_lieu.mo(db)
        c.execute("INSERT INTO tl(duong, ten, thu_muc, chu, khu, mtime, size, loai, gan, sua) VALUES ('Luu-tru/_Drive/Cong ty/HĐ mua bán phế liệu.docx', "
                  "'HĐ mua bán phế liệu.docx', 'Luu-tru/_Drive/Cong ty', '', 'chung', 1, 1, 'Hợp đồng', 1, 1)")        # người điều hành tự xếp: không dựng lại được
        c.commit()
        c.close()
        cu = time.time() - 3600
        for r, _ds, fs in os.walk(self.kho):
            for f in fs:
                os.utime(os.path.join(r, f), (cu, cu))

    def viet_conf(self, co_ma):
        with open(self.conf, 'w', encoding='utf-8') as f:
            f.write('[saoluu]\ntype = alias\nremote = %s\n' % self.drive)
            if co_ma:
                f.write('\n[saoluu-ma]\ntype = crypt\nremote = saoluu:BaoLong-MaHoa\nfilename_encryption = standard\ndirectory_name_encryption = true\n'
                        'password = %s\n' % self.che(KHOA))

    def che(self, khoa):
        return subprocess.run([RC, 'obscure', '-'], input=khoa.encode(), stdout=subprocess.PIPE, check=True, env=self.env).stdout.decode().strip()

    # rclone thật, cấu hình tạm; ghi lại mọi lệnh để kiểm
    def chay(self, lenh, het_gio):
        self.lenh.append(list(lenh))
        return subprocess.run(lenh, env=self.env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=het_gio).returncode

    def chay_chep(self, lenh, het_gio, khi_chay=None):
        self.lenh.append(list(lenh))
        p = subprocess.Popen(lenh, env=self.env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if khi_chay:
            khi_chay(p.pid)
        return p.wait(het_gio)

    def chay_ra(self, lenh, het_gio):
        self.lenh.append(list(lenh))
        p = subprocess.run(lenh, env=self.env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=het_gio)
        return p.returncode, p.stdout

    def ds_remote(self):
        ra = subprocess.run([RC, 'listremotes', '--long'], env=self.env, stdout=subprocess.PIPE).stdout.decode()
        return {a.strip(): b.strip() for a, _, b in (x.partition(':') for x in ra.splitlines()) if b}

    def tao(self, ext=None):
        self.tk = ThuKho(self.kho, dich=lambda: (RC, True, ext), nhat_ky=os.path.join(self.goc, 'rclone', 'backup.log'), remote='saoluu',
                         bo_qua=srv.BK_LOC, bo_qua_cloud=srv.BK_LOC_CLOUD, chay=self.chay, chay_chep=self.chay_chep, chay_ra=self.chay_ra,
                         bao=lambda loai, chu: self.st['bao'].append(chu), nhan=lambda chu: self.st['nhan'].append(chu), bao_loi=lambda: None,
                         so=os.path.join(self.kho, '_DAU-NAO', 'Nhat-ky', 'sao-luu.json'), noi_thu=os.path.join(self.kho, '_DAU-NAO', 'Cho-xoa', 'thu-khoi-phuc'),
                         remote_ma='saoluu-ma', ds_remote=self.ds_remote, nhay_cam=srv.sensitive, he_thong=srv.SENS_HE_THONG,
                         truoc=lambda: 'đã chụp sổ mục lục (%d tài liệu)' % tai_lieu.chup(os.path.join(self.kho, '_DAU-NAO', 'Nhat-ky', 'muc-luc.db')),
                         ten_cong_ty='Công ty thử')
        self.tk.so['noi_kiem'] = {'luc': time.time(), 'dat': True, 'loai': '', 'ban_ro': []}
        return self.tk

    def cho(self, n):
        for _ in range(1500):
            if len(self.st['bao']) >= n and not self.tk.khoa.locked():
                return self.st['bao'][n - 1]
            time.sleep(0.02)
        self.fail('phòng Sao Lưu không làm xong: %s' % self.st['bao'])

    def ds(self, goc):
        ra = {}
        for r, _ds, fs in os.walk(goc):
            for f in fs:
                p = os.path.join(r, f)
                ra[os.path.relpath(p, goc).replace(os.sep, '/')] = bam(p)
        return ra

    def kiem_khoa(self, khoa, *them):
        return subprocess.run([sys.executable, '-I', CONG_CU, 'kiem', '--goc', self.drive, '--khoa-stdin'] + list(them), input=(khoa + '\n').encode(),
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONIOENCODING='utf-8'), timeout=600)

    def test_pham_vi_chep_va_bi_mat(self):
        tk = self.tao()
        for key, mong in (('cloud', set(NGHIEP_VU)), ('ngoai', set(NGHIEP_VU + CHI_O_NGOAI))):
            loc = tk._viet_loc(key, tk._luat_bi_mat() + (tk.loc_cloud if key == 'cloud' else tk.loc))
            ra = subprocess.run([RC, 'lsf', '-R', '--files-only', self.kho, '--ignore-case', '--filter-from', loc], env=self.env,
                                stdout=subprocess.PIPE, check=True).stdout.decode('utf-8').splitlines()
            self.assertEqual(set(ra), mong, key)          # đúng những gì cần để phục hồi; không bí mật, không thứ dựng lại được, không tệp tạm

    def test_ma_hoa_khoi_phuc_ban_cu_va_may_khac(self):
        tk = self.tao()
        truoc = self.ds(self.kho)
        self.assertIn('Google Drive', tk.sao_luu()['msg'])
        self.assertIn('Google Drive xong', self.cho(1))
        lan = tk.so['lan'][-1]
        self.assertTrue(lan['dat'])
        self.assertEqual(lan['giu_lai'], len(BI_MAT))              # tệp và thư mục tên giống bí mật, giữ lại theo đúng đường dẫn
        self.assertEqual(lan['truoc'], 'đã chụp sổ mục lục (1 tài liệu)')     # chụp sổ mục lục trước khi chép
        # trên "Drive" chỉ có bản mã hoá: một thư mục BaoLong-MaHoa, không tên nào và không nội dung nào đọc được
        self.assertEqual(os.listdir(self.drive), ['BaoLong-MaHoa'])
        ten_ro = {x.lower() for p in NGHIEP_VU for x in p.split('/') if len(x) > 3} | {'kho', 'kho-cu'}
        for r, ds, fs in os.walk(self.drive):
            for x in ds + fs:
                self.assertNotIn(x.lower(), ten_ro)
            for f in fs:
                p = os.path.abspath(os.path.join(r, f))
                with open('\\\\?\\' + p if os.name == 'nt' else p, 'rb') as g:        # tên mã hoá dài: đường dẫn Windows quá 260 ký tự
                    self.assertNotIn(DAU.encode(), g.read())
        # thử khôi phục: hai tệp mẫu đúng SHA-256, kiểm toàn bộ bằng cryptcheck, số tệp mã hoá bằng số tệp giải mã được
        self.assertIn('Đang thử khôi phục', tk.thu_khoi_phuc()['msg'])
        chu = self.cho(2)
        thu = tk.so['thu'][-1]
        self.assertTrue(thu['dat'], chu)
        self.assertEqual([t['khop'] for t in thu['tep']], [True, True])
        self.assertEqual(thu['toan_bo']['khop'], len(NGHIEP_VU) + len(HE_THONG) - 1)     # mọi tệp trong phạm vi, trừ sổ sao lưu (ghi sau khi chép)
        self.assertEqual((thu['toan_bo']['lech'], thu['toan_bo']['thieu']), (0, 0))
        self.assertEqual(thu['dem'][0], thu['dem'][1])
        # sửa một hồ sơ rồi chép lượt nữa: bản cũ vào Kho-cu, vẫn mã hoá, giải mã ra đúng mã băm của bản trước
        hd = os.path.join(self.kho, 'Nhan-vien', 'An', 'Hop dong 01.docx')
        cu_sha = bam(hd)
        viet(hd, DAU + ' bản sửa lần hai\n')
        time.sleep(1.1)
        tk.sao_luu()
        self.assertIn('Google Drive xong', self.cho(3))
        env = dict(self.env, RCLONE_CONFIG_MAYKHAC_TYPE='crypt', RCLONE_CONFIG_MAYKHAC_REMOTE=os.path.join(self.drive, 'BaoLong-MaHoa'),
                   RCLONE_CONFIG_MAYKHAC_PASSWORD=self.che(KHOA), RCLONE_CONFIG=os.path.join(self.goc, 'khong-co.conf'))   # máy khác: chỉ có khoá
        cu_dir = tk.so['lan'][-1]['cu'].split(':', 1)[1]
        ve = os.path.join(self.goc, 'ban-cu.docx')
        subprocess.run([RC, 'copyto', 'maykhac:%s/Nhan-vien/An/Hop dong 01.docx' % cu_dir, ve], env=env, check=True, stderr=subprocess.DEVNULL)
        self.assertEqual(bam(ve), cu_sha)
        ve2 = os.path.join(self.goc, 'ban-moi.docx')
        subprocess.run([RC, 'copyto', 'maykhac:Kho/Nhan-vien/An/Hop dong 01.docx', ve2], env=env, check=True, stderr=subprocess.DEVNULL)
        self.assertEqual(bam(ve2), bam(hd))
        # máy khác bằng cong-cu/khoa-sao-luu.py kiem: khoá đúng thì đạt và khôi phục toàn bộ; khoá sai thì không
        p = self.kiem_khoa(KHOA.lower().replace('-', ''))           # gõ chữ thường, thiếu gạch vẫn nhận
        self.assertEqual(p.returncode, 0, p.stdout.decode('utf-8', 'replace'))
        self.assertIn('ĐẠT: khoá đúng', p.stdout.decode('utf-8'))
        p = self.kiem_khoa(KHOA_SAI)
        self.assertEqual(p.returncode, 2, p.stdout.decode('utf-8', 'replace'))
        self.assertIn('KHÔNG ĐẠT', p.stdout.decode('utf-8'))
        self.assertNotIn(KHOA_SAI, p.stdout.decode('utf-8'))       # không in khoá ra
        # không lệnh nào xoá gì, không lệnh nào chạm bản rõ trên Drive; kho nguồn không đổi ngoài tệp phòng tự ghi và tệp vừa sửa
        for g in self.lenh:
            self.assertIn(g[1], thu_kho.LENH_DUOC, g)
            self.assertFalse(any(str(x).startswith('saoluu:Kho') for x in g), g)
        sau = self.ds(self.kho)
        doi = {p for p in set(truoc) | set(sau) if truoc.get(p) != sau.get(p)}
        self.assertEqual(doi - set(HE_THONG) - {'Nhan-vien/An/Hop dong 01.docx', HE_THONG[-1] + '.bak'}   # .bak của sổ sao lưu: ghi an toàn (B22)
                         - {p for p in doi if p.startswith('_DAU-NAO/Cho-xoa/thu-khoi-phuc/')}, set())

    def test_dien_tap_phuc_hoi_host(self):
        nguon = os.path.join(GOC, 'tests', 'mau-hop-thu', '_hop-thu')
        shutil.copytree(nguon, os.path.join(self.kho, 'Nhan-vien', 'NhanvienD', '_hop-thu'))
        tk = self.tao()
        tk.sao_luu()
        self.assertIn('Google Drive xong', self.cho(1))
        time.sleep(2.2)        # tệp kiểm tra ghi giờ tròn tới giây: lượt hai phải ghi nó sau lúc lượt một bắt đầu hơn một giây (_mau_lan_sau)
        tk.sao_luu()                                         # lượt hai: sổ trong bản sao lưu chỉ biết lượt một (sổ nằm trong chính bản sao lưu)
        self.assertIn('Google Drive xong', self.cho(2))
        # mất máy host: dựng lại kho trên máy mới chỉ từ bản sao lưu và khoá
        moi = os.path.join(self.goc, 'May-moi', 'Kho')
        p = self.kiem_khoa(KHOA, '--khoi-phuc', moi)
        self.assertEqual(p.returncode, 0, p.stdout.decode('utf-8', 'replace'))
        self.assertIn('ĐẠT: đã khôi phục', p.stdout.decode('utf-8'))
        goc_ds, moi_ds = self.ds(self.kho), self.ds(moi)
        for rel, h in moi_ds.items():
            if rel != HE_THONG[-1]:                                                       # sổ sao lưu ghi lượt hai sau khi đã chép: bản trong sao lưu cũ hơn
                self.assertEqual(goc_ds.get(rel), h, rel)                                 # từng tệp khôi phục đúng mã băm SHA-256 của bản gốc
        for rel in NGHIEP_VU + HE_THONG[:3]:
            self.assertIn(rel, moi_ds)
        for rel in BI_MAT + TAI_TAO + TAM + CHI_O_NGOAI:
            self.assertNotIn(rel, moi_ds)                                                 # bí mật, thứ dựng lại được, tệp tạm không có trong bản sao lưu
        # kho dựng lại đọc được như kho gốc: hộp thư của một bàn, sổ mục lục kể cả việc người điều hành tự xếp
        now = time.time()
        a, b = hop_thu.doc(self.kho, 'NhanvienD', now), hop_thu.doc(moi, 'NhanvienD', now)
        self.assertEqual(json.dumps(a, sort_keys=True, default=str), json.dumps(b, sort_keys=True, default=str))
        self.assertTrue(b['tasks'])
        c = tai_lieu.mo(os.path.join(moi, '_DAU-NAO', 'Nhat-ky', 'muc-luc.db'))             # sổ đang mở không được chép: dựng lại từ bản chụp
        self.assertEqual(c.execute('SELECT loai, sua FROM tl').fetchall(), [('Hợp đồng', 1)])
        c.close()
        self.assertFalse(os.path.exists(os.path.join(moi, 'Nhan-vien', 'NhanvienD', '_hop-thu', 'tai-khoan')))   # tài khoản Bàn Việc: cấp lại (docs/PHUC-HOI-HOST.md)
        # máy host mới đã nối lại Drive (chỉ có remote gốc): nhập khoá đã cất; khoá sai thì không tạo gì, khoá đúng thì máy chủ dùng tiếp bản cũ
        moi_conf = os.path.join(self.goc, 'May-moi', 'rclone.conf')
        with open(moi_conf, 'w', encoding='utf-8') as f:
            f.write('[saoluu]\ntype = alias\nremote = %s\n' % self.drive)
        env = dict(os.environ, PYTHONIOENCODING='utf-8', APPDATA=os.path.join(self.goc, 'appdata'), LOCALAPPDATA=os.path.join(self.goc, 'localappdata'))

        def nhap(khoa):
            return subprocess.run([sys.executable, '-I', CONG_CU, 'nhap', '--config', moi_conf, '--khoa-stdin'], input=(khoa + '\n').encode(),
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, timeout=300)
        p = nhap(KHOA_SAI)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn('KHÔNG tạo gì', p.stdout.decode('utf-8'))
        self.conf, self.env = moi_conf, dict(self.env, RCLONE_CONFIG=moi_conf)
        self.assertNotIn('saoluu-ma', self.ds_remote())
        p = nhap(KHOA)
        self.assertEqual(p.returncode, 0, p.stdout.decode('utf-8', 'replace'))
        self.assertEqual(self.ds_remote().get('saoluu-ma'), 'crypt')
        # máy chủ của máy mới: phòng Sao Lưu đọc sổ khôi phục từ bản sao lưu (chậm một lượt so với Drive)
        self.kho, n = moi, len(self.st['bao'])
        tk2 = self.tao()
        self.assertEqual(len(tk2.so['lan']), 1)
        tk2.thu_khoi_phuc()
        self.cho(n + 1)
        thu = tk2.so['thu'][-1]
        self.assertTrue(thu['dat'], thu)                                                  # máy mới mở đúng bản sao lưu cũ bằng khoá đã cất
        self.assertIn('lượt sau lượt sổ ghi', thu['tep'][0]['ghi'])                       # tệp kiểm tra của lượt hai: so với mã băm đi cùng nó
        viet(os.path.join(self.drive, 'BaoLong-MaHoa', 'la.bin'), 'x')                    # đích có tệp lạ: không còn đạt
        tk2.thu_khoi_phuc()
        self.cho(n + 2)
        self.assertFalse(tk2.so['thu'][-1]['dat'])

    def test_tao_khong_de_len_ban_dang_co_khoi_phuc_khong_vao_kho(self):
        self.tao().sao_luu()
        self.assertIn('Google Drive xong', self.cho(1))
        # máy host dựng lại, đã nối lại Drive, lỡ chạy tao thay vì nhap: Drive đã có bản mã hoá nên không sinh khoá mới, không tạo gì
        self.viet_conf(False)
        env = dict(os.environ, PYTHONIOENCODING='utf-8', APPDATA=os.path.join(self.goc, 'appdata'), LOCALAPPDATA=os.path.join(self.goc, 'localappdata'))
        p = subprocess.run([sys.executable, '-I', CONG_CU, 'tao', '--config', self.conf, '--khoa-stdin'], input=b'', stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, env=env, timeout=120)
        ra = p.stdout.decode('utf-8', 'replace')
        self.assertNotEqual(p.returncode, 0, ra)
        self.assertIn('KHÔNG tạo gì: Drive đã có bản sao lưu mã hoá', ra)
        self.assertIsNone(re.search(r'\b[0-9A-Z]{4}(?:-[0-9A-Z]{4}){7}\b', ra))                 # không sinh, không in khoá nào
        self.assertNotIn('saoluu-ma', self.ds_remote())
        # khôi phục chỉ ra thư mục ngoài kho: trong thư mục Syncthing hay trong kho đang chạy thì từ chối trước khi hỏi khoá
        os.makedirs(os.path.join(self.kho, 'Nhan-vien', 'An', '.stfolder'))
        for dich in (os.path.join(self.kho, 'Nhan-vien', 'An', 'khoi-phuc'), os.path.join(self.kho, 'Luu-tru', 'khoi-phuc')):
            p = self.kiem_khoa(KHOA, '--khoi-phuc', dich)
            self.assertNotEqual(p.returncode, 0)
            self.assertIn('Khôi phục ra một thư mục ngoài kho', p.stdout.decode('utf-8', 'replace'))
            self.assertFalse(os.path.exists(dich))
        p = self.kiem_khoa(KHOA, '--khoi-phuc', os.path.join(self.goc, 'KhoiPhuc'))
        self.assertEqual(p.returncode, 0, p.stdout.decode('utf-8', 'replace'))

    def test_tao_khoa_bang_cong_cu(self):
        self.viet_conf(False)
        env = dict(os.environ, PYTHONIOENCODING='utf-8', APPDATA=os.path.join(self.goc, 'appdata'), LOCALAPPDATA=os.path.join(self.goc, 'localappdata'))

        def tao(go):
            p = subprocess.Popen([sys.executable, '-I', CONG_CU, 'tao', '--config', self.conf, '--khoa-stdin'], stdin=subprocess.PIPE,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
            ra, khoa = [], None
            while True:
                dong = p.stdout.readline().decode('utf-8', 'replace')
                if not dong:
                    break
                ra.append(dong)
                m = re.search(r'\b([0-9A-Z]{4}(?:-[0-9A-Z]{4}){7})\b', dong)
                if m and not khoa:
                    khoa = m.group(1)
                    p.stdin.write(((go(khoa) + '\n') * 3).encode())
                    p.stdin.flush()
            p.wait(120)
            p.stdin.close()
            p.stdout.close()
            return p.returncode, khoa, ''.join(ra)
        ma, khoa, ra = tao(lambda k: 'SAI-' + k[5:])                                    # gõ lại sai ba lần: không tạo gì
        self.assertNotEqual(ma, 0, ra)
        self.assertNotIn('saoluu-ma', self.ds_remote())
        ma, khoa, ra = tao(lambda k: k.lower())
        self.assertEqual(ma, 0, ra)
        self.assertEqual(self.ds_remote().get('saoluu-ma'), 'crypt')
        with open(self.conf, encoding='utf-8') as f:
            self.assertNotIn(khoa, f.read())                                            # cấu hình chỉ giữ dạng che của khoá
        ma, _k, ra = tao(lambda k: k)
        self.assertNotEqual(ma, 0)
        self.assertIn('Không tạo khoá mới đè lên', ra)                                   # đã có khoá thì không bao giờ tạo đè
        tk = self.tao()                                                                 # máy chủ chép qua remote vừa tạo, máy khác mở bằng khoá đã chép
        tk.sao_luu()
        self.assertIn('Google Drive xong', self.cho(1))
        p = self.kiem_khoa(khoa)
        self.assertEqual(p.returncode, 0, p.stdout.decode('utf-8', 'replace'))
        p = subprocess.run([sys.executable, '-I', CONG_CU, 'tao'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn('chỉ chạy trong một cửa sổ cmd do người điều hành tự mở', p.stdout.decode('utf-8'))   # không chạy qua trợ lý hay đường ống

    def doi_chieu(self, *them):
        return subprocess.run([sys.executable, '-I', DOI_CHIEU] + list(them), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              env=dict(os.environ, PYTHONIOENCODING='utf-8'), timeout=300)

    def bang(self, duong):
        with open(duong, encoding='utf-8-sig', newline='') as f:
            return list(csv.DictReader(f))

    def test_dien_tap_mat_ca_host_va_may_nhan_su(self):
        """Máy host và máy nhân sự của bàn An mất cùng lúc: chỉ còn bản mã hoá trên Drive và khoá trên giấy. Tài liệu đã sao lưu của bàn An và
        của Chung về đủ, đúng SHA-256, trên một máy khác, không cần máy nhân sự nào. Bản khôi phục nằm cách ly: khôi phục thẳng vào thư mục
        đồng bộ hay vào kho bị từ chối; người điều hành đối chiếu (chỉ đọc) rồi mới tự đưa bàn đã duyệt vào thư mục đồng bộ."""
        an = os.path.join(self.kho, 'Nhan-vien', 'An')
        may_nv = os.path.join(self.goc, 'May-nhan-su-An', 'ThienKhu')      # máy nhân sự: bản đồng bộ hai chiều của Nhan-vien\An
        shutil.copytree(an, may_nv)
        os.makedirs(os.path.join(may_nv, '.stfolder'))
        tk = self.tao()
        tk.sao_luu()
        self.assertIn('Google Drive xong', self.cho(1))
        tai_lieu = {rel: h for rel, h in self.ds(self.kho).items() if rel in NGHIEP_VU and rel.split('/')[0] in ('Nhan-vien', 'Chung')}
        self.assertEqual(len(tai_lieu), 15)                                 # 9 tệp của bàn An (kể cả hàng rào quyền), 6 tệp của Chung
        sau = 'Bao gia sau luot cuoi.docx'                                  # tạo trên máy nhân sự sau lượt sao lưu cuối, đồng bộ về host
        for g in (may_nv, an):
            viet(os.path.join(g, sau), DAU + ' tạo sau lượt sao lưu cuối\n')
        # mất cả hai máy: không còn bản rõ nào của kho hay của thư mục bàn An
        shutil.rmtree(self.kho)
        shutil.rmtree(os.path.dirname(may_nv))
        self.assertFalse(os.path.exists(self.kho) or os.path.exists(may_nv))
        # máy host mới: kho mới, thư mục bàn An đã khai lại trong Syncthing (chỉ có .stfolder), chưa ghép máy nhân sự mới
        moi = os.path.join(self.goc, 'May-moi', 'Kho')
        an_moi = os.path.join(moi, 'Nhan-vien', 'An')
        os.makedirs(os.path.join(an_moi, '.stfolder'))
        os.makedirs(os.path.join(moi, '_DAU-NAO'))
        p = self.kiem_khoa(KHOA, '--khoi-phuc', an_moi)                     # thẳng vào thư mục đồng bộ: từ chối
        self.assertNotEqual(p.returncode, 0)
        for dich in (os.path.join(an_moi, 'KhoiPhuc'), os.path.join(moi, 'Chung'), os.path.join(moi, 'KhoiPhuc')):
            p = self.kiem_khoa(KHOA, '--khoi-phuc', dich)
            self.assertNotEqual(p.returncode, 0)
            self.assertIn('Khôi phục ra một thư mục ngoài kho', p.stdout.decode('utf-8', 'replace'))
            self.assertFalse(os.path.exists(dich))
        self.assertEqual(os.listdir(an_moi), ['.stfolder'])
        # khôi phục cách ly, chỉ từ Drive và khoá
        cach_ly = os.path.join(self.goc, 'May-moi', 'KhoiPhuc')
        p = self.kiem_khoa(KHOA, '--khoi-phuc', cach_ly)
        ra = p.stdout.decode('utf-8', 'replace')
        self.assertEqual(p.returncode, 0, ra)
        self.assertIn('ĐẠT: đã khôi phục', ra)
        ve = self.ds(cach_ly)
        for rel, h in tai_lieu.items():
            self.assertEqual(ve.get(rel), h, rel)                           # đủ, đúng SHA-256 của bản trước khi mất
        self.assertNotIn('Nhan-vien/An/' + sau, ve)                         # tạo sau lượt cuối: mất cùng hai máy
        self.assertFalse([r for r, ds, _fs in os.walk(cach_ly) if '.stfolder' in ds])     # bản khôi phục không phải thư mục đồng bộ nào
        self.assertEqual(os.listdir(an_moi), ['.stfolder'])                 # thư mục đồng bộ của bàn An chưa nhận gì
        # đối chiếu: chỉ đọc hai bên, bảng ghi ra ngoài kho và ngoài bản khôi phục
        truoc = (self.ds(cach_ly), self.ds(moi))
        b1 = os.path.join(self.goc, 'May-moi', 'doi-chieu-1.csv')
        p = self.doi_chieu(cach_ly, '--kho', moi, '--ra', b1)
        ra = p.stdout.decode('utf-8', 'replace')
        self.assertEqual(p.returncode, 0, ra)
        self.assertEqual((self.ds(cach_ly), self.ds(moi)), truoc)
        self.assertRegex(ra, r'Nhan-vien/An +9 .*thư mục Syncthing: chép vào là ra máy nhân viên')
        dong = [d for d in self.bang(b1) if d['khu'] == 'Nhan-vien/An']
        self.assertEqual({d['trang_thai'] for d in dong}, {'chua-co'})
        self.assertEqual({d['tep']: d['sha256_khoi_phuc'] for d in dong}, {k: v for k, v in tai_lieu.items() if k.startswith('Nhan-vien/An/')})
        for xau in (os.path.join(moi, 'bang.csv'), os.path.join(cach_ly, 'bang.csv'), os.path.join(an_moi, 'bang.csv'), b1):
            p = self.doi_chieu(cach_ly, '--kho', moi, '--ra', xau)
            self.assertNotEqual(p.returncode, 0, xau)                       # không ghi vào kho, bản khôi phục, thư mục đồng bộ; không ghi đè
        self.assertEqual((self.ds(cach_ly), self.ds(moi)), truoc)
        self.assertNotEqual(self.doi_chieu(an_moi, '--kho', moi).returncode, 0)          # bản khôi phục nằm trong kho thì không nhận
        # người điều hành duyệt bàn An: tự chép vào thư mục đồng bộ của bàn, đối chiếu lại thì mọi tệp trùng
        shutil.copytree(os.path.join(cach_ly, 'Nhan-vien', 'An'), an_moi, dirs_exist_ok=True)
        b2 = os.path.join(self.goc, 'May-moi', 'doi-chieu-2.csv')
        self.assertEqual(self.doi_chieu(cach_ly, '--kho', moi, '--ra', b2).returncode, 0)
        dong = [d for d in self.bang(b2) if d['khu'] == 'Nhan-vien/An']
        self.assertEqual(len(dong), 9)
        self.assertEqual({d['trang_thai'] for d in dong}, {'trung'})
        hd = os.path.join(an_moi, 'Hop dong 01.docx')                       # sửa sau khi đưa vào: bảng báo khác, kho sửa sau
        viet(hd, DAU + ' sửa trên máy mới\n')
        os.utime(hd, (time.time() + 5, time.time() + 5))
        viet(os.path.join(an_moi, 'Moi tren may moi.docx'), DAU + ' chỉ có trong kho\n')       # kho có, bản khôi phục không
        p = self.doi_chieu(cach_ly, '--kho', moi)                           # không nêu --ra: bảng mới cạnh thư mục khôi phục
        self.assertEqual(p.returncode, 0, p.stdout.decode('utf-8', 'replace'))
        b3 = glob.glob(cach_ly + '-doi-chieu-*.csv')
        self.assertEqual(len(b3), 1)
        ds3 = {d['tep']: d for d in self.bang(b3[0])}
        self.assertEqual((ds3['Nhan-vien/An/Hop dong 01.docx']['trang_thai'], ds3['Nhan-vien/An/Hop dong 01.docx']['ghi_chu']), ('khac', 'kho sửa sau'))
        self.assertEqual(ds3['Nhan-vien/An/Moi tren may moi.docx']['trang_thai'], 'chi-trong-kho')
        self.assertFalse([t for t in ds3 if '.stfolder' in t])               # thư mục riêng của Syncthing không phải tài liệu

    def test_hang_rao_co_bi_mat_khong_len_drive(self):
        """Máy nhân viên ghi một mã truy cập vào hàng rào quyền của bàn (thư mục đồng bộ hai chiều): tệp đó không lên Drive, người điều hành
        được báo, phần còn lại vẫn chép và thử khôi phục vẫn đạt; hàng rào sạch ở gốc kho vẫn lên Drive."""
        ma = 'sk-ant-api03-' + 'Mau9' * 12
        rao = os.path.join(self.kho, 'Nhan-vien', 'An', '.claude', 'settings.json')
        viet(rao, json.dumps({'permissions': {'deny': ['Bash']}, 'env': {'ANTHROPIC_API_KEY': ma}}))
        cu = time.time() - 3600
        os.utime(rao, (cu, cu))
        tk = self.tao()
        tk.sao_luu()
        chu = self.cho(1)
        self.assertIn('Google Drive xong', chu)
        self.assertIn('Nhan-vien/An/.claude/settings.json: có khoá ngoài luật quyền: env', chu)
        self.assertTrue(any('settings.json không lên Google Drive' in x for x in self.st['nhan']), self.st['nhan'])
        self.assertNotIn(ma, json.dumps(self.st, ensure_ascii=False) + json.dumps(tk.so, ensure_ascii=False))
        self.assertEqual(tk.so['lan'][-1]['rao_giu'], ['Nhan-vien/An/.claude/settings.json'])
        tk.thu_khoi_phuc()
        self.cho(2)
        self.assertTrue(tk.so['thu'][-1]['dat'], tk.so['thu'][-1])
        kp = os.path.join(self.goc, 'KhoiPhuc')
        p = self.kiem_khoa(KHOA, '--khoi-phuc', kp)
        self.assertEqual(p.returncode, 0, p.stdout.decode('utf-8', 'replace'))
        ve = self.ds(kp)
        self.assertNotIn('Nhan-vien/An/.claude/settings.json', ve)
        self.assertEqual(ve['.claude/settings.json'], bam(os.path.join(self.kho, '.claude', 'settings.json')))
        self.assertEqual(ve['Nhan-vien/An/Hop dong 01.docx'], bam(os.path.join(self.kho, 'Nhan-vien', 'An', 'Hop dong 01.docx')))

    def test_hang_rao_goc_kho_khong_hop_le_khong_len_drive(self):
        """Hàng rào quyền ở gốc kho (C:\\Kho\\.claude\\settings.json) có cấu hình không được phép: tệp đó không lên Drive, giá trị không vào
        sổ hay tin báo, tệp gốc không đổi, phần còn lại vẫn lên Drive."""
        rao = os.path.join(self.kho, '.claude', 'settings.json')
        viet(rao, json.dumps({'permissions': {'deny': ['Bash']}, 'apiKeyHelper': 'type C:\\GiaTriMau-khong-duoc-lo.txt'}))
        cu = time.time() - 3600
        os.utime(rao, (cu, cu))
        truoc = bam(rao)
        tk = self.tao()
        tk.sao_luu()
        chu = self.cho(1)
        self.assertIn('Google Drive xong', chu)
        self.assertIn('.claude/settings.json: có khoá ngoài luật quyền: apiKeyHelper', chu)
        self.assertNotIn('GiaTriMau-khong-duoc-lo', json.dumps(self.st, ensure_ascii=False) + json.dumps(tk.so, ensure_ascii=False))
        self.assertEqual(tk.so['lan'][-1]['rao_giu'], ['.claude/settings.json'])
        self.assertEqual(bam(rao), truoc)                                                  # tệp gốc không đổi
        env = dict(self.env, RCLONE_CONFIG_MAYKHAC_TYPE='crypt', RCLONE_CONFIG_MAYKHAC_REMOTE=os.path.join(self.drive, 'BaoLong-MaHoa'),
                   RCLONE_CONFIG_MAYKHAC_PASSWORD=self.che(KHOA), RCLONE_CONFIG=os.path.join(self.goc, 'khong-co.conf'))
        tren_drive = set(subprocess.run([RC, 'lsf', '-R', '--files-only', 'maykhac:Kho'], env=env, stdout=subprocess.PIPE, check=True)
                         .stdout.decode('utf-8').splitlines())
        self.assertNotIn('.claude/settings.json', tren_drive)
        self.assertIn('Nhan-vien/An/.claude/settings.json', tren_drive)                    # hàng rào sạch của bàn vẫn lên
        self.assertIn('DIEU-LE.md', tren_drive)

    @unittest.skipUnless(os.name == 'nt', 'đường dẫn ổ ngoài là đường dẫn Windows')
    def test_o_ngoai_giu_ca_kho_mat_va_ma_bam_mat_khau(self):
        e = os.path.join(self.goc, 'E') + '\\'
        os.makedirs(e)
        tk = self.tao(ext=(e, 'SAOLUU'))
        self.viet_conf(False)                                                           # chưa có khoá: chỉ ổ ngoài nhận
        tk.sao_luu()
        self.assertIn('ổ ngoài xong', self.cho(1))
        tk.thu_khoi_phuc('ngoai')
        self.cho(2)
        self.assertTrue(tk.so['thu'][-1]['dat'], tk.so['thu'][-1])
        ra = set(self.ds(os.path.join(e, 'SaoLuu', 'Kho')))
        self.assertTrue(set(CHI_O_NGOAI) <= ra)
        self.assertFalse(ra & set(BI_MAT + TAI_TAO + TAM))
