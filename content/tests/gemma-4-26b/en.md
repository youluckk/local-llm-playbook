## Goal

Check whether a MoE larger than the VRAM can replace [Gemma 4 12B](test:gemma-4-12b) for chat, with better throughput and the same quality.

## Stack

- **Model**: Gemma 4 26B-A4B, a MoE with about 4B parameters active per token. 13.4 GB `Q4_0` (QAT) GGUF.
- **Engine**: llama.cpp b13528.
- **Offload**: `--fit on --moe-cache-fit -fitt 512`, an expert cache in VRAM. Compared with `--fit on` alone.
- **Context**: 16,384 tokens, KV cache in `q4_0`.

## Method

Same as for the 12B: 4 short prompts for throughput, needle-in-a-haystack up to 28,000 tokens, prompts in French reviewed by hand, three runs at most.

## Results

- **Throughput**: 117.5 tokens/s, against 58.4 for the 12B on the same machine.
- **Quality**: on a par with the 12B on our French prompts. Decent email, maths and agreement rules right 3 times out of 3. Its summary also distorts one fact, crediting every participant with an idea of Karim's.
- **Hallucinations**: none in three runs on the made-up novel.
- **Needle**: returned at 28,000 tokens, the longest length tested.

## Watch out for

- **Throughput versus RAM**: the expert cache gives 117.5 tokens/s but keeps a full copy of the weights in RAM, 14 GB more. Without it, throughput drops to 95.8 tokens/s with far less RAM.
- **Cold cache**: the first long request after loading is slower, at 68.5 tokens/s. Throughput then climbs back to around 100.
- **Reasoning mode**: 29 to 58 seconds for “five meals, four words each”, against half a second without, with the same result.
- **Longer code**: 20 out of 20 on our [shared benchmark](test:examen-commun), but 7 out of 20 on the [harder one](test:examen-dur).
- **Reasoning loops**: like the 12B, it used up its token budget without answering on a riddle and on a monologue.

## Limits

One machine, with 32 GB of RAM, and three runs per prompt at most. The refusal table counts three questions: the fourth got no answer. We did not test images.
