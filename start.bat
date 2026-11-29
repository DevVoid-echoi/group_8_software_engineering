@echo off
rem Chạy cả backend (cổng 3000) và frontend (cổng 5500) trên Windows.
rem Cách chạy: bấm đúp vào file này, hoặc gõ start.bat trong Command Prompt / PowerShell.
rem Mỗi server mở trong một cửa sổ riêng. Đóng cửa sổ đó (hoặc Ctrl+C trong cửa sổ) để tắt.
chcp 65001 >nul
setlocal
cd /d "%~dp0"

rem ---------- Kiểm tra .env ----------
if not exist "backend\.env" (
    echo Thiếu file backend\.env. Chạy lệnh sau rồi mở file điền thông tin DB và JWT_SECRET:
    echo     copy backend\.env.example backend\.env
    goto :fail
)

rem ---------- Lần đầu: tạo môi trường Python ----------
if not exist "backend\.venv\Scripts\python.exe" (
    echo Lần đầu chạy: tạo môi trường Python và cài thư viện...
    where py >nul 2>nul
    if errorlevel 1 (
        python -m venv backend\.venv
    ) else (
        py -3 -m venv backend\.venv
    )
    if not exist "backend\.venv\Scripts\python.exe" (
        echo Không tạo được môi trường Python. Kiểm tra đã cài Python 3.11+ và tick "Add python.exe to PATH" khi cài.
        goto :fail
    )
)
if not exist "backend\.venv\Scripts\uvicorn.exe" (
    backend\.venv\Scripts\python -m pip install -q -r backend\requirements.txt
    if errorlevel 1 (
        echo Cài thư viện bị lỗi. Kiểm tra kết nối mạng rồi chạy lại.
        goto :fail
    )
)

rem ---------- Backend ----------
netstat -ano | findstr /r /c:":3000 .*LISTENING" >nul
if not errorlevel 1 (
    echo Cổng 3000 đang bị chương trình khác dùng, thường do lần chạy trước chưa tắt.
    echo Đóng cửa sổ "Backend" cũ rồi chạy lại.
    goto :fail
)
start "Backend :3000" /d "%~dp0backend" cmd /k ".venv\Scripts\uvicorn app.main:app --port 3000 --reload"

rem ---------- Frontend ----------
set "FE_URL=http://localhost:5500/pages/login.html"
netstat -ano | findstr /r /c:":5500 .*LISTENING" >nul
if not errorlevel 1 (
    echo Cổng 5500 đã có chương trình khác ^(vd. VS Code Live Server^) nên không chạy frontend nữa.
) else (
    start "Frontend :5500" /d "%~dp0frontend" cmd /k "..\backend\.venv\Scripts\python -m http.server 5500 --bind 127.0.0.1"
)

rem ---------- Chờ backend sẵn sàng rồi mở trình duyệt ----------
echo Đang chờ backend khởi động...
where curl >nul 2>nul || (timeout /t 5 /nobreak >nul & goto :ready)
for /l %%i in (1,1,30) do (
    curl -s http://localhost:3000/api/health >nul 2>nul && goto :ready
    timeout /t 1 /nobreak >nul
)
echo Backend chưa trả lời sau 30 giây. Xem lỗi trong cửa sổ "Backend".
goto :fail

:ready
echo.
echo Backend : http://localhost:3000  (thử API: http://localhost:3000/docs)
echo Frontend: %FE_URL%
echo Muốn tắt: đóng 2 cửa sổ "Backend" và "Frontend".
start "" "%FE_URL%"
pause
exit /b 0

:fail
pause
exit /b 1
