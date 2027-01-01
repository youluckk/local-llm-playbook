## Goal

Assess a general-purpose chat model that fits entirely in VRAM, in French, on everyday tasks: writing, summarising, proofreading.

## Stack

- **Model**: Gemma 4 12B, dense, `Q4_0` GGUF from quantization-aware training (QAT), 6.5 GB.
- **Engine**: llama.cpp b13528, all layers on the GPU (`-ngl 99`).
- **Context**: 16,384 tokens, KV cache in `q8_0`. 65,536 for the long-context test.

## Method

- **Throughput**: average over 4 short prompts.
- **Context**: needle-in-a-haystack up to 56,000 tokens.
- **French**: prompts sent one at a time at temperature 1, three runs at most, answers reviewed by hand.
- **Code**: two Python functions, validated by unit tests.

## Results

- **Throughput**: 58.4 tokens/s, then 44.1 with 56,000 tokens of context, where the needle is returned.
- **Writing**: good French, in an email as well as in a plain-language explanation. The meeting summary distorts one fact: Lucie had to give an answer by 10 April, not obtain the permits.
- **Hallucinations**: asked three times about a made-up novel, it says three times that it does not know it.
- **Schedule maths and agreement rules**: 3 runs out of 3 correct.
- **Code**: both functions pass their tests.

## Watch out for

- **Reasoning mode is expensive on simple prompts.** “Five meals, four words each” takes 42 to 66 seconds with reasoning and one second without, for the same pass rate (3 out of 3).
- **Reasoning loops**: it can use up its token budget without producing an answer. It happened on a riddle and on a monologue, with more than 4,000 tokens available.
- **VRAM**: a little over 7 GB with 16,000 tokens of context. That is tight for an 8 GB card.
- **Verbosity**: for an email, it offers three variants. Ask for a single one in the prompt.

## Limits

One machine, three runs per prompt at most. The refusal table counts three questions: the fourth got no answer. We tested neither images nor audio.
