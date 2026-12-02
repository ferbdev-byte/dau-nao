# -*- coding: utf-8 -*-
"""Việc định kỳ: lịch giao việc, việc theo tài liệu mới về; đội hình (vai và việc định kỳ trong một file Markdown).
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (phần khác của máy chủ gọi theo tên phần: mc.ke_hoach.kh_tick)
import codecs  # noqa: E402

# ---------- Viec dinh ky: chu dat mot lan, trung tam tu giao dung gio ----------
LICH_FILE = os.path.join(LOG_DIR, 'lich.json')
LICH = []
lich_lock = threading.Lock()


def lich_nap():
    LICH[:] = lich.doc(LICH_FILE)


def lich_luu():
    try:
        lich.ghi(LICH_FILE, LICH)
    except OSError:
        logerr()


def lich_xem():
    now = datetime.datetime.now()
    with lich_lock:
        return [dict(l, mo_ta=lich.mo_ta(l), toi=lich.lan_toi(l, now)) for l in LICH]


def lich_tick(now=None):
    """Giao cac viec den han. Viec thuong vao thang hop thu; viec lon dua dau nao lap ke hoach (van qua khau duyet)."""
    now = now or datetime.datetime.now()
    with lich_lock:
        den = [dict(l) for l in LICH if lich.den_han(l, now)]
    for l in den:
        loi_dau = '[Việc định kỳ “%s”, kỳ %s] ' % (l['ten'], now.strftime('%d/%m/%Y'))
        if l['kieu'] == 'lon':
            r = mc.ke_hoach.kh_act('plan', {'muc_tieu': loi_dau + l['viec']})
            if 'đang lập' in r.get('error', ''):
                continue                              # dau nao ban: vong sau thu lai, chua tinh la da chay
        else:
            r = mc.web.act({'do': 'assign', 'staff': l['nguoi'], 'text': loi_dau + l['viec'], 'can': l['vai']})
        with lich_lock:
            that = next((x for x in LICH if x['id'] == l['id']), None)
            if that is None:
                continue
            that.update(lan_cuoi=now.date().isoformat(), loi=r.get('error', ''))
            if not r.get('error'):
                that['so_lan'] = that.get('so_lan', 0) + 1
            lich_luu()
        if r.get('error'):
            emit('sys', 'Việc định kỳ “%s” kỳ này không giao được: %s' % (l['ten'], r['error']))
        else:
            emit('plan' if l['kieu'] == 'lon' else 'task', 'Đến giờ việc định kỳ “%s”: %s' % (l['ten'], 'đã đưa đầu não lập kế hoạch' if l['kieu'] == 'lon' else 'đã giao cho ' + l['nguoi']))


def lich_tai_lieu(now=None):
    """Quy tac "khi co tai lieu moi": tai lieu rieng cua nhan vien vua duoc dat ten, dung muc, thi giao viec cho doi may chu kem mot ban chep.

    Ban chep nam trong Tai-lieu-nhan cua nguoi nhan viec, vi tro ly chi doc duoc trong thu muc lam viec cua minh. File goc khong bi dung toi.
    Giay to ca nhan va bang luong (ten nghe nhay cam) khong bao gio tu giao: bo qua, viec do van thuoc nguoi dieu hanh."""
    now = now or datetime.datetime.now()
    hom_nay = now.date().isoformat()
    with lich_lock:
        ds = [dict(l) for l in LICH if l.get('nhip') == lich.TAI_LIEU and l.get('bat')]
    for l in ds:
        for tl in tai_lieu.moi_dat_ten(mc.tai_lieu.TL_DB, l['muc'], l.get('moc', 0), khong_cua=l['nguoi']):
            if tl.get('nhay'):
                loi, giao = None, False
            elif not lich.khop(l, tl, hom_nay):
                break                                  # cham tran hom nay: tai lieu con lai de mai
            else:
                giao = True
                try:
                    ban = tai_lieu.giao(KHO, l['nguoi'], tl)
                    loi = mc.web.act({'do': 'assign', 'staff': l['nguoi'], 'text': lich.loi_viec(l, tl, ban), 'can': l['vai']}).get('error', '')
                except OSError:
                    logerr()
                    loi = 'Không chép được tài liệu vào thư mục của người nhận việc.'
            with lich_lock:
                that = next((x for x in LICH if x['id'] == l['id']), None)
                if that is None:
                    break
                if giao:
                    lich.da_giao(that, tl, hom_nay, loi)
                else:
                    lich.qua(that, tl)
                l.update(that)
                lich_luu()
            if giao:
                emit('sys' if loi else 'doc', ('Việc tự động “%s” không giao được cho tài liệu “%s”: %s' % (l['ten'], tl.get('nhan') or tl['ten'], loi)) if loi else
                     'Có tài liệu mới “%s” của %s: việc tự động “%s” đã giao %s%s' % (tl.get('nhan') or tl['ten'], tl['chu'], l['ten'], l['nguoi'], (' (vai %s)' % l['vai']) if l['vai'] else ''),
                     owner=l['nguoi'])


def lich_loop():
    time.sleep(20)
    while True:
        try:
            lich_tick()
            lich_tai_lieu()
        except Exception:
            logerr()
        time.sleep(30)


def lich_act(do, b):
    if do == 'lich_add':
        with lock:
            nguoi = [u['name'] for u in snap['staff_base']]
            vai = [v['name'] for v in snap.get('vai', [])]
        l, loi = lich.hop_le(b, nguoi, vai, datetime.datetime.now(), muc_ds=tai_lieu.XEP_LOAI)
        if loi:
            return {'error': loi}
        if l['nhip'] == lich.TAI_LIEU and l['nguoi'] != mc.doi_may.DOI_NGUOI:   # ket qua doi may chu lam ra khong quay lai thanh viec moi, nen khong the lap vong
            return {'error': 'Việc khi có tài liệu mới chỉ giao cho đội máy chủ (%s).' % mc.doi_may.DOI_NGUOI}
        with lich_lock:
            if len(LICH) >= lich.TOI_DA:
                return {'error': 'Đã có %d việc định kỳ, là mức tối đa. Xoá bớt rồi thêm.' % lich.TOI_DA}
            while any(x['id'] == l['id'] for x in LICH):
                l['id'] += 'x'
            LICH.append(l)
            lich_luu()
        emit('sys', 'Người điều hành đặt việc định kỳ “%s”: %s' % (l['ten'], lich.mo_ta(l)))
        return {'msg': 'Đã đặt. Trung tâm tự giao %s.' % lich.mo_ta(l), 'id': l['id']}
    lid = str(b.get('id', ''))
    with lich_lock:
        l = next((x for x in LICH if x['id'] == lid), None)
        if l is None:
            return {'error': 'Không có việc định kỳ đó.'}
        if do == 'lich_del':
            LICH.remove(l)
        else:
            l['bat'] = not l.get('bat')
        lich_luu()
        ten, bat = l['ten'], l.get('bat')
    if do == 'lich_del':
        emit('sys', 'Người điều hành xoá việc định kỳ “%s”' % ten)
        return {'msg': 'Đã xoá việc định kỳ. Việc đã giao trước đó vẫn nằm trong hộp thư.'}
    return {'msg': 'Việc định kỳ “%s” %s.' % (ten, 'chạy lại' if bat else 'đã tạm dừng')}


# ---------- Doi hinh: vai va viec dinh ky goi trong mot file Markdown ----------
DOI_FILE = os.path.join(KHO, '_DAU-NAO', 'doi-hinh.md')


def doi_act(do):
    if do == 'doi_xuat':
        with lich_lock:
            ds = [dict(l) for l in LICH]
        chu, n, m = doi_hinh.xuat(VAI_CHUNG, ds, TEN_CONG_TY)
        gat.ghi_de(DOI_FILE, chu, ma_hoa='utf-8', xuong_dong='\n')      # hạng K: ghi an toàn, không .bak (analyze U1)
        return {'msg': 'Đã gói %d vai và %d việc định kỳ vào %s.' % (n, m, DOI_FILE)}
    if do == 'doi_mau':
        try:   # vai mau dung moi ky nang chung dang co: vai khong co ky nang thi Tram khong cho tac nhan vao ca
            kn = ', '.join(sorted(t for t in os.listdir(KN_CHUNG) if ky_nang.TEN_HOP_LE.match(t) and os.path.isfile(os.path.join(KN_CHUNG, t, 'SKILL.md')))[:12])
        except OSError:
            kn = ''
        vai_ds = [(ten, doi_hinh.van_ban_vai(mt, nd, kn)) for ten, (mt, nd) in doi_hinh.MAU.items()]
        lich_ds = []
    else:
        try:
            with open(DOI_FILE, 'rb') as f:
                b = f.read(4 * 600000 + 4)   # như main: tối đa 600.000 chữ (UTF-8 tối đa 4 byte mỗi chữ), không đọc trọn tệp lớn vào bộ nhớ
        except OSError:
            return {'error': 'Chưa có file %s. Chép file đội hình vào đó rồi bấm nhập.' % DOI_FILE}
        try:            # giải mã chặt: tệp lưu sai bảng mã hay rỗng thì báo, không đoán chữ, không lấy bản cũ, không tạo vai nào
            cat = len(b) > 4 * 600000         # cắt ở giới hạn: chữ có dấu dở ở cuối không phải lỗi bảng mã
            chu = codecs.getincrementaldecoder('utf-8-sig')().decode(b[:4 * 600000], final=not cat)
            chu = chu.replace('\r\n', '\n').replace('\r', '\n')[:600000]
        except UnicodeDecodeError:
            chu = ''
        if not chu.strip():
            return {'error': 'File đội hình không đọc được; lưu lại bằng UTF-8.'}
        vai_ds, lich_ds = doi_hinh.doc(chu)
        if not vai_ds and not lich_ds:
            return {'error': 'File đội hình không có vai hay việc định kỳ nào đọc được.'}
    moi, bo = doi_hinh.dat_vai(VAI_CHUNG, vai_ds)
    with lock:
        snap['vai'] = ky_nang.doc_vai(VAI_CHUNG)
        nguoi = [u['name'] for u in snap['staff_base']]
        vai = [v['name'] for v in snap['vai']]
    them, rot = 0, 0
    now = datetime.datetime.now()
    for i, x in enumerate(lich_ds):
        l, loi = lich.hop_le(x, nguoi, vai, now)
        with lich_lock:
            if loi or len(LICH) >= lich.TOI_DA or any(y['ten'] == l['ten'] for y in LICH):
                rot += 1
                continue
            l['id'] += '-%d' % i
            LICH.append(l)
            lich_luu()
            them += 1
    emit('sys', 'Người điều hành %s: thêm %d vai, %d việc định kỳ' % ('tạo đội hình mẫu' if do == 'doi_mau' else 'nhập đội hình', len(moi), them))
    return {'msg': 'Thêm %d vai%s%s.%s' % (len(moi), (' (' + ', '.join(moi) + ')') if moi else '', (' và %d việc định kỳ' % them) if lich_ds else '',
                                         (' Bỏ qua %d vai đã có và %d việc trùng tên hoặc không hợp lệ.' % (len(bo), rot)) if bo or rot else '')}
