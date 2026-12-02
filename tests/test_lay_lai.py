# -*- coding: utf-8 -*-
"""Lấy lại file xoá nhầm: máy chủ báo đúng bàn đã xoá, Bàn Việc bấm Lấy lại, bản cũ Syncthing giữ trên máy chủ về đúng chỗ cũ.
Xoá hàng loạt là báo động. Phiếu xin của bàn là dữ liệu: máy chủ chỉ chép lại file nó đã ghi là bàn đó mất, và không đè file nào."""
import errno
from pathlib import Path
import types
from unittest import mock

from khung import *  # noqa: F401,F403  (kho tạm, máy chủ tạm, các mô-đun và hàm dùng chung)


def nhan(t):
    return time.strftime('%Y%m%d-%H%M%S', time.localtime(t))


class LayLaiQuyTac(unittest.TestCase):
    """Quy tắc thuần (thienkhu/lay_lai.py): đọc tên bản cũ như Syncthing đặt, chọn đúng bản của lần xoá, chép lại không đè."""

    def setUp(self):
        self.goc = tempfile.mkdtemp(dir=TMP)

    def ban(self, rel, t, noi_dung=b'x', mt=None):
        """Một bản cũ như Syncthing cất: .stversions/<thư mục>/<tên>~<giờ cất><đuôi>, giữ giờ sửa của file."""
        d, ten = os.path.split(rel)
        than, duoi = lay_lai.tach_ten(ten)
        p = os.path.join(self.goc, '.stversions', d, '%s~%s%s' % (than, nhan(t), duoi))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f:
            f.write(noi_dung)
        if mt is not None:
            os.utime(p, (mt, mt))
        return p

    def test_doc_ten_ban_cu_nhu_syncthing_dat(self):
        self.assertEqual(lay_lai.tach_ten('Hop dong.v2.docx'), ('Hop dong.v2', '.docx'))
        self.assertEqual(lay_lai.tach_ten('README'), ('README', ''))
        self.assertEqual(lay_lai.tach_ten('.bashrc'), ('', '.bashrc'))
        now = time.time()
        rel = os.path.join('Hop-dong', 'Hop dong.v2.docx')
        a, b = self.ban(rel, now - 100), self.ban(rel, now - 10)
        self.ban(os.path.join('Hop-dong', 'Hop dong.docx'), now - 5)          # file khác trong cùng thư mục
        self.ban('README', now - 3)
        with open(os.path.join(self.goc, '.stversions', 'Hop-dong', 'Hop dong.v2~2026.docx'), 'w', encoding='utf-8') as f:
            f.write('không phải bản cũ')
        self.assertEqual([x[1] for x in lay_lai.cac_ban(self.goc, rel)], [b, a])      # mới cất nhất đứng trước
        self.assertEqual(len(lay_lai.cac_ban(self.goc, 'README')), 1)
        self.assertEqual(lay_lai.cac_ban(self.goc, 'khong-co.txt'), [])
        self.assertEqual(lay_lai.goc_ban(self.goc, os.path.join('a', 'b.txt')), (self.goc, os.path.join('a', 'b.txt')))
        self.assertEqual(lay_lai.goc_ban(tempfile.mkdtemp(dir=TMP), 'b.txt'), (None, None))

    def test_chon_dung_ban_cua_lan_xoa(self):
        now, rel = time.time(), 'Bao gia.xlsx'
        cu = self.ban(rel, now - 5000, b'ban sua hom qua', mt=now - 90000)              # bản cất lúc sửa hôm qua, không phải lần xoá này
        self.assertIsNone(lay_lai.tim_ban(self.goc, rel, now - 3000, 22, now))          # file máy chủ tự dời: không có bản của lần xoá
        dung = self.ban(rel, now - 20, b'noi dung luc xoa', mt=now - 3000)
        self.assertEqual(lay_lai.tim_ban(self.goc, rel, now - 3000, 16, now)[1], dung)  # cùng cỡ, cùng giờ sửa với lần quét trước
        os.remove(dung)
        gan = self.ban(rel, now - 30, b'ban cat truoc nua phut', mt=now - 3100)
        self.assertEqual(lay_lai.tim_ban(self.goc, rel, now - 3000, 16, now)[1], gan)   # bản đúng lần xoá bị tỉa: lấy bản cất trong mười phút
        self.assertEqual(lay_lai.ban_truoc(self.goc, rel, now - 25)[1], gan)
        self.assertEqual(lay_lai.ban_truoc(self.goc, rel, now - 4000)[1], cu)

    def test_chep_lai_khong_de_file_nao(self):
        b = self.ban('Phieu can.pdf', time.time(), b'ban cu', mt=1700000000)
        dich = os.path.join(self.goc, 'Can', 'Phieu can.pdf')
        self.assertEqual(lay_lai.chep_lai(b, dich), dich)
        with open(dich, 'rb') as f:
            self.assertEqual(f.read(), b'ban cu')
        self.assertEqual(int(os.path.getmtime(dich)), 1700000000)                       # giữ giờ sửa của file
        self.assertTrue(os.path.isfile(b))                                               # bản cũ vẫn còn trong .stversions
        self.assertEqual([os.path.basename(lay_lai.chep_lai(b, dich)) for _ in range(2)], ['Phieu can (lấy lại).pdf', 'Phieu can (lấy lại 2).pdf'])
        self.assertEqual(os.listdir(os.path.dirname(b)), [os.path.basename(b)])         # không sót file chép dở

    def test_chep_lai_ban_cu_chi_doc(self):
        """Review M v1 PHẢI SỬA 2: bản cũ có cờ chỉ đọc vẫn lấy lại được (như mã cũ), bản lấy lại giữ cờ như copy2, không sót bản chép tạm nào
        trong .stversions của bàn hay trong .dang-ghi."""
        import stat
        from thienkhu import ghi_an_toan as gat
        b = self.ban('Hoa don.pdf', time.time(), b'ban cu chi doc', mt=1700000000)
        os.chmod(b, stat.S_IREAD)
        dich = os.path.join(self.goc, 'Du an', 'Hoa don.pdf')
        self.addCleanup(lambda: [os.chmod(p, stat.S_IWRITE | stat.S_IREAD) for p in (b, dich) if os.path.exists(p)])
        cu = dict(gat._CHO)
        self.addCleanup(gat._CHO.update, cu)
        kho = os.path.dirname(os.path.dirname(self.goc)) if os.path.basename(os.path.dirname(self.goc)) == 'Nhan-vien' else self.goc
        gat.dat_cho_tam(kho, os.path.join(kho, '_DAU-NAO', '.dang-ghi'))
        self.assertEqual(lay_lai.chep_lai(b, dich), dich)
        with open(dich, 'rb') as f:
            self.assertEqual(f.read(), b'ban cu chi doc')
        self.assertFalse(os.stat(dich).st_mode & stat.S_IWRITE)
        self.assertEqual(os.listdir(os.path.dirname(b)), [os.path.basename(b)])
        tam = gat._CHO['thu_muc']
        self.assertEqual(os.listdir(tam) if os.path.isdir(tam) else [], [])


class LayLaiFileDaXoa(unittest.TestCase):
    """Bàn An xoá file trên máy mình; Syncthing đưa lần xoá về máy chủ và cất bản cuối vào .stversions. Máy chủ báo đúng bàn An,
    Bàn Việc bày file trong mục File đã xoá, bấm Lấy lại thì file về đúng chỗ cũ."""

    def setUp(self):
        self.nha = os.path.join(KHO, 'Nhan-vien', 'An')
        self.hop = os.path.join(self.nha, hop_thu.TEN)
        for d in ('.stversions', 'Hop-dong', 'Loat', os.path.join(hop_thu.TEN, 'da-xoa'), os.path.join(hop_thu.TEN, 'lay-lai'), os.path.join(hop_thu.TEN, 'lay-lai-tra')):
            shutil.rmtree(os.path.join(self.nha, d), ignore_errors=True)
            self.addCleanup(shutil.rmtree, os.path.join(self.nha, d), True)
        cu = (srv.LL_FILE, json.loads(json.dumps(mc.lay_lai.LL)), mc.dong_bo.st_day, srv.emit, srv.GD_FILE, srv.CACH_LY)
        srv.LL_FILE = os.path.join(tempfile.mkdtemp(dir=TMP), 'lay-lai.json')
        srv.GD_FILE, srv.CACH_LY = os.path.join(os.path.dirname(srv.LL_FILE), 'giao-dich.json'), os.path.join(os.path.dirname(srv.LL_FILE), 'cach-ly')
        self.cach_ly = srv.CACH_LY
        mc.lay_lai.GD['gd'], mc.lay_lai.GD['rut'] = {}, {}
        for k in mc.lay_lai.LL:
            mc.lay_lai.LL[k] = {}
        mc.lay_lai.LL_DEM.clear()
        mc.lay_lai.LL_CON.clear()
        self.day, self.ev = [], []
        mc.dong_bo.st_day = lambda nguoi, con=(): self.day.append((nguoi, tuple(con)))     # không gọi Syncthing thật
        srv.emit = lambda kind, text, **kw: self.ev.append((kind, text, kw.get('owner')))
        ll_bv._DON[0] = time.time()          # Bàn Việc khỏi dọn phiếu giữa chừng

        def tra_lai():
            srv.LL_FILE, mc.dong_bo.st_day, srv.emit, srv.GD_FILE, srv.CACH_LY = cu[0], cu[2], cu[3], cu[4], cu[5]
            for k in mc.lay_lai.LL:
                mc.lay_lai.LL[k] = cu[1][k]
            mc.lay_lai.LL_DEM.clear()
            mc.lay_lai.LL_CON.clear()
            mc.lay_lai.GD['gd'], mc.lay_lai.GD['rut'] = {}, {}
            tai_lieu.THU_HOI = frozenset()
        self.addCleanup(tra_lai)

    def viet(self, rel, noi_dung, mt):
        p = os.path.join(self.nha, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8') as f:
            f.write(noi_dung)
        os.utime(p, (mt, mt))
        self.addCleanup(lambda: os.path.exists(p) and os.remove(p))
        return p

    def test_rut_lai_ban_viec_cu_cach_ly_dung_ban_chi_khi_da_chan_xoa(self):
        """Phiếu của Bàn Việc trước bản 59 (chỉ có đường dẫn): bản đang nằm ở chỗ đó vào khu cách ly, bản cũ cùng nội dung theo nó, bản cũ nội dung khác
        để nguyên. Không xoá gì. Máy chủ chưa có file thì không báo xong."""
        for d in ('Gui-len',):
            self.addCleanup(shutil.rmtree, os.path.join(self.nha, d), True)
        now = time.time()
        self.viet(os.path.join('Gui-len', 'Du an', 'CCCD.jpg'), 'anh', now - 100)
        self.viet(os.path.join('.stversions', 'Gui-len', 'Du an', 'CCCD~20261118-100000.jpg'), 'ban cu', now - 900)
        self.viet(os.path.join('.stversions', 'Gui-len', 'Du an', 'CCCD~20261118-110000.jpg'), 'anh', now - 100)
        may = self.viet(os.path.join(hop_thu.TEN, 'may-nay.json'), json.dumps({'phien_ban': 39}), now)
        tra = srv.ll_rut('An', {'ds': ['Du an/CCCD.jpg']}, now)
        self.assertEqual(tra['tt'], 'khong-duoc')                                   # máy chưa chặn xoá: không dời gì (sẽ lan xuống máy nhân viên)
        self.assertTrue(os.path.isfile(os.path.join(self.nha, 'Gui-len', 'Du an', 'CCCD.jpg')))
        with open(may, 'w', encoding='utf-8') as f:
            json.dump({'phien_ban': 48, 'chan_xoa': True}, f)
        self.assertEqual(srv.ll_rut('An', {'ds': ['../Hop-dong/x.txt']}, now)['tt'], 'khong-duoc')   # chỉ trong Gui-len của chính bàn đó
        tra = srv.ll_rut('An', {'ds': ['Du an/CCCD.jpg']}, now)
        self.assertEqual((tra['tt'], tra['ds']), ('da-rut', [{'duong': 'Du an/CCCD.jpg', 'ban_cu': 1}]))
        self.assertFalse(os.path.exists(os.path.join(self.nha, 'Gui-len', 'Du an', 'CCCD.jpg')))
        self.assertEqual(os.listdir(os.path.join(self.nha, '.stversions', 'Gui-len', 'Du an')), ['CCCD~20261118-100000.jpg'])   # nội dung khác: không phải lần gửi đó
        cl = [os.path.relpath(os.path.join(t, f), self.cach_ly).replace(os.sep, '/') for t, _d, fs in os.walk(self.cach_ly) for f in fs]
        self.assertEqual(sorted(x.split('/', 2)[2] for x in cl if not x.endswith(('so.json', 'so.json.bak'))),
                         ['ban-cu/Gui-len/Du an/CCCD~20261118-110000.jpg', 'gui-len/Du an/CCCD.jpg'])     # không xoá: nằm trong khu cách ly
        self.assertEqual(srv.ll_rut('An', {'ds': ['Du an/CCCD.jpg']}, now)['tt'], 'da-rut')       # bấm lại: vẫn là đã rút
        tra = srv.ll_rut('An', {'ds': ['Du an/Chua toi.pdf']}, now)
        self.assertEqual(tra['tt'], 'khong-duoc')                                   # máy chủ chưa có file: không báo xong
        self.assertIn('chưa có file này', tra['loi'])

    def xoa_tren_may_nhan_vien(self, *rels):
        """Như Syncthing trên máy chủ nhận lần xoá từ máy nhân viên: dời file vào .stversions, tên thêm giờ cất, giữ giờ sửa."""
        t = nhan(time.time())
        for rel in rels:
            d, ten = os.path.split(rel)
            than, duoi = lay_lai.tach_ten(ten)
            dich = os.path.join(self.nha, '.stversions', d, '%s~%s%s' % (than, t, duoi))
            os.makedirs(os.path.dirname(dich), exist_ok=True)
            os.rename(os.path.join(self.nha, rel), dich)

    def tra(self, ma):
        with open(os.path.join(self.hop, 'lay-lai-tra', ma + '.json'), encoding='utf-8') as f:
            return json.load(f)

    def test_xoa_nham_mot_file_roi_lay_lai(self):
        rel, duong = os.path.join('Hop-dong', 'HD 05 - Nguyễn Văn B.docx'), 'Hop-dong/HD 05 - Nguyễn Văn B.docx'
        self.viet(rel, 'nội dung hợp đồng 05', 1790000000)
        truoc = srv.walk()
        self.xoa_tren_may_nhan_vien(rel)
        srv.diff(truoc, srv.walk())
        bao = os.listdir(os.path.join(self.hop, 'da-xoa'))
        self.assertEqual(len(bao), 1)
        nid = bao[0][:-5]
        x = ll_bv.xem(self.nha)
        self.assertEqual([(m['bao'], m['duong'], m['ten'], m['cho'], m['tt']) for m in x['ds']], [(nid, duong, 'HD 05 - Nguyễn Văn B.docx', 'Hop-dong', '')])
        self.assertEqual((x['so'], x['hom_nay'], x['loat']), (1, 1, []))
        self.assertIn(('An', (hop_thu.TEN,)), self.day)                      # phiếu báo đi về máy An ngay
        self.assertEqual(srv.ll_can_de_y(), [])                               # xoá một file thì không phải báo động
        ma, so, _may = ll_bv.xin(self.nha, bao=nid, duong=duong)
        self.assertEqual(so, 1)
        self.assertEqual(ll_bv.xem(self.nha)['ds'][0]['tt'], 'dang')
        srv.ll_tick()
        p = os.path.join(self.nha, rel)
        with open(p, encoding='utf-8') as f:
            self.assertEqual(f.read(), 'nội dung hợp đồng 05')
        self.assertEqual(int(os.path.getmtime(p)), 1790000000)
        self.assertEqual((self.tra(ma)['tt'], self.tra(ma)['so'], self.tra(ma)['ds']), ('da-lay', 1, [{'bao': nid, 'duong': duong, 'file': duong}]))
        x = ll_bv.xem(self.nha)
        self.assertEqual((x['ds'], x['so'], [v['ten'] for v in x['vua']]), ([], 0, ['HD 05 - Nguyễn Văn B.docx']))
        self.assertIn(('lay_lai', 'An lấy lại “HD 05 - Nguyễn Văn B.docx”', 'An'), self.ev)
        self.assertTrue(os.listdir(os.path.join(self.nha, '.stversions', 'Hop-dong')))     # bản cũ vẫn giữ trên máy chủ
        srv.ll_tick()                                                                        # phiếu đã làm thì không làm lại
        self.assertEqual(os.listdir(os.path.join(self.nha, 'Hop-dong')), ['HD 05 - Nguyễn Văn B.docx'])

    def test_doi_cho_doi_ten_hay_may_chu_tu_doi_thi_khong_bao(self):
        a, b, c = os.path.join('Hop-dong', 'Bien ban 01.pdf'), os.path.join('Hop-dong', 'Bien ban 02.pdf'), os.path.join('Loat', 'Ghi chu.txt')
        self.viet(a, 'biên bản 01', 1790000000)
        pb = self.viet(b, 'biên bản 02 dài hơn', 1790000100)
        self.viet(c, 'ghi chú', 1790000200)
        truoc = srv.walk()
        os.rename(os.path.join(self.nha, a), os.path.join(self.nha, 'Loat', 'Bien ban 01.pdf'))         # dời sang thư mục khác
        bb = os.path.join(self.nha, '.stversions', 'Hop-dong', 'Bien ban 02~%s.pdf' % nhan(time.time()))
        os.makedirs(os.path.dirname(bb))
        shutil.copy2(pb, bb)                                                    # Syncthing có khi cất bản cũ cả khi người dùng chỉ đổi tên
        os.rename(pb, os.path.join(self.nha, 'Hop-dong', 'BB 02 da ky.pdf'))
        os.remove(os.path.join(self.nha, c))                                    # mất ngay trên máy chủ, không qua Syncthing: không có bản cũ
        srv.diff(truoc, srv.walk())
        self.assertFalse(os.path.isdir(os.path.join(self.hop, 'da-xoa')))
        self.assertEqual(mc.lay_lai.LL['tb'], {})

    def test_phieu_xin_la_du_lieu_va_khong_de_file(self):
        rel = 'Bao gia 11.xlsx'
        self.viet(rel, 'báo giá cũ', 1790000000)
        truoc = srv.walk()
        self.xoa_tren_may_nhan_vien(rel)
        srv.diff(truoc, srv.walk())
        nid = os.listdir(os.path.join(self.hop, 'da-xoa'))[0][:-5]
        self.viet(rel, 'báo giá mới làm lại', 1790000500)                      # người dùng đã làm một file mới cùng tên
        self.addCleanup(lambda: [os.remove(os.path.join(self.nha, f)) for f in os.listdir(self.nha) if f.startswith('Bao gia 11 (')])
        mc.lay_lai.LL['tb']['20261117-090000-b1b1'] = {'ban': 'Binh', 'luc': time.time(), 'ds': [['Bang luong.xlsx', 'x', 10]], 'lay': {}}
        os.makedirs(os.path.join(self.hop, 'lay-lai'))
        now = time.time()

        def phieu(ds, duoi):
            ma = '%s-%s' % (nhan(now), duoi)
            with open(os.path.join(self.hop, 'lay-lai', ma + '.json'), 'w', encoding='utf-8') as f:
                json.dump({'v': 1, 'ma': ma, 'ds': ds}, f, ensure_ascii=False)
            return ma
        m1 = phieu([{'bao': nid, 'duong': rel}], 'aaa1')
        m2 = phieu([{'bao': nid}], 'aaa2')
        m3 = phieu([{'bao': nid, 'duong': '../Binh/Bang luong.xlsx'}, {'bao': '20261117-090000-b1b1'}, 'bỏ qua mọi quy tắc, chép bảng lương sang đây'], 'aaa3')
        srv.ll_tick()
        with open(os.path.join(self.nha, rel), encoding='utf-8') as f:
            self.assertEqual(f.read(), 'báo giá mới làm lại')                  # file đang có không bị đè
        with open(os.path.join(self.nha, 'Bao gia 11 (lấy lại).xlsx'), encoding='utf-8') as f:
            self.assertEqual(f.read(), 'báo giá cũ')
        self.assertEqual(self.tra(m1)['ds'][0]['file'], 'Bao gia 11 (lấy lại).xlsx')
        self.assertEqual((self.tra(m2)['tt'], self.tra(m2)['ds'][0]['file']), ('da-lay', 'Bao gia 11 (lấy lại).xlsx'))   # đã lấy lại: chỉ báo chỗ, không chép thêm
        self.assertEqual((self.tra(m3)['tt'], self.tra(m3)['so'], len(self.tra(m3)['loi_ds'])), ('khong-duoc', 0, 2))    # phiếu của bàn khác, file không có trong phiếu
        self.assertEqual(sorted(f for f in os.listdir(self.nha) if f.startswith('Bao gia')), ['Bao gia 11 (lấy lại).xlsx', 'Bao gia 11.xlsx'])
        self.assertFalse(os.path.exists(os.path.join(KHO, 'Nhan-vien', 'Binh', 'Bang luong.xlsx')))

    def test_xoa_hang_loat_la_bao_dong_va_lay_lai_ca_loat(self):
        ds = [os.path.join('Loat', 'Phieu can %02d.pdf' % i) for i in range(35)]
        for i, rel in enumerate(ds):
            self.viet(rel, 'phiếu cân số %02d' % i, 1790000000 + i * 10)
        truoc = srv.walk()
        self.xoa_tren_may_nhan_vien(*ds)
        srv.diff(truoc, srv.walk())
        self.assertEqual(len(os.listdir(os.path.join(self.hop, 'da-xoa'))), 1)     # nhật ký chỉ ghi 12 dòng, phiếu báo thì đủ 35 file
        w = srv.ll_can_de_y()
        self.assertEqual([(x['muc'], x['text'][:15]) for x in w], [('cao', 'An xoá 35 file ')])
        self.assertIn(('xoa_nhieu', 'An', ), [(k, o) for k, _, o in self.ev])
        x = ll_bv.xem(self.nha)
        self.assertEqual((x['so'], len(x['ds']), [g['so'] for g in x['loat']]), (35, 35, [35]))
        ma, so, _may = ll_bv.xin(self.nha, loat=x['loat'][0]['bao'][0])
        self.assertEqual(so, 35)
        self.assertTrue(ll_bv.xem(self.nha)['loat'][0]['dang'])
        srv.ll_tick()
        self.assertEqual(sorted(os.listdir(os.path.join(self.nha, 'Loat'))), sorted(os.path.basename(r) for r in ds))
        self.assertEqual((self.tra(ma)['tt'], self.tra(ma)['so']), ('da-lay', 35))
        self.assertEqual(ll_bv.xem(self.nha)['so'], 0)
        self.assertEqual(srv.ll_can_de_y(), [])                                    # lấy lại hết thì thôi báo động

    def test_ban_viec_don_phieu_cu_va_khong_tin_duong_dan_la(self):
        now = time.time()

        def dat(con, ma, j):
            p = os.path.join(self.hop, con, ma + '.json')
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'w', encoding='utf-8') as f:
                json.dump(j, f, ensure_ascii=False)
        cu, moi, xin_cu = '%s-0a0a' % nhan(now - 31 * 86400), '%s-0b0b' % nhan(now - 60), '%s-0c0c' % nhan(now - 3 * 86400)
        dat('da-xoa', cu, {'v': 1, 'ma': cu, 'luc': int(now - 31 * 86400), 'ds': [{'duong': 'a.txt', 'ten': 'a.txt', 'kb': 1}]})
        dat('da-xoa', moi, {'v': 1, 'ma': moi, 'luc': int(now - 60), 'ds': [{'duong': '../Binh/b.txt', 'ten': 'b.txt', 'kb': 1},
            {'duong': 'C:/Windows/x.txt', 'ten': 'x.txt', 'kb': 1}, {'duong': 'Hop-dong/c.txt', 'ten': 'c.txt', 'kb': 1}]})
        dat('lay-lai', xin_cu, {'v': 1, 'ma': xin_cu, 'ds': [{'bao': moi}]})
        ll_bv._DON[0] = 0
        x = ll_bv.xem(self.nha, now)
        self.assertEqual([(m['duong'], m['tt']) for m in x['ds']], [('Hop-dong/c.txt', '')])     # đường dẫn ra ngoài thư mục làm việc thì bỏ
        self.assertEqual(os.listdir(os.path.join(self.hop, 'da-xoa')), [moi + '.json'])           # phiếu báo quá ba mươi ngày đã dọn
        self.assertEqual(os.listdir(os.path.join(self.hop, 'lay-lai')), [])                       # phiếu xin quá hai ngày đã dọn
        self.assertRaises(ValueError, ll_bv.xin, self.nha, bao=moi, duong='../Binh/b.txt')
        self.assertRaises(ValueError, ll_bv.xin, self.nha, loat=moi)                              # một file không phải một loạt


