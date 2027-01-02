## Goal

Assess a dense 9B model, often suggested for 8 GB cards, on code, tool calls and long context.

## Stack

- **Model**: Qwen3.5 9B, dense. Unsloth's `Q4_K_M` GGUF, 5.3 GB.
- **Engine**: llama.cpp b13528, all layers on the GPU (`-ngl 99`).
- **Context**: 102,400 tokens, KV cache in `q4_0`.

## Method

- **Throughput**: 20 short answers, median. Temperature 1, reasoning on.
- **Context**: needle-in-a-haystack at 30,000 and 90,000 tokens, 3 runs each, 2,000 tokens at most per answer.
- **Quality**: the [shared benchmark](test:examen-commun), meaning 50 exercises then 20 hard ones, 10 tool calls and 3 file fixes by an agent.

## Results

- **Throughput**: 82.6 tokens/s on short prompts, 72.9 at 30,000 tokens and 59.2 at 90,000.
- **VRAM**: 6.6 GB, with the 102,400 tokens of context reserved.
- **Exercises**: 29 out of 50 with 4,000 tokens per answer, including 17 failures by truncation. With 16,000 tokens, 16 out of 20 on the hard ones and no answer cut short.
- **Needle**: found 6 times out of 6 in the reasoning, but only one final answer holds the information before the 2,000-token limit.
- **Tool calling and agent**: 10 out of 10 and 3 out of 3.

## Watch out for

- **`max_tokens`**: this is the setting that changes everything here. The failures at 4,000 tokens and with long context mostly come from reasoning cut too early.
- **CSV parsing**: 2 passes out of 5, its weakest exercise.
- **Alternative**: [Gemma 4 E4B](test:gemma-4-e4b) is on a par on the hard exercises, with less VRAM and higher throughput.

## Limits

- Measured on a 12 GB card. With 6.6 GB in use, the margin is thin on an 8 GB card, and we have not tried it.
- Qwen suggests a temperature of 0.6 for precise coding. We kept 1, as for the other models: its score could be better with that setting.
- Twenty answers on the hard exercises: a gap of two or three is not significant.
