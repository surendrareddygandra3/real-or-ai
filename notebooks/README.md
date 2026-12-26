# Notebooks

Kaggle notebooks for work that needs the free GPU. They call the code in `src/`, so the logic stays in one place.

| Notebook | Used in | What it does |
|---|---|---|
| `small_trial.ipynb` | Phase 2 | Trains both models for 3 rounds with 500 images |
| `real_life_images.ipynb` | Phase 3 | Makes the 100 AI images of the real-life set |
| `train_models.ipynb` | Phase 4 | Trains both models with all images, one on each GPU |

## Train both models

1. On the laptop, make the image package: `.venv\Scripts\python -m scripts.pack_for_kaggle`. It is saved in `data/upload/`.
2. On Kaggle, make a new **private** dataset called `real-or-ai-images` from `dataset-images.zip`.
3. On Kaggle, create a notebook and import `train_models.ipynb`.
4. Add the dataset as input, choose **GPU T4 x2**, turn the internet on, and press **Run All**.
5. Download `trained-models.zip` from the output, and stop the session.

## Run the small trial

The trial of Phase 2 used 500 images. The image package now holds all images, so its steps work only with the code of that time.

The notebooks get the code from GitHub. To try a branch that is not merged yet, push it and write its name in `BRANCH`.
