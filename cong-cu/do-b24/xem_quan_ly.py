# -*- coding: utf-8 -*-
"""Bản xem thử màn Quản lý (B70) cho người duyệt giao diện: Bàn Việc thật dựng trong thư mục tạm (ban_viec_tam.py, không đụng C:\\Kho), đứng sau
một cửa nhỏ ở 127.0.0.1 chèn số liệu mẫu của màn Quản lý vào /api/state. Bấm thao tác (nhắc, đổi hạn, gấp, giao lại, huỷ) là đổi số liệu mẫu
ngay trong bản xem thử, không gửi đi đâu.

  python cong-cu/do-b24/xem_quan_ly.py [--cong 8791]
    http://127.0.0.1:<cong>/#/man/quan-ly        dữ liệu mẫu đầy (6 người, 14 việc, 3 ngày tóm tắt)
    http://127.0.0.1:<cong+1>/#/man/quan-ly      gần trống: 2 người có Bàn Việc, chưa có việc nào (như công ty lúc này)
Ctrl C để tắt.
"""
import argparse
import copy
import datetime
import http.server
import json
import os
import socketserver
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
H = 3600


def ngay(d):
    return (datetime.date.today() + datetime.timedelta(days=d)).isoformat()


def mau_day(now):
    V = []

    def v(ma, ten, den, tt, **o):
        x = dict(ma=ma, ten=ten, tu='Nhân viên A', den=den, phu=[], ung=[], chiu=den, khach='', loai='Hợp đồng', tt=tt, han='', luc=int(now - 20 * H),
                 han_tt='', uu_tien='', so_chuyen=0, ly_do='', nhac_tay=None, cuoi=int(now - H))
        x.update(o)
        V.append(x)
    v('v01', 'Soạn hợp đồng mua phế liệu Thép Tuấn Phát', 'Bình', 'nhan', khach='Thép Tuấn Phát', han=ngay(-1), han_tt='tre', uu_tien='gap',
      nhac_tay={'ai': 'Nhân viên A', 'luc': int(now - 2 * H), 'chu': 'Chiều nay gửi giúp anh nhé'})
    v('v02', 'Báo giá nhôm tháng 12 cho Tân Á', 'Chi', 'nhan', khach='Nhôm Tân Á', loai='Báo giá', han=ngay(1), han_tt='sap')
    v('v03', 'Đối chiếu công nợ tháng 11', 'Dung', 'cho', loai='Công nợ', han=ngay(4), luc=int(now - 3 * H))
    v('v04', 'Phụ lục hợp đồng Nhựa Minh Long', 'Bình', 'tra', khach='Nhựa Minh Long', ly_do='Khách này chị Chi đang giữ, nhờ anh giao lại cho chị Chi.')
    v('v05', 'Biên bản giao hàng xe 51C-123.45', 'Chi', 'nhan', loai='Giấy tờ', so_chuyen=2, han=ngay(3))
    v('v06', 'Hợp đồng mua phế liệu Kim Phát', 'Bình', 'xong', khach='Kim Phát', luc=int(now - 3 * 86400))
    v('v07', 'Tổng hợp phiếu cân tuần này', 'Em', 'nhan', loai='Bàn cân', han=ngay(0), han_tt='sap')
    v('v08', 'Gửi hoá đơn đỏ cho Đồng Nai Metal', 'Dung', 'xem', khach='Đồng Nai Metal', loai='Hoá đơn', han=ngay(2))
    v('v09', 'Hồ sơ đấu thầu sắt vụn KCN Sóng Thần', 'Bình', 'nhan', khach='KCN Sóng Thần', han=ngay(-3), han_tt='tre')
    v('v10', 'Cập nhật bảng giá thu mua đồng', 'Chi', 'nop', loai='Báo giá', han=ngay(5))
    v('v11', 'Thanh lý hợp đồng Inox Hoàng Gia', 'Dung', 'nhan', khach='Inox Hoàng Gia', han=ngay(6))
    v('v12', 'Lịch xe tuần sau', '', 'cho', ung=['Em', 'Dung'], loai='Giấy tờ', luc=int(now - 5 * H))
    v('v13', 'Xác nhận số dư với Thép Việt', 'Chi', 'nhan', khach='Thép Việt', loai='Công nợ', han=ngay(-1), han_tt='tre')
    v('v14', 'Báo cáo tồn kho tháng 11', 'Em', 'xong', loai='Bàn cân', luc=int(now - 86400))
    mo = [x for x in V if x['tt'] in ('cho', 'nhan', 'nop', 'xem')]

    def ng(ten, vai, mo_, cuoi, dr=5, ket='', co=True, lam=(), khach=()):
        g = sorted((x for x in mo if x['den'] == ten), key=lambda x: (x['uu_tien'] != 'gap', x['han'] or '9999'))
        return {'ten': ten, 'vai_tro': vai, 'co_ban': co, 'giu': len(g), 'gap': {k: g[0][k] for k in ('ma', 'ten', 'han', 'uu_tien')} if g else None,
                'cuoi': int(now - cuoi) if co else 0, 'mo': mo_, 'drive': {'nac': dr, 'nac6': dr + (dr >= 3), 'ket': ket, 'luc': int(now - cuoi)} if co else None,
                'ban': 120 if co else 0, 'phu_trach': {'khach': list(khach), 'giay_to': [], 'khu_vuc': []}, 'lam_duoc': list(lam)}
    nguoi = [ng('Nhân viên A', 'Giám đốc', True, 60), ng('Bình', 'Kinh doanh', True, 300, lam=['Hợp đồng'], khach=['Thép Tuấn Phát', 'KCN Sóng Thần']),
             ng('Chi', 'Kế toán', False, 2 * H, lam=['Báo giá', 'Công nợ'], khach=['Nhôm Tân Á']),
             ng('Dung', 'Văn phòng', True, 40 * 60, 3, 'thu-muc', lam=['Hoá đơn', 'Công nợ']), ng('Em', 'Bàn cân', True, 600, lam=['Bàn cân']), ng('Giang', 'Lái xe', False, 0, co=False)]
    tom = [{'ngay': ngay(-i), 'luc': int(now - i * 86400), 'ngan': 'Hôm nay xong 2 việc, giao mới 3. Còn 11 việc mở, 3 việc trễ hạn; Bình giữ 2 việc trễ. Máy của Dung cần giúp với Google Drive.' if i == 1 else '',
            'so': {'xong': 2 - (i > 1), 'moi': 3, 'mo': 11, 'tre': 3, 'giup': 2, 'duyet': 2},
            'dong': ['Xong hôm nay: 2 việc (“Hợp đồng mua phế liệu Kim Phát”, “Báo cáo tồn kho tháng 11”).', 'Giao mới hôm nay: 3 việc.',
                     'Còn mở: 11 việc, trong đó 3 việc trễ hạn.', 'Trễ hạn: “Hồ sơ đấu thầu sắt vụn KCN Sóng Thần”, Bình giữ, hạn %s/%s.' % (ngay(-3)[8:10], ngay(-3)[5:7]),
                     'File chờ duyệt: 2 file.', 'Cần giúp: Dung (máy cần giúp), Bình (2 việc trễ).']} for i in range(1, 4)]
    return {'luc': int(now), 'viec': V, 'nguoi': nguoi, 'cuoi_ngay': tom,
            'nhac_duyet': [{'ban': 'Binh', 'ten': 'HD_ThepTuanPhat_2026-12-09.docx', 'tu': int(now - 26 * H)}],
            'can': {'duyet': [{'ban': 'Binh', 'nguoi': 'Bình', 'ten': 'HD_ThepTuanPhat_2026-12-09.docx', 'tu': int(now - 26 * H)},
                              {'ban': 'Chi', 'nguoi': 'Chi', 'ten': 'BG_NhomTanA_2026-12-10.xlsx', 'tu': int(now - 3 * H)}],
                    'cho_nhan': ['v03', 'v12'], 'tra': ['v04'], 'chuyen_nhieu': ['v05'],
                    'giup': [{'nguoi': 'Dung', 'ban': 'Dung', 'luc': int(now - 40 * 60), 'cau': 'Chưa thấy thư mục công ty trên Google Drive.'}]},
            'chay': {'tong': len(mo), 'sap_han': [x['ma'] for x in mo if x['han_tt'] == 'sap'], 'tre_han': [x['ma'] for x in mo if x['han_tt'] == 'tre']}}


