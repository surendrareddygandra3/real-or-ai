# Rules for the second round

Written on 26 December 2026, **before any new image was collected and before any new training**. The first round has its own [rules](rules.md), and its scores stay as they are.

## Why there is a second round

In the first round both models scored about 95 on images like the training images, but only about 70 on phone photos and on images from very new AI tools. The [page of mistakes](../docs/mistakes.md) shows the likely reason: the training images have no such photos. So we add them and train again.

## The new exam

We have studied the mistakes in the first real-life set, so it is not a fair exam any more. The new exam has about 400 other images:

| Part | Images | Never used in training |
|---|---|---|
| Phone photos from Wikimedia Commons, taken in 2020 or later | 200 | None of these photographers has a photo in the training or validation images |
| AI images like quick phone photos, made with ERNIE-Image-Turbo from 100 new [prompts](../docs/prompts-new-exam.md) | 100 | No image from this tool, and none of these prompts |
| AI images from Seedream 4.5 and Krea 2 Turbo, ready-made collections | 50 + 50 | No image from these two tools |

- It is collected and locked with fingerprints **before** the new training images are collected.
- **Changed on 26 December 2026, before any exam image was chosen:** the first version of these rules had 100 images from Seedream and 100 from Krea. A few examples showed that they look very polished, so the exam would be too easy. The first round showed that AI images like quick phone photos are the hardest.
- A program chooses the phone photos and the ready-made AI images by chance, at most 2 from each photographer and as evenly as possible over the 10 types of photos. We remove an image only if it is broken, a copy, a drawing, a scan or a screenshot, or if a phone photo was changed in an editing program. The models are not used for this.
- Compressed copies are made in the same way as in the first round.
- **Locked on 27 December 2026**, before any new training image was collected. The fingerprints are in `fingerprints-round-2.csv`. The 200 phone photos come from 142 photographers: 27 streets, 27 nature and pets, 27 people, 27 objects, 26 other, 25 plain, 16 home, 13 dark, 11 food and 1 blurry. There were not enough photos of the last types to make all groups the same size.
- Left out after looking at every image: 2 photos of old printed pictures, a printed card, a magazine cover and a medical picture of a half-dressed person. The last one is not in the rules above. We left it out because it does not belong in a college project.

## Training and choosing

1. New images are split into training (85%) and validation (15%). All photos of one photographer go to the same part.
2. The settings stay the same as in the first round. If we change a setting, we choose it with validation images only and write it down.
3. **Trial:** each model is trained once. We go on only if, on damaged validation images, the average of both models
   - gets at least 3 points better on the new validation images, and
   - loses at most 1 point on the old validation images.
4. Then each model is trained 3 times in total. The app gets the training with the best score on damaged validation images, old and new together, as in the first round.
5. The best model is chosen with the average of its 3 trainings on the same images. If the difference is less than 1 point, the smaller and faster model wins.

## The exam and the decision

- The old and the new app models take the new exam **once**, on the same images.
- **Target:** F1 of 80 or more on the new exam. It is checked with the model that is marked as best.
- **The new models go into the app only if** the best new model has a higher F1 score on the new exam than the best old model, the range of the difference is above 0, and point 3 is still true for the final trainings. Otherwise the old models stay.
- F1, the 50% limit, the ranges and the "Not sure" rule are the same as in the first round.

## What we promise

1. The new exam runs once. If a program error makes a run useless, we may repeat it, and we write down what happened and why.
2. We report every score, also the bad ones. The scores of the first round are not replaced.
3. If the target is missed, we say so. We do not train again and again for the same exam.
4. The tests of the first round may run again with the new models. Those scores are marked "second use" and decide nothing.

## Result of the trial

Added on 27 December 2026, after the trial. The rules above were not changed.

Each model was trained once, with 14,037 old and new images together, for 20 rounds. The best round was 18 for Model 1 and 19 for Model 2. The old models are the two in the app. All scores are F1 on validation images.

