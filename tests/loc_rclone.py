# -*- coding: utf-8 -*-
"""Bộ so luật lọc rclone cho kiểm thử: biết tệp nào được chép mà không cần rclone.

Mã kiểm thử, không phải mã sản phẩm: máy chủ vẫn để rclone tự lọc. Theo đúng cách máy chủ gọi rclone, `copy ... --ignore-case
--filter-from <tệp>` (thienkhu/phong/thu_kho.py, ThuKho._chay_luot), với ngữ nghĩa:
1. luật xét theo thứ tự, luật đầu tiên khớp thì quyết ('+' chép, '-' bỏ); không luật nào khớp thì chép;
2. mẫu bắt đầu bằng '/' khớp từ gốc kho tới hết đường dẫn; không có '/' đầu thì khớp một đuôi bắt đầu ngay sau một '/' hay từ đầu;
3. '**' khớp mọi chuỗi kể cả '/'; '*' khớp chuỗi không có '/'; '?' khớp một ký tự không phải '/'; '[...]' là lớp ký tự; '{a,b}' là
   một trong các lựa chọn; '\\x' là đúng ký tự x (khớp cách thu_kho.thoat() thoát \\ * ? [ ] { }).
   Chưa hỗ trợ, ném ValueError thay vì kết luận khác rclone (review vòng 1, N4): lớp ký tự phủ định '[!...]', '[^...]' (rclone coi là phủ
   định và không khớp '/'), và '\\' đứng trước chữ cái hay chữ số (rclone chép thẳng vào biểu thức chính quy, ví dụ '\\d' là một chữ số).
   Bộ luật của dự án không dùng các mẫu này: mọi tên đi qua thoat(), chỉ thoát \\ * ? [ ] { };
4. không phân biệt hoa thường, kể cả chữ có dấu;
5. mẫu kết thúc bằng '/' (luật thư mục) thì ném ValueError('không hỗ trợ luật thư mục'): dự án không dùng loại luật này, ném lỗi để kiểm
   thử không âm thầm kết luận sai.
Mô hình theo từng tệp (không tỉa thư mục như rclone): đủ cho bộ luật của dự án vì luật thư mục đã bị chặn.
Hợp đồng: specs/001-ocr-nho-sao-luu/contracts/loc-rclone.md. Chỉ thư viện chuẩn. Tên tệp không bắt đầu bằng test_ nên bộ chạy không gom.
"""
import functools
import os
import re

LOI_THU_MUC = 'không hỗ trợ luật thư mục'
LOI_PHU_DINH = 'không hỗ trợ lớp ký tự phủ định'
LOI_THOAT_CHU = 'không hỗ trợ "\\" trước chữ cái hay chữ số'


def _thoat(mau, k):
    """Ký tự đứng sau '\\' ở vị trí k: chỉ nhận ký tự không phải chữ cái hay chữ số ASCII (rclone hiểu '\\d', '\\w'... theo biểu thức chính quy)."""
    if k >= len(mau):
        raise ValueError('mẫu kết thúc bằng "\\": %r' % mau)
    if mau[k].isascii() and mau[k].isalnum():
        raise ValueError('%s: %r' % (LOI_THOAT_CHU, mau))
    return re.escape(mau[k])


def luat_tu_ds(ds):
    """Danh sách chuỗi kiểu thu_kho.luat() trả ('+ mẫu', '- mẫu') thành [('+' hay '-', mẫu)] theo thứ tự. Đọc như rclone đọc từng dòng của
    --filter-from: bỏ khoảng trắng hai đầu, bỏ dòng rỗng và dòng chú thích ('#', ';'). Dòng sai dạng, dòng '!' hay mẫu không dịch được thì
    ném ValueError, để kiểm thử không chạy tiếp trên một bộ luật hiểu sai."""
    ra = []
    for x in ds:
        dong = str(x).strip()
        if not dong or dong[0] in '#;':
            continue
        if dong == '!':
            raise ValueError('không hỗ trợ luật "!" (xoá các luật trước)')
        if dong[:2] not in ('+ ', '- '):
            raise ValueError('luật sai dạng: %r' % dong)
        dau, mau = dong[0], dong[2:]
        _bien(mau)
        ra.append((dau, mau))
    return ra


