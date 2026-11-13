# -*- coding: utf-8 -*-
"""Tin Nhắn: báo vào điện thoại chủ qua Telegram khi có điều cần làm ngay, và báo lại khi nó đã ổn.

Mã bot do chủ tự tạo bằng @BotFather và tự lưu vào %APPDATA%\\TrungTam\\telegram.khoa. Trung tâm chỉ đọc file đó,
không bao giờ ghi, in hay đưa mã lên trang. Chủ nhắn cho bot một lần để bot biết gửi về đâu.
Chỉ gửi tới đúng cuộc trò chuyện riêng của người đã nhắn cho bot đầu tiên; không gửi cho ai khác.
"""
import json
import os
import re
import urllib.request

from . import CAO, Phong, VUA

MA_BOT = re.compile(r'\d{5,15}:[A-Za-z0-9_\-]{30,60}$')


def goi_telegram(khoa, phuong_thuc, tham_so, het=15):
    """Gọi Bot API. Lỗi chỉ trả về loại lỗi, không bao giờ kèm địa chỉ (địa chỉ chứa mã bot)."""
    req = urllib.request.Request('https://api.telegram.org/bot%s/%s' % (khoa, phuong_thuc), data=json.dumps(tham_so).encode('utf-8'),
                                 headers={'Content-Type': 'application/json'}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=het) as r:
            return json.loads(r.read(200000).decode('utf-8'))
    except Exception as e:
        return {'ok': False, 'loi': type(e).__name__}


