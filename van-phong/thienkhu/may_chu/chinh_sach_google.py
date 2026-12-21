# -*- coding: utf-8 -*-
"""B181: mỗi ngày GIO_CS máy chủ đọc nguồn chính thức của Google về tìm kiếm và Maps (địa chỉ cố định trong thienkhu/chinh_sach.NGUON, chỉ GET).
Có mục mới thì tóm 3-5 dòng tiếng Việt bằng một lượt Claude không công cụ (tro_ly.dau_nao_nghi, doc_kho=False), báo bàn nhận cảnh báo SEO
(hộp thư canh-bao-seo và kênh thông báo, như B146), thêm mục vào phần luật SEO máy tự cập nhật (Nhat-ky/luat-seo-tu-dong.md, chỉ nối thêm).
Sổ Nhat-ky/chinh-sach-google.json giữ mã băm mục đã thấy để không báo trùng, và core update đang theo dõi 2 tuần.
luat_seo(): luật SEO chung (docs/LUAT-SEO.md và phần máy tự thêm) đặt đầu lời dặn của lượt SEO ngày, lượt Maps (B146)."""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402
from thienkhu import chinh_sach as cs  # noqa: E402

GIO_CS, NHIP_CS = 6, 600
TOI_DA = 4 * 1024 * 1024        # trang trợ giúp Google chừng 1,7 MB; quá mức này thì bỏ (cắt giữa chừng làm mã băm sai)
TEP_CS = os.path.join(LOG_DIR, 'chinh-sach-google.json')
TEP_LUAT_MOI = os.path.join(LOG_DIR, 'luat-seo-tu-dong.md')
TEP_LUAT = os.path.join(os.path.dirname(HERE), 'docs', 'LUAT-SEO.md')
TAC_NHAN = {'User-Agent': 'Mozilla/5.0 (compatible; may-chu-noi-bo)'}


def lay(url):
    """GET một địa chỉ trong NGUON. Lỗi mạng, mã khác 200 hay quá TOI_DA thì ném lỗi."""
    if url not in cs.URL.values():
        raise ValueError('địa chỉ ngoài danh sách nguồn')
    with urllib.request.urlopen(urllib.request.Request(url, headers=TAC_NHAN), timeout=30) as r:
        b = r.read(TOI_DA + 1)
        if r.status != 200 or len(b) > TOI_DA:
            raise ValueError('nguồn trả mã %s, %d byte' % (r.status, len(b)))
    return b.decode('utf-8', 'replace')


def doc_nguon(lay_=lay):
    """{mã nguồn: mục} của các nguồn đọc được, {mã nguồn: lỗi} của nguồn hỏng (lỗi ghi server.log qua logerr)."""
    doc, loi = {}, {}
    for ma, _, kieu, url in cs.NGUON:
        try:
            t = lay_(url)
            doc[ma] = cs.doc_rss(t) if kieu == 'rss' else cs.doc_su_co(t) if kieu == 'json' else cs.doc_trang(t)
        except Exception as e:
            logerr()
            loi[ma] = type(e).__name__
    return doc, loi


def _nghi(loi):
    return mc.tro_ly.dau_nao_nghi(loi, doc_kho=False, het_gio=180, viec='chinh-sach-google')


def _bao(chu):
    return mc.phong._bao_maps(chu, 'chinh-sach-google', 'Chính sách Google')


def luot(now, lay_=lay, nghi=_nghi, bao=_bao, tep=TEP_CS, tep_luat=TEP_LUAT_MOI):
    """Một lượt. Trả các mục mới (cho kiểm thử)."""
    doc, loi = doc_nguon(lay_)
    so = gat.doc_json(tep, mac_dinh={})[0]
    so = so if isinstance(so, dict) else {}
    so, moi = cs.xet(so, doc, now)
    for i, m in enumerate(moi):
        tom, ly = cs.kiem_tom(nghi(cs.loi_tom(m))[0]) if i < cs.TOI_DA_TOM else ('', 'quá số mục tóm một lượt')
        m['tom'] = tom
        if ly:
            m['loi_tom'] = ly
    so['theo_doi'] = cs.theo_doi(so.get('theo_doi'), moi, now)
    so['muc'] = ([{k: m.get(k) for k in ('nguon', 'tieu', 'link', 'ngay', 'tom', 'core')} for m in moi] + list(so.get('muc') or []))[:cs.GIU_MUC]
    so['loi'] = loi
    if doc:             # mọi nguồn lỗi (mất mạng): chưa tính là đã chạy, vòng thử lại sau NHIP_CS
        so['luc'] = int(now)
    gat.ghi_json(tep, so, ma_hoa='utf-8', ensure_ascii=False)      # ghi sổ trước: nối luật hay báo hỏng cũng không báo lặp mỗi 10 phút
    if not moi:
        return moi
    try:
        os.makedirs(os.path.dirname(tep_luat), exist_ok=True)
        with open(tep_luat, 'a', encoding='utf-8', newline='\n') as f:     # chỉ nối thêm: không xoá, không sửa mục cũ
            if f.tell() == 0:
                f.write(cs.DAU_LUAT)
            f.write(''.join(cs.dong_luat(m, so['theo_doi'], now) for m in moi))
        da_bao = bool(bao(cs.tin(moi, so['theo_doi'], now)))
        emit('sys', 'Chính sách Google: %d mục mới, %s' % (len(moi), 'đã báo vào hộp thư bàn nhận cảnh báo SEO' if da_bao else 'chưa báo được'))
    except Exception:
        logerr()
    return moi


def _doc(p):
    try:
        with open(p, encoding='utf-8') as f:
            return f.read(200000)
    except OSError:
        return ''


def luat_seo(now=None):
    """Luật SEO chung đặt đầu lời dặn của lượt SEO: docs/LUAT-SEO.md, core update đang theo dõi, đuôi phần máy tự thêm. '' khi chưa có gì."""
    so = gat.doc_json(TEP_CS, mac_dinh={})[0]
    td = so.get('theo_doi') if isinstance(so, dict) else []
    return cs.ghep_luat(_doc(TEP_LUAT), _doc(TEP_LUAT_MOI), td, time.time() if now is None else now)


def den_gio(now, luc, gio=GIO_CS):
    t = time.localtime(now)
    moc = time.mktime((t.tm_year, t.tm_mon, t.tm_mday, gio, 0, 0, 0, 0, -1))
    return not luc or now >= moc > luc


def cs_loop():
    while True:
        try:
            so = gat.doc_json(TEP_CS, mac_dinh={})[0]
            if den_gio(time.time(), (so if isinstance(so, dict) else {}).get('luc')):
                luot(time.time())
        except Exception:
            logerr()
        time.sleep(NHIP_CS)
