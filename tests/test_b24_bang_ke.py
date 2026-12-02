# -*- coding: utf-8 -*-
"""B24 (T003): bản máy đọc được của bảng kê, tests/mau-giao-dien/bang-ke.tsv (data-model.md "Dòng bảng kê"; research R-04).

Thiếu tệp là HỎNG, không bỏ qua. Mỗi dòng màn mới hay (c) có ca kiểm thật trong tests/test_b24_*.py, tên ca chứa ID dòng hay một dải ID
(analyze-1 E3). Ở PR trung gian ô ca được là "(tasks)"; PR cuối (không còn tram/kieu_moi.py) thì không.
"""
import glob
import re

from khung import *  # noqa: F401,F403
import khung as K

TSV = os.path.join(GOC, 'tests', 'mau-giao-dien', 'bang-ke.tsv')
COT = ['id', 'loai', 'man', 'pr', 'fr', 'ca', 'can_cu']
LOAI = {'man-moi', 'a', 'b', 'c', 'd', 'e'}
PR = {'B24-1a', 'B24-1b', 'B24-2', 'B24-3', 'B24-4', 'B24-5', 'B24-6', 'B24-7', '-'}


def setUpModule():
    getattr(K, 'bat_dau_b24', lambda: None)()


def doc_tsv():
    """(dòng commit gốc, [dict theo cột]). Ném AssertionError rõ lời khi thiếu tệp."""
    if not os.path.isfile(TSV):
        raise AssertionError('thiếu tests/mau-giao-dien/bang-ke.tsv: chạy python cong-cu/mau-giao-dien.py --spec <thư mục spec>')
    with open(TSV, encoding='utf-8') as f:
        ds = [d.rstrip('\n') for d in f if d.strip()]
    dau, cot, ra = ds[0], ds[1].split('\t'), []
    for d in ds[2:]:
        ra.append(dict(zip(cot, d.split('\t'))))
    return dau, cot, ra


def ca_phu(ten, ma):
    """Tên ca có chứa ID dòng, hay một dải ID (W_224_W_227) phủ ID đó."""
    tk = re.findall(r'([A-Z][A-Z0-9]*)_(\d+)', ten)
    loai, so = re.match(r'^([A-Z][A-Z0-9]*)-(\d+)$', ma).groups()
    if (loai, so) in tk:
        return True
    return any(a[0] == b[0] == loai and int(a[1]) <= int(so) <= int(b[1]) for a, b in zip(tk, tk[1:]))


def ten_ca_co_that():
    ra = set()
    for p in glob.glob(os.path.join(GOC, 'tests', 'test_b24_*.py')):
        with open(p, encoding='utf-8') as f:
            ra |= set(re.findall(r'^\s*def (test_\w+)\s*\(', f.read(), re.M))
    return ra


class B24BangKe(unittest.TestCase):

    def test_du_dong_va_id_khong_trung(self):
        dau, cot, ds = doc_tsv()
        self.assertRegex(dau, r'^# goc [0-9a-f]{40}$', 'dòng đầu ghi commit gốc')
        self.assertEqual(cot, COT)
        self.assertGreaterEqual(len(ds), 450, 'bảng kê có ít nhất 450 dòng (344 W, 100 H, 6 YT)')
        ids = [d['id'] for d in ds]
        self.assertEqual(len(ids), len(set(ids)), 'ID trùng')
        self.assertEqual([i for i in ids if not re.match(r'^(W-\d{3}|H-\d{3}|YT\d-\d{2}|[A-Z]+\d*-\d{2,3})$', i)], [])
        self.assertTrue({'W-331', 'W-332'} <= set(ids), 'có hai dòng thêm theo analyze-3')

    def test_loai_man_pr_can_cu(self):
        _, _, ds = doc_tsv()
        sai = []
        for d in ds:
            if d['loai'] not in LOAI:
                sai.append((d['id'], 'loai', d['loai']))
            if not re.match(r'^(M\d\d|-)$', d['man']) or (d['man'] == '-' and d['loai'] not in ('a', 'e')):
                sai.append((d['id'], 'man', d['man']))
            if d['pr'] not in PR or (d['pr'] == '-' and d['loai'] != 'e'):
                sai.append((d['id'], 'pr', d['pr']))
            if not re.match(r'^(-|FR-\d{3}(,FR-\d{3})*)$', d['fr']):
                sai.append((d['id'], 'fr', d['fr']))
            if d['loai'] in ('a', 'b', 'c', 'd', 'e') and d['can_cu'] in ('', '-'):
                sai.append((d['id'], 'can_cu', 'thiếu căn cứ'))
        self.assertEqual(sai, [])

    def test_ca_la_ca_co_that(self):
        _, _, ds = doc_tsv()
        pr_cuoi = not os.path.exists(os.path.join(GOC, 'tram', 'kieu_moi.py'))
        co = ten_ca_co_that()
        sai = []
        for d in ds:
            ca = d['ca']
            if d['loai'] not in ('man-moi', 'c'):
                if ca not in ('-',) and ca not in co:
                    sai.append((d['id'], ca))
                continue
            if ca in ('(tasks)', '(plan)'):
                if pr_cuoi:
                    sai.append((d['id'], ca + ' ở PR cuối'))
                continue
            if ca not in co or not ca_phu(ca, d['id']):
                sai.append((d['id'], ca))
        self.assertEqual(sai, [], 'ô ca phải là tên một ca có thật trong tests/test_b24_*.py, chứa ID hay dải ID của dòng')

    def test_luat_dai_id(self):
        self.assertTrue(ca_phu('test_W_224_W_227_dai_xoa', 'W-225'))
        self.assertTrue(ca_phu('test_W_131_xoa_drive', 'W-131'))
        self.assertFalse(ca_phu('test_W_131_xoa_drive', 'W-13'))
        self.assertFalse(ca_phu('test_W_224_W_227_dai_xoa', 'H-225'))
