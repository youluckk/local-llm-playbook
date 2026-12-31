## What it is for

An engine is the program that loads a model and computes its answers. Strata is free and open source, for Windows, Linux and Mac. You can use it with its own app, or as a server for other tools.

We tried it with [Qwen4](test:qwen4-35b-a3b), a model too large for our 12 GB of VRAM. Every engine got the same files and the same requests.

## What we saw

- **Short answers**: 192.6 tokens per second on average, against 90.4 on llama.cpp alone. A second run gave 193.4.
- **A well-tuned llama.cpp** climbs to 111.1 tokens per second. The option is called MTP: the model suggests several words ahead, then checks them.
- **Long documents**: after 85,000 tokens, Strata still writes at 167.9 tokens per second, against 82.4 for llama.cpp alone. It found the hidden key.
- **Quality**: 6 coding and logic exercises passed out of 6.

## Pitfalls

- **It needs RAM.** At the lowest point, 9.3 GB were left on our 32 GB PC, against 12.3 GB with llama.cpp.
- **The first start is slow.** It downloads about 1.4 GB on top of the model, then prepares the files.
- **We first graded it wrongly.** Our script counted three coding failures, because it ran the wrong part of the answers or cut off their output. When we read them again, they were correct.

## Limits of this test

- One model, one machine, one setting per engine.
- Eight short answers per engine, four for llama.cpp alone.
- These speeds depend on the text requested: code goes faster than a story. This is also why Betelgeuse is at 103.5 here and at 146.8 in our Qwen4 sheet, measured on a single answer.
