@echo off
chcp 65001 >nul
cd /d "%~dp0"
title VPetTool - VPet 桌宠自动化

where python >nul 2>nul
if errorlevel 1 (
    echo [错误] 未检测到 Python，请先安装 Python 3.9 及以上版本，并勾选 "Add to PATH"。
    echo 也可直接双击 VPetTool.exe 运行图形界面，无需 Python。
    pause
    exit /b 1
)

echo ============================================
echo   VPetTool  VPet 桌宠自动化脚本
echo ============================================
echo   请先确认 VPet 桌宠已经启动！
echo.
echo   [1] 全自动（吃药 + 买药 + 文案工作 + 循环）
echo   [2] 仅吃药
echo   [3] 仅买药
echo   [4] 仅开始文案工作
echo   [5] 打开图形界面（推荐）
echo   [0] 退出
echo.
set /p choice=请输入序号后回车: 

if "%choice%"=="1" goto auto
if "%choice%"=="2" goto medicine
if "%choice%"=="3" goto buy
if "%choice%"=="4" goto work
if "%choice%"=="5" goto gui
if "%choice%"=="0" goto end
echo 无效输入，请重新运行。
pause
goto end

:auto
python main.py auto
goto end

:medicine
python main.py take-medicine
goto end

:buy
python main.py buy-drugs
goto end

:work
python main.py work
goto end

:gui
python main.py
goto end

:end
echo.
echo 脚本已结束。
pause
