# Tu danh thuc vong Orca tren Host. Chay moi 15 phut bang Task Scheduler.
# Ban 02/12/2026: tiet kiem token - khong tu ghi SO-BUOC (tranh tu danh thuc vo han), worker cu khong dong 90 phut coi la chet,
# nguoi lap ke hoach dung Opus 5.5 high (khong Fable/max), toi da 16 lan/ngay.
# Ban 22/12/2026 (B170): chi mo phien khi co viec: lenh-de-xuat.txt hay SO-BUOC.md (bo dong 'DANH THUC') doi tu lan mo truoc,
# hoac dong LENH CHU/LENH ANH chua co dong DIEU PHOI/DANH THUC sau no. Khong thi ghi mot dong log, khong goi model.
# Ban cu: tu-danh-thuc.ps1.bak-2212.
# Ban 22/12/2026 08:50 (luat anh 08:49): lan danh thuc truoc khong ra gi (het han muc) thi doi ngay Opus high -> Sonnet max, het bac moi cho 2 gio;
# trang thai them truong 6 = bac model. Sua luon so sanh gio SO-BUOC (truoc mat phan le giay nen nhanh cho 2 gio khong bao gio chay). Ban truoc: .bak-2212-0849.
# Chay kho: -ThuKhong (khong mo phien, khong ghi trang thai/log, in ra man hinh); -SoBuoc/-TrangThai de tro tep thu.
# Ban 24/12/2026 (B236), nguon o repo dau-nao cong-cu\tu-danh-thuc.ps1, bai kiem tests\test_tu_danh_thuc.py:
# - .claude.json hong (may sap xoa trang) thi cat ban hong vao C:\Orca\_tam\claude-json-hong, chep ban sao moi nhat con doc duoc;
# - Orca khong tra loi thi mo Orca roi thu lai; - tep so han muc hong hay thieu thi KHONG mo phien moi.
# Ca ba ghi vao tep canh ngoai (Nhat-ky\canh-ngoai.json): may chu doc va dua len muc Can de y muc cao. Ban truoc: .truoc-b236.
# Cac tham so sau -TrangThai chi de bai kiem tro sang tep thu.
param([switch]$ThuKhong, [string]$SoBuoc = 'C:\Orca\BaoLong\SO-BUOC.md', [string]$TrangThai = 'C:\Orca\BaoLong\tu-danh-thuc.trang-thai',
  [string]$Goc = 'C:\Orca\BaoLong', [string]$Orca = 'C:\Users\Admin\AppData\Local\Programs\orca\resources\bin\orca.exe',
  [string]$OrcaApp = 'C:\Users\Admin\AppData\Local\Programs\orca\Orca.exe', [int]$ChoOrcaGiay = 90,
  [string]$HanMucTep = "$env:APPDATA\orca\orca-usage-readings.json", [string]$CanhNgoai = 'C:\Kho\_DAU-NAO\Nhat-ky\canh-ngoai.json',
  [string]$ClaudeJson = "$env:USERPROFILE\.claude.json", [string]$SaoDir = "$env:USERPROFILE\.claude\backups", [string]$HongDir = 'C:\Orca\_tam\claude-json-hong')
# dong cua so Explorer do bo kiem thu bat ra
if (-not $ThuKhong) { try { @((New-Object -ComObject Shell.Application).Windows() | ? { $_.LocationURL -match 'thienkhu-test' }) | % { $_.Quit() } } catch {} }
$ErrorActionPreference = 'Continue'
$goc  = $Goc
$orca = $Orca
$repo = 'C:\Orca\dau-nao'
$so   = $SoBuoc
$lenhTep = "$goc\lenh-de-xuat.txt"
$log  = "$goc\tu-danh-thuc.log"
$tt   = $TrangThai
function Ghi($m) {
  $d = "{0} {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm'), $m
  if ($ThuKhong) { Write-Output "[THU] $d" } else { Add-Content -Encoding UTF8 $log $d }
}
function Bam($s) { [BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash([Text.Encoding]::UTF8.GetBytes($s))).Replace('-', '').Substring(0, 16) }

