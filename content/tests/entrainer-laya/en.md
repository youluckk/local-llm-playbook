## The idea

Can a small model that does one thing beat a large model that does everything? We trained [Laya](test:laya-cpu), a very light decision model, on two tasks: spotting clickbait headlines, then spotting fake news.

Training here means showing the model examples that are already labelled, so that it adjusts its internal settings. This is also called “fine-tuning”. Each test uses 1,000 texts in English that it has never seen. Random answers would give 50%.

## What we saw

- **Clickbait**: 62.7% correct before, 93.7% after 100 examples, 98.7% after 2,000.
- **The large model is beaten.** [Nemotron 8B](test:nemotron-decision-8b), without training, stops at 84.7% and takes four times as long per headline.
- **A gaming PC is enough.** Training takes 11.9 seconds for 100 examples and 98.7 seconds for 2,000, with a little over 8 GB of VRAM.
- **A much simpler tool comes close.** A classic classifier, which counts words, reaches 94.5% with the same 2,000 examples. With 100 examples it stays at 55.2%.

## The trap

On fake news, the score climbs to 99.6%. It is misleading: the test texts come from the same source as the examples.

On claims checked by journalists, the same model drops to 54.1%. On tweets about Covid, to 57.6%. That is almost chance, and it does not notice: it says it is 98.6% sure on average on those claims. It probably learned the style of one site, not how to recognise the truth.

## When to choose a small trained model

- The answer belongs to a fixed list: yes or no, a category, a score.
- It can be read in the text, without looking anything up.
- You have hundreds of reliable examples, from several sources.
- You call it very often and the answer has to be immediate.

Otherwise, a general model is safer. Either way, test on a source the model has never seen.

## Limits of this test

- Texts in English only, one training run per size.
- For clickbait, our second test set was badly labelled and we dropped it. So we do not know whether this score holds on other sites.
