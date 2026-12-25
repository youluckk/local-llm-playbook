# Local LLM Playbook

**English** | **[Français](README.fr.md)** · Full step-by-step guide: **[PLAYBOOK.md](PLAYBOOK.md)** ([FR](PLAYBOOK.fr.md))

**Test, compare, and benchmark local LLMs on your own computer in minutes — zero cloud, zero Python/Node dependencies, 100% verified official models.**

Local LLM Playbook turns any Linux or macOS machine (NVIDIA CUDA, Apple Silicon Metal, Vulkan, or CPU-only) into a turnkey, hardware-aware evaluation workbench with an interactive **Web Dashboard** and a **headless CLI** for SSH users.

---

## Quick Start (2 Commands)

```bash
git clone https://github.com/<your-org>/local-llm-playbook.git
cd local-llm-playbook
./start.sh
```

Open **`http://127.0.0.1:8090`** (or, over **SSH**, open the **LAN / Tailscale URL** printed on startup — `./start.sh` auto-detects SSH, skips desktop browser launch, binds to `0.0.0.0`, and also prints a ready-to-paste `ssh -L 8090:127.0.0.1:8090 ...` tunnel command).

> **SSH & Remote Access Options:**
> ```bash
> ./start.sh                    # Auto-detects SSH -> binds 0.0.0.0 (quit with Ctrl+C, Ctrl+D, or 'q' + Enter)
> ./start.sh --bg               # Start detached in background (survives SSH disconnect)
> ./start.sh stop               # Cleanly stop background dashboard & unload GPU VRAM
> ./start.sh --local-only       # Force 127.0.0.1 even in SSH (use with ssh -L 8090:127.0.0.1:8090)
> ```

Follow the 4 steps in the Dashboard:

1. **Hardware & Engine** — Auto-detects your GPU/Metal/CPU, memory tier, and installs the matching official `ggml-org/llama.cpp` binary in one click.
2. **Verified Models** — Shows **100% verified official models** filtered for your hardware budget. One-click download with automatic `verify_gguf.py` security audit.
3. **Test & Benchmark** — Run automated benchmarks (*Quick ~2 min*, *Standard ~5 min*, *Full ~15 min*), test custom prompts, or chat / compare **Model A vs Model B** side-by-side with live `tok/s` telemetry.
4. **Results & Verdict** — Inspect interactive speed & long-context charts, read your personalized hardware verdict, compare against reference machines, and export shareable **Markdown / HTML / JSON** reports.

> **Prefer the terminal or SSH?** Every workflow is also available via `python3 playbook.py`:
> ```bash
> python3 playbook.py doctor                    # Hardware & tier diagnostic
> python3 playbook.py setup                     # Install official llama.cpp
> python3 playbook.py download qwen3-4b         # Download + SHA-256 verify
> python3 playbook.py bench qwen3-4b --preset quick
> python3 playbook.py chat qwen3-4b             # Live streaming CLI chat
> python3 playbook.py report --format md        # Export Markdown report
> ```

---

## Key Features

- **Zero External Dependencies**: Pure Python 3 stdlib backend + self-contained vanilla HTML/CSS/JS Dashboard. No `pip install`, no `npm`, no Docker, no CDN requests.
- **Cross-Platform & OOM-Safe**: Supports **Linux** (NVIDIA CUDA 12.8/13.5, Vulkan, CPU) and **macOS** (Apple Silicon Metal unified memory + Homebrew fallback). Automatically computes safe context windows, KV cache quantization (`q8_0`/`q4_0`), and MoE GPU+RAM offloading (`--fit on --moe-cache-fit`) to avoid out-of-memory crashes.
- **100% Verified Official Model Catalog**: Every catalog entry comes strictly from official publishers (**Qwen**, **Mistral AI**, **Google via `ggml-org`**, **NVIDIA**), pinned to an exact Hugging Face commit and verified SHA-256 hash.
- **Built-In GGUF Security Gate (`verify_gguf.py`)**: Automatically verifies exact SHA-256, inspects `tokenizer.chat_template` against Jinja2 SSTI / shell-injection payloads, and verifies exact tensor end offsets (0 hidden post-tensor bytes). Any tampered or changed file is blocked before execution.
- **Three Practical Benchmark Suites + Custom Prompts**:
  1. **Speed, Memory & Thermals**: load time, prefill `tok/s`, generation `tok/s`, TTFT, peak VRAM/RAM, temperature (°C), and power (W).
  2. **Long-Context & Needle-in-a-Haystack**: progressive sweep from 4K up to your machine's safe limit, measuring throughput drop, memory scaling, and exact recall without crashing on OOM.
  3. **Practical Quality**: deterministic Python coding tasks executed in an isolated sandbox, logic/math reasoning, and grounded anti-hallucination synthesis — plus your own custom prompts.
