## Goal

Let the LLM write the layout and all the front-end code, instead of filling templates as in [the first pipeline](test:usine-a-sites), without the sites looking alike.

## Stack

- **Code and text**: [Qwen4 35B-A3B](test:qwen4-35b-a3b) `UD-IQ3_XXS`, served by [Strata](test:strata).
- **Images**: [FLUX.2 Klein](test:flux2-klein) through ComfyUI, background removal with BiRefNet.
- **Image check**: `qwen3.5:9b` on Ollama.
- **Render check**: a real browser, at desktop and mobile sizes.

## Architecture

- **Randomly drawn constraints**: each site gets one structure out of 19, one image technique out of 18, one font pair out of 23 and one colour family out of 10. No repeats within a batch.
- **Components provided**: a flip book, a record bin, text cut out of an image. The model calls them instead of rewriting them.
- **Correction loop**: the defects measured in the browser are sent back to the model.

## Results

- **Duration**: 19 sites over the four batches we kept, 5 min 36 s per site on average, images included.
- **Without constraints**: the first try had good ideas, but words cut in half and gaps in the page.
- **Locked components**: this improved the output the most. When the model could edit them, it broke their essential rules.
- **Remaining defects**: many pages still have a visible one, such as overlapping letters, a price hidden by a photo or an almost empty screen.

## What we take away

No defect detected does not guarantee a readable render. The holiday cottage site passed every check, while a plate hid part of its name. Same conclusion as for [the blank 3D scenes](test:one-shot-vs-agent): you have to look at the screenshot.

## Limits

- A single run per site, with fictional businesses.
- With 19 structures, two sites will eventually share the same component.
- The prompts and components were developed with Claude Code, an online assistant. The code is not in this repo.
