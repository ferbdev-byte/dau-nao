# -*- coding: utf-8 -*-
"""Bàn Việc dựng trong tiến trình cho bài Host đo B24 (research R-05, analyze-1 C2): do.mjs và chup.mjs gọi tệp này, không chạy tay.

Làm như GiaoDien.ban_viec của tests/test_giao_dien.py: thư mục làm việc tạm mang hộp thư mẫu tests/mau-hop-thu, cổng ngẫu nhiên ở
127.0.0.1, một phiên đã đăng nhập bằng mật khẩu mẫu. Không chạy BanViec.exe, không đọc Syncthing, Startup hay Desktop của máy, không trỏ
vào kho thật: mọi thứ nằm trong --goc, APPDATA và LOCALAPPDATA trỏ vào đó.

  python ban_viec_tam.py --goc <thư mục tạm> [--lon] [--moi] [--khoa]
    --lon  bộ hộp thư lớn của FR-033 CHK021: 5.000 phiếu viec-xong, 200 dang-lam, 50 viec-moi; bảng Drive 4.000 file; 20 hồ sơ × 200 file.
    --moi  bật giao diện bản 60 (ban-viec.html) cho bàn này, như máy chủ ghi giao_dien: moi trong ban-nay.json.

In một dòng JSON {url, bo} khi sẵn sàng. Mỗi dòng "cpu" vào stdin thì in {"cpu": giây CPU của tiến trình này}. Đóng stdin là thoát.
"""
import argparse
import json
import os
import shutil
import sys
import threading
import time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # gốc repo
MK_RIENG = 'mat-khau-mau-cua-lan'      # mật khẩu mẫu trong tests/mau-hop-thu/_hop-thu/mat-khau, chỉ dùng trong kiểm thử
SO = {'viec-xong': 5000, 'dang-lam': 200, 'viec-moi': 50, 'drive': 4000, 'ho_so': 20, 'tep_moi_ho': 200}


def viet(p, text):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(text)


