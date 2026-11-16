# Triển khai một gói thay đổi lên máy chủ: nhánh mới từ main, chép file của gói, gỡ file ghi trong XOA.txt, dựng lại trang,
# chạy kiểm thử, commit, đẩy lên, mở PR, chờ CI tự gộp, kéo main về, rồi (nếu có -KhoiDongLai) khởi động lại máy chủ.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File cong-cu\trien-khai.ps1 -Goi tk150 -Nhanh ten-nhanh -TieuDe "Tiêu đề PR" -KhoiDongLai
#
# Gói là một thư mục (tên trong Cho-xoa, hay đường dẫn đầy đủ) chứa file theo đúng đường dẫn trong repo, cộng:
#   MSG_TK.txt  lời commit (bắt buộc)      PR.md   lời mô tả PR (bắt buộc)
#   XOA.txt     mỗi dòng một đường dẫn trong repo cần gỡ khỏi git (không bắt buộc)
# Kiểm thử không đạt thì dừng trước khi commit; nhánh còn đó để xem.
param([Parameter(Mandatory = $true)][string]$Goi, [Parameter(Mandatory = $true)][string]$Nhanh, [Parameter(Mandatory = $true)][string]$TieuDe, [switch]$KhoiDongLai)
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$env:PYTHONIOENCODING = 'utf-8'; $env:THIENKHU_AUTO_UPDATE = '0'
$REPO = Split-Path -Parent $PSScriptRoot
$t = if (Test-Path $Goi) { (Resolve-Path $Goi).Path } else { Join-Path $REPO "Cho-xoa\$Goi" }
if (-not (Test-Path "$t\MSG_TK.txt") -or -not (Test-Path "$t\PR.md")) { "Goi $t thieu MSG_TK.txt hay PR.md"; exit 1 }
Set-Location $REPO
$tep = Get-ChildItem $t -Recurse -File | Where-Object { $_.Name -notin 'MSG_TK.txt', 'PR.md', 'XOA.txt' -and $_.FullName -notlike '*\_tam\*' }
$tep | ForEach-Object { '{0} {1}' -f (Get-FileHash $_.FullName -Algorithm SHA256).Hash.Substring(0, 12).ToLower(), $_.FullName.Substring($t.Length + 1) }
git fetch -q
'HEAD ' + (git rev-parse --short HEAD) + ' origin ' + (git rev-parse --short origin/main)
git checkout -q -b $Nhanh origin/main
if ($LASTEXITCODE -ne 0) { "Khong tao duoc nhanh $Nhanh (da co?)"; exit 1 }
$duong = @()
foreach ($f in $tep) { $rel = $f.FullName.Substring($t.Length + 1); New-Item -ItemType Directory -Force (Split-Path (Join-Path $REPO $rel)) | Out-Null; Copy-Item $f.FullName (Join-Path $REPO $rel) -Force; $duong += ($rel -replace '\\', '/') }
if (Test-Path "$t\XOA.txt") { Get-Content "$t\XOA.txt" -Encoding UTF8 | Where-Object { $_.Trim() } | ForEach-Object { git rm -q -r --ignore-unmatch -- $_.Trim(); 'go ' + $_.Trim() } }
cmd /c "python van-phong\src\build.py --check 2>&1" | Select-Object -Last 1
$kq = cmd /c "python cong-cu\kiem-thu.py 2>&1" | Select-String -Pattern '^Ran |^OK|FAILED|^ERROR|^FAIL' | ForEach-Object { $_.Line }
$kq
if (-not ($kq -match '^OK') -or ($kq -match 'FAILED')) { 'KIEM THU KHONG DAT: dung lai, chua commit'; exit 1 }   # OK (skipped=N) cung la dat
Copy-Item "$t\MSG_TK.txt" .git\MSG_TK.txt -Force
if ($duong.Count) { git add -A -- $duong }
git commit -q -F .git\MSG_TK.txt
git log -1 --format='%h %s'
git push -q -u origin $Nhanh 2>&1 | Select-Object -Last 1
gh pr create --base main --head $Nhanh --title $TieuDe --body-file "$t\PR.md" 2>&1 | Select-Object -Last 1
$i = 0
do { Start-Sleep -Seconds 6; $s = gh pr view $Nhanh --json state -q .state; $i++ } while ($s -ne 'MERGED' -and $i -lt 60)
'PR ' + $s + ' sau ' + ($i * 6) + 's'
if ($s -ne 'MERGED') { exit 1 }
git checkout -q main; git pull -q --ff-only
'main ' + (git log -1 --format='%h %s')
if ($KhoiDongLai) {
  Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" | Where-Object { $_.CommandLine -like '*server.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force; 'dung may chu ' + $_.ProcessId }
  for ($i = 0; $i -lt 45; $i++) { Start-Sleep -Seconds 4; try { if ((Invoke-WebRequest 'http://127.0.0.1:8765/api/ping' -UseBasicParsing -TimeoutSec 4).StatusCode -eq 200) { break } } catch {} }
  'may chu len sau ' + ($i * 4) + 's'
}
git status -sb | Select-Object -First 4
