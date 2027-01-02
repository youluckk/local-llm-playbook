## Goal

Find a coding model to keep loaded at all times, able to take in 100,000 tokens of context with 12 GB of VRAM.

## Stack

- **Model**: Mamba-2 hybrid MoE, 30B parameters with about 3B active per token. 17.6 GB `IQ4_NL_L` GGUF.
- **Engine**: llama.cpp b13528, CUDA backend.
- **Offload**: `--fit on --moe-cache-fit -fitt 512`. The busiest experts stay in VRAM, the others in RAM.
- **Speculative decoding**: `ngram-mod`, no draft model.

## Method

One short prompt, then a needle-in-a-haystack test at 32,000 and 100,000 tokens: a key is inserted in the middle of the context and the model has to return it. One run per length.

## Results

- **Throughput**: 84.7 tokens/s on a short prompt, 66.5 with 100,000 tokens of context.
- **Memory**: 11.3 GB of VRAM after loading, 11.5 GB at 100,000 tokens. The Mamba state barely grows with context, unlike a regular KV cache.
- **Needle**: returned exactly at both lengths.

## Watch out for

- **VRAM margin**: `-fitt 384` crashed at around 49,000 tokens. `-fitt 512` held up to 100,000.
- **RAM**: a good share of the weights stays there. With 32 GB, avoid running other heavy applications.
- **Speculative decoding**: according to our lab notes, `ngram-cache` costs about a quarter of the throughput. `ngram-mod` gives a small gain on code.
- **Tool calling**: `--reasoning-budget` truncates the reasoning and breaks tool calls.
- **Longer code**: 19 out of 20 on our [shared benchmark](test:examen-commun), but 2 out of 23 on the [harder one](test:examen-dur). Keep it for short functions, and use [Mistral 5 Nano](test:mistral-5-nano) for the rest if your RAM allows it.
- **One-shot front-end work**: it ignores part of the prompt's constraints. See [the one-shot and agent benchmark](test:one-shot-vs-agent).

## Limits

One machine, one run per length. The version tested is “Heretic”, modified to remove refusals. We did not compare its output with that of the original NVIDIA model.
