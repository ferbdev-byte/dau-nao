# -*- coding: utf-8 -*-
"""Chụp các màn Kỹ năng thật của Bàn Việc làm hình nền cho video hướng dẫn kỹ năng (B81): python cong-cu/video-ky-nang/src/chup.py --ra <thư mục>

Cùng việc với cong-cu/video-bo-file/src/chup.mjs, nhưng màn Kỹ năng cần máy chủ kỹ năng thật và hai bàn nói chuyện với nhau (sếp duyệt kỹ năng
nhân viên gửi), nên dựng bằng khung kiểm thử Python (tests/khung.py): máy chủ chạy trong tiến trình với kho tạm, bàn mẫu "Mai" (nhân viên) và "An"
(sếp), tên không trùng nhân viên nào; kỹ năng mẫu, không dữ liệu thật. Mỗi màn ra <tên>.webp (cửa sổ 1280x720, điểm ảnh gấp đôi) và khung.json:
hộp bao các chỗ máy quay và con trỏ của video cần tới, theo sân 1920x1080 của phim. Chụp xong: node src/nap.mjs <artifact.mjs> <thư mục> (README)."""
import argparse
import base64
import io
import json
import os
import sys
import time
import zipfile

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(GOC, 'tests'))

from khung import *  # noqa: E402,F401,F403
import giao_dien  # noqa: E402
import luat_ky_nang as lkn  # noqa: E402
import test_b78_hop_thu_ky_nang as b78  # noqa: E402
from test_b81_kho_ky_nang import _NenB81, TV  # noqa: E402

RONG, CAO, TY = 1280, 720, 1920 / 1280


def ky(ten, mo_ta, than=''):
    """Kỹ năng mẫu đọc được; mỗi mục một thân riêng để công ty không coi là trùng."""
    return {'SKILL.md': '---\nname: %s\ndescription: %s\n---\n\n# %s\n\n%s\n\n%s\n' % (ten, mo_ta, ten, mo_ta, than or mo_ta)}


KHO = [('bao-gia-thep', 'Soạn báo giá thép phế liệu theo mẫu công ty.', 'Lấy giá hôm nay trong bảng giá. Ghi hạn báo giá ba ngày.'),
       ('bao-gia-dong', 'Soạn báo giá đồng phế liệu theo mẫu công ty.', 'Đồng cáp, đồng vàng, đồng đỏ khác giá. Bóc vỏ dây trước khi cân.'),
       ('phieu-can-xe', 'Đối chiếu phiếu cân xe với phiếu mua.', 'So biển số xe, cân tổng, cân bì. Lệch quá năm ký thì báo người cân.'),
       ('phieu-can-tap-chat', 'Trừ tạp chất trên phiếu cân theo bảng.', 'Trừ theo tỉ lệ của từng loại hàng, ghi rõ cách tính.'),
       ('so-quy', 'Ghi sổ quỹ tiền mặt cuối ngày.', 'Cộng thu, trừ chi, so với tiền đếm thực tế.'),
       ('cong-no-nhac-khach', 'Soạn tin nhắc khách trả nợ đúng hạn.', 'Liệt kê phiếu chưa trả, nêu số phiếu và hạn, lời lẽ lịch sự.'),
       ('cong-no-doi-chieu-thang', 'Lập bảng đối chiếu công nợ cuối tháng.', 'Số đầu kỳ, phát sinh, đã trả, còn lại theo từng khách.')]
MAI_CO = [('tom-tat-hop-dong', 'Tóm tắt hợp đồng mua bán trong năm dòng.', 'Ghi hai bên, hàng, giá, hạn giao, hạn trả tiền.'),
          ('ghi-chu-giao-hang', 'Ghi chú giao hàng cho tài xế.', 'Giờ giao, địa chỉ bãi, người nhận, số điện thoại bãi.')]
