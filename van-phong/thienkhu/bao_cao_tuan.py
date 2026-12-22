"""B108: báo cáo tuần một trang cho chủ (luật thuần, không đụng đĩa hay mạng).

Lập lúc 7 giờ sáng thứ Hai cho tuần trước (0 giờ thứ Hai tuần trước tới 0 giờ thứ Hai này), từ số liệu máy chủ đã có:
nhật ký Reel, bình luận khách hỏi và form Nhận báo giá, bảng Search Console, bài nhóm đã duyệt, sitemap website.
Chỉ đếm và lấy tiêu đề; không lấy tên khách, số điện thoại hay nội dung tin nhắn.
"""
import time

from . import reels
from .seo import dau_tuan

GIO = 7                 # giờ lập báo cáo sáng thứ Hai
GIU = 12                # giữ 12 tuần gần nhất
TU_KHOA_TOI_DA = 6
TUAN = 7 * 86400
TUYEN_DUNG = ('tuyen-dung', '/careers')


def tuan_truoc(now):
    """(đầu, cuối) của tuần trước tuần chứa now."""
    cuoi = dau_tuan(now)
    return dau_tuan(cuoi - 1), cuoi


def den_gio(now, ds):
    """Tới giờ lập: từ 7 giờ thứ Hai, và chưa có báo cáo cho tuần trước. ds: các báo cáo đã lập, mới nhất trước."""
    t = time.localtime(now)
    return t.tm_wday == 0 and t.tm_hour >= GIO and not any(b.get('den') == dau_tuan(now) for b in ds or [])


def _so(x):
    """'12,3' hay '—' trong bảng Search Console thành số; không có thì None."""
    try:
        return float(str(x).replace(',', '.'))
    except ValueError:
        return None


def _bac(xu):
    """'Xuống 18,2 bậc' -> -18.2, 'Lên 3,0 bậc' -> 3.0, còn lại 0."""
    p = str(xu).split()
    if len(p) == 3 and p[0] in ('Lên', 'Xuống'):
        return (_so(p[1]) or 0) * (1 if p[0] == 'Lên' else -1)
    return 0


def _trong(luc, tu, den):
    return isinstance(luc, (int, float)) and tu <= luc < den


def lap(now, nk, bl, ky_ds, bang, nhom_bai, trang):
    """Một báo cáo tuần. nk: nhật ký Reel; bl: bình luận Facebook trong sổ; ky_ds: dòng Khách y tế; bang: bảng Search Console
    ({} khi chưa nối); nhom_bai: bài nhóm (None khi máy chủ không duyệt nhóm); trang: đường dẫn trong sitemap website."""
    tu, den = tuan_truoc(now)
    vid = [b for b in (nk or {}).get('bai') or [] if _trong(b.get('luc_dang'), tu, den)]
    co = [b for b in vid if reels.diem(b.get('so')) is not None]
    tot = max(co, key=lambda b: reels.diem(b['so']), default=None)
    tong = lambda k: sum(int((b.get('so') or {}).get(k) or 0) for b in co) if any(isinstance((b.get('so') or {}).get(k), int) for b in co) else None  # noqa: E731
    reel = {'so': len(vid), 'co_so': len(co), **{k: tong(k) for k in ('xem_3s', 'xem_het', 'tuong_tac', 'tin_moi')},
            'tot': {'tieu_de': str(tot.get('tieu_de') or '')[:120], 'kieu': reels.KIEU.get(tot.get('kieu'), ('',))[0],
                    'xem_3s': (tot.get('so') or {}).get('xem_3s'), 'tuong_tac': (tot.get('so') or {}).get('tuong_tac')} if tot else None}

    fb = [b for b in bl or [] if b.get('khach_hoi') and _trong(b.get('luc'), tu, den)]
    web = [c for c in ky_ds or [] if str(c.get('ma', '')).startswith('web-') and _trong(c.get('luc'), tu, den)]
    khach = {'fb': len(fb), 'web': len(web), 'hoi': len(fb) + len(web),
             'cho': sum(1 for b in fb if b.get('tt') == 'moi') + sum(1 for c in web if c.get('tt') == 'moi'),
             'bao_gia': sum(1 for c in ky_ds or [] if c.get('tt') == 'bao-gia' and _trong(c.get('luc_tt'), tu, den)),
             'chot': sum(1 for c in ky_ds or [] if c.get('tt') == 'ky' and _trong(c.get('luc_tt'), tu, den))}

    bang = bang or {}
    dong = lambda k: [{'tu_khoa': r[0], 'vt': _so(r[1]), 'vt28': _so(r[2]), 'xu': r[3], 'bac': _bac(r[3]), 'hien': int(_so(r[4]) or 0)}      # noqa: E731
                      for r in bang.get(k) or [] if isinstance(r, list) and len(r) >= 5]
    tk = dong('tu_khoa')        # B214: từ khoá chính; từ khoá phụ (phế liệu, chỉ theo dõi) ở mục riêng, không vào đề xuất
    chinh = sorted((x for x in tk if x['hien']), key=lambda x: -x['hien'])[:TU_KHOA_TOI_DA]

    nhom = None if nhom_bai is None else {k: sum(1 for b in nhom_bai if b.get('tt') == t and _trong(b.get('luc_lam'), tu, den))
                                          for k, t in (('duyet', 'da-duyet'), ('tu_choi', 'da-tu-choi'))}

    gsc_trang = {r[0]: r for r in bang.get('trang') or [] if isinstance(r, list) and len(r) >= 6}
    td = [{'duong': p, 'hien': int(_so(gsc_trang[p][4]) or 0) if p in gsc_trang else None, 'nhap': int(_so(gsc_trang[p][5]) or 0) if p in gsc_trang else None}
          for p in trang or [] if any(k in p for k in TUYEN_DUNG)]

    bc = {'tu': tu, 'den': den, 'luc': now, 'reel': reel, 'khach': khach, 'gsc': bool(bang), 'tu_khoa': chinh, 'tu_khoa_phu': dong('tu_khoa_phu'),
          'chua_len': sum(1 for x in tk if not x['hien']), 'tong_tu_khoa': len(tk), 'nhom': nhom, 'tuyen_dung': td}
    bc['de_xuat'] = de_xuat(bc, tk)
    return bc


