# -*- coding: utf-8 -*-
"""Tìm tài liệu tự học từ cách dùng (B72). Không AI, không dịch vụ ngoài: một sổ SQLite riêng cạnh sổ mục lục.

Sổ học (muc-luc.db-hoc) giữ ba thứ:
  nk   nhật ký tìm: mỗi lần tìm một dòng (lúc, bàn, kênh, câu đã chuẩn hoá, số kết quả người tìm được thấy, bậc tìm đã dùng, mã các kết quả đầu,
       và mã tài liệu người tìm thật sự lấy hay mở sau đó). Giữ GIU dòng gần nhất.
  ung  bằng chứng cho một cặp từ cùng nghĩa: bàn nào, ngày nào gõ câu A không ra rồi gõ câu B và lấy được tài liệu.
  dn   cặp từ cùng nghĩa: 'cho' (ứng viên, chưa dùng), 'dung' (đang dùng khi tìm), 'xoa' (người điều hành đã bỏ: máy không học lại).

Luật quyền: sổ chỉ ghi mã tài liệu người tìm ĐƯỢC THẤY; từ cùng nghĩa chỉ lấy chữ người tìm đã gõ, không lấy chữ trong tên hay nội dung tài liệu;
xếp hạng theo mức dùng chỉ đổi thứ tự những tài liệu đã qua quyen() của người hỏi. Câu tìm là dữ liệu nội bộ: sổ chỉ nằm trên máy chủ, tên bắt đầu
bằng muc-luc.db nên luật sao lưu đang có (muc-luc.db*) không chép nó đi đâu.

Sổ học hỏng hay bận thì việc tìm vẫn chạy như chưa có phần học: mọi hàm của So nuốt lỗi SQLite, gọi `bao` rồi trả giá trị rỗng.
"""
import json
import os
import re
import sqlite3
import time

from . import tai_lieu

GIU = 20000        # số dòng nhật ký giữ lại; đầy thì bỏ dòng cũ nhất
CUA_SO = 300       # giây: câu A không ra và câu B lấy được phải cách nhau không quá ngần này mới tính là cùng một lần đi tìm
LAY_SAU = 1800     # giây: lấy hay mở một tài liệu trong ngần này sau lần tìm thì tính là kết quả của lần tìm đó
TRUNG = 10         # giây: cùng bàn, cùng câu trong ngần này chỉ ghi một dòng (bấm hai lần, một câu hỏi tìm hai lượt)
LAN = 3            # ứng viên lặp đủ chừng này lần, từ ít nhất 2 bàn hay 2 ngày khác nhau, thì thành từ cùng nghĩa đang dùng (cau-hinh: hoc_tim_lan)
TU_TOI_DA = 4      # mỗi vế của một cặp học được dài nhất chừng này từ
DAI = 40           # số ký tự dài nhất của một vế
NUA_DOI = 30       # ngày: một lần lấy cách đây chừng này ngày chỉ còn tính một nửa
DAY = 1.5          # điểm dùng tối thiểu để một tài liệu được đẩy lên: hai lần lấy gần đây (một lần thì chưa gọi là "hay được lấy")
_BANG = ('CREATE TABLE IF NOT EXISTS nk(id INTEGER PRIMARY KEY, luc REAL NOT NULL, ban TEXT NOT NULL, kenh TEXT NOT NULL, cau TEXT NOT NULL, '
         'khoa TEXT NOT NULL, so INTEGER NOT NULL, bac TEXT NOT NULL, ids TEXT NOT NULL, lay INTEGER)',
         'CREATE INDEX IF NOT EXISTS nk_khoa ON nk(khoa, id)',            # điểm dùng của một câu; câu đó lần gần nhất có ra không
         'CREATE INDEX IF NOT EXISTS nk_ban ON nk(ban, id)',              # lần tìm vừa rồi của một bàn
         'CREATE INDEX IF NOT EXISTS nk_hong ON nk(luc) WHERE so = 0',    # báo cáo tìm không ra: chỉ các dòng không ra, theo ngày
         'CREATE TABLE IF NOT EXISTS ung(a TEXT NOT NULL, b TEXT NOT NULL, ban TEXT NOT NULL, ngay TEXT NOT NULL, luc REAL NOT NULL)',
         'CREATE INDEX IF NOT EXISTS ung_cap ON ung(a, b)',
         'CREATE TABLE IF NOT EXISTS dn(a TEXT NOT NULL, b TEXT NOT NULL, tt TEXT NOT NULL, nguon TEXT NOT NULL, luc REAL NOT NULL, '
         'PRIMARY KEY(a, b)) WITHOUT ROWID')


