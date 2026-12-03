# -*- coding: utf-8 -*-
"""B38-0: bảng kê giao diện Host, tests/mau-host/bang-ke-host.tsv. Các PR B38 sau dựng lại giao diện Host không được làm mất chức năng.

Mỗi dòng ghi một chức năng hay một chữ hiện ra của giao diện Host ở commit gốc (dòng `# goc`): màn, phần tử (id), hàm, lệnh gửi
máy chủ, phím tắt, đường /api. Ô phan_tu là dấu nhận: `#id` (`#x-` là tiền tố id do mã ghép), `ten()`, `do:ten` (lệnh /api/act),
`viec:ten` (yêu cầu /api/tai-lieu), `act:ten` (doAction), `phim:<đoạn mã nguyên văn>`, `b24:<ID>` (chức năng của lớp Bàn Việc cũ đã
chuyển sang trang Bàn Việc mới ở PR B24-7: ID dòng của bảng kê B24, tests/mau-giao-dien/bang-ke.tsv); ô api là đường /api. Bài này kiểm mọi dấu nhận
còn trong van-phong/src (trừ phần Bàn Việc, đã có bảng kê B24) và mọi đường /api, lệnh còn ở máy chủ.
Đổi tên hay chuyển chức năng sang chỗ khác thì sửa ô phan_tu của dòng đó; không xoá dòng, không sửa ma, loai, man, chuc_nang của dòng
gốc (BAM_GOC). Chức năng mới thêm dòng ở cuối. Ô chu chỉ để đối chiếu chữ, không kiểm.
"""
import functools
import hashlib
import re

from khung import *  # noqa: F401,F403

TSV = os.path.join(GOC, 'tests', 'mau-host', 'bang-ke-host.tsv')
COT = ['ma', 'loai', 'man', 'chuc_nang', 'phan_tu', 'api', 'chu']
LOAI = {'man', 'id', 'ham', 'lenh', 'phim', 'api', 'chu'}
SO_DONG_GOC = 1921  # số dòng ở commit gốc; chỉ được tăng
BO = ('ban-viec', 'ban-moi')   # thư mục giao diện Bàn Việc
TEP_BO = {'ban-viec.js', 'claude-ban.js', 'ban-viec-trang.css', 'ban-viec-ban.css', 'claude-ban.css'}   # tệp Bàn Việc trong js/, css/
# mã băm các cột ma, loai, man, chuc_nang của các dòng gốc: chỉ được sửa phan_tu, api, chu (chỗ chức năng nằm bây giờ)
BAM_GOC = 'd001ed8c2f6243f85bc34275c30b5c9b35fec6bb80550e1a40ca20e348ed0a0b'
# dấu nhận lệnh: mẫu trên trang
# dòng chủ đã bỏ hẳn chức năng (không xoá dòng): mã → lý do
CHU_BO = {'H2-637': 'B43: bỏ Syncthing, không còn lệnh quét lại đồng bộ'}
MAU_LENH = {'do': r'(?<![\w.])do\s*:\s*["\']%s["\']', 'viec': r'(?<![\w.])viec\s*:\s*["\']%s["\']', 'act': r'doAction\(\s*["\']%s["\']'}


def doc_tsv():
    if not os.path.isfile(TSV):
        raise AssertionError('thiếu tests/mau-host/bang-ke-host.tsv')
    with open(TSV, encoding='utf-8') as f:
        ds = [d.rstrip('\n') for d in f if d.strip()]
    return ds[0], ds[1].split('\t'), [dict(zip(COT, d.split('\t'))) for d in ds[2:]], ds[2:]


def doc_nguon():
    """Mọi .html, .js, .css trong van-phong/src, trừ giao diện Bàn Việc (thư mục, tệp và khối #ban của than.html)."""
    src, ra = os.path.join(GOC, 'van-phong', 'src'), []
    for goc, thu_muc, tep in os.walk(src):
        thu_muc[:] = [t for t in thu_muc if not (goc == src and t in BO)]
        for t in tep:
            if t.endswith(('.html', '.js', '.css')) and t not in TEP_BO:
                with open(os.path.join(goc, t), encoding='utf-8') as f:
                    x = f.read()
                if t == 'than.html' and '<div class="viec" id="ban"' in x and '</main>' in x:
                    x = x[:x.index('<div class="viec" id="ban"')] + x[x.index('</main>'):]
                ra.append(x)
    return '\n'.join(ra)


