# -*- coding: utf-8 -*-
"""B149, B194: repo website không còn nối GitHub với Vercel, nên máy chủ tự nhờ Vercel dựng bản production.
Mỗi NHIP_VD giây, máy chủ đọc đầu nhánh master của repo website (website_repo, git ls-remote). Đầu đổi (có PR vừa gộp, ai gộp cũng vậy)
mà Vercel chưa có bản production nào cho commit đó (đã xong hay đang dựng) thì tạo bản dựng qua Vercel API (POST /v13/deployments,
gitSource github), cứ CHO_VD giây đọc trạng thái bản dựng một lần, tối đa LUOT_VD lần. ERROR, BLOCKED, không tạo được (thiếu tệp
token...) hay hết lượt xem mà chưa xong thì tạo một thư mới trong hộp thư bàn báo (ban_bao_web, mặc định Cuong). Máy chủ mới chạy cũng xét như vậy: commit đã READY thì bỏ qua.

Token Vercel là khoá bí mật: nằm trong tệp ngoài kho (đường dẫn ở vercel_token_tep của cau-hinh.json), đọc lúc gọi,
không vào trạng thái, nhật ký hay thư. Mã project (vercel_project) và nhóm (vercel_team) cũng ở cau-hinh.json.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, emit, logerr và các mô-đun dùng chung)
import urllib.error  # noqa: E402

NHIP_VD, CHO_VD, LUOT_VD = 120, 180, 10
HONG = ('ERROR', 'BLOCKED')
XONG = HONG + ('READY', 'CANCELED')
VD = {'dau': None}       # commit đầu master đã xét; None: máy chủ mới chạy
API = 'https://api.vercel.com'


def _chay(lenh, repo):
    return subprocess.run(lenh, cwd=repo, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60, creationflags=NOWIN)


def dau_master(repo):
    """Mã commit đầu nhánh master trên GitHub, '' khi không đọc được (mất mạng...)."""
    r = _chay(['git', 'ls-remote', 'origin', 'refs/heads/master'], repo)
    return r.stdout.split()[0] if r.returncode == 0 and r.stdout.strip() else ''


def org_repo(repo):
    """('chủ', 'tên repo') trên GitHub, lấy từ địa chỉ origin; None khi không phải GitHub."""
    m = re.search(r'github\.com[:/]([^/]+)/(.+?)(?:\.git)?/?$', _chay(['git', 'remote', 'get-url', 'origin'], repo).stdout.strip())
    return m.groups() if m else None


def tep_token():
    return str(conf('vercel_token_tep', None, '') or '')


def goi_api(cach, duong, than=None, tep=None):
    """Gọi Vercel API với token đọc lúc gọi. (json, '') khi được; (None, câu lý do) khi không (lý do không bao giờ chứa token)."""
    tep = tep or tep_token()
    if not tep:
        return None, 'chưa đặt khoá vercel_token_tep trong cau-hinh.json'
    try:
        with open(tep, encoding='utf-8-sig') as f:
            tok = f.read().strip()
    except OSError:
        return None, 'không thấy tệp token Vercel %s' % tep
    if not tok:
        return None, 'tệp token Vercel %s đang trống' % tep
    url = '%s%s%steamId=%s' % (API, duong, '&' if '?' in duong else '?', urllib.parse.quote(str(conf('vercel_team', None, '') or '')))
    req = urllib.request.Request(url, data=None if than is None else json.dumps(than).encode('utf-8'), method=cach,
                                 headers={'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r), ''
    except urllib.error.HTTPError as e:
        try:
            msg = str((json.load(e).get('error') or {}).get('message') or '')[:200]
        except Exception:
            msg = ''
        return None, 'Vercel trả mã %d%s' % (e.code, (': ' + msg) if msg else '')
    except Exception as e:
        return None, 'gọi Vercel lỗi (%s)' % type(e).__name__


def da_co_ban(sha):
    """True khi Vercel đã có bản production cho commit này, đã xong hay đang dựng (để không tạo trùng)."""
    d, loi = goi_api('GET', '/v6/deployments?projectId=%s&target=production&limit=20' % urllib.parse.quote(str(conf('vercel_project', None, ''))))
    return not loi and any((x.get('meta') or {}).get('githubCommitSha') == sha and x.get('state') not in HONG + ('CANCELED',)
                           for x in d.get('deployments') or [])


def tao_ban(repo, sha):
    """Tạo bản dựng production cho commit. (mã bản dựng, '') hay ('', câu lý do)."""
    orp = org_repo(repo)
    if not orp:
        return '', 'địa chỉ origin của repo website không phải GitHub'
    d, loi = goi_api('POST', '/v13/deployments', {
        'name': orp[1], 'project': conf('vercel_project', None, ''), 'target': 'production',
        'gitSource': {'type': 'github', 'org': orp[0], 'repo': orp[1], 'ref': 'master', 'sha': sha}})
    ma = str((d or {}).get('id') or '')
    return ma, loi or ('' if ma else 'Vercel không trả mã bản dựng')


def vd_trang_thai(ma):
    """(readyState, lý do) của bản dựng; ('', '') khi không đọc được."""
    d, loi = goi_api('GET', '/v13/deployments/%s' % urllib.parse.quote(ma))
    if loi:
        return '', ''
    return str(d.get('readyState') or ''), str(d.get('errorMessage') or d.get('errorCode') or '')[:300]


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
    """Một lượt: đầu master đổi mà Vercel chưa có bản thì tạo bản dựng, chờ, xem trạng thái, hỏng thì báo. Trả việc đã làm (cho kiểm thử)."""
    sha = dau_master(repo)
    if not sha or sha == VD['dau']:
        return ''
    VD['dau'] = sha
    if da_co_ban(sha):
        return 'bo-qua'
    ma, loi = tao_ban(repo, sha)
    if loi:
        bao(sha, 'Máy chủ chưa tạo được bản dựng trên Vercel: %s.\n\nCách xử lý: xem tệp token %s còn đó và còn hạn không. '
                 'Hết hạn thì tạo token mới trên Vercel rồi chép vào tệp đó.' % (loi, tep_token() or '(chưa đặt)'), time.time(), kho)
        return 'loi-tao'
    emit('sys', 'Website: master có commit mới, đã nhờ Vercel dựng bản production')
    for i in range(LUOT_VD):            # B231: còn đang dựng hay không đọc được thì xem lại; trước chỉ xem một lần nên lỗi sau đó không ai biết
        time.sleep(cho)
        tt, ly_do = vd_trang_thai(ma)
        if tt in XONG:
            break
    phut = (i + 1) * cho // 60
    if tt in HONG:
        bao(sha, 'Máy chủ đã nhờ Vercel dựng bản mới. %d phút sau Vercel báo %s: %s.\n\nCách xử lý: mở Vercel, xem bản dựng mới nhất '
                 'của website để biết lý do. Sửa xong thì bấm Redeploy trên bản đó.' % (phut, tt, ly_do or 'không nêu lý do'), time.time(), kho)
        return 'hong'
    if tt not in XONG:
        bao(sha, 'Máy chủ đã nhờ Vercel dựng bản mới. %d phút sau bản dựng vẫn chưa xong (%s).\n\nCách xử lý: mở Vercel, xem bản dựng mới '
                 'nhất của website. Có lỗi thì sửa rồi bấm Redeploy trên bản đó.' % (phut, 'trạng thái ' + tt if tt else 'không đọc được trạng thái'),
            time.time(), kho)
        return 'chua-xong'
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
