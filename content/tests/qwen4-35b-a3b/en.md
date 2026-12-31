## What it is good for

It suits work where speed matters: long analyses, drafts, code. Its files take 26.8 GB, but only 3 of its 35 billion parameters work on each word, and its large vocabulary tables stay in RAM.

## What we saw

- The engine changes everything. Betelgeuse, paired with a small model that guesses the next words (DFlash2), reaches 147 tokens per second. On llama.cpp the same file gives 89.
- Since then, [Strata](test:strata) has done better: 192.6 tokens per second on average over eight answers, against 103.5 for Betelgeuse in that second test.
- The gap narrows on long texts: 84 tokens per second at 30,000 tokens, 79 at 91,000.
- At 91,000 tokens it found the hidden key while reasoning, then left it out of its answer. We do not count that test as passed.

## Pitfalls

- The uncensored LoRA halves the speed, although the original model refused none of our 4 requests. It brought nothing here.
- It is wordy: its web page was cut off at 12,000 tokens.
- The lab in this repo can only run llama.cpp. Strata and Betelgeuse have to be installed separately.

## Limits of this test

One machine. The 147 figure comes from one short answer. On other requests, with Betelgeuse, we measured between 98 and 152. A newer version of the engine has been released since.
