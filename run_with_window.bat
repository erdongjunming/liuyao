@echo off
REM 六爻算卦 - 启动脚本 (窗口模式)
REM 双击运行此文件启动程序，会显示命令窗口

chcp 65001 >nul
cd /d %~dp0
python main.py
pause
