## Goal

Route requests and detect prompt injections on the CPU, to leave all the VRAM to the main model.

## Stack

- **Model**: Laya, a decision model. It does not generate text: it returns one label from a closed list, with a confidence score.
- **Engine**: llama.cpp b13528, CPU only (`-ngl 0 -t 8`), `Q8_0` GGUF.

## Method

Five messages, 20 calls each, median latency. Each realistic request asks two questions: which model to route to, and is this an injection?

## Results

- **Latency**: 48 ms for a simple choice, 137 to 162 ms for realistic routing with two questions. It mostly depends on the number of input tokens.
- **Routing**: 3 requests out of 4 classified correctly. “Remind me of the git command to see the last 5 commits”, sent in French, is wrongly routed to the coding agent.
- **Injection**: a score of 0.99 on our example. A legitimate coding request already gets 0.37, so the alert threshold has to be high.

## Watch out for

- **Trained for English.** Several of our messages were in French, which puts it at a disadvantage. Its authors offer [Laya Multilingual](https://huggingface.co/convaiinnovations/laya-multilingual), which we have not tested yet.
- **Weak in zero-shot**: 53.1% accuracy on [1,071 questions in English](test:nemotron-decision-8b). After [fine-tuning on one task](test:entrainer-laya), it becomes very good.
- **Latency first reported too low**: our early notes said 35 to 49 ms. That holds for a short question, not for a real case.

## Limits

Five messages are enough to measure latency, not to assess accuracy.
