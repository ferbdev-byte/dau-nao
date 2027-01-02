# -*- coding: utf-8 -*-
"""May chu truc tiep cua trung tam. Ten hien thi lay tu cau hinh (ten cu: Dau Nao, Thien Khu).

Doc trang thai that cua may host (thu muc kho, Syncthing, Claude CLI) va phat cho
trang 3D o http://127.0.0.1:8765. Chi nghe tren 127.0.0.1, khong mo ra mang.
Chi doc ten, kich thuoc va thoi gian cua file, khong doc noi dung.
Viec that qua /api/act: mo thu muc trong kho, lap bao cao, quet lai dong bo, giao viec cho model qua
Agent Orchestrator. Tu lap bao cao moi sang 7h35. canh-gac.pyw giu cho may chu nay song 24/24.

File này chỉ lắp ráp: nạp các phần của máy chủ trong thienkhu/may_chu (thứ tự ở thienkhu/may_chu/__init__.py), rồi chạy các vòng lặp và trang.
"""
import time
T0 = time.monotonic()   # lúc tiến trình bắt đầu chạy mã: đo thời gian từ đây tới lúc phục vụ trang (giay_san_sang)

import faulthandler  # noqa: E402
import importlib  # noqa: E402
import os  # noqa: E402
import sys  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from thienkhu import may_chu as mc, vong  # noqa: E402

for _p in mc.PHAN:      # đúng thứ tự: phần sau dùng tên của phần trước ngay lúc nạp
    importlib.import_module('thienkhu.may_chu.' + _p)


def __getattr__(ten):
    """server.X vẫn đọc được như khi mọi thứ còn nằm trong file này: lấy X ở phần đang giữ nó (kiểm thử và công cụ cũ dùng lối đọc này)."""
    for p in mc.PHAN:
        m = sys.modules['thienkhu.may_chu.' + p]
        if ten in vars(m):
            return vars(m)[ten]
    raise AttributeError(ten)


