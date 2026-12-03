# -*- coding: utf-8 -*-
"""Chứng chỉ tự ký cho kênh bàn (B44): khoá RSA-2048 và chứng chỉ X.509, chỉ thư viện chuẩn.

Thư viện chuẩn của Python không tạo được chứng chỉ, mà máy chủ không được thêm thư viện ngoài, nên tệp này tự làm: sinh số nguyên tố
bằng `secrets` và Miller-Rabin, mã hoá DER, ký PKCS#1 v1.5 với SHA-256. Bàn Việc không tin chứng chỉ theo tên mà ghim mã băm SHA-256
của bản DER (`ma_bam`), nên chứng chỉ không cần ai ký và không cần tên máy. Không đụng đĩa: người gọi tự ghi hai chuỗi PEM.
"""
import base64
import datetime
import hashlib
import secrets

E = 65537
_NHO = [p for p in range(3, 2000, 2) if all(p % q for q in range(3, int(p ** 0.5) + 1, 2))]


def _la_nguyen_to(n, vong=40):
    for p in _NHO:
        if n % p == 0:
            return n == p
    d, s = n - 1, 0
    while d % 2 == 0:
        d, s = d // 2, s + 1
    for _ in range(vong):
        x = pow(secrets.randbelow(n - 3) + 2, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def _nguyen_to(bit):
    while True:
        n = secrets.randbits(bit) | (3 << (bit - 2)) | 1      # hai bit cao: tích hai số đủ đúng số bit
        if n % E != 1 and _la_nguyen_to(n):
            return n


def sinh_khoa(bit=2048):
    """(n, d, p, q) của một khoá RSA mới, số mũ công khai E."""
    while True:
        p, q = _nguyen_to(bit // 2), _nguyen_to(bit // 2)
        if p != q and (p * q).bit_length() == bit:
            return p * q, pow(E, -1, (p - 1) * (q - 1)), p, q


# ---------- DER ----------
def _dai(n):
    if n < 0x80:
        return bytes([n])
    b = n.to_bytes((n.bit_length() + 7) // 8, 'big')
    return bytes([0x80 | len(b)]) + b


def _tlv(the, v):
    return bytes([the]) + _dai(len(v)) + v


def _so(i):
    return _tlv(0x02, i.to_bytes(i.bit_length() // 8 + 1, 'big'))     # luôn đủ một bit dấu


def _day(*xs):
    return _tlv(0x30, b''.join(xs))


def _oid(s):
    ps = [int(x) for x in s.split('.')]
    ra = bytes([40 * ps[0] + ps[1]])
    for p in ps[2:]:
        nhom = [p & 0x7f]
        p >>= 7
        while p:
            nhom.append(0x80 | (p & 0x7f))
            p >>= 7
        ra += bytes(reversed(nhom))
    return _tlv(0x06, ra)


def _gio(t):
    return _tlv(0x17, t.strftime('%y%m%d%H%M%SZ').encode()) if t.year < 2050 else _tlv(0x18, t.strftime('%Y%m%d%H%M%SZ').encode())


_KY = _day(_oid('1.2.840.113549.1.1.11'), b'\x05\x00')           # sha256WithRSAEncryption
_RSA = _day(_oid('1.2.840.113549.1.1.1'), b'\x05\x00')
_DIGEST = bytes.fromhex('3031300d060960864801650304020105000420')


def _ky(du_lieu, n, d):
    k = (n.bit_length() + 7) // 8
    t = _DIGEST + hashlib.sha256(du_lieu).digest()
    em = b'\x00\x01' + b'\xff' * (k - len(t) - 3) + b'\x00' + t
    return pow(int.from_bytes(em, 'big'), d, n).to_bytes(k, 'big')


def _pem(nhan, der):
    b = base64.b64encode(der).decode()
    return '-----BEGIN %s-----\n%s\n-----END %s-----\n' % (nhan, '\n'.join(b[i:i + 64] for i in range(0, len(b), 64)), nhan)


def tao(ten='kenh-ban', nam=20, bit=2048, now=None):
    """Khoá và chứng chỉ tự ký mới: trả (khoá PEM, chứng chỉ PEM, mã băm SHA-256 hex của chứng chỉ)."""
    n, d, p, q = sinh_khoa(bit)
    now = now or datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
    ten_der = _day(_tlv(0x31, _day(_oid('2.5.4.3'), _tlv(0x0c, ten.encode('utf-8')))))
    tbs = _day(_tlv(0xa0, _so(2)), _so(secrets.randbits(63) | 1), _KY, ten_der,
               _day(_gio(now - datetime.timedelta(days=1)), _gio(now + datetime.timedelta(days=365 * nam))), ten_der,
               _day(_RSA, _tlv(0x03, b'\x00' + _day(_so(n), _so(E)))))
    cc = _day(tbs, _KY, _tlv(0x03, b'\x00' + _ky(tbs, n, d)))
    khoa = _day(_so(0), _so(n), _so(E), _so(d), _so(p), _so(q), _so(d % (p - 1)), _so(d % (q - 1)), _so(pow(q, -1, p)))
    return _pem('RSA PRIVATE KEY', khoa), _pem('CERTIFICATE', cc), ma_bam(cc)


def ma_bam(der):
    """Mã băm để ghim: SHA-256 hex của bản DER."""
    return hashlib.sha256(der).hexdigest()


def der(pem):
    """Bản DER của một chứng chỉ PEM."""
    than = pem.split('-----BEGIN CERTIFICATE-----', 1)[1].split('-----END CERTIFICATE-----', 1)[0]
    return base64.b64decode(''.join(than.split()))
