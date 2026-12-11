# -*- coding: utf-8 -*-
"""B81: quay video hướng dẫn màn Kỹ năng từ màn Bàn Việc thật (không vẽ lại giao diện).

Dựng Bàn Việc của bản đang có trong repo bằng khung kiểm thử (tests/khung.py): máy chủ kỹ năng chạy trong tiến trình với kho tạm và dữ liệu mẫu,
hai bàn mẫu An (sếp) và NhanvienD (nhân viên) nói chuyện với máy chủ qua hộp thư như thật. Trình duyệt không giao diện mở trang thật, bấm thật bằng chuột
(DevTools Input.dispatchMouseEvent) và chụp từng khung. Sau khi chụp chỉ thêm hai thứ: dải chú thích dưới hình (hình gốc không bị che) và vòng sáng
chỗ bấm. Tiếng: tiếng bấm chuột đúng khung bấm, tiếng thả nhẹ khi thả thư mục; tự tổng hợp, không nhạc.

Chạy từ gốc repo: python cong-cu/video-ky-nang/quay.py --ra <thư mục> [--ffmpeg <ffmpeg.exe>]
Ra: <thư mục>/khung/*.png, tieng.wav, buoc.json (giây bắt đầu từng bước, giây từng tiếng), anh-*.png (4 ảnh màn thật, không thêm gì),
và huong-dan-ky-nang.mp4 khi có ffmpeg."""
import argparse
import base64
import io
import json
import math
import os
import random
import struct
import subprocess
import sys
import time
import wave
import zipfile

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(GOC, 'tests'))

from khung import *  # noqa: E402,F401,F403
import giao_dien  # noqa: E402
import luat_ky_nang as lkn  # noqa: E402
import test_b78_hop_thu_ky_nang as b78  # noqa: E402
from test_b81_kho_ky_nang import _NenB81, TV  # noqa: E402

FPS = int(os.environ.get('QUAY_FPS', '10'))      # QUAY_FPS=2 để thử nhanh kịch bản
W, H, DAI = 1280, 720, 64            # khung hình trang thật; dải chú thích thêm dưới hình
BUOC = ['Mở thẻ Thêm', 'Thả thư mục nhiều kỹ năng', 'Chỉ máy tôi hay Đưa vào kho', 'Tiến độ và kết quả', 'Thẻ Của tôi', 'Chọn rồi Đưa vào kho',
        'Mục giống bị bỏ qua', 'Sếp xem Hệ thống soạn', 'NhanvienD kéo từ kho', 'NhanvienD đề xuất', 'Sếp duyệt', 'Gỡ khỏi kho']

VIEC = {'bao-gia': 'Soạn báo giá %s theo mẫu công ty.', 'phieu-can': 'Đối chiếu phiếu cân %s với phiếu mua.', 'cong-no': 'Nhắc công nợ %s.',
        'hoa-don': 'Kiểm hoá đơn %s trước khi nhập.', 'kho-bai': 'Ghi sổ kho %s cuối ngày.'}
MAT = ['nhom', 'sat', 'dong', 'inox', 'giay']


LUU_Y = {'nhom': 'Nhôm lon, nhôm thanh, nhôm định hình tách riêng; trừ sơn và nhựa bám theo bảng.',
         'sat': 'Sắt vụn, sắt đặc, sắt tôn ghi riêng; gỉ sét nặng thì trừ khối lượng theo quy định.',
         'dong': 'Đồng cáp, đồng vàng, đồng đỏ khác giá; bóc vỏ dây trước khi cân lại.',
         'inox': 'Inox 304 và 201 thử nam châm trước; lẫn sắt thì tách mẻ.',
         'giay': 'Giấy carton, giấy vụn, giấy báo; ẩm ướt thì trừ phần trăm theo mắt thường.'}
BUOC_VIEC = {'bao-gia': 'Lấy giá hôm nay trong bảng giá. Nhân khối lượng ước tính. Ghi hạn báo giá ba ngày.',
             'phieu-can': 'So biển số xe, cân tổng, cân bì. Lệch quá năm ký thì báo người cân.',
             'cong-no': 'Liệt kê phiếu chưa trả. Soạn tin nhắc lịch sự, nêu số phiếu và hạn.',
             'hoa-don': 'So mã số thuế, đơn giá, thuế suất. Cộng lại từng dòng trước khi nhập.',
             'kho-bai': 'Cộng hàng nhập, trừ hàng xuất. Ghi tồn cuối ngày theo từng bãi.'}


