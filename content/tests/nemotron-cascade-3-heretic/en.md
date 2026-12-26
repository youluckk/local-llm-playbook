## What it is good for

This is the model we keep loaded for coding and for querying large files. At 17.6 GB it is bigger than the graphics card. It stays fast anyway because it only activates about 3 of its 30 billion parameters per word: the useful parts stay on the card, the rest waits in RAM.

## What we saw

- Memory barely moves as the text grows: 11.3 GB after loading, 11.5 GB with 100,000 tokens.
- A key hidden in the middle of 100,000 tokens is found exactly.
- With 32 GB of RAM, the machine has to hold much of the model in system memory. Do not plan on running other heavy applications alongside it.

## Pitfalls

- Too small a VRAM margin (`-fitt 384`) caused a crash around 49,000 tokens. `-fitt 512` held up to 100,000.
- According to our lab notes, `--spec-type ngram-cache` slows this model down by about a quarter. `ngram-mod` speeds it up slightly on code.
- `--reasoning-budget` cuts the reasoning short and breaks tool calls.
- When building a web page in one go, it ignores part of the brief. See [the page and lighthouse test](test:one-shot-vs-agent).

## Limits of this test

One machine, one measurement per text length. The version we tested is “Heretic”, modified so that it no longer refuses. We did not compare its answers with NVIDIA's original model.
