@echo off
setlocal
chcp 65001 >nul
for %%f in ("build\第六版\00_打开作品.html" "build\00_点击上课.html" "build\lesson\00_课堂演示.html" "build\rehearsal\00_课堂演示.html" "build\classroom\00_课堂演示.html" "build\00_课堂演示.html" "build\00_作品导览.html" "build\index.html") do (
    if exist "%~dp0%%~f" (
        start "" "%~dp0%%~f"
        exit /b
    )
)
echo 当前文件夹没有预先生成的作品。源码包与课堂播放包是分开的。
echo 播放：请完整解压课堂随身包，打开 00_点击上课.html。
echo 自选保存位置的重建结果：打开 中轴_随机后缀\成果\00_课堂演示.html。
echo 重建：请阅读 examples\wuxi\豆包复现.md 或 README.md。
pause
exit /b 1
