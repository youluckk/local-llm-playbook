## What it is for

This is the model to try for code, logic or long documents, if your PC has 32 GB of RAM and a 12 GB card. Mistral publishes it as a preview, under the name NemoChonk Nano 95B-A7B.

Its file is 31.7 GB, far more than our card can hold. It still runs, for two reasons. It only uses 6.7 billion of its 95 billion parameters for each word. And [Strata](test:strata), the program that runs it, keeps in RAM whatever does not fit on the card.

## What we saw

- **Exercises**: 50 passed out of 50, then 20 out of 20 on the four hardest. See [the same exam for the other models](test:examen-commun).
- **Speed**: 79 tokens per second. The more compressed version, IQ2_XXS, goes up to 96.4.
- **Long documents**: after 70,000 tokens, it still writes at 76.6 tokens per second. It found the hidden information on every try.
- **Tools**: 9 requests out of 10, and three file fixes out of three done on its own. The missed request held two actions, and it only started the first. Our test stops there: it might have done the second one next.

## Which version to pick

Our exercises do not separate IQ2_S from IQ2_XXS: both passed everything. We suggest IQ2_S because of the [measurements by ISTA](https://huggingface.co/ISTA-DASLab/NemoChonk-Nano-95B-A7B-Preview-GSQ-RCO-GGUF), the institute that compressed the model. On DeepSWE, a long and difficult programming test, it reports 70.8 for the original, 68.1 for IQ2_S and 57.5 for IQ2_XXS.

## Pitfalls

- **It fills the RAM.** 28 GB were free before starting it. At the lowest point, 2.8 GB were left. Close your heavy software first.
- **The MTP option changes little here**: 84.8 tokens per second instead of 79, and a first start of almost three minutes. The model suggests several words ahead, then checks them.
- **It rejects a common setting.** If your app sends `repeat_penalty`, the request fails. Remove that setting.
- **It has its own licence.** Use is free, except for companies with more than one billion dollars in revenue and those selling access to the model. They need an agreement with Mistral.

## Limits of this test

- One machine, one engine, and short exercises. A perfect score mostly means they were too easy for it.
- We did not test how it reads images, nor judge the quality of its writing in French.
