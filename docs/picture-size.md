# Which picture size is best?

At first, all images were 256 x 256 pixels and the models looked at 224 x 224. Before the full training (Phase 4), we tested if bigger pictures help. All tests use only training and validation images, never the final test images.

## Test 1: bigger looked much better

The same CNN looked at the same 2,600 images in two sizes. It was trained on general images only, and a simple program learned "real" or "AI" from what the CNN saw.

| Picture size | Score |
|---|---|
| 224 | 89.2 |
| 448 | 96.8 |

## Test 2: part of this was a shortcut

The real photos of COCO and ImageNet were enlarged to 512 x 512 before we got them, so their finest details are weaker. The AI images were made at 512 or more. A model could learn "weak fine details = real", which is wrong for photos from a phone.

A simple program got only 16 numbers about fine details, not the picture. A score of 50 is pure guessing.

| Prepared size | Score | After random resizing and compression |
|---|---|---|
| 256 | 65.6 | 62.6 |
| 320 | 70.9 | 60.1 |
| 384 | 79.6 | 60.7 |
| 448 | 85.5 | 61.7 |
| 512 | 87.8 | 66.4 |

So the shortcut grows with the size, and random resizing and compression remove most of it.

## Test 3: bigger still helps without the shortcut

Test 1 again with 2,100 images, all with random resizing and compression. "Unseen tool" means that the images of this tool were left out of the learning. 100 is perfect and 50 is guessing.

| | 224 | 320 |
|---|---|---|
| Score | 83.0 | **87.3** |
| Unseen tool: DALL-E 3 | 95.2 | 97.2 |
| Unseen tool: Flux | 85.9 | 90.1 |
| Unseen tool: Midjourney v6 | 71.5 | 78.0 |
| Unseen tool: Stable Diffusion 1.5 | 68.6 | 69.7 |
| Unseen tool: Stable Diffusion XL | 85.5 | 91.2 |

## Decision

- Images are prepared at 384 x 384, and the models look at 320 x 320.
- Every training image is resized at random, and 9 of 10 are compressed at random (`src/data/damage.py`).
- The cheat test now also measures fine details.

Faces were not part of these tests, because their originals are only 256 x 256. They are enlarged in the same way for real and AI.
