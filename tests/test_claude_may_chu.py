# -*- coding: utf-8 -*-
"""Claude Code của từng bàn, phía máy chủ (spec 025, PR B23-2; quickstart ca 46-57).

Máy chủ đọc khoá claude của _hop-thu\\may-nay.json (lọc theo contracts/may-nay-claude.md mục 1), suy trạng thái tt theo bảng ánh xạ của
contracts/may-chu-claude.md, so email Claude với Gmail chuẩn (chỉ cảnh báo), giữ dấu "đã cấp Claude" của từng bàn (Nhat-ky\\claude-cap.json,
lệnh claude_cap) và gửi dấu xuống ban-nay.json của đúng bàn đó. Email Claude chỉ lên trang điều hành khi có phiên người điều hành; không ra bản
chung, nhật ký, báo cáo, Telegram, cửa MCP. Không thêm mã nào vào mien.VAN_DE (R6): dòng Cần để ý về Claude do máy chủ suy từ khoá claude.
Chạy riêng: python van-phong/test_server.py test_claude_may_chu."""
from unittest import mock

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)

MAU = os.path.join(GOC, 'tests', 'mau-hop-thu', '_hop-thu')
EMAIL_RIENG = 'claude.rieng.an@example.com'      # email Claude riêng của bài này: không bài nào khác ghi chữ này ra đĩa
GMAIL_AN = 'bls.tranthimau@gmail.com'
VAN_DE_GOC = ['cho-lau', 'dong-bo-loi', 'dong-bo-ngoai', 'dong-bo-tat', 'drive-bo-cai-hong', 'drive-can-quan-tri', 'drive-chua-thay-ban',
              'drive-loi-tat-lap', 'drive-sai-tai-khoan', 'drive-tai-hong', 'gui-ket', 'o-day', 'quy-tac-bi-sua', 'trung-sua']
# mã trên main d70c741, cộng hai mã của B46 phần B (tài khoản Drive không phải bls.<tên>, tệp luật công ty bị sửa): không mã nào của Claude


def claude(**doi):
    c = {'co': True, 'ban': '2.1.326', 'dang_nhap': 'co', 'cach': 'claude.ai', 'email': '', 'xac_minh': 'da', 'buoc': 'san-sang', 'loi': ''}
    c.update(doi)
    return c


def lay_state(cookie=None):
    req = urllib.request.Request(BASE + '/api/state', headers={'Cookie': cookie} if cookie else {})
    with urllib.request.urlopen(req, timeout=10) as r:
        raw = r.read().decode('utf-8')
    return raw, json.loads(raw)


def ban_trong(s, ten):
    return next(u for u in s['staff'] if u['name'] == ten)


class _NenKho(unittest.TestCase):
    """Bàn An, Binh của kho tạm có may-nay.json mới (có hay không khoá claude); quét lại để /api/state thấy."""

    def setUp(self):
        self.hop = {}
        for ten in ('An', 'Binh'):
            h = os.path.join(KHO, 'Nhan-vien', ten, hop_thu.TEN)
            if not os.path.isdir(h):
                os.makedirs(h)
                self.addCleanup(shutil.rmtree, h, True)
            self.hop[ten] = h
        self.addCleanup(self.quet)
        self.addCleanup(self.bo, 'An')

    def quet(self):
        cur = srv.walk()
        srv.stats(cur)

    def bo(self, ten):
        for f in ('may-nay.json', 'ban-nay.json'):
            try:
                os.remove(os.path.join(self.hop[ten], f))
            except OSError:
                pass

    def ke(self, ten='An', c=None, **them):
        j = {'v': 1, 'luc': int(time.time()), 'phien_ban': 68, 'may': 'MAY-' + ten.upper(), 'thay': True, 'ly_do': '', 'chan_xoa': True, 'van_de': []}
        if c is not None:
            j['claude'] = c
        j.update(them)
        with open(os.path.join(self.hop[ten], 'may-nay.json'), 'w', encoding='utf-8') as f:
            json.dump(j, f, ensure_ascii=False)
        self.quet()


