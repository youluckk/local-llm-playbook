## Goal

Map the strengths and failure modes of a local text-to-image model, before using it in [a website generation pipeline](test:usine-a-sites).

## Stack

- **Model**: FLUX.2 Klein 4B in fp8, under the Apache 2.0 licence, downloadable without an account.
- **Text encoder**: Qwen3 4B in fp8. With the VAE, 9.3 GB of files in total.
- **Engine**: ComfyUI v0.46.0.
- **Sampling**: 4 steps, `euler` sampler, `simple` scheduler, CFG 1.

## Method

- **Ten prompts, three seeds each**, at 1024 × 1024. Each prompt targets a known difficulty: text, hands, counting, spatial relations, transparency.
- **Nine more images**, at 512, 768 and 1536 pixels a side, for latency.
- **Evaluation**: visual, image by image.

## Results

- **Latency**: 2.7 seconds per image at 1024 × 1024, 11 seconds for the first one, model loading included.
- **3 out of 3**: fox, glass teapot, linocut, rainy street, spatial relations.
- **0 out of 3**: text rendering and object counting.
- **Partial**: one image of hands out of three has one too many. The buckwheat pancake is almost black. The water cycle diagram is clean but wrong.

## What we take away

- **Add text in post-processing**, in CSS or in an image editor. Or switch to [Z-Image Turbo](test:z-image-turbo), which writes it correctly but five times slower.
- **Generate several seeds and pick.** At under three seconds per image, this is faster than refining the prompt.
- **Check the details** before publishing, especially hands and signs.

## Limits

- Three seeds per prompt do not give a reliable failure rate.
- Prompts in English only. Image editing was not tested.
- VRAM peaks at 11.5 GB out of 12. Not tried on a smaller card.
