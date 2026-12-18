@echo off
REM 六爻算卦 - 快速启动脚本
REM 双击运行此文件启动程序（无窗口模式）

cd /d %~dp0
start "" "E:\六爻算卦\venv\Scripts\python.exe" "E:\六爻算卦\main.py"
exit