def mo(db):
    c = sqlite3.connect(db, timeout=5)
    try:
        c.execute('PRAGMA journal_mode=WAL')        # người điều hành xem bảng trong lúc một bàn đang tìm: đọc không chờ ghi
        c.execute('PRAGMA synchronous=NORMAL')
        for s in _BANG:
            c.execute(s)
    except BaseException:
        c.close()
        raise
    return c


def _tu(s):
    return re.findall(r'[0-9a-z]+', tai_lieu.chuan(s))


def khoa(hoi):
    """Khoá của một câu tìm: các từ khoá xếp theo thứ tự chữ cái. 'báo giá hoà phú' và 'hoa phu bao gia' là một câu."""
    return ' '.join(sorted(set(tai_lieu.tu_khoa(hoi))))


def cap_doi(a, b):
    """Hai câu tìm (danh sách từ) khác nhau đúng một chỗ: (khúc của a, khúc của b), mỗi khúc 1 tới TU_TOI_DA từ; không thì None.
    'hdmb tuan phat' và 'hop dong mua ban tuan phat' → ('hdmb', 'hop dong mua ban'). Đảo thứ tự từ hay đổi nhiều chỗ thì không đoán."""
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:
        i += 1
    j = 0
    while j < min(len(a), len(b)) - i and a[-1 - j] == b[-1 - j]:
        j += 1
    x, y = a[i:len(a) - j], b[i:len(b) - j]
    if not x or not y or len(x) > TU_TOI_DA or len(y) > TU_TOI_DA or set(x) & set(y):
        return None
    x, y = ' '.join(x), ' '.join(y)
    return (x, y) if 2 <= len(x) <= DAI and 2 <= len(y) <= DAI else None


