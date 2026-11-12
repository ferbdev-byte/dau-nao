# -*- coding: utf-8 -*-
"""Dựng ThienKhu.exe từ app/ThienKhu.pyw. Cần: pip install pywebview pyinstaller

    python app\\build_app.py

Kết quả: ThienKhu.exe ở gốc repo (không đưa vào git).
"""
import os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
work = os.path.join(HERE, 'build')
r = subprocess.run([sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--onefile', '--windowed', '--name', 'ThienKhu',
                    '--icon', os.path.join(HERE, 'thien-khu.ico'), '--distpath', ROOT, '--workpath', work, '--specpath', work,
                    os.path.join(HERE, 'ThienKhu.pyw')])
shutil.rmtree(work, ignore_errors=True)
sys.exit(r.returncode)