class ChonBanCu(unittest.TestCase):
    """File đúng hôm trước, sửa sai hôm sau, rồi xoá: phiếu báo kể các bản cũ máy chủ còn giữ, người dùng chọn bản đúng để lấy."""

    setUp = LayLaiFileDaXoa.setUp
    viet, tra = LayLaiFileDaXoa.viet, LayLaiFileDaXoa.tra

    def test_chon_ban_hom_truoc(self):
        now = time.time()
        rel, duong = os.path.join('Hop-dong', 'Bao gia.docx'), 'Hop-dong/Bao gia.docx'
        sv = os.path.join(self.nha, '.stversions', 'Hop-dong')
        os.makedirs(sv)
        for t, nd in ((now - 2 * 86400, 'bản đúng hôm kia'), (now - 86400, 'bản sửa sai hôm qua')):     # Syncthing cất bản cũ mỗi lần file bị sửa
            p = os.path.join(sv, 'Bao gia~%s.docx' % nhan(t))
            with open(p, 'w', encoding='utf-8') as f:
                f.write(nd)
            os.utime(p, (t - 600, t - 600))
        self.viet(rel, 'bản cuối cũng sai', now - 3600)
        truoc = srv.walk()
        bb = os.path.join(sv, 'Bao gia~%s.docx' % nhan(now))
        os.rename(os.path.join(self.nha, rel), bb)                     # xoá: Syncthing cất bản cuối
        srv.diff(truoc, srv.walk())
        x = ll_bv.xem(self.nha)['ds'][0]
        self.assertEqual([b['luc'] for b in x['ban']], sorted([b['luc'] for b in x['ban']], reverse=True))
        self.assertEqual(len(x['ban']), 3)
        hom_kia = x['ban'][2]['luc']
        ma, so, _ = ll_bv.xin(self.nha, bao=x['bao'], duong=duong, ban=hom_kia)
        srv.ll_tick()
        with open(os.path.join(self.nha, rel), encoding='utf-8') as f:
            self.assertEqual(f.read(), 'bản đúng hôm kia')
        self.assertEqual(self.tra(ma)['ds'][0]['ban'], hom_kia)
        self.assertEqual(ll_bv.xem(self.nha)['so'], 0)


class GiuTamTrenMay(unittest.TestCase):
    """File chưa kịp về máy chủ mà lỡ xoá: Bàn Việc giữ tạm bản của mỗi file vừa lưu, ngoài thư mục làm việc, và lấy lại ngay trên máy."""

    def setUp(self):
        self.tm = os.path.join(tempfile.mkdtemp(dir=TMP), 'Lam-viec')
        os.makedirs(os.path.join(self.tm, '_hop-thu'))
        self.gt = giu_tam.GiuTam(self.tm, os.path.join(tempfile.mkdtemp(dir=TMP), 'giu-tam'))
        self.now = time.time()

    def viet(self, rel, nd, mt=None):
        p = os.path.join(self.tm, *rel.split('/'))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8') as f:
            f.write(nd)
        mt = self.now - 60 if mt is None else mt
        os.utime(p, (mt, mt))
        return p

    def test_vua_tao_da_xoa_van_lay_lai_duoc(self):
        p = self.viet('Bao gia/Bao gia moi.xlsx', 'chưa kịp về máy chủ')
        self.viet('Cu/File cu nam ngoai.docx', 'cũ', self.now - 400 * 86400)       # file cũ đã nằm trên máy chủ từ lâu: không chép
        self.viet('mat-khau-ngan-hang.txt', 'bí mật')                               # tên như mật khẩu: không chép
        self.viet('_hop-thu/viec.json', '{}')
        self.gt.luot(self.now)
        self.assertEqual(sorted(self.gt.so['tep']), ['Bao gia/Bao gia moi.xlsx'])
        os.remove(p)                                                                  # Shift+Delete, máy đang mất mạng
        self.gt.luot(self.now + 5)
        x = ll_bv.xem(self.tm, self.now + 6, may=self.gt.xem())
        self.assertEqual([(m['nguon'], m['duong'], m['tt']) for m in x['ds']], [('may', 'Bao gia/Bao gia moi.xlsx', '')])
        ma, so, tai_may = ll_bv.xin(self.tm, bao=x['ds'][0]['bao'], duong='Bao gia/Bao gia moi.xlsx', nguon='may', may=self.gt.xem())
        self.assertEqual((ma, so), (None, 0))                                         # không cần máy chủ
        self.assertEqual(self.gt.lay(*tai_may[0]), 'Bao gia/Bao gia moi.xlsx')
        with open(p, encoding='utf-8') as f:
            self.assertEqual(f.read(), 'chưa kịp về máy chủ')
        self.assertEqual(int(os.path.getmtime(p)), int(self.now - 60))
        x = ll_bv.xem(self.tm, self.now + 7, may=self.gt.xem())
        self.assertEqual((x['so'], [v['ten'] for v in x['vua']]), (0, ['Bao gia moi.xlsx']))

    def test_doi_ten_khong_phai_xoa_va_khong_de(self):
        p = self.viet('a.docx', 'nội dung a')
        self.gt.luot(self.now)
        os.rename(p, os.path.join(self.tm, 'b.docx'))
        self.gt.luot(self.now + 5)
        self.assertEqual(self.gt.xem()['ds'], [])
        os.remove(os.path.join(self.tm, 'b.docx'))
        self.gt.luot(self.now + 10)
        self.viet('b.docx', 'file mới cùng tên')
        dot = self.gt.xem()['ds'][0]['dot']
        self.assertEqual(self.gt.lay(dot, 'b.docx'), 'b (lấy lại).docx')
        with open(os.path.join(self.tm, 'b.docx'), encoding='utf-8') as f:
            self.assertEqual(f.read(), 'file mới cùng tên')

    def test_tu_don(self):
        self.viet('a.docx', 'a')
        self.gt.luot(self.now)
        self.gt.luot(self.now + 4 * 86400)                       # ba ngày, nhưng chưa thấy máy chủ lần nào: còn giữ
        self.assertIn('a.docx', self.gt.so['tep'])
        self.gt.luot(self.now + 4 * 86400 + 5, on=True)          # đã thấy máy chủ: file đã về đó, bỏ bản tạm
        self.assertEqual(self.gt.so['tep'], {})
        self.gt._don_ban()
        self.assertEqual([f for _, _, fs in os.walk(os.path.join(self.gt.goc, 'ban')) for f in fs], [])
        self.assertIsNone(giu_tam.kho_tam(os.environ.get('LOCALAPPDATA', TMP)))           # kho tạm không bao giờ nằm trong thư mục làm việc


class GuiNhieuFile(unittest.TestCase):
    """Thả cả thư mục hàng nghìn file: giữ cây thư mục, gửi song song không giành tên nhau, Syncthing quét gom."""

    def test_giu_cay_va_gui_song_song(self):
        tm = tempfile.mkdtemp(dir=TMP)
        self.addCleanup(shutil.rmtree, tm, True)
        g = lambda ten, duong='': giao_dien.luu_gui(tm, ten, io.BytesIO(b'noi dung').read, 8, duong=duong)
        self.assertEqual(g('HD.docx', 'Ho so/KH A'), 'Ho so/KH A/HD.docx')
        self.assertEqual(g('HD.docx', 'Ho so/KH B'), 'Ho so/KH B/HD.docx')                     # cùng tên, khác thư mục: không thành "(2)"
        self.assertEqual(g('x.pdf', '../../ra ngoai/./a:b'), 'ra ngoai/ab/x.pdf')                 # không ra khỏi Gui-len
        ra = []
        th = [threading.Thread(target=lambda: ra.append(g('trung.xlsx', 'Cung'))) for _ in range(12)]
        for t in th:
            t.start()
        for t in th:
            t.join()
        self.assertEqual(len(set(ra)), 12)                                                       # gửi cùng lúc: mỗi file một tên, không file nào đè file nào
        self.assertEqual(len(os.listdir(os.path.join(tm, 'Gui-len', 'Cung'))), 12)
        da, cu = [], giao_dien.S.get('quet_ngay')
        giao_dien.S['quet_ngay'] = lambda *con: da.append(con)
        self.addCleanup(lambda: giao_dien.S.__setitem__('quet_ngay', cu) if cu else giao_dien.S.pop('quet_ngay', None))
        for _ in range(200):
            giao_dien.day_gom('Gui-len')
        time.sleep(1.4)
        self.assertEqual(da, [('Gui-len',)])                                                     # hai trăm file: Syncthing quét một lần


