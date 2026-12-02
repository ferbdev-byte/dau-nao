# -*- coding: utf-8 -*-
"""Giữ tạm trên máy này: file lỡ xoá trước khi kịp về máy chủ vẫn lấy lại được.

Máy chủ chỉ giữ bản cũ của file đã về tới nó (lay_lai.py). File vừa tạo đã xoá, hay làm lúc máy mất mạng rồi xoá, thì máy chủ chưa từng có.
Vì vậy Bàn Việc chép mỗi file vừa có hay vừa sửa trong thư mục làm việc vào kho tạm của riêng nó, ngoài thư mục làm việc
(%LOCALAPPDATA%\\BanViec\\giu-tam), mỗi nội dung một bản. File mất khỏi thư mục làm việc mà có bản tạm thì vào mục File đã xoá;
bấm Lấy lại là file về đúng chỗ cũ ngay, không cần mạng.

Kho tạm không đồng bộ đi đâu và tự dọn: bản của file còn đó bỏ sau ba ngày kể từ lần chép (chỉ khi máy đã thấy máy chủ sau lần chép đó:
file đã về máy chủ, máy chủ giữ tiếp), bản của file đã xoá giữ ba mươi ngày, cả kho không quá 2 GB, ổ còn dưới 2 GB thì thôi chép thêm.
Không giữ file lớn hơn 200 MB, file tạm của Office, file tên như mật khẩu hay cookie, thư mục hệ thống Tai-lieu-nhan (bản gốc nằm trên máy chủ), Google-Drive (bản gốc nằm trên Drive) và Ngoai-thu-muc (bản gốc nằm ngoài thư mục làm việc).
Không bao giờ sửa, xoá hay đè file trong thư mục làm việc: lấy lại chỉ tạo file mới; chỗ cũ đã có file thì thêm "(lấy lại)" vào tên.
"""
import hashlib
import os
import re
import secrets
import shutil
import stat
import threading
import time

import ghi_an_toan as gat

TEN = 'giu-tam'
GIU_TEP, GIU_XOA, GIU_LAY = 3 * 86400, 30 * 86400, 86400
TOI_DA_TEP, TOI_DA_KHO, TOI_DA_LUOT, CON_TRONG = 200 * 2 ** 20, 2 * 2 ** 30, 300 * 2 ** 20, 2 * 2 ** 30
TOI_DA_SO = 50000      # thư mục làm việc quá chừng này file thì không giữ tạm: đi qua mỗi lượt tốn quá
BO_QUA = {'_hop-thu', '_thien-khu', '_ky-nang', '_so-quy', 'Tai-lieu-nhan', 'Google-Drive', 'Ngoai-thu-muc', 'node_modules', '__pycache__'}   # và mọi thư mục tên bắt đầu bằng dấu chấm
_NHAY = re.compile(r'cookie|passw|mat[-_ ]?khau|mật khẩu|token|secret|credential|id_rsa|\.env$|\.pem$|\.key$|\.kdbx$|\.ppk$')


def bo_qua(ten):
    l = ten.lower()
    return (l in ('.stignore', 'desktop.ini', 'thumbs.db', 'claude.md', 'agents.md', 'gemini.md') or l.startswith(('~$', '.syncthing.', '~syncthing~', '.~lock'))
            or l.endswith(('.tmp', '.tram', '.tam', '.part', '.partial', '.crdownload')) or bool(_NHAY.search(l)))


def kho_tam(thu_muc):
    """Chỗ để kho tạm của một thư mục làm việc. None khi chỗ đó lại nằm trong chính thư mục làm việc (sẽ bị đồng bộ đi)."""
    goc = os.environ.get('LOCALAPPDATA') or os.path.join(os.path.expanduser('~'), '.ban-viec')
    tm = os.path.normcase(os.path.abspath(thu_muc))
    p = os.path.join(goc, 'BanViec', TEN, hashlib.sha256(tm.encode('utf-8')).hexdigest()[:12])
    return None if os.path.normcase(os.path.abspath(p)).startswith(os.path.join(tm, '')) else p


