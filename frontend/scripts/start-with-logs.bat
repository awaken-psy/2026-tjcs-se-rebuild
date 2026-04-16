@echo off
REM 前端启动脚本 - 带日志记录
REM 用法：start-with-logs.bat

echo ========================================
echo 前端开发服务器启动中...
echo ========================================
echo.

REM 创建日志目录
if not exist "logs" mkdir logs

REM 生成日志文件名（按时间）
for /f "tokens=1-6 delims=/ " %%a in ('date /t') do (set date=%%a-%%b-%%c)
for /f "tokens=1-3 delims=:." %%a in ('time /t') do (set time=%%a-%%b-%%c)
set LOG_FILE=logs\app-%date%-%time%.log

echo 日志文件: %LOG_FILE%
echo ========================================
echo.

REM 启动前端服务，同时输出到终端和日志文件
powershell -Command "& { npm start | Tee-Object -FilePath '%LOG_FILE%' }"
