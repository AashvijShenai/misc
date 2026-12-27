# Recommended Local Open-Weights LLM Models (GGUF / `llama.cpp`)

Curated for a **128–144 GB unified-memory multi-node local cluster** (`~98–110 GiB` usable Vulkan VRAM across nodes) focused on:
- **Primary:** Software engineering, automation, 3D printing & parametric CAD (Blender `bpy`, FreeCAD / OpenCascade)
- **Secondary:** Robotics & embedded electronics (firmware, schematics, datasheets, control math) and private offline personal finance / stock analysis

> **Why MoE (Mixture-of-Experts) shines on multi-node LAN clusters:** MoE models spread 30B–122B total parameters across the cluster's RAM while activating only 3B–10B parameters per token, keeping token generation fast even over Wi-Fi RPC sharding.

---

## Core Download Lineup (Late-2026)

| # | Model | Hugging Face Repository (Files Tab) | Recommended Quant & Size | Cluster Footprint | Primary Role |
|---|---|---|---|---|---|
| **0** | **Qwen2.5-Coder-7B-Instruct** *(Smoke Test)* | https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct-GGUF/tree/main | `Q4_K_M` (~4.7 GB) | 1 node | Fast Vulkan / RPC sanity benchmark |
| **1** | **Muse-Glimmer 1.5 (30B)** *(Vision + 1M Context)* | https://huggingface.co/unsloth/Muse-Glimmer-1.5-30B-GGUF/tree/main | `UD-Q4_K_XL` (~16–18 GB) **+ `mmproj` BF16** | 1 × 32 GB node | Visual inspection of 3D renders & prints, PCB schematics/pinouts, financial charts & PDFs; independent Meta-family reviewer |
| **2** | **Qwen3.5-35B-A3B** *(35B MoE, 3B active)* | https://huggingface.co/unsloth/Qwen3.5-35B-A3B-GGUF/tree/main | `UD-Q4_K_XL` or `Q4_K_M` (~21–22 GB) | 1 × 32 GB node | Snappy daily driver for Python, Blender `bpy`, ESP32/STM32 firmware, PID/motor math, quick finance scripts |
| **3** | **Devstral-Small-2-24B (2512)** *(24B Dense Agent)* | https://huggingface.co/unsloth/Devstral-Small-2-24B-Instruct-2512-GGUF/tree/main | `Q4_K_M` (~14.3 GB) | 1 × 32 GB node | Agentic multi-file coding, tool calling (VS Code Cline / Continue), independent Mistral-family adversarial code reviewer |
| **4** | **Qwen3-Coder-Next** *(~80B Coding MoE)* | https://huggingface.co/unsloth/Qwen3-Coder-Next-GGUF/tree/main *(mirror: https://huggingface.co/bartowski/Qwen_Qwen3-Coder-Next-GGUF/tree/main)* | `Q4_K_M` (~46–48 GB) | 2–3 nodes (sharded) | Heavyweight coding, complex OpenCascade/FreeCAD geometry scripts, robotics stacks, Python backtesting |
| **5** | **Qwen3.5-122B-A10B** *(122B MoE, 10B active)* | https://huggingface.co/unsloth/Qwen3.5-122B-A10B-GGUF/tree/main | `UD-Q4_K_XL` or `Q4_K_M` (~70–74 GB, download all split parts) | 4–6 nodes (sharded) | Flagship reasoning brain for 200-page MCU datasheets, 10-K/annual financial filings, robotics kinematics, complex architecture |
| *(Opt)* | **Gemma 4 26B-A4B** *(26B MoE, 4B active)* | https://huggingface.co/unsloth/gemma-4-26B-A4B-it-GGUF/tree/main | `Q4_K_M` (~15–16 GB) | 1 × 32 GB node | Ultra-fast STEM / electronics / finance quick lookup & 3rd-family peer reviewer |

---

## Independent Adversarial Reviewer Pairings (Cross-Family)

Running two **different model families** prevents blind-spot agreement:
- **Coding / CAD / Firmware:** Author = `Qwen3-Coder-Next` → Adversarial Principal Reviewer = `Devstral-Small-2-24B` *(or `Muse-Glimmer-1.5` for visual render checks)*
- **Robotics / Electronics / Finance:** Author = `Qwen3.5-122B-A10B` → Adversarial Principal Reviewer = `Muse-Glimmer-1.5-30B` *(or `Gemma-4-26B-A4B`)*

