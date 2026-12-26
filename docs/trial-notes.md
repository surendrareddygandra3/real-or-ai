# Notes from the small trial (Phase 2)

Problems found in the trial, and what to do about them before the full dataset (Phase 3).

| Step | Problem | What to do | Status |
|---|---|---|---|
| 2.2 | Some DALL-E 3 and Midjourney images look like drawings, not photos. A model could learn "drawing = AI", which is too easy | In Phase 3, choose only AI images that look like photos | Open |
| 2.1 | All 500 images have the same JPG quality (75), so they were probably saved again before we got them. This can wipe out small details that show AI | In Phase 3, take the original files of the collections and compare their quality | Open |
| 2.3 | Model 1 started with very wrong answers (error 3.1, when guessing gives 0.7), because its last layer began with large values. This made the comparison with Model 2 unfair | Start the last layer with small values. A test checks both models | Fixed |
| 2.3 | On the GPU, the first training step was skipped, but the learning speed still moved on. PyTorch showed a warning | Change the learning speed only after a real step. A test copies the problem | Fixed |
