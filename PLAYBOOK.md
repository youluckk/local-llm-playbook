# The Bleeding-Edge Local LLM Playbook

**English** | **[Français](PLAYBOOK.fr.md)**

This playbook explains modern local LLM innovations in plain language and shows you how to test, compare, and benchmark them safely on your own computer.

---

## Plain-Language Guide to Modern Model Features

Why do today's open-weight models run so much faster and fit in so much less VRAM than models from a year ago? Here are the 7 key techniques you can test directly in this Playbook:

1. **Mixture-of-Experts (`MoE`, e.g. `30B-A3B`, `26B-A4B`)**: Instead of waking up all 30 billion weights for every word, the model routes each token to only ~3–4 billion "specialist" weights. You get big-model knowledge at small-model speed — and `llama.cpp`'s `--moe-cache-fit` keeps hot experts in GPU VRAM while streaming cold ones from RAM smoothly.
2. **Hybrid Mamba-2 / SSM (`Nemotron Cascade-3`, `Nemotron 3 Nano`)**: Traditional Transformers grow a huge KV memory cache as your prompt gets longer. Hybrid Mamba-2 models replace most Attention layers with linear state-space layers (e.g., only 6 attention layers out of 52!), so context windows of **64K–128K tokens** barely touch VRAM.
3. **Abliteration / Heretic (`Nemotron Cascade-3 Heretic`)**: Surgically removes refusal directions inside the model weights ("baked-in"). Dual-use cybersecurity/CTF, locksport, or gritty creative prompts are answered directly without false refusals and with **0% speed penalty**.
4. **Toggleable Micro-LoRA (`Muse Glimmer 1.5 + 8.6 MiB LoRA`)**: A tiny add-on patch applied on top of a base model at runtime. Flip it ON or OFF in our **A/B Comparator** or **Freedom Benchmark** to see the exact before/after impact without downloading a second 10 GB model.
5. **Zero-VRAM Speculative Decoding (`ngram-mod`)**: Predicts repeated code/text patterns already in context and verifies multiple tokens in one GPU step — typically **+6% to +12% faster coding** with **0 MB extra VRAM** and identical output.
6. **MTP Speculative Drafters (`Gemma 4 E2B / 26B`, `Qwen 3.5 4B`)**: Pairs the main model with a tiny sibling drafter (56–416 MiB) that guesses multiple tokens ahead for parallel verification — unlocking big speedups on consumer GPUs.
7. **Dynamic / Pareto Quantization (`UD-IQ3_XXS`, `IQ4_NL_L`) & Engram CPU Offload**: Protects sensitive backbone layers at `Q8_0` while compressing experts to 3–4 bits, and places giant per-layer embedding tables in system RAM so 30B–35B models run cleanly on 12 GB GPUs.

---

## Recommended 4-Step Testing Workflow

1. **Step 1 — Hardware & Engine**: Run `./start.sh` (auto-binds `0.0.0.0` over SSH for LAN/Tailscale access). Click **Install Official llama.cpp** if not already present.
2. **Step 2 — Models & Linked Folders**:
   - Already have `.gguf` files on disk? Paste the folder path into **Model Folders** (or run `python3 playbook.py folders add /path/to/models`) to link them read-only with zero duplication.
   - Or download 1–2 spotlight models matching your tier (every download is checked by `verify_gguf.py`).
3. **Live Radar — Stay Ahead of New Drops**: Open the **Live Radar** tab to browse the latest drops from `AtomicChat`, `ggml-org`, `unsloth`, `synthetic0x`, `bartowski`, and `nvidia`, check PC fit before downloading, or follow our curated **X / Twitter** research accounts.
4. **Step 3 & 4 — Benchmark, A/B Test & Export**:
   - Test **Stock vs +LoRA** with the *Freedom / Refusal* suite + *Practical Quality* suite to verify intelligence isn't degraded.
   - Test **Speculative Off vs `ngram-mod` / `MTP Drafter`** to measure real `tok/s` gain on your hardware.
   - Export your comparative **Markdown**, **standalone HTML**, or **JSON** report in Step 4.