def mau_trong(now):
    rong = {'ban': 0, 'phu_trach': {'khach': [], 'giay_to': [], 'khu_vuc': []}, 'lam_duoc': []}
    nguoi = [dict(rong, ten='Nhân viên A', vai_tro='Giám đốc', co_ban=True, giu=0, gap=None, cuoi=int(now - 60), mo=True, drive={'nac': 5, 'nac6': 6, 'ket': ''}, ban=120),
             dict(rong, ten='Nhân viên D', vai_tro='Kế toán', co_ban=True, giu=0, gap=None, cuoi=int(now - 3 * H), mo=False, drive={'nac': 3, 'nac6': 3, 'ket': 'chia-se'}, ban=119,
                  lam_duoc=['Hợp đồng', 'Công nợ'])]
    nguoi.append(dict(rong, ten='Nhân viên F', vai_tro='Kỹ thuật', co_ban=True, giu=0, gap=None, cuoi=int(now - 20 * 60), mo=True, drive={'nac': 1, 'nac6': 1, 'ket': 'chay'}, ban=121))
    nguoi += [dict(rong, ten=t, vai_tro=r, co_ban=False, giu=0, gap=None, cuoi=0, mo=False, drive=None)
              for t, r in (('Nhân viên B', 'Kinh doanh'), ('Nhân viên E', 'Văn phòng'), ('Nhân viên C', 'Bàn cân'))]
    # tóm tắt của một ngày chưa có việc nào, đúng các câu bang_quan_ly.tom_tat_ngay viết ra (màn phải gọn lại, không bày bốn số 0)
    tom = [{'ngay': ngay(0), 'luc': int(now - H), 'ngan': 'Hôm nay chưa có việc nào xong và không có việc mới. Không còn việc nào mở. Máy của Nhân viên F đang cần giúp.',
            'so': {'xong': 0, 'moi': 0, 'mo': 0, 'tre': 0, 'giup': 1, 'duyet': 0},
            'dong': ['Xong hôm nay: chưa có việc nào.', 'Giao mới hôm nay: không có.', 'Còn mở: 0 việc.', 'Cần giúp: Nhân viên F (máy cần giúp).']}]
    return {'luc': int(now), 'viec': [], 'nguoi': nguoi, 'cuoi_ngay': tom, 'nhac_duyet': [],
            'can': {'duyet': [], 'cho_nhan': [], 'tra': [], 'chuyen_nhieu': [],
                    'giup': [{'nguoi': 'Nhân viên F', 'ban': 'NhanvienF', 'luc': int(now - 20 * 60), 'cau': 'Google Drive trên máy chưa mở.'}]},
            'chay': {'tong': 0, 'sap_han': [], 'tre_han': []}}


