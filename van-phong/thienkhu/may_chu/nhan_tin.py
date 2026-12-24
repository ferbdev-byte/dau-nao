# -*- coding: utf-8 -*-
"""B73: nhắn tin giữa các Bàn Việc, phần lắp ráp của máy chủ. Bàn không bao giờ nói thẳng với bàn: mọi tin qua máy chủ.

Hai đường vào, cùng một hàm kenh():
- kênh bàn trong mạng nội bộ (đường nhanh): tin tin_ds, tin_gui, tin_doc qua POST /ban/tin (kenh_ban.tin);
- hộp thư đồng bộ (mạng nào cũng chạy, như B71): bàn ghi phiếu _hop-thu\\tin-gui\\<mili giây>-<mã>.json = {v, loai, d, luc}. Phiếu nằm trong
  thư mục của chính bàn nên bàn đó là người gửi; lời phiếu tự xưng là ai cũng không được xét.
Một đường ra cho hộp thư: _hop-thu\\tin-nhan.json = {v, ds, tra, luc} cho từng bàn trong sơ đồ: ds là đúng câu trả lời tin_ds của người
ngồi bàn đó, tra là {tên phiếu: {so} hay {error}} của các phiếu gần đây. Ghi khi nội dung đổi. Không sửa, không xoá tệp nào của bàn.

Riêng tư: chữ của tin chỉ nằm trong kho Nhat-ky\\nhan-tin.db (và bản chụp nhan-tin.sao.db) cùng tin-nhan.json của đúng người được đọc.
Sổ phiếu Nhat-ky\\nhan-tin-hop.json, luồng sự kiện và số liệu cho trang điều hành không bao giờ có chữ của tin hay tên người nhận.
Trợ lý AI của máy chủ bị cấm đọc các tệp này (nen.ASK_DENY, HT_CAM)."""
import collections
import sqlite3

from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402
from thienkhu import giao_nguoi as gn, kho_tin, nhan_tin as nt  # noqa: E402

NT_GUI, NT_NHAN = 'tin-gui', 'tin-nhan.json'
NT_DB = os.path.join(LOG_DIR, 'nhan-tin.db')
NT_SO = os.path.join(LOG_DIR, 'nhan-tin-hop.json')     # {"<bàn>/<tên phiếu>": [lúc xử lý, {so} hay {error}]}: không có chữ của tin
NT_GIU_SO = 3 * 86400                                  # giữ dấu phiếu đã xử lý lâu hơn tuổi tối đa của phiếu: không làm lại
NT_NHIP = 20                                           # giây giữa hai lần đẩy tin-nhan.json khi không có gì mới (người mở, tắt máy)
try:
    NT_GIU = max(7, int(conf('tin_giu_ngay', 'DAUNAO_TIN_GIU_NGAY', 180)))      # số ngày giữ tin; cũ hơn thì xoá khỏi kho
except (TypeError, ValueError):
    NT_GIU = 180
nt_lock = threading.RLock()


def nt_moi():
    return {'kho': None, 'doi': False, 'day': 0, 'don': 0, 'mo': (0, frozenset()), 'tre': collections.deque(maxlen=50)}


NT = nt_moi()


def NT_SAO():
    return NT_DB[:-3] + '.sao.db'          # bản chụp nguyên vẹn mỗi giờ (nt_don): thứ sao lưu và khôi phục dựa vào


def _kho():
    with nt_lock:
        if NT['kho'] is None:
            try:
                NT['kho'] = kho_tin.KhoTin(NT_DB)
            except sqlite3.OperationalError:        # B231: lỗi tạm (đĩa đầy, tệp bị giữ, khoá): kho không hỏng, lượt sau mở lại
                raise
            except sqlite3.DatabaseError:           # kho hỏng (mất điện, bản khôi phục lệch tệp -wal): giữ bản hỏng để xem, dựng lại từ bản chụp
                logerr()
                hong = '%s.hong-%s' % (NT_DB, time.strftime('%Y%m%d-%H%M%S'))
                for duoi in ('', '-wal', '-shm'):
                    if os.path.exists(NT_DB + duoi):
                        gat.doi_ten(NT_DB + duoi, hong + duoi)
                if os.path.exists(NT_SAO()):
                    gat.chep(NT_SAO(), NT_DB)
                NT['kho'] = kho_tin.KhoTin(NT_DB)
        return NT['kho']


