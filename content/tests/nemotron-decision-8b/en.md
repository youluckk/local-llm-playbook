## Goal

Assess a decision model in zero-shot, for routing or text classification without fine-tuning.

## Stack

- **Model**: Nemotron 3.5 Decision 8B, `Q4_K_M` GGUF. Like [Laya](test:laya-cpu), it picks a label from a closed list and returns a confidence score.
- **Engine**: llama.cpp b13528, `-ngl 99 -c 16384 -b 16384 -ub 4096`.
- **Comparison**: Laya in `Q8_0` on the same engine, and MOBIUS-1 Flash INT4 with its own PyTorch code.

## Method

- **Decision Bench** (bench-v4): 1,071 questions in English, 122 of them with an image.
- **Classification datasets**: 1,000 texts each for clickbait, fake news and claims checked by journalists.
- **Metrics**: accuracy, median latency per decision, and accuracy among answers given with at least 90% confidence.

## Results

- **Decision Bench**: 948 correct answers out of 1,071, or 88.5%. Laya, twelve times lighter, reaches 53.1%.
- **Latency**: 0.12 seconds per question, 0.035 seconds for a simple headline.
- **Clickbait**: 84.7% accuracy. At 90% confidence or more, it rises to 91.2%.
- **MOBIUS-1 Flash**: 91.5% on the questions without images, against 89.7% here. The gap is too small to conclude, and it takes almost one second per question on our setup.

## Watch out for

- **No fact-checking.** On verified claims, it reaches 71.7%. It judges the wording, with no external lookup.
- **Long inputs**: beyond 4,096 tokens, raise `-ub`. VRAM then goes from 8.6 to 11.5 GB.
- **Often oversized**: on a single task, a small fine-tuned model beats it. See [fine-tuning Laya](test:entrainer-laya).

## Limits

- English datasets only: nothing measured in French.
- We did not check what the model made of the 122 images.
- MOBIUS ran behind a server written for this benchmark, not on its authors' engine. It may be faster.
