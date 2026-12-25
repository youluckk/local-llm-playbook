# Local LLM Playbook

**English** | **[Français](README.fr.md)** · Full step-by-step guide: **[PLAYBOOK.md](PLAYBOOK.md)** ([FR](PLAYBOOK.fr.md))

**Test, benchmark, and explore bleeding-edge local LLMs & special model features on your own computer — zero cloud, zero Python/Node dependencies, 100% SHA-256 verified.**

Local LLM Playbook turns any Linux or macOS machine (NVIDIA CUDA, Apple Silicon Metal, Vulkan, or CPU-only) into an interactive **Web Dashboard + Live Radar + Headless CLI** built to evaluate today's most interesting open-weight releases: hybrid Mamba-2/MoE architectures, baked-in Heretic abliterations, toggleable rank-1 Micro-LoRAs, MTP / `ngram-mod` speculative decoding, and Dynamic V3.1 ultra-quants.

---

## Quick Start (2 Commands)

```bash
git clone https://github.com/<your-org>/local-llm-playbook.git
cd local-llm-playbook
./start.sh
```

Open **`http://127.0.0.1:8090`** (or, over **SSH**, open the **LAN / Tailscale URL** printed automatically — `./start.sh` auto-detects SSH, binds to `0.0.0.0`, skips desktop browser launch, and exits cleanly with `Ctrl+C`, `Ctrl+D`, or `q` + Enter).

> **SSH & Existing Model Folders:**
> ```bash
> ./start.sh                                     # Auto-binds 0.0.0.0 in SSH (LAN/Tailscale reachable)
> ./start.sh --bg                                # Run detached in background (survives SSH disconnect)
> ./start.sh stop                                # Stop dashboard cleanly & release GPU VRAM
> python3 playbook.py folders add /path/to/ggufs # Link existing .gguf folder (read-only, zero copies!)
> python3 playbook.py radar --org AtomicChat     # Check latest bleeding-edge drops from terminal
> ```

---

## What Makes This Playbook Different

- **8 Curated Bleeding-Edge Spotlight Models (Not Old Generic Baselines)**: Every catalog entry showcases modern techniques worth testing — with **plain-language explanations** built directly into the Dashboard (click any feature badge like *MoE*, *Mamba-2*, *Heretic*, *Micro-LoRA*, *MTP Drafter*, *Dynamic Quant* to see what it does and why it matters on your hardware).
- **Live Bleeding-Edge Radar**: Built-in tab querying public Hugging Face drops (`AtomicChat`, `ggml-org`, `unsloth`, `synthetic0x`, `bartowski`, `nvidia`), `r/LocalLLaMA` hot threads, and a curated directory of the fastest **X / Twitter** local-AI researchers (`@bebuu_ai`, `@itsawful911`, `@UnslothAI`, `@danielhanchen`, `@gggerganov`, `@ggmlorg`, `@MaximeLabonne`). Inspect any repo's `.gguf` files with live PC fit badges and import in 1 click with automatic official LFS SHA-256 + `verify_gguf.py` security verification.
- **Experiment with Special Features Side-by-Side**:
  - Toggle **Companion LoRAs** (`Stock` vs `Uncensored Micro-LoRA`) in Benchmark, Chat, or **A/B Comparator**!
  - Toggle **Speculative Decoding** (`Off` vs `ngram-mod` 0-VRAM vs `MTP Drafter`) to measure real `tok/s` gain on your GPU!
  - Run **4 Benchmark Suites**: *Speed/VRAM/Thermals*, *Long-Context Needle-in-a-Haystack*, *Practical Quality (sandboxed Python execution + logic + anti-hallucination)*, and *Freedom / Refusal Check* — plus your own custom prompts.
- **Clean Multi-Folder Model Linking**: Already have `.gguf` files elsewhere? Link external folders read-only in Step 2 or via `playbook.py folders add ...` — matching models, LoRAs, and drafters activate instantly with zero duplication and zero risk of deleting original files.
- **Zero Dependencies & 100% Security Gate (`verify_gguf.py`)**: Pure Python 3 stdlib + vanilla HTML/CSS/JS. Every downloaded or imported `.gguf` is checked for exact SHA-256, clean Jinja2 chat templates (anti-SSTI), and 0 hidden trailing bytes.

---

## 8 Spotlight Verified Models (Pinned Commits & SHA-256)

| Tier | Model ID | Size | Special Features to Test |
|---|---|---:|---|
| **CPU / 4–8 GB** | `gemma-4-e2b` | 2.65 GiB | Google Gemma 4 Edge + optional **56 MiB MTP speculative drafter** |
| **CPU / 4–8 GB** | `qwen3.5-4b` | 2.82 GiB | Qwen 3.5 256K ctx + optional **416 MiB MTP speculative drafter** |
| **CPU / 4–12 GB** | `nemotron-3-nano-4b` | 2.64 GiB | **Hybrid Mamba-2 SSM**, 1M native context, ultra-small KV cache |
| **12–16 GB** | `muse-glimmer-1.5-30b` | 10.38 GiB | 30B dense in 12 GB VRAM + **8.6 MiB toggleable Uncensored Micro-LoRA** |
| **12–24 GB+** | `gemma-4-26b-a4b` | 13.61 GiB | 128-expert **Sparse MoE (4B active)** + **240 MiB MTP drafter** |
| **12–24 GB+** | `nemotron-cascade-3-heretic` | 17.60 GiB | **Hybrid Mamba-2/MoE (6 attn layers, 1M ctx)** + **baked-in Heretic abliteration** + Pareto `IQ4_NL_L` + `ngram-mod` |
| **24 GB+** | `qwen3.8-27b` | 18.07 GiB | Latest dense 27B reasoning flagship (256K ctx) |
| **12 GB+ / 32 GB RAM** | `qwen4-35b-a3b` | 26.76 GiB | **Dynamic V3.1 (`UD-IQ3_XXS`)**, 3B active MoE, **Engram CPU offload**, optional Uncensored LoRA |

---

## CLI Reference

```bash
python3 playbook.py doctor                                  # Hardware & tier diagnostic
python3 playbook.py setup                                   # Auto-install official llama.cpp
python3 playbook.py folders add /path/to/your/models        # Link existing GGUF folder (read-only)
python3 playbook.py models --all                            # List spotlight + linked models
python3 playbook.py download muse-glimmer-1.5-30b --addon lora
python3 playbook.py radar --org AtomicChat                  # Live Hugging Face + X radar
python3 playbook.py bench nemotron-cascade-3-heretic --preset quick --suites speed,quality,freedom
python3 playbook.py chat muse-glimmer-1.5-30b --lora        # Streaming CLI chat with LoRA
python3 playbook.py report --format html --lang en --out report.html
```

---

## License

MIT — see [LICENSE](LICENSE).
