@echo off
setlocal
chcp 65001 >nul
pushd "%~dp0" || goto location_error
set "PYLAUNCHER_ALLOW_INSTALL="
python -B -c "import sys, tkinter; sys.exit(sys.version_info < (3,11))" >nul 2>&1
if not errorlevel 1 (
    python -B -X utf8 examples\wuxi\doubao.py
) else (
    py -3 -B -X utf8 examples\wuxi\doubao.py
)
if errorlevel 1 (
    echo 启动失败。请检查 Python 3.11 或更高版本、Tcl/Tk 和仓库完整性。
    echo 详见 examples\wuxi\豆包复现.md 。
    pause
    popd
    exit /b 1
)
popd
exit /b 0
:location_error
echo 无法进入项目目录，请完整解压到本机短路径后重试。
pause
exit /b 1
