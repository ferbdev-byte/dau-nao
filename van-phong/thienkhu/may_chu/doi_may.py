# -*- coding: utf-8 -*-
"""Đội máy chủ: các trợ lý chạy ngay trên máy chủ, mỗi trợ lý một vai.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (phần khác của máy chủ gọi theo tên phần: mc.ke_hoach.kh_tick)

# ---------- Doi may chu: moi vai mot tro ly chay ngay tren may chu, de viec co nguoi lam khi chua co may nhan vien ----------
DOI_NGUOI = 'Doi-may-chu'                                   # thu muc lam viec cua doi, nam trong Nhan-vien nhu moi nguoi khac
DOI_MAY_FILE = os.path.join(LOG_DIR, 'doi-may-chu.json')
DOI_MAY = {'bat': False, 'p': {}}                           # vai -> tien trinh Tram dang giu vai do
doi_may_lock = threading.Lock()
DOI_THO = os.path.join(HERE, 'doi_tho.py')
DOI_TOI_DA = 5                                              # Tram chi co nam ten tram: claude-1 den claude-5


def doi_may_nap():
    try:
        with open(DOI_MAY_FILE, encoding='utf-8') as f:
            DOI_MAY['bat'] = bool(json.load(f).get('bat'))
    except (OSError, ValueError, AttributeError):
        pass


def doi_may_mo(vai, ten):
    """Mo mot Tram giu mot vai. Tram tu thoat khi may chu nay khong con (doi_tho.py), va chi doc ghi trong thu muc cua doi."""
    exe = sys.executable
    if os.path.basename(exe).lower() == 'pythonw.exe':
        exe = os.path.join(os.path.dirname(exe), 'python.exe')
    os.makedirs(os.path.join(KHO, 'Nhan-vien', DOI_NGUOI), exist_ok=True)
    return subprocess.Popen([exe, '-X', 'utf8', DOI_THO, str(os.getpid()), os.path.join(KHO, 'Nhan-vien', DOI_NGUOI), '--ten', ten, '--vai', vai, '--nghi', '10',
                             '--khong-cap-may', '--chung', os.path.dirname(VAI_CHUNG)],
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NOWIN)


def doi_may_vai():
    """(vai giu duoc, vai chua giu duoc vi chua ghi ky nang): Tram chi cho tac nhan vao ca khi vai co dong ky-nang."""
    ds = ky_nang.doc_vai(VAI_CHUNG)
    return [v['name'] for v in ds if v['skills']][:DOI_TOI_DA], [v['name'] for v in ds if not v['skills']]


def doi_may_tick():
    """Giu cho moi vai co dung mot Tram dang chay khi doi dang bat; tat doi hoac vai bi xoa thi dung Tram cua vai do."""
    with doi_may_lock:
        vai = doi_may_vai()[0] if DOI_MAY['bat'] and os.path.exists(CLAUDE) else []
        for v in list(DOI_MAY['p']):
            p = DOI_MAY['p'][v]
            if v not in vai or p.poll() is not None:
                if p.poll() is None:
                    p.terminate()
                del DOI_MAY['p'][v]
        dang_dung = {getattr(p, 'ten', '') for p in DOI_MAY['p'].values()}
        for v in vai:
            if v not in DOI_MAY['p']:
                ten = next(t for t in ('claude-%d' % i for i in range(1, DOI_TOI_DA + 1)) if t not in dang_dung)
                p = doi_may_mo(v, ten)
                p.ten = ten
                dang_dung.add(ten)
                DOI_MAY['p'][v] = p
        return len(DOI_MAY['p'])


def doi_may_loop():
    time.sleep(15)
    while True:
        try:
            doi_may_tick()
        except Exception:
            logerr()
        time.sleep(20)


def doi_may_act(bat):
    if bat and not os.path.exists(CLAUDE):
        return {'error': 'Chưa tìm thấy Claude Code trên máy chủ nên không mở được đội.'}
    if bat and not ky_nang.doc_vai(VAI_CHUNG):
        return {'error': 'Chưa có vai nào. Bấm "Tạo đội hình mẫu" trước, rồi bật đội.'}
    if bat and not doi_may_vai()[0]:
        return {'error': 'Chưa vai nào ghi kỹ năng nên trợ lý không vào ca được. Mở VAI.md của từng vai trong Chung\\Claude\\vai, ghi dòng ky-nang: rồi bật lại.'}
    DOI_MAY['bat'] = bool(bat)
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        with open(DOI_MAY_FILE, 'w', encoding='utf-8') as f:
            json.dump({'bat': DOI_MAY['bat']}, f)
    except OSError:
        logerr()
    n = doi_may_tick()
    emit('sys', 'Người điều hành %s đội máy chủ' % ('bật' if bat else 'tắt'))
    thieu = doi_may_vai()[1]
    return {'msg': 'Đội máy chủ đã bật: %d trợ lý, mỗi trợ lý giữ một vai, làm việc trong Nhan-vien\\%s.%s' % (n, DOI_NGUOI, (' Vai chưa ghi kỹ năng nên chưa có trợ lý: ' + ', '.join(thieu) + '.') if thieu else '') if bat else 'Đội máy chủ đã tắt. Việc đang chờ vẫn nằm trong hộp thư.'}


def doi_may_xem():
    with doi_may_lock:
        return {'bat': DOI_MAY['bat'], 'vai': sorted(v for v, p in DOI_MAY['p'].items() if p.poll() is None), 'nguoi': DOI_NGUOI, 'thieu': doi_may_vai()[1]}
