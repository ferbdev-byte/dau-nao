# -*- coding: utf-8 -*-
"""Phòng ban là mô-đun.

Mỗi phòng ban của trung tâm là một lớp con của `Phong`. Nó tự biết năm việc:
hỏi thăm thế giới bên ngoài (`kiem`), nói trạng thái của mình bằng chữ (`the`),
nêu điều chủ cần để ý (`can_de_y`), nhận lệnh từ trang (`lenh`, `lam`), và tự làm việc đến giờ (`hen`).

Máy chủ không biết gì riêng về từng phòng ban: nó chạy một vòng lặp cho mỗi phòng, gom trạng thái vào `/api/state`,
gộp điều cần để ý, chuyển lệnh. Trang cũng vậy: nó dựng toà nhà, thẻ và nút từ đúng những gì máy chủ gửi.
Vì thế nối thêm một hệ thống mới (ngân hàng, website, kho hàng) là viết một file trong thư mục này và ghi tên vào `server.PHONG`,
không phải sửa bảy file như trước.

Quy ước:
- `kiem` là nơi duy nhất được đụng đĩa hay mạng. Mọi hàm khác là hàm thuần: cùng đầu vào thì cùng đầu ra, kiểm thử không cần dựng gì.
- Trạng thái `kiem` trả về phải là dữ liệu JSON và chỉ chứa thứ được phép lên trang. Bí mật không bao giờ nằm trong trạng thái.
- Phòng ban không tự ghi nhật ký, không tự gửi thông báo: nó trả về chữ, máy chủ làm phần còn lại.
- Ba toà có sẵn trên trang (Đồng Bộ `sync`, Sao Lưu `backup`, Báo Cáo `report`, `co_san = True`) cũng là phòng ban theo khuôn này:
  chạy trong cùng vòng lặp chung, thẻ lên trang dưới khoá `toa` của /api/state, trạng thái nằm thêm dưới khoá mã của nó.
  Khác các phòng khác ở chỗ trang vẽ chúng ở lô đất cố định của chúng, và chúng không nằm trong `server.PHONG`.
"""
import re

CAO, VUA, THAP = 'cao', 'vua', 'thap'
MA_HOP_LE = re.compile(r'[a-z][a-z0-9\-]{1,23}$')
MAU_HOP_LE = re.compile(r'#[0-9a-fA-F]{6}$')
ICON_HOP_LE = re.compile(r'[a-z_]{1,16}$')
# mã của những toà có sẵn trên trang: một phòng ban không được đội lốt chúng
DANH_RIENG = frozenset(('me', 'brain', 'sync', 'backup', 'report', 'vault', 'cloud', 'kho', 'sys'))
TOI_DA = 9          # cảnh 3D cũ có hai lô riêng (Kế toán, Tự Động) và tám lô trống (canh-3d.js, TRONG); B94 thêm phòng thứ chín
THU_MUC = 'thu-muc'  # kiểu lệnh nhận một thư mục file chữ người điều hành chọn trên trang (phần tử thứ tư của một lệnh trong `lenh`)


