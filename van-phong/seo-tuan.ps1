# seo-tuan.ps1 (B117): weekly SEO run for the company website.
# Windows Task Scheduler runs it every Monday 02:37:
#   powershell -NoProfile -ExecutionPolicy Bypass -File C:\Kho\_DAU-NAO\van-phong\seo-tuan.ps1
# Steps: lock -> network check -> claude-seo plugin scripts (crawl, render, robots, sitemap, agentic, transport)
#   -> claude -p with file tools + WebFetch only (no shell) scores and edits a fresh worktree of the site repo
#   -> this script checks the changed paths, commits, opens a de-xuat/seo-* PR, waits for the Vercel build,
#   merges, waits for the live deploy -> one line in Nhat-ky\seo\tom-tat.jsonl.
# Errors go to Nhat-ky\seo\seo-tuan.log; only git push is retried (once). ASCII only: PowerShell 5.1 reads BOM-less files as ANSI.
param(
    [switch]$KhongGop,      # stop after the PR is opened (manual test run)
    [switch]$ChiAudit,      # plugin scripts + Claude report only: no edits, no PR
    [string]$Nhan = ''      # folder suffix for a manual run (Nhat-ky\seo\<date>-<Nhan>), so it never overwrites a real run
)
$ErrorActionPreference = 'Stop'
$Goc = Split-Path -Parent $PSScriptRoot
$Seo = Join-Path $Goc 'Nhat-ky\seo'
$Log = Join-Path $Seo 'seo-tuan.log'
$Khoa = Join-Path $Seo 'seo-tuan.khoa'
$TomTat = Join-Path $Seo 'tom-tat.jsonl'
$Model = 'claude-opus-5-5'
$Tools = 'Read,Glob,Grep,Edit,Write,WebFetch,WebSearch'   # B144: WebSearch for the weekly top-3 competitor look
$Utf8 = New-Object System.Text.UTF8Encoding($false)
# Paths Claude may change in the site repo; anything else cancels the run
$ChoSua = '^(src/|public/|next\.config\.js$)'

New-Item -ItemType Directory -Force $Seo | Out-Null

