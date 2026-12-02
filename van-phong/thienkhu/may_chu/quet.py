# -*- coding: utf-8 -*-
"""Quét kho: đi qua thư mục kho (chỉ tên, cỡ và giờ sửa của file), đếm theo người, so hai lần quét, đọc hộp thư và kỹ năng của từng bàn
vào bản trạng thái; vòng quét kho.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (phần khác của máy chủ gọi theo tên phần: mc.ke_hoach.kh_tick)

# ---------- kho: quet ten file, khong doc noi dung ----------
FILE_MAY = ('claude.md', 'agents.md', 'gemini.md', 'trang-thai.json')   # file he thong tu ghi lai: khong phai ho so, khong phai viec cua ai


def skip_file(n):
    l = n.lower()
    return l in ('.stignore', 'desktop.ini', 'thumbs.db') or l in FILE_MAY or l.startswith('~$') or l.endswith(('.tmp', '.partial')) or _TAM_TRAM.match(l) is not None \
        or l.startswith('.syncthing.') or l.startswith('~syncthing~')


_TAM_TRAM = re.compile(r'^(.+\.\d+(\.\d+)?|(claude|agents|gemini)\.md)\.tram$')   # tạm của Bàn Việc <tên>.<pid>[.<n>].tram; bản cũ: CLAUDE.md.tram
# .bak/.hong-* do ghi an toàn của máy chủ tạo mà walk() còn gặp: chỉ của sổ tay ở gốc kho (sổ JSON nằm trong SKIP_DIRS hay ngoài kho).
# Bỏ theo chỗ, không theo đuôi: token.json.bak của nhân viên vẫn là hồ sơ, vẫn vào bộ đếm Bảo Mật và cảnh báo.
_HONG_GOC = re.compile(r'^so-tay\.md(\.bak|\.hong-\d{8}-\d{6}(?:-\d+)?)$')


def walk():
    cur = {}
    goc_kho = os.path.normcase(KHO)
    for root, dirs, files in os.walk(KHO):
        inside_brain = os.path.basename(root).lower() == '_dau-nao'
        cua_nguoi = os.path.normcase(os.path.dirname(root)) == os.path.normcase(os.path.join(KHO, 'Nhan-vien'))     # root la thu muc cua mot nguoi
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not (inside_brain and d.lower() == 'van-phong') and not (cua_nguoi and d == SO_SACH)]
        o_goc = os.path.normcase(root) == goc_kho
        for n in files:
            if skip_file(n) or (o_goc and _HONG_GOC.match(n.lower())):
                continue
            p = os.path.join(root, n)
            try:
                st = os.stat(p)
            except OSError:
                continue
            cur[os.path.relpath(p, KHO)] = (st.st_mtime, st.st_size)
    return cur


def describe(rel):
    parts = rel.split(os.sep)
    name = parts[-1]
    if parts[0].lower() == 'nhan-vien' and len(parts) >= 3:
        return parts[1], name, parts[1]
    if parts[0].lower() == 'chung' and len(parts) >= 3:
        return None, name, 'Chung\\' + parts[1]
    return None, name, '\\'.join(parts[:-1]) or 'Kho'


def diff(prev, cur):
    changes = []
    for rel, v in cur.items():
        o = prev.get(rel)
        if o is None:
            changes.append(('file_add', rel, v[1]))
        elif o != v:
            changes.append(('file_mod', rel, v[1]))
    for rel in prev:
        if rel not in cur:
            changes.append(('file_del', rel, 0))
    # ma va du lieu van hanh cua trung tam (_DAU-NAO) khong phai ho so cua cong ty: khong dua vao nhat ky, tru bao cao
    bc = '_dau-nao' + os.sep + 'bao-cao' + os.sep
    changes = [c for c in changes if not c[1].lower().startswith('_dau-nao' + os.sep) or c[1].lower().startswith(bc)]
    try:    # file của bàn bị xoá mà máy chủ còn giữ bản cũ: báo đúng bàn đó để tự lấy lại; xoá hàng loạt thì báo động (lay_lai.py). Trước khi cắt bớt danh sách
        mc.lay_lai.ll_xoa([(rel, prev[rel]) for kind, rel, _size in changes if kind == 'file_del'], cur)
    except Exception:
        logerr()
    try:    # B35: sửa, xoá, đổi tên theo bàn cho chống phá (đếm trước khi cắt bớt danh sách)
        mc.duyet.cp_kho(changes)
    except Exception:
        logerr()
    if len(changes) > 30:
        emit('bulk', '%d file thay đổi cùng lúc trong kho' % len(changes))
        changes = changes[:12]
    for kind, rel, size in changes:
        owner, name, where = describe(rel)
        if rel.lower().startswith('_dau-nao' + os.sep + 'bao-cao' + os.sep):
            if kind != 'file_del':
                emit('report', 'Có báo cáo mới trong _DAU-NAO\\Bao-cao: ' + name, name=name)
            continue
        verb = {'file_add': 'file mới', 'file_mod': 'vừa sửa', 'file_del': 'đã xóa'}[kind]
        tail = '' if kind == 'file_del' else ' (' + human(size) + ')'
        emit(kind, '%s: %s “%s”%s' % (where, verb, name, tail), owner=owner, name=name)
        if kind == 'file_add' and sensitive_path(rel.split(os.sep)):
            emit('cookie', 'File tên nghi chứa cookie, mật khẩu hoặc token vừa vào kho giấy tờ: ' + rel + '. Nên chuyển sang kho mật khẩu riêng', name=name)


hub_prev = {}
kn_prev = {}


def stats(cur):
    mid = datetime.datetime.combine(datetime.date.today(), datetime.time()).timestamp()
    hourly = [0] * 24
    files = today = total_b = cookie = 0
    nv = os.path.join(KHO, 'Nhan-vien')
    try:
        names = sorted(d for d in os.listdir(nv) if os.path.isdir(os.path.join(nv, d)))
    except OSError:
        names = []
    per = {n: {'name': n, 'files': 0, 'bytes': 0, 'today': 0, 'last': None, 'agents': [], 'tasks': [], 'inbox': 0, 'doing': 0, 'done': 0} for n in names}
    for rel, (mt, sz) in cur.items():
        parts = rel.split(os.sep)
        if parts[0].lower() == '_dau-nao':
            continue
        files += 1
        total_b += sz
        if mt >= mid:
            today += 1
            hourly[datetime.datetime.fromtimestamp(mt).hour] += 1
        if sensitive_path(parts):     # cả tên thư mục: "Mật khẩu\\gmail.txt" cũng tính
            cookie += 1
        if parts[0].lower() == 'nhan-vien' and len(parts) >= 3 and parts[1] in per:
            u = per[parts[1]]
            u['files'] += 1
            u['bytes'] += sz
            if mt >= mid:
                u['today'] += 1
            if u['last'] is None or mt > u['last']:
                u['last'] = mt
    now = time.time()
    for n in names:
        h = hop_thu.doc(KHO, n, now)
        per[n].update(h)
        o = hub_prev.get(n)
        if o is not None:
            for t, _cu in mien.chuyen_trang_thai(o['tasks'], h['tasks']):
                ai = (t['agent'] or 'Claude') + ' của ' + n
                if t['state'] == mien.DANG_LAM:
                    emit('hub', '%s nhận việc “%s”' % (ai, t['title']), owner=n, task=t['id'], state=t['state'])
                elif t['state'] == mien.XONG:
                    emit('hub', '%s làm xong “%s”%s' % (ai, t['title'], (': ' + t['ket_qua'][:140]) if t['ket_qua'] else ''),
                         owner=n, task=t['id'], state=t['state'])
            on, was = sum(a['active'] for a in h['agents']), sum(a['active'] for a in o['agents'])
            if on != was:
                emit('hub', '%s: %d Claude đang chạy' % (n, on), owner=n)
        hub_prev[n] = h
    chung = ky_nang.doc(KN_CHUNG)
    co_chung = {k['name'] for k in chung}
    for n in names:   # ky nang rieng cua tung nguoi: nguoi do tu dat vao _ky-nang, dong bo dua ve
        ds = ky_nang.doc(os.path.join(nv, n, ky_nang.TEN))
        for k in ds:
            k['chung'] = k['name'] in co_chung
        per[n]['skills'] = ds
        cu = kn_prev.get(n)
        if cu is not None:
            for k in ds:
                if k['name'] not in cu:
                    emit('skill', '%s thêm kỹ năng “%s”%s' % (n, k['name'], (': ' + k['desc'][:100]) if k['desc'] else ''), owner=n)
                elif k['t'] > cu[k['name']] + 1:
                    emit('skill', '%s sửa kỹ năng “%s”' % (n, k['name']), owner=n)
            for ten in cu:
                if ten not in {k['name'] for k in ds}:
                    emit('skill', '%s gỡ kỹ năng “%s”' % (n, ten), owner=n)
        kn_prev[n] = {k['name']: k['t'] for k in ds}
    free = shutil.disk_usage(KHO).free
    with lock:
        snap['kho'] = {'files': files, 'bytes': total_b, 'today': today, 'free': free}
        snap['hourly'] = hourly
        snap['cookie'] = {'count': cookie}
        snap['skills'] = chung
        snap['vai'] = ky_nang.doc_vai(VAI_CHUNG)
        snap['staff_base'] = [per[n] for n in names]


def scan_loop(prev):
    while True:
        t0 = time.time()
        try:
            cur = walk()
            diff(prev, cur)
            prev = cur
            stats(cur)
            last_cur.clear()
            last_cur.update(cur)
        except Exception:
            logerr()
        time.sleep(max(2.0, (time.time() - t0) * 8))
