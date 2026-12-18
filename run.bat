@echo off
REM ========================================
REM   六爻算卦 v1.0 - 启动脚本
REM ========================================
REM 双击运行此文件启动程序
REM 
REM 启动方式说明：
REM - 使用 VBScript 无窗口启动 Python GUI 程序
REM - 命令窗口会短暂闪现 (小于 1 秒) 后自动关闭
REM - GUI 程序窗口会正常显示
REM ========================================

cd /d %~dp0

REM 使用 VBScript 无窗口启动 Python GUI 程序
start "" wscript.exe "start.vbs"

REM 立即关闭本命令窗口
exit