MAI_THA = [('kiem-hoa-don-nhom', 'Kiểm hoá đơn mua nhôm trước khi nhập.', 'So mã số thuế, đơn giá, thuế suất. Cộng lại từng dòng.'),
           ('ghi-so-kho-bai', 'Ghi sổ kho bãi cuối ngày.', 'Cộng hàng nhập, trừ hàng xuất, ghi tồn từng bãi.'),
           ('lich-xe-tuan', 'Lập lịch xe chở hàng trong tuần.', 'Mỗi xe một dòng: ngày, tuyến, tải trọng, tài xế.'),
           ('bao-cao-ngay', 'Soạn báo cáo ngắn cuối ngày.', 'Việc đã xong, việc trễ, số liệu chính, không quá nửa trang.')]
SEP_THA = [('gia-mua-sat-vun', 'Bảng giá mua sắt vụn theo ngày.', 'Sắt đặc, sắt vụn, sắt tôn ghi riêng.'),
           ('gia-mua-inox', 'Bảng giá mua inox theo loại.', 'Inox 304 và 201 thử nam châm trước.'),
           ('gia-mua-giay', 'Bảng giá mua giấy vụn.', 'Giấy ẩm thì trừ phần trăm.')]


def nen_zip(goc, muc, them=None):
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as z:
        for t, mt, than in muc:
            for p, c in ky(t, mt, than).items():
                z.writestr('%s/%s/%s' % (goc, t, p), c)
        for p, c in (them or {}).items():
            z.writestr('%s/%s' % (goc, p), c)
    return base64.b64encode(b.getvalue()).decode()


