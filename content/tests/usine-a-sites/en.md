## Goal

Generate a complete small-business website, text and photos included, from a brief of a few lines, with no API call and 12 GB of VRAM.

## Stack

- **Text**: [Qwen4 35B-A3B](test:qwen4-35b-a3b) `UD-IQ3_XXS`, served by [Strata](test:strata).
- **Images**: [FLUX.2 Klein](test:flux2-klein) 4B fp8, through ComfyUI.
- **Image check**: `qwen3.5:9b` on Ollama, which verifies that the photo matches the brief.
- **Visual review**: [Qwen3-VL 8B](test:qwen3-vl-8b), from the screenshots.
- **Render check**: a real browser, which captures each page and measures its defects.

## Architecture

1. The LLM writes the text from the brief.
2. A linter catches mistakes, repetitions and promises absent from the brief. Only the rejected sentences are regenerated.
3. Images are generated, then checked by the vision model. Those that do not match are redone.
4. The code assembles the page. Prices, opening hours and address are injected from the brief, without going through the LLM.
5. The browser validates the render.

Only one model fits in VRAM at a time, so the steps are sequential, with loading and unloading in between.

## Results

- **Duration**: 15 min 55 s for a batch of eight sites, including 5 min 44 s for images and 3 min 38 s for text.
- **Validation**: 3 sites out of 8 on the first pass. One rule produced false positives: it mistook words from the brief for a leak of our prompt. Once the rule and a mobile defect were fixed, all eight passed with the same content.
- **Hallucinations**: the model made up a free trial and an “included in the price”. The linter now rejects such promises when the brief does not contain them.

## What we take away

- **Validate the render, not the metrics.** The first batch passed almost every check, with five obvious defects on screen.
- **Send back the reason for the rejection.** Without it, the LLM regenerates the same mistake.
- **Describe the look, not the name.** FLUX.2 Klein does not know the Breton buckwheat pancake: you have to describe its shape and colour, and the result is still approximate.
- **Do not trust an LLM judge without checking.** Ours reported deformed hands that did not exist.

## Limits

- A single run per site, with fictional businesses.
- A plausible hallucination can pass every check: human proofreading is still needed.
- The pipeline was developed with Claude Code, an online assistant. Its code is not in this repo.
