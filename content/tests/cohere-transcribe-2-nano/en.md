## What it is for

It turns speech into text: dictating a message, transcribing a meeting or a voice note, without sending anything online. It knows 14 languages, including French. The simplest way to use it is [Handy](https://handy.computer), an open-source app that types what you say wherever your cursor is.

We compared it with Whisper Turbo, the OpenAI model most apps offer. Same engine, same level of compression, same recordings. The test was run in French.

## What we saw

The usual measure is the word error rate: words that are wrong, missing or added, per 100 words spoken. Lower is better.

- **Sentences read aloud** (676 recordings, almost two hours): 4.73% for Cohere, 5.55% for Whisper.
- **Debates in the European Parliament** (566 clips, more than an hour and a half): 8.32% against 9.77%. The gap points the same way in both tests and is larger than the margin of error.
- **Without a graphics card**, three minutes of audio take 3.4 seconds, against 14.8 for Whisper. For a ten-second sentence, it is 0.2 seconds against 1.9.
- **With the graphics card**, both are almost instant: 0.5 seconds against 1.1 for the same three minutes.
- In 5 debate clips, Whisper replaces the sentence with “...” or a few words, often “Merci.”, while Cohere transcribes it. The reverse never happens.

## Pitfalls

- **Completely empty sound makes it ramble.** Given 30 seconds of perfect silence, like a muted microphone, it repeats “Et puis, on va aller voir ce que ça donne” until it hits its limit. Whisper makes things up too, but shorter: “Sous-titrage Société Radio-Canada”. With a faint hiss, like that of a real microphone, Cohere writes nothing.
- It writes down hesitations (“euh”) and repetitions. Its “clean” mode removes them, if the app offers it.
- It sometimes spells numbers out: “l'an quatre cents” instead of “l'an 400”.
- Both get rare proper names wrong.
- Only 14 languages, against about a hundred for Whisper.

## Limits of this test

- The official transcripts of the debates are sometimes tidied up, and a few do not match the recording. Both rates are therefore too high, but both models are judged on the same clips.
- We dropped a third set, of phone calls, because its reference transcripts were too often wrong. The two models were close on it.
- We did not test regional accents, background noise, or several people talking at once.
- Speed on the processor depends a lot on the engine build. Ours uses code tuned for the Ryzen 9 7900X, on 12 threads.
