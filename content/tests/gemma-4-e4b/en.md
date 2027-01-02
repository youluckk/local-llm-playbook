## Goal

Find a model for a 6 to 8 GB card, and measure what it loses against larger models on code, tool calls and long context.

## Stack

- **Model**: Gemma 4 E4B, dense, 4.5B effective parameters (8B with embeddings). Unsloth's `Q4_K_M` GGUF, 4.6 GB.
- **Engine**: llama.cpp b13528, all layers on the GPU (`-ngl 99`).
- **Context**: 102,400 tokens, KV cache in `q4_0`.

## Method

- **Throughput**: 20 short answers, median. Temperature 1, reasoning on.
- **Context**: needle-in-a-haystack at 30,000 and 90,000 tokens, 3 runs each.
- **Quality**: the [shared benchmark](test:examen-commun), meaning 50 exercises then 20 hard ones, 10 tool calls and 3 file fixes by an agent.

## Results

- **Throughput**: 114.6 tokens/s on short prompts, 75 at 30,000 tokens and 45.2 at 90,000.
- **VRAM**: 4.2 GB, with the 102,400 tokens of context reserved.
- **Exercises**: 39 out of 50, then 15 out of 20 on the hard ones, with a median latency of 16 seconds.
- **Needle**: returned 6 times out of 6, up to 90,000 tokens.
- **Tool calling and agent**: 10 out of 10 and 3 out of 3.

## Against Qwen3.5 9B

[Qwen3.5 9B](test:qwen3-5-9b) passes 16 hard exercises out of 20: the gap is not significant. Gemma 4 E4B generates faster, 114.6 tokens/s against 82.6, and takes 4.2 GB of VRAM instead of 6.6. It is the one we suggest when memory is short.

## Watch out for

- **One clear weakness**: it fails 4 times out of 5 on parsing durations such as `1h30m`, even with 16,000 tokens available.
- **Throughput with long context**: it is divided by 2.5 at 90,000 tokens.
- **`max_tokens`**: at 4,000, 4 answers out of 50 are truncated. Allow more with reasoning on.

## Limits

- Measured on a 12 GB card. The 4.2 GB footprint suggests that a 6 GB card is enough, but we have not checked it.
- Twenty answers on the hard exercises: a gap of two or three is not significant.
- Images, audio and writing in French were not assessed.
