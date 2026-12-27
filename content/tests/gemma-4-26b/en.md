## What it is good for

Chatting, writing, summarising and correcting. It is larger than the graphics card, but uses only about 4 billion of its 26 billion parameters for each word. It therefore stays fast.

## What we saw

- It writes at 117 tokens per second, against 58 for Gemma 4 12B on the same PC.
- In our trials in French, its answers are on a par with those [of the 12B](test:gemma-4-12b): good email, sums and agreement right three times out of three. Its summary also distorts one detail: it credits everyone present with an idea of Karim's.
- Asked three times about a novel we made up, it never invents one.
- It finds a key hidden in a 28,000-token document, the longest we tried.

## Pitfalls

- Its speed depends on the setting. With llama.cpp's expert cache it reaches 117 tokens per second, but keeps a full copy in RAM: 14 GB more. With simple automatic placement it needs far less and writes at 95 tokens per second.
- The first answer to a document after loading is slower: 68 tokens per second, instead of about a hundred afterwards.
- It thinks for a long time for nothing: 29 to 58 seconds for “five meals, four words each”, against half a second without thinking, with the same result.
- Like the 12B, it used up its limit without answering on a small riddle and on a request for a monologue.

## Limits of this test

One machine, with 32 GB of RAM. At most three answers per question, read by us. The refusals table counts three questions: it did not answer the fourth. We did not test images.
