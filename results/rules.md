# Rules for the final tests

Written on 26 December 2026, **before any final test score was seen**. The final models have not been given any of the final test images yet.

## How the best model is chosen

1. We compare the F1 score on **damaged validation images**, because photos from chat apps are damaged. For each model we take the average of its 3 trainings.
2. The higher score wins.
3. If the scores are less than 1 point apart, it is a tie. Then the smaller and faster model wins.

This rule was fixed before the training. The validation scores are already known from the training, but the final test scores are not. The final tests do not choose the winner, they only show how good both models are.

## The final tests

| Test | Images | Target |
|---|---|---|
| Clean images | 2,189: 1,104 real and 1,085 AI | As high as possible |
| Damaged copies of the same images | 2,189, lightly blurred and saved as JPG with quality 75 | Lose 5 points or less |
| Hidden tool: Kandinsky 2.2, never seen in training | 1,646: 793 real and 853 AI | 80 or more |
| Real-life set: phone photos and 2 new AI tools | 193: 93 real and 100 AI | No target, reported honestly |
| Compressed copies of the real-life set | 193 | No target, reported honestly |

## How we count

- **F1 score:** a mark out of 100. We calculate it for real photos and for AI images, and take the average.
- **An answer is "AI"** when the model gives AI a chance above 50%. This limit stays the same in every test.
- **Targets are checked with the two models in the app.** The average of all 3 trainings is shown next to them.
- We also report how many AI images were found, how many real photos were wrongly called AI, and the score for each AI tool.
- Every score gets a range that shows how much it could change with other images. The range is wide for the real-life set, because it is small.
- **The answer of the app** is tested too. It is "Not sure" when the two models disagree, or when the best model is less than 70% sure. We report how often it gives an answer, and how often that answer is right.

## What we promise

1. The final tests run **once**. If a program error makes a run useless, we may repeat it, and we write down what happened and why.
2. After seeing the scores, we do not change the models, the images, the 50% limit or these rules.
3. We report every score, also the bad ones, and every target that was missed.
4. If we improve the models later, we use only training and validation images. New scores on these tests are then marked as a second use.

## How to check that nothing was changed

`fingerprints.csv` has one code for every model and every group of test images. If a single file changes, its code changes too. This compares all files with the list:

```powershell
.venv\Scripts\python -m scripts.lock_final_tests
```
