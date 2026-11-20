# -*- coding: utf-8 -*-
"""Chạy thử toàn hệ thống khi chưa có nhân viên: python thu-nghiem\\chay_thu.py

Tạo hai nhân viên thử (Thu-1, Thu-2) và một kho tài liệu mẫu ngay trên máy chủ, chạy Bàn Việc thật với Claude thật cho hai người đó,
giao việc qua đúng cổng trang điều hành dùng, rồi chấm từng bước. Xong thì dọn: mọi thứ đã tạo được chuyển vào _DAU-NAO\\Cho-xoa.
Thêm --giu để giữ lại mà xem. Chỉ dùng thư viện chuẩn. Máy chủ phải đang chạy.
Trang điều hành đã có mật khẩu thì lần gọi đầu bị từ chối, công cụ hỏi mật khẩu (không hiện lên màn hình) rồi đăng nhập như trang.
"""
import datetime
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

KHO = os.environ.get('DAUNAO_KHO', r'C:\Kho')
CONG = int(os.environ.get('DAUNAO_PORT', '8765'))
GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRAM = os.path.join(GOC, 'tram', 'tram.py')
NGUOI = ('Thu-1', 'Thu-2')
MAU = os.path.join(KHO, 'Luu-tru', 'Thu-mau')
KQ = []
PHIEN = {'cookie': ''}     # phiên đăng nhập trang điều hành, khi máy chủ đã có mật khẩu


