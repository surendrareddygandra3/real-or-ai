# Notebooks

Kaggle notebooks for work that needs the free GPU. They call the code in `src/`, so the logic stays in one place.

| Notebook | Used in | What it does |
|---|---|---|
| `small_trial.ipynb` | Phase 2 | Trains both models for 3 rounds with 500 images |
| `real_life_images.ipynb` | Phase 3 | Makes the 100 AI images of the real-life set |
| `new_exam_images.ipynb` | Phase 5B | Makes the 100 AI images of the new exam |
| `training_snapshots.ipynb` | Phase 5B | Makes 800 AI phone snapshots for training |
| `train_models.ipynb` | Phase 4 | Trains both models with all images, one on each GPU |
| `train_second_round.ipynb` | Phase 5B | Teaches the trained models more, with the old and the new images, and mixes them with the models from before |
| `mix_models.ipynb` | Phase 5B | Mixes the models from before and after the second round, and scores every mix |
| `score_images.ipynb` | Phase 4 | Gives every validation image a score from every trained model |
| `final_tests.ipynb` | Phase 5 | Runs the final tests, only once |

## Train both models

1. On the laptop, make the image package: `.venv\Scripts\python -m scripts.pack_for_kaggle`. It is saved in `data/upload/`.
2. On Kaggle, make a new **private** dataset called `real-or-ai-images` from `dataset-images.zip`.
3. On Kaggle, create a notebook and import `train_models.ipynb`.
4. Add the dataset as input, choose **GPU T4 x2**, turn the internet on, and press **Run All**.
5. Download `trained-models.zip` from the output, and stop the session.

## Train again with the new images

1. On the laptop, run `.venv\Scripts\python -m scripts.pack_for_kaggle --new`.
2. On Kaggle, make a new **private** dataset called `real-or-ai-new-images` from `new-training-images.zip`.
3. Import `train_second_round.ipynb`, add both datasets and the output of the first training notebook as input, choose **GPU T4 x2**, and press **Run All**.
4. Save the notebook with its output, download `trained-models.zip`, and stop the session.

## Mix the models from before and after

Import `mix_models.ipynb`. Add both datasets and the outputs of both training notebooks as input, choose **GPU T4 x2**, and press **Run All**. Save the notebook with its output, download `validation-scores.csv`, and stop the session.

## Correct the confidence

1. On Kaggle, save the training notebook with its output.
2. Create a notebook and import `score_images.ipynb`. Add the dataset and the output of the training notebook as input, choose **GPU T4 x2**, and press **Run All**.
3. Download `validation-scores.csv` to `results/`, and stop the session.
4. Unpack `trained-models.zip` in `models/trained-20-rounds/`, and run `.venv\Scripts\python -m scripts.correct_confidence --models models/trained-20-rounds`. The two models for the app are saved in `models/`.

## Run the final tests

They run only once, with the [rules](../results/rules.md). The program stops if a model or an image was changed, or if the scores exist already.

1. On Kaggle, create a notebook and import `final_tests.ipynb`. Add the dataset and the output of the training notebook as input, choose **GPU T4 x2**, and press **Run All**.
2. Save the notebook with its output, unpack `final-tests.zip` in `results/`, and stop the session.
3. On the laptop, test the real-life set: `.venv\Scripts\python -m scripts.final_tests --sets real-life`
4. Make the tables: `.venv\Scripts\python -m scripts.report_final_tests`

## Run the new exam of the second round

It runs only once, on the laptop, with the [rules](../results/rules-round-2.md). The program stops if a model or an image was changed.

1. Make the mixes: `.venv\Scripts\python -m scripts.mix_models --before models/trained-20-rounds --after <new trainings> --output models/mixed-second-round --shares 60`
2. Choose the two new app models with `scripts.correct_confidence`, saved in `models/second-round/`, and lock them: `.venv\Scripts\python -m scripts.new_exam --lock`
3. Rehearse with the first real-life set: `.venv\Scripts\python -m scripts.new_exam --rehearse`
4. Run the exam: `.venv\Scripts\python -m scripts.new_exam`
5. Make the tables: `.venv\Scripts\python -m scripts.report_new_exam`

## Run the small trial

The trial of Phase 2 used 500 images. The image package now holds all images, so its steps work only with the code of that time.

The notebooks get the code from GitHub. To try a branch that is not merged yet, push it and write its name in `BRANCH`.
