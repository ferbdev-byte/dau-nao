# -*- coding: utf-8 -*-
"""B38-3: bảng kê Host (tests/mau-host/bang-ke-host.tsv) kiểm theo CHỨC NĂNG trên app Host mới (van-phong/src/host-moi), lệnh 38h mục 3.

Mỗi dòng bảng kê phải có đường tới trong app mới:
- màn: ô `man` của dòng ứng với một màn app mới theo tests/mau-host/duong-host-moi.tsv (`vo` là vỏ: thanh trên, bảng lệnh, ui.js, api.js);
  dòng nằm ở màn khác thì thêm dòng `H2-xxx<TAB>màn` vào cuối tệp đó; màn phải đăng ký (`HM.dangKy({ten:'...'})`) trong host-moi;
- lệnh: `do:x` thì app mới gửi `do:'x'`; `viec:x` thì gửi `viec:'x'`; `act:x` (lệnh chế độ mô phỏng của trang cũ) thì gửi `do:'x'`;
- api: đường /api của dòng có trong mã app mới.
Dòng `id`, `ham`, `chu`, `phim` là chỗ chức năng nằm ở trang cũ: đường tới của chúng là màn app mới. Bỏ hẳn một chức năng thì ghi
`H2-xxx<TAB>bo<TAB>lý do` (phải được chủ duyệt trong PR).
Chặn theo từng màn: màn chưa có thì bỏ qua; màn đã đăng ký thì mọi lệnh, api của các dòng thuộc nó phải có, trừ dòng riêng ghi
`H2-xxx<TAB>màn<TAB>cho: <việc còn nợ, ai làm>` (vẫn hiện trong báo cáo, vẫn bị đòi ở bước bỏ trang cũ). Khi máy chủ phục vụ app mới ở `/` (web.STATIC) hay trang cũ đã xoá
(không còn van-phong/src/than.html) thì 100% dòng phải có đường tới.
Báo cáo dòng nào chưa có: `python tests/test_b38_host_moi_bang_ke.py --bao`.
"""
import collections
import glob
import re
import sys as _sys

from khung import *  # noqa: F401,F403
import test_b38_bang_ke_host as bk

DUONG = os.path.join(GOC, 'tests', 'mau-host', 'duong-host-moi.tsv')
HM_DIR = os.path.join(HERE, 'src', 'host-moi')
THAN_CU = os.path.join(HERE, 'src', 'than.html')


def ma_man_moi():
    """Mã màn đã chia trong bảng ở cuối host-moi/README.md, thêm `vo`."""
    with open(os.path.join(HM_DIR, 'README.md'), encoding='utf-8') as f:
        x = f.read()
    x = x[x.index('## Mã màn đã chia'):]
    return {'vo'} | {m for d in x.splitlines() if d.startswith('| ') for m in re.findall(r'`([a-z][a-z0-9-]+)`', d)}


def doc_duong():
    """({man_cu: man_moi}, {ma dòng: (man_moi, lý do)}) từ duong-host-moi.tsv."""
    theo_man, theo_dong = {}, {}
    with open(DUONG, encoding='utf-8') as f:
        ds = [d.rstrip('\n').split('\t') for d in f if d.strip()][1:]
    for d in ds:
        d += [''] * (3 - len(d))
        (theo_dong if re.fullmatch(r'H2-\d{3,}', d[0]) else theo_man)[d[0]] = (d[1], d[2]) if re.fullmatch(r'H2-\d{3,}', d[0]) else d[1]
    return theo_man, theo_dong


def doc_app_moi():
    """Mã app mới (mọi .js, .html, .css trong host-moi) và các màn đã đăng ký (cộng `vo` khi có vo.js)."""
    tep = sorted(glob.glob(os.path.join(HM_DIR, '**', '*.*'), recursive=True))
    ma = []
    for p in tep:
        if p.endswith(('.js', '.html', '.css')):
            with open(p, encoding='utf-8') as f:
                ma.append(f.read())
    ma = '\n'.join(ma)
    man = set(re.findall(r'(?:HM\.dangKy|CV\.dang)\(\s*\{[^{}]{0,400}?\bten\s*:\s*["\']([a-z][a-z0-9-]+)["\']', ma))
    return ma, man | ({'vo'} if os.path.isfile(os.path.join(HM_DIR, 'vo.js')) else set())