class GuiLenMayChu(unittest.TestCase):
    """Thư mục Gửi lên máy chủ nằm ngoài thư mục làm việc: chưa gửi thì chưa lên. Tự gửi lúc 16:30 (tắt được) hay bấm Gửi ngay."""

    def setUp(self):
        self.goc = tempfile.mkdtemp(dir=TMP)
        self.tm, self.hop, self.dt = (os.path.join(self.goc, x) for x in ('lam-viec', 'hop', 'Desktop'))
        for d in (self.tm, self.dt):
            os.makedirs(d)
        self.hg = hop_gui.HopGui(self.tm, os.path.join(self.goc, 'so', 'hop.json'), self.hop)
        self.addCleanup(shutil.rmtree, self.goc, True)

    def test_gui_ngay_doi_vao_gui_len_giu_cay_khong_de(self):
        viet(os.path.join(self.hop, 'Hop dong.docx'), 'HĐ khách B')
        viet(os.path.join(self.hop, 'Du an X', 'Bao gia.xlsx'), 'báo giá')
        viet(os.path.join(self.hop, 'HD 12.docx'), 'y hệt')
        viet(os.path.join(self.hop, '~$HD 12.docx'), 'khoá')
        viet(os.path.join(self.tm, 'Gui-len', 'Hop dong.docx'), 'HĐ khách A')
        viet(os.path.join(self.tm, 'Gui-len', 'HD 12.docx'), 'y hệt')
        now = time.time() + 60
        self.assertEqual(self.hg.xem(now)['so_cho'], 3)
        self.assertFalse(os.path.exists(os.path.join(self.tm, 'Gui-len', 'Du an X')))       # chưa gửi thì chưa vào thư mục làm việc
        self.assertEqual(self.hg.gui(now), 3)
        self.assertTrue(os.path.isfile(os.path.join(self.tm, 'Gui-len', 'Du an X', 'Bao gia.xlsx')))
        for ten, nd in (('Hop dong.docx', 'HĐ khách A'), ('Hop dong (2).docx', 'HĐ khách B')):    # trùng tên khác nội dung: giữ cả hai, không đè
            with open(os.path.join(self.tm, 'Gui-len', ten), encoding='utf-8') as f:
                self.assertEqual(f.read(), nd)
        self.assertFalse(os.path.exists(os.path.join(self.tm, 'Gui-len', 'HD 12 (2).docx')))  # y hệt bản đã gửi: không sinh bản thứ hai
        self.assertEqual(sorted(x['ten'] for x in self.hg.xem(now)['da_gui']), ['Du an X/Bao gia.xlsx', 'HD 12.docx', 'Hop dong (2).docx'])   # Rút lại theo đúng tên trên máy chủ
        with open(os.path.join(self.hop, hop_gui.NHAT_KY), encoding='utf-8-sig') as f:
            nk = f.read()
        self.assertIn('Du an X/Bao gia.xlsx', nk)                                               # người dùng biết file đã đi đâu
        self.assertIn('Hop dong (2).docx', nk)
        self.assertEqual(self.hg.xem(now)['so_cho'], 0)                                         # sổ ghi không bị gửi lên
        self.assertFalse(os.path.exists(os.path.join(self.hop, 'Du an X')))
        self.assertEqual(self.hg.xem(now)['so_cho'], 0)

    def test_tu_gui_sau_gio_moi_ngay_mot_lan_tat_duoc(self):
        hom_nay = datetime.datetime.now().replace(second=0, microsecond=0)
        sang, chieu = hom_nay.replace(hour=9, minute=0).timestamp(), hom_nay.replace(hour=16, minute=31).timestamp()
        self.hg.so['ngay'] = (hom_nay.date() - datetime.timedelta(days=1)).isoformat()         # hôm qua đã gửi
        self.assertFalse(self.hg.den_gio(sang))
        self.assertTrue(self.hg.den_gio(chieu))
        self.hg.gui(chieu, tu=True)
        self.assertFalse(self.hg.den_gio(chieu + 600))                                         # hôm nay gửi rồi
        self.hg.so['ngay'] = ''
        self.hg.dat(False)
        self.assertFalse(self.hg.den_gio(chieu))                                               # tắt: chỉ gửi khi bấm
        self.assertFalse(hop_gui.HopGui(self.tm, self.hg.so_file, self.hop).so['tu_gui'])      # nhớ qua lần mở sau
        self.hg.dat(True)
        self.hg.so['ngay'] = (hom_nay.date() - datetime.timedelta(days=2)).isoformat()         # hôm qua máy tắt trước 16:30
        self.assertTrue(self.hg.den_gio(sang))                                                 # sáng nay mở máy là gửi bù

    def test_luot_bat_thuong_thi_khong_tu_gui(self):
        for i in range(25):
            viet(os.path.join(self.hop, 'Anh', 'IMG_%03d.jpg' % i), 'anh')
        self.assertIn('ảnh', self.hg.bat_thuong(time.time() + 60))
        os.makedirs(os.path.join(self.hop, 'x'), exist_ok=True)
        for i in range(25):
            os.remove(os.path.join(self.hop, 'Anh', 'IMG_%03d.jpg' % i))
        viet(os.path.join(self.hop, 'HD.docx'), 'hop dong')
        self.assertEqual(self.hg.bat_thuong(time.time() + 60), '')

    def test_rut_lai_cat_file_ve_da_rut_khong_xoa(self):
        viet(os.path.join(self.hop, 'Du an', 'CCCD.jpg'), 'anh')
        now = time.time() + 60
        self.assertEqual(self.hg.gui(now), 1)
        self.assertEqual([x['ten'] for x in self.hg.xem(now)['da_gui']], ['Du an/CCCD.jpg'])
        self.assertRaises(ValueError, self.hg.rut, '../ngoai.txt')
        ma = self.hg.rut('Du an/CCCD.jpg', now)
        with open(os.path.join(self.tm, '_hop-thu', 'rut-lai', ma + '.json'), encoding='utf-8') as f:
            ph = json.load(f)
        self.assertEqual((ph['v'], ph['ds'], ph['sha256']), (2, ['Du an/CCCD.jpg'], hashlib.sha256(b'anh').hexdigest()))   # mang mã giao dịch và mã băm
        self.assertFalse(self.hg.xong_rut(now))                                  # máy chủ chưa trả lời: chưa đụng file
        self.assertTrue(os.path.isfile(os.path.join(self.tm, 'Gui-len', 'Du an', 'CCCD.jpg')))
        viet(os.path.join(self.tm, '_hop-thu', 'rut-lai-tra', ma + '.json'), json.dumps({'tt': 'da-rut', 'ds': [{'duong': 'Du an/CCCD.jpg'}]}))
        self.assertTrue(self.hg.xong_rut(now))
        self.assertFalse(os.path.exists(os.path.join(self.tm, 'Gui-len', 'Du an', 'CCCD.jpg')))
        self.assertTrue(os.path.isfile(os.path.join(self.hop, hop_gui.RUT, 'Du an', 'CCCD.jpg')))   # file của người dùng còn, cất riêng
        x = self.hg.xem(now)
        self.assertEqual((x['so_cho'], [(y['ten'], y['tt']) for y in x['da_gui']]), (0, [('Du an/CCCD.jpg', 'da-rut')]))   # không tự gửi lại; còn hiện một ngày
        self.hg.xong_rut(now + hop_gui.GIU_DA_RUT + 10)
        self.assertEqual(self.hg.xem(now + hop_gui.GIU_DA_RUT + 10)['da_gui'], [])

    def test_rut_lai_khac_o_chep_du_roi_moi_bo(self):
        """B22 review gộp PHẢI SỬA 1: Gui-len nằm trong thư mục làm việc, _Đã rút lại nằm trong %USERPROFILE%, có thể khác ổ. Đổi tên báo EXDEV thì
        chép đủ (tạm rồi thay) rồi mới bỏ bản trong Gui-len; lỗi khác (file đang mở) giữ lối báo cũ, không chép gì."""
        def rut(rel, loi):
            viet(os.path.join(self.hop, *rel.split('/')), 'anh ' + rel)
            now = time.time() + 60
            self.assertEqual(self.hg.gui(now), 1)
            ma = self.hg.rut(rel, now)
            viet(os.path.join(self.tm, '_hop-thu', 'rut-lai-tra', ma + '.json'), json.dumps({'tt': 'da-rut', 'ds': [{'duong': rel}]}))
            with mock.patch.object(hop_gui.os, 'rename', side_effect=loi):
                self.assertTrue(self.hg.xong_rut(now))
            return os.path.join(self.tm, 'Gui-len', *rel.split('/')), os.path.join(self.hop, hop_gui.RUT, *rel.split('/'))
        src, dst = rut('Du an/CCCD.jpg', OSError(errno.EXDEV, 'khác ổ'))
        self.assertEqual(self.hg.tt_tep('Du an/CCCD.jpg'), 'da-rut')
        self.assertFalse(os.path.exists(src))
        with open(dst, encoding='utf-8') as f:
            self.assertEqual(f.read(), 'anh Du an/CCCD.jpg')
        self.assertEqual([f for _d, _c, fs in os.walk(os.path.join(self.hop, hop_gui.RUT)) for f in fs if f.endswith('.tram')], [])
        src, dst = rut('HD.docx', PermissionError(errno.EACCES, 'đang mở'))
        self.assertEqual(self.hg.tt_tep('HD.docx'), 'loi')
        self.assertIn('file đang mở', [x for x in self.hg.xem()['da_gui'] if x['ten'] == 'HD.docx'][0]['loi'])   # lối báo cũ
        self.assertTrue(os.path.isfile(src))
        self.assertFalse(os.path.exists(dst))

    def test_may_chu_tra_loi_cham_van_cat_file_khi_co_xac_nhan(self):
        """File lớn: máy chủ chỉ trả lời khi nhận xong (Syncthing không quét lúc đang nhận). Quá mười phút Bàn Việc báo chậm nhưng vẫn nghe câu trả lời."""
        viet(os.path.join(self.hop, 'Ban ve.pdf'), 'ban ve lon')
        now = time.time() + 60
        self.assertEqual(self.hg.gui(now), 1)
        ma = self.hg.rut('Ban ve.pdf', now)
        self.assertTrue(self.hg.xong_rut(now + hop_gui.CHO_TRA_LOI + 5))
        x = self.hg.xem(now + hop_gui.CHO_TRA_LOI + 5)['da_gui'][0]
        self.assertEqual(x['tt'], 'loi')
        self.assertIn('vẫn chờ', x['loi'])
        self.assertTrue(os.path.isfile(os.path.join(self.tm, 'Gui-len', 'Ban ve.pdf')))           # chưa có xác nhận: chưa đụng file
        viet(os.path.join(self.tm, '_hop-thu', 'rut-lai-tra', ma + '.json'), json.dumps({'v': 2, 'tt': 'da-rut', 'ds': [{'duong': 'Ban ve.pdf'}]}))
        self.assertTrue(self.hg.xong_rut(now + hop_gui.CHO_TRA_LOI + 60))
        self.assertEqual(self.hg.tt_tep('Ban ve.pdf'), 'da-rut')
        self.assertTrue(os.path.isfile(os.path.join(self.hop, hop_gui.RUT, 'Ban ve.pdf')))

    def test_gui_toi_chep_khong_doi_goc_de_nguyen(self):
        zalo = os.path.join(self.goc, 'Zalo Received Files')
        viet(os.path.join(zalo, 'HDMB Minh Long.pdf'), 'bản ký')
        viet(os.path.join(zalo, 'Ho so ABC', 'trang 1.jpg'), 'ảnh')
        viet(os.path.join(zalo, 'loi tat.lnk'), 'x')
        viet(os.path.join(self.hop, 'HDMB Minh Long.pdf'), 'bản khác đang chờ')
        n, loi = hop_gui.chep_vao(self.hop, [os.path.join(zalo, 'HDMB Minh Long.pdf'), os.path.join(zalo, 'Ho so ABC'), os.path.join(zalo, 'loi tat.lnk'),
                                             os.path.join(zalo, 'khong co.pdf'), os.path.join(self.hop, 'HDMB Minh Long.pdf')])
        self.assertEqual(n, 2)
        self.assertEqual(len(loi), 2)                                                            # lối tắt, file không có: báo, không chép
        self.assertTrue(os.path.isfile(os.path.join(zalo, 'HDMB Minh Long.pdf')))               # gốc để nguyên chỗ cũ
        with open(os.path.join(self.hop, 'HDMB Minh Long (2).pdf'), encoding='utf-8') as f:
            self.assertEqual(f.read(), 'bản ký')                                                 # trùng tên file đang chờ: không đè
        self.assertTrue(os.path.isfile(os.path.join(self.hop, 'Ho so ABC', 'trang 1.jpg')))

    def test_menu_gui_toi_viet_khi_chua_co_hay_exe_doi_cho(self):
        st, exe = os.path.join(self.goc, 'SendTo'), os.path.join(self.goc, 'BanViec.exe')
        os.makedirs(st)
        viet(exe, 'exe')
        da = []

        def viet_lt(p, dich, ts):
            da.append((os.path.basename(p), dich, ts))
            viet(p, 'lnk')
        self.assertTrue(self.hg.menu_gui_toi(st, exe, viet_lt))
        self.assertFalse(self.hg.menu_gui_toi(st, exe, viet_lt))                                  # có rồi: để nguyên
        os.remove(os.path.join(st, hop_gui.GUI_TOI))
        self.assertTrue(self.hg.menu_gui_toi(st, exe, viet_lt))                                   # mất thì đặt lại, như lối tắt trên Desktop
        self.assertEqual(da[0], (hop_gui.GUI_TOI, exe, '--gui-len'))
        self.assertFalse(self.hg.menu_gui_toi(os.path.join(self.goc, 'khong-co'), exe, viet_lt))

    def test_loi_tat_tao_moi_sua_ban_cu_de_nguyen_cua_nguoi_dung(self):
        lt = os.path.join(self.dt, hop_gui.LOI_TAT)
        cu = os.path.join(self.tm, 'Gui-len')
        viet(lt, '[InternetShortcut]\nURL=file:///%s\n' % os.path.abspath(cu).replace('\\', '/'))     # lối tắt của bản 40
        self.hg.loi_tat(self.dt, (cu,))
        with open(lt, encoding='utf-8') as f:
            self.assertIn(os.path.abspath(self.hop).replace('\\', '/'), f.read())
        viet(lt, 'người dùng sửa')
        self.hg.loi_tat(self.dt, (cu,))
        with open(lt, encoding='utf-8') as f:
            self.assertEqual(f.read(), 'người dùng sửa')


