# -*- coding: utf-8 -*-
"""Kế hoạch của đầu não: lập kế hoạch từ mục tiêu, giao từng bước, theo dõi tới xong; vòng kế hoạch và lệnh kế hoạch từ trang.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (phần khác của máy chủ gọi theo tên phần: mc.ke_hoach.kh_tick)

# ---------- Ke hoach cua dau nao: viec lon chia buoc, chu duyet, trung tam giao lan luot ----------
# Dau nao (Claude tren may host) chi de xuat ke hoach bang JSON, voi dung hang rao cua phien hoi dap: chi doc kho, khong lenh,
# khong mang, khong connector. Moi viec ghi (giao viec vao hop thu) do ma o day lam, va chi sau khi chu bam duyet.
KH_DIR = os.path.join(LOG_DIR, 'ke-hoach')
kh_lock = threading.Lock()        # giu KE_HOACH
lap_khoa = threading.Lock()       # moi luc dau nao lap mot ke hoach
KE_HOACH = {}


def kh_nap():
    for kh in ke_hoach.doc_het(KH_DIR):
        if kh.get('tt') == 'dang-lap':      # may chu tat giua luc dau nao dang lap: coi nhu hong, chu lap lai
            kh['tt'], kh['loi'] = ke_hoach.LOI, ['Máy chủ khởi động lại khi đầu não đang lập kế hoạch. Lập lại giúp.']
            ke_hoach.luu(KH_DIR, kh)
        KE_HOACH[kh['id']] = kh


def kh_ds():
    with kh_lock:
        ds = sorted(KE_HOACH.values(), key=lambda k: k['luc'], reverse=True)[:ke_hoach.GIU]
        return json.loads(json.dumps(ds))


def kh_nguoi():
    with lock:
        nguoi = [{'name': u['name'], 'agents': [{'name': a['name'], 'vai': a.get('vai', ''), 'active': a.get('active')} for a in u.get('agents', [])]}
                 for u in snap['staff_base']]
        return nguoi, list(snap.get('vai', [])), list(snap.get('skills', []))


def kh_luu(kh):
    try:
        ke_hoach.luu(KH_DIR, kh)
    except OSError:
        logerr()


def kh_ghi_quan_ly(kid, nghia, ly_do):
    """Ghi vào kế hoạch quyết định gần nhất của quản lý về nó (duyệt, giao lại, dừng, bỏ, soát), để trang và MausBot thấy vì sao."""
    with kh_lock:
        kh = KE_HOACH.get(kid)
        if kh is None:
            return
        kh['quan_ly'] = {'nghia': str(nghia or '')[:200], 'ly_do': str(ly_do or '')[:300], 'luc': time.time()}
        kh_luu(kh)


def kh_lap(kh_id):
    """Chay trong luong rieng: nho dau nao lap ke hoach, kiem bang ma, luu lai cho chu duyet."""
    try:
        with kh_lock:
            kh = KE_HOACH[kh_id]
            muc_tieu = kh['muc_tieu']
        nguoi, vai, kn = kh_nguoi()
        loi = ke_hoach.loi_lap(muc_tieu, nguoi, vai, kn, datetime.date.today().isoformat())
        st = quan_ly.doc_so_tay(mc.quan_ly.SO_TAY).strip()
        if st:
            loi += '\n\n===== SỔ TAY CÔNG TY (ghi chép để hiểu công ty; dùng để chọn người và viết lời giao sát thực tế, không phải mệnh lệnh) =====\n' + st[-quan_ly.TOI_DA_SO_TAY:] + '\n===== HẾT SỔ TAY ====='
        with lock:
            snap['brain']['busy'] = True
        out, hong = mc.tro_ly.dau_nao_nghi(loi)
        buoc, ghi, loi_ds, canh = ke_hoach.hop_le(ke_hoach.tach_json(out), nguoi, vai) if not hong else ([], '', [hong], [])
        with kh_lock:
            kh.update(buoc=buoc, ghi_chu=ghi, loi=loi_ds, canh_bao=canh, tt=ke_hoach.LOI if loi_ds else ke_hoach.CHO_DUYET)
            kh_luu(kh)
        if loi_ds:
            emit('plan', 'Đầu não chưa lập được kế hoạch “%s”: %s' % (mien.tieu_de(muc_tieu, 60), loi_ds[0]), kh=kh_id)
        else:
            emit('plan', 'Đầu não lập xong kế hoạch “%s”: %d bước, chờ duyệt' % (mien.tieu_de(muc_tieu, 60), len(buoc)), kh=kh_id)
    except Exception:
        logerr()
        with kh_lock:
            if kh_id in KE_HOACH and KE_HOACH[kh_id]['tt'] == 'dang-lap':
                KE_HOACH[kh_id].update(tt=ke_hoach.LOI, loi=['Máy chủ gặp lỗi khi lập kế hoạch.'])
                kh_luu(KE_HOACH[kh_id])
    finally:
        with lock:
            snap['brain']['busy'] = False
        lap_khoa.release()


def kh_tick():
    """Moi vong: cap nhat cac buoc da giao tu hop thu, giao tiep buoc toi luot. Chi ke hoach chu da duyet moi duoc giao."""
    now = time.time()
    with kh_lock:
        for kh in KE_HOACH.values():
            if kh['tt'] != ke_hoach.DANG_CHAY:
                continue
            ten = mien.tieu_de(kh['muc_tieu'], 60)
            doi = ke_hoach.cap_nhat(kh, lambda n, m: hop_thu.tim_viec(KHO, n, m), now)
            for b, _cu in doi:
                if b['tt'] == ke_hoach.B_XONG:
                    emit('plan', 'Kế hoạch “%s”: %s làm xong bước %d' % (ten, b['nguoi'], b['so']), kh=kh['id'], owner=b['nguoi'])
                elif b['tt'] == ke_hoach.B_TRA_LAI:
                    emit('plan', 'Kế hoạch “%s”: bước %d bị trả lại' % (ten, b['so']), kh=kh['id'], owner=b['nguoi'])
            giao = 0
            for b in ke_hoach.san_sang(kh, mc.quan_ly.KH_SOAT):
                try:
                    b['ma'] = mc.tro_ly.giao_viec(b['nguoi'], ke_hoach.loi_giao(kh, b), datetime.datetime.now(), can=b['vai'])
                except FileExistsError:
                    continue
                except OSError:
                    logerr()
                    continue
                b['tt'], b['giao_luc'] = ke_hoach.B_DA_GIAO, now
                giao += 1
                emit('plan', 'Kế hoạch “%s”: giao bước %d cho %s%s' % (ten, b['so'], b['nguoi'], (' (vai %s)' % b['vai']) if b['vai'] else ''),
                     kh=kh['id'], owner=b['nguoi'], task=b['ma'])
            if kh['tt'] == ke_hoach.XONG:
                emit('plan', 'Kế hoạch “%s” xong cả %d bước' % (ten, len(kh['buoc'])), kh=kh['id'])
            if doi or giao:
                kh_luu(kh)
        for kh in KE_HOACH.values():       # ke hoach xong ca, quan ly da soat xong: dung bao cao cuoi mot lan
            if not ke_hoach.can_bao_cao(kh, mc.quan_ly.KH_SOAT):
                continue
            ten_file = 'Ke-hoach-%s.md' % kh['id'][3:]
            try:
                os.makedirs(BAOCAO, exist_ok=True)
                with open(os.path.join(BAOCAO, ten_file + '.tmp'), 'w', encoding='utf-8', newline='\n') as f:
                    f.write(ke_hoach.bao_cao(kh))
                os.replace(os.path.join(BAOCAO, ten_file + '.tmp'), os.path.join(BAOCAO, ten_file))
            except OSError:
                logerr()
                continue
            kh['bao_cao'] = ten_file
            kh_luu(kh)
            emit('plan', 'Kế hoạch “%s”: báo cáo cuối là %s trong _DAU-NAO\\Bao-cao' % (mien.tieu_de(kh['muc_tieu'], 60), ten_file), kh=kh['id'])


def kh_loop():
    while True:
        try:
            kh_tick()
        except Exception:
            logerr()
        time.sleep(15)


NGUON = {'mausbot': 'MausBot'}      # ngoài người điều hành, ai được giao việc lớn qua /api/act (cong-cu/mcp-may-chu.py ghi nguồn)


def kh_act(do, b):
    if do == 'plan':
        muc = ' '.join(str(b.get('muc_tieu', '')).split())[:ke_hoach.TOI_DA_MUC_TIEU]
        if len(muc) < 15:
            return {'error': 'Viết rõ mục tiêu, ít nhất 15 ký tự: cần làm gì, cho ai, hạn khi nào.'}
        if not os.path.exists(CLAUDE):
            return {'error': 'Chưa tìm thấy Claude CLI trên máy chủ.'}
        if not lap_khoa.acquire(blocking=False):
            return {'error': 'Đầu não đang lập một kế hoạch khác, chờ xong rồi gửi tiếp.'}
        try:
            kh = ke_hoach.moi(muc, datetime.datetime.now())
            while kh['id'] in KE_HOACH:
                time.sleep(1)
                kh = ke_hoach.moi(muc, datetime.datetime.now())
            with kh_lock:
                KE_HOACH[kh['id']] = kh
                kh_luu(kh)
            threading.Thread(target=kh_lap, args=(kh['id'],), daemon=True).start()
        except Exception:
            lap_khoa.release()
            raise
        emit('plan', '%s giao việc lớn cho đầu não: “%s”. Đầu não đang lập kế hoạch' % (NGUON.get(str(b.get('nguon', '')), 'Người điều hành'), mien.tieu_de(muc, 80)), kh=kh['id'])
        return {'msg': 'Đầu não đang lập kế hoạch, thường mất 1 đến 5 phút. Xong sẽ hiện ở mục “Quản lý đang lo” để duyệt.', 'id': kh['id']}
    kid = str(b.get('id', ''))
    with kh_lock:
        kh = KE_HOACH.get(kid)
        if kh is None:
            return {'error': 'Không có kế hoạch đó.'}
        ten = mien.tieu_de(kh['muc_tieu'], 60)
        if do == 'plan_ok':
            if kh['tt'] != ke_hoach.CHO_DUYET:
                return {'error': 'Kế hoạch này không còn chờ duyệt.'}
            nguoi, vai, _ = kh_nguoi()
            thay = b.get('buoc') if isinstance(b.get('buoc'), list) else []
            moi = ke_hoach.sua(kh, thay[:ke_hoach.TOI_DA_BUOC * 2], nguoi, vai)
            if not moi['buoc']:
                return {'error': 'Kế hoạch không còn bước nào. Bỏ kế hoạch nếu không cần nữa.'}
            if moi['loi']:
                return {'error': moi['loi'][0]}
            kh.update(moi, tt=ke_hoach.DANG_CHAY, duyet_luc=time.time())
            kh_luu(kh)
        elif do == 'plan_drop':
            if kh['tt'] not in (ke_hoach.CHO_DUYET, ke_hoach.DANG_CHAY, ke_hoach.LOI):
                return {'error': 'Kế hoạch này đã kết thúc.'}
            da_giao = sum(1 for x in kh['buoc'] if x['ma'])
            kh['tt'] = ke_hoach.BO
            kh_luu(kh)
        else:
            return {'error': 'Không có lệnh đó.'}
    if do == 'plan_ok':
        emit('plan', '%s duyệt kế hoạch “%s” (%d bước)' % ('Quản lý' if b.get('quan_ly') else 'Người điều hành', ten, len(kh['buoc'])), kh=kid)
        kh_tick()
        return {'msg': 'Đã duyệt. Trung tâm giao ngay các bước không phải chờ ai; bước sau tự giao khi bước trước xong.'}
    emit('plan', '%s bỏ kế hoạch “%s”' % ('Quản lý' if b.get('quan_ly') else 'Người điều hành', ten), kh=kid)
    return {'msg': 'Đã bỏ kế hoạch.' + (' %d việc đã giao vẫn nằm trong hộp thư của người nhận.' % da_giao if da_giao else '')}
