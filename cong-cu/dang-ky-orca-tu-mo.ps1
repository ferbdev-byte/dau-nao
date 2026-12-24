# Orca tu mo khi tai khoan nay dang nhap Windows (B236): dat mot loi tat trong thu muc Startup cua chinh nguoi dung.
# Khong can quyen quan tri, khong luu mat khau, khong dung lich Windows, khong dung registry.
# CHU MAY TU CHAY. AI khong chay tep nay voi thu muc that (muc khoi dong cung Windows la viec cua chu may):
#   powershell -NoProfile -ExecutionPolicy Bypass -File C:\Kho\_DAU-NAO\cong-cu\dang-ky-orca-tu-mo.ps1
# -Kiem: chi xem da co chua (ma thoat 0 la co, 1 la chua). -Go: go loi tat. -ThuMuc, -OrcaApp: bai kiem tro sang thu muc thu.
# Gioi han: loi tat chi chay khi co nguoi dang nhap Windows. May bat lai ma chua ai dang nhap thi Orca chua mo.
param([switch]$Kiem, [switch]$Go, [string]$ThuMuc = [Environment]::GetFolderPath('Startup'), [string]$OrcaApp = "$env:LOCALAPPDATA\Programs\orca\Orca.exe")
$tat = Join-Path $ThuMuc 'Orca.lnk'
if ($Kiem) { if (Test-Path $tat) { "Da co: $tat"; exit 0 } else { "Chua co: $tat"; exit 1 } }
if ($Go) { Remove-Item -Force $tat -ErrorAction SilentlyContinue; "Da go: $tat"; exit 0 }
if (-not (Test-Path $OrcaApp)) { "Khong thay Orca o $OrcaApp"; exit 2 }
$l = (New-Object -ComObject WScript.Shell).CreateShortcut($tat)
$l.TargetPath = $OrcaApp; $l.WorkingDirectory = Split-Path $OrcaApp; $l.Save()
"Da dat: $tat -> $OrcaApp. Orca se tu mo moi lan tai khoan nay dang nhap Windows."