| | Old models | New models | Change | 95% range of the change | Allowed |
|---|---|---|---|---|---|
| New images, damaged | 63.8 | 84.8 | **+21.0** | +17.9 to +24.4 | at least +3: **passed** |
| Old images, damaged | 94.8 | 93.3 | **-1.5** | -2.3 to -0.7 | at most -1: **missed** |
| New images, clean | 61.8 | 85.7 | +24.0 | +21.0 to +27.4 | |
| Old images, clean | 95.6 | 94.2 | -1.5 | -2.2 to -0.7 | |

- **The trial did not pass**, because it missed the second point by half a point. So the training does not go on with these settings.
- The largest losses on old images are real photos of objects (ImageNet) and images from Stable Diffusion 1.5.
- The weakest new type is Qwen-Image: the models find only about half of these images.
- The new exam was not used.
- Every score is in `validation-scores-round-2-trial.csv`, `validation-scores-new-images.csv` (the old models on the new images) and `training-rounds-round-2-trial.csv`.

## Second trial, with another setting

Written on 27 December 2026, **before the second trial**. Point 2 of the training rules allows another setting if it is chosen with validation images only.

| | First trial | Second trial |
|---|---|---|
| Start | CNN that knows general images (ImageNet) | The trained models of the first round, each from its own training (43) |
| Images | Old and new together | The same |
| Rounds | 20 | 10 |
| Learning speed of the CNN | 0.0001 | 0.00005 |
| Learning speed of the other layers | 0.001 | 0.0001 |

- **Why:** the first round models already know the old images. If they start from there and learn slowly, they should forget less.
- **The limits stay the same:** at least +3 on the new images and at most -1 on the old images, with damaged validation images and the average of both models.
- If it passes, trainings 42 and 44 use the same setting. If it does not pass, we report that and decide together what to do.
- The new exam is still not used.

## Result of the second trial

Added on 27 December 2026, after the second trial. The best round was 7 for both models.

| | Old models | New models | Change | 95% range of the change | Allowed |
|---|---|---|---|---|---|
| New images, damaged | 63.8 | 84.2 | **+20.4** | +17.3 to +23.8 | at least +3: **passed** |
| Old images, damaged | 94.8 | 92.9 | **-2.0** | -2.8 to -1.2 | at most -1: **missed** |
| New images, clean | 61.8 | 82.8 | +21.0 | +17.9 to +24.0 | |
| Old images, clean | 95.6 | 93.4 | -2.3 | -3.0 to -1.5 | |

- **The second trial did not pass either.** It is a little worse than the first trial in all four rows, so starting from the trained models did not help by itself.
- The new exam was not used.
- Every score is in `validation-scores-round-2-second-trial.csv` and `training-rounds-round-2-second-trial.csv`.

## Mixing the models from before and after

Written on 27 December 2026, **before any mix was made or scored**. This is our third try for the same two limits, and we say so in the report.

- **Idea:** every model of the second trial started from a model of the first round. So the numbers inside both can be mixed, for example 60% old and 40% new. Such a mix often keeps most of the old knowledge and most of the new. It is one normal model, so the app does not get slower. Nothing is trained.
- **Test:** 9 mixes for each model, from 10% to 90% new, with validation images only. The mixes with 0% and 100% must give the scores we know already. This checks the program.
- **The limits stay the same:** at least +3 on the new images and at most -1 on the old images, with damaged validation images and the average of both models.
- **Choice:** both models get the same share. From the shares that pass, we take the one with the best score on the damaged new images.
- **Danger:** when we choose from 9 mixes, the best one can look a little better than it is. So the share is then fixed. Trainings 42 and 44 use it without a new choice, and the new exam gives the final answer.
- If no share passes, we report that and decide together what to do.

## Result of the mixing test

Added on 27 December 2026, after the test. All scores are the average F1 of both models on damaged validation images.

| Share of the new model | New images | Old images | Inside both limits |
|---|---|---|---|
| 0% (the models in the app) | 63.8 | 94.8 | |
| 50% | 75.3 | 94.3 | yes |
| **60%** | **77.2** | **94.1** | **yes, the best one that passes** |
| 70% | 79.7 | 93.7 | no |
| 80% | 81.8 | 93.4 | no |
| 100% (second trial) | 84.2 | 92.9 | no |

