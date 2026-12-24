# -*- coding: utf-8 -*-
"""Đo chất lượng ô tìm TRƯỚC và SAU khi máy học từ cách dùng (B72): recall@8, MRR và tỉ lệ câu không ra.

    python cong-cu/do-tim.py [--n 400] [--ra do-tim.jsonl]                                   bộ câu mẫu trên kho giả (thư mục tạm)
    python cong-cu/do-tim.py --nhat-ky <muc-luc.db-hoc> --db <muc-luc.db> [--ra do-tim.jsonl]   nhật ký tìm thật của máy chủ

recall@8: phần câu mà tài liệu đúng nằm trong 8 dòng máy đưa ra. MRR: trung bình của 1/thứ hạng của tài liệu đúng (dòng 1 được 1, dòng 2 được 0,5,
không có được 0). Không ra: phần câu máy không đưa ra dòng nào. "Trước" là tìm khi chưa có sổ học, "sau" là tìm với sổ học.

Bộ câu mẫu: kho giả và bộ câu A, B, C của cong-cu/do-tim-kiem.py (nhóm 'chung': học không được làm kém đi), thêm các câu dùng cách gọi riêng
của người dùng ("hdmb", "bảng chào") và các câu mơ hồ hay được hỏi. Máy được dạy bằng đúng đường của Bàn Việc (tai_lieu.xu_ly): ba bàn gõ cách gọi
riêng, không ưng, gõ lại cách gọi trong giấy tờ rồi lấy tài liệu. Nhóm 'rieng_moi' là câu máy chưa từng thấy, chỉ dùng lại từ đã học.

Nhật ký thật: 70% dòng đầu (theo thời gian) để học lại vào một sổ học tạm, 30% dòng sau để thử; tài liệu người dùng đã lấy là đáp án. Cả hai tệp
chỉ được mở để đọc; sổ mục lục được chép sang thư mục tạm rồi mới tìm, xong thì xoá. Chỉ in và ghi con số, không in câu người dùng đã gõ.

--ra: nối thêm một dòng JSON vào tệp (mỗi lần đo một dòng) để so theo thời gian; có dòng cũ thì in kèm số của lần trước.
Không gọi AI, không ra mạng, không đụng kho thật.
"""
import argparse
import datetime
import importlib.util
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import time

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAY = (     # (cách gọi riêng, cách gọi trong giấy tờ, tài liệu đích): một phiên dạy
    ('hdmb tuấn phát', 'hợp đồng tuấn phát', 'T1'), ('bảng chào hoà phú', 'báo giá hoà phú', 'T3'), ('phiếu trọng lượng thành đạt', 'phiếu cân thành đạt', 'T2'))
HAY_LAY = (('hợp đồng sắt thép', 'T1'), ('báo giá nhôm', 'T3'))     # câu mơ hồ ra nhiều dòng, mọi người hay lấy cùng một tài liệu
RIENG_MOI = (('hdmb miền nam', 'T4'), ('hdmb thép miền nam tháng 10', 'T4'), ('bảng chào cơ khí hoà phú', 'T3'), ('trọng lượng xe thành đạt', 'T2'),
             ('hdmb', None), ('bảng chào', None))
BAN_DAY = ('NhanvienE', 'Sơn', 'Trang')
PHAN_HOC = 0.7


def nap_cu():
    sp = importlib.util.spec_from_file_location('do_tim_kiem', os.path.join(GOC, 'cong-cu', 'do-tim-kiem.py'))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def tim_nhu_ban(tai_lieu, db, q):
    """Mã các dòng một bàn được xem mọi mục sẽ thấy, như tai_lieu.xu_ly nhưng không giao gì và không ghi nhật ký: lần đo không được dạy thêm cho máy."""
    ds, chac = tai_lieu.tim(db, q, tai_lieu.SO_KET_QUA * 5)
    if tai_lieu.HOC and not chac:
        ds = tai_lieu.HOC.xep(q, ds)
    return [d['id'] for d in ds[:tai_lieu.SO_KET_QUA]]


