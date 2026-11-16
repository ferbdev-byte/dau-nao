# -*- coding: utf-8 -*-
"""Đồng bộ (Giao Liên): cấu hình và lệnh hỏi Syncthing trên máy chủ, số liệu đồng bộ trong ngày, vòng đồng bộ.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (phần khác của máy chủ gọi theo tên phần: mc.ke_hoach.kh_tick)


# ---------- Syncthing ----------
def st_conf():
    gui = ET.parse(ST_CFG).getroot().find('gui')
    port = (gui.findtext('address') or '127.0.0.1:8384').strip().rsplit(':', 1)[-1]
    scheme = 'https' if gui.get('tls') == 'true' else 'http'
    return scheme + '://127.0.0.1:' + port, gui.findtext('apikey')


def st_get(base, key, path):
    req = urllib.request.Request(base + path, headers={'X-API-Key': key})
    ctx = ssl._create_unverified_context() if base.startswith('https') else None
    with urllib.request.urlopen(req, timeout=4, context=ctx) as r:
        return json.loads(r.read().decode('utf-8'))


_ST_MA = {}


def st_day(nguoi, con=('_hop-thu', 'Tai-lieu-nhan')):
    """Vua ghi xong cau tra loi hay mot ban tai lieu vao thu muc cua mot nguoi: bao Syncthing quet ngay may thu muc con do, de no ve may ho lien
    thay vi cho Syncthing tu thay (mac dinh muoi giay). Chay nen; hong thi thoi, Syncthing van tu thay nhu cu."""
    def lam():
        try:
            ma = _ST_MA.get(nguoi)
            if not ma:
                dich = os.path.normcase(os.path.normpath(os.path.join(KHO, 'Nhan-vien', nguoi)))
                for f in ET.parse(ST_CFG).getroot().findall('folder'):
                    if os.path.normcase(os.path.normpath(os.path.expanduser(f.get('path', '')))) == dich and f.get('id'):
                        ma = _ST_MA[nguoi] = f.get('id')
                        break
            if not ma:
                return
            base, key = st_conf()
            q = urllib.request.Request(base + '/rest/db/scan?folder=' + urllib.parse.quote(ma, safe='') + ''.join('&sub=' + urllib.parse.quote(c, safe='') for c in con),
                                       data=b'', method='POST', headers={'X-API-Key': key})
            ctx = ssl._create_unverified_context() if base.startswith('https') else None
            urllib.request.urlopen(q, timeout=8, context=ctx).read()
        except Exception:
            pass
    threading.Thread(target=lam, daemon=True).start()


# Giao Lien la mot phong ban mo-dun (thienkhu/phong/giao_lien.py); may chu chi chay vong lap va dua trang thai len trang duoi khoa sync
GIAO_LIEN = GiaoLien(KHO, lambda: (lambda path, bk=st_conf(): st_get(bk[0], bk[1], path)))


def sync_loop():
    truoc = None
    while True:
        try:
            now = time.time()
            tt = GIAO_LIEN.kiem(truoc, now)
            for loai, chu in GIAO_LIEN.su_kien(truoc, tt, now):
                emit(loai, chu)
            with lock:
                snap['sync'] = tt
            truoc = tt
        except Exception:
            logerr()
        time.sleep(GIAO_LIEN.nghi(truoc))


def st_goi(path, body=None, method=None):
    base, key = st_conf()
    req = urllib.request.Request(base + path, data=json.dumps(body).encode('utf-8') if body is not None else None,
                                 headers={'X-API-Key': key, 'Content-Type': 'application/json'}, method=method or ('POST' if body is not None else 'GET'))
    ctx = ssl._create_unverified_context() if base.startswith('https') else None
    with urllib.request.urlopen(req, timeout=8, context=ctx) as r:
        t = r.read().decode('utf-8')
    return json.loads(t) if t.strip() else None
