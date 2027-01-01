## Goal

Compare local models under identical conditions: same prompts, same machine, same grading. Publishers' scores are each obtained with their own settings.

## Stack

- **Strata** v0.2.48 for [Mistral 5 Nano](test:mistral-5-nano) and [Qwen4](test:qwen4-35b-a3b), the latter with the DFlash2 draft.
- **llama.cpp** b13528 for [Gemma 4 26B](test:gemma-4-26b) and [12B](test:gemma-4-12b), [Nemotron](test:nemotron-cascade-3-heretic), [Muse Glimmer](test:muse-glimmer-1-5-30b) and Ministral 3 14B.
- **Grading**: the generated code runs in a sandbox, against unit tests.

## Method

- **Ten exercises, five runs each**: seven Python functions, two logic problems, one extraction to JSON. `max_tokens` at 4,000.
- **Four hard exercises, five runs each**, with `max_tokens` at 16,000: Levenshtein distance, topological sort, CSV parsing, duration parsing. The measurements table covers this series.
- **Temperature**: 1, except for Ministral, at 0.05 as Mistral recommends. Reasoning on when the model has it.
- **In addition**: ten tool calls and three file fixes by an agent.

## Results

- **Mistral 5 Nano**: 50 out of 50, then 20 out of 20, in 16 to 19 seconds per hard exercise.
- **Gemma 4 26B**: also 20 out of 20, but 61 seconds per exercise.
- **Qwen4**: the fastest, 8 seconds, but 12 out of 20. It goes for overly complex algorithms, or breaks the syntax with a badly escaped example in a docstring.
- **Ministral 3 14B**: 8 out of 20, and 31 out of 50. It is the only one that answers without a reasoning phase.
- **Tool calling and agent**: at least 9 out of 10 and 3 out of 3 for all.

## What we take away

- **Size `max_tokens` for reasoning.** At 4,000, Gemma 4 26B fails 23 exercises out of 50, all truncated. On the four hard ones, it goes from 3 to 20 passes out of 20 with 16,000.
- **Measure end-to-end latency, not just throughput.** Gemma 4 26B generates faster than Mistral 5 Nano, 112.6 tokens/s against 96.4, but answers four times later: its reasoning is much longer.
- **Apply the recommended sampling.** Ministral asks for a temperature below 0.1. We ran its exercises again under those conditions: 8 out of 20 instead of 7.

## Limits

- Twenty answers per model: a gap of two or three is not significant. Between 20 and 12, it is.
- Short, isolated functions, not a real project. Nothing on writing in French.
- Engines differ between models: throughput figures do not compare the models alone.
- Qwen4 was tested with the GGUF from before 28 December. Unsloth has republished it since, announcing better accuracy.
- Nemotron is a “Heretic” version, modified to refuse less. Its results may differ from the original.