class LocClaude(unittest.TestCase):
    """Ca 46: lọc khoá claude hỏng hay độc theo luật trường; ca 47-50: so Gmail và cảnh báo; ca 51: bảng ánh xạ tt (B3)."""

    def test_loc_dung_luat_truong(self):
        self.assertEqual(mien.loc_claude({'claude': claude(email='bls.tranthimau@gmail.com')}), claude(email='bls.tranthimau@gmail.com'))
        for j in (None, [], 'x', {}, {'claude': None}, {'claude': []}, {'claude': 'co'}, {'claude': claude(co='true')}, {'claude': claude(co=1)},
                  {'claude': {k: v for k, v in claude().items() if k != 'co'}}):
            self.assertIsNone(mien.loc_claude(j), repr(j))
        dai = 'x' * 10000
        loc = mien.loc_claude({'claude': claude(ban=dai, dang_nhap=dai, cach='<script>', email=dai + '@a.vn', xac_minh=5, buoc='<script>alert(1)</script>',
                                                loi=['mat-mang'], duong='C:\\Users\\An\\.local\\bin\\claude.exe', loginExpiresAt=1, orgName='X')})
        self.assertEqual(set(loc), {'co', 'ban', 'dang_nhap', 'cach', 'email', 'xac_minh', 'buoc', 'loi'})      # khoá lạ bỏ hết
        self.assertEqual((loc['ban'], loc['email'], loc['xac_minh'], loc['buoc'], loc['loi']), ('', '', '', '', ''))
        self.assertEqual(loc['dang_nhap'], 'khong-ro')
        self.assertEqual(loc['cach'], 'khong-ro')
        self.assertLess(len(json.dumps(loc, ensure_ascii=False).encode('utf-8')), 400)

    def test_email(self):
        tot = ('bls.tranthimau@gmail.com', 'a@b.vn', 'Nguoi.Khac+1@cong-ty.com.vn', 'x' * 64 + '@' + 'b' * 50 + '.com')
        xau = ("nhanviend'@gmail.com", 'nhanviend"@gmail.com', '<a>@gmail.com', 'a\\b@gmail.com', 'a b@gmail.com', 'a@@gmail.com', 'a@gmail', '@gmail.com',
               'a@', 'a@b_c.com', 'x' * 65 + '@gmail.com', 'a@' + 'b' * 101 + '.com', 'nhanviend\x01@gmail.com', 'nhânviênd@gmail.com', 5, None, True)
        for e in tot:
            self.assertEqual(mien.loc_claude({'claude': claude(email=e)})['email'], e, e)
        for e in xau:
            self.assertEqual(mien.loc_claude({'claude': claude(email=e)})['email'], '', repr(e))

    def test_ban_buoc_loi_cach(self):
        for b in ('2.1.326', '0.0.1', '1234.5678.123456'):
            self.assertEqual(mien.loc_claude({'claude': claude(ban=b)})['ban'], b)
        for b in ('2.1', '2.1.326-beta', ' 2.1.326', '12345.1.1', 2.1, '٢.١.٣', '２.１.３'):          # chữ số Unicode khác không phải số bản
            self.assertEqual(mien.loc_claude({'claude': claude(ban=b)})['ban'], '', repr(b))
        for b in ('tim', 'kiem-may', 'tai', 'kiem-tep', 'cai', 'kiem-sau-cai', 'kiem-dang-nhap', 'dang-dang-nhap', 'san-sang', 'chua-dang-nhap',
                  'chua-kiem-duoc', 'tro-ly-nghi', 'loi-cai', 'khong-ho-tro'):
            self.assertEqual(mien.loc_claude({'claude': claude(buoc=b)})['buoc'], b)
        for l in ('mat-mang', 'bi-chan', 'mang-cham', 'sai-tep', 'o-day', 'cai-hong'):
            self.assertEqual(mien.loc_claude({'claude': claude(loi=l)})['loi'], l)
        self.assertEqual(mien.loc_claude({'claude': claude(loi='la')})['loi'], '')
        for c in ('none', 'claude.ai', 'oauth_token', 'api_key', 'api_key_helper', 'third_party', 'khong-ro'):
            self.assertEqual(mien.loc_claude({'claude': claude(cach=c)})['cach'], c)
        for x in ('da', 'chua', ''):
            self.assertEqual(mien.loc_claude({'claude': claude(xac_minh=x)})['xac_minh'], x)

    def test_so_gmail(self):
        self.assertEqual(mien.so_gmail_claude('BLS.Tran.Thi.Mau@Gmail.com', GMAIL_AN), 'khop')               # ca 47: hoa thường, dấu chấm
        self.assertEqual(mien.so_gmail_claude('nguoi.khac@gmail.com', GMAIL_AN), 'lech')                     # ca 48
        self.assertEqual(mien.so_gmail_claude('bls.tranthimau@gmail.com', ''), 'khong-so')                  # ca 49: bàn chưa có Gmail chuẩn
        self.assertEqual(mien.so_gmail_claude('', GMAIL_AN), 'khong-so')
        loc = mien.loc_claude({'claude': claude(email='nguoi.khac@gmail.com')})
        self.assertEqual(mien.canh_bao_claude(loc, 'lech'), ['lech-gmail'])
        self.assertEqual(mien.canh_bao_claude(loc, 'khop'), [])
        self.assertEqual(mien.canh_bao_claude(loc, 'khong-so'), [])
        for c in ('oauth_token', 'api_key', 'api_key_helper', 'third_party'):                                # ca 50
            self.assertEqual(mien.canh_bao_claude(dict(loc, cach=c), 'khong-so'), ['khong-phai-tai-khoan-claude'], c)
        self.assertEqual(mien.canh_bao_claude(dict(loc, cach='api_key'), 'lech'), ['lech-gmail', 'khong-phai-tai-khoan-claude'])
        self.assertEqual(mien.canh_bao_claude(None, 'khong-so'), [])

    def test_bang_anh_xa_tt(self):
        """Ca 51: mỗi dòng bảng ánh xạ một ca, xét từ trên xuống."""
        ca = [(None, True, 'khong-ro'), (claude(), False, 'khong-ro'),
              (claude(co=False, buoc='khong-ho-tro', loi='mat-mang'), True, 'khong-ho-tro'),
              (claude(co=False, buoc='tai', loi='mat-mang'), True, 'loi-cai'), (claude(co=True, buoc='loi-cai', loi='cai-hong'), True, 'loi-cai'),
              (claude(co=False, buoc='kiem-may'), True, 'dang-cai'), (claude(co=False, buoc='tai'), True, 'dang-cai'),
              (claude(co=False, buoc='kiem-tep'), True, 'dang-cai'), (claude(co=False, buoc='cai'), True, 'dang-cai'),
              (claude(co=False, buoc='kiem-sau-cai'), True, 'dang-cai'),
              (claude(co=False, buoc='tim'), True, 'chua-cai'), (claude(co=False, buoc=''), True, 'chua-cai'),
              (claude(co=False, buoc='san-sang'), True, 'chua-cai'),
              (claude(buoc='tro-ly-nghi'), True, 'tro-ly-nghi'),
              (claude(dang_nhap='khong', buoc='chua-dang-nhap'), True, 'chua-dang-nhap'),
              (claude(dang_nhap='khong', buoc='dang-dang-nhap'), True, 'chua-dang-nhap'),
              (claude(dang_nhap='khong-ro', buoc='chua-kiem-duoc'), True, 'chua-kiem-duoc'),
              (claude(dang_nhap='co'), True, 'da-dang-nhap')]
        for c, moi, tt in ca:
            loc = c if c is None else mien.loc_claude({'claude': c})
            self.assertEqual(mien.tt_claude(loc, moi), tt, (c, moi))

    def test_cap_hop_le(self):
        self.assertTrue(mien.cap_claude_hop_le('An', ['An', 'Binh']))
        for b in ('NhanvienD', '', None, 5, ['An'], 'An/../Binh'):
            self.assertFalse(mien.cap_claude_hop_le(b, ['An', 'Binh']), repr(b))

    def test_can_de_y_claude(self):
        """Ca 55 (phần thuần): mức THAP, chỉ tên bàn, không email; chưa đăng nhập chỉ ở bàn đã đánh dấu."""
        ma = lambda ds: [w['ma'] for w in ds]  # noqa: E731
        self.assertEqual(ma(mien.can_de_y_claude('An', 'loi-cai', False, 'khong-so', [])), ['claude-loi-cai-An'])
        self.assertEqual(ma(mien.can_de_y_claude('An', 'khong-ho-tro', False, 'khong-so', [])), ['claude-khong-ho-tro-An'])
        for tt in ('chua-dang-nhap', 'tro-ly-nghi'):
            self.assertEqual(ma(mien.can_de_y_claude('An', tt, True, 'khong-so', [])), ['claude-chua-dang-nhap-An'], tt)
            self.assertEqual(mien.can_de_y_claude('An', tt, False, 'khong-so', []), [], tt)
        self.assertEqual(ma(mien.can_de_y_claude('An', 'da-dang-nhap', True, 'lech', ['lech-gmail'])), ['claude-lech-gmail-An'])
        self.assertEqual(ma(mien.can_de_y_claude('An', 'da-dang-nhap', False, 'khong-so', ['khong-phai-tai-khoan-claude'])), ['claude-khong-phai-tk-An'])
        for tt in ('khong-ro', 'chua-cai', 'dang-cai', 'chua-kiem-duoc', 'da-dang-nhap'):
            self.assertEqual(mien.can_de_y_claude('An', tt, True, 'khop', []), [], tt)
        cdn, nghi = mien.can_de_y_claude('An', 'chua-dang-nhap', True, 'khong-so', [])[0], mien.can_de_y_claude('An', 'tro-ly-nghi', True, 'khong-so', [])[0]
        self.assertIn('chưa đăng nhập', cdn['text'])                    # cùng mã dòng, lời theo đúng trạng thái: không gộp nghĩa
        self.assertIn('lỗi khi chạy', nghi['text'])
        self.assertNotIn('chưa đăng nhập', nghi['text'])
        tat = mien.can_de_y_claude('An', 'loi-cai', True, 'lech', ['lech-gmail', 'khong-phai-tai-khoan-claude'])
        self.assertEqual(len(tat), 3)
        for w in tat:
            self.assertEqual(w['muc'], mien.THAP)
            self.assertEqual(w['ai'], 'An')
            self.assertIn('An', w['text'])
            self.assertNotIn('@', json.dumps(w, ensure_ascii=False))

    def test_dang_xuat_con_email_cu(self):
        """Codex 7: lời kể chắc chắn đã đăng xuất (dang_nhap = khong) mà còn email của phiên trước: không dùng email đó (không hiện,
        không so Gmail, không cảnh báo lệch), để không báo vừa chưa đăng nhập vừa đăng nhập bằng email khác."""
        loc = mien.loc_claude({'claude': claude(dang_nhap='khong', buoc='chua-dang-nhap', email='nguoi.khac@gmail.com', cach='none')})
        c = mien.claude_ban(loc, True, GMAIL_AN, True)
        self.assertEqual(c['tt'], 'chua-dang-nhap')
        self.assertNotIn('email', c)
        self.assertIs(c['co_email'], False)
        self.assertEqual((c['gmail_khop'], c['canh_bao']), ('khong-so', []))
        w = mien.can_de_y_claude('An', c['tt'], c['da_cap'], c['gmail_khop'], c['canh_bao'])
        self.assertEqual([x['ma'] for x in w], ['claude-chua-dang-nhap-An'])
        for dn in ('co', 'khong-ro'):                                                  # còn đăng nhập hay chưa kiểm được: email vẫn dùng như cũ
            c = mien.claude_ban(dict(loc, dang_nhap=dn), True, GMAIL_AN, True)
            self.assertEqual((c.get('email'), c['gmail_khop']), ('nguoi.khac@gmail.com', 'lech'), dn)

    def test_loi_ke_mau_thuan_khong_sinh_canh_bao_tai_khoan(self):
        """Codex lượt 2 mục 2: chỉ suy thông tin tài khoản đang dùng (email, so Gmail, hai cảnh báo) khi Claude Code đã cài và chưa chắc đã
        đăng xuất. Đã đăng xuất mà còn cach=api_key, hay co=False (chưa cài, đang cài, chưa cài được) kèm phiên cũ: không email, không cảnh báo."""
        ca = [claude(dang_nhap='khong', buoc='chua-dang-nhap', cach='api_key', email='nguoi.khac@gmail.com'),
              claude(co=False, buoc='tim', dang_nhap='co', cach='api_key', email='nguoi.khac@gmail.com'),
              claude(co=False, buoc='tai', dang_nhap='co', cach='claude.ai', email='nguoi.khac@gmail.com'),
              claude(co=False, buoc='tai', loi='mat-mang', dang_nhap='co', cach='oauth_token', email='nguoi.khac@gmail.com'),
              claude(co=False, buoc='khong-ho-tro', dang_nhap='co', cach='api_key', email='nguoi.khac@gmail.com')]
        for x in ca:
            c = mien.claude_ban(mien.loc_claude({'claude': x}), True, GMAIL_AN, True)
            self.assertNotIn('email', c, x)
            self.assertEqual((c['co_email'], c['gmail_khop'], c['canh_bao']), (False, 'khong-so', []), x)
            ma = [w['ma'] for w in mien.can_de_y_claude('An', c['tt'], c['da_cap'], c['gmail_khop'], c['canh_bao'])]
            self.assertFalse([m for m in ma if 'lech-gmail' in m or 'khong-phai-tk' in m], (x, ma))
        for dn, buoc in (('co', 'san-sang'), ('khong-ro', 'chua-kiem-duoc'), ('co', 'tro-ly-nghi')):   # tài khoản có thể đang dùng: vẫn suy như cũ
            c = mien.claude_ban(mien.loc_claude({'claude': claude(dang_nhap=dn, buoc=buoc, cach='api_key', email='nguoi.khac@gmail.com')}), True, GMAIL_AN, True)
            self.assertEqual((c.get('email'), c['canh_bao']), ('nguoi.khac@gmail.com', ['lech-gmail', 'khong-phai-tai-khoan-claude']), (dn, buoc))

    def test_tuoi_loi_ke(self):
        """T025: một luật tuổi cho cả may-nay.json, đúng luật của main: còn mới khi mốc sửa cách bây giờ không quá 30 phút về quá khứ.
        Mốc ở tương lai (đồng hồ máy nhân viên nhanh hay máy chủ chậm) vẫn tính là mới như main; siết phía tương lai là việc đợt sau cho cả tệp."""
        now = 1764100000
        for luc, moi in ((now, True), (now - 1800, True), (now - 1801, False), (now + 60, True), (now + 301, True), (now + 360, True),
                         (now + 86400, True), (0, False), (None, False)):
            self.assertIs(mien.loi_ke_con_moi(luc, now), moi, luc)
        self.assertIs(mien.loi_ke_con_moi(True, 1), False)          # bool không phải mốc (với now nhỏ, bỏ phép loại bool thì ra True)
        self.assertIs(mien.loi_ke_con_moi(1, 1), True)

    def test_van_de_khong_doi(self):
        """Ca 55, R6: không thêm mã nào vào mien.VAN_DE cho Claude (bài canh: đạt sẵn trên main)."""
        self.assertEqual(sorted(mien.VAN_DE), VAN_DE_GOC)
        self.assertFalse([m for m in mien.VAN_DE if 'claude' in m])


