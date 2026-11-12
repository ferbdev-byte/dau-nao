# -*- coding: utf-8 -*-
"""Bộ chuyển: danh mục kỹ năng trên đĩa, và chép một kỹ năng sang phần chung.

Một kỹ năng là một thư mục có file SKILL.md: lời dặn soạn sẵn cho một loại việc, kèm mẫu và tài liệu.
Kỹ năng riêng của một người nằm trong `<thư mục của người đó>\\_ky-nang\\<tên>`; người đó tự đặt vào và đồng bộ đưa về.
Kỹ năng chung nằm trong `Chung\\Claude\\ky-nang\\<tên>`; chỉ chủ mới đưa một kỹ năng sang đây, bằng một lần bấm trên trang.
Kỹ năng là chữ, không phải mã: file chạy được không bao giờ được chép sang phần chung.
"""
import os
import re
import shutil

TEN = '_ky-nang'
TEN_HOP_LE = re.compile(r'[a-z0-9][a-z0-9\-]{0,39}$')
CHU = ('.md', '.txt', '.csv')
CHAY = ('.py', '.pyw', '.ps1', '.bat', '.cmd', '.exe', '.com', '.scr', '.msi', '.dll', '.js', '.vbs', '.wsf', '.sh', '.jar', '.lnk', '.hta')
TOI_DA_FILE, TOI_DA_BYTE = 40, 1500000


def _dau(text):
    """Tên và mô tả trong phần đầu của SKILL.md, kể cả mô tả viết thành khối nhiều dòng của YAML (`description: >`).

    Viết hỏng thì trả về rỗng chứ không vỡ.
    """
    meta, dong = {}, text.replace('\r\n', '\n').split('\n')
    if not dong or dong[0].strip() != '---':
        return meta
    i = 1
    while i < len(dong) and i < 80 and dong[i].strip() != '---':
        ln = dong[i]
        i += 1
        k, s, v = ln.partition(':')
        if not s or ln[:1] in (' ', '\t'):
            continue
        v = v.strip()
        if v[:1] in ('>', '|') and len(v) <= 2:   # khối nhiều dòng: gom các dòng thụt vào ngay bên dưới
            khoi = []
            while i < len(dong) and dong[i].strip() != '---' and (dong[i][:1] in (' ', '\t') or not dong[i].strip()):
                khoi.append(dong[i].strip())
                i += 1
            v = ' '.join(x for x in khoi if x)
        if k.strip().lower() in ('name', 'description'):
            meta[k.strip().lower()] = ' '.join(v.strip('"\'').split())
    return meta


def _duyet(goc):
    """Các file của một kỹ năng: (đường dẫn tương đối, kích thước, thời gian sửa). Không đi sâu quá ba tầng, không theo lối tắt."""
    ra = []
    for root, dirs, files in os.walk(goc):
        rel = os.path.relpath(root, goc)
        sau = 0 if rel == '.' else rel.count(os.sep) + 1
        dirs[:] = [] if sau >= 3 else sorted(d for d in dirs if not d.startswith('.') and not os.path.islink(os.path.join(root, d)))[:20]
        for f in sorted(files):
            p = os.path.join(root, f)
            if f.startswith('.') or os.path.islink(p):
                continue
            try:
                st = os.stat(p)
            except OSError:
                continue
            ra.append((f if rel == '.' else os.path.join(rel, f), st.st_size, st.st_mtime))
            if len(ra) >= 200:
                return ra
    return ra


def doc(goc):
    """Danh mục kỹ năng trong thư mục goc, xếp theo tên. Chỉ đọc phần đầu của SKILL.md; các file khác chỉ đếm."""
    ra = []
    try:
        ten_ds = sorted(os.listdir(goc))
    except OSError:
        return ra
    for ten in ten_ds:
        p = os.path.join(goc, ten, 'SKILL.md')
        if not TEN_HOP_LE.match(ten) or os.path.islink(os.path.join(goc, ten)) or not os.path.isfile(p):
            continue
        try:
            with open(p, encoding='utf-8-sig', errors='replace') as f:
                meta = _dau(f.read(4000))
        except OSError:
            continue
        fs = _duyet(os.path.join(goc, ten))
        ra.append({'name': ten, 'desc': (meta.get('description') or '')[:240], 'files': len(fs), 'bytes': sum(s for _, s, _ in fs),
                   't': max([t for _, _, t in fs] or [0]), 'chay': sum(1 for r, _, _ in fs if r.lower().endswith(CHAY))})
        if len(ra) >= 50:
            break
    return ra


def chep(nguon, dich):
    """Chép phần chữ của một kỹ năng từ nguon sang dich; dich phải chưa có. Trả về (số file đã chép, số file bị bỏ lại).

    Chỉ file .md, .txt, .csv được chép. File chạy được, file lớn và file loại khác ở lại chỗ cũ.
    """
    if os.path.exists(dich):
        raise FileExistsError(dich)
    if not os.path.isfile(os.path.join(nguon, 'SKILL.md')):
        raise FileNotFoundError(nguon)
    chep_ds, bo, tong = [], 0, 0
    for rel, size, _ in _duyet(nguon):
        if rel.lower().endswith(CHU) and size <= 300000 and len(chep_ds) < TOI_DA_FILE and tong + size <= TOI_DA_BYTE:
            chep_ds.append(rel)
            tong += size
        else:
            bo += 1
    tam = dich + '.dang-chep'
    shutil.rmtree(tam, ignore_errors=True)
    try:
        for rel in chep_ds:
            d = os.path.join(tam, rel)
            os.makedirs(os.path.dirname(d), exist_ok=True)
            shutil.copyfile(os.path.join(nguon, rel), d)
        os.rename(tam, dich)   # hiện ra một lần, không có lúc nào kỹ năng chung nằm dở dang
    except Exception:
        shutil.rmtree(tam, ignore_errors=True)
        raise
    return len(chep_ds), bo