# Tep canh ngoai: { "muc": { "<ma>": { "luc": giay lan dau, "moi": giay lan gan nhat, "chi_tiet": chu ASCII ngan } } }. May chu chi nhan ma no biet.
function DocCanh { $m = @{}; try { $j = [IO.File]::ReadAllText($CanhNgoai) | ConvertFrom-Json; foreach ($p in $j.muc.PSObject.Properties) { $m[$p.Name] = @{ luc = [int64]$p.Value.luc; moi = [int64]$p.Value.moi; chi_tiet = [string]$p.Value.chi_tiet } } } catch {}; $m }
function GhiCanh($m) {
  if ($ThuKhong) { return }
  try { $tam = "$CanhNgoai.tam"; [IO.File]::WriteAllText($tam, (@{ muc = $m } | ConvertTo-Json -Depth 4), (New-Object Text.UTF8Encoding $false)); Move-Item -Force $tam $CanhNgoai }
  catch { Ghi "Khong ghi duoc tep canh ngoai $CanhNgoai" }
}
function CanDeY($ma, $chiTiet) {
  Ghi "CAN DE Y [$ma] $chiTiet"
  $m = DocCanh; $nay = [DateTimeOffset]::Now.ToUnixTimeSeconds()
  $luc = if ($m.ContainsKey($ma)) { $m[$ma].luc } else { $nay }
  $m[$ma] = @{ luc = $luc; moi = $nay; chi_tiet = ([string]$chiTiet -replace '[^\x20-\x7E]', '?') }; GhiCanh $m
}
function HetCanDeY($ma) { $m = DocCanh; if ($m.ContainsKey($ma)) { $m.Remove($ma); GhiCanh $m } }

# 'ok' / 'hong' (doc duoc tep nhung khong phai JSON) / 'khong-ro' (thieu tep, tep dang bi khoa: khong dung toi).
# Khong dung ConvertFrom-Json: PowerShell 5.1 bao loi voi khoa chi khac hoa thuong, .claude.json co khoa la duong dan nen se bi coi oan la hong.
function LaJson($tep) {
  try { $f = New-Object IO.FileStream($tep, 'Open', 'Read', 'ReadWrite'); try { $s = (New-Object IO.StreamReader($f)).ReadToEnd() } finally { $f.Dispose() } } catch { return 'khong-ro' }
  if (-not $s.Trim() -or $s.IndexOf([char]0) -ge 0) { return 'hong' }
  $coJs = $true; try { Add-Type -AssemblyName System.Web.Extensions -ErrorAction Stop } catch { $coJs = $false }
  try {
    if ($coJs) { $js = New-Object Web.Script.Serialization.JavaScriptSerializer; $js.MaxJsonLength = [int]::MaxValue; $js.RecursionLimit = 1000; $o = $js.DeserializeObject($s) }
    else { $o = $s | ConvertFrom-Json -AsHashtable }
    if ($o -is [Collections.IDictionary]) { 'ok' } else { 'hong' }
  } catch { 'hong' }
}
# B236 muc 6: may sap 24/12 15:37 lam .claude.json hong, moi phien Claude chet ngay khi mo. Xet hai lan cach 3 giay de khong bat nham luc Claude dang ghi do.
if ((LaJson $ClaudeJson) -eq 'hong') {
  Start-Sleep -Seconds 3
  if ((LaJson $ClaudeJson) -eq 'hong') {
    $sao = @(Get-ChildItem -Force -File $SaoDir -Filter '.claude.json.backup.*' -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Where-Object { (LaJson $_.FullName) -eq 'ok' })[0]
    if (-not $sao) { CanDeY 'claude-json-hong' 'khong co ban sao doc duoc' }
    elseif ($ThuKhong) { Ghi ".claude.json hong - se cat vao $HongDir va chep $($sao.Name) (chay kho: khong lam)" }
    else {
      try {
        New-Item -ItemType Directory -Force $HongDir | Out-Null
        Move-Item -Force $ClaudeJson (Join-Path $HongDir ('claude.json.hong-' + (Get-Date -Format 'yyyyMMdd-HHmmss')))
        Copy-Item $sao.FullName $ClaudeJson
        CanDeY 'claude-json-hong' ("da chep " + $sao.Name)
      } catch { CanDeY 'claude-json-hong' 'khong chep duoc ban sao' }
    }
  }
}

$soSua = (Get-Item $so).LastWriteTime
$imPhut = ((Get-Date) - $soSua).TotalMinutes