class ClaudeTrenTrang(_NenKho):
    """Ca 47-52, 55: staff[i].claude và dòng Cần để ý trên /api/state thật (kho tạm)."""

    def test_email_theo_phien(self):
        """Ca 52 (D4): hai bàn có email Claude (An trùng Gmail chuẩn của bàn, Binh khác). Trang có mật khẩu mà không phiên thì email Claude
        không có ở đâu trong câu trả lời (Gmail chuẩn của An vẫn ở staff[i].gmail như spec 018); có phiên hay chưa đặt mật khẩu thì có."""
        email_binh = 'claude.rieng.binh@example.com'
        with self.gmail(GMAIL_AN):
            self.ke('An', claude(email=GMAIL_AN))
            self.ke('Binh', claude(email=email_binh))
            self.addCleanup(self.bo, 'Binh')
            raw, s = lay_state()                                     # chưa đặt mật khẩu: trang mở, có email
            for ten, e in (('An', GMAIL_AN), ('Binh', email_binh)):
                u = ban_trong(s, ten)
                self.assertNotIn('claude_loc', u)
                self.assertEqual(set(u['may_nay']), {'may', 'ban', 'thay', 'luc', 'van_de'})   # may_nay giữ dạng cũ (E7)
                self.assertEqual(u['claude']['email'], e)
                self.assertIs(u['claude']['co_email'], True)
            ck = dang_nhap_quan_tri(self)
            raw, s = lay_state()                                     # có mật khẩu, không phiên
            self.assertNotIn(email_binh, raw)
            ngoai_gmail = json.dumps([{k: v for k, v in u.items() if k != 'gmail'} for u in s['staff']], ensure_ascii=False) \
                + json.dumps({k: v for k, v in s.items() if k != 'staff'}, ensure_ascii=False)
            self.assertNotIn(GMAIL_AN, ngoai_gmail)
            for ten, khop in (('An', 'khop'), ('Binh', 'khong-so')):
                c = ban_trong(s, ten)['claude']
                self.assertNotIn('email', c)
                self.assertIs(c['co_email'], True)
                self.assertEqual((c['tt'], c['gmail_khop']), ('da-dang-nhap', khop))
                self.assertNotIn('claude_loc', ban_trong(s, ten))
            raw, s = lay_state(ck)                                   # có phiên
            self.assertEqual(ban_trong(s, 'An')['claude']['email'], GMAIL_AN)
            self.assertEqual(ban_trong(s, 'Binh')['claude']['email'], email_binh)

    def test_tuoi_30_phut_cua_snapshot(self):
        """snapshot() tự xét tuổi lời kể: lượt quét đứng thì claude_loc cũ hơn 30 phút vẫn ra không rõ."""
        self.ke('An', claude())
        with mc.nen.lock:
            u = next(x for x in mc.nen.snap['staff_base'] if x['name'] == 'An')
            self.assertTrue(u.get('claude_loc'))
            u['claude_luc'] = time.time() - 3600                                     # mốc của lần mở (Codex lượt 2 mục 1)
        self.assertEqual(ban_trong(mc.web.snapshot(0), 'An')['claude']['tt'], 'khong-ro')

    def test_tuoi_claude_theo_moc_cua_lan_mo(self):
        """Codex lượt 2 mục 1: tuổi Claude tính theo mốc của chính lần mở may-nay.json. Đồng bộ thay tệp giữa lúc đọc và lúc lấy mốc theo
        đường dẫn (giả bằng getmtime trả mốc cũ) thì lời kể vừa đọc vẫn mới; may_nay_luc (nhịp tim cho mục im lặng) vẫn là mốc theo đường dẫn."""
        self.ke('An', claude())
        that, cu = os.path.getmtime, time.time() - 3600
        with mock.patch.object(hop_thu.os.path, 'getmtime', lambda p: cu if str(p).endswith('may-nay.json') else that(p)):
            self.quet()
        s = mc.web.snapshot(0)
        u = ban_trong(s, 'An')
        self.assertEqual(u['claude']['tt'], 'da-dang-nhap')
        self.assertEqual(u['may_nay_luc'], cu)
        self.assertNotIn('claude_luc', u)

    def test_dong_ho_nhanh_van_la_loi_ke_moi(self):
        """T025 (review delta PHẢI SỬA 1): máy có đồng hồ nhanh 6 phút (Syncthing giữ mốc sửa theo đồng hồ máy gửi) vẫn là lời kể mới, như main:
        may_nay còn (thay, van_de, đặt bản mới) và khoá claude theo cùng luật tuổi với cả tệp."""
        self.ke('An', claude(), thay=False, van_de=[{'ma': 'gui-ket', 'so': 2}])
        p = os.path.join(self.hop['An'], 'may-nay.json')
        sau = time.time() + 360
        os.utime(p, (sau, sau))
        self.quet()
        s = mc.web.snapshot(0)
        u = ban_trong(s, 'An')
        self.assertEqual(u['may_nay']['may'], 'MAY-AN')
        self.assertEqual(u['may_nay']['van_de'], [{'ma': 'gui-ket', 'so': 2}])
        self.assertEqual(hop_thu.may_nay(self.hop['An'], time.time())['may'], 'MAY-AN')
        self.assertEqual(u['claude']['tt'], 'da-dang-nhap')
        self.assertTrue([w for w in s['watch'] if w['ma'] == 'ban-viec-chua-thay-chung'])   # người điều hành vẫn được báo (bất biến 24)
        self.assertTrue(hop_thu.can_bu([], {'phien_ban': 69, 'luc': time.time()}, time.time(), u['may_nay']['thay'], u['may_nay']['ban']))   # bản Bàn Việc mới vẫn được đặt vào hộp thư

    def viet_co(self, n):
        """may-nay.json hợp lệ có khoá claude, đệm dấu cách cho đúng n byte."""
        j = json.dumps({'v': 1, 'phien_ban': 68, 'may': 'MAY-AN', 'thay': True, 'van_de': [], 'claude': claude()}, ensure_ascii=False)
        b = (j + ' ' * (n - len(j.encode('utf-8')))).encode('utf-8')
        self.assertEqual(len(b), n)
        with open(os.path.join(self.hop['An'], 'may-nay.json'), 'wb') as f:
            f.write(b)

    def test_tran_8000_byte(self):
        """Review v3 NÊN SỬA 2 (a): đúng 8000 byte thì đọc; 8001 byte thì như không có (may_nay, may_nay_claude None, bàn không rõ)."""
        self.viet_co(8000)
        self.quet()
        self.assertEqual(hop_thu.may_nay(self.hop['An'], time.time())['may'], 'MAY-AN')
        self.assertEqual(ban_trong(mc.web.snapshot(0), 'An')['claude']['tt'], 'da-dang-nhap')
        self.viet_co(8001)
        self.quet()
        self.assertIsNone(hop_thu.may_nay(self.hop['An'], time.time()))
        self.assertIsNone(hop_thu.may_nay_claude(self.hop['An'], time.time()))
        self.assertEqual(ban_trong(mc.web.snapshot(0), 'An')['claude']['tt'], 'khong-ro')

    def test_doc_may_nay_mot_lan_co_tran(self):
        """Review v3 NÊN SỬA 2 (b): một lượt hop_thu.doc mở may-nay.json đúng một lần, và mỗi lần đọc xin tối đa 8001 byte."""
        import builtins
        self.viet_co(9000)
        that, mo, doc = builtins.open, [], []

        class Boc:
            def __init__(self, f):
                self.f = f

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return self.f.__exit__(*a)

            def read(self, n=-1):
                doc.append(n)
                return self.f.read(n)

            def __getattr__(self, k):
                return getattr(self.f, k)

        def mo_dem(p, *a, **k):
            f = that(p, *a, **k)
            if str(p).endswith('may-nay.json'):
                mo.append(p)
                return Boc(f)
            return f
        with mock.patch.object(builtins, 'open', mo_dem):
            h = hop_thu.doc(KHO, 'An', time.time())
        self.assertEqual(len(mo), 1)
        self.assertTrue(doc and all(isinstance(n, int) and 0 < n <= 8001 for n in doc), doc)
        self.assertIsNone(h['may_nay'])
        self.assertIsNone(h['claude_loc'])

    def test_loi_ke_long_sau_khong_lam_dung_luot_quet(self):
        """may-nay.json lồng sâu (dưới trần 8000 byte) của một bàn: bàn đó không rõ, lượt quét các bàn khác vẫn chạy."""
        self.ke('Binh', claude())
        self.addCleanup(self.bo, 'Binh')
        with open(os.path.join(self.hop['An'], 'may-nay.json'), 'w', encoding='utf-8') as f:
            f.write('[' * 4000)
        self.quet()
        s = mc.web.snapshot(0)
        self.assertEqual(ban_trong(s, 'An')['claude']['tt'], 'khong-ro')
        self.assertIsNone(ban_trong(s, 'An')['may_nay'])
        self.assertEqual(ban_trong(s, 'Binh')['claude']['tt'], 'da-dang-nhap')
        self.assertIsNone(hop_thu.may_nay(self.hop['An'], time.time()))
        self.assertIsNone(hop_thu.may_nay_claude(self.hop['An'], time.time()))

    def test_khoa_claude_tho_khong_ra_trang(self):
        """D4 (bài canh): dù trang chưa đặt mật khẩu, may_nay và mọi khoá khác ngoài staff[i].claude không mang email."""
        self.ke('An', claude(email=EMAIL_RIENG))
        _raw, s = lay_state()
        u = ban_trong(s, 'An')
        self.assertNotIn(EMAIL_RIENG, json.dumps({k: v for k, v in u.items() if k != 'claude'}, ensure_ascii=False))
        self.assertNotIn(EMAIL_RIENG, json.dumps({k: v for k, v in s.items() if k != 'staff'}, ensure_ascii=False))
        self.assertNotIn('claude_loc', u)
        self.assertEqual(hop_thu.may_nay(self.hop['An'], time.time())['may'], 'MAY-AN')
        self.assertEqual(set(hop_thu.may_nay(self.hop['An'], time.time())), {'may', 'ban', 'thay', 'luc', 'van_de'})

    def test_ban_viec_cu_va_loi_ke_cu(self):
        self.ke('An')                                                # Bàn Việc cũ: không có khoá claude
        _raw, s = lay_state()
        self.assertEqual(ban_trong(s, 'An')['claude'], {'tt': 'khong-ro', 'da_cap': False, 'co_email': False, 'gmail_khop': 'khong-so', 'canh_bao': []})
        self.assertEqual(ban_trong(s, 'Binh')['claude']['tt'], 'khong-ro')       # bàn chưa có may-nay.json
        self.ke('An', claude())
        p = os.path.join(self.hop['An'], 'may-nay.json')
        os.utime(p, (time.time() - 3600, time.time() - 3600))       # lời kể cũ hơn 30 phút
        self.quet()
        _raw, s = lay_state()
        self.assertEqual(ban_trong(s, 'An')['claude']['tt'], 'khong-ro')

    def gmail(self, g):
        return mock.patch.object(mc.ban, 'gmail_ban', lambda ten: {'tt': 'co', 'ho_ten': 'Trần Thị Mẫu', 'gmail': g} if ten == 'An' and g
                                 else {'tt': 'chua-co-thu-muc', 'ho_ten': '', 'gmail': ''})

    def test_gmail_khop_lech_khong_so(self):
        """Ca 47-50 trên /api/state, dòng Cần để ý trên watch thật (E8), không chứa email."""
        with self.gmail(GMAIL_AN):
            self.ke('An', claude(email='BLS.Tran.Thi.Mau@gmail.com'))
            _raw, s = lay_state()
            c = ban_trong(s, 'An')['claude']
            self.assertEqual((c['gmail_khop'], c['canh_bao']), ('khop', []))
            self.assertFalse([w for w in s['watch'] if w['ma'].startswith('claude-')])
            self.ke('An', claude(email='nguoi.khac@gmail.com'))
            raw, s = lay_state()
            c = ban_trong(s, 'An')['claude']
            self.assertEqual((c['gmail_khop'], c['canh_bao']), ('lech', ['lech-gmail']))
            w = [w for w in s['watch'] if w['ma'] == 'claude-lech-gmail-An']
            self.assertEqual(len(w), 1)
            self.assertEqual(w[0]['muc'], mien.THAP)
            self.assertNotIn('nguoi.khac', json.dumps(s['watch'], ensure_ascii=False))
            self.ke('An', claude(email='nguoi.khac@gmail.com', cach='api_key'))
            _raw, s = lay_state()
            self.assertEqual(ban_trong(s, 'An')['claude']['canh_bao'], ['lech-gmail', 'khong-phai-tai-khoan-claude'])
            self.assertTrue([w for w in s['watch'] if w['ma'] == 'claude-khong-phai-tk-An'])
        with self.gmail(''):
            self.ke('An', claude(email='nguoi.khac@gmail.com'))
            _raw, s = lay_state()
            c = ban_trong(s, 'An')['claude']
            self.assertEqual((c['gmail_khop'], c['canh_bao']), ('khong-so', []))

    def test_can_de_y_tren_watch(self):
        """Ca 55 (E8): loi-cai, khong-ho-tro ở mọi bàn; chưa đăng nhập chỉ ở bàn đã đánh dấu; mức THAP không ra Telegram."""
        self.addCleanup(self.bo_dau)
        self.ke('An', claude(co=False, buoc='tai', loi='mat-mang'))
        _raw, s = lay_state()
        self.assertEqual(ban_trong(s, 'An')['claude']['tt'], 'loi-cai')
        w = [w for w in s['watch'] if w['ma'] == 'claude-loi-cai-An']
        self.assertEqual([x['muc'] for x in w], [mien.THAP])
        self.ke('An', claude(co=False, buoc='khong-ho-tro'))
        _raw, s = lay_state()
        self.assertTrue([w for w in s['watch'] if w['ma'] == 'claude-khong-ho-tro-An'])
        self.ke('An', claude(dang_nhap='khong', buoc='chua-dang-nhap'))
        _raw, s = lay_state()
        self.assertEqual(ban_trong(s, 'An')['claude']['tt'], 'chua-dang-nhap')
        self.assertFalse([w for w in s['watch'] if w['ma'].startswith('claude-')])              # bàn chưa đánh dấu: không có dòng
        self.assertEqual(post('/api/act', {'do': 'claude_cap', 'ban': 'An', 'cap': True})[0], 200)
        _raw, s = lay_state()
        self.assertIs(ban_trong(s, 'An')['claude']['da_cap'], True)
        self.assertTrue([w for w in s['watch'] if w['ma'] == 'claude-chua-dang-nhap-An' and w['muc'] == mien.THAP])
        self.ke('An', claude(buoc='tro-ly-nghi'))
        _raw, s = lay_state()
        self.assertTrue([w for w in s['watch'] if w['ma'] == 'claude-chua-dang-nhap-An'])

    def bo_dau(self):
        post('/api/act', {'do': 'claude_cap', 'ban': 'An', 'cap': False})

    def test_loi_khoi_claude_khong_lam_hong_trang(self):
        """N4: lỗi bất ngờ của cc_co chỉ ghi lỗi; bàn đó hiện không rõ trên /api/state, và ban-nay.json của mọi bàn vẫn được ghi (không dấu)."""
        self.ke('An', claude())
        self.ke('Binh', claude())
        self.addCleanup(self.bo, 'Binh')
        cu = srv.TT_FILE
        srv.TT_FILE = os.path.join(tempfile.mkdtemp(dir=TMP), 'trang-thai.json')
        self.addCleanup(dat, 'TT_FILE', cu)
        self.addCleanup(srv.TT_RIENG.clear)
        srv.TT.update(khoa='', luc=0)
        srv.TT_RIENG.clear()
        os.makedirs(os.path.dirname(mc.claude_cap.CC_FILE), exist_ok=True)
        with open(mc.claude_cap.CC_FILE, 'w', encoding='utf-8') as f:
            json.dump({'v': 1, 'ban': {'Binh': 1764100000}}, f)                        # Binh có dấu từ trước
        self.addCleanup(self.xoa_so)
        mc.claude_cap.cc_nap()
        loi, that = [], mc.claude_cap.cc_co

        def hong(ten):                                                                # chỉ riêng bàn An lỗi
            if ten == 'An':
                raise RuntimeError('thử')
            return that(ten)
        with mock.patch.object(mc.claude_cap, 'cc_co', hong), mock.patch.object(mc.web, 'logerr', lambda *a, **k: loi.append(1)), \
                mock.patch.object(mc.ban, 'logerr', lambda *a, **k: loi.append(2)):
            s = mc.web.snapshot(0)
            srv.tt_ghi()
        self.assertEqual(ban_trong(s, 'An')['claude']['tt'], 'khong-ro')
        self.assertIs(ban_trong(s, 'Binh')['claude']['da_cap'], True)
        self.assertEqual(ban_trong(s, 'Binh')['claude']['tt'], 'da-dang-nhap')
        self.assertIn(1, loi)
        self.assertIn(2, loi)
        for ten, dau in (('An', False), ('Binh', True)):
            with open(os.path.join(self.hop[ten], 'ban-nay.json'), encoding='utf-8') as f:
                bn = json.load(f)
            self.assertEqual(bn['ten'], ten)
            self.assertIs(bn.get('claude_da_cap', False), dau, ten)
        self.assertTrue(os.path.isfile(srv.TT_FILE))

    def xoa_so(self):
        try:
            os.remove(mc.claude_cap.CC_FILE)
        except OSError:
            pass
        mc.claude_cap.cc_nap()


