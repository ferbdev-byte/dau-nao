# -*- coding: utf-8 -*-
"""May chu truc tiep cua trung tam. Ten hien thi lay tu cau hinh (ten cu: Dau Nao, Thien Khu).

Doc trang thai that cua may host (thu muc kho, Syncthing, Claude CLI) va phat cho
trang 3D o http://127.0.0.1:8765. Chi nghe tren 127.0.0.1, khong mo ra mang.
Chi doc ten, kich thuoc va thoi gian cua file, khong doc noi dung.
Viec that qua /api/act: mo thu muc trong kho, lap bao cao, quet lai dong bo, giao viec cho model qua
Agent Orchestrator. Tu lap bao cao moi sang 7h35. canh-gac.pyw giu cho may chu nay song 24/24.

File này chỉ lắp ráp: nạp các phần của máy chủ trong thienkhu/may_chu (thứ tự ở thienkhu/may_chu/__init__.py), rồi chạy các vòng lặp và trang.
"""
import importlib
import os
import sys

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
    vong.dat_log(os.path.join(mc.nen.HERE, 'server.log'))
    mc.nen.restore_events()
    mc.ke_hoach.kh_nap()
    mc.tai_lieu.tl_nap()
    mc.lay_lai.ll_nap()
    mc.lay_lai.gd_nap()
    mc.chia_se.cs_nap()
    mc.an_giang.ag_nap()
    mc.tro_ly.ai_nap()
    mc.lich.lich_nap()
    mc.quan_ly.ql_nap()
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
    vong.chay('lay_lai', mc.lay_lai.ll_loop)
    vong.chay('chia_se', mc.chia_se.cs_loop)
    vong.chay('an_giang', mc.an_giang.ag_loop)
    vong.chay('an_giang_cu', mc.an_giang.ag_cu_loop)
    vong.chay('tt', mc.ban.tt_loop)
    vong.chay('ql', mc.quan_ly.ql_loop)
    vong.chay('hoc', mc.quan_ly.hoc_loop)
    vong.chay('may', mc.ban.may_loop)
    vong.chay('lich', mc.lich.lich_loop)
    mc.doi_may.doi_may_nap()
    vong.chay('doi_may', mc.doi_may.doi_may_loop)
    vong.chay('so_quy', mc.so_sach.so_quy_loop)
    vong.chay('ban_viec_bu', mc.ban.ban_viec_bu_loop)
    for ph in mc.phong.PHONG + mc.phong.co_san():          # mọi phòng ban, kể cả ba toà có sẵn, chạy cùng một vòng lặp
        vong.chay('phong-' + ph.ma, mc.phong.phong_loop, ph)
    srv.serve_forever()