def ky_that(ten, mo_ta, than=''):
    """Kỹ năng mẫu đọc được (dữ liệu mẫu, không phải kỹ năng thật của công ty). Mỗi mục một thân riêng để công ty không coi là trùng."""
    return {'SKILL.md': '---\nname: %s\ndescription: %s\n---\n\n# %s\n\n%s\n\n%s\n' % (ten, mo_ta, ten, mo_ta, than or mo_ta)}


class Quay(_NenB81):
    def runTest(self):
        pass

    def chuan_bi(self):
        mc.ky_nang_tt.ten_ban.return_value = ['An', 'Binh', 'NhanvienD']
        mc.sep_day._cac_ban.return_value = ['An', 'Binh', 'NhanvienD']
        for t, mt in (('so-quy', 'Ghi sổ quỹ tiền mặt cuối ngày.'), ('bao-gia-thep', 'Soạn báo giá thép phế liệu theo mẫu công ty.'),
                      ('phieu-can-xe', 'Đối chiếu phiếu cân xe với phiếu mua.')):
            mc.ky_nang_tt.kenh('An', 'ky_nang_de_xuat', {'ten': t, 'tang': 'cong-ty', 'tep': ky_that(t, mt)})
        mc.ky_nang_tt.KY_NANG._he_thong(time.time())
        self.lan = lkn.LuatKyNang(self.nha('NhanvienD'), goc=os.path.join(self.tmp, 'NhanvienD-cong-ty'), kenh=b78.mat_mang)
        self.lan.them('nhac-cong-no-khach', ky_that('nhac-cong-no-khach', 'Soạn tin nhắc khách trả nợ đúng hạn.'), gui=False)
        self.lan.so['toi']['nhac-cong-no-khach'].pop('nen_gui', None)          # kỹ năng NhanvienD chưa gửi: thẻ Của tôi có nút Đề xuất cho công ty
        self.lan._luu()
        self.vong()
        b = io.BytesIO()
        with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as z:
            for k, v in sorted(VIEC.items()):
                for m in MAT:
                    t = '%s-%s' % (k, m)
                    for p, c in ky_that(t, v % m, BUOC_VIEC[k] + '\n\n' + LUU_Y[m]).items():
                        z.writestr('ky-nang-cua-sep/%s/%s' % (t, p), c)
            for p, c in ky_that('so-quy-tien-mat', 'Ghi sổ quỹ tiền mặt cuối ngày.').items():       # gần như so-quy đã có trong kho
                z.writestr('ky-nang-cua-sep/so-quy-tien-mat/' + p, c)
        self.zip = base64.b64encode(b.getvalue()).decode()

    def vong(self, n=2):
        for _ in range(n):
            self.an.dong_bo()
            self.binh.dong_bo()
            if hasattr(self, 'lan'):
                self.lan.dong_bo()
            self.tick()

    # ---------- quay ----------
    def moi(self):
        self.vong()
        self.T("HM.api.hoiNgay().then(function(){return 1})")

    def mo(self, ban, ten):
        giao_dien.S['luat_ky_nang'], giao_dien.S['ten'] = ban, ten
        self.td.tai_lai()          # cùng địa chỉ: Page.navigate chỉ đổi # thì không có sự kiện tải trang, phải tải lại
        self.cho("!!document.getElementById('kn-t-kho')&&!!document.querySelector('#kn-duong').textContent", 'màn Kỹ năng chưa mở')
        self.T("(function(){var x=document.querySelector('dialog.bv-hd [value=bo]');x&&x.click();return 1})()")

    def cho(self, js, bao, giay=30):
        het = time.time() + giay
        while not self.T(js):
            if time.time() > het:
                self.anh('loi')
                print(self.T("(document.getElementById('kn-noi')||document.body).innerText").encode('ascii', 'backslashreplace').decode()[:3000], flush=True)
                raise AssertionError(bao)
            time.sleep(0.05)

    def chup(self):
        return base64.b64decode(self.td.gui('Page.captureScreenshot', format='png')['data'])

    def giu(self, giay, cho=None):
        """Chụp liên tục giay giây (theo khung FPS); cho: dừng sớm khi điều kiện JS đúng (sau ít nhất nửa giây)."""
        for i in range(max(1, int(round(giay * FPS)))):
            self.khung.append((self.chup(), self.loi))
            if cho and i >= FPS // 2 and self.T(cho):
                break

    def buoc(self, so, loi):
        self.moc.append({'buoc': so, 'ten': BUOC[so - 1], 'giay': round(len(self.khung) / FPS, 1)})
        print('buoc', so, len(self.khung), flush=True)
        self.loi = loi

    def bam(self, sel, tieng='bam'):
        """Cuộn tới, giữ một nhịp, rồi bấm chuột thật vào giữa phần tử. Vòng sáng và tiếng bắt đầu đúng khung bấm."""
        self.cho("!!document.querySelector(%s)" % json.dumps(sel), 'không thấy ' + sel)
        self.T("(function(){var x=document.querySelector(%s);x.scrollIntoView({block:'center'});return 1})()" % json.dumps(sel))
        time.sleep(0.15)
        r = json.loads(self.T("JSON.stringify((function(){var b=document.querySelector(%s).getBoundingClientRect();return [b.left+b.width/2,b.top+b.height/2]})())"
                              % json.dumps(sel)))
        self.giu(0.6)
        self.vong_sang.append((len(self.khung), r[0], r[1]))
        self.tieng.append((len(self.khung) / FPS, tieng))
        for k in ('mousePressed', 'mouseReleased'):
            self.td.gui('Input.dispatchMouseEvent', type=k, x=r[0], y=r[1], button='left', clickCount=1)

    def mo_nhom(self, sel):
        """Bấm mở một nhóm gập khi nó còn đóng (nhóm duy nhất thì đã tự mở)."""
        if self.T("(function(){var b=document.querySelector(%s);return !!b&&b.getAttribute('aria-expanded')==='false'})()" % json.dumps(sel)):
            self.bam(sel)
            self.giu(1.0)

    def anh(self, ten):
        with open(os.path.join(self.ra, 'anh-%s.png' % ten), 'wb') as f:
            f.write(self.chup())

    def quay(self, ra):
        self.ra, self.khung, self.vong_sang, self.tieng, self.moc, self.loi = ra, [], [], [], [], ''
        print('chuan bi', flush=True)
        self.chuan_bi()
        print('mo trang', flush=True)
        self.url = ban_viec_thu(self, 'du-man')
        self.td = TrinhDuyet('thuong', '1280x720')
        self.addCleanup(self.td.dong)
        self.T = T = self.td.tinh
        self.td.den(self.url + '#/man/ky-nang')
        T("localStorage.setItem('bv-hd','1');localStorage.setItem('bv-video-bo-file','xong');1")
        self.mo(self.an, 'An')
        # 1
        self.buoc(1, 'Sếp mở màn Kỹ năng, bấm thẻ Thêm.')
        self.giu(1.2)
        self.bam('#kn-t-them')
        self.giu(1.5)
        # 2
        self.buoc(2, 'Kéo thư mục có 26 kỹ năng, thả vào ô này.')
        T("document.getElementById('kn-tha').scrollIntoView({block:'center'});1")
        self.giu(0.8)
        T("(function(){var d=new DataTransfer();d.items.add(new File(['x'],'ky-nang-cua-sep'));var e=new DragEvent('dragenter',{bubbles:true,cancelable:true,dataTransfer:d});"
          "document.getElementById('kn-tha').dispatchEvent(e);return 1})()")
        self.giu(1.0)
        self.bam('#kn-tha > span', tieng='tha')
        T("(function(){document.getElementById('kn-tha').classList.remove('tren');var b=atob('%s'),u=new Uint8Array(b.length);for(var i=0;i<b.length;i++)u[i]=b.charCodeAt(i);"
          "var d=new DataTransfer();d.items.add(new File([u],'ky-nang-cua-sep.zip'));var o=document.getElementById('kn-o-zip');o.files=d.files;"
          "o.dispatchEvent(new Event('change',{bubbles:true}));return 1})()" % self.zip)
        # 3
        self.cho("!!document.querySelector('dialog.m-kn-hoi[open]')", 'chưa có hộp hỏi')
        self.buoc(3, 'Máy hỏi một lần: Chỉ máy tôi hay Đưa vào kho công ty.')
        self.giu(2.5)
        self.anh('1-hoi')
        self.bam('dialog.m-kn-hoi [value=rieng]')
        # 4
        self.buoc(4, 'Bàn Việc kiểm từng kỹ năng, rồi xếp kết quả theo nhóm.')
        self.giu(6, cho="!!document.querySelector('#kn-kq .m-kn-tong')")
        T("document.getElementById('kn-kq').scrollIntoView({block:'start'});1")
        self.giu(2.5)
        self.anh('2-ket-qua')
        # 5
        self.moi()
        self.buoc(5, 'Thẻ Của tôi: kỹ năng mới chỉ ở máy sếp, ghi Chỉ máy tôi.')
        self.bam('#kn-t-toi')
        self.cho("document.querySelectorAll('[data-chon-toi]').length>3", 'chưa có ô chọn')
        self.giu(2.5)
        # 6
        self.buoc(6, 'Đánh dấu vài kỹ năng, bấm Đưa các mục đã chọn vào kho.')
        for t in ('bao-gia-dong', 'bao-gia-nhom', 'so-quy-tien-mat'):
            self.bam('[data-chon-toi="toi/%s"]' % t)
            self.giu(0.4)
        self.giu(0.6)
        self.bam('[data-lam=dua-chon]')
        self.giu(1.5)
        # 7
        self.moi()
        self.moi()
        self.buoc(7, 'Kỹ năng giống từ 85% với kỹ năng đã có thì công ty bỏ qua.')
        self.giu(1.0)
        self.bam('#kn-noi [data-lam=loc][data-loc=trung]')
        self.giu(3.0)
        # 8
        self.buoc(8, 'Hệ thống soạn sẵn kỹ năng. Sếp xem rồi bấm Giữ.')
        self.bam('#kn-t-kho')
        self.giu(1.0)
        self.bam('#kn-noi [data-nhom="tv:he-thong"]')
        self.giu(1.5)
        self.anh('3-kho')
        self.bam('#kn-noi [data-lam=ht][data-hanh=giu]')
        self.giu(1.0)
        self.moi()
        self.giu(1.5)
        # 9
        self.vong()
        self.mo(self.lan, 'NhanvienD')
        self.buoc(9, 'Máy của NhanvienD: mở Kho kỹ năng công ty, bấm Kéo về.')
        self.giu(1.0)
        self.bam('#kn-t-kho')
        self.giu(1.0)
        self.bam('#kn-noi [data-nhom="tv:sep"]')
        self.giu(1.2)
        self.mo_nhom('#kn-noi [data-nhom="tv:bao-gia"]')
        self.bam('#kn-noi [data-lenh=cai][data-ma="%sbao-gia-thep"]' % TV)
        self.giu(1.0)
        self.moi()
        self.giu(2.0)
        self.anh('4-lan-keo')
        # 10
        self.buoc(10, 'NhanvienD có kỹ năng hay, bấm Đề xuất cho công ty.')
        self.bam('#kn-t-toi')
        self.giu(1.0)
        self.bam('#kn-noi details[data-ct] summary')
        self.giu(1.2)
        self.bam('#kn-noi [data-lenh=de-xuat]')
        self.giu(1.5)
        # 11
        self.vong()
        self.mo(self.an, 'An')
        self.buoc(11, 'Máy sếp: thẻ Chờ bạn duyệt. Sếp đọc rồi bấm Duyệt.')
        self.giu(1.5)
        self.bam('.m-kn-duyet [data-lam=quyet][data-lenh=duyet]')
        self.giu(2.0)
        # 12
        self.moi()
        self.buoc(12, 'Gỡ khỏi kho: bàn khác thôi thấy, máy đã kéo về vẫn giữ.')
        self.bam('#kn-t-kho')
        self.giu(0.8)
        self.bam('#kn-noi [data-nhom="tv:sep"]')
        self.giu(1.0)
        self.mo_nhom('#kn-noi [data-nhom="tv:"]')
        self.bam('#kn-noi [data-lenh=go-kho][data-ma="%sso-quy"]' % TV)
        self.cho("!!document.querySelector('dialog.bv-hop [value=co]')", 'chưa hỏi lại trước khi gỡ')
        self.giu(1.5)
        self.bam('dialog.bv-hop [value=co]')
        self.giu(1.0)
        self.moi()
        self.giu(2.5)
        return self.khung