def ds_cua(ql, ten):
    """Trả lời giao_ds mẫu của người giao. B73: mỗi người kèm máy đang mở, mảng phụ trách, loại việc làm được; việc đã giao dựng từ các
    dòng việc của bảng (việc chưa nhận thì chưa ai xem, trừ việc gửi nhiều người: người đầu đã xem)."""
    def muc(x):
        da = x['tt'] != 'cho'
        return dict(x, kieu='ai_truoc' if x['ung'] else 'mot', tieu_de=x['ten'], noi_dung=x['ten'], nhan={x['den']: x['luc'] + 1800} if da and x['den'] else {},
                    thay={n: x['luc'] + 600 for n in ([x['den']] if da and x['den'] else x['ung'][:1])}, ghi_chu='', sdt='', tep='', ten_tep='', doi=0, nhac={},
                    ket=None, ket_cu=[], lan=0, chuyen=None, sua=0, phai_xem=False, bo_sung=[], phan={}, lich=[], xem=[], chuyen_nhieu='', ban_ron='')
    return {'bat': True, 'ten': ten, 'cao_nhat': True, 'quan_ly': True, 'tu_giao': False, 'claude': False, 'loai_viec': [], 'luc': ql['luc'],
            'nguoi': [{k: p[k] for k in ('ten', 'co_ban', 'vai_tro', 'mo', 'phu_trach', 'lam_duoc')} for p in ql['nguoi']],
            'cua_toi': [], 'cung_lam': [], 'da_giao': [muc(x) for x in ql['viec'] if x['tu'] == ten], 'theo_doi': []}


