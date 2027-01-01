## What it is for

An engine is the program that loads a model and computes its answers. Strata is free and open source, for Windows, Linux and Mac. You can use it with its own app, or as a server for other tools.

We compared it with three other setups using [Qwen4](test:qwen4-35b-a3b), a model too large for our 12 GB of VRAM. All of them got the same files and the same requests.

## What we saw

- **Short answers**: 206.1 tokens per second, against 90.9 on llama.cpp alone. Code goes up to 234.7, a story down to 164.7.
- **A well-tuned llama.cpp** climbs to 114.8 tokens per second. The option is called MTP: the model suggests several words ahead, then checks them.
- **Long documents**: after 90,000 tokens, Strata still writes at 181 tokens per second, against 84.2 for llama.cpp alone. All of them found the hidden key on every try.
- **Electricity**: the card uses 0.95 joules per token, against 1.72 on llama.cpp alone. It works for less time.
- **Quality**: out of 50 exercises, 41 passed with Strata, 43 with Betelgeuse, 43 with llama.cpp and MTP, 39 with llama.cpp alone. These gaps are too small to rank the engines.
- **Tools**: all four passed the 10 tool calls and the 3 file fixes done on their own.

## Version 0.2.48

We ran the test again on 31 December with this version, on the same files.

- **No gain for us**: 202.4 tokens per second, against 206.1 with 0.2.44. On a 90,000-token document, 191.7 against 181.
- **Same standard of answers**: 43 exercises passed out of 50, against 41.
- **More choice**: Strata also let us run [Mistral 5 Nano](test:mistral-5-nano), a 31.7 GB model, at 79 tokens per second.

## Pitfalls

- **It needs a lot of RAM.** At the lowest point, 1.9 GB was left on our 32 GB PC, against 5.3 to 7 GB with the others. About 12 GB of temporary files were already taking up memory: close your heavy software.
- **It can be slow to start**: 80 to 93 seconds during this test, against 13 to 22 for the others. Two days later, with more free RAM and a newer version, 21.5 seconds were enough. The very first time, it also downloads about 1.4 GB.
- **It cuts thinking short.** When the length of the answer is limited, Strata stops thinking early to keep room for the reply. This happened 9 times out of 70. A higher limit seemed to help: 17 passes out of 20 instead of 11 on the four hardest exercises. The second test gave the opposite, 12 instead of 15. So we cannot conclude.

## Limits of this test

- One model, one machine, one setting per engine.
- The 16,000-token limit was only tried with Strata and Betelgeuse, which scores 13 out of 20. The gap is too small to tell them apart.
- Betelgeuse is at 96.5 here and at 146.8 in our Qwen4 sheet, which rests on a single short answer. These speeds depend a lot on the text requested.
- A [first, smaller test](https://github.com/youluckk/local-llm-playbook/blob/main/content/raw/strata.json) two days earlier gave Strata 192.6 tokens per second.
