# -*- coding: utf-8 -*-
"""B265b bản thật: số liệu đo được cho màn Trợ lý Zalo của Bàn Việc (docs/GIAO-THUC.md mục 32).

TlzQuyTac: quy tắc thuần mien.tlz_* (che chữ, số lần gọi và tiền hôm nay theo từng khoá, tình trạng, máy sập, thẻ Chất lượng).
TlzMayChu: may_chu/tro_ly_zalo.py trên một thư mục trợ lý tạm. Chỉ bàn được xem có tệp; không đổi thì không ghi lại; mất quyền thì tệp bị đè;
phần nào hỏng thì phần đó vắng; thư mục của trợ lý không bị ghi gì. Số tiền API chỉ tới bàn của chủ theo bảng nối (luật chủ 01/01/2027).
TlzBan: tram/tro_ly_zalo.py lọc tệp trước khi đưa lên trang; tệp cũ thì tình trạng là chưa rõ; bàn không có tệp thì /api/state không có khoá.
TlzHaiBen: máy chủ ghi đúng mẫu tests/mau-hop-thu/_hop-thu/tro-ly-zalo-duoc-xem.json, bàn đọc mẫu ra đúng những gì máy chủ ghi.
Mọi số, tên nơi, mã và câu hỏi trong bài là bịa. Bài không gọi Zalo, không gọi API, không đọc thư mục thật của trợ lý.
Chạy: python van-phong/test_server.py test_b265b_tro_ly_zalo_that"""
from khung import *  # noqa: F401,F403
import struct
import tempfile

import tro_ly_zalo as tzb      # tram/tro_ly_zalo.py: phía Bàn Việc

TZ = mc.tro_ly_zalo            # phía máy chủ
NOW = 1798801200               # 18:00 ngày 01/01/2027 giờ Việt Nam
DAU_NGAY = NOW - 18 * 3600     # 0 giờ hôm đó giờ Việt Nam
SAP_LUC = NOW - 5 * 3600       # lúc máy bật lại sau một lần sập
SONG = SAP_LUC - 300           # dấu "còn chạy" cuối cùng Windows ghi trước lần sập đó: muộn hơn dòng nhật ký cuối của trợ lý
KHOA_GIA = 'sk-' + 'ant-' + 'khongphaikhoathat0000'
SDT_GIA = '0100000678'
CAU_GIA = 'Nguyên văn câu hỏi của người dùng không được ra khỏi lượt đọc'
TEN_GIA = 'Người Báo Mẫu'
KIN = (CAU_GIA, 'Nguyên văn', TEN_GIA, SDT_GIA, KHOA_GIA, 'sk-', '7391', '8264')      # hai số cuối là đuôi uid bịa
UID_CHU, UID_KHAC = '9000000011', '9000000012'
CHU = {'uid': UID_CHU, 'ten': TEN_GIA, 'ban': 'SepMau', 'chu': True}      # dòng của chủ trong bảng nối zalo-nguoi.json bịa
# người khác: trùng tên với chủ, đủ mọi quyền khác, cờ chu ghi dạng chữ. Không phải chủ
KHAC = {'uid': UID_KHAC, 'ten': TEN_GIA, 'ban': 'NvMau', 'chu': 'true', 'lay_tep': True, 'xem_tai_lieu': True, 'duyet': True, 'khong_gioi_han': True, 'xem_host': 'day_du'}
MAU = os.path.join(GOC, 'tests', 'mau-hop-thu', '_hop-thu', 'tro-ly-zalo-duoc-xem.json')


def iso(t):
    return datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z')


# ---- các sổ bịa, đúng dạng trợ lý ghi ----
SO_TIEN = [{'t': iso(NOW - 3600), 'viec': 'tro_ly', 'model': 'mau', 'vao': 900, 'ra': 120, 'usd': 0.12},      # dòng cũ không ghi khoá: khoá chính chủ
           {'t': iso(NOW - 1800), 'viec': 'tro_ly', 'usd': 0.08, 'khoa': 'van_hanh'}, {'t': iso(DAU_NGAY), 'viec': 'doc_hop_dong', 'usd': 0.01},
           {'t': iso(NOW - 900), 'viec': 'thu', 'usd': 1.11, 'khoa': 'thu'}, {'t': iso(NOW - 800), 'viec': 'thu', 'usd': 0.5, 'khoa': 'test', 'lan': 4},
           {'t': iso(NOW - 700), 'usd': 9.99, 'uoc': True, 'lan': 50},      # dòng ước lượng: bỏ
           {'t': iso(DAU_NGAY - 1), 'usd': 5},                              # hôm qua theo giờ Việt Nam: bỏ
           {'t': 'hôm qua', 'usd': 1}, {'t': iso(NOW - 10), 'usd': 'x'}, {'t': iso(NOW - 10), 'usd': True}, {'t': iso(NOW - 10)}, 'rác', None]
KHOA_RA = [{'ten': 'Khoá chính chủ', 'lan': 3, 'usd': 0.21}, {'ten': 'Khoá thử', 'lan': 5, 'usd': 1.61}]
HAN_MUC = {'cap_nhat': iso(NOW - 120), 'so_du_moc': 20, 'gio_moc': iso(NOW - 3 * 86400), 'da_dung_tu_moc': 6, 'con_lai': 14, 'muc': 'ok', 'bao_duoi': 10, 'ngung_duoi': 3,
           'hom_nay': {'usd': 0.21, 'theo_viec': {'tro_ly': 0.2, 'doc_hop_dong': 0.01}}, 'du_bao_het_sau_ngay': 12.7,
           'khoa_thu': {'so_du_dau': 500, 'da_dung': 12.4, 'con_lai': 487.6, 'hom_nay': 1.61, 'so_loi_goi': 2, 'muc': 'ok', 'bao_duoi': 50, 'ngung_duoi': 5},
           'khoa_la': KHOA_GIA}
HM_RA = {'co': True, 'con_lai': 14.0, 'so_du_moc': 20.0, 'muc': 'ok', 'bao_duoi': 10.0, 'ngung_duoi': 3.0, 'hom_nay': 0.21,
         'hom_nay_viec': [{'ten': 'Trợ lý', 'usd': 0.2}, {'ten': 'Chấm đêm', 'usd': 0}, {'ten': 'Đọc hợp đồng', 'usd': 0.01}, {'ten': 'Thử', 'usd': 0}, {'ten': 'Khác', 'usd': 0}],
         'du_bao_het_sau_ngay': 12.7, 'het_han': None, 'luc': NOW - 120, 'khoa_thu': {'con_lai': 487.6, 'muc': 'ok'}, 'hom_nay_khoa': KHOA_RA}