- **The mix with 60% passed**, so this share is fixed now. New images: +13.4 (95% range +11.0 to +16.0). Old images: -0.8 (range -1.4 to -0.1).
- The range of the old images goes a little past -1, so the other trainings must show that the loss stays small.
- Every mix from 10% to 60% passed. More of the new model gives better scores on new images and worse scores on old images.
- With 60%, the models still miss many images from Qwen-Image (they find about 39%) and quick phone photos from FLUX.2 klein (about 57%).
- The mixes with 0% and 100% gave the same answers as the models we knew already, so the program is right.
- The new exam was not used. Every score is in `validation-scores-mixes.csv`.
- **Next:** trainings 42 and 44 with the settings of the second trial, then the same 60% mix.

## Result of all three trainings

Added on 27 December 2026, after trainings 42 and 44. They used the settings of the second trial (10 rounds) and the fixed 60% mix. All scores are F1 on validation images, as the average of the 3 trainings of both models.

| | First round | Mixes with 60% | Change | 95% range of the change | Allowed |
|---|---|---|---|---|---|
| New images, damaged | 63.7 | 78.0 | **+14.3** | +12.3 to +16.6 | at least +3: **passed** |
| Old images, damaged | 94.7 | 94.0 | **-0.7** | -1.2 to -0.2 | at most -1: **passed** |
| New images, clean | 61.9 | 76.5 | +14.6 | +12.4 to +16.9 | |
| Old images, clean | 95.7 | 95.2 | -0.5 | -0.9 to -0.1 | |

- **Point 3 is still true for the final trainings.** The range of the old images goes a little past -1, so a loss of slightly more than 1 point is possible.
- Trainings 42 and 44 did not help to choose the 60%. Alone they give almost the same result: +14.8 on new images and -0.7 on old images.

Each training on damaged images, before and after:

| | New images | Old images | Old and new together |
|---|---|---|---|
| Model 1, training 42 | 63.5 → 78.4 | 94.7 → 93.8 | 87.7 → 90.2 |
| Model 1, training 43 | 63.1 → 77.0 | 95.0 → 93.9 | 87.8 → 90.0 |
| Model 1, training 44 | 61.6 → 77.5 | 94.5 → 94.1 | 87.0 → **90.3** |
| Model 2, training 42 | 65.0 → 79.5 | 94.4 → 93.6 | 87.8 → 90.4 |
| Model 2, training 43 | 64.5 → 77.4 | 94.7 → 94.2 | 88.0 → 90.4 |
| Model 2, training 44 | 64.5 → 78.4 | 94.7 → 94.2 | 87.9 → **90.5** |

**What the rules choose for the new exam**

- **Training 44 for both models**, because it has the best score on old and new damaged images together.
- **Model 1 is the best new model.** The averages are 90.2 for Model 1 and 90.4 for Model 2. The difference is less than 1 point (range of Model 1 minus Model 2: -0.8 to +0.4), so the smaller and faster model wins.

**Correct answers on the damaged new images** (average of all 6 trainings)

| | Images | First round | Mixes with 60% |
|---|---|---|---|
| Real phone photos | 360 | 83% | 89% |
| Z-Image-Turbo | 45 | 80% | 89% |
| FLUX.2 klein | 141 | 48% | 77% |
| FLUX.2 klein, like quick phone photos | 47 | 30% | 59% |
| Z-Image-Turbo, like quick phone photos | 20 | 44% | 58% |
| Qwen-Image 2.1 | 68 | 32% | 40% |

- Qwen-Image and AI images like quick phone photos are still the weak points.
- The new exam was not used. Every score is in `validation-scores-round-2-final.csv`, and every round is in `training-rounds-round-2-races-2-3.csv` and `training-rounds-round-2-second-trial.csv`.
- **Next:** the new exam, once, for the old and the new app models.

## Last details before the new exam

Written on 27 December 2026, **before any model saw the new exam**. The rules above did not say these points exactly.

