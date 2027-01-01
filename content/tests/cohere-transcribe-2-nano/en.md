## Goal

Pick a local speech recognition (ASR) model for dictation in French, and compare it with Whisper large-v3-turbo, the default in most applications.

## Stack

- **Models**: Cohere Transcribe 2 Nano and Whisper large-v3-turbo, both in `Q8_0`.
- **Engine**: transcribe.cpp v0.6.0, on CUDA and on the CPU with 12 threads.
- **Application**: [Handy](https://handy.computer), open source, which inserts the transcript at the cursor.

## Method

- **Metric**: WER (word error rate), meaning substituted, missing or inserted words per 100 reference words. Lower is better.
- **Datasets**: FLEURS `fr_fr`, 676 sentences read aloud, almost two hours. VoxPopuli `fr`, 566 clips of European Parliament debates, over an hour and a half.
- **Normalisation**: lower case, no punctuation, accents and digits kept.

## Results

- **FLEURS**: 4.73% WER for Cohere, 5.55% for Whisper.
- **VoxPopuli**: 8.32% against 9.77%. The gap points the same way on both datasets and is significant at 95%.
- **CPU**: 3.4 seconds for three minutes of audio, against 14.8 for Whisper. For a ten-second sentence, 0.2 seconds against 1.9.
- **GPU**: 0.5 seconds against 1.1 for the same three minutes.
- **Dropped segments**: in 5 VoxPopuli clips, Whisper returns “...” or a few words where Cohere transcribes the sentence. The opposite never happens.

## Watch out for

- **Hallucinations on silence**: with 30 seconds of digital silence, like a muted microphone, Cohere repeats « Et puis, on va aller voir ce que ça donne » until it hits its token limit. Whisper hallucinates too, more briefly: « Sous-titrage Société Radio-Canada ». With light background noise, Cohere returns nothing. Filter out silence upstream.
- **Disfluencies**: it transcribes “um” and repetitions. Its “clean” mode removes them, if the application exposes it.
- **Numbers**: sometimes spelled out, « l'an quatre cents » instead of « l'an 400 ».
- **Rare proper nouns**: badly transcribed by both models.
- **Languages**: only 14, against about a hundred for Whisper.

## Limits

- VoxPopuli references are sometimes edited or misaligned. Both WER figures are therefore overestimated, but on the same clips.
- A third dataset of phone calls was dropped, because its references were wrong too often. The two models were close on it.
- No regional accents, background noise or overlapping speakers in this benchmark.
- CPU latency depends a lot on the build. Ours uses the Ryzen 9 7900X's instruction set.
