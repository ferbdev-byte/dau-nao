# -*- coding: utf-8 -*-
"""Tự cập nhật phần mềm từ git (chỉ tiến thẳng trên main), kiểm tra rồi mới khởi động lại; vòng cập nhật.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (phần khác của máy chủ gọi theo tên phần: mc.ke_hoach.kh_tick)

REPO = os.path.dirname(HERE)
AUTO_UPDATE = str(conf('tu_cap_nhat', 'THIENKHU_AUTO_UPDATE', '1')).lower() not in ('0', 'false')
updating = threading.Lock()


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
        py = os.path.join(os.path.dirname(sys.executable), 'python.exe')
        py = py if os.path.exists(py) else sys.executable
        ok = True
        for cmd in ([py, '-m', 'py_compile', os.path.join(HERE, 'server.py'), os.path.join(HERE, 'canh-gac.pyw')],
                    [py, os.path.join(HERE, 'src', 'build.py'), '--check'], [py, os.path.join(HERE, 'test_server.py')]):
            try:
                if subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180,
                                  creationflags=NOWIN, env=dict(os.environ, THIENKHU_AUTO_UPDATE='0', KIEM_GIAO_DIEN='0')).returncode != 0:   # tự cập nhật không mở trình duyệt
                    ok = False
                    break
            except Exception:
                ok = False
                break
        if not ok:
            git('reset', '--hard', old)
            update_check(fetch=False)
            notify('Bản mới trên main không qua được kiểm tra nên đã quay về bản cũ.')
            return {'error': 'Bản mới không qua được kiểm tra (biên dịch, bản dựng hoặc kiểm thử). Đã quay về bản cũ.'}
        new = git('rev-parse', '--short', 'HEAD')[1]
        emit('update', 'Phần mềm cập nhật từ %s lên %s, máy chủ sẽ khởi động lại' % (u['head'], new))
        notify('Đã cập nhật từ %s lên %s%s. Máy chủ đang khởi động lại.' % (u['head'], new, ' (tự động)' if auto else ''))
        threading.Timer(2.0, lambda: os._exit(0)).start()  # linh canh dung lai ban moi
        return {'msg': 'Đã kéo bản %s. Máy chủ khởi động lại trong khoảng một phút, trang sẽ tự tải lại.' % new}
    finally:
        updating.release()


def update_loop():
    time.sleep(45)
    while True:
        try:
            u = ve_main(update_check())
            if AUTO_UPDATE and u['ok'] and u['behind'] and u['branch'] == 'main' and not u['dirty']:
                update_apply(auto=True)
        except Exception:
            logerr()
        time.sleep(1800)