def doc_may_chu():
    """Mã Python của máy chủ (van-phong, trừ src) và của Bàn Việc (tram: trang dùng chung phục vụ /api/an-giang/sua trên bàn)."""
    ra, vp = [], os.path.join(GOC, 'van-phong')
    for goc, thu_muc, tep in [x for d in (vp, os.path.join(GOC, 'tram')) for x in os.walk(d)]:
        thu_muc[:] = [t for t in thu_muc if not (goc == vp and t == 'src')]
        for t in tep:
            if t.endswith('.py'):
                with open(os.path.join(goc, t), encoding='utf-8') as f:
                    ra.append(f.read())
    return '\n'.join(ra)


@functools.lru_cache(maxsize=4)
def ten_ham(nguon):
    """Tên các hàm khai trong nguồn: `function ten(` hay `ten = (…) =>`, `ten = x =>`, `ten = function`."""
    return set(re.findall(r'function\s+([\w$]+)\s*\(', nguon)) | set(
        re.findall(r'(?<![\w$.])([\w$]+)\s*=\s*(?:async\s*)?(?:function\b|\([^)]*\)\s*=>|[\w$]+\s*=>)', nguon))


@functools.lru_cache(maxsize=1)
def id_b24():
    with open(os.path.join(GOC, 'tests', 'mau-giao-dien', 'bang-ke.tsv'), encoding='utf-8') as f:
        return {d.split('\t')[0] for d in f}


def con_khong(dau, nguon):
    """Dấu nhận `dau` còn trong nguồn không. `#x-` (kết bằng gạch) là tiền tố id do mã ghép thêm phần sau; `b24:<ID>` còn khi bảng kê B24
    có dòng đó (bảng kê B24 đứng yên từ B45: trang Bàn Việc viết lại, không còn bài giữ từng dòng)."""
    if dau.startswith('b24:'):
        return dau[4:] in id_b24()
    if dau.startswith('#'):
        duoi = '' if dau.endswith('-') else r'\\?["\']'
        return re.search(r'id=\\?["\']' + re.escape(dau[1:]) + duoi, nguon) is not None
    if dau.endswith('()'):
        return dau[:-2] in ten_ham(nguon)
    if dau.startswith('phim:'):
        return dau[5:] in nguon
    loai, _, ten = dau.partition(':')
    if loai in MAU_LENH:
        return re.search(MAU_LENH[loai] % re.escape(ten), nguon) is not None
    raise AssertionError('dấu nhận lạ: ' + dau)


# 38h mục 4: đủ bảng kê thì xoá hẳn trang cũ; từ đó bảng kê kiểm trên app mới (test_b38_host_moi_bang_ke.py), không trên mã cũ
CU = unittest.skipUnless(os.path.isfile(os.path.join(GOC, 'van-phong', 'src', 'than.html')), 'trang cũ đã xoá: bảng kê kiểm trên app mới')


def bam_goc(dong):
    return hashlib.sha256('\n'.join('\t'.join((d['ma'], d['loai'], d['man'], d['chuc_nang'])) for d in dong[:SO_DONG_GOC]).encode('utf-8')).hexdigest()