class KhongRoEmail(_NenKho):
    """Ca 53 (bài canh, đạt sẵn trên main): email Claude không ra bản chung, ban-nay.json, nhật ký, báo cáo, Telegram, cửa MCP."""

    def tin_telegram(self):
        """Chạy một lượt thật của vòng báo Telegram (bao_cao.auto_loop → nen.notify), thu nội dung ở hàm gửi giả (urlopen tới api.telegram.org)."""
        import types
        import urllib.parse as up

        class Dung(BaseException):
            pass
        tin = []

        class Mo:
            """urlopen giả trong lượt chạy: chỉ nhận lời gọi tới Telegram, thu chữ của tin."""
            def __init__(self, url, data=None, timeout=None, **k):
                if 'api.telegram.org' not in str(url):
                    raise AssertionError('lời gọi mạng lạ: %s' % url)
                tin.append(up.parse_qs(data.decode('utf-8'))['text'][0])

            def __enter__(self):
                return types.SimpleNamespace(status=200)

            def __exit__(self, *a):
                return False

        def ngu(_giay):
            raise Dung()
        with mc.nen.lock:
            bat = mc.nen.snap['started']
            mc.nen.snap['started'] = time.time() - 600
        try:
            with mock.patch.object(mc.nen, 'notify_cfg', lambda: ('123:thu', '42')), mock.patch.object(urllib.request, 'urlopen', Mo), \
                    mock.patch.object(mc.bao_cao, 'time', types.SimpleNamespace(time=time.time, sleep=ngu)):
                with self.assertRaises(Dung):
                    mc.bao_cao.auto_loop()
        finally:
            with mc.nen.lock:
                mc.nen.snap['started'] = bat
        self.assertTrue(tin)                                                           # đã đi qua đường gửi thật
        self.assertTrue(tin[0].startswith(mc.nen.TEN_NGAN + ' · Máy chủ vừa khởi động'), tin)
        return tin

    def test_khong_ro(self):
        self.ke('An', claude(email=EMAIL_RIENG))
        lay_state()
        cu = srv.TT_FILE
        srv.TT_FILE = os.path.join(tempfile.mkdtemp(dir=TMP), 'trang-thai.json')
        self.addCleanup(dat, 'TT_FILE', cu)
        self.addCleanup(srv.TT_RIENG.clear)
        srv.TT.update(khoa='', luc=0)
        srv.TT_RIENG.clear()
        srv.tt_ghi()
        with open(srv.TT_FILE, encoding='utf-8') as f:
            self.assertNotIn(EMAIL_RIENG, f.read())                                   # bản chung TT_CONG_KHAI
        self.assertNotIn(EMAIL_RIENG, json.dumps(srv.tt_cong_khai(), ensure_ascii=False))
        with open(os.path.join(self.hop['An'], 'ban-nay.json'), encoding='utf-8') as f:
            self.assertNotIn(EMAIL_RIENG, f.read())
        tin = []
        with mock.patch.object(mc.bao_cao, 'notify', lambda t, *a, **k: tin.append(t) or True):
            ten = mc.bao_cao.lap_bao_cao(auto=True)                                   # báo cáo sáng và tin Telegram kèm nó
        with open(os.path.join(srv.BAOCAO, ten), encoding='utf-8') as f:
            self.assertNotIn(EMAIL_RIENG, f.read())
        self.assertTrue(tin)
        self.assertNotIn(EMAIL_RIENG, '\n'.join(tin))
        self.ke('An', claude(co=False, buoc='tai', loi='mat-mang', dang_nhap='co', email=EMAIL_RIENG), thay=False, may='MAYDAUHIEUB23')
        _raw, s = lay_state()
        self.assertTrue([w for w in s['watch'] if w['ma'] == 'claude-loi-cai-An' and w['muc'] == mien.THAP])   # bàn có dòng Claude mức thấp
        chu = '\n'.join(self.tin_telegram())
        self.assertIn('MAYDAUHIEUB23', chu)          # dòng mức vừa riêng của ca (Bàn Việc chưa thấy thư mục Chung, máy MAYDAUHIEUB23) có trong tin
        self.assertNotIn(EMAIL_RIENG, chu)
        self.assertNotIn('Claude Code', chu)          # dòng Claude mức thấp không ra Telegram
        self.ke('An', claude(email=EMAIL_RIENG))
        dau_hieu = 'Việc thử dấu hiệu cửa MCP b23k9'                                  # chữ công khai riêng của ca này, đi qua /api/state thật
        p = os.path.join(self.hop['An'], 'viec-moi', '20261126-080000-b23k.md')
        viet(p, '---\ngiao-thuc: 1\nid: 20261126-080000-b23k\ncho: An\ntu: trung-tam\nluc: 2026-11-26T08:00:00\n---\n' + dau_hieu + '.\n')
        self.addCleanup(os.remove, p)
        self.quet()
        spec_mcp = importlib.util.spec_from_file_location('cua_mcp_claude', os.path.join(GOC, 'cong-cu', 'mcp-may-chu.py'))
        cua = importlib.util.module_from_spec(spec_mcp)
        spec_mcp.loader.exec_module(cua)
        self.assertEqual(cua.GOC, BASE)                                               # cửa đọc đúng máy chủ tạm của bộ kiểm
        chu, loi = cua.tinh_hinh({})                                                  # (chữ, có lỗi không)
        self.assertIs(loi, False)
        self.assertIsInstance(chu, str)
        self.assertIn(dau_hieu, chu)
        self.assertNotIn(EMAIL_RIENG, chu)
        with mc.nen.lock:
            self.assertNotIn(EMAIL_RIENG, json.dumps(list(mc.nen.events), ensure_ascii=False))
        nv = os.path.abspath(os.path.join(KHO, 'Nhan-vien'))
        for goc in (os.path.dirname(mc.nen.LOG), srv.LOG_DIR):
            for d, _c, fs in os.walk(goc):
                if os.path.abspath(d).startswith(nv):
                    continue                                                          # may-nay.json của bàn: chỗ duy nhất email nằm
                for fn in fs:
                    try:
                        with open(os.path.join(d, fn), 'rb') as f:
                            self.assertNotIn(EMAIL_RIENG.encode('utf-8'), f.read(), os.path.join(d, fn))
                    except OSError:
                        pass


