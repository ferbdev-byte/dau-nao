# -*- coding: utf-8 -*-
"""Dấu "đã cấp Claude" của từng bàn (spec 025, data-model mục 7): người điều hành bấm trên thẻ tài khoản bàn khi người ở bàn đó đã có tài khoản
Claude công ty cấp; máy chủ gửi dấu xuống ban-nay.json của đúng bàn đó (khoá claude_da_cap, docs/GIAO-THUC.md mục 17e) và Bàn Việc ở bàn đó
bắt đăng nhập Claude lần đầu. Sổ dấu: Nhat-ky\\claude-cap.json = {"v": 1, "ban": {"<tên bàn>": <lúc đánh dấu>}}, không có email hay họ tên.
Sổ hỏng (sai dạng, thiếu hay lạ phiên bản) thì không bàn nào có dấu (nghiêng về không chặn ai), ghi lỗi một lần, và lần đánh dấu sau ghi sổ mới.
Đọc đĩa lỗi tạm thời (tệp đang bị giữ...) thì chưa tính là đã nạp: lượt sau đọc lại, và chưa nhận đánh dấu mới để không ghi đè dấu chưa đọc được.
Nạp lần đầu và mọi lượt sửa cùng chạy dưới cc_lock, nên một lượt nạp chậm không đè dấu vừa lưu.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402,F401
import math  # noqa: E402

CC_FILE = os.path.join(LOG_DIR, 'claude-cap.json')
CC_V = 1
CC = {'ban': {}, 'nap': False}
cc_lock = threading.Lock()


def _nap():
    """Đọc sổ vào CC. Gọi khi đang giữ cc_lock."""
    try:
        with open(CC_FILE, encoding='utf-8') as f:
            j = json.load(f)
        b = j.get('ban') if isinstance(j, dict) and type(j.get('v')) is int and j['v'] == CC_V else None
        if not isinstance(b, dict) or not all(isinstance(k, str) and type(v) in (int, float) and math.isfinite(v) and v > 0 for k, v in b.items()):
            raise ValueError('sổ dấu đã cấp Claude hỏng')
        CC.update(ban=b, nap=True)
    except FileNotFoundError:
        CC.update(ban={}, nap=True)
    except OSError:
        logerr()                                 # đọc lỗi tạm thời: chưa nạp, giữ nguyên, lượt sau thử lại
    except Exception:
        logerr()                                 # sổ hỏng mọi kiểu (kể cả lồng sâu): không bàn nào có dấu
        CC.update(ban={}, nap=True)


def cc_nap():
    """Đọc lại sổ dấu vào bộ nhớ."""
    with cc_lock:
        CC['nap'] = False
        _nap()


def cc_co(ban):
    """Bàn này đang có dấu "đã cấp Claude" không. Chưa đọc được sổ thì tạm coi là không."""
    with cc_lock:
        if not CC['nap']:
            _nap()
        return CC['nap'] and ban in CC['ban']


def cc_dat(ban, cap):
    """Lệnh claude_cap của trang: cap phải là bool đúng kiểu, ban phải là bàn có trong kho."""
    if cap is not True and cap is not False:
        return {'error': 'Yêu cầu không hợp lệ.'}
    with lock:
        names = [u['name'] for u in snap['staff_base']]
    if not mien.cap_claude_hop_le(ban, names):
        return {'error': 'Không có bàn đó.'}
    with cc_lock:
        if not CC['nap']:
            _nap()
        if not CC['nap']:
            return {'error': 'Máy chủ chưa đọc được sổ dấu đã cấp Claude. Thử lại sau ít phút.'}
        if (ban in CC['ban']) == cap:
            return {'msg': 'Không có gì thay đổi.'}
        moi = dict(CC['ban'])
        if cap:
            moi[ban] = int(time.time())
        else:
            moi.pop(ban, None)
        try:
            os.makedirs(os.path.dirname(CC_FILE), exist_ok=True)
            # hạng K (specs 023 data-model §3): không .bak, vì .bak chậm một bước có thể dựng lại dấu đã bỏ, trái luật sổ hỏng thì không dấu
            gat.ghi_json(CC_FILE, {'v': CC_V, 'ban': moi}, ma_hoa='utf-8', ensure_ascii=False)
        except OSError:
            logerr()
            return {'error': 'Máy chủ không ghi được sổ dấu đã cấp Claude.'}
        CC['ban'] = moi
    if cap:
        emit('claude', 'Người điều hành đánh dấu bàn %s đã cấp Claude' % ban, owner=ban)
        return {'msg': 'Đã đánh dấu bàn %s đã cấp Claude. Bàn Việc bản mới ở bàn đó sẽ bắt đăng nhập Claude lần đầu, nếu máy chưa từng đăng nhập Claude.' % ban}
    emit('claude', 'Người điều hành bỏ đánh dấu đã cấp Claude ở bàn %s' % ban, owner=ban)
    return {'msg': 'Đã bỏ đánh dấu đã cấp Claude ở bàn %s. Bàn đó không bị bắt đăng nhập Claude nữa.' % ban}