class B38BangKeHost(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dau, cls.cot, cls.dong, cls.tho = doc_tsv()
        cls.nguon, cls.may_chu = doc_nguon(), doc_may_chu()

    def test_dang_bang(self):
        self.assertTrue(re.match(r'# goc [0-9a-f]{40}$', self.dau), self.dau)
        self.assertEqual(self.cot, COT)
        self.assertEqual([d[:20] for d in self.tho if len(d.split('\t')) != len(COT)], [], 'dòng sai số cột')
        self.assertEqual([d['ma'] for d in self.dong], ['H2-%03d' % n for n in range(1, len(self.dong) + 1)], 'mã phải liền nhau, không trùng')
        self.assertGreaterEqual(len(self.dong), SO_DONG_GOC, 'bảng kê không được bớt dòng')
        self.assertEqual(bam_goc(self.dong), BAM_GOC, 'dòng gốc chỉ được sửa ô phan_tu, api, chu; không xoá, đánh số lại hay đổi mô tả')
        self.assertEqual({d['loai'] for d in self.dong} - LOAI, set())
        self.assertEqual([d['ma'] for d in self.dong if d['loai'] != 'chu' and not (d['phan_tu'] or d['api'])], [], 'chức năng thiếu dấu nhận')

    @CU
    def test_khong_mat_chuc_nang(self):
        mat = ['%s %s %s' % (d['ma'], dau, d['chuc_nang'][:60])
               for d in self.dong if d['ma'] not in CHU_BO for dau in d['phan_tu'].split() if not con_khong(dau, self.nguon)]
        self.assertEqual(mat, [], 'chức năng Host bị mất (sửa ô phan_tu nếu chỉ đổi tên hay chuyển chỗ)')

    @CU
    def test_api_con(self):
        mat = sorted({d['api'] for d in self.dong if d['api'] and not (
            re.search(r'["\'`]' + re.escape(d['api']), self.nguon) and re.search(r'["\'`]' + re.escape(d['api']) + r'["\'`?/]', self.may_chu))})
        self.assertEqual(mat, [], 'đường /api trang Host dùng nhưng không còn ở trang hay máy chủ')

    def test_lenh_may_chu_con(self):
        """Lệnh trang gửi (/api/act ô do, /api/tai-lieu ô viec) máy chủ còn nhận. Phía máy chủ chỉ tìm được tên trong nháy."""
        mat = sorted({d['phan_tu'] for d in self.dong if d['loai'] == 'lenh' and d['api'] and d['ma'] not in CHU_BO
                      and not re.search(r'["\']' + re.escape(d['phan_tu'].partition(':')[2]) + r'["\']', self.may_chu)})
        self.assertEqual(mat, [], 'lệnh trang gửi mà máy chủ không còn nhận')

    def test_moi_muc_thanh_ben(self):
        """Mọi mục thanh bên trái cũ (nút thẻ, thu gọn, ô Máy chủ) có dòng trong bảng kê (lệnh 38d: không mục nào mất)."""
        co = {d['phan_tu'] for d in self.dong}
        self.assertEqual(sorted({'#the-tq', '#the-viec', '#the-ops', '#the-khotl', '#the-aitl', '#the-bcdh', '#the-ag', '#the-pb', '#the-nv',
                                 '#the-sodo', '#the-ql', '#the-lich', '#the-nk', '#btn-gon', '#may-dl', '#btn-tk'} - co), [])

    @CU
    def test_bai_kiem_bat_duoc_mat(self):
        """Tự kiểm: bỏ một id, một hàm, một lệnh, một phím khỏi nguồn thì bài phải bắt được."""
        n = self.nguon
        for dau in ('#lenh-in', 'doAction()', 'do:plan_ok', 'do:backup', 'viec:nhan_xet_dh', 'act:backup', "phim:ev.key==='k'||ev.key==='K'"):
            self.assertTrue(con_khong(dau, n), dau)
        self.assertFalse(con_khong('#lenh-in', n.replace('id="lenh-in"', 'id="khac"')))
        self.assertFalse(con_khong('doAction()', re.sub(r'function doAction\b', 'function khac', n)))
        self.assertFalse(con_khong('do:backup', re.sub(r"do:'backup'", "do:'khac'", n)))   # 'backup' còn ở nhiều chỗ khác
        self.assertFalse(con_khong('viec:nhan_xet_dh', n.replace("viec:'nhan_xet_dh'", "viec:'khac'")))
        self.assertFalse(con_khong('act:backup', n.replace("doAction('backup'", "doAction('khac'")))
        self.assertFalse(con_khong("phim:ev.key==='k'||ev.key==='K'", n.replace("ev.key==='k'", "ev.key==='j'")))


if __name__ == '__main__':
    unittest.main()