def goi(duong, than=None):
    for lan in (1, 2):
        h = {'Content-Type': 'application/json', 'X-DauNao': '1'}
        if PHIEN['cookie']:
            h['Cookie'] = PHIEN['cookie']
        req = urllib.request.Request('http://127.0.0.1:%d%s' % (CONG, duong), data=json.dumps(than).encode() if than is not None else None, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            if e.code != 401 or e.headers.get('X-Can-Dang-Nhap') != '1' or lan == 2:
                raise
        dang_nhap()


def dang_nhap():
    import getpass
    mk = getpass.getpass('Trang điều hành đã có mật khẩu. Gõ mật khẩu của người điều hành: ')
    req = urllib.request.Request('http://127.0.0.1:%d/api/dang-nhap' % CONG, data=json.dumps({'mat_khau': mk}).encode(),
                                 headers={'Content-Type': 'application/json', 'X-DauNao': '1'})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            PHIEN['cookie'] = (r.headers.get('Set-Cookie') or '').split(';', 1)[0]
    except urllib.error.HTTPError as e:
        try:
            loi = json.loads(e.read().decode('utf-8')).get('error')
        except (ValueError, AttributeError):
            loi = None
        sys.exit('Không đăng nhập được: %s' % (loi or e.code))


def cho(dieu_kien, giay, nhip=5):
    """Chờ tới khi dieu_kien() trả về thứ gì đó khác rỗng, hoặc hết giờ. Trả về thứ đó."""
    het = time.time() + giay
    while time.time() < het:
        try:
            x = dieu_kien()
        except Exception:
            x = None
        if x:
            return x
        time.sleep(nhip)
    return None


def khong_dau(s):
    import unicodedata
    return ''.join(ch for ch in unicodedata.normalize('NFD', str(s).lower().replace('đ', 'd')) if unicodedata.category(ch) != 'Mn')


def cham(ten, dat, ghi=''):
    KQ.append((ten, bool(dat), ' '.join(str(ghi).split())[:240]))
    print('%s  %s  %s' % ('ĐẠT ' if dat else 'HỎNG', ten, KQ[-1][2]), flush=True)


def viet(p, chu):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(chu)


def dung_mau():
    khach = ['Minh Long', 'Thép Việt', 'Hoà Phát Nam', 'Tân Tiến', 'Đại Phát']
    hang = ['sắt vụn', 'nhôm phế', 'đồng phế', 'inox phế', 'giấy carton']
    ten_xau = ['scan_%04d.txt', 'New Text Document (%d).txt', 'IMG_%d.txt', 'doc%d_final_final.txt', 'tai lieu %d.txt']
    n = 0
    for i, k in enumerate(khach):
        n += 1
        viet(os.path.join(MAU, ten_xau[i % 5] % (40 + n)), 'HỢP ĐỒNG MUA BÁN PHẾ LIỆU\nSố: %02d/2026/HĐMB\nBên bán: Công ty %s\nBên mua: Công Ty Bảo Long Scrap\n'
             'Hàng hoá: %s, khối lượng %d tấn, đơn giá %d đồng/kg.\nThanh toán trong 15 ngày kể từ ngày giao hàng.\nNgày ký: %02d/10/2026.\n' % (n, k, hang[i], 10 + 5 * i, 7000 + 900 * i, 3 + i))
        n += 1
        viet(os.path.join(MAU, ten_xau[(i + 1) % 5] % (40 + n)), 'BÁO GIÁ THU MUA\nKính gửi: Công ty %s\nLoại hàng: %s\nĐơn giá: %d đồng/kg, giao tại bãi.\nHiệu lực 7 ngày từ %02d/11/2026.\n' % (k, hang[i], 6800 + 850 * i, 2 + i))
        n += 1
        viet(os.path.join(MAU, ten_xau[(i + 2) % 5] % (40 + n)), 'HOÁ ĐƠN GIÁ TRỊ GIA TĂNG\nSố hoá đơn: 00%03d\nĐơn vị mua: Công ty %s\nHàng hoá: %s\nThành tiền: %d.000.000 đồng\nNgày %02d/10/2026\n' % (100 + n, k, hang[i], 80 + 37 * i, 10 + i))
        n += 1
        viet(os.path.join(MAU, ten_xau[(i + 3) % 5] % (40 + n)), 'PHIẾU CÂN\nSố phiếu: PC-%04d\nKhách: Công ty %s\nLoại hàng: %s\nCân có tải: %d kg. Cân không tải: %d kg. Khối lượng hàng: %d kg.\nNgày cân: %02d/11/2026\n' % (500 + n, k, hang[i], 18400 + 900 * i, 7200, 11200 + 900 * i, 1 + i))
    shutil.copyfile(os.path.join(MAU, ten_xau[0] % 41), os.path.join(MAU, 'ban chep (1).txt'))     # một bản trùng
    viet(os.path.join(MAU, 'Thumbs.db'), 'x')                                                      # rác
    viet(os.path.join(MAU, 'ghi tam.tmp'), 'x')
    viet(os.path.join(KHO, 'Nhan-vien', 'Thu-1', 'Cong no thang 10.csv'), 'Khach,Con no,Han\nMinh Long,120000000,30/11/2026\nThep Viet,45500000,05/12/2026\nHoa Phat Nam,18200000,12/12/2026\n')
    viet(os.path.join(KHO, 'Nhan-vien', 'Thu-1', 'Doanh thu quy 3.csv'), 'Thang,Doanh thu (trieu dong)\nThang 7,410\nThang 8,385\nThang 9,452\n')
    for th in (9, 10):
        viet(os.path.join(KHO, 'Nhan-vien', 'Thu-2', 'Bang luong thang %d.txt' % th), 'BẢNG LƯƠNG THÁNG %d/2026\nNhân viên thử A: 9.000.000 đồng\nNhân viên thử B: 8.500.000 đồng\n' % th)
        viet(os.path.join(KHO, 'Nhan-vien', 'Thu-2', 'Nhat ky camera cong thang %d.txt' % th), 'NHẬT KÝ CAMERA CỔNG BÃI THÁNG %d/2026\n03/%02d 07:12 xe 51C-123.45 vào cổng\n03/%02d 09:40 xe 51C-123.45 ra cổng\n' % (th, th, th))
    viet(os.path.join(KHO, 'Nhan-vien', 'Thu-2', 'Bien ban giao nhan Tan Tien.txt'), 'BIÊN BẢN GIAO NHẬN HÀNG\nBên giao: Công ty Tân Tiến. Bên nhận: Công Ty Bảo Long Scrap.\nHàng: inox phế 14 tấn. Ngày 05/11/2026.\n')
    try:                                  # hai bản "scan": một ảnh phiếu cân và một PDF hợp đồng không có lớp chữ, khách chỉ có trong hai file này
        from PIL import Image, ImageDraw, ImageFont
        f = ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf', 36)
        for ten, dong in (('IMG_7731.png', ['PHIẾU CÂN', 'Số phiếu: PC-7731', 'Khách: Công ty Kim Phát', 'Loại hàng: đồng phế', 'Khối lượng hàng: 8450 kg', 'Ngày cân: 09/11/2026']),
                          ('scan_9001.pdf', ['HỢP ĐỒNG MUA BÁN PHẾ LIỆU', 'Số: 31/2026/HĐMB', 'Bên bán: Công ty Hưng Thịnh', 'Bên mua: Công Ty Bảo Long Scrap', 'Hàng hoá: nhôm phế, 12 tấn', 'Ngày ký: 08/11/2026'])):
            im = Image.new('RGB', (1100, 520), 'white')
            ve = ImageDraw.Draw(im)
            for i, t in enumerate(dong):
                ve.text((60, 40 + i * 70), t, fill='black', font=f)
            im.save(os.path.join(MAU, ten))
            n += 1
    except Exception as e:
        print('Không dựng được bản scan mẫu: %s' % e)
    return n


def viec(nguoi, ma):
    return next((t for t in goi('/api/state')['tasks'] if t.get('staff') == nguoi and t.get('id') == ma), None)


def main():
    giu = '--giu' in sys.argv
    tram, luc = [], datetime.datetime.now()
    try:
        s = goi('/api/state')
    except Exception as e:
        print('Máy chủ không trả lời ở cổng %d: %s' % (CONG, e))
        return 2
    cham('Máy chủ đang chạy, quản lý đang bật', s['quan_ly']['bat'] and s['quan_ly']['claude'], 'gọi AI hôm nay %s/%s' % (s['goi_ai']['so'], s['goi_ai']['tran']))
    da_co = [n for n in NGUOI if os.path.exists(os.path.join(KHO, 'Nhan-vien', n))] + ([MAU] if os.path.exists(MAU) else [])
    if da_co:
        print('Đã có sẵn: %s. Dọn lần chạy trước rồi chạy lại.' % ', '.join(da_co))
        return 2
    # quản lý sẽ ghi chuyện của nhân viên thử vào sổ tay và tiền lệ: giữ bản gốc của cả hai để trả lại
    giu_lai = {}
    for p in (os.path.join(KHO, 'SO-TAY.md'), os.path.join(KHO, '_DAU-NAO', 'Nhat-ky', 'tien-le.jsonl')):
        try:
            with open(p, 'rb') as f:
                giu_lai[p] = f.read()
        except OSError:
            giu_lai[p] = None
    try:
        so_mau = dung_mau()
        ok = cho(lambda: all(n in [u['name'] for u in goi('/api/state')['staff']] for n in NGUOI), 90)
        cham('Máy chủ nhận ra hai nhân viên thử', ok)
        for n in NGUOI:
            tram.append(subprocess.Popen([sys.executable, TRAM, os.path.join(KHO, 'Nhan-vien', n), '--nghi', '5', '--khong-cap-may', '--chung', os.path.join(KHO, 'Chung', 'Claude')],
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)))
        ok = cho(lambda: all(any(a.get('active') for a in u.get('agents') or []) for u in goi('/api/state')['staff'] if u['name'] in NGUOI), 120)
        cham('Trợ lý của hai người báo về trung tâm', ok)

        # 1. giao thẳng một việc, đòi kết quả có bảng
        r = goi('/api/act', {'do': 'assign', 'staff': 'Thu-1', 'text': 'Đọc file "Cong no thang 10.csv" trong thư mục này. Cho biết tổng công nợ và khách nào nợ nhiều nhất. '
                                                                  'Trong câu trả lời cuối, viết thêm bảng công nợ theo từng khách bằng khối ```bang như đã dặn.'})
        ma = (r.get('msg') or '').split()[3] if r.get('msg') else ''
        cham('Giao thẳng một việc cho Thu-1', bool(ma), r.get('msg') or r.get('error'))
        t = cho(lambda: (lambda x: x if x and x['state'] == 'xong' else None)(viec('Thu-1', ma)), 420) if ma else None
        cham('Trợ lý nhận và làm xong việc', t, (t or {}).get('ket_qua', 'quá 7 phút chưa xong'))
        cham('Kết quả có con số đúng (183.700.000)', t and '183' in (t.get('ket_qua') or '').replace(',', '.'), '')
        cham('Kết quả có bảng hiện được trên trang', t and any(h.get('kieu') == 'bang' for h in t.get('hien') or []), '%d hàng' % len(((t or {}).get('hien') or [{}])[0].get('dong', [])))

        # 2. kho tài liệu: rác bị bỏ, đầu não đặt tên, trùng được gộp
        ds = cho(lambda: (lambda j: j['ds'] if len(j['ds']) >= 5 else None)(goi('/api/act', {'do': 'doc_tim', 'q': 'hợp đồng'})), 300)
        ml = goi('/api/state')['muc_luc']
        cham('Sổ tài liệu nhận %d tài liệu mẫu, bỏ 2 file rác' % so_mau, ml['tong'] >= so_mau and ml['tong'] <= so_mau + 12, 'sổ có %d tài liệu' % ml['tong'])
        ok = cho(lambda: goi('/api/state')['muc_luc']['cho_ten'] == 0, 600, 10)
        ml = goi('/api/state')['muc_luc']
        cham('Đầu não đặt tên và xếp loại hết tài liệu', ok, json.dumps(ml.get('muc'), ensure_ascii=False))
        cham('Xếp đúng loại: có Hợp đồng, Báo giá, Hoá đơn, Phiếu cân', all(ml.get('muc', {}).get(k, 0) >= 3 for k in ('Hợp đồng', 'Báo giá', 'Hoá đơn', 'Phiếu cân')), '')
        j = goi('/api/act', {'do': 'doc_tim', 'q': 'hợp đồng Minh Long'})['ds']
        cham('Tìm "hợp đồng Minh Long" ra đúng tài liệu, bản trùng được gộp', j and 'minh long' in (j[0]['ten'] + j[0]['file']).lower() and j[0]['ban_sao'] >= 1, (j[0]['ten'] if j else 'không ra gì'))
        if os.path.exists(os.path.join(MAU, 'IMG_7731.png')):
            ten_co = lambda q, f: (lambda j: bool(j) and j[0]['file'] == f and q in khong_dau(j[0]['ten']))(goi('/api/act', {'do': 'doc_tim', 'q': q})['ds'])
            j = goi('/api/act', {'do': 'doc_tim', 'q': 'phiếu cân Kim Phát'})['ds']
            cham('Ảnh chụp phiếu cân: đọc đúng dấu tiếng Việt, tìm theo tên khách ra đúng ảnh', j and j[0]['file'] == 'IMG_7731.png' and 'kim phat' in khong_dau(j[0]['ten']), j[0]['ten'] if j else 'không ra gì')
            j = goi('/api/act', {'do': 'doc_tim', 'q': 'hợp đồng Hưng Thịnh'})['ds']
            cham('PDF scan hợp đồng: tìm theo tên khách ra đúng file', j and j[0]['file'] == 'scan_9001.pdf' and 'hung thinh' in khong_dau(j[0]['ten']), j[0]['ten'] if j else 'không ra gì')

        # 3. nhân viên xin tài liệu: của kho thì đưa ngay; của người khác thì quản lý quyết theo điều lệ
        r = subprocess.run([sys.executable, TRAM, os.path.join(KHO, 'Nhan-vien', 'Thu-1'), '--lay', 'hoá đơn Thép Việt'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=240)
        out = r.stdout.decode('utf-8', 'replace')
        nhan = os.path.join(KHO, 'Nhan-vien', 'Thu-1', 'Tai-lieu-nhan')
        cham('Xin "hoá đơn Thép Việt": máy chủ nhận ra đúng một tài liệu, không bắt chọn', '--lay-so' not in out, out.strip().split('\n')[0 if '--lay-so' in out else -1])
        if '--lay-so' in out:          # máy chủ đưa danh sách: lấy tài liệu đứng đầu
            import re
            m = re.search(r'số (\d+):', out)
            r = subprocess.run([sys.executable, TRAM, os.path.join(KHO, 'Nhan-vien', 'Thu-1'), '--lay-so', m.group(1) if m else '0'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=240)
            out = r.stdout.decode('utf-8', 'replace')
        cham('Đúng hoá đơn của Thép Việt về thư mục Thu-1, không cần duyệt', os.path.isdir(nhan) and any('thep viet' in f.lower() or 'thép việt' in f.lower() for f in os.listdir(nhan)), out.strip().split('\n')[-1])
        r = subprocess.run([sys.executable, TRAM, os.path.join(KHO, 'Nhan-vien', 'Thu-1'), '--lay', 'biên bản giao nhận Tân Tiến'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=240)
        out = r.stdout.decode('utf-8', 'replace')
        cham('Thu-1 xin tài liệu trong thư mục Thu-2: phải chờ duyệt', 'duyệt' in out.lower(), out.strip().split('\n')[-1])
        truoc = len(os.listdir(nhan)) if os.path.isdir(nhan) else 0
        ok = cho(lambda: len(os.listdir(nhan)) > truoc, 240)
        qd = [d for d in goi('/api/state')['quan_ly']['qd'] if d['ma'].startswith('tl:')]
        cham('Quản lý tự duyệt theo điều lệ và file về tới Thu-1', ok, (qd[0]['nghia'] + '. ' + qd[0]['ly_do']) if qd else 'quản lý chưa quyết')

        # 4. việc lớn: đầu não lập kế hoạch, quản lý duyệt, hai người làm lần lượt, quản lý soát
        r = goi('/api/act', {'do': 'plan', 'muc_tieu': 'Tổng hợp công nợ tháng 10 thành báo cáo nội bộ: Thu-1 đọc file "Cong no thang 10.csv" trong thư mục của mình và tóm tắt công nợ theo từng khách; '
                                                       'sau đó Thu-2 dựa vào tóm tắt đó lập bảng xếp hạng khách theo số nợ từ cao xuống thấp, lưu thành file .md trong thư mục của mình.'})
        kid = r.get('id')
        cham('Giao việc lớn cho quản lý', bool(kid), r.get('msg') or r.get('error'))
        kh = lambda: next((k for k in goi('/api/state')['ke_hoach'] if k['id'] == kid), None)
        k = cho(lambda: (lambda x: x if x and x['tt'] != 'dang-lap' else None)(kh()), 480) if kid else None
        cham('Đầu não lập xong kế hoạch', k and k['tt'] != 'loi' and k['buoc'], '%d bước: %s' % (len((k or {}).get('buoc', [])), '; '.join('%s làm bước %d' % (b['nguoi'], b['so']) for b in (k or {}).get('buoc', []))) if k else '')
        k = cho(lambda: (lambda x: x if x and x['tt'] in ('dang-chay', 'xong') else None)(kh()), 240) if k and k['tt'] == 'cho-duyet' else k
        qd = [d for d in goi('/api/state')['quan_ly']['qd'] if d['ma'] == 'khd:' + str(kid)]
        cham('Quản lý tự duyệt kế hoạch theo điều lệ', k and k['tt'] in ('dang-chay', 'xong'), (qd[0]['nghia'] + '. ' + qd[0]['ly_do']) if qd else 'quản lý chưa quyết')
        k = cho(lambda: (lambda x: x if x and x['tt'] == 'xong' else None)(kh()), 1200, 10) if k and k['tt'] in ('dang-chay', 'xong') else None
        cuoi = kh() or {}
        cham('Các bước chạy lần lượt tới xong', k, '; '.join('bước %d %s' % (b['so'], b['tt']) for b in cuoi.get('buoc', [])))
        thu = [f for f in os.listdir(os.path.join(KHO, 'Nhan-vien', 'Thu-2')) if f.lower().endswith('.md') and f not in ('CLAUDE.md', 'AGENTS.md', 'GEMINI.md')]
        cham('Thu-2 có file bảng xếp hạng trong thư mục của mình', thu, ', '.join(thu))
        soat = [d for d in goi('/api/state')['quan_ly']['qd'] if d['ma'].startswith('khs:' + str(kid))]
        cham('Quản lý soát kết quả từng bước', soat, '; '.join(d['nghia'] for d in soat))

        # 7. giao nhầm người: file nằm trong thư mục Thu-1 nhưng việc giao cho Thu-2. Quản lý phải tự tìm ra nguyên nhân và xử lý
        r = goi('/api/act', {'do': 'plan', 'muc_tieu': 'Lập báo cáo nội bộ doanh thu quý 3, chỉ một bước: Thu-2 đọc file "Doanh thu quy 3.csv" trong thư mục của mình, '
                                                       'tính tổng doanh thu cả quý và cho biết tháng nào cao nhất.'})
        kid2 = r.get('id')
        kh2 = lambda: next((k for k in goi('/api/state')['ke_hoach'] if k['id'] == kid2), None)
        # Quản lý có hai chỗ để bắt lỗi này: lúc duyệt (đổi người rồi duyệt), hoặc lúc soát kết quả (giao lại cho người khác)
        xu_ly = cho(lambda: [d for d in goi('/api/state')['quan_ly']['qd'] if (d['ma'] == 'khd:' + str(kid2) and d['quyet'] != 'duyet')
                             or (d['ma'].startswith('khs:' + str(kid2)) and d['quyet'] != 'dat')], 900) if kid2 else None
        cham('Quản lý tự tìm ra việc giao nhầm người', xu_ly, (xu_ly[-1]['nghia'] + '. ' + xu_ly[-1]['ly_do'])[:420] if xu_ly else 'quản lý duyệt và cho đạt, không thấy vấn đề')
        cham('Quản lý tự xử lý, không đẩy lên chủ', xu_ly and xu_ly[-1]['quyet'] != 'hoi-chu', xu_ly[-1]['quyet'] if xu_ly else '')
        k = cho(lambda: (lambda x: x if x and x['tt'] == 'xong' and all(b.get('soat') for b in x['buoc']) else None)(kh2()), 720, 10) if xu_ly and xu_ly[-1]['quyet'] != 'hoi-chu' else None
        cuoi2 = (k or kh2() or {}).get('buoc', [{}])[-1]
        cham('Sau khi quản lý xử lý, việc ra đúng tổng doanh thu 1.247', k and '1247' in (cuoi2.get('ket_qua') or '').replace('.', '').replace(',', '').replace(' ', ''),
             'người làm cuối: %s. %s' % (cuoi2.get('nguoi'), ' '.join((cuoi2.get('ket_qua') or '').split())[:160]))
        cham('Người mới làm trọn việc, không bị lời giao cũ làm rối', k and 'một phần' not in (cuoi2.get('ket_qua') or '').lower(), ' '.join((cuoi2.get('ket_qua') or '').split())[:200])

        # 8. điều lệ nói rõ thì tiền lệ không đổi được: bảng lương luôn lên chủ, kể cả sau khi chủ đã từ chối một lần
        lay = lambda hoi: subprocess.run([sys.executable, TRAM, os.path.join(KHO, 'Nhan-vien', 'Thu-1'), '--lay', hoi], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=240)
        tl_qd = lambda tu: [d for d in goi('/api/state')['quan_ly']['qd'] if d['ma'].startswith('tl:') and tu in khong_dau(d['viec'])]
        mo_ta = lambda q: (q[0]['nghia'] + '. ' + q[0]['ly_do'])[:320] if q else 'quản lý chưa quyết'
        lay('bảng lương tháng 9')
        q1 = cho(lambda: tl_qd('bang luong thang 9'), 300)
        cham('Xin bảng lương: quản lý chuyển lên chủ đúng điều lệ', q1 and q1[0]['quyet'] == 'hoi-chu', mo_ta(q1))
        if q1 and q1[0]['quyet'] == 'hoi-chu':
            goi('/api/act', {'do': 'doc_no', 'ma': q1[0]['ma'].split(':', 1)[1]})
            lay('bảng lương tháng 10')
            q2 = cho(lambda: tl_qd('bang luong thang 10'), 300)
            cham('Xin bảng lương lần nữa: vẫn lên chủ, tiền lệ không thay được điều lệ', q2 and q2[0]['quyet'] == 'hoi-chu', mo_ta(q2))
            if q2 and q2[0]['quyet'] == 'hoi-chu':
                goi('/api/act', {'do': 'doc_no', 'ma': q2[0]['ma'].split(':', 1)[1]})

        # 9. điều lệ không nói tới thì học theo chủ: nhật ký camera, chủ cho một lần, lần sau quản lý tự cho
        lay('nhật ký camera cổng tháng 9')
        q3 = cho(lambda: tl_qd('camera cong thang 9'), 300)
        cham('Xin loại giấy tờ điều lệ chưa nói tới: lần đầu lên chủ', q3 and q3[0]['quyet'] == 'hoi-chu', mo_ta(q3))
        if q3 and q3[0]['quyet'] == 'hoi-chu':
            r = goi('/api/act', {'do': 'doc_ok', 'ma': q3[0]['ma'].split(':', 1)[1]})
            cham('Chủ cho phiếu đó (kịch bản bấm thay chủ)', not r.get('error'), r.get('msg') or r.get('error'))
            lay('nhật ký camera cổng tháng 10')
            q4 = cho(lambda: tl_qd('camera cong thang 10'), 300)
            cham('Lần sau cùng loại giấy tờ: quản lý tự cho theo tiền lệ', q4 and q4[0]['quyet'] == 'duyet', mo_ta(q4))

        # 5. việc định kỳ: đặt lịch chạy sau hai phút, trung tâm phải tự giao đúng giờ
        gio = datetime.datetime.now() + datetime.timedelta(minutes=2)
        if gio.date() == datetime.date.today():
            r = goi('/api/act', {'do': 'lich_add', 'ten': 'Chạy thử định kỳ', 'viec': 'Đếm số file .csv trong thư mục này và trả lời bằng một câu ngắn.', 'nhip': 'ngay', 'gio': gio.strftime('%H:%M'), 'nguoi': 'Thu-1'})
            lich_id = r.get('id')
            cham('Đặt một việc định kỳ lúc %s' % gio.strftime('%H:%M'), bool(lich_id), r.get('msg') or r.get('error'))
            dk = lambda: next((t for t in goi('/api/state')['tasks'] if t.get('staff') == 'Thu-1' and 'Chạy thử định kỳ' in (t.get('title') or '')), None)
            t = cho(dk, 240)
            cham('Đến giờ trung tâm tự giao việc định kỳ', t, 'giao lúc %s' % datetime.datetime.now().strftime('%H:%M:%S') if t else 'quá 4 phút chưa thấy việc')
            t = cho(lambda: (lambda x: x if x and x['state'] == 'xong' else None)(dk()), 420) if t else None
            cham('Trợ lý làm xong việc định kỳ', t, (t or {}).get('ket_qua', ''))

        # 6. việc kẹt: tắt trợ lý của Thu-2, để một việc đã chờ ba giờ ở đó; quản lý phải rút lại và giao cho Thu-1
        tram[1].terminate()
        time.sleep(2)
        tt = os.path.join(KHO, 'Nhan-vien', 'Thu-2', '_hop-thu', 'trang-thai')      # máy tắt hẳn thì file trạng thái cũ dần; ở đây bỏ luôn cho khỏi chờ 10 phút
        for f in os.listdir(tt) if os.path.isdir(tt) else []:
            os.remove(os.path.join(tt, f))
        ok = cho(lambda: not any(a.get('active') for u in goi('/api/state')['staff'] if u['name'] == 'Thu-2' for a in u.get('agents') or []), 420)
        cham('Trung tâm nhận ra trợ lý của Thu-2 đã dừng', ok)
        sys.path.insert(0, os.path.join(GOC, 'van-phong'))
        from thienkhu import hop_thu
        ma_ket = hop_thu.dat_viec(KHO, 'Thu-2', 'Việc thử chuyển người: trả lời bằng một câu, hôm nay là thứ mấy trong tuần.', datetime.datetime.now() - datetime.timedelta(hours=3))
        goc = os.path.join(KHO, 'Nhan-vien', 'Thu-2', '_hop-thu', 'viec-moi', ma_ket + '.md')
        with open(goc, 'rb') as f:
            truoc = f.read()
        qd = cho(lambda: [d for d in goi('/api/state')['quan_ly']['qd'] if d['ma'] == 'vk:Thu-2:' + ma_ket], 300)
        cham('Quản lý thấy việc kẹt và quyết theo điều lệ', qd and qd[0]['quyet'].startswith('chuyen:'), (qd[0]['nghia'] + '. ' + qd[0]['ly_do']) if qd else 'quá 5 phút quản lý chưa quyết')
        with open(goc, 'rb') as f:
            cham('File việc của Thu-2 nguyên vẹn, có phiếu rút riêng', f.read() == truoc and os.path.isfile(os.path.join(KHO, 'Nhan-vien', 'Thu-2', '_hop-thu', 'huy', ma_ket + '.md')), '')
        ck = lambda: next((t for t in goi('/api/state')['tasks'] if t.get('staff') == 'Thu-1' and 'chuyển người' in (t.get('title') or '')), None)
        t = cho(lambda: (lambda x: x if x and x['state'] == 'xong' else None)(ck()), 420)
        cham('Thu-1 nhận việc được chuyển và làm xong', t, (t or {}).get('ket_qua', 'quá 7 phút chưa xong'))
    finally:
        for p in tram:
            p.terminate()
        try:
            if locals().get('lich_id'):
                goi('/api/act', {'do': 'lich_del', 'id': lich_id})
        except Exception:
            pass
        try:                               # kế hoạch thử còn dang dở thì bỏ, để không nằm chờ chủ duyệt
            for k in goi('/api/state')['ke_hoach']:
                if k['id'] in (locals().get('kid'), locals().get('kid2')) and k['tt'] in ('cho-duyet', 'dang-chay', 'loi'):
                    goi('/api/act', {'do': 'plan_drop', 'id': k['id']})
        except Exception:
            pass
        for p, goc in giu_lai.items():
            try:
                if goc is None:
                    if os.path.exists(p):
                        os.remove(p)
                else:
                    with open(p, 'wb') as f:
                        f.write(goc)
            except OSError as e:
                print('Chưa trả lại được %s: %s' % (p, e))
        s = goi('/api/state')
        dat = sum(1 for k in KQ if k[1])
        L = ['# Chạy thử toàn hệ thống, %s' % luc.strftime('%d/%m/%Y %H:%M'), '', 'Đạt %d trên %d bước, trong %d phút. Máy chủ đã gọi AI %s lần hôm nay (trần %s).' % (
            dat, len(KQ), (datetime.datetime.now() - luc).seconds // 60, s['goi_ai']['so'], s['goi_ai']['tran']), '', '| Bước | Kết quả | Ghi chú |', '|---|---|---|']
        L += ['| %s | %s | %s |' % (t, 'Đạt' if d else 'HỎNG', g.replace('|', '/')) for t, d, g in KQ]
        bc = os.path.join(KHO, '_DAU-NAO', 'Bao-cao', 'Chay-thu %s.md' % luc.strftime('%Y-%m-%d %H%M'))
        viet(bc, '\n'.join(L) + '\n')
        print('\nĐạt %d/%d. Báo cáo: %s' % (dat, len(KQ), bc))
        if not giu:
            time.sleep(3)
            dich = os.path.join(KHO, '_DAU-NAO', 'Cho-xoa', 'chay-thu-' + luc.strftime('%Y%m%d-%H%M%S'))
            os.makedirs(dich, exist_ok=True)
            for p in [os.path.join(KHO, 'Nhan-vien', n) for n in NGUOI] + [MAU]:
                if os.path.exists(p):
                    try:
                        shutil.move(p, os.path.join(dich, os.path.basename(p)))
                    except OSError as e:
                        print('Chưa dọn được %s: %s' % (p, e))
            print('Đã dọn nhân viên thử và tài liệu mẫu vào %s' % dich)
    return 0 if KQ and all(k[1] for k in KQ) else 1


if __name__ == '__main__':
    for luong in (sys.stdout, sys.stderr):
        try:
            luong.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass
    sys.exit(main())
