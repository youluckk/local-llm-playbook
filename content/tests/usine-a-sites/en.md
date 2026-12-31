## The idea

A small business describes itself in a few lines: name, town, opening hours, prices. The factory turns that into a complete site, with its text and photos. Production needs no online service: everything runs on our 12 GB card.

## How it works

- **The text** is written by [Qwen4](test:qwen4-35b-a3b), run with [Strata](test:strata).
- **An automatic review** looks for mistakes, repetition and promises missing from the description. The model rewrites only the rejected sentences.
- **The photos** are made by FLUX.2 Klein. Another model looks at them, and those that show something else are redone.
- **Prices, opening hours and the address** are copied by the code. The model never touches them.
- **A real browser** opens each page, takes screenshots and measures its flaws.

Only one model fits on the card at a time, so the factory loads them one after another.

## What we saw

- A batch of eight sites takes 15 minutes and 55 seconds, including 5 min 44 s of photos and 3 min 38 s of writing.
- At the first check of that batch, 3 sites out of 8 passed. One of our rules was wrong: it mistook the client's words for a copy of our instructions. Once that rule and a flaw on mobile were fixed, all eight passed with the same content.
- The model invented a free trial and an “included in the price”. Such promises are now rejected unless the description contains them.

## What we learned

- **Look before trusting the numbers.** The first batch was nearly perfect on paper, with five obvious flaws on screen.
- **Explain a rejection.** As long as we did not tell the model why its sentence was rejected, it repeated the same mistake.
- **Describe what you want to see.** The image model does not know buckwheat pancakes: you have to describe how they look, and the result is still rough.
- **Be wary of an automatic judge.** The model in charge of criticising the pages reported deformed hands that were not there.

## Limits

- One draw per business, and made-up businesses.
- The model can still add a plausible but false detail that nothing catches. Proofread before publishing.
- The factory was tuned with the help of Claude Code, an online assistant. Its code is not in this repo.
