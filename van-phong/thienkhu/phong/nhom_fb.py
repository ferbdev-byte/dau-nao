# -*- coding: utf-8 -*-
"""Duyệt bài chờ nhóm Facebook (B96), một phần của phòng Website & SEO (cạnh Truyền thông Facebook của B95).

- Meta đã bỏ Groups API (4/2024): máy chủ đọc bài chờ qua một Chrome riêng trên máy host (chrome_nhom), tài khoản quản trị viên do chủ tự đăng nhập.
- Mỗi 2 giờ từ 7h tới 21h một lượt: đọc bài chờ, chụp khung từng bài, tải ảnh, luật cứng rồi MỘT lượt Claude (chỉ công cụ Read, chỉ thư mục ảnh của
  bài đó) cho mỗi bài mới. Kết quả: duyệt, từ chối hay để người xem, lý do, độ chắc.
- Chế độ đề xuất (mặc định): chỉ hiện đề xuất; chủ bấm "Làm theo đề xuất" hay từng bài thì máy chủ mới bấm trên Facebook. Chế độ tự động: chủ bật được
  sau tuần đầu đúng từ 95%; máy chủ tự bấm bài độ chắc cao, bài không chắc để lại. Tối đa 30 cú bấm một lượt; lỗi lạ thì dừng, báo.
- Nút Tạm dừng dừng ngay, kể cả lượt đang chạy (dừng trước bài kế).
- Đăng nhập ngay trên màn Host (ô Đăng nhập Facebook, lệnh nh_dn_*): máy chủ chỉ chuyển cú bấm, chữ chủ gõ vào Chrome ẩn, không lưu, không ghi.
  Facebook đăng xuất hay bắt xác minh thì lịch dừng tới khi chủ đăng nhập xong.
- B104: video Reel đã lên page (3 ngày gần đây) được chia sẻ vào chính nhóm này, kèm một câu dẫn ngắn. Tối đa một lần mỗi ngày (kể cả lần hỏng),
  7h-21h, chỉ nhóm đã cài, không nhóm nào khác. Cùng khoá lượt với duyệt bài nên không chạy chồng. Nút Tạm dừng cũng dừng việc này.
  Chủ chốt 14/12/2026: video Reel chỉ đăng lên page. Việc chia sẻ mặc định TẮT (so['chia_se_bat']), chỉ chạy khi chủ bật công tắc trên màn Nhóm Facebook.
- B126 (luật chủ 18/12/2026: mọi bài đăng đều tự động): cùng Chrome, cùng tài khoản, tự đăng tin tuyển dụng vào các nhóm việc làm tài khoản đã tham gia
  (tên nhóm có chữ việc làm, tuyển dụng...) và các nhóm ghi thêm trong cấu hình. Luật đăng ở thienkhu/tuyen_dung.py. Nội dung chủ đặt trên máy host
  (doc_tuyen_dung). Bật sẵn; nút trên màn Nhóm Facebook tắt được. Cùng khoá lượt, Tạm dừng cũng dừng việc này.
Sổ: Nhat-ky\\nhom-fb.json; ảnh chụp từng bài trong Nhat-ky\\nhom-fb\\<mã bài>\\ (nhật ký bài đã xử lý)."""
import base64
import hashlib
import os
import re
import threading
import time

from .. import duyet_nhom as dn
from .. import ghi_an_toan as gat
from .. import tuyen_dung as td
from . import CAO, THAP, VUA

CHIA_SE_GIU = 60     # số lần chia sẻ giữ trong sổ
DN_HET = 600          # ô đăng nhập bỏ không 10 phút thì tự đóng, lịch đọc chạy lại
TT_CHU = {'cho': 'Đang chờ', 'da-duyet': 'Đã duyệt', 'da-tu-choi': 'Đã từ chối', 'het': 'Không còn chờ', 'loi': 'Bấm lỗi'}
ANH_TOI_DA = 4
TD_MO = ('a', 'b', 'c', 'd')
TD_CHU_TOI_DA, TD_ANH_TOI_DA = 5000, 8 * 1024 * 1024
TD_KQ = {'ok': 'Đã đăng', 'cho': 'Bỏ qua: còn bài chờ duyệt', 'thay': 'Bỏ qua: đã có bài 7 ngày qua', 'loi': 'Không đăng được', 'chan': 'Facebook chặn'}


def doc_tuyen_dung(thu_muc):
    """B126: nội dung tin tuyển dụng chủ đặt trên máy host: mo-a.txt tới mo-d.txt (câu mở A-D), than.txt (phần thân), một ảnh .png hay .jpg (poster).
    Trả {'mo': [(chữ cái, câu mở)], 'than', 'anh' (đường dẫn), 'thieu' (phần còn thiếu, rỗng khi đủ), 'thu_muc'}."""
    def doc(ten):
        try:
            with open(os.path.join(thu_muc, ten), encoding='utf-8-sig') as f:
                c = f.read(TD_CHU_TOI_DA + 1).strip()
        except (OSError, ValueError):
            return ''
        return c if len(c) <= TD_CHU_TOI_DA else ''
    mo = [(k.upper(), c) for k, c in ((k, doc('mo-%s.txt' % k)) for k in TD_MO) if c]
    than = doc('than.txt')
    try:
        anh = sorted(os.path.join(thu_muc, f) for f in os.listdir(thu_muc) if f.lower().endswith(('.png', '.jpg', '.jpeg')))
        anh = [p for p in anh if 0 < os.path.getsize(p) <= TD_ANH_TOI_DA]
    except OSError:
        anh = []
    thieu = [t for t, co in (('câu mở (mo-a.txt tới mo-d.txt)', mo), ('phần thân (than.txt)', than), ('ảnh poster (.png hay .jpg)', anh)) if not co]
    return {'mo': mo, 'than': than, 'anh': anh[0] if anh else '', 'thieu': ', '.join(thieu), 'thu_muc': thu_muc}


def cau_dan(reel):
    """Câu đăng vào nhóm: một câu dẫn ngắn, rồi link video. Không có biểu tượng cảm xúc: ô soạn của Facebook vẽ lại chúng, so chữ sẽ lệch."""
    ten = re.sub(r'[^\w\s,.:;!?()/%&+\-]', '', str(reel.get('tieu_de') or ''), flags=re.U).strip(' .')[:100]
    dau = 'Video mới trên page: %s%s Mời cả nhóm xem.' % (ten, '' if ten[-1:] in ('!', '?') else '.') if ten else 'Video mới trên page, mời cả nhóm xem.'
    return dau + '\n' + reel['link']


