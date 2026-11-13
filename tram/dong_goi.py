# -*- coding: utf-8 -*-
"""Đóng Trạm thành một file Tram.exe cho máy nhân viên: python tram\\dong_goi.py

Cần PyInstaller trên máy dựng (python -m pip install --user pyinstaller). Kết quả nằm ở app\\build\\Tram.exe, ngoài git.
"""
import os
import subprocess
import sys

GOC = os.path.dirname(os.path.abspath(__file__))
RA = os.path.join(GOC, '..', 'app', 'build')
TAM = os.path.join(RA, 'tram-dung')
VP = os.path.abspath(os.path.join(GOC, '..', 'van-phong'))   # trang văn phòng 3D đi cùng Tram.exe
sys.exit(subprocess.call([sys.executable, '-m', 'PyInstaller', '--onefile', '--windowed', '--clean', '--noconfirm', '--name', 'Tram',
                          '--add-data', os.path.join(VP, 'index.html') + os.pathsep + 'web', '--add-data', os.path.join(VP, 'three.min.js') + os.pathsep + 'web',
                          '--add-data', os.path.join(VP, 'OrbitControls.js') + os.pathsep + 'web', '--distpath', RA, '--workpath', TAM, '--specpath', TAM, '--paths', GOC, os.path.join(GOC, 'khoi_dong.py')]))
