## The idea

Every publisher reports very good scores, obtained with its own settings. We wanted to compare the models at home: same questions, same PC, same marking.

## How it works

- **Ten exercises**, asked five times each: seven functions to write in Python, two logic problems, one message to turn into data.
- **Automatic marking**: the code runs in an isolated box, and its result is compared with the right answer.
- **Two length limits**: 4,000 tokens per answer for everyone, then 16,000 on the four hardest exercises. The table below shows that second round.

## What we saw

- **[Mistral 5 Nano](test:mistral-5-nano) never gets it wrong**: 50 out of 50, then 20 out of 20. It answers in 16 to 19 seconds on the hard exercises.
- **[Gemma 4 26B](test:gemma-4-26b) also passes all 20**, but needs 61 seconds per exercise.
- **[Qwen4](test:qwen4-35b-a3b) is the fastest and makes more mistakes**: 8 seconds, and 12 out of 20. It picks complicated solutions, or breaks its own code with a badly written example.
- **Ministral 3 14B is the weakest**: 8 out of 20, and 31 out of 50 overall. It is the only one that answers without thinking first.
- **Tools**: all of them pass at least 9 requests out of 10, and the three file fixes.

## What we learned

- **Leave room for thinking.** With 4,000 tokens, Gemma 4 26B fails 23 exercises out of 50, all because the answer is cut off. On the four hardest, it goes from 3 to 20 passes out of 20 with 16,000 tokens.
- **The advertised speed is not the waiting time.** Gemma 4 26B writes faster than Mistral 5 Nano, 112.6 tokens per second against 96.4. Yet it answers four times later, because it thinks for much longer.
- **Check the recommended settings.** Temperature sets how much chance goes into picking words. Six models out of seven are meant for 1. For Ministral, Mistral suggests less than 0.1, so we ran its exercises again that way. The result barely changed, 8 out of 20 instead of 7.

## Limits

- Twenty answers per model is not many. A gap of two or three passes means nothing. Between 20 and 12, it is clear.
- These are small programming exercises. They say nothing about writing in French, or about a large project.
- The engines differ: Strata for Mistral 5 Nano and Qwen4, llama.cpp for the others.
- Nemotron is a version modified to refuse less. Its results may differ from the original.