def thieu_cua_dong(d, ma):
    """Lệnh, api của dòng d mà mã app mới chưa có (rỗng là đủ)."""
    ra = []
    for dau in d['phan_tu'].split() if d['loai'] == 'lenh' else []:
        loai, _, ten = dau.partition(':')
        mau = bk.MAU_LENH['do' if loai == 'act' else loai] if loai in bk.MAU_LENH else None
        if mau and not re.search(mau % re.escape(ten), ma):
            ra.append(dau)
    if d['api'] and not re.search(r'["\'`]' + re.escape(d['api']) + r'["\'`?/]', ma):
        ra.append(d['api'])
    return ra


def xet(dong, theo_man, theo_dong, ma, man):
    """Mỗi dòng → (màn app mới, những gì còn thiếu). Thiếu cả màn thì ghi `màn <ten>`; dòng bỏ hẳn thì không thiếu gì."""
    ra = []
    for d in dong:
        moi, ly_do = theo_dong.get(d['ma'], (theo_man.get(d['man'], ''), ''))
        if moi == 'bo':
            ra.append((d, 'bo', []))
            continue
        ra.append((d, moi, ([] if moi in man else ['màn ' + (moi or '?')]) + thieu_cua_dong(d, ma)))
    return ra


def bao(kq):
    """Chữ báo cáo: mỗi màn app mới một dòng tổng, rồi các dòng bảng kê chưa có đường tới."""
    nhom = collections.OrderedDict()
    for d, moi, th in kq:
        nhom.setdefault(moi, []).append((d, th))
    ra = ['Bảng kê Host trên app mới: %d/%d dòng có đường tới' % (sum(1 for _, _, th in kq if not th), len(kq))]
    for moi, ds in nhom.items():
        thieu = [(d, th) for d, th in ds if th]
        ra.append('- %-13s %4d/%-4d%s' % (moi, len(ds) - len(thieu), len(ds), '' if not thieu else '  chưa có: ' + ', '.join(sorted({x for _, th in thieu for x in th}))))
    for d, moi, th in kq:
        if th:
            ra.append('  %s %-5s %-12s %s: thiếu %s' % (d['ma'], d['loai'], moi, d['chuc_nang'][:70], ', '.join(th)))
    return '\n'.join(ra)


