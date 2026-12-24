# -*- coding: utf-8 -*-
"""Kỹ Năng (B46, B47 phần máy chủ): thư viện quy tắc và kỹ năng của công ty, hàng chờ duyệt, và Claude trên máy chủ làm việc định kỳ.

Claude trên máy chủ chạy bằng tài khoản đã đăng nhập trên máy chủ, phiên không có công cụ nào (máy chủ tự đọc bản Drive chỉ đọc rồi đưa chữ vào),
và chỉ ĐỀ XUẤT: phân loại và tên chuẩn cho tài liệu Drive mới, kiểm hợp đồng theo mẫu điều khoản (quy tắc quy-tac/cong-ty/dieu-khoan-hop-dong),
tóm tắt cuối ngày, gom phản hồi "Chưa đúng" của các bàn thành đề xuất sửa quy tắc hay kỹ năng (mỗi tuần), đánh giá kỹ năng một bàn gửi lên.
Người điều hành Duyệt hay Bỏ trên thẻ (gõ mã đề xuất). Có trần lượt mỗi ngày (tran_claude_host) và nhật ký từng lượt. Không tự áp dụng gì.
B77: vai của một bàn = vai người điều hành gõ tay (vai-ban.json, luôn thắng) hợp vai tự động theo sơ đồ người (hàm vai_tu tiêm vào), trừ vai
đã loại bằng "-vai". Tính lại mỗi lần gọi vai_cua, nên bàn mới ghép hay sơ đồ vừa đổi có hiệu lực ngay ở lượt bàn hỏi kế tiếp.
B79: mỗi ngày một lượt 'tu-tao': với từng người (các bàn cùng người gộp một), đọc việc trợ lý đã làm xong 30 ngày (hàm viec_cua tiêm vào, chỉ hộp
thư), đo hiệu quả kỹ năng đang dùng thử, rồi soạn tối đa một kỹ năng mới mỗi người cho loại việc lặp lại (luật ở thoi_quen). Bản nháp qua quét và
lọc trùng B78; đề xuất chỉ về đúng người (sổ Nhat-ky/tu-tao-ky-nang.json, kênh ky_nang_ds), trang này chỉ có số đếm. Không bao giờ tự bật.
"""
import datetime
import os
import time

from . import Phong, THAP, THU_MUC, VUA, luc_truoc
from .. import de_xuat as dx, drive_nhac, kho_ky_nang as kkn, ky_nang_khoi_dau as kd, mien, thoi_quen as tq

TEN_DAT = 'quy-tac/cong-ty/dat-ten'                       # quy tắc đặt tên (nếu công ty soạn): đưa vào lời dặn phân loại
MAU_HD = 'quy-tac/cong-ty/dieu-khoan-hop-dong'            # mẫu điều khoản hợp đồng (B40): chưa có thì không kiểm hợp đồng
NHIP_PHAN_LOAI = 1800                                     # giây giữa hai lượt phân loại tài liệu Drive mới
TUAN = 7 * 86400
MOI_LUOT_TL, MOI_LUOT_HD = 15, 3                          # tài liệu mỗi lượt phân loại, hợp đồng mỗi lượt kiểm
GIU_LUOT = 3                                              # phân loại chừa lại chừng ấy lượt mỗi ngày cho tóm tắt, vòng học, đánh giá
TU_TAO, SOAN_MOI_LUOT = 'tu-tao-ky-nang.json', 3        # B79: sổ đề xuất tự soạn; số bản nháp mỗi lượt ngày (mỗi người tối đa một)
HE_THONG = 'he-thong-ky-nang.json'                      # B81: tên các kỹ năng hệ thống đã soạn vào kho (sếp bỏ rồi thì không soạn lại)


