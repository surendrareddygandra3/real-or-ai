# Notes from the small trial (Phase 2)

Problems found in the trial, and what to do about them before the full dataset (Phase 3).

| Step | Problem | What to do | Status |
|---|---|---|---|
| 2.2 | Some DALL-E 3 and Midjourney images look like drawings, not photos. A model could learn "drawing = AI", which is too easy | In step 3.1, chose only AI images described as photos. In step 3.3, left out images that still look like drawings | Fixed |
| 2.1 | All 500 images have the same JPG quality (75), so they were probably saved again before we got them. This can wipe out small details that show AI | In step 3.1, changed to collections with better files. That collection itself had only low-quality copies | Fixed |
| 2.3 | Model 1 started with very wrong answers (error 3.1, when guessing gives 0.7), because its last layer began with large values. This made the comparison with Model 2 unfair | Start the last layer with small values. A test checks both models | Fixed |
| 2.3 | On the GPU, the first training step was skipped, but the learning speed still moved on. PyTorch showed a warning | Change the learning speed only after a real step. A test copies the problem | Fixed |

## Results of the trial

Scores on 72 validation images, after 3 rounds with 350 training images. They only show that every step works. They are too few to compare the models, so do not use them in the report.

| Model | F1 before the fixes | F1 after the fixes |
|---|---|---|
| Model 1 | 60.4 | 73.0 |
| Model 2 | 81.8 | 81.8 |

## Time for the full training

Measured on Kaggle (one Tesla T4, 4 workers): about 270 training images and 290 validation images per second, for both models.

| Work | Estimate |
|---|---|
| One round: 11,900 training and 2,550 validation images | 53 seconds |
| One training of 20 rounds | 18 minutes |
| Both models, 3 times each | 1.8 hours |
| The same with damaged images (Phase 4), if they take 2 to 3 times longer | 3.5 to 5.5 hours |

This fits in the free 30 GPU hours a week. The 20 rounds and the "2 to 3 times" are assumptions, so measure one round again at the start of Phase 4.

Time on a laptop without a GPU, for both models together: 0.1 to 0.2 seconds for a small photo, and about 0.3 seconds for a 12-megapixel photo.

The trial's download program and image list were replaced in Phase 3. They are still in Git, in version `546bf97`.