class Phong:
    ma = ''            # mã ngắn: chữ thường, số, gạch ngang; không trùng mã một toà có sẵn (DANH_RIENG)
    ten = ''           # tên hiện trên trang
    vai_tro = ''       # một câu: phòng này lo việc gì
    mau = '#8899aa'    # màu toà nhà và chấm trong nhật ký
    icon = ''          # biểu tượng trên trang: tên một biểu tượng có sẵn của trang (host-moi/ui.js, HM_IC); trống thì trang dùng chữ cái đầu
    noi = 'brain'      # cáp nối về đâu: 'brain' hoặc mã một toà có sẵn
    nhip = 300         # giây giữa hai lần hỏi thăm khi mọi thứ ổn
    co_san = False     # True: toà có sẵn trên trang (Đồng Bộ, Sao Lưu, Báo Cáo): đứng ở lô cố định, không nằm trong server.PHONG (xem may_chu/phong.co_san)

    def dau(self):
        """Trạng thái trước lượt hỏi thăm đầu tiên."""
        return {}

    def kiem(self, truoc, now):
        """Hỏi thăm thế giới thật. `truoc` là trạng thái lượt trước hoặc None. Trả về trạng thái mới."""
        return {}

    def nghi(self, tt):
        """Bao nhiêu giây nữa thì hỏi thăm lượt kế."""
        return self.nhip

    def su_kien(self, truoc, tt, now):
        """Các dòng nhật ký khi trạng thái vừa đổi."""
        return []

    def the(self, tt, now):
        """Thẻ trên trang: st là 'ready', 'wait' hoặc 'off'; pill là chữ trên con dấu (rỗng thì dùng chữ mặc định của st).
        Có thể kèm 'bang': {'ten', 'cot', 'dong'} cho một danh sách dài (xem _bang), hay một danh sách các bảng như vậy (B77)."""
        return {'st': 'off', 'off': True, 'pill': '', 'text': '', 'detail': ''}

    def can_de_y(self, tt, now):
        """Điều chủ cần để ý: danh sách dict có muc, ma, text, goi_y, và nếu bấm xử lý được thì lenh, nut."""
        return []

    def hom_nay(self, tt, now):
        """B106: việc chủ cần bấm hôm nay, cho màn Hôm nay: danh sách dict có nhom (khach, duyet, dang, loi, han), ma, text, nut, và một trong hai:
        man (tên màn app mở khi bấm) hay lenh (lệnh của phòng này, phải có trong lenh()). Chỉ số đếm và giờ: không chữ khách, không tên người.
        Việc xong thì phòng không trả nữa, màn tự bỏ."""
        return []

    def lenh(self, tt):
        """Các lệnh trang được gửi cho phòng này lúc này: danh sách (mã lệnh, chữ trên nút), hoặc (mã lệnh, chữ trên nút, câu hỏi) khi lệnh cần
        người điều hành gõ một giá trị (trang hỏi bằng câu đó rồi gửi kèm). Thêm phần tử thứ tư THU_MUC khi lệnh cần một thư mục file chữ
        (B76): trang cho chọn thư mục, đọc file .md .txt .csv rồi gửi qua cổng /api/skill. Lệnh chỉ lấy dữ liệu đặt tên đuôi _xem hay _anh:
        nhật ký không ghi lệnh đó (web.ghi_lenh)."""
        return []

    def lam(self, lenh, tt, gia_tri=''):
        """Làm một lệnh. Trả về {'msg': ...} hoặc {'error': ...}; kèm 'hoi_ngay': True nếu muốn được hỏi thăm lại ngay.
        `gia_tri` chỉ được truyền cho lệnh đã khai câu hỏi trong `lenh`; nó là chữ người gõ, phòng tự kiểm. Lệnh kiểu THU_MUC thì `gia_tri`
        là danh sách [{'path', 'text'}] trang gửi: dữ liệu từ ngoài, phòng tự kiểm từng đường dẫn và từng file."""
        return {'error': 'Phòng này không nhận lệnh đó.'}

    def bao_cao(self, tt):
        """Một dòng cho báo cáo sáng, hoặc rỗng."""
        return ''

    def hen(self, tt, now):
        """Việc đến giờ thì tự làm (sao lưu đêm, báo cáo sáng, nhắc việc): danh sách mã lệnh. Vòng lặp chung gọi `lam` cho từng lệnh,
        ngay sau lượt hỏi thăm. Lệnh hẹn giờ không cần khai trong `lenh`: trang không gửi được nó."""
        return []


def gio_chu(gio):
    """(22, 0) thành "22h", (7, 35) thành "7h35"."""
    return '%dh' % gio[0] if not gio[1] else '%dh%02d' % (gio[0], gio[1])


def luc_truoc(t, now):
    """Bao lâu trước, viết như trang vẫn viết: vừa xong, 5 phút trước, 3 giờ trước, 2 ngày trước."""
    s = now - t
    lam_tron = lambda x: int(x + 0.5)       # noqa: E731  (làm tròn như Math.round của trang)
    return 'vừa xong' if s < 90 else '%d phút trước' % lam_tron(s / 60) if s < 3600 else '%d giờ trước' % lam_tron(s / 3600) if s < 86400 \
        else '%d ngày trước' % lam_tron(s / 86400)


def mo_ta(p, tt, now, bao_loi=None):
    """Những gì trang cần để vẽ một phòng ban: phần cố định của nó cộng thẻ lúc này.

    Một phòng viết hỏng không được kéo sập cả trang: lỗi của nó thành một thẻ báo lỗi, các phòng khác vẫn hiện bình thường."""
    try:
        the = dict(Phong.the(p, tt, now), **(p.the(tt, now) or {}))
        lenh = [dict({'ma': str(x[0])[:24], 'nut': str(x[1])[:40]}, **({'hoi': str(x[2])[:160]} if len(x) > 2 and x[2] else {}),
                     **({'kieu': THU_MUC} if len(x) > 3 and x[3] == THU_MUC else {})) for x in p.lenh(tt)][:8]
        b = the.get('bang')         # B77: một bảng, hay danh sách bảng; bảng đầu dùng được lên khoá 'bang' như cũ, các bảng sau lên 'bang_them'
        bang = [x for x in map(_bang, b[:4] if isinstance(b, (list, tuple)) else [b]) if x]
    except Exception:
        if bao_loi:
            bao_loi()
        the, lenh, bang = {'st': 'off', 'off': False, 'pill': 'Lỗi', 'text': 'Phòng ban này đang gặp lỗi',
                           'detail': 'Mã của phòng ban này gặp lỗi khi soạn thẻ. Các phòng khác không bị ảnh hưởng. Chi tiết nằm trong nhật ký lỗi của máy chủ.'}, [], []
    return dict({'ma': p.ma, 'ten': str(p.ten)[:40], 'vai_tro': str(p.vai_tro)[:200], 'mau': p.mau if MAU_HOP_LE.match(str(p.mau)) else Phong.mau, 'icon': p.icon if ICON_HOP_LE.fullmatch(str(p.icon)) else '',
                 'noi': p.noi if MA_HOP_LE.match(str(p.noi)) else Phong.noi,
                 'st': the['st'] if the['st'] in ('ready', 'wait', 'off') else 'off', 'off': bool(the['off']),
                 'pill': str(the['pill'])[:24], 'text': str(the['text'])[:200], 'detail': str(the['detail'])[:900], 'lenh': lenh},
                **({'bang': bang[0]} if bang else {}), **({'bang_them': bang[1:]} if bang[1:] else {}))