class So:
    """Sổ học của một sổ mục lục. dong_ho: giờ lúc này (bài kiểm thay); lan(): ngưỡng số lần (None: LAN); bao(): gọi khi sổ học lỗi."""

    def __init__(self, db, dong_ho=time.time, lan=None, giu=GIU, bao=None):
        self.db, self.dong_ho, self.lan, self.giu, self.bao = db, dong_ho, lan, giu, bao

    def _lam(self, ham, mac=None):
        try:
            c = mo(self.db)
            try:
                with c:
                    return ham(c)
            finally:
                c.close()
        except (sqlite3.Error, OSError):
            if self.bao:
                self.bao()
            return mac

    def cau_cua(self, ban, sau, n=200):
        """B78: các câu một bàn đã tìm từ lúc `sau`, mới trước: gợi ý kỹ năng cho chính bàn đó. Chưa có sổ thì rỗng (không tạo sổ)."""
        if not os.path.exists(self.db):
            return []
        return self._lam(lambda c: [r[0] for r in c.execute('SELECT cau FROM nk WHERE ban = ? AND luc >= ? ORDER BY id DESC LIMIT ?', (ban, sau, n))], [])

    def nk_khoang(self, tu, den, kenh):
        """B124: các lần tìm của bàn (ban khác rỗng) trong [tu, den] qua các kênh `kenh`, cũ trước: [{luc, ban, kenh, cau, so, lay}].
        Chưa có sổ thì rỗng (không tạo sổ)."""
        if not os.path.exists(self.db) or not kenh:
            return []
        return self._lam(lambda c: [dict(zip(('luc', 'ban', 'kenh', 'cau', 'so', 'lay'), r)) for r in c.execute(
            "SELECT luc, ban, kenh, cau, so, lay FROM nk WHERE luc >= ? AND luc <= ? AND ban != '' AND kenh IN (%s) ORDER BY id LIMIT 5000"
            % ','.join('?' * len(kenh)), (tu, den) + tuple(kenh))], [])

    # ---------- nhật ký tìm ----------
    def ghi(self, ban, kenh, hoi, bac, ids):
        """Ghi một lần tìm. ids: mã các tài liệu người tìm được thấy, theo thứ tự đã đưa (không bao giờ có tài liệu bị ẩn với họ)."""
        k = khoa(hoi)
        if not k:
            return
        now, cau, ids = self.dong_ho(), ' '.join(tai_lieu.chuan(hoi).split())[:tai_lieu.TOI_DA_HOI], [int(i) for i in ids][:tai_lieu.SO_KET_QUA]

        def lam(c):
            if c.execute('SELECT 1 FROM nk WHERE ban = ? AND kenh = ? AND khoa = ? AND luc > ? ORDER BY id DESC LIMIT 1', (ban, kenh, k, now - TRUNG)).fetchone():
                return
            c.execute('INSERT INTO nk(luc, ban, kenh, cau, khoa, so, bac, ids) VALUES(?,?,?,?,?,?,?,?)',
                      (now, ban, kenh, cau, k, len(ids), bac if ids else 'khong-ra', json.dumps(ids)))
            c.execute('DELETE FROM nk WHERE id <= (SELECT MAX(id) FROM nk) - ?', (self.giu,))
        self._lam(lam)

    def lay(self, ban, tl):
        """Bàn vừa lấy hay mở tài liệu `tl`: ghi vào lần tìm gần nhất của bàn đã đưa ra tài liệu đó. Lần đầu lấy từ lần tìm ấy thì xét các câu
        bàn này gõ ngay trước mà không lấy gì: câu khác đúng một khúc thành bằng chứng cho một cặp từ cùng nghĩa."""
        now, tl = self.dong_ho(), int(tl)

        def lam(c):
            rs = c.execute('SELECT id, luc, cau, ids, lay FROM nk WHERE ban = ? AND luc >= ? ORDER BY id DESC LIMIT 20', (ban, now - LAY_SAU)).fetchall()
            b = next((r for r in rs if tl in json.loads(r[3])), None)
            if not b:
                return
            c.execute('UPDATE nk SET lay = ? WHERE id = ?', (tl, b[0]))   # shortcut: một lần tìm chỉ nhớ tài liệu lấy sau cùng; cần đếm đủ thì tách bảng riêng
            if b[4] is not None:
                return
            tb = tai_lieu.tu_khoa(b[2])
            for r in rs:                        # mới nhất trước
                if r[0] >= b[0]:
                    continue
                if r[4] is not None or b[1] - r[1] > CUA_SO:
                    break                       # tới lần tìm đã lấy được trước đó, hay đã quá lâu: lần đi tìm này bắt đầu sau dòng đó
                cap = cap_doi(tai_lieu.tu_khoa(r[2]), tb)
                if cap:
                    self._bang_chung(c, cap, ban, now)
        self._lam(lam)

    # ---------- từ cùng nghĩa ----------
    @staticmethod
    def _tim_cap(c, a, b):
        return c.execute('SELECT a, b, tt FROM dn WHERE (a = ? AND b = ?) OR (a = ? AND b = ?)', (a, b, b, a)).fetchone()

    def _bang_chung(self, c, cap, ban, now):
        r = self._tim_cap(c, *cap)
        if r and r[2] == 'xoa':
            return                              # người điều hành đã bỏ cặp này: không học lại
        if not r:
            c.execute("INSERT INTO dn(a, b, tt, nguon, luc) VALUES(?,?,'cho','hoc',?)", cap + (now,))
        a, b = (r[0], r[1]) if r else cap
        c.execute('INSERT INTO ung(a, b, ban, ngay, luc) VALUES(?,?,?,?,?)', (a, b, ban, time.strftime('%Y-%m-%d', time.localtime(now)), now))
        if r and r[2] != 'cho':
            return
        n, so_ban, so_ngay = c.execute('SELECT COUNT(*), COUNT(DISTINCT ban), COUNT(DISTINCT ngay) FROM ung WHERE a = ? AND b = ?', (a, b)).fetchone()
        try:
            can = max(1, int(self.lan())) if self.lan else LAN
        except (TypeError, ValueError):
            can = LAN
        if n >= can and (so_ban >= 2 or so_ngay >= 2):
            c.execute("UPDATE dn SET tt = 'dung', luc = ? WHERE a = ? AND b = ?", (now, a, b))

    def cap(self, n=200):
        """Bảng cho người điều hành: [{'a', 'b', 'tt' ('cho' hay 'dung'), 'lan' (số lần máy thấy), 'nguon' ('hoc' hay 'tay')}], ứng viên trước."""
        return self._lam(lambda c: [{'a': a, 'b': b, 'tt': tt, 'nguon': ng, 'lan': lan} for a, b, tt, ng, lan in c.execute(
            "SELECT d.a, d.b, d.tt, d.nguon, (SELECT COUNT(*) FROM ung u WHERE u.a = d.a AND u.b = d.b) AS lan FROM dn d WHERE d.tt != 'xoa' "
            'ORDER BY d.tt, lan DESC, d.a LIMIT ?', (n,))], [])

    def dong_nghia(self):
        """{cụm: [cụm cùng nghĩa]} của các cặp đang dùng, cả hai chiều."""
        def lam(c):
            ra = {}
            for a, b in c.execute("SELECT a, b FROM dn WHERE tt = 'dung' ORDER BY a, b"):
                ra.setdefault(a, []).append(b)
                ra.setdefault(b, []).append(a)
            return ra
        return self._lam(lam, {})

    def them(self, a, b):
        """Người điều hành tự thêm một cặp: dùng ngay. ValueError (lời cho người đọc) khi cặp không dùng được."""
        a, b = ' '.join(_tu(a)), ' '.join(_tu(b))
        if not a or not b:
            raise ValueError('Gõ đủ hai ô: cách gọi thứ nhất và cách gọi thứ hai.')
        if a == b:
            raise ValueError('Hai cách gọi này máy đã coi là một. Máy không phân biệt dấu và chữ hoa.')
        if min(len(a), len(b)) < 2 or max(len(a), len(b)) > DAI:
            raise ValueError('Mỗi cách gọi dài từ 2 đến %d chữ cái.' % DAI)
        now = self.dong_ho()

        def lam(c):
            r = self._tim_cap(c, a, b)
            if r:
                c.execute("UPDATE dn SET tt = 'dung', nguon = 'tay', luc = ? WHERE a = ? AND b = ?", (now, r[0], r[1]))
            else:
                c.execute("INSERT INTO dn(a, b, tt, nguon, luc) VALUES(?,?,'dung','tay',?)", (a, b, now))
            return True
        return self._lam(lam, False)

    def _doi(self, a, b, tu, sang):
        a, b, now = ' '.join(_tu(a)), ' '.join(_tu(b)), self.dong_ho()
        return self._lam(lambda c: c.execute('UPDATE dn SET tt = ?, luc = ? WHERE ((a = ? AND b = ?) OR (a = ? AND b = ?)) AND tt IN (%s)' % ','.join('?' * len(tu)),
                                             (sang, now, a, b, b, a) + tu).rowcount > 0, False)

    def duyet(self, a, b):
        """Người điều hành duyệt một ứng viên: từ giờ dùng khi tìm. False khi không có ứng viên đó."""
        return self._doi(a, b, ('cho',), 'dung')

    def xoa(self, a, b):
        """Người điều hành bỏ một cặp: thôi dùng, và máy không tự học lại cặp đó. False khi không có."""
        return self._doi(a, b, ('cho', 'dung'), 'xoa')

    def mo_rong(self, tk):
        """Câu tìm (danh sách từ) thành các nhóm FTS5, từ hay cụm nào có từ cùng nghĩa thì thành nhóm "hoặc"; không từ nào có thì []."""
        dn = self.dong_nghia()
        ra, i, co = [], 0, False
        while dn and i < len(tk):
            for k in range(min(TU_TOI_DA, len(tk) - i), 0, -1):          # cụm dài trước: 'hop dong mua ban' trước 'hop dong'
                cum = ' '.join(tk[i:i + k])
                if cum in dn:
                    ra.append('(' + ' OR '.join('"%s"*' % x for x in [cum] + dn[cum]) + ')')
                    i, co = i + k, True
                    break
            else:
                ra.append('"%s"*' % tk[i])
                i += 1
        return ra if co else []

    # ---------- xếp hạng theo mức dùng ----------
    def xep(self, hoi, ds):
        """Đưa lên đầu những tài liệu trong ds hay được lấy cho đúng câu này (điểm từ DAY trở lên, lần lấy càng cũ càng nhẹ); thứ tự còn lại giữ nguyên.
        Chỉ xếp lại ds đã cho: gọi sau khi đã lọc quyền thì không bao giờ đưa thêm tài liệu nào vào."""
        k, now = khoa(hoi), self.dong_ho()
        if not k or len(ds) < 2:
            return ds
        diem = {}
        for tl, luc in self._lam(lambda c: c.execute('SELECT lay, luc FROM nk WHERE khoa = ? AND lay IS NOT NULL', (k,)).fetchall(), []):
            diem[tl] = diem.get(tl, 0.0) + 0.5 ** (max(0.0, now - luc) / (NUA_DOI * 86400.0))
        diem = {tl: d for tl, d in diem.items() if d >= DAY}
        return sorted(ds, key=lambda d: -diem.get(d['id'], 0.0)) if diem else ds

    # ---------- báo cáo tìm không ra ----------
    def khong_ra(self, ngay, n=10):
        """Các câu tìm không ra nhiều nhất trong `ngay` ngày qua: [{'cau' (như người đầu tiên gõ), 'lan', 'ban' (số bàn)}]. Câu nào lần tìm gần nhất
        đã ra kết quả (tài liệu đã vào, đã có từ cùng nghĩa) thì thôi không kể."""
        return self._lam(lambda c: [{'cau': cau, 'lan': lan, 'ban': ban} for cau, lan, ban, _ in c.execute(
            'SELECT cau, COUNT(*) AS lan, COUNT(DISTINCT ban), MIN(id) AS dau FROM nk WHERE luc >= ? AND so = 0 '
            'AND (SELECT m.so FROM nk m WHERE m.khoa = nk.khoa ORDER BY m.id DESC LIMIT 1) = 0 GROUP BY khoa ORDER BY lan DESC, dau LIMIT ?',
            (self.dong_ho() - ngay * 86400, n))], [])

    def dem_khong_ra(self, tu, den):
        """Số lần tìm không ra trong khoảng [tu, den]."""
        return self._lam(lambda c: c.execute('SELECT COUNT(*) FROM nk WHERE luc >= ? AND luc <= ? AND so = 0', (tu, den)).fetchone()[0], 0)
