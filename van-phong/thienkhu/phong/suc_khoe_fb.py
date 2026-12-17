# -*- coding: utf-8 -*-
"""Sức khoẻ Facebook (B127, luật chủ 18/12/2026: Facebook phải trơn tru, không phải đứng vào): mỗi ngày 06:00 máy chủ tự kiểm, tự sửa cái sửa được.

Năm mục, chỉ gọi đọc (không đăng thử gì):
1. Mã robot (mã chủ lưu trong facebook-key.txt): debug_token: còn hiệu lực, không hết hạn, đủ 6 quyền, gồm đúng page đã ghim.
   Mã đi trong thân POST (method=GET), không nằm trong địa chỉ; câu trả lời chỉ giữ cờ, ngày hết hạn và tên quyền.
2. Ứng dụng: /app trả lời được, không bị Meta chặn. Meta không cho đọc chế độ Live/Development qua Graph API: ghi rõ điều đó.
3. Quyền đọc của page: đọc page, bài đã đăng, bình luận bằng mã page. Mã page hỏng mà mã robot còn tốt: tự lấy lại mã page (fb.noi) rồi thử lại.
4. Phiên Chrome đăng bài nhóm (B96/B126): còn cookie đăng nhập, không ở trang đăng nhập hay checkpoint. Chrome không mở được: thử lại một lần.
5. Hạn mức gọi API: phần trăm Meta báo trong header (Graph.dung); từ 80% thì phần Truyền thông tự nghỉ phần đọc.
Mục ổn chỉ ghi nhật ký (sổ suc-khoe-fb.json, 30 lượt gần nhất). Mục cần người thật thì báo chủ MỘT lần qua kênh thông báo (B118) kèm một câu phải làm gì;
cùng bộ lỗi không báo lại, hết lỗi rồi lỗi lại thì báo lại. Sổ không có mã, không có tên người."""
import threading
import time

from .. import ghi_an_toan as gat
from . import VUA
from .facebook import LoiFB

QUYEN = ('pages_show_list', 'pages_read_engagement', 'pages_read_user_content', 'pages_manage_posts', 'pages_manage_engagement', 'read_insights')
GIO = 6                 # giờ kiểm mỗi ngày
SAP_HET = 7 * 86400     # mã còn ít hơn chừng này thì báo chủ làm mã mới
DUNG_CANH = 80          # phần trăm hạn mức: như facebook.DUNG_TOI_DA
GIU = 30
TEN = {'ma': 'Mã robot', 'app': 'Ứng dụng Facebook', 'quyen': 'Quyền đọc page', 'chrome': 'Phiên Chrome đăng nhóm', 'han_muc': 'Hạn mức gọi API'}
LAM = {'ma': 'Làm mã robot mới (3 bước ở màn Truyền thông) rồi nhấp đúp Luu-ma-Facebook.cmd trên Desktop.',
       'app': 'Mở developers.facebook.com, vào ứng dụng của công ty, đọc thông báo hạn chế và làm theo hướng dẫn của Meta.',
       'quyen': 'Mở màn Truyền thông, bấm Nối lại Facebook; vẫn lỗi thì làm mã robot mới.',
       'chrome': 'Mở màn Nhóm Facebook, bấm Đăng nhập Facebook và đăng nhập lại (cả bước xác minh) ngay trên hình ở đó.'}


def _m(ma, ok, chu, can=False, sua=''):
    return {'ma': ma, 'ten': TEN[ma], 'ok': bool(ok), 'chu': chu, 'can': bool(can), 'sua': sua}


