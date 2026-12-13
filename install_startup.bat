@echo off
set "APP=%~dp0Run_LifeOS.bat"
set "STARTUP=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut('%STARTUP%\LifeOS.lnk'); $s.TargetPath='%APP%'; $s.WorkingDirectory='%~dp0'; $s.WindowStyle=7; $s.Save()"
echo LifeOS will start when you sign in to Windows.
pause
