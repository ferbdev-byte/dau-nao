@echo off
rem Tao khoa ma hoa cho ban sao luu tren Google Drive (mot lan, sau khi da bam Dang nhap Google Drive o toa Cloud).
rem Khoa chi hien trong cua so nay: chep ra giay va trinh quan ly mat khau. Khong chup anh, khong gui qua chat hay email.
rem Co khoa roi thi may chu tu chep luot dau, tu thu khoi phuc, va chi bat sao luu tu dong khi thu khoi phuc dat.
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0.."
where python >nul 2>nul && (python "cong-cu\khoa-sao-luu.py" tao & goto :xong)
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if exist "%%D\python.exe" ("%%D\python.exe" "cong-cu\khoa-sao-luu.py" tao & goto :xong)
where py >nul 2>nul && (py -3 "cong-cu\khoa-sao-luu.py" tao & goto :xong)
echo Khong thay Python tren may nay.
:xong
pause
