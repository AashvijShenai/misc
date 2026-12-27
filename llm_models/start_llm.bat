@echo off
setlocal
if "%~1"=="" (
  echo Usage: llm_models\start_llm.bat ^<IP:PORT^> [model_path ^| cpu ^| logs ^| stop] [mmproj_or_model_path]
  echo Examples:
  echo   llm_models\start_llm.bat 192.168.0.8:5555
  echo   llm_models\start_llm.bat 192.168.0.8:5555 /data/potato/models/Qwen3.5-35B-A3B-UD-Q4_K_XL.gguf
  echo   llm_models\start_llm.bat 192.168.0.8:5555 /data/potato/models/Muse-Glimmer.gguf /data/potato/models/mmproj-BF16.gguf
  echo   llm_models\start_llm.bat 192.168.0.8:5555 cpu
  echo   llm_models\start_llm.bat 192.168.0.8:5555 logs
  echo   llm_models\start_llm.bat 192.168.0.8:5555 stop
  exit /b 1
)

set TARGET=%~1
for /f "tokens=1 delims=:" %%A in ("%TARGET%") do set HOST_IP=%%A
set ARG2=%~2
set ARG3=%~3

echo === Connecting to %TARGET% ===
adb connect %TARGET%
echo.

if /i "%ARG2%"=="logs" (
  echo === Tail of /data/potato/state/worker.log ===
  adb -s %TARGET% shell "su 0 tail -n 40 /data/potato/state/worker.log"
  exit /b %errorlevel%
)

if /i "%ARG2%"=="stop" (
  echo === Stopping llama-server on %TARGET% ===
  adb -s %TARGET% shell "su 0 sh -c 'pkill -x llama-server 2>/dev/null || true'"
  echo Done.
  exit /b 0
)

set USE_CPU=0
if /i "%ARG2%"=="cpu" (
  set USE_CPU=1
  set MODEL=%ARG3%
  set MMPROJ=
) else (
  set MODEL=%ARG2%
  set MMPROJ=%ARG3%
)
if "%MODEL%"=="" set MODEL=/data/potato/models/Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf

set EXTRA_ARGS=
if not "%MMPROJ%"=="" set EXTRA_ARGS=--jinja --mmproj %MMPROJ%

echo === Stopping any previous llama-server ===
adb -s %TARGET% shell "su 0 sh -c 'mkdir -p /data/potato/state; pkill -x llama-server 2>/dev/null || true'"

if "%USE_CPU%"=="1" (
  echo === Launching llama-server on CPU (-ngl 0) ===
  echo Model: %MODEL%
  adb -s %TARGET% shell "su 0 sh -c 'nohup /product/bin/llama-server -m %MODEL% %EXTRA_ARGS% --host 0.0.0.0 --port 18080 -ngl 0 -c 8192 -b 512 -ub 128 </dev/null >/data/potato/state/worker.log 2>&1 & sleep 1'"
) else (
  echo === Launching llama-server on Vulkan (Safe Adreno Non-NaN Flags) ===
  echo Model: %MODEL%
  if not "%MMPROJ%"=="" echo Vision mmproj: %MMPROJ%
  adb -s %TARGET% shell "su 0 sh -c 'nohup env GGML_VK_DISABLE_CODEGEN=1 GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1 GGML_VK_DISABLE_F16=1 GGML_VK_DISABLE_FUSION=1 GGML_VK_DISABLE_COOPMAT=1 /product/bin/llama-server -m %MODEL% %EXTRA_ARGS% --host 0.0.0.0 --port 18080 -ngl 99 --flash-attn off -c 8192 -b 512 -ub 128 </dev/null >/data/potato/state/worker.log 2>&1 & sleep 1'"
)

echo === Waiting 6s for model to load ===
timeout /t 6 /nobreak >nul

echo === Process check ===
adb -s %TARGET% shell "su 0 sh -c 'pidof llama-server && echo RUNNING || echo NOT_RUNNING'"
echo.
echo === Recent /data/potato/state/worker.log ===
adb -s %TARGET% shell "su 0 tail -n 30 /data/potato/state/worker.log"
echo.
echo === Ready ===
echo Web UI:     http://%HOST_IP%:18080
echo OpenAI API: http://%HOST_IP%:18080/v1
echo Check logs: llm_models\start_llm.bat %TARGET% logs
echo Stop:       llm_models\start_llm.bat %TARGET% stop
