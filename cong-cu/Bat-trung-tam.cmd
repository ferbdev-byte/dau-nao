@echo off
rem Tu khoi dong trung tam dieu hanh khi dang nhap Windows.
rem Dat file nay trong thu muc Startup (Win+R, go shell:startup). Linh canh se dung may chu len.
set "F=C:\Kho\_DAU-NAO\van-phong\canh-gac.pyw"
if not exist "%F%" exit /b 1
where pythonw >/dev/null 2>/dev/null && (start "" pythonw "%F%" & exit /b 0)
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if exist "%%D\pythonw.exe" (start "" "%%D\pythonw.exe" "%F%" & exit /b 0)
exit /b 1