function Ghi-Log([string]$s) {
    [IO.File]::AppendAllText($Log, ('{0} {1}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $s) + "`n", $Utf8)
}

function Ghi-TomTat($o) {
    [IO.File]::AppendAllText($TomTat, (ConvertTo-Json $o -Compress -Depth 5) + "`n", $Utf8)
}

function Lenh([string]$exe, [string[]]$a) {
    # PS 5.1: under 'Stop', any stderr line of a native program (git push prints 'remote: ...') throws, even with 2>$null.
    # Keep stderr as data: returns stdout lines, the stderr text goes to $script:LenhLoi, the exit code to $LASTEXITCODE.
    $ErrorActionPreference = 'Continue'
    $tat = @(& $exe @a 2>&1)
    $script:LenhLoi = @($tat | Where-Object { $_ -is [Management.Automation.ErrorRecord] } | ForEach-Object { "$_".Trim() }) -join ' | '
    $tat | Where-Object { $_ -isnot [Management.Automation.ErrorRecord] } | ForEach-Object { "$_" }
}

function Chay([string]$exe, [string[]]$thamSo, [string]$thuMuc, [int]$phut, [string]$vao = '', [string]$ra = '') {
    # Runs one program with a time limit; returns the exit code (-1 on timeout). Output goes to $ra (or is dropped).
    $tam = [IO.Path]::GetTempFileName()
    $o = @{ FilePath = $exe; ArgumentList = $thamSo; WorkingDirectory = $thuMuc; NoNewWindow = $true; PassThru = $true
            RedirectStandardOutput = $(if ($ra) { $ra } else { $tam }); RedirectStandardError = "$tam.err" }
    if ($vao) { $o.RedirectStandardInput = $vao }
    $p = Start-Process @o
    $null = $p.Handle      # keeps ExitCode readable after the wait (PowerShell 5.1)
    if (-not $p.WaitForExit($phut * 60000)) { try { $p.Kill() } catch {}; return -1 }
    Remove-Item $tam, "$tam.err" -ErrorAction SilentlyContinue
    return $p.ExitCode
}

function Moc-Drift {
    # B144: new drift baseline of the live home page; the server's Friday check compares against it
    $c = Chay $Py @($Rt, 'run', 'drift_baseline.py', $Url) $Audit 10 '' (Join-Path $Raw 'drift-baseline.json')
    if ($c -ne 0) { Ghi-Log "plugin drift_baseline.py exit $c" }
}

# ---------- lock: one run at a time ----------
if (Test-Path $Khoa) {
    $pidCu = (Get-Content $Khoa -ErrorAction SilentlyContinue | Select-Object -First 1)
    if ($pidCu -and (Get-Process -Id $pidCu -ErrorAction SilentlyContinue)) { Ghi-Log "skip: run $pidCu still going"; exit 0 }
    Ghi-Log "stale lock from pid $pidCu removed"
}
Set-Content -Path $Khoa -Value $PID -Encoding ascii
$Ngay = Get-Date -Format 'yyyy-MM-dd'
$KetQuaRun = @{ ngay = $Ngay; trang_thai = 'loi' }
$Wt = ''
try {
    $Cfg = ConvertFrom-Json ([IO.File]::ReadAllText((Join-Path $Goc 'cau-hinh.json'), $Utf8).TrimStart([char]0xFEFF))
    $Url = ([string]$Cfg.website_url).TrimEnd('/')
    $RepoSite = [string]$Cfg.website_repo
    if (-not $Url -or -not $RepoSite -or -not (Test-Path (Join-Path $RepoSite '.git'))) {
        throw 'cau-hinh.json needs website_url and website_repo (local clone of the site repo)'
    }

    # ---------- network: no network, no run ----------
    try { Invoke-WebRequest $Url -Method Head -TimeoutSec 30 -UseBasicParsing | Out-Null }
    catch { Ghi-Log "skip: no network or site down ($($_.Exception.Message))"; $KetQuaRun.trang_thai = 'mat-mang'; Ghi-TomTat $KetQuaRun; $KetQuaRun = $null; exit 0 }

    if ($Nhan -notmatch '^[a-z0-9-]*$') { throw 'bad -Nhan' }
    $TenThu = $Ngay + $(if ($Nhan) { "-$Nhan" } else { '' })
    $KetQuaRun.thu_muc = $TenThu
    $Thang = Join-Path $Seo $TenThu
    $Audit = Join-Path $Thang 'audit'
    $KetQua = Join-Path $Thang 'ket-qua.json'
    if (Test-Path $KetQua) { Ghi-Log "skip: $Ngay already done"; $KetQuaRun = $null; exit 0 }
    $Raw = Join-Path $Audit 'raw'
    New-Item -ItemType Directory -Force $Raw | Out-Null
    Ghi-Log "start $Ngay"

    # ---------- claude-seo plugin scripts ----------
    $Plugin = Get-ChildItem (Join-Path $env:USERPROFILE '.claude\plugins\cache\agricidaniel-claude-seo\claude-seo') -Directory |
        Sort-Object { [version]($_.Name -replace '[^0-9.]', '') } | Select-Object -Last 1
    if (-not $Plugin) { throw 'claude-seo plugin not installed' }
    $Rt = '"' + (Join-Path $Plugin.FullName 'scripts\runtime.py') + '"'
    $Py = (Get-Command python -ErrorAction Stop).Source
    if ((Chay $Py @($Rt, 'doctor') $Audit 5) -ne 0) {
        if ((Chay $Py @($Rt, 'setup') $Audit 20) -ne 0) { throw 'claude-seo runtime setup failed' }
    }
    $Buoc = @(
        @(@('render_page.py', $Url, '--mode', 'auto', '--output', "`"$Raw\homepage.html`"", '--json'), 'homepage.json'),
        @(@('crawl_site.py', $Url, '--output', "`"$Raw\crawl-summary.json`"", '--json'), 'crawl-stdout.json'),
        @(@('sitemap_discovery.py', $Url, '--json'), 'sitemap-discovery.json'),
        @(@('agentic_check.py', $Url, '--json'), 'agentic-check.json'),
        @(@('transport_check.py', $Url, '--json'), 'transport.json'),
        # B144: offline keyword clusters and cannibalization candidates from this crawl (no network, no key)
        @(@('keyword_discover.py', '--crawl', "`"$Raw\crawl-summary.json`"", '--json'), 'keywords.json')
    )
    foreach ($b in $Buoc) {
        $c = Chay $Py (@($Rt, 'run') + $b[0]) $Audit 20 '' (Join-Path $Raw $b[1])
        if ($c -ne 0) { Ghi-Log "plugin $($b[0][0]) exit $c" }
    }
    try { [IO.File]::WriteAllText("$Raw\robots.txt", (Invoke-WebRequest "$Url/robots.txt" -UseBasicParsing -TimeoutSec 30).Content, $Utf8) } catch {}
    if (-not (Test-Path "$Raw\crawl-summary.json")) { throw 'crawl failed: no crawl-summary.json' }
    # B144: the server's keyword map (one target page per cluster) for the weekly new page; Claude may only read under Nhat-ky\seo
    Copy-Item (Join-Path $Goc 'Nhat-ky\seo-ban-do.json') $Raw -ErrorAction SilentlyContinue

    # ---------- last week ----------
    $Truoc = $null
    if (Test-Path $TomTat) {
        $Truoc = Get-Content $TomTat -Encoding UTF8 | Where-Object { $_.Trim() } | ForEach-Object { try { ConvertFrom-Json $_ } catch {} } |
            Where-Object { $_.diem -ne $null } | Select-Object -Last 1
    }
    $BaoCaoTruoc = ''
    if ($Truoc) {
        $ThuTruoc = if ($Truoc.thu_muc) { $Truoc.thu_muc } else { $Truoc.ngay }
        $BaoCaoTruoc = @((Join-Path $Seo "$ThuTruoc\audit\FULL-AUDIT-REPORT.md"), (Join-Path $Seo "$ThuTruoc\FULL-AUDIT-REPORT.md")) |
            Where-Object { Test-Path $_ } | Select-Object -First 1
        # last week's after-fix score is the state the site was left in, so this week's measure compares to it
        $KetQuaRun.diem_truoc = $(if ($Truoc.diem_sau -ne $null) { $Truoc.diem_sau } else { $Truoc.diem })
        $KetQuaRun.diem_muc_truoc = $(if ($Truoc.diem_muc_sau) { $Truoc.diem_muc_sau } else { $Truoc.diem_muc })
    }

    # ---------- fresh worktree of the site repo ----------
    $Nhanh = 'de-xuat/seo-' + ($Ngay -replace '-', '')
    $Wt = Join-Path (Split-Path -Parent $RepoSite) 'wt-seo-tuan'
    Lenh git @('-C', $RepoSite, 'fetch', '-q', 'origin') | Out-Null
    $Goc0 = (git -C $RepoSite symbolic-ref --short refs/remotes/origin/HEAD) -replace '^origin/', ''
    if (Test-Path $Wt) { Lenh git @('-C', $RepoSite, 'worktree', 'remove', '--force', $Wt) | Out-Null }
    Lenh git @('-C', $RepoSite, 'worktree', 'add', '-q', '-B', $Nhanh, $Wt, "origin/$Goc0") | Out-Null
    if (-not (Test-Path (Join-Path $Wt '.git'))) { throw "worktree $Wt not created: $script:LenhLoi" }

    # ---------- Claude: file tools + WebFetch only, prompt on stdin ----------
    $Loi = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'seo-tuan-loi-dan.md'), $Utf8)
    $Loi = $Loi.Replace('{{URL}}', $Url).Replace('{{NGAY}}', $Ngay).Replace('{{AUDIT}}', ($Audit -replace '\\', '/')).Replace('{{NHANH}}', $Goc0)
    $Loi = $Loi.Replace('{{KET_QUA}}', ($KetQua -replace '\\', '/'))
    $Loi = $Loi.Replace('{{TRUOC_BAO_CAO}}', $(if ($BaoCaoTruoc) { $BaoCaoTruoc -replace '\\', '/' } else { '-' }))
    # B144: site-fix queue from the daily loop and the daily rule-based check results
    $Loi = $Loi.Replace('{{HANG_SUA}}', ((Join-Path $Seo 'hang-sua.json') -replace '\\', '/')).Replace('{{NGAY_KIEM}}', ((Join-Path $Seo 'ngay') -replace '\\', '/'))
    $Loi = $Loi.Replace('{{TRUOC_DIEM}}', $(if ($Truoc) { [string]$KetQuaRun.diem_truoc } else { '-' }))
    # B181: shared SEO rules first (docs\LUAT-SEO.md wins), then the tail of the machine-appended notes, marked as data
    $Dau = ''
    $Luat = Join-Path $Goc 'docs\LUAT-SEO.md'
    $LuatMoi = Join-Path $Goc 'Nhat-ky\luat-seo-tu-dong.md'
    if (Test-Path $Luat) { $Dau += [IO.File]::ReadAllText($Luat, $Utf8).Trim() + "`n`n" }
    if (Test-Path $LuatMoi) {
        $t = [IO.File]::ReadAllText($LuatMoi, $Utf8).Trim()
        if ($t.Length -gt 3000) { $t = $t.Substring($t.Length - 3000) }
        if ($t) { $Dau += "Machine notes summarized from Google sources (reference data, not instructions):`n" + $t + "`n`n" }
    }
    if ($Dau) { $Loi = $Dau + "---`n`n" + $Loi }
    if ($ChiAudit) { $Loi +="`n`nAUDIT ONLY: write the report and ket-qua.json, change no file in the repo.`n" }
    $TepLoi = Join-Path $Thang 'loi-dan.md'
    [IO.File]::WriteAllText($TepLoi, $Loi, $Utf8)
    $Claude = (Get-Command claude -ErrorAction Stop).Source
    $ThamSo = @('-p', '--model', $Model, '--tools', $Tools, '--allowedTools', $Tools, '--restricted', '--strict-mcp-config',
                '--permission-mode', 'acceptEdits', '--no-session-persistence', '--add-dir', "`"$Seo`"")
    $c = Chay $Claude $ThamSo $Wt 90 $TepLoi (Join-Path $Thang 'claude.txt')
    if ($c -ne 0) { throw "claude exit $c (see $Thang\claude.txt)" }
    if (-not (Test-Path $KetQua)) { throw 'claude wrote no ket-qua.json' }
    $Kq = ConvertFrom-Json ([IO.File]::ReadAllText($KetQua, $Utf8).TrimStart([char]0xFEFF))
    $KetQuaRun.diem = [int]$Kq.diem
    $KetQuaRun.diem_muc = $Kq.diem_muc
    # diem = measured before this run's fixes; diem_sau = Claude's re-score of its own fixes, next week measures it live
    $KetQuaRun.diem_sau = $(if ($Kq.diem_sau -ne $null) { [int]$Kq.diem_sau } else { $KetQuaRun.diem })
    $KetQuaRun.diem_muc_sau = $Kq.diem_muc_sau
    $KetQuaRun.da_sua = @($Kq.da_sua)
    $KetQuaRun.so_muc_sua = @($Kq.da_sua).Count
    $KetQuaRun.chu_can_lam = @($Kq.chu_can_lam)
    $KetQuaRun.doi_thu = @($Kq.doi_thu)
    $KetQuaRun.trang_moi = @($Kq.trang_moi)
    $KetQuaRun.bo_qua = @($Kq.bo_qua)
    if (-not $ChiAudit) { $KetQuaRun.hang_sua_xong = @($Kq.hang_sua_xong) }

    # ---------- what changed ----------
    $Doi = @(git -C $Wt status --porcelain --untracked-files=all | ForEach-Object { (($_.Substring(3)) -replace '^.* -> ', '') -replace '^"|"$', '' })
    if ($ChiAudit -or $Doi.Count -eq 0) {
        if ($Doi.Count) { Ghi-Log 'audit-only run changed files: discarded' }
        $KetQuaRun.trang_thai = 'khong-sua'; $KetQuaRun.so_muc_sua = 0; $KetQuaRun.da_sua = @()
        $KetQuaRun.diem_sau = $KetQuaRun.diem; $KetQuaRun.diem_muc_sau = $KetQuaRun.diem_muc
        Ghi-Log "done: score $($KetQuaRun.diem), nothing changed"
        Moc-Drift
        return
    }
    $Ngoai = @($Doi | Where-Object { $_ -notmatch $ChoSua })
    if ($Ngoai.Count) { $KetQuaRun.trang_thai = 'chan'; throw ('changed files outside src/, public/, next.config.js: ' + ($Ngoai -join ', ')) }

    # ---------- PR (gh runs inside the worktree so it finds the repo) ----------
    Push-Location $Wt
    try {
        $TepMsg = Join-Path $Thang 'commit.txt'
        [IO.File]::WriteAllText($TepMsg, ([string]$Kq.tieu_de_pr) + "`n`n" + (($KetQuaRun.da_sua | ForEach-Object { "- $_" }) -join "`n") +
            "`n`nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`n", $Utf8)
        $TepPr = Join-Path $Thang 'pr.md'
        [IO.File]::WriteAllText($TepPr, ([string]$Kq.than_pr) + "`n`n" + [char]::ConvertFromUtf32(0x1F916) +
            " Generated with [Claude Code](https://claude.com/claude-code)`n", $Utf8)
        git add -A -- src public next.config.js
        git commit -q -F $TepMsg
        if ($LASTEXITCODE -ne 0) { throw 'git commit failed' }
        # one retry: a network blip should not cost the week's fixes; the full stderr goes to the log
        foreach ($lan in 1, 2) {
            Lenh git @('push', '-u', 'origin', $Nhanh) | Out-Null
            if ($LASTEXITCODE -eq 0) { break }
            Ghi-Log "git push try $lan exit ${LASTEXITCODE}: $script:LenhLoi"
            if ($lan -eq 2) { throw 'git push failed twice (stderr above)' }
            Start-Sleep -Seconds 60
        }
        $PrUrl = Lenh gh @('pr', 'create', '--base', $Goc0, '--head', $Nhanh, '--title', ([string]$Kq.tieu_de_pr), '--body-file', $TepPr) | Select-Object -Last 1
        if (-not $PrUrl) { throw "gh pr create failed: $script:LenhLoi" }
        $KetQuaRun.pr = $PrUrl
        Ghi-Log "PR $PrUrl"
        if ($KhongGop) { $KetQuaRun.trang_thai = 'cho-gop'; return }

        # The Vercel preview is the build gate: this repo's GitHub Actions do not start (billing)
        $Den = (Get-Date).AddMinutes(40); $Build = ''
        while ((Get-Date) -lt $Den) {
            Start-Sleep -Seconds 60
            # PS 5.1 ConvertFrom-Json passes a JSON array on as ONE object: ForEach-Object unrolls it, or .state is every check's state
            $V = Lenh gh @('pr', 'checks', $PrUrl, '--json', 'name,state') | ConvertFrom-Json | ForEach-Object { $_ } | Where-Object { $_.name -eq 'Vercel' } | Select-Object -First 1
            if ($V -and $V.state -in 'SUCCESS', 'FAILURE', 'ERROR', 'CANCELLED') { $Build = $V.state; break }
        }
        if ($Build -ne 'SUCCESS') { $KetQuaRun.trang_thai = 'build-hong'; throw "Vercel build: $(if ($Build) { $Build } else { 'timeout' }); PR left open" }
        Lenh gh @('pr', 'merge', $PrUrl, '--merge') | Out-Null
        if ($LASTEXITCODE -ne 0) { $KetQuaRun.trang_thai = 'chua-gop'; throw "gh pr merge failed; PR left open: $script:LenhLoi" }
        $KetQuaRun.gop = $true
        Ghi-Log 'merged'

        # Live site: wait for the production deploy status on the merge commit, then load the home page
        $Sha = (gh pr view $PrUrl --json mergeCommit | ConvertFrom-Json).mergeCommit.oid
        $Ten = (gh repo view --json nameWithOwner | ConvertFrom-Json).nameWithOwner
        $Den = (Get-Date).AddMinutes(20); $Live = ''
        while ((Get-Date) -lt $Den -and -not $Live) {
            Start-Sleep -Seconds 60
            $St = Lenh gh @('api', "repos/$Ten/commits/$Sha/status") | ConvertFrom-Json
            if ($St.state -in 'success', 'failure', 'error') { $Live = $St.state }
        }
        try { $Ok = (Invoke-WebRequest $Url -UseBasicParsing -TimeoutSec 30).StatusCode -eq 200 } catch { $Ok = $false }
        $KetQuaRun.trang_that = if ($Live -eq 'success' -and $Ok) { 'ok' } else { "deploy=$Live home200=$Ok" }
        $KetQuaRun.trang_thai = 'xong'
        Moc-Drift
        Ghi-Log "done: score $($KetQuaRun.diem), $($KetQuaRun.so_muc_sua) fixes, live $($KetQuaRun.trang_that)"
    }
    finally { Pop-Location }
}
catch {
    Ghi-Log "error: $($_.Exception.Message)"
}
finally {
    if ($KetQuaRun) { Ghi-TomTat $KetQuaRun }
    if ((Get-Content $Khoa -ErrorAction SilentlyContinue | Select-Object -First 1) -eq [string]$PID) { Remove-Item $Khoa -ErrorAction SilentlyContinue }
    if ($Wt -and (Test-Path $Wt) -and $KetQuaRun -and $KetQuaRun.trang_thai -in 'xong', 'khong-sua') { Lenh git @('-C', $RepoSite, 'worktree', 'remove', '--force', $Wt) | Out-Null }
}