NGHI_SOT = [{'luc': iso(NOW - 600), 'uid': '7391', 'so_ung_vien': 9, 'cau_hoi': CAU_GIA,
             'dk': {'xa': 'Xã Mẫu Đông', 'go': 'mau dong', 'ap': 'Ấp Mẫu 3', 'loai': ['phiếu cân', 'ảnh'], 'ngay': '2026-12-30', 'so': ['145', SDT_GIA]},
             'ma': ['anh:a1', 'giay:g2', 'anh:a3', 'giay:g4', 'anh:a5', 'anh:a6', 'lạ: <b>', 7]},
            {'luc': iso(NOW - 2 * 86400), 'uid': '8264', 'dk': {'xa': None, 'go': 'bvtv ' + KHOA_GIA, 'ap': None, 'loai': [], 'ngay': None, 'so': []}, 'so_ung_vien': 1, 'ma': ['giay:g9']},
            {'luc': iso(NOW - 8 * 86400), 'uid': '7391', 'dk': {'xa': 'Xã Mẫu Tây'}, 'so_ung_vien': 1, 'ma': ['anh:a0']},      # cũ hơn 7 ngày
            {'luc': 'hỏng'}, 'không phải dict', None]
BAO_SAI = [{'loai': 'bao_sai', 'id': '1798790000000-7391', 'luc': iso(NOW - 3 * 3600), 'uid': '7391', 'nguoi_bao': TEN_GIA, 'cau_hoi': CAU_GIA, 'tra_loi': CAU_GIA,
            'ngu_canh': [CAU_GIA], 'bao': 'sai rồi, ' + CAU_GIA},
           {'loai': 'dap_an', 'id': '1798790000000-7391', 'luc': iso(NOW - 2 * 3600), 'uid': '7391', 'dap_an': CAU_GIA, 'loai_loi': 'cach_hieu', 'trang_thai': 'cho_sua'},
           {'loai': 'bao_sai', 'id': '1798540000000-8264', 'luc': iso(NOW - 3 * 86400), 'uid': '8264', 'nguoi_bao': TEN_GIA, 'cau_hoi': CAU_GIA},
           {'loai': 'dap_an', 'id': '1798540000000-8264', 'luc': iso(NOW - 3600), 'dap_an': CAU_GIA, 'loai_loi': 'du_lieu', 'trang_thai': 'da_sua'},
           {'loai': 'bao_sai', 'id': 'ma la ' + SDT_GIA, 'luc': iso(NOW - 10 * 86400), 'cau_hoi': CAU_GIA},      # chưa ai ghi đáp án, mã không đúng dạng
           {'loai': 'dap_an', 'id': 'khong-co-lan-bao', 'luc': iso(NOW - 60), 'trang_thai': 'da_sua'},
           {'loai': 'bao_sai', 'id': 5, 'luc': iso(NOW - 60)}, {'loai': 'bao_sai', 'id': 'gio-hong', 'luc': 'hỏng'}, 'không phải dict']
NHAT_KY = [iso(SAP_LUC - 1200) + ' DANG_NGHE', iso(SAP_LUC - 600) + ' Tin nhóm mẫu ' + CAU_GIA, iso(SAP_LUC + 120) + ' DANG_NHAP_OK', iso(SAP_LUC + 180) + ' DANG_NGHE']


def hai_gio(t):
    """Dữ liệu <Binary> của sự kiện 6008 như Windows ghi: hai giờ SYSTEMTIME (giờ máy rồi giờ UTC), mỗi giờ tám số 16 bit byte thấp trước."""
    def st(d):
        return struct.pack('<8H', d.year, d.month, d.isoweekday() % 7, d.day, d.hour, d.minute, d.second, 0).hex().upper()
    u = datetime.datetime.fromtimestamp(t, datetime.timezone.utc)
    return st(u + datetime.timedelta(hours=7)) + st(u)


# hai sự kiện của cùng một lần sập (41 và 6008), như wevtutil in ra; chỉ 6008 mang dấu "còn chạy"
XML = ''.join("<Event xmlns='http://schemas.microsoft.com/win/2004/08/events/event'><System><Provider Name='%s'/><EventID>%d</EventID>"
              "<TimeCreated SystemTime='%s'/></System>%s</Event>" % (ten, ma, iso(t).replace('.000Z', '.1234567Z'), them)
              for ten, ma, t, them in (('Microsoft-Windows-Kernel-Power', 41, SAP_LUC, ''),
                                       ('EventLog', 6008, SAP_LUC + 3, '<EventData><Data>12:55:00</Data><Data>01/01/2027</Data><Binary>%s</Binary></EventData>' % hai_gio(SONG))))
SAP_RA = [{'luc': SONG, 'phut': 8}]      # tắt từ dấu "còn chạy" của Windows tới mốc DANG_NGHE kế tiếp: 480 giây
# ---- thẻ Chất lượng phải ra từ các sổ trên ----
C1 = {'luc': NOW - 600, 'kq': 'nghi_sot', 'dk': ['Xã Mẫu Đông', 'Ấp Mẫu 3', 'loại phiếu cân, ảnh', 'ngày 30/12/2026', 'số 145, ••• 678'],
      'ma': 'anh:a1, giay:g2, anh:a3, giay:g4, anh:a5 và 4 mục nữa'}
C2 = {'luc': NOW - 3 * 3600, 'kq': 'sai_roi', 'dk': ['Trợ lý hiểu sai câu hỏi'], 'ma': '1798790000000'}
C3 = {'luc': NOW - 2 * 86400, 'kq': 'nghi_sot', 'dk': ['nơi gõ “bvtv (khoá đã che)”'], 'ma': 'giay:g9'}
C4 = {'luc': NOW - 3 * 86400, 'kq': 'sai_roi', 'dk': ['Dữ liệu ghi sai'], 'ma': '1798540000000'}
L1 = {'ma': '1798790000000', 'dk': ['Trợ lý hiểu sai câu hỏi'], 'mo': NOW - 3 * 3600, 'sua': 0}
L2 = {'ma': '1798540000000', 'dk': ['Dữ liệu ghi sai'], 'mo': NOW - 3 * 86400, 'sua': NOW - 3600}
L3 = {'ma': 'ma la ••• 678', 'dk': ['Chưa phân loại'], 'mo': NOW - 10 * 86400, 'sua': 0}
CL_RA = {'ngay': {'so': {'nghi_sot': 1, 'sai_roi': 1, 'loi_mo': 2, 'loi_sua': 1, 'may_sap': 1, 'phut_tat': 8}, 'cau': [C1, C2], 'loi': [L1, L2, L3], 'sap': SAP_RA},
         'tuan': {'so': {'nghi_sot': 2, 'sai_roi': 2, 'loi_mo': 2, 'loi_sua': 1, 'may_sap': 1, 'phut_tat': 8}, 'cau': [C1, C2, C3, C4], 'loi': [L1, L2, L3], 'sap': SAP_RA}}
