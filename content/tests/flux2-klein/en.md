## The idea

FLUX.2 Klein 4B creates images from a sentence. It is free, under the Apache 2.0 licence, and downloads without an account. We already used it in [our website factory](test:usine-a-sites). This time, we wanted to know what it does well, and what it gets wrong.

## How it works

- **Ten requests, three tries each**, at 1024 × 1024. Each request targets a known difficulty: text, hands, counting, objects to place, glass.
- **Nine more images**, in three other sizes, to measure the time.
- **The program** is ComfyUI, with files compressed to fp8: 9.3 GB in total.
- **The judging** is done by eye, image by image.

## What we saw

- **Speed**: 2.7 seconds for a 1024 × 1024 image. The very first one takes 11 seconds, because the model has to load.
- **Right on every try**: the fox, the glass teapot, the print, the rainy street, and the objects to place.
- **Wrong on every try**: text and counting.
- **In between**: one photo of hands out of three shows one too many. The buckwheat pancake is almost black. The water cycle looks nice, but is wrong.

## What we learned

- **Add text afterwards**, with drawing software or in the web page.
- **Make several tries and pick one.** At under three seconds per image, this is faster than looking for the perfect sentence.
- **Check the details** before publishing, especially hands and signs.

## Limits

- Three tries per request is not many: one failure out of three does not give an error rate.
- The requests were in English. We did not try image editing.
- The card was almost full: 11.5 GB used at the peak, out of 12. We did not try with less.