class DauDaCap(_NenKho):
    """Ca 54: lệnh claude_cap, tệp Nhat-ky\\claude-cap.json, khoá claude_da_cap trong ban-nay.json của đúng bàn."""

    def setUp(self):
        super().setUp()
        self.addCleanup(self.bo, 'Binh')
        cu = srv.TT_FILE
        srv.TT_FILE = os.path.join(tempfile.mkdtemp(dir=TMP), 'trang-thai.json')
        self.addCleanup(dat, 'TT_FILE', cu)
        self.addCleanup(srv.TT_RIENG.clear)
        self.addCleanup(self.xoa_dau)
        self.xoa_dau()
        self.ke('An', claude())
        self.ke('Binh', claude())
        srv.TT.update(khoa='', luc=0)
        srv.TT_RIENG.clear()                     # xoá bộ nhớ đệm một lần lúc đầu; trong bài giữ nguyên như vòng ghi thật

    def xoa_dau(self):
        try:
            os.remove(mc.claude_cap.CC_FILE)
        except OSError:
            pass
        mc.claude_cap.cc_nap()

    def ban_nay(self, ten):
        """Một lượt ghi thật (tt_ghi, giữ bộ nhớ đệm: chỉ ghi lại bàn nào đổi), rồi đọc ban-nay.json của bàn ten."""
        srv.tt_ghi()
        with open(os.path.join(self.hop[ten], 'ban-nay.json'), encoding='utf-8') as f:
            return json.load(f)

    def ban_chung(self):
        with open(srv.TT_FILE, encoding='utf-8') as f:
            return f.read()

    TMD_AN = {'ma': '1AnThuMucMau01', 'ten': 'An'}

    def khoa_cu(self, d):
        """thu_muc_drive và giao_dien của bàn An có thật trong ban-nay.json, và giữ nguyên khi đánh dấu hay bỏ dấu (K13, K27)."""
        self.assertEqual(d['thu_muc_drive'], self.TMD_AN)
        self.assertEqual(d['giao_dien'], 'moi')

    def test_danh_dau_va_bo_dau(self):
        self.addCleanup(mc.ban.TMD.update, ban=dict(mc.ban.TMD['ban']))              # tt_ghi giữ thư mục Drive giả vào TMD: trả lại cho bài khác
        p1 =mock.patch.object(mc.ban, 'thu_muc_drive', lambda: {'An': dict(self.TMD_AN)})
        p2 = mock.patch.object(mc.ban, 'giao_dien_moi', lambda: {'An'})
        p1.start()
        p2.start()
        self.addCleanup(p1.stop)
        self.addCleanup(p2.stop)
        truoc_an, truoc_binh = self.ban_nay('An'), self.ban_nay('Binh')
        self.assertNotIn('claude_da_cap', truoc_an)
        self.khoa_cu(truoc_an)
        self.assertNotIn('thu_muc_drive', truoc_binh)
        code, r = post('/api/act', {'do': 'claude_cap', 'ban': 'An', 'cap': True})
        self.assertEqual(code, 200)
        self.assertIn('msg', r, r)
        self.assertIn('Bàn Việc bản mới', r['msg'])                                  # N6: dấu chỉ có tác dụng từ Bàn Việc bản mới
        self.assertIn('chưa từng đăng nhập Claude', r['msg'])
        with open(mc.claude_cap.CC_FILE, encoding='utf-8') as f:
            j = json.load(f)
        self.assertEqual(j['v'], 1)
        self.assertEqual(list(j['ban']), ['An'])
        self.assertIsInstance(j['ban']['An'], (int, float))
        an, binh = self.ban_nay('An'), self.ban_nay('Binh')
        self.assertIs(an['claude_da_cap'], True)
        self.assertNotIn('claude_da_cap', binh)
        self.assertNotIn('claude', self.ban_chung())                                  # bản chung không có dấu hay gì của Claude
        self.khoa_cu(an)
        bo_gio = lambda d: {k: v for k, v in d.items() if k not in ('luc', 'claude_da_cap')}  # noqa: E731
        self.assertEqual(bo_gio(an), bo_gio(truoc_an))                                # thu_muc_drive, giao_dien, drive... không đổi (K13, K27)
        self.assertEqual(bo_gio(binh), bo_gio(truoc_binh))
        self.assertEqual(post('/api/act', {'do': 'claude_cap', 'ban': 'An', 'cap': True})[1], {'msg': 'Không có gì thay đổi.'})
        _raw, s = lay_state()
        self.assertIs(ban_trong(s, 'An')['claude']['da_cap'], True)
        self.assertIs(ban_trong(s, 'Binh')['claude']['da_cap'], False)
        with mc.nen.lock:
            self.assertTrue([e for e in mc.nen.events if 'An' in e.get('text', '') and 'Claude' in e.get('text', '')])
        code, r = post('/api/act', {'do': 'claude_cap', 'ban': 'An', 'cap': False})
        self.assertIn('msg', r, r)
        sau = self.ban_nay('An')
        self.assertNotIn('claude_da_cap', sau)                                         # bỏ dấu: khoá mất ở lần ghi sau
        self.assertNotIn('claude_da_cap', self.ban_nay('Binh'))
        self.assertNotIn('claude', self.ban_chung())
        self.khoa_cu(sau)
        with open(mc.claude_cap.CC_FILE, encoding='utf-8') as f:
            self.assertEqual(json.load(f)['ban'], {})

    def test_tu_choi(self):
        for b in ({'do': 'claude_cap', 'ban': 'NhanvienD', 'cap': True}, {'do': 'claude_cap', 'ban': '', 'cap': True}, {'do': 'claude_cap', 'cap': True}):
            self.assertEqual(post('/api/act', b)[1], {'error': 'Không có bàn đó.'}, b)
        for cap in ('false', 'true', 0, 1, None):                                     # E6: chỉ bool đúng kiểu
            self.assertEqual(post('/api/act', {'do': 'claude_cap', 'ban': 'An', 'cap': cap})[1], {'error': 'Yêu cầu không hợp lệ.'}, repr(cap))
        self.assertEqual(post('/api/act', {'do': 'claude_cap', 'ban': 'An'})[1], {'error': 'Yêu cầu không hợp lệ.'})
        self.assertFalse(os.path.exists(mc.claude_cap.CC_FILE))
        dang_nhap_quan_tri(self)                                                      # có mật khẩu, không phiên: bị chặn như mọi /api/act
        code, _r = post('/api/act', {'do': 'claude_cap', 'ban': 'An', 'cap': True}, headers={'Content-Type': 'application/json', 'X-DauNao': '1'})
        self.assertEqual(code, 401)
        self.assertFalse(os.path.exists(mc.claude_cap.CC_FILE))
        code, r = post('/api/act', {'do': 'claude_cap', 'ban': 'An', 'cap': True})    # có phiên: API trả 200 cả khi lỗi nghiệp vụ, nên kiểm dấu thật
        self.assertEqual(code, 200)
        self.assertIn('msg', r, r)
        self.assertTrue(mc.claude_cap.cc_co('An'))
        with open(mc.claude_cap.CC_FILE, encoding='utf-8') as f:
            self.assertEqual(list(json.load(f)['ban']), ['An'])

    def test_tep_dau_hong(self):
        os.makedirs(os.path.dirname(mc.claude_cap.CC_FILE), exist_ok=True)
        sau = '{"v": 1, "ban": ' + '[' * 3000 + ']' * 3000 + '}'                    # lồng sâu: json.load ra RecursionError
        for hong in ('{hỏng', '[1, 2]', '{"v": 1, "ban": ["An"]}', '{"v": 1, "ban": {"An": "x"}}',
                     '{"ban": {"An": 1764100000}}', '{"v": 2, "ban": {"An": 1764100000}}', '{"v": "1", "ban": {"An": 1764100000}}', sau,
                     '{"v": 1, "ban": {"An": NaN}}', '{"v": 1, "ban": {"An": Infinity}}', '{"v": 1, "ban": {"An": -Infinity}}',
                     '{"v": 1, "ban": {"An": -5}}', '{"v": 1, "ban": {"An": 0}}', '{"v": 1.0, "ban": {"An": 1764100000}}',
                     '{"v": true, "ban": {"An": 1764100000}}'):   # Codex lượt 2 mục 3: mốc phải là số hữu hạn dương, v là số nguyên 1
            with open(mc.claude_cap.CC_FILE, 'w', encoding='utf-8') as f:
                f.write(hong)
            loi = []
            with mock.patch.object(mc.claude_cap, 'logerr', lambda *a, **k: loi.append(1)):
                mc.claude_cap.cc_nap()
            self.assertFalse(mc.claude_cap.cc_co('An'), hong[:40])
            self.assertNotIn('claude_da_cap', self.ban_nay('An'), hong[:40])
            self.assertEqual(len(loi), 1, hong[:40])                                   # ghi lỗi một lần
        r = post('/api/act', {'do': 'claude_cap', 'ban': 'An', 'cap': True})[1]       # sổ hỏng: người điều hành vẫn đánh dấu lại được, sổ mới ghi đè
        self.assertIn('msg', r, r)
        self.assertIs(self.ban_nay('An')['claude_da_cap'], True)

    def test_nap_va_ghi_xen_nhau(self):
        """Codex 4: lượt nạp sổ lần đầu chậm không được đè dấu mà một lượt claude_cap vừa lưu xen vào giữa."""
        import threading
        import types
        os.makedirs(os.path.dirname(mc.claude_cap.CC_FILE), exist_ok=True)
        with open(mc.claude_cap.CC_FILE, 'w', encoding='utf-8') as f:
            json.dump({'v': 1, 'ban': {}}, f)
        mc.claude_cap.CC.update(ban={}, nap=False)
        xen = {}

        def load_cham(f):
            noi_dung = json.load(f)                                                   # bản cũ: chưa bàn nào có dấu
            f.close()                                                                 # Windows: tệp còn mở thì lượt ghi xen không thay được tệp
            if 't' not in xen:
                xen['t'] = threading.Thread(target=lambda: xen.update(r=mc.claude_cap.cc_dat('An', True)))
                xen['t'].start()
                xen['t'].join(0.5)                                                    # cho lượt đánh dấu chạy xen (nếu không bị khoá giữ lại)
            return noi_dung
        with mock.patch.object(mc.claude_cap, 'json', types.SimpleNamespace(load=load_cham, dump=json.dump)):
            mc.claude_cap.cc_nap()
            xen['t'].join(5)
        self.assertIn('msg', xen.get('r', {}), xen)
        self.assertTrue(mc.claude_cap.cc_co('An'))                                    # dấu vừa lưu còn trong bộ nhớ
        with open(mc.claude_cap.CC_FILE, encoding='utf-8') as f:
            self.assertEqual(list(json.load(f)['ban']), ['An'])
        self.assertIs(self.ban_nay('An')['claude_da_cap'], True)

    def nap_dau_xen(self, nap_dau):
        """Lượt nạp sổ đầu tiên chạy qua nap_dau() (đường thật: cc_co hay cc_dat); json.load chậm chen một lượt cc_dat('An', True) vào giữa."""
        import threading
        import types
        os.makedirs(os.path.dirname(mc.claude_cap.CC_FILE), exist_ok=True)
        with open(mc.claude_cap.CC_FILE, 'w', encoding='utf-8') as f:
            json.dump({'v': 1, 'ban': {}}, f)
        mc.claude_cap.CC.update(ban={}, nap=False)
        xen = {}

        def load_cham(f):
            noi_dung = json.load(f)
            f.close()                                                                 # Windows: tệp còn mở thì lượt ghi xen không thay được tệp
            if 't' not in xen:
                xen['t'] = threading.Thread(target=lambda: xen.update(r=mc.claude_cap.cc_dat('An', True)))
                xen['t'].start()
                xen['t'].join(0.5)
            return noi_dung
        with mock.patch.object(mc.claude_cap, 'json', types.SimpleNamespace(load=load_cham, dump=json.dump)):
            kq = nap_dau()
            xen['t'].join(5)
        self.assertIn('msg', xen.get('r', {}), xen)
        self.assertTrue(mc.claude_cap.cc_co('An'))
        with open(mc.claude_cap.CC_FILE, encoding='utf-8') as f:
            tren_dia = json.load(f)['ban']
        self.assertIn('An', tren_dia)
        return kq, tren_dia

    def test_nap_dau_qua_cc_co_xen_ghi(self):
        """Review v3 NÊN SỬA 1: trên máy chủ thật lượt nạp đầu đi qua cc_co (snapshot, tt_ghi): cũng phải nằm trong khoá."""
        kq, _d = self.nap_dau_xen(lambda: mc.claude_cap.cc_co('Binh'))
        self.assertIs(kq, False)

    def test_nap_dau_qua_cc_dat_xen_ghi(self):
        """Review v3 NÊN SỬA 1: lượt nạp đầu đi qua cc_dat (lệnh từ trang) cũng nằm trong khoá; hai dấu đều còn."""
        kq, d = self.nap_dau_xen(lambda: mc.claude_cap.cc_dat('Binh', True))
        self.assertIn('msg', kq, kq)
        self.assertEqual(set(d), {'An', 'Binh'})
        self.assertTrue(mc.claude_cap.cc_co('Binh'))

    def test_dau_toi_ban_trong_ba_phut(self):
        """Codex lượt 2 (bài hạn ba phút): vòng ghi thật tt_loop chạy theo đồng hồ giả; dấu và bỏ dấu tới ban-nay.json của bàn trong ≤ 180 giây."""
        import types

        class Dung(BaseException):
            pass
        gio = [time.time()]
        p = os.path.join(self.hop['An'], 'ban-nay.json')
        buoc, ghi = [], {}

        def co_dau():
            try:
                with open(p, encoding='utf-8') as f:
                    return json.load(f).get('claude_da_cap') is True
            except (OSError, ValueError):
                return None

        def ngu(giay):
            gio[0] += giay
            if not buoc:                                                              # lần ngủ đầu (8 giây trước vòng ghi): chưa làm gì
                buoc.append('dau')
                return
            if len(buoc) == 1:                                                        # sau lượt ghi đầu: đánh dấu
                self.assertIs(co_dau(), False)
                self.assertIn('msg', mc.claude_cap.cc_dat('An', True))
                ghi['cap'] = gio[0]
                buoc.append('cap')
            elif buoc[-1] == 'cap' and co_dau():
                ghi['thay_cap'] = gio[0]
                self.assertIn('msg', mc.claude_cap.cc_dat('An', False))
                ghi['bo'] = gio[0]
                buoc.append('bo')
            elif buoc[-1] == 'bo' and co_dau() is False:
                ghi['thay_bo'] = gio[0]
                raise Dung()
            if gio[0] - ghi.get('cap', gio[0]) > 600:
                raise Dung()
        with mock.patch.object(mc.ban, 'time', types.SimpleNamespace(time=lambda: gio[0], sleep=ngu)):
            with self.assertRaises(Dung):
                mc.ban.tt_loop()
        self.assertIn('thay_cap', ghi, ghi)
        self.assertIn('thay_bo', ghi, ghi)
        self.assertLessEqual(ghi['thay_cap'] - ghi['cap'], 180)
        self.assertLessEqual(ghi['thay_bo'] - ghi['bo'], 180)

    def test_loi_doc_tam_thoi(self):
        """Codex 5: lỗi đọc đĩa tạm thời (OSError) chưa tính là đã nạp; claude_cap không ghi đè sổ khi chưa đọc được; đọc lại được thì dấu cũ còn."""
        import builtins
        os.makedirs(os.path.dirname(mc.claude_cap.CC_FILE), exist_ok=True)
        with open(mc.claude_cap.CC_FILE, 'w', encoding='utf-8') as f:
            json.dump({'v': 1, 'ban': {'Binh': 1764100000}}, f)
        that = builtins.open

        def mo_hong(p, mode='r', *a, **k):
            if str(p) == mc.claude_cap.CC_FILE and 'r' in mode:
                raise PermissionError(13, 'đang bị giữ')
            return that(p, mode, *a, **k)
        loi = []
        with mock.patch.object(builtins, 'open', mo_hong), mock.patch.object(mc.claude_cap, 'logerr', lambda *a, **k: loi.append(1)):
            mc.claude_cap.cc_nap()
            self.assertFalse(mc.claude_cap.CC['nap'])
            self.assertFalse(mc.claude_cap.cc_co('Binh'))                              # chưa đọc được: tạm thời không chặn ai
            r = mc.claude_cap.cc_dat('An', True)
        self.assertIn('error', r, r)
        self.assertIn('Thử lại', r['error'])
        self.assertTrue(loi)
        with open(mc.claude_cap.CC_FILE, encoding='utf-8') as f:
            self.assertEqual(json.load(f)['ban'], {'Binh': 1764100000})               # sổ không bị ghi đè
        self.assertTrue(mc.claude_cap.cc_co('Binh'))                                   # lượt sau đọc được: dấu cũ còn
        self.assertFalse(mc.claude_cap.cc_co('An'))