# ---------- dựng hình và tiếng ----------
def ve_khung(ds, vong_sang, ra):
    from PIL import Image, ImageDraw, ImageFont
    chu = ImageFont.truetype(os.path.join(os.environ.get('WINDIR', 'C:/Windows'), 'Fonts', 'arial.ttf'), 26)
    os.makedirs(os.path.join(ra, 'khung'), exist_ok=True)
    for i, (png, loi) in enumerate(ds):
        goc = Image.open(io.BytesIO(png)).convert('RGB')
        im = Image.new('RGB', (W, H + DAI), (24, 28, 36))
        im.paste(goc if goc.size == (W, H) else goc.resize((W, H)), (0, 0))
        d = ImageDraw.Draw(im, 'RGBA')
        for f0, x, y in vong_sang:                       # vòng sáng chỗ bấm: 7 khung, nở ra và mờ dần
            k = i - f0
            if 0 <= k < 7:
                r, a = 16 + 4 * k, int(255 * (1 - k / 7))
                d.ellipse((x - r, y - r, x + r, y + r), outline=(255, 140, 0, a), width=5)
                if k < 3:
                    d.ellipse((x - 6, y - 6, x + 6, y + 6), fill=(255, 140, 0, 200))
        d.text((W // 2, H + DAI // 2), loi, font=chu, fill=(255, 255, 255), anchor='mm')
        im.save(os.path.join(ra, 'khung', '%05d.png' % i))


def tieng(ds, giay, tep, sr=44100):
    """Tiếng bấm: 40 ms, nhiễu tắt nhanh cộng âm 2,2 kHz. Tiếng thả: 50 ms, âm trầm 150 Hz trượt xuống, nhẹ hơn. Không nhạc."""
    n = int(giay * sr) + sr
    s = [0.0] * n
    rd = random.Random(81)
    for t, loai in ds:
        o = int(round(t * sr))
        for i in range(int((0.05 if loai == 'tha' else 0.04) * sr)):
            x = i / sr
            if loai == 'tha':
                v = 0.32 * math.sin(2 * math.pi * (150 - 600 * x) * x) * (1 - math.exp(-x / 0.004)) * math.exp(-x / 0.018)
            else:
                v = 0.30 * (rd.random() * 2 - 1) * math.exp(-x / 0.003) + 0.22 * math.sin(2 * math.pi * 2200 * x) * math.exp(-x / 0.008)
            if o + i < n:
                s[o + i] += v
    with wave.open(tep, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(b''.join(struct.pack('<h', int(max(-1, min(1, v)) * 32767)) for v in s))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ra', required=True)
    ap.add_argument('--ffmpeg', default='')
    a = ap.parse_args()
    os.makedirs(a.ra, exist_ok=True)
    q = Quay()
    q.setUp()
    try:
        ds = q.quay(a.ra)
    finally:
        q.doCleanups()
    giay = len(ds) / FPS
    ve_khung(ds, q.vong_sang, a.ra)
    tieng(q.tieng, giay, os.path.join(a.ra, 'tieng.wav'))
    with open(os.path.join(a.ra, 'buoc.json'), 'w', encoding='utf-8') as f:
        json.dump({'fps': FPS, 'giay': giay, 'buoc': q.moc, 'tieng': [{'giay': round(t, 3), 'loai': l} for t, l in q.tieng],
                   'vong_sang': [{'khung': k, 'x': round(x), 'y': round(y)} for k, x, y in q.vong_sang]}, f, ensure_ascii=False, indent=1)
    print('Da chup %d khung (%.1f giay), %d tieng.' % (len(ds), giay, len(q.tieng)))
    if a.ffmpeg:
        subprocess.check_call([a.ffmpeg, '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(a.ra, 'khung', '%05d.png'),
                               '-i', os.path.join(a.ra, 'tieng.wav'), '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'veryslow', '-crf', '26',
                               '-pix_fmt', 'yuv420p', '-r', str(FPS), '-c:a', 'aac', '-b:a', '64k', '-ac', '1', '-shortest', '-movflags', '+faststart',
                               os.path.join(a.ra, 'huong-dan-ky-nang.mp4')])
        print('Da ghi', os.path.join(a.ra, 'huong-dan-ky-nang.mp4'))


if __name__ == '__main__':
    main()
