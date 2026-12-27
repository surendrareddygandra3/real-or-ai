# When do the models fail?

> **This is about the first round.** Since 27 December 2026 the app has newer models, which are better on everyday photos: [results of the second round](../results/rules-round-2.md#result-of-the-new-exam).

Both models are strong on images like the ones they learned from, and **weak on everyday phone photos and on images from very new AI tools**. The numbers here are for the two models that were in the app then.

| Test | Images | Wrong: Model 1 | Wrong: Model 2 | Both wrong |
|---|---|---|---|---|
| Clean images | 2,189 | 101 | 112 | 62 |
| Hidden tool | 1,646 | 73 | 78 | 44 |
| **Real-life set** | 193 | **58** | **58** | 47 |

In the real-life set, both models mostly fail on the same photos. So a second opinion from the other model does not help much there.

![Four real photos that a model called AI, above four AI images that both models called real](images/mistakes.jpg)

The first number is Model 1, the second is Model 2. Both models are almost sure about the four AI images, and wrong.

## Patterns in the real-life set

**1. AI images that look like quick phone snapshots are missed.** The table shows how many of 10 AI images were found.

| Type | Model 1 | Model 2 |
|---|---|---|
| Objects | 9 | 9 |
| Streets | 8 | 7 |
| Food | 8 | 8 |
| Random | 8 | 7 |
| Nature and pets | 7 | 6 |
| Plain walls, floors, sky | 6 | 6 |
| Selfies | 5 | 4 |
| Blurry | 5 | 8 |
| Home and rooms | 4 | 5 |
| **Dark** | **2** | **1** |

**2. Dark AI images are the worst.** Of the 7 darkest AI images, both models found none. Only 163 of the 10,189 training images (1.6%) are that dark, so the models had little chance to learn this.

**3. Some clear, colourful phone photos are called AI.** Model 1 was wrong about 20 of 93 phone photos, and Model 2 about 19. Half of the plain walls, floors and doors were wrong.

In the big test we saw the same by eye: real photos with strong colours or filters are called AI, and AI images that look like ordinary snapshots are called real. It seems that the models partly learned "looks polished = AI". This is our impression from looking at the photos, not a measured fact.

## What is not the main reason

- **Sharpness.** Phone photos are sharper than the training images, and the sharpest third did a little worse (68% right, against 84% for the others). But softer copies of the photos did not clearly improve the answers.
- **The 50% limit.** The scores of real and AI images overlap too much. A score of 100 means perfect order and 50 means guessing: Model 1 gets 99 on clean images, but only 75 on the real-life set. Another limit would only exchange one kind of mistake for the other.

## The most likely reason

The training images have **no photos taken directly from modern phones, and no images from such new AI tools**. The hidden tool was easier, probably because Kandinsky 2.2 is from the same time as the tools in the training images. We can only prove this by training again with such images.

## Mistakes in the big test

- **Older AI tools are harder here:** Model 1 found 88% of the Stable Diffusion 1.5 images and 87% of Stable Diffusion XL, but 97 to 99% of the others.
- **Real photos from COCO** are blamed most often: 7.5% of them, against 4% for the other real photos.

## Limits of this study

- The real-life set is small: 10 images of each type for the phone photos and for the AI images, and only 3 real photos of people. One image changes a line of the table by 10 points.
- We have now looked at these photos. If the models are improved, they need a **new** real-life set for an honest test.

All mistakes are listed in [mistakes.csv](../results/mistakes.csv). To make the list and the picture again: `.venv\Scripts\python -m scripts.find_mistakes`

Real photos in the picture, cut to a square: [train](https://commons.wikimedia.org/wiki/File:RZD_ET2M-143_2023-10_Torzhok_railway_station_1696180927.jpg) by Artyom Svetlov ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), [wall](https://commons.wikimedia.org/wiki/File:Yokohama_Shintoshi_Bld_Outer_wall.jpg) by Yoh-Plus ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), [street](https://commons.wikimedia.org/wiki/File:West_maitland_street,_Edinburgh.jpg) by Rose Abrams ([CC0](https://creativecommons.org/publicdomain/zero/1.0/)), [tin](https://commons.wikimedia.org/wiki/File:Okinawa_Tea_Factory_Assam.jpg) by Daiji Hirata ([CC BY 2.0](https://creativecommons.org/licenses/by/2.0/)).
