# Proof: how good are the models?

This page has the scores of both rounds, good and bad. Every number comes from the files in `results/`, and [one command](#repeat-the-tests) checks them again.

**The short answer**

- On 400 new everyday images, the best model improved from 66.9 to **80.6**. The target was 80.
- **Model 1 (CNN) is the best model.** In validation both models were less than 1 point apart. Our rule then takes the smaller and faster one. On the new exam Model 1 was also 4.6 points better.
- When the app gives an answer on these everyday images, it is right **87 of 100 times**. For 26 of 100 images it says "Not sure".
- The price is small: on the older kinds of images, the new models lost 0.3 to 1.3 points and still score 93 to 95.

## All scores

The F1 score goes from 0 to 100. 100 means no mistakes, and about 50 is guessing.

![Line charts of the F1 score in seven tests, for the old and the new version of both models](images/proof-scores.png)

**Model 1 (CNN), the best model**

| Test | Images | Old model | New model | Change | Range of the change |
|---|---|---|---|---|---|
| Clean images | 2,189 | 95.4 | 94.1 | -1.3 | -2.3 to -0.3 |
| Damaged images | 2,189 | 94.0 | 93.7 | -0.3 | -1.3 to +0.7 |
| Hidden tool | 1,646 | 95.5 | 95.3 | -0.3 | -1.3 to +0.7 |
| First real-life set | 193 | 69.9 | 79.2 | +9.4 | +3.2 to +15.4 |
| First real-life set, compressed | 193 | 67.1 | 77.1 | +9.9 | +3.7 to +15.6 |
| **New exam** | 400 | 66.9 | **80.6** | **+13.8** | +9.6 to +17.9 |
| New exam, compressed | 400 | 65.0 | 80.1 | +15.1 | +11.0 to +19.4 |

**Model 2 (CNN + Transformer)**

| Test | Images | Old model | New model | Change | Range of the change |
|---|---|---|---|---|---|
| Clean images | 2,189 | 94.9 | 94.2 | -0.7 | -1.6 to +0.2 |
| Damaged images | 2,189 | 94.3 | 93.1 | -1.2 | -2.2 to -0.2 |
| Hidden tool | 1,646 | 95.2 | 94.0 | -1.3 | -2.4 to -0.2 |
| First real-life set | 193 | 69.8 | 77.6 | +7.8 | +2.1 to +13.6 |
| First real-life set, compressed | 193 | 69.0 | 77.1 | +8.0 | +2.6 to +13.6 |
| **New exam** | 400 | 68.5 | **76.1** | **+7.6** | +3.7 to +11.7 |
| New exam, compressed | 400 | 67.7 | 76.8 | +9.1 | +4.9 to +13.4 |

- **Old model:** in the app after the first round. **New model:** in the app since 27 December 2026.
- **Range of the change:** with other images of the same kind, the change would be in this range 95 of 100 times. A range with 0 inside means that there may be no real change.
- **Only the new exam decided** which models are in the app. The new models took the other tests as a second use, because we had already studied those results.
- **Change:** counted before rounding, so it can differ by 0.1 from the rounded scores.
- **Damaged and compressed:** copies with a lower quality, like photos from chat apps.
- **Hidden tool:** AI images from Kandinsky 2.2, which was never used in training.

## Which images are hard?

![Line chart of the right answers of Model 1 for real phone photos and for three AI tools, old and new](images/proof-tools.png)

These are the 400 images of the new exam. None of these three AI tools was used in training.

## What a user of the app sees

The app shows an answer only if both models agree and Model 1 is at least 70% sure. Otherwise it says "Not sure". This is the result for 100 images of the new exam:

![Bar chart of right, not sure and wrong answers of the app, with the old and the new models](images/proof-app.png)

## Were the targets reached?

| Target, written down before the test | Result | Reached? |
|---|---|---|
| First round: lose at most 5 points on damaged images | Lost 1.4 (Model 1) and 0.6 (Model 2) | Yes |
| First round: 80 or more with the hidden tool | 95.5 and 95.2 | Yes |
| First round: real-life photos, no target | 69.9 and 69.8. **This was too low**, so we did a second round | - |
| Second round: 80 or more on the new exam, with the best model | 80.6, range 76.4 to 84.4 | Yes, but only just |
| Second round, short trial: lose at most 1 point on the old validation images | Lost 1.5 | **No** |
| The same, after mixing the new models with the old ones | Lost 0.7 | Yes |

## What is still weak

- **The new models are a little worse on the older kinds of images.** They lost up to 1.3 points in the first round's tests. Our limit of 1 point was set for the average of both models on damaged validation images, not for these tests.
- **AI images still get through.** Model 1 misses 27 of 100 AI images in the new exam. For Krea 2 Turbo it misses 22 of 50.
- **Model 2 did not reach 80** on the new exam. It got 76.1.
- **The Transformer did not help here.** We expected the hybrid model to be better, but it was not better than the CNN alone in these tests.
- **The new exam is small.** With 400 images, the score can easily be 4 points higher or lower.
- **New AI tools appear all the time.** The score for a tool that we did not test can be lower.

![Three real photos that both new models called AI, above three AI images that both called real](images/proof-mistakes.jpg)

Both new models are wrong about these six images. The first number is Model 1, the second is Model 2. All mistakes are listed in [mistakes-round-2.csv](../results/mistakes-round-2.csv).

## Why the test is fair

1. **The rules came first.** They were saved on GitHub before the tests: [first round](../results/rules.md), [second round](../results/rules-round-2.md).
2. **The exam was locked before the new training images were collected.** Each group of images and each model has a fingerprint. If one file changes, the programs stop.
3. **Nothing from the exam was in the training:** no photo of the same photographer, no image from the three AI tools, and none of the 100 prompts that we wrote for the exam.
4. **The old and new models got the same exam images, once.** The models were not changed after we saw the scores.

## Repeat the tests

You need the images and the models, which are not on GitHub. A short demonstration with 40 images takes about half a minute:

```powershell
.venv\Scripts\python -m scripts.repeat_tests --quick
```

It checks the fingerprints, runs both models and compares every score with the saved one. The last line should be `RESULT: every score is the same`.

The whole new exam, about 2 minutes:

```powershell
.venv\Scripts\python -m scripts.repeat_tests
```

All tests of both rounds, about 17 minutes:

```powershell
.venv\Scripts\python -m scripts.repeat_tests --sets new-exam real-life test hidden
```

This makes the tables and pictures of this page again from the saved scores:

```powershell
.venv\Scripts\python -m scripts.make_proof
```

| File in `results/` | What it holds |
|---|---|
| `proof-scores.csv` | All scores of this page, with ranges |
| `proof-app-answers.csv` | Right, "Not sure" and wrong answers of the app |
| `mistakes-round-2.csv` | Every image that a new model got wrong |
| `new-exam-scores.csv` | The score of every image in the new exam |
| `*-second-use.csv` | The first round's tests with the new models |

Real photos in the picture, cut to a square: [cupboard](https://commons.wikimedia.org/wiki/File:Lemari_Peninggalan_HOS_Tjokroaminoto.jpg) by Hd. Aisya ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), [river](https://commons.wikimedia.org/wiki/File:Ghaghar_river.jpg) by Vnt-123 ([CC0](https://creativecommons.org/publicdomain/zero/1.0/)), [pipe](https://commons.wikimedia.org/wiki/File:Plaque_buildup_inside_pipe_1.jpg) by Vjdeep ([CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)).
