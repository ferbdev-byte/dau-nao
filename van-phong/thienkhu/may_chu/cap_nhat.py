# -*- coding: utf-8 -*-
"""Tự cập nhật phần mềm từ git (chỉ tiến thẳng trên main), kiểm tra rồi mới khởi động lại; vòng cập nhật.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (phần khác của máy chủ gọi theo tên phần: mc.ke_hoach.kh_tick)

from thienkhu.may_chu.nen import _BI_MAT_ND  # noqa: E402  (dạng bí mật: che trước khi ghi đầu ra lệnh kiểm vào nhật ký)
import tempfile  # noqa: E402  (cây tạm của bản đang chạy để chạy lại bài hỏng, B125)

REPO = os.path.dirname(HERE)
AUTO_UPDATE = str(conf('tu_cap_nhat', 'THIENKHU_AUTO_UPDATE', '1')).lower() not in ('0', 'false')
updating = threading.Lock()
KIEM_LOG, KIEM_HONG = 'cap-nhat-kiem.log', 'cap-nhat-kiem-hong.log'   # trong Nhat-ky: lượt kiểm gần nhất (ghi đè), bản giữ lại của lượt hỏng gần nhất
KIEM_TOI_DA = 256 * 1024                                              # chỉ giữ chừng này byte cuối của đầu ra
HAN_BUOC = 180                                                        # giây: biên dịch, bản dựng
# B125: vòng xem main mỗi 5 phút (gộp xong chừng 5 phút máy host thấy, cộng chừng 20 phút bộ kiểm); tự phát hành Bàn Việc vẫn 30 phút một lần.
CHO_LUOT, PHAT_HANH_MOI = 300, 6
THU_LAI_HONG = 2 * 3600       # bản mới hỏng kiểm thì chờ chừng này mới kiểm lại đúng bản đó (bài chập chờn); main có bản mới hơn thì kiểm ngay
SO_LUOT = 'cap-nhat.jsonl'    # trong Nhat-ky: mỗi lượt của vòng một dòng (đang chạy bản nào, main bản nào, làm gì, vì sao)
_HONG = {}                    # {'moi': mã ngắn bản main vừa hỏng kiểm, 'luc': giờ}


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


def ghi_luot(**d):
    """Một dòng vào sổ lượt Nhat-ky\\cap-nhat.jsonl; sổ quá 512 KB thì giữ 1000 dòng cuối. Lỗi ghi không đổi lượt cập nhật."""
    p = os.path.join(LOG_DIR, SO_LUOT)
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        if os.path.exists(p) and os.path.getsize(p) > 512 * 1024:
            with open(p, encoding='utf-8', errors='replace') as f:
                cuoi = ''.join(f.readlines()[-1000:])
            try:
                gat.ghi_de(p, cuoi, ma_hoa='utf-8', xuong_dong='')   # B274: thay SAU khi đóng tệp đọc (Windows từ chối thay tệp còn mở: sổ đứng từ 27/12)
            except OSError:
                logerr()                                              # cắt gọn không được thì vẫn nối dòng mới, không mất lượt
        with open(p, 'a', encoding='utf-8') as f:
            f.write(json.dumps(dict({'luc': int(time.time()), 'gio': time.strftime('%d/%m/%Y %H:%M:%S')}, **d), ensure_ascii=False) + '\n')
    except OSError:
        logerr()


def hong_san(cu, bai):
    """B125: các bài trong `bai` cũng hỏng ở bản đang chạy `cu` (sha đầy đủ). Chạy lại đúng các bài đó trong một cây tạm của bản cũ;
    lỗi gì cũng trả tập rỗng (coi như bản cũ không hỏng: không cập nhật)."""
    tam = os.path.join(tempfile.gettempdir(), 'kiem-ban-cu-%d' % os.getpid())
    try:
        shutil.rmtree(tam, True)
        if git('worktree', 'add', '--detach', '-f', tam, cu, timeout=180)[0] != 0:
            return set()
        py = os.path.join(os.path.dirname(sys.executable), 'python.exe')
        r = subprocess.run([py if os.path.exists(py) else sys.executable, '-X', 'utf8', '-m', 'unittest'] + list(bai), cwd=os.path.join(tam, 'tests'),
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=han_kiem_thu(), creationflags=NOWIN,
                           env=dict(os.environ, THIENKHU_AUTO_UPDATE='0', KIEM_GIAO_DIEN='0'))
        chu = (r.stdout or b'').decode('utf-8', 'replace')
        return {m.group(1) for m in re.finditer(r'^(?:FAIL|ERROR): \S+ \(([\w.]+)\)', chu, re.M)}
    except Exception:
        logerr()
        return set()
    finally:
        try:
            git('worktree', 'remove', '--force', tam, timeout=180)
            git('worktree', 'prune')
        except Exception:
            logerr()
        shutil.rmtree(tam, True)


DAU_KIEM = 'cap-nhat-dat.json'     # trong Nhat-ky: commit đầy đủ vừa qua đủ ba bước kiểm trên máy này (data-model mục 1)
DANG_KIEM = 'cap-nhat-dang-kiem.json'   # trong Nhat-ky: lượt đã kéo bản mới mà chưa kiểm xong (B231: máy sập giữa lúc kiểm)
_SHA = re.compile(r'[0-9a-f]{40}')


def dau_dang_kiem(cu=None, moi=None):
    """B231: dấu lượt đã kéo bản `moi` từ bản `cu` (sha đầy đủ) mà chưa kiểm xong; không đối số thì xoá dấu. Lỗi đĩa không đổi lượt cập nhật."""
    p = os.path.join(LOG_DIR, DANG_KIEM)
    try:
        if cu:
            os.makedirs(LOG_DIR, exist_ok=True)
            gat.ghi_json(p, {'cu': cu, 'moi': moi, 'luc': time.time()}, ma_hoa='utf-8')
        elif os.path.exists(p):
            os.remove(p)
    except OSError:
        logerr()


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
            u['tai'] = git('fetch', '-q', 'origin', 'main')[0] == 0      # B125: tải main hỏng thì ghi vào sổ lượt (không ghi lời git: có thể chứa địa chỉ kho)
        c, u['branch'] = git('rev-parse', '--abbrev-ref', 'HEAD')
        if c == 0:
            u['head'] = git('rev-parse', '--short', 'HEAD')[1]
            u['moi'] = git('rev-parse', '--short', 'origin/main')[1]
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
        dau_dang_kiem(old, git('rev-parse', 'HEAD')[1])   # máy chủ chết trong lúc kiểm thì lần chạy sau biết để quay về (tra_ve_sau_sap)
        ok, ly_do, bai = chay_buoc_kiem(u['head'], moi)
        san = False
        # B125: chỉ bước kiểm thử hỏng, ít bài (dưới 10: danh sách đủ), và bản đang chạy cũng hỏng đúng các bài đó (bài trượt theo ngày giờ
        # như 17/12): bản mới không tệ hơn bản đang chạy nên vẫn cập nhật, không kẹt mãi ở bản cũ. Bài mới hỏng thì vẫn quay về.
        if not ok and ly_do.startswith('bước kiểm thử, mã thoát') and 0 < len(bai) < 10:
            san = set(bai) <= hong_san(old, bai)
        if not ok and not san:
            git('reset', '--hard', old)
            dau_dang_kiem()
            update_check(fetch=False)
            _HONG.update(moi=moi, luc=time.time())
            emit('update', 'Bản mới %s không qua được kiểm tra (%s) nên đã quay về bản cũ %s.%s Chi tiết: Nhat-ky\\%s' % (
                moi, ly_do, u['head'], (' Bài hỏng: %s.' % ', '.join(bai)) if bai else '', KIEM_HONG))
            notify('Bản mới trên main không qua được kiểm tra nên đã quay về bản cũ.')
            return {'error': 'Bản mới không qua được kiểm tra (%s). Đã quay về bản cũ. Chi tiết trong Nhat-ky\\%s.' % (ly_do, KIEM_HONG), 'bai': bai}
        dau_dang_kiem()     # bản mới được nhận: xoá dấu trước mọi việc có thể ném lỗi, kẻo lần chạy sau quay về bản đã nhận
        if san:         # không ghi dấu kiểm đạt: bản này chưa qua đủ bộ kiểm nên không tự phát hành Bàn Việc
            emit('update', 'Bản mới %s có %d bài kiểm hỏng, nhưng bản đang chạy %s cũng hỏng đúng các bài đó, nên vẫn cập nhật: %s.' % (
                moi, len(bai), u['head'], ', '.join(bai)))
        else:
            ghi_dau_kiem(git('rev-parse', 'HEAD')[1])   # dấu kiểm đạt gắn đúng commit này: máy chủ khởi động bằng nó thì được tự phát hành Bàn Việc
        new = git('rev-parse', '--short', 'HEAD')[1]
        emit('update', 'Phần mềm cập nhật từ %s lên %s, máy chủ sẽ khởi động lại' % (u['head'], new))
        notify('Đã cập nhật từ %s lên %s%s. Máy chủ đang khởi động lại.' % (u['head'], new, ' (tự động)' if auto else ''))
        mc.phuc_hoi.ghi_tat_sach()                         # tự thoát có chủ ý: lần khởi động sau không coi là sập
        threading.Timer(2.0, lambda: os._exit(0)).start()  # linh canh dung lai ban moi
        return {'msg': 'Đã kéo bản %s. Máy chủ khởi động lại trong khoảng một phút, trang sẽ tự tải lại.' % new}
    finally:
        updating.release()


def tra_ve_sau_sap():
    """B231: máy chủ chết giữa lúc kiểm bản vừa kéo (máy sập 24/12 12:05) thì lần chạy sau chạy bản chưa qua kiểm mà không báo, và lượt sau
    thấy đã mới nhất nên không kiểm nữa. Còn dấu lượt dở, đĩa vẫn ở đúng bản đang kiểm, bản đó chưa có dấu kiểm đạt: quay về bản cũ, báo,
    khởi động lại; lượt sau kéo và kiểm lại từ đầu. Trả True khi đã hẹn khởi động lại."""
    p = os.path.join(LOG_DIR, DANG_KIEM)
    if not os.path.exists(p) or not updating.acquire(blocking=False):     # lượt cập nhật hay phát hành đang giữ khoá: dấu là của lượt đó
        return False
    try:
        c, head = git('rev-parse', 'HEAD')
        if c != 0:
            return False                                   # git chưa đọc được (máy vừa sập): giữ dấu, lượt sau xét lại
        try:
            with open(p, encoding='utf-8') as f:
                d = json.load(f)
            cu, moi = d['cu'], d['moi']
        except (OSError, ValueError, TypeError, KeyError):
            cu = moi = None
        if not (isinstance(cu, str) and _SHA.fullmatch(cu)) or head != moi or doc_dau_kiem() == head:
            dau_dang_kiem()
            return False                                   # lượt đó đã xong, hay đĩa đã sang bản khác
        if git('status', '--porcelain', '--untracked-files=no')[1]:     # như update_apply: không bao giờ xoá sửa đổi chưa lưu
            ve, ly = False, 'Mã trên máy host có sửa đổi chưa lưu vào git nên không tự quay về bản cũ %s.' % cu[:7]
        else:
            ve = git('reset', '--hard', cu)[0] == 0
            ly = ('Đã quay về bản cũ %s. Lượt sau sẽ kéo và kiểm lại.' if ve else 'Không quay về được bản cũ %s.') % cu[:7]
        dau_dang_kiem()
        emit('update', 'Máy chủ tắt giữa lúc kiểm bản mới %s. %s' % (moi[:7], ly))
        if ve:
            mc.phuc_hoi.ghi_tat_sach()                         # tự thoát có chủ ý: lần khởi động sau không coi là sập
            threading.Timer(2.0, lambda: os._exit(0)).start()  # lính canh dựng lại bản cũ
        return ve
    finally:
        updating.release()


def _vi_sao(u):
    """Vì sao lượt này không kéo bản mới (chữ cho sổ lượt), hay rỗng khi kéo được."""
    if not AUTO_UPDATE:
        return 'tắt tự cập nhật (tu_cap_nhat trong cau-hinh.json)'
    if not u.get('ok'):
        return 'không đọc được trạng thái git'
    if u.get('branch') != 'main':
        return 'máy host đang ở nhánh %s, không phải main' % u.get('branch')
    if u.get('dirty'):
        return 'mã trên máy host có sửa đổi chưa lưu vào git'
    return '' if u.get('behind') else 'đang ở bản mới nhất'


def update_tick(phat_hanh=True):
    """Một lượt của vòng cập nhật: có bản mới trên main thì kéo, kiểm, khởi động lại; không có thì xét tự phát hành Bàn Việc
    (mc.phat_hanh, lỗi ở đó không làm hỏng lượt cập nhật). Mỗi lượt một dòng vào sổ lượt (B125)."""
    if tra_ve_sau_sap():
        ghi_luot(kq='quay-ve', ly='máy chủ tắt giữa lúc kiểm bản mới; quay về bản cũ rồi khởi động lại')
        return
    u = ve_main(update_check())
    dong = {k: u.get(k) for k in ('head', 'moi', 'behind', 'branch', 'dirty', 'tai')}
    ly = _vi_sao(u)
    if u.get('tai') is False:
        ly = ('không tải được main từ kho mã; ' + ly).rstrip('; ')
    if not ly:
        if _HONG.get('moi') and _HONG['moi'] == u.get('moi') and time.time() - _HONG.get('luc', 0) < THU_LAI_HONG:
            ghi_luot(kq='cho-thu-lai', ly='bản %s vừa hỏng kiểm lúc %s; kiểm lại sau %d phút hay khi main có bản mới hơn' % (
                u.get('moi'), time.strftime('%H:%M', time.localtime(_HONG['luc'])), THU_LAI_HONG // 60), **dong)
            return
        ghi_luot(kq='bat-dau', ly='thấy bản mới, kéo và chạy bộ kiểm', **dong)
        r = update_apply(auto=True) or {}
        ghi_luot(kq='da-cap-nhat' if r.get('msg') and not r.get('error') else 'khong-cap-nhat', ly=r.get('error') or r.get('msg') or '',
                 bai=r.get('bai') or [], **dong)
        return
    ghi_luot(kq='khong-can' if ly == 'đang ở bản mới nhất' else 'bo-qua', ly=ly, **dong)
    ph = getattr(mc, 'phat_hanh', None)
    if ph is None or not phat_hanh:
        return
    try:
        ph.tu_phat_hanh(u)
    except Exception:
        logerr()
    try:     # tệp cài vừa làm lại thì xét lại link tải trong mạng nội bộ (mc.tai_ban_viec, B51); lỗi ở đó không làm hỏng lượt
        mc.tai_ban_viec.tbv_tick()
    except Exception:
        logerr()


def update_loop():
    time.sleep(45)
    i = 0
    while True:
        try:
            ph = getattr(mc, 'phat_hanh', None)
            # B138c: lượt tự phát hành hỏng mà máy chủ đã chạy commit khác: xét lại ngay lượt này, không chờ đủ PHAT_HANH_MOI lượt
            update_tick(phat_hanh=i % PHAT_HANH_MOI == 0 or bool(ph and ph.can_thu_lai()))
        except Exception:
            logerr()
        i += 1
        time.sleep(CHO_LUOT)