def _dang_mo(sd, now):
    """Các bàn đang mở cửa sổ Bàn Việc (cùng cách tính với bảng Quản lý), nhớ 10 giây."""
    luc, ds = NT['mo']
    if not 0 <= now - luc < 10:
        ds = frozenset(b for b, m in mc.giao_nguoi._may(sd, now).items() if m['mo'])
        NT['mo'] = (now, ds)
    return ds


def _dich(sd, p, d):
    """(mã cuộc trò chuyện, cột den, lỗi) của một tin gửi đi."""
    if d.get('den'):
        q = gn.tim(sd, d['den']) if isinstance(d['den'], str) else None
        if not q:
            return '', '', 'Không thấy người này trong sơ đồ người.'
        if gn._n(q['ten']) == gn._n(p['ten']):
            return '', '', 'Không nhắn cho chính mình được.'
        if not gn.co_ban(q, mc.giao_nguoi.cac_ban()):
            return '', '', 'Người này chưa cài Bàn Việc nên chưa nhận tin nhắn được. Nhờ người điều hành cài Bàn Việc cho máy của họ.'
        return nt.ma_doi(p['ten'], q['ten']), '', ''
    if d.get('viec'):
        v = mc.giao_nguoi._doc()['viec'].get(d['viec']) if isinstance(d['viec'], str) else None
        if not v or not nt.trong_viec(sd, v, p['ten']):
            return '', '', 'Bạn không ở trong việc này nên không nhắn ở đây được.'
        return 'v:' + d['viec'], '', ''
    if p['quyen'] != 'cao-nhat':
        return '', '', 'Chỉ người quyền cao nhất gửi được thông báo chung.'
    nhom = d.get('nhom') or []
    ten = [gn.tim(sd, x) if isinstance(x, str) else None for x in nhom] if isinstance(nhom, list) and len(nhom) <= gn.TOI_DA_NGUOI else [None]
    if not all(ten):
        return '', '', 'Nhóm có tên không có trong sơ đồ người.'
    return nt.CHUNG, json.dumps(list(dict.fromkeys(q['ten'] for q in ten)), ensure_ascii=False) if ten else '', ''


def _gui(sd, p, ban, d, now):
    chu = nt.chu(d.get('chu'))
    if not chu:
        return {'error': 'Tin nhắn còn trống.'}
    if len(chu) > nt.CHU_DAI:
        return {'error': 'Tin nhắn dài quá %s ký tự. Chia làm hai tin.' % '{:,}'.format(nt.CHU_DAI).replace(',', '.')}
    if not nt.id_ok(d.get('id')):
        return {'error': 'Tin thiếu mã gửi. Tải lại trang rồi gửi lại.'}
    if len([k for k in ('den', 'viec', 'chung') if d.get(k)]) != 1:
        return {'error': 'Chưa rõ tin này gửi cho ai.'}
    hoi, den, loi = _dich(sd, p, d)
    if loi:
        return {'error': loi}
    kho = _kho()
    so = kho.so_cua(p['ten'], d['id'])              # bàn gửi lại tin máy chủ đã nhận (rớt mạng): trả số cũ, không tính vào giới hạn tốc độ
    if not so:
        if kho.dem_gan(p['ten'], now - nt.TOC[1]) >= nt.TOC[0]:
            return {'error': 'Bạn gửi nhanh quá. Chờ một phút rồi gửi tiếp.', 'tam': True}
        so, moi = kho.them(hoi, p['ten'], chu, now, d['id'], den)
        if moi:
            kho.xem(hoi, gn._n(p['ten']), so, now)   # người gửi đã xem tới tin của mình
            NT['doi'] = True
            mc.su_kien_tram.phat('tram-gui', ban, 'tin-nhan', 'Bàn gửi một tin nhắn')      # chỉ ghi "có tin": không chữ, không người nhận
    return {'so': so}


