# -*- coding: utf-8 -*-
"""Dấu "đã cấp Claude" của từng bàn (spec 025, data-model mục 7): người điều hành bấm trên thẻ tài khoản bàn khi người ở bàn đó đã có tài khoản
Claude công ty cấp; máy chủ gửi dấu xuống ban-nay.json của đúng bàn đó (khoá claude_da_cap, docs/GIAO-THUC.md mục 17e) và Bàn Việc ở bàn đó
bắt đăng nhập Claude lần đầu. Sổ dấu: Nhat-ky\\claude-cap.json = {"v": 1, "ban": {"<tên bàn>": <lúc đánh dấu>}}, không có email hay họ tên.
Sổ hỏng thì không bàn nào có dấu (nghiêng về không chặn ai) và ghi lỗi một lần.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402,F401

CC_FILE = os.path.join(LOG_DIR, 'claude-cap.json')
CC = {'ban': {}, 'nap': False}
cc_lock = threading.Lock()


def cc_nap():
    """Đọc sổ dấu vào bộ nhớ. Chưa có sổ thì không bàn nào có dấu; sổ hỏng cũng vậy, kèm một dòng lỗi."""
    ban = {}
    try:
        with open(CC_FILE, encoding='utf-8') as f:
            j = json.load(f)
        b = j.get('ban') if isinstance(j, dict) else None
        if not isinstance(b, dict) or not all(isinstance(k, str) and isinstance(v, (int, float)) and not isinstance(v, bool) for k, v in b.items()):
            raise ValueError('sổ dấu đã cấp Claude hỏng')
        ban = b
    except FileNotFoundError:
        pass
    except (OSError, ValueError):
        logerr()
    with cc_lock:
        CC.update(ban=ban, nap=True)


def cc_co(ban):
    """Bàn này đang có dấu "đã cấp Claude" không."""
    if not CC['nap']:
        cc_nap()
    return ban in CC['ban']


def cc_dat(ban, cap):
    """Lệnh claude_cap của trang: cap phải là bool đúng kiểu, ban phải là bàn có trong kho."""
    if cap is not True and cap is not False:
        return {'error': 'Yêu cầu không hợp lệ.'}
    with lock:
        names = [u['name'] for u in snap['staff_base']]
    if not mien.cap_claude_hop_le(ban, names):
        return {'error': 'Không có bàn đó.'}
    if not CC['nap']:
        cc_nap()
    with cc_lock:
        if (ban in CC['ban']) == cap:
            return {'msg': 'Không có gì thay đổi.'}
        moi = dict(CC['ban'])
        if cap:
            moi[ban] = int(time.time())
        else:
            moi.pop(ban, None)
        try:
            os.makedirs(os.path.dirname(CC_FILE), exist_ok=True)
            with open(CC_FILE + '.tam', 'w', encoding='utf-8') as f:
                json.dump({'v': 1, 'ban': moi}, f, ensure_ascii=False)
            os.replace(CC_FILE + '.tam', CC_FILE)
        except OSError:
            logerr()
            return {'error': 'Máy chủ không ghi được sổ dấu đã cấp Claude.'}
        CC['ban'] = moi
    if cap:
        emit('claude', 'Người điều hành đánh dấu bàn %s đã cấp Claude' % ban, owner=ban)
        return {'msg': 'Đã đánh dấu bàn %s đã cấp Claude. Bàn Việc bản mới ở bàn đó sẽ bắt đăng nhập Claude lần đầu, nếu máy chưa từng đăng nhập Claude.' % ban}
    emit('claude', 'Người điều hành bỏ dấu đã cấp Claude ở bàn %s' % ban, owner=ban)
    return {'msg': 'Đã bỏ dấu đã cấp Claude ở bàn %s. Bàn đó không bị bắt đăng nhập Claude nữa.' % ban}