# tệp máy chủ ghi cho bàn được xem, và bản bàn đưa lên trang sau khi lọc (bỏ v, thêm giờ ghi vào thẻ Chất lượng)
TEP = {'v': 1, 'luc': NOW, 'duoc': True, 'tt': 'nghe', 'tu': 0, 'kiem': NOW - 30, 'lam': '', 'han_muc': HM_RA, 'chat_luong': CL_RA}
RA_BAN = dict({k: v for k, v in TEP.items() if k != 'v'}, chat_luong=dict(CL_RA, luc=NOW))


def jsonl(ds):
    return ''.join(json.dumps(d, ensure_ascii=False) + '\n' for d in ds) + '{dòng hỏng\n'


def khong_tien(j):
    """Tệp của bàn được xem màn mà không được xem chi phí: không có han_muc."""
    return {k: v for k, v in j.items() if k != 'han_muc'}


class TlzQuyTac(unittest.TestCase):
    def test_che_khoa_va_day_so_dai(self):
        self.assertEqual(mien.tlz_che('Gọi 0100 000 678 nhé'), 'Gọi ••• 678 nhé')
        self.assertEqual(mien.tlz_che('Lỗi ' + KHOA_GIA + ' hết'), 'Lỗi (khoá đã che) hết')
        self.assertEqual(mien.tlz_che(12345678901), '••• 901')
        for con_nguyen in ('ngày 31/12/2026', 'ngày 31-12-2026', 'cân 1.200.000 kg', 'mã 20261231'):      # ngày và số ngắn hơn 9 chữ số còn nguyên
            self.assertEqual(mien.tlz_che(con_nguyen), con_nguyen)
        self.assertEqual(mien.tlz_che('a\x00b\nc\x7f'), 'a b c')
        self.assertEqual(mien.tlz_che('x' * 100, 10), 'x' * 10)

    def test_so_lan_goi_va_tien_hom_nay_theo_tung_khoa(self):
        self.assertEqual(mien.tlz_khoa_hom_nay(SO_TIEN + [{'t': iso(NOW - 10), 'usd': float('nan')}], NOW), KHOA_RA)
        self.assertEqual(mien.tlz_khoa_hom_nay([], NOW), [{'ten': 'Khoá chính chủ', 'lan': 0, 'usd': 0}, {'ten': 'Khoá thử', 'lan': 0, 'usd': 0}])
        # sang ngày mới theo giờ Việt Nam (17:00 UTC): các dòng hôm nay thành hôm qua
        self.assertEqual([x['lan'] for x in mien.tlz_khoa_hom_nay(SO_TIEN, DAU_NGAY + 86400)], [0, 0])

    def test_tinh_trang(self):
        nen = {'kiem_luc': iso(NOW - 30), 'co_tien_trinh': True}
        tt = lambda **k: mien.tlz_tinh_trang(dict(nen, **k), NOW)      # noqa: E731
        self.assertEqual(tt(trang_thai='DANG_NGHE', dang_nghe=True), {'tt': 'nghe', 'tu': 0, 'kiem': NOW - 30, 'lam': ''})
        self.assertEqual(tt(trang_thai='KICKOUT', dang_nghe=False, dang_mat=True, mat_tu_giay=NOW - 1745),
                         {'tt': 'mat', 'tu': NOW - 1745, 'kiem': NOW - 30, 'lam': 'Cần quét mã QR bằng Zalo trên điện thoại của trợ lý.'})
        self.assertEqual(tt(trang_thai='KHONG_CHAY', dang_nghe=False, khong_chay_tu=NOW - 300),
                         {'tt': 'tat', 'tu': NOW - 300, 'kiem': NOW - 30, 'lam': 'Cần chạy lại trợ lý trên máy của công ty.'})
        chua_ro = {'tt': '', 'tu': 0, 'kiem': NOW - 30, 'lam': 'Máy công ty chưa kiểm được trợ lý.'}
        self.assertEqual(tt(trang_thai='KHONG_RO', dang_nghe=False, dang_mat=False), chua_ro)
        self.assertEqual(tt(trang_thai='DANG_NGHE', dang_nghe='true'), chua_ro)                    # không đúng kiểu thì không coi là đang nghe
        for xau in (NOW + 100, 'x', None, True, -5):                                               # mốc ở tương lai hay không phải số: không nêu từ lúc nào
            self.assertEqual(tt(trang_thai='KICKOUT', dang_mat=True, mat_tu_giay=xau)['tu'], 0, xau)
        # phần canh ngừng ghi quá 5 phút, hay tệp thiếu, hỏng: chưa rõ, không nói trợ lý đang nghe
        self.assertEqual(mien.tlz_tinh_trang({'kiem_luc': iso(NOW - 301), 'dang_nghe': True}, NOW), dict(chua_ro, kiem=NOW - 301))
        self.assertEqual(mien.tlz_tinh_trang({'kiem_luc': iso(NOW - 300), 'dang_nghe': True}, NOW)['tt'], 'nghe')
        for xau in (None, [], {}, 'x', {'kiem_luc': 'hôm qua', 'dang_nghe': True}):
            self.assertEqual(mien.tlz_tinh_trang(xau, NOW), dict(chua_ro, kiem=0), xau)

    def test_su_kien_windows_va_dau_con_chay_trong_6008(self):
        self.assertEqual(mien.tlz_su_kien(XML), [(SAP_LUC, None), (SAP_LUC + 3, SONG)])
        hong = XML.replace(hai_gio(SONG), hai_gio(SONG)[:32] + 'FFFF' * 8)      # giờ thứ hai không phải một giờ hợp lệ
        for xau in (hong, XML.replace(hai_gio(SONG), hai_gio(SONG)[:40]), XML.replace('<Binary>', '<Binary>zz')):
            self.assertEqual(mien.tlz_su_kien(xau), [(SAP_LUC, None), (SAP_LUC + 3, None)])
        self.assertEqual((mien.tlz_su_kien(''), mien.tlz_su_kien(None), mien.tlz_su_kien('<Event >không có giờ</Event>')), ([], [], []))

    def test_may_sap_va_so_phut_tro_ly_tat(self):
        b1, b2, b0 = SAP_LUC, NOW - 1800, NOW - 9 * 86400
        dong = ['rác không có giờ'] + NHAT_KY + [iso(b2 - 240) + ' Tin nhóm mẫu']
        k = lambda *b: [(x, None) for x in b]      # noqa: E731  (sự kiện không kèm dấu "còn chạy" của Windows)
        self.assertEqual(mien.tlz_sap(k(b2, b1 + 3, b1, b0), dong, NOW),
                         [{'luc': b2 - 240, 'phut': 34},      # chưa nghe lại: tính tới bây giờ
                          {'luc': b1 - 600, 'phut': 13},      # hai sự kiện cách nhau 3 giây là một lần sập; tắt từ dòng nhật ký cuối trước đó
                          {'luc': b0}])                       # không còn dòng nhật ký nào trước lần này: không ghi số phút
        self.assertEqual(mien.tlz_sap([], dong, NOW), [])
        self.assertEqual(mien.tlz_sap(k(b1), [], NOW), [{'luc': b1}])
        self.assertEqual(mien.tlz_sap([(b1, SONG)], [], NOW), [{'luc': b1}])      # nhật ký của trợ lý không phủ tới: có dấu của Windows cũng không ghi số phút
        # dấu "còn chạy" của Windows muộn hơn dòng nhật ký cuối thì tính từ dấu đó; dấu sớm hơn, hay không trước lúc máy bật lại, thì không dùng
        self.assertEqual(mien.tlz_sap(mien.tlz_su_kien(XML), NHAT_KY, NOW), SAP_RA)
        for bo in (b1 - 900, b1, b1 + 1):
            self.assertEqual(mien.tlz_sap([(b1, None), (b1 + 3, bo)], NHAT_KY, NOW), [{'luc': b1 - 600, 'phut': 13}], bo)
        # máy sập hai lần liền mà trợ lý chưa nghe lại: lần trước tính tới lúc lần sau bắt đầu tắt, không phút nào tính hai lần (cả hai lần là 72 phút)
        c1, c2 = NOW - 7200, NOW - 3600
        nk = [iso(c1 - 600) + ' DANG_NGHE', iso(c2 + 600) + ' DANG_NGHE']
        self.assertEqual(mien.tlz_sap([(c1, c1 - 120), (c2, c2 - 300)], nk, NOW), [{'luc': c2 - 300, 'phut': 15}, {'luc': c1 - 120, 'phut': 57}])
        # lần sau không có dấu của Windows: máy còn chạy lúc nó bật lại sau lần trước, nên tính từ đó
        self.assertEqual(mien.tlz_sap([(c1, c1 - 120), (c2, None)], nk, NOW), [{'luc': c1, 'phut': 70}, {'luc': c1 - 120, 'phut': 2}])

    def test_the_chat_luong_chi_co_so_do_duoc_va_khong_lo_cau_hoi(self):
        kq = mien.tlz_chat_luong(NGHI_SOT, BAO_SAI, SAP_RA, NOW)
        self.assertEqual(kq, CL_RA)
        for ky in kq.values():      # trợ lý chưa ghi từng câu trả lời: ba số này không có, không ghi số 0
            self.assertEqual(set(ky['so']) & {'cau_hoi', 'tra_dung', 'chua_co'}, set())
        chu = json.dumps(kq, ensure_ascii=False)
        for x in KIN:
            self.assertNotIn(x, chu, x)
        # không đọc được sổ sự kiện Windows: không có số máy sập, không ghi số 0
        khong = mien.tlz_chat_luong(NGHI_SOT, BAO_SAI, None, NOW)
        self.assertEqual((set(khong['ngay']), set(khong['ngay']['so'])), ({'so', 'cau', 'loi'}, {'nghi_sot', 'sai_roi', 'loi_mo', 'loi_sua'}))
        rong = {'so': {'nghi_sot': 0, 'sai_roi': 0, 'loi_mo': 0, 'loi_sua': 0, 'may_sap': 0, 'phut_tat': 0}, 'cau': [], 'loi': [], 'sap': []}
        self.assertEqual(mien.tlz_chat_luong([], [], [], NOW), {'ngay': rong, 'tuan': rong})
        # sổ nào trợ lý chưa tạo thì số đếm lấy từ sổ đó vắng, không ghi số 0; các số khác vẫn đủ
        self.assertEqual(mien.tlz_chat_luong(None, None, SAP_RA, NOW)['ngay'], {'so': {'may_sap': 1, 'phut_tat': 8}, 'cau': [], 'loi': [], 'sap': SAP_RA})
        self.assertEqual(mien.tlz_chat_luong(NGHI_SOT, None, None, NOW)['tuan']['so'], {'nghi_sot': 2})
        self.assertEqual(mien.tlz_chat_luong(None, BAO_SAI, None, NOW)['tuan']['so'], {'sai_roi': 2, 'loi_mo': 2, 'loi_sua': 1})
        # có lần sập không rõ trợ lý tắt bao lâu: còn số lần, không có tổng số phút
        self.assertEqual(mien.tlz_chat_luong(None, None, SAP_RA + [{'luc': NOW - 7200}], NOW)['ngay']['so'], {'may_sap': 2})
        # danh sách gửi sang bàn có trần, số đếm thì đủ
        nhieu = mien.tlz_chat_luong([dict(NGHI_SOT[0], luc=iso(NOW - 60 * i)) for i in range(1, 71)], [], [], NOW)['ngay']
        self.assertEqual((nhieu['so']['nghi_sot'], len(nhieu['cau']), nhieu['cau'][0]['luc']), (70, mien.TLZ_DS, NOW - 60))