def _hoi_cua(sd, p, ma):
    """Mã cuộc trò chuyện trong kho từ mã bàn gửi ('c', 'n:<tên người kia>', 'v:<mã việc>'), chỉ khi người này được đọc. Không thì ''."""
    if not isinstance(ma, str):
        return ''
    if ma == nt.CHUNG:
        return ma
    if ma.startswith('n:'):
        q = gn.tim(sd, ma[2:])
        return nt.ma_doi(p['ten'], q['ten']) if q and gn._n(q['ten']) != gn._n(p['ten']) else ''
    v = mc.giao_nguoi._doc()['viec'].get(ma[2:]) if ma.startswith('v:') else None
    return ma if v and nt.trong_viec(sd, v, p['ten']) else ''


def _da_doc(sd, p, d, now):
    hoi, so = _hoi_cua(sd, p, d.get('hoi')), d.get('so')
    if not hoi or not isinstance(so, int) or isinstance(so, bool) or so < 1:
        return {'error': 'Bạn không ở trong cuộc trò chuyện này.'}
    kho = _kho()
    so = min(so, kho.lon_nhat(hoi))
    if so:
        kho.xem(hoi, gn._n(p['ten']), so, now)
        NT['doi'] = True
    return {}


def _mot_hoi(kho, hoi, dau, n, toi, cao, ten):
    xem, tin = kho.da_xem(hoi), []
    for t in kho.tin(hoi, n):
        den = t.pop('den')
        if dau['loai'] == 'c' and den:
            den = json.loads(den)
            if not cao and toi not in {gn._n(x) for x in den} and gn._n(t['tu']) != toi:
                continue                            # thông báo gửi riêng một nhóm: người ngoài nhóm không thấy
            t['den'] = den
        tin.append(t)
    ra = dict(dau, tin=tin, doc=xem.get(toi, 0))
    if dau['loai'] == 'n':
        ra['xem'] = xem.get(gn._n(dau['voi']), 0)
    elif dau['loai'] == 'v' or cao:                 # thông báo chung: chỉ người gửi (quyền cao nhất) thấy ai đã xem tới đâu
        ra['xem'] = {ten[k]: s for k, s in xem.items() if k != toi and k in ten}
    return ra


def _ds(sd, p, now):
    """Mọi thứ một người được thấy: danh sách người kèm trạng thái, các cuộc trò chuyện có tin (mới nhất trước), mốc đã xem."""
    kho, toi, cao = _kho(), gn._n(p['ten']), p['quyen'] == 'cao-nhat'
    cb, mo, viec = mc.giao_nguoi.cac_ban(), _dang_mo(sd, now), mc.giao_nguoi._doc()['viec']
    ten = {gn._n(q['ten']): q['ten'] for q in sd['nguoi']}
    co = []
    for hoi, lon in kho.cac_hoi().items():
        doi = nt.doi_cua(hoi)
        if doi:
            kia = [x for x in doi if x != toi]
            if toi not in doi or len(kia) != 1 or kia[0] not in ten:
                continue
            dau = {'ma': 'n:' + ten[kia[0]], 'loai': 'n', 'voi': ten[kia[0]]}
        elif hoi.startswith('v:'):
            v = viec.get(hoi[2:])
            if not v or not nt.trong_viec(sd, v, p['ten']):
                continue
            dau = {'ma': hoi, 'loai': 'v', 'viec': hoi[2:], 'ten': mc.giao_nguoi._ten_viec(v)}
        elif hoi == nt.CHUNG:
            dau = {'ma': hoi, 'loai': 'c'}
        else:
            continue
        co.append((lon, hoi, dau))
    co.sort(key=lambda x: -x[0])
    ra = {'bat': gn.bat(sd, cb), 'ten': p['ten'], 'cao_nhat': cao, 'chu_dai': nt.CHU_DAI, 'luc': int(now),
          'nguoi': [{'ten': q['ten'], 'vai_tro': q['vai_tro'], 'co_ban': bool(gn.co_ban(q, cb)), 'mo': any(b in mo for b in gn.co_ban(q, cb))}
                    for q in sd['nguoi'] if gn._n(q['ten']) != toi]}
    for n in nt.HOI_GIU:
        ra['hoi'] = [h for h in (_mot_hoi(kho, hoi, dau, n, toi, cao, ten) for _, hoi, dau in co) if h['tin']]
        if len(json.dumps(ra, ensure_ascii=False).encode('utf-8')) <= nt.DS_CO:
            break
    return ra