def tinh_lai(ql):
    mo = [x for x in ql['viec'] if x['tt'] in ('cho', 'nhan', 'nop', 'xem')]
    ql['chay'] = {'tong': len(mo), 'sap_han': [x['ma'] for x in mo if x['han_tt'] == 'sap'], 'tre_han': [x['ma'] for x in mo if x['han_tt'] == 'tre']}
    ql['can']['cho_nhan'] = [x['ma'] for x in mo if x['tt'] == 'cho']
    ql['can']['tra'] = [x['ma'] for x in ql['viec'] if x['tt'] == 'tra']
    ql['can']['chuyen_nhieu'] = [x['ma'] for x in mo if x['so_chuyen'] >= 2]
    for p in ql['nguoi']:
        g = sorted((x for x in mo if x['den'] == p['ten']), key=lambda x: (x['uu_tien'] != 'gap', x['han'] or '9999'))
        p['giu'], p['gap'] = len(g), ({k: g[0][k] for k in ('ma', 'ten', 'han', 'uu_tien')} if g else None)


def bam(ql, d):
    v = next((x for x in ql['viec'] if x['ma'] == d.get('ma')), None)
    if not v:
        return {'error': 'Không thấy việc này.'}
    l, now = d.get('lenh'), int(time.time())
    if l == 'nhac':
        v['nhac_tay'] = {'ai': 'Nhân viên A', 'luc': now, 'chu': d.get('chu') or 'Nhắc bạn làm việc này.'}
    elif l == 'uu_tien':
        v['uu_tien'] = 'gap' if d.get('muc') == 'gap' else ''
    elif l == 'sua':
        v['han'] = d.get('han') or ''
        h = v['han']
        v['han_tt'] = '' if not h else 'tre' if h < ngay(0) else 'sap' if h <= ngay(1) else ''
    elif l == 'huy':
        v['tt'], v['ly_do'] = 'huy', d.get('ly_do') or ''
    elif l == 'giao_lai':
        v.update(den=d.get('cho') or '', chiu=d.get('cho') or '', tt='cho', ung=[], so_chuyen=0, ly_do='')
    tinh_lai(ql)
    return {'msg': 'Đã ghi.'}


def tin_cua(ql, day):
    """B73: phần nhắn tin của bản xem thử: lõi tin nhắn thật của Bàn Việc (tram/tin_nhan.py) nói với máy chủ mẫu trong bộ nhớ (tin_mau.py)."""
    sys.path[:0] = [HERE, os.path.join(HERE, '..', '..', 'tram')]
    import tin_mau
    import tin_nhan
    m = tin_mau.mau() if day else tin_mau.MayChuMau(nguoi=[(p['ten'], p['vai_tro'], p['co_ban'], p['mo']) for p in ql['nguoi'][1:]])
    return tin_nhan.TinNhan(tempfile.mkdtemp(prefix='xem-tn-'), gui=m.kenh)