class TlzMayChu(unittest.TestCase):
    def setUp(self):
        self.goc = tempfile.mkdtemp(dir=TMP)
        self.zalo, self.kho, self.lenh = os.path.join(self.goc, 'zalo'), os.path.join(self.goc, 'Kho'), []
        self.bang, self.phu = os.path.join(self.goc, 'zalo-nguoi.json'), {}      # bảng nối của máy chủ; cung_nguoi: bàn phụ -> bàn chính
        self.noi([CHU])
        os.makedirs(self.zalo)
        for ban in ('SepMau', 'NvMau'):
            os.makedirs(os.path.join(self.kho, 'Nhan-vien', ban, '_hop-thu'))
        os.makedirs(os.path.join(self.kho, 'Nhan-vien', 'ChuaCoHop'))
        for vat, ten, moi in ((TZ, 'TLZ_THU_MUC', self.zalo), (TZ, 'KHO', self.kho), (mc.han_muc_api, 'HM_TEP', os.path.join(self.zalo, 'han-muc-api.json')),
                              (mc.zalo_bot, 'ZB_NGUOI', self.bang), (TZ.tai_lieu, 'CHINH', lambda ban: self.phu.get(ban, ban)),
                              (TZ.tai_lieu, 'SEP', lambda ban: ban == 'SepMau'), (TZ.may_tinh, 'WIN', True),
                              (TZ.may_tinh, '_lenh', lambda a, **k: self.lenh.append(a) or XML)):
            self.addCleanup(setattr, vat, ten, getattr(vat, ten))
            setattr(vat, ten, moi)
        self.addCleanup(lambda cu=dict(TZ.TLZ): (TZ.TLZ.clear(), TZ.TLZ.update(cu)))
        TZ.TLZ.update(ghi={}, sk=(0, None), khoa=(None, None))

    def noi(self, ds):
        """Ghi bảng nối zalo-nguoi.json của máy chủ; None: bảng không còn."""
        if ds is None:
            os.remove(self.bang)
        else:
            viet(self.bang, json.dumps({'nguoi': ds}, ensure_ascii=False))

    def dat(self, ten, nd):
        viet(os.path.join(self.zalo, ten), nd if isinstance(nd, str) else json.dumps(nd, ensure_ascii=False))

    def canh(self, kiem, **k):
        self.dat('trang-thai-dang-nhap.json', dict({'kiem_luc': iso(kiem), 'trang_thai': 'DANG_NGHE', 'dang_nghe': True, 'co_tien_trinh': True}, **k))

    def dat_du(self):
        self.canh(NOW - 30)
        self.dat('han-muc-api.json', HAN_MUC)
        self.dat('ai-chi-phi.jsonl', jsonl(SO_TIEN))
        self.dat('nghi-sot.jsonl', jsonl(NGHI_SOT))
        self.dat('bao-sai.jsonl', jsonl(BAO_SAI))
        self.dat('nhat-ky.log', '\n'.join(NHAT_KY) + '\n')

    def duong(self, ban):
        return os.path.join(self.kho, 'Nhan-vien', ban, '_hop-thu', 'tro-ly-zalo.json')

    def tep(self, ban):
        if not os.path.exists(self.duong(ban)):
            return None
        with open(self.duong(ban), encoding='utf-8') as f:
            return json.load(f)

    def test_chi_ban_duoc_xem_co_tep_va_thu_muc_tro_ly_khong_bi_ghi(self):
        self.dat_du()
        truoc = {t: (os.stat(os.path.join(self.zalo, t)).st_size, os.stat(os.path.join(self.zalo, t)).st_mtime_ns) for t in os.listdir(self.zalo)}
        TZ.tlz_ghi(NOW, ['SepMau', 'NvMau', 'ChuaCoHop', 'KhongCoBan'])
        self.assertEqual(self.tep('SepMau'), TEP)
        self.assertIsNone(self.tep('NvMau'))                                                       # bàn nhân viên không có tệp
        self.assertFalse(os.path.exists(os.path.join(self.kho, 'Nhan-vien', 'ChuaCoHop', '_hop-thu')))      # bàn chưa có hộp thư: không tự tạo
        with open(self.duong('SepMau'), encoding='utf-8') as f:
            chu = f.read()
        for x in KIN:      # câu hỏi, câu trả lời, tên người báo, uid, số điện thoại, chuỗi giống khoá: không đi ra khỏi lượt đọc
            self.assertNotIn(x, chu, x)
        self.assertEqual({t: (os.stat(os.path.join(self.zalo, t)).st_size, os.stat(os.path.join(self.zalo, t)).st_mtime_ns) for t in os.listdir(self.zalo)}, truoc)
        # sổ sự kiện Windows: hỏi đúng hai mã 41 và 6008 của 8 ngày qua, chỉ đọc
        self.assertEqual(self.lenh, [['wevtutil', 'qe', 'System', '/q:' + TZ.TLZ_SK_HOI, '/f:xml', '/c:200']])
        for x in ("Provider[@Name='Microsoft-Windows-Kernel-Power'] and (EventID=41)", "Provider[@Name='EventLog'] and (EventID=6008)", '<= 691200000'):
            self.assertIn(x, TZ.TLZ_SK_HOI)
        TZ.tlz_ghi(NOW)      # không nêu bàn: lấy danh sách bàn của máy chủ; bàn mẫu của khung không có trong kho tạm này nên không ghi gì thêm
        self.assertEqual(self.tep('SepMau')['luc'], NOW)

    def test_khong_doi_thi_khong_ghi_lai_qua_nam_phut_thi_ghi(self):
        self.dat_du()
        dem, that = [], mien.tlz_khoa_hom_nay
        self.addCleanup(setattr, mien, 'tlz_khoa_hom_nay', that)
        mien.tlz_khoa_hom_nay = lambda d, n: dem.append(n) or that(d, n)
        TZ.tlz_ghi(NOW, ['SepMau'])
        self.canh(NOW + 30)                                      # phần canh ghi lại mỗi phút: chỉ giờ kiểm đổi
        TZ.tlz_ghi(NOW + 60, ['SepMau'])
        self.assertEqual((self.tep('SepMau')['luc'], self.tep('SepMau')['kiem']), (NOW, NOW - 30))      # không ghi lại
        self.canh(NOW + 290)
        TZ.tlz_ghi(NOW + 300, ['SepMau'])                        # quá năm phút: ghi lại để bàn biết số liệu còn mới
        self.assertEqual((self.tep('SepMau')['luc'], self.tep('SepMau')['kiem']), (NOW + 300, NOW + 290))
        self.canh(NOW + 315, trang_thai='KICKOUT', dang_nghe=False, dang_mat=True, mat_tu_giay=NOW + 310)
        TZ.tlz_ghi(NOW + 320, ['SepMau'])                        # nội dung đổi: ghi ngay
        j = self.tep('SepMau')
        self.assertEqual((j['luc'], j['tt'], j['tu'], j['lam']), (NOW + 320, 'mat', NOW + 310, 'Cần quét mã QR bằng Zalo trên điện thoại của trợ lý.'))
        os.remove(self.duong('SepMau'))
        TZ.tlz_ghi(NOW + 330, ['SepMau'])                        # tệp bị mất: ghi lại dù không có gì đổi
        self.assertEqual(self.tep('SepMau')['luc'], NOW + 330)
        # sổ tiền không đổi thì không đọc lại; sổ có thêm dòng, hay sang giờ mới, thì đọc lại. Sổ sự kiện Windows hỏi lại sau một giờ
        self.assertEqual((len(dem), len(self.lenh)), (1, 1))
        with open(os.path.join(self.zalo, 'ai-chi-phi.jsonl'), 'a', encoding='utf-8') as f:
            f.write(json.dumps({'t': iso(NOW + 335), 'viec': 'tro_ly', 'usd': 0.3}) + '\n')
        TZ.tlz_ghi(NOW + 340, ['SepMau'])
        self.assertEqual(self.tep('SepMau')['han_muc']['hom_nay_khoa'][0], {'ten': 'Khoá chính chủ', 'lan': 4, 'usd': 0.51})
        TZ.tlz_ghi(NOW + 3600, ['SepMau'])
        self.assertEqual((len(dem), len(self.lenh)), (3, 2))

    def test_ban_mat_quyen_thi_tep_bi_de_mot_lan(self):
        self.dat_du()
        self.noi([KHAC])      # không bàn nào là của chủ: bàn của chủ luôn được xem, bài ở test_so_tien_chi_toi_ban_cua_chu_theo_bang_noi
        TZ.tlz_ghi(NOW, ['SepMau', 'NvMau'])
        TZ.tai_lieu.SEP = lambda ban: ban == 'NvMau'             # sơ đồ người đổi: người quyền cao nhất là bàn khác
        TZ.tlz_ghi(NOW + 60, ['SepMau', 'NvMau'])
        self.assertEqual(self.tep('SepMau'), {'v': 1, 'luc': NOW + 60, 'duoc': False})
        self.assertEqual(self.tep('NvMau'), khong_tien(dict(TEP, luc=NOW + 60)))      # bàn mới có quyền cao nhất không tự được xem chi phí
        TZ.tlz_ghi(NOW + 120, ['SepMau', 'NvMau'])
        self.assertEqual(self.tep('SepMau')['luc'], NOW + 60)    # chỉ đè một lần
        TZ.tai_lieu.SEP = lambda ban: 1 / 0                      # không xét được quyền: coi như không bàn nào được xem
        TZ.tlz_ghi(NOW + 180, ['SepMau', 'NvMau'])
        self.assertEqual(self.tep('NvMau'), {'v': 1, 'luc': NOW + 180, 'duoc': False})
        TZ.tai_lieu.SEP = lambda ban: ban == 'SepMau'            # có quyền lại: tệp đủ nội dung lại
        TZ.tlz_ghi(NOW + 240, ['SepMau', 'NvMau'])
        self.assertEqual(self.tep('SepMau'), khong_tien(dict(TEP, luc=NOW + 240)))

    def test_so_tien_chi_toi_ban_cua_chu_theo_bang_noi(self):
        """Luật chủ 01/01/2027: chỉ chủ xem chi phí, theo tài khoản đã xác minh. Hai bàn cùng quyền cao nhất: bàn ghi ở dòng có chu: true của bảng nối
        có han_muc, bàn kia có tệp mà không có số tiền nào."""
        self.dat_du()
        TZ.tai_lieu.SEP = lambda ban: ban in ('SepMau', 'NvMau')
        self.noi([CHU, KHAC])
        TZ.tlz_ghi(NOW, ['SepMau', 'NvMau'])
        self.assertEqual((self.tep('SepMau'), self.tep('NvMau')), (TEP, khong_tien(TEP)))
        with open(self.duong('NvMau'), encoding='utf-8') as f:
            chu = f.read()
        for x in ('han_muc', 'usd', 'con_lai', 'so_du', 'hom_nay', 'khoa_thu', 'Khoá', '487.6', '0.21', '1.61'):
            self.assertNotIn(x, chu, x)
        with open(self.duong('SepMau'), encoding='utf-8') as f:      # uid và tên trong bảng nối không vào tệp của bàn nào
            chu += f.read()
        for x in (UID_CHU, UID_KHAC, TEN_GIA):
            self.assertNotIn(x, chu, x)
        # không có dòng chủ, dòng chủ không ghi bàn, cờ không đúng là true, bàn ghi gần giống tên bàn, uid trùng hay không phải số, bảng không còn:
        # không bàn nào có số tiền, tệp đang có số tiền bị ghi lại không có ngay lượt đó
        xau = ([], [KHAC], [dict(CHU, ban='')], [{k: v for k, v in CHU.items() if k != 'ban'}], [dict(CHU, chu=1)], [dict(CHU, chu='true')],
               [dict(CHU, ban='Sep')], [dict(CHU, ban='SepMau-2')], [dict(CHU, ban='Sep Mau')], [CHU, dict(KHAC, uid=UID_CHU)], [dict(CHU, uid='chu')], None)
        for i, bang in enumerate(xau, 1):
            self.noi([CHU, KHAC])
            TZ.tlz_ghi(NOW + 10 * i, ['SepMau', 'NvMau'])
            self.assertEqual(self.tep('SepMau')['han_muc'], HM_RA)
            self.noi(bang)
            TZ.tlz_ghi(NOW + 10 * i + 1, ['SepMau', 'NvMau'])
            self.assertEqual((self.tep('SepMau'), self.tep('NvMau')), (khong_tien(dict(TEP, luc=NOW + 10 * i + 1)), khong_tien(TEP)), bang)
        # sửa bảng là có hiệu lực ngay lượt sau; chữ hoa thường và khoảng trắng thừa quanh tên bàn không tính
        self.noi([dict(CHU, ban=' nvmau ')])
        TZ.tlz_ghi(NOW + 200, ['SepMau', 'NvMau'])
        self.assertEqual((self.tep('SepMau'), self.tep('NvMau')), (khong_tien(dict(TEP, luc=NOW + 121)), dict(TEP, luc=NOW + 200)))
        # máy thứ hai của chính chủ (cung_nguoi) cũng là bàn của chủ, dù bảng nối ghi bàn chính hay bàn phụ
        self.phu = {'SepMau': 'NvMau'}
        TZ.tlz_ghi(NOW + 210, ['SepMau', 'NvMau'])
        self.assertEqual((self.tep('SepMau'), self.tep('NvMau')), (dict(TEP, luc=NOW + 210), dict(TEP, luc=NOW + 200)))
        self.noi([CHU])
        TZ.tlz_ghi(NOW + 220, ['SepMau', 'NvMau'])
        self.assertEqual((self.tep('SepMau'), self.tep('NvMau')), (dict(TEP, luc=NOW + 210), dict(TEP, luc=NOW + 200)))
        # bàn của chủ mà sơ đồ người không ghi là quyền cao nhất (máy thật 02/01/2027: chủ ngồi bàn thường): vẫn có tệp đủ, có số tiền
        TZ.tai_lieu.SEP = lambda ban: ban == 'SepMau'
        TZ.tlz_ghi(NOW + 230, ['SepMau', 'NvMau'])
        self.assertEqual(self.tep('NvMau'), dict(TEP, luc=NOW + 200))
        TZ.tai_lieu.SEP = lambda ban: 1 / 0                      # không xét được quyền: bàn của chủ vẫn xem, bàn khác bị đè
        self.noi([dict(CHU, ban='NvMau')])
        self.phu = {}
        TZ.tlz_ghi(NOW + 240, ['SepMau', 'NvMau'])
        self.assertEqual((self.tep('SepMau'), self.tep('NvMau')), ({'v': 1, 'luc': NOW + 240, 'duoc': False}, dict(TEP, luc=NOW + 200)))
        self.noi([KHAC])                                          # bỏ cờ chủ: bàn không có quyền mất màn ngay lượt sau
        TZ.tlz_ghi(NOW + 250, ['SepMau', 'NvMau'])
        self.assertEqual(self.tep('NvMau'), {'v': 1, 'luc': NOW + 250, 'duoc': False})

    def test_may_khong_co_thu_muc_tro_ly(self):
        TZ.TLZ_THU_MUC = os.path.join(self.goc, 'khong-co')
        self.assertIsNone(TZ.noi_dung(NOW))
        TZ.tlz_ghi(NOW, ['SepMau', 'NvMau'])
        self.assertEqual((self.tep('SepMau'), self.tep('NvMau')), (None, None))
        viet(self.duong('SepMau'), json.dumps(TEP))              # tệp còn lại từ trước: đè để màn không hiện số cũ mãi
        TZ.tlz_ghi(NOW + 60, ['SepMau'])
        self.assertEqual(self.tep('SepMau'), {'v': 1, 'luc': NOW + 60, 'duoc': False})

    def test_phan_nao_thieu_hay_hong_thi_phan_do_vang(self):
        # thư mục của trợ lý chưa có sổ nào: tình trạng chưa rõ, chưa có số tiền, thẻ Chất lượng chỉ có số lần máy sập đọc từ Windows.
        # Sổ nghi sót, sổ báo sai chưa có thì không có số đếm, không ghi 0; chưa có nhật ký thì không rõ trợ lý tắt bao lâu, không có tổng số phút
        nd = TZ.noi_dung(NOW)
        self.assertEqual({k: nd[k] for k in ('duoc', 'tt', 'tu', 'kiem', 'lam', 'han_muc')},
                         {'duoc': True, 'tt': '', 'tu': 0, 'kiem': 0, 'lam': 'Máy công ty chưa kiểm được trợ lý.', 'han_muc': {'co': False}})
        self.assertEqual(nd['chat_luong']['ngay'], {'so': {'may_sap': 1}, 'cau': [], 'loi': [], 'sap': [{'luc': SAP_LUC}]})
        # không hỏi được sổ sự kiện, hay không phải Windows: không có số máy sập
        for win, tra in ((True, None), (False, XML)):
            TZ.TLZ['sk'] = (0, None)
            TZ.may_tinh.WIN, TZ.may_tinh._lenh = win, lambda a, **k: tra
            self.assertEqual(TZ.noi_dung(NOW)['chat_luong']['ngay']['so'], {}, win)
        # trợ lý đã tạo sổ mà sổ còn trống: số 0 là số đo được
        self.dat('nghi-sot.jsonl', '')
        self.dat('bao-sai.jsonl', '')
        self.assertEqual(TZ.noi_dung(NOW)['chat_luong']['ngay']['so'], {'nghi_sot': 0, 'sai_roi': 0, 'loi_mo': 0, 'loi_sua': 0})
        # tệp canh hỏng hay quá to: chưa rõ; có số tiền mà chưa có sổ tiền: không có số theo khoá
        self.dat('han-muc-api.json', HAN_MUC)
        for xau in ('{hỏng', '[1, 2]', ' ' * (TZ.TLZ_JSON + 10)):
            self.dat('trang-thai-dang-nhap.json', xau)
            nd = TZ.noi_dung(NOW)
            self.assertEqual((nd['tt'], nd['han_muc']['con_lai'], nd['han_muc']['hom_nay_khoa']), ('', 14.0, None), xau[:10])
        # một phần ném lỗi: phần đó vắng, hai phần kia còn
        self.dat_du()
        self.addCleanup(setattr, mc.han_muc_api, 'hm_api', mc.han_muc_api.hm_api)
        mc.han_muc_api.hm_api = lambda: 1 / 0
        nd = TZ.noi_dung(NOW)
        self.assertEqual((nd['tt'], 'han_muc' in nd, nd['chat_luong']['ngay']['so']['nghi_sot']), ('nghe', False, 1))