class MauHopThu(unittest.TestCase):
    """Ca 57: mẫu hộp thư có khoá claude và claude_da_cap; máy chủ đọc mẫu đúng."""

    def test_mau(self):
        d = tempfile.mkdtemp(dir=TMP)
        shutil.copyfile(os.path.join(MAU, 'may-nay.json'), os.path.join(d, 'may-nay.json'))     # giờ sửa là lúc chép: lời kể còn mới
        with open(os.path.join(MAU, 'may-nay.json'), encoding='utf-8') as f:
            mau = json.load(f)
        self.assertEqual(mau['claude']['email'], GMAIL_AN)
        self.assertEqual(mau.get('van_de', []), [])
        self.assertEqual(hop_thu.may_nay_claude(d, time.time()), mau['claude'])
        self.assertEqual(set(hop_thu.may_nay(d, time.time())), {'may', 'ban', 'thay', 'luc', 'van_de'})
        with open(os.path.join(MAU, 'ban-nay.json'), encoding='utf-8') as f:
            bn = json.load(f)
        self.assertIs(bn['claude_da_cap'], True)
        self.assertEqual(bn['tai_khoan_google']['gmail'], mau['claude']['email'])      # email mẫu khớp Gmail chuẩn của bàn NhanvienD
        self.assertIsNone(hop_thu.may_nay_claude(d, time.time() + 3600))              # cũ quá nửa giờ

    def test_giao_thuc_ghi_hai_khoa(self):
        with open(os.path.join(GOC, 'docs', 'GIAO-THUC.md'), encoding='utf-8') as f:
            g = f.read()
        self.assertIn('claude_da_cap', g)
        self.assertIn('Claude Code của máy', g)
        self.assertIn('còn mới theo đúng luật tuổi của cả', g)          # T025, T026: khoá claude theo cùng luật tuổi của may-nay.json
        self.assertIn('mốc sửa của chính lần mở', g)