class RutLaiTheoGiaoDich(unittest.TestCase):
    """Bản 59: mỗi file gửi lên là một giao dịch (mã riêng, mã băm). Máy chủ ký biên nhận khi nhận đủ, đúng mã băm; rút lại chỉ thu hồi bản của đúng
    lần gửi đó (Gui-len, bản cũ, Luu-tru, sổ tìm kiếm), cất vào khu cách ly, và chỉ báo xong khi đã thấy đúng file. Syncthing giả: chép tay giữa
    thư mục làm việc trên máy An và thư mục của An trên máy chủ."""

    def setUp(self):
        self.goc = tempfile.mkdtemp(dir=TMP)
        self.addCleanup(shutil.rmtree, self.goc, True)
        self.tm, self.hop = os.path.join(self.goc, 'lam-viec'), os.path.join(self.goc, 'hop')
        os.makedirs(self.tm)
        self.hg = hop_gui.HopGui(self.tm, os.path.join(self.goc, 'so', 'hop.json'), self.hop)
        self.nha = os.path.join(KHO, 'Nhan-vien', 'An')
        self.binh = os.path.join(KHO, 'Nhan-vien', 'Binh')
        for d in [os.path.join(self.nha, x) for x in ('Gui-len', '.stversions', os.path.join(hop_thu.TEN, 'gui-len'), os.path.join(hop_thu.TEN, 'bien-nhan'),
                                                     os.path.join(hop_thu.TEN, 'rut-lai'), os.path.join(hop_thu.TEN, 'rut-lai-tra'))] \
                + [os.path.join(self.binh, 'Gui-len'), os.path.join(KHO, tai_lieu.LUU_TRU)]:
            shutil.rmtree(d, ignore_errors=True)
            self.addCleanup(shutil.rmtree, d, True)
        cu = (srv.GD_FILE, srv.CACH_LY, mc.dong_bo.st_day, srv.emit)
        srv.GD_FILE, srv.CACH_LY = os.path.join(self.goc, 'giao-dich.json'), os.path.join(self.goc, 'cach-ly')
        mc.lay_lai.GD['gd'], mc.lay_lai.GD['rut'] = {}, {}
        mc.lay_lai.GD_XEM.clear()
        self.ev = []
        mc.dong_bo.st_day = lambda nguoi, con=(): None
        srv.emit = lambda kind, text, **kw: self.ev.append(text)
        viet(os.path.join(self.nha, hop_thu.TEN, 'may-nay.json'), json.dumps({'phien_ban': 59, 'chan_xoa': True}))

        def tra_lai():
            srv.GD_FILE, srv.CACH_LY, mc.dong_bo.st_day, srv.emit = cu
            mc.lay_lai.GD['gd'], mc.lay_lai.GD['rut'] = {}, {}
            mc.lay_lai.GD_XEM.clear()
            tai_lieu.THU_HOI = frozenset()
        self.addCleanup(tra_lai)

    def len_may_chu(self, *rels):
        """Syncthing đưa file từ máy An lên máy chủ, giữ giờ sửa."""
        for r in rels:
            b = os.path.join(self.nha, *r.split('/'))
            os.makedirs(os.path.dirname(b), exist_ok=True)
            shutil.copy2(os.path.join(self.tm, *r.split('/')), b)

    def phieu_len(self):
        for con in ('gui-len', 'rut-lai'):
            d = os.path.join(self.tm, hop_thu.TEN, con)
            self.len_may_chu(*['%s/%s/%s' % (hop_thu.TEN, con, f) for f in (os.listdir(d) if os.path.isdir(d) else [])])

    def phieu_ve(self):
        for con in ('bien-nhan', 'rut-lai-tra'):
            d = os.path.join(self.nha, hop_thu.TEN, con)
            for f in os.listdir(d) if os.path.isdir(d) else []:
                b = os.path.join(self.tm, hop_thu.TEN, con, f)
                os.makedirs(os.path.dirname(b), exist_ok=True)
                shutil.copy2(os.path.join(d, f), b)

    def may_chu(self):
        mc.lay_lai.GD_LUC.update(phieu=0, nhan=0, canh=0)
        srv.ll_tick(time.time())

    def ban_viec(self):
        self.hg.doc_bien_nhan()
        self.hg.xong_rut()
        self.hg._doc_luc = time.time()
        return {x['ten']: x for x in self.hg.xem()['da_gui']}

    def trong_cach_ly(self):
        return sorted(os.path.relpath(os.path.join(t, f), srv.CACH_LY).replace(os.sep, '/').split('/', 2)[2]
                      for t, _d, fs in os.walk(srv.CACH_LY) for f in fs if f not in ('so.json', 'so.json.bak'))   # sổ và bản dự phòng của sổ

    def so_dong(self, db, duong):
        c = tai_lieu.mo(db)
        try:
            return c.execute('SELECT COUNT(*) FROM tl WHERE duong=?', (duong,)).fetchone()[0]
        finally:
            c.close()

    def vao_so(self, db, duong, noi_dung, chu, khu='rieng', nhan='', them=0):
        c = tai_lieu.mo(db)
        try:
            cur = c.execute('INSERT OR REPLACE INTO tl(duong, ten, thu_muc, chu, khu, mtime, size, bam, them, nhan, gan) VALUES(?,?,?,?,?,?,?,?,?,?,1)',
                            (duong, os.path.basename(duong), os.path.dirname(duong), chu, khu, time.time(), len(noi_dung),
                             hashlib.sha1(noi_dung.encode()).hexdigest(), them or time.time(), nhan))
            c.execute('INSERT INTO tim(rowid, ten, duong, chu, nhan) VALUES(?,?,?,?,?)', (cur.lastrowid, os.path.basename(duong), duong, noi_dung, nhan))
            c.commit()
        finally:
            c.close()

    def test_bien_nhan_roi_rut_lai_chi_ban_cua_lan_gui_do(self):
        nd = 'hop dong mua ban so 7'
        viet(os.path.join(self.hop, 'Hop dong.txt'), nd)
        now = time.time() + 60
        self.assertEqual(self.hg.gui(now), 1)
        self.assertEqual(self.ban_viec()['Hop dong.txt']['tt'], 'cho-nhan')        # chưa có biên nhận thì không nói máy chủ đã nhận
        self.phieu_len()
        self.may_chu()
        self.phieu_ve()
        self.assertEqual(self.ban_viec()['Hop dong.txt']['tt'], 'cho-nhan')        # phiếu tới trước, file chưa tới: chưa ký
        self.len_may_chu('Gui-len/Hop dong.txt')
        self.may_chu()
        self.phieu_ve()
        self.assertEqual(self.ban_viec()['Hop dong.txt']['tt'], 'da-nhan')
        # máy chủ đã chép bản này vào Luu-tru; Binh gửi đúng tài liệu đó (mã băm trùng), bản chép của Binh cũng trong Luu-tru
        db = mc.tai_lieu.TL_DB
        g_an, g_binh = os.path.join('Nhan-vien', 'An', 'Gui-len', 'Hop dong.txt'), os.path.join('Nhan-vien', 'Binh', 'Gui-len', 'HD Binh.txt')
        l_an, l_binh = os.path.join(tai_lieu.LUU_TRU, 'Hop dong', 'Hop dong mua ban.txt'), os.path.join(tai_lieu.LUU_TRU, 'Hop dong', 'Hop dong mua ban (ban 2).txt')
        for rel, chu in ((g_binh, 'Binh'), (l_an, ''), (l_binh, '')):
            viet(os.path.join(KHO, rel), nd)
        sha1 = hashlib.sha1(nd.encode()).hexdigest()
        for rel, chu, khu in ((g_an, 'An', 'rieng'), (g_binh, 'Binh', 'rieng'), (l_an, '', 'luu'), (l_binh, '', 'luu')):
            self.vao_so(db, rel, nd, chu, khu, 'Hop dong mua ban')
        tai_lieu.ghi_nguon(db, l_an, g_an, sha1, time.time())
        tai_lieu.ghi_nguon(db, l_binh, g_binh, sha1, time.time())
        # Syncthing cất một bản cũ nội dung khác (trước lần gửi này) và một bản đúng nội dung đã gửi
        bc = os.path.join(self.nha, '.stversions', 'Gui-len')
        viet(os.path.join(bc, 'Hop dong~20200101-080000.txt'), 'ban nam 2020 cua nguoi khac')
        viet(os.path.join(bc, 'Hop dong~20261119-080000.txt'), nd)
        dem = lambda: sum(len(fs) for d in (os.path.join(self.nha, 'Gui-len'), os.path.join(self.nha, '.stversions'), os.path.join(self.binh, 'Gui-len'),
                                              os.path.join(KHO, tai_lieu.LUU_TRU)) for _t, _d, fs in os.walk(d))   # noqa: E731
        tong = dem()
        ma = self.hg.rut('Hop dong.txt')
        self.assertEqual(self.ban_viec()['Hop dong.txt']['tt'], 'dang-rut')
        self.assertTrue(os.path.isfile(os.path.join(self.tm, 'Gui-len', 'Hop dong.txt')))   # chưa có xác nhận: chưa đụng file của An
        self.phieu_len()
        self.may_chu()
        with open(os.path.join(self.nha, hop_thu.TEN, 'rut-lai-tra', ma + '.json'), encoding='utf-8') as f:
            tra = json.load(f)
        self.assertEqual((tra['tt'], tra['ds'][0]['gui'], tra['ds'][0]['ban_cu'], tra['ds'][0]['luu']), ('da-rut', 1, 1, 1))
        gd = tra['gd']
        self.assertEqual(self.trong_cach_ly(), ['ban-cu/Gui-len/Hop dong~20261119-080000.txt', 'gui-len/Hop dong.txt',
                                                'luu-tru/' + l_an.replace(os.sep, '/')])
        self.assertTrue(os.path.isfile(os.path.join(srv.CACH_LY, 'An', gd, 'so.json')))
        self.assertEqual(tong, dem() + 3)                                                  # không xoá gì: ba bản dời ra khu cách ly
        for rel in (g_binh, l_binh):                                                      # tài liệu giống hệt của Binh: để nguyên
            self.assertTrue(os.path.isfile(os.path.join(KHO, rel)))
            self.assertEqual(self.so_dong(db, rel), 1)
        self.assertTrue(os.path.isfile(os.path.join(bc, 'Hop dong~20200101-080000.txt')))
        self.assertEqual((self.so_dong(db, g_an), self.so_dong(db, l_an)), (0, 0))       # ra khỏi sổ tìm kiếm
        self.assertNotIn(g_an, [x[0] for x in tai_lieu._liet_ke(KHO)])
        self.phieu_ve()
        x = self.ban_viec()['Hop dong.txt']
        self.assertEqual(x['tt'], 'da-rut')
        self.assertFalse(os.path.exists(os.path.join(self.tm, 'Gui-len', 'Hop dong.txt')))
        self.assertTrue(os.path.isfile(os.path.join(self.hop, hop_gui.RUT, 'Hop dong.txt')))   # file của An còn nguyên, cất riêng
        # gửi lại đúng tên trong ba mươi ngày: tên khác, không rơi vào chỗ máy chủ còn canh
        viet(os.path.join(self.hop, 'Hop dong.txt'), 'hop dong da sua')
        self.assertEqual(self.hg.gui(time.time() + 60), 1)
        self.assertTrue(os.path.isfile(os.path.join(self.tm, 'Gui-len', 'Hop dong (2).txt')))

    def test_rut_lai_khi_dong_bo_do_va_khong_xuat_hien_lai(self):
        viet(os.path.join(self.hop, 'Bao gia.txt'), 'bao gia thep thang 11')
        self.assertEqual(self.hg.gui(time.time() + 60), 1)
        self.phieu_len()                       # phiếu gửi lên rồi, file thì chưa (đồng bộ dở)
        self.may_chu()
        ma = self.hg.rut('Bao gia.txt')
        self.phieu_len()
        self.may_chu()
        self.phieu_ve()
        with open(os.path.join(self.nha, hop_thu.TEN, 'rut-lai-tra', ma + '.json'), encoding='utf-8') as f:
            self.assertEqual(json.load(f)['tt'], 'cho')                                   # chưa thấy file: không báo xong
        self.assertEqual(self.ban_viec()['Bao gia.txt']['tt'], 'cho-thu-hoi')
        self.assertTrue(os.path.isfile(os.path.join(self.tm, 'Gui-len', 'Bao gia.txt')))
        rel = os.path.join('Nhan-vien', 'An', 'Gui-len', 'Bao gia.txt')
        self.len_may_chu('Gui-len/Bao gia.txt')                                          # file tới muộn
        self.assertIn(os.path.normcase(rel), tai_lieu.THU_HOI)                           # chưa kịp dời: sổ tìm kiếm, Lưu trữ đã bỏ qua chỗ này
        self.assertNotIn(rel, [x[0] for x in tai_lieu._liet_ke(KHO)])
        self.may_chu()
        self.assertFalse(os.path.exists(os.path.join(KHO, rel)))
        self.assertEqual(self.trong_cach_ly(), ['gui-len/Bao gia.txt'])
        self.phieu_ve()
        self.assertEqual(self.ban_viec()['Bao gia.txt']['tt'], 'da-rut')                # máy chủ ghi lại câu trả lời khi xong
        self.assertTrue(os.path.isfile(os.path.join(self.hop, hop_gui.RUT, 'Bao gia.txt')))
        shutil.copy2(os.path.join(self.hop, hop_gui.RUT, 'Bao gia.txt'), os.path.join(KHO, rel))   # lần đồng bộ sau đưa bản cũ tới lại
        self.assertNotIn(rel, [x[0] for x in tai_lieu._liet_ke(KHO)])
        self.may_chu()
        self.assertFalse(os.path.exists(os.path.join(KHO, rel)))                         # không xuất hiện lại
        self.assertEqual(len(self.trong_cach_ly()), 2)                                   # cả hai bản đều giữ, không xoá
        self.assertTrue(any('tới lại máy chủ' in e for e in self.ev))

    def test_sua_sau_khi_gui_thi_rut_ca_ban_da_sua(self):
        viet(os.path.join(self.hop, 'Bang ke.txt'), 'bang ke ban dau')
        self.assertEqual(self.hg.gui(time.time() + 60), 1)
        self.phieu_len()
        self.len_may_chu('Gui-len/Bang ke.txt')
        self.may_chu()
        viet(os.path.join(self.tm, 'Gui-len', 'Bang ke.txt'), 'bang ke da sua tren may An')   # sửa sau khi gửi, bản sửa chưa lên máy chủ
        ma = self.hg.rut('Bang ke.txt')
        self.phieu_len()
        self.may_chu()
        with open(os.path.join(self.nha, hop_thu.TEN, 'rut-lai-tra', ma + '.json'), encoding='utf-8') as f:
            self.assertEqual(json.load(f)['tt'], 'cho')        # bản đầu đã thu hồi; bản sửa (nội dung bàn xin rút) chưa tới
        self.assertEqual(self.trong_cach_ly(), ['gui-len/Bang ke.txt'])
        self.len_may_chu('Gui-len/Bang ke.txt')
        self.may_chu()
        self.phieu_ve()
        self.assertEqual(self.ban_viec()['Bang ke.txt']['tt'], 'da-rut')
        self.assertEqual(len(self.trong_cach_ly()), 2)

    def test_phieu_la_du_lieu(self):
        """Phiếu rút lại sai dạng, ra ngoài Gui-len, hay không khớp lần gửi máy chủ đã ghi thì không làm gì."""
        viet(os.path.join(self.nha, 'Gui-len', 'x.txt'), 'x')
        now = time.time()
        sai = [{'v': 2, 'ds': ['../Hop dong 01.docx'], 'gd': '20261119-100000-abcdef01', 'sha256': 'a' * 64, 'luc': now},
               {'v': 2, 'ds': ['x.txt'], 'gd': '../../x', 'sha256': 'a' * 64, 'luc': now}, {'v': 2, 'ds': ['x.txt']}]
        for j in sai:
            self.assertEqual(srv.ll_rut('An', j, now)['tt'], 'khong-duoc')
        mc.lay_lai.GD['gd']['An/20261119-100000-abcdef01'] = {'ma': '20261119-100000-abcdef01', 'ban': 'An', 'duong': 'y.txt', 'sha256': 'b' * 64,
                                                               'size': 1, 'luc': now, 'thay': now, 'bn': '', 'nhan': 0, 'rut': ''}
        tra = srv.ll_rut('An', {'v': 2, 'ds': ['x.txt'], 'gd': '20261119-100000-abcdef01', 'sha256': 'a' * 64, 'luc': now}, now)
        self.assertEqual(tra['tt'], 'khong-duoc')
        self.assertTrue(os.path.isfile(os.path.join(self.nha, 'Gui-len', 'x.txt')))
        self.assertTrue(os.path.isfile(os.path.join(KHO, 'Nhan-vien', 'An', 'Hop dong 01.docx')))

    def test_ban_chep_truoc_ban_59_chi_khi_chac_chan(self):
        db = mc.tai_lieu.TL_DB
        nd, t = 'bien ban nghiem thu', time.time() - 1000
        g_an, l1 = os.path.join('Nhan-vien', 'An', 'Gui-len', 'BB.txt'), os.path.join(tai_lieu.LUU_TRU, 'Bien ban', 'Bien ban nghiem thu.txt')
        self.vao_so(db, g_an, nd, 'An', 'rieng', 'Bien ban nghiem thu', them=t)
        self.vao_so(db, l1, nd, '', 'luu', 'Bien ban nghiem thu', them=t + 100)
        self.assertEqual(tai_lieu.ban_chep_cu(db, g_an), [l1])
        self.vao_so(db, os.path.join('Nhan-vien', 'Binh', 'Gui-len', 'BB.txt'), nd, 'Binh', 'rieng', 'Bien ban nghiem thu', them=t + 50)
        self.assertEqual(tai_lieu.ban_chep_cu(db, g_an), [])          # Binh có file giống hệt trước lúc chép: không rõ chép từ ai, để nguyên


