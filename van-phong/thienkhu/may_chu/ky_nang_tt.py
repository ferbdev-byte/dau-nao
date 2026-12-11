# -*- coding: utf-8 -*-
"""Kho quy tắc và kỹ năng trung tâm (B46): dựng phòng Kỹ Năng với các hàm của máy chủ, và hàm `kenh` cho kênh bàn (B44) gọi.

Kênh bàn (B44) xác thực phiên của bàn rồi chuyển từng tin JSON vào kenh(bàn, loại, dữ liệu); đặc tả ở docs/GIAO-THUC.md mục 21.
Mọi câu trả lời kèm 'phien_ban_luat' (mã băm bộ luật và kỹ năng bàn đó được nhận): lệch với bản bàn đang giữ thì bàn tự cập nhật.
Kênh không nhận file người dùng: chỉ chữ của kỹ năng (.md .txt .csv), phản hồi, hồ sơ trạm.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402
from thienkhu import de_xuat as dx, giao_nguoi as gn, kho_ky_nang as kkn, thoi_quen as tq  # noqa: E402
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


def ten_ban():
    with lock:
        return [u['name'] for u in snap['staff_base']]


def nghi(loi):
    """Phiên không công cụ, quỹ gọi AI chung của máy chủ (tran_goi_ai) vẫn áp dụng; chữ đưa vào là bản Drive máy chủ đã đọc (chỉ đọc)."""
    return mc.tro_ly.dau_nao_nghi(loi, doc_kho=False, het_gio=300)


def vai_tu(ban, vai_co):
    """B77: vai tự động của một bàn theo sơ đồ người (đọc lại mỗi lần: thêm bàn cho người, đổi loại việc là có hiệu lực ngay); None khi đã tắt."""
    return gn.vai_theo_viec(mc.giao_nguoi.so_do(), ban, mc.ban.cung_nguoi(), vai_co) if KN_TU_GAN else None


KY_NANG = KyNang(KN_GOC, LOG_DIR, os.path.join(KHO, '_DAU-NAO', 'Cho-xoa'), nghi=nghi, vai_tu=vai_tu,
                 co_claude=lambda: KN_BAT and os.path.exists(CLAUDE),
                 drive_moi=lambda sau, n, chu=True: tai_lieu.drive_moi(KHO, mc.tai_lieu.TL_DB, sau, n, chu),
                 loai_ds=tai_lieu.LOAI, ban_ds=ten_ban, tran=lambda: KN_TRAN, gio_tom_tat=hhmm('gio_tom_tat', '17:30'), nguong=lambda: _nguong(),
                 viec_cua=lambda ban, sau: hop_thu.viec_xong(KHO, ban, sau), nhom=lambda ban: nhom(ban), tu_tao=lambda: KN_TU_TAO, n_tu_tao=_n_tu_tao)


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
    bo = kkn.cho_ban(KN_GOC, vai, tt)
    chung = {'vai': vai, 'phien_ban_luat': bo['phien_ban_luat']}
    try:
        if loai == 'ky_nang_ds':
            if 'dang_dung' in d:
                dx.sua(_p(dx.HO_SO), lambda h: dx.ghi_dang_dung(h.setdefault('ban', {}), ban, d['dang_dung'], now), {'v': 1, 'ban': {}})
            h = dx.doc_hang(_p(dx.HANG))
            return dict(chung, ds=bo['ds'], ten_chuan=kkn.doc_ten_chuan(KN_GOC),      # B52: bảng tên chuẩn đi cùng danh sách luật và kỹ năng
                        xem=dx.ket_qua_xem(h, nhom(ban)),                           # B63: kết quả xem kỹ năng bị chặn của bàn và bàn cùng người
                        tong=sum(1 for v in tt.values() if v['tinh'] == 'dung'),    # B76: cả thư viện đang phát bao nhiêu mục (0: công ty chưa đưa gì lên)
                        de_xuat=dx.ket_qua_de_xuat(h, nhom(ban)),                   # B76: kỹ năng bàn đã đề xuất: đang chờ, đã phát vào tầng nào bản mấy, hay bị bỏ
                        **_tu_tao(ban))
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
            if x['trang'] == dx.CHO and not x['quet'] and _la_sep(ban):     # B78: bàn sếp đẩy lên thì tự duyệt, luôn vào tầng Công ty (mọi bàn)
                r = KY_NANG._quyet('duyet', x['ma'], now, tang='moi ban')
                x = dx.tim(dx.doc_hang(_p(dx.HANG)), x['ma']) or x
                emit('phong', ('Bàn %s (người duyệt) đẩy kỹ năng %s: máy chủ tự duyệt và phát cho mọi bàn' % (ban, x['khoa'])) if 'msg' in r else
                     'Bàn %s (người duyệt) đẩy kỹ năng %s, chưa tự duyệt được, chờ duyệt: %s' % (ban, x['khoa'], r.get('error', '')), phong=KyNang.ma)
            elif x['trang'] == dx.CHO:
                emit('phong', 'Bàn %s đề xuất kỹ năng %s cho công ty%s' % (ban, x['khoa'], ', quét thấy nguy cơ' if x['quet'] else ', chờ sếp duyệt'), phong=KyNang.ma)
            mc.phong.hoi_ngay(KyNang.ma)
            if d.get('tu_tao'):          # B79: người dùng lưu kỹ năng trợ lý đề xuất lên thư viện công ty
                KY_NANG.sua_tu_tao(lambda s: tq.luu(s, nhom(ban), str(d['tu_tao'])))
            if x['trang'] == dx.DUYET:
                return dict(chung, msg='Công ty đã nhận và đã phát cho mọi bàn.', ma=x['ma'], quet=[], tt='duyet')
            if x['quet']:
                return dict(chung, msg='Bị chặn: %s. Mục đã vào hàng Chờ duyệt.' % x['quet'][0], ma=x['ma'], quet=x['quet'], tt='chan')
            return dict(chung, msg='Công ty đã nhận. Chờ sếp duyệt (mã %s).' % x['ma'], ma=x['ma'], quet=x['quet'], tt='cho')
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
        if loai == 'ho_so':
            loi = dx.sua(_p(dx.HO_SO), lambda h: dx.ghi_ho_so(h.setdefault('ban', {}), ban, d.get('ho_so'), now), {'v': 1, 'ban': {}})
            return dict(chung, error=loi) if loi else dict(chung, goi_y=kkn.goi_y(bo['ds'], d.get('ho_so')))
    except OSError:
        logerr()
        return dict(chung, error='Máy chủ không ghi được lúc này. Thử lại sau.')
    return dict(chung, error='Loại tin không hợp lệ.')
