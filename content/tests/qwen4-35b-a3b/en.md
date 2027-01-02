## Goal

Measure the top throughput of Qwen4 on a 12 GB GPU, and how much of the gain comes from the inference engine.

## Stack

- **Model**: 35B MoE, 3B parameters active per token. Unsloth's `UD-IQ3_XXS` GGUF, 26.8 GB. Its Engram embedding tables stay in RAM.
- **Engines**: Betelgeuse v0.10.0, llama.cpp b13528 and [Strata](test:strata) v0.2.44, then v0.2.48 for the new version of the GGUF.
- **Speculative decoding**: DFlash2, a small draft model, with Betelgeuse and Strata.
- **Context**: 131,072 tokens, KV cache quantized to `q4_0`. With llama.cpp: 16,384.

## Method

Short prompts for throughput, then needle-in-a-haystack at 30,000 and 91,000 tokens with Betelgeuse. The same four sensitive requests are used to count refusals, with and without the uncensored LoRA.

## Results

- **The engine makes the difference**: 146.8 tokens/s with Betelgeuse and DFlash2, 89.2 with llama.cpp on the same GGUF.
- **Strata goes further**: 206.1 tokens/s, median of 20 answers, against 96.5 for Betelgeuse in that second benchmark.
- **Long context**: with Strata, 181 tokens/s at 91,000 tokens. With Betelgeuse, 84.4 at 30,000 tokens, then 79.1 at 91,000.
- **Needle**: with Betelgeuse, returned at 30,000 tokens. At 91,000, it shows up in the reasoning but not in the final answer, so we count it as a failure. With Strata, returned 3 times out of 3 at 91,000.
- **Code**: on our [shared benchmark](test:examen-commun), it is the fastest but only passes 12 hard exercises out of 20. On the [longer benchmark](test:examen-dur), 10 out of 24.

## The “Dynamic v3.5” GGUF

Unsloth republished this file on 28 December, announcing better accuracy and shorter reasoning. We ran the same tests again, with Strata v0.2.48 for both versions.

- **Throughput**: 197.5 tokens/s, against 202.4 before. At 91,000 tokens, 186.7 against 191.7.
- **Exercises**: 42 out of 50 against 43, then 13 out of 20 against 12 on the hard ones. These gaps are not significant.
- **Reasoning**: it is not shorter in our runs, with a median of 2,286 tokens on the hard exercises, against 1,853.
- **Conclusion**: no measurable gain on our exercises. There is no rush to download the file again.

## Watch out for

- **Uncensored LoRA**: it halves the throughput, while the base model refused none of the 4 requests.
- **Verbosity**: its web page was truncated at 12,000 tokens. Set a generous `max_tokens`.
- **Setup**: this repo's lab only drives llama.cpp. Strata and Betelgeuse are installed separately.

## Limits

The Betelgeuse, llama.cpp and refusal measurements cover the GGUF from before 28 December.

One machine. The 146.8 tokens/s come from a single short answer: on other prompts, Betelgeuse ranges between 98 and 152. A newer version of that engine has come out since.
