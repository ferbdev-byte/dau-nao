# -*- coding: utf-8 -*-
"""B38-0: bảng kê giao diện Host, tests/mau-host/bang-ke-host.tsv. Các PR B38 sau dựng lại giao diện Host không được làm mất chức năng.

Mỗi dòng ghi một chức năng hay một chữ hiện ra của giao diện Host ở commit gốc (dòng `# goc`): màn, phần tử (id), hàm, lệnh gửi
máy chủ, đường /api. Ô phan_tu là dấu nhận: `#id`, `ten()`, `cmd:ten`; ô api là đường /api. Bài này kiểm mọi dấu nhận còn có trong
van-phong/src (trừ ban-viec/ và ban-moi/ của Bàn Việc, đã có bảng kê B24) và mọi đường /api còn ở máy chủ.
Đổi tên hay chuyển chức năng sang chỗ khác thì sửa ô phan_tu của dòng đó; không xoá dòng (số dòng chỉ được tăng, mã liền nhau).
Ô chu chỉ để đối chiếu chữ, không kiểm.
"""
import functools
import re

from khung import *  # noqa: F401,F403

TSV = os.path.join(GOC, 'tests', 'mau-host', 'bang-ke-host.tsv')
COT = ['ma', 'loai', 'man', 'chuc_nang', 'phan_tu', 'api', 'chu']
LOAI = {'man', 'id', 'ham', 'lenh', 'api', 'chu'}
SO_DONG_GOC = 1909  # số dòng ở commit gốc; chỉ được tăng
BO = ('ban-viec', 'ban-moi')   # thư mục giao diện Bàn Việc


def doc_tsv():
    if not os.path.isfile(TSV):
        raise AssertionError('thiếu tests/mau-host/bang-ke-host.tsv')
    with open(TSV, encoding='utf-8') as f:
        ds = [d.rstrip('\n') for d in f if d.strip()]
    return ds[0], ds[1].split('\t'), [dict(zip(COT, d.split('\t'))) for d in ds[2:]], ds[2:]


def doc_nguon():
    """Mọi .html, .js, .css trong van-phong/src, trừ giao diện Bàn Việc."""
    src, ra = os.path.join(GOC, 'van-phong', 'src'), []
    for goc, thu_muc, tep in os.walk(src):
        thu_muc[:] = [t for t in thu_muc if not (goc == src and t in BO)]
        for t in tep:
            if t.endswith(('.html', '.js', '.css')):
                with open(os.path.join(goc, t), encoding='utf-8') as f:
                    ra.append(f.read())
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


def con_khong(dau, nguon):
    """Dấu nhận `dau` còn trong nguồn không. `#x-` (kết bằng gạch) là tiền tố id do mã ghép thêm phần sau."""
    if dau.startswith('#'):
        duoi = '' if dau.endswith('-') else r'\\?["\']'
        return re.search(r'id=\\?["\']' + re.escape(dau[1:]) + duoi, nguon) is not None
    if dau.endswith('()'):
        return dau[:-2] in ten_ham(nguon)
    if dau.startswith('cmd:'):
        return re.search(r'["\']' + re.escape(dau[4:]) + r'["\']', nguon) is not None
    raise AssertionError('dấu nhận lạ: ' + dau)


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
        self.assertEqual({d['loai'] for d in self.dong} - LOAI, set())
        self.assertEqual([d['ma'] for d in self.dong if d['loai'] != 'chu' and not (d['phan_tu'] or d['api'])], [], 'chức năng thiếu dấu nhận')

    def test_khong_mat_chuc_nang(self):
        mat = ['%s %s %s' % (d['ma'], dau, d['chuc_nang'][:60])
               for d in self.dong for dau in d['phan_tu'].split() if not con_khong(dau, self.nguon)]
        self.assertEqual(mat, [], 'chức năng Host bị mất (sửa ô phan_tu nếu chỉ đổi tên hay chuyển chỗ)')

    def test_api_con(self):
        mat = sorted({d['api'] for d in self.dong if d['api'] and not (
            ("'" + d['api']) in self.nguon and re.search(r'["\']' + re.escape(d['api']) + r'["\'?/]', self.may_chu))})
        self.assertEqual(mat, [], 'đường /api trang Host dùng nhưng không còn ở trang hay máy chủ')

    def test_lenh_may_chu_con(self):
        mat = sorted({d['phan_tu'] for d in self.dong if d['loai'] == 'lenh' and d['api'] == '/api/act'
                      and not re.search(r'["\']' + re.escape(d['phan_tu'][4:]) + r'["\']', self.may_chu)})
        self.assertEqual(mat, [], 'lệnh trang gửi mà máy chủ không còn nhận')

    def test_bai_kiem_bat_duoc_mat(self):
        """Tự kiểm: bỏ một id, một hàm, một lệnh khỏi nguồn thì bài phải bắt được."""
        n = self.nguon
        self.assertTrue(con_khong('#lenh-in', n) and con_khong('doAction()', n) and con_khong('cmd:plan_ok', n))
        self.assertFalse(con_khong('#lenh-in', n.replace('id="lenh-in"', 'id="khac"')))
        self.assertFalse(con_khong('doAction()', re.sub(r'function doAction\b', 'function khac', n)))
        self.assertFalse(con_khong('cmd:plan_ok', n.replace("'plan_ok'", "'khac'").replace('"plan_ok"', '"khac"')))


if __name__ == '__main__':
    unittest.main()
