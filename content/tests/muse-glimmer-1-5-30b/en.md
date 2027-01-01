## Goal

Assess a dense 30B model that fits entirely in VRAM, for front-end generation and creative writing, and compare two quantizations of similar size.

## Stack

- **Model**: Muse Glimmer 1.5 30B, dense. AtomicChat's `IQ3_XXS` GGUF (10.4 GB) and ISTA's `GSQ-RCO IQ2_S` (11 GB).
- **Engine**: llama.cpp b13528, all layers on the GPU (`-ngl 99`).
- **Context**: 65,536 tokens, KV cache in `q4_0`.

## Method

- **Throughput and context**: one short prompt, then needle-in-a-haystack at 25,000 and 47,000 tokens.
- **Quantizations**: 20 short answers, 50 exercises and 3 documents of 24,000 tokens for each.
- **Front-end**: one web page in one-shot, judged from a screenshot.

## Results

- **Front-end**: a complete page that follows the prompt on the first run. See [the one-shot and agent benchmark](test:one-shot-vs-agent).
- **Throughput**: 38.8 tokens/s on a short prompt, 32.5 with 47,000 tokens of context.
- **Uncensored LoRA**: 8.6 MB, a loss of about 1 token/s. It removes the only refusal we saw, about picking a practice lock.

## IQ3_XXS or GSQ-RCO IQ2_S

- **Throughput**: 45 tokens/s for GSQ-RCO, against 40.1.
- **VRAM**: 9.6 GB against 10.7.
- **Quality**: 41 exercises out of 50 against 40, not a significant gap.
- **Our pick**: GSQ-RCO, for its throughput. If you already use IQ3_XXS, the gain does not call for an urgent switch.

## Watch out for

- **Long reasoning**: with `max_tokens` at 4,000, 9 answers out of 50 are truncated. At 16,000, still 4 out of 20 on the hard exercises. See [the shared benchmark](test:examen-commun).
- **Power draw**: about 218 W and 75 °C, against about 160 W for Nemotron.
- **3D scene**: our old notes called it a success. The screenshot shows no lighthouse at all.

## Limits

One machine. Front-end quality is a human judgement on one page, not a measurement.
