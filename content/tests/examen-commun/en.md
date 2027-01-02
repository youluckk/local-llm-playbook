## Goal

Compare local models under identical conditions: same prompts, same machine, same grading. Publishers' scores are each obtained with their own settings.

## Stack

- **Strata** v0.2.48 for [Mistral 5 Nano](test:mistral-5-nano) and [Qwen4](test:qwen4-35b-a3b), the latter with the DFlash2 draft.
- **llama.cpp** b13528 for [Gemma 4 26B](test:gemma-4-26b) and [12B](test:gemma-4-12b), [E4B](test:gemma-4-e4b), [Nemotron](test:nemotron-cascade-3-heretic), [Muse Glimmer](test:muse-glimmer-1-5-30b), [Qwen3.5 9B](test:qwen3-5-9b), Qwen3.8 27B, Devstral Small 2 and both Ministral 3 14B.
- **Grading**: the generated code runs in a sandbox, against unit tests.

## Method

- **Ten exercises, five runs each**: seven Python functions, two logic problems, one extraction to JSON. `max_tokens` at 4,000.
- **Four hard exercises, five runs each**, with `max_tokens` at 16,000: Levenshtein distance, topological sort, CSV parsing, duration parsing. The measurements table covers this series.
- **Temperature**: 1, except for Ministral (0.05) and Devstral (0.15), as Mistral recommends. `top_p` at 0.95 and `top_k` at 20 for all, even when the publisher suggests otherwise. Reasoning on when the model has it.
- **In addition**: ten tool calls and three file fixes by an agent.

## Results

- **Mistral 5 Nano**: 50 out of 50, then 20 out of 20, in 16 to 34 seconds per hard exercise depending on the quantization.
- **Gemma 4 26B**: also 20 out of 20, but 61 seconds per exercise.
- **Qwen4**: the fastest, 8 seconds, but 12 out of 20. It goes for overly complex algorithms, or breaks the syntax with a badly escaped example in a docstring. The version republished on 28 December gets 13 out of 20: not a significant gap.
- **Small cards**: Qwen3.5 9B passes 16 out of 20 and Gemma 4 E4B 15 out of 20, in 15 to 16 seconds.
- **Ministral 3 14B**: 8 out of 20 without reasoning. Its Reasoning version climbs to 19 out of 20, but in 208 seconds.
- **Devstral Small 2**: 14 out of 20 without reasoning, in 8 seconds. It fails 5 times out of 5 on topological sort.
- **Qwen3.8 27B**: 10 out of 17 once compressed to 9.4 GB, with 5 answers cut short. We do not suggest it on 12 GB.
- **Tool calling and agent**: at least 9 out of 10 and 3 out of 3 for all.

## What we take away

- **Size `max_tokens` for reasoning.** At 4,000, Gemma 4 26B fails 23 exercises out of 50, all truncated. On the four hard ones, it goes from 3 to 20 passes out of 20 with 16,000. Ministral Reasoning has 38 truncated answers out of 50.
- **Measure end-to-end latency, not just throughput.** Gemma 4 26B generates faster than Mistral 5 Nano, 112.6 tokens/s against 96.4, but answers four times later: its reasoning is much longer.
- **Apply the recommended sampling.** Ministral asks for a temperature below 0.1. We ran its exercises again under those conditions: 8 out of 20 instead of 7.

## Limits

- Twenty answers per model, 17 for Qwen3.8 27B, stopped after 110 minutes: a gap of two or three is not significant. Between 20 and 12, it is.
- Short, isolated functions: several models saturate. A [harder benchmark](test:examen-dur) tells them apart.
- Engines differ between models: throughput figures do not compare the models alone.
- Nemotron is a “Heretic” version, modified to refuse less. Its results may differ from the original.