---

## Practical Download & Quantization Rules
1. **Stick to `Q4_K_M` or Unsloth `UD-Q4_K_XL`:** Avoid `Q2`/`Q3` for coding, CAD dimensions, circuit specs, and financial calculations.
2. **Split GGUF files (`*-00001-of-00002.gguf`):** Models over 50 GB are split into multiple parts on Hugging Face — download **all parts** into the same folder and pass the `00001` file to `llama-server`.
3. **Multimodal models (`Muse-Glimmer-1.5`):** Download the matching `mmproj` file alongside the main GGUF and launch `llama-server` with `--jinja --mmproj <mmproj_file>`.
4. **Offline Finance Rule:** Use local LLMs to parse private CSVs/PDFs and **generate Python scripts** (`pandas` / `numpy`) for exact arithmetic rather than trusting raw mental math.
5. **Models skipped for 128–144 GB RAM:** Ultra-massive 500B–750B+ MoE checkpoints (e.g., DeepSeek-V4.1-Flash at ~233 GB for 1-bit / ~300–500 GB for 2–4 bit) exceed 144 GB RAM and require 256–384 GB+ clusters.

---

## Adreno Vulkan Fix & Quick Server Launch

On Qualcomm Adreno Vulkan drivers:
- Runtime `shaderc` codegen (`codegen: on`) + `int dot: 1` causes `ggml_vulkan: device lost on Vulkan0`.
- Leaving Flash Attention / `int dot` / `fp16` / shader fusion enabled on Adreno can also overflow logits to `NaN` (causing endless punctuation gibberish from tokens `0..39`).
- `start_llm.bat` defaults to the verified safe Adreno Vulkan set (`GGML_VK_DISABLE_CODEGEN=1 GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1 GGML_VK_DISABLE_F16=1 GGML_VK_DISABLE_FUSION=1 GGML_VK_DISABLE_COOPMAT=1` + `--flash-attn off -b 512 -ub 128`), and `test_vulkan_output.bat` tests real English prompt output across flag subsets to find the fastest clean config per GPU.

### Push Downloaded Models (`push_models.bat`)

Push a whole folder of downloaded `.gguf` files (including split models in subfolders) or a single `.gguf` file into `/data/potato/models`, automatically skipping files that already exist with matching byte size and replacing interrupted partial uploads:

```cmd
:: Push every .gguf inside a folder (recursive, skips matching sizes)
llm_models\push_models.bat 192.168.0.8:<PORT> D:\models

:: Push a single .gguf file
llm_models\push_models.bat 192.168.0.8:<PORT> D:\models\Qwen3.5-35B-A3B-UD-Q4_K_XL.gguf
```

### One-Command Launcher (`start_llm.bat`)

Run from Windows (replace `<IP>:<PORT>` with your device's ADB address):

```cmd
:: Start default smoke-test model (Qwen2.5-Coder-7B) on Vulkan :18080
llm_models\start_llm.bat 192.168.0.8:<PORT>

:: Start any other downloaded GGUF model
llm_models\start_llm.bat 192.168.0.8:<PORT> /data/potato/models/<model.gguf>

:: Start a vision/multimodal model with mmproj
llm_models\start_llm.bat 192.168.0.8:<PORT> /data/potato/models/<model.gguf> /data/potato/models/<mmproj.gguf>

:: Tail logs or stop the server
llm_models\start_llm.bat 192.168.0.8:<PORT> logs
llm_models\start_llm.bat 192.168.0.8:<PORT> stop
```

Then open **`http://192.168.0.8:18080`** in your browser for the built-in chat UI, or point VS Code (Continue / Cline / Roo Code) at **`http://192.168.0.8:18080/v1`**.

### Vulkan Diagnostic Script (`test_vulkan.bat`)

If you bring up a new GPU/driver and want to benchmark `GGML_VK_*` workarounds:

```cmd
llm_models\test_vulkan.bat 192.168.0.8:<PORT>
```
