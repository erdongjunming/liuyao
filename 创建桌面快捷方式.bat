@echo off
REM 创建桌面快捷方式脚本
REM 在 Windows 上双击运行此脚本

set "TARGET=E:\六爻算卦\main.py"
set "DESKTOP=%USERPROFILE%\Desktop"

REM 创建快捷方式
powershell -Command "$WshShell = New-Object -ComObject WScript.Shell; $Shortcut = $WshShell.CreateShortcut('%DESKTOP%\六爻算卦.lnk'); $Shortcut.TargetPath = 'C:\Windows\System32\cmd.exe'; $Shortcut.Arguments = '/c cd /d E:\六爻算卦 && python main.py && pause'; $Shortcut.WorkingDirectory = 'E:\六爻算卦'; $Shortcut.IconLocation = '%SystemRoot%\System32\shell32.dll,13'; $Shortcut.Description = '六爻算卦 - 传统周易占卜系统'; $Shortcut.Save()"

echo.
echo ========================================
echo   ✅ 六爻算卦 快捷方式已创建到桌面！
echo ========================================
echo.
echo 使用方法：
echo   1. 在桌面找到 "六爻算卦" 图标
echo   2. 双击运行
echo.
pause