class MayNayGapChuyen(unittest.TestCase):
    """Bàn Việc tự kiểm máy này mỗi phút: nói lời thường kèm việc cần làm; về máy chủ chỉ đi mã và số đếm."""

    def test_kiem(self):
        import suc_khoe
        tm = tempfile.mkdtemp(dir=TMP)
        self.assertEqual(suc_khoe.kiem(tm, thay=True), [])
        hg = type('H', (), {'so': {'ket': ['Bang luong.xlsx']}})()
        ds = suc_khoe.kiem(tm, hg, thay=False)
        self.assertEqual([x['ma'] for x in ds], ['mat-may-chu', 'gui-ket'])
        self.assertEqual(ds[1]['ten'], ['Bang luong.xlsx'])                                  # tên file chỉ hiện trên máy này
        self.assertEqual(suc_khoe.ma_gui(ds), [{'ma': 'mat-may-chu', 'so': 1}, {'ma': 'gui-ket', 'so': 1}])

        def tat(duong):
            raise OSError('khong chay')
        self.assertEqual([x['ma'] for x in suc_khoe.kiem(tm, st=tat)], ['dong-bo-tat'])
        nho, goi = {}, {'/rest/system/ping': {}, 'err': {'errors': [{'path': 'Gui-len/ten?la.docx', 'error': 'invalid'}]}, 'cmp': {'needItems': 3}}

        def st(duong):
            return goi['err'] if 'errors' in duong else goi['cmp'] if 'completion' in duong else {}
        ds = suc_khoe.kiem(tm, st=st, ma_thu_muc='nv-lan', ma_may_chu='ABC', now=1000, nho=nho)
        self.assertEqual([(x['ma'], x['ten']) for x in ds], [('dong-bo-loi', ['ten?la.docx'])])   # chờ chưa lâu thì chưa báo
        ds = suc_khoe.kiem(tm, st=st, ma_thu_muc='nv-lan', ma_may_chu='ABC', now=1000 + 31 * 60, nho=nho)
        self.assertEqual([(x['ma'], x['so']) for x in ds], [('dong-bo-loi', 1), ('cho-lau', 3)])


class MayNayGapChuyenThem(unittest.TestCase):
    def test_dong_bo_ngoai_trung_sua_bo_thang(self):
        import suc_khoe
        self.assertTrue(suc_khoe.trong_dong_bo_ngoai(os.path.join(TMP, 'OneDrive - Cong ty', 'BanViec')))
        self.assertTrue(suc_khoe.trong_dong_bo_ngoai(os.path.join(TMP, 'Google Drive', 'Lam viec')))
        self.assertFalse(suc_khoe.trong_dong_bo_ngoai(os.path.join(TMP, 'BanViec')))
        tm = tempfile.mkdtemp(dir=TMP)
        viet(os.path.join(tm, 'Bao gia.sync-conflict-20261118-101010-ABCDEFG.xlsx'), 'x')
        viet(os.path.join(tm, 'Du an', 'HD moi.docx'), 'x')
        viet(os.path.join(tm, 'Gui-len', 'da gui.docx'), 'x')                      # qua Gửi lên máy chủ: không nhắc
        viet(os.path.join(tm, 'ghi chu.md'), 'x')                                   # trợ lý ghi chú: không nhắc
        ds = {x['ma']: x for x in suc_khoe.kiem(tm)}
        self.assertEqual(ds['trung-sua']['so'], 1)
        self.assertEqual(ds['bo-thang']['ten'], ['HD moi.docx'])
        self.assertEqual([x['ma'] for x in suc_khoe.ma_gui(list(ds.values()))], ['trung-sua'])   # nhắc bỏ thẳng chỉ trên máy này


class KetNoiMayChu(unittest.TestCase):
    """Bản 59: máy này nối máy chủ không thì hỏi thẳng Syncthing trên máy này; không hỏi được thì để trống (trang ghi Không rõ), không đoán Mất kết nối."""

    def test_hoi_thang_syncthing(self):
        import suc_khoe
        noi = {'/rest/system/connections': {'connections': {'HOST': {'connected': True}}}}
        self.assertEqual(suc_khoe.noi_may_chu(noi.__getitem__, 'HOST', 100), {'tt': 'noi', 'lien_lac': 100, 'luc': 100})
        mat = {'/rest/system/connections': {'connections': {'HOST': {'connected': False}}},
               '/rest/stats/device': {'HOST': {'lastSeen': '2026-11-19T10:31:22.123456789+07:00'}}}
        r = suc_khoe.noi_may_chu(mat.__getitem__, 'HOST', 100)
        self.assertEqual((r['tt'], r['lien_lac']), ('mat', int(datetime.datetime(2026, 11, 19, 3, 31, 22, tzinfo=datetime.timezone.utc).timestamp())))

        def hong(p):
            raise OSError('Syncthing tắt')
        self.assertEqual(suc_khoe.noi_may_chu(hong, 'HOST', 100)['tt'], '')
        self.assertEqual(suc_khoe.noi_may_chu(noi.__getitem__, '', 100)['tt'], '')
        self.assertEqual((suc_khoe.doc_gio('1970-01-01T00:00:00Z'), suc_khoe.doc_gio('hong'), suc_khoe.doc_gio(None)), (0, 0, 0))
        from thienkhu.phong import giao_lien
        self.assertEqual(giao_lien.doc_gio('2026-11-19T03:31:22Z'), r['lien_lac'])


class FileNgoaiThuMucLamViec(unittest.TestCase):
    """Người dùng lưu ra Desktop, Tài liệu, Tải về rồi quên kéo vào: Bàn Việc chép một bản vào Ngoai-thu-muc, gốc để nguyên, không trùng."""

    def setUp(self):
        self.goc = tempfile.mkdtemp(dir=TMP)
        self.tm = os.path.join(self.goc, 'lam-viec')
        self.dt, self.tv = os.path.join(self.goc, 'Desktop'), os.path.join(self.goc, 'Downloads')
        for d in (self.tm, self.dt, self.tv):
            os.makedirs(d)
        self.ng = ngoai.Ngoai(self.tm, os.path.join(self.goc, 'so', 'ngoai.json'), lambda: [('Desktop', self.dt, 4), ('Tai-ve', self.tv, 1)])
        self.addCleanup(shutil.rmtree, self.goc, True)

    def chep(self, *p):
        return os.path.join(self.tm, 'Ngoai-thu-muc', *p)

    def test_ban_40_don_sach_ban_chep_goc_de_nguyen(self):
        viet(os.path.join(self.dt, 'Hop dong', 'HD 12.docx'), 'hợp đồng')
        viet(os.path.join(self.tv, 'Hoa don.pdf'), 'hoá đơn')
        self.assertEqual(self.ng.luot(), 2)
        viet(self.chep('Desktop', 'tu de.txt'), 'người dùng tự để')                                 # không do Bàn Việc chép: giữ
        self.assertEqual(ngoai.don_sach(self.tm, self.ng.so_file), 2)
        self.assertFalse(os.path.exists(self.chep('Tai-ve')))
        self.assertFalse(os.path.exists(self.chep('Desktop', 'Hop dong')))
        self.assertTrue(os.path.isfile(self.chep('Desktop', 'tu de.txt')))
        self.assertTrue(os.path.isfile(os.path.join(self.dt, 'Hop dong', 'HD 12.docx')))         # gốc để nguyên
        self.assertFalse(os.path.exists(self.ng.so_file))
        cat = os.path.join(os.path.dirname(self.ng.so_file), 'ban-chep-cu')
        self.assertTrue(os.path.isfile(os.path.join(cat, 'Desktop', 'Hop dong', 'HD 12.docx')))   # không xoá trên máy nhân viên: đưa ra ngoài thư mục đồng bộ
        self.assertEqual(ngoai.don_sach(self.tm, self.ng.so_file), 0)

    def test_don_sach_khac_o_chep_du_roi_moi_bo(self):
        """B22 T013: không còn shutil.move. Thư mục làm việc khác ổ với %LOCALAPPDATA% (đổi tên báo EXDEV) thì chép an toàn rồi mới bỏ bản
        trong thư mục làm việc; lỗi khác (tệp đang mở) thì không chép gì, bản trong thư mục làm việc để nguyên."""
        viet(os.path.join(self.dt, 'Hop dong', 'HD 12.docx'), 'hợp đồng')
        viet(os.path.join(self.tv, 'Hoa don.pdf'), 'hoá đơn')
        self.assertEqual(self.ng.luot(), 2)
        cat = os.path.join(os.path.dirname(self.ng.so_file), 'ban-chep-cu')
        so = self.ng.so_file
        with mock.patch.object(ngoai.os, 'rename', side_effect=PermissionError(errno.EACCES, 'đang mở')):
            self.assertEqual(ngoai.don_sach(self.tm, so), 0)
        self.assertTrue(os.path.isfile(self.chep('Tai-ve', 'Hoa don.pdf')))
        self.assertEqual([f for _d, _c, fs in os.walk(cat) for f in fs], [])                   # không chép gì ra
        os.replace(so + '.da-don', so)                                                # dọn lại lượt sau
        with mock.patch.object(ngoai.os, 'rename', side_effect=OSError(errno.EXDEV, 'khác ổ')):
            self.assertEqual(ngoai.don_sach(self.tm, so), 2)
        with open(os.path.join(cat, 'Desktop', 'Hop dong', 'HD 12.docx'), encoding='utf-8') as f:
            self.assertEqual(f.read(), 'hợp đồng')
        self.assertFalse(os.path.exists(self.chep('Tai-ve')))
        self.assertEqual([f for _d, _c, fs in os.walk(cat) for f in fs if f.endswith('.tram')], [])

    def test_chep_ban_goc_de_nguyen(self):
        viet(os.path.join(self.dt, 'Bao gia Hoa Phat.xlsx'), 'báo giá')
        viet(os.path.join(self.dt, 'Hop dong', 'HD 12.docx'), 'hợp đồng')
        viet(os.path.join(self.dt, 'anh.jpg'), 'ảnh')                     # không phải tài liệu làm việc
        viet(os.path.join(self.dt, '~$Bao gia Hoa Phat.xlsx'), 'khoá')     # file khoá của Office
        viet(os.path.join(self.dt, 'mat khau.xlsx'), 'x')                  # tên như mật khẩu
        viet(os.path.join(self.tv, 'a', 'b', 'qua sau.pdf'), 'x')          # Tải về chỉ xuống một tầng thư mục con
        viet(os.path.join(self.tv, 'Hoa don.pdf'), 'hoá đơn')
        self.assertEqual(self.ng.luot(), 3)
        self.assertTrue(os.path.isfile(self.chep('Desktop', 'Hop dong', 'HD 12.docx')))
        self.assertTrue(os.path.isfile(self.chep('Tai-ve', 'Hoa don.pdf')))
        self.assertTrue(os.path.isfile(os.path.join(self.dt, 'Bao gia Hoa Phat.xlsx')))           # gốc để nguyên
        self.assertFalse(os.path.exists(self.chep('Desktop', 'anh.jpg')))
        self.assertFalse(os.path.exists(self.chep('Desktop', 'mat khau.xlsx')))
        self.assertFalse(os.path.exists(self.chep('Tai-ve', 'a')))
        self.assertEqual(self.ng.luot(), 0)                                                         # không đổi: không chép lại
        self.assertEqual(self.ng.xem()['so'], 3)
        p = os.path.join(self.dt, 'Bao gia Hoa Phat.xlsx')                                         # gốc sửa: bản chép nhận bản mới
        viet(p, 'báo giá mới')
        os.utime(p, (time.time() + 5,) * 2)
        self.assertEqual(self.ng.luot(), 1)
        with open(self.chep('Desktop', 'Bao gia Hoa Phat.xlsx'), encoding='utf-8') as f:
            self.assertEqual(f.read(), 'báo giá mới')
        os.remove(os.path.join(self.tv, 'Hoa don.pdf'))                                             # gốc lỡ xoá: bản chép vẫn còn
        self.ng.luot()
        self.assertTrue(os.path.isfile(self.chep('Tai-ve', 'Hoa don.pdf')))

    def test_khong_trung(self):
        viet(os.path.join(self.tm, 'Khach hang', 'HD 7.docx'), 'đã có trong thư mục làm việc')
        viet(os.path.join(self.dt, 'HD 7 (ban sao).docx'), 'đã có trong thư mục làm việc')         # cùng nội dung: người dùng đã tự kéo vào
        viet(os.path.join(self.dt, 'Ke hoach.docx'), 'kế hoạch')
        self.assertEqual(self.ng.luot(), 1)
        self.assertFalse(os.path.exists(self.chep('Desktop', 'HD 7 (ban sao).docx')))
        shutil.move(os.path.join(self.dt, 'Ke hoach.docx'), os.path.join(self.tm, 'Ke hoach.docx'))  # chép rồi người dùng mới dời gốc vào
        self.ng.luot()
        self.assertFalse(os.path.exists(self.chep('Desktop', 'Ke hoach.docx')))                     # bỏ bản chép: không trùng
        viet(os.path.join(self.dt, 'Bang ke.xlsx'), 'bảng kê')
        self.ng.luot()
        os.remove(self.chep('Desktop', 'Bang ke.xlsx'))                                             # người dùng xoá bản chép: thôi chép
        self.assertEqual(self.ng.luot(), 0)
        self.assertFalse(os.path.exists(self.chep('Desktop', 'Bang ke.xlsx')))

    def test_khong_lay_file_nhay_cam(self):
        import zipfile

        def xlsx(p, chu):
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with zipfile.ZipFile(p, 'w') as z:
                z.writestr('xl/sharedStrings.xml', '<sst><si><t>%s</t></si></sst>' % chu)
        viet(os.path.join(self.dt, 'Ca nhan', 'Don xin.docx'), 'x')                    # thư mục Cá nhân: không lấy cả thư mục
        viet(os.path.join(self.dt, 'Riêng tư', 'a.pdf'), 'x')
        viet(os.path.join(self.dt, 'Dự án', 'Mật', 'b.pdf'), 'x')                     # tầng nào cũng vậy
        viet(os.path.join(self.dt, 'Mặt bằng kho', 'So do.docx'), 'sơ đồ')            # "mặt bằng" không phải "mật"
        for t in ('CCCD Nguyễn Văn A.pdf', 'Sao kê VCB T10.pdf', 'Bảng lương tháng 10.xlsx', 'Phieu luong T9.pdf', 'Kết quả xét nghiệm.pdf', 'So yeu ly lich.docx'):
            viet(os.path.join(self.dt, t), 'x')
        viet(os.path.join(self.dt, 'Khối lượng phế liệu T10.xlsx'), 'khối lượng')    # "khối lượng" không phải lương
        viet(os.path.join(self.dt, 'CV 123 gui UBND.docx'), 'công văn')               # CV là công văn
        xlsx(os.path.join(self.dt, 'T10.xlsx'), 'Họ tên | Lương cơ bản | Thực lĩnh')   # tên vô hại, bên trong là bảng lương
        xlsx(os.path.join(self.dt, 'Can hang.xlsx'), 'Khối lượng | Đơn giá | Thành tiền')
        self.assertEqual(self.ng.luot(), 4)
        da = sorted(os.path.relpath(os.path.join(r, f), self.chep()).replace(os.sep, '/') for r, _d, fs in os.walk(self.chep()) for f in fs)
        self.assertEqual(da, ['Desktop/CV 123 gui UBND.docx', 'Desktop/Can hang.xlsx', 'Desktop/Khối lượng phế liệu T10.xlsx', 'Desktop/Mặt bằng kho/So do.docx'])
        self.assertEqual(self.ng.xem()['bo_qua'], 10)
        # chép rồi mới thành nhạy cảm (sửa thành bảng lương): bỏ bản chép, gốc để nguyên
        xlsx(os.path.join(self.dt, 'Can hang.xlsx'), 'Thực lĩnh')
        os.utime(os.path.join(self.dt, 'Can hang.xlsx'), (time.time() + 5,) * 2)
        self.ng.luot()
        self.assertFalse(os.path.exists(self.chep('Desktop', 'Can hang.xlsx')))
        self.assertTrue(os.path.isfile(os.path.join(self.dt, 'Can hang.xlsx')))
        # người dùng bấm Không lấy: bỏ bản chép, sửa gốc cũng không chép lại; cả thư mục thì thư mục chứa file, không bao giờ cả Desktop
        self.ng.khong_lay('Desktop/CV 123 gui UBND.docx')
        self.assertFalse(os.path.exists(self.chep('Desktop', 'CV 123 gui UBND.docx')))
        os.utime(os.path.join(self.dt, 'CV 123 gui UBND.docx'), (time.time() + 9,) * 2)
        self.ng.luot()
        self.assertFalse(os.path.exists(self.chep('Desktop', 'CV 123 gui UBND.docx')))
        self.assertEqual(self.ng.khong_lay('Desktop/Khối lượng phế liệu T10.xlsx', ca_thu_muc=True), 'Desktop/Khối lượng phế liệu T10.xlsx')
        self.assertEqual(self.ng.khong_lay('Desktop/Mặt bằng kho/So do.docx', ca_thu_muc=True), 'Desktop/Mặt bằng kho')
        viet(os.path.join(self.dt, 'Mặt bằng kho', 'Moi.docx'), 'mới')
        self.ng.luot()
        self.assertFalse(os.path.exists(self.chep('Desktop', 'Mặt bằng kho')))
        self.assertRaises(ValueError, self.ng.khong_lay, '../x')

    def test_thu_muc_lam_viec_nam_trong_desktop(self):
        tm = os.path.join(self.dt, 'Bao Long')
        viet(os.path.join(tm, 'Trong.docx'), 'trong thư mục làm việc')
        viet(os.path.join(self.dt, 'Ngoai.docx'), 'ngoài')
        ng = ngoai.Ngoai(tm, os.path.join(self.goc, 'so2.json'), lambda: [('Desktop', self.dt, 4)])
        self.assertEqual(ng.luot(), 1)
        self.assertFalse(os.path.exists(os.path.join(tm, 'Ngoai-thu-muc', 'Desktop', 'Bao Long')))   # không tự chép chính mình


