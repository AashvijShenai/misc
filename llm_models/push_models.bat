@echo off
setlocal EnableDelayedExpansion

if "%~1"=="" goto :usage
if "%~2"=="" goto :usage

set "TARGET=%~1"
set "SRC=%~2"
set "REMOTE_DIR=%~3"
if "%REMOTE_DIR%"=="" set "REMOTE_DIR=/data/potato/models"

if "%SRC:~-1%"=="\" if not "%SRC:~-2%"==":\" set "SRC=%SRC:~0,-1%"
if "%REMOTE_DIR:~-1%"=="/" set "REMOTE_DIR=%REMOTE_DIR:~0,-1%"

if not exist "%SRC%" (
  echo ERROR: Path not found: "%SRC%"
  exit /b 1
)

echo === Connecting to %TARGET% ===
adb connect %TARGET%
echo.

echo === Preparing %REMOTE_DIR% on %TARGET% ===
adb -s %TARGET% shell "su 0 mkdir -p '%REMOTE_DIR%' && su 0 chmod 777 '%REMOTE_DIR%'"
if errorlevel 1 (
  echo ERROR: Could not reach %TARGET% or prepare %REMOTE_DIR%.
  echo Check that Wireless Debugging IP:PORT is current and try again.
  exit /b 1
)

echo === Storage before push ===
adb -s %TARGET% shell "df -h /data"
echo.

set FOUND=0
set PUSHED=0
set SKIPPED=0
set FAILED=0

set IS_DIR=0
pushd "%SRC%" 2>nul && (
  popd
  set IS_DIR=1
)

if "%IS_DIR%"=="1" (
  echo === Scanning "%SRC%" for *.gguf files ===
  for /r "%SRC%" %%F in (*.gguf) do (
    set /a FOUND+=1
    call :push_one "%%~fF" "%%~nxF" "%%~zF"
  )
) else (
  for %%F in ("%SRC%") do (
    set /a FOUND+=1
    call :push_one "%%~fF" "%%~nxF" "%%~zF"
  )
)

echo.
if %FOUND%==0 (
  echo No .gguf files found in "%SRC%".
  exit /b 1
)

echo === Summary ===
echo Found: %FOUND% ^| Pushed: %PUSHED% ^| Skipped: %SKIPPED% ^| Failed: %FAILED%
echo.
echo === Models currently on device ===
adb -s %TARGET% shell "ls -lh '%REMOTE_DIR%'"
echo.
echo === Storage after push ===
adb -s %TARGET% shell "df -h /data"

if not %FAILED%==0 exit /b 1
exit /b 0

:push_one
set "LOCAL_FILE=%~1"
set "FILE_NAME=%~2"
set "LOCAL_SIZE=%~3"
set "REMOTE_FILE=%REMOTE_DIR%/%FILE_NAME%"
set "REMOTE_SIZE="

for /f "usebackq tokens=1" %%S in (`adb -s %TARGET% shell "su 0 stat -c %%s '%REMOTE_FILE%' 2>/dev/null"`) do set "REMOTE_SIZE=%%S"

if "!REMOTE_SIZE!"=="!LOCAL_SIZE!" (
  echo [SKIP] !FILE_NAME! - already exists [!LOCAL_SIZE! bytes]
  set /a SKIPPED+=1
  exit /b 0
)

if not "!REMOTE_SIZE!"=="" (
  echo [RE-PUSH] !FILE_NAME! - size mismatch [remote=!REMOTE_SIZE! vs local=!LOCAL_SIZE! bytes], replacing partial file...
  adb -s %TARGET% shell "su 0 rm -f '%REMOTE_FILE%'"
) else (
  echo [PUSH] !FILE_NAME! [!LOCAL_SIZE! bytes]
)

adb -s %TARGET% push "!LOCAL_FILE!" "!REMOTE_FILE!"
if errorlevel 1 (
  echo [FAIL] Failed to push !FILE_NAME!
  set /a FAILED+=1
  exit /b 1
)

set /a PUSHED+=1
exit /b 0

:usage
echo Usage: llm_models\push_models.bat ^<IP:PORT^> ^<local_dir_or_gguf_file^> [remote_dir]
echo Examples:
echo   llm_models\push_models.bat 192.168.0.8:43387 D:\models
echo   llm_models\push_models.bat 192.168.0.8:43387 D:\models\Qwen3.5-35B-A3B-UD-Q4_K_XL.gguf
exit /b 1