- **Models:** the two old models in the app (training 43 of the first round) and the two new ones (training 44, 60% mix). The codes of the new ones are in `fingerprints-new-models.csv`. Model 1 is the best model in both rounds.
- **What decides:** the F1 score on the 400 images as they are. This was also the real-life score of the first round. The compressed copies are reported next to it, but do not decide.
- **Ranges:** photos of one photographer stay together, because they can be alike.
- **"Not sure" rule:** the confidence of the new models was corrected with the validation images, as in the first round (`confidence-round-2.csv`). This never changes an answer.
- **Rehearsal:** first the program runs with the first real-life set. The old models must give the scores that we know already. The scores of the new models there are a second use and decide nothing.
- The exam runs on the laptop, because the first real-life test also ran there.

## Result of the new exam

Added on 27 December 2026. The exam ran once, without a problem. In the rehearsal before it, the old models gave exactly the scores that we knew already.

**The 400 images as they are** (these decide)

| | Old model | New model | Change | 95% range of the change |
|---|---|---|---|---|
| **Model 1, the best model** | 66.9 | **80.6** | **+13.8** | +9.6 to +17.9 |
| Model 2 | 68.5 | 76.1 | +7.6 | +3.7 to +11.7 |

**Compressed copies of the same images**

| | Old model | New model | Change | 95% range of the change |
|---|---|---|---|---|
| Model 1 | 65.0 | 80.1 | +15.1 | +11.0 to +19.4 |
| Model 2 | 67.7 | 76.8 | +9.1 | +4.9 to +13.4 |

**What the rules say**

| Rule | Result |
|---|---|
| Target: 80 or more with the best model | **Reached: 80.6.** The range is 76.4 to 84.4, so with other images it can also be a little below 80 |
| The best new model beats the best old one, and the range is above 0 | **Yes: +13.8.** On this exam the old Model 2 was a little better than the old Model 1. The new Model 1 beats it too: +12.2 (range +8.3 to +16.2) |
| Point 3 is still true for the final trainings | **Yes:** -0.7 on old images, at most -1 allowed |

So the new models may go into the app.

**Model 1 and Model 2:** on this exam the new Model 1 is 4.6 points better than the new Model 2 (range +1.3 to +8.0). With the compressed copies the difference is 3.3 (range 0.0 to +6.6).

**Right answers for each kind of image**

| | Images | Model 1, old | Model 1, new | Model 2, old | Model 2, new |
|---|---|---|---|---|---|
| Real phone photos | 200 | 74% | 89% | 79% | 85% |
| ERNIE-Image-Turbo | 100 | 68% | 80% | 70% | 77% |
| Seedream 4.5 | 50 | 66% | 76% | 64% | 74% |
| Krea 2 Turbo | 50 | 40% | 56% | 32% | 42% |

**The answer of the app**, with both models and the "Not sure" rule

| | Old models | New models |
|---|---|---|
| Gives an answer | 76% | 74% |
| Right when it gives an answer | 71% | **87%** |
| Real photos wrongly called AI | 17% | **6%** |
| AI images wrongly called real | 28% | 14% |

**What is still weak**

- Model 1 misses 27 of 100 AI images. Krea 2 Turbo is the hardest tool: it finds only 28 of 50.
- About 1 of 4 images gets the answer "Not sure".
- This exam is used now. If the models are improved again, that needs another new exam.

**Second use of the first real-life set** (193 images, decides nothing): Model 1 went from 69.9 to 79.2, and Model 2 from 69.8 to 77.6.

Every score is in `new-exam-scores.csv`, the tables are in `new-exam-results.csv` and `new-exam-app-answers.csv`. The files that end with `second-use` are from the first real-life set.

## Decision

Added on 27 December 2026. All points of the rules are met, and the change was approved, so **the new models are in the app now**: training 44 of both models, each a 60% mix. Model 1 stays the one that is marked as best. The old models are kept as a backup in `models/first-round/`.

No training follows in this round. "Not sure" stays in the app, because the models still miss some AI images.