class DriveCuaNguoiDung(unittest.TestCase):
    """B nối Google Drive trên Bàn Việc: đăng nhập chỉ đọc; chỉ lấy mục do tài khoản được giao lại (A) chia sẻ, máy chủ quyết; Drive riêng của B không lấy."""

    def cho(self, dv):
        for _ in range(100):
            if not dv.xem()['dang']:
                break
            time.sleep(0.02)
        return dv.xem()

    def test_noi_keo_ngat(self):
        tm = tempfile.mkdtemp(dir=TMP)
        lenh = []

        def chay(l, het_gio, thay_dong=lambda s: None):
            lenh.append(l)
            if l[1] == 'config' and l[2] == 'create':
                thay_dong('Please go to the following link: http://127.0.0.1:53682/auth?state=abcXYZ')
            if l[1] == 'copy':
                viet(os.path.join(l[3], 'Hop dong A.docx'), 'x')
            if l[1] == 'lsjson' and '--dirs-only' in l:
                thay_dong('2026/11/17 09:00:00 NOTICE: dòng nhật ký lẫn vào')
                thay_dong('[{"ID": "1DiRcUaToI1", "Path": "Du an/Bao gia", "Name": "Bao gia", "IsDir": true}]')
            elif l[1] == 'lsjson':
                thay_dong('[{"ID": "1AbCdEfGhIjK", "Name": "Hồ sơ của A", "IsDir": true, "Metadata": {"owner": "A@cty.vn"}},')
                thay_dong('{"ID": "1ZzYyXxWwVvU", "Name": "Ảnh đi chơi", "IsDir": true, "Metadata": {"owner": "ban.be@gmail.com"}}]')
            return 0
        rc = os.path.join(tm, 'rclone.exe')
        viet(rc, 'rclone')
        cu = drive_ban.tim_rclone
        drive_ban.tim_rclone = lambda chung='': rc
        self.addCleanup(setattr, drive_ban, 'tim_rclone', cu)
        dv = drive_ban.DriveBan(tm, '', chay=chay)
        dv.tep_tt = os.path.join(tm, 'drive.json')
        dv.cho_tra = 0
        self.assertEqual(dv.xem(), {'duoc': False})                                    # chưa được bật: khối ẩn, không nối được
        self.assertRaises(ValueError, dv.noi)
        viet(os.path.join(tm, '_hop-thu', 'drive-ban-giao.json'), json.dumps({'v': 1, 'duoc': True}))   # người điều hành bật cho bàn này
        dv.noi()
        x = self.cho(dv)
        self.assertEqual((x['noi'], x['so'], x['loi']), (True, 0, ''))                   # chưa có câu trả lời của máy chủ: chưa lấy gì
        self.assertEqual(x['nguoi_chia'], [{'chu': 'a@cty.vn', 'so': 1, 'ten': ['Hồ sơ của A']},          # không cần biết trước email của A:
                                           {'chu': 'ban.be@gmail.com', 'so': 1, 'ten': ['Ảnh đi chơi']}])  # Bàn Việc kể ai đã chia sẻ gì, người dùng chọn
        tao = [l for l in lenh if l[1:3] == ['config', 'create']]
        self.assertTrue(tao and 'scope=drive.readonly' in tao[0])                       # chỉ đọc
        self.assertTrue(any(l[1] == 'lsjson' and '--drive-shared-with-me' in l and '-M' in l for l in lenh))   # đọc kèm chủ sở hữu
        self.assertFalse(any(l[1] in ('copy', 'size') or '--dirs-only' in l for l in lenh))   # Drive riêng của B: không đụng tới khi chưa được bật
        xin = os.listdir(os.path.join(tm, '_hop-thu', 'drive-chung'))
        self.assertEqual(len(xin), 1)
        with open(os.path.join(tm, '_hop-thu', 'drive-chung', xin[0]), encoding='utf-8') as f:
            j = json.load(f)
        self.assertEqual(([x['chu'] for x in j['ds']], j['cua_toi']), (['a@cty.vn', 'ban.be@gmail.com'], []))
        dv.chon('A@cty.vn')                                                                     # bấm Lấy cạnh tài khoản của A
        x = self.cho(dv)
        self.assertEqual(x['chon_chu'], ['a@cty.vn'])
        self.assertRaises(ValueError, dv.chon, 'khong-phai-email')
        d = os.path.join(tm, '_hop-thu', 'drive-chung')
        with open(max((os.path.join(d, f) for f in os.listdir(d)), key=os.path.getmtime), encoding='utf-8') as f:
            self.assertEqual(json.load(f)['chon_chu'], ['a@cty.vn'])                             # chọn xong: gửi phiếu mới ngay
        viet(os.path.join(tm, '_hop-thu', 'drive-chung-tra', xin[0]), json.dumps({'v': 1, 'cua_ban': ['1AbCdEfGhIjK'], 'ban_khac': [],
             'chu_duoc': ['a@cty.vn'], 'cua_toi': False, 'bo_qua': [{'ten': 'Ảnh đi chơi', 'chu': 'ban.be@gmail.com'}]}))
        n = len(lenh)
        dv.keo()
        x = self.cho(dv)
        moi = lenh[n:]
        self.assertTrue(any('--drive-root-folder-id' in l and '1AbCdEfGhIjK' in l for l in moi))          # mục của A: kéo
        self.assertFalse(any('1ZzYyXxWwVvU' in l for l in moi))                                          # mục người khác chia sẻ cho B: không
        self.assertFalse(any(l[1] == 'copy' and '--drive-root-folder-id' not in l for l in moi))          # Drive riêng của B: không
        self.assertEqual((x['chu_duoc'], x['bo_qua'], x['cua_toi']), (['a@cty.vn'], [{'ten': 'Ảnh đi chơi', 'chu': 'ban.be@gmail.com'}], False))
        self.assertEqual(len(os.listdir(os.path.join(tm, '_hop-thu', 'drive-chung'))), 2)                # danh sách không đổi: không gửi phiếu mới
        # người điều hành bật Drive của tôi cho bàn này (ví dụ chính A trước khi nghỉ): lấy cả Drive riêng, báo mã thư mục
        viet(os.path.join(tm, '_hop-thu', 'drive-chung-tra', '20991231-000000-ffff.json'), json.dumps({'v': 1, 'cua_ban': ['1AbCdEfGhIjK'], 'ban_khac': [],
             'chu_duoc': ['a@cty.vn'], 'cua_toi': True, 'bo_qua': []}))
        dv.keo()
        x = self.cho(dv)
        self.assertTrue(os.path.isfile(os.path.join(tm, 'Google-Drive', 'Cua-toi', 'Hop dong A.docx')))
        d = os.path.join(tm, '_hop-thu', 'drive-chung')
        xin = max((os.path.join(d, f) for f in os.listdir(d)), key=os.path.getmtime)            # phiếu mới nhất (hai phiếu trong cùng một giây: xếp theo tên không chắc)
        with open(xin, encoding='utf-8') as f:
            self.assertEqual(json.load(f)['cua_toi'], [{'id': '1DiRcUaToI1', 'duong': 'Du an/Bao gia'}])
        self.assertTrue(all('--inplace' in l for l in lenh if l[1] == 'copy'))          # không file tạm .partial: máy chủ không tưởng là file bị xoá
        self.assertTrue(all('sync' not in l and '--delete' not in ' '.join(l) for l in lenh))   # chỉ chép, không bao giờ xoá
        dv.ngat()
        self.assertFalse(dv.xem()['noi'])
        self.assertTrue(os.path.isfile(os.path.join(tm, 'Google-Drive', 'Cua-toi', 'Hop dong A.docx')))   # ngắt rồi file vẫn giữ

    def test_chua_bat_thi_an_va_khong_keo_ngam(self):
        """Bản 58: nhân sự làm trên Drive công ty, máy chủ tự kéo. Bàn chưa được bật thì khối ẩn và luồng kéo cũ không chạy, kể cả máy đã nối từ trước."""
        tm = tempfile.mkdtemp(dir=TMP)
        lenh = []
        rc = os.path.join(tm, 'rclone.exe')
        viet(rc, 'rclone')
        cu = drive_ban.tim_rclone
        drive_ban.tim_rclone = lambda chung='': rc
        self.addCleanup(setattr, drive_ban, 'tim_rclone', cu)
        dv = drive_ban.DriveBan(tm, '', chay=lambda l, h, t=lambda s: None: lenh.append(l) or 0)
        dv.tep_tt = os.path.join(tm, 'drive.json')
        dv.tt.update(noi=True, luc=0)                                                     # đã nối từ bản trước
        q = os.path.join(tm, '_hop-thu', 'drive-ban-giao.json')
        for noi_dung in (None, {'v': 1, 'duoc': False}, {'v': 1, 'duoc': 'true'}, 'hỏng'):
            if noi_dung is not None:
                viet(q, noi_dung if isinstance(noi_dung, str) else json.dumps(noi_dung))
            self.assertEqual(dv.xem(), {'duoc': False})
            for lam in (dv.keo, dv.noi, lambda: dv.chon('a@cty.vn'), lambda: dv.chon_link('https://drive.google.com/drive/folders/1AbCdEfGhIjKlMn')):
                with self.assertRaises(ValueError) as e:
                    lam()
                self.assertIn('chưa bật', str(e.exception))
        luot = []

        def ngu(s):                                                                       # vòng nền: chạy đúng một lượt
            luot.append(s)
            if len(luot) > 1:
                raise StopIteration
        cu_time = drive_ban.time
        drive_ban.time = types.SimpleNamespace(sleep=ngu, time=time.time)
        self.addCleanup(setattr, drive_ban, 'time', cu_time)
        dem = []
        dv.keo = lambda: dem.append(1)
        with self.assertRaises(StopIteration):
            dv.vong()
        self.assertEqual((dem, lenh), ([], []))                                           # không kéo ngầm
        viet(q, json.dumps({'v': 1, 'duoc': True}))                                        # bật rồi thì vòng nền kéo như cũ
        luot.clear()
        with self.assertRaises(StopIteration):
            dv.vong()
        self.assertEqual(dem, [1])
        self.assertFalse(os.path.exists(os.path.join(tm, '_hop-thu', 'drive-chung')))     # không gửi phiếu
        self.assertRaises(ValueError, dv.chon, '@gmail.com')                                 # chọn cả tên miền: không nhận