- **Chat Sandbox & Mono-GPU A/B Comparator**: Stream responses with live `tok/s`, or compare two models (or two settings on the same model) side-by-side with transparent sequential GPU swapping and automatic VRAM release.
- **Bilingual EN / FR Interface**: Instant language toggle in the Dashboard and full English/French documentation.

---

## 100% Verified Official Model Catalog

All 14 catalog entries are pinned to immutable commits and pre-verified clean (`verify_gguf.py`):

| Tier | Model ID | Publisher | Size | Quant | Native Ctx | Best For |
|---|---|---|---:|---|---:|---|
| **CPU / 4–8 GB** | `qwen3-1.7b` | Qwen | 1.71 GiB | `Q8_0` | 40K | Ultra-fast smoke test & CPU laptops |
| **CPU / 4–8 GB** | `ministral-3-3b` | Mistral AI | 2.00 GiB | `Q4_K_M` | 256K | Fast multilingual EN/FR & long context |
| **CPU / 4–8 GB** | `gemma-3-4b` | Google (`ggml-org`) | 2.32 GiB | `Q4_K_M` | 128K | Crisp compact general chat |
| **CPU / 4–8 GB** | `qwen3-4b` | Qwen | 2.33 GiB | `Q4_K_M` | 40K | Compact reasoning & coding |
| **CPU / 4–8 GB** | `nemotron-3-nano-4b` | NVIDIA | 2.64 GiB | `Q4_K_M` | 1M | Hybrid Mamba-2, ultra-small KV cache |
| **8–16 GB** | `qwen3-8b` | Qwen | 4.68 GiB | `Q4_K_M` | 40K | Golden 8 GB GPU / 16 GB Mac all-rounder |
| **8–16 GB** | `ministral-3-8b` | Mistral AI | 4.84 GiB | `Q4_K_M` | 256K | Sharp instructions & EN/FR fluency |
| **12–16 GB** | `gemma-3-12b` | Google (`ggml-org`) | 6.80 GiB | `Q4_K_M` | 128K | Writing & daily assistant on 12 GB VRAM |
| **12–16 GB** | `ministral-3-14b` | Mistral AI | 7.67 GiB | `Q4_K_M` | 256K | Dense 14B flagship for 12–16 GB VRAM |
| **12–16 GB** | `qwen3-14b` | Qwen | 8.38 GiB | `Q4_K_M` | 40K | Flagship dense coding & reasoning on 12 GB |
| **16–24 GB+ / MoE** | `gemma-4-26b-a4b` | Google (`ggml-org`) | 13.61 GiB | `Q4_0` | 256K | Fast 26B MoE (4B active) |
| **24 GB+** | `gemma-3-27b` | Google (`ggml-org`) | 15.41 GiB | `Q4_K_M` | 128K | High-fidelity 27B dense model |
| **16–24 GB+ / MoE** | `qwen3-coder-30b-a3b` | Qwen (`ggml-org`) | 16.75 GiB | `Q4_K_M` | 256K | Coding flagship 30B MoE (3B active) |
| **16–24 GB+ / MoE** | `nemotron-3.5-30b-a3b` | NVIDIA (`ggml-org`) | 17.60 GiB | `Q4_0` | 256K | Hybrid Mamba-2 + MoE, huge throughput |

*Power users can also drop any custom `.gguf` file into `models/` and test it via the discreet **Advanced** drawer — `verify_gguf.py` audits it automatically before loading.*

---

## Project Structure

```text
local-llm-playbook/
├── start.sh                 # 1-command launcher (Dashboard or CLI)
├── playbook.py              # Unified Dashboard & headless CLI entrypoint
├── verify_gguf.py           # Standalone cryptographic + static GGUF auditor
├── PLAYBOOK.md / .fr.md     # Complete evaluation playbook (EN & FR)
├── core/
│   ├── hardware.py          # Linux (CUDA/Vulkan/CPU) & macOS (Metal/CPU) detector + auto-tuner
│   ├── catalog.py           # 14 pinned & verified official models + audit cache
│   ├── installer.py         # Auto-installer for official llama.cpp + verified HF downloader
│   ├── runner.py            # Managed llama-server lifecycle, idle auto-unload & SSE streaming
│   ├── benchmarks.py        # Speed/VRAM/Thermal, Long-Context Needle, Practical Quality & custom prompts
│   ├── reports.py           # Auto-verdict engine + Markdown / JSON / standalone HTML exporters
│   └── server.py            # Zero-dep ThreadingHTTPServer + SSE API
├── web/                     # Self-contained bilingual Dashboard UI (zero CDN)
├── data/                    # Anonymized reference machine baselines
└── tests/                   # Automated unit & integration test suite
```

---

## License

MIT — see [LICENSE](LICENSE).
