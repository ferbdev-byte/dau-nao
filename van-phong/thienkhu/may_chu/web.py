# -*- coding: utf-8 -*-
"""Trang và /api: lệnh từ trang (act), bản trạng thái (snapshot), bộ xử lý HTTP chỉ nghe 127.0.0.1.

Khi người điều hành đã đặt mật khẩu (may_chu/dang_nhap.py), trang điều hành và lệnh đổi trạng thái cần phiên đăng nhập;
/api/state, /api/ping, thư viện vẽ và trang đăng nhập vẫn mở.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (phần khác của máy chủ gọi theo tên phần: mc.ke_hoach.kh_tick)

ALLOWED_HOSTS = {'127.0.0.1:%d' % PORT, 'localhost:%d' % PORT}
ALLOWED_ORIGINS = {'http://' + h for h in ALLOWED_HOSTS}


def ghi_lenh(body, res=None):
    """Lệnh trang có ghi vào nhật ký không. Lệnh phòng tên đuôi _xem, _anh chỉ lấy dữ liệu (màn hỏi lại vài giây một lần): không ghi.
    Phòng trả khong_ghi (ô đăng nhập chuyển chữ chủ gõ): không ghi, và bỏ cờ đó khỏi trả lời."""
    if isinstance(res, dict) and res.pop('khong_ghi', None):
        return False
    lenh = str(body.get('lenh') or '')
    return not (body.get('do') == 'phong' and lenh.endswith(('_xem', '_anh')))
STATIC = {'/': ('host-moi.html', 'text/html; charset=utf-8'), '/index.html': ('host-moi.html', 'text/html; charset=utf-8'),   # B38-4: máy chủ mở app Host mới; index.html (trang Host cũ) không còn được phục vụ; Bàn Việc đóng gói ban-viec.html (B24-7)
          '/three.min.js': ('vendor/three.min.js', 'application/javascript'), '/OrbitControls.js': ('vendor/OrbitControls.js', 'application/javascript'),
          '/gsap.min.js': ('vendor/gsap.min.js', 'application/javascript'), '/lenis.min.js': ('vendor/lenis.min.js', 'application/javascript'),
          '/an-giang.json': ('vendor/an-giang.json', 'application/json; charset=utf-8'),
          '/ban-viec-512.png': ('vendor/ban-viec-512.png', 'image/png'),         # biểu tượng Bàn Việc trên thẻ Link tải Bàn Việc (B54)
          '/thu-3d': ('thu-3d.html', 'text/html; charset=utf-8'),                # bản thử sân khấu 3D, trang đứng riêng, chỉ đọc /api/state   # thư viện nằm trong van-phong/vendor
          '/dang-nhap': ('dang-nhap.html', 'text/html; charset=utf-8'),
          '/host-moi': ('host-moi.html', 'text/html; charset=utf-8')}           # app Host mới (B38-3), giữ cho liên kết cũ; chỉ đọc /api/state và gửi /api/act          # đặt mật khẩu, đăng nhập, đổi mật khẩu, đăng xuất (may_chu/dang_nhap.py)


def lenh_phong(b, tep=None):
    """Một lệnh trang gửi cho một phòng ban: trang chỉ gửi được lệnh phòng tự khai lúc này. Lệnh có câu hỏi thì nhận thêm một giá trị người điều hành
    gõ; phòng tự kiểm giá trị đó. `tep` là danh sách file chữ trang đọc từ thư mục người điều hành chọn (cổng /api/skill, B76): chỉ tới được lệnh
    phòng khai kiểu THU_MUC, và lệnh kiểu đó chỉ đi đường này."""
    ph = next((x for x in mc.phong.PHONG if x.ma == str(b.get('ma', ''))), None)
    lenh = str(b.get('lenh', ''))[:24]
    if not ph:
        return {'error': 'Không có phòng ban đó.'}
    tt = mc.phong.phong_xem().get(ph.ma) or ph.dau()
    try:
        khai = {x[0]: x for x in ph.lenh(tt)}
        if lenh not in khai:
            return {'error': 'Phòng này không nhận lệnh đó lúc này.'}
        x = khai[lenh]
        if (len(x) > 3 and x[3] == phong.THU_MUC) != (tep is not None):
            return {'error': 'Lệnh này cần chọn một thư mục trên trang.' if tep is None else 'Lệnh đó không nhận thư mục.'}
        gt = tep if tep is not None else str(b.get('gia_tri', ''))[:900] if len(x) > 2 and x[2] else None
        r = dict((ph.lam(lenh, tt) if gt is None else ph.lam(lenh, tt, gt)) or {})
    except Exception:
        logerr()
        return {'error': 'Phòng %s gặp lỗi khi làm lệnh đó.' % ph.ten}
    if r.pop('hoi_ngay', None):
        mc.phong.phong_goi[ph.ma].set()
    return r if ('msg' in r or 'error' in r) else {'error': 'Phòng ban không trả lời.'}


def act(b):
    do = str(b.get('do', ''))
    if do == 'open':
        t = str(b.get('target', ''))
        if t == 'kho':
            p = KHO
        elif t == 'bao-cao':
            p = BAOCAO
            os.makedirs(p, exist_ok=True)
        elif t == 'khoi-phuc':                # bản đã lấy ra từ Lịch sử phiên bản (trang AI tài liệu)
            p = mc.tro_ly.KHOI_PHUC
            os.makedirs(p, exist_ok=True)
        elif t.startswith('staff:'):
            with lock:
                names = [u['name'] for u in snap['staff_base']]
            if t[6:] not in names:
                return {'error': 'Không có thư mục nhân viên đó trong kho.'}
            p = os.path.join(KHO, 'Nhan-vien', t[6:])
        else:
            return {'error': 'Không mở được chỗ đó.'}
        if not os.path.isdir(p):
            return {'error': 'Thư mục không còn trên máy host.'}
        return mo_tren_host(p)
    if do == 'report':
        ten = mc.bao_cao.make_report()
        mc.phong.hoi_ngay('report')          # thẻ Báo Cáo thấy bản mới ngay, không chờ tới lượt hỏi thăm kế
        return {'msg': 'Phòng Báo Cáo đã lập ' + ten + ' trong _DAU-NAO\\Bao-cao.'}
    if do == 'assign':
        name = str(b.get('staff', ''))
        text = str(b.get('text', '')).strip()[:2000]
        can = str(b.get('can', '') or '').strip().lower()
        with lock:
            names = [u['name'] for u in snap['staff_base']]
            co_vai = [v['name'] for v in snap.get('vai', [])]
        if name not in names:
            return {'error': 'Không có nhân viên đó trong kho.'}
        if can and can not in co_vai:
            return {'error': 'Không có vai đó trong Chung\\Claude\\vai.'}
        if len(text) < 8:
            return {'error': 'Viết rõ việc cần giao, ít nhất 8 ký tự.'}
        try:
            ma = mc.tro_ly.giao_viec(name, text, datetime.datetime.now(), can=can)
        except FileExistsError:
            return {'error': 'Việc này vừa được giao rồi.'}
        return {'msg': 'Đã đặt việc %s vào hộp thư của %s%s. %s sẽ thấy khi máy đồng bộ.' % (
            ma, name, (' cho vai ' + can) if can else '', ('Tác nhân giữ vai %s' % can) if can else 'Claude của ' + name)}
    if do in ('tk_cap', 'tk_khoa', 'tk_quyen'):
        return mc.ban.tk_act(do, b)
    if do == 'zalo_mo':                       # B265a: gỡ chặn giới hạn ngày của bot Zalo cho một người (nút ở Cần để ý)
        return mc.zalo_bot.mo_chan(str(b.get('uid', ''))[:30])
    if do == 'task_lai':
        return mc.tro_ly.viec_lam_lai(str(b.get('staff', '')), str(b.get('id', '')), str(b.get('gop_y', '')))
    if do == 'kn_xoa':
        with mc.tro_ly.kn_lock:
            x = kinh_nghiem.xoa(mc.tro_ly.kn_ds(), str(b.get('id', '')))
            if x:
                mc.tro_ly.kn_luu()
        return {'msg': 'Đã bỏ kinh nghiệm đó. Từ lần giao sau không dặn lại nữa.'} if x else {'error': 'Không còn kinh nghiệm đó.'}
    if do in ('plan', 'plan_ok', 'plan_drop'):
        r = mc.ke_hoach.kh_act(do, b)
        if do != 'plan' and not r.get('error'):
            mc.quan_ly.tien_le_tu_chu('khd:' + str(b.get('id', '')), 'duyệt kế hoạch' if do == 'plan_ok' else 'không duyệt, bỏ kế hoạch')
        return r
    if do in ('doc_ok', 'doc_no'):
        r = mc.tai_lieu.tl_act(do, b)
        if not r.get('error'):
            mc.quan_ly.tien_le_tu_chu('tl:' + str(b.get('ma', '')), 'đưa tài liệu cho người xin' if do == 'doc_ok' else 'không đưa')
        return r
    if do == 'doc_tim':
        q, loai = ' '.join(str(b.get('q', '')).split())[:200], str(b.get('loai', ''))[:40]
        if loai and loai != 'chua' and loai not in tai_lieu.LOAI:
            return {'error': 'Không có mục đó.'}
        ket = {}
        ds, chac = tai_lieu.tim(mc.tai_lieu.TL_DB, q, 30, ket=ket) if q else (tai_lieu.theo_loai(mc.tai_lieu.TL_DB, loai, 40), False)
        if q:
            ds = mc.tai_lieu.hoc_tim_trang(q, ket['bac'], ds, chac)      # B72: nhật ký tìm, xếp theo mức dùng
        if q and loai:
            ds = [d for d in ds if d['loai'] == loai]
        if q:
            mc.tai_lieu.tl_uu(ds)      # tài liệu vừa được tìm mà chưa có tên: vòng đặt tên làm trước
        return {'ds': [{'id': d['id'], 'ten': d['nhan'] or d['ten'], 'co_ten': bool(d['nhan']), 'file': d['ten'], 'loai': d['loai'], 'o': tai_lieu.noi_o(d), 'thu_muc': d['thu_muc'], 'ngay': d['ngay'], 'kb': d['kb'],
                        'ban_sao': d.get('ban_sao', 0)} for d in ds]}
    if do in ('dn_them', 'dn_duyet', 'dn_xoa'):      # B72: bảng từ cùng nghĩa của ô tìm
        return mc.tai_lieu.hoc_act(do, b)
    if do in ('nkn_xem', 'nkn_csv'):                 # B87: màn Nhật ký nhận (ai đẩy gì lên trong ngày)
        return mc.nhat_ky_nhan.nkn_act(do, b)
    if do == 'gy_xem':
        try:
            co = gop_y.da_xem(KHO, str(b.get('ban', '')), str(b.get('ma', '')), str(b.get('ten', ''))[:gop_y.DAI_TRA + 10], time.time())
        except ValueError as e:
            return {'error': str(e)}
        except OSError:
            logerr()
            return {'error': 'Không ghi được lời đáp vào thư mục của bàn đó.'}
        mc.ban.gy_ds(True)
        emit('doc', 'Người điều hành đã xem góp ý của bàn %s%s' % (b.get('ban'), ' và trả lời' if co else ''), owner=str(b.get('ban', '')))
        return {'msg': 'Đã ghi. Người gửi sẽ thấy trong Bàn Việc của họ sau vài chục giây.'}
    if do == 'doc_sua':
        try:
            r = tai_lieu.sua(KHO, mc.tai_lieu.TL_DB, int(b.get('id')), str(b.get('loai', ''))[:40], str(b.get('ten', ''))[:200], time.time())
        except (TypeError, ValueError) as e:
            return {'error': str(e) if isinstance(e, ValueError) and str(e) and 'int()' not in str(e) else 'Không có tài liệu đó.'}
        mc.tai_lieu.TL.update(tai_lieu.thong_ke(mc.tai_lieu.TL_DB))
        emit('doc', 'Người điều hành xếp lại “%s” vào mục %s; máy giữ làm mẫu cho tài liệu cùng kiểu' % (r['ten'], r['loai']))
        return {'msg': 'Đã xếp lại. Từ giờ tài liệu cùng kiểu sẽ được xếp theo cách này.' + (' Bản trong kho đã dời sang %s.' % ('kho mật' if r['kin'] else 'mục mới') if r['doi'] else '')}
    if do == 'ag_sua':                  # người điều hành sửa trạng thái một xã của trang An Giang
        try:
            doi = mc.an_giang.ag_sua(str(b.get('ma', '')), b.get('thay'), 'Người điều hành')
        except (ValueError, TypeError) as e:
            return {'error': str(e) if isinstance(e, ValueError) else 'Giá trị không hợp lệ.'}
        return {'msg': 'Đã lưu.' if doi else 'Không có gì thay đổi.'}
    if do == 'ag_giao':                 # người điều hành duyệt một đề xuất An Giang: thành việc cho bàn phụ trách
        return mc.an_giang.ag_giao(str(b.get('loai', '')))
    if do == 'ag_quyen':                # người điều hành cho một bàn không dùng, chỉ xem, hay xem và sửa trang An Giang
        return mc.an_giang.ag_dat_quyen(b.get('ban'), b.get('muc'))
    if do == 'claude_cap':              # người điều hành đánh dấu bàn đã được cấp tài khoản Claude (hay bỏ dấu): Bàn Việc ở bàn đó bắt đăng nhập Claude
        return mc.claude_cap.cc_dat(b.get('ban'), b.get('cap'))
    if do == 'ag_cu_noi':               # người điều hành gõ tài khoản app cũ một lần: máy chủ chỉ giữ mã gia hạn
        return mc.an_giang.ag_cu_noi(b.get('email'), b.get('mat_khau'))
    if do == 'doc_mo':
        try:
            d = tai_lieu.lay(mc.tai_lieu.TL_DB, int(b.get('id')))
        except (TypeError, ValueError):
            d = None
        p = os.path.join(KHO, d['duong']) if d else ''
        if not d or not os.path.isfile(p):
            return {'error': 'Tài liệu này không còn trong kho.'}
        if tai_lieu.HOC:
            tai_lieu.HOC.lay('', d['id'])      # B72: người điều hành mở tài liệu vừa tìm ra
        return mo_tren_host(os.path.dirname(p) if b.get('thu_muc') else p, ('thư mục chứa ' if b.get('thu_muc') else '') + d['ten'])
    if do == 'ql_undo':
        return mc.quan_ly.ql_hoan_tac(b)
    if do == 'dl_them':
        return mc.quan_ly.dl_them(str(b.get('id', '')), str(b.get('ten', '')))
    if do == 'bt_bo_sung':
        return mc.quan_ly.bt_bo_sung(str(b.get('khoa', '')), str(b.get('ten', '')))
    if do in ('lich_add', 'lich_del', 'lich_bat'):
        return mc.lich.lich_act(do, b)
    if do in ('doi_may_bat', 'doi_may_tat'):
        return mc.doi_may.doi_may_act(do == 'doi_may_bat')
    if do in ('doi_xuat', 'doi_nhap', 'doi_mau'):
        try:
            return mc.lich.doi_act(do)
        except OSError:
            logerr()
            return {'error': 'Không ghi được file đội hình trên máy chủ.'}
            return {'error': 'Syncthing trên máy chủ không làm được việc này. Kiểm tra Syncthing đang chạy.'}
    if do in ('tdk_khoa', 'tdk_mo'):    # B36: gỡ và khoá, hay mở khoá, một bàn tự đăng ký bằng Gmail
        return mc.ban.tdk_act(do, b)
    if do == 'may_duyet':               # B264: duyệt máy xin nối Bàn Việc từ xa bằng mã máy
        return mc.noi_xa.duyet(b)
    if do == 'gdk_ok':                  # người điều hành xác nhận Gmail Drive máy chủ ghi lần đầu cho một bàn
        return mc.ban.gdk_act(b)
    if do == 'mo_bang_ns':              # B69: mở bảng nhân sự để điền Gmail cho bàn chưa được chia sẻ thư mục
        return mc.ban.mo_bang_ns()
    if do == 'update':
        return mc.cap_nhat.update_apply()
    if do == 'skill_share':
        name, ten = str(b.get('staff', '')), str(b.get('skill', ''))
        with lock:
            names = [u['name'] for u in snap['staff_base']]
        if name not in names or not ky_nang.TEN_HOP_LE.match(ten):
            return {'error': 'Không có kỹ năng đó.'}
        nguon, dich = os.path.join(KHO, 'Nhan-vien', name, ky_nang.TEN, ten), os.path.join(KN_CHUNG, ten)
        try:
            if os.path.exists(dich):   # ban chung cu khong bi xoa: chuyen vao Cho-xoa roi moi dat ban moi
                cu = os.path.join(KHO, '_DAU-NAO', 'Cho-xoa', 'ky-nang-%s-%s' % (ten, time.strftime('%Y%m%d-%H%M%S')))
                os.makedirs(os.path.dirname(cu), exist_ok=True)
                gat.doi_ten(dich, cu)     # một bước, không đè, không chép
            os.makedirs(KN_CHUNG, exist_ok=True)
            n, bo = ky_nang.chep(nguon, dich)
        except FileNotFoundError:
            return {'error': 'Không có kỹ năng đó.'}
        except Exception:
            logerr()
            return {'error': 'Không chép được kỹ năng sang phần chung.'}
        return {'msg': 'Đã đưa kỹ năng “%s” của %s thành kỹ năng chung (%d file chữ%s). Máy nhân viên nhận khi thư mục Chung\\Claude được chia sẻ qua đồng bộ.'
                       % (ten, name, n, (', %d file khác không được chép' % bo) if bo else '')}
    if do == 'phong':
        return lenh_phong(b)
    if do == 'notify_test':
        if not notify_cfg():
            return {'error': 'Chưa nối Telegram. Xem docs\\SO-TAY-SU-CO.md, mục Thông báo.'}
        return {'msg': 'Đã gửi một tin thử qua Telegram.'} if notify('Tin thử từ trang điều hành.') else {'error': 'Telegram không nhận tin. Kiểm tra token và chat id.'}
    if do == 'backup':
        return mc.sao_luu.backup_run()
    if do == 'backup_thu':          # thử khôi phục: chép hai tệp từ bản sao lưu về Cho-xoa, so mã băm (chỉ khi người điều hành bấm)
        return mc.sao_luu.THU_KHO.thu_khoi_phuc(str(b.get('dich', '')) or None)
    if do == 'backup_tu_dong':      # bật, tắt sao lưu tự động hằng đêm; chỉ bật được khi đã thử khôi phục đạt
        return mc.sao_luu.THU_KHO.dat_tu_dong(b.get('bat') is True)
    if do == 'cloud_noi':
        return mc.sao_luu.THU_KHO.noi_drive()
    if do == 'cloud_ngat':
        return mc.sao_luu.THU_KHO.ngat_drive()
    if do == 'task':
        hid = str(b.get('model', ''))
        text = ' '.join(str(b.get('text', '')).split())[:2000]
        proj = str(b.get('project') or AO_PROJECT)
        with lock:
            m = next((m for m in snap['models'] if m['id'] == hid), None)
            aok = snap['ao']['ok']
            duan = [p['id'] for p in snap['ao'].get('projects') or []] or [AO_PROJECT]
        if proj not in duan:
            return {'error': 'Dự án này chưa đăng ký trong Agent Orchestrator trên máy host.'}
        if not m or m['auth'] != 'authorized':
            return {'error': 'Model này chưa sẵn sàng trên máy host.'}
        if not aok:
            return {'error': 'Agent Orchestrator không chạy. Mở ứng dụng Orchestrator trên máy host rồi giao lại.'}
        if len(text) < 8:
            return {'error': 'Viết rõ việc cần giao, ít nhất 8 ký tự.'}
        if time.time() - last_task[0] < 30:
            return {'error': 'Vừa giao một việc xong, chờ 30 giây rồi giao tiếp.'}
        last_task[0] = time.time()
        try:
            code, out, err = mc.ao.ao_run(['spawn', '--project', proj, '--harness', hid, '--name', text[:80],
                                     '--prompt', mc.ao.TASK_RULES + text], 120)
        except Exception:
            logerr()
            return {'error': 'Không gọi được Agent Orchestrator.'}
        if code != 0:
            return {'error': 'Agent Orchestrator không mở được phiên: ' + (err or out).strip()[-200:]}
        return {'msg': 'Đã giao cho %s trong dự án %s. Phiên mới đang mở trong Agent Orchestrator, xong sẽ có PR chờ duyệt.' % (m['label'], proj)}
    return {'error': 'Không có việc đó.'}


def snapshot(since):
    with lock:
        s = json.loads(json.dumps(snap))
        ev = [e for e in events if e['id'] > since]
        s['events'] = ev[-40:] if since else ev[-25:]
        s['last_event'] = mc.nen._ev
        s['now'] = time.time()
    try:
        s['watch'] = mc.bao_cao.attention(s)
    except Exception:
        logerr()
        s['watch'] = []
    try:        # B106: việc chủ cần bấm hôm nay của từng phòng (màn Hôm nay); chỉ số đếm và giờ
        ttp = mc.phong.phong_xem()
        s['hom_nay'] = [w for ph in mc.phong.PHONG + mc.phong.co_san()
                        for w in phong.dieu_hom_nay(ph, ttp.get(ph.ma) or ph.dau(), s['now'], mc.phong.phong_bao_loi(ph.ma))]
    except Exception:
        logerr()
        s['hom_nay'] = []
    s['ke_hoach'] = mc.ke_hoach.kh_ds()
    for u in s.get('staff') or []:       # B69: sáu nấc Drive của từng bàn và lần cuối máy báo, cho thẻ bàn trên trang điều hành
        try:
            u['drive'] = mc.ban.drive_ban(u['name'])
        except Exception:
            logerr()
    s['muc_luc'] = dict(mc.tai_lieu.TL, loai=list(tai_lieu.LOAI), chot=dict(mc.tai_lieu.TL_CHOT), goi=[mc.tro_ly.ai_xem()['ten'], mc.tro_ly.TL_TRAN],
                        dat_ten=mc.tai_lieu.tl_tien_do(), vuot=[c['text'] for c in mc.tai_lieu.tl_canh_suc()])
    s['lich'] = mc.lich.lich_xem()
    try:
        s['so_lay'] = mc.duyet.sl_xem()        # B35: ai lấy tài liệu nào, tên giống bí mật đã che
    except Exception:
        logerr()
        s['so_lay'] = []
    try:
        s['nk_duyet'] = mc.duyet.dv_nk()       # B59: ai duyệt hay trả lại tệp nào, lúc nào
    except Exception:
        logerr()
        s['nk_duyet'] = []
    try:
        s['hoc_tim'] = mc.tai_lieu.hoc_xem()   # B72: từ cùng nghĩa và câu tìm không ra
    except Exception:
        logerr()
        s['hoc_tim'] = {}
    try:
        s['su_dung'] = mc.tai_lieu.tl_su_dung()     # B124: Sử dụng Bàn Việc hôm nay (câu tìm, tệp mở, màn mở)
    except Exception:
        logerr()
        s['su_dung'] = {}
    s['an_giang'] = mc.an_giang.ag_xem()
    s['doi_may'] = mc.doi_may.doi_may_xem()
    s['kinh_nghiem'] = mc.tro_ly.kn_xem()
    s['goi_ai'] = mc.tro_ly.ai_xem()
    s['quan_ly'] = {'bat': mc.quan_ly.QL_BAT, 'tu_quyet': mc.quan_ly.QL_TU_QUYET, 'claude': os.path.exists(CLAUDE), 'nhip': mc.quan_ly.QL['nhip'], 'lan_cuoi': mc.quan_ly.QL['lan_cuoi'], 'dieu_le': mc.quan_ly.DIEU_LE if os.path.isfile(mc.quan_ly.DIEU_LE) else '',
                    'so_tay': mc.quan_ly.SO_TAY if os.path.isfile(mc.quan_ly.SO_TAY) else '', 'tien_le': len(quan_ly.doc_tien_le(mc.quan_ly.TIEN_LE)),
                    'cho_chu': mc.quan_ly.QL['cho_chu'], 'qd': list(mc.quan_ly.QL['qd'])[-12:][::-1], 'hom_nay': [sum(c[0] for c in mc.quan_ly.ql_thong_ke()['ngay'].values()), sum(c[1] for c in mc.quan_ly.ql_thong_ke()['ngay'].values())]}
    try:
        s['watch'] += mc.dang_nhap.can_de_y()
        s['watch'] += mc.ban.tdk_can_de_y()
        s['watch'] += mc.noi_xa.nx_can_de_y(s['now'])
        s['watch'] += mc.ban.gdk_can_de_y()
        s['watch'] += mc.ban.cs_can_de_y()
        s['watch'] += mc.ban.cg_can_de_y(s['now'])
        s['watch'] += mc.quan_ly.ql_can_de_y()
        s['watch'] += mc.quan_ly.bt_can_de_y()
        if mc.tro_ly.AI_TRAN and s['goi_ai']['so'] >= mc.tro_ly.AI_TRAN:
            s['watch'].append({'muc': 'vua', 'ma': 'tran-ai', 'text': 'Hôm nay máy chủ đã gọi AI đủ %d lần, chạm trần.' % mc.tro_ly.AI_TRAN,
                               'goi_y': 'Đầu não, quản lý và đặt tên tài liệu nghỉ tới ngày mai. Nâng tran_goi_ai trong cau-hinh.json nếu mức này thấp quá.', 'ai': ''})
        s['watch'] += mc.tai_lieu.tl_can_de_y()
        s['watch'] += mc.duyet.cp_can_de_y()
        s['watch'] += mc.duyet.dv_can_de_y()
        s['watch'] += mc.ban.gy_can_de_y()
        s['watch'] += ke_hoach.can_de_y(s['ke_hoach'], s['now'])
        s['watch'] += vong.can_de_y(s['now'])
        s['watch'] += mc.an_giang.ag_can_de_y()
    except Exception:
        logerr()
    staff, tasks = s.pop('staff_base', []), []
    cung = mc.ban.cung_nguoi()               # B63: bàn phụ của cùng một người: trang hiện một người hai máy, Gmail theo bàn chính
    ph = hop_thu.ban_phat_hanh(mc.phat_hanh.PH_DIR) or {}
    moi = ph.get('phien_ban')     # B83: bản Bàn Việc mới nhất, cho dòng bản trên thẻ bàn
    s['ban_cu'] = mien.ban_cu_lau(mc.bao_cao.ban_ke(staff), moi, ph.get('luc'), s['now'])     # B171: bàn chạy bản cũ quá 24 giờ
    for u in staff:
        u['ban_viec'] = mien.ban_viec_dong(u.get('may_nay'), moi)
        try:
            u['video_dau'] = mc.video_dau.dong(u['name'])      # B133: bàn đã xem hết video hướng dẫn lúc nào
        except Exception:
            logerr()
        if u['name'] in cung:
            u['cung_nguoi'] = cung[u['name']]
        u['devices'] = []          # B43: không còn Syncthing nên máy chủ không biết máy nào của bàn đang nối
        u['tai_khoan'] = mc.ban.tk_xem(u['name'])          # B36 F1: quyền theo máy chủ, không theo tệp máy ghi được
        try:
            u['gmail'] = mc.ban.gmail_ban(cung.get(u['name'], u['name']))      # spec 018: Gmail chuẩn của bàn, chỉ trên trang điều hành
        except Exception:
            logerr()
            u['gmail'] = {'tt': 'chua-co-thu-muc', 'ho_ten': '', 'gmail': ''}
        loc, luc = u.pop('claude_loc', None), u.pop('claude_luc', 0)   # khoá claude thô (có email) không bao giờ ra /api/state; tuổi theo mốc của lần mở
        try:
            u['claude'] = mien.claude_ban(loc, mien.loi_ke_con_moi(luc, s['now']),u['gmail'].get('gmail') if u['gmail'].get('tt') == 'co' else '',
                                          mc.claude_cap.cc_co(u['name']))
        except Exception:                                  # lỗi bất ngờ (sổ dấu sửa tay...) không làm hỏng /api/state và ban-nay.json
            logerr()
            u['claude'] = mien.claude_ban(None, False, '', False)
        tasks += u.pop('tasks', [])
    s['staff'] = staff
    s['watch'] += [w for u in staff for w in mien.can_de_y_claude(u['name'], u['claude']['tt'], u['claude']['da_cap'], u['claude']['gmail_khop'], u['claude']['canh_bao'])]
    s['watch'] = mc.suc_khoe.sk_can_de_y() + s['watch']       # B85: Claude trên máy chủ hỏng liền: chỉ trang điều hành Host, không vào báo cáo
    mo = sorted((t for t in tasks if t['state'] != mien.XONG), key=lambda t: t['created'])[:100]
    xong = sorted((t for t in tasks if t['state'] == mien.XONG), key=lambda t: t['updated'], reverse=True)[:15]
    s['tasks'] = mo + xong
    try:
        s['ver'] = int(os.path.getmtime(os.path.join(HERE, 'index.html')))
        s['guard'] = time.time() - os.path.getmtime(BEAT) < 100
    except OSError:
        s.setdefault('ver', 0)
        s['guard'] = False
    try:     # tín hiệu sống: chỉ tình trạng, không bao giờ có địa chỉ; hỏng thì null, trang vẫn chạy
        s['tin_hieu_song'] = mien.tin_hieu_song(doc_tin_hieu_song(), s['now'], tin_hieu_song_dat(), s['guard'])
    except Exception:
        logerr()
        s['tin_hieu_song'] = None
    try:     # lần khởi động có phục hồi gần nhất (B22): chỉ tên sổ trong Nhat-ky và số đếm; hỏng thì null
        s['phuc_hoi'] = mc.phuc_hoi.trang_thai()
    except Exception:
        logerr()
        s['phuc_hoi'] = None
    tt = mc.phong.phong_xem()
    s['phong'] = [phong.mo_ta(ph, tt.get(ph.ma) or ph.dau(), s['now'], mc.phong.phong_bao_loi(ph.ma)) for ph in mc.phong.PHONG]
    s['toa'] = [phong.mo_ta(ph, tt.get(ph.ma) or ph.dau(), s['now'], mc.phong.phong_bao_loi(ph.ma)) for ph in mc.phong.co_san()]   # thẻ của ba toà có sẵn
    s['kenh_ban'] = mc.kenh_ban.tinh_trang()     # B44: kênh bàn (cổng, mã chứng chỉ để đối chiếu, bàn nào vừa nói chuyện)
    s['name'] = TEN_NGAN
    s['org'] = TEN_CONG_TY
    s['notify'] = bool(notify_cfg())
    s['conf'] = {'kho': KHO, 'bao_cao': '%02d:%02d' % REPORT_AT, 'sao_luu': '%02d:%02d' % BACKUP_AT, 'nhac_viec': '%02d:%02d' % REMIND_AT,
                 'tu_cap_nhat': mc.cap_nhat.AUTO_UPDATE, 'ten_cong_ty': TEN_CONG_TY}
    return s


class H(http.server.BaseHTTPRequestHandler):
    server_version = 'TrungTam/2'

    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype, them=()):
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('X-Frame-Options', 'SAMEORIGIN')     # trang lạ không lồng được trang điều hành vào khung để lừa bấm nút
        for k, v in them:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code, obj, them=()):
        self._send(code, json.dumps(obj, ensure_ascii=False).encode('utf-8'), 'application/json; charset=utf-8', them)

    def do_GET(self):
        if self.headers.get('Host', '') not in ALLOWED_HOSTS:
            return self._send(403, b'forbidden', 'text/plain')
        u = urllib.parse.urlparse(self.path)
        if u.path == '/api/ping':
            return self._json(200, {'ok': 1, 'app': 'thien-khu', 'org': TEN_CONG_TY, 'phuc_hoi': mc.phuc_hoi.ping()})
        if u.path == '/api/dang-nhap':
            return self._json(200, mc.dang_nhap.tinh_trang(self.headers.get('Cookie', '')))
        if u.path in mc.dang_nhap.TRANG_CAN_PHIEN and not mc.dang_nhap.duoc_vao(self.headers.get('Cookie', '')):
            return self._send(303, b'', 'text/plain', [('Location', '/dang-nhap')])
        if u.path == '/api/su-kien-tram':
            return self._su_kien_tram()
        if u.path == '/api/suc-khoe':                                        # B85: màn Sức khoẻ, chỉ cho người vào được trang điều hành
            if not mc.dang_nhap.duoc_vao(self.headers.get('Cookie', '')):
                return self._send(401, b'', 'text/plain', [('X-Can-Dang-Nhap', '1')])
            try:
                return self._json(200, mc.suc_khoe.api())
            except Exception:
                logerr()
                return self._json(200, {'error': 'Máy host gặp lỗi khi đọc số sức khoẻ.'})
        if u.path == '/api/han-muc-api':                                     # B265a-2: thẻ Hạn mức API, chỉ đọc, chỉ cho người vào được trang điều hành
            if not mc.dang_nhap.duoc_vao(self.headers.get('Cookie', '')):
                return self._send(401, b'', 'text/plain', [('X-Can-Dang-Nhap', '1')])
            return self._json(200, mc.han_muc_api.doc_han_muc())
        if u.path == '/api/state':
            try:
                since = int(urllib.parse.parse_qs(u.query).get('since', ['0'])[0])
            except ValueError:
                since = 0
            s = snapshot(since)
            if not mc.dang_nhap.duoc_vao(self.headers.get('Cookie', '')):     # email Claude chỉ cho người đã vào được trang điều hành
                for st in s['staff']:
                    st['claude'].pop('email', None)
                s['so_lay'] = []                                              # B35: sổ ai lấy tài liệu nào cũng vậy
                s['nk_duyet'] = []                                            # B59: nhật ký duyệt cũng vậy
                s['hoc_tim'] = {}                                             # B72: câu các bàn đã tìm là dữ liệu nội bộ
                s['su_dung'] = {}                                             # B124: nhật ký sử dụng Bàn Việc cũng vậy
                s['watch'] = [w for w in s['watch'] if not mien.la_muc_chi_phi(w)]      # chủ 01/01 22:11: chi phí AI/API (hạn mức, USD, token) chỉ anh Cường xem
            return self._json(200, s)
        if u.path in STATIC:
            name, ctype = STATIC[u.path]
            try:
                with open(os.path.join(HERE, name), 'rb') as f:
                    return self._send(200, f.read(), ctype)
            except OSError:
                pass
        self._send(404, b'not found', 'text/plain')

    def _su_kien_tram(self):
        """B44: luồng SSE bàn ⇄ máy chủ cho trang (hình động B45). Cần vào được trang; giữ một luồng nên có giới hạn người nghe."""
        if not mc.dang_nhap.duoc_vao(self.headers.get('Cookie', '')):
            return self._send(401, b'', 'text/plain')
        if not mc.su_kien_tram.nhan_cho():
            return self._send(503, 'Đã đủ người nghe, thử lại sau.'.encode('utf-8'), 'text/plain; charset=utf-8', [('Retry-After', '30')])
        try:
            self.send_response(200)
            self.send_header('Content-Type', 'text/event-stream; charset=utf-8')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.end_headers()

            def viet(b):
                self.wfile.write(b)
                self.wfile.flush()
            mc.su_kien_tram.phuc_vu(viet, mc.su_kien_tram.tu_dau(self.headers.get('Last-Event-ID')))
        except OSError:
            pass                                            # người nghe đóng trang
        finally:
            mc.su_kien_tram.tra_cho()

    def do_POST(self):
        ok = self.headers.get('Host', '') in ALLOWED_HOSTS and self.headers.get('X-DauNao') == '1' \
            and 'application/json' in self.headers.get('Content-Type', '') \
            and self.headers.get('Origin', 'http://' + self.headers.get('Host', '')) in ALLOWED_ORIGINS
        try:
            n = max(0, min(int(self.headers.get('Content-Length', '0')), 1700000 if self.path == '/api/skill' else 12000))
            raw = self.rfile.read(n)
        except Exception:
            raw = b''
        if not ok or self.path not in mc.dang_nhap.LENH_CAN_PHIEN + mc.dang_nhap.DUONG_DN + ('/api/zalo',):
            return self._send(403, b'forbidden', 'text/plain')
        try:
            body = json.loads(raw.decode('utf-8'))
            if not isinstance(body, dict):
                body = {}
        except Exception:
            body = {}
        if self.path == '/api/zalo':            # B265a: bot Zalo trên cùng máy, xác thực bằng khoá riêng (không phải phiên đăng nhập trang)
            try:
                code, res = mc.zalo_bot.zb_api(self.headers.get('X-Khoa-Zalo', ''), body)
            except Exception:
                logerr()
                code, res = 200, {'chu': 'Máy chủ công ty đang bận, thử lại sau ít phút.', 'ban': True}
            return self._json(code, res)
        if self.path in mc.dang_nhap.DUONG_DN:
            try:
                code, res, ck = mc.dang_nhap.xu_ly(self.path, body, self.headers.get('Cookie', ''))
            except Exception:
                logerr()
                code, res, ck = 500, {'error': 'Máy host gặp lỗi khi đăng nhập.'}, None
            return self._json(code, res, [('Set-Cookie', ck)] if ck else ())
        if not mc.dang_nhap.duoc_lenh(self.path, self.headers.get('Cookie', ''), self.headers.get('X-Khoa-May', ''), body):
            return self._json(401, {'error': 'Trang điều hành đã có mật khẩu: đăng nhập lại để làm việc này.'}, [('X-Can-Dang-Nhap', '1')])
        if self.path == '/api/tai-lieu' or (self.path == '/api/ask' and str(body.get('che_do') or '') == 'tai-lieu'):
            duoc, ly_do = mc.dang_nhap.duoc_quan_tri(self.headers.get('Cookie', ''))    # AI tài liệu: chỉ quản trị viên có phiên, xét ở đây
            if not duoc:
                return self._json(403, {'error': ly_do, 'can_quan_tri': True})
        if self.path == '/api/tai-lieu':
            try:
                res = mc.tro_ly.tai_lieu_api(body)
            except Exception:
                logerr()
                res = {'error': 'Máy host gặp lỗi khi khai thác tài liệu.'}
            return self._json(200, res)
        if self.path == '/api/skill':
            try:    # B76: thân có 'phong' là thư mục người điều hành chọn cho một lệnh phòng khai kiểu thư mục; không thì là kỹ năng chung như cũ
                res = lenh_phong({'ma': body.get('phong'), 'lenh': body.get('lenh')}, body['files'] if isinstance(body.get('files'), list) else []) \
                    if 'phong' in body else mc.tro_ly.tai_ky_nang(body)
            except Exception:
                logerr()
                res = {'error': 'Máy host gặp lỗi khi nhận kỹ năng.'}
            emit('skill', str(res.get('msg') or res.get('error') or '')[:200])
            return self._json(200, res)
        if self.path == '/api/act':
            try:
                res = act(body)
                do = str(body.get('do', ''))[:20]
                if ghi_lenh(body, res) and do in ('assign', 'task', 'task_lai', 'kn_xoa', 'tk_cap', 'tk_khoa', 'tk_quyen', 'backup', 'backup_thu', 'backup_tu_dong', 'cloud_noi', 'cloud_ngat', 'update', 'report', 'skill_share', 'phong', 'plan_ok', 'plan_drop', 'doc_ok', 'doc_no', 'tdk_khoa', 'tdk_mo', 'may_duyet', 'gdk_ok', 'mo_bang_ns'):
                    emit('act', 'Lệnh từ trang: %s → %s' % (do, str(res.get('msg') or res.get('error') or '')[:160]),
                         do=do, ok='msg' in res, staff=str(body.get('staff', ''))[:40], model=str(body.get('model', ''))[:30])
                return self._json(200, res)
            except Exception:
                logerr()
                return self._json(200, {'error': 'Máy host gặp lỗi khi làm việc này.'})
        q = str(body.get('q', '')).strip()[:500]
        if not q:
            return self._json(400, {'error': 'Thiếu câu hỏi.'})
        che_do = str(body.get('che_do') or 'he-thong')          # không ghi: Hỏi hệ thống, như trang cũ
        if che_do not in mc.tro_ly.CHE_DO:
            return self._json(400, {'error': 'Chế độ hỏi không hợp lệ.'})
        self._json(200, mc.tro_ly.ask(q, che_do))


class S(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = False
