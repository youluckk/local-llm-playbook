## Goal

Have a local vision model (VLM) to analyse interface screenshots, diagrams and scanned documents, without calling an API.

## Stack

- **Model**: Qwen3-VL 8B Instruct, `Q6_K` GGUF, with its image projector (`mmproj`).
- **Engine**: llama.cpp b13528, all layers on the GPU (`-ngl 99`).
- **Context**: 24,576 tokens, KV cache quantized to `q8_0`.

## Method

One short prompt for throughput, then a needle-in-a-haystack test at 17,000 tokens.

## Results

- **Throughput**: 68.5 tokens/s on a short answer, 52.6 with 17,000 tokens of context.
- **Needle**: returned at 17,000 tokens.
- **Image encoding**: 0.94 seconds for a 1452 × 470 pixel image, according to our lab notes.

## Watch out for

- **Memory footprint**: 10 GB of VRAM are already in use with 24,000 tokens of context.
- **Comparing two images**: merge them into a single file. Sent separately, they may be read as frames of a video.

## Limits

We measured throughput and recall, not the accuracy of its image descriptions. That benchmark is still to be done.