class KyNang(Phong):
    ma, ten, mau, noi, nhip = 'ky-nang', 'Kỹ Năng', '#7a5cc4', 'brain', 300
    vai_tro = 'Phòng Kỹ Năng: thư viện quy tắc và kỹ năng của công ty; trợ lý máy chủ đọc Drive và đề xuất, người điều hành duyệt'

    def __init__(self, goc, nhat_ky, cho_xoa, nghi=lambda loi: ('', 'Chưa nối Claude.'), co_claude=lambda: False, drive_moi=lambda sau, n, chu=True: ([], sau),
                 loai_ds=(), ban_ds=lambda: [], tran=lambda: 40, gio_tom_tat=(17, 30), vai_tu=lambda ban, vai_co: None, nguong=lambda: kkn.GIONG_NGUONG,
                 viec_cua=lambda ban, sau: [], nhom=lambda ban: {ban}, tu_tao=lambda: True, n_tu_tao=lambda: tq.N_MIN, cho=lambda: 0):
        self.goc, self.nk, self.cho_xoa = goc, nhat_ky, cho_xoa
        self.goi_ai, self.co_claude, self.drive_moi, self.loai_ds, self.ban_ds, self.tran, self.gio = nghi, co_claude, drive_moi, tuple(loai_ds), ban_ds, tran, gio_tom_tat
        self.vai_tu = vai_tu        # B77: (bàn, các vai đang có kỹ năng) -> (tên người, {vai: vì sao}) theo sơ đồ người; None khi tự gán đang tắt
        self._ep = False
        self.nguong = nguong       # B78: ngưỡng giống (kn_giong_nguong): mục giống từ mức này với kỹ năng đang có thì không nhận
        # B79: việc đã xong của một bàn từ lúc nào; các bàn cùng người; công tắc cả công ty (ky_nang_tu_tao); số việc cùng kiểu (kn_tu_tao_n)
        self.viec_cua, self.nhom, self.tu_tao, self.n_tu_tao = viec_cua, nhom, tu_tao, n_tu_tao
        self.cho = cho              # B85: giây còn phải chờ vì Claude trên máy chủ đang hỏng liền (giãn 15 rồi 60 phút); 0 là gọi được

    def _p(self, ten):
        return os.path.join(self.nk, ten)

    def vai_cua(self, ban, tt_kho, tay=None):
        """B77: vai của một bàn lúc này: {'nguoi', 'bat' (tự gán đang bật), 'tu': {vai tự động: vì sao}, 'tay': vai gõ tay, 'loai': vai tự động
        người điều hành đã loại, 'vai': danh sách bàn được nhận (gõ tay trước)}. tay: kết quả kkn.doc_vai_tay đã đọc sẵn."""
        gan, loai = tay or kkn.doc_vai_tay(self.goc)
        r = self.vai_tu(ban, kkn.vai_phat(tt_kho))
        nguoi, tu = r or ('', {})
        tu = {v: ly for v, ly in sorted(tu.items()) if v not in loai.get(ban, [])}
        return {'nguoi': nguoi, 'bat': r is not None, 'tu': tu, 'tay': gan.get(ban, []), 'loai': loai.get(ban, []), 'vai': list(dict.fromkeys(gan.get(ban, []) + list(tu)))}

    # ---------- hỏi thăm ----------
    def dau(self):
        return {'cho': [], 'so_cho': 0, 'kho': {}, 'moc': {}, 'luot': 0, 'tran': 0, 'ph_cho': 0, 'claude': False, 'mau_hd': False, 'tram': 0, 'ten_chuan': [], 'checked': 0,
                'vai_ban': [], 'vai_doi': [], 'vai_phat': [], 'tu_tao': {}}

    def kiem(self, truoc, now):
        tt = kkn.tinh_trang(self.goc)
        # mục đặt tay hay bị sửa tay trong thư mục kho: thôi phát (kkn), và vào hàng chờ để người điều hành xem và duyệt lại
        lech = {k: v for k, v in tt.items() if v['tinh'] in ('moi', 'lech')}
        if lech:
            def dat(h):
                for k, v in lech.items():
                    tep, la = kkn.doc_muc(self.goc, k)
                    ghi_chu = []
                    if v['tinh'] == 'lech':     # bản đã duyệt không còn trên đĩa để so: nêu bản và mã băm đã duyệt, kèm chữ của bản trên đĩa
                        ghi_chu.append('Khác bản %s đã duyệt (mã băm %s).' % (v.get('phien_ban'), v.get('sha', '')[:12]))
                    if la:
                        ghi_chu.append('File không phải chữ, duyệt thì bị dời vào Cho-xoa: ' + ', '.join(la[:5]))
                    dx.them(h, 'dat-tay', '%s %s trong thư mục kho' % ('Mục mới đặt tay' if v['tinh'] == 'moi' else 'Mục bị sửa tay', k),
                            '\n'.join(ghi_chu + dx.khac('', tep.get('SKILL.md', ''), 40)), now,
                            dau='tay:%s:%s' % (k, v['sha_dia']), khoa=k, tep=tep, sha=v['sha_dia'], quet=kkn.quet(tep))
            dx.sua_hang(self._p(dx.HANG), dat)
        h = dx.doc_hang(self._p(dx.HANG))
        ph = dx.doc_phan_hoi(self._p(dx.PHAN_HOI))
        hs = dx._doc(self._p(dx.HO_SO), {'v': 1, 'ban': {}}).get('ban') or {}
        ngay = datetime.date.fromtimestamp(now).isoformat()
        cho = dx.cho_duyet(h)
        # B77: bàn nào giữ vai nào, bàn đã báo đang giữ mấy kỹ năng trong số được nhận, và vai tự động của bàn nào vừa đổi (so với sổ mốc)
        tay, vb = kkn.doc_vai_tay(self.goc), []
        for ban in list(self.ban_ds())[:60]:
            v, d = self.vai_cua(ban, tt, tay), hs.get(ban) if isinstance(hs.get(ban), dict) else {}
            kn = kkn.ky_nang_cua(tt, v['vai'])
            vb.append(dict(v, ban=ban, so=len(kn), giu=sum(1 for k in kn if k in (d.get('dang_dung') or {})), luc=int(d.get('dung_luc') or 0)))
        cu = h['moc'].get('vai_tu') if isinstance(h['moc'].get('vai_tu'), dict) else {}
        # bàn vắng khỏi danh sách (máy chủ vừa lên, chưa quét xong) giữ nguyên dòng trong sổ: không coi là đổi
        doi = [(r['ban'], cu.get(r['ban']) or [], list(r['tu'])) for r in vb if (cu.get(r['ban']) or []) != list(r['tu'])]
        if doi:
            self._moc(vai_tu=dict(cu, **{b: moi for b, _, moi in doi}))
        return {'vai_ban': vb, 'vai_phat': sorted(kkn.vai_phat(tt)),
                'vai_doi': ['Vai tự động của bàn %s đổi: %s, %s' % (b, ('trước là ' + ', '.join(a)) if a else 'trước chưa có',
                                                                   ('nay là ' + ', '.join(m)) if m else 'nay không còn vai nào') for b, a, m in doi],
                'cho': [{'ma': x['ma'], 'loai': x['loai'], 'tieu_de': x['tieu_de'], 'chi_tiet': x.get('chi_tiet', '')[:600], 'quet': (x.get('quet') or [])[:5],
                         'danh_gia': x.get('danh_gia', '')[:800], 'can_danh_gia': x['loai'] == 'ky-nang-moi' and not x.get('danh_gia'),
                         'khoa': str(x.get('khoa') or ''), 'lo': str(x.get('lo') or '')} for x in cho][:60],      # B76: tầng sẽ phát vào, mã bộ
                'so_cho': len(cho),
                'kho': {'quy_tac': sum(1 for k, v in tt.items() if v['tinh'] == 'dung' and kkn.la_quy_tac(k)),
                        'ky_nang': sum(1 for k, v in tt.items() if v['tinh'] == 'dung' and not kkn.la_quy_tac(k)),
                        'thu_vien': sum(1 for k, v in tt.items() if v['tinh'] == 'dung' and k.startswith(kkn.KN_THU_VIEN + '/')),
                        'thoi_phat': sorted(k for k, v in tt.items() if v['tinh'] in ('moi', 'lech'))[:20]},
                'moc': h['moc'], 'luot': dx.dem_luot(self._p(dx.LUOT), ngay), 'tran': self.tran(),
                'ph_cho': sum(1 for x in ph if not x.get('gom')), 'claude': bool(self.co_claude()),
                'mau_hd': tt.get(MAU_HD, {}).get('tinh') == 'dung', 'tram': len(hs),
                'ten_chuan': kkn.doc_ten_chuan(self.goc)['loai'], 'checked': now,      # B52: bảng tên chuẩn đang phát cho các bàn
                'tu_tao': dict(tq.dem(self._so_tu_tao()), tat=not self.tu_tao())}      # B79: chỉ số đếm, không tên việc hay nội dung

    def su_kien(self, truoc, tt, now):
        return list(tt.get('vai_doi') or [])     # B77: kiem đã so với sổ mốc trên đĩa, nên máy chủ khởi động lại không ghi lại dòng cũ

    # ---------- thẻ, điều cần để ý, báo cáo ----------
    def the(self, tt, now):
        k = tt.get('kho') or {}
        cho = tt.get('cho') or []
        bo = self._bo(cho)
        # B76: mỗi bộ đã nạp chỉ một dòng ở đây (từng mục nằm ở bảng dưới thẻ); đề xuất lẻ thì như cũ
        dong = [('Bàn %s gửi bộ kỹ năng [%s]: %d mục chờ duyệt, xem bảng bên dưới. Gõ mã bộ để duyệt hay bỏ cả bộ.' % (ng, lo, n)) if ng and ng != 'người điều hành'
                else 'Bộ kỹ năng [%s]: %d mục chờ duyệt, xem bảng bên dưới. Gõ mã bộ để duyệt hay bỏ cả bộ.' % (lo, n) for lo, (n, ng) in bo.items()] + [
            '%s [%s] %s' % (dx.LOAI[x['loai']], x['ma'], x['tieu_de']) + (
                ('\n' + x['chi_tiet']) if x['loai'] == 'xem-ky-nang' else '') for x in [x for x in cho if not x.get('lo')][:8]]     # B63: dòng bị cảnh báo để người điều hành đọc
        bang = {'ten': 'Chờ duyệt', 'cot': ['Mã', 'Đề xuất', 'Sẽ phát vào', 'Ghi chú'], 'dong': [
            [x['ma'], x['tieu_de'], kkn.ten_tang(x.get('khoa')) if x['loai'] in dx.PHAT else '',
             '\n'.join(c for c in (('Quét thấy: ' + '; '.join(x['quet'][:2]) + '. Chỉ bỏ được.') if x.get('quet') and x['loai'] in dx.PHAT else '',
                                   x.get('danh_gia'), x.get('chi_tiet')) if c)] for x in cho]}
        # B77: mỗi bàn một dòng: người ngồi bàn, vai tự động kèm vì sao, vai gõ tay, số kỹ năng được nhận, bàn đã báo giữ mấy và lúc nào
        bang = [bang, {'ten': 'Bàn nào giữ vai nào', 'cot': ['Bàn', 'Người', 'Vai tự động', 'Vai gán tay', 'Kỹ năng', 'Đã nhận'], 'dong': [
            [r['ban'], r['nguoi'],
             '\n'.join((['%s (%s)' % kv for kv in r['tu'].items()] or ['Đã tắt tự gán' if not r['bat'] else 'Không có' if r['nguoi'] else 'Chưa có trong sơ đồ người'])
                       + (['Đã loại: ' + ', '.join(r['loai'])] if r['loai'] else [])),
             ', '.join(r['tay']), str(r['so']), ('%d/%d, %s' % (r['giu'], r['so'], luc_truoc(r['luc'], now))) if r['luc'] else 'Chưa hỏi lần nào']
            for r in tt.get('vai_ban') or []]}]
        detail = '\n'.join(dong + ['', 'Kho: %d quy tắc công ty, %d kỹ năng đang phát.%s' % (k.get('quy_tac', 0), k.get('ky_nang', 0),
                                    (' Thôi phát chờ duyệt lại: ' + ', '.join(k['thoi_phat'][:4])) if k.get('thoi_phat') else ''),
                                   'Trợ lý máy chủ hôm nay %d/%s lượt. %d phản hồi của các bàn chờ gom. %d trạm đã gửi hồ sơ.' % (
                                       tt.get('luot', 0), tt.get('tran') or 'không giới hạn', tt.get('ph_cho', 0), tt.get('tram', 0)),
                                   self._dong_tu_tao(tt.get('tu_tao')),
                                   '' if tt.get('mau_hd') else 'Chưa có mẫu điều khoản hợp đồng (%s): chưa kiểm hợp đồng.' % MAU_HD,
                                   'Bảng tên chuẩn %s đang phát cho các bàn: %s.' % (drive_nhac.TC_MAU, '; '.join(
                                       '%s là %s (%s)' % (x['ma'], x['ten'], x['vi_du']) for x in tt['ten_chuan'])) if tt.get('ten_chuan') else '']).strip()
        if not tt.get('claude'):
            return {'st': 'wait', 'off': False, 'pill': 'Chưa có Claude', 'text': 'Máy chủ chưa chạy được Claude: chỉ phát kỹ năng, chưa đề xuất',
                    'detail': detail, 'bang': bang}
        n = tt.get('so_cho', 0)
        return {'st': 'wait' if n else 'ready', 'off': False, 'pill': '', 'text': ('%d đề xuất chờ duyệt' % n) if n else 'Không có đề xuất chờ duyệt',
                'detail': detail, 'bang': bang}

    @staticmethod
    def _dong_tu_tao(d):
        if not d:
            return ''
        if d.get('tat'):
            return 'Trợ lý tự soạn kỹ năng theo thói quen: đang tắt cho cả công ty (ky_nang_tu_tao).'
        return 'Trợ lý tự soạn kỹ năng theo thói quen: %d đề xuất đã tạo, %d đang dùng thử, %d đã lưu lên thư viện.' % (d['tao'], d['dung_thu'], d['luu'])

    @staticmethod
    def _bo(cho):
        """{mã bộ: (số mục đang chờ, nguồn)} của các bộ kỹ năng đã nạp (B76) hay một bàn gửi một lần (B78)."""
        bo = {}
        for x in cho:
            if x.get('lo'):
                bo[x['lo']] = (bo.get(x['lo'], (0,))[0] + 1, x.get('nguon') or '')
        return bo

    def can_de_y(self, tt, now):
        cho = tt.get('cho') or []
        ra = [{'muc': VUA, 'ma': 'bo-' + lo, 'text': (('Bàn %s gửi bộ kỹ năng [%s] chờ duyệt: %d mục' % (ng, lo, n)) if ng and ng != 'người điều hành'
                                                    else 'Bộ kỹ năng [%s] chờ duyệt: %d mục' % (lo, n)),
               'goi_y': 'Xem từng mục và tầng ở bảng trên thẻ phòng Kỹ Năng. Bấm "Duyệt đề xuất" rồi gõ mã %s để duyệt cả bộ, hoặc gõ mã từng mục.' % lo}
              for lo, (n, ng) in self._bo(cho).items()]
        for x in [x for x in cho if not x.get('lo')][:max(0, 5 - len(ra))]:
            ra.append({'muc': VUA if x['loai'] in dx.PHAT else THAP, 'ma': 'de-xuat-' + x['ma'],
                       'text': '%s chờ duyệt [%s]: %s' % (dx.LOAI[x['loai']], x['ma'], x['tieu_de']),
                       'goi_y': ('Đọc các dòng bị cảnh báo trên thẻ phòng Kỹ Năng. "Duyệt đề xuất" là bật kỹ năng này cho riêng bàn đó (và bàn '
                                 'cùng người); "Từ chối kỹ năng" kèm lý do để người dùng biết sửa gì. Mã %s.' % x['ma']) if x['loai'] == 'xem-ky-nang' else
                       ('Quét thấy: ' + '; '.join(x['quet'][:2]) + '. Không duyệt được, chỉ Bỏ.') if x['quet'] else
                       'Bấm "Duyệt đề xuất" hay "Bỏ đề xuất" trên thẻ phòng Kỹ Năng rồi gõ mã %s.' % x['ma']})
        # B77: bàn chưa thuộc người nào thì chỉ nhận tầng Công ty. Chỉ nhắc khi thư viện đã có kỹ năng theo vai và bàn chưa có vai gõ tay
        ra += [{'muc': THAP, 'ma': 'chua-nguoi-' + r['ban'], 'text': 'Bàn %s chưa gán vào người nào trong sơ đồ người, nên chưa có kỹ năng theo việc' % r['ban'],
                'goi_y': 'Bấm "Sửa người" trên thẻ phòng Giao Việc, gõ tên người rồi bàn= kèm mọi bàn của người đó, có cả %s. Bàn tự nhận kỹ năng theo việc của người đó trong 15 phút.' % r['ban']}
               for r in (tt.get('vai_ban') or []) if tt.get('vai_phat') and r['bat'] and not r['nguoi'] and not r['tay']][:5]
        return ra

    def lenh(self, tt):
        ra = [('chay', 'Chạy trợ lý ngay'),
              ('nap_bo', 'Nạp bộ kỹ năng', 'Chọn thư mục chứa bộ kỹ năng. Máy chủ quét từng mục rồi đưa vào hàng chờ duyệt, chưa phát gì cho tới khi bạn duyệt.', THU_MUC),
              ('nap_bo_ep', 'Nạp bộ, nhận cả mục trùng', 'Như Nạp bộ kỹ năng, nhưng nhận cả mục trùng hay giống kỹ năng đã có. Chỉ dùng khi thật cần.', THU_MUC),
              ('gan_vai', 'Gán vai cho bàn', 'Gõ tên bàn, dấu hai chấm, rồi các vai (NhanvienD: ke-toan, kho). Dấu trừ trước vai (-kho) là bỏ vai tự động đó. '
               'Để trống sau dấu hai chấm là bỏ phần gõ tay.'),
              ('ten_chuan', 'Sửa bảng tên chuẩn', 'Gõ mã loại, dấu hai chấm, rồi tên đầy đủ (ví dụ: HD: Hợp đồng). Muốn ví dụ riêng thì thêm dấu hai chấm và tên file mẫu '
               '(HD: Hợp đồng: HD_ThepTuanPhat_2026-11-05). Để trống sau dấu hai chấm là bỏ mã đó. Các bàn nhận bảng mới trong 15 phút.')]
        # B78: đổi tầng một kỹ năng thư viện đi chung lệnh Duyệt (thẻ phòng tối đa 8 lệnh)
        tv = ' Đổi tầng kỹ năng thư viện: gõ mã của nó, dấu hai chấm, rồi moi ban hay vai kèm mã vai (ky-nang/thu-vien/bao-gia: moi ban).'
        if tt.get('so_cho'):
            ra = [('duyet', 'Duyệt đề xuất', 'Gõ mã đề xuất hay mã bộ (6 ký tự, có trên thẻ). Đổi tầng cho một kỹ năng: gõ mã, dấu hai chấm, rồi moi ban, quy tac hay vai ke-toan.'
                   + (tv if (tt.get('kho') or {}).get('thu_vien') else '')),
                  ('bo', 'Bỏ đề xuất', 'Gõ mã đề xuất hay mã bộ cần bỏ.')] + ra
        elif (tt.get('kho') or {}).get('thu_vien'):
            ra = [('duyet', 'Đổi tầng kỹ năng thư viện', tv.strip())] + ra
        if any(x.get('loai') == 'xem-ky-nang' for x in tt.get('cho') or []):
            ra.insert(2, ('tu_choi', 'Từ chối kỹ năng', 'Gõ mã, dấu hai chấm, rồi lý do ngắn cho người dùng (ví dụ: a1b2c3: Không cho xoá file trên máy).'))
        return ra

    def bao_cao(self, tt):
        return 'Kỹ năng: %d đề xuất chờ duyệt, trợ lý máy chủ dùng %d/%s lượt hôm nay' % (tt.get('so_cho', 0), tt.get('luot', 0), tt.get('tran') or 'không giới hạn')

    # ---------- việc đến giờ ----------
    def hen(self, tt, now):
        ep, self._ep = self._ep, False
        m, homnay = tt.get('moc') or {}, datetime.date.fromtimestamp(now)
        tu = ['tu-tao'] if self.tu_tao() and (ep or m.get('tu_tao') != homnay.isoformat()) else []     # B79: đo hiệu quả không cần Claude
        tu += ['he-thong'] if m.get('he_thong') != homnay.isoformat() else []                           # B81: soạn kỹ năng hệ thống vào kho, không cần Claude
        if not tt.get('claude') or (tt.get('tran') and tt.get('luot', 0) >= tt['tran']):     # không soạn được: chỉ còn đo kỹ năng đang dùng thử
            return tu if any(x.get('tt') == 'dung-thu' for x in self._so_tu_tao()['ds']) else []
        ra = []
        if (ep or now - m.get('phan_loai_luc', 0) >= NHIP_PHAN_LOAI) and not (tt.get('tran') and tt.get('luot', 0) >= tt['tran'] - GIU_LUOT):
            ra.append('phan-loai')
        gio = datetime.datetime.combine(homnay, datetime.time(*self.gio)).timestamp()
        if m.get('tom_tat') != homnay.isoformat() and (now >= gio or ep):
            ra.append('tom-tat')
        if tt.get('ph_cho') and (ep or now - m.get('hoc', 0) >= TUAN):
            ra.append('hoc')
        if any(x.get('can_danh_gia') and not x.get('quet') for x in tt.get('cho') or []):
            ra.append('danh-gia')
        return ra + tu

    def _goi(self, viec, loi):
        """Một lượt Claude, trong trần, có nhật ký. Trả về chữ trả lời, hay None khi hết lượt hoặc hỏng."""
        ngay = datetime.date.today().isoformat()
        tran = self.tran()
        if tran and dx.dem_luot(self._p(dx.LUOT), ngay) >= tran:
            return None
        if self.cho():              # B85: không gọi, không ghi lượt; vòng sau thử lại khi hết giờ chờ
            return None
        bd = time.monotonic()
        out, hong = self.goi_ai(loi)
        dx.ghi_luot(self._p(dx.LUOT), viec, not hong, time.monotonic() - bd, len(loi), len(out or ''), time.time(), loi=mien.loai_loi_claude(hong) if hong else '')
        return None if hong else out

    def _moc(self, **k):
        dx.sua_hang(self._p(dx.HANG), lambda h: h['moc'].update(k))

    def _phan_loai(self, now):
        m = dx.doc_hang(self._p(dx.HANG))['moc']
        if 'drive' not in m:        # lần đầu: chỉ xét file vào Drive từ giờ, không đi lại cả kho cũ (đốt hết lượt mỗi ngày)
            self._moc(drive=now, phan_loai_luc=now)
            return 0
        ds, moc = self.drive_moi(m['drive'], MOI_LUOT_TL)
        if not ds:
            self._moc(drive=moc, phan_loai_luc=now)
            return 0
        mau = kkn.lay_cho_ban(self.goc, [], MAU_HD)
        ten = kkn.lay_cho_ban(self.goc, [], TEN_DAT)
        out = self._goi('phan-loai', dx.loi_phan_loai(ds, self.loai_ds, (ten or {}).get('tep', {}).get('SKILL.md', '')))
        if out is None:
            self._moc(phan_loai_luc=now)            # mốc tài liệu giữ nguyên: lượt sau làm lại lô này
            return 0
        de = dx.doc_phan_loai(out, ds, self.loai_ds)
        hd = [x for x in ds if mau and (x.get('loai') == 'Hợp đồng' or any(y['duong'] == x['duong'] and y['muc'] == 'Hợp đồng' for y in de))][:MOI_LUOT_HD]
        kq_hd = []
        for x in hd:
            r = dx.doc_hop_dong(self._goi('hop-dong', dx.loi_hop_dong(x, mau['tep']['SKILL.md'])) or '')
            if r and r[0]:
                kq_hd.append((x, r))

        def ghi(h):
            n = 0
            for y in de:
                n += bool(dx.them(h, 'phan-loai', '%s → %s: “%s”' % (y['ten_cu'], y['muc'], y['ten']),
                                  'Tệp: %s\nMục đang đoán: %s\nLý do: %s\nMáy chủ không đổi tên trên Drive: duyệt là ghi nhận, người phụ trách tự đổi.' % (
                                      y['duong'], y['muc_cu'] or 'chưa có', y['ly_do']), now, dau='pl:%s:%s:%s' % (y['duong'], y['muc'], y['ten'])))
            for x, (thieu, co, gc) in kq_hd:
                n += bool(dx.them(h, 'hop-dong', 'Hợp đồng %s thiếu %d điều khoản' % (x['ten'], len(thieu)),
                                  'Tệp: %s\nThiếu hay chưa rõ:\n- %s\nĐã có: %s\n%s' % (x['duong'], '\n- '.join(thieu), ', '.join(co[:10]) or 'không rõ', gc),
                                  now, dau='hd:%s:%s' % (x['duong'], mau['sha'][:12])))
            h['moc'].update(drive=moc, phan_loai_luc=now)
            return n
        return dx.sua_hang(self._p(dx.HANG), ghi)

    def _tom_tat(self, now):
        homnay = datetime.date.fromtimestamp(now)
        ds, _ = self.drive_moi(datetime.datetime.combine(homnay, datetime.time()).timestamp(), 200, chu=False)
        h = dx.doc_hang(self._p(dx.HANG))
        ph = [x for x in dx.doc_phan_hoi(self._p(dx.PHAN_HOI)) if x.get('ngay') == homnay.isoformat()]
        dem = {}
        for x in ds:
            dem[x['loai'] or 'Khác'] = dem.get(x['loai'] or 'Khác', 0) + 1
        cho = dx.cho_duyet(h)
        su = ['Tài liệu Drive mới hôm nay: %d (%s)' % (len(ds), ', '.join('%s %d' % kv for kv in sorted(dem.items())) or 'không có'),
              'Tên vài tài liệu mới: ' + ('; '.join(x['ten'] for x in ds[:15]) or 'không có'),
              'Đề xuất đang chờ duyệt: %d (%s)' % (len(cho), '; '.join(x['tieu_de'] for x in cho[:10]) or 'không có'),
              'Phản hồi "Chưa đúng" của các bàn hôm nay: %d' % len(ph)]
        out = self._goi('tom-tat', dx.loi_tom_tat('\n'.join(su)))
        if out is None:
            return 0

        def ghi(h):
            h['moc'].update(tom_tat=homnay.isoformat())
            return bool(dx.them(h, 'tom-tat', 'Tóm tắt ngày %s' % homnay.strftime('%d/%m/%Y'), out.strip()[:3000], now, dau='tt:' + homnay.isoformat()))
        return dx.sua_hang(self._p(dx.HANG), ghi)

    def _hoc(self, now):
        ph = [x for x in dx.doc_phan_hoi(self._p(dx.PHAN_HOI)) if not x.get('gom')][:40]
        muc, dai = {}, 0
        for k, v in kkn.tinh_trang(self.goc).items():
            t = kkn.lay_cho_ban(self.goc, [kkn.tach(k)[1]], k) if v['tinh'] == 'dung' else None
            if t and dai < 60000:
                muc[k] = t['tep']['SKILL.md']
                dai += len(muc[k])
        if not ph or not muc:
            self._moc(hoc=now)
            return 0
        out = self._goi('hoc', dx.loi_hoc(muc, ph))
        if out is None:
            return 0
        de = dx.doc_hoc(out, muc)
        da = {(x['ban'], x['luc'], x['cau_sua']) for x in ph}

        def gom(d):
            for x in d.get('ds') or []:
                if isinstance(x, dict) and (x.get('ban'), x.get('luc'), x.get('cau_sua')) in da:
                    x['gom'] = True
        dx.sua(self._p(dx.PHAN_HOI), gom, {'v': 1, 'ds': []})

        def ghi(h):
            n = 0
            for y in de:
                cu = kkn.lay_cho_ban(self.goc, [kkn.tach(y['khoa'])[1]], y['khoa'])
                if not cu:
                    continue
                tep = dict(cu['tep'], **{'SKILL.md': y['noi_dung']})
                n += bool(dx.them(h, 'sua-ky-nang', 'Sửa %s (bản %d) theo phản hồi của các bàn' % (y['khoa'], cu['phien_ban']),
                                  'Lý do: %s\n%s' % (y['ly_do'], '\n'.join(dx.khac(cu['tep']['SKILL.md'], y['noi_dung']))), now,
                                  dau='hoc:%s:%s' % (y['khoa'], kkn.bam(tep)), khoa=y['khoa'], tep=tep, sha=kkn.bam(tep), quet=kkn.quet(tep), tu_ban=cu['phien_ban']))
            h['moc'].update(hoc=now)
            return n
        return dx.sua_hang(self._p(dx.HANG), ghi)

    def _danh_gia(self, now):
        n = 0
        vai_ds = sorted(kkn.vai_co(self.goc))
        co_san = [(d['khoa'], d['mo_ta']) for d in kkn.cho_ban(self.goc, vai_ds)['ds']][:80]     # B76: để trợ lý nêu mục trùng hay gần trùng
        for x in [x for x in dx.cho_duyet(dx.doc_hang(self._p(dx.HANG))) if x['loai'] == 'ky-nang-moi' and not x.get('danh_gia') and x.get('tep')][:3]:
            out = self._goi('danh-gia', dx.loi_danh_gia(x, co_san, vai_ds))
            if out is None:
                break

            def ghi(h, ma=x['ma'], chu=dx.doc_danh_gia(out, x, co_san)):
                y = dx.tim(h, ma)
                if y and y.get('trang') == dx.CHO:
                    y['danh_gia'] = chu
            dx.sua_hang(self._p(dx.HANG), ghi)
            n += 1
        return n

    # ---------- B79: tự soạn kỹ năng theo thói quen ----------
    def _so_tu_tao(self):
        return dx._doc(self._p(TU_TAO), tq.so_rong())

    def sua_tu_tao(self, fn):
        """Sửa sổ đề xuất tự soạn dưới khoá chung (kênh bàn và lượt ngày cùng ghi)."""
        return dx.sua(self._p(TU_TAO), fn, tq.so_rong())

    def _tu_tao(self, now):
        self._moc(tu_tao=datetime.date.fromtimestamp(now).isoformat())
        if not self.tu_tao():
            return 0
        so, tt = self._so_tu_tao(), kkn.tinh_trang(self.goc)
        ung = kkn.thu_vien(self.goc, tt)
        lib = [(t, dx._mo_ta(tep)) for t, tep in ung]
        quy = {k.split('/')[-1]: (kkn.lay_cho_ban(self.goc, [], k) or {}).get('tep', {}).get('SKILL.md', '')
               for k, v in tt.items() if v['tinh'] == 'dung' and kkn.la_quy_tac(k)}
        ph, da, n = dx.doc_phan_hoi(self._p(dx.PHAN_HOI)), set(), 0
        for ban in list(self.ban_ds())[:200]:
            nh = set(self.nhom(ban))
            key = sorted(nh)[0]
            if key in da or tq.tat(so, nh):
                continue
            da.add(key)
            viec = [v for b in sorted(nh) for v in self.viec_cua(b, now - tq.NGAY * 86400)]
            ph_n = [x for x in ph if x.get('ban') in nh]

            def do(d, nh=nh, viec=viec, ph_n=ph_n):
                for x in d['ds']:
                    if x.get('ban') in nh and x['tt'] == 'dung-thu':
                        x['hq'] = tq.hieu_qua(x, viec, ph_n, now)
            self.sua_tu_tao(do)
            if n >= SOAN_MOI_LUOT or not self.co_claude():
                continue
            for c in tq.ung_vien(viec, now, self.n_tu_tao(), lib, tq.da_co(so, key, now))[:1]:
                out = self._goi('tu-tao', tq.loi_soan(c, tq.sua_cua(c['core'], ph_n), quy))
                if out is None:
                    return n                    # hết lượt hay Claude hỏng: mai làm tiếp
                tep, loi = tq.doc_soan(out, c)
                if tep:
                    q = kkn.quet(tep)
                    cho = [(x['ten'], x['tep']) for x in so['ds'] if x['tt'] in ('moi', 'dung-thu') and x.get('tep')]
                    loi = kkn.kiem_tep(tep) or (('Quét thấy: ' + q[0]) if q else '') or kkn.so_trung(
                        tep, tep['SKILL.md'].split('\n')[1][6:], ung + dx._dang_cho(dx.doc_hang(self._p(dx.HANG))) + cho, self.nguong())
                self.sua_tu_tao(lambda d, c=c, tep=tep, loi=loi: tq.them(d, key, c, None if loi else tep, now, loi))
                n += not loi
        return n

    # ---------- B81: kho kỹ năng công ty ----------
    def _he_thong(self, now):
        """Soạn vào kho (thư viện, chờ sếp xem) bộ khởi đầu theo vai và bản nháp B79 của kiểu việc từ hai người trở lên. Mỗi tên một lần: sếp bỏ rồi
        thì không soạn lại. Bỏ mục trùng, giống, chủ đề cấm hay quét không sạch. Trả số mục mới."""
        self._moc(he_thong=datetime.date.fromtimestamp(now).isoformat())
        da = set(dx._doc(self._p(HE_THONG), {'v': 1, 'da': []}).get('da') or [])
        tt = kkn.tinh_trang(self.goc)
        ung = kkn.thu_vien(self.goc, tt) + dx._dang_cho(dx.doc_hang(self._p(dx.HANG)))
        ds = kd.bo() + (tq.chung(self._so_tu_tao()) if self.tu_tao() else [])
        n = 0
        for ten, tep in ds:
            khoa = '%s/%s' % (kkn.KN_THU_VIEN, ten)
            if ten in da or not kkn.tach(khoa):
                continue
            da.add(ten)
            if khoa in tt or kd.cam(tep) or kkn.kiem_tep(tep) or kkn.quet(tep) or kkn.so_trung(tep, ten, ung, self.nguong()):
                continue
            try:
                kkn.phat_hanh(self.goc, khoa, tep, self.cho_xoa, now, nguoi=kkn.HE_THONG, them={'he_thong': 'cho'})
            except (ValueError, OSError):
                da.discard(ten)          # lỗi ghi: lượt ngày mai thử lại
                continue
            ung.append((ten, tep))
            n += 1
        dx.sua(self._p(HE_THONG), lambda d: d.update(da=sorted(da)), {'v': 1, 'da': []})
        return n

    def he_thong_quyet(self, khoa, lenh, chu, now, ai):
        """Sếp xem một kỹ năng hệ thống soạn: giu (mọi bàn thấy trong kho), sua (thay SKILL.md bằng chữ sếp sửa rồi giữ), bo (dời vào Cho-xoa)."""
        v = kkn.doc_so(self.goc).get(khoa) if str(khoa).startswith(kkn.KN_THU_VIEN + '/') else None
        if not v or v.get('he_thong') != 'cho':
            return {'error': 'Kỹ năng này không còn chờ sếp xem.'}
        try:
            if lenh == 'giu':
                kkn.dat_co(self.goc, khoa, he_thong='giu')
                return {'msg': 'Đã giữ %s. Mọi bàn thấy kỹ năng này trong kho.' % khoa.split('/')[-1]}
            if lenh == 'bo':
                kkn.go_muc(self.goc, khoa, self.cho_xoa, now)
                return {'msg': 'Đã bỏ %s.' % khoa.split('/')[-1]}
            if lenh == 'sua' and isinstance(chu, str):
                tep = dict(kkn.doc_muc(self.goc, khoa)[0], **{'SKILL.md': chu})
                loi = kkn.kiem_tep(tep) or kd.cam(tep) or ('Kỹ năng có chỗ đáng ngờ: ' + '; '.join(kkn.quet(tep))[:300] if kkn.quet(tep) else '')
                if loi:
                    return {'error': loi}
                kkn.phat_hanh(self.goc, khoa, tep, self.cho_xoa, now, nguoi=ai, them={'he_thong': 'giu'})
                return {'msg': 'Đã sửa và giữ %s. Mọi bàn thấy bản này trong kho.' % khoa.split('/')[-1]}
        except ValueError as e:
            return {'error': 'Không lưu được: %s' % e}
        except OSError:
            return {'error': 'Máy chủ không ghi được kho kỹ năng. Thử lại sau.'}
        return {'error': 'Chọn Giữ, Sửa hay Bỏ.'}

    def go_kho(self, khoa, now):
        """Sếp gỡ một kỹ năng khỏi kho: không còn trong danh mục, không xoá ở máy đã kéo về (bàn đó vẫn nhận bản đang có)."""
        v = kkn.doc_so(self.goc).get(khoa) if str(khoa).startswith(kkn.KN_THU_VIEN + '/') else None
        if not v or v.get('an'):
            return {'error': 'Kỹ năng này không có trong kho.'}
        try:
            kkn.dat_co(self.goc, khoa, an=int(now))
        except (ValueError, OSError):
            return {'error': 'Máy chủ không ghi được kho kỹ năng. Thử lại sau.'}
        return {'msg': 'Đã gỡ %s khỏi kho. Máy đã kéo về vẫn giữ.' % khoa.split('/')[-1]}

    # ---------- lệnh ----------
    def lam(self, lenh, tt, gia_tri=''):
        now = time.time()
        if lenh == 'chay':
            self._ep = True
            return {'msg': 'Trợ lý máy chủ sẽ chạy các việc còn chờ ngay bây giờ (trong trần lượt hôm nay).', 'hoi_ngay': True}
        if lenh == 'doi_tang' or lenh == 'duyet' and '/' in str(gia_tri).partition(':')[0]:
            khoa, _, tang = str(gia_tri).partition(':')
            return self.doi_tang_muc(khoa.strip(), tang.strip(), now)
        if lenh in ('duyet', 'bo'):
            ma, _, tang = str(gia_tri).partition(':')
            return self._quyet(lenh, ma, now, tang=tang.strip() if lenh == 'duyet' else '')
        if lenh == 'tu_choi':
            ma, _, ly_do = str(gia_tri).partition(':')
            return self._quyet('bo', ma, now, ly_do=ly_do)
        if lenh in ('nap_bo', 'nap_bo_ep'):
            return self._nap_bo(gia_tri, now, ep=lenh == 'nap_bo_ep')
        if lenh == 'gan_vai':
            return self._gan_vai(gia_tri)
        if lenh == 'ten_chuan':
            return self._ten_chuan(gia_tri)
        viec = {'phan-loai': self._phan_loai, 'tom-tat': self._tom_tat, 'hoc': self._hoc, 'danh-gia': self._danh_gia, 'tu-tao': self._tu_tao, 'he-thong': self._he_thong}.get(lenh)
        if viec:
            return {'msg': 'Xong việc %s (%d mục).' % (lenh, viec(now) or 0)}
        return Phong.lam(self, lenh, tt)

    def _nap_bo(self, files, now, ep=False):
        """B76: người điều hành chọn một thư mục bộ kỹ năng trên trang. Mỗi mục vào hàng chờ duyệt; ở đây không phát gì."""
        tt = kkn.tinh_trang(self.goc)
        ung = kkn.thu_vien(self.goc, tt)
        r = dx.sua_hang(self._p(dx.HANG), lambda h: dx.nhan_bo(h, files, tt, now, ung, self.nguong(), ep))
        n, ban = len(r['them']), sum(1 for x in r['them'] if x['quet'])
        cau = [('Đã đưa %d mục vào hàng chờ duyệt, mã bộ %s.' % (n, r['lo'])) if n else '',
               ('%d mục bị quét chặn, chỉ bỏ được.' % ban) if ban else '',
               ('%d mục đang phát đúng bản này nên bỏ qua.' % r['da_co']) if r['da_co'] else '',
               ('%d mục đã chờ duyệt sẵn.' % r['dang_cho']) if r['dang_cho'] else '',
               ('%d mục trùng hay giống kỹ năng đã có nên không nhận: %s.' % (len(r['trung']), '; '.join(
                   '%s (%s)' % (k.split('/')[-1], loi.rstrip('.')) for k, loi in r['trung'][:3]))) if r['trung'] else '',
               ('Không nhận %d mục: %s.' % (len(r['hong']), '; '.join('%s (%s)' % (k, loi.rstrip('.')) for k, loi in r['hong'][:3]))) if r['hong'] else '',
               'Chưa phát gì: xem bảng trên thẻ rồi duyệt từng mục hay cả bộ.' if n else '']
        if n or r['da_co'] or r['dang_cho'] or r['trung']:
            return {'msg': ' '.join(c for c in cau if c), 'hoi_ngay': True}
        return {'error': ' '.join(c for c in cau if c) or 'Không thấy mục nào trong thư mục đó. Mỗi mục là một thư mục có file SKILL.md, nằm trong '
                'quy-tac/cong-ty, ky-nang/cong-ty hay ky-nang/vai-tro/(mã vai).'}

    def _quyet(self, lenh, ma, now, ly_do=None, tang='', nguoi=''):
        """Duyệt hay bỏ theo mã một đề xuất, hoặc mã một bộ đã nạp (B76: mọi mục đang chờ của bộ). `tang` chỉ dùng khi duyệt từng mục."""
        kq = {}

        def lam(h):
            m = str(ma or '').strip().lower()
            x = dx.tim(h, m)
            if x and x.get('trang') == dx.CHO:
                kq.update(self._quyet_mot(h, x, lenh, now, ly_do, tang, nguoi))
                return
            bo = [y for y in dx.cho_duyet(h) if m and y.get('lo') == m]
            if not bo or ly_do is not None:
                kq['error'] = 'Không có đề xuất chờ duyệt mang mã đó.'
                return
            if tang:
                kq['error'] = 'Muốn chọn tầng thì duyệt từng mục: gõ mã mục, dấu hai chấm, rồi tầng.'
                return
            kqs = [(y['ma'], self._quyet_mot(h, y, lenh, now, None, '', nguoi)) for y in bo]
            loi = ['%s: %s' % (ma_y, r['error']) for ma_y, r in kqs if 'error' in r]
            duoc = len(kqs) - len(loi)
            cau = ('Đã duyệt và phát %d mục của bộ %s. Các bàn nhận ở lần hỏi kế tiếp.' if lenh == 'duyet' else 'Đã bỏ %d mục của bộ %s.') % (duoc, m) + (
                (' Còn %d mục chưa xong: %s' % (len(loi), ' '.join(loi[:3]))) if loi else '')
            kq['msg' if duoc else 'error'] = cau if duoc else 'Không duyệt được mục nào của bộ %s. %s' % (m, ' '.join(loi[:3]))
        dx.sua_hang(self._p(dx.HANG), lam)
        if 'msg' in kq:
            kq['hoi_ngay'] = True
        return kq

    def _quyet_mot(self, h, x, lenh, now, ly_do, tang, nguoi=''):
        """Quyết một đề xuất đang chờ trong hàng `h` (đang giữ khoá). Trả {'msg'} hay {'error'}."""
        if ly_do is not None and x['loai'] not in ('xem-ky-nang', 'ky-nang-moi'):
            return {'error': 'Từ chối kèm lý do chỉ dùng cho kỹ năng bàn xin xem hay bàn đề xuất; đề xuất khác thì bấm Bỏ đề xuất.'}
        if lenh == 'bo':
            if x['loai'] == 'xem-ky-nang':      # B63: lý do là dữ liệu cho người dùng đọc: một dòng chữ thường, cắt ngắn
                x['ly_do_tu_choi'] = dx._chu(ly_do, 200) or 'Người điều hành chưa cho bật kỹ năng này.'
            elif x['loai'] == 'ky-nang-moi' and ly_do is not None:      # B78: sếp không duyệt trên Bàn Việc: lý do về bàn đã gửi
                x['ly_do_tu_choi'] = dx._chu(ly_do, 200) or 'Sếp chưa duyệt kỹ năng này.'
            dx.quyet(h, x, dx.BO, now)
            return {'msg': 'Đã %s %s.' % (('từ chối kỹ năng ' + x['ten'] + ' của bàn ' + x['nguon']) if x['loai'] == 'xem-ky-nang' else 'bỏ đề xuất', x['ma'])}
        khoa = x.get('khoa')
        if tang:                                # B76: người điều hành chọn tầng lúc duyệt; gợi ý của trợ lý không tự đổi đích
            khoa = kkn.doi_tang(khoa, tang) if x['loai'] in dx.DOI_TANG else None
            if not khoa:
                return {'error': 'Không hiểu tầng đó, hoặc đề xuất này không đổi tầng được. Sau dấu hai chấm gõ "moi ban", "quy tac", hay "vai" kèm mã vai (ví dụ: vai ke-toan).'}
        if x['loai'] == 'xem-ky-nang':          # B63: chỉ bật đúng bản này ở bàn đó (và bàn cùng người); không phát gì cho công ty
            dx.quyet(h, x, dx.DUYET, now)
            return {'msg': 'Đã cho bàn %s bật kỹ năng %s. Bàn nhận trong lần hỏi kế tiếp (tối đa 15 phút).' % (x['nguon'], x['ten'])}
        if x['loai'] in dx.PHAT:
            tep = x.get('tep') or {}
            if kkn.quet(tep) or kkn.kiem_tep(tep) or kkn.bam(tep) != x.get('sha'):
                return {'error': 'Không duyệt được: quét tĩnh thấy nguy cơ, hay nội dung không hợp lệ. Chỉ Bỏ được đề xuất này.'}
            if x['loai'] == 'dat-tay' and kkn.bam(kkn.doc_muc(self.goc, khoa)[0]) != x['sha']:
                return {'error': 'Thư mục %s đã đổi tiếp sau lúc đề xuất: Bỏ đề xuất này, máy sẽ đề xuất lại theo nội dung mới.' % khoa}
            if x['loai'] == 'sua-ky-nang' and kkn.doc_so(self.goc).get(khoa, {}).get('phien_ban') != x.get('tu_ban'):
                return {'error': '%s đã sang bản khác từ lúc đề xuất: Bỏ đề xuất này.' % khoa}
            try:
                moi = kkn.phat_hanh(self.goc, khoa, tep, self.cho_xoa, now, nguoi=nguoi or kkn.NGUOI_DUYET)
            except ValueError as e:
                return {'error': 'Không phát được: %s' % e}
            except OSError:
                return {'error': 'Máy chủ không ghi được kho kỹ năng. Thử lại sau.'}
            x.update(khoa=khoa, phien_ban=moi['phien_ban'])     # B76: bàn đã đề xuất biết kỹ năng vào tầng nào, bản mấy (kênh ky_nang_ds)
            dx.quyet(h, x, dx.DUYET, now)
            if khoa.startswith(kkn.KN_THU_VIEN + '/'):
                return {'msg': 'Đã lưu %s bản %d vào thư viện công ty. Bàn nào cần thì kéo về.' % (khoa.split('/')[-1], moi['phien_ban'])}
            return {'msg': 'Đã duyệt và phát %s bản %d. Các bàn nhận ở lần hỏi kế tiếp.' % (khoa, moi['phien_ban'])}
        dx.quyet(h, x, dx.DUYET, now)
        return {'msg': 'Đã ghi nhận đề xuất %s. Máy chủ không tự sửa gì: người phụ trách tự làm trên Drive.' % x['ma']}

    def doi_tang_muc(self, khoa, tang, now, ai='người điều hành'):
        """B78: chuyển một mục thư viện sang mọi bàn hay một vai (trang Host, hay bàn sếp qua kênh)."""
        t = ' '.join(kkn.khong_dau(tang).split())
        if t.startswith('vai') and (kkn.doi_tang(khoa, t) or '/').split('/')[-2] not in kkn.vai_co(self.goc):
            return {'error': 'Công ty chưa có vai đó. Gõ đúng mã vai đang có.'}
        try:
            moi = kkn.doi_tang_muc(self.goc, khoa, t, self.cho_xoa, now)
        except ValueError as e:
            return {'error': str(e)}
        except OSError:
            return {'error': 'Máy chủ không ghi được kho kỹ năng. Thử lại sau.'}
        return {'msg': 'Đã chuyển %s sang tầng %s. Các bàn nhận ở lần hỏi kế tiếp.' % (khoa.split('/')[-1], kkn.ten_tang(moi)), 'hoi_ngay': True,
                'khoa': moi, 'ai': ai}

    def _gan_vai(self, gia_tri):
        ban, s, vai = str(gia_tri).partition(':')
        ban = ban.strip()
        vai_ds = [v.strip().lower() for v in vai.replace(';', ',').split(',') if v.strip()]
        if not s or ban not in self.ban_ds():
            return {'error': 'Không có bàn đó. Gõ đúng tên bàn rồi dấu hai chấm.'}
        if not all(kkn.TEN.match(v[1:] if v[:1] == '-' else v) for v in vai_ds):     # B77: "-vai" là loại vai tự động đó khỏi bàn này
            return {'error': 'Tên vai chỉ gồm chữ thường không dấu, số, gạch ngang (ví dụ ke-toan). Muốn bỏ một vai tự động thì gõ dấu trừ trước vai (ví dụ -kho).'}
        try:
            kkn.gan_vai(self.goc, ban, vai_ds)
        except OSError:
            return {'error': 'Máy chủ không ghi được sổ vai của bàn.'}
        gan, loai = [v for v in vai_ds if v[:1] != '-'], [v[1:] for v in vai_ds if v[:1] == '-']
        cau = [('Bàn %s giữ vai: %s.' % (ban, ', '.join(gan))) if gan else '', ('Bàn %s thôi nhận vai tự động: %s.' % (ban, ', '.join(loai))) if loai else '']
        return {'msg': ' '.join(c for c in cau if c) or 'Đã bỏ gán vai cho bàn %s.' % ban, 'hoi_ngay': True}

    def _ten_chuan(self, gia_tri):
        """B52: thêm, sửa hay bỏ một mã loại của bảng tên chuẩn. Luật ở drive_nhac.ten_chuan_sua; bàn nhận bảng mới ở lượt hỏi kỹ năng kế."""
        try:
            ds, msg = drive_nhac.ten_chuan_sua(kkn.doc_ten_chuan(self.goc)['loai'], gia_tri)
            kkn.ghi_ten_chuan(self.goc, ds)
        except ValueError as e:
            return {'error': str(e)}
        except OSError:
            return {'error': 'Máy chủ không ghi được bảng tên chuẩn.'}
        return {'msg': msg, 'hoi_ngay': True}
