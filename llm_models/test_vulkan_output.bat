@echo off
setlocal EnableDelayedExpansion

if "%~1"=="" (
  echo Usage: llm_models\test_vulkan_output.bat ^<IP:PORT^> [model_path]
  echo Example: llm_models\test_vulkan_output.bat 192.168.0.8:5555
  exit /b 1
)

set "TARGET=%~1"
for /f "tokens=1 delims=:" %%A in ("%TARGET%") do set "HOST_IP=%%A"
set "MODEL=%~2"
if "%MODEL%"=="" set "MODEL=/data/potato/models/Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf"

set "PAYLOAD=%TEMP%\vk_test_prompt.json"
> "%PAYLOAD%" echo {"model":"test","max_tokens":24,"temperature":0,"messages":[{"role":"user","content":"What is 2+2? Answer in one short sentence."}]}

echo === Connecting to %TARGET% ===
adb connect %TARGET%
echo.

call :run_case "[1/5] DISABLE_CODEGEN + --flash-attn off" "GGML_VK_DISABLE_CODEGEN=1" "-ngl 99 --flash-attn off"
call :run_case "[2/5] + DISABLE_INTEGER_DOT_PRODUCT" "GGML_VK_DISABLE_CODEGEN=1 GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1" "-ngl 99 --flash-attn off"
call :run_case "[3/5] + DISABLE_F16" "GGML_VK_DISABLE_CODEGEN=1 GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1 GGML_VK_DISABLE_F16=1" "-ngl 99 --flash-attn off"
call :run_case "[4/5] + DISABLE_FUSION + DISABLE_COOPMAT (Full Safe Vulkan)" "GGML_VK_DISABLE_CODEGEN=1 GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1 GGML_VK_DISABLE_F16=1 GGML_VK_DISABLE_FUSION=1 GGML_VK_DISABLE_COOPMAT=1" "-ngl 99 --flash-attn off"
call :run_case "[5/5] CPU-Only Control (-ngl 0)" "" "-ngl 0"

echo === Stopping test llama-server ===
adb -s %TARGET% shell "su 0 sh -c 'pkill -x llama-server 2>/dev/null || true'"
del /q "%PAYLOAD%" 2>nul
echo === Done! Check which case returned clean English ("4") instead of NaN punctuation. ===
exit /b 0

:run_case
set "LABEL=%~1"
set "ENVVARS=%~2"
set "FLAGS=%~3"
echo ============================================================
echo %LABEL%
echo ============================================================
adb -s %TARGET% shell "su 0 sh -c 'mkdir -p /data/potato/state; pkill -x llama-server 2>/dev/null || true'"
if "%ENVVARS%"=="" (
  adb -s %TARGET% shell "su 0 sh -c 'nohup /product/bin/llama-server -m %MODEL% --host 0.0.0.0 --port 18080 %FLAGS% -c 2048 -b 512 -ub 128 </dev/null >/data/potato/state/worker.log 2>&1 & sleep 1'"
) else (
  adb -s %TARGET% shell "su 0 sh -c 'nohup env %ENVVARS% /product/bin/llama-server -m %MODEL% --host 0.0.0.0 --port 18080 %FLAGS% -c 2048 -b 512 -ub 128 </dev/null >/data/potato/state/worker.log 2>&1 & sleep 1'"
)
timeout /t 8 /nobreak >nul
curl.exe -s --max-time 45 -H "Content-Type: application/json" -d @"%PAYLOAD%" http://%HOST_IP%:18080/v1/chat/completions
echo.
echo.
exit /b 0