def doc_tep_loc(p):
    """Đọc tệp --filter-from mà ThuKho._viet_loc ghi: [('+' hay '-', mẫu)] theo thứ tự. Dòng rỗng bỏ qua."""
    with open(p, encoding='utf-8-sig') as f:
        return luat_tu_ds(f.read().splitlines())


@functools.lru_cache(maxsize=None)
def _bien(mau):
    """Mẫu rclone thành biểu thức chính quy đã dịch, như rclone dịch glob của luật lọc (đường dẫn, có neo, không phân biệt hoa thường)."""
    if mau.endswith('/'):
        raise ValueError(LOI_THU_MUC)
    if mau.startswith('/'):
        mau, rx = mau[1:], ['^']
    else:
        rx = ['(?:^|/)']
    i, n, ngoac = 0, len(mau), False
    while i < n:
        c = mau[i]
        if c == '\\':
            rx.append(_thoat(mau, i + 1))
            i += 2
            continue
        if c == '*':
            j = i
            while j < n and mau[j] == '*':
                j += 1
            if j - i > 2:
                raise ValueError('quá nhiều dấu * liền nhau: %r' % mau)
            rx.append('.*' if j - i == 2 else '[^/]*')
            i = j
            continue
        if c == '?':
            rx.append('[^/]')
        elif c == '[':
            j, lop = i + 1, []
            if j < n and mau[j] in '!^':
                raise ValueError('%s "[%s...]": %r' % (LOI_PHU_DINH, mau[j], mau))
            while j < n and mau[j] != ']':
                if mau[j] == '\\':
                    if j + 1 >= n:
                        raise ValueError('lớp ký tự sai: %r' % mau)
                    lop.append(_thoat(mau, j + 1))
                    j += 2
                    continue
                if mau[j] == '[':
                    raise ValueError('không hỗ trợ "[" lồng trong lớp ký tự: %r' % mau)
                lop.append(mau[j] if mau[j] == '-' else re.escape(mau[j]))
                j += 1
            if j >= n or not lop:
                raise ValueError('lớp ký tự sai: %r' % mau)
            rx.append('[' + ''.join(lop) + ']')
            i = j
        elif c == ']':
            raise ValueError('thừa "]": %r' % mau)
        elif c == '{':
            if ngoac:
                raise ValueError('không hỗ trợ "{" lồng: %r' % mau)
            ngoac = True
            rx.append('(?:')
        elif c == '}':
            if not ngoac:
                raise ValueError('thừa "}": %r' % mau)
            ngoac = False
            rx.append(')')
        elif c == ',' and ngoac:
            rx.append('|')
        else:
            rx.append(re.escape(c))
        i += 1
    if ngoac:
        raise ValueError('thiếu "}": %r' % mau)
    rx.append('$')
    return re.compile(''.join(rx), re.IGNORECASE)


def duoc_chep(luat, duong):
    """True nếu rclone sẽ chép tệp `duong` (tính từ gốc kho, viết bằng '/') theo bộ luật `luat` ([('+' hay '-', mẫu)])."""
    if not duong or duong.startswith('/') or '\\' in duong:
        raise ValueError('đường dẫn phải tính từ gốc kho và viết bằng "/": %r' % duong)
    for dau, mau in luat:
        if dau not in ('+', '-'):
            raise ValueError('luật sai dạng: %r' % ((dau, mau),))
        if _bien(mau).search(duong):
            return dau == '+'
    return True


def tep_duoc_chep(kho, luat):
    """Tập đường dẫn (tính từ gốc kho, viết bằng '/') của mọi tệp thường trong kho mà rclone sẽ chép theo bộ luật `luat`.
    Không theo lối tắt: bỏ qua liên kết tượng trưng và junction, cả tệp lẫn thư mục (rclone mặc định không theo chúng)."""
    for _dau, mau in luat:
        _bien(mau)
    ra = set()

    def di(thu_muc, phan):
        with os.scandir(thu_muc) as it:
            ds = sorted(it, key=lambda e: e.name)
        for e in ds:
            if e.is_symlink() or (hasattr(e, 'is_junction') and e.is_junction()):
                continue
            p = phan + [e.name]
            if e.is_dir(follow_symlinks=False):
                di(e.path, p)
            elif e.is_file(follow_symlinks=False):
                duong = '/'.join(p)
                if duoc_chep(luat, duong):
                    ra.add(duong)
    di(kho, [])
    return ra