def cua(cong, goc_url, ql, tn=None):
    khoa = threading.Lock()

    class Cua(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _qua(self, than=None):
            req = urllib.request.Request(goc_url + self.path.lstrip('/'), data=than, method=self.command,
                                         headers={k: v for k, v in self.headers.items() if k.lower() in ('content-type', 'x-tram', 'x-ten', 'cookie')})
            try:
                r = urllib.request.urlopen(req, timeout=30)
                code, hd, b = r.status, r.headers, r.read()
            except urllib.error.HTTPError as e:
                code, hd, b = e.code, e.headers, e.read()
            return code, hd, b

        def _tra(self, code, b, kieu='application/json; charset=utf-8'):
            self.send_response(code)
            self.send_header('Content-Type', kieu)
            self.send_header('Content-Length', str(len(b)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            code, hd, b = self._qua()
            if self.path.startswith('/api/state') and code == 200:
                j = json.loads(b)
                with khoa:
                    t = j.setdefault('tram', {})
                    t['giao'] = {'ds': ds_cua(ql, 'Nhân viên A'), 'ql': copy.deepcopy(ql), 'cho_gui': [], 'tra': []}
                    t.setdefault('bo_file', {})['san'] = True
                    t['noi'] = {'tt': 'noi'}           # bản thử không có kênh mạng thật: chip trên cùng giữ "Đã kết nối"
                    t.pop('vang', None)                # bàn mẫu không ai ngồi nên tự sang "tạm vắng"; bản thử bỏ cho chip không báo mất nối
                    t['duyet'] = t.get('duyet') or {'ds': [], 'so_lay': []}
                    if tn:
                        t['tin'] = tn.tom()
                b = json.dumps(j, ensure_ascii=False).encode('utf-8')
            self._tra(code, b, hd.get('Content-Type', 'application/octet-stream'))

        def do_POST(self):
            n = int(self.headers.get('Content-Length') or 0)
            than = self.rfile.read(n) if n else b''
            if self.path.startswith('/api/giao-viec'):
                j = json.loads(than or b'{}')
                with khoa:
                    r = bam(ql, j.get('d') or {}) if j.get('loai') == 'giao_bam' else {'ok': True}
                return self._tra(200, json.dumps(r, ensure_ascii=False).encode('utf-8'))
            if tn and self.path.startswith('/api/tin-nhan'):       # như cổng thật trong tram/giao_dien.py
                j = json.loads(than or b'{}')
                r = tn.hoi(j.get('loai'), j.get('d'))
                return self._tra(200, json.dumps({'loi': r['error']} if r.get('error') else dict(r, ok=True), ensure_ascii=False).encode('utf-8'))
            code, hd, b = self._qua(than)
            self._tra(code, b, hd.get('Content-Type', 'application/json'))

    class Sv(socketserver.ThreadingMixIn, http.server.HTTPServer):
        daemon_threads = True
    sv = Sv(('127.0.0.1', cong), Cua)
    threading.Thread(target=sv.serve_forever, daemon=True).start()
    return sv


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cong', type=int, default=8791)
    a = ap.parse_args()
    goc = tempfile.mkdtemp(prefix='xem-ql-')
    p = subprocess.Popen([sys.executable, os.path.join(HERE, 'ban_viec_tam.py'), '--goc', os.path.join(goc, 'ban')], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    dau = json.loads(p.stdout.readline())
    now = time.time()
    day, trong = mau_day(now), mau_trong(now)
    cua(a.cong, dau['url'], day, tin_cua(day, True))
    cua(a.cong + 1, dau['url'], trong, tin_cua(trong, False))
    print('day:   http://127.0.0.1:%d/#/man/quan-ly' % a.cong)              # chữ ASCII: cửa sổ cmd tiếng Anh in được
    print('trong: http://127.0.0.1:%d/#/man/quan-ly' % (a.cong + 1), flush=True)
    try:
        while p.poll() is None:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        p.stdin.close()
        p.wait(10)


if __name__ == '__main__':
    main()