def do_bo(tai_lieu, db, cau):
    """cau: [(câu, mã tài liệu đúng hay None)] → [(có ra dòng nào không, thứ hạng của tài liệu đúng hay 0, có đáp án không)]."""
    ra = []
    for q, dich in cau:
        ids = tim_nhu_ban(tai_lieu, db, q)
        ra.append((bool(ids), ids.index(dich) + 1 if dich in ids else 0, dich is not None))
    return ra


def tom(dong):
    co = [h for _, h, d in dong if d]
    return {'so': len(dong), 'co_dich': len(co), 'recall8': round(sum(1 for h in co if h) / len(co), 3) if co else None,
            'mrr': round(sum(1.0 / h for h in co if h) / len(co), 3) if co else None,
            'khong_ra': round(sum(1 for r, _, _ in dong if not r) / len(dong), 3) if dong else None}


def hai_luot(tai_lieu, db, bo, hoc):
    """Đo từng nhóm câu khi chưa có sổ học rồi khi có: {'truoc', 'sau', 'nhom': {tên: {'truoc', 'sau'}}}."""
    kq = {}
    for luc, so in (('truoc', None), ('sau', hoc)):
        tai_lieu.HOC = so
        kq[luc] = {ten: do_bo(tai_lieu, db, cau) for ten, cau in bo.items()}
    return {'truoc': tom(sum(kq['truoc'].values(), [])), 'sau': tom(sum(kq['sau'].values(), [])),
            'nhom': {ten: {'truoc': tom(kq['truoc'][ten]), 'sau': tom(kq['sau'][ten])} for ten in bo}}


def do_mau(n):
    dtk = nap_cu()
    tai_lieu, tt = dtk.nap(GOC)
    from thienkhu import hoc_tim
    goc = tempfile.mkdtemp(prefix='do-tim-hoc-')
    try:
        kho, rel, _nhom = dtk.dung_kho(n, tt, goc)
        db = os.path.join(goc, 'so.db')
        tai_lieu.quet(kho, db)
        tai_lieu.PHAN_QUYEN = lambda: {b: '*' for b in dtk.BAN}
        ma = {k: (tai_lieu.lay_duong(db, r) or {}).get('id') for k, r in rel.items()}
        bo = {'chung': [(q, ma[k]) for q, k in dtk.A + dtk.B + dtk.C], 'rieng_da_day': [(a, ma[k]) for a, _b, k in DAY],
              'rieng_moi': [(q, ma.get(k)) for q, k in RIENG_MOI], 'hay_lay': [(q, ma[k]) for q, k in HAY_LAY]}
        gio = [time.time() - 3 * 86400]
        hoc = hoc_tim.So(os.path.join(goc, 'so.db-hoc'), dong_ho=lambda: gio[0])
        tai_lieu.HOC = hoc

        def lay(ban, q, dich):      # một bàn gõ q; tài liệu đích có trong các dòng máy đưa thì bấm lấy (máy tự giao thì đã tính là lấy)
            tra = tai_lieu.xu_ly(kho, db, ban, {'hoi': q})[0]
            gio[0] += 20
            if tra.get('tt') == 'chon' and dich in [x['id'] for x in tra['ds']]:
                tai_lieu.xu_ly(kho, db, ban, {'chon': dich})
        for ban in BAN_DAY:
            for a, b, k in DAY:
                tai_lieu.xu_ly(kho, db, ban, {'hoi': a})      # cách gọi riêng: không ra, hay ra mà không ưng
                gio[0] += 20
                lay(ban, b, ma[k])
                gio[0] += 900
            for q, k in HAY_LAY:
                lay(ban, q, ma[k])
                gio[0] += 900
        kq = hai_luot(tai_lieu, db, bo, hoc)
        kq.update(nguon='mau', n=n, cap_dang_dung=sum(1 for x in hoc.cap() if x['tt'] == 'dung'))
        return kq
    finally:
        shutil.rmtree(goc, ignore_errors=True)


def _chi_doc(p):
    return sqlite3.connect('file:' + os.path.abspath(p).replace('\\', '/') + '?mode=ro', uri=True, timeout=20)


