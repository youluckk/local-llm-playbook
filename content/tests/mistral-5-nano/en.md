## Goal

Run a 95B MoE on a 12 GB GPU with 32 GB of RAM, and check that quantization below 3 bits stays usable for code and reasoning.

## Stack

- **Model**: Mistral 5 Nano (NemoChonk Nano 95B-A7B Preview), 6.7B parameters active per token.
- **Quantization**: ISTA's GSQ-RCO GGUFs, `IQ2_S` (31.7 GB), `IQ2_XXS` (26.2 GB), `IQ3_XXS` (34.5 GB) and `IQ3_S` (37.2 GB).
- **Engines**: [Strata](test:strata) v0.2.48 for all quality tests, with 131,072 tokens of context and a KV cache in `q4_0`. llama.cpp b13528 for throughput only, with 32,768 tokens. Both split the model between VRAM and RAM.

## Method

- **Throughput**: 20 short answers, median. Temperature 1, reasoning on.
- **Context**: needle-in-a-haystack at 70,000 tokens, 3 runs.
- **Quality**: the [shared benchmark](test:examen-commun), meaning 50 exercises then 20 hard ones, 10 tool calls and 3 file fixes by an agent. Then a [harder benchmark](test:examen-dur) and 8 DeepSWE tasks, in `IQ2_S` only.

## Results

- **Exercises**: 50 out of 50, then 20 out of 20 on the hard ones, with all four quantizations.
- **Hard benchmark**: 23 out of 24, far ahead of Qwen4 (10 out of 24) and Gemma 4 26B (7 out of 20).
- **Throughput with Strata**: 96.4 tokens/s in `IQ2_XXS`, 79 in `IQ2_S`, 70 in `IQ3_XXS` and 43.8 in `IQ3_S`.
- **Throughput with llama.cpp**: 43.9 tokens/s in `IQ2_S`, 48.5 in `IQ2_XXS`, median of 4 answers. It is the engine behind LM Studio, which also offers this model.
- **Long context**: 76.6 tokens/s at 70,000 tokens in `IQ2_S`. Needle returned on every run.
- **Tool calling**: 9 out of 10, and 10 out of 10 in `IQ3_S`. In the missed case, the request held two actions and it only issued the first call. Our test stops at the first turn: it could have issued the second one next.
- **Agent**: 3 fixes out of 3.

## DeepSWE: 6 tasks out of 8

DeepSWE asks for a feature to be added to a real open source project. Hidden tests then check the result.

- **Conditions**: mini-swe-agent, in a container without internet access. We left out the 23 tasks flagged as faulty by Epoch AI, then drew the others at random.
- **Result**: 6 passes out of 8, with a median of 22 minutes per task.
- **Two narrow failures**: 136 tests out of 137 for one, 84 out of 85 for the other. No existing test was broken.
- **Scope**: the series stopped during the ninth task. Eight tasks do not give a score comparable to the official leaderboard. [Details per task](https://github.com/youluckk/local-llm-playbook/blob/main/content/raw/deepswe-mistral-5-nano.json).

## Which quantization to pick

Our shared benchmark saturates and does not separate them. We suggest `IQ2_S` based on [ISTA's measurements](https://huggingface.co/ISTA-DASLab/NemoChonk-Nano-95B-A7B-Preview-GSQ-RCO-GGUF): on DeepSWE, 70.8 for the original model, 69.9 for `IQ3_S`, 69 for `IQ3_XXS`, 68.1 for `IQ2_S` and 57.5 for `IQ2_XXS`. Moving to `IQ3_S` costs 44% of the throughput for less than two points.

## Watch out for

- **RAM**: 28 GB were free before loading, 2.8 GB at the lowest point in `IQ2_S` and 2.6 in `IQ3_S`. Close heavy applications.
- **MTP**: speculative decoding only brings 7% here, 84.8 tokens/s against 79, and the first load takes almost three minutes.
- **`repeat_penalty`**: the server returns a 400 error if the client sends this parameter. Remove it from the request.
- **Licence**: modified MIT. An agreement with Mistral is required above one billion dollars in yearly revenue, or to sell access to the model.

## Limits

- One machine, and quality assessed with Strata only.
- French was only judged on [five texts](test:examen-dur): clear, with one mistake left in a correction. Vision was not assessed.
