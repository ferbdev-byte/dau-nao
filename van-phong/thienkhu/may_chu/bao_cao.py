# -*- coding: utf-8 -*-
"""Báo cáo sáng, những điều cần để ý, vòng báo người điều hành khi có điều cần để ý mới.
Báo cáo sáng, sao lưu đêm và nhắc việc chiều là lịch hẹn giờ của từng phòng (Phong.hen), chạy trong vòng lặp chung của phòng ban.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (phần khác của máy chủ gọi theo tên phần: mc.ke_hoach.kh_tick)

# ---------- viec that: bao cao, mo thu muc, quet dong bo, giao viec ----------
# Bao Cao la mot phong ban mo-dun (thienkhu/phong/thu_ky.py), mot toa co san: may chu gom so lieu, phong soan chu; vong lap chung chay no
THU_KY = ThuKy(BAOCAO, KHO, TEN_CONG_TY, human=lambda n: human(n), nhay_cam=lambda n: sensitive(n), sact=mc.ao.SACT,
               gio=REPORT_AT, gio_nhac=REMIND_AT, lap=lambda auto: lap_bao_cao(auto), nhac=lambda: nhac_viec(),
               san_sang=lambda: time.time() - snap['started'] > 60, thong_bao=lambda: bool(notify_cfg()))


def lap_bao_cao(auto=False):
    """Lập báo cáo ngày. Bản tự động buổi sáng thì báo thêm người điều hành qua kênh thông báo (nếu đã nối)."""
    name = make_report(auto=auto)
    mc.phong.hoi_ngay('report')              # thẻ Báo Cáo thấy bản mới ngay, không chờ tới lượt hỏi thăm kế
    if auto:
        with lock:
            k0 = dict(snap['kho'])
        notify('Báo cáo sáng %s đã có trong Bao-cao. Kho có %d file, hôm nay %d file mới hoặc sửa.' % (name, k0['files'], k0['today']))
    return name


def nhac_viec():
    with lock:
        n = snap['kho']['today']
    emit('remind', 'Phòng Báo Cáo nhắc việc %s: hôm nay kho nhận %d file, ai còn hồ sơ thì gửi nốt trước khi nghỉ' % (phong.gio_chu(REMIND_AT), n))


def make_report(auto=False):
    cur = dict(last_cur) or mc.quet.walk()
    now = datetime.datetime.now()
    day = time.time() - 86400
    with lock:
        s = json.loads(json.dumps(snap))
    recent = sorted(((v[0], rel, v[1]) for rel, v in cur.items()
                     if v[0] >= day and not rel.lower().startswith('_dau-nao')), reverse=True)
    tt, dong_phong = mc.phong.phong_xem(), []
    for ph in mc.phong.PHONG:
        try:
            dong = ph.bao_cao(tt.get(ph.ma) or ph.dau())
        except Exception:      # mot phong hong khong duoc lam mat bao cao sang
            mc.phong.phong_bao_loi(ph.ma)()
            dong = ''
        if dong:
            dong_phong.append(str(dong))
    L = []
    try:
        tk = quan_ly.tom_tat(quan_ly.doc_so(mc.quan_ly.SO_QD, time.time() - 86400))
        L += ['## Quản lý trong 24 giờ qua', '']
        L += ['- %s: tự quyết %d việc, chuyển lên người điều hành %d việc' % (m or 'khác', c[0], c[1]) for m, c in sorted(tk.items())] or ['Không có việc nào cần quyết.']
        L += ['- Máy chủ gọi AI %d lần hôm nay (trần %s).' % (mc.tro_ly.ai_xem()['so'], mc.tro_ly.AI_TRAN or 'không đặt')]
        gm, gc = gop_y.tom(mc.ban.gy_ds(), time.time() - 86400)
        if gm or gc:
            L += ['- Góp ý của các bàn: %d cái mới trong 24 giờ qua, %d cái chưa xem.' % (gm, gc)]
        kr = mc.tai_lieu.hoc_dong_bao_cao(time.time())      # B72
        if kr:
            L += ['- ' + kr]
        hom_qua = datetime.date.today() - datetime.timedelta(days=1)
        dong = tai_lieu.chot_dong(tai_lieu.chot_ngay(mc.tai_lieu.TL_DB, *mc.tai_lieu._ngay_khoang(hom_qua))) if os.path.exists(mc.tai_lieu.TL_DB) else []
        if dong:
            L += ['', '## Giấy tờ các bàn đẩy lên hôm qua (%s)' % hom_qua.strftime('%d/%m'), ''] + dong
        L += mc.an_giang.ag_bao_cao()
        nx = os.path.join(mc.quan_ly.NX_DIR, datetime.date.today().strftime('%Y-%m-%d') + '.md')
        if os.path.isfile(nx):
            with open(nx, encoding='utf-8') as f:
                L += ['', 'Nhận xét cuối ngày của quản lý:', ''] + ['- ' + ln.strip() for ln in f.read().split('\n') if ln.strip()]
    except Exception:
        logerr()
    os.makedirs(BAOCAO, exist_ok=True)
    name = THU_KY.ten_file(now, auto)
    gat.ghi_de(os.path.join(BAOCAO, name),
               THU_KY.soan(now, auto, s, recent, {'he_thong': [mc.sao_luu.THU_KHO.bao_cao(s['backup'])], 'phong': dong_phong,
                                                  'quan_ly': L, 'can_de_y': watch_list(s, bo=('chua-bao-cao',))}), ma_hoa='utf-8')
    return name


def workdays_since(t):
    d, today, n = datetime.date.fromtimestamp(t), datetime.date.today(), 0
    while d < today:
        d += datetime.timedelta(days=1)
        if d.weekday() < 5:
            n += 1
    return n


def attention(s):
    """Những điều cần để ý lúc này. Quy tắc nằm trong mien.can_de_y; ở đây chỉ đưa vào ổ đĩa, lính canh và đồng hồ."""
    try:
        du = shutil.disk_usage(KHO)
        disk = (du.free, du.total)
    except OSError:
        disk = None
    try:
        guard = time.time() - os.path.getmtime(BEAT) < 100
    except OSError:
        guard = False
    d = datetime.datetime.now()
    now, tt = time.time(), mc.phong.phong_xem()
    them = [w for ph in mc.phong.PHONG + mc.phong.co_san() for w in phong.dieu_can_de_y(ph, tt.get(ph.ma) or ph.dau(), now, mc.phong.phong_bao_loi(ph.ma))]
    them += [{'muc': mien.THAP, 'ma': 'phong-loi-luot-' + ph.ma, 'text': 'Phòng %s gặp lỗi ở mọi lượt từ %s.' % (ph.ten, time.strftime('%H:%M %d/%m', time.localtime(x[0]))),
              'goi_y': 'Thẻ và việc đến giờ của phòng này có thể không chạy. Chi tiết nằm trong server.log, gửi dòng lỗi cho người sửa mã.',
              'do': None, 'nut': '', 'ai': ''}
             for ph in mc.phong.PHONG + mc.phong.co_san() for x in [mc.phong.phong_kiem_loi.get(ph.ma)] if x and x[1] >= 2 and now - x[0] > 1800]  # B231
    try:     # tín hiệu sống: hỏng thì không có mục này, các mục khác còn nguyên
        them = them + mien.tin_hieu_song_can_de_y(mien.tin_hieu_song(doc_tin_hieu_song(), now, tin_hieu_song_dat(), guard))
    except Exception:
        logerr()
    try:     # tự phát hành Bàn Việc (mc.phat_hanh): hỏng thì không có mục này, các mục khác còn nguyên
        them = them + mien.tu_phat_hanh_can_de_y(s.get('tu_phat_hanh'))
    except Exception:
        logerr()
    try:     # B78: bàn còn dưới bản tối thiểu của phiếu phát hành
        ph = hop_thu.ban_phat_hanh(mc.phat_hanh.PH_DIR) or {}      # B83: bản vừa ra chưa đủ 10 phút thì chỉ báo bàn thay hỏng nhiều lần
        duoi = mien.duoi_toi_thieu_can_de_y(s.get('staff_base'), ph.get('toi_thieu'), now - (ph.get('luc') or 0) < 600)
        them = them + mien.ban_cu_can_de_y(mien.ban_cu_lau(ban_ke(s.get('staff_base')), ph.get('phien_ban'), ph.get('luc'), now), duoi)   # B171
    except Exception:
        logerr()
    try:     # B265a: bot Zalo ngừng gửi tệp cho người đã chạm giới hạn ngày
        them = them + mc.zalo_bot.zb_can_de_y(now)
    except Exception:
        logerr()
    try:     # B236: Syncthing của máy chủ chết hay mất nối quá 15 phút
        them = them + mc.canh_syncthing.stc_can_de_y(now)
    except Exception:
        logerr()
    try:     # lần khởi động có phục hồi gần nhất (B22): hỏng thì không có mục này, các mục khác còn nguyên
        them = them + mien.phuc_hoi_can_de_y(mc.phuc_hoi.trang_thai(), now)
    except Exception:
        logerr()
    try:     # B236: việc công cụ chạy ngoài máy chủ không tự xử được; hỏng thì không có mục này, các mục khác còn nguyên
        them = them + mien.canh_ngoai_can_de_y(doc_canh_ngoai(), now)
    except Exception:
        logerr()
    return mien.can_de_y(s, now, workdays_since, guard, disk, (d.hour, d.minute) >= REPORT_AT, them)


CANH_NGOAI = os.path.join(LOG_DIR, 'canh-ngoai.json')


def doc_canh_ngoai():
    """Tệp canh ngoài do công cụ chạy ngoài máy chủ ghi: coi là dữ liệu, tối đa 64 KB. Thiếu, quá lớn hay hỏng thì None."""
    try:
        if os.path.getsize(CANH_NGOAI) > 65536:
            return None
        with open(CANH_NGOAI, encoding='utf-8-sig') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def ban_ke(staff):
    """B171: {tên bàn: số bản Bàn Việc bàn tự kể} từ staff_base (may_nay còn mới; máy tắt thì 0)."""
    return {u['name']: (u.get('may_nay') or {}).get('ban') or 0 for u in staff or []}


def watch_list(s, bo=()):
    W = ['- ' + w['text'] + ((' ' + w['goi_y']) if w['goi_y'] else '') for w in attention(s) if w['ma'] not in bo]
    return ['', '## Cần để ý', ''] + (W or ['Không có gì bất thường.'])


def auto_loop():
    """Báo người điều hành khi có điều cần để ý mới, mức nặng và vừa (mười phút một lần)."""
    seen, t_w = None, 0
    while True:
        try:
            if time.time() - t_w > 600 and time.time() - snap['started'] > 90:
                t_w = time.time()
                with lock:
                    s0 = json.loads(json.dumps(snap))
                cur_w = {w['text'] for w in attention(s0) if w['muc'] != mien.THAP}  # chi bao ra ngoai viec nang va vua
                if seen is None:
                    ok = notify('Máy chủ vừa khởi động lúc ' + datetime.datetime.fromtimestamp(snap['started']).strftime('%H:%M %d/%m') + '.' + ((' Cần để ý:\n' + '\n'.join(sorted(cur_w))) if cur_w else ' Mọi thứ bình thường.'))
                else:
                    ok = not cur_w - seen or notify('Có việc mới cần để ý:\n' + '\n'.join(sorted(cur_w - seen)))
                if ok:          # B231: gửi không được (mất mạng, Telegram lỗi, chưa nối) thì giữ mốc cũ, mười phút sau gửi lại
                    seen = cur_w
        except Exception:
            logerr()
        time.sleep(30)
