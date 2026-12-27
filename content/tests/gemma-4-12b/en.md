## What it is good for

Chatting, writing, summarising and correcting. It fits entirely on a 12 GB card, with room for long documents. On an 8 GB card it is tighter: it took a little over 7 GB here with a 16,000-token context.

## What we saw

- It writes at 58 tokens per second and slows down little on long texts: 44 after a 56,000-token document, where it finds the hidden key.
- We tested it in French, and it writes it well, in an email as in an explanation for a child. Its summary of a meeting is clear but distorts one detail: Lucie had to give an answer before 10 April, not obtain the permits.
- Asked three times about a novel we made up, it says three times that it finds no trace of it.
- Timetable sums and French agreement: right three times out of three.
- Both Python functions we asked for pass their tests.

## Pitfalls

- It thinks for a long time, even when there is no need. “Five meals, four words each” takes it 42 to 66 seconds. Without thinking, it also succeeds three times out of three, in one second.
- It can think up to its limit without answering at all. This happened on a small riddle and on a request for a monologue, with more than 4,000 tokens available.
- For a simple email, it offers three versions. Say that you only want one.

## Limits of this test

One machine. At most three answers per question, read by us. The refusals table counts three questions: it did not answer the fourth. We tested neither images nor sound.
