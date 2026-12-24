# -*- coding: utf-8 -*-
"""Hộp thư giữa máy chủ và Bàn Việc: vòng đời một việc, tên cũ của hộp thư, và hợp đồng hai bên qua các file mẫu trong tests/mau-hop-thu.

Chạy cùng mọi kiểm thử khác: python van-phong/test_server.py (hay chỉ file này: python van-phong/test_server.py test_hop_thu)."""
from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)


class HopThu(unittest.TestCase):
    def test_vong_doi_mot_viec_tu_giao_toi_xong(self):
        code, j = post('/api/act', {'do': 'assign', 'staff': 'An', 'text': 'Soạn báo giá cho công ty A'})
        self.assertIn('msg', j)
        hub = os.path.join(KHO, 'Nhan-vien', 'An', '_hop-thu')
        (fn,) = os.listdir(os.path.join(hub, 'viec-moi'))
        with open(os.path.join(hub, 'viec-moi', fn), encoding='utf-8') as f:
            self.assertTrue(f.read().startswith('---\ngiao-thuc: 1\nid: ' + fn[:-3] + '\ncho: An\n'))
        with open(os.path.join(hub, 'trang-thai', 'claude-1.json'), 'w', encoding='utf-8') as f:
            json.dump({'viec': 'Đang soạn báo giá'}, f)
        with open(os.path.join(hub, 'trang-thai', 'hong.json'), 'w') as f:
            f.write('khong phai json')
        srv.stats(srv.walk())
        h = hop_thu.doc(KHO, 'An', time.time())
        self.assertEqual((h['inbox'], h['doing'], h['done']), (1, 0, 0))
        self.assertEqual([a['name'] for a in h['agents']], ['claude-1'])
        self.assertTrue(h['agents'][0]['active'])
        self.assertEqual(h['tasks'][0]['title'], 'Soạn báo giá cho công ty A')
        # Claude của An nhận việc bằng cách chuyển file
        os.makedirs(os.path.join(hub, 'dang-lam', 'claude-1'))
        os.replace(os.path.join(hub, 'viec-moi', fn), os.path.join(hub, 'dang-lam', 'claude-1', fn))
        srv.stats(srv.walk())
        s = srv.snapshot(0)
        (t,) = [x for x in s['tasks'] if x['staff'] == 'An']
        self.assertEqual((t['state'], t['agent']), ('dang-lam', 'claude-1'))
        self.assertTrue(any(e.get('kind') == 'hub' and e.get('task') == t['id'] and 'nhận việc' in e['text'] for e in srv.events))
        # làm xong: thêm kết quả rồi chuyển sang viec-xong
        with open(os.path.join(hub, 'dang-lam', 'claude-1', fn), 'a', encoding='utf-8') as f:
            f.write('\n## Kết quả\nBáo giá ở Bao-gia\\A.docx\n')
        os.replace(os.path.join(hub, 'dang-lam', 'claude-1', fn), os.path.join(hub, 'viec-xong', fn))
        srv.stats(srv.walk())
        (t,) = [x for x in srv.snapshot(0)['tasks'] if x['staff'] == 'An']
        self.assertEqual(t['state'], 'xong')
        self.assertIn('Báo giá ở', t['ket_qua'])
        self.assertTrue(any(e.get('kind') == 'hub' and 'làm xong' in e['text'] and 'Báo giá ở' in e['text'] for e in srv.events))
        self.assertNotIn('tasks', srv.snapshot(0)['staff'][0])

    def test_hop_thu_ten_cu_van_doc_duoc_nhung_khong_ghi_vao(self):
        kho2 = os.path.join(TMP, 'Kho-cu')
        cu = os.path.join(kho2, 'Nhan-vien', 'NhanvienD', '_thien-khu', 'viec-moi')
        os.makedirs(cu)
        with open(os.path.join(cu, '20261112-090000-aaaa.md'), 'w', encoding='utf-8') as f:
            f.write('---\nthien-khu: 1\nid: 20261112-090000-aaaa\ncho: NhanvienD\n---\nViệc giao từ thời tên cũ\n')
        h = hop_thu.doc(kho2, 'NhanvienD', time.time())
        self.assertEqual((h['inbox'], h['tasks'][0]['v'], h['tasks'][0]['title']), (1, 1, 'Việc giao từ thời tên cũ'))
        hop_thu.dat_viec(kho2, 'NhanvienD', 'Việc mới sau khi đổi tên', datetime.datetime(2026, 11, 13, 9, 0, 0))
        self.assertEqual(len(os.listdir(cu)), 1)  # việc mới không rơi vào thư mục tên cũ
        self.assertEqual(len(os.listdir(os.path.join(kho2, 'Nhan-vien', 'NhanvienD', '_hop-thu', 'viec-moi'))), 1)
        self.assertEqual(hop_thu.doc(kho2, 'NhanvienD', time.time())['inbox'], 2)

    def test_hop_thu_khong_bi_dem_la_ho_so(self):
        post('/api/act', {'do': 'assign', 'staff': 'Binh', 'text': 'Một việc thử nghiệm'})
        self.assertFalse(any('_hop-thu' in rel or '_thien-khu' in rel for rel in srv.walk()))

    def test_khong_giao_cho_nguoi_la_hoac_viec_qua_ngan(self):
        self.assertIn('error', post('/api/act', {'do': 'assign', 'staff': '..', 'text': 'Một việc thử nghiệm'})[1])
        self.assertIn('error', post('/api/act', {'do': 'assign', 'staff': 'An', 'text': 'ngắn'})[1])

    def test_trang_thai_co_danh_sach_can_de_y(self):
        W = srv.snapshot(0)['watch']
        self.assertTrue(any(w['ma'] == 'linh-canh' for w in W))
        self.assertTrue(all(set(w) == {'muc', 'ma', 'text', 'goi_y', 'do', 'nut', 'ai'} for w in W))

    def test_khong_ai_bi_nhac_chua_gui_file(self):
        """B43: máy chủ không quét thư mục bàn nên không nhắc "chưa gửi file" hay "vắng" với bàn nào, kể cả đội máy chủ."""
        with srv.lock:
            trang = json.loads(json.dumps(srv.snap))
        w = srv.attention(dict(trang, staff_base=[{'name': srv.DOI_NGUOI, 'last': None}, {'name': 'NhanvienD', 'last': None}]))
        self.assertEqual([x['ai'] for x in w if x['ma'] in ('chua-gui', 'vang')], [])


