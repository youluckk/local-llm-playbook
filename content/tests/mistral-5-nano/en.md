## Goal

Run a 95B MoE on a 12 GB GPU with 32 GB of RAM, and check that quantization below 3 bits stays usable for code and reasoning.

## Stack

- **Model**: Mistral 5 Nano (NemoChonk Nano 95B-A7B Preview), 6.7B parameters active per token.
- **Quantization**: ISTA's GSQ-RCO GGUFs, `IQ2_S` (31.7 GB) and `IQ2_XXS` (26.2 GB).
- **Engine**: [Strata](test:strata) v0.2.48, which splits the experts between VRAM and RAM.
- **Context**: 131,072 tokens, KV cache in `q4_0`.

## Method

- **Throughput**: 20 short answers, median. Temperature 1, reasoning on.
- **Context**: needle-in-a-haystack at 70,000 tokens, 3 runs.
- **Quality**: the [shared benchmark](test:examen-commun), meaning 50 exercises then 20 hard ones, 10 tool calls and 3 file fixes by an agent.

## Results

- **Exercises**: 50 out of 50, then 20 out of 20 on the hard ones, with both quantizations.
- **Throughput**: 79 tokens/s in `IQ2_S`, 96.4 in `IQ2_XXS`.
- **Long context**: 76.6 tokens/s at 70,000 tokens in `IQ2_S`. Needle returned on every run.
- **Tool calling**: 9 out of 10. In the missed case, the request held two actions and it only issued the first call. Our test stops at the first turn: it could have issued the second one next.
- **Agent**: 3 fixes out of 3.

## IQ2_S or IQ2_XXS

Our benchmark saturates and does not separate them. We suggest `IQ2_S` based on [ISTA's measurements](https://huggingface.co/ISTA-DASLab/NemoChonk-Nano-95B-A7B-Preview-GSQ-RCO-GGUF): on DeepSWE, an agentic coding benchmark, 70.8 for the original model, 68.1 for `IQ2_S` and 57.5 for `IQ2_XXS`.

## Watch out for

- **RAM**: 28 GB were free before loading, 2.8 GB at the lowest point. Close heavy applications.
- **MTP**: speculative decoding only brings 7% here, 84.8 tokens/s against 79, and the first load takes almost three minutes.
- **`repeat_penalty`**: the server returns a 400 error if the client sends this parameter. Remove it from the request.
- **Licence**: modified MIT. An agreement with Mistral is required above one billion dollars in yearly revenue, or to sell access to the model.

## Limits

- One machine, one engine, short exercises. A perfect score mostly shows that the benchmark is too easy for it.
- Neither vision nor writing quality in French was assessed.
