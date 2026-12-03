# Mở cổng kênh bàn (B44) trong tường lửa Windows của máy chủ, cho máy cùng mạng nội bộ. CHỈ CHỦ MÁY CHẠY, sau khi đồng ý; AI không chạy tệp này.
#
#   Mở cửa sổ PowerShell bằng "Run as administrator", rồi:
#   powershell -NoProfile -ExecutionPolicy Bypass -File cong-cu\mo-cong-ban.ps1            # chỉ mạng Private (mặc định)
#   powershell -NoProfile -ExecutionPolicy Bypass -File cong-cu\mo-cong-ban.ps1 -ChoCaPublic  # thêm mạng Public: chỉ khi chủ cho phép
#   powershell -NoProfile -ExecutionPolicy Bypass -File cong-cu\mo-cong-ban.ps1 -Go           # gỡ hai luật này
#
# Mở đúng một cổng TCP (kênh HTTPS) và cùng số đó cho UDP (bàn dò tìm máy chủ), chỉ nhận máy cùng mạng con (RemoteAddress LocalSubnet).
# Không đổi loại mạng (Private/Public) của máy, không đụng luật nào khác, không mở cổng 8765 của trang điều hành.
# Máy chủ còn tự chặn mọi địa chỉ ngoài 10/8, 172.16/12, 192.168/16 và chỉ bật kênh khi cau-hinh.json có "kenh_ban": "1".
param([int]$Cong = 8766, [switch]$ChoCaPublic, [switch]$Go)
$ErrorActionPreference = 'Stop'
if ($Cong -eq 8765) { 'Cong 8765 la cua trang dieu hanh, khong bao gio mo ra mang.'; exit 1 }
$ten = 'Kenh ban (B44) TCP', 'Kenh ban (B44) UDP'
foreach ($t in $ten) { Get-NetFirewallRule -DisplayName $t -ErrorAction SilentlyContinue | Remove-NetFirewallRule }
if ($Go) { 'Da go luat kenh ban.'; exit 0 }
$mang = if ($ChoCaPublic) { @('Private', 'Public') } else { @('Private') }
New-NetFirewallRule -DisplayName $ten[0] -Direction Inbound -Action Allow -Protocol TCP -LocalPort $Cong -RemoteAddress LocalSubnet -Profile $mang | Out-Null
New-NetFirewallRule -DisplayName $ten[1] -Direction Inbound -Action Allow -Protocol UDP -LocalPort $Cong -RemoteAddress LocalSubnet -Profile $mang | Out-Null
'Da mo cong {0} (TCP, UDP) cho may cung mang con, loai mang: {1}.' -f $Cong, ($mang -join ', ')
$p = (Get-NetConnectionProfile | ForEach-Object { '{0}: {1}' -f $_.Name, $_.NetworkCategory }) -join '; '
'Loai mang hien tai cua may (khong doi): ' + $p