def _bang(b):
    """Bảng một phòng muốn bày dưới thẻ (B76, khoá 'bang' của `the`, không bắt buộc): {'ten', 'cot': [tên cột], 'dong': [[ô chữ]]}, đã cắt cỡ.
    Dành cho danh sách dài hơn 900 ký tự của 'detail' (ví dụ các mục chờ duyệt). Sai dạng hay không có dòng nào thì None."""
    if not isinstance(b, dict) or not isinstance(b.get('cot'), (list, tuple)) or not isinstance(b.get('dong'), (list, tuple)):
        return None
    cot = [str(c)[:24] for c in b['cot'][:6]]
    dong = [[str(o)[:400] for o in list(r)[:len(cot)]] for r in b['dong'][:60] if isinstance(r, (list, tuple))]
    return {'ten': str(b.get('ten', ''))[:40], 'cot': cot, 'dong': dong} if cot and dong else None


def dieu_can_de_y(p, tt, now, bao_loi=None):
    """Điều cần để ý của một phòng, đã thành hình dạng mà mien.can_de_y dùng. Nút bấm thành lệnh gửi về đúng phòng đó."""
    ra = []
    try:
        ds = list(p.can_de_y(tt, now) or [])
    except Exception:
        if bao_loi:
            bao_loi()
        ds = [{'muc': THAP, 'ma': 'phong-loi-' + p.ma, 'text': 'Phòng %s đang gặp lỗi nên không báo được điều cần để ý.' % p.ten,
               'goi_y': 'Chi tiết nằm trong nhật ký lỗi của máy chủ. Các phòng khác không bị ảnh hưởng.'}]
    for w in ds:
        lenh = w.get('lenh')
        ra.append({'muc': w.get('muc') if w.get('muc') in (CAO, VUA, THAP) else THAP, 'ma': str(w.get('ma', p.ma))[:40], 'text': str(w.get('text', ''))[:400],
                   'goi_y': str(w.get('goi_y', ''))[:400], 'do': {'do': 'phong', 'ma': p.ma, 'lenh': str(lenh)[:24]} if lenh else None,
                   'nut': str(w.get('nut', ''))[:40] if lenh else '', 'ai': ''})
    return ra


NHOM_HOM_NAY = ('khach', 'duyet', 'dang', 'loi', 'han')
MAN_HOP_LE = re.compile(r'[a-z][a-z0-9-]{1,30}$')


def dieu_hom_nay(p, tt, now, bao_loi=None):
    """Việc hôm nay của một phòng, đã kiểm dạng: nhóm lạ, màn sai tên, lệnh phòng không khai thì bỏ; nút bấm thành lệnh gửi về đúng phòng đó."""
    try:
        ds = list(p.hom_nay(tt, now) or [])
        co = {x[0] for x in p.lenh(tt) or []}
    except Exception:
        if bao_loi:
            bao_loi()
        return []
    ra = []
    for w in ds:
        if not isinstance(w, dict) or w.get('nhom') not in NHOM_HOM_NAY or not w.get('text') or not w.get('nut'):
            continue
        man, lenh = str(w.get('man') or ''), str(w.get('lenh') or '')
        if lenh and lenh not in co or not lenh and not MAN_HOP_LE.match(man):
            continue
        ra.append({'nhom': w['nhom'], 'ma': str(w.get('ma', p.ma))[:40], 'text': str(w['text'])[:200], 'nut': str(w['nut'])[:40], 'phong': p.ten,
                   'luc': w['luc'] if isinstance(w.get('luc'), (int, float)) and w['luc'] > 0 else 0,     # lúc bắt đầu chờ: màn xếp việc chờ lâu lên trước
                   'man': '' if lenh else man, 'do': {'do': 'phong', 'ma': p.ma, 'lenh': lenh[:24]} if lenh else None})
    return ra


def hop_le(ds):
    """Danh sách phòng ban dùng được: có tên, mã hợp lệ, không trùng nhau, không trùng toà có sẵn, không quá số lô đất."""
    ra, co = [], set(DANH_RIENG)
    for p in ds:
        if isinstance(p, Phong) and p.ten and MA_HOP_LE.match(p.ma or '') and p.ma not in co and len(ra) < TOI_DA:
            co.add(p.ma)
            ra.append(p)
    return ra