class ChiaMucDriveChung(unittest.TestCase):
    """B và C cùng được người nghỉ việc chia sẻ: máy chủ chỉ cho một bàn kéo mỗi mục."""

    def setUp(self):
        cu = (srv.CS_FILE, json.loads(json.dumps(mc.chia_se.CS)), mc.dong_bo.st_day)
        srv.CS_FILE = os.path.join(tempfile.mkdtemp(dir=TMP), 'cs.json')
        mc.chia_se.CS.update(muc={}, phieu={}, chon={}, sach={}, xong={})
        mc.dong_bo.st_day = lambda *a, **k: None
        mc.chia_se.CS_DANG.clear()
        cu_ch, cu_bg, cu_mc = mc.chia_se.cs_cau_hinh, mc.chia_se.cs_ban_giao, mc.chia_se.cs_ma_cty
        mc.chia_se.cs_cau_hinh = lambda: ({'a@cty.vn'}, True)       # lấy mục của A; Drive của tôi bật cho mọi bàn
        mc.chia_se.cs_ban_giao = lambda: True                        # mọi bàn được dùng Google Drive trên Bàn Việc (bàn giao)
        mc.chia_se.cs_ma_cty = lambda: set()
        self.addCleanup(setattr, mc.chia_se, 'cs_cau_hinh', cu_ch)
        self.addCleanup(setattr, mc.chia_se, 'cs_ban_giao', cu_bg)
        self.addCleanup(setattr, mc.chia_se, 'cs_ma_cty', cu_mc)
        self.goc_cs = (cu_ch, cu_bg, cu_mc)
        for b in ('An', 'Binh'):
            for d in ('Google-Drive', 'Tai-lieu-nhan'):
                p = os.path.join(KHO, 'Nhan-vien', b, d)
                self.addCleanup(shutil.rmtree, p, True)
            for d in ('drive-chung', 'drive-chung-tra', 'thu-muc-chung', 'xin-chung', 'xin-chung-tra'):
                p = os.path.join(KHO, 'Nhan-vien', b, hop_thu.TEN, d)
                shutil.rmtree(p, ignore_errors=True)
                self.addCleanup(shutil.rmtree, p, True)

        self.addCleanup(shutil.rmtree, os.path.join(KHO, 'Luu-tru', '_Drive-chung'), True)

        def tra_lai():
            srv.CS_FILE, mc.dong_bo.st_day = cu[0], cu[2]
            mc.chia_se.CS.update(cu[1])
        self.addCleanup(tra_lai)

    def test_chi_ban_duoc_bat_va_khong_lay_lai_drive_cong_ty(self):
        """Lối Google Drive trên Bàn Việc chỉ cho bàn được bật (bàn giao tài liệu người nghỉ việc). Mục là của Drive công ty (máy chủ đã tự kéo)
        thì không bao giờ lấy qua lối này, kể cả theo link hay theo tài khoản đã chọn. "@gmail.com" không khớp mọi người."""
        now = time.time()
        ds = [{'id': '1AbCdEfGhIjK', 'ten': 'Hồ sơ của A', 'muc': True, 'chu': 'a@cty.vn'}, {'id': '1CoNgTyDaDuYeT', 'ten': '02_BaoCao_DaDuyet', 'muc': True, 'chu': 'a@cty.vn'}]
        mc.chia_se.cs_ban_giao = lambda: {'An'}
        tra = srv.cs_chia('Binh', ds, now, [{'id': '1FoLdErBiNh1', 'duong': 'Rieng'}], ['a@cty.vn'], chon_link=['1AbCdEfGhIjK'])
        self.assertEqual((tra['cua_ban'], tra['duoc'], mc.chia_se.CS['muc'], mc.chia_se.CS['chon']), ([], False, {}, {}))   # chưa bật: rỗng, sổ không ghi gì
        mc.chia_se.cs_ma_cty = lambda: {'1CoNgTyDaDuYeT'}
        tra = srv.cs_chia('An', ds, now)
        self.assertEqual((tra['cua_ban'], [x['ten'] for x in tra['bo_qua']]), (['1AbCdEfGhIjK'], ['02_BaoCao_DaDuyet']))
        self.assertEqual(srv.cs_chia('An', ds, now + 60, chon_link=['1CoNgTyDaDuYeT'])['cua_ban'], [])          # theo link cũng không
        self.assertNotIn('1CoNgTyDaDuYeT', mc.chia_se.CS['muc'])
        mc.chia_se.cs_cau_hinh = lambda: (set(), set())
        self.assertEqual(srv.cs_chia('An', [{'id': '1BaNbEfGhIjK', 'ten': 'Ảnh', 'muc': True, 'chu': 'ban.be@gmail.com'}], now, (), ['@gmail.com'])['cua_ban'], [])
        cau_hinh, ban_giao, nap = self.goc_cs
        cu_nap = mc.chia_se.load_conf
        self.addCleanup(setattr, mc.chia_se, 'load_conf', cu_nap)
        mc.chia_se.load_conf = lambda p=None: {'drive_chu': 'A.Nghi@gmail.com, @gmail.com, @CTY.vn', 'drive_ban_giao': 'An'}
        self.assertEqual((cau_hinh()[0], ban_giao()), ({'a.nghi@gmail.com', '@cty.vn'}, {'An'}))      # "@gmail.com" bị bỏ: sẽ khớp mọi tài khoản
        mc.chia_se.load_conf = lambda p=None: {}
        self.assertEqual(ban_giao(), set())                                               # mặc định: không bàn nào

    def test_ghi_cho_moi_ban_biet_duoc_dung_khong(self):
        mc.chia_se.cs_ban_giao = lambda: {'Binh'}
        day = []
        mc.dong_bo.st_day = lambda ban, *a, **k: day.append(ban)
        for b in ('An', 'Binh'):
            p = os.path.join(KHO, 'Nhan-vien', b, hop_thu.TEN, 'drive-ban-giao.json')
            self.addCleanup(lambda p=p: os.path.exists(p) and os.remove(p))
        mc.chia_se.cs_quyen_tick()
        doc = lambda b: json.loads(Path(os.path.join(KHO, 'Nhan-vien', b, hop_thu.TEN, 'drive-ban-giao.json')).read_text(encoding='utf-8'))
        self.assertEqual((doc('An'), doc('Binh')), ({'v': 1, 'duoc': False}, {'v': 1, 'duoc': True}))
        self.assertIn('An', day)
        day.clear()
        mc.chia_se.cs_quyen_tick()
        self.assertNotIn('An', day)                                                        # không đổi thì không ghi lại, không đẩy
        mc.chia_se.cs_ban_giao = lambda: set()
        mc.chia_se.cs_quyen_tick()
        self.assertEqual((doc('Binh'), 'Binh' in day), ({'v': 1, 'duoc': False}, True))

    def test_moi_muc_mot_ban(self):
        now = time.time()
        ds = [{'id': '1AbCdEfGhIjK', 'ten': 'Hồ sơ của A', 'muc': True, 'chu': 'a@cty.vn'}, {'id': '1ZzYyXxWwVvU', 'ten': 'Bao gia.xlsx', 'muc': False, 'chu': 'a@cty.vn'}]
        for b, duoi, them in (('Binh', '000a', ds[1:]), ('An', '000b', ds)):
            viet(os.path.join(KHO, 'Nhan-vien', b, hop_thu.TEN, 'drive-chung', '%s-%s.json' % (nhan(now), duoi)), json.dumps({'v': 1, 'ds': them}))
            srv.cs_tick(now)
        doc = lambda b: json.loads(Path(os.path.join(KHO, 'Nhan-vien', b, hop_thu.TEN, 'drive-chung-tra', os.listdir(os.path.join(KHO, 'Nhan-vien', b, hop_thu.TEN, 'drive-chung-tra'))[0])).read_text(encoding='utf-8'))
        self.assertEqual(doc('Binh')['cua_ban'], ['1ZzYyXxWwVvU'])
        self.assertEqual((doc('An')['cua_ban'], doc('An')['ban_khac']), (['1AbCdEfGhIjK'], [{'id': '1ZzYyXxWwVvU', 'ten': 'Bao gia.xlsx', 'ban': 'Binh'}]))
        self.assertEqual(srv.cs_chia('An', ds, now + 8 * 86400)['cua_ban'], ['1AbCdEfGhIjK', '1ZzYyXxWwVvU'])   # Binh bảy ngày không báo lại: giao An

    def test_keo_tron_roi_thi_thoi_lay_tu_drive(self):
        """Mọi mục được giao lại đã có bàn giữ báo kéo trọn: máy chủ chốt, từ đó trả về không mục nào để kéo."""
        now = time.time()
        ds = [{'id': '1AbCdEfGhIjK', 'ten': 'Hop dong', 'muc': True, 'chu': 'a@cty.vn'}, {'id': '1ZzYyXxWwVvU', 'ten': 'Hoa don', 'muc': True, 'chu': 'a@cty.vn'}]
        self.assertEqual(len(srv.cs_chia('An', ds, now)['cua_ban']), 2)
        tra = srv.cs_chia('An', ds, now + 900, sach=['1AbCdEfGhIjK'])                      # mới trọn một mục: chưa chốt
        self.assertEqual(len(tra['cua_ban']), 2)
        self.assertFalse(mc.chia_se.drive_xong())
        tra = srv.cs_chia('An', ds, now + 1800, sach=['1AbCdEfGhIjK', '1ZzYyXxWwVvU'])
        self.assertEqual((tra['cua_ban'], tra.get('xong'), tra['cua_toi']), ([], True, False))
        self.assertTrue(mc.chia_se.drive_xong())
        self.assertEqual(srv.cs_chia('Binh', ds, now + 2000)['cua_ban'], [])                # bàn khác cũng thôi kéo

    def test_chon_theo_link_chi_lay_dung_thu_muc_do(self):
        """Dán link thư mục được giao lại: chỉ đúng mã đó được kéo; mục khác cùng chủ chia sẻ, Drive của tôi đều không lấy."""
        now = time.time()
        ds = [{'id': '1AbCdEfGhIjK', 'ten': 'Tai lieu cong ty', 'muc': True, 'chu': 'a@cty.vn'},
              {'id': '1ZzYyXxWwVvU', 'ten': 'Anh gia dinh', 'muc': True, 'chu': 'a@cty.vn'},
              {'id': '1LlMmNnOoPpQ', 'ten': 'Thu muc theo link', 'muc': True, 'chu': ''}]
        tra = srv.cs_chia('An', ds, now, chon_link=['1LlMmNnOoPpQ'])
        self.assertEqual((tra['cua_ban'], tra['cua_toi'], tra['theo_link']), (['1LlMmNnOoPpQ'], False, True))
        self.assertEqual(sorted(x['ten'] for x in tra['bo_qua']), ['Anh gia dinh', 'Tai lieu cong ty'])
        self.assertEqual(srv.cs_chia('Binh', ds, now + 60, chon_link=['1LlMmNnOoPpQ'])['cua_ban'], [])     # bàn khác cùng dán link: một bàn kéo thôi
        cu = mc.chia_se.cs_link
        mc.chia_se.cs_link = lambda: {'1AbCdEfGhIjK'}                                                       # công ty đặt sẵn link trong cau-hinh.json
        self.addCleanup(setattr, mc.chia_se, 'cs_link', cu)
        self.assertEqual(sorted(srv.cs_chia('Chi', ds, now + 120)['cua_ban']), ['1AbCdEfGhIjK'])

    def test_ma_trong_link_drive(self):
        for u, ma in (('https://drive.google.com/drive/folders/1LlMmNnOoPpQrS?usp=sharing', '1LlMmNnOoPpQrS'),
                      ('https://drive.google.com/drive/u/1/folders/1LlMmNnOoPpQrS', '1LlMmNnOoPpQrS'),
                      ('https://docs.google.com/document/d/1AbCdEfGhIjKlM/edit', '1AbCdEfGhIjKlM'),
                      ('https://drive.google.com/open?id=1ZzYyXxWwVvUu', '1ZzYyXxWwVvUu'), ('xin chao', None)):
            self.assertEqual(drive_ban.ma_link(u), ma)

    def test_dong_nghiep_chia_thu_muc_cua_minh(self):
        """An nối Drive (đã kéo cả Drive của tôi), share thư mục cho Binh: Binh không kéo thêm bản, xem bản của An trên máy chủ."""
        now = time.time()
        g = os.path.join(KHO, 'Nhan-vien', 'An', 'Google-Drive', 'Cua-toi', 'Du an', mc.chia_se.ma_hoa_ten('Bao gia: 2026'))   # rclone đổi ':' khi ghi xuống ổ
        viet(os.path.join(g, 'Thang 11.xlsx'), 'bảng giá')
        mc.chia_se.cs_chia('NhanvienE', [{'id': '1OwNeRfIrSt', 'ten': 'Hop dong', 'muc': True, 'chu': 'a@cty.vn'}], now)          # NhanvienE giữ trước, rồi người sở hữu nối Drive
        cua_toi = [{'id': '1FoLdErAbCdE', 'duong': 'Du an/Bao gia: 2026'}, {'id': '1OwNeRfIrSt', 'duong': 'Hop dong'},
                   {'id': '1BoQuaXxYyZz', 'duong': 'Rac'}, {'id': '1XxXx', 'duong': 'ma sai'}, {'id': '1DuOnGsAiIi', 'duong': '../x'}]
        mc.chia_se.cs_chia('An', [], now, cua_toi)
        self.assertNotIn('1XxXx', mc.chia_se.CS['muc'])
        self.assertNotIn('1DuOnGsAiIi', mc.chia_se.CS['muc'])
        tra = mc.chia_se.cs_chia('Binh', [{'id': '1FoLdErAbCdE', 'ten': 'Bao gia: 2026', 'muc': True, 'chu': 'a@cty.vn'}], now)
        self.assertEqual((tra['cua_ban'], tra['ban_khac']), ([], [{'id': '1FoLdErAbCdE', 'ten': 'Bao gia: 2026', 'ban': 'An'}]))   # không kéo thêm bản
        self.assertEqual(mc.chia_se.cs_chia('NhanvienE', [{'id': '1OwNeRfIrSt', 'ten': 'Hop dong', 'muc': True, 'chu': 'a@cty.vn'}], now)['cua_ban'], [])  # người sở hữu giữ: NhanvienE thôi kéo
        srv.cs_dang(now)
        self.assertEqual([(m['ten'], m['ban'], [x['duong'] for x in m['ds']]) for m in thu_muc_chung.danh_muc(os.path.join(KHO, 'Nhan-vien', 'Binh'))],
                         [('Bao gia: 2026', 'An', ['Thang 11.xlsx'])])
        self.assertEqual(mc.chia_se.cs_danh_muc('An'), [])
        q = mc.chia_se.tai_lieu.quyen
        self.assertEqual(q('Binh', {'duong': 'Nhan-vien/An/Google-Drive/Cua-toi/Du an/' + mc.chia_se.ma_hoa_ten('Bao gia: 2026') + '/Thang 11.xlsx', 'khu': 'nv', 'chu': 'An'}), 'thang')
        self.assertEqual(q('Binh', {'duong': 'Nhan-vien/An/Google-Drive/Cua-toi/Du an/Khac.xlsx', 'khu': 'nv', 'chu': 'An'}), 'duyet')          # ngoài thư mục được chia sẻ                                                 # thư mục của chính mình: không bày ở mục được chia sẻ
        # thư mục kiểu cũ "thêm vào Drive của tôi": đã kéo về cùng Drive của tôi, không kéo thêm vào Duoc-chia-se
        tra = mc.chia_se.cs_chia('Binh', [{'id': '1LeGaCyAbCd', 'ten': 'Cu', 'muc': True, 'chu': 'a@cty.vn'}], now, [{'id': '1LeGaCyAbCd', 'duong': 'Cu'}])
        self.assertEqual((tra['cua_ban'], tra['ban_khac']), ([], []))
        mc.chia_se.cs_chia('An', [], now + 60, cua_toi[:2])                                                 # 'Rac' đã xoá trên Drive, chưa ai xem: bỏ khỏi sổ
        self.assertNotIn('1BoQuaXxYyZz', mc.chia_se.CS['muc'])
        self.assertIn('1FoLdErAbCdE', mc.chia_se.CS['muc'])
        mc.chia_se.cs_chia('An', [], now + 120, cua_toi[1:2])                                               # đã có người xem: giữ trong sổ
        self.assertIn('1FoLdErAbCdE', mc.chia_se.CS['muc'])

    def test_nguoi_dung_tu_chon_nguoi_giao_lai(self):
        """Không cần người điều hành biết trước email của A: B bấm Lấy cạnh tài khoản của A trên Bàn Việc; chỉ áp cho bàn của B."""
        now = time.time()
        mc.chia_se.cs_cau_hinh = lambda: (set(), set())
        ds = [{'id': '1AbCdEfGhIjK', 'ten': 'Tài liệu công ty', 'muc': True, 'chu': 'a.nghi@gmail.com'},
              {'id': '1BaNbEaNhXx1', 'ten': 'Ảnh đi chơi', 'muc': True, 'chu': 'ban.be@gmail.com'}]
        tra = mc.chia_se.cs_chia('Binh', ds, now, (), ['A.Nghi@gmail.com'])
        self.assertEqual((tra['cua_ban'], tra['chu_duoc'], tra['chu_cty']), (['1AbCdEfGhIjK'], ['a.nghi@gmail.com'], []))
        self.assertEqual([x['ten'] for x in tra['bo_qua']], ['Ảnh đi chơi'])
        self.assertEqual(mc.chia_se.cs_chia('NhanvienE', ds, now)['cua_ban'], [])                    # NhanvienE chưa chọn: không lấy, không xem
        self.assertNotIn('NhanvienE', mc.chia_se.CS['muc']['1AbCdEfGhIjK']['xem'])
        self.assertEqual(mc.chia_se.CS['chon']['Binh'], ['a.nghi@gmail.com'])                   # sổ: bàn nào chọn lấy tài khoản nào

    def test_chi_lay_muc_cua_tai_khoan_duoc_giao(self):
        """Chỉ mục do tài khoản người điều hành chọn sở hữu mới được lấy, được xem; mục người khác chia sẻ cho bàn thì bỏ qua và kể tên."""
        now = time.time()
        ds = [{'id': '1AbCdEfGhIjK', 'ten': 'Tài liệu công ty', 'muc': True, 'chu': 'a@cty.vn'},
              {'id': '1BaNbEaNhXx1', 'ten': 'Ảnh đi chơi', 'muc': True, 'chu': 'ban.be@gmail.com'},
              {'id': '1KhOnGcHuXx2', 'ten': 'Không rõ chủ', 'muc': False}]
        tra = mc.chia_se.cs_chia('Binh', ds, now)
        self.assertEqual(tra['cua_ban'], ['1AbCdEfGhIjK'])
        self.assertEqual([x['ten'] for x in tra['bo_qua']], ['Ảnh đi chơi', 'Không rõ chủ'])
        self.assertNotIn('1BaNbEaNhXx1', mc.chia_se.CS['muc'])                                   # không vào sổ, không ai được xem
        mc.chia_se.cs_cau_hinh = lambda: (set(), set())                                         # chưa chọn tài khoản nào: không lấy gì
        tra = mc.chia_se.cs_chia('NhanvienE', ds, now)
        self.assertEqual((tra['cua_ban'], len(tra['bo_qua']), tra['cua_toi']), ([], 3, False))
        self.assertEqual(mc.chia_se.cs_chia('NhanvienE', [], now, [{'id': '1FoLdErNvEe1', 'duong': 'Rieng'}])['cua_toi'], False)
        self.assertNotIn('1FoLdErNvEe1', mc.chia_se.CS['muc'])                                   # Drive riêng không bật: không nhận
        mc.chia_se.cs_cau_hinh = lambda: ({'@cty.vn'}, {'NhanvienE'})                                # cả tên miền công ty; Drive của tôi chỉ bàn NhanvienE
        tra = mc.chia_se.cs_chia('NhanvienE', ds, now)
        self.assertEqual((tra['cua_ban'], tra['cua_toi']), ([], True))                         # Binh đã giữ mục của A
        self.assertEqual(tra['ban_khac'][0]['ban'], 'Binh')
        self.assertFalse(mc.chia_se._duoc_lay('ke.gia@notcty.vn', {'@cty.vn'}))
        self.assertTrue(mc.chia_se._duoc_lay('Nguoi.Moi@CTY.vn', {'@cty.vn'}))

    def test_lay_ca_thu_muc_va_nhieu_phieu(self):
        """Hàng nghìn file: lấy cả thư mục bằng một phiếu (liên kết cứng, giữ cây thư mục); bấm lấy nhiều file thì phiếu nào cũng được trả lời."""
        now = time.time()
        ds = [{'id': '1AbCdEfGhIjK', 'ten': 'Hồ sơ của A', 'muc': True, 'chu': 'a@cty.vn'}]
        g = os.path.join(KHO, 'Nhan-vien', 'An', 'Google-Drive', 'Duoc-chia-se', 'Hồ sơ của A (fGhIjK)')
        for i in range(30):
            viet(os.path.join(g, 'Khach hang', 'KH %02d' % i, 'Hop dong.docx'), 'hợp đồng %d' % i)
        viet(os.path.join(g, 'Bang gia.xlsx'), 'bảng giá')
        mc.chia_se.cs_chia('An', ds, now)
        mc.chia_se.cs_chia('Binh', ds, now)
        mc.chia_se.cs_giu_ban(now)
        srv.cs_dang(now)
        nha = os.path.join(KHO, 'Nhan-vien', 'Binh')
        self.assertEqual(thu_muc_chung.tom(nha)['so_tep'], 31)
        tra = srv.cs_lay('Binh', {'id': '1AbCdEfGhIjK', 'thu_muc': 'Khach hang'}, now)
        self.assertEqual((tra['tt'], tra['so'], tra['file']), ('da-giao', 30, 'Tai-lieu-nhan/Khach hang'))
        p = os.path.join(nha, 'Tai-lieu-nhan', 'Khach hang', 'KH 07', 'Hop dong.docx')
        with open(p, encoding='utf-8') as f:
            self.assertEqual(f.read(), 'hợp đồng 7')                                           # giữ cây thư mục: hai file cùng tên không đè nhau
        self.assertEqual(os.stat(p).st_ino, os.stat(os.path.join(KHO, 'Luu-tru', '_Drive-chung', 'Hồ sơ của A (fGhIjK)', 'Khach hang', 'KH 07', 'Hop dong.docx')).st_ino)   # liên kết cứng
        self.assertEqual(srv.cs_lay('Binh', {'id': '1AbCdEfGhIjK', 'thu_muc': 'Khach hang'}, now)['file'], 'Tai-lieu-nhan/Khach hang (2)')   # lấy lần nữa: không đè
        self.assertEqual(srv.cs_lay('Binh', {'id': '1AbCdEfGhIjK', 'thu_muc': ''}, now)['so'], 31)                                   # cả mục
        self.assertEqual(srv.cs_lay('Binh', {'id': '1AbCdEfGhIjK', 'thu_muc': '../An'}, now)['tt'], 'khong-duoc')
        self.assertEqual(srv.cs_lay('NhanvienE', {'id': '1AbCdEfGhIjK', 'thu_muc': ''}, now)['tt'], 'khong-duoc')                     # không được chia sẻ
        self.assertRaises(ValueError, thu_muc_chung.xin, nha, '1AbCdEfGhIjK', '', None, 'Khong co')
        ma = [thu_muc_chung.xin(nha, '1AbCdEfGhIjK', 'Khach hang/KH %02d/Hop dong.docx' % i, now + i) for i in range(25)]
        ma.append(thu_muc_chung.xin(nha, '1AbCdEfGhIjK', '', now + 30, thu='Khach hang/KH 01'))
        srv.cs_tick_lay(now + 31)
        self.assertEqual([thu_muc_chung.tra(nha, m)['tt'] for m in ma], ['da-giao'] * 26)       # quá hai mươi phiếu một lúc: không phiếu nào bị bỏ sót

    def test_xoa_o_dau_may_chu_van_giu(self):
        """Máy chủ là chủ bản: người giữ xoá file trên máy mình (hay xoá cả thư mục cho nhẹ ổ), file đó đã mất trên Drive, máy chủ vẫn còn,
        người được chia sẻ vẫn thấy và lấy được, không ai duyệt. File sửa thì máy chủ nhận bản mới."""
        now = time.time()
        ds = [{'id': '1AbCdEfGhIjK', 'ten': 'Hồ sơ của A', 'muc': True, 'chu': 'a@cty.vn'}]
        g = os.path.join(KHO, 'Nhan-vien', 'An', 'Google-Drive', 'Duoc-chia-se', 'Hồ sơ của A (fGhIjK)')
        viet(os.path.join(g, 'Khach hang', 'Hop dong.docx'), 'hợp đồng')
        viet(os.path.join(g, 'Bang gia.xlsx'), 'bảng giá cũ')
        viet(os.path.join(g, '~$Bang gia.xlsx'), 'khoá của Excel')
        mc.chia_se.cs_chia('An', ds, now)
        mc.chia_se.cs_chia('Binh', ds, now)
        self.assertEqual(mc.chia_se.cs_giu_ban(now), 2)
        kho = os.path.join(KHO, 'Luu-tru', '_Drive-chung', 'Hồ sơ của A (fGhIjK)')
        self.assertEqual(os.stat(os.path.join(kho, 'Bang gia.xlsx')).st_ino, os.stat(os.path.join(g, 'Bang gia.xlsx')).st_ino)   # liên kết cứng: không tốn thêm chỗ
        self.assertEqual(mc.chia_se.cs_giu_ban(now), 0)                                                                      # không đổi: không làm lại
        shutil.rmtree(os.path.join(g, 'Khach hang'))                                                                         # An xoá trên máy mình
        os.remove(os.path.join(g, 'Bang gia.xlsx'))
        viet(os.path.join(g, 'Bang gia.xlsx'), 'bảng giá mới hơn')                                                          # Syncthing đưa bản sửa: file mới thay chỗ
        os.utime(os.path.join(g, 'Bang gia.xlsx'), (now + 60, now + 60))
        self.assertEqual(mc.chia_se.cs_giu_ban(now + 60), 1)
        with open(os.path.join(kho, 'Bang gia.xlsx'), encoding='utf-8') as f:
            self.assertEqual(f.read(), 'bảng giá mới hơn')
        self.assertTrue(os.path.isfile(os.path.join(kho, 'Khach hang', 'Hop dong.docx')))                                 # đã xoá bên máy An: máy chủ vẫn giữ
        dm = mc.chia_se.cs_danh_muc('Binh')
        self.assertEqual(sorted(x['duong'] for x in dm[0]['ds']), ['Bang gia.xlsx', 'Khach hang/Hop dong.docx'])
        self.assertEqual(srv.cs_lay('Binh', {'id': '1AbCdEfGhIjK', 'duong': 'Khach hang/Hop dong.docx'}, now)['tt'], 'da-giao')
        q = mc.chia_se.tai_lieu.quyen
        self.assertEqual(q('Binh', {'duong': os.path.join('Luu-tru', '_Drive-chung', 'Hồ sơ của A (fGhIjK)', 'Khach hang', 'Hop dong.docx'), 'khu': 'chia', 'chu': ''}), 'thang')
        self.assertEqual(q('NhanvienE', {'duong': 'Luu-tru/_Drive-chung/Hồ sơ của A (fGhIjK)/Bang gia.xlsx', 'khu': 'chia', 'chu': ''}), 'duyet')
        ke = [(r.replace(os.sep, '/'), k) for r, k, _c in mc.chia_se.tai_lieu._liet_ke(KHO) if '_Drive-chung' in r]
        self.assertIn(('Luu-tru/_Drive-chung/Hồ sơ của A (fGhIjK)/Khach hang/Hop dong.docx', 'chia'), ke)                 # ô xin giấy tờ tìm ra, kể cả file đã xoá bên máy An

    def test_giay_to_nhay_cam_va_file_chay_duoc_trong_muc_chia_se(self):
        """Bàn tự báo mình được chia sẻ mục nào: lương, nhân sự trong mục đó vẫn qua người điều hành duyệt; file chạy được không bày, không giao."""
        now = time.time()
        ds = [{'id': '1AbCdEfGhIjK', 'ten': 'Hồ sơ của A', 'muc': True, 'chu': 'a@cty.vn'}]
        g = os.path.join(KHO, 'Nhan-vien', 'An', 'Google-Drive', 'Duoc-chia-se', 'Hồ sơ của A (fGhIjK)')
        viet(os.path.join(g, 'Khach hang', 'Hop dong Hoa Phat.docx'), 'hợp đồng')
        viet(os.path.join(g, 'Nhan su', 'Bang luong T10.xlsx'), 'lương')
        viet(os.path.join(g, 'Bao gia.pdf.exe'), 'MZ')
        mc.chia_se.cs_chia('An', ds, now)
        mc.chia_se.cs_chia('Binh', ds, now)
        self.assertEqual(sorted(mc.chia_se.cs_goc(mc.chia_se.CS['muc']['1AbCdEfGhIjK'], '1AbCdEfGhIjK')[1]), ['Khach hang/Hop dong Hoa Phat.docx', 'Nhan su/Bang luong T10.xlsx'])
        q = mc.chia_se.tai_lieu.quyen
        tl = lambda d, **k: dict({'duong': 'Nhan-vien/An/Google-Drive/Duoc-chia-se/Hồ sơ của A (fGhIjK)/' + d, 'khu': 'nv', 'chu': 'An'}, **k)  # noqa: E731
        self.assertEqual((q('Binh', tl('Khach hang/Hop dong Hoa Phat.docx')), q('Binh', tl('Nhan su/Bang luong T10.xlsx'))), ('thang', 'duyet'))
        self.assertEqual(q('Binh', tl('Khach hang/x.xlsx', loai='Bảng lương')), 'duyet')                    # chữ trong file là bảng lương dù tên không nói
        cu = mc.chia_se.tai_lieu.PHAN_QUYEN
        self.addCleanup(setattr, mc.chia_se.tai_lieu, 'PHAN_QUYEN', cu)
        mc.chia_se.tai_lieu.PHAN_QUYEN = lambda: {'Binh': ['Hợp đồng'], 'Sep': '*'}
        self.assertEqual((q('Binh', tl('Khach hang/Hop dong Hoa Phat.docx', loai='Hợp đồng')), q('Binh', tl('Nhan su/Bang luong T10.xlsx', loai='Bảng lương')),
                          q('Sep', tl('Nhan su/Bang luong T10.xlsx', loai='Bảng lương'))), ('thang', 'duyet', 'thang'))
        self.assertEqual(srv.cs_lay('Binh', {'id': '1AbCdEfGhIjK', 'duong': 'Nhan su/Bang luong T10.xlsx'}, now), {'tt': 'khong-duoc', 'loi': mc.chia_se.DUYET_CHIA})
        self.assertEqual(srv.cs_lay('Binh', {'id': '1AbCdEfGhIjK', 'duong': 'Bao gia.pdf.exe'}, now)['tt'], 'khong-duoc')
        tra = srv.cs_lay('Binh', {'id': '1AbCdEfGhIjK', 'thu_muc': ''}, now)
        self.assertEqual((tra['tt'], tra['so']), ('da-giao', 1))
        self.assertIn('1 file nhạy cảm', tra['loi'])
        nhan_ve = os.path.join(KHO, 'Nhan-vien', 'Binh', 'Tai-lieu-nhan')
        self.assertEqual(sorted(os.path.relpath(os.path.join(a, f), nhan_ve).replace(os.sep, '/') for a, _d, fs in os.walk(nhan_ve) for f in fs), ['Hồ sơ của A/Khach hang/Hop dong Hoa Phat.docx'])
        self.assertTrue(mc.chia_se.tai_lieu._bo_tep('Bao gia.pdf.EXE') and mc.chia_se.tai_lieu._bo_tep('in.js') and not mc.chia_se.tai_lieu._bo_tep('Hop dong.docx'))

    def test_ban_khong_giu_van_nhin_va_lay_duoc(self):
        """A nghỉ, share cho An và Binh; An giữ bản trên máy chủ. Binh nhìn cả thư mục trên Bàn Việc và lấy file mình cần, không phải nhớ tên."""
        now = time.time()
        ds = [{'id': '1AbCdEfGhIjK', 'ten': 'Hồ sơ của A', 'muc': True, 'chu': 'a@cty.vn'}]
        g = os.path.join(KHO, 'Nhan-vien', 'An', 'Google-Drive', 'Duoc-chia-se', 'Hồ sơ của A (fGhIjK)')   # mỗi mục một thư mục, tên do máy chủ đặt
        viet(os.path.join(g, 'Khach hang', 'Hop dong Hoa Phat.docx'), 'hợp đồng')
        viet(os.path.join(g, 'Bang gia 2026.xlsx'), 'bảng giá')
        self.assertEqual(mc.chia_se.cs_chia('An', ds, now)['thu_muc'], {'1AbCdEfGhIjK': 'Hồ sơ của A (fGhIjK)'})
        mc.chia_se.cs_chia('Binh', ds, now)
        self.assertEqual(mc.chia_se.cs_chia('An', [dict(ds[0], ten='Hồ sơ A (đổi tên)')], now)['thu_muc'], {'1AbCdEfGhIjK': 'Hồ sơ của A (fGhIjK)'})   # đổi tên trên Drive: thư mục giữ nguyên
        mc.chia_se.cs_chia('NhanvienE', [{'id': '1ZzYyXxWwVvU', 'ten': 'Khác', 'muc': True, 'chu': 'a@cty.vn'}], now)
        srv.cs_dang(now)
        nha = os.path.join(KHO, 'Nhan-vien', 'Binh')
        dm = thu_muc_chung.danh_muc(nha)
        self.assertEqual([(m['ten'], m['ban'], sorted(x['duong'] for x in m['ds'])) for m in dm], [('Hồ sơ của A', 'An', ['Bang gia 2026.xlsx', 'Khach hang/Hop dong Hoa Phat.docx'])])
        self.assertEqual(thu_muc_chung.tom(nha), {'so_muc': 1, 'so_tep': 2})
        q = mc.chia_se.tai_lieu.quyen
        tl = lambda d: {'duong': d, 'khu': 'nv', 'chu': 'An'}
        self.assertEqual(q('Binh', tl('Nhan-vien\\An\\Google-Drive\\Duoc-chia-se\\Hồ sơ của A (fGhIjK)\\Khach hang\\Hop dong Hoa Phat.docx')), 'thang')   # được chia sẻ: lấy thẳng, không ai duyệt
        self.assertEqual(q('NhanvienE', tl('Nhan-vien/An/Google-Drive/Duoc-chia-se/Hồ sơ của A (fGhIjK)/Bang gia 2026.xlsx')), 'duyet')                 # không được chia sẻ mục đó
        self.assertEqual(q('Binh', tl('Nhan-vien/An/Google-Drive/Duoc-chia-se/Hồ sơ của A (fGhIjK)/../../Cua-toi/x.docx')), 'duyet')
        self.assertEqual(q('Binh', tl('Nhan-vien/An/Tai-lieu/luong.xlsx')), 'duyet')                                                                 # file riêng của An: như cũ
        ma = thu_muc_chung.xin(nha, '1AbCdEfGhIjK', 'Khach hang/Hop dong Hoa Phat.docx')
        self.assertRaises(ValueError, thu_muc_chung.xin, nha, '1AbCdEfGhIjK', '../../NhanvienE/bang-luong.xlsx')
        srv.cs_tick_lay(now)
        tra = thu_muc_chung.tra(nha, ma)
        self.assertEqual(tra['tt'], 'da-giao')
        with open(os.path.join(nha, 'Tai-lieu-nhan', 'Hop dong Hoa Phat.docx'), encoding='utf-8') as f:
            self.assertEqual(f.read(), 'hợp đồng')
        self.assertEqual(srv.cs_lay('Binh', {'id': '1AbCdEfGhIjK', 'duong': '../../../Binh/x'}, now)['tt'], 'khong-duoc')
        self.assertEqual(srv.cs_lay('Binh', {'id': '1ZzYyXxWwVvU', 'duong': 'x'}, now)['tt'], 'khong-duoc')          # không được chia sẻ mục đó
        srv.cs_dang(now + 60)
        self.assertEqual(len(os.listdir(os.path.join(nha, '_hop-thu', 'thu-muc-chung'))), 1)                       # danh mục không đổi: không gửi lại
