@echo off
rem Cho trung tam tu chay cung Windows, khong can dang nhap (khong bat tu dong dang nhap).
rem Windows se hoi mat khau Windows cua tai khoan nay MOT LAN trong cua so nay; mat khau do Windows giu, khong ghi ra tep nao.
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0.."
where python >nul 2>nul && (python "cong-cu\tu-khoi-dong.py" cai & goto :xong)
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if exist "%%D\python.exe" ("%%D\python.exe" "cong-cu\tu-khoi-dong.py" cai & goto :xong)
where py >nul 2>nul && (py -3 "cong-cu\tu-khoi-dong.py" cai & goto :xong)
echo Khong thay Python tren may nay.
:xong
pause