class TrangDieuHanh(unittest.TestCase):
    """Ca 56: thẻ tài khoản bàn có dòng Claude, nút đánh dấu gửi claude_cap, câu dặn cạnh nút (C10); trang đã dựng lại từ src."""
    C10 = 'Chỉ bấm khi người ở bàn này đã có tài khoản Claude. Sau khi bấm, người ở bàn này phải đăng nhập Claude mới dùng được Bàn Việc.'

    def test_dong_claude(self):
        """Lời dòng Claude trên thẻ (bảng Lời trên thẻ bàn của contracts/may-chu-claude.md), chạy bằng Node như trang chạy."""
        import subprocess
        node = shutil.which('node')
        if not node:
            self.skipTest('máy này không có Node')
        with open(os.path.join(HERE, 'src', 'js', 'ke-hoach.js'), encoding='utf-8') as f:
            js = f.read()
        khoi = js[js.index('const CL_TT='):js.index('function renderTk')]
        ca = [{'tt': 'da-dang-nhap', 'ban': '2.1.326', 'email': 'a@b.vn', 'co_email': True, 'gmail_khop': 'khop', 'canh_bao': [], 'da_cap': True, 'xac_minh': 'da'},
              {'tt': 'chua-dang-nhap', 'ban': '2.1.326', 'da_cap': True, 'canh_bao': []},
              {'tt': 'chua-kiem-duoc', 'ban': '2.1.326', 'canh_bao': []},
              {'tt': 'tro-ly-nghi', 'ban': '2.1.326', 'canh_bao': []},
              {'tt': 'da-dang-nhap', 'ban': '', 'co_email': True, 'gmail_khop': 'khong-so', 'xac_minh': 'chua', 'canh_bao': ['lech-gmail', 'khong-phai-tai-khoan-claude']},
              {'tt': 'loi-cai', 'loi': 'bi-chan', 'canh_bao': []}, {'tt': 'loi-cai', 'loi': '', 'canh_bao': []},
              {'tt': 'khong-ho-tro'}, {'tt': 'chua-cai'}, {'tt': 'dang-cai'}, None]
        r = subprocess.run([node, '-e', 'const esc=s=>String(s).replace(/[&<>"]/g,c=>"&#"+c.charCodeAt(0)+";");' + khoi
                            + ';console.log(JSON.stringify(%s.map(c=>claudeDong(c||undefined))))' % json.dumps(ca)], capture_output=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr.decode('utf-8', 'replace'))
        d = json.loads(r.stdout.decode('utf-8'))
        self.assertEqual(d[0], 'Claude Code bản 2.1.326: đã đăng nhập · a@b.vn · Đã cấp tài khoản Claude')
        self.assertEqual(d[1], 'Claude Code bản 2.1.326: chưa đăng nhập tài khoản Claude · Đã cấp tài khoản Claude')       # N3 (a): kèm số bản
        self.assertEqual(d[2], 'Claude Code bản 2.1.326: chưa kiểm tra được đăng nhập · Chưa cấp tài khoản Claude')
        self.assertEqual(d[3], 'Claude Code bản 2.1.326: bị lỗi khi chạy, trợ lý tạm nghỉ · Chưa cấp tài khoản Claude')
        self.assertEqual(d[4], 'Claude Code: đã đăng nhập · bản cài chưa xác minh · chưa có Gmail chuẩn để so'            # N2, N3 (b), (c)
                               ' · <span class="tk-cb">⚠ email khác Gmail chuẩn của bàn</span> · <span class="tk-cb">⚠ không dùng tài khoản Claude</span>'
                               ' · Chưa cấp tài khoản Claude')
        self.assertEqual(d[5], 'Claude Code: chưa cài được (mạng bị chặn) · Chưa cấp tài khoản Claude')
        self.assertEqual(d[6], 'Claude Code: chưa cài được (lỗi khác) · Chưa cấp tài khoản Claude')
        self.assertEqual(d[7:], ['Claude Code: máy này không chạy được · Chưa cấp tài khoản Claude', 'Claude Code: chưa cài · Chưa cấp tài khoản Claude',
                                 'Claude Code: đang cài · Chưa cấp tài khoản Claude', 'Claude Code: không rõ (Bàn Việc chưa báo gần đây) · Chưa cấp tài khoản Claude'])
        for x in d:
            self.assertNotIn('  ', x)

    NUT_JS = r'''
const vm=require('vm'),fs=require('fs');const els={},goi=[];
function el(id){return els[id]||(els[id]={id,h:{},hidden:false,innerHTML:'',textContent:'',value:'',dataset:{},style:{},classList:{add(){},remove(){},toggle(){}},
  addEventListener(t,f){this.h[t]=f},querySelector(s){return el(id+' '+s)},querySelectorAll(){return[]},closest(){return null}})}
const ctx={$:el,live:true,tramOn:false,HOST_MOI:false,LIVE:{},esc:s=>String(s).replace(/[&<>"]/g,c=>'&#'+c.charCodeAt(0)+';'),ago:()=>'vừa xong',short:s=>s,
  toast(){},poll:async()=>{},hostAct:async b=>{goi.push(b);return{msg:'ok'}},console,window:{addEventListener(){},removeEventListener(){},matchMedia:()=>({matches:false,addEventListener(){}})},setTimeout:()=>0,setInterval:()=>0,
  requestAnimationFrame:()=>0,localStorage:{getItem:()=>null,setItem(){}},location:{hash:'',search:''},navigator:{},MutationObserver:class{observe(){}},
  document:{addEventListener(){},querySelector(){return null},querySelectorAll(){return[]},createElement(){return el('tao')}}};
vm.createContext(ctx);vm.runInContext(fs.readFileSync(process.argv[1],'utf8'),ctx);
const ban=(ten,cap)=>({name:ten,tai_khoan:{co:true,ten:ten},gmail:{tt:'chua-co-thu-muc'},devices:[],claude:{tt:'khong-ro',da_cap:cap,co_email:false,gmail_khop:'khong-so',canh_bao:[]}});
(async()=>{const kq={};
  ctx.LIVE={now:1,staff:[ban('An',false),ban('Binh',true)]};ctx.renderTk();
  const html=els['tk-ds'].innerHTML,nut=[...html.matchAll(/data-tk-claude="([^"]+)" data-cap="([01])">([^<]+)</g)].map(m=>[m[1],m[2],m[3]]);kq.nut=nut;
  for(const [b,c] of nut){const btn={dataset:{tkClaude:b,cap:c},disabled:false,closest:()=>({querySelector:()=>({checked:false})})};
    await els['tk-ds'].h.click({target:{closest:s=>s==='button'?btn:null}})}
  kq.goi=goi.slice();
  ctx.live=false;ctx.renderTk();                                     /* sang mô phỏng: giữ DOM cũ của lượt trực tiếp, thẻ phải ẩn */
  for(const [b,c] of nut){const btn={dataset:{tkClaude:b,cap:c},disabled:false,closest:()=>({querySelector:()=>({checked:false})})};
    await els['tk-ds'].h.click({target:{closest:s=>s==='button'?btn:null}})}   /* bấm lại nút cũ: không được phát lệnh */
  kq.mo_phong={an:els['tk-hop'].hidden,goi:goi.length};
  console.log(JSON.stringify(kq))})();
'''

    def test_nut_danh_dau_hai_ban(self):
        """Codex (bài nút): bấm trên hai bàn gửi đúng bàn, đúng giá trị hai chiều; chế độ mô phỏng không vẽ nút, không phát lệnh. Chạy ke-hoach.js thật bằng Node."""
        import subprocess
        node = shutil.which('node')
        if not node:
            self.skipTest('máy này không có Node')
        r = subprocess.run([node, '-e', self.NUT_JS, os.path.join(HERE, 'src', 'js', 'ke-hoach.js')], capture_output=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr.decode('utf-8', 'replace'))
        d = json.loads(r.stdout.decode('utf-8').strip().splitlines()[-1])
        self.assertEqual(d['nut'], [['An', '1', 'Đánh dấu đã cấp Claude'], ['Binh', '0', 'Bỏ đánh dấu đã cấp']])
        self.assertEqual(d['goi'], [{'do': 'claude_cap', 'ban': 'An', 'cap': True}, {'do': 'claude_cap', 'ban': 'Binh', 'cap': False}])
        self.assertEqual(d['mo_phong'], {'an': True, 'goi': 2})

    def test_trang(self):
        with open(os.path.join(HERE, 'src', 'js', 'ke-hoach.js'), encoding='utf-8') as f:
            js = f.read()
        with open(os.path.join(HERE, 'index.html'), encoding='utf-8') as f:
            html = f.read()
        for x in (self.C10, 'claude_cap', 'Đánh dấu đã cấp Claude', 'Bỏ đánh dấu đã cấp', 'máy này không chạy được', 'bản cài chưa xác minh'):
            self.assertIn(x, js, x)
            self.assertIn(x, html, x)
        tk = js[js.index('function renderTk'):js.index('function renderKn')]
        self.assertIn('claude', tk)                         # dòng Claude nằm trong thẻ tài khoản bàn, vốn ẩn ở chế độ mô phỏng (C12)
        self.assertIn('if(!live){el.hidden=true;return}', tk)       # B24-7: trang điều hành chỉ chạy trên máy chủ, không còn nhánh tramOn


if __name__ == '__main__':
    unittest.main()