class TinNhan(Phong):
    ma, ten, mau, noi, nhip = 'tinnhan', 'Tin Nhắn', '#2aa1de', 'report', 60
    vai_tro = 'Phòng Tin nhắn: báo vào điện thoại khi có việc cần làm ngay'

    def __init__(self, doc_khoa=lambda: '', lay_canh_bao=lambda: [], goi=None, ten_cty=lambda: '', tep=''):
        self.doc_khoa, self.lay_canh_bao, self.ten_cty, self.tep = doc_khoa, lay_canh_bao, ten_cty, tep
        self.goi = goi or goi_telegram
        self._thu = False

    def dau(self):
        """Nhớ người nhận và những gì đã báo qua các lần máy chủ khởi động lại, để không nhắn lại cùng một chuyện."""
        t = {'configured': False, 'chat': None, 'da_bao': {}, 'gui': 0, 'loi': '', 'checked': 0}
        try:
            with open(self.tep, encoding='utf-8') as f:
                c = json.load(f)
            if isinstance(c.get('chat'), int):
                t['chat'] = c['chat']
            if isinstance(c.get('da_bao'), dict):
                t['da_bao'] = {str(k)[:40]: v for k, v in list(c['da_bao'].items())[:50] if isinstance(v, dict)}
        except Exception:
            pass
        return t

    def _luu(self, t):
        if not self.tep:
            return
        try:
            tam = self.tep + '.tam'
            with open(tam, 'w', encoding='utf-8') as f:
                json.dump({'chat': t.get('chat'), 'da_bao': t.get('da_bao')}, f, ensure_ascii=False)
            os.replace(tam, self.tep)
        except OSError:
            pass

    def _khoa(self):
        k = (self.doc_khoa() or '').strip()
        return k if MA_BOT.match(k) else ''

    def _gui(self, khoa, chat, chu):
        r = self.goi(khoa, 'sendMessage', {'chat_id': chat, 'text': chu[:3500], 'disable_web_page_preview': True})
        return bool(r.get('ok')), (r.get('loi') or r.get('description') or '')[:80]

    def kiem(self, truoc, now):
        t = dict(truoc or self.dau())
        t['da_bao'] = dict(t.get('da_bao') or {})
        cu = (t.get('chat'), json.dumps(t['da_bao'], sort_keys=True))
        t['checked'] = now
        khoa = self._khoa()
        t['configured'] = bool(khoa)
        if not khoa:
            return t
        if not t.get('chat'):   # bot chưa biết gửi về đâu: tìm người đầu tiên nhắn riêng cho bot
            r = self.goi(khoa, 'getUpdates', {'timeout': 0, 'allowed_updates': ['message']})
            if not r.get('ok'):
                t['loi'] = 'Không gọi được Telegram (%s).' % (r.get('loi') or r.get('description') or 'mã bot sai?')[:60]
                return t
            for u in r.get('result') or []:
                c = ((u.get('message') or {}).get('chat') or {})
                if c.get('type') == 'private' and isinstance(c.get('id'), int):
                    t['chat'] = c['id']
                    break
            if not t.get('chat'):
                t['loi'] = ''
                return t
        ten = self.ten_cty() or 'Trung tâm'
        if self._thu:
            self._thu = False
            ok, loi = self._gui(khoa, t['chat'], '%s: tin thử. Từ giờ việc cần làm ngay sẽ báo vào đây.' % ten)
            t['loi'] = '' if ok else 'Gửi tin thử không được (%s).' % loi
        hien = {w['ma']: w for w in self.lay_canh_bao() if w.get('muc') == CAO and w.get('ma') and w.get('ma') != 'tin-nhan-loi'}
        for ma, w in hien.items():
            if ma not in t['da_bao']:
                ok, loi = self._gui(khoa, t['chat'], '%s, cần làm ngay: %s%s' % (ten, w.get('text', ''), ('\n' + w['goi_y']) if w.get('goi_y') else ''))
                if ok:
                    t['da_bao'][ma] = {'t': now, 'text': str(w.get('text', ''))[:200]}
                    t['gui'] = now
                    t['loi'] = ''
                else:
                    t['loi'] = 'Gửi tin không được (%s).' % loi
        for ma in [m for m in t['da_bao'] if m not in hien]:
            ok, _ = self._gui(khoa, t['chat'], '%s, đã ổn: %s' % (ten, t['da_bao'][ma]['text']))
            if ok:
                del t['da_bao'][ma]
        if (t.get('chat'), json.dumps(t['da_bao'], sort_keys=True)) != cu:
            self._luu(t)
        return t

    def su_kien(self, truoc, tt, now):
        if tt.get('gui') and tt.get('gui') != (truoc or {}).get('gui'):
            return ['Đã nhắn vào điện thoại: có việc cần làm ngay']
        if tt.get('chat') and not (truoc or {}).get('chat'):
            return ['Telegram đã nối: từ giờ việc cần làm ngay sẽ báo vào điện thoại']
        return []

    def the(self, tt, now):
        if not tt.get('configured'):
            return {'st': 'off', 'off': True, 'pill': 'Chưa nối', 'text': 'Chưa nối Telegram',
                    'detail': 'Tạo bot bằng @BotFather trên Telegram, lưu mã bot vào %APPDATA%\\TrungTam\\telegram.khoa bằng Notepad, rồi nhắn cho bot một câu bất kỳ.'}
        if not tt.get('chat'):
            return {'st': 'wait', 'off': False, 'pill': '', 'text': 'Chờ anh nhắn cho bot',
                    'detail': tt.get('loi') or 'Đã có mã bot. Mở Telegram, nhắn cho bot một câu bất kỳ để bot biết gửi tin về đâu.'}
        n = len(tt.get('da_bao') or {})
        return {'st': 'wait' if tt.get('loi') else 'ready', 'off': False, 'pill': '',
                'text': ('Đang báo %d việc cần làm ngay' % n) if n else 'Đang trực, chưa có gì cần báo',
                'detail': tt.get('loi') or 'Có việc cần làm ngay là nhắn vào Telegram của anh, xử lý xong thì nhắn lại "đã ổn".'}

    def can_de_y(self, tt, now):
        if tt.get('configured') and tt.get('chat') and tt.get('loi'):
            return [{'muc': VUA, 'ma': 'tin-nhan-loi', 'text': 'Không nhắn được vào điện thoại: ' + tt['loi'], 'lenh': 'thu', 'nut': 'Gửi tin thử'}]
        return []

    def lenh(self, tt):
        return [('thu', 'Gửi tin thử')] if tt.get('configured') and tt.get('chat') else []

    def lam(self, lenh, tt):
        if lenh == 'thu':
            self._thu = True
            return {'msg': 'Đang gửi tin thử vào Telegram.', 'hoi_ngay': True}
        return Phong.lam(self, lenh, tt)

    def bao_cao(self, tt):
        if not tt.get('configured'):
            return ''
        return 'Tin nhắn: ' + ('đã nối Telegram' if tt.get('chat') else 'chờ chủ nhắn cho bot')
