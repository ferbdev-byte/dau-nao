# -*- coding: utf-8 -*-
"""Lối vào của Tram.exe: bấm đúp là chạy, không cần gõ lệnh, không cần cài Python.

Lần đầu chạy, cửa sổ hỏi thư mục làm việc (thư mục đang đồng bộ về máy chủ) và, nếu có, thư mục Chung\\Claude.
Lựa chọn lưu vào tram.json cạnh Tram.exe; những lần sau chạy thẳng. Muốn chọn lại thì xoá tram.json.
Gõ lệnh như tram.py vẫn được: Tram.exe "C:\\BaoLongScrap" --mot-lan
"""
import json
import os
import sys

import tram

GOC = os.path.dirname(sys.executable if getattr(sys, 'frozen', False) else os.path.abspath(__file__))
CAU_HINH = os.path.join(GOC, 'tram.json')


def hoi_thu_muc(tieu_de, bat_buoc):
    try:
        import tkinter
        from tkinter import filedialog, messagebox
    except Exception:
        return input(tieu_de + ': ').strip().strip('"') if bat_buoc else ''
    r = tkinter.Tk()
    r.withdraw()
    if not bat_buoc and not messagebox.askyesno('Trạm', 'Máy này có thư mục Chung\\Claude (kỹ năng chung của công ty) không?\nKhông chắc thì bấm No.'):
        r.destroy()
        return ''
    d = filedialog.askdirectory(title=tieu_de, mustexist=True)
    r.destroy()
    return os.path.normpath(d) if d else ''


def doc_cau_hinh():
    try:
        with open(CAU_HINH, encoding='utf-8') as f:
            c = json.load(f)
        if isinstance(c, dict) and os.path.isdir(c.get('thu_muc', '')):
            return c
    except Exception:
        pass
    return None


def main():
    for luong in (sys.stdout, sys.stderr):   # cửa sổ lệnh Windows mặc định không in được chữ có dấu
        try:
            luong.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass
    if len(sys.argv) > 1:   # gõ lệnh như tram.py
        return tram.main(sys.argv[1:])
    c = doc_cau_hinh()
    if not c:
        print('Trạm chạy lần đầu: chọn thư mục làm việc đang đồng bộ về máy chủ.')
        tm = hoi_thu_muc('Chọn thư mục làm việc đang đồng bộ về máy chủ', True)
        if not tm or not os.path.isdir(tm):
            print('Chưa chọn thư mục làm việc. Chạy lại Tram.exe để chọn.')
            input('Nhấn Enter để đóng.')
            return 2
        c = {'thu_muc': tm, 'chung': hoi_thu_muc('Chọn thư mục Chung\\Claude', False)}
        try:
            with open(CAU_HINH, 'w', encoding='utf-8') as f:
                json.dump(c, f, ensure_ascii=False, indent=1)
        except OSError:
            pass
    print('Trạm đang trực cho thư mục %s. Để cửa sổ này mở; đóng cửa sổ là Trạm nghỉ.' % c['thu_muc'])
    a = [c['thu_muc']] + (['--chung', c['chung']] if c.get('chung') and os.path.isdir(c['chung']) else [])
    ma = tram.main(a)
    if ma:
        input('Nhấn Enter để đóng.')
    return ma


if __name__ == '__main__':
    sys.exit(main())
