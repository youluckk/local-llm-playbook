## What we asked for

Two self-contained HTML files with no external resources: a website for a coffee roasting and pottery workshop, then a 3D lighthouse you can rotate with the mouse. Each model got one attempt. Nemotron also worked with tools, so it could write, check and fix its file in up to 8 steps.

## What we saw

- **Web pages.** All four render. Muse Glimmer's is the most finished. Nemotron's fetches 5 files from the internet although the brief forbade it.
- **Lighthouses.** None of the four renders properly, even after rotating the camera and zooming.
- **Agent.** Tools helped Nemotron deliver a self-contained page. On the lighthouse it stopped at step 8 with a syntax error. The file was fixed later, outside the test, and the picture is still stuck in a corner.

## Why we got it wrong

Our validator ran the code in a fake browser and counted drawing calls. Many calls and zero errors meant “passed”. It never looked at the picture, so two invisible lighthouses got through.

Since then, a visual result only counts after a screenshot in a real browser.

## Limits of this test

One attempt per model and per brief. Another draw could do better. We did not look for the cause of each blank screen.
