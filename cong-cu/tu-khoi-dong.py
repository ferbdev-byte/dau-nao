# -*- coding: utf-8 -*-
"""Trung tâm tự chạy cùng Windows, không cần ai đăng nhập và không bật tự động đăng nhập tài khoản quản trị.

    python cong-cu\\tu-khoi-dong.py cai      (hay bấm đúp cong-cu\\Cai-tu-khoi-dong.cmd)
        Đăng ký tác vụ "Bao Long\\Trung tam" trong Task Scheduler, chạy bằng chính tài khoản đang đăng nhập, quyền thường (không nâng quyền),
        khi Windows khởi động (chờ 1 phút) và lặp lại mỗi 5 phút. Mỗi lần chạy (lệnh "chay" dưới đây):
        - Syncthing chưa chạy thì bật bằng stctl.exe --start của bộ cài Syncthing (không chờ); đang chạy thì thôi;
        - chạy lính canh van-phong\\canh-gac.pyw. Lính canh chỉ chạy một bản (khoá cổng 127.0.0.1:8764): đã có lính canh thì bản mới thoát
          ngay; lính canh dựng lại máy chủ khi máy chủ không trả lời. Đăng xuất Windows làm tắt những gì chạy trong phiên đó: tối đa 5 phút sau
          tác vụ dựng lại trong phiên nền.
        "Chạy dù có ai đăng nhập hay không" cần mật khẩu Windows của tài khoản này: schtasks hỏi MỘT LẦN ngay trong cửa sổ (gõ không hiện chữ).
        Windows tự cất mật khẩu đó cho Task Scheduler; tệp này không đọc, không ghi, không in nó ra. Cần mật khẩu (không dùng kiểu "không lưu mật
        khẩu") vì máy chủ dùng Git Credential Manager để tự cập nhật, thứ chỉ mở được trong phiên có mật khẩu. Đổi mật khẩu Windows thì chạy lại.
        Lối tắt cũ trong thư mục Startup và tác vụ "Start Syncthing at logon" vẫn giữ: tác vụ này hỏng thì lúc đăng nhập mọi thứ vẫn bật như trước.
    python cong-cu\\tu-khoi-dong.py kiem     tác vụ có chưa, lần chạy gần nhất, lần kế tiếp
    python cong-cu\\tu-khoi-dong.py go       xoá tác vụ (máy chủ đang chạy không bị dừng)

Khi máy chủ chạy từ tác vụ này (phiên nền của Windows), các nút "mở thư mục trên máy host" không hiện được cửa sổ: trang báo đường dẫn để mở
bằng File Explorer. Máy tự bật lại khi có điện: phần cứng, xem docs/HUONG-DAN-TU-KHOI-DONG.md."""
import os
import runpy
import subprocess
import sys
import tempfile

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CANH_GAC = os.path.join(GOC, 'van-phong', 'canh-gac.pyw')
TEP = os.path.abspath(__file__)
TEN = 'Bao Long\\Trung tam'
AN = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


def pythonw():
    p = os.path.join(os.path.dirname(sys.executable), 'pythonw.exe')
    return p if os.path.isfile(p) else sys.executable


def stctl():
    """Lệnh bật Syncthing của bộ cài Syncthing cho Windows (bộ cài này đặt tác vụ "Start Syncthing at logon"). Không có thì trả ''."""
    p = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Programs', 'Syncthing', 'stctl.exe')
    return p if os.path.isfile(p) else ''


def nguoi():
    return '%s\\%s' % (os.environ.get('USERDOMAIN', ''), os.environ.get('USERNAME', ''))