def xet_ma(d, now, page_id='', app_id=''):
    """Mục 1 từ phần data của debug_token (hàm thuần). Trả (ok, chữ, cần người)."""
    if not isinstance(d, dict) or not d.get('is_valid'):
        return False, 'Mã robot không còn hiệu lực.', True
    het = int(d.get('expires_at') or 0)
    if het and het - now < SAP_HET:
        return False, ('Mã robot đã hết hạn.' if het <= now else 'Mã robot hết hạn sau %d ngày.' % max(1, int((het - now) // 86400))), True
    co = set(x for x in d.get('scopes') or [] if isinstance(x, str))
    thieu = [q for q in QUYEN if q not in co]
    if thieu:
        return False, 'Mã robot thiếu quyền: %s.' % ', '.join(thieu), True
    if app_id and str(d.get('app_id') or '') != app_id:
        return False, 'Mã robot là của một ứng dụng khác ứng dụng công ty.', True
    if page_id:
        for g in d.get('granular_scopes') or []:
            ids = [str(x) for x in (g or {}).get('target_ids') or []]
            if (g or {}).get('scope') in QUYEN and ids and page_id not in ids:
                return False, 'Quyền %s của mã robot không gồm page %s.' % (g.get('scope'), page_id), True
    return True, 'Còn hiệu lực, %s, đủ %d quyền%s.' % ('không hết hạn' if not het else 'hết hạn %s' % time.strftime('%d/%m/%Y', time.localtime(het)),
                                                       len(QUYEN), ', gồm page %s' % page_id if page_id else ''), False


def moc_hom_nay(now, gio):
    t = time.localtime(now)
    return time.mktime((t.tm_year, t.tm_mon, t.tm_mday, gio, 0, 0, 0, 0, -1))


class SucKhoeFB:
    def __init__(self, tep, fb, nhom=None, app_id='', bao=lambda chu: False, gio=GIO):
        self.tep, self.fb, self.nhom, self.app_id, self.bao, self.gio = tep, fb, nhom, str(app_id or ''), bao, gio
        self._chay, self._khoa = threading.Lock(), threading.Lock()

    # ---------- sổ ----------
    def _doc(self):
        so = gat.doc_json(self.tep, mac_dinh={})[0]
        so = so if isinstance(so, dict) else {}
        so['luot'] = [x for x in so.get('luot') or [] if isinstance(x, dict)][:GIU]
        return so

    def _ghi(self, so):
        gat.ghi_json(self.tep, so, ma_hoa='utf-8', ensure_ascii=False)

    # ---------- khuôn (phòng Website gọi) ----------
    def dau(self):
        return {'luc': 0, 'muc': [], 'can': 0, 'dang': False}

    def kiem(self, truoc, now):
        with self._khoa:
            so = self._doc()
        b = so.get('bao') or {}
        if b.get('chu') and not b.get('gui') and not self._chay.locked() and self.bao(b['chu']):     # báo chưa tới (Telegram lỗi): thử lại mỗi lượt hỏi thăm
            with self._khoa:                                                    # gửi ngoài khoá: Telegram chậm không chặn màn Truyền thông
                so2 = self._doc()
                if (so2.get('bao') or {}).get('khoa') == b.get('khoa'):
                    so2['bao']['gui'] = int(now)
                    self._ghi(so2)
        l = (so['luot'] or [{}])[0]
        return {'luc': l.get('luc', 0), 'muc': l.get('muc') or [], 'can': sum(1 for m in l.get('muc') or [] if m.get('can')), 'dang': self._chay.locked()}

    def den_gio(self, tt, now):
        """Tới 06:00 hôm nay mà lượt cuối còn trước mốc đó. Chưa kiểm lần nào (vừa cài) thì kiểm ngay."""
        luc = (tt or {}).get('luc') or 0
        moc = moc_hom_nay(now, self.gio)
        return not luc or (now >= moc > luc)

    def hen(self, tt, now):
        return ['sk_chay'] if not (tt or {}).get('dang') and self.den_gio(tt, now) else []

    def su_kien(self, truoc, tt, now):
        if not truoc or not tt or not tt.get('luc') or tt.get('luc') == truoc.get('luc'):
            return []
        muc = tt.get('muc') or []
        sua = [m['sua'] for m in muc if m.get('sua')]
        return ['Sức khoẻ Facebook: %d/%d mục ổn.' % (sum(1 for m in muc if m.get('ok')), len(muc)) + (' Đã tự sửa: ' + ' '.join(sua) if sua else '')
                + (' Cần người: ' + ', '.join(m['ten'] for m in muc if m.get('can')) + '.' if tt.get('can') else '')]

    def can_de_y(self, tt, now):
        can = [m for m in (tt or {}).get('muc') or [] if m.get('can')]
        if not can:
            return []
        return [{'muc': VUA, 'ma': 'suc-khoe-fb', 'text': 'Facebook cần người: ' + '; '.join(m['ten'] + ': ' + m['chu'] for m in can),
                 'goi_y': ' '.join(LAM.get(m['ma'], '') for m in can).strip()}]

    def bao_cao(self, tt):
        muc = (tt or {}).get('muc') or []
        return ('Sức khoẻ Facebook: %d/%d mục ổn.' % (sum(1 for m in muc if m.get('ok')), len(muc))) if muc else ''

    def lenh(self, tt):
        return [('sk_chay', 'Kiểm sức khoẻ Facebook ngay')]

    def lam(self, lenh, tt, gia_tri=''):
        if lenh != 'sk_chay':
            return {'error': 'Lệnh lạ.'}
        if not self._chay.acquire(blocking=False):
            return {'error': 'Đang kiểm sức khoẻ Facebook, chờ lượt đó xong.'}

        def chay():
            now = time.time()
            try:
                self.chay(now)
            except Exception:
                self._ghi_luot(now, [_m('ma', False, 'Không kiểm được: lỗi lạ trong máy chủ, mai kiểm lại.')])     # vẫn ghi lượt để lịch không chạy lại liên tục
                raise
            finally:
                self._chay.release()
        threading.Thread(target=chay, name='suc-khoe-fb', daemon=True).start()
        return {'msg': 'Đang kiểm sức khoẻ Facebook, chừng một phút.', 'hoi_ngay': True}

    def xem(self):
        """Cho thẻ Sức khoẻ Facebook ở màn Truyền thông: 7 lượt gần nhất."""
        with self._khoa:
            return {'luot': self._doc()['luot'][:7], 'gio': self.gio, 'dang': self._chay.locked()}

    # ---------- một lượt kiểm ----------
    def chay(self, now):
        g, dung = self.fb.g, [0]

        def goi(ma, duong, tham=None, **kw):
            try:
                return g.goi(ma, duong, tham, **kw)
            finally:
                dung[0] = max(dung[0], g.dung)
        muc = []
        ma = (self.fb.doc_ma() or ('', 0))[0]
        page_id = str(getattr(self.fb, 'page_id', '') or '')
        # 1. mã robot
        if not ma:
            muc.append(_m('ma', False, 'Chưa có mã robot trên máy host.', can=True))
        else:
            try:
                d = goi(ma, '/debug_token', phuong='POST', truong={'input_token': ma, 'method': 'GET'}).get('data') or {}
                ok, chu, can = xet_ma(d, now, page_id, self.app_id)
                muc.append(_m('ma', ok, chu, can=can))
            except LoiFB as e:
                muc.append(_m('ma', False, ('Mã robot không dùng được (lỗi %d).' if e.het_han else 'Không hỏi được Facebook về mã robot (lỗi %d).') % e.ma,
                              can=e.het_han))
        ma_tot = muc[0]['ok']
        # 2. ứng dụng
        if ma:
            try:
                a = goi(ma, '/app', {'fields': 'id,name'})
                muc.append(_m('app', True, 'Ứng dụng %s trả lời bình thường, không bị chặn. Chế độ Live: Meta không cho đọc qua API.' % str(a.get('name') or '')[:60]))
            except LoiFB as e:
                chan = e.ma == 368 or (e.het_han and ma_tot)      # 368: Meta tạm chặn vì vi phạm; mã robot tốt mà ứng dụng báo hỏng: ứng dụng bị khoá
                muc.append(_m('app', False, ('Meta đang chặn ứng dụng (lỗi %d).' if chan else 'Không đọc được thông tin ứng dụng (lỗi %d).') % e.ma, can=chan))
        # 3. quyền đọc của page, 4. phiên Chrome đăng nhóm. Lỗi lạ thì ghi mục đó "không kiểm được", lượt vẫn ghi sổ (không lặp lại liên tục)
        for ma_muc, ham in (('quyen', lambda: self._quyen(goi, ma_tot)), ('chrome', self._chrome)):
            try:
                muc.append(ham())
            except Exception:
                muc.append(_m(ma_muc, False, 'Không kiểm được: lỗi lạ trong máy chủ, lượt sau kiểm lại.'))
        # 5. hạn mức
        muc.append(_m('han_muc', dung[0] < DUNG_CANH, 'Đã dùng %d%% hạn mức gọi API.' % dung[0]
                      + ('' if dung[0] < DUNG_CANH else ' Phần Truyền thông tự nghỉ phần đọc tới khi hạ.')))
        self._ghi_luot(now, muc)
        return muc

    def _quyen(self, goi, ma_tot):
        sua = ''
        for lan in (0, 1):
            page, loi = self.fb.noi(ep=lan == 1)
            if not page:
                return _m('quyen', False, loi or 'Chưa lấy được mã page.', can=True, sua=sua)
            try:
                p = goi(page['ma'], '/' + page['id'], {'fields': 'id,name'})
                bai = (goi(page['ma'], '/%s/published_posts' % page['id'], {'fields': 'id', 'limit': '1'}).get('data') or [{}])[0]
                if bai.get('id'):
                    goi(page['ma'], '/%s/comments' % bai['id'], {'fields': 'id', 'limit': '1'})
                return _m('quyen', True, 'Đọc được page %s, bài đã đăng%s.' % (str(p.get('name') or '')[:80], ' và bình luận' if bai.get('id') else ''), sua=sua)
            except LoiFB as e:
                if e.het_han and ma_tot and lan == 0:
                    sua = 'Mã page hỏng, đã tự lấy lại từ mã robot.'
                    continue
                return _m('quyen', False, 'Đọc page lỗi %d.' % e.ma, can=e.het_han, sua=sua)
        return _m('quyen', False, 'Lấy lại mã page vẫn không đọc được page.', can=True, sua=sua)

    def _chrome(self):
        if not self.nhom or not getattr(self.nhom, 'nhom', ''):
            return _m('chrome', True, 'Chưa cài nhóm Facebook, không có phiên Chrome để kiểm.')
        k, sua = self.nhom.kiem_phien(), ''
        if k.startswith('loi:'):
            k, sua = self.nhom.kiem_phien(), 'Chrome không mở được ở lần đầu, đã thử lại.'
        if k == 'xong':
            return _m('chrome', True, 'Còn đăng nhập.', sua=sua)
        if k == 'ban':
            return _m('chrome', True, 'Chrome đang chạy một lượt nhóm; lượt đó tự báo nếu bị đăng xuất.')
        if k == 'dang-nhap':
            return _m('chrome', False, 'Facebook đã đăng xuất hay bắt xác minh (checkpoint).', can=True, sua=sua)
        return _m('chrome', False, (k[4:] if k.startswith('loi:') else 'Chrome mở ra trang lạ.')[:150], sua=sua)

    def _ghi_luot(self, now, muc):
        can = [m for m in muc if m['can']]
        khoa = '|'.join(m['ma'] for m in can)          # theo mục, không theo chữ: "hết hạn sau N ngày" đổi mỗi ngày mà không báo lại
        with self._khoa:
            so = self._doc()
            so['luot'] = ([{'luc': int(now), 'muc': muc}] + so['luot'])[:GIU]
            b = so.get('bao') or {}
            if not can:
                so.pop('bao', None)
            elif khoa != b.get('khoa'):
                chu = ('Facebook cần anh: ' + ' '.join('%s: %s %s' % (m['ten'], m['chu'], LAM.get(m['ma'], '')) for m in can))[:1500]
                so['bao'] = {'khoa': khoa, 'chu': chu, 'luc': int(now), 'gui': int(now) if self.bao(chu) else 0}
            self._ghi(so)