def de_xuat(bc, tk):
    """Ba việc cho tuần tới, việc gấp trước. Mỗi việc nói rõ làm ở màn nào trong app."""
    r, k, ra = bc['reel'], bc['khach'], []
    if k['cho']:
        ra.append('%d khách hỏi tuần trước còn chờ trả lời. Mở màn Khách y tế và màn Truyền thông Facebook, trả lời trước tiên.' % k['cho'])
    if not r['so']:
        ra.append('Tuần trước page không có video Reel nào. Mở màn Truyền thông Facebook xem vì sao lượt video không chạy.')
    elif r['tot'] and r['tot']['kieu']:
        ra.append('Video tốt nhất tuần là "%s" (kiểu %s). Ghim video này lên đầu page để khách mới thấy trước.' % (r['tot']['tieu_de'][:60], r['tot']['kieu'].lower()))
    tut = min((x for x in tk if x['bac'] <= -3), key=lambda x: x['bac'], default=None)
    if tut:
        ra.append('Từ khoá "%s" tụt %s bậc trên Google. Mở màn Website & SEO, xem bài nào đang nhắm từ này để viết thêm.' % (tut['tu_khoa'], ('%.1f' % -tut['bac']).replace('.', ',')))
    if bc['gsc'] and bc['chua_len']:
        ra.append('%d trên %d cụm từ khoá chưa có lượt hiển thị nào trên Google. Mở màn Website & SEO để xem cụm nào chưa có bài.' % (bc['chua_len'], bc['tong_tu_khoa']))
    if not bc['gsc']:
        ra.append('Chưa có số liệu Google. Nối Search Console ở màn Website & SEO để báo cáo tuần có thứ hạng từ khoá.')
    td = bc['tuyen_dung']
    if not td:
        ra.append('Website chưa có bài tuyển dụng. Cần người thì nhờ máy chủ viết bài nháp ở màn Website & SEO.')
    elif all(x['nhap'] in (None, 0) for x in td):
        ra.append('Bài tuyển dụng trên website chưa có lượt nhấp từ Google. Chia sẻ link bài lên page công ty một lần.')
    if k['hoi'] and not k['chot']:
        ra.append('Tuần trước có %d khách hỏi mà chưa ghi khách nào Đã ký. Chốt được khách thì đổi trạng thái ở màn Khách y tế.' % k['hoi'])
    if bc['nhom'] is not None and not (bc['nhom']['duyet'] + bc['nhom']['tu_choi']):
        ra.append('Tuần trước không duyệt bài nào trong nhóm Facebook. Mở màn Nhóm Facebook xem có bài chờ không.')
    ra += ['Trả lời mọi bình luận trên page trong ngày. Khách hỏi giá mà chờ lâu sẽ gọi nơi khác.',
           'Xem thẻ Reel tuần này ở màn Truyền thông Facebook để biết kiểu video nào khách xem hết.']
    return list(dict.fromkeys(ra))[:3]


def them(ds, bc):
    """Thêm báo cáo mới vào đầu danh sách (thay báo cáo cùng tuần), giữ GIU tuần."""
    return [bc] + [b for b in ds or [] if isinstance(b, dict) and b.get('den') != bc['den']][:GIU - 1]
