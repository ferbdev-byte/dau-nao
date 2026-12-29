# -*- coding: utf-8 -*-
"""Đóng Bàn Việc thành một file BanViec.exe cho máy nhân viên: python tram\\dong_goi.py

Cần PyInstaller trên máy dựng (python -m pip install --user pyinstaller). Kết quả nằm ở app\\build\\BanViec.exe, ngoài git.
"""
import os
import subprocess
import sys

GOC = os.path.dirname(os.path.abspath(__file__))
RA = os.path.join(GOC, '..', 'app', 'build')
TAM = os.path.join(RA, 'tram-dung')
VP = os.path.abspath(os.path.join(GOC, '..', 'van-phong'))   # trang Bàn Việc (ban-viec.html), thư viện 3D và biểu tượng đi cùng BanViec.exe
ICO = os.path.join(VP, 'vendor', 'ban-viec.ico')             # biểu tượng (B24 FR-042, hình mới B54), dựng bằng cong-cu/bieu-tuong.py

# python tram\dong_goi.py --tep-cai <thư mục hàng>: dựng app\build\Cai-Ban-Viec.exe, mọi tệp trong thư mục hàng vào goi/ của exe.
# Thoát ngay sau lệnh dựng: chế độ này không bao giờ đặt gì vào thư mục Chung. --noupx: hai exe trong hàng phải giữ nguyên byte để đọc lại khớp.
if '--tep-cai' in sys.argv:
    hang = os.path.abspath(sys.argv[sys.argv.index('--tep-cai') + 1])
    sys.exit(subprocess.call([sys.executable, '-m', 'PyInstaller', '--onefile', '--windowed', '--clean', '--noconfirm', '--noupx', '--name', 'Cai-Ban-Viec', '--icon', ICO,
                              '--add-data', hang + os.pathsep + 'goi', '--distpath', RA, '--workpath', os.path.join(RA, 'tep-cai-dung'),
                              '--specpath', os.path.join(RA, 'tep-cai-dung'), '--paths', GOC, os.path.join(GOC, 'cai_mot_tep.py')]))


def _may_chu_txt():
    """B264: ghi app\\build\\may-chu.txt mang mã Syncthing của máy chủ (máy dựng là máy chủ), để Bàn Việc trên máy mới gọi máy chủ từ xa.
    Mã nằm ngoài git (repo công khai). Không hỏi được Syncthing máy chủ thì không có tệp: bản dựng không nối từ xa được, in lời báo."""
    import json
    import re
    import ssl
    import urllib.request
    sys.path.insert(0, VP)
    from thienkhu import syncthing_tai_cho as stc
    p = os.path.join(RA, 'may-chu.txt')
    try:
        goc, khoa = stc.dia_chi()
        q = urllib.request.Request(goc + '/rest/system/status', headers={'X-API-Key': khoa})
        with urllib.request.urlopen(q, timeout=8, context=ssl._create_unverified_context() if goc.startswith('https') else None) as r:
            ma = json.loads(r.read().decode('utf-8')).get('myID') or ''
        if not re.fullmatch(r'[A-Z2-7]{7}(?:-[A-Z2-7]{7}){7}', ma):
            raise ValueError('mã Syncthing máy chủ lạ')
        os.makedirs(RA, exist_ok=True)
        with open(p, 'w', encoding='utf-8') as f:
            f.write(ma + '\n')
        return p
    except Exception as e:
        print('CANH BAO: khong hoi duoc ma Syncthing may chu (%s): ban dung nay khong noi tu xa duoc (B264).' % type(e).__name__)
        try:
            os.remove(p)
        except OSError:
            pass
        return ''


MAY_CHU = _may_chu_txt()
ma = subprocess.call([sys.executable, '-m', 'PyInstaller', '--onefile', '--windowed', '--clean', '--noconfirm', '--name', 'BanViec', '--icon', ICO,
                          *(['--add-data', MAY_CHU + os.pathsep + '.'] if MAY_CHU else []),    # B264: mã Syncthing máy chủ, ngoài git
                          '--add-data', os.path.join(VP, 'ban-viec.html') + os.pathsep + 'web',     # trang Bàn Việc, giao diện duy nhất (B24)
                          '--add-data', os.path.join(VP, 'vendor', 'an-giang.json') + os.pathsep + 'web/vendor',   # danh sách và bản đồ 105 xã An Giang
                          '--add-data', os.path.join(VP, 'vendor', 'huong-dan-ky-nang.mp4') + os.pathsep + 'web/vendor',   # B81: video hướng dẫn màn Kỹ năng
                          *[x for t in ('ban-viec.ico', 'khay-lam.ico', 'khay-mat.ico', 'khay-moi.ico')       # biểu tượng khay theo trạng thái (B54, tram/khay.py)
                            for x in ('--add-data', os.path.join(VP, 'vendor', t) + os.pathsep + 'web/vendor')],
                          '--distpath', RA, '--workpath', TAM, '--specpath', TAM, '--paths', GOC, os.path.join(GOC, 'khoi_dong.py')])

# Đặt bản vừa dựng vào Chung\Claude\tram: Syncthing đưa về mọi máy nhân viên, Bàn Việc ở đó tự thay mình.
CHUNG = os.environ.get('TRAM_CHUNG', r'C:\Kho\Chung\Claude')
if ma == 0 and os.path.isdir(CHUNG):
    import hashlib, time
    exe = os.path.join(RA, 'BanViec.exe')
    d = os.path.join(CHUNG, 'tram')
    os.makedirs(d, exist_ok=True)
    bam = hashlib.sha256(open(exe, 'rb').read()).hexdigest()
    try:
        os.remove(os.path.join(d, 'phien-ban.json'))   # gỡ phiếu cũ trước, để không máy nào nhận nhầm một file exe mới về dở
    except OSError:
        pass
    sys.path.insert(0, GOC)
    import ghi_an_toan as gat
    gat.chep(exe, os.path.join(d, 'Tram.exe'))             # trong thư mục cập nhật vẫn là tên cũ: máy cài từ trước khi đổi tên tìm đúng tên này
    import tram                                            # số bản ghi kèm, để máy chủ biết bàn nào còn chạy bản cũ và Bàn Việc không bao giờ tự lùi bản
    gat.ghi_json(os.path.join(d, 'phien-ban.json'), {'sha256': bam, 'size': os.path.getsize(exe), 'luc': time.time(), 'phien_ban': tram.PHIEN_BAN, 'toi_thieu': tram.PHIEN_BAN, 'thay_doi': tram.thay_doi_gan()},
                 ma_hoa='utf-8', ensure_ascii=False)
    print('Đã đặt bản mới vào %s (mã băm %s). Bàn Việc trên các máy sẽ tự cập nhật.' % (d, bam[:12]))
sys.exit(ma)
