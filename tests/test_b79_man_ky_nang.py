# -*- coding: utf-8 -*-
"""B79 trên màn Kỹ năng của Bàn Việc: thẻ "Trợ lý đề xuất" với Dùng thử, Sửa, Bỏ; kỹ năng đã dùng thử nằm ở nhóm Của tôi với nhãn
"Trợ lý đề xuất" và kết quả đo; tốt thì có nút Lưu lên thư viện công ty; công tắc gợi ý của riêng người dùng."""
from khung import *  # noqa: F401,F403

import test_giao_dien as gd
from test_ban_viec_moi import BOC

SKILL = '---\nname: soan-bao-gia\ndescription: Dùng khi soạn báo giá cho khách.\n---\n\n## Các bước\n1. Lấy bảng giá mới nhất.\n'
DE_XUAT = {'ma': 'a1b2c3', 'ten': 'soan-bao-gia', 'viec': 'Soạn báo giá', 'n': 3, 'mo_ta': 'Dùng khi soạn báo giá cho khách.', 'tt': 'moi', 'hq': None,
           'chu': SKILL, 'da_dung': False}
TOI = {'ma': 'toi/soan-bao-gia', 'ten': 'soan-bao-gia', 'mo_ta': '', 'nguon': 'toi', 'bat': True, 'ban': 1, 'dx': None, 'tro_ly': True,
       'hq': {'du': True, 'tot': True, 'giam': 40, 'truoc': 5, 'sai_truoc': 2, 'sau': 4, 'sai_sau': 1}}
# lệnh gửi tới /api/ky-nang: ghi lại, trả ok
GIA = ("window.__gui=[];(function(){var F=window.fetch;window.fetch=function(u,o){if(String(u).indexOf('/api/ky-nang')<0)return F.apply(this,arguments);"
       "window.__gui.push(JSON.parse(String((o||{}).body||'{}')));return Promise.resolve(new Response('{\"ok\":true}',{status:200,headers:{'Content-Type':'application/json'}}))}})()")
NUT = "JSON.stringify([].map.call(document.querySelectorAll('#kn-noi button'),function(b){return b.textContent+':'+(b.dataset.lenh||b.dataset.lam)+':'+(b.dataset.ma||'')}))"