def _x(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def xml(ai, chay, tep):
    """Định nghĩa tác vụ: khởi động Windows (chờ 1 phút) và lặp mỗi 5 phút; mật khẩu (Password) để chạy khi chưa ai đăng nhập; quyền thường;
    không chạy chồng; không giới hạn thời gian chạy; chạy cả khi dùng pin; không có mật khẩu nào trong tệp này."""
    return '''<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.4" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>Bao Long Scrap: bat Syncthing va linh canh cua trung tam khi Windows khoi dong va moi 5 phut (chi mot ban). Cai bang cong-cu\\tu-khoi-dong.py.</Description>
  </RegistrationInfo>
  <Triggers>
    <BootTrigger><Enabled>true</Enabled><Delay>PT1M</Delay></BootTrigger>
    <TimeTrigger>
      <StartBoundary>2026-01-01T00:00:00</StartBoundary><Enabled>true</Enabled>
      <Repetition><Interval>PT5M</Interval><StopAtDurationEnd>false</StopAtDurationEnd></Repetition>
    </TimeTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author"><UserId>%s</UserId><LogonType>Password</LogonType><RunLevel>LeastPrivilege</RunLevel></Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <AllowHardTerminate>true</AllowHardTerminate>
    <StartWhenAvailable>true</StartWhenAvailable>
    <RunOnlyIfNetworkAvailable>false</RunOnlyIfNetworkAvailable>
    <IdleSettings><StopOnIdleEnd>false</StopOnIdleEnd><RestartOnIdle>false</RestartOnIdle></IdleSettings>
    <AllowStartOnDemand>true</AllowStartOnDemand>
    <Enabled>true</Enabled>
    <Hidden>false</Hidden>
    <RunOnlyIfIdle>false</RunOnlyIfIdle>
    <WakeToRun>false</WakeToRun>
    <ExecutionTimeLimit>PT0S</ExecutionTimeLimit>
    <Priority>7</Priority>
  </Settings>
  <Actions Context="Author">
    <Exec><Command>%s</Command><Arguments>"%s" chay</Arguments><WorkingDirectory>%s</WorkingDirectory></Exec>
  </Actions>
</Task>
''' % (_x(ai), _x(chay), _x(tep), _x(os.path.dirname(CANH_GAC)))


def lenh_cai(tep_xml, ai):
    """schtasks hỏi mật khẩu ngay trong cửa sổ (/RP *): mật khẩu không qua dòng lệnh, không qua tệp."""
    return ['schtasks', '/Create', '/TN', TEN, '/XML', tep_xml, '/RU', ai, '/RP', '*', '/F']


def co_syncthing():
    r = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq syncthing.exe', '/NH', '/FO', 'CSV'], stdout=subprocess.PIPE,
                       stderr=subprocess.DEVNULL, creationflags=AN)
    return b'syncthing.exe' in r.stdout.lower()


def chay(bat=subprocess.Popen, co=co_syncthing, canh_gac=lambda: runpy.run_path(CANH_GAC, run_name='__main__')):
    """Việc của tác vụ: Syncthing chưa chạy thì bật (không chờ), rồi chạy lính canh ngay trong tiến trình này (một bản, chạy mãi)."""
    s = stctl()
    if s and not co():
        try:
            bat([s, '--start'], close_fds=True, creationflags=AN | getattr(subprocess, 'DETACHED_PROCESS', 0))
        except OSError:
            pass
    os.chdir(os.path.dirname(CANH_GAC))
    canh_gac()


def cai():
    if not os.path.isfile(CANH_GAC):
        sys.exit('Không thấy %s. Chạy lệnh này trong thư mục _DAU-NAO của máy chủ.' % CANH_GAC)
    ai = nguoi()
    if ai.endswith('\\'):
        sys.exit('Không biết tài khoản đang đăng nhập (USERNAME trống).')
    d = tempfile.mkdtemp(prefix='tu-khoi-dong-')
    p = os.path.join(d, 'tac-vu.xml')
    with open(p, 'w', encoding='utf-16') as f:
        f.write(xml(ai, pythonw(), TEP))
    print('Đăng ký tác vụ "%s" chạy bằng %s (quyền thường).' % (TEN, ai))
    print('Syncthing: %s.' % ('tác vụ bật bằng ' + stctl() + ' khi chưa chạy' if stctl() else 'không thấy stctl.exe, Syncthing vẫn chỉ bật khi đăng nhập'))
    print('Windows sẽ hỏi mật khẩu Windows của tài khoản này: gõ rồi Enter (chữ không hiện ra). Mật khẩu do Windows giữ, không ghi ra tệp nào.')
    try:
        r = subprocess.run(lenh_cai(p, ai))
    finally:
        os.remove(p)
        os.rmdir(d)
    if r.returncode != 0:
        sys.exit('Chưa đăng ký được (mã %d). Sai mật khẩu thì chạy lại. Báo "Access is denied" thì bấm chuột phải Cai-tu-khoi-dong.cmd → '
                 'Run as administrator.' % r.returncode)
    kiem()


def kiem():
    r = subprocess.run(['schtasks', '/Query', '/TN', TEN, '/V', '/FO', 'LIST'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode != 0:
        print('Chưa có tác vụ "%s": máy chủ chỉ tự chạy khi có người đăng nhập Windows.' % TEN)
        return 1
    giu = ('TaskName', 'Status', 'Logon Mode', 'Run As User', 'Last Run Time', 'Last Result', 'Next Run Time', 'Task To Run', 'Scheduled Task State')
    for dong in r.stdout.decode(errors='replace').splitlines():
        if dong.split(':', 1)[0].strip() in giu:
            print(dong.strip())
    return 0


def go():
    return subprocess.run(['schtasks', '/Delete', '/TN', TEN, '/F']).returncode


if __name__ == '__main__':
    viec = (sys.argv[1:] or [''])[0]
    if viec == 'chay':
        chay()
    elif viec == 'cai':
        cai()
    elif viec == 'kiem':
        sys.exit(kiem())
    elif viec == 'go':
        sys.exit(go())
    else:
        sys.exit(__doc__)
