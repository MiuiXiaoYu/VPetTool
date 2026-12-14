@echo off
chcp 65001 >nul
cd /d "%~dp0"
title VPetTool - VPet 桌宠自动化

echo ============================================
echo   VPetTool  VPet 桌宠自动化脚本
echo ============================================
echo   请先确认 VPet 桌宠已经启动！
echo.
echo   [1] 全自动（吃药 + 买药 + 文案工作 + 循环）
echo   [2] 仅吃药
echo   [3] 仅买药
echo   [4] 仅开始文案工作
echo   [0] 退出
echo.
set /p choice=请输入序号后回车: 

if "%choice%"=="1" goto auto
if "%choice%"=="2" goto medicine
if "%choice%"=="3" goto buy
if "%choice%"=="4" goto work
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

:end
echo.
echo 脚本已结束。
pause