class TlzBan(unittest.TestCase):
    def setUp(self):
        self.goc = tempfile.mkdtemp(dir=TMP)

    def ghi(self, j):
        """Mỗi lần một thư mục bàn mới: bàn nhớ bản đã lọc theo giờ sửa và cỡ của tệp."""
        d = tempfile.mkdtemp(dir=self.goc)
        viet(os.path.join(d, '_hop-thu', 'tro-ly-zalo.json'), j if isinstance(j, str) else json.dumps(j, ensure_ascii=False))
        return d

    def test_tep_may_chu_ghi_len_trang_du_va_dung(self):
        self.assertEqual(tzb.xem(self.ghi(TEP), NOW + 60), RA_BAN)

    def test_khong_duoc_xem_hay_tep_hong_thi_khong_co_gi(self):
        for xau in ({'v': 1, 'luc': NOW, 'duoc': False}, dict(TEP, duoc='true'), {k: v for k, v in TEP.items() if k != 'duoc'}, [TEP], 'x', '{hỏng', '',
                    '[' * 100000, json.dumps(dict(TEP, la='x' * tzb.TOI_DA))):
            self.assertIsNone(tzb.xem(self.ghi(xau), NOW), str(xau)[:30])
        self.assertIsNone(tzb.xem(tempfile.mkdtemp(dir=self.goc), NOW))      # bàn không có tệp

    def test_may_chu_ngung_ghi_thi_tinh_trang_la_chua_ro(self):
        d = self.ghi(TEP)
        self.assertEqual(tzb.xem(d, NOW + tzb.CU)['tt'], 'nghe')
        cu = tzb.xem(d, NOW + tzb.CU + 1)
        self.assertEqual((cu['tt'], cu['tu'], cu['lam']), ('', 0, 'Máy công ty chưa gửi tình trạng mới.'))
        self.assertEqual((cu['han_muc'], cu['chat_luong']), (RA_BAN['han_muc'], RA_BAN['chat_luong']))      # số đã có thì còn, kèm giờ cập nhật
        self.assertEqual(tzb.xem(d, NOW + 60)['tt'], 'nghe')      # bản nhớ không bị sửa

    def test_loc_lai_truoc_khi_dua_len_trang(self):
        xau = {'v': 1, 'luc': NOW, 'duoc': True, 'tt': '<b>', 'tu': 'x', 'kiem': float('inf'), 'lam': 'y' * 500, 'la': CAU_GIA,
               'han_muc': {'co': True, 'con_lai': -2.5, 'so_du_moc': 'x', 'muc': '<script>', 'bao_duoi': None, 'ngung_duoi': True, 'hom_nay': 1e12, 'du_bao_het_sau_ngay': -1,
                           'het_han': 'mai', 'luc': [], 'hom_nay_viec': [{'ten': 'T' * 99, 'usd': 'x'}, 'rác'] + [{'ten': 'V', 'usd': 1}] * 20,
                           'hom_nay_khoa': [{'ten': 'K', 'lan': 2.9, 'usd': 1}] * 9, 'khoa_thu': {'con_lai': 'x', 'muc': 1, 'khoa': KHOA_GIA}, 'khoa': KHOA_GIA},
               'chat_luong': {'la': CAU_GIA, 'tuan': 'rác',
                              'ngay': {'so': {'nghi_sot': 2, 'sai_roi': 'x', 'loi_mo': True, 'loi_sua': -1, 'may_sap': 1e12, 'cau_hoi': 5, 'la': 9},
                                       'cau': [{'luc': NOW, 'kq': 'nghi_sot', 'dk': ['a' * 200, 5, ''] + ['b'] * 20, 'ma': 'm' * 300, 'hoi': CAU_GIA}, {'luc': NOW, 'kq': 'la', 'dk': ['x']}, 'rác'],
                                       'sap': [{'luc': NOW, 'phut': 'x'}, 5], 'loi': [{'ma': 7, 'dk': 'một chuỗi', 'mo': NOW, 'sua': 'x'}]}}}
        ra = tzb.xem(self.ghi(xau), NOW)
        self.assertEqual({k: ra[k] for k in ('duoc', 'luc', 'tt', 'tu', 'kiem', 'lam')}, {'duoc': True, 'luc': NOW, 'tt': '', 'tu': 0, 'kiem': 0, 'lam': 'y' * 200})
        self.assertEqual(set(ra), {'duoc', 'luc', 'tt', 'tu', 'kiem', 'lam', 'han_muc', 'chat_luong'})
        self.assertEqual(ra['han_muc'], {'co': True, 'con_lai': -2.5, 'so_du_moc': 0, 'muc': 'ok', 'bao_duoi': 0, 'ngung_duoi': 0, 'hom_nay': 0, 'du_bao_het_sau_ngay': None,
                                         'het_han': None, 'luc': None, 'hom_nay_viec': [{'ten': 'T' * 40, 'usd': 0}] + [{'ten': 'V', 'usd': 1}] * 10,
                                         'hom_nay_khoa': [{'ten': 'K', 'lan': 2, 'usd': 1}] * 4, 'khoa_thu': {'con_lai': None, 'muc': 'ok'}})
        self.assertEqual(ra['chat_luong'], {'luc': NOW, 'tuan': None, 'ngay': {
            'so': {'cau_hoi': 5, 'nghi_sot': 2}, 'cau': [{'luc': NOW, 'kq': 'nghi_sot', 'dk': ['a' * 80] + ['b'] * 5, 'ma': 'm' * 120}],
            'sap': [{'luc': NOW}], 'loi': [{'ma': '', 'dk': ['một chuỗi'], 'mo': NOW, 'sua': 0}]}})
        for x in (CAU_GIA, KHOA_GIA):
            self.assertNotIn(x, json.dumps(ra, ensure_ascii=False))
        self.assertEqual(tzb.xem(self.ghi(dict(TEP, han_muc={'co': False, 'con_lai': 5})), NOW)['han_muc'], {'co': False})      # chưa có số liệu: không kèm số nào
        self.assertNotIn('han_muc', tzb.xem(self.ghi({k: v for k, v in TEP.items() if k != 'han_muc'}), NOW))

    def test_trang_thai_cua_ban_chi_co_khoa_khi_duoc_xem(self):
        url = ban_viec_thu(self, 'du-man', trang=False)
        p = os.path.join(giao_dien.S['thu_muc'], '_hop-thu', 'tro-ly-zalo.json')

        def tram_cua_ban():
            with urllib.request.urlopen(urllib.request.Request(url.rstrip('/') + '/api/state', headers={'X-Tram': '1'}), timeout=15) as r:
                return json.loads(r.read().decode('utf-8'))['tram']
        self.assertNotIn('tro_ly_zalo', tram_cua_ban())          # bàn mẫu là bàn nhân viên: không có tệp, không có khoá, không có màn
        luc = int(time.time())
        viet(p, json.dumps(dict(TEP, luc=luc, kiem=luc - 30), ensure_ascii=False))
        z = tram_cua_ban()['tro_ly_zalo']
        self.assertEqual((z['duoc'], z['tt'], z['han_muc']['con_lai'], z['chat_luong']['luc'], z['chat_luong']['ngay']['so']['nghi_sot']), (True, 'nghe', 14.0, luc, 1))
        viet(p, json.dumps(khong_tien(dict(TEP, luc=luc, kiem=luc - 30)), ensure_ascii=False))      # bàn không được xem chi phí: trạng thái không có số tiền nào
        z = tram_cua_ban()['tro_ly_zalo']
        self.assertEqual((z['tt'], 'han_muc' in z, 'usd' in json.dumps(z), z['chat_luong']['ngay']['so']['nghi_sot']), ('nghe', False, False, 1))
        viet(p, json.dumps({'v': 1, 'luc': luc, 'duoc': False}))
        self.assertNotIn('tro_ly_zalo', tram_cua_ban())