def sinh_lon(nha, now):
    """Bộ hộp thư dùng lâu, dữ liệu mẫu sinh ra (FR-033 CHK021). Trả về số đếm thật trên đĩa."""
    hop = os.path.join(nha, '_hop-thu')
    tac_nhan = ('claude-1', 'claude-2')
    for ngan, so in (('viec-xong', SO['viec-xong']), ('dang-lam', SO['dang-lam']), ('viec-moi', SO['viec-moi'])):
        for i in range(so):
            ma = time.strftime('%Y%m%d-%H%M%S', time.localtime(now - i * 600)) + '-%04x' % i
            thu = os.path.join(hop, ngan) if ngan == 'viec-moi' else os.path.join(hop, ngan, tac_nhan[i % 2])
            kq = '\n## Kết quả\nĐã rà %d dòng sổ mẫu, không thấy chênh lệch. Ghi chú ở So-mau\\ghi-chu-%04d.docx.\n' % (i % 90 + 10, i) if ngan == 'viec-xong' else ''
            p = os.path.join(thu, ma + '.md')
            viet(p, '---\ngiao-thuc: 1\nid: %s\ncho: NhanvienD\ntu: trung-tam\nluc: %s\n---\nPhiếu mẫu số %d: rà hợp đồng mua bán phế liệu mẫu, đánh dấu điều khoản giao hàng.\n%s'
                 % (ma, time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(now - i * 600)), i, kq))
            os.utime(p, (now - i * 600, now - i * 600))
    ngan3 = ('lam', 'cho', 'xong')
    tep = [{'ma': 'B24DoTep%06d' % i, 'ten': 'HD_KhachMau%02d_Phu-luc-%03d_2026-11-%02d.docx' % (i // SO['tep_moi_ho'], i % SO['tep_moi_ho'], i % 28 + 1),
            'ngan': ngan3[i % 3], 'tu': int(now) - i * 300} for i in range(SO['drive'])]
    ban_nay = os.path.join(hop, 'ban-nay.json')
    with open(ban_nay, encoding='utf-8') as f:
        bn = json.load(f)
    bn['drive'] = {'tep': tep, 'nhac': [], 'ke': []}
    viet(ban_nay, json.dumps(bn, ensure_ascii=False, separators=(',', ':')))
    assert os.path.getsize(ban_nay) <= 500000, 'ban-nay.json vượt 500.000 byte: Bàn Việc sẽ bỏ qua cả tệp, phép đo sai'
    ho = {}
    for h in range(SO['ho_so']):
        ma = 'HS-%04d' % (h + 1)
        ds = tep[h * SO['tep_moi_ho']:(h + 1) * SO['tep_moi_ho']]
        ho[ma] = {'ten': 'Hợp đồng khách mẫu %02d' % h, 'kieu': 'duyet' if h % 2 else 'viec', 'mo': int(now) - 86400 * (h + 1),
                  'tep': [{'ma': t['ma'], 'ten': t['ten'], 'o': t['ngan']} for t in ds], 'bo': [], 'doi': [[int(now) - 86400 * (h + 1), 'Bạn mở hồ sơ %s.' % ma]]}
    viet(os.path.join(hop, 'ho-so.json'), json.dumps({'v': 1, 'ke': SO['ho_so'], 'ho': ho}, ensure_ascii=False))
    dem = {k: sum(len([f for f in fs if f.endswith('.md')]) for _, _, fs in os.walk(os.path.join(hop, k))) for k in ('viec-xong', 'dang-lam', 'viec-moi')}
    dem.update(drive=len(tep), ho_so=len(ho), tep_moi_ho=min(len(x['tep']) for x in ho.values()), ban_nay_byte=os.path.getsize(ban_nay))
    for k in ('viec-xong', 'dang-lam', 'viec-moi', 'drive', 'ho_so', 'tep_moi_ho'):
        assert dem[k] >= SO[k], 'bộ dữ liệu thiếu %s: %s < %s' % (k, dem[k], SO[k])     # plan được tăng, không được giảm
    return dem


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--goc', required=True)
    ap.add_argument('--lon', action='store_true')
    ap.add_argument('--moi', action='store_true')
    ap.add_argument('--khoa', action='store_true', help='chưa đăng nhập: trang dừng ở màn khoá')
    a = ap.parse_args()
    goc = os.path.abspath(a.goc)
    if os.path.normcase(goc).startswith(os.path.normcase('C:\\Kho')) or os.path.normcase(goc).startswith(os.path.normcase(GOC)):
        sys.exit('không dựng Bàn Việc đo trong kho thật hay trong repo: chọn một thư mục tạm')
    if os.path.exists(goc) and os.listdir(goc):
        sys.exit('thư mục tạm phải trống: ' + goc)
    os.makedirs(goc, exist_ok=True)
    os.environ.update(APPDATA=os.path.join(goc, 'appdata'), LOCALAPPDATA=os.path.join(goc, 'localappdata'))
    os.startfile = lambda *x, **k: None          # không bao giờ mở cửa sổ thật (Explorer, trình duyệt) trên máy đang đo
    import webbrowser
    webbrowser.open = webbrowser.open_new = webbrowser.open_new_tab = lambda *x, **k: True
    sys.path.insert(0, os.path.join(GOC, 'van-phong'))
    import importlib.util
    spec = importlib.util.spec_from_file_location('tram', os.path.join(GOC, 'tram', 'tram.py'))
    tram = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tram)
    sys.modules['tram'] = tram
    sys.path.insert(0, os.path.join(GOC, 'tram'))
    import giao_dien
    import khoa
    from thienkhu import tai_khoan
    tai_khoan.VONG = 100000

    kho = os.path.join(goc, 'Kho')
    nha = os.path.join(kho, 'Nhan-vien', 'NhanvienD')
    shutil.copytree(os.path.join(GOC, 'tests', 'mau-hop-thu', '_hop-thu'), os.path.join(nha, '_hop-thu'), copy_function=shutil.copyfile,
                    ignore=shutil.ignore_patterns('cap-nhat'))
    for rel in ('Tai-lieu-nhan/Hop-dong-mua-ban-mau.docx', 'Tai-lieu-nhan/Bien-ban-giao-hang-mau.pdf', 'Gui-len/Phieu-can-mau.pdf'):
        viet(os.path.join(nha, *rel.split('/')), 'x' * 3000)
    now = time.time()
    bo = {'ten': 'lon' if a.lon else 'mau'}
    if a.lon:
        bo.update(sinh_lon(nha, now))
    if a.moi:
        p = os.path.join(nha, '_hop-thu', 'ban-nay.json')
        with open(p, encoding='utf-8') as f:
            bn = json.load(f)
        bn['giao_dien'] = 'moi'
        viet(p, json.dumps(bn, ensure_ascii=False, separators=(',', ':')))
    chung = os.path.join(kho, 'Chung', 'Claude')
    giao_dien.S.update(thu_muc=nha, chung=chung, tac_nhan=[{'ten': 'claude-1', 'vai': '', 'nguon': 'claude'}, {'ten': 'claude-2', 'vai': 'doi-chieu', 'nguon': 'claude'}],
                       luong=[], ten='NhanvienD', ban_moi=False, bat_dau=now)
    vp = giao_dien.van_phong_trong()
    vp.pop('_tuoi', None)
    viet(os.path.join(chung, 'trang-thai.json'), json.dumps(vp, ensure_ascii=False))
    tai_khoan.doi(kho, 'NhanvienD', now, quyen=[])
    ma, loi = khoa.dang_nhap(nha, MK_RIENG)
    if loi:
        sys.exit('không đăng nhập được bằng mật khẩu mẫu: ' + loi)
    if not a.khoa:
        giao_dien.H._ma_phien = lambda h: ma     # trình duyệt đo không mang cookie: coi mọi yêu cầu là của phiên này
    sv = giao_dien.Sv(('127.0.0.1', 0), giao_dien.H)
    threading.Thread(target=sv.serve_forever, daemon=True).start()
    print(json.dumps({'url': 'http://127.0.0.1:%d/' % sv.server_address[1], 'bo': bo}, ensure_ascii=False), flush=True)
    for dong in sys.stdin:
        if dong.strip() == 'cpu':
            t = os.times()
            print(json.dumps({'cpu': t.user + t.system}), flush=True)
    sv.shutdown()
    sv.server_close()


if __name__ == '__main__':
    main()
