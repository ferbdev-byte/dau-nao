# -*- coding: utf-8 -*-
"""B73: kho tin nhắn giữa các Bàn Việc, một tệp SQLite riêng của máy chủ (bộ chuyển đụng đĩa; quy tắc ở nhan_tin.py, lắp ráp ở
may_chu/nhan_tin.py).

Hai bảng. tin: mỗi tin một dòng, `so` do kho cấp và chỉ tăng (AUTOINCREMENT: xoá tin cũ rồi số cũng không dùng lại, nên mốc "đã xem tới
số mấy" luôn đúng) và là thứ tự chung cho mọi máy; (tu, id) duy nhất nên bàn gửi lại cùng mã tin không thành hai tin. doc: mốc đã xem của
từng người trong từng cuộc trò chuyện, chỉ tiến.

Cấu hình: WAL (ghi không chặn đọc, synchronous=NORMAL là an toàn), busy_timeout cho mỗi kết nối, bảng STRICT, bảng doc WITHOUT ROWID
(khoá chính ghép hai cột chữ), ghi trong BEGIN IMMEDIATE, mọi câu lệnh dùng tham số `?`. Một kết nối, một khoá: mỗi lệnh xong trong vài
mili giây, không cần nhiều kết nối."""
import sqlite3
import threading

_BANG = """
CREATE TABLE IF NOT EXISTS tin(
  so  INTEGER PRIMARY KEY AUTOINCREMENT,
  hoi TEXT NOT NULL,
  tu  TEXT NOT NULL,
  chu TEXT NOT NULL,
  luc INTEGER NOT NULL,
  id  TEXT NOT NULL,
  den TEXT NOT NULL DEFAULT '',
  UNIQUE(tu, id)
) STRICT;
CREATE INDEX IF NOT EXISTS tin_hoi ON tin(hoi, so);
CREATE INDEX IF NOT EXISTS tin_luc ON tin(luc);
CREATE TABLE IF NOT EXISTS doc(
  hoi   TEXT NOT NULL,
  nguoi TEXT NOT NULL,
  so    INTEGER NOT NULL,
  luc   INTEGER NOT NULL,
  PRIMARY KEY(hoi, nguoi)
) STRICT, WITHOUT ROWID;
"""
_COT = ('so', 'tu', 'chu', 'luc', 'id', 'den')


class KhoTin:
    def __init__(self, duong):
        self._khoa = threading.Lock()
        self._c = sqlite3.connect(duong, timeout=5, isolation_level=None, check_same_thread=False)   # isolation_level=None: tự viết BEGIN IMMEDIATE
        try:
            self._c.execute('PRAGMA busy_timeout = 5000')
            self._c.execute('PRAGMA journal_mode = WAL')
            self._c.execute('PRAGMA synchronous = NORMAL')
            self._c.executescript(_BANG)
            if self._c.execute('PRAGMA quick_check').fetchone()[0] != 'ok':     # một lần lúc mở: kho hỏng thì báo ngay, không để lỗi giữa chừng
                raise sqlite3.DatabaseError('kho tin nhắn hỏng')
        except BaseException:
            self._c.close()                 # Windows: còn kết nối thì không đổi tên được tệp hỏng
            raise

    def _ghi(self, sql, ts):
        """Một lệnh ghi trong BEGIN IMMEDIATE. Trả các dòng lệnh trả về."""
        with self._khoa:
            self._c.execute('BEGIN IMMEDIATE')
            try:
                ra = self._c.execute(sql, ts).fetchall()
                self._c.execute('COMMIT')
                return ra
            except BaseException:
                self._c.execute('ROLLBACK')
                raise

    def _doc(self, sql, ts=()):
        with self._khoa:
            return self._c.execute(sql, ts).fetchall()

    def so_cua(self, tu, id_):
        """Số của tin người này đã gửi với mã này, hay 0."""
        r = self._doc('SELECT so FROM tin WHERE tu = ? AND id = ?', (tu, id_))
        return r[0][0] if r else 0

    def them(self, hoi, tu, chu, luc, id_, den=''):
        """Thêm một tin. Trả (số, mới): cùng (tu, id) đã có thì trả số cũ và False, không ghi gì."""
        r = self._ghi('INSERT INTO tin(hoi, tu, chu, luc, id, den) VALUES(?, ?, ?, ?, ?, ?) ON CONFLICT(tu, id) DO NOTHING RETURNING so',
                      (hoi, tu, chu, int(luc), id_, den))
        return (r[0][0], True) if r else (self.so_cua(tu, id_), False)

    def dem_gan(self, tu, tu_luc):
        """Số tin người này gửi từ lúc tu_luc (cho giới hạn tốc độ)."""
        return self._doc('SELECT count(*) FROM tin WHERE tu = ? AND luc > ?', (tu, int(tu_luc)))[0][0]

    def cac_hoi(self):
        """{cuộc trò chuyện: số tin lớn nhất}. Đi trọn trong chỉ mục (hoi, so)."""
        return dict(self._doc('SELECT hoi, max(so) FROM tin GROUP BY hoi'))

    def lon_nhat(self, hoi):
        return self._doc('SELECT coalesce(max(so), 0) FROM tin WHERE hoi = ?', (hoi,))[0][0]

    def tin(self, hoi, n):
        """n tin mới nhất của một cuộc trò chuyện, cũ trước."""
        r = self._doc('SELECT so, tu, chu, luc, id, den FROM tin WHERE hoi = ? ORDER BY so DESC LIMIT ?', (hoi, int(n)))
        return [dict(zip(_COT, x)) for x in reversed(r)]

    def xem(self, hoi, nguoi, so, luc):
        """Người này đã xem tới tin số `so`. Mốc chỉ tiến (máy thứ hai báo mốc cũ hơn thì giữ mốc lớn)."""
        self._ghi('INSERT INTO doc(hoi, nguoi, so, luc) VALUES(?, ?, ?, ?) ON CONFLICT(hoi, nguoi) DO UPDATE SET so = excluded.so, luc = excluded.luc '
                  'WHERE excluded.so > doc.so', (hoi, nguoi, int(so), int(luc)))

    def da_xem(self, hoi):
        return dict(self._doc('SELECT nguoi, so FROM doc WHERE hoi = ?', (hoi,)))

    def dem(self, tu_luc):
        """(tổng số tin đang giữ, số tin từ lúc tu_luc)."""
        return self._doc('SELECT count(*), coalesce(sum(luc >= ?), 0) FROM tin', (int(tu_luc),))[0]

    def don(self, truoc):
        """Xoá tin ghi trước lúc `truoc`, cập nhật thống kê cho bộ lập kế hoạch truy vấn, gộp WAL vào tệp chính. Trả số tin đã xoá."""
        n = len(self._ghi('DELETE FROM tin WHERE luc < ? RETURNING so', (int(truoc),)))
        with self._khoa:
            self._c.execute('PRAGMA optimize')
            self._c.execute('PRAGMA wal_checkpoint(TRUNCATE)')
        return n

    def chup(self, dich):
        """Bản chụp nguyên vẹn sang tệp `dich` (API backup của SQLite): sao lưu chép tệp đang ghi dở cùng tệp -wal thì có thể lệch nhau."""
        d = sqlite3.connect(dich)
        try:
            d.execute('PRAGMA journal_mode = MEMORY')    # không để tệp -journal cạnh tệp tạm khi sập giữa chừng
            with self._khoa:
                self._c.backup(d)
        finally:
            d.close()

    def dong(self):
        with self._khoa:
            self._c.close()