@unittest.skipIf(os.environ.get('KIEM_GIAO_DIEN') == '0', 'KIEM_GIAO_DIEN=0')
@unittest.skipUnless(gd.TRINH_DUYET, 'không có Chrome, Chromium hay Edge trên máy này')
class ManKyNangTroLy(unittest.TestCase):
    def cho(self, js, han=10):
        het = time.time() + han
        while not self.td.tinh('!!(' + js + ')'):
            if time.time() > het:
                self.fail('chờ quá %d giây: %s' % (han, js))
            time.sleep(0.05)

    def mo(self, ky_nang):
        url = ban_viec_thu(self, 'du-man')
        td = self.td = TrinhDuyet('thuong', '1366x768')
        self.addCleanup(td.dong)
        td.den(url)
        td.tinh("localStorage.setItem('bv-hd','1');localStorage.removeItem('hm-hieu-ung')")
        td.tai_lai()
        self.cho("document.querySelector('#bd-sao .bd-nut')")
        td.tinh(BOC)
        td.tinh(GIA)
        td.tinh('window.__them=%s;HM.api.hoiNgay().then(function(){return 1})' % json.dumps({'ky_nang': ky_nang}, ensure_ascii=False))
        td.tinh("location.hash='#/man/ky-nang'")
        self.cho("document.getElementById('kn-noi')&&document.querySelectorAll('#kn-noi .bd-pb').length")
        return td

    def test_the_de_xuat_dung_thu_sua_bo(self):
        td = self.mo({'tong': 2, 'kho': [], 'luat': [], 'dang': [], 'tu_tao': [DE_XUAT], 'tu_tao_tat': False})
        self.cho("document.getElementById('kn-dx')")
        chu = td.tinh("document.getElementById('kn-dx').innerText")
        self.assertIn('Trợ lý thấy bạn hay làm Soạn báo giá (3 lần). Thử kỹ năng soan-bao-gia?', chu)
        self.assertIn('Chỉ bạn thấy', chu)
        self.assertEqual(json.loads(td.tinh(NUT)), ['Dùng thử:tro-ly-dung:a1b2c3', 'Sửa:sua:a1b2c3', 'Bỏ:tro-ly-bo:a1b2c3', 'Tắt gợi ý:tro-ly-tat:'])
        td.tinh("document.querySelector('#kn-dx [data-lam=sua]').click()")
        self.cho("document.getElementById('kn-sua-o')")
        self.assertEqual(td.tinh("document.getElementById('kn-sua-o').value"), SKILL)
        td.tinh("var o=document.getElementById('kn-sua-o');o.value=o.value+'2. Ghi đơn vị tính.\\n';document.querySelector('[data-lam=luu-sua]').click()")
        self.cho("window.__gui.length===1")
        self.assertEqual(json.loads(td.tinh("JSON.stringify(window.__gui)")), [{'lenh': 'tro-ly-dung', 'ma': 'a1b2c3', 'chu': SKILL + '2. Ghi đơn vị tính.\n'}])
        td.tinh("document.querySelector('[data-lenh=tro-ly-bo]').click()")
        self.cho("window.__gui.length===2")
        self.assertEqual(json.loads(td.tinh("JSON.stringify(window.__gui[1])")), {'lenh': 'tro-ly-bo', 'ma': 'a1b2c3'})
        self.assertEqual(td.tinh("document.querySelectorAll('#kn-noi b').length"), 0)
        self.assertEqual(td.loi, [], td.loi)

    def test_da_dung_thu_co_ket_qua_do_va_nut_luu(self):
        td = self.mo({'tong': 2, 'kho': [], 'luat': [], 'dang': [TOI], 'tu_tao': [dict(DE_XUAT, tt='dung-thu', da_dung=True)], 'tu_tao_tat': True})
        self.cho("document.querySelector('#kn-noi [data-ct]')")                  # B78 làm gọn: mỗi kỹ năng một dòng, chi tiết gập sẵn
        self.assertFalse(td.tinh("!!document.getElementById('kn-dx')"))          # đã dùng thử: thẻ đề xuất thôi hiện
        chu = td.tinh("document.getElementById('kn-noi').textContent")
        for x in ('Trợ lý đề xuất', 'Ít bị sửa hơn 40% so với trước khi dùng.', 'Đang tắt gợi ý kỹ năng'):
            self.assertIn(x, chu)
        self.assertEqual(json.loads(td.tinh(NUT)), ['Tắt:tat:toi/soan-bao-gia', 'Lưu lên thư viện công ty:de-xuat:toi/soan-bao-gia', 'Xoá:xoa:toi/soan-bao-gia',
                                                    'Bật lại gợi ý:tro-ly-bat:'])
        # chưa đo xong: không có nút lưu, ghi đang đo
        td.tinh('window.__them=%s;HM.api.hoiNgay().then(function(){return 1})' % json.dumps(
            {'ky_nang': {'tong': 2, 'kho': [], 'luat': [], 'dang': [dict(TOI, hq=None)], 'tu_tao': [], 'tu_tao_tat': False}}, ensure_ascii=False))
        self.cho("document.getElementById('kn-noi').textContent.indexOf('Đang đo.')>=0")
        self.assertEqual(json.loads(td.tinh(NUT)), ['Tắt:tat:toi/soan-bao-gia', 'Xoá:xoa:toi/soan-bao-gia', 'Tắt gợi ý:tro-ly-tat:'])
        self.assertEqual(td.loi, [], td.loi)


if __name__ == '__main__':
    unittest.main()
