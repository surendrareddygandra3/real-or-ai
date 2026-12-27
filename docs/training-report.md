# Training report

> **This is about the first round.** Since 27 December 2026 the app has newer models, which are better on everyday photos: [results of the second round](../results/rules-round-2.md#result-of-the-new-exam).

Both models learned from the same 10,189 images, with the same settings, for 20 rounds. Each was trained **3 times** with a different random start, so that luck does not decide. **The result is a tie.**

![Line charts of the F1 score after every round, for clean and damaged photos](images/training-rounds.png)

Thin lines are single trainings, thick lines are the average of the three.

## Scores on the validation images

For each training we keep the round with the best score on damaged photos (compressed and blurred, like photos from chat apps).

| F1 score | Model 1 (CNN) | Model 2 (CNN + Transformer) |
|---|---|---|
| Damaged photos, training 1 | 94.7 | 94.4 |
| Damaged photos, training 2 | 95.1 | 94.7 |
| Damaged photos, training 3 | 94.5 | 94.7 |
| **Damaged photos, average** | **94.7** | **94.6** |
| **Clean photos, average** | **95.9** | **95.5** |
| Size (million numbers) | 4.0 | 5.9 |

- Our rule, fixed before the training: less than 1 point apart is a tie, and then the smaller model is chosen. That is **Model 1**.
- These images also helped to choose the best round, so the scores are a little too good. The final tests use images that the models have never seen.

## Confidence

The models were too sure of themselves. Their scores are now divided by one number, the temperature, which corrects this without changing any answer.

![Line charts of how often each model is right, for answers of the same confidence, before and after the correction](images/training-confidence.png)

| Average gap between "how sure" and "how right" | Before | After |
|---|---|---|
| Model 1, the copy in the app | 3.1 points | 0.7 points |
| Model 2, the copy in the app | 4.2 points | 1.9 points |

Model 2 is still a little too sure: when it says 90 to 95%, it is right about 83% of the time.

## How to repeat it

The steps are in the [notebooks guide](../notebooks/README.md). The numbers are in `results/`: `training-rounds.csv`, `validation-scores.csv` and `confidence.csv`. This makes the charts again:

```powershell
.venv\Scripts\python -m scripts.make_training_charts --models models/trained-20-rounds
```
