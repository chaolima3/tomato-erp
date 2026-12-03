@echo off
chcp 936 >nul

REM ˫������ʱ�����´������� cmd /k �������У��������ʱ����һ������
if /i "%~1"=="--run" goto :main
if /i "%~1"=="--lan" (
  start "���ѹ�����ֲ����ϵͳ" cmd /k ""%~f0" --run --lan"
  exit /b
)
start "���ѹ�����ֲ����ϵͳ" cmd /k ""%~f0" --run"
exit /b

:main
setlocal
title ���ѹ�����ֲ����ϵͳ
cd /d "%~dp0"
set PYTHONUTF8=1

echo ============================================
echo   ���ѹ�����ֲ����ϵͳ��FastAPI + Vue3��
echo ============================================

where python >nul 2>nul
if errorlevel 1 (
  echo [����] δ�ҵ� python���밲װ Python 3.10+ ������ PATH��
  pause
  exit /b 1
)

if not exist "backend\.venv\Scripts\python.exe" (
  echo [1/3] Creating backend\.venv...
  python -m venv backend\.venv
  if errorlevel 1 (
    echo [ERROR] Failed to create backend\.venv. Install Python venv support.
    pause
    exit /b 1
  )
)
set "PY=%~dp0backend\.venv\Scripts\python.exe"
"%PY%" -c "import fastapi, uvicorn, jwt, bcrypt" >nul 2>nul
if errorlevel 1 (
  echo [1/3] Installing backend dependencies...
  "%PY%" -m pip install -r backend\requirements.txt
  if errorlevel 1 (
    echo [ERROR] Dependency installation failed.
    pause
    exit /b 1
  )
) else (
  echo [1/3] Backend dependencies ready.
)

if not exist "frontend\dist\index.html" (
  where npm >nul 2>nul
  if errorlevel 1 (
    echo [����] ȱ�� frontend\dist����δ�ҵ� npm���޷�����ǰ�ˡ�
    pause
    exit /b 1
  )
  echo [2/3] ����ǰ��...
  pushd frontend
  if not exist node_modules call npm install
  call npm run build
  if errorlevel 1 (
    popd
    echo [����] ǰ�˹���ʧ�ܡ�
    pause
    exit /b 1
  )
  popd
) else (
  echo [2/3] ǰ�˹��������Ѵ���
)

python -c "import socket,sys; s=socket.socket(); s.settimeout(0.5); sys.exit(0 if s.connect_ex(('127.0.0.1',8000))==0 else 1)"
if not errorlevel 1 (
  echo.
  echo [����] 8000 �˿��ѱ�ռ�ã���������һ�������ķ��������С�
  echo ���ȹر�ռ�ó��򣬻���������������� python.exe �����ԡ�
  echo.
  powershell -NoProfile -Command "Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue | Select-Object LocalAddress,LocalPort,State,OwningProcess | Format-Table"
  pause
  exit /b 1
)

echo [3/3] ��������http://127.0.0.1:8000
echo     �� Ctrl + C ֹͣ����
echo     �����ֻ�/���������ʣ������� add_firewall_rule.bat��
echo     ��ִ�� start.bat --lan���������� 0.0.0.0��������ʹ�ã�
echo ============================================
start "" /b cmd /c "ping -n 7 127.0.0.1 >nul & explorer http://127.0.0.1:8000"

cd /d "%~dp0backend"
if /i "%~2"=="--lan" (
  echo [����] ���ڼ��� 0.0.0.0��ͬ�����豸�ɷ��ʣ������ڹ��� WiFi ʹ��
  "%PY%" -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --no-access-log
) else (
  "%PY%" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
)

echo.
echo ������ֹͣ���˳��� %errorlevel%����
pause
endlocal
