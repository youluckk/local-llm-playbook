## The idea

Our [website factory](test:usine-a-sites) delivers clean pages, but they look alike: the code decides the structure and the model fills in the boxes. The workshop does the opposite. [Qwen4](test:qwen4-35b-a3b) imagines the page and writes all of its code.

## How it works

- **A draw of cards** gives each site a structure, an image technique, fonts and colours: 19 structures, 18 techniques, 23 font pairs and 10 colour families. Within a batch, nothing comes up twice.
- **Mechanisms that are already tested** are provided: a book to leaf through, a crate of records, letters cut out of the picture. The model calls them instead of rewriting them.
- **A check in a real browser**, on desktop and phone, sends the model the flaws to fix.

## What we saw

- The four batches we kept hold 19 sites, at 5 min 36 s each on average, images included.
- **Complete freedom is not enough.** The first attempt had real ideas, but words cut in half and holes in the page.
- **Locking the mechanisms changed everything.** When the model could edit them, it broke their vital rules.
- **Many pages still have a visible flaw**: a name whose letters overlap, a price hidden by a photo, an almost empty screen.

## What we learned

A perfect score does not mean the page is beautiful, or even readable. The guest house site had no flaws according to our check, although a plate was hiding part of its name. It is the same lesson as [our 3D lighthouses](test:one-shot-vs-agent): you have to look.

## Limits

- One draw per site, with made-up businesses.
- With 19 structures, two sites will end up with the same mechanism.
- The instructions and mechanisms were tuned with Claude Code, an online assistant. The code is not in this repo.