def ma_moi(now):
    return '%s-%s' % (time.strftime('%Y%m%d-%H%M%S', time.localtime(now)), secrets.token_hex(2))


class GiuTam:
    def __init__(self, thu_muc, goc):
        self.thu_muc, self.goc = thu_muc, goc
        self.khoa = threading.Lock()
        self.so = {'v': 1, 'tep': {}, 'xoa': {}, 'on': 0}   # tep: đường dẫn -> [giờ sửa, cỡ, mã băm, lúc chép]; xoa: mã đợt -> {luc, ds}
        self.phien, self.qua_lon, self._don = 0, False, 0.0
        try:
            j = gat.doc_json(os.path.join(goc, 'so.json'), kiem=lambda o: isinstance(o, dict) and isinstance(o.get('tep'), dict) and isinstance(o.get('xoa'), dict))[0]
            if isinstance(j, dict) and isinstance(j.get('tep'), dict) and isinstance(j.get('xoa'), dict):
                self.so.update(tep=j['tep'], xoa=j['xoa'], on=j.get('on') or 0)
        except (OSError, ValueError):
            pass

    def _luu(self):          # gọi khi đang giữ khoa
        os.makedirs(self.goc, exist_ok=True)
        gat.ghi_json(os.path.join(self.goc, 'so.json'), self.so, bak=True, ma_hoa='utf-8', ensure_ascii=False)
        self.phien += 1

    def _ban(self, sha):
        return os.path.join(self.goc, 'ban', sha[:2], sha)

    def di(self):
        """File cần giữ trong thư mục làm việc: {đường dẫn gạch xuôi: (giờ sửa, cỡ)}. None khi quá nhiều file."""
        ra = {}
        for goc, ds, fs in os.walk(self.thu_muc):
            ds[:] = [d for d in ds if d not in BO_QUA and not d.startswith('.')]
            for f in fs:
                if bo_qua(f):
                    continue
                p = os.path.join(goc, f)
                try:
                    st = os.lstat(p)
                except OSError:
                    continue
                if stat.S_ISREG(st.st_mode) and st.st_size <= TOI_DA_TEP:
                    ra[os.path.relpath(p, self.thu_muc).replace(os.sep, '/')] = (st.st_mtime, st.st_size)
                    if len(ra) > TOI_DA_SO:
                        return None
        return ra

    def _cat(self, rel):
        """Chép một file vào kho tạm theo mã băm nội dung (nội dung đã có thì thôi). Trả về mã băm, None khi không đọc được (đang bị khoá)."""
        d = os.path.join(self.goc, 'ban')
        os.makedirs(d, exist_ok=True)
        tam, h = gat.ten_tam(os.path.join(d, 'chep')), hashlib.sha256()
        try:
            with open(os.path.join(self.thu_muc, *rel.split('/')), 'rb') as nguon, open(tam, 'xb') as dich:
                for b in iter(lambda: nguon.read(1 << 20), b''):
                    h.update(b)
                    dich.write(b)
            sha = h.hexdigest()
            if not os.path.exists(self._ban(sha)):
                os.makedirs(os.path.dirname(self._ban(sha)), exist_ok=True)
                gat.thay_tam(tam, self._ban(sha))
            return sha
        except OSError:
            return None
        finally:
            gat.xoa_tam(tam)                   # đã thay thì không còn; bản trùng hay chép hỏng thì bỏ, xoá không được để don_tam dọn

    def _con_cho(self):
        try:
            os.makedirs(self.goc, exist_ok=True)
            return shutil.disk_usage(self.goc).free > CON_TRONG
        except OSError:
            return False

    def luot(self, now=None, on=False):
        """Một lượt: chép file vừa có hay vừa sửa, ghi file vừa mất, dọn kho. on: lúc này máy đang thấy máy chủ."""
        now = time.time() if now is None else now
        cur = self.di()
        self.qua_lon = cur is None
        if cur is None:
            return
        with self.khoa:
            tep = dict(self.so['tep'])
            if on:
                self.so['on'] = now
        moi = sorted((r for r, (mt, co) in cur.items() if now - mt <= GIU_TEP and (r not in tep or tep[r][0] != mt or tep[r][1] != co)), key=lambda r: -cur[r][0])
        chep, het, du = {}, 0, self._con_cho()
        for r in moi:                        # mới sửa nhất trước, mỗi lượt tối đa TOI_DA_LUOT byte; còn lại để lượt sau
            if not du or het + cur[r][1] > TOI_DA_LUOT:
                break
            sha = self._cat(r)
            if sha:
                chep[r] = [cur[r][0], cur[r][1], sha, now]
                het += cur[r][1]
        gio = {}
        for mt, co in cur.values():
            gio.setdefault(co, []).append(mt)
        mat = [r for r in tep if r not in cur]
        xoa = [r for r in mat if not any(abs(m - tep[r][0]) <= 2 for m in gio.get(tep[r][1], ()))]   # còn file cùng cỡ cùng giờ sửa: chỉ dời chỗ, đổi tên
        with self.khoa:
            doi = bool(chep or mat)
            for r in mat:
                self.so['tep'].pop(r, None)
            self.so['tep'].update(chep)
            if xoa:
                self.so['xoa'][ma_moi(now)] = {'luc': now, 'ds': [{'duong': r, 'mt': tep[r][0], 'co': tep[r][1], 'sha': tep[r][2], 'lay': None} for r in sorted(xoa)]}
            doi = self._don_so(now) or doi
            if doi:
                self._luu()
        if doi or now - self._don > 600:
            self._don = now
            self._don_ban()

    def _don_so(self, now):
        """Bỏ bản không cần giữ nữa và giữ cả kho dưới trần. Gọi khi đang giữ khoa. Trả về True khi sổ đổi."""
        doi, on = False, self.so.get('on') or 0
        for r, e in list(self.so['tep'].items()):
            if now - e[3] > GIU_TEP and on - e[3] > 600:      # máy đã thấy máy chủ mười phút sau lần chép: file đã về máy chủ, máy chủ giữ tiếp
                del self.so['tep'][r]
                doi = True
        for k, d in list(self.so['xoa'].items()):
            if now - d['luc'] > GIU_XOA or all(x.get('lay') and now - (x.get('lay_luc') or 0) > GIU_LAY for x in d['ds']):
                del self.so['xoa'][k]
                doi = True
        dem, co = {}, {}
        cac = [('tep', r, e[3], e[2], e[1]) for r, e in self.so['tep'].items()]
        cac += [('xoa', (k, i), d['luc'], x['sha'], x['co']) for k, d in self.so['xoa'].items() for i, x in enumerate(d['ds']) if not x.get('lay')]
        for _l, _k, _t, sha, c in cac:
            dem[sha], co[sha] = dem.get(sha, 0) + 1, c
        tong = sum(co.values())
        for loai, k, _t, sha, _c in sorted(cac, key=lambda x: (x[0] != 'tep', x[2])):   # quá trần: bỏ bản cũ nhất, bản của file còn đó trước
            if tong <= TOI_DA_KHO:
                break
            if loai == 'tep':
                del self.so['tep'][k]
            else:
                self.so['xoa'][k[0]]['ds'][k[1]]['lay'] = ''         # hết chỗ giữ: không còn lấy lại được từ máy này
                self.so['xoa'][k[0]]['ds'][k[1]]['lay_luc'] = now
            doi = True
            dem[sha] -= 1
            if not dem[sha]:
                tong -= co[sha]
        return doi

    def _don_ban(self):
        """Xoá nội dung trong kho tạm không còn dòng nào trong sổ dùng tới. Chỉ đụng kho tạm của chính Bàn Việc."""
        with self.khoa:
            dung = {e[2] for e in self.so['tep'].values()} | {x['sha'] for d in self.so['xoa'].values() for x in d['ds'] if not x.get('lay')}
        for goc, _ds, fs in os.walk(os.path.join(self.goc, 'ban')):
            for f in fs:
                p = os.path.join(goc, f)
                try:
                    if f not in dung and (not (f.startswith('.chep-') or gat.MAU_TAM.match(f)) or time.time() - os.path.getmtime(p) > 3600):
                        os.remove(p)
                except OSError:
                    continue

    def xem(self):
        """File đã xoá có bản tạm, cho mục File đã xoá: {phien, ds: [{dot, luc, duong, co, lay, lay_luc}]}."""
        with self.khoa:
            return {'phien': self.phien, 'ds': [{'dot': k, 'luc': d['luc'], 'duong': x['duong'], 'co': x['co'], 'lay': x.get('lay'), 'lay_luc': x.get('lay_luc')}
                                                for k, d in self.so['xoa'].items() for x in d['ds']]}

    def lay(self, dot, duong, now=None):
        """Lấy lại một file đã xoá từ bản tạm, về đúng chỗ cũ. Trả về đường dẫn (gạch xuôi) file đã ghi. ValueError kèm câu cho người dùng khi không lấy được."""
        now = time.time() if now is None else now
        with self.khoa:
            d = self.so['xoa'].get(dot)
            x = next((x for x in d['ds'] if x['duong'] == duong), None) if d else None
            if not x or x.get('lay') == '':
                raise ValueError('Máy này không còn bản tạm của file đó.')
            if x.get('lay'):
                return x['lay']
            sha, mt = x['sha'], x['mt']
        phan = duong.split('/')
        if any(p in ('', '.', '..') for p in phan) or not os.path.isfile(self._ban(sha)):
            raise ValueError('Máy này không còn bản tạm của file đó.')
        thu = os.path.join(self.thu_muc, *phan[:-1])
        os.makedirs(thu, exist_ok=True)
        i = phan[-1].rfind('.')
        than, duoi = (phan[-1][:i], phan[-1][i:]) if i > 0 else (phan[-1], '')
        for k in range(60):
            ten = phan[-1] if k == 0 else '%s (lấy lại)%s' % (than, duoi) if k == 1 else '%s (lấy lại %d)%s' % (than, k, duoi)
            p = os.path.join(thu, ten)
            if os.path.lexists(p):
                continue
            tam = gat.ten_tam(p)
            try:
                shutil.copyfile(self._ban(sha), tam)
            except OSError:
                gat.xoa_tam(tam)                       # file chép dở do chính Bàn Việc vừa tạo
                raise
            try:
                gat.thay_tam(tam, p, khong_de=True)    # chỉ tạo file mới: chỗ đã có file thì sang tên kế tiếp, không bao giờ đè
            except FileExistsError:
                continue
            os.utime(p, (mt, mt))
            moi = '/'.join(phan[:-1] + [ten])
            with self.khoa:
                x['lay'], x['lay_luc'] = moi, now
                self._luu()
            return moi
        raise ValueError('Không còn tên trống để đặt file lấy lại.')

    def vong(self, on=lambda: False, ghi=lambda s: None):
        """Chạy mãi trong một luồng nền: mỗi lượt cách nhau ít nhất năm giây. on() hỏi mỗi phút một lần."""
        hoi, tot, loi = 0.0, False, ''
        while True:
            t0 = time.time()
            try:
                if t0 - hoi > 60:
                    hoi, tot = t0, bool(on())
                self.luot(t0, tot)
                loi = ''
            except Exception as e:     # một lượt hỏng không được làm dừng Bàn Việc; cùng một lỗi chỉ kể một lần
                if str(e) != loi:
                    loi = str(e)
                    ghi('Giữ tạm file gặp lỗi: %s' % loi[:200])
            time.sleep(max(5.0, (time.time() - t0) * 20))