MAU = os.path.join(GOC, 'tests', 'mau-hop-thu', '_hop-thu')
EXE_MAU = b'Ban Viec gia, chi de kiem thu hop dong hop thu.\n' * 4     # mã băm và cỡ khớp cap-nhat/phien-ban.json
MK_TAM, MK_RIENG = 'MAUT-HUKE-EMTH', 'mat-khau-mau-cua-lan'          # mật khẩu mẫu của tai-khoan và mat-khau, chỉ dùng ở đây


class HaiBenCungHieu(unittest.TestCase):
    """Hợp đồng hộp thư. Máy chủ (van-phong/thienkhu) và Bàn Việc (tram) không dùng chung mã, chỉ gặp nhau qua file trong thư mục của bàn.
    tests/mau-hop-thu giữ một mẫu cho mỗi loại file trong docs/GIAO-THUC.md. Hai bên cùng đọc mẫu và phải hiểu như nhau; bên ghi phải ghi ra đúng dạng mẫu."""

    def setUp(self):
        self.kho = tempfile.mkdtemp(dir=TMP)
        self.nha = os.path.join(self.kho, 'Nhan-vien', 'NhanvienD')    # thư mục của bàn NhanvienD: trên máy chủ và trên máy NhanvienD là một, Syncthing giữ cho khớp
        self.hop = os.path.join(self.nha, '_hop-thu')
        shutil.copytree(MAU, self.hop, copy_function=shutil.copyfile)   # giờ sửa là lúc chép: nhịp tim và lời tự kể còn mới
        with open(os.path.join(self.hop, 'cap-nhat', 'Tram.exe'), 'wb') as f:
            f.write(EXE_MAU)
        self.now = time.time()

    def mau(self, rel):
        with open(os.path.join(MAU, *rel.split('/')), encoding='utf-8') as f:
            return f.read()

    def doc_json(self, p):
        with open(p, encoding='utf-8') as f:
            return json.load(f)

    def test_viec_cho_hai_ben_doc_cung_loi_giao_va_cung_vai(self):
        d = os.path.join(self.hop, 'viec-moi')
        ten = sorted(os.listdir(d))
        self.assertEqual(len(ten), 6)
        can = {}
        for f in ten:
            with open(os.path.join(d, f), encoding='utf-8-sig', errors='replace') as fh:   # như Bàn Việc đọc việc vừa nhận
                _, loi_bv = tram.tach(fh.read(20000))
            loi_mc, can_mc = hop_thu.than_viec(self.kho, 'NhanvienD', f[:-3])
            self.assertEqual(loi_bv, loi_mc, f)                         # Claude trên máy NhanvienD nhận đúng lời máy chủ đang hiện
            self.assertEqual(tram.can_cua(os.path.join(d, f)), can_mc, f)
            can[f[:-3]] = can_mc
        self.assertEqual({k: v for k, v in can.items() if v}, {'20261117-091500-37ae': 'doi-chieu', '20261117-093000-9a9a': 'bao-gia'})
        h = hop_thu.doc(self.kho, 'NhanvienD', self.now)
        self.assertEqual((h['inbox'], h['doing'], h['done']), (6, 1, 1))
        v = {t['id']: t for t in h['tasks']}
        self.assertEqual((v['20261112-090000-aaaa']['v'], v['20261117-090000-829d']['v'], v['viec-kieu-cu']['v']), (1, 1, 0))   # khoá tên cũ; kiểu cũ là bản 0
        self.assertEqual((v['viec-kieu-cu']['cho'], v['viec-kieu-cu']['title']), ('NhanvienD', 'Chép danh sách khách hàng mới vào sổ.'))
        self.assertEqual(v['20261117-091500-37ae']['title'], 'Đối chiếu công nợ khách hàng Hoà Phát tháng 11')
        self.assertEqual(v['20261117-094000-0f0f']['title'], '---')                     # phần đầu không đóng: cả file là lời giao, không đoán

    def test_may_chu_ghi_viec_dung_dang_mau(self):
        for rel in ('viec-moi/20261117-090000-829d.md', 'viec-moi/20261117-091500-37ae.md', 'dang-lam/claude-2/20261117-080000-b94b.md'):
            text = self.mau(rel)
            meta, loi = tram.tach(text)
            luc = datetime.datetime.strptime(meta['luc'], '%Y-%m-%dT%H:%M:%S')
            self.assertEqual(mien.ma_viec(luc, loi), meta['id'])                                      # mã việc: giờ giao và bốn ký tự băm của lời giao
            self.assertEqual(mien.soan_viec(meta['id'], meta['cho'], loi, luc, can=meta.get('can', '')), text)
        kho = tempfile.mkdtemp(dir=TMP)
        text = self.mau('viec-moi/20261117-091500-37ae.md')
        meta, loi = tram.tach(text)
        ma = hop_thu.dat_viec(kho, 'NhanvienD', loi, datetime.datetime(2026, 11, 17, 9, 15), can='doi-chieu')
        with open(os.path.join(kho, 'Nhan-vien', 'NhanvienD', '_hop-thu', 'viec-moi', ma + '.md'), encoding='utf-8', newline='') as f:
            self.assertEqual(f.read(), text)

    def test_moi_tac_nhan_nhan_dung_viec_may_chu_danh_cho_vai_cua_no(self):
        ten = lambda p: os.path.basename(p)[:-3] if p else None    # noqa: E731
        self.assertEqual(ten(tram.nhan(self.hop, 'claude-2', 'doi-chieu')), '20261117-080000-b94b')   # việc đang làm dở của chính mình trước
        self.assertEqual(ten(tram.nhan(self.hop, 'claude-3', 'doi-chieu')), '20261117-091500-37ae')
        self.assertEqual(ten(tram.nhan(self.hop, 'claude-4', 'bao-gia')), '20261117-093000-9a9a')      # vai viết hoa trong file vẫn là vai đó
        self.assertEqual(ten(tram.nhan(self.hop, 'claude-1')), '20261112-090000-aaaa')                 # không giữ vai: việc không đòi vai, cũ trước
        self.assertIsNone(tram.nhan(self.hop, 'claude-5', 'hop-dong'))                                 # không việc nào cho vai này: để nguyên
        v = {t['id']: (t['state'], t['agent']) for t in hop_thu.doc(self.kho, 'NhanvienD', self.now)['tasks']}
        self.assertEqual([v[k] for k in ('20261117-080000-b94b', '20261117-091500-37ae', '20261117-093000-9a9a', '20261112-090000-aaaa', '20261117-090000-829d')],
                         [('dang-lam', 'claude-2'), ('dang-lam', 'claude-3'), ('dang-lam', 'claude-4'), ('dang-lam', 'claude-1'), ('cho', '')])

    def test_ban_viec_tra_ket_qua_dung_dang_mau_va_may_chu_doc_ra(self):
        rel = 'viec-xong/claude-1/20261116-150000-61d4.md'
        text = self.mau(rel)
        dau, kq = text.split('\n\n## Kết quả\n')
        os.remove(os.path.join(self.hop, *rel.split('/')))
        p = os.path.join(self.hop, 'dang-lam', 'claude-1', '20261116-150000-61d4.md')
        os.makedirs(os.path.dirname(p))
        with open(p, 'w', encoding='utf-8', newline='\n') as f:     # như máy chủ ghi: xuống dòng kiểu Unix trên mọi máy
            f.write(dau)
        dich = tram.tra(p, self.hop, 'claude-1', kq)
        with open(dich, encoding='utf-8', newline='') as f:
            self.assertEqual(f.read(), text)
        self.assertEqual(hop_thu.than_xong(self.kho, 'NhanvienD', '20261116-150000-61d4'),
                         ('Rà hợp đồng thuê bãi, đánh dấu điều khoản phạt.', '', kq.strip()))
        t = hop_thu.tim_viec(self.kho, 'NhanvienD', '20261116-150000-61d4')
        self.assertEqual((t['state'], t['agent'], t['ket_qua']), ('xong', 'claude-1', kq.strip()))

    def test_nhip_tim(self):
        for ten in ('claude-1', 'claude-2'):
            mau = json.loads(self.mau('trang-thai/%s.json' % ten))
            d = tempfile.mkdtemp(dir=TMP)
            tram.bao(d, ten, mau['viec'], vai=mau['vai'], nguon=mau['nguon'], ky_nang=mau['ky_nang'])
            moi = self.doc_json(os.path.join(d, 'trang-thai', ten + '.json'))
            self.assertEqual((dict(moi, tram=0), moi['tram']), (dict(mau, tram=0), tram.PHIEN_BAN))      # Bàn Việc ghi đúng dạng mẫu, kèm số bản đang chạy
        a = {x.pop('name'): x for x in hop_thu._claude(self.hop, self.now)}
        for x in a.values():
            x.pop('t')
        self.assertEqual(a, {'claude-1': {'viec': 'Đang soạn báo giá cho công ty Minh Long', 'active': True, 'tram': 25, 'vai': '', 'nguon': 'claude', 'ky_nang': ['bao-gia']},
                             'claude-2': {'viec': 'Tổng hợp phiếu cân tuần này thành bảng kê', 'active': True, 'tram': 25, 'vai': 'doi-chieu', 'nguon': 'claude',
                                          'ky_nang': ['doi-chieu', 'evidence-before-done']}})
        self.assertEqual(tram.vai_dang_truc(self.hop), ['doi-chieu'])          # Bàn Việc khác chung thư mục cũng đọc ra vai đang trực

    def test_xin_tai_lieu_va_cau_tra_loi(self):
        tra = os.path.join(self.hop, 'tra')
        os.rename(tra, tra + '-cat')                    # lúc máy chủ chưa trả lời
        self.assertEqual(tai_lieu.phieu_cho(self.kho, 'NhanvienD'), [('tl-20261117-093000-001', {'hoi': 'hợp đồng mua bán sắt vụn với Nguyễn Văn A'}),
                                                               ('tl-20261117-093100-002', {'chon': 17})])
        os.rename(tra + '-cat', tra)
        self.assertEqual(tai_lieu.phieu_cho(self.kho, 'NhanvienD'), [])                     # phiếu đã có câu trả lời thì thôi
        nha = tempfile.mkdtemp(dir=TMP)
        for mau, ma in ((json.loads(self.mau('xin/tl-20261117-093000-001.json')), tram.xin_tai_lieu(nha, hoi='  hợp đồng mua bán   sắt vụn với Nguyễn Văn A ')),
                        (json.loads(self.mau('xin/tl-20261117-093100-002.json')), tram.xin_tai_lieu(nha, chon='17'))):
            self.assertRegex(ma, r'^[0-9a-z\-]{6,40}$')                                    # tên phiếu hợp với điều máy chủ nhận
            self.assertEqual(self.doc_json(os.path.join(nha, '_hop-thu', 'xin', ma + '.json')), mau)
        kho = tempfile.mkdtemp(dir=TMP)
        for ma in ('tl-20261117-093000-001', 'tl-20261117-093100-002'):
            mau = json.loads(self.mau('tra/%s.json' % ma))
            tai_lieu.tra_loi(kho, 'NhanvienD', ma, {k: v for k, v in mau.items() if k != 'ma'})
            self.assertEqual(self.doc_json(os.path.join(kho, 'Nhan-vien', 'NhanvienD', '_hop-thu', 'tra', ma + '.json')), mau)   # máy chủ trả lời đúng dạng mẫu
            self.assertEqual(tram.doc_tra(self.nha, ma), mau)
        dong = [(17, '[Hợp đồng] Hợp đồng mua bán sắt vụn - Nguyễn Văn A.docx, Nhan-vien/Binh, 14/11/2026'),
                (23, '[Hợp đồng] Phụ lục hợp đồng - Nguyễn Văn A.pdf, Chung/Hop-dong, 15/11/2026')]
        self.assertEqual(tram.noi_tra(tram.doc_tra(self.nha, 'tl-20261117-093000-001')), ('Có 2 tài liệu khớp. Chọn đúng tài liệu cần lấy.', dong))
        self.assertEqual(tram.noi_tra(tram.doc_tra(self.nha, 'tl-20261117-093100-002')), ('Đã lấy về: Tai-lieu-nhan/Hợp đồng mua bán sắt vụn - Nguyễn Văn A.docx', dong[:1]))

    def test_van_de_ban_viec_tu_ke_chi_ma_va_so(self):
        p = os.path.join(self.hop, 'may-nay.json')
        with open(p, 'w', encoding='utf-8') as f:
            json.dump({'phien_ban': 49, 'thay': True, 'van_de': [{'ma': 'gui-ket', 'so': 2, 'ten': ['Luong.xlsx']}, {'ma': 'la', 'so': 1}, {'ma': 'o-day', 'so': True}]}, f)
        self.assertEqual(hop_thu.may_nay(self.hop, self.now)['van_de'], [{'ma': 'gui-ket', 'so': 2}, {'ma': 'o-day', 'so': 1}])   # mã lạ bỏ, tên file không lên trang

    def test_loi_tu_ke_cua_ban_viec(self):
        import khoi_dong
        p = os.path.join(self.hop, 'may-nay.json')
        self.assertEqual(hop_thu.may_nay(self.hop, self.now), {'may': 'MAY-NHANVIEND', 'ban': 25, 'thay': False, 'luc': os.path.getmtime(p), 'van_de': []})
        mau = json.loads(self.mau('may-nay.json'))
        d = tempfile.mkdtemp(dir=TMP)
        khoi_dong.ghi_may_nay(d, {k: v for k, v in mau.items() if k not in ('v', 'luc')})
        moi = self.doc_json(os.path.join(d, '_hop-thu', 'may-nay.json'))
        self.assertEqual(dict(moi, luc=0), dict(mau, luc=0))

    def test_may_nay_quay_ve_ben_ghi(self):
        """B27 (FR-023): Bàn Việc vừa quay về kể quay_ve trong may-nay.json đúng dạng mẫu may-nay-quay-ve.json (contracts/may-nay-quay-ve.md).
        Bên đọc (B27-2): test_quay_ve_may_chu_doc_mau_cu_va_mau_moi."""
        import khoi_dong
        mau = json.loads(self.mau('may-nay-quay-ve.json'))
        q = mau['quay_ve']
        self.assertEqual((sorted(q), q['ve'], q['tu'] > q['ve']), (['luc', 'tu', 've'], mau['phien_ban'], True))
        goc = tempfile.mkdtemp(dir=TMP)
        cu = (khoi_dong.GOC, tram.PHIEN_BAN)
        self.addCleanup(lambda: (setattr(khoi_dong, 'GOC', cu[0]), setattr(tram, 'PHIEN_BAN', cu[1])))
        khoi_dong.GOC, tram.PHIEN_BAN = goc, q['ve']
        khoi_dong.nho_ban('hong', 'a' * 64, q['tu'], quay_ve=q)
        d = tempfile.mkdtemp(dir=TMP)
        khoi_dong.ghi_may_nay(d, dict({k: v for k, v in mau.items() if k not in ('v', 'luc', 'quay_ve')}, quay_ve=khoi_dong.quay_ve_hien()))
        moi = self.doc_json(os.path.join(d, '_hop-thu', 'may-nay.json'))
        self.assertEqual(dict(moi, luc=0), dict(mau, luc=0))

    def test_quay_ve_may_chu_doc_mau_cu_va_mau_moi(self):
        """FR-023 (B27-2, bên đọc): mẫu may-nay.json cũ không có quay_ve; mẫu mới may-nay-quay-ve.json cho đúng tu, ve. Bên ghi (Bàn Việc) thêm ở PR B27-1."""
        self.assertIsNone(hop_thu.may_nay_quay_ve(self.hop, self.now))
        self.assertIsNone(hop_thu.doc(self.kho, 'NhanvienD', self.now)['quay_ve'])
        os.replace(os.path.join(self.hop, 'may-nay-quay-ve.json'), os.path.join(self.hop, 'may-nay.json'))
        self.assertEqual(hop_thu.may_nay_quay_ve(self.hop, self.now), {'tu': 70, 've': 69})
        self.assertEqual(hop_thu.doc(self.kho, 'NhanvienD', self.now)['quay_ve'], {'tu': 70, 've': 69})
        self.assertEqual(hop_thu.may_nay(self.hop, self.now)['ban'], 69)                    # khoá mới không đổi cách đọc khoá cũ

    def test_may_nay_xac_minh(self):
        """B36 (GIAO-THUC mục 17g): khoá xac_minh của may-nay.json. Mẫu cũ không có khoá; Bàn Việc ghi đúng dạng mẫu may-nay-xac-minh.json
        (may_nay_gon giữ khoá này); máy chủ đọc ra đúng mã, khoá mới không đổi cách đọc khoá cũ."""
        import khoi_dong
        mau = json.loads(self.mau('may-nay-xac-minh.json'))
        self.assertEqual(hop_thu.may_nay_xac_minh(self.hop, self.now), '')
        d = tempfile.mkdtemp(dir=TMP)
        khoi_dong.ghi_may_nay(d, khoi_dong.may_nay_gon({k: v for k, v in mau.items() if k not in ('v', 'luc')}))
        self.assertEqual(dict(self.doc_json(os.path.join(d, '_hop-thu', 'may-nay.json')), luc=0), dict(mau, luc=0))
        os.replace(os.path.join(self.hop, 'may-nay-xac-minh.json'), os.path.join(self.hop, 'may-nay.json'))
        self.assertEqual(hop_thu.may_nay_xac_minh(self.hop, self.now), mau['xac_minh'])
        self.assertEqual(hop_thu.may_nay(self.hop, self.now)['ban'], mau['phien_ban'])

    def test_gop_y_va_loi_dap(self):
        mau, dap = json.loads(self.mau('gop-y/20261117-094500-ab12.json')), json.loads(self.mau('gop-y-tra/20261117-094500-ab12.json'))
        self.assertEqual(gop_y.doc(self.kho, ['NhanvienD']), [{'ban': 'NhanvienD', 'ma': mau['ma'], 'loai': mau['loai'], 'nd': mau['nd'], 'nguoi': mau['nguoi'], 'may': mau['may'],
                                                         'luc': mau['luc'], 'xem': True, 'tra': dap['tra']}])
        self.assertEqual(gy_bv.xem(self.nha)['ds'], [{'ma': mau['ma'], 'loai': mau['loai'], 'nd': mau['nd'], 'luc': mau['luc'], 'xem': True, 'tra': dap['tra']}])
        d = tempfile.mkdtemp(dir=TMP)
        ma = gy_bv.gui(d, mau['loai'], mau['nd'], nguoi=mau['nguoi'], may=mau['may'], now=mau['luc'])
        self.assertEqual(dict(self.doc_json(os.path.join(d, '_hop-thu', 'gop-y', ma + '.json')), ma=''), dict(mau, ma=''))   # Bàn Việc ghi đúng dạng mẫu
        os.remove(os.path.join(self.hop, 'gop-y-tra', mau['ma'] + '.json'))
        gop_y.da_xem(self.kho, 'NhanvienD', mau['ma'], dap['tra'], dap['luc'])
        self.assertEqual(self.doc_json(os.path.join(self.hop, 'gop-y-tra', mau['ma'] + '.json')), dap)                    # máy chủ đáp đúng dạng mẫu

    def test_bao_xoa_va_lay_lai(self):
        bao, xin, tra = (json.loads(self.mau(r)) for r in ('da-xoa/20261117-101500-c0de.json', 'lay-lai/20261117-102000-be11.json', 'lay-lai-tra/20261117-102000-be11.json'))
        ds = [(os.path.join('Hop-dong', 'Hợp đồng mua bán sắt vụn - Nguyễn Văn A.docx'), 48 * 1024), ('Bao-gia-thang-11.xlsx', 12 * 1024 - 100)]
        self.assertEqual(lay_lai.phieu_bao(bao['ma'], ds, bao['luc']), bao)                       # máy chủ ghi phiếu báo đúng dạng mẫu
        x = ll_bv.xem(self.nha, tra['luc'] + 60)
        self.assertEqual([(m['bao'], m['duong'], m['ten'], m['cho'], m['kb'], m['tt']) for m in x['ds']],
                         [(bao['ma'], bao['ds'][0]['duong'], bao['ds'][0]['ten'], 'Hop-dong', 48, '')])       # file máy chủ đã lấy lại thì không bày nữa
        self.assertEqual([(v['ten'], v['cho']) for v in x['vua']], [('Bao-gia-thang-11.xlsx', '')])
        d = tempfile.mkdtemp(dir=TMP)
        shutil.copytree(os.path.join(self.hop, 'da-xoa'), os.path.join(d, '_hop-thu', 'da-xoa'))
        ma, so, _ = ll_bv.xin(d, bao=bao['ma'], duong='Bao-gia-thang-11.xlsx', now=xin['luc'])
        self.assertEqual(dict(self.doc_json(os.path.join(d, '_hop-thu', 'lay-lai', ma + '.json')), ma=''), dict(xin, ma=''))   # Bàn Việc ghi phiếu xin đúng dạng mẫu
        self.assertEqual(set(tra), {'v', 'ma', 'tt', 'so', 'ds', 'loi_ds', 'loi', 'luc'})        # câu trả lời máy chủ ghi (lấy lại ngừng chạy từ B43; giữ để đọc phiếu cũ)
        self.assertEqual((lay_lai.DA_XOA, lay_lai.XIN, lay_lai.TRA, lay_lai.NHIEU, lay_lai.CUA_SO), (ll_bv.DA_XOA, ll_bv.XIN, ll_bv.TRA, ll_bv.NHIEU, ll_bv.CUA_SO))

    def test_tai_khoan_va_mat_khau_rieng(self):
        tk = khoa.doc(self.nha)
        self.assertEqual(tk, json.loads(self.mau('tai-khoan/001794750000000.json')))
        self.assertEqual(tai_khoan.moi_nhat(self.kho, 'NhanvienD'), tk)                                # hai bên chọn cùng một bản
        r = khoa.doc_rieng(self.nha, tk)
        self.assertTrue(khoa._khop(MK_RIENG, r) and khoa._khop(MK_TAM, tk))                       # mã băm hai bên tính như nhau
        self.assertEqual(tai_khoan.xem(self.kho, 'NhanvienD'), {'co': True, 'khoa': False, 'quyen': ['ke-toan'], 'luc': 1794750000.0, 'tam': False,
                                                         'ten': 'Nguyễn Thị Mẫu', 'doi_luc': 1794753600.0})
        self.assertEqual(khoa.tinh_trang(self.nha), {'co_tk': True, 'bi_khoa': False, 'ten': 'Nguyễn Thị Mẫu'})
        tai_khoan.doi(self.kho, 'NhanvienD', 1794760000.0, khoa=True)                                  # khoá bàn: bản mới cùng lần cấp
        tk2 = khoa.doc(self.nha)
        self.assertEqual((tk2['khoa'], khoa.doc_rieng(self.nha, tk2)), (True, r))
        tai_khoan.ghi(self.kho, 'NhanvienD', tai_khoan.soan('NhanvienD', 'MOIC-APLA-IMAU', [], 1794770000.0))   # cấp lại: mật khẩu riêng hết hiệu lực
        tk3 = khoa.doc(self.nha)
        self.assertEqual((tk3['quyen'], tk3['khoa'], khoa.doc_rieng(self.nha, tk3), khoa._khop('MOIC-APLA-IMAU', tk3)), ([], False, None, True))

    def test_tien_ngan_hang_va_loi_giai_trinh(self):
        self.assertEqual((nh_bv.LOAI_RA, nh_bv.LOAI_VAO, nh_bv.CAN_GHI_CHU), (ngan_hang.LOAI_RA, ngan_hang.LOAI_VAO, ngan_hang.CAN_GHI_CHU))
        id3, id4 = '0000aaaa-0000-4000-8000-000000000003', '0000aaaa-0000-4000-8000-000000000004'
        b3, b4 = (json.loads(self.mau('ngan-hang/2026-11/%s.json' % i)) for i in (id3, id4))
        x = nh_bv.xem(self.nha, self.now)
        self.assertEqual([b['id'] for b in x['cho']], [id4])
        self.assertEqual([(b['id'], b['loai'], b['tien'], b['goi_y']) for b in x['xong']], [(id3, 'Chi lương', 9000000, 'Chi lương')])
        self.assertEqual(ngan_hang.doc_giai_trinh(self.hop, 'NhanvienD'), [{'id': id3, 'loai': 'Chi lương', 'ghi_chu': '', 'nguoi': 'Kế toán An', 'ban': 'NhanvienD', 'luc': 1794800000}])
        hop = tempfile.mkdtemp(dir=TMP)
        for b in (b3, b4):                                     # máy chủ đặt khoản đúng dạng mẫu: không số dư, số tài khoản chỉ bốn số cuối
            g = dict(b, tk='012345' + b['tk'], du=123456789)
            g.pop('v'), g.pop('goi_y')
            self.assertTrue(ngan_hang.phat(hop, g))
            self.assertEqual(self.doc_json(os.path.join(hop, 'ngan-hang', '2026-11', b['id'] + '.json')), b)
        mau = json.loads(self.mau('giai-trinh/2026-11/%s.json' % id3))
        os.remove(os.path.join(self.hop, 'giai-trinh', '2026-11', id3 + '.json'))
        nh_bv.giai_trinh(self.nha, id3, mau['loai'], mau['ghi_chu'], nguoi=mau['nguoi'], now=mau['luc'])
        self.assertEqual(self.doc_json(os.path.join(self.hop, 'giai-trinh', '2026-11', id3 + '.json')), mau)            # Bàn Việc ghi đúng dạng mẫu

    def test_ban_moi_may_chu_dat_vao_hop_thu(self):
        import khoi_dong
        d = os.path.join(self.hop, 'cap-nhat')
        self.assertEqual(khoi_dong._ban_trong(d), (os.path.join(d, 'Tram.exe'), 99999))
        self.assertEqual(khoi_dong.ban_moi_gi(os.path.join(d, 'Tram.exe')), ['Bản mẫu chỉ để kiểm thử: không bao giờ được phát hành.'])
        pb = tempfile.mkdtemp(dir=TMP)                       # thư mục phát hành Chung\Claude\tram mang đúng bản mẫu
        for f in ('phien-ban.json', 'Tram.exe'):
            shutil.copyfile(os.path.join(d, f), os.path.join(pb, f))
        ph = hop_thu.ban_phat_hanh(pb)
        kho = tempfile.mkdtemp(dir=TMP)
        self.assertTrue(hop_thu.dat_ban_moi(kho, 'NhanvienD', pb, ph))
        moi = os.path.join(kho, 'Nhan-vien', 'NhanvienD', '_hop-thu', 'cap-nhat')
        self.assertEqual(self.doc_json(os.path.join(moi, 'phien-ban.json')), json.loads(self.mau('cap-nhat/phien-ban.json')))   # máy chủ đặt đúng dạng mẫu
        self.assertEqual(khoi_dong._ban_trong(moi), (os.path.join(moi, 'Tram.exe'), 99999))
        with open(os.path.join(moi, 'Tram.exe'), 'ab') as f:
            f.write(b'x')
        self.assertIsNone(khoi_dong._ban_trong(moi))                                         # về chưa trọn hay bị sửa thì không nhận

    def test_thu_muc_drive_trong_ban_nay(self):
        """Bản 63 (docs/GIAO-THUC.md mục 17c): máy chủ gửi mã thư mục bàn trên Drive trong ban-nay.json, Trạm đọc ra đúng mã và tên đó."""
        import lo_drive
        mau = json.loads(self.mau('ban-nay.json'))
        bn = lo_drive.doc_ban_nay(self.nha)                                                         # Trạm đọc mẫu như đọc tệp máy chủ ghi
        self.assertEqual(bn, mau)
        self.assertEqual(lo_drive.doc_thu_muc_drive(bn), mau['thu_muc_drive'])
        self.assertEqual(lo_drive.doc_thu_muc_drive(dict(mau, thu_muc_drive=dict(mau['thu_muc_drive'], ma='a/b'))), None)   # sai luật là như không có
        self.assertIsNone(lo_drive.doc_thu_muc_drive({k: v for k, v in mau.items() if k != 'thu_muc_drive'}))           # bản máy chủ cũ: không có khoá
        # Máy chủ ghi: sổ của phòng Drive có thư mục bàn An mang mã của mẫu, trần drive_chi_ban là An
        so_p = os.path.join(KHO, tai_lieu.LUU_TRU, tai_lieu.DRIVE_GOC, tai_lieu.DRIVE_SO)
        ch_p = os.path.join(KHO, '_DAU-NAO', 'cau-hinh.json')
        hop = os.path.join(KHO, 'Nhan-vien', 'An', hop_thu.TEN)
        bn_p = os.path.join(hop, 'ban-nay.json')
        giu = {}
        for p in (so_p, ch_p, bn_p):
            if os.path.isfile(p):
                with open(p, 'rb') as f:
                    giu[p] = f.read()

        def tra():
            for p in (so_p, ch_p, bn_p):
                if p in giu:
                    with open(p, 'wb') as f:
                        f.write(giu[p])
                elif os.path.isfile(p):
                    os.remove(p)
        self.addCleanup(tra)
        os.makedirs(os.path.dirname(so_p), exist_ok=True)
        os.makedirs(hop, exist_ok=True)
        ma = mau['thu_muc_drive']['ma']
        with open(so_p, 'w', encoding='utf-8') as f:
            json.dump({'v': 1, 'ghim': {}, 'nguon': [{'ten': '01_LamViec_NhanSu/An', 'duong': '', 'noi': 'ma', 'dich': '01_LamViec_NhanSu',
                                                       'con': 'An', 'folder_id': ma}]}, f)
        c = json.loads(giu[ch_p].decode('utf-8-sig')) if ch_p in giu else {}
        c.pop('drive_ban', None)
        c['drive_chi_ban'] = ['An']
        with open(ch_p, 'w', encoding='utf-8') as f:
            json.dump(c, f, ensure_ascii=False)
        cu = srv.TT_FILE
        srv.TT_FILE = os.path.join(tempfile.mkdtemp(dir=TMP), 'trang-thai.json')
        self.addCleanup(dat, 'TT_FILE', cu)
        self.addCleanup(srv.TT_RIENG.clear)
        srv.TT.update(khoa='', luc=0)
        srv.TT_RIENG.clear()
        srv.tt_ghi()
        ghi = self.doc_json(bn_p)
        self.assertEqual(ghi['thu_muc_drive'], {'ma': ma, 'ten': 'An'})                            # cùng dạng khoá của mẫu: chỉ mã và tên
        # tai_khoan_google là khoá tuỳ chọn: chỉ có khi bảng nhân sự có Họ và tên (data-model mục 5); claude_da_cap chỉ có ở bàn đã đánh dấu (mục 17e)
        self.assertEqual(set(ghi) - {'giao_dien', 'tai_khoan_google', 'claude_da_cap'}, set(mau) - {'tai_khoan_google', 'claude_da_cap'})   # đủ khoá của mẫu, không thêm khoá lạ
        self.assertNotIn('claude_da_cap', ghi)                                                     # bàn An của bài này chưa đánh dấu đã cấp Claude
        kieu = lambda x: 'so' if isinstance(x, (int, float)) and not isinstance(x, bool) else type(x).__name__   # noqa: E731  (giờ có thể là số thực)
        for k in set(mau) & set(ghi):
            self.assertEqual(kieu(ghi[k]), kieu(mau[k]), k)
        self.assertEqual(lo_drive.doc_thu_muc_drive(lo_drive.doc_ban_nay(os.path.dirname(hop))), {'ma': ma, 'ten': 'An'})   # Trạm đọc đúng tệp máy chủ ghi

    def test_tai_khoan_google_trong_mau_dung_gmail_chuan(self):
        """Spec 018 (data-model mục 5): Gmail trong mẫu tai_khoan_google là Gmail chuẩn máy chủ tính từ họ tên của mẫu."""
        from thienkhu import drive_nhac
        tk = json.loads(self.mau('ban-nay.json'))['tai_khoan_google']
        self.assertEqual(tk['gmail'], drive_nhac.gmail_chuan(tk['ho_ten']))