function HoiOrca { $r = & $orca orchestration worker-list --environment local --json 2>$null | Out-String; if ($r -and $r -match '"ok"\s*:\s*true') { $r } else { '' } }
$w = HoiOrca
if (-not $w) {
  # B236 muc 1: sau khi may sap Orca khong tu mo, truoc day ban nay bo qua va khong bao ai.
  if ($ThuKhong) { Ghi "Orca khong tra loi - se mo $OrcaApp roi thu lai (chay kho: khong mo)"; exit 0 }
  Ghi "Orca khong tra loi - mo $OrcaApp roi thu lai"
  try { Start-Process -FilePath $OrcaApp } catch { Ghi "Khong mo duoc Orca: $($_.Exception.Message)" }
  $het = (Get-Date).AddSeconds($ChoOrcaGiay)
  while (-not $w -and (Get-Date) -lt $het) { Start-Sleep -Seconds 2; $w = HoiOrca }
  if (-not $w) { CanDeY 'orca-khong-mo' "da mo lai, cho $ChoOrcaGiay giay van khong tra loi"; exit 0 }
  Ghi 'Orca da tra loi sau khi mo lai'
}
HetCanDeY 'orca-khong-mo'
$workers = ($w | ConvertFrom-Json).result.workers | Where-Object { $_.liveness -eq 'live' -and $_.outcome -eq 'in_progress' }
$a = & $orca agent list --json 2>$null | Out-String
$dangLam = @(); if ($a -match '"ok"\s*:\s*true') { $dangLam = ($a | ConvertFrom-Json).result.agents | Where-Object { $_.state -eq 'working' } }
$ban = (@($workers).Count -gt 0 -or @($dangLam).Count -gt 0)
# Host vua khoi dong lai (sap) va chua ai ghi so tu luc do -> cac luong cu da chet, danh thuc ngay
$boot = (Get-CimInstance Win32_OperatingSystem).LastBootUpTime
$vuaSap = (((Get-Date) - $boot).TotalMinutes -lt 60) -and ($soSua -lt $boot)
if ($vuaSap) { Ghi ("Host khoi dong lai luc {0:HH:mm}, so chua doi tu do - danh thuc lam tiep" -f $boot); $ban = $false }
if ($ban -and $imPhut -lt 90) {
  Ghi ("Dang ban: {0} worker, {1} phien - khong danh thuc" -f @($workers).Count, @($dangLam).Count)
  if (-not $ThuKhong) { exit 0 }
}
$treo = $ban -and $imPhut -ge 90
if ($treo) { Ghi ("Co {0} worker/{1} phien nhung SO-BUOC im {2:N0} phut - coi nhu treo, danh thuc" -f @($workers).Count, @($dangLam).Count, $imPhut) }

$lanTruoc = [datetime]::MinValue; $soLan = 0; $ngay = ''; $soLuc = [datetime]::MinValue; $dauVetCu = ''; $bacCu = 0
if (Test-Path $tt) { $p = (Get-Content $tt) -split '\|'; $lanTruoc = [datetime]$p[0]; $soLan = [int]$p[1]; $ngay = $p[2]; if ($p.Count -gt 3) { $soLuc = [datetime]$p[3] }; if ($p.Count -gt 4) { $dauVetCu = $p[4] }; if ($p.Count -gt 5) { $bacCu = [int]$p[5] } }
# Luat anh Cuong 22/12 08:49: het han muc thi doi model, khong cho. Nguoi lap ke hoach goc la Opus high (ban 02/12), bac sau Sonnet effort max.
$bacModel = @(@('claude-opus-5-5', 'high'), @('claude-sonnet-5-5', 'max'))

# Dau vet viec: bo dong 'DANH THUC' (nguoi lap ke hoach ghi khi het viec) va dong trong, de dong DUNG khong tu danh thuc lan sau
$tatCa = @(Get-Content -Encoding UTF8 $so)
$dong = @($tatCa | ForEach-Object { $_.TrimEnd() } | Where-Object { $_ -and $_ -notmatch '^- \S+ \S+ DANH THUC' })
$dauVet = (Get-FileHash -Algorithm SHA256 $lenhTep).Hash.Substring(0, 16) + '-' + (Bam ($dong -join "`n"))
# LENH CHU/LENH ANH cuoi cung chua co dong DIEU PHOI hay DANH THUC nao sau no
$iLenh = -1; $iTraLoi = -1
for ($i = 0; $i -lt $tatCa.Count; $i++) {
  if ($tatCa[$i] -match '^- \S+ \S+ LENH (CHU|ANH)') { $iLenh = $i }
  elseif ($tatCa[$i] -match '^- \S+ \S+ (DIEU PHOI|DANH THUC)') { $iTraLoi = $i }
}
$lyDo = @()
if ($dauVet -ne $dauVetCu) { $lyDo += 'so/lenh doi' }
if ($iLenh -gt $iTraLoi) { $lyDo += ("lenh chu dong {0} chua tra loi" -f ($iLenh + 1)) }
if ($vuaSap -or $treo) { $lyDo += 'sap/treo' }
if (-not $lyDo) { Ghi "Khong co viec moi (dau vet $dauVet khong doi, khong lenh chu cho) - khong goi model"; exit 0 }
Ghi ("Co viec: {0} (dau vet {1})" -f ($lyDo -join ', '), $dauVet)

