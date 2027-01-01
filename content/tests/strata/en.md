## Goal

Compare four inference setups on the same GGUF, with a MoE too large for the VRAM, and isolate what the engine brings in throughput, energy and RAM.

## Stack

- **Model**: [Qwen4 35B-A3B](test:qwen4-35b-a3b), `UD-IQ3_XXS` GGUF, 26.8 GB.
- **Strata** v0.2.44 with the DFlash2 draft. Open source, for Windows, Linux and macOS, with an application and an HTTP server.
- **Betelgeuse** v0.10.0 with DFlash2.
- **llama.cpp** b13528, with and without MTP. MTP (multi-token prediction) is speculative decoding built into the model: it proposes several tokens, then checks them.

## Method

- **Throughput**: 20 answers of 400 tokens (code, explanation, JSON, story), median measured on the client side.
- **Context**: needle-in-a-haystack at 90,000 tokens, 3 runs.
- **Quality**: 50 automatically graded exercises, 10 tool calls and 3 file fixes by an agent.
- **Energy**: graphics card only.

## Results

- **Throughput**: 206.1 tokens/s with Strata, against 90.9 for llama.cpp alone. From 164.7 on a story to 234.7 on code.
- **llama.cpp with MTP**: 114.8 tokens/s, the best setup without changing engine.
- **Long context**: at 90,000 tokens, 181 tokens/s against 84.2 for llama.cpp alone. Needle returned on every run by all four setups.
- **Energy**: 0.95 joules per token, against 1.72 for llama.cpp alone.
- **Quality**: 41 exercises out of 50 with Strata, 43 with Betelgeuse, 43 with llama.cpp and MTP, 39 with llama.cpp alone. These gaps are not significant.
- **Tool calling and agent**: 10 out of 10 and 3 out of 3 everywhere.

## Version 0.2.48

Same benchmark on 31 December, on the same files.

- **No gain for us**: 202.4 tokens/s, against 206.1 with 0.2.44. At 90,000 tokens, 191.7 against 181.
- **Equivalent quality**: 43 exercises out of 50, against 41.
- **New model tested**: [Mistral 5 Nano](test:mistral-5-nano), a 31.7 GB MoE, at 79 tokens/s.

## Watch out for

- **RAM**: 1.9 GB was left at the lowest point out of 32 GB, against 5.3 to 7 GB with the other engines. About 12 GB of temporary files were already using memory during this benchmark.
- **Load time**: 80 to 93 seconds, against 13 to 22 for the others. Two days later, with more free RAM and version 0.2.48, 21.5 seconds were enough. The first launch also downloads about 1.4 GB.
- **Reasoning cut short**: when `max_tokens` is limited, Strata interrupts the reasoning to keep room for the answer. This happened 9 times out of 70. Going from 4,000 to 16,000 tokens gave 17 passes out of 20 instead of 11 on the hard exercises, then the opposite in the second benchmark, 12 instead of 15. We cannot conclude.

## Limits

- One model, one machine, one configuration per engine.
- Only Strata and Betelgeuse were tested with 16,000 tokens. Betelgeuse scores 13 out of 20, a gap too small to conclude.
- Betelgeuse is at 96.5 tokens/s here and at 146.8 in our Qwen4 sheet, which rests on a single short answer. The draft acceptance rate depends a lot on the generated text.
- A [first, smaller benchmark](https://github.com/youluckk/local-llm-playbook/blob/main/content/raw/strata.json) two days earlier gave Strata 192.6 tokens/s.
