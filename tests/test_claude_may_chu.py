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
              'drive-loi-tat-lap', 'drive-tai-hong', 'gui-ket', 'o-day', 'trung-sua']    # mã trên main d70c741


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
        xau = ("lan'@gmail.com", 'lan"@gmail.com', '<a>@gmail.com', 'a\\b@gmail.com', 'a b@gmail.com', 'a@@gmail.com', 'a@gmail', '@gmail.com',
               'a@', 'a@b_c.com', 'x' * 65 + '@gmail.com', 'a@' + 'b' * 101 + '.com', 'lan\x01@gmail.com', 'nhânviênd@gmail.com', 5, None, True)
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

    def test_van_de_khong_doi(self):
        """Ca 55, R6: không thêm mã nào vào mien.VAN_DE cho Claude (bài canh: đạt sẵn trên main)."""
        self.assertEqual(sorted(mien.VAN_DE), VAN_DE_GOC)
        self.assertFalse([m for m in mien.VAN_DE if 'claude' in m])


class ClaudeTrenTrang(_NenKho):
    """Ca 47-52, 55: staff[i].claude và dòng Cần để ý trên /api/state thật (kho tạm)."""

    def test_email_theo_phien(self):
        """Ca 52 (D4): trang có mật khẩu mà không phiên thì email không có ở đâu trong câu trả lời; có phiên hay chưa đặt mật khẩu thì có."""
        self.ke('An', claude(email=EMAIL_RIENG))
        raw, s = lay_state()                                         # chưa đặt mật khẩu: trang mở, có email
        u = ban_trong(s, 'An')
        self.assertNotIn('claude_loc', u)
        self.assertEqual(set(u['may_nay']), {'may', 'ban', 'thay', 'luc', 'van_de'})       # may_nay giữ dạng cũ (E7)
        self.assertEqual(u['claude']['email'], EMAIL_RIENG)
        self.assertIs(u['claude']['co_email'], True)
        ck = dang_nhap_quan_tri(self)
        raw, s = lay_state()                                         # có mật khẩu, không phiên
        self.assertNotIn(EMAIL_RIENG, raw)
        u = ban_trong(s, 'An')
        self.assertNotIn('email', u['claude'])
        self.assertIs(u['claude']['co_email'], True)
        self.assertEqual(u['claude']['tt'], 'da-dang-nhap')
        self.assertNotIn('claude_loc', u)
        raw, s = lay_state(ck)                                       # có phiên
        self.assertEqual(ban_trong(s, 'An')['claude']['email'], EMAIL_RIENG)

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
        """N4: lỗi bất ngờ khi dựng staff[i].claude chỉ ghi lỗi; bàn đó hiện không rõ, /api/state và ban-nay.json vẫn có."""
        self.ke('An', claude())
        loi = []

        def hong(_ten):
            raise RuntimeError('thử')
        with mock.patch.object(mc.claude_cap, 'cc_co', hong), mock.patch.object(mc.web, 'logerr', lambda *a, **k: loi.append(1)):
            s = mc.web.snapshot(0)
        self.assertEqual(ban_trong(s, 'An')['claude']['tt'], 'khong-ro')
        self.assertTrue(loi)


class KhongRoEmail(_NenKho):
    """Ca 53 (bài canh, đạt sẵn trên main): email Claude không ra bản chung, ban-nay.json, nhật ký, báo cáo, Telegram, cửa MCP."""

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
        with mc.nen.lock:
            s0 = json.loads(json.dumps(mc.nen.snap))
        tin.append('\n'.join(w['text'] for w in mc.bao_cao.attention(s0) if w['muc'] != mien.THAP))   # đúng phần auto_loop gửi Telegram
        self.assertNotIn(EMAIL_RIENG, '\n'.join(tin))
        spec_mcp = importlib.util.spec_from_file_location('cua_mcp_claude', os.path.join(GOC, 'cong-cu', 'mcp-may-chu.py'))
        cua = importlib.util.module_from_spec(spec_mcp)
        spec_mcp.loader.exec_module(cua)
        chu = cua.tinh_hinh({})[0]                                                    # cửa MCP tinh_hinh đọc /api/state thật; trả (chữ, lỗi?)
        self.assertIsInstance(chu, str)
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
        self.ke('An', claude())
        self.ke('Binh', claude())

    def xoa_dau(self):
        try:
            os.remove(mc.claude_cap.CC_FILE)
        except OSError:
            pass
        mc.claude_cap.cc_nap()

    def ban_nay(self, ten):
        srv.TT.update(khoa='', luc=0)
        srv.TT_RIENG.clear()
        srv.tt_ghi()
        with open(os.path.join(self.hop[ten], 'ban-nay.json'), encoding='utf-8') as f:
            return json.load(f)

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
        self.assertEqual(post('/api/act', {'do': 'claude_cap', 'ban': 'An', 'cap': True})[0], 200)   # có phiên

    def test_tep_dau_hong(self):
        os.makedirs(os.path.dirname(mc.claude_cap.CC_FILE), exist_ok=True)
        for hong in ('{hỏng', '[1, 2]', '{"v": 1, "ban": ["An"]}', '{"v": 1, "ban": {"An": "x"}}'):
            with open(mc.claude_cap.CC_FILE, 'w', encoding='utf-8') as f:
                f.write(hong)
            loi = []
            with mock.patch.object(mc.claude_cap, 'logerr', lambda *a, **k: loi.append(1)):
                mc.claude_cap.cc_nap()
            self.assertFalse(mc.claude_cap.cc_co('An'), hong)
            self.assertNotIn('claude_da_cap', self.ban_nay('An'), hong)
            self.assertEqual(len(loi), 1, hong)                                        # ghi lỗi một lần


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
                                 'Claude Code: đang cài · Chưa cấp tài khoản Claude', 'Claude Code: không rõ (Bàn Việc chưa báo) · Chưa cấp tài khoản Claude'])
        for x in d:
            self.assertNotIn('  ', x)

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
        self.assertIn('if(!live||tramOn){el.hidden=true;return}', tk)


if __name__ == '__main__':
    unittest.main()
