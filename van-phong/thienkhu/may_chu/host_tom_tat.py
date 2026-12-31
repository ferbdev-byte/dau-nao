# -*- coding: utf-8 -*-
"""B265a-3: tóm tắt chỉ đọc về chính máy Host cho trợ lý Zalo (cổng /api/zalo, loai 'host_tom_tat'). Gom skill/plugin, tệp Host giữ,
tình trạng máy và Orca; không đường dẫn đầy đủ, không nội dung tệp, không khoá. Ai được xem mức nào do zalo_bot.host_theo_quyen quyết.
Mọi nguồn đọc lỗi thì phần đó là None, không làm hỏng cả bản tóm tắt. Bộ nhớ đệm làm mới mỗi 5 phút bằng vòng nền host_loop; lời gọi chỉ đọc bộ nhớ nên trả trong vài mili giây."""
import json
import re

from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, conf, mien, logerr)
from thienkhu import may_chu as mc  # noqa: E402,F401
from thienkhu import may_tinh, tai_lieu as tl_lo  # noqa: E402

HOME = os.path.expanduser('~')
QUET_LOG = str(conf('quet_skill_log', 'DAUNAO_QUET_SKILL_LOG', r'C:\Orca\BaoLong\quet-skill\quet-skill.log'))
ORCA_CLI = str(conf('orca_cli', 'DAUNAO_ORCA_CLI', os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Programs', 'orca', 'resources', 'bin', 'orca.cmd')))
TEN_TOI_DA = 80          # tên skill đưa ra mỗi nhóm
DICH_VU = (('Máy chủ điều hành', 'pythonw.exe'), ('Đồng bộ Syncthing', 'syncthing.exe'), ('Tiến trình Node (trợ lý Zalo, công cụ)', 'node.exe'),
           ('Claude', 'claude.exe'), ('Orca', 'orca.exe'))
_nho = {}


NHIP = 300            # giây giữa hai lần làm mới bộ nhớ đệm
NGUON = (('skill', lambda: skill()), ('tep', lambda: tep()), ('may', lambda: may()), ('orca', lambda: orca()))


def nap():
    """Làm mới cả bốn phần. Phần nào đọc lỗi thì giữ bản cũ (hay None nếu chưa từng có), không làm hỏng phần khác."""
    for khoa, ham in NGUON:
        try:
            _nho[khoa] = (time.time(), ham())
        except Exception:
            logerr()
            _nho.setdefault(khoa, (time.time(), None))


def host_loop():
    """Vòng nền (server.py): làm mới mỗi NHIP giây, để lời gọi của trợ lý chỉ đọc bộ nhớ, không chờ orca hay tasklist."""
    while True:
        nap()
        time.sleep(NHIP)


def _ten_skill(thu_muc):
    """Tên thư mục con có SKILL.md; chỉ tên, không đường dẫn."""
    try:
        return [x for x in sorted(os.listdir(thu_muc)) if os.path.isfile(os.path.join(thu_muc, x, 'SKILL.md'))]
    except OSError:
        return []


def _skill_plugin(cache):
    """cache/<chợ>/<plugin>/<bản>/skills/<tên>/SKILL.md"""
    ra = set()
    try:
        for cho in os.listdir(cache):
            for pl in os.listdir(os.path.join(cache, cho)):
                for ban in os.listdir(os.path.join(cache, cho, pl)):
                    ra.update(_ten_skill(os.path.join(cache, cho, pl, ban, 'skills')))
    except OSError:
        pass
    return sorted(ra)


def skill():
    nhom = {'nguoi_dung': _ten_skill(os.path.join(HOME, '.claude', 'skills')), 'plugin': _skill_plugin(os.path.join(HOME, '.claude', 'plugins', 'cache')),
            'du_an': _ten_skill(os.path.join(KHO, '_DAU-NAO', '.claude', 'skills'))}
    quet = ''
    try:
        with open(QUET_LOG, 'rb') as f:
            f.seek(max(0, os.path.getsize(QUET_LOG) - 2000))
            dong = [x for x in f.read().decode('utf-8', 'replace').splitlines() if x.strip()]
        quet = dong[-1][:160] if dong else ''
    except OSError:
        pass
    return {'tong': sum(len(v) for v in nhom.values()),
            'nhom': {k: {'so': len(v), 'ten': v[:TEN_TOI_DA], 'con': max(0, len(v) - TEN_TOI_DA)} for k, v in nhom.items()}, 'quet_gan_nhat': quet}


def tep():
    c = tl_lo.mo(mc.tai_lieu.TL_DB)
    try:
        tong = c.execute('SELECT COUNT(*) FROM tl').fetchone()[0]
        khu = c.execute('SELECT khu, COUNT(*) FROM tl GROUP BY khu ORDER BY COUNT(*) DESC LIMIT 12').fetchall()
    finally:
        c.close()
    return {'tong': tong, 'theo_khu': {re.sub(r'[\\/]', ' ', str(k or 'khác'))[:40]: n for k, n in khu}}


def may():
    sk = mc.suc_khoe.api()
    m = sk.get('may') or {}
    xanh = (sk.get('su_kien') or {}).get('xanh') or {}
    txt = may_tinh._lenh(['tasklist', '/fo', 'csv', '/nh'], 15) or ''
    ds = {ten: len(re.findall(r'^"%s"' % re.escape(exe), txt, re.M | re.I)) for ten, exe in DICH_VU}
    return {'cpu_5_phut_pct': m.get('cpu5'), 'ram_pct': m.get('ram'), 'bat_may_luc': m.get('bat_luc'), 'o_dia': m.get('o') or [],
            'man_hinh_xanh': {'trong_7_ngay': xanh.get('tuan'), 'gan_nhat': xanh.get('cuoi')}, 'internet': sk.get('internet'), 'dich_vu_dang_chay': ds}


def orca():
    out = may_tinh._lenh([ORCA_CLI, 'worktree', 'ps', '--json'], 20)
    ds = json.loads(out)['result']['worktrees']
    chay = [{'kho': w.get('repo'), 'nhanh': str(w.get('displayName') or w.get('branch') or '')[:50]} for w in ds
            if w.get('status') not in (None, 'inactive')]          # Orca: 'inactive' là không có tác tử nào chạy; 'working' và các trạng thái khác là đang chạy
    return {'so_kho': len({w.get('repoId') for w in ds}), 'so_cay_lam_viec': len(ds), 'dang_chay': chay[:40], 'so_dang_chay': len(chay)}


def tom_tat(now=None):
    """Đọc bộ nhớ đệm, không chạy lệnh nào. Chưa có (vòng nền chưa chạy xong lượt đầu) thì làm một lượt ngay."""
    if not _nho:
        nap()
    d = {k: _nho.get(k, (0, None))[1] for k, _ in NGUON}
    d['luc'] = time.time() if now is None else now
    d['nap_luc'] = min((v[0] for v in _nho.values()), default=0)
    return d
