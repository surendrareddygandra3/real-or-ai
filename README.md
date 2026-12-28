# Deepfake and AI-Generated Image Detection

An app that tells real photos from AI-generated ones. Two models check every photo, and the app shows both answers.

| Model | How it works |
|---|---|
| Model 1: CNN | EfficientNet-B0. Looks at small details such as skin texture and edges. |
| Model 2: CNN + Transformer | EfficientNet-B0 followed by a Transformer. Also compares distant parts of the photo. |

## Folders

```
.github/       Template for merge requests
backend/       Server that checks photos (FastAPI)
data/          Images (not on GitHub) and sources.csv, which records where each one came from
docs/          Git workflow and logging guide
frontend/      Website (React)
logs/          Log files, created when a program runs (not on GitHub)
storage/       Accounts and saved checks, created by the server (not on GitHub)
models/        Trained models (not on GitHub)
notebooks/     Kaggle notebooks for training
prototype/     Clickable demo of the app, without real AI
results/       Test scores, tables and graphs
scripts/       Programs you run from the terminal
src/           Main code
  common/      Shared settings, paths and logging
  data/        Collecting and preparing images
  light/       Light models for the backend, without the training tools
  models/      Model 1 and Model 2
  training/    Training code
  evaluation/  Testing and comparing the models
tests/         Automatic tests
```

## Set up

You need Windows and Python 3.11. Run these in PowerShell, inside this folder:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m scripts.check_setup
```

The last command should end with `Setup OK`.

## Start the app

The light models must be in `models/light/` ([how to make them](models/README.md#light-models)). Build the website once, and again after each change in `frontend/`. This needs Node.js 22:

```powershell
npm --prefix frontend ci
npm --prefix frontend run build
```

Then start the app and open http://127.0.0.1:8000:

```powershell
.venv\Scripts\python -m backend.main
```

## Check a photo

Put the trained models `cnn.pt` and `hybrid.pt` in `models/` first. This shows the answer of both models and the time they took:

```powershell
.venv\Scripts\python -m scripts.check_photo photo.jpg
```

## Check the code

This runs the style checks, the tests and the setup check, and shows each result:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run_checks.ps1
```

## Working on the project

- [Git workflow](docs/git-workflow.md): branches, commits and merge requests
- [Logging](docs/logging.md): where the logs are and how to read them
- [Dataset](data/README.md): the 20,000 images, their sources and licences
- [Dataset report](docs/dataset-report.md): counts, charts, examples and limits
- [**Proof: how good are the models?**](docs/test-proof.md): all scores, old and new, and how to repeat the tests
- [Tests of the complete app](docs/app-tests.md): wrong use, speed, and all problems that were found and fixed
- [Training report](docs/training-report.md): scores of both models, charts and confidence
- [When do the models fail?](docs/mistakes.md): the photos that the models got wrong, and why
- [Picture size](docs/picture-size.md): why the models look at 320 x 320 pixels
- [Trial notes](docs/trial-notes.md): problems found in the small trial

## Phases

1. Set up the project
2. Small trial with 500 images
3. Collect and prepare 20,000 images
4. Train both models
5. Test, compare and choose the best
6. Backend
7. Website
8. Full testing and delivery
9. Report, slides and paper