class Chup(_NenB81):
    def runTest(self):
        pass

    def vong(self, n=2):
        for _ in range(n):
            for b in (self.an, self.binh, getattr(self, 'mai', None)):
                if b:
                    b.dong_bo()
            self.tick()

    def chuan_bi(self):
        kt = mc.ky_nang_tt
        kt.ten_ban.return_value = ['An', 'Binh', 'Mai']
        mc.sep_day._cac_ban.return_value = ['An', 'Binh', 'Mai']
        for t, mt, than in KHO:
            kt.kenh('An', 'ky_nang_de_xuat', {'ten': t, 'tang': 'cong-ty', 'tep': ky(t, mt, than)})
        now = time.time()
        kt.KY_NANG._he_thong(now)
        ht = [x['khoa'] for x in kt.kkn.danh_muc_thu_vien(kt.KN_GOC, kt.kkn.tinh_trang(kt.KN_GOC), sep=True) if x.get('he_thong') == 'cho']
        for k in ht[:3]:                       # sếp đã giữ ba mục hệ thống soạn; các mục còn lại chờ sếp xem (cảnh của người duyệt)
            kt.KY_NANG.he_thong_quyet(k, 'giu', None, now, ai='Bàn An')
        goi = [{'khoa': TV + 'cong-no-nhac-khach', 'ly_do': 'Vì bạn làm công nợ.'}, {'khoa': TV + 'cong-no-doi-chieu-thang', 'ly_do': 'Vì bạn hay tìm "đối chiếu công nợ".'}]
        kt._goi_y = lambda ban, tt, keo, now: [x for x in goi if x['khoa'] not in keo] if ban == 'Mai' else []      # gợi ý mẫu cho bàn Mai
        self.mai = lkn.LuatKyNang(self.nha('Mai'), goc=os.path.join(self.tmp, 'Mai-cong-ty'), kenh=b78.mat_mang)
        for b in (self.an, self.mai):
            b.video(0, het=True)               # bàn mẫu đã xem video bắt buộc: ảnh là màn Kỹ năng đã mở khoá
        for t, mt, than in MAI_CO:
            self.mai.them(t, ky(t, mt, than))
        self.vong()
        self.zip_mai = nen_zip('ky-nang-cua-mai', MAI_THA + [('so-quy-tien-mat', 'Ghi sổ quỹ tiền mặt cuối ngày.', 'Cộng thu, trừ chi, so với tiền đếm thực tế.')],
                               {'ghi-chu-cu/ghi-chu.txt': 'Ghi chú cũ, không phải kỹ năng.\n',
                                'don-may-cu/SKILL.md': ky('don-may-cu', 'Dọn máy cuối tuần.', 'Xoá hết file trong thư mục Tải về.')['SKILL.md']})
        self.zip_sep = nen_zip('ky-nang-cua-sep', SEP_THA)

    # ---------- trang ----------
    def cho(self, js, bao, giay=30):
        het = time.time() + giay
        while not self.T(js):
            if time.time() > het:
                print(self.T("(document.getElementById('kn-noi')||document.body).innerText").encode('ascii', 'backslashreplace').decode()[:2000], flush=True)
                raise AssertionError(bao)
            time.sleep(0.05)

    def mo(self, ban, ten):
        giao_dien.S['luat_ky_nang'], giao_dien.S['ten'] = ban, ten
        self.td.tai_lai()
        self.cho("!!document.getElementById('kn-t-kho')&&!!document.querySelector('#kn-duong').textContent&&!document.querySelector('.m-kn-bat')", 'màn Kỹ năng chưa mở')
        self.T("(function(){var x=document.querySelector('dialog.bv-hd [value=bo]');x&&x.click();scrollTo(0,0);return 1})()")

    def moi(self):
        self.vong()
        self.T("HM.api.hoiNgay().then(function(){return 1})")
        time.sleep(0.4)

    def bam(self, sel):
        self.cho('!!document.querySelector(%s)' % json.dumps(sel), 'không thấy ' + sel)
        self.T('document.querySelector(%s).click();1' % json.dumps(sel))
        time.sleep(0.5)

    def mo_nhom(self, sel):
        if self.T("(function(){var b=document.querySelector(%s);return !!b&&b.getAttribute('aria-expanded')==='false'})()" % json.dumps(sel)):
            self.bam(sel)

    def cuon(self, sel, cach='start'):
        self.T("(function(){var x=document.querySelector(%s);x.scrollIntoView({block:'%s'});return 1})()" % (json.dumps(sel), cach))
        time.sleep(0.3)

    def chup(self, ten, do):
        """Ảnh màn và hộp bao (theo sân phim 1920x1080) của các bộ chọn trong do."""
        time.sleep(0.5)
        hop = json.loads(self.T("JSON.stringify(Object.fromEntries(Object.entries(%s).map(function(e){var n=document.querySelector(e[1]);"
                                "if(!n)return[e[0],null];var r=n.getBoundingClientRect();return[e[0],[r.left,r.top,r.width,r.height]]})))" % json.dumps(do)))
        thieu = [k for k, v in hop.items() if v is None]
        if thieu:
            raise AssertionError('%s: không thấy %s' % (ten, ', '.join(do[k] for k in thieu)))
        self.khung[ten] = {k: [round(v * TY) for v in r] for k, r in hop.items()}
        du = base64.b64decode(self.td.gui('Page.captureScreenshot', format='webp', quality=84)['data'])
        with open(os.path.join(self.ra, ten + '.webp'), 'wb') as f:
            f.write(du)
        print(ten + '.webp', len(du) // 1024, 'KB', flush=True)

    def tha_zip(self, b64, ten, cham=0, nhan='nhan'):
        """Bấm Chọn tệp .zip với hộp chọn của Windows giả (B86: tệp viết vào thư mục tạm, chon_ky_nang.HOP trả nó), rồi bấm nhan trong hộp
        của Bàn Việc (None: để hộp mở). cham: mỗi kỹ năng chờ thêm cham ms để chụp kịp thanh tiến độ (chỉ trong lượt chụp)."""
        if cham:
            self.T("(function(){var F=window.fetch;window.fetch=function(u){var a=arguments,s=this;if(String(u).indexOf('/api/ky-nang-them')<0)return F.apply(s,a);"
                   "return new Promise(function(r){setTimeout(r,%d)}).then(function(){return F.apply(s,a)})};return 1})()" % cham)
        p = os.path.join(self.tmp, ten)
        with open(p, 'wb') as f:
            f.write(base64.b64decode(b64))
        chon_ky_nang_gia(self, self.T, [p], nhan=nhan)

    def chay(self, ra):
        self.ra, self.khung = ra, {}
        self.chuan_bi()
        self.url = ban_viec_thu(self, 'du-man')
        self.td = TrinhDuyet('thuong', '%dx%d' % (RONG, CAO))
        self.addCleanup(self.td.dong)
        self.td.gui('Emulation.setDeviceMetricsOverride', width=RONG, height=CAO, deviceScaleFactor=2, mobile=False)
        self.T = T = self.td.tinh
        self.td.den(self.url + '#/man/ky-nang')
        T("localStorage.setItem('bv-hd','1');localStorage.setItem('bv-video-bo-file','xong');1")
        # --- Mai, nhân viên ---
        self.mo(self.mai, 'Mai')
        self.chup('man', {'duong': '#kn-duong', 'video': '#kn-video', 'the': '.m-kn-the', 'toi': '#kn-t-toi', 'kho': '#kn-t-kho', 'ct': '#kn-t-cong-ty',
                          'vai': '#kn-t-vai', 'them': '#kn-t-them', 'noi': '#kn-noi'})
        self.bam('#kn-t-them')
        self.cuon('#kn-tha', 'center')
        self.chup('them', {'khoi': '#kn-them', 'tha': '#kn-tha', 'muc': '[data-kieu=muc]', 'zip': '[data-kieu=zip]', 'them': '#kn-t-them'})
        self.tha_zip(self.zip_mai, 'ky-nang-cua-mai.zip', cham=900)
        self.cho("!!document.getElementById('kn-lo-tien')&&+document.getElementById('kn-lo-tien').value>=3", 'chưa thấy thanh tiến độ')
        self.cuon('#kn-tha', 'start')
        self.chup('tien', {'lo': '.m-kn-lo', 'tha': '#kn-tha'})
        self.cho("!!document.querySelector('#kn-kq .m-kn-tong')", 'chưa xong lần thả', 60)
        self.moi()
        self.moi()
        self.cuon('#kn-kq', 'start')
        self.chup('ket', {'kq': '#kn-kq', 'tong': '#kn-kq .m-kn-tong', 'len': '[data-nhom="kq:len"]'})
        self.mo_nhom('[data-nhom="kq:trung"]')
        self.mo_nhom('[data-nhom="kq:bo"]')
        self.cuon('[data-nhom="kq:chan"]', 'start')
        self.chup('loi', {'chan': '[data-nhom="kq:chan"]', 'trung': '[data-nhom="kq:trung"]', 'bo': '[data-nhom="kq:bo"]', 'kq': '#kn-kq'})
        T("scrollTo(0,0);1")
        self.bam('#kn-t-toi')
        self.chup('toi', {'noi': '#kn-noi', 'toi': '#kn-t-toi'})
        self.bam('#kn-t-kho')
        self.chup('kho', {'noi': '#kn-noi', 'goi': '[data-nhom="tv:goi-y"]', 'ht': '[data-nhom="tv:he-thong"]', 'sep': '[data-nhom="tv:sep"]', 'kho': '#kn-t-kho'})
        self.mo_nhom('[data-nhom="tv:goi-y"]')
        keo = '#kn-noi [data-lenh=cai][data-ma="%scong-no-nhac-khach"]' % TV
        self.chup('kho-goi', {'goi': '[data-nhom="tv:goi-y"]', 'keo': keo, 'dong': '#kn-noi li:has(%s)' % keo[8:]})
        self.bam(keo)
        self.moi()
        self.bam('#kn-t-cong-ty')
        self.chup('cong-ty', {'noi': '#kn-noi', 'ct': '#kn-t-cong-ty', 'tv': '[data-nhom="ct:thu-vien"]'})
        # --- An, sếp ---
        self.vong()
        self.mo(self.an, 'An')
        self.cho("!!document.querySelector('.m-kn-duyet [data-lam=quyet]')", 'sếp chưa thấy kỹ năng chờ duyệt')
        self.cuon('.m-kn-duyet', 'start')
        self.chup('duyet', {'the': '.m-kn-duyet', 'duyet': '.m-kn-duyet [data-lam=quyet][data-lenh=duyet]', 'khong': '.m-kn-duyet [data-lam=quyet][data-lenh=khong-duyet]'})
        T("scrollTo(0,0);1")
        self.bam('#kn-t-them')
        self.tha_zip(self.zip_sep, 'ky-nang-cua-sep.zip', nhan=None)
        self.cho("!!document.querySelector('dialog.m-kn-hoi[open]')", 'chưa có hộp hỏi')
        time.sleep(0.4)                                   # hộp hiện hẳn rồi mới chụp
        self.chup('hoi', {'hop': 'dialog.m-kn-hoi', 'rieng': 'dialog.m-kn-hoi label:has([value=rieng])', 'kho': 'dialog.m-kn-hoi label:has([value=kho])',
                          'nhan': 'dialog.m-kn-hoi [value=nhan]'})
        self.bam('dialog.m-kn-hoi [value=nhan]')      # B86: Chỉ máy tôi chọn sẵn, bấm Nhận
        self.cho("!!document.querySelector('#kn-kq .m-kn-tong')", 'chưa xong lần thả của sếp', 60)
        self.moi()
        T("scrollTo(0,0);1")
        self.bam('#kn-t-toi')
        self.cho("document.querySelectorAll('[data-chon-toi]').length>=3", 'chưa có ô chọn')
        for t in ('gia-mua-inox', 'gia-mua-sat-vun'):
            self.bam('[data-chon-toi="toi/%s"]' % t)
        self.cuon('[data-lam=dua-chon]', 'center')
        self.chup('sep-toi', {'dua': '[data-lam=dua-chon]', 'o1': '[data-chon-toi="toi/gia-mua-inox"]', 'o2': '[data-chon-toi="toi/gia-mua-sat-vun"]',
                              'cot3': 'tr:has([data-chon-toi="toi/gia-mua-giay"]) td:nth-of-type(3)'})
        T("scrollTo(0,0);1")
        self.bam('#kn-t-kho')
        self.mo_nhom('[data-nhom="tv:he-thong"]')
        self.cuon('[data-nhom="tv:he-thong"]', 'start')
        self.chup('sep-ht', {'nhom': '[data-nhom="tv:he-thong"]', 'giu': '#kn-noi [data-lam=ht][data-hanh=giu]', 'sua': '#kn-noi [data-lam=ht][data-hanh=sua]',
                             'bo': '#kn-noi [data-lam=ht][data-hanh=bo]', 'xem': '#kn-noi li:has([data-hanh=giu]) details summary'})
        self.bam('[data-nhom="tv:he-thong"]')          # gập lại cho thấy nhóm Sếp đưa lên
        self.mo_nhom('[data-nhom="tv:sep"]')
        self.mo_nhom('[data-nhom="tv:bao-gia"]')
        self.cuon('[data-nhom="tv:sep"]', 'start')
        go = '#kn-noi [data-lenh=go-kho][data-ma="%sbao-gia-dong"]' % TV
        self.chup('sep-go', {'nhom': '[data-nhom="tv:sep"]', 'con': '[data-nhom="tv:bao-gia"]', 'go': go})
        self.bam(go)
        self.cho("!!document.querySelector('dialog.bv-hop [value=co]')", 'chưa hỏi lại trước khi gỡ')
        self.chup('sep-go-hoi', {'hop': 'dialog.bv-hop[open]', 'co': 'dialog.bv-hop [value=co]'})
        with open(os.path.join(ra, 'khung.json'), 'w', encoding='utf-8') as f:
            json.dump(self.khung, f, separators=(',', ':'))
        print('Đã ghi khung.json', flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ra', required=True)
    a = ap.parse_args()
    os.makedirs(a.ra, exist_ok=True)
    c = Chup()
    c.setUp()
    try:
        c.chay(os.path.abspath(a.ra))
    finally:
        c.doCleanups()


if __name__ == '__main__':
    main()
