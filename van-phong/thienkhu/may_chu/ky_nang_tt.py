# -*- coding: utf-8 -*-
"""Kho quy tắc và kỹ năng trung tâm (B46): dựng phòng Kỹ Năng với các hàm của máy chủ, và hàm `kenh` cho kênh bàn (B44) gọi.

Kênh bàn (B44) xác thực phiên của bàn rồi chuyển từng tin JSON vào kenh(bàn, loại, dữ liệu); đặc tả ở docs/GIAO-THUC.md mục 21.
Mọi câu trả lời kèm 'phien_ban_luat' (mã băm bộ luật và kỹ năng bàn đó được nhận): lệch với bản bàn đang giữ thì bàn tự cập nhật.
Kênh không nhận file người dùng: chỉ chữ của kỹ năng (.md .txt .csv), phản hồi, hồ sơ trạm.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402
from thienkhu import de_xuat as dx, giao_nguoi as gn, goi_y_kn, kho_ky_nang as kkn, thoi_quen as tq  # noqa: E402
from thienkhu.phong.ky_nang_host import KyNang, TU_TAO  # noqa: E402

KN_GOC = os.path.join(LOG_DIR, 'quy-tac-ky-nang')        # trong Nhat-ky: được sao lưu, không vào sổ mục lục tài liệu
try:
    KN_TRAN = max(0, int(conf('tran_claude_host', 'DAUNAO_TRAN_CLAUDE_HOST', 40)))   # lượt mỗi ngày của trợ lý máy chủ; 0: không đặt trần
except (TypeError, ValueError):
    KN_TRAN = 40
KN_BAT = str(conf('claude_host', 'DAUNAO_CLAUDE_HOST', '1')) != '0'                  # "0": không gọi Claude, chỉ phát kỹ năng
KN_TU_GAN = str(conf('ky_nang_tu_gan', 'DAUNAO_KY_NANG_TU_GAN', '1')) != '0'         # B77, "0": không tự gán vai theo sơ đồ người, chỉ còn vai gõ tay
KN_TU_TAO = str(conf('ky_nang_tu_tao', 'DAUNAO_KY_NANG_TU_TAO', '1')) != '0'         # B79, "0": tắt tự soạn kỹ năng theo thói quen cho cả công ty


def _n_tu_tao():
    """B79: số việc cùng kiểu trong 30 ngày để thành ứng viên (kn_tu_tao_n, 2 tới 50; sai thì 3)."""
    try:
        v = int(conf('kn_tu_tao_n', 'DAUNAO_KN_TU_TAO_N', tq.N_MIN))
    except (TypeError, ValueError):
        return tq.N_MIN
    return v if 2 <= v <= 50 else tq.N_MIN


def _nguong():
    """B78: ngưỡng giống (kn_giong_nguong trong cau-hinh.json, 0,5 tới 1; sai thì 0,85)."""
    v = conf('kn_giong_nguong', 'DAUNAO_KN_GIONG_NGUONG', kkn.GIONG_NGUONG)
    try:
        v = float(v)
    except (TypeError, ValueError):
        return kkn.GIONG_NGUONG
    return v if 0.5 <= v <= 1 else kkn.GIONG_NGUONG


def _la_sep(ban):
    """B78: bàn của người duyệt (nguoi_duyet, kể cả bàn cùng người): kỹ năng bàn này đẩy lên thì máy chủ tự duyệt và phát."""
    q = mc.duyet.dv_quyen()
    return any(mc.duyet.dv_quy.khoa(b) in q for b in nhom(ban))


def _sau_de_xuat(ban, x, now, ke=True):
    """B78: một đề xuất vừa vào hàng. Bàn sếp và mục sạch thì tự duyệt, luôn vào tầng Công ty (mọi bàn). Trả {'tt', 'msg', 'ma', 'quet'} cho bàn.
    ke: ghi sự kiện từng mục (lô thì ghi một dòng gộp)."""
    if x['trang'] == dx.CHO and not x['quet'] and _la_sep(ban):
        r = KY_NANG._quyet('duyet', x['ma'], now, tang='thu vien', nguoi='Bàn %s' % ban)    # mô hình 11:35: lưu thư viện, bàn nào cần thì kéo về
        x = dx.tim(dx.doc_hang(_p(dx.HANG)), x['ma']) or x
        if ke:
            emit('phong', ('Bàn %s (người duyệt) đẩy kỹ năng %s: máy chủ lưu vào thư viện công ty' % (ban, x['khoa'])) if 'msg' in r else
                 'Bàn %s (người duyệt) đẩy kỹ năng %s, chưa tự duyệt được, chờ duyệt: %s' % (ban, x['khoa'], r.get('error', '')), phong=KyNang.ma)
    elif x['trang'] == dx.CHO and ke:
        emit('phong', 'Bàn %s đề xuất kỹ năng %s cho công ty%s' % (ban, x['khoa'], ', quét thấy nguy cơ' if x['quet'] else ', chờ sếp duyệt'), phong=KyNang.ma)
    if x['trang'] == dx.DUYET:
        tv = str(x.get('khoa', '')).startswith(kkn.KN_THU_VIEN + '/')
        if tv and (kkn.doc_so(KN_GOC).get(x['khoa']) or {}).get('an'):      # B81: đưa lại vào kho đúng bản đã gỡ: hiện lại
            try:
                kkn.dat_co(KN_GOC, x['khoa'], an=None)
            except (ValueError, OSError):
                logerr()
        return {'tt': 'duyet', 'msg': 'Đã lưu lên công ty. Bàn nào cần thì kéo về.' if tv else 'Công ty đã nhận và đã phát.', 'ma': x['ma'], 'quet': [],
                'khoa': x.get('khoa', '')}
    if x['quet']:
        return {'tt': 'chan', 'msg': 'Bị chặn: %s. Mục đã vào hàng Chờ duyệt.' % x['quet'][0], 'ma': x['ma'], 'quet': x['quet']}
    return {'tt': 'cho', 'msg': 'Công ty đã nhận. Chờ sếp duyệt (mã %s).' % x['ma'], 'ma': x['ma'], 'quet': x['quet']}


KEO_TOI_DA = 3000
GOI_Y_NHIP, GOI_Y_NGAY = 600, 30          # B78: gợi ý kỹ năng hợp việc tính lại mỗi 10 phút; việc và câu tìm trong 30 ngày
_GOI_Y = {}                               # bàn -> (lúc tính, gợi ý)


def _goi_y(ban, tt, keo, now):
    """B78 (chủ 12:26): kỹ năng thư viện hợp việc của người ngồi bàn, chỉ từ dữ liệu của chính người đó: loại việc trong sơ đồ người, việc người đó
    được giao hay đã giao (giao-viec.json) và câu người đó tìm tài liệu (sổ học B72). Không gọi AI. Lỗi đọc thì không gợi ý, không chặn danh sách."""
    cu = _GOI_Y.get(ban)
    if not cu or now - cu[0] > GOI_Y_NHIP:
        try:
            sd = mc.giao_nguoi.so_do()
            p = gn.nguoi_cua_ban(sd, ban, mc.ban.cung_nguoi())
            k = gn._n(p['ten']) if p else ''
            loai = [(x['ten'], x.get('tu') or []) for x in sd['loai_viec'] if k and k in {gn._n(t) for t in x['nguoi']}]
            sau = now - GOI_Y_NGAY * 86400
            viec = [str(v.get('noi_dung') or '') for v in (mc.giao_nguoi._doc().get('viec') or {}).values()
                    if k and (v.get('luc') or 0) >= sau and k in {gn._n(t) for t in [v.get('den'), v.get('tu')] + list(v.get('phu') or [])}][-300:]
            hoc = getattr(tai_lieu, 'HOC', None)
            tim = hoc.cau_cua(ban, sau) if hoc else []
            cu = _GOI_Y[ban] = (now, goi_y_kn.goi_y(kkn.danh_muc_thu_vien(KN_GOC, tt), loai, viec, tim, toi_da=60))
        except (OSError, KeyError, TypeError, ValueError, AttributeError):
            logerr()
            return []
    return [x for x in cu[1] if x['khoa'] not in keo][:goi_y_kn.TOI_DA]


def _keo(ban, moi, now):
    """B78: các mục thư viện bàn đã kéo về. Bàn gửi danh sách mới (ky_nang_ds kèm 'keo') thì ghi lại; hỏi không kèm thì dùng bản đã ghi."""
    b = (dx._doc(_p(dx.HO_SO), {}).get('ban') or {}).get(ban) or {}
    cu = {x for x in b.get('keo') or [] if isinstance(x, str)}
    if isinstance(moi, list):
        k = sorted({x for x in moi if isinstance(x, str) and x.startswith(kkn.KN_THU_VIEN + '/') and kkn.tach(x)})[:KEO_TOI_DA]
        if set(k) != cu:          # bàn gửi lại danh sách mỗi lượt hỏi: chỉ ghi khi đổi
            dx.sua(_p(dx.HO_SO), lambda h: h.setdefault('ban', {}).setdefault(ban, {}).update(keo=k, keo_luc=int(now)), {'v': 1, 'ban': {}})
        return set(k)
    return cu


def _video(ban, moi, now):
    """B81: bản video hướng dẫn màn Kỹ năng bàn đã xem hết (số lớn nhất bàn từng báo). Cài lại Bàn Việc thì bàn hỏi danh sách là lấy lại được."""
    b = (dx._doc(_p(dx.HO_SO), {}).get('ban') or {}).get(ban) or {}
    cu = b.get('video') if type(b.get('video')) is int else 0
    if type(moi) is int and cu < moi <= 1000:
        dx.sua(_p(dx.HO_SO), lambda h: h.setdefault('ban', {}).setdefault(ban, {}).update(video=moi, video_luc=int(now)), {'v': 1, 'ban': {}})
        return moi
    return cu


def ten_ban():
    with lock:
        return [u['name'] for u in snap['staff_base']]


def nghi(loi):
    """Phiên không công cụ, quỹ gọi AI chung của máy chủ (tran_goi_ai) vẫn áp dụng; chữ đưa vào là bản Drive máy chủ đã đọc (chỉ đọc)."""
    return mc.tro_ly.dau_nao_nghi(loi, doc_kho=False, het_gio=300, viec='')     # phòng Kỹ Năng tự ghi lượt của mình


def vai_tu(ban, vai_co):
    """B77: vai tự động của một bàn theo sơ đồ người (đọc lại mỗi lần: thêm bàn cho người, đổi loại việc là có hiệu lực ngay); None khi đã tắt."""
    return gn.vai_theo_viec(mc.giao_nguoi.so_do(), ban, mc.ban.cung_nguoi(), vai_co) if KN_TU_GAN else None


KY_NANG = KyNang(KN_GOC, LOG_DIR, os.path.join(KHO, '_DAU-NAO', 'Cho-xoa'), nghi=nghi, vai_tu=vai_tu,
                 co_claude=lambda: KN_BAT and os.path.exists(CLAUDE),
                 drive_moi=lambda sau, n, chu=True: tai_lieu.drive_moi(KHO, mc.tai_lieu.TL_DB, sau, n, chu),
                 loai_ds=tai_lieu.LOAI, ban_ds=ten_ban, tran=lambda: KN_TRAN, gio_tom_tat=hhmm('gio_tom_tat', '17:30'), nguong=lambda: _nguong(),
                 viec_cua=lambda ban, sau: hop_thu.viec_xong(KHO, ban, sau), nhom=lambda ban: nhom(ban), tu_tao=lambda: KN_TU_TAO, n_tu_tao=_n_tu_tao,
                 cho=lambda: mc.suc_khoe.cho(time.time()))


def _p(ten):
    return os.path.join(LOG_DIR, ten)


def nhom(ban):
    """B63: các bàn của cùng một người (khoá cung_nguoi của cau-hinh.json, đọc lại mỗi lần): kỹ năng riêng duyệt cho một bàn thì bàn kia cũng bật."""
    return mien.nhom_nguoi(ban, mc.ban.cung_nguoi())


def _tu_tao(ban):
    """B79: đề xuất kỹ năng trợ lý tự soạn cho đúng người của bàn này (và bàn cùng người), kèm công tắc. Cả công ty tắt thì không gửi gì."""
    s = KY_NANG._so_tu_tao()
    tat = not KY_NANG.tu_tao() or tq.tat(s, nhom(ban))
    return {'tu_tao': [] if tat else tq.cho_ban(s, nhom(ban)), 'tu_tao_tat': tat}


def kenh(ban, loai, d):
    """Một tin của bàn `ban` (đã xác thực ở kênh). Trả về dict JSON; lỗi thì {'error': câu cho người đọc}.
    loai: ky_nang_ds (danh sách theo vai, kèm 'dang_dung' bàn đang giữ), ky_nang_lay (một mục), phan_hoi ("Chưa đúng" + câu sửa),
    ky_nang_de_xuat (kỹ năng bàn gửi cho công ty), ho_so (hồ sơ trạm, B47: trả gợi ý kỹ năng), ky_nang_xin_xem (B63: kỹ năng riêng bị chặn xin xem)."""
    if ban not in ten_ban():
        return {'error': 'Bàn không có trong kho.'}
    d = d if isinstance(d, dict) else {}
    now = time.time()
    tt = kkn.tinh_trang(KN_GOC)
    vai = KY_NANG.vai_cua(ban, tt)['vai']       # B77: vai gõ tay hợp vai tự động theo sơ đồ người, tính lại ở mỗi tin
    try:
        keo = _keo(ban, d.get('keo') if loai == 'ky_nang_ds' else None, now)
    except OSError:
        keo = set()
    bo = kkn.cho_ban(KN_GOC, vai, tt, keo)
    chung = {'vai': vai, 'phien_ban_luat': bo['phien_ban_luat']}
    try:
        if loai == 'ky_nang_ds':
            if 'dang_dung' in d:
                dx.sua(_p(dx.HO_SO), lambda h: dx.ghi_dang_dung(h.setdefault('ban', {}), ban, d['dang_dung'], now), {'v': 1, 'ban': {}})
            h = dx.doc_hang(_p(dx.HANG))
            return dict(chung, ds=bo['ds'], ten_chuan=kkn.doc_ten_chuan(KN_GOC),      # B52: bảng tên chuẩn đi cùng danh sách luật và kỹ năng
                        video_xem=_video(ban, d.get('video'), now),                 # B81: bàn đã xem hết video Kỹ năng bản nào
                        xem=dx.ket_qua_xem(h, nhom(ban)),                           # B63: kết quả xem kỹ năng bị chặn của bàn và bàn cùng người
                        tong=sum(1 for v in tt.values() if v['tinh'] == 'dung'),    # B76: cả thư viện đang phát bao nhiêu mục (0: công ty chưa đưa gì lên)
                        de_xuat=dx.ket_qua_de_xuat(h, nhom(ban)),
                        thu_vien=kkn.danh_muc_thu_vien(KN_GOC, tt, sep=_la_sep(ban)), goi_y_tv=_goi_y(ban, tt, keo, now),     # B81: sếp thấy cả mục hệ thống soạn chờ xem     # B78: gợi ý hợp việc của bàn                  # B78: thư viện công ty, bàn chọn kéo về (Lấy từ công ty)                   # B76: kỹ năng bàn đã đề xuất: đang chờ, đã phát vào tầng nào bản mấy, hay bị bỏ
                        **({'cho_duyet': dx.cho_sep(h), 'vai_co': sorted(kkn.vai_co(KN_GOC))} if _la_sep(ban) else {}), **_tu_tao(ban))   # B78: sếp duyệt trên Bàn Việc
        if loai == 'ky_nang_lay':
            x = kkn.lay_cho_ban(KN_GOC, vai, str(d.get('khoa', '')))
            return dict(chung, **x) if x else dict(chung, error='Không có mục đó cho bàn này, hoặc mục đang chờ duyệt lại.')
        if loai == 'phan_hoi':
            loi = dx.sua(_p(dx.PHAN_HOI), lambda h: dx.nhan_phan_hoi(h.setdefault('ds', []), ban, d, now), {'v': 1, 'ds': []})
            return dict(chung, error=loi) if loi else dict(chung, msg='Đã nhận phản hồi. Cuối tuần trợ lý máy chủ gom lại để người điều hành duyệt.')
        if loai == 'ky_nang_de_xuat':
            ung = kkn.thu_vien(KN_GOC, tt)
            x, loi = dx.sua_hang(_p(dx.HANG), lambda h: dx.nhan_ky_nang(h, ban, d, kkn.vai_co(KN_GOC), now, tt, ung, _nguong()))
            if not x:
                if loi.startswith(('Trùng', 'Giống')):
                    emit('phong', 'Bàn %s gửi kỹ năng %s, không nhận vì trùng hay giống: %s' % (ban, str(d.get('ten'))[:60], loi), phong=KyNang.ma)
                return dict(chung, error=loi)
            r = _sau_de_xuat(ban, x, now)
            mc.phong.hoi_ngay(KyNang.ma)
            if d.get('tu_tao'):          # B79: người dùng lưu kỹ năng trợ lý đề xuất lên thư viện công ty
                KY_NANG.sua_tu_tao(lambda s: tq.luu(s, nhom(ban), str(d['tu_tao'])))
            return dict(chung, **r)
        if loai == 'ky_nang_de_xuat_lo':         # B78: một lô tới LO_TOI_DA mục của một lần thả nhiều kỹ năng
            ung = kkn.thu_vien(KN_GOC, tt)
            ra, ma_lo = dx.sua_hang(_p(dx.HANG), lambda h: dx.nhan_lo(h, ban, d, kkn.vai_co(KN_GOC), now, tt, ung, _nguong()))
            if ra is None:
                return dict(chung, error=ma_lo)
            # B78 (chủ 11:35): mục trùng hay giống kèm 'trung' để bàn xếp vào nhóm "Trùng, bỏ qua"; tt giữ 'loi' cho Bàn Việc cũ
            cho = dict(dx._dang_cho(dx.doc_hang(_p(dx.HANG)))) if any(not x and kkn.trung_tu(loi) for _, x, loi in ra) else {}
            co = dict(ung)

            def _tra(ten, x, loi):
                if x:
                    return dict(_sau_de_xuat(ban, x, now, ke=False), ten=ten)
                y, t = {'ten': ten, 'tt': 'loi', 'ly_do': loi}, kkn.trung_tu(loi)
                if t:
                    tep = co.get(t['ten']) or cho.get(t['ten'])
                    y['trung'] = dict(t, o='cong-ty' if t['ten'] in co else 'cho', mo_ta=dx._mo_ta(tep) if isinstance(tep, dict) else '')
                return y
            kq = [_tra(*r) for r in ra]
            dem = {k: sum(1 for y in kq if y['tt'] == k and 'trung' not in y) for k in ('duyet', 'cho', 'chan', 'loi')}
            emit('phong', 'Bàn %s gửi %d kỹ năng%s: %d tự phát, %d chờ sếp duyệt, %d bị chặn, %d trùng hay giống (bỏ qua), %d không nhận (sai dạng)' % (
                ban, len(kq), (' (bộ %s)' % ma_lo) if ma_lo else '', dem['duyet'], dem['cho'], dem['chan'], sum(1 for y in kq if 'trung' in y), dem['loi']),
                phong=KyNang.ma)
            mc.phong.hoi_ngay(KyNang.ma)
            return dict(chung, kq=kq, lo=ma_lo)
        if loai == 'ky_nang_xin_xem':
            x, loi = dx.sua_hang(_p(dx.HANG), lambda h: dx.nhan_xin_xem(h, ban, d, now))
            if not x:
                return dict(chung, error=loi)
            emit('phong', 'Bàn %s xin bật kỹ năng riêng %s (quét chặn)' % (ban, x['ten']), phong=KyNang.ma)
            mc.phong.hoi_ngay(KyNang.ma)
            return dict(chung, msg='Đã gửi người điều hành xem (mã %s).' % x['ma'], ma=x['ma'])
        if loai == 'tu_tao_bam':         # B79: Dùng thử, Bỏ một đề xuất, hay công tắc của riêng người này
            lenh = d.get('lenh')
            loi = KY_NANG.sua_tu_tao(lambda s: tq.bam(s, nhom(ban), str(d.get('ma') or ''), lenh, now))
            return dict(chung, error=loi) if loi else dict(chung, msg={'dung': 'Công ty đã ghi bạn dùng thử kỹ năng này.', 'bo': 'Đã bỏ đề xuất này.',
                                                                         'tat': 'Đã tắt gợi ý kỹ năng cho bạn.', 'bat': 'Đã bật lại gợi ý kỹ năng cho bạn.'}[lenh])
        if loai == 'ky_nang_quyet':              # B78: sếp duyệt (chọn tầng mọi bàn hay một vai) hay không duyệt (kèm lý do) trên Bàn Việc
            if not _la_sep(ban):
                return dict(chung, error='Chỉ bàn của người duyệt mới duyệt được kỹ năng.')
            x = dx.tim(dx.doc_hang(_p(dx.HANG)), d.get('ma'))
            if not x or x['loai'] != 'ky-nang-moi' or x['trang'] != dx.CHO:
                return dict(chung, error='Kỹ năng này không còn chờ duyệt.')
            tang = ' '.join(kkn.khong_dau(str(d.get('tang') or '')).split())
            if d.get('lenh') == 'duyet' and (tang in ('moi ban', 'cong ty', 'thu vien') or re.fullmatch(r'vai [a-z0-9][a-z0-9\-]{0,39}', tang)):
                if tang.startswith('vai ') and tang[4:] not in kkn.vai_co(KN_GOC):
                    return dict(chung, error='Công ty chưa có vai %s.' % tang[4:])
                r = KY_NANG._quyet('duyet', x['ma'], now, tang=tang, nguoi='Bàn %s' % ban)
            elif d.get('lenh') == 'bo':
                r = KY_NANG._quyet('bo', x['ma'], now, ly_do=str(d.get('ly_do') or ''))
            else:
                return dict(chung, error='Chọn Duyệt (mọi bàn hay một vai) hoặc Không duyệt.')
            if 'msg' in r:
                emit('phong', 'Bàn %s (người duyệt) %s kỹ năng %s của bàn %s' % (ban, 'duyệt' if d['lenh'] == 'duyet' else 'không duyệt', x['khoa'], x.get('nguon')),
                     phong=KyNang.ma)
            return dict(chung, **{k: r[k] for k in ('msg', 'error') if k in r})
        if loai == 'ky_nang_doi_tang':           # B78: sếp chuyển một kỹ năng thư viện sang mọi bàn hay một vai
            if not _la_sep(ban):
                return dict(chung, error='Chỉ bàn của người duyệt mới đổi tầng được.')
            r = KY_NANG.doi_tang_muc(str(d.get('khoa') or '')[:200], str(d.get('tang') or '')[:60], now, ai='bàn ' + ban)
            if 'msg' in r:
                emit('phong', 'Bàn %s (người duyệt) chuyển %s sang %s' % (ban, d.get('khoa'), r['khoa']), phong=KyNang.ma)
                mc.phong.hoi_ngay(KyNang.ma)
            return dict(chung, **{k: r[k] for k in ('msg', 'error') if k in r})
        if loai in ('ky_nang_he_thong', 'ky_nang_go_kho'):     # B81: sếp xem kỹ năng hệ thống soạn (giu, sua, bo); sếp gỡ một kỹ năng khỏi kho
            if not _la_sep(ban):
                return dict(chung, error='Chỉ sếp mới làm được việc này.')
            khoa = str(d.get('khoa') or '')[:200]
            r = (KY_NANG.go_kho(khoa, now) if loai == 'ky_nang_go_kho' else
                 KY_NANG.he_thong_quyet(khoa, d.get('lenh'), d.get('chu') if isinstance(d.get('chu'), str) else None, now, ai='Bàn %s' % ban))
            if 'msg' in r:
                emit('phong', 'Bàn %s (sếp) %s kỹ năng %s' % (ban, 'gỡ khỏi kho' if loai == 'ky_nang_go_kho' else
                                                           {'giu': 'giữ', 'sua': 'sửa và giữ', 'bo': 'bỏ'}.get(d.get('lenh'), ''), khoa), phong=KyNang.ma)
                mc.phong.hoi_ngay(KyNang.ma)
            return dict(chung, **{k: r[k] for k in ('msg', 'error') if k in r})
        if loai == 'ho_so':
            loi = dx.sua(_p(dx.HO_SO), lambda h: dx.ghi_ho_so(h.setdefault('ban', {}), ban, d.get('ho_so'), now), {'v': 1, 'ban': {}})
            return dict(chung, error=loi) if loi else dict(chung, goi_y=kkn.goi_y(bo['ds'], d.get('ho_so')))
    except OSError:
        logerr()
        return dict(chung, error='Máy chủ không ghi được lúc này. Thử lại sau.')
    return dict(chung, error='Loại tin không hợp lệ.')
