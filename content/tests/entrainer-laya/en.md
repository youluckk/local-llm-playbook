## Goal

Check whether a small model fine-tuned on a single task beats a larger general-purpose model in zero-shot, and measure what its score is worth outside its training distribution.

## Stack

- **Model**: [Laya](test:laya-cpu), a decision model, with laya 0.7.1 (PyTorch, CUDA).
- **Training**: the official `laya.train` tool, 4 epochs, micro-batches of 8.
- **Baselines**: [Nemotron 3.5 Decision 8B](test:nemotron-decision-8b) in zero-shot, and a TF-IDF classifier trained on the same examples.

## Method

Binary classification on two tasks, clickbait then fake news. Each test set holds 1,000 texts in English, balanced and absent from training: chance gives 50%. For fake news, the model is also evaluated on two datasets from other sources.

## Results

- **Clickbait**: 62.7% accuracy in zero-shot, 93.7% after 100 examples, 98.7% after 2,000.
- **Against Nemotron 8B**: 84.7% in zero-shot, with latency four times higher.
- **Cost**: 11.9 seconds of training for 100 examples, 98.7 seconds for 2,000, with a little over 8 GB of VRAM.
- **Against TF-IDF**: 94.5% with 2,000 examples, so fairly close. With 100 examples, the baseline stays at 55.2%.

## Failure out of distribution

On fake news, the model reaches 99.6% when the test comes from the same source as the training set. It drops to 54.1% on claims checked by journalists, and to 57.6% on tweets about Covid, close to chance level.

It is also very poorly calibrated: 98.6% average confidence on the claims. It has probably learned the style of the source, not truthfulness.

## When to fine-tune a small model

- The output is a label from a closed list.
- The information needed is in the input text.
- You have hundreds of reliable examples, from several sources.
- Call volume is high and latency matters.

Otherwise, a general-purpose model is safer. In every case, evaluate on a source absent from training.

## Limits

- English datasets, a single training run per size.
- The second clickbait test set was badly labelled and was dropped. How well the 98.7% generalises to other sites is therefore not measured.
