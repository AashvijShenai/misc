@echo off
setlocal
if "%~1"=="" (
  echo Usage: llm_models\test_vulkan.bat ^<IP:PORT^> [model_path]
  echo Example: llm_models\test_vulkan.bat 192.168.0.8:39133
  exit /b 1
)
set TARGET=%~1
set MODEL=%~2
if "%MODEL%"=="" set MODEL=/data/potato/models/Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf

echo === Connecting to %TARGET% ===
adb connect %TARGET%
echo.

echo === [1/6] GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1 ===
adb -s %TARGET% shell "su 0 sh -c 'GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1 /product/bin/llama-bench -m %MODEL% -ngl 99 -b 128 -ub 64 -p 32 -n 16 2>&1'"
echo.

echo === [2/6] GGML_VK_DISABLE_CODEGEN=1 ===
adb -s %TARGET% shell "su 0 sh -c 'GGML_VK_DISABLE_CODEGEN=1 /product/bin/llama-bench -m %MODEL% -ngl 99 -b 128 -ub 64 -p 32 -n 16 2>&1'"
echo.

echo === [3/6] DISABLE_INTEGER_DOT_PRODUCT + DISABLE_CODEGEN ===
adb -s %TARGET% shell "su 0 sh -c 'GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1 GGML_VK_DISABLE_CODEGEN=1 /product/bin/llama-bench -m %MODEL% -ngl 99 -b 128 -ub 64 -p 32 -n 16 2>&1'"
echo.

echo === [4/6] + DISABLE_F16 + DISABLE_FUSION ===
adb -s %TARGET% shell "su 0 sh -c 'GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1 GGML_VK_DISABLE_CODEGEN=1 GGML_VK_DISABLE_F16=1 GGML_VK_DISABLE_FUSION=1 /product/bin/llama-bench -m %MODEL% -ngl 99 -b 128 -ub 64 -p 32 -n 16 2>&1'"
echo.

echo === [5/6] + MAX_NODES_PER_SUBMIT=8 + SERIALIZE + DISABLE_ASYNC ===
adb -s %TARGET% shell "su 0 sh -c 'GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1 GGML_VK_DISABLE_CODEGEN=1 GGML_VK_DISABLE_F16=1 GGML_VK_DISABLE_FUSION=1 GGML_VK_MAX_NODES_PER_SUBMIT=8 GGML_VK_SERIALIZE_SUBMISSIONS=1 GGML_VK_DISABLE_ASYNC=1 /product/bin/llama-bench -m %MODEL% -ngl 99 -b 128 -ub 64 -p 32 -n 16 2>&1'"
echo.

echo === [6/6] PREFER_HOST_MEMORY + DISABLE_INTEGER_DOT_PRODUCT + DISABLE_CODEGEN ===
adb -s %TARGET% shell "su 0 sh -c 'GGML_VK_PREFER_HOST_MEMORY=1 GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1 GGML_VK_DISABLE_CODEGEN=1 /product/bin/llama-bench -m %MODEL% -ngl 99 -b 128 -ub 64 -p 32 -n 16 2>&1'"
echo.
echo === Done! Check which test printed t/s instead of device lost. ===