$homNay = Get-Date -Format 'yyyy-MM-dd'
if ($ngay -ne $homNay) { $soLan = 0 }
if ($soLan -ge 16) { Ghi 'Da danh thuc 16 lan hom nay - dung'; exit 0 }
# lan truoc da danh thuc ma SO-BUOC khong doi -> nguoi lap ke hoach khong chay duoc (vd het han muc): doi sang model ke tiep ngay;
# het bac thi cho 2 gio. Lan danh thuc ra viec (SO-BUOC doi) hoac qua 2 gio thi viec moi quay ve model goc.
$bac = 0
if ($lanTruoc -ne [datetime]::MinValue -and $soSua.ToString('s') -le $soLuc.ToString('s') -and ((Get-Date) - $lanTruoc).TotalHours -lt 2) {
  $bac = $bacCu + 1
  if ($bac -ge $bacModel.Count) { Ghi 'Lan danh thuc truoc khong ra gi, da het bac model - cho 2 gio'; exit 0 }
  Ghi ("Lan danh thuc truoc ({0}) khong ra gi (SO-BUOC khong doi) - doi sang {1}" -f $bacModel[$bacCu][0], $bacModel[$bac][0])
}
$model = $bacModel[$bac][0]; $effort = $bacModel[$bac][1]
# Luat anh Cuong 24/12 06:33 (thay 22/12 10:56): phien khong Fable khong mo moi tu 45% thanh 'moi model'; phien Fable chay toi 100% thanh Fable. So do Orca ghi khi giao dien cap nhat.
# B236 muc 2: tep so han muc hong, thieu, hay khong co so do thi KHONG mo phien moi (truoc day 'van chay'), ghi Can de y muc cao.
try {
  $soDo = (Get-Content -Raw -ErrorAction Stop $HanMucTep | ConvertFrom-Json).series
  function SoHanMuc($ten) { $p = $soDo.$ten.points; if (-not $p -or -not $p[-1] -or $p[-1].Count -lt 3) { throw "thieu so do $ten" }; $p[-1] }
  $laFable = $model -like '*fable*'
  if (-not $laFable) {
    $hmChung = SoHanMuc 'local|claude|default|weekly'
    if ($hmChung -and [int]$hmChung[1] -ge 80 -and [DateTimeOffset]::Now.ToUnixTimeSeconds() -lt [int64]$hmChung[2]) {
      Ghi ("Han muc chung {0}% >= 80% - doi nguoi lap ke hoach sang Fable 5.2 high (Fable duoc toi 100%, luat 24/12 06:33)" -f $hmChung[1])
      $model = 'claude-fable-5-2'; $effort = 'high'; $laFable = $true
    }
  }
  $chuoi = if ($laFable) { 'local|claude|default|fableWeekly' } else { 'local|claude|default|weekly' }
  $nguong = if ($laFable) { 100 } else { 80 }  # anh Cuong 24/12 15:51: chay toi 85%, tu 80% khong mo phien moi
  $hm = SoHanMuc $chuoi
  if ([int]$hm[1] -ge $nguong -and [DateTimeOffset]::Now.ToUnixTimeSeconds() -lt [int64]$hm[2]) {
    Ghi ("Han muc {0} {1}% (do {2:HH:mm}) >= {3}% - khong mo phien moi (luat 24/12 06:33)" -f $chuoi, $hm[1], [DateTimeOffset]::FromUnixTimeSeconds([int64]$hm[0]).LocalDateTime, $nguong); exit 0
  }
  HetCanDeY 'han-muc-khong-doc-duoc'
} catch { CanDeY 'han-muc-khong-doc-duoc' 'khong mo phien moi'; Ghi "Khong doc duoc so han muc Orca ($HanMucTep) - KHONG mo phien moi"; exit 0 }

if ($ThuKhong) { Ghi "Se mo nguoi lap ke hoach $model $effort (chay kho: khong mo, khong ghi trang thai)"; exit 0 }
$lenh = 'Doc va lam theo C:\Orca\BaoLong\lenh-de-xuat.txt (tieng Viet, UTF-8) va muc TIET KIEM TOKEN trong CLAUDE.local.md. Day la lan DANH THUC TU DONG tren Host. Worker/dieu phoi cu co the da chet giua chung (worktree con thay doi chua commit): giao mot dieu phoi moi lam tiep dung buoc do; khong co thi giao buoc ke tiep theo hang doi; het viec thi ghi mot dong vao SO-BUOC.md dang: - dd/mm HH:MM DANH THUC: ... DUNG, roi dung (dong DANH THUC khong lam may tu danh thuc lai). LUAT 22/12 08:49: phien nao dung vi het han muc thi mo ngay phien thay the bang model ke tiep (claude-fable-5-2 -> claude-opus-5-5 cung effort -> claude-sonnet-5-5 effort max), khong cho.'
$r = & $orca agent launch --agent claude --model $model --effort $effort --worktree "path:$repo" --prompt $lenh 2>&1 | Out-String
$sid = if ($r -match 'sessionId:\s*(\S+)') { $Matches[1] } else { '?' }
Set-Content $tt ("{0}|{1}|{2}|{3}|{4}|{5}" -f (Get-Date -Format 's'), ($soLan + 1), $homNay, (Get-Item $so).LastWriteTime.ToString('s'), $dauVet, $bac)
Ghi "Mo nguoi lap ke hoach ($model $effort), phien $sid"