def kenh(ban, loai, d, now=None):
    """Một tin `tin_*` của bàn `ban` (đã xác thực ở kênh bàn, hay là chủ thư mục của phiếu). Trả dict JSON; lỗi thì {'error': câu cho người đọc}."""
    now = time.time() if now is None else now
    d = d if isinstance(d, dict) else {}
    try:
        with nt_lock:
            sd = mc.giao_nguoi.so_do()
            p = gn.nguoi_cua_ban(sd, ban, mc.ban.cung_nguoi())
            if not p:                               # bàn ngoài sơ đồ: không thấy tên người, không thấy tin nào
                return {'bat': False, 'ten': '', 'cao_nhat': False} if loai == 'tin_ds' else {'error': 'Bàn này chưa có trong sơ đồ người: nhờ người điều hành thêm.', 'tu_choi': True}
            if loai not in nt.LOAI:
                return {'error': 'Loại tin không hợp lệ.', 'tu_choi': True}
            them = _gui(sd, p, ban, d, now) if loai == 'tin_gui' else _da_doc(sd, p, d, now) if loai == 'tin_doc' else {}
            if 'error' in them:                     # tu_choi: máy chủ từ chối hẳn, bàn bỏ tin và báo người gõ. Lỗi không có tu_choi là lỗi tạm: bàn giữ tin, gửi lại
                return them if them.pop('tam', False) else dict(them, tu_choi=True)
            return dict(_ds(sd, p, now), **them)
    except (OSError, sqlite3.Error):
        logerr()
        return {'error': 'Công ty chưa ghi được lúc này. Thử lại sau ít phút.'}


# ---------- hộp thư đồng bộ ----------
def _doc_so():
    try:
        j, _ = gat.doc_json(NT_SO)
    except OSError:
        j = None
    return {k: v for k, v in j.items() if isinstance(v, list) and len(v) == 2} if isinstance(j, dict) else {}


def _xu_ly(so, cac, now):
    """Xét phiếu mới của mọi bàn, theo thứ tự tên (lúc bàn ghi), mỗi bàn nhiều nhất PHIEU_LUOT phiếu một lượt. Trả các bàn vừa có phiếu."""
    moi = set()
    for ban in cac:
        d = os.path.join(mc.giao_hop._hop(ban), NT_GUI)
        try:
            ten = sorted(f for f in os.listdir(d) if gn.ten_phieu(f) and ban + '/' + f[:-5] not in so)
        except OSError:
            continue
        for f in ten[:nt.PHIEU_LUOT]:
            try:
                with open(os.path.join(d, f), 'rb') as fh:
                    b = fh.read(nt.PHIEU_CO + 1)
                j = json.loads(b.decode('utf-8-sig')) if len(b) <= nt.PHIEU_CO else None
            except (OSError, ValueError, RecursionError):
                j = None
            p = nt.doc_phieu(j, now)
            if isinstance(p, str):
                tra = {'error': p}
            else:
                r = kenh(ban, p[0], p[1], now)
                if 'error' in r and not r.get('tu_choi'):
                    break                           # lỗi tạm (kho chưa ghi được, gửi quá nhanh): để phiếu lại cho lượt sau; dừng bàn này để giữ thứ tự
                tra = {k: r[k] for k in ('error', 'so') if k in r} if 'error' in r or p[0] == 'tin_gui' else {}
                if 'so' in tra:
                    NT['tre'].append(max(0, int(now - j['luc'])))
            so[ban + '/' + f[:-5]] = [int(now), tra]
            moi.add(ban)
    return moi