def nhom_id(gt):
    """Mã nhóm từ cấu hình: một dãy số, tên ngắn, hay link facebook.com/groups/<mã>. Sai dạng thì rỗng."""
    m = re.fullmatch(r'(?:https?://(?:www\.|web\.|m\.)?facebook\.com/groups/)?([A-Za-z0-9.\-_]{3,80})/?', str(gt or '').strip())
    return m.group(1) if m else ''


class DuyetNhom:
    def __init__(self, tep, thu_muc, nhom='', chrome=None, nghi=lambda loi, thu: ('', 'Chưa nối Claude.'), tai_anh=lambda url: None, goc='https://www.facebook.com',
                 trang=None, dang_nhap=None, reel=None, dang_nhom=None, tuyen_dung=None, nhom_viec=None, nhom_them=()):
        self.tep, self.thu_muc, self.nhom = tep, thu_muc, nhom_id(nhom)
        self.chrome, self.nghi_ai, self.tai_anh, self.goc = chrome, nghi, tai_anh, goc.rstrip('/')
        self.trang = trang          # hàm (chrome, url) -> TrangNhom; None thì dùng chrome_nhom.TrangNhom
        self._khoa, self._chay, self._dung = threading.Lock(), threading.Lock(), threading.Event()
        self.dang = ''              # việc lượt đang chạy, rỗng khi rảnh
        self.dang_nhap = dang_nhap  # hàm (chrome) -> DangNhap; None thì dùng chrome_nhom.DangNhap
        self.dn, self.dn_luc, self._dn_khoa = None, 0, threading.Lock()     # ô đăng nhập đang mở: giữ khoá lượt tới khi đóng
        self.reel = reel            # B104: hàm () -> video Reel đã lên page [{ma, link, tieu_de, luc_dang}]; None thì không chia sẻ
        self.dang_nhom = dang_nhom  # hàm (chrome, url) -> DangNhom; None thì dùng chrome_nhom.DangNhom
        self.tuyen_dung = tuyen_dung    # B126: hàm () -> doc_tuyen_dung(...); None thì không đăng tin tuyển dụng
        self.nhom_viec = nhom_viec      # B126: hàm (chrome, url) -> NhomViec; None thì dùng chrome_nhom.NhomViec
        self.nhom_them = [{'id': nhom_id(x), 'ten': nhom_id(x)} for x in (nhom_them or []) if nhom_id(x)]     # nhóm việc làm ghi thêm trong cấu hình

    # ---------- B126: tin tuyển dụng vào nhóm việc làm ----------
    @staticmethod
    def _td(so):
        if not isinstance(so.get('td'), dict):
            so['td'] = {}
        return so['td']

    def _td_ds(self, t):
        """Các nhóm được đăng: nhóm ghi thêm trong cấu hình, rồi nhóm việc làm đã tham gia. Không bao giờ có nhóm công ty đang duyệt."""
        ra, gap = [], {self.nhom}
        for g in self.nhom_them + [g for g in t.get('nhom') or [] if isinstance(g, dict) and td.la_nhom_viec(g.get('ten'))]:
            if g.get('id') and g['id'] not in gap:
                gap.add(g['id'])
                ra.append({'id': g['id'], 'ten': str(g.get('ten') or g['id'])[:150]})
        return ra

    def _td_tt(self, so, now):
        if not self.tuyen_dung:
            return {}
        t, nd = self._td(dict(so)), self.tuyen_dung()
        ds = self._td_ds(t)
        tim = now - (t.get('nhom_luc') or 0) > td.TIM_LAI
        ly = td.duoc_dang(t, now)
        cho = not t.get('tat') and not nd['thieu'] and not ly and (tim or bool(td.chon(ds, t, now)[0]))
        return {'bat': not t.get('tat'), 'cho': cho, 'thieu': nd['thieu'], 'thu_muc': nd['thu_muc'], 'so_mo': len(nd['mo']), 'so_nhom': len(ds),
                'hom_nay': td.da_dang_hom_nay(t, now), 'dung': t.get('dung_ly', '') if t.get('dung_ngay') == td.ngay(now) else '',
                'gan': [{k: x.get(k) for k in ('luc', 'ten', 'kq', 'ly', 'mo')} for x in (t.get('dang') or [])[:5]]}

    @property
    def url(self):
        return '%s/groups/%s/pending_posts' % (self.goc, self.nhom)

    @property
    def url_nhom(self):
        return '%s/groups/%s' % (self.goc, self.nhom)

    def _reel_cho(self, so, now):
        """Video kế cần chia sẻ vào nhóm, hay None: hôm nay đã thử (được hay hỏng) thì thôi; mỗi video chỉ thử một lần."""
        if not self.reel or not self.nhom or not so.get('chia_se_bat'):
            return None
        ngay = time.strftime('%Y-%m-%d', time.localtime(now))
        if any(time.strftime('%Y-%m-%d', time.localtime(x.get('luc') or 0)) == ngay for x in so.get('chia_se') or []):
            return None
        da = {x.get('ma') for x in so.get('chia_se') or []}
        try:
            ds = self.reel() or []
        except Exception:
            return None
        return next((x for x in ds if x.get('ma') not in da and re.match(r'https://www\.facebook\.com/(?:reel/|watch/\?v=)\d+$', str(x.get('link') or ''))), None)

    # ---------- sổ ----------
    def _doc(self):
        so = gat.doc_json(self.tep, mac_dinh={})[0]
        so = so if isinstance(so, dict) else {}
        so['bai'] = [b for b in so.get('bai') or [] if isinstance(b, dict) and dn.MA.match(str(b.get('ma', '')))]
        so['che_do'] = 'tu-dong' if so.get('che_do') == 'tu-dong' else 'de-xuat'
        for b in so['bai']:     # B218: bài hai bản y hệt ghi trước khi có cờ trung (chỉ có ly_cho) cũng để chủ bấm tay
            if not b.get('trung') and 'hai bài trùng' in str(b.get('ly_cho') or ''):
                b['trung'] = b['ly_cho']
        return so

    def _ghi(self, so):
        so['bai'] = sorted(so['bai'], key=lambda b: b.get('luc', 0), reverse=True)[:dn.GIU_BAI]
        gat.ghi_json(self.tep, so, bak=True, ma_hoa='utf-8', xuong_dong='\n', ensure_ascii=False)

    def _sua(self, ham, ghi=True):
        with self._khoa:
            so = self._doc()
            r = ham(so)
            if ghi:
                self._ghi(so)
            return r

    # ---------- khuôn phòng (phòng Website gọi) ----------
    def dau(self):
        return {'co': bool(self.nhom)}

    def kiem(self, truoc, now):
        if not self.nhom:
            return {'co': False}
        with self._dn_khoa:
            if self.dn and time.time() - self.dn_luc > DN_HET:
                self._dn_dong()
        so = self._sua(lambda so: so, ghi=False)
        dem = {k: sum(1 for b in so['bai'] if b.get('tt') == k) for k in TT_CHU}
        dung, tong = dn.do_dung(so['bai'])
        cs = (so.get('chia_se') or [{}])[0]
        return {'co': True, 'che_do': so['che_do'], 'tam_dung': bool(so.get('tam_dung')), 'lan_cuoi': so.get('lan_cuoi') or 0, 'loi': so.get('loi') or '',
                'dang_nhap': bool(so.get('dang_nhap')), 'dem': dem, 'dung': dung, 'tong': tong, 'dang': self.dang,
                'chia_se_bat': bool(so.get('chia_se_bat')), 'chia_se_cho': bool(self._reel_cho(so, now)), 'chia_se': {k: cs.get(k) for k in ('luc', 'kq', 'ly')} if cs else {},
                'td': self._td_tt(so, now)}

    def su_kien(self, truoc, tt, now):
        if not (tt or {}).get('co') or not (truoc or {}).get('co'):
            return []
        a, b = (truoc.get('dem') or {}), (tt.get('dem') or {})
        d, t = b.get('da-duyet', 0) - a.get('da-duyet', 0), b.get('da-tu-choi', 0) - a.get('da-tu-choi', 0)
        ra = ['Nhóm Facebook: đã duyệt %d bài, từ chối %d bài' % (max(d, 0), max(t, 0))] if d > 0 or t > 0 else []
        if tt.get('loi') and tt['loi'] != truoc.get('loi'):
            ra.append('Nhóm Facebook: ' + tt['loi'])
        c, c0 = tt.get('chia_se') or {}, truoc.get('chia_se') or {}
        if c.get('luc') and c.get('luc') != c0.get('luc'):
            ra.append('Nhóm Facebook: đã chia sẻ video mới vào nhóm' if c.get('kq') == 'ok' else 'Nhóm Facebook: chia sẻ video vào nhóm không được. ' + (c.get('ly') or ''))
        moc = max((x.get('luc') or 0 for x in (truoc.get('td') or {}).get('gan') or []), default=0)
        for x in reversed((tt.get('td') or {}).get('gan') or []):       # B126: mỗi lượt đăng, bỏ qua, chặn một dòng
            if (x.get('luc') or 0) > moc:
                ra.append('Tin tuyển dụng, nhóm %s: %s%s. %s' % (x.get('ten') or '', TD_KQ.get(x.get('kq'), x.get('kq')), ' (câu mở %s)' % x['mo'] if x.get('mo') else '',
                                                                    x.get('ly') or ''))
        return ra

    def the(self, tt, now):
        if not (tt or {}).get('co'):
            return None
        cho = (tt.get('dem') or {}).get('cho', 0)
        ct = 'Duyệt nhóm: %d bài chờ, chế độ %s%s.' % (cho, 'tự động' if tt.get('che_do') == 'tu-dong' else 'đề xuất', ', đang tạm dừng' if tt.get('tam_dung') else '')
        if tt.get('dang_nhap') or tt.get('loi'):
            return {'st': 'wait', 'pill': 'Nhóm cần xem', 'text': 'Duyệt nhóm Facebook: ' + ('cần đăng nhập lại' if tt.get('dang_nhap') else 'lượt trước dừng vì lỗi'), 'detail': ct}
        return {'st': 'wait' if cho else 'ready', 'pill': 'Bài nhóm chờ' if cho else '', 'text': '%d bài nhóm chờ duyệt' % cho, 'detail': ct}

    def can_de_y(self, tt, now):
        if not (tt or {}).get('co'):
            return []
        t = tt.get('td') or {}
        if t.get('dung'):
            return [{'muc': CAO, 'ma': 'nhom-fb-td-chan', 'text': 'Facebook chặn đăng tin tuyển dụng hôm nay. ' + t['dung'],
                     'goi_y': 'Máy chủ đã dừng đăng vào nhóm việc làm tới hết hôm nay, mai chạy lại. Anh mở Facebook xem thông báo của tài khoản.'}] + self._can_de_y(tt)
        if t.get('bat') and t.get('thieu'):
            return [{'muc': VUA, 'ma': 'nhom-fb-td-thieu', 'text': 'Chưa đăng được tin tuyển dụng: thiếu ' + t['thieu'],
                     'goi_y': 'Đặt các tệp còn thiếu vào thư mục %s. Máy chủ tự thấy, không cần khởi động lại.' % t.get('thu_muc', '')}] + self._can_de_y(tt)
        return self._can_de_y(tt)

    @staticmethod
    def _can_de_y(tt):
        if tt.get('dang_nhap'):
            return [{'muc': VUA, 'ma': 'nhom-fb-dang-nhap', 'text': 'Cần đăng nhập lại Facebook để duyệt nhóm',
                     'goi_y': 'Mở màn Nhóm Facebook, bấm Đăng nhập Facebook rồi đăng nhập ngay trên hình ở đó. Lịch đọc bài dừng tới khi đăng nhập xong.'}]
        if tt.get('loi'):
            return [{'muc': THAP, 'ma': 'nhom-fb-loi', 'text': 'Duyệt nhóm Facebook dừng: ' + tt['loi'], 'goi_y': 'Mở màn Nhóm Facebook xem nhật ký rồi chạy lại lượt.'}]
        return []

    def bao_cao(self, tt):
        if not (tt or {}).get('co'):
            return ''
        d = tt.get('dem') or {}
        return 'Nhóm Facebook: %d bài chờ, đã duyệt %d, đã từ chối %d.' % (d.get('cho', 0), d.get('da-duyet', 0), d.get('da-tu-choi', 0))

    def hen(self, tt, now):
        # Facebook đăng xuất hay bắt xác minh: dừng lịch, không thử lại liên tục, chờ chủ đăng nhập
        ranh = (tt or {}).get('co') and not tt.get('tam_dung') and not tt.get('dang_nhap') and not self.dang and not self.dn
        if ranh and (tt.get('td') or {}).get('cho'):          # B126: khung đăng chỉ 3 giờ mỗi sáng nên đi trước lượt duyệt
            return ['nh_td_hen']
        if ranh and dn.den_gio(now, tt.get('lan_cuoi')):
            return ['nh_luot_hen']
        return ['nh_chia_se_hen'] if ranh and tt.get('chia_se_cho') and dn.GIO_DAU <= time.localtime(now).tm_hour <= dn.GIO_CUOI else []

    def lenh(self, tt):
        if not (tt or {}).get('co'):
            return [('nh_xem', 'Xem duyệt nhóm')]
        dn_ = [('nh_dn_anh', 'Hình trang đăng nhập Facebook'), ('nh_dn_bam', 'Bấm vào trang đăng nhập', 'Vị trí x,y (0 tới 1)'),
               ('nh_dn_go', 'Gõ vào trang đăng nhập', 'Chữ'), ('nh_dn_phim', 'Phím cho trang đăng nhập', 'Enter, Backspace hay Tab'),
               ('nh_dn_dong', 'Đóng ô đăng nhập Facebook')] if self.dn else []
        return [('nh_xem', 'Xem duyệt nhóm'), ('nh_luot', 'Đọc bài chờ ngay'), ('nh_tam_dung', 'Tạm dừng / chạy lại duyệt nhóm'),
                ('nh_dang_nhap', 'Đăng nhập Facebook'), ('nh_lam_theo', 'Làm theo đề xuất'),
                ('nh_duyet', 'Duyệt một bài nhóm', 'Mã bài'), ('nh_tu_choi', 'Từ chối một bài nhóm', 'Mã bài'),
                ('nh_anh', 'Lấy ảnh bài nhóm', 'Mã bài'), ('nh_che_do', 'Đổi chế độ duyệt nhóm', 'de-xuat hay tu-dong'),
                ('nh_chia_se_bat', 'Bật / tắt chia sẻ video vào nhóm')] + ([('nh_td_bat', 'Bật / tắt tự đăng tin tuyển dụng vào nhóm việc làm')] if self.tuyen_dung else []) + dn_

    # ---------- lệnh ----------
    def lam(self, lenh, tt, gia_tri=''):
        gt = str(gia_tri or '').strip()
        if lenh == 'nh_xem':
            return {'msg': 'Đã lấy dữ liệu duyệt nhóm.', 'nhom': self.xem()}
        if not self.nhom:
            return {'error': 'Chưa đặt nhóm cần duyệt trong cau-hinh.json (facebook_nhom_duyet).'}
        if lenh == 'nh_anh':
            return self._anh(gt)
        if lenh == 'nh_dang_nhap':
            return self._dn_mo()
        if lenh.startswith('nh_dn_'):
            return self._dn(lenh, gt if lenh != 'nh_dn_go' else str(gia_tri or ''))     # chữ gõ giữ nguyên dấu cách
        if lenh == 'nh_tam_dung':
            dung = self._sua(lambda so: so.__setitem__('tam_dung', not so.get('tam_dung')) or so['tam_dung'])
            if dung:
                self._dung.set()
            return {'msg': 'Đã tạm dừng duyệt nhóm. Lượt đang chạy dừng trước bài kế.' if dung else 'Duyệt nhóm chạy lại theo lịch 7h-21h.', 'hoi_ngay': True}
        if lenh == 'nh_che_do':
            return self._che_do(gt)
        if lenh == 'nh_chia_se_bat':
            bat = self._sua(lambda so: so.__setitem__('chia_se_bat', not so.get('chia_se_bat')) or so['chia_se_bat'])
            return {'msg': 'Đã bật chia sẻ video vào nhóm: mỗi ngày tối đa một video, kèm câu dẫn ngắn.' if bat
                    else 'Đã tắt chia sẻ video vào nhóm. Video Reel chỉ đăng lên page.', 'hoi_ngay': True}
        if lenh == 'nh_td_bat' and self.tuyen_dung:
            tat = self._sua(lambda so: self._td(so).__setitem__('tat', not self._td(so).get('tat')) or self._td(so)['tat'])
            return {'msg': 'Đã tắt tự đăng tin tuyển dụng vào nhóm việc làm.' if tat
                    else 'Đã bật tự đăng tin tuyển dụng: tối đa %d nhóm mỗi ngày, từ 7 giờ 30 tới 10 giờ 30.' % td.TOI_DA_NGAY, 'hoi_ngay': True}
        if self._sua(lambda so: bool(so.get('tam_dung')), ghi=False):
            return {'error': 'Duyệt nhóm đang tạm dừng. Bấm chạy lại trước.'}
        if lenh == 'nh_td_hen' and self.tuyen_dung:     # lệnh hẹn của vòng phòng, không có trong lenh(): trang không gửi được
            return self._chay_nen('tuyen_dung', None)
        if lenh in ('nh_luot', 'nh_luot_hen'):
            return self._chay_nen('doc', None)
        if lenh == 'nh_chia_se_hen':            # lệnh hẹn của vòng phòng, không có trong lenh(): trang không gửi được
            x = self._sua(lambda so: self._reel_cho(so, time.time()), ghi=False)
            return self._chay_nen('chia_se', x) if x else {'error': 'Không có video nào cần chia sẻ vào nhóm hôm nay.'}
        if lenh == 'nh_lam_theo':
            ds = self._sua(lambda so: [(b['ma'], b['de_xuat']) for b in so['bai'] if b.get('tt') == 'cho' and b.get('de_xuat') in (dn.DUYET, dn.TU_CHOI)], ghi=False)
            if not ds:
                return {'error': 'Không có đề xuất duyệt hay từ chối nào đang chờ.'}
            return self._chay_nen('lam', ds[:dn.TOI_DA_THAO_TAC])
        if lenh in ('nh_duyet', 'nh_tu_choi'):
            if not dn.MA.match(gt):
                return {'error': 'Mã bài không đúng.'}
            b = self._sua(lambda so: next((x for x in so['bai'] if x['ma'] == gt), None), ghi=False)
            if not b or b.get('tt') not in ('cho', 'loi'):          # bài bấm lỗi lần trước: chủ bấm lại được
                return {'error': 'Bài này không còn chờ.'}
            return self._chay_nen('lam', [(gt, dn.DUYET if lenh == 'nh_duyet' else dn.TU_CHOI)])
        return {'error': 'Phần duyệt nhóm không nhận lệnh đó.'}

    def ds(self):
        """Bài trong sổ (cho Hộp thư khách, B107): bản chép."""
        return self._sua(lambda so: [dict(b) for b in so['bai']], ghi=False)

    @property
    def link_nhom(self):
        return '%s/groups/%s' % (self.goc, self.nhom) if self.nhom else ''

    def _che_do(self, gt):
        if gt not in ('de-xuat', 'tu-dong'):
            return {'error': 'Chế độ là de-xuat hay tu-dong.'}

        def doi(so):
            if gt == 'tu-dong':
                ok, ly = dn.bat_tu_dong_duoc(so, time.time())
                if not ok:
                    return {'error': 'Chưa bật được tự động. ' + ly}
            so['che_do'] = gt
            return {'msg': ('Đã bật tự động: máy chủ tự bấm bài độ chắc từ %d%%, bài không chắc để anh xem.' % dn.NGUONG_TU_DONG) if gt == 'tu-dong'
                    else 'Đã về chế độ đề xuất: máy chủ chỉ đề xuất, anh bấm mới làm.', 'hoi_ngay': True}
        return self._sua(doi)

    def _anh(self, ma):
        if not dn.MA.match(ma):
            return {'error': 'Mã bài không đúng.'}
        try:
            with open(os.path.join(self.thu_muc, ma, 'khung.jpg'), 'rb') as f:
                return {'msg': 'Đã lấy ảnh.', 'anh': 'data:image/jpeg;base64,' + base64.b64encode(f.read()).decode()}
        except OSError:
            return {'error': 'Bài này không có ảnh chụp.'}

    def xem(self):
        so = self._sua(lambda so: so, ghi=False)
        dung, tong = dn.do_dung(so['bai'])
        ok, ly = dn.bat_tu_dong_duoc(so, time.time())
        giu = ('ma', 'tac_gia', 'loai', 'chu', 'gio', 'so_anh', 'de_xuat', 'ly_do', 'do_chac', 'nguon', 'luc', 'tt', 'ai_lam', 'chu_chon', 'luc_lam', 'loi', 'co_anh', 'ly_cho')
        return {'co': bool(self.nhom), 'url': self.url if self.nhom else '', 'che_do': so['che_do'], 'tam_dung': bool(so.get('tam_dung')), 'loi': so.get('loi') or '',
                'dang_nhap': bool(so.get('dang_nhap')), 'dn': bool(self.dn), 'tai_khoan': '' if so.get('dang_nhap') else dn.ten_that(so.get('tai_khoan')), 'lan_cuoi': so.get('lan_cuoi') or 0, 'dang': self.dang, 'dung': dung, 'tong': tong,
                'tu_dong_duoc': ok, 'tu_dong_ly': ly, 'nguong': dn.NGUONG_TU_DONG, 'toi_da': dn.TOI_DA_THAO_TAC, 'chia_se': (so.get('chia_se') or [])[:10],
                'chia_se_bat': bool(so.get('chia_se_bat')),
                'td': dict(self._td_tt(so, time.time()), dang=[{k: x.get(k) for k in ('luc', 'ten', 'kq', 'ly', 'mo')} for x in (self._td(so).get('dang') or [])[:30]],
                           nhom=[g['ten'] for g in self._td_ds(self._td(so))], toi_da=td.TOI_DA_NGAY) if self.tuyen_dung else None,
                'bai': [{k: b.get(k) for k in giu} for b in so['bai'][:80]]}

    # ---------- ô đăng nhập Facebook (chủ bấm, gõ trên hình; máy chủ chỉ chuyển tiếp) ----------
    def _dn_mo(self):
        from .. import chrome_nhom as cn
        if not self.chrome:
            return {'error': 'Máy chủ chưa có Chrome để duyệt nhóm.'}
        with self._dn_khoa:
            if self.dn:
                self.dn_luc = time.time()
                return {'msg': 'Ô đăng nhập Facebook đang mở.', 'khong_ghi': True}
            if not self._chay.acquire(blocking=False):
                return {'error': 'Duyệt nhóm đang chạy một lượt, chờ lượt đó xong rồi đăng nhập.'}
            try:
                d = (self.dang_nhap or (lambda c: cn.DangNhap(c, self.goc)))(self.chrome())
                k = d.mo()
            except (cn.LoiChrome, OSError, ValueError) as e:
                self._chay.release()
                return {'error': str(e)[:200] if isinstance(e, cn.LoiChrome) else 'Không nối được Chrome riêng. Bấm Đăng nhập Facebook lại.'}
            except BaseException:
                self._chay.release()
                raise
            self.dn, self.dn_luc = d, time.time()
            if k == 'xong':                         # Chrome đã có phiên Facebook: không cần ô, chỉ đọc tên
                try:
                    return self._dn_xong(d)
                except (cn.LoiChrome, OSError, ValueError):
                    self._dn_dong()
                    return {'error': 'Chrome có phiên Facebook nhưng máy chủ chưa đọc được tên tài khoản. Bấm Đăng nhập lại Facebook để thử lại.', 'hoi_ngay': True}
        return {'msg': 'Đã mở trang đăng nhập Facebook. Bấm và gõ ngay trên hình.', 'hoi_ngay': True}

    def _dn_xong(self, d):
        """Thẻ đã vào Facebook (có c_user): đọc tên thật, đóng ô. Chỉ ghi đã đăng nhập khi có tên. Gọi khi đang giữ _dn_khoa."""
        try:
            ten = d.ten()
        finally:
            self._dn_dong()
        if not ten:
            return {'error': 'Facebook đã vào nhưng máy chủ chưa đọc được tên tài khoản. Bấm Đăng nhập lại Facebook để thử lại.', 'xong': True, 'hoi_ngay': True}
        self._sua(lambda so: so.update(dang_nhap=False, loi='', tai_khoan=ten))
        return {'msg': 'Đã đăng nhập Facebook: %s. Lịch đọc bài chạy lại.' % ten, 'xong': True, 'hoi_ngay': True}

    def _dn_dong(self):
        """Gọi khi đang giữ _dn_khoa."""
        d, self.dn = self.dn, None
        if d:
            try:
                d.c.dong()
            finally:
                self._chay.release()

    def _dn(self, lenh, gt):
        """Một thao tác của chủ trên ô đăng nhập. Chữ gõ không lưu, không ghi: trả lời mang khong_ghi để nhật ký bỏ qua."""
        from .. import chrome_nhom as cn
        im = {'khong_ghi': True}
        with self._dn_khoa:
            d = self.dn
            if not d:
                return dict(im, error='Ô đăng nhập đã đóng. Bấm Đăng nhập Facebook để mở lại.')
            self.dn_luc = time.time()
            if lenh == 'nh_dn_dong':
                self._dn_dong()
                return {'msg': 'Đã đóng ô đăng nhập Facebook.', 'hoi_ngay': True}
            anh = None
            try:
                if lenh == 'nh_dn_anh':
                    k, anh = d.anh()
                elif lenh == 'nh_dn_bam':
                    m = re.fullmatch(r'(0(?:\.\d{1,4})?|1(?:\.0{1,4})?),(0(?:\.\d{1,4})?|1(?:\.0{1,4})?)', gt)
                    if not m:
                        return dict(im, error='Vị trí bấm không đúng.')
                    k = d.bam(float(m.group(1)), float(m.group(2)))
                elif lenh == 'nh_dn_go':
                    if not gt or len(gt) > 200:
                        return dict(im, error='Chữ gõ rỗng hay dài quá.')
                    k = d.go(gt)
                elif lenh == 'nh_dn_phim' and gt in cn.PHIM:
                    k = d.phim(gt)
                else:
                    return dict(im, error='Ô đăng nhập không nhận thao tác đó.')
                if k == 'xong':                     # có cookie c_user; còn phải đọc được tên thật mới báo đã đăng nhập
                    return self._dn_xong(d)
            except cn.LoiChrome as e:
                return dict(im, error=str(e)[:200])
            except (OSError, ValueError):          # Chrome đóng hay treo: báo gọn, chủ bấm Đóng rồi mở lại
                return dict(im, error='Mất kết nối với Chrome. Bấm Đóng rồi bấm Đăng nhập Facebook lại.')
        return dict(im, msg='Đã chuyển.', **({'anh': 'data:image/jpeg;base64,' + base64.b64encode(anh).decode()} if anh else {}))

    def kiem_phien(self):
        """B127: phiên Facebook của Chrome nhóm còn đăng nhập không. Chỉ mở trang chủ Facebook và xét tên cookie (xet_trang), không đọc gì khác.
        Trả 'xong', 'dang-nhap' (đăng xuất, trang đăng nhập, checkpoint), 'ngoai', 'ban' (lượt nhóm hay ô đăng nhập đang giữ Chrome) hay 'loi:<chữ>'."""
        from .. import chrome_nhom as cn
        if not self.nhom or not self.chrome:
            return 'loi:Máy chủ chưa có Chrome nhóm.'
        if not self._chay.acquire(blocking=False):
            return 'ban'
        c = None
        try:
            c = self.chrome()
            c.mo(self.goc + '/')
            c.den(self.goc + '/')
            return cn.xet_trang(c, self.goc)[0]
        except cn.LoiChrome as e:
            return 'loi:' + str(e)[:150]
        except (OSError, ValueError) as e:              # như _dn_mo: Chrome chết giữa chừng, DevTools trả chữ hỏng
            return 'loi:Chrome lỗi (%s).' % type(e).__name__
        finally:
            if c:
                c.dong()
            self._chay.release()

    # ---------- lượt chạy nền ----------
    def _chay_nen(self, viec, ds):
        if not self.chrome:
            return {'error': 'Máy chủ chưa có Chrome để duyệt nhóm.'}
        if not self._chay.acquire(blocking=False):
            return {'error': 'Ô đăng nhập Facebook đang mở: đăng nhập xong hay đóng ô đó rồi chạy lượt.' if self.dn else 'Duyệt nhóm đang chạy một lượt, chờ lượt đó xong.'}
        self._dung.clear()
        self.dang = viec

        def chay():
            try:
                self.luot(viec, ds)
            finally:
                self.dang = ''
                self._chay.release()
        threading.Thread(target=chay, name='duyet-nhom', daemon=True).start()
        return {'msg': {'doc': 'Đang đọc bài chờ trong nhóm, mất vài phút.', 'chia_se': 'Đang chia sẻ video mới vào nhóm.', 'tuyen_dung': 'Đang đăng tin tuyển dụng vào nhóm việc làm.',
                        'lam': 'Đang làm %d bài trên Facebook.' % len(ds or [])}[viec], 'hoi_ngay': True}

    def luot(self, viec, ds=None):
        """Một lượt (chạy trong luồng nền): mở Chrome, vào trang chờ, đọc và chấm bài mới (viec 'doc'), bấm (viec 'lam', hay bài tự động)."""
        from .. import chrome_nhom as cn
        if viec == 'chia_se':
            return self._chia_se(ds)
        if viec == 'tuyen_dung':
            return self._tuyen_dung()
        now = time.time()
        c = self.chrome()
        loi, dang_nhap = '', False
        try:
            c.mo(self.url)
            t = (self.trang or cn.TrangNhom)(c, self.url)
            if t.vao() == 'dang-nhap':
                dang_nhap = True
                return
            ai = 'chu'
            if viec == 'doc':
                self._cham(t, now)
                ai = 'tu-dong'
                ds = self._sua(lambda so: [(b['ma'], b['de_xuat']) for b in so['bai'] if so['che_do'] == 'tu-dong' and dn.tu_lam(b)], ghi=False)
                # tự quyết (chủ 23/12/2026): bài để lại cho chủ xem cũng ghi lý do vào sổ
                self._sua(lambda so: [b.__setitem__('ly_cho', dn.ly_cho(b)) for b in so['bai'] if so['che_do'] == 'tu-dong' and b.get('tt') == 'cho'])
            self._lam(t, (ds or [])[:dn.TOI_DA_THAO_TAC], ai)
        except cn.LoiChrome as e:
            loi = str(e)[:200]
        except Exception:
            loi = 'Lỗi lạ khi điều khiển Chrome, máy chủ dừng lượt này.'
            raise
        finally:
            c.dong()

            def xong(so):
                so['loi'], so['dang_nhap'] = loi, dang_nhap
                if viec == 'doc':
                    so['lan_cuoi'] = now
            self._sua(xong)

    def _chia_se(self, reel):
        """Một lần chia sẻ video vào nhóm (luồng nền, đang giữ khoá lượt). Ghi kết quả vào sổ trước khi xong; gặp trang đăng nhập thì không tính lần."""
        from .. import chrome_nhom as cn
        now, kq, ly, dang_nhap = time.time(), 'loi', '', False
        c = self.chrome()
        try:
            c.mo(self.url_nhom)
            t = (self.dang_nhom or cn.DangNhom)(c, self.url_nhom)
            if t.vao() == 'dang-nhap':
                dang_nhap = True
            else:
                kq = 'ok' if t.dang(cau_dan(reel)) == 'xong' else 'loi'
        except cn.LoiChrome as e:
            ly = str(e)[:200]
        except Exception:
            ly = 'Lỗi lạ khi điều khiển Chrome, máy chủ dừng lần chia sẻ này.'
            raise
        finally:
            c.dong()

            def xong(so):
                if dang_nhap:
                    so['dang_nhap'] = True
                    return
                so['chia_se'] = ([{'ma': reel['ma'], 'luc': now, 'kq': kq, 'ly': ly, 'link': reel['link'], 'tieu_de': reel.get('tieu_de', '')}]
                                 + (so.get('chia_se') or []))[:CHIA_SE_GIU]
            self._sua(xong)

    def _tuyen_dung(self):
        """B126: một lượt (luồng nền, đang giữ khoá lượt): đọc lại danh sách nhóm đã tham gia mỗi ngày, rồi xem tối đa XEM_MOI_LUOT nhóm tới khi
        đăng được một bài. Gặp trang đăng nhập thì dừng, ghi cần đăng nhập lại."""
        from .. import chrome_nhom as cn
        nd = self.tuyen_dung()
        if nd['thieu']:
            return
        lam = self.nhom_viec or cn.NhomViec
        c, dang_nhap = self.chrome(), False
        try:
            c.mo(self.goc + '/groups/joins/')
            if time.time() - (self._sua(lambda so: self._td(so).get('nhom_luc') or 0, ghi=False)) > td.TIM_LAI:
                ds = lam(c, self.goc).ds_nhom(self.goc)
                if ds is None:
                    dang_nhap = True
                    return
                viec = [{'id': nhom_id(g.get('id')), 'ten': str(g.get('ten') or '')[:150]} for g in ds if td.la_nhom_viec(g.get('ten')) and nhom_id(g.get('id'))]
                self._sua(lambda so: self._td(so).update(nhom=[g for g in viec if g['id'] != self.nhom][:50], nhom_luc=time.time()))
            for _ in range(td.XEM_MOI_LUOT):
                if self._dung.is_set():
                    return
                g = self._sua(lambda so: td.chon(self._td_ds(self._td(so)), self._td(so), time.time())[0], ghi=False)
                if not g:
                    return
                kq = self._td_mot(lam(c, '%s/groups/%s' % (self.goc, g['id'])), g, nd)
                if kq == 'dang-nhap':
                    dang_nhap = True
                if kq not in ('cho', 'thay'):           # đã đăng, lỗi hay bị chặn: lượt sau (cách ít nhất 15 phút) mới xem nhóm kế
                    return
                c.ngu(5, 12)
        except (cn.LoiChrome, OSError, ValueError) as e:
            ly = str(e)[:200] if isinstance(e, cn.LoiChrome) else 'Mất kết nối với Chrome, máy chủ dừng lượt này.'
            self._sua(lambda so: td.ghi(self._td(so), luc=time.time(), nhom='', ten='', kq='loi', ly=ly, mo=''))
        finally:
            c.dong()
            if dang_nhap:
                self._sua(lambda so: so.update(dang_nhap=True))

    def _td_mot(self, t, g, nd):
        """Một nhóm: còn bài chờ duyệt thì bỏ qua hôm nay; có bài trong 7 ngày (cả bài người khác đăng tay) thì không đăng trùng; không thì đăng
        câu mở kế tiếp, phần thân và ảnh. Trả 'ok', 'cho', 'thay', 'loi', 'chan' hay 'dang-nhap'; mỗi kết quả (trừ dang-nhap) một dòng sổ."""
        from .. import chrome_nhom as cn

        def ghi(kq, ly, mo='', **them):
            self._sua(lambda so: td.ghi(self._td(so), luc=time.time(), nhom=g['id'], ten=g.get('ten') or g['id'], kq=kq, ly=ly[:240], mo=mo, **them))
            return kq
        try:
            cho = t.bai_toi('my_pending_content')
            if cho is None:
                return 'dang-nhap'
            if cho:
                return ghi('cho', 'Tài khoản còn %d bài đang chờ duyệt trong nhóm này, hôm nay bỏ qua nhóm.' % len(cho))
            da = t.bai_toi('my_posted_content')
            if da is None:
                return 'dang-nhap'
            now = time.time()
            gan = [x for x in da if td.gan_day(x.get('gio'), now)]
            if gan:
                return ghi('thay', 'Tài khoản đã có bài trong nhóm này 7 ngày qua (%s), không đăng trùng.' % (gan[0].get('gio') or 'không rõ giờ đăng'),
                           hom_nay=any(td.hom_nay_gio(x.get('gio'), now) for x in gan))
            if t.vao() == 'dang-nhap':
                return 'dang-nhap'
            i = self._sua(lambda so: td.mo_ke(self._td(so), len(nd['mo'])), ghi=False)
            t.dang(td.bai(nd['mo'][i][1], nd['than']), anh=nd['anh'])
            self._sua(lambda so: self._td(so).update(mo_cuoi=i))
            return ghi('ok', 'Đã đăng tin tuyển dụng kèm ảnh poster.', nd['mo'][i][0])
        except cn.ChanFB as e:
            ly = str(e)[:200]
            self._sua(lambda so: self._td(so).update(dung_ngay=td.ngay(time.time()), dung_ly=ly))
            return ghi('chan', ly + ' Máy chủ dừng đăng tin tuyển dụng tới hết hôm nay.')
        except cn.LoiChrome as e:
            return ghi('loi', str(e))

    def _cham(self, t, now):
        """Đọc bài chờ, chấm bài mới. Bài cũ không còn trên trang thì ghi 'không còn chờ' (người khác đã xử lý trên Facebook)."""
        the = t.doc()
        thay, hong = set(), False
        for x in the:
            if self._dung.is_set():
                return
            ma = dn.ma_bai(x.get('tac_gia'), x.get('chu'), x.get('anh'))
            thay.add(ma)
            cu_b = self._sua(lambda so: next((dict(b) for b in so['bai'] if b['ma'] == ma), None), ghi=False) or {}
            tt = cu_b.get('tt')
            if tt == 'het':         # lượt trước đọc sót nên ghi nhầm không còn chờ: bài còn trên trang thì chờ lại, không chấm lại
                self._sua(lambda so: [b.__setitem__('tt', 'cho') for b in so['bai'] if b['ma'] == ma and b.get('tt') == 'het'])
            # B218: Claude chấm hỏng lượt trước (hết hạn mức...): còn chờ thì chấm lại, mỗi lượt một lần; lượt này Claude đã hỏng thì thôi
            if tt and not (tt == 'cho' and cu_b.get('nguon') == 'loi' and not hong):
                continue
            thu = os.path.join(self.thu_muc, ma)
            os.makedirs(thu, exist_ok=True)
            ten, bam = [], []
            k = t.chup(x)
            if k:
                gat.ghi_de(os.path.join(thu, 'khung.jpg'), k)
                ten.append('khung.jpg')
            for i, u in enumerate((x.get('anh') or [])[:ANH_TOI_DA]):
                b = self.tai_anh(u)
                if b:
                    gat.ghi_de(os.path.join(thu, 'anh%d.jpg' % (i + 1)), b)
                    ten.append('anh%d.jpg' % (i + 1))
                    bam.append(hashlib.sha1(b).hexdigest())
            bai = {'ma': ma, 'tac_gia': str(x.get('tac_gia') or '')[:120], 'loai': x.get('loai') if x.get('loai') in ('ca-nhan', 'trang') else 'khong-ro',
                   'chu': str(x.get('chu') or '')[:3000], 'gio': str(x.get('gio') or '')[:40], 'so_anh': int(x.get('so_anh') or 0), 'bam_anh': bam,
                   'luc': cu_b.get('luc') or now, 'tt': 'cho', 'co_anh': bool(k), 'ai_lam': '', 'chu_chon': ''}
            if cu_b.get('trung'):
                bai['trung'] = cu_b['trung']        # chấm lại vẫn giữ: bài y hệt để chủ bấm tay
            cu = [b for b in self._sua(lambda so: so['bai'], ghi=False) if b['ma'] != ma]      # chấm lại: không so bài với chính nó
            kq = dn.luat(bai, cu, now)
            bai['nguon'] = 'luat' if kq else 'ai'
            if not kq:
                tuan = sum(1 for b in cu if dn.chuan(b.get('tac_gia')) == dn.chuan(bai['tac_gia']) and now - b.get('luc', 0) < 7 * 86400)
                chu, loi = self.nghi_ai(dn.loi_dan(bai, ten, tuan), thu)
                kq = dn.doc_ket_qua(chu) if not loi else None
                if not kq:
                    bai['nguon'], hong = 'loi', True
                    kq = (dn.XEM, 'Claude chưa chấm được bài này%s.' % (': ' + loi[:120] if loi else ''), 0)
            bai['de_xuat'], bai['ly_do'], bai['do_chac'] = kq
            self._sua(lambda so: so.__setitem__('bai', [b for b in so['bai'] if b['ma'] != ma] + [bai]) or so.setdefault('bat_dau', now))
            t.c.ngu(3, 8)

        def het(so):
            for b in so['bai']:
                if b.get('tt') == 'cho' and b['ma'] not in thay:
                    b['tt'], b['luc_lam'] = 'het', now
        if len(the) < dn.TOI_DA_DOC:           # danh sách bị cắt ở mức tối đa thì không biết bài nào đã hết
            self._sua(het)

    def _lam(self, t, ds, ai):
        """Bấm Duyệt/Từ chối cho từng bài (ma, quyết). Lỗi lạ: ghi bài đó lỗi rồi ném tiếp để dừng cả lượt."""
        from .. import chrome_nhom as cn
        for ma, quyet in ds:
            if self._dung.is_set():
                return
            b = self._sua(lambda so: next((dict(x) for x in so['bai'] if x['ma'] == ma), None), ghi=False)
            if not b or b.get('tt') not in (('cho', 'loi') if ai == 'chu' else ('cho',)):
                continue
            tu = ai == 'tu-dong'
            if tu and not (dn.tu_lam(b) and b.get('de_xuat') == quyet):     # tự động: chỉ bài độ chắc từ ngưỡng, đúng đề xuất
                continue
            try:
                kq = t.bam(b['tac_gia'], b['chu'], quyet, can_ten=tu)
            except cn.LoiChrome as e:
                if tu and isinstance(e, cn.TrungKhung):     # hai bài y hệt: không bấm, chủ bấm tay (cờ trung: các lượt sau cũng không tự bấm); tự quyết vẫn chạy bài kế
                    self._sua(lambda so: [b.update(trung=str(e)[:200] + ' Để anh bấm tay.', ly_cho=str(e)[:200] + ' Để anh bấm tay.') for b in so['bai'] if b['ma'] == ma])
                    continue
                if tu and isinstance(e, cn.ConCho):         # B218: không tắt tự quyết, ghi bài đó rồi chạy bài kế
                    self._sua(lambda so: self._con_cho(so, ma, quyet, str(e)[:200]))
                    continue
                self._sua(lambda so: self._ket(so, ma, 'loi', ai, quyet, str(e)[:200]))
                if tu:                                                       # tự động gặp chuyện lạ: về chế độ đề xuất, chờ chủ xem
                    self._sua(lambda so: so.__setitem__('che_do', 'de-xuat'))
                    raise cn.LoiChrome(str(e) + ' Máy chủ đã tắt tự động, về chế độ đề xuất.')
                raise
            self._sua(lambda so: self._ket(so, ma, 'het' if kq == 'mat' else 'da-duyet' if quyet == dn.DUYET else 'da-tu-choi', ai, quyet, ''))
            t.c.ngu(5, 12)

    @staticmethod
    def _ket(so, ma, tt, ai, quyet, loi):
        for b in so['bai']:
            if b['ma'] == ma:
                b.update(tt=tt, ai_lam=ai, luc_lam=time.time(), loi=loi)
                if ai == 'chu' and tt in ('da-duyet', 'da-tu-choi'):
                    b['chu_chon'] = quyet           # đúng sai của đề xuất chỉ tính theo lựa chọn của chủ

    @classmethod
    def _con_cho(cls, so, ma, quyet, loi):
        """B218, tự động: bấm xong trang vẫn còn bài khớp. Sổ có bài khác còn chờ cùng tác giả, cùng 40 chữ đầu: bài khớp đó là bài sinh đôi, bài vừa
        bấm coi như xong, bài sinh đôi để chủ bấm tay. Không có thì không chắc: ghi bài lỗi (chủ xem), không tắt tự quyết."""
        b = next((x for x in so['bai'] if x['ma'] == ma), None)
        k = lambda x: (dn.chuan(x.get('tac_gia')), dn.dau40(x.get('chu')))     # noqa: E731
        doi = [x for x in so['bai'] if b and x['ma'] != ma and x.get('tt') == 'cho' and k(x) == k(b)]
        if not doi:
            return cls._ket(so, ma, 'loi', 'tu-dong', quyet, loi + ' Tự quyết vẫn chạy bài kế.')
        cls._ket(so, ma, 'da-duyet' if quyet == dn.DUYET else 'da-tu-choi', 'tu-dong', quyet, '')
        for x in doi:
            x['trung'] = x['ly_cho'] = 'Bài y hệt bài vừa %s (cùng người đăng, cùng chữ đầu). Để anh bấm tay.' % dn.CHU_QUYET[quyet].lower()
