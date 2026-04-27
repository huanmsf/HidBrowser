@echo off
cd /d "%~dp0"

rem 未 pip install -e . 时仍可从源码运行
set "PYTHONPATH=%CD%\src"

rem start 分离进程：窗口立即关闭；pythonw 无控制台（GUI）
where pythonw.exe >nul 2>nul && (
  start "" pythonw.exe -m hidbrowser %*
  exit /b 0
)
where py.exe >nul 2>nul && (
  start "" py.exe -3w -m hidbrowser %*
  exit /b 0
)

echo Not found: pythonw.exe or py.exe in PATH.
exit /b 1