class TlzHaiBen(unittest.TestCase):
    """Máy chủ và Bàn Việc không dùng chung mã, chỉ gặp nhau ở tệp trong hộp thư của bàn (tests/mau-hop-thu/README.md)."""

    def test_mau_la_tep_may_chu_ghi_va_ban_doc_du(self):
        with open(MAU, encoding='utf-8') as f:
            mau = json.load(f)
        self.assertEqual(mau, TEP)                               # TlzMayChu đã thấy tlz_ghi ghi ra đúng TEP từ các sổ bịa
        d = tempfile.mkdtemp(dir=TMP)
        os.makedirs(os.path.join(d, '_hop-thu'))
        shutil.copyfile(MAU, os.path.join(d, '_hop-thu', tzb.TEN))
        self.assertEqual(tzb.xem(d, NOW + 60), RA_BAN)

    def test_hai_ben_cung_ten_tep_va_cung_nhip(self):
        self.assertEqual((mien.TLZ_TEN, tzb.TEN), ('tro-ly-zalo.json', 'tro-ly-zalo.json'))
        self.assertIn(tzb.TEN, mien.KENH_HOP_H)                  # cùng mạng thì kênh bàn chở tệp
        self.assertGreaterEqual(tzb.CU, 3 * TZ.TLZ_GIU)          # máy chủ ghi lại mỗi 5 phút; bàn chờ ba lượt rồi mới coi là cũ
        self.assertIn('**/_hop-thu/' + mien.TLZ_TEN, mc.nen.ASK_DENY)      # trợ lý AI của máy chủ không được đọc tệp này


if __name__ == '__main__':
    unittest.main()
