# -*- coding: utf-8 -*-
"""B149: Vercel hay chặn bản dựng production của website khi tài khoản GitHub của repo bị nối sang tài khoản Vercel khác.
Mỗi NHIP_VD giây, máy chủ đọc đầu nhánh master của repo website (website_repo, git ls-remote). Đầu đổi (có PR vừa gộp, ai gộp cũng vậy:
seo-tuan.ps1, worker, gộp tay) thì gọi Deploy Hook của project, chờ CHO_VD giây rồi xem trạng thái Vercel trên commit đó (gh api).
Vẫn hỏng (failure, error), hay không gọi được hook (thiếu tệp...), thì tạo một thư mới trong hộp thư bàn báo (ban_bao_web, mặc định Cuong).
Lúc máy chủ mới chạy: chỉ gọi hook khi commit đầu master đang hỏng, để khởi động lại không dựng lại vô cớ.

URL của Deploy Hook là khoá bí mật: nằm trong tệp ngoài kho (đường dẫn ở khoá vercel_hook_tep của cau-hinh.json), đọc lúc gọi, không vào trạng thái, nhật ký hay thư.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, emit, logerr và các mô-đun dùng chung)
import urllib.error  # noqa: E402

NHIP_VD, CHO_VD = 120, 180
HONG = ('failure', 'error')
VD = {'dau': None}       # commit đầu master đã xét; None: máy chủ mới chạy


def _chay(lenh, repo):
    return subprocess.run(lenh, cwd=repo, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60, creationflags=NOWIN)


def dau_master(repo):
    """Mã commit đầu nhánh master trên GitHub, '' khi không đọc được (mất mạng...)."""
    r = _chay(['git', 'ls-remote', 'origin', 'refs/heads/master'], repo)
    return r.stdout.split()[0] if r.returncode == 0 and r.stdout.strip() else ''


def vd_trang_thai(repo, sha):
    """(trạng thái, mô tả) của Vercel trên commit: 'success', 'pending', 'failure', 'error'; ('', '') khi chưa có hay không đọc được."""
    r = _chay(['gh', 'api', 'repos/{owner}/{repo}/commits/%s/status' % sha,
               '--jq', '[.statuses[]|select(.context=="Vercel")][0]|[.state,.description]|@tsv'], repo)
    p = (r.stdout.strip() + '\t').split('\t') if r.returncode == 0 else ['', '']
    return p[0], p[1]


def tep_hook():
    return str(conf('vercel_hook_tep', None, '') or '')


def goi_hook(tep=None):
    """POST tới Deploy Hook. '' khi Vercel nhận; ngược lại câu lý do (không bao giờ chứa URL)."""
    tep = tep or tep_hook()
    if not tep:
        return 'chưa đặt khoá vercel_hook_tep trong cau-hinh.json'
    try:
        with open(tep, encoding='utf-8-sig') as f:
            url = f.read().strip()
    except OSError:
        return 'không thấy tệp Deploy Hook %s' % tep
    if not url.startswith('https://'):
        return 'tệp Deploy Hook không chứa địa chỉ https'
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=b'', method='POST'), timeout=30) as r:
            return '' if r.status < 300 else 'Vercel trả mã %d' % r.status
    except urllib.error.HTTPError as e:
        return 'Vercel trả mã %d' % e.code
    except Exception as e:
        return 'gọi Deploy Hook lỗi (%s)' % type(e).__name__


def bao(sha, chu, now, kho=None):
    """Tạo một thư mới trong hộp thư bàn báo (thư mục canh-bao-seo, cạnh thư cảnh báo website khác)."""
    ban = str(conf('ban_bao_web', None, 'Cuong'))
    d = os.path.join(kho or KHO, 'Nhan-vien', ban, '_hop-thu', 'canh-bao-seo')
    os.makedirs(d, exist_ok=True)
    web = str(conf('website_url', None, '') or 'website')
    nd = '# Website chưa lên bản mới\n\n%s\n\nTrang: %s\nCommit: %s\nLúc: %s\n' % (chu, web, sha[:8] or '?', time.strftime('%H:%M %d/%m/%Y', time.localtime(now)))
    gat.tao_moi(os.path.join(d, 'vercel-%s.md' % time.strftime('%Y-%m-%d-%H%M%S', time.localtime(now))), nd, ma_hoa='utf-8')
    emit('sys', 'Website: bản dựng mới chưa lên, đã báo vào hộp thư bàn %s' % ban)


def xet(repo, kho=None, cho=CHO_VD):
    """Một lượt: đầu master đổi thì gọi hook, chờ, xem trạng thái, hỏng thì báo. Trả việc đã làm (cho kiểm thử)."""
    sha = dau_master(repo)
    if not sha or sha == VD['dau']:
        return ''
    moi_chay, VD['dau'] = VD['dau'] is None, sha
    if moi_chay and vd_trang_thai(repo, sha)[0] not in HONG:
        return 'bo-qua'
    loi = goi_hook()
    if loi:
        bao(sha, 'Máy chủ chưa gọi được Deploy Hook của Vercel: %s.\n\nCách xử lý: tạo lại Deploy Hook trên Vercel, '
                 'chép địa chỉ vào tệp %s.' % (loi, tep_hook() or '(chưa đặt)'), time.time(), kho)
        return 'loi-hook'
    emit('sys', 'Website: master có commit mới, đã nhờ Vercel dựng bản production')
    time.sleep(cho)
    tt, mo_ta = vd_trang_thai(repo, sha)
    if tt in HONG:
        bao(sha, 'Máy chủ đã gọi Deploy Hook, %d phút sau Vercel vẫn báo hỏng: %s.\n\nCách xử lý: mở Vercel, xem tài khoản GitHub '
                 'của repo website còn nối đúng tài khoản Vercel của công ty không. Sửa xong thì bấm Redeploy trên bản mới nhất.'
            % (cho // 60, mo_ta or tt), time.time(), kho)
        return 'hong'
    return 'da-goi'


def vd_loop():
    while True:
        try:
            repo = str(conf('website_repo', None, '') or '')
            if repo and os.path.isdir(os.path.join(repo, '.git')):
                xet(repo)
        except Exception:
            logerr()
        time.sleep(NHIP_VD)
