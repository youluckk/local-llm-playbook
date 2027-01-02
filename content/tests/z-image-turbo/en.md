## Goal

Find out whether Z-Image Turbo fixes the two systematic failures of [FLUX.2 Klein](test:flux2-klein), text and counting, and at what cost in latency.

## Stack

- **Model**: Z-Image Turbo, 6B, in int8. Apache 2.0 licence, downloadable without an account.
- **Text encoder**: Qwen3 4B in fp8. With the VAE, 11.3 GB of files in total.
- **Engine**: ComfyUI v0.46.0.
- **Sampling**: 8 steps, `res_multistep` sampler, `simple` scheduler, CFG 1, shift 3.

## Method

- **The ten prompts and three seeds** from our FLUX.2 Klein test, at 1024 × 1024.
- **Nine more images**, at 512, 768 and 1536 pixels a side, for latency.
- **Evaluation**: visual, image by image, with the same criteria.

## Results

- **Latency**: 13.7 seconds per image at 1024 × 1024, against 2.7 for FLUX.2 Klein. At 512 × 512, 3.9 seconds. At 1536 × 1536, 32.5.
- **Text**: the exact words 3 times out of 3, against 0. A stray full stop appears on two images.
- **Counting**: right 2 times out of 3, against 0.
- **Hands**: 3 out of 3, against 2.
- **Also 3 out of 3**: fox, glass teapot, spatial relations, buckwheat pancake.
- **Partial**: the linocut adds colours we did not ask for. Only one street out of three reflects neon lights. The water cycle diagram still has wrong arrows.

## What we take away

- **For a poster, a sign or an exact number of objects**, Z-Image Turbo.
- **To generate many images and pick**, FLUX.2 Klein: it makes five while Z-Image finishes one.
- **For a diagram**, neither. SVG is a better fit.

## Limits

- Three seeds per prompt do not give a reliable failure rate.
- A single text was tested, short and in capitals. Prompts in English only.
- The two models do not use the same weight format, int8 here and fp8 for FLUX.2 Klein.
- VRAM peaks at 11.5 GB out of 12. Not tried on a smaller card.
