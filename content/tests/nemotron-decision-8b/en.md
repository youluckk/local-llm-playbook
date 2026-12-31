## What it is for

It is a decision model, like [Laya](test:laya-cpu). You give it a text and possible answers, it picks one and says how sure it is. You can use it to route a message to the right team or sort headlines, without training it.

## What we saw

- **Decision Bench** is a public test of 1,071 questions in English. It gets 948 right, or 88.5%. Laya, twelve times lighter, gets 53.1%.
- **Speed**: 0.12 seconds per question, and 0.035 seconds for a simple headline.
- **Clickbait**: 84.7% correct. When it says it is at least 90% sure, it is right 91.2% of the time.
- **MOBIUS-1 Flash**, a recent rival, scores 91.5% on the questions without images, against 89.7% here. The gap is too small to tell them apart, and it takes nearly a second per question with our setup.

## Pitfalls

- **It checks nothing.** On claims reviewed by journalists, it tells true from false 71.7% of the time. It judges the wording and does not look up the facts.
- **Long texts need more memory.** Beyond 4,096 tokens, the `-ub` setting has to go up. Memory used on our card then goes from 8.6 to 11.5 GB.
- **A single task can be done with far less.** A small trained model beats it on clickbait: see [our experiment](test:entrainer-laya).

## Limits of this test

- All questions are in English. We do not know how good it is in French.
- 122 questions come with an image. We did not check what the model saw of them.
- MOBIUS ran on a server written for this test, not on its authors' engine. It may be faster.