def _day(so, cac, now):
    """tin-nhan.json cho mọi bàn trong sơ đồ (bàn ngoài sơ đồ chỉ có tệp khi có phiếu cần trả lời)."""
    for ban in cac:
        try:
            k = ban + '/'
            tra = dict(sorted(((x[len(k):], v[1]) for x, v in so.items() if x.startswith(k)), reverse=True)[:60])
            ds = kenh(ban, 'tin_ds', {}, now)
            if 'error' in ds or not (ds.get('ten') or tra):
                continue
            ds.pop('luc', None)                     # lúc ghi đã có ở đầu tệp; để trong ds thì lượt nào tệp cũng đổi
            mc.giao_hop._ghi(ban, NT_NHAN, {'ds': ds if ds.get('ten') else None, 'tra': tra}, now)
        except OSError:
            logerr()


def nt_don(now=None):
    """Mỗi giờ: xoá tin cũ hơn NT_GIU ngày, rồi chụp kho sang nhan-tin.sao.db (bản nguyên vẹn cho sao lưu và khôi phục)."""
    now = time.time() if now is None else now
    sao = NT_SAO()
    try:
        kho = _kho()
        kho.don(now - NT_GIU * 86400)
        tam = gat.ten_tam(sao)
        try:
            kho.chup(tam)
        except BaseException:
            gat.xoa_tam(tam)
            raise
        gat.thay_tam(tam, sao)
    except (OSError, sqlite3.Error):
        logerr()


def nt_tick(now=None):
    """Xử lý phiếu mới rồi đẩy tin-nhan.json: ngay khi có tin hay mốc đã xem mới (qua phiếu hay qua kênh bàn), và mỗi NT_NHIP giây."""
    now = time.time() if now is None else now
    cac = mc.sep_day._cac_ban()
    with nt_lock:
        so = _doc_so()
        moi = _xu_ly(so, cac, now)
        cu = [k for k, v in so.items() if not isinstance(v[0], (int, float)) or now - v[0] > NT_GIU_SO]
        for k in cu:
            so.pop(k)
        if moi or cu:
            gat.ghi_json(NT_SO, so, ma_hoa='utf-8', ensure_ascii=False)
        if moi or NT['doi'] or not 0 <= now - NT['day'] < NT_NHIP:
            NT['doi'], NT['day'] = False, now
            _day(so, cac, now)
        if not 0 <= now - NT['don'] < 3600:
            NT['don'] = now
            nt_don(now)


def nt_loop():
    time.sleep(25)
    while True:
        try:
            nt_tick()
        except Exception:
            logerr()
        time.sleep(3)


def thong_ke(now=None):
    """Số liệu cho trang điều hành: chỉ số đếm và độ trễ (giây) của đường hộp thư. Không bao giờ có chữ của tin hay tên người."""
    now = time.time() if now is None else now
    t = time.localtime(now)
    try:
        tong, hom = _kho().dem(now - (t.tm_hour * 3600 + t.tm_min * 60 + t.tm_sec))
    except (OSError, sqlite3.Error):
        logerr()
        tong = hom = 0
    tre = list(NT['tre'])
    return {'tong': tong, 'hom_nay': hom, 'tre_tb': round(sum(tre) / len(tre)) if tre else 0, 'tre_max': max(tre) if tre else 0}
