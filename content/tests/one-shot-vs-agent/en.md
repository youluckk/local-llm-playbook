## Goal

Compare one-shot front-end generation by three local models, then measure what an agent loop with tools adds.

## Stack

- **Models**: Muse Glimmer and Nemotron on llama.cpp b13528, Qwen4 on Betelgeuse v0.10.0 with DFlash2.
- **Agent**: Nemotron with MCP tools to write, validate and fix its file, in 8 steps at most.
- **Validation**: a script that runs the code in a simulated browser, then a screenshot in a real browser.

## Method

Two standalone HTML files to produce, with no external resources: the site of a coffee roasting and pottery workshop, then a 3D scene with a lighthouse you can rotate with the mouse. One run per model and per prompt.

## Results

- **Web pages**: all four render. Muse Glimmer's is the most polished. Nemotron's one-shot page loads 5 external files despite the constraint.
- **3D scenes**: none of the four renders the lighthouse properly, even when moving the camera.
- **Agent**: the loop removes the page's external dependencies. On the 3D scene, it stops at step 8 with a syntax error. The file was fixed afterwards, outside the benchmark, and the render stays stuck in a corner of the canvas.

## The validator's false positive

The simulated browser counted draw calls. Many calls and no exception meant “passed”, without ever looking at the pixels. Two blank scenes therefore went green.

Since then, a render is only validated after a screenshot in a real browser.

## Limits

One run per model and per prompt: another seed might do better. We did not debug every blank scene.
