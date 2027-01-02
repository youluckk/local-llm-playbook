## Goal

Tell apart the best models of our [shared benchmark](test:examen-commun), where several reach 19 or 20 out of 20, with longer and trickier functions.

## Stack

- **Strata** v0.2.48 for [Mistral 5 Nano](test:mistral-5-nano) in `IQ2_S` and [Qwen4](test:qwen4-35b-a3b) in its “Dynamic v3.5” version, with the DFlash2 draft.
- **llama.cpp** b13528 for [Gemma 4 26B](test:gemma-4-26b) and [Nemotron](test:nemotron-cascade-3-heretic).
- **Grading**: the generated code runs in a sandbox, against unit tests. A reference solution passes them all.

## Method

- **Eight Python functions, three runs each**: expression evaluator, regex engine, cron scheduler, JSON parser, optimal assignment, domino tiling, small spreadsheet and patch application.
- **Settings**: temperature 1, `top_p` 0.95, `top_k` 20, reasoning on, `max_tokens` at 24,000.
- **Duration**: 60 minutes at most per model. Gemma 4 26B returned 20 answers and Nemotron 23.
- **In addition**: five texts in French, one run each, reviewed by hand.

## Results

- **Mistral 5 Nano**: 23 out of 24, with a median latency of 146 seconds. A single failure, on the small spreadsheet.
- **Qwen4**: 10 out of 24, in 77 seconds. It generates more tokens than Mistral, 15,700 against 11,900, but 2.6 times faster.
- **Gemma 4 26B**: 7 out of 20, in 172 seconds. No pass on cron, JSON, assignment, spreadsheet and patch.
- **Nemotron**: 2 out of 23, in 121 seconds.

## Texts in French

A complaint email, an explanation for a child, a summary, a short story and a spelling correction.

- **Gemma 4 26B**: the cleanest. Every mistake in the message is fixed, with correct explanations.
- **Qwen4**: every mistake fixed too, but a Chinese character slipped into the subject line of the email.
- **Mistral 5 Nano**: clear and faithful to the instructions. It leaves one agreement mistake and gives one wrong explanation, about the cedilla.
- **Nemotron**: it adds mistakes while correcting. Its story was cut at 8,000 tokens, during the reasoning.

## What we take away

- **A perfect score can come from a benchmark that is too easy.** Gemma 4 26B goes from 20 out of 20 to 7 out of 20, Nemotron from 19 out of 20 to 2 out of 23.
- **One syntax detail is enough to lose everything.** Three failures come from a badly escaped backslash in a docstring: Python rejects the file before running the function.
- **Generating more tokens does not make up for it.** Gemma 4 26B uses 17,400 per answer, against 11,900 for Mistral 5 Nano.

## Limits

- Three runs per function. The gap between Qwen4 and Gemma 4 26B is not significant. The one between Mistral and the others is.
- Ministral 3 14B Reasoning was stopped by the time limit after 7 answers, 3 of them passing. We do not rank it.
- A single run per text in French: this is a reading, not a score.
- Nemotron is a “Heretic” version, modified to refuse less. Its results may differ from the original. NVIDIA also suggests turning `top_k` off, which we did not do.
