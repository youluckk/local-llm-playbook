## What it is good for

It reads images: screenshots, diagrams, scanned documents. We use it to review interfaces without sending screenshots online.

## What we saw

- It writes at 68 tokens per second on a short answer.
- It finds a key hidden in a 17,000-token document.
- According to our lab notes, it processes a 1452 × 470 pixel image in 0.94 seconds.

## Pitfalls

- Its memory use climbs quickly with text length. With a 24,000-token context, 10 GB are already taken.
- To compare two images, paste them side by side into one file. Sent separately, it may treat them as a video.

## Limits of this test

We measured speed and recall, not how accurate its image descriptions are. That test is still to be done.