def do_nhat_ky(nk, db):
    sys.path.insert(0, os.path.join(GOC, 'van-phong'))
    from thienkhu import hoc_tim, tai_lieu
    goc = tempfile.mkdtemp(prefix='do-tim-nk-')
    try:
        ban_sao = os.path.join(goc, 'so.db')
        nguon, dich = _chi_doc(db), sqlite3.connect(ban_sao)
        try:
            nguon.backup(dich)
        finally:
            nguon.close()
            dich.close()
        c = _chi_doc(nk)
        try:
            dong = c.execute('SELECT luc, ban, kenh, cau, bac, ids, lay FROM nk ORDER BY id').fetchall()
        finally:
            c.close()
        k = int(len(dong) * PHAN_HOC)
        gio = [0.0]
        hoc = hoc_tim.So(os.path.join(goc, 'so.db-hoc'), dong_ho=lambda: gio[0])
        for luc, ban, kenh, cau, bac, ids, lay in dong[:k]:       # học lại phần đầu đúng như máy chủ đã ghi: tìm, rồi lấy
            gio[0] = luc
            hoc.ghi(ban, kenh, cau, bac, json.loads(ids))
            if lay is not None:
                hoc.lay(ban, lay)
        gio[0] = dong[-1][0] if dong else time.time()
        kq = hai_luot(tai_lieu, ban_sao, {'nhat_ky': [(cau, lay) for _l, _b, _k, cau, _bac, _i, lay in dong[k:]]}, hoc)
        kq.update(nguon='nhat-ky', dong_hoc=k, cap_dang_dung=sum(1 for x in hoc.cap() if x['tt'] == 'dung'))
        del kq['nhom']
        return kq
    finally:
        shutil.rmtree(goc, ignore_errors=True)


def bang(kq, cu=None):
    so = lambda x: '   -  ' if x is None else '%6.3f' % x      # noqa: E731
    d = ['Nguồn: %s' % ('bộ câu mẫu, kho giả %d tài liệu' % kq['n'] if kq['nguon'] == 'mau' else 'nhật ký tìm thật, %d dòng đầu để học' % kq['dong_hoc']),
         'Từ cùng nghĩa đang dùng sau khi học: %d cặp' % kq['cap_dang_dung'], '%-22s %6s %8s %8s %8s' % ('', 'số câu', 'recall@8', 'MRR', 'không ra')]
    hang = [('trước khi học', kq['truoc']), ('sau khi học', kq['sau'])]
    for ten, n in sorted(kq.get('nhom', {}).items()):
        hang += [('  %s, trước' % ten, n['truoc']), ('  %s, sau' % ten, n['sau'])]
    if cu:
        hang.append(('lần đo trước (%s), sau khi học' % cu.get('luc', '?')[:10], cu['sau']))
    for ten, x in hang:
        d.append('%-22s %6d %8s %8s %8s' % (ten, x['so'], so(x['recall8']), so(x['mrr']), so(x['khong_ra'])))
    return '\n'.join(d)


def main(argv=None):
    ap = argparse.ArgumentParser(description='Đo chất lượng ô tìm trước và sau khi học.')
    ap.add_argument('--n', type=int, default=400)
    ap.add_argument('--nhat-ky')
    ap.add_argument('--db')
    ap.add_argument('--ra')
    a = ap.parse_args(argv)
    if bool(a.nhat_ky) != bool(a.db):
        raise SystemExit('Đo trên nhật ký thật cần cả hai: --nhat-ky <muc-luc.db-hoc> và --db <muc-luc.db>')
    kq = do_nhat_ky(a.nhat_ky, a.db) if a.nhat_ky else do_mau(a.n)
    kq['luc'] = datetime.datetime.now().isoformat(timespec='seconds')
    cu = None
    if a.ra:
        if os.path.isfile(a.ra):
            with open(a.ra, encoding='utf-8') as f:
                cu = next((json.loads(x) for x in reversed(f.read().splitlines()) if x.strip()), None)
            cu = cu if cu and cu.get('nguon') == kq['nguon'] else None
        with open(a.ra, 'a', encoding='utf-8') as f:
            f.write(json.dumps(kq, ensure_ascii=False) + '\n')
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except (AttributeError, ValueError):
        pass
    print(bang(kq, cu))
    return kq


if __name__ == '__main__':
    main()
