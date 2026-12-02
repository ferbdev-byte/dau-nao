# -*- coding: utf-8 -*-
"""Thử một lần cập nhật Bàn Việc trên Windows thật, trước khi phát hành: python cong-cu/thu_cap_nhat.py [BanViec.exe mới] [--kho <kho>]

Bản đang phát hành (Chung\\Claude\\tram\\Tram.exe) được chép ra thư mục thử TRƯỚC, rồi bản chép đó được băm và so với sổ riêng của máy
chủ (Nhat-ky\\ban-dang-phat.json, chỉ đọc): lệch, sổ vắng hay sổ hỏng thì không chạy gì. Chỉ bản chép đã khớp sổ mới chạy, ở một thư mục tạm, như một máy mà Syncthing ghi thư mục Chung bằng
đường dẫn tương đối nên không thấy thư mục Chung thật; bản mới về hộp thư của nó; gọi cập nhật một lần; bản mới phải chạy lên,
biết người dùng chưa được báo bản này có gì mới, bấm Đã hiểu thì ghi lại và thôi báo.
Chạy ngầm, chỉ nghe 127.0.0.1, không đụng Syncthing của máy này (mã máy chủ là mã giả), dọn sạch thư mục tạm ở cuối.
Mã thoát 0 khi mọi bước đạt."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GIA = 'AAAAAAA-BBBBBBB-CCCCCCC-DDDDDDD-EEEEEEE-FFFFFFF-GGGGGGG-HHHHHHH'   # mã máy chủ giả: không thư mục thật nào của máy này được coi là của bản thử
NGAM = 0x08000000 | 0x00000008


def bam(p):
    with open(p, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def ping():
    for cong in (8766, 8767, 8768):
        try:
            return cong, json.loads(urllib.request.urlopen('http://127.0.0.1:%d/api/ping' % cong, timeout=1.5).read().decode('utf-8'))
        except Exception:
            continue
    return None


def cho(dk, giay, buoc=1.0):
    t0 = time.time()
    while time.time() - t0 < giay:
        r = dk()
        if r:
            return r, time.time() - t0
        time.sleep(buoc)
    return None, giay


def _tien_trinh():
    out = subprocess.run(['powershell', '-NoProfile', '-Command', "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-CimInstance Win32_Process -Filter \"Name='BanViec.exe'\" | ForEach-Object { $_.ProcessId.ToString() + '|' + $_.ExecutablePath }"],
                         capture_output=True, timeout=40).stdout.decode('utf-8', 'replace')
    return [(int(a), b) for a, _, b in (ln.strip().partition('|') for ln in out.splitlines()) if a.isdigit()]


def _diet(g):
    """Chỉ tắt các BanViec.exe chạy từ thư mục thử."""
    for pid, p in _tien_trinh():
        if p and os.path.normcase(p).startswith(os.path.normcase(g)):
            subprocess.run(['taskkill', '/F', '/PID', str(pid)], capture_output=True)


_TU_CHOI = {'lech': 'Tram.exe trong Chung lệch mã băm với sổ của máy chủ: không chạy',
            'so-hong': 'sổ riêng của máy chủ hỏng: không chạy (xem docs\\SO-TAY-SU-CO.md, mục Phát hành thử theo bàn)',
            'khong-co-ban': 'không đọc được phiếu bản đang phát hành trong Chung: không chạy'}


def thu(moi, kho=r'C:\Kho'):
    """Trả về (số bước đạt, tổng số bước). In từng bước."""
    sys.path.insert(0, os.path.join(REPO, 'tram'))
    sys.path.insert(0, os.path.join(REPO, 'van-phong'))
    import tram
    from thienkhu import so_phat_hanh
    g = os.path.join(REPO, 'Cho-xoa', 'thu-cap-nhat')
    cu, lam, cu_chung = (os.path.join(g, x) for x in ('cu', 'lam', 'chung-cu'))
    ok, da_chay = [], False

    def ghi(ten, dat, them=''):
        ok.append(bool(dat))
        print(('DAT   ' if dat else 'TRUOT ') + ten + ((' | ' + str(them)) if them != '' else ''), flush=True)

    if ping():
        print('Đang có một Bàn Việc chạy trên máy này (cổng 8766-8768), không thử.')
        return 0, 1
    try:
        shutil.rmtree(g, ignore_errors=True)
        os.makedirs(cu)
        os.makedirs(lam)
        os.makedirs(os.path.join(cu_chung, 'Claude'))
        with open(os.path.join(cu_chung, 'Claude', 'trang-thai.json'), 'w', encoding='utf-8') as f:
            json.dump({'staff': [], 'phong': []}, f)
        with open(os.path.join(cu, 'tram.json'), 'w', encoding='utf-8') as f:
            json.dump({'thu_muc': lam, 'chung': os.path.join(cu_chung, 'Claude'), 'tac_nhan': [{'ten': 'claude-1'}], 'tu_chay': False}, f)
        with open(os.path.join(cu, 'may-chu.txt'), 'w') as f:
            f.write(GIA)
        pb = os.path.join(kho, 'Chung', 'Claude', 'tram')
        ban_chep = os.path.join(cu, 'BanViec.exe')
        shutil.copyfile(os.path.join(pb, 'Tram.exe'), ban_chep)    # chép trước rồi băm bản chép: tệp được chạy đúng là tệp đã so sổ (CHK007)
        kq, _so = so_phat_hanh.kiem_chung(kho, tep=ban_chep, chi_doc=True)
        if kq != 'khop':
            vang = not os.path.lexists(so_phat_hanh.duong_so(kho))
            ghi('chưa có sổ riêng của máy chủ: không chạy (để máy chủ chạy vài phút cho phòng Phát hành thử nhận bản đang có, rồi thử lại)'
                if vang else _TU_CHOI.get(kq, 'Tram.exe trong Chung chưa xác minh được với sổ của máy chủ: không chạy'), False, kq)
            print('KẾT QUẢ: %d/%d đạt' % (sum(ok), len(ok)))
            return sum(ok), len(ok)
        with open(os.path.join(pb, 'phien-ban.json'), encoding='utf-8') as f:
            so_cu = json.load(f)['phien_ban']
        so_moi = tram.PHIEN_BAN
        print('bản đang phát hành', so_cu, '| bản mới', so_moi, bam(moi)[:12], flush=True)
        mt = {k: v for k, v in os.environ.items() if not k.upper().startswith(('_MEI', '_PYI'))}
        mt.update(PYINSTALLER_RESET_ENVIRONMENT='1')
        da_chay = True
        subprocess.Popen([os.path.join(cu, 'BanViec.exe'), '--nen'], cwd=cu, env=mt, creationflags=NGAM, close_fds=True)
        r, t = cho(ping, 90)
        ghi('bản đang phát hành chạy lên', r and r[1].get('phien_ban') == so_cu, r)
        cong = (r or (8766,))[0]

        def tt():
            try:
                return json.loads(urllib.request.urlopen('http://127.0.0.1:%d/api/state' % (ping() or (cong,))[0], timeout=5).read().decode('utf-8'))['tram']
            except Exception:
                return {}

        d = os.path.join(lam, '_hop-thu', 'cap-nhat')
        os.makedirs(d, exist_ok=True)
        shutil.copyfile(moi, os.path.join(d, 'Tram.exe'))
        with open(os.path.join(d, 'phien-ban.json'), 'w', encoding='utf-8') as f:
            json.dump({'sha256': bam(moi), 'size': os.path.getsize(moi), 'luc': time.time(), 'phien_ban': so_moi, 'thay_doi': tram.thay_doi_gan()}, f, ensure_ascii=False)
        r, t = cho(lambda: tt().get('ban_moi'), 150, 2.0)
        ghi('báo có bản mới', r, 'sau %.0fs' % t)
        gi = tt().get('ban_moi_gi') or []
        ghi('màn hình cập nhật kể bản mới có gì', gi and gi == tram.thay_doi_sach(tram.thay_doi_gan(), so_cu), len(gi))

        def goi(duong):
            rq = urllib.request.Request('http://127.0.0.1:%d%s' % ((ping() or (cong,))[0], duong), data=b'{}', headers={'X-Tram': '1', 'Content-Type': 'application/json'})
            try:
                with urllib.request.urlopen(rq, timeout=10) as x:
                    return x.status, json.loads(x.read().decode('utf-8'))
            except urllib.error.HTTPError as e:
                return e.code, e.read().decode('utf-8', 'replace')[:200]

        ghi('một lần gọi cập nhật', goi('/api/cap-nhat') == (200, {'ok': True}))
        r, t = cho(lambda: (lambda p: p if p and p[1].get('phien_ban') == so_moi else None)(ping()), 150)
        ghi('bản mới chạy lên', r, 'sau %.0fs' % t)
        s = tt()
        # người dùng máy này chưa bấm Đã hiểu cho bản mới: bản người đó đã xem phải nhỏ hơn bản mới, và có lời kể cho bản mới
        ghi('bản mới biết người dùng chưa được báo', (s.get('ban_da_xem') or so_moi) < so_moi and str(so_moi) in (s.get('thay_doi') or {}),
            {'ban_da_xem': s.get('ban_da_xem'), 'co_loi_cho_ban_moi': str(so_moi) in (s.get('thay_doi') or {})})
        ghi('bấm Đã hiểu', goi('/api/da-hieu') == (200, {'ok': True}))
        f = os.path.join(cu, 'ban-da-xem.json')
        da = os.path.isfile(f) and json.load(open(f, encoding='utf-8')).get('ban') == so_moi
        ghi('ghi lại và thôi báo', tt().get('ban_da_xem') == so_moi and da)
    finally:
        if da_chay:                     # chưa chạy gì thì không có Bàn Việc thử nào để tắt
            _diet(g)
            time.sleep(3)
            _diet(g)
        shutil.rmtree(g, ignore_errors=True)
        print('dọn xong | thư mục thử còn:', os.path.exists(g), '| cổng 8766 còn:', bool(ping()))
    print('KẾT QUẢ: %d/%d đạt' % (sum(ok), len(ok)))
    return sum(ok), len(ok)


def main(argv=None):
    import argparse
    a = argparse.ArgumentParser(description='Thử một lần cập nhật Bàn Việc từ bản đang phát hành lên bản mới.')
    a.add_argument('exe', nargs='?', default=os.path.join(REPO, 'app', 'build', 'BanViec.exe'), help='BanViec.exe mới')
    a.add_argument('--kho', default=r'C:\Kho', help='kho có Chung\\Claude\\tram và _DAU-NAO\\Nhat-ky (mặc định C:\\Kho); chỉ đọc')
    o = a.parse_args(argv)
    dat, tong = thu(o.exe, o.kho)
    return 0 if dat == tong else 1


if __name__ == '__main__':
    sys.exit(main())
