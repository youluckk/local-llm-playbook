## What it is good for

Laya does not write. You give it a message and closed questions, and it returns a category and a score. You can use it to choose which model should answer, or to spot an injection attempt, without touching the graphics card.

## What we saw

- Response time depends on the length of the message and questions: 48 milliseconds for a simple choice, 137 to 162 for realistic sorting with two questions.
- Out of 4 requests to route, 3 are filed correctly. “Remind me of the git command to see the last 5 commits”, asked in French, is wrongly sent to the coding agent.
- Our injection example scores 0.99. An ordinary coding request already scores 0.37, so the alert threshold has to be high.

## Pitfalls

- **This version is made for English.** We sent it several messages in French, which puts it at a disadvantage. Its authors offer [Laya Multilingual](https://huggingface.co/convaiinnovations/laya-multilingual) for other languages; we have not tested it yet.
- Our first notes claimed 35 to 49 milliseconds. That holds for a short question, not for real use.
- Without training, it is often wrong: 53.1% correct on [1,071 questions in English](test:nemotron-decision-8b). Trained on a single task, it becomes [very good](test:entrainer-laya).

## Limits of this test

Five messages, each repeated 20 times for response time. That is enough to measure speed, not to judge reliability.
