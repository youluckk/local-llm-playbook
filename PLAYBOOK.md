# The Local LLM Evaluation Playbook

**English** | **[Français](PLAYBOOK.fr.md)**

This playbook walks you through evaluating local Large Language Models on your own computer in a rigorous, reproducible, and safe way — whether you are on a CPU-only laptop, an 8–24 GB NVIDIA GPU workstation, or an Apple Silicon Mac.

---

## Step 1 — Understand Your Hardware Tier

Local LLM performance is primarily limited by **memory capacity** (what fits) and **memory bandwidth** (how fast tokens generate):

| Hardware Tier | Typical Machines | Recommended Starting Models | What to Expect |
|---|---|---|---|
| **CPU / Entry** | CPU-only laptops (16 GB RAM) or 4–6 GB GPUs | `qwen3-1.7b`, `ministral-3-3b`, `qwen3-4b`, `nemotron-3-nano-4b` | 8–25 tok/s on CPU, 40–100+ tok/s on small GPUs |
| **Entry GPU (8 GB)** | RTX 3060 / 4060 8 GB, 8–12 GB Macs | `qwen3-4b`, `gemma-3-4b`, `qwen3-8b`, `ministral-3-8b` | 40–90 tok/s, 8K–16K safe context |
| **Mid-Range (12–16 GB)** | RTX 3060 12 GB, RTX 4070 / 4070 SUPER 12 GB, RTX 4060 Ti 16 GB, 16–24 GB Macs | `qwen3-8b`, `gemma-3-12b`, `ministral-3-14b`, `qwen3-14b`, plus hybrid MoE (`gemma-4-26b-a4b`, `nemotron-3.5-30b-a3b`) | 45–100+ tok/s, 16K–64K+ context (up to 100K+ on hybrid Mamba/MoE!) |
| **High-End (24 GB+)** | RTX 3090 / 4090 / 5090, 32–128 GB Apple Silicon | `qwen3-coder-30b-a3b`, `nemotron-3.5-30b-a3b`, `gemma-4-26b-a4b`, `gemma-3-27b` | 60–150+ tok/s, 32K–128K verified context |

Run `python3 playbook.py doctor` or open **Step 1** of the Dashboard (`./start.sh`) to see your exact tier and memory budget automatically.

---

## Step 2 — Choose & Verify Models Safely

Never run an unverified `.gguf` file from the internet blindly. Malicious GGUF files can hide post-tensor executable payloads or Jinja2 Server-Side Template Injection (SSTI) exploits in `tokenizer.chat_template`.

Local LLM Playbook solves this by default:
1. **Curated Official Catalog**: Every model in Step 2 is published directly by **Qwen**, **Mistral AI**, **NVIDIA**, or **`ggml-org`** (the official `llama.cpp` organization) and pinned to an immutable commit hash.
2. **Automatic `verify_gguf.py` Gate**: After every download (and before loading any local `.gguf` file from `models/`), the playbook checks:
   - Exact **SHA-256** cryptographic hash match
   - Binary GGUF v2/v3 header validity
   - Static audit of all `template` / `prompt` metadata keys against SSTI, shell execution, URLs, and encoded blobs
   - Exact byte-level verification that **0 hidden trailing bytes** exist past the last tensor

You can also run the standalone auditor anytime:
```bash
python3 verify_gguf.py models/your_model.gguf --show-template
```

---

## Step 3 — Run Your Benchmarks Properly

For clean, reproducible measurements:
1. **Close heavy GPU apps** (games, browsers with WebGL, or other LLM servers like Ollama). Step 1 automatically flags if significant VRAM is already occupied.
2. **Start with a Quick Run (`~2 min`)** on a lightweight model (`qwen3-1.7b` or `qwen3-4b`) to validate your engine and baseline speed.
3. **Run Standard (`~5 min`) or Full (`~12–15 min`)** on 2–3 models in your tier to compare speed vs quality vs long-context headroom.
4. **Add Your Own Custom Prompts**: Synthetic benchmarks never replace your actual workflow. Add 1–3 prompts from your day-to-day work (SQL refactor, email drafting, code debugging, French/English translation) with optional substring checks.
5. **Use the A/B Comparator**: Test two models on the exact same prompt (or the same model with Thinking ON vs OFF) to judge style, conciseness, and latency side-by-side.

---

## Step 4 — How to Interpret Your Metrics

- **Generation Speed (`tok/s`)**:
  - `< 10 tok/s`: slower than comfortable reading; consider a smaller model or MoE architecture.
  - `15–30 tok/s`: smooth interactive reading speed.
  - `50–100+ tok/s`: instant feel — ideal for multi-step coding tools and fast iteration.
- **Prefill Speed (`tok/s`) & TTFT (Time to First Token)**:
  - Determines how fast the model digests a large file or codebase before emitting its first word.
- **Long-Context Curve & Needle-in-a-Haystack**:
  - Watch two things: (1) whether exact recall stays **PASS** as context grows, and (2) how steeply `tok/s` drops. Hybrid Mamba/MoE architectures (like NVIDIA Nemotron) keep KV cache tiny and stay fast even at 64K–100K!
- **Peak VRAM / Thermals**:
  - Staying below **90–92% VRAM** keeps runs stable. Sustained GPU temps under `80 °C` are healthy.
- **Practical Quality Score**:
  - Python coding tasks are **actually executed** in an isolated subprocess against hidden edge-case assertions — no subjective guesswork.

---

## Exporting & Sharing Results

In **Step 4** of the Dashboard (or via `python3 playbook.py report --format md|html|json`), export a clean, anonymized report containing your hardware specs, comparison tables, SVG charts, and personalized verdict.
