@echo off
chcp 65001 >nul
rem B95: chu tu chay tep nay sau khi bam chep ma Facebook dai han. Tep lay ma tu bo nho chep, luu vao %APPDATA%\TrungTam\facebook-key.txt
rem (va ban trong vung rieng cua ung dung Claude neu co), roi xoa bo nho chep. May chu chi doc tep do, doi lay ma Page va boc DPAPI.
echo Dang lay ma Facebook tu bo nho chep (Ctrl+C)...
echo.
powershell -NoProfile -Command "$t=(Get-Clipboard -Raw); if(-not $t){$t=''}; $t=$t.Trim(); if($t -notmatch '^EA[A-Za-z0-9]{40,1000}$'){ Write-Host 'KHONG THAY MA FACEBOOK. Lam buoc 1 tren man Truyen thong, bam chep ma dai han, roi chay lai tep nay.' -ForegroundColor Red; exit 1 }; $ds=@(\"$env:APPDATA\TrungTam\") + @(Get-ChildItem \"$env:LOCALAPPDATA\Packages\" -Directory -Filter 'Claude_*' -ErrorAction SilentlyContinue | ForEach-Object { Join-Path $_.FullName 'LocalCache\Roaming\TrungTam' }); $n=0; foreach($d in $ds){ if(Test-Path $d){ [IO.File]::WriteAllText((Join-Path $d 'facebook-key.txt'), $t); $n++ } }; Set-Clipboard -Value ' '; if($n -eq 0){ Write-Host 'CHUA CO THU MUC TrungTam. Hay cai may chu truoc.' -ForegroundColor Red; exit 1 }; Write-Host ('DA LUU XONG MA FACEBOOK (' + $t.Length + ' ky tu). Bo nho chep da duoc xoa. Quay lai man Truyen thong bam Noi lai Facebook.') -ForegroundColor Green"
echo.
pause
