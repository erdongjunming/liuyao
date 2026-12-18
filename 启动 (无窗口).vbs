Set objShell = CreateObject("WScript.Shell")
' 六爻算卦 - 真正无窗口启动
' 直接双击此文件启动程序，不会有任何命令窗口闪现

' 切换到程序目录
objShell.CurrentDirectory = "E:\六爻算卦"

' 运行 Python 程序
' 参数说明：0 = 隐藏窗口，False = 不等待程序结束
objShell.Run "python main.py", 0, False