class B38BangKeHostMoi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.path.isdir(HM_DIR):
            raise unittest.SkipTest('chưa có app Host mới (van-phong/src/host-moi)')
        _, _, cls.dong, _ = bk.doc_tsv()
        cls.theo_man, cls.theo_dong = doc_duong()
        cls.ma, cls.man = doc_app_moi()
        cls.kq = xet(cls.dong, cls.theo_man, cls.theo_dong, cls.ma, cls.man)

    def test_ban_duong_du(self):
        """Mọi màn cũ trong bảng kê có màn app mới; màn app mới là mã đã chia; dòng riêng trỏ tới dòng có thật; bỏ hẳn phải có lý do."""
        hop = ma_man_moi()
        self.assertEqual(sorted({d['man'] for d in self.dong} - set(self.theo_man)), [], 'màn cũ chưa có dòng trong duong-host-moi.tsv')
        self.assertEqual(sorted({m for m in self.theo_man.values()} - hop), [], 'màn app mới lạ (xem bảng Mã màn trong host-moi/README.md)')
        co = {d['ma'] for d in self.dong}
        self.assertEqual(sorted(m for m in self.theo_dong if m not in co), [], 'dòng riêng trỏ tới mã không có trong bảng kê')
        self.assertEqual(sorted(m for m, (moi, ly) in self.theo_dong.items() if moi not in hop | {'bo'} or moi == 'bo' and not ly.strip()), [])

    def test_man_da_co_du_lenh_api(self):
        """Màn app mới đã đăng ký thì mọi lệnh, đường /api của các dòng bảng kê thuộc nó phải có trong app mới. Lệnh `act:x` là lệnh
        của chế độ mô phỏng trang cũ: chỉ đòi ở bước bỏ trang cũ (test_du_100_khi_bo_trang_cu), lúc đó có hay bỏ phải được chủ chốt."""
        if self.man <= {'vo'}:
            self.skipTest('app mới chưa có màn nào')
        cho = {m for m, (_, ly) in self.theo_dong.items() if ly.startswith('cho:')}
        thieu = ['%s %s: %s' % (d['ma'], moi, ', '.join(x for x in th if not x.startswith('act:')))
                 for d, moi, th in self.kq if moi in self.man and d['ma'] not in cho and any(not x.startswith('act:') for x in th)]
        self.assertEqual(thieu, [], 'màn đã có mà còn thiếu lệnh hay api\n' + bao(self.kq))

    def test_du_100_khi_bo_trang_cu(self):
        # B38-4: máy chủ phục vụ app mới ở / (than.html có thể còn cho Bàn Việc) hay than.html đã xoá thì đòi đủ
        if os.path.isfile(THAN_CU) and 'host-moi' not in str(mc.web.STATIC.get('/', ('',))[0]):
            self.skipTest('/ còn là trang cũ: chưa đòi đủ 100%%. %s' % bao(self.kq).splitlines()[0])
        self.assertEqual([d['ma'] for d, _, th in self.kq if th], [], bao(self.kq))

    def test_bai_bat_duoc(self):
        """Tự kiểm trên mã giả: thiếu màn, thiếu lệnh, thiếu api, act:x thành do:'x', dòng bỏ hẳn."""
        ma = "HM.dangKy({ten:'giao-viec',mount(){}});api.lam({do:'plan',x:1});fetch('/api/tai-lieu',{body:{viec:'hoi'}})"
        _, man = ma, set(re.findall(r'HM\.dangKy\(\s*\{[^{}]{0,400}?\bten\s*:\s*["\']([a-z][a-z0-9-]+)["\']', ma)) | {'vo'}
        self.assertEqual(man, {'vo', 'giao-viec'})
        D = lambda ma_, man_, loai, pt, api='': {'ma': ma_, 'man': man_, 'loai': loai, 'phan_tu': pt, 'api': api, 'chuc_nang': 'thử'}  # noqa: E731
        dong = [D('H2-001', 'Giao việc', 'lenh', 'do:plan', '/api/act'), D('H2-002', 'Giao việc', 'lenh', 'viec:hoi', '/api/tai-lieu'),
                D('H2-003', 'Giao việc', 'lenh', 'act:backup'), D('H2-004', 'Tổng quan', 'id', '#tq'), D('H2-005', 'Giao việc', 'api', 'x()', '/api/ask'),
                D('H2-006', 'Tổng quan', 'chu', '')]
        kq = xet(dong, {'Giao việc': 'giao-viec', 'Tổng quan': 'tong-quan'}, {'H2-006': ('bo', 'chủ duyệt')}, ma, man)
        self.assertEqual([th for _, _, th in kq], [['/api/act'], [], ['act:backup'], ['màn tong-quan'], ['/api/ask'], []])
        self.assertEqual(xet(dong[2:3], {'Giao việc': 'giao-viec'}, {}, ma + ";api.lam({do:'backup'})", man)[0][2], [])   # act:x có khi gửi do:'x'
        kq = xet(dong[:1], {'Giao việc': 'giao-viec'}, {}, ma + ";post('/api/act')", man)
        self.assertEqual(kq[0][2], [])


if __name__ == '__main__':
    if '--bao' in _sys.argv:
        _, _, dong, _ = bk.doc_tsv()
        print(bao(xet(dong, *doc_duong(), *doc_app_moi())))
        os._exit(0)
    unittest.main()
