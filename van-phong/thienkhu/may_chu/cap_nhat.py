# -*- coding: utf-8 -*-
"""Tự cập nhật phần mềm từ git (chỉ tiến thẳng trên main), kiểm tra rồi mới khởi động lại; vòng cập nhật.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (phần khác của máy chủ gọi theo tên phần: mc.ke_hoach.kh_tick)

from thienkhu.may_chu.nen import _BI_MAT_ND  # noqa: E402  (dạng bí mật: che trước khi ghi đầu ra lệnh kiểm vào nhật ký)

REPO = os.path.dirname(HERE)
AUTO_UPDATE = str(conf('tu_cap_nhat', 'THIENKHU_AUTO_UPDATE', '1')).lower() not in ('0', 'false')
updating = threading.Lock()
KIEM_LOG, KIEM_HONG = 'cap-nhat-kiem.log', 'cap-nhat-kiem-hong.log'   # trong Nhat-ky: lượt kiểm gần nhất (ghi đè), bản giữ lại của lượt hỏng gần nhất
KIEM_TOI_DA = 256 * 1024                                              # chỉ giữ chừng này byte cuối của đầu ra
HAN_BUOC = 180                                                        # giây: biên dịch, bản dựng


def han_kiem_thu():
    """Hạn giây của bước kiểm thử (mặc định 600; đổi bằng kiem_thu_toi_da trong cau-hinh.json hay THIENKHU_KIEM_THU_TOI_DA).
    Giá trị không phải số nguyên dương thì dùng mặc định; không bao giờ dưới HAN_BUOC."""
    try:
        v = int(str(conf('kiem_thu_toi_da', 'THIENKHU_KIEM_THU_TOI_DA', '600')).strip())
    except (TypeError, ValueError):
        v = 600
    return max(v, HAN_BUOC) if v > 0 else 600


def _so_kiem(cu, moi):
    """Mở sổ ghi đầu ra các lệnh kiểm của lượt cập nhật này (Nhat-ky\\cap-nhat-kiem.log, ghi đè lượt trước).
    Không mở được thì None: các lệnh kiểm chạy như trước, đầu ra bỏ đi."""
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        f = open(os.path.join(LOG_DIR, KIEM_LOG), 'wb')
        f.write(('Kiểm bản mới %s (đang chạy %s) lúc %s\n' % (moi, cu, time.strftime('%d/%m/%Y %H:%M:%S'))).encode('utf-8'))
        f.flush()
        return f
    except OSError:
        return None


def _xong_so_kiem(so, ok, hong=KIEM_HONG):
    """Đóng sổ kiểm: che các dạng bí mật (nen._BI_MAT_ND), chỉ giữ KIEM_TOI_DA byte cuối; lượt hỏng thì chép thêm thành `hong` (trong Nhat-ky).
    Trả về tên các bài kiểm hỏng đọc được trong đầu ra (tối đa 10). Lỗi ở đây không đổi kết quả kiểm."""
    if not so:
        return []
    try:
        p = so.name
        so.close()
        with open(p, 'rb') as f:
            b = f.read()
        if len(b) > KIEM_TOI_DA:
            b = '... (bỏ phần đầu)\n'.encode('utf-8') + b[-KIEM_TOI_DA:]
        chu = b.decode('utf-8', 'replace')
        bai = []                                  # tên bài hỏng (mô-đun.lớp.bài, chỉ chữ số gạch dưới và dấu chấm): đọc trước khi che
        for m in re.finditer(r'^(?:FAIL|ERROR): \S+ \(([\w.]+)\)', chu, re.M):
            if m.group(1) not in bai:
                bai.append(m.group(1))
        chu = _BI_MAT_ND.sub('[đã che]', chu) + ('\n===== Bài hỏng: %s\n' % ', '.join(bai) if bai else '')
        gat.ghi_de(p, chu, ma_hoa='utf-8', xuong_dong='')
        if not ok:
            gat.chep(p, os.path.join(LOG_DIR, hong))
        return bai[:10]
    except Exception:
        logerr()
        return []


def chay_buoc_kiem(cu, moi):
    """Ba bước kiểm của mã đang có trên đĩa (biên dịch, bản dựng, cả bộ kiểm thử), dùng chung cho lượt tự cập nhật và lượt tự phát hành.
    Cùng lệnh, cùng hạn, cùng môi trường tắt tự cập nhật (bộ kiểm thử chạy trong đó không tự cập nhật, không tự phát hành),
    cùng sổ Nhat-ky\\cap-nhat-kiem.log đã che bí mật. Trả về (đạt, lý do, tên bài hỏng)."""
    py = os.path.join(os.path.dirname(sys.executable), 'python.exe')
    py = py if os.path.exists(py) else sys.executable
    ok, ly_do = True, ''
    so = _so_kiem(cu, moi)          # đầu ra các lệnh kiểm vào Nhat-ky; không mở được thì bỏ đi như trước
    for ten, cmd, han in (('biên dịch', [py, '-m', 'py_compile', os.path.join(HERE, 'server.py'), os.path.join(HERE, 'canh-gac.pyw')], HAN_BUOC),
                          ('bản dựng', [py, os.path.join(HERE, 'src', 'build.py'), '--check'], HAN_BUOC),
                          ('kiểm thử', [py, os.path.join(HERE, 'test_server.py')], han_kiem_thu())):
        ra = so or subprocess.DEVNULL
        try:
            if so:
                so.write(('\n===== %s: %s\n' % (ten, ' '.join(os.path.basename(x) for x in cmd[1:]))).encode('utf-8'))
                so.flush()
            r = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=ra, stderr=ra, timeout=han,
                               creationflags=NOWIN, env=dict(os.environ, THIENKHU_AUTO_UPDATE='0', KIEM_GIAO_DIEN='0'))   # tự cập nhật không mở trình duyệt
            if r.returncode != 0:
                ok, ly_do = False, 'bước %s, mã thoát %d' % (ten, r.returncode)
                break
        except subprocess.TimeoutExpired:
            ok, ly_do = False, 'bước %s quá %d giây' % (ten, han)
            break
        except Exception as e:
            ok, ly_do = False, 'bước %s không chạy được (%s)' % (ten, type(e).__name__)
            break
    return ok, ly_do, _xong_so_kiem(so, ok)


DAU_KIEM = 'cap-nhat-dat.json'     # trong Nhat-ky: commit đầy đủ vừa qua đủ ba bước kiểm trên máy này (data-model mục 1)
_SHA = re.compile(r'[0-9a-f]{40}')


def ghi_dau_kiem(commit):
    """Ghi dấu kiểm đạt cho commit (sha đầy đủ 40 ký tự hex thường; khác thì không ghi gì). Ghi tệp tạm rồi đổi tên; lỗi ghi không đổi kết quả."""
    if not isinstance(commit, str) or not _SHA.fullmatch(commit):
        return False
    p = os.path.join(LOG_DIR, DAU_KIEM)
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        gat.ghi_json(p, {'commit': commit, 'luc': time.time()}, ma_hoa='utf-8')   # hạng K: dựng lại ở lượt kiểm sau
        return True
    except OSError:
        logerr()
        return False


def doc_dau_kiem():
    """Commit đầy đủ của dấu kiểm đạt, hay None khi tệp vắng, hỏng hay sai dạng."""
    try:
        with open(os.path.join(LOG_DIR, DAU_KIEM), encoding='utf-8') as f:
            d = json.load(f)
        c = d.get('commit') if isinstance(d, dict) else None
        return c if isinstance(c, str) and _SHA.fullmatch(c) else None
    except (OSError, ValueError):
        return None


def git(*args, timeout=90):
    exe = shutil.which('git') or r'C:\Program Files\Git\cmd\git.exe'
    env = dict(os.environ, GIT_TERMINAL_PROMPT='0')
    r = subprocess.run([exe, '-C', REPO] + list(args), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       timeout=timeout, creationflags=NOWIN, env=env)
    return r.returncode, r.stdout.decode('utf-8', 'replace').strip()


def update_check(fetch=True):
    """So ban dang chay voi origin/main. Chi doc, khong doi gi trong repo."""
    u = {'ok': False, 'branch': None, 'head': None, 'behind': 0, 'dirty': False, 'merged': False, 'checked': time.time(), 'auto': AUTO_UPDATE}
    try:
        if fetch:
            git('fetch', '-q', 'origin', 'main')
        c, u['branch'] = git('rev-parse', '--abbrev-ref', 'HEAD')
        if c == 0:
            u['head'] = git('rev-parse', '--short', 'HEAD')[1]
            u['behind'] = int(git('rev-list', '--count', 'HEAD..origin/main')[1] or 0)
            u['dirty'] = bool(git('status', '--porcelain', '--untracked-files=no')[1])
            u['merged'] = u['branch'] != 'main' and git('merge-base', '--is-ancestor', 'HEAD', 'origin/main')[0] == 0
            u['ok'] = True
    except Exception:
        pass
    with lock:
        snap['update'] = u
    return u


def ve_main(u):
    """May host dang o mot nhanh thu ma nhanh do da duoc gop vao main thi tu ve main. Khong ai phai nho chuyen lai bang tay."""
    if not (AUTO_UPDATE and u['ok'] and u['merged'] and not u['dirty'] and u['branch'] not in ('main', 'HEAD')):
        return u
    old = git('rev-parse', 'HEAD')[1]
    if git('checkout', '-q', 'main')[0] != 0:
        return u
    emit('update', 'Nhánh %s đã được gộp vào main nên máy host tự chuyển về main' % u['branch'])
    u2 = update_check(fetch=False)
    if u2['ok'] and not u2['behind'] and git('diff', '--quiet', old, 'HEAD')[0] != 0:
        mc.phuc_hoi.ghi_tat_sach()                         # tự thoát có chủ ý: lần khởi động sau không coi là sập
        threading.Timer(2.0, lambda: os._exit(0)).start()  # ma tren dia da khac ban dang chay: de linh canh dung lai
    return u2


def update_apply(auto=False):
    """Keo ban moi tu origin/main (chi tien thang), kiem tra, roi khoi dong lai. Hong thi quay ve ban cu."""
    if not updating.acquire(blocking=False):
        return {'error': 'Đang cập nhật dở.'}
    try:
        u = ve_main(update_check())
        if not u['ok']:
            return {'error': 'Không đọc được trạng thái git của phần mềm.'}
        if u['branch'] != 'main':
            return {'error': 'Máy host đang ở nhánh %s chứ không phải main nên không tự cập nhật.' % u['branch']}
        if u['dirty']:
            return {'error': 'Mã trên máy host đang có sửa đổi chưa lưu vào git nên không tự cập nhật.'}
        if not u['behind']:
            return {'msg': 'Phần mềm đang ở bản mới nhất (%s).' % u['head']}
        if mc.sao_luu.THU_KHO.ban():       # khởi động lại giữa lượt chép thì lượt đó dở dang: chờ xong rồi cập nhật
            return {'error': 'Phòng Sao Lưu đang chép hay đang thử khôi phục; cập nhật sau khi xong lượt này.'}
        old = git('rev-parse', 'HEAD')[1]
        if git('merge', '--ff-only', 'origin/main')[0] != 0:
            return {'error': 'Không kéo được bản mới (không tiến thẳng được từ bản hiện tại).'}
        moi = git('rev-parse', '--short', 'HEAD')[1]
        ok, ly_do, bai = chay_buoc_kiem(u['head'], moi)
        if not ok:
            git('reset', '--hard', old)
            update_check(fetch=False)
            emit('update', 'Bản mới %s không qua được kiểm tra (%s) nên đã quay về bản cũ %s.%s Chi tiết: Nhat-ky\\%s' % (
                moi, ly_do, u['head'], (' Bài hỏng: %s.' % ', '.join(bai)) if bai else '', KIEM_HONG))
            notify('Bản mới trên main không qua được kiểm tra nên đã quay về bản cũ.')
            return {'error': 'Bản mới không qua được kiểm tra (%s). Đã quay về bản cũ. Chi tiết trong Nhat-ky\\%s.' % (ly_do, KIEM_HONG)}
        ghi_dau_kiem(git('rev-parse', 'HEAD')[1])   # dấu kiểm đạt gắn đúng commit này: máy chủ khởi động bằng nó thì được tự phát hành Bàn Việc
        new = git('rev-parse', '--short', 'HEAD')[1]
        emit('update', 'Phần mềm cập nhật từ %s lên %s, máy chủ sẽ khởi động lại' % (u['head'], new))
        notify('Đã cập nhật từ %s lên %s%s. Máy chủ đang khởi động lại.' % (u['head'], new, ' (tự động)' if auto else ''))
        mc.phuc_hoi.ghi_tat_sach()                         # tự thoát có chủ ý: lần khởi động sau không coi là sập
        threading.Timer(2.0, lambda: os._exit(0)).start()  # linh canh dung lai ban moi
        return {'msg': 'Đã kéo bản %s. Máy chủ khởi động lại trong khoảng một phút, trang sẽ tự tải lại.' % new}
    finally:
        updating.release()


def update_tick():
    """Một lượt của vòng cập nhật: có bản mới trên main thì kéo, kiểm, khởi động lại; không có thì xét tự phát hành Bàn Việc
    (mc.phat_hanh, lỗi ở đó không làm hỏng lượt cập nhật)."""
    u = ve_main(update_check())
    if AUTO_UPDATE and u['ok'] and u['behind'] and u['branch'] == 'main' and not u['dirty']:
        update_apply(auto=True)
        return
    ph = getattr(mc, 'phat_hanh', None)
    if ph is None:
        return
    try:
        ph.tu_phat_hanh(u)
    except Exception:
        logerr()
    try:     # tệp cài vừa làm lại thì đưa lên link tải cố định (mc.tai_ban_viec); lỗi ở đó không làm hỏng lượt
        mc.tai_ban_viec.tbv_tick()
    except Exception:
        logerr()
    try:     # B48: tệp cài của bản đang thử lên link thứ hai, chỉ gửi cho bàn thử
        mc.tai_ban_viec.tbv_thu_tick()
    except Exception:
        logerr()


def update_loop():
    time.sleep(45)
    while True:
        try:
            update_tick()
        except Exception:
            logerr()
        time.sleep(1800)