if __name__ == '__main__':
    try:
        srv = mc.web.S(('127.0.0.1', mc.nen.PORT), mc.web.H)
    except OSError:
        sys.exit(0)  # da co ban khac dang chay
    mc.phuc_hoi.bat_dau(T0)   # ngay sau khi giữ cổng: đặt chỗ tệp tạm (.dang-ghi), ghi dấu chạy; trước mọi bước nạp
    vong.dat_log(os.path.join(mc.nen.HERE, 'server.log'))
    try:      # B91: pythonw không có stderr; máy chủ chết cứng (lỗi C, hết bộ nhớ) thì dấu vết vào server.log.sap (git bỏ qua server.log.*)
        faulthandler.enable(open(os.path.join(mc.nen.HERE, 'server.log.sap'), 'a'))
    except OSError:
        pass
    nap = mc.phuc_hoi.nap_buoc   # mỗi bước nạp lỗi thì ghi lại và máy chủ vẫn lên
    nap('khoi_dong', mc.phuc_hoi.khoi_dong)   # dọn tệp tạm, lấy lại sổ hỏng: xong trước mọi bước nạp
    nap('tph_nap', mc.phat_hanh.nap)          # sổ tự phát hành đọc lại qua doc_json sau bước phục hồi
    nap('tbv_tick', mc.tai_ban_viec.tbv_tick)    # link tải Bàn Việc cho máy mới (qua kênh bàn, B51)
    nap('sl_nap', mc.sao_luu.sl_nap)          # sổ sao lưu: đọc sau bước phục hồi, không đọc lúc nạp mô-đun
    nap('restore_events', mc.nen.restore_events)
    nap('nen_su_kien_cu', mc.nen.nen_su_kien_cu)   # B274: nhật ký sự kiện cũ hơn hai tháng nén thành .gz, bản thô chỉ bỏ khi giải ra khớp
    nap('kh_nap', mc.ke_hoach.kh_nap)
    nap('tl_nap', mc.tai_lieu.tl_nap)
    nap('ll_nap', mc.lay_lai.ll_nap)
    nap('gd_nap', mc.lay_lai.gd_nap)
    nap('cs_nap', mc.chia_se.cs_nap)
    nap('ag_nap', mc.an_giang.ag_nap)
    nap('ai_nap', mc.tro_ly.ai_nap)
    nap('ch_nap', mc.suc_khoe.ch_nap)         # B85: sổ Claude của máy chủ (hỏng liền, % gói)
    nap('lich_nap', mc.lich.lich_nap)
    nap('ql_nap', mc.quan_ly.ql_nap)
    nap('cp_nap', mc.duyet.cp_nap)            # B35: đợt sửa xoá hàng loạt đã báo khẩn, để khởi động lại không báo lại
    vong.chay('nhip', mc.phuc_hoi.nhip_loop)
    vong.chay('stignore', mc.stignore.stignore_loop)   # B49: Syncthing chỉ chở tin nhắn; đặt bộ lọc trước các vòng khác
    vong.chay('host_tom_tat', mc.host_tom_tat.host_loop)   # B265a-3: bản tóm tắt về Host cho trợ lý Zalo, làm mới mỗi 5 phút
    vong.chay('giu_render', mc.giu_render.gr_loop)   # B274: GET /health tới API kế toán mỗi 10 phút để Render gói miễn phí không ngủ; lỗi 6 lượt liền thì tự tắt
    first = {}
    try:
        first = mc.quet.walk()
        mc.quet.stats(first)
        mc.nen.last_cur.update(first)
    except Exception:
        mc.nen.logerr()
    vong.chay('scan', mc.quet.scan_loop, first)
    vong.chay('brain', mc.tro_ly.brain_loop)
    vong.chay('models', mc.ao.models_loop)
    vong.chay('auto', mc.bao_cao.auto_loop)
    vong.chay('update', mc.cap_nhat.update_loop)
    vong.chay('kh', mc.ke_hoach.kh_loop)
    vong.chay('tl', mc.tai_lieu.tl_loop)
    vong.chay('tl_gan', mc.tai_lieu.tl_gan_loop)
    # B43: máy chủ chỉ lấy file từ bản kéo Drive. Không chạy lấy lại (Gui-len), thư mục chung, sổ quỹ (Ke-toan): ba vòng đó đọc file trong thư mục bàn
    vong.chay('an_giang', mc.an_giang.ag_loop)
    vong.chay('an_giang_cu', mc.an_giang.ag_cu_loop)
    vong.chay('tt', mc.ban.tt_loop)
    vong.chay('duyet', mc.duyet.dv_loop)          # B35: phiếu duyệt của bàn có quyền
    vong.chay('sep_day', mc.sep_day.sd_loop)      # B59: sếp đưa file vào kho công ty hay gửi cho bàn khác
    vong.chay('giao_nguoi', mc.giao_nguoi.gn_loop)   # B65: giao việc thông minh: nhắc việc, duyệt qua B59, file nộp đã về chưa
    vong.chay('giao_hop', mc.giao_hop.gh_loop)
    vong.chay('ky_nang_hop', mc.ky_nang_hop.kn_hop_loop)     # B78: luật và kỹ năng qua hộp thư đồng bộ, cùng cách B71       # B71: giao việc qua hộp thư đồng bộ cho bàn không nối được kênh bàn
    vong.chay('nhan_tin', mc.nhan_tin.nt_loop)       # B73: nhắn tin giữa các bàn qua hộp thư đồng bộ
    vong.chay('xin_tai_lieu', mc.xin_tai_lieu.xl_loop)   # B80: xin xem tài liệu của bộ phận khác qua hộp thư đồng bộ
    vong.chay('giam_sat', mc.giam_sat.gs_loop)      # B249: giám sát hệ thống 5 phút, gom lỗi app, bản tin sáng; tắt sẵn (giam_sat_he_thong)
    vong.chay('theo_doi', mc.nhat_ky_nhan.td_loop)      # B87: theo dõi tài liệu đã đẩy lên cho từng bàn, kéo ngay theo yêu cầu bàn
    vong.chay('tro_ly_zalo', mc.tro_ly_zalo.tlz_loop)   # B265b: tình trạng, tiền API và chất lượng của trợ lý Zalo cho bàn người điều hành
    vong.chay('chong_pha', mc.duyet.cp_loop)      # B35: sửa xoá hàng loạt
    vong.chay('hang_ban', mc.duyet.hang_loop)     # B35: hàng chờ tệp lớn của sổ phiên bản
    vong.chay('ql', mc.quan_ly.ql_loop)
    vong.chay('hoc', mc.quan_ly.hoc_loop)
    vong.chay('may', mc.ban.may_loop)
    vong.chay('suc_khoe', mc.suc_khoe.sk_loop)    # B85: số máy host mỗi phút cho màn Sức khoẻ
    vong.chay('lich', mc.lich.lich_loop)
    nap('doi_may_nap', mc.doi_may.doi_may_nap)
    vong.chay('doi_may', mc.doi_may.doi_may_loop)
    vong.chay('ban_viec_bu', mc.ban.ban_viec_bu_loop)
    vong.chay('chinh_sach', mc.chinh_sach_google.csg_loop)   # B181: mỗi ngày 06:00 đọc nguồn chính sách Google, mục mới thì tóm và báo bàn nhận cảnh báo SEO
    vong.chay('canh_syncthing', mc.canh_syncthing.stc_loop)   # B236: Syncthing của máy chủ chết hay mất nối quá 15 phút thì lên Cần để ý
    vong.chay('vercel_dung', mc.vercel_dung.vd_loop)   # B149, B194: master website đổi thì tạo bản dựng qua Vercel API, hỏng thì báo hộp thư
    vong.chay('kenh_ban', mc.kenh_ban.kb_loop)       # B44: kênh bàn qua mạng nội bộ, chỉ khi người điều hành bật (kenh_ban)
    for ph in mc.phong.PHONG + mc.phong.co_san():          # mọi phòng ban, kể cả các toà có sẵn, chạy cùng một vòng lặp
        vong.chay('phong-' + ph.ma, mc.phong.phong_loop, ph)
    nap('xong_khoi_dong', mc.phuc_hoi.xong_khoi_dong)   # giờ sẵn sàng; có phục hồi thì ghi phuc-hoi.json, báo một lần
    try:
        srv.serve_forever()
    except BaseException:
        mc.nen.logerr()      # B91: luồng chính văng lỗi thì máy chủ tắt; ghi lại để biết lần "tắt không sạch" do mã hay do bị tắt từ ngoài
        raise
