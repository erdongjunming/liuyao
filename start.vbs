Set objShell = CreateObject("WScript.Shell")
' 六爻算卦 - 无窗口启动脚本
' 第 2 个参数 0 = 隐藏窗口，False = 异步执行 (不等待程序结束)

' 切换到程序目录
objShell.CurrentDirectory = "E:\六爻算卦"

' 运行 Python 程序 (使用系统 Python)
' 注意：如果双击 run.bat 仍有命令窗口闪现，可直接双击此 vbs 文件启动
objShell.Run "python main.py", 0, False
